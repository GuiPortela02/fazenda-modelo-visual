# -*- coding: utf-8 -*-
"""Gera docs/premissas.md e docs/erros-injetados.md a partir dos arquivos de data/raw e docs/gabarito.
(Os números dos textos vem dos dados; rode depois de gerar_dados.py.)  Uso: python gerar_docs.py"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW, GAB, DOCS = ROOT / "data" / "raw", ROOT / "docs" / "gabarito", ROOT / "docs"


def lc(p, **kw):
    return pd.read_csv(p, sep=";", dtype=str, keep_default_na=False, encoding="utf-8", **kw)


def n(s):
    s = str(s).strip()
    return np.nan if s == "" else float(s.replace(".", "").replace(",", ".")) if "," in s else float(s)


def br(x, d=0):
    return f"{x:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def tab(df):
    cols = list(df.columns)
    out = ["| " + " | ".join(cols) + " |", "|" + "|".join(["---"] * len(cols)) + "|"]
    out += ["| " + " | ".join(str(v) for v in r) + " |" for r in df.itertuples(index=False)]
    return "\n".join(out)


tal = lc(RAW / "cadastro_talhoes.csv")
tal["area"] = tal.area_ha.map(n)
faz = lc(RAW / "cadastro_fazendas.csv")
pc = lc(RAW / "plano_contas.csv").set_index("cod_conta")
prem = lc(RAW / "orcamento_premissas.csv")
prod = lc(RAW / "producao.csv")
conf = lc(GAB / "orcamento_conferencia.csv")
conf["v"] = conf.valor.map(n)
conf["cult"] = conf.cod_cc.str[-3:]
anp = lc(RAW / "precos_diesel_anp.csv")

# ------------------------------------------------------------------ areas
lin = []
for r in faz.itertuples():
    t = tal[tal.cod_fazenda == r.cod_fazenda]
    lin.append([r.cod_fazenda, r.nome_fazenda, r.municipio, len(t), br(t.area.sum(), 1),
                br(t[t.regime_posse == "Arrendada"].area.sum() / t.area.sum() * 100, 0) + "%",
                br(t[t.tem_milho_2a_safra == "S"].area.sum(), 1), int((t.aplicacao_aerea == "S").sum()), int((t.colheita_terceirizada == "S").sum())])
t = tal
lin.append(["Total", "", "", len(t), br(t.area.sum(), 1), br(t[t.regime_posse == "Arrendada"].area.sum() / t.area.sum() * 100, 0) + "%",
            br(t[t.tem_milho_2a_safra == "S"].area.sum(), 1), int((t.aplicacao_aerea == "S").sum()), int((t.colheita_terceirizada == "S").sum())])
t_areas = tab(pd.DataFrame(lin, columns=["Fazenda", "Nome (fictício)", "Município", "Talhões", "Área (ha)", "Arrendada", "Área com milho 2a safra (ha)",
                                         "Talhões c/ aplicação aérea", "Talhões c/ colheita terceirizada"]))

# ------------------------------------------------------------------ safras
sf = []
for s in ("2024/25", "2025/26", "2026/27"):
    p = prem[prem.safra == s]
    d = p[(p.cod_item == "DIESEL") & (p.cod_cultura == "SOJ")].iloc[0]
    po = lambda c: n(p[(p.cod_item == "PRODUTIVIDADE") & (p.cod_cultura == c)].quantidade_por_ha.iloc[0])
    pr = prod[(prod.safra == s) & (prod.produtividade_realizada_sc_ha != "")]
    rs = "-" if pr.empty else br(np.average(pr[pr.cod_cultura == "SOJ"].produtividade_realizada_sc_ha.map(n), weights=pr[pr.cod_cultura == "SOJ"].area_ha.map(n)), 1)
    rm = "-" if pr.empty else br(np.average(pr[pr.cod_cultura == "MIL"].produtividade_realizada_sc_ha.map(n), weights=pr[pr.cod_cultura == "MIL"].area_ha.map(n)), 1)
    sf.append([s, "fechada" if s != "2026/27" else "em andamento (realizado até 30/11/2026)", br(po("SOJ"), 1), rs, br(po("MIL"), 1), rm, br(n(d.preco_unitario), 2)])
t_safras = tab(pd.DataFrame(sf, columns=["Safra", "Situação", "Soja orçada (sc/ha)", "Soja realizada (sc/ha)", "Milho orçado (sc/ha)",
                                         "Milho realizado (sc/ha)", "Diesel orçado (R$/l)"]))

# ------------------------------------------------------------------ custo orçado por ha, por conta
areaS, areaM = tal.area.sum(), tal[tal.tem_milho_2a_safra == "S"].area.sum()
lin = []
for c in sorted(conf.cod_conta.unique()):
    if c.startswith(("2.01.002", "2.02", "2.03.001", "3.")):
        continue
    row = [c, pc.loc[c, "descricao"]]
    for s in ("2024/25", "2025/26", "2026/27"):
        for cult, a in (("SOJ", areaS), ("MIL", areaM)):
            row.append(br(conf[(conf.safra == s) & (conf.cult == cult) & (conf.cod_conta == c)].v.sum() / a))
    lin.append(row)
tot = ["", "**Total direto (centros SOJ e MIL)**"]
for s in ("2024/25", "2025/26", "2026/27"):
    for cult, a in (("SOJ", areaS), ("MIL", areaM)):
        tot.append("**" + br(conf[(conf.safra == s) & (conf.cult == cult)].v.sum() / a) + "**")
lin.append(tot)
cab = ["Conta", "Descrição"] + [f"{s[2:4]}/{s[5:]} {c}" for s in ("2024/25", "2025/26", "2026/27") for c in ("soja", "milho")]
t_custo = tab(pd.DataFrame(lin, columns=cab))

lin = []
for c in ("2.01.002", "2.02.001", "2.02.002", "2.02.003", "2.03.001"):
    lin.append([c, pc.loc[c, "descricao"]] + [br(conf[(conf.safra == s) & (conf.cod_conta == c)].v.sum() / tal.area.sum()) for s in ("2024/25", "2025/26", "2026/27")])
adm = {s: conf[(conf.safra == s) & (conf.cod_cc == "ADM-CEN")].v.sum() for s in ("2024/25", "2025/26", "2026/27")}
lin.append(["3.xx", "Administração central (todas as contas 3.*) - R$ por ha físico"] + [br(adm[s] / tal.area.sum()) for s in adm])
t_frt = tab(pd.DataFrame(lin, columns=["Conta", "Descrição", "orçado 24/25 (R$/ha físico)", "orçado 25/26", "orçado 26/27"]))
orc_tot = conf.groupby("safra").v.sum()

# ------------------------------------------------------------------ diesel ANP resumo
a = anp[(anp.uf == "MT") & (anp.produto == "Diesel S10")].copy()
a["p"] = a.preco_medio_revenda.map(n)
a["d"] = pd.to_datetime(a.mes, format="%d/%m/%Y")
def mm(i, f):
    return br(a[(a.d >= i) & (a.d <= f)].p.mean(), 2)
acesso = anp.data_acesso.iloc[0]
url_anp = anp.url_fonte.iloc[0]

md = f"""# Premissas do cenário

