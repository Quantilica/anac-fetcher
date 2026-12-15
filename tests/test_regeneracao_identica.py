"""Regeração idêntica: cópia nova com os mesmos bytes da versão vigente é descartada.

A ANAC regera os ``hist`` todo dia (``Last-Modified`` novo, mesmo conteúdo). O dado
novo é apagado e o sidecar dele fica, sem o dado, marcado; a versão vigente nunca é
tocada. Dados sintéticos; o download é simulado, sem rede.
"""

from __future__ import annotations

import dataclasses
import datetime as dt
from pathlib import Path

import pytest
from quantilica.core.manifests import (
    DownloadManifest,
    SourceMetadata,
    manifest_sidecar_path,
    read_manifest_sidecar,
    write_manifest_sidecar,
)

from anac_fetcher.regen import (
    REGENERATED_REASON,
    REGENERATION_KEY,
    SAME_CONTENT_KEY,
    current_version,
    discard_identical,
    is_discarded_regeneration,
)

CONTEUDO = b"MARCA;UF\nPPAAN;PR\nPTABC;SP\n"
OUTRO = b"MARCA;UF\nPPAAN;PR\nPTABC;RJ\n"
RES = "rab-hist-csv_2024-09"


def _versao(
    pasta: Path,
    carimbo: str,
    conteudo: bytes = CONTEUDO,
    *,
    nome: str = RES,
    ext: str = "csv",
    etag: str | None = None,
    com_dado: bool = True,
    com_sidecar: bool = True,
    metadata: dict | None = None,
) -> Path:
    path = pasta / f"{nome}@{carimbo}.{ext}"
    if com_dado:
        path.write_bytes(conteudo)
    if com_sidecar:
        dia = f"{carimbo[:4]}-{carimbo[4:6]}-{carimbo[6:8]}"
        manifest = DownloadManifest.from_content(
            source_id="anac", dataset_id="x", url="https://x/y.csv", content=conteudo
        )
        manifest = dataclasses.replace(
            manifest,
            fetched_at=f"{dia}T03:00:00+00:00",
            source_meta=SourceMetadata(
                etag=etag, last_modified=f"{dia}T02:00:00+00:00"
            ),
            metadata=metadata or {},
        )
        write_manifest_sidecar(path, manifest)
    return path


def _estado(path: Path) -> tuple[bytes | None, bytes | None, int | None]:
    """Dado, sidecar e mtime do sidecar: o que "não tocar" tem de preservar."""
    sidecar = manifest_sidecar_path(path)
    return (
        path.read_bytes() if path.exists() else None,
        sidecar.read_bytes() if sidecar.exists() else None,
        sidecar.stat().st_mtime_ns if sidecar.exists() else None,
    )


def test_sha_identico_apaga_so_o_dado_e_marca_o_sidecar_novo(tmp_path):
    vigente = _versao(tmp_path, "20261214", etag='"v1"')
    nova = _versao(tmp_path, "20261215", etag='"v2"')
    antes = _estado(vigente)
    assert discard_identical(nova) == vigente
    assert not nova.exists()
    assert _estado(vigente) == antes  # vigente: dado, sidecar e mtime intactos
    manifest = read_manifest_sidecar(nova)
    assert manifest is not None
    assert manifest.metadata[REGENERATION_KEY] == "skipped"
    assert manifest.metadata[SAME_CONTENT_KEY] == vigente.name
    # o sidecar novo guarda o que a fonte disse (o ETag) e o hash dos bytes
    assert manifest.source_meta is not None and manifest.source_meta.etag == '"v2"'
    assert manifest.sha256 == read_manifest_sidecar(vigente).sha256  # type: ignore[union-attr]
    assert is_discarded_regeneration(nova)
    assert not is_discarded_regeneration(vigente)


