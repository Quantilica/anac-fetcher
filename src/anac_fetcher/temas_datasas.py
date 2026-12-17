"""O que cada grupo do DataSAS tem de próprio na coleta.

O cliente (:mod:`anac_fetcher.datasas`) e a fonte do plugin
(:mod:`anac_fetcher.tarifas`) não conhecem nenhum tema. Aqui fica, por grupo do
catálogo, o que o conteúdo baixado tem de próprio: extensão e tipo do arquivo
guardado, a conferência do que chegou (cabeçalho conhecido, ZIP interno) e duas
tolerâncias do portal (arquivo vazio na fonte; linhas de mesmo nome na grade).

A conferência existe porque o portal não tem contrato: um cabeçalho que a fonte
nunca publicou é erro alto na coleta, nunca um dado gravado e convertido errado.
"""

from __future__ import annotations

import dataclasses
import io
import zipfile
from collections.abc import Callable

from .catalog_microdados import (
    CABECALHO_BASICA,
    CABECALHO_COMBINADA,
    GRUPO_BASICA,
    GRUPO_COMBINADA,
    TEMA_MICRODADOS,
)
from .catalog_resumo_anual import (
    CABECALHO_RESUMO_ANUAL,
    GRUPO_RESUMO_ANUAL,
    TEMA_RESUMO_ANUAL,
)
from .catalog_tarifas import (
    GRUPO_DOMESTICAS,
    GRUPO_INTERNACIONAIS,
    TEMA_DOMESTICAS,
    TEMA_INTERNACIONAIS,
    cabecalho_conhecido,
)
from .catalog_voos_frequencias import (
    CABECALHO_VOOS_FREQUENCIAS,
    GRUPO_VOOS_FREQUENCIAS,
    PREAMBULO_VOOS_FREQUENCIAS,
    TEMA_VOOS_FREQUENCIAS,
)
from .datasas import RespostaInesperadaError, ZipInesperadoError

__all__ = [
    "LIMITE_TXT_MICRODADOS",
    "TemaDataSAS",
    "copia_unica_do_tema",
    "especificacao",
    "validar_csv",
]

#: Tamanho máximo declarado do ``.txt`` dentro do ZIP dos microdados (bytes). O
#: maior observado (COMBINADA 2019-01) tem 174 MB; o conversor lê o arquivo inteiro.
LIMITE_TXT_MICRODADOS = 1024**3

Validador = Callable[[bytes, str], None]


@dataclasses.dataclass(frozen=True)
class TemaDataSAS:
    """O que a coleta sabe de um grupo do DataSAS.

    Attributes:
        grupo: Id do grupo (é também a pasta no bruto e o dataset no lake).
        tema: Código do tema no portal.
        ext: Extensão do arquivo guardado no bruto.
        content_type: Tipo do conteúdo guardado, para o sidecar.
        validar: ``validar(dados, nome_na_grade)``: confere o que chegou e levanta
            :class:`~anac_fetcher.datasas.DataSASError` se não é o esperado.
        vazio_tolerado: O portal entrega, para alguns dias, um ZIP sem membros.
            Verdadeiro: o vazio vira uma marca no bruto (sidecar sem dado) e um
            aviso, não um erro. Falso: arquivo vazio é erro, como em qualquer tema
            em que o dado é esperado.
        copia_unica: A grade repete nomes (versões regeradas do mesmo arquivo).
            Verdadeiro: escolhe-se uma linha (ver ``tarifas.escolher_copia``).
            Falso: nome repetido é erro.
    """

    grupo: str
    tema: int
    ext: str
    content_type: str
    validar: Validador
    vazio_tolerado: bool = False
    copia_unica: bool = False


# --- conferências -------------------------------------------------------------


def _decodificar_linha(bruto: bytes) -> str:
    """UTF-8 (com ou sem BOM) ou, se não for, latin-1."""
    try:
        return bruto.decode("utf-8-sig")
    except UnicodeDecodeError:
        return bruto.decode("latin-1")


