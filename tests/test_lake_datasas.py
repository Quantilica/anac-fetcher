"""Conversão do resumo anual, dos microdados e dos voos em frequências para o lake.

Recortes reais de ~120 a 200 linhas de cada tema e era (tests/fixtures) e arquivos
sintéticos para a validação estrita.
"""

from __future__ import annotations

import dataclasses
import datetime as dt
import shutil
import zipfile
from pathlib import Path

import pytest

pl = pytest.importorskip("polars")
pytest.importorskip("quantilica.analytics.lake")

from quantilica.analytics.lake_tipos import TiposError  # noqa: E402

from anac_fetcher import lake, leitura_datasas  # noqa: E402
from anac_fetcher.catalog_microdados import GRUPO_BASICA, GRUPO_COMBINADA  # noqa: E402
from anac_fetcher.catalog_resumo_anual import GRUPO_RESUMO_ANUAL  # noqa: E402
from anac_fetcher.catalog_voos_frequencias import GRUPO_VOOS_FREQUENCIAS  # noqa: E402
from anac_fetcher.lake import converter  # noqa: E402
from anac_fetcher.leitura_datasas import (  # noqa: E402
    ler_microdados,
    ler_resumo_anual,
    ler_voos_frequencias,
)
from anac_fetcher.wrangling import ContractError, spec_for  # noqa: E402

from .dados_datasas import (  # noqa: E402
    csv_resumo_anual,
    csv_voos_frequencias,
    txt_microdados,
)

FIXTURES = Path(__file__).parent / "fixtures"
RESUMO, BASICA, COMBINADA, VOOS = (
    GRUPO_RESUMO_ANUAL,
    GRUPO_BASICA,
    GRUPO_COMBINADA,
    GRUPO_VOOS_FREQUENCIAS,
)
NOVOS = [RESUMO, BASICA, COMBINADA, VOOS]


def _zip(destino: Path, fixture: str, interno: str) -> None:
    destino.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.write(FIXTURES / fixture, interno)


def _copiar(destino: Path, fixture: str) -> None:
    destino.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(FIXTURES / fixture, destino)


def _bruto(raiz: Path) -> Path:
    """Os brutos como o fetcher os grava, a partir dos recortes reais."""
    b = raiz / "bruto"
    _copiar(b / RESUMO / f"{RESUMO}_2019@20261112.csv", "resumo_anual_2019.csv")
    _copiar(b / RESUMO / f"{RESUMO}_2000@20261014.csv", "resumo_anual_2000.csv")
    _zip(
        b / BASICA / f"{BASICA}_2000-01@20261014.zip",
        "microdados_basica_2000-01.txt",
        "basica2000-01.txt",
    )
    _zip(
        b / BASICA / f"{BASICA}_2019-01@20250417.zip",
        "microdados_basica_2019-01.txt",
        "basica2019-01.txt",
    )
    _zip(
        b / COMBINADA / f"{COMBINADA}_2019-01@20250417.zip",
        "microdados_combinada_2019-01.txt",
        "combinada2019-01.txt",
    )
    _zip(
        b / COMBINADA / f"{COMBINADA}_2026-01@20261112.zip",
        "microdados_combinada_2026-01.txt",
        "combinada2026-01.txt",
    )
    for dia in ("2024-06-15", "2024-06-16", "2024-06-17"):
        _copiar(
            b / VOOS / f"{VOOS}_{dia}@{dia.replace('-', '')}.csv",
            "voos_frequencias_2024-06-15.csv",
        )
    _copiar(
        b / VOOS / f"{VOOS}_2026-06-15@20260615.csv", "voos_frequencias_2026-06-15.csv"
    )
    return b


def _ler(lake_dir: Path, grupo: str, *particoes: str) -> pl.DataFrame:
    pasta = lake_dir / "anac" / grupo
    for p in particoes:
        pasta = pasta / p
    (arquivo,) = pasta.glob("*.parquet")
    return pl.read_parquet(arquivo)


def _linhas(fixture: str, cabecalhos: int = 1) -> int:
    return len((FIXTURES / fixture).read_bytes().split(b"\r\n")) - 1 - cabecalhos


