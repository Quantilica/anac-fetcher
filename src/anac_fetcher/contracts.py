"""DataContracts para grupos-chave da ANAC.

Contratos definidos a partir de amostras reais convertidas (2026-08-29) —
schemas da ANAC são majoritariamente String; o contrato valida a presença do
conjunto de colunas esperado (drift de schema) e aplica cast no `wrangling`
(falha do contrato é erro do arquivo: ``ContractError`` no ``wrangling``, erro
no ``ConvertResult`` do lake; o arquivo não é gravado sem cast).
"""

try:
    import polars as pl
    from quantilica.analytics.schema import DataContract, Field
except ImportError as exc:
    raise ImportError(
        "anac_fetcher.contracts requer o extra 'analysis': "
        "uv add 'anac-fetcher[analysis]' "
        "--index https://index.quantilica.com/simple/"
    ) from exc

from anac_fetcher.esquemas_datasas import (  # noqa: E402
    COLUNAS_BASICA,
    COLUNAS_COMBINADA,
    COLUNAS_RESUMO_ANUAL,
    COLUNAS_VOOS_FREQUENCIAS,
    Coluna,
)

_OCORRENCIAS_COLUMNS = [
    "Numero_da_Ocorrencia",
    "Numero_da_Ficha",
    "Operador_Padronizado",
    "Classificacao_da_Ocorrencia",
    "Data_da_Ocorrencia",
    "Hora_da_Ocorrencia",
    "Municipio",
    "UF",
    "Regiao",
    "Descricao_do_Tipo",
    "ICAO",
    "Latitude",
    "Longitude",
    "Tipo_de_Aerodromo",
    "Historico",
    "Matricula",
    "Categoria_da_Aeronave",
    "Operador",
    "Tipo_de_Ocorrencia",
    "Fase_da_Operacao",
    "Operacao",
    "Danos_a_Aeronave",
    "Aerodromo_de_Destino",
    "Aerodromo_de_Origem",
    "Lesoes_Fatais_Tripulantes",
    "Lesoes_Fatais_Passageiros",
    "Lesoes_Fatais_Terceiros",
    "Lesoes_Graves_Tripulantes",
    "Lesoes_Graves_Passageiros",
    "Lesoes_Graves_Terceiros",
    "Lesoes_Leves_Tripulantes",
    "Lesoes_Leves_Passageiros",
    "Lesoes_Leves_Terceiros",
    "Ilesos_Tripulantes",
    "Ilesos_Passageiros",
    "Lesoes_Desconhecidas_Tripulantes",
    "Lesoes_Desconhecidas_Passageiros",
    "Lesoes_Desconhecidas_Terceiros",
    "Modelo",
    "CLS",
    "Tipo_ICAO",
    "PMD",
    "Numero_de_Assentos",
    "Nome_do_Fabricante",
    "PSSO",
]

_RECOMENDACOES_COLUMNS = [
    "NUMERO_OCORRENCIA",
    "NUMERO_PROCESSO",
    "CATEGORIA_OCORRENCIA",
    "MATRICULA",
    "DATA_OCORRENCIA",
    "NRO_RECOM_SEGURANCA",
    "TXT_RECOM_SEGURANCA",
    "CLASS_RECOM_SEGURANCA",
    "DATA_RECEBIMENTO_RECOM",
    "AREA_COMPETENTE",
    "STATUS_ANAC_RECOMENDACAO",
    "PRAZO_RESPOSTA_RECOM_SEGURANCA",
    "TEXTO_RESPOSTA",
    "DATA_RESPOSTA",
]

_VRA_COLUMNS = [
    "ICAO Empresa Aérea",
    "Número Voo",
    "Código Autorização (DI)",
    "Código Tipo Linha",
    "ICAO Aeródromo Origem",
    "ICAO Aeródromo Destino",
    "Partida Prevista",
    "Partida Real",
    "Chegada Prevista",
    "Chegada Real",
    "Situação Voo",
    "Código Justificativa",
]

