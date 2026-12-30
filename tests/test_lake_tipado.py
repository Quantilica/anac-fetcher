"""Parquet tipado do lake: contratos de colunas empacotados e conversão por eles."""

from __future__ import annotations

import datetime as dt
import json
import re
from importlib import resources
from pathlib import Path

import pytest

pytest.importorskip("quantilica.analytics.lake")
pytest.importorskip("duckdb")

import polars as pl  # noqa: E402
import pyarrow.parquet as pq  # noqa: E402
from quantilica.analytics.lake import check_dataset  # noqa: E402
from quantilica.analytics.lake_nomes import (  # noqa: E402
    tipo_logico_de_arrow,
    tipos_logicos_esperados,
    verificar_nome,
)
from quantilica.analytics.schema import DataContract  # noqa: E402

from anac_fetcher.lake import (  # noqa: E402
    SOURCE_ID,
    VARIANTES_DECLARADAS,
    contrato,
    converter,
)
from anac_fetcher.preparo import TEXTO_ORIGINAL  # noqa: E402
from anac_fetcher.storage import _GROUP_DIRS  # noqa: E402

DATASETS = converter.datasets()
NOME = re.compile(r"^[a-z][a-z0-9_]*$")
# Contratos que subiram de versão; os demais seguem em 2.
VERSAO_DO_CONTRATO = {
    "empresas-aereas": 4,
    "rab": 5,
    "rab-atual": 5,
    "aero-caracteristicas": 4,
    "aero-excluidos": 3,
    "aero-heliponto-privado": 3,
    "aero-helipontos-publicos": 3,
    "aero-lista-privados": 3,
    "aero-lista-publicos": 3,
    "recomendacoes-seguranca": 3,
}


def _pasta_de_contratos() -> list[str]:
    pasta = resources.files("anac_fetcher") / "contratos"
    return sorted(
        p.name.removesuffix(".columns.toml")
        for p in pasta.iterdir()
        if p.name.endswith(".columns.toml")
    )


def test_um_contrato_por_dataset_e_nenhum_orfao() -> None:
    assert _pasta_de_contratos() == sorted(DATASETS)


@pytest.mark.parametrize("dataset_id", [*DATASETS, *sorted(VARIANTES_DECLARADAS)])
def test_contrato_empacotado_valido_e_com_descricao(dataset_id: str) -> None:
    c = contrato(dataset_id)
    assert isinstance(c, DataContract)
    assert c.dataset_id == dataset_id
    assert c.conformado and c.version == VERSAO_DO_CONTRATO.get(dataset_id, 2)
    assert c.colunas_extras == "erro"
    c.check_definition()
    for f in c.fields:
        assert NOME.match(f.name) and len(f.name) <= 63
        assert f.description and f.description.endswith("."), (dataset_id, f.name)
        assert f.source_names, (dataset_id, f.name)
        assert not [p for p in verificar_nome(f.name) if p.erro], f.name
        esperados = tipos_logicos_esperados(f.name)
        logico = (f.tipo or "").split("(")[0].replace("timestamp_utc", "timestamp")
        assert esperados is None or logico in esperados, (dataset_id, f.name, f.tipo)
        if f.tipo in ("int32", "int64", "float64") or (f.tipo or "").startswith(
            "decimal"
        ):
            # a coordenada em graus, minutos e segundos não tem separador declarado
            unidade_ok = (
                f.tipo in ("int32", "int64")
                or f.separador_decimal
                or f.formato in ("dms_lat", "dms_lon")
            )
            assert unidade_ok, (dataset_id, f.name, "falta separador_decimal")


@pytest.mark.parametrize("variante", sorted(VARIANTES_DECLARADAS))
def test_variante_usa_as_colunas_do_dataset_base_com_o_proprio_id(
    variante: str,
) -> None:
    base = variante.removesuffix("-atual")
    assert [f.name for f in contrato(variante).fields] == [
        f.name for f in contrato(base).fields
    ]
    assert contrato(variante).dataset_id == variante


# --- conversão sintética, um arquivo por dataset ------------------------------


def _valor(f) -> str:
    """Um valor válido para a coluna, pelo tipo e pelo formato do contrato."""
    sep = f.separador_decimal
    if f.tipo == "string":
        return "texto"
    if f.tipo in ("int32", "int64"):
        return "1"
    if f.tipo == "float64" and f.formato == "dms_lat":
        return "23°26'09\"S"
    if f.tipo == "float64" and f.formato == "dms_lon":
        return "046°28'22\"W"
    if f.tipo == "float64" or f.tipo.startswith("decimal"):
        return "1,5" if sep == "," else "1.5"
    if f.tipo == "bool":
        return f.verdadeiro[0]
    formato = f.formato if isinstance(f.formato, str) else f.formato[0]
    if f.tipo == "date":
        if formato == "ymd_zero":
            return "2026-12-31 00:00:00."
        if formato == "ddmmaaaa":
            return "31122026"
        return "31/12/2026" if formato.startswith("dmy") else "2026-12-31"
    if f.tipo in ("timestamp", "timestamp_utc"):
        return (
            "31/12/2026 10:00:00"
            if formato.startswith("dmy")
            else (
                "2026-12-31T10:00:00Z"
                if f.tipo == "timestamp_utc"
                else "2026-12-31 10:00:00"
            )
        )
    if f.tipo == "time":
        return "10:30" if formato == "hm" else "10:30:00"
    raise AssertionError(f.tipo)


