---
dataset:
  id: rab
  fonte: anac
  titulo: "Registro Aeronáutico Brasileiro (RAB), histórico mensal"
  resumo: "Fotografias mensais do cadastro de aeronaves do Registro Aeronáutico Brasileiro, com marca, proprietário, operador, modelo, fabricante, situação de aeronavegabilidade e cancelamento."
  orgao: Agência Nacional de Aviação Civil (ANAC)
  pagina_oficial: https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/aeronaves/registro-aeronautico-brasileiro
  licenca: "Não informada pela fonte: as páginas de metadados da ANAC não trazem licença (conferido em 2026-11-15)."
  periodicidade: "mensal"
  cobertura: {inicio: "2017-01", fim: "em-curso"}
  unidade: "uma aeronave matriculada, na fotografia de um mês"
  granularidade: {espacial: "Brasil (aeronave)", temporal: "mês"}
  formato_bruto: "um arquivo por mês `<AAAA-MM>` em CSV (desde 2024-09), JSON e XLS, separador ponto e vírgula; mais o cadastro vigente `dados_aeronaves`"
  lake: {estado: convertido, particoes: [ano, mes], chave: [], colunas: 50}
  dados_pessoais: 
    - {coluna: nome_proprietario, categoria: "nome ou razão social do proprietário"}
    - {coluna: outros_proprietarios, categoria: "nomes dos demais proprietários"}
    - {coluna: proprietarios, categoria: "lista em texto JSON com nome, documento (CPF ou CNPJ) e UF dos proprietários"}
    - {coluna: cpf_cnpj_proprietario, categoria: "CPF ou CNPJ do proprietário"}
    - {coluna: nome_operador, categoria: "nome ou razão social do operador"}
    - {coluna: outros_operadores, categoria: "nomes dos demais operadores"}
    - {coluna: operadores, categoria: "lista em texto JSON com nome, documento (CPF ou CNPJ) e UF dos operadores"}
    - {coluna: cpf_cnpj_operador, categoria: "CPF ou CNPJ do operador"}
  eras: 
    - {desde: 2022-09, mudanca: "nos meses sem JSON o conversor lê o XLS, cujos nomes de coluna têm sublinhado (`NR_CERT_MATRICULA`, em vez de `NRCERTMATRICULA` no JSON); no lake os dois viram `numero_certificado_matricula`"}
    - {desde: 2024-09, mudanca: "o CSV passa a ser publicado, com os nomes com sublinhado e três colunas novas (`TP_POUSO`, `QT_MOTOR`, `TP_MOTOR`, no lake `tipo_pouso`, `numero_motores` e `tipo_motor`)"}
  revisado_em: '2026-12-30'
  versao_fetcher: 0.12.6
---

# Registro Aeronáutico Brasileiro (RAB), histórico mensal

## Resumo

Fotografias mensais do cadastro de aeronaves do Registro Aeronáutico Brasileiro, com marca, proprietário, operador, modelo, fabricante, situação de aeronavegabilidade e cancelamento.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `anac/rab` |
| Órgão | Agência Nacional de Aviação Civil (ANAC) |
| Página oficial | https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/aeronaves/registro-aeronautico-brasileiro |
| Licença | Não informada pela fonte: as páginas de metadados da ANAC não trazem licença (conferido em 2026-11-15). |
| Periodicidade | mensal |
| Cobertura | 2017-01 a em-curso |
| Unidade (uma linha) | uma aeronave matriculada, na fotografia de um mês |
| Granularidade | espacial: Brasil (aeronave); temporal: mês |
| Formato bruto | um arquivo por mês `<AAAA-MM>` em CSV (desde 2024-09), JSON e XLS, separador ponto e vírgula; mais o cadastro vigente `dados_aeronaves` |
| Estado no lake | convertido |
| Partições | `ano`, `mes` |
| Chave | — |
| Colunas | 50 |
| Unidades de medida | — |
| Dados pessoais | `nome_proprietario` (nome ou razão social do proprietário); `outros_proprietarios` (nomes dos demais proprietários); `proprietarios` (lista em texto JSON com nome, documento (CPF ou CNPJ) e UF dos proprietários); `cpf_cnpj_proprietario` (CPF ou CNPJ do proprietário); `nome_operador` (nome ou razão social do operador); `outros_operadores` (nomes dos demais operadores); `operadores` (lista em texto JSON com nome, documento (CPF ou CNPJ) e UF dos operadores); `cpf_cnpj_operador` (CPF ou CNPJ do operador) |
| Eras | 2022-09: nos meses sem JSON o conversor lê o XLS, cujos nomes de coluna têm sublinhado (`NR_CERT_MATRICULA`, em vez de `NRCERTMATRICULA` no JSON); no lake os dois viram `numero_certificado_matricula`; 2024-09: o CSV passa a ser publicado, com os nomes com sublinhado e três colunas novas (`TP_POUSO`, `QT_MOTOR`, `TP_MOTOR`, no lake `tipo_pouso`, `numero_motores` e `tipo_motor`) |
| Revisado em | 2026-12-30 |
| Versão do fetcher | 0.12.6 |

