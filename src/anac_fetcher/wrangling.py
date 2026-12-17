"""Driver de conversão de dados brutos ANAC para Parquet.

No padrão do ``anp-fetcher.wrangling``/``pdet-fetcher.wrangling``: converte
os arquivos coletados por grupo em Parquet limpo, idempotente (pula o que já
foi convertido) e com proveniência (metadados do manifest sidecar). Também
extrai o schema dos arquivos brutos para subsidiar ``DataContract``.
"""

from __future__ import annotations

import csv
import logging
from contextlib import ExitStack
from pathlib import Path
from typing import Any

try:
    import polars as pl
except ImportError as exc:
    raise ImportError(
        "anac_fetcher.wrangling requer o extra 'analysis': "
        "uv add 'anac-fetcher[analysis]' "
        "--index https://index.quantilica.com/simple/"
    ) from exc

from .contracts import CONTRACTS
from .reader import (
    _descrever_erro,
    extracted_data,
    normalize_dtypes,
    parse_filename,
    read_file,
    write_parquet,
)
from .storage import _GROUP_DIRS

logger = logging.getLogger(__name__)


DEFAULT_SPEC: dict[str, Any] = {
    "encoding": None,  # None = decide antes de ler: utf-8, latin-1 puro ou erro (misto)
    "separator": None,  # None = sniffa `;`/`,`/`\t` na primeira linha de dados
    "sheet": None,  # None = primeira aba; "all" = todas (dict); N = N-ésima
    "numeric_columns": [],
    "skip_rows": 0,
    "infer_schema_length": 0,
}

# Overrides por grupo. O padrão sãos cobre a maioria: separador sniffado,
# preâmbulo "Atualizado em:" auto-detectado e linhas ragged truncadas.
PROCESSING_SPECS: dict[str, dict[str, Any]] = {
    # O CSV desta base vem quebrado (separador '\\""' literal e o cabeçalho repetido
    # a cada registro); o JSON (NDJSON) tem os mesmos dados.
    "empresas-aereas": {"formatos": (".json", ".csv")},
    # O CSV destes dois é publicado sem linha de cabeçalho: a primeira linha de
    # dados virava os nomes das colunas (inclusive um vazio). O JSON (NDJSON)
    # tem os mesmos registros, com os nomes dos campos.
    "aero-pistas-pouso": {"formatos": (".json", ".csv")},
    "aero-posicoes-estacionamento": {"formatos": (".json", ".csv")},
    # O CSV destes dois traz a coordenada com aspas de segundos soltas dentro do campo
    # (``"22°01'50"S"``): o leitor une latitude e longitude num campo só e desloca as
    # colunas seguintes. O JSON (NDJSON) tem os mesmos registros, sem esse defeito.
    "aero-excluidos": {"formatos": (".json", ".csv")},
    "aero-helipontos-publicos": {"formatos": (".json", ".csv")},
    # Os dois conjuntos de tarifas são CSV com ';' e ficam todos como texto na
    # leitura: o decimal (vírgula ou ponto, por arquivo) é decidido em
    # ``tarifas_leitura``.
    "tarifas-aereas-domesticas": {"separator": ";"},
    "tarifas-aereas-internacionais": {"separator": ";"},
    # Os demais temas do DataSAS também são CSV com ';', lidos como texto: os tipos
    # vêm de ``leitura_datasas``.
    "dados-estatisticos-resumo-anual": {"separator": ";"},
    "dados-estatisticos-microdados-basica": {"separator": ";"},
    "dados-estatisticos-microdados-combinada": {"separator": ";"},
    "registro-servicos-aereos-frequencias": {"separator": ";"},
}


def spec_for(group: str) -> dict[str, Any]:
    """Devolve a especificação de processamento de um grupo (default + overrides).

    Args:
        group (str): O id canônico do grupo.

    Returns:
        dict[str, Any]: A especificação efetiva do grupo.
    """
    return {**DEFAULT_SPEC, **PROCESSING_SPECS.get(group, {})}


