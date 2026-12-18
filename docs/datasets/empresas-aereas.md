---
dataset:
  id: empresas-aereas
  fonte: anac
  titulo: "Empresas aéreas nacionais"
  resumo: "Cadastro de empresas aéreas nacionais aptas a operar no Brasil, com razão social, CNPJ, sede, contatos, serviços aéreos e decisão operacional."
  orgao: Agência Nacional de Aviação Civil (ANAC)
  pagina_oficial: https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/operador-aereo/empresas-aereas-nacionais
  licenca: "Não informada pela fonte: as páginas de metadados da ANAC não trazem licença (conferido em 2026-11-15)."
  periodicidade: "diária"
  cobertura: {inicio: "2026-11", fim: "em-curso"}
  unidade: "uma empresa aérea nacional no cadastro vigente"
  granularidade: {espacial: "Brasil (sede da empresa)", temporal: "cadastro vigente (sem série)"}
  formato_bruto: "JSON em linhas (NDJSON) de `pda_empresas_aereas_nacionais`; o CSV da fonte vem quebrado e não é usado"
  lake: {estado: convertido, particoes: [], chave: [], colunas: 24}
  unidades_de_medida:
    id_empresa_aerea: "sem unidade (identificador)"
  dados_pessoais: 
    - {coluna: email, categoria: "contato de empresa"}
    - {coluna: telefone, categoria: "contato de empresa"}
  eras: []
  revisado_em: '2026-12-17'
  versao_fetcher: 0.12.6
---

# Empresas aéreas nacionais

## Resumo

Cadastro de empresas aéreas nacionais aptas a operar no Brasil, com razão social, CNPJ, sede, contatos, serviços aéreos e decisão operacional. Por ser um conjunto sem série, a cobertura registra a data da coleta.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `anac/empresas-aereas` |
| Órgão | Agência Nacional de Aviação Civil (ANAC) |
| Página oficial | https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/operador-aereo/empresas-aereas-nacionais |
| Licença | Não informada pela fonte: as páginas de metadados da ANAC não trazem licença (conferido em 2026-11-15). |
| Periodicidade | diária |
| Cobertura | 2026-11 a em-curso |
| Unidade (uma linha) | uma empresa aérea nacional no cadastro vigente |
| Granularidade | espacial: Brasil (sede da empresa); temporal: cadastro vigente (sem série) |
| Formato bruto | JSON em linhas (NDJSON) de `pda_empresas_aereas_nacionais`; o CSV da fonte vem quebrado e não é usado |
| Estado no lake | convertido |
| Partições | — |
| Chave | — |
| Colunas | 24 |
| Unidades de medida | `id_empresa_aerea`: sem unidade (identificador) |
| Dados pessoais | `email` (contato de empresa); `telefone` (contato de empresa) |
| Eras | nenhuma |
| Revisado em | 2026-12-17 |
| Versão do fetcher | 0.12.6 |

## Origem e coleta

- O fetcher baixa `Operador Aéreo/pda_empresas_aereas_nacionais` em CSV e JSON; o CSV da fonte vem com o separador `\"` literal e o cabeçalho repetido a cada registro, e por isso o conversor lê o JSON (NDJSON).
- O arquivo JSON completo tem cerca de 509 MB; conferido em 2026-11-15 com uma amostra local dos primeiros 25 MB (26.853 registros, 24 campos). O restante do arquivo não foi examinado.
- A ANAC sobrescreve o arquivo a cada atualização.

## Conteúdo

