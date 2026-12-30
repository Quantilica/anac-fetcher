"""Convert raw ANAC open data into the Hive-partitioned lake.

Each raw file lands in
``<lake>/anac/<group>/[ano=<ano>/][mes=<mes>/]<file_key>.parquet``.
Files with monthly partition (e.g. VRA, Dados Estatísticos) are partitioned by
``ano=/mes=``; annual files by ``ano=``; and static datasets (e.g. RAB, Aeródromos)
are stored unpartitioned.

The Parquet is typed (``quantilica.schema_version`` 2). Each dataset has a column
contract, packaged as ``contratos/<dataset_id>.columns.toml`` and read by
:func:`contrato`: it names the lake columns, matches them to the headers of the raw
file (``nome_na_fonte``, in every era; the match ignores case, accents and
punctuation) and says how each one is parsed. A column of the raw file that the
contract does not declare is an error, and so is a value that does not parse beyond
the contract's tolerance. The raw file is read as text; the types come from the
contract.

The groups in ``_GRUPOS_POR_TABELA`` (``atrasos-cancelamentos``) have several raw
files per month, one per table (the three annexes, each with its own columns).
Each table is written by ``LakeWriter.write_group`` as
``<group>_<AAAAMM>[_<anexo>].parquet``, with ``_origem`` and the footer
``quantilica.members``. Annexes are never merged with each other (different
schemas and granularity). The file with no annex suffix that old versions of the
fetcher wrote is byte for byte a copy of one annex: it is that annex's twin, not a
table, and the old Parquet of the copy is removed when the annex is converted.
"""

from __future__ import annotations

import datetime as dt
import glob
import logging
import re
from collections import defaultdict
from collections.abc import Callable
from contextlib import ExitStack
from dataclasses import dataclass, field, replace
from functools import cache
from importlib import resources
from pathlib import Path
from typing import TYPE_CHECKING, Any

try:
    import polars as pl
    import pyarrow.parquet as pq
    from pyarrow import ArrowException
    from quantilica.analytics.lake import (
        META_FILE_KEY,
        META_ORIGIN_SHA,
        GroupMember,
        LakeError,
        LakeWriter,
        output_id,
        sha256_file,
    )
    from quantilica.analytics.lake_tipos import Conformed, conform_polars
    from quantilica.analytics.schema import DataContract
    from quantilica.core.lake import (
        SCHEMA_VERSION,
        DatasetDescriptor,
        composite_file_key,
        dataset_lock,
        file_key,
        partition_types_for,
    )
except ImportError as exc:
    raise ImportError(
        "anac_fetcher.lake requer o extra 'analysis': "
        "uv add 'anac-fetcher[analysis]' "
        "--index https://index.quantilica.com/simple/"
    ) from exc

from anac_fetcher import __version__
from anac_fetcher.catalog import ALL_GROUP_KEYS, resolve_group
from anac_fetcher.catalog_movimentacao import archive_only_slugs
from anac_fetcher.catalog_voos_frequencias import GRUPO_VOOS_FREQUENCIAS
from anac_fetcher.leitura_datasas import (
    GRUPOS_DATASAS,
    ler_microdados,
    ler_voos_frequencias,
    txt_do_zip,
)
from anac_fetcher.preparo import (
    corrigir_milhar_pmd,
    preservar_texto_original,
    renomear_cabecalhos,
)
from anac_fetcher.reader import (
    _descrever_erro,
    extracted_data,
    normalize_dtypes,
    parse_filename,
    read_file,
)
from anac_fetcher.storage import _GROUP_DIRS
from anac_fetcher.tarifas_leitura import GRUPOS_TARIFAS, ler_tarifas
from anac_fetcher.wrangling import spec_for

if TYPE_CHECKING:  # só tipagem: o core publicado antes do contrato não tem Planned
    from quantilica.core.lake import Planned

logger = logging.getLogger(__name__)

SOURCE_ID = "anac"

CONTRACTS_PACKAGE = "anac_fetcher"
CONTRACTS_DIR = "contratos"
CONTRACT_SUFFIX = ".columns.toml"

# Grupos com vários arquivos brutos por mês, um por tabela (anexo): cada tabela
# vira um Parquet por mês, por ``write_group``. Os conjuntos de tarifas de passagem,
# os microdados e os voos em frequências também gravam por ``write_group``, um
# Parquet por mês com um membro por arquivo bruto.
# A ``contract_version`` do membro é a do contrato do dataset; suba
# CONVERTER_VERSION se mudar a leitura (o mês é reconvertido).
_GRUPOS_POR_TABELA = frozenset({"atrasos-cancelamentos"})
CONVERTER_VERSION = "2"

#: Pastas históricas preservadas no bruto que são redundantes com outro dataset
#: do lake (ex.: ``dados-estatisticos-resumo-anual``, redundante com
#: ``dados-estatisticos``): não entram na conversão, mas o inventário marca seus
#: arquivos brutos como ``"gemeo"`` para preservar o histórico sem acusar lacuna.
_PASTAS_REDUNDANTES_SO_ACERVO: tuple[str, ...] = ("dados-estatisticos-resumo-anual",)


#: Variantes de granularidade (``_VARIANTES_POR_GRUPO``) e o dataset de cujo contrato
#: elas usam as colunas: o cadastro vigente tem as colunas do histórico mensal. O
#: contrato da variante é o do dataset com o ``id`` trocado.
_CONTRATO_DA_VARIANTE = {"drones-atual": "drones", "rab-atual": "rab"}


@cache
def contrato(dataset_id: str) -> DataContract:
    """Return the packaged column contract of ``dataset_id`` (cached).

    The contract is ``contratos/<dataset_id>.columns.toml`` inside the package,
    read through :mod:`importlib.resources` so it also works from a wheel.

    The variants ``drones-atual`` and ``rab-atual`` (the current register, without a
    period) use the contract of ``drones`` and ``rab`` under their own ``id``.

    Raises:
        FileNotFoundError: The dataset has no packaged contract.
        ContratoInvalido: The contract breaks the rules of a typed contract.
    """
    base = _CONTRATO_DA_VARIANTE.get(dataset_id, dataset_id)
    resource = (
        resources.files(CONTRACTS_PACKAGE) / CONTRACTS_DIR / f"{base}{CONTRACT_SUFFIX}"
    )
    if not resource.is_file():
        raise FileNotFoundError(
            f"sem contrato de colunas empacotado para {dataset_id!r}"
        )
    text = resource.read_text(encoding="utf-8")
    if base != dataset_id:
        text = text.replace(f'id = "{base}"', f'id = "{dataset_id}"', 1)
    return DataContract.from_toml(text)


