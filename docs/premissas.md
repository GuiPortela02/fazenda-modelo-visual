# Premissas do cenário

> **Todos os valores são FICTÍCIOS**, criados para o projeto. A única exceção é o preço do diesel (ANP, dado público).
> Os custos por hectare foram calibrados apenas na **ordem de grandeza** de referências públicas (seção 7); não representam
> nenhuma empresa real, nem a empresa em que o autor trabalha.
> Texto gerado por `scripts/gerador/gerar_docs.py` a partir dos dados; semente fixa `20261220`.

## 1. A empresa

**Agro Santa Aurora** (fictícia): 3 fazendas no sul de Mato Grosso, cerca de **12 mil ha**, **40 talhões**, soja na 1a safra
e milho na 2a safra (milho em ~73% da área, em 28 dos 40 talhões). Ano-safra de **set a ago** (safra 2026/27 = set/2026 a ago/2027).

| Fazenda | Nome (fictício) | Município | Talhões | Área (ha) | Arrendada | Área com milho 2a safra (ha) | Talhões c/ aplicação aérea | Talhões c/ colheita terceirizada |
|---|---|---|---|---|---|---|---|---|
| FZ01 | Fazenda Boa Vista | Itiquira | 16 | 5.000,0 | 54% | 3.511,3 | 5 | 4 |
| FZ02 | Fazenda Tres Lagoas | Pedra Preta | 14 | 4.200,0 | 31% | 3.345,5 | 6 | 7 |
| FZ03 | Fazenda Ipe Roxo | Sao Jose do Povo | 10 | 2.800,0 | 35% | 1.921,0 | 2 | 3 |
| Total |  |  | 40 | 12.000,0 | 42% | 8.777,8 | 13 | 14 |

Municípios reais do sul de MT são usados só como cenário; fazendas, talhões, fornecedores e pessoas são inventados.

## 2. Safras e narrativa

Três safras: **2024/25** e **2025/26** fechadas (set a ago completos) e **2026/27** em andamento, com realizado até **30/11/2026**.
O orçamento das três safras tem os 12 meses.

| Safra | Situação | Soja orçada (sc/ha) | Soja realizada (sc/ha) | Milho orçado (sc/ha) | Milho realizado (sc/ha) | Diesel orçado (R$/l) |
|---|---|---|---|---|---|---|
| 2024/25 | fechada | 62,0 | 64,2 | 110,0 | 111,8 | 5,84 |
| 2025/26 | fechada | 62,0 | 57,7 | 110,0 | 103,1 | 5,89 |
| 2026/27 | em andamento (realizado até 30/11/2026) | 63,0 | - | 112,0 | - | 6,70 |

Narrativa de cada safra (realizado contra orçado; as causas são premissas do gerador, os efeitos aparecem nos dados):

| Safra | O que aconteceu (fictício) |
|---|---|
| 2024/25 | Fertilizantes ~7% mais caros que o orçado; defensivos com dose +3%; peças de manutenção +6%; viagens bem abaixo do orçado. Produtividade da soja acima do orçamento. |
| 2025/26 | Início seco: plantio da soja atrasado ~8 dias, mais aplicações de defensivos (dose +10%) e menos produtividade (soja ~58 sc/ha, milho ~103 sc/ha). Fertilizantes ~7% mais baratos que o orçado, o que compensa parte do estouro. **Diesel acima do orçado** porque o preço real da ANP subiu a partir de mar/2026 (mais litros por ha: +4%). |
| 2026/27 | Safra em andamento: só soja (preparo, plantio, tratos iniciais) e custos fixos até nov/26. Fertilizantes +4%, defensivos +5% de dose. Diesel acima do orçado (ANP em alta no segundo semestre de 2026). |

## 3. Diesel (dado real, ANP)

- **Fonte:** ANP, Levantamento de Preços de Combustíveis, serie mensal por Estado (preço médio de revenda, R$/l), recorte MT/GO/MS, diesel comum e S10, a partir de jan/2023.
- **URL:** https://www.gov.br/anp/pt-br/assuntos/precos-e-defesa-da-concorrencia/precos/precos-revenda-e-de-distribuicao-combustiveis/shlp/mensal/mensal-estados-desde-jan2013.xlsx
- **Data de acesso:** 20/12/2026. Serie disponível até nov/2026.
- **Como o projeto usa:** preço realizado = preço médio ANP **MT, diesel S10**, do mês, menos **4% de desconto** de distribuidor (premissa fictícia) e pequena variação de lote.
  Preço orçado da safra = média ANP S10 MT de jun a ago anteriores a safra, também com o desconto.
- Referência: média S10 MT jun-ago/2024 = R$ 6,09/l; jun-ago/2025 = R$ 6,14/l; jun-ago/2026 = R$ 6,98/l.
- O preço é **médio estadual de revenda (posto)**, não o preço que uma fazenda paga na compra a granel; por isso o desconto é uma premissa, não um dado.
- Para atualizar: `python scripts/gerador/baixar_anp.py` (e depois rodar o gerador de novo; os valores do diesel mudam).

