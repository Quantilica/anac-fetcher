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
  lake: {estado: convertido, particoes: [ano, mes], chave: [id_basica], colunas: 111}
  unidades_de_medida:
    id_basica: "identificador"
    id_empresa: "identificador"
    id_di: "identificador"
    nr_ano_referencia: "ano"
    nr_semestre_referencia: "1 ou 2"
    nr_trimestre_referencia: "1 a 4"
    nr_mes_referencia: "1 a 12"
    nr_semana_referencia: "semana do ano"
    nr_dia_referencia: "1 a 31"
    nr_ano_mes_referencia: "AAAAMM"
    id_tipo_linha: "identificador"
    nr_ano_partida_real: "ano"
    nr_semestre_partida_real: "1 ou 2"
    nr_trimestre_partida_real: "1 a 4"
    nr_mes_partida_real: "1 a 12"
    nr_semana_partida_real: "semana do ano"
    nr_dia_partida_real: "1 a 31"
    nr_ano_mes_partida_real: "AAAAMM"
    id_aerodromo_origem: "identificador"
    nr_etapa: "—"
    nr_ano_chegada_real: "ano"
    nr_semestre_chegada_real: "1 ou 2"
    nr_trimestre_chegada_real: "1 a 4"
    nr_mes_chegada_real: "1 a 12"
    nr_semana_chegada_real: "semana do ano"
    nr_dia_chegada_real: "1 a 31"
    nr_ano_mes_chegada_real: "AAAAMM"
    id_equipamento: "identificador"
    id_aerodromo_destino: "identificador"
    nr_escala_destino: "—"
    lt_combustivel: "litros"
    nr_assentos_ofertados: "assentos"
    kg_payload: "kg"
    km_distancia: "km"
    nr_passag_pagos: "passageiros"
    nr_passag_gratis: "passageiros"
    kg_bagagem_livre: "kg"
    kg_bagagem_excesso: "kg"
    kg_carga_paga: "kg"
    kg_carga_gratis: "kg"
    kg_correio: "kg"
    nr_decolagem: "decolagens"
    nr_horas_voadas: "horas"
    kg_peso: "kg"
    nr_velocidade_media: "km/h; `Inf` vira infinito"
    nr_pax_gratis_km: "passageiros·km"
    nr_carga_paga_km: "kg·km"
    nr_carga_gratis_km: "kg·km"
    nr_correio_km: "kg·km"
    nr_bagagem_paga_km: "kg·km"
    nr_bagagem_gratis_km: "kg·km"
    nr_ask: "assentos·km"
    nr_rpk: "passageiros·km"
    nr_atk: "toneladas·km"
    nr_rtk: "toneladas·km"
    id_arquivo: "identificador"
    nr_linha: "—"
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
| Chave | `id_basica` |
| Colunas | 111 |
| Unidades de medida | `id_basica`: identificador; `id_empresa`: identificador; `id_di`: identificador; `nr_ano_referencia`: ano; `nr_semestre_referencia`: 1 ou 2; `nr_trimestre_referencia`: 1 a 4; `nr_mes_referencia`: 1 a 12; `nr_semana_referencia`: semana do ano; `nr_dia_referencia`: 1 a 31; `nr_ano_mes_referencia`: AAAAMM; `id_tipo_linha`: identificador; `nr_ano_partida_real`: ano; `nr_semestre_partida_real`: 1 ou 2; `nr_trimestre_partida_real`: 1 a 4; `nr_mes_partida_real`: 1 a 12; `nr_semana_partida_real`: semana do ano; `nr_dia_partida_real`: 1 a 31; `nr_ano_mes_partida_real`: AAAAMM; `id_aerodromo_origem`: identificador; `nr_etapa`: —; `nr_ano_chegada_real`: ano; `nr_semestre_chegada_real`: 1 ou 2; `nr_trimestre_chegada_real`: 1 a 4; `nr_mes_chegada_real`: 1 a 12; `nr_semana_chegada_real`: semana do ano; `nr_dia_chegada_real`: 1 a 31; `nr_ano_mes_chegada_real`: AAAAMM; `id_equipamento`: identificador; `id_aerodromo_destino`: identificador; `nr_escala_destino`: —; `lt_combustivel`: litros; `nr_assentos_ofertados`: assentos; `kg_payload`: kg; `km_distancia`: km; `nr_passag_pagos`: passageiros; `nr_passag_gratis`: passageiros; `kg_bagagem_livre`: kg; `kg_bagagem_excesso`: kg; `kg_carga_paga`: kg; `kg_carga_gratis`: kg; `kg_correio`: kg; `nr_decolagem`: decolagens; `nr_horas_voadas`: horas; `kg_peso`: kg; `nr_velocidade_media`: km/h; `Inf` vira infinito; `nr_pax_gratis_km`: passageiros·km; `nr_carga_paga_km`: kg·km; `nr_carga_gratis_km`: kg·km; `nr_correio_km`: kg·km; `nr_bagagem_paga_km`: kg·km; `nr_bagagem_gratis_km`: kg·km; `nr_ask`: assentos·km; `nr_rpk`: passageiros·km; `nr_atk`: toneladas·km; `nr_rtk`: toneladas·km; `id_arquivo`: identificador; `nr_linha`: — |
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

