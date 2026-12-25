# Attrezzi da tiro dei campi: aratro a chiodo, aratro pesante a ruote col versoio, erpice a telaio, erpice di rami, giogo.
# Costruttore per annesso.py (ANNESSO=aratro). Thread «Creare annessi e cortili», 25/12. Scheda ricerca-reale/schede-variabili/aratro.json.
# Dai casi reali degli attrezzi vecchi: zolle secche attaccate al vomere e al versoio, stegola spezzata legata con la corda e una stecca,
# ferro arrugginito, denti dell'erpice che mancano (resta il foro), erba cresciuta attorno all'attrezzo lasciato nel campo.
# Il pezzo nasce col lungo su x (bure verso +x, dove si attaccano le bestie), poi la posa lo mette nel solco, coricato o appoggiato al muro.
# Con SOLO_PEZZO=1 (funzione costruisci di annesso.py, per campo.py) niente suolo né muro.
import math, os
import numpy as np
import annesso_geo as G
from annesso_geo import lin, smooth, rumore
from annesso_capanno import chiodo, ferro

SOLO = os.environ.get("SOLO_PEZZO") == "1"


def materiali(C, vomere):
    L = C.L
    ferro(C)
    g = rumore(256, 256, 10, 10, C.n()) * 0.6 + rumore(256, 256, 40, 40, C.n()) * 0.4
    sc = np.clip((g + 0.3) / 1.2, 0, 1)[..., None]
    L.materiale("ruggine", dict(col=lin(np.array([0.36, 0.2, 0.1])) * (1 - sc * 0.4) + lin(np.array([0.2, 0.15, 0.12])) * sc * 0.4, alt=0.0015 * g, tile=(0.15, 0.15), ruvido=0.85, forza=0.6))
    L.materiale("ferro_lucido", dict(col=lin(np.array([0.42, 0.42, 0.44])) * (1 + 0.08 * g)[..., None], alt=0.0003 * g, tile=(0.2, 0.2), ruvido=0.3, metallo=1.0, forza=0.2))
    t = G.t_legno(C.n(), {**C.LG, "colori": {k: list(np.array(v) * 0.45) for k, v in C.LG["colori"].items()}}, C.st); L.materiale("legno_bruciato", t)
    t = G.t_fango(C.n(), 0.2); t["col"] = t["col"] * np.array([1.35, 1.25, 1.1]); t["ruvido"] = 0.95; L.materiale("zolla", t)
    if "corda" not in L.mat: L.materiale("corda", G.t_tinta([0.55, 0.47, 0.33], 0.8))
    L.materiale("cuoio", G.t_tinta([0.35, 0.22, 0.13], 0.6))
    L.materiale("buio_foro", G.t_tinta([0.06, 0.045, 0.03], 0.9))
    L.materiale("spina", G.t_tinta([0.24, 0.2, 0.16], 0.8))
    return {"ferro_nuovo": "ferro_lucido", "ferro_arrugginito": "ruggine", "punta_di_legno_indurita": "legno_bruciato"}[vomere]


def segna(L):
    return {k: len(v) for k, v in L.dati.items()}


def trasforma(L, prima, Rm, t):
    """Ruota (Rm 3×3) e sposta (t) tutto ciò che è stato aggiunto dopo l'istantanea «prima»."""
    for k, v in L.dati.items():
        for i in range(prima.get(k, 0), len(v)):
            V, F, UV = v[i]; v[i] = (V @ Rm.T + t, F, UV)


def estremi(L, prima):
    P = [v[i][0] for k, v in L.dati.items() for i in range(prima.get(k, 0), len(v))]
    P = np.vstack(P); return P.min(0), P.max(0)


def Rx(a): c, s = math.cos(a), math.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def Ry(a): c, s = math.cos(a), math.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def Rz(a): c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def zolle(C, P, n, r=0.03):
    """Terra secca attaccata: grumi schiacciati sui punti P (lista di (centro, normale))."""
    L, rr = C.L, C.rr
    for _ in range(n):
        c, nrm = P[int(rr.integers(len(P)))]; c = np.asarray(c, float) + rr.normal(0, r * 0.8, 3) * [1, 0.3, 0.6]
        G.sasso(L, "zolla", c + np.asarray(nrm) * 0.005, rr.uniform(0.4, 1.0, 3) * [r, r * 0.8, r * 0.5], C.n(), sud=1)


def stegola_legata(C, a, b, t0=0.45):
    """Stegola spezzata e rilegata (caso reale): segno scuro della frattura, stecca di legno accanto e giri di corda."""
    L, rr = C.L, C.rr; a = np.asarray(a, float); b = np.asarray(b, float); d = (b - a) / np.linalg.norm(b - a)
    lat = np.cross(d, [0, 0, 1.0]); lat = lat / (np.linalg.norm(lat) + 1e-9) if np.linalg.norm(lat) > 1e-3 else np.array([0, 1.0, 0])
    c = a + (b - a) * t0
    G.asse(L, "buio_foro", c - d * 0.004, c + d * 0.004, 0.064, 0.064, lat, C.n(), smusso=0.004)
    G.asse(L, "palo", c - d * 0.16 + lat * 0.035, c + d * 0.16 + lat * 0.035, 0.03, 0.018, lat, C.n(), smusso=0.005, storta=0.003)
    for z0 in (-0.12, 0.08):
        k = 7; tt = np.linspace(0, k * 2 * math.pi, k * 10); up = np.cross(lat, d)
        P = c + d * (z0 + tt / (2 * math.pi) * 0.008)[:, None] + (np.cos(tt)[:, None] * lat * 0.05 + np.sin(tt)[:, None] * up * 0.04)
        G.estrudi(L, "corda", P + lat * 0.012, G.tondo(0.004, 5), tappi=True)


