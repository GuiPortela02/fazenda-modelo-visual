"""Recorta só a tela do relatório (fundo creme #F4F1EA) de uma captura do Power BI Desktop.
Uso: python recortar.py entrada.png saida.png
"""
import sys
from PIL import Image

im = Image.open(sys.argv[1]).convert("RGB")
w, h = im.size
px = im.load()
alvo = (0xF4, 0xF1, 0xEA)


def creme(p):
    return all(abs(a - b) <= 3 for a, b in zip(p, alvo))


# procura, linha a linha e coluna a coluna, onde há muitos pixels creme (a borda da página)
linhas = [y for y in range(h) if sum(creme(px[x, y]) for x in range(0, w, 4)) > (w / 4) * 0.25]
y0, y1 = min(linhas), max(linhas)
cols = [x for x in range(w) if sum(creme(px[x, y]) for y in range(y0, y1, 4)) > ((y1 - y0) / 4) * 0.25]
x0, x1 = min(cols), max(cols)
# a página tem 1280 x 720 (16:9); abaixo dela o Desktop mostra mais fundo creme, que fica de fora
y1 = min(y1, y0 + round((x1 - x0 + 1) * 720 / 1280) - 1)
out = im.crop((x0, y0, x1 + 1, y1 + 1))
out.save(sys.argv[2], optimize=True)
print(sys.argv[2], out.size, (x0, y0, x1, y1))
