---
dataset:
  id: dados-estatisticos-microdados-combinada
  fonte: anac
  titulo: "Dados Estatísticos do Transporte Aéreo: microdados, combinada"
  resumo: "Os microdados do transporte aéreo na tabela “combinada” da ANAC: uma linha por etapa combinada por escala, com empresa, aeródromos, horários reais, passageiros, bagagem, carga e correio, e o COTRAN. Sem o equipamento e sem as medidas de produção da tabela básica."
  orgao: Agência Nacional de Aviação Civil (ANAC)
  pagina_oficial: https://sas.anac.gov.br/sas/downloads/view/frmDownload
  licenca: "Não informada pela fonte: os dados são públicos pela Lei de Acesso à Informação (Lei 12.527/2011) (conferido em 2026-12-17)."
  periodicidade: "mensal, com cerca de um mês e meio de atraso; a ANAC regera arquivos antigos"
  cobertura: {inicio: "2000-01", fim: "em-curso"}
  unidade: "uma etapa combinada de voo (de um aeródromo a outro, com a escala), de uma empresa, em um dia"
  granularidade: {espacial: "Brasil e exterior (etapa entre dois aeródromos)", temporal: "mês (um registro por dia de voo)"}
  formato_bruto: "ZIP mensal (`COMBINADAAAAA-MM.ZIP`) com um `.txt` delimitado por ponto e vírgula, latin-1, texto entre aspas e decimal com vírgula; o portal entrega esse ZIP dentro de outro ZIP"
  lake: {estado: convertido, particoes: [ano, mes], chave: [codigo_combinada], colunas: 90}
  unidades_de_medida:
    codigo_combinada: "identificador"
    codigo_empresa: "identificador"
    codigo_interno_di: "identificador"
    ano_voo: "ano"
    semestre_voo: "1 ou 2"
    trimestre_voo: "1 a 4"
    mes_voo: "1 a 12"
    semana_voo: "semana do ano"
    dia_voo: "1 a 31"
    ano_mes_voo: "AAAAMM"
    codigo_interno_tipo_linha: "identificador"
    ano_partida_real: "ano"
    semestre_partida_real: "1 ou 2"
    trimestre_partida_real: "1 a 4"
    mes_partida_real: "1 a 12"
    semana_partida_real: "semana do ano"
    dia_partida_real: "1 a 31"
    ano_mes_partida_real: "AAAAMM"
    codigo_interno_aerodromo_origem: "identificador"
    numero_etapa: "—"
    ano_chegada_real: "ano"
    semestre_chegada_real: "1 ou 2"
    trimestre_chegada_real: "1 a 4"
    mes_chegada_real: "1 a 12"
    semana_chegada_real: "semana do ano"
    dia_chegada_real: "1 a 31"
    ano_mes_chegada_real: "AAAAMM"
    codigo_interno_aerodromo_destino: "identificador"
    quantidade_escalas_destino: "—"
    quantidade_passageiros_pagos: "passageiros"
    quantidade_passageiros_gratis: "passageiros"
    bagagem_livre_kg: "kg"
    bagagem_excesso_kg: "kg"
    carga_paga_kg: "kg"
    carga_gratis_kg: "kg"
    correio_kg: "kg"
    codigo_interno_arquivo: "identificador"
    numero_linha: "—"
  dados_pessoais: nenhum
  eras: []
  revisado_em: '2026-12-17'
  versao_fetcher: 0.14.0
---

# Dados Estatísticos do Transporte Aéreo: microdados, combinada

## Resumo

