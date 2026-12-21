"""Lavoro «gruppo/1»: che cos'è un gruppo di pezzi composto a mano nel Banco (per esempio «stivale sx»). Sempre da rivedere.

Cartella del lavoro (la scrive il Banco, una nuova per ogni richiesta):
  <…>/_gruppo/<chiave>-<millisecondi>/
    gruppo.bin  un byte per triangolo nell'ordine del Banco (1 = nel gruppo)
    info.json   scritto per ultimo: {tipo:'gruppo', formato:'gruppo/1', chiave, modello, nfacce, nome}
Risposta nella stessa cartella:
  <chiave>.gruppo.json  {formato:'gruppo-proposta/1', nome, facce_gruppo, viste, tipi:[{tipo, sicurezza 0-1, punteggio}] (i
                        primi 3), non_so, colori:[{lab, rgb, quota}] (al massimo 4), programma}
  fatto.json            scritto per ultimo (o {formato, errore})

Metodo: 8 foto del SOLO gruppo (0-315°, elevazione 10°), inquadrato su di lui. In ogni foto OWLv2 cerca tutti i tipi di
scansione/pezzi.json; vota il tipo del riquadro col punteggio più alto fra quelli che coprono almeno metà dei pixel del
gruppo. Sicurezza = voti / foto che vedono il gruppo; non_so se il primo tipo non arriva a 0,4 di sicurezza o a 0,15
di punteggio medio OWL (corona di Ivorae: «spallaccio» 0,5 ma punteggio 0,114, 21/12). Il nome dato nel Banco non
entra nel riconoscimento. Colori: trama sotto il centro di ogni triangolo (senza luce), pesati per area, raggruppati in
CIELAB (k-medie, 4 gruppi, uniti sotto ΔE 12, tolti sotto il 5%).
"""
import json
import os
import time

import numpy as np
from PIL import Image

from .scansione import foto, gltf, leggi_regole

FORMATO = 'gruppo/1'
SOGLIA = 0.08
COPRE = 0.5
SICURO = 0.4
PUNTEGGIO_SICURO = 0.15


def leggi_info(cartella):
    with open(os.path.join(cartella, 'info.json'), encoding='utf-8') as f:
        info = json.load(f)
    if info.get('formato', FORMATO) != FORMATO:
        raise ValueError(f'formato {info.get("formato")} sconosciuto (atteso {FORMATO})')
    for k in ('chiave', 'modello'):
        if not info.get(k):
            raise ValueError(f'info.json senza «{k}»')
    if not os.path.isfile(info['modello']):
        raise ValueError(f'modello non trovato: {info["modello"]}')
    return info


def voto_foto(trovati, idb, tipo_parola):
    """(tipo, punteggio) del riquadro migliore fra quelli che coprono almeno metà dei pixel del gruppo, o None."""
    ys, xs = np.nonzero(idb >= 0)
    if xs.size == 0:
        return None
    best = None
    for l, s, (x0, y0, x1, y1) in trovati:
        dentro = ((xs >= x0) & (xs <= x1) & (ys >= y0) & (ys <= y1)).mean()
        if dentro >= COPRE and (best is None or s > best[1]):
            best = (tipo_parola[l], s)
    return best


def _lab(rgb):
    """sRGB 0-255 → CIELAB (D65)."""
    c = rgb / 255.0
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    xyz = c @ np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]]).T
    xyz /= np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[:, 1] - 16, 500 * (f[:, 0] - f[:, 1]), 200 * (f[:, 1] - f[:, 2])], 1)


