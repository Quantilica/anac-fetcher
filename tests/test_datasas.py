"""Cliente do DataSAS contra o servidor falso (``tests/datasas_falso.py``)."""

from __future__ import annotations

import datetime as dt
import threading
from collections.abc import Iterator

import pytest

from anac_fetcher import datasas
from anac_fetcher.datasas import (
    AnoNaoOferecidoError,
    ArquivoAusenteError,
    ArquivoVazioError,
    DataSAS,
    PortalIndisponivelError,
    RespostaInesperadaError,
    Ritmo,
    TemaInexistenteError,
    ZipInesperadoError,
)

from .datasas_falso import ArquivoFalso, PortalFalso, TemaFalso, zip_de

CSV_2019 = b"ANO;MES;EMPRESA\r\n2019;1;AZU\r\n"
CSV_2026 = b"nr_ano_referencia;nr_mes_referencia\r\n2026;5\r\n"


def _dia(indice: int) -> dt.date:
    return dt.date(2026, 1, 1) + dt.timedelta(days=indice)


def _tarifas(ano: int, mes: int, **extra) -> ArquivoFalso:
    return ArquivoFalso(
        nome=f"{ano}{mes:02d}.CSV",
        data_hora=dt.datetime(ano, mes, 20, 10, 30, 5),
        ano=ano,
        mes=mes,
        tamanho="12,47Mb",
        conteudo=CSV_2019,
        **extra,
    )


def _temas() -> list[TemaFalso]:
    maio = ArquivoFalso(
        nome="202605 (1).CSV",
        data_hora=dt.datetime(2026, 6, 24, 10, 47, 3),
        ano=2026,
        mes=5,
        tamanho="25,68Mb",
        conteudo=CSV_2026,
    )
    return [
        TemaFalso(
            2,
            "Dados Estat&#237;sticos - Mensais",
            {
                None: [
                    ArquivoFalso(
                        "BASE_10_ANOS.ZIP",
                        dt.datetime(2026, 11, 12, 22, 4, 44),
                        tamanho="15,36Mb",
                        conteudo=b"base",
                    ),
                    ArquivoFalso(
                        "RESUMO_ANUAL_2026.CSV",
                        dt.datetime(2026, 11, 12, 19, 32, 7),
                        tamanho="7,92Mb",
                        conteudo=b"resumo",
                    ),
                ]
            },
            colunas=("nome", "data", "tamanho"),
        ),
        TemaFalso(
            14,
            "Tarifas Dom&#233;sticas",
            {
                2019: [_tarifas(2019, m) for m in (1, 2, 3)],
                2026: [_tarifas(2026, 4), maio, _tarifas(2026, 6)],
                2027: [_tarifas(2027, 1)],
            },
            anos_enganosos=(2027,),
        ),
        TemaFalso(
            17,
            "Tarifas Internacionais",
            {
                2011: [
                    ArquivoFalso(
                        f"INTERNACIONAL_2011-{m:02d}.CSV",
                        dt.datetime(2017, 8, 7, 18, 27, 3),
                        ano=2011,
                        mes=m,
                        modo="vazio",
                    )
                    for m in (1, 2)
                ],
                2025: [
                    ArquivoFalso(
                        "INTERNACIONAL_2025-12.CSV",
                        dt.datetime(2026, 3, 10, 11, 59, 22),
                        ano=2025,
                        mes=12,
                        tamanho="2,07Mb",
                        conteudo=b"intl",
                    )
                ],
            },
        ),
        TemaFalso(
            1,
            "Microdados",
            {
                2000: [
                    ArquivoFalso(
                        "BASICA2000-01.ZIP",
                        dt.datetime(2026, 10, 14, 9, 57, 59),
                        ano=2000,
                        mes=1,
                        tamanho="5,09Mb",
                        conteudo=b"txt",
                        modo="zip-de-zip",
                    )
                ]
            },
        ),
        TemaFalso(
            35,
            "Voos em frequ&#234;ncias",
            {
                2026: [
                    ArquivoFalso(
                        f"REGISTROS_{_dia(d):%Y-%m-%d}.CSV",
                        dt.datetime.combine(_dia(d), dt.time()),
                        ano=2026,
                        mes=_dia(d).month,
                        tamanho="27,05Mb",
                        conteudo=f"dia {d}".encode(),
                    )
                    for d in range(350)
                ]
            },
        ),
    ]


