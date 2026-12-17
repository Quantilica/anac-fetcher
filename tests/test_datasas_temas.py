"""Resumo anual, microdados e voos em frequências do DataSAS: catálogo e coleta."""

from __future__ import annotations

import datetime as dt
import functools
import logging
import re
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from quantilica.core.manifests import manifest_sidecar_path, read_manifest_sidecar

from anac_fetcher import catalog, plugin, tarifas
from anac_fetcher import catalog_microdados as cm
from anac_fetcher import catalog_resumo_anual as cr
from anac_fetcher import catalog_voos_frequencias as cv
from anac_fetcher.catalog import GROUP_ALIASES, GROUPS
from anac_fetcher.datasas import DataSAS, Ritmo, ler_endereco, montar_endereco
from anac_fetcher.storage import _GROUP_DIRS
from anac_fetcher.tarifas import ARQUIVO_VAZIO, FonteDataSAS

from .dados_datasas import (
    csv_resumo_anual,
    csv_voos_frequencias,
    zip_de_microdados,
)
from .datasas_falso import ArquivoFalso, PortalFalso, TemaFalso

pytest.importorskip("quantilica.cli.sdk")

IDENT = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
RESUMO = cr.GRUPO_RESUMO_ANUAL
BASICA = cm.GRUPO_BASICA
COMBINADA = cm.GRUPO_COMBINADA
VOOS = cv.GRUPO_VOOS_FREQUENCIAS
DIA = dt.date(2024, 6, 15)


# --- catálogo (sem rede) ------------------------------------------------------


def test_grupos_novos_no_catalogo_unificado_e_na_norma_de_nomes() -> None:
    for grupo in (RESUMO, BASICA, COMBINADA, VOOS):
        assert grupo in GROUPS
        assert IDENT.match(grupo) and len(grupo) <= 40, grupo
        assert _GROUP_DIRS[grupo] == grupo  # pasta no bruto == grupo == dataset
    # nenhum nome colide com os grupos que já existiam
    assert len(set(GROUPS)) == len(GROUPS)


def test_apelidos_e_macros() -> None:
    assert catalog.resolve_group("resumo-anual") == RESUMO
    assert catalog.resolve_group("microdados-basica") == BASICA
    assert catalog.resolve_group("microdados-combinada") == COMBINADA
    assert catalog.resolve_group("voos-frequencias") == VOOS
    assert catalog.expand_group("microdados") == [BASICA, COMBINADA]
    assert catalog.expand_group("datasas") == [
        "tarifas-aereas-domesticas",
        "tarifas-aereas-internacionais",
        RESUMO,
        BASICA,
        COMBINADA,
        VOOS,
    ]


def test_resumo_anual_um_arquivo_por_ano_sem_filtro_de_ano_no_endereco() -> None:
    entradas = cr.resumo_anual(dt.date(2026, 12, 17))
    assert [e["year"] for e in entradas] == list(range(2000, 2027))
    primeira = entradas[0]
    assert primeira["id"] == f"{RESUMO}_2000" and primeira["ext"] == "csv"
    assert primeira["month"] is None
    endereco = ler_endereco(primeira["url"])
    assert endereco is not None
    assert (endereco.tema, endereco.ano, endereco.arquivo) == (
        2,
        None,
        "RESUMO_ANUAL_2000.CSV",
    )
    assert [e["year"] for e in entradas if e.get("pending_publication")] == [2026]


def test_microdados_dois_arquivos_por_mes_com_a_borda_pendente() -> None:
    basica = cm.microdados(BASICA, dt.date(2026, 12, 17))
    combinada = cm.microdados(COMBINADA, dt.date(2026, 12, 17))
    assert len(basica) == len(combinada) == 27 * 12
    assert basica[0]["id"] == f"{BASICA}_2000-01" and basica[0]["ext"] == "zip"
    e = ler_endereco(combinada[-1]["url"])
    assert e is not None
    assert (e.tema, e.ano, e.mes, e.arquivo) == (1, 2026, 12, "COMBINADA2026-12.ZIP")
    pendentes = [
        (x["year"], x["month"]) for x in basica if x.get("pending_publication")
    ]
    assert pendentes == [(2026, 9), (2026, 10), (2026, 11), (2026, 12)]
    assert len({x["id"] for x in basica + combinada}) == 2 * 27 * 12


def test_voos_de_2024_a_ontem_com_o_dia_no_nome_e_sem_o_dia_corrente() -> None:
    hoje = dt.date(2026, 12, 17)
    entradas = cv.voos_frequencias(hoje)
    assert len(entradas) == 366 + 365 + 350  # 2024-01-01 a 2026-12-16
    assert entradas[0]["id"] == f"{VOOS}_2024-01-01"
    assert entradas[-1]["id"] == f"{VOOS}_2026-12-16"
    assert (entradas[-1]["year"], entradas[-1]["month"], entradas[-1]["day"]) == (
        2026,
        12,
        16,
    )
    e = ler_endereco(entradas[0]["url"])
    assert e is not None
    assert (e.tema, e.ano, e.mes, e.arquivo) == (
        35,
        2024,
        1,
        "REGISTROS_2024-01-01.CSV",
    )
    pendentes = [x["id"][-10:] for x in entradas if x.get("pending_publication")]
    assert pendentes == ["2026-12-14", "2026-12-15", "2026-12-16"]
    # 2018 a 2023 não entram: o portal os entrega vazios.
    assert min(x["year"] for x in entradas if x["year"]) == 2024


