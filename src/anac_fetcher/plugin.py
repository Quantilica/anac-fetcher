"""Typer plugin for quantilica-cli integration."""

from __future__ import annotations

import datetime as dt
import inspect
import logging
import os
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any, cast

import typer
from quantilica.cli.sdk import (
    PENDING_PUBLICATION_REASON,
    CheckPlan,
    CheckPlanItem,
    FetcherApp,
    default_client,
    make_resolve_groups,
)
from quantilica.cli.ui import get_console
from quantilica.core.http import HostPolicy, HttpClient
from quantilica.core.manifests import manifest_sidecar_path
from quantilica.core.registry import FetcherInfo
from quantilica.core.sync import FreshnessPolicy

from .catalog import (
    GROUP_ALIASES,
    GROUPS,
    DatasetEntry,
    expand_group,
    list_datasets,
    split_periodo,
)
from .pending import stale_pending_message
from .regen import (
    REGENERATED_REASON,
    discard_identical,
    is_discarded_regeneration,
)
from .storage import DataRepository
from .tarifas import FonteDataSAS, data_do_carimbo

console = get_console()
logger = logging.getLogger(__name__)


def _out(text: str) -> None:
    """Imprime texto literal no console Rich compartilhado (sem markup/quebra)."""
    console.print(text, markup=False, highlight=False, emoji=False, soft_wrap=True)


# Resolver canônico — make_resolve_groups espera alias -> lista de ids canônicos.
# O ``make_resolve_groups`` tipa os grupos como ``dict[str, dict[str, Any]]`` (dict é
# invariante), então o ``dict[str, GroupInfo]`` do catálogo precisa do ``cast``.
_GROUPS_ANY = cast("dict[str, dict[str, Any]]", GROUPS)
_ALIASES_ANY = cast(
    "dict[str, list[str]]",
    {
        **{a: [c] for a, c in GROUP_ALIASES.items()},
        # Apelidos de tema: os dois grupos das tarifas de passagem, as duas tabelas
        # dos microdados e tudo o que vem do portal DataSAS.
        "tarifas": expand_group("tarifas"),
        "microdados": expand_group("microdados"),
        "datasas": expand_group("datasas"),
    },
)
resolve_groups = make_resolve_groups(_GROUPS_ANY, _ALIASES_ANY)


#: Variável de ambiente que põe os grupos do portal DataSAS na execução padrão.
DATASAS_PADRAO_ENV = "ANAC_DATASAS_PADRAO"


def _datasas_no_padrao() -> bool:
    return os.environ.get(DATASAS_PADRAO_ENV, "").strip().lower() in {
        "1",
        "true",
        "sim",
        "yes",
    }


def resolve_groups_com_periodo(keys: Iterable[str] | None) -> list[str]:
    """Como ``resolve_groups``, com ``grupo@AAAA``, ``@AAAA-MM`` e ``@AAAA-MM-DD``.

    É a carga em fatias dos conjuntos grandes (um arquivo por dia ou por mês):
    ``sync registro-servicos-aereos-frequencias@2024 --dry-run`` lista só as
    entradas de 2024, e o ``check`` e o ``sync`` seguem a mesma seleção. O apelido
    de grupo também vale (``microdados@2019``). O resultado leva o período
    (``grupo@2019``), que ``list_datasets`` filtra.

    **Execução padrão** (sem grupos): os grupos do portal DataSAS (tarifas, resumo
    anual, microdados e voos em frequências) ficam de fora, porque a carga inicial
    deles é de milhares de arquivos e se faz por grupo e por período. Entram com
    ``ANAC_DATASAS_PADRAO=1`` no ambiente. Grupo, apelido (``datasas``,
    ``tarifas``) e período explícitos valem sempre, sem depender da variável.

    Raises:
        ValueError: Grupo desconhecido ou período que não é uma data válida em
            um desses formatos.
    """
    chaves = None if keys is None else list(keys)
    if not chaves:
        todos = resolve_groups(None)
        if _datasas_no_padrao():
            return todos
        portal = set(expand_group("datasas"))
        return [g for g in todos if g not in portal]
    resolvidos: list[str] = []
    for key in chaves:
        grupo, periodo = split_periodo(key)
        for canon in resolve_groups([grupo]):
            item = canon if periodo is None else f"{canon}@{periodo}"
            if item not in resolvidos:
                resolvidos.append(item)
    return resolvidos