def _colunas(linha: bytes, *, aspas: bool = False) -> list[str]:
    texto = _decodificar_linha(linha).strip()
    colunas = [c.strip() for c in texto.split(";")]
    return [c.strip('"') for c in colunas] if aspas else colunas


def validar_csv(dados: bytes, grupo: str, nome: str) -> None:
    """Confere o cabeçalho e a existência de linhas do CSV das tarifas.

    Raises:
        RespostaInesperadaError: Cabeçalho que a fonte nunca publicou para o grupo,
            ou CSV sem nenhuma linha de dados.
    """
    cabecalho, _, resto = dados.partition(b"\n")
    colunas = _colunas(cabecalho)
    if not cabecalho_conhecido(grupo, colunas):
        raise RespostaInesperadaError(
            f"o CSV {nome!r} tem um cabeçalho que a fonte nunca publicou para "
            f"{grupo}: {colunas[:12]}"
        )
    if not resto.strip():
        raise RespostaInesperadaError(f"o CSV {nome!r} tem só o cabeçalho, sem linhas")


def _validar_tarifas(grupo: str) -> Validador:
    def validar(dados: bytes, nome: str) -> None:
        validar_csv(dados, grupo, nome)

    return validar


def _validar_resumo_anual(dados: bytes, nome: str) -> None:
    cabecalho, _, resto = dados.partition(b"\n")
    colunas = _colunas(cabecalho)
    if tuple(colunas) != CABECALHO_RESUMO_ANUAL:
        raise RespostaInesperadaError(
            f"o CSV {nome!r} tem um cabeçalho que a fonte nunca publicou para "
            f"{GRUPO_RESUMO_ANUAL}: {colunas[:8]} ({len(colunas)} colunas; "
            f"esperadas {len(CABECALHO_RESUMO_ANUAL)})"
        )
    if not resto.strip():
        raise RespostaInesperadaError(f"o CSV {nome!r} tem só o cabeçalho, sem linhas")


def _validar_microdados(grupo: str, esperado: tuple[str, ...]) -> Validador:
    """O arquivo guardado é o ZIP interno, com um ``.txt`` de cabeçalho conhecido."""

    def validar(dados: bytes, nome: str) -> None:
        if not dados.startswith(b"PK"):
            raise RespostaInesperadaError(
                f"{nome!r}: o conteúdo interno deveria ser um ZIP (o portal entrega "
                "um ZIP dentro do ZIP), e não é"
            )
        try:
            zf = zipfile.ZipFile(io.BytesIO(dados))
        except zipfile.BadZipFile as exc:
            raise ZipInesperadoError(
                f"{nome!r}: o ZIP interno está corrompido"
            ) from exc
        with zf:
            itens = [i for i in zf.infolist() if not i.is_dir()]
            if len(itens) != 1 or not itens[0].filename.lower().endswith(".txt"):
                raise ZipInesperadoError(
                    f"{nome!r}: o ZIP interno deveria ter um só arquivo .txt, tem "
                    f"{[i.filename for i in itens]}"
                )
            item = itens[0]
            if item.file_size > LIMITE_TXT_MICRODADOS:
                raise ZipInesperadoError(
                    f"{nome!r}: o .txt tem {item.file_size} bytes, acima do limite "
                    f"de {LIMITE_TXT_MICRODADOS}"
                )
            raiz_interna = item.filename.rsplit("/", 1)[-1].rsplit(".", 1)[0]
            raiz_grade = nome.rsplit(".", 1)[0]
            if raiz_interna.casefold() != raiz_grade.casefold():
                raise RespostaInesperadaError(
                    f"{nome!r}: o .txt interno é {item.filename!r}; a grade pode ter "
                    "mudado de posição"
                )
            with zf.open(item) as fh:
                cabecalho = fh.readline(1 << 20)
                primeira = fh.readline(1 << 20)
        colunas = _colunas(cabecalho, aspas=True)
        if tuple(colunas) != esperado:
            raise RespostaInesperadaError(
                f"{nome!r} tem um cabeçalho que a fonte nunca publicou para "
                f"{grupo}: {colunas[:6]} ({len(colunas)} colunas; esperadas "
                f"{len(esperado)})"
            )
        if not primeira.strip():
            raise RespostaInesperadaError(f"{nome!r} tem só o cabeçalho, sem linhas")

    return validar