def test_o_caminho_no_bruto_segue_a_norma_para_arquivos_diarios(tmp_path: Path) -> None:
    entrada = cv.voos_frequencias(dt.date(2024, 6, 20))[166]  # 2024-06-15
    caminho = plugin.path_builder(tmp_path, dict(entrada), DIA)
    assert caminho == tmp_path / VOOS / f"{VOOS}_2024-06-15@20240615.csv"
    entrada_mes = cm.microdados(BASICA, dt.date(2020, 1, 20))[0]
    assert plugin.path_builder(tmp_path, dict(entrada_mes), DIA).name == (
        f"{BASICA}_2000-01@20240615.zip"
    )
    anual = cr.resumo_anual(dt.date(2020, 1, 20))[19]
    assert plugin.path_builder(tmp_path, dict(anual), DIA).name == (
        f"{RESUMO}_2019@20240615.csv"
    )


def test_carga_em_fatias_por_ano_e_mes_no_proprio_grupo() -> None:
    inteiro = catalog.list_datasets(VOOS)
    assert {e["year"] for e in inteiro} == {2024, 2025, 2026}
    ano = catalog.list_datasets(f"{VOOS}@2025")
    assert len(ano) == 365 and {e["year"] for e in ano} == {2025}
    mes = catalog.list_datasets("voos-frequencias@2024-02")  # apelido + período
    assert len(mes) == 29 and {e["month"] for e in mes} == {2}
    assert [e["year"] for e in catalog.list_datasets("microdados-basica@2019")] == [
        2019
    ] * 12
    assert catalog.list_datasets(f"{VOOS}@2018") == []  # fora do catálogo
    dia = catalog.list_datasets(f"{VOOS}@2024-06-15")
    assert [e["id"] for e in dia] == [f"{VOOS}_2024-06-15"]
    assert catalog.list_datasets("microdados-basica@2019-01-15") == []  # sem dia
    with pytest.raises(ValueError, match="Período inválido"):
        catalog.list_datasets(f"{VOOS}@2024-02-30")
    with pytest.raises(ValueError, match="Período inválido"):
        catalog.list_datasets(f"{VOOS}@2024-13")
    with pytest.raises(ValueError, match="Período inválido"):
        catalog.list_datasets(f"{VOOS}@hoje")
    # algarismos de outros alfabetos não são período (``int`` os converteria)
    for ruim in ("２０２４", "２０２４-０６", "2024-０６-15", "2024\n"):
        with pytest.raises(ValueError, match="Período inválido"):
            catalog.split_periodo(f"{VOOS}@{ruim}")
        with pytest.raises(ValueError, match="Período inválido"):
            catalog.list_datasets(f"{VOOS}@{ruim}")
    with pytest.raises(ValueError, match="Unknown group"):
        catalog.list_datasets("nao-existe@2024")


def test_sync_resolve_grupo_com_periodo_e_lista_sem_rede(tmp_path: Path) -> None:
    from typer.testing import CliRunner

    assert plugin.resolve_groups_com_periodo(
        ["microdados@2019", "voos-frequencias"]
    ) == [
        f"{BASICA}@2019",
        f"{COMBINADA}@2019",
        VOOS,
    ]
    corredor = CliRunner()
    saida = corredor.invoke(
        plugin.app, ["sync", f"{VOOS}@2024-02", "--dry-run", "-o", str(tmp_path)]
    )
    assert saida.exit_code == 0, saida.output
    assert "29 arquivo(s) listado(s)" in saida.output
    ruim = corredor.invoke(plugin.app, ["sync", f"{VOOS}@2024-99", "--dry-run"])
    assert ruim.exit_code != 0
    assert not list(tmp_path.iterdir())  # nada gravado


# --- coleta contra o portal falso ---------------------------------------------

CSV_RESUMO = csv_resumo_anual(2019)
ZIP_BASICA = zip_de_microdados(BASICA, 2019, 1)
ZIP_COMBINADA = zip_de_microdados(COMBINADA, 2019, 1)


def _arq(nome: str, dia: dt.datetime, conteudo: bytes, **kw: Any) -> ArquivoFalso:
    return ArquivoFalso(nome=nome, data_hora=dia, conteudo=conteudo, **kw)


