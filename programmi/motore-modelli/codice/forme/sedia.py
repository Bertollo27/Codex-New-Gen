# Forma della macrocategoria SEDIA: solo la struttura minima (gambe, sedile, schienale) e le parti che le schede aggiungono.
# Non si lancia da solo: la esegue l'anello «forma» della catena (codice/catena.py), che le passa
#   R (regole già risolte dalle schede), CTX (contesto), SEME_P. Le altre fasi (usura, superficie, montaggio) le fanno gli anelli dopo.
# Lati: «destra/sinistra» sono sempre quelli della SEDIA (di chi ci siede), non di chi guarda. La sedia guarda verso -Y: la sua sinistra è +X.
# Simmetria: la sedia è simmetrica di forma (sedie vere O1223); l'asimmetria arriva dalla fattura e dall'usura, con un motivo (DIFETTI).
import bpy, bmesh, math, json, os
import numpy as np
from legno import *
import legno

nome_ = lambda g: (R.scheda(g) or "").replace("-", " ")
# lato verso il passaggio (lati della SEDIA): dal contesto della stanza, altrimenti a caso
LATO_P = CTX.get("passaggio") or ("sinistra" if R.caso("lato").random() < 0.5 else "destra")
SCHIENALE_SI = R.parte("schienale")         # sgabello e panca non lo hanno (scheda del tipo)
legno.DORATURA = R.parte("doratura")
# senza schienale l'altezza è quella del sedile: dal tipo («alta» degli studi) se la dà, altrimenti sedile_z
_alta_dal_tipo = "tipo" in str(R.dati["misure"].get("alta", {}).get("da_schede", ""))
H_ = R.misura("alta") if (SCHIENALE_SI or _alta_dal_tipo) else R.misura("sedile_z"); W_ = R.misura("W_su_H") * H_; D_ = R.misura("D_su_H") * H_
inc_su = R.misura("inclina_su"); gl = R.misura("gamba_lato"); ZS_ = R.misura("sedile_z")
# ingombro = sedile + montanti e cavicchi che sporgono: tarato perché W/H e D/H misurati sul modello finito cadano sul valore della regola
ld = W_ - 0.001; prof = max(0.36, D_ - inc_su - 0.012)
for _k in ("largo_sedile", "lunga"):                                            # sgabello, panca: misure del sedile dirette
    if _k in R.dati["misure"] and R.dati["misure"][_k].get("campo"): ld = R.misura(_k)
for _k in ("profondo_sedile", "profonda"):
    if _k in R.dati["misure"] and R.dati["misure"][_k].get("campo"): prof = R.misura(_k)
if not SCHIENALE_SI: ZS_ = H_ if _alta_dal_tipo else ZS_
if not SCHIENALE_SI: inc_su = 0.0
nA_ = R.scelta("assi_sedile"); SCHIENALE = nome_("schienale"); nS_ = R.scelta("stecche")
# Imbottitura tutta o niente (Nico 24/12: «o una cosa è imbottita o non lo è, non lo è a pezzi»): schienale imbottito
# (dalla parte o dalla scheda dello schienale) vuol dire anche sedile imbottito, e viceversa. Il cuscino appoggiato è un accessorio.
IMBOTTITA = R.parte("imbottitura") or SCHIENALE == "imbottito"
# ---- variabili della scheda dello studio (ricerca-reale/schede-variabili/seduta.json): sedile, stoffe, finitura, decoro
import finiture
SEDILE = R.scheda("sedile") or "assi_accostate"; STOFFE = R.scheda("stoffe") or "nessuna"
FINITURA = R.scheda("finitura") or "piallata"; DECORO = R.scheda("decoro") or "nessuno"
NOTE_VAR = {}                                   # stati delle variabili che questa forma non applica (scritti nel registro a fine forma)
if STOFFE == "imbottitura_fissa_con_chiodi": IMBOTTITA = True      # tutta o niente (Nico 24/12): sedile e schienale insieme
if STOFFE == "drappo_steso_bancale": NOTE_VAR["stoffe"] = "non si applica a una seduta singola: il bancale si stende su panche e cassapanche"
FRANGE = STOFFE == "velluto_con_frange"
if SEDILE == "coperchio_di_cassa": NOTE_VAR["sedile"] = "non si applica: il coperchio fa da sedile solo nelle sedute a cassa"
if SEDILE == "asse_unica": nA_ = 1
PAD = SEDILE in ("paglia_o_giunco", "cuoio_teso") and not IMBOTTITA     # sedile intrecciato o teso al posto delle assi
if SEDILE in ("paglia_o_giunco", "cuoio_teso") and IMBOTTITA: NOTE_VAR["sedile"] = "coperto dall'imbottitura"
_FIN = finiture.applica_finitura(FINITURA, legno, R.caso("tinta"))
if IMBOTTITA and SCHIENALE_SI: SCHIENALE = "imbottito"                      # lo schienale imbottito sostituisce stecche e tavole
CUSCINO = R.parte("cuscino") or IMBOTTITA or STOFFE in ("cuscino_sciolto", "velluto_con_frange")
TC = (0.05 + 0.04 * (R.lusso if R.lusso is not None else 0.7)) if CUSCINO else 0.0   # spessore del cuscino o del sedile imbottito (misura d'uso)
INTAGLIO = R.scelta("intaglio")
GAMBE = nome_("gambe"); CRESTA = nome_("cresta"); TRAVERSE = nome_("traverse").replace("ad H", "ad H")
INC_GIU = R.misura("inclina_giu")          # la scheda delle gambe a sciabola la moltiplica
tah = R.misura("traverso_alto_h")
M = {
    "alta": H_,
    "sedile": {"z_sopra": ZS_, "spessore": 0.026, "largo_davanti": ld, "largo_dietro": ld * R.misura("rastremazione_sedile"),
               "profondo": prof, "assi": nA_, "fessura": 0.003, "sporge": 0.018},
    "gamba_davanti": {"lato_alto": gl, "lato_basso": gl * 0.83},
    "gamba_dietro": {"lato_x": gl, "lato_y": gl * 1.15, "inclina_su": inc_su, "inclina_giu": INC_GIU},
    "grembiale": {"alto": 0.065, "spessore": 0.020},
    "traversa": {"lato": 0.022, "z_lati": 0.145, "z_davanti": 0.215, "z_dietro": 0.165},
    "schienale": {"traverso_alto": [tah, 0.024], "traverso_basso": [0.045, 0.022], "z_basso": ZS_ + 0.17, "curva": R.misura("curva_schienale"),
                  "stecche": nS_, "stecca": [0.048, 0.014]},
    "voxel": {"grande": 0.0028, "piccolo": 0.0014},
}
SX_P = 1 if LATO_P == "sinistra" else -1      # la sinistra della sedia è +X
S = M["sedile"]; ZS = S["z_sopra"]; ZSB = ZS - S["spessore"]

INTARSI = R.parte("intarsi") or DECORO == "intarsio"
if DECORO == "tornitura" and GAMBE != "tornite": GAMBE = "tornite"; difetto("gambe", "gambe tornite", "decoro «tornitura» della scheda: vince sulla scheda delle gambe")
if DECORO in ("intaglio_a_pergamena", "traforo_gotico"):
    NOTE_VAR["decoro"] = "non si applica alla sedia a stecche: pergamena e traforo vanno sui pannelli (sedute a cassa, sedia d'onore)"
