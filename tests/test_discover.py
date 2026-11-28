"""Testes do catálogo de movimentação limitado ao publicado e do ``discover``."""

from __future__ import annotations

import datetime as dt
from pathlib import Path

from anac_fetcher import catalog_movimentacao as mov
from anac_fetcher._catalog_base import slugify_filename
from anac_fetcher.catalog_movimentacao import _BASE, LAST_PUBLISHED
from anac_fetcher.discover import (
    discover,
    parse_months,
    parse_unclassified,
    parse_years,
)
from anac_fetcher.storage import DataRepository

ROOT_HTML = '<a href="../">../</a><a href="2025/">2025/</a><a href="2026/">2026/</a>'


def _month_html(*yyyymm: str) -> str:
    return "".join(
        f'<a href="Movimentacoes_Aeroportuarias_{m}.csv">x</a>'
        f'<a href="Movimentacoes_Aeroportuarias_{m}.json">x</a>'
        for m in yyyymm
    )


HOJE = dt.date(2026, 11, 28)


def test_catalogo_confirma_ate_2026_05_e_o_resto_e_pendente() -> None:
    """Depois de ``LAST_PUBLISHED`` só entram meses pendentes (404 tolerado)."""
    entries = mov._movimentacao_entries_list(HOJE)  # data fixa: sem relógio real
    firmes = [e for e in entries if not e.get("pending_publication")]
    assert (
        firmes[-1]["id"]
        == f"movimentacao-{LAST_PUBLISHED[0]}-{LAST_PUBLISHED[1]:02d}-csv"
    )
    depois = [e for e in entries if (e["year"], e["month"]) > LAST_PUBLISHED]
    assert all(e["pending_publication"] for e in depois)
    assert LAST_PUBLISHED == (2026, 5)


EXTRA_201912 = "Movimentacoes_Aeroportuarias_201912.csv.csv"
STAMP = dt.date(2023, 1, 1)  # carimbo fixo do nome local


def _identidade(entry: dict, repo: DataRepository) -> tuple[str, str, str]:
    """``(id, url, caminho local)``: o que não pode mudar numa entrada existente."""
    return (
        entry["id"],
        entry["url"],
        repo.path_for_entry(entry, last_modified=STAMP).name,
    )


def test_catalogo_acrescenta_so_o_segundo_arquivo_de_2019_12(tmp_path: Path) -> None:
    """Antes: um CSV por mês de 2019-03 a 2026-11. Depois: os mesmos + o extra."""
    repo = DataRepository(tmp_path)
    antes = set()
    for ano, mes in [(2019, m) for m in range(3, 13)] + [
        (a, m) for a in range(2020, 2027) for m in range(1, 13) if (a, m) < (2026, 12)
    ]:
        nome = f"Movimentacoes_Aeroportuarias_{ano}{mes:02d}.csv"
        antes.add(
            (
                f"movimentacao-{ano}-{mes:02d}-csv",
                f"{_BASE}/{ano}/{nome}",
                f"movimentacao-aeroportuaria_{ano}-{mes:02d}@{STAMP:%Y%m%d}.csv",
            )
        )
    assert len(antes) == 93

    entradas = mov._movimentacao_entries_list(HOJE)
    depois = [_identidade(e, repo) for e in entradas]
    assert len(depois) == len(set(depois)) == 94
    # nenhuma id, URL nem caminho local repetido (nenhuma colisão com 2019-12)
    for posicao in range(3):
        assert len({t[posicao] for t in depois}) == 94
    assert antes <= set(depois)
    novo = set(depois) - antes
    assert novo == {
        (
            "movimentacao-2019-12-csv-csv",
            f"{_BASE}/2019/{EXTRA_201912}",
            "movimentacao-aeroportuaria_2019-12_"
            "movimentacoes-aeroportuarias-201912-csv@20230101.csv",
        )
    }


def test_arquivo_extra_e_firme_e_o_catalogo_publico_o_traz() -> None:
    """O 404 do extra é erro normal (sem ``pending_publication``), em qualquer data."""
    for hoje in (HOJE, dt.date(2020, 1, 15)):
        extras = [e for e in mov._movimentacao_entries_list(hoje) if e.get("slug")]
        assert [e["id"] for e in extras] == ["movimentacao-2019-12-csv-csv"]
        assert "pending_publication" not in extras[0]
        assert extras[0]["ext"] == "csv"
    from anac_fetcher.catalog import list_datasets

    assert any(
        e["url"].endswith(f"/2019/{EXTRA_201912}")
        for e in list_datasets("movimentacao-aeroportuaria")
    )


