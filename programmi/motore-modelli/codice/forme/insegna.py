# Forma dell'INSEGNA di bottega o di taverna, con il suo tratto di facciata.
# Struttura minima: un tratto di muro con la porta della bottega, un sostegno e il segno del mestiere. Il resto dalla scheda
# delle variabili (ricerca-reale/schede-variabili/insegna.json, mappata in regole/insegna.json): tipo, mestiere, sostegno,
# sagoma, attacco, cose addosso, facciata, finitura. La facciata guarda verso -Y (la strada), il muro sta in y ∈ [0, T].
# Danni dal reale (fonti scritte: le foto non si raggiungono dal container, registro-limiti):
# - vernice sbiadita e saltata a squame dai bordi e lungo le fessure fra le assi, sotto il legno ingrigito;
# - assi imbarcate (curve di traverso) e spaccate dalle teste;
# - colature di ruggine sul muro sotto ogni ferro murato, larghe in alto e sottili in basso (NPS Preservation Brief 44);
# - insegna rimasta appesa a una sola catena, di traverso, col pezzo rotto che pende dal braccio;
# - piede della facciata sporco di schizzi, intonaco caduto a placche al piede e sugli spigoli.
import bpy, bmesh, math, json, os
import numpy as np
from mathutils import Vector
from scipy.spatial import cKDTree
from legno import *
import legno
from regole import CARTELLA_REGOLE
import g1_forme as G
rumore = G.rumore_v                                    # rumore a valori: niente righe regolari sulle superfici grandi
from g1_forme import rot_z, rot_x, muovi, scatola, prisma_xz, asta, tubo, griglia, sfera, fondi, rivolta, sottrai, corsi, h01

def _matd(nome): return json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", nome + ".json"), encoding="utf-8"))
def _mat(nome): return {k: lin(v) for k, v in _matd(nome)["colori"].items()}
FER = _mat("metallo-ferro_battuto"); TIN = _mat("tinte-contenuti_e_segni")
def legno_(nome, bm, asse, extra=None, vox=0.005, posa=None, smusso=0.003, spig=0.0018, locale=None):
    pezzo(nome, bm, vox, asse, smusso=smusso, spigoli=spig, extra=extra, posa=posa, locale=locale); return nome
def ferro(nome, bm, vox=0.002, extra=None, locale=None):
    def _t(P, N, c):
        c = mescola(c, smooth(0.1, 0.8, rumore(P, 25, 3, 5)), FER["ruggine"], 0.55)
        return extra(P, N, c) if extra else c
    pezzo(nome, bm, vox, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=FER["base"], extra=_t, locale=locale); return nome
def oggetto(nome, bm, colore, vox=0.004, extra=None, foglio=None, locale=None, smusso=0.0):
    pezzo(nome, bm, vox, 2, smusso=smusso, spigoli=0.0, materia="oggetto", colore=colore, extra=extra, foglio=foglio, locale=locale); return nome

TIPO = R.scheda("insegna") or "cartello_appeso"; MES = R.scheda("mestiere") or "fornaio"; SOS = R.scheda("sostegno") or "braccio_di_ferro_battuto"
SAG = R.scheda("sagoma") or "rettangolare"; APP = R.scheda("appesa_con") or "catene"; ADD = R.scheda("addosso_insegna") or "niente"
FAC = R.scheda("facciata") or "muro_di_pietra"; FIN = R.scheda("finitura") or "sbiadita_e_scrostata"
_var = R.registro.get("variabili", {})
def non_si_applica(g, perche):
    # il valore scelto resta in «scelto»: la prova di copertura non lo conta fra quelli costruiti
    if g in _var: _var[g].update(scelto=_var[g].get("valore"), valore="non_si_applica", stato=f"non si applica: {perche}")
RR = R.caso("insegna")

# ---------------------------------------------------------------- coerenze
if TIPO == "frasca_alla_pertica" and MES != "taverna": non_si_applica("mestiere", "la frasca segnala vino o birra: è sempre una taverna"); MES = "taverna"
if TIPO == "tavola_sull_architrave" and SOS != "chiodi_sul_muro": non_si_applica("sostegno", "la tavola sull'architrave è inchiodata al muro"); SOS = "chiodi_sul_muro"
if TIPO == "frasca_alla_pertica" and SOS != "braccio_di_legno_con_saetta": non_si_applica("sostegno", "la frasca sta su una pertica di legno"); SOS = "braccio_di_legno_con_saetta"
if TIPO in ("oggetto_simbolo", "stendardo_di_stoffa") and SOS == "chiodi_sul_muro": non_si_applica("sostegno", "l'oggetto e lo stendardo pendono da un braccio"); SOS = "braccio_di_legno_con_saetta"
if TIPO not in ("cartello_appeso", "tavola_sull_architrave", "stendardo_di_stoffa"): non_si_applica("sagoma", "non è una tavola")
if TIPO not in ("cartello_appeso", "oggetto_simbolo"): non_si_applica("appesa_con", "non pende da catene")
if TIPO == "oggetto_simbolo" and FIN == "legno_nudo_inciso" and MES in ("fabbro", "sarto", "speziale", "barbiere"): non_si_applica("finitura", "l'oggetto del mestiere è di metallo")
if SOS == "chiodi_sul_muro" and ADD == "lanterna_al_braccio": non_si_applica("addosso_insegna", "senza braccio la lanterna non ha dove pendere"); ADD = "niente"
if TIPO == "tavola_sull_architrave" and APP: non_si_applica("appesa_con", "inchiodata")

# ---------------------------------------------------------------- misure e materiali
SP = R.misura("sporto_braccio"); WI = R.misura("larghezza_insegna"); ALT = R.misura("altezza_montaggio")
WP = R.misura("larghezza_porta"); HP = R.misura("altezza_porta")
if TIPO == "cartello_appeso": SP = max(SP, WI + 0.22 + (0.08 if FAC == "graticcio_intonacato" else 0))     # la tavola non tocca il muro
if TIPO == "oggetto_simbolo": SP = max(SP, 0.7)
if TIPO == "stendardo_di_stoffa": SP = max(SP, 0.85)
PIETRA = ["pietra-calcare-arenaria", "pietra-arenaria-bruna", "pietra-calcare-chiaro"][int(RR.integers(0, 3))]
_pd = _matd(PIETRA); PIE = [lin(t) for t in _pd["tinte"]]; MALTA = lin(_pd.get("malta", (0.62, 0.58, 0.51)))
G.imposta(SEME_P, PIE, MALTA)
VERN = R.segno("vernice_scrostata"); IMB = R.segno("assi_imbarcate"); RUGG = R.segno("colature_ruggine"); ROTTA = R.segno("catena_rotta")
SCHIZ = R.segno("schizzi_al_piede"); INTC = R.segno("intonaco_caduto")
if FIN == "dipinta_viva": VERN = (VERN or 0) * 0.25 or None
FONDI = ["fondo_insegna_verde", "fondo_insegna_rosso", "fondo_insegna_bianco", "fondo_insegna_blu"]
FONDO = TIN[FONDI[int(RR.integers(0, 4))]]
FIGURA = TIN["figura_nera"] if FONDO.mean() > 0.4 else (TIN["oro"] if RR.random() < 0.55 else TIN["pittura_bianca"])
CORNICE = TIN["oro"] if RR.random() < 0.5 else (TIN["pittura_bianca"] if FONDO.mean() < 0.4 else TIN["pittura_rossa"])
T = 0.5                                   # spessore del muro
LW = 2.8; HW = 3.7                        # tratto di facciata
XD0 = -1.15; XD1 = XD0 + WP               # porta della bottega a sinistra (vista dalla strada)
XS = XD1 + (0.08 if FAC == "graticcio_intonacato" else 0.45)     # braccio accanto alla porta (sul graticcio, sul ritto della porta)
YF = -0.08 if FAC == "graticcio_intonacato" else 0.0                 # faccia su cui si mura o si inchioda il sostegno
if TIPO == "tavola_sull_architrave": XS = (XD0 + XD1) / 2
difetto("insegna", f"{TIPO.replace('_', ' ')} di {MES}, {SOS.replace('_', ' ')}, a {ALT:.2f} m", "tipo e misure dalla scheda delle variabili")

# ---------------------------------------------------------------- suolo della strada
STRADA = "ciottoli" if RR.random() < 0.55 else "terra"
def quota(X, Y):
    X = np.asarray(X, float); Y = np.asarray(Y, float); sh = X.shape
    z = 0.004 * np.sin(X * 1.3 + 0.4) * np.cos(Y * 1.9 + 1.0) - 0.02 * smooth(-0.3, -1.6, Y)       # la strada scende verso la cunetta
    if STRADA == "ciottoli":
        u, v = X / 0.1, Y / 0.1; iu = np.floor(u); iv = np.floor(v + 0.5 * (iu % 2)); fu = u - iu - 0.5; fv = v + 0.5 * (iu % 2) - iv - 0.5
        cell = np.sin(iu * 12.9898 + iv * 78.233) * 43758.5453 % 1
        dd = np.hypot(fu * (0.85 + 0.3 * cell), fv * (1.15 - 0.3 * cell)) / (0.42 + 0.05 * cell)
        return z + (0.008 + 0.006 * cell) * np.sqrt(np.clip(1 - dd ** 2, 0, 1)) - 0.004 * (dd >= 1)
    P = np.c_[X.ravel(), Y.ravel(), np.zeros(X.size)]
    return z + (0.01 * rumore(P, 1.2, 3, 301) + 0.003 * rumore(P, 7, 3, 302)).reshape(sh)
def zq(x, y): return float(np.ravel(quota(x, y))[0])
Z0 = zq(0, -0.1)

# ---------------------------------------------------------------- facciata
TIPO_MUR = "pietre"
def front_uv(P, N):
    ax = np.abs(N[:, 0]) > np.abs(N[:, 1])
    return np.where(ax, P[:, 1] * np.sign(N[:, 0] + 1e-9) * -1 + 7.0 * np.sign(N[:, 0]), P[:, 0] * np.sign(N[:, 1] + 1e-9) + 3.0 * np.sign(N[:, 1])), P[:, 2]

rg_i = np.random.default_rng(SEME_P + 401)
PLACCHE = []                               # placche d'intonaco cadute: centro (x, z), raggi, forma
if FAC != "muro_di_pietra" and INTC:
    for _ in range(int(2 + 5 * INTC)):
        if rg_i.random() < 0.55: c = (rg_i.uniform(-LW / 2, LW / 2), Z0 + rg_i.uniform(0.05, 0.5))           # al piede (umidità)
        else: c = (rg_i.choice([-LW / 2 + 0.1, XD0 - 0.05, XD1 + 0.05, LW / 2 - 0.1]), Z0 + rg_i.uniform(0.6, 3.0))  # spigoli e stipiti
        PLACCHE.append((c, rg_i.uniform(0.08, 0.3), rg_i.uniform(0.06, 0.2), int(rg_i.integers(1, 999))))
def placca(P):
    """Peso delle placche cadute (1 = muratura scoperta), con l'orlo dell'intonaco rotto irregolare."""
    if not PLACCHE: return np.zeros(len(P)), np.zeros(len(P))
    m = np.zeros(len(P)); orlo = np.zeros(len(P))
    for (cx, cz), rx, rz, s in PLACCHE:
        q = np.hypot((P[:, 0] - cx) / rx, (P[:, 2] - cz) / rz) * (1 + 0.3 * G.rumore_v(P, 9, 3, s))
        m = np.maximum(m, 1 - smooth(0.92, 1.0, q)); orlo = np.maximum(orlo, smooth(0.8, 1.0, q) * (1 - smooth(1.0, 1.12, q)))
    return m, orlo
INT_SP = 0.02                               # spessore dell'intonaco

