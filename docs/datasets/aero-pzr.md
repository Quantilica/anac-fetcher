---
dataset:
  id: aero-pzr
  fonte: anac
  titulo: "Planos de Zoneamento de Ruído registrados"
  resumo: "Lista de aeródromos com plano de zoneamento de ruído registrado, nas duas modalidades: básico (PBZR) e específico (PEZR)."
  orgao: Agência Nacional de Aviação Civil (ANAC)
  pagina_oficial: https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/aerodromos/lista-pzr
  licenca: "Não informada pela fonte: as páginas de metadados da ANAC não trazem licença (conferido em 2026-11-15)."
  periodicidade: "não informada"
  cobertura: {inicio: "2026-11", fim: "em-curso"}
  unidade: "um aeródromo com PZR registrado, em uma das duas modalidades"
  granularidade: {espacial: "Brasil (aeródromo)", temporal: "cadastro vigente (sem série)"}
  formato_bruto: "dois CSVs (e JSONs), `PZR_PBZR_Registrados` e `PZR_PEZR_Registrados`, separador ponto e vírgula"
  lake: {estado: convertido, particoes: [], chave: [codigo_ciad], colunas: 7}
  dados_pessoais: nenhum
  eras: []
  revisado_em: '2026-12-17'
  versao_fetcher: 0.12.6
---

# Planos de Zoneamento de Ruído registrados

## Resumo

Lista de aeródromos com plano de zoneamento de ruído registrado, nas duas modalidades: básico (PBZR) e específico (PEZR). Por ser um conjunto sem série, a cobertura registra a data da coleta.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `anac/aero-pzr` |
| Órgão | Agência Nacional de Aviação Civil (ANAC) |
| Página oficial | https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/aerodromos/lista-pzr |
| Licença | Não informada pela fonte: as páginas de metadados da ANAC não trazem licença (conferido em 2026-11-15). |
| Periodicidade | não informada |
| Cobertura | 2026-11 a em-curso |
| Unidade (uma linha) | um aeródromo com PZR registrado, em uma das duas modalidades |
| Granularidade | espacial: Brasil (aeródromo); temporal: cadastro vigente (sem série) |
| Formato bruto | dois CSVs (e JSONs), `PZR_PBZR_Registrados` e `PZR_PEZR_Registrados`, separador ponto e vírgula |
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
- Conferido em 2026-11-15: PBZR com 404 linhas e 6 colunas, PEZR com 73 linhas e 6 colunas; os dois arquivos vão para o mesmo dataset (Parquet separado de cada um).

## Conteúdo

Cada linha é um aeródromo com plano de zoneamento de ruído: o Plano Básico (PBZR) ou o Plano Específico (PEZR). A amostra de 2026-11-15 tinha 477 linhas em dois arquivos (404 do PBZR e 73 do PEZR). As 7 colunas são: `codigo_icao`, `codigo_ciad`, `nome_aerodromo`, `nome_municipio`, `sigla_uf` e `url_pezr` (texto) e `classe_pbzr` (inteiro, de 1 a 4). `classe_pbzr` só existe no arquivo do PBZR e `url_pezr` só no do PEZR.

## Variáveis

A ANAC não publica página de metadados nem dicionário para este arquivo; as colunas ficam como "Sem descrição oficial".

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `codigo_icao` | `OACI` | texto | Código OACI (ICAO) de quatro letras do aeródromo, usado internacionalmente. | — | — |
| `codigo_ciad` | `CIAD` | texto | CIAD, o Código de Identificação do Aeródromo da ANAC: a sigla da UF e um número sequencial de quatro dígitos (`SP0001`). | — | — |
| `nome_aerodromo` | `AERÓDROMO` | texto | Denominação do aeródromo. | — | — |
| `nome_municipio` | `MUNICÍPIO` | texto | Município do aeródromo; sem valor quando a ANAC publica o texto `null`. | — | — |
| `sigla_uf` | `UF` | texto | Sigla da unidade da federação do aeródromo; sem valor quando a ANAC publica o texto `null`. | — | — |
| `classe_pbzr` | `CLASSE PBZR` | inteiro | Classe do aeródromo no Plano Básico de Zoneamento de Ruído (PBZR), de 1 a 4; só o arquivo do PBZR a traz. | — | — |
| `url_pezr` | `LINK` | texto | Endereço (URL) do Plano Específico de Zoneamento de Ruído (PEZR) do aeródromo; só o arquivo do PEZR o traz. | — | — |
## No lake

- Dataset `anac/aero-pzr`, sem partições; um Parquet por arquivo de origem (um para o PBZR e outro para o PEZR).
- O conversor lê o CSV publicado e aplica o contrato de colunas: renomeia os cabeçalhos da fonte, converte cada coluna para o tipo declarado e falha se aparecer uma coluna que o contrato não prevê.
- Os tipos vêm do contrato: `classe_pbzr` vira int32; o resto fica `string`, e o texto `null` da fonte (em município e UF) vira valor ausente.

O Parquet é tipado desde o contrato de colunas (`schema_version` 2) e os nomes das colunas mudaram em relação ao lake anterior (por exemplo, `OACI` virou `codigo_icao`, `AERÓDROMO` virou `nome_aerodromo`, `MUNICÍPIO` virou `nome_municipio`, `CLASSE PBZR` virou `classe_pbzr` e `LINK` virou `url_pezr`). O mapa completo de renomeações está no CHANGELOG do fetcher. Quem lê o lake antigo precisa reconstruir a fonte do zero: reconverter por cima dos arquivos antigos não basta.

## Cuidados de uso

- **Classe numérica.** `classe_pbzr` é inteiro; compare com `1` a `4`, sem aspas.
- **Duas tabelas em um dataset.** `classe_pbzr` só existe no arquivo PBZR e `url_pezr` só no PEZR; ao ler com `union_by_name`, as colunas ausentes ficam nulas.
- **Cadastro vigente.** O arquivo é a fotografia atual do cadastro; o lake guarda só a conversão mais recente.

## Exemplos

Aeródromos do PBZR por classe:

```python
import duckdb

duckdb.sql("""
    SELECT classe_pbzr, count(*) AS aerodromos
    FROM read_parquet('lake/anac/aero-pzr/*.parquet', union_by_name = true)
    WHERE classe_pbzr IS NOT NULL
    GROUP BY ALL ORDER BY classe_pbzr
""").show()
```

## Referências

- Página do conjunto de dados: https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/aerodromos/lista-pzr
- Servidor de dados abertos da ANAC: https://sistemas.anac.gov.br/dadosabertos/
