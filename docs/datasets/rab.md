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
  lake: {estado: convertido, particoes: [ano, mes], chave: [], colunas: 47}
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
  revisado_em: '2026-12-17'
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
| Colunas | 47 |
| Unidades de medida | — |
| Dados pessoais | `nome_proprietario` (nome ou razão social do proprietário); `outros_proprietarios` (nomes dos demais proprietários); `proprietarios` (lista em texto JSON com nome, documento (CPF ou CNPJ) e UF dos proprietários); `cpf_cnpj_proprietario` (CPF ou CNPJ do proprietário); `nome_operador` (nome ou razão social do operador); `outros_operadores` (nomes dos demais operadores); `operadores` (lista em texto JSON com nome, documento (CPF ou CNPJ) e UF dos operadores); `cpf_cnpj_operador` (CPF ou CNPJ do operador) |
| Eras | 2022-09: nos meses sem JSON o conversor lê o XLS, cujos nomes de coluna têm sublinhado (`NR_CERT_MATRICULA`, em vez de `NRCERTMATRICULA` no JSON); no lake os dois viram `numero_certificado_matricula`; 2024-09: o CSV passa a ser publicado, com os nomes com sublinhado e três colunas novas (`TP_POUSO`, `QT_MOTOR`, `TP_MOTOR`, no lake `tipo_pouso`, `numero_motores` e `tipo_motor`) |
| Revisado em | 2026-12-17 |
| Versão do fetcher | 0.12.6 |

## Origem e coleta

- O fetcher baixa, de `Aeronaves/RAB/Historico_RAB/<AAAA-MM>.<ext>`, uma fotografia por mês desde 2017-01 (2019-05 não existe em nenhum formato); o CSV só existe desde 2024-09, e o JSON e o XLS têm lacunas pontuais (por exemplo, JSON ausente em vários meses de 2022 e 2023).
- O conversor escolhe um formato por mês: CSV, depois JSON, depois XLS. Assim, até 2024-08 a fotografia vem do JSON (ou do XLS, onde falta o JSON) e, a partir de 2024-09, do CSV.
- O cadastro vigente (`dados_aeronaves.csv`) fica em outro dataset, `rab-atual`, sem partição (veja Conteúdo).
- Conferido em 2026-11-15, com amostras de 2017-01, 2019-03 e 2022-08 (JSON, 33 colunas sem sublinhado, como `NRCERTMATRICULA`), 2023-01 (XLS, 33 colunas com sublinhado, como `NR_CERT_MATRICULA`) e 2024-10 (CSV, as mesmas 33 mais `TP_POUSO`, `QT_MOTOR` e `TP_MOTOR`).

## Conteúdo