def muro_loc(P, N):
    front = (N[:, 1] < -0.6) | (np.abs(N[:, 0]) > 0.6)
    u, v = front_uv(P, N)
    d_m, *_ = G.rilievo_muratura(u, v, TIPO_MUR, 531, P)
    if FAC == "muro_di_pietra":
        return P + N * (d_m * front)[:, None]
    m, orlo = placca(P)
    d = 0.0035 * rumore(P, 3, 3, 532) + 0.0012 * rumore(P, 25, 2, 533)                              # intonaco tirato a mano
    d = np.where(m > 0.5, -INT_SP + d_m * 0.6, d + 0.002 * orlo)
    if FAC == "graticcio_intonacato": d = d - 0.012                                                    # le specchiature stanno dietro le travi
    return P + N * (d * front)[:, None]

def schizzi(P):
    """Schizzi della pioggia: fitti al piede, radi e a gocce più in alto, con l'orlo frastagliato."""
    h = 0.35 * (SCHIZ or 0) + 0.08
    fondo = smooth(h, 0.0, P[:, 2] - Z0 + 0.06 * rumore(P, 7, 3, 541))
    gocce = smooth(0.55, 0.8, rumore(P, 60, 2, 544)) * smooth(h * 1.8, h * 0.6, P[:, 2] - Z0)
    return np.clip(fondo * 0.8 + gocce * 0.5, 0, 1) * (0.55 + 0.45 * smooth(-0.4, 0.6, rumore(P, 5, 3, 545)))

RUGGINI = []                                # punti dei ferri murati: le colature partono da lì
def colature(P):
    if not RUGG or not RUGGINI: return np.zeros(len(P))
    out = np.zeros(len(P))
    for (x, z, w) in RUGGINI:
        dz = z - P[:, 2]; giu = (dz > 0) & (dz < 0.9 * RUGG + 0.2)
        larg = w * (1 - dz / (0.9 * RUGG + 0.2)).clip(0.15, 1)
        fil = 0.6 + 0.4 * smooth(-0.3, 0.5, G.rumore_v(np.c_[P[:, 0] * 1.0, P[:, 0] * 0, P[:, 2] * 0.15], 40, 2, int(x * 1000) % 997))
        out = np.maximum(out, giu * (1 - smooth(larg * 0.6, larg, np.abs(P[:, 0] - x))) * fil * np.clip(1 - dz / (0.9 * RUGG + 0.2), 0, 1) ** 0.5)
    return out * RUGG

def muro_col(P, N, c):
    front = (N[:, 1] < -0.6) | (np.abs(N[:, 0]) > 0.6)
    u, v = front_uv(P, N)
    d, g, key, jw = G.rilievo_muratura(u, v, TIPO_MUR, 531, P)
    cm = G.colore_muratura(c, g, key, jw, TIPO_MUR, P)
    if FAC == "muro_di_pietra": cc = cm
    else:
        m, orlo = placca(P)
        base = TIN["intonaco"] if FAC == "muro_intonacato" else mescola(np.repeat(TIN["intonaco"][None, :], len(P), 0), np.ones(len(P)), TIN["gesso"], 0.4)
        ci = np.repeat(np.asarray(base)[None, :], len(P), 0) if np.ndim(base) == 1 else base
        ci = mescola(ci, smooth(-0.3, 0.9, rumore(P, 2.0, 4, 542)), TIN["intonaco_scuro"], 0.45)        # macchie d'umido larghe e morbide
        dil = smooth(0.2, 0.9, rumore(np.c_[P[:, 0] * 6, P[:, 1], P[:, 2] * 0.35], 5, 3, 546)) * smooth(Z0 + HW - 1.6, Z0 + HW, P[:, 2])
        ci = mescola(ci, dil, TIN["intonaco_scuro"], 0.5)                                                   # dilavamenti dall'alto, a righe verticali
        ci = ci * (1 + 0.07 * rumore(P, 14, 3, 543) + 0.04 * rumore(P, 45, 2, 547))[:, None]                 # cazzuola e grana
        ci = mescola(ci, smooth(0.6, 1.0, orlo), np.minimum(ci * 1.12, 1).mean(0), 0.4)
        cc = np.where((m > 0.5)[:, None], cm, ci)
    cc = mescola(cc, schizzi(P), TIN["sporco_al_piede"], 0.55)
    cc = mescola(cc, colature(P) * front, TIN["colatura_ruggine"], 0.75)
    # sotto la porta il muro è più consumato e sporco dalle mani e dai fianchi di chi passa
    stip = smooth(0.15, 0.0, np.minimum(np.abs(P[:, 0] - XD0), np.abs(P[:, 0] - XD1))) * (P[:, 2] < Z0 + 1.6) * (P[:, 2] > Z0 + 0.7)
    return mescola(cc, stip * 0.6, TIN["sporco_al_piede"], 0.5)

# muro con il vano della porta (taglio esatto) e il fondo buio della bottega
bm = scatola(-LW / 2, LW / 2, 0.0, T, Z0 - 0.12, Z0 + HW)
vano = scatola(XD0, XD1, -0.05, T + 0.05, Z0 - 0.02, Z0 + HP)
bm = sottrai(bm, [vano])
oggetto("facciata", bm, PIE[0], vox=0.008, locale=muro_loc, extra=muro_col)
unisci("facciata", "suolo")
oggetto("bottega_buia", scatola(XD0 - 0.3, XD1 + 0.3, T, T + 0.04, Z0 - 0.02, Z0 + HP + 0.3), TIN["fuliggine"] * 0 + np.asarray(PIE[0]) * 0.12, vox=0.01)
unisci("bottega_buia", "facciata")
oggetto("pavimento_bottega", scatola(XD0 - 0.02, XD1 + 0.02, 0.06, T + 0.02, Z0 - 0.05, Z0 - 0.01), np.asarray(PIE[1]) * 0.35, vox=0.008)
unisci("pavimento_bottega", "facciata")
# soglia di pietra consumata al centro e architrave
def soglia_loc(P, N):
    su = N[:, 2] > 0.6
    P[:, 2] -= su * 0.012 * smooth(WP * 0.45, 0.0, np.abs(P[:, 0] - (XD0 + XD1) / 2)) * (VERN or 0.6)
    return P + N * (0.002 * rumore(P, 18, 3, 551))[:, None]
oggetto("soglia", scatola(XD0 - 0.08, XD1 + 0.08, -0.12, T * 0.6, Z0 - 0.04, Z0 + 0.03), PIE[2], vox=0.005, smusso=0.01, locale=soglia_loc,
        extra=lambda P, N, c: G.colore_muratura(c, *G.rilievo_muratura(P[:, 0] + 5, P[:, 1] * 3, "pietre", 552, P)[1:], "pietre", P))
unisci("soglia", "facciata")
if FAC == "graticcio_intonacato":
    # ossatura del graticcio: dormiente, ritti, traversi e saette in vista, 2 cm davanti all'intonaco
    rg = np.random.default_rng(SEME_P + 411); trav = []
    TINTA_TRAVI = ["trave_scura", "legno_grigio", "trave_scura", "catrame_scuro"][int(rg.integers(0, 4))]     # rovere ingrigito o trattato scuro
    def trave(nome, p0, p1, w=0.16):
        trav.append(nome); return legno_(nome, asta([(p0[0], -0.035, p0[1]), (p1[0], -0.035, p1[1])], w, 0.09, su=(0, -1, 0)), 0, vox=0.005, spig=0.004,
                                         extra=lambda P, N, c: mescola(mescola(mescola(c, np.ones(len(P)), TIN[TINTA_TRAVI], 0.75), smooth(0.3, 0.8, rumore(P * [1, 1, 0.3], 10, 3, 412)), TIN["legno_argentato"], 0.35), schizzi(P), TIN["sporco_al_piede"], 0.5))
    zb = Z0 + 0.45
    trave("dormiente", (-LW / 2, zb), (LW / 2, zb), 0.2)
    for k, x in enumerate([-LW / 2 + 0.09, XD0 - 0.08, XD1 + 0.08, LW / 2 - 0.09]):
        trave(f"ritto_{k + 1}", (x, Z0 + 0.02 if k in (1, 2) else zb), (x, Z0 + HW - 0.05))
    trave("architrave", (XD0 - 0.16, Z0 + HP + 0.08), (XD1 + 0.16, Z0 + HP + 0.08), 0.18)
    trave("traverso", (XD1 + 0.08, Z0 + 1.6), (LW / 2 - 0.09, Z0 + 1.6), 0.14)
    trave("saetta_1", (XD1 + 0.15, zb + 0.05), (LW / 2 - 0.15, Z0 + 1.55), 0.13)
    trave("saetta_2", (-LW / 2 + 0.15, Z0 + HW - 0.6), (XD0 - 0.15, Z0 + HP + 0.18), 0.13)
    trave("corrente", (-LW / 2, Z0 + HW - 0.1), (LW / 2, Z0 + HW - 0.1), 0.18)
    for t in trav: unisci(t, "facciata")
else:
    # stipiti e architrave di pietra squadrata (anche nel muro intonacato restano in vista)
    for k, x in enumerate((XD0 - 0.09, XD1 + 0.09)):
        oggetto(f"stipite_{k + 1}", scatola(x - 0.1, x + 0.1, -0.025, 0.22, Z0 + 0.02, Z0 + HP), PIE[1], vox=0.005, smusso=0.01,
                extra=lambda P, N, c: mescola(G.colore_muratura(c, *G.rilievo_muratura(P[:, 1] * 2 + 9, P[:, 2], "pietre", 561, P)[1:], "pietre", P), schizzi(P), TIN["sporco_al_piede"], 0.6),
                locale=lambda P, N: P + N * (0.003 * rumore(P, 15, 3, 562))[:, None])
        unisci(f"stipite_{k + 1}", "facciata", "soglia")
    oggetto("architrave", scatola(XD0 - 0.22, XD1 + 0.22, -0.03, 0.24, Z0 + HP - 0.005, Z0 + HP + 0.24), PIE[1], vox=0.005, smusso=0.012,
            extra=lambda P, N, c: G.colore_muratura(c, *G.rilievo_muratura(P[:, 0] + 2, P[:, 2] * 0.3, "pietre", 563, P)[1:], "pietre", P))
    unisci("architrave", "stipite_*")
# anta della porta socchiusa, di assi con le fasce di ferro
ANG_P = math.radians(float(RR.uniform(55, 80)))
XC = XD0 + 0.002
def anta_posa(P):
    Q = P.copy(); Q[:, 0] -= XC; Q[:, 1] -= 0.06
    c, s = math.cos(ANG_P), math.sin(ANG_P)
    x, y = Q[:, 0] * c - Q[:, 1] * s, Q[:, 0] * s + Q[:, 1] * c
    Q[:, 0], Q[:, 1] = x + XC, y + 0.06; return Q
na = 4; wa = (WP - 0.06) / na
bms = [scatola(XC + k * wa + 0.002, XC + (k + 1) * wa - 0.002, 0.06, 0.095, Z0 + 0.03, Z0 + HP - 0.03) for k in range(na)]
legno_("anta", fondi(bms), 2, vox=0.004, extra=lambda P, N, c: mescola(c, schizzi(P), TIN["sporco_al_piede"], 0.6),
       locale=lambda P, N: anta_posa(P))
ferro("fasce_anta", fondi([scatola(XC + 0.02, XC + WP * 0.85, 0.094, 0.101, Z0 + z, Z0 + z + 0.045) for z in (0.3, HP - 0.4)]), locale=lambda P, N: anta_posa(P))
unisci("anta", "facciata"); unisci("fasce_anta", "anta")

# ---------------------------------------------------------------- pittura dell'insegna: figura del mestiere in (s, t) ∈ [-1, 1]
def _seg(s, t, a, b, w):
    a = np.asarray(a); b = np.asarray(b); d = b - a; L2 = float(d @ d)
    h = np.clip(((s - a[0]) * d[0] + (t - a[1]) * d[1]) / L2, 0, 1)
    return np.hypot(s - a[0] - h * d[0], t - a[1] - h * d[1]) - w
def _box(s, t, c, h):
    q = np.maximum(np.abs(s - c[0]) - h[0], np.abs(t - c[1]) - h[1]); return q
