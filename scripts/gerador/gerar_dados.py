# -*- coding: utf-8 -*-
"""Gerador de dados do projeto FAZENDA MODELO (empresa ficticia Agro Santa Aurora).

TODOS os dados sao ficticios, exceto o preco do diesel (ANP, publico; ver baixar_anp.py).
Semente fixa: rodar duas vezes gera arquivos identicos (byte a byte).

Saidas em data/raw/ (padrao 'export de ERP brasileiro': separador ';', decimal ',', datas dd/MM/yyyy, UTF-8):
  cadastro_fazendas / talhoes / culturas / centros_custo / atividades / insumos .csv
  plano_contas.csv, orcamento.xlsx (uma aba por safra), orcamento_premissas.csv
  lancamentos_realizados.csv (COM erros de ERP injetados), apontamentos_operacionais.csv (COM erros),
  insumos_movimentacao.csv, producao.csv
Gabaritos (para conferir a limpeza) em docs/gabarito/.

Uso:  python gerar_dados.py
"""
import re
import sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

SEED = 20261220
ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
GAB = ROOT / "docs" / "gabarito"
RAW.mkdir(parents=True, exist_ok=True)
GAB.mkdir(parents=True, exist_ok=True)

rng = np.random.default_rng(SEED)

ANOS = [2024, 2025, 2026]                 # ano de INICIO da safra (set/ano a ago/ano+1)
CORTE = date(2026, 11, 30)                # ultimo dia com realizado na safra 2026/27
MESES = [9, 10, 11, 12, 1, 2, 3, 4, 5, 6, 7, 8]
MES_PT = {1: "jan", 2: "fev", 3: "mar", 4: "abr", 5: "mai", 6: "jun",
          7: "jul", 8: "ago", 9: "set", 10: "out", 11: "nov", 12: "dez"}
CULT_NOME = {"SOJ": "Soja", "MIL": "Milho 2a safra"}


def safra_txt(ano):
    return f"{ano}/{str(ano + 1)[2:]}"


def ano_cal(ano, m):
    return ano if m >= 9 else ano + 1


def dia(ano, m, d):
    return date(ano_cal(ano, m), m, d)


def safra_de(dt):
    return dt.year if dt.month >= 9 else dt.year - 1


def pesos_janela(ano, ini, fim):
    """Fracao de uma janela (m,d)-(m,d) que cai em cada (ano_cal, mes)."""
    a, b = dia(ano, *ini), dia(ano, *fim)
    n = (b - a).days + 1
    w = {}
    for i in range(n):
        c = a + timedelta(days=i)
        w[(c.year, c.month)] = w.get((c.year, c.month), 0) + 1
    return {k: v / n for k, v in w.items()}


def ultimo_dia(y, m):
    return (date(y + (m == 12), m % 12 + 1, 1) - timedelta(days=1)).day


# ----------------------------------------------------------------------------------------------
# 1. CADASTROS
# ----------------------------------------------------------------------------------------------
FAZENDAS = [("FZ01", "Fazenda Boa Vista", "Itiquira", 5000.0, 16),
            ("FZ02", "Fazenda Tres Lagoas", "Pedra Preta", 4200.0, 14),
            ("FZ03", "Fazenda Ipe Roxo", "Sao Jose do Povo", 2800.0, 10)]
FAZ_NOME = {f[0]: f[1] for f in FAZENDAS}

talhoes = []
for cod, nome, mun, total, n in FAZENDAS:
    bruto = rng.lognormal(0, 0.45, n)
    areas = np.round(bruto / bruto.sum() * total, 1)
    areas[-1] = round(total - areas[:-1].sum(), 1)
    idx_milho = set(rng.choice(n, size=round(0.7 * n), replace=False).tolist())
    for i in range(n):
        talhoes.append(dict(
            cod_talhao=f"{cod}-T{i + 1:02d}", cod_fazenda=cod, area_ha=float(areas[i]),
            regime="Arrendada" if rng.random() < 0.35 else "Propria",
            tipo_solo=str(rng.choice(["Argiloso", "Textura media", "Arenoso"], p=[0.45, 0.40, 0.15])),
            milho=i in idx_milho,
            aereo=bool(rng.random() < 0.30),
            colheita_terc=bool(rng.random() < 0.25),
            u=float(rng.beta(2, 2)),
        ))
TAL = pd.DataFrame(talhoes)
TAL["arrendada"] = TAL["regime"] == "Arrendada"
assert abs(TAL["area_ha"].sum() - 12000.0) < 0.01

CC = []
for cod, nome, *_ in FAZENDAS:
    CC.append((f"{cod}-SOJ", f"{nome} - Soja", cod, "SOJ", "Produtivo", ""))
    CC.append((f"{cod}-MIL", f"{nome} - Milho 2a safra", cod, "MIL", "Produtivo", ""))
    CC.append((f"{cod}-FRT", f"{nome} - Frota e oficina", cod, "", "Indireto (frota)", "Area cultivada por cultura"))
CC.append(("ADM-CEN", "Administracao central", "", "", "Administrativo", "Area total das fazendas"))
CC_DF = pd.DataFrame(CC, columns=["cod_cc", "descricao", "cod_fazenda", "cod_cultura", "tipo_cc", "criterio_rateio"])
CC_VALIDOS = set(CC_DF["cod_cc"])

ATIV = [("CAL", "Calagem e gessagem", "Preparo"), ("DES", "Dessecacao pre-plantio", "Preparo"),
        ("PLA", "Plantio e adubacao de base", "Plantio"), ("COB", "Adubacao de cobertura", "Tratos"),
        ("HRB", "Pulverizacao de herbicida", "Tratos"), ("MIC", "Pulverizacao foliar (micronutrientes)", "Tratos"),
        ("FUN", "Pulverizacao de fungicida", "Tratos"), ("INS", "Pulverizacao de inseticida", "Tratos"),
        ("COL", "Colheita", "Colheita")]
ATIV_DF = pd.DataFrame(ATIV, columns=["cod_atividade", "descricao", "grupo"])

# plano de contas: (cod, descricao, pai, grupo, tipo_custo, rateio)
G = {"1": "Tecnicas", "2": "Operacionais", "3": "Administrativas"}
CONTAS_SINT = [
    ("1", "Custos tecnicos (insumos agronomicos)", ""), ("2", "Custos operacionais", ""),
    ("3", "Despesas administrativas", ""),
    ("1.01", "Sementes e tratamentos", "1"), ("1.02", "Fertilizantes e corretivos", "1"),
    ("1.03", "Defensivos agricolas", "1"), ("1.04", "Assistencia tecnica", "1"),
    ("1.99", "Contas legadas (tecnicas)", "1"),
    ("2.01", "Combustiveis e lubrificantes", "2"), ("2.02", "Maquinas e implementos", "2"),
    ("2.03", "Mao de obra operacional", "2"), ("2.04", "Servicos terceirizados", "2"),
    ("2.05", "Arrendamentos", "2"), ("2.99", "Contas legadas (operacionais)", "2"),
    ("3.01", "Pessoal administrativo", "3"), ("3.02", "Servicos e utilidades", "3"),
    ("3.03", "Impostos e taxas", "3"), ("3.99", "Contas legadas (administrativas)", "3"),
]
CONTAS_ANAL = [
    ("1.01.001", "Sementes de soja", "1.01", "Direto"), ("1.01.002", "Sementes de milho", "1.01", "Direto"),
    ("1.01.003", "Tratamento de sementes e inoculantes", "1.01", "Direto"),
    ("1.02.001", "Fertilizantes fosfatados", "1.02", "Direto"), ("1.02.002", "Fertilizantes potassicos", "1.02", "Direto"),
    ("1.02.003", "Fertilizantes nitrogenados", "1.02", "Direto"), ("1.02.004", "Calcario e gesso", "1.02", "Direto"),
    ("1.02.005", "Micronutrientes e foliares", "1.02", "Direto"),
    ("1.03.001", "Herbicidas", "1.03", "Direto"), ("1.03.002", "Fungicidas", "1.03", "Direto"),
    ("1.03.003", "Inseticidas", "1.03", "Direto"), ("1.03.004", "Adjuvantes e oleos", "1.03", "Direto"),
    ("1.04.001", "Consultoria agronomica", "1.04", "Direto"), ("1.04.002", "Analises de solo e foliares", "1.04", "Direto"),
    ("2.01.001", "Diesel S10", "2.01", "Direto"), ("2.01.002", "Lubrificantes e graxas", "2.01", "Indireto (rateio)"),
    ("2.02.001", "Pecas e componentes", "2.02", "Indireto (rateio)"), ("2.02.002", "Pneus e esteiras", "2.02", "Indireto (rateio)"),
    ("2.02.003", "Oficina terceirizada", "2.02", "Indireto (rateio)"),
    ("2.03.001", "Salarios de operadores", "2.03", "Indireto (rateio)"),
    ("2.03.002", "Safristas e diaristas", "2.03", "Direto"), ("2.03.003", "Alimentacao e alojamento", "2.03", "Direto"),
    ("2.04.001", "Aplicacao aerea", "2.04", "Direto"), ("2.04.002", "Colheita terceirizada", "2.04", "Direto"),
    ("2.04.003", "Frete e transporte", "2.04", "Direto"), ("2.04.004", "Secagem e armazenagem", "2.04", "Direto"),
    ("2.05.001", "Arrendamento de terras", "2.05", "Direto"),
    ("3.01.001", "Salarios administrativos", "3.01", "Administrativo"), ("3.01.002", "Beneficios", "3.01", "Administrativo"),
    ("3.02.001", "Contabilidade e juridico", "3.02", "Administrativo"), ("3.02.002", "TI e software", "3.02", "Administrativo"),
    ("3.02.003", "Comunicacao", "3.02", "Administrativo"), ("3.02.004", "Energia eletrica", "3.02", "Administrativo"),
    ("3.02.005", "Seguros", "3.02", "Administrativo"), ("3.02.006", "Viagens e hospedagem", "3.02", "Administrativo"),
    ("3.03.001", "ITR e IPTU", "3.03", "Administrativo"), ("3.03.002", "Taxas e licencas", "3.03", "Administrativo"),
]
LEGADAS = [("1.99.001", "Defensivos - conta antiga (desativada)", "1.99"),
           ("2.99.001", "Manutencao geral - conta antiga (desativada)", "2.99"),
           ("3.99.001", "Despesas diversas - conta antiga (desativada)", "3.99")]