- Conferido em 2026-12-17 com 4 meses de 4 eras (2000-01 com 71.023 linhas, 2010-07 com 85.260, 2019-01 com 89.814 e 2026-10 com 84.402; o mesmo cabeçalho de 111 colunas em todos): `id_basica` é único em cada arquivo, ano e mês de referência valem o do nome do arquivo em todas as linhas e a largura é de 111 campos em todas as linhas.
- As datas de partida e de chegada não se limitam ao mês do arquivo: em 2019-01, `nr_ano_mes_partida_real` vale 201901 em 89.719 linhas, mas também 201902, 201812 e até 201801 (41 linhas). O mês de referência é `nr_ano_mes_referencia`.
- Vazios frequentes: `ds_matricula` (cerca de 10% das linhas), `lt_combustivel` e as bagagens (cerca de 10%), `sg_uf_*` e `nm_regiao_*` (aeródromos no exterior). `nr_escala_destino` e `nr_chave` vêm vazias em todos os arquivos conferidos.
- `nr_velocidade_media` traz o texto `Inf` em poucas linhas (3 em 89.814, em 2019-01); o conversor o grava como infinito. `cd_di` traz, além de dígitos, letras (`D`, `B`).

## Variáveis

As descrições abaixo são do próprio nome das colunas e do conteúdo observado: não foi encontrado dicionário de dados publicado pela ANAC para este conjunto. O nome na fonte é o mesmo do lake.

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `id_basica` | `id_basica` | inteiro | Identificador da linha na tabela básica (único). | — | todo |
| `id_empresa` | `id_empresa` | inteiro | Identificador da empresa aérea na base da ANAC. | — | todo |
| `sg_empresa_icao` | `sg_empresa_icao` | texto | Sigla ICAO da empresa aérea. | — | todo |
| `sg_empresa_iata` | `sg_empresa_iata` | texto | Sigla IATA da empresa aérea; nula quando a empresa não tem. | — | todo |
| `nm_empresa` | `nm_empresa` | texto | Nome da empresa aérea. | — | todo |
| `nm_pais` | `nm_pais` | texto | País da empresa aérea. | — | todo |
| `ds_tipo_empresa` | `ds_tipo_empresa` | texto | Tipos de operação em que a empresa está autorizada (lista separada por vírgulas). | — | todo |
| `nr_voo` | `nr_voo` | texto | Número do voo (texto: preserva os zeros à esquerda). | — | todo |
| `nr_singular` | `nr_singular` | texto | Número singular do voo (texto, três dígitos). | — | todo |
| `id_di` | `id_di` | inteiro | Identificador do código de autorização do voo (DI). | — | todo |
| `cd_di` | `cd_di` | texto | Código de autorização do voo (DI): dígito ou letra. | `0`: regular previsto em HOTRAN; demais: ver `ds_di` | todo |
| `ds_di` | `ds_di` | texto | Descrição do código de autorização do voo (DI). | — | todo |
| `ds_grupo_di` | `ds_grupo_di` | texto | Grupo do código de autorização: regular, não regular ou improdutivo. | — | todo |
| `dt_referencia` | `dt_referencia` | data | Data de referência do registro (dia do voo). | — | todo |
| `nr_ano_referencia` | `nr_ano_referencia` | inteiro | Ano de referência (número). | ano | todo |
| `nr_semestre_referencia` | `nr_semestre_referencia` | inteiro | Semestre de referência (número). | 1 ou 2 | todo |
| `nm_semestre_referencia` | `nm_semestre_referencia` | texto | Semestre de referência (nome por extenso). | — | todo |
| `nr_trimestre_referencia` | `nr_trimestre_referencia` | inteiro | Trimestre de referência (número). | 1 a 4 | todo |
| `nm_trimestre_referencia` | `nm_trimestre_referencia` | texto | Trimestre de referência (nome por extenso). | — | todo |
| `nr_mes_referencia` | `nr_mes_referencia` | inteiro | Mês de referência (número). | 1 a 12 | todo |
| `nm_mes_referencia` | `nm_mes_referencia` | texto | Mês de referência (nome por extenso). | — | todo |
| `nr_semana_referencia` | `nr_semana_referencia` | inteiro | Semana de referência (número). | semana do ano | todo |
| `nm_dia_semana_referencia` | `nm_dia_semana_referencia` | texto | Dia da semana de referência (nome por extenso). | — | todo |
| `nr_dia_referencia` | `nr_dia_referencia` | inteiro | Dia do mês de referência (número). | 1 a 31 | todo |
| `nr_ano_mes_referencia` | `nr_ano_mes_referencia` | inteiro | Ano e mês de referência (número). | AAAAMM | todo |
| `id_tipo_linha` | `id_tipo_linha` | inteiro | Identificador do tipo de linha aérea. | — | todo |
| `cd_tipo_linha` | `cd_tipo_linha` | texto | Código do tipo de linha aérea. | — | todo |
| `ds_tipo_linha` | `ds_tipo_linha` | texto | Tipo de linha aérea (doméstica, internacional, mista, cargueira...). | — | todo |
| `ds_natureza_tipo_linha` | `ds_natureza_tipo_linha` | texto | Natureza da linha: doméstica ou internacional. | — | todo |
| `ds_servico_tipo_linha` | `ds_servico_tipo_linha` | texto | Serviço da linha: passageiro, cargueiro ou outro. | — | todo |
| `ds_natureza_etapa` | `ds_natureza_etapa` | texto | Natureza da etapa: doméstica ou internacional. | — | todo |
| `hr_partida_real` | `hr_partida_real` | hora | Hora real de partida da etapa. | hora HH:MM:SS, fuso da fonte | todo |
| `dt_partida_real` | `dt_partida_real` | data | Sem descrição oficial. | — | todo |
| `nr_ano_partida_real` | `nr_ano_partida_real` | inteiro | Ano da partida real (número). | ano | todo |
| `nr_semestre_partida_real` | `nr_semestre_partida_real` | inteiro | Semestre da partida real (número). | 1 ou 2 | todo |
| `nm_semestre_partida_real` | `nm_semestre_partida_real` | texto | Semestre da partida real (nome por extenso). | — | todo |
| `nr_trimestre_partida_real` | `nr_trimestre_partida_real` | inteiro | Trimestre da partida real (número). | 1 a 4 | todo |
| `nm_trimestre_partida_real` | `nm_trimestre_partida_real` | texto | Trimestre da partida real (nome por extenso). | — | todo |
| `nr_mes_partida_real` | `nr_mes_partida_real` | inteiro | Mês da partida real (número). | 1 a 12 | todo |
| `nm_mes_partida_real` | `nm_mes_partida_real` | texto | Mês da partida real (nome por extenso). | — | todo |
| `nr_semana_partida_real` | `nr_semana_partida_real` | inteiro | Semana da partida real (número). | semana do ano | todo |
| `nm_dia_semana_partida_real` | `nm_dia_semana_partida_real` | texto | Dia da semana da partida real (nome por extenso). | — | todo |
| `nr_dia_partida_real` | `nr_dia_partida_real` | inteiro | Dia do mês da partida real (número). | 1 a 31 | todo |
| `nr_ano_mes_partida_real` | `nr_ano_mes_partida_real` | inteiro | Ano e mês da partida real (número). | AAAAMM | todo |
| `id_aerodromo_origem` | `id_aerodromo_origem` | inteiro | Identificador do aeródromo de origem. | — | todo |
| `sg_icao_origem` | `sg_icao_origem` | texto | Código ICAO do aeródromo de origem. | — | todo |
| `sg_iata_origem` | `sg_iata_origem` | texto | Código IATA do aeródromo; nulo quando não tem de origem. | — | todo |
| `nm_aerodromo_origem` | `nm_aerodromo_origem` | texto | Nome do aeródromo de origem. | — | todo |
| `nm_municipio_origem` | `nm_municipio_origem` | texto | Município do aeródromo de origem. | — | todo |
| `sg_uf_origem` | `sg_uf_origem` | texto | UF do aeródromo (nula no exterior) de origem. | — | todo |
| `nm_regiao_origem` | `nm_regiao_origem` | texto | Região do aeródromo (nula no exterior) de origem. | — | todo |
| `nm_pais_origem` | `nm_pais_origem` | texto | País do aeródromo de origem. | — | todo |
| `nm_continente_origem` | `nm_continente_origem` | texto | Continente do aeródromo de origem. | — | todo |
| `nr_etapa` | `nr_etapa` | inteiro | Número da etapa dentro do voo. | — | todo |
| `hr_chegada_real` | `hr_chegada_real` | hora | Hora real de chegada da etapa. | hora HH:MM:SS, fuso da fonte | todo |
| `dt_chegada_real` | `dt_chegada_real` | data | Sem descrição oficial. | — | todo |
| `nr_ano_chegada_real` | `nr_ano_chegada_real` | inteiro | Ano da chegada real (número). | ano | todo |
| `nr_semestre_chegada_real` | `nr_semestre_chegada_real` | inteiro | Semestre da chegada real (número). | 1 ou 2 | todo |
| `nm_semestre_chegada_real` | `nm_semestre_chegada_real` | texto | Semestre da chegada real (nome por extenso). | — | todo |
| `nr_trimestre_chegada_real` | `nr_trimestre_chegada_real` | inteiro | Trimestre da chegada real (número). | 1 a 4 | todo |
| `nm_trimestre_chegada_real` | `nm_trimestre_chegada_real` | texto | Trimestre da chegada real (nome por extenso). | — | todo |
| `nr_mes_chegada_real` | `nr_mes_chegada_real` | inteiro | Mês da chegada real (número). | 1 a 12 | todo |
| `nm_mes_chegada_real` | `nm_mes_chegada_real` | texto | Mês da chegada real (nome por extenso). | — | todo |
| `nr_semana_chegada_real` | `nr_semana_chegada_real` | inteiro | Semana da chegada real (número). | semana do ano | todo |
| `nm_dia_semana_chegada_real` | `nm_dia_semana_chegada_real` | texto | Dia da semana da chegada real (nome por extenso). | — | todo |
| `nr_dia_chegada_real` | `nr_dia_chegada_real` | inteiro | Dia do mês da chegada real (número). | 1 a 31 | todo |
| `nr_ano_mes_chegada_real` | `nr_ano_mes_chegada_real` | inteiro | Ano e mês da chegada real (número). | AAAAMM | todo |
| `id_equipamento` | `id_equipamento` | inteiro | Identificador do equipamento (modelo de aeronave). | — | todo |
| `sg_equipamento_icao` | `sg_equipamento_icao` | texto | Designador ICAO do equipamento (modelo de aeronave). | — | todo |
| `ds_modelo` | `ds_modelo` | texto | Modelo da aeronave. | — | todo |
| `ds_matricula` | `ds_matricula` | texto | Matrícula da aeronave, como a fonte publica (inclusive o espaço no fim). | — | todo |
| `id_aerodromo_destino` | `id_aerodromo_destino` | inteiro | Identificador do aeródromo de destino. | — | todo |
| `sg_icao_destino` | `sg_icao_destino` | texto | Código ICAO do aeródromo de destino. | — | todo |
| `sg_iata_destino` | `sg_iata_destino` | texto | Código IATA do aeródromo; nulo quando não tem de destino. | — | todo |
| `nm_aerodromo_destino` | `nm_aerodromo_destino` | texto | Nome do aeródromo de destino. | — | todo |
| `nm_municipio_destino` | `nm_municipio_destino` | texto | Município do aeródromo de destino. | — | todo |
| `sg_uf_destino` | `sg_uf_destino` | texto | UF do aeródromo (nula no exterior) de destino. | — | todo |
| `nm_regiao_destino` | `nm_regiao_destino` | texto | Região do aeródromo (nula no exterior) de destino. | — | todo |
| `nm_pais_destino` | `nm_pais_destino` | texto | País do aeródromo de destino. | — | todo |
| `nm_continente_destino` | `nm_continente_destino` | texto | Continente do aeródromo de destino. | — | todo |
| `nr_escala_destino` | `nr_escala_destino` | inteiro | Número de escalas até o destino (só na combinada; vazio na básica). | — | todo |
| `lt_combustivel` | `lt_combustivel` | inteiro | Combustível consumido na etapa. | litros | todo |
| `nr_assentos_ofertados` | `nr_assentos_ofertados` | inteiro | Assentos oferecidos na etapa. | assentos | todo |
| `kg_payload` | `kg_payload` | inteiro | Capacidade de carga paga da aeronave (payload). | kg | todo |
| `km_distancia` | `km_distancia` | inteiro | Distância voada na etapa. | km | todo |
| `nr_passag_pagos` | `nr_passag_pagos` | inteiro | Passageiros pagos. | passageiros | todo |
| `nr_passag_gratis` | `nr_passag_gratis` | inteiro | Passageiros grátis. | passageiros | todo |
| `kg_bagagem_livre` | `kg_bagagem_livre` | inteiro | Bagagem despachada dentro da franquia. | kg | todo |
| `kg_bagagem_excesso` | `kg_bagagem_excesso` | inteiro | Bagagem despachada em excesso. | kg | todo |
| `kg_carga_paga` | `kg_carga_paga` | inteiro | Carga paga transportada. | kg | todo |
| `kg_carga_gratis` | `kg_carga_gratis` | inteiro | Carga grátis transportada. | kg | todo |
| `kg_correio` | `kg_correio` | inteiro | Correio transportado. | kg | todo |
| `nr_decolagem` | `nr_decolagem` | inteiro | Decolagens da etapa (0 ou 1). | decolagens | todo |
| `nr_horas_voadas` | `nr_horas_voadas` | decimal (float64) | Horas voadas na etapa. | horas | todo |
| `kg_peso` | `kg_peso` | inteiro | Peso transportado na etapa (soma de carga paga, grátis, correio e passageiros). | kg | todo |
| `nr_velocidade_media` | `nr_velocidade_media` | decimal (float64) | Velocidade média da etapa; a fonte publica `Inf` quando a duração é zero. | km/h; `Inf` vira infinito | todo |
| `nr_pax_gratis_km` | `nr_pax_gratis_km` | decimal (float64) | Passageiros grátis vezes a distância. | passageiros·km | todo |
| `nr_carga_paga_km` | `nr_carga_paga_km` | decimal (float64) | Carga paga vezes a distância. | kg·km | todo |
| `nr_carga_gratis_km` | `nr_carga_gratis_km` | decimal (float64) | Carga grátis vezes a distância. | kg·km | todo |
| `nr_correio_km` | `nr_correio_km` | decimal (float64) | Correio vezes a distância. | kg·km | todo |
| `nr_bagagem_paga_km` | `nr_bagagem_paga_km` | decimal (float64) | Bagagem em excesso vezes a distância. | kg·km | todo |
| `nr_bagagem_gratis_km` | `nr_bagagem_gratis_km` | decimal (float64) | Bagagem dentro da franquia vezes a distância. | kg·km | todo |
| `nr_ask` | `nr_ask` | decimal (float64) | Assentos-quilômetro oferecidos (ASK). | assentos·km | todo |
| `nr_rpk` | `nr_rpk` | decimal (float64) | Passageiros-quilômetro transportados (RPK). | passageiros·km | todo |
| `nr_atk` | `nr_atk` | decimal (float64) | Toneladas-quilômetro oferecidas (ATK). | toneladas·km | todo |
| `nr_rtk` | `nr_rtk` | decimal (float64) | Toneladas-quilômetro transportadas (RTK). | toneladas·km | todo |
| `id_arquivo` | `id_arquivo` | inteiro | Identificador do arquivo de origem enviado pela empresa. | — | todo |
| `nm_arquivo` | `nm_arquivo` | texto | Nome do arquivo de origem enviado pela empresa. | — | todo |
| `nr_linha` | `nr_linha` | inteiro | Número da linha no arquivo de origem. | — | todo |
| `dt_sistema` | `dt_sistema` | data e hora | Data e hora em que a linha entrou na base da ANAC. | data e hora, sem fuso | todo |
| `nr_chave` | `nr_chave` | texto | Chave; vazia em todos os arquivos conferidos. | — | todo |

