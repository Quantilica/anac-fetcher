"""Coleta dos temas do DataSAS dentro do fluxo do ``FetcherApp``.

O host baixa por GET e confere o frescor por HEAD (``Last-Modified``). O DataSAS não
tem GET por arquivo (ver :mod:`anac_fetcher.datasas`), então o plugin desvia as
entradas de endereço sintético para esta fonte:

- **frescor:** a data e hora do arquivo na grade do portal faz o papel do
  ``Last-Modified``. A grade de um ano é listada uma vez por execução (cache
  compartilhado entre as threads) e dá o carimbo ``@AAAAMMDD`` do nome, o
  veredito do ``check`` e a data de origem gravada no sidecar;
- **download:** o CSV já extraído do ZIP é gravado de forma atômica, com o sidecar
  (``sha256``, tamanho, data da grade como ``last_modified`` de procedência
  ``catalogo``, nome do arquivo no portal em ``metadata``).

Cada thread de download tem a sua sessão do portal; o ritmo (uma requisição por
segundo) vale para o processo todo.
"""

from __future__ import annotations

import dataclasses
import datetime as dt
import email.utils
import hashlib
import os
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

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

from .catalog_tarifas import TEMAS_POR_GRUPO, cabecalho_conhecido
from .datasas import (
    BASE_URL,
    AnoNaoOferecidoError,
    Arquivo,
    DataSAS,
    DataSASError,
    Endereco,
    RespostaInesperadaError,
    Ritmo,
    ler_endereco,
)

__all__ = [
    "ArquivoNaoPublicadoError",
    "FonteDataSAS",
    "gravar_csv",
    "validar_csv",
]

# Motivo do item de falha de listagem do ``check`` (hosts sem a constante usam o texto).
LISTING_ERROR_REASON = getattr(_sdk, "LISTING_ERROR_REASON", "listing-error")

#: Conexões simultâneas com o portal (cortesia: duas sessões no máximo).
CONEXOES_SIMULTANEAS = 2

#: Validade da grade guardada na execução (segundos).
VALIDADE_GRADE = 900.0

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


def validar_csv(dados: bytes, grupo: str, nome: str) -> None:
    """Confere o cabeçalho e a existência de linhas do CSV recém-baixado.

    Raises:
        RespostaInesperadaError: Cabeçalho que a fonte nunca publicou para o grupo,
            ou CSV sem nenhuma linha de dados.
    """
    cabecalho, _, resto = dados.partition(b"\n")
    texto = cabecalho.decode("utf-8-sig", errors="replace").strip()
    colunas = [c.strip() for c in texto.split(";")]
    if not cabecalho_conhecido(grupo, colunas):
        raise RespostaInesperadaError(
            f"o CSV {nome!r} tem um cabeçalho que a fonte nunca publicou para "
            f"{grupo}: {colunas[:12]}"
        )
    if not resto.strip():
        raise RespostaInesperadaError(f"o CSV {nome!r} tem só o cabeçalho, sem linhas")


