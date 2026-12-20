# Dicionário de dados (`data/raw/`)

> Dados **fictícios** (empresa Agro Santa Aurora), exceto `precos_diesel_anp.csv` (ANP, público).
> Todas as colunas dos CSV chegam como **texto**: o tipo certo (data, número) é responsabilidade da transformação no Power Query.

## Convenção dos arquivos (padrão "export de ERP brasileiro")

| Item | Regra |
|---|---|
| Separador de colunas | ponto e vírgula `;` |
| Decimal | vírgula (`1234,56`), sem separador de milhar (exceto nos erros injetados) |
| Datas | `dd/MM/aaaa` (exceto nos erros injetados) |
| Codificação | UTF-8, quebra de linha CRLF |
| Chaves | códigos em texto (`FZ01-T03`, `1.02.001`) |
| Safra | **não existe coluna de safra** nos lançamentos nem nos apontamentos: o ano-safra (set a ago) é derivado da data no modelo (`dCalendario`) |

Relacionamentos pensados para o modelo estrela (F2): fatos `fRealizado`, `fOrcado`, `fOperacoes`, `fInsumos`, `fProducao`; dimensões
`dCalendario`, `dConta`, `dCentroCusto`, `dTalhao`, `dCultura`, `dAtividade`, `dInsumo`.

## Cadastros

### `cadastro_fazendas.csv` (3 linhas) -> dimensão de fazenda (parte de `dCentroCusto`/`dTalhao`)
| Coluna | Descrição |
|---|---|
| cod_fazenda | Chave (`FZ01`..`FZ03`) |
| nome_fazenda | Nome fictício |
| municipio, uf | Município de MT (cenário) |
| area_total_ha | Área total da fazenda (soma dos talhões) |

### `cadastro_talhoes.csv` (40 linhas) -> `dTalhao`
| Coluna | Descrição |
|---|---|
| cod_talhao | Chave (`FZ01-T01`) |
| cod_fazenda | FK para fazendas |
| area_ha | Área do talhão (ha) |
| regime_posse | `Propria` ou `Arrendada` |
| tipo_solo | `Argiloso`, `Textura media`, `Arenoso` |
| tem_milho_2a_safra | `S` se recebe milho depois da soja |
| aplicacao_aerea | `S` se fungicida/inseticida tardio é feito por avião |
| colheita_terceirizada | `S` se a colheita é feita por terceiro |

### `cadastro_culturas.csv` -> `dCultura`
`cod_cultura` (`SOJ`, `MIL`), `descricao`, `ciclo` (1a ou 2a safra), `unidade_producao` (`sc 60 kg`).

### `cadastro_centros_custo.csv` (10 linhas) -> `dCentroCusto`
| Coluna | Descrição |
|---|---|
| cod_cc | Chave: `FZxx-SOJ`, `FZxx-MIL` (produtivos), `FZxx-FRT` (frota e oficina, indireto), `ADM-CEN` (administração central) |
| descricao | Nome |
| cod_fazenda | FZ (vazio em `ADM-CEN`) |
| cod_cultura | Cultura do centro produtivo (vazio em FRT e ADM) |
| tipo_cc | `Produtivo`, `Indireto (frota)`, `Administrativo` |
| criterio_rateio | Base de rateio prevista para a F4 (`Area cultivada por cultura`, `Area total das fazendas`) |

### `cadastro_atividades.csv` (9 linhas) -> `dAtividade`
`cod_atividade` (`CAL`, `DES`, `PLA`, `COB`, `HRB`, `MIC`, `FUN`, `INS`, `COL`), `descricao`, `grupo` (`Preparo`, `Plantio`, `Tratos`, `Colheita`).

### `cadastro_insumos.csv` (18 linhas) -> `dInsumo`
`cod_insumo` (`INS001`..), `descricao`, `categoria` (`Sementes`, `Fertilizantes`, `Corretivos`, `Defensivos`), `unidade` (`kg`, `l`, `t`, `saco`, `dose`), `cod_conta` (conta contábil do insumo).

### `plano_contas.csv` (hierarquia de 3 níveis: 18 sintéticas, 37 analíticas ativas e 3 analíticas legadas inativas = 58 linhas) -> `dConta`
| Coluna | Descrição |
|---|---|
| cod_conta | Chave: `1`, `1.01`, `1.01.001` |
| descricao | Nome da conta |
| cod_conta_pai | Conta do nível acima (vazio no nível 1) |
| nivel | 1, 2 ou 3 |
| grupo | `Tecnicas` (1.*), `Operacionais` (2.*), `Administrativas` (3.*) |
| tipo_conta | `Sintetica` (agrupa) ou `Analitica` (recebe lançamento) |
| ativo | `S` ou `N` |
| data_inativacao | Data em que a conta foi desativada (só as 3 contas legadas: 31/12/2023) |
| tipo_custo | `Direto`, `Indireto (rateio)` (frota/oficina) ou `Administrativo` |
| criterio_rateio | Base de rateio da F4 (vazio para custo direto) |

## Orçamento

### `orcamento.xlsx` -> `fOrcado`
Uma aba por safra, **nome sem barra**: `2024-25`, `2025-26`, `2026-27`. Layout de planilha de planejamento, de propósito **não normalizado**:

- linhas 1 e 2: título e aviso; linha 3 vazia; **linha 4 = cabeçalho**; dados a partir da linha 5;
- colunas: `Conta`, `Descricao da conta`, `Centro de custo`, 12 meses (`set/24` ... `ago/25`, texto), `Total safra`;
- **última linha = `TOTAL`**; a coluna `Total safra` e a linha TOTAL são valores fixos, não fórmulas (devem ser removidos antes de somar);
- celula vazia = sem orçamento naquele mês. Valores em R$.
- Transformação esperada: promover cabeçalho na linha 4, remover linha `TOTAL` e coluna `Total safra`, despivotar meses, converter `set/24` em data.

### `orcamento_premissas.csv`
Premissas por safra e cultura que originam o orçado de insumos e serviços.
| Coluna | Descrição |
|---|---|
| safra | `2024/25` etc. |
| cod_cultura | `SOJ`/`MIL` |
| cod_item | Insumo (`INS...`), `DIESEL`, `PRODUTIVIDADE` ou tarifa (`SRV-AEREA`, `SRV-COLHEITA-TERC`, `SRV-FRETE`, `SRV-SECAGEM`) |
| descricao, categoria, unidade | Texto |
| quantidade_por_ha | Dose por ha (soma de todas as aplicações da safra); litros/ha no diesel; sc/ha na produtividade; 1 nas tarifas |
| preco_unitario | R$ por unidade orçada (R$/l no diesel) |

## Realizado

### `lancamentos_realizados.csv` (~8.900 linhas, **com erros injetados**) -> `fRealizado`
| Coluna | Descrição |
|---|---|
| id_lancamento | Chave do lançamento (`L000001`); aparece repetida nas duplicidades exatas |
| data_lancamento | Data (texto; ver erros) |
| cod_conta | FK para o plano de contas (analítica) |
| cod_cc | FK para centros de custo |
| historico | Texto livre do lançamento |
| fornecedor | Nome do fornecedor (fictício) ou `Folha de pagamento` |
| documento | `NF-`, `REQ-` (consumo de estoque) ou `FP-` (folha) |
| origem | `Estoque`, `Contas a pagar`, `Folha` |
| valor | R$ (texto; ver erros). Sempre positivo |

Granularidade: um insumo por dia por centro de custo (consumo), diesel por dia por centro, serviços por dia, contas fixas por mês (1 a 3 lançamentos). Cobre **01/09/2024 a 30/11/2026**.

### `apontamentos_operacionais.csv` (~3.400 linhas, **com erros**) -> `fOperacoes`
| Coluna | Descrição |
|---|---|
| id_apontamento | Chave (`A000001`) |
| data | Dia da operação (texto) |
| cod_talhao | FK para talhões |
| cod_cultura, cod_atividade | FKs |
| area_trabalhada_ha | Área feita no dia (ha); um talhão pode levar 1 a 4 dias por operação |
| horas_maquina | Horas de máquina (vazio quando terceirizada) |
| litros_diesel | Litros de diesel apontados (0 quando terceirizada) |
| execucao | `Propria`, `Terceirizada` ou `Terceirizada (aerea)` |

### `insumos_movimentacao.csv` (~8.400 linhas, limpo) -> `fInsumos`
Um movimento por insumo aplicado, por talhão, por dia de operação.
| Coluna | Descrição |
|---|---|
| id_movimento | Chave (`M000001`) |
| data, cod_talhao, cod_fazenda, cod_cultura, cod_atividade | Contexto da aplicação |
| cod_insumo | FK para insumos |
| quantidade, unidade | Quantidade aplicada |
| preco_unitario | R$ por unidade (preço do mês) |
| valor | quantidade x preço |
| id_lancamento | **Lançamento do ERP que contabiliza o consumo** (vários movimentos somam um lançamento: mesmo dia, centro e insumo) |

### `producao.csv` (204 linhas = 68 por safra, limpo) -> `fProducao`
Uma linha por safra x cultura x talhão (3 safras; milho só em 28 talhões).
| Coluna | Descrição |
|---|---|
| safra, cod_cultura, cod_talhao, area_ha | Chaves e área |
| produtividade_orcada_sc_ha | Orçada (sc 60 kg por ha) |
| produtividade_realizada_sc_ha, producao_realizada_sc | Realizadas (**vazias na safra 2026/27**, ainda sem colheita) |
| status | `Realizada` ou `Em andamento (estimativa = orcamento)` |

### `precos_diesel_anp.csv` (282 linhas, **dado real, ANP**) -> tabela de preço de combustível
| Coluna | Descrição |
|---|---|
| mes | Primeiro dia do mês (`01/mm/aaaa`) |
| uf | `MT`, `GO` ou `MS` |
| produto | `Diesel comum` ou `Diesel S10` |
| n_postos | Postos pesquisados |
| unidade | `R$/l` |
| preco_medio_revenda, preco_minimo_revenda, preco_maximo_revenda | R$/l, preço de revenda (posto) |
| fonte, url_fonte, data_acesso | Origem e data de acesso (obrigatórias) |

O gerador usa só `MT` + `Diesel S10`. Os demais estados/produto estão no arquivo para quem quiser comparar.

## Gabaritos (`docs/gabarito/`, **não carregar no modelo**)

| Arquivo | Conteúdo |
|---|---|
| erros_injetados.csv | Cada erro injetado: arquivo, id, tipo, campo, valor original e com erro |
| realizado_limpo.csv | Lançamentos verdadeiros (sem erros, sem duplicidade) com safra |
| orcamento_conferencia.csv | Orçado em formato longo (safra, cc, conta, mês, valor) para validar a leitura do Excel |

Detalhes dos erros: [erros-injetados.md](erros-injetados.md). Premissas do cenário: [premissas.md](premissas.md). Conferência: [checagem-sanidade.md](checagem-sanidade.md).