def path_builder(
    output_dir: Path, entry: dict[str, Any], last_modified: dt.date | None
) -> Path:
    """Build the local storage path for a dataset entry.

    Args:
        output_dir: The base output directory for downloaded files.
        entry: The dataset entry metadata dict.
        last_modified: Optional date representing when the remote file was
            last modified.

    Returns:
        The absolute Path where the file should be saved.
    """
    return DataRepository(output_dir).path_for_entry(
        cast("DatasetEntry", entry), last_modified=last_modified
    )


def _resolve_groups(groups: list[str] | None) -> list[str]:
    """Resolve nomes de grupo/aliases para ids canônicos; None → todos.

    Delega ao ``make_resolve_groups`` canônico do ``quantilica.cli.sdk``.

    Args:
        groups (list[str] | None): Nomes ou aliases de grupo informados na CLI.

    Returns:
        list[str]: Ids canônicos dos grupos.

    Raises:
        typer.BadParameter: Se um grupo não for reconhecido.
    """
    try:
        return resolve_groups(groups)
    except ValueError as exc:
        raise typer.BadParameter(str(exc)) from None


class AnacFetcherApp(FetcherApp):
    """``FetcherApp`` com dois acréscimos ao fluxo padrão.

    - **Período pendente há meses:** as entradas ``pending_publication`` não dão erro
      no 404, então um nome que a ANAC mudou ficaria "pendente" para sempre. Um
      WARNING por execução (``sync`` e ``check``, inclusive no modo de plano) diz
      desde quando não há publicação; o código de saída não muda.
    - **Tarifas do DataSAS:** as entradas de endereço sintético (grupos
      ``tarifas-aereas-*``) não têm GET por arquivo; o frescor vem da data da grade do
      portal e o CSV é extraído do ZIP que o portal entrega (ver
      :mod:`anac_fetcher.tarifas`).
    - **Regeração idêntica** (``download_skip_reason``): a ANAC regera os arquivos
      ``hist`` todo dia com ``Last-Modified`` novo e o mesmo conteúdo. Depois de
      cada download de um nome que ainda não existia, se o ``sha256`` da cópia nova
      é igual ao da versão vigente do mesmo recurso, o dado novo é descartado (o
      sidecar fica, marcado), a vigente não é tocada e a entrada conta como
      pulada, não como baixada (ver :mod:`anac_fetcher.regen`).
    """

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._recem_baixados: set[Path] = set()
        self._pulados: dict[Path, str] = {}
        self._fonte = FonteDataSAS()

    def _head_date_with(self, client: Any, url: str, policy: Any) -> dt.date | None:
        """Data do arquivo: pelo ``Last-Modified``, ou pela grade nas tarifas."""
        if self._fonte.endereco(url) is not None:
            return data_do_carimbo(self._fonte.arquivo(url))
        return super()._head_date_with(client, url, policy)

    def check_entry(self, entry: dict[str, Any], output_dir: Path) -> CheckPlanItem:
        """Veredito de frescor; nas tarifas, pela data da grade em vez de HEAD."""
        if self._fonte.endereco(str(entry.get("url", ""))) is not None:
            return self._fonte.checar(entry, output_dir, self.path_builder)
        return super().check_entry(entry, output_dir)

    def _download_file(self, url: str, output: Path, *args: Any, **kwargs: Any) -> Path:
        """Baixa e guarda a cópia de um nome que não existia antes do download.

        Só essa cópia é candidata ao descarte: um re-download no mesmo nome de uma
        versão que já existe (``--force``, cópia local truncada) nunca é descartado;
        o nome de uma cópia já descartada (só o sidecar marcado) conta como novo.
        Os argumentos que o ``_download_file`` do host não conhece (host mais
        antigo) são retirados, porque a assinatura com ``**kwargs`` faz o host
        repassar todos.
        """
        # Nome novo: nem dado nem sidecar. Um sidecar de cópia já descartada (sem
        # dado) também vale: não há dado a sobrescrever, e um download forçado ali
        # (o plano reclassifica a repetição do mesmo dia) tem de ser descartado de
        # novo, senão ficaria uma cópia idêntica, sem a marca, para sempre.
        novo = not output.exists() and (
            not manifest_sidecar_path(output).exists()
            or is_discarded_regeneration(output)
        )
        gravado_agora = False
        if self._fonte.endereco(url) is not None:
            progress = args[0] if args else kwargs.get("progress")
            resultado = self._fonte.baixar(
                url,
                output,
                force=bool(kwargs.get("force")),
                source_id=self.source_id,
                dataset_id=str(kwargs.get("dataset_id") or output.parent.name),
                producer=self.name,
                progress=progress,
            )
            saved = resultado.path
            if resultado.pulado is not None:
                self._pulados[saved] = resultado.pulado
            # O que o DataSAS grava é sempre um nome novo (nunca sobrescreve): o do
            # dia, ou o do mesmo dia com a hora da grade.
            gravado_agora = novo = resultado.gravado
        else:
            parent = super()._download_file
            params = inspect.signature(parent).parameters
            if not any(
                p.kind == inspect.Parameter.VAR_KEYWORD for p in params.values()
            ):
                kwargs = {k: v for k, v in kwargs.items() if k in params}
            saved = parent(url, output, *args, **kwargs)
        if novo and saved.exists() and (saved == output or gravado_agora):
            self._recem_baixados.add(saved)
        return saved

    def download_skip_reason(self, entry: dict[str, Any], path: Path) -> str | None:
        """Motivo de a entrada não contar como baixada: cópia idêntica à vigente.

        Só a cópia gravada por este download é comparada; uma versão que o host
        achou em dia nunca é descartada aqui. Um dado já descartado antes (só o
        sidecar ficou) conta como pulado pelo mesmo motivo.
        """
        if path in self._pulados:
            return self._pulados.pop(path)
        if path in self._recem_baixados:
            self._recem_baixados.discard(path)
            if discard_identical(path) is not None:
                return REGENERATED_REASON
            return None
        if is_discarded_regeneration(path):
            return REGENERATED_REASON
        return None

    def download_datasets(
        self,
        entries: list[dict[str, Any]],
        output_dir: Path,
        workers: int = 4,
        *,
        force: bool = False,
    ) -> tuple[int, int, list[tuple[str, str]]]:
        """Baixa e avisa dos períodos pendentes que deram 404."""
        try:
            if force:
                result = super().download_datasets(
                    entries, output_dir, workers=workers, force=True
                )
            else:
                result = super().download_datasets(entries, output_dir, workers=workers)
        finally:
            self._fonte.fechar()
        stats = self.last_download_stats
        skipped = (
            {
                eid
                for eid, why in stats.skipped_items
                if why == PENDING_PUBLICATION_REASON
            }
            if stats is not None
            else set()
        )
        self._warn_stale([e for e in entries if str(e.get("id")) in skipped])
        return result

    def check_datasets(
        self, entries: list[dict[str, Any]], output_dir: Path, workers: int = 4
    ) -> CheckPlan:
        """Verifica o frescor e avisa dos períodos pendentes que deram 404."""
        try:
            plan = super().check_datasets(entries, output_dir, workers=workers)
        finally:
            self._fonte.fechar()
        self._warn_stale(
            [
                dict(item.entry or {})
                for item in plan.items
                if item.reason == PENDING_PUBLICATION_REASON
            ]
        )
        return plan

    @staticmethod
    def _warn_stale(pending_404: list[dict[str, Any]]) -> None:
        message = stale_pending_message(pending_404)
        if message is not None:
            logger.warning("%s", message)


