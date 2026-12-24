# Forma della macrocategoria TAVOLO: struttura minima (piano in assi su un sostegno) e le parti che le schede aggiungono.
# La esegue l'anello «forma» della catena (codice/catena.py) con R, CTX, SEME_P. Il lato «davanti» è -Y (dove ci si siede).
# Forma del piano, sostegno, copertura, apparecchiatura e oggetti sopra vengono dalla scheda delle variabili dello studio
# (ricerca-reale/schede-variabili/tavolo.json, mappata in regole/tavolo.json «variabili»); misure in parte d'uso.
import bpy, bmesh, math, json, os
import numpy as np
from legno import *
import legno
from tavolo_forma import dimensioni, contorno, ritaglia_striscia, distanza, raggio_in

legno.DORATURA = R.parte("doratura")
GAMBE = (R.scheda("gambe") or "squadrate").replace("-", " "); INTARSI = R.parte("intarsi")
LATO_P = CTX.get("passaggio") or ("destra" if R.caso("lato").random() < 0.5 else "sinistra")
SXP = 1 if LATO_P == "destra" else -1          # visto da chi siede davanti (-Y): la sua destra è +X
FORMA, _L, _P = dimensioni(R)
SOST = R.scheda("sostegno") or "gambe_fisse"
COPERTURA = R.scheda("copertura") or ("tovaglia_intera_bianca" if R.parte("tovaglia") else "nessuna")
APP = R.scheda("apparecchiatura") or "vuota"
OGGETTI = R.insieme("oggetti_sopra")
if COPERTURA == "panno_o_tappeto_da_tavolo" and APP != "vuota": APP = "vuota"        # coerenza dello studio: panno solo a tavola vuota
if APP == "convito_imbandito" and COPERTURA not in ("tovaglia_intera_bianca", "tovaglia_doppia_con_sovratovaglia"):
    COPERTURA = "tovaglia_intera_bianca"                                             # coerenza: il convito vuole la tovaglia intera
_pa = R.scheda("piano_assi")
N_ASSI = {"piano_unico": 1, "2_assi": 2, "3_assi": 3}.get(_pa) or (int(R.caso("assi_46").integers(4, 7)) if _pa == "4_6_assi" else R.scelta("assi_piano"))
GIUNZ = R.scheda("giunzione_assi") or "accostate_con_traverse_sotto"
FINITURA = R.scheda("finitura") or "piallata"; DECORO = R.scheda("decoro") or "nessuno"
TRAVERSE = R.scheda("traverse") or "basse_a_H"; CASSETTI = {"uno": 1, "due": 2}.get(R.scheda("cassetti"), 0)
if DECORO == "intarsio": INTARSI = True
if DECORO == "doratura": legno.DORATURA = True
# finitura: cambia i colori del legno prima della superficie (dipinta: terra rossa, verde o azzurro di guado; oliata più scura)
if FINITURA == "dipinta":
    _tinta = [lin((0.55, 0.22, 0.12)), lin((0.25, 0.36, 0.22)), lin((0.28, 0.36, 0.50))][int(R.caso("tinta").integers(0, 3))]
    for _k, _f in (("base", 1.0), ("chiaro", 1.15), ("vena", 0.85)): COL[_k] = _tinta * _f
    COL["consumato"] = COL0["chiaro"].copy()                         # dove la vernice è consumata riaffiora il legno
elif FINITURA in ("oliata_o_cerata", "lucidata"):
    for _k in ("base", "vena", "chiaro"): COL[_k] = COL[_k] * (0.82 if FINITURA == "oliata_o_cerata" else 0.72)
elif FINITURA == "grezza":
    for _k in ("base", "chiaro"): COL[_k] = COL[_k] * 0.9 + lin((0.45, 0.42, 0.38)) * 0.1
M = {"alto": R.misura("alto"), "piano": {"lungo": _L, "profondo": _P, "spessore": R.misura("spessore"),
     "assi": N_ASSI, "fessura": 0.0025 if GIUNZ == "accostate_con_traverse_sotto" else 0.0008},
     "gamba": {"alto": 0, "basso": 0, "rientro": R.misura("rientro")}, "grembiale": {"alto": 0.09, "spessore": 0.024},
     "traversa": {"lato": 0.035, "z": 0.14}, "voxel": 0.003}
_g = R.misura("gamba"); M["gamba"]["alto"] = _g; M["gamba"]["basso"] = _g * 0.83
P_ = M["piano"]; ZT = M["alto"]; ZTB = ZT - P_["spessore"]; Gm = M["gamba"]; Gr = M["grembiale"]
POLY = contorno(FORMA, P_["lungo"], P_["profondo"])
XG = P_["lungo"] / 2 - Gm["rientro"]; YG = P_["profondo"] / 2 - Gm["rientro"]
T = M["traversa"]; TPI = None

