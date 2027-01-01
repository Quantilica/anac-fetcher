---
dataset:
  id: drones-atual
  fonte: anac
  titulo: "Drones cadastrados (SISANT), cadastro vigente"
  resumo: "Cadastro vigente das aeronaves não tripuladas do SISANT, com código, validade, operador, fabricante, modelo, peso e ramo de atividade."
  orgao: Agência Nacional de Aviação Civil (ANAC)
  pagina_oficial: https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/aeronaves/drones-cadastrados
  licenca: "Não informada pela fonte: as páginas de metadados da ANAC não trazem licença (conferido em 2026-11-15)."
  periodicidade: "diária"
  cobertura: {inicio: "2026-11", fim: "em-curso"}
  unidade: "um drone cadastrado no cadastro vigente"
  granularidade: {espacial: "Brasil (aeronave não tripulada)", temporal: "cadastro vigente (sem série)"}
  formato_bruto: "CSV (e JSON) `SISANT.csv`, separador ponto e vírgula, aspas duplas em todos os campos, primeira linha \"Atualizado em: AAAA-MM-DD\""
  lake: {estado: convertido, particoes: [], chave: [], colunas: 10}
  dados_pessoais:
    - {coluna: nome_operador, categoria: "nome da pessoa física ou razão social"}
    - {coluna: cpf_cnpj_operador, categoria: "CPF (mascarado em parte) ou CNPJ"}
  eras: []
  revisado_em: '2027-01-01'
  versao_fetcher: 1.0.0
---

# Drones cadastrados (SISANT), cadastro vigente

## Resumo

Cadastro vigente das aeronaves não tripuladas do SISANT, com código, validade, operador, fabricante, modelo, peso e ramo de atividade. Por ser um conjunto sem série, a cobertura registra o início da coleta.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `anac/drones-atual` |
| Órgão | Agência Nacional de Aviação Civil (ANAC) |
| Página oficial | https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/aeronaves/drones-cadastrados |
| Licença | Não informada pela fonte: as páginas de metadados da ANAC não trazem licença (conferido em 2026-11-15). |
| Periodicidade | diária |
| Cobertura | 2026-11 a em-curso |
| Unidade (uma linha) | um drone cadastrado no cadastro vigente |
| Granularidade | espacial: Brasil (aeronave não tripulada); temporal: cadastro vigente (sem série) |
| Formato bruto | CSV (e JSON) `SISANT.csv`, separador ponto e vírgula, aspas duplas em todos os campos, primeira linha "Atualizado em: AAAA-MM-DD" |
| Estado no lake | convertido |
| Partições | — |
| Chave | — |
| Colunas | 10 |
| Unidades de medida | — |
| Dados pessoais | `nome_operador` (nome da pessoa física ou razão social); `cpf_cnpj_operador` (CPF (mascarado em parte) ou CNPJ) |
| Eras | nenhuma |
| Revisado em | 2027-01-01 |
| Versão do fetcher | 1.0.0 |

## Origem e coleta

- O fetcher baixa `Aeronaves/drones cadastrados/SISANT.csv`. A fonte sobrescreve o arquivo a cada atualização; o fetcher guarda cada versão baixada com a data no nome, e o lake tem só a mais recente.
- As fotografias mensais, de 2022-08 em diante, ficam em outro dataset, [`drones`](drones.md), com as mesmas colunas e os mesmos tipos.
- O arquivo começa com uma linha de preâmbulo "Atualizado em: AAAA-MM-DD" antes do cabeçalho; o conversor a descarta.
- Os dados vêm do SISANT, onde se cadastram as aeronaves não tripuladas de uso recreativo (aeromodelos) e não recreativo, conforme o RBAC-E 94.

## Conteúdo

- Arquivo baixado em 2026-12-31: 202.114 registros e 202.042 valores distintos de `codigo_aeronave` (poucos códigos se repetem; a coluna não é chave).
- `descricao_tipo_uso` vale `Básico` (201.032 registros nesse arquivo) ou `Avançado` (1.082).
- `cpf_cnpj_operador` vem com o prefixo `CPF:` ou `CNPJ:` e, em parte dos registros, com o CPF mascarado (`CPF: ****809.518***`).
- O texto `null` que a fonte publica no lugar do campo vazio vira valor ausente (nulo) em `codigo_aeronave`, `descricao_tipo_uso`, `descricao_ramo_atividade` e `numero_serie`.

