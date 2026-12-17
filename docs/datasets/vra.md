---
dataset:
  id: vra
  fonte: anac
  titulo: "Voo Regular Ativo (VRA)"
  resumo: "Etapas de voos regulares do transporte aéreo, uma linha por etapa, com partida e chegada previstas e realizadas e a situação do voo (realizado ou cancelado)."
  orgao: Agência Nacional de Aviação Civil (ANAC)
  pagina_oficial: https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/voos-e-operacoes-aereas/voo-regular-ativo-vra
  licenca: "Não informada pela fonte: as páginas de metadados da ANAC não trazem licença (conferido em 2026-11-15)."
  periodicidade: "mensal; arquivo mensal com cerca de 2 meses de defasagem"
  cobertura: {inicio: "2000-01", fim: "em-curso"}
  unidade: "uma etapa de voo regular prevista para o mês (ou realizada, se não prevista)"
  granularidade: {espacial: "Brasil (etapa entre dois aeródromos)", temporal: "mês"}
  formato_bruto: "CSV (e JSON) mensal `VRA_<AAAA><M>.csv`, separador ponto e vírgula; um arquivo por mês desde 2000-01, exceto 2014-06 e 2014-07"
  lake: {estado: convertido, particoes: [ano, mes], chave: [], colunas: 12}
  dados_pessoais: nenhum
  eras: []
  revisado_em: '2026-12-17'
  versao_fetcher: 0.12.6
---

# Voo Regular Ativo (VRA)

## Resumo

Etapas de voos regulares do transporte aéreo, uma linha por etapa, com partida e chegada previstas e realizadas e a situação do voo (realizado ou cancelado).

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `anac/vra` |
| Órgão | Agência Nacional de Aviação Civil (ANAC) |
| Página oficial | https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/voos-e-operacoes-aereas/voo-regular-ativo-vra |
| Licença | Não informada pela fonte: as páginas de metadados da ANAC não trazem licença (conferido em 2026-11-15). |
| Periodicidade | mensal; arquivo mensal com cerca de 2 meses de defasagem |
| Cobertura | 2000-01 a em-curso |
| Unidade (uma linha) | uma etapa de voo regular prevista para o mês (ou realizada, se não prevista) |
| Granularidade | espacial: Brasil (etapa entre dois aeródromos); temporal: mês |
| Formato bruto | CSV (e JSON) mensal `VRA_<AAAA><M>.csv`, separador ponto e vírgula; um arquivo por mês desde 2000-01, exceto 2014-06 e 2014-07 |
| Estado no lake | convertido |
| Partições | `ano`, `mes` |
| Chave | — |
| Colunas | 12 |
| Unidades de medida | — |
| Dados pessoais | nenhum |
| Eras | nenhuma |
| Revisado em | 2026-12-17 |
| Versão do fetcher | 0.12.6 |

## Origem e coleta

- O fetcher baixa um arquivo por mês de `Voos e operações aéreas/Voo Regular Ativo (VRA)/<ano>/<mês>/` no servidor de dados abertos da ANAC; o catálogo cobre 2000-01 em diante e pula 2014-06 e 2014-07, meses sem publicação.
- Cada mês sai em CSV e em JSON, com o mesmo conteúdo; o conversor lê o CSV.
- Conferido em 2026-11-15: arquivos de 2000-01, 2010-06, 2017-01 e 2025-06 têm as mesmas 12 colunas.
- Segundo a fonte, o conjunto combina os voos planejados (do conjunto "Registro de serviços aéreos") com os voos realizados e, desde abril de 2020, os voos realizados vêm do conjunto "Dados Estatísticos do Transporte Aéreo"; a situação do voo é derivada do cruzamento das duas bases.

## Conteúdo

