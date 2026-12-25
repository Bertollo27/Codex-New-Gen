# Tettoia e legnaia (annesso del cortile): costruttore per annesso.py (ANNESSO=tettoia). Thread «Creare annessi e cortili del villaggio», 25/12.
# Tipi dalla scheda ricerca-reale/schede-variabili/tettoia.json: addossata alla casa, libera su pali, legnaia chiusa su tre lati, carraia aperta.
# Pali con la forcella naturale, squadrati con le saette o tondi su sassi; dentro catasta di ciocchi con le teste in fuori, fascine, tronchi
# da spaccare o attrezzi appesi; attorno ceppo con l'ascia o cavalletto da sega. Facciata aperta verso y<0, suolo a z=0.
import math
import numpy as np
import annesso_geo as G
from annesso_geo import lin, smooth, rumore


def spacco(C):
    L = C.L
    if "spacco" not in L.mat: L.materiale("spacco", G.t_legno(C.n(), C.LG, 0.25, tile=(0.15, 0.6), nu=128, nv=384))
    if "testa_tronco" not in L.mat: L.materiale("testa_tronco", G.t_testa(C.n(), C.LG, C.st))
    return "spacco"


def ciocco(C, c, ax, L_, r, tipo, rot=0.0):
    """Ciocco di legna da ardere: tondello intero, metà o quarto di un tronco di raggio r, lungo L_ lungo l'asse ax (orizzontale).
    La corteccia sta sull'arco, il legno chiaro sulle facce dello spacco, le teste mostrano anelli e spacchi."""
    L, rr = C.L, C.rr; spacco(C); c = np.asarray(c, float); ax = np.asarray(ax, float); ax /= np.linalg.norm(ax)
    e1 = np.cross(ax, [0, 0, 1.0]); e1 /= np.linalg.norm(e1); e2 = np.cross(e1, ax)
    if tipo == "tondello": a0, a1 = 0.0, 2 * math.pi
    elif tipo == "meta": a0, a1 = rot, rot + math.pi
    else: a0, a1 = rot, rot + math.pi / 2
    k = 10 if tipo == "tondello" else 7; aa = np.linspace(a0, a1, k + 1)
    rad = r * (1 + 0.04 * np.sin(aa * 3 + rr.uniform(0, 6)))
    arco = np.c_[np.cos(aa) * rad, np.sin(aa) * rad]
    pieno = tipo == "tondello"
    prof = arco if pieno else np.vstack([arco, [[0.0, 0.0]]])
    cen = prof.mean(0) if not pieno else np.zeros(2)
    P0 = c - ax * L_ / 2; P1 = c + ax * L_ / 2
    def punto(p2, t): return (P0 if t == 0 else P1) + e1 * (p2[0] - cen[0]) + e2 * (p2[1] - cen[1])
    # arco con la corteccia
    V = np.array([punto(p, 0) for p in arco] + [punto(p, 1) for p in arco]); n = len(arco)
    F = [[i, i + 1, n + i + 1, n + i] for i in range(n - 1)]
    UV = np.r_[np.c_[aa * r, np.zeros(n)], np.c_[aa * r, np.full(n, L_)]]
    if pieno: F.append([n - 1, 0, n, 2 * n - 1])
    L.aggiungi("palo_corteccia", V, F[:: 1], UV) if True else None
    if not pieno:                                                              # facce dello spacco
        for p_a, p_b in ((arco[-1], [0.0, 0.0]), ([0.0, 0.0], arco[0])):
            Q = np.array([punto(p_a, 0), punto(p_b, 0), punto(p_b, 1), punto(p_a, 1)])
            L.aggiungi("spacco", Q, [[0, 3, 2, 1]], np.array([[0, 0], [r, 0], [r, L_], [0, L_]]) + rr.uniform(0, 1, 2))
    for t, verso in ((0, -1), (1, 1)):                                         # teste
        ring = np.array([punto(p, t) for p in prof]); cc = ring.mean(0)
        uv = np.array([[0.5 + 0.48 * p[0] / r, 0.5 + 0.48 * p[1] / r] for p in prof]); ucc = uv.mean(0)
        m = len(ring); FF = [[i, (i + 1) % m, m] if verso > 0 else [(i + 1) % m, i, m] for i in range(m)]
        L.aggiungi("testa_tronco", np.vstack([ring, cc]), FF, np.vstack([uv, ucc]))


