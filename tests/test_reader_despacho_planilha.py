"""Despacho de ``.xls``/``.xlsx`` pela assinatura do conteúdo.

A ANAC publica alguns ``.xls`` que são CSV-texto; esses seguem para o leitor de
CSV. Um arquivo com assinatura binária (OLE2 ou ZIP) é planilha: se não abre, o
erro sobe, em vez de virar um CSV de lixo.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

pytest.importorskip("fastexcel")
openpyxl = pytest.importorskip("openpyxl")

from anac_fetcher.reader import read_file  # noqa: E402

OLE2 = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"


def _xlsx(path: Path) -> Path:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["marca", "uf"])
    ws.append(["PPAAN", "PR"])
    wb.save(path)
    return path


def test_xlsx_valido_le_como_planilha(tmp_path):
    df = read_file(_xlsx(tmp_path / "rab.xlsx"), {})
    assert df.columns == ["marca", "uf"]
    assert df.rows() == [("PPAAN", "PR")]


@pytest.mark.parametrize("corte", [200, None])
def test_xlsx_truncado_levanta_erro(tmp_path, corte):
    cheio = _xlsx(tmp_path / "inteiro.xlsx").read_bytes()
    truncado = tmp_path / "rab.xlsx"
    truncado.write_bytes(cheio[: corte or len(cheio) // 2])
    resultado = None
    # Nunca um DataFrame de lixo vindo do leitor de CSV.
    with pytest.raises(Exception):  # noqa: B017 - qualquer erro de planilha
        resultado = read_file(truncado, {})
    assert resultado is None


def test_ole2_com_lixo_levanta_erro(tmp_path):
    path = tmp_path / "lista.xls"
    path.write_bytes(OLE2 + b"lixo;lixo;lixo\n1;2;3\n" * 50)
    with pytest.raises(Exception):  # noqa: B017 - qualquer erro de planilha
        read_file(path, {})


def test_xls_em_texto_le_como_csv(tmp_path):
    path = tmp_path / "aero-lista.xls"
    path.write_bytes(
        "Atualizado em: 2026-08-29\r\nCODIGO,NOME\r\nSBGR,Guarulhos\r\n".encode(
            "latin-1"
        )
    )
    df = read_file(path, {})
    assert df.columns == ["CODIGO", "NOME"]
    assert df.rows() == [("SBGR", "Guarulhos")]


def test_xlsx_em_texto_le_como_csv(tmp_path):
    path = tmp_path / "lista.xlsx"
    path.write_text("a;b\n1;2\n", encoding="utf-8")
    assert read_file(path, {}).rows() == [("1", "2")]


def test_sem_fastexcel_o_erro_e_claro(tmp_path, monkeypatch):
    path = _xlsx(tmp_path / "rab.xlsx")
    monkeypatch.setitem(sys.modules, "fastexcel", None)
    # Não cai em CSV: o erro de importação sobe, nomeando o pacote que falta.
    with pytest.raises(ImportError, match="fastexcel"):
        read_file(path, {})