# ---- gambe (squadrate, tornite, a sciabola), poste dove il sostegno le vuole
def gamba(nome, x, y, H, sx, sy, piede=(0.0, 0.0)):
    """Gamba dal pavimento (z 0) al sottopiano; piede = spostamento del piede rispetto alla cima (cavalletti, a X)."""
    a_, b_ = Gm["alto"], Gm["basso"]; fx, fy = piede
    if GAMBE == "tornite" and piede == (0.0, 0.0):
        r = a_ / 2; zb = H - Gr["alto"] - 0.015
        bm = tornio([(0, r * 0.6), (0.015, r * 0.78), (0.04, r * 0.62), (zb * 0.3, r * 0.6), (zb * 0.55, r * 0.85), (zb * 0.72, r * 0.68),
                     (zb * 0.8, r * 0.95), (zb * 0.85, r * 0.62), (zb * 0.94, r * 0.86), (zb, r * 0.72), (zb + 0.002, r * 1.12), (H, r * 1.12)], lati=12)
    elif GAMBE == "a sciabola" and piede == (0.0, 0.0):   # ginocchio verso l'esterno, in diagonale
        k_ = 0.03; ex, ey = sx * 0.7, sy * 0.7
        bm = tronco([(0, b_ * 1.1, b_ * 1.1, ex * 0.012, ey * 0.012), (0.05, b_ * 0.65, b_ * 0.65, -ex * 0.004, -ey * 0.004), (H * 0.35, b_ * 0.75, b_ * 0.75, 0, 0),
                     (H * 0.7, a_ * 0.95, a_ * 0.95, ex * k_, ey * k_), (H * 0.88, a_, a_, ex * k_ * 0.6, ey * k_ * 0.6), (H, a_, a_, 0, 0)])
    else:
        bm = tronco([(0, b_, b_, fx, fy), (H * 0.6, a_ * 0.98, a_ * 0.98, fx * 0.4, fy * 0.4), (H, a_, a_, 0, 0)])
    def loc(P, N, sx=sx, sy=sy, H=H): return flesso(P, 2, 2, 0.0016 * sx, 0.0012 * -sy, 0, 1, H)
    def ext(P, N, c): return mescola(c, smooth(0.04, 0.0, P[:, 2]), COL["sporco"], 0.6)
    def posa(P, x=x, y=y): P[:, 0] += x; P[:, 1] += y; return P
    pezzo(nome, bm, M["voxel"], 2, locale=loc, extra=ext, posa=posa, spigoli=0.0016, smusso=0.003)

# ---- travi (grembiali, traverse, piedi): sezione rettangolare fra due punti in pianta, a quota z
def trave(nome, a, b, z, sez_l, sez_h, consumo=None, spig=0.0012):
    L = math.dist(a, b); ang = math.atan2(b[1] - a[1], b[0] - a[0])
    bm = tronco([(0, sez_l, sez_h, 0, 0), (L, sez_l, sez_h, 0, 0)])
    def loc(P, N, L=L): return flesso(P, 2, 2, 0.0014, -0.0012, 0, 1, L)
    def ext(P, N, c, L=L, nome=nome):
        if DECORO == "intaglio_gotico" and nome.startswith("grembiale"):
            u_ = (P[:, 2] / 0.06) % 1 - 0.5; arco = np.abs(np.hypot(u_ * 0.06, (P[:, 1] + sez_h * 0.15)) - 0.022)
            c = mescola(c, smooth(0.004, 0.001, arco) * (P[:, 1] < sez_h * 0.3), COL["sporco"], 0.85)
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

def traversa_di_mezzo(a, b, z):
    global TPI
    if not R.scelta("traversa_mezzo"): return
    TPI = R.segno("traversa_piedi"); TPOS = float(R.caso("piedi").uniform(0.3, 0.7))
    trave("traversa_mezzo", a, b, z, T["lato"], T["lato"] * 1.2, consumo=TPOS if TPI else None)
    if TPI: difetto("traversa_mezzo", f"chiara e consumata sopra, al {TPOS:.0%} della lunghezza", "ci si appoggiano i piedi da seduti")

