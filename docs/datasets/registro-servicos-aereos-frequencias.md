---
dataset:
  id: registro-servicos-aereos-frequencias
  fonte: anac
  titulo: "Registro de Serviços Aéreos: voos em frequências"
  resumo: "O retrato diário do registro de serviços aéreos (SIROS) da ANAC: cada linha é uma frequência de voo registrada (empresa, número do voo, equipamento, dias da semana em que opera, período de operação, etapa, origem, destino e horários em UTC). Um arquivo por dia, de 2024-01-01 em diante."
  orgao: Agência Nacional de Aviação Civil (ANAC)
  pagina_oficial: https://sas.anac.gov.br/sas/downloads/view/frmDownload
  licenca: "Não informada pela fonte: os dados são públicos pela Lei de Acesso à Informação (Lei 12.527/2011) (conferido em 2026-12-17)."
  periodicidade: "diária (um retrato por dia; o do dia corrente muda durante o dia)"
  cobertura: {inicio: "2024-01", fim: "em-curso"}
  unidade: "uma etapa de uma frequência de voo registrada no SIROS, no retrato de um dia"
  granularidade: {espacial: "Brasil e exterior (etapa entre dois aeródromos)", temporal: "dia (o retrato do registro nesse dia)"}
  formato_bruto: "CSV diário (`REGISTROS_AAAA-MM-DD.CSV`) extraído do ZIP do portal DataSAS, separador ponto e vírgula, UTF-8 com BOM, uma linha de aviso antes do cabeçalho, sem aspas"
  lake: {estado: convertido, particoes: [ano, mes], chave: [data_arquivo, codigo_siros, numero_etapa], colunas: 29}
  unidades_de_medida:
    opera_segunda_feira: "verdadeiro se a frequência opera nesse dia da semana"
    opera_terca_feira: "verdadeiro se a frequência opera nesse dia da semana"
    opera_quarta_feira: "verdadeiro se a frequência opera nesse dia da semana"
    opera_quinta_feira: "verdadeiro se a frequência opera nesse dia da semana"
    opera_sexta_feira: "verdadeiro se a frequência opera nesse dia da semana"
    opera_sabado: "verdadeiro se a frequência opera nesse dia da semana"
    opera_domingo: "verdadeiro se a frequência opera nesse dia da semana"
    quantidade_assentos: "assentos"
    numero_etapa: "número da etapa"
  dados_pessoais: nenhum
  eras: []
  revisado_em: '2026-12-17'
  versao_fetcher: 0.14.0
---

# Registro de Serviços Aéreos: voos em frequências

## Resumo

O retrato diário do registro de serviços aéreos (SIROS) da ANAC: cada linha é uma frequência de voo registrada (empresa, número do voo, equipamento, dias da semana em que opera, período de operação, etapa, origem, destino e horários em UTC). Um arquivo por dia, de 2024-01-01 em diante.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `anac/registro-servicos-aereos-frequencias` |
| Órgão | Agência Nacional de Aviação Civil (ANAC) |
| Página oficial | https://sas.anac.gov.br/sas/downloads/view/frmDownload |
| Licença | Não informada pela fonte: os dados são públicos pela Lei de Acesso à Informação (Lei 12.527/2011) (conferido em 2026-12-17). |
| Periodicidade | diária (um retrato por dia; o do dia corrente muda durante o dia) |
| Cobertura | 2024-01 a em-curso |
| Unidade (uma linha) | uma etapa de uma frequência de voo registrada no SIROS, no retrato de um dia |
| Granularidade | espacial: Brasil e exterior (etapa entre dois aeródromos); temporal: dia (o retrato do registro nesse dia) |
| Formato bruto | CSV diário (`REGISTROS_AAAA-MM-DD.CSV`) extraído do ZIP do portal DataSAS, separador ponto e vírgula, UTF-8 com BOM, uma linha de aviso antes do cabeçalho, sem aspas |
| Estado no lake | convertido |
| Partições | `ano`, `mes` |
| Chave | `data_arquivo`, `codigo_siros`, `numero_etapa` |
| Colunas | 29 |
| Unidades de medida | `opera_segunda_feira`: verdadeiro se a frequência opera nesse dia da semana; `opera_terca_feira`: verdadeiro se a frequência opera nesse dia da semana; `opera_quarta_feira`: verdadeiro se a frequência opera nesse dia da semana; `opera_quinta_feira`: verdadeiro se a frequência opera nesse dia da semana; `opera_sexta_feira`: verdadeiro se a frequência opera nesse dia da semana; `opera_sabado`: verdadeiro se a frequência opera nesse dia da semana; `opera_domingo`: verdadeiro se a frequência opera nesse dia da semana; `quantidade_assentos`: assentos; `numero_etapa`: número da etapa |
| Dados pessoais | nenhum |
| Eras | nenhuma |
| Revisado em | 2026-12-17 |
| Versão do fetcher | 0.14.0 |

