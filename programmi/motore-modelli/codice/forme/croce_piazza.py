# Forma della CROCE DI PIAZZA (croce del mercato, di crocevia, di sagrato).
# Struttura minima: un sostegno (gradini, dado, cumulo o base) e un fusto con la testa. Il resto dalla scheda delle variabili
# (ricerca-reale/schede-variabili/croce_piazza.json, mappata in regole/croce_piazza.json): tipo, gradini e loro pianta,
# fusto, testa, cose addosso, posto, vicini, materiale, decoro. Il davanti guarda verso -Y.
# Danni dal reale (fonti scritte: le foto non si raggiungono dal container, registro-limiti):
# - molte croci di mercato e di sagrato sono arrivate senza testa (Riforma, fulmini, gelo): resta il fusto con la frattura in cima,
#   scabra e più chiara della pietra esposta;
# - pedate consumate al centro e sul davanti, spigoli dei gradini scheggiati;
# - licheni crostosi a rosette tonde sulle facce in alto e a nord, colature scure sotto i bracci;
# - legno esposto ingrigito, spaccato lungo la vena, marcio al piede; le croci basse si inclinano col terreno.
import bpy, bmesh, math, json, os
import numpy as np
from mathutils import Vector
from scipy.spatial import cKDTree
from legno import *
import legno
from regole import CARTELLA_REGOLE
import g1_forme as G
rumore = G.rumore_v                                    # rumore a valori: niente righe regolari sulla pietra
from g1_forme import rot_z, rot_x, muovi, scatola, prisma_xz, asta, tubo, griglia, sfera, fondi, rivolta, sottrai, corsi, h01

def legno_(nome, bm, asse, extra=None, vox=0.005, posa=None, smusso=0.003, spig=0.0018, locale=None):
    pezzo(nome, bm, vox, asse, smusso=smusso, spigoli=spig, extra=extra, posa=posa, locale=locale); return nome
def ferro(nome, bm, vox=0.002, extra=None, locale=None):
    def _t(P, N, c):
        c = mescola(c, smooth(0.2, 0.8, rumore(P, 25, 3, 5)), FER["ruggine"], 0.5)
        return extra(P, N, c) if extra else c
    pezzo(nome, bm, vox, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=FER["base"], extra=_t, locale=locale); return nome
def oggetto(nome, bm, colore, vox=0.004, extra=None, foglio=None, locale=None, smusso=0.0):
    pezzo(nome, bm, vox, 2, smusso=smusso, spigoli=0.0, materia="oggetto", colore=colore, extra=extra, foglio=foglio, locale=locale); return nome
def _matd(nome): return json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", nome + ".json"), encoding="utf-8"))
def _mat(nome): return {k: lin(v) for k, v in _matd(nome)["colori"].items()}
FER = _mat("metallo-ferro_battuto"); TIN = _mat("tinte-contenuti_e_segni")

TIPO = R.scheda("croce") or "croce_su_gradini"; GRA = R.scheda("gradini") or "uno_o_due"; PIA = R.scheda("pianta_gradini") or "quadrata"
FUS = R.scheda("fusto") or "quadrato_smussato"; TES = R.scheda("testa") or "croce_latina"; ADD = R.scheda("addosso_croce") or "niente"
POS = R.scheda("posto_croce") or "piazza_del_mercato"; VIC = R.scheda("vicino_croce") or "niente"
MAT = R.scheda("materia_croce") or "pietra"; DEC = R.scheda("decoro_croce") or "liscio"
_var = R.registro.get("variabili", {})
def non_si_applica(g, perche):
    # il valore scelto resta in «scelto»: la prova di copertura non lo conta fra quelli costruiti
    if g in _var: _var[g].update(scelto=_var[g].get("valore"), valore="non_si_applica", stato=f"non si applica: {perche}")
RR = R.caso("croce_piazza")
LUS = float(getattr(R, "lusso", None) if getattr(R, "lusso", None) is not None else 0.25)

# ---------------------------------------------------------------- coerenze
if TIPO == "croce_di_legno_su_base" and MAT != "legno": non_si_applica("materia_croce", "la croce di crocevia di questo tipo è di legno"); MAT = "legno"
if TIPO != "croce_di_legno_su_base" and MAT == "legno": non_si_applica("materia_croce", "questo tipo di croce è di pietra"); MAT = "pietra"
if TIPO == "croce_bassa_monolitica":
    if GRA != "nessuno": non_si_applica("gradini", "la croce monolitica è piantata nel terreno"); GRA = "nessuno"
    if PIA != "quadrata": non_si_applica("pianta_gradini", "senza gradini");
    if FUS != "quadrato_smussato": non_si_applica("fusto", "croce d'un pezzo: fusto e bracci della stessa sezione"); FUS = "quadrato_smussato"
    if TES == "croce_a_cerchio" and RR.random() < 2: pass
if TIPO in ("croce_a_lanterna", "loggia_della_croce") and GRA == "nessuno": non_si_applica("gradini", "la croce a lanterna e la loggia stanno sempre su gradini"); GRA = "uno_o_due"
if GRA == "nessuno" and TIPO != "croce_bassa_monolitica": non_si_applica("pianta_gradini", "senza gradini")
if TIPO == "croce_a_lanterna" and TES == "testa_spezzata": pass                          # resta il tabernacolo senza la crocetta in cima
if MAT == "legno" and FUS != "quadrato_smussato": non_si_applica("fusto", "il fusto di legno è una trave squadrata"); FUS = "quadrato_smussato"
if MAT == "legno" and TES in ("croce_a_cerchio", "croce_trilobata"): non_si_applica("testa", "la croce di legno è di due travi incastrate: testa latina"); TES = "croce_latina"

# ---------------------------------------------------------------- misure e materiali
HT = R.misura("altezza_totale"); LF = R.misura("lato_fusto"); AL = R.misura("alzata_gradino"); PE = R.misura("pedata_gradino")
if TIPO == "croce_bassa_monolitica": HT = min(max(HT, 0.85), 1.35); LF = max(LF, 0.24)
elif TIPO == "croce_di_legno_su_base": HT = min(max(HT, 2.6), 4.2); LF = min(max(LF, 0.14), 0.2)
else: HT = max(HT, 2.8)
NG = 0 if GRA == "nessuno" else (R.scelta("gradini_pochi") if GRA == "uno_o_due" else R.scelta("gradini_molti"))
PIETRA = ["pietra-calcare-arenaria", "pietra-arenaria-bruna", "pietra-calcare-chiaro", "pietra-granito"][int(RR.integers(0, 4))]
_pd = _matd(PIETRA); PIE = [lin(t) for t in _pd["tinte"]]; MALTA = lin(_pd.get("malta", (0.62, 0.58, 0.51)))
G.imposta(SEME_P, PIE, MALTA)
PIE_C = np.asarray(PIE[int(RR.integers(0, len(PIE)))])          # fusto e testa d'un solo blocco: una pietra sola
LICH = R.segno("licheni"); CONS = R.segno("gradini_consumati"); SCHEG = R.segno("spigoli_scheggiati"); COLAT = R.segno("colature")
MUSCH = R.segno("licheni"); SPACCHI = R.segno("spacchi_legno") if MAT == "legno" else None; PEND = R.segno("pendenza_croce") if TIPO in ("croce_bassa_monolitica", "croce_di_legno_su_base") else None
difetto("croce", f"{TIPO.replace('_', ' ')} alta {HT:.2f} m, fusto di {LF * 100:.0f} cm, {NG} gradini", "tipo e misure dalla scheda delle variabili")

# ---------------------------------------------------------------- suolo
def quota(X, Y):
    X = np.asarray(X, float); Y = np.asarray(Y, float); sh = X.shape
    z = 0.006 * np.sin(X * 1.1 + 0.5) * np.cos(Y * 1.7 + 1.1)
    if POS == "piazza_del_mercato":
        u, v = X / 0.11, Y / 0.11; iu = np.floor(u); iv = np.floor(v + 0.5 * (iu % 2)); fu = u - iu - 0.5; fv = v + 0.5 * (iu % 2) - iv - 0.5
        cell = np.sin(iu * 12.9898 + iv * 78.233) * 43758.5453 % 1
        dd = np.hypot(fu * (0.85 + 0.3 * cell), fv * (1.15 - 0.3 * cell)) / (0.42 + 0.05 * cell)
        return z + (0.008 + 0.006 * cell) * np.sqrt(np.clip(1 - dd ** 2, 0, 1)) - 0.004 * (dd >= 1)
    P = np.c_[X.ravel(), Y.ravel(), np.zeros(X.size)]
    zz = z + (0.012 * rumore(P, 1.0, 4, 301) + 0.004 * rumore(P, 6, 3, 302)).reshape(sh)
    if POS == "crocevia":                    # due strade di terra che si incrociano, con le carreggiate incise dalle ruote
        for d_ in (np.abs(Y + 3.2), np.abs(X - 3.0)):
            for off in (-0.75, 0.75): zz = zz - 0.03 * smooth(0.14, 0.03, np.abs(d_ - (1.4 + off * 0)) if False else np.abs(d_ - abs(off) - 0.0)) * 0
        ruote = [np.abs(np.abs(Y + 3.0) - 0.7), np.abs(np.abs(X - 3.1) - 0.7)]
        for r_ in ruote: zz = zz - 0.035 * smooth(0.13, 0.02, r_)
    return zz
