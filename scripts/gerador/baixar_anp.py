# -*- coding: utf-8 -*-
"""Baixa o preco do diesel (dado PUBLICO da ANP) e grava o recorte em data/raw/precos_diesel_anp.csv.

Fonte: ANP - Levantamento de Precos de Combustiveis (LPC), serie mensal por Estado, desde jan/2013.
Pagina: https://www.gov.br/anp/pt-br/assuntos/precos-e-defesa-da-concorrencia/precos/precos-revenda-e-de-distribuicao-combustiveis/shlp/mensal

Este e o UNICO dado real do projeto. Todo o resto e ficticio.
O recorte (MT, GO, MS; oleo diesel e diesel S10; a partir de 2023) e pequeno e vai para o repositorio;
a planilha original (~3 MB) fica em scripts/gerador/_cache/ (ignorada pelo git).

Uso:  python baixar_anp.py            (baixa de novo e sobrescreve o recorte)
"""
import sys
import urllib.request
from datetime import date
from pathlib import Path

import pandas as pd

URL = ("https://www.gov.br/anp/pt-br/assuntos/precos-e-defesa-da-concorrencia/precos/"
       "precos-revenda-e-de-distribuicao-combustiveis/shlp/mensal/"
       "mensal-estados-desde-jan2013.xlsx")
PAGINA = ("https://www.gov.br/anp/pt-br/assuntos/precos-e-defesa-da-concorrencia/precos/"
          "precos-revenda-e-de-distribuicao-combustiveis/shlp/mensal")

AQUI = Path(__file__).resolve().parent
CACHE = AQUI / "_cache"
RAW = AQUI.parents[1] / "data" / "raw"
UFS = {"MATO GROSSO": "MT", "GOIAS": "GO", "MATO GROSSO DO SUL": "MS"}


def _norm(txt):
    import unicodedata
    return unicodedata.normalize("NFKD", str(txt)).encode("ascii", "ignore").decode().upper().strip()


def main():
    CACHE.mkdir(exist_ok=True)
    RAW.mkdir(parents=True, exist_ok=True)
    arq = CACHE / "anp_mensal_estados.xlsx"
    req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0 (compatible; fazenda-modelo)"})
    with urllib.request.urlopen(req, timeout=120) as r:
        arq.write_bytes(r.read())
    acesso = date.today()

    bruto = pd.read_excel(arq, header=None)
    # localizar a linha de cabecalho (contem "PRODUTO" e "ESTADO")
    lin = None
    for i in range(min(40, len(bruto))):
        vals = [_norm(v) for v in bruto.iloc[i].tolist()]
        if "PRODUTO" in vals and "ESTADO" in vals:
            lin = i
            break
    if lin is None:
        sys.exit("Cabecalho nao encontrado: o layout da planilha da ANP mudou.")
    cab = [_norm(v) for v in bruto.iloc[lin].tolist()]
    df = bruto.iloc[lin + 1:].copy()
    df.columns = cab
    col = {c: c for c in cab}

    def achar(prefixo):
        for c in cab:
            if c.startswith(prefixo):
                return c
        sys.exit(f"Coluna '{prefixo}' nao encontrada.")

    c_mes, c_prod, c_uf = achar("MES"), achar("PRODUTO"), achar("ESTADO")
    c_n, c_un = achar("NUMERO DE POSTOS"), achar("UNIDADE")
    c_med, c_min, c_max = achar("PRECO MEDIO REVENDA"), achar("PRECO MINIMO REVENDA"), achar("PRECO MAXIMO REVENDA")

    df["_prod"] = df[c_prod].map(_norm)
    df["_uf"] = df[c_uf].map(_norm)
    df = df[df["_prod"].isin(["OLEO DIESEL", "OLEO DIESEL S10"]) & df["_uf"].isin(UFS)].copy()
    df["_mes"] = pd.to_datetime(df[c_mes])
    df = df[df["_mes"] >= "2023-01-01"].sort_values(["_uf", "_prod", "_mes"])

    out = pd.DataFrame({
        "mes": df["_mes"].dt.strftime("%d/%m/%Y"),
        "uf": df["_uf"].map(UFS),
        "produto": df["_prod"].map({"OLEO DIESEL": "Diesel comum", "OLEO DIESEL S10": "Diesel S10"}),
        "n_postos": df[c_n].astype(int),
        "unidade": df[c_un].map(_norm).str.replace("R$/L", "R$/l", regex=False),
        "preco_medio_revenda": df[c_med].astype(float).round(2).map(lambda x: f"{x:.2f}".replace(".", ",")),
        "preco_minimo_revenda": df[c_min].astype(float).round(2).map(lambda x: f"{x:.2f}".replace(".", ",")),
        "preco_maximo_revenda": df[c_max].astype(float).round(2).map(lambda x: f"{x:.2f}".replace(".", ",")),
        "fonte": "ANP - Levantamento de Precos de Combustiveis (serie mensal por Estado)",
        "url_fonte": URL,
        "data_acesso": acesso.strftime("%d/%m/%Y"),
    })
    destino = RAW / "precos_diesel_anp.csv"
    out.to_csv(destino, sep=";", index=False, encoding="utf-8")
    print(f"OK: {len(out)} linhas -> {destino}")
    print(f"Periodo: {df['_mes'].min():%m/%Y} a {df['_mes'].max():%m/%Y} | acesso em {acesso:%d/%m/%Y}")


if __name__ == "__main__":
    main()
