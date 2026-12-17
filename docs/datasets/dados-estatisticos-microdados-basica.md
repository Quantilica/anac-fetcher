---
dataset:
  id: dados-estatisticos-microdados-basica
  fonte: anac
  titulo: "Dados Estatísticos do Transporte Aéreo: microdados, básica"
  resumo: "Os microdados do transporte aéreo: uma linha por etapa de voo, com empresa, aeródromos de origem e destino, equipamento, horários reais, passageiros, carga, combustível e as medidas de produção (ASK, RPK, ATK, RTK). A tabela “básica” da ANAC."
  orgao: Agência Nacional de Aviação Civil (ANAC)
  pagina_oficial: https://sas.anac.gov.br/sas/downloads/view/frmDownload
  licenca: "Não informada pela fonte: os dados são públicos pela Lei de Acesso à Informação (Lei 12.527/2011) (conferido em 2026-12-17)."
  periodicidade: "mensal, com cerca de um mês e meio de atraso; a ANAC regera arquivos antigos"
  cobertura: {inicio: "2000-01", fim: "em-curso"}
  unidade: "uma etapa de voo (de um aeródromo a outro), de uma empresa, em um dia"
  granularidade: {espacial: "Brasil e exterior (etapa entre dois aeródromos)", temporal: "mês (um registro por dia de voo)"}
  formato_bruto: "ZIP mensal (`BASICAAAAA-MM.ZIP`) com um `.txt` delimitado por ponto e vírgula, latin-1, texto entre aspas e decimal com vírgula; o portal entrega esse ZIP dentro de outro ZIP"
  lake: {estado: convertido, particoes: [ano, mes], chave: [codigo_basica], colunas: 111}
  unidades_de_medida:
    codigo_basica: "identificador"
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
    codigo_interno_equipamento: "identificador"
    codigo_interno_aerodromo_destino: "identificador"
    quantidade_escalas_destino: "—"
    combustivel_litros: "litros"
    quantidade_assentos_ofertados: "assentos"
    payload_kg: "kg"
    distancia_km: "km"
    quantidade_passageiros_pagos: "passageiros"
    quantidade_passageiros_gratis: "passageiros"
    bagagem_livre_kg: "kg"
    bagagem_excesso_kg: "kg"
    carga_paga_kg: "kg"
    carga_gratis_kg: "kg"
    correio_kg: "kg"
    quantidade_decolagens: "decolagens"
    horas_voadas: "horas"
    peso_kg: "kg"
    velocidade_media_kmh: "km/h; `Inf` vira nulo"
    passageiros_gratis_quilometro: "passageiros·km"
    carga_paga_quilometro: "kg·km"
    carga_gratis_quilometro: "kg·km"
    correio_quilometro: "kg·km"
    bagagem_paga_quilometro: "kg·km"
    bagagem_gratis_quilometro: "kg·km"
    assentos_quilometro_oferecidos: "assentos·km"
    passageiros_quilometro_transportados: "passageiros·km"
    toneladas_quilometro_oferecidas: "toneladas·km"
    toneladas_quilometro_transportadas: "toneladas·km"
    codigo_interno_arquivo: "identificador"
    numero_linha: "—"
  dados_pessoais: nenhum
  eras: []
  revisado_em: '2026-12-17'
  versao_fetcher: 0.14.0
---

# Dados Estatísticos do Transporte Aéreo: microdados, básica

## Resumo

