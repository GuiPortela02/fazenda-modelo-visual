"""Gera as páginas do relatório FazendaModelo.Report (formato PBIR) a partir de uma especificação em Python.

Uso (com o Power BI Desktop FECHADO, porque ele não relê arquivos alterados por fora):
    python scripts/relatorio/gerar_relatorio.py            # gera as 5 páginas
    python scripts/relatorio/gerar_relatorio.py --paginas 1,2

O script reescreve:
    FazendaModelo.Report/definition/report.json       (tema, filtro de safras do relatório)
    FazendaModelo.Report/definition/pages/            (pages.json e uma pasta por página)
O tema fica em FazendaModelo.Report/StaticResources/RegisteredResources/DadosNoAgro_SoloESinal.json.

Regras seguidas (ver docs/relatorio.md):
- só medidas da tabela _Medidas (nenhuma soma implícita de coluna);
- orçado nunca no grão de dia (os eixos de tempo são mês ou safra);
- cada página responde uma pergunta, que é o título, com no máximo 6 visuais de dados.
"""

import argparse
import json
import shutil
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
REPORT = RAIZ / "FazendaModelo.Report"
DEF = REPORT / "definition"
PAGES = DEF / "pages"

SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition"
S_VISUAL = f"{SCHEMA}/visualContainer/2.9.0/schema.json"
S_PAGE = f"{SCHEMA}/page/2.1.0/schema.json"
S_PAGES = f"{SCHEMA}/pagesMetadata/1.1.0/schema.json"
S_REPORT = f"{SCHEMA}/report/3.3.0/schema.json"

TEMA = "DadosNoAgro_SoloESinal.json"
SAFRA_PADRAO = "2025/26"            # última safra fechada
SAFRAS = ["2024/25", "2025/26", "2026/27"]

# Cores (guia de marca, variação "Solo e Sinal"; ajustes de contraste em docs/relatorio.md)
VERDE_ESCURO = "#143D2B"
VERDE_MEDIO = "#1B5E3F"
APOIO = "#4B5C53"
OURO_GRAFICO = "#A87C12"
CINZA = "#7D8B83"
POSITIVO = "#177A4B"   # abaixo do orçado (economia)
NEGATIVO = "#C8402F"   # acima do orçado (estouro)

W, H = 1280, 720
M = 24          # margem
GAP = 16


# ---------------------------------------------------------------- expressões
def lit(v):
    if isinstance(v, bool):
        s = "true" if v else "false"
    elif isinstance(v, int):
        s = f"{v}L"
    elif isinstance(v, float):
        s = f"{v}D"
    else:
        s = "'" + str(v).replace("'", "''") + "'"
    return {"expr": {"Literal": {"Value": s}}}


def num(v):
    """Número decimal (D), usado em tamanhos de fonte, unidades etc."""
    return {"expr": {"Literal": {"Value": f"{v}D"}}}


def cor(h):
    return {"solid": {"color": lit(h)}}


def col(tabela, coluna):
    return {"Column": {"Expression": {"SourceRef": {"Entity": tabela}}, "Property": coluna}}


def med(nome):
    return {"Measure": {"Expression": {"SourceRef": {"Entity": "_Medidas"}}, "Property": nome}}


def ref(campo):
    k = "Column" if "Column" in campo else "Measure"
    return f'{campo[k]["Expression"]["SourceRef"]["Entity"]}.{campo[k]["Property"]}'


def proj(campo, nome=None):
    k = "Column" if "Column" in campo else "Measure"
    p = {"field": campo, "queryRef": ref(campo), "nativeQueryRef": campo[k]["Property"]}
    if nome:
        p["displayName"] = nome
    return p


