---
dataset:
  id: ocorrencias
  fonte: anac
  titulo: "Ocorrências aeronáuticas (CENIPA)"
  resumo: "Ocorrências aeronáuticas (acidentes e incidentes graves) enviadas pelo CENIPA à ANAC, com local, aeronave, operador, tipo, fase da operação, danos e lesões."
  orgao: Agência Nacional de Aviação Civil (ANAC)
  pagina_oficial: https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/seguranca-operacional/ocorrencias-aeronauticas
  licenca: "Não informada pela fonte: as páginas de metadados da ANAC não trazem licença (conferido em 2026-11-15)."
  periodicidade: "diária"
  cobertura: {inicio: "1959-01", fim: "em-curso"}
  unidade: "uma aeronave envolvida em uma ocorrência aeronáutica (o número da ocorrência se repete)"
  granularidade: {espacial: "local da ocorrência (município, UF, coordenadas)", temporal: "data da ocorrência"}
  formato_bruto: "CSV (e JSON) único `V_OCORRENCIA_AMPLA`, separador ponto e vírgula, atualizado diariamente"
  lake: {estado: convertido, particoes: [], chave: [], colunas: 45}
  dados_pessoais: nenhum
  eras: []
  revisado_em: '2026-12-17'
  versao_fetcher: 0.12.6
---

# Ocorrências aeronáuticas (CENIPA)

## Resumo

Ocorrências aeronáuticas (acidentes e incidentes graves) enviadas pelo CENIPA à ANAC, com local, aeronave, operador, tipo, fase da operação, danos e lesões.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `anac/ocorrencias` |
| Órgão | Agência Nacional de Aviação Civil (ANAC) |
| Página oficial | https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/seguranca-operacional/ocorrencias-aeronauticas |
| Licença | Não informada pela fonte: as páginas de metadados da ANAC não trazem licença (conferido em 2026-11-15). |
| Periodicidade | diária |
| Cobertura | 1959-01 a em-curso |
| Unidade (uma linha) | uma aeronave envolvida em uma ocorrência aeronáutica (o número da ocorrência se repete) |
| Granularidade | espacial: local da ocorrência (município, UF, coordenadas); temporal: data da ocorrência |
| Formato bruto | CSV (e JSON) único `V_OCORRENCIA_AMPLA`, separador ponto e vírgula, atualizado diariamente |
| Estado no lake | convertido |
| Partições | — |
| Chave | — |
| Colunas | 45 |
| Unidades de medida | — |
| Dados pessoais | nenhum |
| Eras | nenhuma |
| Revisado em | 2026-12-17 |
| Versão do fetcher | 0.12.6 |

## Origem e coleta

- O fetcher baixa `Seguranca Operacional/Ocorrencia/V_OCORRENCIA_AMPLA.csv` (e o JSON); a ANAC sobrescreve o arquivo a cada atualização.
- Conferido em 2026-11-15: 5.021 linhas e 45 colunas, de 1959-01-11 a 2024-06-22 em `Data_da_Ocorrencia`.
- A fonte descreve o conjunto como as ocorrências enviadas pela Força Aérea Brasileira, por meio do CENIPA, acrescidas de informações enriquecidas pela ANAC.

## Conteúdo

- Amostra local de 5.021 linhas em 1 arquivo(s) Parquet, convertida em 2026-11-15 com o fetcher 0.9.0; a amostra não cobre toda a série publicada e foi gravada antes do contrato de colunas tipado.
- `classificacao_ocorrencia` vale `Acidente` (3.704) ou `Incidente Grave` (1.317).
- `data_ocorrencia` é `date` e `hora_ocorrencia` é `time`, as duas em UTC, segundo a fonte; parte das horas vem sem os segundos (`14:30`) e é lida do mesmo jeito.
- 5.021 linhas para 4.301 números de ocorrência distintos (3.291 fichas): o mesmo número de ocorrência aparece em mais de uma linha, e há linhas repetidas por inteiro; `numero_ocorrencia` não é chave.
- As colunas de lesões (fatais, graves, leves, ilesos e desconhecidas, por tripulantes, passageiros e terceiros) são contagens e têm o prefixo `quantidade_` (`quantidade_tripulantes_fatais`, `quantidade_passageiros_ilesos`...), tipo `int32`; `quantidade_assentos` também é `int32`.
- `latitude` e `longitude` são `float64`, em graus decimais, e `peso_maximo_decolagem_kg` é `float64`, em quilogramas. Alguns valores de latitude e longitude vêm fora do intervalo válido (por exemplo `-121202`, que está fora de -90 a 90): ficam como a fonte publica.
- `considerada_no_psso` é lógica (`bool`): a fonte publica `verdadeiro` ou `falso`.
- O texto `null` que a fonte publica no lugar do campo vazio vira valor ausente (nulo) em todas as colunas em que aparece, inclusive nas numéricas, na hora e nos textos.

