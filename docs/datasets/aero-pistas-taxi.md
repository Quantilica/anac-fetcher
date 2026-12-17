---
dataset:
  id: aero-pistas-taxi
  fonte: anac
  titulo: "Aeródromos públicos: pistas de táxi"
  resumo: "Pistas de táxi de aeródromos públicos, com dimensões, pavimento, resistência e cabeceiras de referência."
  orgao: Agência Nacional de Aviação Civil (ANAC)
  pagina_oficial: https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/aerodromos/aerodromos-publicos-pistas-de-taxi
  licenca: "Não informada pela fonte: as páginas de metadados da ANAC não trazem licença (conferido em 2026-11-15)."
  periodicidade: "quinzenal"
  cobertura: {inicio: "2026-11", fim: "em-curso"}
  unidade: "uma pista de táxi de um aeródromo"
  granularidade: {espacial: "Brasil (aeródromo)", temporal: "cadastro vigente (sem série)"}
  formato_bruto: "CSV `pda_aerodromos_publicos_pistas_de_taxi`, separador ponto e vírgula"
  lake: {estado: convertido, particoes: [], chave: [], colunas: 14}
  dados_pessoais: nenhum
  eras: []
  revisado_em: '2026-12-17'
  versao_fetcher: 0.12.6
---

# Aeródromos públicos: pistas de táxi

## Resumo

Pistas de táxi de aeródromos públicos, com dimensões, pavimento, resistência e cabeceiras de referência. Por ser um conjunto sem série, a cobertura registra a data da coleta.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `anac/aero-pistas-taxi` |
| Órgão | Agência Nacional de Aviação Civil (ANAC) |
| Página oficial | https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/aerodromos/aerodromos-publicos-pistas-de-taxi |
| Licença | Não informada pela fonte: as páginas de metadados da ANAC não trazem licença (conferido em 2026-11-15). |
| Periodicidade | quinzenal |
| Cobertura | 2026-11 a em-curso |
| Unidade (uma linha) | uma pista de táxi de um aeródromo |
| Granularidade | espacial: Brasil (aeródromo); temporal: cadastro vigente (sem série) |
| Formato bruto | CSV `pda_aerodromos_publicos_pistas_de_taxi`, separador ponto e vírgula |
| Estado no lake | convertido |
| Partições | — |
| Chave | — |
| Colunas | 14 |
| Unidades de medida | — |
| Dados pessoais | nenhum |
| Eras | nenhuma |
| Revisado em | 2026-12-17 |
| Versão do fetcher | 0.12.6 |

## Origem e coleta

- O fetcher baixa o arquivo estático do diretório `Aerodromos/` do servidor de dados abertos da ANAC; o servidor sobrescreve o arquivo a cada atualização, sem versões anteriores.
- Conferido em 2026-11-15: 3.862 linhas e 14 colunas.

## Conteúdo

Cada linha é uma pista de táxi de um aeródromo público. A amostra de 2026-11-15 tinha 3.862 linhas. As 14 colunas são: `codigo_aerodromo`, `codigo_pista`, `designacao_pista`, `resistencia`, `superficie`, `codigo_referencia`, `codigo_cabeceira_menor`, `regra_voo_cabeceira_menor`, `codigo_cabeceira_maior` e `regra_voo_cabeceira_maior` (texto); `comprimento_m` e `largura_m` (inteiro, metros); e `possui_luzes_eixo_pista` e `possui_luzes_borda_pista` (lógico).

## Variáveis

