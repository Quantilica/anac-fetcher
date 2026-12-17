---
dataset:
  id: aero-posicoes-estacionamento
  fonte: anac
  titulo: "Aeródromos públicos: posições de estacionamento"
  resumo: "Posições de estacionamento de aeronaves em aeródromos públicos, com pátio, identificação, aeronave crítica e sistema de orientação."
  orgao: Agência Nacional de Aviação Civil (ANAC)
  pagina_oficial: https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/aerodromos/aerodromos-publicos-posicoes-de-estacionamento
  licenca: "Não informada pela fonte: as páginas de metadados da ANAC não trazem licença (conferido em 2026-11-15)."
  periodicidade: "quinzenal"
  cobertura: {inicio: "2026-11", fim: "em-curso"}
  unidade: "uma posição de estacionamento de aeronaves"
  granularidade: {espacial: "Brasil (aeródromo)", temporal: "cadastro vigente (sem série)"}
  formato_bruto: "JSON em linhas (NDJSON) `pda_aerodromos_publicos_posicoes_estacionamento`; o CSV da fonte vem sem cabeçalho e não é usado"
  lake: {estado: convertido, particoes: [], chave: [], colunas: 9}
  unidades_de_medida:
    codigo_aerodromo: "sem unidade (identificador)"
    codigo_pista: "sem unidade (identificador)"
    codigo_configuracao_estacionamento: "sem unidade (identificador)"
    codigo_posicao_estacionamento: "sem unidade (identificador)"
  dados_pessoais: nenhum
  eras: []
  revisado_em: '2026-12-17'
  versao_fetcher: 0.12.6
---

# Aeródromos públicos: posições de estacionamento

## Resumo

Posições de estacionamento de aeronaves em aeródromos públicos, com pátio, identificação, aeronave crítica e sistema de orientação. Por ser um conjunto sem série, a cobertura registra a data da coleta.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `anac/aero-posicoes-estacionamento` |
| Órgão | Agência Nacional de Aviação Civil (ANAC) |
| Página oficial | https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/aerodromos/aerodromos-publicos-posicoes-de-estacionamento |
| Licença | Não informada pela fonte: as páginas de metadados da ANAC não trazem licença (conferido em 2026-11-15). |
| Periodicidade | quinzenal |
| Cobertura | 2026-11 a em-curso |
| Unidade (uma linha) | uma posição de estacionamento de aeronaves |
| Granularidade | espacial: Brasil (aeródromo); temporal: cadastro vigente (sem série) |
| Formato bruto | JSON em linhas (NDJSON) `pda_aerodromos_publicos_posicoes_estacionamento`; o CSV da fonte vem sem cabeçalho e não é usado |
| Estado no lake | convertido |
| Partições | — |
| Chave | — |
| Colunas | 9 |
| Unidades de medida | `codigo_aerodromo`: sem unidade (identificador); `codigo_pista`: sem unidade (identificador); `codigo_configuracao_estacionamento`: sem unidade (identificador); `codigo_posicao_estacionamento`: sem unidade (identificador) |
| Dados pessoais | nenhum |
| Eras | nenhuma |
| Revisado em | 2026-12-17 |
| Versão do fetcher | 0.12.6 |

## Origem e coleta

- O fetcher baixa o arquivo estático do diretório `Aerodromos/` do servidor de dados abertos da ANAC; o servidor sobrescreve o arquivo a cada atualização, sem versões anteriores.
- Conferido em 2026-11-15: 8.824 registros e 9 campos no JSON.

## Conteúdo

Cada linha é uma posição de estacionamento de aeronaves em um aeródromo; a amostra de 2026-11-15 tinha 8.824 registros. As 9 colunas são todas texto: `mcda` e `nome_conjunto_dado` (rótulos do cadastro), `codigo_aerodromo`, `codigo_pista`, `codigo_configuracao_estacionamento`, `codigo_posicao_estacionamento`, `identificacao_posicao`, `sistema_orientacao_estacionamento` e `codigo_referencia_aeronave_critica`.

## Variáveis