- Amostra local de 149.926 linhas em 5 arquivo(s) Parquet, convertida em 2026-11-15 com o fetcher 0.9.0; a amostra não cobre toda a série publicada e foi gravada antes do contrato de colunas tipado. As contagens de colunas abaixo são as dos arquivos de origem: 2019-03 (JSON) com 29.558 linhas e 33 colunas; 2024-10 (CSV) com 31.895 linhas e 36 colunas; o cadastro vigente tem 35.161 linhas e 34 colunas.
- O contrato de colunas reúne os cabeçalhos de todas as eras do RAB (arquivos `.xls`, `.json` e `.csv`, de 2017-01 em diante) em 47 colunas com nomes únicos. O mesmo atributo, que a fonte grafa de formas diferentes, vira uma só coluna: `marca_aeronave` vem de `MARCA` (histórico) ou `MARCAS` (cadastro vigente) e `validade_cva` vem de `DT_VALIDADE_CVA` ou, nos arquivos antigos, de `DT_VALIDADE_IAM`. As variantes sem sublinhado do JSON (`NRCERTMATRICULA`) e com sublinhado do XLS e do CSV (`NR_CERT_MATRICULA`) chegam à mesma coluna, `numero_certificado_matricula`.
- `proprietarios` e `operadores`, presentes nos arquivos de 2026-03 em diante, são listas em texto JSON (nome, documento, UF e, para proprietários, percentual) numa só célula, e não colunas separadas; as colunas `nome_proprietario`, `outros_proprietarios`, `nome_operador` e `outros_operadores` correspondem aos arquivos até 2026-02. Quem precisa dos proprietários de toda a série precisa tratar os dois formatos.
- Só duas colunas são numéricas: `peso_maximo_decolagem_kg` (`float64`, em quilogramas) e `numero_motores` (`int32`, só nos arquivos de 2024 em diante, sem nenhum valor que não converta). A fonte usa ponto ou vírgula como separador decimal, e cerca de 0,08% dos valores (2.751 em 3,6 milhões) trazem a unidade colada (`200kg`, `318 KG`) ou o texto de outra coluna; esses valores não convertem, ficam nulos e a contagem por arquivo vai para `quantilica.cast_nulls`.
- Tripulação mínima, passageiros máximos, assentos e ano de fabricação (`tripulacao_minima`, `passageiros_maximo`, `assentos`, `ano_fabricacao`) ficam como texto: em arquivos históricos (2017 a 2022) as colunas vêm deslocadas na fonte e uma delas traz o valor de outra (`C750`, `CESSNA AIRCRAFT`), o que impede o tipo inteiro.
- As datas (`validade_cva`, `validade_ca`, `texto_data_cancelamento`, `texto_data_matricula`, `texto_data_venda`) ficam como texto, porque a fonte mistura `ddmmaaaa`, `ddmmaa`, `aaaa-mm-dd hh:mm:ss`, `dd/mm/aaaa` e palavras (`ABORDO`, `ISENTA`, `RESRAB`), e o motor de conversão não cobre o conjunto: `texto_data_venda` mistura `ddmmaaaa` (com anos impossíveis, como `0205`, em alguns registros) e `ddmmaa` (cerca de 0,8% dos valores do cadastro vigente), formato que o motor não lê; `texto_data_cancelamento` traz `dd/mm/aaaa hh:mm` e números de série do Excel; e `validade_cva`, `validade_ca` e `texto_data_matricula` trazem palavras com sentido (`ABORDO`, `ISENTA`, `RESRAB`) e, nos arquivos de 2017, o texto de outro campo. As colunas de data guardadas como texto levam o prefixo `texto_data_` (`validade_cva` e `validade_ca` seguem o mesmo critério).
- O texto `null` que a fonte publica no lugar do campo vazio vira valor ausente (nulo) em todas as colunas de texto em que aparece.
- `codigo_interdicao` (situação de aeronavegabilidade, `CD_INTERDICAO` na fonte) usa estes códigos (tabela da fonte): `R` reserva de marcas, `N` situação normal, `S` certificado de aeronavegabilidade suspenso, `C` certificado cancelado, `V` certificado vencido, `X` aeronave interditada, `U` aeronave ultraleve (situação normal), `Z` aeronave experimental (situação normal), `P` situação punitiva em vigor, `M` matrícula cancelada.
- Os motivos de suspensão da aeronavegabilidade (tabela da fonte): `1` aeronave avariada por acidentes ou incidentes, `3` pendências judiciais, `4` situação irregular no RAB, `6` situação técnica irregular, `7` não cumprimento de NCIA, `8` CVA vencida.
- O cadastro vigente (`rab-atual`) usa o mesmo contrato de colunas do `rab`, sob o próprio id. Ele traz `proprietarios` e `operadores` (as listas em texto JSON) e colunas que a fonte não documenta: `tipo_certificado_aeronavegabilidade`, `codigo_proposito_cave`, `nome_proposito_cave`, `classificacao_operacional`, `descricao_categoria_homologacao`, `tipo_operacao`, `texto_data_venda`, `descricao_moeda` e `preco_venda`. É a fotografia do dia, sem partição por período.

## Variáveis

