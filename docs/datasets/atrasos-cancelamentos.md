---
dataset:
  id: atrasos-cancelamentos
  fonte: anac
  titulo: "Percentuais de atrasos e cancelamentos"
  resumo: "Percentuais mensais de cancelamentos e de atrasos (acima de 30 e de 60 minutos) por empresa, voo e trecho, divulgados nos três anexos da Portaria SAS 3.838/2017."
  orgao: Agência Nacional de Aviação Civil (ANAC)
  pagina_oficial: https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/voos-e-operacoes-aereas/percentuais-de-atrasos-e-cancelamentos
  licenca: "Não informada pela fonte: as páginas de metadados da ANAC não trazem licença (conferido em 2026-11-15)."
  periodicidade: "mensal, com os dados do mês anterior"
  cobertura: {inicio: "2000-01", fim: "em-curso"}
  unidade: "um trecho (origem e destino), de uma empresa e voo no Anexo I, em um mês, com os percentuais do mês"
  granularidade: {espacial: "trecho entre dois aeroportos", temporal: "mês"}
  formato_bruto: "três arquivos por mês (Anexo I, II e III), CSV (e JSON), separador ponto e vírgula"
  lake: {estado: convertido, particoes: [ano, mes], chave: [], colunas: 11}
  dados_pessoais: nenhum
  eras: []
  revisado_em: '2026-12-17'
  versao_fetcher: 0.12.6
---

# Percentuais de atrasos e cancelamentos

## Resumo

Percentuais mensais de cancelamentos e de atrasos (acima de 30 e de 60 minutos) por empresa, voo e trecho, divulgados nos três anexos da Portaria SAS 3.838/2017.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `anac/atrasos-cancelamentos` |
| Órgão | Agência Nacional de Aviação Civil (ANAC) |
| Página oficial | https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/voos-e-operacoes-aereas/percentuais-de-atrasos-e-cancelamentos |
| Licença | Não informada pela fonte: as páginas de metadados da ANAC não trazem licença (conferido em 2026-11-15). |
| Periodicidade | mensal, com os dados do mês anterior |
| Cobertura | 2000-01 a em-curso |
| Unidade (uma linha) | um trecho (origem e destino), de uma empresa e voo no Anexo I, em um mês, com os percentuais do mês |
| Granularidade | espacial: trecho entre dois aeroportos; temporal: mês |
| Formato bruto | três arquivos por mês (Anexo I, II e III), CSV (e JSON), separador ponto e vírgula |
| Estado no lake | convertido |
| Partições | `ano`, `mes` |
| Chave | — |
| Colunas | 11 |
| Unidades de medida | — |
| Dados pessoais | nenhum |
| Eras | nenhuma |
| Revisado em | 2026-12-17 |
| Versão do fetcher | 0.12.6 |

## Origem e coleta

- O fetcher baixa, para cada mês, os arquivos `Anexo I`, `Anexo II` e `Anexo III` de `Voos e operações aéreas/Percentuais de atrasos e cancelamentos/<ano>/<mês>/`; o catálogo cobre 2000-01 em diante e pula 2014-06 e 2014-07, que a fonte não publicou (Copa do Mundo, Resolução 316/2014).
- Cada anexo vira um arquivo Parquet próprio na partição do mês, com sufixo `anexo-i`, `anexo-ii` ou `anexo-iii`; os três ficam no mesmo dataset. Os anexos não são juntados: têm esquemas e granularidades diferentes. O arquivo bruto sem sufixo de anexo que versões antigas do fetcher gravaram é cópia exata de um dos anexos e não é convertido.
- Conferido em 2026-11-15: o Anexo I tem 10 colunas; os Anexos II e III têm 9 e 8 colunas em 2000-01, 2017-01, 2019-03 e 2024-10 (sem `N_Voo` e, no III, sem `Empresa_Aerea`), mas 10 colunas nos três anexos em 2022-08.
- A fonte descreve os metadados do Anexo I (Resolução ANAC 218/2012 e Portaria SAS 3.838/2017).

## Conteúdo