def _do_arquivo(c: DataContract) -> list:
    """As colunas que o arquivo da fonte traz: sem as cópias de texto original.

    A coluna irmã de texto original (``texto_data_venda``...) não existe no arquivo: o
    conversor a copia da coluna de data (``preparo.preservar_texto_original``).
    """
    return [f for f in c.fields if f.nome_na_fonte[0] not in TEXTO_ORIGINAL]


def _csv(dataset_id: str) -> str:
    c = contrato(dataset_id)
    cabecalho = [
        {"Latitude (graus, minutos e segundos)": "Latitude"}.get(
            f.nome_na_fonte[0],
            {"Longitude (graus, minutos e segundos)": "Longitude"}.get(
                f.nome_na_fonte[0], f.nome_na_fonte[0]
            ),
        )
        for f in _do_arquivo(c)
    ]
    linha = [_valor(f) for f in _do_arquivo(c)]
    return ";".join(cabecalho) + "\n" + ";".join(linha) + "\n"


# Nome do bruto, por dataset, para os que seguem a convenção geral. Os outros
# (JSON, ZIP, aviso de fuso, colunas de período) têm provas próprias.
_PROPRIOS = {
    "empresas-aereas",
    "dados-estatisticos-microdados-basica",
    "dados-estatisticos-microdados-combinada",
    "registro-servicos-aereos-frequencias",
    "tarifas-aereas-domesticas",
    "tarifas-aereas-internacionais",
}
_MENSAIS = {"vra", "rab", "drones", "movimentacao-aeroportuaria"}


def _nome_do_bruto(dataset_id: str) -> str:
    if dataset_id == "atrasos-cancelamentos":
        return f"{dataset_id}_2026-05_anexo-i@20261201.csv"
    if dataset_id in _MENSAIS:
        return f"{dataset_id}_2026-05@20261201.csv"
    return f"{dataset_id}@20261201.csv"


@pytest.mark.parametrize("dataset_id", [d for d in DATASETS if d not in _PROPRIOS])
def test_converte_um_arquivo_sintetico_com_os_tipos_do_contrato(
    dataset_id: str, tmp_path: Path
) -> None:
    pasta = tmp_path / "raw" / _GROUP_DIRS[dataset_id]
    pasta.mkdir(parents=True)
    texto = _csv(dataset_id)
    (pasta / _nome_do_bruto(dataset_id)).write_text(texto, encoding="utf-8")
    lake = tmp_path / "lake"
    resultado = converter.convert(tmp_path / "raw", lake, datasets=[dataset_id])
    assert resultado.errors == [], resultado.errors
    pasta_lake = lake / SOURCE_ID / dataset_id
    assert check_dataset(pasta_lake) == []
    (arquivo,) = pasta_lake.rglob("*.parquet")
    esquema = pq.read_schema(arquivo)
    c = contrato(dataset_id)
    particoes = (
        {"ano", "mes"} if dataset_id in _MENSAIS | {"atrasos-cancelamentos"} else set()
    )
    esperadas = [f.name for f in c.fields if f.name not in particoes]
    assert [n for n in esquema.names if n != "_origem"] == esperadas
    for f in c.fields:
        if f.name in particoes:
            continue
        tipo = str(esquema.field(f.name).type)
        assert "large_string" not in tipo and tipo != "null", (f.name, tipo)
        assert tipo_logico_de_arrow(tipo) == f.tipo.split("(")[0].replace(
            "timestamp_utc", "timestamp"
        ), (f.name, tipo, f.tipo)
    meta = {k.decode(): v.decode() for k, v in (esquema.metadata or {}).items()}
    assert meta["quantilica.schema_version"] == "2"
    assert meta["quantilica.contract.id"] == dataset_id
    if dataset_id == "atrasos-cancelamentos":  # grupo: a versão fica em cada membro
        membros = json.loads(meta["quantilica.members"])
        assert {m["contract_version"] for m in membros.values()} == {
            VERSAO_DO_CONTRATO.get(dataset_id, 2)
        }
    else:
        assert meta["quantilica.contract.version"] == str(
            VERSAO_DO_CONTRATO.get(dataset_id, 2)
        )
    # segunda rodada: em dia, sem reconverter
    assert (
        converter.convert(tmp_path / "raw", lake, datasets=[dataset_id]).converted == 0
    )


def test_coluna_nova_na_fonte_falha_com_o_nome_da_coluna(tmp_path: Path) -> None:
    pasta = tmp_path / "raw" / _GROUP_DIRS["aero-patio"]
    pasta.mkdir(parents=True)
    texto = _csv("aero-patio").replace("\n", ";COLUNA NOVA\n", 1)
    texto = texto.replace("texto\n", "texto;1\n")
    (pasta / "aero-patio@20261201.csv").write_text(texto, encoding="utf-8")
    resultado = converter.convert(tmp_path / "raw", tmp_path / "lake")
    assert len(resultado.errors) == 1
    assert "COLUNA NOVA" in resultado.errors[0]
    assert not list((tmp_path / "lake").rglob("*.parquet"))