def catasta(C, x0, x1, y_retro, prof, alta, pezz=("meta", "quarto", "tondello")):
    """Catasta di ciocchi contro il retro: file orizzontali con le teste verso fuori (asse lungo y), alle due estremità pile a croce
    che reggono la catasta; la cima un po' irregolare."""
    rr = C.rr; Lc = prof
    xs0, xs1 = x0 + 0.42, x1 - 0.42
    z = 0.0; strato = 0
    while z < alta:
        r = rr.uniform(0.055, 0.085); x = xs0 + (r if strato % 2 else 0.0)
        while x < xs1 - r:
            if z > alta - 0.25 and rr.random() < 0.3: x += 2 * r; continue          # cima irregolare
            tp = pezz[int(rr.integers(len(pezz)))]
            ciocco(C, [x + rr.normal(0, 0.008), y_retro - Lc / 2 + rr.normal(0, 0.03), z + r * 0.85], [0, 1, 0], Lc * rr.uniform(0.92, 1.05), r, tp, rot=rr.uniform(0, 2 * math.pi))
            x += 2 * r * rr.uniform(0.92, 1.0)
        z += 2 * r * 0.82; strato += 1
    for xe in (x0 + 0.2, x1 - 0.2):                                                     # pile a croce
        z = 0.0; k = 0
        while z < alta - 0.05:
            r = rr.uniform(0.06, 0.08)
            for j in (-1, 1):
                if k % 2: ciocco(C, [xe, y_retro - Lc / 2 + j * Lc * 0.3, z + r], [1, 0, 0], 0.42, r, "meta", rot=rr.uniform(0, 6))
                else: ciocco(C, [xe + j * 0.13, y_retro - Lc / 2, z + r], [0, 1, 0], Lc, r, "meta", rot=rr.uniform(0, 6))
            z += 2 * r * 0.9; k += 1


def fascina(C, base, alto, incl):
    """Fascina in piedi: fascio di rami sottili legato con due ritorte di vimini, appoggiato di sbieco."""
    L, rr = C.L, C.rr; base = np.asarray(base, float); ax = np.array([incl[0], incl[1], 1.0]); ax /= np.linalg.norm(ax)
    R = rr.uniform(0.11, 0.16)
    for _ in range(36):
        a, q = rr.uniform(0, 2 * math.pi), math.sqrt(rr.random()) * R
        off = np.array([math.cos(a) * q, math.sin(a) * q, 0])
        p0 = base + off * 1.1 + [0, 0, rr.uniform(0.0, 0.08)]; p1 = base + ax * alto * 0.5 + off * 0.75; p2 = base + ax * alto * rr.uniform(0.9, 1.1) + off * 1.5 + rr.normal(0, 0.04, 3)
        G.verga(L, C.verga_mat(), np.array([p0, p1, p2]), rr.uniform(0.006, 0.012), C.n(), rastrema=0.6, k=5)
    for t in (0.3, 0.7):
        cc = base + ax * alto * t; aa = np.linspace(0, 2 * math.pi * 1.3, 18)
        e1 = np.cross(ax, [1, 0, 0]); e1 /= np.linalg.norm(e1); e2 = np.cross(ax, e1)
        G.estrudi(L, C.verga_mat(), cc + (np.cos(aa)[:, None] * e1 + np.sin(aa)[:, None] * e2) * R * 0.82 + ax * (aa[:, None] * 0.004), G.tondo(0.006, 5), tappi=False)


