"""Un lavoro del riconoscitore: le foto di un modello preparate dal Banco → zone per ogni triangolo.

Cartella di un lavoro (la prepara il Banco, `<cartella del modello>/_zone/<chiave>/`):
  info.json        {"LATO": 1024, "angoli": [0, 45, ...], "nfacce": N, "chiave": "...", "modello": "...",
                    "viste": [{"nome": "mano_S_1", "peso": 2, "cerca": ["ZON-0002"], "lato": 512}]}   ← «viste» è facoltativo
  col_<vista>.png  foto a colori
  id_<vista>.bin   numeri di faccia, uint32 per pixel (0 = sfondo, i+1 = triangolo i della base)

Metodo validato su Ivorae (thread del Banco, 20/12/2026), con le correzioni decise lì:
  1. per ogni foto OWLv2 cerca le parole delle famiglie e dà riquadri con punteggio;
  2. SAM ritaglia ogni riquadro; dove due zone si sovrappongono vince la più piccola (è la più precisa);
  3. ogni triangolo prende i voti delle foto in cui si vede (peso della foto), e vince la famiglia più votata;
     una famiglia con «quota» (la pelle) vince già con quella parte dei voti;
  4. un pixel che nessuna zona copre NON vota (prima votava «vestito»): se un triangolo visto non ha voti è «non so»;
  5. le voci «piccole» (mani, piedi, viso, collo) usano una soglia più bassa;
  6. se il lavoro ha facce.bin (uint32, 3 vertici saldati per triangolo, nell'ordine della base), come nella pagina del
     Banco: riempimento dei non visti, 3 giri di maggioranza sui vicini per lati, poi per le famiglie con «isole_min» le
     isole piccole e staccate dalla più grande diventano «non so». I non visti restano 0.
"""
import json
import os
import time

import numpy as np
from PIL import Image

NON_VISTO = 0
NON_SO = 1
PRIMA_FAMIGLIA = 2  # lab = PRIMA_FAMIGLIA + indice della famiglia


def leggi_famiglie(percorso):
    with open(percorso, encoding='utf-8') as f:
        d = json.load(f)
    voci = []
    for fi, fam in enumerate(d['famiglie']):
        for v in fam['voci']:
            voci.append({**v, 'famiglia': fi, 'piccola': bool(v.get('piccola'))})
    codici = [v['codice'] for v in voci]
    if len(set(codici)) != len(codici):
        raise ValueError('famiglie.json: codici ZON ripetuti')
    return d, voci


def chiave_di(nome):
    """Stessa regola del Banco (chiaveDi in app.js): minuscole, niente estensione, solo [a-z0-9_]."""
    import re
    s = re.sub(r'\.[a-z0-9]+$', '', (nome or 'modello').lower())
    return re.sub(r'^_|_$', '', re.sub(r'[^a-z0-9]+', '_', s))


def leggi_lavoro(cartella):
    with open(os.path.join(cartella, 'info.json'), encoding='utf-8') as f:
        info = json.load(f)
    L = int(info.get('LATO', 1024))
    if info.get('viste'):
        viste = [{'nome': str(v['nome']), 'lato': int(v.get('lato', L)), 'peso': float(v.get('peso', 1)),
                  'cerca': set(v['cerca']) if v.get('cerca') else None} for v in info['viste']]
    else:
        viste = [{'nome': str(a), 'lato': L, 'peso': 1.0, 'cerca': None} for a in info['angoli']]
    # il .banco.json sta accanto al modello: <cartella del modello>/_zone/<chiave>/ → <cartella del modello>/<chiave>.banco.json
    su = os.path.dirname(os.path.normpath(cartella))
    nome_cartella = os.path.basename(os.path.normpath(cartella)) if os.path.basename(su) == '_zone' else None
    chiave = info.get('chiave') or nome_cartella or chiave_di(info.get('modello') or os.path.basename(os.path.normpath(cartella)))
    base = os.path.dirname(su) if os.path.basename(su) == '_zone' else su
    banco = info.get('banco') or os.path.join(base, chiave + '.banco.json')
    return {'cartella': cartella, 'info': info, 'viste': viste, 'nfacce': int(info['nfacce']), 'chiave': chiave,
            'modello': info.get('modello'), 'banco': banco}


def impronta(lav, famiglie_versione, versione):
    """Cambia se cambiano le foto, le famiglie o il metodo delle zone (METODO_ZONE, non la versione del programma): serve alla serie per non rifare il lavoro già fatto."""
    import hashlib
    h = hashlib.sha1(f'{versione}|{famiglie_versione}'.encode())
    for nome in sorted(os.listdir(lav['cartella'])):
        if nome in ('info.json', 'facce.bin') or nome.startswith(('col_', 'id_')):
            st = os.stat(os.path.join(lav['cartella'], nome))
            h.update(f'{nome}|{st.st_size}|{int(st.st_mtime)}'.encode())
    return h.hexdigest()[:16]


