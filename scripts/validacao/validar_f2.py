# -*- coding: utf-8 -*-
"""Valida o resultado do Power Query (F2) contra o gabarito da F1.

Uso:
    python scripts/validacao/validar_f2.py <pasta com os .tsv exportados do modelo>

Os .tsv sao gerados por scripts/validacao/exportar_tabelas.ps1 depois de atualizar o modelo
no Power BI Desktop. O script compara cada tabela final com a "verdade" que o gerador guardou em
docs/gabarito/ e imprime OK/FALHA por checagem. Criterio de valor: diferenca < R$ 0,01.
Sai com codigo 1 se alguma checagem falhar.
"""
import sys
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[2]
RAW = RAIZ / "data" / "raw"
GAB = RAIZ / "docs" / "gabarito"
TOL = 0.01
R = dict(sep=";", dtype=str, keep_default_na=False, encoding="utf-8")

falhas = []


def checa(nome, ok, detalhe=""):
    print(("OK    " if ok else "FALHA ") + nome + (" | " + detalhe if detalhe else ""))
    if not ok:
        falhas.append(nome)


def num(t):
    t = str(t).strip().replace("R$", "").replace(" ", "")
    if t == "":
        return float("nan")
    if "," in t:
        t = t.replace(".", "").replace(",", ".")
    return float(t)


def safra(d):
    d = pd.to_datetime(d)
    ini = d.dt.year.where(d.dt.month >= 9, d.dt.year - 1)
    return ini.astype(str) + "/" + ((ini + 1) % 100).astype(str).str.zfill(2)


def le(pasta, nome):
    return pd.read_csv(pasta / f"{nome}.tsv", sep="\t", dtype=str, keep_default_na=False, encoding="utf-8")


