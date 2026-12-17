"""Ajustes do cabeçalho de um arquivo bruto antes de aplicar o contrato de colunas.

Só renomeia cabeçalhos; nenhum valor muda. Os contratos de ``aero-lista-publicos``,
``aero-lista-privados`` e ``aero-heliponto-privado`` chamam ``latitude`` e
``longitude`` as colunas ``LATGEOPOINT`` e ``LONGEOPOINT`` (graus decimais), e o
contrato não aceita que a coluna ``Latitude`` do arquivo (graus, minutos e segundos)
case com o nome de outra coluna. O conversor dá a essas duas colunas os rótulos
abaixo, que são os ``nome_na_fonte`` dos contratos.
"""

from __future__ import annotations

import polars as pl

__all__ = ["ROTULO_LATITUDE_DMS", "ROTULO_LONGITUDE_DMS", "renomear_cabecalhos"]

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