def fascia(C, mat, c, ax, r, giri=5, passo=0.009, spesso=0.004):
    """Legaccio a giri stretti attorno a un pezzo d'asse ax (corda, vimine ritorto o striscia di cuoio crudo)."""
    L = C.L; ax = np.asarray(ax, float) / np.linalg.norm(ax); e1 = np.cross(ax, [0, 0, 1.0])
    if np.linalg.norm(e1) < 1e-3: e1 = np.cross(ax, [0, 1.0, 0])
    e1 /= np.linalg.norm(e1); e2 = np.cross(ax, e1); tt = np.linspace(0, giri * 2 * math.pi, giri * 14)
    P = np.asarray(c, float) + ax * ((tt / (2 * math.pi) - giri / 2) * passo)[:, None] + r * (np.cos(tt)[:, None] * e1 + np.sin(tt)[:, None] * e2)
    G.estrudi(L, mat, P, G.tondo(spesso, 5), tappi=True)


def aratro_chiodo(C, Lb, mat_v, segni):
    """Aratro a chiodo (dentale), come gli aratri di legno conservati (Döstrup, Hendriksmose) e quelli dei calendari dei mesi:
    ceppo massiccio appuntito col vomere a manicotto calzato in punta, due orecchie di legno ai fianchi che rovesciano la terra,
    stiva che sale dal tallone del ceppo col manico di traverso, bure lunga e curva incastrata nella stiva e legata, regolo verticale
    fra ceppo e bure coi cunei sopra e sotto. Un pezzo solo: anche coricato le giunzioni tengono."""
    L, rr = C.L, C.rr
    hc = rr.uniform(0.13, 0.16); wc = rr.uniform(0.11, 0.13); lc = rr.uniform(0.7, 0.85)
    # ceppo: trave squadrata col tallone dietro e la punta che si assottiglia e scende
    xs = np.array([-0.42, -0.2, 0.05, 0.22, lc - 0.4]); zz = np.array([hc / 2, hc / 2, hc / 2 - 0.005, hc / 2 - 0.015, 0.035])
    P = np.c_[xs, np.zeros(5), zz]
    G.estrudi(L, "asse", P, G.rettangolo(hc, wc, 0.014), scala=np.c_[[1.0, 1.0, 1.0, 0.75, 0.3], [1.0, 1.0, 0.95, 0.7, 0.35]], su=[0, 0, 1], tappi=True)
    # vomere a manicotto: lama a foglia calzata sulla punta, con la gola aperta sopra (ferro battuto)
    xv0 = lc - 0.4 - rr.uniform(0.24, 0.3); xv1 = lc - 0.4 + 0.07
    Pv = np.c_[np.linspace(xv0, xv1, 6), np.zeros(6), np.interp(np.linspace(xv0, xv1, 6), xs, zz) - 0.004]
    G.estrudi(L, mat_v, Pv, G.rettangolo(1.0, 1.0, 0.01), scala=np.c_[np.interp(np.linspace(xv0, xv1, 6), xs, zz * 2) * [1.06, 1.05, 1.0, 0.85, 0.5, 0.1] + 0.012,
              np.interp(np.linspace(xv0, xv1, 6), xs, [wc, wc, wc * 0.95, wc * 0.7, wc * 0.35]) * [1.25, 1.2, 1.12, 1.0, 0.7, 0.15] + 0.012], su=[0, 0, 1], tappi=True)
    if mat_v != "legno_bruciato":
        for x_ in (xv0 + 0.03, xv0 + 0.1): fascia(C, mat_v, [x_, 0, np.interp(x_, xs, zz) - 0.004], [1, 0, 0], np.interp(x_, xs, zz) * 1.0 + 0.01, giri=1, passo=0.0, spesso=0.006)
    # orecchie: due tavolette inclinate ai fianchi del ceppo, fermate con un piolo
    for s_ in (-1, 1):
        a = np.array([-0.12, s_ * (wc / 2 + 0.01), hc * 0.55]); b = np.array([0.2, s_ * (wc / 2 + 0.005), hc * 0.4])
        G.asse(L, "asse2", a + [0, s_ * 0.03, 0.03], b, 0.12, 0.025, np.array([0, s_, 0.5]) / 1.118, C.n(), smusso=0.006, storta=0.004)
        G.verga(L, "palo", np.array([[0.04, s_ * (wc / 2 + 0.05), hc * 0.55], [0.04, -s_ * 0.01, hc * 0.5]]), 0.011, C.n(), rastrema=0.0, k=6)
    # stiva: sale dal tallone, inclinata indietro, col manico di traverso infilato e due cunei
    a = np.array([-0.36, 0, hc * 0.5]); bS = np.array([-0.36 - rr.uniform(0.42, 0.52), rr.normal(0, 0.02), rr.uniform(0.92, 1.05)])
    G.asse(L, "palo", a, bS, 0.075, 0.065, [0, 1, 0], C.n(), smusso=0.012, storta=0.006)
    G.verga(L, "palo", np.array([bS + [0.01, -0.2, 0.0], bS + [0.0, 0.0, 0.015], bS + [0.01, 0.2, 0.0]]), 0.022, C.n(), rastrema=0.1, k=8)
    for s_ in (-1, 1): G.asse(L, "asse", bS + [0.0, s_ * 0.05, -0.03], bS + [0.0, s_ * 0.05, 0.03], 0.02, 0.03, [1, 0, 0], C.n(), smusso=0.003)
    if "stegola_rotta_legata" in segni: stegola_legata(C, a + (bS - a) * 0.1, bS, rr.uniform(0.45, 0.6))
    # bure: lunga, curva in su verso il giogo, passa nella stiva a metà altezza (mortasa) ed è legata con cuoio crudo
    tS = rr.uniform(0.42, 0.5); jS = a + (bS - a) * tS
    t = np.linspace(0, 1, 11); x = jS[0] - 0.04 + t * (Lb + 0.1)
    zb = jS[2] + (0.12 * t + 0.28 * t ** 2 - 0.16 * np.sin(math.pi * t) * 0.6)
    Pb = np.c_[x, np.zeros(11), zb]
    G.estrudi(L, "palo", Pb, G.rettangolo(0.1, 0.09, 0.016), scala=np.linspace(1.0, 0.65, 11), su=[0, 0, 1], tappi=True)
    d = Pb[1] - Pb[0]; fascia(C, "cuoio", Pb[0] + d * 0.6, d, 0.065, giri=6, passo=0.012, spesso=0.005)
    fascia(C, "cuoio", jS + (bS - a) / np.linalg.norm(bS - a) * 0.08, bS - a, 0.05, giri=4, passo=0.012, spesso=0.005)
    # regolo: dal ceppo attraversa la bure, cunei sopra e sotto per regolare la profondità del solco
    xr = rr.uniform(0.02, 0.1); zr = float(np.interp(xr, x, zb))
    G.asse(L, "asse2", [xr, 0, hc * 0.9], [xr - 0.02, 0, zr + 0.1], 0.055, 0.045, [1, 0, 0], C.n(), smusso=0.006)
    for dz in (0.065, -0.065):
        G.asse(L, "asse", [xr + 0.05, 0, zr + dz - 0.012 * np.sign(dz)], [xr - 0.05, 0, zr + dz + 0.01 * np.sign(dz)], 0.05, 0.022, [0, 0, 1], C.n(), smusso=0.004)
    xf = x[-1]
    for k in range(3):                                                         # fori di regolazione in punta e l'anello di ferro
        xx = xf - 0.1 - k * 0.08; z = np.interp(xx, x, zb)
        aa = np.linspace(0, 2 * math.pi, 9)[:-1]; ce = np.array([xx, -0.031, z]); V = np.vstack([ce + 0.01 * np.c_[np.cos(aa), np.zeros(8), np.sin(aa)], ce])
        L.aggiungi("buio_foro", V, [[i, (i + 1) % 8, 8] for i in range(8)][::-1], V[:, [0, 2]])
    ferro(C); aa = np.linspace(0, 2 * math.pi, 17); ce = np.array([xf - 0.1, 0, zb[-1] - 0.06])
    G.estrudi(L, "ferro", ce + 0.04 * np.c_[np.cos(aa), np.zeros(17), np.sin(aa)], G.tondo(0.008, 6), tappi=False)
    pz = [((xv0 + rr.uniform(0, 0.25), rr.choice([-1, 1]) * wc * 0.55, 0.05), (0, 0, 1)) for _ in range(8)]
    return {"punti_zolle": pz + [((rr.uniform(-0.3, 0.2), rr.choice([-1, 1]) * (wc / 2 + 0.03), hc * 0.5), (0, 1, 0)) for _ in range(6)]}


