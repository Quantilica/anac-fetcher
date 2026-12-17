---
dataset:
  id: aero-pistas-pouso
  fonte: anac
  titulo: "Aeródromos públicos: pistas de pouso e decolagem"
  resumo: "Pistas de pouso e decolagem de aeródromos públicos, com dimensões, pavimento, resistência, luzes e regras de voo por cabeceira."
  orgao: Agência Nacional de Aviação Civil (ANAC)
  pagina_oficial: https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/aerodromos/aerodromos-publicos-pistas-de-pouso-e-decolagem
  licenca: "Não informada pela fonte: as páginas de metadados da ANAC não trazem licença (conferido em 2026-11-15)."
  periodicidade: "semanal"
  cobertura: {inicio: "2026-11", fim: "em-curso"}
  unidade: "uma pista de pouso e decolagem de um aeródromo"
  granularidade: {espacial: "Brasil (aeródromo)", temporal: "cadastro vigente (sem série)"}
  formato_bruto: "JSON em linhas (NDJSON) `pda_aerodromos_publicos_pistas_pouso_decolagem`; o CSV da fonte vem sem cabeçalho e não é usado"
  lake: {estado: convertido, particoes: [], chave: [], colunas: 16}
  unidades_de_medida:
    codigo_aerodromo: "sem unidade (identificador)"
    comprimento_m: "m"
    possui_luzes_borda_pista: "indicador lógico"
    largura_m: "m"
    possui_luzes_eixo_pista: "indicador lógico"
    codigo_pista: "sem unidade (identificador)"
    codigo_cabeceira_menor: "sem unidade (identificador)"
    codigo_cabeceira_maior: "sem unidade (identificador)"
  dados_pessoais: nenhum
  eras: []
  revisado_em: '2026-12-17'
  versao_fetcher: 0.12.6
---

# Aeródromos públicos: pistas de pouso e decolagem

## Resumo

Pistas de pouso e decolagem de aeródromos públicos, com dimensões, pavimento, resistência, luzes e regras de voo por cabeceira. Por ser um conjunto sem série, a cobertura registra a data da coleta.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `anac/aero-pistas-pouso` |
| Órgão | Agência Nacional de Aviação Civil (ANAC) |
| Página oficial | https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/aerodromos/aerodromos-publicos-pistas-de-pouso-e-decolagem |
| Licença | Não informada pela fonte: as páginas de metadados da ANAC não trazem licença (conferido em 2026-11-15). |
| Periodicidade | semanal |
| Cobertura | 2026-11 a em-curso |
| Unidade (uma linha) | uma pista de pouso e decolagem de um aeródromo |
| Granularidade | espacial: Brasil (aeródromo); temporal: cadastro vigente (sem série) |
| Formato bruto | JSON em linhas (NDJSON) `pda_aerodromos_publicos_pistas_pouso_decolagem`; o CSV da fonte vem sem cabeçalho e não é usado |
| Estado no lake | convertido |
| Partições | — |
| Chave | — |
| Colunas | 16 |
| Unidades de medida | `codigo_aerodromo`: sem unidade (identificador); `comprimento_m`: m; `possui_luzes_borda_pista`: indicador lógico; `largura_m`: m; `possui_luzes_eixo_pista`: indicador lógico; `codigo_pista`: sem unidade (identificador); `codigo_cabeceira_menor`: sem unidade (identificador); `codigo_cabeceira_maior`: sem unidade (identificador) |
| Dados pessoais | nenhum |
| Eras | nenhuma |
| Revisado em | 2026-12-17 |
| Versão do fetcher | 0.12.6 |

## Origem e coleta

- O fetcher baixa o arquivo estático do diretório `Aerodromos/` do servidor de dados abertos da ANAC; o servidor sobrescreve o arquivo a cada atualização, sem versões anteriores.
- Conferido em 2026-11-15: 31.806 registros e 16 campos no JSON.

## Conteúdo

Cada linha é um registro de pista de pouso e decolagem de um aeródromo; a amostra de 2026-11-15 tinha 31.806 registros. As 16 colunas são: `mcda` e `nome_conjunto_dado` (rótulos do cadastro), `codigo_aerodromo`, `codigo_pista`, `designacao_pista`, `resistencia`, `superficie`, `codigo_referencia`, `codigo_cabeceira_menor`, `regra_voo_cabeceira_menor`, `codigo_cabeceira_maior` e `regra_voo_cabeceira_maior` (texto); `comprimento_m` (inteiro, metros) e `largura_m` (float64, metros); e `possui_luzes_eixo_pista` e `possui_luzes_borda_pista` (lógico).

## Variáveis