def intarsio(c, fr, u, v, L, H):
    """Filetto di legno chiaro a riquadro dentro la faccia (u lungo, v alto) + losanga al centro: intarsio a filo, solo colore."""
    ins = min(0.012, H * 0.2); d = np.minimum(L / 2 - np.abs(u), H / 2 - np.abs(v))
    filo = smooth(0.0016, 0.0008, np.abs(d - ins))
    los = smooth(0.0016, 0.0008, np.abs(np.abs(u) / (H * 0.9) + np.abs(v) / (H * 0.32) - 1) * H * 0.3)
    return mescola(c, np.maximum(filo, los) * fr, COL["intarsio"], 0.9)

# ================================================================ PARTI
# posizioni delle gambe (centro, in pianta) — simmetriche sinistra/destra
GD, GT = M["gamba_davanti"], M["gamba_dietro"]
XD = S["largo_davanti"] / 2 - S["sporge"] - GD["lato_alto"] / 2
XT = S["largo_dietro"] / 2 - S["sporge"] * 0.6 - GT["lato_x"] / 2
YD = -S["profondo"] / 2 + S["sporge"] + GD["lato_alto"] / 2
YT = S["profondo"] / 2 - GT["lato_y"] / 2

# ---- gambe davanti: rastremate verso il piede (tronco a sezione quadra)
GCORTA = R.segno("gamba_corta"); SCHEG = R.segno("scheggia_piede")
G_ALTO = M["grembiale"]["alto"]; SCI_GIN = R.misura("sciabola_ginocchio")
for lato, sx in (("sinistra", +1), ("destra", -1)):
    nome = f"gamba_davanti_{lato}"
    corta = (GCORTA or 0.0) if lato == LATO_P else 0.0
    if corta: difetto(nome, f"piede consumato, {corta * 1000:.1f} mm più corta: la sedia dondola appena",
                      "anni di trascinamento sul pavimento, sempre dallo stesso lato (verso il passaggio)")
    H = ZSB + 0.004 - corta
    a_, b_ = GD["lato_alto"], GD["lato_basso"]
    if GAMBE == "tornite":
        # tornita: blocco quadro dove entrano i grembiali, sotto anelli e vaso, piede a cipolla
        r = a_ / 2; zb = H - G_ALTO - 0.012
        bm = tornio([(0, r * 0.62), (0.012, r * 0.78), (0.03, r * 0.66), (0.05, r * 0.70), (zb * 0.30, r * 0.62), (zb * 0.55, r * 0.80),
                     (zb * 0.72, r * 0.70), (zb * 0.80, r * 0.92), (zb * 0.84, r * 0.64), (zb * 0.93, r * 0.86), (zb, r * 0.74),
                     (zb + 0.002, r * 1.12), (H, r * 1.12)], lati=12)
    elif GAMBE == "a sciabola":
        # cabriole: ginocchio in avanti sotto il sedile, caviglia sottile indietro, piede che torna avanti
        k_ = SCI_GIN
        bm = tronco([(0, b_ * 1.15, b_ * 1.25, 0, -0.012), (0.018, b_ * 0.95, b_ * 1.0, 0, -0.006), (0.05, b_ * 0.62, b_ * 0.62, 0, 0.004),
                     (H * 0.35, b_ * 0.72, b_ * 0.72, 0, 0.002), (H * 0.62, a_ * 0.9, a_ * 0.9, 0, -k_ * 0.55),
                     (H * 0.80, a_ * 1.05, a_ * 1.1, 0, -k_), (H * 0.90, a_, a_, 0, -k_ * 0.55), (H, a_, a_, 0, 0)])
    else:
        bm = tronco([(0, b_, b_, 0, 0), (H * 0.55, a_ * 0.985, a_ * 0.985, 0, 0), (H, a_, a_, 0, 0)])
    def loc(P, N, sx=sx, H=H, lato=lato):
        P = flesso(P, 2, 2, 0.0018 * sx, -0.0012, 0, 1, H)
        # piede: scheggiatura sul davanti (urti contro il tavolo e le scarpe)
        if lato == LATO_P and SCHEG:
            d = np.hypot(P[:, 1] + GD["lato_basso"] / 2, (P[:, 2] - 0.012) * 0.6)
            P[:, 1] += SCHEG * smooth(0.016, 0.004, d) * (P[:, 0] * sx > -0.004)
        return P
    def ext(P, N, c, lato=lato):
        piede = smooth(0.035, 0.0, P[:, 2]); c = mescola(c, piede, COL["sporco"], 0.55)    # sporco del pavimento
        return c
    def posa(P, sx=sx, corta=corta):
        P[:, 0] += sx * XD; P[:, 1] += YD; P[:, 2] += corta; return P
    if lato == LATO_P and SCHEG: difetto(nome, "scheggia sul davanti del piede", "urti di scarpe e scope, è la gamba verso il passaggio")
    pezzo(nome, bm, M["voxel"]["grande"], 2, locale=loc, extra=ext, posa=posa, spigoli=0.0012)

# ---- gambe dietro: un pezzo unico dal piede alla cima, piegato all'indietro sopra il sedile
MANO = "destra" if R.caso("mano").random() < 0.85 else "sinistra"; LUC = R.segno("montante_lucido")
if not SCHIENALE_SI: LUC = None
for lato, sx in (("sinistra", +1), ("destra", -1)):
    nome = f"montante_{lato}"
    H = M["alta"] if SCHIENALE_SI else ZSB + 0.004; zg = ZSB - 0.01
    if not SCHIENALE_SI: nome = f"gamba_dietro_{lato}"
    an = [] if not SCHIENALE_SI else [(0, GT["lato_x"] * 0.86, GT["lato_y"] * 0.86, 0, GT["inclina_giu"]), (zg * 0.5, GT["lato_x"] * 0.95, GT["lato_y"] * 0.95, 0, GT["inclina_giu"] * 0.45),
          (zg, GT["lato_x"], GT["lato_y"], 0, 0), (zg + (H - zg) * 0.5, GT["lato_x"] * 0.97, GT["lato_y"] * 0.9, 0, GT["inclina_su"] * 0.45),
          (H - 0.030, GT["lato_x"] * 0.93, GT["lato_y"] * 0.82, 0, GT["inclina_su"] * 0.97)]
    # cima smussata a mano: la sinistra (dove si afferra) è più tonda
    k = 0.82 if (lato == MANO and LUC) else 1.0
    if not SCHIENALE_SI:
        an = [(0, GT["lato_x"] * 0.86, GT["lato_y"] * 0.86, 0, GT["inclina_giu"]), (H * 0.5, GT["lato_x"] * 0.95, GT["lato_y"] * 0.95, 0, GT["inclina_giu"] * 0.45),
              (H, GT["lato_x"], GT["lato_y"], 0, 0)]
    else: an += [(H - 0.012, GT["lato_x"] * 0.90, GT["lato_y"] * 0.79, 0, GT["inclina_su"]),
           (H - 0.004 * (2 - k), GT["lato_x"] * 0.80 * k, GT["lato_y"] * 0.70 * k, 0, GT["inclina_su"]),
           (H, GT["lato_x"] * 0.55 * k, GT["lato_y"] * 0.48 * k, 0, GT["inclina_su"])]
    bm = tronco(an)
    def loc(P, N, sx=sx, lato=lato, H=H):
        return flesso(P, 2, 2, 0.0022 * -sx, 0.0, 0, 1, H)
    def ext(P, N, c, lato=lato, H=H):
        piede = smooth(0.03, 0.0, P[:, 2]); c = mescola(c, piede, COL["sporco"], 0.5)
        if lato == MANO and LUC:   # lucidato dalle mani sulla cima
            mano = smooth(H - 0.16, H - 0.02, P[:, 2]); c = mescola(c, mano, COL["consumato"], min(LUC, 0.9))
        return c
    def posa(P, sx=sx):
        P[:, 0] += sx * XT; P[:, 1] += YT; return P
    if lato == MANO and LUC:
        difetto(nome, "cima più tonda e più chiara", "è il montante che si afferra per spostare la sedia: la mano lucida e consuma")
    pezzo(nome, bm, M["voxel"]["grande"], 2, locale=loc, extra=ext, posa=posa, spigoli=0.0011)