@pytest.fixture
def portal() -> Iterator[PortalFalso]:
    with PortalFalso(_temas()) as servidor:
        yield servidor


@pytest.fixture
def cliente(portal: PortalFalso) -> Iterator[DataSAS]:
    with DataSAS(
        portal.url, ritmo=Ritmo(0), tentativas=1, atraso_entre_tentativas=0
    ) as c:
        yield c


def test_listar_le_as_colunas_da_grade(cliente: DataSAS) -> None:
    arquivos = cliente.listar(14, 2019)
    assert [a.nome for a in arquivos] == ["201901.CSV", "201902.CSV", "201903.CSV"]
    primeiro = arquivos[0]
    assert (primeiro.ano, primeiro.mes, primeiro.tamanho) == (2019, 1, "12,47Mb")
    assert primeiro.empresa
    assert primeiro.filtro_ano == 2019
    # Hora de Brasilia (UTC-3): 10:30 vira 13:30 UTC.
    assert primeiro.data_utc == dt.datetime(2019, 1, 20, 13, 30, 5, tzinfo=dt.UTC)


def test_nome_fora_do_padrao_vem_da_grade(cliente: DataSAS) -> None:
    arquivo = cliente.procurar(14, 2026, mes=5)
    assert arquivo.nome == "202605 (1).CSV"
    assert cliente.baixar_unico(14, arquivo.nome, 2026) == CSV_2026


def test_ano_que_o_tema_nao_oferece_e_erro_nao_o_primeiro_ano(
    cliente: DataSAS, portal: PortalFalso
) -> None:
    with pytest.raises(AnoNaoOferecidoError, match="2030"):
        cliente.listar(17, 2030)
    # Nenhuma requisicao de grade foi feita para o ano ausente.
    assert portal.contar("lista") == 0


def test_ano_do_filtro_que_o_portal_nao_serve_e_erro(cliente: DataSAS) -> None:
    # O filtro oferece 2027, mas o servidor devolve a grade do primeiro ano.
    with pytest.raises(RespostaInesperadaError, match="ano 2019"):
        cliente.listar(14, 2027)


def test_tema_inexistente(cliente: DataSAS) -> None:
    with pytest.raises(TemaInexistenteError, match="999"):
        cliente.listar(999, 2019)


def test_tema_sem_filtro_de_ano_traz_so_nome_data_e_tamanho(cliente: DataSAS) -> None:
    arquivos = cliente.listar(2)
    assert [a.nome for a in arquivos] == ["BASE_10_ANOS.ZIP", "RESUMO_ANUAL_2026.CSV"]
    assert arquivos[0].ano is None and arquivos[0].mes is None
    assert arquivos[0].empresa is None
    assert arquivos[0].tamanho == "15,36Mb"
    assert cliente.anos(2) is None
    assert cliente.baixar_unico(2, "RESUMO_ANUAL_2026.CSV") == b"resumo"


def test_ano_em_tema_sem_filtro_e_ausente_em_tema_com_filtro(cliente: DataSAS) -> None:
    with pytest.raises(ValueError, match="não tem filtro de ano"):
        cliente.listar(2, 2026)
    with pytest.raises(ValueError, match="exige o ano"):
        cliente.listar(14)


def test_grade_diaria_de_centenas_de_linhas(cliente: DataSAS) -> None:
    arquivos = cliente.listar(35, 2026)
    assert len(arquivos) == 350
    assert arquivos[0].nome == "REGISTROS_2026-01-01.CSV"
    # Dois dias do mesmo mes: o ano e o mes nao identificam o arquivo, o nome sim.
    assert sum(1 for a in arquivos if a.mes == 1) == 31
    with pytest.raises(ArquivoAusenteError, match="31 arquivo"):
        cliente.procurar(35, 2026, mes=1)
    assert cliente.baixar_unico(35, "REGISTROS_2026-12-03.CSV", 2026) == b"dia 336"