def _validar_voos_frequencias(dados: bytes, nome: str) -> None:
    linhas = dados.split(b"\n", 3)
    try:
        textos = [linha.decode("utf-8-sig").strip() for linha in linhas[:3]]
    except UnicodeDecodeError as exc:
        raise RespostaInesperadaError(
            f"o CSV {nome!r} não está em UTF-8 (a fonte publica UTF-8 com BOM)"
        ) from exc
    # Todos os dias do catálogo (2024 em diante) trazem o aviso de fuso na primeira
    # linha; sem ele, ou com outro texto, não se sabe o fuso dos horários.
    if not textos or textos[0] != PREAMBULO_VOOS_FREQUENCIAS:
        raise RespostaInesperadaError(
            f"o CSV {nome!r} deveria começar pelo aviso {PREAMBULO_VOOS_FREQUENCIAS!r} "
            f"(fuso dos horários) e começa por {(textos[0] if textos else '')[:60]!r}; "
            "o formato ou o fuso pode ter mudado"
        )
    textos = textos[1:]
    colunas = [c.strip() for c in (textos[0] if textos else "").split(";")]
    if tuple(colunas) != CABECALHO_VOOS_FREQUENCIAS:
        raise RespostaInesperadaError(
            f"o CSV {nome!r} tem um cabeçalho que a fonte nunca publicou para "
            f"{GRUPO_VOOS_FREQUENCIAS}: {colunas[:6]} ({len(colunas)} colunas; "
            f"esperadas {len(CABECALHO_VOOS_FREQUENCIAS)})"
        )
    if len(textos) < 2 or not textos[1]:
        raise RespostaInesperadaError(f"o CSV {nome!r} tem só o cabeçalho, sem linhas")


# --- registro -----------------------------------------------------------------

_CSV = "text/csv"
_ZIP = "application/zip"

_TEMAS: tuple[TemaDataSAS, ...] = (
    TemaDataSAS(
        GRUPO_DOMESTICAS,
        TEMA_DOMESTICAS,
        "csv",
        _CSV,
        _validar_tarifas(GRUPO_DOMESTICAS),
    ),
    TemaDataSAS(
        GRUPO_INTERNACIONAIS,
        TEMA_INTERNACIONAIS,
        "csv",
        _CSV,
        _validar_tarifas(GRUPO_INTERNACIONAIS),
    ),
    TemaDataSAS(
        GRUPO_RESUMO_ANUAL,
        TEMA_RESUMO_ANUAL,
        "csv",
        _CSV,
        _validar_resumo_anual,
    ),
    TemaDataSAS(
        GRUPO_BASICA,
        TEMA_MICRODADOS,
        "zip",
        _ZIP,
        _validar_microdados(GRUPO_BASICA, CABECALHO_BASICA),
    ),
    TemaDataSAS(
        GRUPO_COMBINADA,
        TEMA_MICRODADOS,
        "zip",
        _ZIP,
        _validar_microdados(GRUPO_COMBINADA, CABECALHO_COMBINADA),
    ),
    TemaDataSAS(
        GRUPO_VOOS_FREQUENCIAS,
        TEMA_VOOS_FREQUENCIAS,
        "csv",
        _CSV,
        _validar_voos_frequencias,
        vazio_tolerado=True,
        copia_unica=True,
    ),
)

_POR_GRUPO: dict[str, TemaDataSAS] = {t.grupo: t for t in _TEMAS}


def especificacao(grupo: str) -> TemaDataSAS:
    """A especificação do grupo; ``KeyError`` se o grupo não é do DataSAS."""
    return _POR_GRUPO[grupo]


def copia_unica_do_tema(tema: int) -> bool:
    """Os grupos do tema aceitam uma linha só entre as de mesmo nome na grade?"""
    return any(t.copia_unica for t in _TEMAS if t.tema == tema)
