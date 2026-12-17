---
dataset:
  id: dados-estatisticos
  fonte: anac
  titulo: "Dados Estatísticos do Transporte Aéreo"
  resumo: "Série histórica do transporte aéreo por etapa de voo e empresa: passageiros, carga, correio, distância, combustível, assentos e indicadores de oferta e demanda (ASK, RPK, ATK, RTK)."
  orgao: Agência Nacional de Aviação Civil (ANAC)
  pagina_oficial: https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/voos-e-operacoes-aereas/dados-estatisticos-do-transporte-aereo
  licenca: "Não informada pela fonte: as páginas de metadados da ANAC não trazem licença (conferido em 2026-11-15)."
  periodicidade: "mensal; as empresas enviam os dados até o dia 10 do mês seguinte e a ANAC os revisa"
  cobertura: {inicio: "2000-01", fim: "em-curso"}
  unidade: "uma etapa de voo (origem, destino) de uma empresa em um mês, por natureza e grupo de voo"
  granularidade: {espacial: "Brasil e exterior (etapa entre dois aeródromos)", temporal: "mês"}
  formato_bruto: "CSV único `Dados_Estatisticos.csv` com o histórico completo (e JSON por década), separador ponto e vírgula"
  lake: {estado: convertido, particoes: [], chave: [], colunas: 38}
  dados_pessoais: nenhum
  eras: []
  revisado_em: '2026-12-17'
  versao_fetcher: 0.12.6
---

# Dados Estatísticos do Transporte Aéreo

## Resumo

Série histórica do transporte aéreo por etapa de voo e empresa: passageiros, carga, correio, distância, combustível, assentos e indicadores de oferta e demanda (ASK, RPK, ATK, RTK).

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `anac/dados-estatisticos` |
| Órgão | Agência Nacional de Aviação Civil (ANAC) |
| Página oficial | https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/voos-e-operacoes-aereas/dados-estatisticos-do-transporte-aereo |
| Licença | Não informada pela fonte: as páginas de metadados da ANAC não trazem licença (conferido em 2026-11-15). |
| Periodicidade | mensal; as empresas enviam os dados até o dia 10 do mês seguinte e a ANAC os revisa |
| Cobertura | 2000-01 a em-curso |
| Unidade (uma linha) | uma etapa de voo (origem, destino) de uma empresa em um mês, por natureza e grupo de voo |
| Granularidade | espacial: Brasil e exterior (etapa entre dois aeródromos); temporal: mês |
| Formato bruto | CSV único `Dados_Estatisticos.csv` com o histórico completo (e JSON por década), separador ponto e vírgula |
| Estado no lake | convertido |
| Partições | — |
| Chave | — |
| Colunas | 38 |
| Unidades de medida | — |
| Dados pessoais | nenhum |
| Eras | nenhuma |
| Revisado em | 2026-12-17 |
| Versão do fetcher | 0.12.6 |

## Origem e coleta

- O fetcher baixa `Dados_Estatisticos.csv` (cerca de 360 MB) e três arquivos JSON por década (2000 a 2010, 2011 a 2020 e 2021 a 2030); o conversor lê só o CSV.
- O servidor sobrescreve o arquivo a cada atualização, sem versões anteriores.
- Conferido em 2026-11-15: a documentação aqui vem do cabeçalho do CSV e de uma amostra local dos primeiros 6 MB (19.613 linhas, todas de 2000-01); as linhas posteriores não foram examinadas.
- A fonte regulamenta o envio pela Resolução ANAC 191/2011 e pelas Portarias 1.189 e 1.190/SRE/2011, e avisa que os dados estão sujeitos a revisões, correções e alterações.

## Conteúdo