def test_os_quatro_datasets_sao_declarados_com_contrato_e_revisao() -> None:
    assert set(NOVOS) <= set(converter.datasets())
    for grupo in NOVOS:
        assert lake.contrato(grupo).dataset_id == grupo
        assert lake._versoes(grupo) == {
            "contract_version": lake.contrato(grupo).version,
            "converter_version": lake.CONVERTER_VERSION,
        }


def test_converte_os_recortes_com_particao_e_proveniencia(tmp_path: Path) -> None:
    entrada = _bruto(tmp_path)
    lake_dir = tmp_path / "lake"
    resultado = converter.convert(entrada, lake_dir, datasets=NOVOS)
    assert resultado.errors == []
    # 2 anos do resumo, 2 + 2 meses de microdados, 4 dias de voos (3 + 1)
    assert resultado.converted == 2 + 2 + 2 + 4
    assert {p.parent.name for p in (lake_dir / "anac" / VOOS).rglob("*.parquet")} == {
        "mes=06"
    }
    assert (lake_dir / "anac" / RESUMO / "ano=2019").is_dir()  # só o ano
    assert (lake_dir / "anac" / BASICA / "ano=2000" / "mes=01").is_dir()

    resumo = _ler(lake_dir, RESUMO, "ano=2019")
    assert resumo.height == _linhas("resumo_anual_2019.csv")
    assert "ano" not in resumo.columns  # a partição está no caminho
    assert resumo.schema["mes"] == pl.Int32
    assert resumo.schema["quantidade_passageiros_pagos"] == pl.Int32
    assert resumo.schema["horas_voadas"] == pl.Float64
    assert resumo.schema["codigo_icao_empresa"] == pl.String
    assert resumo["_origem"].unique().to_list() == [f"{RESUMO}_2019"]


def test_resumo_anual_preserva_aspas_acentos_e_a_virgula_decimal(
    tmp_path: Path,
) -> None:
    entrada = _bruto(tmp_path)
    lake_dir = tmp_path / "lake"
    converter.convert(entrada, lake_dir, datasets=[RESUMO])
    resumo = _ler(lake_dir, RESUMO, "ano=2019")
    nomes = resumo["nome_empresa"].unique().to_list()
    assert 'LÍNEAS AÉREAS SURAMERICANAS "LAS"' in nomes  # aspas no meio do campo
    primeiro = resumo.row(0, named=True)
    assert primeiro["nome_aeroporto_origem"] == "ORLY (NEAR PARIS)"
    assert primeiro["sigla_uf_origem"] is None  # campo vazio é nulo
    assert primeiro["horas_voadas"] == 144.86  # vírgula decimal
    antigo = _ler(lake_dir, RESUMO, "ano=2000")
    assert dict(antigo.schema) == dict(resumo.schema)  # a era de 2000 tem o mesmo tipo


def test_microdados_tipos_e_texto_como_a_fonte_publica(tmp_path: Path) -> None:
    entrada = _bruto(tmp_path)
    lake_dir = tmp_path / "lake"
    converter.convert(entrada, lake_dir, datasets=[BASICA, COMBINADA])
    basica = _ler(lake_dir, BASICA, "ano=2019", "mes=01")
    assert basica.height == _linhas("microdados_basica_2019-01.txt")
    assert basica.width == 111 + 1  # as 111 colunas e a origem
    esperado = {
        "codigo_basica": pl.String,
        "codigo_empresa": pl.String,
        "numero_voo": pl.String,  # zeros à esquerda ficam
        "numero_singular": pl.String,
        "data_voo": pl.Date,
        "hora_partida_real": pl.Time,
        "data_hora_sistema": pl.Datetime("us"),
        "ano_voo": pl.Int32,
        "combustivel_litros": pl.Int64,
        "horas_voadas": pl.Float64,
        "assentos_quilometro_oferecidos": pl.Float64,
        "quantidade_escalas_destino": pl.Int32,  # vazio na fonte: tipo do contrato
    }
    for coluna, tipo in esperado.items():
        assert basica.schema[coluna] == tipo, coluna
    assert basica["codigo_basica"].n_unique() == basica.height
    assert basica["chave"].null_count() == basica.height  # vazio na fonte inteira
    # texto como a fonte publica: acento e zero à esquerda (o motor tira os espaços)
    assert basica["nome_semestre_voo"][0].strip() == "1º SEMESTRE"
    assert "PATROCÍNIO" in basica["nome_municipio_origem"].to_list()
    assert basica["numero_singular"].str.starts_with("0").any()
    # ``Inf`` (velocidade média) é o marcador de duração zero e vira valor ausente;
    # os códigos de letra ficam como a fonte os publica
    assert basica["velocidade_media_kmh"].null_count() > 0
    assert "D" in basica["codigo_di"].to_list()

    # a combinada: 90 colunas, com o COTRAN e sem as medidas de produção
    combinada = _ler(lake_dir, COMBINADA, "ano=2026", "mes=01")
    assert combinada.width == 90 + 1
    assert "codigo_cotran" in combinada.columns
    assert "assentos_quilometro_oferecidos" not in combinada.columns
    assert combinada.schema["codigo_combinada"] == pl.String
    # as duas eras da básica têm o mesmo esquema
    velho = _ler(lake_dir, BASICA, "ano=2000", "mes=01")
    assert dict(velho.schema) == dict(basica.schema)