@pytest.fixture
def portal() -> Iterator[PortalFalso]:
    resumo = TemaFalso(
        2,
        "Consolidados",
        {
            None: [
                _arq(
                    "BASE_10_ANOS.ZIP",
                    dt.datetime(2026, 11, 12, 22, 4, 44),
                    b"nao entra no catalogo",
                    tamanho="15,36Mb",
                ),
                _arq(
                    "RESUMO_ANUAL_2019.CSV",
                    dt.datetime(2026, 11, 12, 19, 10, 59),
                    CSV_RESUMO,
                    tamanho="9,26Mb",
                ),
                _arq(
                    "RESUMO_ANUAL_2020.CSV",
                    dt.datetime(2026, 11, 12, 19, 11, 59),
                    csv_resumo_anual(2020),
                    tamanho="9,26Mb",
                ),
            ]
        },
        colunas=("nome", "data", "tamanho"),
    )
    micro = TemaFalso(
        1,
        "Microdados",
        {
            2019: [
                _arq(
                    "BASICA2019-01.ZIP",
                    dt.datetime(2025, 4, 17, 18, 18, 14),
                    ZIP_BASICA,
                    ano=2019,
                    mes=1,
                    tamanho="7,28Mb",
                ),
                _arq(
                    "COMBINADA2019-01.ZIP",
                    dt.datetime(2025, 4, 17, 18, 18, 14),
                    ZIP_COMBINADA,
                    ano=2019,
                    mes=1,
                    tamanho="7,03Mb",
                ),
            ]
        },
    )
    voos = TemaFalso(
        35,
        "Voos em frequência",
        {
            2024: [
                _arq(
                    "REGISTROS_2024-06-15.CSV",
                    dt.datetime(2024, 6, 15, 0, 0, 0),
                    csv_voos_frequencias(DIA),
                    ano=2024,
                    mes=6,
                    tamanho="18,56Mb",
                ),
                _arq(
                    "REGISTROS_2024-06-16.CSV",
                    dt.datetime(2024, 6, 16, 0, 0, 0),
                    b"",
                    ano=2024,
                    mes=6,
                    tamanho="17,01Mb",
                    modo="vazio",
                ),
            ]
        },
    )
    with PortalFalso([resumo, micro, voos]) as servidor:
        yield servidor


@pytest.fixture
def app(portal: PortalFalso):
    from quantilica.core.http import HttpClient

    from anac_fetcher.plugin import AnacFetcherApp

    aplicativo = AnacFetcherApp(
        name="anac-fetcher",
        groups_dict=GROUPS,
        aliases_dict={alias: [canon] for alias, canon in GROUP_ALIASES.items()},
        list_datasets=lambda group=None: [],
        path_builder=plugin.path_builder,
        client=HttpClient(attempts=1, retry_base_delay=0),
    )
    aplicativo._fonte = FonteDataSAS(
        portal.url,
        ritmo=Ritmo(0),
        sessao=functools.partial(DataSAS, tentativas=1, atraso_entre_tentativas=0),
    )
    return aplicativo


def _entrada(portal: PortalFalso, grupo: str, **escolha: int) -> dict[str, Any]:
    """A entrada do catálogo com o endereço apontado para o portal falso."""
    candidatas = [
        e
        for e in GROUPS[grupo]["entries"]
        if all(e.get(k) == v for k, v in escolha.items())
    ]
    (entrada,) = candidatas
    e = ler_endereco(entrada["url"])
    assert e is not None
    entrada = dict(entrada)
    entrada.pop("pending_publication", None)
    entrada["url"] = montar_endereco(
        e.tema, e.ano, e.mes, e.arquivo, base_url=portal.url
    )
    return entrada


def _voos(portal: PortalFalso, dia: int) -> dict[str, Any]:
    return _entrada(portal, VOOS, year=2024, month=6, day=dia)


def test_resumo_anual_grava_o_csv_latin1_sem_filtro_de_ano(
    app, portal: PortalFalso, tmp_path: Path
) -> None:
    entrada = _entrada(portal, RESUMO, year=2019)
    baixados, total, erros = app.download_datasets([entrada], tmp_path, workers=1)
    assert (baixados, total, erros) == (1, 1, [])
    destino = tmp_path / RESUMO / f"{RESUMO}_2019@20261112.csv"
    assert destino.read_bytes() == CSV_RESUMO
    manifest = read_manifest_sidecar(destino)
    assert manifest is not None and manifest.source_meta is not None
    assert manifest.source_meta.content_type == "text/csv"
    assert manifest.metadata["datasas_arquivo"] == "RESUMO_ANUAL_2019.CSV"
    # o tema não tem filtro de ano: uma listagem e nenhum POST de ano
    assert portal.contar("lista") == 1


def test_microdados_guardam_o_zip_interno_como_a_fonte_o_chama(
    app, portal: PortalFalso, tmp_path: Path
) -> None:
    entradas = [
        _entrada(portal, BASICA, year=2019, month=1),
        _entrada(portal, COMBINADA, year=2019, month=1),
    ]
    baixados, _, erros = app.download_datasets(entradas, tmp_path, workers=1)
    assert (baixados, erros) == (2, [])
    basica = tmp_path / BASICA / f"{BASICA}_2019-01@20250417.zip"
    combinada = tmp_path / COMBINADA / f"{COMBINADA}_2019-01@20250417.zip"
    assert basica.read_bytes() == ZIP_BASICA  # o ZIP de dentro do ZIP do portal
    assert combinada.read_bytes() == ZIP_COMBINADA
    manifest = read_manifest_sidecar(basica)
    assert manifest is not None and manifest.source_meta is not None
    assert manifest.source_meta.content_type == "application/zip"
    # as duas tabelas do mesmo tema e ano usam uma listagem só
    assert portal.contar("lista") == 1