def _target_path(
    meta: dict[str, Any], group_dir: str, out_dir: Path, sheet: str | None = None
) -> Path:
    """Monta o caminho do Parquet espelhando o nome do arquivo bruto. O slug
    opcional é incluído após a partição, para que arquivos remotos distintos
    de um mesmo grupo/partição (ex.: anexos) não sobrescrevam a conversão.

    Args:
        meta (dict[str, Any]): Metadados de ``parse_filename``.
        group_dir (str): Diretório do grupo sob a raiz de saída.
        out_dir (Path): Raiz de saída.
        sheet (str | None, optional): Nome da aba (multi-sheet excel).

    Returns:
        Path: O caminho do Parquet de destino.
    """
    base = meta["base_id"]
    if sheet:
        base = f"{base}_{sheet}"
    partition = meta["partition"]
    slug = meta.get("slug")
    mod = meta["modification"]
    name = base if not partition else f"{base}_{partition}"
    if slug:
        name = f"{name}_{slug}"
    if mod:
        name = f"{name}@{mod}"
    return out_dir / group_dir / f"{name}.parquet"


def _iter_group_files(input_dir: Path, group_dir: str) -> list[Path]:
    src = input_dir / group_dir
    if not src.exists():
        logger.warning("Diretório do grupo não existe: %s", src)
        return []
    return sorted(
        p
        for p in src.iterdir()
        if p.is_file() and not p.name.endswith(".manifest.json")
    )


class ContractError(ValueError):
    """O arquivo não cumpre o ``DataContract`` do grupo (colunas ou tipos)."""


def _apply_contract(
    group: str,
    data: pl.DataFrame,
    filename: str,
) -> pl.DataFrame:
    """Aplica o DataContract do grupo: valida e casta.

    Args:
        group (str): O id canônico do grupo.
        data (pl.DataFrame): O DataFrame normalizado.
        filename (str): Nome do arquivo de origem (para a mensagem de erro).

    Returns:
        pl.DataFrame: O DataFrame com o contrato aplicado (ou inalterado, para
        grupo sem contrato).

    Raises:
        ContractError: Se faltam colunas esperadas ou o contrato não valida/casta.
            A mensagem traz as colunas esperadas e as encontradas; o arquivo não
            é gravado sem cast.
    """
    contract = CONTRACTS.get(group)
    if contract is None:
        return data
    expected = [f.name for f in contract.fields if f.required]
    missing = [name for name in expected if name not in data.columns]
    if missing:
        raise ContractError(
            f"{filename}: contrato {group} não cumprido, faltam "
            f"{len(missing)} coluna(s): {missing}; colunas esperadas: "
            f"{expected}; colunas encontradas: {list(data.columns)}"
        )
    try:
        contract.validate(data)
        return contract.cast(data)
    except Exception as exc:
        raise ContractError(
            f"{filename}: contrato {group} não cumprido ({exc}); "
            f"colunas esperadas: {expected}; colunas encontradas: "
            f"{list(data.columns)}"
        ) from exc


