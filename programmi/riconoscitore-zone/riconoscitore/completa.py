"""Lavoro «completa/1»: dal campione di triangoli scelto nel Banco, SAM ritaglia in ogni foto la cosa intera.

Cartella del lavoro (la scrive il Banco, una nuova per ogni richiesta):
  <_banco>/_completa/<chiave>-<millisecondi>/
    campione.bin   un byte per triangolo (1 = campione), nell'ordine delle foto a numeri di faccia
    info.json      scritto per ultimo: {tipo:'completa', formato:'completa/1', chiave, modello, nfacce, campione,
                   foto:'_zone/<chiave>'}  (foto: cartella relativa a <_banco>, con info.json, col_*.png, id_*.bin)
Risposta nella stessa cartella:
  copertura.bin  un byte per triangolo: 0-100 = % delle foto in cui il triangolo visto cade nella cosa, 255 = mai visto
  fatto.json     scritto per ultimo
Le isole dei pattern le calcola il Banco.

Metodo provato dal Banco su Aurencast (20/12/2026), per ogni foto: pixel del campione con apertura 2; le 10 componenti più
grandi sopra 300 px; su ognuna un punto positivo per SAM nel massimo della distanza dal bordo; delle 3 maschere si tiene
quella con iou > 0,6 che massimizza campione − 0,5·altro.
"""
import json
import os
import time

import numpy as np
from PIL import Image

FORMATO = 'completa/1'


def cartella_foto(cartella, info):
    """La cartella delle foto è relativa a <_banco>, cioè alla cartella sopra _completa."""
    su = os.path.dirname(os.path.normpath(cartella))
    base = os.path.dirname(su) if os.path.basename(su) == '_completa' else su
    return os.path.join(base, os.path.normpath(info['foto']))


def componenti_campione(fk, quante=10, minimo=300):
    """Punti per SAM: uno per ognuna delle componenti più grandi del campione, dove è più lontano dal bordo."""
    from scipy import ndimage
    lab, n = ndimage.label(ndimage.binary_opening(fk, iterations=2))
    if not n:
        return []
    sz = np.bincount(lab.ravel(), minlength=n + 1)[1:]
    punti = []
    for i in np.argsort(-sz)[:quante]:
        if sz[i] <= minimo:
            break
        dt = ndimage.distance_transform_edt(lab == i + 1)
        y, x = np.unravel_index(dt.argmax(), dt.shape)
        punti.append([float(x), float(y)])
    return punti


def scegli_maschera(maschere, punteggi, fk, visibile, iou_min=0.6):
    """Delle maschere proposte per un punto, quella con iou > 0,6 che massimizza campione − 0,5·altro (o None)."""
    best, bv = None, -1e18
    for mm, sc in zip(maschere, punteggi):
        if sc <= iou_min:
            continue
        mm = mm & visibile
        v = (mm & fk).sum() - 0.5 * (mm & ~fk).sum()
        if v > bv:
            best, bv = mm, v
    return best


def esegui(cartella, motore, avviso=print):
    t0 = time.time()
    with open(os.path.join(cartella, 'info.json'), encoding='utf-8') as f:
        info = json.load(f)
    NF = int(info['nfacce'])
    cam = np.fromfile(os.path.join(cartella, 'campione.bin'), dtype=np.uint8).astype(bool)
    if cam.size != NF:
        raise ValueError(f'campione.bin: {cam.size} triangoli, attesi {NF}')
    dir_foto = cartella_foto(cartella, info)
    with open(os.path.join(dir_foto, 'info.json'), encoding='utf-8') as f:
        finfo = json.load(f)
    L = int(finfo['LATO'])
    if int(finfo['nfacce']) != NF:
        raise ValueError(f'le foto in {dir_foto} sono di {finfo["nfacce"]} triangoli, il campione di {NF}')
    cop = np.zeros(NF + 1, np.float32)
    vis = np.zeros(NF + 1, np.float32)
    per_vista = []
    for a in finfo['angoli']:
        col = Image.open(os.path.join(dir_foto, f'col_{a}.png')).convert('RGB')
        ID = (np.fromfile(os.path.join(dir_foto, f'id_{a}.bin'), dtype=np.uint32).reshape(L, L) & 0xFFFFFF).astype(np.int64)
        m = ID > 0
        fk = np.zeros((L, L), bool)
        fk[m] = cam[ID[m] - 1]
        tot = np.zeros((L, L), bool)
        punti = componenti_campione(fk)
        if punti:
            M, S = motore.ritaglia_punti(col, punti)
            for i in range(len(punti)):
                best = scegli_maschera(M[i], S[i], fk, m)
                if best is not None:
                    tot |= best
        np.add.at(vis, ID[m], 1)
        np.add.at(cop, ID[tot & m], 1)
        per_vista.append({'vista': str(a), 'campione_px': int(fk.sum()), 'cosa_px': int(tot.sum()), 'punti': len(punti)})
        avviso(f'  completa {a}: campione {int(fk.sum())} px, cosa {int(tot.sum())} px')
    vis, cop = vis[1:], cop[1:]
    out = np.where(vis > 0, np.round(100 * cop / np.maximum(vis, 1)), 255).astype(np.uint8)
    tmp = os.path.join(cartella, 'copertura.bin.tmp')
    out.tofile(tmp)
    os.replace(tmp, os.path.join(cartella, 'copertura.bin'))
    fatto = {'formato': FORMATO, 'chiave': info.get('chiave'), 'facce': NF, 'viste': len(finfo['angoli']),
             'campione': int(cam.sum()), 'coperte_60': int(((out >= 60) & (out != 255)).sum()),
             # coperte_60 conta tutte le facce coperte (come lo script provato); qui divise fra campione e facce nuove
             'coperte_60_campione': int((cam & (out >= 60) & (out != 255)).sum()),
             'nuove_60': int((~cam & (out >= 60) & (out != 255)).sum()),
             'secondi': round(time.time() - t0, 1), 'dispositivo': motore.dispositivo, 'per_vista': per_vista,
             'quando': time.strftime('%Y-%m-%dT%H:%M:%S')}
    tmp = os.path.join(cartella, 'fatto.json.tmp')
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(fatto, f, ensure_ascii=False)
    os.replace(tmp, os.path.join(cartella, 'fatto.json'))
    return fatto