pc = []
for c, dsc, pai in CONTAS_SINT:
    pc.append(dict(cod_conta=c, descricao=dsc, cod_conta_pai=pai, nivel=c.count(".") + 1, grupo=G[c[0]],
                   tipo_conta="Sintetica", ativo="S", data_inativacao="", tipo_custo="", criterio_rateio=""))
for c, dsc, pai, tc in CONTAS_ANAL:
    rateio = "Area cultivada por cultura" if tc == "Indireto (rateio)" else ("Area total das fazendas" if tc == "Administrativo" else "")
    pc.append(dict(cod_conta=c, descricao=dsc, cod_conta_pai=pai, nivel=3, grupo=G[c[0]], tipo_conta="Analitica",
                   ativo="S", data_inativacao="", tipo_custo=tc, criterio_rateio=rateio))
for c, dsc, pai in LEGADAS:
    pc.append(dict(cod_conta=c, descricao=dsc, cod_conta_pai=pai, nivel=3, grupo=G[c[0]], tipo_conta="Analitica",
                   ativo="N", data_inativacao="31/12/2023", tipo_custo="", criterio_rateio=""))
PC_DF = pd.DataFrame(pc)
CONTA_DESC = {r.cod_conta: r.descricao for r in PC_DF.itertuples()}
CONTAS_ATIVAS = set(PC_DF.loc[PC_DF.ativo == "S", "cod_conta"])
LEGADA_DO_GRUPO = {"1": "1.99.001", "2": "2.99.001", "3": "3.99.001"}

# insumos: cod -> (descricao, categoria, unidade, conta, preco base 2024/25 em R$/unid)
INSUMOS = {
    "INS001": ("Semente de soja", "Sementes", "kg", "1.01.001", 6.80),
    "INS002": ("Semente de milho hibrido (saco 60 mil sementes)", "Sementes", "saco", "1.01.002", 510.00),
    "INS003": ("Tratamento de sementes e inoculante - soja", "Sementes", "dose", "1.01.003", 82.00),
    "INS004": ("Tratamento de sementes - milho", "Sementes", "dose", "1.01.003", 58.00),
    "INS010": ("Fosfatado MAP", "Fertilizantes", "kg", "1.02.001", 3.85),
    "INS011": ("Cloreto de potassio (KCl)", "Fertilizantes", "kg", "1.02.002", 2.95),
    "INS012": ("Ureia", "Fertilizantes", "kg", "1.02.003", 3.35),
    "INS013": ("Calcario dolomitico", "Corretivos", "t", "1.02.004", 145.00),
    "INS014": ("Micronutrientes e foliar", "Fertilizantes", "l", "1.02.005", 38.00),
    "INS020": ("Herbicida glifosato", "Defensivos", "l", "1.03.001", 24.00),
    "INS021": ("Herbicida pos-emergente (soja)", "Defensivos", "l", "1.03.001", 62.00),
    "INS022": ("Herbicida de manejo (2,4-D)", "Defensivos", "l", "1.03.001", 28.00),
    "INS023": ("Herbicida atrazina (milho)", "Defensivos", "l", "1.03.001", 26.00),
    "INS030": ("Fungicida carboxamida + triazol", "Defensivos", "l", "1.03.002", 285.00),
    "INS031": ("Fungicida multissitio", "Defensivos", "l", "1.03.002", 58.00),
    "INS040": ("Inseticida / acaricida", "Defensivos", "l", "1.03.003", 190.00),
    "INS041": ("Inseticida biologico", "Defensivos", "l", "1.03.003", 75.00),
    "INS050": ("Adjuvante / oleo mineral", "Defensivos", "l", "1.03.004", 14.00),
}
INS_DF = pd.DataFrame([dict(cod_insumo=k, descricao=v[0], categoria=v[1], unidade=v[2], cod_conta=v[3])
                       for k, v in INSUMOS.items()])

# operacoes: janela planejada (m,d)-(m,d); itens = (insumo, dose/ha); l_ha = diesel em litros/ha;
# min_pos = dias minimos apos o plantio; aereo = pode ser feita por aviao
PASSES = {
    "SOJ": [
        dict(cod="CAL", janela=((9, 1), (9, 25)), itens=[("INS013", 0.6)], l_ha=4.0, h_ha=0.10),
        dict(cod="DES", janela=((9, 8), (9, 30)), itens=[("INS020", 3.0), ("INS022", 0.8), ("INS050", 0.5)], l_ha=1.5, h_ha=0.04),
        dict(cod="PLA", janela=((9, 28), (11, 10)), itens=[("INS001", 60), ("INS003", 1), ("INS010", 330), ("INS011", 150)], l_ha=14.0, h_ha=0.42),
        dict(cod="HRB", janela=((11, 1), (11, 30)), itens=[("INS020", 2.5), ("INS021", 0.35), ("INS050", 0.5)], l_ha=1.5, h_ha=0.04, min_pos=18),
        dict(cod="MIC", janela=((12, 1), (12, 20)), itens=[("INS014", 2.0), ("INS050", 0.3)], l_ha=1.2, h_ha=0.04, min_pos=35),
        dict(cod="FUN", janela=((12, 5), (12, 28)), itens=[("INS030", 0.45), ("INS031", 1.2), ("INS050", 0.5)], l_ha=1.3, h_ha=0.04, min_pos=40),
        dict(cod="INS", janela=((12, 10), (12, 31)), itens=[("INS040", 0.40), ("INS050", 0.5)], l_ha=1.3, h_ha=0.04, min_pos=45),
        dict(cod="FUN", janela=((1, 5), (1, 28)), itens=[("INS030", 0.55), ("INS031", 1.2), ("INS050", 0.5)], l_ha=1.3, h_ha=0.04, aereo=True, min_pos=65),
        dict(cod="INS", janela=((1, 15), (2, 5)), itens=[("INS040", 0.40), ("INS041", 0.6), ("INS050", 0.5)], l_ha=1.3, h_ha=0.04, aereo=True, min_pos=80),
        dict(cod="FUN", janela=((2, 1), (2, 20)), itens=[("INS030", 0.45), ("INS031", 1.2), ("INS050", 0.5)], l_ha=1.3, h_ha=0.04, aereo=True, min_pos=95),
        dict(cod="COL", janela=((1, 12), (3, 5)), itens=[], l_ha=20.0, h_ha=0.30, min_pos=108),
    ],
    "MIL": [
        dict(cod="PLA", janela=((1, 25), (3, 12)), itens=[("INS002", 1.0), ("INS004", 1), ("INS010", 140), ("INS011", 80)], l_ha=11.0, h_ha=0.34),
        dict(cod="HRB", janela=((2, 5), (3, 25)), itens=[("INS023", 3.0), ("INS022", 0.5), ("INS050", 0.5)], l_ha=1.5, h_ha=0.04, min_pos=12),
        dict(cod="INS", janela=((2, 10), (3, 10)), itens=[("INS040", 0.30), ("INS050", 0.5)], l_ha=1.3, h_ha=0.04, min_pos=18),
        dict(cod="COB", janela=((2, 20), (4, 5)), itens=[("INS012", 200)], l_ha=5.0, h_ha=0.12, min_pos=25),
        dict(cod="INS", janela=((3, 15), (4, 10)), itens=[("INS040", 0.30), ("INS041", 0.5), ("INS050", 0.5)], l_ha=1.3, h_ha=0.04, aereo=True, min_pos=45),
        dict(cod="FUN", janela=((3, 20), (4, 15)), itens=[("INS030", 0.40), ("INS031", 1.0), ("INS050", 0.5)], l_ha=1.3, h_ha=0.04, aereo=True, min_pos=50),
        dict(cod="FUN", janela=((4, 10), (5, 5)), itens=[("INS030", 0.40), ("INS031", 1.0), ("INS050", 0.5)], l_ha=1.3, h_ha=0.04, aereo=True, min_pos=70),
        dict(cod="COL", janela=((6, 15), (8, 25)), itens=[], l_ha=18.0, h_ha=0.28, min_pos=125),
    ],
}