def _cer(s, t, c, r): return np.hypot(s - c[0], t - c[1]) - r
def _anello(s, t, c, r, w): return np.abs(np.hypot(s - c[0], t - c[1]) - r) - w
def figura(s, t, mes=None):
    """Distanza con segno dalla sagoma della figura (< 0 dentro): il segno del mestiere dipinto o inciso."""
    mes = mes or MES
    if mes == "taverna":         # boccale con la schiuma
        d = _box(s, t, (-0.1, -0.15), (0.32, 0.45)); d = np.minimum(d, _anello(s, t, (0.3, -0.1), 0.22, 0.06))
        return np.minimum(d, np.minimum.reduce([_cer(s, t, (x, 0.35), 0.16) for x in (-0.3, -0.08, 0.14)]))
    if mes == "fornaio":         # ciambella intrecciata
        return np.minimum.reduce([_anello(s, t, (-0.28, 0.12), 0.3, 0.07), _anello(s, t, (0.28, 0.12), 0.3, 0.07), _anello(s, t, (0.0, -0.05), 0.55, 0.07)])
    if mes == "calzolaio":       # stivale
        return np.minimum.reduce([_box(s, t, (-0.1, 0.2), (0.22, 0.5)), _box(s, t, (0.12, -0.42), (0.44, 0.14)), _cer(s, t, (0.5, -0.38), 0.14)])
    if mes == "fabbro":          # chiave
        return np.minimum.reduce([_anello(s, t, (-0.5, 0.0), 0.22, 0.07), _seg(s, t, (-0.28, 0.0), (0.6, 0.0), 0.06), _box(s, t, (0.5, -0.15), (0.06, 0.15)), _box(s, t, (0.35, -0.12), (0.05, 0.12))])
    if mes == "sarto":           # forbici aperte
        return np.minimum.reduce([_seg(s, t, (-0.2, -0.3), (0.6, 0.55), 0.06), _seg(s, t, (-0.2, 0.3), (0.6, -0.55), 0.06), _anello(s, t, (-0.42, -0.42), 0.17, 0.05), _anello(s, t, (-0.42, 0.42), 0.17, 0.05)])
    if mes == "speziale":        # mortaio col pestello
        return np.minimum.reduce([np.maximum(_cer(s, t, (0.0, 0.0), 0.5), t - 0.05), _box(s, t, (0.0, -0.55), (0.28, 0.06)), _seg(s, t, (0.05, -0.05), (0.45, 0.6), 0.07)])
    if mes == "bottaio":         # botte coricata: sagoma panciuta, i cerchi come righe di fondo, il cocchiume
        d = np.maximum(_box(s, t, (0, 0), (0.62, 0.42)), np.hypot(s / 0.7, t / 0.5) - 1.0 + 0.0)
        for h_ in (-0.48, -0.3, 0.3, 0.48): d = np.maximum(d, -(np.abs(s - h_) - 0.025))
        return np.maximum(d, -_cer(s, t, (0.0, 0.3), 0.045))
    if mes == "taverna_grappolo":
        return np.minimum.reduce([_cer(s, t, (x, y), 0.13) for x, y in ((-0.2, 0.2), (0.05, 0.2), (0.3, 0.2), (-0.08, -0.02), (0.18, -0.02), (0.05, -0.24))] + [_seg(s, t, (0.05, 0.3), (0.15, 0.6), 0.04)])
    if mes == "barbiere":        # bacile con l'incavo e il rasoio
        return np.minimum(np.maximum(np.maximum(_cer(s, t, (0, 0.2), 0.6), -t + 0.2 - 0.0), -_cer(s, t, (0, 0.2), 0.22)), _seg(s, t, (-0.5, -0.5), (0.4, -0.3), 0.05))
    return _cer(s, t, (0, 0), 0.4)

def scritta(s, t, larga, seme):
    """Righe di lettere dipinte ai lati della figura sulle tavole larghe: minuscole gotiche approssimate (i, n, u, m, o, l, p, e),
    fatte di aste con le grazie, legature in alto o in basso, ascendenti, discendenti e puntini; parole separate da spazi."""
    if larga < 1.6: return np.zeros(len(s), bool)
    lim0 = larga * 1.18 - 1.25 - 0.3
    if seme >= 0:      # due righe: a destra e a sinistra della figura, lette da sinistra a destra
        return scritta(s - 1.25, t, larga, -seme - 1) | scritta(s + 1.25 + lim0, t, larga, -seme - 2)
    rg = np.random.default_rng(-seme)
    FORME = {"i": (1, ""), "n": (2, "a"), "u": (2, "b"), "m": (3, "a"), "o": (2, "ab"), "l": (1, "L"), "p": (2, "aP"), "e": (2, "ae")}
    seq = []
    for _ in range(3):
        for _ in range(int(rg.integers(3, 7))): seq.append(str(rg.choice(list(FORME))))
        seq.append(" ")
    LAR = {"i": 0.5, "l": 0.5, "m": 1.5, " ": 0.8}
    w = np.array([LAR.get(c, 1.0) for c in seq]) * 0.16; o = np.r_[0.0, np.cumsum(w)]
    x = s; lim = min(lim0, o[-1])
    k = np.clip(np.searchsorted(o, x) - 1, 0, len(seq) - 1); fx = (x - o[k]) / w[k]
    out = np.zeros(len(s), bool); xh = 0.3
    for j, c in enumerate(seq):
        if c == " ": continue
        m = (k == j) & (x > 0) & (x < lim)
        if not m.any(): continue
        n_, seg = FORME[c]; f = fx[m]; tt = t[m]; r = np.zeros(m.sum(), bool)
        for q in range(n_):
            xc = (q + 0.5) / n_ * 0.8 + 0.1
            alto_ = xh + (0.22 if ("L" in seg) else 0.0); basso_ = -xh - (0.22 if ("P" in seg and q == 0) else 0.0)
            hw = 0.026 / w[j]
            r |= (np.abs(f - xc) < hw) & (tt < alto_) & (tt > basso_)
            r |= (np.abs(f - xc + hw * 0.6) < hw * 1.5) & (np.abs(tt - basso_ - 0.02) < 0.035)                   # grazia
            r |= (np.abs(f - xc - hw * 0.4) < hw * 1.3) & (np.abs(tt - alto_ + 0.03) < 0.04) & (tt < alto_)      # testa a losanga
        if "a" in seg: r |= (f > 0.12) & (f < 0.88) & (np.abs(tt - xh + 0.03) < 0.04)
        if "b" in seg: r |= (f > 0.12) & (f < 0.88) & (np.abs(tt + xh - 0.03) < 0.04)
        if "e" in seg: r |= (f > 0.12) & (f < 0.88) & (np.abs(tt - 0.02) < 0.035)
        if c == "i": r |= (np.abs(f - 0.5) < 0.12) & (np.abs(tt - xh - 0.14) < 0.05)
        out[np.where(m)[0][r]] = True
    return out

def pittura(s, t, P, N, c, davanti, bordo, fessura, larga=1.0):
    """Colore della faccia dipinta: fondo, cornice, figura; sbiadita e scrostata a squame dai bordi e dalle fessure."""
    nudo = c if N is None else mescola(c, np.ones(len(P)), TIN["legno_argentato"], 0.55)
    if FIN == "legno_nudo_inciso":
        cc = mescola(nudo, ((figura(s, t) < 0.0) | scritta(s, t, larga, SEME_P + 7)) * davanti, TIN["legno_bruciato_inciso"], 0.85)
        return mescola(cc, (np.abs(bordo - 0.06) < 0.015) * davanti, TIN["legno_bruciato_inciso"], 0.7)
    cc = np.repeat(np.asarray(FONDO)[None, :], len(P), 0)
    cc = mescola(cc, (np.abs(bordo - 0.07) < 0.025).astype(float), CORNICE, 0.95)
    cc = mescola(cc, (figura(s, t) < 0.0).astype(float), FIGURA, 0.95)
    cc = mescola(cc, scritta(s, t, larga, SEME_P + 7).astype(float), FIGURA, 0.9)
    cc = cc * (1 + 0.05 * rumore(P, 30, 2, 571))[:, None]                    # pennellate
    if VERN:
        cc = mescola(cc, np.full(len(P), 0.55 * VERN), np.minimum(np.asarray(FONDO) * 0.6 + 0.35, 1), 1.0)       # sbiadita dal sole
        # squame dal bordo netto: la vernice salta a scaglie di 0,5-2 cm, più fitte ai bordi e lungo le fessure
        f = 0.6 * rumore(P, 7, 3, 572) + 0.55 * rumore(P, 55, 2, 573) + 1.1 * smooth(0.12, 0.0, bordo) + 1.0 * fessura - 1.3 * (1 - VERN)
        sq = smooth(0.62, 0.68, f)
        ombra = smooth(0.55, 0.62, f) * (1 - sq)                                    # orlo della scaglia sollevato e sporco
        nudo_ = nudo if np.ndim(nudo) > 1 else np.repeat(np.asarray(nudo)[None, :], len(P), 0)
        cc = cc * (1 - 0.35 * ombra)[:, None]
        cc = cc * (1 - sq)[:, None] + nudo_ * sq[:, None]
    return np.where((davanti > 0.5)[:, None], cc, nudo)