def convert_one(
    group: str,
    raw_file: Path,
    output_dir: Path,
) -> list[Path]:
    """Converte um único arquivo bruto do grupo em Parquet.

    Args:
        group (str): O id canônico do grupo.
        raw_file (Path): O arquivo bruto coletado.
        output_dir (Path): A raiz de saída.

    Returns:
        list[Path]: Os Parquets escritos, ou lista vazia se o arquivo foi pulado.

    Raises:
        ContractError: Se o arquivo não cumpre o contrato do grupo (nada é
            gravado para ele).
    """
    group_dir = _GROUP_DIRS[group]
    spec = spec_for(group)
    meta = parse_filename(raw_file)
    source_path = raw_file

    if raw_file.name.endswith(".manifest.json"):
        return []

    # A pasta de extração (a raiz, subpastas incluídas) some ao sair do ``with``.
    with ExitStack() as stack:
        if raw_file.suffix.lower() in (".zip", ".7z"):
            try:
                inner = stack.enter_context(extracted_data(raw_file))
            except RuntimeError as exc:
                logger.error("Falha ao descompactar %s: %s", raw_file.name, exc)
                return []
            source_path = inner
            raw_file = inner

        try:
            data = read_file(raw_file, spec)
        except Exception as exc:
            logger.error("Falha ao ler %s: %s", raw_file.name, _descrever_erro(exc))
            return []

    written: list[Path] = []
    if isinstance(data, dict):
        for sheet_name, frame in data.items():
            if frame.is_empty():
                continue
            target = _target_path(meta, group_dir, output_dir, sheet=sheet_name)
            if target.exists():
                logger.debug("Pulando %s (já convertido)", target.name)
                continue
            frame = normalize_dtypes(frame, spec)
            frame = _apply_contract(group, frame, raw_file.name)
            written.append(write_parquet(frame, target, source_path=source_path))
    else:
        target = _target_path(meta, group_dir, output_dir)
        if target.exists():
            logger.debug("Pulando %s (já convertido)", target.name)
            return []
        data = normalize_dtypes(data, spec)
        data = _apply_contract(group, data, raw_file.name)
        written.append(write_parquet(data, target, source_path=source_path))

    return written


def convert_group(groups: list[str], input_dir: Path, output_dir: Path) -> int:
    """Converte os grupos informados em Parquet (idempotente).

    Args:
        groups (list[str]): Ids canônicos dos grupos a converter.
        input_dir (Path): Diretório com os dados brutos.
        output_dir (Path): Diretório de saída dos Parquet.

    Returns:
        int: Número de arquivos Parquet escritos.

    Raises:
        ContractError: Ao fim, se algum arquivo não cumpriu o contrato do grupo
            (os demais são convertidos antes); a mensagem lista cada arquivo.
    """
    total = 0
    failures: list[str] = []
    for group in groups:
        if group not in _GROUP_DIRS:
            logger.warning("Grupo desconhecido (sem diretório): %s", group)
            continue
        for raw_file in _iter_group_files(input_dir, _GROUP_DIRS[group]):
            try:
                written = convert_one(group, raw_file, output_dir)
            except ContractError as exc:
                logger.error("%s", exc)
                failures.append(str(exc))
                continue
            total += len(written)
    if failures:
        raise ContractError(
            f"{len(failures)} arquivo(s) fora do contrato: " + " | ".join(failures)
        )
    return total


def extract_schema(
    groups: list[str],
    input_dir: Path,
    output_file: Path,
) -> None:
    """Extrai o schema (colunas/ordem/tipo) dos arquivos brutos para referência.

    Args:
        groups (list[str]): Ids canônicos dos grupos.
        input_dir (Path): Diretório com os dados brutos.
        output_file (Path): Caminho do CSV de referência a escrever.
    """
    fieldnames = ["group", "base_id", "partition", "column", "order", "dtype"]
    with open(output_file, "w", encoding="utf-8", newline="\n") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for group in groups:
            group_dir = _GROUP_DIRS.get(group)
            if not group_dir:
                continue
            spec = spec_for(group)
            for raw_file in _iter_group_files(input_dir, group_dir):
                meta = parse_filename(raw_file)
                try:
                    data = read_file(raw_file, spec)
                except Exception as exc:
                    logger.error(
                        "Falha ao ler %s: %s", raw_file.name, _descrever_erro(exc)
                    )
                    continue
                frames = (
                    list(data.items()) if isinstance(data, dict) else [(None, data)]
                )
                for _sheet, frame in frames:
                    for order, column in enumerate(frame.columns):
                        writer.writerow(
                            {
                                "group": group,
                                "base_id": meta["base_id"],
                                "partition": meta["partition"],
                                "column": column,
                                "order": order,
                                "dtype": str(frame[column].dtype),
                            }
                        )