# ----------------------------------------------------------------------------------------------
# 2. PREMISSAS (orcado) e narrativas (realizado) por safra
# ----------------------------------------------------------------------------------------------
IDX_GERAL = {2024: 1.00, 2025: 1.06, 2026: 1.10}       # reajuste geral do orcamento
IDX_PRECO_ORC = {                                       # preco ORCADO dos insumos (indice sobre a base 2024/25)
    "Sementes": {2024: 1.00, 2025: 1.05, 2026: 1.08}, "Fertilizantes": {2024: 1.00, 2025: 1.04, 2026: 0.97},
    "Corretivos": {2024: 1.00, 2025: 1.05, 2026: 1.09}, "Defensivos": {2024: 1.00, 2025: 1.02, 2026: 1.01}}
FATOR_PRECO = {                                         # realizado / orcado
    2024: {"Sementes": 1.00, "Fertilizantes": 1.07, "Corretivos": 1.01, "Defensivos": 1.02},
    2025: {"Sementes": 1.02, "Fertilizantes": 0.93, "Corretivos": 1.00, "Defensivos": 0.99},
    2026: {"Sementes": 1.01, "Fertilizantes": 1.04, "Corretivos": 1.00, "Defensivos": 1.00}}
FATOR_DOSE = {
    2024: {"Sementes": 1.00, "Fertilizantes": 1.00, "Corretivos": 1.00, "Defensivos": 1.03},
    2025: {"Sementes": 1.00, "Fertilizantes": 0.98, "Corretivos": 1.00, "Defensivos": 1.10},
    2026: {"Sementes": 1.00, "Fertilizantes": 1.00, "Corretivos": 1.00, "Defensivos": 1.05}}
FATOR_DIESEL_L = {2024: 1.00, 2025: 1.04, 2026: 1.02}   # litros/ha realizado vs orcado
DESC_DIESEL = 0.04                                      # desconto de distribuidor sobre a ANP (premissa)
ATRASO = {2024: 0, 2025: 8, 2026: 0}                    # dias de atraso do plantio da soja (2025/26: inicio seco)
PROD_ORC = {"SOJ": {2024: 62.0, 2025: 62.0, 2026: 63.0}, "MIL": {2024: 110.0, 2025: 110.0, 2026: 112.0}}
PROD_REAL = {"SOJ": {2024: 63.8, 2025: 57.6}, "MIL": {2024: 113.5, 2025: 103.0}}
TARIFA_AEREA_HA = 42.0
TARIFA_COL_TERC_HA = {"SOJ": 260.0, "MIL": 230.0}
TARIFA_FRETE_SC = {"SOJ": 3.40, "MIL": 3.60}
TARIFA_SECAGEM_SC = {"SOJ": 0.90, "MIL": 1.60}
ARREND_SC_HA, ARREND_PRECO_SC = 12.0, 118.0
PERF_MANUT = {9: .13, 10: .12, 11: .10, 12: .08, 1: .09, 2: .10, 3: .08, 4: .06, 5: .05, 6: .07, 7: .07, 8: .05}
PERF_CULT = {"SOJ": {9: .10, 10: .18, 11: .12, 12: .06, 1: .14, 2: .26, 3: .14},
             "MIL": {1: .10, 2: .22, 3: .14, 4: .06, 5: .04, 6: .12, 7: .20, 8: .12}}
PERF_FLAT = {m: 1 / 12 for m in MESES}
PERF_13 = {m: (2 / 13 if m == 12 else 1 / 13) for m in MESES}
PERF_ENERGIA = {9: .06, 10: .06, 11: .06, 12: .06, 1: .07, 2: .12, 3: .12, 4: .08, 5: .06, 6: .09, 7: .11, 8: .11}
PERF_SEGURO = {10: 0.7, 3: 0.3}
PERF_ITR = {9: 1.0}
# top-down por FAZENDA FRT (R$/ha fisico) e por cultura (R$/ha cultivado), base 2024/25
FRT_HA = {"2.01.002": (55.0, PERF_MANUT), "2.02.001": (280.0, PERF_MANUT), "2.02.002": (80.0, PERF_MANUT),
          "2.02.003": (100.0, PERF_MANUT), "2.03.001": (540.0, PERF_13)}
CULT_HA = {"SOJ": {"1.04.001": (48.0, PERF_CULT["SOJ"]), "1.04.002": (14.0, PERF_CULT["SOJ"]),
                   "2.03.002": (55.0, PERF_CULT["SOJ"]), "2.03.003": (38.0, PERF_CULT["SOJ"])},
           "MIL": {"1.04.001": (40.0, PERF_CULT["MIL"]), "1.04.002": (10.0, PERF_CULT["MIL"]),
                   "2.03.002": (40.0, PERF_CULT["MIL"]), "2.03.003": (28.0, PERF_CULT["MIL"])}}
ADM_ANUAL = {"3.01.001": (1_900_000.0, PERF_13), "3.01.002": (380_000.0, PERF_FLAT), "3.02.001": (420_000.0, PERF_FLAT),
             "3.02.002": (360_000.0, PERF_FLAT), "3.02.003": (90_000.0, PERF_FLAT), "3.02.004": (480_000.0, PERF_ENERGIA),
             "3.02.005": (640_000.0, PERF_SEGURO), "3.02.006": (210_000.0, PERF_FLAT), "3.03.001": (260_000.0, PERF_ITR),
             "3.03.002": (120_000.0, PERF_FLAT)}
BIAS_FIX = {  # (ano, conta) -> realizado/orcado nas contas top-down
    (2024, "2.02.001"): 1.06, (2025, "2.02.001"): 1.12, (2026, "2.02.001"): 1.05,
    (2024, "2.03.001"): 1.03, (2025, "2.03.001"): 1.04, (2026, "2.03.001"): 1.03,
    (2025, "3.02.004"): 1.15, (2025, "3.02.005"): 1.09, (2024, "3.02.006"): 0.82, (2026, "3.02.002"): 1.12,
    (2025, "2.03.003"): 1.08, (2024, "2.05.001"): 1.00, (2025, "2.05.001"): 1.00, (2026, "2.05.001"): 1.00}
FORN = {
    "Sementes": ["Cerrado Sementes Ltda", "Sementes Planalto S.A.", "Genetica Centro-Oeste Ltda"],
    "Fertilizantes": ["Fertilizantes Vale do Rio Ltda", "Nutricao Cerrado Comercio Ltda", "Agro Fosfatos Centro-Oeste"],
    "Corretivos": ["Calcario Sul de Mato Grosso Ltda"],
    "Defensivos": ["Defensivos Planalto S.A.", "AgroCampo Insumos Ltda", "Casa do Produtor Rural Ltda"],
    "2.01.001": ["Distribuidora Planalto de Combustiveis"],
    "serv": ["Aeroagricola Chapada Ltda", "Colheitas Sul MT Servicos", "Transportes Rodovia Sul Ltda", "Armazens Boa Safra Ltda"],
    "geral": ["Comercial Pantanal Ltda", "Mecanica Diesel Rondon Ltda", "Pneus e Cia Centro-Oeste", "Lubrificantes do Cerrado Ltda",
              "Restaurante e Alojamento Safra Ltda", "Consultoria Agro Horizonte", "Laboratorio Solo Fertil"],
}