> **Todos os valores são FICTÍCIOS**, criados para o projeto. A única exceção é o preço do diesel (ANP, dado público).
> Os custos por hectare foram calibrados apenas na **ordem de grandeza** de referências públicas (seção 7); não representam
> nenhuma empresa real, nem a empresa em que o autor trabalha.
> Texto gerado por `scripts/gerador/gerar_docs.py` a partir dos dados; semente fixa `20261220`.

## 1. A empresa

**Agro Santa Aurora** (fictícia): 3 fazendas no sul de Mato Grosso, cerca de **12 mil ha**, **40 talhões**, soja na 1a safra
e milho na 2a safra (milho em ~73% da área, em 28 dos 40 talhões). Ano-safra de **set a ago** (safra 2026/27 = set/2026 a ago/2027).

{t_areas}

Municípios reais do sul de MT são usados só como cenário; fazendas, talhões, fornecedores e pessoas são inventados.

## 2. Safras e narrativa

Três safras: **2024/25** e **2025/26** fechadas (set a ago completos) e **2026/27** em andamento, com realizado até **30/11/2026**.
O orçamento das três safras tem os 12 meses.

{t_safras}

Narrativa de cada safra (realizado contra orçado; as causas são premissas do gerador, os efeitos aparecem nos dados):

| Safra | O que aconteceu (fictício) |
|---|---|
| 2024/25 | Fertilizantes ~7% mais caros que o orçado; defensivos com dose +3%; peças de manutenção +6%; viagens bem abaixo do orçado. Produtividade da soja acima do orçamento. |
| 2025/26 | Início seco: plantio da soja atrasado ~8 dias, mais aplicações de defensivos (dose +10%) e menos produtividade (soja ~58 sc/ha, milho ~103 sc/ha). Fertilizantes ~7% mais baratos que o orçado, o que compensa parte do estouro. **Diesel acima do orçado** porque o preço real da ANP subiu a partir de mar/2026 (mais litros por ha: +4%). |
| 2026/27 | Safra em andamento: só soja (preparo, plantio, tratos iniciais) e custos fixos até nov/26. Fertilizantes +4%, defensivos +5% de dose. Diesel acima do orçado (ANP em alta no segundo semestre de 2026). |