def _uma_linha(exc: BaseException, limit: int = 1500) -> str:
    """The error message on one line, so a cast failure keeps its column and examples.

    The engine lists the columns after the first line of the message; keeping only
    the first would hide which column broke.
    """
    message = _descrever_erro(exc) if isinstance(exc, Exception) else str(exc)
    parts = [line.strip() for line in message.splitlines() if line.strip()]
    text = " ".join(parts) if parts else repr(exc)
    return text if len(text) <= limit else text[: limit - 1] + "…"


def _versoes(group: str) -> dict[str, Any]:
    """``contract_version`` e ``converter_version`` do ``write_group`` do grupo."""
    return {
        "contract_version": contrato(group).version,
        "converter_version": CONVERTER_VERSION,
    }


# Arquivos que ficam só no acervo bruto, por grupo e slug do nome (derivados dos
# ``EXTRA_FILES`` com ``lake=False``). O ``201912.csv.csv`` da movimentação traz as
# linhas de 2022-08; convertido, poria dados de outro mês na partição 2019-12. Um
# arquivo com slug que não esteja aqui é roteado normalmente. O motivo ``gemeo`` do
# inventário é só o mais próximo do conjunto fechado do core (não é gêmeo de 2019-12).


def _slugs_so_acervo(group: str) -> frozenset[str]:
    if group == "movimentacao-aeroportuaria":
        return archive_only_slugs()
    return frozenset()


# Grupos cujo Parquet gravado antes da 0.11.0 está errado e precisa ser refeito
# uma vez: o CSV de ``aero-heliponto-privado`` começa por "Criado em: ..." (o
# leitor só conhecia "Atualizado em:") e o Parquet saiu com UMA coluna, o próprio
# texto do preâmbulo; agora tem as 27 colunas do arquivo. Estes grupos não têm
# versões de conversor no rodapé (só ``_GRUPOS_POR_TABELA`` tem), então a saída
# declarada (``origin_outputs``) faz o papel dela: um Parquet sem a declaração não
# é pulado e é regravado com ela; nas rodadas seguintes a declaração confere e o
# arquivo é pulado. Para um novo grupo errado, basta incluí-lo aqui.
_REGRAVAR_UMA_VEZ = frozenset({"aero-heliponto-privado"})


def _saidas_declaradas(
    group: str, raw_file: Path, partitions: dict[str, Any], key: str | None = None
) -> list[str] | None:
    """A saída declarada do bruto, só nos grupos de ``_REGRAVAR_UMA_VEZ``."""
    if group not in _REGRAVAR_UMA_VEZ:
        return None
    return [output_id(partitions, key or file_key(raw_file))]


_YM = re.compile(r"^(?P<ano>\d{4})-(?P<mes>\d{2})$")
# A ANAC publica o mesmo conteúdo em vários formatos ("...-csv@data.csv",
# "...-json@data.json"); só um vira Parquet, nesta ordem de preferência.
_FORMAT_TAG = re.compile(r"-(csv|json|xlsx?)(?=_|$)", re.IGNORECASE)
_FORMAT_RANK = {".csv": 0, ".zip": 1, ".7z": 1, ".xlsx": 2, ".xls": 3, ".json": 4}
_Y = re.compile(r"^(?P<ano>\d{4})$")
# Formatos que o conversor sabe ler: direto (csv/json/xls/xlsx) ou depois de
# descompactar (zip/7z com um deles dentro). O resto é documentação, mapa ou
# imagem — o leitor não abre.
_TABULAR_SUFFIXES = frozenset({".csv", ".json", ".xls", ".xlsx", ".zip", ".7z"})
# Sidecar de manifest e resto de escrita interrompida: nunca dados brutos.
_MANIFEST_SUFFIX = ".manifest.json"
_TEMP_SUFFIX = ".tmp"


@dataclass
class ConvertResult:
    """Counts of a conversion run; ``errors`` holds one message per failure.

    ``warnings`` lists what the run did beyond converting (the Parquets of a
    format twin removed, see :func:`_remove_format_twin_outputs`).
    """

    converted: int = 0
    skipped: int = 0
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def is_tabular(path: Path) -> bool:
    """Se o conversor consegue ler o arquivo (``read_file`` ou ``decompress``)."""
    return path.suffix.lower() in _TABULAR_SUFFIXES


def _is_sidecar(path: Path) -> bool:
    """Se o arquivo é sidecar de manifest ou resto ``.tmp``, não dado bruto."""
    return path.name.endswith(_MANIFEST_SUFFIX) or path.name.endswith(_TEMP_SUFFIX)


def raw_files(src_group_dir: Path) -> list[Path]:
    """Arquivos de um diretório de grupo, sem sidecars nem restos ``.tmp``.

    É a descoberta compartilhada por :meth:`LakeConverter.convert` e
    :meth:`LakeConverter.inventory`, para os dois enxergarem o mesmo conjunto.
    """
    return sorted(
        p for p in src_group_dir.iterdir() if p.is_file() and not _is_sidecar(p)
    )


def _format_rank(
    path: Path, preferred: tuple[str, ...] | None = None
) -> tuple[str, int, str]:
    """``(base, rank, stamp)`` de um arquivo: o conteúdo, o formato e a versão."""
    base = _FORMAT_TAG.sub("", path.name.split("@", 1)[0].rsplit(".", 1)[0])
    stamp = path.name.split("@", 1)[1] if "@" in path.name else ""
    suffix = path.suffix.lower()
    if preferred and suffix in preferred:
        rank = preferred.index(suffix) - len(preferred)  # antes da ordem padrão
    else:
        rank = _FORMAT_RANK.get(suffix, 5)
    return base, rank, stamp


def _best_by_base(
    files: list[Path], preferred: tuple[str, ...] | None = None
) -> dict[str, tuple[int, str, Path]]:
    """Arquivo escolhido de cada conteúdo: ``base -> (rank, stamp, path)``."""
    best: dict[str, tuple[int, str, Path]] = {}
    for path in files:
        base, rank, stamp = _format_rank(path, preferred)
        current = best.get(base)
        # Formato preferido primeiro; no mesmo formato, a versão mais recente.
        if current is None or (rank, current[1]) < (current[0], stamp):
            best[base] = (rank, stamp, path)
    return best


