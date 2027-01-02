# Changelog

Todas as mudanças notáveis deste projeto serão documentadas neste arquivo.

O formato segue [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/),
e este projeto adere ao [Semantic Versioning](https://semver.org/lang/pt-BR/).

## [1.0.2] - 2027-01-01

### Alterado

- **Páginas próprias para `drones-atual` e `rab-atual`** (`docs/datasets/`), com título, resumo, colunas e esquema de referência dos dois cadastros vigentes, antes descritos só nas páginas de `drones` e `rab`. Nada muda no conversor: os dois seguem fora de `datasets()`, e o teste de documentação passa a cobri-los. A página de `rab` deixa de dizer que `rab-atual` tem 50 colunas; são as 37 que o arquivo da fonte traz.

### Removido

- Código interno sem chamador sai: `plugin._resolve_groups` e `reader._DECOMPRESSIBLE`. Nada muda nos comandos, no catálogo nem no que chega ao lake.

## [1.0.1] - 2027-01-01

### Alterado

- O saneamento dos nomes de coluna passa a vir do `quantilica-analytics`; o que chega ao lake não muda. O extra `analysis` passa a exigir `quantilica-analytics>=0.32.0`.

## [1.0.0] - 2027-01-01

### Alterado

- **O que era cópia local passa a vir do `quantilica-core` e do `quantilica-analytics` (kit do fetcher).** `cli.py` usa `load_host_app`/`standalone_main`; o `convert` do plugin vem de `lazy_lake_convert`; o `ConvertResult` local dá lugar ao de `quantilica.analytics.lake`. Os testes de molde (identidade, CLI autônoma, `convert` sem o extra e documentação) viram uma classe de `quantilica.core.testing`; o que é próprio da fonte continua nos testes daqui. Nada muda na saída dos comandos; a CLI autônoma deixa de alterar `sys.argv`. O piso sobe para `quantilica-core>=0.45.0`.

### Removido

- **Conversão antiga para Parquet, sem uso desde que o lake passou a ler o contrato de colunas.** Saem `wrangling.convert_one`, `wrangling.convert_group` e `wrangling.extract_schema`; o módulo `anac_fetcher.contracts` (`CONTRACTS`, os `DataContract` em Python); e, em `anac_fetcher.reader`, `write_parquet` e `provenance_metadata`. **Quebra a API pública** para quem importava esses nomes de fora do pacote: use `anac_fetcher.lake.converter` (`anac-fetcher convert`). O Parquet do lake não muda: `wrangling.spec_for`, `DEFAULT_SPEC`, `PROCESSING_SPECS` e `ContractError` seguem em `anac_fetcher.wrangling`, que deixa de exigir o extra `analysis`.

## [0.16.0] - 2026-12-30

### Alterado

- **BREAKING: `rab` e `rab-atual`: as datas de validade e de venda passam a `date`, cada uma com o texto original ao lado (contrato em versão 5; exige `quantilica-analytics>=0.28.0`).** O conversor copia a coluna da fonte antes de lê-la, então a sigla e o valor que não é data nunca se perdem (o conversor só lê; o texto fica exatamente como a ANAC publica). Mudam os nomes:

  | Coluna do lake anterior | Agora |
  |---|---|
  | `validade_cva` (texto) | `data_validade_cva` (`date`) **e** `texto_data_validade_cva` (texto, o valor que `validade_cva` tinha) |
  | `validade_ca` (texto) | `data_validade_ca` (`date`) **e** `texto_data_validade_ca` (texto, o valor que `validade_ca` tinha) |
  | `texto_data_venda` (texto) | `data_venda` (`date`, nova) e `texto_data_venda` (igual) |

  Quem lia `validade_cva` ou `validade_ca` precisa trocar o nome (`texto_data_validade_*` para o texto, `data_validade_*` para a data); o lake só muda na reconstrução de `rab` e `rab-atual`. O mapa de renomeação para o catálogo do portal é `validade_cva` para `texto_data_validade_cva` e `validade_ca` para `texto_data_validade_ca`.
  - **Formatos (medidos em todos os 118 meses do histórico, 3.590.969 linhas; o cadastro vigente, 35.296 linhas, tem só `ddmmaaaa` e `ddmmaa`):** valores lidos por formato no histórico.

    | Formato | `data_validade_ca` | `data_validade_cva` | `data_venda` |
    |---|---|---|---|
    | `ddmmaaaa` | 1.347.962 | 1.338.638 | 37.348 |
    | `ddmmaa` | 543.782 | 461.275 | 1.096 |
    | `dmmaaaa` | 184.551 | 180.930 | 0 |
    | `dmmaa` | 48.118 | 70.332 | 0 |
    | `aaaa-mm-dd 00:00:00` | 331.476 | 286.439 | 0 |
    | `dd/mm/aaaa` | 0 | 39.279 | 0 |
  - **`dmmaa` (cinco dígitos) foi declarado, e não deixado nulo.** Os dois levantamentos divergiam; a contagem é: 48.118 valores em `validade_ca` e 70.332 em `validade_cva`. Em todos o mês, lido como `dmmaa` (dia de um dígito), fica entre 01 e 12; lidos como `ddmaa` (mês de um dígito), só 44% (CA) e 52% (CVA) seriam datas possíveis, e o resto não existe. Para os que as duas leituras permitem (960 aeronaves-valor no CA, 783 no CVA), a mesma aeronave aparece em outro mês do lake com a data completa: bate com `dmmaa` em 778 (CA) e 772 (CVA) e com `ddmaa` em nenhum (os demais não têm outro mês com a data completa). A planilha perdeu o zero à esquerda do dia, como já se via nos de sete dígitos (`dmmaaaa`, 25% deles também valeriam como `ddmaaaa`; a mesma conferência dá 1.859 contra 2).
  - **`pivo_ano`: 40 nas validades, 30 na venda.** Em `ddmmaa` e `dmmaa` as validades só têm ano 00 a 24 (CA) ou 00 a 19 (CVA) e 46 a 99, e a faixa 25 a 45 está vazia; as validades completas vão de 1946 a 2035, com raras exceções (1899, 1900, 2044, 2099). Com 40, até 39 é 20aa (cobre o futuro visto até 2035) e a partir de 40 é 19aa (1946 em diante); qualquer pivô entre 25 e 46 dá o mesmo resultado em todo o lake. Na venda só há ano 00 a 09 e 67 a 99, e 30 fica no meio do vazio.
  - **Sentinelas:** `ABORDO` e `RESRAB` (CA); `ABORDO`, `Abordo`, `ISENTA` e `ISENTO` (CVA): ficam nulas, não contam como falha, e o texto fica na coluna `texto_data_*`.
  - **Falhas contadas** (`quantilica.cast_nulls`, nada é adivinhado): `data_validade_ca` 3.121 (0,13% dos 2.459.010 valores tentados; `TPP`, `TPR`, `TPX`, `SAE-XX`, `RESRA`, `DSENTA`...), `data_validade_cva` 21.145 (0,88% de 2.398.038; 20.586 são anos soltos de quatro dígitos de 2017-11, mês em que a fonte desloca as colunas: não são `mmaa`), `data_venda` 8 em 38.452 (`29022026`, `20252026`, o ano `0205`: o motor recusa o ano de três dígitos). Em 2017-11 as duas colunas de validade falham por inteiro e em 2020-04 em 1,7% (CVA) e 1% (CA), de novo colunas deslocadas na fonte; nos outros 116 arquivos as falhas são no máximo 0,03%. Por isso `max_invalid_frac = 1` nas duas validades (sem teto); em `data_venda` vale o padrão 0,001.
  - Prova com o dado real: os 118 meses do bruto convertidos de novo (161 s, 0,7 GB de memória máxima) dão as mesmas linhas, as colunas não tocadas idênticas e o texto original idêntico ao do lake anterior; cada data bate com uma leitura independente dos seis formatos; as falhas contadas no rodapé batem com a contagem.
- Coluna de data com texto original: `anac_fetcher.preparo.preservar_texto_original` e `TEXTO_ORIGINAL` (o contrato não aceita duas colunas com o mesmo `nome_na_fonte`; a cópia leva o rótulo `<cabeçalho> (texto original)`).
- O piso do `quantilica-analytics` do extra `analysis` sobe para 0.28.0 (formatos `dmmaa` e `ddmmaa` com `pivo_ano` em lista).
- Esquema de referência e página de `rab` regerados do lake inteiro (118 arquivos); os períodos das colunas passam a ser os reais.

## [0.15.0] - 2026-12-28

### Alterado

- **Coordenadas em graus, minutos e segundos viram graus decimais (`float64`).** O motor de conversão passou a ler `23°29'06,0"S` (formatos `dms_lat` e `dms_lon`, WGS84, sul e oeste negativos; falha de cast se a linha não tiver hemisfério, sair da faixa ou vier fora da gramática). Contratos em versão 3:
  - `aero-excluidos`, `aero-helipontos-publicos` e `aero-caracteristicas`, que só trazem a coordenada em graus, minutos e segundos: `latitude_dms` e `longitude_dms` (texto) viram `latitude` e `longitude` (`float64`, graus decimais, os nomes do glossário). No `aero-caracteristicas`, as 205 linhas sem coordenada ficam nulas e duas (`GO0223`, `MG0369`) trazem o marcador de posição desconhecida `00°00'00,0"S` e `000°00'00,0"W`, que também ficam nulas (veja Corrigido).
  - `aero-lista-publicos`, `aero-lista-privados` e `aero-heliponto-privado`, que já traziam a coordenada decimal: `latitude` e `longitude` seguem sendo as colunas decimais da fonte (`LATGEOPOINT` e `LONGEOPOINT`); `latitude_dms` e `longitude_dms` mantêm o nome, mas passam de texto a `float64` (a mesma posição lida do texto em graus, minutos e segundos). Em `aero-lista-publicos` os dois pares batem a menos de 0,000001 grau; nos outros dois, a menos de cerca de 1 segundo de arco, porque a decimal da fonte vem com poucas casas. Uma linha de `aero-lista-privados` (`GO0381`) tem na fonte o texto `047°04'39,42"E` e a decimal `47,2108333`, que discordam entre si; as duas ficam como a fonte as escreveu.
  - Conferido no bruto vigente de cada dataset (e na leitura de cada coordenada pelo conversor): nenhuma falha de cast em `aero-excluidos` (63 linhas), `aero-helipontos-publicos` (6), `aero-caracteristicas` (6.881), `aero-lista-publicos` (496), `aero-lista-privados` (3.968) e `aero-heliponto-privado` (1.629). O hemisfério `E` aparece em 36 ocorrências de `GO0381` nos 101 arquivos históricos de `aero-lista-privados` (uma linha só, repetida) e em nenhum outro valor dos seis datasets.
- **`aero-caracteristicas`: altitude, comprimento e largura das pistas viram `float64` em metros.** A ANAC publica o número com o sufixo ` m` (`5 m`, `1030,8 m`, `18,5 m`) e `m` sozinho quando não há valor ou a pista não existe; o conversor remove o sufixo e o `m` sozinho vira nulo. `altitude` vira `altitude_m`, `comprimento_pista_N` vira `comprimento_pista_N_m` e `largura_pista_N` vira `largura_pista_N_m` (o padrão de `aero-lista-privados`). No arquivo vigente nenhum valor deixa de converter (1.258 nulos de altitude e 3.208 de comprimento e largura da pista 1, todos o `m` sozinho).
- **`recomendacoes-seguranca`: as quatro datas viram `date`.** A fonte escreve `AAAA-MM-DD 00:00:00.` (hora sempre zero, com ponto no fim), que o conversor passou a ler. `texto_data_ocorrencia`, `texto_data_recebimento_recomendacao`, `texto_data_prazo_resposta` e `texto_data_resposta` viram `data_ocorrencia`, `data_recebimento_recomendacao`, `data_prazo_resposta` e `data_resposta`. No arquivo vigente (3.334 linhas), nenhuma falha de cast e os nulos são só as linhas vazias da fonte (130, 346, 346 e 100).
- **`rab` (e `rab-atual`): `numero_motores` vira `int32`.** Nos 117 arquivos mensais e no cadastro vigente (3,6 milhões de linhas), o campo só traz dígitos e o texto `null` (nulo); nenhuma falha de cast. Contrato em versão 4. As demais colunas do `rab` seguem como texto (`tripulacao_minima`, `passageiros_maximo`, `assentos` e `ano_fabricacao` têm colunas deslocadas nos arquivos de 2017 e de 2020; as datas misturam formatos e palavras; `texto_data_venda` traz `ddmmaa` em cerca de 0,8% dos valores).
- A descrição de `dimensoes` (`aero-heliponto-privado` e `aero-helipontos-publicos`) passa a dizer o motivo de a coluna continuar em texto: alguns registros trazem duas medidas na mesma célula (`26 m x 19,5 m`).
- Quem lê o lake com esses nomes precisa reconstruir os seis datasets de aeródromos, o `recomendacoes-seguranca`, o `rab` e o `rab-atual`.
- **A coluna do contrato que a fonte não traz deixa de ser gravada como coluna nula** (`quantilica-analytics` 0.24.0): ela fica só em `quantilica.missing_columns`, no rodapé do Parquet ou no membro do arquivo agrupado. Muda o esquema de cada arquivo, não o conteúdo do que a fonte traz: `atrasos-cancelamentos` (o anexo II não tem `numero_voo`, o III não tem `descricao_empresa` nem `numero_voo`, na maioria dos meses), `rab` e `rab-atual` (11 a 17 colunas, conforme o mês), `aero-pzr`, `aero-plano-diretor` e `tarifas-aereas-internacionais`. Quem lê vários arquivos junta pelo nome (`union_by_name` no DuckDB, `scan_dataset` no Polars). O extra `analysis` passa a exigir `quantilica-analytics>=0.24.0` e o fetcher, `quantilica-core>=0.38.0`.
- O índice próprio do pacote passa a vir antes do PyPI na resolução do `uv`: o que o índice hospeda vem só dele (um homônimo registrado no PyPI não é escolhido) e o que ele não hospeda cai no PyPI.
- Publicação: a tag precisa ser a versão do `pyproject.toml` e a suíte (matriz completa, `pyright` bloqueante) tem de passar antes de compilar e publicar.
- CI: o push e o PR rodam Python 3.12 e 3.14 (a matriz completa, com o 3.13, fica na tag e no agendamento); o teste das menores versões das dependências diretas deixa de ser informativo e passa a reprovar; o `ruff` ganha teto de complexidade (o código que já passava do limite fica listado e a lista só diminui); os hooks de `pre-commit` e `pre-push` usam o `ruff` já instalado, sem `uv run`.
- Esquemas de referência (`docs/datasets/*.schema.json`) de `dados-estatisticos-microdados-basica`, `dados-estatisticos-microdados-combinada`, `registro-servicos-aereos-frequencias`, `tarifas-aereas-domesticas` e `tarifas-aereas-internacionais` regerados a partir do lake inteiro.

### Corrigido

- **`aero-caracteristicas`: o marcador de posição desconhecida não vira mais a coordenada `0,0`.** `GO0223` e `MG0369` trazem `00°00'00,0"S` e `000°00'00,0"W` na fonte, e a conversão as gravava como latitude 0,0 e longitude 0,0 (a "ilha nula", no Golfo da Guiné, longe do Brasil). `latitude` e `longitude` declaram esses textos como sentinelas, e a coordenada dessas duas linhas fica nula (207 nulos por coluna no arquivo vigente, contra 205); a posição real `00°00'09,0"N` de `AP0020` segue como número. Conferido nos 6 datasets de coordenada em graus, minutos e segundos, em todos os arquivos CSV do bruto: o marcador só existe em `aero-caracteristicas`. Contrato em versão 4; quem lê o lake precisa reconstruir o `aero-caracteristicas`.
- **`rab`: o ponto de milhar do peso máximo de decolagem não vira mais decimal.** A coluna `NR_PMD` traz `2.850`, `6.050` e `19.449` (peso em quilogramas com ponto de milhar) em parte das linhas; com `separador_decimal = "ambos"` eles viravam 2,85, 6,05 e 19,449 kg, sem registro em `cast_nulls` (cerca de 65 dos 35 mil registros do cadastro vigente). O conversor tira os pontos de um valor em grupos de exatamente três dígitos depois do ponto (`^\d{1,3}(\.\d{3})+$`: `2.850` vira 2850, `1.234.567` vira 1234567) antes de aplicar o contrato; `1,5`, `816,40`, `1967.5` e `5670` seguem como vinham. O mesmo vale para `rab-atual`; em `drones` não muda (lá `0.249` é 0,249 kg). `contract_version` do `rab` sobe para 3.
- **`empresas-aereas`: `cnpj` aceita letras e `cnpj`/`cep` não inventam código.** O `cnpj` usa `limpeza = "alfanumerico"` (o CNPJ alfanumérico da Receita Federal mantém as letras, em maiúsculas; antes as letras seriam descartadas), com `minimo = 11` (de 11 a 13 dígitos é zero à esquerda perdido; com menos vira nulo), e o `cep` usa `minimo = 7` (`28020` não vira `00028020`). Nos arquivos de 2026-09 a 2026-12 não há valor com menos que o mínimo: as únicas falhas continuam sendo 98 CNPJ de 15 dígitos. `contract_version` sobe para 4. Exige o `quantilica-analytics` com `limpeza = "alfanumerico"` e `minimo` (ainda não lançado; o piso de dependência sobe no release).
- **`drones` e `rab`: o mês corrente do histórico é `pending_publication`, e as funções que geram o histórico recebem `today`.** A ANAC regenera o arquivo do mês corrente toda madrugada (as versões de 01/11 e 02/12/2026 têm `Last-Modified` do próprio dia), e o do mês novo pode ainda não existir no dia 1, inclusive em 01/01/2027: esse 404 contava como erro. Agora o mês corrente leva a marca (404 é "ainda não publicado") e os anteriores seguem firmes: se a fonte parar de publicar, o 404 do mês anterior acusa. Isso cobre só o atraso de geração no começo do mês; os dias 4, 6 e 10 (`drones`) e 4, 3 e 2 (`rab`) de out, nov e dez/2026 são apenas as primeiras versões guardadas com arquivo de dados no bruto. `GROUPS_DRONES` e `GROUPS_RAB` continuam sendo montados na importação do módulo (com o relógio do momento da importação); o que muda é que a montagem aceita `today` e marca o mês corrente. Ids, URLs e extensões não mudam.
- **`registro-servicos-aereos-frequencias`: `data_hora_registro` aceita também o formato ISO.** Os arquivos de 2025-10 trazem `AAAA-MM-DD HH:MM:SS` em vez de `DD/MM/AAAA HH:MM:SS`; o contrato declara `formato = ["dmy_hms", "iso"]` e as duas grafias dão o mesmo instante (sem fuso, como a fonte).

## [0.14.1] - 2026-12-20

### Removido

- **Grupo e dataset `dados-estatisticos-resumo-anual` (tema 2 do portal DataSAS, apelido `resumo-anual`):** removido do catálogo, dos contratos, da conversão para o lake e da documentação por duplicar integralmente o conteúdo de `dados-estatisticos`. Arquivos brutos já coletados em uma pasta `dados-estatisticos-resumo-anual/` são preservados sem alteração e marcados pelo inventário do conversor (`LakeConverter.inventory`) como `gemeo`, evitando alertas de ausência de Parquet. O suporte genérico do cliente `anac_fetcher.datasas` a temas sem filtro de ano permanece inalterado.

### Corrigido

- **Lake: o Parquet do gêmeo de formato de uma versão anterior do bruto também é removido.** `_remove_format_twin_outputs` só apagava o Parquet cujo `origin_file` fosse exatamente um dos gêmeos vigentes. Se o conversor gravou o Parquet do CSV a partir de `...-csv@20261207.csv` (quando ainda preferia o CSV) e depois chegou `...-csv@20261214.csv` com o JSON preferido, o `origin_file` do Parquet antigo não estava entre os gêmeos vigentes, ele era pulado em silêncio e a auditoria o acusava como `origem_superada`. Agora a comparação é pela chave do arquivo de origem (sem extensão nem `@versão`), que tem de ser a do gêmeo; seguem exigidos o dono do rodapé, o `source_id` e o `dataset_id`, e o Parquet do formato preferido nunca é tocado.

## [0.14.0] - 2026-12-18

### Adicionado

- **Contrato de colunas por dataset** (`src/anac_fetcher/contratos/<dataset_id>.columns.toml`, empacotado com o fetcher e lido por `anac_fetcher.lake.contrato()`): nomes descritivos em português, nome na fonte de cada era, tipo, formato, descrição e unidade de todas as colunas dos 29 datasets. Os cadastros vigentes `drones-atual` e `rab-atual` usam o contrato de `drones` e de `rab` sob o próprio `id`. A tabela Variáveis das páginas em `docs/datasets/` passa a derivar do contrato, e os `*.schema.json` descrevem o Parquet tipado. `drones-atual` e `rab-atual` não têm página própria: a de `drones` e a de `rab` os descrevem.
- Os três datasets de aeródromos que a ANAC publica com a coordenada decimal (`aero-lista-publicos`, `aero-lista-privados`, `aero-heliponto-privado`) ganham `latitude` e `longitude` em `float64`; a coordenada em graus, minutos e segundos (`23°29'06"S`) fica como texto em `latitude_dms` e `longitude_dms`, porque o motor ainda não lê esse formato.


- **Tarifas aéreas de passageiros (portal DataSAS):** dois grupos novos, `tarifas-aereas-domesticas` (2002-01 ao mês corrente) e `tarifas-aereas-internacionais` (2015-06 a 2025-12), coletados do DataSAS da ANAC (`sas.anac.gov.br`), um CSV por mês, com o apelido `tarifas` para os dois.
  - O portal é um formulário ASP.NET sem URL por arquivo: o novo `anac_fetcher.datasas` abre a sessão, escolhe o tema, lista a grade do ano e baixa o ZIP do arquivo marcado. É genérico por tema (`listar`, `baixar`, `baixar_unico`), com ritmo de uma requisição por segundo em todo o processo (duas conexões no máximo), sessão expirada refeita uma vez e mensagens de erro próprias (portal fora, tema inexistente, ano que o tema não oferece, ZIP vazio ou corrompido, HTML no lugar do ZIP). O catálogo traz um endereço sintético e estável por mês (tema, ano, mês); o nome do arquivo vem da grade, porque a ANAC foge do padrão (em 2026-05 o arquivo é `202605 (1).CSV`).
  - **Frescor pela grade:** a data e hora do arquivo na grade faz o papel do `Last-Modified` (carimbo `@AAAAMMDD`, `check` e data de origem no sidecar). O `check` lista cada ano uma vez e não baixa CSV; com a cópia em dia, informa o tamanho dela como tamanho remoto (o portal não dá o tamanho exato: o da grade é arredondado), para quem compara arquivos por tamanho. O descarte de regeração idêntica vale igual.
  - **O bruto não é sobrescrito:** uma reescrita no mesmo dia com conteúdo diferente entra ao lado, em `@AAAAMMDDTHHMMSS` (a hora da grade; o leitor do lake aceita o carimbo com hora e a versão mais nova vale); idêntica, é descartada como regeração. Se a data da grade da listagem que mandou o download não é o dia do carimbo do nome (plano de coleta desatualizado), nada é gravado: a entrada conta como pulada (`plan-outdated`) e a próxima execução refaz.
  - **O portal não avisa:** pedir um ano que o tema não oferece devolve a grade do primeiro ano; o cliente confere a lista de anos e o ano devolvido e recusa. Na grade das internacionais, 63 meses (2011 a 2014, 2015 menos junho e agosto, outubro, novembro e dezembro de 2016) não têm arquivo (ZIP sem nenhum membro) e ficam fora do catálogo. As domésticas marcam o mês corrente e os três anteriores como `pending_publication`.
  - **Conversão para o lake:** um Parquet por mês, partição `ano`/`mes`, com tipos (`valor_tarifa` decimal de 2 casas, `quantidade_assentos` inteiro) pelo contrato de colunas. Os dois cabeçalhos que a fonte já teve (`ANO;MES;...` e `nr_ano_referencia;...`) viram os mesmos nomes de coluna; o separador decimal (vírgula ou ponto, 1 ou 2 casas) é decidido por arquivo; ano e mês do dado são conferidos contra a partição; um cabeçalho novo, valor fora do formato ou campo obrigatório vazio recusam o mês. `9999` em `sg_icao_retorno` fica como a fonte publica. Mudar o contrato de um dataset reconverte só ele.
  - Documentação dos dois datasets em `docs/datasets/`.
- **Demais temas do DataSAS: resumo anual, microdados e voos em frequências.** Quatro grupos novos, no mesmo cliente e no mesmo fluxo das tarifas (frescor pela grade, ZIP extraído, bruto que nunca é sobrescrito, descarte de regeração idêntica, sessões e ritmo limitados): `dados-estatisticos-resumo-anual`, `dados-estatisticos-microdados-basica`, `dados-estatisticos-microdados-combinada` e `registro-servicos-aereos-frequencias`, com os apelidos `resumo-anual`, `microdados` (as duas tabelas), `microdados-basica`, `microdados-combinada`, `voos-frequencias` e `datasas` (tudo o que vem do portal).
  - **Resumo anual** (tema 2): um CSV por ano, de 2000 ao corrente (latin-1). É o `Dados_Estatisticos.csv` dos dados abertos dividido por ano (os 38 campos e os valores são os mesmos, conferidos campo a campo em 3.576 linhas de 2000 e 2019): o conteúdo é redundante com `dados-estatisticos`, e o `BASE_10_ANOS.ZIP` (a união de 2016 a 2026) não é coletado.
  - **Microdados** (tema 1): `BASICAAAAA-MM.ZIP` (111 colunas) e `COMBINADAAAAA-MM.ZIP` (90 colunas), um por mês desde 2000-01. O portal entrega um ZIP dentro de outro ZIP, com um `.txt` delimitado; o fetcher guarda o ZIP interno, como a fonte o nomeia. O mês corrente e os três anteriores levam `pending_publication`.
  - **Voos em frequências** (tema 35): um CSV por dia, o retrato do registro de serviços aéreos naquele dia. O catálogo começa em **2024-01-01** e vai até ontem: a grade lista 2018 em diante, mas o portal entrega um ZIP vazio para todo dia conferido de 2018 a 2023 (18 dias) e também de 2025-02-15 a 2025-06-12 (18 dias conferidos; 2025-02-14 e 2025-06-13 têm dado), janela que o fetcher registra dia a dia como vazia. O arquivo vem em UTF-8 com BOM, com uma linha de aviso (`Importante: Horários em UTC`) antes do cabeçalho; a ausência do aviso ou um aviso diferente (outro fuso) recusa o arquivo, e a chave `(cd_siros, nr_etapa)` repetida dentro do dia também.
  - **Nomes repetidos na grade:** o portal repete nomes de arquivo (até 123 vezes um mesmo dia, nas versões regeradas). O cliente aceita a repetição (`Arquivo.ocorrencia` e `Arquivo.copias`; `baixar*` recebe a `ocorrencia`) e, nos voos em frequências, o fetcher escolhe uma linha só: a de tamanho não zero e data mais recente. Em tema que não tolera repetição, continua sendo erro.
  - **Arquivo vazio na fonte** (só nos voos em frequências): o ZIP sem membros, confirmado por uma segunda tentativa, vira uma marca no acervo (o arquivo de metadados sem o dado, com `datasas_vazio`), um aviso e o motivo `source-empty`; o `check` o informa como indisponível e nenhum `sync` baixa o dia de novo antes de 30 dias (`--force` confere na hora; se a fonte preencher o arquivo, o dado substitui a marca). Nos outros temas, arquivo vazio continua sendo erro. Um dia com menos de 7 dias de idade (pela data do arquivo, em UTC) que vem vazio não vira marca (pode ser atraso): a próxima execução tenta de novo. O prazo de reconferência é de 30 dias mais 0 a 6 (pelo dia do nome), para as marcas de uma janela longa não vencerem juntas. Se o dia já tinha versão com dado e o portal passa a entregar vazio, o aviso diz `RETROCESSO`, o dado segue vigente e nenhuma marca é gravada. Com nomes repetidos na grade, antes de marcar o vazio o fetcher tenta até duas linhas de tamanho diferente.
  - **Arquivos diários:** o nome do bruto ganha o dia (`<pasta>_AAAA-MM-DD@AAAAMMDD.csv`, token diário da norma de armazenamento) e `parse_filename` devolve `day` (nulo nos demais conjuntos); o lake agrupa por mês. Nenhum nome já existente muda de leitura (teste sobre todos os arquivos do catálogo).
  - **Carga em fatias:** `sync`, `check` e `--dry-run` aceitam `grupo@AAAA`, `grupo@AAAA-MM` e, nos conjuntos diários, `grupo@AAAA-MM-DD` (e o apelido, `microdados@2019`), para a carga inicial dos conjuntos grandes por ano ou por mês.
  - **Conversão para o lake:** um Parquet por ano (resumo anual), por mês (microdados) e por mês com um membro por dia (voos em frequências, só o dia novo ou alterado é relido). Os tipos são estritos: inteiros, decimais (vírgula ou ponto, por arquivo), datas, horas e data e hora; texto como a fonte publica, campo vazio nulo, `Inf` da velocidade média como valor ausente. Cabeçalho que a fonte nunca publicou, ano e mês de referência diferentes dos do nome do arquivo e valor fora do formato recusam o arquivo, com a coluna, a contagem e um exemplo. Cada dataset tem o seu contrato de colunas (`contratos/`).
  - A busca das versões de um mesmo dia numa pasta (`check` e `sync` dos conjuntos do DataSAS) filtra os nomes pelo prefixo do recurso antes de qualquer outra conta: numa pasta com mil arquivos por dia, cada consulta passou de 13 ms para 0,7 ms.
  - Documentação dos quatro datasets em `docs/datasets/` (esquemas de referência gerados de uma amostra pequena: regerar com o lake inteiro).

### Alterado

- **BREAKING (para quem lê o lake): o Parquet passa a ser tipado e os nomes das colunas mudam** (`contract_version` 2, `quantilica.schema_version` 2). O conversor lê o bruto como texto e o contrato casa os cabeçalhos (de qualquer era; o casamento ignora caixa, acento e pontuação), renomeia e converte; uma coluna da fonte que o contrato não declara faz a conversão do arquivo falhar com o nome dela, e um valor que não converte derruba o arquivo quando passa de 0,1% das linhas (abaixo disso vira nulo e a contagem vai para `quantilica.cast_nulls`, no rodapé). Um lake gerado por versões anteriores precisa ser reconstruído a partir do bruto (`convert --force` não basta: misturaria colunas antigas e novas). Os nomes antigos de cada dataset estão nos cabeçalhos do contrato (`nome_na_fonte`); os principais:
  - **Aeródromos** (14 datasets): `CIAD` vira `codigo_ciad`, `Código OACI` e `OACI` viram `codigo_icao`, `Nome`/`NOME`/`AERODROMO` viram `nome_aerodromo`, `Município`/`MUNICIPIO` viram `nome_municipio`, `UF` vira `sigla_uf` (ou `nome_uf`, onde a fonte traz o nome por extenso), `LATGEOPOINT`/`LONGEOPOINT` viram `latitude`/`longitude` (`float64`), `Latitude`/`Longitude` viram `latitude_dms`/`longitude_dms`, `Altitude` vira `altitude_m` (`float64`, metros) onde a fonte a traz como número, `Operação Diurna`/`Noturna` viram `regra_voo_diurna`/`regra_voo_noturna`, `Validade do Registro`/`Cadastro` viram `data_validade_registro`/`data_validade_cadastro` (`date`), `Portaria de Registro` vira `numero_portaria_registro`, `Link Portaria` vira `url_portaria`, as luzes (`Sim`/`Não`, `0`/`1`) viram `possui_luzes_*` (`bool`) e as colunas das pistas ganham o sufixo da pista (`Comprimento 1` vira `comprimento_pista_1_m`). `id_aerodromo`, `id_pista` e afins viram `codigo_aerodromo`, `codigo_pista` (texto).
  - **`vra`**: `ICAO Empresa Aérea` vira `codigo_icao_empresa`, `Número Voo` vira `numero_voo`, `ICAO Aeródromo Origem`/`Destino` viram `codigo_icao_origem`/`codigo_icao_destino`, `Partida Prevista`/`Real` e `Chegada Prevista`/`Real` viram `data_hora_partida_prevista`... (`timestamp`, horário de Brasília sem fuso; a fonte mistura `dd/mm/aaaa hh:mm` e `aaaa-mm-dd hh:mm:ss`), `Situação Voo` vira `situacao_voo`, `Código Justificativa` vira `codigo_justificativa`. O texto `null` vira valor ausente, e o resíduo `Microsoft.SqlServer.Dts.Pipeline.BlobColumn` que a fonte grava no lugar das datas em 2020-02 e 2020-03 também.
  - **`atrasos-cancelamentos`**: `Empresa_Aerea` vira `descricao_empresa`, `N_Voo` vira `numero_voo`, `Aeroporto_Origem_Designador_OACI` vira `codigo_icao_origem`, `Aeroporto_Origem_Nome_UF_Pais` vira `descricao_aeroporto_origem` (idem destino), `Etapas_Previstas` vira `quantidade_etapas_previstas` (`int32`) e os três `Percentuais_*` viram `percentual_cancelamentos` e `percentual_atrasos_acima_30_minutos`/`..._60_minutos` (`float64`; `#DIV/0` vira ausente). Os três anexos passam a ter as mesmas 10 colunas (a que o anexo não traz fica nula).
  - **`movimentacao-aeroportuaria`**: `NR_AEROPORTO_REFERENCIA` vira `codigo_icao_aeroporto`, `NR_MOVIMENTO_TIPO` vira `tipo_movimento`, `NR_AERONAVE_MARCAS` vira `marca_aeronave`, `DT_*`/`HH_*` viram `data_*` (`date`) e `hora_*` (`time`), `QT_PAX_*` viram `quantidade_passageiros_*` (`int32`), `QT_CORREIO`/`QT_CARGA` viram `quantidade_correio_kg`/`quantidade_carga_kg`.
  - **`dados-estatisticos` e o resumo anual**: `ANO`/`MES` viram `ano`/`mes` (`int32`), `EMPRESA_SIGLA` vira `codigo_icao_empresa`, `AEROPORTO_DE_ORIGEM_SIGLA` vira `codigo_icao_aeroporto_origem` (idem destino e `NOME`, `UF`, `REGIAO`, `PAIS`, `CONTINENTE`), `PASSAGEIROS_PAGOS` vira `quantidade_passageiros_pagos`, `CARGA_PAGA_KG` vira `carga_paga_kg`, `ASK`/`RPK`/`ATK`/`RTK` viram `assentos_quilometro_oferecidos`... (`int64`), `HORAS_VOADAS` vira `horas_voadas` (`float64`).
  - **`empresas-aereas`**: `icao`/`iata` viram `codigo_icao_empresa`/`codigo_iata_empresa`, `id_empresa_aerea` vira texto, `Data`, `validade_operacional`, `data_decisao_operacional` e `Data da última Ingestão` viram `data_hora_*` (`timestamp` em UTC; a fonte grava a meia-noite de Brasília como `03:00:00Z`), `cidade`/`uf` viram `nome_municipio`/`sigla_uf`.
  - **`drones`** (e `drones-atual`): `CODIGO_AERONAVE` vira `codigo_aeronave`, `DATA_VALIDADE` vira `data_validade` (`date`), `PESO_MAXIMO_DECOLAGEM_KG` vira `peso_maximo_decolagem_kg` (`float64`; a fonte mistura gramas e quilos e os dois separadores decimais), `OPERADOR` vira `nome_operador`, `CPF_CNPJ` vira `cpf_cnpj_operador`.
  - **`rab`** (e `rab-atual`): as eras se fundem (`MARCA`/`MARCAS` em `marca_aeronave`, `DT_VALIDADE_IAM`/`DT_VALIDADE_CVA` em `validade_cva`, `NR_CERT_MATRICULA`/`NRCERTMATRICULA` em `numero_certificado_matricula`...); `NR_PMD` vira `peso_maximo_decolagem_kg` (`float64`). As datas (`validade_*`, `texto_data_*`) e os números das eras com colunas deslocadas ficam como texto: a fonte mistura `ddmmaaaa`, `aaaa-mm-dd hh:mm:ss` e `dd/mm/aaaa`, com palavras (`ABORDO`, `ISENTA`), e o motor ainda não lê `ddmmaaaa`.
  - **`ocorrencias`**: `Data_da_Ocorrencia` vira `data_ocorrencia` (`date`, UTC), `Hora_da_Ocorrencia` vira `hora_ocorrencia` (`time`, UTC), `Latitude`/`Longitude` viram `latitude`/`longitude` (`float64`), as 14 colunas `Lesoes_*`/`Ilesos_*` viram `quantidade_<pessoas>_<gravidade>` (`int32`), `PMD` vira `peso_maximo_decolagem_kg`, `Numero_de_Assentos` vira `quantidade_assentos`, `PSSO` vira `considerada_no_psso` (`bool`); o texto `null` vira valor ausente.
  - **`recomendacoes-seguranca`**: `NUMERO_OCORRENCIA` vira `numero_ocorrencia`, `MATRICULA` vira `marca_aeronave`, `NRO_RECOM_SEGURANCA` vira `numero_recomendacao_seguranca`, `TXT_RECOM_SEGURANCA` vira `descricao_recomendacao_seguranca`; as quatro datas (`AAAA-MM-DD 00:00:00.`, com ponto final) ficam como texto em `texto_data_*`.
  - **Tarifas, resumo anual, microdados e voos em frequências** (ainda sem lake gravado): os nomes de coluna saem do contrato, não mais de `esquemas_datasas.py` (`nr_tarifa` vira `valor_tarifa`, `nr_assentos` vira `quantidade_assentos`, `sg_icao_origem` vira `codigo_icao_origem`, `dt_referencia` vira `data_voo`, `id_*` viram `codigo_*` em texto, `seg`...`dom` viram `opera_segunda_feira`...`opera_domingo` (`bool`), `hr_partida` vira `hora_partida` (`time`, UTC)). A velocidade média `Inf` dos microdados vira valor ausente.
- `empresas-aereas`: `cnpj` e `cep` passam a ser gravados só com dígitos (`limpeza = "digitos"` no contrato, com `tamanho` 14 e 8), no lugar da máscara que a ANAC publica (`11.478.447/0001-97` → `11478447000197`, `79.904-620` → `79904620`). Um CEP de 7 dígitos é completado com zero à esquerda; um CNPJ com mais de 14 dígitos (um registro com erro de digitação na fonte) vira nulo e entra em `quantilica.cast_nulls`. `cpf_cnpj_operador` de `drones` e `cpf_cnpj_proprietario`/`cpf_cnpj_operador` de `rab` continuam como a fonte publica (misturam CPF, CNPJ e CPF parcial mascarado). `contract_version` de `empresas-aereas` sobe para 3, o que reconverte o dataset.
- Os leitores das tarifas e do DataSAS devolvem texto com os cabeçalhos da fonte e só conferem a estrutura (cabeçalho conhecido, período do nome, chave do dia, campos obrigatórios); o decimal (vírgula ou ponto), os tipos e a tolerância (`max_invalid_frac = 0` na tarifa e nos assentos) são do contrato. As revisões por dataset (`REVISAO_TARIFAS`, `REVISAO_DATASAS`) saem: a versão do contrato (2) e `CONVERTER_VERSION` (2) as substituem.
- O extra `analysis` passa a depender de um `quantilica-analytics` (e de um `quantilica-core`) com contrato de colunas tipado (`DataContract.from_toml`, `SCHEMA_VERSION`); os pisos de versão são fixados na release.


- **A execução padrão (`sync`, `check` e `--dry-run` sem grupos) não inclui os grupos do portal DataSAS** (as tarifas e os três temas novos: resumo anual, microdados e voos em frequências) até que `ANAC_DATASAS_PADRAO=1` esteja no ambiente: a carga inicial deles passa de dois mil arquivos e de 25 GB, e se faz por `--groups`, por apelido (`datasas`, `tarifas`) ou por período (`grupo@AAAA`). Com grupo, apelido ou período explícitos o comportamento é o de sempre, com ou sem a variável.
- O plugin pede `quantilica-cli>=0.33.0` (antes 0.30.2) e não carrega com um host anterior, dizendo isso. A 0.33.0 é a primeira versão com o gancho `download_skip_reason`, de que o descarte de cópia regerada (0.13.0) e o motivo `plan-outdated` das tarifas dependem (com a 0.30.2 a 0.32.x o descarte nunca rodava e a entrada pulada contava como baixada); a lista de falhas do `check` (`listing-error`) e a data do plano vêm da 0.31.0, e as opções `probe_*` da 0.30.2. O fetcher continua sem declarar o `quantilica-cli` como dependência.
- O piso do `quantilica-core` sobe de 0.26.0 para **0.29.0** (o sidecar das tarifas usa `SourceMetadata` com `modified_source`, `content_type`, `content_length` e `requested_url`, e `last_modified_at`, que só existem desde a 0.29.0), e o `httpx2>=2.12.0` (importado direto pelo cliente do DataSAS, mesmo piso do core) passa a constar entre as dependências.
- Os pisos sobem para `quantilica-core>=0.36.0`, `quantilica-analytics>=0.22.1` e `polars>=1.37.0` (extra `analysis`): o conversor usa o contrato de colunas tipado e `SCHEMA_VERSION`, publicados nessas versões.

### Corrigido

- **Tarifas de passagem: meses com rótulos descritivos nas colunas deixavam de ser lidos e de ser baixados.** Em 37 meses das domésticas (2017-11 a 2022-10, com lacunas) e 3 das internacionais (2023-05 a 2023-07), a ANAC publica o CSV com `Ano de Referência;Mês de Referência;ICAO Empresa Aérea;ICAO Aeródromo Origem;ICAO Aeródromo Destino;Tarifa-N;Assentos Comercializados` (nas internacionais, com `ICAO Aeródromo Retorno` e `Tarifa-Nominal`, sem as colunas de classe). O arquivo vem em latin-1 (um mês em UTF-8 com BOM), às vezes com tudo entre aspas e com uma primeira coluna sem nome que numera as linhas, e alguns valores trazem a vírgula sem casas (`904,`). O download e o conversor passam a aceitar esse cabeçalho, traduzem os rótulos para os nomes do contrato (`nr_tarifa` e demais), descartam a coluna de índice (só se for número de linha) e leem `904,` como 904. Qualquer outro cabeçalho continua recusado, e o ano e o mês do dado continuam conferidos contra o nome do arquivo.
- `aero-excluidos` e `aero-helipontos-publicos` passam a ser lidos do JSON: o CSV dessas duas listas traz as coordenadas com aspas de segundos soltas dentro do campo (`"22°01'50"S"`), e o leitor unia latitude e longitude num campo só e deslocava as colunas seguintes (a longitude virava a portaria e a última coluna saía vazia). O JSON tem os mesmos registros, sem o defeito.

## [0.13.0] - 2026-12-15

### Corrigido

- **`.xls`/`.xlsx` que não abre não vira mais CSV de lixo.** O leitor tentava a planilha e, em qualquer exceção, relia o arquivo como CSV; um `.xlsx` truncado ou um OLE2 corrompido era lido como texto e gravava colunas `coluna_N` e fragmentos binários, sem erro. Agora o despacho é pela assinatura do conteúdo: OLE2 (`D0 CF 11 E0 A1 B1 1A E1`) ou ZIP (`PK\x03\x04`) vai só ao leitor de planilha e o erro do leitor sobe; o que não tem assinatura binária segue para o CSV, como antes (a ANAC publica `.xls` que são CSV em texto, as listas de aeródromos). O `ImportError` de um `fastexcel` ausente não é mais engolido: o erro nomeia o pacote.
- **A codificação do CSV é decidida antes de ler, e um erro de leitura não a troca mais.** Qualquer falha na leitura em UTF-8 (inclusive um erro de aspas, não de codificação) relia o arquivo em latin-1, e um arquivo UTF-8 válido podia sair com texto trocado (`Ã§`, `Ã£`) sem aviso; o mesmo valia para a cópia reparada e para o recuo sem aspas. Agora o arquivo é percorrido em fluxo, sem carregá-lo, com um decodificador UTF-8 estrito: UTF-8 válido (ASCII e BOM incluídos) lê como UTF-8; inválido e sem nenhuma sequência multibyte UTF-8 válida lê como latin-1 (ISO-8859-1 puro); inválido **com** sequências UTF-8 válidas (misto) é recusado com a contagem de sequências válidas e de bytes inválidos (`CodificacaoMistaError`), em vez de gravar texto errado. Não há limiar por fração: um latin-1 puro pode ter poucos bytes inválidos. A mesma decisão vale para as três leituras (estrita, cópia reparada e sem aspas) e para o JSON (que antes lia em latin-1 todo arquivo que não era UTF-8, inclusive um misto); `spec["encoding"]` continua mandando. Quando os bytes inválidos estão só no fim do arquivo, a mensagem diz que ele parece truncado ou corrompido.
- **JSON paginado (`[...][...]`) não altera mais valores com `][`.** O recuo para arquivos de várias páginas trocava todo `][` do texto por `,`, inclusive dentro de valores (um número de série como `[1926][F][P82411LRS2N1239]` virava `[1926],F],...`). Agora as páginas são separadas pela fronteira `]` + `[` (espaços permitidos) **fora de string**, decidida pela paridade das aspas não escapadas, sobre os bytes do arquivo, sem as cópias de texto do recuo anterior (decodificar, recodificar, trocar e recodificar); as páginas vão direto a um único buffer em bytes, que o leitor consome sem outra cópia. Páginas com tipos mistos entre si passam a ler (usam o array unido; antes falhavam com "dados extras").
- **CSV de 0 byte e CSV curto sem quebra de linha têm mensagem própria.** Os dois eram recusados com "linha com mais de 1 MB; CSV quebrado", que não descreve nenhum dos dois. Agora: "arquivo vazio (0 byte)" e "arquivo de N bytes sem quebra de linha (só uma linha, sem registros, ou truncado)". A recusa continua; a linha longa de verdade (`empresas-aereas`) segue como estava.

### Alterado

- O comentário do leitor sobre o carimbo do nome do arquivo estava errado: o `@AAAAMMDD` vem do `Last-Modified` do servidor e, sem ele, é a data do dia do download.
- O plugin pede `quantilica-cli>=0.30.2` (opções `probe_*` do `FetcherApp`, desde a 0.11.4); a marca `pending_publication` existe desde a 0.30.0. Com um host mais antigo o plugin não carrega e diz qual versão pedir, em vez de um `TypeError` de argumento desconhecido. O fetcher continua sem declarar o `quantilica-cli` como dependência (ele só aparece no grupo de desenvolvimento, para os testes; piso 0.33.0, por causa do gancho `download_skip_reason`).

### Adicionado

- **Cópia regerada sem mudança é descartada no download.** A ANAC regera os arquivos `hist` do RAB, dos drones e da movimentação todos os dias, com `Last-Modified` e `ETag` novos e o mesmo conteúdo, e cada execução criava uma versão nova de bytes idênticos aos da versão vigente. Depois do download de um nome que ainda não existia, se o `sha256` da cópia nova é igual ao da versão vigente do mesmo recurso (o mesmo nome sem o carimbo; a versão que só tem o sidecar também conta, comparada pelo `sha256` e pelo tamanho dele), o **dado** novo é apagado e o **sidecar** dele fica, sem o dado, marcado em `metadata` (`regeneration: skipped` e `same_content_as: <arquivo com os mesmos bytes>`) e com o `ETag` e o `Last-Modified` da fonte: uma segunda execução no mesmo dia vê o sidecar e não baixa de novo (e um download forçado nesse nome, como o do plano de coleta, é descartado de novo, sem sobrescrever dado nenhum), e a entrada conta como pulada (`regenerated-identical`), não como baixada. A versão vigente (dado e sidecar) nunca é tocada, nem as versões idênticas que já estão em disco. Vale para todos os grupos e só para a igualdade de bytes (nenhuma normalização: um byte diferente é uma versão nova). A comparação é com a versão vigente (a de maior carimbo), nunca com uma antiga: um conteúdo que volta a um estado anterior é uma versão nova. Só é candidata a cópia gravada num nome que não existia antes do download; um download que regrava uma versão existente (`--force`, cópia local truncada) nunca descarta nada. O nome e o carimbo do arquivo não mudam. Exige o `quantilica-cli` 0.33.0 ou mais novo (gancho `download_skip_reason`); com um host anterior o gancho não é chamado e o comportamento segue como antes.

### Documentação

- Os esquemas de referência (`docs/datasets/*.schema.json`) passam a sair do lake inteiro (rodapés dos Parquet de todos os arquivos e eras), no lugar de uma conversão local de amostras. O dicionário de variáveis ganhou as colunas que as amostras não tinham (`aero-excluidos`, `aero-helipontos-publicos`, `aero-seguranca`, `atrasos-cancelamentos` e `rab`), e os nomes com espaço nas pontas constam exatamente como estão no lake. O teste da documentação dos dados passa a rodar em modo estrito.

## [0.12.6] - 2026-12-13

### Corrigido

- `empresas-aereas`: o CSV da fonte, recusado com "linha com mais de 1 MB; CSV quebrado" (os 54 arquivos de 2026-09-20 a 2026-12-13), agora é recusado com o diagnóstico. A primeira "linha" do arquivo tem 10.620.855 bytes e é o conjunto reescrito como texto, em camadas, com as quebras `\r\n` escritas como texto e o cabeçalho verdadeiro no fim; os registros vêm depois, com o cabeçalho repetido 642 vezes. O leitor segue recusando o arquivo, porque descartar o bloco perde registros (traz versões anteriores do cadastro, com CNPJs que o resto do CSV não tem) e decodificá-lo é ambíguo. A mensagem traz só medidas (tamanho da primeira linha, número de `\r\n` escritos como texto e de `\r` reais) e manda usar o JSON do mesmo dia, que é o formato que o conversor já lê neste grupo.

## [0.12.5] - 2026-12-12

### Corrigido

- CSV com aspas malformadas no meio do arquivo (aspas internas sem escape, como `"NOME "APELIDO" X"`, ou `""` logo antes do separador) não perde mais linhas. O Polars lia alguns desses arquivos sem erro e descartava linhas em silêncio: os 22 históricos de drones de 2022-08 a 2024-05 perdiam de 1,9 mil a 75,6 mil linhas cada (2023-01 lia 33.300 de 108.895). Noutros arquivos ele recuava para a leitura sem aspas, que parte ao meio os campos com o próprio separador entre aspas (RAB 2020-04: 323 linhas cortadas, acima do limite de 1%, arquivo com erro).
  - O arquivo é varrido antes da leitura, em fluxo (uns 5 ms por MB com o arquivo em cache; a memória não cresce com o tamanho). Só os registros inválidos são reescritos, numa cópia temporária, com as aspas internas escapadas; os demais passam byte a byte.
  - A reescrita só vale se a leitura do registro der a largura do cabeçalho; senão o registro fica como está e é contado como não reparado. Nenhuma linha é descartada.
  - O número de linhas lidas é conferido com o de registros do arquivo: se o leitor ainda descartar linhas, o aviso diz quantas e, acima de 1%, o arquivo é recusado com `DroppedRowsError`, em vez de afirmar "sem descartar linhas". As linhas em branco entram na conta, como o leitor as devolve (linhas nulas).
  - Se o reparo não terminar (erro de escrita da cópia, como disco cheio), o erro sobe; se a cópia reparada for recusada pelo leitor, a leitura vai direto ao recuo sem aspas, nunca à leitura estrita direta, que descartaria linhas sem aviso. O reparo é conservador: na dúvida não funde linhas. Um campo aberto só é tratado como campo de várias linhas se nenhuma das linhas unidas parece um registro do arquivo (sozinha, com a largura do cabeçalho ou a mais comum e a contagem de aspas mais comum, medidas nas primeiras 200 linhas); senão o registro é só a primeira linha, fica como está, conta como não reparado, e a conferência recusa o arquivo se o leitor discordar, nunca com o aviso "sem descartar linhas". Campo de várias linhas legítimo, de qualquer comprimento, é contado como o leitor o conta.
  - O aviso informa só quantidades e o tipo do erro do leitor, sem repetir conteúdo de campos (a mensagem do Polars traz o registro); o mesmo vale para as falhas de leitura e de conversão registradas por arquivo. A cópia temporária usa o diretório de trabalho da conversão (`QUANTILICA_LAKE_SCRATCH`) quando definido e gravável; se não aceitar escrita, usa o diretório temporário do sistema.
- Limites conhecidos do reparo:
  - A varredura só examina as linhas cuja contagem de aspas difere da mais comum no arquivo. Um registro malformado com a contagem comum, num arquivo que nenhum outro registro marca e que o Polars lê sem erro, não é visto: a conferência do número de linhas só roda depois que a varredura marca o arquivo ou o leitor o recusa.
  - Quando o registro tem aspas inválidas, o reparo escolhe entre ler `""` antes do separador como fecho de campo ou como escape, pela largura do cabeçalho; só um valor que contenha `";` literalmente pode ser lido de forma diferente da intenção.
  - Num arquivo sem aspas nos campos, uma linha interna de um campo de várias linhas (`x;y;z`) é indistinguível de um registro: o reparo não tenta adivinhar, não funde linhas e a conferência recusa o arquivo com `DroppedRowsError`. Num arquivo com todos os campos entre aspas a mesma linha não parece registro (não tem as aspas) e o campo de várias linhas é aceito.
  - Registro de várias linhas que o leitor junta só aparece como campo aberto: nenhum dos arquivos reais conhecidos tem esse formato.
  - Só `\n` e `\r\n` terminam linha (um `\r` solto não, como no Polars).
- Efeitos nos dados convertidos, por fonte:
  - Drones (histórico): 2022-08 a 2024-05 passam a ter todas as linhas (o total de registros do arquivo).
  - Drones 2024-06 a 2026-05, que caíam na leitura sem aspas, agora leem com aspas: `-`, `NA`, `N/A` e `N.A.` viram nulo (cerca de 40 células por mês, 44 em 2026-04), e a coluna `coluna_11`, criada pelo corte indevido, deixa de existir nas partições de 2024-06 a 2026-03.
  - RAB 2020-04: 28.414 linhas por 33 colunas (antes alargava para 43 e falhava no limite); `coluna_34` a `coluna_43` deixam de existir.
  - RAB (histórico em `.xls`, que na verdade é CSV): as 55 partições de 2017-01 a 2025-10 mudam de conteúdo, com a mesma altura e a mesma largura; de 1 a 3 células por arquivo passam a manter as aspas internas do texto. O `.xls` tem prioridade sobre o JSON na conversão, então a mudança chega aos dados convertidos.
  - `aerodromos-heliponto-privado` (23 arquivos `.xls`): corrige um deslocamento que já existia. Latitude e longitude em graus, minutos e segundos, com as aspas dos segundos sem escape, eram fundidas na coluna 8 e as colunas 9 a 25 andavam uma posição à esquerda nas 1.629 linhas. Não muda os dados convertidos, porque cada um tem um `.csv` da mesma data que tem prioridade.
  - RAB (histórico em CSV), os 12 arquivos marcados: `DS_MODELO` e `NM_OPERADOR` passam a manter as aspas internas do conteúdo (`XX-999 "NOME"` em vez de `XX-999 NOME`), como na fonte; o número de linhas não muda.

## [0.12.4] - 2026-12-11

### Alterado

- Pisos das dependências corrigidos para as menores versões com as quais a suíte passa (`polars>=1.34.0`, `quantilica-core>=0.26.0`). O CI passa a testar também o piso (`lowest-direct`).

## [0.12.3] - 2026-12-11

### Corrigido

- **CSV com linhas de mais campos que o cabeçalho lê tudo, sem cortar.** Antes, o leitor relia o arquivo cortando o excesso (`truncate_ragged_lines`) e o reprovava se passasse de 1% das linhas, como o RAB de 2020-04 (323 de 28.414 linhas, com vários nomes unidos pelo `;` do próprio separador). Agora o arquivo é medido e lido na largura da linha mais larga: o excesso vira colunas `coluna_<posição>` (a mesma convenção das colunas sem nome com valor), as linhas mais curtas ficam com nulo, e um WARNING registra quantas linhas e quantas colunas. Só separadores vazios no fim da linha são ignorados. O limite de 1% (`MAX_DROPPED_FRACTION`) deixa de valer para esse caminho e fica só no recuo do NDJSON; acima de `MAX_WIDENED_COLUMNS` (200) o arquivo é erro (`WideRowsError`). Arquivos sem excesso seguem lidos como antes. `docs/datasets/rab.md` registra as colunas a mais de 2020-04 e o deslocamento dos campos nessas linhas.
- Planilhas Excel (`.xls`/`.xlsx`) cuja primeira linha é "Atualizado em: ..." ou "Criado em: ..." passam a ter essa linha pulada, como já acontecia no CSV: a linha seguinte vira o cabeçalho. Antes, o cabeçalho era a própria linha de data, as demais colunas saíam como `__UNNAMED__N` e o cabeçalho verdadeiro virava a primeira linha de dados (caso do RAB de 2022-07 e 2022-08). Planilhas sem preâmbulo são lidas como antes; vale também para a leitura de todas as abas.

## [0.12.2] - 2026-12-09

### Alterado

- O conversor do lake deixa de criar datasets novos em silêncio a partir da granularidade do arquivo. Os ids que ele pode gravar são os dos grupos declarados mais duas variantes conhecidas, `drones-atual` e `rab-atual` (cadastro vigente, sem período no nome). Um arquivo que levaria a qualquer outro id (por exemplo `<grupo>-atual` ou `<grupo>-anual` num grupo sem essa variante) agora gera um erro claro só desse arquivo no `convert` (os demais arquivos do grupo convertem normalmente), e no inventário só ele fica sem destino para a auditoria apontar a lacuna.
- Arquivos que o leitor não abre (PDF, mapas, imagens) deixam de definir a granularidade do grupo.
- `aero-heliponto-privado`: a página passa de `parcial` a `convertido`, com o esquema de referência de 27 colunas, chave `CIAD` e o dicionário de variáveis revisado; o texto que dizia que o conversor lia uma coluna só (defeito corrigido na 0.11.0) sai.

## [0.12.1] - 2026-12-05

### Corrigido

- **Política de host para `sistemas.anac.gov.br`.** Todos os arquivos saem de um único host; o cliente passa a limitar a 2 conexões simultâneas, com intervalo mínimo de 0,2 s entre requisições e recuo exponencial nas falhas transitórias, para reduzir as falhas intermitentes de download em coletas grandes.


## [0.12.0] - 2026-12-04

### Corrigido

- `lake`: o Parquet do gêmeo de formato que uma versão anterior deixou no lake sai. Os grupos com mais de um formato publicado (`-csv`/`-json`) convertem um só por conteúdo, mas as versões que escolhiam o outro formato gravaram o Parquet dele com outra chave (`...-csv.parquet` x `...-json.parquet`) e o lake ficou com as mesmas linhas duas vezes (`aero-excluidos`, `aero-pzr`, `aero-seguranca`, `recomendacoes-seguranca`). Agora, depois de gravar o arquivo escolhido (ou de conferi-lo em dia), a conversão apaga, na mesma pasta de partição e sob o `dataset_lock` do dataset, o Parquet cuja chave é a do gêmeo de formato, desde que o rodapé confira (`source_id`, `dataset_id` e `origin_file` de um dos arquivos gêmeos). Se o escolhido falha, nada é apagado. Os arquivos só do acervo (movimentação aeroportuária) e o resto do lake não são tocados.
- `ConvertResult` ganha `warnings: list[str]`, com um aviso por Parquet de gêmeo removido (ou que não deu para apagar).

## [0.11.4] - 2026-12-01

### Alterado

- A sondagem de frescor do `check` ganha orçamento próprio (`probe_timeout=15`, `probe_attempts=2`, `probe_retry_delay=1`) e falha rápida quando não há conexão (`probe_fail_fast_on_connect`): com a fonte fora do ar, o `check` termina em segundos, em vez de esgotar as tentativas do cliente em cada URL.

## [0.11.4] - 2026-12-01

### Alterado

- A sondagem de frescor do `check` ganha orçamento próprio (`probe_timeout=15`, `probe_attempts=2`, `probe_retry_delay=1`) e falha rápida quando não há conexão (`probe_fail_fast_on_connect`): com a fonte fora do ar, o `check` termina em segundos, em vez de esgotar as tentativas do cliente em cada URL.

## [0.11.3] - 2026-12-01

### Alterado

- `lake`: a conversão dos anexos de atrasos e cancelamentos abre uma só conexão DuckDB por dataset (`LakeWriter.session()`, do `quantilica-analytics` 0.16.0), usada por todos os meses e anexos, em vez de uma conexão por anexo. O resultado gravado é o mesmo. A sessão se fecha ao fim da conversão. O mínimo do `quantilica-analytics` passa a 0.16.0.

## [0.11.2] - 2026-11-28

### Adicionado

- **Movimentação aeroportuária coleta o `Movimentacoes_Aeroportuarias_201912.csv.csv`.** A pasta de 2019 da fonte publica, desde 2023, esse arquivo ao lado do `201912.csv`; o fetcher espelha a fonte e passa a baixá-lo, com o nome que ela deu, como mais um arquivo do acervo bruto. É uma entrada a mais no catálogo (`movimentacao-2019-12-csv-csv`, item de `EXTRA_FILES` em `catalog_movimentacao`), firme (se sumir da fonte o 404 é erro, sem `pending_publication`), com o slug do nome remoto no arquivo local (`movimentacao-aeroportuaria_2019-12_movimentacoes-aeroportuarias-201912-csv@AAAAMMDD.csv`). Nenhum identificador, URL ou caminho local das entradas existentes muda.
- **O arquivo fica só no acervo bruto e não entra na conversão.** Ele traz as mesmas 161.821 linhas de 2022-08 (`2022/Movimentacoes_Aeroportuarias_202208.csv`) publicadas com outro nome na pasta de 2019, em outra ordem; o `201912.csv` tem 147.262 linhas de 2019-12. Convertido, poria as linhas de 2022-08 na partição 2019-12. Cada item de `EXTRA_FILES` declara `lake` (`False` aqui); `route_group` exclui só os arquivos cujo slug está marcado `lake=False`, e um arquivo com slug que não esteja marcado continua roteado normalmente. O `convert` não lê o excluído e o inventário o devolve como `gemeo`, o motivo mais próximo do conjunto fechado do core (ele não é gêmeo de 2019-12). Os Parquets de 2019-12 ficam como estavam.
- **Atualize juntos o fetcher que coleta e o que converte.** Versões anteriores a esta, que convertem o diretório depois de a coleta baixar o arquivo, o roteiam para a partição 2019-12 e gravam um segundo Parquet com as linhas de 2022-08.

### Alterado

- `discover` não tem mais a lista fixa de extras conhecidos (`_KNOWN_EXTRAS`, removida): reconhece como coletados os nomes de `EXTRA_FILES`, os mesmos que geram entrada no catálogo. O `201912.csv.csv` deixa de ser "extra conhecido" e casa com a entrada nova (nem `unclassified`, nem `new_months`); outro `.csv.csv`, de outro mês, segue em `unclassified`.

## [0.11.1] - 2026-11-28

### Corrigido

- **Movimentação aeroportuária: cinco meses sem coleta.** `LAST_PUBLISHED` ficara em 2025-12 e a ANAC já publicara 2026-01 a 2026-05 (todos juntos, em 2026-11-17). Sobe para 2026-05. A folga dos meses seguintes passa a ser limitada: só levam `pending_publication` os meses a até 18 meses de hoje (`PENDING_MAX_MONTHS`); passado isso o 404 volta a ser erro, em vez de "pendente" para sempre. A constante só fixa até onde o 404 é erro desde o primeiro dia; um mês novo é coletado sem editá-la. **O valor 18 vem de uma observação só**: um lote publicado com atraso de cerca de 6 (2026-05) a cerca de 10 meses (2026-01), e o diretório de cada ano fechado perto de 1.º de junho do ano seguinte. Deve ser revisto quando houver um segundo lote.
- **`discover` coerente com o catálogo.** Compara a fonte com o que o catálogo gera, não com a constante: `new_months` traz só os meses publicados que a coleta não cobre (hoje nenhum). Os que já entram como pendentes aparecem no campo novo `ahead_of_confirmed` (informativo; não conta como novidade nem muda `has_changes`).
- **`discover` acusa arquivo de nome fora do padrão.** Campo novo `unclassified`: todo link dos índices (raiz e todos os anos) que não é o CSV mensal, o JSON mensal (ignorado de propósito), o link para o diretório pai, a ordenação do índice ou um extra já conhecido (hoje só `2019/Movimentacoes_Aeroportuarias_201912.csv.csv`) conta em `has_changes`. Fecha o ponto cego da folga: o `sync` só tenta o nome esperado e tolera o 404 dos pendentes, então um mês publicado como `_v2`, `.zip`, arquivo anual ou em outro diretório passaria em silêncio. Conferido contra os índices reais de 2026-11-28: `unclassified` vazio.
- **Aviso de período pendente sem publicação sobe de 6 para 15 meses** (`PENDING_WARN_MONTHS`): a fonte já esperou dez meses por um mês, então seis avisaria em operação normal; o aviso vem antes de a folga (18) acabar.
- **Percentuais de atrasos e cancelamentos não gera mais mês inexistente na virada do ano.** Em janeiro e fevereiro o catálogo incluía o mês corrente (404 diário e saída 3). O fim agora é hoje menos 2 meses atravessando o ano, e os dois últimos meses gerados passam a levar a marca `pending_publication`, como no `vra`: o 404 deles deixa de ser erro ("ainda não publicado"); só os meses mais antigos seguem falhando em 404.

## [0.11.0] - 2026-11-28

### Corrigido

- **Contrato de colunas que falha é erro do arquivo.** `_apply_contract` só avisava e o arquivo era gravado sem cast. Agora levanta `ContractError` (`wrangling.convert_one`; `convert_group` converte os demais e levanta no fim) e, no conversor do lake, vira erro do arquivo no `ConvertResult` (o host sai com 1), com as colunas esperadas e as encontradas na mensagem. O arquivo não é gravado.
- **Leitura tolerante conta o que descarta.** O CSV é lido primeiro de forma estrita; só se uma linha tem mais campos que o cabeçalho ele é relido com `truncate_ragged_lines` (inclusive no recuo sem aspas), as linhas que perderam conteúdo (campo a mais não vazio; separador sobrando no fim da linha não conta) são contadas num segundo passo e registradas em WARNING com o arquivo. No recuo `ignore_errors` do NDJSON contam-se os valores trocados por nulo por tipo incompatível. Acima de 1% (`MAX_DROPPED_FRACTION`) vira `DroppedRowsError`, erro do arquivo (no lake, erro do `ConvertResult`). Antes, nada era contado.
- **VRA não gera mais mês que não existe na virada do ano.** Em janeiro e fevereiro o catálogo incluía o mês corrente (404 diário e saída 3). O fim agora é hoje menos 2 meses atravessando o ano, e os dois últimos meses gerados levam `pending_publication` (a defasagem real oscila): se a fonte ainda não os publicou, o 404 é "ainda não publicado".
- **Movimentação aeroportuária não congela mais a coleta.** `LAST_PUBLISHED` continua sendo o último mês confirmado (não deriva do relógio), mas os meses depois dele, até o mês corrente, passam a ser gerados com `pending_publication`: os que a ANAC já publicou são coletados sem esperar a constante subir; os que não existem viram "ainda não publicado". `discover` segue apontando o que passa de `LAST_PUBLISHED`.

- **Preâmbulo "Criado em:" reconhecido; `aero-heliponto-privado` passa de 1 para 27 colunas.** O leitor só conhecia a linha `Atualizado em: ...` antes do cabeçalho; o CSV de `aero-heliponto-privado` começa por `Criado em: ...` e a linha virava o cabeçalho de uma coluna só (o Parquet gravado até a 0.10.1 tem UMA coluna, com o texto do preâmbulo). É correção de dado errado: o esquema muda de 1 para 27 colunas porque o antigo estava errado. O `convert` reconverte esse grupo uma vez (os grupos sem versão de conversor no rodapé declaram a saída, `origin_outputs`, e o Parquet sem a declaração não é pulado); nas rodadas seguintes o arquivo é pulado. O "xls" de texto do `aero-helideck` tem o mesmo preâmbulo e é lido pelo mesmo caminho. Conferidos os primeiros bytes dos CSV mais recentes de cada grupo do bruto: não há outra variante de preâmbulo; ficam fora desta correção, por serem outro problema, os CSV de `aero-pistas-pouso` e `aero-posicoes-estacionamento` (2024), que não têm linha de cabeçalho.
- **Período pendente sem publicação há meses emite aviso.** As entradas `pending_publication` não dão erro no 404; para que um arquivo renomeado não fique "pendente" para sempre, o `sync` e o `check` (inclusive no modo de plano) emitem UM WARNING por execução quando o período pendente mais antigo que deu 404 está a mais de 6 meses de hoje (`PENDING_WARN_MONTHS`), dizendo desde quando não há publicação e sugerindo conferir o endereço ou rodar `discover`. O código de saída não muda.

### Alterado

- A fixture `sem_contratos` (testes de mecânica com CSVs sintéticos) é pedida só pelos testes que precisam, em vez de valer para a suíte toda.
- Requer `quantilica-analytics>=0.15.0` no extra `analysis` (saída declarada, `origin_outputs`).
- Requer `quantilica-cli>=0.30.0` (marca `pending_publication`). Com host anterior a marca é ignorada e o 404 desses meses volta a ser erro. (Correção posterior: a marca existe desde a 0.30.0, mas o plugin passa a pedir a 0.30.2 por causa das opções `probe_*` da 0.11.4.)
- A suíte roda sem os DataContracts (a conftest os desliga), salvo nos testes marcados `contrato_real`.

## [0.10.1] - 2026-11-19

### Alterado

- **Build do lake sem mudança não lê o bruto.** Um arquivo (inclusive ZIP/7z) que já está no lake com o mesmo sha256 é pulado antes de ser extraído ou lido, e o sha256 vem do sidecar `.manifest.json` (`quantilica.analytics.lake.sha256_file`) em vez de uma leitura completa; vale também para os anexos de `atrasos-cancelamentos`. Planilha de várias abas, que grava uma chave por aba, ainda é lida para saber as abas.
- Piso do `quantilica-analytics` em 0.14.0 (sha256 pelo sidecar).

### Corrigido

- A conferência de "já está no lake" (`is_current`) fica dentro do tratamento de erro: um erro de E/S ao calcular o sha256 do bruto (montagem de rede) não derruba mais o `convert`; o arquivo segue para o caminho completo, que reporta o erro dele. O mesmo vale para o sha256 dos anexos de `atrasos-cancelamentos` e para o roteamento do grupo (que hasheia os arquivos sem sufixo de anexo): viram erro de arquivo em `errors`.
- CI e infraestrutura alinhados ao template (fetcher-template v0.2.1).

## [0.10.0] - 2026-11-16
### Alterado
- **Quebra de layout no lake: `atrasos-cancelamentos` passa a um Parquet por anexo e mês, com proveniência.** Os anexos (I, II e III) têm esquemas e granularidades diferentes (10, 9 e 8 colunas na maioria dos meses), então não são juntados: o agrupamento é por tabela. Em `anac/atrasos-cancelamentos/ano=AAAA/mes=MM/`:
  - antes: `atrasos-cancelamentos_AAAA-MM_anexo-i.parquet`, `..._anexo-ii.parquet`, `..._anexo-iii.parquet` e, nos meses baixados por versões antigas, também `atrasos-cancelamentos_AAAA-MM.parquet` (4 arquivos por mês);
  - depois: `atrasos-cancelamentos_AAAAMM_anexo-i.parquet`, `..._anexo-ii.parquet`, `..._anexo-iii.parquet` (3 por mês), cada um com a coluna `_origem` (o arquivo bruto de origem) e o rodapé `quantilica.members` (sha256 e linhas).
  - As pastas `ano=`/`mes=` não mudam. Na reconversão, o Parquet antigo do anexo e o da cópia sem sufixo saem sozinhos depois que o novo é publicado (só se o sha256 de origem for o do anexo); o que sobrar com o nome antigo é resíduo e pode ser apagado.
- O arquivo bruto sem sufixo de anexo (`atrasos-cancelamentos_AAAA-MM@data.csv`), gravado por versões antigas do fetcher, é byte a byte igual a um dos anexos (conferido pelo sha256 dos manifests de 284 meses). Deixa de ser convertido: o lake antigo guardava as linhas desse anexo duas vezes. O inventário o devolve como `gemeo`. Numa partição que tem anexos, o arquivo sem sufixo cujo sha256 não é o de nenhum anexo é versão antiga de um anexo revisado: não é convertido, o inventário o dá como `superado` e o log avisa; o Parquet antigo dele, se existir, vai para `errors` para ser removido. Só numa partição sem nenhum anexo o arquivo sem sufixo é uma tabela.
- Um anexo novo ou alterado reescreve só o Parquet do seu mês; os que já estão no lake são pulados sem ler o bruto. `contract_version` (1) e `converter_version` ("1") ficam no rodapé: mudar a normalização ou a leitura e subir uma delas reconverte.
- Parquet antigo mantido na migração (sha256 de origem diferente do anexo atual, por exemplo um anexo revisado depois da última conversão) vai para `errors`, com o caminho: as linhas dele ficam duplicadas até você apagá-lo. O sha256 de cada arquivo é calculado uma vez e passado ao `write_group`.
- Exige `quantilica-analytics>=0.12.0` no extra `analysis` (`write_group`). Os outros grupos continuam com um Parquet por arquivo bruto.
- Documentação dos dados de `atrasos-cancelamentos`: seção "No lake" e cuidados de uso.

### Adicionado
- Testes de equivalência do agrupamento: o conteúdo do lake por arquivo de origem (linhas, colunas e tipos, linhas ordenadas) é igual ao do conversor anterior (`tests/golden/lake_antes_do_agrupamento.json`, gerado antes da mudança), mais segunda execução sem reescrita, migração do layout antigo sem linhas duplicadas, inventário e `lake_audit` limpo.

## [0.9.1] - 2026-11-15
### Adicionado
- Documentação dos dados em `docs/`, conforme a norma de documentação dos dados: página da fonte e página de cada um dos 23 datasets, com o dicionário de todas as colunas (descrição oficial da ANAC onde existe) e esquema de referência. Um teste a verifica. `aero-heliponto-privado` está como `parcial` (veja a página).

### Corrigido
- CI: o pyproject declara o PyPI antes do índice Quantilica (`[[tool.uv.index]]`), e o workflow perde `--index` e `--index-strategy`. Com a estratégia padrão `first-index`, o `uv sync` só consulta o índice para o que não está no PyPI (`quantilica-analytics`) e deixa de receber o 503 intermitente que o GitHub Pages devolve a caminhos inexistentes.
- `reader`: os fallbacks de leitura (CSV em codificação alternativa, NDJSON relido com `ignore_errors`, JSON de páginas unidas e `from_dicts` com tipos mistos) registram em log o motivo da falha, em vez de engolir o erro em silêncio. Sem mudança de comportamento.

## [0.9.0] - 2026-11-14

### Corrigido
- `convert_one` (`wrangling`) não deixa mais a pasta `quantilica_extract_*` no temp do sistema quando o ZIP tem subpasta: removia só a pasta do arquivo extraído, não a raiz da extração.
- `lake build`: a limpeza da extração rodava sobre um `tmp_dir` que nunca era atribuído (sempre `None`), então toda extração de ZIP/7z ficava no temp. A extração passa a ficar sob um gerenciador de contexto (`extracted_data`, novo em `anac_fetcher.reader`), que remove a raiz inteira em sucesso, em erro e em interrupção. Nenhum caminho do fetcher chama mais `decompress` (que cria a pasta sozinho e que o core 0.22.0 passa a avisar com `DeprecationWarning`).

### Alterado
- Depende de `quantilica-core>=0.22.0` (era `>=0.19.0`), que traz `extracted_archive`.

### Adicionado
- `anac_fetcher.reader.extracted_data(path)`: gerenciador de contexto que descompacta um ZIP/7z e sempre remove a raiz da extração; falhas sobem como `RuntimeError`, como em `decompress`.
- Testes: ZIP com subpasta sem resíduo de `quantilica_extract_*` no `TMPDIR` (`convert_one` e `lake build`) e sem `DeprecationWarning` do core.
- Testes: identidade do registro conferida.

## [0.8.0] - 2026-11-14

### Corrigido
- `aero-pistas-pouso` e `aero-posicoes-estacionamento` passam a ser lidos do JSON publicado junto (o CSV vem sem linha de cabeçalho: a primeira linha de dados virava os nomes das colunas). O arquivo do lake muda de `...-csv.parquet` para `...-json.parquet`: apague o antigo antes do `lake build --force`.
- Nomes de coluna inválidos (vazio, controle, quebra de linha, acima de 128 caracteres, repetido) são corrigidos na leitura; espaços nas pontas e `__UNNAMED__N` não mudam.

### Adicionado
- O fetcher declara os fatos da fonte (`FetcherInfo`: id canônico, apelidos, órgão, licença, página e cadência) para o registro de fetchers da Quantilica.

### Alterado
- Requer `quantilica-core>=0.19.0` (e `quantilica-cli>=0.17.0` como host).
- `FetcherInfo.licenca` passa a declarar a licença da fonte: Sem licença declarada; dados públicos pela Lei 12.527/2011 (LAI) e Decreto 8.777/2016.

## [0.7.1] - 2026-11-06

### Alterado
- O comando `discover` imprime pelo console Rich compartilhado em vez de `typer.echo`; as mensagens e a saída `--json` (JSON puro) não mudam.

## [0.7.0] - 2026-11-05

### Adicionado

- Comando `discover`: lista meses de `movimentacao` publicados no servidor além do
  último catalogado (`--json`, `--fail-on-change`).

### Corrigido

- `movimentacao`: o catálogo deixa de gerar meses sem arquivo no servidor
  (2026-01 a 2026-09 davam 404, pois a ANAC só publicou até 2025-12). O fim do
  catálogo é a constante `LAST_PUBLISHED`.

## [0.6.3] - 2026-11-04

### Corrigido
- Sem o extra `analysis`, o comando `convert` termina com código 1 e a instrução de instalação (`quantilica install anac --extra analysis`), sem traceback.

### Alterado
- O diretório de saída padrão (`/data/anac`) passa a ser declarado explicitamente no plugin; o valor não muda.

## [0.6.2] - 2026-11-04

### Corrigido
- Política de frescor volta a F2 (`HEAD_FALLBACK_GET`): `REMOTE_ONLY` (F3, para fontes sem validadores) causava re-download diário de fontes com Last-Modified/ETag, porque descartava o Last-Modified e o nome do arquivo caía em `@hoje`.
- A movimentação aeroportuária deixa de perder a primeira linha de dados nos CSV que
  começam direto pelo cabeçalho (sem a linha "Atualizado em"): antes essa linha virava
  o nome das colunas no Parquet. A linha de abertura só é descartada quando é mesmo
  "Atualizado em", com ou sem marca de ordem de bytes (BOM).
- `convert` não repete no Parquet as colunas que já são partição (`ANO` e `MES` na
  movimentação aeroportuária). Repetidas, elas sombreavam a partição `ano`/`mes` e o
  DuckDB devolvia valor nulo; a verificação do lake acusava a divergência.

### Alterado
- Exige `quantilica-core>=0.16.0`.

## [0.6.1] - 2026-10-30

### Adicionado
- Método opcional `inventory()` no conversor do lake: para cada arquivo bruto, informa
  o dataset que o `convert` vai alimentar ou o motivo de ignorá-lo — gêmeo de outro
  formato, arquivo não tabular (PDF, imagem, documento, mapa) ou versão anterior do
  mesmo formato. Ferramentas de auditoria de cobertura passam a usar esse mapa em vez
  de heurísticas por extensão e nome.

### Corrigido
- A descoberta de arquivos brutos ignora restos `.tmp` de escrita interrompida, que
  podiam ser lidos como se fossem dados.

## [0.6.0] - 2026-10-29

### Corrigido
- `convert` separa o cadastro vigente do histórico mensal em `drones` e `rab`: o
  histórico fica com o nome do grupo e o cadastro (`-atual-csv`) vai para `<grupo>-atual`.
  Antes, partições de profundidades diferentes no mesmo dataset impediam o DuckDB de
  ler o lake ("Hive partition mismatch").
- `read_json` lê os JSON com várias páginas concatenadas (`[...][...]`, em
  `dados-estatisticos`), que antes falhavam com "Extra data".
- `convert` converte um só formato de cada conteúdo publicado em vários (`-csv`,
  `-json`, `-xls`): CSV, depois XLSX, XLS e JSON, na versão mais recente. Antes os
  formatos geravam linhas duplicadas no lake ou se sobrescreviam, e o JSON de 471 MB de
  `empresas-aereas` levava o leitor a ~190 GB de memória.
- `read_json` lê JSON em Latin-1 (anexos de `atrasos-cancelamentos`) e NDJSON (um
  objeto por linha, como `empresas-aereas` e `aerodromos-*`), em streaming; listas viram
  texto separado por `; `.
- `empresas-aereas` usa o JSON: o CSV vem quebrado da origem. `read_csv` recusa de
  imediato um CSV com linha de mais de 1 MB, que antes levava o leitor a dezenas de GB.
- `read_csv` lê CSV com aspas desbalanceadas (RAB) como último recurso, sem tratar
  aspas e removendo-as das pontas dos valores.

## [0.5.0] - 2026-10-27

### Adicionado
- Módulo `anac_fetcher.lake` e entry point `quantilica.lake`: conversão direta dos arquivos abertos da ANAC para o lake Parquet particionado no formato Hive (`ano=/mes=` para VRA e Dados Estatísticos, `ano=` para anuais e sem partição para cadastros estáticos).
- Comandos CLI `convert` e `pipeline` integrados via SDK do `FetcherApp`, com suporte a `--lake`, `--dataset` e `--force`.
- Extra `analysis` atualizado para `quantilica-analytics>=0.5.0`.
- Dependência `quantilica-core` atualizada para `>=0.13.0`, primeira versão com o contrato do lake.

## [0.4.3] - 2026-10-20

### Alterado
- `reader`: delega leitura de manifest sidecar a `quantilica-core` (`read_manifest_sidecar`).
- Dependências atualizadas: `quantilica-core>=0.12.0` e `quantilica-analytics>=0.4.0`.
- Atualização de docstrings e limpeza interna.

## [0.4.2] - 2026-10-14

### Corrigido

- `plugin.py`: a dica de instalação do extra `analysis` mandava `pip install anac-fetcher[analysis]`, que não funciona para fetchers do Fluxo B (fora do PyPI), e o Rich ainda engolia o `[analysis]` por tratá-lo como marcação, deixando só `pip install anac-fetcher`. Agora a mensagem é `quantilica install anac --extra analysis`. Nos guards de `reader.py`, `wrangling.py` e `contracts.py`, que atendem quem importa o pacote, a mensagem é `uv add 'anac-fetcher[analysis]' --index https://index.quantilica.com/simple/`.

### Alterado
- `README.md`: a seção de instalação deixa de mandar `pip install` (fetchers do Fluxo B não estão no PyPI) e passa a mostrar `quantilica install anac` (com `--extra analysis`) e `uv add --index` para uso como biblioteca.
- `cli.py` protege o import do plugin; sem o host a CLI standalone sai com
  código 1 e orienta `quantilica install <fonte>`.
- `reader.decompress` agora delega a descompressão de arquivos brutos para `quantilica.core.files.decompress_archive`, eliminando lógica local duplicada.
- `cli.py` ganha o bloco `if __name__ == "__main__": main()` (paridade com
  `bcb-sgs-fetcher`).
- `reader.py`, `contracts.py` e `wrangling.py`: imports de `polars`/
  `quantilica.analytics` agora falham com mensagem acionável orientando o
  extra `analysis` (`uv add 'anac-fetcher[analysis]' --index https://index.quantilica.com/simple/`).
- Extra `analysis` declara `polars>=1.0.0` explicitamente.

## [0.4.1] - 2026-10-02

### Alterado

- **Padronização/deduplicação:** `reader.normalize_dtypes` delega a
  conversão de números brasileiros a
  `quantilica.analytics.reader.normalize_brazilian_numbers` (eliminada a
  reimplantação local de vírgula decimal/sentinela).
- **Padronização/deduplicação:** `reader.write_parquet` delega ao
  `quantilica.analytics.writer.to_parquet` canônico — escrita atômica
  (write-temp-rename) e, com manifest do download reconstruído do sidecar do
  arquivo bruto, proveniência `quantilica.*` injetada no Parquet + sidecar
  `.manifest.json` escrito ao lado do destino.
- **Padronização/deduplicação:** `plugin.py` usa o resolver canônico `make_resolve_groups`
  (`quantilica.cli.sdk`); removido o loop duplicado de resolução de grupos.
- Extra `[analysis]`: pin elevado para `quantilica-analytics>=0.3.0`
  (`normalize_brazilian_numbers` + `to_parquet` + `manifest_to_metadata`).

## [0.4.0] - 2026-08-29

### Adicionado

- Camada de extração e tratamento de dados (padrão `pdet-fetcher`/`anp-fetcher`):
  `reader.py` (leitura tipada de CSV/XLS/XLSX/JSON — preâmbulo "Atualizado em:"
  e separador auto-detectados, linhas ragged truncadas, BOM/modos mistos de
  JSON tolerados; Parquet com proveniência `quantilica.*` do manifest sidecar)
  e `wrangling.py` (`convert_group` idempotente por grupo + `extract_schema`).
  Comando `convert` agora aceita `[GROUPS]...` e o `pipeline` repassa a seleção
  ao passo de conversão. Extra `[analysis]` ganhou `quantilica-analytics` e
  `fastexcel`. Grupos-chave (`ocorrencias`, `recomendacoes-seguranca`, `vra`,
  `aero-lista-publicos`) validados por `DataContract`.
- 6 novos grupos de dados: `dados-estatisticos` (Dados Estatísticos do
  Transporte Aéreo), `drones` (cadastro SISANT, snapshot + histórico mensal
  desde 2022-08), `atrasos-cancelamentos` (percentuais de atrasos e
  cancelamentos, mensal desde 2000), `empresas-aereas` (empresas aéreas
  nacionais), `movimentacao-aeroportuaria` (movimentação aeroportuária,
  mensal desde 2019, apenas CSV) e `recomendacoes-seguranca` (recomendações
  de segurança aeronáutica) — ampliando o catálogo de 4 para 10 grupos e de
  ~700 para ~3.0k datasets.

## [0.3.0] - 2026-08-07
### Alterado
- Refatoração arquitetural: Remoção de dependências (`quantilica-cli` e `quantilica-catalog`) e limpeza de imports. Os fetchers agora são pacotes de extração puros, dependendo estritamente do `quantilica-core`.

## [0.1.0] - 2026-07-21

### Adicionado

- Catálogo inicial com 4 grupos de dados: `vra` (Voo Regular Ativo, mensal
  desde 2000), `rab` (Registro Aeronáutico Brasileiro, snapshot atual +
  histórico mensal desde 2017), `ocorrencias` (Ocorrências Aeronáuticas do
  CENIPA) e 13 subgrupos de `aerodromos` (infraestrutura de aeródromos
  públicos e privados), todos servidos por
  `sistemas.anac.gov.br/dadosabertos`.
- CLI standalone (`anac-fetcher`, `argparse`) e plugin Typer/Rich para
  `quantilica-cli` (`quantilica anac`), com os comandos `sync` e `discover`.
- Manifestos de proveniência (`DownloadManifest`) via `quantilica-core` em
  todo download.
- Flag `--sleeptime` (padrão 0.3s) em `sync`, aplicando uma pequena pausa
  entre downloads dentro de um grupo — cortesia ao servidor em lotes
  grandes (ex.: grupo `rab`, ~250 arquivos).

### Corrigido

- `cli.py` não suprimia os loggers verbosos de terceiros (`quantilica.core`,
  `httpx` via `log_step`) fora do modo `--verbose`, conforme
  `docs/docs/normas/cli-fetchers.md` §2.6 — padronizado com os demais
  fetchers do ecossistema.
