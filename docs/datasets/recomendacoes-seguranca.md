---
dataset:
  id: recomendacoes-seguranca
  fonte: anac
  titulo: "Recomendações de segurança aeronáutica"
  resumo: "Recomendações de segurança emitidas pelo CENIPA após investigação, com a ocorrência associada, o encaminhamento na ANAC, o prazo e a resposta."
  orgao: Agência Nacional de Aviação Civil (ANAC)
  pagina_oficial: https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/seguranca-operacional/recomendacoes-de-seguranca-aeronautica
  licenca: "Não informada pela fonte: as páginas de metadados da ANAC não trazem licença (conferido em 2026-11-15)."
  periodicidade: "semanal"
  cobertura: {inicio: "1989-11", fim: "em-curso"}
  unidade: "uma recomendação de segurança"
  granularidade: {espacial: "Brasil", temporal: "recomendação (data de recebimento)"}
  formato_bruto: "CSV (e JSON) único `RECOMENDACAO_SEGURANCA`, separador ponto e vírgula"
  lake: {estado: convertido, particoes: [], chave: [], colunas: 14}
  dados_pessoais: nenhum
  eras: []
  revisado_em: '2026-12-17'
  versao_fetcher: 0.12.6
---

# Recomendações de segurança aeronáutica

## Resumo

Recomendações de segurança emitidas pelo CENIPA após investigação, com a ocorrência associada, o encaminhamento na ANAC, o prazo e a resposta.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `anac/recomendacoes-seguranca` |
| Órgão | Agência Nacional de Aviação Civil (ANAC) |
| Página oficial | https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/seguranca-operacional/recomendacoes-de-seguranca-aeronautica |
| Licença | Não informada pela fonte: as páginas de metadados da ANAC não trazem licença (conferido em 2026-11-15). |
| Periodicidade | semanal |
| Cobertura | 1989-11 a em-curso |
| Unidade (uma linha) | uma recomendação de segurança |
| Granularidade | espacial: Brasil; temporal: recomendação (data de recebimento) |
| Formato bruto | CSV (e JSON) único `RECOMENDACAO_SEGURANCA`, separador ponto e vírgula |
| Estado no lake | convertido |
| Partições | — |
| Chave | — |
| Colunas | 14 |
| Unidades de medida | — |
| Dados pessoais | nenhum |
| Eras | nenhuma |
| Revisado em | 2026-12-17 |
| Versão do fetcher | 0.12.6 |

## Origem e coleta

- O fetcher baixa `Seguranca Operacional/Recomendação de Segurança/RECOMENDACAO_SEGURANCA.csv` (e o JSON); a ANAC sobrescreve o arquivo a cada atualização.
- Conferido em 2026-11-15: 3.303 linhas e 14 colunas.
- A fonte descreve o conjunto como as ocorrências e respectivas recomendações enviadas pelo CENIPA após investigação, com os encaminhamentos internos da ANAC e os prazos de realização.

## Conteúdo

- Amostra local de 3.303 linhas em 1 arquivo(s) Parquet, convertida em 2026-11-15 com o fetcher 0.9.0; a amostra não cobre toda a série publicada e foi gravada antes do contrato de colunas tipado.
- O prazo de resposta ao CENIPA é de 120 dias a partir do recebimento da recomendação (descrição da fonte).
- `descricao_recomendacao_seguranca` e `descricao_resposta` trazem texto livre, às vezes longo.
- As 14 colunas são texto. As datas vêm na fonte como `AAAA-MM-DD 00:00:00.` (com ponto no fim) e ficam como texto nas colunas `texto_data_ocorrencia`, `texto_data_recebimento_recomendacao`, `texto_data_prazo_resposta` e `texto_data_resposta`, porque o motor de conversão ainda não lê esse formato; o prefixo `texto_data_` indica isso. A data de ocorrência mais antiga é 1989-11-28.
- Texto vazio vira valor ausente (nulo) nas colunas de identificação e nas de data (`numero_ocorrencia`, `numero_processo`, `categoria_ocorrencia`, `marca_aeronave` e as quatro `texto_data_*`): na amostra, `DATA_OCORRENCIA` tinha 130 linhas vazias.
- `descricao_status_recomendacao` na amostra: `Cumprida` (2.929), `Não Aplicável` (255), `Não Cumprida` (9), `Respondida, mas aguardando atualização` (5) e outros.

## Variáveis

