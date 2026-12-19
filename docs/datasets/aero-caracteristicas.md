---
dataset:
  id: aero-caracteristicas
  fonte: anac
  titulo: "Aeródromos públicos: características gerais"
  resumo: "Características gerais de aeródromos públicos: identificação, localização, uso, duas pistas, classes RBAC, certificação e restrições."
  orgao: Agência Nacional de Aviação Civil (ANAC)
  pagina_oficial: https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/aerodromos/aerodromos-publicos-caracteristicas-gerais
  licenca: "Não informada pela fonte: as páginas de metadados da ANAC não trazem licença (conferido em 2026-11-15)."
  periodicidade: "quinzenal"
  cobertura: {inicio: "2026-11", fim: "em-curso"}
  unidade: "um registro do cadastro de aeródromos vigente"
  granularidade: {espacial: "Brasil (aeródromo)", temporal: "cadastro vigente (sem série)"}
  formato_bruto: "CSV `pda_aerodromos_publicos_caracteristicas_gerais`, separador ponto e vírgula"
  lake: {estado: convertido, particoes: [], chave: [], colunas: 50}
  dados_pessoais: nenhum
  eras: []
  revisado_em: '2026-12-17'
  versao_fetcher: 0.12.6
---

# Aeródromos públicos: características gerais

## Resumo

Características gerais de aeródromos públicos: identificação, localização, uso, duas pistas, classes RBAC, certificação e restrições. Por ser um conjunto sem série, a cobertura registra a data da coleta.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `anac/aero-caracteristicas` |
| Órgão | Agência Nacional de Aviação Civil (ANAC) |
| Página oficial | https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/aerodromos/aerodromos-publicos-caracteristicas-gerais |
| Licença | Não informada pela fonte: as páginas de metadados da ANAC não trazem licença (conferido em 2026-11-15). |
| Periodicidade | quinzenal |
| Cobertura | 2026-11 a em-curso |
| Unidade (uma linha) | um registro do cadastro de aeródromos vigente |
| Granularidade | espacial: Brasil (aeródromo); temporal: cadastro vigente (sem série) |
| Formato bruto | CSV `pda_aerodromos_publicos_caracteristicas_gerais`, separador ponto e vírgula |
| Estado no lake | convertido |
| Partições | — |
| Chave | — |
| Colunas | 50 |
| Unidades de medida | — |
| Dados pessoais | nenhum |
| Eras | nenhuma |
| Revisado em | 2026-12-17 |
| Versão do fetcher | 0.12.6 |

## Origem e coleta

- O fetcher baixa o arquivo estático do diretório `Aerodromos/` do servidor de dados abertos da ANAC; o servidor sobrescreve o arquivo a cada atualização, sem versões anteriores.
- Conferido em 2026-11-15: 6.881 linhas e 50 colunas (6.852 CIAD distintos e 22 vazios), do arquivo de 2023-09 que o servidor ainda publica.
- `descricao_tipo_cadastro` (antes `Tipo de Cadastro`) na amostra: `Aeródromo em Terras Brasileiras` (6.655), `Aeródromo em Águas Brasileiras` (204) e `Aeródromo Estrangeiro` (22).

## Conteúdo

Cada linha é um aeródromo do cadastro vigente da ANAC, com as duas pistas na mesma linha (sufixos `_1` e `_2`). A amostra de 2026-11-15 tinha 6.881 linhas. As 50 colunas se agrupam assim:

- identificação: `codigo_aerodromo`, `codigo_ciad` e `codigo_icao`, todos texto (o identificador numérico fica como texto, por ser um código);
- localização: `nome_municipio`, `sigla_uf`, `nome_pais`, `nome_municipio_servido` e `sigla_uf_servido`, mais `latitude` e `longitude` (float64, graus decimais, convertidas das coordenadas em graus, minutos e segundos da fonte) e `altitude_m` (float64, metros);
- operação: `regra_voo_diurna` e `regra_voo_noturna` (texto);
- pistas 1 e 2: código, designação, `comprimento_pista_N_m` e `largura_pista_N_m` (float64, metros), resistência, superfície, código da aeronave crítica e operação por cabeceira, mais as flags `possui_luzes_eixo_pista_N` e `possui_luzes_borda_pista_N` (lógico);
- classificação: `classe_rbac_153` (inteiro), `perfil_operacional_rbac_153` e `classe_rbac_107` (texto), `situacao`, `descricao_tipo_cadastro` e `amazonia_legal` (texto: `sim`, `não` ou `N/A`);
- certificação e cadastro: `possui_certificacao_operacional` (lógico), `data_validade_cadastro` (data) e os endereços das portarias (`url_portaria_certificacao`, `url_portaria_cadastro`).

## Variáveis

