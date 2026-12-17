# anac-fetcher: Coletor de dados abertos da ANAC

![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg?style=flat-square) ![Python](https://img.shields.io/badge/python-3.12+-blue.svg?style=flat-square)

Utilitário de linha de comando para baixar dados públicos da [ANAC](https://www.gov.br/anac/) (Agência Nacional de Aviação Civil): voos regulares (VRA), dados estatísticos do transporte aéreo, percentuais de atrasos e cancelamentos, cadastro de aeronaves (RAB), drones (SISANT), empresas aéreas, movimentação aeroportuária, tarifas aéreas de passageiros (portal DataSAS), ocorrências e recomendações de segurança aeronáutica, e infraestrutura de aeródromos. Descobre datasets a partir de um catálogo declarativo e faz o download organizado por grupo, com manifestos de proveniência via `quantilica-core`.

Para a documentação completa, consulte a [Documentação Oficial do Quantilica](https://docs.quantilica.com).
## Instalação

Pela CLI unificada (recomendado):

```bash
quantilica install anac
# com o extra de análise (comandos convert e pipeline):
quantilica install anac --extra analysis
```

Como biblioteca num projeto, a partir do índice próprio (este pacote não é publicado no PyPI):

```bash
uv add anac-fetcher --index https://index.quantilica.com/simple/
# com o extra de análise:
uv add 'anac-fetcher[analysis]' --index https://index.quantilica.com/simple/
```

**Requisitos:** Python 3.12+

## Uso

### Listar os datasets disponíveis

```bash
anac-fetcher list
```

### Sincronizar (baixar) datasets

```bash
# Baixar todos os grupos
anac-fetcher sync

# Baixar grupos específicos
anac-fetcher sync vra rab -o ./dados/anac

# Baixar todos os grupos de aeródromos de uma vez
anac-fetcher sync aerodromos

# Listar os arquivos que seriam baixados, sem baixar
anac-fetcher sync --dry-run
```

O `sync` baixa em paralelo (`--workers`, padrão 4) e pula o que já está
atualizado. Falhas pontuais (404 de formatos que não existem
para aquele mês) não interrompem a sincronização e aparecem no resumo final —
rode `sync` de novo para tentar só o que faltou. Os meses recentes que a ANAC
ainda pode não ter publicado (os dois últimos do `vra` e de `atrasos-cancelamentos` e,
na movimentação aeroportuária, os posteriores ao último confirmado, até 18 meses
para trás) levam a marca `pending_publication` no catálogo: com o
`quantilica-cli` 0.30.0 ou mais novo, o 404 deles conta como "ainda não
publicado" e não altera o código de saída. O plugin como um todo pede o
`quantilica-cli` 0.30.2 ou mais novo (as opções `probe_*` da sondagem de
frescor); com um host mais antigo ele não carrega e diz isso. O descarte de
cópia regerada sem mudança (ver o CHANGELOG) pede a 0.33.0, por causa do gancho
`download_skip_reason`; com a 0.30.2 a 0.32.x o plugin funciona, sem o descarte. Na movimentação o catálogo vai até o
mês corrente sem ninguém editar nada; um mês com mais de 18 meses sem publicação
volta a dar erro. `discover` acusa o que o catálogo não coleta, inclusive arquivo publicado com nome fora do padrão (`unclassified`).

Grupos disponíveis:

- `vra` (Voo Regular Ativo) · `atrasos-cancelamentos` (percentuais de
  atrasos e cancelamentos, desde 2000) · `dados-estatisticos` (dados
  estatísticos do transporte aéreo)
- `rab` (Registro Aeronáutico Brasileiro) · `drones` (cadastro de drones —
  SISANT, snapshot + histórico mensal desde 2022-08) · `empresas-aereas`
  (empresas aéreas nacionais)
- `ocorrencias` (Ocorrências Aeronáuticas — CENIPA) ·
  `recomendacoes-seguranca` (recomendações de segurança aeronáutica)
- `movimentacao-aeroportuaria` (movimentação de passageiros, carga e
  aeronaves por aeroporto, desde 2019 — apenas CSV, o JSON mensal é muito
  volumoso; a pasta de 2019 também publica `Movimentacoes_Aeroportuarias_201912.csv.csv`,
  coletado com esse nome como arquivo à parte, que fica só no acervo bruto e não
  entra na conversão: são as mesmas linhas de 2022-08 publicadas com outro nome
  na pasta de 2019)
- `tarifas-aereas-domesticas` (tarifas de passagem em voos domésticos, desde
  2002-01) · `tarifas-aereas-internacionais` (voos internacionais, 2015-06 a
  2025-12), agrupáveis via `tarifas`: vêm do portal DataSAS
  (`sas.anac.gov.br`), que não tem endereço por arquivo (ver abaixo)
- grupos de aeródromos (`aero-lista-publicos`, `aero-caracteristicas`,
  `aero-pistas-pouso`, `aero-pistas-taxi`, `aero-patio`,
  `aero-posicoes-estacionamento`, `aero-helipontos-publicos`,
  `aero-excluidos`, `aero-seguranca`, `aero-lista-privados`,
  `aero-helideck`, `aero-heliponto-privado`, `aero-pzr`,
  `aero-plano-diretor`), agrupáveis via `aerodromos`

Use `anac-fetcher list` para ver os nomes canônicos e aliases.

#### Tarifas de passagem (portal DataSAS)

As tarifas aéreas de passageiros não estão no servidor de dados abertos: ficam no
portal DataSAS, um formulário (tema, ano, grade de arquivos, ZIP) sem URL por
arquivo. O catálogo traz um endereço sintético estável por mês (tema, ano e mês) e
o fetcher resolve o nome do arquivo pela grade do portal (a ANAC nem sempre segue o
padrão: em 2026-05 o arquivo é `202605 (1).CSV`). O `sync` e o `check` usam a data e
hora do arquivo na grade como data de frescor (não há `Last-Modified`), abrem o ZIP
e gravam o CSV extraído; uma reescrita sem mudança de conteúdo não vira versão
nova. O portal recebe no máximo uma requisição por segundo e duas conexões, e uma
listagem por ano e por execução.

- O mês corrente e os três anteriores das domésticas levam `pending_publication`:
  se a grade ainda não os traz, a entrada é pulada sem erro. Um mês mais antigo
  ausente da grade, ou um ano que o tema não oferece, é erro (o portal devolveria o
  primeiro ano sem avisar).
- Na grade das internacionais, 63 meses (2011 a 2014, 2015 menos junho e quatro
  meses de 2016) não têm arquivo de verdade: o portal entrega um ZIP vazio. Ficam
  fora do catálogo (117 arquivos, de 2015-06 a 2025-12).
- O cabeçalho do CSV mudou ao longo do tempo (`ANO;MES;...` e
  `nr_ano_referencia;...`); o conversor aceita os dois, decide o separador decimal
  por arquivo e grava `nr_tarifa` como decimal de 2 casas e `nr_assentos` como
  inteiro. Um cabeçalho novo ou um valor fora do formato recusa o mês.

### Converter para Parquet

Após o `sync`, os dados brutos podem ser convertidos para Parquet (requer o
extra `[analysis]`):

```bash
# Converter todos os grupos (sem --lake, usa QUANTILICA_LAKE_DIR)
anac-fetcher convert -i ./dados/anac --lake ./lake

# Converter grupos específicos (aceita aliases)
anac-fetcher convert -i ./dados/anac --lake ./lake --dataset ocorrencias --dataset vra

# Pipeline completo: sync + convert dos grupos escolhidos
anac-fetcher pipeline ocorrencias -o ./dados/anac --lake ./lake
```

A conversão é **idempotente** (pula o que já foi convertido), lê CSV/XLS/XLSX/JSON
(com preâmbulo "Atualizado em:" e separador auto-detectados, linhas ragged
truncadas) e injeta a proveniência do `DownloadManifest` nos metadados do
Parquet (`quantilica.*`). Grupos-chave (`ocorrencias`, `recomendacoes-seguranca`,
`vra`, `aero-lista-publicos`, `tarifas-aereas-domesticas` e
`tarifas-aereas-internacionais`) têm `DataContract` de validação aplicado.

### Integração com `quantilica-cli`

Se o `quantilica-cli` estiver instalado no mesmo ambiente, o `anac-fetcher` é
detectado automaticamente como plugin:

```bash
quantilica anac list
```

## API Python

```python
from anac_fetcher.catalog import list_datasets

for entry in list_datasets(group="vra"):
    print(entry["id"], entry["url"])
```

## Desenvolvimento

```bash
git clone https://github.com/Quantilica/anac-fetcher.git
cd anac-fetcher
uv sync --group dev
uv run ruff check src/ tests/
uv run pytest
```

## Licença

MIT — veja [LICENSE](LICENSE).
