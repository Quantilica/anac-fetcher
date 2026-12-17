---
dataset:
  id: tarifas-aereas-internacionais
  fonte: anac
  titulo: "Tarifas aéreas de passageiros: internacionais"
  resumo: "Tarifas aéreas comercializadas em voos internacionais, agregadas por mês, empresa, rota de ida, aeródromo de retorno, classe de ida e de volta e valor da tarifa, com os assentos vendidos."
  orgao: Agência Nacional de Aviação Civil (ANAC)
  pagina_oficial: https://sas.anac.gov.br/sas/downloads/view/frmDownload
  licenca: "Não informada pela fonte: os dados são públicos por força da Resolução ANAC nº 437/2017 e da Lei de Acesso à Informação (conferido em 2026-12-16)."
  periodicidade: "histórico encerrado em 2025-12 (a consulta pública 03/2025 propõe encerrar o registro das tarifas internacionais)"
  cobertura: {inicio: "2015-06", fim: "2025-12"}
  unidade: "uma combinação de mês, empresa, origem, destino, retorno, classes e valor de tarifa, com os assentos vendidos nela"
  granularidade: {espacial: "rota (origem, destino e retorno, código ICAO)", temporal: "mês"}
  formato_bruto: "CSV mensal extraído do ZIP do portal DataSAS, separador ponto e vírgula, decimal com vírgula (ponto em 2025), um arquivo por mês"
  lake: {estado: convertido, particoes: [ano, mes], chave: [], colunas: 8}
  unidades_de_medida:
    valor_tarifa: "reais (R$), 2 casas decimais"
    quantidade_assentos: "assentos (unidades)"
  dados_pessoais: nenhum
  eras: []
  revisado_em: '2026-12-17'
  versao_fetcher: 0.14.0
---

# Tarifas aéreas de passageiros: internacionais

## Resumo

Tarifas aéreas comercializadas em voos internacionais, agregadas por mês, empresa, rota de ida, aeródromo de retorno, classe de ida e de volta e valor da tarifa, com os assentos vendidos.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `anac/tarifas-aereas-internacionais` |
| Órgão | Agência Nacional de Aviação Civil (ANAC) |
| Página oficial | https://sas.anac.gov.br/sas/downloads/view/frmDownload |
| Licença | Não informada pela fonte: os dados são públicos por força da Resolução ANAC nº 437/2017 e da Lei de Acesso à Informação (conferido em 2026-12-16). |
| Periodicidade | histórico encerrado em 2025-12 (a consulta pública 03/2025 propõe encerrar o registro das tarifas internacionais) |
| Cobertura | 2015-06 a 2025-12 |
| Unidade (uma linha) | uma combinação de mês, empresa, origem, destino, retorno, classes e valor de tarifa, com os assentos vendidos nela |
| Granularidade | espacial: rota (origem, destino e retorno, código ICAO); temporal: mês |
| Formato bruto | CSV mensal extraído do ZIP do portal DataSAS, separador ponto e vírgula, decimal com vírgula (ponto em 2025), um arquivo por mês |
| Estado no lake | convertido |
| Partições | `ano`, `mes` |
| Chave | — |
| Colunas | 8 |
| Unidades de medida | `valor_tarifa`: reais (R$), 2 casas decimais; `quantidade_assentos`: assentos (unidades) |
| Dados pessoais | nenhum |
| Eras | nenhuma |
| Revisado em | 2026-12-17 |
| Versão do fetcher | 0.14.0 |

## Origem e coleta