As descrições vêm da página de metadados do conjunto no portal da ANAC (7 de 16 colunas); as demais ficam como "Sem descrição oficial".

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `mcda` | `MCDA` | texto | Campo `MCDA` do cadastro da ANAC; vale `Aeródromos` em todas as linhas. | — | — |
| `nome_conjunto_dado` | `ConjuntoDado` | texto | Nome do conjunto de dados de origem na ANAC (`Aeródromos privados - pistas de pouso e decolagem`). | — | — |
| `codigo_aerodromo` | `id_aerodromo` | texto | Identificador numérico do aeródromo no cadastro da ANAC. | — | — |
| `codigo_pista` | `id_pista` | texto | Identificador numérico da pista no cadastro da ANAC. | — | — |
| `designacao_pista` | `nm_pista` | texto | Designação da pista pelas cabeceiras (`10/28`). | — | — |
| `comprimento_m` | `qt_comprimento` | inteiro | Comprimento da pista, em metros. | m | — |
| `largura_m` | `qt_largura` | número | Largura da pista, em metros. | m | — |
| `resistencia` | `ds_resistencia` | texto | Resistência do pavimento: o PCN (`8/F/C/Y/U`) ou a carga máxima com a pressão dos pneus (`5700 Kg /   0.50 MPa`), como a ANAC publica. | — | — |
| `superficie` | `nm_pavimento_tipo` | texto | Tipo de superfície da pista (`Terra`, `Asfalto`, `Cascalho`...). | — | — |
| `codigo_referencia` | `codigo_referencia` | texto | Código de referência da aeronave crítica da pista: número e letra do código OACI (`4C`); preenchido em poucas pistas. | — | — |
| `codigo_cabeceira_menor` | `id_pista_cabeceira_menor` | texto | Identificador numérico da cabeceira de numeração menor da pista. | — | — |
| `regra_voo_cabeceira_menor` | `cab_menor_regra_voo` | texto | Tipo de operação (regra de voo, diurna e noturna) da cabeceira de numeração menor, como `10 - Visual`. | — | — |
| `codigo_cabeceira_maior` | `id_pista_cabeceira_maior` | texto | Identificador numérico da cabeceira de numeração maior da pista. | — | — |
| `regra_voo_cabeceira_maior` | `cab_maior_regra_voo` | texto | Tipo de operação (regra de voo, diurna e noturna) da cabeceira de numeração maior, como `28 - Visual`. | — | — |
| `possui_luzes_eixo_pista` | `fg_luz_eixo_pista` | lógico | Indica se a pista tem sinalização luminosa de eixo. | — | — |
| `possui_luzes_borda_pista` | `fg_luz_borda_pista` | lógico | Indica se a pista tem sinalização luminosa de borda. | — | — |
## No lake

- Dataset `anac/aero-pistas-pouso`, sem partições; um Parquet por arquivo de origem.
- O conversor lê o JSON em linhas publicado junto, e não o CSV, porque o CSV da fonte não tem linha de cabeçalho. Sobre o JSON ele aplica o contrato de colunas: renomeia os campos, converte cada coluna para o tipo declarado e falha se aparecer uma coluna que o contrato não prevê.
- Os tipos vêm do contrato: `comprimento_m` vira int32, `largura_m` vira float64, as flags de luzes de eixo e de borda (`1`/`0`) viram `bool`; identificadores, designações e regras de voo ficam `string`.

O Parquet é tipado desde o contrato de colunas (`schema_version` 2) e os nomes das colunas mudaram em relação ao lake anterior (por exemplo, `qt_comprimento` virou `comprimento_m`, `fg_luz_eixo_pista` virou `possui_luzes_eixo_pista`, `nm_pavimento_tipo` virou `superficie`, `id_aerodromo` virou `codigo_aerodromo` e `ds_resistencia` virou `resistencia`). O mapa completo de renomeações está no CHANGELOG do fetcher. Quem lê o lake antigo precisa reconstruir a fonte do zero: reconverter por cima dos arquivos antigos não basta.

## Cuidados de uso

- **Tipos reais.** Comprimento e largura são numéricos (o nome já traz a unidade, `_m`) e as luzes são `bool`, no lugar dos indicadores `0` e `1`; é possível filtrar e somar sem converter. Os identificadores (`codigo_aerodromo`, `codigo_pista`, `codigo_cabeceira_*`) continuam texto.
- **Leitura pelo JSON.** O CSV da fonte é publicado sem linha de cabeçalho; por isso o lake é construído a partir do JSON, que traz os nomes dos campos.
- **Cadastro vigente.** O arquivo é a fotografia atual do cadastro; o lake guarda só a conversão mais recente.
- **Documentação desatualizada.** A página de metadados descreve cerca de 60 campos com nomes como `TORA (CABECEIRA MENOR)`, mas o JSON publica 16 campos com nomes técnicos (`qt_comprimento`, `fg_luz_eixo_pista`, hoje `comprimento_m` e `possui_luzes_eixo_pista` no lake); só os de equivalência evidente têm descrição oficial aqui.
- **Muitos registros por pista.** 31.806 registros para 4.001 pistas distintas (`codigo_pista`): cada pista aparece cerca de oito vezes; `codigo_pista` não é chave, e a fonte não explica a repetição.
- **Rótulo contraditório.** `nome_conjunto_dado` vale `Aeródromos privados - pistas de pouso e decolagem` em todas as linhas, embora o arquivo esteja na pasta de aeródromos públicos.

## Exemplos

Pistas distintas por tipo de superfície, com a quantidade que tem luzes de eixo e o comprimento médio:

```python
import duckdb

duckdb.sql("""
    SELECT superficie,
           count(DISTINCT codigo_pista) AS pistas,
           count(DISTINCT codigo_pista) FILTER (WHERE possui_luzes_eixo_pista) AS com_luzes_eixo,
           round(avg(comprimento_m)) AS comprimento_medio_m
    FROM read_parquet('lake/anac/aero-pistas-pouso/*.parquet')
    GROUP BY ALL ORDER BY pistas DESC
""").show()
```

## Referências

- Página do conjunto de dados: https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/aerodromos/aerodromos-publicos-pistas-de-pouso-e-decolagem
- Servidor de dados abertos da ANAC: https://sistemas.anac.gov.br/dadosabertos/
