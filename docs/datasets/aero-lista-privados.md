---
dataset:
  id: aero-lista-privados
  fonte: anac
  titulo: "Aeródromos privados: lista"
  resumo: "Lista de aeródromos privados registrados na ANAC, com código OACI, CIAD, localização, operação e pistas."
  orgao: Agência Nacional de Aviação Civil (ANAC)
  pagina_oficial: https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/aerodromos/lista-de-aerodromos-privados-v2
  licenca: "Não informada pela fonte: as páginas de metadados da ANAC não trazem licença (conferido em 2026-11-15)."
  periodicidade: "aproximadamente a cada 40 dias"
  cobertura: {inicio: "2026-11", fim: "em-curso"}
  unidade: "um registro do cadastro de aeródromos vigente"
  granularidade: {espacial: "Brasil (aeródromo)", temporal: "cadastro vigente (sem série)"}
  formato_bruto: "CSV (e JSON e XLS) `AerodromosPrivados`, separador ponto e vírgula"
  lake: {estado: convertido, particoes: [], chave: [codigo_ciad], colunas: 24}
  dados_pessoais: nenhum
  eras: []
  revisado_em: '2026-12-17'
  versao_fetcher: 0.12.6
---

# Aeródromos privados: lista

## Resumo

Lista de aeródromos privados registrados na ANAC, com código OACI, CIAD, localização, operação e pistas. Por ser um conjunto sem série, a cobertura registra a data da coleta.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `anac/aero-lista-privados` |
| Órgão | Agência Nacional de Aviação Civil (ANAC) |
| Página oficial | https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/aerodromos/lista-de-aerodromos-privados-v2 |
| Licença | Não informada pela fonte: as páginas de metadados da ANAC não trazem licença (conferido em 2026-11-15). |
| Periodicidade | aproximadamente a cada 40 dias |
| Cobertura | 2026-11 a em-curso |
| Unidade (uma linha) | um registro do cadastro de aeródromos vigente |
| Granularidade | espacial: Brasil (aeródromo); temporal: cadastro vigente (sem série) |
| Formato bruto | CSV (e JSON e XLS) `AerodromosPrivados`, separador ponto e vírgula |
| Estado no lake | convertido |
| Partições | — |
| Chave | `codigo_ciad` |
| Colunas | 24 |
| Unidades de medida | — |
| Dados pessoais | nenhum |
| Eras | nenhuma |
| Revisado em | 2026-12-17 |
| Versão do fetcher | 0.12.6 |

## Origem e coleta

- O fetcher baixa o arquivo estático do diretório `Aerodromos/` do servidor de dados abertos da ANAC; o servidor sobrescreve o arquivo a cada atualização, sem versões anteriores.
- Conferido em 2026-11-15: 3.945 linhas e 24 colunas.

## Conteúdo

Cada linha é um aeródromo privado. A amostra de 2026-11-15 tinha 3.945 linhas. As 24 colunas se agrupam assim:

- identificação e localização: `codigo_icao`, `codigo_ciad`, `nome_aerodromo`, `nome_municipio` e `sigla_uf` (texto);
- coordenadas: `latitude` e `longitude` (float64, graus decimais) e `latitude_dms` e `longitude_dms` (float64, graus decimais, convertidas das coordenadas em graus, minutos e segundos da fonte);
- `altitude_m` (float64, metros) e as regras de voo `regra_voo_diurna` e `regra_voo_noturna` (texto);
- duas pistas, com sufixos `_pista_1` e `_pista_2`: `designacao_pista_N`, `resistencia_pista_N` e `superficie_pista_N` (texto), `comprimento_pista_N_m` e `largura_pista_N_m` (float64, metros);
- registro: `numero_portaria_registro` e `url_portaria` (texto).

## Variáveis

