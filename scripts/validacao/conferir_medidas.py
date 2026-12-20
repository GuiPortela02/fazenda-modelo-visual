# -*- coding: utf-8 -*-
"""Confere as medidas DAX da F4 contra contas feitas direto nos CSVs (pandas, sem Power BI).

Uso:
    python scripts/validacao/conferir_medidas.py <medidas.tsv> [--md saida.md]

O <medidas.tsv> vem de scripts/validacao/consultar_medidas.ps1 (resultado das medidas no modelo).
Aqui cada número é recalculado de forma independente a partir de:
  - docs/gabarito/realizado_limpo.csv (realizado tratado, sem os 9 valores nulos)
  - docs/gabarito/orcamento_conferencia.csv (orçado mensal)
  - data/raw: insumos_movimentacao, orcamento_premissas, producao, precos_diesel_anp,
    apontamentos_operacionais, cadastros
Critério: diferença < R$ 0,01 (ou a tolerância indicada no teste). Sai com código 1 se algo falhar.
"""
import argparse
import math
import sys
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[2]
RAW = RAIZ / "data" / "raw"
GAB = RAIZ / "docs" / "gabarito"
R = dict(sep=";", dtype=str, keep_default_na=False, encoding="utf-8")
CORTE = pd.Timestamp("2026-11-30")  # pDataCorte: último dia do último mês fechado
TOL = 0.01

# Totais fechados na F3 (validacao-f3.md): as medidas têm de reproduzir até o centavo.
F3_REALIZADO = {"2024/25": 110986134.24, "2025/26": 111412524.98, "2026/27": 39422622.00}
F3_ORCADO = {"2024/25": 107047178.84, "2025/26": 111691302.54, "2026/27": 111801645.27}
F3_REALIZADO_TOTAL = 261821281.22


def num(t):
    t = str(t).strip().replace("R$", "").replace(" ", "")
    if t == "":
        return float("nan")
    if "," in t:
        t = t.replace(".", "").replace(",", ".")
    return float(t)


def data_br(s):
    """Lê datas dd/mm/aaaa, dd/mm/aa ou aaaa-mm-dd (os formatos que aparecem nos CSVs brutos)."""
    s = s.str.strip()
    d = pd.to_datetime(s, format="%d/%m/%Y", errors="coerce")
    d = d.fillna(pd.to_datetime(s, format="%d/%m/%y", errors="coerce"))
    d = d.fillna(pd.to_datetime(s, format="%Y-%m-%d", errors="coerce"))
    if d.isna().any():
        raise ValueError(f"datas não reconhecidas: {s[d.isna()].unique()[:5]}")
    return d


def safra_de(d):
    ini = d.dt.year.where(d.dt.month >= 9, d.dt.year - 1)
    return ini.astype(str) + "/" + ((ini + 1) % 100).astype(str).str.zfill(2)


