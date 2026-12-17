"""Cliente do portal DataSAS da ANAC (formulário ASP.NET, sem API).

O DataSAS (``sas.anac.gov.br/sas/downloads/view/frmDownload``) publica vários temas
de arquivos (tarifas de passagem, microdados estatísticos, voos em frequência...).
Não há endereço por arquivo: tudo passa por uma página de formulário que guarda o
estado em ``__VIEWSTATE`` (preso à sessão por cookie) e responde a POSTs:

1. ``GET`` da página: estado inicial e a sessão.
2. ``POST`` com ``__EVENTTARGET=...listTema``: escolhe o tema e carrega, quando o
   tema tem filtro de ano, a lista de anos.
3. ``POST`` com ``btnListaArquivos`` (e ``listAno``, se houver filtro): devolve a
   grade de arquivos (nome, data e hora do arquivo, ano e mês de referência, tamanho,
   empresa; as colunas variam por tema).
4. ``POST`` com o ``chkDownload`` da linha e ``btnBaixar``: devolve um ZIP
   (``anac_<carimbo>.zip``) com o arquivo.

Armadilhas que este cliente trata (todas observadas no portal):

- **Ano que o tema não oferece não dá erro:** a grade volta com o primeiro ano. A
  lista de anos do tema e o ano devolvido são conferidos; qualquer divergência é
  erro (:class:`AnoNaoOferecidoError`, :class:`RespostaInesperadaError`).
- **Tema inexistente** devolve a página padrão (outro tema), também conferido.
- **Estado de outra sessão (ou sessão expirada)** dá HTTP 500 ("viewstate MAC"): a
  sessão é refeita uma vez, de forma transparente.
- **ZIP sem nenhum membro** (22 bytes) é o que o portal devolve para um arquivo
  listado e vazio, e também para um checkbox errado: é preciso decidir por quem
  chama (:meth:`DataSAS.baixar` devolve a lista vazia; :meth:`DataSAS.baixar_unico`
  levanta :class:`ArquivoVazioError`).
- **HTML no lugar do ZIP** (manutenção, sessão perdida sem erro HTTP) é recusado.
- O nome do arquivo do portal pode fugir do padrão (``202605 (1).CSV``): a grade
  é a fonte dos nomes, nunca uma regra de nomes.

O cliente não conhece nenhum tema: quem chama diz o código (``tema``) e, quando o
tema tem filtro de ano, o ``ano``. O que o ZIP traz (CSV, outro ZIP...) também fica
a cargo de quem chama.

Cortesia com o portal: no máximo uma requisição por segundo em todo o processo
(:data:`RITMO_PADRAO`, compartilhado por todos os clientes e threads) e uma sessão por
cliente.
"""

from __future__ import annotations

import collections
import dataclasses
import datetime as dt
import io
import re
import threading
import time
import unicodedata
import zipfile
from collections.abc import Callable, Iterator, Mapping
from html.parser import HTMLParser
from typing import Any
from urllib.parse import parse_qs, urlencode, urlsplit

import httpx2
from quantilica.core.exceptions import FetchError
from quantilica.core.http import HttpClient, HttpStatusError
from quantilica.core.retry import RetryError

__all__ = [
    "BASE_URL",
    "RITMO_PADRAO",
    "Arquivo",
    "ArquivoAusenteError",
    "ArquivoVazioError",
    "DataSAS",
    "DataSASError",
    "Endereco",
    "AnoNaoOferecidoError",
    "Membro",
    "PortalIndisponivelError",
    "Ritmo",
    "RespostaInesperadaError",
    "TemaInexistenteError",
    "ZipInesperadoError",
    "ler_endereco",
    "montar_endereco",
]

BASE_URL = "https://sas.anac.gov.br/sas/downloads/view/frmDownload"

#: Idade máxima de uma grade guardada na sessão antes de listar de novo (segundos):
#: a data da grade é a data de origem do arquivo baixado, então não pode envelhecer.
VALIDADE_GRADE = 120.0

#: Soma máxima dos tamanhos declarados dos membros de um ZIP (bytes).
LIMITE_DESCOMPACTADO = 1024**3

#: Tamanho máximo declarado de um membro do ZIP (bytes); um mês de tarifas tem 30 MB.
LIMITE_MEMBRO = 300 * 1024**2

# Hora de Brasília como fixa (UTC-3): o portal não diz o fuso; só o dia importa para
# o carimbo do arquivo e uma hora de diferença não muda a decisão de frescor.
_FUSO_GRADE = dt.timezone(dt.timedelta(hours=-3))