H = ZTB + 0.004; zg = ZTB - Gr["alto"] / 2
if SOST == "gambe_fisse":
    if FORMA in ("rettangolare", "quadrato"):
        PIEDI = [("gamba_davanti_sx", -XG, -YG, -1, -1), ("gamba_davanti_dx", XG, -YG, 1, -1), ("gamba_dietro_dx", XG, YG, 1, 1), ("gamba_dietro_sx", -XG, YG, -1, 1)]
    else:   # sul tondo, l'ovale, l'ottagono e la mezzaluna: quattro gambe in diagonale, rientrate dal bordo
        PIEDI = []
        for nome, gr_, sx, sy in (("gamba_davanti_sx", 225, -1, -1), ("gamba_davanti_dx", 315, 1, -1), ("gamba_dietro_dx", 45, 1, 1), ("gamba_dietro_sx", 135, -1, 1)):
            a = math.radians(gr_); r = raggio_in(POLY, a) - Gm["rientro"] * 1.4
            PIEDI.append((nome, r * math.cos(a), r * math.sin(a), sx, sy))
    for nome, x, y, sx, sy in PIEDI: gamba(nome, x, y, H, sx, sy)
    for (n1, x1, y1, *_), (n2, x2, y2, *_) in zip(PIEDI, PIEDI[1:] + PIEDI[:1]):          # grembiali fra gambe vicine
        lato = {("gamba_davanti_sx", "gamba_davanti_dx"): "davanti", ("gamba_davanti_dx", "gamba_dietro_dx"): "dx",
                ("gamba_dietro_dx", "gamba_dietro_sx"): "dietro", ("gamba_dietro_sx", "gamba_davanti_sx"): "sx"}[(n1, n2)]
        trave(f"grembiale_{lato}", (x1, y1), (x2, y2), zg, Gr["spessore"], Gr["alto"]); unisci(f"grembiale_{lato}", n1, n2)
    G = {p[0]: p for p in PIEDI}
    # traverse basse (variabile «traverse»): a H, fascia tutt'attorno, a croce, ripiano basso, nessuna
    if TRAVERSE in ("basse_a_H", "fascia_perimetrale"):
        for lato, a_, b_ in (("sx", "gamba_davanti_sx", "gamba_dietro_sx"), ("dx", "gamba_davanti_dx", "gamba_dietro_dx")):
            trave(f"traversa_{lato}", G[a_][1:3], G[b_][1:3], T["z"], T["lato"], T["lato"] * 1.2); unisci(f"traversa_{lato}", a_, b_)
    if TRAVERSE == "basse_a_H":
        ys = (G["gamba_davanti_sx"][2] + G["gamba_dietro_sx"][2]) / 2
        traversa_di_mezzo((G["gamba_davanti_sx"][1], ys), (G["gamba_davanti_dx"][1], ys), T["z"] + 0.01)
        if R.scelta("traversa_mezzo"): unisci("traversa_mezzo", "traversa_sx", "traversa_dx")
    elif TRAVERSE == "fascia_perimetrale":
        for lato, a_, b_ in (("davanti", "gamba_davanti_sx", "gamba_davanti_dx"), ("dietro", "gamba_dietro_sx", "gamba_dietro_dx")):
            trave(f"traversa_{lato}", G[a_][1:3], G[b_][1:3], T["z"] + 0.012, T["lato"], T["lato"] * 1.2); unisci(f"traversa_{lato}", a_, b_)
    elif TRAVERSE == "a_croce":
        for nome, a_, b_, dz in (("traversa_croce_a", "gamba_davanti_sx", "gamba_dietro_dx", 0.0), ("traversa_croce_b", "gamba_davanti_dx", "gamba_dietro_sx", 0.0)):
            trave(nome, G[a_][1:3], G[b_][1:3], T["z"] + dz, T["lato"], T["lato"] * 1.2); unisci(nome, a_, b_)
    elif TRAVERSE == "ripiano_basso":
        xs_ = [p[1] for p in PIEDI]; ys_ = [p[2] for p in PIEDI]; g2 = Gm["alto"] / 2
        bm = prisma([(min(xs_) - g2, min(ys_) - g2), (max(xs_) + g2, min(ys_) - g2), (max(xs_) + g2, max(ys_) + g2), (min(xs_) - g2, max(ys_) + g2)], T["z"], T["z"] + 0.022)
        pezzo("ripiano_basso", bm, M["voxel"], 0, spigoli=0.0016, smusso=0.003); unisci("ripiano_basso", "gamba_*")
    for p in PIEDI: unisci(p[0], "piano_asse_*")
    # cassetti (variabile «cassetti»): frontali sul grembiale davanti, con il pomolo
    if CASSETTI and FORMA in ("rettangolare", "quadrato"):
        x1_, y1_ = G["gamba_davanti_sx"][1:3]; x2_ = G["gamba_davanti_dx"][1]; larg = (x2_ - x1_ - Gm["alto"]) / CASSETTI
        for k in range(CASSETTI):
            cx_ = x1_ + Gm["alto"] / 2 + larg * (k + 0.5); w_ = larg * 0.8; h_ = Gr["alto"] * 0.7; yf = y1_ - Gr["spessore"] / 2 - 0.004
            bm = prisma([(cx_ - w_ / 2, yf - 0.006), (cx_ + w_ / 2, yf - 0.006), (cx_ + w_ / 2, yf + 0.002), (cx_ - w_ / 2, yf + 0.002)], zg - h_ / 2, zg + h_ / 2)
            pezzo(f"cassetto_{k + 1}", bm, 0.002, 0, spigoli=0.001, smusso=0.002); unisci(f"cassetto_{k + 1}", "grembiale_davanti")
            bm = tornio([(0, 0.008), (0.012, 0.01), (0.018, 0.0)], lati=10)
            def _pm(P, cx_=cx_, yf=yf):
                Q = P.copy(); Q[:, 1] = yf - 0.006 - P[:, 2]; Q[:, 2] = zg + P[:, 1]; Q[:, 0] = cx_ + P[:, 0]; return Q
            pezzo(f"pomolo_{k + 1}", bm, 0.0015, 2, posa=_pm, spigoli=0.0, smusso=0.0, materia="oggetto",
                  colore=lin((0.25, 0.25, 0.25)) if DECORO == "ferramenta_decorativa" else COL["base"] * 0.8)
            unisci(f"pomolo_{k + 1}", f"cassetto_{k + 1}")
elif SOST in ("cavalletti", "a_X"):
    # due cavalletti (gambe aperte a V nel senso della profondità) o due crociere a X, uniti da una trave lunga
    XC = P_["lungo"] / 2 - max(Gm["rientro"], 0.16 * P_["lungo"]); YT = min(YG, raggio_in(POLY, math.pi / 2) - 0.06) * 0.75
    YF = YT + 0.10 if SOST == "cavalletti" else YT
    for lato, x in (("sx", -XC), ("dx", XC)):
        if SOST == "cavalletti":
            gamba(f"cavalletto_{lato}_davanti", x, -YT * 0.45, H, -1, -1, piede=(0.0, -(YF - YT * 0.45)))
            gamba(f"cavalletto_{lato}_dietro", x, YT * 0.45, H, 1, 1, piede=(0.0, YF - YT * 0.45))
            trave(f"cavalletto_{lato}_testa", (x, -YT * 0.8), (x, YT * 0.8), ZTB - 0.03, 0.06, 0.05)
            trave(f"cavalletto_{lato}_piede", (x, -YF * 0.9), (x, YF * 0.9), 0.12, 0.035, 0.04)
        else:
            gamba(f"crociera_{lato}_a", x, -YT, H, -1, -1, piede=(0.0, 2 * YF)); gamba(f"crociera_{lato}_b", x, YT, H, 1, 1, piede=(0.0, -2 * YF))
            trave(f"crociera_{lato}_testa", (x, -YT * 1.05), (x, YT * 1.05), ZTB - 0.03, 0.06, 0.05)
        pre = "cavalletto" if SOST == "cavalletti" else "crociera"
        unisci(f"{pre}_{lato}_testa", f"{pre}_{lato}_*")
    zc = 0.12 if SOST == "cavalletti" else H * 0.5          # sui piedi dei cavalletti, o nell'incrocio delle X
    trave("trave_lunga", (-XC, 0), (XC, 0), zc, 0.04, 0.06); unisci("trave_lunga", "cavalletto_*" if SOST == "cavalletti" else "crociera_*")