# ---- grembiali sotto il sedile (telaio) — pezzi che incorniciano: bordo in risalto sul davanti
G = M["grembiale"]
def grembiale(nome, x0, y0, x1, y1, risalto=False):
    L = math.hypot(x1 - x0, y1 - y0); ang = math.atan2(y1 - y0, x1 - x0)
    bm = tronco([(0, G["spessore"], G["alto"], 0, 0), (L, G["spessore"], G["alto"], 0, 0)])  # lungo Z locale
    def inc(P, N, L=L):
        if not risalto: return P
        # bordo in risalto (Nico 22/12): faccia esterna incassata 2-3% dell'altezza... qui 1,6 mm, orli 1/5 dell'altezza
        fuori = N[:, 0] < -0.6; orlo = G["alto"] / 5
        dentro = smooth(G["alto"] / 2 - orlo, G["alto"] / 2 - orlo - 0.003, np.abs(P[:, 1])) * smooth(0.0, 0.006, np.minimum(P[:, 2], L - P[:, 2]) - 0.02)
        P[:, 0] += fuori * dentro * 0.0016
        return P
    def posa(P):
        # Z locale -> asse del pezzo in pianta; X locale -> verso l'interno/esterno; Y locale -> alto
        Q = np.empty_like(P)
        t = P[:, 2]; e = P[:, 0]; h = P[:, 1]
        dx, dy = math.cos(ang), math.sin(ang); nx, ny = dy, -dx   # normale «fuori» (a destra del verso)
        Q[:, 0] = x0 + dx * t + nx * e; Q[:, 1] = y0 + dy * t + ny * e; Q[:, 2] = ZSB - G["alto"] / 2 + h
        return Q
    def ext(P, N, c, L=L):
        if not (risalto and INTARSI): return c
        return intarsio(c, N[:, 0] < -0.6, P[:, 2] - L / 2, P[:, 1], L - 0.05, G["alto"])
    pezzo(nome, bm, M["voxel"]["grande"], 2, incidi=inc, extra=ext, posa=posa, spigoli=0.0012)

grembiale("grembiale_davanti", XD - 0.012, YD - GD["lato_alto"] / 2 + G["spessore"] / 2 + 0.002, -XD + 0.012, YD - GD["lato_alto"] / 2 + G["spessore"] / 2 + 0.002, risalto=True)
grembiale("grembiale_dietro", -XT + 0.012, YT - 0.004, XT - 0.012, YT - 0.004)
grembiale("grembiale_sinistro", XT - 0.004, YT - 0.012, XD - 0.006, YD + 0.012)
grembiale("grembiale_destro", -XD + 0.006, YD + 0.012, -XT + 0.004, YT - 0.012)

# ---- traverse basse (tondeggianti, fatte a mano): quella davanti è consumata dai piedi
T = M["traversa"]
def traversa(nome, a, b, z, consumo=False):
    L = math.dist(a, b); ang = math.atan2(b[1] - a[1], b[0] - a[0])
    bm = tronco([(0, T["lato"], T["lato"], 0, 0), (L, T["lato"], T["lato"], 0, 0)])
    def loc(P, N, L=L):
        P = flesso(P, 2, 2, 0.0015, 0.001, 0, 1, L)
        if consumo:
            # incavo del piede: 3 mm sulla faccia di sopra, largo 20 cm, poco fuori centro (verso destra: chi ci siede accavalla così)
            t = P[:, 2] - L * TPOS; sopra = np.clip(P[:, 1] / (T["lato"] / 2), 0, 1)
            P[:, 1] -= TPP * np.exp(-(t / 0.08) ** 2) * sopra ** 1.5
        return P
    def ext(P, N, c, L=L):
        if consumo:
            t = P[:, 2] - L * TPOS; sopra = np.clip(P[:, 1] / (T["lato"] / 2), 0, 1)
            c = mescola(c, np.exp(-(t / 0.09) ** 2) * sopra, COL["consumato"], 0.6)
        return c
    def posa(P):
        Q = np.empty_like(P); t = P[:, 2]
        dx, dy = math.cos(ang), math.sin(ang)
        Q[:, 0] = a[0] + dx * t - dy * P[:, 0]; Q[:, 1] = a[1] + dy * t + dx * P[:, 0]; Q[:, 2] = z + P[:, 1]
        return Q
    pezzo(nome, bm, M["voxel"]["grande"], 2, locale=loc, extra=ext, posa=posa, spigoli=0.0005, smusso=0.005)

def x_gamba(x0, y0, x1, y1, z, H):   # le gambe dietro si inclinano: segue la loro linea all'altezza z
    return x0
TPP = R.segno("traversa_poggiapiedi") if TRAVERSE == "a scatola" else None; TPOS = float(R.caso("poggiapiedi").uniform(0.40, 0.65))
if TRAVERSE == "a scatola": traversa("traversa_davanti", (XD - 0.01, YD), (-XD + 0.01, YD), T["z_davanti"], consumo=bool(TPP))
if TPP: difetto("traversa_davanti", f"incavo di {TPP * 1000:.1f} mm e legno più chiaro sopra, al {TPOS:.0%} da sinistra",
                "i talloni di chi ci siede la usano come poggiapiedi")
yg = lambda z: YT + GT["inclina_giu"] * (1 - z / (ZSB - 0.01)) * 0.6
if TRAVERSE != "nessuna":
    traversa("traversa_sinistra", (XT, yg(T["z_lati"]) - 0.01), (XD, YD + 0.01), T["z_lati"])
    traversa("traversa_destra", (-XD, YD + 0.01), (-XT, yg(T["z_lati"]) - 0.01), T["z_lati"])
if TRAVERSE == "a scatola":
    traversa("traversa_dietro", (-XT + 0.01, yg(T["z_dietro"])), (XT - 0.01, yg(T["z_dietro"])), T["z_dietro"])
elif TRAVERSE == "ad H":   # traversa di mezzo fra le due laterali
    ym = (yg(T["z_lati"]) + YD) / 2; xm = lambda xa, xb: xa + (xb - xa) * 0.5
    traversa("traversa_mezzo", (xm(XT, XD) - 0.008, ym), (xm(-XT, -XD) + 0.008, ym), T["z_lati"] + 0.004)

# ---- sedile: assi da lato a lato, con fessure; spigolo davanti consumato; spacco di testa; nodi (tutti da regole)
nA = S["assi"]; dep = S["profondo"] + 0.0; y0s = -S["profondo"] / 2 - 0.006
largh = lambda y: S["largo_dietro"] + (S["largo_davanti"] - S["largo_dietro"]) * (S["profondo"] / 2 - y) / S["profondo"]
_ra = R.caso("assi_sedile"); _w = _ra.uniform(0.88, 1.12, nA); _w[0] *= 1.06          # assi non uguali: quella davanti più larga
fasce = np.r_[0, np.cumsum(_w) / _w.sum()] * (dep + 0.006)
SSP = R.segno("sedile_spigolo")
SPACCO = R.segno("spacco_testa"); _rs = R.caso("spacco"); SP_ASSE = int(_rs.integers(0, nA)); SP_SGN = int(_rs.choice([-1, 1]))
_rn = R.caso("nodi"); NODI = [(int(_rn.integers(0, nA)), float(_rn.uniform(-0.15, 0.15)), float(_rn.uniform(-0.3, 0.3)),
                                R.intensita("nodi", _rn)) for _ in range(R.conta("nodi"))]
