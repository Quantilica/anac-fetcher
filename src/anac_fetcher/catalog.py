"""ANAC unified dataset catalog.

Aggregates all groups from all catalog modules:
- catalog_vra:                  Voo Regular Ativo (voos, atrasos, cancelamentos)
- catalog_rab:                   Registro Aeronáutico Brasileiro (cadastro de aeronaves)
- catalog_ocorrencias:            Ocorrências Aeronáuticas (CENIPA)
- catalog_aerodromos:              Infraestrutura de aeródromos
- catalog_dados_estatisticos:      Dados Estatísticos do Transporte Aéreo
- catalog_drones:                  Drones cadastrados (SISANT)
- catalog_atrasos:                 Percentuais de atrasos e cancelamentos
- catalog_empresas_aereas:         Empresas Aéreas Nacionais
- catalog_movimentacao:            Dados de Movimentação Aeroportuária
- catalog_recomendacoes:           Recomendações de Segurança Aeronáutica
- catalog_tarifas:                 Tarifas aéreas de passageiros (portal DataSAS)
- catalog_resumo_anual:            Dados Estatísticos: resumo anual (portal DataSAS)
- catalog_microdados:              Dados Estatísticos: microdados (portal DataSAS)
- catalog_voos_frequencias:        Registro de Serviços Aéreos: voos em frequências
                                   (portal DataSAS)

Public API is stable across future waves (mais grupos podem ser adicionados
sem quebrar esta interface).
"""

import datetime as dt
import re

from ._catalog_base import DatasetEntry, GroupInfo
from .catalog_aerodromos import (
    AERODROMO_GROUP_KEYS,
    GROUP_ALIASES_AERODROMOS,
    GROUPS_AERODROMOS,
)
from .catalog_atrasos import GROUP_ALIASES_ATRASOS, GROUPS_ATRASOS
from .catalog_dados_estatisticos import (
    GROUP_ALIASES_DADOS_ESTATISTICOS,
    GROUPS_DADOS_ESTATISTICOS,
)
from .catalog_drones import GROUP_ALIASES_DRONES, GROUPS_DRONES
from .catalog_empresas_aereas import (
    GROUP_ALIASES_EMPRESAS_AEREAS,
    GROUPS_EMPRESAS_AEREAS,
)
from .catalog_microdados import (
    GROUP_ALIASES_MICRODADOS,
    GROUPS_MICRODADOS,
    MACRO_MICRODADOS,
)
from .catalog_movimentacao import GROUP_ALIASES_MOVIMENTACAO, GROUPS_MOVIMENTACAO
from .catalog_ocorrencias import GROUP_ALIASES_OCORRENCIAS, GROUPS_OCORRENCIAS
from .catalog_rab import GROUP_ALIASES_RAB, GROUPS_RAB
from .catalog_recomendacoes import (
    GROUP_ALIASES_RECOMENDACOES,
    GROUPS_RECOMENDACOES,
)
from .catalog_resumo_anual import GROUP_ALIASES_RESUMO_ANUAL, GROUPS_RESUMO_ANUAL
from .catalog_tarifas import GROUP_ALIASES_TARIFAS, GROUPS_TARIFAS
from .catalog_voos_frequencias import (
    GROUP_ALIASES_VOOS_FREQUENCIAS,
    GROUPS_VOOS_FREQUENCIAS,
)
from .catalog_vra import GROUP_ALIASES_VRA, GROUPS_VRA

__all__ = [
    "DatasetEntry",
    "GroupInfo",
    "GROUPS",
    "GROUP_ALIASES",
    "ALL_GROUP_KEYS",
    "AERODROMO_GROUP_KEYS",
    "resolve_group",
    "expand_group",
    "list_datasets",
    "split_periodo",
]

GROUPS: dict[str, GroupInfo] = {
    **GROUPS_VRA,
    **GROUPS_RAB,
    **GROUPS_OCORRENCIAS,
    **GROUPS_AERODROMOS,
    **GROUPS_DADOS_ESTATISTICOS,
    **GROUPS_DRONES,
    **GROUPS_ATRASOS,
    **GROUPS_EMPRESAS_AEREAS,
    **GROUPS_MOVIMENTACAO,
    **GROUPS_RECOMENDACOES,
    **GROUPS_TARIFAS,
    **GROUPS_RESUMO_ANUAL,
    **GROUPS_MICRODADOS,
    **GROUPS_VOOS_FREQUENCIAS,
}

GROUP_ALIASES: dict[str, str] = {
    **GROUP_ALIASES_VRA,
    **GROUP_ALIASES_RAB,
    **GROUP_ALIASES_OCORRENCIAS,
    **GROUP_ALIASES_AERODROMOS,
    **GROUP_ALIASES_DADOS_ESTATISTICOS,
    **GROUP_ALIASES_DRONES,
    **GROUP_ALIASES_ATRASOS,
    **GROUP_ALIASES_EMPRESAS_AEREAS,
    **GROUP_ALIASES_MOVIMENTACAO,
    **GROUP_ALIASES_RECOMENDACOES,
    **GROUP_ALIASES_TARIFAS,
    **GROUP_ALIASES_RESUMO_ANUAL,
    **GROUP_ALIASES_MICRODADOS,
    **GROUP_ALIASES_VOOS_FREQUENCIAS,
}