else:   # piede_centrale: colonna tornita, crociera di piedi in basso e di sostegni in alto
    rC = 0.045 + 0.02 * float(R.caso("colonna").random()); zb = 0.07
    prof = [(0, rC * 1.3), (0.03, rC * 1.1), (0.06, rC * 0.9), (H * 0.25, rC * 0.85), (H * 0.4, rC * 1.15), (H * 0.5, rC * 0.8),
            (H * 0.75, rC * 0.75), (H * 0.85, rC * 1.0), (H - 0.06, rC * 0.8), (H - 0.06 + 0.001, rC * 1.2), (H - zb, rC * 1.2)]
    bm = tornio([(z + zb, r) for z, r in prof if z + zb <= H - 0.035] + [(H - 0.035, rC)], lati=16)
    def _pc(P): return P
    pezzo("colonna", bm, M["voxel"], 2, posa=_pc, spigoli=0.0012, smusso=0.002)
    lp = min(P_["lungo"], P_["profondo"]) * 0.42
    for nome, (dx, dy) in (("piede_x", (1, 0)), ("piede_y", (0, 1))):
        trave(nome, (-dx * lp, -dy * lp), (dx * lp, dy * lp), zb / 2 + 0.005, 0.06, zb); unisci(nome, "colonna")
    ls = min(P_["lungo"], P_["profondo"]) * 0.34
    for nome, (dx, dy) in (("mensola_x", (1, 0)), ("mensola_y", (0, 1))):
        trave(nome, (-dx * ls, -dy * ls), (dx * ls, dy * ls), ZTB - 0.0175, 0.05, 0.035); unisci(nome, "colonna", "piano_asse_*")
    unisci("colonna", "piede_x")

# ---- piano: assi per il lungo; segni d'uso tutti da regole
nA = P_["assi"]; y0 = -P_["profondo"] / 2
_w = R.caso("assi_piano").uniform(0.85, 1.15, nA); bordi = np.r_[0, np.cumsum(_w) / _w.sum()] * P_["profondo"]
SPA = R.segno("spigolo_avambracci"); AMM = R.segno("angolo_ammaccato") if FORMA in ("rettangolare", "quadrato") else None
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
    _str = ritaglia_striscia(POLY, ya, yb)
    if len(_str) < 3: continue
    bm = prisma(_str, ZTB, ZT + alzo)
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



# ---- copertura (variabile «copertura» della scheda delle variabili): un foglio di tessuto sul piano che ricade dai bordi
# con pieghe; tovaglia intera, doppia, mezza tovaglia (runner), striscia sul bordo, a righe o quadri, panno, sporca o strappata.
ZC = ZT + 0.0035
def drappo(nome, cad, u_campo=None, v_campo=None, alza=0.0, fuori_extra=0.0, colori=None, strappo=False, seme_d=0):
    rr = np.random.default_rng([SEME_P, 41, seme_d]); passo_g = 0.008
    x0 = min(p[0] for p in POLY) - cad; x1 = max(p[0] for p in POLY) + cad
    y0_ = min(p[1] for p in POLY) - cad; y1_ = max(p[1] for p in POLY) + cad
    if u_campo: x0, x1 = max(x0, u_campo[0]), min(x1, u_campo[1])
    if v_campo: y0_, y1_ = max(y0_, v_campo[0]), min(y1_, v_campo[1])
    U, V = np.meshgrid(np.arange(x0, x1 + 1e-9, passo_g), np.arange(y0_, y1_ + 1e-9, passo_g), indexing="ij")
    e, cx, cy, _nx, _ny, s_ = distanza(POLY, U, V)
    tieni = e <= cad
    with np.errstate(invalid="ignore", divide="ignore"):
        nx_ = np.where(e > 0, (U - cx) / np.maximum(e, 1e-9), 0); ny_ = np.where(e > 0, (V - cy) / np.maximum(e, 1e-9), 0)
    lam = float(rr.uniform(0.07, 0.12)); fase = float(rr.uniform(0, 6.28))
    ampi = 0.012 * smooth(0.0, max(cad, 0.02), e) * (0.7 + 0.3 * np.sin(s_ * 2.3 + fase))
    onda = ampi * (1 + np.sin(s_ * 2 * np.pi / lam + fase)); gonfia = 0.006 * smooth(0.0, 0.03, e) + fuori_extra * smooth(0, 0.01, e)
    X = np.where(e > 0, cx + nx_ * (gonfia + onda), U); Y = np.where(e > 0, cy + ny_ * (gonfia + onda), V)
    Z = ZC + alza - e * 0.98
    if strappo:      # un lembo strappato: un pezzo del bordo che manca, con orlo irregolare
        sc = float(rr.uniform(0, s_.max())); larg = float(rr.uniform(0.08, 0.16))
        tieni &= ~((np.abs(s_ - sc) < larg) & (e > cad * (0.35 + 0.3 * np.sin(s_ * 90))))
    nu, nv = U.shape; bm = bmesh.new(); vs = {}
    def vert(i, j):
        if (i, j) not in vs: vs[(i, j)] = bm.verts.new((float(X[i, j]), float(Y[i, j]), float(Z[i, j])))
        return vs[(i, j)]
    for i in range(nu - 1):
        for j in range(nv - 1):
            if tieni[i, j] and tieni[i + 1, j] and tieni[i + 1, j + 1] and tieni[i, j + 1]:
                bm.faces.new((vert(i, j), vert(i + 1, j), vert(i + 1, j + 1), vert(i, j + 1)))
    zo = ZC + alza - cad * 0.98
    def ext_t(P, N, c):
        c = mescola(c, smooth(0.015, 0.0, np.abs(P[:, 2] - zo)) * (P[:, 2] < ZC - 0.02), legno.TES["scuro"], 0.5)   # orlo cucito
        return colori(P, N, c) if colori else c
    pezzo(nome, bm, 0.004, 2, extra=ext_t, spigoli=0.0, smusso=0.0, materia="tessuto", foglio=0.0018)
    if not alza: unisci(nome, "piano_asse_*")