def test_voos_dia_grava_o_csv_com_o_dia_no_nome(
    app, portal: PortalFalso, tmp_path: Path
) -> None:
    baixados, _, erros = app.download_datasets([_voos(portal, 15)], tmp_path, workers=1)
    assert (baixados, erros) == (1, [])
    destino = tmp_path / VOOS / f"{VOOS}_2024-06-15@20240615.csv"
    assert destino.read_bytes() == csv_voos_frequencias(DIA)
    plano = app.check_datasets([_voos(portal, 15)], tmp_path, workers=1)
    (item,) = plano.items
    assert (item.action, item.reason) == ("skip-up-to-date", "local-fresh")
    assert item.partition == "2024-06-15"
    assert item.remote_size == len(csv_voos_frequencias(DIA))


def test_cabecalho_que_a_fonte_nunca_publicou_recusa_sem_gravar(
    app, portal: PortalFalso, tmp_path: Path
) -> None:
    portal.temas[2].arquivos[None][1].conteudo = b"A;B;C\r\n1;2;3\r\n"
    portal.temas[1].arquivos[2019][0].conteudo = b"PK\x03\x04 nao e um zip"
    portal.temas[35].arquivos[2024][0].conteudo = b"\xef\xbb\xbfA;B\r\n1;2\r\n"
    entradas = [
        _entrada(portal, RESUMO, year=2019),
        _entrada(portal, BASICA, year=2019, month=1),
        _voos(portal, 15),
    ]
    baixados, _, erros = app.download_datasets(entradas, tmp_path, workers=1)
    assert baixados == 0 and len(erros) == 3, (baixados, erros)
    assert not list(tmp_path.rglob("*.csv")) and not list(tmp_path.rglob("*.zip"))
    assert not list(tmp_path.rglob("*.manifest.json"))


def test_aviso_de_fuso_diferente_nos_voos_e_recusado(
    app, portal: PortalFalso, tmp_path: Path
) -> None:
    ruim = csv_voos_frequencias(DIA).replace(
        b"Importante: Hor\xc3\xa1rios em UTC", b"Importante: Hor\xc3\xa1rios em BRT"
    )
    portal.temas[35].arquivos[2024][0].conteudo = ruim
    _, _, erros = app.download_datasets([_voos(portal, 15)], tmp_path, workers=1)
    assert len(erros) == 1 and "deveria começar pelo aviso" in erros[0][1]


def test_voos_sem_bom_entra_mas_sem_o_aviso_de_fuso_e_recusado(
    app, portal: PortalFalso, tmp_path: Path
) -> None:
    arquivo = portal.temas[35].arquivos[2024][0]
    arquivo.conteudo = csv_voos_frequencias(DIA, bom=False)
    baixados, _, erros = app.download_datasets([_voos(portal, 15)], tmp_path, workers=1)
    assert (baixados, erros) == (1, [])
    outro = tmp_path / "outro"
    arquivo.conteudo = csv_voos_frequencias(DIA, preambulo=False)
    baixados, _, erros = app.download_datasets([_voos(portal, 15)], outro, workers=1)
    assert baixados == 0 and len(erros) == 1
    assert "deveria começar pelo aviso" in erros[0][1]
    assert not list(outro.rglob("*.csv"))


def test_nomes_repetidos_na_grade_uma_linha_so_a_nao_vazia_e_mais_nova(
    app, portal: PortalFalso, tmp_path: Path
) -> None:
    boa = csv_voos_frequencias(DIA, 5)
    grade = portal.temas[35].arquivos[2024]
    grade[0] = _arq(  # a versão de tamanho zero, a mais nova
        "REGISTROS_2024-06-15.CSV",
        dt.datetime(2024, 6, 15, 0, 0, 0),
        b"",
        ano=2024,
        mes=6,
        tamanho="0,Kb",
        modo="vazio",
    )
    grade.insert(
        0,
        _arq(
            "REGISTROS_2024-06-15.CSV",
            dt.datetime(2024, 6, 15, 0, 0, 0),
            boa,
            ano=2024,
            mes=6,
            tamanho="16,43Mb",
        ),
    )
    plano = app.check_datasets([_voos(portal, 15)], tmp_path, workers=1)
    assert plano.items[0].action == "download"
    baixados, _, erros = app.download_datasets([_voos(portal, 15)], tmp_path, workers=1)
    assert (baixados, erros) == (1, [])
    assert (tmp_path / VOOS / f"{VOOS}_2024-06-15@20240615.csv").read_bytes() == boa