def test_cadeia_de_descartes_aponta_para_o_arquivo_com_dado(tmp_path):
    vigente = _versao(tmp_path, "20261214")
    d15 = _versao(tmp_path, "20261215")
    assert discard_identical(d15) == vigente
    d16 = _versao(tmp_path, "20261216")
    # a vigente agora é o sidecar sozinho de 15; o apontamento segue até o dado
    assert current_version(d16) == d15
    assert discard_identical(d16) == vigente
    meta = read_manifest_sidecar(d16).metadata  # type: ignore[union-attr]
    assert meta[SAME_CONTENT_KEY] == vigente.name
    assert not d16.exists()


def test_sha_diferente_grava_versao_nova(tmp_path):
    vigente = _versao(tmp_path, "20261214")
    nova = _versao(tmp_path, "20261215", OUTRO)
    antes = _estado(vigente)
    assert discard_identical(nova) is None
    assert nova.read_bytes() == OUTRO
    assert REGENERATION_KEY not in read_manifest_sidecar(nova).metadata  # type: ignore[union-attr]
    assert _estado(vigente) == antes


def test_sem_versao_vigente_e_normal(tmp_path):
    nova = _versao(tmp_path, "20261215")
    assert discard_identical(nova) is None
    assert nova.exists()


def test_mesmo_tamanho_e_conteudo_diferente_nao_descarta(tmp_path):
    outro = CONTEUDO.replace(b"SP", b"RJ")
    assert len(outro) == len(CONTEUDO)
    _versao(tmp_path, "20261214")
    nova = _versao(tmp_path, "20261215", outro)
    assert discard_identical(nova) is None
    assert nova.exists()


def test_a_b_a_com_b_com_dado_nao_descarta_o_a_novo(tmp_path):
    _versao(tmp_path, "20261101", CONTEUDO)
    vigente = _versao(tmp_path, "20261110", OUTRO)
    nova = _versao(tmp_path, "20261115", CONTEUDO)
    assert current_version(nova) == vigente
    assert discard_identical(nova) is None
    assert nova.exists()


def test_a_b_a_com_b_so_sidecar_nao_descarta_o_a_novo(tmp_path):
    _versao(tmp_path, "20261101", CONTEUDO)
    b = _versao(tmp_path, "20261110", OUTRO, com_dado=False)
    nova = _versao(tmp_path, "20261115", CONTEUDO)
    assert current_version(nova) == b  # o sidecar sozinho conta como versão
    assert discard_identical(nova) is None
    assert nova.read_bytes() == CONTEUDO


def test_vigente_so_sidecar_com_mesmo_sha_descarta(tmp_path):
    vigente = _versao(tmp_path, "20261110", com_dado=False)
    nova = _versao(tmp_path, "20261115")
    assert discard_identical(nova) == vigente
    assert not nova.exists()
    assert read_manifest_sidecar(nova).metadata[SAME_CONTENT_KEY] == vigente.name  # type: ignore[union-attr]


def test_vigente_so_sidecar_sem_sha_nao_descarta(tmp_path):
    vigente = _versao(tmp_path, "20261110", com_dado=False)
    sidecar = manifest_sidecar_path(vigente)
    manifest = read_manifest_sidecar(vigente)
    assert manifest is not None
    write_manifest_sidecar(vigente, dataclasses.replace(manifest, sha256=""))
    nova = _versao(tmp_path, "20261115")
    assert sidecar.exists()
    assert discard_identical(nova) is None
    assert nova.exists()


def test_vigente_so_sidecar_com_tamanho_diferente_nao_descarta(tmp_path):
    vigente = _versao(tmp_path, "20261110", com_dado=False)
    manifest = read_manifest_sidecar(vigente)
    assert manifest is not None
    write_manifest_sidecar(vigente, dataclasses.replace(manifest, size_bytes=1))
    nova = _versao(tmp_path, "20261115")
    assert discard_identical(nova) is None
    assert nova.exists()


def test_vigente_e_a_de_maior_carimbo(tmp_path):
    _versao(tmp_path, "20261101", OUTRO)
    vigente = _versao(tmp_path, "20261110")
    nova = _versao(tmp_path, "20261115")
    assert discard_identical(nova) == vigente


