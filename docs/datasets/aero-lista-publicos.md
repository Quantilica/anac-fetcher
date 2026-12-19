---
dataset:
  id: aero-lista-publicos
  fonte: anac
  titulo: "Aeródromos públicos: lista"
  resumo: "Lista de aeródromos públicos registrados na ANAC, com código OACI, CIAD, localização, operação diurna e noturna, pistas e portaria de registro."
  orgao: Agência Nacional de Aviação Civil (ANAC)
  pagina_oficial: https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/aerodromos/lista-de-aerodromos-publicos
  licenca: "Não informada pela fonte: as páginas de metadados da ANAC não trazem licença (conferido em 2026-11-15)."
  periodicidade: "aproximadamente a cada 40 dias"
  cobertura: {inicio: "2026-11", fim: "em-curso"}
  unidade: "um registro do cadastro de aeródromos vigente"
  granularidade: {espacial: "Brasil (aeródromo)", temporal: "cadastro vigente (sem série)"}
  formato_bruto: "CSV (e JSON e XLS) `AerodromosPublicos`, separador ponto e vírgula"
  lake: {estado: convertido, particoes: [], chave: [codigo_ciad], colunas: 18}
  dados_pessoais: nenhum
  eras: []
  revisado_em: '2026-12-17'
  versao_fetcher: 0.12.6
---

# Aeródromos públicos: lista

## Resumo

Lista de aeródromos públicos registrados na ANAC, com código OACI, CIAD, localização, operação diurna e noturna, pistas e portaria de registro. Por ser um conjunto sem série, a cobertura registra a data da coleta.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `anac/aero-lista-publicos` |
| Órgão | Agência Nacional de Aviação Civil (ANAC) |
| Página oficial | https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/aerodromos/lista-de-aerodromos-publicos |
| Licença | Não informada pela fonte: as páginas de metadados da ANAC não trazem licença (conferido em 2026-11-15). |
| Periodicidade | aproximadamente a cada 40 dias |
| Cobertura | 2026-11 a em-curso |
| Unidade (uma linha) | um registro do cadastro de aeródromos vigente |
| Granularidade | espacial: Brasil (aeródromo); temporal: cadastro vigente (sem série) |
| Formato bruto | CSV (e JSON e XLS) `AerodromosPublicos`, separador ponto e vírgula |
| Estado no lake | convertido |
| Partições | — |
| Chave | `codigo_ciad` |
| Colunas | 18 |
| Unidades de medida | — |
| Dados pessoais | nenhum |
| Eras | nenhuma |
| Revisado em | 2026-12-17 |
| Versão do fetcher | 0.12.6 |

## Origem e coleta

- O fetcher baixa o arquivo estático do diretório `Aerodromos/` do servidor de dados abertos da ANAC; o servidor sobrescreve o arquivo a cada atualização, sem versões anteriores.
- Conferido em 2026-11-15: 496 linhas e 18 colunas.

## Conteúdo

Cada linha é um aeródromo público. A amostra de 2026-11-15 tinha 496 linhas. As 18 colunas são: `codigo_icao`, `codigo_ciad`, `nome_aerodromo`, `nome_municipio`, `nome_uf`, `nome_municipio_servido`, `nome_uf_servido`, `regra_voo_diurna`, `regra_voo_noturna`, `situacao`, `numero_portaria_registro` e `url_portaria` (texto); `latitude`, `longitude` e `altitude_m` (float64); `latitude_dms` e `longitude_dms` (float64, graus decimais, convertidas das coordenadas em graus, minutos e segundos da fonte); e `data_validade_registro` (data).

## Variáveis

