---
dataset:
  id: rab-atual
  fonte: anac
  titulo: "Registro Aeronáutico Brasileiro (RAB), cadastro vigente"
  resumo: "Cadastro vigente das aeronaves do Registro Aeronáutico Brasileiro, com marca, proprietário, operador, modelo, fabricante, situação de aeronavegabilidade e cancelamento."
  orgao: Agência Nacional de Aviação Civil (ANAC)
  pagina_oficial: https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/aeronaves/registro-aeronautico-brasileiro
  licenca: "Não informada pela fonte: as páginas de metadados da ANAC não trazem licença (conferido em 2026-11-15)."
  periodicidade: "mensal"
  cobertura: {inicio: "2026-11", fim: "em-curso"}
  unidade: "um registro de aeronave no cadastro vigente"
  granularidade: {espacial: "Brasil (aeronave)", temporal: "cadastro vigente (sem série)"}
  formato_bruto: "CSV, JSON e XLS `dados_aeronaves`, com o mesmo conteúdo; o CSV usa ponto e vírgula como separador"
  lake: {estado: convertido, particoes: [], chave: [], colunas: 37}
  dados_pessoais:
    - {coluna: proprietarios, categoria: "lista em texto JSON com nome, documento (CPF ou CNPJ) e UF dos proprietários"}
    - {coluna: operadores, categoria: "lista em texto JSON com nome, documento (CPF ou CNPJ) e UF dos operadores"}
  eras: []
  revisado_em: '2027-01-01'
  versao_fetcher: 1.0.0
---

# Registro Aeronáutico Brasileiro (RAB), cadastro vigente

## Resumo

Cadastro vigente das aeronaves do Registro Aeronáutico Brasileiro, com marca, proprietário, operador, modelo, fabricante, situação de aeronavegabilidade e cancelamento. Por ser um conjunto sem série, a cobertura registra o início da coleta.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `anac/rab-atual` |
| Órgão | Agência Nacional de Aviação Civil (ANAC) |
| Página oficial | https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/aeronaves/registro-aeronautico-brasileiro |
| Licença | Não informada pela fonte: as páginas de metadados da ANAC não trazem licença (conferido em 2026-11-15). |
| Periodicidade | mensal |
| Cobertura | 2026-11 a em-curso |
| Unidade (uma linha) | um registro de aeronave no cadastro vigente |
| Granularidade | espacial: Brasil (aeronave); temporal: cadastro vigente (sem série) |
| Formato bruto | CSV, JSON e XLS `dados_aeronaves`, com o mesmo conteúdo; o CSV usa ponto e vírgula como separador |
| Estado no lake | convertido |
| Partições | — |
| Chave | — |
| Colunas | 37 |
| Unidades de medida | — |
| Dados pessoais | `proprietarios` (lista em texto JSON com nome, documento (CPF ou CNPJ) e UF dos proprietários); `operadores` (lista em texto JSON com nome, documento (CPF ou CNPJ) e UF dos operadores) |
| Eras | nenhuma |
| Revisado em | 2027-01-01 |
| Versão do fetcher | 1.0.0 |

## Origem e coleta

- O fetcher baixa `Aeronaves/RAB/dados_aeronaves` em CSV, JSON e XLS, e o conversor lê o CSV. A fonte sobrescreve o arquivo a cada atualização; o fetcher guarda cada versão baixada com a data no nome, e o lake tem só a mais recente.
- As fotografias mensais, de 2017-01 em diante, ficam em outro dataset, [`rab`](rab.md).
- A periodicidade "mensal" é a que a página de metadados da ANAC informa para o conjunto inteiro (conferido em 2027-01-01); ela não diz com que frequência o arquivo vigente muda.

## Conteúdo

