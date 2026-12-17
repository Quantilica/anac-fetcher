"""Extração e leitura tipada de arquivos brutos da ANAC.

Camada de conversão de dados coletados para Polars/Parquet, no padrão do
``anp-fetcher``/``pdet-fetcher`` (reader + wrangling). Lê CSV (latin-1/utf-8,
separador ``;``, decimal vírgula), JSON tabular, XLS/XLSX (via
``pl.read_excel`` + fastexcel) e arquivos ZIP/7z, normaliza dtypes e escreve
Parquet com metadados de proveniência extraídos do sidecar ``DownloadManifest``.
"""

from __future__ import annotations

import codecs
import csv
import json
import logging
import os
import re
import tempfile
from collections import Counter, deque
from collections.abc import Callable, Iterable, Iterator
from contextlib import ExitStack, contextmanager
from io import BytesIO
from itertools import chain, islice
from pathlib import Path
from typing import Any, NamedTuple

try:
    import polars as pl
    from quantilica.analytics.reader import (
        DEFAULT_BR_NA,
        normalize_brazilian_numbers,
        read_brazilian_csv,
    )
    from quantilica.analytics.writer import to_parquet
except ImportError as exc:
    raise ImportError(
        "anac_fetcher.reader requer o extra 'analysis': "
        "uv add 'anac-fetcher[analysis]' "
        "--index https://index.quantilica.com/simple/"
    ) from exc
from quantilica.core.exceptions import StorageError
from quantilica.core.files import decompress_archive, extracted_archive
from quantilica.core.manifests import DownloadManifest, read_manifest_sidecar

logger = logging.getLogger(__name__)

# Layouts do storage do anac-fetcher (o stamp @YYYYMMDD vem do Last-Modified do
# servidor e, sem ele, é a data do dia do download; o nome sem stamp só existe em
# arquivos antigos. O slug é opcional — presente quando o grupo tem vários
# arquivos remotos na mesma partição, ex. anexos):
#   {base_id}[@{YYYYMMDD}].{ext}                   (estático)
#   {base_id}_{year}[@{YYYYMMDD}].{ext}            (anual)
#   {base_id}_{year}-{part:02d}[@{YYYYMMDD}].{ext} (mensal/semestral)
#   {base_id}_{year}-{part:02d}_{slug}[@{YYYYMMDD}].{ext} (mensal com slug)
#   {base_id}_{year}-{part:02d}-{day:02d}[@{YYYYMMDD}].{ext} (diário)
# O carimbo pode levar a hora (``@YYYYMMDDTHHMMSS``): é uma segunda versão do mesmo
# dia (ver ``anac_fetcher.tarifas``).
_FILENAME_RE = re.compile(
    r"^(?P<base_id>.+?)"
    r"(?:_(?P<year>\d{4})(?:-(?P<part>\d{2})(?:-(?P<day>\d{2}))?)?"
    r"(?:_(?P<slug>[a-z0-9-]+))?)?"
    r"(?:@(?P<mod>\d{8})(?:T\d{6})?)?"
    r"\.(?P<ext>[a-z0-9]+)$"
)

_DECOMPRESSIBLE = {".zip", ".7z"}


def parse_filename(path: Path) -> dict[str, Any]:
    """Extrai metadados de um arquivo no padrão de nome do storage ANAC.

    Args:
        path (Path): O caminho do arquivo bruto.

    Returns:
        dict[str, Any]: Metadados com ``base_id``, ``year``, ``part``,
            ``partition`` (string de partição ou None), ``day`` (dia do mês dos
            arquivos diários, ou None), ``slug`` (slug do arquivo remoto ou
            None), ``modification`` (YYYYMMDD) e ``ext``. Nos arquivos diários
            ``partition`` é o mês (``AAAA-MM``): o lake agrupa por mês.
    """
    m = _FILENAME_RE.match(path.name)
    if not m:
        return {
            "filepath": path,
            "filename": path.name,
            "base_id": path.stem,
            "year": None,
            "part": None,
            "partition": None,
            "day": None,
            "slug": None,
            "modification": None,
            "ext": path.suffix.lstrip("."),
        }
    g = m.groupdict()
    year = int(g["year"]) if g["year"] else None
    part = int(g["part"]) if g["part"] else None
    mod = int(g["mod"]) if g["mod"] else None
    day = int(g["day"]) if g["day"] else None
    if part is not None:
        partition = f"{year}-{part:02d}"
    elif year is not None:
        partition = str(year)
    else:
        partition = None
    return {
        "filepath": path,
        "filename": path.name,
        "base_id": g["base_id"],
        "year": year,
        "part": part,
        "partition": partition,
        "day": day,
        "slug": g["slug"] or None,
        "modification": mod,
        "ext": g["ext"],
    }


def decompress(path: Path) -> Path:
    """Descompacta um arquivo ZIP/7z e retorna o primeiro arquivo de dados.

    A extração é delegada a ``quantilica.core.files.decompress_archive``
    (nativa para ZIP/TAR com proteção contra path traversal, fallback
    ``7z``). O contrato público do módulo é preservado: falhas de extração
    sobem como ``RuntimeError``.

    Args:
        path (Path): O caminho do arquivo compactado.

    A pasta temporária fica por conta do chamador (o core avisa com
    ``DeprecationWarning``): prefira :func:`extracted_data`.

    Returns:
        Path: O caminho do arquivo extraído (primeiro csv/xls/xlsx/json).

    Raises:
        RuntimeError: Se a extração falhar ou não produzir arquivos de dados.
    """
    logger.info("Descompactando %s", path)
    try:
        return decompress_archive(
            path, target_extensions=(".csv", ".xls", ".xlsx", ".json")
        )
    except StorageError as exc:
        raise RuntimeError(f"falha ao descompactar {path}: {exc}") from exc


@contextmanager
def extracted_data(path: Path) -> Iterator[Path]:
    """Descompacta um ZIP/7z numa pasta que sempre é removida ao sair do ``with``.

    Faz o que :func:`decompress` faz, com a pasta de extração (a raiz inteira,
    subpastas incluídas) sob a guarda de
    :func:`quantilica.core.files.extracted_archive`: some em sucesso, em exceção
    e em interrupção. O caminho devolvido só vale dentro do bloco. Falhas de
    extração sobem como ``RuntimeError``, como em :func:`decompress`.

    Args:
        path (Path): O caminho do arquivo compactado.

    Yields:
        Path: O arquivo extraído (primeiro csv/xls/xlsx/json encontrado).

    Raises:
        RuntimeError: Se a extração falhar ou não produzir arquivos de dados.
    """
    logger.info("Descompactando %s", path)
    with ExitStack() as stack:
        try:
            inner = stack.enter_context(
                extracted_archive(
                    path, target_extensions=(".csv", ".xls", ".xlsx", ".json")
                )
            )
        except StorageError as exc:
            raise RuntimeError(f"falha ao descompactar {path}: {exc}") from exc
        yield inner


# Linhas de data que a ANAC grava antes do cabeçalho. "Criado em:" aparece em
# aerodromos-heliponto-privado (e no "xls" de texto do helideck); sem ele a linha
# virava o cabeçalho de uma coluna só.
_PREAMBLE_MARKERS = ("Atualizado em:", "Criado em:")


def _preamble_rows(path: Path) -> int:
    """Conta linhas de preâmbulo no topo de arquivos CSV da ANAC.

    Alguns arquivos de dados abertos têm uma linha "Atualizado em: ..." ou
    "Criado em: ..." (com BOM opcional) antes do cabeçalho real; outros começam
    direto pelo cabeçalho (também com BOM). O BOM sozinho não é preâmbulo: só conta
    a linha que, sem o BOM, começa por um dos marcadores de :data:`_PREAMBLE_MARKERS`.

    Args:
        path (Path): O caminho do arquivo.

    Returns:
        int: Quantidade de linhas de preâmbulo (0 se o cabeçalho é a primeira linha).
    """
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            count = 0
            line = f.readline()
            while line.lstrip("\ufeff").startswith(_PREAMBLE_MARKERS):
                count += 1
                line = f.readline()
        return count
    except OSError:
        return 0


