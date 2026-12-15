"""Regeração idêntica: a ANAC regera arquivos todo dia sem mudar nenhum byte.

Os arquivos ``hist`` do RAB, dos drones e da movimentação são regerados pela fonte
a cada noite, com ``Last-Modified`` e ``ETag`` novos e o mesmo conteúdo. O carimbo
do nome vem do ``Last-Modified``, então cada noite criava uma versão nova de bytes
idênticos aos da versão vigente (e o acervo guardava todas).

Depois de cada download de um nome que ainda não existia, :func:`discard_identical`
compara o ``sha256`` da cópia nova com o da versão vigente do mesmo recurso (o mesmo
nome sem o carimbo; conta também a versão que só tem o sidecar):

- **idêntico:** o dado novo é apagado; o sidecar dele **fica**, sem o dado, marcado
  (``metadata``: ``regeneration: skipped`` e ``same_content_as: <versão vigente>``) e
  com o ``ETag`` e o ``Last-Modified`` da fonte, como na ANEEL. A repetição no mesmo
  dia vê o sidecar e não baixa de novo. A versão vigente (dado e sidecar) nunca é
  tocada;
- **diferente**, ou sem versão vigente comparável: nada muda, a cópia nova é uma
  versão como outra qualquer.

Só conta a igualdade de bytes: nenhuma normalização (coluna de data, fim de linha,
codificação). Um conteúdo que difere em qualquer byte é uma versão nova.
"""

from __future__ import annotations

import dataclasses
import hashlib
import logging
import re
from pathlib import Path

from quantilica.core.exceptions import StorageError
from quantilica.core.manifests import (
    DownloadManifest,
    read_manifest_sidecar,
    write_manifest_sidecar,
)

__all__ = [
    "REGENERATED_REASON",
    "REGENERATION_KEY",
    "SAME_CONTENT_KEY",
    "current_version",
    "discard_identical",
    "is_discarded_regeneration",
]

logger = logging.getLogger(__name__)

REGENERATED_REASON = "regenerated-identical"
"""Motivo (``skipped_items`` do ``sync``) de um download idêntico à versão vigente."""

REGENERATION_KEY = "regeneration"
"""Chave de ``metadata`` que marca o sidecar de uma cópia descartada (``skipped``)."""

SAME_CONTENT_KEY = "same_content_as"
"""Chave de ``metadata``: o arquivo (com dado) que tem os mesmos bytes."""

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

    O recurso é o nome sem o carimbo (``@AAAAMMDD``), com a mesma extensão. Conta
    também a versão que só tem o sidecar (o dado foi descartado ou apagado), como o
    ``quantilica-cli``; o caminho devolvido é o do dado, que pode não existir. O
    próprio ``path`` (dado ou sidecar) e os ``.tmp`` não contam.
    """
    wanted = _split_stamp(path.name)[0].lower()
    best: tuple[str, str] | None = None
    try:
        children = list(path.parent.iterdir())
    except OSError:
        return None
    for child in children:
        name = child.name
        if name.endswith(_SIDECAR_SUFFIX):
            name = name[: -len(_SIDECAR_SUFFIX)]
        elif name.endswith(".tmp") or not child.is_file():
            continue
        if name == path.name:
            continue
        bare, stamp = _split_stamp(name)
        if bare.lower() != wanted:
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


def is_discarded_regeneration(path: Path) -> bool:
    """O dado foi descartado numa regeração idêntica (só o sidecar ficou)?"""
    if path.exists():
        return False
    manifest = read_manifest_sidecar(path)
    return bool(
        manifest is not None and manifest.metadata.get(REGENERATION_KEY) == "skipped"
    )


def _same_as_current(
    path: Path, new_manifest: DownloadManifest, current: Path
) -> str | None:
    """O nome (com dado) que tem os mesmos bytes de ``path``, ou ``None`` se difere.

    Com o dado da versão vigente no disco, compara tamanho e ``sha256``. Só com o
    sidecar, compara ``size_bytes`` e ``sha256`` dele; sem ``sha256`` (ou sem
    sidecar) não há comparação e a cópia nova fica. Se a vigente é ela mesma uma
    cópia descartada, o nome devolvido é o do arquivo que ela aponta.
    """
    cur_manifest = read_manifest_sidecar(current)
    size = path.stat().st_size
    if current.is_file():
        if current.stat().st_size != size:
            return None
        same = _sha256_of(path, new_manifest) == _sha256_of(current, cur_manifest)
        return current.name if same else None
    if cur_manifest is None or not cur_manifest.sha256:
        return None
    if cur_manifest.size_bytes != size:
        return None
    if _sha256_of(path, new_manifest) != cur_manifest.sha256:
        return None
    return str(cur_manifest.metadata.get(SAME_CONTENT_KEY) or current.name)


def discard_identical(path: Path) -> Path | None:
    """Apaga o dado de ``path`` se for idêntico, byte a byte, à versão vigente.

    O sidecar de ``path`` fica, marcado com ``regeneration: skipped`` e
    ``same_content_as``. A versão vigente não é tocada.

    Args:
        path: A cópia recém-baixada (com o sidecar ao lado).

    Returns:
        O caminho do dado da versão vigente (o que tem os mesmos bytes), quando
        ``path`` foi descartado; ``None`` quando ``path`` fica (não há versão
        vigente comparável, os tamanhos ou os ``sha256`` diferem, ou a comparação
        não foi possível).
    """
    if not path.is_file():
        return None
    current = current_version(path)
    new_manifest = read_manifest_sidecar(path)
    if current is None or new_manifest is None:
        return None
    try:
        same_as = _same_as_current(path, new_manifest, current)
    except OSError as exc:
        logger.warning(
            "[regeneracao] %s: comparação impossível (%s); cópia mantida",
            path.name,
            exc,
        )
        return None
    if same_as is None:
        return None
    metadata = dict(new_manifest.metadata)
    metadata[REGENERATION_KEY] = "skipped"
    metadata[SAME_CONTENT_KEY] = same_as
    try:
        write_manifest_sidecar(
            path, dataclasses.replace(new_manifest, metadata=metadata)
        )
    except (OSError, StorageError) as exc:
        logger.warning(
            "[regeneracao] %s: não marquei o sidecar (%s); cópia mantida",
            path.name,
            exc,
        )
        return None
    path.unlink(missing_ok=True)
    logger.info(
        "[regeneracao] %s idêntico a %s; dado descartado, sidecar mantido",
        path.name,
        same_as,
    )
    return path.parent / same_as