## Origem e coleta

- O fetcher coleta um CSV por dia pelo portal DataSAS da ANAC (`sas.anac.gov.br`, tema 35, "Registro de Serviços Aéreos, Voos em frequências"), que não tem endereço por arquivo: é um formulário em que se escolhe o tema e o ano, lista-se a grade e baixa-se um ZIP. O fetcher extrai o CSV e o guarda com o dia no nome (`..._AAAA-MM-DD@...`).
- **Só há arquivo de verdade a partir de 2024-01-01.** A grade lista de 2018 em diante (3.187 nomes, com tamanhos de 10 a 30 MB), mas o portal entrega um ZIP sem nenhum membro para os dias de 2018 a 2023: 18 dias conferidos em 2026-12-17, espalhados por esses seis anos e incluindo os dois lados da virada (2023-12-31 vazio, 2024-01-01 com 16 MB), vieram todos vazios. Esses anos ficam fora do catálogo. A grade de 2018 tem ainda 85 dias ausentes.
- **Dias vazios dentro do período.** De 2025-02-15 a 2025-06-12 (cerca de quatro meses) os arquivos também vêm vazios: 18 dias espalhados por essa janela, todos vazios, enquanto 2025-02-14 e 2025-06-13 têm dado; é nessa janela que a grade repete o mesmo nome dezenas de vezes, várias com tamanho zero. Fora dela, nenhum dia de 2024 em diante foi visto vazio. O fetcher confirma o vazio com uma segunda tentativa, registra uma marca no acervo (o arquivo de metadados sem o dado), avisa, e não tenta de novo antes de 30 a 36 dias (dias com menos de 7 dias de idade não são marcados: podem ser atraso). Se um dia que já tinha dado passa a vir vazio, o fetcher avisa do retrocesso e mantém o dado.
- **A grade repete nomes** (versões regeradas do mesmo dia, até 123 linhas para `REGISTROS_2025-03-01.CSV`); o download devolve o mesmo conteúdo para qualquer linha de mesmo nome (as duas linhas de 2025-02-14 deram arquivos idênticos). O fetcher escolhe uma linha só: a de tamanho não zero e de data mais recente.
- O catálogo vai até **ontem**: o arquivo do dia corrente muda durante o dia. A grade traz a data do arquivo às 00:00:00, então o carimbo do nome é o próprio dia; os três últimos dias podem não estar na grade e são tratados como "ainda não publicado".
- O aviso da primeira linha (`Importante: Horários em UTC`) é exigido em todos os dias do catálogo: a ausência ou outro aviso (outro fuso) recusa o arquivo.

## Conteúdo

- Conferido em 2026-12-17 com 8 dias de 2024 a 2026 (de 45 mil a 66 mil linhas por dia, 28 colunas na fonte, o mesmo cabeçalho): `(codigo_siros, numero_etapa)` não se repete dentro de um dia, e não há linhas repetidas. Os dias de 2024-06-15 e 2026-06-15 têm 53.073 e 65.730 linhas. O contrato de colunas foi conferido com recortes reais de cada tema.
- O registro muda bastante entre dias: 2024-01-01 e 2024-01-15 têm só 6% dos pares `(codigo_siros, numero_etapa)` em comum. Cada dia é o retrato do dia, não um acúmulo.
- Cerca de metade das linhas tem `descricao_codeshare` (voos em codeshare); o resto vem vazio (nulo).
- Os dias da semana viram sete colunas booleanas, `opera_segunda_feira` a `opera_domingo`. A fonte grava, em cada coluna, o número do dia da semana (1 para segunda, 2 para terça, e assim até 7 para domingo) quando a frequência opera nesse dia e `0` quando não opera; o conversor transforma isso em verdadeiro ou falso.
- Os horários de partida e de chegada (`hora_partida`, `hora_chegada`) são hora do dia (`time`, sem data), em UTC. `data_arquivo` (o dia do retrato, tirado do nome do arquivo), `data_inicio_operacao` e `data_fim_operacao` são `date`; `data_hora_registro` é `timestamp`; `quantidade_assentos` e `numero_etapa` são inteiros de 32 bits; as demais colunas são texto (`numero_voo` fica texto, para preservar os zeros à esquerda).
- Um mesmo dia tem frequências com início de operação meses antes e fim meses depois; só uma fração (cerca de 8% em 2026-06-15) tem a data do dia dentro do período de operação (`data_inicio_operacao` a `data_fim_operacao`).