def _sniff_separator(path: Path, skip_rows: int = 0) -> str:
    """Detecta o separador da primeira linha de dados (após o preâmbulo).

    A ANAC publica CSVs com separadores diferentes (a lista de aeródromos
    em ``.xls`` é `,`; o mesmo dado em ``.csv`` é `;`).

    Args:
        path (Path): O caminho do arquivo.
        skip_rows (int, optional): Linhas de preâmbulo a pular.

    Returns:
        str: O separador mais frequente entre ``;``, `,` e ``\\t``.
    """
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            for _ in range(skip_rows):
                next(f, None)
            first_line = f.readline()
    except OSError:
        return ";"
    counts = {sep: first_line.count(sep) for sep in (";", "\t", ",")}
    return max(counts, key=counts.__getitem__) or ";"


_CHUNK_CODIFICACAO = 8 << 20
_ESCAPE_INVALIDO = re.compile("[\udc80-\udcff]")
_NAO_ASCII = re.compile("[^\x00-\x7f]")


class CodificacaoMistaError(ValueError):
    """O arquivo mistura sequências UTF-8 válidas e bytes que não são UTF-8."""


def _blocos_do_arquivo(path: Path) -> Iterator[bytes]:
    """Os bytes do arquivo, em blocos de ``_CHUNK_CODIFICACAO``."""
    with open(path, "rb") as fh:
        while bloco := fh.read(_CHUNK_CODIFICACAO):
            yield bloco


def _blocos_dos_bytes(dados: bytes) -> Iterator[memoryview]:
    """Os bytes já em memória, em blocos, sem copiá-los."""
    visao = memoryview(dados)
    for inicio in range(0, len(visao), _CHUNK_CODIFICACAO):
        yield visao[inicio : inicio + _CHUNK_CODIFICACAO]


def _contar_blocos(
    fonte: Callable[[], Iterable[bytes | memoryview]],
) -> tuple[int, int, int]:
    """Conta ``(sequências UTF-8 válidas, bytes inválidos, inválidos no fim)``.

    Cada byte inválido vira, na decodificação, um escape ``\\udc80``-``\\udcff``
    (``surrogateescape``), que nenhum texto válido contém; o resto dos caracteres
    fora do ASCII são as sequências válidas. Os "inválidos no fim" são os bytes de
    uma sequência que o arquivo deixou pela metade (truncamento).
    """
    decoder = codecs.getincrementaldecoder("utf-8")("surrogateescape")
    validas = invalidos = 0

    def somar(texto: str) -> int:
        nonlocal validas, invalidos
        if texto.isascii():
            return 0
        escapes = len(_ESCAPE_INVALIDO.findall(texto))
        invalidos += escapes
        validas += len(_NAO_ASCII.findall(texto)) - escapes
        return escapes

    for bloco in fonte():
        somar(decoder.decode(bloco))
    no_fim = somar(decoder.decode(b"", final=True))
    return validas, invalidos, no_fim


def _contar_utf8(path: Path) -> tuple[int, int]:
    """``(sequências UTF-8 multibyte válidas, bytes inválidos)`` de um arquivo."""
    validas, invalidos, _ = _contar_blocos(lambda: _blocos_do_arquivo(path))
    return validas, invalidos


def _decidir(fonte: Callable[[], Iterable[bytes | memoryview]], nome: str) -> str:
    """Decide ``"utf-8"`` ou ``"latin-1"`` para um texto dado em blocos.

    - UTF-8 estrito válido (ASCII e BOM incluídos): ``utf-8``.
    - Inválido e sem nenhuma sequência multibyte UTF-8 válida: ``latin-1`` (um
      texto em ISO-8859-1 puro).
    - Inválido, mas com sequências UTF-8 válidas: mistura as duas codificações (ou
      está truncado ou corrompido) e qualquer escolha gravaria texto errado;
      levanta :class:`CodificacaoMistaError` com as contagens.

    Não há limiar por fração: um latin-1 puro pode ter poucos bytes inválidos e
    um arquivo misto pode ter poucos válidos.
    """
    decoder = codecs.getincrementaldecoder("utf-8")("strict")
    try:
        for bloco in fonte():
            decoder.decode(bloco)
        decoder.decode(b"", final=True)
        return "utf-8"
    except UnicodeDecodeError:
        pass
    validas, invalidos, no_fim = _contar_blocos(fonte)
    if validas == 0:
        return "latin-1"
    causa = (
        "os bytes inválidos estão só no fim do arquivo, que parece truncado ou "
        "corrompido"
        if no_fim == invalidos
        else "não é UTF-8 nem ISO-8859-1 puro (ou está corrompido)"
    )
    raise CodificacaoMistaError(
        f"{nome}: codificação mista, {validas} sequências UTF-8 válidas e "
        f"{invalidos} bytes inválidos; {causa}; arquivo com erro"
    )


def _decidir_codificacao(path: Path) -> str:
    """Decide ``"utf-8"`` ou ``"latin-1"`` antes de ler o CSV, sem carregá-lo.

    Ver :func:`_decidir` para a regra.

    Raises:
        CodificacaoMistaError: Se o arquivo mistura UTF-8 e bytes inválidos.
    """
    return _decidir(lambda: _blocos_do_arquivo(path), path.name)


def _read_csv(path: Path, spec: dict[str, Any]) -> pl.DataFrame:
    """Lê um CSV da ANAC (codificação decidida antes, separador sniffado).

    A codificação (``spec["encoding"]`` ou a de :func:`_decidir_codificacao`:
    UTF-8, ou latin-1 só para um arquivo sem nenhuma sequência UTF-8 válida) vale
    para toda a leitura; um arquivo que mistura as duas é recusado.

    Args:
        path (Path): Caminho do arquivo CSV.
        spec (dict[str, Any]): Especificação de processamento do grupo.

    Returns:
        pl.DataFrame: O DataFrame lido com tipos inferidos.

    Raises:
        CodificacaoMistaError: Se o arquivo mistura UTF-8 e bytes inválidos.
    """
    with open(path, "rb") as fh:
        inicio = fh.read(_MAX_LINE_BYTES)
    if not inicio:
        raise ValueError(f"{path.name}: arquivo vazio (0 byte); nada a ler")
    if b"\n" not in inicio:
        if len(inicio) < _MAX_LINE_BYTES:
            # o arquivo inteiro cabe no limite e não tem quebra de linha: não é uma
            # linha longa, é um arquivo truncado ou só de cabeçalho
            raise ValueError(
                f"{path.name}: arquivo de {len(inicio)} bytes sem quebra de linha "
                "(só uma linha, sem registros, ou truncado); recusado"
            )
        # empresas-aereas: uma "linha" de 10 MB; o leitor de CSV consome dezenas
        # de GB antes de falhar. O arquivo é recusado, com o diagnóstico.
        raise ValueError(_descrever_linha_longa(path))
    kwargs: dict[str, Any] = {}
    skip = spec.get("skip_rows", 0) + _preamble_rows(path)
    kwargs["separator"] = spec.get("separator") or _sniff_separator(path, skip)
    kwargs["infer_schema_length"] = spec.get("infer_schema_length", 0)
    if skip:
        kwargs["skip_rows"] = skip
    forcada = spec.get("encoding")
    # A codificação é decidida antes de ler (e vale para a releitura reparada e para
    # o recuo sem aspas); um erro de leitura nunca troca de codificação.
    encoding = forcada or _decidir_codificacao(path)
    tentou_reparo = _tem_aspas_invalidas(path, kwargs["separator"], skip)
    if tentou_reparo:
        # varredura marcou o arquivo: se o reparo não terminar, nunca volta à leitura
        # estrita direta, que descartaria linhas em silêncio
        try:
            reparado = _read_csv_reparado(path, kwargs, encoding, estrito=True)
        except AspasIrreparaveisError:
            logger.warning(
                "%s: aspas malformadas e cópia reparada recusada; lendo sem aspas",
                path.name,
            )
            return _read_csv_unquoted(path, kwargs, encoding)
        if reparado is not None:
            return reparado
    try:
        return _read_csv_counting(path, encoding=encoding, decimal=",", **kwargs)
    except Exception as exc:
        if forcada is not None or isinstance(exc, _FINAL_ERRORS):
            raise
        if not tentou_reparo:
            reparado = _read_csv_reparado(path, kwargs, encoding)
            if reparado is not None:
                return reparado
        logger.warning(
            "%s: aspas malformadas (%s); lendo sem aspas", path, type(exc).__name__
        )
        return _read_csv_unquoted(path, kwargs, encoding)


_CONTROL_RUN = re.compile(r"[\x00-\x1f\x7f-\x9f]+")
_BLANK_NAME = re.compile(r"(_duplicated_\d+)?")
MAX_COLUMN_NAME = 128