def cor_por_sinal(medida_campo, positivo_ruim=True):
    """Regra: valor > 0 (acima do orçado) em vermelho; senão verde."""
    alto, baixo = (NEGATIVO, POSITIVO) if positivo_ruim else (POSITIVO, NEGATIVO)
    return {"solid": {"color": {"expr": {"Conditional": {
        "Cases": [{
            "Condition": {"Comparison": {"ComparisonKind": 1, "Left": medida_campo,
                                         "Right": {"Literal": {"Value": "0D"}}}},
            "Value": {"Literal": {"Value": f"'{alto}'"}},
        }],
        "DefaultValue": {"Literal": {"Value": f"'{baixo}'"}},
    }}}}}


def filtro_in(nome, tabela, coluna, valores, alias="d"):
    return {
        "name": nome,
        "field": col(tabela, coluna),
        "type": "Categorical",
        "filter": {
            "Version": 2,
            "From": [{"Name": alias, "Entity": tabela, "Type": 0}],
            "Where": [{"Condition": {"In": {
                "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": alias}}, "Property": coluna}}],
                "Values": [[{"Literal": {"Value": "'" + v + "'"}}] for v in valores],
            }}}],
        },
        "howCreated": "User",
    }


TODOS = {"data": [{"dataViewWildcard": {"matchingOption": 1}}]}


# ---------------------------------------------------------------- visuais
class Pagina:
    def __init__(self, nome, titulo_aba, pergunta, contexto):
        self.nome = nome
        self.titulo_aba = titulo_aba
        self.pergunta = pergunta
        self.contexto = contexto
        self.visuais = []
        self.interacoes = []
        self.z = 0

    def add(self, nome, x, y, w, h, visual, filtros=None):
        self.z += 1000
        v = {
            "$schema": S_VISUAL,
            "name": f"{self.nome}_{nome}"[:50],
            "position": {"x": x, "y": y, "z": self.z, "height": h, "width": w, "tabOrder": self.z},
            "visual": visual,
        }
        if filtros:
            v["filterConfig"] = {"filters": filtros}
        self.visuais.append(v)
        return v["name"]


def container(titulo=None, subtitulo=None, mostrar_titulo=True):
    o = {}
    if titulo is not None:
        o["title"] = [{"properties": {"show": lit(mostrar_titulo), "text": lit(titulo)}}]
    if subtitulo:
        o["subTitle"] = [{"properties": {"show": lit(True), "text": lit(subtitulo)}}]
    return o


def textbox(paragrafos):
    return {
        "visualType": "textbox",
        "objects": {"general": [{"properties": {"paragraphs": paragrafos}}]},
        "drillFilterOtherVisuals": True,
    }


def run(texto, tamanho, cor_h=VERDE_ESCURO, fonte="Segoe UI", negrito=False):
    st = {"fontFamily": fonte, "fontSize": f"{tamanho}pt", "color": cor_h}
    if negrito:
        st["fontWeight"] = "bold"
    return {"value": texto, "textStyle": st}


def slicer_safra(pagina):
    vis = {
        "visualType": "slicer",
        "query": {"queryState": {"Values": {"projections": [proj(col("dCalendario", "AnoSafra"))]}},
                  "sortDefinition": {"sort": [{"field": col("dCalendario", "AnoSafra"), "direction": "Descending"}]}},
        "objects": {
            "data": [{"properties": {"mode": lit("Dropdown")}}],
            "selection": [{"properties": {"singleSelect": lit(True), "strictSingleSelect": lit(True),
                                          "selectAllCheckboxEnabled": lit(False)}}],
            "header": [{"properties": {"show": lit(True), "text": lit("Safra")}}],
            "general": [{"properties": {"filter": {"filter": filtro_in("x", "dCalendario", "AnoSafra", [SAFRA_PADRAO])["filter"]}}}],
        },
        "visualContainerObjects": container(),
        "syncGroup": {"groupName": "AnoSafra", "fieldChanges": True, "filterChanges": True},
        "drillFilterOtherVisuals": True,
    }
    return pagina.add("slicer_safra", W - M - 200, 8, 200, 72, vis)