## No lake

- Dataset `anac/dados-estatisticos-microdados-basica`, particionado por `ano`, `mes`; um Parquet por mês. As colunas `nr_ano_referencia` e `nr_mes_referencia` ficam no dado (são atributos da linha); o ano e o mês do dado são conferidos contra o do nome do arquivo.
- Colunas tipadas: identificadores e medidas inteiras como inteiros, as medidas com decimal (`float64`), datas, horas e o instante de gravação (`dt_sistema`) como data, hora e data e hora; textos ficam como a fonte os publica (inclusive espaços nas pontas e zeros à esquerda). `Inf` na velocidade média vira infinito. Um valor que não cabe no tipo recusa o mês em vez de virar nulo.
- O campo vazio é nulo. A leitura do arquivo (aspas, codificação latin-1) é a do leitor do fetcher.

## Cuidados de uso

- **Uma linha é uma etapa, não um voo.** Um voo com escala tem mais de uma linha (`nr_etapa`).
- **Volume.** Cada mês tem de 70 a 90 mil linhas e 111 colunas; o conjunto inteiro deve passar de 25 milhões de linhas (estimativa). Leia por partição.
- **Texto como a fonte publica.** Há espaços nas pontas (`ds_matricula`, `nm_semestre_referencia`) e `nr_voo`/`nr_singular` são texto para preservar os zeros à esquerda; apare e converta antes de cruzar com outros conjuntos.
- **Dados revisáveis.** A ANAC regera arquivos antigos (datas de grade de 2025-04 e de 2026-10 e 11); o lake guarda a versão mais recente de cada mês.
- **Sobreposição parcial com o consolidado.** `dados-estatisticos` agrega estes microdados por empresa, mês e par de aeródromos; os totais são comparáveis, mas as colunas não são as mesmas.

## Exemplos

Etapas e passageiros pagos por ano e natureza da etapa:

```python
import duckdb

duckdb.sql("""
    SELECT ano, ds_natureza_etapa, count(*) AS etapas, sum(nr_passag_pagos) AS passageiros
    FROM read_parquet('lake/anac/dados-estatisticos-microdados-basica/**/*.parquet', hive_partitioning = true, union_by_name = true)
    GROUP BY ALL ORDER BY ano, ds_natureza_etapa
""").show()
```

## Referências

- Portal DataSAS da ANAC (download de arquivos, tema "Dados Estatísticos do Transporte Aéreo, Microdados"): https://sas.anac.gov.br/sas/downloads/view/frmDownload
- Dados Estatísticos do Transporte Aéreo (dados abertos da ANAC): https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/voos-e-operacoes-aereas/dados-estatisticos-do-transporte-aereo