def test_voos_um_parquet_por_mes_com_um_membro_por_dia(tmp_path: Path) -> None:
    entrada = _bruto(tmp_path)
    lake_dir = tmp_path / "lake"
    converter.convert(entrada, lake_dir, datasets=[VOOS])
    junho = _ler(lake_dir, VOOS, "ano=2024", "mes=06")
    assert junho.height == 3 * 200
    assert sorted(junho["data_arquivo"].unique().to_list()) == [
        dt.date(2024, 6, 15),
        dt.date(2024, 6, 16),
        dt.date(2024, 6, 17),
    ]
    assert junho["_origem"].n_unique() == 3  # a origem diz de que dia veio cada linha
    esperado = {
        "data_arquivo": pl.Date,
        "numero_voo": pl.String,
        "opera_segunda_feira": pl.Boolean,
        "quantidade_assentos": pl.Int32,
        "data_hora_registro": pl.Datetime("us"),
        "data_inicio_operacao": pl.Date,
        "hora_partida": pl.Time,
        "descricao_codeshare": pl.String,
    }
    for coluna, tipo in esperado.items():
        assert junho.schema[coluna] == tipo, coluna
    assert junho["numero_voo"][0] == "0906"  # zero à esquerda
    assert junho["descricao_codeshare"].null_count() > 0  # vazio é nulo
    assert junho["hora_partida"][0] == dt.time(2, 15)
    # o BOM e o aviso de fuso não viram coluna nem linha
    assert not any(
        c.startswith("﻿") or c.startswith("Importante") for c in junho.columns
    )
    # (SIROS, etapa) é a chave dentro de um dia
    um_dia = junho.filter(pl.col("data_arquivo") == dt.date(2024, 6, 15))
    assert um_dia.select(["codigo_siros", "numero_etapa"]).n_unique() == um_dia.height