def ceppo_con_ascia(C, c):
    L, rr = C.L, C.rr; spacco(C); c = np.asarray(c, float); r = rr.uniform(0.2, 0.28); h = rr.uniform(0.38, 0.5)
    G.verga(L, "palo_corteccia", np.array([c, c + [0, 0, h]]), r, C.n(), rastrema=0.0, k=14)
    C.testa(c + [0, 0, h + 0.002], [0, 0, 1], r * 0.98)
    if "ferro" not in L.mat: L.materiale("ferro", G.t_tinta([0.2, 0.18, 0.16], 0.5))
    a = rr.uniform(0, 2 * math.pi); d = np.array([math.cos(a), math.sin(a), 0.0]); p = c + [0, 0, h] + d * r * 0.2
    G.asse(L, "ferro", p - [0, 0, 0.04], p + [0, 0, 0.06], 0.16, 0.02, np.cross(d, [0, 0, 1]), C.n(), smusso=0.004)     # testa dell'ascia infilata nel ceppo
    hd = d * 0.7 + np.array([0, 0, 0.35]); hd /= np.linalg.norm(hd)
    G.verga(L, "palo", np.array([p + [0, 0, 0.05], p + [0, 0, 0.05] + hd * 0.4, p + [0, 0, 0.05] + hd * 0.72 + [0, 0, -0.03]]), 0.017, C.n(), rastrema=0.0, k=8)
    for _ in range(25):                                                             # schegge attorno
        q = c + np.r_[rr.normal(0, 0.45, 2), 0.004]
        if np.linalg.norm(q[:2] - c[:2]) < r + 0.05: continue
        G.asse(L, "spacco", q, q + np.r_[rr.normal(0, 0.08, 2), 0.0], rr.uniform(0.015, 0.04), 0.006, [0, 0, 1], C.n())


def cavalletto(C, c, ang):
    L, rr = C.L, C.rr; c = np.asarray(c, float); d = np.array([math.cos(ang), math.sin(ang), 0.0]); e = np.array([-d[1], d[0], 0.0])
    for t in (-0.45, 0.45):                                                          # due croci di Sant'Andrea
        b = c + d * t
        for s_ in (-1, 1):
            G.verga(L, "palo", np.array([b + e * 0.35 * s_, b - e * 0.3 * s_ + [0, 0, 1.0]]), 0.035, C.n(), rastrema=0.05, k=8)
    G.verga(L, "palo", np.array([c - d * 0.55 + [0, 0, 0.3], c + d * 0.55 + [0, 0, 0.3]]), 0.03, C.n(), rastrema=0.0, k=8)
    ciocco(C, c + [0, 0, 0.74], d, 1.6, rr.uniform(0.09, 0.12), "tondello")


def attrezzi(C, trave, z):
    """Attrezzi appesi a pioli sulla trave: forca di legno a tre rebbi, rastrello, falce fienaia e falcetto."""
    L, rr = C.L, C.rr; A, B = (np.asarray(t, float) for t in trave)
    if "ferro" not in L.mat: L.materiale("ferro", G.t_tinta([0.22, 0.2, 0.18], 0.5))
    d = (B - A) / np.linalg.norm(B - A)
    pos = np.linspace(0.2, 0.8, 4); rr.shuffle(pos)
    for k, t in enumerate(pos):
        p = A + (B - A) * t; p = np.array([p[0], p[1], z])
        G.verga(L, "palo", np.array([p, p + [0, -0.12, 0]]), 0.012, C.n(), rastrema=0.0, k=6)                   # piolo
        q = p + [0, -0.08, 0]
        if k == 0:                                                                   # forca: manico con tre rebbi naturali
            G.verga(L, "palo", np.array([q + [0, 0, 0.0], q - [0, 0, 1.2]]), 0.018, C.n(), rastrema=0.05, k=8)
            for dx in (-0.08, 0.0, 0.08):
                G.verga(L, "palo", np.array([q - [0, 0, 1.2], q - [-dx * 0.6, 0, 1.4], q - [-dx, 0, 1.65]]), 0.011, C.n(), rastrema=0.5, k=6)
        elif k == 1:                                                                 # rastrello: testa con denti di legno
            G.verga(L, "palo", np.array([q, q - [0, 0, 1.3]]), 0.016, C.n(), rastrema=0.05, k=8)
            h = q - [0, 0, 1.33]; G.asse(L, "asse2", h - d * 0.25, h + d * 0.25, 0.04, 0.04, [0, -1, 0], C.n())
            for x in np.linspace(-0.22, 0.22, 10):
                G.verga(L, "palo", np.array([h + d * x, h + d * x + [0, -0.01, -0.09]]), 0.006, C.n(), rastrema=0.4, k=5)
        elif k == 2:                                                                 # falce: manico curvo con due manopole, lama ricurva
            S = np.array([q + [0, 0, 0.1], q - [0, 0, 0.5], q - [0.08, 0, 1.0], q - [0.05, 0, 1.4]])
            G.verga(L, "palo", S, 0.016, C.n(), rastrema=0.05, k=8)
            for zz in (0.35, 0.85):
                c0 = q - [0.02, 0, zz]; G.verga(L, "palo", np.array([c0, c0 + [0, -0.14, 0.02]]), 0.012, C.n(), rastrema=0.1, k=6)
            aa = np.linspace(0, 1, 10); bl = np.array([S[-1] + [0.75 * t, 0, 0.18 * math.sin(math.pi * t * 0.7)] + [0, -0.01, 0] for t in aa])
            G.estrudi(L, "ferro", bl, np.array([[0, -0.003], [0.05, 0.0], [0, 0.003]]) * 1.0, scala=np.c_[1 - aa * 0.8, np.ones(10)], su=[0, 1, 0], tappi=True)
        else:                                                                        # falcetto
            G.verga(L, "palo", np.array([q, q - [0, 0, 0.14]]), 0.015, C.n(), rastrema=0.0, k=8)
            aa = np.linspace(0, 1.3 * math.pi, 12); bl = np.array([q - [0, 0, 0.14] + [0.09 * math.sin(a), 0, -0.09 * (1 - math.cos(a)) * 0.9] for a in aa])
            G.estrudi(L, "ferro", bl, np.array([[0, -0.0025], [0.025, 0.0], [0, 0.0025]]), scala=np.c_[1 - np.linspace(0, 0.85, 12), np.ones(12)], su=[0, 1, 0], tappi=True)