lato_txt = lambda sgn: "sinistro" if sgn > 0 else "destro"
if PAD:
    SSP = None; SPACCO = None; NODI = []
    poly = [(-largh(y0s) / 2, y0s), (largh(y0s) / 2, y0s), (largh(y0s + dep) / 2, y0s + dep), (-largh(y0s + dep) / 2, y0s + dep)]
    bm = prisma(poly, ZSB + 0.002, ZS + 0.004)
    _wm, _dm = (S["largo_davanti"] + S["largo_dietro"]) / 4, dep / 2; _ym = y0s + dep / 2
    if SEDILE == "paglia_o_giunco":
        def loc_p(P, N):        # intreccio a quattro triangoli: cordoni paralleli ai bordi, un poco bombato
            e = np.minimum(_wm - np.abs(P[:, 0]), _dm - np.abs(P[:, 1] - _ym))
            sopra = P[:, 2] > ZS - 0.004
            P[:, 2] += sopra * (0.006 * np.clip(e / 0.08, 0, 1) + 0.0012 * np.sin(2 * math.pi * e / 0.0075))
            return P
        def ext_p(P, N, c):
            e1 = _wm - np.abs(P[:, 0]); e2 = _dm - np.abs(P[:, 1] - _ym); e = np.minimum(e1, e2)
            righe = 0.5 + 0.5 * np.sin(2 * math.pi * e / 0.0075); cucitura = smooth(0.004, 0.0, np.abs(e1 - e2))
            c = c * (0.75 + 0.25 * righe[:, None]); c = mescola(c, cucitura, lin((0.25, 0.18, 0.08)), 0.7)
            return mescola(c, np.exp(-(P[:, 0] / 0.14) ** 2 - ((P[:, 1] - _ym) / 0.14) ** 2) * legno.K["usura"], lin((0.42, 0.33, 0.16)), 0.45)
        pezzo("sedile_asse_paglia", bm, 0.0022, 0, locale=loc_p, extra=ext_p, spigoli=0.0, smusso=0.004, materia="oggetto", colore=lin((0.70, 0.58, 0.34)))
        difetto("sedile_asse_paglia", "sedile di paglia intrecciata a quattro triangoli, più scuro dove ci si siede", "variabile «sedile» della scheda: paglia o giunco")
    else:
        def loc_p(P, N):        # cuoio teso fra i telai: cede al centro
            u = np.clip(np.abs(P[:, 0]) / _wm, 0, 1); v = np.clip(np.abs(P[:, 1] - _ym) / _dm, 0, 1)
            P[:, 2] -= 0.012 * (1 - u ** 2) * (1 - v ** 2) * (P[:, 2] > ZS - 0.002) * legno.K["usura"] ** 0.5; return P
        def ext_p(P, N, c):
            e = np.minimum(_wm - np.abs(P[:, 0]), _dm - np.abs(P[:, 1] - _ym))
            passo = 0.04; t = np.where(_wm - np.abs(P[:, 0]) < _dm - np.abs(P[:, 1] - _ym), P[:, 1], P[:, 0])
            chiodi = smooth(0.006, 0.003, np.hypot(e - 0.012, (np.mod(t, passo) - passo / 2)))      # chiodi a testa tonda lungo il bordo
            c = mescola(c, chiodi, lin((0.22, 0.2, 0.17)), 0.95)
            return mescola(c, np.exp(-(P[:, 0] / 0.15) ** 2 - ((P[:, 1] - _ym) / 0.15) ** 2), lin((0.42, 0.26, 0.14)), 0.4 * legno.K["usura"])
        pezzo("sedile_asse_cuoio", bm, 0.0022, 0, locale=loc_p, extra=ext_p, spigoli=0.0, smusso=0.003, materia="oggetto", colore=lin((0.30, 0.17, 0.08)))
        difetto("sedile_asse_cuoio", "sedile di cuoio teso fissato coi chiodi, cede al centro", "variabile «sedile» della scheda: cuoio teso")
for i in range(0 if PAD else nA):
    ya = y0s + fasce[i] + (S["fessura"] / 2 if i else 0); yb = y0s + fasce[i + 1] - (S["fessura"] / 2 if i < nA - 1 else 0)
    poly = [(-largh(ya) / 2, ya), (largh(ya) / 2, ya), (largh(yb) / 2, yb), (-largh(yb) / 2, yb)]
    nome = f"sedile_asse_{i + 1}"
    bm = prisma(poly, ZSB, ZS)
    def spacco_linea(P, mid, w):
        xe = SP_SGN * largh(mid) / 2; L = SPACCO; t = np.clip((xe - P[:, 0]) * SP_SGN / L, 0, 1)
        return xe, L, t, mid + 0.25 * w * np.sin(t * 5.5) + 0.002 * t
    def loc(P, N, i=i, ya=ya, yb=yb):
        mid = (ya + yb) / 2; w = (yb - ya) / 2
        P[:, 2] -= 0.0009 * legno.K["eta"] * (1 - ((P[:, 1] - mid) / w) ** 2).clip(0) * (P[:, 2] > ZSB + 0.01)   # imbarcamento
        if i == 0 and SSP:
            fr = smooth(ya + 0.03, ya, P[:, 1]); cen = np.exp(-(P[:, 0] / 0.17) ** 2); top = smooth(ZS - 0.012, ZS, P[:, 2])
            P[:, 2] -= SSP * fr * cen * top; P[:, 1] += SSP * 0.85 * fr * cen * top
        if i == SP_ASSE and SPACCO:
            xe, L, t, linea = spacco_linea(P, mid, w)
            larghezza = 0.0022 * (1 - t) ** 1.3 + 0.0002
            dentro = smooth(larghezza, larghezza * 0.3, np.abs(P[:, 1] - linea)) * ((xe - P[:, 0]) * SP_SGN < L)
            P[:, 2] -= dentro * (0.012 * (1 - t) + 0.002) * (P[:, 2] > ZS - 0.006)
            P[:, 0] += SP_SGN * dentro * 0.004 * (1 - t) * (np.abs(P[:, 0] - xe) < 0.004)
        for (a, xn, dy, ril) in NODI:
            if a != i: continue
            d = np.hypot((P[:, 0] - xn) / 1.4, P[:, 1] - (mid + dy * w))
            P[:, 2] += ril * smooth(0.016, 0.006, d) * (P[:, 2] > ZS - 0.005)
        return P
    def ext(P, N, c, i=i, ya=ya, yb=yb):
        mid = (ya + yb) / 2; w = (yb - ya) / 2
        sopra = smooth(ZS - 0.005, ZS, P[:, 2])
        sed = np.exp(-((P[:, 0] / 0.16) ** 2 + ((P[:, 1] + 0.02) / 0.16) ** 2)) * sopra       # seduta più chiara
        c = mescola(c, sed, COL["chiaro"], 0.35 * legno.K["usura"])
        if i == 0 and SSP:
            fr = smooth(ya + 0.035, ya, P[:, 1]) * np.exp(-(P[:, 0] / 0.18) ** 2)
            c = mescola(c, fr, COL["consumato"], min(0.9, 0.65 * SSP / 0.0028))
        if i == SP_ASSE and SPACCO:
            xe, L, t, linea = spacco_linea(P, mid, w)
            c = mescola(c, smooth(0.006, 0.0, np.abs(P[:, 1] - linea)) * (t < 1) * (1 - t), COL["sporco"], 0.8)
        for (a, xn, dy, ril) in NODI:
            if a != i: continue
            d = np.hypot((P[:, 0] - xn) / 1.4, P[:, 1] - (mid + dy * w))
            c = mescola(c, smooth(0.014, 0.004, d), COL["nodo"], 0.9)
            c = mescola(c, smooth(0.026, 0.014, d) * smooth(0.004, 0.014, d), COL["vena"], 0.6)
        return c
    pezzo(nome, bm, M["voxel"]["grande"], 0, locale=loc, extra=ext, spigoli=0.0016, smusso=0.003)
