---
dataset:
  id: tarifas-aereas-domesticas
  fonte: anac
  titulo: "Tarifas aéreas de passageiros: domésticas"
  resumo: "Tarifas aéreas comercializadas em voos domésticos, agregadas por mês, empresa, rota (origem e destino) e valor da tarifa, com o número de assentos vendidos em cada tarifa."
  orgao: Agência Nacional de Aviação Civil (ANAC)
  pagina_oficial: https://sas.anac.gov.br/sas/downloads/view/frmDownload
  licenca: "Não informada pela fonte: os dados são públicos por força da Resolução ANAC nº 437/2017 e da Lei de Acesso à Informação (conferido em 2026-12-16)."
  periodicidade: "mensal; os meses recentes são reescritos pela ANAC"
  cobertura: {inicio: "2002-01", fim: "em-curso"}
  unidade: "uma combinação de mês, empresa, origem, destino e valor de tarifa, com os assentos vendidos nela"
  granularidade: {espacial: "rota (par de aeródromos, código ICAO)", temporal: "mês"}
  formato_bruto: "CSV mensal extraído do ZIP do portal DataSAS, separador ponto e vírgula, decimal com vírgula, um arquivo por mês"
  lake: {estado: convertido, particoes: [ano, mes], chave: [], colunas: 5}
  unidades_de_medida:
    valor_tarifa: "reais (R$), 2 casas decimais"
    quantidade_assentos: "assentos (unidades)"
  dados_pessoais: nenhum
  eras: []
  revisado_em: '2026-12-17'
  versao_fetcher: 0.14.0
---

# Tarifas aéreas de passageiros: domésticas

## Resumo

Tarifas aéreas comercializadas em voos domésticos, agregadas por mês, empresa, rota (origem e destino) e valor da tarifa, com o número de assentos vendidos em cada tarifa.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `anac/tarifas-aereas-domesticas` |
| Órgão | Agência Nacional de Aviação Civil (ANAC) |
| Página oficial | https://sas.anac.gov.br/sas/downloads/view/frmDownload |
| Licença | Não informada pela fonte: os dados são públicos por força da Resolução ANAC nº 437/2017 e da Lei de Acesso à Informação (conferido em 2026-12-16). |
| Periodicidade | mensal; os meses recentes são reescritos pela ANAC |
| Cobertura | 2002-01 a em-curso |
| Unidade (uma linha) | uma combinação de mês, empresa, origem, destino e valor de tarifa, com os assentos vendidos nela |
| Granularidade | espacial: rota (par de aeródromos, código ICAO); temporal: mês |
| Formato bruto | CSV mensal extraído do ZIP do portal DataSAS, separador ponto e vírgula, decimal com vírgula, um arquivo por mês |
| Estado no lake | convertido |
| Partições | `ano`, `mes` |
| Chave | — |
| Colunas | 5 |
| Unidades de medida | `valor_tarifa`: reais (R$), 2 casas decimais; `quantidade_assentos`: assentos (unidades) |
| Dados pessoais | nenhum |
| Eras | nenhuma |
| Revisado em | 2026-12-17 |
| Versão do fetcher | 0.14.0 |

## Origem e coleta

- O fetcher coleta o CSV mensal pelo portal DataSAS da ANAC (`sas.anac.gov.br`, tema 14), que não tem endereço por arquivo: é um formulário em que se escolhe o tema e o ano, lista-se a grade de arquivos e baixa-se um ZIP com o CSV. O fetcher extrai o CSV do ZIP e o guarda com a data e hora da grade (a única pista de frescor do portal) como data do arquivo; a ANAC reescreve os meses recentes, e uma reescrita sem mudança de conteúdo não vira versão nova.
- O nome do arquivo no portal nem sempre segue o padrão (em 2026-05 a grade lista `202605 (1).CSV`): o fetcher resolve o arquivo pelo ano e mês da grade, nunca pelo nome.
- Norma de origem: Resolução ANAC nº 437/2017 (divulgação das tarifas aéreas comercializadas). Os dados são agregados por empresa, rota e tarifa; não há passageiro individual.
- Cobertura: de 2002-01 ao mês corrente, um arquivo por mês. Os meses mais recentes (o corrente e os três anteriores) podem não estar na grade ainda: o fetcher os trata como "ainda não publicado". Em 2026 a ANAC publicou os meses com 3 a 7 semanas de atraso, e junho e julho saíram juntos, em agosto.
- Conferido em 2026-12-16: 298 arquivos, de 2002-01 a 2026-10, sem lacunas. Tamanhos: 2002-01 com 3.059 linhas, 2016-12 com 327.202, 2019-01 com 418.098, 2026-05 com 868.086 e 2026-10 com 913.638.
- O cabeçalho do CSV mudou: até pelo menos 2019 é `ANO;MES;EMPRESA;ORIGEM;DESTINO;TARIFA;ASSENTOS`, e nos arquivos recentes `nr_ano_referencia;nr_mes_referencia;sg_empresa_icao;sg_icao_origem;sg_icao_destino;nr_tarifa;nr_assentos`. O conversor aceita os dois e grava os nomes do contrato de colunas (`codigo_icao_empresa`, `codigo_icao_origem`, `codigo_icao_destino`, `valor_tarifa` e `quantidade_assentos`); um cabeçalho que a fonte nunca publicou recusa o mês.

## Conteúdo