ALL_GROUP_KEYS: list[str] = list(GROUPS)

# Macro-aliases that expand to a list of canonical group ids (analogous to
# the "shpc" macro-alias in anp-fetcher).
_MACRO_GROUPS: dict[str, list[str]] = {
    "aerodromos": AERODROMO_GROUP_KEYS,
    "tarifas": list(GROUPS_TARIFAS),
    "microdados": list(MACRO_MICRODADOS),
    # Tudo o que vem do portal DataSAS (e não do servidor de dados abertos).
    "datasas": [
        *GROUPS_TARIFAS,
        *GROUPS_RESUMO_ANUAL,
        *GROUPS_MICRODADOS,
        *GROUPS_VOOS_FREQUENCIAS,
    ],
}


def resolve_group(key: str) -> str | None:
    """Resolve a group key or alias to a canonical group id.

    Does not resolve macro-aliases (see :func:`expand_group`), since those
    map to multiple groups.

    Args:
        key: The group key or alias to resolve.

    Returns:
        The canonical group id if found, otherwise None.
    """
    if key in GROUPS:
        return key
    return GROUP_ALIASES.get(key)


def expand_group(key: str) -> list[str]:
    """Expand a group key, alias, or macro-alias to canonical group id(s).

    Args:
        key: The group key, alias, or macro-alias to expand.

    Returns:
        A list of canonical group ids. Returns an empty list if the key
        is not recognized.
    """
    if key in _MACRO_GROUPS:
        return list(_MACRO_GROUPS[key])
    canon = resolve_group(key)
    return [canon] if canon is not None else []


# Só dígitos ASCII: ``\d`` aceitaria algarismos de outros alfabetos (``２０２４``), que
# o ``int`` converte.
_PERIODO = re.compile(
    r"(?P<ano>[0-9]{4})(?:-(?P<mes>[0-9]{2})(?:-(?P<dia>[0-9]{2}))?)?", re.ASCII
)


def split_periodo(key: str) -> tuple[str, str | None]:
    """Separa ``grupo@periodo`` em ``(grupo, periodo)`` (sem ``@``, ``None``).

    O período é ``AAAA``, ``AAAA-MM`` ou ``AAAA-MM-DD`` (este só nos conjuntos
    diários). É o caminho da carga em fatias dos conjuntos grandes
    (``sync registro-servicos-aereos-frequencias@2024``).

    Raises:
        ValueError: Período que não é uma data válida em um desses formatos.
    """
    grupo, sep, periodo = key.partition("@")
    if not sep:
        return key, None
    achado = _PERIODO.fullmatch(periodo)
    valido = achado is not None
    if achado is not None and achado["mes"]:
        try:
            dt.date(int(achado["ano"]), int(achado["mes"]), int(achado["dia"] or 1))
        except ValueError:
            valido = False
    if not valido:
        raise ValueError(
            f"Período inválido em {key!r}: use grupo@AAAA, grupo@AAAA-MM ou "
            "grupo@AAAA-MM-DD"
        )
    return grupo, periodo


def _no_periodo(entry: DatasetEntry, periodo: str) -> bool:
    achado = _PERIODO.fullmatch(periodo)
    assert achado is not None
    if entry["year"] != int(achado["ano"]):
        return False
    if achado["mes"] is not None and entry["month"] != int(achado["mes"]):
        return False
    return achado["dia"] is None or entry.get("day") == int(achado["dia"])


def list_datasets(group: str | None = None) -> list[DatasetEntry]:
    """Return all dataset entries, optionally filtered by group.

    Args:
        group: The canonical group id or alias to filter datasets by, with an
            optional period (``group@2024``, ``group@2024-06`` or, for daily
            groups, ``group@2024-06-15``) that keeps the entries of that year,
            month (or day). If None, returns all datasets across
            all groups.

    Returns:
        A list of DatasetEntry objects.

    Raises:
        ValueError: If a group is specified but not found in the catalog, or the
            period is not a valid ``YYYY``, ``YYYY-MM`` or ``YYYY-MM-DD``.
    """
    if group is not None:
        base, periodo = split_periodo(group)
        canon = resolve_group(base)
        if canon is None:
            raise ValueError(f"Unknown group: {group!r}")
        entries = list(GROUPS[canon]["entries"])
        if periodo is not None:
            entries = [e for e in entries if _no_periodo(e, periodo)]
        return entries
    return [entry for info in GROUPS.values() for entry in info["entries"]]