def test_baixar_devolve_os_membros_sem_supor_o_formato(cliente: DataSAS) -> None:
    membros = cliente.baixar(1, "BASICA2000-01.ZIP", 2000)
    assert [m.nome for m in membros] == ["BASICA2000-01.ZIP"]
    assert membros[0].conteudo[:2] == b"PK"  # ZIP dentro do ZIP
    assert cliente.anos(1) == [2000]


def test_zip_sem_membros_e_arquivo_vazio_na_fonte(cliente: DataSAS) -> None:
    assert cliente.baixar(17, "INTERNACIONAL_2011-01.CSV", 2011) == []
    with pytest.raises(ArquivoVazioError, match="sem nenhum membro"):
        cliente.baixar_unico(17, "INTERNACIONAL_2011-02.CSV", 2011)


def test_zip_com_dois_membros(portal: PortalFalso, cliente: DataSAS) -> None:
    portal.temas[14].arquivos[2019][0].modo = "dois"
    assert len(cliente.baixar(14, "201901.CSV", 2019)) == 2
    with pytest.raises(ZipInesperadoError, match="2 membros"):
        cliente.baixar_unico(14, "201901.CSV", 2019)


def test_zip_sem_o_arquivo_pedido_indica_grade_deslocada(
    portal: PortalFalso, cliente: DataSAS
) -> None:
    portal.temas[14].arquivos[2019][1].modo = "outro-nome"
    with pytest.raises(RespostaInesperadaError, match="mudado de posição"):
        cliente.baixar(14, "201902.CSV", 2019)


def test_html_com_status_200_no_lugar_do_zip(
    portal: PortalFalso, cliente: DataSAS
) -> None:
    portal.temas[14].arquivos[2019][2].modo = "html"
    with pytest.raises(RespostaInesperadaError, match="não veio em ZIP"):
        cliente.baixar(14, "201903.CSV", 2019)


def test_pagina_de_manutencao_na_abertura(portal: PortalFalso) -> None:
    portal.soft_200_na_abertura = True
    with DataSAS(portal.url, ritmo=Ritmo(0), tentativas=1) as c:
        with pytest.raises(RespostaInesperadaError, match="__VIEWSTATE"):
            c.listar(14, 2019)


def test_arquivo_fora_da_grade(cliente: DataSAS) -> None:
    with pytest.raises(ArquivoAusenteError, match="999912.CSV"):
        cliente.baixar(14, "999912.CSV", 2019)


def test_sessao_expirada_e_refeita_uma_vez(
    portal: PortalFalso, cliente: DataSAS
) -> None:
    cliente.listar(14, 2019)
    portal.expirar_sessoes()
    # O estado guardado agora e recusado (HTTP 500): o cliente abre outra sessao,
    # lista de novo e baixa.
    assert cliente.baixar_unico(14, "201902.CSV", 2019) == CSV_2019
    assert portal.contar("POST-estado-invalido") >= 1


def test_estado_recusado_duas_vezes_e_erro(
    portal: PortalFalso, cliente: DataSAS
) -> None:
    portal.falhar_baixar_com_500 = True
    with pytest.raises(PortalIndisponivelError, match="duas vezes"):
        cliente.baixar(14, "201901.CSV", 2019)


def test_a_grade_do_ano_e_reaproveitada_nos_downloads(
    portal: PortalFalso, cliente: DataSAS
) -> None:
    for nome in ("201901.CSV", "201902.CSV", "201903.CSV"):
        cliente.baixar_unico(14, nome, 2019)
    assert portal.contar("lista") == 1
    assert portal.contar("baixa") == 3
    assert portal.contar("GET") == 1
    # Outro ano: lista de novo; voltar ao anterior tambem.
    cliente.baixar_unico(14, "202604.CSV", 2026)
    cliente.baixar_unico(14, "201901.CSV", 2019)
    assert portal.contar("lista") == 3


def test_trocar_de_tema_na_mesma_sessao(portal: PortalFalso, cliente: DataSAS) -> None:
    assert cliente.listar(14, 2019)
    assert cliente.listar(17, 2025)[0].nome == "INTERNACIONAL_2025-12.CSV"
    assert cliente.baixar_unico(17, "INTERNACIONAL_2025-12.CSV", 2025) == b"intl"
    assert cliente.baixar_unico(14, "201901.CSV", 2019) == CSV_2019


