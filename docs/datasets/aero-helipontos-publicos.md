---
dataset:
  id: aero-helipontos-publicos
  fonte: anac
  titulo: "Aeródromos públicos: áreas de pouso e decolagem de helicópteros"
  resumo: "Áreas de pouso e decolagem de helicópteros de aeródromos públicos, com localização, pavimento, resistência e luzes."
  orgao: Agência Nacional de Aviação Civil (ANAC)
  pagina_oficial: https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/aerodromos
  licenca: "Não informada pela fonte: as páginas de metadados da ANAC não trazem licença (conferido em 2026-11-15)."
  periodicidade: "não informada"
  cobertura: {inicio: "2026-11", fim: "em-curso"}
  unidade: "um registro do cadastro de aeródromos vigente"
  granularidade: {espacial: "Brasil (aeródromo)", temporal: "cadastro vigente (sem série)"}
  formato_bruto: "CSV (e JSON) `Aerodromos Publicos Areas de Pouso e Decolagem de Helicopteros`, separador ponto e vírgula; o conversor lê o JSON, porque o CSV traz aspas soltas nas coordenadas"
  lake: {estado: convertido, particoes: [], chave: [codigo_ciad], colunas: 18}
  dados_pessoais: nenhum
  eras: []
  revisado_em: '2026-12-17'
  versao_fetcher: 0.12.6
---

# Aeródromos públicos: áreas de pouso e decolagem de helicópteros

## Resumo

Áreas de pouso e decolagem de helicópteros de aeródromos públicos, com localização, pavimento, resistência e luzes. Por ser um conjunto sem série, a cobertura registra a data da coleta.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `anac/aero-helipontos-publicos` |
| Órgão | Agência Nacional de Aviação Civil (ANAC) |
| Página oficial | https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/aerodromos |
| Licença | Não informada pela fonte: as páginas de metadados da ANAC não trazem licença (conferido em 2026-11-15). |
| Periodicidade | não informada |
| Cobertura | 2026-11 a em-curso |
| Unidade (uma linha) | um registro do cadastro de aeródromos vigente |
| Granularidade | espacial: Brasil (aeródromo); temporal: cadastro vigente (sem série) |
| Formato bruto | CSV (e JSON) `Aerodromos Publicos Areas de Pouso e Decolagem de Helicopteros`, separador ponto e vírgula; o conversor lê o JSON, porque o CSV traz aspas soltas nas coordenadas |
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
- Conferido em 2026-11-15: 6 linhas e 18 colunas. A ANAC não publica página de metadados para este arquivo. O contrato de colunas reconhece também os cabeçalhos sem espaços dos arquivos de outras eras (`LUZTLOF`, `LUZOBSTACULO` e semelhantes), que viram as mesmas 18 colunas.

## Conteúdo

Cada linha é uma área de pouso e decolagem de helicópteros em aeródromo público. A amostra de 2026-11-15 tinha 6 linhas. As 18 colunas são: `codigo_ciad`, `nome_aerodromo`, `tipo_area_pouso`, `regra_voo_diurna`, `regra_voo_noturna`, `superficie`, `formato_area_pouso` e `dimensoes` (texto, com sufixo ` m`), mais `latitude` e `longitude` (float64, graus decimais, convertidas das coordenadas em graus, minutos e segundos da fonte); `altitude_m` e `resistencia_t` (float64); e seis indicadores lógicos de sinalização (`possui_luzes_aproximacao`, `possui_luzes_tlof`, `possui_indicador_visual_rampa`, `possui_luzes_fato`, `possui_luzes_ponto_visada` e `possui_luzes_obstaculo`).

## Variáveis