def cabecalho(pagina):
    pagina.add("titulo", M, 10, 960, 64, textbox([
        {"textRuns": [run(pagina.pergunta, 20, VERDE_ESCURO, "Segoe UI Black")]},
        {"textRuns": [run(pagina.contexto, 10, APOIO)]},
    ]))
    pagina.add("rodape", M, H - 34, W - 2 * M, 26, textbox([
        {"textRuns": [run("Dados fictícios ilustrativos (só o preço do diesel ANP é dado público real) · "
                          "Meses fechados até nov/2026 · Desvio = realizado − orçado: positivo (vermelho) é gasto acima do orçado · "
                          "Guilherme Portela · Dados no Agro", 8, APOIO)]},
    ]))
    return slicer_safra(pagina)


def card(medida, nome, unidades=None, casas=None, cor_sinal=False, subtitulo=None):
    labels = {"fontSize": num(22)}
    if unidades is not None:
        labels["labelDisplayUnits"] = num(unidades)
    if casas is not None:
        labels["labelPrecision"] = lit(casas)
    if cor_sinal:
        labels["color"] = cor_por_sinal(med(medida))
    objs = {"labels": [{"properties": labels}],
            "categoryLabels": [{"properties": {"show": lit(True), "fontSize": num(10)}}]}
    vco = container(nome, subtitulo, mostrar_titulo=False)
    return {
        "visualType": "card",
        "query": {"queryState": {"Values": {"projections": [proj(med(medida), nome)]}}},
        "objects": objs,
        "visualContainerObjects": vco,
        "drillFilterOtherVisuals": True,
    }


def grafico(tipo, categoria, medidas, titulo, subtitulo=None, ordenar=None, desc=True,
            objetos=None, serie=None, legenda=True, rotulos=False, unidades=None, casas=None):
    qs = {}
    if categoria is not None:
        qs["Category"] = {"projections": [proj(categoria)]}
    qs["Y"] = {"projections": [proj(med(m), n) for m, n in medidas]}
    if serie is not None:
        qs["Series"] = {"projections": [proj(serie)]}
    q = {"queryState": qs}
    if ordenar is not None:
        q["sortDefinition"] = {"sort": [{"field": ordenar, "direction": "Descending" if desc else "Ascending"}],
                               "isDefaultSort": False}
    objs = {"legend": [{"properties": {"show": lit(legenda)}}]}
    if rotulos:
        lab = {"show": lit(True)}
        if tipo in ("clusteredBarChart", "clusteredColumnChart"):
            lab["labelPosition"] = lit("OutsideEnd")   # rótulo fora da barra: legível em barra escura
        if unidades is not None:
            lab["labelDisplayUnits"] = num(unidades)
        if casas is not None:
            lab["labelPrecision"] = lit(casas)
        objs["labels"] = [{"properties": lab}]
    va = {"show": lit(True)}
    if unidades is not None:
        va["labelDisplayUnits"] = num(unidades)
    objs["valueAxis"] = [{"properties": va}]
    if objetos:
        objs.update(objetos)
    return {
        "visualType": tipo,
        "query": q,
        "objects": objs,
        "visualContainerObjects": container(titulo, subtitulo),
        "drillFilterOtherVisuals": True,
    }


def dispersao(detalhe, x, y, titulo, subtitulo=None, cor_pontos=VERDE_MEDIO):
    """Gráfico de dispersão: um ponto por valor de `detalhe`; x e y = (medida, nome)."""
    return {
        "visualType": "scatterChart",
        "query": {"queryState": {
            "Category": {"projections": [proj(detalhe)]},
            "X": {"projections": [proj(med(x[0]), x[1])]},
            "Y": {"projections": [proj(med(y[0]), y[1])]},
        }},
        "objects": {
            "dataPoint": [{"properties": {"fill": cor(cor_pontos)}}],
            "legend": [{"properties": {"show": lit(False)}}],
            "categoryAxis": [{"properties": {"show": lit(True), "showAxisTitle": lit(True)}}],
            "valueAxis": [{"properties": {"show": lit(True), "showAxisTitle": lit(True)}}],
        },
        "visualContainerObjects": container(titulo, subtitulo),
        "drillFilterOtherVisuals": True,
    }