## 4. Operações, doses e consumo (por hectare, base orçada)

Soja (11 operações) e milho 2a safra (8 operações) em `scripts/gerador/gerar_dados.py` (`PASSES`), com janela de datas, doses e litros de diesel por ha:

- **Soja:** calagem, dessecação, plantio e adubação de base (set-nov), herbicida pos, foliar, 3 fungicidas, 2 inseticidas, colheita (jan-mar). ~49 l diesel/ha.
- **Milho 2a safra:** plantio e adubação (jan-mar, depois da colheita da soja no mesmo talhão), herbicida, 2 inseticidas, cobertura de ureia, 2 fungicidas, colheita (jun-ago). ~41 l diesel/ha.
- ~30% dos talhões recebem fungicida/inseticida tardio por **avião** (serviço terceirizado) e ~25% tem **colheita terceirizada**; nesses casos não ha diesel próprio.
- Cada operação é dividida em 1 a 4 dias de trabalho por talhão (apontamentos). Doses e preços realizados variam por talhão/mês (ruído fictício de ~4% e ~1,5%).

As doses e preços unitários orçados de cada item estão em `data/raw/orcamento_premissas.csv`.

## 5. Custo orçado por hectare (R$/ha, por conta, centros produtivos SOJ e MIL)

Soja = 12.000 ha; milho = 8.778 ha. Frota/oficina e administração ficam em centros próprios (tabela seguinte).

| Conta | Descrição | 24/25 soja | 24/25 milho | 25/26 soja | 25/26 milho | 26/27 soja | 26/27 milho |
|---|---|---|---|---|---|---|---|
| 1.01.001 | Sementes de soja | 408 | 0 | 428 | 0 | 440 | 0 |
| 1.01.002 | Sementes de milho | 0 | 510 | 0 | 536 | 0 | 551 |
| 1.01.003 | Tratamento de sementes e inoculantes | 82 | 58 | 86 | 61 | 89 | 63 |
| 1.02.001 | Fertilizantes fosfatados | 1.270 | 539 | 1.320 | 560 | 1.231 | 522 |
| 1.02.002 | Fertilizantes potassicos | 442 | 236 | 460 | 246 | 429 | 229 |
| 1.02.003 | Fertilizantes nitrogenados | 0 | 670 | 0 | 696 | 0 | 650 |
| 1.02.004 | Calcario e gesso | 87 | 0 | 91 | 0 | 95 | 0 |
| 1.02.005 | Micronutrientes e foliares | 76 | 0 | 79 | 0 | 74 | 0 |
| 1.03.001 | Herbicidas | 176 | 92 | 180 | 94 | 178 | 93 |
| 1.03.002 | Fungicidas | 622 | 344 | 634 | 351 | 628 | 347 |
| 1.03.003 | Inseticidas | 197 | 152 | 201 | 155 | 199 | 153 |
| 1.03.004 | Adjuvantes e oleos | 53 | 35 | 54 | 36 | 54 | 35 |
| 1.04.001 | Consultoria agronomica | 48 | 40 | 51 | 42 | 53 | 44 |
| 1.04.002 | Analises de solo e foliares | 14 | 10 | 15 | 11 | 15 | 11 |
| 2.01.001 | Diesel S10 | 239 | 187 | 241 | 189 | 274 | 215 |
| 2.03.002 | Safristas e diaristas | 55 | 40 | 58 | 42 | 60 | 44 |
| 2.03.003 | Alimentacao e alojamento | 38 | 28 | 40 | 30 | 42 | 31 |
| 2.04.001 | Aplicacao aerea | 43 | 44 | 45 | 47 | 47 | 49 |
| 2.04.002 | Colheita terceirizada | 84 | 93 | 89 | 99 | 92 | 102 |
| 2.04.003 | Frete e transporte | 211 | 396 | 223 | 420 | 236 | 444 |
| 2.04.004 | Secagem e armazenagem | 56 | 176 | 59 | 187 | 62 | 197 |
| 2.05.001 | Arrendamento de terras | 589 | 0 | 625 | 0 | 648 | 0 |
|  | **Total direto (centros SOJ e MIL)** | **4.791** | **3.650** | **4.981** | **3.799** | **4.946** | **3.779** |

Contas que ficam em centros indiretos (R$ por **hectare físico**, 12.000 ha):

| Conta | Descrição | orçado 24/25 (R$/ha físico) | orçado 25/26 | orçado 26/27 |
|---|---|---|---|---|
| 2.01.002 | Lubrificantes e graxas | 55 | 58 | 60 |
| 2.02.001 | Pecas e componentes | 280 | 297 | 308 |
| 2.02.002 | Pneus e esteiras | 80 | 85 | 88 |
| 2.02.003 | Oficina terceirizada | 100 | 106 | 110 |
| 2.03.001 | Salarios de operadores | 540 | 572 | 594 |
| 3.xx | Administração central (todas as contas 3.*) - R$ por ha físico | 405 | 429 | 445 |