def test_duas_sessoes_em_threads_com_um_ritmo_so(portal: PortalFalso) -> None:
    ritmo = Ritmo(0.05)
    resultados: list[bytes] = []

    def trabalho(tema: int, ano: int, nome: str) -> None:
        with DataSAS(portal.url, ritmo=ritmo, tentativas=1) as c:
            resultados.append(c.baixar_unico(tema, nome, ano))

    threads = [
        threading.Thread(target=trabalho, args=(14, 2019, "201901.CSV")),
        threading.Thread(target=trabalho, args=(17, 2025, "INTERNACIONAL_2025-12.CSV")),
    ]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=30)
    assert sorted(resultados) == sorted([CSV_2019, b"intl"])


def test_ritmo_espera_o_intervalo_entre_requisicoes() -> None:
    agora = [100.0]
    dormiu: list[float] = []

    def dormir(s: float) -> None:
        dormiu.append(s)
        agora[0] += s

    ritmo = Ritmo(1.0, relogio=lambda: agora[0], dormir=dormir)
    ritmo.esperar()  # a primeira nao espera
    agora[0] += 0.25
    ritmo.esperar()
    ritmo.esperar()
    assert dormiu == pytest.approx([0.75, 1.0])


def test_o_ritmo_padrao_e_de_uma_requisicao_por_segundo() -> None:
    assert datasas.RITMO_PADRAO.intervalo == 1.0
    with DataSAS("http://127.0.0.1:9/x") as c:
        assert c._ritmo is datasas.RITMO_PADRAO


def test_portal_fora_do_ar_tem_mensagem_propria() -> None:
    with DataSAS("http://127.0.0.1:9/x", ritmo=Ritmo(0), tentativas=1) as c:
        with pytest.raises(PortalIndisponivelError, match="não respondeu"):
            c.listar(14, 2019)


def test_endereco_sintetico_ida_e_volta() -> None:
    url = datasas.montar_endereco(14, 2026, 5)
    assert url == f"{datasas.BASE_URL}?tema=14&ano=2026&mes=5"
    assert datasas.ler_endereco(url) == datasas.Endereco(14, 2026, 5, None)
    com_nome = datasas.montar_endereco(35, 2026, arquivo="REGISTROS_2026-12-14.CSV")
    assert datasas.ler_endereco(com_nome) == datasas.Endereco(
        35, 2026, None, "REGISTROS_2026-12-14.CSV"
    )
    assert datasas.ler_endereco("https://exemplo.org/x?tema=14") is None
    assert datasas.ler_endereco(f"{datasas.BASE_URL}?tema=abc") is None