def _valid_name(name: str) -> bool:
    """Nome que o lake aceita: não vazio, sem controle e com até 128 caracteres."""
    return (
        bool(name.strip())
        and len(name) <= MAX_COLUMN_NAME
        and _CONTROL_RUN.search(name) is None
    )


def _clean_columns(df: pl.DataFrame) -> pl.DataFrame:
    """Corrige só os nomes de coluna inválidos; os válidos passam como estão.

    - Controle e quebra de linha viram um espaço.
    - Nome vazio (delimitador sobrando no fim do cabeçalho, ``_duplicated_N`` do
      polars): a coluna é descartada quando não tem nenhum valor; com valores,
      ganha o nome estável ``coluna_<posição>`` (posição 1-based no arquivo).
    - Nome com mais de 128 caracteres é cortado; repetido ganha ``_2``, ``_3``.

    Espaços das pontas ou repetidos, e nomes como ``__UNNAMED__N``, não mudam.
    """
    keep: list[str] = []
    final: list[str] = []
    seen: set[str] = set()
    for pos, col in enumerate(df.columns, start=1):
        name = col
        if _BLANK_NAME.fullmatch(name.strip()):
            series = df[col]
            if series.dtype == pl.String:
                series = series.str.strip_chars().replace("", None)
            if series.null_count() == series.len():
                continue
            name = f"coluna_{pos}"
        elif not _valid_name(name):
            name = _CONTROL_RUN.sub(" ", name).strip()[:MAX_COLUMN_NAME].rstrip()
        candidate, n = name, 1
        while candidate in seen:
            n += 1
            suffix = f"_{n}"
            candidate = name[: MAX_COLUMN_NAME - len(suffix)].rstrip() + suffix
        seen.add(candidate)
        keep.append(col)
        final.append(candidate)
    out = df.select(keep)
    out.columns = final
    return out


def read_csv(path: Path, spec: dict[str, Any]) -> pl.DataFrame:
    """Lê um CSV da ANAC e devolve colunas com nomes válidos.

    Args:
        path (Path): Caminho do arquivo CSV.
        spec (dict[str, Any]): Especificação de processamento do grupo.

    Returns:
        pl.DataFrame: O DataFrame lido, passado por :func:`_clean_columns`.
    """
    return _clean_columns(_read_csv(path, spec))


# Fração máxima de valores que o recuo tolerante do NDJSON pode trocar por nulo sem
# que o arquivo vire erro (acima disso o dado está estragado, não só imperfeito).
MAX_DROPPED_FRACTION = 0.01


class DroppedRowsError(ValueError):
    """A leitura tolerante descartou valores demais (erro do arquivo)."""


def _is_ragged_error(exc: Exception) -> bool:
    """``True`` se o leitor recusou linha com mais campos que o cabeçalho."""
    return "more fields than defined" in str(exc)


def _check_dropped(
    path: Path, dropped: int, total: int, what: str, *, unit: str = "linhas"
) -> None:
    """Registra os itens afetados e falha se passam de ``MAX_DROPPED_FRACTION``.

    Raises:
        ValueError: Se ``dropped / total`` passa de ``MAX_DROPPED_FRACTION``.
    """
    if dropped <= 0:
        return
    fraction = dropped / total if total else 1.0
    if fraction > MAX_DROPPED_FRACTION:
        raise DroppedRowsError(
            f"{path.name}: {dropped} de {total} {unit} ({fraction:.1%}) {what}; "
            f"acima do limite de {MAX_DROPPED_FRACTION:.0%}, arquivo com erro"
        )
    logger.warning(
        "%s: leitura tolerante: %d de %d %s (%.2f%%) %s",
        path.name,
        dropped,
        total,
        unit,
        fraction * 100,
        what,
    )


def _scan_widths(
    path: Path,
    *,
    encoding: str,
    separator: str,
    skip_rows: int,
    quoted: bool,
) -> tuple[int, int, int] | None:
    """Mede o arquivo: ``(largura do cabeçalho, linhas de dados, largura útil)``.

    Só roda quando o leitor estrito recusou o arquivo. A largura útil é a maior
    posição (1-based) de campo não vazio em qualquer linha, nunca menos que a do
    cabeçalho: separador sobrando no fim da linha não alarga nada. ``None`` se a
    medida não foi possível (campo maior que o limite do ``csv``).
    """
    rows = 0
    try:
        with open(path, encoding=encoding, errors="replace", newline="") as fh:
            for _ in range(skip_rows):
                fh.readline()
            reader = (
                csv.reader(fh, delimiter=separator)
                if quoted
                else csv.reader(fh, delimiter=separator, quoting=csv.QUOTE_NONE)
            )
            header = next(reader, None)
            if header is None:
                return 0, 0, 0
            width = len(header)
            useful = width
            for record in reader:
                if not record:
                    continue
                rows += 1
                if len(record) > useful:
                    for pos in range(len(record), useful, -1):
                        if record[pos - 1].strip():
                            useful = pos
                            break
    except (csv.Error, OSError):
        return None
    return width, rows, useful


# Teto de colunas do CSV alargado para guardar todos os campos de uma linha. O
# maior caso conhecido (RAB 2020-04) passa de 33 para 43 colunas; acima disso o
# arquivo está estragado, não só imperfeito.
MAX_WIDENED_COLUMNS = 200


class WideRowsError(ValueError):
    """Uma linha tem campos demais para ser lida sem descartar conteúdo."""


# Erros do arquivo: não adianta tentar outra codificação ou o recuo sem aspas.
def _descrever_erro(exc: Exception) -> str:
    """Texto do erro para o log: as exceções do Polars trazem o registro lido.

    A mensagem de um ``ComputeError`` do leitor de CSV cita o conteúdo do campo
    que não pôde ser lido (nomes, documentos), então só o tipo vai ao log.
    """
    if isinstance(exc, pl.exceptions.PolarsError):
        return type(exc).__name__
    return str(exc)


class AspasIrreparaveisError(ValueError):
    """O arquivo tem aspas inválidas e a cópia reparada também foi recusada."""


_FINAL_ERRORS = (DroppedRowsError, WideRowsError)


_WIDE_BATCH = 50_000


def _unique_names(names: list[str]) -> list[str]:
    """Repete o que o polars faz com nomes iguais: ``nome``, ``nome_duplicated_0``..."""
    seen: dict[str, int] = {}
    out: list[str] = []
    for name in names:
        if name in seen:
            candidate = f"{name}_duplicated_{seen[name]}"
            while candidate in seen:
                seen[name] += 1
                candidate = f"{name}_duplicated_{seen[name]}"
            seen[name] += 1
            seen[candidate] = 0
            out.append(candidate)
        else:
            seen[name] = 0
            out.append(name)
    return out


def _read_wide(
    path: Path,
    width: int,
    *,
    encoding: str,
    separator: str,
    skip_rows: int,
    quoted: bool,
) -> tuple[pl.DataFrame, int]:
    """Lê o CSV inteiro como texto em ``width`` colunas, linhas curtas com nulo.

    O leitor do polars fixa a largura pela primeira linha e, conforme a versão,
    recusa até a leitura só do cabeçalho quando há linha mais larga; por isso o
    cabeçalho e as linhas vêm do módulo ``csv`` (em lotes), sem depender do
    polars. Os valores de ``DEFAULT_BR_NA`` viram nulo, como no leitor comum. Erro
    de decodificação sobe (o chamador tenta a outra codificação).

    Returns:
        ``(DataFrame, largura do cabeçalho)``; o excesso se chama ``coluna_<posição>``.
    """
    na = set(DEFAULT_BR_NA)
    frames: list[pl.DataFrame] = []
    batch: list[list[str | None]] = []
    schema: dict[str, Any] = {}
    header_width = 0

    def flush() -> None:
        if batch:
            frames.append(pl.DataFrame(batch, schema=schema, orient="row"))
            batch.clear()

    with open(path, encoding=encoding, newline="") as fh:
        for _ in range(skip_rows):
            fh.readline()
        reader = (
            csv.reader(fh, delimiter=separator)
            if quoted
            else csv.reader(fh, delimiter=separator, quoting=csv.QUOTE_NONE)
        )
        header = next(reader, None) or []
        if header:
            header[0] = header[0].lstrip("\ufeff")
        header_width = len(header)
        names = _unique_names(header[:width])
        names += [f"coluna_{pos}" for pos in range(len(names) + 1, width + 1)]
        schema = dict.fromkeys(names, pl.String)
        for record in reader:
            if not record:
                continue
            row: list[str | None] = [None if v in na else v for v in record[:width]]
            row.extend([None] * (width - len(row)))
            batch.append(row)
            if len(batch) >= _WIDE_BATCH:
                flush()
    flush()
    if not frames:
        return pl.DataFrame(schema=schema), header_width
    return pl.concat(frames), header_width