def tettoia(C, R, SC, estrai, estrai_molti, misura, avvisi):
    L, rr = C.L, C.rr
    tipo = estrai("tipo", "forma_base", "tipo")
    ftetto = "una_falda" if tipo in ("addossata_alla_casa", "legnaia_chiusa_su_tre_lati") else estrai("forma_del_tetto", "forma_base", "forma_del_tetto")
    pali = estrai("pali", "struttura", "pali")
    manto = estrai("tetto", "struttura", "tetto")
    pareti = estrai("pareti", "struttura", "pareti") if tipo == "legnaia_chiusa_su_tre_lati" else None
    contenuto = estrai("contenuto", "sopra_addosso", "contenuto")
    seg_ok = ["palo_storto_puntellato", "muschio_sul_tetto", "rattoppo", "schegge_e_trucioli_a_terra", "niente"]
    if manto not in ("paglia", "scandole", "assi", "cortecce_e_frasche"): seg_ok.remove("muschio_sul_tetto")
    segni = estrai_molti("segni", "sopra_addosso", "segni", ammessi=seg_ok)
    vicino = estrai("vicino", "attorno", "vicino"); suolo = estrai("suolo", "attorno", "suolo")
    legno, finitura, stato = C.legno_scelto, C.finitura, C.stato
    sc = dict(tipo=tipo, forma_del_tetto=ftetto, pali=pali, tetto=manto, pareti=pareti, contenuto=contenuto, segni=segni, vicino=vicino, suolo=suolo,
              legno=legno, finitura=finitura, stato=stato)
    W = misura("larghezza"); P_ = misura("profondita"); Hg = misura("altezza_gronda")
    if tipo == "carraia_aperta": W, P_, Hg = max(W, 3.6), max(P_, 2.6), max(Hg, 2.4) + rr.uniform(0, 0.3)
    PEND = max(misura("pendenza"), 40.0) if manto == "paglia" else min(misura("pendenza"), 34.0)
    if manto == "cortecce_e_frasche": PEND = min(PEND, 24.0)
    m = dict(larghezza=round(W, 2), profondita=round(P_, 2), altezza_gronda=round(Hg, 2), pendenza=round(PEND, 1))
    x0, x1, y0, y1 = -W / 2, W / 2, -P_ / 2, P_ / 2; T = math.tan(math.radians(PEND))
    cort = finitura == "con_corteccia"
    zfront = Hg; zback = Hg + (P_ * T if ftetto == "una_falda" else 0.0)
    # ---- suolo
    GX0, GX1, GY0, GY1 = x0 - 1.2, x1 + 1.2, y0 - 1.5, y1 + (0.6 if tipo != "addossata_alla_casa" else 0.5)
    C.suolo(GX0, GX1, GY0, GY1, {"terra_battuta": "terra_battuta", "erba": "erba_rada", "paglia_sparsa": "paglia_sparsa"}[suolo], sterco=0.05)
    if suolo == "erba":
        for _ in range(80): C.ciuffo([rr.uniform(GX0, GX1), rr.uniform(GY0, GY1), 0], [0, 0, 1], rr.integers(4, 9), alto=rr.uniform(0.06, 0.2))
    if tipo == "addossata_alla_casa": C.muro_casa(x0 - 1.1, x1 + 1.1, y1 + 0.02, max(2.8, zback + 1.0))
    # ---- pali e travi
    nx = max(2, int(W / 1.8) + 1); xs = np.linspace(x0, x1, nx)
    righe_y = [y0] if tipo == "addossata_alla_casa" else [y0, y1]
    if ftetto == "due_falde" and tipo != "legnaia_chiusa_su_tre_lati": zback = zfront
    storto = "palo_storto_puntellato" in segni; i_st = (int(rr.integers(nx)), 0)
    rp = rr.uniform(0.07, 0.1) if tipo != "carraia_aperta" else rr.uniform(0.1, 0.13)
    for jy, ya in enumerate(righe_y):
        zt = zfront if ya == y0 else zback
        for ix, xa in enumerate(xs):
            inc = None
            if storto and (ix, jy) == i_st: inc = [rr.choice([-1, 1]) * 0.06, -0.05, 0]
            base = np.array([xa, ya, 0.0])
            if pali == "tondi_su_sassi":
                G.sasso(L, "pietra", [xa, ya, 0.05], [0.32, 0.3, 0.14], C.n(), piatto=1, sud=2, squadra=0.5); base[2] = 0.11
            top = C.palo(base, zt - base[2] - 0.04, rp, squadrato=(pali == "squadrati_con_saette"), corteccia=cort, inclina=inc)
            if pali == "tondi_con_forcella":                                         # forcella naturale che culla la trave
                for s_ in (-1, 1):
                    dd = np.array([s_ * 0.35, 0, 1.0]); dd /= np.linalg.norm(dd)
                    G.verga(L, "palo_corteccia" if cort else "palo", np.array([top - [0, 0, 0.18], top - [0, 0, 0.05] + dd * 0.12, top + dd * 0.22]), rp * 0.55, C.n(), rastrema=0.4, k=8)
            if pali == "squadrati_con_saette":                                       # saette a 45° verso la trave
                for s_ in (-1, 1):
                    if (ix == 0 and s_ < 0) or (ix == nx - 1 and s_ > 0): continue
                    G.asse(L, "palo", [xa + s_ * 0.06, ya, zt - 0.6], [xa + s_ * 0.55, ya, zt - 0.08], 0.08, 0.07, [0, 1, 0], C.n(), smusso=0.01)
            if storto and (ix, jy) == i_st:                                          # puntello inclinato contro il palo ceduto, col sasso al piede
                pb = np.array([xa + rr.uniform(-0.3, 0.3), ya - 0.9, 0.0]); G.verga(L, "palo_corteccia", np.array([pb, top - [0, 0, 0.7]]), 0.045, C.n(), rastrema=0.1, k=8)
                G.sasso(L, "pietra", pb + [0, -0.08, 0.06], [0.22, 0.18, 0.14], C.n(), piatto=1, sud=2)
        G.asse(L, "palo" if not cort else "palo_corteccia", [x0 - 0.25, ya, zt + 0.02], [x1 + 0.25, ya, zt + 0.02], 0.14, 0.13, [0, 0, 1], C.n(), smusso=0.018, storta=0.01)
    if tipo == "addossata_alla_casa":                                              # trave di appoggio murata (con mensole di legno)
        G.asse(L, "palo", [x0 - 0.2, y1 - 0.06, zback + 0.0], [x1 + 0.2, y1 - 0.06, zback + 0.0], 0.14, 0.12, [0, 0, 1], C.n(), smusso=0.018, storta=0.008)
        for xa in xs: G.asse(L, "palo", [xa, y1 - 0.25, zback - 0.1], [xa, y1 + 0.01, zback - 0.1], 0.1, 0.12, [0, 0, 1], C.n(), smusso=0.014)
    # ---- pareti della legnaia chiusa: dietro e fianchi
    if pareti:
        tim = lambda lato: (lambda s: zfront + np.asarray(s, float) * T - 0.05) if lato < 0 else (lambda s: zback - np.asarray(s, float) * T - 0.05)
        muri = [((x1, y1), (x0, y1), [0, 1, 0], lambda s: zback - 0.05 + 0.0 * np.asarray(s, float)), ((x1, y0), (x1, y1), [1, 0, 0], tim(-1)), ((x0, y1), (x0, y0), [-1, 0, 0], tim(1))]
        for A, B, nrm, zt_ in muri:
            A_, B_ = np.asarray(A, float), np.asarray(B, float); d = (B_ - A_) / np.linalg.norm(B_ - A_)
            if pareti == "graticcio": C.graticcio(A_ + d * rp * 0.6, B_ - d * rp * 0.6, 0.03, zt_, nrm, fitto=True)
            elif pareti == "assi": C.assito(A_ + d * rp * 0.6, B_ - d * rp * 0.6, 0.03, zt_, nrm, verticale=True)
            else: C.tronchi(A_, B_, 0.0, float(np.max(zt_(np.array([0.0, np.linalg.norm(B_ - A_)])))), nrm, 0.085, fase=0.0 if nrm[1] else 0.5)
    # ---- tetto
    sporto = (rr.uniform(0.3, 0.45) if manto == "paglia" else rr.uniform(0.2, 0.35), rr.uniform(0.2, 0.32))
    yr1 = y1 + (0.0 if tipo != "addossata_alla_casa" else -0.02)
    if manto == "cortecce_e_frasche":
        zc = C.tetto(x0, x1, y0, yr1, zfront + 0.1, PEND, "nessuno", forma=ftetto, sporto=sporto)
        cortecce(C, x0, x1, y0, yr1, zfront + 0.1, PEND, ftetto, sporto)
    else:
        zc = C.tetto(x0, x1, y0, yr1, zfront + 0.1, PEND, manto, forma=ftetto, sporto=sporto, muschio="muschio_sul_tetto" in segni,
                     rattoppo="rattoppo" in segni and manto == "paglia", zavorra=manto in ("assi", "zolle") and rr.random() < 0.6)
    if "rattoppo" in segni and manto != "paglia": rattoppo_falda(C, manto, x0, x1, y0, zfront, PEND, sporto)
    # ---- contenuto
    prof_c = min(P_ - 0.25, rr.uniform(0.45, 0.6))
    if contenuto == "catasta_di_ciocchi":
        catasta(C, x0, x1, y1 - 0.08, prof_c, min(zfront - 0.25, rr.uniform(1.1, 1.7)))
    elif contenuto == "fascine_in_piedi":
        x = x0 + 0.25
        while x < x1 - 0.25:
            fascina(C, [x, y1 - 0.35, 0.0], rr.uniform(1.2, 1.6), (rr.normal(0, 0.06), rr.uniform(0.1, 0.22))); x += rr.uniform(0.25, 0.34)
    elif contenuto == "tronchi_da_spaccare":
        for xx in (x0 + 0.5, x1 - 0.5): ciocco(C, [xx, y1 - 0.5, 0.07], [0, 1, 0], 0.8, 0.07, "tondello")
        z = 0.14; k = 0
        for k in range(rr.integers(5, 9)):
            r = rr.uniform(0.09, 0.15); yy = y1 - 0.25 - (k % 3) * 0.3; z = 0.14 + r + (k // 3) * 0.22
            ciocco(C, [rr.normal(0, 0.1), yy, z], [1, 0, rr.normal(0, 0.01)], W - rr.uniform(0.3, 0.8), r, "tondello")
    elif contenuto == "attrezzi_appesi":
        attrezzi(C, ([x0 + 0.2, y1 - 0.08, 0], [x1 - 0.2, y1 - 0.08, 0]), min(zback, zfront + 0.4) - 0.15)
    # ---- attorno
    if vicino == "ceppo_con_ascia": ceppo_con_ascia(C, [rr.uniform(x0 + 0.3, x1 - 0.3), y0 - rr.uniform(0.6, 1.0), 0.0])
    elif vicino == "cavalletto_da_sega": cavalletto(C, [rr.uniform(x0 + 0.5, x1 - 0.5), y0 - 0.9, 0.0], rr.uniform(-0.3, 0.3))
    if "schegge_e_trucioli_a_terra" in segni:
        spacco(C)
        for _ in range(int(W * 30)):
            q = np.array([rr.uniform(x0, x1), rr.uniform(y0 - 0.9, y1 - 0.2), 0.004])
            G.asse(L, "spacco", q, q + np.r_[rr.normal(0, 0.07, 2), 0.0], rr.uniform(0.01, 0.035), 0.005, [0, 0, 1], C.n())
        C.fili_paglia([0, y0], W * 0.3, 40)
    righe = [f"{tipo.replace('_', ' ')} · {manto.replace('_', ' ')} · {ftetto.replace('_', ' ')}",
             f"pali {pali.replace('_', ' ')}" + (f" · pareti {pareti}" if pareti else "") + f" · {contenuto.replace('_', ' ')}",
             ", ".join(x.replace("_", " ") for x in [s for s in segni if s != "niente"] + ([vicino] if vicino != "niente" else []) + [stato, legno])]
    return sc, m, righe, [GX1 - GX0, GY1 - GY0, max(zc + 0.3, 2.2)]


def rattoppo_falda(C, manto, x0, x1, y0, zfront, PEND, sporto):
    """Rattoppo sulla falda davanti (y0, gronda a zfront): assi o scandole nuove chiare inchiodate sopra il manto, zolle nuove
    più verdi coi bordi netti, cortecce fresche; posate sul piano vero del manto (caso reale dei tetti rattoppati)."""
    L, rr = C.L, C.rr
    # rattoppo sulla falda davanti: assi o scandole nuove (chiare, non ingrigite) inchiodate sopra il manto, zolle nuove più verdi
    # e coi bordi netti, cortecce fresche; posate sul piano vero del manto
    ca, sa = math.cos(math.radians(PEND)), math.sin(math.radians(PEND)); sg = sporto[0]; zg = zfront + 0.1
    base = lambda u, s: np.array([u, y0 - sg + s * ca, zg - sg * math.tan(math.radians(PEND)) + s * sa]); nrm = np.array([0, -sa, ca])
    u0 = rr.uniform(x0 + 0.4, x1 - 0.8); s0 = rr.uniform(0.25, 0.6)
    if manto in ("assi", "scandole", "cortecce_e_frasche"):
        nm = {"assi": "asse_nuova", "scandole": "scandola_nuova", "cortecce_e_frasche": "corteccia_nuova"}[manto]
        if nm not in L.mat:
            L.materiale(nm, G.t_legno(C.n(), C.LG, 0.05) if manto != "cortecce_e_frasche" else G.t_corteccia_palo(C.n(), [0.48, 0.36, 0.26], 0.1))
        off = {"assi": 0.07, "scandole": 0.06, "cortecce_e_frasche": 0.09}[manto]
        if manto == "scandole":
            for r_ in range(3):
                for k in range(rr.integers(2, 4)):
                    a = base(u0 + k * 0.13, s0 + r_ * 0.13) + nrm * (off + 0.012); b = base(u0 + k * 0.13, s0 + r_ * 0.13 + 0.4) + nrm * off
                    G.asse(L, nm, a, b, 0.12, 0.011, nrm, C.n(), smusso=0.002)
        else:
            for k in range(2):
                a = base(u0 + k * 0.23, s0) + nrm * off; b = base(u0 + k * 0.23, s0 + rr.uniform(0.8, 1.2)) + nrm * off
                G.asse(L, nm, a, b, 0.22, 0.02, nrm, C.n())
    elif manto == "zolle":
        if "zolla_nuova" not in L.mat:
            t = G.t_erba(C.n()); t["col"] = t["col"] * np.array([0.9, 1.15, 0.85]); L.materiale("zolla_nuova", t)
        du = 0.03; U, S = np.meshgrid(np.arange(u0 - 0.35, u0 + 0.35, du), np.arange(s0 - 0.25, s0 + 0.35, du), indexing="ij")
        d = np.maximum(np.abs(U - u0) / 0.3, np.abs(S - s0 - 0.05) / 0.25) + 0.15 * rumore(*U.shape, 5, 5, C.n()); msk = d < 1.0
        Pp = np.array([[base(u, s) for s in S[0]] for u in U[:, 0]]) + nrm * (0.14 + 0.03 * smooth(1.0, 0.7, d))[..., None]
        idx = np.arange(U.size).reshape(U.shape); F = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1)
        mc = msk[:-1, :-1] & msk[1:, :-1] & msk[1:, 1:] & msk[:-1, 1:]
        if mc.any(): L.aggiungi("zolla_nuova", Pp.reshape(-1, 3), F[mc].reshape(-1, 4), np.stack([U, S], -1).reshape(-1, 2))


