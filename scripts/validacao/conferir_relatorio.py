"""Confere os números do relatório (F5) contra os números de referência de docs/validacao-f4.md.

Lê cada visual de FazendaModelo.Report, monta a consulta DAX que o visual faz (medidas da _Medidas,
filtro da safra escolhida no segmentador e filtros do próprio visual), roda no modelo aberto no
Power BI Desktop (via rodar_consultas.ps1, só leitura) e compara:

- cartões e linhas de total de tabelas/matrizes: valor da safra x tabela da F4;
- gráficos com categoria: a soma das barras (medidas que somam) x total da safra na F4;
- visuais por cultura: valor por safra e cultura x tabela de custo por cultura da F4;
- visual por safra (diesel, ignora o segmentador): valor de cada safra x F4;
- cartão com filtro de centro de custo (SEM CADASTRO): conta direta no gabarito (realizado_limpo.csv +`n  erros_injetados.csv: lançamentos cujo centro de custo não existe no cadastro).

Tolerância: meia unidade da última casa mostrada na F4 (ex.: R$ 0,005 para valores com centavos).

Uso (com FazendaModelo.pbip aberto no Desktop e dados carregados):
    python scripts/validacao/conferir_relatorio.py --md "%TEMP%\\conferencia_f5.md"
"""

import argparse
import csv
import json
import re
import subprocess
import sys
import tempfile
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
PAGES = RAIZ / "FazendaModelo.Report" / "definition" / "pages"
REF_MD = RAIZ / "docs" / "validacao-f4.md"
CSV_REALIZADO = RAIZ / "docs" / "gabarito" / "realizado_limpo.csv"
CSV_ERROS = RAIZ / "docs" / "gabarito" / "erros_injetados.csv"
RUNNER = Path(__file__).with_name("rodar_consultas.ps1")
SAFRAS = ["2024/25", "2025/26", "2026/27"]

# medida da _Medidas -> coluna da tabela de referência em validacao-f4.md
MAPA = {
    "Realizado (meses fechados)": "Realizado (meses fechados)",
    "Orçado (meses fechados)": "Orçado (meses fechados)",
    "Desvio R$": "Desvio R$",
    "Desvio %": "Desvio %",
    "Insumos comprados R$": "Insumos comprados",
    "Orçado de insumos R$": "Orçado de insumos",
    "Efeito preço insumos R$": "Efeito preço",
    "Efeito quantidade insumos R$": "Efeito quantidade",
    "Insumos sem lançamento no realizado R$": "Sem lançamento no ERP",
    "Custo do diesel por litro": "R$/l pago",
    "Preço ANP diesel S10 MT": "ANP S10 MT",
    "Preço pago vs ANP S10 MT (R$/l)": "Pago − ANP",
    "Efeito preço diesel R$": "Efeito preço diesel",
    "Efeito quantidade diesel R$": "Efeito litros diesel",
    # por cultura
    "Realizado com rateio por ha": "Com rateio R$/ha",
    "Orçado com rateio por ha": "Orçado com rateio R$/ha",
    "Produtividade realizada (sc/ha)": "Produtividade (sc/ha)",
    "Custo total por saca (com rateio)": "Custo total R$/sc",
}
SOMAM = {"Realizado (meses fechados)", "Orçado (meses fechados)", "Desvio R$", "Insumos comprados R$",
         "Orçado de insumos R$", "Efeito preço insumos R$", "Efeito quantidade insumos R$",
         "Insumos sem lançamento no realizado R$", "Efeito preço diesel R$", "Efeito quantidade diesel R$"}


# ------------------------------------------------------------------ referência (F4)
def numero_br(txt):
    """'+3.938.955,40' -> (Decimal, casas, é_percentual)."""
    t = txt.strip().replace("−", "-").replace("+", "").replace(" ", "")
    pct = t.endswith("%")
    t = t.rstrip("%").replace(".", "").replace(",", ".")
    casas = len(t.split(".")[1]) if "." in t else 0
    return Decimal(t), casas, pct


def norm_cultura(s):
    return s.replace("ª", "a").strip()


def le_referencia():
    """Devolve ref[safra][coluna] e ref_cultura[(safra, cultura)][coluna] = (valor, casas, pct)."""
    ref = defaultdict(dict)
    ref_cult = defaultdict(dict)
    linhas = REF_MD.read_text(encoding="utf-8").splitlines()
    i = 0
    while i < len(linhas):
        if linhas[i].startswith("| Safra |"):
            cab = [c.strip() for c in linhas[i].strip("|").split("|")]
            i += 2
            while i < len(linhas) and linhas[i].startswith("|"):
                cel = [c.strip() for c in linhas[i].strip("|").split("|")]
                safra = re.sub(r"\s*\(.*\)", "", cel[0])
                if cab[1] == "Cultura":
                    alvo = ref_cult[(safra, norm_cultura(cel[1]))]
                    pares = zip(cab[2:], cel[2:])
                else:
                    alvo = ref[safra]
                    pares = zip(cab[1:], cel[1:])
                for c, v in pares:
                    alvo[c] = numero_br(v)
                i += 1
        i += 1
    return ref, ref_cult