def _read_csv_counting(path: Path, **kwargs: Any) -> pl.DataFrame:
    """Lê o CSV de forma estrita; se há linha com campos a mais, alarga o cabeçalho.

    O leitor estrito é o caminho comum. Se ele recusa uma linha com mais campos
    que o cabeçalho (valor com o próprio separador, p. ex. vários proprietários
    unidos por ``;``), o arquivo é medido num segundo passo e relido com um
    esquema de texto na largura da linha mais larga: o excesso vira colunas
    ``coluna_<posição>`` (a mesma convenção de :func:`_clean_columns` para colunas
    sem nome), as linhas mais curtas ficam com nulo e nenhum conteúdo é
    descartado. O fato é registrado em WARNING. Só campos vazios no fim da linha
    são cortados.

    Raises:
        WideRowsError: Se a largura necessária passa de ``MAX_WIDENED_COLUMNS``.
    """
    try:
        return read_brazilian_csv(path, **kwargs)
    except Exception as exc:
        if not _is_ragged_error(exc):
            raise
        ragged_exc = exc
    measured = _scan_widths(
        path,
        encoding=kwargs["encoding"],
        separator=kwargs["separator"],
        skip_rows=kwargs.get("skip_rows", 0),
        quoted=kwargs.get("quote_char", '"') is not None,
    )
    if measured is None:
        raise ragged_exc
    header_width, rows, useful = measured
    if useful > MAX_WIDENED_COLUMNS:
        raise WideRowsError(
            f"{path.name}: linha com {useful} campos (cabeçalho de {header_width}); "
            f"acima do teto de {MAX_WIDENED_COLUMNS} colunas, arquivo com erro"
        )
    if useful == header_width:
        # Só separadores vazios sobrando no fim: nada a alargar nem a avisar.
        return read_brazilian_csv(path, truncate_ragged_lines=True, **kwargs)
    df, header_width = _read_wide(
        path,
        useful,
        encoding=kwargs["encoding"],
        separator=kwargs["separator"],
        skip_rows=kwargs.get("skip_rows", 0),
        quoted=kwargs.get("quote_char", '"') is not None,
    )
    extra = df.columns[header_width:]
    novas = extra[0] if len(extra) == 1 else f"{extra[0]} a {extra[-1]}"
    wide_rows = (
        df.select(pl.any_horizontal([pl.col(c).is_not_null() for c in extra]))
        .to_series()
        .sum()
    )
    logger.warning(
        "%s: %d de %d linhas com mais campos que o cabeçalho; colunas alargadas "
        "de %d para %d (%s), sem descartar conteúdo",
        path.name,
        wide_rows,
        rows,
        header_width,
        useful,
        novas,
    )
    return df


_MAX_CONTINUACAO = 50
_MAX_BLOCO = 10_000
_AMOSTRA_ASPAS = 200
_SCRATCH_ENV = "QUANTILICA_LAKE_SCRATCH"


def _tokenizar_motivo(
    texto: str, sep: str, *, tolerante: bool, fecha_dobrada: bool = True
) -> tuple[list[tuple[str, bool]] | None, str | None]:
    """Separa um registro CSV em ``(valor, estava_entre_aspas)`` e diz por que falhou.

    ``texto`` é o registro sem o terminador de linha, em latin-1 (um byte por
    caractere), o que mantém a operação válida também para arquivos em UTF-8:
    aspas, separador e quebra de linha são ASCII.

    No modo estrito vale a regra do CSV: dentro de um campo entre aspas, ``""`` é
    uma aspas literal e uma aspas só fecha o campo se vem seguida do separador ou
    do fim do registro. Qualquer outra coisa depois da aspas de fechamento devolve
    ``(None, "invalido")``; um campo que não fecha, ``(None, "aberto")``: este pode
    ser um campo que continua na linha seguinte.

    No modo tolerante uma aspas que não fecha o campo (não vem seguida do
    separador nem do fim) é conteúdo e, com ``fecha_dobrada``, ``""`` logo antes do
    separador ou do fim fecha o campo guardando uma aspas literal (``"... JR"";"``
    do RAB). Sem ``fecha_dobrada``, ``""`` é sempre o escape do CSV. O único
    registro que ainda devolve ``None`` é o que termina com campo aberto.
    """
    campos: list[tuple[str, bool]] = []
    n = len(texto)
    i = 0
    while True:
        if i < n and texto[i] == '"':
            j = i + 1
            partes: list[str] = []
            while True:
                k = texto.find('"', j)
                if k < 0:
                    return None, "aberto"
                seguinte = texto[k + 1] if k + 1 < n else ""
                if seguinte == "" or seguinte == sep:
                    partes.append(texto[j:k])
                    i = k + 1
                    break
                if seguinte == '"':
                    depois = texto[k + 2] if k + 2 < n else ""
                    if tolerante and fecha_dobrada and (depois == "" or depois == sep):
                        partes.append(texto[j : k + 1])
                        i = k + 2
                        break
                    partes.append(texto[j : k + 1])
                    j = k + 2
                    continue
                if not tolerante:
                    return None, "invalido"
                partes.append(texto[j : k + 1])
                j = k + 1
            campos.append(("".join(partes), True))
        else:
            k = texto.find(sep, i)
            fim = n if k < 0 else k
            campos.append((texto[i:fim], False))
            i = fim
        if i >= n:
            return campos, None
        i += 1  # separador
        if i >= n:  # separador no fim: campo vazio final
            campos.append(("", False))
            return campos, None


def _tokenizar(
    texto: str, sep: str, *, tolerante: bool, fecha_dobrada: bool = True
) -> list[tuple[str, bool]] | None:
    """Como :func:`_tokenizar_motivo`, sem o motivo da falha."""
    return _tokenizar_motivo(
        texto, sep, tolerante=tolerante, fecha_dobrada=fecha_dobrada
    )[0]


def _emitir(campos: list[tuple[str, bool]], sep: str) -> str:
    """Reescreve os campos como um registro CSV válido, mantendo o que tinha aspas."""
    saida = []
    for valor, entre_aspas in campos:
        if entre_aspas or any(c in valor for c in (sep, '"', "\n", "\r")):
            saida.append('"' + valor.replace('"', '""') + '"')
        else:
            saida.append(valor)
    return sep.join(saida)


def _terminador(linha: str) -> tuple[str, str]:
    corpo = linha.rstrip("\r\n")
    return corpo, linha[len(corpo) :]


class _Fila:
    """Iterador com espiada: as linhas à frente podem ser vistas sem consumi-las."""

    def __init__(self, linhas: Iterable[str]) -> None:
        self._it = iter(linhas)
        self._buf: deque[str] = deque()

    def espiar(self, k: int) -> list[str]:
        """Até ``k`` linhas à frente, sem consumi-las."""
        while len(self._buf) < k:
            linha = next(self._it, None)
            if linha is None:
                break
            self._buf.append(linha)
        return list(islice(self._buf, k))

    def proxima(self) -> str | None:
        return self._buf.popleft() if self._buf else next(self._it, None)

    def descartar(self, k: int) -> None:
        for _ in range(k):
            self.proxima()


def _linhas_do_arquivo(fh: Any) -> Iterator[str]:
    """Linhas do arquivo em latin-1, separadas só por ``\\n`` (``\\r\\n`` incluso).

    Quebrar em bytes evita que ``str.splitlines`` parta o texto em 0x85 (byte de
    continuação do UTF-8 e reticências do cp1252), 0x0B, 0x0C e 0x1C a 0x1E.
    """
    for bruto in fh:
        yield bruto.decode("latin-1")


class _Perfil(NamedTuple):
    """O que é "um registro" neste arquivo, medido na amostra do começo dele."""

    aspas: int | None  # contagem de aspas mais comum por linha
    larguras: frozenset[int]  # larguras estritas: a do cabeçalho e a mais comum


def _perfil_registros(
    amostra: list[str], sep: str, largura: int, aspas: int | None
) -> _Perfil:
    """Mede a largura estrita mais comum das linhas da amostra."""
    larguras: Counter[int] = Counter()
    for linha in amostra:
        corpo, _fim = _terminador(linha)
        campos = _tokenizar(corpo, sep, tolerante=False) if corpo else None
        if campos is not None:
            larguras[len(campos)] += 1
    comum = {largura}
    if larguras:
        comum.add(larguras.most_common(1)[0][0])
    return _Perfil(aspas, frozenset(comum))