## Origem e coleta

- O fetcher baixa, de `Aeronaves/RAB/Historico_RAB/<AAAA-MM>.<ext>`, uma fotografia por mês desde 2017-01 (2019-05 não existe em nenhum formato); o CSV só existe desde 2024-09, e o JSON e o XLS têm lacunas pontuais (por exemplo, JSON ausente em vários meses de 2022 e 2023).
- O conversor escolhe um formato por mês: CSV, depois JSON, depois XLS. Assim, até 2024-08 a fotografia vem do JSON (ou do XLS, onde falta o JSON) e, a partir de 2024-09, do CSV.
- O cadastro vigente (`dados_aeronaves.csv`) fica em outro dataset, `rab-atual`, sem partição (veja Conteúdo).
- Conferido em 2026-11-15, com amostras de 2017-01, 2019-03 e 2022-08 (JSON, 33 colunas sem sublinhado, como `NRCERTMATRICULA`), 2023-01 (XLS, 33 colunas com sublinhado, como `NR_CERT_MATRICULA`) e 2024-10 (CSV, as mesmas 33 mais `TP_POUSO`, `QT_MOTOR` e `TP_MOTOR`).

## Conteúdo

- Amostra local de 149.926 linhas em 5 arquivo(s) Parquet, convertida em 2026-11-15 com o fetcher 0.9.0; a amostra não cobre toda a série publicada e foi gravada antes do contrato de colunas tipado. As contagens de colunas abaixo são as dos arquivos de origem: 2019-03 (JSON) com 29.558 linhas e 33 colunas; 2024-10 (CSV) com 31.895 linhas e 36 colunas; o cadastro vigente tem 35.161 linhas e 34 colunas.
- O contrato de colunas reúne os cabeçalhos de todas as eras do RAB (arquivos `.xls`, `.json` e `.csv`, de 2017-01 em diante) em 50 colunas com nomes únicos. O mesmo atributo, que a fonte grafa de formas diferentes, vira uma só coluna: `marca_aeronave` vem de `MARCA` (histórico) ou `MARCAS` (cadastro vigente) e `data_validade_cva` vem de `DT_VALIDADE_CVA` ou, nos arquivos antigos, de `DT_VALIDADE_IAM`. As variantes sem sublinhado do JSON (`NRCERTMATRICULA`) e com sublinhado do XLS e do CSV (`NR_CERT_MATRICULA`) chegam à mesma coluna, `numero_certificado_matricula`.
- `proprietarios` e `operadores`, presentes nos arquivos de 2026-03 em diante, são listas em texto JSON (nome, documento, UF e, para proprietários, percentual) numa só célula, e não colunas separadas; as colunas `nome_proprietario`, `outros_proprietarios`, `nome_operador` e `outros_operadores` correspondem aos arquivos até 2026-02. Quem precisa dos proprietários de toda a série precisa tratar os dois formatos.
- Só duas colunas são numéricas: `peso_maximo_decolagem_kg` (`float64`, em quilogramas) e `numero_motores` (`int32`, só nos arquivos de 2024 em diante, sem nenhum valor que não converta). A fonte usa ponto ou vírgula como separador decimal, e cerca de 0,08% dos valores (2.751 em 3,6 milhões) trazem a unidade colada (`200kg`, `318 KG`) ou o texto de outra coluna; esses valores não convertem, ficam nulos e a contagem por arquivo vai para `quantilica.cast_nulls`.
- Tripulação mínima, passageiros máximos, assentos e ano de fabricação (`tripulacao_minima`, `passageiros_maximo`, `assentos`, `ano_fabricacao`) ficam como texto: em arquivos históricos (2017 a 2022) as colunas vêm deslocadas na fonte e uma delas traz o valor de outra (`C750`, `CESSNA AIRCRAFT`), o que impede o tipo inteiro.
- As datas de validade e de venda são lidas como `date` (`data_validade_cva`, `data_validade_ca`, `data_venda`) e cada uma tem ao lado uma coluna de texto com o valor exatamente como a ANAC publica (`texto_data_validade_cva`, `texto_data_validade_ca`, `texto_data_venda`); o conversor copia a coluna do arquivo antes de lê-la. Os formatos, medidos nos 118 meses do histórico (3.590.969 linhas): `ddmmaaaa` (a maioria), `aaaa-mm-dd 00:00:00` (nenhuma hora diferente de zero), `ddmmaa`, `dmmaaaa` e `dmmaa` (a planilha da fonte perdeu o zero à esquerda do dia: `5032026` é 05/03/2026 e `50326` é 05/03/26) e, só no CVA, `dd/mm/aaaa`. Os valores de cinco dígitos são `dmmaa` e não `ddmaa`: todos têm mês de 01 a 12 na posição do `dmmaa`, e nas aeronaves que aparecem em outro mês com a data completa a leitura `dmmaa` bate em 778 pares aeronave-valor (CA) e 772 (CVA) contra nenhum da leitura `ddmaa`. O ano de dois dígitos usa `pivo_ano = 40` nas validades (na fonte só há 00 a 24 e 46 a 99, e a faixa 25 a 45 está vazia; as validades completas vão de 1946 a 2035, com raras exceções como 1899, 2044 e 2099) e `pivo_ano = 30` na venda (só há 00 a 09 e 67 a 99). Não viram data, ficam nulos e só o texto guarda a informação: as siglas `ABORDO`, `RESRAB`, `ISENTA` e `ISENTO` (listadas como sentinelas, não contam como falha) e todo texto que não é data (`TPP`, `SAE-XX`, `DSENTA`, `******`, `29022026`, o ano `0205`), que conta em `quantilica.cast_nulls`: 3.121 valores de `data_validade_ca` (0,13% dos que o conversor tentou ler), 21.145 de `data_validade_cva` (0,88%) e 8 de `data_venda`. Quase todos os de `data_validade_cva` (20.586) são valores de quatro dígitos, anos soltos como `2008`: vêm de 2017-11, mês em que a fonte desloca as colunas e a coluna de data traz outro campo, e não são `mmaa`: 99,99% começam por 19 ou 20, não por um mês. Em 2017-11 todos os valores das duas colunas de validade falham e em 2020-04 cerca de 1,7% (CVA) e 1% (CA); nos outros 116 arquivos as falhas são no máximo 0,03%, e por isso o limite de falhas das duas colunas é 1 (sem teto). `texto_data_cancelamento` e `texto_data_matricula` seguem como texto: `texto_data_cancelamento` traz `dd/mm/aaaa hh:mm` e números de série do Excel, e `texto_data_matricula` traz palavras (`RESERVADAS AS MARCAS`) e o texto de outro campo.
- O texto `null` que a fonte publica no lugar do campo vazio vira valor ausente (nulo) em todas as colunas de texto em que aparece.
- `codigo_interdicao` (situação de aeronavegabilidade, `CD_INTERDICAO` na fonte) usa estes códigos (tabela da fonte): `R` reserva de marcas, `N` situação normal, `S` certificado de aeronavegabilidade suspenso, `C` certificado cancelado, `V` certificado vencido, `X` aeronave interditada, `U` aeronave ultraleve (situação normal), `Z` aeronave experimental (situação normal), `P` situação punitiva em vigor, `M` matrícula cancelada.
- Os motivos de suspensão da aeronavegabilidade (tabela da fonte): `1` aeronave avariada por acidentes ou incidentes, `3` pendências judiciais, `4` situação irregular no RAB, `6` situação técnica irregular, `7` não cumprimento de NCIA, `8` CVA vencida.
- O cadastro vigente (`rab-atual`) usa o mesmo contrato de colunas do `rab`, sob o próprio id. Ele traz `proprietarios` e `operadores` (as listas em texto JSON) e colunas que a fonte não documenta: `tipo_certificado_aeronavegabilidade`, `codigo_proposito_cave`, `nome_proposito_cave`, `classificacao_operacional`, `descricao_categoria_homologacao`, `tipo_operacao`, `texto_data_venda`, `descricao_moeda` e `preco_venda`. É a fotografia do dia, sem partição por período.