def ruota(C, c, R, raggi=6):
    """Ruota del carrello: mozzo al tornio, raggi, cerchio di gavelli (o ruota piena di tavole a metà dei casi)."""
    L, rr = C.L, C.rr; c = np.asarray(c, float)
    if rr.random() < 0.45:
        for k, dz in enumerate((-R * 0.6, 0.0, R * 0.6)):                         # ruota piena di tre tavole
            hw = math.sqrt(max(R ** 2 - dz ** 2, 1e-4)) if k != 1 else R
            G.asse(L, "asse" if k != 1 else "asse2", c + [-hw * 0.95 if k != 1 else -R * 0.98, 0, dz], c + [hw * 0.95 if k != 1 else R * 0.98, 0, dz], R * 0.62 if k != 1 else R * 0.72, 0.05, [0, 1, 0], C.n(), smusso=0.01)
        aa = np.linspace(0, 2 * math.pi, 33)
        G.estrudi(L, "asse2", c + R * np.c_[np.cos(aa), np.zeros(33), np.sin(aa)], G.rettangolo(0.06, 0.04, 0.008), su=[0, 1, 0], tappi=False)
    else:
        aa = np.linspace(0, 2 * math.pi, 33)
        G.estrudi(L, "asse", c + R * 0.92 * np.c_[np.cos(aa), np.zeros(33), np.sin(aa)], G.rettangolo(0.06, 0.05, 0.008), su=[0, 1, 0], tappi=False)
        for k in range(raggi):
            a = k / raggi * 2 * math.pi + rr.normal(0, 0.03)
            G.verga(L, "palo", np.array([c + [0.06 * math.cos(a), 0, 0.06 * math.sin(a)], c + [R * 0.88 * math.cos(a), 0, R * 0.88 * math.sin(a)]]), 0.016, C.n(), rastrema=0.15, k=6)
    hub = np.array([[0.0, -0.09], [0.055, -0.08], [0.075, 0.0], [0.055, 0.08], [0.0, 0.09]])
    aa = np.linspace(0, 2 * math.pi, 13)
    for i in range(len(hub) - 1):
        r0, y0 = hub[i]; r1, y1 = hub[i + 1]
        V = np.vstack([c + np.c_[r0 * np.cos(aa), np.full(13, y0), r0 * np.sin(aa)], c + np.c_[r1 * np.cos(aa), np.full(13, y1), r1 * np.sin(aa)]])
        L.aggiungi("asse2", V, [[j, j + 1, 14 + j, 13 + j] for j in range(12)], np.c_[np.r_[aa, aa] * 0.07, V[:, 1]])


