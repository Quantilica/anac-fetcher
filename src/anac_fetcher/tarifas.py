"""Coleta dos temas do DataSAS dentro do fluxo do ``FetcherApp``.

Serve às tarifas de passagem e aos demais temas (resumo anual, microdados e voos em
frequências): o que cada grupo tem de próprio fica em :mod:`anac_fetcher.temas_datasas`.

O host baixa por GET e confere o frescor por HEAD (``Last-Modified``). O DataSAS não
tem GET por arquivo (ver :mod:`anac_fetcher.datasas`), então o plugin desvia as
entradas de endereço sintético para esta fonte:

- **frescor:** a data e hora do arquivo na grade do portal faz o papel do
  ``Last-Modified``. A grade de um ano é listada uma vez por execução (cache
  compartilhado entre as threads) e dá o carimbo ``@AAAAMMDD`` do nome, o
  veredito do ``check`` e a data de origem gravada no sidecar;
- **download:** o arquivo já extraído do ZIP (um CSV; nos microdados, o ZIP interno)
  é gravado de forma atômica, com o sidecar (``sha256``, tamanho, data da grade como
  ``last_modified`` de procedência ``catalogo``, nome do arquivo no portal em
  ``metadata``).
- **arquivo vazio na fonte** (só nos grupos que o toleram, ver
  :attr:`~anac_fetcher.temas_datasas.TemaDataSAS.vazio_tolerado`): o portal entrega
  um ZIP sem membros para alguns dias. Confirmado por duas tentativas, o vazio vira
  uma marca no bruto (o sidecar sozinho, com ``datasas_vazio``), um aviso e o motivo
  ``source-empty``; o ``check`` a trata como "indisponível na fonte" e não baixa de
  novo (a marca é reavaliada uma vez por mês, :data:`REVERIFICAR_VAZIO_DIAS`).
- **nomes repetidos na grade** (só nos grupos que os toleram): uma linha é escolhida
  por :func:`escolher_copia`.

O bruto é acervo: nada que já existe é sobrescrito. O carimbo do nome é o dia (UTC)
da data da grade. Uma reescrita no mesmo dia, com conteúdo diferente, vira uma
versão ao lado, ``@AAAAMMDDTHHMMSS`` (a hora da grade), que o descarte de regeração
idêntica trata como qualquer outra. Um plano de coleta com o dia desatualizado (a
grade já tem outra data) não grava nada: a próxima execução refaz.

As sessões do portal ficam num conjunto de no máximo duas, usadas por quem precisar
(o conjunto, não a thread, define o limite de conexões); o ritmo (uma requisição
por segundo) vale para o processo todo.
"""

from __future__ import annotations

import dataclasses
import datetime as dt
import email.utils
import hashlib
import logging
import os
import queue
import re
import tempfile
import threading
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any, NamedTuple

from quantilica.cli import sdk as _sdk
from quantilica.cli.sdk import PENDING_PUBLICATION_REASON, CheckPlanItem
from quantilica.core.dates import isoformat_utc
from quantilica.core.http import HttpStatusError
from quantilica.core.manifests import (
    DownloadManifest,
    SourceMetadata,
    manifest_sidecar_path,
    read_manifest_sidecar,
    write_manifest_sidecar,
)

from .datasas import (
    BASE_URL,
    AnoNaoOferecidoError,
    Arquivo,
    ArquivoVazioError,
    DataSAS,
    DataSASError,
    Endereco,
    RespostaInesperadaError,
    Ritmo,
    ler_endereco,
)
from .temas_datasas import (
    TemaDataSAS,
    copia_unica_do_tema,
    especificacao,
    validar_csv,
)

__all__ = [
    "ARQUIVO_VAZIO",
    "ArquivoNaoPublicadoError",
    "FonteDataSAS",
    "PLANO_DESATUALIZADO",
    "REVERIFICAR_VAZIO_DIAS",
    "ResultadoBaixa",
    "caminho_com_hora",
    "carimbo_do_nome",
    "e_marca_de_vazio",
    "escolher_copia",
    "gravar_csv",
    "gravar_marca_de_vazio",
    "reparar_sidecar",
    "validar_csv",
]

# Motivo do item de falha de listagem do ``check`` (hosts sem a constante usam o texto).
LISTING_ERROR_REASON = getattr(_sdk, "LISTING_ERROR_REASON", "listing-error")

#: Conexões simultâneas com o portal (cortesia: duas sessões no máximo).
CONEXOES_SIMULTANEAS = 2

#: Validade da grade que decide o frescor e o carimbo do nome (segundos). O download
#: usa a grade da própria sessão (``datasas.VALIDADE_GRADE``, menor) e recusa o que
#: não bate com o carimbo decidido aqui (``plan-outdated``).
VALIDADE_GRADE = 900.0

#: Motivo (``skipped_items`` do ``sync``) de uma entrada cujo caminho vem de um plano
#: com a data da grade já ultrapassada: nada é gravado e a próxima execução refaz.
PLANO_DESATUALIZADO = "plan-outdated"

#: Motivo de uma entrada cujo arquivo está vazio na fonte (o portal entrega um ZIP
#: sem membros): no ``sync`` (``skipped_items``) e no ``check`` (``skip-unavailable``).
ARQUIVO_VAZIO = "source-empty"