def tabela(tipo, linhas, medidas, titulo, subtitulo=None, ordenar=None, desc=True, sinal=()):
    """tipo = tableEx (tabela) ou pivotTable (matriz). sinal = medidas com cor por sinal."""
    if tipo == "pivotTable":
        qs = {"Rows": {"projections": [proj(c, n) for c, n in linhas]},
              "Values": {"projections": [proj(med(m), n) for m, n in medidas]}}
    else:
        qs = {"Values": {"projections": [proj(c, n) for c, n in linhas] + [proj(med(m), n) for m, n in medidas]}}
    q = {"queryState": qs}
    if ordenar is not None:
        q["sortDefinition"] = {"sort": [{"field": ordenar, "direction": "Descending" if desc else "Ascending"}],
                               "isDefaultSort": False}
    valores = []
    for m in sinal:
        valores.append({"properties": {"fontColor": cor_por_sinal(med(m))},
                        "selector": {**TODOS, "metadata": f"_Medidas.{m}"}})
    objs = {}
    if valores:
        objs["values"] = valores
    return {
        "visualType": tipo,
        "query": q,
        "objects": objs,
        "visualContainerObjects": container(titulo, subtitulo),
        "drillFilterOtherVisuals": True,
    }


def cores_series(pares):
    """pares = [(medida, cor)] para fixar a cor de cada série."""
    return [{"properties": {"fill": cor(c)}, "selector": {"metadata": f"_Medidas.{m}"}} for m, c in pares]


def cores_valores(coluna, pares):
    """pares = [(valor da coluna da legenda, cor)] para fixar a cor de cada série vinda de uma coluna."""
    return [{"properties": {"fill": cor(c)},
             "selector": {"data": [{"scopeId": {"Comparison": {
                 "ComparisonKind": 0, "Left": coluna, "Right": {"Literal": {"Value": f"'{v}'"}}}}}]}}
            for v, c in pares]


def eixo_rotulos_largos(pct=45):
    """Deixa o eixo de categorias de um gráfico de barras usar até pct% da largura (nomes inteiros)."""
    return {"categoryAxis": [{"properties": {"show": lit(True), "maxMarginFactor": lit(pct)}}]}


# ---------------------------------------------------------------- páginas
def pagina1():
    p = Pagina("p1_visao_executiva", "1. Visão executiva",
               "A safra está dentro do orçado?",
               "Custo realizado x orçado nos meses fechados. Escolha a safra no canto direito; a página abre na última safra fechada.")
    cabecalho(p)
    wc = (W - 2 * M - 3 * GAP) / 4
    y = 86
    cards = [
        ("Realizado (meses fechados)", "Realizado", 1000000, 2, False),
        ("Orçado (meses fechados)", "Orçado", 1000000, 2, False),
        ("Desvio R$", "Desvio R$", 1000000, 2, True),
        ("Desvio %", "Desvio %", None, None, True),
    ]
    for i, (m, n, u, c, s) in enumerate(cards):
        p.add(f"card_{i + 1}", M + i * (wc + GAP), y, wc, 92, card(m, n, u, c, s))
    y2 = y + 92 + GAP
    h2 = H - 40 - y2
    p.add("acumulado", M, y2, 700, h2, grafico(
        "lineChart", col("dCalendario", "NomeMes"),
        [("Realizado acumulado safra", "Realizado acumulado"),
         ("Orçado acumulado safra", "Orçado acumulado"),
         ("Realizado acumulado safra anterior", "Realizado da safra anterior")],
        "Custo acumulado na safra (set-ago), em R$ milhões",
        "Na safra em andamento, o realizado para no último mês fechado e o orçado segue até agosto.",
        ordenar=col("dCalendario", "NomeMes"), desc=False, unidades=1000000,
        objetos={"dataPoint": cores_series([("Realizado acumulado safra", VERDE_MEDIO),
                                            ("Orçado acumulado safra", OURO_GRAFICO),
                                            ("Realizado acumulado safra anterior", CINZA)]),
                 "lineStyles": [{"properties": {"strokeWidth": num(3)}}]}))
    p.add("desvio_grupo", M + 700 + GAP, y2, W - 2 * M - 700 - GAP, h2, grafico(
        "waterfallChart", col("dConta", "grupo"), [("Desvio R$", "Desvio R$")],
        "De onde vem o desvio (por grupo de contas)",
        "Vermelho: acima do orçado. Verde: abaixo. A última barra é o desvio total.",
        ordenar=med("Desvio R$"), legenda=False, rotulos=True, unidades=1000000, casas=2,
        objetos={"sentimentColors": [{"properties": {"increaseFill": cor(NEGATIVO), "decreaseFill": cor(POSITIVO),
                                                     "totalFill": cor(VERDE_ESCURO)}}]}))
    return p


