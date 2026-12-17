"""Linhas com campos a mais: o conversor alarga o cabeçalho, sem cortar nada."""

from __future__ import annotations

from pathlib import Path

import pytest

pytest.importorskip("quantilica.analytics.lake")
pytest.importorskip("duckdb")
import polars as pl  # noqa: E402

from anac_fetcher.lake import converter  # noqa: E402
from anac_fetcher.reader import MAX_WIDENED_COLUMNS  # noqa: E402
from anac_fetcher.storage import _GROUP_DIRS  # noqa: E402


def _bruto(tmp_path: Path, nome: str, texto: str) -> Path:
    raw = tmp_path / "raw"
    pasta = raw / _GROUP_DIRS["vra"]
    pasta.mkdir(parents=True)
    (pasta / nome).write_text(texto, encoding="utf-8")
    return raw


@pytest.mark.usefixtures("sem_contratos")
def test_linhas_largas_convertem_com_colunas_a_mais_e_aviso(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    raw = _bruto(tmp_path, "vra_2024-05@20240601.csv", "a;b\n1;2;3\n" + "7;8\n" * 299)
    lake = tmp_path / "lake"
    with caplog.at_level("WARNING", logger="anac_fetcher.reader"):
        result = converter.convert(raw, lake, datasets=["vra"])
    assert (result.converted, result.errors) == (1, [])
    assert any("1 de 300 linhas" in r.getMessage() for r in caplog.records)
    df = pl.read_parquet(next(lake.rglob("*.parquet")))
    assert [c for c in df.columns if c != "coluna_de_teste"][:3] == [
        "a",
        "b",
        "coluna_3",
    ]
    assert df.height == 300
    assert df["coluna_3"].drop_nulls().to_list() == ["3"]


@pytest.mark.usefixtures("sem_contratos")
def test_muitas_linhas_largas_tambem_convertem(tmp_path: Path) -> None:
    raw = _bruto(
        tmp_path, "vra_2024-05@20240601.csv", "a;b\n" + "1;2;3\n" * 5 + "7;8\n" * 95
    )
    result = converter.convert(raw, tmp_path / "lake", datasets=["vra"])
    assert (result.converted, result.errors) == (1, [])


def test_largura_absurda_vira_erro_do_arquivo(tmp_path: Path) -> None:
    larga = ";".join(["x"] * (MAX_WIDENED_COLUMNS + 1))
    raw = _bruto(tmp_path, "vra_2024-05@20240601.csv", f"a;b\n1;2;3\n{larga}\n")
    result = converter.convert(raw, tmp_path / "lake", datasets=["vra"])
    assert result.converted == 0
    assert len(result.errors) == 1
    assert "acima do teto" in result.errors[0]
    assert "vra_2024-05@20240601.csv" in result.errors[0]