As descrições vêm da página de metadados do conjunto no portal da ANAC (14 de 14 colunas); as demais ficam como "Sem descrição oficial".

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `numero_ocorrencia` | `NUMERO_OCORRENCIA` | texto | Número da ocorrência associada à recomendação, no padrão do CENIPA (`PR-BRU 01FEV2019 12H28 SERIPA7` ou `A-100/CENIPA/2019`); vazio em parte das recomendações. | — | — |
| `numero_processo` | `NUMERO_PROCESSO` | texto | Número do processo SEI com as informações da recomendação (`00058.044001/2019-19`); `Sem informação` em parte dos registros, como a fonte publica. | — | — |
| `categoria_ocorrencia` | `CATEGORIA_OCORRENCIA` | texto | Categoria da ocorrência aeronáutica: `Acidente`, `Incidente` ou `Incidente Grave`. | — | — |
| `marca_aeronave` | `MATRICULA` | texto | Matrícula (marca) da aeronave da ocorrência, sem o hífen (`PRBRU`). | — | — |
| `texto_data_ocorrencia` | `DATA_OCORRENCIA` | texto | Data da ocorrência, como texto `AAAA-MM-DD 00:00:00.` (a fonte termina o horário com um ponto); fica como texto porque o motor ainda não lê esse formato. | — | — |
| `numero_recomendacao_seguranca` | `NRO_RECOM_SEGURANCA` | texto | Número da recomendação de segurança (`IG-025/CENIPA/2019 - 03`, `RSV 098/2012`); `null` em dois registros, como a fonte publica. | — | — |
| `descricao_recomendacao_seguranca` | `TXT_RECOM_SEGURANCA` | texto | Texto da recomendação de segurança. | — | — |
| `classificacao_recomendacao` | `CLASS_RECOM_SEGURANCA` | texto | Classificação dada pela ANAC à recomendação (`Fiscalização`, `Promoção`, `Regulamentação`, `Certificação`, `Outros`). | — | — |
| `texto_data_recebimento_recomendacao` | `DATA_RECEBIMENTO_RECOM` | texto | Data em que a ANAC recebeu a recomendação, como texto `AAAA-MM-DD 00:00:00.`; fica como texto pelo mesmo motivo de `texto_data_ocorrencia`. | — | — |
| `sigla_area_competente` | `AREA_COMPETENTE` | texto | Sigla da área da ANAC que analisa a recomendação e responde ao CENIPA (`SPO`, `SAR`, `SIA`, `ASSOP`, `SPL`, `SFI` ou `OUTRA`). | — | — |
| `descricao_status_recomendacao` | `STATUS_ANAC_RECOMENDACAO` | texto | Situação da recomendação na ANAC (`Cumprida`, `Aberta`, `Não Aplicável`...). | — | — |
| `texto_data_prazo_resposta` | `PRAZO_RESPOSTA_RECOM_SEGURANCA` | texto | Prazo de resposta da ANAC ao CENIPA (120 dias após o recebimento), como texto `AAAA-MM-DD 00:00:00.`; fica como texto pelo mesmo motivo de `texto_data_ocorrencia`. | — | — |
| `descricao_resposta` | `TEXTO_RESPOSTA` | texto | Texto da resposta da ANAC à recomendação; `N/A` em um registro, como a fonte publica. | — | — |
| `texto_data_resposta` | `DATA_RESPOSTA` | texto | Data da resposta da ANAC, como texto `AAAA-MM-DD 00:00:00.`; fica como texto pelo mesmo motivo de `texto_data_ocorrencia`. | — | — |
## No lake

- Dataset `anac/recomendacoes-seguranca`, sem partições; um Parquet por arquivo de origem (1 na amostra).
- O Parquet é tipado desde o contrato de colunas (`schema_version` 2): o conversor renomeia as colunas e transforma o texto vazio em valor ausente nas colunas de identificação e de data; todas as 14 colunas continuam como texto. Os nomes mudaram em relação ao lake anterior, que guardava os cabeçalhos da fonte em maiúsculas: `NUMERO_OCORRENCIA` vira `numero_ocorrencia`, `MATRICULA` vira `marca_aeronave`, `DATA_OCORRENCIA` vira `texto_data_ocorrencia`, `NRO_RECOM_SEGURANCA` vira `numero_recomendacao_seguranca` e `TXT_RECOM_SEGURANCA` vira `descricao_recomendacao_seguranca`. O mapa completo de renomeação está no CHANGELOG do fetcher. Quem lê o lake antigo precisa reconstruir a fonte: não basta reconverter por cima.
- O conversor escolhe um arquivo por conteúdo (CSV antes de JSON antes de XLS, salvo grupos que preferem JSON) e confere o cabeçalho contra o contrato: uma coluna que o contrato não declara recusa o arquivo.
- Colunas que repetem a partição (`ano`, `mes`) saem do Parquet; o valor fica no caminho.

## Cuidados de uso

- **Texto livre.** `descricao_recomendacao_seguranca` e `descricao_resposta` podem ter quebras de linha e aspas; use um leitor de CSV completo quando exportar.
- **Datas como texto.** As colunas `texto_data_*` guardam `AAAA-MM-DD 00:00:00.` com o ponto no fim; para obter uma data, tire o ponto e a hora, por exemplo com `TRY_CAST(substr(texto_data_ocorrencia, 1, 10) AS DATE)`.
- **Vazio é nulo.** O texto vazio da fonte virou valor ausente: filtre por `IS NULL`, e não por `= ''`. O texto `Sem informação` de `numero_processo`, o `null` de `numero_recomendacao_seguranca` e o `N/A` de `descricao_resposta` ficam como a fonte publica.

## Exemplos

Contagem de linhas e de valores distintos de `numero_ocorrencia`:

```python
import duckdb

duckdb.sql("""
    SELECT count(*) AS linhas, count(DISTINCT numero_ocorrencia) AS distintos
    FROM read_parquet('lake/anac/recomendacoes-seguranca/*.parquet', union_by_name = true)
""").show()
```

Recomendações por situação na ANAC e por ano de recebimento (o ano vem dos quatro primeiros caracteres do texto da data):

```python
import duckdb

duckdb.sql("""
    SELECT substr(texto_data_recebimento_recomendacao, 1, 4) AS ano_recebimento,
           descricao_status_recomendacao AS situacao,
           count(*) AS recomendacoes
    FROM read_parquet('lake/anac/recomendacoes-seguranca/*.parquet', union_by_name = true)
    GROUP BY ALL ORDER BY ano_recebimento DESC, recomendacoes DESC
""").show()
```

## Referências

- Página do conjunto de dados: https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/seguranca-operacional/recomendacoes-de-seguranca-aeronautica
- Servidor de dados abertos da ANAC: https://sistemas.anac.gov.br/dadosabertos/