def aratro_ruote(C, Lb, mat_v, segni):
    L, rr = C.L, C.rr
    # suola lunga, vomere triangolare di ferro, versoio a destra fatto di tavole girate (rovescia la zolla), coltro davanti
    G.asse(L, "asse", [-0.62, 0, 0.05], [0.35, 0, 0.05], 0.1, 0.08, [0, 0, 1], C.n(), smusso=0.012)
    V = np.array([[0.32, -0.06, 0.02], [0.62, 0.0, 0.01], [0.32, 0.17, 0.02], [0.32, 0.0, 0.07]])
    L.aggiungi(mat_v, V, [[0, 1, 2], [0, 3, 1], [1, 3, 2], [0, 2, 3]], V[:, :2])
    for k in range(3):                                                         # versoio: tre tavole, sempre più girate verso dietro
        z = 0.08 + k * 0.1; tw = 0.25 + k * 0.25
        a = np.array([0.3, 0.06 + k * 0.03, z]); b = np.array([-0.35, 0.16 + k * 0.1 + 0.05 * k, z + 0.04 + k * 0.03])
        nrm = np.array([0.15, math.cos(tw) * -1, math.sin(tw) * 0.6]); nrm = -np.cross(np.cross(b - a, nrm), b - a); nrm /= np.linalg.norm(nrm)
        G.asse(L, "asse2" if k % 2 else "asse", a, b, 0.11, 0.025, [0.1, 1, 0.25 + 0.35 * k], C.n(), smusso=0.004, storta=0.01)
    ze = lambda x: np.interp(x, [-0.65, 1.5, Lb - 0.5], [0.48, 0.62, 0.7])
    # stegole divergenti con due traverse
    for s_ in (-1, 1):
        a = np.array([-0.55, s_ * 0.05, 0.08]); b = np.array([-1.35, s_ * 0.33, 0.98])
        G.verga(L, "palo", np.array([a, (a + b) / 2 + [0.04, 0, 0], b]), 0.028, C.n(), rastrema=0.2, k=8)
        if s_ > 0 and "stegola_rotta_legata" in segni: stegola_legata(C, a, b, rr.uniform(0.45, 0.6))
    for t_ in (0.45, 0.75):
        G.verga(L, "palo", np.array([[-0.55 - 0.8 * t_, -0.05 - 0.28 * t_, 0.08 + 0.9 * t_], [-0.55 - 0.8 * t_, 0.05 + 0.28 * t_, 0.08 + 0.9 * t_]]), 0.016, C.n(), rastrema=0.0, k=6)
    # bure
    xb = np.linspace(-0.75, Lb - 0.55, 9); Pb = np.c_[xb, np.zeros(9), ze(xb)]
    G.estrudi(L, "palo", Pb, G.rettangolo(0.09, 0.095, 0.015), scala=np.linspace(1, 0.8, 9), su=[0, 0, 1], tappi=True)
    for xs in (-0.25, 0.15):                                                   # due ritti fra bure e suola
        G.asse(L, "asse2", [xs, 0, 0.08], [xs, 0, ze(xs) + 0.05], 0.06, 0.05, [1, 0, 0], C.n(), smusso=0.006)
    xc = 0.55; G.asse(L, mat_v if mat_v != "legno_bruciato" else "ruggine", [xc + 0.12, 0.0, ze(xc) + 0.12], [xc - 0.08, 0.0, 0.06], 0.055, 0.012, [0, 1, 0], C.n(), smusso=0.002)
    # carrello: assale, due ruote, guancia coi pioli dove posa la bure, catena alla bure
    xr = Lb - 0.95; Rw = rr.uniform(0.26, 0.34); yw = rr.uniform(0.32, 0.42)
    G.verga(L, "palo", np.array([[xr, -yw - 0.1, Rw], [xr, yw + 0.1, Rw]]), 0.035, C.n(), rastrema=0.0, k=8)
    for s_ in (-1, 1): ruota(C, [xr, s_ * yw, Rw], Rw)
    G.asse(L, "asse", [xr, -yw + 0.12, Rw + 0.06], [xr, yw - 0.12, Rw + 0.06], 0.09, 0.05, [0, 0, 1], C.n(), smusso=0.008)
    zbr = ze(xr)
    for s_ in (-1, 1): G.verga(L, "palo", np.array([[xr, s_ * 0.08, Rw + 0.08], [xr, s_ * 0.08, zbr + 0.12]]), 0.017, C.n(), rastrema=0.1, k=6)
    tt = np.linspace(0, 1, 12)
    G.estrudi(L, "ferro", np.c_[np.linspace(xr + 0.02, xr + 0.5, 12), 0.03 * np.sin(tt * 18), np.linspace(Rw + 0.06, ze(xr + 0.5) - 0.02, 12) - 0.05 * np.sin(math.pi * tt)], G.tondo(0.007, 5), tappi=False)
    pz = [((0.35 + rr.uniform(0, 0.2), rr.uniform(-0.03, 0.15), 0.04), (0, 0, 1)) for _ in range(6)]
    pz += [((rr.uniform(-0.3, 0.25), 0.12 + rr.uniform(0, 0.15), rr.uniform(0.08, 0.3)), (0, 1, 0)) for _ in range(10)]
    pz += [((xr + rr.normal(0, Rw * 0.5), s_ * (yw + 0.03), rr.uniform(0.02, Rw)), (0, s_, 0)) for s_ in (-1, 1) for _ in range(3)]
    return {"punti_zolle": pz}