# ----------------------------------------------------------------------------------------------
# 3. DIESEL (ANP, real)
# ----------------------------------------------------------------------------------------------
anp_path = RAW / "precos_diesel_anp.csv"
if not anp_path.exists():
    sys.exit("Falta data/raw/precos_diesel_anp.csv. Rode antes: python baixar_anp.py")
ANP = pd.read_csv(anp_path, sep=";", decimal=",", dtype={"preco_medio_revenda": str})
ANP["preco"] = ANP["preco_medio_revenda"].str.replace(",", ".").astype(float)
ANP["data"] = pd.to_datetime(ANP["mes"], format="%d/%m/%Y")
ANP_MT = ANP[(ANP.uf == "MT") & (ANP.produto == "Diesel S10")].set_index("data")["preco"]


def anp_mes(y, m):
    return float(ANP_MT.loc[pd.Timestamp(y, m, 1)])


def diesel_orc(ano):  # media ANP S10 MT de jun-ago que antecedem a safra, menos o desconto
    p = np.mean([anp_mes(ano, m) for m in (6, 7, 8)])
    return round(p * (1 - DESC_DIESEL), 2)


def diesel_real(y, m):
    return round(anp_mes(y, m) * (1 - DESC_DIESEL) * float(np.exp(rng.normal(0, 0.01))), 2)


def preco_orc(cod, ano):
    _, cat, _, _, base = INSUMOS[cod]
    return round(base * IDX_PRECO_ORC[cat][ano], 2)


# preco realizado por (insumo, safra, mes): fator da safra x ruido de lote
PRECO_REAL = {}
for ano in ANOS:
    for cod, (_, cat, _, _, _) in INSUMOS.items():
        for i, m in enumerate(MESES):
            f = FATOR_PRECO[ano][cat] * (1 + 0.012 * (i - 5.5) / 5.5) * float(np.exp(rng.normal(0, 0.015)))
            PRECO_REAL[(cod, ano, m)] = round(preco_orc(cod, ano) * f, 2)

# ----------------------------------------------------------------------------------------------
# 4. ORCAMENTO (celulas safra x cc x conta x mes)
# ----------------------------------------------------------------------------------------------
ORC = {}  # (ano, cc, conta, (y,m)) -> valor


def orc_add(ano, cc, conta, pesos, valor):
    for k, w in pesos.items():
        ORC[(ano, cc, conta, k)] = ORC.get((ano, cc, conta, k), 0.0) + valor * w


def perfil_pesos(ano, perfil):
    tot = sum(perfil.values())
    return {(ano_cal(ano, m), m): v / tot for m, v in perfil.items()}


def talhoes_cc(faz, cult):
    t = TAL[TAL.cod_fazenda == faz]
    return t if cult == "SOJ" else t[t.milho]


PREM = []  # linhas de orcamento_premissas.csv
for ano in ANOS:
    dsl = diesel_orc(ano)
    for cult in ("SOJ", "MIL"):
        # premissas (documento)
        dose_item = {}
        for p in PASSES[cult]:
            for cod, dose in p["itens"]:
                dose_item[cod] = dose_item.get(cod, 0.0) + dose
        for cod, dose in dose_item.items():
            PREM.append((safra_txt(ano), cult, cod, INSUMOS[cod][0], INSUMOS[cod][1], INSUMOS[cod][2], dose, preco_orc(cod, ano)))
        litros = sum(p["l_ha"] for p in PASSES[cult])
        PREM.append((safra_txt(ano), cult, "DIESEL", "Diesel S10 (media ANP MT jun-ago, com desconto)", "Combustivel", "l", round(litros, 2), dsl))
        PREM.append((safra_txt(ano), cult, "PRODUTIVIDADE", "Produtividade orcada", "Producao", "sc/ha", PROD_ORC[cult][ano], 0.0))
        PREM.append((safra_txt(ano), cult, "SRV-AEREA", "Aplicacao aerea", "Servico", "ha", 1.0, round(TARIFA_AEREA_HA * IDX_GERAL[ano], 2)))
        PREM.append((safra_txt(ano), cult, "SRV-COLHEITA-TERC", "Colheita terceirizada", "Servico", "ha", 1.0, round(TARIFA_COL_TERC_HA[cult] * IDX_GERAL[ano], 2)))
        PREM.append((safra_txt(ano), cult, "SRV-FRETE", "Frete", "Servico", "sc", 1.0, round(TARIFA_FRETE_SC[cult] * IDX_GERAL[ano], 2)))
        PREM.append((safra_txt(ano), cult, "SRV-SECAGEM", "Secagem e armazenagem", "Servico", "sc", 1.0, round(TARIFA_SECAGEM_SC[cult] * IDX_GERAL[ano], 2)))
        for faz in FAZ_NOME:
            t = talhoes_cc(faz, cult)
            cc = f"{faz}-{cult}"
            A, A_aer, A_terc = t.area_ha.sum(), t[t.aereo].area_ha.sum(), t[t.colheita_terc].area_ha.sum()
            for p in PASSES[cult]:
                w = pesos_janela(ano, *p["janela"])
                for cod, dose in p["itens"]:
                    orc_add(ano, cc, INSUMOS[cod][3], w, A * dose * preco_orc(cod, ano))
                area_own = A - (A_aer if p.get("aereo") else 0) - (A_terc if p["cod"] == "COL" else 0)
                orc_add(ano, cc, "2.01.001", w, area_own * p["l_ha"] * dsl)
                if p.get("aereo"):
                    orc_add(ano, cc, "2.04.001", w, A_aer * TARIFA_AEREA_HA * IDX_GERAL[ano])
                if p["cod"] == "COL":
                    orc_add(ano, cc, "2.04.002", w, A_terc * TARIFA_COL_TERC_HA[cult] * IDX_GERAL[ano])
                    sc = A * PROD_ORC[cult][ano]
                    orc_add(ano, cc, "2.04.003", w, sc * TARIFA_FRETE_SC[cult] * IDX_GERAL[ano])
                    orc_add(ano, cc, "2.04.004", w, sc * TARIFA_SECAGEM_SC[cult] * IDX_GERAL[ano])
            for conta, (rha, perf) in CULT_HA[cult].items():
                orc_add(ano, cc, conta, perfil_pesos(ano, perf), A * rha * IDX_GERAL[ano])
            if cult == "SOJ":  # arrendamento: 2 parcelas (dez e abr) sobre os talhoes arrendados
                Aarr = t[t.arrendada].area_ha.sum()
                tot = Aarr * ARREND_SC_HA * ARREND_PRECO_SC * IDX_GERAL[ano]
                orc_add(ano, cc, "2.05.001", {(ano_cal(ano, 12), 12): 0.5, (ano_cal(ano, 4), 4): 0.5}, tot)
    for faz in FAZ_NOME:
        Afis = TAL[TAL.cod_fazenda == faz].area_ha.sum()
        for conta, (rha, perf) in FRT_HA.items():
            orc_add(ano, f"{faz}-FRT", conta, perfil_pesos(ano, perf), Afis * rha * IDX_GERAL[ano])
    for conta, (anual, perf) in ADM_ANUAL.items():
        orc_add(ano, "ADM-CEN", conta, perfil_pesos(ano, perf), anual * IDX_GERAL[ano])
ORC = {k: round(v, 2) for k, v in ORC.items() if v > 0}

# ----------------------------------------------------------------------------------------------
# 5. REALIZADO bottom-up: apontamentos + insumos + diesel + servicos
# ----------------------------------------------------------------------------------------------
apont, insmov = [], []
led_ins, led_dsl, led_srv, producao = {}, {}, {}, []
prod_talhao = {}


def chunks(area):
    n = 1 + (area > 180) + (area > 330) + (area > 480)
    if n == 1:
        return [round(area, 1)]
    parts = rng.dirichlet(np.full(n, 8.0)) * area
    parts = np.round(parts, 1)
    parts[-1] = round(area - parts[:-1].sum(), 1)
    return [float(x) for x in parts]


