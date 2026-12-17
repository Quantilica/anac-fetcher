"""ANAC Registro de Serviços Aéreos: voos em frequências (portal DataSAS).

Tema 35 do DataSAS: um CSV por dia (``REGISTROS_AAAA-MM-DD.CSV``), com o retrato do
registro de serviços aéreos (SIROS) naquele dia: cada linha é uma frequência de voo
registrada (empresa, número do voo, equipamento, dias da semana em que opera,
período de operação, etapa, origem, destino e horários em UTC).

**Só há arquivo de verdade a partir de 2024-01-01.** A grade lista 2018 em diante
(3.187 nomes, com tamanhos de 10 a 30 MB), mas o portal entrega um ZIP sem nenhum
membro para os dias de 2018 a 2023 (conferido em 2026-12-17: 18 dias espalhados por
esses anos, todos vazios, inclusive os dois lados da virada, 2023-12-31 vazio e
2024-01-01 com 16 MB). Esses anos ficam fora do catálogo. Dentro do período há uma
janela de arquivos vazios, de 2025-02-15 a 2025-06-12 (18 dias espalhados por ela,
todos vazios; 2025-02-14 e 2025-06-13 têm dado): o fetcher registra cada dia vazio
uma vez e não repete a tentativa a cada execução, ver :mod:`anac_fetcher.tarifas`
(marca de arquivo vazio na fonte).

A grade repete nomes (versões regeradas do mesmo dia, com a mesma data e hora, ou
com tamanhos diferentes); o download devolve o mesmo conteúdo para qualquer linha de
mesmo nome (conferido: as duas linhas de 2025-02-14 deram o mesmo SHA-256). O fetcher
escolhe uma linha só (ver :func:`anac_fetcher.tarifas.escolher_copia`).

O arquivo do dia corrente muda durante o dia: o catálogo vai até **ontem** (no regime
só o dia anterior é novo), e os últimos dias ficam ``pending_publication``.
"""

from __future__ import annotations

import datetime as dt

from ._catalog_base import DatasetEntry, GroupInfo
from .datasas import montar_endereco
from .esquemas_datasas import COLUNAS_VOOS_FREQUENCIAS, cabecalho

__all__ = [
    "CABECALHO_VOOS_FREQUENCIAS",
    "DIAS_PENDENTES",
    "GROUPS_VOOS_FREQUENCIAS",
    "GROUP_ALIASES_VOOS_FREQUENCIAS",
    "GRUPO_VOOS_FREQUENCIAS",
    "PREAMBULO_VOOS_FREQUENCIAS",
    "PRIMEIRO_DIA_COM_ARQUIVO",
    "TEMA_VOOS_FREQUENCIAS",
    "voos_frequencias",
]

_SOURCE = "anac-datasas"

GRUPO_VOOS_FREQUENCIAS = "registro-servicos-aereos-frequencias"
TEMA_VOOS_FREQUENCIAS = 35

#: Primeiro dia com conteúdo no portal; antes, o ZIP vem sem membro.
PRIMEIRO_DIA_COM_ARQUIVO = dt.date(2024, 1, 1)

#: Dias, contados de hoje, que a grade pode ainda não ter: a entrada é pulada, sem
#: erro, se o arquivo não está lá.
DIAS_PENDENTES = 3

#: Primeira linha dos arquivos de 2024 em diante (antes do cabeçalho).
PREAMBULO_VOOS_FREQUENCIAS = "Importante: Horários em UTC"

CABECALHO_VOOS_FREQUENCIAS: tuple[str, ...] = cabecalho(COLUNAS_VOOS_FREQUENCIAS)


def nome_no_portal(dia: dt.date) -> str:
    """O nome do arquivo do dia na grade do portal."""
    return f"REGISTROS_{dia:%Y-%m-%d}.CSV"


def voos_frequencias(today: dt.date | None = None) -> list[DatasetEntry]:
    """Uma entrada por dia, de 2024-01-01 a ontem."""
    today = today or dt.date.today()
    entradas: list[DatasetEntry] = []
    dia = PRIMEIRO_DIA_COM_ARQUIVO
    while dia < today:
        entry = DatasetEntry(
            id=f"{GRUPO_VOOS_FREQUENCIAS}_{dia:%Y-%m-%d}",
            base_id=GRUPO_VOOS_FREQUENCIAS,
            name=f"Voos em frequências — {dia:%Y-%m-%d}",
            url=montar_endereco(
                TEMA_VOOS_FREQUENCIAS, dia.year, dia.month, nome_no_portal(dia)
            ),
            ext="csv",
            group=GRUPO_VOOS_FREQUENCIAS,
            source=_SOURCE,
            year=dia.year,
            semester=None,
            month=dia.month,
            day=dia.day,
        )
        if (today - dia).days <= DIAS_PENDENTES:
            entry["pending_publication"] = True
        entradas.append(entry)
        dia += dt.timedelta(days=1)
    return entradas


GROUPS_VOOS_FREQUENCIAS: dict[str, GroupInfo] = {
    GRUPO_VOOS_FREQUENCIAS: {
        "name": "Registro de Serviços Aéreos — voos em frequências (DataSAS)",
        "entries": voos_frequencias(),
    },
}

GROUP_ALIASES_VOOS_FREQUENCIAS: dict[str, str] = {
    "voos-frequencias": GRUPO_VOOS_FREQUENCIAS,
}