def test_outro_recurso_ou_outra_extensao_nao_e_versao(tmp_path):
    _versao(tmp_path, "20261110", nome="rab-hist-csv_2024-10")
    _versao(tmp_path, "20261110", ext="json")
    nova = _versao(tmp_path, "20261115")
    assert current_version(nova) is None
    assert discard_identical(nova) is None
    assert nova.exists()


def test_vigente_sem_sidecar_compara_pelo_arquivo(tmp_path):
    vigente = _versao(tmp_path, "20261110", com_sidecar=False)
    nova = _versao(tmp_path, "20261115")
    assert discard_identical(nova) == vigente
    assert not manifest_sidecar_path(vigente).exists()  # nada criado do nada


def test_sidecar_da_vigente_com_sha_velho_nao_engana(tmp_path):
    # o sidecar diz CONTEUDO, mas o arquivo tem outro tamanho: calcula do arquivo
    vigente = _versao(tmp_path, "20261110")
    vigente.write_bytes(OUTRO + b"x")
    nova = _versao(tmp_path, "20261115")
    assert discard_identical(nova) is None
    assert nova.exists()


def test_arquivo_sem_carimbo_e_a_versao_mais_antiga(tmp_path):
    legado = tmp_path / f"{RES}.csv"
    legado.write_bytes(CONTEUDO)
    nova = _versao(tmp_path, "20261115")
    assert current_version(nova) == legado
    assert discard_identical(nova) == legado
    assert not nova.exists()


def test_nada_alem_da_igualdade_de_bytes(tmp_path):
    # mesmo dado, fim de linha diferente: são bytes diferentes, versão nova
    _versao(tmp_path, "20261110", CONTEUDO)
    nova = _versao(tmp_path, "20261115", CONTEUDO.replace(b"\n", b"\r\n"))
    assert discard_identical(nova) is None


def test_sem_sidecar_novo_nao_descarta(tmp_path):
    _versao(tmp_path, "20261110")
    nova = _versao(tmp_path, "20261115", com_sidecar=False)
    assert discard_identical(nova) is None
    assert nova.exists()


def test_sidecar_sem_dado_nao_atrapalha_a_selecao_do_lake(tmp_path):
    from anac_fetcher.lake import pick_one_format, raw_files

    vigente = _versao(tmp_path, "20261214")
    nova = _versao(tmp_path, "20261215")
    discard_identical(nova)
    assert manifest_sidecar_path(nova).exists() and not nova.exists()
    assert raw_files(tmp_path) == [vigente]
    assert pick_one_format(raw_files(tmp_path)) == [vigente]


# --- no host: _download_file/download_skip_reason e o resumo do sync ---------------

sdk = pytest.importorskip("quantilica.cli.sdk")

from anac_fetcher.catalog import list_datasets  # noqa: E402
from anac_fetcher.plugin import fetcher  # noqa: E402


def _entry() -> dict:
    return next(e for e in list_datasets("rab") if e["id"] == "rab-hist-2024-09-csv")


def _grava(output: Path, conteudo: bytes) -> Path:
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(conteudo)
    manifest = DownloadManifest.from_content(
        source_id="anac", dataset_id="rab", url="https://x/y.csv", content=conteudo
    )
    write_manifest_sidecar(output, manifest)
    return output


def _simula_download(monkeypatch, conteudo: bytes, lm: dt.date):
    """Troca a rede: o ``HEAD`` devolve ``lm`` e o download do host grava ``conteudo``.

    Substitui o ``_download_file`` do host (a classe-base); o do plugin, que marca a
    cópia nova, continua valendo por cima.
    """
    monkeypatch.setattr(fetcher, "_safe_head_date", lambda url: lm)

    def baixa(self, url, output, **kwargs):
        return _grava(output, conteudo)

    monkeypatch.setattr(sdk.FetcherApp, "_download_file", baixa)