- Arquivo baixado em 2026-12-31: 35.297 registros e 35.176 marcas distintas (algumas marcas se repetem; `marca_aeronave` não é chave).
- O cadastro inclui aeronaves com a matrícula cancelada: 8.227 registros desse arquivo têm `texto_data_cancelamento`.
- O Parquet tem 37 das 50 colunas do contrato de `rab`. As outras 13 só existem nos arquivos do histórico até 2026-02, como `nome_proprietario` e `nome_operador`; aqui, proprietários e operadores vêm em `proprietarios` e `operadores`, listas em texto JSON.
- `codigo_interdicao` (situação de aeronavegabilidade, `CD_INTERDICAO` na fonte) usa estes códigos (tabela da fonte): `R` reserva de marcas, `N` situação normal, `S` certificado de aeronavegabilidade suspenso, `C` certificado cancelado, `V` certificado vencido, `X` aeronave interditada, `U` aeronave ultraleve (situação normal), `Z` aeronave experimental (situação normal), `P` situação punitiva em vigor, `M` matrícula cancelada.
- Os motivos de suspensão da aeronavegabilidade (tabela da fonte): `1` aeronave avariada por acidentes ou incidentes, `3` pendências judiciais, `4` situação irregular no RAB, `6` situação técnica irregular, `7` não cumprimento de NCIA, `8` CVA vencida.
- As datas de validade e de venda são lidas como `date` (`data_validade_cva`, `data_validade_ca`, `data_venda`), e cada uma tem ao lado uma coluna `texto_data_*` com o valor exatamente como a ANAC publica.
- O texto `null` que a fonte publica no lugar do campo vazio vira valor ausente (nulo) em todas as colunas de texto.

## Variáveis