def test_escolher_copia_e_estavel() -> None:
    def linha(oc: int, hora: int, tamanho: str) -> Any:
        from anac_fetcher.datasas import Arquivo

        return Arquivo(
            tema=35,
            nome="REGISTROS_2025-03-01.CSV",
            data_hora=dt.datetime(2025, 3, 1, hora, tzinfo=dt.UTC),
            tamanho=tamanho,
            ocorrencia=oc,
            copias=4,
        )

    copias = [
        linha(0, 0, "16,43Mb"),
        linha(1, 0, "0,Kb"),
        linha(2, 9, "16,01Mb"),
        linha(3, 12, "0,Kb"),
    ]
    assert tarifas.escolher_copia(copias).ocorrencia == 2  # não-zero e mais nova
    assert tarifas.escolher_copia(copias[:2]).ocorrencia == 0  # zero perde
    assert tarifas.escolher_copia([copias[0], linha(5, 0, "16,43Mb")]).ocorrencia == 5


def test_nome_repetido_em_tema_que_nao_o_tolera_e_erro(
    app, portal: PortalFalso, tmp_path: Path
) -> None:
    grade = portal.temas[2].arquivos[None]
    grade.append(_arq("RESUMO_ANUAL_2019.CSV", dt.datetime(2026, 11, 13), CSV_RESUMO))
    _, _, erros = app.download_datasets(
        [_entrada(portal, RESUMO, year=2019)], tmp_path, workers=1
    )
    assert len(erros) == 1 and "2 arquivos" in erros[0][1]


# --- arquivo vazio na fonte ---------------------------------------------------