def colori(m, ids, k=4, unisci=12.0, minimo=0.05):
    V = m.v.astype(np.float64)
    T = m.t[ids]
    area = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1) / 2
    if area.sum() <= 0:
        area = np.ones(len(ids))
    rgb = (np.clip(m.colore[ids], 0, 1) * 255).astype(np.float64)
    uv = m.uv[ids].mean(1)
    for i, tr in enumerate(m.trame):
        s = m.mat[ids] == i
        h, w = tr.shape[:2]
        x = (np.mod(uv[s, 0], 1) * (w - 1)).astype(int)
        y = (np.mod(uv[s, 1], 1) * (h - 1)).astype(int)
        rgb[s] = tr[y, x]
    L = _lab(rgb)
    w = area / area.sum()
    # k-medie pesate, partenza dai punti più lontani (deterministica)
    cen = [L[np.argmax(w)]]
    for _ in range(1, min(k, len(L))):
        d = np.min([((L - c) ** 2).sum(1) for c in cen], 0)
        cen.append(L[np.argmax(d * w)])
    cen = np.array(cen)
    for _ in range(20):
        a = np.argmin(((L[:, None] - cen[None]) ** 2).sum(2), 1)
        cen = np.array([np.average(L[a == j], 0, w[a == j]) if (a == j).any() else cen[j] for j in range(len(cen))])
    q = np.array([w[a == j].sum() for j in range(len(cen))])
    rg = np.array([np.average(rgb[a == j], 0, w[a == j]) if (a == j).any() else [0, 0, 0] for j in range(len(cen))])
    grp = [[j] for j in np.argsort(-q)]
    uniti = []
    for g in grp:
        for u in uniti:
            if np.linalg.norm(cen[u[0]] - cen[g[0]]) < unisci:
                u.extend(g)
                break
        else:
            uniti.append(list(g))
    out = []
    for u in uniti:
        qu = q[u].sum()
        if qu < minimo:
            continue
        lab = np.average(cen[u], 0, q[u])
        r = np.average(rg[u], 0, q[u]).round().astype(int)
        out.append({'lab': [round(float(x), 1) for x in lab], 'rgb': '#%02x%02x%02x' % tuple(r), 'quota': round(float(qu), 3)})
    return sorted(out, key=lambda c: -c['quota'])


def esegui(cartella, motore, programma, avviso=print, lato=foto.LATO, anteprime=False):
    t0 = time.time()
    info = leggi_info(cartella)
    _seg, PEZZI = leggi_regole()
    m = gltf.carica(info['modello'])
    nt = len(m.t)
    if info.get('nfacce') is not None and int(info['nfacce']) != nt:
        raise ValueError(f'il Banco conta {info["nfacce"]} triangoli, il modello ne ha {nt}: ordine diverso, lavoro annullato')
    sel = np.fromfile(os.path.join(cartella, 'gruppo.bin'), np.uint8)
    if sel.size != nt:
        raise ValueError(f'gruppo.bin ha {sel.size} byte, il modello {nt} triangoli')
    ids = np.where(sel == 1)[0]
    if ids.size == 0:
        raise ValueError('gruppo vuoto')
    tipi = [p['tipo'] for p in PEZZI]
    parole = [p for t in PEZZI for p in t['parole']]
    tipo_parola = [i for i, t in enumerate(PEZZI) for _ in t['parole']]
    voti, punti, viste = np.zeros(len(tipi)), [[] for _ in tipi], 0
    fot = foto.Fotografo(m, (), lato)
    try:
        for az in range(0, 360, 45):
            col, idb = fot.foto_di(ids, az, 10)
            if col is None or not (idb >= 0).any():
                continue
            viste += 1
            im = Image.fromarray(col)
            if anteprime:
                im.save(os.path.join(cartella, f'gru_{az}.png'))
            v = voto_foto(motore.trova(im, parole, SOGLIA), idb, tipo_parola)
            if v:
                voti[v[0]] += 1
                punti[v[0]].append(v[1])
    finally:
        fot.libera()
    sic = voti / max(viste, 1)
    ordine = [i for i in np.argsort(-sic, kind='stable') if voti[i] > 0][:3]
    proposta = [{'tipo': tipi[i], 'sicurezza': round(float(sic[i]), 3), 'punteggio': round(float(np.mean(punti[i])), 3)} for i in ordine]
    doc = {'formato': 'gruppo-proposta/1', 'nome': info.get('nome'), 'facce_gruppo': int(ids.size), 'viste': viste,
           'tipi': proposta, 'non_so': not proposta or proposta[0]['sicurezza'] < SICURO or proposta[0]['punteggio'] < PUNTEGGIO_SICURO, 'colori': colori(m, ids),
           'programma': programma}
    uscita = os.path.join(cartella, f'{info["chiave"]}.gruppo.json')
    with open(uscita + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(doc, f, ensure_ascii=False)
    os.replace(uscita + '.tmp', uscita)
    fatto = {'formato': FORMATO, 'chiave': info['chiave'], 'facce': nt, 'facce_gruppo': int(ids.size), 'secondi': round(time.time() - t0, 1),
             'dispositivo': getattr(motore, 'dispositivo', None), 'tipo': proposta[0]['tipo'] if proposta else None,
             'non_so': doc['non_so'], 'proposta': os.path.basename(uscita)}
    with open(os.path.join(cartella, 'fatto.json'), 'w', encoding='utf-8') as f:
        json.dump(fatto, f, ensure_ascii=False)
    avviso(f'gruppo {info["chiave"]} «{info.get("nome")}»: {ids.size} triangoli → {fatto["tipo"]} in {fatto["secondi"]} s')
    return fatto
