"""Lavoro «scansione/1»: il modello appena entrato nel Banco viene scansionato a pezzi, da rifinire col pennello.

Metodo dello studio dei pezzi (21/12/2026, /mnt/project-files/studio-pezzi/script: foto_zone, riconosci, proposta), senza
Blender: il .glb si legge qui (gltf.py, triangoli già nell'ordine del Banco), le foto le fa la scheda video (foto.py).

Cartella del lavoro (la scrive il Banco, una nuova per ogni richiesta):
  <_banco>/_scansione/<chiave>-<millisecondi>/
    info.json   scritto per ultimo: {tipo:'scansione', formato:'scansione/1', chiave, modello:<percorso del .glb>, nfacce}
Risposta nella stessa cartella:
  <chiave>.pezzi_proposta.json   formato pezzi-proposta/1 (tipi, zone, facce, lab, sicurezza, zona in base64, conta, firma)
  fatto.json                     scritto per ultimo: {formato, chiave, facce, secondi, dispositivo, conta} o {formato, errore}
"""
import base64
import hashlib
import json
import os
import time

import numpy as np
from PIL import Image

from . import foto, gltf, regioni, scheletro

FORMATO = 'scansione/1'
QUI = os.path.dirname(os.path.abspath(__file__))
SOGLIA = 0.12
NON_VISTO = 255


def leggi_regole():
    with open(os.path.join(QUI, 'segmenti.json'), encoding='utf-8') as f:
        seg = json.load(f)
    with open(os.path.join(QUI, 'pezzi.json'), encoding='utf-8') as f:
        pezzi = json.load(f)['pezzi']
    return seg, pezzi


def leggi_decisione():
    with open(os.path.join(QUI, 'decisione.json'), encoding='utf-8') as f:
        return json.load(f)


def vota(idb, maschere, tipi_maschera, punteggi, scarta, nt, K, conti):
    """Voti di una foto (come riconosci.py): dove le maschere si sovrappongono vince la più piccola; ogni triangolo visto
    prende un voto per il tipo della maggioranza dei suoi pixel (se è almeno la metà); la pelle conta a parte («nudo»)."""
    visto, voti, punti, nudo = conti
    vis = idb >= 0
    pel = np.zeros(idb.shape, bool)
    lab = np.full(idb.shape, -1, np.int16)
    sc = np.zeros(idb.shape, np.float32)
    area = np.full(idb.shape, np.inf)
    for m, ti, s in zip(maschere, tipi_maschera, punteggi):
        m = m & vis
        a = m.sum()
        if ti in scarta:
            pel |= m
        if a == 0:
            continue
        w = m & (a < area)
        lab[w], sc[w], area[w] = ti, s, a
    t = idb[vis]
    if t.size == 0:
        return
    lv = lab[vis]
    # solo i triangoli visti in questa foto (indici compatti): le tabelle restano piccole anche su modelli da milioni
    u, inv = np.unique(t, return_inverse=True)
    n = len(u)
    visto[u] += 1
    c = lv >= 0
    tt = inv[c].astype(np.int64) * K + lv[c]
    cnt = np.bincount(tt, minlength=n * K).reshape(n, K)
    tot = np.bincount(inv, minlength=n)
    best = cnt.argmax(1)
    mx = cnt.max(1)
    ok = (mx * 2 >= tot) & (mx > 0)
    voti[u[ok], best[ok]] += 1
    ssum = np.bincount(tt, weights=sc[vis][c], minlength=n * K).reshape(n, K)
    punti[u[ok], best[ok]] += ssum[ok, best[ok]] / np.maximum(cnt[ok, best[ok]], 1)
    pv = pel[vis]
    if pv.any():
        cp = np.bincount(inv[pv], minlength=n)
        nudo[u[(cp * 2 >= tot) & (cp > 0)]] += 1

def lati_comuni(saldati):
    """Coppie di triangoli che hanno un lato in comune (vertici saldati)."""
    nt = len(saldati)
    e = np.sort(np.vstack([saldati[:, [0, 1]], saldati[:, [1, 2]], saldati[:, [2, 0]]]), 1).astype(np.int64)
    fi = np.tile(np.arange(nt), 3)
    k = e[:, 0] * (int(saldati.max()) + 1) + e[:, 1]
    o = np.argsort(k, kind='stable')
    k, fi = k[o], fi[o]
    pr = np.where(k[1:] == k[:-1])[0]
    return fi[pr], fi[pr + 1]