Os microdados do transporte aéreo na tabela “combinada” da ANAC: uma linha por etapa combinada por escala, com empresa, aeródromos, horários reais, passageiros, bagagem, carga e correio, e o COTRAN. Sem o equipamento e sem as medidas de produção da tabela básica.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `anac/dados-estatisticos-microdados-combinada` |
| Órgão | Agência Nacional de Aviação Civil (ANAC) |
| Página oficial | https://sas.anac.gov.br/sas/downloads/view/frmDownload |
| Licença | Não informada pela fonte: os dados são públicos pela Lei de Acesso à Informação (Lei 12.527/2011) (conferido em 2026-12-17). |
| Periodicidade | mensal, com cerca de um mês e meio de atraso; a ANAC regera arquivos antigos |
| Cobertura | 2000-01 a em-curso |
| Unidade (uma linha) | uma etapa combinada de voo (de um aeródromo a outro, com a escala), de uma empresa, em um dia |
| Granularidade | espacial: Brasil e exterior (etapa entre dois aeródromos); temporal: mês (um registro por dia de voo) |
| Formato bruto | ZIP mensal (`COMBINADAAAAA-MM.ZIP`) com um `.txt` delimitado por ponto e vírgula, latin-1, texto entre aspas e decimal com vírgula; o portal entrega esse ZIP dentro de outro ZIP |
| Estado no lake | convertido |
| Partições | `ano`, `mes` |
| Chave | `codigo_combinada` |
| Colunas | 90 |
| Unidades de medida | `codigo_combinada`: identificador; `codigo_empresa`: identificador; `codigo_interno_di`: identificador; `ano_voo`: ano; `semestre_voo`: 1 ou 2; `trimestre_voo`: 1 a 4; `mes_voo`: 1 a 12; `semana_voo`: semana do ano; `dia_voo`: 1 a 31; `ano_mes_voo`: AAAAMM; `codigo_interno_tipo_linha`: identificador; `ano_partida_real`: ano; `semestre_partida_real`: 1 ou 2; `trimestre_partida_real`: 1 a 4; `mes_partida_real`: 1 a 12; `semana_partida_real`: semana do ano; `dia_partida_real`: 1 a 31; `ano_mes_partida_real`: AAAAMM; `codigo_interno_aerodromo_origem`: identificador; `numero_etapa`: —; `ano_chegada_real`: ano; `semestre_chegada_real`: 1 ou 2; `trimestre_chegada_real`: 1 a 4; `mes_chegada_real`: 1 a 12; `semana_chegada_real`: semana do ano; `dia_chegada_real`: 1 a 31; `ano_mes_chegada_real`: AAAAMM; `codigo_interno_aerodromo_destino`: identificador; `quantidade_escalas_destino`: —; `quantidade_passageiros_pagos`: passageiros; `quantidade_passageiros_gratis`: passageiros; `bagagem_livre_kg`: kg; `bagagem_excesso_kg`: kg; `carga_paga_kg`: kg; `carga_gratis_kg`: kg; `correio_kg`: kg; `codigo_interno_arquivo`: identificador; `numero_linha`: — |
| Dados pessoais | nenhum |
| Eras | nenhuma |
| Revisado em | 2026-12-17 |
| Versão do fetcher | 0.14.0 |

## Origem e coleta

- O fetcher coleta um arquivo por mês (`COMBINADAAAAA-MM.ZIP`) pelo portal DataSAS da ANAC (`sas.anac.gov.br`, tema 1, "Dados Estatísticos do Transporte Aéreo, Microdados"), que não tem endereço por arquivo: é um formulário em que se escolhe o tema e o ano, lista-se a grade e baixa-se um ZIP. O download é um ZIP que contém outro ZIP (o arquivo que a ANAC chama de `COMBINADAAAAA-MM.ZIP`), e o `.txt` está dentro deste. O fetcher guarda o ZIP interno, como a fonte o nomeia, com a data e hora da grade como data do arquivo.
- Conferido em 2026-12-17: a grade tem 24 arquivos por ano (12 `BASICA` e 12 `COMBINADA`) de 2000 a 2025 e 20 em 2026 (janeiro a outubro); nenhum vazio. O mês corrente e os três anteriores podem não estar na grade: o fetcher os trata como "ainda não publicado".
- O `.txt` tem o mesmo cabeçalho em todos os arquivos conferidos (2000-01, 2010-07, 2019-01 e 2026), com os nomes de coluna em `snake_case`; um cabeçalho que a fonte nunca publicou recusa o mês.
- A tabela `COMBINADA` tem 90 colunas: as comuns com a `BASICA` (`dados-estatisticos-microdados-basica`) mais `codigo_cotran` e `descricao_cotran`, e sem o equipamento, o combustível, a distância, as horas voadas e as medidas de produção. `quantidade_escalas_destino` só tem valor aqui. A granularidade é outra (cerca de 2,4 vezes mais linhas por mês); não use uma no lugar da outra.

## Conteúdo

