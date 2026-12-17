"""Esquemas dos CSV do DataSAS (resumo anual, microdados e voos em frequências).

Só Python puro (sem ``polars``): os catálogos e a conferência do cabeçalho no
download usam estes nomes sem o extra ``analysis``, e o conversor e os contratos
(``contracts``) os usam para tipar as colunas.

Cada coluna é ``Coluna(origem, nome, tipo)``: o nome do cabeçalho na fonte, o nome
no lake (``snake_case``, sem acento) e um código de tipo:

- ``texto``: como a fonte publica (inclusive espaços e zeros à esquerda);
- ``int32`` / ``int64``: inteiro estrito;
- ``float64``: número com vírgula ou ponto decimal (o separador é decidido por
  arquivo); ``Inf`` (que a fonte publica na velocidade média) fica infinito;
- ``data`` (``AAAA-MM-DD``), ``hora`` (``HH:MM:SS``), ``hora_curta`` (``HH:MM``),
  ``instante`` (``AAAA-MM-DD HH:MM:SS.ffffff``) e ``instante_br``
  (``DD/MM/AAAA HH:MM:SS``).

O campo vazio é nulo em todas as colunas. Um valor que não cabe no tipo recusa o
arquivo (nunca vira nulo nem é arredondado).
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import NamedTuple

__all__ = [
    "COLUNAS_BASICA",
    "COLUNAS_COMBINADA",
    "COLUNAS_RESUMO_ANUAL",
    "COLUNAS_VOOS_FREQUENCIAS",
    "Coluna",
    "cabecalho",
]

TIPOS = frozenset(
    {
        "texto",
        "int32",
        "int64",
        "float64",
        "data",
        "hora",
        "hora_curta",
        "instante",
        "instante_br",
    }
)


class Coluna(NamedTuple):
    """Uma coluna do CSV da fonte e como ela entra no lake."""

    origem: str
    nome: str
    tipo: str


def cabecalho(colunas: tuple[Coluna, ...]) -> tuple[str, ...]:
    """Os nomes das colunas na fonte, na ordem do arquivo."""
    return tuple(c.origem for c in colunas)


# --- resumo anual (tema 2) ----------------------------------------------------
# Mesmas 38 colunas do ``Dados_Estatisticos.csv`` dos dados abertos (``dados-
# estatisticos``), com os nomes do cabeçalho do DataSAS. ``ANO`` é a partição.

_RESUMO = [
    ("EMPRESA (SIGLA)", "empresa_sigla", "texto"),
    ("EMPRESA (NOME)", "empresa_nome", "texto"),
    ("EMPRESA (NACIONALIDADE)", "empresa_nacionalidade", "texto"),
    ("ANO", "ano", "int32"),
    ("MÊS", "mes", "int32"),
    ("AEROPORTO DE ORIGEM (SIGLA)", "aeroporto_origem_sigla", "texto"),
    ("AEROPORTO DE ORIGEM (NOME)", "aeroporto_origem_nome", "texto"),
    ("AEROPORTO DE ORIGEM (UF)", "aeroporto_origem_uf", "texto"),
    ("AEROPORTO DE ORIGEM (REGIÃO)", "aeroporto_origem_regiao", "texto"),
    ("AEROPORTO DE ORIGEM (PAÍS)", "aeroporto_origem_pais", "texto"),
    ("AEROPORTO DE ORIGEM (CONTINENTE)", "aeroporto_origem_continente", "texto"),
    ("AEROPORTO DE DESTINO (SIGLA)", "aeroporto_destino_sigla", "texto"),
    ("AEROPORTO DE DESTINO (NOME)", "aeroporto_destino_nome", "texto"),
    ("AEROPORTO DE DESTINO (UF)", "aeroporto_destino_uf", "texto"),
    ("AEROPORTO DE DESTINO (REGIÃO)", "aeroporto_destino_regiao", "texto"),
    ("AEROPORTO DE DESTINO (PAÍS)", "aeroporto_destino_pais", "texto"),
    ("AEROPORTO DE DESTINO (CONTINENTE)", "aeroporto_destino_continente", "texto"),
    ("NATUREZA", "natureza", "texto"),
    ("GRUPO DE VOO", "grupo_de_voo", "texto"),
    ("PASSAGEIROS PAGOS", "passageiros_pagos", "int64"),
    ("PASSAGEIROS GRÁTIS", "passageiros_gratis", "int64"),
    ("CARGA PAGA (KG)", "carga_paga_kg", "int64"),
    ("CARGA GRÁTIS (KG)", "carga_gratis_kg", "int64"),
    ("CORREIO (KG)", "correio_kg", "int64"),
    ("ASK", "ask", "int64"),
    ("RPK", "rpk", "int64"),
    ("ATK", "atk", "int64"),
    ("RTK", "rtk", "int64"),
    ("COMBUSTÍVEL (LITROS)", "combustivel_litros", "int64"),
    ("DISTÂNCIA VOADA (KM)", "distancia_voada_km", "int64"),
    ("DECOLAGENS", "decolagens", "int64"),
    ("CARGA PAGA KM", "carga_paga_km", "int64"),
    ("CARGA GRATIS KM", "carga_gratis_km", "int64"),
    ("CORREIO KM", "correio_km", "int64"),
    ("ASSENTOS", "assentos", "int64"),
    ("PAYLOAD", "payload", "int64"),
    ("HORAS VOADAS", "horas_voadas", "float64"),
    ("BAGAGEM (KG)", "bagagem_kg", "int64"),
]
COLUNAS_RESUMO_ANUAL: tuple[Coluna, ...] = tuple(Coluna(*c) for c in _RESUMO)

# --- microdados (tema 1) ------------------------------------------------------
# Os nomes do cabeçalho são os do lake. As duas tabelas (BASICA e COMBINADA) têm
# as mesmas colunas comuns na mesma ordem; a BASICA acrescenta os dados do
# equipamento e as medidas de produção, a COMBINADA o COTRAN.

_BASICA_NOMES = (
    "id_basica id_empresa sg_empresa_icao sg_empresa_iata nm_empresa nm_pais "
    "ds_tipo_empresa nr_voo nr_singular id_di cd_di ds_di ds_grupo_di dt_referencia "
    "nr_ano_referencia nr_semestre_referencia nm_semestre_referencia "
    "nr_trimestre_referencia nm_trimestre_referencia nr_mes_referencia "
    "nm_mes_referencia nr_semana_referencia nm_dia_semana_referencia "
    "nr_dia_referencia nr_ano_mes_referencia id_tipo_linha cd_tipo_linha "
    "ds_tipo_linha ds_natureza_tipo_linha ds_servico_tipo_linha ds_natureza_etapa "
    "hr_partida_real dt_partida_real nr_ano_partida_real nr_semestre_partida_real "
    "nm_semestre_partida_real nr_trimestre_partida_real nm_trimestre_partida_real "
    "nr_mes_partida_real nm_mes_partida_real nr_semana_partida_real "
    "nm_dia_semana_partida_real nr_dia_partida_real nr_ano_mes_partida_real "
    "id_aerodromo_origem sg_icao_origem sg_iata_origem nm_aerodromo_origem "
    "nm_municipio_origem sg_uf_origem nm_regiao_origem nm_pais_origem "
    "nm_continente_origem nr_etapa hr_chegada_real dt_chegada_real "
    "nr_ano_chegada_real nr_semestre_chegada_real nm_semestre_chegada_real "
    "nr_trimestre_chegada_real nm_trimestre_chegada_real nr_mes_chegada_real "
    "nm_mes_chegada_real nr_semana_chegada_real nm_dia_semana_chegada_real "
    "nr_dia_chegada_real nr_ano_mes_chegada_real id_equipamento "
    "sg_equipamento_icao ds_modelo ds_matricula id_aerodromo_destino "
    "sg_icao_destino sg_iata_destino nm_aerodromo_destino nm_municipio_destino "
    "sg_uf_destino nm_regiao_destino nm_pais_destino nm_continente_destino "
    "nr_escala_destino lt_combustivel nr_assentos_ofertados kg_payload "
    "km_distancia nr_passag_pagos nr_passag_gratis kg_bagagem_livre "
    "kg_bagagem_excesso kg_carga_paga kg_carga_gratis kg_correio nr_decolagem "
    "nr_horas_voadas kg_peso nr_velocidade_media nr_pax_gratis_km "
    "nr_carga_paga_km nr_carga_gratis_km nr_correio_km nr_bagagem_paga_km "
    "nr_bagagem_gratis_km nr_ask nr_rpk nr_atk nr_rtk id_arquivo nm_arquivo "
    "nr_linha dt_sistema nr_chave"
).split()

# Colunas só da COMBINADA, e as que a BASICA tem e ela não.
_SO_COMBINADA = ("cd_cotran", "ds_cotran")
_SO_BASICA = frozenset(
    "id_basica id_equipamento sg_equipamento_icao ds_modelo ds_matricula "
    "lt_combustivel nr_assentos_ofertados kg_payload km_distancia nr_decolagem "
    "nr_horas_voadas kg_peso nr_velocidade_media nr_pax_gratis_km "
    "nr_carga_paga_km nr_carga_gratis_km nr_correio_km nr_bagagem_paga_km "
    "nr_bagagem_gratis_km nr_ask nr_rpk nr_atk nr_rtk nr_chave".split()
)

_TEXTO_COM_DIGITOS = frozenset({"nr_voo", "nr_singular", "nr_chave"})
_INTEIROS_32 = ("nr_etapa", "nr_escala_destino", "nr_linha", "nr_decolagem")
_FLOATS = frozenset(
    "nr_horas_voadas nr_velocidade_media nr_pax_gratis_km nr_carga_paga_km "
    "nr_carga_gratis_km nr_correio_km nr_bagagem_paga_km nr_bagagem_gratis_km "
    "nr_ask nr_rpk nr_atk nr_rtk".split()
)
_DATAS = frozenset({"dt_referencia", "dt_partida_real", "dt_chegada_real"})
_PERIODOS = ("nr_ano_", "nr_semestre_", "nr_trimestre_", "nr_mes_", "nr_semana_")


def _tipo_microdados(nome: str) -> str:
    if nome in _TEXTO_COM_DIGITOS:
        return "texto"
    if nome == "dt_sistema":
        return "instante"
    if nome in _DATAS:
        return "data"
    if nome.startswith("hr_"):
        return "hora"
    if nome in _FLOATS:
        return "float64"
    if nome.startswith("id_"):
        return "int64"
    if nome.startswith(("lt_", "kg_", "km_")):
        return "int64"
    if nome in _INTEIROS_32 or nome.startswith(
        (*_PERIODOS, "nr_dia_", "nr_passag_", "nr_assentos_")
    ):
        return "int32"
    return "texto"


def _microdados(nomes: Sequence[str]) -> tuple[Coluna, ...]:
    return tuple(Coluna(n, n, _tipo_microdados(n)) for n in nomes)


COLUNAS_BASICA: tuple[Coluna, ...] = _microdados(_BASICA_NOMES)

_COMBINADA_NOMES = [n for n in _BASICA_NOMES if n not in _SO_BASICA]
_COMBINADA_NOMES.insert(0, "id_combinada")
# ``cd_cotran`` e ``ds_cotran`` vêm logo depois de ``nr_escala_destino``.
_posicao = _COMBINADA_NOMES.index("nr_escala_destino") + 1
_COMBINADA_NOMES[_posicao:_posicao] = list(_SO_COMBINADA)
COLUNAS_COMBINADA: tuple[Coluna, ...] = _microdados(_COMBINADA_NOMES)

# --- voos em frequências (tema 35) --------------------------------------------

_VOOS = [
    ("Cód. Empresa", "sg_empresa_icao", "texto"),
    ("Empresa", "nm_empresa", "texto"),
    ("Nº Voo", "nr_voo", "texto"),
    ("Equip.", "sg_equipamento_icao", "texto"),
    ("Seg", "seg", "int32"),
    ("Ter", "ter", "int32"),
    ("Qua", "qua", "int32"),
    ("Qui", "qui", "int32"),
    ("Sex", "sex", "int32"),
    ("Sáb", "sab", "int32"),
    ("Dom", "dom", "int32"),
    ("Quant. Assentos", "nr_assentos", "int32"),
    ("Nº SIROS", "cd_siros", "texto"),
    ("Situação SIROS", "ds_situacao_siros", "texto"),
    ("Data Registro", "dt_registro", "instante_br"),
    ("Início Operação", "dt_inicio_operacao", "data"),
    ("Fim Operação", "dt_fim_operacao", "data"),
    ("Natureza Operação", "ds_natureza_operacao", "texto"),
    ("Nº Etapa", "nr_etapa", "int32"),
    ("Cód. Origem", "sg_icao_origem", "texto"),
    ("Arpt Origem", "ds_aeroporto_origem", "texto"),
    ("Cód Destino", "sg_icao_destino", "texto"),
    ("Arpt Destino", "ds_aeroporto_destino", "texto"),
    ("Horário Partida", "hr_partida", "hora_curta"),
    ("Horário Chegada", "hr_chegada", "hora_curta"),
    ("Tipo Serviço", "ds_tipo_servico", "texto"),
    ("Objeto Transporte", "ds_objeto_transporte", "texto"),
    ("Codeshare", "ds_codeshare", "texto"),
]
COLUNAS_VOOS_FREQUENCIAS: tuple[Coluna, ...] = tuple(Coluna(*c) for c in _VOOS)