def ids_sem_cadastro():
    """Lançamentos cujo centro de custo, mesmo depois de normalizado (maiúscula e sem espaço nas pontas),
    não existe no cadastro: são os que o Power Query manda para SEM CADASTRO."""
    validos = set()
    with open(CSV_REALIZADO, encoding="utf-8") as f:
        validos = {r["cod_cc"] for r in csv.DictReader(f, delimiter=";")}
    ids = set()
    with open(CSV_ERROS, encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter=";"):
            if r["tipo_erro"] == "cc_sem_cadastro" and normaliza(r["valor_com_erro"]) not in validos:
                ids.add(r["id_registro"])
    return ids


def normaliza(codigo):
    """Mesma regra do fnNormalizarCodigo (Power Query): maiúscula, trim, espaço vira hífen, F01 vira FZ01."""
    t = codigo.strip().upper().replace(" ", "-")
    if t.startswith("F") and not t.startswith("FZ"):
        t = "FZ" + t[1:]
    return t


def realizado_csv(ccs):
    """Realizado por safra (gabarito) dos lançamentos que caem nos centros de custo pedidos."""
    sem_cad = ids_sem_cadastro() if "SEM CADASTRO" in ccs else set()
    tot = defaultdict(Decimal)
    with open(CSV_REALIZADO, encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter=";"):
            cc = "SEM CADASTRO" if r["id_lancamento"] in sem_cad else r["cod_cc"]
            if cc in ccs and r["valor"]:
                tot[r["safra"]] += Decimal(r["valor"].replace(".", "").replace(",", "."))
    return tot


# ------------------------------------------------------------------ visuais
def campo(p):
    k = "Measure" if "Measure" in p["field"] else "Column"
    return k, p["field"][k]["Expression"]["SourceRef"]["Entity"], p["field"][k]["Property"]


def le_visuais():
    for vj in sorted(PAGES.glob("*/visuals/*/visual.json")):
        v = json.loads(vj.read_text(encoding="utf-8"))
        q = v.get("visual", {}).get("query", {}).get("queryState")
        if not q:
            continue
        tipo = v["visual"]["visualType"]
        if tipo == "slicer":
            continue
        medidas, colunas = [], []
        for papel in ("Category", "Rows", "Series", "Values", "Y", "dataset"):
            for p in q.get(papel, {}).get("projections", []):
                k, t, c = campo(p)
                if k == "Measure" and c.startswith(("SVG ", "HTML ")):
                    continue   # medidas de visual (texto SVG/HTML), sem valor numérico para conferir
                (medidas if k == "Measure" else colunas).append((t, c) if k == "Column" else c)
        filtros = []
        for f in v.get("filterConfig", {}).get("filters", []):
            cond = f["filter"]["Where"][0]["Condition"]["In"]
            vals = [x[0]["Literal"]["Value"].strip("'") for x in cond["Values"]]
            filtros.append((f["field"]["Column"]["Expression"]["SourceRef"]["Entity"],
                            f["field"]["Column"]["Property"], vals))
        pagina = vj.parents[2].name
        yield {"pagina": pagina, "nome": v["name"], "tipo": tipo, "medidas": medidas,
               "colunas": colunas, "filtros": filtros, "sem_slicer": ignora_slicer(pagina, v["name"])}


def ignora_slicer(pagina, nome):
    pj = json.loads((PAGES / pagina / "page.json").read_text(encoding="utf-8"))
    return any(i["target"] == nome and i["type"] == "NoFilter" for i in pj.get("visualInteractions", []))


def treatas(t, c, vals):
    lista = ", ".join('"' + x.replace('"', '""') + '"' for x in vals)
    return f"TREATAS ( {{ {lista} }}, '{t}'[{c}] )"


def consulta(grupo, filtros, medidas):
    partes = []
    if grupo:
        partes.append(f"'{grupo[0]}'[{grupo[1]}]")
    partes += filtros
    partes += [f'"m{i}", [{m}]' for i, m in enumerate(medidas)]
    return "EVALUATE SUMMARIZECOLUMNS ( " + ", ".join(partes) + " )"


def monta_testes(visuais):
    testes = []  # (id, dax, info)
    for v in visuais:
        meds = v["medidas"]
        if not meds:
            continue
        fvis = [treatas(t, c, vals) for t, c, vals in v["filtros"]]
        grupo = v["colunas"][0] if v["colunas"] else None
        base = f'{v["pagina"]}/{v["nome"].split("_", 3)[-1]}'
        if grupo == ("dCalendario", "AnoSafra"):
            testes.append((f"{base}|por_safra", consulta(grupo, fvis, meds), {"v": v, "modo": "por_safra"}))
            continue
        for s in SAFRAS:
            fs = [treatas("dCalendario", "AnoSafra", [s])] + fvis
            if grupo == ("dCultura", "descricao"):
                testes.append((f"{base}|{s}|cultura", consulta(grupo, fs, meds), {"v": v, "modo": "cultura", "safra": s}))
            elif v["tipo"] in ("card", "tableEx", "pivotTable"):
                testes.append((f"{base}|{s}|total", consulta(None, fs, meds), {"v": v, "modo": "total", "safra": s}))
            elif grupo:
                soma = [m for m in meds if m in SOMAM]
                if soma:
                    testes.append((f"{base}|{s}|soma", consulta(grupo, fs, soma),
                                   {"v": v, "modo": "soma", "safra": s, "medidas": soma}))
    return testes