As descrições vêm da página de metadados do conjunto no portal da ANAC (10 de 50 colunas); as demais ficam como "Sem descrição oficial".

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `codigo_aerodromo` | `Id do Aeródromo` | texto | Identificador numérico do aeródromo no cadastro da ANAC. | — | — |
| `codigo_ciad` | `CIAD` | texto | CIAD, o Código de Identificação do Aeródromo da ANAC: a sigla da UF e um número sequencial de quatro dígitos (`SP0001`). | — | — |
| `codigo_icao` | `Código OACI` | texto | Código OACI (ICAO) de quatro letras do aeródromo, usado internacionalmente. | — | — |
| `codigo_tipo_uso` | `Id to Tipo de Uso` | texto | Código do tipo de uso do aeródromo: `1` para privado e `2` para público. | — | — |
| `descricao_tipo_uso` | `Tipo de Uso` | texto | Tipo de uso do aeródromo (`Privado` ou `Público`). | — | — |
| `nome_aerodromo` | `Nome` | texto | Denominação do aeródromo. | — | — |
| `nome_municipio` | `Município` | texto | Município onde fica o aeródromo, pelas coordenadas do ponto de referência. Vazio nos aeródromos estrangeiros. | — | — |
| `sigla_uf` | `UF` | texto | Sigla da unidade da federação do município do aeródromo. | — | — |
| `nome_pais` | `País` | texto | País do aeródromo. | — | — |
| `nome_municipio_servido` | `Município Servido` | texto | Município atendido pelo aeródromo, quando difere do município onde ele fica. | — | — |
| `sigla_uf_servido` | `UF Servido` | texto | Sigla da UF do município atendido pelo aeródromo. | — | — |
| `latitude` | `Latitude` | número | Latitude do ponto de referência do aeródromo, em graus decimais (WGS84; sul negativo), convertida da coordenada em graus, minutos e segundos que a ANAC publica (`23°29'06,0"S`). A fonte não traz a coordenada decimal. O marcador de posição desconhecida da fonte, `00°00'00,0"S` (aeródromos GO0223 e MG0369), fica nulo em vez de virar 0,0; a latitude `00°00'09,0"N` de AP0020, que é posição real, segue como número. | graus | — |
| `longitude` | `Longitude` | número | Longitude do ponto de referência do aeródromo, em graus decimais (WGS84; oeste negativo), convertida da coordenada em graus, minutos e segundos que a ANAC publica (`23°29'06,0"W`). A fonte não traz a coordenada decimal. O marcador de posição desconhecida da fonte, `000°00'00,0"W` (aeródromos GO0223 e MG0369), fica nulo em vez de virar 0,0. | graus | — |
| `altitude_m` | `Altitude` | número | Altitude do ponto mais elevado da área de pouso, em metros. A ANAC publica o número com o sufixo ` m` (`5 m`, `1030,8 m`), que o conversor remove; o texto `m` sozinho, quando a ANAC não informa a altitude, vira valor ausente. | m | — |
| `regra_voo_diurna` | `Operação Diurna` | texto | Regra de voo da operação diurna (`VFR`, `VFR / IFR`). | — | — |
| `regra_voo_noturna` | `Operação Noturna` | texto | Regra de voo da operação noturna (`VFR`, `IFR`, `VFR / IFR`) ou `Sem Operação`. | — | — |
| `codigo_pista_1` | `Id da Pista 1` | texto | Identificador numérico da pista 1 no cadastro da ANAC. | — | — |
| `designacao_pista_1` | `Designação (Pista 1)` | texto | Designação da pista 1 pelas cabeceiras (`10/28`). | — | — |
| `comprimento_pista_1_m` | `Comprimento (Pista 1)` | número | Comprimento da pista 1, em metros. A ANAC publica o número com o sufixo ` m` (`1000 m`), que o conversor remove; o texto `m` sozinho, quando a pista não existe, vira valor ausente. | m | — |
| `largura_pista_1_m` | `Largura (Pista 1)` | número | Largura da pista 1, em metros. A ANAC publica o número com o sufixo ` m` (`18 m`, `18,5 m`), que o conversor remove; o texto `m` sozinho, quando a pista não existe, vira valor ausente. | m | — |
| `resistencia_pista_1` | `Resistência (Pista 1)` | texto | Resistência do pavimento da pista 1: o PCN (`8/F/C/Y/U`) ou a carga máxima com a pressão dos pneus (`5700 Kg /   0,50 MPa`), como a ANAC publica. | — | — |
| `superficie_pista_1` | `Superfície (Pista 1)` | texto | Tipo de superfície da pista 1 (`Asfalto`, `Terra`, `Grama`...). | — | — |
| `codigo_aeronave_critica_pista_1` | `Aeronave Crítica (Pista 1)` | texto | Código de referência da aeronave crítica da pista 1: número e letra do código OACI (`4C`). | — | — |
| `operacao_por_cabeceira_pista_1` | `Tipo Operação por Cabeceira (Pista 1)` | texto | Tipo de operação de cada cabeceira da pista 1, no formato `10 - Visual; 28 - Visual`; `;` sozinho quando não há pista. | — | — |
| `possui_luzes_eixo_pista_1` | `Luzes de Eixo de Pista (Pista 1)` | lógico | Indica se a pista 1 tem luzes de eixo. | — | — |
| `possui_luzes_borda_pista_1` | `Luzes de Borda de Pista (Pista 1)` | lógico | Indica se a pista 1 tem luzes de borda. | — | — |
| `codigo_pista_2` | `Id da Pista 2` | texto | Identificador numérico da pista 2 no cadastro da ANAC. | — | — |
| `designacao_pista_2` | `Designação (Pista 2)` | texto | Designação da pista 2 pelas cabeceiras (`10/28`). | — | — |
| `comprimento_pista_2_m` | `Comprimento (Pista 2)` | número | Comprimento da pista 2, em metros. A ANAC publica o número com o sufixo ` m` (`1000 m`), que o conversor remove; o texto `m` sozinho, quando a pista não existe, vira valor ausente. | m | — |
| `largura_pista_2_m` | `Largura (Pista 2)` | número | Largura da pista 2, em metros. A ANAC publica o número com o sufixo ` m` (`18 m`, `18,5 m`), que o conversor remove; o texto `m` sozinho, quando a pista não existe, vira valor ausente. | m | — |
| `resistencia_pista_2` | `Resistência (Pista 2)` | texto | Resistência do pavimento da pista 2: o PCN (`8/F/C/Y/U`) ou a carga máxima com a pressão dos pneus (`5700 Kg /   0,50 MPa`), como a ANAC publica. | — | — |
| `superficie_pista_2` | `Superfície (Pista 2)` | texto | Tipo de superfície da pista 2 (`Asfalto`, `Terra`, `Grama`...). | — | — |
| `codigo_aeronave_critica_pista_2` | `Aeronave Crítica (Pista 2)` | texto | Código de referência da aeronave crítica da pista 2: número e letra do código OACI (`4C`). | — | — |
| `operacao_por_cabeceira_pista_2` | `Tipo Operação por Cabeceira (Pista 2)` | texto | Tipo de operação de cada cabeceira da pista 2, no formato `10 - Visual; 28 - Visual`; `;` sozinho quando não há pista. | — | — |
| `possui_luzes_eixo_pista_2` | `Luzes de Eixo de Pista (Pista 2)` | lógico | Indica se a pista 2 tem luzes de eixo. | — | — |
| `possui_luzes_borda_pista_2` | `Luzes de Borda de Pista (Pista 2)` | lógico | Indica se a pista 2 tem luzes de borda. | — | — |
| `descricao_tipo_cadastro` | `Tipo de Cadastro` | texto | Tipo de cadastro do aeródromo: em terras brasileiras, em águas brasileiras ou estrangeiro. | — | — |
| `situacao` | `Situação` | texto | Situação do aeródromo no cadastro da ANAC (`Cadastrado`, `Autorizado`, `Interditado`). | — | — |
| `classe_rbac_153` | `Classe RBAC 153` | inteiro | Classe do aeródromo civil público no RBAC 153 (1 a 4), definida pelo movimento de passageiros e pelo tipo de voo. | — | — |
| `perfil_operacional_rbac_153` | `Perfil Operacional RBAC 153` | texto | Perfil operacional do aeródromo no RBAC 153 (`RBAC 121`, `RBAC 135 Regular`, `Outras Operações`). | — | — |
| `classe_rbac_107` | `Classe RBAC 107` | texto | Classificação do aeródromo no RBAC 107 (`AP-0` a `AP-3`), pelo tipo de serviço aéreo e pelo número de passageiros. | — | — |
| `descricao_operacao_internacional_oaci` | `Tipo de Operação Internacional (nomenclatura OACI)` | texto | Tipo de operação internacional autorizada, na nomenclatura da OACI. | — | — |
| `descricao_operacao_internacional_aip` | `Tipo de Operação Internacional (conforme AIP BRASIL)` | texto | Tipo de operação internacional conforme a AIP Brasil (`INTL PAX/CARGA`), às vezes com uma observação livre. | — | — |
| `possui_certificacao_operacional` | `Certificação Operacional` | lógico | Indica se o aeródromo tem certificação operacional. | — | — |
| `url_portaria_certificacao` | `Portaria de Certificação` | texto | Endereço (URL) da portaria de certificação operacional no Pergamum. | — | — |
| `data_validade_cadastro` | `Validade do Cadastro` | data | Data de validade do cadastro do aeródromo; `31/12/9999` quando não vence. | — | — |
| `url_portaria_cadastro` | `Portaria de Cadastro` | texto | Endereço (URL) da portaria de cadastro no Pergamum. Alguns endereços vêm repetidos ou incompletos, como a fonte os publica. | — | — |
| `descricao_restricao` | `Restrição` | texto | Texto da restrição operacional vigente no aeródromo; sem valor quando não há. | — | — |
| `url_referencia_cautelar` | `Referência Cautelar` | texto | Endereço (URL) do documento da medida cautelar no Pergamum. Alguns endereços vêm sem o número do documento. | — | — |
| `amazonia_legal` | `Amazônia Legal` | texto | Indica se o aeródromo fica na Amazônia Legal: `sim`, `não` ou `N/A` (não se aplica, nos aeródromos estrangeiros). | — | — |
## No lake

