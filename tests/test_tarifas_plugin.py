"""Tarifas do DataSAS no fluxo do plugin (sync e check) contra o portal falso."""

from __future__ import annotations

import datetime as dt
import functools
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from quantilica.core.manifests import manifest_sidecar_path, read_manifest_sidecar

from anac_fetcher import plugin
from anac_fetcher.catalog import GROUP_ALIASES, GROUPS
from anac_fetcher.datasas import DataSAS, Ritmo, montar_endereco
from anac_fetcher.regen import REGENERATED_REASON
from anac_fetcher.tarifas import FonteDataSAS

from .datasas_falso import ArquivoFalso, PortalFalso, TemaFalso

pytest.importorskip("quantilica.cli.sdk")

GRUPO = "tarifas-aereas-domesticas"
CABECALHO = (
    b"nr_ano_referencia;nr_mes_referencia;sg_empresa_icao;sg_icao_origem;"
    b"sg_icao_destino;nr_tarifa;nr_assentos\r\n"
)
CSV = CABECALHO + b"2019;1;AZU;SBAC;SBAR;239,90;2\r\n2019;1;AZU;SBAC;SBBR;217,90;1\r\n"
OUTRO_CSV = CSV + b"2019;1;GLO;SBGR;SBSP;99,00;7\r\n"


def _arquivo(ano: int, mes: int, dia: int = 20, conteudo: bytes = CSV, **kw: Any):
    return ArquivoFalso(
        nome=f"{ano}{mes:02d}.CSV",
        data_hora=dt.datetime(ano, mes, dia, 10, 30, 5),
        ano=ano,
        mes=mes,
        tamanho="1,00Mb",
        conteudo=conteudo,
        **kw,
    )


@pytest.fixture
def portal() -> Iterator[PortalFalso]:
    tema = TemaFalso(
        14,
        "Tarifas Dom&#233;sticas",
        {
            2019: [_arquivo(2019, m) for m in (1, 2, 3)],
            2026: [
                _arquivo(2026, 4),
                ArquivoFalso(
                    nome="202605 (1).CSV",
                    data_hora=dt.datetime(2026, 6, 24, 10, 47, 3),
                    ano=2026,
                    mes=5,
                    conteudo=CSV,
                ),
            ],
        },
    )
    with PortalFalso([tema]) as servidor:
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


def _entrada(
    portal: PortalFalso, ano: int, mes: int, *, pendente: bool = False
) -> dict[str, Any]:
    entry: dict[str, Any] = {
        "id": f"{GRUPO}_{ano}-{mes:02d}",
        "base_id": GRUPO,
        "name": f"Tarifas {ano}-{mes:02d}",
        "url": montar_endereco(14, ano, mes, base_url=portal.url),
        "ext": "csv",
        "group": GRUPO,
        "source": "anac-datasas",
        "year": ano,
        "semester": None,
        "month": mes,
    }
    if pendente:
        entry["pending_publication"] = True
    return entry


def _caminho(saida: Path, ano: int, mes: int, carimbo: str) -> Path:
    return saida / GRUPO / f"{GRUPO}_{ano}-{mes:02d}@{carimbo}.csv"


def test_check_sem_nada_local_manda_baixar_pela_data_da_grade(
    app, portal: PortalFalso, tmp_path: Path
) -> None:
    plano = app.check_datasets([_entrada(portal, 2019, 1)], tmp_path, workers=1)
    (item,) = plano.items
    assert (item.action, item.reason) == ("download", "not-present")
    assert item.remote_size is None and item.remote_etag is None
    # 10:30:05 em Brasilia, 13:30:05 UTC; nome com o dia da grade.
    assert item.remote_last_modified == "Sun, 20 Jan 2019 13:30:05 GMT"
    assert item.local_path == str(_caminho(tmp_path, 2019, 1, "20190120"))
    assert portal.contar("baixa") == 0  # o check nao baixa nada


def test_sync_grava_o_csv_extraido_e_o_sidecar_com_a_data_da_grade(
    app, portal: PortalFalso, tmp_path: Path
) -> None:
    baixados, total, erros = app.download_datasets(
        [_entrada(portal, 2019, 1)], tmp_path, workers=1
    )
    assert (baixados, total, erros) == (1, 1, [])
    destino = _caminho(tmp_path, 2019, 1, "20190120")
    assert destino.read_bytes() == CSV
    manifest = read_manifest_sidecar(destino)
    assert manifest is not None
    assert manifest.size_bytes == len(CSV)
    assert manifest.source_meta is not None
    assert manifest.source_meta.last_modified == "2019-01-20T13:30:05Z"
    assert manifest.source_meta.modified_source == "catalogo"
    assert manifest.metadata["datasas_arquivo"] == "201901.CSV"
    assert not list(destino.parent.glob("*.tmp"))