## Variáveis

As descrições vêm da página de metadados do conjunto no portal da ANAC (61 de 66 colunas); as demais ficam como "Sem descrição oficial".

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `marca_aeronave` | `MARCA` / `MARCAS` | texto | Marca (matrícula) da aeronave: cinco letras sem hífen (`PPCRZ`). | — | 2017-01 a 2026-12 |
| `nome_proprietario` | `PROPRIETARIO` | texto | Nome do proprietário da aeronave nos arquivos até 2026-02; `Indisponível` e `*` ficam como a ANAC publica. O texto `null` da fonte vira valor ausente. | — | 2017-01 a 2026-01 |
| `outros_proprietarios` | `OUTROS_PROPRIETARIOS` | texto | Outros proprietários da aeronave, em texto livre, nos arquivos até 2026-02. O texto `null` da fonte vira valor ausente. | — | 2017-01 a 2026-01 |
| `proprietarios` | `PROPRIETARIOS` | texto | Proprietários da aeronave. Nos arquivos de 2026-03 em diante é uma lista em texto JSON (`[{"NOME":...,"DOCUMENTO":...,"PERCENTUAL":...,"UF":...}]`), com `Indisponível` nos campos que a ANAC não divulga. O texto `null` da fonte vira valor ausente. | — | 2026-02 a 2026-12 |
| `sigla_uf_proprietario` | `SG_UF` | texto | UF do proprietário (sigla de duas letras) nos arquivos até 2026-02; alguns arquivos trazem outro texto, como a fonte publica. O texto `null` da fonte vira valor ausente. | — | 2017-01 a 2026-02 |
| `cpf_cnpj_proprietario` | `CPF_CNPJ` | texto | CPF ou CNPJ do proprietário, como a ANAC publica (parte vem mascarada). O texto `null` da fonte vira valor ausente. | — | 2017-01 a 2026-02 |
| `nome_operador` | `NM_OPERADOR` | texto | Nome do operador da aeronave nos arquivos até 2026-02. O texto `null` da fonte vira valor ausente. | — | 2017-01 a 2026-02 |
| `outros_operadores` | `OUTROS_OPERADORES` | texto | Outros operadores da aeronave, em texto livre, nos arquivos até 2026-02. O texto `null` da fonte vira valor ausente. | — | 2017-01 a 2026-02 |
| `operadores` | `OPERADORES` | texto | Operadores da aeronave, em texto JSON (`[{"NOME":...,"DOCUMENTO":...,"UF":...}]`), nos arquivos de 2026-03 em diante. O texto `null` da fonte vira valor ausente. | — | 2026-03 a 2026-12 |
| `sigla_uf_operador` | `UF_OPERADOR` | texto | UF do operador (sigla de duas letras) nos arquivos até 2026-02; alguns arquivos trazem outro texto, como a fonte publica. O texto `null` da fonte vira valor ausente. | — | 2017-01 a 2026-02 |
| `cpf_cnpj_operador` | `CPF_CGC` | texto | CPF ou CNPJ do operador, como a ANAC publica (parte vem mascarada), nos arquivos até 2026-02. O texto `null` da fonte vira valor ausente. | — | 2017-01 a 2026-01 |
| `numero_certificado_matricula` | `NR_CERT_MATRICULA` | texto | Número do certificado de matrícula da aeronave. O texto `null` da fonte vira valor ausente. | — | 2017-01 a 2026-12 |
| `numero_serie` | `NR_SERIE` | texto | Número de série da aeronave, como o fabricante o registra; os textos `N/A`, `X`, `--` e outros ficam como a ANAC publica. O texto `null` da fonte vira valor ausente. | — | 2017-01 a 2026-12 |
| `codigo_categoria` | `CD_CATEGORIA` | texto | Código da categoria da aeronave, nos arquivos até 2026-02. O texto `null` da fonte vira valor ausente. | — | 2017-01 a 2026-01 |
| `codigo_tipo` | `CD_TIPO` | texto | Código do tipo da aeronave (tipo de uso e de homologação). O texto `null` da fonte vira valor ausente. | — | 2017-01 a 2026-12 |
| `modelo_aeronave` | `DS_MODELO` | texto | Modelo da aeronave. O texto `null` da fonte vira valor ausente. | — | 2017-01 a 2026-12 |
| `nome_fabricante` | `NM_FABRICANTE` | texto | Fabricante da aeronave. O texto `null` da fonte vira valor ausente. | — | 2017-01 a 2026-12 |
| `codigo_cls` | `CD_CLS` | texto | Código CLS que identifica o tipo da aeronave (`L1P`: avião monomotor a pistão...). O texto `null` da fonte vira valor ausente. | — | 2017-01 a 2026-12 |
| `peso_maximo_decolagem_kg` | `NR_PMD` | número | Peso máximo de decolagem da aeronave, em quilogramas. A fonte usa ponto ou vírgula como separador decimal e, em parte das linhas, o ponto como separador de milhar (`2.850` é 2850 kg): um valor em grupos de exatamente três dígitos depois do ponto (`19.449`, `1.234.567`) perde os pontos antes da conversão. Cerca de 0,08% dos valores (2.751 em 3,6 milhões) vêm com a unidade (`200kg`, `318 KG`) ou, em alguns arquivos históricos, com o valor de outra coluna (`CESSNA AIRCRAFT`, `L2J`): não convertem, ficam sem valor e a contagem vai para `quantilica.cast_nulls` (tolerância de 5% por arquivo nesta coluna). O texto `null` da fonte vira valor ausente. | kg | 2017-01 a 2026-12 |
| `codigo_tipo_icao` | `CD_TIPO_ICAO` | texto | Código ICAO do tipo da aeronave (`C172`). O texto `null` da fonte vira valor ausente. | — | 2017-01 a 2026-12 |
| `tripulacao_minima` | `NR_TRIPULACAO_MIN` | texto | Tripulação mínima da aeronave. Em alguns arquivos históricos (2017 a 2022) as colunas vêm deslocadas e a coluna traz o valor de outra (`C750`, `CESSNA AIRCRAFT`); por isso fica como texto. O texto `null` da fonte vira valor ausente. | — | 2017-01 a 2026-12 |
| `passageiros_maximo` | `NR_PASSAGEIROS_MAX` | texto | Número máximo de passageiros da aeronave. Em alguns arquivos históricos (2017 a 2022) as colunas vêm deslocadas e a coluna traz o valor de outra (`C750`, `CESSNA AIRCRAFT`); por isso fica como texto. O texto `null` da fonte vira valor ausente. | — | 2017-01 a 2026-12 |
| `assentos` | `NR_ASSENTOS` | texto | Número de assentos da aeronave. Em alguns arquivos históricos (2017 a 2022) as colunas vêm deslocadas e a coluna traz o valor de outra (`C750`, `CESSNA AIRCRAFT`); por isso fica como texto. O texto `null` da fonte vira valor ausente. | — | 2017-01 a 2026-12 |
| `ano_fabricacao` | `NR_ANO_FABRICACAO` | texto | Ano de fabricação da aeronave. Em alguns arquivos históricos (2017 a 2022) as colunas vêm deslocadas e a coluna traz o valor de outra (`C750`, `CESSNA AIRCRAFT`); por isso fica como texto. O texto `null` da fonte vira valor ausente. | — | 2017-01 a 2026-12 |
| `data_validade_cva` | `DT_VALIDADE_CVA` / `DT_VALIDADE_IAM` | data | Validade do Certificado de Verificação de Aeronavegabilidade (CVA; `DT_VALIDADE_IAM` nos arquivos antigos). A fonte mistura seis formatos: `ddmmaaaa` (`15032026`), `dmmaaaa` (`5032026`) e `dmmaa` (`50326`), em que a planilha perdeu o zero do dia, `ddmmaa` (`150326`), `aaaa-mm-dd 00:00:00` e `dd/mm/aaaa`. Ano de dois dígitos: até 39 é 20aa, a partir de 40 é 19aa (`pivo_ano`; na fonte só aparecem 00 a 19 e 46 a 99). `ABORDO` (a bordo), `ISENTA` e `ISENTO` são siglas da fonte e ficam nulas aqui. Qualquer outro texto que não é data também fica nulo e conta em `quantilica.cast_nulls`: `DSENTA`, `******` e, nos meses em que a fonte desloca as colunas (2017-11 inteiro e parte de 2020-04), o valor de outra coluna, em geral um ano de quatro dígitos. Por causa desses dois meses o limite de falhas desta coluna é 1 (sem teto); nos outros 116 arquivos as falhas são no máximo 0,03% dos valores. O texto original está em `texto_data_validade_cva`. O texto `null` da fonte vira valor ausente. | — | 2017-01 a 2026-12 |
| `texto_data_validade_cva` | `DT_VALIDADE_CVA (texto original)` | texto | Validade do CVA como a ANAC publica, sem leitura: a data em qualquer dos seis formatos de `data_validade_cva`, as siglas (`ABORDO`, `ISENTA`, `ISENTO`) e os textos que não são data. Antes da 0.16.0 esta coluna se chamava `validade_cva`. O conversor a copia da coluna `DT_VALIDADE_CVA` (ou `DT_VALIDADE_IAM`) do arquivo. O texto `null` da fonte vira valor ausente. | — | 2017-01 a 2026-12 |
| `data_validade_ca` | `DT_VALIDADE_CA` | data | Validade do Certificado de Aeronavegabilidade (CA). Os mesmos seis formatos de `data_validade_cva` (`ddmmaaaa`, `dmmaaaa`, `ddmmaa`, `dmmaa`, `aaaa-mm-dd 00:00:00` e `dd/mm/aaaa`); ano de dois dígitos: até 39 é 20aa, a partir de 40 é 19aa (`pivo_ano`; na fonte só aparecem 00 a 24 e 46 a 99). `RESRAB` e `ABORDO` são siglas da fonte e ficam nulas aqui. Qualquer outro texto que não é data (`TPP`, `SAE-XX`, `RESRA`, `DSENTA`...) também fica nulo e conta em `quantilica.cast_nulls`; nos meses de colunas deslocadas na fonte (2017-11 e 2020-04) a coluna traz o valor de outra, e por isso o limite de falhas é 1 (sem teto): nos outros 116 arquivos as falhas são no máximo 0,03% dos valores. O texto original está em `texto_data_validade_ca`. O texto `null` da fonte vira valor ausente. | — | 2017-01 a 2026-12 |
| `texto_data_validade_ca` | `DT_VALIDADE_CA (texto original)` | texto | Validade do CA como a ANAC publica, sem leitura: a data em qualquer dos seis formatos de `data_validade_ca`, as siglas (`RESRAB`, `ABORDO`) e os textos que não são data. Antes da 0.16.0 esta coluna se chamava `validade_ca`. O conversor a copia da coluna `DT_VALIDADE_CA` do arquivo. O texto `null` da fonte vira valor ausente. | — | 2017-01 a 2026-12 |
| `texto_data_cancelamento` | `DT_CANC` | texto | Data do cancelamento da matrícula. A fonte mistura `dd/mm/aaaa`, `dd/mm/aaaa hh:mm`, `aaaa-mm-dd`, `aaaa-mm-dd hh:mm:ss(.fff)` e `ddmmaaaa`; o campo fica como texto. O texto `null` da fonte vira valor ausente. | — | 2017-01 a 2026-12 |
| `descricao_motivo_cancelamento` | `DS_MOTIVO_CANC` | texto | Motivo do cancelamento da matrícula. O texto `null` da fonte vira valor ausente. | — | 2017-01 a 2026-12 |
| `codigo_interdicao` | `CD_INTERDICAO` | texto | Código da interdição da aeronave (`R`: marcas reservadas...). O texto `null` da fonte vira valor ausente. | — | 2017-01 a 2026-12 |
| `codigo_marca_nacional_1` | `CD_MARCA_NAC1` | texto | Primeira marca nacional anterior da aeronave, nos arquivos até 2026-02. O texto `null` da fonte vira valor ausente. | — | 2017-01 a 2026-01 |
| `codigo_marca_nacional_2` | `CD_MARCA_NAC2` | texto | Segunda marca nacional anterior da aeronave, nos arquivos até 2026-02. O texto `null` da fonte vira valor ausente. | — | 2017-01 a 2026-01 |
| `codigo_marca_nacional_3` | `CD_MARCA_NAC3` | texto | Terceira marca nacional anterior da aeronave, nos arquivos até 2026-02. O texto `null` da fonte vira valor ausente. | — | 2017-01 a 2026-01 |
| `codigo_marca_estrangeira` | `CD_MARCA_ESTRANGEIRA` | texto | Marca estrangeira da aeronave, nos arquivos até 2026-02; `N/A`, `NA`, `X` e `-` ficam como a ANAC publica. O texto `null` da fonte vira valor ausente. | — | 2017-01 a 2026-01 |
| `descricao_gravame` | `DS_GRAVAME` | texto | Gravame (ônus) registrado sobre a aeronave. O texto `null` da fonte vira valor ausente. | — | 2017-01 a 2026-12 |
| `texto_data_matricula` | `DT_MATRICULA` | texto | Data da matrícula da aeronave, em geral `aaaa-mm-dd hh:mm:ss`; alguns registros trazem texto de outro campo (`RESERVADAS AS MARCAS`), como a fonte publica. O campo fica como texto. O texto `null` da fonte vira valor ausente. | — | 2017-01 a 2026-12 |
| `tipo_pouso` | `TP_POUSO` | texto | Tipo de pouso da aeronave (`POUSO CONVENCIONAL`, `HELICOPTERO`, `ANFIBIO`...). O texto `null` da fonte vira valor ausente. | — | 2024-09 a 2026-12 |
| `numero_motores` | `QT_MOTOR` | inteiro | Número de motores da aeronave. O texto `null` da fonte vira valor ausente. A coluna só existe nos arquivos de 2024 em diante. | — | 2024-09 a 2026-12 |
| `tipo_motor` | `TP_MOTOR` | texto | Tipo de motor da aeronave (`MOTOR CONVENCIONAL`, `MOTOR JATO/TURBOFAN`...). O texto `null` da fonte vira valor ausente. | — | 2024-09 a 2026-12 |
| `tipo_certificado_aeronavegabilidade` | `TP_CA` | texto | Tipo do certificado de aeronavegabilidade (`CA PADRAO`, `CAVE`, `AEV`...). O texto `null` da fonte vira valor ausente. | — | 2026-02 a 2026-12 |
| `codigo_proposito_cave` | `CD_PROPOSITO_CAVE` | texto | Código do propósito do certificado CAVE; pode listar mais de um (`1,2,3,6`). O texto `null` da fonte vira valor ausente. | — | 2026-02 a 2026-12 |
| `nome_proposito_cave` | `NM_PROPOSITO_CAVE` | texto | Nome do propósito do certificado CAVE. O texto `null` da fonte vira valor ausente. | — | 2026-10 a 2026-12 |
| `classificacao_operacional` | `CF_OPERACIONAL` | texto | Regulamento que rege a operação da aeronave (`RBAC 91`, `RBAC 135`, `RBAC 121`...). O texto `null` da fonte vira valor ausente. | — | 2026-02 a 2026-12 |
| `descricao_categoria_homologacao` | `DS_CATEGORIA_HOMOLOGACAO` | texto | Categoria de homologação da aeronave (`NORMAL`, `TRANSPORTE`, `UTILIDADE`...). O texto `null` da fonte vira valor ausente. | — | 2026-02 a 2026-12 |
| `tipo_operacao` | `TP_OPERACAO` | texto | Tipo de operação da aeronave (`PRIVADO`, `PRIVADA`, `PUBLICO ESTADUAL`...); a fonte grafa o mesmo tipo de duas formas. O texto `null` da fonte vira valor ausente. | — | 2026-02 a 2026-12 |
| `data_venda` | `DT_VENDA` | data | Data da venda da aeronave: `ddmmaaaa` (`15032024`, 97% dos valores) ou `ddmmaa` (`150324`, 3%; ano de dois dígitos: até 29 é 20aa, a partir de 30 é 19aa; na fonte só aparecem 00 a 09 e 67 a 99). Valor que não é data (`29022026`, `20252026`, ano `0205`) fica nulo e conta em `quantilica.cast_nulls`. O texto original está em `texto_data_venda`. O texto `null` da fonte vira valor ausente. | — | 2026-09 a 2026-12 |
| `texto_data_venda` | `DT_VENDA (texto original)` | texto | Data da venda como a ANAC publica (`ddmmaaaa` ou `ddmmaa`), sem leitura. O conversor a copia da coluna `DT_VENDA` do arquivo. O texto `null` da fonte vira valor ausente. | — | 2026-09 a 2026-12 |
| `descricao_moeda` | `DS_MOEDA` | texto | Moeda do preço de venda (`BRL`, `USD`...). O texto `null` da fonte vira valor ausente. | — | 2026-09 a 2026-12 |
| `preco_venda` | `NR_PRECO_VENDA` | texto | Preço de venda da aeronave, como a ANAC publica (texto; os valores usam vírgula e ponto de forma inconsistente). O texto `null` da fonte vira valor ausente. | — | 2026-09 a 2026-12 |
## No lake

