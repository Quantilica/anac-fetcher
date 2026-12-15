"""Regeração idêntica: a ANAC regera arquivos todo dia sem mudar nenhum byte.

Os arquivos ``hist`` do RAB, dos drones e da movimentação são regerados pela fonte
a cada noite, com ``Last-Modified`` e ``ETag`` novos e o mesmo conteúdo. O carimbo
do nome vem do ``Last-Modified``, então cada noite criava uma versão nova de bytes
idênticos aos da versão vigente (e o acervo guardava todas).

Depois de cada download, :func:`discard_identical` compara o ``sha256`` da cópia
nova com o da versão vigente do mesmo recurso (o mesmo nome sem o carimbo):

- **idêntico:** a cópia nova é descartada (dado e sidecar), a versão vigente fica
  e o sidecar dela registra a reverificação (``metadata``: ``reverified_at``,
  ``reverified_stamp``, ``reverified_last_modified`` e ``reverified_etag``);
- **diferente**, ou sem versão vigente comparável: nada muda, a cópia nova é uma
  versão como outra qualquer.

Só conta a igualdade de bytes: nenhuma normalização (coluna de data, fim de linha,
codificação). Um conteúdo que difere em qualquer byte é uma versão nova.
"""

from __future__ import annotations

import dataclasses
import datetime as dt
import hashlib
import logging
import re
from pathlib import Path

from quantilica.core.exceptions import StorageError
from quantilica.core.manifests import (
    DownloadManifest,
    manifest_sidecar_path,
    read_manifest_sidecar,
    write_manifest_sidecar,
)

__all__ = [
    "REGENERATED_REASON",
    "REVERIFIED_KEYS",
    "current_version",
    "discard_identical",
    "fetched_since",
]

logger = logging.getLogger(__name__)

REGENERATED_REASON = "regenerated-identical"
"""Motivo (``skipped_items`` do ``sync``) de um download idêntico à versão vigente."""

REVERIFIED_KEYS = (
    "reverified_at",
    "reverified_stamp",
    "reverified_last_modified",
    "reverified_etag",
)
"""Chaves de ``DownloadManifest.metadata`` gravadas na versão vigente."""

_STAMP = re.compile(r"@(\d{8})(?:T(\d{6}))?(?=\.[^.]+$)")
_SIDECAR_SUFFIX = ".manifest.json"
_CHUNK = 1 << 20


def _split_stamp(name: str) -> tuple[str, str]:
    """``(nome sem o carimbo, carimbo)``; sem carimbo, o carimbo é vazio."""
    found = list(_STAMP.finditer(name))
    if not found:
        return name, ""
    m = found[-1]
    stamp = f"{m.group(1)}T{m.group(2) or '000000'}"
    return name[: m.start()] + name[m.end() :], stamp


def current_version(path: Path) -> Path | None:
    """A versão vigente de ``path``: a de maior carimbo, entre as outras do recurso.

    O recurso é o nome sem o carimbo (``@AAAAMMDD``), com a mesma extensão. Só conta
    arquivo de dados que existe: sidecar sozinho e ``.tmp`` não são versão.
    """
    wanted = _split_stamp(path.name)[0].lower()
    best: tuple[str, str] | None = None
    try:
        children = list(path.parent.iterdir())
    except OSError:
        return None
    for child in children:
        name = child.name
        if child == path or name.endswith((_SIDECAR_SUFFIX, ".tmp")):
            continue
        bare, stamp = _split_stamp(name)
        if bare.lower() != wanted or not child.is_file():
            continue
        if best is None or (stamp, name) > best:
            best = (stamp, name)
    return path.parent / best[1] if best else None


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        while chunk := fh.read(_CHUNK):
            digest.update(chunk)
    return digest.hexdigest()


def _sha256_of(path: Path, manifest: DownloadManifest | None) -> str:
    """``sha256`` do arquivo: o do sidecar se bate com o tamanho, senão calculado."""
    if (
        manifest is not None
        and manifest.sha256
        and manifest.size_bytes == path.stat().st_size
    ):
        return manifest.sha256
    return _sha256_file(path)


def _parse_utc(value: str) -> dt.datetime | None:
    try:
        parsed = dt.datetime.fromisoformat(value)
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=dt.UTC)


def fetched_since(path: Path, since: dt.datetime) -> bool:
    """O arquivo foi baixado a partir de ``since`` (``fetched_at`` do sidecar)?

    Distingue a cópia que este download acabou de gravar de uma versão que o host
    achou em dia: só a primeira é candidata ao descarte. Sem sidecar legível, não.
    """
    manifest = read_manifest_sidecar(path)
    if manifest is None or not manifest.fetched_at:
        return False
    fetched = _parse_utc(manifest.fetched_at)
    if fetched is None:
        return False
    return fetched >= since.astimezone(dt.UTC).replace(microsecond=0)


def _record_reverification(
    current: Path, new_manifest: DownloadManifest | None, new_stamp: str
) -> None:
    """Grava no sidecar da versão vigente que a fonte ainda tinha esses bytes."""
    manifest = read_manifest_sidecar(current)
    if manifest is None:
        return
    meta = new_manifest.source_meta if new_manifest is not None else None
    metadata = dict(manifest.metadata)
    metadata["reverified_at"] = (
        new_manifest.fetched_at if new_manifest and new_manifest.fetched_at else None
    )
    metadata["reverified_stamp"] = new_stamp or None
    metadata["reverified_last_modified"] = getattr(meta, "last_modified", None)
    metadata["reverified_etag"] = getattr(meta, "etag", None)
    try:
        write_manifest_sidecar(
            current, dataclasses.replace(manifest, metadata=metadata)
        )
    except (OSError, StorageError) as exc:
        logger.warning(
            "[regeneracao] %s: não gravei a reverificação no sidecar (%s)",
            current.name,
            exc,
        )


def discard_identical(path: Path) -> Path | None:
    """Descarta ``path`` se for idêntico, byte a byte, à versão vigente do recurso.

    Args:
        path: A cópia recém-baixada (com o sidecar ao lado).

    Returns:
        A versão vigente, quando ``path`` foi descartado (dado e sidecar); ``None``
        quando ``path`` fica (não há versão vigente com dado local, os tamanhos ou
        os ``sha256`` diferem, ou a comparação não foi possível).
    """
    if not path.is_file():
        return None
    current = current_version(path)
    if current is None:
        return None
    try:
        if current.stat().st_size != path.stat().st_size:
            return None
        new_manifest = read_manifest_sidecar(path)
        same = _sha256_of(path, new_manifest) == _sha256_of(
            current, read_manifest_sidecar(current)
        )
    except OSError as exc:
        logger.warning(
            "[regeneracao] %s: comparação impossível (%s); cópia mantida",
            path.name,
            exc,
        )
        return None
    if not same:
        return None
    _record_reverification(current, new_manifest, _split_stamp(path.name)[1][:8])
    path.unlink(missing_ok=True)
    manifest_sidecar_path(path).unlink(missing_ok=True)
    logger.info(
        "[regeneracao] %s idêntico à versão vigente %s; cópia descartada",
        path.name,
        current.name,
    )
    return current