# ---------------------------------------------------------------- pittura su un'immagine
# I colori dei vertici seguono la maglia: con lo sfoltimento del set una figura dipinta diventa una macchia. La pittura
# delle insegne va quindi in un'immagine (fronte e retro affiancati) con coordinate (u, v) per ogni angolo di faccia.
def _srgb(c): c = np.clip(c, 0, 1); return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)
def dipinto_su_immagine(nome, uv_fn, img, ruvido=0.75):
    """Dopo il montaggio: (u, v) per angolo di faccia da uv_fn(P mondo, N mondo), immagine img (h, w, 3) lineare,
    materiale con la sola immagine; si tolgono i colori dei vertici (nel glTF moltiplicherebbero l'immagine)."""
    def fai():
        o = next(o for o in legno.pezzi if o.name == nome); me = o.data
        P = np.array([v.co[:] for v in me.vertices]); NF = np.array([p.normal[:] for p in me.polygons])
        li = np.zeros(len(me.loops), int); me.loops.foreach_get("vertex_index", li)
        lp = np.zeros(len(me.loops), int)
        for p in me.polygons: lp[p.loop_start:p.loop_start + p.loop_total] = p.index
        u, v = uv_fn(P[li], NF[lp])
        uvl = me.uv_layers.new(name="pittura"); uvl.data.foreach_set("uv", np.c_[u, v].astype(np.float32).ravel())
        h, w = img.shape[:2]
        im = bpy.data.images.new(f"pittura_{nome}", w, h, alpha=False)
        im.pixels.foreach_set(np.concatenate([_srgb(img), np.ones((h, w, 1))], 2).astype(np.float32).ravel()); im.pack()
        mt = bpy.data.materials.new(f"pittura_{nome}"); mt.use_nodes = True
        bs = mt.node_tree.nodes["Principled BSDF"]; tx = mt.node_tree.nodes.new("ShaderNodeTexImage"); tx.image = im
        mt.node_tree.links.new(tx.outputs["Color"], bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = ruvido
        me.materials.clear(); me.materials.append(mt)
        for a in list(me.color_attributes): me.color_attributes.remove(a)
    dopo("montaggio", fai)

def legno_immagine(A, B, seme):
    """Legno ingrigito d'insegna in (a, b) metri: venatura lungo le assi (b), toni per asse."""
    P = np.c_[A.ravel(), B.ravel(), np.zeros(A.size)]
    vena = G.rumore_v(np.c_[P[:, 0] * 30, P[:, 1] * 1.5, P[:, 2]], 2, 4, seme)
    c = mescola(np.repeat(TIN["legno_quercia"][None, :], len(P), 0), np.full(len(P), 0.6), TIN["legno_argentato"], 1.0)
    c = c * (1 + 0.12 * vena + 0.05 * G.rumore_v(P, 40, 2, seme + 1))[:, None]
    return mescola(c, smooth(0.5, 0.9, vena), TIN["trave_scura"], 0.35)

# ---------------------------------------------------------------- tavola dell'insegna (assi verticali, due traverse dietro)
def contorno(sag, W, H):
    """Contorno convesso come funzioni alto(a), basso(a) per a ∈ [-W/2, W/2]."""
    if sag == "tonda":
        r = W / 2; return (lambda a: np.sqrt(np.clip(r * r - a * a, 0, None))), (lambda a: -np.sqrt(np.clip(r * r - a * a, 0, None))), W
    if sag == "arcuata_in_alto":
        f = H * 0.18; return (lambda a: H / 2 - f + f * np.sqrt(np.clip(1 - (2 * a / W) ** 2, 0, 1))), (lambda a: -H / 2 + 0 * a), H
    if sag == "a_scudo":
        return (lambda a: H / 2 + 0 * a), (lambda a: -H / 2 + 0.45 * H * (1 - np.sqrt(np.clip(1 - (2 * a / W) ** 2, 0, 1))) ** 0.9 * 1.0 + 0 * a), H
    return (lambda a: H / 2 + 0 * a), (lambda a: -H / 2 + 0 * a), H

def tavola(nome, W, H, sag, a_mondo, nassi=None, spess=0.024, traverse=True, dipinta_dietro=False):
    """Tavola dipinta in coordinate locali (a larghezza, b altezza, c spessore: c = 0 la faccia davanti);
    a_mondo(P_locale) → P nel mondo. Torna (nome, funzione che porta un punto locale nel mondo)."""
    alto, basso, _ = contorno(sag, W, H)
    n = nassi or R.scelta("assi_insegna"); w = W / n; bms = []
    for k in range(n):
        a0, a1 = -W / 2 + k * w + 0.0015, -W / 2 + (k + 1) * w - 0.0015
        A = np.linspace(a0, a1, 10)
        pts = [(a, float(basso(a))) for a in A] + [(a, float(alto(a))) for a in A[::-1]]
        bms.append(prisma(pts, 0.0, spess))
    if traverse:
        for bz in (-H * 0.28, H * 0.28):
            aa = np.linspace(-W / 2 + 0.03, W / 2 - 0.03, 9)
            ok = [a for a in aa if basso(a) < bz - 0.03 and alto(a) > bz + 0.03]
            if len(ok) >= 2: bms.append(prisma([(ok[0], bz - 0.03), (ok[-1], bz - 0.03), (ok[-1], bz + 0.03), (ok[0], bz + 0.03)], spess - 0.001, spess + 0.018))
    rg = np.random.default_rng(SEME_P + 581)
    cupo = [float(rg.uniform(0.4, 1.0)) for _ in range(n)]
    def loc(P, N):
        a, b, c = P[:, 0], P[:, 1], P[:, 2]
        k = np.clip(np.floor((a + W / 2) / w), 0, n - 1).astype(int); ac = -W / 2 + (k + 0.5) * w
        if FIN == "legno_nudo_inciso":                                                                     # figura incisa a sgorbia, 3 mm
            m_ = min(W, H) / 2; ss, tt = a / m_ * 1.18, b / m_ * 1.18
            inc = np.maximum(1 - smooth(-0.03, 0.0, figura(ss, tt)), scritta(ss, tt, W / max(min(W, H), 1e-3), SEME_P + 7).astype(float))
            c = c + 0.003 * inc * (c < spess * 0.5)
        if IMB: c = c + 0.006 * IMB * np.asarray(cupo)[k] * (((a - ac) / (w / 2)) ** 2 - 0.3)          # imbarcamento di traverso
        Q = np.c_[a, b, c]
        return a_mondo(Q)
    a_locale = A_LOC[nome]
    # immagine: a sinistra la faccia davanti (c = 0), a destra il retro visto da dietro
    RES = 768; aa, bb = np.meshgrid(np.linspace(-W / 2, W / 2, RES), np.linspace(-H / 2, H / 2, int(RES * H / W) if W >= H else RES), indexing="xy")
    if W < H: aa, bb = np.meshgrid(np.linspace(-W / 2, W / 2, int(RES * W / H)), np.linspace(-H / 2, H / 2, RES), indexing="xy")
    def faccia(retro):
        A_ = -aa if retro else aa
        Pn = np.c_[A_.ravel(), bb.ravel(), np.zeros(aa.size) + (0.5 if retro else 0.0)]
        m_ = min(W, H) / 2; s_ = A_.ravel() / m_ * 1.18; t_ = bb.ravel() / m_ * 1.18
        bordo = np.minimum.reduce([A_.ravel() + W / 2, W / 2 - A_.ravel(), bb.ravel() - basso(A_.ravel()), alto(A_.ravel()) - bb.ravel()]) / max(W, H)
        kk = np.clip(np.floor((A_.ravel() + W / 2) / w), 0, n - 1)
        fess = smooth(0.012, 0.0, np.minimum(A_.ravel() - (-W / 2 + kk * w), (-W / 2 + (kk + 1) * w) - A_.ravel()))
        cw = legno_immagine(A_, bb, SEME_P + 11 + int(retro))
        dip = np.ones(aa.size) if (not retro or dipinta_dietro) else np.zeros(aa.size)
        cc = pittura(s_, t_, Pn, None, cw, dip, bordo, fess, larga=W / max(min(W, H), 1e-3))
        cc = mescola(cc, fess > 0.85, TIN["trave_scura"] * 0.5, 0.8)                  # fessure fra le assi in ombra
        return cc.reshape(aa.shape + (3,))
    img = np.concatenate([faccia(False), faccia(True)], 1)                               # la riga 0 dell'immagine è in basso, come b
    def uv_fn(P, N):
        Q = a_locale(P); Qn = a_locale(P + N * 0.01) - Q
        dietro = Qn[:, 2] > 0.3
        uu = np.clip((Q[:, 0] + W / 2) / W, 0.001, 0.999); vv = np.clip((Q[:, 1] + H / 2) / H, 0.001, 0.999)
        uu = np.where(dietro, 0.5 + (1 - uu) * 0.5, uu * 0.5)
        return uu, vv
    def col(P, N, cc): return cc
    legno_(nome, fondi(bms), 1, vox=0.0035, locale=loc, extra=col, smusso=0.002)
    dipinto_su_immagine(nome, uv_fn, img)
    return nome

A_LOC = {}
def cornice_perp(yc, zc, x0=None):
    """Tavola perpendicolare al muro: a → -y, b → z, c → x (spessore centrato su XS)."""
    x0 = XS - 0.012 if x0 is None else x0
    def fw(Q): return np.c_[x0 + Q[:, 2], yc - Q[:, 0], zc + Q[:, 1]]
    def fl(P): return np.c_[yc - P[:, 1], P[:, 2] - zc, P[:, 0] - x0]
    return fw, fl
def cornice_muro(xc, zc, y0=-0.03):
    """Tavola sul muro: a → x, b → z, c → +y (la faccia dipinta guarda la strada)."""
    def fw(Q): return np.c_[xc + Q[:, 0], y0 + Q[:, 2], zc + Q[:, 1]]
    def fl(P): return np.c_[P[:, 0] - xc, P[:, 2] - zc, P[:, 1] - y0]
    return fw, fl

def ruota_yz(P, perno, ang):
    """Rotazione nel piano della tavola (attorno all'asse x) sul perno: l'insegna che pende da una catena sola."""
    if not ang: return P
    c, s = math.cos(ang), math.sin(ang); Q = P.copy()
    y, z = Q[:, 1] - perno[1], Q[:, 2] - perno[2]
    Q[:, 1], Q[:, 2] = perno[1] + y * c - z * s, perno[2] + y * s + z * c; return Q

# ---------------------------------------------------------------- catene, anelli, corde
def maglia(c, asse_lungo, ruotata, L=0.045, W=0.026, r=0.0045):
    """Una maglia ovale di ferro forgiato: anello allungato lungo z, piano xz o yz a maglie alterne."""
    th = np.linspace(0, 2 * math.pi, 26, endpoint=False)
    x = (W / 2 - r) * np.cos(th); z = (L / 2 - r) * np.sin(th) * 1.0 + np.sign(np.sin(th)) * 0.0
    pts = np.c_[x, 0 * x, z] if not ruotata else np.c_[0 * x, x, z]
    pts = np.r_[pts, pts[:1]] + np.asarray(c)
    return tubo(pts, r, 8)
def catena(nome, p_alto, p_basso, n=None):
    """Catenella da p_alto a p_basso (quasi verticale): maglie alterne che si infilano l'una nell'altra."""
    p0, p1 = np.asarray(p_alto, float), np.asarray(p_basso, float); Lt = np.linalg.norm(p1 - p0)
    n = n or max(2, int(round(Lt / 0.034))); bms = []
    for k in range(n):
        t = (k + 0.5) / n; c = p0 + (p1 - p0) * t
        bms.append(maglia(c, None, k % 2 == 1, L=max(0.04, Lt / n + 0.012)))
    return ferro(nome, fondi(bms), vox=0.0016)
def anelli(nome, p_alto, p_basso):
    """Due anelli grandi infilati (al posto della catena): occhio sotto il braccio, anello, occhio sulla tavola."""
    p0, p1 = np.asarray(p_alto, float), np.asarray(p_basso, float); L = np.linalg.norm(p1 - p0)
    bms = [maglia(p0 + (p1 - p0) * 0.3, None, False, L=L * 0.62, W=0.05, r=0.005), maglia(p0 + (p1 - p0) * 0.72, None, True, L=L * 0.56, W=0.045, r=0.005)]
    return ferro(nome, fondi(bms), vox=0.0016)
def corda(nome, p_alto, p_basso):
    p0, p1 = np.asarray(p_alto, float), np.asarray(p_basso, float)
    pts = [p0 + (p1 - p0) * t + np.array([0.004 * math.sin(t * 9), 0, 0]) for t in np.linspace(0, 1, 12)]
    oggetto(nome, tubo(pts, 0.0065, 8), TIN["corda"], vox=0.002,
            extra=lambda P, N, c: mescola(c, smooth(0.3, 0.7, np.sin((P[:, 2] * 260 + np.arctan2(P[:, 1] - p0[1], P[:, 0] - p0[0]) * 2))), TIN["corda"] * 0.7, 0.5))
    return nome
def attacco(nome, p_alto, p_basso, modo=None):
    modo = modo or APP
    if modo == "anelli_di_ferro": return anelli(nome, p_alto, p_basso)
    if modo == "corde": return corda(nome, p_alto, p_basso)
    return catena(nome, p_alto, p_basso, R.scelta("maglie_catena") if np.linalg.norm(np.subtract(p_basso, p_alto)) < 0.25 else None)
def occhiello(nome, c, piano="yz", r=0.016):
    """Occhio di ferro (vite ad anello o staffa) da cui pende l'attacco."""
    th = np.linspace(0, 2 * math.pi, 22); c = np.asarray(c, float)
    pts = np.c_[0 * th, r * np.cos(th), r * np.sin(th)] if piano == "yz" else np.c_[r * np.cos(th), 0 * th, r * np.sin(th)]
    return ferro(nome, tubo(pts + c, 0.004, 7), vox=0.0015)

# ---------------------------------------------------------------- sostegno
ZB = Z0 + ALT; BRACCIO = None; GANCI = []        # quota del braccio; punti di aggancio sotto il braccio (y)
if TIPO == "tavola_sull_architrave": SOS = "chiodi_sul_muro"
if SOS == "braccio_di_ferro_battuto":
    s = 0.022
    ferro("piastra", scatola(XS - 0.035, XS + 0.035, YF - 0.012, YF + 0.002, ZB - 0.55, ZB + 0.06), vox=0.002); unisci("piastra", "facciata" if YF == 0 else "ritto_*")
    ferro("grappe", fondi([sfera((XS, YF - 0.014, z), 0.012, (1, 0.6, 1), 1) for z in (ZB - 0.5, ZB - 0.2, ZB + 0.02)]), vox=0.0015); unisci("grappe", "piastra")
    RUGGINI += [(XS, ZB - 0.55, 0.05), (XS, ZB - 0.5, 0.03)]
    ferro("braccio", asta([(XS, YF - 0.01, ZB), (XS, -SP, ZB)], s, s), vox=0.002); unisci("braccio", "piastra")
    ferro("tirante", asta([(XS, YF - 0.01, ZB - 0.48), (XS, -SP * 0.62, ZB - 0.005)], 0.016, 0.016), vox=0.002); unisci("tirante", "piastra", "braccio")
    # voluta: spirale nel triangolo fra braccio e tirante, e ricciolo in punta
    th = np.linspace(0, 2.6 * math.pi, 90); r = 0.11 * (1 - th / (3.2 * math.pi)); cy, cz = -0.2, ZB - 0.135
    pts = np.c_[np.full(90, XS), cy + r * np.cos(th + 1.57), cz + r * np.sin(th + 1.57)]
    pts = np.r_[[[XS, cy, ZB - 0.005]], pts]
    ferro("voluta", tubo(pts, 0.006, 8), vox=0.0016); unisci("voluta", "braccio")
    ph = np.linspace(0, 1.8 * math.pi, 40); r0_ = 0.045; r = r0_ * (1 - ph / (2.4 * math.pi))
    ferro("ricciolo", tubo(np.c_[np.full(40, XS), -SP + 0.008 - r * np.sin(ph), ZB + r0_ - r * np.cos(ph)], 0.007, 8), vox=0.0016)
    unisci("ricciolo", "braccio")
    BRACCIO = "braccio"; ZG = ZB - s / 2
    difetto("sostegno", "braccio di ferro battuto con tirante, voluta e ricciolo in punta, murato con la piastra e le grappe", "sostegno della scheda delle variabili")
elif SOS == "braccio_di_legno_con_saetta":
    legno_("tavola_muro", scatola(XS - 0.11, XS + 0.11, YF - 0.035, YF + 0.003, ZB - 0.7, ZB + 0.18), 2, vox=0.004); unisci("tavola_muro", "facciata" if YF == 0 else "ritto_*")
    ferro("chiodi_tavola", fondi([scatola(XS + dx - 0.009, XS + dx + 0.009, YF - 0.041, YF - 0.033, z - 0.009, z + 0.009) for dx in (-0.06, 0.06) for z in (ZB - 0.62, ZB + 0.1)]), vox=0.0015)
    unisci("chiodi_tavola", "tavola_muro"); RUGGINI += [(XS - 0.06, ZB - 0.62, 0.02), (XS + 0.06, ZB - 0.62, 0.02)]
    hb = 0.11
    if TIPO == "frasca_alla_pertica":
        # pertica: palo tondo e scortecciato, che sale un poco verso la strada
        Lp = SP + 0.7; inc = math.radians(float(RR.uniform(8, 22)))
        pend = (XS, YF - 0.03, ZB); punta = (XS, YF - 0.03 - Lp * math.cos(inc), ZB + Lp * math.sin(inc))
        legno_("pertica", asta([pend, punta], 0.075, 0.075, 0.05, 0.05, tondo=True, n_t=12), 1, vox=0.004,
               extra=lambda P, N, c: mescola(c, smooth(0.5, 0.75, rumore(P * [1, 0.2, 1], 9, 3, 41)), TIN["corteccia"], 0.7))
        unisci("pertica", "tavola_muro")
        legno_("saetta", asta([(XS, YF - 0.03, ZB - 0.6), (XS, YF - 0.03 - Lp * 0.45 * math.cos(inc), ZB + Lp * 0.45 * math.sin(inc) - 0.03)], 0.06, 0.06, tondo=True), 1, vox=0.004)
        unisci("saetta", "tavola_muro", "pertica"); BRACCIO = "pertica"; PUNTA = np.array(punta)
        difetto("sostegno", f"pertica tonda scortecciata che sale di {math.degrees(inc):.0f}° verso la strada, con la saetta", "la pertica della birra (ale-stake)")
    else:
        legno_("braccio", asta([(XS, YF - 0.03, ZB + hb / 2), (XS, -SP, ZB + hb / 2)], 0.085, hb), 1, vox=0.004); unisci("braccio", "tavola_muro")
        legno_("saetta", asta([(XS, YF - 0.03, ZB - 0.62), (XS, -SP * 0.55, ZB + 0.01)], 0.07, 0.07), 1, vox=0.004); unisci("saetta", "tavola_muro", "braccio")
        BRACCIO = "braccio"; ZG = ZB
        difetto("sostegno", "trave sporgente con la saetta, inchiodata a una tavola sul muro", "sostegno della scheda delle variabili")
else:
    BRACCIO = None
    difetto("sostegno", "senza braccio: l'insegna sta sul muro", "sostegno della scheda delle variabili")

# ---------------------------------------------------------------- l'insegna
ANG_ROT = 0.0
if TIPO == "cartello_appeso" and BRACCIO:
    H = WI * float(RR.uniform(0.62, 0.85)) if SAG != "tonda" else WI
    alto_, basso_, _ = contorno(SAG, WI, H)
    yc = -SP + WI / 2 + 0.06; lc = 0.12 if APP != "anelli_di_ferro" else 0.1
    zc = ZG - lc - H / 2 - 0.008
    att = [yc + WI * 0.34, yc - WI * 0.34]                       # punti di aggancio (verso il muro, verso la strada)
    fw0, fl0 = cornice_perp(yc, zc)
    occhi0 = [fw0(np.array([[yc - y, float(alto_(yc - y)) + 0.006, 0.012]]))[0] for y in att]
    resta = int(RR.integers(0, 2)) if ROTTA else None
    perno = occhi0[resta] if ROTTA else np.array([XS, yc, zc])
    if ROTTA:
        dy, dz = yc - perno[1], zc - perno[2]
        ANG_ROT = math.atan(dy / dz)
    def fw(Q): return ruota_yz(fw0(Q), perno, ANG_ROT)
    def fl(P): return fl0(ruota_yz(P, perno, -ANG_ROT))
    A_LOC["insegna"] = fl
    tavola("insegna", WI, H, SAG, fw, traverse=False, dipinta_dietro=True)
    for k, y in enumerate(att):
        pe = ruota_yz(occhi0[k][None, :], perno, ANG_ROT)[0]
        occhiello(f"occhio_tavola_{k + 1}", pe, "yz"); unisci(f"occhio_tavola_{k + 1}", "insegna")
        occhiello(f"gancio_{k + 1}", (XS, y, ZG - 0.012), "yz"); unisci(f"gancio_{k + 1}", BRACCIO)
        if ROTTA and k != resta:
            # attacco rotto: due o tre maglie che pendono dal gancio, l'occhio della tavola resta vuoto
            nm = catena("catena_rotta", (XS, y, ZG - 0.026), (XS, y, ZG - 0.026 - 0.07)) if APP != "corde" else corda("corda_rotta", (XS, y, ZG - 0.026), (XS, y + 0.01, ZG - 0.09))
            unisci(nm, f"gancio_{k + 1}")
        else:
            nm = attacco(f"attacco_{k + 1}", (XS, y, ZG - 0.026), pe + np.array([0, 0, 0.014])); unisci(nm, f"gancio_{k + 1}", f"occhio_tavola_{k + 1}")
    if ROTTA: difetto("insegna", f"un attacco ha ceduto: la tavola pende di {abs(math.degrees(ANG_ROT)):.0f}° dall'altro, il pezzo rotto resta al gancio", R.dati["segni"]["catena_rotta"]["motivo"])
    difetto("insegna", f"tavola {SAG.replace('_', ' ')} larga {WI:.2f} m, dipinta sulle due facce col segno del {MES}", "tipo della scheda delle variabili")
elif TIPO in ("cartello_appeso", "tavola_sull_architrave"):
    # sul muro: sopra l'architrave o accanto alla porta, appesa a due chiodi (cartello) o inchiodata (tavola)
    if TIPO == "tavola_sull_architrave":
        W_ = min(WP + 0.3, max(WI * 1.6, 0.9)); H_ = W_ * float(RR.uniform(0.3, 0.42)); xc = (XD0 + XD1) / 2; zc = Z0 + HP + 0.24 + 0.06 + H_ / 2
    else:
        W_ = WI; H_ = WI * 0.75 if SAG != "tonda" else WI; xc = XS; zc = Z0 + max(ALT - 0.4, HP * 0.9)
    YB = (YF if FAC == "graticcio_intonacato" else 0.0) - (0.03 if TIPO == "cartello_appeso" else 0.0)
    y0 = YB - 0.024
    def fw2(Q): return np.c_[xc + Q[:, 0], y0 + Q[:, 2], zc + Q[:, 1]]           # la faccia dipinta (c = 0) davanti, verso la strada
    def fl2(P): return np.c_[P[:, 0] - xc, P[:, 2] - zc, P[:, 1] - y0]
    A_LOC["insegna"] = fl2
    tavola("insegna", W_, H_, SAG, fw2, traverse=False)
    if TIPO == "tavola_sull_architrave": unisci("insegna", "facciata" if FAC != "graticcio_intonacato" else "ritto_*")   # il cartello appeso pende dai chiodi, staccato dal muro
    if TIPO == "tavola_sull_architrave":
        ferro("chiodi_insegna", fondi([scatola(xc + sx * (W_ / 2 - 0.04) - 0.008, xc + sx * (W_ / 2 - 0.04) + 0.008, y0 - 0.009, y0 + 0.002, zc + sz * H_ * 0.3 - 0.008, zc + sz * H_ * 0.3 + 0.008) for sx in (-1, 1) for sz in (-1, 1)]), vox=0.0015)
        unisci("chiodi_insegna", "insegna"); RUGGINI += [(xc + sx * (W_ / 2 - 0.04), zc - H_ * 0.3, 0.015) for sx in (-1, 1)]
        difetto("insegna", f"asse dipinta lunga {W_:.2f} m inchiodata sopra l'architrave", "tipo della scheda delle variabili")
    else:
        for k, sx in enumerate((-1, 1)):
            xn = xc + sx * W_ * 0.3
            yw = YF; zn = zc + H_ / 2 + 0.1                                             # chiodo a occhio piantato nella faccia (muro o trave del graticcio)
            ferro(f"chiodo_{k + 1}", fondi([asta([(xn, 0.02, zn - 0.012), (xn, yw - 0.055, zn + 0.004)], 0.012, 0.012, passo=0.01),
                                            scatola(xn - 0.018, xn + 0.018, -0.005, 0.003, zn - 0.026, zn + 0.008)]), vox=0.0015)
            unisci(f"chiodo_{k + 1}", "facciata")                                   # la rosetta sta sull'intonaco o sul muro (y = 0)
            ya = yw - 0.04; za = zn - 0.012 + 0.016 * ((0.02 - ya) / (0.075 - yw)) - 0.024                # occhio appeso al chiodo, a cavallo del gambo
            occhiello(f"occhio_chiodo_{k + 1}", (xn, ya, za), "xz"); unisci(f"occhio_chiodo_{k + 1}", f"chiodo_{k + 1}")
            occhiello(f"occhio_tavola_{k + 1}", (xn, y0 + 0.012, zc + float(contorno(SAG, W_, H_)[0](xn - xc)) + 0.006), "xz"); unisci(f"occhio_tavola_{k + 1}", "insegna")
            nm = attacco(f"attacco_{k + 1}", (xn, ya, za - 0.014), (xn, y0 + 0.012, zc + float(contorno(SAG, W_, H_)[0](xn - xc)) + 0.02), APP)
            unisci(nm, f"occhio_chiodo_{k + 1}", f"occhio_tavola_{k + 1}"); RUGGINI.append((xn, zn - 0.01, 0.02))
        difetto("insegna", f"tavola {SAG.replace('_', ' ')} appesa al muro a due chiodi", "senza braccio (scheda delle variabili)")

elif TIPO == "oggetto_simbolo":
    yc = -SP + 0.3; zt = ZG - 0.11
    occhiello("gancio_1", (XS, yc, ZG - 0.012), "yz"); unisci("gancio_1", BRACCIO)
    metallo = MES in ("fabbro", "sarto", "speziale", "barbiere")
    def dipinto_oggetto(base):
        def f(P, N, c):
            cc = mescola(c, np.ones(len(P)), base, 0.9)
            if VERN and FIN != "legno_nudo_inciso":
                cc = mescola(cc, smooth(0.35, 0.7, rumore(P, 18, 3, 591) - 0.8 * (1 - VERN)), TIN["legno_argentato"], 0.9)
            return cc
        return f
    if MES in ("taverna",):
        # boccale di legno a doghe con il manico e la schiuma dipinta
        h, r = 0.42, 0.15; z0 = zt - 0.05 - h
        oggetto_b = G.rivolta([(0.0, z0), (r * 1.05, z0), (r, z0 + h), (r * 0.92, z0 + h), (r * 0.92, z0 + 0.04), (0.0, z0 + 0.04)], 40)
        def doghe(P, N):
            a = np.arctan2(P[:, 1] - yc, P[:, 0] - XS); g = np.abs(((a / (2 * math.pi) * 16) % 1) - 0.5)
            return P - N * (0.004 * (g > 0.45) * (np.abs(N[:, 2]) < 0.5))[:, None]
        legno_("simbolo", muovi(oggetto_b, None, (XS, yc, 0)), 2, vox=0.0035, locale=doghe, extra=dipinto_oggetto(TIN["legno_quercia"]))
        ferro("cerchi_boccale", fondi([tubo(np.c_[XS + (r * (1.04 - 0.05 * t) + 0.004) * np.cos(np.linspace(0, 6.3, 50)), yc + (r * (1.04 - 0.05 * t) + 0.004) * np.sin(np.linspace(0, 6.3, 50)), np.full(50, z0 + h * t)], 0.005, 6) for t in (0.15, 0.85)]), vox=0.0015)
        unisci("cerchi_boccale", "simbolo")
        legno_("manico", tubo([(XS, yc + r, z0 + h * 0.8), (XS, yc + r + 0.1, z0 + h * 0.7), (XS, yc + r + 0.1, z0 + h * 0.3), (XS, yc + r, z0 + h * 0.2)], 0.018, 8), 2, vox=0.003, extra=dipinto_oggetto(TIN["legno_quercia"]))
        unisci("manico", "simbolo")
        # la schiuma riempie la bocca (disco che entra nel bordo) e trabocca a sbuffi sopra e oltre l'orlo
        tappo = muovi(G.rivolta([(0.0, z0 + h - 0.045), (r * 0.95, z0 + h - 0.045), (r * 0.97, z0 + h + 0.004), (r * 0.6, z0 + h + 0.03), (0.0, z0 + h + 0.035)], 40), None, (XS, yc, 0))
        sbuffi = [sfera((XS + dx, yc + dy, z0 + h + 0.02), 0.06, (1, 1, 0.7), 2) for dx, dy in ((0.05, 0), (-0.05, 0.04), (0, -0.06), (-0.03, -0.02))]
        sbuffi += [sfera((XS + r * 0.93 * math.cos(a), yc + r * 0.93 * math.sin(a), z0 + h - 0.005), 0.035, (1, 1, 0.8), 2) for a in (0.4, 2.3, 4.1)]
        oggetto("schiuma", fondi([tappo] + sbuffi), TIN["pittura_bianca"], vox=0.003)
        unisci("schiuma", "simbolo"); zt_o = z0 + h + 0.06
        ferro("staffa_simbolo", tubo([(XS - r * 0.96, yc, z0 + h - 0.004), (XS - r * 0.5, yc, zt), (XS + r * 0.5, yc, zt), (XS + r * 0.96, yc, z0 + h - 0.004)], 0.005, 6), vox=0.0015)
        unisci("staffa_simbolo", "simbolo"); ztop_obj = zt
    elif MES == "bottaio":
        # botticella a doghe, coi cerchi di ferro, appesa di traverso a una staffa
        Lb, rb = 0.5, 0.17; prof = [(rb * (0.82 + 0.18 * math.sin(math.pi * t)), -Lb / 2 + Lb * t) for t in np.linspace(0, 1, 14)]
        b = G.rivolta([(0.0, -Lb / 2)] + prof + [(0.0, Lb / 2)], 48)
        for v in b.verts: x, y, z = v.co; v.co = Vector((XS + x, yc + z, zt - 0.1 - rb + y))
        def doghe_b(P, N):
            a = np.arctan2(P[:, 2] - (zt - 0.1 - rb), P[:, 0] - XS); g = np.abs(((a / (2 * math.pi) * 18) % 1) - 0.5)
            return P - N * (0.004 * (g > 0.45) * (np.abs(N[:, 1]) < 0.5))[:, None]
        legno_("simbolo", b, 1, vox=0.0035, locale=doghe_b, extra=dipinto_oggetto(TIN["legno_quercia"]))
        bms = []
        for t in (0.08, 0.3, 0.7, 0.92):
            rr = rb * (0.82 + 0.18 * math.sin(math.pi * t)) + 0.004; th = np.linspace(0, 2 * math.pi, 60)
            bms.append(tubo(np.c_[XS + rr * np.cos(th), np.full(60, yc - Lb / 2 + Lb * t), zt - 0.1 - rb + rr * np.sin(th)], 0.006, 6))
        ferro("cerchi_botte", fondi(bms), vox=0.0016); unisci("cerchi_botte", "simbolo")
        ferro("staffa_simbolo", tubo([(XS, yc - 0.15, zt - 0.1 - rb + rb * 0.97 + 0.004), (XS, yc - 0.05, zt), (XS, yc + 0.05, zt), (XS, yc + 0.15, zt - 0.1 - rb + rb * 0.97 + 0.004)], 0.005, 6), vox=0.0015)
        unisci("staffa_simbolo", "simbolo"); ztop_obj = zt
    elif MES == "fornaio":
        # ciambella intrecciata (bretzel) di legno dorata, grande quanto un tagliere
        sc_ = float(RR.uniform(0.22, 0.3))
        t = np.linspace(0, 2 * math.pi, 220)
        x = np.sin(t) * (1 + 0.45 * np.cos(2 * t)) * 0.9; z = -np.cos(t) * 0.55 + 0.45 * np.cos(2 * t) * 0.0 - 0.3 * np.sin(2 * t) ** 2 * 0
        z = 0.6 * np.cos(t) - 0.35 * np.cos(2 * t) * 1.0
        yv = 0.06 * np.sin(3 * t)
        pts = np.c_[XS + yv, yc + x * sc_, zt - 0.05 - sc_ * 0.85 + (z * -1) * sc_ * 0.8]
        legno_("simbolo", tubo(pts, 0.035, 12), 1, vox=0.0035, extra=lambda P, N, c: mescola(dipinto_oggetto(TIN["pane"])(P, N, c), (rumore(P, 70, 2, 592) > 0.9).astype(float), TIN["pittura_bianca"], 0.8))
        ztop_obj = float(pts[:, 2].max()) + 0.03
        ferro("staffa_simbolo", tubo([(XS, yc, ztop_obj - 0.02), (XS, yc, zt)], 0.005, 6), vox=0.0015); unisci("staffa_simbolo", "simbolo"); ztop_obj = zt
    elif MES == "calzolaio":
        # stivale grande di legno dipinto di nero (o di rosso), col tacco e la suola
        # stivale da uomo del Quattrocento: gambale che si stringe alla caviglia, risvolto in cima, piede con la punta allungata
        h = 0.52; z0 = zt - 0.07 - h; pf = float(RR.uniform(0.0, 0.08))                 # punta più o meno lunga (alla polacca)
        via = np.array([(0, 0.0, h), (0, 0.004, h * 0.75), (0, 0.006, h * 0.45), (0, 0.0, h * 0.22), (0, -0.02, h * 0.12), (0, -0.07, 0.06),
                        (0, -0.15, 0.045), (0, -0.24, 0.04), (0, -0.31 - pf * 0.6, 0.042), (0, -0.36 - pf, 0.05)])
        rr_ = np.array([0.085, 0.08, 0.072, 0.056, 0.06, 0.064, 0.058, 0.048, 0.032, 0.008])
        bm = tubo(via + np.array([XS, yc, z0]), rr_, 18)
        tacco = sfera((XS, yc + 0.035, z0 + 0.075), 1.0, (0.06, 0.075, 0.07), 2)
        def stiv_loc(P, N):
            P = P.copy(); P[:, 0] = XS + (P[:, 0] - XS) * 0.82                            # sezione ovale, più stretta di fianco
            return P + N * (0.0015 * rumore(P, 40, 2, 596))[:, None]
        legno_("simbolo", fondi([bm, tacco]), 2, vox=0.004, locale=stiv_loc, extra=dipinto_oggetto(TIN["figura_nera"] if RR.random() < 0.6 else TIN["pittura_rossa"]))
        th = np.linspace(0, 2 * math.pi, 40)
        legno_("risvolto", tubo(np.c_[XS + 0.08 * 0.82 * np.cos(th), yc + 0.088 * np.sin(th), np.full(40, z0 + h - 0.035)], 0.024, 10), 2, vox=0.003,
               extra=dipinto_oggetto(TIN["cuoio"])); unisci("risvolto", "simbolo")
        legno_("suola", fondi([scatola(XS - 0.042, XS + 0.042, yc - 0.33 - pf * 0.8, yc + 0.07, z0 - 0.004, z0 + 0.016), scatola(XS - 0.04, XS + 0.04, yc + 0.0, yc + 0.095, z0 - 0.045, z0 + 0.01)]), 1, vox=0.003,
               extra=dipinto_oggetto(TIN["cuoio_scuro"])); unisci("suola", "simbolo")
        ferro("staffa_simbolo", tubo([(XS, yc - 0.075, z0 + h - 0.02), (XS, yc - 0.03, zt), (XS, yc + 0.03, zt), (XS, yc + 0.075, z0 + h - 0.02)], 0.005, 6), vox=0.0015); unisci("staffa_simbolo", "simbolo"); ztop_obj = zt
    elif MES == "fabbro":
        # chiave grande di ferro battuto: occhio, canna e ingegno
        L = float(RR.uniform(0.5, 0.75)); zk = zt - 0.12
        th = np.linspace(0, 2 * math.pi, 40); bms = [tubo(np.c_[np.full(40, XS), yc + 0.09 * np.cos(th), zk - 0.09 + 0.09 * np.sin(th)], 0.016, 8)]
        bms.append(asta([(XS, yc - 0.0, zk - 0.18), (XS, yc, zk - 0.18 - L)], 0.026, 0.026, tondo=True))
        bms.append(scatola(XS - 0.012, XS + 0.012, yc - 0.13, yc, zk - L - 0.12, zk - L - 0.02))
        bms.append(scatola(XS - 0.012, XS + 0.012, yc - 0.13, yc - 0.09, zk - L - 0.14, zk - L - 0.12))
        ferro("simbolo", fondi(bms), vox=0.0022, extra=lambda P, N, c: mescola(c, smooth(0.2, 0.8, rumore(P, 12, 3, 593)), FER["ruggine"], 0.6 * (VERN or 0.5)))
        ztop_obj = zk; ferro("staffa_simbolo", tubo([(XS, yc, zk - 0.01), (XS, yc, zt)], 0.005, 6), vox=0.0015); unisci("staffa_simbolo", "simbolo"); ztop_obj = zt
    elif MES == "sarto":
        # forbici grandi di ferro, aperte
        a0 = math.radians(float(RR.uniform(20, 35))); zp = zt - 0.3; bms = []
        for sg in (-1, 1):
            d = np.array([0, math.sin(a0 * sg), -math.cos(a0 * sg)])
            p0 = np.array([XS, yc, zp]); p1 = p0 + d * 0.42; p2 = p0 - d * 0.12
            bms.append(asta([tuple(p0 + np.array([sg * 0.006, 0, 0])), tuple(p1 + np.array([sg * 0.006, 0, 0]))], 0.012, 0.045, 0.012, 0.008))
            c_ = p2 - d * 0.07; th = np.linspace(0, 2 * math.pi, 30)
            bms.append(tubo(np.c_[np.full(30, XS + sg * 0.006), c_[1] + 0.065 * np.cos(th), c_[2] + 0.075 * np.sin(th)], 0.011, 8))
            bms.append(asta([tuple(p0 + np.array([sg * 0.006, 0, 0])), tuple(p2 + np.array([sg * 0.006, 0, 0]))], 0.012, 0.022))
        bms.append(sfera((XS, yc, zp), 0.016, (1.4, 1, 1), 1))
        ferro("simbolo", fondi(bms), vox=0.0022); ztop_obj = zp + 0.27
        ferro("staffa_simbolo", tubo([(XS, yc, ztop_obj - 0.12), (XS, yc, zt)], 0.005, 6), vox=0.0015); unisci("staffa_simbolo", "simbolo"); ztop_obj = zt
    elif MES == "speziale":
        # mortaio di bronzo col pestello, appeso per due manici
        h, r = 0.26, 0.15; z0 = zt - 0.12 - h
        b = G.rivolta([(0.0, z0), (r * 0.8, z0), (r * 0.82, z0 + 0.02), (r, z0 + h * 0.85), (r * 1.08, z0 + h), (r * 0.9, z0 + h), (r * 0.8, z0 + 0.06), (0.0, z0 + 0.06)], 48)
        oggetto("simbolo", muovi(b, None, (XS, yc, 0)), TIN["ottone"] * 0.75, vox=0.003, extra=lambda P, N, c: mescola(c, smooth(0.1, 0.7, rumore(P, 8, 3, 594)), TIN["verderame"], 0.55 * (VERN or 0.4)))
        legno_("pestello", asta([(XS + 0.02, yc - 0.02, z0 + 0.07), (XS + 0.05, yc - 0.12, z0 + h + 0.18)], 0.035, 0.035, 0.028, 0.028, tondo=True), 1, vox=0.003); unisci("pestello", "simbolo")
        ferro("staffa_simbolo", tubo([(XS, yc - r * 1.07, z0 + h - 0.01), (XS, yc - r * 0.6, zt), (XS, yc + r * 0.6, zt), (XS, yc + r * 1.07, z0 + h - 0.01)], 0.005, 6), vox=0.0015)
        unisci("staffa_simbolo", "simbolo"); ztop_obj = zt
    else:  # barbiere
        # bacile d'ottone col suo incavo per il collo, appeso di piatto (il segno dei barbieri)
        r = 0.2; zb_ = zt - 0.16
        b = G.rivolta([(0.0, zb_ - 0.05), (r * 0.55, zb_ - 0.05), (r * 0.95, zb_ - 0.005), (r * 1.08, zb_), (r * 1.08, zb_ + 0.006), (r * 0.92, zb_ + 0.002), (r * 0.5, zb_ - 0.042), (0.0, zb_ - 0.042)], 64)
        tag = sfera((XS, yc - r * 1.02, zb_), 0.07, (1, 1, 1), 2)
        b = sottrai(muovi(b, None, (XS, yc, 0)), [tag])
        oggetto("simbolo", b, TIN["ottone"], vox=0.0025, extra=lambda P, N, c: mescola(c, smooth(0.0, 0.7, rumore(P, 10, 3, 595)), TIN["verderame"], 0.45 * (VERN or 0.4)))
        ferro("staffa_simbolo", fondi([tubo([(XS + r * 1.05 * math.cos(a), yc + r * 1.05 * math.sin(a), zb_ + 0.004), (XS, yc, zt)], 0.004, 6) for a in (0.6, 2.6, 4.6)]), vox=0.0015)
        unisci("staffa_simbolo", "simbolo"); ztop_obj = zt
    occhiello("occhio_simbolo", (XS, yc, zt + 0.011), "xz"); unisci("occhio_simbolo", "staffa_simbolo")
    nm = attacco("attacco_1", (XS, yc, ZG - 0.026), (XS, yc, zt + 0.025)); unisci(nm, "gancio_1", "occhio_simbolo")
    difetto("insegna", {"taverna": "boccale di legno a doghe con la schiuma", "bottaio": "botticella a doghe coi cerchi", "fornaio": "ciambella intrecciata dorata",
                        "calzolaio": "stivale grande col tacco", "fabbro": "chiave grande di ferro battuto", "sarto": "forbici grandi aperte",
                        "speziale": "mortaio di bronzo col pestello", "barbiere": "bacile d'ottone con l'incavo"}[MES] + " appeso al braccio", "oggetto del mestiere (scheda delle variabili)")

elif TIPO == "frasca_alla_pertica":
    # frasca: mazzo di rami fronzuti legato alla punta della pertica, che pende; o ghirlanda (cerchio fasciato di fronde)
    rg = np.random.default_rng(SEME_P + 601); secca = float(VERN or 0.3)
    stile = "ghirlanda" if rg.random() < 0.4 else "frasca"
    rametti = []; FOG = []
    if stile == "frasca":
        # i rami sono legati stesi lungo la punta della pertica (il fascio stretto dal legaccio), poi oltre la punta si aprono e pendono
        ax = np.array(punta) - np.array(pend); ax /= np.linalg.norm(ax)
        u1 = np.array([1.0, 0, 0]); u2 = np.cross(ax, u1); RP = 0.025
        LEG = PUNTA - ax * 0.09
        for i in range(int(rg.integers(10, 15))):
            a = rg.uniform(0, 2 * math.pi); rad = u1 * math.cos(a) + u2 * math.sin(a)
            b0 = PUNTA - ax * rg.uniform(0.13, 0.2) + rad * (RP + 0.004)
            b1 = PUNTA + ax * rg.uniform(0.0, 0.05) + rad * (RP + rg.uniform(0.004, 0.03))
            el = rg.uniform(-1.35, -0.6); L = rg.uniform(0.4, 0.75)
            d = ax * math.cos(el) * 0.5 + rad * 0.45 + np.array([0, 0, math.sin(el)]); d /= np.linalg.norm(d)
            p2 = b1 + d * L + np.array([0, 0, -0.06]) + rg.normal(0, 0.04, 3)
            rametti.append([b0, b1, p2])
    else:
        rc = float(rg.uniform(0.22, 0.32)); cz = PUNTA[2] - 0.14 - rc; th = np.linspace(0, 2 * math.pi, 64)
        cerchio = np.c_[np.full(64, PUNTA[0]), PUNTA[1] + rc * np.cos(th), cz + rc * np.sin(th)]
        legno_("cerchio_ghirlanda", tubo(np.r_[cerchio, cerchio[:1]], 0.012, 8), 1, vox=0.003)
        for k, a in enumerate((0.0, math.pi)):
            corda(f"corda_ghirlanda_{k + 1}", PUNTA + np.array([0, 0, -0.02]), (PUNTA[0], PUNTA[1] + rc * math.cos(math.pi / 2 + (k - 0.5) * 1.2) * 0.98, cz + rc * math.sin(math.pi / 2 + (k - 0.5) * 1.2) * 0.98))
            unisci(f"corda_ghirlanda_{k + 1}", "pertica", "cerchio_ghirlanda")
        for i in range(36):
            t0 = 2 * math.pi * i / 36; p0 = np.array([PUNTA[0], PUNTA[1] + rc * math.cos(t0), cz + rc * math.sin(t0)])
            t1 = t0 + 0.35; p2 = np.array([PUNTA[0] + rg.normal(0, 0.03), PUNTA[1] + rc * math.cos(t1) * 1.02, cz + rc * math.sin(t1) * 1.02])
            rametti.append([p0, (p0 + p2) / 2 + rg.normal(0, 0.02, 3), p2])
    bms = []
    for (p0, p1, p2) in rametti:
        bms.append(tubo([p0, p1, p2], np.array([0.006, 0.0045, 0.0025]), 6))
        seg = [np.asarray(p0) + (np.asarray(p1) - np.asarray(p0)) * t for t in np.linspace(0.15, 1, 4)] + [np.asarray(p1) + (np.asarray(p2) - np.asarray(p1)) * t for t in np.linspace(0, 1, 6)]
        for q in seg:
            for _ in range(2):
                FOG.append((q, rg.normal(0, 1, 3)))
    legno_("rametti", fondi(bms), 2, vox=0.0025, extra=lambda P, N, c: mescola(c, np.ones(len(P)), TIN["corteccia"], 0.8))
    unisci("rametti", "pertica" if stile == "frasca" else "cerchio_ghirlanda")
    # foglie: lamine ovali col picciolo attaccato al rametto, un po' piegate sulla nervatura; più gialle e accartocciate se la frasca è vecchia
    bm = bmesh.new(); rgf = np.random.default_rng(SEME_P + 602)
    for (q, d) in FOG:
        d = d / np.linalg.norm(d); d[2] -= 0.6; d /= np.linalg.norm(d)
        w = np.cross(d, rgf.normal(0, 1, 3)); w /= np.linalg.norm(w) + 1e-9
        Lf = rgf.uniform(0.05, 0.08) * (1 - 0.3 * secca); Wf = Lf * 0.45
        nrm = np.cross(d, w)
        ring = []
        for t in np.linspace(0, 1, 7):
            for sgn in ((-1, 1) if 0 < t < 1 else (0,)):
                larg = Wf * math.sin(math.pi * t) ** 0.8
                p = q + d * (0.004 + Lf * t) + w * sgn * larg + nrm * (0.006 * abs(sgn) * (larg / Wf) * (1 + 2 * secca))
                ring.append((t, sgn, p))
        sx = [p for (t, s_, p) in ring if s_ <= 0]; dx = [p for (t, s_, p) in ring if s_ >= 0]
        cont = [ring[0][2]] + [p for (t, s_, p) in ring if s_ == 1] + [ring[-1][2]] + [p for (t, s_, p) in ring if s_ == -1][::-1]
        vs = [bm.verts.new(tuple(map(float, p))) for p in cont]
        try: bm.faces.new(vs)
        except ValueError: pass
        pv = [bm.verts.new(tuple(map(float, q + d * k_ * 0.002 + w * 0.0015 * s_))) for k_ in (0, 2.2) for s_ in (-1, 1)]
        bm.faces.new((pv[0], pv[1], pv[3], pv[2]))                       # picciolo che tocca il rametto
    pezzo("foglie", bm, 0.002, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["frasca_foglia"], foglio=0.0011,
          extra=lambda P, N, c: mescola(mescola(c, smooth(-0.3, 0.6, rumore(P, 6, 3, 603)), TIN["verde_scuro"], 0.4), np.full(len(P), secca) * smooth(-0.4, 0.4, rumore(P, 10, 3, 604) + secca - 0.5), TIN["frasca_foglia_secca"], 0.9))
    unisci("foglie", "rametti")
    if stile == "frasca":       # legaccio: tre giri di corda stretti attorno al fascio dei rami sulla pertica
        tt = np.linspace(0, 3 * 2 * math.pi, 90)
        giri = [LEG + ax * (t / (2 * math.pi) * 0.018 - 0.027) + (u1 * math.cos(t) + u2 * math.sin(t)) * (RP + 0.0062) for t in tt]
        oggetto("legaccio_frasca", tubo(giri, 0.0055, 8), TIN["corda"], vox=0.002,
                extra=lambda P, N, c: mescola(c, smooth(0.3, 0.7, rumore(P, 120, 2, 605)), TIN["corda"] * 0.7, 0.5))
    if stile == "frasca": unisci("legaccio_frasca", "pertica", "rametti")
    difetto("insegna", ("frasca di rami fronzuti legata alla punta della pertica" if stile == "frasca" else "ghirlanda di fronde su un cerchio appesa alla pertica") + (", foglie che seccano" if secca > 0.5 else ", fronde fresche"),
            "la frasca o la ghirlanda dice che c'è vino o birra nuova (ale-stake, ale-garland)")

elif TIPO == "stendardo_di_stoffa":
    # stendardo: telo dipinto appeso agli anelli di un'asta sotto il braccio, simulato con la stoffa comune
    import stoffa
    Ls = min(SP - 0.3, max(0.5, WI * 1.1)); Hs = Ls * float(RR.uniform(1.2, 1.7))
    ya = -0.15; zs = ZG - 0.08
    legno_("asta_stendardo", asta([(XS, ya + 0.02, zs), (XS, ya - Ls - 0.06, zs)], 0.03, 0.03, tondo=True), 1, vox=0.003)
    for k, y in enumerate((ya + 0.0, ya - Ls - 0.04)):
        ferro(f"staffa_asta_{k + 1}", tubo([(XS, y, ZG + 0.004), (XS, y, zs + 0.012)], 0.005, 6), vox=0.0015); unisci(f"staffa_asta_{k + 1}", BRACCIO, "asta_stendardo")
    cella = 0.02; U, V = stoffa.griglia(Ls, Hs, cella)
    def P0fn(U, V): return np.stack([np.full(U.shape, XS) + 0.003 * np.sin(U * 17), ya - U, zs - 0.014 - V], -1)
    P0 = P0fn(U, V); nu, nv = U.shape
    fermi = {}
    passo = max(1, int(round(0.1 / cella)))
    for i in range(0, nu, passo): fermi[(i, 0)] = (XS + 0.0, ya - U[i, 0] * 0.92 - Ls * 0.04, zs - 0.014)
    fermi[(nu - 1, 0)] = (XS, ya - Ls * 0.96, zs - 0.014)
    try:
        P = stoffa.simula(P0, (), fermi, "canapa", 45, 18, distanza=0.0025, seme=SEME_P)
    except Exception as e:
        P = P0; R.registro.setdefault("avvisi", []).append("stendardo non simulato: " + str(e)[:80])
    Pf = stoffa.infittisci(P, 2); Uf = np.linspace(0, Ls, Pf.shape[0])[:, None] * np.ones(Pf.shape[1])[None, :]; Vf = np.ones(Pf.shape[0])[:, None] * np.linspace(0, Hs, Pf.shape[1])[None, :]
    mp = stoffa.Mappa(Pf, Uf, Vf)
    # orlo in basso a coda di rondine (stendardo a due punte) o dritto
    tieni = None
    if RR.random() < 0.5:
        uu = (Uf[:-1, :-1] + Uf[1:, 1:]) / 2; vv = (Vf[:-1, :-1] + Vf[1:, 1:]) / 2
        tieni = vv < Hs - 0.25 * Hs * (1 - np.abs(uu - Ls / 2) / (Ls / 2))
    bm = stoffa.bm_griglia(Pf, tieni, verso=(-1, 0, 0))
    RES = 640; uu, vv = np.meshgrid(np.linspace(0, Ls, int(RES * Ls / Hs)), np.linspace(0, Hs, RES), indexing="xy")
    Pn = np.c_[uu.ravel(), vv.ravel(), np.zeros(uu.size)]
    s_ = (uu.ravel() - Ls / 2) / (Ls / 2) * 1.2; t_ = (Hs * 0.42 - vv.ravel()) / (Ls / 2) * 1.2
    bordo = np.minimum.reduce([uu.ravel(), Ls - uu.ravel(), vv.ravel(), Hs - vv.ravel()]) / Ls
    trama = 1 + 0.06 * (np.sin(uu.ravel() * 2 * math.pi / 0.0012) * np.sin(vv.ravel() * 2 * math.pi / 0.0012) > 0)          # tela a 8 fili/cm
    cw = np.repeat(TIN["lino_grezzo"][None, :], uu.size, 0) * trama[:, None]
    cc = pittura(s_, t_, Pn, None, cw, np.ones(uu.size), bordo, np.zeros(uu.size))
    cc = mescola(cc, smooth(0.03, 0.0, bordo), TIN["lino_grezzo"], 0.5)                        # orlo cucito
    img = cc.reshape(uu.shape + (3,))[::-1]
    def uv_fn(P, N):
        u, v = mp(P); return np.clip(u / Ls, 0.001, 0.999), np.clip(1 - v / Hs, 0.001, 0.999)
    oggetto("stendardo", bm, TIN["lino_grezzo"], foglio=0.0018)
    dipinto_su_immagine("stendardo", uv_fn, img, ruvido=0.9)
    unisci("stendardo", "asta_stendardo")
    difetto("insegna", f"stendardo di tela dipinta {Ls:.2f} × {Hs:.2f} m appeso agli anelli di un'asta, con le pieghe della stoffa", "tipo della scheda delle variabili")

# ---------------------------------------------------------------- addosso
if ADD == "lanterna_al_braccio" and BRACCIO:
    yl = -0.28 if TIPO != "frasca_alla_pertica" else -0.3
    zbr = (ZG if TIPO != "frasca_alla_pertica" else ZB + 0.3 * math.tan(math.radians(12)))
    if TIPO == "frasca_alla_pertica":
        t_ = 0.3 / max(1e-3, (PUNTA[1] - -0.03)) * -1; zbr = ZB + (PUNTA[2] - ZB) * min(1, abs(0.3 / (PUNTA[1] + 0.03))) - 0.037
    if TIPO == "cartello_appeso" and abs(yl - (-SP + WI / 2 + 0.06)) < WI / 2 + 0.12: yl = -0.12
    s = 0.075; hL = 0.24; zl1 = zbr - 0.11; zl0 = zl1 - hL; bms = []
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)): bms.append(asta([(XS + sx * s, yl + sy * s, zl0), (XS + sx * s, yl + sy * s, zl1)], 0.008, 0.008))
    bms.append(scatola(XS - s - 0.01, XS + s + 0.01, yl - s - 0.01, yl + s + 0.01, zl0 - 0.012, zl0 + 0.004))
    pir = bmesh.new(); vv = [pir.verts.new((XS + x, yl + y, zl1)) for x, y in ((-s - 0.012, -s - 0.012), (s + 0.012, -s - 0.012), (s + 0.012, s + 0.012), (-s - 0.012, s + 0.012))]
    ap = pir.verts.new((XS, yl, zl1 + 0.07))
    for i in range(4): pir.faces.new((vv[i], vv[(i + 1) % 4], ap))
    pir.faces.new(vv[::-1]); bmesh.ops.recalc_face_normals(pir, faces=pir.faces); bms.append(pir)
    ferro("lanterna", fondi(bms), vox=0.002)
    oggetto("lanterna_corno", scatola(XS - s + 0.003, XS + s - 0.003, yl - s + 0.003, yl + s - 0.003, zl0 + 0.003, zl1), TIN["corno_lastra"], vox=0.003); unisci("lanterna_corno", "lanterna")
    occhiello("gancio_lanterna", (XS, yl, zbr - 0.012), "yz"); unisci("gancio_lanterna", BRACCIO)
    nm = catena("catena_lanterna", (XS, yl, zbr - 0.026), (XS, yl, zl1 + 0.07)); unisci(nm, "gancio_lanterna", "lanterna")
    difetto("addosso", "lanterna di ferro e corno appesa al braccio accanto all'insegna", "addosso della scheda delle variabili")
