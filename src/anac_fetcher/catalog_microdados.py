"""ANAC Dados Estatísticos do Transporte Aéreo: microdados (portal DataSAS).

Tema 1 do DataSAS: dois arquivos por mês, de 2000-01 em diante.

- ``BASICAAAAA-MM.ZIP``: uma linha por etapa de voo (111 colunas, com o equipamento e
  as medidas de produção);
- ``COMBINADAAAAA-MM.ZIP``: as etapas combinadas por escala (90 colunas, com o
  COTRAN e sem o equipamento nem as medidas de produção).

O download é um ZIP que contém outro ZIP (``basica2019-01.txt`` dentro): o fetcher
guarda o ZIP interno, que é o arquivo que a ANAC chama de ``BASICA2019-01.ZIP``. Os
dois são tabelas distintas (esquemas e granularidade diferentes), um dataset cada.
O portal não tem endereço por arquivo (ver :mod:`anac_fetcher.datasas`): cada entrada
leva um endereço sintético e estável (tema, ano, mês e nome do arquivo).
"""

from __future__ import annotations

import datetime as dt

from ._catalog_base import DatasetEntry, GroupInfo
from .datasas import montar_endereco
from .esquemas_datasas import COLUNAS_BASICA, COLUNAS_COMBINADA, cabecalho

__all__ = [
    "CABECALHO_BASICA",
    "CABECALHO_COMBINADA",
    "GROUPS_MICRODADOS",
    "GROUP_ALIASES_MICRODADOS",
    "GRUPO_BASICA",
    "GRUPO_COMBINADA",
    "MACRO_MICRODADOS",
    "PENDING_MAX_MONTHS_MICRODADOS",
    "PREFIXO_NO_PORTAL",
    "TEMA_MICRODADOS",
    "microdados",
]

_SOURCE = "anac-datasas"

GRUPO_BASICA = "dados-estatisticos-microdados-basica"
GRUPO_COMBINADA = "dados-estatisticos-microdados-combinada"
TEMA_MICRODADOS = 1
_PRIMEIRO_MES = (2000, 1)

#: Prefixo do nome do arquivo na grade do portal, por grupo.
PREFIXO_NO_PORTAL: dict[str, str] = {
    GRUPO_BASICA: "BASICA",
    GRUPO_COMBINADA: "COMBINADA",
}

CABECALHO_BASICA: tuple[str, ...] = cabecalho(COLUNAS_BASICA)
CABECALHO_COMBINADA: tuple[str, ...] = cabecalho(COLUNAS_COMBINADA)

# O portal publica cerca de um mês e meio depois do fim do mês (2026: janeiro a
# outubro em dezembro). O mês corrente e os três anteriores ficam "pendentes"; um mês
# mais antigo ausente da grade é erro.
PENDING_MAX_MONTHS_MICRODADOS = 3


def _indice(ano: int, mes: int) -> int:
    return ano * 12 + (mes - 1)


def _entrada(grupo: str, ano: int, mes: int, *, pendente: bool) -> DatasetEntry:
    rotulo = "básica" if grupo == GRUPO_BASICA else "combinada"
    entry = DatasetEntry(
        id=f"{grupo}_{ano}-{mes:02d}",
        base_id=grupo,
        name=f"Dados Estatísticos: microdados, {rotulo} — {ano}-{mes:02d}",
        url=montar_endereco(
            TEMA_MICRODADOS,
            ano,
            mes,
            f"{PREFIXO_NO_PORTAL[grupo]}{ano}-{mes:02d}.ZIP",
        ),
        ext="zip",
        group=grupo,
        source=_SOURCE,
        year=ano,
        semester=None,
        month=mes,
    )
    if pendente:
        entry["pending_publication"] = True
    return entry


def microdados(grupo: str, today: dt.date | None = None) -> list[DatasetEntry]:
    """Entradas mensais de 2000-01 até o mês de ``today`` (inclusive)."""
    today = today or dt.date.today()
    agora = _indice(today.year, today.month)
    return [
        _entrada(
            grupo,
            i // 12,
            i % 12 + 1,
            pendente=agora - i <= PENDING_MAX_MONTHS_MICRODADOS,
        )
        for i in range(_indice(*_PRIMEIRO_MES), agora + 1)
    ]


GROUPS_MICRODADOS: dict[str, GroupInfo] = {
    GRUPO_BASICA: {
        "name": "Dados Estatísticos do Transporte Aéreo — microdados, básica",
        "entries": microdados(GRUPO_BASICA),
    },
    GRUPO_COMBINADA: {
        "name": "Dados Estatísticos do Transporte Aéreo — microdados, combinada",
        "entries": microdados(GRUPO_COMBINADA),
    },
}

GROUP_ALIASES_MICRODADOS: dict[str, str] = {
    "microdados-basica": GRUPO_BASICA,
    "microdados-combinada": GRUPO_COMBINADA,
}

#: Apelido que expande para as duas tabelas.
MACRO_MICRODADOS: list[str] = [GRUPO_BASICA, GRUPO_COMBINADA]
