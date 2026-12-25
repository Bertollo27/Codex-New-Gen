# Letamaio (annesso del cortile): costruttore per annesso.py (ANNESSO=letamaio). Thread «Creare annessi e cortili del villaggio», 25/12.
# Tipi dalla scheda ricerca-reale/schede-variabili/letamaio.json: cumulo libero, con cordolo di pietre, recinto su tre lati, contro il muro.
# Il cumulo è un campo di quote fatto di forcate (gobbe tonde da 12-30 cm), a lati ripidi se pressato a strati, basso se sfatto; dal caso
# reale dei letamai vecchi: base scura e compatta, sopra le forcate chiare di paglia fresca, fili di paglia che escono, colaticcio bruno e lucido con l'orlo bagnato
# che cola in una pozza lucida dal lato basso, ortiche attorno. Suolo a z=0.
import math
import numpy as np
import annesso_geo as G
from annesso_geo import lin, smooth, rumore


def materiali(C, mat_):
    L = C.L
    if "letame_maturo" in L.mat: return
    base = G.t_terra(C.n(), razzolata=False, fango=0.9, paglia=0.35, sterco=0.0)
    base["col"] = base["col"] * np.array([0.55, 0.45, 0.38]); base["ruvido"] = 0.55
    L.materiale("letame_maturo", base)
    fr = G.t_terra(C.n(), razzolata=False, fango=0.2, paglia=1.0)
    fr["col"] = fr["col"] * np.array([0.82, 0.66, 0.45]); L.materiale("letame_fresco", G.sporca(fr, C.n(), [0.25, 0.18, 0.1], 0.45, macchia=10))
    mi = G.t_terra(C.n(), razzolata=False, fango=0.6, paglia=0.8)
    mi["col"] = mi["col"] * np.array([0.6, 0.48, 0.36]); L.materiale("letame_misto", mi)
    L.materiale("paglia_scura", G.t_tinta([0.26, 0.19, 0.11], 0.9)); L.materiale("paglia_letame", G.t_tinta([0.56, 0.43, 0.24], 0.85))
    # colaticcio dal caso reale: liquame bruno scuro (non nero), lucido, con la schiuma più chiara a chiazze e la paglia che galleggia
    g = rumore(256, 256, 18, 18, C.n()) * 0.6 + rumore(256, 256, 5, 5, C.n()) * 0.4
    sch = np.clip((g - 0.6) / 0.5, 0, 1)[..., None]
    col = lin(np.array([0.21, 0.135, 0.06])) * (1 + 0.12 * g)[..., None] * (1 - sch) + lin(np.array([0.33, 0.25, 0.14])) * sch
    L.materiale("colaticcio", dict(col=col, alt=0.0006 * sch[..., 0], tile=(0.8, 0.8), ruvido=0.05, forza=0.15))
    t = G.t_fango(C.n(), 0.8); t["col"] = t["col"] * np.array([0.84, 0.8, 0.74]); t["ruvido"] = 0.22
    L.materiale("terra_bagnata", t)
    L.materiale("ortica", G.sporca(G.t_tinta([0.17, 0.3, 0.1], 0.7), C.n(), [0.12, 0.22, 0.07], 0.4, macchia=8))