def test_depois_do_download_o_check_diz_em_dia_com_o_tamanho_da_copia(
    app, portal: PortalFalso, tmp_path: Path
) -> None:
    entradas = [_entrada(portal, 2019, 1), _entrada(portal, 2019, 2)]
    app.download_datasets(entradas, tmp_path, workers=1)
    baixas = portal.contar("baixa")
    plano = app.check_datasets(entradas, tmp_path, workers=2)
    assert {(i.action, i.reason) for i in plano.items} == {
        ("skip-up-to-date", "local-fresh")
    }
    # Quem compara por tamanho precisa de um: o da copia em dia.
    assert {i.remote_size for i in plano.items} == {len(CSV)}
    # Repetir o sync nao baixa de novo.
    app.download_datasets(entradas, tmp_path, workers=1)
    assert portal.contar("baixa") == baixas


def test_uma_listagem_por_ano_na_execucao(
    app, portal: PortalFalso, tmp_path: Path
) -> None:
    entradas = [_entrada(portal, 2019, m) for m in (1, 2, 3)]
    app.check_datasets(entradas, tmp_path, workers=1)
    assert portal.contar("lista") == 1


def test_grade_mais_nova_com_o_mesmo_conteudo_e_descartada_como_regeracao(
    app, portal: PortalFalso, tmp_path: Path
) -> None:
    entrada = _entrada(portal, 2019, 1)
    app.download_datasets([entrada], tmp_path, workers=1)
    portal.temas[14].arquivos[2019][0].data_hora = dt.datetime(2019, 3, 5, 9, 0, 0)
    plano = app.check_datasets([entrada], tmp_path, workers=1)
    assert plano.items[0].reason == "not-present"  # carimbo novo, sem cópia
    assert plano.items[0].action == "download"
    _, _, erros = app.download_datasets([entrada], tmp_path, workers=1)
    assert erros == []
    assert (app.last_download_stats.skipped_items) == [
        (entrada["id"], REGENERATED_REASON)
    ]
    novo = _caminho(tmp_path, 2019, 1, "20190305")
    assert not novo.exists() and manifest_sidecar_path(novo).exists()
    assert _caminho(tmp_path, 2019, 1, "20190120").read_bytes() == CSV
    # Em dia pelo sidecar da copia descartada; o tamanho vem dele.
    depois = app.check_datasets([entrada], tmp_path, workers=1).items[0]
    assert (depois.action, depois.reason) == ("skip-up-to-date", "manifest-fresh")
    assert depois.remote_size == len(CSV)


def test_grade_mais_nova_com_conteudo_diferente_vira_versao_nova(
    app, portal: PortalFalso, tmp_path: Path
) -> None:
    entrada = _entrada(portal, 2019, 1)
    app.download_datasets([entrada], tmp_path, workers=1)
    arquivo = portal.temas[14].arquivos[2019][0]
    arquivo.data_hora = dt.datetime(2019, 3, 5, 9, 0, 0)
    arquivo.conteudo = OUTRO_CSV
    app.download_datasets([entrada], tmp_path, workers=1)
    assert _caminho(tmp_path, 2019, 1, "20190305").read_bytes() == OUTRO_CSV
    assert _caminho(tmp_path, 2019, 1, "20190120").read_bytes() == CSV


def test_reescrita_no_mesmo_dia_vira_versao_ao_lado_e_nada_e_sobrescrito(
    app, portal: PortalFalso, tmp_path: Path
) -> None:
    entrada = _entrada(portal, 2019, 1)
    app.download_datasets([entrada], tmp_path, workers=1)
    original = _caminho(tmp_path, 2019, 1, "20190120")
    sidecar_original = manifest_sidecar_path(original).read_bytes()
    arquivo = portal.temas[14].arquivos[2019][0]
    arquivo.data_hora = dt.datetime(2019, 1, 20, 18, 0, 0)  # 21:00 UTC
    arquivo.conteudo = OUTRO_CSV
    item = app.check_datasets([entrada], tmp_path, workers=1).items[0]
    assert (item.action, item.reason) == ("download", "remote-newer")
    _, _, erros = app.download_datasets([entrada], tmp_path, workers=1)
    assert erros == []
    # A primeira versao continua intacta (dado e sidecar); a nova entra com a hora.
    assert original.read_bytes() == CSV
    assert manifest_sidecar_path(original).read_bytes() == sidecar_original
    nova = _caminho(tmp_path, 2019, 1, "20190120T210000")
    assert nova.read_bytes() == OUTRO_CSV
    manifest = read_manifest_sidecar(nova)
    assert manifest is not None and manifest.source_meta is not None
    assert manifest.source_meta.last_modified == "2019-01-20T21:00:00Z"
    # Agora a versao mais nova do dia esta em dia, com o tamanho dela.
    depois = app.check_datasets([entrada], tmp_path, workers=1).items[0]
    assert (depois.action, depois.reason) == ("skip-up-to-date", "local-fresh")
    assert depois.remote_size == len(OUTRO_CSV)
    assert depois.local_path == str(nova)
    baixas = portal.contar("baixa")
    app.download_datasets([entrada], tmp_path, workers=1)
    assert portal.contar("baixa") == baixas