def _parece_registro(linha: str, sep: str, perfil: _Perfil) -> bool:
    """``True`` se a linha, sozinha, é um registro típico do arquivo.

    Vale a largura estrita do cabeçalho ou a mais comum e a contagem de aspas
    mais comum. Num arquivo com todos os campos entre aspas, uma linha de texto
    solto (``A;B;C;D``) não tem as aspas de um registro; num arquivo sem aspas nos
    campos não há como distinguir, e a linha conta como registro.
    """
    corpo, _fim = _terminador(linha)
    if not corpo:
        return False
    if perfil.aspas is not None and linha.count('"') != perfil.aspas:
        return False
    campos = _tokenizar(corpo, sep, tolerante=False)
    return campos is not None and len(campos) in perfil.larguras


def _engole_registros(linhas: list[str], sep: str, perfil: _Perfil | None) -> bool:
    """``True`` se alguma das linhas, sozinha, parece um registro do arquivo.

    Um campo aberto que "fecha" mais abaixo não é continuação de campo, e sim um
    campo sem fecho que engoliria registros inteiros: o leitor os perderia sem
    erro. Na dúvida o registro não funde linhas, e a conferência do número de
    linhas lidas recusa o arquivo se o leitor discordar.
    """
    return perfil is not None and any(
        _parece_registro(ln, sep, perfil) for ln in linhas
    )


def _registro(
    linha: str, fila: _Fila, sep: str, largura: int | None, perfil: _Perfil | None
) -> tuple[list[tuple[str, bool]] | None, str | None, str, str, list[str]]:
    """Lê o registro que começa em ``linha`` pela regra estrita do CSV.

    Um campo entre aspas que continua nas linhas seguintes é aceito se fecha em
    até ``_MAX_CONTINUACAO`` linhas, o registro fica com a largura do cabeçalho e
    nenhuma das linhas unidas parece um registro (:func:`_engole_registros`).

    Returns:
        ``(campos, motivo, corpo, terminador, linhas_do_registro)``. ``campos`` é
        ``None`` se o registro é inválido (``motivo`` ``"invalido"``) ou se o
        campo aberto não fecha no limite (``"aberto"``); ``corpo`` e
        ``terminador`` descrevem o texto do registro (unido, se atravessa linhas).
    """
    corpo, fim = _terminador(linha)
    campos, motivo = _tokenizar_motivo(corpo, sep, tolerante=False)
    if campos is not None or motivo != "aberto":
        return campos, motivo, corpo, fim, [linha]
    vizinhas = fila.espiar(_MAX_CONTINUACAO)
    for extra in range(1, len(vizinhas) + 1):
        seguintes = vizinhas[:extra]
        junto_corpo, junto_fim = _terminador(linha + "".join(seguintes))
        candidato, motivo_junto = _tokenizar_motivo(junto_corpo, sep, tolerante=False)
        if candidato is not None and (largura is None or len(candidato) == largura):
            if _engole_registros(seguintes, sep, perfil):
                break
            return candidato, None, junto_corpo, junto_fim, [linha, *seguintes]
        if motivo_junto == "invalido":
            break
    return None, "aberto", corpo, fim, [linha]


def _bloco_aberto(linha: str, fila: _Fila, sep: str, perfil: _Perfil | None) -> int:
    """Linhas seguintes que o leitor junta a um campo aberto em ``linha``.

    Conta como o leitor conta: o campo vai até a linha em que as aspas voltam a
    fechar em número par, sem o teto de ``_MAX_CONTINUACAO``. As linhas à frente
    são olhadas em blocos crescentes (64, 128, ...), de modo que um campo que
    fecha logo adiante custa só a vizinhança. Devolve 0 quando o campo não fecha
    em ``_MAX_BLOCO`` linhas, ou quando o bloco engoliria registros inteiros
    (:func:`_engole_registros`): o registro é só a primeira linha e as seguintes
    seguem como registros próprios, de modo que a conferência de linhas lidas
    acuse a perda.
    """
    paridade = linha.count('"') % 2
    if paridade == 0:
        return 0
    olhadas = 0
    tamanho = 64
    while True:
        seguintes = fila.espiar(tamanho)
        for n in range(olhadas, len(seguintes)):
            paridade ^= seguintes[n].count('"') % 2
            if paridade == 0:
                bloco = seguintes[: n + 1]
                return 0 if _engole_registros(bloco, sep, perfil) else n + 1
        if len(seguintes) < tamanho or tamanho >= _MAX_BLOCO:
            return 0
        olhadas = len(seguintes)
        tamanho = min(tamanho * 2, _MAX_BLOCO)


def _reescrever_aspas(
    origem: Path, destino: Path, *, separator: str, skip_rows: int
) -> tuple[int, int, int]:
    """Copia o CSV, em fluxo, corrigindo só os registros com aspas inválidas.

    O registro que o leitor estrito aceita passa byte a byte. Os demais são
    relidos pela regra tolerante de :func:`_tokenizar` e reescritos com as aspas
    internas escapadas, desde que a releitura dê a largura do cabeçalho (primeiro
    com ``""`` antes do separador como fecho de campo, depois como escape). Se
    nenhuma leitura dá essa largura, ou o campo aberto não fecha em
    ``_MAX_CONTINUACAO`` linhas, o registro fica como está e é contado como não
    reparado: reescrever às cegas deslocaria colunas. Nenhum registro é
    descartado. As linhas só se quebram em ``\\n`` (``\\r\\n`` incluso).

    Returns:
        tuple[int, int, int]: ``(registros reescritos, registros não reparados,
        registros de dados)``; estes últimos sem o cabeçalho nem as linhas em
        branco, que é o número de linhas que o leitor deve devolver.
    """
    reescritos = nao_reparados = registros = 0
    largura: int | None = None
    perfil: _Perfil | None = None
    with open(origem, "rb") as fh, open(destino, "wb") as out:
        fila = _Fila(_linhas_do_arquivo(fh))
        for _ in range(skip_rows):
            linha = fila.proxima()
            if linha is not None:
                out.write(linha.encode("latin-1"))
        while (linha := fila.proxima()) is not None:
            corpo, fim = _terminador(linha)
            if not corpo:
                out.write(linha.encode("latin-1"))
                if largura is not None:
                    registros += 1  # o leitor devolve a linha em branco como nula
                continue
            if largura is None:  # o cabeçalho
                campos = _tokenizar(corpo, separator, tolerante=False)
                if campos is None:
                    campos = _tokenizar(corpo, separator, tolerante=True)
                largura = len(campos) if campos is not None else 0
                amostra = fila.espiar(_AMOSTRA_ASPAS)
                aspas = Counter(a.count('"') for a in amostra)
                perfil = _perfil_registros(
                    amostra,
                    separator,
                    largura,
                    aspas.most_common(1)[0][0] if aspas else None,
                )
                out.write(linha.encode("latin-1"))
                continue
            registros += 1
            campos, motivo, corpo, fim, bruto = _registro(
                linha, fila, separator, largura, perfil
            )
            if campos is None and motivo == "aberto":
                # campo que não fecha ou que atravessa muitas linhas: fica como está
                extra = _bloco_aberto(linha, fila, separator, perfil)
                out.write(linha.encode("latin-1"))
                for seguinte in fila.espiar(extra):
                    out.write(seguinte.encode("latin-1"))
                fila.descartar(extra)
                nao_reparados += 1
                continue
            if campos is not None:
                fila.descartar(len(bruto) - 1)
                novo = "".join(bruto)
            else:
                novo = None
                for fecha in (True, False):
                    tolerado = _tokenizar(
                        corpo, separator, tolerante=True, fecha_dobrada=fecha
                    )
                    if tolerado is not None and len(tolerado) == largura:
                        novo = _emitir(tolerado, separator) + fim
                        break
                if novo is None:
                    nao_reparados += 1
                    novo = linha
                else:
                    reescritos += 1
            out.write(novo.encode("latin-1"))
    return reescritos, nao_reparados, registros


