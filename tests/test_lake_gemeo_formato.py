"""O Parquet do gêmeo de formato que uma versão antiga deixou no lake sai."""

from __future__ import annotations

from pathlib import Path

import pytest

pytest.importorskip("quantilica.analytics.lake")
pytest.importorskip("duckdb")

import pyarrow.parquet as pq  # noqa: E402

from anac_fetcher import wrangling  # noqa: E402
from anac_fetcher.lake import LakeConverter  # noqa: E402
from anac_fetcher.storage import _GROUP_DIRS  # noqa: E402

GROUP = "aero-pistas-pouso"
CSV = "aero-pistas-pouso-pistas-pouso-csv@20240105.csv"
JSON = "aero-pistas-pouso-pistas-pouso-json@20240105.json"
PRESERVE_CSV = {"formatos": (".csv", ".json")}


def _raw(tmp_path: Path, *, json_ok: bool = True) -> Path:
    src = tmp_path / "raw" / _GROUP_DIRS[GROUP]
    src.mkdir(parents=True)
    (src / CSV).write_text(
        "id_aerodromo,id_pista\n700,3423\n2982,4204\n", encoding="utf-8"
    )
    (src / JSON).write_text(
        '{"id_aerodromo":700,"id_pista":3423}\n{"id_aerodromo":2982,"id_pista":4204}\n'
        if json_ok
        else "isto não é json\n",
        encoding="utf-8",
    )
    return tmp_path / "raw"


def _parquets(lake: Path) -> list[str]:
    return sorted(p.name for p in (lake / "anac" / GROUP).rglob("*.parquet"))