def erpice_telaio(C, Lx, W, mat_v, segni, cort):
    L, rr = C.L, C.rr
    tri = rr.random() < 0.4; nb = int(rr.integers(4, 6)); zt = 0.1
    ys = np.linspace(-W / 2, W / 2, nb); pz = []; ferro_d = mat_v != "legno_bruciato"
    travi = []
    for k, y in enumerate(ys):
        a = np.array([-Lx / 2, y, zt]); b = np.array([Lx / 2, y * (0.25 if tri else 1.0), zt])
        G.asse(L, "palo" if not cort else "palo", a, b, 0.08, 0.075, [0, 0, 1], C.n(), smusso=0.012, storta=0.006); travi.append((a, b))
    for xx in (-Lx / 2 + 0.12, 0.0, Lx / 2 - 0.15):                            # traverse sopra, inchiodate e cavicchiate
        f = (xx + Lx / 2) / Lx; yy = W / 2 * (1 - f * 0.75) if tri else W / 2
        if cort: G.verga(L, "palo_corteccia", np.array([[xx, -yy - 0.05, zt + 0.075], [xx, yy + 0.05, zt + 0.075]]), 0.035, C.n(), rastrema=0.1, k=8)
        else: G.asse(L, "asse2", [xx, -yy - 0.05, zt + 0.07], [xx, yy + 0.05, zt + 0.07], 0.07, 0.05, [0, 0, 1], C.n(), smusso=0.008)
        for a, b in travi:
            yk = a[1] + (b[1] - a[1]) * f
            if rr.random() < 0.5: chiodo(C, [xx, yk, zt + 0.1], [0, 0, 1], 0.01)
            else: G.verga(L, "palo", np.array([[xx, yk, zt + 0.02], [xx, yk, zt + 0.11]]), 0.011, C.n(), rastrema=0.0, k=6)
    manca = "denti_mancanti" in segni
    for a, b in travi:
        n = int(np.linalg.norm(b - a) / 0.2)
        for j in range(n):
            p = a + (b - a) * (j + 0.5 + (0.25 if (a[1] > 0) else 0)) / (n + 0.3)
            if manca and rr.random() < 0.22:                                   # dente mancante: resta il foro sopra e sotto
                aa = np.linspace(0, 2 * math.pi, 9)[:-1]
                for zz, s_ in ((zt + 0.0376, 1), (zt - 0.0376, -1)):
                    V = np.vstack([p + [0, 0, zz - zt] + 0.013 * np.c_[np.cos(aa), np.sin(aa), np.zeros(8)], p + [0, 0, zz - zt]])
                    L.aggiungi("buio_foro", V, [[i, (i + 1) % 8, 8] if s_ > 0 else [(i + 1) % 8, i, 8] for i in range(8)], V[:, :2])
                continue
            if ferro_d: G.estrudi(L, mat_v, np.array([p + [0, 0, 0.05], p + [0.0, 0, -0.04], p + [rr.normal(0, 0.006), 0, -0.13]]), G.rettangolo(0.018, 0.018, 0.002), scala=np.array([1, 1, 0.15]), su=[1, 0, 0], tappi=True)
            else: G.verga(L, "legno_bruciato" if rr.random() < 0.3 else "palo", np.array([p + [0, 0, 0.055], p + [rr.normal(0, 0.008), 0, -0.14]]), 0.017, C.n(), rastrema=0.75, k=6)
            pz.append((p + [0, 0, -0.08], (0, 0, -1)))
    xf = Lx / 2 + 0.02                                                         # anello e corda di tiro
    aa = np.linspace(0, 2 * math.pi, 17); G.estrudi(L, "ferro", np.array([xf + 0.05, 0, zt]) + 0.04 * np.c_[np.cos(aa), np.sin(aa), np.zeros(17)], G.tondo(0.007, 6), tappi=False)
    t = np.linspace(0, 1, 14); G.estrudi(L, "corda", np.c_[xf + 0.09 + t * 0.9, 0.15 * np.sin(t * 5), 0.012 + zt * (1 - t) ** 3], G.tondo(0.009, 6), tappi=True)
    return {"punti_zolle": pz}


