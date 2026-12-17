"""Servidor falso do DataSAS (``http.server`` em thread) para os testes.

Reproduz o formulário ASP.NET do portal como ele foi observado: ``__VIEWSTATE`` preso
à sessão (cookie), o POST de escolha do tema, o POST da grade, o POST de download
com ZIP, e as armadilhas (ano ausente devolve o primeiro ano, tema inexistente
devolve a página padrão, estado de outra sessão dá HTTP 500, ZIP sem membros para um
arquivo vazio ou checkbox errado, HTML com status 200).
"""

from __future__ import annotations

import dataclasses
import datetime as dt
import html
import io
import threading
import zipfile
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs

CAMPO_TEMA = "ctl00$MainContent$listTema"
CAMPO_ANO = "ctl00$MainContent$listAno"
BOTAO_LISTAR = "ctl00$MainContent$btnListaArquivos"
BOTAO_BAIXAR = "ctl00$MainContent$btnBaixar"


@dataclasses.dataclass
class ArquivoFalso:
    """Uma linha da grade do portal falso."""

    nome: str
    data_hora: dt.datetime
    ano: int | None = None
    mes: int | None = None
    tamanho: str = ""
    conteudo: bytes = b""
    # normal | vazio (ZIP sem membros) | dois (2 membros) | html (200 com HTML)
    # | zip-de-zip (o membro é outro ZIP) | outro-nome (membro com nome diferente)
    modo: str = "normal"


@dataclasses.dataclass
class TemaFalso:
    """Um tema: nome, colunas da grade e arquivos por ano (``None`` sem filtro)."""

    codigo: int
    titulo: str
    arquivos: dict[int | None, list[ArquivoFalso]]
    colunas: tuple[str, ...] = ("nome", "data", "ano", "mes", "tamanho", "empresa")
    # Anos listados no filtro que o servidor, na verdade, não serve (devolve o 1º).
    anos_enganosos: tuple[int, ...] = ()

    @property
    def anos(self) -> list[int] | None:
        if None in self.arquivos:
            return None
        return sorted(a for a in self.arquivos if a is not None)


_CABECALHOS = {
    "nome": "Nome do Arquivo",
    "data": "Data Hora Arquivo",
    "ano": "Ano Refer&#234;ncia",
    "mes": "M&#234;s Refer&#234;ncia",
    "tamanho": "Tamanho",
    "empresa": "Nome Empresa A&#233;rea",
}


