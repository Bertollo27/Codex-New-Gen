# Mangiatoie e rastrelliere per il fieno (stalla e cortile): costruttore per annesso.py (ANNESSO=mangiatoia). Thread «Creare annessi e cortili», 25/12.
# Tipi dalla scheda ricerca-reale/schede-variabili/mangiatoia.json: rastrelliera inclinata sopra la mangiatoia al muro, cassetta di assi su piedi,
# tronco scavato a terra, rastrelliera libera a V (da pascolo, col tettuccio). Pioli tondi, stecche squadrate o graticcio rado; dentro fieno,
# paglia o avanzi; dal caso reale delle mangiatoie vecchie: bordo rosicchiato dai cavalli (tacche chiare sul filo alto), legno lucido e scuro
# dove sfregano i musi, fango con le impronte davanti, asse nuova inchiodata sopra una rotta. Animali verso y<0, suolo a z=0.
import math
import numpy as np
import annesso_geo as G
from annesso_geo import lin, smooth, rumore
from annesso_capanno import chiodo


def materiali(C):
    L = C.L
    if "fieno" in L.mat: return
    t = G.sporca(G.t_paglia(C.n(), 0.6), C.n(), [0.45, 0.5, 0.25], 0.55, macchia=14); L.materiale("fieno", t)
    L.materiale("fieno_filo", G.t_tinta([0.58, 0.57, 0.33], 0.9)); L.materiale("fieno_filo2", G.t_tinta([0.47, 0.5, 0.27], 0.9))
    L.materiale("paglia_mucchio", G.t_paglia(C.n(), 0.5))
    a = G.t_legno(C.n(), {**C.LG, "colori": {k: list(np.array(v) * 0.62) for k, v in C.LG["colori"].items()}}, C.st * 0.6); a["ruvido"] = 0.35
    L.materiale("asse_lucida", a)


def mucchio(C, x0, x1, y0, y1, zb, h, mat, fili, pendio=None):
    """Mucchio di fieno o paglia nel rettangolo: campo di quote a gobbe con i fili che escono (anche oltre il bordo, pendenti).
    pendio = (y_alto, z_alto): il mucchio sale verso y_alto (fieno nella rastrelliera)."""
    L, rr = C.L, C.rr; du = 0.02
    X, Y = np.meshgrid(np.arange(x0, x1 + 1e-6, du), np.arange(y0, y1 + 1e-6, du), indexing="ij")
    ex = np.minimum(np.minimum(X - x0, x1 - X), np.minimum(Y - y0, y1 - Y))
    Z = zb + h * smooth(0.0, 0.12, ex) * (0.75 + 0.25 * rumore(*X.shape, 9, 9, C.n())) + 0.012 * rumore(*X.shape, 3, 3, C.n())
    if pendio:
        ya, za = pendio; t = np.clip((Y - y0) / (ya - y0), 0, 1); Z = Z + (za - zb) * t ** 1.3 * smooth(0.0, 0.08, np.minimum(X - x0, x1 - X))
    G.foglio(L, mat, X.shape[0], X.shape[1], np.stack([X, Y, Z], -1), np.stack([X + 0.3 * Z, Y + 0.3 * Z], -1))
    P = np.stack([X, Y, Z], -1).reshape(-1, 3)
    for i in rr.choice(len(P), fili):
        p = P[i]; a = rr.uniform(0, 2 * math.pi); l = rr.uniform(0.08, 0.3); d = np.array([math.cos(a), math.sin(a), rr.uniform(-0.3, 0.5)]); d /= np.linalg.norm(d)
        bordo = min(p[0] - x0, x1 - p[0], p[1] - y0, y1 - p[1]) < 0.06
        if bordo: d = d * 0.6 + np.array([0, 0, -0.8])
        Q = p - d * l * 0.25 + np.linspace(0, 1, 4)[:, None] * d * l + np.array([0, 0, -0.04 if bordo else -0.015]) * np.linspace(0, 1, 4)[:, None] ** 2
        G.estrudi(L, ["fieno_filo", "fieno_filo2", "paglia_filo"][int(rr.integers(3))] if mat == "fieno" else "paglia_filo", Q, G.tondo(0.0017, 3), tappi=False)
    return Z