def pick_one_format(
    files: list[Path], preferred: tuple[str, ...] | None = None
) -> list[Path]:
    """Um arquivo por conteúdo: o formato preferido, na versão mais recente.

    Arquivos da mesma pasta que diferem só no formato (sufixo ``-csv``/``-json``
    na base e extensão) são o mesmo dado; converter todos duplica linhas no lake
    (bases diferentes) ou faz um sobrescrever o outro (mesma base). O JSON de
    ``empresas-aereas`` (471 MB) ainda levava o leitor a ~190 GB de memória.
    """
    best = _best_by_base(files, preferred)
    return sorted(path for _, _, path in best.values())


def resolve_partitions(meta: dict[str, Any]) -> tuple[list[str], dict[str, str]]:
    """Determine partition keys and values from filename metadata."""
    partition = meta.get("partition")
    if not partition:
        return [], {}

    m_ym = _YM.match(partition)
    if m_ym:
        return ["ano", "mes"], {"ano": m_ym["ano"], "mes": m_ym["mes"]}

    m_y = _Y.match(partition)
    if m_y:
        return ["ano"], {"ano": m_y["ano"]}

    return ["particao"], {"particao": partition}


def drop_partition_columns(frame: pl.DataFrame, part_keys: list[str]) -> pl.DataFrame:
    """Tira do payload as colunas que repetem uma chave de partição Hive.

    O valor já está no caminho (``ano=2022/mes=07``). O DuckDB não diferencia
    maiúsculas: uma coluna ``ANO`` no arquivo sombreia a partição ``ano`` e a
    leitura devolve nulo. O lake não duplica colunas de partição no Parquet.
    """
    keys = {k.lower() for k in part_keys}
    drop = [c for c in frame.columns if c.lower() in keys]
    return frame.drop(drop) if drop else frame


class DatasetNaoDeclaradoError(LakeError):
    """Um arquivo levaria a um dataset que o conversor não declara."""


#: Variantes de granularidade que o conversor pode gravar, além do dataset de cada
#: grupo: ``grupo -> {chaves de partição -> sufixo}``. Em ``drones`` e ``rab`` o
#: histórico é mensal e o cadastro vigente (``-atual-csv``) não tem período.
#: Qualquer outra combinação é erro (``DatasetNaoDeclaradoError``), não um dataset
#: novo criado em silêncio. Declarar uma variante exige a página dela.
_VARIANTES_POR_GRUPO: dict[str, dict[tuple[str, ...], str]] = {
    "drones": {(): "-atual"},
    "rab": {(): "-atual"},
}

#: Ids de variante que o conversor pode gravar e que ``datasets()`` não declara.
VARIANTES_DECLARADAS: frozenset[str] = frozenset(
    grupo + sufixo
    for grupo, variantes in _VARIANTES_POR_GRUPO.items()
    for sufixo in variantes.values()
)


def known_outputs() -> frozenset[str]:
    """Todos os ids de dataset que o conversor pode gravar: declarados e variantes."""
    return frozenset(LakeConverter().datasets()) | VARIANTES_DECLARADAS


def dataset_for_granularity(group: str, part_keys: list[str], finest: int) -> str:
    """Dataset de um arquivo num grupo que mistura granularidades.

    Uma tabela Hive precisa da mesma profundidade de partições em todos os arquivos.
    Em ``drones`` e ``rab`` o histórico é mensal (``_2022-08``) e o cadastro vigente
    (``-atual-csv``) não tem período: o histórico fica com o nome do grupo e o
    cadastro vai para ``<grupo>-atual``.

    Raises:
        DatasetNaoDeclaradoError: se o arquivo é mais grosso que o mais fino do
            grupo e a combinação não está em ``_VARIANTES_POR_GRUPO``.
    """
    if len(part_keys) >= finest:
        return group
    suffix = _VARIANTES_POR_GRUPO.get(group, {}).get(tuple(part_keys))
    if suffix is None:
        raise DatasetNaoDeclaradoError(
            f"grupo '{group}': arquivo com partições {part_keys or 'nenhuma'} "
            f"levaria a um dataset que o conversor não declara; as variantes "
            f"conhecidas são {sorted(VARIANTES_DECLARADAS)}. Declare a variante "
            "(com página em docs/datasets) antes de convertê-la"
        )
    return group + suffix


@dataclass(frozen=True)
class Routed:
    """Um arquivo bruto e o dataset/partição que ``convert`` lhe dá."""

    path: Path
    dataset_id: str
    partition_keys: list[str]
    partition_values: dict[str, str]
    # Arquivos byte a byte iguais a este, que não são tabela própria (ver
    # :func:`fold_twins`): o conversor não os lê e o inventário os dá como gêmeos.
    twins: tuple[Path, ...] = ()
    # sha256 do arquivo, quando o roteamento já o calculou (não calcular de novo).
    sha256: str | None = None
    # O arquivo levaria a um dataset que o conversor não declara: ``convert`` conta
    # o erro e não grava; o inventário o deixa sem destino. Os demais arquivos do
    # grupo seguem normalmente.
    error: str | None = None


