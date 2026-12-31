"""Especificação de leitura dos arquivos brutos da ANAC, por grupo.

``spec_for`` devolve o dicionário que ``reader.read_file`` e o conversor do lake
(``anac_fetcher.lake``) usam para ler cada arquivo: codificação, separador, aba,
linhas a pular e formato preferido. O tipo de cada coluna vem do contrato de colunas
``contratos/<dataset_id>.columns.toml``; :class:`ContractError` é o erro do arquivo
que não cumpre o que o conversor espera dele.
"""

from __future__ import annotations

from typing import Any

DEFAULT_SPEC: dict[str, Any] = {
    "encoding": None,  # None = decide antes de ler: utf-8, latin-1 puro ou erro (misto)
    "separator": None,  # None = sniffa `;`/`,`/`\t` na primeira linha de dados
    "sheet": None,  # None = primeira aba; "all" = todas (dict); N = N-ésima
    "numeric_columns": [],
    "skip_rows": 0,
    "infer_schema_length": 0,
}

# Overrides por grupo. O padrão sãos cobre a maioria: separador sniffado,
# preâmbulo "Atualizado em:" auto-detectado e linhas ragged truncadas.
PROCESSING_SPECS: dict[str, dict[str, Any]] = {
    # O CSV desta base vem quebrado (separador '\\""' literal e o cabeçalho repetido
    # a cada registro); o JSON (NDJSON) tem os mesmos dados.
    "empresas-aereas": {"formatos": (".json", ".csv")},
    # O CSV destes dois é publicado sem linha de cabeçalho: a primeira linha de
    # dados virava os nomes das colunas (inclusive um vazio). O JSON (NDJSON)
    # tem os mesmos registros, com os nomes dos campos.
    "aero-pistas-pouso": {"formatos": (".json", ".csv")},
    "aero-posicoes-estacionamento": {"formatos": (".json", ".csv")},
    # O CSV destes dois traz a coordenada com aspas de segundos soltas dentro do campo
    # (``"22°01'50"S"``): o leitor une latitude e longitude num campo só e desloca as
    # colunas seguintes. O JSON (NDJSON) tem os mesmos registros, sem esse defeito.
    "aero-excluidos": {"formatos": (".json", ".csv")},
    "aero-helipontos-publicos": {"formatos": (".json", ".csv")},
    # Os dois conjuntos de tarifas são CSV com ';' e ficam todos como texto na
    # leitura: o decimal (vírgula ou ponto, por arquivo) é decidido em
    # ``tarifas_leitura``.
    "tarifas-aereas-domesticas": {"separator": ";"},
    "tarifas-aereas-internacionais": {"separator": ";"},
    # Os demais temas do DataSAS também são CSV com ';', lidos como texto: os tipos
    # vêm de ``leitura_datasas``.
    "dados-estatisticos-microdados-basica": {"separator": ";"},
    "dados-estatisticos-microdados-combinada": {"separator": ";"},
    "registro-servicos-aereos-frequencias": {"separator": ";"},
}


def spec_for(group: str) -> dict[str, Any]:
    """Devolve a especificação de processamento de um grupo (default + overrides).

    Args:
        group (str): O id canônico do grupo.

    Returns:
        dict[str, Any]: A especificação efetiva do grupo.
    """
    return {**DEFAULT_SPEC, **PROCESSING_SPECS.get(group, {})}


class ContractError(ValueError):
    """O arquivo não cumpre o contrato do grupo (colunas ou tipos)."""
