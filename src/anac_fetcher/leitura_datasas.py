"""Leitura dos CSV do DataSAS (resumo anual, microdados, voos em frequências).

Como nas tarifas (:mod:`anac_fetcher.tarifas_leitura`), cada arquivo é lido como
texto pelo leitor do fetcher (codificação decidida antes, aspas, BOM) e o cabeçalho é
conferido contra o único que a fonte publicou. Os nomes das colunas e os tipos
(inteiros, decimais, datas e horas) são do contrato de colunas do dataset
(``contratos/``), que recusa o arquivo com um valor que não cabe no tipo (mensagem com
a coluna, a contagem e exemplos). Aqui ficam só as conferências de estrutura.

O ano e o mês do dado são conferidos contra a partição (o nome do arquivo): dado de
outro período não entra no Parquet do mês.
"""

from __future__ import annotations

import datetime as dt
import zipfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import polars as pl
from quantilica.core.exceptions import StorageError
from quantilica.core.files import extracted_archive

from .catalog_microdados import GRUPO_BASICA, GRUPO_COMBINADA
from .catalog_resumo_anual import GRUPO_RESUMO_ANUAL
from .catalog_voos_frequencias import GRUPO_VOOS_FREQUENCIAS, PREAMBULO_VOOS_FREQUENCIAS
from .esquemas_datasas import (
    COLUNAS_BASICA,
    COLUNAS_COMBINADA,
    COLUNAS_RESUMO_ANUAL,
    COLUNAS_VOOS_FREQUENCIAS,
    Coluna,
    cabecalho,
)
from .reader import read_csv
from .temas_datasas import LIMITE_TXT_MICRODADOS
from .wrangling import ContractError

__all__ = [
    "GRUPOS_DATASAS",
    "ler_microdados",
    "ler_resumo_anual",
    "ler_voos_frequencias",
    "txt_do_zip",
]

GRUPOS_DATASAS = frozenset(
    {GRUPO_RESUMO_ANUAL, GRUPO_BASICA, GRUPO_COMBINADA, GRUPO_VOOS_FREQUENCIAS}
)

_ESQUEMAS = {
    GRUPO_RESUMO_ANUAL: COLUNAS_RESUMO_ANUAL,
    GRUPO_BASICA: COLUNAS_BASICA,
    GRUPO_COMBINADA: COLUNAS_COMBINADA,
    GRUPO_VOOS_FREQUENCIAS: COLUNAS_VOOS_FREQUENCIAS,
}


def _erro(nome: str, mensagem: str) -> ContractError:
    return ContractError(f"{nome}: {mensagem}")


def _conferir_cabecalho(
    frame: pl.DataFrame, colunas: tuple[Coluna, ...], grupo: str, nome: str
) -> None:
    lidas = tuple(c.lstrip("﻿").strip() for c in frame.columns)
    esperadas = cabecalho(colunas)
    if lidas != esperadas:
        faltam = [c for c in esperadas if c not in lidas]
        sobram = [c for c in lidas if c not in esperadas]
        raise _erro(
            nome,
            f"cabeçalho que a fonte nunca publicou para {grupo}: "
            f"{len(lidas)} coluna(s) (esperadas {len(esperadas)}); "
            f"faltam {faltam[:5]}, sobram {sobram[:5]}",
        )
    frame.columns = list(esperadas)


def _vazio_para_nulo(frame: pl.DataFrame) -> pl.DataFrame:
    """O campo vazio é nulo em todas as colunas (a leitura é toda em texto)."""
    return frame.with_columns(
        pl.when(pl.col(c) == "").then(None).otherwise(pl.col(c)).alias(c)
        for c in frame.columns
    )


def _conferir_periodo(frame: pl.DataFrame, nome: str, **esperado: int) -> None:
    """Cada coluna (cabeçalho da fonte) tem de valer o inteiro esperado nas linhas.

    Os nomes entram com ``_`` no lugar de espaço, ponto e parênteses (``ANO``,
    ``nr_ano_referencia``); a conferência é em texto: só algarismos ASCII valem.
    """
    for coluna, valor in esperado.items():
        serie = frame[coluna].str.strip_chars()
        numero = serie.cast(pl.Int64, strict=False)
        if (
            serie.null_count()
            or not serie.str.contains(r"^[0-9]{1,10}$").all()
            or (numero != valor).any()
        ):
            raise _erro(
                nome,
                f"{coluna} diferente de {valor} (o arquivo é desse período); dado "
                "de outro período não entra na partição",
            )


def _conferir_chave(frame: pl.DataFrame, chave: tuple[str, ...], nome: str) -> None:
    """A chave natural não se repete no arquivo (erro com a contagem e um exemplo)."""
    repetidas = frame.select(chave).is_duplicated()
    quantas = int(repetidas.sum())
    if quantas:
        exemplo = frame.select(chave).filter(repetidas).row(0)
        raise _erro(
            nome,
            f"a chave {chave} se repete em {quantas} linha(s), por exemplo {exemplo}",
        )