def carrega():
    b = {}
    err = pd.read_csv(GAB / "erros_injetados.csv", **R)
    nulos = set(err[err.tipo_erro == "valor_nulo"].id_registro)
    b["nulos"] = nulos

    cc = pd.read_csv(RAW / "cadastro_centros_custo.csv", **R)
    b["cc"] = cc
    tipo = dict(zip(cc.cod_cc, cc.tipo_cc))
    cult = dict(zip(cc.cod_cc, cc.cod_cultura))
    faz = dict(zip(cc.cod_cc, cc.cod_fazenda))

    real = pd.read_csv(GAB / "realizado_limpo.csv", **R)
    real["v"] = real["valor"].map(num)
    real = real[~real.id_lancamento.isin(nulos) & real.v.notna()].copy()
    real["data"] = data_br(real["data"])
    real["safra"] = safra_de(real["data"])
    real["mes"] = real["data"].dt.to_period("M").dt.to_timestamp()
    # Centro de custo como o modelo enxerga: o gabarito guarda o código certo, mas 13 lançamentos vieram
    # com código ilegível (FZ00-GER) e o modelo, corretamente, os põe em SEM CADASTRO.
    erro_cc = err[err.tipo_erro == "cc_sem_cadastro"]
    ilegiveis = set(erro_cc[erro_cc.valor_com_erro.str.strip().str.upper() == "FZ00-GER"].id_registro)
    real["cc"] = real.cod_cc.where(~real.id_lancamento.isin(ilegiveis) & real.cod_cc.isin(tipo), "SEM CADASTRO")
    real["tipo_cc"] = real.cc.map(tipo).fillna("SEM CADASTRO")
    real["cultura"] = real.cc.map(cult).fillna("SEM CADASTRO")
    real["fazenda"] = real.cc.map(faz).fillna("SEM CADASTRO")
    b["real"] = real

    orc = pd.read_csv(GAB / "orcamento_conferencia.csv", **R)
    orc["v"] = orc["valor"].map(num)
    orc["mes"] = pd.to_datetime(orc["mes"] + "-01")
    orc["tipo_cc"] = orc.cod_cc.map(tipo)
    orc["cultura"] = orc.cod_cc.map(cult)
    orc["fazenda"] = orc.cod_cc.map(faz)
    b["orc"] = orc

    tal = pd.read_csv(RAW / "cadastro_talhoes.csv", **R)
    tal["area"] = tal.area_ha.map(num)
    b["tal"] = tal

    prod = pd.read_csv(RAW / "producao.csv", **R)
    for c in ["area_ha", "produtividade_orcada_sc_ha", "produtividade_realizada_sc_ha", "producao_realizada_sc"]:
        prod[c] = prod[c].map(num)
    prod["fazenda"] = prod.cod_talhao.map(dict(zip(tal.cod_talhao, tal.cod_fazenda)))
    b["prod"] = prod

    ins = pd.read_csv(RAW / "insumos_movimentacao.csv", **R)
    ins["q"] = ins.quantidade.map(num)
    ins["v"] = ins.valor.map(num)
    ins["data"] = data_br(ins["data"])
    ins["safra"] = safra_de(ins["data"])
    b["ins"] = ins

    cad_ins = pd.read_csv(RAW / "cadastro_insumos.csv", **R)
    b["conta_ins"] = dict(zip(cad_ins.cod_insumo, cad_ins.cod_conta))

    prem = pd.read_csv(RAW / "orcamento_premissas.csv", **R)
    prem["dose"] = prem.quantidade_por_ha.map(num)
    prem["preco"] = prem.preco_unitario.map(num)
    b["prem"] = prem

    anp = pd.read_csv(RAW / "precos_diesel_anp.csv", **R)
    anp["p"] = anp.preco_medio_revenda.map(num)
    anp["data"] = data_br(anp["mes"])
    anp["safra"] = safra_de(anp["data"])
    b["anp"] = anp

    ap = pd.read_csv(RAW / "apontamentos_operacionais.csv", **R)
    ap["l"] = ap.litros_diesel.map(num)
    ap["data"] = data_br(ap["data"])
    ap["safra"] = safra_de(ap["data"])
    b["ap"] = ap
    return b


