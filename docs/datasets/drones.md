---
dataset:
  id: drones
  fonte: anac
  titulo: "Drones cadastrados (SISANT), histórico mensal"
  resumo: "Fotografias mensais do cadastro de aeronaves não tripuladas do SISANT, com código, validade, operador, fabricante, modelo, peso e ramo de atividade."
  orgao: Agência Nacional de Aviação Civil (ANAC)
  pagina_oficial: https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/aeronaves/drones-cadastrados
  licenca: "Não informada pela fonte: as páginas de metadados da ANAC não trazem licença (conferido em 2026-11-15)."
  periodicidade: "diária (arquivo vigente); histórico mensal"
  cobertura: {inicio: "2022-08", fim: "em-curso"}
  unidade: "um drone cadastrado, na fotografia de um mês"
  granularidade: {espacial: "Brasil (aeronave não tripulada)", temporal: "mês"}
  formato_bruto: "CSV (e JSON) `SISANT_<MM><AAAA>` mensal e `SISANT.csv` vigente, separador ponto e vírgula, aspas duplas em todos os campos, primeira linha \"Atualizado em: AAAA-MM-DD\""
  lake: {estado: convertido, particoes: [ano, mes], chave: [], colunas: 10}
  dados_pessoais: 
    - {coluna: nome_operador, categoria: "nome da pessoa física ou razão social"}
    - {coluna: cpf_cnpj_operador, categoria: "CPF (mascarado em parte) ou CNPJ"}
  eras: []
  revisado_em: '2026-12-17'
  versao_fetcher: 0.12.6
---

# Drones cadastrados (SISANT), histórico mensal

## Resumo

Fotografias mensais do cadastro de aeronaves não tripuladas do SISANT, com código, validade, operador, fabricante, modelo, peso e ramo de atividade.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `anac/drones` |
| Órgão | Agência Nacional de Aviação Civil (ANAC) |
| Página oficial | https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/aeronaves/drones-cadastrados |
| Licença | Não informada pela fonte: as páginas de metadados da ANAC não trazem licença (conferido em 2026-11-15). |
| Periodicidade | diária (arquivo vigente); histórico mensal |
| Cobertura | 2022-08 a em-curso |
| Unidade (uma linha) | um drone cadastrado, na fotografia de um mês |
| Granularidade | espacial: Brasil (aeronave não tripulada); temporal: mês |
| Formato bruto | CSV (e JSON) `SISANT_<MM><AAAA>` mensal e `SISANT.csv` vigente, separador ponto e vírgula, aspas duplas em todos os campos, primeira linha "Atualizado em: AAAA-MM-DD" |
| Estado no lake | convertido |
| Partições | `ano`, `mes` |
| Chave | — |
| Colunas | 10 |
| Unidades de medida | — |
| Dados pessoais | `nome_operador` (nome da pessoa física ou razão social); `cpf_cnpj_operador` (CPF (mascarado em parte) ou CNPJ) |
| Eras | nenhuma |
| Revisado em | 2026-12-17 |
| Versão do fetcher | 0.12.6 |

## Origem e coleta

- O fetcher baixa o histórico `Aeronaves/drones cadastrados/Historico/SISANT_<MM><AAAA>.csv` (2022-08 em diante) e o cadastro vigente `SISANT.csv`.
- O histórico mensal grava no dataset `drones` (partições `ano` e `mes`); o cadastro vigente, sem período, grava em `drones-atual`, que o conversor não declara em `datasets()` e que usa o contrato de `drones` sob o próprio id (mesmas 10 colunas e mesmos tipos).
- Os arquivos começam com uma linha de preâmbulo "Atualizado em: AAAA-MM-DD" antes do cabeçalho; o conversor a descarta.
- Conferido em 2026-11-15: 2022-08 e 2024-10 (histórico) e o cadastro vigente (193.458 linhas) têm as mesmas 10 colunas.
- Os dados vêm do SISANT, onde se cadastram as aeronaves não tripuladas de uso recreativo (aeromodelos) e não recreativo, conforme o RBAC-E 94.