- Dataset `anac/aero-caracteristicas`, sem partições; um Parquet por arquivo de origem.
- O conversor lê o CSV publicado e aplica o contrato de colunas: renomeia os cabeçalhos da fonte, converte cada coluna para o tipo declarado e falha se aparecer uma coluna que o contrato não prevê.
- Os tipos vêm do contrato: `data_validade_cadastro` vira `date` (lida como dia/mês/ano); os indicadores de luzes das pistas (`1`/`0`) e `possui_certificacao_operacional` (`sim`/`não`) viram `bool`; `classe_rbac_153` vira inteiro; códigos, identificadores e descrições ficam `string`.

O Parquet é tipado desde o contrato de colunas (`schema_version` 2) e os nomes das colunas mudaram em relação ao lake anterior (por exemplo, `Id do Aeródromo` virou `codigo_aerodromo`, `Latitude` virou `latitude`, `Altitude` virou `altitude_m`, `Comprimento (Pista 1)` virou `comprimento_pista_1_m`, `Luzes de Eixo de Pista (Pista 1)` virou `possui_luzes_eixo_pista_1` e `Certificação Operacional` virou `possui_certificacao_operacional`). O mapa completo de renomeações está no CHANGELOG do fetcher. Quem lê o lake antigo precisa reconstruir a fonte do zero: reconverter por cima dos arquivos antigos não basta.

