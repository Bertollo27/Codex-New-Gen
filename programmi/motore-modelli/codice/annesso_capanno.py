# Capanno degli attrezzi (annesso del cortile): costruttore per annesso.py (ANNESSO=capanno). Thread «Creare annessi e cortili del villaggio», 25/12.
# Tipi dalla scheda ricerca-reale/schede-variabili/capanno.json: a sé su pali infissi, a sé su dormiente e pietre angolari, addossato alla casa.
# Pareti di assi verticali sui correnti, di assi orizzontali fra i pali, di graticcio o di graticcio intonacato; porta di tavole con le traverse
# a Z chiusa, socchiusa o spalancata (si vede dentro), nottola di legno, cappio di corda o chiavistello di ferro; feritoia o finestrella con sportello.
# Dentro attrezzi appesi, vanghe e zappe, barile, ceste, sacchi; fuori scala a pioli, mola, barella, ceppo coi cunei.
# Asse mancante dal caso reale (fienili e capanni vecchi): vuoto dal piede alla traversa alta, traverse che si vedono dentro, moncone scheggiato
# inchiodato in basso, chiodi che sporgono. Facciata con la porta verso y<0, suolo a z=0.
import math
import numpy as np
import annesso_geo as G
from annesso_geo import lin, smooth, rumore
from annesso_tettoia import attrezzi, ceppo_con_ascia, rattoppo_falda, spacco
from annesso_granaio import sacco


def ferro(C):
    if "ferro" not in C.L.mat: C.L.materiale("ferro", G.sporca(G.t_tinta([0.21, 0.19, 0.17], 0.55), C.n(), [0.36, 0.2, 0.1], 0.35, macchia=12))


def ruota_ultimi(L, n0, Rm, c):
    """Ruota (matrice Rm attorno al punto c) i pezzi aggiunti dopo l'istantanea n0 (per i solidi fatti col tornio attorno a z)."""
    c = np.asarray(c, float)
    for k, v in L.dati.items():
        for i in range(n0.get(k, 0), len(v)):
            Vv, F, UV = v[i]; v[i] = ((np.asarray(Vv) - c) @ Rm.T + c, F, UV)


def chiodo(C, p, en, lungo=0.03):
    ferro(C); p = np.asarray(p, float); en = np.asarray(en, float)
    G.verga(C.L, "ferro", np.array([p, p + en * lungo + C.rr.normal(0, 0.004, 3)]), 0.0028, C.n(), rastrema=0.3, k=5)


def parete_assi(C, A, B, z0, zt, nrm, bb, marce, mancante, mat_rail="asse2"):
    """Assi ritte una per una sui due correnti di dentro; bb = buchi (s0, s1, za, zb); mancante = indice dell'asse caduta o None.
    Il piede può essere marcito (bordo sfrangiato, legno nero e muschio)."""
    L, rr = C.L, C.rr
    A_, B_ = np.asarray(A, float), np.asarray(B, float); d = (B_ - A_) / np.linalg.norm(B_ - A_); Lw = float(np.linalg.norm(B_ - A_))
    ex = np.r_[d, 0]; en = np.array(nrm, float); s = 0.0; k = 0
    zmin = float(np.min(zt(np.linspace(0, Lw, 9))))
    rails = [z0 + 0.22, min(z0 + 1.55, zmin - 0.12)]
    for zz in rails: G.asse(L, mat_rail, np.r_[A_, zz], np.r_[B_, zz], 0.09, 0.035, en, C.n(), storta=0.004)
    while s < Lw - 0.02:
        w = min(rr.uniform(0.15, 0.27), Lw - s); sc_ = s + w / 2; top = float(zt(sc_)); o = np.r_[A_ + d * s + en[:2] * 0.03, z0]
        mat = "asse" if rr.random() < 0.6 else "asse2"; wv = w - rr.uniform(0.004, 0.012)
        buco = [b for b in bb if b[0] < sc_ < b[1]]
        if buco:
            za, zb_ = buco[0][2], buco[0][3]
            if za - z0 > 0.05: C.asse_rosicchiata(o, ex, [0, 0, 1], en, wv, za - z0, 0.022, morsi=False, mat=mat)
            if top - zb_ > 0.05: C.asse_rosicchiata(np.r_[o[:2], zb_], ex, [0, 0, 1], en, wv, top - zb_, 0.022, morsi=False, mat=mat)
        elif mancante is not None and k == mancante:
            # asse caduta: moncone scheggiato in basso, chiodi rimasti sulle traverse
            hs = rr.uniform(0.12, 0.32)
            ot = o + ex * wv + np.array([0, 0, hs])
            C.asse_rosicchiata(ot, -ex, [0, 0, -1], en, wv, hs, 0.022, morsi=False, mat="asse_marcia" if marce else mat, mat_morso="asse2", marcio=True)
            for zz in rails[1:]:
                for xx in (0.25, 0.75):
                    chiodo(C, np.r_[A_ + d * (s + w * xx) + en[:2] * 0.017, zz + rr.normal(0, 0.01)], en, rr.uniform(0.015, 0.035))
            for xx in (0.3, 0.7):                                                    # fori dei chiodi tolti dal corrente basso: due chiodi piegati
                chiodo(C, np.r_[A_ + d * (s + w * xx) + en[:2] * 0.017, rails[0] + 0.01], en + [0, 0, -0.6], 0.02)
        elif marce:
            hm = rr.uniform(0.1, 0.24)
            C.asse_rosicchiata(o, ex, [0, 0, 1], en, wv, hm, 0.022, morsi=False, mat="asse_marcia", mat_morso="asse_marcia", marcio=True)
            C.asse_rosicchiata(o + [0, 0, hm], ex, [0, 0, 1], en, wv, top - z0 - hm, 0.022, morsi=False, mat=mat)
        else:
            C.asse_rosicchiata(o, ex, [0, 0, 1], en, wv, top - z0, 0.022, morsi=False, mat=mat)
        s += w; k += 1
    return k