def test_valor_fora_do_tipo_acima_do_limite_derruba_o_arquivo(tmp_path: Path) -> None:
    pasta = tmp_path / "raw" / _GROUP_DIRS["aero-seguranca"]
    pasta.mkdir(parents=True)
    texto = _csv("aero-seguranca").replace("31/12/2026", "31/02/2026")
    (pasta / "aero-seguranca@20261201.csv").write_text(texto, encoding="utf-8")
    resultado = converter.convert(tmp_path / "raw", tmp_path / "lake")
    assert len(resultado.errors) == 1
    assert "data_publicacao" in resultado.errors[0]


def test_falha_de_cast_abaixo_do_limite_vira_nulo_e_entra_no_rodape(
    tmp_path: Path,
) -> None:
    pasta = tmp_path / "raw" / _GROUP_DIRS["rab"]
    pasta.mkdir(parents=True)
    linhas = ["MARCA;NR_PMD"] + ["PPABC;1000"] * 40 + ["PPABD;318 KG"]
    (pasta / "rab_2026-05@20261201.csv").write_text("\n".join(linhas) + "\n")
    resultado = converter.convert(tmp_path / "raw", tmp_path / "lake")
    assert resultado.errors == []
    (arquivo,) = (tmp_path / "lake" / SOURCE_ID / "rab").rglob("*.parquet")
    meta = pq.read_schema(arquivo).metadata
    assert b"peso_maximo_decolagem_kg" in meta[b"quantilica.cast_nulls"]
    frame = pl.read_parquet(arquivo, hive_partitioning=False)
    assert frame["peso_maximo_decolagem_kg"].null_count() == 1


def test_ponto_de_milhar_do_peso_do_rab_nao_vira_decimal(tmp_path: Path) -> None:
    pasta = tmp_path / "raw" / _GROUP_DIRS["rab"]
    pasta.mkdir(parents=True)
    valores = [
        "2.850", "6.050", "19.449", "1.234.567", "5670", "1,5", "816,40",
        "1967.5", "0.25", "null", " 3.995 ", "1.043,",
    ]  # fmt: skip
    linhas = ["MARCA;NR_PMD"] + [f"PP{i:03d};{v}" for i, v in enumerate(valores)]
    linhas += [f"PQ{i:03d};1000" for i in range(300)]  # a falha fica abaixo de 5%
    (pasta / "rab_2026-05@20261201.csv").write_text("\n".join(linhas) + "\n")
    resultado = converter.convert(tmp_path / "raw", tmp_path / "lake")
    assert resultado.errors == []
    (arquivo,) = (tmp_path / "lake" / SOURCE_ID / "rab").rglob("*.parquet")
    frame = pl.read_parquet(arquivo, hive_partitioning=False)
    peso = dict(
        zip(frame["marca_aeronave"], frame["peso_maximo_decolagem_kg"], strict=True)
    )
    assert [peso[f"PP{i:03d}"] for i in range(len(valores))] == [
        2850.0, 6050.0, 19449.0, 1234567.0, 5670.0, 1.5, 816.4,
        1967.5, 0.25, None, 3995.0, None,
    ]  # fmt: skip
    meta = pq.read_schema(arquivo).metadata
    assert json.loads(meta[b"quantilica.cast_nulls"]) == {"peso_maximo_decolagem_kg": 1}


def test_drones_mantem_o_decimal_com_tres_casas(tmp_path: Path) -> None:
    # nos drones a fonte mistura gramas e quilos: `0.249` é 0,249 kg, não 249
    from anac_fetcher.preparo import corrigir_milhar_pmd

    frame = pl.DataFrame({"PESO_MAXIMO_DECOLAGEM_KG": ["0.249", "2.850"]})
    assert corrigir_milhar_pmd("drones", frame).equals(frame)
    assert corrigir_milhar_pmd("drones-atual", frame).equals(frame)


def test_corrigir_milhar_pmd_so_no_padrao_exato() -> None:
    from anac_fetcher.preparo import corrigir_milhar_pmd

    entrada = [
        "2.850",
        "19.449",
        "1.234.567",
        "1.2345",
        ".850",
        "2.85",
        "1.043,",
        "x.850",
        "5670",
    ]
    frame = pl.DataFrame({"nr_pmd": entrada, "outra": entrada})
    saida = corrigir_milhar_pmd("rab-atual", frame)
    assert saida["nr_pmd"].to_list() == [
        "2850", "19449", "1234567", "1.2345", ".850", "2.85", "1.043,", "x.850", "5670",
    ]  # fmt: skip
    assert saida["outra"].to_list() == entrada  # só a coluna do peso
    # coluna ausente ou já tipada: nada a fazer
    numerico = pl.DataFrame({"NR_PMD": [2.85]})
    assert corrigir_milhar_pmd("rab", numerico).equals(numerico)


def test_dms_e_coordenada_decimal_sao_colunas_distintas(tmp_path: Path) -> None:
    pasta = tmp_path / "raw" / _GROUP_DIRS["aero-lista-publicos"]
    pasta.mkdir(parents=True)
    (pasta / "aero-lista-publicos@20261201.csv").write_text(
        "Código OACI;CIAD;LATGEOPOINT;LONGEOPOINT;Latitude;Longitude\n"
        "SBGR;SP0001;-23.43;-46.47;23°26'09\"S;046°28'22\"W\n",
        encoding="utf-8",
    )
    resultado = converter.convert(tmp_path / "raw", tmp_path / "lake")
    assert resultado.errors == []
    (arquivo,) = (tmp_path / "lake" / SOURCE_ID / "aero-lista-publicos").rglob(
        "*.parquet"
    )
    linha = pl.read_parquet(arquivo).row(0, named=True)
    assert linha["latitude"] == -23.43 and linha["longitude"] == -46.47
    # a mesma posição lida do texto em graus, minutos e segundos (WGS84)
    assert linha["latitude_dms"] == pytest.approx(-(23 + 26 / 60 + 9 / 3600), abs=1e-12)
    assert linha["longitude_dms"] == pytest.approx(
        -(46 + 28 / 60 + 22 / 3600), abs=1e-12
    )
    assert pl.read_parquet(arquivo).schema["latitude_dms"] == pl.Float64


