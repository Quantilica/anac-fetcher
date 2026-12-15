"""Regeração idêntica: cópia nova com os mesmos bytes da versão vigente é descartada.

A ANAC regera os ``hist`` todo dia (``Last-Modified`` novo, mesmo conteúdo). Dados
sintéticos; o download é simulado, sem rede.
"""

from __future__ import annotations

import dataclasses
import datetime as dt
import json
from pathlib import Path

import pytest
from quantilica.core.manifests import (
    DownloadManifest,
    SourceMetadata,
    read_manifest_sidecar,
    write_manifest_sidecar,
)

from anac_fetcher import regen
from anac_fetcher.regen import (
    REGENERATED_REASON,
    REVERIFIED_KEYS,
    current_version,
    discard_identical,
    fetched_since,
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
    fetched_at: str | None = None,
    etag: str | None = None,
    com_dado: bool = True,
    com_sidecar: bool = True,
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
            fetched_at=fetched_at or f"{dia}T03:00:00+00:00",
            source_meta=SourceMetadata(
                etag=etag, last_modified=f"{dia}T02:00:00+00:00"
            ),
        )
        write_manifest_sidecar(path, manifest)
    return path


def test_sha_identico_descarta_a_nova_e_grava_a_reverificacao(tmp_path):
    vigente = _versao(tmp_path, "20261214", etag='"v1"')
    nova = _versao(tmp_path, "20261215", etag='"v2"')
    assert discard_identical(nova) == vigente
    assert not nova.exists()
    assert not Path(f"{nova}.manifest.json").exists()
    assert vigente.read_bytes() == CONTEUDO
    manifest = read_manifest_sidecar(vigente)
    assert manifest is not None
    # o sha e o tamanho da vigente não mudam
    assert (
        manifest.sha256
        == DownloadManifest.from_content(
            source_id="a", dataset_id="b", url="u", content=CONTEUDO
        ).sha256
    )
    assert manifest.size_bytes == len(CONTEUDO)
    assert set(REVERIFIED_KEYS) <= set(manifest.metadata)
    assert manifest.metadata["reverified_stamp"] == "20261215"
    assert manifest.metadata["reverified_etag"] == '"v2"'
    assert manifest.metadata["reverified_last_modified"].startswith("2026-12-15")
    assert manifest.metadata["reverified_at"].startswith("2026-12-15")
    # o resto da proveniência da vigente fica
    assert manifest.source_meta is not None and manifest.source_meta.etag == '"v1"'


def test_sha_diferente_grava_versao_nova(tmp_path):
    vigente = _versao(tmp_path, "20261214")
    nova = _versao(tmp_path, "20261215", OUTRO)
    assert discard_identical(nova) is None
    assert nova.read_bytes() == OUTRO
    assert Path(f"{nova}.manifest.json").exists()
    antes = read_manifest_sidecar(vigente)
    assert antes is not None and not (set(REVERIFIED_KEYS) & set(antes.metadata))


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


def test_compara_so_com_a_vigente_e_nao_com_versao_antiga(tmp_path):
    # A -> B -> A: a nova (A) difere da vigente (B); a antiga igual não conta
    _versao(tmp_path, "20261101", CONTEUDO)
    vigente = _versao(tmp_path, "20261110", OUTRO)
    nova = _versao(tmp_path, "20261115", CONTEUDO)
    assert current_version(nova) == vigente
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


def test_sidecar_sozinho_nao_e_versao_vigente(tmp_path):
    _versao(tmp_path, "20261110", com_dado=False)
    nova = _versao(tmp_path, "20261115")
    assert current_version(nova) is None
    assert discard_identical(nova) is None
    assert nova.exists()


def test_vigente_sem_sidecar_compara_pelo_arquivo(tmp_path):
    vigente = _versao(tmp_path, "20261110", com_sidecar=False)
    nova = _versao(tmp_path, "20261115")
    assert discard_identical(nova) == vigente
    assert not nova.exists()
    assert not Path(f"{vigente}.manifest.json").exists()  # nada criado do nada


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