if SSP: difetto("sedile_asse_1", f"spigolo davanti arrotondato, abbassato di {SSP * 1000:.1f} mm e chiaro al centro", "le cosce ci strusciano a ogni seduta")
if SPACCO: difetto(f"sedile_asse_{SP_ASSE + 1}", f"spacco di testa lungo {SPACCO * 100:.1f} cm sul lato {lato_txt(SP_SGN)}", "il legno ritira e si apre sulla testa dell'asse")
for (a, xn, dy, ril) in NODI:
    difetto(f"sedile_asse_{a + 1}", f"nodo scuro verso {lato_txt(xn)}, appena in rilievo", "il nodo è più duro: il legno attorno si consuma di più")

if SCHIENALE_SI:
    # ---- schienale: traverso alto curvo (incorniciato, con intaglio a scelta), traverso basso, stecche
    SC = M["schienale"]
    def y_montante(z):   # il montante si piega all'indietro sopra il sedile: segue la sua linea
        zg = ZSB - 0.01; H = M["alta"]
        t = np.clip((z - zg) / (H - 0.015 - zg), 0, 1)
        return YT + GT["inclina_su"] * t
    Lsc = 2 * XT
    TORTO = R.segno("traverso_torto") or 0.0; LEGG = R.segno("intaglio_leggero"); LEGG_SGN = int(R.caso("intaglio").choice([-1, 1]))
    def traverso(nome, alto, sp, zc, intaglio=None, torce=0.0, cresta="dritta", arco=0.0, lungo=None, intarsi=False):
        Lt = lungo or Lsc
        bm = tronco([(-Lt / 2, sp, alto, 0, 0), (Lt / 2, sp, alto, 0, 0)])   # lungo Z locale -> poi X
        vox = M["voxel"]["piccolo"] if intaglio else M["voxel"]["grande"]
        def disegno(x, z):
            """Distanza dal disegno inciso: losanga + due tratti, oppure solo tratti."""
            tratti = np.minimum(np.abs(z) + np.maximum(0, np.abs(np.abs(x) - 0.12 * Lsc / 0.355) - 0.045), 1.0)
            if intaglio == "tratti": return tratti
            dl = np.abs(np.abs(x) / 0.055 + np.abs(z) / (alto * 0.27) - 1) * alto * 0.27
            return np.minimum(dl, tratti)
        def inc(P, N):
            if not intaglio: return P
            fr = (N[:, 0] < -0.55); x = P[:, 2]; z = P[:, 1]
            orlo = alto / 5
            incasso = smooth(alto / 2 - orlo, alto / 2 - orlo - 0.003, np.abs(z)) * smooth(Lsc / 2 - 0.035, Lsc / 2 - 0.05, np.abs(x))
            dep = 0.024 * alto * incasso                                   # 2,4% dell'altezza (regola 2-3%)
            if intaglio != "nessuno":
                lw = 0.0035; canale = smooth(lw + 0.0008, lw - 0.0008, disegno(x, z))
                if LEGG: canale *= np.where(x * LEGG_SGN > 0.06, LEGG, 1.0)   # un tratto inciso meno a fondo
                dep = dep + 0.0022 * canale
            P[:, 0] += fr * dep
            return P
        def ext(P, N, c):
            if intarsi: c = intarsio(c, N[:, 0] < -0.55, P[:, 2], P[:, 1], Lsc - 0.1, alto)
            if not intaglio or intaglio == "nessuno": return c
            fr = (N[:, 0] < -0.55); dist = disegno(P[:, 2], P[:, 1]); lw = 0.0035
            parete = smooth(lw + 0.0012, lw, dist) * smooth(lw - 0.0016, lw - 0.0004, dist)
            fondo = smooth(lw - 0.0008, lw - 0.0016, dist)
            c = mescola(c, parete * fr, COL["sporco"], 0.8)
            c = mescola(c, fondo * fr, COL["base"] * 0.95, 0.5)
            return c
        def posa(P):
            Q = np.empty_like(P); x = P[:, 2]; t = x / (Lsc / 2)
            bend = SC["curva"] * (t * t - 1)                               # centro avanti: concavo verso chi siede
            Q[:, 0] = x; Q[:, 1] = y_montante(zc) + P[:, 0] - bend; Q[:, 2] = zc + P[:, 1] + torce * x
            if cresta == "ad arco": Q[:, 2] += arco * np.clip(1 - t * t, 0, 1)
            elif cresta == "a orecchie": Q[:, 2] += arco * t ** 4 - 0.3 * arco * np.clip(1 - t * t, 0, 1)
            return Q
        pezzo(nome, bm, vox, 2, incidi=inc, extra=ext, posa=posa, spigoli=0.0014, smusso=0.003)

    ZTA = M["alta"] - 0.012 - SC["traverso_alto"][0] / 2
    ARCO = R.misura("cresta_arco") if CRESTA != "dritta" else 0.0
    def dz_cresta(x):
        """Quanto la cresta alza (o abbassa) il traverso alto nel punto x: stecche e tavola devono arrivarci (controllo delle unioni)."""
        t = np.clip(np.asarray(x, float) / (Lsc / 2), -1, 1)
        if CRESTA == "ad arco": return ARCO * np.clip(1 - t * t, 0, 1)
        if CRESTA == "a orecchie": return ARCO * t ** 4 - 0.3 * ARCO * np.clip(1 - t * t, 0, 1)
        return 0.0 * t
    traverso("traverso_alto", *SC["traverso_alto"], ZTA, intaglio=INTAGLIO, torce=TORTO, cresta=CRESTA, arco=ARCO,
             lungo=Lsc + 0.06 if CRESTA == "a orecchie" else None, intarsi=INTARSI)
    if INTARSI: difetto("intarsi", "filetto di legno chiaro e losanga sul traverso alto e sul grembiale davanti", "parte della scheda «lussuosa»")
    if TORTO: difetto("traverso_alto", f"torto di circa {math.degrees(math.atan(TORTO)):.1f}°", "tavola che ha lavorato")
    if LEGG and INTAGLIO != "nessuno": difetto("traverso_alto", f"un tratto inciso meno a fondo ({lato_txt(LEGG_SGN)})", "intaglio a sgorbia: la mano non è una macchina")
    ZTB = SC["z_basso"]
    traverso("traverso_basso", *SC["traverso_basso"], ZTB)
    unisci("traverso_alto", "montante_sinistra", "montante_destra")
    unisci("traverso_basso", "montante_sinistra", "montante_destra")

    if SCHIENALE == "a scala":
        # pioli orizzontali fra i due traversi, ognuno un po' diverso (fattura a mano)
        _rp = R.caso("pioli"); nP = SC["stecche"]
        for j in range(nP):
            zj = ZTB + (ZTA - ZTB) * (j + 1) / (nP + 1) + _rp.normal(0, 0.006)
            traverso(f"piolo_{j + 1}", 0.032 * _rp.uniform(0.9, 1.1), 0.018, zj, torce=_rp.normal(0, 0.003) * legno.K["asimmetria"])
            unisci(f"piolo_{j + 1}", "montante_sinistra", "montante_destra")
        difetto("schienale", f"a scala con {nP} pioli, non tutti alla stessa distanza", "pioli segati e montati a mano")
        nS = 0
    elif SCHIENALE in ("stecca centrale", "tavola intagliata"):
        # una tavola verticale fra i due traversi, con fori passanti (vaso traforato o tavola rustica intagliata)
        za = ZTB + SC["traverso_basso"][0] / 2 - 0.008; zb = ZTA - SC["traverso_alto"][0] / 2 + 0.008; hh = zb - za
        _rv = R.caso("tavola_schienale"); sp = 0.016
        if SCHIENALE == "stecca centrale":
            wb, wn, wv, wt = (_rv.uniform(0.06, 0.09), _rv.uniform(0.04, 0.06), _rv.uniform(0.10, min(0.16, Lsc * 0.45)), _rv.uniform(0.07, 0.11))
            prof = [(0, wb), (0.25, wn), (0.6, wv), (0.85, wv * 0.8), (1.0, wt)]
            fori = [[(sx * (0.012 + wv * 0.25 * (1 - abs(2 * u - 1)) ** 0.6), za + hh * (0.42 + 0.38 * u)) for u in np.linspace(0, 1, 9)] +
                    [(sx * 0.012, za + hh * (0.80 - 0.38 * u)) for u in np.linspace(0, 1, 3)] for sx in (-1, 1)]
        else:
            wp = Lsc - 0.01; prof = [(0, wp), (1, wp)]
            nf = int(_rv.integers(2, 5)); fori = []
            for k in range(nf):   # fori a goccia o a fessura, simmetrici attorno al centro
                xc = (k - (nf - 1) / 2) * wp / (nf + 0.6); zc_ = za + hh * _rv.uniform(0.4, 0.6); rw = _rv.uniform(0.012, 0.022); rh = rw * _rv.uniform(1.5, 3.0)
                fori.append([(xc + rw * math.cos(a), zc_ + rh * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 14, endpoint=False)])
        us = np.linspace(0, 1, 11); ws = np.interp(us, [p[0] for p in prof], [p[1] for p in prof])
        contorno = [(w / 2, za + hh * u) for u, w in zip(us, ws)] + [(-w / 2, za + hh * u) for u, w in zip(us[::-1], ws[::-1])]
        # la cima segue la cresta: con la cresta ad arco il traverso alto sale al centro e la tavola deve salire con lui
        contorno = [(x, z + float(dz_cresta(x)) if z >= zb - 1e-6 else z) for (x, z) in contorno]
        bm = tavola_forata(contorno, sp, fori)
        def posa(P):
            x = P[:, 0]; z = P[:, 1]; t = x / (Lsc / 2); bend = SC["curva"] * (t * t - 1)
            Q = np.empty_like(P); Q[:, 0] = x; Q[:, 2] = z; Q[:, 1] = y_montante(z) + P[:, 2] - bend; return Q
        pezzo("tavola_schienale", bm, M["voxel"]["piccolo"], 1, posa=posa, spigoli=0.0012, smusso=0.002)
        unisci("tavola_schienale", "traverso_alto", "traverso_basso")
        difetto("schienale", f"{SCHIENALE} con {len(fori)} fori", "tavola segata e traforata a mano")
        nS = 0
    elif SCHIENALE == "imbottito":
        # pannello imbottito fra i montanti, dal traverso basso al traverso alto (tessuto della scheda), capitonné a bottoni
        za = ZTB - SC["traverso_basso"][0] / 2 + 0.004; zb = ZTA + SC["traverso_alto"][0] * 0.2; hh = zb - za
        wp = Lsc - GT["lato_x"] * 0.4; spi = 0.05 + 0.02 * (R.lusso or 0.8)
        bm = tronco([(za, wp, spi, 0, 0), (zb, wp, spi, 0, 0)])
        _rb_ = R.caso("capitonne"); RIGHE, COLON = int(_rb_.integers(2, 4)), int(_rb_.integers(3, 5))
        BOTT = [((c_ + 0.5) / COLON - 0.5) * wp * 0.85 for c_ in range(COLON)], [za + hh * (r_ + 0.8) / (RIGHE + 0.6) for r_ in range(RIGHE)]
        def loc(P, N, wp=wp, za=za, hh=hh, spi=spi):
            u = np.clip(np.abs(P[:, 0]) / (wp / 2), 0, 1); v = np.clip(np.abs(P[:, 2] - (za + hh / 2)) / (hh / 2), 0, 1)
            gonfio = (1 - u ** 2.5) ** 0.8 * (1 - v ** 2.5) ** 0.8; davanti = smooth(-0.002, -spi / 2, P[:, 1])
            P[:, 1] -= 0.035 * gonfio * davanti                                              # pancia dell'imbottitura verso chi siede
            for bx in BOTT[0]:
                for bz in BOTT[1]:
                    d = np.hypot(P[:, 0] - bx, P[:, 2] - bz); P[:, 1] += 0.022 * np.exp(-(d / 0.025) ** 2) * davanti * gonfio
            return P
        def ext(P, N, c):
            for bx in BOTT[0]:
                for bz in BOTT[1]:
                    d = np.hypot(P[:, 0] - bx, P[:, 2] - bz); c = mescola(c, smooth(0.008, 0.004, d) * (N[:, 1] < 0), legno.TES["scuro"] * 0.6, 0.9)
            return c
        def posa(P):
            x = P[:, 0]; z = P[:, 2]; t = x / (Lsc / 2); bend = SC["curva"] * (t * t - 1)
            Q = P.copy(); Q[:, 1] = y_montante(z) + P[:, 1] - bend - GT["lato_y"] * 0.25; return Q
        pezzo("schienale_imbottito", bm, 0.004, 2, locale=loc, extra=ext, posa=posa, spigoli=0.0, smusso=0.014, materia="tessuto")
        unisci("schienale_imbottito", "montante_sinistra", "montante_destra")
        difetto("schienale", f"imbottito in {R.usate.get('tessuto', {}).get('titolo', 'tessuto')}, capitonné {RIGHE}×{COLON} bottoni", "parte della scheda del tipo")
        nS = 0
    else: nS = SC["stecche"]
    # stecche verticali fra i due traversi: numero, storta e più larga da regole
    passo = min(0.12, (Lsc - 0.11) / max(nS - 1, 1)); wst = min(SC["stecca"][0], passo * 0.55)
    STORTA = R.segno("stecca_storta") if nS else None; LARGA = R.segno("stecca_larga") if nS else None; _rk = R.caso("stecche")
    J_STORTA = int(_rk.integers(0, max(nS, 1))); S_STORTA = int(_rk.choice([-1, 1])); J_LARGA = int(_rk.integers(0, max(nS, 1)))
    for j in range(nS):
        xj = (j - (nS - 1) / 2) * passo
        za = ZTB + SC["traverso_basso"][0] / 2 - 0.008; zb = ZTA - SC["traverso_alto"][0] / 2 + 0.008
        w = wst * (1 + LARGA if (LARGA and j == J_LARGA) else 1.0); sp = SC["stecca"][1]
        bm = tronco([(za, w, sp, 0, 0), (zb + float(dz_cresta(xj)), w * 0.96, sp, 0, 0)])
        ruota = -S_STORTA * math.radians(STORTA) if (STORTA and j == J_STORTA) else 0.0
        def posa(P, xj=xj, ruota=ruota):
            z = P[:, 2]; t = xj / (Lsc / 2); bend = SC["curva"] * (t * t - 1)
            Q = P.copy(); Q[:, 0] = xj + P[:, 0] + (z - za) * math.tan(ruota)
            Q[:, 1] = y_montante(z) + P[:, 1] - bend
            return Q
        pezzo(f"stecca_{j + 1}", bm, M["voxel"]["grande"], 2, posa=posa, spigoli=0.0012)
        unisci(f"stecca_{j + 1}", "traverso_alto", "traverso_basso")
    if STORTA: difetto(f"stecca_{J_STORTA + 1}", f"inclinata di {STORTA:.1f}° verso {lato_txt(S_STORTA)[:-1]}a", "incastro allentato: la stecca ha preso gioco col tempo")
    if LARGA: difetto(f"stecca_{J_LARGA + 1}", f"{LARGA:.0%} più larga delle altre", "tagliata da un'altra tavola: le stecche fatte a mano non sono gemelle")