_CAMPO_TEMA = "ctl00$MainContent$listTema"
_CAMPO_ANO = "ctl00$MainContent$listAno"
_BOTAO_LISTAR = "ctl00$MainContent$btnListaArquivos"
_BOTAO_BAIXAR = "ctl00$MainContent$btnBaixar"


class DataSASError(FetchError):
    """Erro do portal DataSAS ou da resposta dele."""


class PortalIndisponivelError(DataSASError):
    """O portal não respondeu (rede, tempo esgotado ou erro HTTP)."""


class RespostaInesperadaError(DataSASError):
    """A resposta não tem o formato conhecido (portal mudou ou em manutenção)."""


class TemaInexistenteError(DataSASError):
    """O portal não conhece o código de tema pedido (devolveu outro tema)."""


class AnoNaoOferecidoError(DataSASError):
    """O tema não oferece o ano pedido."""


class ArquivoAusenteError(DataSASError):
    """A grade não traz o arquivo pedido."""


class ArquivoVazioError(DataSASError):
    """A grade lista o arquivo, mas o portal entregou um ZIP sem nenhum membro."""


class ZipInesperadoError(DataSASError):
    """O ZIP não tem o conteúdo esperado (membros demais, corrompido, enorme)."""


class _SessaoInvalidaError(DataSASError):
    """Estado de formulário recusado (sessão expirada ou de outro cookie)."""


# --- endereço sintético -------------------------------------------------------


@dataclasses.dataclass(frozen=True)
class Endereco:
    """O que identifica um arquivo do DataSAS dentro do catálogo do fetcher.

    O portal não tem URL por arquivo; o catálogo usa um endereço sintético e
    estável (só para identificar a entrada): ``<BASE_URL>?tema=14&ano=2026&mes=5``.
    ``arquivo`` (o nome exato da grade) é opcional: quando o catálogo não pode
    saber o nome (o portal fugiu do padrão), a grade resolve por ``ano`` e ``mes``.
    """

    tema: int
    ano: int | None = None
    mes: int | None = None
    arquivo: str | None = None


def montar_endereco(
    tema: int,
    ano: int | None = None,
    mes: int | None = None,
    arquivo: str | None = None,
    *,
    base_url: str = BASE_URL,
) -> str:
    """O endereço sintético de um arquivo (ver :class:`Endereco`)."""
    campos: list[tuple[str, str]] = [("tema", str(tema))]
    if ano is not None:
        campos.append(("ano", str(ano)))
    if mes is not None:
        campos.append(("mes", str(mes)))
    if arquivo is not None:
        campos.append(("arquivo", arquivo))
    return f"{base_url}?{urlencode(campos)}"


def ler_endereco(url: str, *, base_url: str = BASE_URL) -> Endereco | None:
    """Lê um endereço sintético; ``None`` se a URL não é do DataSAS."""
    partes = urlsplit(url)
    base = urlsplit(base_url)
    if (partes.scheme, partes.netloc, partes.path) != (
        base.scheme,
        base.netloc,
        base.path,
    ):
        return None
    consulta = parse_qs(partes.query)
    try:
        tema = int(consulta["tema"][0])
        ano = int(consulta["ano"][0]) if "ano" in consulta else None
        mes = int(consulta["mes"][0]) if "mes" in consulta else None
    except (KeyError, ValueError, IndexError):
        return None
    arquivo = consulta["arquivo"][0] if "arquivo" in consulta else None
    return Endereco(tema=tema, ano=ano, mes=mes, arquivo=arquivo)


# --- ritmo --------------------------------------------------------------------


class Ritmo:
    """Intervalo mínimo entre requisições, valendo para todas as threads."""

    def __init__(
        self,
        intervalo: float = 1.0,
        *,
        relogio: Callable[[], float] = time.monotonic,
        dormir: Callable[[float], None] = time.sleep,
    ) -> None:
        self.intervalo = intervalo
        self._relogio = relogio
        self._dormir = dormir
        self._ultima: float | None = None
        self._trava = threading.Lock()

    def esperar(self) -> None:
        """Bloqueia até poder fazer a próxima requisição e a registra."""
        with self._trava:
            if self._ultima is not None:
                falta = self._ultima + self.intervalo - self._relogio()
                if falta > 0:
                    self._dormir(falta)
            self._ultima = self._relogio()


#: Ritmo do processo: uma requisição por segundo, somadas todas as sessões.
RITMO_PADRAO = Ritmo(1.0)


# --- página -------------------------------------------------------------------