elif ADD == "ghirlanda_di_fronde" and BRACCIO:
    rg = np.random.default_rng(SEME_P + 611); bm = bmesh.new()
    if TIPO == "frasca_alla_pertica": p_a, p_b = np.array([XS, -0.1, ZB + 0.02]), PUNTA * 0.5 + np.array([XS, -0.1, ZB + 0.02]) * 0.5
    else: p_a, p_b = np.array([XS, -0.08, ZG + (0.07 if SOS == "braccio_di_legno_con_saetta" else 0.0)]), np.array([XS, -SP + 0.05, ZG + (0.07 if SOS == "braccio_di_legno_con_saetta" else 0.0)])
    rr = (0.028 if TIPO == "frasca_alla_pertica" else 0.05) if SOS == "braccio_di_legno_con_saetta" else 0.018
    for i in range(320):
        t = rg.random(); c = p_a + (p_b - p_a) * t; a = rg.uniform(0, 2 * math.pi)
        q = c + np.array([math.cos(a) * rr * 1.2, 0, math.sin(a) * rr * 1.2])
        d = np.array([math.cos(a), rg.normal(0, 0.6), math.sin(a)]); d /= np.linalg.norm(d)
        w = np.cross(d, [0, 1.0, 0]); w /= np.linalg.norm(w) + 1e-9; Lf = rg.uniform(0.04, 0.07)
        cont = [q - d * 0.006] + [q + d * Lf * t_ + w * Lf * 0.22 * math.sin(math.pi * t_) for t_ in np.linspace(0.15, 0.85, 4)] + [q + d * Lf] + [q + d * Lf * t_ - w * Lf * 0.22 * math.sin(math.pi * t_) for t_ in np.linspace(0.85, 0.15, 4)]
        vs = [bm.verts.new(tuple(map(float, p))) for p in cont]
        try: bm.faces.new(vs)
        except ValueError: pass
    pezzo("ghirlanda_braccio", bm, 0.002, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["frasca_foglia"], foglio=0.0011,
          extra=lambda P, N, c: mescola(c, smooth(-0.3, 0.6, rumore(P, 8, 3, 612)), TIN["verde_scuro"], 0.45))
    unisci("ghirlanda_braccio", BRACCIO)
    difetto("addosso", "fronde fresche legate lungo il braccio", "addosso della scheda delle variabili")