- Amostra local de 19.613 linhas em 1 arquivo(s) Parquet, convertida em 2026-11-15 com o fetcher 0.9.0 (lake anterior ao contrato de colunas); a amostra não cobre toda a série publicada.
- Cada linha é uma etapa básica (flight stage) de uma empresa, com aeroporto de origem e de destino e variáveis de transporte (passageiros, carga, correio, bagagem) e de operação (distância, horas, combustível, decolagens, assentos, payload).
- Na amostra, `natureza_voo` vale `DOMÉSTICA` (15.826) ou `INTERNACIONAL` (3.787); `grupo_voo` vale `REGULAR` (13.486), `NÃO REGULAR` (5.003), `IMPRODUTIVO` (1.123) ou nulo (1); `nacionalidade_empresa` vale `BRASILEIRA` (16.086) ou `ESTRANGEIRA` (3.527).
- Os aeroportos de origem e de destino vêm com sigla, nome, UF, região, país e continente; as colunas de origem ficam nulas em 316 linhas da amostra, todas de empresas estrangeiras.
- Os tipos seguem o contrato de colunas. `ano` e `mes` são inteiros (`int32`) e continuam como colunas do Parquet, porque o dataset não tem partição. As quantidades são inteiros: `int32` para passageiros, carga, correio e bagagem (kg), combustível (L), distância (km), decolagens e assentos; `int64` para os indicadores acumulados (`assentos_quilometro_oferecidos`, `passageiros_quilometro_transportados`, `toneladas_quilometro_oferecidas`, `toneladas_quilometro_transportadas`, `carga_paga_km`, `carga_gratis_km`, `correio_km` e `payload_kg`). A única medida fracionária é `horas_voadas` (`float64`, em horas). As demais colunas são texto.
- O campo vazio da fonte vira nulo na sigla da empresa, nos dados dos aeroportos (sigla, nome, UF, região, país e continente) e em `grupo_voo`.

## Variáveis