def cumulo(C, cx, cy, Lc, Wc, Hc, forma, maturazione, muro_y=None):
    """Campo di quote del cumulo: superellisse (lati ripidi se pressato), forcate a gobbe, materiali per altezza (maturo sotto, fresco sopra).
    muro_y: il cumulo è tagliato contro un muro a quella y (lato y>muro_y). Restituisce (funzione quota, punti della superficie)."""
    L, rr = C.L, C.rr
    esp = {"a_forcate": 2.6, "pressato_a_strati": 6.0, "sfatto_e_basso": 2.0}[forma]
    if forma == "sfatto_e_basso": Hc *= 0.55; Lc *= 1.15; Wc *= 1.15
    du = 0.025; X, Y = np.meshgrid(np.arange(cx - Lc / 2 - 0.3, cx + Lc / 2 + 0.3, du), np.arange(cy - Wc / 2 - 0.3, cy + Wc / 2 + 0.3, du), indexing="ij")
    if muro_y is not None:
        X, Y = np.meshgrid(np.arange(cx - Lc / 2 - 0.3, cx + Lc / 2 + 0.3, du), np.arange(cy - Wc / 2 - 0.3, muro_y - 0.01, du), indexing="ij")
    d = (np.abs(X - cx) / (Lc / 2)) ** esp + (np.abs(Y - cy) / (Wc / 2)) ** esp
    d = d ** (1 / esp) + 0.06 * rumore(*X.shape, 14, 14, C.n())
    if forma == "pressato_a_strati": prof = np.clip((1.0 - d) / 0.12, 0, 1) ** 0.7
    elif forma == "a_forcate": prof = np.clip(1 - d ** 2.2, 0, 1) ** 0.75
    else: prof = np.clip(1 - d ** 1.6, 0, 1) ** 1.1
    Z = Hc * prof
    # forcate: gobbe tonde, più fitte in cima (l'ultimo strame buttato sopra)
    nf = int(Lc * Wc * {"a_forcate": 26, "pressato_a_strati": 10, "sfatto_e_basso": 14}[forma])
    for _ in range(nf):
        px, py = cx + rr.uniform(-0.5, 0.5) * Lc, cy + rr.uniform(-0.5, 0.5) * Wc
        rf = rr.uniform(0.15, 0.35); hf = rr.uniform(0.03, 0.1) * (1.0 if forma == "a_forcate" else 0.5)
        g = np.exp(-((X - px) ** 2 + (Y - py) ** 2) / (rf * rf))
        Z = Z + hf * g * (prof > 0.05)
    Z = Z + 0.015 * rumore(*X.shape, 5, 5, C.n()) * (prof > 0.02)
    Z = np.where(prof > 0.001, Z, -0.02)
    P = np.stack([X, Y, Z], -1); idx = np.arange(X.size).reshape(X.shape)
    F = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1)
    Zc = (Z[:-1, :-1] + Z[1:, :-1] + Z[1:, 1:] + Z[:-1, 1:]) / 4
    vivo = Zc > -0.005
    hrel = Zc / max(Hc, 0.1) + 0.12 * rumore(*Zc.shape, 10, 10, C.n())
    soglia = {"fresco_paglioso": 0.25, "misto": 0.55, "maturo_scuro": 0.9}[maturazione]
    if forma == "pressato_a_strati":
        banda = np.floor(Zc / 0.16 + 0.3 * rumore(*Zc.shape, 30, 8, C.n())).astype(int) % 3     # strati di strame e letame sui fianchi
        quale = np.where(hrel > soglia + 0.15, 2, np.where(banda == 0, 2, np.where(banda == 1, 0, 1)))
    else:
        quale = np.where(hrel > soglia, 2, np.where(hrel > soglia - 0.3, 1, 0))
    gx, gy = np.gradient(Z, du); gn = np.hypot(gx, gy) + 1e-6                     # UV che seguono il fianco (niente trama stirata in verticale)
    UVs = np.stack([X - gx / gn * np.maximum(Z, 0) * np.minimum(gn, 3) / 3, Y - gy / gn * np.maximum(Z, 0) * np.minimum(gn, 3) / 3], -1).reshape(-1, 2)
    for k, nm in enumerate(("letame_maturo", "letame_misto", "letame_fresco")):
        m = vivo & (quale == k)
        if m.any(): L.aggiungi(nm, P.reshape(-1, 3), F[m].reshape(-1, 4), UVs)
    # fili di paglia che escono dalle forcate (chiari in cima, scuri e flosci in basso)
    sup = P.reshape(-1, 3)[(Z.ravel() > 0.04)]
    if len(sup):
        n_ = int(min(900, 90 * Lc * Wc))
        for i in rr.choice(len(sup), n_):
            p = sup[i]; fresco = p[2] / Hc > soglia - 0.1
            a = rr.uniform(0, 2 * math.pi); l = rr.uniform(0.06, 0.22); el = rr.uniform(-0.2, 0.7 if fresco else 0.2)
            dd = np.array([math.cos(a), math.sin(a), el]); dd /= np.linalg.norm(dd)
            Q = p - dd * l * 0.3 + np.linspace(0, 1, 4)[:, None] * dd * l + np.array([0, 0, -0.03]) * np.linspace(0, 1, 4)[:, None] ** 2
            G.estrudi(L, ("paglia_letame" if rr.random() < 0.8 else "paglia_filo") if fresco else "paglia_scura", Q, G.tondo(0.0018, 3), tappi=False)
    def quota(x, y):
        i = int(np.clip((x - X[0, 0]) / du, 0, X.shape[0] - 1)); j = int(np.clip((y - Y[0, 0]) / du, 0, X.shape[1] - 1)); return float(Z[i, j])
    return quota, Hc, Lc, Wc