_AERO_LISTA_COLUMNS = [
    "Código OACI",
    "CIAD",
    "Nome",
    "Município",
    "UF",
    "Município Servido",
    "UF Servido",
    "Longitude",
    "Latitude",
    "Altitude",
    "Operação Diurna",
    "Operação Noturna",
    "Situação",
    "Validade do Registro",
    "Portaria de Registro",
    "Link Portaria",
    "LATGEOPOINT",
    "LONGEOPOINT",
]


#: Tarifa em reais com 2 casas e assentos: os tipos de ``tarifas_leitura``.
_TARIFA = Field("nr_tarifa", pl.Decimal(12, 2), nullable=False)
_ASSENTOS = Field("nr_assentos", pl.Int32, nullable=False)


def _tarifas_domesticas_fields() -> list[Field]:
    return [
        Field("sg_empresa_icao", pl.Utf8, nullable=False),
        Field("sg_icao_origem", pl.Utf8, nullable=False),
        Field("sg_icao_destino", pl.Utf8, nullable=False),
        _TARIFA,
        _ASSENTOS,
    ]


def _tarifas_internacionais_fields() -> list[Field]:
    return [
        Field("sg_empresa_icao", pl.Utf8, nullable=False),
        Field("sg_icao_origem", pl.Utf8, nullable=False),
        Field("sg_icao_destino", pl.Utf8, nullable=False),
        Field("sg_icao_retorno", pl.Utf8),
        Field("cd_classe_ida", pl.Utf8),
        Field("cd_classe_volta", pl.Utf8),
        _TARIFA,
        _ASSENTOS,
    ]


_DTYPES_DATASAS: dict[str, pl.DataType | type[pl.DataType]] = {
    "texto": pl.Utf8,
    "int32": pl.Int32,
    "int64": pl.Int64,
    "float64": pl.Float64,
    "data": pl.Date,
    "hora": pl.Time,
    "hora_curta": pl.Time,
    "instante": pl.Datetime("us"),
    "instante_br": pl.Datetime("us"),
}


def _fields_datasas(
    colunas: tuple[Coluna, ...], *, sem: tuple[str, ...] = (), chave: str | None = None
) -> list[Field]:
    """Os campos de um contrato dos temas do DataSAS a partir do esquema (tipos de
    ``leitura_datasas``); ``sem`` são as colunas que viram partição e ``chave`` a
    que nunca é nula."""
    return [
        Field(c.nome, _DTYPES_DATASAS[c.tipo], nullable=c.nome != chave)
        for c in colunas
        if c.nome not in sem
    ]


def _string_fields(columns: list[str]) -> list[Field]:
    return [Field(name, pl.Utf8) for name in columns]


CONTRACTS: dict[str, DataContract] = {
    "ocorrencias": DataContract("ocorrencias", _string_fields(_OCORRENCIAS_COLUMNS)),
    "recomendacoes-seguranca": DataContract(
        "recomendacoes-seguranca", _string_fields(_RECOMENDACOES_COLUMNS)
    ),
    "vra": DataContract("vra", _string_fields(_VRA_COLUMNS)),
    "aero-lista-publicos": DataContract(
        "aero-lista-publicos", _string_fields(_AERO_LISTA_COLUMNS)
    ),
    "tarifas-aereas-domesticas": DataContract(
        "tarifas-aereas-domesticas", _tarifas_domesticas_fields()
    ),
    "tarifas-aereas-internacionais": DataContract(
        "tarifas-aereas-internacionais", _tarifas_internacionais_fields()
    ),
    "dados-estatisticos-resumo-anual": DataContract(
        "dados-estatisticos-resumo-anual",
        _fields_datasas(COLUNAS_RESUMO_ANUAL, sem=("ano",)),
    ),
    "dados-estatisticos-microdados-basica": DataContract(
        "dados-estatisticos-microdados-basica",
        _fields_datasas(COLUNAS_BASICA, chave="id_basica"),
    ),
    "dados-estatisticos-microdados-combinada": DataContract(
        "dados-estatisticos-microdados-combinada",
        _fields_datasas(COLUNAS_COMBINADA, chave="id_combinada"),
    ),
    "registro-servicos-aereos-frequencias": DataContract(
        "registro-servicos-aereos-frequencias",
        [
            Field("dt_arquivo", pl.Date, nullable=False),
            *_fields_datasas(COLUNAS_VOOS_FREQUENCIAS),
        ],
    ),
}
