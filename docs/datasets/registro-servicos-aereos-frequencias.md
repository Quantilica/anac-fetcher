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
  lake: {estado: convertido, particoes: [ano, mes], chave: [dt_arquivo, cd_siros, nr_etapa], colunas: 29}
  unidades_de_medida:
    seg: "dia da semana (1 a 7) se opera, 0 se não"
    ter: "dia da semana (1 a 7) se opera, 0 se não"
    qua: "dia da semana (1 a 7) se opera, 0 se não"
    qui: "dia da semana (1 a 7) se opera, 0 se não"
    sex: "dia da semana (1 a 7) se opera, 0 se não"
    sab: "dia da semana (1 a 7) se opera, 0 se não"
    dom: "dia da semana (1 a 7) se opera, 0 se não"
    nr_assentos: "assentos"
    nr_etapa: "número da etapa"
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
| Chave | `dt_arquivo`, `cd_siros`, `nr_etapa` |
| Colunas | 29 |
| Unidades de medida | `seg`: dia da semana (1 a 7) se opera, 0 se não; `ter`: dia da semana (1 a 7) se opera, 0 se não; `qua`: dia da semana (1 a 7) se opera, 0 se não; `qui`: dia da semana (1 a 7) se opera, 0 se não; `sex`: dia da semana (1 a 7) se opera, 0 se não; `sab`: dia da semana (1 a 7) se opera, 0 se não; `dom`: dia da semana (1 a 7) se opera, 0 se não; `nr_assentos`: assentos; `nr_etapa`: número da etapa |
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

- Conferido em 2026-12-17 com 8 dias de 2024 a 2026 (de 45 mil a 66 mil linhas por dia, 28 colunas, o mesmo cabeçalho): `(cd_siros, nr_etapa)` não se repete dentro de um dia, e não há linhas repetidas. Os dias de 2024-06-15 e 2026-06-15 têm 53.073 e 65.730 linhas.
- O registro muda bastante entre dias: 2024-01-01 e 2024-01-15 têm só 6% dos pares `(cd_siros, nr_etapa)` em comum. Cada dia é o retrato do dia, não um acúmulo.
- Cerca de metade das linhas tem `ds_codeshare` (voos em codeshare); o resto vem vazio. `Seg` a `Dom` valem `0` ou o número do dia da semana (1 a 7).
- Um mesmo dia tem frequências com início de operação meses antes e fim meses depois; só uma fração (cerca de 8% em 2026-06-15) tem a data do dia dentro do período de operação.

## Variáveis

As descrições abaixo são do próprio nome das colunas e do conteúdo observado: não foi encontrado dicionário de dados publicado pela ANAC para este conjunto. O horário de partida e de chegada é em UTC, como diz o aviso da primeira linha de cada arquivo; `dt_registro` não diz o fuso.

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `dt_arquivo` | `(nome do arquivo)` | data | Dia do arquivo de origem (`REGISTROS_AAAA-MM-DD.CSV`): o retrato do registro nesse dia. Coluna do conversor. | data | todo |
| `sg_empresa_icao` | `Cód. Empresa` | texto | Sigla ICAO da empresa aérea. | — | todo |
| `nm_empresa` | `Empresa` | texto | Nome da empresa aérea. | — | todo |
| `nr_voo` | `Nº Voo` | texto | Número do voo (texto: preserva os zeros à esquerda). | — | todo |
| `sg_equipamento_icao` | `Equip.` | texto | Designador ICAO do equipamento (modelo de aeronave). | — | todo |
| `seg` | `Seg` | inteiro | Segunda-feira: `1` se o voo opera nesse dia da semana, `0` se não. | 1 ou 0 | todo |
| `ter` | `Ter` | inteiro | Terça-feira: `2` se opera, `0` se não. | 2 ou 0 | todo |
| `qua` | `Qua` | inteiro | Quarta-feira: `3` se opera, `0` se não. | 3 ou 0 | todo |
| `qui` | `Qui` | inteiro | Quinta-feira: `4` se opera, `0` se não. | 4 ou 0 | todo |
| `sex` | `Sex` | inteiro | Sexta-feira: `5` se opera, `0` se não. | 5 ou 0 | todo |
| `sab` | `Sáb` | inteiro | Sábado: `6` se opera, `0` se não. | 6 ou 0 | todo |
| `dom` | `Dom` | inteiro | Domingo: `7` se opera, `0` se não. | 7 ou 0 | todo |
| `nr_assentos` | `Quant. Assentos` | inteiro | Assentos da aeronave na frequência. | assentos | todo |
| `cd_siros` | `Nº SIROS` | texto | Número do registro no SIROS (sistema de registro de serviços aéreos). | — | todo |
| `ds_situacao_siros` | `Situação SIROS` | texto | Situação do registro: `Em Operação` ou `A Operar`. | `Em Operação`, `A Operar` | todo |
| `dt_registro` | `Data Registro` | data e hora | Data e hora em que a frequência foi registrada. | data e hora, sem fuso | todo |
| `dt_inicio_operacao` | `Início Operação` | data | Primeiro dia do período de operação. | — | todo |
| `dt_fim_operacao` | `Fim Operação` | data | Último dia do período de operação. | — | todo |
| `ds_natureza_operacao` | `Natureza Operação` | texto | Natureza da operação: doméstica ou internacional. | `DOMÉSTICA`, `INTERNACIONAL` | todo |
| `nr_etapa` | `Nº Etapa` | inteiro | Número da etapa dentro do voo. | — | todo |
| `sg_icao_origem` | `Cód. Origem` | texto | Código ICAO do aeródromo de origem da etapa. | — | todo |
| `ds_aeroporto_origem` | `Arpt Origem` | texto | Nome, município, UF e país do aeródromo de origem, em um só texto. | — | todo |
| `sg_icao_destino` | `Cód Destino` | texto | Código ICAO do aeródromo de destino da etapa. | — | todo |
| `ds_aeroporto_destino` | `Arpt Destino` | texto | Nome, município, UF e país do aeródromo de destino, em um só texto. | — | todo |
| `hr_partida` | `Horário Partida` | hora (HH:MM) | Horário previsto de partida. | HH:MM, UTC | todo |
| `hr_chegada` | `Horário Chegada` | hora (HH:MM) | Horário previsto de chegada. | HH:MM, UTC | todo |
| `ds_tipo_servico` | `Tipo Serviço` | texto | Tipo de serviço: regular de passageiros, de carga, não regular, sobrevoos... | — | todo |
| `ds_objeto_transporte` | `Objeto Transporte` | texto | O que o voo transporta: `PASSAGEIROS`, `CARGA` ou `NÃO APLICADO`. | `PASSAGEIROS`, `CARGA`, `NÃO APLICADO` | todo |
| `ds_codeshare` | `Codeshare` | texto | Voos em codeshare (empresa/número, com o período de cada um); nulo quando não há. | — | todo |