def _csv_com(dataset_id: str, linhas: list[dict[str, str]]) -> str:
    """CSV sintético do dataset: valores válidos, trocados pelos de ``linhas``."""
    c = contrato(dataset_id)
    cabecalho = [
        "Latitude"
        if f.nome_na_fonte[0] == "Latitude (graus, minutos e segundos)"
        else "Longitude"
        if f.nome_na_fonte[0] == "Longitude (graus, minutos e segundos)"
        else f.nome_na_fonte[0]
        for f in _do_arquivo(c)
    ]
    saida = [";".join(cabecalho)]
    for troca in linhas:
        saida.append(";".join(troca.get(f.name, _valor(f)) for f in _do_arquivo(c)))
    return "\n".join(saida) + "\n"


def _converte(
    tmp_path: Path, dataset_id: str, nome: str, texto: str
) -> tuple[pl.DataFrame, list[str], Path]:
    pasta = tmp_path / "raw" / _GROUP_DIRS[dataset_id]
    pasta.mkdir(parents=True)
    (pasta / nome).write_text(texto, encoding="utf-8")
    resultado = converter.convert(tmp_path / "raw", tmp_path / "lake")
    arquivos = list((tmp_path / "lake" / SOURCE_ID / dataset_id).rglob("*.parquet"))
    quadro = pl.read_parquet(arquivos[0]) if arquivos else pl.DataFrame()
    return quadro, resultado.errors, arquivos[0] if arquivos else tmp_path


def test_coordenada_so_em_graus_minutos_e_segundos_vira_latitude_e_longitude(
    tmp_path: Path,
) -> None:
    linhas = [
        {"latitude": "10°27'53S\"", "longitude": "050°31'07W\""},  # hemisfério depois
        {"latitude": "23°32'51\"S", "longitude": "046°38'20\"E"},  # leste: positivo
        {"latitude": "", "longitude": ""},  # sem coordenada: nulo
    ]
    quadro, erros, _ = _converte(
        tmp_path,
        "aero-excluidos",
        "aero-excluidos@20261201.csv",
        _csv_com("aero-excluidos", linhas),
    )
    assert erros == []
    assert quadro.schema["latitude"] == pl.Float64
    assert quadro.schema["longitude"] == pl.Float64
    assert "latitude_dms" not in quadro.columns
    lat, lon = quadro["latitude"].to_list(), quadro["longitude"].to_list()
    assert lat[0] == pytest.approx(-(10 + 27 / 60 + 53 / 3600), abs=1e-12)
    assert lon[0] == pytest.approx(-(50 + 31 / 60 + 7 / 3600), abs=1e-12)
    assert lat[1] == pytest.approx(-23.5475, abs=1e-12)
    assert lon[1] == pytest.approx(46 + 38 / 60 + 20 / 3600, abs=1e-12)
    assert lat[2] is None and lon[2] is None


def test_coordenada_sem_hemisferio_derruba_o_arquivo(tmp_path: Path) -> None:
    quadro, erros, _ = _converte(
        tmp_path,
        "aero-excluidos",
        "aero-excluidos@20261201.csv",
        _csv_com("aero-excluidos", [{"latitude": "23°32'51\""}]),
    )
    assert quadro.is_empty()
    assert erros and "latitude" in erros[0] and "dms_lat" in erros[0]


#: as 12 colunas em graus, minutos e segundos: (dataset, coluna) -> formato
COLUNAS_DMS = {
    ("aero-caracteristicas", "latitude"): "dms_lat",
    ("aero-caracteristicas", "longitude"): "dms_lon",
    ("aero-excluidos", "latitude"): "dms_lat",
    ("aero-excluidos", "longitude"): "dms_lon",
    ("aero-helipontos-publicos", "latitude"): "dms_lat",
    ("aero-helipontos-publicos", "longitude"): "dms_lon",
    ("aero-lista-publicos", "latitude_dms"): "dms_lat",
    ("aero-lista-publicos", "longitude_dms"): "dms_lon",
    ("aero-lista-privados", "latitude_dms"): "dms_lat",
    ("aero-lista-privados", "longitude_dms"): "dms_lon",
    ("aero-heliponto-privado", "latitude_dms"): "dms_lat",
    ("aero-heliponto-privado", "longitude_dms"): "dms_lon",
}


@pytest.mark.parametrize(("dataset_id", "coluna"), sorted(COLUNAS_DMS))
def test_colunas_dms_sao_float64_com_o_formato_do_hemisferio(
    dataset_id: str, coluna: str
) -> None:
    campo = {f.name: f for f in contrato(dataset_id).fields}[coluna]
    assert campo.tipo == "float64"
    assert campo.formato == COLUNAS_DMS[(dataset_id, coluna)]
    # o formato combina com o nome: latitude em dms_lat, longitude em dms_lon
    assert ("lat" in coluna) == (campo.formato == "dms_lat")


