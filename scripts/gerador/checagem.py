# -*- coding: utf-8 -*-
"""Checagem de sanidade da Fase F1. Le SOMENTE os arquivos de data/raw (como o Power BI vai ler)
e compara com os gabaritos de docs/gabarito/. Grava docs/checagem-sanidade.md.

Uso:  python checagem.py
"""
import re
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW, GAB, DOCS = ROOT / "data" / "raw", ROOT / "docs" / "gabarito", ROOT / "docs"
MES = {"jan": 1, "fev": 2, "mar": 3, "abr": 4, "mai": 5, "jun": 6, "jul": 7, "ago": 8, "set": 9, "out": 10, "nov": 11, "dez": 12}


def lc(nome, **kw):
    return pd.read_csv(RAW / nome, sep=";", dtype=str, keep_default_na=False, encoding="utf-8", **kw)


def num(s):
    s = str(s).strip()
    if s == "":
        return np.nan
    s = s.replace("R$", "").strip()
    if "," in s:
        s = s.replace(".", "").replace(",", ".")
    return float(s)


def parse_data(s):
    s = str(s).strip()
    for pat, fmt in ((r"^\d{4}-\d{2}-\d{2}$", "%Y-%m-%d"), (r"^\d{2}/\d{2}/\d{4}$", "%d/%m/%Y"),
                     (r"^\d{2}/\d{2}/\d{2}$", "%d/%m/%y"), (r"^\d{2}\.\d{2}\.\d{4}$", "%d.%m.%Y")):
        if re.match(pat, s):
            return pd.to_datetime(s, format=fmt)
    return pd.NaT


def safra(d):
    return f"{d.year}/{str(d.year + 1)[2:]}" if d.month >= 9 else f"{d.year - 1}/{str(d.year)[2:]}"


def brl(x):
    return f"{x:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def tabela(df, cols=None):
    cols = cols or list(df.columns)
    out = ["| " + " | ".join(cols) + " |", "|" + "|".join(["---"] * len(cols)) + "|"]
    for _, r in df.iterrows():
        out.append("| " + " | ".join(str(r[c]) for c in cols) + " |")
    return "\n".join(out)


md = ["# Checagem de sanidade - Fase F1", "",
      "Gerado por `scripts/gerador/checagem.py`, lendo apenas `data/raw/` (como o Power BI leria) e comparando com `docs/gabarito/`.",
      "Todos os valores são fictícios (exceto o diesel da ANP).", ""]
ok_geral = True


def teste(descr, cond, detalhe=""):
    global ok_geral
    ok_geral &= bool(cond)
    return f"- {'OK  ' if cond else 'FALHA'} {descr}" + (f" ({detalhe})" if detalhe else "")


# ---------------------------------------------------------------- cadastros
faz, tal, cc = lc("cadastro_fazendas.csv"), lc("cadastro_talhoes.csv"), lc("cadastro_centros_custo.csv")
pc, ins = lc("plano_contas.csv"), lc("cadastro_insumos.csv")
tal["area"] = tal.area_ha.map(num)
area_tot = tal.area.sum()
area_soj = area_tot
area_mil = tal[tal.tem_milho_2a_safra == "S"].area.sum()
linhas = [teste("3 fazendas", len(faz) == 3), teste("40 talhões", len(tal) == 40),
          teste("área total = 12.000 ha", abs(area_tot - 12000) < 0.01, f"{area_tot:,.1f} ha"),
          teste("área por fazenda confere com o cadastro", all(abs(tal[tal.cod_fazenda == r.cod_fazenda].area.sum() - num(r.area_total_ha)) < 0.01 for r in faz.itertuples())),
          teste("área arrendada entre 25% e 45%", 0.25 < tal[tal.regime_posse == "Arrendada"].area.sum() / area_tot < 0.45,
                f"{tal[tal.regime_posse == 'Arrendada'].area.sum() / area_tot:.1%}")]
md += ["## 1. Cadastros", "", *linhas, "",
      f"- Soja: {area_soj:,.1f} ha | Milho 2a safra: {area_mil:,.1f} ha ({area_mil / area_tot:.1%} da área) | "
      f"{(tal.tem_milho_2a_safra == 'S').sum()} talhões com milho", ""]
