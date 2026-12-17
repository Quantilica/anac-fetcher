"""Leitura dos CSV de tarifas de passagem para o lake.

Os dois conjuntos (domésticas e internacionais) têm um CSV por mês, e a ANAC mudou o
arquivo ao longo do tempo sem avisar: os nomes de coluna (``ANO;MES;EMPRESA;...`` até
2019, no mínimo, e ``nr_ano_referencia;...`` depois; ``CLASSE IDA`` com espaço nas
internacionais antigas), o separador decimal (vírgula; ponto nas internacionais de
2025) e o número de casas (1 ou 2). Cada arquivo é lido como texto e o cabeçalho é
conferido contra os que a fonte já publicou. Os nomes das colunas, o decimal e os
tipos são do contrato de colunas do dataset (``contratos/``): o contrato aceita os
dois cabeçalhos e o decimal com vírgula ou ponto, e recusa o mês com um valor que não
cabe no tipo (``max_invalid_frac = 0`` na tarifa e nos assentos).

Aqui ficam só as conferências de estrutura: o cabeçalho conhecido, o período do dado
igual ao do nome do arquivo e os campos obrigatórios (empresa, origem, destino, tarifa
e assentos). Nenhuma regra de dados
é inventada: ``9999`` em ``codigo_icao_retorno`` (viagem sem retorno) e ``9`` em
``codigo_classe_volta`` ficam como a fonte os publica. O campo vazio e o texto ``NA``
(que o leitor do fetcher lê como nulo em todos os conjuntos) viram nulo.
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

# Posições obrigatórias: empresa, origem, destino e as duas últimas colunas (tarifa e
# assentos), que nunca vêm vazias.
_OBRIGATORIAS = (2, 3, 4, -2, -1)
_PERIODO = r"^\d{1,6}$"


def _erro(nome: str, mensagem: str) -> ContractError:
    return ContractError(f"{nome}: {mensagem}")


def ler_tarifas(
    path: Path, grupo: str, ano: int, mes: int, spec: dict[str, Any]
) -> pl.DataFrame:
    """Lê o CSV de um mês e devolve as colunas de dados como texto.

    Args:
        path: O CSV bruto.
        grupo: ``tarifas-aereas-domesticas`` ou ``tarifas-aereas-internacionais``.
        ano: Ano da partição (do nome do arquivo).
        mes: Mês da partição.
        spec: Especificação de leitura do grupo (``wrangling.spec_for``).

    Returns:
        As colunas de dados com o cabeçalho da fonte, sem as duas primeiras (ano e
        mês, que são as partições), todas como texto sem espaços nas pontas.

    Raises:
        ContractError: Cabeçalho que a fonte nunca publicou, ano ou mês do dado
            diferentes do arquivo ou campo obrigatório vazio.
    """
    nome = path.name
    frame = read_csv(path, spec)
    colunas = [c.lstrip("\ufeff").strip() for c in frame.columns]
    conhecidos = _CABECALHOS[grupo]
    if tuple(colunas) not in conhecidos:
        raise _erro(
            nome,
            f"cabeçalho que a fonte nunca publicou para {grupo}: {colunas}; "
            f"conhecidos: {[list(c) for c in conhecidos]}",
        )
    frame.columns = colunas
    frame = frame.with_columns(pl.all().str.strip_chars())

    for posicao, esperado in ((0, ano), (1, mes)):
        coluna = colunas[posicao]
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

    for posicao in _OBRIGATORIAS:
        coluna = colunas[posicao]
        vazios = frame[coluna].null_count() + int((frame[coluna] == "").sum())
        if vazios:
            raise _erro(nome, f"{coluna} vazio em {vazios} linha(s)")

    return frame.drop(colunas[0], colunas[1])