def proposta(visto, voti, nudo, tipi, saldati, giri=3):
    """lab (tipo, «da classificare» = len(tipi), 255 non visto) e sicurezza 0-100, come proposta.py: la pelle prende il più
    alto fra i suoi voti e «nudo»; 3 giri di maggioranza sui lati (2 vicini d'accordo, solo sotto il 60%, mai da o verso 255)."""
    from scipy import sparse
    nt = len(visto)
    v = voti.astype(np.int32)
    PEL = tipi.index('pelle')
    v[:, PEL] = np.maximum(v[:, PEL], nudo)
    DC = len(tipi)
    lab = np.where(v.max(1) > 0, v.argmax(1), DC)
    lab[visto == 0] = NON_VISTO
    sic = np.where(visto > 0, np.round(100 * v.max(1) / np.maximum(visto, 1)), 0).clip(0, 100)
    A, B = lati_comuni(saldati)
    nv = DC + 2
    for _ in range(giri):
        L = lab.copy()
        Lc = np.where(L == NON_VISTO, nv - 1, L)
        cnt = sparse.coo_matrix((np.ones(len(A) * 2), (np.r_[A, B], np.r_[Lc[B], Lc[A]])), shape=(nt, nv)).toarray()[:, :-1]
        best = cnt.argmax(1)
        cambia = (cnt.max(1) >= 2) & (best != L) & (L != NON_VISTO) & (sic < 60)
        lab[cambia] = best[cambia]
    return lab, sic


def decidi(m, visto, voti, nudo, tipi, amm=None, regole=None):
    """Dai voti alla proposta: posizioni ammesse (se c'è lo scheletro), voto per triangolo e maggioranza dei vicini,
    poi il nome alle regioni lungo i solchi. Torna (lab, sicurezza, regioni, triangoli cambiati dalle regioni)."""
    regole = regole or leggi_decisione()
    nt, K = voti.shape
    fuori = np.zeros(nt, np.int16)
    if amm is not None:
        # un tipo vota solo dove può stare (lo spallaccio non sugli addominali); se i voti tolti superano quelli rimasti
        # di molto (decisione.json, ignoto_rapporto) il triangolo è «da classificare», non il tipo che resta per ripiego
        fuori = np.where(amm, 0, voti).max(1).astype(np.int16)
        voti = np.where(amm, voti, 0).astype(np.int16)
    lab, sic = proposta(visto, voti, nudo, tipi, m.saldati)
    pel = tipi.index('pelle')
    ignoto = (np.maximum(voti.max(1), nudo) < regole['ignoto_rapporto'] * fuori) & (lab != NON_VISTO)
    lab[ignoto] = K
    # regioni lungo i solchi e i salti di colore: il nome a ogni regione intera («da classificare» conta come un tipo)
    A, B, lung = regioni.lati_e_lunghezze(m.v, m.saldati, getattr(m, 'unici', None))
    vt = np.zeros((nt, K + 1))
    vt[:, :K] = voti
    vt[:, pel] = np.maximum(vt[:, pel], nudo)
    vt[:, K] = np.where(ignoto, fuori, 0)
    return regioni.regionalizza(m, A, B, lung, lab, sic, vt, visto, amm, NON_VISTO,
                                  regole['regioni'], regole['ammesso_regione'])


def zona_di(fot, zone, ordine):
    """Zona del corpo di ogni triangolo: la prima, nell'ordine della proposta, che lo contiene (255 nessuna)."""
    nomi = [z['nome'] for z in zone]
    zona = np.full(len(fot.C), 255, np.uint8)
    for n in ordine:
        s = foto.dentro(zone[nomi.index(n)], fot.C, fot.H, fot.cx0)
        zona[s & (zona == 255)] = nomi.index(n)
    fuori = np.where(zona == 255)[0]
    if len(fuori):
        # il Banco vuole una zona per ogni faccia (22/12: 6 modelli scartati per zona 255): chi resta fuori da tutti i
        # riquadri va nella zona col riquadro più vicino
        C = fot.C[fuori]
        dist = np.full((len(fuori), len(ordine)), np.inf)
        for j, n in enumerate(ordine):
            for r in [zone[nomi.index(n)]] + zone[nomi.index(n)].get('altri', []):
                z = C[:, 2] / fot.H
                d = np.maximum(np.maximum(r['z'][0] - z, z - r['z'][1]), 0)
                if r.get('x'):
                    x = (C[:, 0] - fot.cx0) / fot.H
                    d = np.hypot(d, np.maximum(np.maximum(r['x'][0] - x, x - r['x'][1]), 0))
                dist[:, j] = np.minimum(dist[:, j], d)
        zona[fuori] = [nomi.index(ordine[j]) for j in dist.argmin(1)]
    return zona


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