ANAC_HOST = "sistemas.anac.gov.br"

#: Cortesia com o host dos dados abertos: poucas conexões, ritmo moderado e
#: pausa do host inteiro num 429.
ANAC_HOST_POLICY = HostPolicy(
    min_interval=0.2,
    max_concurrency=2,
    backoff_base=2.0,
)


def _anac_client() -> HttpClient:
    """Cliente padrão do SDK (env, WAF headers, pooling) com a política do host."""
    client = default_client()
    client.host_policies[ANAC_HOST] = ANAC_HOST_POLICY
    return client


def _build_fetcher() -> AnacFetcherApp:
    """Monta o app; um host antigo demais vira uma mensagem clara.

    O plugin pede ``quantilica-cli`` >= 0.33.0: o gancho ``download_skip_reason``
    (0.33.0) faz valer o descarte de cópia regerada e o ``plan-outdated`` das
    tarifas, e a 0.33.0 já inclui o que o plugin usa e veio antes (``_plan_head_dates``
    e ``LISTING_ERROR_REASON``, 0.31.0; ``probe_*``, 0.30.2). O fetcher não declara o
    host como dependência (ele é quem carrega o plugin), então um host antigo só
    aparece aqui.
    """
    if not hasattr(FetcherApp, "download_skip_reason"):
        raise ImportError(
            "anac-fetcher requer quantilica-cli >= 0.33.0 (gancho "
            "download_skip_reason do FetcherApp); atualize o host"
        )
    try:
        return AnacFetcherApp(
            name="anac-fetcher",
            help="Dados da ANAC (Agência Nacional de Aviação Civil).",
            info=FetcherInfo(
                id="anac",
                nome="ANAC - Dados Abertos",
                orgao="Agência Nacional de Aviação Civil (ANAC)",
                licenca=(
                    "Sem licença declarada; dados públicos pela Lei 12.527/2011 (LAI) "
                    "e Decreto 8.777/2016"
                ),
                homepage="https://www.gov.br/anac/",
                cadencia="daily",
                dominio="transporte",
            ),
            groups_dict=_GROUPS_ANY,
            aliases_dict=_ALIASES_ANY,
            list_datasets=cast("Callable[[str], list[dict[str, Any]]]", list_datasets),
            path_builder=path_builder,
            default_output=Path("/data/anac"),
            freshness_policy=FreshnessPolicy.HEAD_FALLBACK_GET,
            client=_anac_client(),
            probe_timeout=15.0,
            probe_attempts=2,
            probe_retry_delay=1.0,
            probe_fail_fast_on_connect=True,
        )
    except TypeError as exc:
        if "probe_" in str(exc) and "unexpected keyword" in str(exc):
            raise ImportError(
                "anac-fetcher requer quantilica-cli >= 0.33.0 (opções probe_* do "
                f"FetcherApp); atualize o host ({exc})"
            ) from exc
        raise


