"""Parquet tipado do lake: contratos de colunas empacotados e conversão por eles."""

from __future__ import annotations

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
from anac_fetcher.storage import _GROUP_DIRS  # noqa: E402

DATASETS = converter.datasets()
NOME = re.compile(r"^[a-z][a-z0-9_]*$")
# Contratos que subiram de versão; os demais seguem em 2.
VERSAO_DO_CONTRATO = {"empresas-aereas": 4, "rab": 3, "rab-atual": 3}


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
            unidade_ok = f.tipo in ("int32", "int64") or f.separador_decimal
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
    if f.tipo == "float64" or f.tipo.startswith("decimal"):
        return "1,5" if sep == "," else "1.5"
    if f.tipo == "bool":
        return f.verdadeiro[0]
    formato = f.formato if isinstance(f.formato, str) else f.formato[0]
    if f.tipo == "date":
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


def _csv(dataset_id: str) -> str:
    c = contrato(dataset_id)
    cabecalho = [
        {"Latitude (graus, minutos e segundos)": "Latitude"}.get(
            f.nome_na_fonte[0],
            {"Longitude (graus, minutos e segundos)": "Longitude"}.get(
                f.nome_na_fonte[0], f.nome_na_fonte[0]
            ),
        )
        for f in c.fields
    ]
    linha = [_valor(f) for f in c.fields]
    return ";".join(cabecalho) + "\n" + ";".join(linha) + "\n"


# Nome do bruto, por dataset, para os que seguem a convenção geral. Os outros
# (JSON, ZIP, aviso de fuso, colunas de período) têm provas próprias.
_PROPRIOS = {
    "empresas-aereas",
    "dados-estatisticos-resumo-anual",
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
    assert linha["latitude_dms"] == "23°26'09\"S"
    assert linha["longitude_dms"] == "046°28'22\"W"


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
