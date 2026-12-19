---
dataset:
  id: aero-heliponto-privado
  fonte: anac
  titulo: "Aeródromos privados: helipontos"
  resumo: "Helipontos privados cadastrados, com localização, rampa, formato e dimensões da área de pouso, pavimento, luzes e portaria."
  orgao: Agência Nacional de Aviação Civil (ANAC)
  pagina_oficial: https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/aerodromos/lista-de-aerodromos-privados-v2
  licenca: "Não informada pela fonte: as páginas de metadados da ANAC não trazem licença (conferido em 2026-11-15)."
  periodicidade: "aproximadamente a cada 40 dias"
  cobertura: {inicio: "2026-11", fim: "em-curso"}
  unidade: "um heliponto privado"
  granularidade: {espacial: "Brasil (aeródromo)", temporal: "cadastro vigente (sem série)"}
  formato_bruto: "CSV (e JSON e XLS) `Helipontos`, separador ponto e vírgula, com a primeira linha \"Criado em: AAAA-MM-DD\""
  lake: {estado: convertido, particoes: [], chave: [codigo_ciad], colunas: 27}
  dados_pessoais: nenhum
  eras: []
  revisado_em: '2026-12-17'
  versao_fetcher: 0.12.1
---

# Aeródromos privados: helipontos

## Resumo

Helipontos privados cadastrados, com localização, rampa, formato e dimensões da área de pouso, pavimento, luzes e portaria. Por ser um conjunto sem série, a cobertura registra a data da coleta.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `anac/aero-heliponto-privado` |
| Órgão | Agência Nacional de Aviação Civil (ANAC) |
| Página oficial | https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/aerodromos/lista-de-aerodromos-privados-v2 |
| Licença | Não informada pela fonte: as páginas de metadados da ANAC não trazem licença (conferido em 2026-11-15). |
| Periodicidade | aproximadamente a cada 40 dias |
| Cobertura | 2026-11 a em-curso |
| Unidade (uma linha) | um heliponto privado |
| Granularidade | espacial: Brasil (aeródromo); temporal: cadastro vigente (sem série) |
| Formato bruto | CSV (e JSON e XLS) `Helipontos`, separador ponto e vírgula, com a primeira linha "Criado em: AAAA-MM-DD" |
| Estado no lake | convertido |
| Partições | — |
| Chave | `codigo_ciad` |
| Colunas | 27 |
| Unidades de medida | — |
| Dados pessoais | nenhum |
| Eras | nenhuma |
| Revisado em | 2026-12-17 |
| Versão do fetcher | 0.12.1 |

## Origem e coleta

- O fetcher baixa o arquivo estático do diretório `Aerodromos/` do servidor de dados abertos da ANAC; o servidor sobrescreve o arquivo a cada atualização, sem versões anteriores.
- Conferido em 2026-12-09: 1.629 registros e 27 colunas no CSV.

## Conteúdo

Cada linha é um heliponto privado do cadastro vigente. Na conversão de 2026-12-09 eram 1.629 linhas, com as 27 colunas do arquivo. Os grupos de colunas são:

- identificação e localização: `codigo_icao`, `codigo_ciad`, `nome_aerodromo`, `nome_municipio`, `nome_uf` (nome por extenso) e `tipo_area_pouso`, todos texto;
- coordenadas: `latitude` e `longitude` (float64, graus decimais) e `latitude_dms` e `longitude_dms` (float64, graus decimais, convertidas das coordenadas em graus, minutos e segundos da fonte);
- altitude e resistência: `altitude_m` (metros) e `resistencia_t` (toneladas), ambas float64;
- operação e área de pouso: `regra_voo_diurna`, `regra_voo_noturna`, `rampa_aproximacao`, `formato_area_pouso`, `dimensoes` (texto, com sufixo ` m`) e `superficie`;
- sinalização: `possui_luzes_aproximacao`, `possui_luzes_tlof`, `possui_indicador_visual_rampa`, `possui_luzes_fato`, `possui_luzes_obstaculo` e `possui_luzes_ponto_visada` (lógico);
- registro: `numero_portaria_registro`, `url_portaria` e `descricao_tipo_uso` (texto). O arquivo é a fotografia vigente do cadastro, sem série.

## Variáveis

