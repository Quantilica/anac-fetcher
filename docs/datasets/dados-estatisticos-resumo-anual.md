---
dataset:
  id: dados-estatisticos-resumo-anual
  fonte: anac
  titulo: "Dados Estatísticos do Transporte Aéreo: resumo anual"
  resumo: "A série histórica do transporte aéreo por etapa de voo e empresa (passageiros, carga, correio, combustível, assentos e os indicadores ASK, RPK, ATK e RTK) dividida por ano: um arquivo para cada ano, de 2000 em diante. É o mesmo conteúdo de `dados-estatisticos`, em outra divisão e com outros nomes de coluna."
  orgao: Agência Nacional de Aviação Civil (ANAC)
  pagina_oficial: https://sas.anac.gov.br/sas/downloads/view/frmDownload
  licenca: "Não informada pela fonte: os dados são públicos pela Lei de Acesso à Informação (Lei 12.527/2011) (conferido em 2026-12-17)."
  periodicidade: "mensal; o arquivo do ano corrente é reescrito a cada atualização"
  cobertura: {inicio: "2000", fim: "em-curso"}
  unidade: "uma etapa de voo (origem, destino) de uma empresa em um mês, por natureza e grupo de voo"
  granularidade: {espacial: "Brasil e exterior (etapa entre dois aeródromos)", temporal: "mês"}
  formato_bruto: "CSV anual (`RESUMO_ANUAL_AAAA.CSV`) extraído do ZIP do portal DataSAS, separador ponto e vírgula, latin-1, decimal com vírgula, sem aspas"
  lake: {estado: convertido, particoes: [ano], chave: [], colunas: 37}
  unidades_de_medida:
    mes: "mês (1 a 12)"
    quantidade_passageiros_pagos: "passageiros"
    quantidade_passageiros_gratis: "passageiros"
    carga_paga_kg: "kg"
    carga_gratis_kg: "kg"
    correio_kg: "kg"
    assentos_quilometro_oferecidos: "assentos-quilômetro"
    passageiros_quilometro_transportados: "passageiros-quilômetro"
    toneladas_quilometro_oferecidas: "toneladas-quilômetro"
    toneladas_quilometro_transportadas: "toneladas-quilômetro"
    combustivel_litros: "litros"
    distancia_voada_km: "km"
    quantidade_decolagens: "decolagens"
    carga_paga_km: "kg·km"
    carga_gratis_km: "kg·km"
    correio_km: "kg·km"
    quantidade_assentos: "assentos"
    payload_kg: "kg"
    horas_voadas: "horas"
    bagagem_kg: "kg"
  dados_pessoais: nenhum
  eras: []
  revisado_em: '2026-12-17'
  versao_fetcher: 0.14.0
---

# Dados Estatísticos do Transporte Aéreo: resumo anual

## Resumo

A série histórica do transporte aéreo por etapa de voo e empresa (passageiros, carga, correio, combustível, assentos e os indicadores ASK, RPK, ATK e RTK) dividida por ano: um arquivo para cada ano, de 2000 em diante. É o mesmo conteúdo de `dados-estatisticos`, em outra divisão e com outros nomes de coluna.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `anac/dados-estatisticos-resumo-anual` |
| Órgão | Agência Nacional de Aviação Civil (ANAC) |
| Página oficial | https://sas.anac.gov.br/sas/downloads/view/frmDownload |
| Licença | Não informada pela fonte: os dados são públicos pela Lei de Acesso à Informação (Lei 12.527/2011) (conferido em 2026-12-17). |
| Periodicidade | mensal; o arquivo do ano corrente é reescrito a cada atualização |
| Cobertura | 2000 a em-curso |
| Unidade (uma linha) | uma etapa de voo (origem, destino) de uma empresa em um mês, por natureza e grupo de voo |
| Granularidade | espacial: Brasil e exterior (etapa entre dois aeródromos); temporal: mês |
| Formato bruto | CSV anual (`RESUMO_ANUAL_AAAA.CSV`) extraído do ZIP do portal DataSAS, separador ponto e vírgula, latin-1, decimal com vírgula, sem aspas |
| Estado no lake | convertido |
| Partições | `ano` |
| Chave | — |
| Colunas | 37 |
| Unidades de medida | `mes`: mês (1 a 12); `quantidade_passageiros_pagos`: passageiros; `quantidade_passageiros_gratis`: passageiros; `carga_paga_kg`: kg; `carga_gratis_kg`: kg; `correio_kg`: kg; `assentos_quilometro_oferecidos`: assentos-quilômetro; `passageiros_quilometro_transportados`: passageiros-quilômetro; `toneladas_quilometro_oferecidas`: toneladas-quilômetro; `toneladas_quilometro_transportadas`: toneladas-quilômetro; `combustivel_litros`: litros; `distancia_voada_km`: km; `quantidade_decolagens`: decolagens; `carga_paga_km`: kg·km; `carga_gratis_km`: kg·km; `correio_km`: kg·km; `quantidade_assentos`: assentos; `payload_kg`: kg; `horas_voadas`: horas; `bagagem_kg`: kg |
| Dados pessoais | nenhum |
| Eras | nenhuma |
| Revisado em | 2026-12-17 |
| Versão do fetcher | 0.14.0 |