def fango_impronte(C, xa, xb, ya, yb):
    """Fango calpestato davanti al punto dove mangiano gli animali, dal caso reale: terra bruna impastata e lucida con le impronte
    degli zoccoli (trama t_fango), qualche pozzetta d'acqua torbida negli zoccoli più profondi, orlo di terra bagnata frastagliato
    che sfuma nel suolo con macchie staccate (non una chiazza scura a bordo netto)."""
    L, rr = C.L, C.rr
    if "fango_zoccoli" not in L.mat:
        t = G.t_fango(C.n(), 0.6); t["col"] = t["col"] * np.array([1.38, 1.22, 1.0]); t["ruvido"] = 0.64; L.materiale("fango_zoccoli", t)   # bruno: lucido basso, se no riflette il cielo grigio e si legge come buco
        t = G.t_fango(C.n(), 0.8); t["col"] = t["col"] * np.array([1.25, 1.18, 1.08]); t["ruvido"] = 0.68; L.materiale("terra_umida", t)
        g = rumore(128, 128, 10, 10, C.n())
        L.materiale("pozzetta", dict(col=lin(np.array([0.3, 0.22, 0.12])) * (1 + 0.1 * g)[..., None], alt=np.zeros((128, 128)), tile=(0.5, 0.5), ruvido=0.04, forza=0.1))
    du = 0.025; X, Y = np.meshgrid(np.arange(xa, xb, du), np.arange(ya, yb, du), indexing="ij")
    xm, ym = (xa + xb) / 2, (ya + yb) / 2; hx, hy = (xb - xa) / 2, (yb - ya) / 2
    d = np.maximum(np.abs(X - xm) / hx, np.abs(Y - ym) / hy) ** 2 * 0.7 + ((X - xm) / hx) ** 2 * 0.3 + 0.35 * rumore(*X.shape, 7, 7, C.n()) + 0.15 * rumore(*X.shape, 2, 2, C.n())
    core = d < 0.55; bag = (d < 0.95 + 0.25 * rumore(*X.shape, 2, 2, C.n())) & ~core
    idx = np.arange(X.size).reshape(X.shape); F = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1)
    for msk, nome, z in ((core, "fango_zoccoli", 0.0135), (bag, "terra_umida", 0.0115)):
        mc = msk[:-1, :-1] & msk[1:, :-1] & msk[1:, 1:] & msk[:-1, 1:]
        if mc.any(): L.aggiungi(nome, np.stack([X, Y, np.full(X.shape, z)], -1).reshape(-1, 3), F[mc].reshape(-1, 4), np.stack([X, Y], -1).reshape(-1, 2))
    P_ = np.c_[X[core], Y[core]]
    for i in (rr.choice(len(P_), min(len(P_), int(rr.integers(4, 10))), replace=False) if len(P_) else []):   # pozzette negli zoccoli
        c = P_[i]; r_ = rr.uniform(0.03, 0.07); aa = np.linspace(0, 2 * math.pi, 13)[:-1]; rk = r_ * (1 + 0.25 * rr.normal(0, 1, 12))
        V = np.vstack([np.c_[c[0] + rk * np.cos(aa), c[1] + rk * np.sin(aa) * 0.7, np.full(12, 0.0145)], [c[0], c[1], 0.0145]])
        L.aggiungi("pozzetta", V, [[k, (k + 1) % 12, 12] for k in range(12)], V[:, :2])