# ---------------------------------------------------------------- suolo
xm, xM, ym, yM = -LW / 2 - 0.4, LW / 2 + 0.4, -max(2.0, SP + 1.0), T + 0.2
bm = griglia(np.arange(xm, xM + 1e-6, 0.016), np.arange(ym, yM + 1e-6, 0.016), quota)
for f in bm.faces: f.normal_flip()
def colore_suolo(P, N, c):
    X, Y = P[:, 0], P[:, 1]
    if STRADA == "ciottoli":
        u, v = X / 0.1, Y / 0.1; iu = np.floor(u); iv = np.floor(v + 0.5 * (iu % 2)); fu = u - iu - 0.5; fv = v + 0.5 * (iu % 2) - iv - 0.5
        cell = np.sin(iu * 12.9898 + iv * 78.233) * 43758.5453 % 1
        dd = np.hypot(fu * (0.85 + 0.3 * cell), fv * (1.15 - 0.3 * cell)) / (0.42 + 0.05 * cell)
        c = mescola(c, np.ones(len(P)), TIN["ciottolo"], 0.85); c = mescola(c, cell, TIN["ciottolo_scuro"], 0.6)
        c = mescola(c, smooth(0.8, 1.0, dd), TIN["fango"], 0.85)
    else:
        c = mescola(np.repeat(TIN["fango"][None, :], len(P), 0), smooth(-0.3, 0.7, rumore(P, 2, 3, 621)), TIN["ghiaia"], 0.35)
    c = mescola(c, smooth(0.6, 0.0, -Y) * 0.5, TIN["sporco_al_piede"], 0.6)             # lungo il muro più sporco e umido
    return mescola(c, smooth(0.5, 0.0, np.abs(Y + 0.4)) * smooth(0.6, 0.0, np.abs(X - (XD0 + XD1) / 2)) * 0.6, TIN["fango"], 0.6)    # calpestato davanti alla porta