def erpice_rami(C, Lx, W, segni):
    """Erpice di rami di spino legati a una traversa (arazzo di Bayeux, calendari): i rami si aprono a ventaglio dietro, rametti e spine."""
    L, rr = C.L, C.rr
    Lx = max(Lx, 1.5); W = max(W, 1.1)
    xf = Lx / 2; G.verga(L, "palo_corteccia", np.array([[xf, -W / 2 - 0.15, 0.065], [xf, W / 2 + 0.15, 0.075]]), 0.06, C.n(), rastrema=0.1, k=9)
    nr = int(rr.integers(11, 16))
    for k in range(nr):
        y0 = -W / 2 + W * (k + 0.5) / nr; y1 = y0 * rr.uniform(1.2, 1.6); l_ = Lx * rr.uniform(0.85, 1.05)
        t = np.linspace(0, 1, 8)[:, None]
        P = np.array([xf - 0.05, y0, 0.07]) + t * np.array([-l_, y1 - y0, -0.03]) + np.c_[np.zeros(8), 0.05 * np.sin(t[:, 0] * 5 + k), 0.02 * np.sin(t[:, 0] * 3)]
        P[:, 2] = np.maximum(P[:, 2], 0.025)
        G.verga(L, "palo_corteccia", P, rr.uniform(0.022, 0.034), C.n(), rastrema=0.75, k=6)
        for j in range(int(rr.integers(6, 11))):                                # rametti laterali con le spine
            tt = rr.uniform(0.25, 0.95); p = P[0] + (P[-1] - P[0]) * tt; s_ = rr.choice([-1, 1])
            d = np.array([-0.6, s_ * 0.8, rr.uniform(-0.1, 0.4)]); d /= np.linalg.norm(d); l2 = rr.uniform(0.12, 0.35)
            Q = np.array([p, p + d * l2 * 0.5 + [0, 0, 0.01], p + d * l2]); Q[:, 2] = np.maximum(Q[:, 2], 0.012)
            G.verga(L, "palo_corteccia", Q, 0.008, C.n(), rastrema=0.8, k=5)
            for _ in range(3):
                q = Q[1] + (Q[2] - Q[1]) * rr.random(); e = np.cross(d, [0, 0, 1]); e = e / (np.linalg.norm(e) + 1e-9) * rr.choice([-1, 1])
                G.estrudi(L, "spina", np.array([q, q + e * 0.015 + d * 0.005]), G.tondo(0.0018, 3), scala=np.array([1, 0.1]), tappi=False)
        for z in (-0.03, 0.03):                                                # legatura alla traversa
            tt = np.linspace(0, 4 * math.pi, 30)
            G.estrudi(L, "corda", np.c_[xf - 0.02 + 0.062 * np.cos(tt), y0 + z + tt * 0.002, 0.065 + 0.062 * np.sin(tt)], G.tondo(0.004, 5), tappi=True)
        if "terra_attaccata" in segni: zolle(C, [(P[-2], (0, 0, 1)), (P[-1], (0, 0, 1))], 2, 0.025)
    # tronco di carico messo di traverso sui rami (calendari dei mesi: l'erpice di spini caricato con un ceppo), legato ai capi
    xc = xf - Lx * rr.uniform(0.3, 0.42); rc = rr.uniform(0.055, 0.075)
    G.verga(L, "palo_corteccia", np.array([[xc, -W * 0.45, 0.06 + rc], [xc + rr.normal(0, 0.05), W * 0.45, 0.06 + rc]]), rc, C.n(), rastrema=0.15, k=10)
    for s_ in (-1, 1): fascia(C, "corda", [xc, s_ * W * 0.32, 0.06 + rc], [0, 1, 0], rc + 0.006, giri=4, passo=0.01, spesso=0.005)
    t = np.linspace(0, 1, 14); G.estrudi(L, "corda", np.c_[xf + t * 1.0, 0.2 * np.sin(t * 4), 0.06 * (1 - t) ** 2 + 0.01], G.tondo(0.01, 6), tappi=True)
    return {"punti_zolle": []}


def giogo(C, tipo, c, rot):
    """Giogo da collo (trave sagomata, due coppie di archetti, anello al centro) o da testa (trave dritta con gli incavi delle corna e le cinghie)."""
    L, rr = C.L, C.rr; c = np.asarray(c, float); prima = segna(L)
    Lg = rr.uniform(1.25, 1.5)
    if tipo == "giogo_da_collo":
        t = np.linspace(-1, 1, 17); y = t * Lg / 2
        z = 0.06 + 0.03 * np.cos(t * math.pi * 2) * 0.6 - 0.02 * np.abs(t)
        G.estrudi(L, "asse", np.c_[np.zeros(17), y, z], G.rettangolo(0.1, 0.085, 0.02), scala=np.c_[np.ones(17), 1 - 0.25 * np.abs(np.sin(t * math.pi * 2))], su=[0, 0, 1], tappi=True)
        for s_ in (-1, 1):                                                     # archetti di legno curvato: U che passa nei due fori
            yc = s_ * Lg * 0.27; aa = np.linspace(0, math.pi, 13); r = 0.19
            # l'archetto sta sotto la trave, nel piano y-x quando il giogo è coricato
            P = np.c_[-r * 1.15 * np.sin(aa), yc + r * np.cos(aa), np.full(13, 0.06)]
            G.verga(L, "palo", P, 0.017, C.n(), rastrema=0.0, k=7)
            for e in (P[0], P[-1]): G.verga(L, "palo", np.array([e + [0, 0, -0.01], e + [0.0, 0, 0.12]]), 0.012, C.n(), rastrema=0.0, k=6)
        aa = np.linspace(0, 2 * math.pi, 17); G.estrudi(L, "ferro", np.array([0.07, 0, 0.06]) + 0.045 * np.c_[np.cos(aa), np.zeros(17), np.sin(aa)], G.tondo(0.008, 6), tappi=False)
    else:
        G.asse(L, "asse", [0, -Lg / 2, 0.06], [0, Lg / 2, 0.06], 0.13, 0.1, [0, 0, 1], C.n(), smusso=0.025)
        for s_ in (-1, 1):
            for dy in (-0.1, 0.1):                                             # incavi delle corna (fondo scuro e lucido) e cinghie di cuoio
                yc = s_ * Lg * 0.3 + dy
                G.asse(L, "legno_bruciato", [-0.066, yc - 0.03, 0.06], [-0.066, yc + 0.03, 0.06], 0.07, 0.006, [-1, 0, 0], C.n(), smusso=0.002)
            k = 5; tt = np.linspace(0, k * 2 * math.pi, k * 12)
            G.estrudi(L, "cuoio", np.c_[0.08 * np.cos(tt), s_ * Lg * 0.3 + tt * 0.004 - 0.06, 0.06 + 0.065 * np.sin(tt)], G.rettangolo(0.025, 0.003, 0.001), su=[0, 1, 0], tappi=True)
            t = np.linspace(0, 1, 10)
            G.estrudi(L, "cuoio", np.c_[0.1 + t * 0.4, s_ * Lg * 0.3 + 0.08 * np.sin(t * 6), 0.01 + 0.05 * (1 - t) ** 2], G.rettangolo(0.025, 0.003, 0.001), su=[0, 0, 1], tappi=True)
    trasforma(L, prima, Rz(rot), c)