def tronco_scavato(C, x0, x1, Pm, hb, mat_taglio, r=None, parete=0.055, testa=0.1):
    """Mezzo tronco scavato: corteccia fuori, piano di taglio a quota hb, conca che non arriva alle teste. Restituisce (xi0, xi1, mezza larghezza della conca, centro, raggio dentro)."""
    L, rr = C.L, C.rr
    # mezzo tronco: corteccia fuori, taglio piano in alto, conca scavata che non arriva alle teste
    r = r or Pm / 2 + 0.04; zc = hb - r * 0.35; ang = math.acos(np.clip((hb - zc) / r, -1, 1))       # il piano di taglio sta a hb
    A_, X_ = np.meshgrid(np.linspace(-math.pi + ang, math.pi - ang, 24), np.linspace(x0, x1, max(8, int((x1 - x0) / 0.1))), indexing="ij")
    Rr = r * (1 + 0.02 * rumore(*A_.shape, 4, 4, C.n()))
    P = np.stack([X_, Rr * np.sin(A_), zc - Rr * np.cos(A_)], -1)
    G.foglio(L, "palo_corteccia", A_.shape[0], A_.shape[1], P[::-1], np.stack([A_ * r, X_], -1)[::-1])
    ri = r - parete; xi0, xi1 = x0 + testa, x1 - testa
    hc = r * math.sin(ang); hci = math.sqrt(max(ri ** 2 - (hb - zc) ** 2, 1e-4))
    Ai, Xi = np.meshgrid(np.linspace(-math.asin(hci / ri), math.asin(hci / ri), 18), np.linspace(xi0, xi1, max(8, int((x1 - x0) / 0.1))), indexing="ij")
    Pi = np.stack([Xi, ri * np.sin(Ai), zc - ri * np.cos(Ai) + 0.004 * rumore(*Ai.shape, 3, 3, C.n())], -1)
    G.foglio(L, "asse2", Ai.shape[0], Ai.shape[1], Pi, np.stack([Ai * ri, Xi], -1))
    # piano di taglio: corona fra il bordo esterno e la conca, pieno alle teste
    du = 0.01; Xt, Yt = np.meshgrid(np.arange(x0, x1 + 1e-6, du), np.arange(-hc, hc + 1e-6, du), indexing="ij")
    msk = ~((Xt > xi0) & (Xt < xi1) & (np.abs(Yt) < hci))
    idx = np.arange(Xt.size).reshape(Xt.shape); F = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1)
    mc = msk[:-1, :-1] & msk[1:, :-1] & msk[1:, 1:] & msk[:-1, 1:]
    L.aggiungi(mat_taglio, np.stack([Xt, Yt, np.full(Xt.shape, hb)], -1).reshape(-1, 3), F[mc].reshape(-1, 4), np.stack([Xt, Yt], -1).reshape(-1, 2))
    for xx, s_ in ((x0, -1), (x1, 1)):                                         # teste: segmento di cerchio
        aa = np.linspace(-math.pi + ang, math.pi - ang, 20); ring = np.c_[np.full(20, xx), r * np.sin(aa), zc - r * np.cos(aa)]
        if "testa_tronco" not in L.mat: L.materiale("testa_tronco", G.t_testa(C.n(), C.LG, C.st))
        V = np.vstack([ring, [xx, 0, (zc - r + hb) / 2]]); Fs = [[i, i + 1, 20] if s_ > 0 else [i + 1, i, 20] for i in range(19)] + [[19, 0, 20] if s_ > 0 else [0, 19, 20]]
        L.aggiungi("testa_tronco", V, Fs, np.c_[(V[:, 1] / r + 1) / 2, (V[:, 2] - zc) / r / 2 + 0.5])
    for xx in (xi0, xi1):                                                      # teste della conca
        aa = np.linspace(-math.asin(hci / ri), math.asin(hci / ri), 12); ring = np.c_[np.full(12, xx), ri * np.sin(aa), zc - ri * np.cos(aa)]
        V = np.vstack([ring, [xx, 0, hb]]); L.aggiungi("asse2", V, [[i, i + 1, 12] for i in range(11)], V[:, 1:])
    return xi0, xi1, hci, zc, ri