def gravar_csv(
    output: Path,
    dados: bytes,
    *,
    url: str,
    source_id: str,
    dataset_id: str,
    producer: str,
    arquivo: Arquivo,
) -> Path:
    """Grava ``dados`` em ``output`` (atômico) e o sidecar com a procedência.

    A data e hora da grade vão para ``source_meta.last_modified`` (procedência
    ``catalogo``) e para o mtime do arquivo; o nome que o portal deu ao arquivo vai
    em ``metadata``.
    """
    output.parent.mkdir(parents=True, exist_ok=True)
    temporario = output.with_name(f".{output.name}.{os.getpid()}.tmp")
    try:
        with open(temporario, "wb") as fh:
            fh.write(dados)
            fh.flush()
            os.fsync(fh.fileno())
        data = arquivo.data_utc
        os.utime(temporario, (time.time(), data.timestamp()))
        os.replace(temporario, output)
    finally:
        temporario.unlink(missing_ok=True)
    manifest = DownloadManifest.from_digest(
        source_id=source_id,
        dataset_id=dataset_id,
        url=url,
        sha256=hashlib.sha256(dados).hexdigest(),
        size_bytes=len(dados),
        path=str(output.absolute()),
        producer=producer,
        metadata={"datasas_arquivo": arquivo.nome, "datasas_tema": arquivo.tema},
    )
    manifest = dataclasses.replace(
        manifest,
        source_meta=SourceMetadata(
            last_modified=isoformat_utc(data),
            modified_source="catalogo",
            content_type="text/csv",
            content_length=len(dados),
            requested_url=url,
        ),
    )
    write_manifest_sidecar(output, manifest)
    return output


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
        self._local = threading.local()
        self._sessoes: list[DataSAS] = []
        self._trava = threading.Lock()
        self._conexoes = threading.BoundedSemaphore(CONEXOES_SIMULTANEAS)
        self._grades: dict[tuple[int, int | None], tuple[float, list[Arquivo]]] = {}
        self._travas_grade: dict[tuple[int, int | None], threading.Lock] = {}

    # -- endereço, sessão e grade --

    def endereco(self, url: str) -> Endereco | None:
        """O endereço sintético de ``url``, ou ``None`` se não é do DataSAS."""
        return ler_endereco(url, base_url=self.base_url)

    def _sessao(self) -> DataSAS:
        sessao = getattr(self._local, "sessao", None)
        if sessao is None:
            kwargs: dict[str, Any] = {}
            if self._ritmo is not None:
                kwargs["ritmo"] = self._ritmo
            sessao = self._fabrica(self.base_url, **kwargs)
            sessao.__enter__()
            self._local.sessao = sessao
            with self._trava:
                self._sessoes.append(sessao)
        return sessao

    def fechar(self) -> None:
        """Fecha as sessões abertas e esquece as grades (fim de uma execução)."""
        with self._trava:
            sessoes, self._sessoes = self._sessoes, []
            self._grades.clear()
        for sessao in sessoes:
            sessao.fechar()
        self._local = threading.local()

    def _grade(self, url: str, e: Endereco) -> list[Arquivo]:
        chave = (e.tema, e.ano)
        with self._trava:
            trava = self._travas_grade.setdefault(chave, threading.Lock())
        with trava:
            guardada = self._grades.get(chave)
            if guardada is not None and time.monotonic() - guardada[0] < VALIDADE_GRADE:
                return guardada[1]
            try:
                with self._conexoes:
                    arquivos = self._sessao().listar(e.tema, e.ano)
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
                f"o arquivo de {e.ano}-{e.mes or 0:02d} não está na grade do portal "
                f"(tema {e.tema}, ano {e.ano}: {len(arquivos)} arquivo(s) listado(s))",
            )
        if len(achados) > 1:
            raise RespostaInesperadaError(
                f"a grade do tema {e.tema}, ano {e.ano}, tem {len(achados)} arquivos "
                f"para {e.ano}-{e.mes or 0:02d}: {[a.nome for a in achados]}"
            )
        return achados[0]

    # -- frescor --

    @staticmethod
    def em_dia(local: Path, arquivo: Arquivo) -> bool:
        """A cópia local (ou só o sidecar) já reflete a data da grade?

        O caminho ``local`` leva o carimbo do dia da grade; existir não basta se o
        arquivo foi reescrito no mesmo dia depois da cópia: compara-se a data e hora
        gravadas no sidecar.
        """
        if not local.exists() and not manifest_sidecar_path(local).exists():
            return False
        manifest = read_manifest_sidecar(local)
        gravada = (
            manifest.source_meta.last_modified_at
            if manifest is not None and manifest.source_meta is not None
            else None
        )
        if gravada is None:
            return True  # sem data gravada, vale o carimbo do nome (o dia)
        return (arquivo.data_utc - gravada).total_seconds() <= _TOLERANCIA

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
        particao = f"{entry.get('year')}-{int(entry.get('month') or 0):02d}"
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
        existe = local.exists() or manifest_sidecar_path(local).exists()
        fresco = self.em_dia(local, arquivo)
        tamanho: int | None = None
        if fresco:
            manifest = read_manifest_sidecar(local)
            if manifest is not None and manifest.size_bytes:
                tamanho = manifest.size_bytes
            elif local.exists():
                tamanho = local.stat().st_size
            acao, motivo = (
                "skip-up-to-date",
                ("local-fresh" if local.exists() else "manifest-fresh"),
            )
        else:
            acao, motivo = "download", "remote-newer" if existe else "not-present"
        base["remote_last_modified"] = email.utils.format_datetime(
            arquivo.data_utc, usegmt=True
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
    ) -> Path:
        """Baixa o CSV da entrada ``url`` para ``output`` (já com o carimbo da grade).

        Sem ``force``, uma cópia (ou sidecar) em dia não é baixada de novo.
        """
        e = self.endereco(url)
        assert e is not None
        arquivo = self.arquivo(url)
        grupo = next(g for g, t in TEMAS_POR_GRUPO.items() if t == e.tema)
        if not force and self.em_dia(output, arquivo):
            return output
        with self._conexoes:
            dados = self._sessao().baixar_unico(e.tema, arquivo.nome, e.ano)
        validar_csv(dados, grupo, arquivo.nome)
        gravar_csv(
            output,
            dados,
            url=url,
            source_id=source_id,
            dataset_id=dataset_id,
            producer=producer,
            arquivo=arquivo,
        )
        if progress is not None:
            progress(len(dados), len(dados))
        return output


def data_do_carimbo(arquivo: Arquivo) -> dt.date:
    """O dia (UTC) do carimbo ``@AAAAMMDD`` de um arquivo da grade."""
    return arquivo.data_utc.date()