def suolo_campo(C, suolo, X0, X1, Y0, Y1):
    L, rr = C.L, C.rr
    if suolo == "arato":
        # solchi dell'aratro: creste un po' asimmetriche (la zolla rovesciata da una parte), che serpeggiano e cambiano altezza
        f = rr.uniform(0.26, 0.32); ph = rr.uniform(0, 6); k1, k2 = rr.uniform(0.8, 1.6), rr.uniform(2.5, 4.0)
        def fase(X, Y): return 2 * math.pi * Y / f + ph + 0.35 * np.sin(X * k1 * 0.5) + 0.1 * np.sin(X * k2 + Y)
        def zf(X, Y):
            s = np.sin(fase(X, Y)); a = 0.03 * (1 + 0.25 * np.sin(X * k2 * 0.7 + Y * 1.7))
            return a * (np.sign(s) * np.abs(s) ** 0.7) * 0.9 + 0.012 * np.sin(fase(X, Y) * 2 + 1) + 0.008 * np.sin(X * 7 + Y * 11) * np.cos(X * 3.1 - Y * 5)
        C.suolo(X0, X1, Y0, Y1, "fango", sterco=0.0, z=zf)
        for _ in range(int((X1 - X0) * (Y1 - Y0) * 7)):                         # zolle rivoltate sulle creste
            x = rr.uniform(X0 + 0.15, X1 - 0.15)
            kk = int(rr.integers(int((Y0 + 0.15) / f) - 1, int((Y1 - 0.15) / f) + 1))
            y = (2 * math.pi * kk + math.pi / 2 - ph - 0.35 * math.sin(x * k1 * 0.5)) * f / (2 * math.pi) + rr.normal(0, f * 0.12)
            if not (Y0 + 0.1 < y < Y1 - 0.1): continue
            z = float(zf(np.array([x]), np.array([y]))[0])
            G.sasso(L, "zolla", [x, y, z + 0.005], rr.uniform(0.025, 0.06, 3) * [1.3, 1, 0.55], C.n(), sud=1)
        return zf
    if suolo == "stoppie":
        C.suolo(X0, X1, Y0, Y1, "paglia_sparsa", sterco=0.0)
        for y in np.arange(Y0 + 0.1, Y1 - 0.05, 0.16):                          # stoppie in file
            for x in np.arange(X0 + 0.05, X1 - 0.05, 0.05):
                if rr.random() < 0.55:
                    p = np.array([x + rr.normal(0, 0.02), y + rr.normal(0, 0.03), 0.0]); h = rr.uniform(0.06, 0.14)
                    G.estrudi(L, "paglia_filo", np.array([p, p + [rr.normal(0, 0.015), rr.normal(0, 0.015), h]]), G.tondo(0.0022, 3), tappi=False)
        return None
    C.suolo(X0, X1, Y0, Y1, "erba_rada" if suolo == "erba" else "terra_battuta", sterco=0.05)
    if suolo == "erba":
        for _ in range(int((X1 - X0) * (Y1 - Y0) * 8)): C.ciuffo([rr.uniform(X0 + 0.1, X1 - 0.1), rr.uniform(Y0 + 0.1, Y1 - 0.1), 0.0], [0, 0, 1], int(rr.integers(4, 8)), alto=0.12)
    return None


