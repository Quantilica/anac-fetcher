"""Movimentação aeroportuária: CSV com e sem a linha "Atualizado em" no topo.

Os arquivos antigos da ANAC trazem o preâmbulo (com BOM) e o cabeçalho na segunda
linha, entre aspas; os novos começam direto pelo cabeçalho (também com BOM), sem
aspas e com outra ordem de colunas. As fixtures são recortes de 10 linhas dos dois.
"""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

pytest.importorskip("quantilica.analytics.lake")
pytest.importorskip("duckdb")

import duckdb  # noqa: E402
import polars as pl  # noqa: E402
from quantilica.analytics.lake import check_dataset  # noqa: E402

from anac_fetcher.lake import contrato, converter, route_group  # noqa: E402
from anac_fetcher.reader import _preamble_rows, read_csv  # noqa: E402
from anac_fetcher.storage import _GROUP_DIRS  # noqa: E402

FIXTURES = Path(__file__).parent / "fixtures"
COM = FIXTURES / "movimentacao_2022-06_com_preambulo.csv"
SEM = FIXTURES / "movimentacao_2022-07_sem_preambulo.csv"
GROUP = "movimentacao-aeroportuaria"

COLUMNS = {
    "ANO",
    "MES",
    "NR_AEROPORTO_REFERENCIA",
    "NR_MOVIMENTO_TIPO",
    "NR_AERONAVE_MARCAS",
    "NR_AERONAVE_TIPO",
    "NR_AERONAVE_OPERADOR",
    "NR_VOO_OUTRO_AEROPORTO",
    "NR_VOO_NUMERO",
    "NR_SERVICE_TYPE",
    "NR_NATUREZA",
    "DT_PREVISTO",
    "HH_PREVISTO",
    "DT_CALCO",
    "HH_CALCO",
    "DT_TOQUE",
    "HH_TOQUE",
    "NR_CABECEIRA",
    "NR_BOX",
    "NR_PONTE_CONECTOR_REMOTO",
    "NR_TERMINAL",
    "QT_PAX_LOCAL",
    "QT_PAX_CONEXAO_DOMESTICO",
    "QT_PAX_CONEXAO_INTERNACIONAL",
    "QT_CORREIO",
    "QT_CARGA",
}


def test_preamble_rows_counts_only_atualizado_em() -> None:
    assert _preamble_rows(COM) == 1
    # O BOM sozinho, no cabeçalho, não é preâmbulo.
    assert _preamble_rows(SEM) == 0


@pytest.mark.parametrize("path", [COM, SEM], ids=["com_preambulo", "sem_preambulo"])
def test_read_csv_header_is_the_real_header(path: Path) -> None:
    df = read_csv(path, {})
    assert set(df.columns) == COLUMNS
    assert df.height == 10


def test_both_formats_same_schema_and_values_by_column() -> None:
    com = read_csv(COM, {})
    sem = read_csv(SEM, {})
    assert set(com.columns) == set(sem.columns)
    assert com.schema == {c: sem.schema[c] for c in com.columns}

    first_com = com.row(0, named=True)
    assert first_com["ANO"] == "2022"
    assert first_com["MES"] == "6"
    assert first_com["NR_AEROPORTO_REFERENCIA"] == "SBAR"
    assert first_com["NR_MOVIMENTO_TIPO"] == "D"
    assert first_com["NR_AERONAVE_MARCAS"] == "PRLCV"
    assert first_com["DT_TOQUE"] == "2022-06-02"
    assert first_com["QT_PAX_LOCAL"] == "0"

    first_sem = sem.row(0, named=True)
    assert first_sem["ANO"] == "2022"
    assert first_sem["MES"] == "7"
    assert first_sem["NR_AEROPORTO_REFERENCIA"] == "SBRD"
    assert first_sem["NR_MOVIMENTO_TIPO"] == "P"
    assert first_sem["NR_AERONAVE_MARCAS"] == "PRAUE"
    assert first_sem["NR_VOO_NUMERO"] == "4388"
    assert first_sem["QT_PAX_LOCAL"] == "81"
    assert first_sem["QT_CARGA"] == "227"
    # Colunas que mudam de posição entre os formatos seguem o nome, não a posição.
    assert first_sem["NR_BOX"] == "B1"
    assert first_sem["NR_PONTE_CONECTOR_REMOTO"] == "3"
    assert first_sem["QT_PAX_CONEXAO_INTERNACIONAL"] == "0"
    assert first_sem["NR_CABECEIRA"] == "02"
    last_com = com.row(9, named=True)
    assert last_com["NR_BOX"] == "T2"
    assert last_com["NR_TERMINAL"] == "1"
    assert last_com["QT_PAX_LOCAL"] == "149"
    assert last_com["QT_PAX_CONEXAO_DOMESTICO"] == "4"
    assert last_com["QT_CARGA"] == "345"