def _sync(entry: dict, raiz: Path):
    _, total, errors = fetcher.download_datasets([entry], raiz, workers=1)
    stats = fetcher.last_download_stats
    assert stats is not None and total == 1 and not errors
    return stats


def _sync_forcado(entry: dict, raiz: Path):
    _, total, errors = fetcher.download_datasets([entry], raiz, workers=1, force=True)
    stats = fetcher.last_download_stats
    assert stats is not None and total == 1 and not errors
    return stats


def test_sync_identico_conta_como_pulado_e_deixa_so_o_sidecar(tmp_path, monkeypatch):
    entry = _entry()
    _simula_download(monkeypatch, CONTEUDO, dt.date(2026, 12, 14))
    primeira = _sync(entry, tmp_path)
    assert primeira.skipped_items == []
    pasta = next(tmp_path.iterdir())
    vigente = next(pasta.glob("*@20261214.csv"))
    antes = _estado(vigente)

    _simula_download(monkeypatch, CONTEUDO, dt.date(2026, 12, 15))
    segunda = _sync(entry, tmp_path)
    assert segunda.skipped_items == [(entry["id"], REGENERATED_REASON)]
    assert [p.name for p in pasta.glob("*.csv")] == [vigente.name]
    sidecar_novo = next(pasta.glob("*@20261215.csv.manifest.json"))
    assert sidecar_novo.exists()
    assert _estado(vigente) == antes
    meta = read_manifest_sidecar(Path(str(sidecar_novo)[: -len(".manifest.json")]))
    assert meta is not None and meta.metadata[SAME_CONTENT_KEY] == vigente.name


def test_repeticao_no_mesmo_dia_ve_o_sidecar_e_conta_como_pulado(tmp_path, monkeypatch):
    entry = _entry()
    _simula_download(monkeypatch, CONTEUDO, dt.date(2026, 12, 14))
    _sync(entry, tmp_path)
    _simula_download(monkeypatch, CONTEUDO, dt.date(2026, 12, 15))
    _sync(entry, tmp_path)
    pasta = next(tmp_path.iterdir())
    novo = next(pasta.glob("*@20261215.csv.manifest.json"))
    dado_novo = Path(str(novo)[: -len(".manifest.json")])
    # o host achou o sidecar em dia: devolve o caminho sem dado e sem baixar
    assert not dado_novo.exists()
    assert fetcher.download_skip_reason(entry, dado_novo) == REGENERATED_REASON


def test_sync_diferente_grava_a_versao_nova(tmp_path, monkeypatch):
    entry = _entry()
    _simula_download(monkeypatch, CONTEUDO, dt.date(2026, 12, 14))
    _sync(entry, tmp_path)
    _simula_download(monkeypatch, OUTRO, dt.date(2026, 12, 15))
    stats = _sync(entry, tmp_path)
    assert stats.skipped_items == []
    pasta = next(tmp_path.iterdir())
    assert sorted(p.name[-13:] for p in pasta.glob("*.csv")) == [
        "@20261214.csv",
        "@20261215.csv",
    ]


def test_sync_sem_versao_vigente_e_normal(tmp_path, monkeypatch):
    _simula_download(monkeypatch, CONTEUDO, dt.date(2026, 12, 15))
    stats = _sync(_entry(), tmp_path)
    assert stats.skipped_items == []
    assert len(list(next(tmp_path.iterdir()).glob("*.csv"))) == 1