_rc = R.caso("copertura"); COPRE = lambda x, y: COPERTURA != "nessuna"        # dove il tessuto copre il piano
if COPERTURA != "nessuna":
    tit = R.usate.get("tessuto", {}).get("titolo", "tessuto")
    if COPERTURA == "tela_grezza":
        cad = float(_rc.uniform(0.03, 0.09)); GREZ = np.array([0.34, 0.27, 0.17])
        drappo("tovaglia", cad, colori=lambda P, N, c: mescola(c, np.ones(len(P)), GREZ, 0.92))
        difetto("tovaglia", f"tela grezza appena più larga del piano (ricade {cad * 100:.0f} cm)", "copertura povera, dalla scheda delle variabili")
    elif COPERTURA in ("tovaglia_intera_bianca", "tovaglia_sporca_o_strappata", "tovaglia_rigata_o_a_quadri"):
        cad = float(_rc.uniform(0.14, 0.30)); col = None
        if COPERTURA == "tovaglia_rigata_o_a_quadri":
            band = [(0.30, 0.03, 0.03), (0.04, 0.07, 0.25), (0.06, 0.14, 0.05)][int(_rc.integers(0, 3))]; quadri = _rc.random() < 0.5; ps = float(_rc.uniform(0.05, 0.09))
            def col(P, N, c, band=band, quadri=quadri, ps=ps):
                fx = smooth(0.25, 0.32, np.abs(((P[:, 0] / ps) % 1) - 0.5)); fy = smooth(0.25, 0.32, np.abs(((P[:, 1] / ps) % 1) - 0.5))
                return mescola(c, np.maximum(fx, fy) if quadri else fx, band, 0.85)
        elif COPERTURA == "tovaglia_sporca_o_strappata":
            macchie = [(float(_rc.uniform(-P_["lungo"] / 2, P_["lungo"] / 2)), float(_rc.uniform(-P_["profondo"] / 2, P_["profondo"] / 2)), float(_rc.uniform(0.03, 0.09))) for _ in range(int(_rc.integers(3, 8)))]
            def col(P, N, c, macchie=macchie):
                for (mx, my, mr) in macchie:
                    d = np.hypot(P[:, 0] - mx, P[:, 1] - my); c = mescola(c, smooth(mr, mr * 0.5, d) * (P[:, 2] > ZC - 0.01), (0.30, 0.22, 0.12), 0.55)
                return mescola(c, np.ones(len(P)), (0.55, 0.50, 0.40), 0.35)                   # ingrigita
        drappo("tovaglia", cad, colori=col, strappo=(COPERTURA == "tovaglia_sporca_o_strappata"))
        difetto("tovaglia", f"{COPERTURA.replace('_', ' ')} in {tit}, ricade di {cad * 100:.0f} cm con pieghe", "copertura dalla scheda delle variabili")
    elif COPERTURA == "tovaglia_doppia_con_sovratovaglia":
        cad = float(_rc.uniform(0.25, 0.35)); drappo("tovaglia", cad)
        bordo = (0.42, 0.06, 0.05)
        drappo("sovratovaglia", cad * 0.35, alza=0.0025, fuori_extra=0.004, seme_d=1,
               colori=lambda P, N, c: mescola(c, smooth(0.03, 0.0, np.abs(P[:, 2] - (ZC + 0.0025 - cad * 0.35 * 0.98) - 0.02)), bordo, 0.8))
        unisci("sovratovaglia", "tovaglia")
        difetto("tovaglia", "tovaglia lunga e sovratovaglia corta con l'orlo ricamato", "convito di rango: due tovaglie")
    elif COPERTURA == "mezza_tovaglia_runner":
        w = float(_rc.uniform(0.28, 0.45)) * P_["profondo"]; cad = float(_rc.uniform(0.12, 0.25))
        drappo("tovaglia", cad, v_campo=(-w / 2, w / 2)); COPRE = lambda x, y, w=w: abs(y) < w / 2 - 0.01; difetto("tovaglia", f"striscia di tessuto larga {w * 100:.0f} cm per il lungo, ricade alle teste", "mezza tovaglia (runner)")
    elif COPERTURA == "striscia_sul_bordo":
        cad = float(_rc.uniform(0.10, 0.2)); w = float(_rc.uniform(0.18, 0.28))
        drappo("tovaglia", cad, v_campo=(-P_["profondo"] / 2 - cad, -P_["profondo"] / 2 + w)); COPRE = lambda x, y, w=w: y < -P_["profondo"] / 2 + w - 0.01
        difetto("tovaglia", "striscia di tessuto solo sul bordo dove si siede", "ci si pulisce le mani (uso medievale della tovaglia stretta)")
    elif COPERTURA == "panno_o_tappeto_da_tavolo":
        cad = float(_rc.uniform(0.22, 0.38)); fondo = [(0.26, 0.03, 0.03), (0.05, 0.13, 0.06), (0.10, 0.05, 0.16)][int(_rc.integers(0, 3))]
        def col(P, N, c, fondo=fondo):
            c = mescola(c, np.ones(len(P)), fondo, 0.85)
            orlo = smooth(0.06, 0.03, P[:, 2] - (ZC - cad * 0.98)) * (P[:, 2] < ZC - 0.02)
            mot = (np.sin(P[:, 0] * 60) * np.sin(P[:, 1] * 60) > 0.5) * (P[:, 2] > ZC - 0.01)
            return mescola(mescola(c, orlo, (0.55, 0.38, 0.08), 0.9), mot, (0.50, 0.36, 0.10), 0.5)
        drappo("tovaglia", cad, colori=col); difetto("tovaglia", "panno pesante da tavolo con l'orlo a motivo", "tavolo di rappresentanza, vuoto")

