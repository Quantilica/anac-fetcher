# anac-fetcher: Coletor de dados abertos da ANAC

![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg?style=flat-square) ![Python](https://img.shields.io/badge/python-3.12+-blue.svg?style=flat-square)

Utilitário de linha de comando para baixar dados públicos da [ANAC](https://www.gov.br/anac/) (Agência Nacional de Aviação Civil): voos regulares (VRA), dados estatísticos do transporte aéreo, percentuais de atrasos e cancelamentos, cadastro de aeronaves (RAB), drones (SISANT), empresas aéreas, movimentação aeroportuária, tarifas aéreas de passageiros, resumo anual e microdados das estatísticas do transporte aéreo e voos em frequências (portal DataSAS), ocorrências e recomendações de segurança aeronáutica, e infraestrutura de aeródromos. Descobre datasets a partir de um catálogo declarativo e faz o download organizado por grupo, com manifestos de proveniência via `quantilica-core`.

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
`quantilica-cli` 0.33.0 ou mais novo (o gancho `download_skip_reason`, do
descarte de cópia regerada sem mudança e das tarifas do DataSAS; as opções
`probe_*` vêm da 0.30.2 e a lista de falhas do plano da 0.31.0); com um host mais
antigo ele não carrega e diz isso. Na movimentação o catálogo vai até o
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
- `dados-estatisticos-resumo-anual` (as estatísticas do transporte aéreo por
  ano, de 2000 em diante: o mesmo conteúdo de `dados-estatisticos`) ·
  `dados-estatisticos-microdados-basica` e
  `dados-estatisticos-microdados-combinada` (microdados por etapa de voo, um
  arquivo por mês desde 2000-01; apelido `microdados` para as duas) ·
  `registro-servicos-aereos-frequencias` (voos em frequências do registro de
  serviços aéreos, um arquivo por dia desde 2024-01-01): também vêm do portal
  DataSAS; apelidos `resumo-anual` e `voos-frequencias`, e `datasas` para tudo o que
  vem do portal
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

#### Demais temas do DataSAS: resumo anual, microdados e voos em frequências

Os três temas usam o mesmo cliente do portal e o mesmo fluxo das tarifas (grade,
data da grade como frescor, ZIP extraído, bruto que nunca é sobrescrito). O que cada
um tem de próprio:

- **Resumo anual** (`dados-estatisticos-resumo-anual`): um CSV por ano (latin-1).
  Tem os mesmos 38 campos e os mesmos valores do `Dados_Estatisticos.csv` dos dados
  abertos (`dados-estatisticos`), dividido por ano: é redundante com ele. O
  `BASE_10_ANOS.ZIP` da grade (a união de 2016 a 2026) não é coletado.
- **Microdados** (`dados-estatisticos-microdados-basica` e `-combinada`): um ZIP por
  mês, que o portal entrega dentro de outro ZIP; o fetcher guarda o ZIP interno, com
  o `.txt` delimitado (latin-1). Cada tabela tem esquema próprio (111 e 90 colunas).
  Um mês pesa de 5 a 9 MB zipado e de 60 a 175 MB depois de extraído.
- **Voos em frequências** (`registro-servicos-aereos-frequencias`): um CSV por dia
  (cerca de 20 MB), o retrato do registro de serviços aéreos naquele dia. O
  catálogo começa em **2024-01-01**: a grade lista 2018 em diante, mas o portal
  entrega arquivos vazios até 2023-12-31. O catálogo vai até ontem (o arquivo de
  hoje muda durante o dia). A grade repete nomes (versões regeradas do mesmo dia): o
  fetcher escolhe a linha de tamanho não zero e data mais recente.
- **Arquivo vazio na fonte** (só nos voos em frequências): o portal entrega, para
  alguns dias (por exemplo, todo o período de 2025-02-15 a 2025-06-12), um ZIP sem
  nenhum membro. O fetcher confirma com uma segunda
  tentativa, registra uma marca no acervo (o arquivo de metadados, sem dado), avisa
  e não baixa o dia de novo antes de 30 a 36 dias (o prazo varia com o dia, para as
  marcas não vencerem juntas; `--force` confere na hora). Um dia com menos de 7
  dias de idade que vem vazio não vira marca (pode ser atraso): fica para a próxima
  execução. Se o dia já tinha versão com dado e a fonte passa a entregar vazio, o
  aviso fala em retrocesso e o dado segue vigente. No
  `check`, o dia vem como indisponível (`source-empty`). Nos outros temas, um arquivo
  vazio é erro.
- **Carga em fatias:** a carga inicial dos conjuntos grandes pode ser feita por ano
  ou por mês, escrevendo o período depois do grupo:
  `anac-fetcher sync registro-servicos-aereos-frequencias@2024 -o ./dados/anac`
  (ou `@2024-06` e, nos voos em frequências, `@2024-06-15`; vale para o apelido,
  `microdados@2019`, e para o `check` e o `--dry-run`). Sem período, o `sync` do grupo baixa o catálogo inteiro.
- **Execução padrão:** o `sync`, o `check` e o `--dry-run` sem grupos **não incluem**
  os grupos do portal DataSAS (tarifas, resumo anual, microdados e voos em
  frequências), porque a carga inicial deles é de milhares de arquivos. Para
  carregá-los, nomeie o grupo, o apelido (`datasas`, `tarifas`) ou o período; para
  tê-los também na execução padrão, defina `ANAC_DATASAS_PADRAO=1` no ambiente.

Ordem de grandeza da carga inicial (1 requisição por segundo, uma sessão): resumo
anual, 27 arquivos de cerca de 10 MB (alguns minutos); microdados, 640 arquivos de
5 a 9 MB zipados, cerca de 4,5 GB (de 1 a 1,5 hora); voos em frequências, cerca de
1.080 arquivos de 15 a 25 MB, cerca de 22 GB (de 1,5 a 2 horas).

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
`vra`, `aero-lista-publicos`, `tarifas-aereas-domesticas`,
`tarifas-aereas-internacionais`, o resumo anual, os dois microdados e os voos em
frequências) têm `DataContract` de validação aplicado. Os temas do DataSAS são
tipados (inteiros, decimais, datas e horas), com validação estrita: um valor que não
cabe no tipo, um cabeçalho novo ou um ano e mês diferentes dos do nome do arquivo
recusam o arquivo. Os voos em frequências são lidos dia a dia (um Parquet por mês,
com um membro por dia; só o dia novo ou alterado é relido): o pico medido é de
cerca de 1,3 GB num mês de 30 dias com 65 mil linhas por dia, e de 0,35 GB num dia
(a memória cresce com o mês, não com o ano).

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

## Contrato de colunas do lake

O Parquet do lake é **tipado** e tem nomes descritivos em português (`ICAO Empresa Aérea` → `codigo_icao_empresa`; `Partida Real` → `data_hora_partida_real`; `NR_PMD` → `peso_maximo_decolagem_kg`). Cada dataset tem um contrato de colunas, o arquivo `contratos/<dataset_id>.columns.toml` empacotado com o fetcher e lido por `anac_fetcher.lake.contrato(dataset_id)`. Ele é a fonte única de nomes e tipos: diz o nome da coluna no lake, o nome na fonte de cada era, o tipo, a descrição e a unidade que alimentam a documentação. O rodapé do Parquet registra `quantilica.schema_version`, `quantilica.contract.version` e a contagem de valores que viraram nulo por falha de conversão (`quantilica.cast_nulls`).

- Datas viram `date`, instantes viram `timestamp` (horário de Brasília sem fuso, ou UTC onde a fonte traz o fuso), horas viram `time`, contagens viram inteiro, medidas viram `float64`, tarifas viram `decimal(12,2)` e códigos e identificadores ficam como texto.
- Uma coluna da fonte que o contrato não declara **faz a conversão do arquivo falhar**, com o nome da coluna na mensagem: declare-a no contrato (e suba `contract_version`) antes de reconverter.
- Um valor que não converte para o tipo derruba o arquivo quando passa de 0,1% das linhas; abaixo disso vira nulo e é contado no rodapé.
- Mudar o contrato (versão ou conteúdo) faz o próximo `convert` reconverter os arquivos, sem `--force`.
- O que o motor ainda não lê fica como texto, com a nota na descrição da coluna: coordenadas em graus, minutos e segundos, números com sufixo de unidade (`18 m`), datas `ddmmaaaa` do RAB e datas com ponto final (`2019-02-01 00:00:00.`).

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