def _tem_aspas_invalidas(path: Path, separator: str, skip_rows: int) -> bool:
    """``True`` se algum registro tem aspas que o leitor estrito não entende.

    O leitor do Polars nem sempre recusa esses registros: aspas internas em
    número par fecham campos falsos e fazem uma linha engolir as seguintes, sem
    erro algum (nos históricos de ``drones`` de 2022-08 a 2024-05 isso descartava
    de 1,9 mil a 75,6 mil linhas por arquivo). Por isso o arquivo é varrido antes
    da leitura, em fluxo e sem materializá-lo (uns 5 ms por MB com o arquivo em
    cache; a memória não depende do tamanho do arquivo). A varredura confere só
    as linhas cuja contagem de aspas difere da mais comum no arquivo. Limite
    conhecido: um registro malformado com a contagem comum de aspas não é visto
    aqui, e a conferência do número de linhas lidas, em
    :func:`_read_csv_reparado`, só roda se a varredura marcar o arquivo por outro
    registro ou se o leitor recusar a leitura. Um arquivo cujos únicos registros
    ruins têm a contagem comum e que o Polars lê sem erro segue sem proteção.
    """
    contagens: Counter[int] = Counter()
    try:
        with open(path, "rb") as fh:
            linhas = _linhas_do_arquivo(fh)
            for _ in range(skip_rows):
                next(linhas, None)
            cabecalho = next(linhas, None)
            if cabecalho is None:
                return False
            corpo, _fim = _terminador(cabecalho)
            campos = _tokenizar(corpo, separator, tolerante=False)
            if campos is None:
                return True
            largura = len(campos)
            amostra = list(islice(linhas, _AMOSTRA_ASPAS))
            for linha in amostra:
                contagens[linha.count('"')] += 1
            comum = contagens.most_common(1)[0][0] if contagens else 0
            perfil = _perfil_registros(
                amostra, separator, largura, comum if contagens else None
            )
            fila = _Fila(chain(amostra, linhas))
            while (linha := fila.proxima()) is not None:
                if linha.count('"') == comum:
                    continue
                corpo, _fim = _terminador(linha)
                if not corpo:
                    continue
                campos, _motivo, _c, _f, bruto = _registro(
                    linha, fila, separator, largura, perfil
                )
                if campos is None:
                    return True
                fila.descartar(len(bruto) - 1)
    except OSError:
        return False
    return False


def _scratch_para_reparo() -> str | None:
    """Diretório de trabalho do build, se houver, para a cópia reparada do arquivo.

    Variável definida mas que não aponta para um diretório existente (arquivo, elo
    quebrado) avisa só o nome da variável e cai no temporário do sistema.
    """
    base = os.environ.get(_SCRATCH_ENV)
    if not base:
        return None
    if not Path(base).is_dir():
        logger.warning(
            "%s não aponta para um diretório existente; usando o diretório temporário",
            _SCRATCH_ENV,
        )
        return None
    return base


def _diretorio_temporario() -> tempfile.TemporaryDirectory[str]:
    """Diretório da cópia reparada: o scratch do build, ou o temporário do sistema.

    Um scratch que existe mas não aceita escrita não derruba a conversão.
    """
    base = _scratch_para_reparo()
    if base is not None:
        try:
            return tempfile.TemporaryDirectory(prefix="anac-aspas-", dir=base)
        except OSError as exc:
            logger.warning(
                "%s não aceita escrita (%s); usando o diretório temporário",
                _SCRATCH_ENV,
                type(exc).__name__,
            )
    return tempfile.TemporaryDirectory(prefix="anac-aspas-")


def _read_csv_reparado(
    path: Path,
    kwargs: dict[str, Any],
    encoding: str | None = None,
    *,
    estrito: bool = False,
) -> pl.DataFrame | None:
    """Relê um CSV de aspas malformadas depois de reescrever os registros ruins.

    Há linhas com aspas dentro de um campo entre aspas, sem escape (``"JOAO "ZE"
    SILVA"``), ou com ``""`` logo antes do separador. O recuo sem aspas as lê, mas
    parte ao meio todo campo que traz o próprio separador entre aspas; este lê o
    arquivo com aspas, depois de corrigir só os registros ruins, e preserva as
    linhas. A cópia reparada vai para ``QUANTILICA_LAKE_SCRATCH`` quando definido
    e gravável, senão para o diretório temporário do sistema, e tem o tamanho do
    arquivo; a reescrita é em fluxo.

    O número de linhas lidas é conferido com o de registros do arquivo (linhas em
    branco incluídas, como o leitor as devolve): se o leitor ainda descarta
    linhas, o aviso diz quantas e, acima de ``MAX_DROPPED_FRACTION``, o arquivo é
    recusado com :class:`DroppedRowsError` (nunca um aviso de "sem descartar"
    falso). Um erro de E/S na reescrita sobe como está. ``None`` se nenhum
    registro precisou de reparo (a varredura marcou o arquivo sem motivo); se o
    arquivo reparado é recusado, ``None`` com ``estrito=False`` (o recuo sem
    aspas fica como último recurso) e :class:`AspasIrreparaveisError` com
    ``estrito=True``, que o chamador trata indo direto ao recuo sem aspas, nunca
    à leitura estrita direta, que perderia linhas em silêncio.
    """
    with _diretorio_temporario() as tmp:
        reparado = Path(tmp) / path.name
        reescritos, nao_reparados, registros = _reescrever_aspas(
            path,
            reparado,
            separator=kwargs["separator"],
            skip_rows=kwargs.get("skip_rows", 0),
        )
        if reescritos == 0 and nao_reparados == 0:
            return None
        # A cópia reparada tem os mesmos bytes fora das aspas: a codificação do
        # original vale para ela.
        enc = encoding or _decidir_codificacao(path)
        try:
            df = _read_csv_counting(reparado, encoding=enc, decimal=",", **kwargs)
        except Exception as exc:  # noqa: BLE001 - recusa do arquivo reparado
            if isinstance(exc, _FINAL_ERRORS):
                raise
            logger.debug(
                "%s: arquivo reparado recusado (%s)", path.name, type(exc).__name__
            )
            if estrito:
                raise AspasIrreparaveisError(
                    f"{path.name}: aspas malformadas e a cópia reparada "
                    f"também foi recusada ({type(exc).__name__}); "
                    "arquivo com erro"
                ) from None
            return None
    diferenca = registros - df.height
    if diferenca > 0:
        _check_dropped(
            path,
            diferenca,
            registros,
            "descartados na releitura com aspas reparadas",
            unit="registros",
        )
    elif diferenca < 0:
        logger.warning(
            "%s: a releitura com aspas reparadas devolveu %d linhas a mais que os "
            "%d registros do arquivo",
            path.name,
            -diferenca,
            registros,
        )
    logger.warning(
        "%s: %d registros com aspas malformadas na origem foram reescritos com as "
        "aspas internas preservadas e %d não puderam ser reparados (%d registros "
        "no arquivo, %d lidos%s)",
        path.name,
        reescritos,
        nao_reparados,
        registros,
        df.height,
        "; sem descartar linhas" if diferenca == 0 else "",
    )
    return df


_MAX_UNQUOTED_COLUMNS = 500
_MAX_LINE_BYTES = 1 << 20
_MAX_DIAGNOSTICO_BYTES = 64 << 20


def _descrever_linha_longa(path: Path) -> str:
    """Mensagem de recusa de um CSV sem ``\\n`` no primeiro MB, só com medidas.

    Mede a primeira linha (até ``_MAX_DIAGNOSTICO_BYTES``) e conta os ``\\r\\n``
    escritos como texto e os ``\\r`` reais. A ANAC publica ``empresas-aereas`` com
    uma primeira linha de ~10 MB que é o conjunto reescrito como texto; o arquivo
    não é lido (decodificar o bloco é ambíguo e perderia registros) e o JSON do
    mesmo dia tem os dados. Nada do conteúdo vai para a mensagem.
    """
    base = f"{path.name}: linha com mais de 1 MB; CSV quebrado"
    with open(path, "rb") as fh:
        linha = fh.readline(_MAX_DIAGNOSTICO_BYTES)
    if not linha.endswith(b"\n"):
        return f"{base} (sem quebra de linha nos primeiros {len(linha)} bytes)"
    escritos = linha.count(b"\\r\\n")
    reais = linha.count(b"\r")
    detalhe = f"primeira linha de {len(linha) - 1} bytes"
    if escritos:
        detalhe += (
            f", com {escritos} sequências \\r\\n escritas como texto: parece o "
            "conjunto reescrito como texto (empresas-aereas); o arquivo não é lido, "
            "use o JSON do mesmo dia"
        )
    if reais:
        detalhe += (
            f"{'; ' if escritos else ', '}{reais} \\r reais (fim de linha só com CR?)"
        )
    return f"{base} ({detalhe})"