for ano in ANOS:
    for t in TAL.itertuples():
        harvest_soja = None
        for cult in ("SOJ", "MIL"):
            if cult == "MIL" and not t.milho:
                continue
            cc = f"{t.cod_fazenda}-{cult}"
            plant_dt, shift, atraso = None, 0, ATRASO[ano]
            datas = {}
            for k, p in enumerate(PASSES[cult]):
                ini, fim = dia(ano, *p["janela"][0]), dia(ano, *p["janela"][1])
                u = min(1.0, max(0.0, t.u + rng.normal(0, 0.08)))
                base = ini + timedelta(days=int(round(u * (fim - ini).days)))
                datas[k] = base
            kpla = [i for i, p in enumerate(PASSES[cult]) if p["cod"] == "PLA"][0]
            pla = datas[kpla] + timedelta(days=atraso if cult == "SOJ" else 0)
            if cult == "MIL" and harvest_soja is not None and pla < harvest_soja + timedelta(days=6):
                pla = harvest_soja + timedelta(days=6)
            datas[kpla] = pla
            pen_dias = max(0, (pla - dia(ano, *PASSES[cult][kpla]["janela"][1])).days) if cult == "MIL" else 0
            for k, p in enumerate(PASSES[cult]):
                if k == kpla:
                    continue
                b = datas[k]
                if p["cod"] == "DES":
                    b = min(b, pla - timedelta(days=4))
                elif p["cod"] == "CAL":
                    b = min(b, dia(ano, 9, 20))
                else:
                    if cult == "SOJ":
                        b = b + timedelta(days=atraso)
                    b = max(b, pla + timedelta(days=p.get("min_pos", 0)))
                datas[k] = b + timedelta(days=int(rng.integers(-1, 3)))
            if cult == "SOJ":
                kcol = [i for i, q in enumerate(PASSES[cult]) if q["cod"] == "COL"][0]
                harvest_soja = datas[kcol] + timedelta(days=3)
            for k, p in enumerate(PASSES[cult]):
                base = datas[k]
                aereo = bool(p.get("aereo")) and t.aereo
                terc = p["cod"] == "COL" and t.colheita_terc
                exec_ = "Terceirizada (aerea)" if aereo else ("Terceirizada" if terc else "Propria")
                if p["cod"] == "COL":
                    prod_base = PROD_REAL[cult].get(ano, PROD_ORC[cult][ano])
                    if (cult, t.cod_talhao, ano) not in prod_talhao:
                        f = float(np.exp(rng.normal(0, 0.05))) * (0.93 if t.tipo_solo == "Arenoso" else 1.0)
                        f *= (1 - 0.0035 * pen_dias)
                        prod_talhao[(cult, t.cod_talhao, ano)] = round(prod_base * f, 1)
                prodv = prod_talhao.get((cult, t.cod_talhao, ano))
                for j, area_ch in enumerate(chunks(t.area_ha)):
                    dt = base + timedelta(days=j)
                    if dt > CORTE:
                        continue
                    hor = round(area_ch * p["h_ha"] * float(np.exp(rng.normal(0, 0.05))), 1) if exec_ == "Propria" else np.nan
                    lit = round(area_ch * p["l_ha"] * FATOR_DIESEL_L[ano] * float(np.exp(rng.normal(0, 0.05))), 1) if exec_ == "Propria" else 0.0
                    apont.append(dict(data=dt, cod_talhao=t.cod_talhao, cod_atividade=p["cod"], cod_cultura=cult,
                                      area_trabalhada_ha=area_ch, horas_maquina=hor, litros_diesel=lit, execucao=exec_))
                    # diesel
                    if lit > 0:
                        pr = diesel_real(dt.year, dt.month)
                        kk = (dt, cc)
                        led_dsl[kk] = led_dsl.get(kk, 0.0) + lit * pr
                    # insumos
                    for cod, dose in p["itens"]:
                        cat = INSUMOS[cod][1]
                        q = round(area_ch * dose * FATOR_DOSE[ano][cat] * float(np.exp(rng.normal(0, 0.04))), 3)
                        pr = PRECO_REAL[(cod, ano, dt.month)]
                        insmov.append(dict(data=dt, cod_talhao=t.cod_talhao, cod_fazenda=t.cod_fazenda, cod_cultura=cult,
                                           cod_atividade=p["cod"], cod_insumo=cod, quantidade=q,
                                           unidade=INSUMOS[cod][2], preco_unitario=pr, valor=round(q * pr, 2), _chave=(dt, cc, cod)))
                    # servicos
                    if aereo:
                        v = area_ch * TARIFA_AEREA_HA * IDX_GERAL[ano] * 1.0
                        led_srv[(dt, cc, "2.04.001")] = led_srv.get((dt, cc, "2.04.001"), 0.0) + v
                    if terc:
                        v = area_ch * TARIFA_COL_TERC_HA[cult] * IDX_GERAL[ano]
                        led_srv[(dt, cc, "2.04.002")] = led_srv.get((dt, cc, "2.04.002"), 0.0) + v
                    if p["cod"] == "COL":
                        sc = area_ch * prodv
                        d2 = dt + timedelta(days=5)
                        led_srv[(d2, cc, "2.04.003")] = led_srv.get((d2, cc, "2.04.003"), 0.0) + sc * TARIFA_FRETE_SC[cult] * IDX_GERAL[ano] * 1.0
                        led_srv[(d2, cc, "2.04.004")] = led_srv.get((d2, cc, "2.04.004"), 0.0) + sc * TARIFA_SECAGEM_SC[cult] * IDX_GERAL[ano]
            # fim das operacoes da cultura
    # producao por talhao desta safra
    for t in TAL.itertuples():
        for cult in ("SOJ", "MIL"):
            if cult == "MIL" and not t.milho:
                continue
            real = prod_talhao.get((cult, t.cod_talhao, ano))
            fechada = ano in PROD_REAL["SOJ"]
            producao.append(dict(safra=safra_txt(ano), cod_cultura=cult, cod_talhao=t.cod_talhao, area_ha=t.area_ha,
                                 produtividade_orcada_sc_ha=PROD_ORC[cult][ano],
                                 produtividade_realizada_sc_ha=real if fechada else np.nan,
                                 producao_realizada_sc=round(real * t.area_ha, 0) if fechada else np.nan,
                                 status="Realizada" if fechada else "Em andamento (estimativa = orcamento)"))

# ----------------------------------------------------------------------------------------------
# 6. REALIZADO top-down (contas fixas / semi-fixas) + arrendamento + extras sem orcamento
# ----------------------------------------------------------------------------------------------
BOTTOM_UP = {"2.05.001", "2.01.001", "2.04.001", "2.04.002", "2.04.003", "2.04.004"} | {v[3] for v in INSUMOS.values()}
BIAS = {}
for ano in ANOS:
    for conta in sorted(CONTAS_ATIVAS):
        BIAS[(ano, conta)] = BIAS_FIX.get((ano, conta), float(np.exp(rng.normal(0.01, 0.02))))

FOLHA = {"2.03.001", "3.01.001", "3.01.002"}
led_td = []  # (data, cc, conta, valor, origem)
for key in sorted(ORC, key=lambda k: (k[0], k[1], k[2], k[3])):
    ano, cc, conta, (y, m) = key
    if conta in BOTTOM_UP:
        continue
    val = ORC[key] * BIAS[(ano, conta)] * float(np.exp(rng.normal(0, 0.05)))
    if rng.random() < 0.06:  # escorregou para o mes seguinte
        m2 = m % 12 + 1
        y, m = (y + (m == 12), m2)
    n = 1 if conta in FOLHA else int(rng.integers(1, 4))
    shares = rng.dirichlet(np.full(n, 3.0)) if n > 1 else np.array([1.0])
    for s in shares:
        dd = int(rng.integers(26, 29)) if conta in FOLHA else int(rng.integers(1, ultimo_dia(y, m) + 1))
        led_td.append((date(y, m, min(dd, ultimo_dia(y, m))), cc, conta, round(val * float(s), 2),
                       "Folha" if conta in FOLHA else "Contas a pagar"))

UNBUD = [("FRT", "2.03.002"), ("FRT", "2.01.001"), ("SOJ", "2.02.001"), ("ADM", "2.03.003"), ("ADM", "1.04.001"), ("MIL", "2.05.001")]
for ano in ANOS:
    for _ in range(int(rng.integers(6, 10))):
        kind, conta = UNBUD[int(rng.integers(0, len(UNBUD)))]
        faz = f"FZ0{int(rng.integers(1, 4))}"
        cc = "ADM-CEN" if kind == "ADM" else f"{faz}-{kind}"
        m = int(rng.choice(MESES))
        dd = date(ano_cal(ano, m), m, int(rng.integers(1, 28)))
        led_td.append((dd, cc, conta, round(float(rng.uniform(3000, 60000)), 2), "Contas a pagar"))

# arrendamento realizado (parcelas dez e abr, por fazenda, documento unico)
for ano in ANOS:
    for faz in FAZ_NOME:
        t = talhoes_cc(faz, "SOJ")
        Aarr = t[t.arrendada].area_ha.sum()
        if Aarr == 0:
            continue
        for m in (12, 4):
            dd = date(ano_cal(ano, m), m, 10)
            led_td.append((dd, f"{faz}-SOJ", "2.05.001", round(Aarr * ARREND_SC_HA * ARREND_PRECO_SC * IDX_GERAL[ano] / 2 * BIAS[(ano, "2.05.001")], 2), "Contas a pagar"))