def fold_twins(routed: list[Routed]) -> tuple[list[Routed], list[Path], list[Path]]:
    """Separa os arquivos sem sufixo de anexo que não são tabela.

    Versões antigas do fetcher gravavam os anexos de uma partição no mesmo nome
    (``<base>_<AAAA-MM>``, sem o slug): o que ficou é o último baixado, byte a
    byte igual a um dos anexos (conferido pelo sha256 dos manifests de 284 meses).
    Convertê-lo duplica as linhas desse anexo no lake. Numa partição que tem
    anexos, o arquivo sem sufixo é:

    * **gêmeo**, se o sha256 é o de um anexo (não é lido; o anexo o registra em
      ``twins``);
    * **superado**, se não é o de nenhum: é uma versão antiga de um anexo que foi
      revisado depois (um aviso vai para o log) e também não é convertido.

    Só numa partição sem nenhum anexo o arquivo sem sufixo é uma tabela.

    Returns:
        Os itens que ficam (cada anexo com seus ``twins`` e o ``sha256`` já
        calculado), os gêmeos e os superados.
    """
    by_partition: dict[tuple[str, tuple], list[Routed]] = defaultdict(list)
    for item in routed:
        key = (item.dataset_id, tuple(item.partition_values.items()))
        by_partition[key].append(item)

    kept: list[Routed] = []
    twins: list[Path] = []
    superseded: list[Path] = []
    for items in by_partition.values():
        annexes = [i for i in items if parse_filename(i.path)["slug"]]
        bare = [i for i in items if not parse_filename(i.path)["slug"]]
        if not annexes or not bare:
            kept.extend(items)
            continue
        digests = {i.path: sha256_file(i.path) for i in annexes}
        owners: dict[str, Routed] = {}
        for item in sorted(annexes, key=lambda i: i.path):
            owners.setdefault(digests[item.path], item)
        folded: dict[Path, list[Path]] = defaultdict(list)
        for item in bare:
            owner = owners.get(sha256_file(item.path))
            if owner is not None:
                folded[owner.path].append(item.path)
                twins.append(item.path)
            else:
                superseded.append(item.path)
                logger.warning(
                    "%s: sem sufixo de anexo e diferente de todos os anexos de "
                    "%s: versão antiga de um anexo revisado; não é convertido",
                    item.path.name,
                    "/".join(item.partition_values.values()),
                )
        kept.extend(
            replace(i, twins=tuple(folded.get(i.path, ())), sha256=digests[i.path])
            for i in annexes
        )
    return sorted(kept, key=lambda i: i.path), sorted(twins), sorted(superseded)


def route_group(
    group: str, src_group_dir: Path
) -> tuple[list[Routed], list[tuple[Path, str]]]:
    """Roteia os arquivos de um grupo: os convertidos e os ignorados, com motivo.

    Regra única de :meth:`LakeConverter.convert` e :meth:`LakeConverter.inventory`:
    um arquivo por conteúdo (:func:`pick_one_format`), partições pelo nome
    (:func:`resolve_partitions`) e dataset pela granularidade do grupo
    (:func:`dataset_for_granularity`). Os arquivos descartados voltam com o
    motivo do inventário: ``"gemeo"`` (mesmo conteúdo em outro formato),
    ``"nao_tabular"`` (formato que o leitor não abre) ou ``"superado"``
    (versão anterior do mesmo formato). Nos grupos por tabela, numa partição com
    anexos, o arquivo sem sufixo de anexo volta como ``"gemeo"`` se copia um anexo
    e como ``"superado"`` se não (ver :func:`fold_twins`). Os arquivos que o
    catálogo coleta só para o acervo (:func:`_slugs_so_acervo`, ``lake=False`` nos
    ``EXTRA_FILES``) não são lidos e voltam como ``"gemeo"``, o motivo mais próximo
    do conjunto fechado do core.

    Um arquivo tabular que levaria a um dataset fora da lista (ver
    :data:`VARIANTES_DECLARADAS`) volta em ``routed`` com ``error`` preenchido, no
    dataset do grupo; os demais arquivos do grupo são roteados normalmente.
    """
    preferred = spec_for(group).get("formatos")
    files = raw_files(src_group_dir)
    only_archive = [
        p for p in files if parse_filename(p)["slug"] in _slugs_so_acervo(group)
    ]
    files = [p for p in files if p not in only_archive]
    best = _best_by_base(files, preferred)

    chosen = sorted(path for _, _, path in best.values())
    resolved = [(f, *resolve_partitions(parse_filename(f))) for f in chosen]
    # Só os arquivos tabulares decidem a granularidade e têm dataset por ela: um
    # PDF ou mapa sem período no nome não pode criar a variante ``<grupo>-atual``.
    finest = max((len(keys) for f, keys, _ in resolved if is_tabular(f)), default=0)
    routed: list[Routed] = []
    for path, keys, vals in resolved:
        dataset_id, error = group, None
        if is_tabular(path):
            try:
                dataset_id = dataset_for_granularity(group, keys, finest)
            except DatasetNaoDeclaradoError as exc:
                error = f"{path.name}: {exc}"
        routed.append(
            Routed(
                path=path,
                dataset_id=dataset_id,
                partition_keys=keys,
                partition_values=vals,
                error=error,
            )
        )

    twins: list[Path] = []
    stale: list[Path] = []
    if group in _GRUPOS_POR_TABELA:
        com_erro = [i for i in routed if i.error]
        routed, twins, stale = fold_twins([i for i in routed if not i.error])
        routed = sorted([*routed, *com_erro], key=lambda i: i.path)

    routed_paths = {item.path for item in routed}
    folded_paths = {*twins, *stale}
    ignored: list[tuple[Path, str]] = [
        (path, "gemeo") for path in (*twins, *only_archive)
    ]
    ignored += [(path, "superado") for path in stale]
    for path in files:
        if path in routed_paths or path in folded_paths:
            continue
        if not is_tabular(path):
            ignored.append((path, "nao_tabular"))
            continue
        chosen_path = best[_format_rank(path, preferred)[0]][2]
        reason = (
            "gemeo" if chosen_path.suffix.lower() != path.suffix.lower() else "superado"
        )
        ignored.append((path, reason))
    return routed, ignored


def _format_twins(
    group: str, routed: list[Routed], ignored: list[tuple[Path, str]]
) -> dict[Path, list[Path]]:
    """Os gêmeos de formato de cada arquivo escolhido: ``escolhido -> [gêmeos]``.

    Só o que :func:`_best_by_base` descartou por ser o mesmo conteúdo noutro formato
    (``-csv``/``-json``): motivo ``"gemeo"``, mesma base e extensão diferente. Ficam
    de fora os arquivos só do acervo (``lake=False`` em ``EXTRA_FILES``), que também
    voltam como ``"gemeo"`` mas não são o mesmo dado de nenhum arquivo, e os grupos
    por tabela, onde o gêmeo é a cópia byte a byte sem sufixo de anexo (já trocada
    por ``write_group``).
    """
    if group in _GRUPOS_POR_TABELA:
        return {}
    preferred = spec_for(group).get("formatos")
    so_acervo = _slugs_so_acervo(group)
    by_base = {_format_rank(item.path, preferred)[0]: item.path for item in routed}
    twins: dict[Path, list[Path]] = {}
    for path, reason in ignored:
        if reason != "gemeo" or parse_filename(path)["slug"] in so_acervo:
            continue
        chosen = by_base.get(_format_rank(path, preferred)[0])
        if chosen is None or chosen.suffix.lower() == path.suffix.lower():
            continue
        twins.setdefault(chosen, []).append(path)
    return twins