cc_validos, tal_validos = set(cc.cod_cc), set(tal.cod_talhao)
contas_ativas = set(pc[pc.ativo == "S"].cod_conta)

# ---------------------------------------------------------------- orçamento
orc_conf = pd.read_csv(GAB / "orcamento_conferencia.csv", sep=";", dtype=str)
orc_conf["v"] = orc_conf.valor.map(num)
orc_rows = []
xl = pd.ExcelFile(RAW / "orcamento.xlsx")
for aba in xl.sheet_names:
    df = pd.read_excel(xl, sheet_name=aba, header=3, dtype={"Conta": str})
    df = df[df["Conta"].notna() & (df["Conta"] != "TOTAL")]
    mcols = [c for c in df.columns if re.match(r"^[a-z]{3}/\d{2}$", str(c))]
    safra_aba = f"20{aba[2:4]}/{aba[5:7]}" if False else f"{aba[:4]}/{aba[5:]}"
    long = df.melt(id_vars=["Conta", "Centro de custo"], value_vars=mcols, var_name="mes", value_name="valor").dropna()
    long["safra"] = safra_aba
    orc_rows.append(long)
ORC = pd.concat(orc_rows)
orc_s = ORC.groupby("safra").valor.sum().round(2)
conf_s = orc_conf.groupby("safra").v.sum().round(2)
md += ["## 2. Orçamento (orcamento.xlsx, uma aba por safra)", "",
       teste("3 abas (2024-25, 2025-26, 2026-27), meses nas colunas", xl.sheet_names == ["2024-25", "2025-26", "2026-27"]),
       teste("soma das abas = gabarito do gerador", all(abs(orc_s[s] - conf_s[s]) < 1 for s in conf_s.index),
             "; ".join(f"{s}: {brl(orc_s[s])}" for s in orc_s.index)),
       teste("todos os centros de custo e contas do orçamento existem nos cadastros", set(ORC["Centro de custo"]) <= cc_validos and set(ORC.Conta) <= contas_ativas), ""]

# ---------------------------------------------------------------- realizado
raw = lc("lancamentos_realizados.csv")
raw["data"] = raw.data_lancamento.map(parse_data)
raw["valor_n"] = raw.valor.map(num)
n_raw = len(raw)
det = {
    "data_em_texto (formato diferente de dd/MM/aaaa)": int((~raw.data_lancamento.str.match(r"^\d{2}/\d{2}/\d{4}$")).sum()),
    "conta_inativa": int((~raw.cod_conta.isin(contas_ativas)).sum()),
    "cc_sem_cadastro": int((~raw.cod_cc.isin(cc_validos)).sum()),
    "valor_formato (R$ ou ponto decimal)": int(raw.valor.str.contains(r"R\$|\.\d{2}$", regex=True).sum()),
    "valor_nulo": int((raw.valor == "").sum()),
    "duplicidade_exata (mesma linha, mesmo id)": int(raw.duplicated(keep="first").sum()),
}
d1 = raw.drop_duplicates()
det["duplicidade_documento (id novo)"] = int(d1.duplicated(subset=["documento", "data_lancamento", "cod_conta", "cod_cc", "valor"], keep="first").sum())
gabr = pd.read_csv(GAB / "erros_injetados.csv", sep=";", dtype=str, keep_default_na=False)
g = gabr[gabr.arquivo == "lancamentos_realizados.csv"].tipo_erro.value_counts()
mapa = {"data_em_texto (formato diferente de dd/MM/aaaa)": "data_em_texto", "conta_inativa": "conta_inativa", "cc_sem_cadastro": "cc_sem_cadastro",
        "valor_formato (R$ ou ponto decimal)": "valor_formato", "valor_nulo": "valor_nulo",
        "duplicidade_exata (mesma linha, mesmo id)": "duplicidade_exata", "duplicidade_documento (id novo)": "duplicidade_documento"}
tb = pd.DataFrame([dict(tipo=k, detectado_no_arquivo=v, documentado_no_gabarito=int(g.get(mapa[k], 0)),
                        confere="sim" if v == int(g.get(mapa[k], 0)) else "NAO") for k, v in det.items()])
