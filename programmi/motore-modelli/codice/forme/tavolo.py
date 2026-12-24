# Forma della macrocategoria TAVOLO: struttura minima (piano in assi, gambe, grembiali) e le parti che le schede aggiungono.
# La esegue l'anello «forma» della catena (codice/catena.py) con R, CTX, SEME_P. Il lato «davanti» è -Y (dove ci si siede).
# Misure d'uso: il nodo dei tavoli non è ancora studiato sul reale.
import bpy, bmesh, math, json, os
import numpy as np
from legno import *
import legno

legno.DORATURA = R.parte("doratura")
GAMBE = (R.scheda("gambe") or "squadrate").replace("-", " "); INTARSI = R.parte("intarsi")
LATO_P = CTX.get("passaggio") or ("destra" if R.caso("lato").random() < 0.5 else "sinistra")
SXP = 1 if LATO_P == "destra" else -1          # visto da chi siede davanti (-Y): la sua destra è +X
M = {"alto": R.misura("alto"), "piano": {"lungo": R.misura("lungo"), "profondo": R.misura("profondo"), "spessore": R.misura("spessore"),
     "assi": R.scelta("assi_piano"), "fessura": 0.0025},
     "gamba": {"alto": 0, "basso": 0, "rientro": R.misura("rientro")}, "grembiale": {"alto": 0.09, "spessore": 0.024},
     "traversa": {"lato": 0.035, "z": 0.14}, "voxel": 0.003}
_g = R.misura("gamba"); M["gamba"]["alto"] = _g; M["gamba"]["basso"] = _g * 0.83
P_ = M["piano"]; ZT = M["alto"]; ZTB = ZT - P_["spessore"]; Gm = M["gamba"]; Gr = M["grembiale"]
XG = P_["lungo"] / 2 - Gm["rientro"]; YG = P_["profondo"] / 2 - Gm["rientro"]

# ---- gambe rastremate
for nome, sx, sy in (("gamba_davanti_sx", -1, -1), ("gamba_davanti_dx", 1, -1), ("gamba_dietro_sx", -1, 1), ("gamba_dietro_dx", 1, 1)):
    H = ZTB + 0.004
    a_, b_ = Gm["alto"], Gm["basso"]
    if GAMBE == "tornite":
        r = a_ / 2; zb = H - Gr["alto"] - 0.015
        bm = tornio([(0, r * 0.6), (0.015, r * 0.78), (0.04, r * 0.62), (zb * 0.3, r * 0.6), (zb * 0.55, r * 0.85), (zb * 0.72, r * 0.68),
                     (zb * 0.8, r * 0.95), (zb * 0.85, r * 0.62), (zb * 0.94, r * 0.86), (zb, r * 0.72), (zb + 0.002, r * 1.12), (H, r * 1.12)], lati=12)
    elif GAMBE == "a sciabola":   # ginocchio verso l'esterno, in diagonale
        k_ = 0.03; ex, ey = sx * 0.7, sy * 0.7
        bm = tronco([(0, b_ * 1.1, b_ * 1.1, ex * 0.012, ey * 0.012), (0.05, b_ * 0.65, b_ * 0.65, -ex * 0.004, -ey * 0.004), (H * 0.35, b_ * 0.75, b_ * 0.75, 0, 0),
                     (H * 0.7, a_ * 0.95, a_ * 0.95, ex * k_, ey * k_), (H * 0.88, a_, a_, ex * k_ * 0.6, ey * k_ * 0.6), (H, a_, a_, 0, 0)])
    else:
        bm = tronco([(0, b_, b_, 0, 0), (H * 0.6, a_ * 0.98, a_ * 0.98, 0, 0), (H, a_, a_, 0, 0)])
    def loc(P, N, sx=sx, sy=sy, H=H): return flesso(P, 2, 2, 0.0016 * sx, 0.0012 * -sy, 0, 1, H)
    def ext(P, N, c): return mescola(c, smooth(0.04, 0.0, P[:, 2]), COL["sporco"], 0.6)
    def posa(P, sx=sx, sy=sy): P[:, 0] += sx * XG; P[:, 1] += sy * YG; return P
    pezzo(nome, bm, M["voxel"], 2, locale=loc, extra=ext, posa=posa, spigoli=0.0016, smusso=0.003)