- Amostra local de 2.538.772 linhas em 7 arquivo(s) Parquet (2002-01, 2005-07, 2010-01, 2016-12, 2019-01, 2026-05 e 2026-10), convertida em 2026-12-16; a amostra não cobre toda a série publicada.
- Não há linhas repetidas nem tarifas zero ou negativas nos arquivos conferidos. A tarifa tem 1 ou 2 casas decimais na fonte (a partir de 2026 aparecem valores como `1300,0`) e sai sempre com 2 casas.
- Os assentos vão de 1 a dezenas de milhares nos meses antigos (arquivos pequenos, de poucas empresas) e a poucas centenas nos recentes.
- O arquivo da fonte também traz ano e mês, que o conversor confere contra o mês do nome do arquivo e tira do payload porque já estão na partição.
- Tipos: `valor_tarifa` é decimal de 12 dígitos e 2 casas (reais), `quantidade_assentos` é inteiro de 32 bits e `codigo_icao_empresa`, `codigo_icao_origem` e `codigo_icao_destino` são texto. As cinco colunas são obrigatórias: um campo vazio ou um valor fora do formato recusa o mês.

## Variáveis

As descrições abaixo são do próprio nome das colunas: não foi encontrado dicionário de dados publicado pela ANAC para este conjunto.

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `codigo_icao_empresa` | `sg_empresa_icao` / `EMPRESA` | texto | Código ICAO da empresa aérea que vendeu a tarifa (`AZU`). | — | — |
| `codigo_icao_origem` | `sg_icao_origem` / `ORIGEM` | texto | Código ICAO do aeródromo de origem do trecho (`SBGR`). | — | — |
| `codigo_icao_destino` | `sg_icao_destino` / `DESTINO` | texto | Código ICAO do aeródromo de destino do trecho (`SBSP`). | — | — |
| `valor_tarifa` | `nr_tarifa` / `TARIFA` | decimal | Tarifa média das passagens vendidas no trecho no mês, em reais, com duas casas. O separador decimal (vírgula ou ponto) varia entre arquivos. | R$ | — |
| `quantidade_assentos` | `nr_assentos` / `ASSENTOS` | inteiro | Assentos vendidos no trecho no mês com essa tarifa. | assentos | — |

## No lake

- Dataset `anac/tarifas-aereas-domesticas`, particionado por `ano`, `mes`; um Parquet por mês.
- Diferente da maioria dos conjuntos da ANAC, as colunas são tipadas pelo contrato: `valor_tarifa` decimal de 12 dígitos e 2 casas, `quantidade_assentos` inteiro de 32 bits e o resto texto. O decimal da fonte (vírgula aqui; ponto em alguns arquivos das internacionais) é decidido por arquivo, e um valor que não cabe no tipo recusa o mês em vez de virar nulo.
- Colunas que repetem a partição (`ano`, `mes`) saem do Parquet; o valor fica no caminho.
- O Parquet é tipado desde o contrato de colunas (`schema_version` 2) e os nomes das colunas mudaram em relação ao esquema anterior do fetcher: `sg_empresa_icao` virou `codigo_icao_empresa`, `sg_icao_origem` virou `codigo_icao_origem`, `sg_icao_destino` virou `codigo_icao_destino`, `nr_tarifa` virou `valor_tarifa` e `nr_assentos` virou `quantidade_assentos`. O mapa completo está no CHANGELOG do fetcher. Quem lê um lake com os nomes antigos precisa reconstruir a fonte: não basta reconverter por cima.

## Cuidados de uso

- **A linha é uma tarifa, não uma passagem.** `quantidade_assentos` diz quantos assentos foram vendidos naquela tarifa; para a tarifa média da rota, pondere por `quantidade_assentos`.
- **Decimal exato.** `valor_tarifa` é decimal(12,2), não ponto flutuante: soma e multiplicação preservam os centavos. Ao ponderar, o resultado do produto por `quantidade_assentos` já sai em decimal; converta para `DOUBLE` só no final, se precisar.
- **Meses recentes mudam.** A ANAC reescreve os arquivos dos meses mais novos (por exemplo, 2024-12 em março de 2025); a coleta guarda cada versão com a data da grade.
- **Valores da fonte, sem tratamento.** Tarifas muito altas ou muito baixas, e rotas com poucos assentos, estão como a ANAC as publica.
- **Domésticas e internacionais não se juntam sem cuidado**: têm esquemas diferentes (as internacionais trazem retorno e classe) e outra cobertura.

## Exemplos

Tarifa média ponderada pelos assentos, por mês:

```python
import duckdb

duckdb.sql("""
    SELECT ano, mes,
           sum(valor_tarifa * quantidade_assentos) / sum(quantidade_assentos) AS tarifa_media,
           sum(quantidade_assentos) AS assentos
    FROM read_parquet('lake/anac/tarifas-aereas-domesticas/**/*.parquet', hive_partitioning = true, union_by_name = true)
    GROUP BY ALL ORDER BY ano, mes
""").show()
```

Tarifa média por empresa em um mês, com as maiores tarifas médias primeiro:

```python
import duckdb

duckdb.sql("""
    SELECT codigo_icao_empresa,
           sum(valor_tarifa * quantidade_assentos) / sum(quantidade_assentos) AS tarifa_media,
           sum(quantidade_assentos) AS assentos
    FROM read_parquet('lake/anac/tarifas-aereas-domesticas/**/*.parquet', hive_partitioning = true, union_by_name = true)
    WHERE ano = 2026 AND mes = 10
    GROUP BY ALL ORDER BY tarifa_media DESC
""").show()
```

## Referências

- Portal DataSAS da ANAC (download de arquivos, tema "Tarifas Transporte Aéreo Passageiros Domésticos"): https://sas.anac.gov.br/sas/downloads/view/frmDownload
- Resolução ANAC nº 437/2017 (divulgação das tarifas aéreas comercializadas).