## Variáveis

As descrições abaixo são do próprio nome das colunas e do conteúdo observado: não foi encontrado dicionário de dados publicado pela ANAC para este conjunto. O horário de partida e de chegada é em UTC, como diz o aviso da primeira linha de cada arquivo; `dt_registro` não diz o fuso.

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `data_arquivo` | `dt_arquivo` | data | Dia do arquivo de origem (`REGISTROS_AAAA-MM-DD.CSV`): o retrato do registro nesse dia. Coluna do conversor, tirada do nome do arquivo (a fonte não a traz). | — | — |
| `codigo_icao_empresa` | `Cód. Empresa` | texto | Sigla ICAO da empresa aérea. | — | — |
| `nome_empresa` | `Empresa` | texto | Nome da empresa aérea. | — | — |
| `numero_voo` | `Nº Voo` | texto | Número do voo, como texto: os zeros à esquerda são parte do valor. | — | — |
| `codigo_icao_equipamento` | `Equip.` | texto | Designador ICAO do equipamento (modelo de aeronave). | — | — |
| `opera_segunda_feira` | `Seg` | lógico | Indica se o voo opera na segunda-feira: a fonte grava `1` quando opera e `0` quando não. | — | — |
| `opera_terca_feira` | `Ter` | lógico | Indica se o voo opera na terça-feira: a fonte grava `2` quando opera e `0` quando não. | — | — |
| `opera_quarta_feira` | `Qua` | lógico | Indica se o voo opera na quarta-feira: a fonte grava `3` quando opera e `0` quando não. | — | — |
| `opera_quinta_feira` | `Qui` | lógico | Indica se o voo opera na quinta-feira: a fonte grava `4` quando opera e `0` quando não. | — | — |
| `opera_sexta_feira` | `Sex` | lógico | Indica se o voo opera na sexta-feira: a fonte grava `5` quando opera e `0` quando não. | — | — |
| `opera_sabado` | `Sáb` | lógico | Indica se o voo opera no sábado: a fonte grava `6` quando opera e `0` quando não. | — | — |
| `opera_domingo` | `Dom` | lógico | Indica se o voo opera no domingo: a fonte grava `7` quando opera e `0` quando não. | — | — |
| `quantidade_assentos` | `Quant. Assentos` | inteiro | Assentos da aeronave na frequência. | assentos | — |
| `codigo_siros` | `Nº SIROS` | texto | Número do registro no SIROS (sistema de registro de serviços aéreos). | — | — |
| `descricao_situacao_siros` | `Situação SIROS` | texto | Situação do registro: `Em Operação` ou `A Operar`. | — | — |
| `data_hora_registro` | `Data Registro` | data e hora | Instante em que a frequência foi registrada, como `DD/MM/AAAA HH:MM:SS`; a fonte não informa o fuso. | — | — |
| `data_inicio_operacao` | `Início Operação` | data | Primeiro dia do período de operação. | — | — |
| `data_fim_operacao` | `Fim Operação` | data | Último dia do período de operação. | — | — |
| `descricao_natureza_operacao` | `Natureza Operação` | texto | Natureza da operação: `DOMÉSTICA` ou `INTERNACIONAL`. | — | — |
| `numero_etapa` | `Nº Etapa` | inteiro | Número da etapa dentro do voo. | — | — |
| `codigo_icao_origem` | `Cód. Origem` | texto | Código ICAO do aeródromo de origem da etapa. | — | — |
| `nome_aeroporto_origem` | `Arpt Origem` | texto | Nome, município, UF e país do aeródromo de origem, em um só texto. | — | — |
| `codigo_icao_destino` | `Cód Destino` | texto | Código ICAO do aeródromo de destino da etapa. | — | — |
| `nome_aeroporto_destino` | `Arpt Destino` | texto | Nome, município, UF e país do aeródromo de destino, em um só texto. | — | — |
| `hora_partida` | `Horário Partida` | hora | Horário previsto de partida da etapa. Horário em UTC, como o aviso na primeira linha de cada arquivo. | — | — |
| `hora_chegada` | `Horário Chegada` | hora | Horário previsto de chegada da etapa. Horário em UTC, como o aviso na primeira linha de cada arquivo. | — | — |
| `descricao_tipo_servico` | `Tipo Serviço` | texto | Tipo de serviço: regular de passageiros, de carga, não regular, sobrevoos... | — | — |
| `descricao_objeto_transporte` | `Objeto Transporte` | texto | O que o voo transporta: `PASSAGEIROS`, `CARGA` ou `NÃO APLICADO`. | — | — |
| `descricao_codeshare` | `Codeshare` | texto | Voos em codeshare (empresa e número, com o período de cada um); sem valor quando não há. | — | — |