#: Depois de quantos dias a marca de arquivo vazio é conferida de novo no portal (a
#: fonte pode preencher o arquivo mais tarde; sem isso, nunca saberíamos).
REVERIFICAR_VAZIO_DIAS = 30

#: Tentativas de baixar um arquivo vazio antes de marcá-lo (um ZIP vazio também é a
#: resposta a um checkbox que não bate; a segunda tentativa refaz a conferência).
_TENTATIVAS_VAZIO = 2

#: Um dia com menos de tantos dias de idade (pela data do arquivo, em UTC) que vem
#: vazio não vira marca: o portal pode estar só atrasado. Pula-se com ``source-empty``,
#: sem gravar nada, e a próxima execução tenta de novo.
IDADE_MINIMA_DA_MARCA_DIAS = 7

#: Quantas linhas de tamanho diferente, entre as de mesmo nome, se tentam antes de
#: dar o arquivo por vazio.
_OUTRAS_COPIAS = 2

#: Chave de ``metadata`` do sidecar que marca o arquivo vazio na fonte.
_CHAVE_VAZIO = "datasas_vazio"

logger = logging.getLogger(__name__)

_CARIMBO = re.compile(r"@(\d{8})(?:T(\d{6}))?(?=\.[^.]+$)")
_SUFIXO_SIDECAR = ".manifest.json"

#: Quantas vezes ``baixar`` decide de novo o nome de destino se outro processo o ocupa.
_TENTATIVAS_DE_NOME = 3

# Diferença tolerada entre a data da grade e a gravada no sidecar (segundos): a
# gravação passa por ISO 8601 com precisão de segundo.
_TOLERANCIA = 1.0


class ArquivoNaoPublicadoError(HttpStatusError):
    """O arquivo (ou o ano dele) não está na grade do portal.

    É um 404 para o host: numa entrada ``pending_publication`` vira "ainda não
    publicado" (entrada pulada, sem erro); nas demais é erro, com a causa no texto.
    """

    def __init__(self, url: str, motivo: str) -> None:
        super().__init__(url, 404)
        self.motivo = motivo
        self.args = (motivo,)


def carimbo_do_nome(path: Path) -> tuple[dt.date, str | None] | None:
    """O dia e a hora (``HHMMSS``, se houver) do carimbo do nome de um arquivo bruto."""
    achado = _CARIMBO.search(path.name)
    if achado is None:
        return None
    dia = dt.datetime.strptime(achado.group(1), "%Y%m%d").date()
    return dia, achado.group(2)


def caminho_com_hora(output: Path, data_utc: dt.datetime) -> Path:
    """O nome de ``output`` com o carimbo ``@AAAAMMDDTHHMMSS`` da hora da grade."""
    return output.with_name(
        _CARIMBO.sub(f"@{data_utc:%Y%m%dT%H%M%S}", output.name, count=1)
    )


def _versoes_do_dia(output: Path) -> list[Path]:
    """As versões do mesmo recurso e dia de ``output``, da mais nova à mais velha.

    Contam o dado e o sidecar sozinho (cópia descartada ou sem dado), com o carimbo
    ``@AAAAMMDD`` ou ``@AAAAMMDDTHHMMSS`` do mesmo dia. A ordem é a do host e a do
    descarte de regeração: carimbo normalizado (sem hora vale ``000000``) e, no
    empate (``@D`` e ``@DT000000``), o nome.
    """
    alvo = carimbo_do_nome(output)
    if alvo is None or not output.parent.is_dir():
        return []
    sem_carimbo = _CARIMBO.sub("@", output.name, count=1)
    # Só os nomes que começam como o do recurso (até o ``@``) podem ser versões dele:
    # o filtro barato evita rodar a expressão em cada arquivo de uma pasta com
    # milhares (um arquivo por dia).
    inicio = _CARIMBO.search(output.name)
    assert inicio is not None
    prefixo = output.name[: inicio.start() + 1]
    achadas: set[str] = set()
    with os.scandir(output.parent) as filhos:
        for filho in filhos:
            nome = filho.name
            if not nome.startswith(prefixo):
                continue
            if nome.endswith(_SUFIXO_SIDECAR):
                nome = nome[: -len(_SUFIXO_SIDECAR)]
            elif nome.endswith(".tmp") or not filho.is_file():
                continue
            if _CARIMBO.sub("@", nome, count=1) != sem_carimbo:
                continue
            carimbo = carimbo_do_nome(Path(nome))
            if carimbo is not None and carimbo[0] == alvo[0]:
                achadas.add(nome)

    def ordem(nome: str) -> tuple[str, str]:
        dia, hora = carimbo_do_nome(Path(nome)) or (alvo[0], None)
        return f"{dia:%Y%m%d}T{hora or '000000'}", nome

    return [output.with_name(n) for n in sorted(achadas, key=ordem, reverse=True)]