As descrições são as mesmas de `rab`; as que citam arquivos de outros períodos valem para o histórico mensal.

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `marca_aeronave` | `MARCA` / `MARCAS` | texto | Marca (matrícula) da aeronave: cinco letras sem hífen (`PPCRZ`). | — | — |
| `proprietarios` | `PROPRIETARIOS` | texto | Proprietários da aeronave. Nos arquivos de 2026-03 em diante é uma lista em texto JSON (`[{"NOME":...,"DOCUMENTO":...,"PERCENTUAL":...,"UF":...}]`), com `Indisponível` nos campos que a ANAC não divulga. O texto `null` da fonte vira valor ausente. | — | — |
| `operadores` | `OPERADORES` | texto | Operadores da aeronave, em texto JSON (`[{"NOME":...,"DOCUMENTO":...,"UF":...}]`), nos arquivos de 2026-03 em diante. O texto `null` da fonte vira valor ausente. | — | — |
| `numero_certificado_matricula` | `NR_CERT_MATRICULA` | texto | Número do certificado de matrícula da aeronave. O texto `null` da fonte vira valor ausente. | — | — |
| `numero_serie` | `NR_SERIE` | texto | Número de série da aeronave, como o fabricante o registra; os textos `N/A`, `X`, `--` e outros ficam como a ANAC publica. O texto `null` da fonte vira valor ausente. | — | — |
| `codigo_tipo` | `CD_TIPO` | texto | Código do tipo da aeronave (tipo de uso e de homologação). O texto `null` da fonte vira valor ausente. | — | — |
| `modelo_aeronave` | `DS_MODELO` | texto | Modelo da aeronave. O texto `null` da fonte vira valor ausente. | — | — |
| `nome_fabricante` | `NM_FABRICANTE` | texto | Fabricante da aeronave. O texto `null` da fonte vira valor ausente. | — | — |
| `codigo_cls` | `CD_CLS` | texto | Código CLS que identifica o tipo da aeronave (`L1P`: avião monomotor a pistão...). O texto `null` da fonte vira valor ausente. | — | — |
| `peso_maximo_decolagem_kg` | `NR_PMD` | número | Peso máximo de decolagem da aeronave, em quilogramas. A fonte usa ponto ou vírgula como separador decimal e, em parte das linhas, o ponto como separador de milhar (`2.850` é 2850 kg): um valor em grupos de exatamente três dígitos depois do ponto (`19.449`, `1.234.567`) perde os pontos antes da conversão. Cerca de 0,08% dos valores (2.751 em 3,6 milhões) vêm com a unidade (`200kg`, `318 KG`) ou, em alguns arquivos históricos, com o valor de outra coluna (`CESSNA AIRCRAFT`, `L2J`): não convertem, ficam sem valor e a contagem vai para `quantilica.cast_nulls` (tolerância de 5% por arquivo nesta coluna). O texto `null` da fonte vira valor ausente. | kg | — |
| `codigo_tipo_icao` | `CD_TIPO_ICAO` | texto | Código ICAO do tipo da aeronave (`C172`). O texto `null` da fonte vira valor ausente. | — | — |
| `tripulacao_minima` | `NR_TRIPULACAO_MIN` | texto | Tripulação mínima da aeronave. Em alguns arquivos históricos (2017 a 2022) as colunas vêm deslocadas e a coluna traz o valor de outra (`C750`, `CESSNA AIRCRAFT`); por isso fica como texto. O texto `null` da fonte vira valor ausente. | — | — |
| `passageiros_maximo` | `NR_PASSAGEIROS_MAX` | texto | Número máximo de passageiros da aeronave. Em alguns arquivos históricos (2017 a 2022) as colunas vêm deslocadas e a coluna traz o valor de outra (`C750`, `CESSNA AIRCRAFT`); por isso fica como texto. O texto `null` da fonte vira valor ausente. | — | — |
| `assentos` | `NR_ASSENTOS` | texto | Número de assentos da aeronave. Em alguns arquivos históricos (2017 a 2022) as colunas vêm deslocadas e a coluna traz o valor de outra (`C750`, `CESSNA AIRCRAFT`); por isso fica como texto. O texto `null` da fonte vira valor ausente. | — | — |
| `ano_fabricacao` | `NR_ANO_FABRICACAO` | texto | Ano de fabricação da aeronave. Em alguns arquivos históricos (2017 a 2022) as colunas vêm deslocadas e a coluna traz o valor de outra (`C750`, `CESSNA AIRCRAFT`); por isso fica como texto. O texto `null` da fonte vira valor ausente. | — | — |
| `data_validade_cva` | `DT_VALIDADE_CVA` / `DT_VALIDADE_IAM` | data | Validade do Certificado de Verificação de Aeronavegabilidade (CVA; `DT_VALIDADE_IAM` nos arquivos antigos). A fonte mistura seis formatos: `ddmmaaaa` (`15032026`), `dmmaaaa` (`5032026`) e `dmmaa` (`50326`), em que a planilha perdeu o zero do dia, `ddmmaa` (`150326`), `aaaa-mm-dd 00:00:00` e `dd/mm/aaaa`. Ano de dois dígitos: até 39 é 20aa, a partir de 40 é 19aa (`pivo_ano`; na fonte só aparecem 00 a 19 e 46 a 99). `ABORDO` (a bordo), `ISENTA` e `ISENTO` são siglas da fonte e ficam nulas aqui. Qualquer outro texto que não é data também fica nulo e conta em `quantilica.cast_nulls`: `DSENTA`, `******` e, nos meses em que a fonte desloca as colunas (2017-11 inteiro e parte de 2020-04), o valor de outra coluna, em geral um ano de quatro dígitos. Por causa desses dois meses o limite de falhas desta coluna é 1 (sem teto); nos outros 116 arquivos as falhas são no máximo 0,03% dos valores. O texto original está em `texto_data_validade_cva`. O texto `null` da fonte vira valor ausente. | — | — |
| `texto_data_validade_cva` | `DT_VALIDADE_CVA (texto original)` | texto | Validade do CVA como a ANAC publica, sem leitura: a data em qualquer dos seis formatos de `data_validade_cva`, as siglas (`ABORDO`, `ISENTA`, `ISENTO`) e os textos que não são data. Antes da 0.16.0 esta coluna se chamava `validade_cva`. O conversor a copia da coluna `DT_VALIDADE_CVA` (ou `DT_VALIDADE_IAM`) do arquivo. O texto `null` da fonte vira valor ausente. | — | — |
| `data_validade_ca` | `DT_VALIDADE_CA` | data | Validade do Certificado de Aeronavegabilidade (CA). Os mesmos seis formatos de `data_validade_cva` (`ddmmaaaa`, `dmmaaaa`, `ddmmaa`, `dmmaa`, `aaaa-mm-dd 00:00:00` e `dd/mm/aaaa`); ano de dois dígitos: até 39 é 20aa, a partir de 40 é 19aa (`pivo_ano`; na fonte só aparecem 00 a 24 e 46 a 99). `RESRAB` e `ABORDO` são siglas da fonte e ficam nulas aqui. Qualquer outro texto que não é data (`TPP`, `SAE-XX`, `RESRA`, `DSENTA`...) também fica nulo e conta em `quantilica.cast_nulls`; nos meses de colunas deslocadas na fonte (2017-11 e 2020-04) a coluna traz o valor de outra, e por isso o limite de falhas é 1 (sem teto): nos outros 116 arquivos as falhas são no máximo 0,03% dos valores. O texto original está em `texto_data_validade_ca`. O texto `null` da fonte vira valor ausente. | — | — |
| `texto_data_validade_ca` | `DT_VALIDADE_CA (texto original)` | texto | Validade do CA como a ANAC publica, sem leitura: a data em qualquer dos seis formatos de `data_validade_ca`, as siglas (`RESRAB`, `ABORDO`) e os textos que não são data. Antes da 0.16.0 esta coluna se chamava `validade_ca`. O conversor a copia da coluna `DT_VALIDADE_CA` do arquivo. O texto `null` da fonte vira valor ausente. | — | — |
| `texto_data_cancelamento` | `DT_CANC` | texto | Data do cancelamento da matrícula. A fonte mistura `dd/mm/aaaa`, `dd/mm/aaaa hh:mm`, `aaaa-mm-dd`, `aaaa-mm-dd hh:mm:ss(.fff)` e `ddmmaaaa`; o campo fica como texto. O texto `null` da fonte vira valor ausente. | — | — |
| `descricao_motivo_cancelamento` | `DS_MOTIVO_CANC` | texto | Motivo do cancelamento da matrícula. O texto `null` da fonte vira valor ausente. | — | — |
| `codigo_interdicao` | `CD_INTERDICAO` | texto | Código da interdição da aeronave (`R`: marcas reservadas...). O texto `null` da fonte vira valor ausente. | — | — |
| `descricao_gravame` | `DS_GRAVAME` | texto | Gravame (ônus) registrado sobre a aeronave. O texto `null` da fonte vira valor ausente. | — | — |
| `texto_data_matricula` | `DT_MATRICULA` | texto | Data da matrícula da aeronave, em geral `aaaa-mm-dd hh:mm:ss`; alguns registros trazem texto de outro campo (`RESERVADAS AS MARCAS`), como a fonte publica. O campo fica como texto. O texto `null` da fonte vira valor ausente. | — | — |
| `tipo_pouso` | `TP_POUSO` | texto | Tipo de pouso da aeronave (`POUSO CONVENCIONAL`, `HELICOPTERO`, `ANFIBIO`...). O texto `null` da fonte vira valor ausente. | — | — |
| `numero_motores` | `QT_MOTOR` | inteiro | Número de motores da aeronave. O texto `null` da fonte vira valor ausente. A coluna só existe nos arquivos de 2024 em diante. | — | — |
| `tipo_motor` | `TP_MOTOR` | texto | Tipo de motor da aeronave (`MOTOR CONVENCIONAL`, `MOTOR JATO/TURBOFAN`...). O texto `null` da fonte vira valor ausente. | — | — |
| `tipo_certificado_aeronavegabilidade` | `TP_CA` | texto | Tipo do certificado de aeronavegabilidade (`CA PADRAO`, `CAVE`, `AEV`...). O texto `null` da fonte vira valor ausente. | — | — |
| `codigo_proposito_cave` | `CD_PROPOSITO_CAVE` | texto | Código do propósito do certificado CAVE; pode listar mais de um (`1,2,3,6`). O texto `null` da fonte vira valor ausente. | — | — |
| `nome_proposito_cave` | `NM_PROPOSITO_CAVE` | texto | Nome do propósito do certificado CAVE. O texto `null` da fonte vira valor ausente. | — | — |
| `classificacao_operacional` | `CF_OPERACIONAL` | texto | Regulamento que rege a operação da aeronave (`RBAC 91`, `RBAC 135`, `RBAC 121`...). O texto `null` da fonte vira valor ausente. | — | — |
| `descricao_categoria_homologacao` | `DS_CATEGORIA_HOMOLOGACAO` | texto | Categoria de homologação da aeronave (`NORMAL`, `TRANSPORTE`, `UTILIDADE`...). O texto `null` da fonte vira valor ausente. | — | — |
| `tipo_operacao` | `TP_OPERACAO` | texto | Tipo de operação da aeronave (`PRIVADO`, `PRIVADA`, `PUBLICO ESTADUAL`...); a fonte grafa o mesmo tipo de duas formas. O texto `null` da fonte vira valor ausente. | — | — |
| `data_venda` | `DT_VENDA` | data | Data da venda da aeronave: `ddmmaaaa` (`15032024`, 97% dos valores) ou `ddmmaa` (`150324`, 3%; ano de dois dígitos: até 29 é 20aa, a partir de 30 é 19aa; na fonte só aparecem 00 a 09 e 67 a 99). Valor que não é data (`29022026`, `20252026`, ano `0205`) fica nulo e conta em `quantilica.cast_nulls`. O texto original está em `texto_data_venda`. O texto `null` da fonte vira valor ausente. | — | — |
| `texto_data_venda` | `DT_VENDA (texto original)` | texto | Data da venda como a ANAC publica (`ddmmaaaa` ou `ddmmaa`), sem leitura. O conversor a copia da coluna `DT_VENDA` do arquivo. O texto `null` da fonte vira valor ausente. | — | — |
| `descricao_moeda` | `DS_MOEDA` | texto | Moeda do preço de venda (`BRL`, `USD`...). O texto `null` da fonte vira valor ausente. | — | — |
| `preco_venda` | `NR_PRECO_VENDA` | texto | Preço de venda da aeronave, como a ANAC publica (texto; os valores usam vírgula e ponto de forma inconsistente). O texto `null` da fonte vira valor ausente. | — | — |

