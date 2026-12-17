"""Os CSV de tarifas com rótulos descritivos (``Tarifa-N``) no conversor do lake."""

from __future__ import annotations

import shutil
from decimal import Decimal
from pathlib import Path

import pytest

pl = pytest.importorskip("polars")
pytest.importorskip("quantilica.analytics.lake")

from anac_fetcher import catalog_tarifas as ct  # noqa: E402
from anac_fetcher import lake  # noqa: E402
from anac_fetcher.lake import converter  # noqa: E402
from anac_fetcher.tarifas_leitura import ler_tarifas  # noqa: E402
from anac_fetcher.wrangling import ContractError, spec_for  # noqa: E402

FIXTURES = Path(__file__).parent / "fixtures"
DOM = "tarifas-aereas-domesticas"
INTL = "tarifas-aereas-internacionais"

CANONICAS_DOM = [
    "sg_empresa_icao",
    "sg_icao_origem",
    "sg_icao_destino",
    "nr_tarifa",
    "nr_assentos",
]
DESCRITIVO_DOM = (
    "Ano de Referência;Mês de Referência;ICAO Empresa Aérea;ICAO Aeródromo Origem;"
    "ICAO Aeródromo Destino;Tarifa-N;Assentos Comercializados"
)


def _ler(
    caminho: Path, grupo: str = DOM, ano: int = 2022, mes: int = 10
) -> pl.DataFrame:
    return ler_tarifas(caminho, grupo, ano, mes, spec_for(grupo))


def _csv(tmp_path: Path, conteudo: str, codificacao: str = "latin-1") -> Path:
    caminho = tmp_path / "x.csv"
    caminho.write_bytes(conteudo.encode(codificacao))
    return caminho


def test_cabecalho_descritivo_vira_os_nomes_canonicos() -> None:
    frame = _ler(FIXTURES / "tarifas_dom_2022-10.csv")
    assert frame.columns == CANONICAS_DOM
    assert frame.height == 200
    assert frame.row(0) == ("ABJ", "SBSV", "SIRI", "1050", "1")


@pytest.mark.parametrize(
    ("codificacao", "aspas"),
    [("latin-1", False), ("utf-8-sig", False), ("latin-1", True)],
)
def test_codificacao_bom_e_aspas_dao_o_mesmo_resultado(
    tmp_path: Path, codificacao: str, aspas: bool
) -> None:
    linhas = ["2022;10;ABJ;SBSV;SIRI;1050;1", "2022;10;ABJ;SBSV;SIRI;650,5;2"]
    if aspas:
        cabecalho = ";".join(f'"{c}"' for c in ["", *DESCRITIVO_DOM.split(";")])
        corpo = [
            f'"{i}";{a};{m};"{e}";"{o}";"{d}";"{t}";{n}'
            for i, (a, m, e, o, d, t, n) in enumerate((x.split(";") for x in linhas), 1)
        ]
    else:
        cabecalho, corpo = DESCRITIVO_DOM, linhas
    caminho = _csv(tmp_path, "\r\n".join([cabecalho, *corpo]) + "\r\n", codificacao)
    frame = _ler(caminho)
    assert frame.columns == CANONICAS_DOM
    assert frame["nr_tarifa"].to_list() == ["1050", "650,5"]


def test_fixture_do_indice_sem_nome_e_do_valor_com_virgula_sozinha() -> None:
    frame = _ler(FIXTURES / "tarifas_dom_2021-12.csv", ano=2021, mes=12)
    assert frame.columns == CANONICAS_DOM
    assert frame.height == 200
    assert not frame["nr_tarifa"].str.contains(r"[,.]$").any()


def test_conversao_pelo_contrato_tipado_das_duas_fixtures(tmp_path: Path) -> None:
    entrada = tmp_path / "bruto" / DOM
    entrada.mkdir(parents=True)
    for fixture, ano, mes in (
        ("tarifas_dom_2022-10.csv", 2022, 10),
        ("tarifas_dom_2021-12.csv", 2021, 12),
    ):
        shutil.copy(FIXTURES / fixture, entrada / f"{DOM}_{ano}-{mes:02d}@20220101.csv")
    lake_dir = tmp_path / "lake"
    resultado = converter.convert(tmp_path / "bruto", lake_dir, datasets=[DOM])
    assert resultado.errors == [] and resultado.converted == 2
    for ano, mes in ((2022, 10), (2021, 12)):
        (parquet,) = (lake_dir / "anac" / DOM / f"ano={ano}" / f"mes={mes:02d}").glob(
            "*.parquet"
        )
        dados = pl.read_parquet(parquet)
        assert dados.height == 200
        assert dados.columns[:5] == [
            "codigo_icao_empresa",
            "codigo_icao_origem",
            "codigo_icao_destino",
            "valor_tarifa",
            "quantidade_assentos",
        ]
        assert dados.schema["valor_tarifa"] == pl.Decimal(12, 2)
        assert dados.schema["quantidade_assentos"] == pl.Int32
        assert dados["valor_tarifa"].null_count() == 0
    primeira = pl.read_parquet(
        next((lake_dir / "anac" / DOM / "ano=2022").rglob("*.parquet"))
    )
    assert primeira["valor_tarifa"][:2].to_list() == [
        Decimal("1050.00"),
        Decimal("650"),
    ]