def test_arquivo_vazio_vira_marca_aviso_e_nao_e_baixado_de_novo(
    app, portal: PortalFalso, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    entrada = _voos(portal, 16)
    with caplog.at_level(logging.WARNING, logger="anac_fetcher.tarifas"):
        baixados, total, erros = app.download_datasets([entrada], tmp_path, workers=1)
    assert (baixados, total, erros) == (1, 1, [])  # pulada com motivo; não é erro
    assert app.last_download_stats.skipped_items == [(entrada["id"], ARQUIVO_VAZIO)]
    assert app.last_download_stats.transferred == 0
    aviso = [r.getMessage() for r in caplog.records if "vazio na fonte" in r.message]
    assert len(aviso) == 1 and "2024-06-16" in aviso[0]
    dado = tmp_path / VOOS / f"{VOOS}_2024-06-16@20240616.csv"
    assert not dado.exists()  # nenhum dado
    manifest = read_manifest_sidecar(dado)
    assert manifest is not None
    assert manifest.size_bytes == 0 and manifest.metadata["datasas_vazio"] is True
    assert manifest.source_meta is not None
    assert manifest.source_meta.last_modified == "2024-06-16T03:00:00Z"
    # duas tentativas para confirmar o vazio (um ZIP vazio também é um checkbox torto)
    assert portal.contar("baixa") == 2

    # o check não manda baixar: indisponível na fonte, como um período não publicado
    plano = app.check_datasets([entrada], tmp_path, workers=1)
    (item,) = plano.items
    assert (item.action, item.reason) == ("skip-unavailable", ARQUIVO_VAZIO)
    assert item.local_exists
    baixas = portal.contar("baixa")

    # repetir o sync não baixa de novo, nem grava outra marca
    antes = manifest_sidecar_path(dado).read_bytes()
    app.download_datasets([entrada], tmp_path, workers=1)
    assert portal.contar("baixa") == baixas
    assert manifest_sidecar_path(dado).read_bytes() == antes
    assert not list(tmp_path.rglob("*.tmp"))


def test_marca_de_vazio_e_conferida_de_novo_depois_do_prazo(
    app, portal: PortalFalso, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    entrada = _voos(portal, 16)
    app.download_datasets([entrada], tmp_path, workers=1)
    baixas = portal.contar("baixa")
    daqui_a_29_dias = dt.datetime.now(dt.UTC) + dt.timedelta(days=29)
    monkeypatch.setattr(tarifas, "_agora", lambda: daqui_a_29_dias)
    app.download_datasets([entrada], tmp_path, workers=1)
    assert portal.contar("baixa") == baixas  # ainda vale

    daqui_a_31_dias = dt.datetime.now(dt.UTC) + dt.timedelta(days=37)
    monkeypatch.setattr(tarifas, "_agora", lambda: daqui_a_31_dias)
    plano = app.check_datasets([entrada], tmp_path, workers=1)
    assert plano.items[0].action == "download"  # vencida: confere de novo
    app.download_datasets([entrada], tmp_path, workers=1)
    assert portal.contar("baixa") == baixas + 2  # ainda vazio: a marca é renovada
    marca = tmp_path / VOOS / f"{VOOS}_2024-06-16@20240616.csv"
    assert not marca.exists() and manifest_sidecar_path(marca).exists()


def test_quando_a_fonte_preenche_o_arquivo_o_dado_substitui_a_marca(
    app, portal: PortalFalso, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    entrada = _voos(portal, 16)
    app.download_datasets([entrada], tmp_path, workers=1)
    conteudo = csv_voos_frequencias(dt.date(2024, 6, 16))
    arquivo = portal.temas[35].arquivos[2024][1]
    arquivo.modo, arquivo.conteudo = "normal", conteudo
    depois = dt.datetime.now(dt.UTC) + dt.timedelta(days=31)
    monkeypatch.setattr(tarifas, "_agora", lambda: depois)
    baixados, _, erros = app.download_datasets([entrada], tmp_path, workers=1)
    assert (baixados, erros) == (1, [])
    dado = tmp_path / VOOS / f"{VOOS}_2024-06-16@20240616.csv"
    assert dado.read_bytes() == conteudo
    manifest = read_manifest_sidecar(dado)
    assert manifest is not None and not manifest.metadata.get("datasas_vazio")
    assert manifest.size_bytes == len(conteudo)


def test_force_confere_de_novo_o_arquivo_vazio(
    app, portal: PortalFalso, tmp_path: Path
) -> None:
    entrada = _voos(portal, 16)
    app.download_datasets([entrada], tmp_path, workers=1)
    baixas = portal.contar("baixa")
    app.download_datasets([entrada], tmp_path, workers=1, force=True)
    assert portal.contar("baixa") == baixas + 2


def test_vazio_em_grupo_que_nao_o_tolera_e_erro_e_nada_e_marcado(
    app, portal: PortalFalso, tmp_path: Path
) -> None:
    portal.temas[2].arquivos[None][1].modo = "vazio"
    portal.temas[1].arquivos[2019][1].modo = "vazio"
    entradas = [
        _entrada(portal, RESUMO, year=2019),
        _entrada(portal, COMBINADA, year=2019, month=1),
    ]
    baixados, _, erros = app.download_datasets(entradas, tmp_path, workers=1)
    assert baixados == 0 and len(erros) == 2
    assert all("vazio na fonte" in e[1] for e in erros)
    assert not list(tmp_path.rglob("*.manifest.json"))


def test_vazio_com_dado_do_mesmo_dia_ja_gravado_nao_mexe_em_nada(
    app, portal: PortalFalso, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    entrada = _voos(portal, 15)
    app.download_datasets([entrada], tmp_path, workers=1)
    destino = tmp_path / VOOS / f"{VOOS}_2024-06-15@20240615.csv"
    antes = destino.read_bytes()
    portal.temas[35].arquivos[2024][0].modo = "vazio"
    monkeypatch.setattr(
        tarifas, "_agora", lambda: dt.datetime.now(dt.UTC) + dt.timedelta(days=400)
    )
    app.download_datasets([entrada], tmp_path, workers=1, force=True)
    assert destino.read_bytes() == antes
    assert read_manifest_sidecar(destino).size_bytes == len(antes)  # type: ignore[union-attr]


def test_o_dia_de_hoje_nao_esta_no_catalogo_mesmo_com_a_grade_cheia() -> None:
    hoje = dt.date.today()
    ids = {e["id"] for e in catalog.list_datasets(VOOS)}
    assert f"{VOOS}_{hoje:%Y-%m-%d}" not in ids
    ontem = hoje - dt.timedelta(days=1)
    assert f"{VOOS}_{ontem:%Y-%m-%d}" in ids


# --- salvaguarda: o DataSAS fica fora da execução padrão ----------------------

PORTAL = catalog.expand_group("datasas")


def test_execucao_padrao_nao_inclui_os_grupos_do_datasas(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv(plugin.DATASAS_PADRAO_ENV, raising=False)
    padrao = plugin.resolve_groups_com_periodo(None)
    assert not set(PORTAL) & set(padrao)
    assert padrao == [g for g in GROUPS if g not in PORTAL]
    assert plugin.resolve_groups_com_periodo([]) == padrao
    assert "tarifas-aereas-domesticas" not in padrao and "vra" in padrao
    assert len(PORTAL) == 6


@pytest.mark.parametrize("valor", ["1", "true", "SIM"])
def test_variavel_poe_o_datasas_no_padrao(
    monkeypatch: pytest.MonkeyPatch, valor: str
) -> None:
    monkeypatch.setenv(plugin.DATASAS_PADRAO_ENV, valor)
    assert plugin.resolve_groups_com_periodo(None) == list(GROUPS)


@pytest.mark.parametrize("valor", ["0", "", "nao"])
def test_variavel_desligada_mantem_o_datasas_fora(
    monkeypatch: pytest.MonkeyPatch, valor: str
) -> None:
    monkeypatch.setenv(plugin.DATASAS_PADRAO_ENV, valor)
    assert not set(PORTAL) & set(plugin.resolve_groups_com_periodo(None))


@pytest.mark.parametrize("ligada", [None, "1"])
def test_grupo_explicito_nao_depende_da_variavel(
    monkeypatch: pytest.MonkeyPatch, ligada: str | None
) -> None:
    if ligada is None:
        monkeypatch.delenv(plugin.DATASAS_PADRAO_ENV, raising=False)
    else:
        monkeypatch.setenv(plugin.DATASAS_PADRAO_ENV, ligada)
    assert plugin.resolve_groups_com_periodo(["datasas"]) == PORTAL
    assert plugin.resolve_groups_com_periodo(["tarifas"]) == PORTAL[:2]
    assert plugin.resolve_groups_com_periodo(["tarifas-aereas-domesticas"]) == [
        "tarifas-aereas-domesticas"
    ]
    assert plugin.resolve_groups_com_periodo([f"{VOOS}@2025", "vra"]) == [
        f"{VOOS}@2025",
        "vra",
    ]


def test_sync_e_check_padrao_nao_listam_o_datasas(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    from typer.testing import CliRunner

    monkeypatch.delenv(plugin.DATASAS_PADRAO_ENV, raising=False)
    corredor = CliRunner()
    saida = corredor.invoke(plugin.app, ["sync", "--dry-run", "-o", str(tmp_path)])
    assert saida.exit_code == 0, saida.output
    assert "tarifas-aereas" not in saida.output and VOOS not in saida.output
    monkeypatch.setenv(plugin.DATASAS_PADRAO_ENV, "1")
    ligada = corredor.invoke(plugin.app, ["sync", "--dry-run", "-o", str(tmp_path)])
    assert ligada.exit_code == 0 and "tarifas-aereas" in ligada.output


# --- dia recente, prazo escalonado, retrocesso e outras cópias ------------------


def _em(dia: str, hora: int = 12) -> Any:
    y, m, d = (int(x) for x in dia.split("-"))
    return lambda: dt.datetime(y, m, d, hora, tzinfo=dt.UTC)


def test_vazio_em_dia_recente_nao_vira_marca_e_tenta_na_proxima(
    app,
    portal: PortalFalso,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    entrada = _voos(portal, 16)  # o arquivo é de 2024-06-16
    monkeypatch.setattr(tarifas, "_agora", _em("2024-06-18"))  # 2 dias de idade
    with caplog.at_level(logging.WARNING, logger="anac_fetcher.tarifas"):
        app.download_datasets([entrada], tmp_path, workers=1)
    assert app.last_download_stats.skipped_items == [(entrada["id"], ARQUIVO_VAZIO)]
    assert not list((tmp_path / VOOS).glob("*"))  # nem dado nem marca
    assert any("pode ser atraso" in r.getMessage() for r in caplog.records)
    # o check manda tentar de novo (não há marca)
    plano = app.check_datasets([entrada], tmp_path, workers=1)
    assert plano.items[0].action == "download"
    baixas = portal.contar("baixa")
    app.download_datasets([entrada], tmp_path, workers=1)
    assert portal.contar("baixa") > baixas  # tentou de novo

    # com 7 dias de idade a marca é gravada
    monkeypatch.setattr(tarifas, "_agora", _em("2024-06-23"))
    app.download_datasets([entrada], tmp_path, workers=1)
    marca = tmp_path / VOOS / f"{VOOS}_2024-06-16@20240616.csv"
    assert manifest_sidecar_path(marca).exists() and not marca.exists()


def test_idade_do_dia_conta_pela_data_do_arquivo_em_utc(
    app, portal: PortalFalso, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    entrada = _voos(portal, 16)
    # 2024-06-16 00:00 em Brasília é 03:00 UTC do mesmo dia: em 06-22 tem 6 dias
    monkeypatch.setattr(tarifas, "_agora", _em("2024-06-22", 23))
    app.download_datasets([entrada], tmp_path, workers=1)
    assert not list((tmp_path / VOOS).glob("*"))
    monkeypatch.setattr(tarifas, "_agora", _em("2024-06-23", 0))
    app.download_datasets([entrada], tmp_path, workers=1)
    assert list((tmp_path / VOOS).glob("*.manifest.json"))


def test_prazo_da_marca_e_escalonado_pelo_dia() -> None:
    prazos = [
        tarifas._prazo_da_marca(Path(f"{VOOS}_2025-03-{d:02d}@202503{d:02d}.csv"))
        for d in range(1, 15)
    ]
    assert min(prazos) == tarifas.REVERIFICAR_VAZIO_DIAS
    assert max(prazos) == tarifas.REVERIFICAR_VAZIO_DIAS + 6
    assert len(set(prazos[:7])) == 7  # sete dias seguidos, sete prazos
    assert prazos[:7] == prazos[7:14]  # determinístico, ciclo de 7 dias


def test_marcas_de_dias_seguidos_nao_vencem_no_mesmo_dia(
    app, portal: PortalFalso, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    grade = portal.temas[35].arquivos[2024]
    for d in range(17, 24):
        grade.append(
            _arq(
                f"REGISTROS_2024-06-{d}.CSV",
                dt.datetime(2024, 6, d),
                b"",
                ano=2024,
                mes=6,
                tamanho="16,00Mb",
                modo="vazio",
            )
        )
    entradas = [_voos(portal, d) for d in range(17, 24)]
    app.download_datasets(entradas, tmp_path, workers=1)
    gravada = dt.datetime.now(dt.UTC)
    vencidas = []
    for dias in range(30, 38):
        monkeypatch.setattr(
            tarifas, "_agora", lambda dias=dias: gravada + dt.timedelta(days=dias)
        )
        vencidas.append(
            sum(
                tarifas._marca_vencida(
                    tmp_path / VOOS / f"{VOOS}_2024-06-{d}@202406{d}.csv"
                )
                for d in range(17, 24)
            )
        )
    assert vencidas == sorted(vencidas) and vencidas[0] < 7 and vencidas[-1] == 7
    assert max(b - a for a, b in zip(vencidas, vencidas[1:], strict=False)) == 1


def test_retrocesso_mantem_o_dado_avisa_e_nao_grava_marca(
    app,
    portal: PortalFalso,
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    entrada = _voos(portal, 15)
    app.download_datasets([entrada], tmp_path, workers=1)
    dado = tmp_path / VOOS / f"{VOOS}_2024-06-15@20240615.csv"
    antes = dado.read_bytes()
    # a fonte passa a entregar vazio, com data nova (outro dia)
    arquivo = portal.temas[35].arquivos[2024][0]
    arquivo.data_hora, arquivo.modo = dt.datetime(2024, 6, 20, 0, 0, 0), "vazio"
    with caplog.at_level(logging.WARNING, logger="anac_fetcher.tarifas"):
        app.download_datasets([entrada], tmp_path, workers=1)
    assert app.last_download_stats.skipped_items == [(entrada["id"], ARQUIVO_VAZIO)]
    assert any("RETROCESSO" in r.getMessage() for r in caplog.records)
    assert dado.read_bytes() == antes  # o dado segue vigente
    assert sorted(p.name for p in dado.parent.iterdir()) == sorted(
        [dado.name, dado.name + ".manifest.json"]
    )  # nenhuma marca no carimbo novo


def test_retrocesso_no_mesmo_carimbo_tambem_nao_mexe(
    app, portal: PortalFalso, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    entrada = _voos(portal, 15)
    app.download_datasets([entrada], tmp_path, workers=1)
    portal.temas[35].arquivos[2024][0].modo = "vazio"
    with caplog.at_level(logging.WARNING, logger="anac_fetcher.tarifas"):
        app.download_datasets([entrada], tmp_path, workers=1, force=True)
    assert any("RETROCESSO" in r.getMessage() for r in caplog.records)
    assert len(list((tmp_path / VOOS).glob("*.manifest.json"))) == 1


def test_nome_repetido_vazio_tenta_uma_linha_de_tamanho_diferente(
    app, portal: PortalFalso, tmp_path: Path
) -> None:
    boa = csv_voos_frequencias(DIA, 4)
    grade = portal.temas[35].arquivos[2024]
    quando = dt.datetime(2024, 6, 15, 0, 0, 0)
    grade[0:1] = [
        _arq(  # a linha com conteúdo, de tamanho diferente
            "REGISTROS_2024-06-15.CSV", quando, boa, ano=2024, mes=6, tamanho="16,43Mb"
        ),
        _arq(  # a escolhida (última da grade): vazia
            "REGISTROS_2024-06-15.CSV",
            quando,
            b"",
            ano=2024,
            mes=6,
            tamanho="17,00Mb",
            modo="vazio",
        ),
        _arq(  # mesmo tamanho da escolhida: não é tentada
            "REGISTROS_2024-06-15.CSV",
            quando,
            b"",
            ano=2024,
            mes=6,
            tamanho="17,00Mb",
            modo="vazio",
        ),
    ]
    baixados, _, erros = app.download_datasets([_voos(portal, 15)], tmp_path, workers=1)
    assert (baixados, erros) == (1, [])
    assert app.last_download_stats.transferred == 1
    destino = tmp_path / VOOS / f"{VOOS}_2024-06-15@20240615.csv"
    assert destino.read_bytes() == boa
    # 2 tentativas na escolhida + 1 na outra linha
    assert portal.contar("baixa") == 3


def test_nome_repetido_so_vazio_vira_marca_com_poucas_requisicoes(
    app, portal: PortalFalso, tmp_path: Path
) -> None:
    grade = portal.temas[35].arquivos[2024]
    quando = dt.datetime(2024, 6, 15, 0, 0, 0)
    grade[0:1] = [
        _arq(
            "REGISTROS_2024-06-15.CSV",
            quando,
            b"",
            ano=2024,
            mes=6,
            tamanho=f"{16 + i},00Mb",
            modo="vazio",
        )
        for i in range(6)
    ]
    app.download_datasets([_voos(portal, 15)], tmp_path, workers=1)
    assert portal.contar("baixa") == 2 + tarifas._OUTRAS_COPIAS
    marca = tmp_path / VOOS / f"{VOOS}_2024-06-15@20240615.csv"
    assert manifest_sidecar_path(marca).exists()