# ---- cavicchi (perni di legno) agli incastri dei grembiali: escono un poco, non tutti uguali; alcuni mancano
# gambe a sciabola: il ginocchio porta avanti la faccia davanti della gamba, i perni la seguono (se no restano sepolti)
_Hg = ZSB + 0.004; _zp = ZSB - G_ALTO / 2
def _dy(z): return float(np.interp(z, [_Hg * 0.8, _Hg * 0.9, _Hg], [-SCI_GIN, -SCI_GIN * 0.55, 0.0])) if GAMBE == "a sciabola" else 0.0
_dyp = _dy(_zp)
cav = [((XD, YD - GD["lato_alto"] / 2 + _dyp), (0, -1)), ((-XD, YD - GD["lato_alto"] / 2 + _dyp), (0, -1)),
       ((XD + GD["lato_alto"] / 2, YD), (1, 0)), ((-XD - GD["lato_alto"] / 2, YD), (-1, 0)),
       ((XT + GT["lato_x"] / 2, YT), (1, 0)), ((-XT - GT["lato_x"] / 2, YT), (-1, 0))]
_rc = R.caso("cavicchi")
fuori = [R.intensita("cavicchi_sporgenza", _rc) for _ in cav]
perni = [(k, dz) for k in range(4) for dz in (-0.016, 0.016)]                 # solo quelli delle gambe davanti possono mancare
MANCANO = [perni[i] for i in _rc.choice(len(perni), size=min(R.conta("cavicchio_mancante"), len(perni)), replace=False)]
for k, ((cx, cy), (nx, ny)) in enumerate(cav):
    for dz in (-0.016, 0.016):
        if (k, dz) in MANCANO:
            difetto(f"cavicchio_{k}_{'su' if dz > 0 else 'giu'}", "manca: resta il foro scuro", "perno caduto, incastro un po' lento")
            continue
        bm = cilindro(0.0042, -0.008, fuori[k] + (0.0006 if dz < 0 else 0), lati=10)
        cyk = cy + (_dy(_zp + dz) - _dyp) if k < 2 else cy
        def posa(P, cx=cx, cy=cyk, nx=nx, ny=ny, dz=dz):
            Q = np.empty_like(P)
            Q[:, 0] = cx + nx * P[:, 2] + (-ny) * P[:, 0]; Q[:, 1] = cy + ny * P[:, 2] + nx * P[:, 0]
            Q[:, 2] = ZSB - G["alto"] / 2 + dz + P[:, 1]
            return Q
        def ext(P, N, c):
            return mescola(c, smooth(0.5, 0.9, N[:, 2]), COL["testa"], 0.8)   # testa del perno scura
        pezzo(f"cavicchio_{k}_{'su' if dz > 0 else 'giu'}", bm, M["voxel"]["piccolo"], 2, extra=ext, posa=posa, spigoli=0.0, smusso=0.0008)
