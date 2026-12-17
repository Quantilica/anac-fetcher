"""O nome diário (``..._AAAA-MM-DD@...``) não muda os nomes que já existiam."""

from __future__ import annotations

import datetime as dt
import re
from pathlib import Path

import pytest
from quantilica.core.storage import build_stamped_filename, stamp_filename

pytest.importorskip("polars")

from anac_fetcher import catalog  # noqa: E402
from anac_fetcher.lake import resolve_partitions  # noqa: E402
from anac_fetcher.plugin import path_builder  # noqa: E402
from anac_fetcher.reader import parse_filename  # noqa: E402
from anac_fetcher.storage import _GROUP_DIRS  # noqa: E402

# A expressão que valia antes da 0.14 (sem o dia), copiada para a comparação.
_ANTIGA = re.compile(
    r"^(?P<base_id>.+?)"
    r"(?:_(?P<year>\d{4})(?:-(?P<part>\d{2}))?(?:_(?P<slug>[a-z0-9-]+))?)?"
    r"(?:@(?P<mod>\d{8})(?:T\d{6})?)?"
    r"\.(?P<ext>[a-z0-9]+)$"
)

NOVOS = {
    "dados-estatisticos-resumo-anual",
    "dados-estatisticos-microdados-basica",
    "dados-estatisticos-microdados-combinada",
    "registro-servicos-aereos-frequencias",
}
DATA = dt.date(2026, 11, 3)


def _antigo(nome: str) -> dict[str, object]:
    m = _ANTIGA.match(nome)
    assert m is not None
    return m.groupdict()


def _caminhos_antigos(tmp_path: Path) -> list[Path]:
    caminhos = []
    for grupo, info in catalog.GROUPS.items():
        if grupo in NOVOS:
            continue
        for entrada in info["entries"]:
            caminhos.append(path_builder(tmp_path, dict(entrada), DATA))
    return caminhos


def test_todos_os_nomes_dos_grupos_antigos_dao_o_mesmo_parse(tmp_path: Path) -> None:
    caminhos = _caminhos_antigos(tmp_path)
    assert len(caminhos) > 1500
    for caminho in caminhos:
        meta = parse_filename(caminho)
        antigo = _antigo(caminho.name)
        assert meta["day"] is None, caminho.name
        assert meta["base_id"] == antigo["base_id"], caminho.name
        assert meta["slug"] == (antigo["slug"] or None), caminho.name
        assert meta["ext"] == antigo["ext"], caminho.name
        assert meta["year"] == (int(antigo["year"]) if antigo["year"] else None)  # type: ignore[arg-type]
        assert meta["part"] == (int(antigo["part"]) if antigo["part"] else None)  # type: ignore[arg-type]


def test_o_caminho_dos_grupos_antigos_e_o_de_antes(tmp_path: Path) -> None:
    """``path_for_entry`` sem ``day`` monta o mesmo nome de antes."""
    for grupo, info in catalog.GROUPS.items():
        if grupo in NOVOS:
            continue
        for entrada in info["entries"]:
            ano, mes, slug = entrada["year"], entrada["month"], entrada.get("slug")
            if ano is None:
                nome = stamp_filename(entrada["base_id"], entrada["ext"], DATA)
            else:
                particao = f"{ano}-{mes:02d}" if mes is not None else str(ano)
                if slug:
                    particao = f"{particao}_{slug}"
                nome = build_stamped_filename(
                    entrada["base_id"], particao, ext=entrada["ext"], timestamp=DATA
                )
            esperado = tmp_path / _GROUP_DIRS[grupo] / nome
            assert path_builder(tmp_path, dict(entrada), DATA) == esperado


@pytest.mark.parametrize(
    "nome",
    [
        "vra_2025-05@20250601.csv",
        "vra_2025-05.csv",
        "atrasos-cancelamentos_2022-08_anexo-ii@20260101.csv",
        "rab_2024@20240101.json",
        "ocorrencias-csv@20260829.csv",
        "x_2022-08-15.csv",  # sem o carimbo e com três números: ainda é diário
    ],
)
def test_nomes_conhecidos_seguem_iguais(nome: str) -> None:
    meta = parse_filename(Path(nome))
    if nome == "x_2022-08-15.csv":
        assert (meta["year"], meta["part"], meta["day"]) == (2022, 8, 15)
    else:
        assert meta["day"] is None


def test_nome_diario_tem_o_mes_como_particao_e_o_dia_a_parte() -> None:
    meta = parse_filename(
        Path("registro-servicos-aereos-frequencias_2024-06-15@20240615.csv")
    )
    assert meta["base_id"] == "registro-servicos-aereos-frequencias"
    assert (meta["year"], meta["part"], meta["day"]) == (2024, 6, 15)
    assert meta["partition"] == "2024-06" and meta["slug"] is None
    assert resolve_partitions(meta) == (
        ["ano", "mes"],
        {"ano": "2024", "mes": "06"},
    )
    com_hora = parse_filename(
        Path("registro-servicos-aereos-frequencias_2024-06-15@20240615T120000.csv")
    )
    assert (com_hora["day"], com_hora["modification"]) == (15, 20240615)


@pytest.mark.parametrize(
    ("nome", "base_id", "year", "part", "partition", "slug", "mod", "ext"),
    [
        ("vra_2025-05@20250601.csv", "vra", 2025, 5, "2025-05", None, 20250601, "csv"),
        ("vra_2025-05.csv", "vra", 2025, 5, "2025-05", None, None, "csv"),
        (
            "atrasos-cancelamentos_2022-08_anexo-ii@20260101.csv",
            "atrasos-cancelamentos",
            2022,
            8,
            "2022-08",
            "anexo-ii",
            20260101,
            "csv",
        ),
        ("rab_2024@20240101.json", "rab", 2024, None, "2024", None, 20240101, "json"),
        (
            "ocorrencias-csv@20260829.csv",
            "ocorrencias-csv",
            None,
            None,
            None,
            None,
            20260829,
            "csv",
        ),
        (
            "tarifas-aereas-domesticas_2019-01@20190120T103005.csv",
            "tarifas-aereas-domesticas",
            2019,
            1,
            "2019-01",
            None,
            20190120,
            "csv",
        ),
        (
            "movimentacao-aeroportuaria_2022-08_movimentacoes@20260320.csv",
            "movimentacao-aeroportuaria",
            2022,
            8,
            "2022-08",
            "movimentacoes",
            20260320,
            "csv",
        ),
    ],
)
def test_nomes_antigos_reais_com_valores_fixos(
    nome: str,
    base_id: str,
    year: int | None,
    part: int | None,
    partition: str | None,
    slug: str | None,
    mod: int | None,
    ext: str,
) -> None:
    meta = parse_filename(Path(nome))
    assert (
        meta["base_id"],
        meta["year"],
        meta["part"],
        meta["partition"],
        meta["slug"],
        meta["modification"],
        meta["ext"],
        meta["day"],
    ) == (base_id, year, part, partition, slug, mod, ext, None)