def test_so_as_colunas_dms_da_tabela_usam_formato_dms() -> None:
    usam = {
        (d, f.name)
        for d in DATASETS
        for f in contrato(d).fields
        if f.formato in ("dms_lat", "dms_lon")
    }
    assert usam == set(COLUNAS_DMS)


@pytest.mark.parametrize("dataset_id", sorted({d for d, _ in COLUNAS_DMS}))
def test_hemisferio_define_o_sinal_da_coordenada_em_cada_dataset(
    tmp_path: Path, dataset_id: str
) -> None:
    lat = next(c for d, c in COLUNAS_DMS if d == dataset_id and c.startswith("lat"))
    lon = next(c for d, c in COLUNAS_DMS if d == dataset_id and c.startswith("lon"))
    linhas = [
        {lat: "23°26'09\"S", lon: "046°28'22\"W"},  # sul e oeste: negativos
        {lat: "10°27'53\"N", lon: "050°31'07\"E"},  # norte e leste: positivos
    ]
    quadro, erros, _ = _converte(
        tmp_path, dataset_id, f"{dataset_id}@20261201.csv", _csv_com(dataset_id, linhas)
    )
    assert erros == []
    assert quadro[lat].to_list() == pytest.approx(
        [-(23 + 26 / 60 + 9 / 3600), 10 + 27 / 60 + 53 / 3600], abs=1e-12
    )
    assert quadro[lon].to_list() == pytest.approx(
        [-(46 + 28 / 60 + 22 / 3600), 50 + 31 / 60 + 7 / 3600], abs=1e-12
    )


def test_marcador_de_posicao_desconhecida_vira_nulo_e_nao_ilha_nula(
    tmp_path: Path,
) -> None:
    """``00°00'00,0"S`` e ``000°00'00,0"W`` (GO0223, MG0369) não são a posição 0,0."""
    linhas = [
        {"latitude": "00°00'00,0\"S", "longitude": "000°00'00,0\"W"},
        {"latitude": "00°00'09,0\"N", "longitude": "051°04'59,0\"W"},  # AP0020: real
    ]
    quadro, erros, _ = _converte(
        tmp_path,
        "aero-caracteristicas",
        "aero-caracteristicas@20261201.csv",
        _csv_com("aero-caracteristicas", linhas),
    )
    assert erros == []
    assert quadro["latitude"].to_list() == [None, pytest.approx(9 / 3600, abs=1e-12)]
    assert quadro["longitude"].to_list() == [
        None,
        pytest.approx(-(51 + 4 / 60 + 59 / 3600)),
    ]


def test_marcador_de_posicao_desconhecida_so_em_aero_caracteristicas() -> None:
    campos = {f.name: f for f in contrato("aero-caracteristicas").fields}
    assert campos["latitude"].sentinelas == ("00°00'00,0\"S",)
    assert campos["longitude"].sentinelas == ("000°00'00,0\"W",)
    assert "00°00'00,0" in campos["latitude"].description
    # nos outros cinco datasets de coordenada em graus, minutos e segundos o bruto
    # (todos os CSV conferidos) não traz o marcador
    for dataset_id in DATASETS:
        if dataset_id == "aero-caracteristicas":
            continue
        for campo in contrato(dataset_id).fields:
            if campo.formato in ("dms_lat", "dms_lon"):
                assert campo.sentinelas == (), (dataset_id, campo.name)


def test_medidas_com_sufixo_m_viram_numero_e_m_sozinho_vira_nulo(
    tmp_path: Path,
) -> None:
    linhas = [
        {
            "altitude_m": "5 m",
            "comprimento_pista_1_m": "1000 m",
            "largura_pista_1_m": "18,5 m",
        },
        {
            "altitude_m": "1030,8 m",
            "comprimento_pista_1_m": "m",
            "largura_pista_1_m": "m",
        },
        {"altitude_m": "m"},
    ]
    quadro, erros, _ = _converte(
        tmp_path,
        "aero-caracteristicas",
        "aero-caracteristicas@20261201.csv",
        _csv_com("aero-caracteristicas", linhas),
    )
    assert erros == []
    assert quadro.schema["altitude_m"] == pl.Float64
    assert quadro["altitude_m"].to_list() == [5.0, 1030.8, None]
    assert quadro["comprimento_pista_1_m"].to_list()[:2] == [1000.0, None]
    assert quadro["largura_pista_1_m"].to_list()[:2] == [18.5, None]
    # a coordenada decimal sai do texto em graus, minutos e segundos
    assert quadro["latitude"][0] == pytest.approx(-(23 + 26 / 60 + 9 / 3600))


def test_data_com_hora_zero_e_ponto_final_das_recomendacoes_vira_date(
    tmp_path: Path,
) -> None:
    linhas = [
        {
            "data_ocorrencia": "2024-06-14 00:00:00.",
            "data_resposta": "",
            "data_prazo_resposta": "1989-11-28 00:00:00.",
        },
    ]
    quadro, erros, arquivo = _converte(
        tmp_path,
        "recomendacoes-seguranca",
        "recomendacoes-seguranca@20261201.csv",
        _csv_com("recomendacoes-seguranca", linhas),
    )
    assert erros == []
    assert quadro.schema["data_ocorrencia"] == pl.Date
    assert quadro["data_ocorrencia"].to_list() == [dt.date(2024, 6, 14)]
    assert quadro["data_prazo_resposta"].to_list() == [dt.date(1989, 11, 28)]
    assert quadro["data_resposta"].to_list() == [None]
    assert "texto_data_ocorrencia" not in quadro.columns