## No lake

- Dataset `anac/registro-servicos-aereos-frequencias`, particionado por `ano`, `mes`; um Parquet por mês, com um membro por dia (a coluna `_origem` e o rodapé dizem de que arquivo veio cada linha). A leitura é dia a dia, e só o dia novo ou alterado é relido ao reconverter; o pico de memória medido é de cerca de 1,3 GB num mês de 30 dias com 65 mil linhas por dia (0,35 GB para um dia).
- Colunas tipadas: números inteiros de 32 bits, datas, `dt_registro` como data e hora, os horários como hora; textos como a fonte os publica (`nr_voo` fica texto: preserva os zeros à esquerda). `dt_arquivo` é uma coluna do conversor (o dia do arquivo, do nome). Um valor que não cabe no tipo recusa o mês, nomeando o dia.
- O campo vazio é nulo. O BOM e a linha de aviso não entram no dado. A chave `(cd_siros, nr_etapa)` é conferida na leitura: uma repetição dentro do dia recusa o arquivo, com a contagem e um exemplo.

## Cuidados de uso

- **A linha é uma frequência registrada, não um voo realizado.** Para o que voou, use `vra` (voo regular ativo) ou os microdados; este conjunto diz o que estava registrado, com dias da semana e período de operação.
- **Retratos diários empilhados.** Cada dia traz o registro desse dia: filtre `dt_arquivo` para um dia; somar vários dias conta de novo as frequências que aparecem em mais de um.
- **Lacunas.** 2018 a 2023 não têm dado (o portal entrega arquivos vazios), nem 2025-02-15 a 2025-06-12; a coleta marca os vazios e não os repete.
- **Horários em UTC.** `hr_partida` e `hr_chegada` não são horário de Brasília.
- **Valores da fonte, sem tratamento.** `ds_aeroporto_*` junta nome, município, UF e país num texto só.

## Exemplos

Frequências registradas em 2024-06-15, por empresa e natureza:

```python
import duckdb

duckdb.sql("""
    SELECT sg_empresa_icao, ds_natureza_operacao, count(*) AS etapas
    FROM read_parquet('lake/anac/registro-servicos-aereos-frequencias/**/*.parquet', hive_partitioning = true, union_by_name = true)
    WHERE dt_arquivo = DATE '2024-06-15'
    GROUP BY ALL ORDER BY etapas DESC
""").show()
```

## Referências

- Portal DataSAS da ANAC (download de arquivos, tema "Registro de Serviços Aéreos, Voos em frequências"): https://sas.anac.gov.br/sas/downloads/view/frmDownload
