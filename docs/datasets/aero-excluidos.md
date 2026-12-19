---
dataset:
  id: aero-excluidos
  fonte: anac
  titulo: "Aeródromos públicos: excluídos"
  resumo: "Aeródromos públicos excluídos do cadastro, com a portaria de exclusão."
  orgao: Agência Nacional de Aviação Civil (ANAC)
  pagina_oficial: https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/aerodromos
  licenca: "Não informada pela fonte: as páginas de metadados da ANAC não trazem licença (conferido em 2026-11-15)."
  periodicidade: "não informada"
  cobertura: {inicio: "2026-11", fim: "em-curso"}
  unidade: "um registro do cadastro de aeródromos vigente"
  granularidade: {espacial: "Brasil (aeródromo)", temporal: "cadastro vigente (sem série)"}
  formato_bruto: "CSV (e JSON) `Aerodromos_Publicos_Excluidos`, separador ponto e vírgula; o conversor lê o JSON, porque o CSV traz aspas soltas nas coordenadas"
  lake: {estado: convertido, particoes: [], chave: [codigo_ciad], colunas: 7}
  dados_pessoais: nenhum
  eras: []
  revisado_em: '2026-12-17'
  versao_fetcher: 0.12.6
---

# Aeródromos públicos: excluídos

## Resumo

Aeródromos públicos excluídos do cadastro, com a portaria de exclusão. Por ser um conjunto sem série, a cobertura registra a data da coleta.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `anac/aero-excluidos` |
| Órgão | Agência Nacional de Aviação Civil (ANAC) |
| Página oficial | https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/aerodromos |
| Licença | Não informada pela fonte: as páginas de metadados da ANAC não trazem licença (conferido em 2026-11-15). |
| Periodicidade | não informada |
| Cobertura | 2026-11 a em-curso |
| Unidade (uma linha) | um registro do cadastro de aeródromos vigente |
| Granularidade | espacial: Brasil (aeródromo); temporal: cadastro vigente (sem série) |
| Formato bruto | CSV (e JSON) `Aerodromos_Publicos_Excluidos`, separador ponto e vírgula; o conversor lê o JSON, porque o CSV traz aspas soltas nas coordenadas |
| Estado no lake | convertido |
| Partições | — |
| Chave | `codigo_ciad` |
| Colunas | 7 |
| Unidades de medida | — |
| Dados pessoais | nenhum |
| Eras | nenhuma |
| Revisado em | 2026-12-17 |
| Versão do fetcher | 0.12.6 |

## Origem e coleta

- O fetcher baixa o arquivo estático do diretório `Aerodromos/` do servidor de dados abertos da ANAC; o servidor sobrescreve o arquivo a cada atualização, sem versões anteriores.
- Conferido em 2026-11-15: 64 linhas e 7 colunas. A ANAC não publica página de metadados para este arquivo. O contrato de colunas reconhece também os cabeçalhos de arquivos de outras eras (`IDENT` e `PORTARIA_EXCLUSAO`), que viram as mesmas colunas.

## Conteúdo

Cada linha é um aeródromo público excluído do cadastro, com a portaria de exclusão. A amostra de 2026-11-15 tinha 64 linhas. As 7 colunas são: `codigo_ciad`, `nome_aerodromo`, `sigla_uf`, `nome_municipio` e `numero_portaria_exclusao` (texto) e `latitude` e `longitude` (float64, graus decimais, convertidas das coordenadas em graus, minutos e segundos da fonte).

## Variáveis

