---
dataset:
  id: aero-seguranca
  fonte: anac
  titulo: "Aeródromos públicos: Programa de Segurança Aeroportuária"
  resumo: "Aeródromos com Programa de Segurança Aeroportuária, com emenda do RBAC 107, revisão da IS 107 e portaria."
  orgao: Agência Nacional de Aviação Civil (ANAC)
  pagina_oficial: https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/aerodromos
  licenca: "Não informada pela fonte: as páginas de metadados da ANAC não trazem licença (conferido em 2026-11-15)."
  periodicidade: "não informada"
  cobertura: {inicio: "2026-11", fim: "em-curso"}
  unidade: "um registro do cadastro de aeródromos vigente"
  granularidade: {espacial: "Brasil (aeródromo)", temporal: "cadastro vigente (sem série)"}
  formato_bruto: "CSV (e JSON) `Psa`, separador ponto e vírgula"
  lake: {estado: convertido, particoes: [], chave: [codigo_ciad], colunas: 9}
  dados_pessoais: nenhum
  eras: []
  revisado_em: '2026-12-17'
  versao_fetcher: 0.12.6
---

# Aeródromos públicos: Programa de Segurança Aeroportuária

## Resumo

Aeródromos com Programa de Segurança Aeroportuária, com emenda do RBAC 107, revisão da IS 107 e portaria. Por ser um conjunto sem série, a cobertura registra a data da coleta.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `anac/aero-seguranca` |
| Órgão | Agência Nacional de Aviação Civil (ANAC) |
| Página oficial | https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/aerodromos |
| Licença | Não informada pela fonte: as páginas de metadados da ANAC não trazem licença (conferido em 2026-11-15). |
| Periodicidade | não informada |
| Cobertura | 2026-11 a em-curso |
| Unidade (uma linha) | um registro do cadastro de aeródromos vigente |
| Granularidade | espacial: Brasil (aeródromo); temporal: cadastro vigente (sem série) |
| Formato bruto | CSV (e JSON) `Psa`, separador ponto e vírgula |
| Estado no lake | convertido |
| Partições | — |
| Chave | `codigo_ciad` |
| Colunas | 9 |
| Unidades de medida | — |
| Dados pessoais | nenhum |
| Eras | nenhuma |
| Revisado em | 2026-12-17 |
| Versão do fetcher | 0.12.6 |

## Origem e coleta

- O fetcher baixa o arquivo estático do diretório `Aerodromos/` do servidor de dados abertos da ANAC; o servidor sobrescreve o arquivo a cada atualização, sem versões anteriores.
- Conferido em 2026-11-15: 103 linhas e 9 colunas. A ANAC não publica página de metadados para este arquivo. O contrato de colunas reconhece também os cabeçalhos de arquivos de outras eras (`RevisaodaIS107`, `portaria`, `dt_publi`), que viram as mesmas 9 colunas.

## Conteúdo

Cada linha é um aeródromo com programa de segurança aeroportuária aprovado por portaria. A amostra de 2026-11-15 tinha 103 linhas. As 9 colunas são: `codigo_icao`, `codigo_ciad`, `nome_aerodromo`, `numero_emenda_rbac_107`, `letra_revisao_is_107`, `descricao_capacidade_aeronave`, `descricao_servicos_aereos` e `numero_portaria` (texto) e `data_publicacao` (data da portaria).

## Variáveis

A ANAC não publica página de metadados nem dicionário para este arquivo; as colunas ficam como "Sem descrição oficial".

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `codigo_icao` | `OACI` | texto | Código OACI (ICAO) de quatro letras do aeródromo, usado internacionalmente. | — | — |
| `codigo_ciad` | `CIAD` | texto | CIAD, o Código de Identificação do Aeródromo da ANAC: a sigla da UF e um número sequencial de quatro dígitos (`SP0001`). | — | — |
| `nome_aerodromo` | `Nome` | texto | Denominação do aeródromo. | — | — |
| `numero_emenda_rbac_107` | `Emenda RBAC107` | texto | Número da emenda do RBAC 107 a que o programa de segurança do aeródromo se refere (`10`, `09`); os zeros à esquerda são parte do valor. | — | — |
| `letra_revisao_is_107` | `Revisao IS107` / `RevisaodaIS107` | texto | Letra da revisão da instrução suplementar IS 107 a que o programa se refere (`L`, `K`...). | — | — |
| `descricao_capacidade_aeronave` | `Capacidade aeronave` | texto | Capacidade das aeronaves do aeródromo (`Superior a 60 assentos`); sem valor quando a ANAC publica o texto `null`. | — | — |
| `descricao_servicos_aereos` | `Servicos Aereos` | texto | Serviços aéreos do aeródromo (`voos domésticos`, `voos domésticos e internacionais`). | — | — |
| `numero_portaria` | `Número da Portaria` / `portaria` | texto | Número da portaria que aprovou o programa de segurança do aeródromo. | — | — |
| `data_publicacao` | `Data de Publicação` / `dt_publi` | data | Data de publicação da portaria. | — | — |
## No lake

- Dataset `anac/aero-seguranca`, sem partições; um Parquet por arquivo de origem.
- O conversor lê o CSV publicado e aplica o contrato de colunas: renomeia os cabeçalhos da fonte, converte cada coluna para o tipo declarado e falha se aparecer uma coluna que o contrato não prevê.
- Os tipos vêm do contrato: `data_publicacao` vira `date` (dia/mês/ano); o resto fica `string`, e o texto `null` da fonte vira valor ausente.

O Parquet é tipado desde o contrato de colunas (`schema_version` 2) e os nomes das colunas mudaram em relação ao lake anterior (por exemplo, `OACI` virou `codigo_icao`, `Emenda RBAC107` virou `numero_emenda_rbac_107`, `Revisao IS107` virou `letra_revisao_is_107`, `Servicos Aereos` virou `descricao_servicos_aereos` e `Data de Publicação` virou `data_publicacao`). O mapa completo de renomeações está no CHANGELOG do fetcher. Quem lê o lake antigo precisa reconstruir a fonte do zero: reconverter por cima dos arquivos antigos não basta.

## Cuidados de uso

- **Data tipada.** `data_publicacao` é `date`; é possível filtrar por ano ou intervalo sem converter.
- **Zeros à esquerda.** `numero_emenda_rbac_107` fica como texto (`09`, `10`), porque os zeros à esquerda fazem parte do valor.
- **Nomes de eras antigas.** Arquivos mais antigos usavam cabeçalhos como `RevisaodaIS107`, `portaria` e `dt_publi`; o contrato os reconhece e grava as mesmas colunas.
- **Cadastro vigente.** O arquivo é a fotografia atual do cadastro; o lake guarda só a conversão mais recente.

## Exemplos

Portarias publicadas por ano:

```python
import duckdb

duckdb.sql("""
    SELECT year(data_publicacao) AS ano, count(*) AS portarias
    FROM read_parquet('lake/anac/aero-seguranca/*.parquet')
    GROUP BY ALL ORDER BY ano
""").show()
```

## Referências

- Página do conjunto de dados: https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/aerodromos
- Servidor de dados abertos da ANAC: https://sistemas.anac.gov.br/dadosabertos/