def pagina2():
    p = Pagina("p2_contas_cc", "2. Contas e centros de custo",
               "Quais contas e centros de custo explicam o desvio?",
               "Abra os grupos de contas (+) para ver subgrupo e conta. Meses fechados. Vermelho: acima do orçado.")
    cabecalho(p)
    y = 86
    hh = H - 40 - y
    wm = 700
    hm = 176
    p.add("matriz_contas", M, y, wm, hm, tabela(
        "pivotTable",
        [(col("dConta", "grupo"), "Grupo"), (col("dConta", "subgrupo"), "Subgrupo"), (col("dConta", "descricao"), "Conta")],
        [("Realizado (meses fechados)", "Realizado"), ("Orçado (meses fechados)", "Orçado"),
         ("Desvio R$", "Desvio R$"), ("Desvio %", "Desvio %")],
        "Plano de contas: realizado x orçado", sinal=("Desvio R$", "Desvio %")))
    objs_sub = {"dataPoint": [{"properties": {"fill": cor_por_sinal(med("Desvio R$"))}, "selector": TODOS}]}
    objs_sub.update(eixo_rotulos_largos(40))
    p.add("desvio_subgrupo", M, y + hm + GAP, wm, hh - hm - GAP, grafico(
        "clusteredBarChart", col("dConta", "subgrupo"), [("Desvio R$", "Desvio R$")],
        "Desvio por subgrupo de contas, em R$ mil",
        "Vermelho: gastou acima do orçado. Verde: abaixo.",
        ordenar=med("Desvio R$"), legenda=False, rotulos=True, unidades=1000, casas=0, objetos=objs_sub))
    xr = M + wm + GAP
    wr = W - M - xr
    p.add("card_sem_cadastro", xr, y, wr, 96,
          card("Realizado (meses fechados)", "Lançado em centro de custo SEM CADASTRO", 1000, 1,
               subtitulo=None),
          filtros=[filtro_in("fSemCadastro", "dCentroCusto", "cod_cc", ["SEM CADASTRO"], "c")])
    p.add("desvio_cc", xr, y + 96 + GAP, wr, hh - 96 - GAP, grafico(
        "clusteredBarChart", col("dCentroCusto", "descricao"), [("Desvio R$", "Desvio R$")],
        "Desvio por centro de custo, em R$ mil",
        "SEM CADASTRO não tem orçado: todo o valor é desvio até alguém reclassificar.",
        ordenar=med("Desvio R$"), legenda=False, rotulos=True, unidades=1000, casas=0,
        objetos={"dataPoint": [{"properties": {"fill": cor_por_sinal(med("Desvio R$"))}, "selector": TODOS}],
                 **eixo_rotulos_largos(50)}))
    return p


