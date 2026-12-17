"""CSV e ZIP sintéticos dos temas do DataSAS (resumo anual, microdados, voos).

Cada gerador monta o arquivo como a fonte o publica (codificação, aspas, preâmbulo,
fim de linha) a partir dos esquemas do pacote, com um valor válido para cada tipo.
Os testes de coleta usam o arquivo inteiro; os do conversor trocam colunas e valores.
"""

from __future__ import annotations

import datetime as dt
import io
import zipfile

from anac_fetcher.catalog_microdados import GRUPO_BASICA
from anac_fetcher.catalog_voos_frequencias import PREAMBULO_VOOS_FREQUENCIAS
from anac_fetcher.esquemas_datasas import (
    COLUNAS_BASICA,
    COLUNAS_COMBINADA,
    COLUNAS_RESUMO_ANUAL,
    COLUNAS_VOOS_FREQUENCIAS,
    Coluna,
)

_VALORES = {
    "int32": "7",
    "int64": "1000",
    "float64": "1,5",
    "data": "2024-06-15",
    "hora": "08:04:00",
    "hora_curta": "08:04",
    "instante": "2021-05-06 00:52:42.008867",
    "instante_br": "12/02/2026 14:30:10",
}


def valor(coluna: Coluna, linha: int, fixos: dict[str, str]) -> str:
    """Um valor válido para a coluna; ``fixos`` manda (por nome do lake)."""
    if coluna.nome in fixos:
        return fixos[coluna.nome]
    if coluna.nome.startswith("id_"):
        return str(1000 + linha)
    return _VALORES.get(coluna.tipo, f"{coluna.nome}-{linha}")


def linhas_de(
    colunas: tuple[Coluna, ...], quantas: int, fixos: dict[str, str] | None = None
) -> list[list[str]]:
    return [[valor(c, i, fixos or {}) for c in colunas] for i in range(1, quantas + 1)]


def _csv(
    cabecalho: list[str],
    linhas: list[list[str]],
    *,
    aspas: tuple[bool, ...] | None = None,
) -> str:
    """CSV com ``;`` e CRLF; ``aspas`` diz, por coluna, se o campo vai entre aspas."""

    def campo(v: str, i: int) -> str:
        return f'"{v}"' if aspas is not None and aspas[i] else v

    cab = ";".join(f'"{v}"' if aspas is not None else v for v in cabecalho)
    corpo = "".join(
        ";".join(campo(v, i) for i, v in enumerate(linha)) + "\r\n" for linha in linhas
    )
    return cab + "\r\n" + corpo


def csv_resumo_anual(ano: int, quantas: int = 3, **fixos: str) -> bytes:
    """``RESUMO_ANUAL_AAAA.CSV``: latin-1, sem aspas, CRLF."""
    colunas = COLUNAS_RESUMO_ANUAL
    texto = _csv(
        [c.origem for c in colunas],
        linhas_de(colunas, quantas, {"ano": str(ano), "mes": "1", **fixos}),
    )
    return texto.encode("latin-1")


def txt_microdados(
    grupo: str, ano: int, mes: int, quantas: int = 3, **fixos: str
) -> bytes:
    """O ``.txt`` dos microdados: latin-1, texto entre aspas, CRLF."""
    colunas = COLUNAS_BASICA if grupo == GRUPO_BASICA else COLUNAS_COMBINADA
    campos = {
        "nr_ano_referencia": str(ano),
        "nr_mes_referencia": str(mes),
        "nr_ano_mes_referencia": f"{ano}{mes:02d}",
        "dt_referencia": f"{ano}-{mes:02d}-15",
        **fixos,
    }
    texto = _csv(
        [c.origem for c in colunas],
        linhas_de(colunas, quantas, campos),
        aspas=tuple(c.tipo == "texto" for c in colunas),  # só o texto leva aspas
    )
    return texto.encode("latin-1")


def zip_de_microdados(grupo: str, ano: int, mes: int, quantas: int = 3, **fixos: str):
    """O ZIP interno (``BASICAAAAA-MM.ZIP``) com o ``.txt`` dentro."""
    prefixo = "basica" if grupo == GRUPO_BASICA else "combinada"
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            f"{prefixo}{ano}-{mes:02d}.txt",
            txt_microdados(grupo, ano, mes, quantas, **fixos),
        )
    return buffer.getvalue()


def csv_voos_frequencias(
    dia: dt.date,
    quantas: int = 3,
    *,
    preambulo: bool = True,
    bom: bool = True,
    **fixos: str,
) -> bytes:
    """``REGISTROS_AAAA-MM-DD.CSV``: UTF-8 com BOM, aviso de fuso e CRLF."""
    colunas = COLUNAS_VOOS_FREQUENCIAS
    linhas = linhas_de(colunas, quantas, fixos)
    for i, linha in enumerate(linhas, start=1):
        linha[colunas.index(next(c for c in colunas if c.nome == "cd_siros"))] = (
            f"AAL-{i:019d}"
        )
    texto = _csv([c.origem for c in colunas], linhas)
    if preambulo:
        texto = f"{PREAMBULO_VOOS_FREQUENCIAS}\r\n{texto}"
    return (("﻿" if bom else "") + texto).encode("utf-8")