pezzo("suolo", bm, 0.004, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["ciottolo"], foglio=0.01, extra=colore_suolo)
if RUGG and RUGGINI: difetto("facciata", "colature di ruggine sul muro sotto i ferri murati", R.dati["segni"]["colature_ruggine"]["motivo"])
if SCHIZ: difetto("facciata", "piede della facciata sporco di schizzi", R.dati["segni"]["schizzi_al_piede"]["motivo"])
if PLACCHE: difetto("facciata", f"{len(PLACCHE)} placche d'intonaco cadute al piede e sugli spigoli, sotto la muratura", R.dati["segni"]["intonaco_caduto"]["motivo"])
if VERN and FIN != "legno_nudo_inciso": difetto("insegna", "vernice sbiadita e saltata a squame dai bordi e lungo le fessure", R.dati["segni"]["vernice_scrostata"]["motivo"])
if IMB and TIPO in ("cartello_appeso", "tavola_sull_architrave"): difetto("insegna", "assi imbarcate di traverso", R.dati["segni"]["assi_imbarcate"]["motivo"])
difetto("facciata", {"muro_di_pietra": "muro di pietre a corsi", "graticcio_intonacato": "graticcio con le specchiature intonacate", "muro_intonacato": "muro intonacato"}[FAC]
        + f", porta della bottega socchiusa, strada di {STRADA}", "facciata della scheda delle variabili")
