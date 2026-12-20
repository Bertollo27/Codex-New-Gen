"""Prepara un lavoro finto ma completo (figura disegnata: viso e braccia color pelle, abito blu) per provare il
programma vero con la scheda video quando non c'è ancora un lavoro del Banco.
Uso:  python lavoro_di_prova.py <cartella>   → crea <cartella>/_zone/prova_sintetica/
Le «facce» sono quadretti di 16×16 pixel: il voto va controllato sull'anteprima vot_*.png, non sui numeri.
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

L = 1024
base = sys.argv[1]
cart = os.path.join(base, '_zone', 'prova_sintetica')
os.makedirs(cart, exist_ok=True)
PELLE, ABITO = (224, 172, 140), (40, 60, 160)
for a in (0, 90):
    im = Image.new('RGB', (L, L), (255, 255, 255))
    d = ImageDraw.Draw(im)
    s = 1.0 if a == 0 else 0.6
    cx = L // 2
    d.ellipse([cx - 70, 120, cx + 70, 290], fill=PELLE)                      # viso
    d.rectangle([cx - 25, 280, cx + 25, 330], fill=PELLE)                    # collo
    d.polygon([(cx - 120 * s, 330), (cx + 120 * s, 330), (cx + 230 * s, 900), (cx - 230 * s, 900)], fill=ABITO)
    for lato in (-1, 1):                                                     # braccia nude e mani
        x = cx + lato * 125 * s
        d.polygon([(x, 340), (x + lato * 40, 340), (x + lato * 120, 620), (x + lato * 80, 630)], fill=PELLE)
        d.ellipse([x + lato * 70 - 30, 610, x + lato * 70 + 30, 690], fill=PELLE)
    im.save(os.path.join(cart, f'col_{a}.png'))
    figura = np.array(im).sum(axis=2) < 255 * 3
    yy, xx = np.mgrid[0:L, 0:L]
    ID = ((yy // 16) * (L // 16) + (xx // 16) + 1).astype(np.uint32)
    ID[~figura] = 0
    ID.tofile(os.path.join(cart, f'id_{a}.bin'))
json.dump({'LATO': L, 'angoli': [0, 90], 'nfacce': (L // 16) ** 2, 'modello': 'prova_sintetica.glb'},
          open(os.path.join(cart, 'info.json'), 'w'))
print('pronto:', cart)