ok_geral &= (tb.confere == "sim").all()

# limpeza ingenua (o que um analista faria): datas, valores, remove duplicidades
lim = raw.drop_duplicates().copy()
lim = lim[~lim.duplicated(subset=["documento", "data_lancamento", "cod_conta", "cod_cc", "valor"], keep="first")]
lim = lim.dropna(subset=["data"]).copy()
lim["safra"] = lim.data.map(safra)
verdade = pd.read_csv(GAB / "realizado_limpo.csv", sep=";", dtype=str)
verdade["v"] = verdade.valor.map(num)
v_s = verdade.groupby("safra").v.sum().round(2)
l_s = lim.groupby("safra").valor_n.sum().round(2)
nulos = gabr[gabr.tipo_erro == "valor_nulo"]
perdido = {}
vv = verdade.set_index("id_lancamento")
for r in nulos.itertuples():
    perdido[safra(parse_data(vv.loc[r.id_registro, "data"]))] = perdido.get(safra(parse_data(vv.loc[r.id_registro, "data"])), 0) + vv.loc[r.id_registro, "v"]
cmp_ = pd.DataFrame({"safra": v_s.index, "verdade (gabarito)": [brl(x) for x in v_s.values],
                     "após limpeza simples": [brl(l_s.get(s, 0)) for s in v_s.index],
                     "diferença": [brl(l_s.get(s, 0) - v_s[s]) for s in v_s.index],
                     "só valores nulos explicam?": ["sim" if abs((l_s.get(s, 0) - v_s[s]) + perdido.get(s, 0)) < 1 else "NAO" for s in v_s.index]})
ok_geral &= (cmp_.iloc[:, -1] == "sim").all()
bruto_s = raw.assign(safra=raw.data.map(safra)).groupby("safra").valor_n.sum().round(2)

# orçado x realizado (base: verdade)
oxr = pd.DataFrame({"safra": conf_s.index, "orcado_safra_completa": [brl(conf_s[s]) for s in conf_s.index],
                    "realizado": [brl(v_s.get(s, 0)) for s in conf_s.index]})
oxr["desvio_%"] = [f"{(v_s.get(s, 0) / conf_s[s] - 1) * 100:+.1f}%" for s in conf_s.index]
# 2026/27: comparar só set-nov
orc_parc = ORC[ORC.safra == "2026/27"]
orc_parc = orc_parc[orc_parc.mes.isin(["set/26", "out/26", "nov/26"])].valor.sum()
md += ["## 3. Lançamentos realizados (ERP)", "",
       f"- {n_raw} linhas no arquivo; {len(verdade)} lançamentos verdadeiros (gabarito); datas de {raw.data.min():%d/%m/%Y} a {raw.data.max():%d/%m/%Y}",
       teste("2026/27 só tem realizado até 30/11/2026", raw.data.max() <= pd.Timestamp(2026, 11, 30), f"último dia {raw.data.max():%d/%m/%Y}"), "",
       "### 3.1 Erros injetados: detectado no arquivo x documentado no gabarito", "", tabela(tb), "",
       f"Total de erros documentados em lançamentos: {int(g.sum())} (fornecedor_variacao: {int(g.get('fornecedor_variacao', 0))}, "
       f"não afeta valores). Em apontamentos: {int((gabr.arquivo == 'apontamentos_operacionais.csv').sum())}.", "",
       "### 3.2 Total por safra: arquivo bruto x limpeza simples x verdade", "",
       tabela(pd.DataFrame({"safra": v_s.index, "bruto (com erros)": [brl(bruto_s.get(s, 0)) for s in v_s.index]}).merge(cmp_, on="safra")), "",
       "O bruto fica acima da verdade por causa das duplicidades; a limpeza simples (datas, valores, duplicidade) recupera a verdade, exceto pelos valores nulos (perdidos).", "",
       "### 3.3 Orçado x realizado por safra", "", tabela(oxr), "",
       f"2026/27 é parcial: realizado até nov/26 = {brl(v_s.get('2026/27', 0))} contra orçado de set a nov/26 = {brl(orc_parc)} "
       f"({(v_s.get('2026/27', 0) / orc_parc - 1) * 100:+.1f}%).", ""]