difetto("cavicchi", "sporgono in misura diversa, ognuno il suo", "rifilati a mano dopo il montaggio")

# fori dei cavicchi mancanti: lavorano sulla gamba già montata e dipinta -> a fine montaggio (anello «montaggio»)
def _fori_cavicchi():
    for (k, dz) in MANCANO:
        (cx, cy), (nx, ny) = cav[k]
        g = bpy.data.objects["gamba_davanti_sinistra" if cx > 0 else "gamba_davanti_destra"]; P, N = leggi(g)
        czh = ZSB - G["alto"] / 2 + dz
        d = np.hypot((P[:, 0] - cx) * ny + (P[:, 1] - cy) * nx, P[:, 2] - czh); faccia = (N[:, 0] * nx + N[:, 1] * ny > 0.6)
        buco = smooth(0.0045, 0.0035, d) * faccia
        P[:, 0] -= buco * 0.006 * nx; P[:, 1] -= buco * 0.006 * ny; scrivi(g, P)
        if "Col" not in g.data.color_attributes: continue
        colat = g.data.color_attributes["Col"]; C = np.empty(len(P) * 4); colat.data.foreach_get("color", C); C = C.reshape(-1, 4)
        C[:, :3] = mescola(C[:, :3], smooth(0.0055, 0.0035, d) * faccia, COL["sporco"] * 0.6, 0.95); colat.data.foreach_set("color", C.ravel())
dopo("montaggio", _fori_cavicchi)

# ---- braccioli (parte che porta il tipo «poltrona»; la struttura minima della sedia non li ha): più larghi e pieni col lusso
LU = R.lusso if R.lusso is not None else 0.7
if R.parte("braccioli"):
    _rb = R.caso("braccioli"); za = ZS + TC + _rb.uniform(0.19, 0.23); wb, hb = 0.055 + 0.035 * LU, 0.032 + 0.014 * LU
    for lato, sx in (("sinistro", 1), ("destro", -1)):
        xb = sx * (XT + GT["lato_x"] / 2 + wb * 0.35); yb0 = y_montante(za) - 0.01; yb1 = YD - 0.035
        L = yb0 - yb1
        # bracciolo: dal montante in avanti, scende un poco e finisce con un ricciolo più largo
        bm = tronco([(0, wb * 0.85, hb, 0, 0), (L * 0.5, wb, hb, 0, -0.006), (L * 0.85, wb * 1.15, hb * 1.12, 0, -0.012), (L, wb * 1.3, hb * 1.3, 0, -0.016)])
        def posa(P, xb=xb, yb0=yb0, za=za):
            Q = np.empty_like(P); Q[:, 0] = xb + P[:, 0]; Q[:, 1] = yb0 - P[:, 2]; Q[:, 2] = za + P[:, 1]; return Q
        def ext(P, N, c, L=L):   # dove si appoggia la mano: più chiaro e lucido
            return mescola(c, smooth(L * 0.55, L, P[:, 2]) * (P[:, 1] > 0), COL["consumato"], 0.4 * legno.K["usura"])
        pezzo(f"bracciolo_{lato}", bm, M["voxel"]["grande"], 2, extra=ext, posa=posa, spigoli=0.0012, smusso=0.006)
        # sostegno davanti: colonnina dal sedile al bracciolo, tornita se le gambe lo sono; più grossa col lusso
        hs = za - ZS - 0.004 - 0.012; rr = 1.0 + 0.6 * LU
        if GAMBE == "tornite": bms = tornio([(0, 0.015 * rr), (hs * 0.2, 0.011 * rr), (hs * 0.5, 0.017 * rr), (hs * 0.8, 0.011 * rr), (hs, 0.014 * rr)], lati=12)
        else: bms = tronco([(0, 0.028 * rr, 0.028 * rr, 0, 0), (hs * 0.5, 0.022 * rr, 0.024 * rr, 0, -0.008), (hs, 0.026 * rr, 0.026 * rr, 0, -0.012)])
        def posa_s(P, xb=xb):
            P[:, 0] += xb; P[:, 1] += yb1 + 0.03; P[:, 2] += ZS - 0.004; return P
        pezzo(f"sostegno_bracciolo_{lato}", bms, M["voxel"]["grande"], 2, posa=posa_s, spigoli=0.001)
        unisci(f"bracciolo_{lato}", f"montante_{'sinistra' if sx > 0 else 'destra'}", f"sostegno_bracciolo_{lato}")
        unisci(f"sostegno_bracciolo_{lato}", "sedile_asse_*")
        if R.parte("imbottitura"):   # manicotto imbottito sopra il bracciolo
            bp = tronco([(L * 0.05, wb * 0.8, 0.03, 0, 0), (L * 0.8, wb * 0.85, 0.03, 0, -0.009)])
            def posa_p(P, xb=xb, yb0=yb0, za=za):
                Q = np.empty_like(P); Q[:, 0] = xb + P[:, 0]; Q[:, 1] = yb0 - P[:, 2]; Q[:, 2] = za + hb / 2 + 0.012 + P[:, 1]; return Q
            pezzo(f"manicotto_{lato}", bp, 0.004, 2, posa=posa_p, spigoli=0.0, smusso=0.012, materia="tessuto")
            unisci(f"manicotto_{lato}", f"bracciolo_{lato}")
    difetto("braccioli", "braccioli con ricciolo e sostegni, parte chiara dove si appoggia la mano", "parte della scheda del tipo; la mano consuma la punta")