## Conteúdo

- Amostra local de 261.480 linhas em 2 arquivo(s) Parquet, convertida em 2026-11-15 com o fetcher 0.9.0; a amostra não cobre toda a série publicada e foi gravada antes do contrato de colunas tipado.
- Amostras do histórico: 2022-08 (CSV com 100.456 registros) e 2024-10 (169.556); o cadastro vigente em 2026-11-15 tinha 193.458 registros.
- São 10 colunas, todas descritas na tabela de variáveis. `data_validade` é `date` (a fonte publica `dd/mm/aaaa`); `peso_maximo_decolagem_kg` é `float64`, em quilogramas; as demais são texto.
- `descricao_tipo_uso` vale `Básico` ou `Avançado`; `cpf_cnpj_operador` vem com prefixo `CPF:` ou `CNPJ:` e, em parte dos registros, com o CPF mascarado (`CPF: ****809.518***`); o prefixo e a máscara ficam como a ANAC publica.
- O texto `null` que a fonte publica no lugar do campo vazio vira valor ausente (nulo) em `codigo_aeronave`, `descricao_tipo_uso`, `descricao_ramo_atividade` e `numero_serie` (nesta última, também `NULL`).
- A fonte mistura unidades e separadores no peso: o mesmo peso aparece como `250` (em gramas) e como `0.25` (em quilos), com ponto ou vírgula como separador decimal. O conversor aceita os dois separadores, mas não converte a unidade: o valor fica como veio, e um mesmo modelo pode ter pesos em escalas diferentes.
- [`drones-atual`](drones-atual.md) é o cadastro vigente, uma fotografia sem período, com as mesmas colunas e tipos.

## Variáveis

As descrições vêm da página de metadados do conjunto no portal da ANAC (10 de 10 colunas); as demais ficam como "Sem descrição oficial".

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `codigo_aeronave` | `CODIGO_AERONAVE` | texto | Código de registro da aeronave não tripulada no SISANT (`PR-973096474`). O texto `null` da fonte vira valor ausente. | — | 2022-08 a 2026-11 |
| `data_validade` | `DATA_VALIDADE` | data | Data de validade do cadastro da aeronave. | — | 2022-08 a 2026-11 |
| `nome_operador` | `OPERADOR` | texto | Nome do operador da aeronave, como a ANAC publica (pode vir mascarado com `*`). | — | 2022-08 a 2026-11 |
| `cpf_cnpj_operador` | `CPF_CNPJ` | texto | CPF ou CNPJ do operador, com o prefixo `CPF:` ou `CNPJ:` e mascarado como a ANAC publica (`CPF: ****809.518***`). | — | 2022-08 a 2026-11 |
| `descricao_tipo_uso` | `TIPO_USO` | texto | Tipo de uso da aeronave: `Básico` ou `Avançado`. O texto `null` da fonte vira valor ausente. | — | 2022-08 a 2026-11 |
| `nome_fabricante` | `FABRICANTE` | texto | Fabricante da aeronave, como o operador informou. | — | 2022-08 a 2026-11 |
| `modelo_aeronave` | `MODELO` | texto | Modelo da aeronave, como o operador informou. | — | 2022-08 a 2026-11 |
| `numero_serie` | `NUMERO_SERIE` | texto | Número de série da aeronave, como o operador informou. Os textos `null` e `NULL` da fonte viram valor ausente. | — | 2022-08 a 2026-11 |
| `peso_maximo_decolagem_kg` | `PESO_MAXIMO_DECOLAGEM_KG` | número | Peso máximo de decolagem, em quilogramas. A fonte mistura as unidades (`250` e `0.25` para o mesmo peso) e o separador decimal (`.` ou `,`); os valores ficam como vieram. | kg | 2022-08 a 2026-11 |
| `descricao_ramo_atividade` | `RAMO_ATIVIDADE` | texto | Ramo de atividade do uso da aeronave (`Recreativo`, `Aeropublicidade`...). O texto `null` da fonte vira valor ausente. | — | 2022-08 a 2026-11 |
## No lake

