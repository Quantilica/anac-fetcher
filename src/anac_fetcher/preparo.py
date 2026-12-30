"""Ajustes de um arquivo bruto antes de aplicar o contrato de colunas.

Três ajustes. O primeiro só renomeia cabeçalhos; nenhum valor muda. Os contratos
de ``aero-lista-publicos``, ``aero-lista-privados`` e ``aero-heliponto-privado``
chamam ``latitude`` e
``longitude`` as colunas ``LATGEOPOINT`` e ``LONGEOPOINT`` (graus decimais), e o
contrato não aceita que a coluna ``Latitude`` do arquivo (graus, minutos e segundos)
case com o nome de outra coluna. O conversor dá a essas duas colunas os rótulos
abaixo, que são os ``nome_na_fonte`` dos contratos.

O segundo, ``corrigir_milhar_pmd``, tira o ponto de milhar do peso máximo de
decolagem do ``rab`` (``2.850`` é 2850 kg, não 2,85 kg).

O terceiro, ``preservar_texto_original``, copia as colunas de data do ``rab`` que o
contrato lê como ``date`` para uma coluna irmã, de texto, antes da conversão. O
contrato não aceita duas colunas com o mesmo ``nome_na_fonte``; a cópia leva o rótulo
``<cabeçalho> (texto original)``, que é o ``nome_na_fonte`` da coluna irmã. Assim a
sigla (``ABORDO``, ``RESRAB``) e o valor que não vira data nunca se perdem.
"""

from __future__ import annotations

import polars as pl
from quantilica.analytics.schema import fold_name

__all__ = [
    "ROTULO_LATITUDE_DMS",
    "ROTULO_LONGITUDE_DMS",
    "TEXTO_ORIGINAL",
    "corrigir_milhar_pmd",
    "preservar_texto_original",
    "renomear_cabecalhos",
]

ROTULO_LATITUDE_DMS = "Latitude (graus, minutos e segundos)"
ROTULO_LONGITUDE_DMS = "Longitude (graus, minutos e segundos)"

#: Datasets cuja coluna ``Latitude``/``Longitude`` é em graus, minutos e segundos e
#: que têm a coordenada decimal em outra coluna.
_DMS_COM_DECIMAL = frozenset(
    {"aero-lista-publicos", "aero-lista-privados", "aero-heliponto-privado"}
)


def renomear_cabecalhos(dataset_id: str, frame: pl.DataFrame) -> pl.DataFrame:
    """Dá às colunas de coordenada em DMS os rótulos que o contrato espera.

    Args:
        dataset_id: O dataset do arquivo.
        frame: O arquivo lido (cabeçalhos da fonte).

    Returns:
        O mesmo ``frame``, ou uma cópia com ``Latitude`` e ``Longitude`` (em qualquer
        caixa) renomeadas, nos datasets que têm a coordenada decimal em outra coluna.
    """
    if dataset_id not in _DMS_COM_DECIMAL:
        return frame
    novos = {}
    for coluna in frame.columns:
        chave = coluna.strip().casefold()
        if chave == "latitude":
            novos[coluna] = ROTULO_LATITUDE_DMS
        elif chave == "longitude":
            novos[coluna] = ROTULO_LONGITUDE_DMS
    return frame.rename(novos) if novos else frame


#: Datasets do registro aeronáutico (o histórico mensal e o cadastro vigente).
_RAB = frozenset({"rab", "rab-atual"})

#: Cabeçalho do peso máximo de decolagem no arquivo do registro aeronáutico.
_COLUNA_PMD = fold_name("NR_PMD")

#: Dígitos agrupados de três em três com ponto (``2.850``, ``12.500``, ``1.234.567``).
_MILHAR = r"^\d{1,3}(\.\d{3})+$"


def corrigir_milhar_pmd(dataset_id: str, frame: pl.DataFrame) -> pl.DataFrame:
    """Tira o ponto de milhar do peso máximo de decolagem do registro aeronáutico.

    A coluna ``NR_PMD`` (peso em quilogramas) traz o ponto como separador de milhar
    em parte das linhas (``2.850``, ``19.449``) e como separador decimal em outras
    (``1967.5``) ou com vírgula (``816,40``). O contrato lê ``.`` e ``,`` como
    decimal, então ``2.850`` viraria 2,85 kg. Um valor só de dígitos em grupos de
    exatamente três depois do ponto (``^\\d{1,3}(\\.\\d{3})+$``) é milhar e perde os
    pontos; qualquer outra forma (``1,5``, ``2850``, ``1967.5``, ``1.043,``) segue
    como veio e o contrato decide.

    Args:
        dataset_id: O dataset do arquivo.
        frame: O arquivo lido (cabeçalhos da fonte, texto).

    Returns:
        O mesmo ``frame``, ou uma cópia com a coluna corrigida, em ``rab`` e
        ``rab-atual``.
    """
    if dataset_id not in _RAB:
        return frame
    novos = []
    for coluna in frame.columns:
        if fold_name(coluna) != _COLUNA_PMD or frame.schema[coluna] != pl.String:
            continue
        texto = pl.col(coluna).str.strip_chars()
        novos.append(
            pl.when(texto.str.contains(_MILHAR))
            .then(texto.str.replace_all(".", "", literal=True))
            .otherwise(pl.col(coluna))
            .alias(coluna)
        )
    return frame.with_columns(novos) if novos else frame


#: Colunas de data do registro aeronáutico que têm uma coluna irmã com o texto
#: original: rótulo da cópia (o ``nome_na_fonte`` da irmã no contrato) e os
#: cabeçalhos da fonte de que ela é copiada (o contrato da data tem os mesmos).
TEXTO_ORIGINAL: dict[str, tuple[str, ...]] = {
    "DT_VALIDADE_CVA (texto original)": ("DT_VALIDADE_CVA", "DT_VALIDADE_IAM"),
    "DT_VALIDADE_CA (texto original)": ("DT_VALIDADE_CA",),
    "DT_VENDA (texto original)": ("DT_VENDA",),
}


def preservar_texto_original(dataset_id: str, frame: pl.DataFrame) -> pl.DataFrame:
    """Copia cada coluna de data do ``rab`` para a irmã de texto original.

    Roda depois de :func:`~anac_fetcher.reader.normalize_dtypes` (que apara o texto),
    então a cópia é exatamente o texto que o lake guardava antes de a coluna passar
    a ser lida como data. A cópia fica no fim do quadro, com o rótulo de
    :data:`TEXTO_ORIGINAL`. Arquivo sem a coluna (outra era do cabeçalho) não ganha a
    cópia, e a coluna irmã fica em ``quantilica.missing_columns``.

    Args:
        dataset_id: O dataset do arquivo.
        frame: O arquivo lido (cabeçalhos da fonte, texto).

    Returns:
        O mesmo ``frame``, ou uma cópia com as colunas de texto original, em ``rab``
        e ``rab-atual``.
    """
    if dataset_id not in _RAB:
        return frame
    novas = []
    for rotulo, cabecalhos in TEXTO_ORIGINAL.items():
        procurados = {fold_name(c) for c in cabecalhos}
        origem = next((c for c in frame.columns if fold_name(c) in procurados), None)
        if origem is None or rotulo in frame.columns:
            continue
        novas.append(pl.col(origem).cast(pl.String).alias(rotulo))
    return frame.with_columns(novas) if novas else frame
