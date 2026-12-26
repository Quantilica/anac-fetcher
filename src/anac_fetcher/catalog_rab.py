"""ANAC RAB (Registro Aeronáutico Brasileiro) catalog.

Cadastro de aeronaves registradas no Brasil. Um snapshot "atual" (sempre o
estado mais recente) mais um histórico mensal em
``.../Aeronaves/RAB/Historico_RAB/{YYYY-MM}.{ext}`` desde 2017-01.

O formato ``csv`` só passou a ser publicado no histórico a partir de
2024-09 (confirmado via listagem do servidor); antes disso só ``json``/``xls``
estão disponíveis. O mês 2019-05 não existe em nenhum formato. Outras lacunas
pontuais (ex.: alguns meses de 2022 sem ``json``) não foram mapeadas
individualmente — falhas de download por arquivo não interrompem a
sincronização (ver FetcherApp/plugin).

O arquivo do mês corrente é regenerado pela ANAC toda madrugada, e o do mês novo pode
não existir ainda no dia 1 (atraso de geração): o 404 desse dia é "ainda não publicado".
Por isso o mês corrente leva ``pending_publication``; os anteriores são firmes. (Os dias
4, 3 e 2 de out, nov e dez/2026 são só as primeiras versões que ficaram guardadas com
arquivo de dados, não a data em que o arquivo passou a existir.)
"""

import datetime as dt

from ._catalog_base import DatasetEntry, GroupInfo, _static

_SOURCE = "anac-dadosabertos"
_ROOT = "https://sistemas.anac.gov.br/dadosabertos/Aeronaves/RAB"
_HIST = f"{_ROOT}/Historico_RAB"

_MISSING_MONTHS = {(2019, 5)}
_MISSING_RAB_JSON = {
    (2019, 12),
    (2022, 9),
    (2022, 10),
    (2022, 11),
    (2022, 12),
    (2023, 1),
    (2023, 2),
    (2023, 3),
    (2023, 5),
    (2023, 6),
    (2023, 7),
    (2023, 8),
    (2023, 9),
    (2023, 10),
    (2023, 12),
}
_MISSING_RAB_XLS = {(2019, 12), (2023, 11)}
_CSV_SINCE = (2024, 9)

_rab_current_entries: list[DatasetEntry] = [
    _static(
        "rab",
        _SOURCE,
        "rab-atual-csv",
        "Registro Aeronáutico Brasileiro — snapshot atual (CSV)",
        f"{_ROOT}/dados_aeronaves.csv",
        "csv",
    ),
    _static(
        "rab",
        _SOURCE,
        "rab-atual-json",
        "Registro Aeronáutico Brasileiro — snapshot atual (JSON)",
        f"{_ROOT}/dados_aeronaves.json",
        "json",
    ),
    _static(
        "rab",
        _SOURCE,
        "rab-atual-xls",
        "Registro Aeronáutico Brasileiro — snapshot atual (XLS)",
        f"{_ROOT}/dados_aeronaves.xls",
        "xls",
    ),
]


def _rab_hist_entry(
    year: int, month: int, ext: str, *, pending: bool = False
) -> DatasetEntry:
    entry = DatasetEntry(
        id=f"rab-hist-{year}-{month:02d}-{ext}",
        base_id=f"rab-hist-{ext}",
        name=f"Registro Aeronáutico Brasileiro — {year}-{month:02d} ({ext.upper()})",
        url=f"{_HIST}/{year}-{month:02d}.{ext}",
        ext=ext,
        group="rab",
        source=_SOURCE,
        year=year,
        semester=None,
        month=month,
    )
    if pending:
        entry["pending_publication"] = True
    return entry


def _rab_hist_entries_list(today: dt.date | None = None) -> list[DatasetEntry]:
    """Meses de 2017-01 até o de ``today``; o mês de ``today`` é pendente."""
    today = today or dt.date.today()
    entries: list[DatasetEntry] = []
    for year in range(2017, today.year + 1):
        max_month = today.month if year == today.year else 12
        for month in range(1, max_month + 1):
            if (year, month) in _MISSING_MONTHS:
                continue
            pending = (year, month) == (today.year, today.month)
            for ext in ("json", "xls"):
                if ext == "json" and (year, month) in _MISSING_RAB_JSON:
                    continue
                if ext == "xls" and (year, month) in _MISSING_RAB_XLS:
                    continue
                entries.append(_rab_hist_entry(year, month, ext, pending=pending))
            if (year, month) >= _CSV_SINCE:
                entries.append(_rab_hist_entry(year, month, "csv", pending=pending))
    return entries


_rab_entries: list[DatasetEntry] = _rab_current_entries + _rab_hist_entries_list()

GROUPS_RAB: dict[str, GroupInfo] = {
    "rab": {"name": "Registro Aeronáutico Brasileiro (RAB)", "entries": _rab_entries},
}

GROUP_ALIASES_RAB: dict[str, str] = {
    "registro-aeronautico-brasileiro": "rab",
    "aeronaves": "rab",
}