As descrições vêm da página de metadados do conjunto no portal da ANAC (61 de 66 colunas); as demais ficam como "Sem descrição oficial".

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `marca_aeronave` | `MARCA` / `MARCAS` | texto | Marca (matrícula) da aeronave: cinco letras sem hífen (`PPCRZ`). | — | 2017-01 a 2026-11 |
| `nome_proprietario` | `PROPRIETARIO` | texto | Nome do proprietário da aeronave nos arquivos até 2026-02; `Indisponível` e `*` ficam como a ANAC publica. O texto `null` da fonte vira valor ausente. | — | 2017-01 a 2026-01 |
| `outros_proprietarios` | `OUTROS_PROPRIETARIOS` | texto | Outros proprietários da aeronave, em texto livre, nos arquivos até 2026-02. O texto `null` da fonte vira valor ausente. | — | 2023-11 |
| `proprietarios` | `PROPRIETARIOS` | texto | Proprietários da aeronave. Nos arquivos de 2026-03 em diante é uma lista em texto JSON (`[{"NOME":...,"DOCUMENTO":...,"PERCENTUAL":...,"UF":...}]`), com `Indisponível` nos campos que a ANAC não divulga. O texto `null` da fonte vira valor ausente. | — | 2026-02 a 2026-11 |
| `sigla_uf_proprietario` | `SG_UF` | texto | UF do proprietário (sigla de duas letras) nos arquivos até 2026-02; alguns arquivos trazem outro texto, como a fonte publica. O texto `null` da fonte vira valor ausente. | — | 2023-11 |
| `cpf_cnpj_proprietario` | `CPF_CNPJ` | texto | CPF ou CNPJ do proprietário, como a ANAC publica (parte vem mascarada). O texto `null` da fonte vira valor ausente. | — | 2023-11 |
| `nome_operador` | `NM_OPERADOR` | texto | Nome do operador da aeronave nos arquivos até 2026-02. O texto `null` da fonte vira valor ausente. | — | 2023-11 |
| `outros_operadores` | `OUTROS_OPERADORES` | texto | Outros operadores da aeronave, em texto livre, nos arquivos até 2026-02. O texto `null` da fonte vira valor ausente. | — | 2023-11 |
| `operadores` | `OPERADORES` | texto | Operadores da aeronave, em texto JSON (`[{"NOME":...,"DOCUMENTO":...,"UF":...}]`), nos arquivos de 2026-03 em diante. O texto `null` da fonte vira valor ausente. | — | 2026-03 a 2026-11 |
| `sigla_uf_operador` | `UF_OPERADOR` | texto | UF do operador (sigla de duas letras) nos arquivos até 2026-02; alguns arquivos trazem outro texto, como a fonte publica. O texto `null` da fonte vira valor ausente. | — | 2023-11 |
| `cpf_cnpj_operador` | `CPF_CGC` | texto | CPF ou CNPJ do operador, como a ANAC publica (parte vem mascarada), nos arquivos até 2026-02. O texto `null` da fonte vira valor ausente. | — | 2023-11 |
| `numero_certificado_matricula` | `NR_CERT_MATRICULA` | texto | Número do certificado de matrícula da aeronave. O texto `null` da fonte vira valor ausente. | — | 2023-11 |
| `numero_serie` | `NR_SERIE` | texto | Número de série da aeronave, como o fabricante o registra; os textos `N/A`, `X`, `--` e outros ficam como a ANAC publica. O texto `null` da fonte vira valor ausente. | — | 2023-11 |
| `codigo_categoria` | `CD_CATEGORIA` | texto | Código da categoria da aeronave, nos arquivos até 2026-02. O texto `null` da fonte vira valor ausente. | — | 2023-11 |
| `codigo_tipo` | `CD_TIPO` | texto | Código do tipo da aeronave (tipo de uso e de homologação). O texto `null` da fonte vira valor ausente. | — | 2023-11 |
| `modelo_aeronave` | `DS_MODELO` | texto | Modelo da aeronave. O texto `null` da fonte vira valor ausente. | — | 2023-11 |
| `nome_fabricante` | `NM_FABRICANTE` | texto | Fabricante da aeronave. O texto `null` da fonte vira valor ausente. | — | 2023-11 |
| `codigo_cls` | `CD_CLS` | texto | Código CLS que identifica o tipo da aeronave (`L1P`: avião monomotor a pistão...). O texto `null` da fonte vira valor ausente. | — | 2023-11 |
| `peso_maximo_decolagem_kg` | `NR_PMD` | número | Peso máximo de decolagem da aeronave, em quilogramas. A fonte usa ponto ou vírgula como separador decimal e, em parte das linhas, o ponto como separador de milhar (`2.850` é 2850 kg): um valor em grupos de exatamente três dígitos depois do ponto (`19.449`, `1.234.567`) perde os pontos antes da conversão. Cerca de 0,08% dos valores (2.751 em 3,6 milhões) vêm com a unidade (`200kg`, `318 KG`) ou, em alguns arquivos históricos, com o valor de outra coluna (`CESSNA AIRCRAFT`, `L2J`): não convertem, ficam sem valor e a contagem vai para `quantilica.cast_nulls` (tolerância de 5% por arquivo nesta coluna). O texto `null` da fonte vira valor ausente. | kg | 2023-11 |
| `codigo_tipo_icao` | `CD_TIPO_ICAO` | texto | Código ICAO do tipo da aeronave (`C172`). O texto `null` da fonte vira valor ausente. | — | 2023-11 |
| `tripulacao_minima` | `NR_TRIPULACAO_MIN` | texto | Tripulação mínima da aeronave. Em alguns arquivos históricos (2017 a 2022) as colunas vêm deslocadas e a coluna traz o valor de outra (`C750`, `CESSNA AIRCRAFT`); por isso fica como texto. O texto `null` da fonte vira valor ausente. | — | 2023-11 |
| `passageiros_maximo` | `NR_PASSAGEIROS_MAX` | texto | Número máximo de passageiros da aeronave. Em alguns arquivos históricos (2017 a 2022) as colunas vêm deslocadas e a coluna traz o valor de outra (`C750`, `CESSNA AIRCRAFT`); por isso fica como texto. O texto `null` da fonte vira valor ausente. | — | 2023-11 |
| `assentos` | `NR_ASSENTOS` | texto | Número de assentos da aeronave. Em alguns arquivos históricos (2017 a 2022) as colunas vêm deslocadas e a coluna traz o valor de outra (`C750`, `CESSNA AIRCRAFT`); por isso fica como texto. O texto `null` da fonte vira valor ausente. | — | 2023-11 |
| `ano_fabricacao` | `NR_ANO_FABRICACAO` | texto | Ano de fabricação da aeronave. Em alguns arquivos históricos (2017 a 2022) as colunas vêm deslocadas e a coluna traz o valor de outra (`C750`, `CESSNA AIRCRAFT`); por isso fica como texto. O texto `null` da fonte vira valor ausente. | — | 2023-11 |
| `validade_cva` | `DT_VALIDADE_CVA` / `DT_VALIDADE_IAM` | texto | Validade do Certificado de Verificação de Aeronavegabilidade (CVA; `DT_VALIDADE_IAM` nos arquivos antigos). A fonte mistura datas em vários formatos (`ddmmaaaa`, `ddmmaa`, `aaaa-mm-dd hh:mm:ss`, `dd/mm/aaaa`) com os textos `ABORDO`, `ISENTA` e `ISENTO`; o campo fica como texto. O texto `null` da fonte vira valor ausente. | — | 2017-01 a 2023-11 |
| `validade_ca` | `DT_VALIDADE_CA` | texto | Validade do Certificado de Aeronavegabilidade (CA). A fonte mistura datas em vários formatos com os textos `RESRAB` e `ABORDO`; o campo fica como texto. O texto `null` da fonte vira valor ausente. | — | 2023-11 |
| `texto_data_cancelamento` | `DT_CANC` | texto | Data do cancelamento da matrícula. A fonte mistura `dd/mm/aaaa`, `dd/mm/aaaa hh:mm`, `aaaa-mm-dd`, `aaaa-mm-dd hh:mm:ss(.fff)` e `ddmmaaaa`; o campo fica como texto. O texto `null` da fonte vira valor ausente. | — | 2023-11 |
| `descricao_motivo_cancelamento` | `DS_MOTIVO_CANC` | texto | Motivo do cancelamento da matrícula. O texto `null` da fonte vira valor ausente. | — | 2023-11 |
| `codigo_interdicao` | `CD_INTERDICAO` | texto | Código da interdição da aeronave (`R`: marcas reservadas...). O texto `null` da fonte vira valor ausente. | — | 2023-11 |
| `codigo_marca_nacional_1` | `CD_MARCA_NAC1` | texto | Primeira marca nacional anterior da aeronave, nos arquivos até 2026-02. O texto `null` da fonte vira valor ausente. | — | 2023-11 |
| `codigo_marca_nacional_2` | `CD_MARCA_NAC2` | texto | Segunda marca nacional anterior da aeronave, nos arquivos até 2026-02. O texto `null` da fonte vira valor ausente. | — | 2023-11 |
| `codigo_marca_nacional_3` | `CD_MARCA_NAC3` | texto | Terceira marca nacional anterior da aeronave, nos arquivos até 2026-02. O texto `null` da fonte vira valor ausente. | — | 2023-11 |
| `codigo_marca_estrangeira` | `CD_MARCA_ESTRANGEIRA` | texto | Marca estrangeira da aeronave, nos arquivos até 2026-02; `N/A`, `NA`, `X` e `-` ficam como a ANAC publica. O texto `null` da fonte vira valor ausente. | — | 2023-11 |
| `descricao_gravame` | `DS_GRAVAME` | texto | Gravame (ônus) registrado sobre a aeronave. O texto `null` da fonte vira valor ausente. | — | 2023-11 |
| `texto_data_matricula` | `DT_MATRICULA` | texto | Data da matrícula da aeronave, em geral `aaaa-mm-dd hh:mm:ss`; alguns registros trazem texto de outro campo (`RESERVADAS AS MARCAS`), como a fonte publica. O campo fica como texto. O texto `null` da fonte vira valor ausente. | — | 2017-01 a 2026-11 |
| `tipo_pouso` | `TP_POUSO` | texto | Tipo de pouso da aeronave (`POUSO CONVENCIONAL`, `HELICOPTERO`, `ANFIBIO`...). O texto `null` da fonte vira valor ausente. | — | 2024-09 a 2026-11 |
| `numero_motores` | `QT_MOTOR` | inteiro | Número de motores da aeronave. O texto `null` da fonte vira valor ausente. A coluna só existe nos arquivos de 2024 em diante. | — | 2024-09 a 2026-11 |
| `tipo_motor` | `TP_MOTOR` | texto | Tipo de motor da aeronave (`MOTOR CONVENCIONAL`, `MOTOR JATO/TURBOFAN`...). O texto `null` da fonte vira valor ausente. | — | 2024-09 a 2026-11 |
| `tipo_certificado_aeronavegabilidade` | `TP_CA` | texto | Tipo do certificado de aeronavegabilidade (`CA PADRAO`, `CAVE`, `AEV`...). O texto `null` da fonte vira valor ausente. | — | 2026-02 a 2026-11 |
| `codigo_proposito_cave` | `CD_PROPOSITO_CAVE` | texto | Código do propósito do certificado CAVE; pode listar mais de um (`1,2,3,6`). O texto `null` da fonte vira valor ausente. | — | 2026-02 a 2026-11 |
| `nome_proposito_cave` | `NM_PROPOSITO_CAVE` | texto | Nome do propósito do certificado CAVE. O texto `null` da fonte vira valor ausente. | — | 2026-10 a 2026-11 |
| `classificacao_operacional` | `CF_OPERACIONAL` | texto | Regulamento que rege a operação da aeronave (`RBAC 91`, `RBAC 135`, `RBAC 121`...). O texto `null` da fonte vira valor ausente. | — | 2026-02 a 2026-11 |
| `descricao_categoria_homologacao` | `DS_CATEGORIA_HOMOLOGACAO` | texto | Categoria de homologação da aeronave (`NORMAL`, `TRANSPORTE`, `UTILIDADE`...). O texto `null` da fonte vira valor ausente. | — | 2026-02 a 2026-11 |
| `tipo_operacao` | `TP_OPERACAO` | texto | Tipo de operação da aeronave (`PRIVADO`, `PRIVADA`, `PUBLICO ESTADUAL`...); a fonte grafa o mesmo tipo de duas formas. O texto `null` da fonte vira valor ausente. | — | 2026-02 a 2026-11 |
| `texto_data_venda` | `DT_VENDA` | texto | Data da venda da aeronave, como `ddmmaaaa` (e, em cerca de 0,8% dos valores, `ddmmaa`); o campo fica como texto porque o motor não lê `ddmmaa`. O texto `null` da fonte vira valor ausente. | — | 2026-09 a 2026-11 |
| `descricao_moeda` | `DS_MOEDA` | texto | Moeda do preço de venda (`BRL`, `USD`...). O texto `null` da fonte vira valor ausente. | — | 2026-09 a 2026-11 |
| `preco_venda` | `NR_PRECO_VENDA` | texto | Preço de venda da aeronave, como a ANAC publica (texto; os valores usam vírgula e ponto de forma inconsistente). O texto `null` da fonte vira valor ausente. | — | 2026-09 a 2026-11 |
## No lake