def test_sobrescrita_no_mesmo_nome_nunca_apaga_a_vigente(tmp_path, monkeypatch):
    # --force (ou cópia local truncada): o host regrava @D no lugar; há uma versão
    # antiga idêntica. Nada pode ser apagado: o nome já existia antes do download.
    entry = _entry()
    monkeypatch.setattr(fetcher, "_safe_head_date", lambda url: dt.date(2026, 12, 14))
    destino = {}

    def baixa(self, url, output, **kwargs):
        destino["output"] = output
        return _grava(output, CONTEUDO)

    monkeypatch.setattr(sdk.FetcherApp, "_download_file", baixa)
    # o nome do arquivo que o catálogo produz para a data do HEAD
    esperado = fetcher.path_builder(tmp_path, entry, dt.date(2026, 12, 14))
    antiga = esperado.with_name(esperado.name.replace("20261214", "20261110"))
    _grava(antiga, CONTEUDO)
    _grava(esperado, CONTEUDO)
    stats = _sync(entry, tmp_path)
    assert destino["output"] == esperado
    assert stats.skipped_items == []
    for arquivo in (esperado, antiga):
        assert arquivo.read_bytes() == CONTEUDO
        assert manifest_sidecar_path(arquivo).exists()


def test_so_o_sidecar_existente_tambem_conta_como_nome_existente(tmp_path, monkeypatch):
    entry = _entry()
    esperado = fetcher.path_builder(tmp_path, entry, dt.date(2026, 12, 14))
    _grava(esperado.with_name(esperado.name.replace("20261214", "20261110")), CONTEUDO)
    _grava(esperado, CONTEUDO)
    esperado.unlink()  # versão que só tem o sidecar (retenção)
    _simula_download(monkeypatch, CONTEUDO, dt.date(2026, 12, 14))
    stats = _sync(entry, tmp_path)
    assert stats.skipped_items == []
    assert esperado.exists()


def test_argumentos_que_o_host_antigo_nao_conhece_sao_retirados(tmp_path, monkeypatch):
    # o plugin declara **kwargs, então o host repassa tudo (dataset_id, ...); um
    # _download_file de host mais antigo, sem esses parâmetros, não pode quebrar
    entry = _entry()
    monkeypatch.setattr(fetcher, "_safe_head_date", lambda url: dt.date(2026, 12, 15))

    def baixa(self, url, output, progress=None, *, force=False):
        return _grava(output, CONTEUDO)

    monkeypatch.setattr(sdk.FetcherApp, "_download_file", baixa)
    stats = _sync(entry, tmp_path)
    assert stats.skipped_items == []
    assert len(list(next(tmp_path.iterdir()).glob("*.csv"))) == 1


def test_o_host_ve_o_sidecar_sem_dado_como_versao_vigente(tmp_path):
    # é o que faz a repetição no mesmo dia não rebaixar: o host acha a versão pelo
    # nome sem o carimbo, e o sidecar sozinho conta
    current = getattr(sdk, "_current_local_version", None)
    if current is None:
        pytest.skip("host sem _current_local_version")
    _versao(tmp_path, "20261214")
    nova = _versao(tmp_path, "20261215")
    discard_identical(nova)
    assert current(nova) == nova  # o dado não existe, o sidecar basta


def test_download_forcado_no_nome_de_copia_ja_descartada_e_descartado_de_novo(
    tmp_path, monkeypatch
):
    # o plano reclassifica a repetição do mesmo dia e manda baixar com --force no
    # nome cujo sidecar está marcado e sem dado: não há dado a sobrescrever
    entry = _entry()
    _simula_download(monkeypatch, CONTEUDO, dt.date(2026, 12, 14))
    _sync(entry, tmp_path)
    _simula_download(monkeypatch, CONTEUDO, dt.date(2026, 12, 15))
    _sync(entry, tmp_path)
    pasta = next(tmp_path.iterdir())
    vigente = next(pasta.glob("*@20261214.csv"))
    descartado = pasta / vigente.name.replace("20261214", "20261215")
    assert not descartado.exists() and is_discarded_regeneration(descartado)
    antes = _estado(vigente)

    stats = _sync_forcado(entry, tmp_path)
    assert stats.skipped_items == [(entry["id"], REGENERATED_REASON)]
    assert not descartado.exists()  # sem dado
    assert is_discarded_regeneration(descartado)  # sidecar marcado de novo
    assert _estado(vigente) == antes
    assert [p.name for p in pasta.glob("*.csv")] == [vigente.name]
