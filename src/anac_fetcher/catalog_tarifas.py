"""ANAC Tarifas Aéreas de Passageiros (portal DataSAS).

Microdados de tarifas aéreas comercializadas, domésticas e internacionais,
agregados por empresa, rota e tarifa (Resolução ANAC nº 437/2017), publicados
mensalmente no portal DataSAS (``sas.anac.gov.br``), fora dos dados abertos da
ANAC. O portal não tem URL por arquivo (ver :mod:`anac_fetcher.datasas`): cada
entrada leva um endereço **sintético e estável** (tema, ano e mês) que só
identifica a entrada; o nome do arquivo (que a ANAC nem sempre mantém no padrão,
como ``202605 (1).CSV``) é resolvido pela grade do portal na coleta.

Grupos:

- ``tarifas-aereas-domesticas`` (tema 14): de 2002-01 ao mês corrente. Os meses
  mais recentes ainda podem não estar na grade (``pending_publication``).
- ``tarifas-aereas-internacionais`` (tema 17): 2011-01 a 2025-12. O histórico é
  fechado (a consulta pública 03/2025 propõe encerrar o registro das tarifas
  internacionais). A grade lista meses que não têm arquivo de verdade (o portal
  devolve um ZIP sem membros): ficam fora do catálogo, ver
  :data:`INTERNACIONAIS_SEM_ARQUIVO`.

O ``dataset_id``, o grupo e a pasta no bruto são o mesmo nome (norma de
identificadores); o id da entrada é ``<grupo>_AAAA-MM``.
"""

from __future__ import annotations

import datetime as dt

from ._catalog_base import DatasetEntry, GroupInfo
from .datasas import montar_endereco

__all__ = [
    "CABECALHOS_DOMESTICAS",
    "CABECALHOS_INTERNACIONAIS",
    "GROUPS_TARIFAS",
    "GROUP_ALIASES_TARIFAS",
    "GRUPO_DOMESTICAS",
    "GRUPO_INTERNACIONAIS",
    "INDICES_SEM_ROTULO",
    "INTERNACIONAIS_SEM_ARQUIVO",
    "TEMA_DOMESTICAS",
    "TEMA_INTERNACIONAIS",
    "TEMAS_POR_GRUPO",
    "TRADUCAO_CABECALHOS",
    "cabecalho_conhecido",
    "normalizar_cabecalho",
]

_SOURCE = "anac-datasas"

GRUPO_DOMESTICAS = "tarifas-aereas-domesticas"
GRUPO_INTERNACIONAIS = "tarifas-aereas-internacionais"

#: Códigos dos temas no DataSAS.
TEMA_DOMESTICAS = 14
TEMA_INTERNACIONAIS = 17

TEMAS_POR_GRUPO: dict[str, int] = {
    GRUPO_DOMESTICAS: TEMA_DOMESTICAS,
    GRUPO_INTERNACIONAIS: TEMA_INTERNACIONAIS,
}

_PRIMEIRO_MES_DOMESTICAS = (2002, 1)
_PRIMEIRO_MES_INTERNACIONAIS = (2011, 1)
_ULTIMO_MES_INTERNACIONAIS = (2025, 12)

# Meses do fim do catálogo das domésticas que a ANAC ainda pode não ter publicado.
# O atraso observado em 2026 foi de 3 a 7 semanas depois do fim do mês, e junho e
# julho saíram juntos, em agosto (dois meses de atraso): o mês corrente e os três
# anteriores ficam "pendentes". Um mês mais antigo que isso ausente da grade é erro
# (a fonte pulou um mês ou mudou a grade).
PENDING_MAX_MONTHS = 3

#: Meses que a grade das internacionais lista, mas sem arquivo: o portal entrega um
#: ZIP sem nenhum membro (22 bytes). Na grade, esses meses não têm tamanho e levam a
#: data 07/08/2017 18:27:03; os meses com dado têm tamanho e outra data. São os 63
#: meses de 2011 a 2014, de 2015 (menos junho) e de agosto, outubro, novembro e
#: dezembro de 2016. Conferido contra o portal em 16/12/2026: 14 destes meses
#: (espalhados por 2011 a 2016) vieram vazios, e 5 meses com tamanho na grade
#: (2015-06, 2016-01, 2018-01, 2020-01, 2025-12) vieram com dado.
INTERNACIONAIS_SEM_ARQUIVO: frozenset[tuple[int, int]] = frozenset(
    {(ano, mes) for ano in range(2011, 2015) for mes in range(1, 13)}
    | {(2015, mes) for mes in range(1, 13) if mes != 6}
    | {(2016, mes) for mes in (8, 10, 11, 12)}
)

# Cabeçalhos que o CSV da fonte já teve (a ANAC trocou os nomes de coluna ao longo do
# tempo). Só estes são aceitos: um cabeçalho novo é erro alto, não dado errado.
CABECALHOS_DOMESTICAS: tuple[tuple[str, ...], ...] = (
    ("ANO", "MES", "EMPRESA", "ORIGEM", "DESTINO", "TARIFA", "ASSENTOS"),
    (
        "nr_ano_referencia",
        "nr_mes_referencia",
        "sg_empresa_icao",
        "sg_icao_origem",
        "sg_icao_destino",
        "nr_tarifa",
        "nr_assentos",
    ),
    # Rótulos descritivos (de 2017-11 a 2022-10, com lacunas): ``Tarifa-N`` é só o
    # nome da coluna, o valor é a tarifa em reais como nas outras variantes.
    (
        "Ano de Referência",
        "Mês de Referência",
        "ICAO Empresa Aérea",
        "ICAO Aeródromo Origem",
        "ICAO Aeródromo Destino",
        "Tarifa-N",
        "Assentos Comercializados",
    ),
)