- Amostra local de 26.853 linhas em 1 arquivo(s) Parquet, convertida em 2026-11-15 com o fetcher 0.9.0 (lake anterior ao contrato de colunas); a amostra não cobre toda a série publicada.
- Cada registro é uma empresa; `mcda`, `descricao_titulo`, `descricao_fonte`, `data_hora_referencia`, `nome_conjunto_dado`, `nome_data_referencia` e `data_hora_ultima_ingestao` parecem metadados da publicação (a fonte não os documenta).
- 26.853 registros para 652 `id_empresa_aerea` (651 CNPJ) distintos: cada empresa aparece em muitos registros, com `data_hora_referencia` de publicação diferente; `id_empresa_aerea` não é chave. `descricao_situacao` vale `ATIVA` em todos os registros da amostra.
- `descricao_titulo` é um texto que repete ICAO, CNPJ, razão social, atividades e UF; `codigo_icao_empresa` está vazio (nulo) na maior parte das empresas (20 valores distintos).
- Quatro colunas são instantes em UTC (`timestamp_utc`): `data_hora_decisao_operacional`, `data_hora_validade_operacional`, `data_hora_referencia` e `data_hora_ultima_ingestao`. A fonte grava as duas primeiras como datas à meia-noite de Brasília, o que aparece como `03:00:00Z`; para obter a data civil, converta o instante para o fuso de Brasília (UTC-3). As 20 colunas restantes são texto.
- `cnpj` e `cep` são gravados sem máscara: a ANAC publica a máscara (`11.478.447/0001-97`, `79.904-620`), que o conversor remove (`11478447000197`, `79904620`). O CNPJ aceita letras (o CNPJ alfanumérico da Receita Federal) e as grava em maiúsculas; o CEP só dígitos. Um CEP de 7 dígitos na fonte é completado com zero à esquerda (a fonte tem poucos, e nem sempre o dígito que falta é o zero) e um CNPJ de 11 a 13 dígitos também; um CEP de menos de 7 dígitos, um CNPJ de menos de 11 ou de mais de 14 caracteres (erro de digitação na fonte, cerca de cem registros) vira nulo e é contado em `quantilica.cast_nulls`. `telefone` e `email` trazem `N/I` quando não informados, e `codigo_iata_empresa` traz `.` e `..` como marcadores da fonte.

## Variáveis

As descrições vêm da página de metadados do conjunto no portal da ANAC (14 de 24 colunas); as demais ficam como "Sem descrição oficial".

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `id_empresa_aerea` | `id_empresa_aerea` | texto | Identificador numérico da empresa aérea no cadastro da ANAC. | — | — |
| `codigo_icao_empresa` | `icao` | texto | Designador ICAO de três letras da empresa aérea (`MWM`); sem valor na maior parte das empresas. | — | — |
| `codigo_iata_empresa` | `iata` | texto | Designador IATA da empresa aérea (`2S`); `.` e `..` são marcadores da fonte e ficam como vieram. Sem valor quando vem vazio. | — | — |
| `cnpj` | `cnpj` | texto | CNPJ da empresa, sem máscara, com 14 posições (a ANAC publica com a máscara `11.478.447/0001-97`, que o conversor remove; o CNPJ alfanumérico da Receita Federal mantém as letras, em maiúsculas). Um valor só de dígitos com 11 a 13 posições é completado com zeros à esquerda (zero inicial perdido); com menos de 11, ou com mais de 14 posições (um erro de digitação na fonte), vira nulo e entra na contagem de falhas de conversão. | — | — |
| `razao_social` | `razao_social` | texto | Razão social da empresa. | — | — |
| `descricao_atividades_aereas` | `atividades_aereas` | texto | Atividades aéreas que a empresa está autorizada a exercer, como a ANAC publica (`AEROAGRÍCOLA`, `TÁXI AÉREO`...). | — | — |
| `descricao_situacao` | `situacao` | texto | Situação da empresa no cadastro; vale `ATIVA` em todos os registros. | — | — |
| `nome_municipio` | `cidade` | texto | Município da sede da empresa. | — | — |
| `sigla_uf` | `uf` | texto | Sigla da UF da sede da empresa. | — | — |
| `codigo_uf_iso` | `uf_iso` | texto | Código ISO 3166-2 da UF da sede da empresa (`BR-SP`). | — | — |
| `endereco_sede` | `endereco_sede` | texto | Endereço da sede da empresa. | — | — |
| `cep` | `cep` | texto | CEP da sede, só dígitos, com 8 posições (a ANAC publica com a máscara `79.904-620`, que o conversor remove). Um valor da fonte com 7 dígitos é completado com zero à esquerda, o que só repõe o dado se o zero se perdeu na fonte; com menos de 7 dígitos vira nulo e entra na contagem de falhas de conversão. | — | — |
| `telefone` | `telefone` | texto | Telefone da empresa, como a ANAC publica; `N/I` e `.` quando não informado. | — | — |
| `email` | `email` | texto | Endereço de e-mail da empresa; `N/I` quando não informado. Sem valor quando vem vazio. | — | — |
| `descricao_decisao_operacional` | `decisao_operacional` | texto | Ato (portaria ou decisão) da ANAC que autorizou a operação da empresa (`PORTARIA Nº 13.068, DE 6 DE NOVEMBRO DE 2023`). Sem valor quando vem vazio. | — | — |
| `data_hora_decisao_operacional` | `data_decisao_operacional` | data e hora | Data da decisão operacional, como instante em UTC; a fonte grava meia-noite de Brasília (`03:00:00Z`). | — | — |
| `data_hora_validade_operacional` | `validade_operacional` | data e hora | Data de validade da autorização operacional, como instante em UTC; a fonte grava meia-noite de Brasília (`03:00:00Z`). | — | — |
| `data_hora_referencia` | `Data` | data e hora | Data de referência do registro, como instante em UTC; o campo `ReferenciaData` diz a que data ela se refere (`data_decisao_operacional`). | — | — |
| `nome_data_referencia` | `ReferenciaData` | texto | Nome do campo a que `data_hora_referencia` se refere; vale `data_decisao_operacional` em todos os registros. | — | — |
| `data_hora_ultima_ingestao` | `Data da última Ingestão` | data e hora | Instante, em UTC, da última carga do registro na base de dados abertos da ANAC. | — | — |
| `descricao_titulo` | `Título` | texto | Título do registro: resumo em texto (`ICAO: , CNPJ: ..., RAZAO_SOCIAL: ..., ATIVIDADES_AEREAS: ..., UF: MS`). | — | — |
| `mcda` | `MCDA` | texto | Campo `MCDA` do cadastro da ANAC; vale `Operador Aéreo` em todos os registros. | — | — |
| `nome_conjunto_dado` | `ConjuntoDado` | texto | Nome do conjunto de dados de origem na ANAC; vale `Empresas Aéreas nacionais`. | — | — |
| `descricao_fonte` | `Fonte` | texto | Fonte do registro; vale `Base de dados` em todos os registros. | — | — |
## No lake