fetcher = _build_fetcher()
fetcher.resolve_groups = resolve_groups_com_periodo


def convert(
    input_dir: Path,
    lake_dir: Path,
    *,
    dataset: list[str] | None = None,
    force: bool = False,
) -> Any:
    """Converte arquivos brutos da ANAC para o lake Hive (Parquet)."""
    try:
        from anac_fetcher import lake
    except ImportError as exc:
        raise ImportError(
            "Conversão para o lake requer o extra 'analysis'. "
            "Instale com: quantilica install anac --extra analysis"
        ) from exc

    return lake.converter.convert(input_dir, lake_dir, datasets=dataset, force=force)


def discover_cmd(
    as_json: bool = typer.Option(False, "--json", help="Saída em JSON"),
    fail_on_change: bool = typer.Option(
        False, "--fail-on-change", help="Sai com código 1 se houver novidade"
    ),
) -> None:
    """Detecta meses de movimentação publicados que o catálogo não coleta."""
    import json

    from .discover import discover

    report = discover()
    if as_json:
        _out(json.dumps(report.to_dict(), ensure_ascii=False, indent=2))
    else:
        _out(f"Catálogo vai até {report.last_published_catalog}.")
        for month in report.new_months:
            _out(f"NOVO     movimentacao-{month}")
        for name in report.unclassified:
            _out(f"NOME NÃO CLASSIFICADO     {name}")
        if report.ahead_of_confirmed:
            _out(
                "Já coletados como pendentes (suba LAST_PUBLISHED): "
                + ", ".join(report.ahead_of_confirmed)
            )
        if not report.has_changes:
            _out("Sem novidades em relação ao catálogo.")
    if fail_on_change and report.has_changes:
        raise typer.Exit(1)


fetcher.attach_command(discover_cmd, name="discover")
fetcher.command_convert(convert)
fetcher.command_pipeline(convert)

app = fetcher.app
