"""Catálogo das tarifas de passagem (DataSAS): grupos, ids, endereços e pendências."""

from __future__ import annotations

import datetime as dt
import re
from pathlib import Path

import pytest

from anac_fetcher import catalog
from anac_fetcher import catalog_tarifas as ct
from anac_fetcher.datasas import ler_endereco
from anac_fetcher.plugin import path_builder
from anac_fetcher.storage import _GROUP_DIRS

IDENT = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def test_grupos_e_aliases_no_catalogo_unificado() -> None:
    for grupo in (ct.GRUPO_DOMESTICAS, ct.GRUPO_INTERNACIONAIS):
        assert grupo in catalog.GROUPS
        assert IDENT.match(grupo) and len(grupo) <= 40
        assert _GROUP_DIRS[grupo] == grupo  # pasta no bruto == grupo == dataset
    assert catalog.resolve_group("tarifas-domesticas") == ct.GRUPO_DOMESTICAS
    assert catalog.expand_group("tarifas") == [
        ct.GRUPO_DOMESTICAS,
        ct.GRUPO_INTERNACIONAIS,
    ]
    assert len(catalog.list_datasets(ct.GRUPO_INTERNACIONAIS)) == 117


def test_domesticas_de_2002_01_ao_mes_corrente_com_a_borda_pendente() -> None:
    entradas = ct.tarifas_domesticas(dt.date(2026, 12, 16))
    assert (entradas[0]["year"], entradas[0]["month"]) == (2002, 1)
    assert (entradas[-1]["year"], entradas[-1]["month"]) == (2026, 12)
    assert len(entradas) == 24 * 12 + 12 + 0  # 2002-01..2026-12
    ids = [e["id"] for e in entradas]
    assert len(set(ids)) == len(ids)
    pendentes = [e["id"] for e in entradas if e.get("pending_publication")]
    assert pendentes == [f"{ct.GRUPO_DOMESTICAS}_2026-{m:02d}" for m in (9, 10, 11, 12)]


def test_domesticas_na_virada_do_ano() -> None:
    entradas = ct.tarifas_domesticas(dt.date(2027, 1, 5))
    pendentes = [
        (e["year"], e["month"]) for e in entradas if e.get("pending_publication")
    ]
    assert pendentes == [(2026, 10), (2026, 11), (2026, 12), (2027, 1)]


def test_internacionais_so_com_arquivo() -> None:
    entradas = ct.tarifas_internacionais()
    meses = {(e["year"], e["month"]) for e in entradas}
    assert (2011, 1) not in meses  # ZIP sem membros na fonte
    assert (2015, 6) in meses and (2016, 1) in meses and (2025, 12) in meses
    assert (2016, 8) not in meses and (2016, 9) in meses
    assert (2026, 1) not in meses  # o historico e fechado
    assert len(entradas) == 180 - len(ct.INTERNACIONAIS_SEM_ARQUIVO) == 117
    assert not any(e.get("pending_publication") for e in entradas)


def test_endereco_sintetico_estavel_e_sem_nome_de_arquivo() -> None:
    entrada = ct.tarifas_domesticas(dt.date(2026, 12, 16))[-3]
    assert entrada["url"] == (
        "https://sas.anac.gov.br/sas/downloads/view/frmDownload?tema=14&ano=2026&mes=10"
    )
    e = ler_endereco(entrada["url"])
    assert e is not None and (e.tema, e.ano, e.mes, e.arquivo) == (14, 2026, 10, None)
    intl = ct.tarifas_internacionais()[-1]
    assert "tema=17" in intl["url"] and "mes=12" in intl["url"]


def test_ids_e_nomes_de_arquivo_no_padrao_dos_identificadores(tmp_path: Path) -> None:
    entrada = dict(ct.tarifas_internacionais()[-1])
    assert entrada["id"] == "tarifas-aereas-internacionais_2025-12"
    destino = path_builder(tmp_path, entrada, dt.date(2026, 3, 10))
    assert destino == (
        tmp_path
        / "tarifas-aereas-internacionais"
        / "tarifas-aereas-internacionais_2025-12@20260310.csv"
    )
    # O id da entrada e o nome do arquivo sem o carimbo e sem a extensao.
    assert destino.stem.split("@")[0] == entrada["id"]


def test_o_ultimo_mes_internacional_e_o_ultimo_mes_do_catalogo_fechado() -> None:
    assert ct._ULTIMO_MES_INTERNACIONAIS == (2025, 12)
    ids = {e["id"] for e in ct.tarifas_internacionais()}
    assert f"{ct.GRUPO_INTERNACIONAIS}_2025-12" in ids


@pytest.mark.parametrize(
    ("grupo", "colunas", "esperado"),
    [
        (ct.GRUPO_DOMESTICAS, list(ct.CABECALHOS_DOMESTICAS[0]), True),
        (ct.GRUPO_DOMESTICAS, list(ct.CABECALHOS_DOMESTICAS[1]), True),
        (ct.GRUPO_DOMESTICAS, list(ct.CABECALHOS_INTERNACIONAIS[1]), False),
        (ct.GRUPO_INTERNACIONAIS, list(ct.CABECALHOS_INTERNACIONAIS[0]), True),
        (ct.GRUPO_INTERNACIONAIS, ["A", "B"], False),
    ],
)
def test_cabecalhos_conhecidos(grupo: str, colunas: list[str], esperado: bool) -> None:
    assert ct.cabecalho_conhecido(grupo, colunas) is esperado


def test_o_plugin_aceita_os_grupos_e_o_apelido_de_tema() -> None:
    pytest.importorskip("quantilica.cli.sdk")
    from anac_fetcher.plugin import resolve_groups

    assert resolve_groups(["tarifas-aereas-internacionais"]) == [
        ct.GRUPO_INTERNACIONAIS
    ]
    assert resolve_groups(["tarifas-domesticas"]) == [ct.GRUPO_DOMESTICAS]
    assert resolve_groups(["tarifas"]) == [
        ct.GRUPO_DOMESTICAS,
        ct.GRUPO_INTERNACIONAIS,
    ]