def main(pasta):
    pasta = Path(pasta)
    err = pd.read_csv(GAB / "erros_injetados.csv", **R)
    # ------------------------------------------------------------ lancamentos
    real = le(pasta, "fRealizado")
    real["v"] = real["valor"].astype(float)
    exc = le(pasta, "fExcecoes")
    gab = pd.read_csv(GAB / "realizado_limpo.csv", **R)
    gab["v"] = gab["valor"].map(num)
    nulos = set(err[err.tipo_erro == "valor_nulo"].id_registro)
    esperado = gab[~gab.id_lancamento.isin(nulos)]

    checa("fRealizado + fExcecoes = lancamentos verdadeiros", len(real) + len(exc) == len(gab),
          f"{len(real)} + {len(exc)} = {len(real) + len(exc)} (gabarito: {len(gab)})")
    checa("fRealizado = verdadeiros menos os valores nulos", len(real) == len(esperado), f"{len(real)} x {len(esperado)}")
    checa("ids de fRealizado iguais aos do gabarito", set(real.id_lancamento) == set(esperado.id_lancamento))
    checa("fExcecoes = os 9 valores nulos", set(exc.id_registro) == nulos, f"{len(exc)} linhas")
    checa("sem id_lancamento repetido", real.id_lancamento.is_unique)

    m = real.merge(esperado, on="id_lancamento", suffixes=("", "_g"))
    d_valor = (m.v - m.v_g).abs()
    checa("valor linha a linha (max < 0,01)", d_valor.max() < TOL, f"max {d_valor.max():.6f}")
    checa("data linha a linha", (m.data != pd.to_datetime(m.data_g, format="%d/%m/%Y").dt.strftime("%Y-%m-%d")).sum() == 0)
    checa("conta linha a linha (inclui as 71 inativas remapeadas)", (m.cod_conta != m.cod_conta_g).sum() == 0)
    # Centro de custo: o ERP gravou 53 codigos errados. 40 voltam ao codigo certo (maiuscula, espaco, "F01-" > "FZ01-");
    # 13 sao codigos que nao existem (ex.: FZ00-GER), nao ha como saber o centro certo: viram SEM CADASTRO, de proposito.
    sem_cad = set(real[real.cod_cc == "SEM CADASTRO"].id_lancamento)
    ids_cc = set(err[err.tipo_erro == "cc_sem_cadastro"].id_registro)
    cc_dif = m[m.cod_cc != m.cod_cc_g]
    checa("centro de custo: so difere do gabarito onde o codigo e irrecuperavel (SEM CADASTRO)",
          set(cc_dif.id_lancamento) == sem_cad and sem_cad <= ids_cc,
          f"{len(ids_cc & set(real.id_lancamento)) - len(sem_cad)} recuperados, {len(sem_cad)} em SEM CADASTRO")

    # totais
    real["safra"] = safra(real["data"])
    tot_r = real.groupby("safra").v.sum().round(2)
    tot_g = esperado.groupby("safra").v.sum().round(2)
    for s in sorted(tot_g.index):
        dif = abs(tot_r.get(s, 0) - tot_g[s])
        checa(f"total realizado safra {s}", dif < TOL, f"PQ {tot_r.get(s, 0):,.2f} | gabarito {tot_g[s]:,.2f} | dif {dif:.4f}")
    por_conta_r = real.groupby(["safra", "cod_conta"]).v.sum()
    por_conta_g = esperado.groupby(["safra", "cod_conta"]).v.sum()
    j = pd.concat([por_conta_r, por_conta_g], axis=1, keys=["pq", "g"]).fillna(0)
    checa("total por safra x conta (todas as combinacoes)", (j.pq - j.g).abs().max() < TOL,
          f"{len(j)} combinacoes, dif max {(j.pq - j.g).abs().max():.6f}")
    esp2 = esperado.copy()
    esp2.loc[esp2.id_lancamento.isin(sem_cad), "cod_cc"] = "SEM CADASTRO"
    por_cc_r = real.groupby(["safra", "cod_cc"]).v.sum()
    por_cc_g = esp2.groupby(["safra", "cod_cc"]).v.sum()
    j2 = pd.concat([por_cc_r, por_cc_g], axis=1, keys=["pq", "g"]).fillna(0)
    checa("total por safra x centro de custo", (j2.pq - j2.g).abs().max() < TOL, f"dif max {(j2.pq - j2.g).abs().max():.6f}")
    soma_exc = gab[gab.id_lancamento.isin(nulos)].v.sum()
    print(f"INFO  valor verdadeiro dos 9 lancamentos em fExcecoes (fora do realizado): R$ {soma_exc:,.2f}")

    # erros por tipo
    for tipo in ["data_em_texto", "valor_formato", "conta_inativa", "cc_sem_cadastro", "duplicidade_exata", "duplicidade_documento", "fornecedor_variacao"]:
        ids = set(err[(err.tipo_erro == tipo) & (err.arquivo == "lancamentos_realizados.csv")].id_registro)
        print(f"INFO  erro {tipo}: {len(ids)} no gabarito; presentes em fRealizado: {len(ids & set(real.id_lancamento))}")
    ids_forn = err[err.tipo_erro == "fornecedor_variacao"].set_index("id_registro").valor_original
    rf = real.set_index("id_lancamento").fornecedor
    comum = [i for i in ids_forn.index if i in rf.index]
    ruins = [i for i in comum if rf[i] != ids_forn[i]]
    checa("fornecedor padronizado = grafia original (fornecedor_variacao)", not ruins, f"{len(comum)} conferidos, {len(ruins)} diferentes")
    raw = pd.read_csv(RAW / "lancamentos_realizados.csv", **R).drop_duplicates("id_lancamento").set_index("id_lancamento")
    n_forn = len(rf.index.intersection(set(esperado.id_lancamento)))
    checa("fornecedores: apenas 28+ grafias unificadas, sem novas", rf.nunique() <= 32, f"{rf.nunique()} fornecedores distintos")
    inat = set(err[err.tipo_erro == "conta_inativa"].id_registro) & set(real.id_lancamento)
    checa("nenhuma conta inativa (x.99.001) em fRealizado", not real.cod_conta.str.contains(r"\.99\.").any(), f"{len(inat)} remapeadas")

    # ------------------------------------------------------------ orcado
    orc = le(pasta, "fOrcado")
    orc["v"] = orc["valor"].astype(float)
    cg = pd.read_csv(GAB / "orcamento_conferencia.csv", **R)
    cg["v"] = cg["valor"].map(num)
    orc["mes"] = orc["data"].str[:7]
    checa("fOrcado: numero de linhas", len(orc) == len(cg), f"{len(orc)} x {len(cg)}")
    mo = orc.merge(cg, left_on=["mes", "cod_conta", "cod_cc"], right_on=["mes", "cod_conta", "cod_cc"], suffixes=("", "_g"))
    checa("fOrcado: cada conta x cc x mes casa com a conferencia", len(mo) == len(cg) and (mo.v - mo.v_g).abs().max() < TOL,
          f"{len(mo)} casadas, dif max {(mo.v - mo.v_g).abs().max():.6f}")
    orc["safra"] = safra(orc["data"])
    for s, v in orc.groupby("safra").v.sum().round(2).items():
        g = cg[cg.safra == s].v.sum()
        checa(f"total orcado safra {s}", abs(v - g) < TOL, f"PQ {v:,.2f} | conferencia {g:,.2f}")
    checa("fOrcado sem linha TOTAL", not (orc.cod_conta == "TOTAL").any())

    # ------------------------------------------------------------ apontamentos
    op = le(pasta, "fOperacoes")
    ra = pd.read_csv(RAW / "apontamentos_operacionais.csv", **R)
    checa("fOperacoes: numero de linhas = apontamentos do ERP", len(op) == len(ra) and op.id_apontamento.is_unique, f"{len(op)}")
    ea = err[err.arquivo == "apontamentos_operacionais.csv"].set_index(["id_registro", "tipo_erro"])
    verd = ra.set_index("id_apontamento").copy()
    for (i, t), r in ea.iterrows():
        if t == "data_em_texto":
            verd.loc[i, "data"] = r.valor_original
        elif t == "area_acima_do_talhao":
            verd.loc[i, "area_trabalhada_ha"] = r.valor_original
        elif t == "talhao_sem_cadastro":
            verd.loc[i, "cod_talhao"] = r.valor_original
    mm = op.set_index("id_apontamento").join(verd, rsuffix="_g")  # noqa
    dd = pd.to_datetime(mm.data_g, format="%d/%m/%Y").dt.strftime("%Y-%m-%d")
    checa("fOperacoes: data = verdade", (mm.data != dd).sum() == 0)
    da = (mm.area_trabalhada_ha.astype(float) - mm.area_trabalhada_ha_g.map(num)).abs()
    checa("fOperacoes: area = verdade (7 areas x10 corrigidas)", da.max() < 0.001, f"dif max {da.max():.4f}")
    t_irrec = set(ea.reset_index().query("tipo_erro=='talhao_sem_cadastro'").id_registro) & set(ra[ra.cod_talhao.str.contains("T99")].id_apontamento)
    tal_ok = mm[mm.cod_talhao == mm.cod_talhao_g]
    checa("fOperacoes: talhao = verdade, exceto irrecuperaveis (FZxxT99 > SEM CADASTRO)",
          set(mm[mm.cod_talhao != mm.cod_talhao_g].index) == t_irrec and (mm.loc[list(t_irrec), "cod_talhao"] == "SEM CADASTRO").all(),
          f"{len(t_irrec)} em SEM CADASTRO, {len(ea.reset_index().query('tipo_erro==\"talhao_sem_cadastro\"')) - len(t_irrec)} recuperados")
    for c in ["horas_maquina", "litros_diesel"]:
        a = mm[c].replace("", float("nan")).astype(float)
        b = mm[c + "_g"].map(num)
        checa(f"fOperacoes: {c} igual ao ERP (vazio continua vazio)", ((a - b).abs().fillna(0).max() < 0.001) and (a.isna() == b.isna()).all(),
              f"{int(a.isna().sum())} vazios")

    # ------------------------------------------------------------ demais
    ins = le(pasta, "fInsumos")
    ri = pd.read_csv(RAW / "insumos_movimentacao.csv", **R)
    checa("fInsumos: linhas e soma do valor", len(ins) == len(ri) and abs(ins.valor.astype(float).sum() - ri.valor.map(num).sum()) < TOL,
          f"{len(ins)} linhas, R$ {ins.valor.astype(float).sum():,.2f}")
    pr = le(pasta, "fProducao")
    rp = pd.read_csv(RAW / "producao.csv", **R)
    checa("fProducao: linhas e soma da producao", len(pr) == len(rp) and abs(pr.producao_realizada_sc.replace("", "0").astype(float).sum() - rp.producao_realizada_sc.map(lambda t: 0 if t == "" else num(t)).sum()) < TOL,
          f"{len(pr)} linhas")
    di = le(pasta, "fPrecoDiesel")
    rd = pd.read_csv(RAW / "precos_diesel_anp.csv", **R)
    checa("fPrecoDiesel: linhas e preco medio", len(di) == len(rd) and abs(di.preco_medio_revenda.astype(float).sum() - rd.preco_medio_revenda.map(num).sum()) < 1e-6, f"{len(di)} linhas")
    pm = le(pasta, "fPremissas")
    checa("fPremissas: linhas", len(pm) == len(pd.read_csv(RAW / "orcamento_premissas.csv", **R)), f"{len(pm)}")
    pc = pd.read_csv(RAW / "plano_contas.csv", **R)
    dc = le(pasta, "dConta")
    checa("dConta: so contas analiticas (40) e todas as contas dos fatos existem", len(dc) == (pc.tipo_conta == "Analitica").sum() and set(real.cod_conta) | set(orc.cod_conta) <= set(dc.cod_conta), f"{len(dc)} contas")
    checa("dConta: grupo e subgrupo preenchidos", (dc.grupo != "").all() and (dc.subgrupo != "").all())
    cc = le(pasta, "dCentroCusto")
    checa("dCentroCusto: todos os cc dos fatos existem (inclui SEM CADASTRO)", set(real.cod_cc) | set(orc.cod_cc) <= set(cc.cod_cc), f"{len(cc)} linhas")
    tl = le(pasta, "dTalhao")
    checa("dTalhao: todos os talhoes dos fatos existem (inclui SEM CADASTRO)", set(op.cod_talhao) | set(ins.cod_talhao) | set(pr.cod_talhao) <= set(tl.cod_talhao), f"{len(tl)} linhas")
    fz = le(pasta, "dFazenda")
    checa("dFazenda: 3 fazendas + CORP + SEM CADASTRO e todas as fazendas de dTalhao e dCentroCusto existem",
          len(fz) == 5 and set(tl.cod_fazenda) | set(cc.cod_fazenda) <= set(fz.cod_fazenda), f"{len(fz)} linhas")
    cu = le(pasta, "dCultura")
    checa("dCultura: soja, milho, NA e SEM CADASTRO; todas as culturas dos fatos e dos centros existem",
          len(cu) == 4 and set(op.cod_cultura) | set(ins.cod_cultura) | set(pr.cod_cultura) | set(cc.cod_cultura) <= set(cu.cod_cultura), f"{len(cu)} linhas")
    ca = le(pasta, "dCalendario")
    s_map = ca.set_index("Data").AnoSafra
    checa("dCalendario: ano-safra set-ago", s_map["2025-08-31"] == "2024/25" and s_map["2025-09-01"] == "2025/26" and s_map["2027-08-31"] == "2026/27")
    checa("dCalendario: cobre todas as datas de fRealizado, fOrcado e fOperacoes", set(real.data) | set(orc.data) | set(op.data) <= set(ca.Data))
    checa("dCalendario: Data sem repeticao", ca.Data.is_unique, f"{len(ca)} dias")
    checa("dCalendario: 01/09/2022 a 31/08/2027 (1.826 dias)", ca.Data.min() == "2022-09-01" and ca.Data.max() == "2027-08-31" and len(ca) == 1826, f"{ca.Data.min()} a {ca.Data.max()}")

    print()
    print("RESULTADO:", "TUDO OK" if not falhas else f"{len(falhas)} FALHA(S): {falhas}")
    return 1 if falhas else 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(2)
    sys.exit(main(sys.argv[1]))
