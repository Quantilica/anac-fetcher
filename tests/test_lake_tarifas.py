"""Conversão das tarifas de passagem para o lake, com recortes reais de ~200 linhas."""

from __future__ import annotations

import dataclasses
import shutil
from decimal import Decimal
from pathlib import Path

import pytest

pl = pytest.importorskip("polars")
pytest.importorskip("quantilica.analytics.lake")

from anac_fetcher import lake  # noqa: E402
from anac_fetcher.lake import converter  # noqa: E402
from anac_fetcher.tarifas_leitura import ler_tarifas  # noqa: E402
from anac_fetcher.wrangling import ContractError, spec_for  # noqa: E402

FIXTURES = Path(__file__).parent / "fixtures"
DOM = "tarifas-aereas-domesticas"
INTL = "tarifas-aereas-internacionais"

# (grupo, fixture, ano, mes, carimbo)
ARQUIVOS = [
    (DOM, "tarifas_dom_2019-01.csv", 2019, 1, "20190120"),
    (DOM, "tarifas_dom_2026-10.csv", 2026, 10, "20261119"),
    (INTL, "tarifas_intl_2018-01.csv", 2018, 1, "20201221"),
    (INTL, "tarifas_intl_2025-12.csv", 2025, 12, "20260310"),
]


def _bruto(raiz: Path) -> Path:
    entrada = raiz / "bruto"
    for grupo, fixture, ano, mes, carimbo in ARQUIVOS:
        pasta = entrada / grupo
        pasta.mkdir(parents=True, exist_ok=True)
        shutil.copy(
            FIXTURES / fixture, pasta / f"{grupo}_{ano}-{mes:02d}@{carimbo}.csv"
        )
    return entrada


def _parquets(lake_dir: Path, grupo: str) -> list[Path]:
    return sorted((lake_dir / "anac" / grupo).rglob("*.parquet"))


def _ler(lake_dir: Path, grupo: str, ano: int, mes: int) -> pl.DataFrame:
    (arquivo,) = (lake_dir / "anac" / grupo / f"ano={ano}" / f"mes={mes:02d}").glob(
        "*.parquet"
    )
    return pl.read_parquet(arquivo)


def test_os_dois_datasets_sao_declarados() -> None:
    assert {DOM, INTL} <= set(converter.datasets())


def test_converte_os_quatro_recortes_com_tipos_e_particao(tmp_path: Path) -> None:
    entrada = _bruto(tmp_path)
    lake_dir = tmp_path / "lake"
    resultado = converter.convert(entrada, lake_dir, datasets=[DOM, INTL])
    assert resultado.errors == []
    assert resultado.converted == 4

    antigo = _ler(lake_dir, DOM, 2019, 1)
    assert antigo.height == 200
    assert antigo.columns[:5] == [
        "codigo_icao_empresa",
        "codigo_icao_origem",
        "codigo_icao_destino",
        "valor_tarifa",
        "quantidade_assentos",
    ]
    assert "nr_ano_referencia" not in antigo.columns  # a partição está no caminho
    assert antigo.schema["valor_tarifa"] == pl.Decimal(12, 2)
    assert antigo.schema["quantidade_assentos"] == pl.Int32
    assert antigo["valor_tarifa"].null_count() == 0

    # Mesmas colunas e tipos nas duas eras (cabeçalhos diferentes na fonte).
    novo = _ler(lake_dir, DOM, 2026, 10)
    assert novo.height == 200
    assert {c: str(t) for c, t in novo.schema.items() if not c.startswith("_")} == {
        c: str(t) for c, t in antigo.schema.items() if not c.startswith("_")
    }

    velho = _ler(lake_dir, INTL, 2018, 1)
    recente = _ler(lake_dir, INTL, 2025, 12)
    for frame in (velho, recente):
        assert frame.height == 200
        assert frame.schema["valor_tarifa"] == pl.Decimal(12, 2)
        assert {"codigo_icao_retorno", "codigo_classe_ida", "codigo_classe_volta"} <= (
            set(frame.columns)
        )


def test_o_decimal_e_decidido_por_arquivo_sem_perder_casas(tmp_path: Path) -> None:
    entrada = _bruto(tmp_path)
    lake_dir = tmp_path / "lake"
    converter.convert(entrada, lake_dir)
    # Vírgula (2019), ponto (2025) e uma casa só (2026-10): o mesmo tipo.
    brutos = {
        (DOM, 2019, 1): FIXTURES / "tarifas_dom_2019-01.csv",
        (INTL, 2025, 12): FIXTURES / "tarifas_intl_2025-12.csv",
        (DOM, 2026, 10): FIXTURES / "tarifas_dom_2026-10.csv",
    }
    for (grupo, ano, mes), caminho in brutos.items():
        lido = _ler(lake_dir, grupo, ano, mes)
        texto = caminho.read_bytes().decode().split("\r\n")[1:201]
        esperado = [Decimal(linha.split(";")[-2].replace(",", ".")) for linha in texto]
        assert lido["valor_tarifa"].to_list() == esperado