# ---- apparecchiatura e oggetti sopra (variabili «apparecchiatura» e «oggetti_sopra»): oggetti semplici, colore pieno
def z_sopra(x, y):
    """Quota d'appoggio di un oggetto: sul tessuto dove copre, sul legno altrove (mezza tovaglia, striscia)."""
    if not COPRE(x, y): return ZT
    return ZC + 0.0018 + (0.0025 if COPERTURA == "tovaglia_doppia_con_sovratovaglia" else 0)
def appoggio(x, y):
    if not COPRE(x, y): return "piano_asse_*"
    return "sovratovaglia" if COPERTURA == "tovaglia_doppia_con_sovratovaglia" else "tovaglia"
APPOGGI = {}
_ro = R.caso("oggetti"); LUS = R.lusso if R.lusso is not None else 0.4
PEL = (0.40, 0.40, 0.38); COTTO = (0.42, 0.16, 0.07); SMALTO = (0.55, 0.50, 0.38); CERA = (0.80, 0.72, 0.52)
LEGNO_O = (0.30, 0.17, 0.07); PANE = (0.48, 0.27, 0.09); VIMINI = (0.45, 0.32, 0.14); OTTONE = (0.55, 0.40, 0.12)
POSTI_OCC = []
def libero(r_):
    """Un punto sul piano lontano dal bordo e dagli altri oggetti."""
    for _ in range(60):
        x = float(_ro.uniform(-P_["lungo"] / 2, P_["lungo"] / 2)); y = float(_ro.uniform(-P_["profondo"] / 2, P_["profondo"] / 2))
        e, *_ = distanza(POLY, np.array([x]), np.array([y]))
        if e[0] > 0 or raggio_in(POLY, math.atan2(y, x)) - math.hypot(x, y) < r_ + 0.06: continue
        if all(math.hypot(x - a, y - b) > r_ + rb + 0.02 for a, b, rb in POSTI_OCC):
            POSTI_OCC.append((x, y, r_)); return x, y
    return None
N_OGG = [0]
def oggetto(tipo, profilo, colore, x, y, lati=16, extra=None, inclina=0.0):
    N_OGG[0] += 1; nome = f"oggetto_{N_OGG[0]:02d}_{tipo}"; ZO = z_sopra(x, y); APPOGGI[nome] = appoggio(x, y)
    bm = tornio(profilo, lati=lati)
    def posa(P, x=x, y=y, ZO=ZO):
        if inclina:   # boccale rovesciato: coricato sul fianco
            c, s_ = math.cos(inclina), math.sin(inclina); z = P[:, 2].copy(); yy = P[:, 1].copy()
            P[:, 1] = yy * c - z * s_; P[:, 2] = yy * s_ + z * c; P[:, 2] -= P[:, 2].min()
        P[:, 0] += x; P[:, 1] += y; P[:, 2] += ZO; return P
    pezzo(nome, bm, 0.002, 2, posa=posa, spigoli=0.0, smusso=0.0, materia="oggetto", colore=colore, extra=extra)
    return nome

def candela(x, y):
    base = OTTONE if LUS > 0.5 else (PEL if LUS > 0.3 else COTTO)
    oggetto("candeliere", [(0, 0.055), (0.012, 0.05), (0.02, 0.018), (0.09, 0.014), (0.1, 0.03), (0.11, 0.03)], base, x, y)
    hc = float(_ro.uniform(0.06, 0.16))
    oggetto("candela", [(0.11, 0.012), (0.11 + hc, 0.011), (0.11 + hc + 0.004, 0.004)], CERA, x, y, lati=12)
def brocca(x, y):
    h = float(_ro.uniform(0.2, 0.28)); col = COTTO if LUS < 0.45 else SMALTO
    oggetto("brocca", [(0, 0.05), (0.01, 0.065), (h * 0.45, 0.085), (h * 0.75, 0.05), (h * 0.9, 0.04), (h, 0.05)], col, x, y, lati=20)
def boccale(x, y, rov=False):
    col = PEL if LUS > 0.45 else (LEGNO_O if _ro.random() < 0.5 else COTTO); h = float(_ro.uniform(0.08, 0.12))
    if LUS > 0.65:   # coppa su stelo
        oggetto("coppa", [(0, 0.035), (0.01, 0.01), (0.07, 0.01), (0.075, 0.03), (0.12, 0.045)], PEL if LUS < 0.8 else OTTONE, x, y)
    else: oggetto("boccale", [(0, 0.038), (h, 0.042), (h + 0.001, 0.036)], col, x, y, inclina=(math.pi / 2 if rov else 0.0))
def scodella(x, y):
    col = LEGNO_O if LUS < 0.55 else (PEL if LUS < 0.75 else SMALTO)
    oggetto("scodella", [(0, 0.04), (0.02, 0.07), (0.05, 0.085), (0.052, 0.07)], col, x, y, lati=20)