As descrições vêm da página de metadados do conjunto no portal da ANAC (17 de 27 colunas); as demais ficam como "Sem descrição oficial". A tabela lista as 27 colunas do cabeçalho do CSV, que são as do Parquet.

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `codigo_icao` | `Código OACI` | texto | Código OACI (ICAO) de quatro letras do aeródromo, usado internacionalmente. | — | — |
| `codigo_ciad` | `CIAD` | texto | CIAD, o Código de Identificação do Aeródromo da ANAC: a sigla da UF e um número sequencial de quatro dígitos (`SP0001`). | — | — |
| `nome_aerodromo` | `Nome` | texto | Denominação do heliponto. | — | — |
| `nome_municipio` | `Município` | texto | Município do heliponto, pelas coordenadas do ponto de referência. | — | — |
| `nome_uf` | `UF` | texto | Nome (por extenso) da unidade da federação do heliponto. | — | — |
| `tipo_area_pouso` | `Tipo` | texto | Tipo da área de pouso e decolagem: `No solo` ou `Elevado` (estrutura que permite passagem de pessoas por baixo). | — | — |
| `latitude` | `LATGEOPOINT` | número | Latitude do ponto de referência do heliponto, em graus decimais. | graus | — |
| `longitude` | `LONGEOPOINT` | número | Longitude do ponto de referência do heliponto, em graus decimais. | graus | — |
| `latitude_dms` | `Latitude (graus, minutos e segundos)` | número | Latitude do ponto de referência do heliponto, em graus decimais (WGS84; sul negativo), convertida da coordenada em graus, minutos e segundos que a ANAC publica (`23°29'06,0"S`). É a mesma posição de `latitude` (que a fonte traz já em graus decimais), na representação em graus, minutos e segundos; pode divergir dela na casa dos centésimos de segundo. | graus | — |
| `longitude_dms` | `Longitude (graus, minutos e segundos)` | número | Longitude do ponto de referência do heliponto, em graus decimais (WGS84; oeste negativo), convertida da coordenada em graus, minutos e segundos que a ANAC publica (`23°29'06,0"W`). É a mesma posição de `longitude` (que a fonte traz já em graus decimais), na representação em graus, minutos e segundos; pode divergir dela na casa dos centésimos de segundo. | graus | — |
| `altitude_m` | `Altitude` | número | Altitude do ponto de referência mais elevado da área de pouso, em metros. | m | — |
| `regra_voo_diurna` | `Operação Diurna` | texto | Regra de voo da operação diurna (`VFR`, `IFR / VFR`) ou `Sem Operação`. | — | — |
| `regra_voo_noturna` | `Operação Noturna` | texto | Regra de voo da operação noturna (`VFR`, `IFR`) ou `Sem Operação`. | — | — |
| `rampa_aproximacao` | `Rampa de Aproximação` | texto | Orientação da rampa de aproximação para pouso e decolagem: número de dois dígitos (décimo do azimute magnético); alguns registros trazem mais de uma rampa ou texto livre. | — | — |
| `formato_area_pouso` | `Formato da Área de Pouso` | texto | Forma da área de aproximação final e decolagem (`Quadrado`, `Circular`, `Retangular`). | — | — |
| `dimensoes` | `Dimensões` | texto | Dimensões da área de aproximação final e decolagem, em metros, com o sufixo ` m` (`21 m`, `19,5 m`). Fica como texto porque alguns registros trazem duas medidas na mesma célula (`26 m x 19,5 m`), que não cabem num número só. | — | — |
| `resistencia_t` | `Resistência do Pavimento` | número | Resistência do pavimento da área de pouso, pelo peso máximo permitido do helicóptero, em toneladas. | t | — |
| `superficie` | `Superfície` | texto | Material da superfície do pavimento da área de pouso (`Concreto`, `Grama`, `Metálico`...). | — | — |
| `numero_portaria_registro` | `Portaria de Registro` | texto | Número da última portaria de cadastro do heliponto dentro da validade. | — | — |
| `url_portaria` | `Link Portaria` | texto | Endereço (URL) do documento no sistema Pergamum da ANAC. | — | — |
| `possui_luzes_aproximacao` | `Luzes de Aproximação` | lógico | Indica se o heliponto tem luzes de aproximação. | — | — |
| `possui_luzes_tlof` | `Luzes de Área de Toque e Elevação Inicial (TLOF)` / `Luzes_de_Area_de_Toque_Elevacao_Inicial_TLOF` | lógico | Indica se o heliponto tem luzes da área de toque e elevação inicial (TLOF). | — | — |
| `possui_indicador_visual_rampa` | `Indicador Visual de Rampa de Aproximação` | lógico | Indica se o heliponto tem indicador visual da rampa de aproximação. | — | — |
| `possui_luzes_fato` | `Luzes Indicadoras de Área de Aproximação Final de Decolagem (FATO)` | lógico | Indica se o heliponto tem luzes indicadoras da área de aproximação final e decolagem (FATO). | — | — |
| `possui_luzes_obstaculo` | `Luzes de Obstáculo` | lógico | Indica se o heliponto tem luzes de obstáculo. | — | — |
| `possui_luzes_ponto_visada` | `Luzes de Ponto de Visada de Heliponto` | lógico | Indica se o heliponto tem luzes de ponto de visada. | — | — |
| `descricao_tipo_uso` | `TIPO_USO` | texto | Tipo de uso do heliponto (`Privado`). | — | — |