def aratro(C, R_, SC, estrai, estrai_molti, misura, avvisi):
    L, rr = C.L, C.rr
    tipo = estrai("tipo", "forma_base", "tipo")
    vom_ok = ["ferro_nuovo", "ferro_arrugginito"] if tipo == "aratro_a_ruote_con_versoio" else (["niente"] if tipo == "erpice_di_rami" else ["ferro_nuovo", "ferro_arrugginito", "punta_di_legno_indurita"])
    vomere = estrai("vomere", "struttura", "vomere", ammessi=vom_ok) if tipo != "erpice_di_rami" else "punta_di_legno_indurita"
    gio = estrai("giogo", "struttura", "giogo", ammessi=(["niente", "giogo_da_collo", "giogo_da_testa"] if tipo.startswith("aratro") else ["niente", "giogo_da_collo"]))
    seg_ok = ["terra_attaccata", "erba_cresciuta_attorno", "niente"]
    if tipo.startswith("aratro"): seg_ok.insert(1, "stegola_rotta_legata")
    if tipo == "erpice_a_telaio": seg_ok.insert(1, "denti_mancanti")
    segni = estrai_molti("segni", "sopra_addosso", "segni", ammessi=seg_ok)
    posa = estrai("posa", "attorno", "posa")
    suolo = estrai("suolo", "attorno", "suolo", ammessi=(["arato", "stoppie", "erba"] if posa == "nel_solco" else ["terra_battuta", "erba"] if posa == "appoggiato_al_muro" else None))
    legno, finitura, stato = C.legno_scelto, C.finitura, C.stato
    Lm = misura("lungo"); Wm = misura("largo")
    if tipo.startswith("erpice"): Lm = min(max(Lm * 0.6, 1.1), 2.0); Wm = max(Wm, 0.8)
    m = dict(lungo=round(Lm, 2), largo=round(Wm, 2))
    sc = dict(tipo=tipo, vomere=vomere if tipo != "erpice_di_rami" else None, giogo=gio, segni=segni, posa=posa, suolo=suolo, legno=legno, finitura=finitura, stato=stato)
    mat_v = materiali(C, vomere); cort = finitura == "con_corteccia"
    prima = segna(L)
    if tipo == "aratro_a_chiodo": info = aratro_chiodo(C, Lm, mat_v, segni)
    elif tipo == "aratro_a_ruote_con_versoio": info = aratro_ruote(C, Lm, mat_v, segni)
    elif tipo == "erpice_a_telaio": info = erpice_telaio(C, Lm, Wm, mat_v, segni, cort)
    else: info = erpice_rami(C, Lm, Wm, segni)
    if "terra_attaccata" in segni and info["punti_zolle"]: zolle(C, info["punti_zolle"], int(rr.integers(10, 22)), 0.025)
    # posa: nel solco (com'è), coricato o capovolto, appoggiato al muro
    yaw = rr.normal(0, 0.15); muro_y = None
    if posa == "nel_solco":
        Rm = Rz(yaw); trasforma(L, prima, Rm, np.array([0, 0, -0.035 if tipo.startswith("aratro") else (0.04 if tipo == "erpice_di_rami" else -0.06)]))   # i rami stanno sulle creste delle zolle
    elif posa == "lasciato_a_terra":
        if tipo == "aratro_a_ruote_con_versoio": Rm = Rz(yaw) @ Ry(math.radians(rr.uniform(-6, -2)))   # resta sulle ruote e sul ceppo, stegole a terra
        elif tipo.startswith("aratro"): Rm = Rz(yaw) @ Rx(rr.choice([-1, 1]) * math.radians(rr.uniform(68, 80)))
        elif tipo == "erpice_a_telaio" and rr.random() < 0.55: Rm = Rz(yaw) @ Rx(math.pi)              # capovolto coi denti all'aria (caso reale)
        else: Rm = Rz(yaw)
        trasforma(L, prima, Rm, np.zeros(3)); lo, hi = estremi(L, prima); trasforma(L, prima, np.eye(3), np.array([0, 0, -lo[2] - 0.01]))
    else:
        Rm = Rx(math.radians(rr.uniform(66, 74))) @ Rz(math.pi / 2 + rr.normal(0, 0.05))
        trasforma(L, prima, Rm, np.zeros(3)); lo, hi = estremi(L, prima)
        muro_y = 0.55; trasforma(L, prima, np.eye(3), np.array([-(lo[0] + hi[0]) / 2, muro_y - 0.03 - hi[1], -lo[2] - 0.005]))
    lo, hi = estremi(L, prima)
    if gio != "niente":                                                        # il giogo staccato, a terra davanti alla bure o accanto
        if posa == "nel_solco": gc = [hi[0] + 0.3, rr.normal(0, 0.15), 0.0]
        elif posa == "appoggiato_al_muro": gc = [hi[0] + 0.6, muro_y - 0.35, 0.0]
        else: gc = [rr.uniform(lo[0] + 0.3, hi[0] - 0.3), lo[1] - 0.3, 0.0]
        giogo(C, gio, gc, rr.uniform(-0.6, 0.6)); lo2, hi2 = estremi(L, prima); lo, hi = np.minimum(lo, lo2), np.maximum(hi, hi2)
    X0, X1 = lo[0] - 0.5, hi[0] + 0.5
    if muro_y is not None and X1 - X0 < 2.6: X0, X1 = (X0 + X1) / 2 - 1.3, (X0 + X1) / 2 + 1.3   # il muro di casa non è un pilastro
    Y0, Y1 = lo[1] - 0.5, (muro_y + 0.25 if muro_y is not None else hi[1] + 0.5)
    if not SOLO:
        suolo_campo(C, suolo, X0, X1, Y0, Y1)
        if muro_y is not None: C.muro_casa(X0 + 0.1, X1 - 0.1, muro_y, max(hi[2] + rr.uniform(0.6, 1.0), 2.2))
        if "erba_cresciuta_attorno" in segni:                                  # erba alta cresciuta attorno e attraverso l'attrezzo
            for _ in range(int((hi[0] - lo[0] + 0.6) * (hi[1] - lo[1] + 0.6) * 25)):
                C.ciuffo([rr.uniform(lo[0] - 0.3, hi[0] + 0.3), rr.uniform(lo[1] - 0.3, min(hi[1] + 0.3, (muro_y or 9) - 0.05)), 0.0], [0, 0, 1], int(rr.integers(5, 10)), alto=0.3)
    righe = [f"{tipo.replace('_', ' ')}" + (f" · {vomere.replace('_', ' ')}" if tipo != "erpice_di_rami" else "") + (f" · {gio.replace('_', ' ')}" if gio != "niente" else ""),
             f"{posa.replace('_', ' ')} · " + (", ".join(x.replace("_", " ") for x in segni if x != "niente") or "niente"),
             f"{suolo.replace('_', ' ')} · {stato} · {legno} · {finitura.replace('_', ' ')}"]
    return sc, m, righe, [X1 - X0, Y1 - Y0, max(hi[2] + 0.3, 1.2)]