def roda(testes):
    with tempfile.TemporaryDirectory() as d:
        ent, sai = Path(d) / "consultas.tsv", Path(d) / "resultados.tsv"
        ent.write_text("\n".join(f"{i}\t{dax}" for i, dax, _ in testes) + "\n", encoding="utf-8")
        subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(RUNNER),
                        "-Entrada", str(ent), "-Saida", str(sai)], check=True)
        res = defaultdict(lambda: defaultdict(dict))
        with open(sai, encoding="utf-8") as f:
            for r in csv.DictReader(f, delimiter="\t"):
                res[r["teste"]][int(r["linha"])][r["coluna"].strip("[]").split("[")[-1]] = r["valor"]
        return res


def compara(valor, esperado):
    ref, casas, pct = esperado
    if valor in ("", None):
        return False, None, ref
    x = Decimal(valor) * (100 if pct else 1)
    tol = Decimal(5) / (Decimal(10) ** (casas + 1)) + Decimal("0.000001")
    return abs(x - ref) <= tol, x, ref


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--md", help="grava o resultado em Markdown neste arquivo")
    a = ap.parse_args()

    ref, ref_cult = le_referencia()
    visuais = list(le_visuais())
    testes = monta_testes(visuais)
    res = roda(testes)
    csv_cache = {}

    linhas, ok_n, falha_n, sem_ref = [], 0, 0, set()

    def registra(teste, medida, chave, valor, esperado, origem="F4"):
        nonlocal ok_n, falha_n
        ok, x, r = compara(valor, esperado)
        ok_n += ok
        falha_n += not ok
        linhas.append((teste, medida, chave, "OK" if ok else "FALHOU",
                       "vazio" if x is None else f"{x:,.4f}", f"{r:,.4f}", origem))

    for tid, _, info in testes:
        v = info["v"]
        rows = res.get(tid, {})
        if info["modo"] == "por_safra":
            for row in rows.values():
                s = row.get("AnoSafra")
                for i, m in enumerate(v["medidas"]):
                    col = MAPA.get(m)
                    if col and s in ref and col in ref[s]:
                        registra(tid, m, s, row.get(f"m{i}"), ref[s][col])
            continue
        s = info["safra"]
        if info["modo"] == "cultura":
            for row in rows.values():
                cult = norm_cultura(row.get("descricao", ""))
                for i, m in enumerate(v["medidas"]):
                    col = MAPA.get(m)
                    alvo = ref_cult.get((s, cult), {})
                    if col and col in alvo:
                        registra(tid, m, cult, row.get(f"m{i}"), alvo[col])
                    elif col in ("Com rateio R$/ha", "Produtividade (sc/ha)") or not col:
                        sem_ref.add(f"{v['pagina']} · {m} · {s} {cult}")
            continue
        meds = info.get("medidas", v["medidas"])
        if info["modo"] == "soma":
            tot = defaultdict(Decimal)
            for row in rows.values():
                for i, _m in enumerate(meds):
                    if row.get(f"m{i}"):
                        tot[i] += Decimal(row[f"m{i}"])
            row = {f"m{i}": str(tot[i]) for i in range(len(meds))}
        else:
            row = rows.get(0, {})
        filtro_cc = [f for f in v["filtros"] if f[1] == "cod_cc"]
        for i, m in enumerate(meds):
            if filtro_cc and m == "Realizado (meses fechados)":
                ccs = tuple(filtro_cc[0][2])
                if ccs not in csv_cache:
                    csv_cache[ccs] = realizado_csv(ccs)
                registra(tid, m, s, row.get(f"m{i}"), (csv_cache[ccs][s], 2, False), "gabarito (realizado_limpo + erros_injetados)")
                continue
            col = MAPA.get(m)
            if col and s in ref and col in ref[s]:
                registra(tid, m, s, row.get(f"m{i}"), ref[s][col])
            else:
                sem_ref.add(f"{v['pagina']} · {m}")

    print(f"{ok_n} OK, {falha_n} com falha, {len(visuais)} visuais lidos, {len(testes)} consultas")
    for l in linhas:
        if l[3] != "OK":
            print("FALHOU:", l)
    if a.md:
        out = ["| Consulta | Medida | Safra/chave | Resultado | Relatório | Referência | Origem |",
               "|---|---|---|---|---|---|---|"]
        out += ["| " + " | ".join(str(c).replace("|", " · ") for c in l) + " |" for l in linhas]
        out += ["", "Medidas mostradas sem número de referência na F4 (conferidas só pela F4 das medidas):", ""]
        out += [f"- {x}" for x in sorted(sem_ref)]
        Path(a.md).write_text("\n".join(out) + "\n", encoding="utf-8")
    sys.exit(1 if falha_n else 0)


if __name__ == "__main__":
    main()