def _versoes_com_dado_do_recurso(output: Path) -> list[Path]:
    """Versões com dado do recurso (qualquer carimbo), a mais nova antes."""
    achado = _CARIMBO.search(output.name)
    if achado is None or not output.parent.is_dir():
        return []
    sem_carimbo = _CARIMBO.sub("@", output.name, count=1)
    prefixo = output.name[: achado.start() + 1]
    versoes: list[tuple[str, Path]] = []
    with os.scandir(output.parent) as filhos:
        for filho in filhos:
            nome = filho.name
            if not nome.startswith(prefixo) or nome.endswith((_SUFIXO_SIDECAR, ".tmp")):
                continue
            if _CARIMBO.sub("@", nome, count=1) != sem_carimbo or not filho.is_file():
                continue
            dia, hora = carimbo_do_nome(Path(nome)) or (dt.date.min, None)
            versoes.append((f"{dia:%Y%m%d}T{hora or '000000'}", Path(filho.path)))
    return [p for _, p in sorted(versoes, reverse=True)]


def _tem_dado_sem_sidecar(path: Path) -> bool:
    """Dado sem sidecar: sobra de uma queda entre a gravação dos dois."""
    return path.is_file() and not manifest_sidecar_path(path).exists()


def _sha256_do_arquivo(path: Path) -> str:
    resumo = hashlib.sha256()
    with open(path, "rb") as fh:
        while bloco := fh.read(1 << 20):
            resumo.update(bloco)
    return resumo.hexdigest()


def _sha256_da_versao(path: Path) -> str | None:
    """O ``sha256`` da versão: o do sidecar, ou calculado se só há o dado."""
    manifest = read_manifest_sidecar(path)
    if manifest is not None and manifest.sha256:
        return manifest.sha256
    return _sha256_do_arquivo(path) if path.is_file() else None


def _manifest(
    output: Path,
    dados: bytes,
    *,
    url: str,
    source_id: str,
    dataset_id: str,
    producer: str,
    arquivo: Arquivo,
    content_type: str = "text/csv",
    metadata: dict[str, Any] | None = None,
) -> DownloadManifest:
    """O sidecar de ``dados`` como versão de ``output`` (procedência da grade)."""
    manifest = DownloadManifest.from_digest(
        source_id=source_id,
        dataset_id=dataset_id,
        url=url,
        sha256=hashlib.sha256(dados).hexdigest(),
        size_bytes=len(dados),
        path=str(output.absolute()),
        producer=producer,
        metadata={
            "datasas_arquivo": arquivo.nome,
            "datasas_tema": arquivo.tema,
            **(metadata or {}),
        },
    )
    return dataclasses.replace(
        manifest,
        source_meta=SourceMetadata(
            last_modified=isoformat_utc(arquivo.data_utc),
            modified_source="catalogo",
            content_type=content_type,
            content_length=len(dados),
            requested_url=url,
        ),
    )


def _publicar(temporario: Path, output: Path) -> None:
    """Põe ``temporario`` em ``output`` sem nunca substituir um arquivo existente.

    ``os.link`` falha de forma atômica com ``FileExistsError`` se o nome já existe
    (outro processo ou outra thread chegou antes). Num sistema de arquivos sem
    ``link``, o nome é reservado com ``O_EXCL`` e o dado entra por cima da reserva.
    """
    try:
        os.link(temporario, output)
    except FileExistsError:
        raise
    except OSError:
        os.close(os.open(output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644))
        os.replace(temporario, output)


def gravar_csv(
    output: Path,
    dados: bytes,
    *,
    url: str,
    source_id: str,
    dataset_id: str,
    producer: str,
    arquivo: Arquivo,
    content_type: str = "text/csv",
) -> Path:
    """Grava ``dados`` em ``output`` e o sidecar com a procedência, sem sobrescrever.

    A data e hora da grade vão para ``source_meta.last_modified`` (procedência
    ``catalogo``) e para o mtime do arquivo; o nome que o portal deu ao arquivo vai
    em ``metadata``. O dado é gravado completo num temporário próprio (único por
    chamada) e publicado com ``os.link``, que falha se o nome já existe; o sidecar vem
    logo depois e, se falha, o dado é removido. Uma queda entre os dois deixa um dado
    sem sidecar, que :meth:`FonteDataSAS.versao_em_dia` não aceita como em dia e que o
    próximo download repara (ver :func:`reparar_sidecar`).

    Raises:
        FileExistsError: Já existe dado ou sidecar em ``output`` (inclusive criado por
            outro processo durante a gravação).
    """
    sidecar = manifest_sidecar_path(output)
    if output.exists() or sidecar.exists():
        raise FileExistsError(f"{output.name}: já existe; o bruto não é sobrescrito")
    output.parent.mkdir(parents=True, exist_ok=True)
    manifest = _manifest(
        output,
        dados,
        url=url,
        source_id=source_id,
        dataset_id=dataset_id,
        producer=producer,
        arquivo=arquivo,
        content_type=content_type,
    )
    descritor, caminho = tempfile.mkstemp(
        prefix=f".{output.name}.", suffix=".tmp", dir=output.parent
    )
    temporario = Path(caminho)
    try:
        with os.fdopen(descritor, "wb") as fh:
            fh.write(dados)
            fh.flush()
            os.fsync(fh.fileno())
        os.chmod(temporario, 0o644)
        os.utime(temporario, (time.time(), arquivo.data_utc.timestamp()))
        _publicar(temporario, output)
        try:
            write_manifest_sidecar(output, manifest)
        except BaseException:
            output.unlink(missing_ok=True)
            sidecar.unlink(missing_ok=True)
            raise
    finally:
        temporario.unlink(missing_ok=True)
    return output