## No lake

- Dataset `anac/aero-heliponto-privado`, sem partições. Estado: **convertido**, com as 27 colunas do arquivo e `codigo_ciad` como chave (um por linha).
- O conversor lê o CSV publicado e aplica o contrato de colunas: renomeia os cabeçalhos da fonte, converte cada coluna para o tipo declarado e falha se aparecer uma coluna que o contrato não prevê. A primeira linha do CSV (`Criado em: AAAA-MM-DD`) é descartada antes do cabeçalho.
- Os tipos vêm do contrato: `latitude`, `longitude`, `altitude_m` e `resistencia_t` viram float64; os seis indicadores de sinalização (`Sim`/`Não`) viram `bool`; códigos, descrições, `dimensoes` e `rampa_aproximacao` ficam `string`.

O Parquet é tipado desde o contrato de colunas (`schema_version` 2) e os nomes das colunas mudaram em relação ao lake anterior (por exemplo, `LATGEOPOINT` virou `latitude`, `Latitude` virou `latitude_dms`, `Altitude` virou `altitude_m`, `Luzes de Aproximação` virou `possui_luzes_aproximacao` e `UF` virou `nome_uf`). O mapa completo de renomeações está no CHANGELOG do fetcher. Quem lê o lake antigo precisa reconstruir a fonte do zero: reconverter por cima dos arquivos antigos não basta.

## Cuidados de uso

- **Tipos reais.** Coordenadas decimais, altitude e resistência são float64 e as luzes são `bool`; não é preciso converter texto.
- **Coordenadas em dois formatos.** `latitude` e `longitude` são float64, em graus decimais como a fonte as traz (`LATGEOPOINT` e `LONGEOPOINT`). `latitude_dms` e `longitude_dms` são a mesma posição lida do texto em graus, minutos e segundos que a ANAC também publica (`23°29'06,0"S`) e gravada em graus decimais (WGS84; sul e oeste negativos); todas as linhas do arquivo vigente convertem. Os dois pares diferem por até cerca de um segundo de arco (0,0003 grau), porque a decimal da fonte vem com poucas casas. Para mapas e distâncias use `latitude` e `longitude`.
- **Dimensões em texto.** `dimensoes` fica em texto, com o sufixo ` m` (`21 m`, `19,5 m`): alguns registros trazem duas medidas na mesma célula (`26 m x 19,5 m`), que não cabem num número só. `rampa_aproximacao` também é texto: alguns registros trazem mais de uma rampa ou texto livre.
- **Cadastro vigente.** O arquivo é a fotografia atual do cadastro; o lake guarda só a conversão mais recente.
- **Linha de data.** A primeira linha do CSV (`Criado em: AAAA-MM-DD`) é descartada na leitura; o cabeçalho real é a segunda.
- **Versões anteriores.** Antes da versão 0.11.0 o conversor não reconhecia essa linha e gravava o arquivo com uma única coluna; a partir dela, a conversão traz as 27 colunas e regrava o arquivo antigo.

## Exemplos

Helipontos por UF, com a quantidade que tem luzes de área de toque (TLOF), aproveitando a coluna lógica:

```python
import duckdb

duckdb.sql("""
    SELECT nome_uf,
           count(*) AS helipontos,
           count(*) FILTER (WHERE possui_luzes_tlof) AS com_luzes_tlof
    FROM read_parquet('lake/anac/aero-heliponto-privado/*.parquet')
    GROUP BY ALL ORDER BY helipontos DESC
""").show()
```

## Referências

- Página do conjunto de dados: https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/aerodromos/lista-de-aerodromos-privados-v2
- Servidor de dados abertos da ANAC: https://sistemas.anac.gov.br/dadosabertos/