## Origem e coleta

- O fetcher coleta um CSV por ano (`RESUMO_ANUAL_2000.CSV` a `RESUMO_ANUAL_AAAA.CSV`) pelo portal DataSAS da ANAC (`sas.anac.gov.br`, tema 2, "Dados Estatísticos do Transporte Aéreo, Dados Mensais Consolidados"). O portal não tem endereço por arquivo: é um formulário em que se escolhe o tema, lista-se a grade de arquivos (o tema não tem filtro de ano) e baixa-se um ZIP com o CSV. O fetcher extrai o CSV e o guarda com a data e hora da grade como data do arquivo.
- A grade traz também `BASE_10_ANOS.ZIP`, que reúne os arquivos de 2016 a 2026 num só CSV; o fetcher não o coleta (é redundante).
- **Redundância com `dados-estatisticos`** (conferida em 2026-12-17): os 38 campos e os valores são os do `Dados_Estatisticos.csv` dos dados abertos da ANAC, dividido por ano. Foram comparadas, campo a campo, 2.352 linhas de 2019 (setembro a dezembro) e 1.224 linhas de 2000 (janeiro): todas iguais. Mudam só os nomes das colunas (`EMPRESA (SIGLA)` aqui, `EMPRESA_SIGLA` lá) e a codificação (latin-1 aqui, UTF-8 lá). O conteúdo não é novo; o conjunto existe para quem prefere o histórico por ano e para conferir o consolidado.
- Atraso: o arquivo de 2019 estava em 2026-11-12 e o consolidado dos dados abertos, em 2026-12-17; os arquivos por ano podem estar atrás do consolidado.
- O cabeçalho do CSV é o mesmo em todos os anos conferidos (2000 e 2019); um cabeçalho que a fonte nunca publicou recusa o ano. Aspas soltas no meio de um nome (`LÍNEAS AÉREAS SURAMERICANAS "LAS"`) ficam como a fonte as publica.

## Conteúdo

- Conferido em 2026-12-17: 27 arquivos, de 2000 a 2026 (2000: 47.988 linhas; 2019: 37.850), mais o `BASE_10_ANOS.ZIP`. O contrato de colunas foi conferido com recortes reais do tema; nem todos os anos foram lidos de ponta a ponta.
- Não há linhas repetidas nem chave natural repetida (empresa, mês, origem, destino, natureza e grupo de voo) em 2019.
- Campos vazios são frequentes e significam "sem dado": em 2019, `assentos_quilometro_oferecidos`, `passageiros_quilometro_transportados` e `toneladas_quilometro_oferecidas` vêm vazios em cerca de 13% das linhas (empresas estrangeiras e voos sem medida), e `sigla_uf_origem` em 18% (aeródromos no exterior).
- Os tipos seguem o contrato de colunas: `mes` é inteiro de 32 bits; passageiros, carga, correio e bagagem (kg), combustível (L), distância (km), decolagens e assentos são `int32`; os indicadores acumulados (`assentos_quilometro_oferecidos`, `passageiros_quilometro_transportados`, `toneladas_quilometro_oferecidas`, `toneladas_quilometro_transportadas`, `carga_paga_km`, `carga_gratis_km`, `correio_km`) e `payload_kg` são `int64`.
- `horas_voadas` é `float64`: a fonte grava vírgula decimal e de uma a sete casas, e o conversor aceita vírgula ou ponto. Os demais números são inteiros.