def ortica(C, c):
    """Pianta d'ortica: fusto dritto a sezione quadra, foglie opposte a croce, ovate e dentate, pendenti; cime più piccole."""
    L, rr = C.L, C.rr; c = np.asarray(c, float); h = rr.uniform(0.35, 0.9)
    top = c + [rr.normal(0, 0.04), rr.normal(0, 0.04), h]
    G.verga(L, "ortica", np.linspace(c, top, 5), 0.004, C.n(), rastrema=0.5, k=4)
    nn = int(h / 0.08); a0 = rr.uniform(0, math.pi)
    for k in range(nn):
        t = (k + 1) / (nn + 1); p = c + (top - c) * t; ls = 0.09 * (1.1 - 0.7 * t)
        for s_ in (0, math.pi):
            a = a0 + (k % 2) * math.pi / 2 + s_; d = np.array([math.cos(a), math.sin(a), -0.25]); d /= np.linalg.norm(d)
            e = np.cross(d, [0, 0, 1]); e /= np.linalg.norm(e)
            S, T = np.meshgrid(np.linspace(0, 1, 6), np.linspace(-1, 1, 5), indexing="ij")
            larg = ls * 0.45 * np.sin(np.pi * np.clip(S * 0.95 + 0.05, 0, 1)) ** 0.8 * (1 + 0.12 * np.sign(np.sin(S * 22)))   # bordo dentato
            Pp = p + S[..., None] * d * ls + (T * larg)[..., None] * e + (np.abs(T) * ls * 0.12)[..., None] * np.array([0, 0, 1]) - (S ** 2 * ls * 0.25)[..., None] * np.array([0, 0, 1])
            G.foglio(L, "ortica", 6, 5, Pp, np.stack([S * ls, T * ls * 0.45], -1))
            G.foglio(L, "ortica", 6, 5, Pp[:, ::-1] - [0, 0, 0.0008], np.stack([S * ls, T * ls * 0.45], -1)[:, ::-1])