- Dataset `anac/drones`, particionado por `ano`, `mes`; um Parquet por arquivo de origem. O cadastro vigente grava em `anac/drones-atual`, sem partições, com o mesmo contrato de colunas.
- O Parquet é tipado desde o contrato de colunas (`schema_version` 2): o conversor renomeia as colunas, converte `data_validade` para `date` e `peso_maximo_decolagem_kg` para `float64` e mantém as demais como texto. Os nomes mudaram em relação ao lake anterior, que guardava os cabeçalhos da fonte e tudo como texto: `CODIGO_AERONAVE` vira `codigo_aeronave`, `OPERADOR` vira `nome_operador`, `CPF_CNPJ` vira `cpf_cnpj_operador`, `TIPO_USO` vira `descricao_tipo_uso` e `PESO_MAXIMO_DECOLAGEM_KG` vira `peso_maximo_decolagem_kg`. O mapa completo de renomeação está no CHANGELOG do fetcher. Quem lê o lake antigo precisa reconstruir a fonte: não basta reconverter por cima.
- O conversor escolhe um arquivo por conteúdo (CSV antes de JSON antes de XLS, salvo grupos que preferem JSON) e confere o cabeçalho contra o contrato: uma coluna que o contrato não declara recusa o arquivo.
- Colunas que repetem a partição (`ano`, `mes`) saem do Parquet; o valor fica no caminho.

## Cuidados de uso

- **Dados pessoais.** `nome_operador` e `cpf_cnpj_operador` identificam pessoas físicas (o CPF vem mascarado em parte dos registros); trate como dado pessoal.
- **Peso em escalas diferentes.** `peso_maximo_decolagem_kg` é numérico, mas a fonte mistura gramas e quilos (`250` e `0.25`); um valor como `250` pode ser gramas e `0.25`, quilos do mesmo peso. Confira os valores extremos antes de somar ou comparar entre modelos.
- **CPF e CNPJ com prefixo e máscara.** `cpf_cnpj_operador` guarda o texto como a ANAC publica (`CPF: ...` ou `CNPJ: ...`, com parte dos dígitos substituída por `*`); para separar pessoas físicas de jurídicas, use o prefixo.
- **Texto `null`.** Vira valor ausente nas colunas em que a fonte o usa; `nome_fabricante`, `modelo_aeronave` e `nome_operador` ficam como o operador informou.
- **Validade.** `data_validade` é `date`; o filtro por data compara com datas, não com texto.

## Exemplos

Linhas por mês de partição:

```python
import duckdb

duckdb.sql("""
    SELECT ano, mes, count(*) AS linhas
    FROM read_parquet('lake/anac/drones/**/*.parquet', hive_partitioning = true, union_by_name = true)
    GROUP BY ALL ORDER BY ano, mes
""").show()
```

Drones do cadastro vigente com cadastro vencido, por ramo de atividade:

```python
import duckdb

duckdb.sql("""
    SELECT descricao_ramo_atividade, count(*) AS vencidos
    FROM read_parquet('lake/anac/drones-atual/*.parquet')
    WHERE data_validade < current_date
    GROUP BY ALL ORDER BY vencidos DESC
""").show()
```

Peso máximo de decolagem por fabricante, só com pesos plausíveis em quilogramas (`codigo_aeronave` identifica o drone; os valores em gramas ficam de fora):

```python
import duckdb

duckdb.sql("""
    SELECT nome_fabricante, count(DISTINCT codigo_aeronave) AS drones,
           median(peso_maximo_decolagem_kg) AS peso_mediano_kg
    FROM read_parquet('lake/anac/drones-atual/*.parquet')
    WHERE peso_maximo_decolagem_kg BETWEEN 0.05 AND 100
    GROUP BY ALL ORDER BY drones DESC
    LIMIT 10
""").show()
```

## Referências

- Página do conjunto de dados: https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/aeronaves/drones-cadastrados
- Servidor de dados abertos da ANAC: https://sistemas.anac.gov.br/dadosabertos/