## Variáveis

As descrições vêm da página de metadados do conjunto `dados-estatisticos` (26 de 38 colunas); as demais ficam como "Sem descrição oficial". O nome na fonte é o do cabeçalho do CSV.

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

- Dataset `anac/dados-estatisticos-resumo-anual`, particionado por `ano`; um Parquet por ano. O mês (`mes`) é uma coluna.
- Colunas tipadas pelo contrato: inteiros de 64 bits (indicadores acumulados e `payload_kg`), inteiros de 32 bits (`mes` e as demais quantidades), `horas_voadas` decimal de 64 bits (`float64`) e o resto texto. Um valor que não cabe no tipo recusa o ano em vez de virar nulo; o ano do dado é conferido contra o do nome do arquivo e o mês tem de estar entre 1 e 12.
- O campo vazio é nulo. A coluna `ano` sai do Parquet (o valor fica no caminho), por isso o Parquet tem 37 das 38 colunas do contrato.
- O Parquet é tipado desde o contrato de colunas (`schema_version` 2) e os nomes das colunas mudaram em relação ao esquema anterior do fetcher: por exemplo, `empresa_sigla` virou `codigo_icao_empresa`, `aeroporto_origem_sigla` virou `codigo_icao_aeroporto_origem`, `natureza` virou `natureza_voo`, `passageiros_pagos` virou `quantidade_passageiros_pagos` e `ask` virou `assentos_quilometro_oferecidos`. O mapa completo está no CHANGELOG do fetcher. Quem lê um lake com os nomes antigos precisa reconstruir a fonte: não basta reconverter por cima.

## Cuidados de uso

- **Não some com `dados-estatisticos`.** É o mesmo dado: juntar os dois duplica as linhas. Os dois datasets agora usam os mesmos nomes de coluna (`natureza_voo`, `quantidade_passageiros_pagos`...), o que facilita comparar um com o outro.
- **Dados revisáveis.** A ANAC regera os arquivos e revisa o histórico; o lake guarda a versão mais recente de cada ano.
- **Vazio não é zero.** Campos de medida vazios (`assentos_quilometro_oferecidos`, `passageiros_quilometro_transportados`, `combustivel_litros`...) ficam nulos; some com cuidado.
- **Natureza e grupo de voo** vêm em texto (`DOMÉSTICA`, `INTERNACIONAL`; `REGULAR`, `NÃO REGULAR`, `IMPRODUTIVO`).
- **Conferência limitada.** O contrato de colunas foi conferido com recortes reais de cada tema; anos que não estavam nesses recortes podem trazer valores fora do formato, e então o conversor recusa o ano com a coluna e um exemplo.

## Exemplos

Passageiros pagos por ano e natureza do voo:

```python
import duckdb

duckdb.sql("""
    SELECT ano, natureza_voo, sum(quantidade_passageiros_pagos) AS passageiros
    FROM read_parquet('lake/anac/dados-estatisticos-resumo-anual/**/*.parquet', hive_partitioning = true, union_by_name = true)
    GROUP BY ALL ORDER BY ano, natureza_voo
""").show()
```

Decolagens e horas voadas por empresa em 2019:

```python
import duckdb

duckdb.sql("""
    SELECT codigo_icao_empresa,
           sum(quantidade_decolagens) AS decolagens,
           sum(horas_voadas) AS horas_voadas
    FROM read_parquet('lake/anac/dados-estatisticos-resumo-anual/ano=2019/*.parquet', union_by_name = true)
    GROUP BY ALL ORDER BY decolagens DESC
""").show()
```

## Referências

- Portal DataSAS da ANAC (download de arquivos, tema "Dados Estatísticos do Transporte Aéreo, Dados Mensais Consolidados"): https://sas.anac.gov.br/sas/downloads/view/frmDownload
- Dados abertos da ANAC, Dados Estatísticos do Transporte Aéreo (o mesmo conteúdo, em um arquivo só): https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/voos-e-operacoes-aereas/dados-estatisticos-do-transporte-aereo
