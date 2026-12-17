---
dataset:
  id: aero-helideck
  fonte: anac
  titulo: "Aeródromos privados: helidecks"
  resumo: "Helidecks cadastrados, com código OACI, CIAD, altitude, resistência, maior helicóptero a operar e portaria de registro."
  orgao: Agência Nacional de Aviação Civil (ANAC)
  pagina_oficial: https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/aerodromos/lista-de-aerodromos-privados-v2
  licenca: "Não informada pela fonte: as páginas de metadados da ANAC não trazem licença (conferido em 2026-11-15)."
  periodicidade: "aproximadamente a cada 40 dias"
  cobertura: {inicio: "2026-11", fim: "em-curso"}
  unidade: "um helideck"
  granularidade: {espacial: "Brasil (aeródromo)", temporal: "cadastro vigente (sem série)"}
  formato_bruto: "CSV (e JSON e XLS) `Helidecks`, separador ponto e vírgula"
  lake: {estado: convertido, particoes: [], chave: [codigo_ciad], colunas: 9}
  dados_pessoais: nenhum
  eras: []
  revisado_em: '2026-12-17'
  versao_fetcher: 0.12.6
---

# Aeródromos privados: helidecks

## Resumo

Helidecks cadastrados, com código OACI, CIAD, altitude, resistência, maior helicóptero a operar e portaria de registro. Por ser um conjunto sem série, a cobertura registra a data da coleta.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `anac/aero-helideck` |
| Órgão | Agência Nacional de Aviação Civil (ANAC) |
| Página oficial | https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/aerodromos/lista-de-aerodromos-privados-v2 |
| Licença | Não informada pela fonte: as páginas de metadados da ANAC não trazem licença (conferido em 2026-11-15). |
| Periodicidade | aproximadamente a cada 40 dias |
| Cobertura | 2026-11 a em-curso |
| Unidade (uma linha) | um helideck |
| Granularidade | espacial: Brasil (aeródromo); temporal: cadastro vigente (sem série) |
| Formato bruto | CSV (e JSON e XLS) `Helidecks`, separador ponto e vírgula |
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
- Conferido em 2026-11-15: 208 linhas e 9 colunas.

## Conteúdo

Cada linha é um helideck cadastrado. A amostra de 2026-11-15 tinha 208 linhas. As 9 colunas são: `codigo_icao`, `codigo_ciad`, `nome_aerodromo`, `numero_portaria_registro` e `url_portaria` (texto); `altitude_m` (metros), `resistencia_t` (toneladas) e `comprimento_maior_helicoptero_m` (metros), todas float64; e `data_validade_cadastro` (data).

## Variáveis

As descrições vêm da página de metadados do conjunto no portal da ANAC (9 de 9 colunas); as demais ficam como "Sem descrição oficial".

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `codigo_icao` | `CÓDIGO OACI` | texto | Código OACI (ICAO) de quatro letras do aeródromo, usado internacionalmente. Os helidecks (plataformas marítimas) têm códigos iniciados por `9`. | — | — |
| `codigo_ciad` | `CIAD` | texto | CIAD, o Código de Identificação do Aeródromo da ANAC: a sigla da UF e um número sequencial de quatro dígitos (`SP0001`). | — | — |
| `nome_aerodromo` | `NOME` | texto | Denominação do helideck (plataforma ou unidade marítima). | — | — |
| `altitude_m` | `ALTITUDE` | número | Altitude do ponto de referência mais elevado da área de pouso, em metros. | m | — |
| `resistencia_t` | `RESISTÊNCIA` | número | Capacidade de suporte do helideck, notificada pelo peso máximo permitido do helicóptero, em toneladas. | t | — |
| `comprimento_maior_helicoptero_m` | `COMPRIMENTO DO MAIOR HELICÓPTERO A OPERAR` | número | Maior dimensão do maior helicóptero cuja operação é prevista no helideck, em metros. | m | — |
| `data_validade_cadastro` | `VALIDADE DO CADASTRO` | data | Data de validade do cadastro do helideck; sem valor quando a ANAC publica o texto `null`. | — | — |
| `numero_portaria_registro` | `PORTARIA DE REGISTRO` | texto | Número da última portaria de cadastro do helideck dentro da validade (`PA2024-13.947`); sem valor quando a ANAC publica o texto `null`. | — | — |
| `url_portaria` | `LINK PORTARIA` | texto | Endereço (URL) do documento no sistema Pergamum da ANAC. Sem valor quando a ANAC publica o texto `null`. | — | — |
## No lake

- Dataset `anac/aero-helideck`, sem partições; um Parquet por arquivo de origem.
- O conversor lê o CSV publicado e aplica o contrato de colunas: renomeia os cabeçalhos da fonte, converte cada coluna para o tipo declarado e falha se aparecer uma coluna que o contrato não prevê.
- Os tipos vêm do contrato: `altitude_m`, `resistencia_t` e `comprimento_maior_helicoptero_m` viram float64 (a fonte usa vírgula como separador decimal); `data_validade_cadastro` vira `date` (dia/mês/ano); códigos, nome e portaria ficam `string`.

O Parquet é tipado desde o contrato de colunas (`schema_version` 2) e os nomes das colunas mudaram em relação ao lake anterior (por exemplo, `CÓDIGO OACI` virou `codigo_icao`, `ALTITUDE` virou `altitude_m`, `RESISTÊNCIA` virou `resistencia_t`, `COMPRIMENTO DO MAIOR HELICÓPTERO A OPERAR` virou `comprimento_maior_helicoptero_m` e `VALIDADE DO CADASTRO` virou `data_validade_cadastro`). O mapa completo de renomeações está no CHANGELOG do fetcher. Quem lê o lake antigo precisa reconstruir a fonte do zero: reconverter por cima dos arquivos antigos não basta.

## Cuidados de uso

- **Números e datas tipados.** Altitude, resistência e comprimento chegam como float64 e a validade como `date`; é possível filtrar e ordenar sem converter. O sufixo da unidade fica no nome da coluna (`_m` para metros, `_t` para toneladas).
- **Cadastros vencidos.** `data_validade_cadastro` permite achar helidecks com o cadastro vencido; datas passadas não indicam, por si só, que o helideck deixou de operar.
- **Cadastro vigente.** O arquivo é a fotografia atual do cadastro; o lake guarda só a conversão mais recente.

## Exemplos

Helidecks com cadastro vencido, do maior para o menor helicóptero que podem receber:

```python
import duckdb

duckdb.sql("""
    SELECT codigo_ciad, nome_aerodromo, data_validade_cadastro,
           comprimento_maior_helicoptero_m
    FROM read_parquet('lake/anac/aero-helideck/*.parquet')
    WHERE data_validade_cadastro < current_date
    ORDER BY comprimento_maior_helicoptero_m DESC NULLS LAST
""").show()
```

## Referências

- Página do conjunto de dados: https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/aerodromos/lista-de-aerodromos-privados-v2
- Servidor de dados abertos da ANAC: https://sistemas.anac.gov.br/dadosabertos/