- Amostra local de 348.995 linhas em 4 arquivo(s) Parquet, convertida em 2026-11-15 com o fetcher 0.9.0 (lake anterior ao contrato de colunas); a amostra não cobre toda a série publicada. As contagens abaixo vêm dessa amostra e valem para o conteúdo, não para o esquema.
- Cada mês se refere às etapas com decolagem prevista no mês ou, para etapas não previstas, às decolagens realizadas no mês (nota da fonte).
- `situacao_voo` traz `REALIZADO` ou `CANCELADO` nas amostras (2025-06: 78.810 e 2.164 de 80.974 etapas).
- `codigo_tipo_linha` na amostra de 2025-06: `N` (65.474), `I` (12.454), `G` (1.761), `C` (1.238) e 47 nulos; a fonte não publica a legenda.
- `codigo_justificativa` vale `N/A` em todas as linhas das amostras examinadas.
- As quatro colunas de data e hora (`data_hora_partida_prevista`, `data_hora_partida_real`, `data_hora_chegada_prevista`, `data_hora_chegada_real`) são `timestamp` sem fuso, em horário de Brasília (UTC-3, como na fonte). A fonte grava as datas em dois formatos, `dd/mm/aaaa hh:mm` nos meses antigos e `aaaa-mm-dd hh:mm:ss` (às vezes com fração de segundo) nos recentes; o conversor aceita os dois.
- Os demais campos (`codigo_icao_empresa`, `numero_voo`, `codigo_digito_identificador`, `codigo_tipo_linha`, `codigo_icao_origem`, `codigo_icao_destino`, `situacao_voo`, `codigo_justificativa`) são texto.

## Variáveis

As descrições vêm da página de metadados do conjunto no portal da ANAC (11 de 12 colunas); as demais ficam como "Sem descrição oficial".

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `codigo_icao_empresa` | `ICAO Empresa Aérea` | texto | Designador ICAO de três letras da empresa aérea do voo (`AZU`). | — | 2000-01 a 2026-09 |
| `numero_voo` | `Número Voo` | texto | Número do voo, como texto: os zeros à esquerda são parte do valor (`0962`). | — | 2000-01 a 2026-09 |
| `codigo_digito_identificador` | `Código Autorização (DI)` | texto | Dígito identificador (DI) da autorização da etapa do voo: um caractere de `0` a `9`. | — | 2000-01 a 2026-09 |
| `codigo_tipo_linha` | `Código Tipo Linha` | texto | Código do tipo de linha da etapa do voo (`N`, `I`, `R`, `E`, `G`, `C`, `L`...); a ANAC não publica a legenda. `X` fica como a fonte publica. | — | 2000-01 a 2026-09 |
| `codigo_icao_origem` | `ICAO Aeródromo Origem` | texto | Código ICAO do aeródromo de origem da etapa (`SBGR`). | — | 2000-01 a 2026-09 |
| `codigo_icao_destino` | `ICAO Aeródromo Destino` | texto | Código ICAO do aeródromo de destino da etapa (`KDFW`); sem valor quando vem vazio. | — | 2000-01 a 2026-09 |
| `data_hora_partida_prevista` | `Partida Prevista` | data e hora | Instante da partida prevista pela empresa aérea. O texto `null` da fonte (e o resíduo `Microsoft.SqlServer.Dts.Pipeline.BlobColumn` de dois arquivos, 2020-02 e 2020-03) vira valor ausente. Horário de Brasília (UTC-3) da fonte, sem fuso e sem conversão. | — | 2000-01 a 2026-09 |
| `data_hora_partida_real` | `Partida Real` | data e hora | Instante da partida realizada, informado pela empresa aérea; ausente nos voos cancelados. O texto `null` da fonte (e o resíduo `Microsoft.SqlServer.Dts.Pipeline.BlobColumn` de dois arquivos, 2020-02 e 2020-03) vira valor ausente. Horário de Brasília (UTC-3) da fonte, sem fuso e sem conversão. | — | 2000-01 a 2026-09 |
| `data_hora_chegada_prevista` | `Chegada Prevista` | data e hora | Instante da chegada prevista pela empresa aérea. O texto `null` da fonte (e o resíduo `Microsoft.SqlServer.Dts.Pipeline.BlobColumn` de dois arquivos, 2020-02 e 2020-03) vira valor ausente. Horário de Brasília (UTC-3) da fonte, sem fuso e sem conversão. | — | 2000-01 a 2026-09 |
| `data_hora_chegada_real` | `Chegada Real` | data e hora | Instante da chegada realizada, informado pela empresa aérea; ausente nos voos cancelados. O texto `null` da fonte (e o resíduo `Microsoft.SqlServer.Dts.Pipeline.BlobColumn` de dois arquivos, 2020-02 e 2020-03) vira valor ausente. Horário de Brasília (UTC-3) da fonte, sem fuso e sem conversão. | — | 2000-01 a 2026-09 |
| `situacao_voo` | `Situação Voo` | texto | Situação do voo: `REALIZADO`, `CANCELADO` ou `NÃO INFORMADO`; em parte dos meses a fonte grava no lugar o texto `Microsoft.SqlServer.Dts.Pipeline.BlobColumn` (resíduo do processo de carga), que fica como veio. | — | 2000-01 a 2026-09 |
| `codigo_justificativa` | `Código Justificativa` | texto | Código da justificativa do voo; `N/A` (não se aplica) na maior parte das etapas e `X` em algumas, como a fonte publica. | — | 2000-01 a 2026-09 |
## No lake