Os microdados do transporte aéreo: uma linha por etapa de voo, com empresa, aeródromos de origem e destino, equipamento, horários reais, passageiros, carga, combustível e as medidas de produção (ASK, RPK, ATK, RTK). A tabela “básica” da ANAC.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `anac/dados-estatisticos-microdados-basica` |
| Órgão | Agência Nacional de Aviação Civil (ANAC) |
| Página oficial | https://sas.anac.gov.br/sas/downloads/view/frmDownload |
| Licença | Não informada pela fonte: os dados são públicos pela Lei de Acesso à Informação (Lei 12.527/2011) (conferido em 2026-12-17). |
| Periodicidade | mensal, com cerca de um mês e meio de atraso; a ANAC regera arquivos antigos |
| Cobertura | 2000-01 a em-curso |
| Unidade (uma linha) | uma etapa de voo (de um aeródromo a outro), de uma empresa, em um dia |
| Granularidade | espacial: Brasil e exterior (etapa entre dois aeródromos); temporal: mês (um registro por dia de voo) |
| Formato bruto | ZIP mensal (`BASICAAAAA-MM.ZIP`) com um `.txt` delimitado por ponto e vírgula, latin-1, texto entre aspas e decimal com vírgula; o portal entrega esse ZIP dentro de outro ZIP |
| Estado no lake | convertido |
| Partições | `ano`, `mes` |
| Chave | `codigo_basica` |
| Colunas | 111 |
| Unidades de medida | `codigo_basica`: identificador; `codigo_empresa`: identificador; `codigo_interno_di`: identificador; `ano_voo`: ano; `semestre_voo`: 1 ou 2; `trimestre_voo`: 1 a 4; `mes_voo`: 1 a 12; `semana_voo`: semana do ano; `dia_voo`: 1 a 31; `ano_mes_voo`: AAAAMM; `codigo_interno_tipo_linha`: identificador; `ano_partida_real`: ano; `semestre_partida_real`: 1 ou 2; `trimestre_partida_real`: 1 a 4; `mes_partida_real`: 1 a 12; `semana_partida_real`: semana do ano; `dia_partida_real`: 1 a 31; `ano_mes_partida_real`: AAAAMM; `codigo_interno_aerodromo_origem`: identificador; `numero_etapa`: —; `ano_chegada_real`: ano; `semestre_chegada_real`: 1 ou 2; `trimestre_chegada_real`: 1 a 4; `mes_chegada_real`: 1 a 12; `semana_chegada_real`: semana do ano; `dia_chegada_real`: 1 a 31; `ano_mes_chegada_real`: AAAAMM; `codigo_interno_equipamento`: identificador; `codigo_interno_aerodromo_destino`: identificador; `quantidade_escalas_destino`: —; `combustivel_litros`: litros; `quantidade_assentos_ofertados`: assentos; `payload_kg`: kg; `distancia_km`: km; `quantidade_passageiros_pagos`: passageiros; `quantidade_passageiros_gratis`: passageiros; `bagagem_livre_kg`: kg; `bagagem_excesso_kg`: kg; `carga_paga_kg`: kg; `carga_gratis_kg`: kg; `correio_kg`: kg; `quantidade_decolagens`: decolagens; `horas_voadas`: horas; `peso_kg`: kg; `velocidade_media_kmh`: km/h; `Inf` vira nulo; `passageiros_gratis_quilometro`: passageiros·km; `carga_paga_quilometro`: kg·km; `carga_gratis_quilometro`: kg·km; `correio_quilometro`: kg·km; `bagagem_paga_quilometro`: kg·km; `bagagem_gratis_quilometro`: kg·km; `assentos_quilometro_oferecidos`: assentos·km; `passageiros_quilometro_transportados`: passageiros·km; `toneladas_quilometro_oferecidas`: toneladas·km; `toneladas_quilometro_transportadas`: toneladas·km; `codigo_interno_arquivo`: identificador; `numero_linha`: — |
| Dados pessoais | nenhum |
| Eras | nenhuma |
| Revisado em | 2026-12-17 |
| Versão do fetcher | 0.14.0 |

## Origem e coleta

- O fetcher coleta um arquivo por mês (`BASICAAAAA-MM.ZIP`) pelo portal DataSAS da ANAC (`sas.anac.gov.br`, tema 1, "Dados Estatísticos do Transporte Aéreo, Microdados"), que não tem endereço por arquivo: é um formulário em que se escolhe o tema e o ano, lista-se a grade e baixa-se um ZIP. O download é um ZIP que contém outro ZIP (o arquivo que a ANAC chama de `BASICAAAAA-MM.ZIP`), e o `.txt` está dentro deste. O fetcher guarda o ZIP interno, como a fonte o nomeia, com a data e hora da grade como data do arquivo.
- Conferido em 2026-12-17: a grade tem 24 arquivos por ano (12 `BASICA` e 12 `COMBINADA`) de 2000 a 2025 e 20 em 2026 (janeiro a outubro); nenhum vazio. O mês corrente e os três anteriores podem não estar na grade: o fetcher os trata como "ainda não publicado".
- O `.txt` tem o mesmo cabeçalho em todos os arquivos conferidos (2000-01, 2010-07, 2019-01 e 2026), com os nomes de coluna em `snake_case`; um cabeçalho que a fonte nunca publicou recusa o mês.
- A tabela `BASICA` é a de maior detalhe: traz o equipamento (modelo e matrícula da aeronave), o combustível e as medidas de produção por etapa. A `COMBINADA` (`dados-estatisticos-microdados-combinada`) tem outra granularidade e outro esquema; não são intercambiáveis.

