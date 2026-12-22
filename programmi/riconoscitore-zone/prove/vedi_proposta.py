"""Disegna una proposta dei pezzi (pezzi-proposta/1) sul modello: 4 viste (0, 90, 180, 270°) colorate per tipo, con legenda.

  python prove/vedi_proposta.py <modello.glb> <proposta.pezzi_proposta.json> <uscita.png> [lato]

Serve a confrontare a occhio due scansioni dello stesso modello (per esempio prima e dopo un cambio di metodo).
"""
import base64
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from riconoscitore.scansione import foto, gltf  # noqa: E402

COLORI = {'spallaccio': '#a050e0', 'stivale': '#40c060', 'guanto': '#e04040', 'bracciale': '#f0a030', 'elmo': '#20c0c0',
          'corazza': '#3070e0', 'cintura': '#905020', 'mantello': '#40a0e0', 'ginocchiera': '#f080c0', 'schiniere': '#80c020',
          'falda': '#c07040', 'cappuccio': '#6060c0', 'tunica': '#c0c060', 'pelle': '#f8c8a8', 'veste': '#e0e060',
          'scudo': '#e8e040', 'arma': '#202020', 'corona': '#ffd700', 'cappello': '#806040', 'collana': '#ff60ff',
          'gioiello': '#00ffa0', 'borsa': '#a08060', 'da_classificare': '#909090'}


def disegna(m, lab, tutti, uscita, lato=400):
    pal = np.zeros((256, 3), np.uint8) + 40           # 255 = non visto: grigio scuro
    for i, t in enumerate(tutti):
        h = COLORI.get(t, '#ff00ff')
        pal[i] = [int(h[k:k + 2], 16) for k in (1, 3, 5)]
    fot = foto.Fotografo(m, (), lato)
    ids = np.arange(len(m.t))
    out = []
    try:
        for az in (0, 90, 180, 270):
            col, idb = fot.foto_di(ids, az, 10)
            img = np.full((lato, lato, 3), 235, np.uint8)
            k = idb >= 0
            luce = np.clip(col[k].astype(float).mean(1, keepdims=True) / 200, 0, 1.2)
            img[k] = np.clip(pal[lab[idb[k]]] * (0.55 + 0.45 * luce), 0, 255).astype(np.uint8)
            out.append(img)
    finally:
        fot.libera()
    im = Image.fromarray(np.concatenate(out, 1))
    W = im.width
    leg = Image.new('RGB', (W, 50), (255, 255, 255))
    d = ImageDraw.Draw(leg)
    presenti = [t for i, t in enumerate(tutti) if (lab == i).any()]
    for j, t in enumerate(presenti):
        x, y = 8 + (j % 8) * (W // 8), 6 + (j // 8) * 20
        d.rectangle([x, y, x + 12, y + 12], fill=COLORI.get(t, '#ff00ff'))
        d.text((x + 16, y), t, fill=(0, 0, 0))
    tela = Image.new('RGB', (W, im.height + 50))
    tela.paste(im, (0, 0))
    tela.paste(leg, (0, im.height))
    tela.save(uscita)


if __name__ == '__main__':
    modello, proposta, uscita = sys.argv[1:4]
    lato = int(sys.argv[4]) if len(sys.argv) > 4 else 400
    with open(proposta, encoding='utf-8') as f:
        p = json.load(f)
    m = gltf.carica(modello)
    p = p.get('dati', p)  # la copia del Banco tiene la proposta dentro «dati»
    lab = np.frombuffer(base64.b64decode(p['lab']), np.uint8)
    if len(lab) != len(m.t):
        sys.exit(f'la proposta ha {len(lab)} triangoli, il modello {len(m.t)}')
    disegna(m, lab, p['tipi'], uscita, lato)
    print('fatto', uscita, {k: v for k, v in p.get('conta', {}).items() if v})
