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
    passageiros_pagos: "passageiros"
    passageiros_gratis: "passageiros"
    carga_paga_kg: "kg"
    carga_gratis_kg: "kg"
    correio_kg: "kg"
    ask: "assentos-quilômetro"
    rpk: "passageiros-quilômetro"
    atk: "toneladas-quilômetro"
    rtk: "toneladas-quilômetro"
    combustivel_litros: "litros"
    distancia_voada_km: "km"
    decolagens: "decolagens"
    carga_paga_km: "kg·km"
    carga_gratis_km: "kg·km"
    correio_km: "kg·km"
    assentos: "assentos"
    payload: "kg"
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
| Unidades de medida | `mes`: mês (1 a 12); `passageiros_pagos`: passageiros; `passageiros_gratis`: passageiros; `carga_paga_kg`: kg; `carga_gratis_kg`: kg; `correio_kg`: kg; `ask`: assentos-quilômetro; `rpk`: passageiros-quilômetro; `atk`: toneladas-quilômetro; `rtk`: toneladas-quilômetro; `combustivel_litros`: litros; `distancia_voada_km`: km; `decolagens`: decolagens; `carga_paga_km`: kg·km; `carga_gratis_km`: kg·km; `correio_km`: kg·km; `assentos`: assentos; `payload`: kg; `horas_voadas`: horas; `bagagem_kg`: kg |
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

- Conferido em 2026-12-17: 27 arquivos, de 2000 a 2026 (2000: 47.988 linhas; 2019: 37.850), mais o `BASE_10_ANOS.ZIP`.
- Não há linhas repetidas nem chave natural repetida (empresa, mês, origem, destino, natureza e grupo de voo) em 2019.
- Campos vazios são frequentes e significam "sem dado": em 2019, `ask`, `rpk` e `atk` vêm vazios em cerca de 13% das linhas (empresas estrangeiras e voos sem medida), e `aeroporto_origem_uf` em 18% (aeródromos no exterior).
- `horas_voadas` tem vírgula decimal e de uma a sete casas; os demais números são inteiros.

## Variáveis

