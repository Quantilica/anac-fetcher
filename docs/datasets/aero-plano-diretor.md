---
dataset:
  id: aero-plano-diretor
  fonte: anac
  titulo: "Planos diretores aeroportuários"
  resumo: "Aeródromos com plano diretor aeroportuário aprovado ou validado pela ANAC, com a portaria e o link."
  orgao: Agência Nacional de Aviação Civil (ANAC)
  pagina_oficial: https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/aerodromos
  licenca: "Não informada pela fonte: as páginas de metadados da ANAC não trazem licença (conferido em 2026-11-15)."
  periodicidade: "não informada"
  cobertura: {inicio: "2026-11", fim: "em-curso"}
  unidade: "um aeródromo com plano diretor aprovado ou validado"
  granularidade: {espacial: "Brasil (aeródromo)", temporal: "cadastro vigente (sem série)"}
  formato_bruto: "dois CSVs (e JSONs), `Plano Diretor Aeroportuario Aprovados` e `Plano Diretor Aeroportuario Validados`, separador ponto e vírgula"
  lake: {estado: convertido, particoes: [], chave: [codigo_ciad], colunas: 7}
  dados_pessoais: nenhum
  eras: []
  revisado_em: '2026-12-17'
  versao_fetcher: 0.12.6
---

# Planos diretores aeroportuários

## Resumo

Aeródromos com plano diretor aeroportuário aprovado ou validado pela ANAC, com a portaria e o link. Por ser um conjunto sem série, a cobertura registra a data da coleta.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `anac/aero-plano-diretor` |
| Órgão | Agência Nacional de Aviação Civil (ANAC) |
| Página oficial | https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/aerodromos |
| Licença | Não informada pela fonte: as páginas de metadados da ANAC não trazem licença (conferido em 2026-11-15). |
| Periodicidade | não informada |
| Cobertura | 2026-11 a em-curso |
| Unidade (uma linha) | um aeródromo com plano diretor aprovado ou validado |
| Granularidade | espacial: Brasil (aeródromo); temporal: cadastro vigente (sem série) |
| Formato bruto | dois CSVs (e JSONs), `Plano Diretor Aeroportuario Aprovados` e `Plano Diretor Aeroportuario Validados`, separador ponto e vírgula |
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
- Conferido em 2026-11-15: aprovados com 92 linhas e 7 colunas, validados com 35 linhas e 5 colunas; os dois arquivos vão para o mesmo dataset.

## Conteúdo

Cada linha é um plano diretor aeroportuário aprovado ou validado. A amostra de 2026-11-15 tinha 127 linhas em dois arquivos (92 aprovados e 35 validados). As 7 colunas são todas texto: `codigo_ciad`, `codigo_icao`, `nome_aerodromo`, `nome_municipio`, `sigla_uf`, `url_plano_diretor` e `numero_portaria`. As duas últimas só existem no arquivo de aprovados.

## Variáveis

A ANAC não publica página de metadados nem dicionário para este arquivo; as colunas ficam como "Sem descrição oficial".

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `codigo_ciad` | `CIAD` | texto | CIAD, o Código de Identificação do Aeródromo da ANAC: a sigla da UF e um número sequencial de quatro dígitos (`SP0001`). | — | — |
| `codigo_icao` | `OACI` | texto | Código OACI (ICAO) de quatro letras do aeródromo, usado internacionalmente. | — | — |
| `nome_aerodromo` | `AERODROMO` | texto | Denominação do aeródromo. | — | — |
| `nome_municipio` | `MUNICIPIO` | texto | Município do aeródromo. | — | — |
| `sigla_uf` | `UF` | texto | Sigla da unidade da federação do aeródromo. | — | — |
| `url_plano_diretor` | `LINK` | texto | Endereço (URL) do documento do plano diretor aprovado; só os planos aprovados têm o campo (os validados não). | — | — |
| `numero_portaria` | `PORTARIA` | texto | Número da portaria que aprovou o plano diretor (`PA2021-6071`); só os planos aprovados têm o campo. | — | — |
## No lake

- Dataset `anac/aero-plano-diretor`, sem partições; um Parquet por arquivo de origem (um para os planos aprovados e outro para os validados).
- O conversor lê o CSV publicado e aplica o contrato de colunas: renomeia os cabeçalhos da fonte, converte cada coluna para o tipo declarado e falha se aparecer uma coluna que o contrato não prevê.
- Todas as colunas ficam `string`: o arquivo só traz códigos, nomes, endereços e o número da portaria.

O Parquet é tipado desde o contrato de colunas (`schema_version` 2) e os nomes das colunas mudaram em relação ao lake anterior (por exemplo, `OACI` virou `codigo_icao`, `AERODROMO` virou `nome_aerodromo`, `MUNICIPIO` virou `nome_municipio`, `LINK` virou `url_plano_diretor` e `PORTARIA` virou `numero_portaria`). O mapa completo de renomeações está no CHANGELOG do fetcher. Quem lê o lake antigo precisa reconstruir a fonte do zero: reconverter por cima dos arquivos antigos não basta.

## Cuidados de uso

- **Duas tabelas em um dataset.** `url_plano_diretor` e `numero_portaria` só existem no arquivo de aprovados; ao ler com `union_by_name`, as linhas dos validados trazem nulo nessas colunas. Um nulo em `url_plano_diretor` indica, portanto, plano validado.
- **Cadastro vigente.** O arquivo é a fotografia atual do cadastro; o lake guarda só a conversão mais recente.

## Exemplos

Planos por UF, separando os que têm documento publicado (aprovados) dos validados:

```python
import duckdb

duckdb.sql("""
    SELECT sigla_uf,
           count(*) AS planos,
           count(url_plano_diretor) AS aprovados
    FROM read_parquet('lake/anac/aero-plano-diretor/*.parquet', union_by_name = true)
    GROUP BY ALL ORDER BY planos DESC
""").show()
```

## Referências

- Página do conjunto de dados: https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/aerodromos
- Servidor de dados abertos da ANAC: https://sistemas.anac.gov.br/dadosabertos/