- Datasets `anac/rab` (histórico mensal), particionado por `ano`, `mes`, e `anac/rab-atual` (cadastro vigente), sem partições; um Parquet por arquivo de origem. Os dois usam o contrato de colunas do `rab`, cada um sob o próprio id, com os mesmos nomes e tipos; o cadastro vigente grava só as 37 colunas que o arquivo da fonte traz.
- O Parquet é tipado desde o contrato de colunas (`schema_version` 2): o conversor renomeia as colunas da fonte, converte `peso_maximo_decolagem_kg` para `float64` e `numero_motores` para `int32` e lê as datas de validade e de venda como `date` (com o texto original ao lado) e mantém as demais como texto, pelos motivos da seção Conteúdo. Os nomes mudaram em relação ao lake anterior, que guardava os cabeçalhos da fonte e tudo como texto: `MARCA` e `MARCAS` viram `marca_aeronave`, `NR_PMD` e `NRPMD` viram `peso_maximo_decolagem_kg`, `DT_VALIDADE_IAM` e `DT_VALIDADE_CVA` viram `data_validade_cva` (data) e `texto_data_validade_cva` (texto), `CPF_CNPJ` vira `cpf_cnpj_proprietario` e `CPF_CGC` vira `cpf_cnpj_operador`. O mapa completo de renomeação está no CHANGELOG do fetcher. Quem lê o lake antigo precisa reconstruir a fonte: não basta reconverter por cima.
- O conversor escolhe um arquivo por conteúdo (CSV antes de JSON antes de XLS, salvo grupos que preferem JSON) e confere o cabeçalho contra o contrato: uma coluna que o contrato não declara recusa o arquivo (`colunas_extras = "erro"`), em vez de entrar no lake com um nome inventado.
- Colunas que repetem a partição (`ano`, `mes`) saem do Parquet; o valor fica no caminho.
- Linha com mais campos que o cabeçalho não é cortada: o arquivo é lido na largura da linha mais larga e as linhas mais curtas ficam com nulo. Só campos vazios no fim da linha são ignorados. O RAB de 2020-04 tem esse caso (veja Cuidados de uso).