## 3. Diesel (dado real, ANP)

- **Fonte:** ANP, Levantamento de Preços de Combustíveis, serie mensal por Estado (preço médio de revenda, R$/l), recorte MT/GO/MS, diesel comum e S10, a partir de jan/2023.
- **URL:** {url_anp}
- **Data de acesso:** {acesso}. Serie disponível até nov/2026.
- **Como o projeto usa:** preço realizado = preço médio ANP **MT, diesel S10**, do mês, menos **{4}% de desconto** de distribuidor (premissa fictícia) e pequena variação de lote.
  Preço orçado da safra = média ANP S10 MT de jun a ago anteriores a safra, também com o desconto.
- Referência: média S10 MT jun-ago/2024 = R$ {mm(pd.Timestamp(2024,6,1), pd.Timestamp(2024,8,1))}/l; jun-ago/2025 = R$ {mm(pd.Timestamp(2025,6,1), pd.Timestamp(2025,8,1))}/l; jun-ago/2026 = R$ {mm(pd.Timestamp(2026,6,1), pd.Timestamp(2026,8,1))}/l.
- O preço é **médio estadual de revenda (posto)**, não o preço que uma fazenda paga na compra a granel; por isso o desconto é uma premissa, não um dado.
- Para atualizar: `python scripts/gerador/baixar_anp.py` (e depois rodar o gerador de novo; os valores do diesel mudam).

## 4. Operações, doses e consumo (por hectare, base orçada)

Soja (11 operações) e milho 2a safra (8 operações) em `scripts/gerador/gerar_dados.py` (`PASSES`), com janela de datas, doses e litros de diesel por ha:

- **Soja:** calagem, dessecação, plantio e adubação de base (set-nov), herbicida pos, foliar, 3 fungicidas, 2 inseticidas, colheita (jan-mar). ~{br(n(prem[(prem.safra=='2024/25')&(prem.cod_cultura=='SOJ')&(prem.cod_item=='DIESEL')].quantidade_por_ha.iloc[0]),0)} l diesel/ha.
- **Milho 2a safra:** plantio e adubação (jan-mar, depois da colheita da soja no mesmo talhão), herbicida, 2 inseticidas, cobertura de ureia, 2 fungicidas, colheita (jun-ago). ~{br(n(prem[(prem.safra=='2024/25')&(prem.cod_cultura=='MIL')&(prem.cod_item=='DIESEL')].quantidade_por_ha.iloc[0]),0)} l diesel/ha.
- ~30% dos talhões recebem fungicida/inseticida tardio por **avião** (serviço terceirizado) e ~25% tem **colheita terceirizada**; nesses casos não ha diesel próprio.
- Cada operação é dividida em 1 a 4 dias de trabalho por talhão (apontamentos). Doses e preços realizados variam por talhão/mês (ruído fictício de ~4% e ~1,5%).

As doses e preços unitários orçados de cada item estão em `data/raw/orcamento_premissas.csv`.

## 5. Custo orçado por hectare (R$/ha, por conta, centros produtivos SOJ e MIL)

Soja = {br(areaS, 0)} ha; milho = {br(areaM, 0)} ha. Frota/oficina e administração ficam em centros próprios (tabela seguinte).

{t_custo}

Contas que ficam em centros indiretos (R$ por **hectare físico**, 12.000 ha):

{t_frt}

Orçamento total (todos os centros): 2024/25 = R$ {br(orc_tot['2024/25'])}; 2025/26 = R$ {br(orc_tot['2025/26'])}; 2026/27 = R$ {br(orc_tot['2026/27'])}.
Reajuste geral do orçamento entre safras: 2025/26 +6%, 2026/27 +10% sobre a base 2024/25 (inflação fictícia); insumos tem índices próprios.

Regras dos custos:

- **Insumos (contas 1.01 a 1.03):** de baixo para cima: dose/ha x preço x área aplicada, linha a linha em `insumos_movimentacao.csv`; cada linha esta ligada a um lançamento do ERP (`id_lancamento`).
- **Diesel (2.01.001):** litros apontados x preço ANP do mês.
- **Serviços (2.04.*):** avião R$ 42/ha; colheita terceirizada R$ 260/ha (soja) e R$ 230/ha (milho); frete R$ 3,40/sc (soja) e R$ 3,60/sc (milho); secagem/armazenagem R$ 0,90/sc e R$ 1,60/sc (base 2024/25, reajustados pelo índice geral); frete e secagem dependem da produção colhida.
- **Arrendamento (2.05.001):** {br(12,0)} sc de soja/ha x R$ 118/sc (preço de referência fictício) sobre os talhões arrendados; 2 parcelas (dez e abr), no centro de custo da soja.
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