- Dataset `anac/vra`, particionado por `ano`, `mes`; um Parquet por arquivo de origem.
- O conversor escolhe um arquivo por conteúdo (CSV antes de JSON antes de XLS, salvo grupos que preferem JSON) e grava o Parquet com os tipos do contrato de colunas: 4 colunas `timestamp` e 8 de texto.
- Colunas que repetem a partição (`ano`, `mes`) saem do Parquet; o valor fica no caminho.
- O Parquet é tipado desde o contrato de colunas (`schema_version` 2) e os nomes das colunas mudaram em relação ao lake anterior: por exemplo, `ICAO Empresa Aérea` virou `codigo_icao_empresa`, `Número Voo` virou `numero_voo`, `Partida Prevista` virou `data_hora_partida_prevista`, `Chegada Real` virou `data_hora_chegada_real` e `Situação Voo` virou `situacao_voo`. O mapa completo está no CHANGELOG do fetcher. Quem lê o lake antigo precisa reconstruir a fonte: não basta reconverter por cima.

## Cuidados de uso

- **Tipos reais.** As datas e horas já são `timestamp`; não é preciso converter texto. Elas não têm fuso: são o horário de Brasília (UTC-3) que a fonte publica, sem conversão. `numero_voo` e `codigo_digito_identificador` continuam texto, porque os zeros à esquerda fazem parte do valor.
- **Texto `null` vira nulo.** Nos voos cancelados, `data_hora_partida_real` e `data_hora_chegada_real` vêm da fonte com o texto `null` (2.164 linhas em 2025-06); no Parquet tipado isso é valor nulo de verdade, e basta filtrar com `IS NULL`.
- **Resíduo de carga em 2020-02 e 2020-03.** Nesses dois meses a fonte grava `Microsoft.SqlServer.Dts.Pipeline.BlobColumn`, resíduo do processo de carga, no lugar das datas; esse texto vira nulo nas quatro colunas de data e hora. Em `situacao_voo`, que é texto, o mesmo resíduo fica como veio.
- **Cobertura do catálogo.** A ANAC publica o mês corrente com defasagem de cerca de 2 meses; o catálogo não gera os 2 últimos meses.

## Exemplos

Etapas realizadas por mês de partida real, com a duração média da etapa, lendo os tipos direto do Parquet:

```python
import duckdb

duckdb.sql("""
    SELECT date_trunc('month', data_hora_partida_real) AS mes_partida,
           count(*) AS etapas,
           avg(date_diff('minute', data_hora_partida_real, data_hora_chegada_real)) AS minutos_medios
    FROM read_parquet('lake/anac/vra/**/*.parquet', hive_partitioning = true, union_by_name = true)
    WHERE situacao_voo = 'REALIZADO'
      AND data_hora_partida_real IS NOT NULL
    GROUP BY ALL ORDER BY mes_partida
""").show()
```

Atraso na partida (partida real menos prevista), em minutos, por empresa:

```python
import duckdb

duckdb.sql("""
    SELECT codigo_icao_empresa,
           count(*) AS etapas,
           avg(date_diff('minute', data_hora_partida_prevista, data_hora_partida_real)) AS atraso_medio_min
    FROM read_parquet('lake/anac/vra/**/*.parquet', hive_partitioning = true, union_by_name = true)
    WHERE data_hora_partida_prevista IS NOT NULL AND data_hora_partida_real IS NOT NULL
    GROUP BY ALL ORDER BY etapas DESC
""").show()
```

## Referências

- Página do conjunto de dados: https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/voos-e-operacoes-aereas/voo-regular-ativo-vra
- Servidor de dados abertos da ANAC: https://sistemas.anac.gov.br/dadosabertos/