def test_todo_extra_gera_uma_entrada_e_decide_se_vai_para_o_lake() -> None:
    entradas = mov._movimentacao_entries_list(HOJE)
    assert mov.EXTRA_FILES  # o mecanismo não está vazio
    for extra in mov.EXTRA_FILES:
        casam = [
            e
            for e in entradas
            if e["url"] == f"{_BASE}/{extra.year}/{extra.name}"
            and (e["year"], e["month"]) == (extra.year, extra.month)
        ]
        assert len(casam) == 1, extra
        assert casam[0]["slug"] == slugify_filename(extra.name)
        assert isinstance(extra.lake, bool)  # decisão explícita, sem padrão
    assert len([e for e in entradas if e.get("slug")]) == len(mov.EXTRA_FILES)
    assert mov.archive_only_slugs() == {
        slugify_filename(e.name) for e in mov.EXTRA_FILES if not e.lake
    }


def test_parse_indices() -> None:
    assert parse_years(ROOT_HTML) == [2025, 2026]
    assert parse_months(_month_html("202511", "202512")) == [(2025, 11), (2025, 12)]


def test_discover_sem_novidades_quando_o_catalogo_cobre_o_que_a_fonte_tem() -> None:
    """A fonte de 2026-11-28: de 2026-01 a 2026-05, exatamente o catálogo."""
    pages = {
        f"{_BASE}/": ROOT_HTML,
        f"{_BASE}/2025/": _month_html("202511", "202512"),
        f"{_BASE}/2026/": _month_html(*(f"2026{m:02d}" for m in range(1, 6))),
    }
    report = discover(lambda url: pages.get(url), today=HOJE)
    assert not report.has_changes
    assert report.new_months == []
    assert report.ahead_of_confirmed == []


def test_discover_mes_novo_dentro_da_janela_ja_e_coletado_e_nao_e_achado() -> None:
    """2026-06 e 2026-07 são pendentes no catálogo: já entram na coleta."""
    pages = {
        f"{_BASE}/": ROOT_HTML,
        f"{_BASE}/2026/": _month_html("202605", "202606", "202607"),
    }
    report = discover(lambda url: pages.get(url), today=HOJE)
    assert not report.has_changes
    assert report.ahead_of_confirmed == ["2026-06", "2026-07"]


def test_discover_acha_o_que_o_catalogo_nao_gera() -> None:
    """Mês fora da janela (futuro, ou antes do início do catálogo) é achado."""
    pages = {
        f"{_BASE}/": ROOT_HTML + '<a href="2027/">2027/</a>',
        f"{_BASE}/2026/": _month_html("202605", "202612"),
        f"{_BASE}/2027/": _month_html("202701"),
    }
    report = discover(lambda url: pages.get(url), today=HOJE)
    assert report.new_months == ["2026-12", "2027-01"]
    assert report.has_changes


def _pages_reais_de_hoje() -> dict[str, str]:
    """Forma dos índices reais de 2026-11-28 (incl. ``../``, ordenação e extras)."""
    sort = '<a href="?C=N;O=D">Name</a><a href="?C=M;O=A">Last modified</a>'
    return {
        f"{_BASE}/": '<a href="../">../</a>'
        + sort
        + '<a href="2019/">2019/</a>'
        + ROOT_HTML.replace('<a href="../">../</a>', ""),
        f"{_BASE}/2019/": '<a href="../">../</a>'
        + _month_html("201903", "201912")
        + '<a href="Movimentacoes_Aeroportuarias_201912.csv.csv">x</a>',
        f"{_BASE}/2025/": '<a href="../">../</a>' + sort + _month_html("202512"),
        f"{_BASE}/2026/": '<a href="../">../</a>'
        + _month_html(*(f"2026{m:02d}" for m in range(1, 6))),
    }


def test_discover_ignora_pai_ordenacao_json_e_o_extra_que_o_catalogo_coleta() -> None:
    """O ``.csv.csv`` de 2019-12 casa com a entrada do catálogo: nem achado, nem mês."""
    pages = _pages_reais_de_hoje()
    assert EXTRA_201912 in pages[f"{_BASE}/2019/"]
    report = discover(lambda url: pages.get(url), today=HOJE)
    assert report.unclassified == []
    assert report.new_months == []
    assert not report.has_changes
    coletadas = {e["url"] for e in mov._movimentacao_entries_list(HOJE)}
    assert f"{_BASE}/2019/{EXTRA_201912}" in coletadas