def cassa(C, x0, x1, y0, y1, zb, hb, morsi, lucido, rattoppo, nrm_y=-1):
    """Cassa della mangiatoia: fondo, sponda davanti (bordo alto rosicchiato e lucido), sponda dietro più alta, teste; restituisce la quota del fondo."""
    L, rr = C.L, C.rr; t = 0.035; zf = zb + 0.04
    for k, yy in enumerate(np.arange(y0 + 0.02, y1 - 0.01, 0.2)):
        G.asse(L, "asse2", [x0 + t, min(yy + 0.1, y1 - 0.1), zf], [x1 - t, min(yy + 0.1, y1 - 0.1), zf], 0.19, 0.03, [0, 0, 1], C.n())
    hfr = hb - zb
    # sponda davanti: tavola larga, filo alto rosicchiato (tacche) e lucido
    mat_fr = "asse_lucida" if lucido else "asse"
    o = np.array([x1, y0 - t, zb + hfr])                                          # ruotata: il bordo «basso» di asse_rosicchiata è il filo alto
    C.asse_rosicchiata(o, [-1, 0, 0], [0, 0, -1], [0, -1, 0], x1 - x0, hfr, t, morsi=morsi, mat=mat_fr)
    if not morsi:                                                                  # coprifilo sul bordo (dove non è rosicchiato)
        G.asse(L, mat_fr, [x0 - 0.02, y0 - t * 0.5, hb + 0.015], [x1 + 0.02, y0 - t * 0.5, hb + 0.015], 0.07, 0.03, [0, 0, 1], C.n(), smusso=0.01)
    G.asse(L, "asse2", [x0, y1 + t / 2, zb + (hfr + 0.12) / 2], [x1, y1 + t / 2, zb + (hfr + 0.12) / 2], hfr + 0.12, t, [0, 1, 0], C.n())
    for xx in (x0 + t / 2, x1 - t / 2):
        G.asse(L, "asse", [xx, y0, zb + hfr / 2], [xx, y1, zb + hfr / 2], hfr, t, [1, 0, 0], C.n())
    if rattoppo:                                                                   # tavola nuova inchiodata sopra la sponda rotta
        if "asse_nuova" not in L.mat: L.materiale("asse_nuova", G.t_legno(C.n(), C.LG, 0.05))
        xm = rr.uniform(x0 + 0.3, x1 - 0.6); w = rr.uniform(0.35, 0.6); zz = zb + hfr * rr.uniform(0.35, 0.6)
        G.asse(L, "asse_nuova", [xm, y0 - t - 0.012, zz], [xm + w, y0 - t - 0.012, zz + rr.normal(0, 0.02)], 0.16, 0.02, [0, -1, 0], C.n())
        for xx in (xm + 0.03, xm + w - 0.03):
            for dz in (-0.05, 0.05): chiodo(C, [xx, y0 - t - 0.022, zz + dz], [0, -1, 0], 0.006)
    return zf + 0.015