def esperado(b):
    """Devolve {teste: ({chave: valor}, tolerância)}. Valor None = tem de ficar em branco."""
    E = {}
    real, orc, prod, ins, prem = b["real"], b["orc"], b["prod"], b["ins"], b["prem"]
    real_f = real[real.data <= CORTE]
    orc_f = orc[orc.mes <= CORTE]

    def g(df, chaves, col="v"):
        s = df.groupby(chaves)[col].sum()
        return {("|".join(k) if isinstance(k, tuple) else k): float(v) for k, v in s.items()}

    E["realizado_safra"] = g(real, "safra")
    E["orcado_safra"] = g(orc, "safra")
    E["realizado_total"] = {"-": real.v.sum()}
    E["orcado_total"] = {"-": orc.v.sum()}
    E["realizado_fechado_safra"] = g(real_f, "safra")
    E["orcado_fechado_safra"] = g(orc_f, "safra")

    rf, of = pd.Series(E["realizado_fechado_safra"]), pd.Series(E["orcado_fechado_safra"])
    dv = rf.sub(of, fill_value=0)
    E["desvio_safra"] = dv.to_dict()
    E["desvio_pct_safra"] = (dv / of).dropna().to_dict()
    for chave, nome in [("cod_conta", "desvio_safra_conta"), ("cc", "desvio_safra_cc")]:
        o = orc_f.rename(columns={"cod_cc": "cc"}) if chave == "cc" else orc_f
        a = pd.Series(g(real_f, ["safra", chave]))
        c = pd.Series(g(o, ["safra", chave]))
        E[nome] = a.sub(c, fill_value=0).to_dict()

    # Acumulados por mês (chave = 1º dia do mês, como dCalendario[InicioMes])
    rm = real.groupby("mes").v.sum()
    om = orc.groupby("mes").v.sum()
    meses = pd.date_range("2022-09-01", "2027-08-01", freq="MS")
    acum, acum_ant, oacum, oacum_f = {}, {}, {}, {}
    for m in meses:
        ini = pd.Timestamp(m.year if m.month >= 9 else m.year - 1, 9, 1)
        k = m.strftime("%Y-%m-%d")
        r = rm[(rm.index >= ini) & (rm.index <= m)]
        o = om[(om.index >= ini) & (om.index <= m)]
        ra = rm[(rm.index >= ini - pd.DateOffset(years=1)) & (rm.index <= m - pd.DateOffset(years=1))]
        if len(o):
            oacum[k] = o.sum()
        if m <= CORTE:
            if len(r):
                acum[k] = r.sum()
            if len(ra):
                acum_ant[k] = ra.sum()
            if len(o):
                oacum_f[k] = o.sum()
    E["realizado_acum_mes"] = acum
    E["realizado_acum_ant_mes"] = acum_ant
    E["orcado_acum_mes"] = oacum
    E["orcado_acum_fech_mes"] = oacum_f

    ant = {}
    for s in sorted(real.safra.unique()):
        ini = int(s[:4])
        fim = min(pd.Timestamp(ini + 1, 8, 31), CORTE)
        de, ate = pd.Timestamp(ini - 1, 9, 1), fim - pd.DateOffset(years=1)
        x = real[(real.data >= de) & (real.data <= ate)]
        if len(x):
            ant[s] = x.v.sum()
    E["safra_anterior_safra"] = ant
    E["variacao_ant_safra"] = {s: E["realizado_fechado_safra"][s] - v for s, v in ant.items()}

    E["orcado_um_dia"] = {"-": None}
    E["desvio_um_dia"] = {"-": None}
    E["orcado_mes_inteiro"] = {"-": orc[orc.mes == "2025-10-01"].v.sum()}
    E["producao_um_mes"] = {"-": None}

    # Rateio: frota da fazenda pela área plantada de cada cultura na fazenda;
    # administração entre fazendas pela área física, depois pela área plantada da cultura.
    area_sc = prod.groupby(["safra", "cod_cultura"]).area_ha.sum()
    area_sfc = prod.groupby(["safra", "fazenda", "cod_cultura"]).area_ha.sum()
    area_sf = prod.groupby(["safra", "fazenda"]).area_ha.sum()
    tal = b["tal"]
    afis_f = tal.groupby("cod_fazenda").area.sum()
    afis_t = tal.area.sum()
    produtivos = b["cc"][b["cc"].tipo_cc == "Produtivo"][["cod_fazenda", "cod_cultura"]].drop_duplicates()

    def rateio(base):
        out = {}
        for s in sorted(base.safra.unique()):
            x = base[base.safra == s]
            adm = x[x.tipo_cc == "Administrativo"].v.sum()
            for _, p in produtivos.iterrows():
                f, c = p.cod_fazenda, p.cod_cultura
                frota = x[(x.tipo_cc == "Indireto (frota)") & (x.fazenda == f)].v.sum()
                a_fc = area_sfc.get((s, f, c), 0.0)
                a_f = area_sf.get((s, f), 0.0)
                if a_f:
                    out[(s, f, c)] = (frota + adm * afis_f[f] / afis_t) * a_fc / a_f
        return out

    rat_r, rat_o = rateio(real), rateio(orc)
    E["rateio_real_safra_faz_cult"] = {"|".join(k): v for k, v in rat_r.items()}
    tot_r = sum(rat_r.values()) + real[real.tipo_cc.isin(["Produtivo", "SEM CADASTRO"])].v.sum()
    tot_o = sum(rat_o.values()) + orc[orc.tipo_cc == "Produtivo"].v.sum()
    E["realizado_com_rateio_tot"] = {"-": tot_r}
    E["orcado_com_rateio_tot"] = {"-": tot_o}
    E["realizado_com_rateio_safra"] = E["realizado_safra"]
    E["area_plantada_safra_cult"] = {"|".join(k): v for k, v in area_sc.items()}

    dir_r = real[real.tipo_cc == "Produtivo"].groupby(["safra", "cultura"]).v.sum()
    dir_o = orc[orc.tipo_cc == "Produtivo"].groupby(["safra", "cultura"]).v.sum()
    E["direto_ha_safra_cult"] = {f"{s}|{c}": v / area_sc[(s, c)] for (s, c), v in dir_r.items()}

    def com_rateio(direto, rat):
        out = {}
        for (s, c), a in area_sc.items():
            rr = sum(v for (s2, _, c2), v in rat.items() if s2 == s and c2 == c)
            d = direto.get((s, c), 0.0)
            if rr or d:
                out[(s, c)] = d + rr
        return out

    cr_r, cr_o = com_rateio(dir_r, rat_r), com_rateio(dir_o, rat_o)
    E["com_rateio_ha_safra_cult"] = {f"{s}|{c}": v / area_sc[(s, c)] for (s, c), v in cr_r.items()}
    E["orc_com_rateio_ha_safra_cult"] = {f"{s}|{c}": v / area_sc[(s, c)] for (s, c), v in cr_o.items()}

    colh = prod[prod.producao_realizada_sc.notna()]
    p_sc = colh.groupby(["safra", "cod_cultura"]).producao_realizada_sc.sum()
    a_colh = colh.groupby(["safra", "cod_cultura"]).area_ha.sum()
    E["producao_safra_cult"] = {"|".join(k): v for k, v in p_sc.items()}
    E["produtiv_real_safra_cult"] = {"|".join(k): p_sc[k] / a_colh[k] for k in p_sc.index}
    prod["po"] = prod.area_ha * prod.produtividade_orcada_sc_ha
    po = prod.groupby(["safra", "cod_cultura"]).po.sum()
    E["produtiv_orc_safra_cult"] = {"|".join(k): po[k] / area_sc[k] for k in po.index}
    E["custo_total_sc_safra_cult"] = {f"{s}|{c}": cr_r[(s, c)] / p_sc[(s, c)] for (s, c) in p_sc.index}

    # Insumos: preço x quantidade, por safra x cultura x insumo, meses fechados
    ins_f = ins[ins.data <= CORTE]
    contas_ins = set(b["conta_ins"].values())
    E["insumos_comprados_safra"] = g(ins_f, "safra")
    ins_f = ins_f.assign(conta=ins_f.cod_insumo.map(b["conta_ins"]))
    E["insumos_comprados_safra_conta"] = g(ins_f, ["safra", "conta"])
    E["orcado_insumos_safra"] = g(orc_f[orc_f.cod_conta.isin(contas_ins)], "safra")
    comp = ins_f.groupby(["safra", "cod_cultura", "cod_insumo"])[["q", "v"]].sum()
    pr = prem.set_index(["safra", "cod_cultura", "cod_item"])
    orc_full = orc.groupby(["safra", "cultura", "cod_conta"]).v.sum()
    orc_per = orc_f.groupby(["safra", "cultura", "cod_conta"]).v.sum()
    grade = set(comp.index) | {k for k in pr.index if k[2] in b["conta_ins"]}
    ep, eq = {}, {}
    for (s, c, i) in grade:
        q, v = (comp.loc[(s, c, i)].q, comp.loc[(s, c, i)].v) if (s, c, i) in comp.index else (None, None)
        tem_p = (s, c, i) in pr.index
        p = pr.loc[(s, c, i)].preco if tem_p else None
        d = pr.loc[(s, c, i)].dose if tem_p else None
        conta = b["conta_ins"][i]
        full = orc_full.get((s, c, conta), 0.0)
        frac = orc_per.get((s, c, conta), 0.0) / full if full else 0.0
        q_orc = d * area_sc.get((s, c), 0.0) * frac if tem_p else 0.0
        e_p = (v - p * q) if (tem_p and q is not None) else 0.0
        if v is None and not q_orc:
            e_q = 0.0
        elif not tem_p:
            e_q = v
        else:
            e_q = p * (q or 0.0) - p * q_orc
        ep[s] = ep.get(s, 0.0) + e_p
        eq[s] = eq.get(s, 0.0) + e_q
    E["efeito_preco_ins_safra"] = {s: v for s, v in ep.items() if s in E["insumos_comprados_safra"]}
    E["efeito_qtd_ins_safra"] = {s: v for s, v in eq.items() if s in E["insumos_comprados_safra"]}
    # Identidade preço + quantidade = comprado - orçado. Tolerância R$ 0,05: o orçado gravado foi
    # arredondado ao centavo linha a linha (mês x centro de custo), a premissa não.
    E["identidade_ins_safra_faz"] = ({}, 0.05)
    E["identidade_ins_safra_cult_conta"] = ({}, 0.05)

    # Conciliação: insumos comprados - insumos sem lançamento = realizado das contas de insumo (tem de dar zero)
    E["conciliacao_insumos_erp_safra"] = {}
    lanc = real.groupby("id_lancamento").v.sum()
    ids = ins.id_lancamento.unique()
    E["insumos_sem_lancamento"] = {"-": ins.v.sum() - lanc.reindex(ids).fillna(0).sum()}

    anp = b["anp"]
    s10 = anp[(anp.uf == "MT") & (anp.produto == "Diesel S10")]
    E["anp_s10_mt_safra"] = s10.groupby("safra").p.mean().to_dict()
    ap = b["ap"]
    E["litros_safra"] = ap.groupby("safra").l.sum().to_dict()
    dsl = real[real.cod_conta == "2.01.001"]
    E["diesel_real_safra"] = dsl.groupby("safra").v.sum().to_dict()
    p_dsl = prem[prem.cod_item == "DIESEL"].groupby("safra").preco.mean()
    l_f = ap[ap.data <= CORTE].groupby("safra").l.sum()
    v_f = dsl[dsl.data <= CORTE].groupby("safra").v.sum()
    o_f = orc_f[orc_f.cod_conta == "2.01.001"].groupby("safra").v.sum()
    E["efeito_preco_diesel_safra"] = {s: v_f.get(s, 0) - p_dsl[s] * l_f.get(s, 0) for s in p_dsl.index}
    E["efeito_qtd_diesel_safra"] = {s: p_dsl[s] * l_f.get(s, 0) - o_f.get(s, 0) for s in p_dsl.index}
    E["identidade_diesel_safra"] = {}

    out = {}
    for k, v in E.items():
        out[k] = v if isinstance(v, tuple) else (v, TOL)
    return out