- O fetcher coleta o CSV mensal pelo portal DataSAS da ANAC (`sas.anac.gov.br`, tema 17), que não tem endereço por arquivo: é um formulário em que se escolhe o tema e o ano, lista-se a grade de arquivos e baixa-se um ZIP com o CSV. O fetcher extrai o CSV do ZIP e o guarda com a data e hora da grade (a única pista de frescor do portal) como data do arquivo; a ANAC reescreve os meses recentes, e uma reescrita sem mudança de conteúdo não vira versão nova.
- O nome do arquivo no portal nem sempre segue o padrão (em 2026-05 a grade lista `202605 (1).CSV`): o fetcher resolve o arquivo pelo ano e mês da grade, nunca pelo nome.
- Norma de origem: Resolução ANAC nº 437/2017 (divulgação das tarifas aéreas comercializadas). Os dados são agregados por empresa, rota e tarifa; não há passageiro individual.
- A grade lista 180 arquivos, de 2011-01 a 2025-12, mas 63 deles (todos os meses de 2011 a 2014, 2015 menos junho, e agosto, outubro, novembro e dezembro de 2016) não têm arquivo de verdade: o portal entrega um ZIP sem nenhum membro. Na grade, esses meses não têm tamanho e levam a data 07/08/2017 18:27:03. O fetcher não os coleta; restam 117 arquivos, de 2015-06 a 2025-12.
- Nada de 2026: o tema não oferece esse ano (o portal, se pedido, devolve o primeiro ano da lista sem avisar; o fetcher confere o ano devolvido).
- A consulta pública 03/2025 propõe encerrar o registro das tarifas internacionais; o histórico até 2025-12 fica de qualquer forma.
- O cabeçalho do CSV mudou: nos arquivos antigos é `ANO;MES;EMPRESA;ORIGEM;DESTINO;RETORNO;CLASSE IDA;CLASSE VOLTA;TARIFA;ASSENTOS` e nos recentes `nr_ano_referencia;...;sg_icao_retorno;cd_classe_ida;cd_classe_volta;nr_tarifa;nr_assentos`. O conversor aceita os dois e grava os nomes do contrato de colunas (`codigo_icao_empresa`, `codigo_icao_retorno`, `codigo_classe_ida`, `valor_tarifa` e outros).

## Conteúdo

- Amostra local de 5 arquivos Parquet (2015-06, 2016-01, 2018-01, 2020-01 e 2025-12), convertida em 2026-12-16; a amostra não cobre toda a série publicada.
- Não há linhas repetidas nem tarifas zero ou negativas nos arquivos conferidos.
- `codigo_icao_retorno` traz o valor `9999` quando a tarifa é só de ida (cerca de 18% das linhas em 2025-12); o conversor o preserva como a fonte o publica, como texto.
- `codigo_classe_volta` traz `9` (arquivos antigos), `NA` (2018 a 2020) ou o campo vazio (2025) quando não há volta. No Parquet tipado o campo vazio e o `NA` (que o leitor do fetcher lê como nulo) viram nulo; `9` fica como texto. O mesmo sentido tem, portanto, valores diferentes entre as eras.
- Tipos: `valor_tarifa` é decimal de 12 dígitos e 2 casas (reais), `quantidade_assentos` é inteiro de 32 bits e as demais seis colunas são texto. `codigo_icao_empresa`, `codigo_icao_origem`, `codigo_icao_destino`, `valor_tarifa` e `quantidade_assentos` são obrigatórias; `codigo_icao_retorno`, `codigo_classe_ida` e `codigo_classe_volta` podem ser nulas.

## Variáveis

As descrições abaixo são do próprio nome das colunas: não foi encontrado dicionário de dados publicado pela ANAC para este conjunto.

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `codigo_icao_empresa` | `sg_empresa_icao` / `EMPRESA` | texto | Código ICAO da empresa aérea que vendeu a tarifa (`AZU`). | — | — |
| `codigo_icao_origem` | `sg_icao_origem` / `ORIGEM` | texto | Código ICAO do aeródromo de origem do trecho (`SBGR`). | — | — |
| `codigo_icao_destino` | `sg_icao_destino` / `DESTINO` | texto | Código ICAO do aeródromo de destino do trecho (`SBSP`). | — | — |
| `codigo_icao_retorno` | `sg_icao_retorno` / `RETORNO` | texto | Código ICAO do aeródromo de retorno da viagem; `9999` quando a viagem é só de ida, como a fonte publica. | — | — |
| `codigo_classe_ida` | `cd_classe_ida` / `CLASSE IDA` | texto | Código da classe tarifária do trecho de ida; sem valor quando vem vazio. | — | — |
| `codigo_classe_volta` | `cd_classe_volta` / `CLASSE VOLTA` | texto | Código da classe tarifária do trecho de volta; `9` quando não há volta, como a fonte publica; sem valor quando vem vazio. | — | — |
| `valor_tarifa` | `nr_tarifa` / `TARIFA` | decimal | Tarifa média das passagens vendidas no trecho no mês, em reais, com duas casas. O separador decimal (vírgula ou ponto) varia entre arquivos. | R$ | — |
| `quantidade_assentos` | `nr_assentos` / `ASSENTOS` | inteiro | Assentos vendidos no trecho no mês com essa tarifa. | assentos | — |