def test_hora_diferente_de_zero_na_data_das_recomendacoes_e_falha(
    tmp_path: Path,
) -> None:
    quadro, erros, _ = _converte(
        tmp_path,
        "recomendacoes-seguranca",
        "recomendacoes-seguranca@20261201.csv",
        _csv_com(
            "recomendacoes-seguranca", [{"data_ocorrencia": "2024-06-14 10:30:00."}]
        ),
    )
    assert quadro.is_empty()
    assert erros and "data_ocorrencia" in erros[0]


def test_numero_de_motores_do_rab_e_inteiro_e_null_e_ausente(tmp_path: Path) -> None:
    quadro, erros, _ = _converte(
        tmp_path,
        "rab",
        "rab_2026-05@20261201.csv",
        _csv_com("rab", [{"numero_motores": "2"}, {"numero_motores": "null"}]),
    )
    assert erros == []
    assert quadro.schema["numero_motores"] == pl.Int32
    assert quadro["numero_motores"].to_list() == [2, None]


def test_json_de_empresas_com_instantes_em_utc(tmp_path: Path) -> None:
    pasta = tmp_path / "raw" / _GROUP_DIRS["empresas-aereas"]
    pasta.mkdir(parents=True)
    registro = (
        '{"id_empresa_aerea":1001014,"icao":"","iata":"","cnpj":"11.478.447/0001-97",'
        '"razao_social":"X","Data":"2023-11-09T03:00:00Z","validade_operacional":null,'
        '"data_decisao_operacional":"2023-11-09T03:00:00Z"}'
    )
    (pasta / "empresas-aereas-nacionais-json@20261201.json").write_text(registro + "\n")
    resultado = converter.convert(tmp_path / "raw", tmp_path / "lake")
    assert resultado.errors == []
    (arquivo,) = (tmp_path / "lake" / SOURCE_ID / "empresas-aereas").rglob("*.parquet")
    schema = pq.read_schema(arquivo)
    assert str(schema.field("data_hora_referencia").type) == "timestamp[us, tz=UTC]"
    frame = pl.read_parquet(arquivo)
    assert frame["id_empresa_aerea"].to_list() == ["1001014"]
    assert frame["codigo_icao_empresa"].null_count() == 1  # o vazio vira nulo


def _empresas_json(tmp_path: Path, registros: list[str]) -> Path:
    pasta = tmp_path / "raw" / _GROUP_DIRS["empresas-aereas"]
    pasta.mkdir(parents=True)
    (pasta / "empresas-aereas-nacionais-json@20261201.json").write_text(
        "\n".join(registros) + "\n"
    )
    return tmp_path / "raw"


def _empresa(id_: int, cnpj: str, cep: str) -> str:
    return json.dumps(
        {"id_empresa_aerea": id_, "cnpj": cnpj, "cep": cep, "razao_social": "X"}
    )


def test_cnpj_e_cep_de_empresas_ficam_so_com_digitos(tmp_path: Path) -> None:
    raw = _empresas_json(
        tmp_path,
        [
            _empresa(1, "11.478.447/0001-97", "79.904-620"),
            _empresa(2, "00.476.720/0800-01", "7845010"),
            _empresa(3, "47298916000133", "01001000"),
        ],
    )

    resultado = converter.convert(raw, tmp_path / "lake")

    assert resultado.errors == []
    (arquivo,) = (tmp_path / "lake" / SOURCE_ID / "empresas-aereas").rglob("*.parquet")
    linhas = {r["id_empresa_aerea"]: r for r in pl.read_parquet(arquivo).to_dicts()}
    assert linhas["1"]["cnpj"] == "11478447000197"
    assert linhas["1"]["cep"] == "79904620"
    assert linhas["2"]["cnpj"] == "00476720080001"  # zero à esquerda preservado
    assert linhas["2"]["cep"] == "07845010"  # 7 dígitos: zero à esquerda
    assert linhas["3"]["cnpj"] == "47298916000133"
    assert linhas["3"]["cep"] == "01001000"


def test_cnpj_com_mais_de_14_digitos_vira_nulo_e_e_contado(tmp_path: Path) -> None:
    registros = [_empresa(i, "11.478.447/0001-97", "79.904-620") for i in range(2000)]
    registros.append(_empresa(9999, "00.058.029/5842-021", "69.000-000"))
    raw = _empresas_json(tmp_path, registros)

    resultado = converter.convert(raw, tmp_path / "lake")

    assert resultado.errors == []
    (arquivo,) = (tmp_path / "lake" / SOURCE_ID / "empresas-aereas").rglob("*.parquet")
    meta = {k.decode(): v.decode() for k, v in pq.read_schema(arquivo).metadata.items()}
    assert json.loads(meta["quantilica.cast_nulls"]) == {"cnpj": 1}
    linha = next(
        r
        for r in pl.read_parquet(arquivo).to_dicts()
        if r["id_empresa_aerea"] == "9999"
    )
    assert linha["cnpj"] is None
    assert linha["cep"] == "69000000"