## No lake

- Dataset `anac/rab-atual`, sem partições, com um único Parquet, regravado quando a fonte publica outro arquivo.
- Usa o contrato de colunas de `rab` sob o próprio id: `peso_maximo_decolagem_kg` é `float64`, `numero_motores` é `int32`, as três datas são `date` e as demais colunas são texto.
- O conversor não o declara em `datasets()`: ele é gravado junto com `rab`, e `convert --dataset rab` produz os dois.

## Cuidados de uso

- **Fotografia, não série.** O dataset mostra só o cadastro mais recente; para comparar datas, use `rab`.
- **Dados pessoais.** `proprietarios` e `operadores` trazem nome e documento, como a fonte publica, com `Indisponível` nos campos que a ANAC não divulga.
- **Listas em texto JSON.** Para extrair nomes de `proprietarios` e `operadores`, leia o texto como JSON (`json_extract`, no DuckDB).
- **Canceladas no meio das ativas.** Para contar a frota, retire os registros com `texto_data_cancelamento` preenchido.
- **Data e texto.** A sigla (`ABORDO`, `RESRAB`, `ISENTA`) e o valor que não é data ficam nulos na coluna `date` e inteiros na coluna `texto_data_*` ao lado.
- **Números em texto.** `tripulacao_minima`, `passageiros_maximo`, `assentos` e `ano_fabricacao` são texto, como em `rab`; converta com `TRY_CAST`.

## Exemplos

Aeronaves sem cancelamento, por tipo de motor:

```python
import duckdb

duckdb.sql("""
    SELECT tipo_motor, count(*) AS aeronaves
    FROM read_parquet('lake/anac/rab-atual/*.parquet')
    WHERE texto_data_cancelamento IS NULL
    GROUP BY ALL ORDER BY aeronaves DESC
""").show()
```

Aeronaves com peso máximo de decolagem acima de 5.700 kg:

```python
import duckdb

duckdb.sql("""
    SELECT marca_aeronave, modelo_aeronave, nome_fabricante, peso_maximo_decolagem_kg
    FROM read_parquet('lake/anac/rab-atual/*.parquet')
    WHERE peso_maximo_decolagem_kg > 5700
    ORDER BY peso_maximo_decolagem_kg DESC
    LIMIT 20
""").show()
```

## Referências

- Página do conjunto de dados: https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/aeronaves/registro-aeronautico-brasileiro
- Servidor de dados abertos da ANAC: https://sistemas.anac.gov.br/dadosabertos/
