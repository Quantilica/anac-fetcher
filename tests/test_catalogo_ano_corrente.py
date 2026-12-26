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


# --- drones e RAB: o mês corrente é pendente (o arquivo sai dias depois da virada) ---


def _pendentes_de(entradas) -> list[tuple[int, int, str]]:
    return sorted(
        (e["year"], e["month"], e["ext"])
        for e in entradas
        if e.get("pending_publication")
    )


@pytest.mark.parametrize("hoje", VIRADAS, ids=str)
def test_drones_so_o_mes_corrente_e_pendente(hoje: dt.date) -> None:
    entradas = catalog_drones._drones_hist_entries_list(hoje)
    assert (entradas[-1]["year"], entradas[-1]["month"]) == (hoje.year, hoje.month)
    assert _sem_buracos(entradas)
    assert _pendentes_de(entradas) == [
        (hoje.year, hoje.month, "csv"),
        (hoje.year, hoje.month, "json"),
    ]


@pytest.mark.parametrize("hoje", VIRADAS, ids=str)
def test_rab_so_o_mes_corrente_e_pendente(hoje: dt.date) -> None:
    entradas = catalog_rab._rab_hist_entries_list(hoje)
    assert _pendentes_de(entradas) == [
        (hoje.year, hoje.month, "csv"),
        (hoje.year, hoje.month, "json"),
        (hoje.year, hoje.month, "xls"),
    ]


def test_janeiro_de_2027_gera_o_mes_novo_pendente_e_fecha_dezembro() -> None:
    drones = {
        e["id"]: e for e in catalog_drones._drones_hist_entries_list(D(2027, 1, 1))
    }
    assert drones["drones-hist-2027-01-csv"]["pending_publication"] is True
    assert drones["drones-hist-2027-01-csv"]["url"].endswith("/SISANT_012027.csv")
    assert "pending_publication" not in drones["drones-hist-2026-12-csv"]
    rab = {e["id"]: e for e in catalog_rab._rab_hist_entries_list(D(2027, 1, 1))}
    assert rab["rab-hist-2027-01-xls"]["pending_publication"] is True
    assert rab["rab-hist-2027-01-xls"]["url"].endswith("/Historico_RAB/2027-01.xls")
    assert "pending_publication" not in rab["rab-hist-2026-12-csv"]


def test_drones_e_rab_nao_mudam_nada_alem_da_marca_de_pendente() -> None:
    """Ids, URLs e extensões dos meses fechados são os de antes (só a marca é nova)."""
    drones = catalog_drones._drones_hist_entries_list(D(2026, 12, 25))
    assert len(drones) == 2 * (5 + 12 * 4)  # 2022-08..2026-12, csv e json
    assert drones[0]["id"] == "drones-hist-2022-08-csv"
    rab = catalog_rab._rab_hist_entries_list(D(2026, 12, 25))
    assert rab[0]["id"] == "rab-hist-2017-01-json"
    assert not [e for e in rab if (e["year"], e["month"]) == (2019, 5)]


# --- catálogo exportado e sync de ponta a ponta ----------------------------------


@pytest.fixture
def catalogo_em(monkeypatch: pytest.MonkeyPatch) -> Iterator[Callable[[dt.date], None]]:
    """Recarrega drones, RAB e o catálogo agregado com o relógio congelado."""
    from anac_fetcher import catalog as catalogo

    modulos = (catalog_drones, catalog_rab, catalogo)

    def _recarrega(hoje: dt.date) -> None:
        class _Hoje(dt.date):
            @classmethod
            def today(cls) -> _Hoje:
                return cls(hoje.year, hoje.month, hoje.day)

        monkeypatch.setattr(datetime, "date", _Hoje)
        try:
            for modulo in modulos:
                importlib.reload(modulo)
        finally:
            monkeypatch.undo()

    yield _recarrega
    monkeypatch.undo()
    for modulo in modulos:
        importlib.reload(modulo)


def test_catalogo_exportado_em_janeiro_de_2027_traz_o_mes_novo_pendente(
    catalogo_em,
) -> None:
    from anac_fetcher import catalog as catalogo

    catalogo_em(D(2027, 1, 1))
    drones = {e["id"]: e for e in catalogo.list_datasets("drones")}
    for ext in ("csv", "json"):
        assert drones[f"drones-hist-2027-01-{ext}"].get("pending_publication") is True
        assert "pending_publication" not in drones[f"drones-hist-2026-12-{ext}"]
    rab = {e["id"]: e for e in catalogo.list_datasets("rab")}
    for ext in ("csv", "json", "xls"):
        assert rab[f"rab-hist-2027-01-{ext}"].get("pending_publication") is True
        assert "pending_publication" not in rab[f"rab-hist-2026-12-{ext}"]


def test_sync_pula_o_mes_novo_pendente_e_falha_o_firme_com_codigo_3(
    tmp_path, monkeypatch: pytest.MonkeyPatch, catalogo_em
) -> None:
    """404 em 2027-01 (pendente) é pulado; 404 em 2026-12 (firme) é falha parcial."""
    import json

    import httpx2
    from quantilica.core.http import HttpClient
    from typer.testing import CliRunner

    from anac_fetcher import catalog as catalogo
    from anac_fetcher.plugin import app, fetcher

    catalogo_em(D(2027, 1, 1))
    entradas = {e["id"]: e for e in catalogo.list_datasets("drones")}
    ids = [
        "drones-hist-2027-01-csv",
        "drones-hist-2026-12-csv",
        "drones-hist-2026-11-csv",
    ]

    def resposta(request: httpx2.Request) -> httpx2.Response:
        if request.url.path.endswith(("SISANT_012027.csv", "SISANT_122026.csv")):
            return httpx2.Response(404)
        return httpx2.Response(200, content=b"a;b\n1;2\n")

    monkeypatch.setattr(
        fetcher,
        "client",
        HttpClient(
            transport=httpx2.MockTransport(resposta), attempts=1, retry_base_delay=0
        ),
    )
    plano = tmp_path / "plano.json"
    plano.write_text(
        json.dumps(
            {
                "fetcher": "anac-fetcher",
                "output_dir": str(tmp_path),
                "generated_at": "2027-01-01T00:00:00+00:00",
                "items": [
                    {
                        "dataset": "drones",
                        "id": i,
                        "url": entradas[i]["url"],
                        "action": "download",
                        "reason": "new",
                        "entry": dict(entradas[i]),
                    }
                    for i in ids
                ],
            }
        ),
        encoding="utf-8",
    )
    resumo = tmp_path / "resumo.json"
    r = CliRunner().invoke(
        app,
        [
            "sync",
            "--from-plan",
            str(plano),
            "-o",
            str(tmp_path / "bruto"),
            "--summary-json",
            str(resumo),
        ],
    )
    assert r.exit_code == 3, r.output
    dados = json.loads(resumo.read_text())
    assert dados["exit_code"] == 3
    assert dados["skipped_items"] == [
        {"id": "drones-hist-2027-01-csv", "reason": "pending-publication"}
    ]
    assert [e["id"] for e in dados["errors"]] == ["drones-hist-2026-12-csv"]
    assert (dados["downloaded"], dados["failed"], dados["skipped"]) == (1, 1, 1)