## Cuidados de uso

- **Nomes de coluna únicos para toda a série.** O mesmo atributo tinha nomes diferentes por formato de origem (`NRCERTMATRICULA` no JSON, `NR_CERT_MATRICULA` no XLS e no CSV; `MARCA` no histórico e `MARCAS` no cadastro vigente). No lake tipado isso já vem resolvido: use os nomes da tabela de variáveis e empilhe as partições sem renomear colunas. Os nomes da fonte continuam na coluna "Na fonte" da tabela, para quem confronta com o arquivo da ANAC.
- **Proprietários e operadores em dois formatos.** Até 2026-02 há um nome por coluna (`nome_proprietario`, `nome_operador`, com `outros_*` e os CPF/CNPJ em colunas próprias); de 2026-03 em diante, `proprietarios` e `operadores` trazem uma lista em texto JSON, com `Indisponível` nos campos que a ANAC não divulga. Para extrair nomes da lista, leia o texto como JSON (`json_extract`, no DuckDB).
- **Datas de validade e de venda: data e texto.** `data_validade_cva`, `data_validade_ca` e `data_venda` são `date`; a sigla (`ABORDO`, `RESRAB`, `ISENTA`) e o valor que não é data ficam nulos na data e inteiros na coluna `texto_data_*` ao lado. Para saber por que uma data é nula, olhe o texto; uma data com ano absurdo (`1899`, `5017`) é o que a fonte publica, não foi corrigida. `texto_data_cancelamento` e `texto_data_matricula` seguem como texto e misturam formatos e palavras.
- **Algumas colunas numéricas ficam texto.** `tripulacao_minima`, `passageiros_maximo`, `assentos` e `ano_fabricacao` podem trazer o valor de outra coluna nos arquivos históricos (2017 a 2022); converta com `TRY_CAST` e confira os valores que não viram número.
- **Peso nulo não é peso zero.** Cerca de 0,08% dos valores de `peso_maximo_decolagem_kg` (unidade colada, texto de outra coluna) viram nulo na conversão; a contagem por arquivo vai para `quantilica.cast_nulls`.
- **2020-04: 323 linhas deslocadas na fonte.** No arquivo de 2020-04, 323 de 28.414 linhas (1,1%) têm mais campos que o cabeçalho de 33, porque o valor de `outros_proprietarios` ou de `outros_operadores` (vários nomes) vem unido pelo mesmo `;` que separa as colunas. Nessas linhas os campos depois do primeiro valor múltiplo (por exemplo `sigla_uf_proprietario`, `codigo_categoria`, `descricao_gravame`) podem não corresponder ao nome da coluna; as outras 28.091 linhas estão alinhadas. O CHANGELOG do fetcher (0.12.5) registra que o mês passou a ser lido com 28.414 linhas e 33 colunas, sem as colunas `coluna_34` a `coluna_43` que existiam antes; confira as 323 linhas antes de usar essas colunas nesse mês.
- **Texto `null`.** Vira valor ausente em todas as colunas de texto.
- **Dados pessoais.** O RAB traz nome e CPF/CNPJ de proprietários e operadores (inclusive dentro de `proprietarios` e `operadores`), como a fonte publica.
- **Meses sem dado.** Não há 2019-05, e há lacunas de JSON e XLS em 2019-12 e entre 2022-09 e 2023-12 que o conversor cobre com o outro formato quando existe.
- **Dois datasets por causa da granularidade.** O cadastro vigente, sem período, grava em `rab-atual`, com o mesmo contrato de `rab`; veja a página de [`rab-atual`](rab-atual.md).