- Dataset `anac/empresas-aereas`, sem partições; um Parquet por arquivo de origem (1 na amostra).
- O conversor escolhe um arquivo por conteúdo (CSV antes de JSON antes de XLS, salvo grupos que preferem JSON) e grava o Parquet com os tipos do contrato de colunas: 4 instantes em UTC e 20 colunas de texto.
- O Parquet é tipado desde o contrato de colunas (`schema_version` 2) e os nomes das colunas mudaram em relação ao lake anterior: por exemplo, `icao` virou `codigo_icao_empresa`, `cidade` virou `nome_municipio`, `uf` virou `sigla_uf`, `data_decisao_operacional` virou `data_hora_decisao_operacional` e `Data da última Ingestão` virou `data_hora_ultima_ingestao`. O mapa completo está no CHANGELOG do fetcher. Quem lê o lake antigo precisa reconstruir a fonte: não basta reconverter por cima.

## Cuidados de uso

- **CSV da fonte inutilizável.** Use o JSON; o fetcher já o prefere.
- **Amostra limitada.** O esquema aqui vem dos primeiros registros do JSON.
- **Datas são instantes em UTC.** As datas de decisão e de validade operacional chegam como meia-noite de Brasília, ou seja, `03:00:00Z`. Para obter a data civil, converta o instante para o fuso de Brasília (UTC-3), como no exemplo abaixo; em um fuso a oeste de Brasília a data recuaria um dia.
- **Valores como a fonte publica**, menos `cnpj` e `cep`, que ficam sem máscara; `N/I`, `.` e `..` são marcadores da fonte e não viram nulos; o campo vazio vira nulo.
- **Contatos.** `email` e `telefone` são contatos de empresas, não de pessoas físicas, mas confira antes de redistribuir.

## Exemplos

Contagem de registros e de empresas distintas (por `cnpj`):

```python
import duckdb

duckdb.sql("""
    SELECT count(*) AS linhas, count(DISTINCT cnpj) AS empresas
    FROM read_parquet('lake/anac/empresas-aereas/*.parquet', union_by_name = true)
""").show()
```

Última validade operacional de cada empresa, com a data civil de Brasília:

```python
import duckdb

duckdb.sql("""
    SELECT cnpj, razao_social,
           CAST(max(data_hora_validade_operacional) AT TIME ZONE 'America/Sao_Paulo' AS DATE) AS validade_operacional
    FROM read_parquet('lake/anac/empresas-aereas/*.parquet', union_by_name = true)
    GROUP BY ALL ORDER BY validade_operacional
""").show()
```

## Referências

- Página do conjunto de dados: https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/operador-aereo/empresas-aereas-nacionais
- Servidor de dados abertos da ANAC: https://sistemas.anac.gov.br/dadosabertos/