Orçamento total (todos os centros): 2024/25 = R$ 107.047.179; 2025/26 = R$ 111.691.303; 2026/27 = R$ 111.801.645.
Reajuste geral do orçamento entre safras: 2025/26 +6%, 2026/27 +10% sobre a base 2024/25 (inflação fictícia); insumos tem índices próprios.

Regras dos custos:

- **Insumos (contas 1.01 a 1.03):** de baixo para cima: dose/ha x preço x área aplicada, linha a linha em `insumos_movimentacao.csv`; cada linha esta ligada a um lançamento do ERP (`id_lancamento`).
- **Diesel (2.01.001):** litros apontados x preço ANP do mês.
- **Serviços (2.04.*):** avião R$ 42/ha; colheita terceirizada R$ 260/ha (soja) e R$ 230/ha (milho); frete R$ 3,40/sc (soja) e R$ 3,60/sc (milho); secagem/armazenagem R$ 0,90/sc e R$ 1,60/sc (base 2024/25, reajustados pelo índice geral); frete e secagem dependem da produção colhida.
- **Arrendamento (2.05.001):** 12 sc de soja/ha x R$ 118/sc (preço de referência fictício) sobre os talhões arrendados; 2 parcelas (dez e abr), no centro de custo da soja.
- **Frota e oficina (centros FRT):** peças, pneus, oficina, lubrificantes e salários de operadores; são custo **indireto** a ser rateado por área cultivada na F4.
- **Administração (ADM-CEN):** custo fixo anual (~R$ 4,9 mi na base 2024/25), contas 3.*, a ratear por área na F4.
- Contas **top-down** (peças, salários, consultoria, safristas, alimentação, administrativas): orçado = R$/ha ou valor anual x perfil mensal; realizado = orçado x viés da safra x variação aleatória.

## 6. Produção e produtividade

Orçado: soja 62 sc/ha (63 em 2026/27); milho 110 sc/ha (112 em 2026/27). Realizado por talhão com variação de ~5% e solo arenoso ~7% abaixo;
no milho, plantio após a janela reduz a produtividade (0,35% por dia de atraso). A produção de 2026/27 ainda não existe (colheita a partir de jan/2027).
Sacas de 60 kg. **Não há preço de venda nem receita** nesta etapa (só custos).

## 7. Referências de ordem de grandeza (não são dados do projeto)

Os valores abaixo vem de notícias que reproduzem os estudos do **IMEA/Senar-MT (CPA-MT)**; confira os números no relatório original do IMEA antes de citar.

| Referência (MT) | Ordem de grandeza reportada |
|---|---|
| Soja 2026/27 | custeio ~R$ 4.200 a 4.435/ha; custo operacional efetivo (COE) ~R$ 6.012/ha; custo total ~R$ 8.171/ha |
| Soja 2025/26 | custo total ~R$ 7.658/ha |
| Milho 2a safra 2025/26 | custeio ~R$ 3.295 a 3.320/ha; COE ~R$ 4.783 a 4.806/ha; custo operacional total ~R$ 5.372 a 5.394/ha; produtividade projetada ~116,6 sc/ha |

Fontes consultadas (acesso em 20/12/2026):

- Revista Cultivar, "Custos da safra 2025/26 sobem em Mato Grosso": https://revistacultivar.com.br/noticias/custos-da-safra-2025-26-sobem-em-mato-grosso
- CNA, "Custo da soja sobe e rentabilidade deve cair 35% na safra 26/27, aponta estudo do Imea/Senar-MT": https://cnabrasil.org.br/noticias/custo-da-soja-sobe-e-rentabilidade-deve-cair-35-na-safra-26-27-aponta-estudo-do-imea-senar-mt
- CNA, "Imea e Senar-MT divulgam resultados do CPA 2025/26": https://cnabrasil.org.br/noticias/imea-e-senar-mt-divulgam-resultados-do-cpa-2025-26-e-revelam-cenarios-de-custos-e-rentabilidade
- Conab: usada só como **metodologia** de custo de produção (categorias COE, COT e custo total). Não foram usados valores por hectare da Conab para MT.

Comparação: no gerador, o custo direto da soja fica em ~R$ 4.900/ha e o do milho em ~R$ 3.800/ha; com frota e administração rateadas por área
(rateio simples, só para conferir; o definitivo é da F4) ficam em ~R$ 5.850/ha (soja) e ~R$ 4.700/ha (milho). **Mesma ordem de grandeza** das referências,
sem a pretensão de reproduzi-las: depreciação, custo de oportunidade e despesas financeiras não estão no cenário.

## 8. Limites conhecidos

- Sem depreciação, juros, impostos sobre receita e preço de venda.
- Moeda sem inflação explicita dentro da safra (os índices são por safra).
- Um único preço de diesel (MT, S10) para todas as fazendas.
- Não há estoque de insumos: o consumo é o custo (compra e consumo coincidem).