def test_muitos_cnpj_invalidos_derrubam_o_arquivo(tmp_path: Path) -> None:
    raw = _empresas_json(
        tmp_path, [_empresa(i, "sem cnpj", "79.904-620") for i in range(50)]
    )

    resultado = converter.convert(raw, tmp_path / "lake")

    assert resultado.converted == 0
    assert "cnpj" in resultado.errors[0]


def test_cnpj_alfanumerico_e_valores_curtos_de_empresas(tmp_path: Path) -> None:
    registros = [
        _empresa(1, "12.ABC.345/01DE-35", "79.904-620"),
        _empresa(2, "12.abc.345/01de-35", "79.904-620"),
        _empresa(3, "3.000.167/0001-01", "7845010"),  # 13 dígitos: zero à esquerda
        _empresa(
            4, "167.000.101", "28020"
        ),  # 9 dígitos: não é CNPJ; CEP de 5: não é CEP
    ]
    registros += [
        _empresa(10 + i, "11.478.447/0001-97", "79.904-620") for i in range(8)
    ]
    raw = _empresas_json(tmp_path, registros)

    # 2 falhas em 12 linhas passam do limite do contrato: o arquivo é recusado
    resultado = converter.convert(raw, tmp_path / "lake")
    assert len(resultado.errors) == 1
    assert "cnpj" in resultado.errors[0] and "167.000.101" in resultado.errors[0]
    assert "cep" in resultado.errors[0] and "28020" in resultado.errors[0]

    # sem as duas linhas curtas, o resto converte e o CNPJ com letras é mantido
    raw2 = _empresas_json(tmp_path / "b", [*registros[:3], *registros[4:]])
    resultado = converter.convert(raw2, tmp_path / "lake2")
    assert resultado.errors == []
    (arquivo,) = (tmp_path / "lake2" / SOURCE_ID / "empresas-aereas").rglob("*.parquet")
    linhas = {r["id_empresa_aerea"]: r for r in pl.read_parquet(arquivo).to_dicts()}
    assert linhas["1"]["cnpj"] == "12ABC34501DE35"
    assert linhas["2"]["cnpj"] == "12ABC34501DE35"
    assert linhas["3"]["cnpj"] == "03000167000101"
    assert linhas["3"]["cep"] == "07845010"


# --- datas do rab lidas com os formatos novos do motor ------------------------


def _rab(tmp_path: Path, linhas: list[dict[str, str]], nome: str | None = None):
    quadro, erros, arquivo = _converte(
        tmp_path,
        "rab",
        nome or "rab_2026-05@20261201.csv",
        _csv_com("rab", linhas),
    )
    return quadro, erros, arquivo


def test_irma_de_texto_original_tem_o_rotulo_da_copia_e_a_data_a_mesma_coluna() -> None:
    """Cada rótulo de ``TEXTO_ORIGINAL`` é o único ``nome_na_fonte`` de uma coluna
    ``string`` com prefixo ``texto_``, e os cabeçalhos copiados são os da coluna de
    data de mesmo nome (sem o ``texto_``)."""
    c = contrato("rab")
    por_rotulo = {f.nome_na_fonte[0]: f for f in c.fields if f.tipo == "string"}
    por_nome = {f.name: f for f in c.fields}
    for rotulo, cabecalhos in TEXTO_ORIGINAL.items():
        irma = por_rotulo[rotulo]
        assert irma.name.startswith("texto_data_")
        assert tuple(irma.nome_na_fonte) == (rotulo,)
        data = por_nome[irma.name.removeprefix("texto_")]
        assert data.tipo == "date"
        assert tuple(cabecalhos) == tuple(data.nome_na_fonte)
    # toda irmã `texto_data_*` com rótulo de cópia está no registro
    rotulos = {
        f.nome_na_fonte[0] for f in c.fields if "(texto original)" in f.nome_na_fonte[0]
    }
    assert rotulos == set(TEXTO_ORIGINAL)


def test_datas_do_rab_leem_os_seis_formatos_e_guardam_o_texto_original(
    tmp_path: Path,
) -> None:
    textos = [
        "15032026",  # ddmmaaaa
        "5032026",  # dmmaaaa (zero do dia perdido)
        "150326",  # ddmmaa, 20aa
        "150399",  # ddmmaa, 19aa
        "50326",  # dmmaa (zero do dia perdido)
        "50399",  # dmmaa, 19aa
        "2026-03-15 00:00:00",  # ymd_zero
        "15/03/2026",  # dmy
    ]
    quadro, erros, _ = _rab(
        tmp_path,
        [{"data_validade_ca": t, "data_validade_cva": t} for t in textos],
    )
    assert erros == []
    esperadas = [
        dt.date(2026, 3, 15),
        dt.date(2026, 3, 5),
        dt.date(2026, 3, 15),
        dt.date(1999, 3, 15),
        dt.date(2026, 3, 5),
        dt.date(1999, 3, 5),
        dt.date(2026, 3, 15),
        dt.date(2026, 3, 15),
    ]
    for sufixo in ("ca", "cva"):
        assert quadro.schema[f"data_validade_{sufixo}"] == pl.Date
        assert quadro[f"data_validade_{sufixo}"].to_list() == esperadas
        # o texto original sai como a fonte o publica, nada reinterpretado
        assert quadro[f"texto_data_validade_{sufixo}"].to_list() == textos


