# Facce del muro per tipo (scheda delle variabili ricerca-reale/schede-variabili/muro.json): pietrame, pietra a corsi,
# conci, mattoni, graticcio, terra cruda, tronchi; poi finiture, parti, superfici e decori come strati sopra la faccia.
# Ogni funzione lavora su una griglia U (lungo) × V (alto) in metri e restituisce profondità (verso chi guarda) e colore.
# I numeri d'uso (colori, misure delle parti) stanno in regole/muro.json, voce «facce»: qui solo la struttura.
import math
import numpy as np
from scipy.ndimage import gaussian_filter, zoom
from muro import vrum, smooth, lin, faccia

DU = 0.0045     # passo della griglia: lo fissa muro.py, uguale per tutte le facce


def vrum_a(shape, cu, cv, seme):
    """Rumore a valori stirato: celle cu × cv pixel (fibra del legno lungo un asse)."""
    r = np.random.default_rng(seme); g = r.normal(size=(shape[0] // cu + 3, shape[1] // cv + 3))
    z = zoom(g, (cu, cv), order=3)[:shape[0], :shape[1]]; return z / (z.std() + 1e-9)


def finestra(U, V, cx, cy, rad):
    """Fetta della griglia attorno a (cx, cy) e coordinate locali: per stampare foglie, segni, buche."""
    du = U[1, 0] - U[0, 0]; nx, ny = U.shape
    i0, i1 = max(0, int((cx - rad) / du)), min(nx, int((cx + rad) / du) + 2)
    j0, j1 = max(0, int((cy - rad) / du)), min(ny, int((cy + rad) / du) + 2)
    if i0 >= i1 or j0 >= j1: return None, None, None
    sl = (slice(i0, i1), slice(j0, j1)); return sl, U[sl] - cx, V[sl] - cy


def incidi(U, V, dep, col, linee, prof=0.0018, larg=0.0016, schiarisci=1.25):
    """Segni incisi (graffiti, segni di cava): spezzate [(x0,y0,x1,y1), ...]."""
    for x0, y0, x1, y1 in linee:
        n = max(2, int(math.hypot(x1 - x0, y1 - y0) / 0.0015))
        for t in np.linspace(0, 1, n):
            sl, a, b = finestra(U, V, x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, larg * 2)
            if sl is None: continue
            m = (a * a + b * b) < larg * larg
            dep[sl] = np.where(m, np.minimum(dep[sl], dep[sl] - prof * 0.6), dep[sl])
            col[sl] = np.where(m[..., None], np.minimum(col[sl] * schiarisci, 1), col[sl])


# ---------------------------------------------------------------- tipi: corsi di pezzi tagliati (mattoni, conci, spina)
def filari(U, V, righe):
    """Corsi orizzontali di pezzi: righe = [(z0, h, bordi_x, segni_alterni, inclinazione)].
    Restituisce indice del pezzo, distanza dal bordo in metri e il segno alterno (es. mattone di testa)."""
    pid = np.zeros(U.shape, int); bd = np.zeros(U.shape); alt = np.zeros(U.shape, bool); base = 0
    zs = np.array([z for z, *_ in righe] + [righe[-1][0] + righe[-1][1]])
    k = np.clip(np.searchsorted(zs, V, side="right") - 1, 0, len(righe) - 1)
    for i, (z0, h, xs, fl, inc) in enumerate(righe):
        m = k == i
        if not m.any(): continue
        u = U[m] + inc * (V[m] - z0); s = np.clip(np.searchsorted(xs, u, side="right") - 1, 0, len(xs) - 2)
        c = 1 / math.sqrt(1 + inc * inc)
        pid[m] = base + s; base += len(xs)
        bd[m] = np.minimum.reduce([V[m] - z0, z0 + h - V[m], (u - xs[s]) * c, (xs[s + 1] - u) * c])
        alt[m] = np.asarray(fl, bool)[s]
    return pid, bd, alt


def _riga(r, L, lunghezze, scarto, gioco=0.0):
    """Bordi di una riga di pezzi che copre [0, L]: lunghezze che si ripetono, partenza spostata di «scarto»."""
    xs, fl = [-scarto], []; i = 0
    while xs[-1] < L + 0.05:
        ln, testa = lunghezze[i % len(lunghezze)]; xs.append(xs[-1] + ln * (1 + r.normal(0, gioco))); fl.append(testa); i += 1
    return np.array(xs), fl


def righe_mattoni(r, L, H, app, F):
    """Apparecchi dei mattoni (giunto compreso nel modulo): a fascia, gotico (fiammingo), inglese."""
    S = r.uniform(*F["mattone_lungo"]); T = r.uniform(*F["mattone_testa"]); hb = r.uniform(*F["mattone_alto"])
    righe, z, i = [], -r.uniform(0, hb * 0.5), 0
    s0 = r.uniform(0, S)
    while z < H + 0.01:
        if app == "mattoni_gotico":
            lung, sc = ([(S, 0), (T, 1)], s0) if i % 2 == 0 else ([(T, 1), (S, 0)], s0 + S / 2 - T / 2 + (S + T))
        elif app == "mattoni_inglese":
            lung, sc = ([(S, 0)], s0) if i % 2 == 0 else ([(T, 1)], s0 + T / 2)
        else:
            lung, sc = [(S, 0)], s0 + (S / 2 if i % 2 else 0)
        xs, fl = _riga(r, L, lung, sc % (S + T) + 0.02, 0.012); righe.append((z, hb, xs, fl, 0.0)); z += hb; i += 1
    return righe, {"mattone_lungo": round(S, 3), "mattone_alto": round(hb, 3), "mattone_testa": round(T, 3)}


def righe_conci(r, L, H, alterni, F):
    righe, z, i = [], -r.uniform(0, 0.1), 0
    while z < H + 0.01:
        h = r.uniform(*F["concio_alto"]) * ((1.0 if i % 2 == 0 else 0.62) if alterni else 1.0)
        xs, fl = [-r.uniform(0, 0.4)], []
        while xs[-1] < L + 0.05: xs.append(xs[-1] + h * r.uniform(*F["concio_lungo_su_alto"])); fl.append(0)
        righe.append((z, h, np.array(xs), fl, 0.0)); z += h; i += 1
    return righe


def righe_spina(r, L, H, F):
    """Opera a spina di pesce: corsi di pietre sottili inclinate a 45°, verso alterno, separati da corsi piatti."""
    righe, z, i = [], -0.02, 0
    while z < H + 0.01:
        if i % 2 == 0:
            h = r.uniform(*F["spina_alto"]); inc = 1.0 if (i // 2) % 2 == 0 else -1.0
            xs = [-h - 0.1]
            while xs[-1] < L + h + 0.1: xs.append(xs[-1] + r.uniform(*F["spina_passo"]))
            righe.append((z, h, np.array(xs), [0] * (len(xs) - 1), inc))
        else:
            h = r.uniform(*F["spina_piatto"]); xs = [-r.uniform(0, 0.3)]
            while xs[-1] < L + 0.05: xs.append(xs[-1] + r.uniform(0.25, 0.6))
            righe.append((z, h, np.array(xs), [1] * (len(xs) - 1), 0.0))
        z += h; i += 1
    return righe


def pezzi(U, V, seme, mat, righe, giunto, rilievo, smusso, ruvido=0.0):
    """Superficie dai corsi: tessere del pavimento (malta, smusso, piani storti) + ruvidità della pietra."""
    from pavimento import tessere
    pid, bd, alt = filari(U, V, righe)
    z = np.zeros(U.shape)
    dep, col = tessere(U, V, seme, mat, pid, bd, alt, giunto, z, 0.0, rilievo=rilievo, smusso=smusso)
    if ruvido:
        r = np.random.default_rng(seme + 7); n = pid.max() + 1
        dep = dep + ruvido * (0.6 * vrum(U.shape, 9, seme + 8) + 0.4 * vrum(U.shape, 3, seme + 9)) * smooth(giunto, giunto + 0.01, bd) \
              + r.normal(0, ruvido * 1.5, n)[pid] * smooth(giunto, giunto + 0.02, bd)
    gm = 1 - smooth(giunto, giunto + smusso, bd)
    return dep, col, {"giunto": gm, "pid": pid, "bd": bd}


# ---------------------------------------------------------------- graticcio: travi e riempimento
def travi(U, V, segmenti, legno, seme, scurito, F):
    """Travi diritte come strisce in rilievo: fibra lungo l'asse, spigoli smussati, fessure. segmenti =
    [(x0, y0, x1, y1, largo)] in ordine di disegno (le ultime coprono le prime)."""
    r = np.random.default_rng(seme)
    m = np.zeros(U.shape, bool); lungo = np.zeros(U.shape); trav = np.zeros(U.shape); lw = np.ones(U.shape); idt = np.zeros(U.shape, int)
    for k, (x0, y0, x1, y1, w) in enumerate(segmenti):
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; ln = math.hypot(x1 - x0, y1 - y0); rad = ln / 2 + w
        sl, a, b = finestra(U, V, cx, cy, rad)
        if sl is None: continue
        dx, dy = (x1 - x0) / ln, (y1 - y0) / ln
        t = a * dx + b * dy; d = -a * dy + b * dx
        bordo_irr = 0.003 * np.sin(t * 7.0 + k) + 0.002 * np.sin(t * 23.0 + 2 * k)
        dentro = (np.abs(d) < w / 2 + bordo_irr) & (np.abs(t) < ln / 2)
        m[sl] |= dentro; lungo[sl] = np.where(dentro, t + 10 * k, lungo[sl]); trav[sl] = np.where(dentro, d, trav[sl])
        lw[sl] = np.where(dentro, w, lw[sl]); idt[sl] = np.where(dentro, k, idt[sl])
    c = legno["colori"]; base, vena = lin(np.array(c["base"])), lin(np.array(c["vena"]))
    passo = 0.004 + 0.004 * r.random(len(segmenti) + 1)[idt]
    fibra = np.sin(2 * math.pi * (trav + 0.003 * np.sin(lungo * 2.3) + 0.002 * vrum(U.shape, 25, seme + 1)) / passo)
    fibra = smooth(0.3, 1.0, fibra) * legno.get("contrasto_vena", 0.5)
    fessura = smooth(2.3, 2.9, vrum_a(U.shape, 70, 2, seme + 2)) * smooth(0.15, 0.3, 0.5 - np.abs(trav) / lw)
    orlo = smooth(0.0, 0.014, lw / 2 - np.abs(trav))
    dep = F["travi_rilievo"] * orlo + 0.0035 * (1 - (2 * trav / lw) ** 2) - 0.001 * fibra - 0.004 * fessura + 0.0006 * vrum(U.shape, 6, seme + 3)
    tono = (0.85 + 0.3 * r.random(len(segmenti) + 1))[idt][..., None]
    col = (base * (1 - fibra[..., None]) + vena * fibra[..., None]) * tono * scurito
    col = col * (1 - 0.6 * fessura[..., None]) * (0.75 + 0.25 * orlo[..., None])
    return m, dep, col


def segmenti_graticcio(r, L, H, app, hz, F):
    bw = r.uniform(*F["trave_larga"]); seg_b, seg_r, seg_p, seg_o = [], [], [], []
    passo = r.uniform(*F["passo_montanti"][app]); n = max(2, round((L - bw) / passo))
    xs = np.linspace(bw / 2, L - bw / 2, n + 1); xs[1:-1] += r.normal(0, 0.03, n - 1)
    z0, z1 = hz + bw / 2, H - bw / 2; zr = hz + bw + (H - hz - 2 * bw) * r.uniform(0.42, 0.58)
    seg_o += [(-0.05, z0, L + 0.05, z0, bw * 1.05), (-0.05, z1, L + 0.05, z1, bw)]
    for x in xs: seg_p.append((x, z0, x, z1, bw * (1.0 if x in (xs[0], xs[-1]) else 0.88)))
    if app != "graticcio_stecche_fitte": seg_r.append((0, zr, L, zr, bw * 0.8))
    if app == "graticcio_maglia_quadra":           # saette nelle campate di testa
        a, b_ = xs[0], xs[1]; seg_b += [(a, z0, b_, zr, bw * 0.75), (xs[-1], z0, xs[-2], zr, bw * 0.75)]
        seg_b += [(b_, zr, a, z1, bw * 0.7), (xs[-2], zr, xs[-1], z1, bw * 0.7)]
    elif app == "graticcio_decorato":              # croci di Sant'Andrea sotto, spina sopra
        for a, b_ in zip(xs[:-1], xs[1:]):
            seg_b += [(a, z0, b_, zr, bw * 0.6), (b_, z0, a, zr, bw * 0.6)]
        for k, (a, b_) in enumerate(zip(xs[:-1], xs[1:])):
            seg_b.append((a, zr, b_, z1, bw * 0.6) if k % 2 == 0 else (b_, zr, a, z1, bw * 0.6))
    else:                                           # stecche fitte: una sola saetta lunga
        k = max(1, n // 3); seg_b.append((xs[0], z0, xs[k], z1, bw * 0.7))
    return seg_b + seg_r + seg_p + seg_o, bw, zr


def graticcio(U, V, L, H, seme, app, legno, riemp, P, F):
    r = np.random.default_rng(seme); hz = r.uniform(*F["zoccolo_graticcio"])
    segs, bw, zr = segmenti_graticcio(r, L, H, app, hz, F)
    m, tdep, tcol = travi(U, V, segs, legno, seme + 1, r.uniform(*F["legno_scurito"]), F)
    rdep = -0.006 + 0.0025 * vrum(U.shape, 35, seme + 2) + 0.0008 * vrum(U.shape, 6, seme + 3)
    rcol = lin(np.array(riemp)) * (0.9 + 0.1 * vrum(U.shape, 20, seme + 4))[..., None]
    sporco = smooth(0.05, 0.0, _dist_maschera(m)) * 0.25                    # sporco lungo le travi
    rcol = rcol * (1 - sporco[..., None])
    sU, sV = U, V
    pdep, pcol = faccia(L, H, seme + 5, P, du=float(U[1, 0] - U[0, 0]))[2:]    # zoccolo in pietra
    zoc = sV < hz
    dep = np.where(m, tdep, np.where(zoc, pdep + 0.012, rdep)); col = np.where(m[..., None], tcol, np.where(zoc[..., None], pcol, rcol))
    giunto = np.where(m | zoc, 0.0, 0.3)
    return dep, col, {"giunto": giunto, "zoccolo": hz, "trave": bw, "travi": m, "riempimento": ~(m | zoc)}


def _dist_maschera(m):
    from scipy.ndimage import distance_transform_edt
    return distance_transform_edt(~m) * 0.0045


# ---------------------------------------------------------------- terra cruda e tronchi
def terra_cruda(U, V, seme, mat, F):
    r = np.random.default_rng(seme); lev = r.uniform(*F["terra_levata"]); cass = r.uniform(*F["terra_cassero"])
    z = V / lev; kz = np.floor(z); fz = z - kz
    off = r.uniform(0, cass, int(V.max() / lev) + 3)[kz.astype(int)]
    fx = ((U + off) / cass) % 1.0
    solco = np.exp(-((np.minimum(fz, 1 - fz) * lev) / 0.006) ** 2) + 0.6 * np.exp(-((np.minimum(fx, 1 - fx) * cass) / 0.005) ** 2)
    strati = np.sin(2 * math.pi * V / r.uniform(0.08, 0.12) + 0.6 * vrum(U.shape, 50, seme + 1))
    eros = smooth(0.5, 0.0, V) * np.clip(vrum(U.shape, 5, seme + 2), 0, None)
    dep = 0.004 * vrum(U.shape, 45, seme + 3) + 0.0015 * vrum(U.shape, 8, seme + 4) - 0.004 * solco - 0.006 * eros + 0.0008 * strati
    sassi = smooth(2.2, 2.6, vrum(U.shape, 3, seme + 5))
    dep = dep + 0.003 * sassi
    t = lin(np.array(mat["tinte"])); tt = t[r.integers(0, len(t), int(V.max() / lev) + 3)][kz.astype(int)]
    col = tt * (1 + mat.get("grana", 0.1) * vrum(U.shape, 7, seme + 6) + 0.05 * strati)[..., None]
    col = col * (1 - 0.35 * solco[..., None]) * (1 - 0.15 * eros[..., None])
    col = np.where(sassi[..., None] > 0.5, lin((0.55, 0.52, 0.47)) * (0.8 + 0.3 * vrum(U.shape, 2, seme + 7))[..., None], col)
    return dep, col, {"giunto": 0.4 * solco}


def tronchi(U, V, seme, legno, F, sfasa=0.0):
    r = np.random.default_rng(seme); righe = []; z = -sfasa
    while z < V.max() + 0.05:
        d = r.uniform(*F["tronco_diametro"]); righe.append((z + d / 2, d / 2)); z += d * 0.9
    zc = np.array([a for a, _ in righe]); rr = np.array([b for _, b in righe])
    k = np.clip(np.searchsorted(zc, V), 0, len(zc) - 1); k2 = np.clip(k - 1, 0, len(zc) - 1)
    k = np.where(np.abs(V - zc[k2]) < np.abs(V - zc[k]), k2, k)
    R_ = rr[k] * (1 + 0.04 * np.sin(U * r.uniform(1, 3) + k)); dz = V - zc[k]
    prof = np.sqrt(np.clip(R_ ** 2 - dz ** 2, 0, None)) - R_ * 0.75
    lato = np.abs(dz) / R_
    stucco = lato > 0.86
    fibra = vrum_a(U.shape, 80, 2, seme + 1); fess = smooth(2.2, 2.8, vrum_a(U.shape, 120, 1, seme + 2))
    dep = np.where(stucco, -R_ * 0.35 + 0.004 * vrum(U.shape, 8, seme + 3), prof - 0.0012 * fibra - 0.005 * fess)
    c = legno["colori"]; grigio = lin((0.42, 0.4, 0.36))
    base = lin(np.array(c["base"])) * 0.55 + grigio * 0.45
    col = base * (0.85 + 0.12 * fibra + 0.25 * r.random(len(zc))[k] - 0.1)[..., None] * (0.7 + 0.3 * (1 - lato ** 2))[..., None]
    col = col * (1 - 0.6 * fess[..., None])
    col = np.where(stucco[..., None], lin((0.45, 0.4, 0.3)) * (0.8 + 0.2 * vrum(U.shape, 10, seme + 4))[..., None], col)
    return dep, col, {"giunto": stucco.astype(float)}


# ---------------------------------------------------------------- finiture
def intonaca(U, V, dep, col, seme, colore, spess, buchi=0.0, salva=None):
    """Intonaco sopra la faccia: segue morbido la forma di sotto; «buchi» = quota di intonaco caduto (0-1)."""
    r = np.random.default_rng(seme)
    pdep = np.maximum(gaussian_filter(dep, 9) * 0.6 + spess, dep + 0.001) + 0.0015 * vrum(U.shape, 30, seme + 1) + 0.0005 * vrum(U.shape, 4, seme + 2)
    pcol = lin(np.array(colore)) * (0.9 + 0.1 * vrum(U.shape, 22, seme + 3) + 0.03 * vrum(U.shape, 3, seme + 4))[..., None]
    pcol = pcol * (1 - 0.12 * smooth(0.4, 0.0, V)[..., None])
    if salva is not None: pdep, pcol = np.where(salva, dep, pdep), np.where(salva[..., None], col, pcol)
    if buchi > 0:
        # intonaco caduto come nelle foto vere di muri di pietrame intonacati: chiazze larghe e frastagliate, più frequenti al
        # piede (umido che risale) e verso gli spigoli, con l'orlo spezzato dell'intonaco che resta (più chiaro, a gradino) e
        # dentro la pietra del muro col suo colore, appena sporca, e qualche lembo sottile rimasto attaccato. Niente contorni
        # scuri: erano loro a far sembrare le chiazze macchie di vernice. Grandezze in metri (la cella di vrum è in pixel).
        du = max(float(np.abs(np.diff(U, axis=0)).max()) if U.shape[0] > 1 else 0, float(np.abs(np.diff(U, axis=1)).max()) if U.shape[1] > 1 else 0, 1e-4)
        dv = max(float(np.abs(np.diff(V, axis=0)).max()) if V.shape[0] > 1 else 0, float(np.abs(np.diff(V, axis=1)).max()) if V.shape[1] > 1 else 0, 1e-4)
        px = lambda m: max(2, int(round(m / max(du, dv))))
        Lu = float(U.max() - U.min()) or 1.0
        spig = smooth(0.6, 0.0, np.minimum(U - U.min(), U.max() - U)) if Lu > 1.5 else 0.0
        campo = (vrum(U.shape, px(1.1), seme + 5) + 0.45 * vrum(U.shape, px(0.32), seme + 6) + 0.18 * vrum(U.shape, px(0.07), seme + 8)
                 + (1.5 * smooth(1.0, 0.1, V) + 0.6 * spig) * min(1.0, 0.4 + buchi))
        soglia = 2.4 - 2.0 * buchi; buco = campo > soglia
        if salva is not None: buco &= ~salva
        dentro = np.clip((campo - soglia) / 0.25, 0, 1)                     # 0 all'orlo, 1 nel cuore della chiazza
        lembo = buco & (dentro < 0.6) & (vrum(U.shape, px(0.12), seme + 9) > 0.9)   # lembi sottili rimasti attaccati vicino all'orlo
        orlo = smooth(0.06, 0.0, np.abs(campo - soglia)) * (~buco)          # fascia stretta dell'orlo spezzato
        sporco = (0.93 + 0.05 * vrum(U.shape, px(0.2), seme + 10))[..., None]
        pdep = np.where(buco, np.where(lembo, dep + 0.002, dep), pdep - 0.0015 * orlo)
        pcol = np.where(buco[..., None], np.where(lembo[..., None], 0.6 * pcol + 0.4 * col, col * sporco), pcol * (1 + 0.07 * orlo[..., None]))
    return pdep, pcol


def scialbo(U, V, dep, col, seme, colore, consumo=0.3):
    a = np.clip(0.85 + 0.25 * vrum(U.shape, 25, seme) - consumo * smooth(1.0, 0.0, V) * (1 + vrum(U.shape, 8, seme + 1)), 0, 1)
    return dep + 0.0004 * a, col * (1 - a[..., None]) + lin(np.array(colore)) * (0.92 + 0.08 * vrum(U.shape, 4, seme + 2))[..., None] * a[..., None]


def dipinto(U, V, col, seme, F, r, dove=None):
    """Zoccolatura dipinta con filetto scuro (intonaco dipinto), un po' sbiadita."""
    hd = r.uniform(0.75, 1.05); tinta = lin(np.array(F["tinte_dipinto"][int(r.integers(len(F["tinte_dipinto"])))]))
    sb = np.clip(0.75 + 0.3 * vrum(U.shape, 30, seme), 0, 1)[..., None]
    ok = np.ones(U.shape, bool) if dove is None else dove
    fascia = ((V < hd) & ok)[..., None]; filetto = ((np.abs(V - hd - 0.012) < 0.01) & ok)[..., None]
    col = np.where(fascia, col * (1 - sb) + tinta * sb, col)
    return np.where(filetto, col * 0.35, col)


def cantonali(U, V, L, H, seme, mat, F):
    """Cantonali squadrati alle due teste: blocchi lunghi e corti alternati."""
    r = np.random.default_rng(seme); righe, z, i = [], -0.02, 0
    while z < H + 0.01:
        h = r.uniform(*F["cantonale_alto"]); a = r.uniform(*F["cantonale_lungo"]) if i % 2 == 0 else r.uniform(*F["cantonale_corto"])
        b = r.uniform(*F["cantonale_corto"]) if i % 2 == 0 else r.uniform(*F["cantonale_lungo"])
        righe.append((z, h, np.array([-0.02, a, L - b, L + 0.02]), [0, 1, 0], 0.0)); z += h; i += 1
    pid, bd, alt = filari(U, V, righe)
    from pavimento import tessere
    chiara = dict(mat, tinte=[[min(1, c * 1.12) for c in t] for t in mat["tinte"]])
    dep, col = tessere(U, V, seme + 1, chiara, pid, bd, alt, 0.004, np.zeros(U.shape), 0.0, rilievo=0.003, smusso=0.01)
    return ~alt, dep + 0.012, col


# ---------------------------------------------------------------- parti
def parti_muro(U, V, L, H, dep, col, seme, parti, tipo, P, F, mat_ferro):
    r = np.random.default_rng(seme); info = {}
    if "zoccolo" in parti and tipo != "graticcio":
        hz = r.uniform(*F["zoccolo_alto"]); sp = r.uniform(0.025, 0.05)
        zd, zc_ = faccia(L, H, seme + 1, dict(P, concio_h=P["concio_h"] * 1.4), du=float(U[1, 0] - U[0, 0]))[2:]
        ban = V < hz; off = sp * smooth(hz + 0.03, hz, V)
        dep = np.where(ban, zd, dep) + off; col = np.where(ban[..., None], zc_, col); info["zoccolo"] = hz
    if "cornice_di_gronda" in parti:
        hc = r.uniform(0.12, 0.2); a = r.uniform(0.04, 0.07); prof = a * smooth(H - hc, H - hc * 0.35, V)
        if tipo == "mattoni":    # dentelli di mattoni di testa
            prof = prof * np.where(((U / 0.15) % 1.0 < 0.55) & (V < H - hc * 0.45), 1.0, 0.55)
            tc = lin((0.5, 0.28, 0.19))
        else: tc = lin((0.62, 0.59, 0.53))
        ban = V > H - hc; giu = (np.abs(((U / r.uniform(0.5, 0.8)) % 1.0)) < 0.012) | (np.abs(V - (H - hc)) < 0.006)
        dep = np.where(ban, np.maximum(dep, dep * 0.3 + prof), dep)
        col = np.where(ban[..., None], tc * (0.9 + 0.1 * vrum(U.shape, 6, seme + 3))[..., None] * np.where(giu, 0.6, 1.0)[..., None], col)
    if "buche_pontaie" in parti:
        q = r.uniform(0.11, 0.15); passo = r.uniform(1.2, 1.8); zb = r.uniform(1.2, 1.6)
        for x in np.arange(r.uniform(0.4, passo), L - 0.2, passo):
            sl, a, b = finestra(U, V, x, zb, q)
            if sl is None: continue
            m = (np.abs(a) < q / 2 + 0.006 * np.sin(b * 60)) & (np.abs(b) < q / 2)
            dep[sl] = np.where(m, dep[sl] - 0.12, dep[sl]); col[sl] = np.where(m[..., None], col[sl] * 0.12, col[sl])
    if "catene_di_ferro" in parti:
        fe = lin(np.array(mat_ferro["colori"]["base"] if "colori" in mat_ferro else (0.2, 0.15, 0.12)))
        for x in r.uniform(0.15, 0.85, int(r.integers(1, 3))) * L:
            zc = H - r.uniform(0.3, 0.5); ln = r.uniform(0.3, 0.42)
            for ang in (math.pi / 4, -math.pi / 4):
                sl, a, b = finestra(U, V, x, zc, ln)
                t = a * math.cos(ang) + b * math.sin(ang); d = -a * math.sin(ang) + b * math.cos(ang)
                m = (np.abs(d) < 0.016) & (np.abs(t) < ln / 2)
                dep[sl] = np.where(m, np.maximum(dep[sl], 0.012 + 0.002 * np.cos(t * 9)), dep[sl]); col[sl] = np.where(m[..., None], fe, col[sl])
            sl, a, b = finestra(U, V, x, zc - 0.2, 0.25)    # ruggine colata sotto
            m = smooth(0.05, 0.0, np.abs(a)) * smooth(-0.22, 0.15, b) * 0.35
            col[sl] = col[sl] * (1 - m[..., None]) + lin((0.42, 0.22, 0.1)) * m[..., None]
    return dep, col, info


# ---------------------------------------------------------------- superfici e decori
def edera(U, V, L, H, dep, col, seme, F):
    r = np.random.default_rng(seme); alto = H * r.uniform(0.6, 1.0); steli, foglie = [], []
    radici = r.uniform(0.1, 0.9, int(r.integers(2, 4))) * L
    coda = [(x, 0.0, math.pi / 2 + r.normal(0, 0.2), 0) for x in radici]; passi = 0
    while coda and passi < 6000:
        x, y, a, g = coda.pop(); fine = alto * r.uniform(0.45, 1.0)          # ogni tralcio si ferma alla sua altezza
        for _ in range(int(r.integers(30, 90))):
            a += 0.12 * (math.pi / 2 - a) + r.normal(0, 0.22); a = min(max(a, 0.2), math.pi - 0.2)   # torna verso l'alto
            x += 0.02 * math.cos(a); y += 0.02 * math.sin(a); passi += 1
            if y > fine or x < 0 or x > L: break
            steli.append((x, y))
            for _f in range(2):
                if r.random() < 0.8: foglie.append((x + r.normal(0, 0.04), y + r.normal(0, 0.035), y / alto))
            if r.random() < 0.1 and g < 5: coda.append((x, y, a + r.choice([-1, 1]) * r.uniform(0.5, 1.1), g + 1))
    for x, y in steli:
        sl, a, b = finestra(U, V, x, y, 0.006)
        if sl is None: continue
        m = a * a + b * b < 0.004 ** 2
        dep[sl] = np.where(m, np.maximum(dep[sl], 0.012), dep[sl]); col[sl] = np.where(m[..., None], lin((0.25, 0.18, 0.1)), col[sl])
    for x, y, f in foglie:
        s = r.uniform(*F["foglia_edera"]) * (1.15 - 0.4 * f); ang = r.uniform(0, math.pi * 2); stacco = r.uniform(0.012, 0.045)
        sl, a, b = finestra(U, V, x, y, s)
        if sl is None: continue
        p = a * math.cos(ang) + b * math.sin(ang); q = -a * math.sin(ang) + b * math.cos(ang)
        rho = (p / s) ** 2 + (q / (s * 0.85)) ** 2 * (1 + 0.35 * np.cos(5 * np.arctan2(q, p)))
        m = rho < 1
        h = stacco + 0.006 * (1 - rho)
        tinta = lin(np.array(F["verdi_edera"][int(r.integers(len(F["verdi_edera"])))])) * r.uniform(0.75, 1.25)
        nerv = np.abs(q) < s * 0.05
        nuovo = m & (h > dep[sl])
        dep[sl] = np.where(nuovo, h, dep[sl])
        col[sl] = np.where(nuovo[..., None], tinta * (1 + 0.5 * nerv[..., None]) * (0.85 + 0.3 * (1 - rho))[..., None], col[sl])
    return dep, col


def muschio(U, V, dep, col, seme, giunto, H):
    m = np.clip(vrum(U.shape, 30, seme) - 0.2 + 0.9 * smooth(0.6, 0.0, V) + 0.5 * smooth(H - 0.3, H, V), 0, 1) * (0.35 + 0.65 * giunto)
    m = smooth(0.4, 0.9, m)
    verde = lin((0.24, 0.3, 0.1)) * (0.75 + 0.35 * vrum(U.shape, 4, seme + 1))[..., None]
    col = col * (1 - m[..., None]) + verde * m[..., None]; dep = dep + 0.002 * m * (0.6 + 0.4 * vrum(U.shape, 2, seme + 2))
    r = np.random.default_rng(seme + 3)                       # licheni: macchie tonde chiare o aranciate
    for _ in range(int(U.max() * H * 14)):
        x, y = r.uniform(0, U.max()), H - abs(r.normal(0, H * 0.35)); rad = r.uniform(0.005, 0.025)
        sl, a, b = finestra(U, V, x, y, rad)
        if sl is None: continue
        mm = (a * a + b * b) < rad * rad * (1 + 0.3 * np.sin(np.arctan2(b, a) * 6)) * (giunto[sl] < 0.5)
        t = lin((0.62, 0.63, 0.5)) if r.random() < 0.7 else lin((0.72, 0.52, 0.18))
        col[sl] = np.where(mm[..., None], col[sl] * 0.4 + t * 0.6, col[sl])
    return dep, col


def crepa(U, V, L, H, dep, col, seme):
    r = np.random.default_rng(seme)
    for _ in range(int(r.integers(1, 3))):
        x, y = r.uniform(0.2, L - 0.2), H - r.uniform(0, 0.4); a = -math.pi / 2; n = int(r.uniform(0.5, 1.4) / 0.008)
        for i in range(n):
            a += r.normal(0, 0.35); a = min(max(a, -math.pi * 0.9), -math.pi * 0.1); x += 0.008 * math.cos(a); y += 0.008 * math.sin(a)
            w = 0.006 * (1 - i / n) + 0.002
            sl, aa, bb = finestra(U, V, x, y, w * 2)
            if sl is None: continue
            m = aa * aa + bb * bb < w * w
            dep[sl] = np.where(m, dep[sl] - 0.01, dep[sl]); col[sl] = np.where(m[..., None], col[sl] * 0.25, col[sl])
    return dep, col


def fuliggine(U, V, L, H, col, seme):
    r = np.random.default_rng(seme); x0 = r.uniform(0.2, 0.8) * L; lw = r.uniform(0.6, 1.4)
    m = smooth(H * 0.3, H, V) * np.exp(-((U - x0) / lw) ** 2) * np.clip(0.6 + 0.5 * vrum(U.shape, 40, seme), 0, 1)
    return col * (1 - 0.75 * m[..., None])


def rappezzi(U, V, L, H, col, seme, info, mat, tipo):
    r = np.random.default_rng(seme); cx, cy = r.uniform(0.25, 0.75) * L, r.uniform(0.25, 0.7) * H
    rx, ry = r.uniform(0.4, 0.7), r.uniform(0.3, 0.5)
    reg = (((U - cx) / rx) ** 2 + ((V - cy) / ry) ** 2 + 0.25 * vrum(U.shape, 20, seme)) < 1
    ids = info.get("pid")
    if ids is not None:
        n = ids.max() + 1; alt = r.uniform(0.78, 1.22, (n, 1)) * (1 + r.normal(0, 0.03, (n, 3)))     # pietre d'altra cava: più chiare o più scure
        nuova = col * alt[ids]; spoglio = (r.random(n) < 0.03)[ids] & (info.get("giunto", np.zeros(U.shape)) < 0.5)
        col = np.where(reg[..., None], nuova, col)
        if tipo.startswith("pietra"): col = np.where(spoglio[..., None], lin((0.5, 0.27, 0.18)) * (0.85 + 0.2 * vrum(U.shape, 3, seme + 1))[..., None], col)
        g = info.get("giunto", np.zeros(U.shape))
        col = np.where((reg & (g > 0.5))[..., None], np.minimum(col * 1.25, 1), col)      # malta nuova, più chiara
    else:
        col = np.where(reg[..., None], np.minimum(col * 1.18, 1), col)
    return col


def graffiti(U, V, L, dep, col, seme):
    r = np.random.default_rng(seme); linee = []
    for _ in range(int(r.integers(2, 5))):
        x, y = r.uniform(0.3, L - 0.3), r.uniform(1.0, 1.6); k = r.integers(3)
        if k == 0:                       # tacche contate
            for i in range(int(r.integers(3, 6))): linee.append((x + i * 0.02, y, x + i * 0.02 + 0.004, y + 0.08))
            linee.append((x - 0.01, y + 0.01, x + 0.1, y + 0.07))
        elif k == 1:                     # croce
            linee += [(x, y - 0.06, x, y + 0.06), (x - 0.04, y + 0.02, x + 0.04, y + 0.02)]
        else:                            # stella a cinque punte, a tratti
            pts = [(x + 0.06 * math.cos(math.pi / 2 + i * 4 * math.pi / 5), y + 0.06 * math.sin(math.pi / 2 + i * 4 * math.pi / 5)) for i in range(6)]
            linee += [(a[0], a[1], b[0], b[1]) for a, b in zip(pts[:-1], pts[1:])]
    incidi(U, V, dep, col, linee)
    return dep, col


def segni_di_cava(U, V, L, H, dep, col, seme, info):
    r = np.random.default_rng(seme); linee = []
    for _ in range(int(r.integers(3, 7))):
        for _t in range(30):
            x, y = r.uniform(0.2, L - 0.2), r.uniform(0.3, H - 0.3)
            i, j = int(x / (U[1, 0] - U[0, 0])), int(y / (U[1, 0] - U[0, 0]))
            if info.get("bd") is None or info["bd"][min(i, U.shape[0] - 1), min(j, U.shape[1] - 1)] > 0.06: break
        s = r.uniform(0.03, 0.05); k = r.integers(3)
        if k == 0: linee += [(x, y - s, x, y + s), (x - s * 0.6, y + s * 0.4, x, y + s), (x + s * 0.6, y + s * 0.4, x, y + s)]
        elif k == 1: linee += [(x - s, y - s * 0.7, x + s, y - s * 0.7), (x + s, y - s * 0.7, x, y + s), (x, y + s, x - s, y - s * 0.7)]
        else: linee += [(x - s, y, x + s, y), (x, y - s, x, y + s), (x + s, y, x + s * 0.6, y + s * 0.4)]
    incidi(U, V, dep, col, linee, prof=0.0025, larg=0.0018, schiarisci=0.75)
    return dep, col


def stemma(U, V, L, H, dep, col, seme):
    r = np.random.default_rng(seme); cx, cy = r.uniform(0.35, 0.65) * L, min(H - 0.45, r.uniform(1.6, 1.9))
    w, h = r.uniform(0.38, 0.46), r.uniform(0.46, 0.56)
    sl, a, b = finestra(U, V, cx, cy, max(w, h))
    lastra = (np.abs(a) < w / 2) & (np.abs(b) < h / 2)
    y = (h * 0.38 - b) / (h * 0.76)              # 0 in alto, 1 in basso (scudo)
    lw = w * 0.36 * np.where(y < 0.5, 1.0, np.sqrt(np.clip(1 - ((y - 0.5) / 0.5) ** 2, 0, 1)))
    scudo = (np.abs(a) < lw) & (y > 0) & (y < 1)
    banda = scudo & (np.abs(b + a * 0.8) < 0.025)
    sup = 0.03 + 0.004 * smooth(0, 0.02, np.minimum(w / 2 - np.abs(a), h / 2 - np.abs(b))) + 0.014 * scudo * smooth(0, 0.012, lw - np.abs(a)) + 0.006 * banda
    dep[sl] = np.where(lastra, np.maximum(dep[sl], sup), dep[sl])
    pietra = lin((0.72, 0.69, 0.62)) * (0.92 + 0.08 * vrum(U[sl].shape, 3, seme + 1))[..., None]
    col[sl] = np.where(lastra[..., None], pietra * np.where(banda, 0.7, np.where(scudo, 0.88, 1.0))[..., None], col[sl])
    return dep, col


def intagli(U, V, dep, col, info, seme):
    """Graticcio: dentelli intagliati lungo la trave di base."""
    if info.get("zoccolo") is None: return dep, col
    z = info["zoccolo"] + info["trave"] / 2; m = info["travi"] & (np.abs(V - z) < info["trave"] * 0.35)
    dente = ((U / 0.08) % 1.0) < (0.5 - np.abs(V - z) / info["trave"])
    q = m & dente
    return np.where(q, dep - 0.008, dep), np.where(q[..., None], col * 0.5, col)


def erba(U, V, L, dep, col, seme, F):
    r = np.random.default_rng(seme)
    for _ in range(int(L * F["erba_per_metro"])):
        x = r.uniform(0, L); h = r.uniform(0.1, 0.38); a = math.pi / 2 + r.normal(0, 0.3); t = lin(np.array(F["verdi_erba"][int(r.integers(len(F["verdi_erba"])))])) * r.uniform(0.7, 1.2)
        n = int(h / 0.004)
        for i in range(n):
            f = i / n; px, py = x + math.cos(a) * h * f + 0.03 * f * f * np.sign(math.cos(a)), math.sin(a) * h * f
            sl, aa, bb = finestra(U, V, px, py, 0.007)
            if sl is None: continue
            m = aa * aa + bb * bb < (0.0055 * (1 - 0.6 * f)) ** 2
            hh = 0.01 + 0.07 * f
            nuovo = m & (hh > dep[sl]); dep[sl] = np.where(nuovo, hh, dep[sl]); col[sl] = np.where(nuovo[..., None], t * (0.7 + 0.4 * f), col[sl])
    return dep, col