# ---- grembiali e traverse (H in basso)
def trave(nome, a, b, z, sez_l, sez_h, consumo=None, spig=0.0012):
    L = math.dist(a, b); ang = math.atan2(b[1] - a[1], b[0] - a[0])
    bm = tronco([(0, sez_l, sez_h, 0, 0), (L, sez_l, sez_h, 0, 0)])
    def loc(P, N, L=L): return flesso(P, 2, 2, 0.0014, -0.0012, 0, 1, L)
    def ext(P, N, c, L=L, nome=nome):
        if INTARSI and nome == "grembiale_davanti":
            ins = 0.012; d = np.minimum(L / 2 - np.abs(P[:, 2] - L / 2) - 0.03, sez_h / 2 - np.abs(P[:, 1]))
            c = mescola(c, smooth(0.0016, 0.0008, np.abs(d - ins)) * (P[:, 0] > sez_l / 2 - 0.004), COL["intarsio"], 0.9)
        if consumo:
            t = P[:, 2] - L * consumo; sopra = np.clip(P[:, 1] / (sez_h / 2), 0, 1)
            c = mescola(c, np.exp(-(t / 0.12) ** 2) * sopra, COL["consumato"], min(0.9, TPI))
        return c
    def posa(P):
        Q = np.empty_like(P); t = P[:, 2]; dx, dy = math.cos(ang), math.sin(ang)
        Q[:, 0] = a[0] + dx * t - dy * P[:, 0]; Q[:, 1] = a[1] + dy * t + dx * P[:, 0]; Q[:, 2] = z + P[:, 1]
        return Q
    pezzo(nome, bm, M["voxel"], 2, locale=loc, extra=ext, posa=posa, spigoli=spig, smusso=0.003)

zg = ZTB - Gr["alto"] / 2
e = Gm["alto"] / 2 - Gr["spessore"] / 2 - 0.004
trave("grembiale_davanti", (-XG, -YG - e), (XG, -YG - e), zg, Gr["spessore"], Gr["alto"])
trave("grembiale_dietro", (-XG, YG + e), (XG, YG + e), zg, Gr["spessore"], Gr["alto"])
trave("grembiale_sx", (-XG - e, -YG), (-XG - e, YG), zg, Gr["spessore"], Gr["alto"])
trave("grembiale_dx", (XG + e, -YG), (XG + e, YG), zg, Gr["spessore"], Gr["alto"])
T = M["traversa"]
trave("traversa_sx", (-XG, -YG), (-XG, YG), T["z"], T["lato"], T["lato"] * 1.2)
trave("traversa_dx", (XG, -YG), (XG, YG), T["z"], T["lato"], T["lato"] * 1.2)
if R.scelta("traversa_mezzo"):
    TPI = R.segno("traversa_piedi"); TPOS = float(R.caso("piedi").uniform(0.3, 0.7))
    trave("traversa_mezzo", (-XG, 0), (XG, 0), T["z"] + 0.01, T["lato"], T["lato"] * 1.2, consumo=TPOS if TPI else None)
    if TPI: difetto("traversa_mezzo", f"chiara e consumata sopra, al {TPOS:.0%} della lunghezza", "ci si appoggiano i piedi da seduti")

# unioni dichiarate (controllo «ogni parte tocca ciò a cui si unisce»)
unisci("grembiale_davanti", "gamba_davanti_sx", "gamba_davanti_dx"); unisci("grembiale_dietro", "gamba_dietro_sx", "gamba_dietro_dx")
unisci("grembiale_sx", "gamba_davanti_sx", "gamba_dietro_sx"); unisci("grembiale_dx", "gamba_davanti_dx", "gamba_dietro_dx")
unisci("traversa_sx", "gamba_davanti_sx", "gamba_dietro_sx"); unisci("traversa_dx", "gamba_davanti_dx", "gamba_dietro_dx")
if R.scelta("traversa_mezzo"): unisci("traversa_mezzo", "traversa_sx", "traversa_dx")
for _g in ("gamba_davanti_sx", "gamba_davanti_dx", "gamba_dietro_sx", "gamba_dietro_dx"): unisci(_g, "piano_asse_*")