As descrições vêm da página de metadados do conjunto no portal da ANAC (22 de 24 colunas); as demais ficam como "Sem descrição oficial".

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `codigo_icao` | `Código OACI` | texto | Código OACI (ICAO) de quatro letras do aeródromo, usado internacionalmente. | — | — |
| `codigo_ciad` | `CIAD` | texto | CIAD, o Código de Identificação do Aeródromo da ANAC: a sigla da UF e um número sequencial de quatro dígitos (`SP0001`). | — | — |
| `nome_aerodromo` | `Nome` | texto | Denominação do aeródromo privado. | — | — |
| `nome_municipio` | `Município` | texto | Município do aeródromo, pelas coordenadas do ponto de referência. | — | — |
| `sigla_uf` | `UF` | texto | Sigla da unidade da federação do aeródromo. | — | — |
| `longitude_dms` | `Longitude (graus, minutos e segundos)` | número | Longitude do ponto de referência do aeródromo, em graus decimais (WGS84; oeste negativo), convertida da coordenada em graus, minutos e segundos que a ANAC publica (`23°29'06,0"W`). É a mesma posição de `longitude` (que a fonte traz já em graus decimais), na representação em graus, minutos e segundos; pode divergir dela na casa dos centésimos de segundo. | graus | — |
| `latitude_dms` | `Latitude (graus, minutos e segundos)` | número | Latitude do ponto de referência do aeródromo, em graus decimais (WGS84; sul negativo), convertida da coordenada em graus, minutos e segundos que a ANAC publica (`23°29'06,0"S`). É a mesma posição de `latitude` (que a fonte traz já em graus decimais), na representação em graus, minutos e segundos; pode divergir dela na casa dos centésimos de segundo. | graus | — |
| `altitude_m` | `Altitude` | número | Altitude do ponto de referência mais elevado da área de pouso, em metros. | m | — |
| `regra_voo_diurna` | `Operação Diurna` | texto | Regra de voo da operação diurna (`VFR`, `VFR / IFR`). | — | — |
| `regra_voo_noturna` | `Operação Noturna` | texto | Regra de voo da operação noturna (`VFR`, `VFR / IFR`) ou `Sem Operação`. | — | — |
| `designacao_pista_1` | `Designação 1` | texto | Designação das cabeceiras da pista 1 (`10/28`). | — | — |
| `comprimento_pista_1_m` | `Comprimento 1` | número | Comprimento da pista 1, em metros. | m | — |
| `largura_pista_1_m` | `Largura 1` | número | Largura da pista 1, em metros. | m | — |
| `resistencia_pista_1` | `Resistência 1` | texto | Resistência do pavimento da pista 1: o PCN (`8/F/C/Y/U`) ou a carga máxima com a pressão dos pneus (`5700 Kg /   0,50 MPa`), como a ANAC publica. | — | — |
| `superficie_pista_1` | `Superfície 1` | texto | Tipo de superfície da pista 1. | — | — |
| `designacao_pista_2` | `Designação 2` | texto | Designação das cabeceiras da pista 2 (`10/28`). | — | — |
| `comprimento_pista_2_m` | `Comprimento 2` | número | Comprimento da pista 2, em metros. | m | — |
| `largura_pista_2_m` | `Largura 2` | número | Largura da pista 2, em metros. | m | — |
| `resistencia_pista_2` | `Resistência 2` | texto | Resistência do pavimento da pista 2: o PCN (`8/F/C/Y/U`) ou a carga máxima com a pressão dos pneus (`5700 Kg /   0,50 MPa`), como a ANAC publica. | — | — |
| `superficie_pista_2` | `Superfície 2` | texto | Tipo de superfície da pista 2. | — | — |
| `numero_portaria_registro` | `Portaria de Registro` | texto | Número da última portaria de cadastro do aeródromo dentro da validade (`PA2021-6071`). | — | — |
| `url_portaria` | `Link Portaria` | texto | Endereço (URL) do documento no sistema Pergamum da ANAC. | — | — |
| `latitude` | `LATGEOPOINT` | número | Latitude do ponto de referência do aeródromo, em graus decimais. | graus | — |
| `longitude` | `LONGEOPOINT` | número | Longitude do ponto de referência do aeródromo, em graus decimais. | graus | — |
## No lake

- Dataset `anac/aero-lista-privados`, sem partições; um Parquet por arquivo de origem.
- O conversor lê o CSV publicado e aplica o contrato de colunas: renomeia os cabeçalhos da fonte, converte cada coluna para o tipo declarado e falha se aparecer uma coluna que o contrato não prevê.
- Os tipos vêm do contrato: coordenadas decimais, altitude e as dimensões das pistas viram float64 (a fonte usa vírgula nas medidas e ponto nas coordenadas decimais); códigos, identificação e portaria ficam `string`.

O Parquet é tipado desde o contrato de colunas (`schema_version` 2) e os nomes das colunas mudaram em relação ao lake anterior (por exemplo, `LATGEOPOINT` virou `latitude`, `Latitude` virou `latitude_dms`, `Altitude` virou `altitude_m`, `Comprimento 1` virou `comprimento_pista_1_m` e `Designação 2` virou `designacao_pista_2`). O mapa completo de renomeações está no CHANGELOG do fetcher. Quem lê o lake antigo precisa reconstruir a fonte do zero: reconverter por cima dos arquivos antigos não basta.

## Cuidados de uso

- **Tipos reais.** Coordenadas decimais, altitude, comprimentos e larguras são float64, com a unidade no nome (`_m`); não é preciso converter texto.
- **Coordenadas em dois formatos.** `latitude` e `longitude` são float64, em graus decimais como a fonte as traz (`LATGEOPOINT` e `LONGEOPOINT`). `latitude_dms` e `longitude_dms` são a mesma posição lida do texto em graus, minutos e segundos que a ANAC também publica (`23°29'06,0"S`) e gravada em graus decimais (WGS84; sul e oeste negativos); as 3.968 linhas do arquivo vigente convertem. Os dois pares diferem por até cerca de um segundo de arco (0,0003 grau), porque a decimal da fonte vem com poucas casas. A fonte discorda de si mesma em uma linha (`GO0381`): o texto traz `047°04'39,42"E` e a decimal, `47,2108333`; as duas ficam como a fonte as escreveu (o hemisfério `E` é do arquivo, não do conversor). Para mapas e distâncias use `latitude` e `longitude`.
- **Pista ausente.** Aeródromos de uma só pista têm nulo nas colunas da pista 2.
- **Resistência em texto.** `resistencia_pista_N` mistura PCN (`8/F/C/Y/U`) e carga máxima com pressão dos pneus, como a ANAC publica; por isso é texto.
- **Cadastro vigente.** O arquivo é a fotografia atual do cadastro; o lake guarda só a conversão mais recente.

## Exemplos

Aeródromos privados com pista 1 de pelo menos 1.000 m, por UF:

```python
import duckdb

duckdb.sql("""
    SELECT sigla_uf, count(*) AS aerodromos
    FROM read_parquet('lake/anac/aero-lista-privados/*.parquet')
    WHERE comprimento_pista_1_m >= 1000
    GROUP BY ALL ORDER BY aerodromos DESC
""").show()
```

## Referências

- Página do conjunto de dados: https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/aerodromos/lista-de-aerodromos-privados-v2
- Servidor de dados abertos da ANAC: https://sistemas.anac.gov.br/dadosabertos/