- Datasets `anac/rab` (histórico mensal), particionado por `ano`, `mes`, e `anac/rab-atual` (cadastro vigente), sem partições; um Parquet por arquivo de origem. Os dois usam o contrato de colunas do `rab`, cada um sob o próprio id, e por isso têm as mesmas 47 colunas e os mesmos tipos.
- O Parquet é tipado desde o contrato de colunas (`schema_version` 2): o conversor renomeia as colunas da fonte, converte `peso_maximo_decolagem_kg` para `float64` e `numero_motores` para `int32` e mantém as demais como texto, pelos motivos da seção Conteúdo. Os nomes mudaram em relação ao lake anterior, que guardava os cabeçalhos da fonte e tudo como texto: `MARCA` e `MARCAS` viram `marca_aeronave`, `NR_PMD` e `NRPMD` viram `peso_maximo_decolagem_kg`, `DT_VALIDADE_IAM` e `DT_VALIDADE_CVA` viram `validade_cva`, `CPF_CNPJ` vira `cpf_cnpj_proprietario` e `CPF_CGC` vira `cpf_cnpj_operador`. O mapa completo de renomeação está no CHANGELOG do fetcher. Quem lê o lake antigo precisa reconstruir a fonte: não basta reconverter por cima.
- O conversor escolhe um arquivo por conteúdo (CSV antes de JSON antes de XLS, salvo grupos que preferem JSON) e confere o cabeçalho contra o contrato: uma coluna que o contrato não declara recusa o arquivo (`colunas_extras = "erro"`), em vez de entrar no lake com um nome inventado.
- Colunas que repetem a partição (`ano`, `mes`) saem do Parquet; o valor fica no caminho.
- Linha com mais campos que o cabeçalho não é cortada: o arquivo é lido na largura da linha mais larga e as linhas mais curtas ficam com nulo. Só campos vazios no fim da linha são ignorados. O RAB de 2020-04 tem esse caso (veja Cuidados de uso).