def parete_orizzontale(C, A, B, z0, zt, nrm, bb, marce, mancante, r_palo):
    """Assi orizzontali spesse incastrate nelle scanalature dei pali (Bohlenständerbau): pali intermedi ogni ≤1,5 m, file di assi
    fra un palo e l'altro, sopra la quota più bassa il timpano chiuso con assi ritte tagliate sulla falda."""
    L, rr = C.L, C.rr
    A_, B_ = np.asarray(A, float), np.asarray(B, float); d = (B_ - A_) / np.linalg.norm(B_ - A_); Lw = float(np.linalg.norm(B_ - A_))
    en = np.array(nrm, float); ex = np.r_[d, 0]
    n_camp = max(1, int(math.ceil(Lw / 1.5))); ss = np.linspace(0, Lw, n_camp + 1)
    zmin = float(np.min(zt(np.linspace(0, Lw, 9))))
    for s_ in ss[1:-1]:
        C.palo(np.r_[A_ + d * s_, 0.0], zmin + 0.02, r_palo * 0.85, squadrato=True, corteccia=False, inclina=[0, 0, 0])
    righe = []; z = z0
    while z < zmin - 0.06:
        h = min(rr.uniform(0.18, 0.3), zmin - z); righe.append((z, h)); z += h
    miss = None
    if mancante is not None and len(righe) > 2: miss = (int(rr.integers(n_camp)), int(rr.integers(1, len(righe) - 1)))
    for ic in range(n_camp):
        sa, sb = ss[ic] + r_palo * 0.5, ss[ic + 1] - r_palo * 0.5
        for ir, (za, h) in enumerate(righe):
            mat = "asse_marcia" if (marce and ir == 0) else ("asse" if rr.random() < 0.6 else "asse2")
            pezzi = [(sa, sb)]
            for b in bb:
                if b[2] < za + h / 2 < b[3]:
                    nuovi = []
                    for (p0, p1) in pezzi:
                        if b[1] <= p0 or b[0] >= p1: nuovi.append((p0, p1)); continue
                        if b[0] - p0 > 0.06: nuovi.append((p0, b[0]))
                        if p1 - b[1] > 0.06: nuovi.append((b[1], p1))
                    pezzi = nuovi
            if miss == (ic, ir):
                # asse caduta: ne resta un pezzo spaccato a un capo, chiodi di legno (cavicchi) che sporgono dal palo
                p0, p1 = pezzi[0]; lr = rr.uniform(0.15, 0.35) * (p1 - p0)
                a = np.r_[A_ + d * p0, za + h / 2]; G.asse(L, mat, a, a + ex * lr, h * rr.uniform(0.55, 0.8), 0.045, en, C.n(), storta=0.004)
                for t in (0.3, 0.7): chiodo(C, np.r_[A_ + d * (p1 - 0.01) + en[:2] * 0.03, za + h * t], -ex + en * 0.3, 0.025)
                continue
            for (p0, p1) in pezzi:
                a = np.r_[A_ + d * p0, za + h / 2 + rr.normal(0, 0.003)]; b = np.r_[A_ + d * p1, za + h / 2 + rr.normal(0, 0.003)]
                G.asse(L, mat, a, b, h - rr.uniform(0.004, 0.014), rr.uniform(0.04, 0.055), en, C.n(), storta=0.003, insella=rr.uniform(0, 0.006))
    zr = righe[-1][0] + righe[-1][1] if righe else z0
    zmax = float(np.max(zt(np.linspace(0, Lw, 9))))
    if zmax - zr > 0.05:                                                             # timpano: assi ritte fino alla falda
        s = 0.0
        while s < Lw - 0.02:
            w = min(rr.uniform(0.16, 0.26), Lw - s); top = float(zt(s + w / 2))
            if top - zr > 0.04:
                C.asse_rosicchiata(np.r_[A_ + d * s + en[:2] * 0.03, zr - 0.04], ex, [0, 0, 1], en, w - 0.008, top - zr + 0.04, 0.022, morsi=False, mat="asse2")
            s += w
    return righe