As descrições vêm da página de metadados do conjunto `dados-estatisticos` (26 de 38 colunas); as demais ficam como "Sem descrição oficial". O nome na fonte é o do cabeçalho do CSV.

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `empresa_sigla` | `EMPRESA (SIGLA)` | texto | Empresa Aérea responsável por operar as etapas (sigla); corresponde ao campo EMPRESA (SIGLA). | — | todo |
| `empresa_nome` | `EMPRESA (NOME)` | texto | Empresa Aérea responsável por operar as etapas (nome); corresponde ao campo EMPRESA (NOME). | — | todo |
| `empresa_nacionalidade` | `EMPRESA (NACIONALIDADE)` | texto | Empresa Aérea responsável por operar as etapas (nacionalidade); corresponde ao campo EMPRESA (NACIONALIDADE). | valores nas amostras: `BRASILEIRA`, `ESTRANGEIRA` | todo |
| `mes` | `MÊS` | inteiro | Mês da data prevista para o início da primeira etapa de cada voo (campo "Ano e Mês"). | mês (1 a 12) | todo |
| `aeroporto_origem_sigla` | `AEROPORTO DE ORIGEM (SIGLA)` | texto | Sem descrição oficial. | — | todo |
| `aeroporto_origem_nome` | `AEROPORTO DE ORIGEM (NOME)` | texto | Sem descrição oficial. | — | todo |
| `aeroporto_origem_uf` | `AEROPORTO DE ORIGEM (UF)` | texto | Sem descrição oficial. | — | todo |
| `aeroporto_origem_regiao` | `AEROPORTO DE ORIGEM (REGIÃO)` | texto | Sem descrição oficial. | valores nas amostras: `CENTRO-OESTE`, `NORDESTE`, `NORTE`, `SUDESTE`, `SUL` | todo |
| `aeroporto_origem_pais` | `AEROPORTO DE ORIGEM (PAÍS)` | texto | Sem descrição oficial. | — | todo |
| `aeroporto_origem_continente` | `AEROPORTO DE ORIGEM (CONTINENTE)` | texto | Sem descrição oficial. | valores nas amostras: `AMÉRICA CENTRAL`, `AMÉRICA DO NORTE`, `AMÉRICA DO SUL`, `EUROPA`, `NÃO IDENTIFICADO`, `ÁFRICA`, `ÁSIA` | todo |
| `aeroporto_destino_sigla` | `AEROPORTO DE DESTINO (SIGLA)` | texto | Sem descrição oficial. | — | todo |
| `aeroporto_destino_nome` | `AEROPORTO DE DESTINO (NOME)` | texto | Sem descrição oficial. | — | todo |
| `aeroporto_destino_uf` | `AEROPORTO DE DESTINO (UF)` | texto | Sem descrição oficial. | — | todo |
| `aeroporto_destino_regiao` | `AEROPORTO DE DESTINO (REGIÃO)` | texto | Sem descrição oficial. | valores nas amostras: `CENTRO-OESTE`, `NORDESTE`, `NORTE`, `SUDESTE`, `SUL` | todo |
| `aeroporto_destino_pais` | `AEROPORTO DE DESTINO (PAÍS)` | texto | Sem descrição oficial. | — | todo |
| `aeroporto_destino_continente` | `AEROPORTO DE DESTINO (CONTINENTE)` | texto | Sem descrição oficial. | valores nas amostras: `AMÉRICA CENTRAL`, `AMÉRICA DO NORTE`, `AMÉRICA DO SUL`, `EUROPA`, `NÃO IDENTIFICADO`, `ÁFRICA`, `ÁSIA` | todo |
| `natureza` | `NATUREZA` | texto | Natureza das etapas: "Doméstico" se pouso e decolagem ocorrem no Brasil com empresa brasileira, "Internacional" caso contrário (campo "Natureza do Voo"). | valores nas amostras: `DOMÉSTICA`, `INTERNACIONAL` | todo |
| `grupo_de_voo` | `GRUPO DE VOO` | texto | Tipo de operação das etapas: improdutivas, regulares ou não regulares (campo "Tipo de Voo"). | valores nas amostras: `IMPRODUTIVO`, `NÃO REGULAR`, `REGULAR` | todo |
| `passageiros_pagos` | `PASSAGEIROS PAGOS` | inteiro | Passageiros que ocupam assentos comercializados ao público e geram receita à empresa aérea. | passageiros | todo |
| `passageiros_gratis` | `PASSAGEIROS GRÁTIS` | inteiro | Passageiros que ocupam assentos comercializados ao público mas não geram receita à empresa aérea. | passageiros | todo |
| `carga_paga_kg` | `CARGA PAGA (KG)` | inteiro | Quantidade total, em quilogramas, de bens transportados (exceto correio e bagagem) que geraram receita direta ou indireta (campo "Carga Paga"). | kg | todo |
| `carga_gratis_kg` | `CARGA GRÁTIS (KG)` | inteiro | Quantidade total, em quilogramas, de bens transportados (exceto correio e bagagem) que não geraram receita (campo "Carga Grátis"). | kg | todo |
| `correio_kg` | `CORREIO (KG)` | inteiro | Quantidade de objetos de rede postal transportados, em quilogramas (campo "Correio"). | kg | todo |
| `ask` | `ASK` | inteiro | Indicador de oferta (assentos-quilômetro oferecidos), citado na visão geral da fonte; sem definição detalhada na página de metadados. | assentos-quilômetro | todo |
| `rpk` | `RPK` | inteiro | Indicador de demanda (passageiros-quilômetro transportados), citado na visão geral da fonte; sem definição detalhada na página de metadados. | passageiros-quilômetro | todo |
| `atk` | `ATK` | inteiro | Volume de tonelada-quilômetro oferecida: soma do produto entre o payload (em kg) e a distância das etapas, dividido por 1.000. | toneladas-quilômetro | todo |
| `rtk` | `RTK` | inteiro | Volume de toneladas-quilômetros transportadas: soma do produto entre os quilogramas carregados pagos (75 kg por passageiro) e a distância das etapas, dividido por 1.000. | toneladas-quilômetro | todo |
| `combustivel_litros` | `COMBUSTÍVEL (LITROS)` | inteiro | Combustível consumido na etapa, em litros; só existe para empresas brasileiras. | litros | todo |
| `distancia_voada_km` | `DISTÂNCIA VOADA (KM)` | inteiro | Distância entre os aeródromos de origem e destino da etapa, em quilômetros, considerando a curvatura da Terra (campo "Distância"). | km | todo |
| `decolagens` | `DECOLAGENS` | inteiro | Número de decolagens entre os aeródromos de origem e destino da etapa. | decolagens | todo |
| `carga_paga_km` | `CARGA PAGA KM` | inteiro | Volume de carga paga em cada quilômetro: soma do produto entre a carga paga (kg) e a distância das etapas. | kg·km | todo |
| `carga_gratis_km` | `CARGA GRATIS KM` | inteiro | Volume de carga grátis em cada quilômetro: soma do produto entre a carga grátis (kg) e a distância das etapas. | kg·km | todo |
| `correio_km` | `CORREIO KM` | inteiro | Volume de correio em cada quilômetro: soma do produto entre o correio (kg) e a distância das etapas. | kg·km | todo |
| `assentos` | `ASSENTOS` | inteiro | Número de assentos disponíveis em cada etapa, conforme a configuração da aeronave. | assentos | todo |
| `payload` | `PAYLOAD` | inteiro | Capacidade total de peso da aeronave, em quilogramas, disponível para passageiros, carga e correio (payload). | kg | todo |
| `horas_voadas` | `HORAS VOADAS` | decimal (float64) | Número de horas de voo entre os aeródromos de origem e destino da etapa. | horas | todo |
| `bagagem_kg` | `BAGAGEM (KG)` | inteiro | Quantidade total de bagagem despachada, em quilogramas (campo "Bagagem"). | kg | todo |

