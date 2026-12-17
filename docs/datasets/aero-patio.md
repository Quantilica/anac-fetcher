---
dataset:
  id: aero-patio
  fonte: anac
  titulo: "Aeródromos públicos: pátios de estacionamento"
  resumo: "Pátios de estacionamento de aeronaves em aeródromos públicos, com identificação, pavimento e resistência."
  orgao: Agência Nacional de Aviação Civil (ANAC)
  pagina_oficial: https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/aerodromos/aerodromos-publicos-patios-de-estacionamento
  licenca: "Não informada pela fonte: as páginas de metadados da ANAC não trazem licença (conferido em 2026-11-15)."
  periodicidade: "semanal"
  cobertura: {inicio: "2026-11", fim: "em-curso"}
  unidade: "um pátio de aeronaves de um aeródromo"
  granularidade: {espacial: "Brasil (aeródromo)", temporal: "cadastro vigente (sem série)"}
  formato_bruto: "CSV (e JSON) `V_AERODROMO_PUBLICO_DADOS_PATIO`, separador ponto e vírgula"
  lake: {estado: convertido, particoes: [], chave: [], colunas: 5}
  dados_pessoais: nenhum
  eras: []
  revisado_em: '2026-12-17'
  versao_fetcher: 0.12.6
---

# Aeródromos públicos: pátios de estacionamento

## Resumo

Pátios de estacionamento de aeronaves em aeródromos públicos, com identificação, pavimento e resistência. Por ser um conjunto sem série, a cobertura registra a data da coleta.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `anac/aero-patio` |
| Órgão | Agência Nacional de Aviação Civil (ANAC) |
| Página oficial | https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/aerodromos/aerodromos-publicos-patios-de-estacionamento |
| Licença | Não informada pela fonte: as páginas de metadados da ANAC não trazem licença (conferido em 2026-11-15). |
| Periodicidade | semanal |
| Cobertura | 2026-11 a em-curso |
| Unidade (uma linha) | um pátio de aeronaves de um aeródromo |
| Granularidade | espacial: Brasil (aeródromo); temporal: cadastro vigente (sem série) |
| Formato bruto | CSV (e JSON) `V_AERODROMO_PUBLICO_DADOS_PATIO`, separador ponto e vírgula |
| Estado no lake | convertido |
| Partições | — |
| Chave | — |
| Colunas | 5 |
| Unidades de medida | — |
| Dados pessoais | nenhum |
| Eras | nenhuma |
| Revisado em | 2026-12-17 |
| Versão do fetcher | 0.12.6 |

## Origem e coleta

- O fetcher baixa o arquivo estático do diretório `Aerodromos/` do servidor de dados abertos da ANAC; o servidor sobrescreve o arquivo a cada atualização, sem versões anteriores.
- Conferido em 2026-11-15: 1.083 linhas e 5 colunas.

## Conteúdo

Cada linha é um pátio de aeronaves de um aeródromo público. A amostra de 2026-11-15 tinha 1.083 linhas. As 5 colunas são todas texto: `codigo_ciad`, `nome_aerodromo`, `identificacao_patio`, `superficie_pavimento` e `resistencia`.

## Variáveis

As descrições vêm da página de metadados do conjunto no portal da ANAC (4 de 5 colunas); as demais ficam como "Sem descrição oficial".

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `codigo_ciad` | `CIAD` | texto | CIAD, o Código de Identificação do Aeródromo da ANAC: a sigla da UF e um número sequencial de quatro dígitos (`SP0001`). | — | — |
| `nome_aerodromo` | `NMAERODROMO` | texto | Denominação do aeródromo. | — | — |
| `identificacao_patio` | `IDENTIFICACAO` | texto | Designação do pátio de aeronaves (`1`, `Pátio Norte`...). | — | — |
| `superficie_pavimento` | `SUPERFICIEPAVIMENTO` | texto | Tipo da superfície do pátio de aeronaves. | — | — |
| `resistencia` | `RESISTENCIAVALOR` | texto | Resistência do pavimento: peso máximo e pressão dos pneus (`5700 Kg /   0,50 MPa`) ou PCN (`8/F/C/Y/U`), como a ANAC publica; sem valor quando a fonte traz o texto `null`. | — | — |
## No lake

- Dataset `anac/aero-patio`, sem partições; um Parquet por arquivo de origem.
- O conversor lê o CSV publicado e aplica o contrato de colunas: renomeia os cabeçalhos da fonte, converte cada coluna para o tipo declarado e falha se aparecer uma coluna que o contrato não prevê.
- Todas as colunas ficam `string`: `resistencia` mistura peso máximo com pressão dos pneus e PCN, e o texto `null` da fonte vira valor ausente.

O Parquet é tipado desde o contrato de colunas (`schema_version` 2) e os nomes das colunas mudaram em relação ao lake anterior (por exemplo, `CIAD` virou `codigo_ciad`, `NMAERODROMO` virou `nome_aerodromo`, `IDENTIFICACAO` virou `identificacao_patio`, `SUPERFICIEPAVIMENTO` virou `superficie_pavimento` e `RESISTENCIAVALOR` virou `resistencia`). O mapa completo de renomeações está no CHANGELOG do fetcher. Quem lê o lake antigo precisa reconstruir a fonte do zero: reconverter por cima dos arquivos antigos não basta.

## Cuidados de uso

- **Resistência em texto.** `resistencia` traz o peso máximo e a pressão dos pneus (`5700 Kg /   0,50 MPa`) ou o PCN (`8/F/C/Y/U`), como a ANAC publica; por isso é texto. O texto `null` da fonte vira valor ausente.
- **Vários pátios por aeródromo.** Um aeródromo aparece uma vez por pátio; `codigo_ciad` não é chave.
- **Cadastro vigente.** O arquivo é a fotografia atual do cadastro; o lake guarda só a conversão mais recente.

## Exemplos

Pátios por aeródromo, dos aeródromos com mais pátios:

```python
import duckdb

duckdb.sql("""
    SELECT codigo_ciad, count(*) AS patios
    FROM read_parquet('lake/anac/aero-patio/*.parquet')
    GROUP BY ALL ORDER BY patios DESC LIMIT 10
""").show()
```

## Referências

- Página do conjunto de dados: https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/aerodromos/aerodromos-publicos-patios-de-estacionamento
- Servidor de dados abertos da ANAC: https://sistemas.anac.gov.br/dadosabertos/