# ---- cuscino sul sedile (tessuto della scheda): gonfio, con la conca dove ci si siede (usura) e il cordoncino sul bordo
if CUSCINO:
    dietro = 0.07 if SCHIENALE == "imbottito" else 0.015
    wc = min(S["largo_davanti"], S["largo_dietro"]) - 0.02; dc = S["profondo"] - 0.02 - dietro; yc = -S["profondo"] / 2 + 0.01 + dc / 2
    bmc = tronco([(0, wc, dc, 0, 0), (TC, wc, dc, 0, 0)])
    CONCA = 0.012 * legno.K["usura"]
    def loc_c(P, N, wc=wc, dc=dc):
        u = np.clip(np.abs(P[:, 0]) / (wc / 2), 0, 1); v = np.clip(np.abs(P[:, 1]) / (dc / 2), 0, 1)
        gonfio = (1 - u ** 3) ** 0.7 * (1 - v ** 3) ** 0.7; sopra = smooth(TC * 0.3, TC, P[:, 2])
        P[:, 2] += 0.022 * gonfio * sopra
        conca = np.exp(-((P[:, 0] / (wc * 0.3)) ** 2 + ((P[:, 1] + dc * 0.05) / (dc * 0.3)) ** 2))
        P[:, 2] -= CONCA * conca * sopra
        return P
    def ext_c(P, N, c, wc=wc, dc=dc):
        lato_ = np.maximum(np.abs(P[:, 0]) / (wc / 2), np.abs(P[:, 1]) / (dc / 2)) > 0.9
        bordo = smooth(0.006, 0.0, np.abs(P[:, 2] - TC * 0.55)) * lato_
        c = mescola(c, bordo, legno.TES["scuro"], 0.8)
        if FRANGE:   # velluto con le frange: fili dorati che pendono dal bordo
            fili = (0.5 + 0.5 * np.sin((P[:, 0] + P[:, 1]) * 2 * math.pi / 0.006)) * (P[:, 2] < TC * 0.45) * lato_
            c = mescola(c, fili, lin((0.78, 0.6, 0.25)), 0.85)
        return c
    def posa_c(P, yc=yc):
        P[:, 1] += yc; P[:, 2] += ZS - 0.002; return P
    NOME_C = "sedile_imbottito" if IMBOTTITA else "cuscino"
    pezzo(NOME_C, bmc, 0.004, 2, locale=loc_c, extra=ext_c, posa=posa_c, spigoli=0.0, smusso=0.016, materia="tessuto")
    unisci(NOME_C, "sedile_asse_*")
    difetto(NOME_C, f"{'sedile imbottito' if IMBOTTITA else 'cuscino'} in {R.usate.get('tessuto', {}).get('titolo', 'tessuto')}, conca di {CONCA * 1000:.0f} mm al centro", "ci si siede sempre lì")

# ---- fianchi (orecchioni) imbottiti in cima allo schienale, ai due lati
if R.parte("fianchi") and SCHIENALE_SI:
    z0f = ZS + TC + 0.22; z1f = M["alta"] - 0.03; hf = z1f - z0f; sf = 0.05
    for lato, sx in (("sinistro", 1), ("destro", -1)):
        prof_f = [(z0f, 0.07), (z0f + hf * 0.35, 0.15), (z0f + hf * 0.7, 0.20), (z0f + hf * 0.92, 0.17), (z1f, 0.10)]
        bmf = tronco([(z, sf, d_, 0, -d_ / 2) for (z, d_) in prof_f])
        def posa_f(P, sx=sx):
            Q = P.copy(); Q[:, 0] = sx * (XT - GT["lato_x"] * 0.2) + P[:, 0]
            Q[:, 1] = y_montante(P[:, 2]) + P[:, 1] + GT["lato_y"] * 0.3; return Q
        pezzo(f"fianco_{lato}", bmf, 0.004, 2, posa=posa_f, spigoli=0.0, smusso=0.018, materia="tessuto")
        unisci(f"fianco_{lato}", f"montante_{'sinistra' if sx > 0 else 'destra'}")
    difetto("fianchi", "orecchioni imbottiti ai lati dello schienale", "parte della scheda del tipo: riparano dagli spifferi")

# ---- decoro «stemma»: scudo dipinto al centro del grembiale davanti
if DECORO == "stemma":
    yf = YD - GD["lato_alto"] / 2 + 0.0015; zg = ZSB - G_ALTO / 2
    pts = [(-0.022, 0.022), (0.022, 0.022), (0.022, -0.004), (0.0, -0.026), (-0.022, -0.004)]
    bm = bmesh.new(); vs = [bm.verts.new((x, yf, zg + z)) for x, z in pts]; vs2 = [bm.verts.new((x, yf - 0.004, zg + z)) for x, z in pts]
    bm.faces.new(vs[::-1]); bm.faces.new(vs2)
    for i in range(5): bm.faces.new((vs[i], vs[(i + 1) % 5], vs2[(i + 1) % 5], vs2[i]))
    st_col = [lin((0.45, 0.05, 0.04)), lin((0.05, 0.10, 0.40))][int(R.caso("stemma").integers(0, 2))]
    pezzo("stemma", bm, 0.0012, 0, spigoli=0.0, smusso=0.0, materia="oggetto", colore=st_col,
          extra=lambda P, N, c: mescola(c, (np.abs(P[:, 0]) < 0.005).astype(float), lin((0.8, 0.62, 0.2)), 0.9))
    unisci("stemma", "grembiale_davanti"); difetto("decoro", "stemma dipinto al centro del grembiale davanti", "stemma (scheda delle variabili)")
if _FIN: difetto("finitura", _FIN, "finitura (scheda delle variabili)")
if STOFFE == "nessuna" and (IMBOTTITA or CUSCINO): NOTE_VAR["stoffe"] = "il tipo porta già cuscino o imbottitura: vince la scheda del tipo"
for _g, _st in NOTE_VAR.items():
    if _g in R.registro.get("variabili", {}): R.registro["variabili"][_g]["stato"] = _st