@pytest.mark.usefixtures("sem_contratos")
def test_gemeo_antigo_sai_depois_de_gravar_o_escolhido(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    raw, lake = _raw(tmp_path), tmp_path / "lake"
    # Versão antiga: CSV primeiro.
    with monkeypatch.context() as old:
        old.setitem(wrangling.PROCESSING_SPECS, GROUP, PRESERVE_CSV)
        first = LakeConverter().convert(raw, lake, datasets=[GROUP])
    assert not first.errors and first.warnings == []
    assert _parquets(lake) == ["aero-pistas-pouso-pistas-pouso-csv.parquet"]

    # Versão atual: JSON primeiro.
    second = LakeConverter().convert(raw, lake, datasets=[GROUP])
    assert not second.errors
    assert _parquets(lake) == ["aero-pistas-pouso-pistas-pouso-json.parquet"]
    assert len(second.warnings) == 1
    assert "pistas-pouso-csv.parquet" in second.warnings[0]

    third = LakeConverter().convert(raw, lake, datasets=[GROUP])
    assert third.skipped == 1 and third.warnings == []


@pytest.mark.usefixtures("sem_contratos")
def test_gemeo_sai_tambem_quando_o_escolhido_ja_esta_em_dia(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    raw, lake = _raw(tmp_path), tmp_path / "lake"
    # O lake do JSON, noutra pasta; o do CSV, na pasta de teste, com o do JSON copiado.
    other = tmp_path / "other"
    LakeConverter().convert(raw, other, datasets=[GROUP])
    with monkeypatch.context() as old:
        old.setitem(wrangling.PROCESSING_SPECS, GROUP, PRESERVE_CSV)
        LakeConverter().convert(raw, lake, datasets=[GROUP])
    json_parquet = next((other / "anac" / GROUP).rglob("*-json.parquet"))
    csv_parquet = next((lake / "anac" / GROUP).rglob("*-csv.parquet"))
    (csv_parquet.parent / json_parquet.name).write_bytes(json_parquet.read_bytes())
    # Os dois: o do JSON em dia (pulado) e o do CSV, que sobrou.
    assert len(_parquets(lake)) == 2
    res = LakeConverter().convert(raw, lake, datasets=[GROUP])
    assert res.skipped == 1 and res.converted == 0
    assert _parquets(lake) == ["aero-pistas-pouso-pistas-pouso-json.parquet"]
    assert len(res.warnings) == 1


@pytest.mark.usefixtures("sem_contratos")
def test_escolhido_que_falha_nao_remove_o_gemeo(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    raw, lake = _raw(tmp_path, json_ok=False), tmp_path / "lake"
    with monkeypatch.context() as old:
        old.setitem(wrangling.PROCESSING_SPECS, GROUP, PRESERVE_CSV)
        LakeConverter().convert(raw, lake, datasets=[GROUP])
    res = LakeConverter().convert(raw, lake, datasets=[GROUP])
    assert res.errors
    assert res.warnings == []
    assert _parquets(lake) == ["aero-pistas-pouso-pistas-pouso-csv.parquet"]


@pytest.mark.usefixtures("sem_contratos")
def test_parquet_sem_relacao_fica(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    raw, lake = _raw(tmp_path), tmp_path / "lake"
    with monkeypatch.context() as old:
        old.setitem(wrangling.PROCESSING_SPECS, GROUP, PRESERVE_CSV)
        LakeConverter().convert(raw, lake, datasets=[GROUP])
    csv_parquet = next((lake / "anac" / GROUP).rglob("*-csv.parquet"))
    # Mesmo nome de chave, mas de outra origem: o rodapé não confere, nada é apagado.
    table = pq.read_table(csv_parquet)
    meta = {
        **(table.schema.metadata or {}),
        b"quantilica.origin_file": b"outro-arquivo@20240105.csv",
    }
    pq.write_table(table.replace_schema_metadata(meta), csv_parquet)
    outro = csv_parquet.with_name("outra-fonte.parquet")
    outro.write_bytes(csv_parquet.read_bytes())

    res = LakeConverter().convert(raw, lake, datasets=[GROUP])
    assert not res.errors and res.warnings == []
    assert csv_parquet.is_file() and outro.is_file()


def _gemeo_de_versao_anterior(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> tuple[Path, Path, Path]:
    """CSV gravado na versão A; vigente o CSV da versão B e o JSON preferido."""
    raw, lake = _raw(tmp_path), tmp_path / "lake"
    with monkeypatch.context() as old:
        old.setitem(wrangling.PROCESSING_SPECS, GROUP, PRESERVE_CSV)
        LakeConverter().convert(raw, lake, datasets=[GROUP])
    csv_parquet = next((lake / "anac" / GROUP).rglob("*-csv.parquet"))
    src = raw / _GROUP_DIRS[GROUP]
    (src / CSV).rename(src / CSV.replace("20240105", "20240112"))
    return raw, lake, csv_parquet


@pytest.mark.usefixtures("sem_contratos")
def test_gemeo_de_versao_anterior_do_bruto_sai(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    raw, lake, csv_parquet = _gemeo_de_versao_anterior(tmp_path, monkeypatch)
    footer = pq.ParquetFile(csv_parquet).metadata.metadata
    assert footer[b"quantilica.origin_file"].decode() == CSV

    res = LakeConverter().convert(raw, lake, datasets=[GROUP])
    assert not res.errors
    assert _parquets(lake) == ["aero-pistas-pouso-pistas-pouso-json.parquet"]
    assert len(res.warnings) == 1
    assert "pistas-pouso-csv.parquet" in res.warnings[0]


@pytest.mark.usefixtures("sem_contratos")
@pytest.mark.parametrize("campo", [b"quantilica.source_id", b"quantilica.dataset_id"])
def test_gemeo_de_versao_anterior_de_outro_dono_fica(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, campo: bytes
) -> None:
    raw, lake, csv_parquet = _gemeo_de_versao_anterior(tmp_path, monkeypatch)
    table = pq.read_table(csv_parquet)
    meta = {**(table.schema.metadata or {}), campo: b"outro"}
    pq.write_table(table.replace_schema_metadata(meta), csv_parquet)

    res = LakeConverter().convert(raw, lake, datasets=[GROUP])
    assert not res.errors and res.warnings == []
    assert csv_parquet.is_file()


@pytest.mark.usefixtures("sem_contratos")
def test_gemeo_de_versao_anterior_de_outro_arquivo_fica(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    raw, lake, csv_parquet = _gemeo_de_versao_anterior(tmp_path, monkeypatch)
    table = pq.read_table(csv_parquet)
    meta = {
        **(table.schema.metadata or {}),
        b"quantilica.origin_file": b"outro-arquivo-csv@20240105.csv",
    }
    pq.write_table(table.replace_schema_metadata(meta), csv_parquet)

    res = LakeConverter().convert(raw, lake, datasets=[GROUP])
    assert not res.errors and res.warnings == []
    assert csv_parquet.is_file()


@pytest.mark.usefixtures("sem_contratos")
def test_parquet_do_formato_preferido_nao_e_tocado(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    raw, lake, _ = _gemeo_de_versao_anterior(tmp_path, monkeypatch)
    LakeConverter().convert(raw, lake, datasets=[GROUP])
    json_parquet = next((lake / "anac" / GROUP).rglob("*-json.parquet"))
    before = json_parquet.read_bytes()

    res = LakeConverter().convert(raw, lake, datasets=[GROUP])
    assert res.skipped == 1 and res.warnings == []
    assert json_parquet.read_bytes() == before