- Amostra local de 268.417 linhas em 15 arquivo(s) Parquet, convertida em 2026-11-15 com o fetcher 0.9.0 (lake anterior ao contrato de colunas); a amostra não cobre toda a série publicada.
- Amostras locais (linhas por anexo): 2024-10 com 12.841, 1.525 e 1.101 (I, II, III); 2022-08 com 216.411, 7.275 e 5.432; 2019-03 com 7.718, 1.712 e 1.147; 2000-01 com 2.945, 1.715 e 1.009.
- Os três anexos têm o mesmo contrato de colunas, com 10 colunas de dados. O anexo I as traz todas; o II não traz `numero_voo` e o III também não traz `descricao_empresa` (na maioria dos meses); a coluna que o anexo não traz não é gravada no Parquet daquele anexo e fica listada em `quantilica.missing_columns` do membro.
- `quantidade_etapas_previstas` é inteiro (`int32`). Os três percentuais (`percentual_cancelamentos`, `percentual_atrasos_acima_30_minutos`, `percentual_atrasos_acima_60_minutos`) são `float64`, na escala de 0 a 100. A fonte grava o número com vírgula decimal (por exemplo `0,0000`) ou com ponto, conforme o arquivo e a linha; o conversor aceita os dois. O erro de planilha `#DIV/0` (divisão por zero) e o campo vazio viram nulo.
- Os demais campos (`descricao_empresa`, `numero_voo`, códigos ICAO e descrições dos aeroportos) são texto; o texto `null` em `descricao_empresa` e o campo vazio nas descrições e no destino viram nulo.

## Variáveis

As descrições vêm da página de metadados do conjunto no portal da ANAC (10 das 11 colunas do esquema; a 11ª, `_origem`, é de proveniência); as demais ficam como "Sem descrição oficial".

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `descricao_empresa` | `Empresa_Aerea` | texto | Empresa aérea: sigla OACI seguida do nome (`AZU - AZUL LINHAS AÉREAS BRASILEIRAS S/A`); só os anexos I e II a trazem. O texto `null` da fonte vira valor ausente. | — | 2000-01 a 2026-09 |
| `numero_voo` | `N_Voo` | texto | Número do voo, como texto: os zeros à esquerda são parte do valor; só o anexo I o traz. | — | 2000-01 a 2026-09 |
| `codigo_icao_origem` | `Aeroporto_Origem_Designador_OACI` | texto | Sigla OACI (código ICAO) do aeroporto de origem (`SBGR`). | — | 2000-01 a 2026-09 |
| `descricao_aeroporto_origem` | `Aeroporto_Origem_Nome_UF_Pais` | texto | Nome do aeroporto de origem com a UF e o país (`CONGONHAS(SP, BRASIL)`), em um só texto. Sem valor quando vem vazio. | — | 2000-01 a 2026-09 |
| `codigo_icao_destino` | `Aeroporto_Destino_Designador_OACI` | texto | Sigla OACI (código ICAO) do aeroporto de destino (`SBGR`). Sem valor quando vem vazio. | — | 2000-01 a 2026-09 |
| `descricao_aeroporto_destino` | `Aeroporto_Destino_Nome_UF_Pais` | texto | Nome do aeroporto de destino com a UF e o país, em um só texto. Sem valor quando vem vazio. | — | 2000-01 a 2026-09 |
| `quantidade_etapas_previstas` | `Etapas_Previstas` | inteiro | Etapas previstas no mês. | etapas | 2000-01 a 2026-09 |
| `percentual_cancelamentos` | `Percentuais_de_Cancelamentos` | número | Percentual de etapas canceladas em relação às etapas previstas. O separador decimal (vírgula ou ponto) varia entre linhas e arquivos. | % | 2000-01 a 2026-09 |
| `percentual_atrasos_acima_30_minutos` | `Percentuais_de_Atrasos_superiores_a_30_minutos` | número | Percentual de atrasos superiores a 30 minutos em relação às etapas realizadas. Sem valor quando a fonte deixa o campo vazio ou grava o erro de planilha `#DIV/0` (divisão por zero). | % | 2000-01 a 2026-09 |
| `percentual_atrasos_acima_60_minutos` | `Percentuais_de_Atrasos_superiores_a_60_minutos` | número | Percentual de atrasos superiores a 60 minutos em relação às etapas realizadas. Sem valor quando a fonte deixa o campo vazio ou grava o erro de planilha `#DIV/0` (divisão por zero). | % | 2000-01 a 2026-09 |
## No lake

