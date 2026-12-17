"""Leitura dos CSV do DataSAS (resumo anual, microdados, voos em frequências).

Como nas tarifas (:mod:`anac_fetcher.tarifas_leitura`), cada arquivo é lido como
texto pelo leitor do fetcher (codificação decidida antes, aspas, BOM), o cabeçalho é
conferido contra o único que a fonte publicou e os valores são convertidos com
validação estrita: um valor que não cabe no tipo recusa o arquivo (``ContractError``
com a coluna, a contagem e um exemplo), nunca vira nulo nem é arredondado. O campo
vazio é nulo em todas as colunas; nenhuma regra de dados é inventada.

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

# Formato aceito por tipo (a conversão só roda em valor que casa; o resto é erro).
_FORMATOS = {
    "int32": r"^-?\d{1,10}$",
    "int64": r"^-?\d{1,18}$",
    "float64": r"^(-?\d+([.,]\d+)?|-?Inf)$",
    "data": r"^\d{4}-\d{2}-\d{2}$",
    "hora": r"^\d{2}:\d{2}:\d{2}$",
    "hora_curta": r"^\d{2}:\d{2}$",
    "instante": r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}(\.\d{1,6})?$",
    "instante_br": r"^\d{2}/\d{2}/\d{4} \d{2}:\d{2}:\d{2}$",
}
_PADRAO_LEGIVEL = {
    "int32": "inteiro de 32 bits",
    "int64": "inteiro de 64 bits",
    "float64": "número (vírgula ou ponto decimal)",
    "data": "data AAAA-MM-DD",
    "hora": "hora HH:MM:SS",
    "hora_curta": "hora HH:MM",
    "instante": "data e hora AAAA-MM-DD HH:MM:SS.ffffff",
    "instante_br": "data e hora DD/MM/AAAA HH:MM:SS",
}


def _converter(tipo: str, valores: pl.Expr) -> pl.Expr:
    if tipo == "int32":
        return valores.cast(pl.Int32, strict=False)
    if tipo == "int64":
        return valores.cast(pl.Int64, strict=False)
    if tipo == "float64":
        return valores.str.replace(",", ".", literal=True).cast(
            pl.Float64, strict=False
        )
    if tipo == "data":
        return valores.str.to_date("%Y-%m-%d", strict=False)
    if tipo == "hora":
        return valores.str.to_time("%H:%M:%S", strict=False)
    if tipo == "hora_curta":
        return valores.str.to_time("%H:%M", strict=False)
    if tipo == "instante":
        return valores.str.to_datetime("%Y-%m-%d %H:%M:%S%.f", strict=False)
    if tipo == "instante_br":
        return valores.str.to_datetime("%d/%m/%Y %H:%M:%S", strict=False)
    raise ValueError(tipo)  # pragma: no cover


def _erro(nome: str, mensagem: str) -> ContractError:
    return ContractError(f"{nome}: {mensagem}")


def _tipar(frame: pl.DataFrame, colunas: tuple[Coluna, ...], nome: str) -> pl.DataFrame:
    """Renomeia para os nomes do lake e converte cada coluna, de forma estrita.

    ``frame`` tem as colunas na ordem e com os nomes da fonte, todas como texto.
    """
    frame = frame.rename({c.origem: c.nome for c in colunas})
    vazio_para_nulo = [
        pl.when(pl.col(c.nome) == "").then(None).otherwise(pl.col(c.nome)).alias(c.nome)
        for c in colunas
    ]
    frame = frame.with_columns(vazio_para_nulo)

    tipadas = [c for c in colunas if c.tipo != "texto"]
    if tipadas:
        # Decimal misto (vírgula e ponto na mesma coluna do mesmo arquivo) é erro.
        for c in tipadas:
            if c.tipo != "float64":
                continue
            valores = frame[c.nome]
            if (
                valores.str.contains(",", literal=True).any()
                and valores.str.contains(".", literal=True).any()
            ):
                raise _erro(
                    nome, f"{c.nome} mistura vírgula e ponto como separador decimal"
                )
        fora_do_formato = frame.select(
            [
                (
                    pl.col(c.nome).is_not_null()
                    & ~pl.col(c.nome).str.contains(_FORMATOS[c.tipo])
                )
                .sum()
                .alias(c.nome)
                for c in tipadas
            ]
        ).row(0)
        for c, quantas in zip(tipadas, fora_do_formato, strict=True):
            if quantas:
                exemplo = frame.filter(
                    pl.col(c.nome).is_not_null()
                    & ~pl.col(c.nome).str.contains(_FORMATOS[c.tipo])
                )[c.nome][0]
                raise _erro(
                    nome,
                    f"{c.nome} fora do formato ({_PADRAO_LEGIVEL[c.tipo]}) em "
                    f"{quantas} linha(s), por exemplo {exemplo!r}",
                )
        antes = {c.nome: frame[c.nome].null_count() for c in tipadas}
        frame = frame.with_columns(
            [_converter(c.tipo, pl.col(c.nome)).alias(c.nome) for c in tipadas]
        )
        for c in tipadas:
            perdidos = frame[c.nome].null_count() - antes[c.nome]
            if perdidos:
                raise _erro(
                    nome,
                    f"{c.nome} com valor fora do intervalo do tipo "
                    f"({_PADRAO_LEGIVEL[c.tipo]}) em {perdidos} linha(s)",
                )
    return frame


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


def _conferir_periodo(frame: pl.DataFrame, nome: str, **esperado: int) -> None:
    """Cada coluna (nome no lake) tem de valer o inteiro esperado em todas as linhas."""
    for coluna, valor in esperado.items():
        serie = frame[coluna]
        if serie.null_count() or (serie != valor).any():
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
    """Lê ``RESUMO_ANUAL_AAAA.CSV`` e devolve as colunas do lake, sem ``ano``.

    Args:
        path: O CSV bruto (latin-1, sem aspas).
        ano: Ano da partição (do nome do arquivo).
        spec: Especificação de leitura do grupo (``wrangling.spec_for``).

    Raises:
        ContractError: Cabeçalho novo, ano diferente do arquivo, mês fora de 1 a 12,
            ou valor fora do formato do tipo.
    """
    nome = path.name
    # A fonte tem aspas soltas no meio de um nome (``SURAMERICANAS "LAS"``): o leitor
    # do fetcher repara a leitura (ver ``reader._read_csv``) sem alterar o campo.
    frame = read_csv(path, spec)
    _conferir_cabecalho(frame, COLUNAS_RESUMO_ANUAL, GRUPO_RESUMO_ANUAL, nome)
    frame = _tipar(frame, COLUNAS_RESUMO_ANUAL, nome)
    _conferir_periodo(frame, nome, ano=ano)
    meses = frame["mes"]
    if meses.null_count() or (meses < 1).any() or (meses > 12).any():
        raise _erro(nome, "mes fora do intervalo de 1 a 12")
    return frame.drop("ano")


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
        Todas as colunas da fonte, tipadas (``nr_ano_referencia`` e
        ``nr_mes_referencia`` ficam: são atributos do dado).

    Raises:
        ContractError: Cabeçalho novo, ano ou mês de referência diferentes do
            arquivo, ou valor fora do formato do tipo.
    """
    colunas = _ESQUEMAS[grupo]
    frame = read_csv(path, spec)
    _conferir_cabecalho(frame, colunas, grupo, nome)
    frame = _tipar(frame, colunas, nome)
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
        ``dt_arquivo`` e as 28 colunas da fonte, tipadas.

    Raises:
        ContractError: Aviso de fuso ausente ou diferente do de horários em UTC,
            cabeçalho novo, valor fora do formato do tipo ou chave
            ``(cd_siros, nr_etapa)`` repetida no dia.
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
    frame = _tipar(frame, COLUNAS_VOOS_FREQUENCIAS, nome)
    _conferir_chave(frame, ("cd_siros", "nr_etapa"), nome)
    return frame.select(pl.lit(dia).alias("dt_arquivo"), pl.all())