def _sem_acento(texto: str) -> str:
    decomposto = unicodedata.normalize("NFKD", texto)
    return decomposto.encode("ascii", "ignore").decode("ascii").casefold().strip()


class _Pagina(HTMLParser):
    """O que interessa da página do formulário: estado, listas e a grade."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.ocultos: dict[str, str] = {}
        self.listas: dict[str, list[tuple[str, str, bool]]] = {}
        self.cabecalhos: list[str] = []
        self.linhas: list[tuple[str, list[str]]] = []
        self.mensagem_erro = ""
        self._lista: str | None = None
        self._opcao: list[Any] | None = None
        self._na_grade = False
        self._celulas: list[str] | None = None
        self._cabec: list[str] | None = None
        self._checkbox: str | None = None
        self._texto: list[str] | None = None
        self._no_erro = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = {k: (v if v is not None else "") for k, v in attrs}
        if tag == "input":
            tipo = a.get("type", "").lower()
            nome = a.get("name", "")
            if tipo == "hidden" and nome:
                self.ocultos[nome] = a.get("value", "")
            elif tipo == "checkbox" and self._na_grade and nome:
                self._checkbox = nome
        elif tag == "select" and a.get("name"):
            self._lista = a["name"]
            self.listas[self._lista] = []
        elif tag == "option" and self._lista is not None:
            self._opcao = [a.get("value", ""), "", "selected" in a]
        elif tag == "table" and a.get("id", "").endswith("gridArquivos"):
            self._na_grade = True
        elif tag == "tr" and self._na_grade:
            self._celulas, self._cabec, self._checkbox = [], [], None
        elif tag in ("td", "th") and self._celulas is not None:
            self._texto = []
        elif tag == "span" and a.get("id", "").endswith("ErrorMessage"):
            self._no_erro = True

    def handle_endtag(self, tag: str) -> None:
        if tag == "option" and self._opcao is not None and self._lista is not None:
            valor, texto, selecionada = self._opcao
            self.listas[self._lista].append((valor, texto.strip(), selecionada))
            self._opcao = None
        elif tag == "select":
            self._lista = None
        elif tag == "table" and self._na_grade:
            self._na_grade = False
        elif tag in ("td", "th") and self._texto is not None:
            texto = " ".join("".join(self._texto).split())
            if tag == "th" and self._cabec is not None:
                self._cabec.append(texto)
            elif self._celulas is not None:
                self._celulas.append(texto)
            self._texto = None
        elif tag == "tr" and self._celulas is not None:
            if self._cabec:
                self.cabecalhos = self._cabec
            elif self._checkbox is not None:
                self.linhas.append((self._checkbox, self._celulas))
            self._celulas = self._cabec = self._checkbox = None
        elif tag == "span":
            self._no_erro = False

    def handle_data(self, data: str) -> None:
        if self._opcao is not None:
            self._opcao[1] += data
        elif self._texto is not None:
            self._texto.append(data)
        elif self._no_erro:
            self.mensagem_erro += data


def _decodificar(resposta: Any) -> str:
    tipo = str(resposta.headers.get("Content-Type", ""))
    achado = re.search(r"charset=([\w-]+)", tipo, re.IGNORECASE)
    for codificacao in (achado.group(1) if achado else "utf-8", "latin-1"):
        try:
            return resposta.content.decode(codificacao)
        except (LookupError, UnicodeDecodeError):
            continue
    return resposta.content.decode("latin-1", errors="replace")


# --- modelos ------------------------------------------------------------------


@dataclasses.dataclass(frozen=True)
class Arquivo:
    """Uma linha da grade do portal.

    Attributes:
        tema: Código do tema.
        nome: Nome do arquivo como a grade o mostra (pode fugir do padrão).
        data_hora: Data e hora do arquivo (a única pista de frescor), com o fuso
            de Brasília.
        ano: Ano de referência, se o tema tem a coluna.
        mes: Mês de referência, se o tema tem a coluna.
        tamanho: Texto da coluna de tamanho (``"12,47Mb"``), vazio como ``None``.
            Aproximado (MiB com duas casas): não serve para conferir o download.
        empresa: Texto da coluna de empresa, se houver.
        filtro_ano: O ano do filtro com que a grade foi pedida (``None`` se o tema
            não tem filtro).
        ocorrencia: Posição (a partir de 0, na ordem da grade) entre as linhas de
            mesmo nome. O portal repete nomes na grade (versões regeradas do mesmo
            arquivo, com data, tamanho e conteúdo próprios), então o nome não
            identifica a linha: o par ``(nome, ocorrencia)`` sim.
        copias: Quantas linhas da grade têm este nome (1 na maioria).
    """

    tema: int
    nome: str
    data_hora: dt.datetime
    ano: int | None = None
    mes: int | None = None
    tamanho: str | None = None
    empresa: str | None = None
    filtro_ano: int | None = None
    ocorrencia: int = 0
    copias: int = 1

    @property
    def data_utc(self) -> dt.datetime:
        """``data_hora`` em UTC."""
        return self.data_hora.astimezone(dt.UTC)


@dataclasses.dataclass(frozen=True)
class Membro:
    """Um arquivo dentro do ZIP que o portal entrega."""

    nome: str
    conteudo: bytes


@dataclasses.dataclass
class _Grade:
    """A grade de um ``(tema, ano)`` e o estado de formulário com que ela veio."""

    arquivos: list[Arquivo]
    estado: dict[str, str]
    checkbox: dict[tuple[str, int], str]
    momento: float


def _inteiro(texto: str) -> int | None:
    texto = texto.strip()
    return int(texto) if texto.isdigit() else None


def _data(texto: str, contexto: str) -> dt.datetime:
    try:
        return dt.datetime.strptime(texto.strip(), "%d/%m/%Y %H:%M:%S").replace(
            tzinfo=_FUSO_GRADE
        )
    except ValueError:
        raise RespostaInesperadaError(
            f"{contexto}: data e hora ilegível na grade: {texto!r}"
        ) from None


# --- cliente ------------------------------------------------------------------


class DataSAS:
    """Uma sessão do portal DataSAS.

    Usar como gerenciador de contexto. Uma instância é de uma thread só (cada worker
    abre a sua sessão); o ritmo é que vale para o processo todo.

    Args:
        base_url: Endereço da página do formulário (os testes apontam para um
            servidor local).
        cliente: ``HttpClient`` já configurado (não é fechado por esta classe).
            Sem ele, cria um com os padrões do ``quantilica-core``.
        ritmo: Controle do intervalo entre requisições.
        timeout: Limite, em segundos, de cada requisição (o download de um mês de
            tarifas leva poucos segundos).
        tentativas: Tentativas por requisição (erros de rede e HTTP 5xx).
        atraso_entre_tentativas: Atraso-base, em segundos, entre as tentativas.
    """

    def __init__(
        self,
        base_url: str = BASE_URL,
        *,
        cliente: HttpClient | None = None,
        ritmo: Ritmo | None = None,
        timeout: float = 120.0,
        tentativas: int = 3,
        atraso_entre_tentativas: float = 1.0,
    ) -> None:
        self.base_url = base_url
        self._ritmo = ritmo if ritmo is not None else RITMO_PADRAO
        self._proprio = cliente is None
        self._timeout = timeout
        self._tentativas = tentativas
        self._atraso = atraso_entre_tentativas
        self._ultima: tuple[int, int | None] | None = None
        self._http = cliente if cliente is not None else self._novo_http()
        self._estado: dict[str, str] | None = None
        self._tema: int | None = None
        self._anos: list[int] | None = None
        self._grades: dict[tuple[int, int | None], _Grade] = {}
        self.requisicoes = 0

    def _novo_http(self) -> HttpClient:
        return HttpClient(
            timeout=self._timeout,
            attempts=self._tentativas,
            retry_base_delay=self._atraso,
        )

    def __enter__(self) -> DataSAS:
        if self._proprio:
            self._http.__enter__()
        return self

    def __exit__(self, *exc: object) -> None:
        self.fechar()

    def fechar(self) -> None:
        """Fecha o cliente HTTP, se for deste objeto."""
        if self._proprio:
            self._http.close()

    # -- HTTP --

    def _requisitar(self, metodo: str, campos: Mapping[str, str] | None = None) -> Any:
        self._ritmo.esperar()
        self.requisicoes += 1
        try:
            if metodo == "GET":
                return self._http.request("GET", self.base_url)
            return self._http.request("POST", self.base_url, data=dict(campos or {}))
        except (HttpStatusError, RetryError) as exc:
            causa = exc if isinstance(exc, HttpStatusError) else exc.__cause__
            status = causa.status_code if isinstance(causa, HttpStatusError) else None
            if metodo == "POST" and status == 500:
                raise _SessaoInvalidaError(
                    "o portal recusou o estado do formulário (HTTP 500: sessão "
                    "expirada ou estado de outra sessão)"
                ) from exc
            detalhe = (
                f"HTTP {status}"
                if status is not None
                else f"{type(causa).__name__}: {causa}"
            )
            raise PortalIndisponivelError(
                f"o portal DataSAS não respondeu ({detalhe})"
            ) from exc
        except (httpx2.HTTPError, OSError, TimeoutError) as exc:
            raise PortalIndisponivelError(
                f"o portal DataSAS não respondeu: {type(exc).__name__}: {exc}"
            ) from exc

    @staticmethod
    def _ler_pagina(resposta: Any, onde: str) -> _Pagina:
        pagina = _Pagina()
        pagina.feed(_decodificar(resposta))
        pagina.close()
        if "__VIEWSTATE" not in pagina.ocultos:
            raise RespostaInesperadaError(
                f"{onde}: a página não tem o estado do formulário (__VIEWSTATE); "
                "o portal pode estar em manutenção ou ter mudado"
            )
        return pagina

    def _reiniciar(self) -> None:
        """Descarta o estado e abre uma sessão nova (cookie e formulário)."""
        self._estado = None
        self._tema = None
        self._anos = None
        self._grades.clear()
        self._ultima = None
        if self._proprio:
            # Cliente novo, sem o cookie da sessão velha.
            self._http.close()
            self._http = self._novo_http()
            self._http.__enter__()
        else:
            self._http.cookies.clear()
        pagina = self._ler_pagina(self._requisitar("GET"), "abertura da página")
        self._estado = pagina.ocultos

    def _selecionar_tema(self, tema: int) -> None:
        if self._estado is None:
            self._reiniciar()
        assert self._estado is not None
        campos = {
            **self._estado,
            "__EVENTTARGET": _CAMPO_TEMA,
            "__EVENTARGUMENT": "",
            _CAMPO_TEMA: str(tema),
        }
        pagina = self._ler_pagina(
            self._requisitar("POST", campos), f"escolha do tema {tema}"
        )
        temas = pagina.listas.get(_CAMPO_TEMA, [])
        escolhido = next((v for v, _t, sel in temas if sel), None)
        if escolhido != str(tema):
            oferecidos = ", ".join(v for v, _t, _s in temas) or "nenhum"
            raise TemaInexistenteError(
                f"o portal não tem o tema {tema} (devolveu o tema {escolhido}; "
                f"temas oferecidos: {oferecidos})"
            )
        self._estado = pagina.ocultos
        self._tema = tema
        anos = pagina.listas.get(_CAMPO_ANO)
        self._anos = (
            sorted(n for v, _t, _s in anos if (n := _inteiro(v)) is not None)
            if anos is not None
            else None
        )
        self._grades = {k: g for k, g in self._grades.items() if k[0] == tema}

    # -- listagem --

    def anos(self, tema: int) -> list[int] | None:
        """Anos que o tema oferece no filtro, ou ``None`` se o tema não tem filtro."""
        self._garantir_tema(tema)
        return list(self._anos) if self._anos is not None else None

    def _garantir_tema(self, tema: int) -> None:
        if self._tema != tema:
            self._selecionar_tema(tema)

    def listar(self, tema: int, ano: int | None = None) -> list[Arquivo]:
        """A grade de arquivos de um tema (e ano, nos temas com filtro de ano).

        Args:
            tema: Código do tema do portal.
            ano: Ano do filtro. Obrigatório nos temas que têm o filtro e proibido
                nos que não têm.

        Raises:
            AnoNaoOferecidoError: O tema tem filtro de ano e não oferece ``ano``.
            RespostaInesperadaError: O portal devolveu outro ano ou outro formato.
            ValueError: ``ano`` informado (ou faltando) contra o filtro do tema.
        """
        return list(self._grade(tema, ano).arquivos)

    def _grade(self, tema: int, ano: int | None, *, refazer: bool = False) -> _Grade:
        existente = self._grades.get((tema, ano))
        if (
            existente is not None
            and not refazer
            and time.monotonic() - existente.momento < VALIDADE_GRADE
        ):
            return existente
        for tentativa in (1, 2):
            try:
                return self._listar_agora(tema, ano)
            except _SessaoInvalidaError:
                if tentativa == 2:
                    raise PortalIndisponivelError(
                        "o portal recusou o estado do formulário duas vezes seguidas"
                    ) from None
                self._reiniciar()
        raise AssertionError("inalcançável")  # pragma: no cover

    def _listar_agora(self, tema: int, ano: int | None) -> _Grade:
        self._garantir_tema(tema)
        assert self._estado is not None
        if self._anos is None and ano is not None:
            raise ValueError(f"o tema {tema} não tem filtro de ano (ano={ano})")
        if self._anos is not None:
            if ano is None:
                raise ValueError(f"o tema {tema} exige o ano do filtro")
            if ano not in self._anos:
                raise AnoNaoOferecidoError(
                    f"o tema {tema} não oferece o ano {ano} (anos oferecidos: "
                    f"{self._anos[0]} a {self._anos[-1]}); o portal devolveria o "
                    "primeiro ano sem avisar"
                )
        campos = {
            **self._estado,
            _CAMPO_TEMA: str(tema),
            _BOTAO_LISTAR: "Buscar Arquivos",
        }
        if ano is not None:
            campos[_CAMPO_ANO] = str(ano)
        onde = f"listagem do tema {tema}" + (f", ano {ano}" if ano is not None else "")
        pagina = self._ler_pagina(self._requisitar("POST", campos), onde)
        temas = pagina.listas.get(_CAMPO_TEMA, [])
        if next((v for v, _t, sel in temas if sel), None) != str(tema):
            # Sessão perdida: o portal volta à página inicial (HTTP 200, outro tema).
            raise _SessaoInvalidaError(
                f"{onde}: o portal devolveu outro tema (sessão perdida?)"
            )
        if ano is not None:
            anos = pagina.listas.get(_CAMPO_ANO, [])
            devolvido = next((_inteiro(v) for v, _t, sel in anos if sel), None)
            if devolvido != ano:
                raise RespostaInesperadaError(
                    f"{onde}: o portal devolveu a grade do ano {devolvido}"
                )
        arquivos, checkbox = self._ler_grade(pagina, tema, ano, onde)
        self._estado = pagina.ocultos
        grade = _Grade(arquivos, dict(pagina.ocultos), checkbox, time.monotonic())
        self._grades[(tema, ano)] = grade
        self._ultima = (tema, ano)
        return grade

    @staticmethod
    def _ler_grade(
        pagina: _Pagina, tema: int, ano: int | None, onde: str
    ) -> tuple[list[Arquivo], dict[tuple[str, int], str]]:
        colunas: dict[str, int] = {}
        for posicao, titulo in enumerate(pagina.cabecalhos):
            chave = _sem_acento(titulo)
            if chave.startswith("nome do arquivo"):
                colunas["nome"] = posicao
            elif chave.startswith("data hora"):
                colunas["data"] = posicao
            elif chave.startswith("ano"):
                colunas["ano"] = posicao
            elif chave.startswith("mes"):
                colunas["mes"] = posicao
            elif chave.startswith("tamanho"):
                colunas["tamanho"] = posicao
            elif "empresa" in chave:
                colunas["empresa"] = posicao
        if pagina.linhas and not {"nome", "data"} <= colunas.keys():
            raise RespostaInesperadaError(
                f"{onde}: a grade não tem as colunas de nome e de data "
                f"(cabeçalhos: {pagina.cabecalhos})"
            )
        pendentes: list[tuple[str, Arquivo]] = []
        for campo, celulas in pagina.linhas:
            if len(celulas) != len(pagina.cabecalhos):
                raise RespostaInesperadaError(
                    f"{onde}: linha da grade com {len(celulas)} célula(s) para "
                    f"{len(pagina.cabecalhos)} coluna(s)"
                )

            def celula(chave: str, celulas: list[str] = celulas) -> str:
                posicao = colunas.get(chave)
                return celulas[posicao] if posicao is not None else ""

            nome = celula("nome")
            if not nome:
                raise RespostaInesperadaError(f"{onde}: linha da grade sem nome")
            ano_linha = _inteiro(celula("ano"))
            if ano is not None and "ano" in colunas and ano_linha != ano:
                raise RespostaInesperadaError(
                    f"{onde}: o arquivo {nome!r} é do ano {ano_linha}, não de {ano}"
                )
            pendentes.append(
                (
                    campo,
                    Arquivo(
                        tema=tema,
                        nome=nome,
                        data_hora=_data(celula("data"), f"{onde}, {nome}"),
                        ano=ano_linha,
                        mes=_inteiro(celula("mes")),
                        tamanho=celula("tamanho") or None,
                        empresa=celula("empresa") or None,
                        filtro_ano=ano,
                    ),
                )
            )
        # O portal repete nomes (versões regeradas do mesmo arquivo): cada linha leva
        # a posição entre as de mesmo nome, e é por ela que o checkbox é achado.
        copias = collections.Counter(a.nome for _, a in pendentes)
        vistos: collections.Counter[str] = collections.Counter()
        arquivos: list[Arquivo] = []
        checkbox: dict[tuple[str, int], str] = {}
        for campo, arq in pendentes:
            arq = dataclasses.replace(
                arq, ocorrencia=vistos[arq.nome], copias=copias[arq.nome]
            )
            vistos[arq.nome] += 1
            arquivos.append(arq)
            checkbox[(arq.nome, arq.ocorrencia)] = campo
        return arquivos, checkbox

    def procurar(
        self,
        tema: int,
        ano: int | None,
        *,
        mes: int | None = None,
        nome: str | None = None,
    ) -> Arquivo:
        """O arquivo da grade com o ``nome`` ou o ``mes`` pedidos (um só).

        Raises:
            ArquivoAusenteError: Nenhum, ou mais de um, arquivo casa.
        """
        achados = [
            a
            for a in self.listar(tema, ano)
            if (nome is None or a.nome == nome) and (mes is None or a.mes == mes)
        ]
        if len(achados) != 1:
            pedido = nome if nome is not None else f"{ano}-{mes}"
            raise ArquivoAusenteError(
                f"a grade do tema {tema}"
                + (f", ano {ano}" if ano is not None else "")
                + f" tem {len(achados)} arquivo(s) para {pedido!r} (esperado: 1)"
            )
        return achados[0]

    # -- download --

    def baixar(
        self, tema: int, nome: str, ano: int | None = None, *, ocorrencia: int = 0
    ) -> list[Membro]:
        """Baixa um arquivo da grade e devolve os membros do ZIP que o portal manda.

        A lista pode ser vazia (arquivo listado e vazio na fonte): quem chama decide.
        Não supõe a extensão nem o conteúdo dos membros (CSV, outro ZIP...). Os
        bytes só são devolvidos se o ZIP tem um membro com o nome pedido; isso
        pega a grade que mudou de posição entre a listagem e o download. Com nomes
        repetidos na grade, ``ocorrencia`` diz qual das linhas de mesmo nome baixar
        (:attr:`Arquivo.ocorrencia`).

        Raises:
            ArquivoAusenteError: ``nome`` não está na grade.
            RespostaInesperadaError: O portal devolveu HTML, ou um ZIP sem o
                arquivo pedido.
            ZipInesperadoError: ZIP corrompido ou grande demais.
        """
        return self.baixar_com_arquivo(tema, nome, ano, ocorrencia=ocorrencia)[1]

    def baixar_com_arquivo(
        self, tema: int, nome: str, ano: int | None = None, *, ocorrencia: int = 0
    ) -> tuple[Arquivo, list[Membro]]:
        """Como :meth:`baixar`, com a linha da grade que valeu para o download.

        O :class:`Arquivo` devolvido é o da listagem cujo estado de formulário
        mandou o download (a data dele é a data de origem do que veio no ZIP), não o
        de uma listagem anterior de outra sessão.
        """
        for tentativa in (1, 2):
            try:
                return self._baixar_agora(
                    tema,
                    nome,
                    ano,
                    ocorrencia,
                    refazer=tentativa == 2,
                    ultima=tentativa == 2,
                )
            except _SessaoInvalidaError:
                if tentativa == 2:
                    raise PortalIndisponivelError(
                        "o portal recusou o estado do formulário duas vezes seguidas"
                    ) from None
                self._reiniciar()
        raise AssertionError("inalcançável")  # pragma: no cover

    def _baixar_agora(
        self,
        tema: int,
        nome: str,
        ano: int | None,
        ocorrencia: int,
        *,
        refazer: bool,
        ultima: bool,
    ) -> tuple[Arquivo, list[Membro]]:
        # O estado vale para a última listagem; outro ano é listado de novo.
        refazer = refazer or self._ultima != (tema, ano)
        grade = self._grade(tema, ano, refazer=refazer)
        campo = grade.checkbox.get((nome, ocorrencia))
        if campo is None:
            raise ArquivoAusenteError(
                f"a grade do tema {tema}"
                + (f", ano {ano}" if ano is not None else "")
                + f" não tem o arquivo {nome!r}"
                + (f" (ocorrência {ocorrencia})" if ocorrencia else "")
            )
        arquivo = next(
            a for a in grade.arquivos if a.nome == nome and a.ocorrencia == ocorrencia
        )
        campos = {**grade.estado, _CAMPO_TEMA: str(tema), campo: "on"}
        if ano is not None:
            campos[_CAMPO_ANO] = str(ano)
        campos[_BOTAO_BAIXAR] = "Baixar Marcados"
        resposta = self._requisitar("POST", campos)
        conteudo: bytes = resposta.content
        if not conteudo.startswith(b"PK"):
            motivo = (
                f"o download de {nome!r} (tema {tema}) não veio em ZIP: "
                + self._descrever_html(resposta)
            )
            if not ultima:
                # HTML com HTTP 200: sessão perdida (ou manutenção). Uma vez a
                # sessão é refeita, como na listagem; na segunda é erro.
                raise _SessaoInvalidaError(motivo)
            raise RespostaInesperadaError(motivo)
        membros = self._abrir_zip(conteudo, nome)
        if membros and nome.casefold() not in {m.nome.casefold() for m in membros}:
            raise RespostaInesperadaError(
                f"o ZIP de {nome!r} (tema {tema}) traz "
                f"{[m.nome for m in membros]}: a grade pode ter mudado de posição"
            )
        return arquivo, membros

    @staticmethod
    def _descrever_html(resposta: Any) -> str:
        texto = _decodificar(resposta)
        pagina = _Pagina()
        pagina.feed(texto)
        pagina.close()
        if pagina.mensagem_erro.strip():
            return f"mensagem do portal: {pagina.mensagem_erro.strip()!r}"
        return (
            f"página de {len(resposta.content)} bytes (manutenção ou sessão perdida?)"
        )

    @staticmethod
    def _abrir_zip(conteudo: bytes, nome: str) -> list[Membro]:
        try:
            with zipfile.ZipFile(io.BytesIO(conteudo)) as zf:
                itens = [i for i in zf.infolist() if not i.is_dir()]
                grande = next((i for i in itens if i.file_size > LIMITE_MEMBRO), None)
                if grande is not None:
                    raise ZipInesperadoError(
                        f"o ZIP de {nome!r} tem o membro {grande.filename!r} com "
                        f"{grande.file_size} bytes, acima do limite de "
                        f"{LIMITE_MEMBRO} bytes"
                    )
                if sum(i.file_size for i in itens) > LIMITE_DESCOMPACTADO:
                    raise ZipInesperadoError(
                        f"o ZIP de {nome!r} descompacta além do limite de "
                        f"{LIMITE_DESCOMPACTADO} bytes"
                    )
                membros = []
                for item in itens:
                    dados = zf.read(item)
                    if len(dados) != item.file_size:
                        raise ZipInesperadoError(
                            f"o ZIP de {nome!r} está corrompido: {item.filename!r} "
                            "não tem o tamanho declarado"
                        )
                    membros.append(Membro(item.filename, dados))
                return membros
        except zipfile.BadZipFile as exc:
            raise ZipInesperadoError(
                f"o ZIP de {nome!r} está corrompido: {exc}"
            ) from exc

    def baixar_unico(
        self, tema: int, nome: str, ano: int | None = None, *, ocorrencia: int = 0
    ) -> bytes:
        """Baixa um arquivo cujo ZIP deve ter exatamente um membro e devolve os bytes.

        Raises:
            ArquivoVazioError: O ZIP não tem membro nenhum (arquivo vazio na fonte).
            ZipInesperadoError: O ZIP tem mais de um membro.
        """
        return self.baixar_unico_com_arquivo(tema, nome, ano, ocorrencia=ocorrencia)[1]

    def baixar_unico_com_arquivo(
        self, tema: int, nome: str, ano: int | None = None, *, ocorrencia: int = 0
    ) -> tuple[Arquivo, bytes]:
        """Como :meth:`baixar_unico`, com a linha da grade que valeu para o download."""
        arquivo, membros = self.baixar_com_arquivo(
            tema, nome, ano, ocorrencia=ocorrencia
        )
        if not membros:
            raise ArquivoVazioError(
                f"o arquivo {nome!r} (tema {tema}) está na grade, mas o portal "
                "entregou um ZIP sem nenhum membro (arquivo vazio na fonte)"
            )
        if len(membros) > 1:
            raise ZipInesperadoError(
                f"o ZIP de {nome!r} (tema {tema}) tem {len(membros)} membros "
                f"({[m.nome for m in membros]}); esperado: 1"
            )
        return arquivo, membros[0].conteudo

    def listar_anos(
        self, tema: int, anos: list[int]
    ) -> Iterator[tuple[int, list[Arquivo]]]:
        """Lista vários anos de um tema na mesma sessão, um ``(ano, grade)`` por vez."""
        for ano in anos:
            yield ano, self.listar(tema, ano)