## Variáveis

As descrições vêm da página de metadados do conjunto no portal da ANAC e são as mesmas de `drones`.

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `codigo_aeronave` | `CODIGO_AERONAVE` | texto | Código de registro da aeronave não tripulada no SISANT (`PR-973096474`). O texto `null` da fonte vira valor ausente. | — | — |
| `data_validade` | `DATA_VALIDADE` | data | Data de validade do cadastro da aeronave. | — | — |
| `nome_operador` | `OPERADOR` | texto | Nome do operador da aeronave, como a ANAC publica (pode vir mascarado com `*`). | — | — |
| `cpf_cnpj_operador` | `CPF_CNPJ` | texto | CPF ou CNPJ do operador, com o prefixo `CPF:` ou `CNPJ:` e mascarado como a ANAC publica (`CPF: ****809.518***`). | — | — |
| `descricao_tipo_uso` | `TIPO_USO` | texto | Tipo de uso da aeronave: `Básico` ou `Avançado`. O texto `null` da fonte vira valor ausente. | — | — |
| `nome_fabricante` | `FABRICANTE` | texto | Fabricante da aeronave, como o operador informou. | — | — |
| `modelo_aeronave` | `MODELO` | texto | Modelo da aeronave, como o operador informou. | — | — |
| `numero_serie` | `NUMERO_SERIE` | texto | Número de série da aeronave, como o operador informou. Os textos `null` e `NULL` da fonte viram valor ausente. | — | — |
| `peso_maximo_decolagem_kg` | `PESO_MAXIMO_DECOLAGEM_KG` | número | Peso máximo de decolagem, em quilogramas. A fonte mistura as unidades (`250` e `0.25` para o mesmo peso) e o separador decimal (`.` ou `,`); os valores ficam como vieram. | kg | — |
| `descricao_ramo_atividade` | `RAMO_ATIVIDADE` | texto | Ramo de atividade do uso da aeronave (`Recreativo`, `Aeropublicidade`...). O texto `null` da fonte vira valor ausente. | — | — |

## No lake

- Dataset `anac/drones-atual`, sem partições, com um único Parquet, regravado quando a fonte publica outro arquivo.
- Usa o contrato de colunas de `drones` sob o próprio id: `data_validade` é `date`, `peso_maximo_decolagem_kg` é `float64` e as demais colunas são texto.
- O conversor não o declara em `datasets()`: ele é gravado junto com `drones`, e `convert --dataset drones` produz os dois.

## Cuidados de uso

- **Fotografia, não série.** O dataset mostra só o cadastro mais recente; para comparar datas, use `drones`.
- **Dados pessoais.** `nome_operador` e `cpf_cnpj_operador` identificam pessoas físicas (o CPF vem mascarado em parte dos registros); trate como dado pessoal.
- **Peso em escalas diferentes.** A fonte mistura gramas e quilos em `peso_maximo_decolagem_kg` (`250` e `0.25` para o mesmo peso), e o conversor não converte a unidade. Confira os valores extremos antes de somar ou comparar modelos.
- **Cadastros vencidos.** O arquivo traz alguns registros com `data_validade` já passada; filtre pela data se quiser só os válidos.

## Exemplos

Drones por ramo de atividade:

```python
import duckdb

duckdb.sql("""
    SELECT descricao_ramo_atividade, count(*) AS drones
    FROM read_parquet('lake/anac/drones-atual/*.parquet')
    GROUP BY ALL ORDER BY drones DESC
""").show()
```

Cadastros dentro da validade, por tipo de uso:

```python
import duckdb

duckdb.sql("""
    SELECT descricao_tipo_uso, count(*) AS validos
    FROM read_parquet('lake/anac/drones-atual/*.parquet')
    WHERE data_validade >= current_date
    GROUP BY ALL ORDER BY validos DESC
""").show()
```

## Referências

- Página do conjunto de dados: https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/aeronaves/drones-cadastrados
- Servidor de dados abertos da ANAC: https://sistemas.anac.gov.br/dadosabertos/