def _remove_format_twin_outputs(
    writer: LakeWriter,
    item: Routed,
    twins: list[Path],
    result: ConvertResult,
) -> None:
    """Apaga o Parquet que um gêmeo de formato do arquivo escolhido deixou no lake.

    Versões antigas do conversor escolhiam outro formato (CSV antes da preferência
    por JSON, ou o contrário) e gravaram o Parquet do gêmeo com outra chave de
    arquivo (``...-csv`` x ``...-json``), de modo que o lake ficou com o mesmo
    conteúdo duas vezes. Chamada só depois de o Parquet do escolhido ter sido
    gravado ou conferido em dia. Só sai o Parquet da mesma pasta de partição cuja
    chave é a do gêmeo (ou ``<chave>__<aba>``) e cujo rodapé confere: mesmo
    ``source_id`` e ``dataset_id`` e ``origin_file`` com a chave do gêmeo, de
    qualquer versão: o Parquet do gêmeo pode ter vindo de uma versão do bruto mais
    antiga que a vigente (``...-csv@20261207.csv`` quando o vigente é ``@20261214``).
    Um que não dá para apagar vira aviso e a conversão segue.
    """
    folder = writer.dataset_dir.joinpath(
        *(f"{k}={v}" for k, v in item.partition_values.items())
    )
    if not folder.is_dir():
        return
    keys = {file_key(t) for t in twins} - {file_key(item.path)}
    descriptor = writer.descriptor
    with dataset_lock(writer.dataset_dir):
        for key in sorted(keys):
            for path in sorted(folder.glob(f"{glob.escape(key)}*.parquet")):
                try:
                    meta = pq.ParquetFile(path).metadata.metadata or {}
                except (OSError, ArrowException):
                    continue
                footer = {k.decode(): v.decode() for k, v in meta.items()}
                owner = footer.get(META_FILE_KEY)
                if owner != key and not (owner or "").startswith(f"{key}__"):
                    continue
                if (
                    footer.get("quantilica.source_id") != descriptor.source_id
                    or footer.get("quantilica.dataset_id") != descriptor.dataset_id
                    or file_key(footer.get("quantilica.origin_file") or "") != key
                ):
                    continue
                try:
                    path.unlink()
                except OSError as exc:
                    result.warnings.append(
                        f"{path.name}: não foi possível apagar o gêmeo de formato "
                        f"de {item.path.name} ({exc})"
                    )
                    continue
                result.warnings.append(
                    f"{path.name}: removido, gêmeo de formato de {item.path.name} "
                    "(mesmo conteúdo noutro formato, de uma versão anterior)"
                )


def _origin_sha(path: Path) -> str | None:
    """O ``origin_sha256`` do rodapé de um Parquet de um arquivo por bruto."""
    try:
        meta = pq.ParquetFile(path).metadata.metadata or {}
    except Exception:  # noqa: BLE001 - ausente ou danificado: sem origem conhecida
        return None
    value = meta.get(META_ORIGIN_SHA.encode())
    return value.decode() if value else None


def _read_table(
    group: str,
    spec: dict[str, Any],
    raw_file: Path,
    part_keys: list[str],
    partitions: dict[str, str] | None = None,
) -> pl.DataFrame:
    """O arquivo bruto de uma tabela como texto, com os cabeçalhos da fonte.

    Os mesmos passos de :meth:`LakeConverter.convert` para os outros grupos: leitura,
    conferência estrutural (cabeçalho conhecido, período do nome) e retirada das
    colunas de partição. Os nomes e os tipos finais são do contrato do dataset
    (:func:`conformar`).
    """
    with ExitStack() as stack:
        source_path = raw_file
        if group in GRUPOS_DATASAS:
            return _read_datasas(group, spec, raw_file, part_keys, partitions or {})
        if raw_file.suffix.lower() in (".zip", ".7z"):
            source_path = stack.enter_context(extracted_data(raw_file))
        if group in GRUPOS_TARIFAS:
            period = partitions or {}
            data = ler_tarifas(
                source_path, group, int(period["ano"]), int(period["mes"]), spec
            )
            return drop_partition_columns(data, part_keys)
        data = read_file(source_path, spec)
        if isinstance(data, dict):
            raise LakeError(f"{raw_file.name}: várias abas não cabem numa tabela só")
        norm = renomear_cabecalhos(group, normalize_dtypes(data, spec))
        norm = corrigir_milhar_pmd(group, norm)
        norm = preservar_texto_original(group, norm)
        return drop_partition_columns(norm, part_keys)


def _read_datasas(
    group: str,
    spec: dict[str, Any],
    raw_file: Path,
    part_keys: list[str],
    partitions: dict[str, str],
) -> pl.DataFrame:
    """O arquivo bruto de um tema do DataSAS como texto, com os cabeçalhos da fonte.

    Microdados: um ZIP por mês (o ``.txt`` é extraído para uma pasta que some ao
    fim da leitura). Voos em frequências: um CSV por dia, com o dia do nome em
    ``dt_arquivo``.
    """
    if group == GRUPO_VOOS_FREQUENCIAS:
        meta = parse_filename(raw_file)
        if meta["day"] is None:
            raise LakeError(f"{raw_file.name}: o nome do arquivo não traz o dia")
        try:
            dia = dt.date(int(partitions["ano"]), int(partitions["mes"]), meta["day"])
        except ValueError as exc:
            raise LakeError(f"{raw_file.name}: dia inválido no nome ({exc})") from exc
        data = ler_voos_frequencias(raw_file, dia, spec)
    else:
        with txt_do_zip(raw_file) as txt:
            data = ler_microdados(
                txt,
                group,
                int(partitions["ano"]),
                int(partitions["mes"]),
                spec,
                nome=raw_file.name,
            )
    return drop_partition_columns(data, part_keys)


def conformar(dataset_id: str, frame: pl.DataFrame, part_keys: list[str]) -> Conformed:
    """Tipa e renomeia ``frame`` (texto, cabeçalhos da fonte) pelo contrato do dataset.

    Raises:
        TiposError: Coluna da fonte que o contrato não declara, ou valor que não
            converte além da tolerância do contrato (mensagem do motor, completa).
    """
    return conform_polars(frame, contrato(dataset_id), partition_keys=part_keys)