As descrições vêm da página de metadados do conjunto no portal da ANAC (3 de 9 colunas); as demais ficam como "Sem descrição oficial".

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `mcda` | `MCDA` | texto | Campo `MCDA` do cadastro da ANAC; vale `Aeródromos` em todas as linhas. | — | — |
| `nome_conjunto_dado` | `ConjuntoDado` | texto | Nome do conjunto de dados de origem na ANAC (`Aeródromos privados - posições de estacionamento`). | — | — |
| `codigo_aerodromo` | `id_aerodromo` | texto | Identificador numérico do aeródromo no cadastro da ANAC. | — | — |
| `codigo_pista` | `id_pista` | texto | Identificador numérico da pista no cadastro da ANAC. | — | — |
| `codigo_configuracao_estacionamento` | `id_estacionamento_aeronaves_configuracao` | texto | Identificador da configuração de estacionamento de aeronaves. | — | — |
| `codigo_posicao_estacionamento` | `id_estacionamento_aeronaves_posicao` | texto | Identificador da posição de estacionamento de aeronaves. | — | — |
| `identificacao_posicao` | `nm_identificacao` | texto | Designação da posição de estacionamento (`01`, `A3`...); os zeros à esquerda são parte do valor. | — | — |
| `sistema_orientacao_estacionamento` | `nm_sistema_orientacao_estacionamento` | texto | Sistema de auxílio visual ao posicionamento da aeronave no estacionamento; vale `Não existente` quando informado. | — | — |
| `codigo_referencia_aeronave_critica` | `nm_codigo_referencia` | texto | Código de referência da aeronave crítica da posição (`C`, `B`, `4C`...). | — | — |
## No lake

- Dataset `anac/aero-posicoes-estacionamento`, sem partições; um Parquet por arquivo de origem.
- O conversor lê o JSON em linhas publicado junto, e não o CSV, porque o CSV da fonte não tem linha de cabeçalho. Sobre o JSON ele aplica o contrato de colunas: renomeia os campos, converte cada coluna para o tipo declarado e falha se aparecer uma coluna que o contrato não prevê.
- Todas as colunas ficam `string`: os identificadores são códigos, e `identificacao_posicao` preserva os zeros à esquerda (`01`).

O Parquet é tipado desde o contrato de colunas (`schema_version` 2) e os nomes das colunas mudaram em relação ao lake anterior (por exemplo, `id_aerodromo` virou `codigo_aerodromo`, `id_estacionamento_aeronaves_posicao` virou `codigo_posicao_estacionamento`, `nm_identificacao` virou `identificacao_posicao`, `nm_sistema_orientacao_estacionamento` virou `sistema_orientacao_estacionamento` e `ConjuntoDado` virou `nome_conjunto_dado`). O mapa completo de renomeações está no CHANGELOG do fetcher. Quem lê o lake antigo precisa reconstruir a fonte do zero: reconverter por cima dos arquivos antigos não basta.

## Cuidados de uso

- **Identificadores como texto.** `codigo_*` e `identificacao_posicao` ficam como texto, sem perder zeros à esquerda; não os some nem os converta para número.
- **Leitura pelo JSON.** O CSV da fonte é publicado sem linha de cabeçalho; por isso o lake é construído a partir do JSON, que traz os nomes dos campos.
- **Rótulos fixos.** `mcda` vale `Aeródromos` em todas as linhas, e `nome_conjunto_dado` traz o nome do conjunto de origem na ANAC.
- **Cadastro vigente.** O arquivo é a fotografia atual do cadastro; o lake guarda só a conversão mais recente.

## Exemplos

Posições de estacionamento por aeródromo, dos aeródromos com mais posições:

```python
import duckdb

duckdb.sql("""
    SELECT codigo_aerodromo,
           count(DISTINCT codigo_posicao_estacionamento) AS posicoes
    FROM read_parquet('lake/anac/aero-posicoes-estacionamento/*.parquet')
    GROUP BY ALL ORDER BY posicoes DESC LIMIT 10
""").show()
```

## Referências

- Página do conjunto de dados: https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/aerodromos/aerodromos-publicos-posicoes-de-estacionamento
- Servidor de dados abertos da ANAC: https://sistemas.anac.gov.br/dadosabertos/