# ---- piano: assi per il lungo; segni d'uso tutti da regole
nA = P_["assi"]; y0 = -P_["profondo"] / 2
_w = R.caso("assi_piano").uniform(0.85, 1.15, nA); bordi = np.r_[0, np.cumsum(_w) / _w.sum()] * P_["profondo"]
SPA = R.segno("spigolo_avambracci"); AMM = R.segno("angolo_ammaccato")
ALZ = R.segno("asse_alzata"); A_ALZ = int(R.caso("asse_alzata").integers(0, nA))
_rt = R.caso("tagli"); nT = R.conta("tagli_coltello")
# i tagli: un gruppo vicino a chi siede, quasi paralleli (±10°), lunghi 3-8 cm
gx = _rt.uniform(-P_["lungo"] / 2 + 0.2, P_["lungo"] / 2 - 0.2); gy = _rt.uniform(0.08, 0.20); g_an = _rt.uniform(0, math.pi)
TAGLI = [(gx + _rt.normal(0, 0.025), gy + _rt.normal(0, 0.02), g_an + math.radians(_rt.uniform(-10, 10)), _rt.uniform(0.03, 0.08),
          R.intensita("tagli_coltello", _rt)) for _ in range(nT)]
_ra = R.caso("aloni"); ALONI = [(_ra.uniform(-P_["lungo"] / 2 + 0.12, P_["lungo"] / 2 - 0.12), _ra.uniform(0.15, P_["profondo"] - 0.12),
                                 _ra.uniform(0.035, 0.06)) for _ in range(R.conta("aloni"))]
for i in range(nA):
    ya = y0 + bordi[i] + (P_["fessura"] / 2 if i else 0); yb = y0 + bordi[i + 1] - (P_["fessura"] / 2 if i < nA - 1 else 0)
    alzo = ALZ if (ALZ and i == A_ALZ) else 0.0
    bm = prisma([(-P_["lungo"] / 2, ya), (P_["lungo"] / 2, ya), (P_["lungo"] / 2, yb), (-P_["lungo"] / 2, yb)], ZTB, ZT + alzo)
    def taglio(P, cx, cy, an, L):
        u = (P[:, 0] - cx) * math.cos(an) + (P[:, 1] - y0 - cy) * math.sin(an); v = -(P[:, 0] - cx) * math.sin(an) + (P[:, 1] - y0 - cy) * math.cos(an)
        return u, v
    def loc(P, N, i=i, ya=ya, yb=yb, alzo=alzo):
        mid = (ya + yb) / 2; w = (yb - ya) / 2; zt = ZT + alzo; top = smooth(zt - 0.012, zt, P[:, 2])
        P[:, 2] -= 0.0008 * legno.K["eta"] * (1 - ((P[:, 1] - mid) / w) ** 2).clip(0) * top        # imbarcamento leggero
        if i == 0 and SPA:   # spigolo davanti consumato dove si appoggiano gli avambracci
            fr = smooth(ya + 0.03, ya, P[:, 1]); cen = smooth(0.45, 0.2, np.abs(P[:, 0]))
            P[:, 2] -= SPA * fr * cen * top; P[:, 1] += SPA * 0.8 * fr * cen * smooth(zt - 0.02, zt, P[:, 2])
        if i == 0 and AMM:   # angolo davanti verso il passaggio ammaccato
            d = np.hypot(P[:, 0] - SXP * P_["lungo"] / 2, P[:, 1] - ya)
            sp = smooth(0.035, 0.008, d) * smooth(zt - 0.03, zt, P[:, 2])
            P[:, 2] -= AMM * sp; P[:, 0] -= SXP * AMM * 0.66 * sp
        for (cx, cy, an, L, pr) in TAGLI:
            u, v = taglio(P, cx, cy, an, L)
            P[:, 2] -= pr * smooth(0.0016, 0.0003, np.abs(v)) * smooth(L / 2, L / 2 - 0.01, np.abs(u)) * top
        return P
    def ext(P, N, c, i=i, ya=ya, yb=yb, alzo=alzo):
        zt = ZT + alzo; top = smooth(zt - 0.004, zt, P[:, 2])
        if i == 0 and SPA:
            fr = smooth(ya + 0.05, ya, P[:, 1]) * smooth(0.5, 0.2, np.abs(P[:, 0]))
            c = mescola(c, fr, COL["consumato"], min(0.9, 0.55 * SPA / 0.0025))
        for (cx, cy, an, L, pr) in TAGLI:
            u, v = taglio(P, cx, cy, an, L)
            c = mescola(c, smooth(0.0022, 0.0004, np.abs(v)) * smooth(L / 2, L / 2 - 0.01, np.abs(u)) * top, COL["sporco"], 0.7)
        for (ax, ay, ar) in ALONI:   # anello scuro, più scuro sul bordo
            d = np.hypot(P[:, 0] - ax, P[:, 1] - y0 - ay)
            anello = smooth(0.012, 0.0, np.abs(d - ar)) * 0.8 + smooth(ar, ar - 0.02, d) * 0.25
            c = mescola(c, anello * top, COL["testa"], 0.6)
        return c
    pezzo(f"piano_asse_{i + 1}", bm, M["voxel"], 0, locale=loc, extra=ext, spigoli=0.0018, smusso=0.004)