def piatto(x, y, dip=False):
    ex = None
    if dip:
        band = (0.10, 0.18, 0.35) if _ro.random() < 0.5 else (0.35, 0.12, 0.04)
        def ex(P, N, c, x=x, y=y, band=band): d = np.hypot(P[:, 0], P[:, 1]); return mescola(c, smooth(0.008, 0, np.abs(d - 0.075)), band, 0.9)
    oggetto("piatto", [(0, 0.08), (0.008, 0.1), (0.016, 0.115), (0.018, 0.1)], SMALTO if dip else PEL, x, y, lati=24, extra=ex)
def tagliere(x, y):
    bm = prisma([(-0.15, -0.1), (0.15, -0.1), (0.15, 0.1), (-0.15, 0.1)], 0, 0.02); N_OGG[0] += 1; ZO = z_sopra(x, y)
    APPOGGI[f"oggetto_{N_OGG[0]:02d}_tagliere"] = appoggio(x, y)
    def posa(P, x=x, y=y, ZO=ZO): P[:, 0] += x; P[:, 1] += y; P[:, 2] += ZO; return P
    pezzo(f"oggetto_{N_OGG[0]:02d}_tagliere", bm, M["voxel"], 0, posa=posa, spigoli=0.001, smusso=0.003)
    oggetto("pane", [(0.02, 0.07), (0.04, 0.075), (0.07, 0.05), (0.085, 0.0)], PANE, x - 0.03, y, lati=14)
def cesto(x, y):
    oggetto("cesto", [(0, 0.1), (0.07, 0.13), (0.075, 0.12)], VIMINI, x, y, lati=18,
            extra=lambda P, N, c: mescola(c, (np.sin(P[:, 2] * 400) > 0.3).astype(float), (0.30, 0.20, 0.08), 0.6))
    for k in range(int(_ro.integers(2, 4))):
        oggetto("pane", [(0.06, 0.05), (0.08, 0.055), (0.1, 0.035), (0.11, 0.0)], PANE, x + 0.04 * math.cos(k * 2.1), y + 0.04 * math.sin(k * 2.1), lati=12)
def coltello(x, y):
    a = float(_ro.uniform(0, math.pi)); c, s_ = math.cos(a), math.sin(a); N_OGG[0] += 1; ZO = z_sopra(x, y)
    APPOGGI[f"oggetto_{N_OGG[0]:02d}_coltello_lama"] = appoggio(x, y)
    lama = [(-0.11, -0.009), (0.0, -0.009), (0.0, 0.009), (-0.11, 0.004)]
    bm = prisma([(px * c - py * s_ + x, px * s_ + py * c + y) for px, py in lama], ZO, ZO + 0.003)
    pezzo(f"oggetto_{N_OGG[0]:02d}_coltello_lama", bm, 0.0015, 0, spigoli=0.0, smusso=0.0, materia="oggetto", colore=(0.55, 0.55, 0.55))
    man = [(0.0, -0.008), (0.09, -0.008), (0.09, 0.008), (0.0, 0.008)]; N_OGG[0] += 1
    bm = prisma([(px * c - py * s_ + x, px * s_ + py * c + y) for px, py in man], ZO, ZO + 0.012)
    pezzo(f"oggetto_{N_OGG[0]:02d}_coltello_manico", bm, 0.002, 0, spigoli=0.0, smusso=0.0, materia="oggetto", colore=LEGNO_O)
def saliera(x, y): oggetto("saliera", [(0, 0.025), (0.02, 0.022), (0.035, 0.03), (0.04, 0.028)], PEL if LUS > 0.4 else LEGNO_O, x, y)
def fruttiera(x, y):
    oggetto("fruttiera", [(0, 0.05), (0.03, 0.02), (0.05, 0.1), (0.07, 0.13), (0.072, 0.11)], SMALTO if LUS > 0.5 else LEGNO_O, x, y, lati=20)
    for k in range(int(_ro.integers(3, 6))):
        col = [(0.45, 0.06, 0.03), (0.40, 0.35, 0.05), (0.25, 0.30, 0.05)][k % 3]; a = k * 1.3; rr_ = 0.04 if k else 0.0
        prof = [(0.07 + 0.035 * (1 - math.cos(t)) / 2 * 2, 0.035 * math.sin(t)) for t in np.linspace(0, math.pi, 7)]
        oggetto("frutto", prof, col, x + rr_ * math.cos(a), y + rr_ * math.sin(a), lati=10)

FAI = {"candela_o_candeliere": (candela, 0.06), "brocca": (brocca, 0.09), "boccali_coppe": (boccale, 0.045), "scodelle_legno": (scodella, 0.09),
       "stoviglie_peltro": (piatto, 0.12), "ceramica_dipinta": (lambda x, y: piatto(x, y, True), 0.12), "taglieri_o_fette_di_pane": (tagliere, 0.18),
       "cesto_del_pane": (cesto, 0.14), "coltello": (coltello, 0.11), "saliera": (saliera, 0.035), "fruttiera": (fruttiera, 0.13)}
