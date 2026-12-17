"""Leitura dos CSV de tarifas de passagem para o lake.

Os dois conjuntos (domésticas e internacionais) têm um CSV por mês, e a ANAC mudou o
arquivo ao longo do tempo sem avisar: os nomes de coluna (``ANO;MES;EMPRESA;...`` até
2019, no mínimo, e ``nr_ano_referencia;...`` depois; ``CLASSE IDA`` com espaço nas
internacionais antigas), o separador decimal (vírgula; ponto nas internacionais de
2025) e o número de casas (1 ou 2). Cada arquivo é lido como texto, o cabeçalho é
conferido contra os que a fonte já publicou e traduzido para os nomes canônicos, o
decimal é decidido **por arquivo** e os valores são convertidos com validação estrita:
um valor que não cabe no tipo recusa o mês, nunca vira nulo nem é arredondado.

Nenhuma regra de dados é inventada: ``9999`` em ``sg_icao_retorno`` (viagem sem
retorno) e ``9`` em ``cd_classe_volta`` ficam como a fonte os publica. O campo vazio e
o texto ``NA`` (que o leitor do fetcher lê como nulo em todos os conjuntos) viram nulo.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import polars as pl

from .catalog_tarifas import (
    CABECALHOS_DOMESTICAS,
    CABECALHOS_INTERNACIONAIS,
    GRUPO_DOMESTICAS,
    GRUPO_INTERNACIONAIS,
)
from .reader import read_csv
from .wrangling import ContractError

__all__ = ["GRUPOS_TARIFAS", "ler_tarifas"]

GRUPOS_TARIFAS = frozenset({GRUPO_DOMESTICAS, GRUPO_INTERNACIONAIS})

_CABECALHOS = {
    GRUPO_DOMESTICAS: CABECALHOS_DOMESTICAS,
    GRUPO_INTERNACIONAIS: CABECALHOS_INTERNACIONAIS,
}

# Colunas de classe: o campo vazio é nulo; o resto fica como a fonte publica.
_CLASSES = ("cd_classe_ida", "cd_classe_volta")
_OBRIGATORIAS_TEXTO = ("sg_empresa_icao", "sg_icao_origem", "sg_icao_destino")

# Cabem em decimal(12,2) (até 10 dígitos inteiros) e em inteiro de 32 bits (até 9
# dígitos); o que passa disso é erro do arquivo, não um estouro do leitor.
_TARIFA = r"^-?\d{1,10}(\.\d{1,2})?$"
_PERIODO = r"^\d{1,6}$"
_ASSENTOS = r"^-?\d{1,9}$"


def _erro(nome: str, mensagem: str) -> ContractError:
    return ContractError(f"{nome}: {mensagem}")


def ler_tarifas(
    path: Path, grupo: str, ano: int, mes: int, spec: dict[str, Any]
) -> pl.DataFrame:
    """Lê o CSV de um mês e devolve as colunas canônicas tipadas.

    Args:
        path: O CSV bruto.
        grupo: ``tarifas-aereas-domesticas`` ou ``tarifas-aereas-internacionais``.
        ano: Ano da partição (do nome do arquivo).
        mes: Mês da partição.
        spec: Especificação de leitura do grupo (``wrangling.spec_for``).

    Returns:
        As colunas de dados (sem ``ano`` e ``mes``, que são as partições): textos,
        ``nr_tarifa`` decimal com 2 casas e ``nr_assentos`` inteiro de 32 bits.

    Raises:
        ContractError: Cabeçalho que a fonte nunca publicou, ano ou mês do dado
            diferentes do arquivo, decimal misto, valor fora do formato ou campo
            obrigatório vazio.
    """
    nome = path.name
    frame = read_csv(path, spec)
    colunas = [c.lstrip("﻿").strip() for c in frame.columns]
    conhecidos = _CABECALHOS[grupo]
    if tuple(colunas) not in conhecidos:
        raise _erro(
            nome,
            f"cabeçalho que a fonte nunca publicou para {grupo}: {colunas}; "
            f"conhecidos: {[list(c) for c in conhecidos]}",
        )
    frame.columns = list(conhecidos[-1])
    frame = frame.with_columns(pl.all().str.strip_chars())

    for coluna, esperado in (("nr_ano_referencia", ano), ("nr_mes_referencia", mes)):
        valores = frame[coluna]
        if (
            valores.null_count()
            or not valores.str.contains(_PERIODO).all()
            or (valores.cast(pl.Int64) != esperado).any()
        ):
            raise _erro(
                nome,
                f"{coluna} diferente de {esperado} (o arquivo é da partição "
                f"{ano}-{mes:02d}); dado de outro período não entra na partição",
            )

    for coluna in _OBRIGATORIAS_TEXTO:
        vazios = frame[coluna].null_count() + int((frame[coluna] == "").sum())
        if vazios:
            raise _erro(nome, f"{coluna} vazio em {vazios} linha(s)")

    tarifa = frame["nr_tarifa"]
    com_virgula = bool(tarifa.str.contains(",", literal=True).any())
    com_ponto = bool(tarifa.str.contains(".", literal=True).any())
    if com_virgula and com_ponto:
        raise _erro(nome, "nr_tarifa mistura vírgula e ponto como separador decimal")
    if com_virgula:
        tarifa = tarifa.str.replace_all(",", ".", literal=True)
    invalidas = tarifa.null_count() + int((~tarifa.str.contains(_TARIFA)).sum())
    if invalidas:
        raise _erro(
            nome,
            f"nr_tarifa vazia ou fora do formato (número com até 10 dígitos inteiros e "
            f"2 casas decimais) em {invalidas} linha(s)",
        )
    assentos = frame["nr_assentos"]
    invalidos = assentos.null_count() + int((~assentos.str.contains(_ASSENTOS)).sum())
    if invalidos:
        raise _erro(
            nome,
            f"nr_assentos vazio, não inteiro ou fora do intervalo (até 9 dígitos) em "
            f"{invalidos} linha(s)",
        )

    saida = frame.with_columns(
        tarifa.cast(pl.Decimal(12, 2)).alias("nr_tarifa"),
        assentos.cast(pl.Int32).alias("nr_assentos"),
        *(
            pl.when(pl.col(c) == "").then(None).otherwise(pl.col(c)).alias(c)
            for c in _CLASSES
            if c in frame.columns
        ),
    )
    return saida.drop("nr_ano_referencia", "nr_mes_referencia")