## Variáveis

As descrições vêm da página de metadados do conjunto no portal da ANAC (45 de 45 colunas); as demais ficam como "Sem descrição oficial".

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `numero_ocorrencia` | `Numero_da_Ocorrencia` | texto | Número da ocorrência aeronáutica no CENIPA. | — | — |
| `numero_ficha` | `Numero_da_Ficha` | texto | Número da ficha cadastrada pelo CENIPA para a ocorrência (`A-100/CENIPA/2019`). O texto `null` da fonte vira valor ausente. | — | — |
| `nome_operador_padronizado` | `Operador_Padronizado` | texto | Nome do operador (empresa) responsável pela aeronave na época da ocorrência, padronizado pelo CENIPA. O texto `null` da fonte vira valor ausente. | — | — |
| `classificacao_ocorrencia` | `Classificacao_da_Ocorrencia` | texto | Classificação da ocorrência aeronáutica: `Acidente` ou `Incidente Grave`. | — | — |
| `data_ocorrencia` | `Data_da_Ocorrencia` | data | Data da ocorrência, em UTC. | — | — |
| `hora_ocorrencia` | `Hora_da_Ocorrencia` | hora | Hora da ocorrência, em UTC; parte das horas vem sem os segundos (`14:30`). | — | — |
| `nome_municipio` | `Municipio` | texto | Município do local da ocorrência, quando se aplica. O texto `null` da fonte vira valor ausente. | — | — |
| `sigla_uf` | `UF` | texto | Sigla da UF do local da ocorrência, quando se aplica; também traz `Indeterminado` em 655 registros. O texto `null` da fonte vira valor ausente. | — | — |
| `nome_regiao` | `Regiao` | texto | Região do país da UF do local da ocorrência (`Sudeste`, `Centro-Oeste`...). O texto `null` da fonte vira valor ausente. | — | — |
| `descricao_tipo_ocorrencia` | `Descricao_do_Tipo` | texto | Descrição do tipo da ocorrência. O texto `null` da fonte vira valor ausente. | — | — |
| `codigo_icao_aerodromo` | `ICAO` | texto | Código ICAO do aeródromo onde houve a ocorrência; também traz `Fora de Aeródromo`, `Aeródromo não cadastrado` e `APUA` (área de pouso utilizada em operação aeroagrícola). O texto `null` da fonte vira valor ausente. | — | — |
| `latitude` | `Latitude` | número | Latitude do local da ocorrência, em graus decimais; alguns valores vêm fora do intervalo de -90 a 90 (por exemplo `-121202`), como a fonte os publica. | graus | — |
| `longitude` | `Longitude` | número | Longitude do local da ocorrência, em graus decimais; alguns valores vêm fora do intervalo de -180 a 180, como a fonte os publica. | graus | — |
| `tipo_aerodromo` | `Tipo_de_Aerodromo` | texto | Tipo do aeródromo da ocorrência, quando se aplica (`Público`, `Privado`, `APUA`, `Aeródromo Militar`). O texto `null` da fonte vira valor ausente. | — | — |
| `descricao_historico` | `Historico` | texto | Texto livre que descreve a ocorrência. O texto `null` da fonte vira valor ausente. | — | — |
| `marca_aeronave` | `Matricula` | texto | Matrícula (marca) da aeronave da ocorrência, sem o hífen (`PPGOB`); `*****` quando a fonte omite. | — | — |
| `categoria_aeronave` | `Categoria_da_Aeronave` | texto | Categoria da aeronave da ocorrência. O texto `null` da fonte vira valor ausente. | — | — |
| `nome_operador` | `Operador` | texto | Operador da aeronave da ocorrência, como o CENIPA publica. O texto `null` da fonte vira valor ausente. | — | — |
| `tipo_ocorrencia_adrep` | `Tipo_de_Ocorrencia` | texto | Tipo da ocorrência pela taxonomia ADREP (sigla de três a sete letras). O texto `null` da fonte vira valor ausente. | — | — |
| `fase_operacao` | `Fase_da_Operacao` | texto | Fase da operação da aeronave no momento da ocorrência (`Pouso`, `Decolagem`, `Em rota`...). O texto `null` da fonte vira valor ausente. | — | — |
| `tipo_operacao` | `Operacao` | texto | Tipo de operação da aeronave no momento da ocorrência (`Voo Privado`, `Operação Agrícola`...). O texto `null` da fonte vira valor ausente. | — | — |
| `descricao_danos_aeronave` | `Danos_a_Aeronave` | texto | Danos à aeronave (`Substancial`, `Leve`, `Destruída`, `Nenhum`, `Desconhecida`). O texto `null` da fonte vira valor ausente. | — | — |
| `codigo_icao_aerodromo_destino` | `Aerodromo_de_Destino` | texto | Indicador de localidade ICAO do aeródromo de destino da aeronave; `XXXX`, `ZZZZ`, `****` e `NI` são marcadores da fonte e ficam como vieram. O texto `null` da fonte vira valor ausente. | — | — |
| `codigo_icao_aerodromo_origem` | `Aerodromo_de_Origem` | texto | Indicador de localidade ICAO do aeródromo de origem da aeronave; `XXXX`, `ZZZZ`, `****` e `NI` são marcadores da fonte e ficam como vieram. O texto `null` da fonte vira valor ausente. | — | — |
| `quantidade_tripulantes_fatais` | `Lesoes_Fatais_Tripulantes` | inteiro | Número de tripulantes com lesões fatais. | — | — |
| `quantidade_passageiros_fatais` | `Lesoes_Fatais_Passageiros` | inteiro | Número de passageiros com lesões fatais. | — | — |
| `quantidade_terceiros_fatais` | `Lesoes_Fatais_Terceiros` | inteiro | Número de terceiros com lesões fatais causadas pela aeronave. | — | — |
| `quantidade_tripulantes_graves` | `Lesoes_Graves_Tripulantes` | inteiro | Número de tripulantes com lesões graves. | — | — |
| `quantidade_passageiros_graves` | `Lesoes_Graves_Passageiros` | inteiro | Número de passageiros com lesões graves. | — | — |
| `quantidade_terceiros_graves` | `Lesoes_Graves_Terceiros` | inteiro | Número de terceiros com lesões graves causadas pela aeronave. | — | — |
| `quantidade_tripulantes_leves` | `Lesoes_Leves_Tripulantes` | inteiro | Número de tripulantes com lesões leves. | — | — |
| `quantidade_passageiros_leves` | `Lesoes_Leves_Passageiros` | inteiro | Número de passageiros com lesões leves. | — | — |
| `quantidade_terceiros_leves` | `Lesoes_Leves_Terceiros` | inteiro | Número de terceiros com lesões leves causadas pela aeronave. | — | — |
| `quantidade_tripulantes_ilesos` | `Ilesos_Tripulantes` | inteiro | Número de tripulantes ilesos. | — | — |
| `quantidade_passageiros_ilesos` | `Ilesos_Passageiros` | inteiro | Número de passageiros ilesos. | — | — |
| `quantidade_tripulantes_lesao_desconhecida` | `Lesoes_Desconhecidas_Tripulantes` | inteiro | Número de tripulantes com lesão de gravidade desconhecida. | — | — |
| `quantidade_passageiros_lesao_desconhecida` | `Lesoes_Desconhecidas_Passageiros` | inteiro | Número de passageiros com lesão de gravidade desconhecida. | — | — |
| `quantidade_terceiros_lesao_desconhecida` | `Lesoes_Desconhecidas_Terceiros` | inteiro | Número de terceiros com lesão de gravidade desconhecida. | — | — |
| `modelo_aeronave` | `Modelo` | texto | Modelo da aeronave (`EMB-202`). O texto `null` da fonte vira valor ausente. | — | — |
| `codigo_cls` | `CLS` | texto | Código que identifica o tipo da aeronave (`L1P`: avião monomotor a pistão...). O texto `null` da fonte vira valor ausente. | — | — |
| `codigo_tipo_icao` | `Tipo_ICAO` | texto | Código ICAO do tipo da aeronave (`PA34`); `ZZZZ` quando não há código. O texto `null` da fonte vira valor ausente. | — | — |
| `peso_maximo_decolagem_kg` | `PMD` | número | Peso máximo de decolagem da aeronave, em quilogramas; valores inteiros na fonte. | kg | — |
| `quantidade_assentos` | `Numero_de_Assentos` | inteiro | Quantidade de assentos da aeronave. | — | — |
| `nome_fabricante` | `Nome_do_Fabricante` | texto | Nome do fabricante da aeronave. O texto `null` da fonte vira valor ausente. | — | — |
| `considerada_no_psso` | `PSSO` | lógico | Indica se a ocorrência entra nos indicadores do Programa de Supervisão da Segurança Operacional (PSSO) da ANAC. | — | — |
## No lake