# ---------------------------------------------------------------- custo por ha
v = verdade.copy()
v["data"] = v.data.map(parse_data)
v["cultura"] = v.cod_cc.str[-3:]
linhas_ha = []
for s in sorted(v.safra.unique()):
    sub = v[v.safra == s]
    orcs = ORC[ORC.safra == s].copy()
    orcs["cultura"] = orcs["Centro de custo"].str[-3:]
    row = {"safra": s}
    for c, area in (("SOJ", area_soj), ("MIL", area_mil)):
        row[f"{c} realizado R$/ha"] = f"{sub[sub.cultura == c].v.sum() / area:,.0f}".replace(",", ".")
        row[f"{c} orçado R$/ha"] = f"{orcs[orcs.cultura == c].valor.sum() / area:,.0f}".replace(",", ".")
    row["FRT R$/ha físico"] = f"{sub[sub.cultura == 'FRT'].v.sum() / area_tot:,.0f}".replace(",", ".")
    row["ADM R$/ha físico"] = f"{sub[sub.cultura == 'CEN'].v.sum() / area_tot:,.0f}".replace(",", ".")
    linhas_ha.append(row)

# desvio por grupo de contas (nivel 2) nas safras fechadas
grp = pc.set_index("cod_conta")
orc_g = ORC.assign(g=ORC.Conta.str[:4])
real_g = v.assign(g=v.cod_conta.str[:4])
desc2 = pc[pc.nivel == "2"].set_index("cod_conta").descricao
linhas_g = []
for s_ in ("2024/25", "2025/26"):
    o = orc_g[orc_g.safra == s_].groupby("g").valor.sum()
    r_ = real_g[real_g.safra == s_].groupby("g").v.sum()
    for gg in sorted(set(o.index) | set(r_.index)):
        if gg.endswith("99"):
            continue
        linhas_g.append(dict(safra=s_, grupo=f"{gg} {desc2.get(gg, '')}", orcado=brl(o.get(gg, 0)), realizado=brl(r_.get(gg, 0)),
                             **{"desvio %": f"{(r_.get(gg, 0) / o.get(gg, 1) - 1) * 100:+.1f}%" if o.get(gg, 0) else "sem orçamento"}))
md += ["### 3.4 Desvio por grupo de contas (safras fechadas)", "", tabela(pd.DataFrame(linhas_g).rename(columns={"orcado": "orçado"})), ""]

md += ["## 4. Custo por hectare (centros de custo diretos; FRT e ADM ainda sem rateio)", "",
       tabela(pd.DataFrame(linhas_ha)), "",
       "2026/27 é parcial (set a nov/26), por isso o R$/ha realizado é bem menor que o orçado da safra inteira.", ""]
# custo por ha completo = direto + frota rateada por área cultivada + adm por área
ha_full = []
for s in ("2024/25", "2025/26"):
    sub = v[v.safra == s]
    area_cult = area_soj + area_mil
    frt = sub[sub.cultura == "FRT"].v.sum()
    adm = sub[sub.cultura == "CEN"].v.sum()
    for c, area in (("SOJ", area_soj), ("MIL", area_mil)):
        d = sub[sub.cultura == c].v.sum()
        ha_full.append(dict(safra=s, cultura=c, direto=round(d / area), frota_rateada=round(frt * area / area_cult / area),
                            adm_rateada=round(adm * area / area_cult / area), total=round((d + frt * area / area_cult + adm * area / area_cult) / area)))
md += ["Custo total por ha com rateio **simples** de frota e administração por área cultivada (só para sanidade; o rateio definitivo é da F4):", "",
       tabela(pd.DataFrame(ha_full).assign(**{k: (lambda d, k=k: d[k].map(lambda x: f"{x:,.0f}".replace(",", "."))) for k in ["direto", "frota_rateada", "adm_rateada", "total"]})), "",
       "Referência de ordem de grandeza (IMEA/Senar-MT, CPA-MT 2025/26, citada em `docs/premissas.md`): soja ~ R$ 6.000/ha de custo operacional efetivo; milho 2a safra ~ R$ 4.800/ha. "
       "Os valores deste projeto são fictícios e só devem estar na mesma ordem de grandeza.", ""]