- Conferido em 2026-12-17 com 2 meses (2019-01 com 215.598 linhas e 2026-01 com 209.454; o mesmo cabeçalho de 90 colunas): `codigo_combinada` é único em cada arquivo e ano e mês de referência valem o do nome do arquivo. O contrato de colunas foi conferido com recortes reais de cada tema.
- Vazios frequentes (nulos no Parquet): `codigo_cotran` e `descricao_cotran` (cerca de 5% das linhas), as bagagens (cerca de 5%), `sigla_uf_origem`, `sigla_uf_destino`, `nome_regiao_origem` e `nome_regiao_destino` (aeródromos no exterior).
- `codigo_di` traz, além de dígitos, letras.
- Tipos reais, de acordo com o contrato: `data_voo`, `data_partida_real` e `data_chegada_real` são `date`; `hora_partida_real` e `hora_chegada_real` são `time` (hora do dia, sem fuso informado pela fonte); `data_hora_sistema` é `timestamp`, sem fuso. Os campos de calendário (`ano_voo`, `mes_voo`, `semana_voo`, `dia_voo`, `ano_mes_voo` e os equivalentes de partida e chegada), `numero_etapa`, `quantidade_escalas_destino`, `numero_linha` e as quantidades de passageiros (`quantidade_passageiros_pagos`, `quantidade_passageiros_gratis`) são inteiros de 32 bits; bagagens, carga e correio em quilogramas (`bagagem_livre_kg`, `bagagem_excesso_kg`, `carga_paga_kg`, `carga_gratis_kg`, `correio_kg`) são `int64`. Não há colunas decimais nesta tabela. O resto é texto.

## Variáveis