- Dataset `anac/atrasos-cancelamentos`, particionado por `ano`, `mes`; um Parquet por anexo e mês (`atrasos-cancelamentos_AAAAMM_anexo-i.parquet`, `..._anexo-ii.parquet`, `..._anexo-iii.parquet`), com a coluna `_origem` (arquivo bruto de origem) e, no rodapé, o sha256 e o número de linhas do arquivo.
- O conversor escolhe um arquivo por conteúdo (CSV antes de JSON antes de XLS, salvo grupos que preferem JSON) e grava o Parquet com os tipos do contrato de colunas: texto, um inteiro e três `float64`.
- Colunas que repetem a partição (`ano`, `mes`) saem do Parquet; o valor fica no caminho.
- O Parquet é tipado desde o contrato de colunas (`schema_version` 2) e os nomes das colunas mudaram em relação ao lake anterior: por exemplo, `Empresa_Aerea` virou `descricao_empresa`, `N_Voo` virou `numero_voo`, `Aeroporto_Origem_Designador_OACI` virou `codigo_icao_origem`, `Etapas_Previstas` virou `quantidade_etapas_previstas` e `Percentuais_de_Atrasos_superiores_a_30_minutos` virou `percentual_atrasos_acima_30_minutos`. O mapa completo está no CHANGELOG do fetcher. Quem lê o lake antigo precisa reconstruir a fonte: não basta reconverter por cima.

## Cuidados de uso

- **Três tabelas em um dataset.** Os anexos têm granularidades diferentes (Anexo I por voo e trecho; II por empresa e trecho; III por trecho); não some linhas entre anexos. Os arquivos Parquet se distinguem pelo sufixo `anexo-*` no nome e pela coluna `_origem`.
- **Esquema por anexo.** O contrato é um só, mas `numero_voo` (anexos II e III) e `descricao_empresa` (anexo III) não existem no Parquet do anexo que não as traz; em 2022-08, o único mês amostrado em que os três anexos trazem as 10 colunas, os três Parquet têm as 10. Ao ler os anexos juntos, use `union_by_name` (DuckDB) ou `scan_dataset` (Polars): a coluna aparece nula nas linhas dos anexos que não a trazem, e esse nulo não é dado faltante do anexo I.
- **Percentuais tipados.** Os percentuais são `float64` e a quantidade de etapas é inteira; não é preciso trocar vírgula por ponto nem converter texto. Percentual nulo significa que a fonte deixou o campo vazio ou gravou `#DIV/0` (por exemplo, atrasos de uma linha sem etapas realizadas); não equivale a 0.
- **Nome de coluna sem espaço.** A coluna que a fonte chama `Aeroporto_Origem_Nome_UF_Pais ` (com um espaço no fim) sai como `descricao_aeroporto_origem`, sem espaço no nome.
- **Descrição em texto único.** `descricao_aeroporto_origem` e `descricao_aeroporto_destino` trazem nome, UF e país em um só texto (`CONGONHAS(SP, BRASIL)`); use `codigo_icao_origem` e `codigo_icao_destino` para cruzar com outras tabelas.

## Exemplos

Linhas por anexo e mês de partição:

```python
import duckdb

duckdb.sql("""
    SELECT ano, mes, count(*) AS linhas
    FROM read_parquet('lake/anac/atrasos-cancelamentos/**/*.parquet', hive_partitioning = true, union_by_name = true)
    GROUP BY ALL ORDER BY ano, mes
""").show()
```

Percentual médio de cancelamentos por empresa no anexo I (o que traz o voo), ponderado pelas etapas previstas:

```python
import duckdb

duckdb.sql("""
    SELECT descricao_empresa,
           sum(quantidade_etapas_previstas) AS etapas_previstas,
           sum(quantidade_etapas_previstas * percentual_cancelamentos / 100) / sum(quantidade_etapas_previstas) * 100
               AS percentual_cancelamentos_ponderado
    FROM read_parquet('lake/anac/atrasos-cancelamentos/**/*anexo-i.parquet', hive_partitioning = true, union_by_name = true)
    WHERE ano = 2024 AND descricao_empresa IS NOT NULL
    GROUP BY ALL ORDER BY etapas_previstas DESC
""").show()
```

## Referências

- Página do conjunto de dados: https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/voos-e-operacoes-aereas/percentuais-de-atrasos-e-cancelamentos
- Servidor de dados abertos da ANAC: https://sistemas.anac.gov.br/dadosabertos/