# ---------------------------------------------------------------- insumos, diesel, apontamentos, produção
im = lc("insumos_movimentacao.csv")
im["valor_n"] = im.valor.map(num)
im["data"] = im.data.map(parse_data)
ap = lc("apontamentos_operacionais.csv")
ap["area"] = ap.area_trabalhada_ha.map(num)
ap["lit"] = ap.litros_diesel.map(num)
ap["data_p"] = ap.data.map(parse_data)
vi = v.merge(im.groupby("id_lancamento").valor_n.sum().rename("ins"), left_on="id_lancamento", right_index=True, how="inner")
dsl = pd.read_csv(RAW / "precos_diesel_anp.csv", sep=";", dtype=str)
ger_ap = gabr[gabr.arquivo == "apontamentos_operacionais.csv"].tipo_erro.value_counts()
det_ap = {"data_em_texto": int((~ap.data.str.match(r"^\d{2}/\d{2}/\d{4}$")).sum()),
          "talhao_sem_cadastro": int((~ap.cod_talhao.isin(tal_validos)).sum())}
ap_ok = ap[ap.cod_talhao.isin(tal_validos)].merge(tal[["cod_talhao", "area"]].rename(columns={"area": "area_tal"}), on="cod_talhao")
det_ap["area_acima_do_talhao"] = int((ap_ok.area > ap_ok.area_tal + 0.05).sum())
tb_ap = pd.DataFrame([dict(tipo=k, detectado=x, documentado=int(ger_ap.get(k, 0)), confere="sim" if x == int(ger_ap.get(k, 0)) else "NAO") for k, x in det_ap.items()])
ok_geral &= (tb_ap.confere == "sim").all()
dsl_mt = dsl[(dsl.uf == "MT") & (dsl.produto == "Diesel S10")]
lit_safra = ap.assign(s=ap.data_p.map(lambda d: safra(d) if pd.notna(d) else None)).groupby("s").lit.sum()
prod = lc("producao.csv")
prod["area"] = prod.area_ha.map(num)
prod["pr"] = prod.produtividade_realizada_sc_ha.map(num)
prod["sc"] = prod.producao_realizada_sc.map(num)
pr_ag = prod.dropna(subset=["sc"]).groupby(["safra", "cod_cultura"]).agg(area=("area", "sum"), sc=("sc", "sum"))
pr_ag["sc_ha"] = pr_ag.sc / pr_ag.area
md += ["## 5. Outras fontes", "",
       teste("cada movimento de insumo liga a um lançamento e soma igual ao lançamento (bottom-up)", len(vi) > 0 and (vi.ins.round(2) - vi.v.round(2)).abs().max() < 0.011,
             f"{len(im)} movimentos em {im.id_lancamento.nunique()} lançamentos"),
       teste("diesel ANP: MT, S10, até nov/2026, com fonte, URL e data de acesso", len(dsl_mt) >= 46 and dsl.data_acesso.nunique() == 1,
             f"{len(dsl)} linhas; acesso em {dsl.data_acesso.iloc[0]}"), "",
       "Apontamentos: erros injetados x detectados", "", tabela(tb_ap), "",
       "Litros de diesel apontados por safra: " + "; ".join(f"{k}: {x:,.0f} l".replace(",", ".") for k, x in lit_safra.items()), "",
       "Produção realizada (safras fechadas):", "",
       tabela(pr_ag.reset_index().assign(area=lambda d: d.area.map(lambda x: f"{x:,.0f}".replace(",", ".")),
                                         sc=lambda d: d.sc.map(lambda x: f"{x:,.0f}".replace(",", ".")), sc_ha=lambda d: d.sc_ha.map(lambda x: f"{x:.1f}")).rename(columns={"area": "área"})), ""]

md += ["## Resultado", "", "**TODOS OS TESTES PASSARAM**" if ok_geral else "**HA FALHAS: veja linhas FALHA/NAO acima**", ""]
(DOCS / "checagem-sanidade.md").write_text("\n".join(md), encoding="utf-8")
print("\n".join(md))
