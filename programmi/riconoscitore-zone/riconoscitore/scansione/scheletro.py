"""Zone del corpo dallo scheletro del Banco, invece dei riquadri fissi in frazioni d'altezza.

I riquadri di segmenti.json vanno bene su figure snelle; su un corpo largo (Vulkaros, 22/12) petto e addome cadevano
nelle zone «braccio» e prendevano lo spallaccio, con bordi dritti. Con lo scheletro ogni triangolo va alla parte del
corpo più vicina (testa, busto, braccio, gamba) e ha una posizione lungo la sua parte (t): braccio 0 spalla, 1 gomito,
2 polso, 3 fine della mano; gamba 0 anca, 1 ginocchio, 2 caviglia, 3 punta; busto 0 anche, 1 spalle. Si misura solo
in x (sinistra-destra) e in altezza: la profondità dello scheletro dalle foto è la parte meno sicura (Banco, 22/12).

I punti arrivano dal Banco in info.json: {"spazio":"banco", "punti":{nome:[x,y,z]}}, coordinate della scena glTF (Y in
alto) moltiplicate per la scala del Banco (0,01 se il modello è alto più di 20 unità, 0,001 oltre 200, se no 1).
"""
import numpy as np

PARTI = ('testa', 'busto', 'braccio', 'gamba')


def scala_banco(altezza_file):
    return 0.001 if altezza_file > 200 else 0.01 if altezza_file > 20 else 1.0


def punti_qui(sch, m):
    """Punti dello scheletro nelle coordinate del riconoscitore (x, −z, y − base), o {} se non servono."""
    if not sch or not isinstance(sch.get('punti'), dict):
        return {}
    spazio = sch.get('spazio', 'banco')
    s = scala_banco(float(m.v[:, 2].max())) if spazio == 'banco' else 1.0
    out = {}
    for k, p in sch['punti'].items():
        if isinstance(p, (list, tuple)) and len(p) == 3 and all(isinstance(x, (int, float)) for x in p):
            if spazio == 'riconoscitore':      # già qui (prove)
                out[k] = np.array(p, float)
                continue
            x, y, z = (float(c) / s for c in p)
            out[k] = np.array([x, -z, y - m.base])
    return out


def _seg(P, a, b):
    """Distanza 2D (x, altezza) dai centri P al segmento a-b e posizione 0-1 lungo il segmento."""
    a2, b2 = a[[0, 2]], b[[0, 2]]
    d = b2 - a2
    l2 = float(d @ d) + 1e-12
    t = np.clip(((P - a2) @ d) / l2, 0, 1)
    return np.linalg.norm(P - (a2 + t[:, None] * d), axis=1), t


def _dentro_quad(P, q):
    """Distanza 2D fuori dal quadrilatero q (4 punti in ordine), 0 dentro."""
    q2 = [p[[0, 2]] for p in q]
    for i in range(4):
        a, b = q2[i], q2[(i + 1) % 4]
        cr = (b[0] - a[0]) * (P[:, 1] - a[1]) - (b[1] - a[1]) * (P[:, 0] - a[0])
        s = cr >= 0
        if i == 0:
            tutti_pos = s.copy()
            tutti_neg = ~s
        else:
            tutti_pos &= s
            tutti_neg &= ~s
    dentro = tutti_pos | tutti_neg
    dist = np.min([_seg(P, q[i], q[(i + 1) % 4])[0] for i in range(4)], axis=0)
    return np.where(dentro, 0.0, dist)


def basta(pt):
    """Servono almeno spalle e anche dei due lati, gomiti/polsi o ginocchia/caviglie si stimano."""
    return all(k in pt for k in ('spalla_S', 'spalla_D', 'anca_S', 'anca_D'))