def zq(x, y): return float(np.ravel(quota(x, y))[0])
IMPRONTE = []
def impronta(nome, cx, cy, rx, ry, *parti):
    IMPRONTE.append((nome, cx - rx, cx + rx, cy - ry, cy + ry)); unisci(nome, "suolo")
    for p in parti: unisci(p, nome)
    return nome
Z0 = zq(0, 0)
EXT = [-2.6, 2.6, -2.8, 2.4]
def estendi(x0, x1, y0, y1): EXT[0] = min(EXT[0], x0); EXT[1] = max(EXT[1], x1); EXT[2] = min(EXT[2], y0); EXT[3] = max(EXT[3], y1)

# ---------------------------------------------------------------- segni comuni della pietra
def poligono(r, z, forma=PIA):
    if forma == "quadrata": return [(r * sx, r * sy) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    if forma == "ottagonale": return [(r / math.cos(math.pi / 8) * math.cos(math.pi / 8 + k * math.pi / 4), r / math.cos(math.pi / 8) * math.sin(math.pi / 8 + k * math.pi / 4)) for k in range(8)]
    return [(r * math.cos(t), r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 56, endpoint=False)]

def rosette(P, N, seme, densita):
    """Licheni crostosi (Lecanora, Xanthoria): rosette da 1-6 cm a orlo lobato, orlo più chiaro e centro vecchio più spento
    e rotto; più fitte e più grandi sulle facce in alto e a nord (+Y), in gruppi che si toccano. Torna peso, giallo, orlo."""
    rg = np.random.default_rng(seme); n = int(900 * densita)
    lo = P.min(0) - 0.05; hi = P.max(0) + 0.05
    nuclei = rg.uniform(lo, hi, (max(3, n // 12), 3))                 # i licheni nascono a gruppi attorno a pochi punti
    C = nuclei[rg.integers(0, len(nuclei), n)] + rg.normal(0, 0.12, (n, 3)); Rr = rg.gamma(2.0, 0.011, n).clip(0.008, 0.07)
    d, i = cKDTree(C).query(P, k=1)
    lobi = 1 + 0.28 * G.rumore_v(P, 70, 2, seme + 1) + 0.12 * G.rumore_v(P, 180, 1, seme + 2)
    q = d / (Rr[i] * lobi)
    esposto = np.clip(smooth(-0.3, 0.7, N[:, 2]) * 0.8 + smooth(-0.4, 0.8, N[:, 1]) * 0.6, 0, 1)
    m = (1 - smooth(0.9, 1.0, q)) * smooth(0.15, 0.55, esposto + 0.15 * G.rumore_v(P, 3, 2, seme + 3))
    centro_rotto = smooth(0.45, 0.0, q) * smooth(0.1, 0.5, G.rumore_v(P, 120, 2, seme + 4))
    giallo = (h01(i, 5) > 0.72)
    orlo = smooth(0.7, 0.92, q) * m
    return m * (1 - 0.6 * centro_rotto), giallo, orlo

def pietra_colore(base, seme, pesante=1.0):
    def f(P, N, c):
        cc = np.repeat(np.asarray(base)[None, :], len(P), 0)
        cc = mescola(cc, smooth(0.3, 0.9, rumore(P, 6, 4, seme)), np.asarray(PIE).mean(0) * 0.8, 0.3)
        cc = cc * (1 + 0.06 * rumore(P, 40, 3, seme + 1))[:, None]
        if COLAT:                     # colature scure verticali sotto le sporgenze
            cc = mescola(cc, (np.abs(N[:, 2]) < 0.4) * smooth(0.55, 0.85, rumore(P * [1, 1, 0.12], 10, 3, seme + 2)), TIN["catrame_scuro"] * 0 + np.asarray(base) * 0.45, 0.5 * COLAT * pesante)
        if LICH:
            m, gi, orlo = rosette(P, N, seme + 3, LICH)
            cc = mescola(cc, m * (~gi), TIN["lichene_grigio"], 0.55); cc = mescola(cc, m * gi, TIN["lichene_giallo"], 0.5)
            cc = np.minimum(cc * (1 + 0.15 * orlo)[:, None], 1)
        if DEC == "dipinto" and pesante >= 1.3:          # tracce di policromia solo su testa e tabernacolo, nei cavi riparati
            cc = mescola(cc, smooth(0.2, 0.6, rumore(P, 5, 3, seme + 4)) * (N[:, 2] < 0.3), TIN["pittura_rossa"], 0.5)
            cc = mescola(cc, smooth(0.3, 0.7, rumore(P, 4, 3, seme + 5)) * (N[:, 2] > 0.3), TIN["intonaco"], 0.45)
        return cc
    return f

SCHEGGE = []
def scheggia(P, N, punti):
    """Schegge dagli spigoli: pezzi mancanti, conca scabra verso l'interno (non macchie)."""
    if not punti: return P, np.zeros(len(P))
    C = np.array([p for p, r in punti]); Rr = np.array([r for p, r in punti])
    d, i = cKDTree(C).query(P); f = np.clip(1 - d / Rr[i], 0, 1)
    dz = 0.035 * f ** 0.7 * (1 + 0.3 * rumore(P, 30, 3, 33))
    return P - N * dz[:, None], f

# ---------------------------------------------------------------- gradini, dado, base
ZT = Z0                                       # quota della faccia sopra dell'ultimo pezzo posato
R_TOP = LF * 1.3 + 0.22                       # mezzo lato del dado
rg_s = np.random.default_rng(SEME_P + 11)
GRAD = []
if NG:
    r_ = R_TOP + 0.12 + PE * NG
    for k in range(NG):
        z0 = ZT - (0.08 if k == 0 else 0.012); z1 = ZT + AL
        bm = prisma(poligono(r_, 0), z0, z1)
        punti = []
        if SCHEG:
            pol = poligono(r_, 0)
            for j in rg_s.choice(len(pol), size=min(len(pol), int(1 + 3 * SCHEG)), replace=False):
                punti.append((np.array([pol[j][0], pol[j][1], z1]), float(rg_s.uniform(0.05, 0.12))))
        def g_loc(P, N, r_=r_, z1=z1, k=k, punti=punti):
            lato = np.abs(N[:, 2]) < 0.6; su = N[:, 2] > 0.6
            th = np.arctan2(P[:, 1], P[:, 0]); u = th * r_
            L_ = rg_s.uniform(0.45, 0.85, 80); o = np.r_[0.0, np.cumsum(L_)] - math.pi * r_ - 0.3 * k
            j = np.clip(np.searchsorted(o, u) - 1, 0, len(L_) - 1); du = np.minimum(u - o[j], o[j + 1] - u)
            giunto = 1 - smooth(0.004, 0.012, du)
            P = P - N * (0.008 * giunto * (lato | su))[:, None]
            if CONS:                       # pedata consumata: incavo al centro della pedata, più sul davanti
                rr = np.maximum(np.abs(P[:, 0]), np.abs(P[:, 1])) if PIA == "quadrata" else np.hypot(P[:, 0], P[:, 1])
                mezzo = smooth(PE * 0.55, 0.0, np.abs(rr - (r_ - PE * 0.5)))
                P[:, 2] -= su * 0.016 * CONS * mezzo * (0.5 + 0.5 * smooth(0.0, -r_, P[:, 1])) * (k < NG - 1 or True)
            P, f = scheggia(P, N, punti)
            return P + N * (0.003 * rumore(P, 14, 3, 40 + k))[:, None]
        def g_col(P, N, c, k=k, r_=r_, punti=punti):
            cc = pietra_colore(PIE[(k + 1) % len(PIE)], 50 + k)(P, N, c)
            th = np.arctan2(P[:, 1], P[:, 0]); u = th * r_
            if punti:
                C = np.array([p for p, r in punti]); Rr = np.array([r for p, r in punti]); d, i = cKDTree(C).query(P); cc = mescola(cc, np.clip(1 - d / Rr[i], 0, 1) > 0.05, TIN["frattura_fresca"], 0.55)
            if CONS: cc = mescola(cc, (N[:, 2] > 0.6) * smooth(0.0, -r_, P[:, 1]), np.minimum(np.asarray(PIE[0]) * 1.15, 1), 0.35 * CONS)
            return mescola(cc, smooth(0.15, 0.0, P[:, 2] - Z0) * smooth(0.0, 0.8, rumore(P, 6, 3, 60)), TIN["muschio"], 0.5)
        nm = oggetto(f"gradino_{k + 1}", bm, PIE[0], vox=0.007, locale=g_loc, extra=g_col, smusso=0.01)
        unisci(nm, "suolo" if k == 0 else f"gradino_{k}"); GRAD.append(nm)
        ZT = z1; r_ -= PE
    if SCHEG: difetto("gradini", "schegge mancanti dagli angoli dei gradini, frattura più chiara", R.dati["segni"]["spigoli_scheggiati"]["motivo"])
    if CONS: difetto("gradini", "pedate consumate al centro e sul davanti", R.dati["segni"]["gradini_consumati"]["motivo"])
    estendi(-r_ - PE * NG - 1.2, r_ + PE * NG + 1.2, -r_ - PE * NG - 1.4, r_ + PE * NG + 1.2)
SOTTO = GRAD[-1] if GRAD else "suolo"
Z_GRAD = ZT; R_GRAD = (R_TOP + 0.12) if NG else 0.0           # pedata del gradino più alto: ci si posano fiori e lume

INCL = (math.radians(float(RR.uniform(2, 6)) * PEND), float(RR.uniform(0, 2 * math.pi))) if PEND else (0.0, 0.0)
def inclina(P, perno):
    """Croce inclinata col terreno: rotazione attorno al perno (piede del fusto)."""
    if not INCL[0]: return P
    a, d = INCL; ax = np.array([math.cos(d), math.sin(d), 0.0]); K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
    Rm = np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K
    return (P - perno) @ Rm.T + perno

if TIPO == "croce_bassa_monolitica":
    PIEDE = np.array([0.0, 0.0, Z0 - 0.25])
elif MAT == "legno" and not NG:
    # cumulo di pietre raccolte attorno al piede della trave
    rg = np.random.default_rng(SEME_P + 21); bms = []
    for i in range(int(rg.integers(22, 32))):
        a = rg.uniform(0, 2 * math.pi); rr = 0.12 + 0.42 * math.sqrt(rg.random()); x, y = rr * math.cos(a), rr * math.sin(a)
        s = rg.uniform(0.07, 0.15); h = (0.42 - rr * 0.6) * rg.uniform(0.6, 1.0)
        bms.append(sfera((x, y, Z0 + max(0.02, h - s * 0.6)), 1.0, (s, s * rg.uniform(0.6, 1), s * 0.65), 2))
    bms.append(sfera((0, 0, Z0), 1.0, (0.45, 0.45, 0.3), 3))
    oggetto("cumulo", fondi(bms), PIE[0], vox=0.009, extra=pietra_colore(PIE[1], 71), locale=lambda P, N: P + N * (0.006 * rumore(P, 12, 3, 72))[:, None])
    unisci("cumulo", "suolo"); ZT = Z0 + 0.3; SOTTO = "cumulo"
    PIEDE = np.array([0.0, 0.0, Z0 - 0.35])
    difetto("base", "cumulo di pietre raccolte attorno al piede della croce", "base della croce di legno (canonico)")
else:
    # dado: blocco squadrato con gli angoli smussati in alto (pietre di fermo), foro per il fusto
    hd = 0.42 + 0.1 * (TIPO != "croce_di_legno_su_base")
    sm = 0.06
    ring = [(R_TOP - sm, -R_TOP), (R_TOP, -R_TOP + sm), (R_TOP, R_TOP - sm), (R_TOP - sm, R_TOP), (-R_TOP + sm, R_TOP), (-R_TOP, R_TOP - sm), (-R_TOP, -R_TOP + sm), (-R_TOP + sm, -R_TOP)]
    bm = prisma([(x * 1.0, y * 1.0) for x, y in [(R_TOP, -R_TOP), (R_TOP, R_TOP), (-R_TOP, R_TOP), (-R_TOP, -R_TOP)]], ZT - 0.012, ZT + hd * 0.7)
    bm2 = prisma(ring, ZT + hd * 0.69, ZT + hd)
    punti = [(np.array([R_TOP * sx, R_TOP * sy, ZT + hd * 0.7]), float(RR.uniform(0.05, 0.1))) for sx, sy in ((1, -1), (-1, -1))][:int(2 * (SCHEG or 0))]
    oggetto("dado", fondi([bm, bm2]), PIE[0], vox=0.006, smusso=0.008, extra=pietra_colore(PIE[2], 81),
            locale=lambda P, N: scheggia(P, N, punti)[0] + N * (0.003 * rumore(P, 12, 3, 82))[:, None])
    unisci("dado", SOTTO); SOTTO = "dado"; ZT = ZT + hd
    PIEDE = np.array([0.0, 0.0, ZT - 0.15])

# ---------------------------------------------------------------- fusto e testa
HTESTA = (0.55 + 0.25 * (HT > 3.5)) * (1.25 if MAT == "legno" else 1.0)       # anche spezzata: il fusto resta lungo quanto era
if TIPO == "croce_bassa_monolitica":
    HTESTA = 0.0; HFUS = HT + 0.25
elif TIPO == "croce_a_lanterna": HFUS = max(1.2, HT - (ZT - Z0) - 0.75 - (0.35 if TES != "testa_spezzata" else 0))
else: HFUS = max(1.0, HT - (ZT - Z0) - HTESTA * 0.3 - (0.25 if TES == "testa_spezzata" else 0.0))
if MAT == "legno": HFUS += 0.15
ZF0 = PIEDE[2]; ZF1 = (ZT if TIPO != "croce_bassa_monolitica" else Z0) + HFUS - (0.0 if TIPO != "croce_bassa_monolitica" else 0.25)
if TIPO == "croce_bassa_monolitica": ZF1 = Z0 + HT

def sezione_fusto(r):
    if FUS == "ottagonale": return [(r / math.cos(math.pi / 8) * math.cos(math.pi / 8 + k * math.pi / 4), r / math.cos(math.pi / 8) * math.sin(math.pi / 8 + k * math.pi / 4)) for k in range(8)]
    if FUS == "tondo": return [(r * math.cos(t), r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 28, endpoint=False)]
    s = r * 0.28                       # quadrato con gli spigoli smussati
    return [(r - s, -r), (r, -r + s), (r, r - s), (r - s, r), (-r + s, r), (-r, r - s), (-r, -r + s), (-r + s, -r)]

def fusto_bm(r0, r1, z0, z1, n=14):
    """Fusto rastremato con un filo di entasi: anelli della sezione dal piede alla cima."""
    bm = bmesh.new(); an = []
    for t in np.linspace(0, 1, n):
        r = r0 + (r1 - r0) * t + 0.006 * math.sin(math.pi * t)
        an.append([bm.verts.new((x, y, z0 + (z1 - z0) * t)) for x, y in sezione_fusto(r)])
    k = len(an[0])
    for A, B in zip(an, an[1:]):
        for i in range(k): bm.faces.new((A[i], A[(i + 1) % k], B[(i + 1) % k], B[i]))
    bm.faces.new(an[0][::-1]); bm.faces.new(an[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm

def legno_colore(seme):
    def f(P, N, c):
        cc = mescola(c, np.full(len(P), 1.0), TIN["legno_argentato"], 0.35 + 0.3 * min(1, (SPACCHI or 0.5)))    # ingrigito, la venatura resta
        cc = mescola(cc, smooth(0.5, 0.9, rumore(P * [1, 1, 0.15], 8, 3, seme)), TIN["trave_scura"], 0.35)
        cc = mescola(cc, smooth(PIEDE[2] + 0.75, PIEDE[2] + 0.3, P[:, 2]), TIN["legno_bagnato"], 0.6)      # al piede bagnato e marcio
        if LICH: m, gi, _ = rosette(P, N, seme + 3, LICH * 0.5); cc = mescola(cc, m, TIN["lichene_grigio"], 0.6)
        return cc
    return f
def spacchi(seme, asse=2):
    """Spacchi lungo la vena del legno esposto: solchi sottili e lunghi, più aperti al centro della faccia."""
    def f(P, N):
        if not SPACCHI: return P
        rg = np.random.default_rng(seme); out = np.zeros(len(P))
        lun = [0, 1, 2]; lun.remove(asse); a, b = lun
        for _ in range(int(4 + 6 * SPACCHI)):
            c_a = rg.uniform(P[:, a].min(), P[:, a].max()); c_b = rg.uniform(P[:, b].min(), P[:, b].max())
            z0, z1 = sorted(rg.uniform(P[:, asse].min(), P[:, asse].max(), 2))
            w = 0.003 * SPACCHI + 0.003
            d = np.minimum(np.abs(P[:, a] - c_a - 0.003 * np.sin(P[:, asse] * 20)), np.abs(P[:, b] - c_b - 0.003 * np.sin(P[:, asse] * 17)))
            dentro = smooth(0.0, 0.08, P[:, asse] - z0) * smooth(0.0, 0.08, z1 - P[:, asse])
            out = np.maximum(out, (1 - smooth(w * 0.4, w, d)) * dentro)
        return P - N * (0.014 * out)[:, None]
    return f

r0 = LF / 2; r1 = LF / 2 * (0.82 if MAT == "pietra" else 1.0)
FRATTURA = TES == "testa_spezzata" and TIPO not in ("croce_bassa_monolitica",)
def frattura_loc(P, N):
    if not FRATTURA: return P
    top = P[:, 2] > ZF1 - 0.06
    # frattura concoide: superficie scabra inclinata, con un dente rimasto da un lato
    rel = (P[:, 0] * 0.6 + P[:, 1] * 0.8) / max(r1, 1e-3)
    dz = -0.09 * smooth(-1.0, 1.0, rel) + 0.025 * rumore(P, 18, 4, 91) + 0.012 * rumore(P, 50, 2, 92)
    P[:, 2] = np.where(top & (N[:, 2] > 0.3), P[:, 2] + dz, P[:, 2])
    return P
def fusto_col(P, N, c):
    cc = pietra_colore(PIE_C, 101, 1.4 if TIPO == "croce_bassa_monolitica" else 1.2)(P, N, c) if MAT == "pietra" else legno_colore(102)(P, N, c)
    if FRATTURA: cc = mescola(cc, (P[:, 2] > ZF1 - 0.12) * (N[:, 2] > 0.3), TIN["frattura_fresca"], 0.7)
    return cc

if TIPO == "croce_bassa_monolitica":
    # croce d'un pezzo: fusto, bracci corti e tozzi, testa arrotondata; un'arma incisa sulla faccia (croci di espiazione)
    br = HT * float(RR.uniform(0.28, 0.36)); tb = LF * float(RR.uniform(0.85, 1.0)); dy = LF * 0.38
    zb = Z0 + HT - tb * 0.5 - tb * float(RR.uniform(0.7, 1.0))
    def braccio_svasato(sx):
        """Braccio corto che si allarga verso la testa (croci a bracci svasati) o dritto."""
        sv = float(RR.uniform(0.0, 0.08)); x0 = sx * r0 * 0.8; x1 = sx * br
        return prisma_xz([(x0, zb - tb / 2), (x1, zb - tb / 2 - sv), (x1, zb + tb / 2 + sv), (x0, zb + tb / 2)][::(1 if sx > 0 else -1)], -dy, dy)
    fusto_m = scatola(-r0, r0, -dy, dy, Z0 - 0.25, Z0 + HT - 0.03)
    bm = fondi([fusto_m, braccio_svasato(1), braccio_svasato(-1)])
    INC = ["coltello", "ascia", "croce_incisa"][int(RR.integers(0, 3))]
    def mono_loc(P, N):
        P = P + N * (0.006 * rumore(P, 5, 3, 111) + 0.0025 * rumore(P, 25, 2, 112))[:, None]      # pietra lavorata a colpi, spigoli consumati
        fr = (N[:, 1] < -0.6) & (P[:, 1] < -dy + 0.02)
        x, z = P[:, 0], P[:, 2] - (Z0 + HT * 0.38)
        if INC == "coltello": m = ((np.abs(x) < 0.012) & (z > -0.02) & (z < 0.22)) | ((np.abs(x) < 0.03) & (z > 0.22) & (z < 0.33) & (np.abs(x) < 0.03 - (z - 0.22) * 0.25))
        elif INC == "ascia": m = ((np.abs(x) < 0.01) & (z > -0.1) & (z < 0.2)) | ((x > 0) & (x < 0.09) & (np.abs(z - 0.16) < 0.04 + x * 0.25))
        else: m = ((np.abs(x) < 0.01) & (np.abs(z - 0.08) < 0.12)) | ((np.abs(z - 0.12) < 0.01) & (np.abs(x) < 0.07))
        return P - N * (0.007 * (m & fr))[:, None]
    oggetto("croce", bm, PIE_C, vox=0.006, smusso=0.035, locale=lambda P, N: inclina(mono_loc(P, N), np.array([0, 0, Z0])), extra=fusto_col)
    impronta("impronta_croce", 0, 0, r0 + 0.08, dy + 0.08, "croce")
    difetto("croce", f"croce monolitica tozza, spigoli consumati, {INC.replace('_', ' ')} incisa sulla faccia davanti", "croci di espiazione dell'Europa centrale (Steinkreuz)")
    ZCIMA = Z0 + HT; ZBR = zb; BR = br
else:
    if MAT == "legno":
        bm = scatola(-r0, r0, -r0 * 0.85, r0 * 0.85, ZF0, ZF1)
        legno_("fusto", bm, 2, extra=fusto_col, locale=lambda P, N: inclina(spacchi(121)(P, N), PIEDE), vox=0.005)
    else:
        oggetto("fusto", fusto_bm(r0, r1, ZF0, ZF1), PIE_C, vox=0.006, smusso=0.0, extra=fusto_col,
                locale=lambda P, N: inclina(frattura_loc(P + N * (0.003 * rumore(P, 10, 3, 122))[:, None], N), PIEDE))
    unisci("fusto", SOTTO)
    if DEC == "scolpito" and MAT == "pietra":           # modanature: due anelli al piede e un collarino sotto la testa
        for k, (z, h) in enumerate(((ZT + 0.02, 0.06), (ZT + 0.12, 0.035), (ZF1 - 0.12 if not FRATTURA else ZF1 - 0.55, 0.05))):
            rr = r0 + (r1 - r0) * (z - ZF0) / (ZF1 - ZF0)
            oggetto(f"modanatura_{k + 1}", fusto_bm(rr + 0.022, rr + 0.018, z, z + h, n=3), PIE_C, vox=0.004, smusso=0.006, extra=pietra_colore(PIE_C, 131 + k),
                    locale=lambda P, N: inclina(P, PIEDE)); unisci(f"modanatura_{k + 1}", "fusto")
    ZCIMA = ZF1; BR = 0; ZBR = ZF1
    if FRATTURA:
        difetto("testa", "testa spezzata: resta il fusto con la frattura scabra e chiara in cima", R.dati["segni"].get("licheni", {}) and "molte croci di mercato e di sagrato sono arrivate senza testa (Riforma, fulmini, gelo)")

# testa della croce
def testa_croce(zc, alt, larg, spess, nome="testa", legno_=False):
    """Croce latina, a cerchio o trilobata: bracci, eventuale anello e lobi; zc = centro dell'incrocio.
    Di legno la traversa è una trave a parte (incastro a mezzo legno), più bassa del fusto."""
    tb = spess * (0.9 if not legno_ else 0.75); bms = []
    bms.append(prisma_xz([(-tb / 2, zc - alt * 0.38), (tb / 2, zc - alt * 0.38), (tb / 2, zc + alt * 0.3), (-tb / 2, zc + alt * 0.3)], -spess / 2, spess / 2))
    bms.append(prisma_xz([(-larg / 2, zc - tb / 2), (larg / 2, zc - tb / 2), (larg / 2, zc + tb / 2), (-larg / 2, zc + tb / 2)], -spess / 2, spess / 2))
    if TES == "croce_a_cerchio":
        rr = larg * 0.32; th = np.linspace(0, 2 * math.pi, 64)
        bms.append(muovi(tubo(np.c_[rr * np.cos(th), np.zeros(64), rr * np.sin(th)], tb * 0.28, 10), None, (0, 0, zc)))
    if TES == "croce_trilobata":
        for (x, z, ax) in ((larg / 2, zc, 0), (-larg / 2, zc, 0), (0, zc + alt * 0.62, 1)):
            if ax == 1: z = zc + alt * 0.3 - tb * 0.25
            for k in (-1, 0, 1):
                off = (0, k * tb * 0.45) if ax == 0 else (k * tb * 0.45, 0)
                cx = x + (tb * 0.25 * np.sign(x) if ax == 0 else off[0]); cz = z + (off[1] if ax == 0 else tb * 0.25)
                bms.append(muovi(rivolta([(0.0, -spess / 2), (tb * 0.32, -spess / 2), (tb * 0.32, spess / 2), (0.0, spess / 2)], 20), np.array([[1.0, 0, 0], [0, 0, 1], [0, -1, 0]]), (cx, 0, cz)))
    return fondi(bms)

if TIPO not in ("croce_bassa_monolitica",) and not FRATTURA and TIPO != "croce_a_lanterna":
    alt = HTESTA; larg = alt * R.misura("braccio_su_altezza_testa"); sp = LF * (0.75 if MAT == "pietra" else 0.8)
    if MAT == "legno": larg = max(larg, 1.0); alt = max(alt, 0.75)
    zc = ZF1 + alt * 0.38 - 0.04
    larg = max(larg, alt * 0.75)
    if MAT == "legno":
        zc = ZF1 - alt * 0.3; tb = LF * 0.8
        bm = scatola(-larg / 2, larg / 2, -r0 * 0.85 - 0.012, r0 * 0.85 + 0.012, zc - tb / 2, zc + tb / 2)
        legno_("testa", bm, 0, extra=legno_colore(141), locale=lambda P, N: inclina(spacchi(142, 0)(P, N), PIEDE), vox=0.005)
        # chiodi di ferro forgiato a testa quadra sull'incastro
        ferro("chiodi_testa", fondi([scatola(x - 0.012, x + 0.012, -r0 * 0.85 - 0.018, -r0 * 0.85 - 0.008, z - 0.012, z + 0.012) for x, z in ((-0.035, zc - 0.03), (0.035, zc + 0.03))]),
              vox=0.0015, locale=lambda P, N: inclina(P, PIEDE)); unisci("chiodi_testa", "testa")
    else: bm = testa_croce(zc, alt, larg, sp, legno_=False)
    if MAT == "legno": pass
    else:
        def t_loc(P, N):
            P = P + N * (0.004 * rumore(P, 12, 3, 143))[:, None]
            if DEC == "scolpito":          # medaglione all'incrocio con una croce a rilievo, sulle due facce
                x, z = P[:, 0], P[:, 2] - zc; fac = np.abs(N[:, 1]) > 0.7
                m = (np.hypot(x, z) < sp * 0.5) & ~(((np.abs(x) < sp * 0.08) | (np.abs(z) < sp * 0.08)) & (np.hypot(x, z) < sp * 0.4))
                P = P - N * (0.008 * (m & fac))[:, None]
            return inclina(P, PIEDE)
        oggetto("testa", bm, PIE_C, vox=0.005, extra=pietra_colore(PIE_C, 144, 1.4), locale=t_loc, smusso=0.0)
    unisci("testa", "fusto"); ZCIMA = (zc + alt * 0.3) if MAT != "legno" else ZF1; ZBR = zc; BR = larg / 2
    difetto("testa", {"croce_latina": "croce latina", "croce_a_cerchio": "croce con l'anello attorno all'incrocio", "croce_trilobata": "croce coi bracci a tre lobi"}.get(TES, TES)
            + (", medaglione scolpito all'incrocio" if DEC == "scolpito" and MAT == "pietra" else ""), "testa della scheda delle variabili")
    if MAT == "legno" and RR.random() < 0.6:       # tettuccio di due tavole sopra l'incrocio (croci di crocevia d'oltralpe)
        bms = []; ang = math.radians(35); Lb = 0.3; zcol = ZCIMA + 0.035
        for sx in (-1, 1):
            b = scatola(0.0, Lb, -r0 * 1.9, r0 * 1.9, -0.011, 0.011)
            for v in b.verts:
                x, y, z = v.co; v.co = Vector((sx * (x * math.cos(ang) + 0.004), y, zcol - x * math.sin(ang) + z))
            bms.append(b)
        bms.append(scatola(-0.012, 0.012, -r0 * 1.9, r0 * 1.9, ZCIMA - 0.004, zcol + 0.01))      # colmo che regge le due tavole
        legno_("tettuccio", fondi(bms), 1, extra=legno_colore(145), locale=lambda P, N: inclina(P, PIEDE), vox=0.004); unisci("tettuccio", "fusto")
        difetto("testa", "tettuccio di due tavole sopra la croce, contro la pioggia", "croci di crocevia di legno (canonico)")

if TIPO == "croce_a_lanterna":
    # tabernacolo: blocco con quattro nicchie ad arco, tettuccio a piramide, crocetta in cima
    wl = LF * 1.9; hl = 0.62; zl = ZF1 - 0.02
    nicchie = []
    for k, (nx, ny) in enumerate(((0, -1), (1, 0), (0, 1), (-1, 0))):
        pts = [(-wl * 0.28, 0.1), (wl * 0.28, 0.1), (wl * 0.28, hl * 0.6)] + [(wl * 0.28 * math.cos(t), hl * 0.6 + wl * 0.28 * math.sin(t)) for t in np.linspace(0, math.pi, 14)] + [(-wl * 0.28, hl * 0.6)]
        b = prisma_xz(pts, -0.08, 0.08)
        Mn = rot_z(math.atan2(nx, -ny)); muovi(b, Mn, (nx * wl / 2, ny * wl / 2, zl)); nicchie.append(b)
    bm = sottrai(scatola(-wl / 2, wl / 2, -wl / 2, wl / 2, zl, zl + hl), nicchie)
    tetto = prisma([(-wl / 2 - 0.05, -wl / 2 - 0.05), (wl / 2 + 0.05, -wl / 2 - 0.05), (wl / 2 + 0.05, wl / 2 + 0.05), (-wl / 2 - 0.05, wl / 2 + 0.05)], zl + hl - 0.01, zl + hl + 0.06)
    piramide = bmesh.new(); vs = [piramide.verts.new((x, y, zl + hl + 0.055)) for x, y in [(-wl / 2, -wl / 2), (wl / 2, -wl / 2), (wl / 2, wl / 2), (-wl / 2, wl / 2)]]
    ap = piramide.verts.new((0, 0, zl + hl + 0.055 + wl * 0.7))
    for i in range(4): piramide.faces.new((vs[i], vs[(i + 1) % 4], ap))
    piramide.faces.new(vs[::-1]); bmesh.ops.recalc_face_normals(piramide, faces=piramide.faces)
    def lan_col(P, N, c):
        cc = pietra_colore(PIE_C, 151, 1.3)(P, N, c)
        # figure intraviste nelle nicchie: dentro più scuro, con una sagoma chiara dipinta
        dentro = (np.maximum(np.abs(P[:, 0]), np.abs(P[:, 1])) < wl / 2 - 0.02) & (P[:, 2] < zl + hl - 0.05)
        return mescola(cc, dentro, np.asarray(PIE_C) * 0.55, 0.7)
    oggetto("lanterna", fondi([bm, tetto, piramide]), PIE_C, vox=0.005, extra=lan_col, locale=lambda P, N: inclina(P + N * (0.003 * rumore(P, 12, 3, 152))[:, None], PIEDE))
    unisci("lanterna", "fusto")
    # figurette nelle nicchie: statuine semplificate (corpo a campana, testa), come le figure consumate dei tabernacoli
    bms = []
    for k, (nx, ny) in enumerate(((0, -1), (1, 0), (0, 1), (-1, 0))):
        cx, cy = nx * (wl / 2 - 0.07), ny * (wl / 2 - 0.07)
        bms.append(muovi(G.rivolta([(0.0, 0.0), (0.05, 0.0), (0.045, 0.1), (0.03, 0.22), (0.0, 0.22)], 16), None, (cx, cy, zl + 0.1)))
        bms.append(sfera((cx, cy, zl + 0.27), 0.035, (1, 1, 1.15), 2))
    oggetto("figurette", fondi(bms), PIE_C, vox=0.004, extra=pietra_colore(np.asarray(PIE_C) * 0.85, 153), locale=lambda P, N: inclina(P, PIEDE)); unisci("figurette", "lanterna")
    ZCIMA = zl + hl + 0.055 + wl * 0.7
    if TES != "testa_spezzata":
        alt = 0.42; larg = 0.28; zc = ZCIMA + 0.1
        oggetto("testa", testa_croce(zc, alt, larg, 0.07), PIE_C, vox=0.004, extra=pietra_colore(PIE_C, 154, 1.4), locale=lambda P, N: inclina(P, PIEDE)); unisci("testa", "lanterna")
        ZCIMA = zc + alt * 0.3; ZBR = zc; BR = larg / 2
    else:
        difetto("testa", "la crocetta in cima al tabernacolo è caduta: resta il perno di ferro", "molte croci sono arrivate senza testa")
        ferro("perno", asta([(0, 0, ZCIMA - 0.05), (0, 0, ZCIMA + 0.07)], 0.02, 0.02)); unisci("perno", "lanterna")
    difetto("testa", "tabernacolo a quattro nicchie ad arco con figurette consumate, tettuccio a piramide", "croce a lanterna (canonico)")

# ---------------------------------------------------------------- loggia attorno alla croce
if TIPO == "loggia_della_croce":
    # Loggia: pali su plinti attorno ai gradini, anello di travi, puntoni sugli spigoli che si incontrano su un monaco
    # appeso sopra la testa della croce, falde piane di scandole su listelli. La croce sta tutta sotto il tetto.
    NPL = R.scelta("pali_loggia"); RL = (R_TOP + 0.12 + PE * NG) + 0.5; PT = math.radians(R.misura("pendenza_tettoia"))
    HEL = max(2.3, ZCIMA - Z0 - 0.35)                       # altezza della trave: la testa della croce sale fra i puntoni
    ZTR = Z0 + HEL; ST = 0.16; SP_ = 0.45                     # trave alta 16 cm, sporto delle falde
    ANG = [2 * math.pi * k / NPL + math.pi / NPL for k in range(NPL)]
    pali = []
    for k, a in enumerate(ANG):
        x, y = RL * math.cos(a), RL * math.sin(a); zp = zq(x, y)
        oggetto(f"plinto_{k + 1}", scatola(x - 0.15, x + 0.15, y - 0.15, y + 0.15, zp - 0.05, zp + 0.14), PIE[1], vox=0.005, smusso=0.012, extra=pietra_colore(PIE[1], 160 + k))
        impronta(f"impronta_plinto_{k + 1}", x, y, 0.19, 0.19, f"plinto_{k + 1}")      # pezza fitta: col suolo a passo 2,5 cm il contatto si misurava a 4-5 mm
        nm = legno_(f"palo_loggia_{k + 1}", asta([(x, y, zp + 0.13), (x, y, ZTR + 0.01)], 0.15, 0.15), 2, vox=0.005, extra=legno_colore(161 + k))
        unisci(nm, f"plinto_{k + 1}"); pali.append((x, y))
        # saette fra palo e trave: due per palo, nel piano della trave
        for j, b in enumerate((a - math.pi / NPL, a + math.pi / NPL)):
            pass
    for k in range(NPL):
        (xa, ya), (xb, yb) = pali[k], pali[(k + 1) % NPL]
        ux, uy = xb - xa, yb - ya; L_ = math.hypot(ux, uy); ux, uy = ux / L_, uy / L_
        legno_(f"trave_loggia_{k + 1}", asta([(xa - ux * 0.12, ya - uy * 0.12, ZTR + ST / 2), (xb + ux * 0.12, yb + uy * 0.12, ZTR + ST / 2)], 0.15, ST), 0, vox=0.005, extra=legno_colore(171 + k))
        unisci(f"trave_loggia_{k + 1}", f"palo_loggia_{k + 1}", f"palo_loggia_{(k + 1) % NPL + 1}")
        for j, (xp, yp, sg) in enumerate(((xa, ya, 1), (xb, yb, -1))):          # saette
            nm = legno_(f"saetta_{k + 1}_{j + 1}", asta([(xp + sg * ux * 0.06, yp + sg * uy * 0.06, ZTR - 0.42), (xp + sg * ux * 0.45, yp + sg * uy * 0.45, ZTR + 0.02)], 0.09, 0.09), 0, vox=0.004, extra=legno_colore(181 + 2 * k + j))
            unisci(nm, f"palo_loggia_{k + 1 if sg > 0 else (k + 1) % NPL + 1}", f"trave_loggia_{k + 1}")
    # monaco al centro, sopra la croce: i puntoni degli spigoli si appoggiano lì
    RHIP = RL + 0.04; ZCOL = ZTR + ST + RHIP * math.tan(PT)
    legno_("monaco_loggia", asta([(0, 0, ZCOL - 0.55), (0, 0, ZCOL + 0.06)], 0.16, 0.16), 2, vox=0.005, extra=legno_colore(191))
    for k, (x, y) in enumerate(pali):
        nm = legno_(f"puntone_loggia_{k + 1}", asta([(x * 1.0 + x / RL * SP_, y + y / RL * SP_, ZTR + ST - SP_ * math.tan(PT) + 0.02), (x * 0.05, y * 0.05, ZCOL - 0.02)], 0.1, 0.13), 0, vox=0.005, extra=legno_colore(201 + k))
        unisci(nm, f"trave_loggia_*", "monaco_loggia")
    # falde: per ogni lato un piano dal colmo alla gronda, con le scandole a corsi sfalsati e qualche scandola mancante
    RT = RHIP + SP_; ZG_ = ZTR + ST + 0.075 - SP_ * math.tan(PT)          # sopra i puntoni (13 cm) e i listelli
    HR = RT * math.tan(PT)
    rgm = np.random.default_rng(SEME_P + 172); MANCA = []
    falde = []
    for k in range(NPL):
        a0, a1 = ANG[k], ANG[(k + 1) % NPL] + (2 * math.pi if k == NPL - 1 else 0)
        ca, sa, cb, sb = math.cos(a0), math.sin(a0), math.cos(a1), math.sin(a1)
        def fxy(S, T, ca=ca, sa=sa, cb=cb, sb=sb):
            rr = RT * (1 - S); return rr * ((1 - T) * ca + T * cb), rr * ((1 - T) * sa + T * sb)
        lato = 2 * RT * math.sin(math.pi / NPL)
        def fz(S, T, lato=lato, k=k):
            EX = 0.11 / (RT / math.cos(math.pi / NPL)); kk = np.floor(S / EX); f = S / EX - kk
            larg = 0.12 + 0.0 * kk; u = (T - 0.5) * lato * (1 - S) + (kk % 2) * 0.06
            iu = np.floor(u / larg); fy = u / larg - iu
            cel = (np.sin(iu * 12.9898 + kk * 78.233 + k * 3.1) * 43758.5453) % 1
            manca = (cel > 1 - 0.03 * (MUSCH or 0.5)) & (S > 0.08) & (S < 0.85)
            h = (0.016 * (1 - f) + 0.004) * (1 - 0.8 * manca) - 0.004 * (1 - smooth(0.0, 0.08, np.minimum(fy, 1 - fy)))
            return ZG_ + S * HR + h + 0.004 * cel
        Ss = np.arange(0, 1 + 1e-6, 0.004); Ts = np.arange(0, 1 + 1e-6, 1 / 200)
        falde.append(griglia(Ss, Ts, fz, fxy))
    def sc_col(P, N, c):
        cc = mescola(np.repeat(TIN["legno_grigio"][None, :], len(P), 0), smooth(0.2, 0.8, rumore(P, 9, 4, 172)), TIN["trave_scura"], 0.3)
        cc = cc * (1 + 0.12 * rumore(P * [6, 6, 1], 2, 3, 174))[:, None]
        if MUSCH: cc = mescola(cc, smooth(0.0, 0.6, rumore(P, 3, 4, 173)) * smooth(-0.2, 0.6, P[:, 1] / RT), TIN["muschio"], 0.55 * MUSCH)
        return cc
    pezzo("tetto_loggia", fondi(falde), 0.004, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["legno_grigio"], foglio=0.014, extra=sc_col)
    for f_ in falde: pass
    unisci("tetto_loggia", "puntone_loggia_*")
    # coppo di colmo: cappuccio di tavole sulla punta
    oggetto("cappuccio_loggia", muovi(G.rivolta([(0.0, ZG_ + HR + 0.012), (0.2, ZG_ + HR + 0.012 - 0.2 * math.tan(PT)), (0.2, ZG_ + HR + 0.04 - 0.2 * math.tan(PT)), (0.0, ZG_ + HR + 0.09)], NPL), rot_z(math.pi / NPL)), TIN["legno_grigio"], vox=0.004, extra=sc_col)
    unisci("cappuccio_loggia", "tetto_loggia")
    estendi(-RT - 0.8, RT + 0.8, -RT - 0.8, RT + 0.8)
    difetto("loggia", f"loggia su {NPL} pali con plinti di pietra e saette, puntoni sugli spigoli fino al monaco, falde di scandole: la croce sta sotto", "croci di mercato con la tettoia (XV sec.)")

# ---------------------------------------------------------------- cose addosso
if ADD == "fiori_e_ghirlande":
    rg = np.random.default_rng(SEME_P + 181); bms = []
    zg = (ZBR if BR else ZCIMA - 0.3) if TIPO != "loggia_della_croce" else ZT + 1.0
    _tz = (zg - 0.15 - ZF0) / max(ZF1 - ZF0, 1e-3)
    rr = (r0 + (r1 - r0) * _tz + 0.014) if TIPO != "croce_bassa_monolitica" else (max(r0, dy) + 0.016)
    th = np.linspace(0, 2 * math.pi, 80); ring = np.c_[rr * np.cos(th), rr * 0.9 * np.sin(th), zg - 0.15 + 0.03 * np.sin(th * 3)]
    bms.append(tubo(ring, 0.022, 8))
    for i in range(60):
        t = rg.uniform(0, 2 * math.pi); p = np.array([rr * math.cos(t), rr * 0.9 * math.sin(t), zg - 0.15 + 0.03 * math.sin(t * 3)]) + rg.normal(0, 0.01, 3)
        bms.append(sfera(p, rg.uniform(0.012, 0.022), (1, 1, 0.7), 1))
    oggetto("ghirlanda", fondi(bms), TIN["verde_scuro"], vox=0.003, extra=lambda P, N, c: mescola(mescola(c, smooth(0.7, 0.9, rumore(P, 60, 2, 182)), TIN["fiore_giallo"], 0.9), smooth(0.75, 0.92, rumore(P, 55, 2, 183)), TIN["fiore_bianco"], 0.9),
            locale=lambda P, N: inclina(P, PIEDE)); unisci("ghirlanda", "fusto" if TIPO != "croce_bassa_monolitica" else "croce")
    # mazzo di fiori di campo posato sul gradino o al piede
    sul_gradino = NG > 0 and TIPO != "loggia_della_croce"
    xf, yf = 0.05, (-(R_TOP + 0.06) if sul_gradino else -(r0 + 0.25))
    zf = Z_GRAD if sul_gradino else zq(xf + 0.15, yf)
    def zl(x, y): return (Z_GRAD if sul_gradino else zq(x, y))
    bms = [tubo([(xf + 0.01 * i, yf, zl(xf, yf) + 0.0025), (xf + 0.14 + 0.01 * i, yf - 0.015 * (i - 3), zl(xf + 0.14, yf) + 0.004), (xf + 0.28 + 0.02 * i, yf - 0.03 * (i - 3), zl(xf + 0.28, yf) + 0.012)], 0.0035, 5) for i in range(7)]
    bms += [sfera((xf + 0.28 + 0.02 * i, yf - 0.03 * (i - 3), zl(xf + 0.28, yf) + 0.02), 0.018, (1, 1, 0.6), 1) for i in range(7)]
    oggetto("mazzo_fiori", fondi(bms), TIN["stelo"], vox=0.002, extra=lambda P, N, c: mescola(c, smooth(xf + 0.24, xf + 0.27, P[:, 0]), TIN["fiore_viola"], 0.9))
    unisci("mazzo_fiori", GRAD[-1] if sul_gradino else "suolo")
    difetto("addosso", "ghirlanda di fronde e fiori legata al fusto, mazzo di fiori di campo al piede", "addosso della scheda delle variabili")
elif ADD == "bandi_affissi":
    # tavoletta legata al fusto con i fogli dei bandi inchiodati sopra
    zb_ = (ZT + 1.25) if TIPO != "croce_bassa_monolitica" else Z0 + HT * 0.45
    _t = (zb_ - ZF0) / max(ZF1 - ZF0, 1e-3); yb = -((r0 * 0.85 if MAT == "legno" else r0 + (r1 - r0) * _t) - 0.002) if TIPO != "croce_bassa_monolitica" else -(r0 * 0.96 + 0.006)
    legno_("tavoletta_bandi", scatola(-0.24, 0.24, yb - 0.02, yb, zb_ - 0.2, zb_ + 0.2), 2, extra=legno_colore(191), vox=0.004, locale=lambda P, N: inclina(P, PIEDE))
    unisci("tavoletta_bandi", "fusto" if TIPO != "croce_bassa_monolitica" else "croce")
    for k, (x, z, w, h) in enumerate(((-0.12, zb_ + 0.04, 0.18, 0.24), (0.1, zb_ - 0.02, 0.17, 0.22), (-0.02, zb_ - 0.12, 0.14, 0.12))):
        bm = griglia(np.arange(-w / 2, w / 2 + 1e-6, 0.008), np.arange(-h / 2, h / 2 + 1e-6, 0.008), lambda X, Y: np.zeros_like(X), None)
        for v in bm.verts: xx, zz = v.co.x, v.co.y; v.co = Vector((x + xx, yb - 0.0205 - 0.004 * (abs(xx) / w + (zz + h / 2) / h * 0.5) ** 2 * (1 if k != 1 else 2.5), z + zz))
        bm.normal_update()
        def foglio_col(P, N, c, x=x, z=z, w=w, h=h):
            righe = (np.abs(((P[:, 2] - z) / 0.012) % 1 - 0.5) < 0.15) & (np.abs(P[:, 0] - x) < w * 0.38) & (np.abs(P[:, 2] - z) < h * 0.4)
            cc = mescola(c, righe.astype(float) * smooth(0.0, 0.5, rumore(P, 90, 2, 192) + 0.5), TIN["inchiostro"], 0.7)
            return mescola(cc, smooth(0.4, 0.9, rumore(P, 8, 3, 193)), TIN["polvere"], 0.4)
        nm = oggetto(f"bando_{k + 1}", bm, TIN["carta_bando"], foglio=0.0012, extra=foglio_col, locale=lambda P, N: inclina(P, PIEDE)); unisci(nm, "tavoletta_bandi")
    for k, z in enumerate((zb_ + 0.12, zb_ - 0.12)):          # corda che lega la tavoletta al fusto
        rr = r0 + (r1 - r0) * _t + 0.002; th = np.linspace(0, 2 * math.pi, 40)
        oggetto(f"legatura_bandi_{k + 1}", tubo(np.c_[(rr + 0.012) * np.cos(th), (rr + 0.012) * np.sin(th) - 0.01, z + 0 * th], 0.006, 6), TIN["corda"], vox=0.002, locale=lambda P, N: inclina(P, PIEDE))
        unisci(f"legatura_bandi_{k + 1}", "tavoletta_bandi")
    difetto("addosso", "tavoletta legata al fusto con tre bandi inchiodati, uno sollevato dal vento", "alla croce del mercato si leggevano e si affiggevano i bandi")
elif ADD == "lume_votivo":
    # lanterna di ferro e corno posata sul gradino più alto (o al piede)
    sul_gradino = NG > 0 and TIPO != "loggia_della_croce"
    xl, yl = R_TOP * 0.55, (-(R_TOP + 0.06 + 0.08) if sul_gradino else -(max(r0, R_TOP if TIPO != "croce_bassa_monolitica" else r0) + 0.2))
    zl0 = Z_GRAD if sul_gradino else zq(xl, yl) - 0.006
    s = 0.07; hL = 0.2; bms = []
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)): bms.append(asta([(xl + sx * s, yl + sy * s, zl0), (xl + sx * s, yl + sy * s, zl0 + hL)], 0.008, 0.008))
    bms.append(scatola(xl - s - 0.01, xl + s + 0.01, yl - s - 0.01, yl + s + 0.01, zl0 - 0.002, zl0 + 0.012))
    bms.append(prisma([(xl - s - 0.01, yl - s - 0.01), (xl + s + 0.01, yl - s - 0.01), (xl + s + 0.01, yl + s + 0.01), (xl - s - 0.01, yl + s + 0.01)], zl0 + hL, zl0 + hL + 0.015))
    th = np.linspace(0, math.pi, 16); bms.append(tubo(np.c_[xl + 0.05 * np.cos(th), yl + 0 * th, zl0 + hL + 0.015 + 0.05 * np.sin(th)], 0.004, 6))
    ferro("lume", fondi(bms), vox=0.002); unisci("lume", GRAD[-1] if sul_gradino else "suolo")
    oggetto("lume_corno", scatola(xl - s + 0.002, xl + s - 0.002, yl - s + 0.002, yl + s - 0.002, zl0 + 0.012, zl0 + hL), TIN["corno_lastra"], vox=0.003); unisci("lume_corno", "lume")
    oggetto("lume_candela", G.rivolta([(0.0, zl0 + 0.012), (0.02, zl0 + 0.012), (0.02, zl0 + 0.09), (0.0, zl0 + 0.09)], 16) if False else muovi(G.rivolta([(0.0, 0.0), (0.02, 0.0), (0.02, 0.08), (0.0, 0.08)], 16), None, (xl, yl, zl0 + 0.012)), TIN["cera"], vox=0.002); unisci("lume_candela", "lume")
    difetto("addosso", "lume votivo di ferro con le lastre di corno e la candela, posato al piede della croce", "addosso della scheda delle variabili")
elif ADD == "ex_voto_appesi":
    rg = np.random.default_rng(SEME_P + 195); n = 0
    za = (ZBR - 0.06) if BR else ZCIMA - 0.4; xs_ = np.linspace(-BR * 0.85, BR * 0.85, 5) if BR else np.linspace(-r0, r0, 3)
    LANT = TIPO == "croce_a_lanterna" and not BR
    if LANT: za = zl + hl - 0.006; xs_ = np.linspace(-wl * 0.35, wl * 0.35, 3)
    for k, x in enumerate(xs_):
        if abs(x) < r0 + 0.02 and BR: continue
        lun = rg.uniform(0.12, 0.3); y = 0.0 if not LANT else -(wl / 2 + 0.03)
        oggetto(f"nastro_{k + 1}", tubo([(x, y, za + 0.01), (x + 0.01, y - 0.005, za - lun)], 0.004, 5), [TIN["nastro_rosso"], TIN["lino_grezzo"], TIN["pittura_blu"]][k % 3], vox=0.002, locale=lambda P, N: inclina(P, PIEDE))
        unisci(f"nastro_{k + 1}", "testa" if BR else ("lanterna" if LANT else "fusto"))
        # placchetta votiva di metallo a forma di cuore o di occhio appesa al nastro
        b = prisma([(0.035 * math.sin(t) ** 3 * 1.3, 0.03 * math.cos(t) - 0.012 * math.cos(2 * t) - 0.005 * math.cos(3 * t)) for t in np.linspace(0, 2 * math.pi, 24, endpoint=False)], -0.002, 0.002)
        muovi(b, np.array([[1.0, 0, 0], [0, 0, 1], [0, -1, 0]]), (x + 0.01, y - 0.005, za - lun - 0.025))
        ferro(f"ex_voto_{k + 1}", b, vox=0.0015, extra=lambda P, N, c: mescola(c, np.ones(len(P)), TIN["ottone"], 0.6), locale=lambda P, N: inclina(P, PIEDE)); unisci(f"ex_voto_{k + 1}", f"nastro_{k + 1}"); n += 1
    difetto("addosso", f"{n} ex voto di lamina a cuore appesi ai bracci con nastri", "addosso della scheda delle variabili")

# ---------------------------------------------------------------- vicini
RB = (R_TOP + 0.12 + PE * NG) if NG else 0.5
if VIC == "panca_di_pietra":
    yp = RB + 0.55 if TIPO != "loggia_della_croce" else RB + 0.25; Lp = 1.4
    for k, sx in enumerate((-1, 1)):
        x = sx * (Lp / 2 - 0.2)
        oggetto(f"panca_sostegno_{k + 1}", scatola(x - 0.12, x + 0.12, yp - 0.15, yp + 0.15, zq(x, yp) - 0.06, Z0 + 0.38), PIE[1], vox=0.006, smusso=0.01, extra=pietra_colore(PIE[1], 201 + k))
        unisci(f"panca_sostegno_{k + 1}", "suolo")
    oggetto("panca_lastra", scatola(-Lp / 2, Lp / 2, yp - 0.2, yp + 0.2, Z0 + 0.375, Z0 + 0.46), PIE[2], vox=0.006, smusso=0.012, extra=pietra_colore(PIE[2], 203),
            locale=lambda P, N: P - N * ((N[:, 2] > 0.6) * 0.008 * smooth(0.4, 0.0, np.abs(P[:, 0])))[:, None]); unisci("panca_lastra", "panca_sostegno_*")
    estendi(-Lp, Lp, yp - 0.6, yp + 0.8)
    difetto("vicino", "panca di una lastra di pietra su due blocchi, consumata al centro, dietro la croce", "vicino della scheda delle variabili")
elif VIC == "recinto_basso":
    RR_ = RB + 0.35 if TIPO != "loggia_della_croce" else RL + 0.35; npal = 8 if PIA != "quadrata" or not NG else 8
    pts = [(RR_ * math.cos(math.pi / 8 + 2 * math.pi * k / npal), RR_ * math.sin(math.pi / 8 + 2 * math.pi * k / npal)) for k in range(npal)]
    for k, (x, y) in enumerate(pts):
        nm = legno_(f"paletto_{k + 1}", asta([(x, y, zq(x, y) - 0.06), (x, y, Z0 + 0.62)], 0.08, 0.08), 2, vox=0.004, extra=legno_colore(211 + k)); unisci(nm, "suolo")
    for k in range(npal):
        if k == 0: continue                           # varco davanti per arrivare alla croce
        (xa, ya), (xb, yb) = pts[k], pts[(k + 1) % npal]
        for j, z in enumerate((Z0 + 0.3, Z0 + 0.55)):
            nm = legno_(f"traverso_{k + 1}_{j + 1}", asta([(xa, ya, z), (xb, yb, z)], 0.045, 0.06, tondo=(j == 0)), 0, vox=0.004, extra=legno_colore(231 + k)); unisci(nm, "paletto_*")
    estendi(-RR_ - 0.6, RR_ + 0.6, -RR_ - 0.8, RR_ + 0.6)
    difetto("vicino", f"recinto basso di {npal} paletti con due traversi, varco davanti", "vicino della scheda delle variabili")
elif VIC == "albero_piantato":
    # Albero piantato accanto alla croce: dal generatore degli alberi della libreria (albero.py), come fa il pozzo;
    # specie da piazza e da sagrato (tiglio, olmo, castagno giovani; tiglio adulto), stagione del contesto.
    import subprocess, tempfile, sys as _sys
    rg = np.random.default_rng(SEME_P + 241); xa, ya = RB + 2.6, RB * 0.4 + 1.2
    _se = R.dati["albero_vicino"]["specie_eta"]; sp_a, et_a = _se[int(rg.integers(len(_se)))]
    stg = {"primavera": "primavera_foglie_nuove_o_fiori", "autunno": "autunno_foglie_colorate", "inverno": "inverno_spoglio"}.get(CTX.get("V-STG") if isinstance(CTX, dict) else None, "estate_piena_chioma")
    out = tempfile.mkdtemp(prefix="albero_croce_")
    env = dict(os.environ, SCHEDE=json.dumps({"specie": sp_a, "età": et_a, "portamento": "isolato", "al_piede": "erba", "stagione": stg}), CONTESTO="{}")
    r_ = subprocess.run([_sys.executable, os.path.join(os.path.dirname(os.path.abspath(legno.__file__)), "albero.py"), str(SEME_P % 100000 + 7), out],
                        env=env, capture_output=True, text=True, timeout=900)
    if "ALBERO OK" in r_.stdout:
        with bpy.data.libraries.load(os.path.join(out, "albero.blend")) as (src, dst): dst.objects = [n for n in src.objects if n not in ("erba", "terra")]
        za = zq(xa, ya) - 0.03
        for o in dst.objects:
            if o is None: continue
            bpy.context.scene.collection.objects.link(o); o.location = (o.location[0] + xa, o.location[1] + ya, o.location[2] + za); o["albero_vicino"] = 1
            o.name = "piante_albero_" + o.name           # il set non sfoltisce le «piante…»: l'albero ha già la sua maglia leggera
        ing = json.load(open(os.path.join(out, "albero.json"), encoding="utf-8"))["ingombro_m"]
        estendi(xa - ing[0] / 2 - 0.3, xa + ing[0] / 2 + 0.3, ya - ing[1] / 2 - 0.3, ya + ing[1] / 2 + 0.3)
        difetto("vicino", f"{sp_a} {et_a} alto {ing[2]:.1f} m piantato accanto alla croce (generatore degli alberi)", "vicino della scheda delle variabili")
    else:
        non_si_applica("vicino_croce", "albero non riuscito: " + (r_.stderr or r_.stdout)[-160:])
        R.registro.setdefault("avvisi", []).append("albero vicino non riuscito")

# ---------------------------------------------------------------- suolo
xm, xM, ym, yM = EXT
bm = griglia(np.arange(xm, xM + 1e-6, 0.025), np.arange(ym, yM + 1e-6, 0.025), quota)
for f in bm.faces: f.normal_flip()
def colore_suolo(P, N, c):
    X, Y = P[:, 0], P[:, 1]
    if POS == "piazza_del_mercato":
        u, v = X / 0.11, Y / 0.11; iu = np.floor(u); iv = np.floor(v + 0.5 * (iu % 2)); fu = u - iu - 0.5; fv = v + 0.5 * (iu % 2) - iv - 0.5
        cell = np.sin(iu * 12.9898 + iv * 78.233) * 43758.5453 % 1
        dd = np.hypot(fu * (0.85 + 0.3 * cell), fv * (1.15 - 0.3 * cell)) / (0.42 + 0.05 * cell)
        c = mescola(c, np.ones(len(P)), TIN["ciottolo"], 0.85); c = mescola(c, cell, TIN["ciottolo_scuro"], 0.6)
        return mescola(c, smooth(0.8, 1.0, dd), TIN["fango"], 0.85)
    c = mescola(np.repeat(TIN["erba"][None, :], len(P), 0), 0.25 + 0.2 * rumore(P, 0.6, 3, 251), TIN["erba_secca"], 0.8) * (1 + 0.08 * rumore(P, 7, 3, 252))[:, None]
    if POS == "crocevia":
        strada = np.maximum(smooth(1.3, 1.0, np.abs(Y + 3.0)), smooth(1.3, 1.0, np.abs(X - 3.1)))
        c = mescola(c, strada, TIN["fango"], 0.9); c = mescola(c, strada * smooth(0.4, 0.8, rumore(P, 8, 3, 253)), TIN["ghiaia"], 0.4)
    else:  # sagrato: erba rasa e un viottolo di ghiaia fino alla croce
        c = mescola(c, smooth(0.6, 0.4, np.abs(X)) * (Y < 0), TIN["ghiaia"], 0.85)
    return mescola(c, smooth(RB + 0.6, RB, np.hypot(X, Y)) * smooth(0.0, 0.7, rumore(P, 5, 3, 254) + 0.4), TIN["fango"], 0.6)       # calpestato attorno
if POS == "crocevia": estendi(-3.5, 4.8, -4.6, 3.0)
pezzo("suolo", bm, 0.004, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["ciottolo"], foglio=0.01, extra=colore_suolo)
for nome, x0, x1, y0, y1 in IMPRONTE:
    bm = griglia(np.arange(x0, x1 + 1e-6, 0.0035), np.arange(y0, y1 + 1e-6, 0.0035), lambda X, Y: quota(X, Y) + 0.0008)
    for f in bm.faces: f.normal_flip()
    pezzo(nome, bm, 0.004, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["ciottolo"], foglio=0.004, extra=colore_suolo)
if LICH: difetto("superficie", "licheni a rosette tonde grigie e gialle sulle facce in alto e a nord", R.dati["segni"]["licheni"]["motivo"])
if COLAT: difetto("superficie", "colature scure sotto le sporgenze", R.dati["segni"]["colature"]["motivo"])
if SPACCHI: difetto("legno", "legno ingrigito, spacchi lungo la vena, piede bagnato", R.dati["segni"]["spacchi_legno"]["motivo"])
if PEND: difetto("croce", f"inclinata di {math.degrees(INCL[0]):.1f}° col terreno che cede", R.dati["segni"]["pendenza_croce"]["motivo"])
difetto("posto", {"piazza_del_mercato": "in piazza, sull'acciottolato", "crocevia": "al crocevia di due strade di terra con le carreggiate", "sagrato": "sul sagrato, erba rasa e viottolo di ghiaia"}[POS], "posto della scheda delle variabili")