def pagina3():
    p = Pagina("p3_custo_ha", "3. Custo por hectare",
               "Quanto custa cada hectare, por cultura, fazenda e talhão?",
               "R$/ha com rateio de frota e administração pela área. Safra inteira. Em 2026/27 a área do milho ainda é planejada.")
    cabecalho(p)
    y = 86
    h1 = 270
    w3 = (W - 2 * M - 2 * GAP) / 3
    p.add("ha_cultura", M, y, w3, h1, grafico(
        "clusteredColumnChart", col("dCultura", "descricao"),
        [("Realizado com rateio por ha", "Realizado"), ("Orçado com rateio por ha", "Orçado")],
        "R$/ha com rateio: realizado x orçado", ordenar=col("dCultura", "descricao"), desc=False,
        rotulos=True, unidades=1, casas=0,
        objetos={"dataPoint": cores_series([("Realizado com rateio por ha", VERDE_MEDIO),
                                            ("Orçado com rateio por ha", OURO_GRAFICO)])}))
    p.add("ha_fazenda", M + w3 + GAP, y, w3, h1, grafico(
        "clusteredBarChart", col("dFazenda", "fazenda"),
        [("Realizado com rateio por ha", "R$/ha com rateio")],
        "R$/ha realizado com rateio, por fazenda", serie=col("dCultura", "descricao"),
        ordenar=col("dFazenda", "fazenda"), desc=False, rotulos=True, unidades=1, casas=0,
        objetos={"legend": [{"properties": {"show": lit(True), "showTitle": lit(False)}}],
                 "dataPoint": cores_valores(col("dCultura", "descricao"),
                                            [("Soja", VERDE_MEDIO), ("Milho 2a safra", CINZA)]),
                 **eixo_rotulos_largos(40)}))
    p.add("tabela_cultura", M + 2 * (w3 + GAP), y, w3, h1, tabela(
        "tableEx", [(col("dCultura", "descricao"), "Cultura")],
        [("Área plantada (ha)", "Área"), ("Produtividade realizada (sc/ha)", "sc/ha"),
         ("Custo total por saca (com rateio)", "R$/saca")],
        "Produtividade e custo por saca", ordenar=col("dCultura", "descricao"), desc=False))
    y2 = y + h1 + GAP
    h2 = H - 40 - y2
    wt = 640
    p.add("tabela_talhao", M, y2, wt, h2, tabela(
        "tableEx",
        [(col("dFazenda", "fazenda"), "Fazenda"), (col("dTalhao", "cod_talhao"), "Talhão"),
         (col("dCultura", "descricao"), "Cultura")],
        [("Área plantada (ha)", "Área"), ("Insumos por ha", "Insumos R$/ha"),
         ("Diesel por ha", "Diesel l/ha"), ("Produtividade realizada (sc/ha)", "sc/ha")],
        "Por talhão (insumos e diesel apontados)",
        "O ERP não lança custo por talhão: insumos vêm da movimentação de estoque e diesel dos apontamentos.",
        ordenar=med("Insumos por ha")))
    p.add("soja_insumo_x_produtividade", M + wt + GAP, y2, W - 2 * M - wt - GAP, h2, dispersao(
        col("dTalhao", "cod_talhao"), ("Insumos por ha", "Insumos (R$/ha)"),
        ("Produtividade realizada (sc/ha)", "Produtividade (sc/ha)"),
        "Soja: mais insumo por hectare rendeu mais sacas?",
        "Um ponto por talhão. Safra 2026/27 ainda sem colheita."),
          filtros=[filtro_in("fSoja", "dCultura", "descricao", ["Soja"], "c")])
    return p