## No lake

- Dataset `anac/registro-servicos-aereos-frequencias`, particionado por `ano`, `mes`; um Parquet por mês, com um membro por dia (a coluna `_origem` e o rodapé dizem de que arquivo veio cada linha). A leitura é dia a dia, e só o dia novo ou alterado é relido ao reconverter; o pico de memória medido é de cerca de 1,3 GB num mês de 30 dias com 65 mil linhas por dia (0,35 GB para um dia).
- Colunas tipadas pelo contrato: 7 booleanas (`opera_*`), 2 inteiros de 32 bits, 3 datas, `data_hora_registro` como data e hora, 2 horas e 14 de texto. `data_arquivo` é uma coluna do conversor (o dia do arquivo, do nome). Um valor que não cabe no tipo recusa o mês, nomeando o dia.
- O campo vazio é nulo. O BOM e a linha de aviso não entram no dado. A chave `(codigo_siros, numero_etapa)` é conferida na leitura: uma repetição dentro do dia recusa o arquivo, com a contagem e um exemplo.
- O Parquet é tipado desde o contrato de colunas (`schema_version` 2) e os nomes das colunas mudaram em relação ao esquema anterior do fetcher: por exemplo, `sg_empresa_icao` virou `codigo_icao_empresa`, `nr_voo` virou `numero_voo`, `seg` virou `opera_segunda_feira`, `cd_siros` virou `codigo_siros` e `hr_partida` virou `hora_partida`. O mapa completo está no CHANGELOG do fetcher. Quem lê um lake com os nomes antigos precisa reconstruir a fonte: não basta reconverter por cima.

## Cuidados de uso

- **A linha é uma frequência registrada, não um voo realizado.** Para o que voou, use `vra` (voo regular ativo) ou os microdados; este conjunto diz o que estava registrado, com dias da semana e período de operação.
- **Retratos diários empilhados.** Cada dia traz o registro desse dia: filtre `data_arquivo` para um dia; somar vários dias conta de novo as frequências que aparecem em mais de um.
- **Lacunas.** 2018 a 2023 não têm dado (o portal entrega arquivos vazios), nem 2025-02-15 a 2025-06-12; a coleta marca os vazios e não os repete.
- **Horários em UTC.** `hora_partida` e `hora_chegada` não são horário de Brasília; para obter o horário local, some a diferença do fuso do aeroporto à hora do dia (Brasília é UTC-3).
- **Dias da semana são booleanos.** Use `opera_segunda_feira` e as demais como filtros; o número do dia que a fonte grava (1 a 7) não é guardado, só o fato de a frequência operar ou não naquele dia.
- **Valores da fonte, sem tratamento.** `nome_aeroporto_origem` e `nome_aeroporto_destino` juntam nome, município, UF e país num texto só.

## Exemplos

Frequências registradas em 2024-06-15, por empresa e natureza:

```python
import duckdb

duckdb.sql("""
    SELECT codigo_icao_empresa, descricao_natureza_operacao, count(*) AS etapas
    FROM read_parquet('lake/anac/registro-servicos-aereos-frequencias/**/*.parquet', hive_partitioning = true, union_by_name = true)
    WHERE data_arquivo = DATE '2024-06-15'
    GROUP BY ALL ORDER BY etapas DESC
""").show()
```

Frequências que operam aos sábados e aos domingos no retrato de 2026-06-15, com os assentos registrados:

```python
import duckdb

duckdb.sql("""
    SELECT codigo_icao_empresa,
           count(*) AS etapas,
           sum(quantidade_assentos) AS assentos
    FROM read_parquet('lake/anac/registro-servicos-aereos-frequencias/**/*.parquet', hive_partitioning = true, union_by_name = true)
    WHERE data_arquivo = DATE '2026-06-15'
      AND opera_sabado AND opera_domingo
      AND data_inicio_operacao <= data_arquivo AND data_fim_operacao >= data_arquivo
    GROUP BY ALL ORDER BY etapas DESC
""").show()
```

## Referências

- Portal DataSAS da ANAC (download de arquivos, tema "Registro de Serviços Aéreos, Voos em frequências"): https://sas.anac.gov.br/sas/downloads/view/frmDownload