## No lake

- Dataset `anac/dados-estatisticos-resumo-anual`, particionado por `ano`; um Parquet por ano. O mês (`mes`) é uma coluna.
- Colunas tipadas: números inteiros de 64 bits, `horas_voadas` decimal de 64 bits (`float64`), `mes` inteiro de 32 bits e o resto texto. Um valor que não cabe no tipo recusa o ano em vez de virar nulo; o ano do dado é conferido contra o do nome do arquivo e o mês tem de estar entre 1 e 12.
- O campo vazio é nulo. A coluna `ano` sai do Parquet (o valor fica no caminho).

## Cuidados de uso

- **Não some com `dados-estatisticos`.** É o mesmo dado: juntar os dois duplica as linhas.
- **Dados revisáveis.** A ANAC regera os arquivos e revisa o histórico; o lake guarda a versão mais recente de cada ano.
- **Vazio não é zero.** Campos de medida vazios (`ask`, `rpk`, `combustivel_litros`...) ficam nulos; some com cuidado.
- **Natureza e grupo de voo** vêm em texto (`DOMÉSTICA`, `INTERNACIONAL`; `REGULAR`, `NÃO REGULAR`, `IMPRODUTIVO`).

## Exemplos

Passageiros pagos por ano e natureza do voo:

```python
import duckdb

duckdb.sql("""
    SELECT ano, natureza, sum(passageiros_pagos) AS passageiros
    FROM read_parquet('lake/anac/dados-estatisticos-resumo-anual/**/*.parquet', hive_partitioning = true, union_by_name = true)
    GROUP BY ALL ORDER BY ano, natureza
""").show()
```

## Referências

- Portal DataSAS da ANAC (download de arquivos, tema "Dados Estatísticos do Transporte Aéreo, Dados Mensais Consolidados"): https://sas.anac.gov.br/sas/downloads/view/frmDownload
- Dados abertos da ANAC, Dados Estatísticos do Transporte Aéreo (o mesmo conteúdo, em um arquivo só): https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/voos-e-operacoes-aereas/dados-estatisticos-do-transporte-aereo