def test_discover_segundo_csv_csv_de_outro_mes_continua_sendo_achado() -> None:
    pages = _pages_reais_de_hoje()
    for ano, mes in ((2019, 11), (2026, 1)):
        pages[f"{_BASE}/{ano}/"] += (
            f'<a href="Movimentacoes_Aeroportuarias_{ano}{mes:02d}.csv.csv">x</a>'
        )
    report = discover(lambda url: pages.get(url), today=HOJE)
    assert report.unclassified == [
        "2019/Movimentacoes_Aeroportuarias_201911.csv.csv",
        "2026/Movimentacoes_Aeroportuarias_202601.csv.csv",
    ]
    assert report.new_months == []
    assert report.has_changes


def test_discover_acha_arquivo_de_nome_estranho() -> None:
    pages = _pages_reais_de_hoje()
    pages[f"{_BASE}/2026/"] += (
        '<a href="Movimentacoes_Aeroportuarias_202606_v2.csv">x</a>'
        '<a href="Movimentacoes_Aeroportuarias_2026.zip">x</a>'
        '<a href="outros/">outros/</a>'
    )
    report = discover(lambda url: pages.get(url), today=HOJE)
    assert report.unclassified == [
        "2026/Movimentacoes_Aeroportuarias_2026.zip",
        "2026/Movimentacoes_Aeroportuarias_202606_v2.csv",
        "2026/outros/",
    ]
    assert report.new_months == []
    assert report.has_changes
    assert report.to_dict()["has_changes"] is True


def test_discover_acha_diretorio_estranho_na_raiz_e_arquivo_em_ano_antigo() -> None:
    pages = _pages_reais_de_hoje()
    pages[f"{_BASE}/"] += '<a href="anual/">anual/</a>'
    pages[f"{_BASE}/2019/"] += '<a href="Movimentacoes_Aeroportuarias_2019.csv">x</a>'
    report = discover(lambda url: pages.get(url), today=HOJE)
    assert report.unclassified == [
        "2019/Movimentacoes_Aeroportuarias_2019.csv",
        "anual/",
    ]
    assert report.has_changes


def test_parse_unclassified_so_o_padrao_conhecido_fica_de_fora() -> None:
    html = (
        '<a href="../">../</a><a href="?C=S;O=A">Size</a>'
        + _month_html("202601")
        + '<a href="Movimentacoes_Aeroportuarias_202601.CSV">x</a>'
    )
    assert parse_unclassified(html, 2026) == [
        "2026/Movimentacoes_Aeroportuarias_202601.CSV"
    ]
    assert parse_unclassified('<a href="2026/">2026/</a><a href="../">../</a>') == []


def test_discover_na_virada_do_ano_o_mes_publicado_entra_na_janela() -> None:
    pages = {
        f"{_BASE}/": ROOT_HTML + '<a href="2027/">2027/</a>',
        f"{_BASE}/2026/": _month_html("202605", "202612"),
        f"{_BASE}/2027/": _month_html("202701"),
    }
    report = discover(lambda url: pages.get(url), today=dt.date(2027, 1, 20))
    assert report.new_months == []
    assert report.ahead_of_confirmed == ["2026-12", "2027-01"]


def _run_discover(monkeypatch, capsys, args: list[str]):
    """Executa o comando ``discover`` com a rede substituída por um relatório fixo."""
    from typer.testing import CliRunner

    from anac_fetcher import discover as discover_module
    from anac_fetcher.plugin import app

    report = discover_module.DiscoverReport(
        last_published_catalog="2026-05",
        new_months=["2026-01"],
        ahead_of_confirmed=["2026-06"],
    )
    monkeypatch.setattr(discover_module, "discover", lambda *a, **k: report)
    return CliRunner().invoke(app, ["discover", *args])


def test_comando_discover_json_e_json_puro(monkeypatch, capsys) -> None:
    import json

    result = _run_discover(monkeypatch, capsys, ["--json"])
    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert data["new_months"] == ["2026-01"]


def test_comando_discover_texto_preserva_mensagens(monkeypatch, capsys) -> None:
    result = _run_discover(monkeypatch, capsys, [])
    assert "Catálogo vai até 2026-05." in result.stdout
    assert "Já coletados como pendentes (suba LAST_PUBLISHED): 2026-06" in result.stdout
    assert "NOVO     movimentacao-2026-01" in result.stdout


def test_comando_discover_fail_on_change(monkeypatch, capsys) -> None:
    result = _run_discover(monkeypatch, capsys, ["--fail-on-change"])
    assert result.exit_code == 1