def letamaio(C, R, SC, estrai, estrai_molti, misura, avvisi):
    L, rr = C.L, C.rr
    tipo = estrai("tipo", "forma_base", "tipo")
    recinto = estrai("recinto", "struttura", "recinto") if tipo == "recinto_su_tre_lati" else None
    mat_ = estrai("maturazione", "struttura", "maturazione")
    forma = estrai("forma", "struttura", "forma_del_cumulo")
    cose = estrai_molti("cose", "sopra_addosso", "cose")
    segni = estrai_molti("segni", "sopra_addosso", "segni")
    suolo = estrai("suolo", "attorno", "suolo")
    legno, finitura, stato = C.legno_scelto, C.finitura, C.stato
    sc = dict(tipo=tipo, recinto=recinto, maturazione=mat_, forma=forma, cose=cose, segni=segni, suolo=suolo, legno=legno, finitura=finitura, stato=stato)
    Lc = misura("lungo"); Wc = misura("largo"); Hc = misura("alto")
    m = dict(lungo=round(Lc, 2), largo=round(Wc, 2), alto=round(Hc, 2))
    materiali(C, mat_)
    GX0, GX1, GY0, GY1 = -Lc / 2 - 1.6, Lc / 2 + 1.6, -Wc / 2 - 1.8, Wc / 2 + (0.7 if tipo == "contro_il_muro" else 1.3)
    C.suolo(GX0, GX1, GY0, GY1, {"fango": "fango", "terra_battuta": "terra_battuta", "erba_rada": "erba_rada"}[suolo], sterco=0.25)
    cort = finitura == "con_corteccia"
    muro_y = None
    if tipo == "contro_il_muro":
        muro_y = Wc / 2 + 0.05; C.muro_casa(GX0 + 0.2, GX1 - 0.2, muro_y, rr.uniform(2.4, 3.0))
        if "muro_sporco" not in L.mat: pass
    cy = 0.0 if tipo != "contro_il_muro" else 0.15
    if tipo == "cordolo_di_pietre":
        hc = rr.uniform(0.22, 0.35); mx, my = Lc / 2 + 0.25, Wc / 2 + 0.25; varco = rr.uniform(-0.3, 0.3)
        C.muretto([-mx, -my], [varco - 0.45, -my], hc, 0.28)
        C.muretto([varco + 0.45, -my], [mx, -my], hc, 0.28)
        C.muretto([mx, -my], [mx, my], hc, 0.28); C.muretto([mx, my], [-mx, my], hc, 0.28); C.muretto([-mx, my], [-mx, -my], hc, 0.28)
    if tipo == "recinto_su_tre_lati":
        hr = rr.uniform(0.85, 1.15); mx, my = Lc / 2 + 0.2, Wc / 2 + 0.2
        lati = [((-mx, my), (mx, my), [0, 1, 0]), ((mx, -my), (mx, my), [1, 0, 0]), ((-mx, my), (-mx, -my), [-1, 0, 0])]
        for A, B, nrm in lati:
            A_, B_ = np.asarray(A, float), np.asarray(B, float)
            if recinto == "graticcio": C.graticcio(A_, B_, 0.0, hr, nrm, fitto=True)
            elif recinto == "assi":
                for xx in np.linspace(0, 1, max(2, int(np.linalg.norm(B_ - A_) / 1.2) + 1)): C.palo(np.r_[A_ + (B_ - A_) * xx, 0] + np.r_[nrm[:2], 0] * 0.05, hr + 0.08, 0.05, corteccia=cort)
                d = (B_ - A_) / np.linalg.norm(B_ - A_)
                for k, zz in enumerate(np.arange(0.06, hr, 0.22)):
                    G.asse(L, "asse" if k % 2 else "asse2", np.r_[A_ - d * 0.05, zz + 0.1], np.r_[B_ + d * 0.05, zz + 0.1], 0.2, 0.03, np.r_[nrm[:2], 0], C.n(), storta=0.006)
            else:
                for xx in np.linspace(0, 1, max(2, int(np.linalg.norm(B_ - A_) / 1.0) + 1)): C.palo(np.r_[A_ + (B_ - A_) * xx, 0] + np.r_[nrm[:2], 0] * 0.06, hr + 0.05, 0.045, corteccia=True)
                for zz in (0.3, hr - 0.1):
                    G.verga(L, "palo_corteccia", np.linspace(np.r_[A_, zz] + np.r_[nrm[:2], 0] * 0.1, np.r_[B_, zz + rr.normal(0, 0.03)] + np.r_[nrm[:2], 0] * 0.1, 6), 0.035, C.n(), rastrema=0.2, k=7)
    quota, Hc2, Lc2, Wc2 = cumulo(C, 0.0, cy, Lc, Wc, Hc, forma, mat_, muro_y=muro_y)
    if "colaticcio" in segni:
        # pozza bruna e lucida dal lato basso (davanti), con rivoli dal piede del cumulo; attorno l'orlo di terra bagnata che sfuma
        du = 0.025; X, Y = np.meshgrid(np.arange(-Lc2 / 2 - 0.8, Lc2 / 2 + 0.8, du), np.arange(-Wc2 / 2 - 1.4, -Wc2 / 2 + 0.6, du), indexing="ij")
        px = rr.uniform(-Lc2 * 0.3, Lc2 * 0.3)
        dd = ((X - px) / (Lc2 * 0.28)) ** 2 + ((Y + Wc2 / 2 + 0.25) / 0.32) ** 2 + 0.4 * rumore(*X.shape, 8, 8, C.n())
        rv = np.abs(X - px - 0.15 * np.sin(Y * 6)) - 0.02 * rumore(*X.shape, 3, 3, C.n())
        liq = (dd < 1.0) | ((rv < 0.045) & (Y > -Wc2 / 2 - 0.3))
        frangia = 0.35 * rumore(*X.shape, 2, 2, C.n())                           # orlo bagnato: largo e frastagliato, a macchie che si staccano
        bag = ((dd < 1.9 + frangia) | ((rv < 0.11 + 0.04 * frangia) & (Y > -Wc2 / 2 - 0.45))) & ~liq
        idx = np.arange(X.size).reshape(X.shape); F = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1)
        for msk, nome, z in ((liq, "colaticcio", 0.013), (bag, "terra_bagnata", 0.0105)):
            mc = msk[:-1, :-1] & msk[1:, :-1] & msk[1:, 1:] & msk[:-1, 1:]
            Zp = np.full(X.shape, z) - (0.004 * np.clip(1.0 - dd, 0, 1) if nome == "colaticcio" else 0.0)
            if mc.any(): L.aggiungi(nome, np.stack([X, Y, Zp], -1).reshape(-1, 3), F[mc].reshape(-1, 4), np.stack([X, Y], -1).reshape(-1, 2))
        P_ = np.c_[X[liq], Y[liq]]                                                # paglia che galleggia, a fili sparsi e a ciuffetti
        for i in rr.choice(len(P_), min(len(P_), int(rr.integers(25, 50))), replace=False):
            a_ = rr.uniform(0, math.pi); l_ = rr.uniform(0.05, 0.16); p0 = np.r_[P_[i], 0.0135]
            d_ = np.array([math.cos(a_), math.sin(a_), 0.0])
            G.estrudi(L, "paglia_letame" if rr.random() < 0.6 else "paglia_scura", np.array([p0 - d_ * l_ / 2, p0 + d_ * l_ / 2 + [0, 0, 0.002]]), G.tondo(0.0018, 3), tappi=False)
    if "ortiche_attorno" in segni:
        for _ in range(int(rr.integers(14, 30))):
            a = rr.uniform(0, 2 * math.pi); r_ = rr.uniform(1.0, 1.3)
            x, y = math.cos(a) * (Lc2 / 2) * r_ + rr.normal(0, 0.15), cy + math.sin(a) * (Wc2 / 2) * r_ + rr.normal(0, 0.15)
            if muro_y is not None and y > muro_y - 0.08: y = muro_y - 0.1
            if not (GX0 < x < GX1 and GY0 < y < GY1): continue
            if tipo == "cordolo_di_pietre" and abs(x) < Lc / 2 + 0.45 and abs(y) < Wc / 2 + 0.45: x = math.copysign(Lc / 2 + 0.5 + rr.uniform(0, 0.3), x)
            ortica(C, [x, y, 0.0])
    if suolo == "erba_rada":
        for _ in range(90):
            p = [rr.uniform(GX0, GX1), rr.uniform(GY0, GY1), 0.0]
            if abs(p[0]) < Lc2 / 2 + 0.2 and abs(p[1] - cy) < Wc2 / 2 + 0.2: continue
            C.ciuffo(p, [0, 0, 1], rr.integers(5, 10), alto=rr.uniform(0.15, 0.4))
    if "strame_sparso" in cose:
        C.fili_paglia([0, -Wc2 / 2 - 0.6], 0.9, 260)
        for _ in range(4):
            q = [rr.uniform(-Lc2 / 2, Lc2 / 2), -Wc2 / 2 - rr.uniform(0.3, 1.0)]
            for _ in range(25):
                a = rr.uniform(0, 2 * math.pi); p = np.array([q[0] + rr.normal(0, 0.08), q[1] + rr.normal(0, 0.08), 0.01])
                G.estrudi(L, "paglia_filo", np.array([p, p + [0.12 * math.cos(a), 0.12 * math.sin(a), rr.uniform(0.0, 0.05)]]), G.tondo(0.0018, 3), tappi=False)
    if "forca_infilata" in cose:
        ferro_ok = rr.random() < 0.5
        x0, y0 = rr.uniform(-Lc2 * 0.25, Lc2 * 0.25), cy + rr.uniform(-Wc2 * 0.2, Wc2 * 0.1)
        z0 = quota(x0, y0); a = rr.uniform(0, 2 * math.pi); d = np.array([0.45 * math.cos(a), 0.45 * math.sin(a), 1.0]); d /= np.linalg.norm(d)
        p0 = np.array([x0, y0, z0 - 0.15])
        G.verga(L, "palo", np.array([p0, p0 + d * 1.35]), 0.017, C.n(), rastrema=0.05, k=8)
        if ferro_ok:
            if "ferro" not in L.mat: L.materiale("ferro", G.t_tinta([0.21, 0.19, 0.17], 0.55))
            G.asse(L, "ferro", p0 - d * 0.02, p0 + d * 0.08, 0.06, 0.012, np.cross(d, [0, 0, 1]), C.n())
    if "asse_per_salire" in cose:
        x0 = rr.uniform(-Lc2 * 0.2, Lc2 * 0.2); top = np.array([x0, cy - Wc2 * 0.1, quota(x0, cy - Wc2 * 0.1) + 0.02]); bot = np.array([x0 + rr.normal(0, 0.2), cy - Wc2 / 2 - 0.9, 0.02])
        G.asse(L, "asse2", bot, top, 0.24, 0.035, np.cross(top - bot, [1, 0, 0]) * -1 / np.linalg.norm(np.cross(top - bot, [1, 0, 0])), C.n(), storta=0.004)
        for t in np.linspace(0.15, 0.85, 4):
            p = bot + (top - bot) * t + [0, 0, 0.025]; G.asse(L, "asse2", p - [0.1, 0, 0], p + [0.1, 0, 0], 0.03, 0.02, [0, 0, 1], C.n())
    righe = [f"{tipo.replace('_', ' ')}" + (f" di {recinto.replace('_', ' ')}" if recinto else "") + f" · {mat_.replace('_', ' ')} · {forma.replace('_', ' ')}",
             ", ".join(x.replace("_", " ") for x in [s for s in cose + segni if s != "niente"]) or "niente",
             f"{suolo.replace('_', ' ')} · {stato} · {legno}"]
    return sc, m, righe, [GX1 - GX0, GY1 - GY0, max(Hc2 + 0.5, 2.0 if tipo != "contro_il_muro" else 3.0)]