def test_zip_corrompido(portal: PortalFalso, cliente: DataSAS) -> None:
    corpo = zip_de(("201901.CSV", b"x" * 10))
    portal.temas[14].arquivos[2019][0].conteudo = b"x" * 10
    # Um ZIP com a assinatura mas truncado: o cliente recusa com mensagem propria.
    with pytest.raises(ZipInesperadoError, match="corrompido"):
        datasas.DataSAS._abrir_zip(corpo[: len(corpo) // 2], "201901.CSV")


def test_sessao_perdida_com_html_200_na_listagem_e_refeita_uma_vez(
    portal: PortalFalso, cliente: DataSAS
) -> None:
    # O portal devolve a pagina inicial (outro tema) com HTTP 200 no lugar da grade.
    portal.perder_sessao_nas_listagens = 1
    arquivos = cliente.listar(14, 2019)
    assert [a.nome for a in arquivos] == ["201901.CSV", "201902.CSV", "201903.CSV"]
    assert portal.contar("GET") == 2  # a sessao foi reaberta


def test_sessao_perdida_com_html_200_duas_vezes_e_erro(
    portal: PortalFalso, cliente: DataSAS
) -> None:
    portal.perder_sessao_nas_listagens = 5
    with pytest.raises(PortalIndisponivelError, match="duas vezes"):
        cliente.listar(14, 2019)


def test_sessao_perdida_na_listagem_de_tema_sem_filtro_de_ano(
    portal: PortalFalso, cliente: DataSAS
) -> None:
    # O tema 2 e o padrao do portal: a pagina inicial e o tema certo, sem erro.
    portal.perder_sessao_nas_listagens = 1
    assert [a.nome for a in cliente.listar(2)][0] == "BASE_10_ANOS.ZIP"
    # Ja num tema com outro codigo, a volta a pagina inicial e detectada.
    portal.perder_sessao_nas_listagens = 1
    assert len(cliente.listar(35, 2026)) == 350


def test_baixar_com_arquivo_devolve_a_linha_da_listagem_usada(
    portal: PortalFalso, cliente: DataSAS
) -> None:
    arquivo, dados = cliente.baixar_unico_com_arquivo(14, "201901.CSV", 2019)
    assert dados == CSV_2019
    assert (arquivo.nome, arquivo.ano, arquivo.mes) == ("201901.CSV", 2019, 1)
    assert arquivo.data_utc == dt.datetime(2019, 1, 20, 13, 30, 5, tzinfo=dt.UTC)
    arquivo2, membros = cliente.baixar_com_arquivo(14, "201902.CSV", 2019)
    assert arquivo2.nome == "201902.CSV" and len(membros) == 1


def test_membro_acima_do_limite_e_recusado(
    portal: PortalFalso, cliente: DataSAS, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(datasas, "LIMITE_MEMBRO", 10)
    with pytest.raises(ZipInesperadoError, match="acima do limite"):
        cliente.baixar(14, "201901.CSV", 2019)


def test_html_200_no_download_refaz_a_sessao_uma_vez(
    portal: PortalFalso, cliente: DataSAS
) -> None:
    portal.html_nos_proximos_downloads = 1
    assert cliente.baixar_unico(14, "201901.CSV", 2019) == CSV_2019
    assert portal.contar("GET") == 2  # a sessao foi reaberta


def test_html_200_no_download_duas_vezes_e_erro_com_a_causa(
    portal: PortalFalso, cliente: DataSAS
) -> None:
    portal.html_nos_proximos_downloads = 2
    with pytest.raises(RespostaInesperadaError, match="não veio em ZIP"):
        cliente.baixar_unico(14, "201901.CSV", 2019)
    assert portal.contar("GET") == 2


def test_nomes_repetidos_na_grade_cada_linha_tem_a_sua_ocorrencia(
    portal: PortalFalso, cliente: DataSAS
) -> None:
    """O portal real repete nomes (versões regeradas do mesmo dia): não é erro."""
    nome = "REGISTROS_2026-01-02.CSV"
    grade = portal.temas[35].arquivos[2026]
    extra = [
        ArquivoFalso(
            nome,
            dt.datetime(2026, 1, 2, 0, 0, 0),
            ano=2026,
            mes=1,
            tamanho=tamanho,
            conteudo=conteudo,
        )
        for tamanho, conteudo in (("0,Kb", b""), ("15,01Mb", b"segunda copia"))
    ]
    grade.extend(extra)
    grade[-2].modo = "vazio"

    arquivos = [a for a in cliente.listar(35, 2026) if a.nome == nome]
    assert [(a.ocorrencia, a.copias, a.tamanho) for a in arquivos] == [
        (0, 3, "27,05Mb"),
        (1, 3, "0,Kb"),
        (2, 3, "15,01Mb"),
    ]
    # nomes sem repetição seguem com uma cópia só
    unico = next(a for a in cliente.listar(35, 2026) if a.nome.endswith("01-05.CSV"))
    assert (unico.ocorrencia, unico.copias) == (0, 1)

    assert cliente.baixar_unico(35, nome, 2026) == b"dia 1"  # a ocorrência 0
    assert cliente.baixar_unico(35, nome, 2026, ocorrencia=2) == b"segunda copia"
    assert cliente.baixar(35, nome, 2026, ocorrencia=1) == []  # a linha vazia
    arquivo, dados = cliente.baixar_unico_com_arquivo(35, nome, 2026, ocorrencia=2)
    assert (arquivo.ocorrencia, arquivo.tamanho, dados) == (
        2,
        "15,01Mb",
        b"segunda copia",
    )
    with pytest.raises(ArquivoAusenteError, match=r"ocorrência 3"):
        cliente.baixar(35, nome, 2026, ocorrencia=3)
    # procurar por nome repetido continua exigindo uma linha só
    with pytest.raises(ArquivoAusenteError, match="3 arquivo"):
        cliente.procurar(35, 2026, nome=nome)