def test_pivo_do_ano_de_dois_digitos_da_validade_fica_entre_39_e_40(
    tmp_path: Path,
) -> None:
    textos = ["010139", "010140", "10139", "10140"]
    quadro, erros, _ = _rab(
        tmp_path,
        [{"data_validade_ca": t, "data_validade_cva": "15032026"} for t in textos],
    )
    assert erros == []
    assert quadro["data_validade_ca"].to_list() == [
        dt.date(2039, 1, 1),
        dt.date(1940, 1, 1),
        dt.date(2039, 1, 1),
        dt.date(1940, 1, 1),
    ]


def test_siglas_viram_nulo_sem_contar_e_o_texto_fica(tmp_path: Path) -> None:
    linhas = [
        {"data_validade_ca": "RESRAB", "data_validade_cva": "ISENTA"},
        {"data_validade_ca": "ABORDO", "data_validade_cva": "ISENTO"},
        {"data_validade_ca": "15032026", "data_validade_cva": "Abordo"},
    ]
    quadro, erros, arquivo = _rab(tmp_path, linhas)
    assert erros == []
    assert quadro["data_validade_ca"].to_list() == [None, None, dt.date(2026, 3, 15)]
    assert quadro["data_validade_cva"].to_list() == [None, None, None]
    assert quadro["texto_data_validade_ca"].to_list() == [
        "RESRAB",
        "ABORDO",
        "15032026",
    ]
    assert quadro["texto_data_validade_cva"].to_list() == ["ISENTA", "ISENTO", "Abordo"]
    meta = pq.read_schema(arquivo).metadata
    assert b"quantilica.cast_nulls" not in meta  # nada falhou: siglas não contam


def test_valor_que_nao_e_data_vira_nulo_e_e_contado_sem_perder_o_texto(
    tmp_path: Path,
) -> None:
    # 4 dígitos (um ano solto, não mmaa), 31/02, sigla fora da lista e mês 13 em dmmaa
    linhas = [
        {"data_validade_cva": "2008", "data_validade_ca": "15032026"},
        {"data_validade_cva": "31022026", "data_validade_ca": "TPP"},
        {"data_validade_cva": "50326", "data_validade_ca": "SAE-XX"},
        {"data_validade_cva": "51326", "data_validade_ca": "15032026"},
    ]
    quadro, erros, arquivo = _rab(tmp_path, linhas)
    assert erros == []
    assert quadro["data_validade_cva"].to_list() == [
        None,
        None,
        dt.date(2026, 3, 5),
        None,
    ]
    assert quadro["texto_data_validade_cva"].to_list() == [
        "2008",
        "31022026",
        "50326",
        "51326",
    ]
    assert quadro["texto_data_validade_ca"].to_list()[1:3] == ["TPP", "SAE-XX"]
    meta = pq.read_schema(arquivo).metadata
    assert json.loads(meta[b"quantilica.cast_nulls"]) == {
        "data_validade_cva": 3,
        "data_validade_ca": 2,
    }


def test_data_de_venda_ddmmaaaa_e_ddmmaa_com_pivo_30(tmp_path: Path) -> None:
    textos = ["15032024", "150324", "150399", "150329", "150330", "null"]
    quadro, erros, _ = _rab(tmp_path, [{"data_venda": t} for t in textos])
    assert erros == []
    assert quadro.schema["data_venda"] == pl.Date
    assert quadro["data_venda"].to_list() == [
        dt.date(2024, 3, 15),
        dt.date(2024, 3, 15),
        dt.date(1999, 3, 15),
        dt.date(2029, 3, 15),
        dt.date(1930, 3, 15),
        None,
    ]
    assert quadro["texto_data_venda"].to_list() == [*textos[:-1], None]


def test_arquivo_com_o_cabecalho_antigo_do_cva_copia_o_texto(tmp_path: Path) -> None:
    texto = _csv_com("rab", [{"data_validade_cva": "150326"}]).replace(
        "DT_VALIDADE_CVA", "DT_VALIDADE_IAM"
    )
    quadro, erros, _ = _converte(tmp_path, "rab", "rab_2026-05@20261201.csv", texto)
    assert erros == []
    assert quadro["data_validade_cva"].to_list() == [dt.date(2026, 3, 15)]
    assert quadro["texto_data_validade_cva"].to_list() == ["150326"]


def test_arquivo_sem_as_colunas_de_data_fica_sem_as_duas(tmp_path: Path) -> None:
    quadro, erros, arquivo = _converte(
        tmp_path, "rab", "rab_2026-05@20261201.csv", "MARCA;DS_MODELO\nPTABC;PA-28\n"
    )
    assert erros == []
    assert "data_venda" not in quadro.columns
    assert "texto_data_venda" not in quadro.columns
    faltando = json.loads(
        pq.read_schema(arquivo).metadata[b"quantilica.missing_columns"]
    )
    assert {"data_venda", "texto_data_venda", "data_validade_ca"} <= set(faltando)


def test_preservar_texto_original_so_no_rab_e_aparado() -> None:
    from anac_fetcher.preparo import preservar_texto_original

    quadro = pl.DataFrame({"DT_VENDA": ["150324", None], "OUTRA": ["a", "b"]})
    saida = preservar_texto_original("rab-atual", quadro)
    assert saida["DT_VENDA (texto original)"].to_list() == ["150324", None]
    assert saida.columns == ["DT_VENDA", "OUTRA", "DT_VENDA (texto original)"]
    assert preservar_texto_original("drones", quadro).equals(quadro)
    # já tem a cópia: não duplica
    assert preservar_texto_original("rab", saida).equals(saida)