def test_convert_lake_is_readable_with_hive_partitions(tmp_path: Path) -> None:
    raw = tmp_path / "raw" / _GROUP_DIRS[GROUP]
    raw.mkdir(parents=True)
    shutil.copy(COM, raw / "movimentacao-aeroportuaria_2022-06@20240116.csv")
    shutil.copy(SEM, raw / "movimentacao-aeroportuaria_2022-07@20230404.csv")
    lake = tmp_path / "lake"

    res = converter.convert(tmp_path / "raw", lake, datasets=[GROUP])
    assert not res.errors, res.errors
    assert res.converted == 2

    dataset_dir = lake / "anac" / GROUP
    # ANO/MES vivem na partição; repeti-los no Parquet sombreia a partição no DuckDB.
    for parquet in dataset_dir.rglob("*.parquet"):
        columns = pl.read_parquet_schema(parquet).keys()
        assert not {"ANO", "MES", "ano", "mes"} & set(columns)
        # as 24 colunas de dados do contrato (o ANO e o MES são a partição)
        assert {f.name for f in contrato(GROUP).fields} == set(columns)
    assert check_dataset(dataset_dir) == []

    rows = duckdb.sql(
        f"SELECT ano, mes, codigo_icao_aeroporto, count(*) "
        f"FROM read_parquet('{dataset_dir}/**/*.parquet', hive_partitioning=true, "
        f"union_by_name=true, hive_types={{'ano': 'VARCHAR', 'mes': 'VARCHAR'}}) "
        f"GROUP BY ALL ORDER BY mes"
    ).fetchall()
    assert rows == [("2022", "06", "SBAR", 10), ("2022", "07", "SBRD", 10)]


def _montar_2019_12_com_o_extra_so_acervo(tmp_path: Path) -> Path:
    """Acervo com o CSV de 2019-12 e o ``.csv.csv`` só-acervo que a fonte publica."""
    raw = tmp_path / "raw"
    pasta = raw / _GROUP_DIRS[GROUP]
    pasta.mkdir(parents=True)
    shutil.copy(COM, pasta / "movimentacao-aeroportuaria_2019-12@20220301.csv")
    shutil.copy(
        SEM,
        pasta / "movimentacao-aeroportuaria_2019-12_"
        "movimentacoes-aeroportuarias-201912-csv@20230401.csv",
    )
    # o manifesto lateral nunca é dado bruto
    sidecar = pasta / "movimentacao-aeroportuaria_2019-12@20220301.csv.manifest.json"
    sidecar.write_text("{}", encoding="utf-8")
    return raw


def test_arquivo_extra_de_2019_12_fica_so_no_acervo_e_nao_dobra_as_linhas(
    tmp_path: Path,
) -> None:
    raw = _montar_2019_12_com_o_extra_so_acervo(tmp_path)
    lake = tmp_path / "lake"

    res = converter.convert(raw, lake, datasets=[GROUP])
    assert not res.errors, res.errors
    assert (res.converted, res.skipped) == (1, 0)

    dataset_dir = lake / "anac" / GROUP
    parquets = sorted(p.name for p in dataset_dir.rglob("*.parquet"))
    assert parquets == ["movimentacao-aeroportuaria_2019-12.parquet"]
    linhas = pl.read_parquet(next(dataset_dir.rglob("*.parquet"))).height
    assert linhas == 10  # só o CSV de 2019-12; o extra (10 linhas) não entra
    assert check_dataset(dataset_dir) == []

    # reconverter não faz nada nem acusa erro por causa do extra
    again = converter.convert(raw, lake, datasets=[GROUP])
    assert not again.errors, again.errors
    assert (again.converted, again.skipped) == (0, 1)


def test_inventario_da_movimentacao_declara_o_extra_so_acervo_com_o_motivo_mais_proximo(
    tmp_path: Path,
) -> None:
    raw = _montar_2019_12_com_o_extra_so_acervo(tmp_path)
    pasta = raw / _GROUP_DIRS[GROUP]

    planned = {p.path.name: p for p in converter.inventory(raw)}
    assert set(planned) == {
        "movimentacao-aeroportuaria_2019-12@20220301.csv",
        "movimentacao-aeroportuaria_2019-12_"
        "movimentacoes-aeroportuarias-201912-csv@20230401.csv",
    }
    principal, extra = sorted(planned.values(), key=lambda p: p.path.name)
    assert (principal.dataset, principal.skip_reason) == (GROUP, None)
    # "gemeo" é só o motivo mais próximo do conjunto fechado do core
    assert (extra.dataset, extra.skip_reason) == (None, "gemeo")
    assert extra.path.parent == pasta


def test_so_acervo_vale_por_arquivo_e_nao_pelo_grupo(tmp_path: Path) -> None:
    """Slug não marcado em ``EXTRA_FILES`` é roteado; o ``.csv.csv`` não."""
    pasta = tmp_path / _GROUP_DIRS[GROUP]
    pasta.mkdir()
    nomes = {
        "normal": "movimentacao-aeroportuaria_2020-01@20230401.csv",
        "nao_marcado": "movimentacao-aeroportuaria_2020-02_"
        "qualquer-nome-csv@20230401.csv",
        "so_acervo": "movimentacao-aeroportuaria_2019-12_"
        "movimentacoes-aeroportuarias-201912-csv@20230401.csv",
    }
    for nome in nomes.values():
        shutil.copy(SEM, pasta / nome)

    routed, ignored = route_group(GROUP, pasta)
    assert {r.path.name for r in routed} == {nomes["normal"], nomes["nao_marcado"]}
    assert [(p.name, motivo) for p, motivo in ignored] == [
        (nomes["so_acervo"], "gemeo")
    ]