## Cuidados de uso

- **Tipos reais.** Datas, indicadores de luzes, certificação e a classe RBAC 153 chegam tipados; não é preciso converter nem comparar com `'1'` ou `'sim'`. Os códigos (`codigo_aerodromo`, `codigo_pista_1`) continuam texto.
- **Coordenadas em graus decimais.** A ANAC publica a coordenada em graus, minutos e segundos (`23°29'06,0"S`); o conversor a lê e grava `latitude` e `longitude` em graus decimais (WGS84; sul e oeste negativos), os nomes do glossário. As linhas sem coordenada na fonte (205 no arquivo vigente) ficam nulas; todas as demais convertem. Duas linhas (`GO0223` e `MG0369`) trazem `00°00'00,0"S` e `000°00'00,0"W`, o marcador de posição desconhecida da ANAC (a latitude `00°00'09,0"N` de `AP0020` é posição real): o conversor os lê como sentinelas e a coordenada fica nula (207 nulos por coluna no arquivo vigente), em vez de virar o ponto `0,0` (a "ilha nula", no Golfo da Guiné). Este dataset não traz coordenadas em graus decimais; `aero-lista-publicos`, `aero-lista-privados` e `aero-heliponto-privado` trazem as duas formas (nelas a leitura do texto em graus, minutos e segundos fica em `latitude_dms` e `longitude_dms`).
- **Medidas em metros.** `altitude_m`, `comprimento_pista_N_m` e `largura_pista_N_m` são `float64`. A ANAC publica o número com o sufixo ` m` (`5 m`, `1030,8 m`), que o conversor remove; o texto `m` sozinho, quando a ANAC não informa o valor ou a pista não existe, vira valor ausente (nulo).
- **Validade sem vencimento.** `data_validade_cadastro` vale `9999-12-31` nos cadastros que não vencem.
- **Cadastro vigente.** O arquivo é a fotografia atual do cadastro; o lake guarda só a conversão mais recente.
- **Documentação desatualizada.** A página de metadados da ANAC descreve 38 campos de uma versão anterior (por exemplo `CÓDIGO POSTAL`, `FAROL DE AERÓDROMO`), e a maior parte das 50 colunas do arquivo atual não consta nela.

## Exemplos

Aeródromos e aeródromos com certificação operacional por UF, aproveitando a coluna lógica:

```python
import duckdb

duckdb.sql("""
    SELECT sigla_uf,
           count(*) AS aerodromos,
           count(*) FILTER (WHERE possui_certificacao_operacional) AS certificados
    FROM read_parquet('lake/anac/aero-caracteristicas/*.parquet')
    GROUP BY ALL ORDER BY aerodromos DESC LIMIT 10
""").show()
```

Comprimento da pista 1, em metros, nos aeródromos com luzes de eixo:

```python
import duckdb

duckdb.sql("""
    SELECT codigo_ciad,
           comprimento_pista_1_m
    FROM read_parquet('lake/anac/aero-caracteristicas/*.parquet')
    WHERE possui_luzes_eixo_pista_1
    ORDER BY comprimento_pista_1_m DESC NULLS LAST LIMIT 10
""").show()
```

## Referências

- Página do conjunto de dados: https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/aerodromos/aerodromos-publicos-caracteristicas-gerais
- Servidor de dados abertos da ANAC: https://sistemas.anac.gov.br/dadosabertos/