As descrições abaixo são do próprio nome das colunas e do conteúdo observado: não foi encontrado dicionário de dados publicado pela ANAC para este conjunto. O nome na fonte é o mesmo do lake.

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `codigo_combinada` | `id_combinada` | texto | Identificador único da linha na tabela combinada dos microdados. | — | — |
| `codigo_empresa` | `id_empresa` | texto | Identificador da empresa aérea na base da ANAC. | — | — |
| `codigo_icao_empresa` | `sg_empresa_icao` | texto | Sigla ICAO da empresa aérea. | — | — |
| `codigo_iata_empresa` | `sg_empresa_iata` | texto | Sigla IATA da empresa aérea; sem valor quando a empresa não tem. | — | — |
| `nome_empresa` | `nm_empresa` | texto | Nome da empresa aérea. | — | — |
| `nome_pais_empresa` | `nm_pais` | texto | País da empresa aérea. | — | — |
| `descricao_tipo_empresa` | `ds_tipo_empresa` | texto | Tipos de operação em que a empresa está autorizada, em lista separada por vírgulas. | — | — |
| `numero_voo` | `nr_voo` | texto | Número do voo, como texto: os zeros à esquerda são parte do valor. | — | — |
| `numero_singular` | `nr_singular` | texto | Número singular do voo, como texto de três dígitos. | — | — |
| `codigo_interno_di` | `id_di` | texto | Identificador do código de autorização do voo (DI). | — | — |
| `codigo_di` | `cd_di` | texto | Código de autorização do voo (DI): um dígito ou uma letra; `0` é o regular previsto no HOTRAN. | — | — |
| `descricao_di` | `ds_di` | texto | Descrição do código de autorização do voo (DI). | — | — |
| `descricao_grupo_di` | `ds_grupo_di` | texto | Grupo do código de autorização: regular, não regular ou improdutivo. | — | — |
| `data_voo` | `dt_referencia` | data | Data do voo (data de referência do registro). | — | — |
| `ano_voo` | `nr_ano_referencia` | inteiro | Ano do voo. | — | — |
| `semestre_voo` | `nr_semestre_referencia` | inteiro | Semestre do voo (1 ou 2). | — | — |
| `nome_semestre_voo` | `nm_semestre_referencia` | texto | Semestre do voo, por extenso. | — | — |
| `trimestre_voo` | `nr_trimestre_referencia` | inteiro | Trimestre do voo (1 a 4). | — | — |
| `nome_trimestre_voo` | `nm_trimestre_referencia` | texto | Trimestre do voo, por extenso. | — | — |
| `mes_voo` | `nr_mes_referencia` | inteiro | Mês do voo (1 a 12). | — | — |
| `nome_mes_voo` | `nm_mes_referencia` | texto | Mês do voo, por extenso. | — | — |
| `semana_voo` | `nr_semana_referencia` | inteiro | Semana do ano do voo. | — | — |
| `nome_dia_semana_voo` | `nm_dia_semana_referencia` | texto | Dia da semana do voo, por extenso. | — | — |
| `dia_voo` | `nr_dia_referencia` | inteiro | Dia do mês do voo (1 a 31). | — | — |
| `ano_mes_voo` | `nr_ano_mes_referencia` | inteiro | Ano e mês do voo, como número `AAAAMM`. | — | — |
| `codigo_interno_tipo_linha` | `id_tipo_linha` | texto | Identificador do tipo de linha aérea. | — | — |
| `codigo_tipo_linha` | `cd_tipo_linha` | texto | Código do tipo de linha aérea. | — | — |
| `descricao_tipo_linha` | `ds_tipo_linha` | texto | Tipo de linha aérea (doméstica, internacional, mista, cargueira...). | — | — |
| `descricao_natureza_tipo_linha` | `ds_natureza_tipo_linha` | texto | Natureza da linha: doméstica ou internacional. | — | — |
| `descricao_servico_tipo_linha` | `ds_servico_tipo_linha` | texto | Serviço da linha: passageiro, cargueiro ou outro. | — | — |
| `descricao_natureza_etapa` | `ds_natureza_etapa` | texto | Natureza da etapa: doméstica ou internacional. | — | — |
| `hora_partida_real` | `hr_partida_real` | hora | Hora real de partida da etapa; a fonte não informa o fuso. | — | — |
| `data_partida_real` | `dt_partida_real` | data | Data real de partida da etapa. | — | — |
| `ano_partida_real` | `nr_ano_partida_real` | inteiro | Ano da partida real. | — | — |
| `semestre_partida_real` | `nr_semestre_partida_real` | inteiro | Semestre da partida real (1 ou 2). | — | — |
| `nome_semestre_partida_real` | `nm_semestre_partida_real` | texto | Semestre da partida real, por extenso. | — | — |
| `trimestre_partida_real` | `nr_trimestre_partida_real` | inteiro | Trimestre da partida real (1 a 4). | — | — |
| `nome_trimestre_partida_real` | `nm_trimestre_partida_real` | texto | Trimestre da partida real, por extenso. | — | — |
| `mes_partida_real` | `nr_mes_partida_real` | inteiro | Mês da partida real (1 a 12). | — | — |
| `nome_mes_partida_real` | `nm_mes_partida_real` | texto | Mês da partida real, por extenso. | — | — |
| `semana_partida_real` | `nr_semana_partida_real` | inteiro | Semana do ano da partida real. | — | — |
| `nome_dia_semana_partida_real` | `nm_dia_semana_partida_real` | texto | Dia da semana da partida real, por extenso. | — | — |
| `dia_partida_real` | `nr_dia_partida_real` | inteiro | Dia do mês da partida real (1 a 31). | — | — |
| `ano_mes_partida_real` | `nr_ano_mes_partida_real` | inteiro | Ano e mês da partida real, como número `AAAAMM`. | — | — |
| `codigo_interno_aerodromo_origem` | `id_aerodromo_origem` | texto | Identificador do aeródromo de origem. | — | — |
| `codigo_icao_origem` | `sg_icao_origem` | texto | Código ICAO do aeródromo de origem. | — | — |
| `codigo_iata_origem` | `sg_iata_origem` | texto | Código IATA do aeródromo de origem; sem valor quando não tem. | — | — |
| `nome_aerodromo_origem` | `nm_aerodromo_origem` | texto | Nome do aeródromo de origem. | — | — |
| `nome_municipio_origem` | `nm_municipio_origem` | texto | Município do aeródromo de origem. | — | — |
| `sigla_uf_origem` | `sg_uf_origem` | texto | Sigla da UF do aeródromo de origem; sem valor no exterior. | — | — |
| `nome_regiao_origem` | `nm_regiao_origem` | texto | Região do aeródromo de origem; sem valor no exterior. | — | — |
| `nome_pais_origem` | `nm_pais_origem` | texto | País do aeródromo de origem. | — | — |
| `nome_continente_origem` | `nm_continente_origem` | texto | Continente do aeródromo de origem. | — | — |
| `numero_etapa` | `nr_etapa` | inteiro | Número da etapa dentro do voo. | — | — |
| `hora_chegada_real` | `hr_chegada_real` | hora | Hora real de chegada da etapa; a fonte não informa o fuso. | — | — |
| `data_chegada_real` | `dt_chegada_real` | data | Data real de chegada da etapa. | — | — |
| `ano_chegada_real` | `nr_ano_chegada_real` | inteiro | Ano da chegada real. | — | — |
| `semestre_chegada_real` | `nr_semestre_chegada_real` | inteiro | Semestre da chegada real (1 ou 2). | — | — |
| `nome_semestre_chegada_real` | `nm_semestre_chegada_real` | texto | Semestre da chegada real, por extenso. | — | — |
| `trimestre_chegada_real` | `nr_trimestre_chegada_real` | inteiro | Trimestre da chegada real (1 a 4). | — | — |
| `nome_trimestre_chegada_real` | `nm_trimestre_chegada_real` | texto | Trimestre da chegada real, por extenso. | — | — |
| `mes_chegada_real` | `nr_mes_chegada_real` | inteiro | Mês da chegada real (1 a 12). | — | — |
| `nome_mes_chegada_real` | `nm_mes_chegada_real` | texto | Mês da chegada real, por extenso. | — | — |
| `semana_chegada_real` | `nr_semana_chegada_real` | inteiro | Semana do ano da chegada real. | — | — |
| `nome_dia_semana_chegada_real` | `nm_dia_semana_chegada_real` | texto | Dia da semana da chegada real, por extenso. | — | — |
| `dia_chegada_real` | `nr_dia_chegada_real` | inteiro | Dia do mês da chegada real (1 a 31). | — | — |
| `ano_mes_chegada_real` | `nr_ano_mes_chegada_real` | inteiro | Ano e mês da chegada real, como número `AAAAMM`. | — | — |
| `codigo_interno_aerodromo_destino` | `id_aerodromo_destino` | texto | Identificador do aeródromo de destino. | — | — |
| `codigo_icao_destino` | `sg_icao_destino` | texto | Código ICAO do aeródromo de destino. | — | — |
| `codigo_iata_destino` | `sg_iata_destino` | texto | Código IATA do aeródromo de destino; sem valor quando não tem. | — | — |
| `nome_aerodromo_destino` | `nm_aerodromo_destino` | texto | Nome do aeródromo de destino. | — | — |
| `nome_municipio_destino` | `nm_municipio_destino` | texto | Município do aeródromo de destino. | — | — |
| `sigla_uf_destino` | `sg_uf_destino` | texto | Sigla da UF do aeródromo de destino; sem valor no exterior. | — | — |
| `nome_regiao_destino` | `nm_regiao_destino` | texto | Região do aeródromo de destino; sem valor no exterior. | — | — |
| `nome_pais_destino` | `nm_pais_destino` | texto | País do aeródromo de destino. | — | — |
| `nome_continente_destino` | `nm_continente_destino` | texto | Continente do aeródromo de destino. | — | — |
| `quantidade_escalas_destino` | `nr_escala_destino` | inteiro | Número de escalas até o destino; só na tabela combinada (vazio na básica). | — | — |
| `codigo_cotran` | `cd_cotran` | texto | Código COTRAN da etapa; só na tabela combinada. | — | — |
| `descricao_cotran` | `ds_cotran` | texto | Descrição do código COTRAN da etapa; só na tabela combinada. | — | — |
| `quantidade_passageiros_pagos` | `nr_passag_pagos` | inteiro | Passageiros pagos na etapa. | — | — |
| `quantidade_passageiros_gratis` | `nr_passag_gratis` | inteiro | Passageiros grátis na etapa. | — | — |
| `bagagem_livre_kg` | `kg_bagagem_livre` | inteiro | Bagagem despachada dentro da franquia, em quilogramas. | kg | — |
| `bagagem_excesso_kg` | `kg_bagagem_excesso` | inteiro | Bagagem despachada em excesso, em quilogramas. | kg | — |
| `carga_paga_kg` | `kg_carga_paga` | inteiro | Carga paga transportada, em quilogramas. | kg | — |
| `carga_gratis_kg` | `kg_carga_gratis` | inteiro | Carga grátis transportada, em quilogramas. | kg | — |
| `correio_kg` | `kg_correio` | inteiro | Correio transportado, em quilogramas. | kg | — |
| `codigo_interno_arquivo` | `id_arquivo` | texto | Identificador do arquivo de origem enviado pela empresa. | — | — |
| `nome_arquivo` | `nm_arquivo` | texto | Nome do arquivo de origem enviado pela empresa. | — | — |
| `numero_linha` | `nr_linha` | inteiro | Número da linha no arquivo de origem. | — | — |
| `data_hora_sistema` | `dt_sistema` | data e hora | Instante em que a linha entrou na base da ANAC, sem fuso informado. | — | — |