def test_9999_fica_e_sem_volta_vira_nulo(tmp_path: Path) -> None:
    entrada = _bruto(tmp_path)
    lake_dir = tmp_path / "lake"
    converter.convert(entrada, lake_dir)
    recente = _ler(lake_dir, INTL, 2025, 12)
    assert "9999" in recente["codigo_icao_retorno"].to_list()
    assert recente["codigo_classe_volta"].null_count() > 0
    assert "" not in recente["codigo_classe_volta"].drop_nulls().to_list()
    velho = _ler(lake_dir, INTL, 2018, 1)
    # Na fonte antiga o "sem volta" é o texto NA, que o leitor do fetcher (como em todos
    # os conjuntos) lê como nulo; na recente é o campo vazio. Os dois dão nulo.
    assert velho["codigo_classe_volta"].null_count() > 0
    assert "NA" not in velho["codigo_classe_volta"].to_list()
    assert "9999" in velho["codigo_icao_retorno"].to_list()


def test_segunda_rodada_pula_e_a_revisao_reconverte_so_o_dataset(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    entrada = _bruto(tmp_path)
    lake_dir = tmp_path / "lake"
    converter.convert(entrada, lake_dir)
    de_novo = converter.convert(entrada, lake_dir)
    assert (de_novo.converted, de_novo.skipped) == (0, 4)
    # Uma mudança de contrato das internacionais sobe só a versão delas.
    original = lake.contrato

    def mais_nova(dataset_id: str):
        contrato = original(dataset_id)
        if dataset_id == INTL:
            return dataclasses.replace(contrato, version=contrato.version + 1)
        return contrato

    monkeypatch.setattr(lake, "contrato", mais_nova)
    revisao = converter.convert(entrada, lake_dir)
    assert revisao.errors == []
    assert (revisao.converted, revisao.skipped) == (2, 2)


def test_uma_versao_nova_do_bruto_substitui_o_parquet_do_mes(tmp_path: Path) -> None:
    entrada = _bruto(tmp_path)
    lake_dir = tmp_path / "lake"
    converter.convert(entrada, lake_dir)
    pasta = entrada / DOM
    antigo = pasta / f"{DOM}_2019-01@20190120.csv"
    linhas = antigo.read_bytes().split(b"\r\n")
    (pasta / f"{DOM}_2019-01@20190305.csv").write_bytes(
        b"\r\n".join(linhas[:51]) + b"\r\n"
    )
    resultado = converter.convert(entrada, lake_dir, datasets=[DOM])
    assert resultado.errors == []
    assert _ler(lake_dir, DOM, 2019, 1).height == 50
    assert len(_parquets(lake_dir, DOM)) == 2  # um por mes, sem duplicar


def _csv(tmp_path: Path, conteudo: str, nome: str = "x.csv") -> Path:
    caminho = tmp_path / nome
    caminho.write_bytes(conteudo.encode())
    return caminho


NOVO = (
    "nr_ano_referencia;nr_mes_referencia;sg_empresa_icao;sg_icao_origem;"
    "sg_icao_destino;nr_tarifa;nr_assentos\r\n"
)


def _ler_dom(caminho: Path, ano: int = 2026, mes: int = 5) -> pl.DataFrame:
    return ler_tarifas(caminho, DOM, ano, mes, spec_for(DOM))


def _tipado(frame: pl.DataFrame) -> pl.DataFrame:
    """O texto lido, tipado pelo contrato das domésticas."""
    return lake.conformar(DOM, frame, ["ano", "mes"]).data


def test_valor_exato_com_uma_e_duas_casas(tmp_path: Path) -> None:
    caminho = _csv(
        tmp_path,
        NOVO + "2026;5;AZU;SBGR;SBSP;1300,0;1\r\n2026;5;AZU;SBGR;SBSP;99,99;12\r\n",
    )
    frame = _tipado(_ler_dom(caminho))
    assert frame["valor_tarifa"].to_list() == [Decimal("1300.00"), Decimal("99.99")]
    assert frame["quantidade_assentos"].to_list() == [1, 12]


@pytest.mark.parametrize(
    ("conteudo", "trecho"),
    [
        ("A;B;C\r\n1;2;3\r\n", "cabeçalho que a fonte nunca publicou"),
        (NOVO + "2026;4;AZU;SBGR;SBSP;10,00;1\r\n", "diferente de 5"),
        (NOVO + "2025;5;AZU;SBGR;SBSP;10,00;1\r\n", "nr_ano_referencia diferente"),
        (NOVO + "2026;5;AZU;SBGR;SBSP;;1\r\n", "nr_tarifa vazio"),
        (NOVO + "2026;5;AZU;SBGR;SBSP;10,00;\r\n", "nr_assentos vazio"),
        # ano e mes nulos (o leitor le NA e vazio como nulo) ou ilegiveis
        (NOVO + "NA;NA;AZU;SBGR;SBSP;10,00;1\r\n", "nr_ano_referencia diferente"),
        (NOVO + ";5;AZU;SBGR;SBSP;10,00;1\r\n", "nr_ano_referencia diferente"),
        (NOVO + "2026;;AZU;SBGR;SBSP;10,00;1\r\n", "nr_mes_referencia diferente"),
        (
            NOVO + "2026;99999999999999999999;AZU;SBGR;SBSP;10,00;1\r\n",
            "diferente de 5",
        ),
        (NOVO + "2026;5;;SBGR;SBSP;10,00;1\r\n", "sg_empresa_icao vazio"),
    ],
)
def test_arquivo_fora_do_contrato_e_recusado_com_mensagem(
    tmp_path: Path, conteudo: str, trecho: str
) -> None:
    with pytest.raises(ContractError, match=trecho):
        _ler_dom(_csv(tmp_path, conteudo))


def test_um_mes_ruim_e_erro_dele_e_os_demais_seguem(tmp_path: Path) -> None:
    entrada = _bruto(tmp_path)
    ruim = entrada / DOM / f"{DOM}_2026-10@20261119.csv"
    ruim.write_bytes(b"A;B;C\r\n1;2;3\r\n")
    resultado = converter.convert(entrada, tmp_path / "lake")
    assert resultado.converted == 3
    assert len(resultado.errors) == 1
    assert "tarifas-aereas-domesticas_2026-10@20261119.csv" in resultado.errors[0]


def test_inventario_roteia_os_dois_grupos(tmp_path: Path) -> None:
    entrada = _bruto(tmp_path)
    planejados = converter.inventory(entrada)
    por_dataset = {p.dataset for p in planejados if p.dataset}
    assert por_dataset == {DOM, INTL}
    assert len(planejados) == 4


def test_versao_do_mesmo_dia_com_hora_no_nome_vale_a_mais_nova(tmp_path: Path) -> None:
    entrada = _bruto(tmp_path)
    pasta = entrada / DOM
    antigo = pasta / f"{DOM}_2019-01@20190120.csv"
    linhas = antigo.read_bytes().split(b"\r\n")
    (pasta / f"{DOM}_2019-01@20190120T210000.csv").write_bytes(
        b"\r\n".join(linhas[:31]) + b"\r\n"
    )
    lake_dir = tmp_path / "lake"
    resultado = converter.convert(entrada, lake_dir, datasets=[DOM])
    assert resultado.errors == []
    # Uma tabela por mes: a versao com hora (30 linhas) venceu a do mesmo dia sem hora.
    assert _ler(lake_dir, DOM, 2019, 1).height == 30
    assert len(_parquets(lake_dir, DOM)) == 2
    planejados = {p.path.name: p for p in converter.inventory(entrada) if p.dataset}
    assert f"{DOM}_2019-01@20190120T210000.csv" in planejados


@pytest.mark.parametrize(
    ("linha", "coluna"),
    [
        ("2026;5;AZU;SBGR;SBSP;10,123;1", "valor_tarifa"),
        ("2026;5;AZU;SBGR;SBSP;1,234.5;1", "valor_tarifa"),
        ("2026;5;AZU;SBGR;SBSP;12345678901,5;1", "valor_tarifa"),
        ("2026;5;AZU;SBGR;SBSP;10,00;1,5", "quantidade_assentos"),
        ("2026;5;AZU;SBGR;SBSP;10,00;99999999999", "quantidade_assentos"),
    ],
)
def test_valor_que_nao_cabe_no_tipo_recusa_o_mes_e_cita_a_coluna(
    tmp_path: Path, linha: str, coluna: str
) -> None:
    entrada = tmp_path / "bruto" / DOM
    entrada.mkdir(parents=True)
    (entrada / f"{DOM}_2026-05@20260601.csv").write_bytes(
        (NOVO + linha + "\r\n").encode()
    )
    resultado = converter.convert(entrada.parent, tmp_path / "lake", datasets=[DOM])
    assert resultado.converted == 0
    assert len(resultado.errors) == 1
    assert coluna in resultado.errors[0]