def porta_tavole(C, px, pw, y, zb, ph, apertura, chiusura, ferri, marce=False):
    """Porta di tavole con le traverse a Z (dentro), cardini di cuoio o bandelle di ferro, si apre verso fuori; telaio con stipiti e architrave."""
    L, rr = C.L, C.rr
    for xx in (px - 0.04, px + pw + 0.04):
        G.asse(L, "palo", [xx, y, zb - 0.02], [xx, y, zb + ph + 0.06], 0.08, 0.08, [0, -1, 0], C.n(), smusso=0.012, storta=0.004)
    G.asse(L, "palo", [px - 0.14, y, zb + ph + 0.07], [px + pw + 0.14, y, zb + ph + 0.07], 0.1, 0.09, [0, -1, 0], C.n(), smusso=0.012)
    G.asse(L, "asse2", [px - 0.06, y + 0.01, zb + 0.01], [px + pw + 0.06, y + 0.01, zb + 0.01], 0.12, 0.05, [0, 0, 1], C.n())      # soglia
    ap = {"chiusa": 0.0, "socchiusa": rr.uniform(0.3, 0.65), "spalancata": rr.uniform(1.45, 1.85)}[apertura]
    hinge = np.array([px + 0.005, y - 0.06, zb + 0.03]); dd = np.array([math.cos(ap), -math.sin(ap), 0.0]); nr = np.cross(dd, [0, 0, 1])
    n_ = int(rr.integers(3, 5)); wa = (pw - 0.01) / n_; hp = ph - 0.04
    for k in range(n_):
        C.asse_rosicchiata(hinge + dd * (k * wa), dd, [0, 0, 1], nr, wa - 0.005, hp, 0.026, morsi=False, mat="asse" if k % 2 else "asse2",
                           mat_morso="asse_marcia" if marce else "asse2", marcio=marce and k != 1)
    tz = (0.2, hp - 0.25)
    for zz in tz:
        G.asse(L, "asse2", hinge + dd * 0.04 + [0, 0, zz] - nr * 0.04, hinge + dd * (pw - 0.04) + [0, 0, zz] - nr * 0.04, 0.11, 0.026, -nr, C.n())
    G.asse(L, "asse2", hinge + dd * 0.08 + [0, 0, tz[0] + 0.05] - nr * 0.04, hinge + dd * (pw - 0.08) + [0, 0, tz[1] - 0.05] - nr * 0.04, 0.09, 0.026, -nr, C.n())
    if ferri:                                                                       # bandelle di ferro a punta con chiodi, sui cardini piantati nello stipite
        ferro(C)
        for zz in tz:
            a = hinge + [0, 0, zz] + nr * 0.015; G.estrudi(L, "ferro", np.array([a - dd * 0.03, a + dd * pw * 0.55]), G.rettangolo(0.05, 0.006, 0.002), su=[0, 0, 1],
                                                            scala=np.array([[1, 1], [0.5, 1]]), tappi=True)
            for t in np.linspace(0.08, pw * 0.5, 4): chiodo(C, a + dd * t, nr, 0.006)
            G.verga(L, "ferro", np.array([[px - 0.04, y - 0.045, zb + zz - 0.04], [px - 0.04, y - 0.045, zb + zz + 0.08]]), 0.009, C.n(), rastrema=0, k=6)
    else:
        for zz in tz:
            G.asse(L, "cuoio", hinge + [0, 0, zz] - dd * 0.07 + nr * 0.006, hinge + dd * 0.1 + [0, 0, zz] + nr * 0.006, 0.06, 0.007, nr, C.n())
            for t in (-0.05, 0.06): chiodo(C, hinge + [0, 0, zz] + dd * t + nr * 0.01, nr, 0.006)
    # chiusura sul lato libero
    libero = hinge + dd * (pw - 0.06) + [0, 0, ph * 0.52]; stip = np.array([px + pw + 0.04, y - 0.045, zb + ph * 0.52])
    if chiusura == "nottola_di_legno":
        rot = 0.0 if apertura == "chiusa" else math.pi / 2 * rr.uniform(0.8, 1.0)
        dn = np.array([math.cos(rot) * -1, 0, math.sin(rot)])
        G.asse(L, "asse2", stip - [0, 0.01, 0] - dn * 0.06, stip - [0, 0.01, 0] + dn * 0.1, 0.045, 0.024, [0, -1, 0], C.n(), smusso=0.006)
        G.verga(L, "palo", np.array([stip + [0, 0.02, 0], stip - [0, 0.035, 0]]), 0.011, C.n(), rastrema=0, k=6)
    elif chiusura == "cappio_di_corda":
        G.verga(L, "palo", np.array([stip + [0.02, 0.02, 0], stip + [0.02, -0.08, 0.02]]), 0.012, C.n(), rastrema=0.2, k=6)
        aa = np.linspace(0, 2 * math.pi, 14); cc = libero + nr * 0.02
        G.estrudi(L, "corda", np.array([cc + nr * 0.03 * (1 + math.cos(t)) + [0, 0, 0.045 * math.sin(t)] for t in aa]), G.tondo(0.006, 5), tappi=False)
        if apertura == "chiusa": G.estrudi(L, "corda", np.array([cc + nr * 0.05, (cc + stip) / 2 + [0, -0.03, -0.03], stip + [0.02, -0.06, 0.02]]), G.tondo(0.006, 5), tappi=False)
    else:                                                                           # chiavistello: barra di ferro che scorre in due staffe, maniglia piegata
        ferro(C); a = libero + nr * 0.03 - dd * 0.2; b = a + dd * (0.3 if apertura == "chiusa" else 0.18)
        G.verga(L, "ferro", np.array([a, b]), 0.009, C.n(), rastrema=0, k=6)
        for t in (0.04, 0.16):
            q = a + dd * t; G.estrudi(L, "ferro", np.array([q + nr * -0.012 + [0, 0, -0.014], q + nr * 0.012 + [0, 0, -0.014], q + nr * 0.012 + [0, 0, 0.014], q + nr * -0.012 + [0, 0, 0.014]]), G.rettangolo(0.012, 0.004, 0.001), tappi=False)
        G.verga(L, "ferro", np.array([a + dd * 0.1, a + dd * 0.1 + nr * 0.05, a + dd * 0.1 + nr * 0.05 + [0, 0, -0.03]]), 0.006, C.n(), rastrema=0, k=5)
        G.asse(L, "ferro", stip + [-0.02, -0.01, -0.03], stip + [-0.02, -0.01, 0.03], 0.03, 0.006, [0, -1, 0], C.n())
    return ap


def barile(C, c, h=None, r=None):
    """Barile a doghe: doghe curve una per una (fughe e piccole differenze), cerchi di nocciolo legati o di ferro, coperchio di tavole."""
    L, rr = C.L, C.rr; c = np.asarray(c, float); h = h or rr.uniform(0.6, 0.8); r = r or rr.uniform(0.21, 0.26); re = r * 0.84
    nd = int(rr.integers(14, 19)); t = np.linspace(0, 1, 9)
    for k in range(nd):
        a = (k + rr.uniform(-0.05, 0.05)) / nd * 2 * math.pi; rad = np.array([math.cos(a), math.sin(a), 0.0]); tg = np.array([-math.sin(a), math.cos(a), 0.0])
        rk = re + (r - re) * np.sin(math.pi * t) + rr.normal(0, 0.002)
        P = c + rad[None] * rk[:, None] + np.c_[np.zeros(9), np.zeros(9), t * h]
        wv = 2 * math.pi * rk / nd - 0.003
        G.estrudi(L, "asse" if k % 3 else "asse2", P, G.rettangolo(1.0, 0.018, 0.003), scala=np.c_[wv, np.ones(9)], su=tg, tappi=True)
    cerchi_ferro = rr.random() < 0.4
    if cerchi_ferro: ferro(C)
    for tt in (0.08, 0.24, 0.76, 0.92):
        rk = re + (r - re) * math.sin(math.pi * tt) + 0.011; aa = np.linspace(0, 2 * math.pi, 40)
        P = np.c_[c[0] + rk * np.cos(aa), c[1] + rk * np.sin(aa), np.full(40, c[2] + tt * h)]
        if cerchi_ferro: G.estrudi(L, "ferro", P, G.rettangolo(0.006, 0.035, 0.002), su=[0, 0, 1], tappi=False)
        else:
            for dz in (-0.008, 0.008): G.estrudi(L, C.verga_mat(), P + [0, 0, dz], G.tondo(0.007, 5), tappi=False)
    G.tornio(L, "asse2", [(0.0, h - 0.03), (re - 0.012, h - 0.03), (re - 0.012, h - 0.05)], c, k=24, seme=C.n())
    for x in (-0.3, 0.3): G.asse(L, "asse2", c + [-re * 0.8, x * re, h - 0.02], c + [re * 0.8, x * re, h - 0.02], 0.04, 0.02, [0, 0, 1], C.n())