- Dataset `anac/ocorrencias`, sem partições; um Parquet por arquivo de origem (1 na amostra).
- O Parquet é tipado desde o contrato de colunas (`schema_version` 2): o conversor renomeia as colunas e converte cada uma para o tipo da tabela de variáveis (`date`, `time`, `int32`, `float64`, `bool` e texto). Os nomes mudaram em relação ao lake anterior, que guardava os cabeçalhos da fonte e tudo como texto: `Numero_da_Ocorrencia` vira `numero_ocorrencia`, `Data_da_Ocorrencia` vira `data_ocorrencia`, `Hora_da_Ocorrencia` vira `hora_ocorrencia`, `Matricula` vira `marca_aeronave`, `Lesoes_Fatais_Tripulantes` vira `quantidade_tripulantes_fatais` e `PSSO` vira `considerada_no_psso`. O mapa completo de renomeação está no CHANGELOG do fetcher. Quem lê o lake antigo precisa reconstruir a fonte: não basta reconverter por cima.
- O conversor escolhe um arquivo por conteúdo (CSV antes de JSON antes de XLS, salvo grupos que preferem JSON) e confere o cabeçalho contra o contrato: uma coluna que o contrato não declara recusa o arquivo.
- Colunas que repetem a partição (`ano`, `mes`) saem do Parquet; o valor fica no caminho.