def _read_csv_unquoted(
    path: Path, kwargs: dict[str, Any], encoding: str | None = None
) -> pl.DataFrame:
    """Lê o CSV sem tratar aspas e tira as aspas das pontas de cada valor.

    Para arquivos com aspas desbalanceadas (``"LOUSADA JR"";"PLAN"`` no RAB), que o
    leitor com aspas recusa. Separadores dentro de campos entre aspas se perderiam,
    então este é só o último recurso. A codificação é a decidida por
    :func:`_decidir_codificacao` (sem ela, decide aqui).
    """
    df = _read_csv_counting(
        path,
        encoding=encoding or _decidir_codificacao(path),
        decimal=",",
        quote_char=None,
        **kwargs,
    )
    if df.width > _MAX_UNQUOTED_COLUMNS:
        raise ValueError(
            f"{path.name}: {df.width} colunas lido sem aspas; CSV quebrado na origem"
        )
    df = df.rename({c: c.strip('"') for c in df.columns})
    return df.with_columns(
        pl.col(c).str.strip_chars('"') for c, t in df.schema.items() if t == pl.String
    )


def _count_nulled_values(path: Path, df: pl.DataFrame) -> tuple[int, int]:
    """Conta os valores que ``ignore_errors`` trocou por nulo, e o total lido.

    Só roda no recuo tolerante: relê o arquivo linha a linha e compara, por coluna,
    os valores não nulos do arquivo com os do DataFrame.

    Returns:
        ``(valores_perdidos, valores_nao_nulos_no_arquivo)``.
    """
    expected = dict.fromkeys(df.columns, 0)
    with open(path, "rb") as fh:
        for line in fh:
            if not line.strip():
                continue
            try:
                record = json.loads(line)
            except ValueError:
                continue
            if not isinstance(record, dict):
                continue
            for key, value in record.items():
                if key in expected and value is not None:
                    expected[key] += 1
    lost = total = 0
    for column, want in expected.items():
        have = df.height - df[column].null_count()
        total += want
        lost += max(0, want - have)
    return lost, total


def _read_ndjson(path: Path) -> pl.DataFrame:
    """Lê NDJSON em streaming; listas viram texto separado por ``; ``."""
    try:
        df = pl.read_ndjson(path, infer_schema_length=None)
    except Exception as exc:  # noqa: BLE001 - fallback tolerante; registros inválidos são descartados
        logger.warning(
            "%s: NDJSON estrito falhou (%s); relendo com ignore_errors=True "
            "(registros malformados serão descartados)",
            path,
            exc,
        )
        df = pl.read_ndjson(path, infer_schema_length=None, ignore_errors=True)
        nulled, total = _count_nulled_values(path, df)
        _check_dropped(
            path,
            nulled,
            total,
            "valores viraram nulo por tipo incompatível (ignore_errors)",
            unit="valores",
        )
    return df.with_columns(
        pl.col(c).cast(pl.List(pl.String)).list.join("; ")
        for c, t in df.schema.items()
        if isinstance(t, pl.List)
    )


_PAGINA_JSON = re.compile(rb"\]\s*\[")
_BRANCO = re.compile(rb"\s*")
_ASPAS_ESCAPADA = re.compile(rb'(?<!\\)(?:\\\\)*\\"')


def _json_em_utf8(raw: bytes, nome: str) -> bytes:
    """Bytes do JSON em UTF-8 sem BOM, com a mesma decisão de codificação do CSV.

    UTF-8 válido (com ou sem BOM) fica como está; sem nenhuma sequência UTF-8
    válida, é latin-1 (alguns anexos de atrasos-cancelamentos) e é transcodificado;
    misto é erro do arquivo (:class:`CodificacaoMistaError`). A conferência é em
    blocos; o texto do arquivo não é materializado.
    """
    if raw.startswith(codecs.BOM_UTF8):
        raw = raw[len(codecs.BOM_UTF8) :]
    if _decidir(lambda: _blocos_dos_bytes(raw), nome) == "utf-8":
        return raw
    return raw.decode("latin-1").encode("utf-8")


def _aspas_nao_escapadas(raw: bytes, inicio: int, fim: int) -> int:
    """Conta as aspas de ``raw[inicio:fim]`` que abrem ou fecham uma string JSON."""
    total = raw.count(b'"', inicio, fim)
    if raw.find(b'\\"', inicio, fim) >= 0:
        total -= len(_ASPAS_ESCAPADA.findall(raw, inicio, fim))
    return total


def _unir_paginas_json(raw: bytes) -> BytesIO | None:
    """Une as páginas ``[...][...]`` de um JSON num array só, ou ``None``.

    A fronteira entre páginas é um ``]`` seguido de ``[`` (com espaços entre eles)
    **fora de string**: ``][`` dentro de um valor (um número de série
    ``[1926][F][P82411LRS2N1239]``) não é fronteira e fica intacto. Para saber se
    um candidato está fora de string, conta-se a paridade das aspas não escapadas
    desde o início, só entre candidatos. Sem cópia do texto: as páginas vão direto a
    um ``BytesIO`` (que o leitor consome sem outra cópia).
    """
    candidatos = _PAGINA_JSON.finditer(raw)
    fronteiras: list[re.Match[bytes]] = []
    dentro = False
    ultimo = 0
    for m in candidatos:
        if _aspas_nao_escapadas(raw, ultimo, m.start()) % 2:
            dentro = not dentro
        ultimo = m.start()
        if not dentro:
            fronteiras.append(m)
    if not fronteiras:
        return None
    abre = raw.find(b"[")
    fecha = raw.rfind(b"]")
    if abre < 0 or fecha < 0 or raw[:abre].strip() or raw[fecha + 1 :].strip():
        return None
    inicios = [abre + 1, *(m.end() for m in fronteiras)]
    fins = [*(m.start() for m in fronteiras), fecha]
    saida = BytesIO()
    saida.write(b"[")
    visao = memoryview(raw)
    primeira = True
    for inicio, fim in zip(inicios, fins, strict=True):
        if _BRANCO.fullmatch(raw, inicio, fim):
            continue  # página vazia: "[]"
        if not primeira:
            saida.write(b",")
        saida.write(visao[inicio:fim])
        primeira = False
    saida.write(b"]")
    saida.seek(0)
    return saida


def _read_json(path: Path) -> pl.DataFrame:
    """Lê um JSON tabular (array de objetos) como DataFrame.

    Arquivos da ANAC têm BOM (utf-8-sig). Fallback para ``json.loads`` +
    ``pl.from_dicts`` quando o parser do polars falha por tipos mistos
    (ex.: ``"0"`` string vs. null numa mesma coluna).

    Args:
        path (Path): Caminho do arquivo JSON.

    Returns:
        pl.DataFrame: O DataFrame lido.
    """
    import json as _json

    with open(path, "rb") as fh:
        head = fh.read(4096).lstrip(b"\xef\xbb\xbf \t\r\n")
    if head.startswith(b"{") and b"}\n{" in head.replace(b"\r\n", b"\n"):
        # NDJSON (um objeto por linha), como empresas-aereas e aerodromos-*.
        return _read_ndjson(path)
    raw = _json_em_utf8(path.read_bytes(), path.name)
    try:
        return pl.read_json(raw)
    except Exception as exc:  # noqa: BLE001 - JSON da ANAC varia; tenta variantes abaixo
        logger.debug(
            "%s: leitura JSON estrita falhou (%s); tentando variantes", path, exc
        )
        paginas = _unir_paginas_json(raw)
        if paginas is not None:
            # dados-estatisticos: várias páginas ("[...][...]") no mesmo arquivo,
            # de centenas de MB; unidas num array só, sem passar pelo json.loads.
            raw = b""  # só o array unido; o original não é mais necessário
            try:
                return pl.read_json(paginas)
            except Exception as exc:
                logger.debug("%s: páginas unidas não leram (%s)", path, exc)
            raw = paginas.getvalue()
        data = _json.loads(raw)
        try:
            return pl.from_dicts(data)
        except Exception as exc:  # noqa: BLE001 - tipos mistos exigem override String
            # Tipos mistos na mesma coluna (ex.: "0" string vs. null) — força
            # String para não perder registros (o CSV geminado tem tipos).
            logger.debug(
                "%s: inferência de schema falhou (%s); forçando String nas colunas",
                path,
                exc,
            )
            overrides = {col: pl.Utf8 for col in data[0]}
            return pl.from_dicts(data, schema_overrides=overrides)


def read_json(path: Path) -> pl.DataFrame:
    """Lê um JSON tabular (array de objetos ou NDJSON) com nomes de coluna válidos."""
    return _clean_columns(_read_json(path))


