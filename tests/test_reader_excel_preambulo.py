"""Preâmbulo de data ("Atualizado em:" / "Criado em:") nas planilhas Excel.

No RAB de 2022-07 e 2022-08 a primeira linha da aba é "Atualizado em: ..." e o
cabeçalho real vem na segunda; sem pular a primeira, o cabeçalho virava
``Atualizado em: ...`` mais colunas ``__UNNAMED__N``.
"""

from __future__ import annotations

from pathlib import Path

import pytest

pytest.importorskip("fastexcel")
openpyxl = pytest.importorskip("openpyxl")
import polars as pl  # noqa: E402

from anac_fetcher.reader import read_excel, read_file  # noqa: E402

CABECALHO = ["MARCA", "PROPRIETARIO", "SG_UF"]
DADOS = [["PPAAN", "JOSE", "PR"], ["PTABC", "MARIA", "SP"]]


def _planilha(path: Path, preambulo: list[str], abas: dict[str, list] | None = None):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "2022-07"
    for texto in preambulo:
        ws.append([texto])
    ws.append(CABECALHO)
    for linha in DADOS:
        ws.append(linha)
    for nome, extra in (abas or {}).items():
        outra = wb.create_sheet(nome)
        for linha in extra:
            outra.append(linha)
    wb.save(path)
    return path


@pytest.mark.parametrize(
    "preambulo",
    [
        ["Atualizado em: 2022-07-01"],
        ["Criado em: 2026-11-20"],
        ["﻿Atualizado em: 2022-07-01"],
        ["Atualizado em: 2022-07-01", "Criado em: 2022-07-02"],
    ],
)
def test_preambulo_vira_cabecalho_da_linha_seguinte(tmp_path, preambulo):
    path = _planilha(tmp_path / "rab.xlsx", preambulo)
    df = read_excel(path, {})
    assert isinstance(df, pl.DataFrame)
    assert df.columns == CABECALHO
    assert df.rows() == [tuple(r) for r in DADOS]
    assert read_file(path, {}).columns == CABECALHO


def test_sem_preambulo_nada_muda(tmp_path):
    path = _planilha(tmp_path / "rab.xlsx", [])
    df = read_excel(path, {})
    assert df.columns == CABECALHO
    assert df.rows() == [tuple(r) for r in DADOS]


def test_cabecalho_comum_com_data_no_nome_nao_e_preambulo(tmp_path):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["Data atualizada", "valor"])
    ws.append(["2022-07-01", 1])
    path = tmp_path / "a.xlsx"
    wb.save(path)
    assert read_excel(path, {}).columns == ["Data atualizada", "valor"]


def test_todas_as_abas_pulam_o_preambulo_so_onde_ha(tmp_path):
    path = _planilha(
        tmp_path / "multi.xlsx",
        ["Atualizado em: 2022-07-01"],
        abas={"limpa": [["a", "b"], [1, 2]]},
    )
    frames = read_excel(path, {"sheet": "all"})
    assert isinstance(frames, dict)
    assert frames["2022-07"].columns == CABECALHO
    assert frames["limpa"].columns == ["a", "b"]
    assert frames["limpa"].rows() == [(1, 2)]


@pytest.mark.parametrize("spec", [{}, {"sheet": 1}, {"sheet": "all"}])
def test_nomes_de_coluna_saneados_em_todas_as_leituras(tmp_path, spec):
    wb = openpyxl.Workbook()
    wb.active.title = "dados"
    wb.active.append(["a\nb", None, "c"])
    wb.active.append([1, None, 2])
    path = tmp_path / "planilha.xlsx"
    wb.save(path)

    lido = read_excel(path, spec)

    frame = lido["dados"] if isinstance(lido, dict) else lido
    assert frame.columns == ["a b", "c"]