def test_reescrita_no_mesmo_dia_com_o_mesmo_conteudo_e_descartada(
    app, portal: PortalFalso, tmp_path: Path
) -> None:
    entrada = _entrada(portal, 2019, 1)
    app.download_datasets([entrada], tmp_path, workers=1)
    portal.temas[14].arquivos[2019][0].data_hora = dt.datetime(2019, 1, 20, 18, 0, 0)
    _, _, erros = app.download_datasets([entrada], tmp_path, workers=1)
    assert erros == []
    assert app.last_download_stats.skipped_items == [
        (entrada["id"], REGENERATED_REASON)
    ]
    descartada = _caminho(tmp_path, 2019, 1, "20190120T210000")
    assert not descartada.exists() and manifest_sidecar_path(descartada).exists()
    assert _caminho(tmp_path, 2019, 1, "20190120").read_bytes() == CSV
    # Em dia pelo sidecar da copia descartada, que e a versao mais nova do dia.
    depois = app.check_datasets([entrada], tmp_path, workers=1).items[0]
    assert (depois.action, depois.reason) == ("skip-up-to-date", "manifest-fresh")
    assert depois.remote_size == len(CSV)
    baixas = portal.contar("baixa")
    app.download_datasets([entrada], tmp_path, workers=1)
    assert portal.contar("baixa") == baixas


def test_plano_com_a_data_velha_nao_grava_nada(
    app, portal: PortalFalso, tmp_path: Path
) -> None:
    entrada = _entrada(portal, 2019, 1)
    app.download_datasets([entrada], tmp_path, workers=1)
    original = _caminho(tmp_path, 2019, 1, "20190120")
    antes = (original.read_bytes(), manifest_sidecar_path(original).read_bytes())
    arquivo = portal.temas[14].arquivos[2019][0]
    arquivo.data_hora = dt.datetime(2019, 3, 5, 9, 0, 0)
    arquivo.conteudo = OUTRO_CSV
    # sync --from-plan: o plano diz 20/01 (o carimbo do nome), a grade ja esta em marco.
    app._plan_head_dates = {entrada["url"]: dt.date(2019, 1, 20)}
    try:
        _, _, erros = app.download_datasets([entrada], tmp_path, workers=1, force=True)
    finally:
        app._plan_head_dates = None
    assert erros == []  # nao e falha de dado
    assert app.last_download_stats.skipped_items == [(entrada["id"], "plan-outdated")]
    assert (
        original.read_bytes(),
        manifest_sidecar_path(original).read_bytes(),
    ) == antes
    assert not _caminho(tmp_path, 2019, 1, "20190305").exists()
    # A proxima execucao, sem plano, refaz com a data de marco.
    app.download_datasets([entrada], tmp_path, workers=1)
    assert _caminho(tmp_path, 2019, 1, "20190305").read_bytes() == OUTRO_CSV
    assert original.read_bytes() == CSV


def test_plano_velho_sem_arquivo_local_tambem_nao_grava(
    app, portal: PortalFalso, tmp_path: Path
) -> None:
    entrada = _entrada(portal, 2019, 1)
    plano = app.check_datasets([entrada], tmp_path, workers=1)
    assert plano.items[0].local_path.endswith("@20190120.csv")
    portal.temas[14].arquivos[2019][0].data_hora = dt.datetime(2019, 3, 5, 9, 0, 0)
    app._fonte.fechar()
    app._plan_head_dates = {entrada["url"]: dt.date(2019, 1, 20)}
    try:
        _, _, erros = app.download_datasets([entrada], tmp_path, workers=1)
    finally:
        app._plan_head_dates = None
    assert erros == []
    assert app.last_download_stats.skipped_items == [(entrada["id"], "plan-outdated")]
    assert not (tmp_path / GRUPO).exists() or not list((tmp_path / GRUPO).iterdir())