## Cuidados de uso

- **Nomes de coluna únicos para toda a série.** O mesmo atributo tinha nomes diferentes por formato de origem (`NRCERTMATRICULA` no JSON, `NR_CERT_MATRICULA` no XLS e no CSV; `MARCA` no histórico e `MARCAS` no cadastro vigente). No lake tipado isso já vem resolvido: use os nomes da tabela de variáveis e empilhe as partições sem renomear colunas. Os nomes da fonte continuam na coluna "Na fonte" da tabela, para quem confronta com o arquivo da ANAC.
- **Proprietários e operadores em dois formatos.** Até 2026-02 há um nome por coluna (`nome_proprietario`, `nome_operador`, com `outros_*` e os CPF/CNPJ em colunas próprias); de 2026-03 em diante, `proprietarios` e `operadores` trazem uma lista em texto JSON, com `Indisponível` nos campos que a ANAC não divulga. Para extrair nomes da lista, leia o texto como JSON (`json_extract`, no DuckDB).
- **Datas são texto.** `validade_cva`, `validade_ca` e as colunas `texto_data_*` misturam formatos e palavras; não há como converter por uma regra só. Trate cada formato (`ddmmaaaa`, `dd/mm/aaaa`, `aaaa-mm-dd hh:mm:ss`) antes de comparar datas e descarte os textos que não são data (`ABORDO`, `ISENTA`).
- **Algumas colunas numéricas ficam texto.** `tripulacao_minima`, `passageiros_maximo`, `assentos` e `ano_fabricacao` podem trazer o valor de outra coluna nos arquivos históricos (2017 a 2022); converta com `TRY_CAST` e confira os valores que não viram número.
- **Peso nulo não é peso zero.** Cerca de 0,08% dos valores de `peso_maximo_decolagem_kg` (unidade colada, texto de outra coluna) viram nulo na conversão; a contagem por arquivo vai para `quantilica.cast_nulls`.
- **2020-04: 323 linhas deslocadas na fonte.** No arquivo de 2020-04, 323 de 28.414 linhas (1,1%) têm mais campos que o cabeçalho de 33, porque o valor de `outros_proprietarios` ou de `outros_operadores` (vários nomes) vem unido pelo mesmo `;` que separa as colunas. Nessas linhas os campos depois do primeiro valor múltiplo (por exemplo `sigla_uf_proprietario`, `codigo_categoria`, `descricao_gravame`) podem não corresponder ao nome da coluna; as outras 28.091 linhas estão alinhadas. O CHANGELOG do fetcher (0.12.5) registra que o mês passou a ser lido com 28.414 linhas e 33 colunas, sem as colunas `coluna_34` a `coluna_43` que existiam antes; confira as 323 linhas antes de usar essas colunas nesse mês.
- **Texto `null`.** Vira valor ausente em todas as colunas de texto.
- **Dados pessoais.** O RAB traz nome e CPF/CNPJ de proprietários e operadores (inclusive dentro de `proprietarios` e `operadores`), como a fonte publica.
- **Meses sem dado.** Não há 2019-05, e há lacunas de JSON e XLS em 2019-12 e entre 2022-09 e 2023-12 que o conversor cobre com o outro formato quando existe.
- **Dois datasets por causa da granularidade.** O cadastro vigente, sem período, grava em `rab-atual`, com o mesmo contrato e as mesmas colunas de `rab`; esta página descreve os dois.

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
