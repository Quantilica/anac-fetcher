"""Catálogos mensais e diários sem ano final fixo: a virada para 2027 (e 2028).

Cobre os catálogos que não tinham teste de virada: microdados (``today=``), voos em
frequências (``today=``) e drones e RAB, que fixam o mês corrente na importação do
módulo (por isso o teste recarrega o módulo com ``datetime.date`` congelado). Sem rede.
"""

from __future__ import annotations

import datetime
import datetime as dt
import importlib
from collections.abc import Callable, Iterator
from types import ModuleType

import pytest

from anac_fetcher import catalog_drones, catalog_microdados, catalog_rab
from anac_fetcher import catalog_voos_frequencias as voos

D = dt.date

VIRADAS = [D(2026, 12, 31), D(2027, 1, 1), D(2027, 1, 15), D(2028, 2, 1)]


def _indices(entradas) -> list[int]:
    return sorted({e["year"] * 12 + e["month"] - 1 for e in entradas})


def _sem_buracos(entradas) -> bool:
    indices = _indices(entradas)
    return indices == list(range(indices[0], indices[-1] + 1))


# --- microdados (DataSAS): um ZIP por mês, de 2000-01 ao mês corrente -------------


@pytest.mark.parametrize("grupo", catalog_microdados.PREFIXO_NO_PORTAL)
@pytest.mark.parametrize("hoje", VIRADAS, ids=str)
def test_microdados_vai_ate_o_mes_corrente(grupo: str, hoje: dt.date) -> None:
    entradas = catalog_microdados.microdados(grupo, hoje)
    assert (entradas[0]["year"], entradas[0]["month"]) == (2000, 1)
    assert (entradas[-1]["year"], entradas[-1]["month"]) == (hoje.year, hoje.month)
    assert _sem_buracos(entradas)
    assert len({e["id"] for e in entradas}) == len(entradas)


@pytest.mark.parametrize("grupo", catalog_microdados.PREFIXO_NO_PORTAL)
def test_microdados_pendentes_atravessam_o_ano(grupo: str) -> None:
    entradas = catalog_microdados.microdados(grupo, D(2027, 1, 15))
    pendentes = [
        (e["year"], e["month"]) for e in entradas if e.get("pending_publication")
    ]
    assert pendentes == [(2026, 10), (2026, 11), (2026, 12), (2027, 1)]
    nova = entradas[-1]
    assert nova["id"] == f"{grupo}_2027-01"
    assert nova["url"].endswith(
        f"{catalog_microdados.PREFIXO_NO_PORTAL[grupo]}2027-01.ZIP"
    )


# --- voos em frequências: um CSV por dia, de 2024-01-01 a ontem -------------------


def test_voos_frequencias_cruza_a_virada_dia_a_dia() -> None:
    def dias(hoje: dt.date) -> list[dt.date]:
        return [D(e["year"], e["month"], e["day"]) for e in voos.voos_frequencias(hoje)]

    assert dias(D(2026, 12, 31))[-1] == D(2026, 12, 30)
    assert dias(D(2027, 1, 1))[-1] == D(2026, 12, 31)
    assert dias(D(2027, 1, 2))[-1] == D(2027, 1, 1)
    assert dias(D(2027, 1, 15))[-1] == D(2027, 1, 14)
    assert dias(D(2028, 2, 1))[-1] == D(2028, 1, 31)
    todos = dias(D(2028, 2, 1))
    assert todos[0] == voos.PRIMEIRO_DIA_COM_ARQUIVO
    assert todos == [
        voos.PRIMEIRO_DIA_COM_ARQUIVO + dt.timedelta(days=i) for i in range(len(todos))
    ]


def test_voos_frequencias_dia_novo_e_pendente_e_segue_o_padrao() -> None:
    entradas = voos.voos_frequencias(D(2027, 1, 2))
    primeiro_de_2027 = entradas[-1]
    assert primeiro_de_2027["id"] == f"{voos.GRUPO_VOOS_FREQUENCIAS}_2027-01-01"
    assert primeiro_de_2027["pending_publication"] is True
    assert primeiro_de_2027["url"].endswith("REGISTROS_2027-01-01.CSV")
    pendentes = [e for e in entradas if e.get("pending_publication")]
    assert len(pendentes) == voos.DIAS_PENDENTES
    assert pendentes[-1] is primeiro_de_2027


# --- drones e RAB: o mês corrente é fixado na importação do módulo ----------------


@pytest.fixture
def recarrega_em(
    monkeypatch: pytest.MonkeyPatch,
) -> Iterator[Callable[..., ModuleType]]:
    """Recarrega um módulo com ``datetime.date.today()`` congelado e restaura depois."""
    recarregados: list[ModuleType] = []

    def _recarrega(modulo: ModuleType, hoje: dt.date) -> ModuleType:
        class _Hoje(dt.date):
            @classmethod
            def today(cls) -> _Hoje:
                return cls(hoje.year, hoje.month, hoje.day)

        monkeypatch.setattr(datetime, "date", _Hoje)
        recarregados.append(modulo)
        try:
            return importlib.reload(modulo)
        finally:
            monkeypatch.undo()

    yield _recarrega
    monkeypatch.undo()
    for modulo in recarregados:
        importlib.reload(modulo)


@pytest.mark.parametrize("hoje", VIRADAS, ids=str)
def test_drones_historico_vai_ate_o_mes_corrente(recarrega_em, hoje: dt.date) -> None:
    modulo = recarrega_em(catalog_drones, hoje)
    historico = [e for e in modulo.GROUPS_DRONES["drones"]["entries"] if e["year"]]
    assert (historico[0]["year"], historico[0]["month"]) == (2022, 8)
    assert (historico[-1]["year"], historico[-1]["month"]) == (hoje.year, hoje.month)
    assert _sem_buracos(historico)
    # csv e json de cada mês
    assert len(historico) == 2 * len(_indices(historico))


@pytest.mark.parametrize("hoje", VIRADAS, ids=str)
def test_rab_historico_vai_ate_o_mes_corrente(recarrega_em, hoje: dt.date) -> None:
    modulo = recarrega_em(catalog_rab, hoje)
    historico = [e for e in modulo.GROUPS_RAB["rab"]["entries"] if e["year"]]
    meses = _indices(historico)
    assert (meses[-1] // 12, meses[-1] % 12 + 1) == (hoje.year, hoje.month)
    # os únicos meses ausentes são os antigos e conhecidos (2019-05 e 2019-12)
    ausentes = set(range(meses[0], meses[-1] + 1)) - set(meses)
    assert ausentes == {2019 * 12 + 4, 2019 * 12 + 11}
    do_mes_novo = {
        e["ext"]
        for e in historico
        if e["year"] == hoje.year and e["month"] == hoje.month
    }
    assert do_mes_novo == {"json", "xls", "csv"}


def test_recarregar_restaura_o_catalogo_do_dia_real() -> None:
    """A fixture devolve o módulo ao relógio real: nada de 2027 vaza adiante."""
    hoje = dt.date.today()
    historico = [
        e for e in catalog_drones.GROUPS_DRONES["drones"]["entries"] if e["year"]
    ]
    assert (historico[-1]["year"], historico[-1]["month"]) == (hoje.year, hoje.month)