## Conteúdo

- Conferido em 2026-12-17 com 4 meses de 4 eras (2000-01 com 71.023 linhas, 2010-07 com 85.260, 2019-01 com 89.814 e 2026-10 com 84.402; o mesmo cabeçalho de 111 colunas em todos): `codigo_basica` é único em cada arquivo, ano e mês de referência valem o do nome do arquivo em todas as linhas e a largura é de 111 campos em todas as linhas. O contrato de colunas foi conferido com recortes reais de cada tema.
- As datas de partida e de chegada não se limitam ao mês do arquivo: em 2019-01, `ano_mes_partida_real` vale 201901 em 89.719 linhas, mas também 201902, 201812 e até 201801 (41 linhas). O mês de referência é `ano_mes_voo`.
- Vazios frequentes (nulos no Parquet): `marca_aeronave` (cerca de 10% das linhas), `combustivel_litros` e as bagagens (cerca de 10%), `sigla_uf_origem`, `sigla_uf_destino`, `nome_regiao_origem` e `nome_regiao_destino` (aeródromos no exterior). `quantidade_escalas_destino` e `chave` vêm vazias em todos os arquivos conferidos.
- `velocidade_media_kmh` traz o texto `Inf` na fonte em poucas linhas (3 em 89.814, em 2019-01); o conversor o transforma em nulo, porque `Inf` aparece quando a duração é zero. `codigo_di` traz, além de dígitos, letras (`D`, `B`).
- Tipos reais, de acordo com o contrato: `data_voo`, `data_partida_real` e `data_chegada_real` são `date`; `hora_partida_real` e `hora_chegada_real` são `time` (hora do dia, sem fuso informado pela fonte); `data_hora_sistema` (instante em que a linha entrou na base da ANAC) é `timestamp`, também sem fuso. Os campos de calendário (`ano_voo`, `mes_voo`, `semana_voo`, `dia_voo`, `ano_mes_voo` e os equivalentes de partida e chegada) são inteiros de 32 bits, e os nomes de semestre, trimestre, mês e dia da semana são texto.
- As medidas são inteiras ou decimais conforme o contrato: contagens (`quantidade_passageiros_pagos`, `quantidade_passageiros_gratis`, `quantidade_assentos_ofertados`, `quantidade_decolagens`, `quantidade_escalas_destino`, `numero_etapa`) são `int32`; pesos, distância e combustível (`bagagem_livre_kg`, `bagagem_excesso_kg`, `carga_paga_kg`, `carga_gratis_kg`, `correio_kg`, `peso_kg`, `payload_kg`, `distancia_km`, `combustivel_litros`) são `int64`; `horas_voadas`, `velocidade_media_kmh` e as medidas de produção (`assentos_quilometro_oferecidos`, `passageiros_quilometro_transportados`, `toneladas_quilometro_oferecidas`, `toneladas_quilometro_transportadas` e as demais terminadas em `_quilometro`) são `float64`. As decimais aceitam vírgula ou ponto.

## Variáveis