def test_segunda_rodada_pula_e_a_revisao_reconverte_so_o_dataset(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    entrada = _bruto(tmp_path)
    lake_dir = tmp_path / "lake"
    converter.convert(entrada, lake_dir, datasets=NOVOS)
    de_novo = converter.convert(entrada, lake_dir, datasets=NOVOS)
    assert (de_novo.converted, de_novo.skipped) == (0, 10)
    original = lake.contrato

    def mais_nova(dataset_id: str):
        contrato = original(dataset_id)
        if dataset_id == COMBINADA:
            return dataclasses.replace(contrato, version=contrato.version + 1)
        return contrato

    monkeypatch.setattr(lake, "contrato", mais_nova)
    revisao = converter.convert(entrada, lake_dir, datasets=NOVOS)
    assert revisao.errors == []
    assert (revisao.converted, revisao.skipped) == (2, 8)


def test_dia_novo_so_le_o_dia_que_mudou(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    entrada = _bruto(tmp_path)
    lake_dir = tmp_path / "lake"
    converter.convert(entrada, lake_dir, datasets=[VOOS])
    lidos: list[str] = []
    original = leitura_datasas.ler_voos_frequencias

    def conta(path: Path, dia: dt.date, spec: dict) -> pl.DataFrame:
        lidos.append(path.name)
        return original(path, dia, spec)

    monkeypatch.setattr(lake, "ler_voos_frequencias", conta)
    # um dia a mais no mês e uma nova versão (outra hora) de um dia que já existia
    pasta = entrada / VOOS
    _copiar(
        pasta / f"{VOOS}_2024-06-18@20240618.csv", "voos_frequencias_2024-06-15.csv"
    )
    linhas = (FIXTURES / "voos_frequencias_2024-06-15.csv").read_bytes().split(b"\r\n")
    (pasta / f"{VOOS}_2024-06-16@20240616T120000.csv").write_bytes(
        b"\r\n".join(linhas[:12]) + b"\r\n"
    )
    resultado = converter.convert(entrada, lake_dir, datasets=[VOOS])
    assert resultado.errors == []
    assert sorted(lidos) == [
        f"{VOOS}_2024-06-16@20240616T120000.csv",
        f"{VOOS}_2024-06-18@20240618.csv",
    ]  # os dias que não mudaram não foram relidos
    junho = _ler(lake_dir, VOOS, "ano=2024", "mes=06")
    assert junho.filter(pl.col("data_arquivo") == dt.date(2024, 6, 16)).height == 10
    assert junho.filter(pl.col("data_arquivo") == dt.date(2024, 6, 15)).height == 200
    assert junho["data_arquivo"].n_unique() == 4


def test_dia_ruim_e_erro_do_mes_com_o_arquivo_na_mensagem(tmp_path: Path) -> None:
    entrada = _bruto(tmp_path)
    ruim = entrada / VOOS / f"{VOOS}_2024-06-16@20240616.csv"
    ruim.write_bytes(b"A;B;C\r\n1;2;3\r\n")
    resultado = converter.convert(entrada, tmp_path / "lake", datasets=[VOOS])
    assert len(resultado.errors) == 1
    assert "2024-06-16" in resultado.errors[0]
    assert "deveria ser o aviso" in resultado.errors[0]
    # o mês bom segue: 2026-06 foi convertido
    assert (tmp_path / "lake" / "anac" / VOOS / "ano=2026" / "mes=06").is_dir()
    assert not (tmp_path / "lake" / "anac" / VOOS / "ano=2024").exists()


def test_um_ano_ruim_do_resumo_e_erro_dele_e_os_demais_seguem(tmp_path: Path) -> None:
    entrada = _bruto(tmp_path)
    (entrada / RESUMO / f"{RESUMO}_2019@20261112.csv").write_bytes(b"A;B\r\n1;2\r\n")
    resultado = converter.convert(entrada, tmp_path / "lake", datasets=[RESUMO])
    assert len(resultado.errors) == 1 and resultado.converted == 1


def test_inventario_cobre_os_brutos_novos(tmp_path: Path) -> None:
    entrada = _bruto(tmp_path)
    itens = converter.inventory(entrada)
    por_dataset: dict[str, int] = {}
    for item in itens:
        assert item.skip_reason is None, item
        por_dataset[str(item.dataset)] = por_dataset.get(str(item.dataset), 0) + 1
    assert por_dataset == {RESUMO: 2, BASICA: 2, COMBINADA: 2, VOOS: 4}


# --- validação estrita dos leitores -------------------------------------------


def _arquivo(tmp_path: Path, conteudo: bytes, nome: str = "x.csv") -> Path:
    caminho = tmp_path / nome
    caminho.write_bytes(conteudo)
    return caminho


def _resumo(tmp_path: Path, conteudo: bytes, ano: int = 2019) -> pl.DataFrame:
    return ler_resumo_anual(_arquivo(tmp_path, conteudo), ano, spec_for(RESUMO))


def _voos(tmp_path: Path, conteudo: bytes) -> pl.DataFrame:
    return ler_voos_frequencias(
        _arquivo(tmp_path, conteudo), dt.date(2024, 6, 15), spec_for(VOOS)
    )


def _micro(
    tmp_path: Path, conteudo: bytes, grupo: str = BASICA, ano: int = 2019, mes: int = 1
) -> pl.DataFrame:
    return ler_microdados(
        _arquivo(tmp_path, conteudo, "x.txt"),
        grupo,
        ano,
        mes,
        spec_for(grupo),
        nome="x.zip",
    )


def _trocar(conteudo: bytes, de: bytes, para: bytes) -> bytes:
    assert de in conteudo
    return conteudo.replace(de, para, 1)


def test_resumo_sintetico_le_e_confere_o_periodo(tmp_path: Path) -> None:
    frame = _resumo(tmp_path, csv_resumo_anual(2019, 4))
    assert frame.height == 4 and frame["MÊS"].to_list() == ["1"] * 4
    assert "ANO" not in frame.columns  # a partição está no caminho
    with pytest.raises(ContractError, match="ANO diferente de 2020"):
        _resumo(tmp_path, csv_resumo_anual(2019), ano=2020)


@pytest.mark.parametrize(
    ("de", "para", "coluna"),
    [
        (b"1000", b"12,5", "quantidade_passageiros_pagos"),
        (b"1000", b"abc", "quantidade_passageiros_pagos"),
        (b"1000", b"99999999999999999999", "quantidade_passageiros_pagos"),
        (b";1,5;", b";1,5.5;", "horas_voadas"),
    ],
)
def test_resumo_valor_fora_do_formato_recusa_o_arquivo(
    tmp_path: Path, de: bytes, para: bytes, coluna: str
) -> None:
    frame = _resumo(tmp_path, _trocar(csv_resumo_anual(2019), de, para))
    with pytest.raises(TiposError, match=coluna):
        lake.conformar(RESUMO, frame, ["ano"])


def test_resumo_mes_fora_do_intervalo(tmp_path: Path) -> None:
    base = csv_resumo_anual(2019, 2)
    with pytest.raises(ContractError, match="MÊS fora do intervalo"):
        _resumo(tmp_path, base.replace(b";1;", b";13;"))


def test_resumo_cabecalho_novo_e_recusado_com_o_que_mudou(tmp_path: Path) -> None:
    ruim = _trocar(csv_resumo_anual(2019), b"ASK;", b"ASK2;")
    with pytest.raises(ContractError, match="faltam .*ASK.*sobram .*ASK2"):
        _resumo(tmp_path, ruim)


def test_microdados_sintetico_confere_periodo_e_tipos(tmp_path: Path) -> None:
    ok = _micro(tmp_path, txt_microdados(BASICA, 2019, 1, 3))
    assert ok.height == 3 and ok["nr_mes_referencia"].to_list() == ["1", "1", "1"]
    with pytest.raises(ContractError, match="nr_mes_referencia diferente de 2"):
        _micro(tmp_path, txt_microdados(BASICA, 2019, 1), mes=2)
    with pytest.raises(ContractError, match="nr_ano_referencia diferente de 2020"):
        _micro(tmp_path, txt_microdados(BASICA, 2019, 1), ano=2020)
    com_nulo = txt_microdados(BASICA, 2019, 1, nr_ano_referencia="")
    with pytest.raises(ContractError, match="nr_ano_referencia diferente"):
        _micro(tmp_path, com_nulo)


@pytest.mark.parametrize(
    ("campos", "coluna"),
    [
        ({"dt_referencia": "2019-13-45"}, "data_voo"),
        ({"dt_referencia": "15/01/2019"}, "data_voo"),
        ({"hr_partida_real": "25:99:00"}, "hora_partida_real"),
        ({"dt_sistema": "ontem"}, "data_hora_sistema"),
        ({"nr_etapa": "3000000000"}, "numero_etapa"),
        ({"nr_horas_voadas": "1,5,2"}, "horas_voadas"),
        ({"nr_horas_voadas": "NaN"}, "horas_voadas"),
    ],
)
def test_microdados_valor_fora_do_formato_recusa_o_arquivo(
    tmp_path: Path, campos: dict[str, str], coluna: str
) -> None:
    frame = _micro(tmp_path, txt_microdados(BASICA, 2019, 1, 3, **campos))
    with pytest.raises(TiposError, match=coluna):
        lake.conformar(BASICA, frame, ["ano", "mes"])


def test_microdados_cabecalho_de_outra_tabela_e_recusado(tmp_path: Path) -> None:
    combinada = txt_microdados(COMBINADA, 2019, 1)
    with pytest.raises(ContractError, match=f"nunca publicou para {BASICA}"):
        _micro(tmp_path, combinada, grupo=BASICA)


def test_microdados_infinito_e_decimais_dos_dois_tipos(tmp_path: Path) -> None:
    frame = _micro(
        tmp_path,
        txt_microdados(BASICA, 2019, 1, 2, nr_velocidade_media="Inf", nr_ask="3,25"),
    )
    tipado = lake.conformar(BASICA, frame, ["ano", "mes"]).data
    assert tipado["velocidade_media_kmh"].to_list() == [None, None]  # `Inf`
    assert tipado["assentos_quilometro_oferecidos"].to_list() == [3.25, 3.25]


def test_microdados_zip_sem_txt_ou_com_dois_e_erro_do_arquivo(tmp_path: Path) -> None:
    dois = tmp_path / "dois.zip"
    with zipfile.ZipFile(dois, "w") as zf:
        zf.writestr("a.txt", b"x")
        zf.writestr("b.txt", b"y")
    with pytest.raises(ContractError, match="um só .txt"):
        with leitura_datasas.txt_do_zip(dois):
            pass
    csv = tmp_path / "csv.zip"
    with zipfile.ZipFile(csv, "w") as zf:
        zf.writestr("a.csv", b"x")
    with pytest.raises(ContractError, match="um só .txt"):
        with leitura_datasas.txt_do_zip(csv):
            pass
    quebrado = tmp_path / "quebrado.zip"
    quebrado.write_bytes(b"PK nao e zip")
    with pytest.raises(ContractError, match="ZIP ilegível"):
        with leitura_datasas.txt_do_zip(quebrado):
            pass


def test_voos_sintetico_com_e_sem_bom(tmp_path: Path) -> None:
    for bom in (True, False):
        frame = _voos(tmp_path, csv_voos_frequencias(dt.date(2024, 6, 15), 3, bom=bom))
        assert frame.height == 3
        assert frame["dt_arquivo"].unique().to_list() == [dt.date(2024, 6, 15)]


def test_voos_sem_o_aviso_de_fuso_e_recusado(tmp_path: Path) -> None:
    for bom in (True, False):
        with pytest.raises(ContractError, match="deveria ser o aviso"):
            _voos(
                tmp_path,
                csv_voos_frequencias(dt.date(2024, 6, 15), 3, preambulo=False, bom=bom),
            )


def test_voos_chave_repetida_no_dia_e_erro_com_contagem_e_exemplo(
    tmp_path: Path,
) -> None:
    base = csv_voos_frequencias(dt.date(2024, 6, 15), 4)
    linhas = base.split(b"\r\n")
    linhas[4] = linhas[3]  # a 3ª linha de dados repete a 2ª
    with pytest.raises(ContractError, match=r"chave .* se repete em 2 linha\(s\)"):
        _voos(tmp_path, b"\r\n".join(linhas))
    # a mesma frequência em etapas diferentes não é repetição
    ok = csv_voos_frequencias(dt.date(2024, 6, 15), 3, nr_etapa="2")
    assert _voos(tmp_path, ok).height == 3


def test_voos_aviso_de_fuso_diferente_e_recusado(tmp_path: Path) -> None:
    ruim = csv_voos_frequencias(dt.date(2024, 6, 15)).replace(b"em UTC", b"em BRT")
    with pytest.raises(ContractError, match="deveria ser o aviso"):
        _voos(tmp_path, ruim)


@pytest.mark.parametrize(
    ("campos", "coluna"),
    [
        ({"seg": "x"}, "opera_segunda_feira"),
        ({"dt_registro": "2026-02-12 14:30:10"}, "data_hora_registro"),
        ({"dt_inicio_operacao": "31/12/2024"}, "data_inicio_operacao"),
        ({"hr_partida": "24:61"}, "hora_partida"),
        ({"nr_assentos": "1,5"}, "quantidade_assentos"),
    ],
)
def test_voos_valor_fora_do_formato_recusa_o_dia(
    tmp_path: Path, campos: dict[str, str], coluna: str
) -> None:
    frame = _voos(tmp_path, csv_voos_frequencias(dt.date(2024, 6, 15), 3, **campos))
    with pytest.raises(TiposError, match=coluna):
        lake.conformar(VOOS, frame, ["ano", "mes"])


def test_todos_os_datasets_gravam_a_mesma_versao_do_conversor() -> None:
    """Os datasets em grupo gravam a versão do contrato e a do conversor no rodapé."""
    for grupo in ("atrasos-cancelamentos", *NOVOS):
        assert lake._versoes(grupo) == {
            "contract_version": lake.contrato(grupo).version,
            "converter_version": lake.CONVERTER_VERSION,
        }
    assert lake.CONVERTER_VERSION == "2"