def cesta(C, c, r, h, rovescia=False):
    L = C.L; c = np.asarray(c, float); aa = np.linspace(0, 2 * math.pi, 34)
    for zz in np.arange(0.006, h, 0.015):
        t = zz / h; rz = r * (0.72 + 0.28 * t) if not rovescia else r * (1.0 - 0.28 * t)
        G.estrudi(L, C.verga_mat(), np.c_[c[0] + rz * np.cos(aa), c[1] + rz * np.sin(aa), c[2] + zz + 0.003 * np.sin(aa * 9 + zz * 80)], G.tondo(0.0065, 5), tappi=False)
    for a in np.linspace(0, 2 * math.pi, 12, endpoint=False):                       # montanti
        r0, r1 = (r * 0.72, r) if not rovescia else (r, r * 0.72)
        G.verga(L, "verga", np.array([c + [r0 * math.cos(a), r0 * math.sin(a), 0], c + [r1 * math.cos(a), r1 * math.sin(a), h]]), 0.005, C.n(), rastrema=0, k=5)
    rt = r if not rovescia else r * 0.72
    G.estrudi(L, "verga2", np.c_[c[0] + rt * np.cos(aa), c[1] + rt * np.sin(aa), np.full(34, c[2] + h)], G.tondo(0.012, 6), tappi=False)


def vanga_zappa(C, base, verso, incl, tipo):
    """Attrezzo appoggiato alla parete: base a terra, verso = direzione orizzontale verso la parete, incl = pendenza."""
    L, rr = C.L, C.rr; ferro(C); base = np.asarray(base, float); vs = np.asarray(verso, float)
    ax = vs * math.sin(incl) + np.array([0, 0, math.cos(incl)]); lat = np.cross(ax, vs); lat /= np.linalg.norm(lat)
    if tipo == "vanga":                                                             # pala di legno col puntale di ferro, manico a stampella
        G.asse(L, "asse2", base + ax * 0.02, base + ax * 0.32, 0.17, 0.022, vs, C.n(), smusso=0.005)
        G.asse(L, "ferro", base + ax * 0.0, base + ax * 0.06, 0.18, 0.03, vs, C.n(), smusso=0.004)
        top = base + ax * 1.15; G.verga(L, "palo", np.array([base + ax * 0.3, top]), 0.018, C.n(), rastrema=0.05, k=8)
        G.verga(L, "palo", np.array([top - lat * 0.07, top + lat * 0.07]), 0.015, C.n(), rastrema=0, k=7)
    elif tipo == "zappa":
        top = base + ax * 1.25; G.verga(L, "palo", np.array([base + ax * 0.05, top]), 0.017, C.n(), rastrema=0.05, k=8)
        G.asse(L, "ferro", base + ax * 0.05, base + ax * 0.05 - vs * 0.22 + [0, 0, -0.03], 0.13, 0.008, ax, C.n(), smusso=0.003)
    else:                                                                           # forca di ferro a due rebbi
        top = base + ax * 1.4; G.verga(L, "palo", np.array([base + ax * 0.25, top]), 0.017, C.n(), rastrema=0.05, k=8)
        for s_ in (-1, 1): G.verga(L, "ferro", np.array([base + ax * 0.26, base + ax * 0.2 + lat * 0.05 * s_, base + lat * 0.05 * s_]), 0.006, C.n(), rastrema=0.6, k=5)


def scala_pioli(C, piede, cima):
    L, rr = C.L, C.rr; piede = np.asarray(piede, float); cima = np.asarray(cima, float)
    ax = cima - piede; Ls = np.linalg.norm(ax); ax /= Ls; lat = np.cross(ax, [0, 0, 1]); lat /= np.linalg.norm(lat)
    for s_ in (-1, 1):
        G.verga(L, "palo_corteccia" if C.finitura == "con_corteccia" else "palo", np.linspace(piede + lat * 0.2 * s_, cima + lat * 0.17 * s_, 6), 0.03, C.n(), rastrema=0.15, k=8)
    for t in np.arange(0.28, Ls - 0.1, 0.3):
        w = 0.2 - 0.03 * t / Ls; p = piede + ax * t
        if rr.random() < 0.07 * C.st: continue                                      # piolo perso
        G.verga(L, "palo", np.array([p - lat * (w + 0.03), p + lat * (w + 0.03)]), 0.016, C.n(), rastrema=0, k=7)


