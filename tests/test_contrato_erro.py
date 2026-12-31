"""Contrato de colunas que falha é erro do arquivo no ``ConvertResult`` do lake."""

from __future__ import annotations

from pathlib import Path

import pytest

pytest.importorskip("quantilica.analytics.lake")
pytest.importorskip("duckdb")
from anac_fetcher.lake import converter  # noqa: E402
from anac_fetcher.storage import _GROUP_DIRS  # noqa: E402

COLUNAS_VRA = [
    "ICAO Empresa Aérea",
    "Número Voo",
    "Código Autorização (DI)",
    "Código Tipo Linha",
    "ICAO Aeródromo Origem",
    "ICAO Aeródromo Destino",
    "Partida Prevista",
    "Partida Real",
    "Chegada Prevista",
    "Chegada Real",
    "Situação Voo",
    "Código Justificativa",
]
# Um mês válido pelo contrato tipado do lake (datas em UTC-3, voo realizado).
BOM_TIPADO = (
    ";".join(COLUNAS_VRA)
    + "\nTAM;1234;0;N;SBGR;SBSP;2024-06-05 10:00:00;2024-06-05 10:05:00;"
    "2024-06-05 11:00:00;2024-06-05 11:02:00;REALIZADO;N/A\n"
)
RUIM = "Empresa;Numero do Voo\nLATAM;1234\n"


def _bruto(tmp_path: Path, conteudos: dict[str, str]) -> Path:
    raw = tmp_path / "raw"
    pasta = raw / _GROUP_DIRS["vra"]
    pasta.mkdir(parents=True)
    for nome, texto in conteudos.items():
        (pasta / nome).write_text(texto, encoding="utf-8")
    return raw


def test_lake_contrato_que_falha_e_erro_no_convert_result(tmp_path: Path) -> None:
    raw = _bruto(
        tmp_path,
        {"vra_2024-05@20240601.csv": RUIM, "vra_2024-06@20240701.csv": BOM_TIPADO},
    )
    lake = tmp_path / "lake"
    result = converter.convert(raw, lake, datasets=["vra"])
    assert result.converted == 1
    assert len(result.errors) == 1
    erro = result.errors[0]
    assert "vra_2024-05@20240601.csv" in erro
    assert "colunas da fonte que o contrato 'vra' não declara" in erro
    assert "Numero do Voo" in erro