As descrições vêm da página de metadados do conjunto no portal da ANAC (16 de 18 colunas); as demais ficam como "Sem descrição oficial".

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `codigo_icao` | `Código OACI` | texto | Código OACI (ICAO) de quatro letras do aeródromo, usado internacionalmente. | — | — |
| `codigo_ciad` | `CIAD` | texto | CIAD, o Código de Identificação do Aeródromo da ANAC: a sigla da UF e um número sequencial de quatro dígitos (`SP0001`). | — | — |
| `nome_aerodromo` | `Nome` | texto | Denominação do aeródromo público. | — | — |
| `nome_municipio` | `Município` | texto | Município do aeródromo, pelas coordenadas do ponto de referência. | — | — |
| `nome_uf` | `UF` | texto | Nome (por extenso) da unidade da federação do aeródromo. | — | — |
| `nome_municipio_servido` | `Município Servido` | texto | Município atendido pelo aeródromo. | — | — |
| `nome_uf_servido` | `UF Servido` | texto | Nome (por extenso) da unidade da federação do município atendido. | — | — |
| `latitude` | `LATGEOPOINT` | número | Latitude do ponto de referência do aeródromo, em graus decimais. | graus | — |
| `longitude` | `LONGEOPOINT` | número | Longitude do ponto de referência do aeródromo, em graus decimais. | graus | — |
| `latitude_dms` | `Latitude (graus, minutos e segundos)` | número | Latitude do ponto de referência do aeródromo, em graus decimais (WGS84; sul negativo), convertida da coordenada em graus, minutos e segundos que a ANAC publica (`23°29'06,0"S`). É a mesma posição de `latitude` (que a fonte traz já em graus decimais), na representação em graus, minutos e segundos; pode divergir dela na casa dos centésimos de segundo. | graus | — |
| `longitude_dms` | `Longitude (graus, minutos e segundos)` | número | Longitude do ponto de referência do aeródromo, em graus decimais (WGS84; oeste negativo), convertida da coordenada em graus, minutos e segundos que a ANAC publica (`23°29'06,0"W`). É a mesma posição de `longitude` (que a fonte traz já em graus decimais), na representação em graus, minutos e segundos; pode divergir dela na casa dos centésimos de segundo. | graus | — |
| `altitude_m` | `Altitude` | número | Altitude do ponto de referência mais elevado da área de pouso, em metros. | m | — |
| `regra_voo_diurna` | `Operação Diurna` | texto | Regra de voo da operação diurna (`VFR`, `VFR / IFR Não Precisão`, `VFR / IFR - CAT I`...). | — | — |
| `regra_voo_noturna` | `Operação Noturna` | texto | Regra de voo da operação noturna, ou `Sem Operação`. | — | — |
| `situacao` | `Situação` | texto | Situação do aeródromo no cadastro (`Cadastrado`, `Interditado`). | — | — |
| `data_validade_registro` | `Validade do Registro` | data | Data de validade do registro do aeródromo. | — | — |
| `numero_portaria_registro` | `Portaria de Registro` | texto | Número da última portaria de registro do aeródromo (`PA2021-6071`). | — | — |
| `url_portaria` | `Link Portaria` | texto | Endereço (URL) do documento no sistema Pergamum da ANAC. | — | — |
## No lake

- Dataset `anac/aero-lista-publicos`, sem partições; um Parquet por arquivo de origem.
- O conversor lê o CSV publicado e aplica o contrato de colunas: renomeia os cabeçalhos da fonte, converte cada coluna para o tipo declarado e falha se aparecer uma coluna que o contrato não prevê.
- Os tipos vêm do contrato: `latitude`, `longitude` e `altitude_m` viram float64; `data_validade_registro` vira `date` (dia/mês/ano); códigos, nomes e portaria ficam `string`.

O Parquet é tipado desde o contrato de colunas (`schema_version` 2) e os nomes das colunas mudaram em relação ao lake anterior (por exemplo, `LATGEOPOINT` virou `latitude`, `Latitude` virou `latitude_dms`, `Altitude` virou `altitude_m`, `UF` virou `nome_uf` e `Validade do Registro` virou `data_validade_registro`). O mapa completo de renomeações está no CHANGELOG do fetcher. Quem lê o lake antigo precisa reconstruir a fonte do zero: reconverter por cima dos arquivos antigos não basta.

## Cuidados de uso

- **Tipos reais.** Coordenadas decimais e altitude são float64 e a validade é `date`; é possível filtrar e ordenar sem converter.
- **Coordenadas em dois formatos.** `latitude` e `longitude` são float64, em graus decimais como a fonte as traz (`LATGEOPOINT` e `LONGEOPOINT`). `latitude_dms` e `longitude_dms` são a mesma posição lida do texto em graus, minutos e segundos que a ANAC também publica (`23°29'06,0"S`) e gravada em graus decimais (WGS84; sul e oeste negativos); as 496 linhas do arquivo vigente convertem e batem com a decimal da fonte a menos de 0,000001 grau. Para mapas e distâncias use `latitude` e `longitude`.
- **Validade ausente.** `data_validade_registro` fica nula em parte dos registros; um filtro como `< current_date` ignora os nulos.
- **UF por extenso.** `nome_uf` e `nome_uf_servido` trazem o nome da unidade da federação por extenso, e não a sigla.
- **Cadastro vigente.** O arquivo é a fotografia atual do cadastro; o lake guarda só a conversão mais recente.

## Exemplos

Aeródromos públicos com o registro vencido, por UF:

```python
import duckdb

duckdb.sql("""
    SELECT nome_uf, count(*) AS vencidos
    FROM read_parquet('lake/anac/aero-lista-publicos/*.parquet')
    WHERE data_validade_registro < current_date
    GROUP BY ALL ORDER BY vencidos DESC
""").show()
```

## Referências

- Página do conjunto de dados: https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/aerodromos/lista-de-aerodromos-publicos
- Servidor de dados abertos da ANAC: https://sistemas.anac.gov.br/dadosabertos/
