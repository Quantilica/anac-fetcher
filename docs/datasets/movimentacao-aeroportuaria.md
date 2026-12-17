---
dataset:
  id: movimentacao-aeroportuaria
  fonte: anac
  titulo: "Dados de movimentação aeroportuária"
  resumo: "Movimentos de pouso e decolagem dos aeroportos concedidos e dos de movimentação relevante da Infraero, com aeronave, voo, horários, cabeceira, posição e passageiros, carga e correio."
  orgao: Agência Nacional de Aviação Civil (ANAC)
  pagina_oficial: https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/operador-aeroportuario/dados-de-movimentacao-aeroportuaria
  licenca: "Não informada pela fonte: as páginas de metadados da ANAC não trazem licença (conferido em 2026-11-15)."
  periodicidade: "mensal"
  cobertura: {inicio: "2019-03", fim: "2025-12"}
  unidade: "um movimento (pouso ou decolagem) de uma aeronave em um aeroporto"
  granularidade: {espacial: "aeroporto (código ICAO)", temporal: "movimento (data e hora)"}
  formato_bruto: "CSV mensal `Movimentacoes_Aeroportuarias_<AAAAMM>.csv`, separador ponto e vírgula, um arquivo por mês"
  lake: {estado: convertido, particoes: [ano, mes], chave: [], colunas: 24}
  dados_pessoais: nenhum
  eras: []
  revisado_em: '2026-12-17'
  versao_fetcher: 0.12.6
---

# Dados de movimentação aeroportuária

## Resumo

Movimentos de pouso e decolagem dos aeroportos concedidos e dos de movimentação relevante da Infraero, com aeronave, voo, horários, cabeceira, posição e passageiros, carga e correio.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `anac/movimentacao-aeroportuaria` |
| Órgão | Agência Nacional de Aviação Civil (ANAC) |
| Página oficial | https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/operador-aeroportuario/dados-de-movimentacao-aeroportuaria |
| Licença | Não informada pela fonte: as páginas de metadados da ANAC não trazem licença (conferido em 2026-11-15). |
| Periodicidade | mensal |
| Cobertura | 2019-03 a 2025-12 |
| Unidade (uma linha) | um movimento (pouso ou decolagem) de uma aeronave em um aeroporto |
| Granularidade | espacial: aeroporto (código ICAO); temporal: movimento (data e hora) |
| Formato bruto | CSV mensal `Movimentacoes_Aeroportuarias_<AAAAMM>.csv`, separador ponto e vírgula, um arquivo por mês |
| Estado no lake | convertido |
| Partições | `ano`, `mes` |
| Chave | — |
| Colunas | 24 |
| Unidades de medida | — |
| Dados pessoais | nenhum |
| Eras | nenhuma |
| Revisado em | 2026-12-17 |
| Versão do fetcher | 0.12.6 |

## Origem e coleta

- O fetcher baixa um CSV por mês de `Operador Aeroportuário/Dados de Movimentação Aeroportuárias/<ano>/`, de 2019-03 (a publicação só começou nesse mês) a 2026-05, o último confirmado no servidor na data da última conferência do catálogo (2026-11-28). Os meses seguintes, até o corrente, também entram na coleta e são baixados assim que a ANAC os publica; enquanto não existem, o 404 é tratado como "ainda não publicado" por até 18 meses de calendário.
- Só o CSV é catalogado: o JSON mensal tem cerca de 240 MB.
- A pasta de 2019 traz também `Movimentacoes_Aeroportuarias_201912.csv.csv` (publicado em 2023): as mesmas 161.821 linhas de 2022-08 publicadas com outro nome na pasta de 2019, em outra ordem (o `201912.csv` tem 147.262 linhas de 2019-12). O fetcher o baixa como arquivo à parte, com o nome da fonte, e ele fica só no acervo bruto, fora do lake.
- Conferido em 2026-11-15: 2019-03 (128.508 linhas), 2022-08 (161.821) e 2025-06 (194.271) têm as mesmas 24 colunas.
- Os dados derivam do Relatório de Informações de Movimentação Aeroportuária (RIMA, Resolução ANAC 464/2018, Portaria 1.017/SRA/SIA) e vêm como enviados pelos administradores, sem as correções e interpolações dos indicadores contratuais; podem ser atualizados por eles.