A ANAC não publica página de metadados nem dicionário para este arquivo; as colunas ficam como "Sem descrição oficial".

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `codigo_ciad` | `CIAD` | texto | CIAD, o Código de Identificação do Aeródromo da ANAC: a sigla da UF e um número sequencial de quatro dígitos (`SP0001`). | — | — |
| `nome_aerodromo` | `IDENTIFICAÇÃO` | texto | Nome do heliponto público. | — | — |
| `latitude` | `LATITUDE` | número | Latitude do ponto de referência do heliponto, em graus decimais (WGS84; sul negativo), convertida da coordenada em graus, minutos e segundos que a ANAC publica (`23°29'06,0"S`). A fonte não traz a coordenada decimal. | graus | — |
| `longitude` | `LONGITUDE` | número | Longitude do ponto de referência do heliponto, em graus decimais (WGS84; oeste negativo), convertida da coordenada em graus, minutos e segundos que a ANAC publica (`23°29'06,0"W`). A fonte não traz a coordenada decimal. | graus | — |
| `altitude_m` | `ELEVAÇÃO` | número | Elevação do heliponto, em metros. | m | — |
| `tipo_area_pouso` | `TIPO` | texto | Tipo da área de pouso e decolagem (`No solo`). | — | — |
| `regra_voo_diurna` | `OPERAÇÃO DIURNA` | texto | Regra de voo da operação diurna (`VFR`, `IFR / VFR`). | — | — |
| `regra_voo_noturna` | `OPERAÇÃO NOTURNA` | texto | Regra de voo da operação noturna (`VFR`, `IFR / VFR`) ou `Sem Operação`. | — | — |
| `superficie` | `SUPERFICIE PAVIMENTO` | texto | Material da superfície do pavimento (`Asfalto`, `Grama`, `Paralelepípedo`). | — | — |
| `resistencia_t` | `RESISTÊNCIA` | número | Resistência do pavimento, pelo peso máximo permitido do helicóptero, em toneladas. | t | — |
| `formato_area_pouso` | `FATO - FORMATO` | texto | Forma da área de aproximação final e decolagem (`Quadrado`, `Retangular`). | — | — |
| `dimensoes` | `FATO - DIMENSÕES` | texto | Dimensões da área de aproximação final e decolagem, em metros, com o sufixo ` m` (`21 m`, `31.5 m x 580 m`). Fica como texto porque alguns registros trazem duas medidas na mesma célula, que não cabem num número só. | — | — |
| `possui_luzes_aproximacao` | `LUZ DE APROXIMAÇÃO DE HELIPONTO` / `LUZAPROXIMACAOHELIPONTO` | lógico | Indica se o heliponto tem luzes de aproximação. | — | — |
| `possui_luzes_tlof` | `LUZ DE TLOF` / `LUZTLOF` | lógico | Indica se o heliponto tem luzes da área de toque e elevação inicial (TLOF). | — | — |
| `possui_indicador_visual_rampa` | `INDICADOR VISUAL DE RAMPA DE APROXIMAÇÃO` / `INDICADORVISUALRAMPAAPROXIMACAO` | lógico | Indica se o heliponto tem indicador visual da rampa de aproximação. | — | — |
| `possui_luzes_fato` | `LUZ INDICADORA DE FATO` / `LUZINDICADORAFATO` | lógico | Indica se o heliponto tem luzes indicadoras da área de aproximação final e decolagem (FATO). | — | — |
| `possui_luzes_ponto_visada` | `LUZ DE PONTO DE VISADA` / `LUZPONTOVISADA` | lógico | Indica se o heliponto tem luzes de ponto de visada. | — | — |
| `possui_luzes_obstaculo` | `LUZ DE OBSTÁCULO` / `LUZOBSTACULO` | lógico | Indica se o heliponto tem luzes de obstáculo. | — | — |
## No lake

- Dataset `anac/aero-helipontos-publicos`, sem partições; um Parquet por arquivo de origem.
- O conversor lê o JSON em linhas publicado junto, e não o CSV, porque o CSV da fonte traz aspas soltas nas coordenadas e desloca as colunas (correção desta versão). Sobre o JSON ele aplica o contrato de colunas: renomeia os campos, converte cada coluna para o tipo declarado e falha se aparecer uma coluna que o contrato não prevê.
- Os tipos vêm do contrato: `altitude_m` e `resistencia_t` viram float64; os seis indicadores de sinalização (`Sim`/`Não`) viram `bool`; o resto fica `string`.

O Parquet é tipado desde o contrato de colunas (`schema_version` 2) e os nomes das colunas mudaram em relação ao lake anterior (por exemplo, `IDENTIFICAÇÃO` virou `nome_aerodromo`, `ELEVAÇÃO` virou `altitude_m`, `FATO - FORMATO` virou `formato_area_pouso`, `LUZ DE TLOF` virou `possui_luzes_tlof` e `LATITUDE` virou `latitude`). O mapa completo de renomeações está no CHANGELOG do fetcher. Quem lê o lake antigo precisa reconstruir a fonte do zero: reconverter por cima dos arquivos antigos não basta.

## Cuidados de uso

- **Tipos reais.** Altitude e resistência são float64 e as luzes são `bool`; não é preciso converter.
- **Coordenadas em graus decimais.** A ANAC publica a coordenada em graus, minutos e segundos (`23°29'06"S`); o conversor a lê e grava `latitude` e `longitude` em graus decimais (WGS84; sul e oeste negativos). O arquivo não traz a coordenada decimal.
- **Dimensões em texto.** `dimensoes` fica em texto, com o sufixo ` m` (`21 m`, `31.5 m x 580 m`): alguns registros trazem duas medidas na mesma célula, que não cabem num número só.
- **Leitura pelo JSON.** O CSV da fonte traz aspas soltas nas coordenadas, e um leitor de CSV desloca as colunas dessas linhas. Por isso o lake é construído a partir do JSON; se você ler o CSV bruto por conta própria, confira as linhas com coordenadas.
- **Cadastro vigente.** O arquivo é a fotografia atual do cadastro; o lake guarda só a conversão mais recente.

## Exemplos

Áreas de pouso por tipo, com a quantidade que tem luzes de área de toque (TLOF):

```python
import duckdb

duckdb.sql("""
    SELECT tipo_area_pouso,
           count(*) AS linhas,
           count(*) FILTER (WHERE possui_luzes_tlof) AS com_luzes_tlof
    FROM read_parquet('lake/anac/aero-helipontos-publicos/*.parquet')
    GROUP BY ALL ORDER BY linhas DESC
""").show()
```

## Referências

- Página do conjunto de dados: https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/aerodromos
- Servidor de dados abertos da ANAC: https://sistemas.anac.gov.br/dadosabertos/