def reparar_sidecar(
    output: Path,
    dados: bytes,
    *,
    url: str,
    source_id: str,
    dataset_id: str,
    producer: str,
    arquivo: Arquivo,
    content_type: str = "text/csv",
) -> None:
    """Grava o sidecar de um dado que ficou sem ele (queda entre os dois).

    Só vale se ``dados`` é byte a byte o conteúdo do arquivo em ``output``.
    """
    if _sha256_do_arquivo(output) != hashlib.sha256(dados).hexdigest():
        raise ValueError(f"{output.name}: o conteúdo difere; o sidecar não é reparado")
    write_manifest_sidecar(
        output,
        _manifest(
            output,
            dados,
            url=url,
            source_id=source_id,
            dataset_id=dataset_id,
            producer=producer,
            arquivo=arquivo,
            content_type=content_type,
        ),
    )


def gravar_marca_de_vazio(
    output: Path,
    *,
    url: str,
    source_id: str,
    dataset_id: str,
    producer: str,
    arquivo: Arquivo,
    content_type: str = "text/csv",
) -> None:
    """Registra que o arquivo está vazio na fonte: o sidecar de ``output``, sem dado.

    O sidecar leva o tamanho zero, a data da grade (``last_modified``, que decide se a
    marca ainda vale) e ``datasas_vazio`` em ``metadata``. Substitui uma marca
    anterior (a reavaliação mensal); nunca existe dado em ``output``: quem chama
    confere antes.
    """
    if output.exists():
        raise FileExistsError(f"{output.name}: tem dado; a marca de vazio não o cobre")
    output.parent.mkdir(parents=True, exist_ok=True)
    write_manifest_sidecar(
        output,
        _manifest(
            output,
            b"",
            url=url,
            source_id=source_id,
            dataset_id=dataset_id,
            producer=producer,
            arquivo=arquivo,
            content_type=content_type,
            metadata={_CHAVE_VAZIO: True},
        ),
    )


def e_marca_de_vazio(path: Path) -> bool:
    """O sidecar de ``path`` é uma marca de arquivo vazio na fonte (e não há dado)?"""
    if path.exists():
        return False
    manifest = read_manifest_sidecar(path)
    return manifest is not None and bool(manifest.metadata.get(_CHAVE_VAZIO))


def _agora() -> dt.datetime:
    return dt.datetime.now(dt.UTC)


def _prazo_da_marca(path: Path) -> int:
    """Dias até reconferir a marca: o prazo fixo mais 0 a 6 dias, pelo dia do nome.

    O deslocamento é determinístico (o dia do carimbo) e espalha as marcas de uma
    janela vazia longa, que nasceram juntas, em vez de vencerem todas no mesmo dia.
    """
    carimbo = carimbo_do_nome(path)
    deslocamento = carimbo[0].toordinal() % 7 if carimbo is not None else 0
    return REVERIFICAR_VAZIO_DIAS + deslocamento


def _marca_vencida(path: Path) -> bool:
    """A marca de vazio passou do prazo (:func:`_prazo_da_marca`)?"""
    manifest = read_manifest_sidecar(path)
    if manifest is None:
        return True
    try:
        quando = dt.datetime.fromisoformat(manifest.fetched_at)
    except ValueError:
        return True
    if quando.tzinfo is None:
        quando = quando.replace(tzinfo=dt.UTC)
    return (_agora() - quando).days >= _prazo_da_marca(path)


_ZERO = re.compile(r"^0*[,.]?0*[KMG]b$", re.IGNORECASE)


def escolher_copia(copias: list[Arquivo]) -> Arquivo:
    """A linha da grade que vale entre as de mesmo nome.

    O portal repete nomes (versões regeradas do mesmo dia); o download devolve o mesmo
    conteúdo para qualquer uma delas, mas só uma pode ser a entrada. A regra,
    estável: a que não tem tamanho zero (``0,Kb``), depois a de data e hora mais
    recente, depois a última da grade.
    """
    return max(
        copias,
        key=lambda a: (
            not (a.tamanho is not None and _ZERO.match(a.tamanho)),
            a.data_hora,
            a.ocorrencia,
        ),
    )


class ResultadoBaixa(NamedTuple):
    """O que :meth:`FonteDataSAS.baixar` fez.

    Attributes:
        path: O arquivo (dado ou sidecar) que vale para a entrada; pode não existir
            quando ``pulado`` está preenchido.
        gravado: Se uma versão nova foi gravada agora.
        pulado: Motivo de não ter gravado por causa de um plano desatualizado
            (:data:`PLANO_DESATUALIZADO`); ``None`` nos demais casos.
    """

    path: Path
    gravado: bool
    pulado: str | None = None


def _rotulo_periodo(e: Endereco) -> str:
    if e.ano is None:
        return e.arquivo or "?"
    return f"{e.ano}-{e.mes or 0:02d}"


def _particao(entry: dict[str, Any]) -> str:
    """``AAAA``, ``AAAA-MM`` ou ``AAAA-MM-DD``, conforme a granularidade da entrada."""
    ano, mes, dia = entry.get("year"), entry.get("month"), entry.get("day")
    texto = str(ano)
    if mes:
        texto += f"-{int(mes):02d}"
        if dia:
            texto += f"-{int(dia):02d}"
    return texto