As descrições abaixo são do próprio nome das colunas e do conteúdo observado: não foi encontrado dicionário de dados publicado pela ANAC para este conjunto. O nome na fonte é o mesmo do lake.

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `codigo_basica` | `id_basica` | texto | Identificador único da linha na tabela básica dos microdados. | — | — |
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
| `codigo_interno_equipamento` | `id_equipamento` | texto | Identificador do equipamento (modelo de aeronave). | — | — |
| `codigo_icao_equipamento` | `sg_equipamento_icao` | texto | Designador ICAO do equipamento (modelo de aeronave). | — | — |
| `descricao_modelo_aeronave` | `ds_modelo` | texto | Modelo da aeronave. | — | — |
| `marca_aeronave` | `ds_matricula` | texto | Matrícula (marca) da aeronave, como a fonte publica. | — | — |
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
| `combustivel_litros` | `lt_combustivel` | inteiro | Combustível consumido na etapa, em litros. | L | — |
| `quantidade_assentos_ofertados` | `nr_assentos_ofertados` | inteiro | Assentos oferecidos na etapa. | — | — |
| `payload_kg` | `kg_payload` | inteiro | Capacidade de carga paga da aeronave (payload), em quilogramas. | kg | — |
| `distancia_km` | `km_distancia` | inteiro | Distância voada na etapa, em quilômetros. | km | — |
| `quantidade_passageiros_pagos` | `nr_passag_pagos` | inteiro | Passageiros pagos na etapa. | — | — |
| `quantidade_passageiros_gratis` | `nr_passag_gratis` | inteiro | Passageiros grátis na etapa. | — | — |
| `bagagem_livre_kg` | `kg_bagagem_livre` | inteiro | Bagagem despachada dentro da franquia, em quilogramas. | kg | — |
| `bagagem_excesso_kg` | `kg_bagagem_excesso` | inteiro | Bagagem despachada em excesso, em quilogramas. | kg | — |
| `carga_paga_kg` | `kg_carga_paga` | inteiro | Carga paga transportada, em quilogramas. | kg | — |
| `carga_gratis_kg` | `kg_carga_gratis` | inteiro | Carga grátis transportada, em quilogramas. | kg | — |
| `correio_kg` | `kg_correio` | inteiro | Correio transportado, em quilogramas. | kg | — |
| `quantidade_decolagens` | `nr_decolagem` | inteiro | Decolagens da etapa (0 ou 1). | — | — |
| `horas_voadas` | `nr_horas_voadas` | número | Horas voadas na etapa. | h | — |
| `peso_kg` | `kg_peso` | inteiro | Peso transportado na etapa (carga paga, carga grátis, correio e passageiros), em quilogramas. | kg | — |
| `velocidade_media_kmh` | `nr_velocidade_media` | número | Velocidade média da etapa, em km/h; a fonte publica `Inf` quando a duração é zero, e o valor fica ausente. | km/h | — |
| `passageiros_gratis_quilometro` | `nr_pax_gratis_km` | número | Passageiros grátis vezes a distância. | — | — |
| `carga_paga_quilometro` | `nr_carga_paga_km` | número | Carga paga vezes a distância. | — | — |
| `carga_gratis_quilometro` | `nr_carga_gratis_km` | número | Carga grátis vezes a distância. | — | — |
| `correio_quilometro` | `nr_correio_km` | número | Correio vezes a distância. | — | — |
| `bagagem_paga_quilometro` | `nr_bagagem_paga_km` | número | Bagagem em excesso vezes a distância. | — | — |
| `bagagem_gratis_quilometro` | `nr_bagagem_gratis_km` | número | Bagagem dentro da franquia vezes a distância. | — | — |
| `assentos_quilometro_oferecidos` | `nr_ask` | número | Assentos-quilômetro oferecidos (ASK). | — | — |
| `passageiros_quilometro_transportados` | `nr_rpk` | número | Passageiros-quilômetro transportados (RPK). | — | — |
| `toneladas_quilometro_oferecidas` | `nr_atk` | número | Toneladas-quilômetro oferecidas (ATK). | — | — |
| `toneladas_quilometro_transportadas` | `nr_rtk` | número | Toneladas-quilômetro transportadas (RTK). | — | — |
| `codigo_interno_arquivo` | `id_arquivo` | texto | Identificador do arquivo de origem enviado pela empresa. | — | — |
| `nome_arquivo` | `nm_arquivo` | texto | Nome do arquivo de origem enviado pela empresa. | — | — |
| `numero_linha` | `nr_linha` | inteiro | Número da linha no arquivo de origem. | — | — |
| `data_hora_sistema` | `dt_sistema` | data e hora | Instante em que a linha entrou na base da ANAC, sem fuso informado. | — | — |
| `chave` | `nr_chave` | texto | Chave da linha; vem vazia em todos os arquivos conferidos. | — | — |

## No lake