def test_a_grade_do_cache_velha_nao_rotula_o_conteudo_novo(
    app, portal: PortalFalso, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from anac_fetcher import datasas

    # A sessao do download lista de novo (a grade dela venceu); a do cache da
    # execucao ficou com janeiro.
    monkeypatch.setattr(datasas, "VALIDADE_GRADE", 0.0)
    entrada = _entrada(portal, 2019, 1)
    # O check guarda a grade (de janeiro) no cache da execucao...
    app._fonte.arquivo(entrada["url"])
    # ... o portal reescreve o arquivo (marco, outro conteudo) e o download lista de
    # novo, na sessao dele: a data que vale e a da listagem que mandou o download.
    arquivo = portal.temas[14].arquivos[2019][0]
    arquivo.data_hora = dt.datetime(2019, 3, 5, 9, 0, 0)
    arquivo.conteudo = OUTRO_CSV
    resultado = app._fonte.baixar(
        entrada["url"],
        _caminho(tmp_path, 2019, 1, "20190120"),
        force=False,
        source_id="anac",
        dataset_id=GRUPO,
        producer="t",
    )
    assert resultado.pulado == "plan-outdated" and not resultado.gravado
    assert not (tmp_path / GRUPO).exists() or not list((tmp_path / GRUPO).iterdir())


def test_force_com_o_mesmo_conteudo_nao_cria_versao(
    app, portal: PortalFalso, tmp_path: Path
) -> None:
    entrada = _entrada(portal, 2019, 1)
    app.download_datasets([entrada], tmp_path, workers=1)
    app.download_datasets([entrada], tmp_path, workers=1, force=True)
    assert len(list((tmp_path / GRUPO).glob("*.csv"))) == 1
    assert len(list((tmp_path / GRUPO).glob("*.manifest.json"))) == 1


def test_force_com_conteudo_diferente_no_mesmo_dia_vai_para_a_versao_com_hora(
    app, portal: PortalFalso, tmp_path: Path
) -> None:
    entrada = _entrada(portal, 2019, 1)
    app.download_datasets([entrada], tmp_path, workers=1)
    arquivo = portal.temas[14].arquivos[2019][0]
    arquivo.conteudo = OUTRO_CSV  # mesma data e hora na grade, outro conteudo
    app.download_datasets([entrada], tmp_path, workers=1, force=True)
    assert _caminho(tmp_path, 2019, 1, "20190120").read_bytes() == CSV
    assert _caminho(tmp_path, 2019, 1, "20190120T133005").read_bytes() == OUTRO_CSV


def test_falha_do_sidecar_nao_deixa_dado_sem_sidecar(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from anac_fetcher import tarifas
    from anac_fetcher.datasas import Arquivo

    def quebra(*args: Any, **kwargs: Any) -> None:
        raise OSError("disco cheio")

    monkeypatch.setattr(tarifas, "write_manifest_sidecar", quebra)
    destino = tmp_path / f"{GRUPO}_2019-01@20190120.csv"
    arquivo = Arquivo(14, "201901.CSV", dt.datetime(2019, 1, 20, tzinfo=dt.UTC))
    with pytest.raises(OSError, match="disco cheio"):
        tarifas.gravar_csv(
            destino,
            CSV,
            url="u",
            source_id="anac",
            dataset_id=GRUPO,
            producer="t",
            arquivo=arquivo,
        )
    assert list(tmp_path.iterdir()) == []


def test_gravar_csv_nao_sobrescreve(tmp_path: Path) -> None:
    from anac_fetcher import tarifas
    from anac_fetcher.datasas import Arquivo

    destino = tmp_path / f"{GRUPO}_2019-01@20190120.csv"
    destino.write_bytes(b"antigo")
    arquivo = Arquivo(14, "201901.CSV", dt.datetime(2019, 1, 20, tzinfo=dt.UTC))
    with pytest.raises(FileExistsError):
        tarifas.gravar_csv(
            destino,
            CSV,
            url="u",
            source_id="anac",
            dataset_id=GRUPO,
            producer="t",
            arquivo=arquivo,
        )
    assert destino.read_bytes() == b"antigo"


def test_carimbo_do_nome_le_o_dia_e_a_hora() -> None:
    from anac_fetcher.tarifas import caminho_com_hora, carimbo_do_nome

    assert carimbo_do_nome(Path("x_2019-01@20190120.csv")) == (
        dt.date(2019, 1, 20),
        None,
    )
    assert carimbo_do_nome(Path("x_2019-01@20190120T210000.csv")) == (
        dt.date(2019, 1, 20),
        "210000",
    )
    assert carimbo_do_nome(Path("x_2019-01.csv")) is None
    novo = caminho_com_hora(
        Path("p/x_2019-01@20190120.csv"),
        dt.datetime(2019, 1, 20, 21, 0, 5, tzinfo=dt.UTC),
    )
    assert novo == Path("p/x_2019-01@20190120T210005.csv")


def test_force_baixa_de_novo(app, portal: PortalFalso, tmp_path: Path) -> None:
    entrada = _entrada(portal, 2019, 1)
    app.download_datasets([entrada], tmp_path, workers=1)
    app.download_datasets([entrada], tmp_path, workers=1, force=True)
    assert portal.contar("baixa") == 2


def test_nome_fora_do_padrao_da_fonte(app, portal: PortalFalso, tmp_path: Path) -> None:
    _, _, erros = app.download_datasets(
        [_entrada(portal, 2026, 5)], tmp_path, workers=1
    )
    assert erros == []
    assert _caminho(tmp_path, 2026, 5, "20260624").read_bytes() == CSV


def test_mes_pendente_fora_da_grade_nao_e_erro(
    app, portal: PortalFalso, tmp_path: Path
) -> None:
    entrada = _entrada(portal, 2026, 6, pendente=True)
    _, _, erros = app.download_datasets([entrada], tmp_path, workers=1)
    assert erros == []
    assert app.last_download_stats.skipped_items == [
        (entrada["id"], "pending-publication")
    ]
    item = app.check_datasets([entrada], tmp_path, workers=1).items[0]
    assert (item.action, item.reason) == ("skip-unavailable", "pending-publication")


def test_ano_que_o_portal_nao_oferece_e_pendente_ou_erro(
    app, portal: PortalFalso, tmp_path: Path
) -> None:
    pendente = _entrada(portal, 2027, 1, pendente=True)
    firme = _entrada(portal, 2027, 2)
    _, _, erros = app.download_datasets([pendente, firme], tmp_path, workers=1)
    assert [e[0] for e in erros] == [firme["id"]]
    assert "não oferece o ano 2027" in erros[0][1]
    itens = {i.id: i for i in app.check_datasets([pendente, firme], tmp_path).items}
    assert itens[pendente["id"]].reason == "pending-publication"
    assert itens[firme["id"]].reason == "listing-error"
    assert "não oferece o ano 2027" in itens[firme["id"]].entry["error"]
    # Nada foi baixado do primeiro ano por engano.
    assert portal.contar("baixa") == 0


def test_mes_ausente_da_grade_sem_marca_de_pendente_e_erro(
    app, portal: PortalFalso, tmp_path: Path
) -> None:
    firme = _entrada(portal, 2026, 6)
    _, _, erros = app.download_datasets([firme], tmp_path, workers=1)
    assert len(erros) == 1 and "não está na grade" in erros[0][1]
    item = app.check_datasets([firme], tmp_path).items[0]
    assert (item.action, item.reason) == ("skip-unavailable", "listing-error")
    assert item.entry["error_class"] == "ArquivoNaoPublicadoError"


def test_arquivo_vazio_na_fonte_e_erro_e_nada_e_gravado(
    app, portal: PortalFalso, tmp_path: Path
) -> None:
    portal.temas[14].arquivos[2019][1].modo = "vazio"
    _, _, erros = app.download_datasets(
        [_entrada(portal, 2019, 2)], tmp_path, workers=1
    )
    assert len(erros) == 1 and "sem nenhum membro" in erros[0][1]
    assert not (tmp_path / GRUPO).exists() or not list((tmp_path / GRUPO).iterdir())


def test_cabecalho_desconhecido_e_erro_e_nada_e_gravado(
    app, portal: PortalFalso, tmp_path: Path
) -> None:
    portal.temas[14].arquivos[2019][2].conteudo = b"A;B;C\r\n1;2;3\r\n"
    _, _, erros = app.download_datasets(
        [_entrada(portal, 2019, 3)], tmp_path, workers=1
    )
    assert len(erros) == 1 and "cabeçalho que a fonte nunca publicou" in erros[0][1]
    assert not (tmp_path / GRUPO).exists() or not list((tmp_path / GRUPO).iterdir())


@pytest.mark.parametrize(
    "conteudo",
    [
        # rótulos descritivos em latin-1
        "Ano de Referência;Mês de Referência;ICAO Empresa Aérea;"
        "ICAO Aeródromo Origem;ICAO Aeródromo Destino;Tarifa-N;"
        "Assentos Comercializados\r\n2019;3;AZU;SBAC;SBAR;239,9;2\r\n",
        # entre aspas e com a coluna de índice sem nome
        '"";"Ano de Referência";"Mês de Referência";"ICAO Empresa Aérea";'
        '"ICAO Aeródromo Origem";"ICAO Aeródromo Destino";"Tarifa-N";'
        '"Assentos Comercializados"\r\n"1";2019;3;"AZU";"SBAC";"SBAR";"239,";2\r\n',
    ],
)
def test_cabecalho_descritivo_e_baixado_como_veio(
    app, portal: PortalFalso, tmp_path: Path, conteudo: str
) -> None:
    bruto = conteudo.encode("latin-1")
    portal.temas[14].arquivos[2019][2].conteudo = bruto
    baixados, _, erros = app.download_datasets(
        [_entrada(portal, 2019, 3)], tmp_path, workers=1
    )
    assert (baixados, erros) == (1, [])
    assert _caminho(tmp_path, 2019, 3, "20190320").read_bytes() == bruto


def test_dois_workers_baixam_em_paralelo(
    app, portal: PortalFalso, tmp_path: Path
) -> None:
    entradas = [_entrada(portal, 2019, m) for m in (1, 2, 3)] + [
        _entrada(portal, 2026, 4),
        _entrada(portal, 2026, 5),
    ]
    baixados, total, erros = app.download_datasets(entradas, tmp_path, workers=2)
    assert (baixados, total, erros) == (5, 5, [])
    assert len(list((tmp_path / GRUPO).glob("*.csv"))) == 5


def test_sync_a_partir_do_plano_usa_a_data_do_plano_no_carimbo(
    app, portal: PortalFalso, tmp_path: Path
) -> None:
    entrada = _entrada(portal, 2019, 1)
    item = app.check_datasets([entrada], tmp_path, workers=1).items[0]
    app._plan_head_dates = {item.url: dt.date(2019, 1, 20)}
    try:
        app.download_datasets([entrada], tmp_path, workers=1)
    finally:
        app._plan_head_dates = None
    assert _caminho(tmp_path, 2019, 1, "20190120").exists()


def test_no_maximo_duas_sessoes_e_conexoes_com_muitos_workers(
    app, portal: PortalFalso, tmp_path: Path
) -> None:
    import threading
    import time

    ativos = 0
    maximo = 0
    sessoes = []
    trava = threading.Lock()

    class Medidor(DataSAS):
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            super().__init__(*args, **kwargs)
            with trava:
                sessoes.append(self)

        def baixar_unico_com_arquivo(self, *args: Any, **kwargs: Any):
            nonlocal ativos, maximo
            with trava:
                ativos += 1
                maximo = max(maximo, ativos)
            time.sleep(0.05)
            try:
                return super().baixar_unico_com_arquivo(*args, **kwargs)
            finally:
                with trava:
                    ativos -= 1

    app._fonte = FonteDataSAS(
        portal.url,
        ritmo=Ritmo(0),
        sessao=functools.partial(Medidor, tentativas=1, atraso_entre_tentativas=0),
    )
    entradas = [_entrada(portal, 2019, m) for m in (1, 2, 3)] + [
        _entrada(portal, 2026, 4),
        _entrada(portal, 2026, 5),
    ]
    _, _, erros = app.download_datasets(entradas, tmp_path, workers=5)
    assert erros == []
    assert 1 <= maximo <= 2
    assert len(sessoes) <= 2
    assert portal.contar("GET") <= 2  # uma abertura por sessao, nao por thread
    app.check_datasets(entradas, tmp_path, workers=5)
    assert portal.contar("GET") <= 4  # o fechar() da execucao anterior zera as sessoes


def test_plano_velho_sem_force_com_versao_local_tambem_nao_grava(
    app, portal: PortalFalso, tmp_path: Path
) -> None:
    entrada = _entrada(portal, 2019, 1)
    app.download_datasets([entrada], tmp_path, workers=1)
    original = _caminho(tmp_path, 2019, 1, "20190120")
    antes = (original.read_bytes(), manifest_sidecar_path(original).read_bytes())
    arquivo = portal.temas[14].arquivos[2019][0]
    arquivo.data_hora = dt.datetime(2019, 3, 5, 9, 0, 0)
    arquivo.conteudo = OUTRO_CSV
    app._fonte.fechar()
    app._plan_head_dates = {entrada["url"]: dt.date(2019, 1, 20)}
    try:
        _, _, erros = app.download_datasets([entrada], tmp_path, workers=1)
    finally:
        app._plan_head_dates = None
    assert erros == []
    assert app.last_download_stats.skipped_items == [(entrada["id"], "plan-outdated")]
    assert (
        original.read_bytes(),
        manifest_sidecar_path(original).read_bytes(),
    ) == antes
    assert len(list((tmp_path / GRUPO).glob("*.csv"))) == 1


def _arquivo_da_grade(dia: dt.datetime):
    from anac_fetcher.datasas import Arquivo

    return Arquivo(14, "201901.CSV", dia.replace(tzinfo=dt.UTC), 2019, 1)


def _args(arquivo):
    return {
        "url": "u",
        "source_id": "anac",
        "dataset_id": GRUPO,
        "producer": "t",
        "arquivo": arquivo,
    }


def test_corrida_o_nome_ocupado_no_meio_vai_para_a_versao_com_hora(
    app, portal: PortalFalso, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Outro processo grava o nome entre a decisao e a gravacao: nada se perde."""
    from anac_fetcher import tarifas

    entrada = _entrada(portal, 2019, 1)
    alvo = _caminho(tmp_path, 2019, 1, "20190120")
    concorrente = _arquivo_da_grade(dt.datetime(2019, 1, 20, 12, 0, 0))
    original = tarifas.FonteDataSAS._destino
    chamadas = []

    def destino_com_corrida(output, arquivo, dados):
        decisao = original(output, arquivo, dados)
        if not chamadas:  # so na primeira decisao: "output" ainda livre
            tarifas.gravar_csv(alvo, OUTRO_CSV, **_args(concorrente))
        chamadas.append(decisao)
        return decisao

    monkeypatch.setattr(
        tarifas.FonteDataSAS, "_destino", staticmethod(destino_com_corrida)
    )
    _, _, erros = app.download_datasets([entrada], tmp_path, workers=1)
    assert erros == []
    assert [c[0] for c in chamadas] == ["gravar", "gravar"]
    # A versao do concorrente continua inteira; a nossa entrou com a hora.
    assert alvo.read_bytes() == OUTRO_CSV
    assert read_manifest_sidecar(alvo).size_bytes == len(OUTRO_CSV)
    nova = _caminho(tmp_path, 2019, 1, "20190120T133005")
    assert nova.read_bytes() == CSV
    assert read_manifest_sidecar(nova).size_bytes == len(CSV)


def test_corrida_com_o_mesmo_conteudo_nao_duplica(
    app, portal: PortalFalso, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from anac_fetcher import tarifas

    entrada = _entrada(portal, 2019, 1)
    alvo = _caminho(tmp_path, 2019, 1, "20190120")
    igual = _arquivo_da_grade(dt.datetime(2019, 1, 20, 13, 30, 5))
    original = tarifas.FonteDataSAS._destino
    chamadas = []

    def destino_com_corrida(output, arquivo, dados):
        decisao = original(output, arquivo, dados)
        if not chamadas:
            tarifas.gravar_csv(alvo, CSV, **_args(igual))
        chamadas.append(decisao)
        return decisao

    monkeypatch.setattr(
        tarifas.FonteDataSAS, "_destino", staticmethod(destino_com_corrida)
    )
    _, _, erros = app.download_datasets([entrada], tmp_path, workers=1)
    assert erros == []
    assert [c[0] for c in chamadas] == ["gravar", "nada"]
    assert len(list((tmp_path / GRUPO).glob("*.csv"))) == 1


def _gravar_em_processo(destino: str, conteudo: bytes, fila, barreira) -> None:
    from anac_fetcher import tarifas

    arquivo = _arquivo_da_grade(dt.datetime(2019, 1, 20, 13, 30, 5))
    barreira.wait()
    try:
        tarifas.gravar_csv(Path(destino), conteudo, **_args(arquivo))
        fila.put("gravou")
    except FileExistsError:
        fila.put("existia")


@pytest.mark.filterwarnings(
    "ignore:This process .* is multi-threaded:DeprecationWarning"
)
def test_dois_processos_gravando_o_mesmo_nome_so_um_vence(tmp_path: Path) -> None:
    import multiprocessing

    contexto = multiprocessing.get_context("fork")
    for rodada in range(10):
        destino = tmp_path / f"r{rodada}" / f"{GRUPO}_2019-01@20190120.csv"
        destino.parent.mkdir()
        fila = contexto.Queue()
        barreira = contexto.Barrier(2)
        conteudos = [CSV, OUTRO_CSV]
        processos = [
            contexto.Process(
                target=_gravar_em_processo, args=(str(destino), c, fila, barreira)
            )
            for c in conteudos
        ]
        for processo in processos:
            processo.start()
        for processo in processos:
            processo.join(30)
            assert processo.exitcode == 0
        resultados = sorted(fila.get(timeout=5) for _ in processos)
        assert resultados == ["existia", "gravou"]
        manifest = read_manifest_sidecar(destino)
        assert manifest is not None
        # O sidecar descreve exatamente o dado que ficou.
        import hashlib

        assert manifest.sha256 == hashlib.sha256(destino.read_bytes()).hexdigest()
        assert not list(destino.parent.glob("*.tmp"))


def test_temporarios_de_threads_nao_colidem(tmp_path: Path) -> None:
    import threading

    from anac_fetcher import tarifas

    arquivo = _arquivo_da_grade(dt.datetime(2019, 1, 20, 13, 30, 5))
    destinos = [tmp_path / f"{GRUPO}_2019-01@2019012{i}.csv" for i in range(8)]
    erros = []

    def grava(destino: Path) -> None:
        try:
            tarifas.gravar_csv(destino, CSV, **_args(arquivo))
        except Exception as exc:  # noqa: BLE001
            erros.append(exc)

    # Mesmo nome base, mesma pasta, mesmo processo: o temporario e unico por chamada.
    threads = [threading.Thread(target=grava, args=(d,)) for d in destinos]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert erros == []
    assert all(d.read_bytes() == CSV for d in destinos)


def test_destino_com_a_versao_com_hora_ja_existente_e_diferente_e_erro(
    app, portal: PortalFalso, tmp_path: Path
) -> None:
    from anac_fetcher import tarifas
    from anac_fetcher.datasas import DataSASError

    base = _caminho(tmp_path, 2019, 1, "20190120")
    tarifas.gravar_csv(
        base, CSV, **_args(_arquivo_da_grade(dt.datetime(2019, 1, 20, 10, 0, 0)))
    )
    tarifas.gravar_csv(
        _caminho(tmp_path, 2019, 1, "20190120T150000"),
        OUTRO_CSV,
        **_args(_arquivo_da_grade(dt.datetime(2019, 1, 20, 15, 0, 0))),
    )
    # O portal entrega, para a mesma data e hora, um terceiro conteudo.
    novo = _arquivo_da_grade(dt.datetime(2019, 1, 20, 15, 0, 0))
    with pytest.raises(DataSASError, match="nada foi sobrescrito"):
        tarifas.FonteDataSAS._destino(base, novo, CSV + b"x\r\n")


def test_arquivo_de_hora_zero_nao_colide_com_o_do_dia(tmp_path: Path) -> None:
    from anac_fetcher import tarifas

    base = _caminho(tmp_path, 2019, 1, "20190121")
    meia_noite = _caminho(tmp_path, 2019, 1, "20190121T000000")
    for caminho, hora in ((base, 0), (meia_noite, 1)):
        tarifas.gravar_csv(
            caminho,
            CSV + bytes([hora]),
            **_args(_arquivo_da_grade(dt.datetime(2019, 1, 21, 0, 0, hora))),
        )
    # As duas contam, e a ordem e a do host: o nome com hora vence o do dia puro.
    assert tarifas._versoes_do_dia(base) == [meia_noite, base]
    assert tarifas._versoes_do_dia(meia_noite) == [meia_noite, base]


def test_dado_sem_sidecar_nao_esta_em_dia_e_o_sidecar_e_reparado(
    app, portal: PortalFalso, tmp_path: Path
) -> None:
    entrada = _entrada(portal, 2019, 1)
    app.download_datasets([entrada], tmp_path, workers=1)
    original = _caminho(tmp_path, 2019, 1, "20190120")
    manifest_sidecar_path(original).unlink()  # queda entre o dado e o sidecar
    item = app.check_datasets([entrada], tmp_path, workers=1).items[0]
    assert (item.action, item.reason) == ("download", "remote-newer")
    # O mesmo conteudo: so o sidecar volta; nenhuma versao nova.
    _, _, erros = app.download_datasets([entrada], tmp_path, workers=1)
    assert erros == []
    assert len(list((tmp_path / GRUPO).glob("*.csv"))) == 1
    reparado = read_manifest_sidecar(original)
    assert reparado is not None and reparado.size_bytes == len(CSV)
    assert reparado.source_meta.last_modified == "2019-01-20T13:30:05Z"
    depois = app.check_datasets([entrada], tmp_path, workers=1).items[0]
    assert (depois.action, depois.reason) == ("skip-up-to-date", "local-fresh")


def test_dado_sem_sidecar_com_conteudo_diferente_vira_versao_com_hora(
    app, portal: PortalFalso, tmp_path: Path
) -> None:
    entrada = _entrada(portal, 2019, 1)
    app.download_datasets([entrada], tmp_path, workers=1)
    original = _caminho(tmp_path, 2019, 1, "20190120")
    manifest_sidecar_path(original).unlink()
    portal.temas[14].arquivos[2019][0].conteudo = OUTRO_CSV
    app.download_datasets([entrada], tmp_path, workers=1)
    assert original.read_bytes() == CSV  # intacto, ainda sem sidecar
    assert _caminho(tmp_path, 2019, 1, "20190120T133005").read_bytes() == OUTRO_CSV