lato_t = "destro" if SXP > 0 else "sinistro"
if SPA: difetto("piano_asse_1", f"spigolo davanti consumato di {SPA * 1000:.1f} mm e chiaro al centro", "ci si appoggiano gli avambracci")
if AMM: difetto("piano_asse_1", f"angolo davanti {lato_t} ammaccato", "è l'angolo verso il passaggio: urti ripetuti")
if TAGLI: difetto("piano", f"{len(TAGLI)} tagli di coltello quasi paralleli" if len(TAGLI) > 1 else "un taglio di coltello", "si è tagliato il pane direttamente sul piano")
if ALONI: difetto("piano", f"{len(ALONI)} aloni scuri ad anello" if len(ALONI) > 1 else "un alone scuro ad anello", "brocca bagnata lasciata sempre nello stesso posto")
if ALZ: difetto(f"piano_asse_{A_ALZ + 1}", f"{ALZ * 1000:.1f} mm più alta delle altre", "l'asse ha lavorato con l'umidità")


# ---- tovaglia (parte della scheda del livello): foglio di tessuto sul piano che ricade sui lati con pieghe e angoli a cono
if R.parte("tovaglia"):
    _rt = R.caso("tovaglia"); CAD = float(_rt.uniform(0.14, 0.30)); L_, P_t = P_["lungo"], P_["profondo"]; ZC = ZT + 0.0035
    passo_g = 0.008
    u = np.arange(-(L_ / 2 + CAD), L_ / 2 + CAD + 1e-9, passo_g); v = np.arange(-(P_t / 2 + CAD), P_t / 2 + CAD + 1e-9, passo_g)
    U, V = np.meshgrid(u, v, indexing="ij")
    ex = np.maximum(np.abs(U) - L_ / 2, 0); ey = np.maximum(np.abs(V) - P_t / 2, 0); e = np.hypot(ex, ey)
    X = np.clip(U, -L_ / 2, L_ / 2); Y = np.clip(V, -P_t / 2, P_t / 2)
    # pieghe: onde lungo il bordo, più ampie verso l'orlo; fasi e passi dal seme
    lam = float(_rt.uniform(0.07, 0.12)); fase = float(_rt.uniform(0, 6.28))
    s_ = np.where(ex >= ey, V, U); ampi = 0.012 * smooth(0.0, CAD, e) * (0.7 + 0.3 * np.sin(s_ * 2.3 + fase))
    onda = ampi * (1 + np.sin(s_ * 2 * np.pi / lam + fase))
    nx_ = np.where(e > 0, ex / np.maximum(e, 1e-9), 0) * np.sign(U); ny_ = np.where(e > 0, ey / np.maximum(e, 1e-9), 0) * np.sign(V)
    gonfia = 0.006 * smooth(0.0, 0.03, e)                                   # il tessuto si stacca appena dallo spigolo
    X = X + nx_ * (gonfia + onda); Y = Y + ny_ * (gonfia + onda)
    Z = ZC - e * 0.98
    nu, nv = U.shape; bm = bmesh.new()
    vs = [[bm.verts.new((float(X[i, j]), float(Y[i, j]), float(Z[i, j]))) for j in range(nv)] for i in range(nu)]
    for i in range(nu - 1):
        for j in range(nv - 1): bm.faces.new((vs[i][j], vs[i + 1][j], vs[i + 1][j + 1], vs[i][j + 1]))
    def ext_t(P, N, c):   # orlo cucito un poco più scuro
        return mescola(c, smooth(0.015, 0.0, np.abs(P[:, 2] - (ZC - CAD * 0.98))) * (P[:, 2] < ZC - 0.02), legno.TES["scuro"], 0.5)
    pezzo("tovaglia", bm, 0.004, 2, extra=ext_t, spigoli=0.0, smusso=0.0, materia="tessuto", foglio=0.0018)
    unisci("tovaglia", "piano_asse_*")
    difetto("tovaglia", f"tovaglia in {R.usate.get('tessuto', {}).get('titolo', 'tessuto')}, ricade di {CAD * 100:.0f} cm con pieghe", "parte della scheda del livello")