def _excel_preamble_rows(frame: pl.DataFrame) -> int:
    """Conta as linhas de preâmbulo de uma aba lida com a primeira linha como cabeçalho.

    Mesmo critério do CSV (:func:`_preamble_rows`): a linha cuja primeira célula,
    sem o BOM, começa por um dos marcadores de :data:`_PREAMBLE_MARKERS`. Se o
    nome da primeira coluna (a primeira linha da aba) é um marcador, conta ela e
    as linhas seguintes que também o são.

    Args:
        frame (pl.DataFrame): A aba lida sem pular linhas.

    Returns:
        int: Quantidade de linhas de preâmbulo (0 se a primeira linha é o cabeçalho).
    """
    if not frame.columns or not frame.columns[0].lstrip("\ufeff").startswith(
        _PREAMBLE_MARKERS
    ):
        return 0
    count = 1
    first = frame[frame.columns[0]]
    if first.dtype == pl.String:
        for value in first:
            if value is None or not value.lstrip("\ufeff").startswith(
                _PREAMBLE_MARKERS
            ):
                break
            count += 1
    return count


def _read_sheet(path: Path, **sheet: Any) -> pl.DataFrame:
    """Lê uma aba de planilha, pulando o preâmbulo de data antes do cabeçalho.

    Args:
        path (Path): Caminho da planilha.
        **sheet: ``sheet_id`` ou ``sheet_name``, repassados ao ``pl.read_excel``.

    Returns:
        pl.DataFrame: A aba lida; sem preâmbulo, a leitura é a de sempre.
    """
    frame = pl.read_excel(path, **sheet)
    skip = _excel_preamble_rows(frame)
    if not skip:
        return frame
    return pl.read_excel(path, read_options={"header_row": skip}, **sheet)


def read_excel(
    path: Path, spec: dict[str, Any]
) -> pl.DataFrame | dict[str, pl.DataFrame]:
    """Lê uma planilha XLS/XLSX.

    Como no CSV, linhas "Atualizado em: ..." / "Criado em: ..." antes do
    cabeçalho são puladas; a linha seguinte vira o cabeçalho.

    Args:
        path (Path): Caminho do arquivo de planilha.
        spec (dict[str, Any]): Especificação de processamento. ``sheet=None``
            lê a primeira aba; ``sheet=0`` lê todas as abas (dict); ``sheet=N``
            lê a N-ésima aba.

    Returns:
        pl.DataFrame | dict[str, pl.DataFrame]: DataFrame único ou dict de
            DataFrames por nome de aba.
    """
    sheet = spec.get("sheet")
    if sheet == "all":
        frames = pl.read_excel(path, sheet_id=0)
        assert isinstance(frames, dict), "sheet_id=0 deve retornar dict"
        out: dict[str, pl.DataFrame] = {}
        for name, frame in frames.items():
            skip = _excel_preamble_rows(frame)
            if skip:
                frame = pl.read_excel(
                    path, sheet_name=name, read_options={"header_row": skip}
                )
            out[name] = _clean_columns(frame)
        return out
    if sheet is None:
        return _clean_columns(_read_sheet(path, sheet_id=None))
    return _clean_columns(_read_sheet(path, sheet_id=sheet))


_OLE2_MAGIC = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"
_ZIP_MAGIC = b"PK\x03\x04"


def _is_binary_workbook(path: Path) -> bool:
    """Diz se o arquivo tem assinatura de planilha binária (OLE2 ou ZIP)."""
    with open(path, "rb") as fh:
        head = fh.read(8)
    return head.startswith((_OLE2_MAGIC, _ZIP_MAGIC))


def read_file(
    path: Path, spec: dict[str, Any]
) -> pl.DataFrame | dict[str, pl.DataFrame]:
    """Lê um arquivo bruto conforme o formato e a especificação do grupo.

    Args:
        path (Path): Caminho do arquivo (csv, json, xls ou xlsx).
        spec (dict[str, Any]): Especificação de processamento do grupo.

    Returns:
        pl.DataFrame | dict[str, pl.DataFrame]: Dados lidos.

    Raises:
        ValueError: Se o formato não for suportado.
        Exception: Planilha binária (OLE2 ou ZIP) que não abre: o erro do leitor
            de planilha sobe, sem fallback para CSV.
    """
    suffix = path.suffix.lower()
    if suffix == ".csv":
        return read_csv(path, spec)
    if suffix == ".json":
        return read_json(path)
    if suffix in (".xls", ".xlsx"):
        # A ANAC publica alguns "xls" que são CSV-texto (ex.: listas de
        # aeródromos). O despacho é pela assinatura do conteúdo, não por
        # tentativa e erro: um arquivo binário (OLE2 ou ZIP) é planilha e o erro
        # de leitura sobe (um xlsx truncado nunca vira CSV de lixo); só o que
        # não tem assinatura binária segue para o leitor de CSV.
        if _is_binary_workbook(path):
            return read_excel(path, spec)
        return read_csv(path, spec)
    raise ValueError(f"Formato não suportado: {suffix}")


def normalize_dtypes(df: pl.DataFrame, spec: dict[str, Any]) -> pl.DataFrame:
    """Normaliza dtypes: números com vírgula decimal e strings sem espaços.

    A conversão de números brasileiros (``,`` decimal, ``.`` de milhar) é
    delegada a ``quantilica.analytics.reader.normalize_brazilian_numbers``;
    colunas ausentes no DataFrame são ignoradas (best-effort).

    Args:
        df (pl.DataFrame): O DataFrame a normalizar.
        spec (dict[str, Any]): Especificação com ``numeric_columns``.

    Returns:
        pl.DataFrame: O DataFrame normalizado.
    """
    numeric = list(spec.get("numeric_columns", []))
    df = normalize_brazilian_numbers(
        df, [c for c in numeric if c in df.columns and df[c].dtype == pl.Utf8]
    )
    df = df.with_columns(
        [
            pl.col(col).str.strip_chars()
            for col in df.columns
            if col not in numeric and df[col].dtype == pl.Utf8
        ]
    )
    return df


def provenance_metadata(path: Path) -> dict[str, str]:
    """Lê o sidecar ``{path}.manifest.json`` e devolve metadados de proveniência.

    Args:
        path (Path): Caminho do arquivo de dados bruto.

    Returns:
        dict[str, str]: Metadados ``quantilica.*`` vazios se não houver manifest.
    """
    manifest_path = path.with_suffix(path.suffix + ".manifest.json")
    if not manifest_path.exists():
        return {}
    try:
        data = json.loads(manifest_path.read_text())
    except (json.JSONDecodeError, OSError) as exc:
        logger.warning("Manifest inválido %s: %s", manifest_path, exc)
        return {}
    return {
        "quantilica.source_id": str(data.get("source_id", "")),
        "quantilica.dataset_id": str(data.get("dataset_id", "")),
        "quantilica.origin_url": str(data.get("url", "")),
        "quantilica.origin_sha256": str(data.get("sha256", "")),
        "quantilica.fetched_at": str(data.get("fetched_at", "")),
        "quantilica.producer": str(data.get("producer", "")),
    }


def write_parquet(
    df: pl.DataFrame,
    target: Path,
    *,
    source_path: Path | None = None,
) -> Path:
    """Escreve um DataFrame como Parquet (zstd) com proveniência opcional.

    A escrita é delegada ao ``to_parquet`` canônico de
    ``quantilica.analytics.writer`` (atômica, write-temp-rename); quando o
    arquivo bruto de origem tem sidecar ``.manifest.json``, os metadados
    ``quantilica.*`` são injetados no Parquet e um sidecar de proveniência é
    escrito ao lado do destino.

    Args:
        df (pl.DataFrame): O DataFrame a escrever.
        target (Path): Caminho de destino do Parquet.
        source_path (Path | None, optional): Arquivo bruto de origem, para
            injetar os metadados do manifest sidecar.

    Returns:
        Path: O caminho do Parquet escrito.
    """
    return to_parquet(df, target, source_path=source_path)


def _sidecar_manifest(path: Path) -> DownloadManifest | None:
    """Reconstroi o ``DownloadManifest`` do sidecar ``{path}.manifest.json``.

    Alias fino para ``quantilica.core.manifests.read_manifest_sidecar``.

    Args:
        path (Path): Caminho do arquivo bruto de origem.

    Returns:
        DownloadManifest | None: O manifest reconstruído, ou None quando o
            sidecar não existe ou é inválido.
    """
    return read_manifest_sidecar(path)