## Cuidados de uso

- **Contagens são números.** As colunas `quantidade_*` (lesões, ilesos e assentos) são `int32` e `peso_maximo_decolagem_kg` é `float64`; o texto `null` da fonte é valor ausente, e não zero. Some com `sum` e trate o nulo conforme a pergunta.
- **Data e hora em UTC.** `data_ocorrencia` e `hora_ocorrencia` são colunas separadas, ambas em UTC; para obter o horário local, combine as duas e converta pelo fuso do local da ocorrência.
- **Coordenadas fora do intervalo.** `latitude` e `longitude` trazem alguns valores impossíveis (por exemplo `-121202`), como a fonte publica; filtre latitude entre -90 e 90 e longitude entre -180 e 180 antes de mapear.
- **Não é chave.** `numero_ocorrencia` se repete (uma linha por aeronave envolvida) e há linhas repetidas por inteiro; veja Conteúdo.
- **A fonte documenta campos que o arquivo não traz.** A página de metadados lista `CPF_CNPJ` do operador e `Ilícito`, que não existem nas 45 colunas do CSV conferido.

## Exemplos

Contagem de linhas e de valores distintos de `numero_ocorrencia`:

```python
import duckdb

duckdb.sql("""
    SELECT count(*) AS linhas, count(DISTINCT numero_ocorrencia) AS distintos
    FROM read_parquet('lake/anac/ocorrencias/*.parquet', union_by_name = true)
""").show()
```

Ocorrências e vítimas fatais por ano (`data_ocorrencia` é `date`; as contagens são `int32` e os nulos entram como zero):

```python
import duckdb

duckdb.sql("""
    SELECT year(data_ocorrencia) AS ano,
           count(DISTINCT numero_ocorrencia) AS ocorrencias,
           sum(coalesce(quantidade_tripulantes_fatais, 0)
               + coalesce(quantidade_passageiros_fatais, 0)
               + coalesce(quantidade_terceiros_fatais, 0)) AS fatais
    FROM read_parquet('lake/anac/ocorrencias/*.parquet', union_by_name = true)
    GROUP BY ALL ORDER BY ano DESC
""").show()
```

Ocorrências com coordenadas válidas, para um mapa (descarta as que estão fora do intervalo):

```python
import duckdb

duckdb.sql("""
    SELECT numero_ocorrencia, data_ocorrencia, hora_ocorrencia, latitude, longitude
    FROM read_parquet('lake/anac/ocorrencias/*.parquet', union_by_name = true)
    WHERE latitude BETWEEN -90 AND 90 AND longitude BETWEEN -180 AND 180
""").show()
```

## Referências

- Página do conjunto de dados: https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/seguranca-operacional/ocorrencias-aeronauticas
- Servidor de dados abertos da ANAC: https://sistemas.anac.gov.br/dadosabertos/