def test_fetched_since(tmp_path):
    antes = dt.datetime(2026, 12, 15, 3, 0, 0, tzinfo=dt.UTC)
    novo = _versao(tmp_path, "20261215", fetched_at="2026-12-15T03:00:00.250000+00:00")
    velho = _versao(tmp_path, "20261214", fetched_at="2026-12-14T03:00:00+00:00")
    sem = _versao(tmp_path, "20261213", com_sidecar=False)
    assert fetched_since(novo, antes)  # a mesma hora, com a fração do relógio
    assert not fetched_since(velho, antes)
    assert not fetched_since(sem, antes)


# --- no host: download_entry/download_skip_reason e o resumo do sync ---------------

sdk = pytest.importorskip("quantilica.cli.sdk")

from anac_fetcher.catalog import list_datasets  # noqa: E402
from anac_fetcher.plugin import fetcher  # noqa: E402


def _entry() -> dict:
    return next(e for e in list_datasets("rab") if e["id"] == "rab-hist-2024-09-csv")


def _simula_download(monkeypatch, conteudo: bytes, lm: dt.date):
    """Troca a rede: o ``HEAD`` devolve ``lm`` e o download grava ``conteudo``."""
    monkeypatch.setattr(fetcher, "_safe_head_date", lambda url: lm)

    def baixa(url, output, **kwargs):
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(conteudo)
        manifest = DownloadManifest.from_content(
            source_id="anac", dataset_id="rab", url=url, content=conteudo
        )
        write_manifest_sidecar(output, manifest)
        return output

    monkeypatch.setattr(fetcher, "_download_file", baixa)


def _sync(entry: dict, raiz: Path):
    _, total, errors = fetcher.download_datasets([entry], raiz, workers=1)
    stats = fetcher.last_download_stats
    assert stats is not None and total == 1 and not errors
    return stats


def test_sync_identico_conta_como_pulado_e_nao_deixa_versao(tmp_path, monkeypatch):
    entry = _entry()
    _simula_download(monkeypatch, CONTEUDO, dt.date(2026, 12, 14))
    primeira = _sync(entry, tmp_path)
    assert primeira.skipped_items == []
    pasta = next(tmp_path.iterdir())
    assert len(list(pasta.glob("*.csv"))) == 1

    _simula_download(monkeypatch, CONTEUDO, dt.date(2026, 12, 15))
    segunda = _sync(entry, tmp_path)
    assert segunda.skipped_items == [(entry["id"], REGENERATED_REASON)]
    assert [p.name for p in pasta.glob("*.csv")] == [
        p.name for p in pasta.glob("*@20261214.csv")
    ]
    assert not list(pasta.glob("*@20261215*"))  # nem dado nem sidecar
    vigente = next(pasta.glob("*@20261214.csv"))
    meta = read_manifest_sidecar(vigente).metadata  # type: ignore[union-attr]
    assert meta["reverified_stamp"] == "20261215"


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


def test_versao_que_o_host_achou_em_dia_nunca_e_descartada(tmp_path, monkeypatch):
    # duas versões idênticas já em disco (acervo antigo) e o host devolve a mais
    # nova sem baixar: o hook não toca no que este download não gravou
    entry = _entry()
    pasta = tmp_path / "registro-aeronautico-brasileiro"
    pasta.mkdir()
    _versao(pasta, "20261110", nome="rab-hist-csv_2024-09")
    nova = _versao(pasta, "20261114", nome="rab-hist-csv_2024-09")
    dia = dt.date(2026, 12, 15)
    monkeypatch.setattr(fetcher, "_safe_head_date", lambda url: dia)
    monkeypatch.setattr(fetcher, "_download_file", lambda url, output, **kw: nova)
    saved = fetcher.download_entry(entry, tmp_path)
    assert fetcher.download_skip_reason(entry, saved) is None
    assert nova.exists()


def test_reverificacao_e_json_valido(tmp_path):
    _versao(tmp_path, "20261110")
    nova = _versao(tmp_path, "20261115")
    vigente = discard_identical(nova)
    assert vigente is not None
    payload = json.loads(Path(f"{vigente}.manifest.json").read_text())
    assert payload["metadata"]["reverified_stamp"] == "20261115"
    assert regen.REGENERATED_REASON == "regenerated-identical"