def mangiatoia(C, R, SC, estrai, estrai_molti, misura, avvisi):
    L, rr = C.L, C.rr
    tipo = estrai("tipo", "forma_base", "tipo")
    con_rastr = tipo in ("rastrelliera_sopra_mangiatoia_al_muro", "rastrelliera_libera_a_v")
    rastr = estrai("rastrelliera", "struttura", "rastrelliera") if con_rastr else None
    tett = estrai("tettuccio", "struttura", "tettuccio") if tipo == "rastrelliera_libera_a_v" else "nessuno"
    dentro = estrai("dentro", "sopra_addosso", "dentro")
    seg_ok = ["bordo_rosicchiato", "legno_lucido_dai_musi", "fango_e_impronte", "asse_rattoppata", "niente"]
    if tipo == "tronco_scavato_a_terra": seg_ok.remove("asse_rattoppata")
    if tipo == "rastrelliera_libera_a_v": seg_ok = [s for s in seg_ok if s not in ("bordo_rosicchiato", "asse_rattoppata")]
    segni = estrai_molti("segni", "sopra_addosso", "segni", ammessi=seg_ok)
    suolo = estrai("suolo", "attorno", "suolo")
    legno, finitura, stato = C.legno_scelto, C.finitura, C.stato
    sc = dict(tipo=tipo, rastrelliera=rastr, tettuccio=tett, dentro=dentro, segni=segni, suolo=suolo, legno=legno, finitura=finitura, stato=stato)
    Lm = misura("lungo"); hb = misura("altezza_bordo"); Pm = misura("profondita")
    if tipo == "tronco_scavato_a_terra": hb = min(hb, 0.45); Pm = min(max(Pm, 0.4), 0.6)
    m = dict(lungo=round(Lm, 2), altezza_bordo=round(hb, 2), profondita=round(Pm, 2))
    materiali(C); cort = finitura == "con_corteccia"
    x0, x1 = -Lm / 2, Lm / 2; y0, y1 = -Pm / 2, Pm / 2
    al_muro = tipo == "rastrelliera_sopra_mangiatoia_al_muro"
    GX0, GX1, GY0, GY1 = x0 - 1.0, x1 + 1.0, y0 - 1.5, y1 + (0.45 if al_muro else 1.0)
    C.suolo(GX0, GX1, GY0, GY1, {"fango": "fango", "terra_battuta": "terra_battuta", "paglia_sparsa": "paglia_sparsa"}[suolo], sterco=0.2)
    if "fango_e_impronte" in segni: fango_impronte(C, x0 - 0.6, x1 + 0.6, y0 - 1.3, y0 + 0.05)
    morsi = "bordo_rosicchiato" in segni; lucido = "legno_lucido_dai_musi" in segni; ratt = "asse_rattoppata" in segni
    Htot = hb
    if tipo == "tronco_scavato_a_terra":
        xi0, xi1, hci, zc, ri = tronco_scavato(C, x0, x1, Pm, hb, "asse_lucida" if lucido else "asse")
        if morsi:
            for _ in range(int(rr.integers(6, 14))):
                xx = rr.uniform(xi0, xi1); G.sasso(L, "morso" if "morso" in L.mat else "asse2", [xx, -hci - 0.01, hb + 0.005], [rr.uniform(0.02, 0.05), 0.03, 0.02], C.n(), sud=1)
        zf = zc - ri + 0.02; Htot = hb
        if dentro != "vuota":
            mat = {"fieno": "fieno", "paglia": "paglia_mucchio", "avanzi_e_polvere": "fieno"}[dentro]
            mucchio(C, xi0 + 0.02, xi1 - 0.02, -hci * 0.8, hci * 0.8, zf + 0.04, ((hb - zf) * 0.9 if dentro != "avanzi_e_polvere" else 0.03), mat, 120 if dentro != "avanzi_e_polvere" else 30)
    else:
        if tipo == "cassetta_di_assi_su_piedi":
            zb = hb - rr.uniform(0.22, 0.3)
            for xx in (x0 + 0.08, x1 - 0.08):                                       # piedi a X alle teste
                for s_ in (-1, 1):
                    G.asse(L, "palo", [xx, s_ * (Pm / 2 + 0.12), 0.0], [xx, -s_ * (Pm / 2 - 0.05), zb + 0.05], 0.08, 0.05, [1, 0, 0], C.n(), smusso=0.008, storta=0.004)
                if rr.random() < 0.4: G.sasso(L, "pietra", [xx, 0, 0.02], [0.18, 0.14, 0.05], C.n(), sud=1, squadra=0.5)
            G.asse(L, "palo", [x0 + 0.08, 0, zb * 0.45], [x1 - 0.08, 0, zb * 0.45], 0.07, 0.05, [0, 0, 1], C.n(), smusso=0.008)
        else:
            zb = hb - rr.uniform(0.25, 0.32) if tipo == "rastrelliera_sopra_mangiatoia_al_muro" else 0.0
        if tipo == "rastrelliera_sopra_mangiatoia_al_muro":
            yw = y1 + 0.06; Hw = rr.uniform(2.4, 2.9); C.muro_casa(GX0 + 0.1, GX1 - 0.1, yw, Hw)
            for xx in np.linspace(x0 + 0.05, x1 - 0.05, max(2, int(Lm / 1.1) + 1)):  # piedi della mangiatoia
                C.palo([xx, y0 + 0.04, 0.0], zb, 0.05, squadrato=not cort, corteccia=cort, inclina=[0, 0, 0])
                G.asse(L, "palo", [xx, y0 + 0.02, zb - 0.03], [xx, yw, zb - 0.03], 0.07, 0.06, [0, 0, 1], C.n(), smusso=0.008)
            zf = cassa(C, x0, x1, y0, y1, zb, hb, morsi, lucido, ratt)
            # rastrelliera: traversa bassa sul bordo dietro, traversa alta murata e sporgente; pioli inclinati verso gli animali
            zr0 = hb + 0.1; zr1 = min(Hw - 0.25, zr0 + rr.uniform(0.75, 1.0)); yr1 = y0 + 0.05
            G.asse(L, "palo", [x0, y1 - 0.02, zr0], [x1, y1 - 0.02, zr0], 0.08, 0.07, [0, 0, 1], C.n(), smusso=0.01)
            G.asse(L, "palo", [x0, yr1, zr1], [x1, yr1, zr1], 0.09, 0.08, [0, 0, 1], C.n(), smusso=0.01)
            for xx in (x0 + 0.04, x1 - 0.04):                                       # mensole murate che reggono la traversa alta
                G.asse(L, "palo", [xx, yw, zr1 - 0.02], [xx, yr1 - 0.04, zr1 - 0.02], 0.07, 0.07, [0, 0, 1], C.n(), smusso=0.01)
                G.asse(L, "palo", [xx, yw, zr1 - 0.45], [xx, yr1 + 0.08, zr1 - 0.06], 0.05, 0.05, [1, 0, 0], C.n(), smusso=0.008)
            a = np.array([0, y1 - 0.02, zr0]); b = np.array([0, yr1, zr1])
            passo = {"pioli_tondi": 0.12, "stecche_squadrate": 0.11, "graticcio_rado": 0.16}[rastr]
            for xx in np.arange(x0 + 0.08, x1 - 0.05, passo):
                if rastr == "pioli_tondi": G.verga(L, "palo", np.array([a + [xx, 0, -0.03], b + [xx + rr.normal(0, 0.006), 0, 0.03]]), 0.016, C.n(), rastrema=0.05, k=7)
                elif rastr == "stecche_squadrate": G.asse(L, "asse2", a + [xx, 0, -0.03], b + [xx, 0, 0.03], 0.035, 0.03, [0, -1, 0.7], C.n(), smusso=0.005)
                else: G.verga(L, C.verga_mat(), np.array([a + [xx, 0, -0.03], (a + b) / 2 + [xx + rr.normal(0, 0.01), 0, 0], b + [xx, 0, 0.03]]), 0.012, C.n(), rastrema=0.2, k=6)
            if rastr == "graticcio_rado":
                for t in (0.35, 0.7):
                    p = a + (b - a) * t; G.verga(L, C.verga_mat(), np.array([p + [x0 + 0.05, 0, 0], p + [x1 - 0.05, 0, 0]]), 0.01, C.n(), rastrema=0.1, k=6)
            Htot = Hw
            if dentro in ("fieno", "paglia"):                                      # fieno nella rastrelliera (sale contro il muro) e nella mangiatoia
                mat = "fieno" if dentro == "fieno" else "paglia_mucchio"
                mucchio(C, x0 + 0.05, x1 - 0.05, y1 - 0.02, yw - 0.03, zr0 - 0.02, 0.05, mat, 80, pendio=(yw - 0.03, zr1 - 0.25))
                du = 0.025; Xr, Tr = np.meshgrid(np.arange(x0 + 0.06, x1 - 0.05, du), np.linspace(0.0, 0.8, 12), indexing="ij")
                Pr = a[None, None] + (b - a)[None, None] * Tr[..., None] + np.stack([Xr, np.zeros_like(Xr), np.zeros_like(Xr)], -1) + np.array([0, 0.03, 0]) + (0.03 * rumore(*Xr.shape, 3, 3, C.n()))[..., None] * np.array([0, -1, 0.3])
                G.foglio(L, mat, Xr.shape[0], Xr.shape[1], Pr, np.stack([Xr, Tr], -1))
                for _ in range(160):                                               # ciuffi che escono fra i pioli
                    xx = rr.uniform(x0 + 0.08, x1 - 0.08); t = rr.uniform(0.05, 0.8); p = a + (b - a) * t + [xx, 0.02, 0]
                    d = np.array([rr.normal(0, 0.3), -1.0, rr.uniform(-1.2, 0.2)]); d /= np.linalg.norm(d); l = rr.uniform(0.08, 0.25)
                    G.estrudi(L, "fieno_filo" if dentro == "fieno" else "paglia_filo", np.array([p, p + d * l * 0.5, p + d * l + [0, 0, -0.04]]), G.tondo(0.0017, 3), tappi=False)
        elif tipo == "cassetta_di_assi_su_piedi":
            zf = cassa(C, x0, x1, y0, y1, zb, hb, morsi, lucido, ratt)
        else:                                                                        # rastrelliera libera a V
            hr = rr.uniform(1.3, 1.6); wv = Pm * 0.5 + 0.35
            for xx in (x0, x1):                                                      # teste a cavalletto: due pali incrociati
                for s_ in (-1, 1):
                    a_ = np.array([xx, s_ * (wv + 0.12), 0.0]); b_ = np.array([xx, -s_ * 0.12, hr + 0.15])
                    if cort: G.verga(L, "palo_corteccia", np.linspace(a_, b_, 6), 0.05, C.n(), rastrema=0.1, k=8)
                    else: G.asse(L, "palo", a_, b_, 0.09, 0.08, [1, 0, 0], C.n(), smusso=0.01, storta=0.006)
            zv = 0.45
            G.asse(L, "palo", [x0, 0, zv], [x1, 0, zv], 0.09, 0.08, [0, 0, 1], C.n(), smusso=0.01)
            for s_ in (-1, 1): G.asse(L, "palo", [x0, s_ * wv * (hr - 0.05 - zv) / (hr + 0.15) * 1.0, hr - 0.05], [x1, s_ * wv * (hr - 0.05 - zv) / (hr + 0.15), hr - 0.05], 0.08, 0.07, [0, 0, 1], C.n(), smusso=0.01)
            yt = wv * (hr - 0.05 - zv) / (hr + 0.15)
            passo = {"pioli_tondi": 0.12, "stecche_squadrate": 0.11, "graticcio_rado": 0.16}[rastr]
            for s_ in (-1, 1):
                for xx in np.arange(x0 + 0.08, x1 - 0.05, passo):
                    a_ = np.array([xx, 0.0, zv]); b_ = np.array([xx, s_ * yt, hr - 0.05])
                    if rastr == "pioli_tondi": G.verga(L, "palo", np.array([a_, b_ + [0, s_ * 0.03, 0.04]]), 0.015, C.n(), rastrema=0.05, k=7)
                    elif rastr == "stecche_squadrate": G.asse(L, "asse2", a_, b_ + [0, s_ * 0.03, 0.04], 0.035, 0.03, [0, s_, 0.5], C.n(), smusso=0.005)
                    else: G.verga(L, C.verga_mat(), np.array([a_, (a_ + b_) / 2 + [rr.normal(0, 0.01), 0, 0], b_ + [0, s_ * 0.03, 0.04]]), 0.012, C.n(), rastrema=0.2, k=6)
            # vassoio di assi sotto, per il fieno che cade
            for s_ in (-1, 1): G.asse(L, "asse", [x0 + 0.05, s_ * 0.32, 0.28], [x1 - 0.05, s_ * 0.32, 0.28], 0.2, 0.025, [0, s_ * 0.4, 1], C.n())
            if dentro in ("fieno", "paglia"):
                mat = "fieno" if dentro == "fieno" else "paglia_mucchio"
                du = 0.025; Xr, Tr = np.meshgrid(np.arange(x0 + 0.06, x1 - 0.05, du), np.linspace(-1, 1, 24), indexing="ij")
                top = hr - 0.15 + 0.12 * rumore(*Xr.shape, 6, 6, C.n()) * (1 - Tr ** 2)
                Zr = zv + 0.05 + (top - zv - 0.05) * (np.abs(Tr) ** 0.8 * 0.6 + 0.4) * (1 - 0.0 * Tr)
                Yr = Tr * yt * 0.92 * (Zr - zv) / (hr - 0.05 - zv)
                Zr = np.where(np.abs(Tr) < 0.999, np.maximum(Zr, zv + 0.06) + (1 - np.abs(Tr)) * 0.25, Zr)
                G.foglio(L, mat, Xr.shape[0], Xr.shape[1], np.stack([Xr, Yr, Zr], -1), np.stack([Xr, Tr], -1))
                for _ in range(220):
                    xx = rr.uniform(x0 + 0.08, x1 - 0.08); s_ = rr.choice([-1, 1]); t = rr.uniform(0.15, 0.9)
                    p = np.array([xx, s_ * yt * t, zv + (hr - 0.05 - zv) * t]); d = np.array([rr.normal(0, 0.3), s_ * 1.0, rr.uniform(-1.0, 0.3)]); d /= np.linalg.norm(d); l = rr.uniform(0.08, 0.25)
                    G.estrudi(L, "fieno_filo" if dentro == "fieno" else "paglia_filo", np.array([p, p + d * l * 0.5, p + d * l + [0, 0, -0.04]]), G.tondo(0.0017, 3), tappi=False)
                for _ in range(90):                                                # fieno caduto a terra e sul vassoio
                    p = np.array([rr.uniform(x0, x1), rr.normal(0, 0.5), 0.01]); a = rr.uniform(0, 6)
                    G.estrudi(L, "fieno_filo2" if dentro == "fieno" else "paglia_filo", np.array([p, p + [0.15 * math.cos(a), 0.15 * math.sin(a), 0.02]]), G.tondo(0.0017, 3), tappi=False)
            if tett in ("assi", "paglia"):
                C.tetto(x0 - 0.05, x1 + 0.05, -wv * 0.5, wv * 0.5, hr + 0.12, 38.0 if tett == "assi" else 48.0, tett, forma="due_falde", sporto=(0.2, 0.15))
                Htot = hr + 0.9
            else: Htot = hr + 0.2
            zf = None
        if zf is not None and dentro != "vuota" and tipo != "rastrelliera_libera_a_v":
            mat = {"fieno": "fieno", "paglia": "paglia_mucchio", "avanzi_e_polvere": "fieno"}[dentro]
            mucchio(C, x0 + 0.05, x1 - 0.05, y0 + 0.02, y1 - 0.02, zf, (rr.uniform(0.1, 0.2) if dentro != "avanzi_e_polvere" else 0.025), mat, 140 if dentro != "avanzi_e_polvere" else 30)
    if dentro == "avanzi_e_polvere":
        C.fili_paglia([0, y0 - 0.5], 0.7, 120)
    righe = [f"{tipo.replace('_', ' ')}" + (f" · {rastr.replace('_', ' ')}" if rastr else "") + (f" · tettuccio {tett}" if tipo == "rastrelliera_libera_a_v" else ""),
             f"dentro: {dentro.replace('_', ' ')} · " + (", ".join(x.replace("_", " ") for x in segni if x != "niente") or "niente"),
             f"{suolo.replace('_', ' ')} · {stato} · {legno} · {finitura.replace('_', ' ')}"]
    return sc, m, righe, [GX1 - GX0, GY1 - GY0, max(Htot + 0.3, 1.5)]