- Dataset `anac/dados-estatisticos-microdados-basica`, particionado por `ano`, `mes`; um Parquet por mês. As colunas `ano_voo` e `mes_voo` ficam no dado (são atributos da linha); o ano e o mês do dado são conferidos contra o do nome do arquivo.
- Colunas tipadas pelo contrato: 56 de texto, 28 inteiros de 32 bits, 9 inteiros de 64 bits, 12 decimais (`float64`), 3 datas, 2 horas e 1 data e hora. Textos ficam como a fonte os publica (inclusive espaços nas pontas e zeros à esquerda). Um valor que não cabe no tipo recusa o mês em vez de virar nulo, com exceção do `Inf` da velocidade média, que vira nulo.
- O campo vazio é nulo. A leitura do arquivo (aspas, codificação latin-1) é a do leitor do fetcher.
- O Parquet é tipado desde o contrato de colunas (`schema_version` 2) e os nomes das colunas mudaram em relação ao esquema anterior do fetcher: por exemplo, `id_basica` virou `codigo_basica`, `dt_referencia` virou `data_voo`, `nr_ano_referencia` virou `ano_voo`, `ds_matricula` virou `marca_aeronave`, `nr_passag_pagos` virou `quantidade_passageiros_pagos` e `nr_rpk` virou `passageiros_quilometro_transportados`. O mapa completo está no CHANGELOG do fetcher. Quem lê um lake com os nomes antigos precisa reconstruir a fonte: não basta reconverter por cima.

## Cuidados de uso

- **Uma linha é uma etapa, não um voo.** Um voo com escala tem mais de uma linha (`numero_etapa`).
- **Volume.** Cada mês tem de 70 a 90 mil linhas e 111 colunas; o conjunto inteiro deve passar de 25 milhões de linhas (estimativa). Leia por partição.
- **Tipos reais, texto com espaços.** Datas, horas, contagens e medidas já são tipadas; os textos ficam como a fonte publica, com espaços nas pontas (`marca_aeronave`, `nome_semestre_voo`), e `numero_voo` e `numero_singular` são texto para preservar os zeros à esquerda; apare antes de cruzar com outros conjuntos.
- **Horas e instantes sem fuso.** `hora_partida_real`, `hora_chegada_real` e `data_hora_sistema` não trazem fuso: a fonte não o informa.
- **Velocidade média nula.** `velocidade_media_kmh` fica nula quando a fonte grava `Inf` (duração zero); filtre com `IS NOT NULL` antes de tirar médias.
- **Dados revisáveis.** A ANAC regera arquivos antigos (datas de grade de 2025-04 e de 2026-10 e 11); o lake guarda a versão mais recente de cada mês.
- **Sobreposição parcial com o consolidado.** `dados-estatisticos` agrega estes microdados por empresa, mês e par de aeródromos; os totais são comparáveis, mas as colunas não são as mesmas (embora vários nomes agora coincidam, como `quantidade_passageiros_pagos`).
- **Conferência limitada.** O contrato foi conferido com recortes reais de cada tema; um mês com valor fora do formato é recusado pelo conversor, com a coluna e um exemplo.

## Exemplos

Etapas e passageiros pagos por ano e natureza da etapa:

```python
import duckdb

duckdb.sql("""
    SELECT ano, descricao_natureza_etapa, count(*) AS etapas, sum(quantidade_passageiros_pagos) AS passageiros
    FROM read_parquet('lake/anac/dados-estatisticos-microdados-basica/**/*.parquet', hive_partitioning = true, union_by_name = true)
    GROUP BY ALL ORDER BY ano, descricao_natureza_etapa
""").show()
```

Velocidade média e horas voadas por modelo de aeronave em um mês, ignorando as etapas sem velocidade:

```python
import duckdb

duckdb.sql("""
    SELECT descricao_modelo_aeronave,
           count(*) AS etapas,
           sum(horas_voadas) AS horas_voadas,
           avg(velocidade_media_kmh) AS velocidade_media_kmh
    FROM read_parquet('lake/anac/dados-estatisticos-microdados-basica/**/*.parquet', hive_partitioning = true, union_by_name = true)
    WHERE ano = 2026 AND mes = 10 AND velocidade_media_kmh IS NOT NULL
    GROUP BY ALL ORDER BY etapas DESC
""").show()
```

## Referências

- Portal DataSAS da ANAC (download de arquivos, tema "Dados Estatísticos do Transporte Aéreo, Microdados"): https://sas.anac.gov.br/sas/downloads/view/frmDownload
- Dados Estatísticos do Transporte Aéreo (dados abertos da ANAC): https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/voos-e-operacoes-aereas/dados-estatisticos-do-transporte-aereo