As descrições vêm da página de metadados do conjunto no portal da ANAC (26 de 38 colunas); as demais ficam como "Sem descrição oficial".

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `codigo_icao_empresa` | `EMPRESA_SIGLA` | texto | Sigla (designador ICAO) da empresa aérea que opera as etapas (`AZU`). Vazia na maior parte das linhas dos arquivos antigos. | — | — |
| `nome_empresa` | `EMPRESA_NOME` | texto | Nome da empresa aérea que opera as etapas. | — | — |
| `nacionalidade_empresa` | `EMPRESA_NACIONALIDADE` | texto | Nacionalidade da empresa aérea: `BRASILEIRA` ou `ESTRANGEIRA`. | — | — |
| `ano` | `ANO` | inteiro | Ano da data prevista para o início da primeira etapa de cada voo. | — | — |
| `mes` | `MES` | inteiro | Mês (1 a 12) da data prevista para o início da primeira etapa de cada voo. | — | — |
| `codigo_icao_aeroporto_origem` | `AEROPORTO_DE_ORIGEM_SIGLA` | texto | Sigla do aeroporto de origem, em geral o código ICAO (`SBGR`); parte dos aeroportos estrangeiros tem três caracteres. Sem valor quando vem vazia. | — | — |
| `nome_aeroporto_origem` | `AEROPORTO_DE_ORIGEM_NOME` | texto | Nome do aeroporto de origem. | — | — |
| `sigla_uf_origem` | `AEROPORTO_DE_ORIGEM_UF` | texto | Sigla da UF do aeroporto de origem; sem valor nos aeroportos do exterior. | — | — |
| `nome_regiao_origem` | `AEROPORTO_DE_ORIGEM_REGIAO` | texto | Região do país do aeroporto de origem (`SUDESTE`, `NORDESTE`...); sem valor nos aeroportos do exterior. | — | — |
| `nome_pais_origem` | `AEROPORTO_DE_ORIGEM_PAIS` | texto | País do aeroporto de origem. | — | — |
| `nome_continente_origem` | `AEROPORTO_DE_ORIGEM_CONTINENTE` | texto | Continente do aeroporto de origem (`AMÉRICA DO SUL`, `EUROPA`, `NÃO IDENTIFICADO`...). | — | — |
| `codigo_icao_aeroporto_destino` | `AEROPORTO_DE_DESTINO_SIGLA` | texto | Sigla do aeroporto de destino, em geral o código ICAO (`SBGR`); parte dos aeroportos estrangeiros tem três caracteres. | — | — |
| `nome_aeroporto_destino` | `AEROPORTO_DE_DESTINO_NOME` | texto | Nome do aeroporto de destino. | — | — |
| `sigla_uf_destino` | `AEROPORTO_DE_DESTINO_UF` | texto | Sigla da UF do aeroporto de destino; sem valor nos aeroportos do exterior. | — | — |
| `nome_regiao_destino` | `AEROPORTO_DE_DESTINO_REGIAO` | texto | Região do país do aeroporto de destino (`SUDESTE`, `NORDESTE`...); sem valor nos aeroportos do exterior. | — | — |
| `nome_pais_destino` | `AEROPORTO_DE_DESTINO_PAIS` | texto | País do aeroporto de destino. | — | — |
| `nome_continente_destino` | `AEROPORTO_DE_DESTINO_CONTINENTE` | texto | Continente do aeroporto de destino. | — | — |
| `natureza_voo` | `NATUREZA` | texto | Natureza das etapas: `DOMÉSTICA` (pouso e decolagem no Brasil, com empresa brasileira) ou `INTERNACIONAL`. | — | — |
| `grupo_voo` | `GRUPO_DE_VOO` | texto | Tipo de operação das etapas: `REGULAR`, `NÃO REGULAR`, `IMPRODUTIVO` ou `NÃO IDENTIFICADO`. | — | — |
| `quantidade_passageiros_pagos` | `PASSAGEIROS_PAGOS` | inteiro | Passageiros que ocupam assentos comercializados ao público e geram receita à empresa aérea. | passageiros | — |
| `quantidade_passageiros_gratis` | `PASSAGEIROS_GRATIS` | inteiro | Passageiros que ocupam assentos comercializados ao público e não geram receita à empresa aérea. | passageiros | — |
| `carga_paga_kg` | `CARGA_PAGA_KG` | inteiro | Carga paga transportada, em quilogramas: bens, exceto correio e bagagem, que geraram receita direta ou indireta. | kg | — |
| `carga_gratis_kg` | `CARGA_GRATIS_KG` | inteiro | Carga grátis transportada, em quilogramas: bens, exceto correio e bagagem, que não geraram receita. | kg | — |
| `correio_kg` | `CORREIO_KG` | inteiro | Correio (objetos da rede postal) transportado, em quilogramas. | kg | — |
| `assentos_quilometro_oferecidos` | `ASK` | inteiro | Oferta: assentos-quilômetro oferecidos (ASK). | assento-km | — |
| `passageiros_quilometro_transportados` | `RPK` | inteiro | Demanda: passageiros-quilômetro transportados (RPK). | passageiro-km | — |
| `toneladas_quilometro_oferecidas` | `ATK` | inteiro | Toneladas-quilômetro oferecidas (ATK): soma do produto do payload (kg) pela distância das etapas, dividida por 1.000. | t-km | — |
| `toneladas_quilometro_transportadas` | `RTK` | inteiro | Toneladas-quilômetro transportadas (RTK): soma do produto da carga paga transportada (kg; 75 kg por passageiro) pela distância das etapas, dividida por 1.000. | t-km | — |
| `combustivel_litros` | `COMBUSTIVEL_LITROS` | inteiro | Combustível consumido nas etapas, em litros; só existe para empresas brasileiras. A fonte traz alguns valores negativos. | L | — |
| `distancia_voada_km` | `DISTANCIA_VOADA_KM` | inteiro | Distância entre os aeródromos de origem e destino da etapa, em quilômetros, considerando a curvatura da Terra. | km | — |
| `quantidade_decolagens` | `DECOLAGENS` | inteiro | Número de decolagens entre os aeródromos de origem e destino da etapa. | decolagens | — |
| `carga_paga_km` | `CARGA_PAGA_KM` | inteiro | Volume de carga paga por quilômetro: soma do produto da carga paga (kg) pela distância das etapas. | kg-km | — |
| `carga_gratis_km` | `CARGA_GRATIS_KM` | inteiro | Volume de carga grátis por quilômetro: soma do produto da carga grátis (kg) pela distância das etapas. | kg-km | — |
| `correio_km` | `CORREIO_KM` | inteiro | Volume de correio por quilômetro: soma do produto do correio (kg) pela distância das etapas. | kg-km | — |
| `quantidade_assentos` | `ASSENTOS` | inteiro | Número de assentos disponíveis em cada etapa, pela configuração da aeronave. | assentos | — |
| `payload_kg` | `PAYLOAD` | inteiro | Capacidade de peso da aeronave disponível para passageiros, carga e correio (payload), em quilogramas. | kg | — |
| `horas_voadas` | `HORAS_VOADAS` | número | Horas de voo entre os aeródromos de origem e destino da etapa. | h | — |
| `bagagem_kg` | `BAGAGEM_KG` | inteiro | Bagagem despachada, em quilogramas. | kg | — |
## No lake