# ----------------------------------------------------------------------------------------------
# 7. Consolidar lancamentos limpos
# ----------------------------------------------------------------------------------------------
rows = []
cnt_doc = {"n": 0}


def novo_doc(prefixo):
    cnt_doc["n"] += int(rng.integers(1, 40))
    return f"{prefixo}-{100000 + cnt_doc['n']:06d}"


def forn_de(conta, cat=None):
    if cat:
        return str(rng.choice(FORN[cat]))
    if conta == "2.01.001":
        return FORN["2.01.001"][0]
    if conta.startswith("2.04"):
        return str(rng.choice(FORN["serv"]))
    if conta.startswith(("3.01", "2.03.001")):
        return "Folha de pagamento"
    if conta == "2.05.001":
        return "Proprietarios arrendadores (contratos)"
    fixo = {"1.04.001": "Consultoria Agro Horizonte", "1.04.002": "Laboratorio Solo Fertil", "2.01.002": "Lubrificantes do Cerrado Ltda",
            "2.02.001": "Mecanica Diesel Rondon Ltda", "2.02.002": "Pneus e Cia Centro-Oeste", "2.02.003": "Mecanica Diesel Rondon Ltda",
            "2.03.002": "Agenciamento de Mao de Obra Safra Ltda", "2.03.003": "Restaurante e Alojamento Safra Ltda",
            "3.02.001": "Escritorio Contabil Horizonte", "3.02.002": "Sistemas Agro TI Ltda", "3.02.003": "Telecom Centro-Oeste S.A.",
            "3.02.004": "Concessionaria de Energia Centro-Oeste", "3.02.005": "Seguradora Rural Planalto",
            "3.02.006": "Agencia de Viagens Cuiaba Tur", "3.03.001": "Tributos (ITR / IPTU)", "3.03.002": "Orgaos de licenciamento"}
    if conta in fixo:
        return fixo[conta]
    return str(rng.choice(FORN["geral"]))


ccdesc = dict(zip(CC_DF.cod_cc, CC_DF.descricao))
# insumos agregados por (dia, cc, insumo)
agg_ins = {}
for r in insmov:
    agg_ins[r["_chave"]] = agg_ins.get(r["_chave"], 0.0) + r["valor"]
for (dt, cc, cod), v in agg_ins.items():
    desc, cat, un, conta, _ = INSUMOS[cod]
    rows.append(dict(data=dt, cod_conta=conta, cod_cc=cc, valor=round(v, 2), origem="Estoque",
                     fornecedor=forn_de(conta, cat), historico=f"Consumo {desc} - {ccdesc[cc]}", _chave=("INS", dt, cc, cod)))
for (dt, cc), v in led_dsl.items():
    rows.append(dict(data=dt, cod_conta="2.01.001", cod_cc=cc, valor=round(v, 2), origem="Estoque",
                     fornecedor=forn_de("2.01.001"), historico=f"Consumo de diesel S10 - {ccdesc[cc]}", _chave=("DSL", dt, cc)))
for (dt, cc, conta), v in led_srv.items():
    rows.append(dict(data=dt, cod_conta=conta, cod_cc=cc, valor=round(v, 2), origem="Contas a pagar",
                     fornecedor=forn_de(conta), historico=f"{CONTA_DESC[conta]} - {ccdesc[cc]}", _chave=("SRV", dt, cc, conta)))
for dt, cc, conta, v, org in led_td:
    rows.append(dict(data=dt, cod_conta=conta, cod_cc=cc, valor=v, origem=org, fornecedor=forn_de(conta),
                     historico=f"{CONTA_DESC[conta]} - {ccdesc[cc]}", _chave=("TD", dt, cc, conta)))
REAL = pd.DataFrame(rows)
REAL = REAL[REAL.data <= CORTE].copy()
REAL = REAL.sort_values(["data", "cod_cc", "cod_conta", "valor"], kind="mergesort").reset_index(drop=True)
REAL["id_lancamento"] = [f"L{i + 1:06d}" for i in range(len(REAL))]
REAL["documento"] = [novo_doc("REQ" if o == "Estoque" else ("FP" if o == "Folha" else "NF")) for o in REAL.origem]
chave_id = {c: i for c, i in zip(REAL["_chave"], REAL["id_lancamento"])}

# insumos_movimentacao: liga cada linha ao lancamento de consumo
INSM = pd.DataFrame(insmov)
INSM = INSM[INSM.data <= CORTE].copy()
INSM["id_lancamento"] = [chave_id[("INS",) + k] for k in INSM["_chave"]]
INSM = INSM.sort_values(["data", "cod_talhao", "cod_atividade", "cod_insumo"], kind="mergesort").reset_index(drop=True)
INSM.insert(0, "id_movimento", [f"M{i + 1:06d}" for i in range(len(INSM))])
INSM = INSM.drop(columns=["_chave"])
# conferencia bottom-up: soma dos movimentos = lancamentos de consumo
chk = INSM.groupby("id_lancamento")["valor"].sum().round(2)
base_l = REAL.set_index("id_lancamento").loc[chk.index, "valor"]
assert (chk - base_l).abs().max() < 0.011, "insumos x lancamentos nao conferem"

REAL_LIMPO = REAL.drop(columns=["_chave"]).copy()   # verdade (gabarito)
REAL_LIMPO["safra_ano"] = [safra_de(d) for d in REAL_LIMPO.data]

APO = pd.DataFrame(apont).sort_values(["data", "cod_talhao", "cod_atividade"], kind="mergesort").reset_index(drop=True)
APO.insert(0, "id_apontamento", [f"A{i + 1:06d}" for i in range(len(APO))])
PROD_DF = pd.DataFrame(producao)

# ----------------------------------------------------------------------------------------------
# 8. INJECAO DE ERROS DE ERP (com gabarito)
# ----------------------------------------------------------------------------------------------
gabarito = []


def gab(arq, id_reg, tipo, campo, original, com_erro, obs=""):
    gabarito.append(dict(arquivo=arq, id_registro=id_reg, tipo_erro=tipo, campo=campo,
                         valor_original=original, valor_com_erro=com_erro, observacao=obs))


def fmt_num(x, casas=2):
    return f"{x:.{casas}f}".replace(".", ",")


def fmt_data(d):
    return d.strftime("%d/%m/%Y")


L = REAL_LIMPO.copy().reset_index(drop=True)
L["data_txt"] = [fmt_data(d) for d in L.data]
L["valor_txt"] = [fmt_num(v) for v in L.valor]
N = len(L)
livres = set(range(N))


def sortear(frac):
    k = int(round(N * frac))
    escolha = rng.choice(sorted(livres), size=k, replace=False)
    for i in escolha:
        livres.discard(int(i))
    return sorted(int(i) for i in escolha)


# 1) datas em texto (formatos divergentes)
for i in sortear(0.015):
    d = L.at[i, "data"]
    f = int(rng.integers(0, 3))
    novo = [d.strftime("%Y-%m-%d"), d.strftime("%d/%m/%y"), d.strftime("%d.%m.%Y")][f]
    gab("lancamentos_realizados.csv", L.at[i, "id_lancamento"], "data_em_texto", "data_lancamento", L.at[i, "data_txt"], novo,
        ["AAAA-MM-DD", "dd/MM/aa", "dd.MM.aaaa"][f])
    L.at[i, "data_txt"] = novo
# 2) conta inativa
for i in sortear(0.008):
    orig = L.at[i, "cod_conta"]
    novo = LEGADA_DO_GRUPO[orig[0]]
    gab("lancamentos_realizados.csv", L.at[i, "id_lancamento"], "conta_inativa", "cod_conta", orig, novo,
        "lancamento em conta desativada em 31/12/2023")
    L.at[i, "cod_conta"] = novo
# 3) centro de custo sem cadastro (typo, minuscula, espaco, codigo antigo)
for i in sortear(0.006):
    orig = L.at[i, "cod_cc"]
    opcoes = [o for o in [orig.lower(), orig + " ", orig.replace("-", " "), orig.replace("FZ", "F"), "FZ00-GER"] if o != orig]
    f = int(rng.integers(0, len(opcoes)))
    gab("lancamentos_realizados.csv", L.at[i, "id_lancamento"], "cc_sem_cadastro", "cod_cc", orig, opcoes[f],
        "codigo nao existe em cadastro_centros_custo.csv")
    L.at[i, "cod_cc"] = opcoes[f]