def ler_resumo_anual(path: Path, ano: int, spec: dict[str, Any]) -> pl.DataFrame:
    """Lê ``RESUMO_ANUAL_AAAA.CSV`` e devolve as colunas como texto, sem ``ANO``.

    Args:
        path: O CSV bruto (latin-1, sem aspas).
        ano: Ano da partição (do nome do arquivo).
        spec: Especificação de leitura do grupo (``wrangling.spec_for``).

    Raises:
        ContractError: Cabeçalho novo, ano diferente do arquivo ou mês fora de 1 a 12.
    """
    nome = path.name
    # A fonte tem aspas soltas no meio de um nome (``SURAMERICANAS "LAS"``): o leitor
    # do fetcher repara a leitura (ver ``reader._read_csv``) sem alterar o campo.
    frame = read_csv(path, spec)
    _conferir_cabecalho(frame, COLUNAS_RESUMO_ANUAL, GRUPO_RESUMO_ANUAL, nome)
    frame = _vazio_para_nulo(frame)
    _conferir_periodo(frame, nome, ANO=ano)
    meses = frame["MÊS"].str.strip_chars().cast(pl.Int64, strict=False)
    if meses.null_count() or (meses < 1).any() or (meses > 12).any():
        raise _erro(nome, "MÊS fora do intervalo de 1 a 12")
    return frame.drop("ANO")


@contextmanager
def txt_do_zip(path: Path) -> Iterator[Path]:
    """Extrai o ``.txt`` do ZIP dos microdados; some ao sair do bloco.

    Raises:
        ContractError: ZIP corrompido, sem um único ``.txt`` ou grande demais.
    """
    nome = path.name
    try:
        with zipfile.ZipFile(path) as zf:
            itens = [i for i in zf.infolist() if not i.is_dir()]
    except (zipfile.BadZipFile, OSError) as exc:
        raise _erro(nome, f"ZIP ilegível ({exc})") from exc
    if len(itens) != 1 or not itens[0].filename.lower().endswith(".txt"):
        raise _erro(
            nome, f"o ZIP deveria ter um só .txt, tem {[i.filename for i in itens]}"
        )
    if itens[0].file_size > LIMITE_TXT_MICRODADOS:
        raise _erro(
            nome,
            f"o .txt tem {itens[0].file_size} bytes, acima do limite de "
            f"{LIMITE_TXT_MICRODADOS}",
        )
    try:
        with extracted_archive(path, target_extensions=(".txt",)) as extraido:
            yield extraido
    except StorageError as exc:
        raise _erro(nome, f"falha ao extrair o .txt ({exc})") from exc


def ler_microdados(
    path: Path, grupo: str, ano: int, mes: int, spec: dict[str, Any], *, nome: str
) -> pl.DataFrame:
    """Lê o ``.txt`` de ``BASICAAAAA-MM`` ou ``COMBINADAAAAA-MM``.

    Args:
        path: O ``.txt`` extraído do ZIP (latin-1, todos os campos entre aspas).
        grupo: ``dados-estatisticos-microdados-basica`` ou ``-combinada``.
        ano: Ano da partição.
        mes: Mês da partição.
        spec: Especificação de leitura do grupo.
        nome: Nome do arquivo bruto, para as mensagens (o ``.txt`` é temporário).

    Returns:
        Todas as colunas da fonte, como texto (``nr_ano_referencia`` e
        ``nr_mes_referencia`` ficam: são atributos do dado).

    Raises:
        ContractError: Cabeçalho novo, ou ano ou mês de referência diferentes do
            arquivo.
    """
    colunas = _ESQUEMAS[grupo]
    frame = read_csv(path, spec)
    _conferir_cabecalho(frame, colunas, grupo, nome)
    frame = _vazio_para_nulo(frame)
    _conferir_periodo(frame, nome, nr_ano_referencia=ano, nr_mes_referencia=mes)
    return frame


def ler_voos_frequencias(
    path: Path, dia: dt.date, spec: dict[str, Any]
) -> pl.DataFrame:
    """Lê ``REGISTROS_AAAA-MM-DD.CSV`` (UTF-8 com BOM, aviso de fuso, 28 colunas).

    Args:
        path: O CSV bruto.
        dia: O dia do arquivo (do nome): vira a coluna ``dt_arquivo``.
        spec: Especificação de leitura do grupo.

    Returns:
        ``dt_arquivo`` (tipo data) e as 28 colunas da fonte, como texto.

    Raises:
        ContractError: Aviso de fuso ausente ou diferente do de horários em UTC,
            cabeçalho novo ou chave ``(Nº SIROS, Nº Etapa)`` repetida no dia.
    """
    nome = path.name
    with open(path, "rb") as fh:
        primeira = fh.readline(4096).decode("utf-8-sig", errors="replace").strip()
    if primeira != PREAMBULO_VOOS_FREQUENCIAS:
        # Todos os dias do catálogo (2024 em diante) trazem o aviso de fuso. Sem ele,
        # ou com outro texto, não se sabe em que fuso estão os horários.
        raise _erro(
            nome,
            f"a primeira linha deveria ser o aviso {PREAMBULO_VOOS_FREQUENCIAS!r} "
            f"(fuso dos horários) e é {primeira[:60]!r}; o formato ou o fuso pode "
            "ter mudado",
        )
    pular = 1
    frame = read_csv(path, {**spec, "skip_rows": spec.get("skip_rows", 0) + pular})
    _conferir_cabecalho(frame, COLUNAS_VOOS_FREQUENCIAS, GRUPO_VOOS_FREQUENCIAS, nome)
    frame = _vazio_para_nulo(frame)
    _conferir_chave(frame, ("Nº SIROS", "Nº Etapa"), nome)
    return frame.select(pl.lit(dia).alias("dt_arquivo"), pl.all())