## No lake

- Dataset `anac/dados-estatisticos-microdados-combinada`, particionado por `ano`, `mes`; um Parquet por mês. As colunas `ano_voo` e `mes_voo` ficam no dado (são atributos da linha); o ano e o mês do dado são conferidos contra o do nome do arquivo.
- Colunas tipadas pelo contrato: 53 de texto, 26 inteiros de 32 bits, 5 inteiros de 64 bits, 3 datas, 2 horas e 1 data e hora. Textos ficam como a fonte os publica (inclusive espaços nas pontas e zeros à esquerda). Um valor que não cabe no tipo recusa o mês em vez de virar nulo.
- O campo vazio é nulo. A leitura do arquivo (aspas, codificação latin-1) é a do leitor do fetcher.
- O Parquet é tipado desde o contrato de colunas (`schema_version` 2) e os nomes das colunas mudaram em relação ao esquema anterior do fetcher: por exemplo, `id_combinada` virou `codigo_combinada`, `dt_referencia` virou `data_voo`, `nr_ano_referencia` virou `ano_voo`, `cd_cotran` virou `codigo_cotran` e `kg_carga_paga` virou `carga_paga_kg`. O mapa completo está no CHANGELOG do fetcher. Quem lê um lake com os nomes antigos precisa reconstruir a fonte: não basta reconverter por cima.