def mola(C, c, ang):
    """Mola da affilare: ruota di arenaria sull'asse con la manovella, su un cavalletto, mezzo tronco scavato con l'acqua sotto."""
    L, rr = C.L, C.rr; ferro(C); c = np.asarray(c, float); d = np.array([math.cos(ang), math.sin(ang), 0.0]); e = np.array([-d[1], d[0], 0.0])
    if "arenaria" not in L.mat: L.materiale("arenaria", G.t_pietra(C.n(), {**C.PI, "tinte": [[0.62, 0.55, 0.44], [0.56, 0.49, 0.39], [0.67, 0.6, 0.49]]}))
    R_ = rr.uniform(0.25, 0.33); sp = rr.uniform(0.07, 0.1); hz = R_ + 0.22
    for s_ in (-1, 1):                                                               # due fiancate ad A
        b = c + d * 0.22 * s_
        for t in (-1, 1): G.verga(L, "palo", np.array([b + e * 0.32 * t, b + [0, 0, hz + 0.02]]), 0.03, C.n(), rastrema=0.05, k=8)
        G.verga(L, "palo", np.array([b - e * 0.24 + [0, 0, 0.22], b + e * 0.24 + [0, 0, 0.22]]), 0.022, C.n(), rastrema=0, k=7)
    n0 = {k: len(v) for k, v in L.dati.items()}
    G.tornio(L, "arenaria", [(0.0, -sp / 2), (R_ - 0.01, -sp / 2), (R_, -sp / 2 + 0.01), (R_ - 0.004 * C.st, 0.0), (R_, sp / 2 - 0.01), (R_ - 0.01, sp / 2), (0.0, sp / 2)], [0, 0, 0], k=36, seme=C.n(), irr=0.01)
    Rm = np.stack([e, np.array([0, 0, 1.0]), d], 1)                                 # asse del tornio (z) lungo d
    ruota_ultimi(L, n0, Rm, [0, 0, 0])
    for k_, v in L.dati.items():
        for i in range(n0.get(k_, 0), len(v)):
            Vv, F, UV = v[i]; v[i] = (np.asarray(Vv) + c + [0, 0, hz], F, UV)
    ax0 = c + [0, 0, hz]; G.verga(L, "ferro", np.array([ax0 - d * 0.3, ax0 + d * 0.34]), 0.012, C.n(), rastrema=0, k=6)
    m0 = ax0 + d * 0.34; G.verga(L, "ferro", np.array([m0, m0 + e * 0.16, m0 + e * 0.16 + d * 0.1]), 0.01, C.n(), rastrema=0, k=6)
    G.verga(L, "palo", np.array([m0 + e * 0.16 + d * 0.1, m0 + e * 0.16 + d * 0.22]), 0.017, C.n(), rastrema=0, k=7)
    tb = c + [0, 0, 0.12]; G.verga(L, "palo_corteccia", np.array([tb - e * 0.42, tb + e * 0.42]), 0.12, C.n(), rastrema=0, k=14)   # trogolo a mezzo tronco
    if "acqua" not in L.mat: L.materiale("acqua", dict(col=lin(np.array([0.16, 0.17, 0.13]))[None, None, :] * np.ones((8, 8, 3)), alt=np.zeros((8, 8)), tile=(1, 1), ruvido=0.06, forza=0.1))
    Q = np.array([[tb - e * 0.4 - d * 0.08 + [0, 0, 0.122], tb - e * 0.4 + d * 0.08 + [0, 0, 0.122]], [tb + e * 0.4 - d * 0.08 + [0, 0, 0.122], tb + e * 0.4 + d * 0.08 + [0, 0, 0.122]]])
    G.foglio(L, "acqua", 2, 2, Q, Q[..., :2])


def barella(C, c, ang):
    """Barella da trasporto (carriola a mano): due stanghe, piano di stecche e sponde basse, quattro piedini; posata a terra."""
    L, rr = C.L, C.rr; c = np.asarray(c, float); d = np.array([math.cos(ang), math.sin(ang), 0.0]); e = np.array([-d[1], d[0], 0.0])
    for s_ in (-1, 1):
        b = c + e * 0.27 * s_ + [0, 0, 0.17]; G.verga(L, "palo", np.array([b - d * 0.95, b + d * 0.95]), 0.025, C.n(), rastrema=0.05, k=8)
        for t in (-0.42, 0.42): G.verga(L, "palo", np.array([b + d * t, b + d * t - [0, 0, 0.17]]), 0.022, C.n(), rastrema=0, k=6)
        G.asse(L, "asse2", b + d * -0.45 + e * -0.02 * s_ + [0, 0, 0.08], b + d * 0.45 + e * -0.02 * s_ + [0, 0, 0.08], 0.13, 0.02, e, C.n())
    for t in np.linspace(-0.42, 0.42, 7):
        G.asse(L, "asse" if rr.random() < 0.5 else "asse2", c + d * t - e * 0.29 + [0, 0, 0.195], c + d * t + e * 0.29 + [0, 0, 0.195], 0.11, 0.02, [0, 0, 1], C.n())
    for _ in range(rr.integers(2, 5)):
        G.sasso(L, "pietra", c + d * rr.uniform(-0.3, 0.3) + e * rr.uniform(-0.15, 0.15) + [0, 0, 0.26], [rr.uniform(0.1, 0.18), rr.uniform(0.08, 0.14), rr.uniform(0.06, 0.1)], C.n(), sud=2, squadra=0.3)