def test_decimal_por_arquivo_com_ponto_e_valor_sem_casas(tmp_path: Path) -> None:
    conteudo = (
        DESCRITIVO_DOM
        + "\r\n2022;10;AZU;SBGR;SBSP;1300.5;1\r\n2022;10;AZU;SBGR;SBSP;904,;2\r\n"
    )
    frame = lake.conformar(DOM, _ler(_csv(tmp_path, conteudo)), ["ano", "mes"]).data
    assert frame["valor_tarifa"].to_list() == [Decimal("1300.50"), Decimal("904.00")]


@pytest.mark.parametrize(
    ("conteudo", "trecho"),
    [
        # um rótulo diferente dos publicados
        (
            DESCRITIVO_DOM.replace("Tarifa-N", "Tarifa-X")
            + "\r\n2022;10;AZU;SBGR;SBSP;1;1\r\n",
            "nunca publicou",
        ),
        # coluna sem nome que não numera linhas
        (
            ";" + DESCRITIVO_DOM + "\r\nx;2022;10;AZU;SBGR;SBSP;1;1\r\n",
            "não é índice",
        ),
        # o período do dado precisa ser o da partição
        (DESCRITIVO_DOM + "\r\n2022;9;AZU;SBGR;SBSP;1;1\r\n", "diferente de 10"),
        (DESCRITIVO_DOM + "\r\n2022;10;AZU;SBGR;SBSP;;1\r\n", "nr_tarifa vazio"),
    ],
)
def test_cabecalho_desconhecido_e_dado_ruim_continuam_recusados(
    tmp_path: Path, conteudo: str, trecho: str
) -> None:
    with pytest.raises(ContractError, match=trecho):
        _ler(_csv(tmp_path, conteudo))


def test_cabecalho_descritivo_de_domesticas_nao_vale_para_internacionais(
    tmp_path: Path,
) -> None:
    with pytest.raises(ContractError, match="nunca publicou"):
        _ler(
            _csv(tmp_path, DESCRITIVO_DOM + "\r\n2022;10;AZU;SBGR;SBSP;1;1\r\n"),
            INTL,
        )


def test_internacionais_descritivo_sem_classes_converte_pelo_contrato(
    tmp_path: Path,
) -> None:
    caminho = FIXTURES / "tarifas_intl_2023-05.csv"
    frame = _ler(caminho, INTL, 2023, 5)
    assert frame.columns == [
        "sg_empresa_icao",
        "sg_icao_origem",
        "sg_icao_destino",
        "sg_icao_retorno",
        "nr_tarifa",
        "nr_assentos",
    ]
    tipado = lake.conformar(INTL, frame, ["ano", "mes"]).data
    assert tipado.height == 200
    assert tipado["valor_tarifa"].null_count() == 0
    assert tipado.schema["valor_tarifa"] == pl.Decimal(12, 2)
    assert "9999" in tipado["codigo_icao_retorno"].to_list()


def test_os_cabecalhos_antigos_e_os_nomes_do_contrato_nao_mudam() -> None:
    assert ct.CABECALHOS_DOMESTICAS[0] == (
        "ANO", "MES", "EMPRESA", "ORIGEM", "DESTINO", "TARIFA", "ASSENTOS"
    )  # fmt: skip
    assert ct.CABECALHOS_DOMESTICAS[1][2:] == tuple(CANONICAS_DOM)
    assert len(ct.CABECALHOS_INTERNACIONAIS[:2]) == 2
    for descritivo, canonico in ct.TRADUCAO_CABECALHOS.items():
        assert len(descritivo) == len(canonico)
    for original in (*ct.CABECALHOS_DOMESTICAS[:2], *ct.CABECALHOS_INTERNACIONAIS[:2]):
        assert ct.normalizar_cabecalho(list(original)) == original