def cortecce(C, x0, x1, y0, y1, zg, pend, forma, sporto):
    """Copertura povera di cortecce: lastre di corteccia (di castagno o abete) curve, sovrapposte come coppi, con frasche e pietre
    di zavorra sopra; si vede la luce fra una corteccia e l'altra."""
    L, rr = C.L, C.rr; T = math.tan(math.radians(pend)); sg, st_ = sporto; ca, sa = math.cos(math.radians(pend)), math.sin(math.radians(pend))
    if "corteccia_lastra" not in L.mat: L.materiale("corteccia_lastra", G.t_corteccia_palo(C.n(), [0.36, 0.29, 0.23], C.st + 0.3))
    falde = [(-1, y0, (y0 + y1) / 2), (1, y1, (y0 + y1) / 2)] if forma == "due_falde" else [(-1, y0, y1)]
    X0, X1 = x0 - st_, x1 + st_
    for lato, ye, yi in falde:
        dir_ = 1 if yi > ye else -1; Ls = (abs(yi - ye) + sg) / ca
        nrm = np.array([0, -dir_ * sa, ca])
        base = lambda u, s: np.array([u, ye - dir_ * sg + dir_ * s * ca, zg - sg * T + s * sa])
        s = 0.0
        while s < Ls - 0.05:
            lun = rr.uniform(0.6, 0.9); u = X0 + rr.uniform(0, 0.1); conca = rr.random() < 0.5
            while u < X1:
                w = rr.uniform(0.22, 0.36); aa = np.linspace(-1, 1, 9); cv = rr.uniform(0.015, 0.03)
                sgn = 1 if conca else -1; arc = np.array([[x * w / 2, cv * (1 - x * x) * sgn] for x in aa])
                prof = np.vstack([arc, arc[::-1] + [0, 0.01]])                                  # lastra spessa 1 cm, appena curva
                hgt = 0.035 if conca else 0.06
                Pp = np.array([base(u + w / 2, s), base(u + w / 2 + rr.normal(0, 0.02), min(s + lun, Ls + 0.05))]) + nrm * hgt
                G.estrudi(L, "corteccia_lastra", Pp, prof, su=nrm, tappi=True)
                u += w * rr.uniform(0.62, 0.75); conca = not conca
            s += lun * 0.7
        for s0 in (Ls * 0.35, Ls * 0.8):                                            # pertiche, frasche e sassi che tengono giù
            a = base(X0 - 0.05, s0) + nrm * 0.12; b = base(X1 + 0.05, s0) + nrm * 0.12
            G.verga(L, "palo_corteccia", np.linspace(a, b, 8), 0.035, C.n(), rastrema=0.1, k=8)
            for x in np.arange(X0 + 0.2, X1 - 0.1, rr.uniform(0.4, 0.7)):
                G.sasso(L, "pietra", base(x, s0 + 0.06) + nrm * 0.17, rr.uniform(0.1, 0.18, 3) * [1.2, 1, 0.75], C.n(), piatto=1, sud=2)
        for _ in range(int((X1 - X0) * 4)):
            p = base(rr.uniform(X0, X1), rr.uniform(0.1, Ls)) + nrm * 0.1; dd = np.array([rr.normal(0, 1), dir_ * rr.uniform(0.3, 1), 0.0]); dd /= np.linalg.norm(dd)
            G.verga(L, C.verga_mat(), np.array([p, p + dd * 0.4 + nrm * 0.03, p + dd * 0.75]), 0.008, C.n(), rastrema=0.7, k=5)