def pagina4():
    p = Pagina("p4_preco_quantidade", "4. Preço x quantidade",
               "O desvio dos insumos veio do preço ou da dose?",
               "Efeito preço = (preço pago − preço orçado) × quantidade. Efeito quantidade = preço orçado × (qtd comprada − qtd orçada). Meses fechados.")
    cabecalho(p)
    wc = (W - 2 * M - 3 * GAP) / 4
    y = 86
    cards = [
        ("Orçado de insumos R$", "Orçado de insumos", False),
        ("Insumos comprados R$", "Insumos comprados", False),
        ("Efeito preço insumos R$", "Efeito preço", True),
        ("Efeito quantidade insumos R$", "Efeito quantidade", True),
    ]
    for i, (m, n, s) in enumerate(cards):
        p.add(f"card_{i + 1}", M + i * (wc + GAP), y, wc, 92, card(m, n, 1000000, 2, s))
    y2 = y + 92 + GAP
    h2 = H - 40 - y2
    wg = 560
    p.add("efeitos_categoria", M, y2, wg, h2, grafico(
        "clusteredBarChart", col("dInsumo", "categoria"),
        [("Efeito preço insumos R$", "Efeito preço"), ("Efeito quantidade insumos R$", "Efeito quantidade")],
        "Efeito preço e efeito quantidade por categoria, em R$ mil",
        "Barra para a direita: aumentou o custo. Para a esquerda: reduziu.",
        ordenar=med("Efeito quantidade insumos R$"), rotulos=True, unidades=1000, casas=0,
        objetos={"dataPoint": cores_series([("Efeito preço insumos R$", OURO_GRAFICO),
                                            ("Efeito quantidade insumos R$", APOIO)])}))
    p.add("tabela_insumo", M + wg + GAP, y2, W - 2 * M - wg - GAP, h2, tabela(
        "tableEx", [(col("dInsumo", "descricao"), "Insumo")],
        [("Insumos comprados R$", "Comprado"), ("Efeito preço insumos R$", "Efeito preço"),
         ("Efeito quantidade insumos R$", "Efeito quantidade")],
        "Por insumo (ordenado pelo efeito quantidade)", ordenar=med("Efeito quantidade insumos R$"),
        sinal=("Efeito preço insumos R$", "Efeito quantidade insumos R$")))
    return p


def pagina5():
    p = Pagina("p5_insumos_diesel", "5. Insumos e combustível",
               "Compramos diesel e insumos melhor que o previsto?",
               "Diesel: R$/l pago contra a bomba (média ANP do S10 em MT, dado público real) e contra o orçado. Meses fechados.")
    slicer = cabecalho(p)
    wc = (W - 2 * M - 2 * GAP) / 3
    y = 86
    cards = [
        ("Preço pago vs ANP S10 MT (R$/l)", "Diesel: pago − ANP S10 MT (R$/l)", 1, None, True),
        ("Efeito preço diesel R$", "Diesel: efeito preço vs orçado", 1000, 0, True),
        ("Efeito quantidade diesel R$", "Diesel: efeito litros vs orçado", 1000, 0, True),
    ]
    for i, (m, n, u, c, s) in enumerate(cards):
        p.add(f"card_{i + 1}", M + i * (wc + GAP), y, wc, 92, card(m, n, u, c, s))
    y2 = y + 92 + GAP
    h2 = H - 40 - y2
    w1 = 560
    hd = 250
    nome_safras = p.add("diesel_safras", M, y2, w1, hd, grafico(
        "clusteredBarChart", col("dCalendario", "AnoSafra"),
        [("Custo do diesel por litro", "Pago"), ("Preço ANP diesel S10 MT", "ANP S10 MT")],
        "R$/l pago x bomba (ANP), todas as safras",
        "Este gráfico ignora o filtro de safra.",
        ordenar=col("dCalendario", "AnoSafra"), desc=False, rotulos=True, unidades=1, casas=2,
        objetos={"dataPoint": cores_series([("Custo do diesel por litro", VERDE_MEDIO),
                                            ("Preço ANP diesel S10 MT", CINZA)])}))
    p.interacoes.append({"source": slicer, "target": nome_safras, "type": "NoFilter"})
    p.add("tabela_insumos", M, y2 + hd + GAP, w1, h2 - hd - GAP, tabela(
        "tableEx", [(col("dInsumo", "categoria"), "Categoria")],
        [("Insumos comprados R$", "Comprado"), ("Orçado de insumos R$", "Orçado"),
         ("Insumos sem lançamento no realizado R$", "Sem lançamento")],
        "Insumos por categoria",
        "Sem lançamento: compra que chegou ao ERP com valor nulo (exceção separada na F2).",
        ordenar=med("Insumos comprados R$")))
    x3 = M + w1 + GAP
    objs_ins = {"dataPoint": [{"properties": {"fill": cor_por_sinal(med("Efeito preço insumos R$"))},
                               "selector": TODOS}]}
    objs_ins.update(eixo_rotulos_largos(40))
    p.add("efeito_preco_insumo", x3, y2, W - M - x3, h2, grafico(
        "clusteredBarChart", col("dInsumo", "descricao"), [("Efeito preço insumos R$", "Efeito preço")],
        "Efeito preço por insumo, em R$ mil",
        "(Preço pago − preço orçado) × quantidade comprada. Vermelho: pagou acima do orçado.",
        ordenar=med("Efeito preço insumos R$"), legenda=False, rotulos=True, unidades=1000, casas=0,
        objetos=objs_ins))
    return p