QUANTI = {"vuota": (0, 1), "lavoro_in_corso": (1, 3), "pasto_quotidiano": (3, 6), "convito_imbandito": (7, 12), "avanzi_e_disordine": (4, 8), "abbandonata": (1, 3)}
messi = []
if APP != "vuota" or OGGETTI:
    lo, hi = QUANTI.get(APP, (1, 3)); n_o = int(_ro.integers(lo, hi + 1))
    scelti = [o for o in OGGETTI if o in FAI] or ["brocca", "boccali_coppe"]
    if APP == "vuota": scelti = [o for o in scelti if o in ("candela_o_candeliere", "fruttiera", "brocca")][:1]; n_o = len(scelti)
    if APP in ("pasto_quotidiano", "convito_imbandito"):        # sul pasto ogni posto ha il suo boccale e la sua scodella o piatto
        for extra_o in ("boccali_coppe", "scodelle_legno" if LUS < 0.55 else "stoviglie_peltro"):
            if extra_o not in scelti: scelti.append(extra_o)
    for k in range(n_o):
        t = scelti[k % len(scelti)]; fn, r_ = FAI[t]; p = libero(r_)
        if p is None: continue
        if t == "boccali_coppe" and APP == "avanzi_e_disordine" and _ro.random() < 0.4: boccale(*p, rov=True)
        else: fn(*p)
        messi.append(t)
    if messi: difetto("sopra", f"{APP.replace('_', ' ')}: " + ", ".join(sorted(set(m.replace('_', ' ') for m in messi))), "oggetti sopra dalla scheda delle variabili")
for o in [x.name for x in pezzi if x.name.startswith("oggetto_")]:
    if any(k in o for k in ("_candela", "_frutto", "_pane", "_coltello_manico")): unisci(o, "oggetto_*")   # sopra un altro oggetto
    else: unisci(o, APPOGGI.get(o, "piano_asse_*"))
difetto("tavolo", f"piano {FORMA.replace('_', ' ')} {P_['lungo']:.2f}×{P_['profondo']:.2f} m su {SOST.replace('_', ' ')}", "forma e sostegno dalla scheda delle variabili")

# ---- decoro (variabile «decoro» dello studio): ferramenta, stemma, intaglio gotico; intarsio e doratura passano dai colori
FERRO = lin((0.10, 0.10, 0.10))
if DECORO == "ferramenta_decorativa":
    for k, (sx_, sy_) in enumerate(((-1, -1), (1, -1))):
        x_ = sx_ * (raggio_in(POLY, 0.0) - 0.09)
        lo_, hi_ = -raggio_in(POLY, -math.pi / 2) - 0.01, 0.0           # bordo davanti del piano a quella x (bisezione)
        for _ in range(30):
            mid = (lo_ + hi_) / 2; e_, *_r = distanza(POLY, np.array([x_]), np.array([mid]))
            lo_, hi_ = (mid, hi_) if e_[0] > 0 else (lo_, mid)
        y_ = hi_ - 0.0015
        bm = prisma([(x_ - 0.05, y_ - 0.002), (x_ + 0.05, y_ - 0.002), (x_ + 0.05, y_ + 0.001), (x_ - 0.05, y_ + 0.001)], ZTB + 0.003, ZT - 0.003)
        pezzo(f"ferro_{k + 1}", bm, 0.0015, 0, spigoli=0.0, smusso=0.0, materia="oggetto", colore=FERRO); unisci(f"ferro_{k + 1}", "piano_asse_*")
    difetto("decoro", "piastre di ferro sul bordo davanti del piano", "ferramenta decorativa (scheda delle variabili)")
elif DECORO == "stemma" and SOST == "gambe_fisse":
    yf = min(p[2] for p in PIEDI) - Gr["spessore"] / 2 - 0.006
    pts = [(-0.035, 0.03), (0.035, 0.03), (0.035, -0.005), (0.0, -0.035), (-0.035, -0.005)]
    bm = prisma([(x, 0) for x, _ in pts], 0, 0.004); bm.free()
    bm = bmesh.new(); vs = [bm.verts.new((x, yf, zg + z)) for x, z in pts]; vs2 = [bm.verts.new((x, yf - 0.005, zg + z)) for x, z in pts]
    bm.faces.new(vs[::-1]); bm.faces.new(vs2)
    for i in range(5): bm.faces.new((vs[i], vs[(i + 1) % 5], vs2[(i + 1) % 5], vs2[i]))
    st_col = [lin((0.45, 0.05, 0.04)), lin((0.05, 0.10, 0.40))][int(R.caso("stemma").integers(0, 2))]
    pezzo("stemma", bm, 0.0015, 0, spigoli=0.0, smusso=0.0, materia="oggetto", colore=st_col,
          extra=lambda P, N, c: mescola(c, (np.abs(P[:, 0]) < 0.008).astype(float), lin((0.8, 0.62, 0.2)), 0.9))
    unisci("stemma", "grembiale_davanti"); difetto("decoro", "stemma dipinto al centro del grembiale davanti", "stemma (scheda delle variabili)")
elif DECORO == "intaglio_gotico":
    difetto("decoro", "intaglio gotico reso solo come archetti scuri sul grembiale (approssimato)", "intaglio gotico (scheda delle variabili)")
if FINITURA != "piallata": difetto("finitura", FINITURA.replace("_", " "), "finitura (scheda delle variabili)")

# variabili scelte ma che questa forma non applica (traverse e cassetti vivono solo sulle quattro gambe)
_var = R.registro.get("variabili", {})
if SOST != "gambe_fisse":
    for g in ("traverse", "cassetti"):
        if g in _var and _var[g]["valore"] not in ("nessuna", "nessuno"): _var[g]["stato"] = f"non si applica al sostegno «{SOST}»"
elif CASSETTI and FORMA not in ("rettangolare", "quadrato") and "cassetti" in _var: _var["cassetti"]["stato"] = f"non si applica al piano «{FORMA}»"
if DECORO == "stemma" and SOST != "gambe_fisse" and "decoro" in _var: _var["decoro"]["stato"] = "non si applica: lo stemma va sul grembiale delle quattro gambe"
