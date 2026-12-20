"""Gera as páginas do relatório FazendaModelo.Report (formato PBIR) a partir de uma especificação em Python.

Uso (com o Power BI Desktop FECHADO, porque ele não relê arquivos alterados por fora):
    python scripts/relatorio/gerar_relatorio.py            # gera as 5 páginas
    python scripts/relatorio/gerar_relatorio.py --paginas 1,2

O script reescreve:
    FazendaModelo.Report/definition/report.json       (tema, filtro de safras do relatório)
    FazendaModelo.Report/definition/pages/            (pages.json e uma pasta por página)
O tema fica em FazendaModelo.Report/StaticResources/RegisteredResources/DadosNoAgro_CampoNoturno.json.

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

TEMA = "DadosNoAgro_CampoNoturno.json"
SAFRA_PADRAO = "2025/26"            # última safra fechada
SAFRAS = ["2024/25", "2025/26", "2026/27"]

# Cores: Campo Noturno (fundo escuro, alto contraste). Os nomes antigos foram mantidos.
VERDE_ESCURO = "#E8F3EC"   # texto claro
VERDE_MEDIO = "#3DDC97"    # verde destaque
APOIO = "#8FA89A"          # texto secundário
OURO_GRAFICO = "#F5B83D"   # ouro (orçado)
CINZA = "#5F7A6C"
POSITIVO = "#3DDC97"       # abaixo do orçado (economia)
NEGATIVO = "#F06449"       # acima do orçado (estouro)
FUNDO, PAINEL, BORDA = "#0B1F17", "#102B20", "#1F4A38"

V_DENEB = "deneb7E15AEF80B9E4D4F8E12924291ECE89A"
V_HTML = "htmlContent443BE3AD55E043BF878BED274D3A6865"   # HTML Content "Secure" (certificado)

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


def html_visual(medida, transparente=True):
    """HTML Content (Secure): a medida devolve o HTML. Fundo do contêiner transparente."""
    vco = {"background": [{"properties": {"show": lit(False)}}],
           "border": [{"properties": {"show": lit(False)}}],
           "title": [{"properties": {"show": lit(False)}}],
           "visualHeader": [{"properties": {"show": lit(False)}}]}
    return {"visualType": V_HTML,
            "query": {"queryState": {"content": {"projections": [proj(med(medida))]}}},
            "visualContainerObjects": vco, "drillFilterOtherVisuals": True}


def deneb(campos, spec, titulo=None, subtitulo=None):
    """Deneb (Vega-Lite). campos = [(campo, nome)]; o nome vira o campo no spec (use ASCII simples)."""
    spec = dict(spec)
    spec.setdefault("$schema", "https://vega.github.io/schema/vega-lite/v5.json")
    spec.setdefault("data", {"name": "dataset"})
    spec.setdefault("width", "container")
    spec.setdefault("height", "container")
    spec.setdefault("background", None)
    spec["config"] = {"view": {"stroke": None}, "font": "Segoe UI",
                      "axis": {"labelColor": APOIO, "titleColor": APOIO, "domainColor": BORDA, "tickColor": BORDA,
                               "gridColor": "#1A3A2D", "labelFontSize": 10, "titleFontSize": 10},
                      "legend": {"labelColor": APOIO, "titleColor": APOIO},
                      "text": {"color": VERDE_ESCURO}, **spec.get("config", {})}
    props = {"jsonSpec": lit(json.dumps(spec, ensure_ascii=False, separators=(",", ":"))),
             "jsonConfig": lit("{}"), "provider": lit("vegaLite"), "renderMode": lit("svg"),
             "enableTooltips": lit(True), "enableContextMenu": lit(True),
             "enableHighlight": lit(False), "enableSelection": lit(False)}
    return {"visualType": V_DENEB,
            "query": {"queryState": {"dataset": {"projections": [proj(c, n) for c, n in campos]}}},
            "objects": {"vega": [{"properties": props}]},
            "visualContainerObjects": container(titulo, subtitulo),
            "drillFilterOtherVisuals": True}


def sinal_cor(campo):
    return {"condition": {"test": f"datum['{campo}'] > 0", "value": NEGATIVO}, "value": POSITIVO}


def spec_barras_div(rotulo, valor, unidade=1000, fmt=",.0f"):
    """Barras divergentes: valor > 0 (acima do orçado) em vermelho. `valor` em R$; mostra em `unidade`."""
    return {"transform": [{"calculate": f"datum['{valor}'] / {unidade}", "as": "v"}],
            "encoding": {"y": {"field": rotulo, "type": "nominal", "sort": {"field": "v", "order": "descending"},
                               "axis": {"title": None, "labelLimit": 220, "domain": False, "ticks": False}}},
            "layer": [
                {"mark": {"type": "bar", "cornerRadius": 2, "height": {"band": 0.62}},
                 "encoding": {"x": {"field": "v", "type": "quantitative",
                                    "axis": {"title": None, "format": fmt, "grid": True}},
                              "color": {"condition": {"test": "datum.v > 0", "value": NEGATIVO}, "value": POSITIVO},
                              "tooltip": [{"field": rotulo}, {"field": "v", "format": fmt, "title": "R$ mil" if unidade == 1000 else "R$"}]}},
                {"mark": {"type": "text", "align": {"expr": "datum.v > 0 ? 'left' : 'right'"}, "dx": {"expr": "datum.v > 0 ? 4 : -4"},
                          "fontSize": 10, "color": VERDE_ESCURO},
                 "encoding": {"x": {"field": "v", "type": "quantitative"}, "text": {"field": "v", "format": fmt}}},
                {"mark": {"type": "rule", "color": APOIO}, "encoding": {"x": {"datum": 0}}}]}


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
    y = 86
    p.add("kpis", M, y, W - 2 * M, 112, html_visual("HTML KPI Strip (página 1)"))
    y2 = y + 112 + GAP
    h2 = H - 40 - y2
    spec_acum = {
        "transform": [],
        "encoding": {"x": {"field": "mes", "type": "ordinal",
                           "sort": {"field": "ord", "op": "min"},
                           "axis": {"title": None, "labelAngle": 0}}},
        "layer": [
            {"mark": {"type": "area", "color": VERDE_MEDIO, "opacity": 0.28, "line": {"color": VERDE_MEDIO, "strokeWidth": 3}},
             "encoding": {"y": {"field": "real", "type": "quantitative", "axis": {"title": None, "format": ",.0f", "labelExpr": "datum.value/1000000 + ' Mi'"}}}},
            {"mark": {"type": "line", "color": OURO_GRAFICO, "strokeDash": [6, 4], "strokeWidth": 2.5},
             "encoding": {"y": {"field": "orc", "type": "quantitative"}}},
            {"transform": [{"filter": "datum.real != null"},
                           {"joinaggregate": [{"op": "max", "field": "ord", "as": "mx"}]},
                           {"filter": "datum.ord == datum.mx"}],
             "mark": {"type": "point", "filled": True, "size": 160, "color": VERDE_MEDIO, "stroke": FUNDO, "strokeWidth": 2},
             "encoding": {"y": {"field": "real", "type": "quantitative"},
                          "tooltip": [{"field": "mes", "title": "Último mês fechado"},
                                      {"field": "real", "format": ",.0f", "title": "Realizado acumulado (R$)"},
                                      {"field": "orc", "format": ",.0f", "title": "Orçado acumulado (R$)"}]}}]}
    p.add("acumulado", M, y2, 700, h2, deneb(
        [(col("dCalendario", "NomeMes"), "mes"), (col("dCalendario", "MesSafra"), "ord"),
         (med("Realizado acumulado safra"), "real"), (med("Orçado acumulado safra"), "orc")],
        spec_acum,
        "Custo acumulado na safra (set-ago), em R$ milhões",
        "Verde: realizado, até o último mês fechado. Ouro tracejado: orçado, até agosto."))
    spec_wf = {
        "transform": [{"calculate": "datum.d / 1000000", "as": "v"},
                      {"window": [{"op": "row_number", "as": "rk"}], "sort": [{"field": "v", "order": "descending"}]},
                      {"window": [{"op": "sum", "field": "v", "as": "fim"}], "sort": [{"field": "rk"}],
                       "frame": [None, 0]},
                      {"calculate": "datum.fim - datum.v", "as": "ini"}],
        "encoding": {"x": {"field": "grupo", "type": "nominal", "sort": {"field": "rk", "op": "min"},
                           "axis": {"title": None, "labelAngle": -25, "labelLimit": 120}}},
        "layer": [
            {"mark": {"type": "bar", "cornerRadius": 2},
             "encoding": {"y": {"field": "ini", "type": "quantitative", "axis": {"title": "R$ milhões", "format": ".1f"}},
                          "y2": {"field": "fim"},
                          "color": {"condition": {"test": "datum.v > 0", "value": NEGATIVO}, "value": POSITIVO},
                          "tooltip": [{"field": "grupo"}, {"field": "v", "format": "+.2f", "title": "Desvio (R$ Mi)"}]}},
            {"mark": {"type": "text", "dy": -6, "fontSize": 10, "color": VERDE_ESCURO},
             "encoding": {"y": {"field": "fim", "type": "quantitative"}, "text": {"field": "v", "format": "+.2f"}}},
            {"mark": {"type": "rule", "color": APOIO}, "encoding": {"y": {"datum": 0}}}]}
    p.add("desvio_grupo", M + 700 + GAP, y2, W - 2 * M - 700 - GAP, h2, deneb(
        [(col("dConta", "grupo"), "grupo"), (med("Desvio R$"), "d")], spec_wf,
        "De onde vem o desvio (por grupo de contas)",
        "Vermelho: acima do orçado. Verde: abaixo. Cascata em R$ milhões."))
    return p


def pagina2():
    p = Pagina("p2_contas_cc", "2. Contas e centros de custo",
               "Quais contas e centros de custo explicam o desvio?",
               "Abra os grupos de contas (+) para ver subgrupo e conta. Meses fechados. Vermelho: acima do orçado.")
    cabecalho(p)
    y = 86
    hh = H - 40 - y
    wm = 760
    hm = 280
    p.add("matriz_contas", M, y, wm, hm, tabela(
        "pivotTable",
        [(col("dConta", "grupo"), "Grupo"), (col("dConta", "subgrupo"), "Subgrupo"), (col("dConta", "descricao"), "Conta")],
        [("Realizado (meses fechados)", "Realizado"), ("Orçado (meses fechados)", "Orçado"),
         ("Desvio R$", "Desvio R$"), ("Desvio %", "Desvio %"), ("SVG Desvio % por conta", "Desvio (barra)")],
        "Plano de contas: realizado x orçado", sinal=("Desvio R$", "Desvio %")))
    p.add("desvio_subgrupo", M, y + hm + GAP, wm, hh - hm - GAP, deneb(
        [(col("dConta", "subgrupo"), "sub"), (med("Desvio R$"), "d")],
        spec_barras_div("sub", "d"),
        "Desvio por subgrupo de contas, em R$ mil",
        "Vermelho: gastou acima do orçado. Verde: abaixo."))
    xr = M + wm + GAP
    wr = W - M - xr
    p.add("alerta_sem_cadastro", xr, y, wr, 110, html_visual("HTML Alerta SEM CADASTRO (página 2)"))
    p.add("desvio_cc", xr, y + 110 + GAP, wr, hh - 110 - GAP, deneb(
        [(col("dCentroCusto", "descricao"), "cc"), (med("Desvio R$"), "d")],
        spec_barras_div("cc", "d"),
        "Desvio por centro de custo, em R$ mil",
        "SEM CADASTRO não tem orçado: todo o valor é desvio até alguém reclassificar."))
    return p


def pagina3():
    p = Pagina("p3_custo_ha", "3. Custo por hectare",
               "Quanto custa cada hectare, por cultura, fazenda e talhão?",
               "R$/ha com rateio de frota e administração pela área. Safra inteira. Em 2026/27 a área do milho ainda é planejada.")
    cabecalho(p)
    y = 86
    p.add("pilulas", M, y, W - 2 * M - 220, 120, html_visual("HTML Pílulas produtividade (página 3)"))
    y1 = y + 120 + 4
    h1 = 200
    w3 = (W - 2 * M - 2 * GAP) / 3
    p.add("ha_cultura", M, y1, w3, h1, grafico(
        "clusteredColumnChart", col("dCultura", "descricao"),
        [("Realizado com rateio por ha", "Realizado"), ("Orçado com rateio por ha", "Orçado")],
        "R$/ha com rateio: realizado x orçado", ordenar=col("dCultura", "descricao"), desc=False,
        rotulos=True, unidades=1, casas=0,
        objetos={"dataPoint": cores_series([("Realizado com rateio por ha", VERDE_MEDIO),
                                            ("Orçado com rateio por ha", OURO_GRAFICO)])}))
    spec_bullet = {
        "transform": [{"calculate": "datum.faz + ' · ' + datum.cult", "as": "lab"}],
        "encoding": {"y": {"field": "lab", "type": "nominal", "sort": {"field": "lab"},
                           "axis": {"title": None, "labelLimit": 170, "domain": False, "ticks": False}}},
        "layer": [
            {"mark": {"type": "bar", "color": "#1F4A38", "height": {"band": 0.7}},
             "encoding": {"x": {"field": "orc", "type": "quantitative", "axis": {"title": "R$/ha", "format": ",.0f"}}}},
            {"mark": {"type": "bar", "color": VERDE_MEDIO, "height": {"band": 0.28}},
             "encoding": {"x": {"field": "real", "type": "quantitative"},
                          "tooltip": [{"field": "lab", "title": "Fazenda · cultura"},
                                      {"field": "real", "format": ",.0f", "title": "Realizado (R$/ha)"},
                                      {"field": "orc", "format": ",.0f", "title": "Orçado (R$/ha)"}]}},
            {"mark": {"type": "tick", "color": OURO_GRAFICO, "thickness": 3, "height": {"band": 0.78}},
             "encoding": {"x": {"field": "orc", "type": "quantitative"}}}]}
    p.add("ha_fazenda", M + w3 + GAP, y1, w3, h1, deneb(
        [(col("dFazenda", "fazenda"), "faz"), (col("dCultura", "descricao"), "cult"),
         (med("Realizado com rateio por ha"), "real"), (med("Orçado com rateio por ha"), "orc")],
        spec_bullet, "R$/ha com rateio por fazenda e cultura",
        "Barra verde: realizado. Fundo: orçado. Marca ouro: meta do orçado."))
    p.add("tabela_cultura", M + 2 * (w3 + GAP), y1, w3, h1, tabela(
        "tableEx", [(col("dCultura", "descricao"), "Cultura")],
        [("Área plantada (ha)", "Área"), ("Produtividade realizada (sc/ha)", "sc/ha"),
         ("Custo total por saca (com rateio)", "R$/saca")],
        "Produtividade e custo por saca", ordenar=col("dCultura", "descricao"), desc=False))
    y2 = y1 + h1 + GAP
    h2 = H - 40 - y2
    wt = 640
    p.add("tabela_talhao", M, y2, wt, h2, tabela(
        "tableEx",
        [(col("dFazenda", "fazenda"), "Fazenda"), (col("dTalhao", "cod_talhao"), "Talhão"),
         (col("dCultura", "descricao"), "Cultura")],
        [("Área plantada (ha)", "Área"), ("Insumos por ha", "Insumos R$/ha"),
         ("SVG Insumos por ha (barra)", "Insumos (barra)"),
         ("Diesel por ha", "Diesel l/ha"), ("SVG Diesel por ha (barra)", "Diesel (barra)"),
         ("Produtividade realizada (sc/ha)", "sc/ha")],
        "Por talhão (insumos e diesel apontados)",
        "O ERP não lança custo por talhão: insumos vêm da movimentação de estoque e diesel dos apontamentos.",
        ordenar=med("Insumos por ha")))
    spec_sc = {
        "transform": [{"joinaggregate": [{"op": "mean", "field": "ins", "as": "mx"},
                                         {"op": "mean", "field": "prod", "as": "my"}]}],
        "layer": [
            {"mark": {"type": "rule", "color": BORDA, "strokeDash": [4, 4]},
             "encoding": {"x": {"field": "mx", "type": "quantitative"}}},
            {"mark": {"type": "rule", "color": BORDA, "strokeDash": [4, 4]},
             "encoding": {"y": {"field": "my", "type": "quantitative"}}},
            {"params": [{"name": "pincel", "select": {"type": "interval"}}],
             "mark": {"type": "point", "filled": True, "size": 70},
             "encoding": {
                 "x": {"field": "ins", "type": "quantitative", "scale": {"zero": False},
                       "axis": {"title": "Insumos (R$/ha)", "format": ",.0f"}},
                 "y": {"field": "prod", "type": "quantitative", "scale": {"zero": False},
                       "axis": {"title": "Produtividade (sc/ha)", "format": ".0f"}},
                 "color": {"condition": [
                     {"test": "datum.ins >= datum.mx && datum.prod >= datum.my", "value": VERDE_MEDIO},
                     {"test": "datum.ins >= datum.mx && datum.prod < datum.my", "value": NEGATIVO}],
                     "value": OURO_GRAFICO},
                 "opacity": {"condition": {"param": "pincel", "value": 0.95}, "value": 0.45},
                 "tooltip": [{"field": "tal", "title": "Talhão"},
                             {"field": "ins", "format": ",.0f", "title": "Insumos (R$/ha)"},
                             {"field": "prod", "format": ".1f", "title": "sc/ha"}]}}]}
    p.add("soja_insumo_x_produtividade", M + wt + GAP, y2, W - 2 * M - wt - GAP, h2, deneb(
        [(col("dTalhao", "cod_talhao"), "tal"), (med("Insumos por ha"), "ins"),
         (med("Produtividade realizada (sc/ha)"), "prod")],
        spec_sc, "Soja: mais insumo por hectare rendeu mais sacas?",
        "Um ponto por talhão. Verde: gasta acima da média e rende acima. Vermelho: gasta acima e rende abaixo."),
          filtros=[filtro_in("fSoja", "dCultura", "descricao", ["Soja"], "c")])
    return p


def pagina4():
    p = Pagina("p4_preco_quantidade", "4. Preço x quantidade",
               "O desvio dos insumos veio do preço ou da dose?",
               "Efeito preço = (preço pago − preço orçado) × quantidade. Efeito quantidade = preço orçado × (qtd comprada − qtd orçada). Meses fechados.")
    cabecalho(p)
    y = 86
    p.add("decomposicao", M, y, W - 2 * M, 176, html_visual("HTML Decomposição preço x dose (página 4)"))
    y2 = y + 176 + 8
    h2 = H - 40 - y2
    wg = 480
    spec_db = {
        "transform": [{"calculate": "datum.ep / 1000", "as": "Preço"}, {"calculate": "datum.eq / 1000", "as": "Dose"},
                      {"calculate": "min(datum['Preço'], datum['Dose'])", "as": "lo"},
                      {"calculate": "max(datum['Preço'], datum['Dose'])", "as": "hi"},
                      {"fold": ["Preço", "Dose"], "as": ["efeito", "val"]}],
        "encoding": {"y": {"field": "cat", "type": "nominal", "sort": {"field": "hi", "op": "max", "order": "descending"},
                           "axis": {"title": None, "domain": False, "ticks": False, "labelLimit": 150}}},
        "layer": [
            {"mark": {"type": "rule", "color": BORDA, "strokeWidth": 3},
             "encoding": {"x": {"field": "lo", "type": "quantitative", "axis": {"title": "R$ mil (direita: aumentou o custo)", "format": ",.0f"}},
                          "x2": {"field": "hi"}}},
            {"mark": {"type": "point", "filled": True, "size": 150, "opacity": 1},
             "encoding": {"x": {"field": "val", "type": "quantitative"},
                          "color": {"field": "efeito", "type": "nominal",
                                    "scale": {"domain": ["Preço", "Dose"], "range": [OURO_GRAFICO, VERDE_MEDIO]},
                                    "legend": {"orient": "top", "title": None}},
                          "tooltip": [{"field": "cat", "title": "Categoria"}, {"field": "efeito"},
                                      {"field": "val", "format": ",.0f", "title": "R$ mil"}]}},
            {"mark": {"type": "rule", "color": APOIO}, "encoding": {"x": {"datum": 0}}}]}
    p.add("efeitos_categoria", M, y2, wg, h2, deneb(
        [(col("dInsumo", "categoria"), "cat"), (med("Efeito preço insumos R$"), "ep"),
         (med("Efeito quantidade insumos R$"), "eq")], spec_db,
        "Efeito preço (ouro) e efeito dose (verde) por categoria, em R$ mil",
        "Quanto mais longe um ponto do zero, mais pesou. Direita: aumentou o custo. Esquerda: reduziu."))
    p.add("tabela_insumo", M + wg + GAP, y2, W - 2 * M - wg - GAP, h2, tabela(
        "tableEx", [(col("dInsumo", "descricao"), "Insumo")],
        [("Insumos comprados R$", "Comprado"), ("Efeito preço insumos R$", "Efeito preço"),
         ("Efeito quantidade insumos R$", "Efeito quantidade"), ("SVG Preço x dose (pílula)", "Preço x dose")],
        "Por insumo (ordenado pelo efeito quantidade)", ordenar=med("Efeito quantidade insumos R$"),
        sinal=("Efeito preço insumos R$", "Efeito quantidade insumos R$")))
    return p


def pagina5():
    p = Pagina("p5_insumos_diesel", "5. Insumos e combustível",
               "Compramos diesel e insumos melhor que o previsto?",
               "Diesel: R$/l pago contra a bomba (média ANP do S10 em MT, dado público real) e contra o orçado. Meses fechados.")
    slicer = cabecalho(p)
    y = 86
    p.add("painel_diesel", M, y, W - 2 * M - 220, 132, html_visual("HTML Painel diesel (página 5)"))
    y2 = y + 132 + GAP
    h2 = H - 40 - y2
    w1 = 560
    hd = 210
    spec_dz = {
        "transform": [{"fold": ["pago", "anp"], "as": ["serie", "preco"]},
                      {"calculate": "datum.serie == 'pago' ? 'Pago' : 'ANP S10 MT'", "as": "nome"}],
        "encoding": {"x": {"field": "safra", "type": "ordinal", "axis": {"title": None, "labelAngle": 0}},
                     "y": {"field": "preco", "type": "quantitative", "scale": {"zero": False},
                           "axis": {"title": "R$/l", "format": ".2f"}},
                     "color": {"field": "nome", "type": "nominal",
                               "scale": {"domain": ["Pago", "ANP S10 MT"], "range": [VERDE_MEDIO, OURO_GRAFICO]},
                               "legend": {"orient": "top", "title": None}}},
        "layer": [
            {"mark": {"type": "line", "strokeWidth": 3, "point": {"filled": True, "size": 90}}},
            {"mark": {"type": "text", "dy": {"expr": "datum.nome == 'Pago' ? 16 : -12"}, "fontSize": 10},
             "encoding": {"text": {"field": "preco", "format": ".2f"}}}]}
    nome_safras = p.add("diesel_safras", M, y2, w1, hd, deneb(
        [(col("dCalendario", "AnoSafra"), "safra"), (med("Custo do diesel por litro"), "pago"),
         (med("Preço ANP diesel S10 MT"), "anp")], spec_dz,
        "R$/l pago x bomba (ANP), todas as safras", "Este gráfico ignora o filtro de safra."))
    p.interacoes.append({"source": slicer, "target": nome_safras, "type": "NoFilter"})
    p.add("tabela_insumos", M, y2 + hd + GAP, w1, h2 - hd - GAP, tabela(
        "tableEx", [(col("dInsumo", "categoria"), "Categoria")],
        [("Insumos comprados R$", "Comprado"), ("Orçado de insumos R$", "Orçado"),
         ("Insumos sem lançamento no realizado R$", "Sem lançamento"),
         ("SVG Alerta sem lançamento", "Alerta")],
        "Insumos por categoria",
        "Sem lançamento: compra que chegou ao ERP com valor nulo (exceção separada na F2).",
        ordenar=med("Insumos comprados R$")))
    x3 = M + w1 + GAP
    p.add("efeito_preco_insumo", x3, y2, W - M - x3, h2, deneb(
        [(col("dInsumo", "descricao"), "ins"), (med("Efeito preço insumos R$"), "d")],
        spec_barras_div("ins", "d"),
        "Efeito preço por insumo, em R$ mil",
        "(Preço pago − preço orçado) × quantidade comprada. Vermelho: pagou acima do orçado."))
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
        "publicCustomVisuals": [V_DENEB, V_HTML],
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