## No lake

- Dataset `anac/tarifas-aereas-internacionais`, particionado por `ano`, `mes`; um Parquet por mês.
- As colunas são tipadas pelo contrato: `valor_tarifa` decimal de 12 dígitos e 2 casas, `quantidade_assentos` inteiro de 32 bits e o resto texto. O decimal da fonte (vírgula na maior parte dos arquivos, ponto em 2025-12) é decidido por arquivo, e um valor que não cabe no tipo recusa o mês em vez de virar nulo.
- Colunas que repetem a partição (`ano`, `mes`) saem do Parquet; o valor fica no caminho.
- O Parquet é tipado desde o contrato de colunas (`schema_version` 2) e os nomes das colunas mudaram em relação ao esquema anterior do fetcher: `sg_empresa_icao` virou `codigo_icao_empresa`, `sg_icao_retorno` virou `codigo_icao_retorno`, `cd_classe_ida` virou `codigo_classe_ida`, `nr_tarifa` virou `valor_tarifa` e `nr_assentos` virou `quantidade_assentos`. O mapa completo está no CHANGELOG do fetcher. Quem lê um lake com os nomes antigos precisa reconstruir a fonte: não basta reconverter por cima.

## Cuidados de uso

- **A linha é uma tarifa, não uma passagem.** `quantidade_assentos` diz quantos assentos foram vendidos naquela tarifa; para a tarifa média, pondere por `quantidade_assentos`.
- **Decimal exato.** `valor_tarifa` é decimal(12,2), não ponto flutuante; converta para `DOUBLE` só no final de uma conta, se precisar.
- **Ida e volta.** Com `codigo_icao_retorno = '9999'` a tarifa é só de ida; com retorno, o valor é o da viagem de ida e volta, e a volta tem `codigo_classe_volta`.
- **Sem dados antes de 2015-06.** A grade da fonte lista os meses anteriores, mas eles estão vazios.
- **Fim da série.** O histórico termina em 2025-12; o conjunto pode não ter continuação.
- **Valores da fonte, sem tratamento.** Sentinelas (`9999`, `9`) ficam como publicados; o `NA` e o campo vazio viram nulo.

## Exemplos

Tarifa média ponderada pelos assentos, por ano, só nas viagens de ida e volta:

```python
import duckdb

duckdb.sql("""
    SELECT ano,
           sum(valor_tarifa * quantidade_assentos) / sum(quantidade_assentos) AS tarifa_media,
           sum(quantidade_assentos) AS assentos
    FROM read_parquet('lake/anac/tarifas-aereas-internacionais/**/*.parquet', hive_partitioning = true, union_by_name = true)
    WHERE codigo_icao_retorno <> '9999'
    GROUP BY ALL ORDER BY ano
""").show()
```

Assentos vendidos por classe de ida, só nas viagens de ida e volta:

```python
import duckdb

duckdb.sql("""
    SELECT codigo_classe_ida, sum(quantidade_assentos) AS assentos
    FROM read_parquet('lake/anac/tarifas-aereas-internacionais/**/*.parquet', hive_partitioning = true, union_by_name = true)
    WHERE codigo_icao_retorno <> '9999' AND ano = 2025
    GROUP BY ALL ORDER BY assentos DESC
""").show()
```

## Referências

- Portal DataSAS da ANAC (download de arquivos, tema "Tarifas Transporte Aéreo Passageiros Internacionais"): https://sas.anac.gov.br/sas/downloads/view/frmDownload
- Resolução ANAC nº 437/2017 (divulgação das tarifas aéreas comercializadas).
- Consulta pública ANAC 03/2025 (proposta de encerrar o registro das tarifas internacionais).