def parti(C, pt):
    """Per ogni centro C (n×3): parte (indice in PARTI), lato (−1 x negativa, +1 x positiva, 0 centro), t, distanza,
    e la distanza minima da ognuna delle 7 zone (per le foto larghe)."""
    P = C[:, [0, 2]].astype(np.float64)
    n = len(P)
    sp_S, sp_D, an_S, an_D = pt['spalla_S'], pt['spalla_D'], pt['anca_S'], pt['anca_D']
    collo = (sp_S + sp_D) / 2
    larg = float(np.linalg.norm((sp_S - sp_D)[[0, 2]]))
    # testa: dal collo al centro della testa e oltre
    tes = [pt[k] for k in ('naso', 'orecchio_S', 'orecchio_D', 'cima') if k in pt]
    capo = np.mean(tes, 0) if tes else collo + np.array([0, 0, larg * 0.6])
    capo_alto = capo + (capo - collo) * 0.6
    cand = []   # (distanza, parte, lato, t)
    d, t = _seg(P, collo + (capo - collo) * 0.35, capo_alto)
    cand.append((d, 0, np.zeros(n), t))
    cand.append((_dentro_quad(P, [sp_S, sp_D, an_D, an_S]), 1, np.zeros(n), None))
    for L in ('S', 'D'):
        sp, an = pt['spalla_' + L], pt['anca_' + L]
        go = pt.get('gomito_' + L)
        po = pt.get('polso_' + L)
        if po is None:
            po = sp + (an - sp) * 0.0 + np.array([0, 0, -1]) * np.linalg.norm(an - sp) * 1.1
        if go is None:
            go = (sp + po) / 2
        fine = po + (po - go) * 0.45
        lato = np.sign(sp[0] - collo[0]) or (1 if L == 'S' else -1)
        best_d, best_t = None, None
        for k, (a, b) in enumerate(((sp, go), (go, po), (po, fine))):
            dd, tt = _seg(P, a, b)
            if best_d is None:
                best_d, best_t = dd, tt + k
            else:
                w = dd < best_d
                best_d, best_t = np.where(w, dd, best_d), np.where(w, tt + k, best_t)
        cand.append((best_d, 2, np.full(n, lato), best_t))
        gi = pt.get('ginocchio_' + L)
        ca = pt.get('caviglia_' + L)
        if ca is None:
            ca = np.array([an[0], an[1], 0.05 * float(np.linalg.norm(an - sp))])
        if gi is None:
            gi = (an + ca) / 2
        pu = pt.get('punta_' + L, pt.get('collopiede_' + L))
        if pu is None or abs(pu[2] - ca[2]) > abs(ca[2] - gi[2]):
            pu = np.array([ca[0], ca[1], 0.0])
        if pu[2] > ca[2] - 1e-3:
            pu = np.array([pu[0], pu[1], min(pu[2], ca[2]) - 0.02 * larg])
        best_d, best_t = None, None
        for k, (a, b) in enumerate(((an, gi), (gi, ca), (ca, pu))):
            dd, tt = _seg(P, a, b)
            if best_d is None:
                best_d, best_t = dd, tt + k
            else:
                w = dd < best_d
                best_d, best_t = np.where(w, dd, best_d), np.where(w, tt + k, best_t)
        lato_g = np.sign(an[0] - collo[0]) or (1 if L == 'S' else -1)
        cand.append((best_d, 3, np.full(n, lato_g), best_t))
    D = np.stack([c[0] for c in cand])
    i = D.argmin(0)
    parte = np.array([c[1] for c in cand])[i]
    lato = np.stack([c[2] for c in cand])[i, np.arange(n)]
    T = np.zeros(n)
    for j, c in enumerate(cand):
        if c[3] is not None:
            T[i == j] = c[3][i == j]
    # busto: t = 0 alle anche, 1 alle spalle
    zb = (an_S[2] + an_D[2]) / 2, (sp_S[2] + sp_D[2]) / 2
    b = parte == 1
    T[b] = (C[b, 2] - zb[0]) / max(zb[1] - zb[0], 1e-6)
    # testa: t = 0 al collo, 1 in cima
    return parte, lato, T, D, cand, larg


def zone_da_parti(parte, lato, T, nomi):
    """Indice della zona di segmenti.json (testa, busto, braccio_sx, braccio_dx, mano_sx, mano_dx, gambe)."""
    z = np.full(len(parte), 255, np.uint8)
    idx = {n: i for i, n in enumerate(nomi)}
    z[parte == 0] = idx['testa']
    z[parte == 1] = idx['busto']
    z[parte == 3] = idx['gambe']
    br = parte == 2
    sx = lato < 0
    z[br & sx & (T < 2)] = idx['braccio_sx']
    z[br & ~sx & (T < 2)] = idx['braccio_dx']
    z[br & sx & (T >= 2)] = idx['mano_sx']
    z[br & ~sx & (T >= 2)] = idx['mano_dx']
    return z


def ammessi(PEZZI, parte, T):
    """Maschera n×K: il tipo k è ammesso lì? Regole «dove» di pezzi.json: [[parte, t_min, t_max], …]; senza «dove»
    il tipo è ammesso ovunque."""
    n, K = len(parte), len(PEZZI)
    A = np.ones((n, K), bool)
    for k, p in enumerate(PEZZI):
        dove = p.get('dove')
        if not dove:
            continue
        ok = np.zeros(n, bool)
        for nome, t0, t1 in dove:
            ok |= (parte == PARTI.index(nome)) & (T >= t0) & (T <= t1)
        A[:, k] = ok
    return A


def gruppi_foto(cand, H, nomi, margine=0.05):
    """Triangoli di ogni zona per le foto: quelli della zona più quelli entro `margine`·altezza dal suo confine, così un
    pezzo a cavallo (lo spallaccio fra braccio e busto) resta intero in almeno una foto. {nome zona: indici}."""
    D = np.stack([c[0] for c in cand])
    vicino = D <= D.min(0) + margine * H
    out = {'testa': np.where(vicino[0])[0], 'busto': np.where(vicino[1])[0], 'gambe': np.where(vicino[3] | vicino[5])[0]}
    for j in (2, 4):
        d, _p, lato, T = cand[j]
        nome = 'sx' if lato[0] < 0 else 'dx'
        out['braccio_' + nome] = np.where(vicino[j] & (T < 2.2))[0]
        out['mano_' + nome] = np.where(vicino[j] & (T > 1.7))[0]
    return {n: out[n] for n in nomi if n in out}