def _membro(
    dataset_id: str,
    raw_file: Path,
    digest: str,
    leitura: Callable[[], pl.DataFrame],
    part_keys: list[str],
    *,
    key: str | None = None,
) -> GroupMember:
    """O membro de um grupo, cujos dados saem tipados pelo contrato do dataset.

    ``leitura`` devolve o arquivo como texto (:func:`_read_table`); o contrato casa os
    cabeçalhos, converte os tipos e conta o que virou nulo por falha de cast. A
    leitura só roda para o membro que o ``write_group`` precisa regravar (um membro
    em dia no Parquet do mês não é lido). Como a contagem das falhas só existe depois
    da leitura, o membro leva os dicionários que a função de dados preenche; o
    ``write_group`` os lê ao montar a entrada do membro, depois de chamá-la.
    """
    cast_nulls: dict[str, int] = {}
    cast_report: dict[str, Any] = {}
    missing: list[str] = []

    def dados() -> pl.DataFrame:
        conformado = conformar(dataset_id, leitura(), part_keys)
        cast_nulls.update(conformado.cast_nulls)
        cast_report.update(conformado.cast_report)
        missing.extend(conformado.missing)
        data = conformado.data
        assert isinstance(data, pl.DataFrame)
        return data

    return GroupMember(
        raw_file,
        dados,
        key=key,
        sha256=digest,
        contract=contrato(dataset_id),
        cast_nulls=cast_nulls,
        cast_report=cast_report,
        missing_columns=missing,
    )


