#!/bin/bash
# uso: cap_pagina.sh nome  -> docs/prints/nome.png (recorte da área do relatório)
cd "$(dirname "$0")/../.."
sleep 4
powershell -File scripts/relatorio/capturar.ps1 -Saida "$(pwd -W)/docs/prints/_raw.png" >/dev/null
python -c "
from PIL import Image
im=Image.open('docs/prints/_raw.png'); im.crop((40,170,2010,1350)).resize((1400,839)).save('docs/prints/$1.png')"
rm docs/prints/_raw.png