# 4) valor em formato divergente / nulo
for i in sortear(0.003):
    v = L.at[i, "valor"]
    f = int(rng.integers(0, 2))
    novo = ("R$ " + f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")) if f == 0 else f"{v:.2f}"
    gab("lancamentos_realizados.csv", L.at[i, "id_lancamento"], "valor_formato", "valor", L.at[i, "valor_txt"], novo,
        "prefixo R$ com separador de milhar" if f == 0 else "ponto decimal em vez de virgula")
    L.at[i, "valor_txt"] = novo
for i in sortear(0.001):
    gab("lancamentos_realizados.csv", L.at[i, "id_lancamento"], "valor_nulo", "valor", L.at[i, "valor_txt"], "", "valor em branco")
    L.at[i, "valor_txt"] = ""
# 5) variacoes de nome de fornecedor (nao altera valores; atrapalha agrupamentos)
for i in sortear(0.03):
    orig = L.at[i, "fornecedor"]
    f = int(rng.integers(0, 3))
    novo = [orig.upper(), orig + " ", orig.replace(" Ltda", " LTDA.").replace(" S.A.", " SA")][f]
    if novo == orig:
        novo = orig.upper()
    gab("lancamentos_realizados.csv", L.at[i, "id_lancamento"], "fornecedor_variacao", "fornecedor", orig, novo, "caixa/espacos/pontuacao")
    L.at[i, "fornecedor"] = novo
# 6) duplicidades: exata (mesmo id) e por documento (novo id)
dup_ex = sortear(0.004)
dup_doc = sortear(0.003)
extra_de = {}
for i in dup_ex:
    extra_de.setdefault(i, []).append(("exata", None))
prox = N + 1
for i in dup_doc:
    extra_de.setdefault(i, []).append(("documento", f"L{prox:06d}"))
    prox += 1
out_rows = []
for i in range(N):
    base = L.loc[i]
    out_rows.append(base)
    for tipo, novo_id in extra_de.get(i, []):
        r = base.copy()
        if tipo == "documento":
            r["id_lancamento"] = novo_id
        out_rows.append(r)
        gab("lancamentos_realizados.csv", r["id_lancamento"], "duplicidade_" + tipo, "(linha inteira)", base["id_lancamento"],
            r["id_lancamento"], "mesma linha repetida com o mesmo id" if tipo == "exata" else "mesmo documento/data/conta/cc/valor com id novo")
LF = pd.DataFrame(out_rows).reset_index(drop=True)
LF_OUT = pd.DataFrame({
    "id_lancamento": LF.id_lancamento, "data_lancamento": LF.data_txt, "cod_conta": LF.cod_conta, "cod_cc": LF.cod_cc,
    "historico": LF.historico, "fornecedor": LF.fornecedor, "documento": LF.documento, "origem": LF.origem, "valor": LF.valor_txt})

# apontamentos: data em texto, talhao sem cadastro, area absurda
A = APO.copy()
A["data_txt"] = [fmt_data(d) for d in A.data]
A["area_txt"] = [fmt_num(v, 1) for v in A.area_trabalhada_ha]
A["tal"] = A.cod_talhao
NA = len(A)
livre_a = set(range(NA))


def sort_a(frac):
    k = int(round(NA * frac))
    esc = rng.choice(sorted(livre_a), size=k, replace=False)
    for i in esc:
        livre_a.discard(int(i))
    return sorted(int(i) for i in esc)


for i in sort_a(0.01):
    d = A.at[i, "data"]
    novo = d.strftime("%Y-%m-%d") if rng.random() < 0.5 else d.strftime("%d/%m/%y")
    gab("apontamentos_operacionais.csv", A.at[i, "id_apontamento"], "data_em_texto", "data", A.at[i, "data_txt"], novo)
    A.at[i, "data_txt"] = novo
for i in sort_a(0.008):
    orig = A.at[i, "tal"]
    novo = [orig.lower(), orig + " ", orig[:4] + "T99"][int(rng.integers(0, 3))]
    gab("apontamentos_operacionais.csv", A.at[i, "id_apontamento"], "talhao_sem_cadastro", "cod_talhao", orig, novo, "codigo nao existe em cadastro_talhoes.csv")
    A.at[i, "tal"] = novo
for i in sort_a(0.002):
    orig = A.at[i, "area_txt"]
    novo = fmt_num(A.at[i, "area_trabalhada_ha"] * 10, 1)
    gab("apontamentos_operacionais.csv", A.at[i, "id_apontamento"], "area_acima_do_talhao", "area_trabalhada_ha", orig, novo, "virgula deslocada (x10)")
    A.at[i, "area_txt"] = novo
A_OUT = pd.DataFrame({
    "id_apontamento": A.id_apontamento, "data": A.data_txt, "cod_talhao": A.tal, "cod_cultura": A.cod_cultura,
    "cod_atividade": A.cod_atividade, "area_trabalhada_ha": A.area_txt,
    "horas_maquina": ["" if pd.isna(v) else fmt_num(v, 1) for v in A.horas_maquina],
    "litros_diesel": [fmt_num(v, 1) for v in A.litros_diesel], "execucao": A.execucao})

# ----------------------------------------------------------------------------------------------
# 9. ESCRITA
# ----------------------------------------------------------------------------------------------
# Acentos so nos textos descritivos exibidos no relatorio (codigos, valores e nomes de cultura nao mudam).
_ACENTOS = {
    "Tecnicas": "Técnicas", "tecnicas": "técnicas", "tecnicos": "técnicos", "tecnica": "técnica", "tecnico": "técnico",
    "Tres": "Três", "Ipe": "Ipê", "Sao": "São", "Jose": "José", "Mao": "Mão", "Servicos": "Serviços", "Servico": "Serviço",
    "servicos": "serviços", "agricolas": "agrícolas", "agronomicos": "agronômicos", "agronomica": "agronômica",
    "Assistencia": "Assistência", "Combustiveis": "Combustíveis", "Maquinas": "Máquinas", "Administracao": "Administração",
    "Producao": "Produção", "Adubacao": "Adubação", "adubacao": "adubação", "Aplicacao": "Aplicação", "Manutencao": "Manutenção",
    "Dessecacao": "Dessecação", "Pulverizacao": "Pulverização", "Alimentacao": "Alimentação", "Comunicacao": "Comunicação",
    "Beneficios": "Benefícios", "Salarios": "Salários", "Pecas": "Peças", "Analises": "Análises", "Area": "Área",
    "Calcario": "Calcário", "potassio": "potássio", "hibrido": "híbrido", "biologico": "biológico", "dolomitico": "dolomítico",
    "Agencia": "Agência", "Contabil": "Contábil", "Escritorio": "Escritório", "Orgaos": "Órgãos", "Propria": "Própria",
    "Genetica": "Genética", "Nutricao": "Nutrição", "Laboratorio": "Laboratório", "Comercio": "Comércio", "Cuiaba": "Cuiabá",
    "Armazens": "Armazéns", "Concessionaria": "Concessionária", "Tributos": "Tributos", "Impostos": "Impostos",
    "licencas": "licenças", "juridico": "jurídico", "Arrendamento": "Arrendamento", "Oleo": "Óleo", "oleo": "óleo",
    "oleos": "óleos", "Analitica": "Analítica", "Sintetica": "Sintética", "Fosfatado": "Fosfatado", "Energia": "Energia",
    "Frota": "Frota", "Textura": "Textura", "Mecanica": "Mecânica", "mecanica": "mecânica", "Eletrica": "Elétrica",
    "eletrica": "elétrica", "Aerea": "Aérea", "aerea": "aérea", "armazenagem": "armazenagem", "estimativa": "estimativa",
    "Seguradora": "Seguradora", "Safristas": "Safristas", "Despesas": "Despesas", "Combustivel": "Combustível",
}
_COLS_ACENTO = {"descricao", "grupo", "criterio_rateio", "nome_fazenda", "municipio", "categoria"}
_SEM_ACENTO = {"cadastro_culturas.csv"}  # nomes de cultura sao chave de ligacao com a producao


def _acentua(v):
    if not isinstance(v, str):
        return v
    return re.sub(r"[A-Za-z]+", lambda m: _ACENTOS.get(m.group(0), m.group(0)), v)


def csv(df, nome):
    if nome not in _SEM_ACENTO:
        df = df.copy()
        for c in df.columns:
            if c in _COLS_ACENTO:
                df[c] = df[c].map(_acentua)
    df.to_csv(RAW / nome, sep=";", index=False, encoding="utf-8", lineterminator="\r\n")


FAZ_DF = pd.DataFrame([dict(cod_fazenda=c, nome_fazenda=n, municipio=m, uf="MT", area_total_ha=fmt_num(a, 1)) for c, n, m, a, _ in FAZENDAS])
csv(FAZ_DF, "cadastro_fazendas.csv")
T_OUT = TAL.copy()
csv(pd.DataFrame({"cod_talhao": T_OUT.cod_talhao, "cod_fazenda": T_OUT.cod_fazenda, "area_ha": [fmt_num(v, 1) for v in T_OUT.area_ha],
                  "regime_posse": T_OUT.regime, "tipo_solo": T_OUT.tipo_solo,
                  "tem_milho_2a_safra": np.where(T_OUT.milho, "S", "N"),
                  "aplicacao_aerea": np.where(T_OUT.aereo, "S", "N"),
                  "colheita_terceirizada": np.where(T_OUT.colheita_terc, "S", "N")}), "cadastro_talhoes.csv")
csv(pd.DataFrame([("SOJ", "Soja", "1a safra", "sc 60 kg"), ("MIL", "Milho 2a safra", "2a safra", "sc 60 kg")],
                 columns=["cod_cultura", "descricao", "ciclo", "unidade_producao"]), "cadastro_culturas.csv")
csv(CC_DF, "cadastro_centros_custo.csv")
csv(ATIV_DF, "cadastro_atividades.csv")
csv(INS_DF, "cadastro_insumos.csv")
csv(PC_DF, "plano_contas.csv")
csv(LF_OUT, "lancamentos_realizados.csv")
csv(A_OUT, "apontamentos_operacionais.csv")
csv(pd.DataFrame({"id_movimento": INSM.id_movimento, "data": [fmt_data(d) for d in INSM.data], "cod_talhao": INSM.cod_talhao,
                  "cod_fazenda": INSM.cod_fazenda, "cod_cultura": INSM.cod_cultura, "cod_atividade": INSM.cod_atividade,
                  "cod_insumo": INSM.cod_insumo, "quantidade": [fmt_num(v, 3) for v in INSM.quantidade], "unidade": INSM.unidade,
                  "preco_unitario": [fmt_num(v) for v in INSM.preco_unitario], "valor": [fmt_num(v) for v in INSM.valor],
                  "id_lancamento": INSM.id_lancamento}), "insumos_movimentacao.csv")
csv(pd.DataFrame({"safra": PROD_DF.safra, "cod_cultura": PROD_DF.cod_cultura, "cod_talhao": PROD_DF.cod_talhao,
                  "area_ha": [fmt_num(v, 1) for v in PROD_DF.area_ha],
                  "produtividade_orcada_sc_ha": [fmt_num(v, 1) for v in PROD_DF.produtividade_orcada_sc_ha],
                  "produtividade_realizada_sc_ha": ["" if pd.isna(v) else fmt_num(v, 1) for v in PROD_DF.produtividade_realizada_sc_ha],
                  "producao_realizada_sc": ["" if pd.isna(v) else fmt_num(v, 0) for v in PROD_DF.producao_realizada_sc],
                  "status": PROD_DF.status}), "producao.csv")
csv(pd.DataFrame(PREM, columns=["safra", "cod_cultura", "cod_item", "descricao", "categoria", "unidade", "quantidade_por_ha", "preco_unitario"])
    .assign(quantidade_por_ha=lambda d: [fmt_num(v, 3) for v in d.quantidade_por_ha],
            preco_unitario=lambda d: [fmt_num(v) for v in d.preco_unitario]), "orcamento_premissas.csv")

# orcamento.xlsx: uma aba por safra, layout 'planilha de planejamento' (meses nas colunas)
from datetime import datetime as _dt
wb = Workbook()
wb.properties.creator = "fazenda-modelo (gerador)"
wb.properties.created = wb.properties.modified = _dt(2026, 12, 20)
wb.remove(wb.active)
cab_fill = PatternFill("solid", fgColor="DDEBDD")
for ano in ANOS:
    ws = wb.create_sheet(f"{ano}-{str(ano + 1)[2:]}")
    ws["A1"] = f"Agro Santa Aurora - Orcamento da safra {safra_txt(ano)} (valores em R$)"
    ws["A1"].font = Font(bold=True, size=13)
    ws["A2"] = "DADOS FICTICIOS. Meses nas colunas; ultima coluna e a ultima linha sao totais (valores estaticos)."
    ws["A2"].font = Font(italic=True, color="666666")
    cols = ["Conta", "Descricao da conta", "Centro de custo"] + [f"{MES_PT[m]}/{str(ano_cal(ano, m))[2:]}" for m in MESES] + ["Total safra"]
    for j, c in enumerate(cols, 1):
        cel = ws.cell(row=4, column=j, value=c)
        cel.font, cel.fill, cel.alignment = Font(bold=True), cab_fill, Alignment(horizontal="center")
    linhas = sorted({(k[1], k[2]) for k in ORC if k[0] == ano}, key=lambda x: (x[1], x[0]))
    r = 5
    tot_col = [0.0] * 12
    for cc, conta in linhas:
        ws.cell(row=r, column=1, value=conta)
        ws.cell(row=r, column=2, value=CONTA_DESC[conta])
        ws.cell(row=r, column=3, value=cc)
        tot = 0.0
        for j, m in enumerate(MESES):
            v = ORC.get((ano, cc, conta, (ano_cal(ano, m), m)), 0.0)
            ws.cell(row=r, column=4 + j, value=v if v else None).number_format = "#,##0.00"
            tot += v
            tot_col[j] += v
        ws.cell(row=r, column=16, value=round(tot, 2)).number_format = "#,##0.00"
        r += 1
    ws.cell(row=r, column=1, value="TOTAL").font = Font(bold=True)
    for j in range(12):
        c = ws.cell(row=r, column=4 + j, value=round(tot_col[j], 2))
        c.font, c.number_format = Font(bold=True), "#,##0.00"
    c = ws.cell(row=r, column=16, value=round(sum(tot_col), 2))
    c.font, c.number_format = Font(bold=True), "#,##0.00"
    ws.column_dimensions["A"].width, ws.column_dimensions["B"].width, ws.column_dimensions["C"].width = 11, 38, 15
    for j in range(4, 17):
        ws.column_dimensions[get_column_letter(j)].width = 13
    ws.freeze_panes = "D5"
wb.save(RAW / "orcamento.xlsx")
# datas fixas dentro do zip do xlsx, para o arquivo ser identico a cada execucao
import zipfile
with zipfile.ZipFile(RAW / "orcamento.xlsx") as zin:
    itens = [(i.filename, zin.read(i.filename)) for i in zin.infolist()]
with zipfile.ZipFile(RAW / "orcamento.xlsx", "w", zipfile.ZIP_DEFLATED) as zout:
    for nome, dados in itens:
        if nome == "docProps/core.xml":
            import re as _re
            dados = _re.sub(rb"(<dcterms:modified[^>]*>)[^<]*", rb"\g<1>2026-12-20T00:00:00Z", dados)
        zi = zipfile.ZipInfo(nome, date_time=(2026, 12, 20, 0, 0, 0))
        zi.compress_type = zipfile.ZIP_DEFLATED
        zout.writestr(zi, dados)

# gabaritos
GAB_DF = pd.DataFrame(gabarito)
GAB_DF.to_csv(GAB / "erros_injetados.csv", sep=";", index=False, encoding="utf-8", lineterminator="\r\n")
orc_conf = pd.DataFrame([dict(safra=safra_txt(k[0]), cod_cc=k[1], cod_conta=k[2], mes=f"{k[3][0]}-{k[3][1]:02d}", valor=fmt_num(v))
                         for k, v in sorted(ORC.items())])
orc_conf.to_csv(GAB / "orcamento_conferencia.csv", sep=";", index=False, encoding="utf-8", lineterminator="\r\n")
REAL_LIMPO.assign(safra=[safra_txt(a) for a in REAL_LIMPO.safra_ano])[
    ["id_lancamento", "data", "cod_conta", "cod_cc", "valor", "safra"]].assign(
    data=lambda d: [fmt_data(x) for x in d.data], valor=lambda d: [fmt_num(v) for v in d.valor]).to_csv(
    GAB / "realizado_limpo.csv", sep=";", index=False, encoding="utf-8", lineterminator="\r\n")

print(f"OK  semente={SEED}")
print(f"lancamentos limpos={len(REAL_LIMPO)}  no arquivo={len(LF_OUT)}  apontamentos={len(A_OUT)}  insumos={len(INSM)}")
print("erros injetados:\n" + GAB_DF.groupby(["arquivo", "tipo_erro"]).size().to_string())