PAGINAS = {1: pagina1, 2: pagina2, 3: pagina3, 4: pagina4, 5: pagina5}


# ---------------------------------------------------------------- gravação
def grava(caminho, obj):
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def gera_report_json():
    versao = {"visual": "2.9.0", "report": "3.3.0", "page": "2.3.1"}
    rep = {
        "$schema": S_REPORT,
        "themeCollection": {
            "baseTheme": {"name": "CY26SU05", "reportVersionAtImport": versao, "type": "SharedResources"},
            "customTheme": {"name": TEMA, "reportVersionAtImport": versao, "type": "RegisteredResources"},
        },
        "filterConfig": {"filters": [
            {**filtro_in("fSafrasDoProjeto", "dCalendario", "AnoSafra", SAFRAS), "displayName": "Safras do projeto"}]},
        "objects": {"section": [{"properties": {"verticalAlignment": lit("Top")}}]},
        "resourcePackages": [
            {"name": "SharedResources", "type": "SharedResources",
             "items": [{"name": "CY26SU05", "path": "BaseThemes/CY26SU05.json", "type": "BaseTheme"}]},
            {"name": "RegisteredResources", "type": "RegisteredResources",
             "items": [{"name": TEMA, "path": TEMA, "type": "CustomTheme"}]},
        ],
        "settings": {
            "useStylableVisualContainerHeader": True,
            "exportDataMode": "AllowSummarized",
            "defaultDrillFilterOtherVisuals": True,
            "allowChangeFilterTypes": True,
            "useEnhancedTooltips": True,
            "useDefaultAggregateDisplayName": True,
        },
    }
    grava(DEF / "report.json", rep)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--paginas", default="1,2,3,4,5")
    args = ap.parse_args()
    nums = [int(x) for x in args.paginas.split(",") if x.strip()]

    if not (REPORT / "StaticResources" / "RegisteredResources" / TEMA).exists():
        raise SystemExit(f"Tema não encontrado: {TEMA}")

    gera_report_json()
    # recria a pasta de páginas do zero (só ela)
    if PAGES.exists():
        shutil.rmtree(PAGES)
    ordem = []
    for n in nums:
        p = PAGINAS[n]()
        ordem.append(p.nome)
        pj = {"$schema": S_PAGE, "name": p.nome, "displayName": p.titulo_aba,
              "displayOption": "FitToPage", "height": H, "width": W}
        if p.interacoes:
            pj["visualInteractions"] = p.interacoes
        grava(PAGES / p.nome / "page.json", pj)
        for v in p.visuais:
            grava(PAGES / p.nome / "visuals" / v["name"] / "visual.json", v)
        print(f"{p.nome}: {len(p.visuais)} visuais")
    grava(PAGES / "pages.json", {"$schema": S_PAGES, "pageOrder": ordem, "activePageName": ordem[0]})


if __name__ == "__main__":
    main()