## Conteúdo

- Amostra local de 484.600 linhas em 3 arquivo(s) Parquet, convertida em 2026-11-15 com o fetcher 0.9.0 (lake anterior ao contrato de colunas); a amostra não cobre toda a série publicada.
- Em 2025-06, `tipo_movimento` tem `P` (pouso, 97.200) e `D` (decolagem, 97.071); `codigo_natureza_operacao`, `D` (doméstica, 180.340) e `I` (internacional, 13.931).
- `codigo_tipo_servico` usa os códigos de tipo de serviço da IATA (por exemplo `J` serviço regular normal); a fonte publica a tabela completa.
- O arquivo da fonte também traz `ANO` e `MES`, que o conversor tira do payload porque já estão na partição (os arquivos mensais têm 26 colunas, em ordens diferentes de um mês para outro; o Parquet tem as 24 do contrato).
- Os instantes vêm em colunas separadas: três pares de data (`date`) e hora (`time`), `data_prevista` e `hora_prevista`, `data_calco` e `hora_calco`, `data_toque` e `hora_toque`. Não há coluna única de data e hora, e a ANAC não informa o fuso das horas; para obter um instante, combine a data e a hora do mesmo par.
- As quantidades são inteiros (`int32`): `quantidade_passageiros_locais`, `quantidade_passageiros_conexao_domestica`, `quantidade_passageiros_conexao_internacional`, `quantidade_correio_kg` e `quantidade_carga_kg` (correio e carga em quilogramas).
- Os demais campos são texto. O texto `null` da fonte vira nulo nas colunas de texto e nas de data e hora; `N/A` em `identificacao_box` e `identificacao_terminal` fica como a fonte publica.

## Variáveis

