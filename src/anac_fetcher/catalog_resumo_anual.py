"""ANAC Dados Estatísticos do Transporte Aéreo: resumo anual (portal DataSAS).

Tema 2 do DataSAS, "Dados Mensais Consolidados": um CSV por ano
(``RESUMO_ANUAL_AAAA.CSV``, de 2000 ao ano corrente) e o ``BASE_10_ANOS.ZIP``, que
reúne os dez últimos. O portal não filtra esse tema por ano (a grade vem inteira) e
não tem endereço por arquivo (ver :mod:`anac_fetcher.datasas`): cada entrada leva um
endereço sintético e estável com o nome do arquivo.

**Redundância com** ``dados-estatisticos``: os 38 campos e os valores são os do
``Dados_Estatisticos.csv`` dos dados abertos, dividido por ano (conferido em
2026-12-17: 2.352 linhas de 2019 e 1.224 de 2000 idênticas campo a campo; só mudam o
nome das colunas e a codificação, latin-1 aqui). O ``BASE_10_ANOS.ZIP`` é a união dos
``RESUMO_ANUAL_2016`` a ``2026`` e fica fora do catálogo. O grupo existe para quem
quer o histórico por ano; o conteúdo não é novo.
"""

from __future__ import annotations

import datetime as dt

from ._catalog_base import DatasetEntry, GroupInfo
from .datasas import montar_endereco
from .esquemas_datasas import COLUNAS_RESUMO_ANUAL, cabecalho

__all__ = [
    "CABECALHO_RESUMO_ANUAL",
    "GROUPS_RESUMO_ANUAL",
    "GROUP_ALIASES_RESUMO_ANUAL",
    "GRUPO_RESUMO_ANUAL",
    "PRIMEIRO_ANO_RESUMO_ANUAL",
    "TEMA_RESUMO_ANUAL",
    "resumo_anual",
]

_SOURCE = "anac-datasas"

GRUPO_RESUMO_ANUAL = "dados-estatisticos-resumo-anual"
TEMA_RESUMO_ANUAL = 2
PRIMEIRO_ANO_RESUMO_ANUAL = 2000

#: Cabeçalho do CSV da fonte (o único publicado até hoje, em todos os anos).
CABECALHO_RESUMO_ANUAL: tuple[str, ...] = cabecalho(COLUNAS_RESUMO_ANUAL)


def nome_no_portal(ano: int) -> str:
    """O nome do arquivo do ano na grade do portal."""
    return f"RESUMO_ANUAL_{ano}.CSV"


def resumo_anual(today: dt.date | None = None) -> list[DatasetEntry]:
    """Uma entrada por ano, de 2000 ao de ``today``; o ano corrente pode faltar."""
    today = today or dt.date.today()
    entradas: list[DatasetEntry] = []
    for ano in range(PRIMEIRO_ANO_RESUMO_ANUAL, today.year + 1):
        entry = DatasetEntry(
            id=f"{GRUPO_RESUMO_ANUAL}_{ano}",
            base_id=GRUPO_RESUMO_ANUAL,
            name=f"Dados Estatísticos: resumo anual — {ano}",
            url=montar_endereco(TEMA_RESUMO_ANUAL, arquivo=nome_no_portal(ano)),
            ext="csv",
            group=GRUPO_RESUMO_ANUAL,
            source=_SOURCE,
            year=ano,
            semester=None,
            month=None,
        )
        if ano == today.year:
            entry["pending_publication"] = True
        entradas.append(entry)
    return entradas


GROUPS_RESUMO_ANUAL: dict[str, GroupInfo] = {
    GRUPO_RESUMO_ANUAL: {
        "name": "Dados Estatísticos do Transporte Aéreo — resumo anual (DataSAS)",
        "entries": resumo_anual(),
    },
}

GROUP_ALIASES_RESUMO_ANUAL: dict[str, str] = {
    "resumo-anual": GRUPO_RESUMO_ANUAL,
}