#: Nome de uma primeira coluna sem rótulo (índice de linha ``"1"``, ``"2"``... que
#: alguns meses trazem antes das colunas): vazio no CSV, ``coluna_1`` depois do leitor.
INDICES_SEM_ROTULO = ("", "coluna_1")

CABECALHOS_INTERNACIONAIS: tuple[tuple[str, ...], ...] = (
    (
        "ANO",
        "MES",
        "EMPRESA",
        "ORIGEM",
        "DESTINO",
        "RETORNO",
        "CLASSE IDA",
        "CLASSE VOLTA",
        "TARIFA",
        "ASSENTOS",
    ),
    (
        "nr_ano_referencia",
        "nr_mes_referencia",
        "sg_empresa_icao",
        "sg_icao_origem",
        "sg_icao_destino",
        "sg_icao_retorno",
        "cd_classe_ida",
        "cd_classe_volta",
        "nr_tarifa",
        "nr_assentos",
    ),
    # Rótulos descritivos (de 2023-05 a 2023-07), sem as colunas de classe;
    # ``Tarifa-Nominal`` é só o nome da coluna.
    (
        "Ano de Referência",
        "Mês de Referência",
        "ICAO Empresa Aérea",
        "ICAO Aeródromo Origem",
        "ICAO Aeródromo Destino",
        "ICAO Aeródromo Retorno",
        "Tarifa-Nominal",
        "Assentos",
    ),
)

#: Cabeçalho descritivo -> nomes de coluna do cabeçalho mais novo, na mesma ordem: os
#: nomes que o resto do conversor e o contrato de colunas conhecem.
TRADUCAO_CABECALHOS: dict[tuple[str, ...], tuple[str, ...]] = {
    CABECALHOS_DOMESTICAS[2]: CABECALHOS_DOMESTICAS[1],
    CABECALHOS_INTERNACIONAIS[2]: (
        "nr_ano_referencia",
        "nr_mes_referencia",
        "sg_empresa_icao",
        "sg_icao_origem",
        "sg_icao_destino",
        "sg_icao_retorno",
        "nr_tarifa",
        "nr_assentos",
    ),
}


def cabecalho_conhecido(grupo: str, colunas: list[str]) -> bool:
    """O cabeçalho do CSV é um dos que a fonte já publicou para o grupo?"""
    conhecidos = (
        CABECALHOS_DOMESTICAS
        if grupo == GRUPO_DOMESTICAS
        else CABECALHOS_INTERNACIONAIS
    )
    return normalizar_cabecalho(colunas) in conhecidos


def normalizar_cabecalho(colunas: list[str]) -> tuple[str, ...]:
    """Tira as aspas, o BOM e a coluna de índice sem rótulo do início do cabeçalho."""
    limpas = [c.lstrip("\ufeff").strip().strip('"').strip() for c in colunas]
    if len(limpas) > 1 and limpas[0] in INDICES_SEM_ROTULO:
        limpas = limpas[1:]
    return tuple(limpas)


def _indice(ano: int, mes: int) -> int:
    return ano * 12 + (mes - 1)


def _entrada(grupo: str, ano: int, mes: int, *, pendente: bool) -> DatasetEntry:
    rotulo = "domésticas" if grupo == GRUPO_DOMESTICAS else "internacionais"
    entry = DatasetEntry(
        id=f"{grupo}_{ano}-{mes:02d}",
        base_id=grupo,
        name=f"Tarifas aéreas {rotulo} — {ano}-{mes:02d}",
        url=montar_endereco(TEMAS_POR_GRUPO[grupo], ano, mes),
        ext="csv",
        group=grupo,
        source=_SOURCE,
        year=ano,
        semester=None,
        month=mes,
    )
    if pendente:
        entry["pending_publication"] = True
    return entry


def _meses(inicio: tuple[int, int], fim: tuple[int, int]) -> list[tuple[int, int]]:
    return [(i // 12, i % 12 + 1) for i in range(_indice(*inicio), _indice(*fim) + 1)]


def tarifas_domesticas(today: dt.date | None = None) -> list[DatasetEntry]:
    """Entradas mensais de 2002-01 até o mês de ``today`` (inclusive)."""
    today = today or dt.date.today()
    agora = _indice(today.year, today.month)
    return [
        _entrada(
            GRUPO_DOMESTICAS,
            ano,
            mes,
            pendente=agora - _indice(ano, mes) <= PENDING_MAX_MONTHS,
        )
        for ano, mes in _meses(_PRIMEIRO_MES_DOMESTICAS, (today.year, today.month))
    ]


def tarifas_internacionais() -> list[DatasetEntry]:
    """Entradas mensais de 2011-01 a 2025-12, sem os meses vazios na fonte."""
    return [
        _entrada(GRUPO_INTERNACIONAIS, ano, mes, pendente=False)
        for ano, mes in _meses(_PRIMEIRO_MES_INTERNACIONAIS, _ULTIMO_MES_INTERNACIONAIS)
        if (ano, mes) not in INTERNACIONAIS_SEM_ARQUIVO
    ]


GROUPS_TARIFAS: dict[str, GroupInfo] = {
    GRUPO_DOMESTICAS: {
        "name": "Tarifas Aéreas de Passageiros — Domésticas",
        "entries": tarifas_domesticas(),
    },
    GRUPO_INTERNACIONAIS: {
        "name": "Tarifas Aéreas de Passageiros — Internacionais",
        "entries": tarifas_internacionais(),
    },
}

GROUP_ALIASES_TARIFAS: dict[str, str] = {
    "tarifas-domesticas": GRUPO_DOMESTICAS,
    "tarifas-internacionais": GRUPO_INTERNACIONAIS,
}