## Cuidados de uso

- **Uma linha é uma etapa combinada**, não um voo, e a tabela repete etapas que a `BASICA` também traz com outra forma: não some as duas.
- **Volume.** Cada mês tem cerca de 210 mil linhas e 90 colunas; leia por partição.
- **Tipos reais, texto com espaços.** Datas, horas, contagens e pesos já são tipados; os textos ficam como a fonte publica, com espaços nas pontas (`nome_semestre_voo`), e `numero_voo` e `numero_singular` são texto para preservar os zeros à esquerda.
- **Horas e instantes sem fuso.** `hora_partida_real`, `hora_chegada_real` e `data_hora_sistema` não trazem fuso: a fonte não o informa.
- **Dados revisáveis.** A ANAC regera arquivos antigos; o lake guarda a versão mais recente de cada mês.
- **Conferência limitada.** O contrato foi conferido com recortes reais de cada tema; um mês com valor fora do formato é recusado pelo conversor, com a coluna e um exemplo.

## Exemplos

Etapas e passageiros pagos por ano e natureza da etapa:

```python
import duckdb

duckdb.sql("""
    SELECT ano, descricao_natureza_etapa, count(*) AS etapas, sum(quantidade_passageiros_pagos) AS passageiros
    FROM read_parquet('lake/anac/dados-estatisticos-microdados-combinada/**/*.parquet', hive_partitioning = true, union_by_name = true)
    GROUP BY ALL ORDER BY ano, descricao_natureza_etapa
""").show()
```

Passageiros pagos por dia de partida em um mês, usando a data tipada:

```python
import duckdb

duckdb.sql("""
    SELECT data_partida_real, sum(quantidade_passageiros_pagos) AS passageiros
    FROM read_parquet('lake/anac/dados-estatisticos-microdados-combinada/**/*.parquet', hive_partitioning = true, union_by_name = true)
    WHERE ano = 2026 AND mes = 1
    GROUP BY ALL ORDER BY data_partida_real
""").show()
```

## Referências

- Portal DataSAS da ANAC (download de arquivos, tema "Dados Estatísticos do Transporte Aéreo, Microdados"): https://sas.anac.gov.br/sas/downloads/view/frmDownload
- Dados Estatísticos do Transporte Aéreo (dados abertos da ANAC): https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/voos-e-operacoes-aereas/dados-estatisticos-do-transporte-aereo