Fontes consultadas (acesso em {acesso}):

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
"""
(DOCS / "premissas.md").write_text(md, encoding="utf-8")

# ------------------------------------------------------------------ erros injetados
g = lc(GAB / "erros_injetados.csv")
cont = g.groupby(["arquivo", "tipo_erro"]).size().reset_index(name="qtd")
desc = {
    "data_em_texto": ("Data fora do padrão dd/MM/aaaa (AAAA-MM-DD, dd/MM/aa ou dd.MM.aaaa)", "Power Query: tratar a coluna como texto e converter por regra; conferir datas nulas depois da conversão."),
    "conta_inativa": ("Lançamento em conta desativada (1.99.001, 2.99.001, 3.99.001; `ativo = N` desde 31/12/2023)", "Mapear para a conta correta ou isolar para revisão; relatório de qualidade de dados."),
    "cc_sem_cadastro": ("Centro de custo que não existe em `cadastro_centros_custo.csv` (minúscula, espaço, sem hífen, código antigo)", "Normalizar (maiúscula, trim) e tratar o que sobrar como 'Sem cadastro' em vez de perder a linha."),
    "valor_formato": ("Valor com prefixo `R$ ` e separador de milhar, ou com ponto decimal", "Converter texto em número com regra explicita."),
    "valor_nulo": ("Valor em branco", "Não é possível recuperar; sinalizar e quantificar."),
    "duplicidade_exata": ("Linha repetida idêntica, com o mesmo `id_lancamento`", "Remover por chave."),
    "duplicidade_documento": ("Mesmo documento, data, conta, centro e valor, com `id_lancamento` novo", "Remover por (documento, data, conta, cc, valor)."),
    "fornecedor_variacao": ("Nome do fornecedor com caixa, espaço ou pontuação diferentes (não altera valores)", "Padronizar (trim/maiúscula) antes de agrupar por fornecedor."),
    "talhao_sem_cadastro": ("Talhão inexistente em `cadastro_talhoes.csv` (minúscula, espaço, código T99)", "Normalizar e tratar o restante."),
    "area_acima_do_talhao": ("Área trabalhada maior que a área do talhão (vírgula deslocada, x10)", "Regra de validação: área trabalhada por dia <= área do talhão."),
}
lin = []
for r in cont.itertuples():
    d, c = desc[r.tipo_erro]
    lin.append([r.arquivo, r.tipo_erro, r.qtd, d, c])
tot_l = int(cont[cont.arquivo == "lancamentos_realizados.csv"].qtd.sum())
tot_a = int(cont[cont.arquivo == "apontamentos_operacionais.csv"].qtd.sum())
md2 = f"""# Erros injetados (gabarito)

Dados de ERP reais vem sujos. Para que as análises tenham o que limpar (e para que cada correção possa ser conferida), o gerador injeta erros típicos
em `lancamentos_realizados.csv` e `apontamentos_operacionais.csv`. **Todos estão documentados** em `docs/gabarito/erros_injetados.csv`
(arquivo, id do registro, tipo, campo, valor original, valor com erro). Os arquivos de `data/raw/` já contém os erros; o orçamento, os cadastros,
os insumos, a produção e o diesel estão limpos.

| Arquivo | Tipo | Qtd | O que e | Como tratar |
|---|---|---|---|---|
""" + "\n".join("| " + " | ".join(str(x) for x in l) + " |" for l in lin) + f"""

Total: **{tot_l}** em lançamentos (de {len(lc(RAW / 'lancamentos_realizados.csv'))} linhas) e **{tot_a}** em apontamentos (de {len(lc(RAW / 'apontamentos_operacionais.csv'))} linhas).

## Conferência

- `scripts/gerador/checagem.py` detecta cada tipo **de forma independente**, lendo só `data/raw/`, e confere com o gabarito (resultado em `docs/checagem-sanidade.md`).
- `docs/gabarito/realizado_limpo.csv` é a "verdade": os lançamentos sem erro. Uma limpeza simples (datas, valores, remoção de duplicidades) reproduz a verdade, exceto pelos valores nulos.
- Os erros são sorteados com semente fixa: a mesma execução gera sempre os mesmos erros nas mesmas linhas.
- **O gabarito é material do projeto e pode ser publicado** (é útil para quem quiser reproduzir a limpeza), mas não deve ser carregado no modelo semântico.
"""
(DOCS / "erros-injetados.md").write_text(md2, encoding="utf-8")
print("docs geradas")