- Dataset `anac/dados-estatisticos`, sem partições; um Parquet por arquivo de origem (1 na amostra).
- O conversor escolhe um arquivo por conteúdo (CSV antes de JSON antes de XLS, salvo grupos que preferem JSON) e grava o Parquet com os tipos do contrato de colunas: 20 inteiros, 1 `float64` e 17 colunas de texto.
- Como não há partição, `ano` e `mes` ficam no Parquet como colunas de dados.
- O Parquet é tipado desde o contrato de colunas (`schema_version` 2) e os nomes das colunas mudaram em relação ao lake anterior: por exemplo, `EMPRESA_SIGLA` virou `codigo_icao_empresa`, `AEROPORTO_DE_ORIGEM_SIGLA` virou `codigo_icao_aeroporto_origem`, `PASSAGEIROS_PAGOS` virou `quantidade_passageiros_pagos`, `ASK` virou `assentos_quilometro_oferecidos` e `DECOLAGENS` virou `quantidade_decolagens`. O mapa completo está no CHANGELOG do fetcher. Quem lê o lake antigo precisa reconstruir a fonte: não basta reconverter por cima.

## Cuidados de uso

- **Tipos reais.** `ano`, `mes` e as quantidades são números; não é preciso converter texto antes de somar. Os indicadores acumulados (ASK, RPK, ATK, RTK e os quilômetros de carga) são `int64`, para não estourar ao somar a série inteira.
- **Dados revisáveis.** A ANAC revisa o histórico; o lake guarda só o arquivo mais recente.
- **Empresas estrangeiras.** As variáveis RPK, RTK, Carga Paga Km, Carga Grátis Km e Correio Km das empresas estrangeiras são computadas pelas etapas combinadas; ao desagregar por aeroporto ou rota e compará-las com a oferta (ASK, ATK), taxas de aproveitamento (load factor) podem passar de 100% (nota da fonte).
- **Combustível** só existe para empresas brasileiras (nota da fonte).
- **Sem partição.** O conversor grava o arquivo único sem partição por ano e mês, apesar de ser uma série mensal; filtre por `ano` e `mes`.

## Exemplos

Contagem de linhas e de valores distintos de `codigo_icao_empresa`:

```python
import duckdb

duckdb.sql("""
    SELECT count(*) AS linhas, count(DISTINCT codigo_icao_empresa) AS distintos
    FROM read_parquet('lake/anac/dados-estatisticos/*.parquet', union_by_name = true)
""").show()
```

Passageiros pagos, assentos-quilômetro oferecidos (ASK) e passageiros-quilômetro transportados (RPK) por ano e natureza, com o aproveitamento (RPK sobre ASK):

```python
import duckdb

duckdb.sql("""
    SELECT ano, natureza_voo,
           sum(quantidade_passageiros_pagos) AS passageiros_pagos,
           sum(assentos_quilometro_oferecidos) AS ask,
           sum(passageiros_quilometro_transportados) AS rpk,
           round(100.0 * sum(passageiros_quilometro_transportados) / sum(assentos_quilometro_oferecidos), 1) AS aproveitamento_pct
    FROM read_parquet('lake/anac/dados-estatisticos/*.parquet', union_by_name = true)
    GROUP BY ALL ORDER BY ano, natureza_voo
""").show()
```

## Referências

- Página do conjunto de dados: https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/voos-e-operacoes-aereas/dados-estatisticos-do-transporte-aereo
- Servidor de dados abertos da ANAC: https://sistemas.anac.gov.br/dadosabertos/