def capanno(C, R, SC, estrai, estrai_molti, misura, avvisi):
    L, rr = C.L, C.rr
    tipo = estrai("tipo", "forma_base", "tipo")
    addoss = tipo == "addossato_alla_casa"
    ftetto = "una_falda" if addoss else estrai("forma_del_tetto", "forma_base", "forma_del_tetto")
    pareti = estrai("pareti", "struttura", "pareti")
    manto = estrai("tetto", "struttura", "tetto")
    finitura = C.finitura
    if finitura == "imbiancato_a_calce" and pareti == "graticcio":                  # la calce va sull'intonaco o sulle assi
        pareti = "graticcio_intonacato"
    porta = estrai("porta", "struttura", "porta")
    chiusura = estrai("chiusura", "struttura", "chiusura")
    finestra = estrai("luce", "struttura", "finestra")
    dentro = estrai_molti("dentro", "sopra_addosso", "dentro", vuoto="__")
    assi_ = pareti in ("assi_verticali", "assi_orizzontali_nei_pali")
    seg_ok = ["assi_marce_al_piede", "asse_mancante", "muschio_sul_tetto", "rattoppo", "niente"]
    if not assi_: seg_ok = [s for s in seg_ok if s not in ("assi_marce_al_piede", "asse_mancante")]
    if manto == "zolle": seg_ok.remove("muschio_sul_tetto")
    segni = estrai_molti("segni", "sopra_addosso", "segni", ammessi=seg_ok)
    fuori = estrai_molti("fuori", "attorno", "fuori")
    suolo = estrai("suolo", "attorno", "suolo")
    legno, stato = C.legno_scelto, C.stato
    sc = dict(tipo=tipo, forma_del_tetto=ftetto, pareti=pareti, tetto=manto, porta=porta, chiusura=chiusura, luce=finestra, dentro=dentro, segni=segni,
              fuori=fuori, suolo=suolo, legno=legno, finitura=finitura, stato=stato)
    W = misura("larghezza"); P_ = misura("profondita"); Hg = misura("altezza_gronda")
    PEND = {"paglia": rr.uniform(42, 50), "zolle": rr.uniform(18, 28)}.get(manto, rr.uniform(24, 34))
    if ftetto == "una_falda" and manto == "paglia": P_ = min(P_, 1.6)
    m = dict(larghezza=round(W, 2), profondita=round(P_, 2), altezza_gronda=round(Hg, 2), pendenza=round(PEND, 1))
    x0, x1, y0, y1 = -W / 2, W / 2, -P_ / 2, P_ / 2; T = math.tan(math.radians(PEND))
    cort = finitura == "con_corteccia"; marce = "assi_marce_al_piede" in segni; mancante = "asse_mancante" in segni
    if (marce or mancante) and "asse_marcia" not in L.mat:
        L.materiale("asse_marcia", G.sporca(G.sporca(G.t_legno(C.n(), C.LG, 1.9), C.n(), [0.14, 0.12, 0.09], 0.7, macchia=8), C.n(), [0.28, 0.33, 0.16], 0.3, macchia=5))
    if pareti == "graticcio_intonacato":
        L.materiale("argilla", G.t_argilla(C.n(), calce=(finitura == "imbiancato_a_calce"), stato=C.st))
    # ---- suolo
    GX0, GX1, GY0, GY1 = x0 - 1.4, x1 + 1.4, y0 - 1.6, y1 + (0.5 if addoss else 1.0)
    C.suolo(GX0, GX1, GY0, GY1, {"erba_rada": "erba_rada", "terra_battuta": "terra_battuta", "fango": "fango"}[suolo], sterco=0.03)
    if suolo == "erba_rada":
        for _ in range(110):
            p = [rr.uniform(GX0, GX1), rr.uniform(GY0, GY1), 0.0]
            if x0 - 0.1 < p[0] < x1 + 0.1 and y0 - 0.1 < p[1] < y1 + 0.1: continue
            C.ciuffo(p, [0, 0, 1], rr.integers(5, 11), alto=rr.uniform(0.1, 0.32))
    zfront = Hg; zback = zfront + (P_ * T if ftetto == "una_falda" else 0.0)
    if addoss: C.muro_casa(x0 - 1.3, x1 + 1.3, y1 + 0.02, max(2.9, zback + 1.1))
    # ---- base: pali infissi, o dormiente su pietre angolari
    zb = 0.0; rp = rr.uniform(0.06, 0.08)
    if tipo == "a_se_su_dormiente_e_pietre":
        nomi = C.pietre()
        for xa in (x0, x1):
            for ya in (y0, y1): C.pietra_posata(nomi[int(rr.integers(len(nomi)))], [xa, ya, 0.06], [0.34, 0.32, 0.16], rr.uniform(0, 0.4), inclina=rr.normal(0, 0.02))
        zs = 0.14; zb = zs + 0.14
        for (a, b) in (((x0 - 0.12, y0), (x1 + 0.12, y0)), ((x0 - 0.12, y1), (x1 + 0.12, y1))):
            G.asse(L, "palo", [a[0], a[1], zs + 0.07], [b[0], b[1], zs + 0.07], 0.15, 0.14, [0, 0, 1], C.n(), smusso=0.015, storta=0.006)
        for xa in (x0, x1): G.asse(L, "palo", [xa, y0 + 0.08, zs + 0.065], [xa, y1 - 0.08, zs + 0.065], 0.14, 0.13, [0, 0, 1], C.n(), smusso=0.015)
    sq = tipo == "a_se_su_dormiente_e_pietre" or (not cort and rr.random() < 0.5)
    angoli = [(x0, y0), (x1, y0)] + ([] if addoss else [(x1, y1), (x0, y1)])
    if addoss: angoli += [(x1, y1 - 0.05), (x0, y1 - 0.05)]
    for xa, ya in angoli:
        zt = zfront if ya == y0 else zback
        C.palo([xa, ya, zb], zt - zb + 0.06, rp, squadrato=sq, corteccia=cort and not sq, inclina=[0, 0, 0] if zb > 0 else None)
    # banchine in cima (davanti e dietro) su cui poggia il tetto
    G.asse(L, "palo", [x0 - 0.1, y0, zfront + 0.08], [x1 + 0.1, y0, zfront + 0.08], 0.1, 0.09, [0, 0, 1], C.n(), smusso=0.012, storta=0.008)
    G.asse(L, "palo", [x0 - 0.1, y1 - (0.08 if addoss else 0), zback + 0.08], [x1 + 0.1, y1 - (0.08 if addoss else 0), zback + 0.08], 0.1, 0.09, [0, 0, 1], C.n(), smusso=0.012)
    # ---- aperture
    pw = rr.uniform(0.78, 0.95); ph = min(Hg - zb - 0.12, rr.uniform(1.62, 1.78)); px = rr.uniform(x0 + 0.18, max(x0 + 0.2, x1 - pw - 0.25))
    if W < pw + 0.5: px = -pw / 2
    buchi = {"davanti": [(px - x0 - 0.08, px - x0 + pw + 0.08, zb, zb + ph + 0.1)], "destra": [], "sinistra": [], "dietro": []}
    fin_lato = "destra" if rr.random() < 0.6 else "sinistra"; fz = zb + rr.uniform(1.05, 1.2)
    if finestra == "feritoia": fs = P_ * rr.uniform(0.35, 0.6); buchi[fin_lato].append((fs - 0.05, fs + 0.05, fz, fz + 0.38))
    elif finestra == "finestrella_con_sportello": fs = P_ * rr.uniform(0.35, 0.6); buchi[fin_lato].append((fs - 0.19, fs + 0.19, fz, fz + 0.3))
    # ---- pareti
    if ftetto == "due_falde":
        tim = lambda s: zfront + 0.06 + (P_ / 2 - np.abs(np.asarray(s, float) - P_ / 2)) * T
        zt_d = lambda s: tim(s); zt_s = lambda s: tim(s)
    else:
        zt_d = lambda s: zfront + 0.06 + np.asarray(s, float) * T                     # destra: da davanti a dietro
        zt_s = lambda s: zback + 0.06 - np.asarray(s, float) * T                      # sinistra: da dietro a davanti
    costante = lambda z: (lambda s: z + 0.0 * np.asarray(s, float))
    muri = [("davanti", (x0, y0), (x1, y0), [0, -1, 0], costante(zfront + 0.03)), ("destra", (x1, y0), (x1, y1), [1, 0, 0], zt_d)]
    if not addoss: muri.append(("dietro", (x1, y1), (x0, y1), [0, 1, 0], costante(zback + 0.03)))
    muri.append(("sinistra", (x0, y1), (x0, y0), [-1, 0, 0], zt_s))
    lato_manc = None
    if mancante: lato_manc = rr.choice(["davanti", "destra", "sinistra"])
    for nome, A, B, nrm, zt in muri:
        A_, B_ = np.asarray(A, float), np.asarray(B, float); d = (B_ - A_) / np.linalg.norm(B_ - A_); Lw = float(np.linalg.norm(B_ - A_))
        bb = buchi[nome]
        if pareti == "assi_verticali":
            nk = int(Lw / 0.2)
            mi = None
            if lato_manc == nome:
                cand = [k for k in range(1, max(2, nk - 1))]
                mi = int(rr.choice(cand))
                if nome == "davanti":                                              # non sotto la porta
                    while any(b[0] - 0.25 < (mi + 0.5) * 0.2 < b[1] + 0.25 for b in bb) and len(cand) > 1: cand.remove(mi); mi = int(rr.choice(cand))
            parete_assi(C, A_, B_, zb + 0.01, zt, nrm, bb, marce, mi)
        elif pareti == "assi_orizzontali_nei_pali":
            parete_orizzontale(C, A_, B_, zb + 0.01, zt, nrm, bb, marce, True if lato_manc == nome else None, rp)
        else:
            A2 = A_ + d * rp * 0.6; B2 = B_ - d * rp * 0.6
            bb2 = [(b[0] - rp * 0.6, b[1] - rp * 0.6, b[2], b[3]) for b in bb]
            sp_ = C.graticcio(A2, B2, zb + 0.02, (lambda s, f=zt: f(s) - 0.02), nrm, fitto=True, buchi=bb2, sporge=(0.03, 0.03))
            if pareti == "graticcio_intonacato":
                C.intonaco(A2, B2, zb + 0.02, (lambda s, f=zt: f(s) - 0.03), nrm, sp_, buchi=bb2, staccato=0.06 + 0.16 * C.st)
        # finestre: telaio e sportello
        for b in bb if nome != "davanti" else bb[1:]:
            en = np.array(nrm, float); s0, s1, za, zb_ = b
            pa = np.r_[A_ + d * s0 + en[:2] * 0.045, 0]; pb = np.r_[A_ + d * s1 + en[:2] * 0.045, 0]
            for zz in (za, zb_): G.asse(L, "asse2", pa + [0, 0, zz], pb + [0, 0, zz], 0.05, 0.03, en, C.n())
            for pp in (pa, pb): G.asse(L, "asse2", pp + [0, 0, za], pp + [0, 0, zb_], 0.05, 0.03, en, C.n())
            if s1 - s0 > 0.2:                                                    # sportello di due tavole appeso in alto, alzato e puntellato
                apz = rr.uniform(0.5, 1.1); top = (pa + pb) / 2 + [0, 0, zb_ + 0.02] + en * 0.02
                dz = -np.array([0, 0, 1.0]) * math.cos(apz) + en * math.sin(apz)
                ex_ = -np.r_[d, 0]; fn = np.cross(ex_, dz); fn /= np.linalg.norm(fn); half = (s1 - s0) / 2
                for k in range(2):
                    o = np.r_[A_ + d * (s0 + (k + 1) * half) + en[:2] * 0.07, zb_ + 0.02]
                    C.asse_rosicchiata(o, ex_, dz, fn, half - 0.006, zb_ - za + 0.04, 0.02, morsi=False, mat="asse2")
                G.asse(L, "cuoio", top - np.r_[d, 0] * 0.12 + [0, 0, 0.02], top + np.r_[d, 0] * 0.12 + [0, 0, 0.02], 0.04, 0.006, en, C.n())
                low = np.r_[A_ + d * (s0 + s1) / 2 + en[:2] * 0.06, za]; G.verga(L, "palo", np.array([low, top + dz * (zb_ - za)]), 0.01, C.n(), rastrema=0, k=5)
    # ---- porta
    porta_tavole(C, px, pw, y0, zb, ph, porta, chiusura, ferri=(chiusura == "chiavistello_di_ferro" or tipo == "a_se_su_dormiente_e_pietre"), marce=marce)
    if zb > 0:                                                                      # gradino di pietra davanti alla soglia
        G.sasso(L, "pietra", [px + pw / 2 + rr.normal(0, 0.04), y0 - 0.3, 0.07], [pw * 0.8, 0.34, 0.14], C.n(), piatto=1, sud=2, squadra=0.5)
    # ---- tetto
    sporto = (rr.uniform(0.28, 0.42) if manto == "paglia" else rr.uniform(0.18, 0.3), rr.uniform(0.15, 0.25))
    n0 = {k: len(v) for k, v in L.dati.items()}
    zc = C.tetto(x0, x1, y0, y1, zfront + 0.1, PEND, manto, forma=ftetto, sporto=sporto, muschio="muschio_sul_tetto" in segni and manto != "zolle",
                 rattoppo="rattoppo" in segni and manto == "paglia", zavorra=(manto in ("scandole", "assi") and rr.random() < 0.4))
    if finitura == "imbiancato_a_calce":
        # la calce sta sulle pareti, non sul tetto: assi, listelli e puntoni del tetto tornano al legno nudo
        for nm, s_ in (("asse", 6), ("asse2", 7), ("palo", 5)):
            if nm + "_nudo" not in L.mat:
                LG2 = C.LG if nm != "asse2" else {**C.LG, "colori": {k: list(np.array(v) * 0.9) for k, v in C.LG["colori"].items()}}
                L.materiale(nm + "_nudo", G.t_legno(C.seme + s_ + 50, LG2, C.st * (1.2 if nm == "palo" else 1.0), **({"tile": (0.3, 1.0), "nu": 192, "nv": 640} if nm == "palo" else {})))
            nuovi = L.dati.get(nm, [])[n0.get(nm, 0):]
            if nuovi:
                L.dati.setdefault(nm + "_nudo", []).extend(nuovi); del L.dati[nm][n0.get(nm, 0):]
    if "rattoppo" in segni and manto != "paglia": rattoppo_falda(C, manto, x0, x1, y0, zfront, PEND, sporto)
    # ---- dentro (si vede dalla porta aperta e dal vuoto dell'asse caduta)
    yi1 = y1 - (0.1 if addoss else 0.06); zhang = min(zb + 1.78, (zback if ftetto == "una_falda" else zfront) - 0.05)
    if "attrezzi_appesi" in dentro:
        G.asse(L, "palo", [x0 + 0.1, yi1 + 0.02, zhang + 0.02], [x1 - 0.1, yi1 + 0.02, zhang + 0.02], 0.08, 0.06, [0, -1, 0], C.n(), smusso=0.01)
        attrezzi(C, ([x0 + 0.25, yi1, 0], [x1 - 0.25, yi1, 0]), zhang)
    if "vanghe_e_zappe_appoggiate" in dentro:
        for k, tp in enumerate(rr.permutation(["vanga", "zappa", "forca"])[:int(rr.integers(2, 4))]):
            vanga_zappa(C, [x0 + 0.33, y0 + 0.35 + k * 0.22 + rr.normal(0, 0.03), zb + 0.005], [-1, 0, 0], rr.uniform(0.18, 0.3), tp)
    if "barile" in dentro: barile(C, [x1 - 0.35, yi1 - 0.32, zb + 0.005])
    if "ceste_impilate" in dentro:
        c = np.array([x1 - 0.32, y0 + 0.35, zb + 0.005]); r_ = rr.uniform(0.17, 0.22)
        cesta(C, c, r_, 0.26); cesta(C, c + [0, 0, 0.12], r_ * 1.02, 0.26)
        if rr.random() < 0.6: cesta(C, c + [-0.03, 0.02, 0.38], r_ * 0.95, 0.22, rovescia=True)
    if "sacchi" in dentro:
        for k in range(int(rr.integers(2, 4))): sacco(C, [x0 + 0.35 + k * 0.38, yi1 - 0.25, zb + 0.005], rr.uniform(0.45, 0.6), ang=rr.uniform(0, 6))
    # ---- fuori
    lato_f = 1 if rr.random() < 0.5 else -1; xs_f = x1 if lato_f > 0 else x0
    if "scala_a_pioli_appoggiata" in fuori:
        ys = rr.uniform(y0 + 0.4, y1 - 0.4); ztop = float(zt_d(ys - y0)) if lato_f > 0 else float(zt_s(y1 - ys))
        scala_pioli(C, [xs_f + lato_f * 0.85, ys, 0.0], [xs_f + lato_f * 0.1, ys + rr.normal(0, 0.05), min(ztop - 0.12, 3.0)])
    if "mola_su_cavalletto" in fuori: mola(C, [rr.uniform(x0, x1), y0 - 1.0, 0.0], rr.uniform(-0.3, 0.3))
    if "carriola_a_mano" in fuori: barella(C, [-xs_f * 1.0 - lato_f * 0.7, rr.uniform(y0, y1), 0.0], math.pi / 2 + rr.normal(0, 0.2))
    if "ceppo_e_cunei" in fuori:
        cc = np.array([xs_f + lato_f * 0.85, y0 - 0.6, 0.0]); ceppo_con_ascia(C, cc); ferro(C)
        for k in range(int(rr.integers(2, 4))):
            q = cc + [rr.uniform(0.3, 0.5), rr.normal(0, 0.2), 0.02]; a_ = rr.uniform(0, 6)
            G.asse(L, "ferro" if k == 0 else "asse2", q, q + [0.14 * math.cos(a_), 0.14 * math.sin(a_), 0], 0.05, 0.025, [0, 0, 1], C.n(), smusso=0.004)
    righe = [f"{tipo.replace('_', ' ')} · {ftetto.replace('_', ' ')} · pareti {pareti.replace('_', ' ')} · tetto {manto}",
             f"porta {porta} · {chiusura.replace('_', ' ')} · finestra {finestra.replace('_', ' ')} · dentro: {', '.join(x.replace('_', ' ') for x in dentro)}",
             ", ".join(x.replace("_", " ") for x in [s for s in segni if s != "niente"] + [s for s in fuori if s != "niente"] + [stato, legno, finitura])]
    return sc, m, righe, [GX1 - GX0, GY1 - GY0, max(zc + 0.3, 2.4)]