def zip_de(*membros: tuple[str, bytes]) -> bytes:
    """Um ZIP com os membros dados (``zip_de()`` é o ZIP vazio de 22 bytes)."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        for nome, dados in membros:
            zf.writestr(nome, dados)
    return buffer.getvalue()


class PortalFalso:
    """O portal falso: ``with PortalFalso(temas) as portal`` e ``portal.url``."""

    def __init__(self, temas: list[TemaFalso]) -> None:
        self.temas = {t.codigo: t for t in temas}
        self.padrao = temas[0].codigo
        self.pedidos: list[tuple[str, str]] = []
        self.estado_expirado = False
        self.soft_200_na_abertura = False
        self.falhar_baixar_com_500 = False
        # Quantas listagens seguintes voltam como a pagina inicial, com HTTP 200
        # (sessao perdida sem erro HTTP).
        self.perder_sessao_nas_listagens = 0
        # Quantos downloads seguintes voltam como HTML com HTTP 200 (sessão perdida).
        self.html_nos_proximos_downloads = 0
        self._sessoes: set[str] = set()
        self._contador = 0
        self._trava = threading.Lock()
        portal = self

        class Manipulador(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *args: object) -> None:  # silencioso
                pass

            def do_GET(self) -> None:  # noqa: N802
                portal._get(self)

            def do_POST(self) -> None:  # noqa: N802
                portal._post(self)

        self._servidor = ThreadingHTTPServer(("127.0.0.1", 0), Manipulador)
        self._thread = threading.Thread(
            target=self._servidor.serve_forever,
            kwargs={"poll_interval": 0.01},
            daemon=True,
        )

    # -- ciclo de vida --

    def __enter__(self) -> PortalFalso:
        self._thread.start()
        return self

    def __exit__(self, *exc: object) -> None:
        self._servidor.shutdown()
        self._servidor.server_close()
        self._thread.join(timeout=5)

    @property
    def url(self) -> str:
        host, porta = self._servidor.server_address[:2]
        return f"http://{host}:{porta}/sas/downloads/view/frmDownload"

    def expirar_sessoes(self) -> None:
        """Faz o servidor esquecer as sessões: o estado antigo dá HTTP 500."""
        with self._trava:
            self._sessoes.clear()

    def contar(self, acao: str) -> int:
        return sum(1 for a, _ in self.pedidos if a == acao)

    # -- protocolo --

    def _nova_sessao(self) -> str:
        with self._trava:
            self._contador += 1
            sessao = f"sessao{self._contador}"
            self._sessoes.add(sessao)
            return sessao

    def _sessao_do_cookie(self, h: BaseHTTPRequestHandler) -> str | None:
        cookie = SimpleCookie(h.headers.get("Cookie", ""))
        item = cookie.get("ASP.NET_SessionId")
        return item.value if item else None

    def _responder(
        self,
        h: BaseHTTPRequestHandler,
        corpo: bytes,
        *,
        tipo: str = "text/html; charset=iso-8859-1",
        status: int = 200,
        cabecalhos: dict[str, str] | None = None,
    ) -> None:
        h.send_response(status)
        h.send_header("Content-Type", tipo)
        h.send_header("Content-Length", str(len(corpo)))
        for chave, valor in (cabecalhos or {}).items():
            h.send_header(chave, valor)
        h.end_headers()
        h.wfile.write(corpo)

    def _pagina(
        self, sessao: str, tema: TemaFalso, ano: int | None, *, grade: bool
    ) -> bytes:
        opcoes_tema = "".join(
            f"<option{' selected=selected' if t.codigo == tema.codigo else ''} "
            f'value="{t.codigo}">{html.escape(t.titulo)}</option>'
            for t in self.temas.values()
        )
        seletor_ano = ""
        if tema.anos is not None:
            opcoes = "".join(
                f"<option{' selected=selected' if a == ano else ''} "
                f'value="{a}">{a}</option>'
                for a in tema.anos
            )
            seletor_ano = f'<select name="{CAMPO_ANO}">{opcoes}</select>'
        linhas = ""
        if grade:
            cabecalho = "".join(f"<th>{_CABECALHOS[c]}</th>" for c in tema.colunas)
            linhas = f'<tr><th scope="col">&nbsp;</th>{cabecalho}</tr>'
            for i, arq in enumerate(tema.arquivos[ano]):
                celulas = {
                    "nome": arq.nome,
                    "data": arq.data_hora.strftime("%d/%m/%Y %H:%M:%S"),
                    "ano": "" if arq.ano is None else str(arq.ano),
                    "mes": "" if arq.mes is None else str(arq.mes),
                    "tamanho": arq.tamanho,
                    "empresa": "EMPRESAS A&#201;REAS DE SERVI&#199;O P&#218;BLICO",
                }
                tds = "".join(f"<td>{celulas[c]}</td>" for c in tema.colunas)
                nome_check = (
                    f"ctl00$MainContent$gridArquivos$ctl{i + 2:02d}$chkDownload"
                )
                linhas += (
                    f'<tr><td><input type="checkbox" name="{nome_check}" /></td>'
                    f"{tds}</tr>"
                )
        self._contador_estado = getattr(self, "_contador_estado", 0) + 1
        estado = f"{sessao}|{self._contador_estado}"
        pagina = (
            "<html><body><form method='post' action='./frmDownload'>"
            '<input type="hidden" name="__VIEWSTATE" id="__VIEWSTATE" '
            f'value="{estado}" />'
            '<input type="hidden" name="__VIEWSTATEGENERATOR" id="g" '
            'value="F715C326" />'
            '<span id="MainContent_ErrorMessage"><font color="Tomato"></font></span>'
            f'<select name="{CAMPO_TEMA}">{opcoes_tema}</select>{seletor_ano}'
            f'<table id="MainContent_gridArquivos">{linhas}</table>'
            "</form></body></html>"
        )
        return pagina.encode("iso-8859-1")

    def _tema_e_ano(
        self, tema_codigo: int, ano: int | None
    ) -> tuple[TemaFalso, int | None]:
        tema = self.temas.get(tema_codigo) or self.temas[self.padrao]
        if tema.anos is None:
            return tema, None
        if ano is None or ano not in tema.anos or ano in tema.anos_enganosos:
            ano = tema.anos[0]
        return tema, ano

    def _get(self, h: BaseHTTPRequestHandler) -> None:
        self.pedidos.append(("GET", ""))
        if self.soft_200_na_abertura:
            self._responder(h, b"<html><body>Em manuten&ccedil;&atilde;o</body></html>")
            return
        sessao = self._nova_sessao()
        tema, ano = self._tema_e_ano(self.padrao, None)
        self._responder(
            h,
            self._pagina(sessao, tema, ano, grade=True),
            cabecalhos={"Set-Cookie": f"ASP.NET_SessionId={sessao}; path=/; HttpOnly"},
        )

    def _post(self, h: BaseHTTPRequestHandler) -> None:
        tamanho = int(h.headers.get("Content-Length", "0"))
        campos = {
            k: v[0]
            for k, v in parse_qs(
                h.rfile.read(tamanho).decode("ascii"), keep_blank_values=True
            ).items()
        }
        sessao = self._sessao_do_cookie(h)
        estado = campos.get("__VIEWSTATE")
        if estado is None:  # sem estado: a página inicial (200)
            self.pedidos.append(("POST-sem-estado", ""))
            self._responder(h, b"<html><body>inicio</body></html>")
            return
        dono = estado.split("|")[0]
        with self._trava:
            valido = sessao is not None and sessao == dono and sessao in self._sessoes
        if not valido:
            self.pedidos.append(("POST-estado-invalido", ""))
            self._responder(
                h,
                b"<title>Validation of viewstate MAC failed.</title>",
                status=500,
            )
            return
        try:
            tema_codigo = int(campos.get(CAMPO_TEMA, ""))
        except ValueError:
            tema_codigo = self.padrao
        try:
            ano = int(campos[CAMPO_ANO]) if CAMPO_ANO in campos else None
        except ValueError:
            ano = None
        tema, ano = self._tema_e_ano(tema_codigo, ano)

        if campos.get("__EVENTTARGET") == CAMPO_TEMA:
            self.pedidos.append(("tema", str(tema_codigo)))
            self._responder(h, self._pagina(sessao or "", tema, ano, grade=True))
        elif BOTAO_LISTAR in campos:
            self.pedidos.append(("lista", f"{tema.codigo}/{ano}"))
            if self.perder_sessao_nas_listagens > 0:
                self.perder_sessao_nas_listagens -= 1
                inicial, ano_inicial = self._tema_e_ano(self.padrao, None)
                self._responder(
                    h, self._pagina(sessao or "", inicial, ano_inicial, grade=True)
                )
                return
            self._responder(h, self._pagina(sessao or "", tema, ano, grade=True))
        elif BOTAO_BAIXAR in campos:
            self.pedidos.append(("baixa", f"{tema.codigo}/{ano}"))
            if self.html_nos_proximos_downloads > 0:
                self.html_nos_proximos_downloads -= 1
                self._responder(h, b"<html><body>Sess&atilde;o perdida</body></html>")
                return
            if self.falhar_baixar_com_500:
                self._responder(h, b"erro", status=500)
                return
            marcados = [
                int(k.split("$")[-2][3:]) - 2
                for k in campos
                if k.endswith("$chkDownload")
            ]
            escolhidos = [
                tema.arquivos[ano][i]
                for i in marcados
                if 0 <= i < len(tema.arquivos[ano])
            ]
            self._responder(
                h,
                self._corpo_do_zip(escolhidos),
                tipo="application/octet-stream",
                cabecalhos={"Content-Disposition": "attachment; filename = anac_x.zip"},
            )
        else:
            self.pedidos.append(("outro", ""))
            self._responder(h, self._pagina(sessao or "", tema, ano, grade=False))

    @staticmethod
    def _corpo_do_zip(escolhidos: list[ArquivoFalso]) -> bytes:
        membros: list[tuple[str, bytes]] = []
        for arq in escolhidos:
            if arq.modo == "vazio":
                continue
            if arq.modo == "html":
                return b"<html><body>Sess&atilde;o perdida</body></html>"
            if arq.modo == "dois":
                membros += [(arq.nome, arq.conteudo), ("outro.csv", b"x")]
            elif arq.modo == "zip-de-zip":
                membros.append((arq.nome, zip_de(("interno.txt", arq.conteudo))))
            elif arq.modo == "outro-nome":
                membros.append(("OUTRO.CSV", arq.conteudo))
            else:
                membros.append((arq.nome, arq.conteudo))
        return zip_de(*membros)