def carica_vista(cartella, v):
    col = Image.open(os.path.join(cartella, f'col_{v["nome"]}.png')).convert('RGB')
    L = v['lato']
    ID = np.fromfile(os.path.join(cartella, f'id_{v["nome"]}.bin'), dtype=np.uint32)
    if ID.size != L * L:
        raise ValueError(f'id_{v["nome"]}.bin: {ID.size} pixel, attesi {L}×{L}')
    return col, ID.reshape(L, L)


def inquadra(ID, margine=1.08):
    """Quadrato attorno al modello nella foto (come il validato): il riconoscitore lavora su un ritaglio 960×960."""
    ys, xs = np.nonzero(ID)
    if ys.size == 0:
        return None
    y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
    lato = max(8, int(max(y1 - y0, x1 - x0) * margine))
    cy, cx = (y0 + y1) // 2, (x0 + x1) // 2
    return (int(cx - lato // 2), int(cy - lato // 2), int(cx - lato // 2 + lato), int(cy - lato // 2 + lato)), lato


def rileva_vista(motore, col, ID, voci, soglia, soglia_piccole, cerca=None, lato_lavoro=960):
    """Zone trovate in una foto: [(indice voce, punteggio, riquadro in pixel della foto, maschera L×L)]."""
    L = ID.shape[0]
    q = inquadra(ID)
    if q is None:
        return []
    bx, lato = q
    usate = [i for i, v in enumerate(voci) if cerca is None or v['codice'] in cerca]
    if not usate:
        return []
    crop = col.crop(bx).resize((lato_lavoro, lato_lavoro), Image.BICUBIC)
    trovate = motore.trova(crop, [voci[i]['parola'] for i in usate], min(soglia, soglia_piccole))
    det = []
    for k, punti, box in trovate:
        i = usate[k]
        if punti >= (soglia_piccole if voci[i]['piccola'] else soglia):
            det.append((i, float(punti), [float(x) for x in box]))
    det.sort(key=lambda d: -d[1])
    if not det:
        return []
    maschere = motore.ritaglia(crop, [d[2] for d in det])
    sc = lato / lato_lavoro
    out = []
    for (i, punti, box), m in zip(det, maschere):
        mm = np.array(Image.fromarray(m.astype(np.uint8) * 255).resize((lato, lato), Image.NEAREST)) > 127
        full = np.zeros((L, L), bool)
        X0, Y0 = bx[0], bx[1]
        sx0, sy0 = max(0, -X0), max(0, -Y0)
        ex, ey = min(lato, L - X0), min(lato, L - Y0)
        if ex > sx0 and ey > sy0:
            full[Y0 + sy0:Y0 + ey, X0 + sx0:X0 + ex] = mm[sy0:ey, sx0:ex]
        rq = [round(v * sc + o) for v, o in zip(box, (X0, Y0, X0, Y0))]
        out.append((i, round(punti, 3), rq, full))
    return out


def voti_vista(ID, zone, nvoci):
    """Per ogni pixel la zona più piccola che lo copre; restituisce (indici faccia, indice voce) dei pixel coperti."""
    L = ID.shape[0]
    area = np.full((L, L), np.inf)
    voce = np.full((L, L), -1, np.int32)
    for i, _p, _r, m in zone:
        ar = m.sum()
        if ar == 0:
            continue
        meglio = m & (ar < area)
        area[meglio] = ar
        voce[meglio] = i
    vis = ID > 0
    cop = vis & (voce >= 0)
    return ID[vis].astype(np.int64), ID[cop].astype(np.int64), voce[cop]


def decidi(voti_fam, viste_faccia, famiglie):
    """voti_fam: (nfam, N+1) pesi; viste_faccia: (N+1) quante foto vedono la faccia. → lab uint8 per faccia 1..N."""
    tot = voti_fam.sum(axis=0)
    lab = np.full(voti_fam.shape[1], NON_SO, np.uint8)
    lab[viste_faccia == 0] = NON_VISTO
    con_voti = (tot > 0) & (viste_faccia > 0)
    migliore = np.argmax(voti_fam, axis=0)
    lab[con_voti] = PRIMA_FAMIGLIA + migliore[con_voti]
    # famiglie con quota, in ordine: vincono già con quella parte dei voti
    for fi in reversed(range(len(famiglie))):
        q = famiglie[fi].get('quota')
        if q is None:
            continue
        ok = con_voti & (voti_fam[fi] > 0) & (voti_fam[fi] >= q * tot)
        lab[ok] = PRIMA_FAMIGLIA + fi
    return lab[1:]


def lati_comuni(facce):
    """Coppie (a, b) di triangoli che hanno un lato in comune (vertici saldati)."""
    t = facce.astype(np.int64)
    n = t.shape[0]
    lati = np.concatenate([np.sort(t[:, [0, 1]], 1), np.sort(t[:, [1, 2]], 1), np.sort(t[:, [2, 0]], 1)])
    chi = np.tile(np.arange(n), 3)
    k = lati[:, 0] * (int(t.max()) + 1) + lati[:, 1]
    o = np.argsort(k, kind='stable')
    k, chi = k[o], chi[o]
    uguali = k[1:] == k[:-1]
    return chi[:-1][uguali], chi[1:][uguali]


def riempi(lab, a, b, nfam, giri=8):
    """Come riempiBuchi del Banco: i triangoli non visti prendono la famiglia più presente fra i vicini, fino a 8 giri.
    Serve solo a unire le isole: i non visti piccoli fra due triangoli di pelle non devono spezzarla."""
    lab = lab.copy()
    A, B = np.concatenate([a, b]), np.concatenate([b, a])
    for _ in range(giri):
        vuoti = lab[A] == NON_VISTO
        da = lab[B] >= PRIMA_FAMIGLIA
        sel = vuoti & da
        if not sel.any():
            break
        conta = np.zeros((lab.size, nfam), np.int32)
        np.add.at(conta, (A[sel], lab[B[sel]].astype(np.int64) - PRIMA_FAMIGLIA), 1)
        chi = np.nonzero(conta.sum(1) > 0)[0]
        lab[chi] = PRIMA_FAMIGLIA + np.argmax(conta[chi], 1)
    return lab


def componenti(scelte, a, b, n):
    """Etichetta di componente (unione per lati) per ogni indice di `scelte`."""
    dentro = np.zeros(n, bool)
    dentro[scelte] = True
    m = dentro[a] & dentro[b]
    pos = np.full(n, -1, np.int64)
    pos[scelte] = np.arange(scelte.size)
    padre = list(range(scelte.size))

    def radice(x):
        while padre[x] != x:
            padre[x] = padre[padre[x]]
            x = padre[x]
        return x
    for x, y in zip(pos[a[m]].tolist(), pos[b[m]].tolist()):
        rx, ry = radice(x), radice(y)
        if rx != ry:
            padre[rx] = ry
    return np.array([radice(x) for x in range(scelte.size)], np.int64)


def vicini3(a, b, n):
    """Fino a 3 vicini per lato di ogni triangolo (−1 se mancano)."""
    A, B = np.concatenate([a, b]), np.concatenate([b, a])
    o = np.argsort(A, kind='stable')
    A, B = A[o], B[o]
    primo = np.searchsorted(A, A, side='left')
    rango = np.arange(A.size) - primo
    V = np.full((n, 3), -1, np.int64)
    ok = rango < 3
    V[A[ok], rango[ok]] = B[ok]
    return V


def maggioranza(lab, V, giri=3):
    """Come la pagina del Banco: una faccia prende l'etichetta su cui almeno 2 dei suoi 3 vicini sono d'accordo, se è
    diversa dalla sua; ogni giro legge le etichette di partenza del giro. Mai verso «non visto»."""
    lab = lab.copy()
    for _ in range(giri):
        e = np.where(V >= 0, lab[np.maximum(V, 0)].astype(np.int16), -1)
        c = np.where((e[:, 0] >= 0) & (e[:, 0] == e[:, 1]), e[:, 0],
            np.where((e[:, 0] >= 0) & (e[:, 0] == e[:, 2]), e[:, 0],
            np.where((e[:, 1] >= 0) & (e[:, 1] == e[:, 2]), e[:, 1], -1)))
        cambia = (c > NON_VISTO) & (c != lab)
        if not cambia.any():
            break
        lab[cambia] = c[cambia]
    return lab


def rifinisci(lab, facce, famiglie):
    """Ultimo passo, sui lati in comune (facce.bin): riempimento dei non visti, 3 giri di maggioranza, taglio delle isole
    piccole. Cambia solo i triangoli visti: i non visti restano 0 nel risultato. Restituisce (cambiate, isole tolte)."""
    a, b = lati_comuni(facce)
    visti = lab != NON_VISTO
    pieno = maggioranza(riempi(lab, a, b, len(famiglie)), vicini3(a, b, lab.size))
    cambiate = int((visti & (pieno != lab)).sum())
    lab[visti] = pieno[visti]
    tolte = 0
    for fi, fam in enumerate(famiglie):
        q = fam.get('isole_min')
        if not q:
            continue
        scelte = np.nonzero(pieno == PRIMA_FAMIGLIA + fi)[0]
        if scelte.size == 0:
            continue
        _u, inv, conta = np.unique(componenti(scelte, a, b, lab.size), return_inverse=True, return_counts=True)
        piccole = (conta < q * scelte.size) & (conta != conta.max())
        via = scelte[piccole[inv]]
        via = via[lab[via] == PRIMA_FAMIGLIA + fi]
        lab[via] = NON_SO
        tolte += int(via.size)
    return cambiate, tolte


def esegui(lav, motore, fam_doc, voci, impostazioni, anteprime=True, avviso=print):
    t0 = time.time()
    N = lav['nfacce']
    famiglie = fam_doc['famiglie']
    nf = len(famiglie)
    voti_fam = np.zeros((nf, N + 1), np.float64)
    voti_voce = np.zeros((len(voci), N + 1), np.float32)
    viste_faccia = np.zeros(N + 1, np.int32)
    fam_di = np.array([v['famiglia'] for v in voci], np.int64)
    rapporto = []
    for v in lav['viste']:
        col, ID = carica_vista(lav['cartella'], v)
        if ID.max() > N:
            raise ValueError(f'vista {v["nome"]}: numero di faccia {int(ID.max())} oltre nfacce {N}')
        zone = rileva_vista(motore, col, ID, voci, impostazioni['soglia'], impostazioni['soglia_piccole'], v['cerca'])
        facce_viste, facce, vv = voti_vista(ID, zone, len(voci))
        np.add.at(viste_faccia, np.unique(facce_viste), 1)
        np.add.at(voti_fam, (fam_di[vv], facce), v['peso'])
        np.add.at(voti_voce, (vv, facce), v['peso'])
        rapporto.append({'vista': v['nome'], 'peso': v['peso'],
                         'trovate': [{'codice': voci[i]['codice'], 'punteggio': p, 'riquadro': r} for i, p, r, _m in zone]})
        avviso(f'  vista {v["nome"]}: {len(zone)} zone')
    lab = decidi(voti_fam, viste_faccia, famiglie)
    isole_tolte = cambiate = None
    pf = os.path.join(lav['cartella'], 'facce.bin')
    if os.path.exists(pf):
        facce = np.fromfile(pf, dtype=np.uint32)
        if facce.size != 3 * N:
            raise ValueError(f'facce.bin: {facce.size // 3} triangoli, attesi {N}')
        cambiate, isole_tolte = rifinisci(lab, facce.reshape(N, 3), famiglie)
        avviso(f'  maggioranza: {cambiate} facce cambiate · isole piccole tolte: {isole_tolte}')
    if anteprime:
        for v in lav['viste']:
            col, ID = carica_vista(lav['cartella'], v)
            salva_anteprima(lav['cartella'], v['nome'], col, ID, lab, nf)
    voce = (np.argmax(voti_voce, axis=0) + 1).astype(np.uint16)
    voce[voti_voce.sum(axis=0) == 0] = 0
    conta = {'non_viste': int((lab == NON_VISTO).sum()), 'non_so': int((lab == NON_SO).sum()), 'cambiate_maggioranza': cambiate, 'isole_tolte': isole_tolte}
    for fi, fam in enumerate(famiglie):
        conta[fam['codice']] = int((lab == PRIMA_FAMIGLIA + fi).sum())
    return {'lab': lab, 'voce': voce[1:], 'conta': conta, 'viste': rapporto, 'secondi': round(time.time() - t0, 1)}


COLORI = [(255, 40, 60), (40, 90, 255), (40, 200, 90), (240, 180, 30), (170, 60, 220), (30, 200, 210)]


def salva_anteprima(cartella, nome, col, ID, lab, nfam):
    """vot_<vista>.png: ogni pixel col risultato FINALE del suo triangolo (rosso pelle, blu vestito…, grigio non so)."""
    im = np.array(col).astype(float)
    vis = ID > 0
    L = np.zeros(ID.shape, np.uint8)
    L[vis] = lab[ID[vis].astype(np.int64) - 1]
    for fi in range(nfam):
        sel = L == PRIMA_FAMIGLIA + fi
        im[sel] = im[sel] * 0.45 + np.array(COLORI[fi % len(COLORI)]) * 0.55
    sel = vis & (L == NON_SO)
    im[sel] = im[sel] * 0.3 + np.array([90, 90, 90]) * 0.7
    Image.fromarray(im.astype(np.uint8)).save(os.path.join(cartella, f'vot_{nome}.png'))