A ANAC não publica página de metadados nem dicionário para este arquivo; as colunas ficam como "Sem descrição oficial".

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `codigo_ciad` | `CIAD` / `IDENT` | texto | CIAD, o Código de Identificação do Aeródromo da ANAC: a sigla da UF e um número sequencial de quatro dígitos (`SP0001`). | — | — |
| `nome_aerodromo` | `NOME` | texto | Denominação do aeródromo excluído do cadastro. | — | — |
| `sigla_uf` | `UF` | texto | Sigla da unidade da federação do aeródromo. | — | — |
| `nome_municipio` | `MUNICIPIO` | texto | Município do aeródromo, em maiúsculas como a ANAC publica. | — | — |
| `latitude` | `LATITUDE` | número | Latitude do ponto de referência do aeródromo, em graus decimais (WGS84; sul negativo), convertida da coordenada em graus, minutos e segundos que a ANAC publica (`23°29'06,0"S`). A fonte não traz a coordenada decimal. | graus | — |
| `longitude` | `LONGITUDE` | número | Longitude do ponto de referência do aeródromo, em graus decimais (WGS84; oeste negativo), convertida da coordenada em graus, minutos e segundos que a ANAC publica (`23°29'06,0"W`). A fonte não traz a coordenada decimal. | graus | — |
| `numero_portaria_exclusao` | `PORTARIA DE EXCLUSAO` / `PORTARIA_EXCLUSAO` | texto | Número da portaria da ANAC que excluiu o aeródromo do cadastro (`PA2019-2865`). | — | — |
## No lake

- Dataset `anac/aero-excluidos`, sem partições; um Parquet por arquivo de origem.
- O conversor lê o JSON em linhas publicado junto, e não o CSV, porque o CSV da fonte traz aspas soltas nas coordenadas e desloca as colunas (correção desta versão). Sobre o JSON ele aplica o contrato de colunas: renomeia os campos, converte cada coluna para o tipo declarado e falha se aparecer uma coluna que o contrato não prevê.
- As coordenadas são `float64`; as demais colunas ficam `string`: o arquivo não traz outro número, data nem indicador.

O Parquet é tipado desde o contrato de colunas (`schema_version` 2) e os nomes das colunas mudaram em relação ao lake anterior (por exemplo, `CIAD` virou `codigo_ciad`, `NOME` virou `nome_aerodromo`, `UF` virou `sigla_uf`, `LATITUDE` virou `latitude` e `PORTARIA DE EXCLUSAO` virou `numero_portaria_exclusao`). O mapa completo de renomeações está no CHANGELOG do fetcher. Quem lê o lake antigo precisa reconstruir a fonte do zero: reconverter por cima dos arquivos antigos não basta.

## Cuidados de uso

- **Coordenadas em graus decimais.** A ANAC publica a coordenada em graus, minutos e segundos (`10°27'53S`, com o hemisfério depois dos segundos); o conversor a lê e grava `latitude` e `longitude` em graus decimais (WGS84; sul e oeste negativos). Todas as 63 linhas do arquivo vigente convertem. O arquivo não traz a coordenada decimal.
- **Leitura pelo JSON.** O CSV da fonte traz aspas soltas nas coordenadas, e um leitor de CSV desloca as colunas dessas linhas. Por isso o lake é construído a partir do JSON; se você ler o CSV bruto por conta própria, confira as linhas com coordenadas.
- **Nomes de eras antigas.** Arquivos mais antigos usavam os cabeçalhos `IDENT` e `PORTARIA_EXCLUSAO`; o contrato os reconhece e grava `codigo_ciad` e `numero_portaria_exclusao`.
- **Cadastro vigente.** O arquivo é a fotografia atual do cadastro; o lake guarda só a conversão mais recente.

## Exemplos

Contagem de aeródromos excluídos por UF, com a quantidade de CIAD distintos:

```python
import duckdb

duckdb.sql("""
    SELECT sigla_uf, count(*) AS linhas, count(DISTINCT codigo_ciad) AS distintos
    FROM read_parquet('lake/anac/aero-excluidos/*.parquet')
    GROUP BY ALL ORDER BY linhas DESC
""").show()
```

## Referências

- Página do conjunto de dados: https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/aerodromos
- Servidor de dados abertos da ANAC: https://sistemas.anac.gov.br/dadosabertos/