def esegui(cartella, motore, programma, avviso=print, lato=foto.LATO, anteprime=False):
    t0 = time.time()
    info = leggi_info(cartella)
    seg, PEZZI = leggi_regole()
    zone = seg['zone']
    m = gltf.carica(info['modello'])
    nt = len(m.t)
    if info.get('nfacce') is not None and int(info['nfacce']) != nt:
        raise ValueError(f'il Banco conta {info["nfacce"]} triangoli, il .glb ne ha {nt}: ordine diverso, scansione annullata')
    tipi = [p['tipo'] for p in PEZZI]
    K = len(tipi)
    parole = [p for t in PEZZI for p in t['parole']]
    tipo_parola = [i for i, t in enumerate(PEZZI) for _ in t['parole']]
    scarta = {i for i, t in enumerate(PEZZI) if t.get('scarta')}
    ammessi = {z['nome']: set(z['pezzi']) for z in zone}
    nomi_zone = [z['nome'] for z in zone]
    conti = (np.zeros(nt, np.int16), np.zeros((nt, K), np.int16), np.zeros((nt, K), np.float32), np.zeros(nt, np.int16))
    # zone: dallo scheletro del Banco se c'è, se no i riquadri di segmenti.json
    pt = scheletro.punti_qui(info.get('scheletro'), m)
    amm = None
    fot = foto.Fotografo(m, zone, lato)
    try:
        if scheletro.basta(pt):
            parte, lato_p, T, _D, _cand, _larg = scheletro.parti(fot.C, pt)
            zona = scheletro.zone_da_parti(parte, lato_p, T, nomi_zone)
            amm = scheletro.ammessi(PEZZI, parte, T)
            avviso(f'posizioni dallo scheletro ({len(pt)} punti)')
        else:
            zona = zona_di(fot, zone, seg.get('ordine_proposta', nomi_zone))
        # le foto restano quelle larghe dei riquadri: OWLv2 riconosce meglio un pezzo col corpo attorno (Vulkaros, 22/12:
        # con le foto tagliate sullo scheletro il busto da solo diventava «mantello» e le braccia «arma»)
        gruppi = {n: fot.triangoli(n) for n in nomi_zone}
        for nome_z, az, el in foto.viste(zone):
            col, idb = fot.foto_di(gruppi.get(nome_z, np.zeros(0, int)), az, el)
            if col is None:
                continue
            im = Image.fromarray(col)
            sel = [(p, ti) for p, ti in zip(parole, tipo_parola) if PEZZI[ti]['tipo'] in ammessi[nome_z]]
            trovati = motore.trova(im, [p for p, _ in sel], SOGLIA) if sel else []
            maschere = motore.ritaglia(im, [b for _l, _s, b in trovati]) if trovati else []
            vota(idb, maschere, [sel[l][1] for l, _s, _b in trovati], [s for _l, s, _b in trovati], scarta, nt, K, conti)
            if anteprime:
                im.save(os.path.join(cartella, f'zon_{nome_z}_{az}_{el}.png'))
    finally:
        fot.libera()
    visto, voti, _punti, nudo = conti
    lab, sic, n_reg, cambiate = decidi(m, visto, voti, nudo, tipi, amm)
    avviso(f'regioni {n_reg}, triangoli cambiati dalle regioni {cambiate}')
    tutti = tipi + ['da_classificare']
    conta = {t: int((lab == i).sum()) for i, t in enumerate(tutti)}
    conta['non_visto'] = int((lab == NON_VISTO).sum())
    with open(info['modello'], 'rb') as f:
        impronta = hashlib.sha1(f.read()).hexdigest()[:16]
    b64 = lambda a: base64.b64encode(a.astype(np.uint8).tobytes()).decode()  # noqa: E731
    nome_prog = f'{programma["codice"]} {programma["versione"]}'
    doc = {'formato': 'pezzi-proposta/1', 'stato': 'da classificare', 'programma': programma, 'tipi': tutti,
           'zone': [z['nome'] for z in zone], 'lati': 'modello', 'facce': nt, 'lab': b64(lab), 'sicurezza': b64(sic), 'zona': b64(zona), 'conta': conta,
           'firma': {'programma': nome_prog, 'parole': hashlib.sha1(json.dumps(tipi).encode()).hexdigest()[:8], 'modello': impronta, 'facce': nt}}
    uscita = os.path.join(cartella, f'{info["chiave"]}.pezzi_proposta.json')
    tmp = uscita + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(doc, f, ensure_ascii=False)
    os.replace(tmp, uscita)
    fatto = {'formato': FORMATO, 'chiave': info['chiave'], 'facce': nt, 'secondi': round(time.time() - t0, 1),
             'dispositivo': getattr(motore, 'dispositivo', None), 'conta': conta, 'proposta': os.path.basename(uscita),
             'metodo': {'scheletro': amm is not None, 'regioni': n_reg, 'cambiate_regioni': cambiate}}
    with open(os.path.join(cartella, 'fatto.json'), 'w', encoding='utf-8') as f:
        json.dump(fatto, f, ensure_ascii=False)
    avviso(f'scansione {info["chiave"]}: {nt} triangoli in {fatto["secondi"]} s')
    return fatto