As descrições vêm da página de metadados do conjunto no portal da ANAC (6 de 14 colunas); as demais ficam como "Sem descrição oficial".

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `codigo_aerodromo` | `ID_AERODROMO` | texto | Identificador numérico do aeródromo no cadastro da ANAC. | — | — |
| `codigo_pista` | `ID_PISTA` | texto | Identificador numérico da pista no cadastro da ANAC. | — | — |
| `designacao_pista` | `NM_PISTA` | texto | Designação da pista (`10/28`). | — | — |
| `comprimento_m` | `QT_COMPRIMENTO` | inteiro | Comprimento da pista, em metros. | m | — |
| `largura_m` | `QT_LARGURA` | inteiro | Largura da pista, em metros. | m | — |
| `resistencia` | `DS_RESISTENCIA` | texto | Resistência do pavimento: o PCN ou a carga máxima com a pressão dos pneus, como a ANAC publica. | — | — |
| `superficie` | `NM_PAVIMENTO_TIPO` | texto | Tipo de superfície da pista. | — | — |
| `codigo_referencia` | `CODIGO_REFERENCIA` | texto | Código de referência da aeronave crítica: número e letra do código OACI (`4C`); duas linhas trazem o texto `Asfalto` por deslocamento de colunas na fonte. | — | — |
| `codigo_cabeceira_menor` | `ID_PISTA_CABECEIRA_MENOR` | texto | Identificador numérico da cabeceira de numeração menor. | — | — |
| `regra_voo_cabeceira_menor` | `CAB_MENOR_REGRA_VOO` | texto | Tipo de operação (regra de voo) da cabeceira de numeração menor, como `10 - Visual`. | — | — |
| `codigo_cabeceira_maior` | `ID_PISTA_CABECEIRA_MAIOR` | texto | Identificador numérico da cabeceira de numeração maior. | — | — |
| `regra_voo_cabeceira_maior` | `CAB_MAIOR_REGRA_VOO` | texto | Tipo de operação (regra de voo) da cabeceira de numeração maior, como `28 - Visual`. | — | — |
| `possui_luzes_eixo_pista` | `FG_LUZ_EIXO_PISTA` | lógico | Indica se a pista tem sinalização luminosa de eixo. Duas linhas trazem texto de outra coluna (`32 - Visual`) por deslocamento na fonte e ficam sem valor. | — | — |
| `possui_luzes_borda_pista` | `FG_LUZ_BORDA_PISTA` | lógico | Indica se a pista tem sinalização luminosa de borda. | — | — |
## No lake

- Dataset `anac/aero-pistas-taxi`, sem partições; um Parquet por arquivo de origem.
- O conversor lê o CSV publicado e aplica o contrato de colunas: renomeia os cabeçalhos da fonte, converte cada coluna para o tipo declarado e falha se aparecer uma coluna que o contrato não prevê.
- Os tipos vêm do contrato: `comprimento_m` e `largura_m` viram int32, as flags de luzes (`1`/`0`) viram `bool`; identificadores, designação, superfície e regras de voo ficam `string`.

O Parquet é tipado desde o contrato de colunas (`schema_version` 2) e os nomes das colunas mudaram em relação ao lake anterior (por exemplo, `ID_AERODROMO` virou `codigo_aerodromo`, `NM_PISTA` virou `designacao_pista`, `QT_COMPRIMENTO` virou `comprimento_m`, `NM_PAVIMENTO_TIPO` virou `superficie` e `FG_LUZ_EIXO_PISTA` virou `possui_luzes_eixo_pista`). O mapa completo de renomeações está no CHANGELOG do fetcher. Quem lê o lake antigo precisa reconstruir a fonte do zero: reconverter por cima dos arquivos antigos não basta.

## Cuidados de uso

- **Tipos reais.** Comprimento e largura são inteiros (o nome já traz a unidade, `_m`) e as luzes são `bool`; os identificadores continuam texto.
- **Linhas deslocadas na fonte.** Duas linhas do CSV têm as colunas deslocadas: nelas `codigo_referencia` traz o texto `Asfalto` e o valor que cai em `possui_luzes_eixo_pista` não é um indicador válido, então a coluna fica nula (o contrato registra o caso).
- **Nulos em `possui_luzes_eixo_pista`.** O nulo também aparece fora dessas duas linhas, quando a ANAC deixa o campo vazio. Ao contar pistas com luzes de eixo, trate o nulo à parte (`IS NULL`) em vez de somá-lo aos que não têm.
- **Cadastro vigente.** O arquivo é a fotografia atual do cadastro; o lake guarda só a conversão mais recente.

## Exemplos

Pistas de táxi por situação das luzes de eixo, incluindo o nulo das linhas deslocadas:

```python
import duckdb

duckdb.sql("""
    SELECT possui_luzes_eixo_pista, count(*) AS pistas, round(avg(comprimento_m)) AS comprimento_medio_m
    FROM read_parquet('lake/anac/aero-pistas-taxi/*.parquet')
    GROUP BY ALL ORDER BY pistas DESC
""").show()
```

## Referências

- Página do conjunto de dados: https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/aerodromos/aerodromos-publicos-pistas-de-taxi
- Servidor de dados abertos da ANAC: https://sistemas.anac.gov.br/dadosabertos/