As descrições vêm da página de metadados do conjunto no portal da ANAC (24 de 24 colunas); as demais ficam como "Sem descrição oficial".

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `codigo_icao_aeroporto` | `NR_AEROPORTO_REFERENCIA` | texto | Código ICAO do aeroporto de referência dos dados (`SBAR`). | — | 2019-03 a 2025-12 |
| `tipo_movimento` | `NR_MOVIMENTO_TIPO` | texto | Tipo do movimento: `P` (pouso) ou `D` (decolagem). | — | 2019-03 a 2025-12 |
| `marca_aeronave` | `NR_AERONAVE_MARCAS` | texto | Marcas de nacionalidade e matrícula da aeronave, sem o hífen (`PSADD`). O texto `null` da fonte vira valor ausente. | — | 2019-03 a 2025-12 |
| `codigo_tipo_aeronave` | `NR_AERONAVE_TIPO` | texto | Código ICAO do modelo da aeronave (`E295`). Os textos `null` e `NULL` da fonte viram valor ausente. | — | 2019-03 a 2025-12 |
| `codigo_operador_aeronave` | `NR_AERONAVE_OPERADOR` | texto | Código ICAO do operador da aeronave (`AZU`), ou `GERAL` quando o movimento não é de aviação comercial. O texto `null` da fonte vira valor ausente. | — | 2019-03 a 2025-12 |
| `codigo_icao_outro_aeroporto` | `NR_VOO_OUTRO_AEROPORTO` | texto | Código ICAO do aeroporto de destino (na decolagem) ou de origem (no pouso). O texto `null` da fonte vira valor ausente. | — | 2019-03 a 2025-12 |
| `numero_voo` | `NR_VOO_NUMERO` | texto | Número do voo (registro de voo) do movimento. O texto `null` da fonte vira valor ausente. | — | 2019-03 a 2025-12 |
| `codigo_tipo_servico` | `NR_SERVICE_TYPE` | texto | Código do tipo de serviço, como definido pela IATA (regular, fretamento, táxi aéreo, aviação geral, militar...). O texto `null` da fonte vira valor ausente. | — | 2019-03 a 2025-12 |
| `codigo_natureza_operacao` | `NR_NATUREZA` | texto | Natureza da operação: `D` (doméstica) ou `I` (internacional); a fonte traz também outras letras. O texto `null` da fonte vira valor ausente. | — | 2019-03 a 2025-12 |
| `data_prevista` | `DT_PREVISTO` | data | Data prevista do movimento (registro de voo). O texto `null` da fonte vira valor ausente. | — | 2019-03 a 2025-12 |
| `hora_prevista` | `HH_PREVISTO` | hora | Hora prevista do movimento (registro de voo). A ANAC não informa o fuso do horário. | — | 2019-03 a 2025-12 |
| `data_calco` | `DT_CALCO` | data | Data efetiva do calço (pouso) ou do descalço (decolagem) da aeronave. | — | 2019-03 a 2025-12 |
| `hora_calco` | `HH_CALCO` | hora | Hora efetiva do calço (pouso) ou do descalço (decolagem). A ANAC não informa o fuso do horário. | — | 2019-03 a 2025-12 |
| `data_toque` | `DT_TOQUE` | data | Data efetiva do pouso ou da decolagem, pelo critério de toque de rodas na pista. O texto `null` da fonte vira valor ausente. | — | 2019-03 a 2025-12 |
| `hora_toque` | `HH_TOQUE` | hora | Hora efetiva do pouso ou da decolagem, pelo critério de toque de rodas na pista. A ANAC não informa o fuso do horário. | — | 2019-03 a 2025-12 |
| `identificacao_cabeceira` | `NR_CABECEIRA` | texto | Identificador da cabeceira de pista usada no movimento (`12`, `06`); os zeros à esquerda são parte do valor. O texto `null` da fonte vira valor ausente. | — | 2019-03 a 2025-12 |
| `identificacao_box` | `NR_BOX` | texto | Identificador da posição de pátio do calço ou do descalço. `N/A` (não se aplica) fica como a fonte publica; o texto `null` vira valor ausente. | — | 2019-03 a 2025-12 |
| `codigo_ponte_conector_remoto` | `NR_PONTE_CONECTOR_REMOTO` | texto | Tipo de instrumento de embarque e desembarque: 1 a 4 (ponte, conector, remoto...) ou 0, como a ANAC publica. | — | 2019-03 a 2025-12 |
| `identificacao_terminal` | `NR_TERMINAL` | texto | Identificador do terminal de passageiros usado (`1`, `T1`, `A`, `TPS`). `N/A` (não se aplica) fica como a fonte publica; o texto `null` vira valor ausente. | — | 2019-03 a 2025-12 |
| `quantidade_passageiros_locais` | `QT_PAX_LOCAL` | inteiro | Passageiros embarcados com origem no aeroporto (decolagem) ou desembarcados com destino nele (pouso). | — | 2019-03 a 2025-12 |
| `quantidade_passageiros_conexao_domestica` | `QT_PAX_CONEXAO_DOMESTICO` | inteiro | Passageiros embarcados vindos de conexão doméstica (decolagem) ou desembarcados para conexão doméstica (pouso). | — | 2019-03 a 2025-12 |
| `quantidade_passageiros_conexao_internacional` | `QT_PAX_CONEXAO_INTERNACIONAL` | inteiro | Passageiros embarcados vindos de conexão internacional (decolagem) ou desembarcados para conexão internacional (pouso). | — | 2019-03 a 2025-12 |
| `quantidade_correio_kg` | `QT_CORREIO` | inteiro | Correspondências e objetos postais embarcados (decolagem) ou desembarcados (pouso), em quilogramas. | kg | 2019-03 a 2025-12 |
| `quantidade_carga_kg` | `QT_CARGA` | inteiro | Carga embarcada (decolagem) ou desembarcada (pouso), em quilogramas, sem correio, provisões de bordo nem bagagem. | kg | 2019-03 a 2025-12 |
## No lake