def le_medidas(caminho):
    t = pd.read_csv(caminho, sep="\t", dtype=str, keep_default_na=False, encoding="utf-8")
    med = {}
    for teste, x in t.groupby("teste"):
        d = {}
        for _, r in x.iterrows():
            d[r.chave] = None if r.valor == "" else float(r.valor)
        med[teste] = d
    return med


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("medidas")
    ap.add_argument("--md")
    a = ap.parse_args()
    med = le_medidas(a.medidas)
    esp = esperado(carrega())
    linhas, falhas = [], []

    def registra(nome, ok, det):
        linhas.append((nome, "OK" if ok else "FALHA", det))
        print(("OK    " if ok else "FALHA ") + nome + " | " + det)
        if not ok:
            falhas.append(nome)

    for nome, (e, tol) in esp.items():
        m = med.get(nome)
        if m is None:
            registra(nome, False, "consulta não encontrada no .tsv")
            continue
        if list(e.values()) == [None]:
            v = m.get("-")
            registra(nome, v is None, "esperado em branco; medida = " + ("em branco" if v is None else f"{v:,.2f}"))
            continue
        chaves = set(e) | {k for k, v in m.items() if v is not None and k != "-"} | ({"-"} if "-" in e else set())
        piores, n_dif, maxd = [], 0, 0.0
        for k in sorted(chaves):
            ve = e.get(k) or 0.0
            vm = m.get(k) or 0.0
            dif = abs(ve - vm)
            maxd = max(maxd, dif)
            if dif >= tol or (isinstance(vm, float) and math.isnan(vm)):
                n_dif += 1
                piores.append(f"{k}: medida {vm:,.4f} x conta {ve:,.4f}")
        det = f"{len(chaves)} valores, maior diferença {maxd:.4f} (tolerância {tol})"
        if piores:
            det += "; " + "; ".join(piores[:3])
        registra(nome, n_dif == 0, det)

    # Totais da F3, até o centavo
    for s, v in F3_REALIZADO.items():
        vm = med["realizado_safra"].get(s) or 0.0
        registra(f"F3 realizado {s}", abs(vm - v) < TOL, f"medida {vm:,.2f} x F3 {v:,.2f}")
    for s, v in F3_ORCADO.items():
        vm = med["orcado_safra"].get(s) or 0.0
        registra(f"F3 orçado {s}", abs(vm - v) < TOL, f"medida {vm:,.2f} x F3 {v:,.2f}")
    vm = med["realizado_total"]["-"]
    registra("F3 realizado total", abs(vm - F3_REALIZADO_TOTAL) < TOL, f"medida {vm:,.2f} x F3 {F3_REALIZADO_TOTAL:,.2f}")
    futuros = [k for k in med["realizado_acum_mes"] if k > "2026-11-01" and med["realizado_acum_mes"][k] is not None]
    registra("Realizado acumulado em branco depois de nov/2026", not futuros, f"{len(futuros)} meses com valor")

    print()
    print("TUDO OK" if not falhas else f"{len(falhas)} FALHA(S): {', '.join(falhas)}")
    if a.md:
        txt = ["| Teste | Resultado | Detalhe |", "|---|---|---|"]
        txt += [f"| {n} | {r} | {d.replace('|', '/')} |" for n, r, d in linhas]
        Path(a.md).write_text("\n".join(txt) + "\n", encoding="utf-8")
    sys.exit(1 if falhas else 0)


if __name__ == "__main__":
    main()