## Exemplos

Linhas por mês de partição:

```python
import duckdb

duckdb.sql("""
    SELECT ano, mes, count(*) AS linhas
    FROM read_parquet('lake/anac/rab/**/*.parquet', hive_partitioning = true, union_by_name = true)
    GROUP BY ALL ORDER BY ano, mes
""").show()
```

Aeronaves do cadastro vigente por faixa de peso máximo de decolagem (o peso é `float64` em quilogramas; as linhas sem peso saem do filtro):

```python
import duckdb

duckdb.sql("""
    SELECT marca_aeronave, modelo_aeronave, nome_fabricante, peso_maximo_decolagem_kg
    FROM read_parquet('lake/anac/rab-atual/*.parquet')
    WHERE peso_maximo_decolagem_kg > 5700
    ORDER BY peso_maximo_decolagem_kg DESC
    LIMIT 20
""").show()
```

Histórico de uma marca, com o ano de fabricação convertido apenas onde é número:

```python
import duckdb

duckdb.sql("""
    SELECT ano, mes, marca_aeronave, TRY_CAST(ano_fabricacao AS INTEGER) AS ano_fabricacao
    FROM read_parquet('lake/anac/rab/**/*.parquet', hive_partitioning = true, union_by_name = true)
    WHERE marca_aeronave = 'PPCRZ'
    ORDER BY ano, mes
""").show()
```

## Referências

- Página do conjunto de dados: https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/aeronaves/registro-aeronautico-brasileiro
- Servidor de dados abertos da ANAC: https://sistemas.anac.gov.br/dadosabertos/