- Dataset `anac/movimentacao-aeroportuaria`, particionado por `ano`, `mes`; um Parquet por arquivo de origem.
- O conversor escolhe um arquivo por conteúdo (CSV antes de JSON antes de XLS, salvo grupos que preferem JSON) e grava o Parquet com os tipos do contrato de colunas: 6 colunas de data e hora (3 `date` e 3 `time`), 5 inteiros e 13 de texto.
- Colunas que repetem a partição (`ano`, `mes`) saem do Parquet; o valor fica no caminho.
- O Parquet é tipado desde o contrato de colunas (`schema_version` 2) e os nomes das colunas mudaram em relação ao lake anterior: por exemplo, `NR_AEROPORTO_REFERENCIA` virou `codigo_icao_aeroporto`, `NR_MOVIMENTO_TIPO` virou `tipo_movimento`, `DT_CALCO` virou `data_calco`, `HH_TOQUE` virou `hora_toque` e `QT_PAX_LOCAL` virou `quantidade_passageiros_locais`. O mapa completo está no CHANGELOG do fetcher. Quem lê o lake antigo precisa reconstruir a fonte: não basta reconverter por cima.

## Cuidados de uso

- **Tipos reais.** Datas são `date`, horas são `time` (hora do dia, sem data nem fuso) e as quantidades são inteiras; não é preciso converter texto. Os zeros à esquerda de `identificacao_cabeceira` fazem parte do valor, por isso ela continua texto.
- **Data e hora separadas, sem fuso.** A ANAC não informa o fuso das horas. Ao combinar `data_calco` com `hora_calco` (ou os outros pares), você obtém um horário local sem fuso, e um movimento perto da meia-noite pode ter a data de um dia e a hora de outro conforme o critério (calço ou toque de rodas).
- **Nulos.** O texto `null` da fonte vira nulo; quando a fonte traz `null` em `data_toque` ou `hora_toque`, a coluna fica nula. As quantidades nulas não são zero.
- **Dados do administrador.** A fonte avisa que os dados são os enviados pelos administradores, sem correções, e que podem ser atualizados por eles.
- **Cobertura.** Só aeroportos sob concessão federal e os de movimentação relevante da Infraero.

## Exemplos

Linhas por mês de partição:

```python
import duckdb

duckdb.sql("""
    SELECT ano, mes, count(*) AS linhas
    FROM read_parquet('lake/anac/movimentacao-aeroportuaria/**/*.parquet', hive_partitioning = true, union_by_name = true)
    GROUP BY ALL ORDER BY ano, mes
""").show()
```

Pousos e decolagens, passageiros locais e carga por aeroporto em um dia de calço, combinando data e hora do mesmo par:

```python
import duckdb

duckdb.sql("""
    SELECT codigo_icao_aeroporto,
           count(*) FILTER (WHERE tipo_movimento = 'P') AS pousos,
           count(*) FILTER (WHERE tipo_movimento = 'D') AS decolagens,
           sum(quantidade_passageiros_locais) AS passageiros_locais,
           sum(quantidade_carga_kg) AS carga_kg,
           min(data_calco + hora_calco) AS primeiro_calco
    FROM read_parquet('lake/anac/movimentacao-aeroportuaria/**/*.parquet', hive_partitioning = true, union_by_name = true)
    WHERE data_calco = DATE '2025-06-15'
    GROUP BY ALL ORDER BY pousos + decolagens DESC
""").show()
```

## Referências

- Página do conjunto de dados: https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/operador-aeroportuario/dados-de-movimentacao-aeroportuaria
- Servidor de dados abertos da ANAC: https://sistemas.anac.gov.br/dadosabertos/