class LakeConverter:
    """Converter registered under the ``quantilica.lake`` entry point."""

    source_id = SOURCE_ID

    def datasets(self) -> list[str]:
        """Dataset ids this converter writes to the lake."""
        return sorted(k for k in ALL_GROUP_KEYS if k in _GROUP_DIRS)

    def convert(
        self,
        input_dir: Path,
        lake_dir: Path,
        *,
        datasets: list[str] | None = None,
        force: bool = False,
    ) -> ConvertResult:
        """Convert raw ANAC files into ``lake_dir``.

        Args:
            input_dir: Root directory containing raw ANAC files.
            lake_dir: Root of the lake.
            datasets: Optional list of group names or aliases to convert.
            force: Reconvert even if sha256 already matches in the lake.

        Returns:
            ConvertResult: Files converted, skipped, and error messages.
        """
        input_dir = Path(input_dir)
        lake_dir = Path(lake_dir)
        result = ConvertResult()
        if not input_dir.is_dir():
            result.errors.append(f"diretório '{input_dir}' não existe")
            return result

        target_groups: list[str] = []
        if datasets:
            for d in datasets:
                resolved = resolve_group(d) or d
                if resolved in _GROUP_DIRS and resolved not in target_groups:
                    target_groups.append(resolved)
                elif resolved not in _GROUP_DIRS:
                    result.errors.append(f"dataset desconhecido: {d}")
            if result.errors:
                return result
        else:
            target_groups = self.datasets()

        writers: dict[str, LakeWriter] = {}

        for group in target_groups:
            src_group_dir = input_dir / _GROUP_DIRS[group]
            if not src_group_dir.exists():
                continue

            spec = spec_for(group)
            try:
                routed, ignored = route_group(group, src_group_dir)
            except OSError as exc:
                # o roteamento hasheia os arquivos sem sufixo de anexo (fold_twins)
                result.errors.append(f"{src_group_dir.name}: {exc}")
                continue

            # arquivo que levaria a dataset não declarado: erro dele, os demais seguem
            for item in routed:
                if item.error:
                    result.errors.append(item.error)
            routed = [item for item in routed if not item.error]

            twins_of = _format_twins(group, routed, ignored)

            if group == GRUPO_VOOS_FREQUENCIAS:
                self._convert_diario(group, spec, routed, lake_dir, force, result)
                continue
            if (
                group in _GRUPOS_POR_TABELA
                or group in GRUPOS_TARIFAS
                or group in GRUPOS_DATASAS
            ):
                self._convert_tables(group, spec, routed, lake_dir, force, result)
                continue

            for item in routed:
                raw_file = item.path
                part_keys = item.partition_keys
                part_vals = item.partition_values
                dataset_id = item.dataset_id

                writer_key = f"{dataset_id}:" + ",".join(part_keys)
                if writer_key not in writers:
                    writers[writer_key] = LakeWriter(
                        lake_dir / SOURCE_ID / dataset_id,
                        DatasetDescriptor(
                            source_id=SOURCE_ID,
                            dataset_id=dataset_id,
                            alias=dataset_id,
                            partition_keys=part_keys,
                            partition_types=partition_types_for(part_keys),
                            schema_version=SCHEMA_VERSION,
                        ),
                        force=force,
                    )
                writer = writers[writer_key]

                # Em dia no lake: nem extrai o ZIP/7z nem lê o arquivo (o sha256
                # vem do sidecar). Planilha de várias abas grava uma chave por
                # aba, então nunca bate aqui e segue para a leitura.
                try:
                    em_dia = writer.is_current(
                        raw_file,
                        partitions=part_vals,
                        origin_outputs=_saidas_declaradas(group, raw_file, part_vals),
                        contract=contrato(dataset_id),
                    )
                except Exception as exc:  # noqa: BLE001
                    # sha256 ou rodapé ilegível (E/S de montagem de rede): o caminho
                    # completo tenta ler e reporta o erro do arquivo.
                    logger.debug("%s: conferência no lake falhou (%s)", raw_file, exc)
                    em_dia = False
                if em_dia:
                    result.skipped += 1
                    if item.path in twins_of:
                        _remove_format_twin_outputs(
                            writer, item, twins_of[item.path], result
                        )
                    continue

                # A pasta de extração (a raiz, subpastas incluídas) some ao
                # sair do ``with``, em sucesso e em erro.
                with ExitStack() as stack:
                    source_path = raw_file
                    if raw_file.suffix.lower() in (".zip", ".7z"):
                        try:
                            source_path = stack.enter_context(extracted_data(raw_file))
                        except Exception as exc:
                            result.errors.append(
                                f"{raw_file.name}: erro na descompressão: {exc}"
                            )
                            continue

                    try:
                        data = read_file(source_path, spec)
                        frames = (
                            list(data.items())
                            if isinstance(data, dict)
                            else [(None, data)]
                        )

                        for sheet, frame in frames:
                            norm = normalize_dtypes(frame, spec)
                            norm = renomear_cabecalhos(dataset_id, norm)
                            norm = corrigir_milhar_pmd(dataset_id, norm)
                            norm = preservar_texto_original(dataset_id, norm)
                            norm = drop_partition_columns(norm, part_keys)
                            # Use sheet as file_key suffix if multi-sheet
                            file_key_override = None
                            if sheet is not None:
                                file_key_override = composite_file_key(raw_file, sheet)

                            written = writer.write_polars(
                                norm,
                                raw_file,
                                partitions=part_vals,
                                file_key_name=file_key_override,
                                contract=contrato(dataset_id),
                                converter=f"anac-fetcher {__version__}",
                                origin_outputs=_saidas_declaradas(
                                    group, raw_file, part_vals, file_key_override
                                ),
                            )
                            if written.status == "skipped":
                                result.skipped += 1
                            else:
                                result.converted += 1

                    except (
                        LakeError,
                        OSError,
                        pl.exceptions.PolarsError,
                        Exception,
                    ) as exc:
                        result.errors.append(f"{raw_file.name}: {_uma_linha(exc)}")
                        continue

                # Só aqui o Parquet do escolhido está gravado: o do gêmeo sai.
                if item.path in twins_of:
                    _remove_format_twin_outputs(
                        writer, item, twins_of[item.path], result
                    )

        return result

    @staticmethod
    def _convert_diario(
        group: str,
        spec: dict[str, Any],
        routed: list[Routed],
        lake_dir: Path,
        force: bool,
        result: ConvertResult,
    ) -> None:
        """Escreve cada mês de um conjunto diário como um grupo de ``write_group``.

        Um arquivo bruto por dia, um Parquet por mês (``ano=/mes=``) com um membro
        por dia: o ``_origem`` e o rodapé dizem de que dia veio cada linha. A leitura
        é arquivo a arquivo (a função de cada membro só roda para o dia que mudou, e
        o ano nunca é acumulado), mas a memória **cresce com o mês**: medido, 0,35 GB
        para 1 dia e 1,3 GB para 30 dias de 65 mil linhas (229 MB e 477 MB com 10 mil
        linhas por dia).
        """
        por_mes: dict[tuple[tuple[str, str], ...], list[Routed]] = defaultdict(list)
        for item in routed:
            por_mes[tuple(item.partition_values.items())].append(item)
        writers: dict[str, LakeWriter] = {}
        with ExitStack() as sessions:
            for itens in (por_mes[k] for k in sorted(por_mes)):
                primeiro = itens[0]
                writer_key = f"{primeiro.dataset_id}:" + ",".join(
                    primeiro.partition_keys
                )
                if writer_key not in writers:
                    writers[writer_key] = LakeWriter(
                        lake_dir / SOURCE_ID / primeiro.dataset_id,
                        DatasetDescriptor(
                            source_id=SOURCE_ID,
                            dataset_id=primeiro.dataset_id,
                            alias=primeiro.dataset_id,
                            partition_keys=primeiro.partition_keys,
                            partition_types=partition_types_for(
                                primeiro.partition_keys
                            ),
                            schema_version=SCHEMA_VERSION,
                        ),
                        force=force,
                    )
                    sessions.enter_context(writers[writer_key].session())
                writer = writers[writer_key]
                periodo = "".join(primeiro.partition_values.values())
                group_key = f"{primeiro.dataset_id}_{periodo}"
                membros: list[GroupMember] = []
                for item in sorted(itens, key=lambda i: i.path):
                    try:
                        digest = item.sha256 or sha256_file(item.path)
                    except OSError as exc:
                        result.errors.append(f"{item.path.name}: {exc}")
                        continue
                    membros.append(
                        _membro(
                            group,
                            item.path,
                            digest,
                            lambda i=item: _read_table(
                                group,
                                spec,
                                i.path,
                                i.partition_keys,
                                i.partition_values,
                            ),
                            item.partition_keys,
                        )
                    )
                if not membros:
                    continue
                options = {"partitions": primeiro.partition_values, **_versoes(group)}
                try:
                    current = writer.is_current_group(group_key, membros, **options)
                    written = writer.write_group(
                        group_key,
                        membros,
                        converter=f"anac-fetcher {__version__}",
                        **options,
                    )
                except Exception as exc:
                    result.errors.append(f"{group_key}: {_uma_linha(exc)}")
                    continue
                if current or written.status == "skipped":
                    result.skipped += len(membros)
                else:
                    result.converted += len(written.written)
                    result.skipped += len(written.kept)

    @staticmethod
    def _convert_tables(
        group: str,
        spec: dict[str, Any],
        routed: list[Routed],
        lake_dir: Path,
        force: bool,
        result: ConvertResult,
    ) -> None:
        """Escreve cada tabela (anexo) do mês como um grupo de ``write_group``.

        Um anexo é um membro só: o grupo existe para ter o arquivo do mês com
        proveniência (``_origem``, rodapé) e para trocar, na migração, os
        Parquets antigos (o do próprio anexo e o da cópia sem sufixo) pelo novo.
        """
        writers: dict[str, LakeWriter] = {}
        partition_info: dict[tuple, tuple[Path, dict[str, Any], set[str]]] = {}
        # Uma conexão DuckDB por writer para os anexos da conversão
        # (``LakeWriter.session()``), em vez de uma por grupo; fecha ao fim do laço.
        with ExitStack() as sessions:
            for item in routed:
                raw_file = item.path
                writer_key = f"{item.dataset_id}:" + ",".join(item.partition_keys)
                if writer_key not in writers:
                    writers[writer_key] = LakeWriter(
                        lake_dir / SOURCE_ID / item.dataset_id,
                        DatasetDescriptor(
                            source_id=SOURCE_ID,
                            dataset_id=item.dataset_id,
                            alias=item.dataset_id,
                            partition_keys=item.partition_keys,
                            partition_types=partition_types_for(item.partition_keys),
                            schema_version=SCHEMA_VERSION,
                        ),
                        force=force,
                    )
                    sessions.enter_context(writers[writer_key].session())
                writer = writers[writer_key]

                meta = parse_filename(raw_file)
                period = "".join(item.partition_values.values())
                slug = meta["slug"]
                group_key = "_".join(
                    part for part in (item.dataset_id, period, slug) if part
                )
                # Parquets de um por arquivo bruto que este grupo substitui: o do
                # anexo, o de cada cópia e o do nome sem sufixo, que as versões
                # antigas gravavam. Só saem se o sha256 de origem for o do anexo.
                replaces = {file_key(raw_file), *(file_key(t) for t in item.twins)}
                folder = writer.dataset_dir.joinpath(
                    *(f"{k}={v}" for k, v in item.partition_values.items())
                )
                try:
                    digest = item.sha256 or sha256_file(raw_file)
                except OSError as exc:
                    result.errors.append(f"{raw_file.name}: {exc}")
                    continue
                if slug and meta["year"] and meta["part"]:
                    # O Parquet sem sufixo de um bruto que já saiu da visão: este anexo
                    # o reivindica se, e só se, a origem dele for este arquivo.
                    legacy = f"{meta['base_id']}_{meta['year']}-{meta['part']:02d}"
                    if _origin_sha(folder / f"{legacy}.parquet") == digest:
                        replaces.add(legacy)
                # Só os que existem: o writer avisa no log de cada chave sem Parquet.
                replaces = {k for k in replaces if (folder / f"{k}.parquet").is_file()}
                if slug:
                    partition_info.setdefault(
                        (item.dataset_id, tuple(item.partition_values.items())),
                        (folder, meta, set()),
                    )[2].add(digest)

                member = _membro(
                    group,
                    raw_file,
                    digest,
                    lambda raw_file=raw_file, item=item: _read_table(
                        group,
                        spec,
                        raw_file,
                        item.partition_keys,
                        item.partition_values,
                    ),
                    item.partition_keys,
                )
                options = {"partitions": item.partition_values, **_versoes(group)}
                try:
                    # Sem decodificar nada quando o mês já está no lake.
                    current = writer.is_current_group(group_key, [member], **options)
                    written = writer.write_group(
                        group_key,
                        [member],
                        converter=f"anac-fetcher {__version__}",
                        replaces=sorted(replaces),
                        **options,
                    )
                except Exception as exc:
                    result.errors.append(f"{raw_file.name}: {_uma_linha(exc)}")
                    continue
                for kept in written.not_replaced:
                    result.errors.append(
                        f"{group_key}: Parquet antigo mantido, de origem que não é o "
                        f"arquivo bruto do grupo: {kept}; as linhas dele ficam "
                        "duplicadas no mês até você removê-lo (é de uma versão "
                        "anterior do anexo)"
                    )
                if current or written.status == "skipped":
                    result.skipped += 1
                else:
                    result.converted += len(written.written)
                    result.skipped += len(written.kept)

        # O Parquet sem sufixo que nenhum anexo da partição reivindicou, de um
        # bruto que já não está na visão ou foi revisado: as linhas dele ficam
        # duplicadas com as do anexo atual.
        for folder, meta, digests in partition_info.values():
            if not (meta["year"] and meta["part"]):
                continue
            legacy = (
                folder / f"{meta['base_id']}_{meta['year']}-{meta['part']:02d}.parquet"
            )
            if legacy.is_file() and _origin_sha(legacy) not in digests:
                result.errors.append(
                    f"{legacy.name}: Parquet sem sufixo de anexo, de um arquivo que "
                    "não é nenhum dos anexos atuais (versão antiga de um anexo): "
                    f"{legacy}; remova-o, senão as linhas ficam duplicadas"
                )

    def inventory(self, input_dir: Path) -> list[Planned]:
        """Um ``Planned`` por arquivo bruto: o dataset ou o motivo de ignorar.

        Espelha a descoberta de :meth:`convert` (mesmas funções de roteamento):
        um arquivo por conteúdo e um dataset por granularidade. Arquivos que o
        leitor não abre (PDF, imagens, documentos, mapas) vêm como
        ``"nao_tabular"``; os gêmeos de outro formato como ``"gemeo"``; as
        versões anteriores do mesmo formato como ``"superado"``; os arquivos que o
        catálogo coleta só para o acervo (``lake=False`` em ``EXTRA_FILES``) e as
        pastas históricas redundantes preservadas no bruto (como
        ``dados-estatisticos-resumo-anual``, redundante com ``dados-estatisticos``)
        vêm como ``"gemeo"``, o motivo mais próximo do conjunto fechado do core.
        Sidecars ``*.manifest.json`` e restos ``*.tmp`` não entram no inventário.

        Args:
            input_dir: Raiz dos arquivos brutos da ANAC (a mesma de ``convert``).

        Returns:
            list[Planned]: Um item por arquivo, na ordem dos grupos.
        """
        # Import local: o core publicado antes do contrato não tem ``Planned``.
        from quantilica.core.lake import Planned

        input_dir = Path(input_dir)
        if not input_dir.is_dir():
            return []

        planned: list[Planned] = []
        covered: set[Path] = set()
        for group in self.datasets():
            src_group_dir = input_dir / _GROUP_DIRS[group]
            if not src_group_dir.is_dir():
                continue
            routed, ignored = route_group(group, src_group_dir)
            for item in routed:
                covered.add(item.path)
                if item.error:
                    # sem destino: o arquivo cai na lacuna apontada pela auditoria
                    # (sem dataset nem motivo), com o erro no log
                    logger.error("%s", item.error)
                    planned.append(Planned(item.path))
                elif is_tabular(item.path):
                    planned.append(Planned(item.path, dataset=item.dataset_id))
                else:
                    planned.append(Planned(item.path, skip_reason="nao_tabular"))
            for path, reason in ignored:
                covered.add(path)
                planned.append(Planned(path, skip_reason=reason))

        # Pastas históricas preservadas no bruto que duplicam outro dataset do lake:
        # nenhum arquivo é apagado, mas o inventário os marca como "gemeo".
        for folder in _PASTAS_REDUNDANTES_SO_ACERVO:
            archive_dir = input_dir / folder
            if not archive_dir.is_dir():
                continue
            for path in raw_files(archive_dir):
                covered.add(path)
                planned.append(Planned(path, skip_reason="gemeo"))

        # Fora dos diretórios de grupo o conversor não procura nada. O não
        # tabular é documentação; o tabular fica sem destino para a auditoria
        # apontar a lacuna em vez de supor um Parquet que nunca existirá.
        for path in sorted(input_dir.rglob("*")):
            if not path.is_file() or path in covered or _is_sidecar(path):
                continue
            planned.append(
                Planned(path, skip_reason=None if is_tabular(path) else "nao_tabular")
            )
        return planned


converter = LakeConverter()