class FonteDataSAS:
    """Sessões, cache de grades e decisões de frescor do DataSAS para o plugin.

    Args:
        base_url: Endereço do formulário (os testes apontam para um servidor local).
        ritmo: Controle do intervalo entre requisições (padrão: o do processo).
        sessao: Fábrica de sessões (testes); recebe ``base_url`` e ``ritmo``.
    """

    def __init__(
        self,
        base_url: str = BASE_URL,
        *,
        ritmo: Ritmo | None = None,
        sessao: Callable[..., DataSAS] | None = None,
    ) -> None:
        self.base_url = base_url
        self._ritmo = ritmo
        self._fabrica = sessao or DataSAS
        self._livres: queue.LifoQueue[DataSAS] = queue.LifoQueue()
        self._sessoes: list[DataSAS] = []
        self._trava = threading.Lock()
        self._grades: dict[tuple[int, int | None], tuple[float, list[Arquivo]]] = {}
        self._travas_grade: dict[tuple[int, int | None], threading.Lock] = {}

    # -- endereço, sessão e grade --

    def endereco(self, url: str) -> Endereco | None:
        """O endereço sintético de ``url``, ou ``None`` se não é do DataSAS."""
        return ler_endereco(url, base_url=self.base_url)

    @contextmanager
    def _sessao(self) -> Iterator[DataSAS]:
        """Uma das (no máximo duas) sessões, de uso exclusivo enquanto o bloco dura."""
        try:
            sessao = self._livres.get_nowait()
        except queue.Empty:
            sessao = None
            with self._trava:
                if len(self._sessoes) < CONEXOES_SIMULTANEAS:
                    kwargs: dict[str, Any] = {}
                    if self._ritmo is not None:
                        kwargs["ritmo"] = self._ritmo
                    sessao = self._fabrica(self.base_url, **kwargs)
                    sessao.__enter__()
                    self._sessoes.append(sessao)
            if sessao is None:
                sessao = self._livres.get()
        try:
            yield sessao
        finally:
            self._livres.put(sessao)

    def fechar(self) -> None:
        """Fecha as sessões abertas e esquece as grades (fim de uma execução)."""
        with self._trava:
            sessoes, self._sessoes = self._sessoes, []
            self._grades.clear()
            self._livres = queue.LifoQueue()
        for sessao in sessoes:
            sessao.fechar()

    def _grade(self, url: str, e: Endereco) -> list[Arquivo]:
        chave = (e.tema, e.ano)
        with self._trava:
            trava = self._travas_grade.setdefault(chave, threading.Lock())
        with trava:
            guardada = self._grades.get(chave)
            if guardada is not None and time.monotonic() - guardada[0] < VALIDADE_GRADE:
                return guardada[1]
            try:
                with self._sessao() as sessao:
                    arquivos = sessao.listar(e.tema, e.ano)
            except AnoNaoOferecidoError as exc:
                raise ArquivoNaoPublicadoError(url, str(exc)) from exc
            if not arquivos:
                raise DataSASError(
                    f"a grade do tema {e.tema}"
                    + (f", ano {e.ano}" if e.ano is not None else "")
                    + " veio vazia"
                )
            with self._trava:
                self._grades[chave] = (time.monotonic(), arquivos)
            return arquivos

    def arquivo(self, url: str) -> Arquivo:
        """A linha da grade do arquivo da entrada de endereço ``url``.

        Raises:
            ArquivoNaoPublicadoError: O arquivo (ou o ano) não está na grade.
            DataSASError: Portal fora do ar, grade vazia ou resposta inesperada.
        """
        e = self.endereco(url)
        if e is None:
            raise ValueError(f"não é um endereço do DataSAS: {url}")
        arquivos = self._grade(url, e)
        achados = [
            a
            for a in arquivos
            if (e.arquivo is None or a.nome == e.arquivo)
            and (e.mes is None or a.mes == e.mes)
        ]
        if not achados:
            raise ArquivoNaoPublicadoError(
                url,
                f"o arquivo {e.arquivo or 'de ' + _rotulo_periodo(e)} não está na "
                f"grade do portal (tema {e.tema}"
                + (f", ano {e.ano}" if e.ano is not None else "")
                + f": {len(arquivos)} arquivo(s) listado(s))",
            )
        if len(achados) > 1:
            if len({a.nome for a in achados}) == 1 and copia_unica_do_tema(e.tema):
                return escolher_copia(achados)
            raise RespostaInesperadaError(
                f"a grade do tema {e.tema}, ano {e.ano}, tem {len(achados)} arquivos "
                f"para {_rotulo_periodo(e)}: {[a.nome for a in achados]}"
            )
        return achados[0]

    # -- frescor --

    @staticmethod
    def versao_em_dia(output: Path, arquivo: Arquivo) -> Path | None:
        """A versão do dia de ``output`` que já reflete a data da grade, se houver.

        Vale a mais nova do dia (``@AAAAMMDD`` ou ``@AAAAMMDDTHHMMSS``), com o dado ou
        só com o sidecar: está em dia se a data e hora gravadas no sidecar alcançam a
        da grade (uma reescrita no mesmo dia, mais tarde, não alcança). Sem data
        gravada, vale o carimbo do nome (o dia).
        """
        versoes = _versoes_do_dia(output)
        if not versoes:
            return None
        vigente = versoes[0]
        if _tem_dado_sem_sidecar(vigente):
            return None  # queda entre o dado e o sidecar: não há data a comparar
        if e_marca_de_vazio(vigente) and _marca_vencida(vigente):
            return None  # vazio na fonte há muito tempo: confere de novo
        manifest = read_manifest_sidecar(vigente)
        gravada = (
            manifest.source_meta.last_modified_at
            if manifest is not None and manifest.source_meta is not None
            else None
        )
        if gravada is None:
            return vigente
        if (arquivo.data_utc - gravada).total_seconds() <= _TOLERANCIA:
            return vigente
        return None

    @classmethod
    def em_dia(cls, local: Path, arquivo: Arquivo) -> bool:
        """A cópia local (ou só o sidecar) já reflete a data da grade?"""
        return cls.versao_em_dia(local, arquivo) is not None

    def checar(
        self,
        entry: dict[str, Any],
        output_dir: Path,
        path_builder: Callable[..., Path],
    ) -> CheckPlanItem:
        """Veredito de frescor de uma entrada, sem baixar o CSV.

        A decisão vem da data da grade. Quem compara arquivos por tamanho precisa de
        um ``remote_size``: o portal não o dá (o da grade é arredondado), e a cópia em
        dia é, por definição, igual ao remoto, então o tamanho dela é declarado. Sem
        cópia em dia, o tamanho fica vazio e o caminho (carimbo novo) não tem versão
        anterior: baixa.
        """
        url = str(entry["url"])
        eid = str(entry.get("id", "unknown"))
        grupo = str(entry.get("group"))
        particao = _particao(entry)
        base: dict[str, Any] = {
            "dataset": grupo,
            "id": eid,
            "url": url,
            "partition": particao,
            "remote_etag": None,
            "remote_last_modified": None,
            "remote_size": None,
            "entry": dict(entry),
        }
        try:
            arquivo = self.arquivo(url)
        except ArquivoNaoPublicadoError as exc:
            pendente = bool(entry.get("pending_publication"))
            local = path_builder(output_dir, entry, None)
            if pendente:
                return CheckPlanItem(
                    local_path=str(local),
                    local_exists=local.exists(),
                    action="skip-unavailable",
                    reason=PENDING_PUBLICATION_REASON,
                    **base,
                )
            return self._erro(base, exc, output_dir, path_builder, entry)
        except DataSASError as exc:
            return self._erro(base, exc, output_dir, path_builder, entry)
        local = path_builder(output_dir, entry, arquivo.data_utc.date())
        existe = bool(_versoes_do_dia(local))
        vigente = self.versao_em_dia(local, arquivo)
        tamanho: int | None = None
        if vigente is not None:
            local = vigente
            manifest = read_manifest_sidecar(vigente)
            if manifest is not None and manifest.size_bytes:
                tamanho = manifest.size_bytes
            elif vigente.exists():
                tamanho = vigente.stat().st_size
            acao, motivo = (
                "skip-up-to-date",
                ("local-fresh" if vigente.exists() else "manifest-fresh"),
            )
        else:
            acao, motivo = "download", "remote-newer" if existe else "not-present"
        base["remote_last_modified"] = email.utils.format_datetime(
            arquivo.data_utc, usegmt=True
        )
        if vigente is not None and e_marca_de_vazio(vigente):
            # Vazio na fonte e já registrado: o portal não tem o que baixar. Como um
            # período ainda não publicado, o plano mantém o item e não o baixa.
            return CheckPlanItem(
                local_path=str(vigente),
                local_exists=True,
                action="skip-unavailable",
                reason=ARQUIVO_VAZIO,
                **base,
            )
        base["remote_size"] = tamanho
        return CheckPlanItem(
            local_path=str(local),
            local_exists=existe,
            action=acao,
            reason=motivo,
            **base,
        )

    @staticmethod
    def _erro(
        base: dict[str, Any],
        exc: BaseException,
        output_dir: Path,
        path_builder: Callable[..., Path],
        entry: dict[str, Any],
    ) -> CheckPlanItem:
        """Falha de listagem: o plano a registra e o ``sync --from-plan`` a acusa."""
        local = path_builder(output_dir, entry, None)
        corpo = dict(base)
        corpo["entry"] = {
            **dict(entry),
            "error": str(exc),
            "error_class": type(exc).__name__,
        }
        return CheckPlanItem(
            local_path=str(local),
            local_exists=local.exists(),
            action="skip-unavailable",
            reason=LISTING_ERROR_REASON,
            **corpo,
        )

    # -- download --

    def baixar(
        self,
        url: str,
        output: Path,
        *,
        force: bool,
        source_id: str,
        dataset_id: str,
        producer: str,
        progress: Callable[[int, int], None] | None = None,
    ) -> ResultadoBaixa:
        """Baixa o CSV da entrada ``url``; ``output`` leva o carimbo do dia esperado.

        Nunca sobrescreve: se o dia da grade (o da listagem que valeu para o download)
        não é o do carimbo de ``output`` (plano desatualizado), nada é gravado e o
        resultado traz :data:`PLANO_DESATUALIZADO`; se já existe uma versão do dia em
        ``output``, a nova entra em ``@AAAAMMDDTHHMMSS`` (ou nem entra, se é idêntica
        à que já está em dia). Sem ``force``, uma versão em dia não é baixada de novo.
        """
        e = self.endereco(url)
        assert e is not None
        carimbo = carimbo_do_nome(output)
        assert carimbo is not None, output.name
        tema = _tema_do_destino(output, e)
        arquivo = self.arquivo(url)
        if not force:
            vigente = self.versao_em_dia(output, arquivo)
            if vigente is not None:
                vazia = ARQUIVO_VAZIO if e_marca_de_vazio(vigente) else None
                return ResultadoBaixa(vigente, False, vazia)
        if arquivo.data_utc.date() != carimbo[0]:
            return self._desatualizado(output, arquivo, carimbo[0])
        usado, dados = self._conteudo(url, e, arquivo, tema)
        if usado.data_utc.date() != carimbo[0]:
            return self._desatualizado(output, usado, carimbo[0])
        argumentos: dict[str, Any] = {
            "url": url,
            "source_id": source_id,
            "dataset_id": dataset_id,
            "producer": producer,
            "arquivo": usado,
            "content_type": tema.content_type,
        }
        if dados is None:
            return self._vazio(output, tema, argumentos)
        tema.validar(dados, usado.nome)
        if e_marca_de_vazio(output):
            # O arquivo, antes vazio, agora tem conteúdo: a marca cede ao dado.
            manifest_sidecar_path(output).unlink(missing_ok=True)
        for _tentativa in range(_TENTATIVAS_DE_NOME):
            acao, destino = self._destino(output, usado, dados)
            if acao == "nada":
                return ResultadoBaixa(output, False)
            assert destino is not None
            if acao == "reparar":
                reparar_sidecar(destino, dados, **argumentos)
                return ResultadoBaixa(destino, False)
            try:
                gravar_csv(destino, dados, **argumentos)
            except FileExistsError:
                # Outro processo chegou antes ao mesmo nome: decide de novo, com o
                # que ele gravou (a versão com hora, ou nada se for idêntica).
                continue
            if progress is not None:
                progress(len(dados), len(dados))
            return ResultadoBaixa(destino, True)
        raise DataSASError(
            f"{output.name}: o nome continuou ocupado por outro processo depois de "
            f"{_TENTATIVAS_DE_NOME} tentativas; nada foi sobrescrito"
        )

    def _conteudo(
        self, url: str, e: Endereco, arquivo: Arquivo, tema: TemaDataSAS
    ) -> tuple[Arquivo, bytes | None]:
        """Baixa o arquivo e devolve a linha da grade que valeu e o conteúdo.

        O conteúdo é ``None`` quando o portal entrega um ZIP sem membros e o grupo
        tolera o vazio: confirmado por :data:`_TENTATIVAS_VAZIO` tentativas com a
        linha que decidiu o nome e, se a grade repete o nome, por até
        :data:`_OUTRAS_COPIAS` linhas de tamanho diferente (a primeira que trouxer
        conteúdo vale). Num grupo que não tolera o vazio, o vazio é erro
        (:class:`~anac_fetcher.datasas.ArquivoVazioError`).
        """
        tentativas = [arquivo] * (_TENTATIVAS_VAZIO if tema.vazio_tolerado else 1)
        for linha in tentativas:
            try:
                with self._sessao() as sessao:
                    return sessao.baixar_unico_com_arquivo(
                        e.tema, linha.nome, e.ano, ocorrencia=linha.ocorrencia
                    )
            except ArquivoVazioError:
                if not tema.vazio_tolerado:
                    raise
        if arquivo.copias > 1:
            for linha in self._outras_copias(url, e, arquivo):
                try:
                    with self._sessao() as sessao:
                        return sessao.baixar_unico_com_arquivo(
                            e.tema, linha.nome, e.ano, ocorrencia=linha.ocorrencia
                        )
                except ArquivoVazioError:
                    continue
        return arquivo, None

    def _outras_copias(self, url: str, e: Endereco, arquivo: Arquivo) -> list[Arquivo]:
        """Linhas de mesmo nome e tamanho diferente da tentada (no máximo duas)."""
        vistos = {arquivo.tamanho}
        outras: list[Arquivo] = []
        candidatas = sorted(
            (
                a
                for a in self._grade(url, e)
                if a.nome == arquivo.nome and a.ocorrencia != arquivo.ocorrencia
            ),
            key=lambda a: (
                not (a.tamanho is not None and _ZERO.match(a.tamanho)),
                a.data_hora,
                a.ocorrencia,
            ),
            reverse=True,
        )
        for a in candidatas:
            if a.tamanho in vistos or (
                a.tamanho is not None and _ZERO.match(a.tamanho)
            ):
                continue
            vistos.add(a.tamanho)
            outras.append(a)
            if len(outras) == _OUTRAS_COPIAS:
                break
        return outras

    @staticmethod
    def _vazio(
        output: Path, tema: TemaDataSAS, argumentos: dict[str, Any]
    ) -> ResultadoBaixa:
        """Trata o ZIP vazio: retrocesso, dia recente ou marca; não grava dado.

        - **Retrocesso:** o recurso já tem versão com dado (de qualquer carimbo) e a
          fonte agora entrega vazio: o aviso diz isso, a versão com dado segue
          vigente e nenhuma marca é gravada (ela esconderia o dado no ``check``).
        - **Dia recente** (menos de :data:`IDADE_MINIMA_DA_MARCA_DIAS` dias, pela
          data do arquivo em UTC): o portal pode estar só atrasado; nada é gravado
          e a próxima execução tenta de novo.
        - Senão, grava a marca de vazio e avisa.
        """
        usado: Arquivo = argumentos["arquivo"]
        com_dado = _versoes_com_dado_do_recurso(output)
        if com_dado:
            logger.warning(
                "[datasas] %s: RETROCESSO na fonte: o portal entrega agora um ZIP "
                "vazio (data da grade %s), mas já existe a versão com dado %s; a "
                "versão com dado segue vigente e nenhuma marca foi gravada",
                output.name,
                usado.data_hora.isoformat(sep=" "),
                com_dado[0].name,
            )
            return ResultadoBaixa(com_dado[0], False, ARQUIVO_VAZIO)
        idade = (_agora().date() - usado.data_utc.date()).days
        if idade < IDADE_MINIMA_DA_MARCA_DIAS:
            logger.warning(
                "[datasas] %s: o portal entregou um ZIP vazio para um dia de %d "
                "dia(s) de idade (data da grade %s); pode ser atraso, então nada foi "
                "registrado e a próxima execução tenta de novo",
                output.name,
                idade,
                usado.data_hora.isoformat(sep=" "),
            )
            return ResultadoBaixa(output, False, ARQUIVO_VAZIO)
        logger.warning(
            "[datasas] %s: arquivo vazio na fonte (a grade o lista, com data %s, e "
            "o portal entrega um ZIP sem nenhum membro); registrado como vazio e não "
            "será baixado de novo antes de %d dias",
            output.name,
            usado.data_hora.isoformat(sep=" "),
            _prazo_da_marca(output),
        )
        gravar_marca_de_vazio(output, **argumentos)
        return ResultadoBaixa(output, False, ARQUIVO_VAZIO)

    @staticmethod
    def _desatualizado(
        output: Path, arquivo: Arquivo, esperado: dt.date
    ) -> ResultadoBaixa:
        logger.warning(
            "[datasas] %s: o arquivo mudou no portal desde que o nome foi decidido (o "
            "carimbo do nome é %s e a grade já está em %s); nada foi gravado, a "
            "próxima execução refaz",
            output.name,
            esperado,
            arquivo.data_utc.date(),
        )
        return ResultadoBaixa(output, False, PLANO_DESATUALIZADO)

    @staticmethod
    def _destino(
        output: Path, arquivo: Arquivo, dados: bytes
    ) -> tuple[str, Path | None]:
        """Decide onde e se gravar ``dados`` sem sobrescrever nada.

        Devolve ``("gravar", caminho)``, ``("reparar", caminho)`` (um dado do dia sem
        sidecar, idêntico a ``dados``: só falta o sidecar) ou ``("nada", None)``.
        ``output`` livre (nem dado nem sidecar): é ele. Já existe versão do dia: a nova
        vai para o nome com a hora da grade, e se o conteúdo é igual ao de uma versão
        do dia já gravada com essa data e hora (ou mais nova), não há o que gravar.
        """
        versoes = _versoes_do_dia(output)
        if not versoes:
            return "gravar", output
        sha = hashlib.sha256(dados).hexdigest()
        com_hora = caminho_com_hora(output, arquivo.data_utc)
        for versao in versoes:
            if _tem_dado_sem_sidecar(versao):
                if _sha256_do_arquivo(versao) == sha:
                    return "reparar", versao
                continue
            if _sha256_da_versao(versao) != sha:
                continue
            manifest = read_manifest_sidecar(versao)
            gravada = (
                manifest.source_meta.last_modified_at
                if manifest is not None and manifest.source_meta is not None
                else None
            )
            if gravada is not None and (
                (arquivo.data_utc - gravada).total_seconds() <= _TOLERANCIA
            ):
                return "nada", None
        if com_hora.exists() or manifest_sidecar_path(com_hora).exists():
            raise DataSASError(
                f"já existe {com_hora.name} com conteúdo diferente do que o portal "
                "entregou agora para a mesma data e hora; nada foi sobrescrito"
            )
        return "gravar", com_hora


def _tema_do_destino(output: Path, e: Endereco) -> TemaDataSAS:
    """A especificação do grupo da pasta de ``output``, conferida com o endereço."""
    try:
        tema = especificacao(output.parent.name)
    except KeyError:
        raise DataSASError(
            f"{output.parent.name!r} não é um grupo do DataSAS (arquivo {output.name})"
        ) from None
    if tema.tema != e.tema:
        raise DataSASError(
            f"o endereço de {output.name} é do tema {e.tema}, e o grupo "
            f"{tema.grupo} é do tema {tema.tema}"
        )
    return tema


def data_do_carimbo(arquivo: Arquivo) -> dt.date:
    """O dia (UTC) do carimbo ``@AAAAMMDD`` de um arquivo da grade."""
    return arquivo.data_utc.date()
