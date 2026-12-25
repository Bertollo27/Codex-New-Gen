# Forma della GOGNA di piazza: berlina, ceppi per i piedi, ceppi col palo della frusta, colonna col collare, berlina girevole coperta.
# Struttura minima: un piano (terra, pedana o palco) e lo strumento. Il resto dalla scheda delle variabili
# (ricerca-reale/schede-variabili/gogna.json, mappata in regole/gogna.json): tipo, palco, posti, chiusura, tettuccio,
# cose addosso, posto, vicino, legno e condizione. Il davanti guarda verso -Y (la piazza).
# Casi reali (riferimenti-reali/gogna/, scansioni CC BY rese in foto):
# - ceppi e palo della frusta di Aldbury: ritti col cappello a blocco smussato, assi coi mezzi fori smerlati che entrano nelle gole
#   dei ritti, piattine di ferro chiodate ai lati delle gole, tondino di ferro sul bordo dell'asse di sopra con le staffe a U,
#   manette appese ai ganci del palo; l'asse di sopra è MANGIATA dal marcio a sacche lungo il bordo alto e attorno ai fori,
#   fino a bucarsi; licheni verdi sull'asse di sotto; quercia grigia e spaccata;
# - ceppi di Warslow: del legno non resta niente, solo la soglia di pietra coi ferri piombati arrugginiti (pezzo mancante vero);
# - gogna a colonna austriaca (Pranger): gradini quadrati, dado ottagonale con lo zoccolo, fusto ottagonale, cornice, cappello a
#   piramide ottagonale, guglia e palla; colature scure.
import bpy, bmesh, math, json, os
import numpy as np
from mathutils import Vector
from scipy.spatial import cKDTree
from legno import *
import legno
from regole import CARTELLA_REGOLE
import g1_forme as G
rumore = G.rumore_v                                    # rumore a valori: niente righe regolari sulle superfici grandi
from g1_forme import rot_z, rot_x, muovi, scatola, prisma_xz, asta, tubo, griglia, sfera, fondi, rivolta, sottrai, corsi, h01, sezioni

def _matd(nome): return json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", nome + ".json"), encoding="utf-8"))
def _mat(nome): return {k: lin(v) for k, v in _matd(nome)["colori"].items()}
FER = _mat("metallo-ferro_battuto"); TIN = _mat("tinte-contenuti_e_segni")

TIPO = R.scheda("gogna") or "berlina_a_palo"; PAL = R.scheda("palco_gogna") or "a_terra"; POSTI = R.scheda("posti_gogna") or "uno"
CHI = R.scheda("chiusura_gogna") or "lucchetto_e_staffa"; TET = R.scheda("tettuccio_gogna") or "nessuno"; ADD = R.scheda("addosso_gogna") or "niente"
POS = R.scheda("posto_gogna") or "piazza_del_mercato"; VIC = R.scheda("vicino_gogna") or "niente"
MATG = R.scheda("materia_gogna") or R.dati["schede"]["pronti"]["materia_gogna"][0].split(".")[1]; COND = R.scheda("condizione_gogna") or "in_uso_da_anni"
_var = R.registro.get("variabili", {})
def non_si_applica(g, perche):
    # il valore scelto resta in «scelto»: la prova di copertura non lo conta fra quelli costruiti
    if g in _var: _var[g].update(scelto=_var[g].get("valore"), valore="non_si_applica", stato=f"non si applica: {perche}")
RR = R.caso("gogna")
NP = {"uno": 1, "due": 2, "tre": 3}[POSTI]

# ---------------------------------------------------------------- coerenze
if TIPO == "collare_alla_colonna":
    if TET != "nessuno": non_si_applica("tettuccio_gogna", "la colonna ha il suo cappello di pietra"); TET = "nessuno"
    if CHI == "perno_a_chiavetta": non_si_applica("chiusura_gogna", "il collare si chiude col lucchetto"); CHI = "lucchetto_e_staffa"
    if NP > 2: non_si_applica("posti_gogna", "la colonna porta al massimo due collari"); NP = 2
    if PAL != "a_terra": non_si_applica("palco_gogna", "la colonna sta su gradini di pietra, non su un palco di legno")
    if MATG: non_si_applica("materia_gogna", "colonna di pietra e ferri: niente legno")
if TIPO in ("ceppi_per_i_piedi", "ceppi_e_palo_della_frusta") and TET != "nessuno":
    non_si_applica("tettuccio_gogna", "i ceppi sono bassi: niente tettuccio"); TET = "nessuno"
if TIPO == "berlina_girevole_coperta":
    if TET != "nessuno": non_si_applica("tettuccio_gogna", "la berlina girevole ha il suo tetto a padiglione"); TET = "nessuno"
    if PAL == "a_terra": non_si_applica("palco_gogna", "la berlina girevole sta sempre su un palco"); PAL = "pedana_bassa"
KC = {"nuova_di_carpentiere": 0.12, "in_uso_da_anni": 1.0, "abbandonata": 1.5}[COND]

# ---------------------------------------------------------------- misure, legno, segni
HCOL = R.misura("altezza_collo_berlina"); WT = R.misura("larghezza_tavola_berlina"); FC = R.misura("foro_collo"); FP = R.misura("foro_polso")
HCE = R.misura("altezza_ceppi"); FCV = R.misura("foro_caviglia"); LP = R.misura("lato_palo"); HPAL = R.misura("altezza_palco"); HCO = R.misura("altezza_collare")
WT = max(WT, NP * 0.78 + 0.12)
if TIPO != "collare_alla_colonna": legno.imposta(legno.SEME, R.cursori, _matd("legno-" + MATG))
def seg(n):
    v = R.segno(n); return None if v is None else v * KC
ERO = seg("legno_eroso"); LUC = seg("fori_lucidati"); SPA = seg("spacchi_legno"); RUG = seg("ferri_arrugginiti"); LIC = seg("licheni_e_muschio")
if COND == "nuova_di_carpentiere": ERO = None; LIC = None; SPA = (SPA or 0) * 0.5 or None
MANCA = R.segno("pezzo_mancante") if COND == "abbandonata" else None
if COND == "abbandonata" and not MANCA and RR.random() < 0.6: MANCA = float(RR.uniform(0.5, 0.9))
PIETRA = ["pietra-calcare-arenaria", "pietra-arenaria-bruna", "pietra-calcare-chiaro", "pietra-granito"][int(RR.integers(0, 4))]
_pd = _matd(PIETRA); PIE = [lin(t) for t in _pd["tinte"]]; MALTA = lin(_pd.get("malta", (0.62, 0.58, 0.51)))
G.imposta(SEME_P, PIE, MALTA)
difetto("gogna", f"{TIPO.replace('_', ' ')}, {NP} posti, {PAL.replace('_', ' ')}, {COND.replace('_', ' ')}", "tipo e misure dalla scheda delle variabili")

def legno_(nome, bm, asse, extra=None, vox=0.004, posa=None, smusso=0.003, spig=0.0025, locale=None):
    pezzo(nome, bm, vox, asse, smusso=smusso, spigoli=spig, extra=extra, posa=posa, locale=locale); return nome
RUGGINI = []                                   # (x, y, z, larghezza): sotto ogni ferro la pioggia porta la ruggine
def colature(P):
    if not RUG or not RUGGINI: return np.zeros(len(P))
    C = np.array(RUGGINI); out = np.zeros(len(P)); L = 0.25 + 0.6 * RUG
    for (x, y, z, w) in C:
        dz = z - P[:, 2]; giu = (dz > 0) & (dz < L) & (np.abs(P[:, 1] - y) < 0.05)
        larg = w * (1 - dz / L).clip(0.2, 1)
        fil = 0.6 + 0.4 * smooth(-0.3, 0.5, rumore(np.c_[P[:, 0], P[:, 1] * 0, P[:, 2] * 0.12], 40, 2, int(abs(x) * 1000) % 997))
        out = np.maximum(out, giu * (1 - smooth(larg * 0.5, larg, np.abs(P[:, 0] - x))) * fil * np.clip(1 - dz / L, 0, 1) ** 0.6)
    return out * min(1.0, RUG)
def ferro(nome, bm, vox=0.002, extra=None, locale=None, posa=None):
    def _t(P, N, c):
        c = mescola(c, smooth(0.1, 0.8, rumore(P, 25, 3, 5)), FER["ruggine"], 0.25 + 0.5 * min(1, RUG or 0.1))
        return extra(P, N, c) if extra else c
    pezzo(nome, bm, vox, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=FER["base"], extra=_t, locale=locale, posa=posa); return nome
def oggetto(nome, bm, colore, vox=0.004, extra=None, foglio=None, locale=None, smusso=0.0, posa=None):
    pezzo(nome, bm, vox, 2, smusso=smusso, spigoli=0.0, materia="oggetto", colore=colore, extra=extra, foglio=foglio, locale=locale, posa=posa); return nome

# ---------------------------------------------------------------- suolo
def quota(X, Y):
    X = np.asarray(X, float); Y = np.asarray(Y, float); sh = X.shape
    z = 0.005 * np.sin(X * 1.2 + 0.4) * np.cos(Y * 1.6 + 1.0)
    if POS != "sagrato":
        u, v = X / 0.105, Y / 0.105; iu = np.floor(u); iv = np.floor(v + 0.5 * (iu % 2)); fu = u - iu - 0.5; fv = v + 0.5 * (iu % 2) - iv - 0.5
        cell = np.sin(iu * 12.9898 + iv * 78.233) * 43758.5453 % 1
        dd = np.hypot(fu * (0.85 + 0.3 * cell), fv * (1.15 - 0.3 * cell)) / (0.42 + 0.05 * cell)
        return z + (0.008 + 0.006 * cell) * np.sqrt(np.clip(1 - dd ** 2, 0, 1)) - 0.004 * (dd >= 1)
    P = np.c_[X.ravel(), Y.ravel(), np.zeros(X.size)]
    return z + (0.01 * rumore(P, 1.0, 4, 301) + 0.003 * rumore(P, 6, 3, 302)).reshape(sh)
def zq(x, y): return float(np.ravel(quota(x, y))[0])
IMPRONTE = []
def impronta(nome, cx, cy, rx, ry, *parti):
    IMPRONTE.append((nome, cx - rx, cx + rx, cy - ry, cy + ry)); unisci(nome, "suolo")
    for p in parti: unisci(p, nome)
    return nome
Z0 = zq(0, 0)
EXT = [-2.2, 2.2, -2.2, 2.0]
def estendi(x0, x1, y0, y1): EXT[0] = min(EXT[0], x0); EXT[1] = max(EXT[1], x1); EXT[2] = min(EXT[2], y0); EXT[3] = max(EXT[3], y1)

# ---------------------------------------------------------------- licheni a rosette (come la croce di piazza: niente chiazze)
def rosette(P, N, seme, densita, scala=1.0):
    """Licheni crostosi: rosette da 1-6 cm a orlo lobato, in gruppi; più fitte sulle facce in alto e in basso vicino a terra.
    Torna peso, giallo (bool), orlo."""
    rg = np.random.default_rng(seme); n = int(700 * densita)
    lo = P.min(0) - 0.05; hi = P.max(0) + 0.05
    nuclei = rg.uniform(lo, hi, (max(3, n // 12), 3))
    C = nuclei[rg.integers(0, len(nuclei), max(1, n))] + rg.normal(0, 0.1, (max(1, n), 3)); Rr = (rg.gamma(2.0, 0.009, max(1, n)) * scala).clip(0.006, 0.05)
    d, i = cKDTree(C).query(P, k=1)
    lobi = 1 + 0.28 * rumore(P, 70, 2, seme + 1) + 0.12 * rumore(P, 180, 1, seme + 2)
    q = d / (Rr[i] * lobi)
    m = (1 - smooth(0.9, 1.0, q)) * smooth(-0.2, 0.5, N[:, 2] + 0.4 * smooth(Z0 + 0.6, Z0, P[:, 2]) + 0.15 * rumore(P, 3, 2, seme + 3))
    centro_rotto = smooth(0.45, 0.0, q) * smooth(0.1, 0.5, rumore(P, 120, 2, seme + 4))
    giallo = (h01(i, 5) > 0.7)
    return m * (1 - 0.5 * centro_rotto), giallo, smooth(0.7, 0.92, q) * m

# ---------------------------------------------------------------- legno all'aperto
def legno_colore(seme, piede=None, macchie=True):
    """Quercia esposta: ingrigita (più col tempo), venature scure, piede bagnato; licheni verdi sulle facce in alto; ruggine sotto i ferri."""
    zp = Z0 if piede is None else piede
    def f(P, N, c):
        g = 0.1 + 0.55 * min(1.0, KC)
        cc = mescola(c, np.full(len(P), 1.0), TIN["legno_argentato"], g)
        if macchie:   # vena scura allungata lungo z (ritti); sulle falde larghe dà chiazze, lì si spegne
            cc = mescola(cc, smooth(0.5, 0.9, rumore(P * [1, 1, 0.15], 9, 3, seme)), TIN["trave_scura"], 0.3 * min(1, KC))
        else:         # falde: solo un tono che varia piano (rumore a reticolo, niente righe diagonali né chiazze scure)
            cc = cc * (1 + 0.06 * G.rumore_v(P, 14, 2, seme + 3))[:, None]
        cc = cc * (1 + 0.07 * rumore(P, 30, 2, seme + 1))[:, None]
        cc = mescola(cc, smooth(zp + 0.5, zp + 0.05, P[:, 2]), TIN["legno_bagnato"], 0.55 * min(1, KC))
        if LIC:
            m, gi, orlo = rosette(P, N, seme + 2, min(1.2, LIC) * 0.55, 0.8)
            m = m * smooth(zp + 1.1, zp + 0.2, P[:, 2]) ** 0.5                      # i licheni stanno in basso, dove resta l'umido
            cc = mescola(cc, m * (~gi), TIN["lichene_verde"], 0.55); cc = mescola(cc, m * gi, TIN["lichene_giallo"], 0.45)
        return mescola(cc, colature(P), TIN["colatura_ruggine"], 0.75)
    return f
def spacchi(seme, asse=2, forza=1.0):
    """Spacchi lungo la vena del legno esposto: solchi lunghi, più aperti al centro della faccia e sulle teste."""
    def f(P, N):
        if not SPA: return P
        rg = np.random.default_rng(seme); out = np.zeros(len(P))
        lun = [0, 1, 2]; lun.remove(asse); a, b = lun
        for _ in range(int((3 + 6 * SPA) * forza)):
            c_a = rg.uniform(P[:, a].min(), P[:, a].max()); c_b = rg.uniform(P[:, b].min(), P[:, b].max())
            z0, z1 = sorted(rg.uniform(P[:, asse].min(), P[:, asse].max(), 2))
            if rg.random() < 0.4: z0 = P[:, asse].min() - 0.01            # tanti spacchi partono dalla testa
            w = 0.0025 * min(1.5, SPA) + 0.002
            d = np.minimum(np.abs(P[:, a] - c_a - 0.003 * np.sin(P[:, asse] * 19)), np.abs(P[:, b] - c_b - 0.003 * np.sin(P[:, asse] * 16)))
            dentro = smooth(0.0, 0.07, P[:, asse] - z0) * smooth(0.0, 0.07, z1 - P[:, asse])
            out = np.maximum(out, (1 - smooth(w * 0.35, w, d)) * dentro)
        return P - N * (0.012 * out)[:, None]
    return f

def erosione(bm, x0, x1, z_bordo, giu, y0, y1, fori, quanti, seme, forza):
    """Marcio a sacche come l'asse di Aldbury: dove l'acqua ristagna (bordo alto, attorno ai fori) il legno si mangia a conche
    profonde, alcune passanti. Toglie dal bmesh piccoli corpi a patata (booleana esatta)."""
    if not forza: return bm
    rg = np.random.default_rng(seme); tagli = []; t = y1 - y0
    for _ in range(quanti):
        if fori and rg.random() < 0.45:
            fx, fr = fori[int(rg.integers(0, len(fori)))]; a = rg.uniform(0.3, 2.8) * (1 if rg.random() < 0.5 else -1)
            cx = fx + math.cos(a) * fr * 1.05; cz = z_bordo + giu * abs(math.sin(a)) * fr * 0.2
        else:
            cx = rg.uniform(x0 + 0.06, x1 - 0.06); cz = z_bordo - giu * rg.uniform(-0.01, 0.03)
        r = rg.uniform(0.018, 0.05) * (0.6 + 0.5 * min(1.5, forza))
        passante = rg.random() < 0.25 * forza
        cy = (y0 + y1) / 2 if passante else (y0 if rg.random() < 0.6 else y1)
        sq = (rg.uniform(1.0, 2.2), (t * 0.65 / r) if passante else rg.uniform(0.6, 1.0), rg.uniform(0.6, 1.1))
        s = sfera((cx, cy, cz), r, sq, 2)
        for v in s.verts:                                   # contorno irregolare, non una pallina
            p = np.array(v.co); k = 1 + 0.3 * math.sin(p[0] * 91 + seme) * math.cos(p[2] * 77 + seme * 0.3)
            v.co = Vector(tuple((p - np.array([cx, cy, cz])) * k + np.array([cx, cy, cz])))
        tagli.append(s)
    return sottrai(bm, tagli)

def contorno_asse(x0, x1, zb, zt, fori, sopra):
    """Asse a mezzi fori nel piano XZ: se sopra, i mezzi fori sono sul bordo basso (zb), altrimenti sul bordo alto (zt)."""
    pts = []
    bordo = zb if sopra else zt; segno_ = 1 if sopra else -1
    fs = sorted(fori)
    def arco(fx, fr):
        n = 14; out = []
        for k in range(n + 1):
            a = math.pi * k / n
            out.append((fx - fr * math.cos(a), bordo + segno_ * fr * math.sin(a)))
        return out
    if sopra:
        pts.append((x0, zt)); pts.append((x0, zb))
        for fx, fr in fs: pts += arco(fx, fr)
        pts.append((x1, zb)); pts.append((x1, zt))
        return pts[::-1]
    pts.append((x0, zb)); pts.append((x1, zb)); pts.append((x1, zt))
    for fx, fr in fs[::-1]: pts += arco(fx, fr)[::-1]
    pts.append((x0, zt))
    return pts

def col_fori(fori, zc, seme, extra=None):
    """Colore del legno con i fori lucidati e un po' più chiari (mani, colli e caviglie)."""
    base = legno_colore(seme)
    def f(P, N, c):
        cc = base(P, N, c)
        if LUC and fori:
            C = np.array([[fx, zc] for fx, fr in fori]); Rr = np.array([fr for fx, fr in fori])
            d, i = cKDTree(C).query(np.c_[P[:, 0], P[:, 2]])
            m = smooth(Rr[i] * 1.35, Rr[i] * 1.0, d) * min(1, LUC)
            cc = mescola(cc, m, TIN["legno_lucidato_mani"], 0.6)
        return extra(P, N, cc) if extra else cc
    return f
def fori_loc(fori, zc, seme, asse=0):
    sp = spacchi(seme, asse, 0.35)
    def f(P, N):
        P = sp(P, N)
        if LUC and fori:                                 # i fori consumati si allargano a imbuto sugli spigoli
            C = np.array([[fx, zc] for fx, fr in fori]); Rr = np.array([fr for fx, fr in fori])
            d, i = cKDTree(C).query(np.c_[P[:, 0], P[:, 2]])
            m = smooth(Rr[i] * 1.25, Rr[i] * 1.0, d) * min(1, LUC)
            P = P - N * (0.004 * m)[:, None]
        return P + N * (0.0012 * rumore(P, 25, 2, seme))[:, None]
    return f

def cappello(x, y, z, l):
    """Cappello a blocco dei ritti (Aldbury): sporge un poco, sale a tronco di piramide smussato."""
    hs = [0.0, 0.035, 0.06, 0.11, 0.13]; ws = [l * 1.0, l * 1.14, l * 1.14, l * 0.62, l * 0.46]
    cent = [np.array([x, y, z + h]) for h in hs]
    return sezioni(cent, [np.array([1.0, 0, 0])] * 5, [np.array([0, 1.0, 0])] * 5, ws, ws)

def piattina(nome, x0, x1, z0, z1, y, chiodi_n=3, verticale=True, sotto=None):
    """Piattina di ferro chiodata, sulla faccia y (davanti, verso -Y)."""
    t = 0.006
    bms = [scatola(x0, x1, y - t, y + 0.001, z0, z1)]
    for k in range(chiodi_n):
        f = (k + 0.5) / chiodi_n
        cx, cz = ((x0 + x1) / 2, z0 + (z1 - z0) * f) if verticale else (x0 + (x1 - x0) * f, (z0 + z1) / 2)
        bms.append(sfera((cx, y - t, cz), 0.009, (1, 0.45, 1), 1))
    ferro(nome, fondi(bms)); RUGGINI.append(((x0 + x1) / 2, y, min(z0, z1), (x1 - x0) * 0.8 + 0.01))
    if sotto: unisci(nome, *sotto)
    return nome

def catena(nome, p0, p1, n, r=0.03, filo=0.007, abbassa=0.0):
    """Catena di maglie ovali alternate fra due punti, con la pancia se abbassa > 0."""
    p0 = np.asarray(p0, float); p1 = np.asarray(p1, float); bms = []
    for k in range(n):
        t0 = k / n; t1 = (k + 1) / n
        a = p0 + (p1 - p0) * t0 - np.array([0, 0, abbassa * 4 * t0 * (1 - t0)]); b = p0 + (p1 - p0) * t1 - np.array([0, 0, abbassa * 4 * t1 * (1 - t1)])
        d = b - a; L = np.linalg.norm(d); d /= L; c = (a + b) / 2
        e = np.cross(d, [0, 0, 1.0]) if abs(d[2]) < 0.95 else np.cross(d, [1.0, 0, 0]); e /= np.linalg.norm(e)
        if k % 2: e = np.cross(d, e)
        th = np.linspace(0, 2 * math.pi, 18)
        anello = [c + d * (L * 0.62) * math.cos(t) + e * (r * 0.55) * math.sin(t) for t in th]
        bms.append(tubo(anello, filo, 6))
    ferro(nome, fondi(bms), vox=0.0015); return nome

def lucchetto(nome, x, y, z, sotto):
    """Lucchetto a cuore di ferro appeso a un occhiello."""
    corpo = sfera((x, y, z - 0.05), 0.035, (1, 0.45, 1.15), 2)
    arco = tubo([(x - 0.018 * math.cos(a), y, z - 0.02 + 0.028 * math.sin(a)) for a in np.linspace(0, math.pi, 12)], 0.005, 6)
    buco = scatola(x - 0.004, x + 0.004, y - 0.02, y - 0.013, z - 0.07, z - 0.05)
    ferro(nome, fondi([corpo, arco])); unisci(nome, *sotto)
    oggetto(nome + "_toppa", buco, np.asarray(FER["base"]) * 0.3, vox=0.0015); unisci(nome + "_toppa", nome)
    RUGGINI.append((x, y, z - 0.08, 0.03)); return nome

# ---------------------------------------------------------------- palco
ZP = Z0                                             # quota del piano dove sta il condannato
PALCO = None; LATO_PAL = (0, 0, 0, 0)
def palco(x0, x1, y0, y1):
    """Pedana di assi o di pietra, oppure palco alto di travi con la scaletta."""
    global ZP, PALCO, LATO_PAL
    LATO_PAL = (x0, x1, y0, y1)
    if PAL == "a_terra": return
    rg = np.random.default_rng(SEME_P + 51)
    H = max(0.3, min(HPAL, 0.55)) if PAL == "pedana_bassa" else max(1.4, min(HPAL + 1.0, 2.1))
    if PAL == "pedana_bassa" and rg.random() < 0.45:
        # gradone di pietra: blocchi squadrati con i giunti, spigoli consumati
        bm = scatola(x0, x1, y0, y1, Z0 - 0.08, Z0 + H)
        def p_loc(P, N):
            front = np.abs(N[:, 2]) < 0.6
            u = np.where(np.abs(N[:, 0]) > 0.6, P[:, 1], P[:, 0]); v = P[:, 2]
            d, *_ = G.rilievo_muratura(u + 3, v * (1.0 if True else 1), "pietre", 61, P)
            su = N[:, 2] > 0.6
            dsu, *_ = G.rilievo_muratura(P[:, 0] * 0.6 + 7, P[:, 1] * 0.6, "pietre", 62, P)
            return P + N * (d * front + dsu * su * 0.5)[:, None]
        def p_col(P, N, c):
            front = np.abs(N[:, 2]) < 0.6
            u = np.where(np.abs(N[:, 0]) > 0.6, P[:, 1], P[:, 0])
            cc = G.colore_muratura(c, *G.rilievo_muratura(u + 3, P[:, 2], "pietre", 61, P)[1:], "pietre", P)
            cs = G.colore_muratura(c, *G.rilievo_muratura(P[:, 0] * 0.6 + 7, P[:, 1] * 0.6, "pietre", 62, P)[1:], "pietre", P)
            cc = np.where(front[:, None], cc, cs)
            if LIC:
                m, gi, orlo = rosette(P, N, 63, min(1.2, LIC) * 0.7); cc = mescola(cc, m * (~gi), TIN["lichene_grigio"], 0.5); cc = mescola(cc, m * gi, TIN["lichene_giallo"], 0.45)
                cc = mescola(cc, smooth(0.12, 0.0, P[:, 2] - Z0) * smooth(0.0, 0.6, rumore(P, 6, 3, 64)), TIN["muschio"], 0.55)
            return mescola(cc, colature(P), TIN["colatura_ruggine"], 0.7)
        oggetto("pedana", bm, PIE[0], vox=0.006, locale=p_loc, extra=p_col, smusso=0.01)
        unisci("pedana", "suolo"); PALCO = "pedana"; ZP = Z0 + H
        difetto("palco", f"gradone di pietra alto {H:.2f} m", "palco della scheda delle variabili")
        return
    # travi del palco: ritti agli angoli (e in mezzo se lungo), dormienti, travetti, assi del piano con le fessure
    trav = []
    ritti = []
    nx = 2 if x1 - x0 < 2.6 else 3
    for i in range(nx):
        for j in (0, 1):
            x = x0 + 0.08 + (x1 - x0 - 0.16) * i / (nx - 1); y = (y0 + 0.08, y1 - 0.08)[j]
            nm = legno_(f"ritto_palco_{i + 1}_{j + 1}", asta([(x, y, zq(x, y) - 0.1), (x, y, Z0 + H - 0.17)], 0.15, 0.15), 2, vox=0.005,
                        extra=legno_colore(70 + i * 2 + j), locale=spacchi(70 + i * 2 + j, 2))
            # sempre l'impronta fitta: un ritto affondato nel suolo a passo largo risulta a 4 mm (seme 503)
            impronta(f"impronta_ritto_{i + 1}_{j + 1}", x, y, 0.14, 0.14, nm)
            ritti.append(nm)
    for j, y in enumerate((y0 + 0.08, y1 - 0.08)):
        nm = legno_(f"dormiente_{j + 1}", scatola(x0, x1, y - 0.085, y + 0.085, max(Z0 + 0.005, Z0 + H - 0.3), Z0 + H - 0.14), 0, vox=0.005, extra=legno_colore(80 + j), locale=spacchi(80 + j, 0))
        unisci(nm, "ritto_palco_*"); trav.append(nm)
    ntr = max(3, int((x1 - x0) / 0.55) + 1)
    for k in range(ntr):
        x = x0 + 0.1 + (x1 - x0 - 0.2) * k / (ntr - 1)
        nm = legno_(f"travetto_{k + 1}", scatola(x - 0.05, x + 0.05, y0 + 0.01, y1 - 0.01, Z0 + H - 0.142, Z0 + H - 0.038), 1, vox=0.004, extra=legno_colore(90 + k))
        unisci(nm, "dormiente_*")
    na = max(5, int((y1 - y0) / 0.24)); w = (y1 - y0) / na; assi = []
    for k in range(na):
        ya, yb = y0 + k * w + 0.006, y0 + (k + 1) * w - 0.006
        if MANCA and k == na - 2 and PAL == "palco_alto_con_scala": continue        # un'asse del piano marcita e tolta (abbandono)
        nm = legno_(f"asse_palco_{k + 1}", scatola(x0 - 0.02, x1 + 0.02, ya, yb, Z0 + H - 0.04, Z0 + H), 0, vox=0.004,
                    extra=legno_colore(100 + k), locale=spacchi(100 + k, 0, 0.6))
        unisci(nm, "travetto_*"); assi.append(nm)
    if PAL == "palco_alto_con_scala":
        # saette fra ritti e dormienti, e la scaletta a pioli sul fianco destro (vista dalla piazza)
        for i in range(nx):
            for j, y in enumerate((y0 + 0.08, y1 - 0.08)):
                x = x0 + 0.08 + (x1 - x0 - 0.16) * i / (nx - 1); sx = 1 if i < nx - 1 else -1
                if nx == 3 and i == 1: continue
                nm = legno_(f"saetta_palco_{i + 1}_{j + 1}", asta([(x + sx * 0.06, y, Z0 + H - 0.75), (x + sx * 0.6, y, Z0 + H - 0.16)], 0.1, 0.1), 2, vox=0.005, extra=legno_colore(110 + i))
                unisci(nm, f"ritto_palco_{i + 1}_{j + 1}", f"dormiente_{j + 1}")
        # la scaletta poggia sullo spigolo del piano (lo scavalca di 45 cm, come le scale vere) e scende verso la piazza di lato
        xs = x1 + 0.035; ya_, yb_ = -0.25, 0.25; inc = 0.38
        def xl(z): return xs + (Z0 + H - z) * inc               # asse dei montanti: passa per (xs, piano)
        for k, y in enumerate((ya_, yb_)):
            zb_ = zq(xl(Z0), y) - 0.02
            nm = legno_(f"montante_scala_{k + 1}", asta([(xl(zb_), y, zb_), (xl(Z0 + H + 0.45), y, Z0 + H + 0.45)], 0.075, 0.05, su=(1, 0, inc)), 2, vox=0.004, extra=legno_colore(120 + k))
            impronta(f"impronta_scala_{k + 1}", xl(Z0), y, 0.08, 0.08, nm); unisci(nm, "asse_palco_*")
        npi = int(H / 0.28)
        for k in range(1, npi + 1):
            zz = Z0 + k * H / (npi + 0.5)
            nm = legno_(f"piolo_{k}", asta([(xl(zz), ya_ - 0.03, zz), (xl(zz), yb_ + 0.03, zz)], 0.035, 0.035, tondo=True, n_t=10), 1, vox=0.003, extra=legno_colore(130 + k))
            unisci(nm, "montante_scala_*")
        estendi(x0 - 0.6, xs + H * inc + 0.9, y0 - 0.8, y1 + 0.6)
        if RR.random() < 0.6:
            # parapetto basso sui tre lati, aperto verso la scala
            for k, (a, b) in enumerate((((x0, y1 - 0.05), (x1, y1 - 0.05)), ((x0 + 0.05, y0), (x0 + 0.05, y1)))):
                legno_(f"corrimano_{k + 1}", asta([(a[0], a[1], Z0 + H + 0.85), (b[0], b[1], Z0 + H + 0.85)], 0.07, 0.07), 0 if k == 0 else 1, vox=0.004, extra=legno_colore(140 + k))
            for k, (x, y) in enumerate(((x0 + 0.05, y1 - 0.05), (x1 - 0.05, y1 - 0.05), (x0 + 0.05, y0 + 0.05), ((x0 + x1) / 2, y1 - 0.05), (x0 + 0.05, (y0 + y1) / 2))):
                nm = legno_(f"colonnino_{k + 1}", asta([(x, y, Z0 + H - 0.01), (x, y, Z0 + H + 0.88)], 0.07, 0.07), 2, vox=0.004, extra=legno_colore(150 + k))
                unisci(nm, "asse_palco_*"); unisci("corrimano_1" if abs(y - (y1 - 0.05)) < 1e-6 else "corrimano_2", nm)
            difetto("palco", "parapetto basso sui tre lati del palco", "palco alto delle città di mercato (canonico)")
    PALCO = "asse_palco_*"; ZP = Z0 + H
    difetto("palco", f"{'pedana di assi' if PAL == 'pedana_bassa' else 'palco di travi con la scaletta'} alto {H:.2f} m", "palco della scheda delle variabili")

def sul_palco(nome):
    """Lega un pezzo che posa sul piano: al palco se c'è, al suolo (con l'impronta) se no."""
    if PALCO: unisci(nome, PALCO)
    else: unisci(nome, "suolo")

# ---------------------------------------------------------------- berlina: tavola a due metà coi fori per collo e polsi
def tavola_berlina(pref, xc, W, zc, y0, t, posti, ruota=None, h=None, manca_sopra=False):
    """Due mezze tavole: quella di sotto fissa, quella di sopra incernierata a un capo e chiusa all'altro.
    I fori: collo al centro di ogni posto, polsi ai lati. Torna i nomi (sotto, sopra) e i fori."""
    h = h or float(RR.uniform(0.15, 0.2))
    x0, x1 = xc - W / 2, xc + W / 2
    fori = []
    for k in range(posti):
        cx = x0 + W * (k + 0.5) / posti
        fori += [(cx, FC / 2), (cx - 0.25, FP / 2), (cx + 0.25, FP / 2)]
    def piazza(bm):
        if ruota is not None: muovi(bm, ruota[0], ruota[1])
        return bm
    def posa_r(P):
        if ruota is None: return P
        return P
    bm = prisma_xz(contorno_asse(x0, x1, zc - h, zc, fori, False), y0, y0 + t)
    bm = erosione(bm, x0, x1, zc - h, 1, y0, y0 + t, [], int(2 + 3 * (ERO or 0)), SEME_P + 201, (ERO or 0) * 0.5)
    sotto = legno_(f"{pref}_sotto", piazza(bm), 0, vox=0.0035, extra=col_fori(fori, zc, 202) if ruota is None else legno_colore(202), locale=fori_loc(fori, zc, 203) if ruota is None else spacchi(203, 0))
    sopra = None
    if not manca_sopra:
        bm = prisma_xz(contorno_asse(x0, x1, zc, zc + h, fori, True), y0 - 0.002, y0 + t - 0.002)
        bm = erosione(bm, x0, x1, zc + h, 1, y0 - 0.002, y0 + t - 0.002, fori, int(3 + 9 * (ERO or 0)), SEME_P + 204, ERO)
        sopra = legno_(f"{pref}_sopra", piazza(bm), 0, vox=0.0035, extra=col_fori(fori, zc, 205) if ruota is None else legno_colore(205), locale=fori_loc(fori, zc, 206) if ruota is None else spacchi(206, 0))
        unisci(sopra, sotto)
    return sotto, sopra, fori, h

def cerniera_e_chiusura(pref, x_cern, x_chiu, zc, h, yf, sotto, sopra, ruota=None):
    """Bandella con l'occhio a un capo (cerniera) e la chiusura all'altro: lucchetto con la staffa, perno a chiavetta o chiavistello."""
    def piazza(bm):
        if ruota is not None: muovi(bm, ruota[0], ruota[1])
        return bm
    sx = 1 if x_chiu > x_cern else -1
    # cerniera: due bandelle (una per mezza tavola) col perno
    b1 = scatola(x_cern, x_cern + sx * 0.22, yf - 0.006, yf + 0.001, zc - 0.09, zc - 0.045) if sx > 0 else scatola(x_cern - 0.22, x_cern, yf - 0.006, yf + 0.001, zc - 0.09, zc - 0.045)
    b2 = scatola(min(x_cern, x_cern + sx * 0.22), max(x_cern, x_cern + sx * 0.22), yf - 0.006, yf + 0.001, zc + 0.045, zc + 0.09)
    perno = asta([(x_cern, yf - 0.012, zc - 0.1), (x_cern, yf - 0.012, zc + 0.1)], 0.018, 0.018, tondo=True, n_t=10)
    occhi = [tubo([(x_cern + 0.012 * math.cos(a), yf - 0.012 + 0.012 * math.sin(a), zc + dz) for a in np.linspace(0, 2 * math.pi, 14)], 0.006, 6) for dz in (-0.07, 0.07)]
    ferro(f"{pref}_cerniera_sotto", piazza(fondi([b1, occhi[0]]))); unisci(f"{pref}_cerniera_sotto", sotto)
    if sopra:
        ferro(f"{pref}_cerniera_sopra", piazza(fondi([b2, occhi[1]]))); unisci(f"{pref}_cerniera_sopra", sopra)
    ferro(f"{pref}_perno", piazza(perno)); unisci(f"{pref}_perno", f"{pref}_cerniera_sotto")
    RUGGINI.append((x_cern + sx * 0.1, yf, zc - 0.09, 0.05))
    if not sopra:
        difetto("pezzo mancante", "la mezza tavola di sopra è sparita: resta quella di sotto coi mezzi fori e la cerniera vuota", R.dati["segni"]["pezzo_mancante"]["motivo"])
        return
    if CHI == "lucchetto_e_staffa":
        staffa = fondi([scatola(x_chiu - sx * 0.13, x_chiu + sx * 0.005 if sx > 0 else x_chiu - sx * 0.13, yf - 0.007, yf + 0.001, zc + 0.02, zc + 0.065) if sx > 0 else scatola(x_chiu, x_chiu - sx * 0.13, yf - 0.007, yf + 0.001, zc + 0.02, zc + 0.065),
                        scatola(x_chiu - sx * 0.035 - 0.012, x_chiu - sx * 0.035 + 0.012, yf - 0.007, yf + 0.001, zc - 0.07, zc + 0.065)])
        ferro(f"{pref}_staffa", piazza(staffa)); unisci(f"{pref}_staffa", sopra, sotto)
        occh = tubo([(x_chiu - sx * 0.035, yf - 0.02 + 0.012 * math.sin(a), zc - 0.06 + 0.012 * math.cos(a)) for a in np.linspace(0, 2 * math.pi, 14)], 0.005, 6)
        ferro(f"{pref}_occhiello", piazza(occh)); unisci(f"{pref}_occhiello", f"{pref}_staffa")
        if ruota is None: lucchetto(f"{pref}_lucchetto", x_chiu - sx * 0.035, yf - 0.024, zc - 0.07, [f"{pref}_occhiello"])
    elif CHI == "perno_a_chiavetta":
        pz = asta([(x_chiu - sx * 0.05, yf - 0.03, zc), (x_chiu - sx * 0.05, yf + 0.11, zc)], 0.022, 0.022, tondo=True, n_t=10)
        testa = sfera((x_chiu - sx * 0.05, yf - 0.03, zc), 0.022, (1, 0.5, 1), 1)
        ferro(f"{pref}_perno_chiusura", piazza(fondi([pz, testa]))); unisci(f"{pref}_perno_chiusura", sotto, sopra)
        if ruota is None:
            catena(f"{pref}_catenella", (x_chiu - sx * 0.05, yf - 0.03, zc - 0.02), (x_chiu - sx * 0.12, yf - 0.03, zc - 0.2), 6, r=0.016, filo=0.003)
            unisci(f"{pref}_catenella", f"{pref}_perno_chiusura")
    else:
        # chiavistello: catenaccio che scorre in due cavallotti sulla tavola di sotto e prende la bocchetta su quella di sopra
        yb_ = yf - 0.012; zb_ = zc - 0.035
        cat = asta([(x_chiu - sx * 0.25, yb_, zb_), (x_chiu - sx * 0.02, yb_, zb_)], 0.02, 0.02, tondo=True, n_t=10)
        man = asta([(x_chiu - sx * 0.2, yb_, zb_), (x_chiu - sx * 0.2, yb_ - 0.045, zb_)], 0.015, 0.015, tondo=True, n_t=8)
        def ponticello(x_):           # cavallotto inchiodato: arco davanti al catenaccio, le zampe nel legno
            return tubo([(x_, yb_ - 0.02 * math.sin(a), zb_ + 0.02 * math.cos(a)) for a in np.linspace(-0.55, math.pi + 0.55, 12)], 0.004, 6)
        ferro(f"{pref}_chiavistello", piazza(fondi([cat, man, ponticello(x_chiu - sx * 0.1), ponticello(x_chiu - sx * 0.22)]))); unisci(f"{pref}_chiavistello", sotto)
        # bocchetta: bandella che scende dalla mezza tavola di sopra col ponticello dove entra il catenaccio
        boc = fondi([scatola(min(x_chiu - sx * 0.06, x_chiu - sx * 0.015), max(x_chiu - sx * 0.06, x_chiu - sx * 0.015), yf - 0.006, yf + 0.001, zb_ + 0.022, zc + 0.08), ponticello(x_chiu - sx * 0.04)])
        ferro(f"{pref}_bocchetta", piazza(boc)); unisci(f"{pref}_bocchetta", sopra)

def tettuccio(nome, xc, yc, ztop, W, D, sotto):
    """Tettuccio a capanna come quelli delle gogne e dei crocifissi di campagna: per falda 4-6 assicelle spesse 2,2 cm, larghe
    diverse e con le fughe, inchiodate su due puntoni che scendono dal colmo; in cima due assi di colmo a sella che coprono la
    giunta; le teste delle assi sporgono in gronda e si vedono, una o due un po' storte o più corte (rifatte)."""
    rg = np.random.default_rng(SEME_P + 301)
    sp = math.radians(float(rg.uniform(28, 38))); L = D / 2 / math.cos(sp) + 0.04
    zr = ztop + 0.16                                   # colmo sorretto da un monaco piantato nel cappello
    T = 0.022; HP = 0.05                               # spessore delle assi, altezza dei puntoni
    legno_(nome + "_monaco", asta([(xc, yc, ztop - 0.04), (xc, yc, zr)], 0.06, 0.06), 2, vox=0.004, extra=legno_colore(303))
    legno_(nome + "_colmo", asta([(xc - W / 2 + 0.04, yc, zr), (xc + W / 2 - 0.04, yc, zr)], 0.07, 0.07), 0, vox=0.004, extra=legno_colore(302))
    unisci(nome + "_monaco", *sotto); unisci(nome + "_colmo", nome + "_monaco")
    a0 = np.array([xc, yc, zr + 0.035])                # spigolo alto della falda, sopra il colmo
    for s in (-1, 1):
        M = rot_x(s * (-sp)) @ np.diag([1, s, 1])      # locale: x lungo il colmo, y giù per la falda, z fuori dalla falda
        for j, xp in enumerate((-W / 2 + 0.07, W / 2 - 0.07)):     # puntoni sotto le assi
            nm = legno_(f"{nome}_puntone_{'ab'[s > 0]}_{j + 1}", muovi(scatola(xp - 0.025, xp + 0.025, -0.02, L - 0.06, -HP, 0.002), M, a0 - M @ np.array([0, 0, 0.035])), 1, vox=0.0035, extra=legno_colore(310 + j + 2 * (s > 0), macchie=False))
            unisci(nm, nome + "_colmo")
        YC = (L * 0.45, L - 0.09)                      # due correnti lungo il colmo, chiodati sopra i puntoni: reggono le assi
        for j, yy in enumerate(YC):
            nm = legno_(f"{nome}_corrente_{'ab'[s > 0]}_{j + 1}", muovi(scatola(-W / 2 + 0.03, W / 2 - 0.03, yy - 0.022, yy + 0.022, 0.0005, 0.035), M, a0 - M @ np.array([0, 0, 0.035])), 0, vox=0.003, extra=legno_colore(315 + j + 2 * (s > 0), macchie=False))
            unisci(nm, f"{nome}_puntone_{'ab'[s > 0]}_*")
        # assicelle: larghezze diverse, fughe di 3-7 mm, lunghezze e teste un po' diverse
        larg = []; tot = 0.0
        while tot < W - 0.05:
            w_ = float(rg.uniform(0.11, 0.19)); larg.append(w_); tot += w_ + float(rg.uniform(0.003, 0.007))
        k_ = W / tot; x = -W / 2
        rifatta = int(rg.integers(0, len(larg))) if COND != "nuova_di_carpentiere" and rg.random() < 0.6 else -1
        for k, w_ in enumerate(larg):
            w_ *= k_; fug = float(rg.uniform(0.003, 0.007)) * k_
            l_ = L + float(rg.uniform(-0.03, 0.03)) - (0.05 if k == rifatta else 0)
            bm = scatola(x, x + w_ - fug, 0.0, l_, 0.0, T)
            tw = float(rg.normal(0, 0.012 if k != rifatta else 0.03))            # una storta: chiodata male o rifatta
            Rz = np.array([[math.cos(tw), -math.sin(tw), 0], [math.sin(tw), math.cos(tw), 0], [0, 0, 1]])
            for v in bm.verts:                         # imbarcata: i bordi lunghi si alzano un poco (il legno ritira)
                u = (v.co.x - x) / max(1e-3, w_ - fug) * 2 - 1; v.co.z += 0.003 * u * u * min(1.0, KC)
            muovi(bm, Rz, (x + w_ / 2 - (x + w_ / 2) * math.cos(tw), -(x + w_ / 2) * math.sin(tw), 0))
            nm = legno_(f"{nome}_asse_{'ab'[s > 0]}_{k + 1}", muovi(bm, M, a0), 1, vox=0.003, smusso=0.002,
                        extra=legno_colore(320 + k + 11 * (s > 0), macchie=False) if k != rifatta else (lambda P, N, c: mescola(c, np.ones(len(P)), TIN["legno_argentato"], 0.35)),
                        locale=spacchi(320 + k, 1, 0.2) if k % 3 == 1 else None)
            unisci(nm, f"{nome}_corrente_{'ab'[s > 0]}_*")
            for j, yy in enumerate(YC):                # un chiodo a testa larga per asse su ogni corrente
                p = M @ np.array([x + (w_ - fug) / 2 + float(rg.uniform(-0.015, 0.015)), yy, T + 0.001]) + a0
                ferro(f"{nm}_chiodo_{j + 1}", sfera(tuple(p), 0.0075, (1, 1, 1), 1), vox=0.0012)
                unisci(f"{nm}_chiodo_{j + 1}", nm); RUGGINI.append((float(p[0]), float(p[1]), float(p[2]), 0.012))
            x += w_
        if rifatta >= 0: difetto("tettuccio", "un'assicella rifatta, più chiara, più corta e un po' storta", "riparazioni dei tettucci di campagna (canonico)")
    # colmo a sella: due assi strette lungo il colmo che coprono la giunta delle falde
    for s in (-1, 1):
        M = rot_x(s * (-sp)) @ np.diag([1, s, 1])
        bm = scatola(-W / 2 - 0.015, W / 2 + 0.015, -0.035, 0.075, T - 0.002, T + 0.018)
        nm = legno_(f"{nome}_sella_{'ab'[s > 0]}", muovi(bm, M, a0), 0, vox=0.003, smusso=0.002, extra=legno_colore(340 + (s > 0), macchie=False))
        unisci(nm, f"{nome}_asse_{'ab'[s > 0]}_*")
    difetto("tettuccio", "tettuccio a capanna di assicelle con le fughe su due puntoni, colmo a sella, teste in vista in gronda", "tettucci dei crocifissi e delle gogne di campagna (canonico)")

def berlina(xc, giro=False):
    """Berlina a palo: un palo (o due per più posti) con la tavola a due metà davanti, all'altezza del collo."""
    global HB
    zc = ZP + HCOL; t = 0.07; post = []
    ztop = zc + float(RR.uniform(0.55, 0.85))
    if NP == 1:
        xs_ = [xc]
    else:
        xs_ = [xc - WT / 2 - LP / 2 + 0.03, xc + WT / 2 + LP / 2 - 0.03]
    for k, x in enumerate(xs_):
        zpi = (zq(x, 0) - 0.15) if not PALCO else ZP - 0.25
        nm = legno_(f"palo_{k + 1}", asta([(x, 0, zpi), (x, 0, ztop)], LP, LP), 2, vox=0.0045, extra=legno_colore(10 + k, ZP), locale=spacchi(10 + k, 2))
        legno_(f"cappello_palo_{k + 1}", cappello(x, 0, ztop - 0.005, LP), 2, vox=0.004, extra=legno_colore(15 + k, ZP))
        unisci(f"cappello_palo_{k + 1}", nm)
        if PALCO: unisci(nm, PALCO)
        else: impronta(f"impronta_palo_{k + 1}", x, 0, LP * 0.9, LP * 0.9, nm)
        post.append(nm)
        if not PALCO:                 # zeppe di pietra piantate attorno al piede del palo
            rg = np.random.default_rng(SEME_P + 31 + k); bms = []
            for j in range(5):
                a = j * 2 * math.pi / 5 + rg.uniform(-0.3, 0.3); r_ = LP * 0.62 + 0.02
                bms.append(sfera((x + r_ * math.cos(a), r_ * math.sin(a), zq(x, 0) + 0.01), rg.uniform(0.035, 0.06), (1.2, 0.9, 0.55), 2))
            oggetto(f"zeppe_palo_{k + 1}", fondi(bms), PIE[1], vox=0.005, extra=lambda P, N, c: mescola(np.repeat(np.asarray(PIE[1])[None, :], len(P), 0), smooth(0.3, 0.8, rumore(P, 12, 3, 33)), TIN["fango"], 0.4))
            unisci(f"zeppe_palo_{k + 1}", nm, f"impronta_palo_{k + 1}")
    if NP == 1:
        y0 = -LP / 2 - t + 0.004
    else:
        y0 = -t / 2
    W = WT if NP > 1 else float(np.clip(WT, 0.75, 0.95))      # un posto: collo e polsi stanno in 75-95 cm
    xa = xc - W / 2 - (0.03 if NP > 1 else 0); xb = xc + W / 2 + (0.03 if NP > 1 else 0)
    manca_s = bool(MANCA and MANCA > 0.55)
    sotto, sopra, fori, h = tavola_berlina("tavola", xc, (xb - xa), zc, y0, t, NP, manca_sopra=manca_s); HB = h
    unisci(sotto, *post)
    if NP > 1:                # le teste delle tavole entrano nelle gole dei pali: piattine chiodate ai lati della gola
        for k, x in enumerate(xs_):
            for s in (-1, 1):
                xx = x + s * (LP / 2 - 0.03)
                piattina(f"piattina_gola_{k + 1}_{'a' if s < 0 else 'b'}", xx - 0.022, xx + 0.022, zc - h - 0.12, zc + h + 0.1, -LP / 2, 4, sotto=[f"palo_{k + 1}"])
    yf = y0
    cerniera_e_chiusura("tavola", xa + 0.04, xb - 0.04, zc, h, yf, sotto, sopra)
    if sopra and RR.random() < 0.6 or (sopra and NP > 1):
        # tondino di ferro sul bordo di sopra con le staffe a U (Aldbury)
        bms = [asta([(xa + 0.05, y0 + t / 2, zc + h + 0.012), (xb - 0.05, y0 + t / 2, zc + h + 0.012)], 0.02, 0.02, tondo=True, n_t=8)]
        for k in range(NP + 1):
            x = xa + 0.12 + (xb - xa - 0.24) * k / max(1, NP)
            bms.append(scatola(x - 0.022, x + 0.022, y0 - 0.006, y0 + 0.001, zc + h - 0.09, zc + h + 0.02))
            bms.append(scatola(x - 0.022, x + 0.022, y0 - 0.006, y0 + t + 0.006, zc + h + 0.012, zc + h + 0.024))
            RUGGINI.append((x, y0, zc + h - 0.09, 0.035))
        ferro("ferro_bordo", fondi(bms)); unisci("ferro_bordo", sopra)
        difetto("tavola", "tondino di ferro sul bordo di sopra della tavola con le staffe a U chiodate", "ceppi di Aldbury (scansione CC BY)")
    if TET == "a_capanna_sul_palo":
        if NP == 1: tettuccio("tettuccio", xc, 0, ztop + 0.12, LP + 0.5, 0.78, ["cappello_palo_1"])
        else:
            legno_("architrave_pali", scatola(xs_[0] - LP / 2, xs_[1] + LP / 2, -LP / 2, LP / 2, ztop + 0.1, ztop + 0.25), 0, vox=0.0045, extra=legno_colore(320))
            unisci("architrave_pali", "cappello_palo_*")
            tettuccio("tettuccio", xc, 0, ztop + 0.25, xs_[1] - xs_[0] + LP + 0.3, 0.6, ["architrave_pali"])
    if ERO: difetto("tavola", "mezza tavola di sopra mangiata dal marcio a sacche lungo il bordo e attorno ai fori, alcune passanti", R.dati["segni"]["legno_eroso"]["motivo"])
    return post, sotto, sopra, zc, ztop

# ---------------------------------------------------------------- ceppi per i piedi
def ceppi(xc, frusta=False):
    """Due ritti piantati con le assi a mezzi fori per le caviglie fra le gole; la panca dietro; col palo della frusta un ritto è alto."""
    lr = LP * 0.82; pitch = 0.62
    LB = NP * pitch + 0.2
    xL, xR = xc - LB / 2 - lr / 2 + 0.035, xc + LB / 2 + lr / 2 - 0.035
    zc = ZP + HCE; h = float(RR.uniform(0.13, 0.17)); t = 0.075
    soglia = (not PALCO) and RR.random() < 0.45 or (MANCA and MANCA > 0.75 and not PALCO)
    solo_soglia = bool(soglia and MANCA and MANCA > 0.75)
    piede = ZP
    if soglia:
        # soglia di pietra (Warslow): un blocco lungo con le due mortase dei ritti e i ferri piombati
        lw = xR - xL + lr + 0.22
        bm = scatola(xc - lw / 2, xc + lw / 2, -0.17, 0.17, Z0 - 0.1, Z0 + 0.2)
        def s_loc(P, N):
            P = P + N * (0.004 * rumore(P, 10, 3, 41) + 0.0015 * rumore(P, 40, 2, 42))[:, None]
            spig = smooth(0.05, 0.0, np.minimum(np.abs(np.abs(P[:, 1]) - 0.17), np.abs(P[:, 2] - Z0 - 0.2)))
            return P - N * (0.01 * spig * smooth(0.2, 0.7, rumore(P, 6, 3, 43) + 0.3))[:, None]
        def s_col(P, N, c):
            cc = np.repeat(np.asarray(PIE[0])[None, :], len(P), 0) * (1 + 0.08 * rumore(P, 18, 3, 44))[:, None]
            cc = mescola(cc, smooth(0.3, 0.8, rumore(P, 5, 3, 45)), np.asarray(PIE).mean(0) * 0.75, 0.35)
            if LIC or COND == "abbandonata":           # licheni gialli e grigi a rosette, fitti al piede (Warslow)
                m, gi, orlo = rosette(P, N, 46, min(1.3, (LIC or 0.8)) * 0.9)
                cc = mescola(cc, m * gi, TIN["lichene_giallo"], 0.6); cc = mescola(cc, m * (~gi), TIN["lichene_grigio"], 0.5)
                cc = np.minimum(cc * (1 + 0.12 * orlo)[:, None], 1)
            return mescola(cc, colature(P), TIN["colatura_ruggine"], 0.8)
        oggetto("soglia_ceppi", bm, PIE[0], vox=0.006, locale=s_loc, extra=s_col, smusso=0.012)
        impronta("impronta_soglia", xc, 0, lw / 2 + 0.03, 0.2, "soglia_ceppi"); piede = Z0 + 0.2
        # ferri piombati: staffe a ponte e anelli, con la colata di piombo attorno al piede
        bms = []; pb = []
        nf = NP * 2
        for k in range(nf):
            x = xc - LB / 2 + 0.1 + (LB - 0.2) * k / max(1, nf - 1)
            if k % 2 == 0: bms.append(tubo([(x - 0.06 * math.cos(a), 0.0, Z0 + 0.2 + 0.06 * math.sin(a)) for a in np.linspace(0, math.pi, 14)], 0.011, 6))
            else: bms.append(tubo([(x + 0.045 * math.cos(a), 0.035 * math.sin(a) * 0, Z0 + 0.25 + 0.045 * math.sin(a) + 0.0) for a in np.linspace(0, 2 * math.pi, 18)], 0.009, 6)); bms.append(asta([(x, 0, Z0 + 0.19), (x, 0, Z0 + 0.212)], 0.016, 0.016, tondo=True, n_t=8))
            pb.append(sfera((x - (0.06 if k % 2 == 0 else 0), 0, Z0 + 0.2), 0.022, (1.1, 1.0, 0.18), 2))
            if k % 2 == 0: pb.append(sfera((x + 0.06, 0, Z0 + 0.2), 0.022, (1.1, 1.0, 0.18), 2))
            RUGGINI.append((x, -0.17, Z0 + 0.2, 0.05))
        ferro("ferri_soglia", fondi(bms)); oggetto("piombo_ferri", fondi(pb), TIN["piombo_ossidato"], vox=0.002)
        unisci("piombo_ferri", "soglia_ceppi"); unisci("ferri_soglia", "piombo_ferri")
        difetto("ceppi", "soglia di pietra coi ferri piombati" + (": del legno non resta niente" if solo_soglia else " sotto i ritti"), "ceppi di Warslow (scansione CC BY)")
    if solo_soglia:
        difetto("pezzo mancante", "ritti e assi spariti: restano la soglia di pietra, i ferri arrugginiti e le mortase vuote", R.dati["segni"]["pezzo_mancante"]["motivo"])
        for x in (xL, xR):
            pass
        return None
    post = []
    for k, x in enumerate((xL, xR)):
        alto = frusta and k == 1
        ztop = (ZP + float(RR.uniform(2.05, 2.35))) if alto else (zc + h + float(RR.uniform(0.2, 0.32)))
        zpi = (piede - 0.06) if soglia else ((zq(x, 0) - 0.2) if not PALCO else ZP - 0.2)
        l_ = lr * (1.12 if alto else 1.0)
        nm = legno_(f"ritto_{k + 1}", asta([(x, 0, zpi), (x, 0, ztop)], l_, l_), 2, vox=0.0045, extra=legno_colore(20 + k, piede), locale=spacchi(20 + k, 2))
        legno_(f"cappello_ritto_{k + 1}", cappello(x, 0, ztop - 0.005, l_), 2, vox=0.004, extra=legno_colore(25 + k, piede))
        unisci(f"cappello_ritto_{k + 1}", nm)
        if soglia: unisci(nm, "soglia_ceppi")
        elif PALCO: unisci(nm, PALCO)
        else: impronta(f"impronta_ritto_{k + 1}", x, 0, l_ * 0.9, l_ * 0.9, nm)
        post.append(nm)
        for s in (-1, 1):            # piattine ai lati della gola, davanti (Aldbury)
            xx = x - (1 if k == 0 else -1) * 0.0 + s * (l_ / 2 - 0.028)
            piattina(f"piattina_ritto_{k + 1}_{'a' if s < 0 else 'b'}", xx - 0.02, xx + 0.02, zc - h - 0.08, zc + h + 0.06, -l_ / 2, 4, sotto=[nm])
    fori = []
    for k in range(NP):
        cx = xc - LB / 2 + 0.1 + pitch * (k + 0.5)
        fori += [(cx - 0.11, FCV / 2), (cx + 0.11, FCV / 2)]
    xa, xb = xL, xR
    bm = prisma_xz(contorno_asse(xa, xb, zc - h, zc, fori, False), -t / 2, t / 2)
    bm = erosione(bm, xa + lr / 2, xb - lr / 2, zc, -1, -t / 2, t / 2, fori, int(2 + 4 * (ERO or 0)), SEME_P + 211, (ERO or 0) * 0.45)
    legno_("asse_sotto", bm, 0, vox=0.0035, extra=col_fori(fori, zc, 212), locale=fori_loc(fori, zc, 213))
    unisci("asse_sotto", *post)
    manca_s = bool(MANCA and MANCA > 0.5)
    if not manca_s:
        bm = prisma_xz(contorno_asse(xa, xb, zc, zc + h, fori, True), -t / 2, t / 2)
        bm = erosione(bm, xa + lr / 2, xb - lr / 2, zc + h, 1, -t / 2, t / 2, fori, int(4 + 12 * (ERO or 0)), SEME_P + 214, ERO)
        legno_("asse_sopra", bm, 0, vox=0.0035, extra=col_fori(fori, zc, 215), locale=fori_loc(fori, zc, 216))
        unisci("asse_sopra", "asse_sotto", *post)
        # tondino sul bordo alto con le staffe a U (Aldbury)
        bms = [asta([(xa + lr / 2 - 0.01, 0, zc + h + 0.012), (xb - lr / 2 + 0.01, 0, zc + h + 0.012)], 0.02, 0.02, tondo=True, n_t=8)]
        for k in range(NP + 2):
            x = xa + lr / 2 + 0.08 + (xb - xa - lr - 0.16) * k / (NP + 1)
            bms.append(scatola(x - 0.022, x + 0.022, -t / 2 - 0.006, -t / 2 + 0.001, zc + h - 0.08, zc + h + 0.02))
            bms.append(scatola(x - 0.022, x + 0.022, -t / 2 - 0.006, t / 2 + 0.006, zc + h + 0.012, zc + h + 0.024))
            RUGGINI.append((x, -t / 2, zc + h - 0.08, 0.035))
        ferro("ferro_bordo", fondi(bms)); unisci("ferro_bordo", "asse_sopra")
        # chiusura sul capo destro: lucchetto con la staffa, perno passante, o chiavistello sul ritto
        x_ch = xb - lr / 2 - 0.05
        if CHI == "lucchetto_e_staffa":
            ferro("staffa_ceppi", fondi([scatola(x_ch - 0.13, x_ch + 0.02, -t / 2 - 0.007, -t / 2 + 0.001, zc + h - 0.05, zc + h - 0.01),
                                          scatola(x_ch - 0.01, x_ch + 0.03, -t / 2 - 0.007, -t / 2 + 0.001, zc - 0.06, zc + h - 0.01)]))
            unisci("staffa_ceppi", "asse_sopra", "asse_sotto")
            ferro("occhiello_ceppi", tubo([(x_ch + 0.01, -t / 2 - 0.02 + 0.012 * math.sin(a), zc - 0.05 + 0.012 * math.cos(a)) for a in np.linspace(0, 2 * math.pi, 14)], 0.005, 6))
            unisci("occhiello_ceppi", "staffa_ceppi"); lucchetto("lucchetto_ceppi", x_ch + 0.01, -t / 2 - 0.024, zc - 0.06, ["occhiello_ceppi"])
        elif CHI == "perno_a_chiavetta":
            xp = xR
            ferro("perno_ceppi", fondi([asta([(xp, -lr / 2 - 0.03, zc + h * 0.5), (xp, lr / 2 + 0.03, zc + h * 0.5)], 0.022, 0.022, tondo=True, n_t=10),
                                       sfera((xp, -lr / 2 - 0.03, zc + h * 0.5), 0.024, (1, 0.5, 1), 1)]))
            unisci("perno_ceppi", "ritto_2")
            catena("catenella_ceppi", (xp, -lr / 2 - 0.03, zc + h * 0.5 - 0.02), (xp + 0.06, -lr / 2 - 0.03, zc - 0.15), 7, r=0.016, filo=0.003)
            unisci("catenella_ceppi", "perno_ceppi")
        else:
            # chiavistello chiuso: la stanga entra nel cavallotto sul ritto, la manopola sta prima dei cavallotti
            ferro("chiavistello_ceppi", fondi([asta([(xR + 0.07, -lr / 2 - 0.016, zc + h * 0.6), (xR - lr / 2 - 0.09, -lr / 2 - 0.016, zc + h * 0.6)], 0.022, 0.022, tondo=True, n_t=10),
                                              asta([(xR - 0.075, -lr / 2 - 0.016, zc + h * 0.6), (xR - 0.075, -lr / 2 - 0.06, zc + h * 0.6)], 0.016, 0.016, tondo=True, n_t=8)]))
            for k, d in enumerate((-0.03, 0.04)):
                ferro(f"cavallotto_ceppi_{k + 1}", tubo([(xR + d, -lr / 2 - 0.016 + 0.0145 * math.sin(a), zc + h * 0.6 + 0.0145 * math.cos(a)) for a in np.linspace(-0.2, math.pi + 0.2, 14)], 0.004, 6))
                unisci(f"cavallotto_ceppi_{k + 1}", "ritto_2", "chiavistello_ceppi")
    else:
        difetto("pezzo mancante", "l'asse di sopra è sparita: restano l'asse di sotto coi mezzi fori e le gole vuote", R.dati["segni"]["pezzo_mancante"]["motivo"])
    if frusta:
        # manette al palo della frusta: due ganci piantati e le manette di ferro appese, più una catena (Aldbury)
        x = xR; l_ = lr * 1.12; zz = ZP + float(RR.uniform(1.7, 1.9))
        for k, dz in enumerate((0.0, -0.32)):
            gz = zz + dz
            g = fondi([asta([(x, -l_ / 2 + 0.01, gz), (x, -l_ / 2 - 0.05, gz)], 0.016, 0.016, tondo=True, n_t=8),
                       tubo([(x, -l_ / 2 - 0.05 - 0.02 * math.sin(a), gz + 0.02 - 0.02 * math.cos(a)) for a in np.linspace(0, math.pi * 1.2, 10)], 0.007, 6)])
            ferro(f"gancio_{k + 1}", g); unisci(f"gancio_{k + 1}", "ritto_2")
            # manetta: anello a due metà con la cerniera, appesa al gancio
            cx, cy, cz = x, -l_ / 2 - 0.035, gz - 0.064          # l'occhio della manetta infilato sul gambo del gancio
            man = tubo([(cx + 0.045 * math.cos(a), cy, cz + 0.045 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 22)], 0.008, 6)
            occ = tubo([(cx + 0.0135 * math.cos(a), cy, gz + 0.0135 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 14)], 0.005, 6)
            ferro(f"manetta_{k + 1}", fondi([man, occ])); unisci(f"manetta_{k + 1}", f"gancio_{k + 1}")
            RUGGINI.append((x, -l_ / 2, gz - 0.12, 0.04))
        difetto("palo della frusta", "ritto alto con due ganci e le manette di ferro appese", "ceppi e palo della frusta di Aldbury (scansione CC BY)")
    if RR.random() < 0.7:
        # panca dietro i ceppi: chi sta ai ceppi siede con le gambe tese verso la piazza
        yb = 0.62; zs = ZP + float(RR.uniform(0.4, 0.46)); lb = LB + 0.3
        legno_("panca_ceppi", scatola(xc - lb / 2, xc + lb / 2, yb - 0.14, yb + 0.14, zs - 0.06, zs), 0, vox=0.004, extra=legno_colore(230, piede), locale=spacchi(230, 0))
        for k, sx in enumerate((-1, 1)):
            for j, sy in enumerate((-1, 1)):
                x = xc + sx * (lb / 2 - 0.12); y = yb + sy * 0.08
                xb_ = x + sx * 0.05; yb2 = y + sy * 0.06
                nm = legno_(f"gamba_panca_{k + 1}_{j + 1}", asta([(xb_, yb2, (zq(xb_, yb2) - 0.02) if not PALCO else ZP - 0.01), (x, y, zs - 0.04)], 0.055, 0.055, tondo=True, n_t=10), 2, vox=0.0035, extra=legno_colore(232 + k * 2 + j, piede))
                unisci(nm, "panca_ceppi")
                if PALCO: unisci(nm, PALCO)
                else: impronta(f"impronta_gamba_{k + 1}_{j + 1}", xb_, yb2, 0.05, 0.05, nm)
        difetto("panca", "panca dietro i ceppi, con le gambe divaricate a incastro", "ceppi dei villaggi (canonico)")
    if ERO: difetto("asse", "asse di sopra mangiata dal marcio a sacche lungo il bordo alto e attorno ai fori, alcune passanti", R.dati["segni"]["legno_eroso"]["motivo"])
    return post

# ---------------------------------------------------------------- colonna col collare (gogna)
def colonna(xc):
    """Colonna di pietra (Pranger): gradini quadrati, dado ottagonale con lo zoccolo, fusto ottagonale, cornice, piramide, guglia e palla;
    il collare di ferro alla catena piombata sulla faccia verso la piazza."""
    ng = {"a_terra": 1, "pedana_bassa": 2, "palco_alto_con_scala": 3}[PAL] if PAL != "a_terra" else R.scelta("gradini_colonna")
    pie_c = np.asarray(PIE[int(RR.integers(0, len(PIE)))])
    def p_col(seme, base=None):
        b = pie_c if base is None else base
        def f(P, N, c):
            cc = np.repeat(np.asarray(b)[None, :], len(P), 0) * (1 + 0.07 * rumore(P, 20, 3, seme))[:, None]
            cc = mescola(cc, smooth(0.3, 0.9, rumore(P, 5, 4, seme + 1)), np.asarray(PIE).mean(0) * 0.75, 0.3)
            cc = mescola(cc, (np.abs(N[:, 2]) < 0.5) * smooth(0.55, 0.85, rumore(P * [1, 1, 0.12], 9, 3, seme + 2)), np.asarray(b) * 0.5, 0.45 * min(1.2, KC))
            if LIC:
                m, gi, orlo = rosette(P, N, seme + 3, min(1.2, LIC) * 0.7)
                cc = mescola(cc, m * (~gi), TIN["lichene_grigio"], 0.55); cc = mescola(cc, m * gi, TIN["lichene_giallo"], 0.5)
            return mescola(cc, colature(P), TIN["colatura_ruggine"], 0.8)
        return f
    def p_loc(seme, giunti=True):
        def f(P, N):
            P = P + N * (0.003 * rumore(P, 14, 3, seme) + 0.001 * rumore(P, 50, 2, seme + 1))[:, None]
            return P
        return f
    z = Z0; L = float(RR.uniform(0.75, 0.95)) + 0.32 * ng; nomi = []
    for k in range(ng):
        hh = float(RR.uniform(0.18, 0.26))
        nm = oggetto(f"gradino_{k + 1}", scatola(xc - L / 2, xc + L / 2, -L / 2, L / 2, z - (0.08 if k == 0 else 0.01), z + hh), PIE[0], vox=0.007,
                     locale=p_loc(400 + k), extra=p_col(410 + k, PIE[(k + 1) % len(PIE)]), smusso=0.012)
        if k == 0: impronta("impronta_gradino", xc, -L / 2 + 0.06, 0.3, 0.14, nm)     # gradino affondato: impronta fitta sul bordo (seme 510)
        else: unisci(nm, f"gradino_{k}")
        nomi.append(nm); z += hh; L -= 0.32
    estendi(xc - L / 2 - 0.32 * ng - 1.0, xc + L / 2 + 0.32 * ng + 1.0, -L / 2 - 0.32 * ng - 1.2, L / 2 + 0.32 * ng + 1.0)
    # dado ottagonale con lo zoccolo e la cornice
    def ott(r): return [(xc + r / math.cos(math.pi / 8) * math.cos(math.pi / 8 + j * math.pi / 4), r / math.cos(math.pi / 8) * math.sin(math.pi / 8 + j * math.pi / 4)) for j in range(8)]
    rd = float(RR.uniform(0.2, 0.26)); hd = float(RR.uniform(0.45, 0.6))
    oggetto("zoccolo_dado", prisma(ott(rd + 0.04), z - 0.01, z + 0.08), pie_c, vox=0.005, extra=p_col(420), smusso=0.008); unisci("zoccolo_dado", nomi[-1])
    oggetto("dado", prisma(ott(rd), z + 0.07, z + 0.07 + hd), pie_c, vox=0.005, extra=p_col(421), locale=p_loc(421), smusso=0.006); unisci("dado", "zoccolo_dado")
    oggetto("cornice_dado", prisma(ott(rd + 0.03), z + 0.06 + hd, z + 0.13 + hd), pie_c, vox=0.005, extra=p_col(422), smusso=0.01); unisci("cornice_dado", "dado")
    zf = z + 0.12 + hd; hf = float(RR.uniform(1.55, 2.0)); rf = rd * float(RR.uniform(0.6, 0.72))
    COLI.update(rd=rd, zd=z + 0.07 + hd, rf=rf, zf=zf, hf=hf)
    bm = bmesh.new(); an = []
    for tt in np.linspace(0, 1, 16):
        r_ = rf * (1 - 0.1 * tt) + 0.005 * math.sin(math.pi * tt)
        an.append([bm.verts.new((x, y, zf + hf * tt)) for x, y in ott(r_)])
    for A, B in zip(an, an[1:]):
        for i in range(8): bm.faces.new((A[i], A[(i + 1) % 8], B[(i + 1) % 8], B[i]))
    bm.faces.new(an[0][::-1]); bm.faces.new(an[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    oggetto("fusto", bm, pie_c, vox=0.005, extra=p_col(423), locale=p_loc(423), smusso=0.004); unisci("fusto", "cornice_dado")
    zc = zf + hf
    oggetto("capitello", prisma(ott(rf + 0.06), zc - 0.01, zc + 0.1), pie_c, vox=0.005, extra=p_col(424), smusso=0.012); unisci("capitello", "fusto")
    # piramide ottagonale, guglia e palla
    bm = bmesh.new(); base = [bm.verts.new((x, y, zc + 0.09)) for x, y in ott(rf + 0.08)]; hp_ = float(RR.uniform(0.32, 0.45)); top = bm.verts.new((xc, 0, zc + 0.09 + hp_))
    for i in range(8): bm.faces.new((base[i], base[(i + 1) % 8], top))
    bm.faces.new(base[::-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    oggetto("cappello_colonna", bm, pie_c, vox=0.005, extra=p_col(425), smusso=0.005); unisci("cappello_colonna", "capitello")
    ztop = zc + 0.09 + hp_            # la punta vera della piramide (prima era fissa a 0,38 e il perno restava staccato)
    if not (MANCA and MANCA > 0.8):
        oggetto("palla", sfera((xc, 0, ztop + 0.03), 0.07, (1, 1, 1), 3), pie_c, vox=0.004, extra=p_col(426)); unisci("palla", "cappello_colonna")
    else:
        difetto("pezzo mancante", "la palla in cima è caduta: resta il perno di ferro nel cappello", R.dati["segni"]["pezzo_mancante"]["motivo"])
        ferro("perno_palla", asta([(xc, 0, ztop - 0.12), (xc, 0, ztop + 0.04)], 0.016, 0.016, tondo=True, n_t=8)); unisci("perno_palla", "cappello_colonna")
    # collari: staffa piombata sulla faccia, catena, collare a due metà con cerniera e chiusura
    nm_c = []
    for k in range(NP):
        ang = -math.pi / 2 + (k * math.pi / 2 if NP > 1 else 0) * (1 if k == 0 else 1)
        fx, fy = math.cos(ang), math.sin(ang)
        zst = Z0 + HCO + 0.3 if (zf - Z0) < HCO + 0.3 else zf + 0.15
        tt_ = (zst - zf) / hf; r_s = rf * (1 - 0.1 * tt_) + 0.005 * math.sin(math.pi * tt_) - 0.002       # apotema del fusto a quella quota
        sx, sy = xc + fx * r_s, fy * r_s
        st = fondi([asta([(sx - fx * 0.05, sy - fy * 0.05, zst), (sx + fx * 0.04, sy + fy * 0.04, zst)], 0.02, 0.02, tondo=True, n_t=8),
                    tubo([(sx + fx * 0.055 + fx * 0.02 * math.cos(a), sy + fy * 0.055 + fy * 0.02 * math.cos(a), zst - 0.02 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 14)], 0.007, 6)])
        ferro(f"staffa_collare_{k + 1}", st); unisci(f"staffa_collare_{k + 1}", "fusto")
        oggetto(f"piombo_staffa_{k + 1}", sfera((sx + fx * 0.003, sy + fy * 0.003, zst), 0.04, (1 if abs(fx) < 0.5 else 0.25, 0.25 if abs(fx) < 0.5 else 1, 1.1), 2), TIN["piombo_ossidato"], vox=0.002)
        unisci(f"piombo_staffa_{k + 1}", "fusto"); unisci(f"staffa_collare_{k + 1}", f"piombo_staffa_{k + 1}")
        RUGGINI.append((sx, sy, zst - 0.03, 0.06))
        p0 = np.array([sx + fx * 0.075, sy + fy * 0.075, zst - 0.02])
        nmag = R.scelta("maglie_catena_collare")
        rotta = bool(MANCA) and k == 0
        if rotta:
            p1 = p0 + np.array([fx * 0.02, fy * 0.02, -0.06 * (nmag - 3)])
            catena(f"catena_collare_{k + 1}", p0, p1, nmag - 3, r=0.034, filo=0.0075); unisci(f"catena_collare_{k + 1}", f"staffa_collare_{k + 1}")
            difetto("pezzo mancante", "il collare non c'è più: pende la catena spezzata, l'ultima maglia aperta", R.dati["segni"]["pezzo_mancante"]["motivo"])
            continue
        # la catena pende quasi dritta; il collare aperto pende sotto, appoggiato al fusto
        p1 = p0 + np.array([fx * 0.03, fy * 0.03, -0.062 * nmag])
        catena(f"catena_collare_{k + 1}", p0, p1, nmag, r=0.034, filo=0.0075); unisci(f"catena_collare_{k + 1}", f"staffa_collare_{k + 1}")
        cc = p1 + np.array([fx * 0.02, fy * 0.02, -0.075])
        e1 = np.array([fx, fy, 0.0]); e2 = np.array([0, 0, 1.0]); lat = np.array([-fy, fx, 0.0])
        ap = math.radians(float(RR.uniform(25, 55)))         # collare aperto: le due metà si allargano dalla cerniera in alto
        bms = []
        for s in (-1, 1):
            arco = [cc + e2 * 0.07 * math.cos(a) + (lat * s) * 0.07 * math.sin(a) * (1.0) for a in np.linspace(0, math.pi, 16)]
            arco = [cc + e2 * 0.07 + rot_axis(np.array(q) - cc - e2 * 0.07, e1, s * ap) for q in arco]
            bms.append(asta(arco, 0.006, 0.03, su=tuple(e1)))
        bms.append(tubo([cc + e2 * 0.07 + e1 * 0.012 * math.cos(a) + lat * 0.012 * math.sin(a) for a in np.linspace(0, 2 * math.pi, 12)], 0.006, 6))
        ferro(f"collare_{k + 1}", fondi(bms)); unisci(f"collare_{k + 1}", f"catena_collare_{k + 1}")
        nm_c.append(f"collare_{k + 1}")
        if CHI == "lucchetto_e_staffa" and k == 0:
            hg = cc + e2 * 0.07; orec = []
            for s in (-1, 1):            # orecchie forate in fondo alle due metà, dove passa il lucchetto
                en = hg + rot_axis(-0.14 * e2, e1, s * ap)
                orec.append(tubo([en + e1 * 0.012 * math.cos(a) + (e2 * math.cos(s * ap) + lat * math.sin(s * ap)) * 0.0 + np.cross(e1, e2 * math.cos(s * ap) + lat * math.sin(s * ap)) * 0.012 * math.sin(a) for a in np.linspace(0, 2 * math.pi, 12)], 0.004, 6))
            ferro(f"orecchie_collare_{k + 1}", fondi(orec))
            unisci(f"orecchie_collare_{k + 1}", f"collare_{k + 1}")
    if NP > 1: difetto("collari", "due collari alla catena, su due facce della colonna", "posti della scheda delle variabili")
    difetto("colonna", f"colonna ottagonale su {ng} gradini con dado, cornice, piramide e palla", "gogna a colonna austriaca (Pranger, scansione CC BY)")
    return "fusto"

def rot_axis(v, ax, a):
    ax = ax / np.linalg.norm(ax); v = np.asarray(v, float)
    return v * math.cos(a) + np.cross(ax, v) * math.sin(a) + ax * (ax @ v) * (1 - math.cos(a))

# ---------------------------------------------------------------- berlina girevole coperta
def girevole(xc):
    """Palo centrale su una ralla di ferro, telaio di quattro tavole attorno al palo (i posti su alcune facce), stanga per girarla,
    tetto a padiglione su quattro ritti agli angoli del palco."""
    zc = ZP + HCOL; t = 0.065; Wq = float(RR.uniform(0.8, 0.95)); h = float(RR.uniform(0.15, 0.18))
    rpal = LP * 0.62
    ztop = zc + 0.9
    legno_("palo_girevole", asta([(xc, 0, ZP - 0.25), (xc, 0, ztop)], rpal * 2, rpal * 2, tondo=True, n_t=12), 2, vox=0.0045, extra=legno_colore(500, ZP), locale=spacchi(500, 2))
    unisci("palo_girevole", PALCO)
    ferro("ralla", rivolta([(rpal - 0.004, ZP - 0.002), (rpal + 0.09, ZP - 0.002), (rpal + 0.09, ZP + 0.03), (rpal - 0.004, ZP + 0.03)], 32), vox=0.0025)
    unisci("ralla", "palo_girevole", PALCO)
    rot0 = math.radians(float(RR.uniform(-25, 25)))          # il telaio è girato di un poco: la berlina gira
    lati = []
    for k in range(4):
        a = rot0 + k * math.pi / 2
        M = rot_z(a)
        posti_qui = 1 if k < NP else 0
        if MANCA and k == 3: continue
        T_ = np.array([xc, 0, 0])
        ruota = (M, T_)
        # nel riferimento della faccia: tavola centrata in x=0, davanti a y0 = -Wq/2 - t
        y0 = -Wq / 2 - t
        sotto, sopra, fori, _h = tavola_berlina(f"lato_{k + 1}", 0.0, Wq + 2 * t, zc, y0, t, posti_qui, ruota=ruota, h=h) if posti_qui else (None, None, [], h)
        if not posti_qui:
            bm = scatola(-Wq / 2 - t, Wq / 2 + t, y0, y0 + t, zc - h, zc + h); muovi(bm, M, T_)
            sotto = legno_(f"lato_{k + 1}_cieco", bm, 0, vox=0.0035, extra=legno_colore(510 + k), locale=spacchi(510 + k, 0))
        else:
            fx = [(xc + (M @ np.array([fx_, 0, 0]))[0]) for fx_, fr in fori]
            cerniera_e_chiusura(f"lato_{k + 1}", -Wq / 2, Wq / 2 - 0.04, zc, h, y0, sotto, sopra, ruota=ruota)
        lati.append((sotto, sopra))
        # braccio dal palo alla tavola
        bm = scatola(-0.04, 0.04, -Wq / 2 - 0.015, -rpal + 0.02, zc - 0.085, zc + 0.015); muovi(bm, M, T_)   # incastrato nella metà di sotto
        legno_(f"braccio_{k + 1}", bm, 1, vox=0.004, extra=legno_colore(520 + k))
        unisci(f"braccio_{k + 1}", "palo_girevole", sotto)
    # stanga per girare la berlina, passante nel palo sotto il telaio
    if not MANCA:
        a = rot0 + math.pi / 4; d = np.array([math.cos(a), math.sin(a), 0])
        p0 = np.array([xc, 0, ZP + 0.55]) - d * 0.75; p1 = np.array([xc, 0, ZP + 0.55]) + d * 0.75
        legno_("stanga", asta([p0, p1], 0.055, 0.055, tondo=True, n_t=10), 0 if abs(d[0]) > 0.5 else 1, vox=0.0035, extra=legno_colore(530))
        unisci("stanga", "palo_girevole")
    else:
        difetto("pezzo mancante", "manca la stanga per girarla e una delle quattro tavole del telaio", R.dati["segni"]["pezzo_mancante"]["motivo"])
    # tetto a padiglione su quattro ritti agli angoli del palco
    x0, x1, y0p, y1p = LATO_PAL
    zt0 = ztop + float(RR.uniform(0.25, 0.4)); cr = []
    for i, x in enumerate((x0 + 0.1, x1 - 0.1)):
        for j, y in enumerate((y0p + 0.1, y1p - 0.1)):
            nm = legno_(f"ritto_tetto_{i + 1}_{j + 1}", asta([(x, y, ZP - 0.02), (x, y, zt0 + 0.22)], 0.13, 0.13), 2, vox=0.0045, extra=legno_colore(540 + i * 2 + j, ZP), locale=spacchi(540 + i * 2 + j, 2))
            unisci(nm, PALCO); cr.append((x, y))
    for k, (a, b) in enumerate([((x0 + 0.03, y0p + 0.1), (x1 - 0.03, y0p + 0.1)), ((x0 + 0.03, y1p - 0.1), (x1 - 0.03, y1p - 0.1))]):
        legno_(f"corrente_{k + 1}", asta([(a[0], a[1], zt0 + 0.2), (b[0], b[1], zt0 + 0.2)], 0.13, 0.12), 0, vox=0.0045, extra=legno_colore(550 + k)); unisci(f"corrente_{k + 1}", "ritto_tetto_*")
    for k, (a, b) in enumerate([((x0 + 0.1, y0p + 0.03), (x0 + 0.1, y1p - 0.03)), ((x1 - 0.1, y0p + 0.03), (x1 - 0.1, y1p - 0.03))]):
        legno_(f"corrente_t_{k + 1}", asta([(a[0], a[1], zt0 + 0.2), (b[0], b[1], zt0 + 0.2)], 0.12, 0.12), 1, vox=0.0045, extra=legno_colore(555 + k)); unisci(f"corrente_t_{k + 1}", "corrente_*")
    for k, (x, y) in enumerate(cr):                   # saette
        sx = 1 if x < xc else -1
        nm = legno_(f"saetta_tetto_{k + 1}", asta([(x, y, zt0 - 0.45), (x + sx * 0.42, y, zt0 + 0.17)], 0.09, 0.09), 2, vox=0.0045, extra=legno_colore(560 + k))
        unisci(nm, f"ritto_tetto_{1 if x < xc else 2}_{1 if y < 0 else 2}", "corrente_*")
    # quattro puntoni d'angolo dagli incroci delle banchine all'apice, poi le tavole che scendono dritte e si tagliano sui displuvi
    hin = (x1 - x0) / 2 - 0.1; pend_ = math.tan(math.radians(float(RR.uniform(35, 45)))); zpl = zt0 + 0.26
    def zt_(d): return zpl + (hin - d) * pend_                     # quota del piano di falda (sotto le tavole) a distanza d dall'asse
    c2 = np.array([xc, (y0p + y1p) / 2]); apice = np.array([c2[0], c2[1], zt_(0.0)]); gr = 0.32
    for k, (sx_, sy_) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        a_ = np.array([c2[0] + sx_ * hin, c2[1] + sy_ * hin, zpl - 0.05]); b_ = apice - np.array([0, 0, 0.06])
        legno_(f"puntone_{k + 1}", asta([a_, b_], 0.1, 0.1, su=(0, 0, 1)), 2, vox=0.0045, extra=legno_colore(565 + k)); unisci(f"puntone_{k + 1}", "corrente_*")
    falde = []; tolte = 0
    rg = np.random.default_rng(SEME_P + 571)
    for f in range(4):
        a = f * math.pi / 2; M = rot_z(a); c_ = np.array([c2[0], c2[1], 0])
        half = hin + gr; n = int(half * 2 / 0.19)
        for j in range(n):
            u0 = -half + j * half * 2 / n; u1 = u0 + half * 2 / n - 0.006
            if MANCA and rg.random() < 0.12: tolte += 1; continue
            # tavola dal gronda in su, tagliata dal displuvio (|u| = d)
            d0, d1 = max(abs(u0), 0.01), max(abs(u1), 0.01)
            if u0 < 0 < u1: d0 = d1 = 0.01
            p = [np.array([u0, -half, zt_(half)]), np.array([u1, -half, zt_(half)]), np.array([u1, -d1, zt_(d1)]), np.array([u0, -d0, zt_(d0)])]
            q = [M @ v + c_ for v in p]
            bm = bmesh.new(); vs = [bm.verts.new(tuple(v)) for v in q] + [bm.verts.new(tuple(v + np.array([0, 0, 0.022]))) for v in q]
            for fc in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)): bm.faces.new([vs[i] for i in fc])
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            falde.append(bm)
    legno_("tetto_tavole", fondi(falde), 1, vox=0.004, extra=legno_colore(580, macchie=False), locale=spacchi(580, 1, 0.5)); unisci("tetto_tavole", "corrente_t_*", "corrente_*")
    legno_("pinnacolo", asta([apice - np.array([0, 0, 0.05]), apice + np.array([0, 0, 0.32])], 0.11, 0.11, 0.05, 0.05, tondo=True, n_t=8), 2, vox=0.004, extra=legno_colore(590))
    unisci("pinnacolo", "tetto_tavole")
    if tolte: difetto("tetto", f"{tolte} tavole del tetto mancanti, si vede la struttura sotto", R.dati["segni"]["pezzo_mancante"]["motivo"])
    difetto("berlina girevole", f"telaio di quattro tavole attorno al palo, {NP} posti, girato di {math.degrees(rot0):.0f}°; tetto a padiglione di tavole", "berlina girevole delle città di mercato (canonico)")
    return "palo_girevole", zc

# ---------------------------------------------------------------- costruzione
ZCOLLO = None; ZBASE_STRUM = Z0; HB = 0.17; post = []; COLI = {}
def apotema_fusto(z):
    tt_ = (z - COLI["zf"]) / COLI["hf"]; return COLI["rf"] * (1 - 0.1 * tt_) + 0.005 * math.sin(math.pi * tt_)
if TIPO in ("berlina_a_palo",):
    wtot = (WT if NP > 1 else 0.95) + (2 * LP if NP > 1 else 0) + 0.8
    palco(-wtot / 2, wtot / 2, -1.0, 0.9)
    post, sotto, sopra, ZCOLLO, ZTOP = berlina(0.0)
    STRUM = post[0]
elif TIPO in ("ceppi_per_i_piedi", "ceppi_e_palo_della_frusta"):
    wtot = NP * 0.62 + 0.2 + 2 * LP + 0.6
    palco(-wtot / 2, wtot / 2, -0.8, 1.1)
    post = ceppi(0.0, frusta=(TIPO == "ceppi_e_palo_della_frusta"))
    STRUM = post[0] if post else "soglia_ceppi"
elif TIPO == "collare_alla_colonna":
    STRUM = colonna(0.0)
else:
    s = float(RR.uniform(2.6, 3.1))
    palco(-s / 2, s / 2, -s / 2, s / 2)
    STRUM, ZCOLLO = girevole(0.0)

# ---------------------------------------------------------------- muro del palazzo dietro
if POS == "contro_il_muro_del_palazzo":
    YM = (LATO_PAL[3] + 0.35) if PALCO else (1.0 if TIPO != "collare_alla_colonna" else 1.3)
    LW = max(4.2, (LATO_PAL[1] - LATO_PAL[0]) + 1.6); HW = 3.6 + (1.2 if PAL == "palco_alto_con_scala" else 0)
    TM = "pietre" if RR.random() < 0.65 else "mattoni"
    def m_loc(P, N):
        front = N[:, 1] < -0.6
        d, *_ = G.rilievo_muratura(P[:, 0] + 4, P[:, 2], TM, 601, P)
        return P + N * (d * front)[:, None]
    def m_col(P, N, c):
        cc = G.colore_muratura(c, *G.rilievo_muratura(P[:, 0] + 4, P[:, 2], TM, 601, P)[1:], TM, P)
        cc = mescola(cc, smooth(Z0 + 0.5, Z0, P[:, 2] + 0.08 * rumore(P, 6, 3, 602)), TIN["sporco_al_piede"], 0.55)
        return mescola(cc, colature(P), TIN["colatura_ruggine"], 0.7)
    oggetto("muro_palazzo", scatola(-LW / 2, LW / 2, YM, YM + 0.5, Z0 - 0.12, Z0 + HW), PIE[0], vox=0.008, locale=m_loc, extra=m_col)
    unisci("muro_palazzo", "suolo"); estendi(-LW / 2 - 0.3, LW / 2 + 0.3, EXT[2], YM + 0.6)
    # zoccolo e una porta murata ad arco, il segno del palazzo del comune
    oggetto("zoccolo_palazzo", scatola(-LW / 2, LW / 2, YM - 0.12, YM + 0.02, Z0 - 0.05, Z0 + 0.35), PIE[1], vox=0.006, smusso=0.01,
            extra=lambda P, N, c: mescola(G.colore_muratura(c, *G.rilievo_muratura(P[:, 0] * 0.7 + 9, P[:, 2] * 2, "pietre", 603, P)[1:], "pietre", P), smooth(Z0 + 0.3, Z0, P[:, 2]), TIN["sporco_al_piede"], 0.5))
    unisci("zoccolo_palazzo", "muro_palazzo", "suolo")
    difetto("posto", f"contro il muro del palazzo ({'pietre' if TM == 'pietre' else 'mattoni'}), con lo zoccolo sporco al piede", "posto della scheda delle variabili")
    if TIPO == "collare_alla_colonna": pass

# ---------------------------------------------------------------- cose addosso
rg_a = np.random.default_rng(SEME_P + 701)
if ADD == "ortaggi_marci_lanciati":
    # quello che il pubblico tira: cavoli e rape marce, uova rotte, fango; ai piedi e qualcosa rimasto sulla tavola
    zpi = ZP; base = PALCO if PALCO else "suolo"
    n = int(rg_a.integers(7, 13))
    xs0, xs1 = (LATO_PAL[0] + 0.15, LATO_PAL[1] - 0.15) if PALCO else (-0.9, 0.9)
    ys0, ys1 = (LATO_PAL[2] + 0.15, -0.15) if PALCO else (-0.9, -0.15)
    for k in range(n):
        x = rg_a.uniform(xs0, xs1); y = rg_a.uniform(ys0, ys1); zz = (ZP if PALCO else zq(x, y))
        tipo = rg_a.choice(["cavolo", "rapa", "uovo", "uovo", "fango"], p=[0.25, 0.25, 0.15, 0.15, 0.2])
        if tipo == "cavolo":
            r_ = rg_a.uniform(0.07, 0.1); bms = [sfera((x, y, zz + r_ * 0.75), r_, (1, 1, 0.82), 2)]
            for j in range(6):                              # foglie esterne staccate e afflosciate
                a = j * math.pi / 3 + rg_a.uniform(-0.3, 0.3); L_ = r_ * rg_a.uniform(1.1, 1.5)
                pts = [np.array([x + math.cos(a) * r_ * 0.5 * (1 + s), y + math.sin(a) * r_ * 0.5 * (1 + s), zz + 0.006 + r_ * 0.5 * (1 - s) ** 2]) for s in np.linspace(0, 1, 6)]
                bms.append(asta(pts, L_ * 0.55, 0.004, L_ * 0.3, 0.003, su=(0, 0, 1)))
            oggetto(f"cavolo_{k + 1}", fondi(bms), TIN["cavolo"], vox=0.003,
                    extra=lambda P, N, c, s=k: mescola(mescola(c, smooth(0.2, 0.7, rumore(P, 20, 3, 710 + s)), TIN["cavolo_scuro"], 0.6), smooth(0.3, 0.7, rumore(P, 9, 3, 720 + s)), TIN["cavolo_marcio"], 0.75))
            unisci(f"cavolo_{k + 1}", base)
        elif tipo == "rapa":
            r_ = rg_a.uniform(0.04, 0.06); a = rg_a.uniform(0, math.pi)
            prof = [(0.0, -r_ * 1.4), (r_ * 0.3, -r_ * 1.1), (r_ * 0.85, -r_ * 0.5), (r_, 0.0), (r_ * 0.85, r_ * 0.45), (r_ * 0.35, r_ * 0.75), (0.0, r_ * 0.8)]
            bm = rivolta([(max(rr_, 0.003), zz_) for rr_, zz_ in prof], 18)
            muovi(bm, rot_z(a) @ rot_x(math.pi / 2), (x, y, zz + r_ * 0.9))
            oggetto(f"rapa_{k + 1}", bm, TIN["rapa"], vox=0.003,
                    extra=lambda P, N, c, s=k, y0_=y: mescola(mescola(c, smooth(0.0, 0.03, P[:, 2] - (zz + 0.06)), TIN["rapa_viola"], 0.7), smooth(0.4, 0.8, rumore(P, 25, 3, 730 + s)), TIN["fango"], 0.6))
            unisci(f"rapa_{k + 1}", base)
        elif tipo == "uovo":
            # guscio rotto in cocci e il tuorlo spiaccicato
            bms = []
            for j in range(int(rg_a.integers(3, 6))):
                a = rg_a.uniform(0, 2 * math.pi); d = rg_a.uniform(0.01, 0.05)
                bms.append(sfera((x + math.cos(a) * d, y + math.sin(a) * d, zz + 0.004), rg_a.uniform(0.008, 0.015), (1.4, 1.0, 0.3), 1))
            oggetto(f"gusci_{k + 1}", fondi(bms), TIN["uovo"], vox=0.0018); unisci(f"gusci_{k + 1}", base)
            oggetto(f"tuorlo_{k + 1}", sfera((x, y, zz + 0.001), rg_a.uniform(0.035, 0.06), (1.3, 0.9, 0.06), 2), TIN["tuorlo"], vox=0.002,
                    extra=lambda P, N, c, s=k, cx=x, cy=y: mescola(c, smooth(0.015, 0.035, np.hypot(P[:, 0] - cx, P[:, 1] - cy)), TIN["albume_secco"], 0.8))
            unisci(f"tuorlo_{k + 1}", base)
        else:
            bms = [sfera((x + rg_a.normal(0, 0.04), y + rg_a.normal(0, 0.04), zz + 0.002), rg_a.uniform(0.02, 0.07), (1.4, 1.0, 0.12), 2) for _ in range(4)]
            oggetto(f"fango_{k + 1}", fondi(bms), TIN["fango"], vox=0.003, extra=lambda P, N, c, s=k: c * (0.8 + 0.3 * smooth(-0.5, 0.5, rumore(P, 30, 2, 740 + s)))[:, None])
            unisci(f"fango_{k + 1}", base)
    # schizzi di fango e di tuorlo rimasti sulla tavola o sulle assi, in rilievo sottile (non pittura)
    if ZCOLLO is not None or TIPO.startswith("ceppi"):
        bersaglio = "tavola_sotto" if TIPO == "berlina_a_palo" else ("asse_sotto" if TIPO.startswith("ceppi") and not (MANCA and MANCA > 0.75) else None)
        if TIPO == "berlina_girevole_coperta": bersaglio = "lato_1_sotto"
        if bersaglio:
            zb = (ZCOLLO - 0.1) if TIPO != "ceppi_per_i_piedi" and not TIPO.startswith("ceppi") else ZP + HCE - 0.08
            yb = (-LP / 2 - 0.07 - 0.003) if (TIPO == "berlina_a_palo" and NP == 1) else (-0.0375 - 0.003 if TIPO.startswith("ceppi") else -0.035 - 0.003)
            if TIPO == "berlina_girevole_coperta": bersaglio = None
            if bersaglio:
                bms = []
                for _ in range(4):           # schizzo: macchia centrale con le goccioline attorno, sottile (1-2 mm), non una pallina
                    cx_, cz_ = rg_a.uniform(-0.3, 0.3), zb + rg_a.uniform(-0.03, 0.03); r0 = rg_a.uniform(0.015, 0.03)
                    bms.append(sfera((cx_, yb + 0.0015, cz_), r0, (1.3, 0.05, 1.0), 2))
                    for _ in range(5):
                        a_ = rg_a.uniform(0, 2 * math.pi); d_ = r0 * rg_a.uniform(1.4, 2.6)
                        bms.append(sfera((cx_ + math.cos(a_) * d_, yb + 0.0015, cz_ + math.sin(a_) * d_ * 0.8 - 0.004), r0 * rg_a.uniform(0.12, 0.3), (1, 0.08, 1.4), 1))
                oggetto("schizzi_tavola", fondi(bms), TIN["fango"], vox=0.0015, extra=lambda P, N, c: mescola(c * (0.85 + 0.2 * smooth(-0.5, 0.5, rumore(P, 50, 2, 751)))[:, None], smooth(0.55, 0.8, rumore(P, 30, 2, 750)), TIN["tuorlo"], 0.5))
                unisci("schizzi_tavola", bersaglio)
    difetto("addosso", f"{n} cose tirate dal pubblico: cavoli e rape marce, uova rotte coi gusci, fango; schizzi sulla tavola", "addosso della scheda delle variabili")
elif ADD == "cartello_del_reato":
    # tavoletta appesa a un chiodo, con la colpa scritta a lettere nere (pittura su immagine nitida)
    if TIPO == "berlina_a_palo":
        xx = 0.0 if NP == 1 else -WT / 2 - LP / 2 + 0.03; yy = -LP / 2; sost = "palo_1"
        zz = (ZCOLLO - HB - 0.04) if NP == 1 else ZCOLLO + 0.42       # col palo solo, sotto la tavola (davanti c'è la tavola)
    elif TIPO.startswith("ceppi") and post:
        xx = (-NP * 0.62 / 2 - 0.1 - LP * 0.82 / 2 + 0.035); yy = -LP * 0.82 / 2; zz = ZP + HCE + 0.3 if TIPO == "ceppi_per_i_piedi" else ZP + 1.35; sost = "ritto_1"
        if TIPO == "ceppi_e_palo_della_frusta": xx = -xx; yy = -LP * 0.82 * 1.12 / 2; sost = "ritto_2"; zz = ZP + 1.08
    elif TIPO == "collare_alla_colonna":
        xx, yy, zz, sost = 0.0, None, None, "fusto"
    else:
        xx, yy, zz, sost = 0.0, -0.13 * 0.62 / 0.62 * 0 - LP * 0.62, ZCOLLO + 0.5, "palo_girevole"
    if TIPO == "collare_alla_colonna":
        zz = min(Z0 + HCO + 0.75, COLI["zf"] + COLI["hf"] - 0.15); yy = -apotema_fusto(zz) + 0.004
    if (TIPO.startswith("ceppi") and not post) or yy is None:
        difetto("addosso", "il cartello non ha dove stare: della gogna resta la soglia", "addosso della scheda delle variabili")
    else:
        wc, hc = float(rg_a.uniform(0.3, 0.42)), float(rg_a.uniform(0.2, 0.28))
        ferro("chiodo_cartello", asta([(xx, yy + 0.02, zz), (xx, yy - 0.035, zz)], 0.012, 0.012, tondo=True, n_t=8)); unisci("chiodo_cartello", sost)
        zt = zz - 0.09; inc = math.radians(float(rg_a.uniform(-6, 6)))
        for s in (-1, 1):
            p_a = (xx, yy - 0.03, zz - 0.005); p_b = (xx + s * wc * 0.38, yy - 0.03, zt)
            oggetto(f"cordino_cartello_{'a' if s < 0 else 'b'}", tubo([np.array(p_a) + (np.array(p_b) - np.array(p_a)) * tt for tt in np.linspace(0, 1, 10)], 0.0035, 6), TIN["corda"], vox=0.0015)
            unisci(f"cordino_cartello_{'a' if s < 0 else 'b'}", "chiodo_cartello")
        y_c = yy - 0.032
        bm = scatola(xx - wc / 2, xx + wc / 2, y_c - 0.018, y_c, zt - hc, zt + 0.004)
        oggetto("cartello", bm, TIN["carta_bando"], vox=0.0025, locale=lambda P, N: P + N * (0.0008 * rumore(P, 30, 2, 760))[:, None])
        unisci("cartello", "cordino_cartello_*")
        # pittura: legno ingrigito e tre righe di lettere nere a pennello
        RES = 512; A, B = np.meshgrid(np.linspace(-wc / 2, wc / 2, RES), np.linspace(-hc, 0, int(RES * hc / wc)))
        Pp = np.c_[A.ravel(), B.ravel(), np.zeros(A.size)]
        img = np.repeat(np.asarray(legno.COL.get("base", TIN["legno_argentato"]))[None, :], len(Pp), 0)
        img = mescola(img, np.full(len(Pp), 0.6), TIN["legno_argentato"], 1.0) * (1 + 0.1 * G.rumore_v(np.c_[Pp[:, 0] * 2, Pp[:, 1] * 40, Pp[:, 2]], 3, 3, 761))[:, None]
        lettere = np.zeros(len(Pp), bool); rgl = np.random.default_rng(SEME_P + 762)
        for r_ in range(3):
            zl = -hc * (r_ + 0.75) / 3.4; x = -wc / 2 + 0.03
            while x < wc / 2 - 0.04:
                lw_ = rgl.uniform(0.012, 0.024)
                if rgl.random() < 0.15: x += 0.02; continue
                tipo_l = int(rgl.integers(0, 4)); m = (np.abs(Pp[:, 1] - zl) < hc * 0.1) & (Pp[:, 0] > x) & (Pp[:, 0] < x + lw_)
                asta_ = np.abs(Pp[:, 0] - (x + lw_ * 0.25)) < 0.0028
                if tipo_l == 0: lettere |= m & (asta_ | (np.abs(Pp[:, 0] - (x + lw_ * 0.8)) < 0.0028))
                elif tipo_l == 1: lettere |= m & (asta_ | (np.abs(Pp[:, 1] - zl - hc * 0.085) < 0.0026))
                elif tipo_l == 2: lettere |= m & (np.abs(np.hypot((Pp[:, 0] - x - lw_ / 2) / lw_ * 2, (Pp[:, 1] - zl) / (hc * 0.1)) - 0.85) < 0.18)
                else: lettere |= m & (asta_ | (np.abs(Pp[:, 1] - zl + hc * 0.085) < 0.0026) | (np.abs(Pp[:, 1] - zl) < 0.0024))
                x += lw_ + 0.006
        img = mescola(img, lettere.astype(float) * (0.75 + 0.25 * smooth(-0.3, 0.5, G.rumore_v(Pp, 80, 2, 763))), TIN["inchiostro"], 0.95)
        img = img.reshape(A.shape + (3,))[::-1]
        def uv_c(P, N): return (P[:, 0] - (xx - wc / 2)) / wc, (P[:, 2] - (zt - hc)) / hc
        # dipinto su immagine: uv per angolo di faccia, materiale con la sola immagine
        def _srgb(c): c = np.clip(c, 0, 1); return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)
        def _fai(img=img):
            o = next(o for o in legno.pezzi if o.name == "cartello"); me = o.data
            P = np.array([v.co[:] for v in me.vertices]); li = np.zeros(len(me.loops), int); me.loops.foreach_get("vertex_index", li)
            u, v = uv_c(P[li], None)
            uvl = me.uv_layers.new(name="pittura"); uvl.data.foreach_set("uv", np.c_[u, v].astype(np.float32).ravel())
            h, w = img.shape[:2]; im = bpy.data.images.new("pittura_cartello", w, h, alpha=False)
            im.pixels.foreach_set(np.concatenate([_srgb(img[::-1]), np.ones((h, w, 1))], 2).astype(np.float32).ravel()); im.pack()
            mt = bpy.data.materials.new("pittura_cartello"); mt.use_nodes = True
            bs = mt.node_tree.nodes["Principled BSDF"]; tx = mt.node_tree.nodes.new("ShaderNodeTexImage"); tx.image = im
            mt.node_tree.links.new(tx.outputs["Color"], bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = 0.85
            me.materials.clear(); me.materials.append(mt)
            for a in list(me.color_attributes): me.color_attributes.remove(a)
        dopo("montaggio", _fai)
        difetto("addosso", "tavoletta con la colpa scritta a lettere nere, appesa con lo spago a un chiodo", "addosso della scheda delle variabili")
elif ADD == "catene_e_ferri_appesi":
    DV = np.array([0, -1.0, 0])                     # verso del chiodo: fuori dalla faccia
    if TIPO == "berlina_a_palo" and NP == 1: xx, yy, zz, sost = LP / 2, 0.0, ZCOLLO + 0.35, "palo_1"; DV = np.array([1.0, 0, 0])     # sul fianco: davanti c'è la tavola
    elif TIPO == "berlina_a_palo": xx, yy, zz, sost = -WT / 2 - LP / 2 + 0.03, -LP / 2, ZCOLLO + 0.4, "palo_1"
    elif TIPO.startswith("ceppi") and post: xx, yy, zz, sost = (-NP * 0.62 / 2 - 0.1 - LP * 0.82 / 2 + 0.035), -LP * 0.82 / 2, ZP + HCE + 0.28, "ritto_1"
    elif TIPO == "berlina_girevole_coperta": xx, yy, zz, sost = LATO_PAL[0] + 0.1, LATO_PAL[2] + 0.1 - 0.065, ZP + 1.4, "ritto_tetto_1_1"
    else: xx, yy, zz, sost = None, None, None, None
    if TIPO == "collare_alla_colonna":
        zz = COLI["zd"] - 0.1; xx = 0.0; yy = -COLI["rd"] + 0.003; sost = "dado"     # sul dado, la faccia verso la piazza
    if xx is None:
        difetto("addosso", "i ferri non hanno dove stare: della gogna resta la soglia", "addosso della scheda delle variabili")
    else:
        b0 = np.array([xx, yy, zz]); lat_ = np.cross(DV, [0, 0, 1.0])
        ferro("chiodo_ferri", fondi([asta([b0 - DV * 0.02, b0 + DV * 0.06 + np.array([0, 0, 0.01])], 0.016, 0.016, tondo=True, n_t=8), sfera(tuple(b0 + DV * 0.06 + np.array([0, 0, 0.01])), 0.016, (1, 1, 1), 1)]))
        unisci("chiodo_ferri", sost)
        c0 = b0 + DV * 0.045 - np.array([0, 0, 0.012]); c1 = b0 + DV * 0.05 + lat_ * 0.03 - np.array([0, 0, 0.5])
        catena("catena_appesa", c0, c1, 8, r=0.03, filo=0.0065); unisci("catena_appesa", "chiodo_ferri")
        # ceppi da mano: due anelli col perno uniti da una barra, appesi alla catena
        cx, cy, cz = c1[0], c1[1], c1[2] - 0.039
        bms = [tubo([np.array([cx, cy, cz]) + lat_ * (s * 0.07 + 0.04 * math.cos(a)) + np.array([0, 0, 0.04 * math.sin(a)]) for a in np.linspace(0, 2 * math.pi, 20)], 0.007, 6) for s in (-1, 1)]
        bms.append(asta([np.array([cx, cy, cz + 0.035]) - lat_ * 0.035, np.array([cx, cy, cz + 0.035]) + lat_ * 0.035], 0.016, 0.01))
        ferro("ceppi_da_mano", fondi(bms)); unisci("ceppi_da_mano", "catena_appesa")
        RUGGINI.append((xx, yy, zz - 0.02, 0.05))
        difetto("addosso", "catena e ceppi da mano appesi a un chiodo, a riposo", "addosso della scheda delle variabili")

# ---------------------------------------------------------------- vicino
if VIC == "secchio_e_fango":
    x, y = (LATO_PAL[1] + 0.5 if PALCO else 1.15), -0.55
    if TIPO == "collare_alla_colonna": x = 1.3
    zz = zq(x, y); hb = 0.3; rb0, rb1 = 0.13, 0.15; nd = 16; bms = []
    for k in range(nd):                                   # doghe con le fughe, fondo, due cerchi di ferro, manico di corda
        a0 = 2 * math.pi * k / nd; a1 = 2 * math.pi * (k + 1) / nd - 0.02
        pts = [(rb0 * math.cos(a0), rb0 * math.sin(a0)), (rb0 * math.cos(a1), rb0 * math.sin(a1))]
        p = [np.array([x + r_ * math.cos(a), y + r_ * math.sin(a), zz + z_]) for (r_, z_) in ((rb0, 0.0), (rb1, hb)) for a in (a0, a1)]
        q = p + [np.array([x, y, 0]) + (v - np.array([x, y, 0])) * np.array([0.88, 0.88, 1]) for v in p]
        bm = bmesh.new(); vs = [bm.verts.new(tuple(v)) for v in (q[0], q[1], q[3], q[2], q[4], q[5], q[7], q[6])]
        for fc in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)): bm.faces.new([vs[i] for i in fc])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bms.append(bm)
    bms.append(rivolta([(0.001, zz + 0.02), (rb0 * 0.95, zz + 0.02), (rb0 * 0.95, zz + 0.04), (0.001, zz + 0.04)], 24) if False else muovi(rivolta([(0.001, 0.02), (rb0 * 0.92, 0.02), (rb0 * 0.92, 0.04), (0.001, 0.04)], 24), None, (x, y, zz)))
    legno_("secchio", fondi(bms), 2, vox=0.003, extra=legno_colore(801)); impronta("impronta_secchio", x, y, 0.17, 0.17, "secchio")
    for j, zf in enumerate((0.06, hb - 0.05)):
        r_ = rb0 + (rb1 - rb0) * zf / hb + 0.0015
        ferro(f"cerchio_secchio_{j + 1}", muovi(rivolta([(r_, zf - 0.012), (r_ + 0.004, zf - 0.012), (r_ + 0.004, zf + 0.012), (r_, zf + 0.012)], 32), None, (x, y, zz)), vox=0.002)
        unisci(f"cerchio_secchio_{j + 1}", "secchio")
    oggetto("fango_secchio", muovi(rivolta([(0.001, hb - 0.1), (rb1 * 0.84, hb - 0.1), (rb1 * 0.84, hb - 0.08), (0.001, hb - 0.07)], 24), None, (x, y, zz)), TIN["fango"], vox=0.003)
    unisci("fango_secchio", "secchio")
    bms = [sfera((x + rg_a.uniform(-0.4, 0.2), y + rg_a.uniform(-0.3, 0.2), zq(x, y) + 0.001), rg_a.uniform(0.05, 0.12), (1.5, 1.0, 0.05), 2) for _ in range(4)]
    oggetto("pozza_fango", fondi(bms), TIN["fango"], vox=0.003, extra=lambda P, N, c: c * (0.75 + 0.3 * smooth(-0.5, 0.5, rumore(P, 25, 2, 802)))[:, None]); unisci("pozza_fango", "suolo")
    estendi(x - 0.6, x + 0.6, y - 0.6, y + 0.6)
    difetto("vicino", "secchio di doghe col fango per il pubblico e una pozza di fango", "vicino della scheda delle variabili")
elif VIC == "panca_della_guardia":
    x, y = (LATO_PAL[0] - 0.75 if PALCO else -1.35), 0.15
    if TIPO == "collare_alla_colonna": x = -1.4
    lb = 1.2; zs = zq(x, y) + 0.44
    legno_("panca_guardia", scatola(x - 0.15, x + 0.15, y - lb / 2, y + lb / 2, zs - 0.06, zs), 1, vox=0.004, extra=legno_colore(820), locale=spacchi(820, 1))
    for j, sy in enumerate((-1, 1)):
        for k, sx in enumerate((-1, 1)):
            xa, ya = x + sx * 0.08, y + sy * (lb / 2 - 0.12); xb, yb = xa + sx * 0.05, ya + sy * 0.05
            nm = legno_(f"gamba_guardia_{j + 1}_{k + 1}", asta([(xb, yb, zq(xb, yb) - 0.02), (xa, ya, zs - 0.04)], 0.05, 0.05, tondo=True, n_t=10), 2, vox=0.0035, extra=legno_colore(822 + j * 2 + k))
            unisci(nm, "panca_guardia"); impronta(f"impronta_guardia_{j + 1}_{k + 1}", xb, yb, 0.05, 0.05, nm)
    estendi(x - 0.6, x + 0.6, y - lb / 2 - 0.4, y + lb / 2 + 0.4)
    difetto("vicino", "panca della guardia di fianco, con le gambe divaricate", "vicino della scheda delle variabili")

# ---------------------------------------------------------------- suolo
xm, xM, ym, yM = EXT
bm = griglia(np.arange(xm, xM + 1e-6, 0.025), np.arange(ym, yM + 1e-6, 0.025), quota)
for f in bm.faces: f.normal_flip()
def colore_suolo(P, N, c):
    X, Y = P[:, 0], P[:, 1]
    if POS != "sagrato":
        u, v = X / 0.105, Y / 0.105; iu = np.floor(u); iv = np.floor(v + 0.5 * (iu % 2)); fu = u - iu - 0.5; fv = v + 0.5 * (iu % 2) - iv - 0.5
        cell = np.sin(iu * 12.9898 + iv * 78.233) * 43758.5453 % 1
        dd = np.hypot(fu * (0.85 + 0.3 * cell), fv * (1.15 - 0.3 * cell)) / (0.42 + 0.05 * cell)
        c = mescola(c, np.ones(len(P)), TIN["ciottolo"], 0.85); c = mescola(c, cell, TIN["ciottolo_scuro"], 0.6)
        c = mescola(c, smooth(0.8, 1.0, dd), TIN["fango"], 0.85)
        if COND == "abbandonata": c = mescola(c, smooth(0.9, 1.05, dd) * smooth(0.3, 0.7, rumore(P, 9, 3, 851)), TIN["erba"], 0.55)   # fili d'erba nelle fughe
        return c
    c = mescola(np.repeat(TIN["erba"][None, :], len(P), 0), 0.25 + 0.2 * rumore(P, 0.6, 3, 852), TIN["erba_secca"], 0.8) * (1 + 0.08 * rumore(P, 7, 3, 853))[:, None]
    return mescola(c, smooth(1.4, 0.6, np.hypot(X, Y * 1.3)) * smooth(0.0, 0.6, rumore(P, 5, 3, 854) + 0.4), TIN["fango"], 0.7)        # calpestato attorno
pezzo("suolo", bm, 0.004, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["ciottolo"], foglio=0.01, extra=colore_suolo)
for nome, x0, x1, y0, y1 in IMPRONTE:
    bm = griglia(np.arange(x0, x1 + 1e-6, 0.0035), np.arange(y0, y1 + 1e-6, 0.0035), lambda X, Y: quota(X, Y) + 0.0008)
    for f in bm.faces: f.normal_flip()
    pezzo(nome, bm, 0.004, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["ciottolo"], foglio=0.004, extra=colore_suolo)
if SPA: difetto("legno", "quercia ingrigita, spacchi lungo la vena e dalle teste", R.dati["segni"]["spacchi_legno"]["motivo"])
if LUC and TIPO != "collare_alla_colonna": difetto("fori", "fori lucidati e allargati a imbuto dall'uso", R.dati["segni"]["fori_lucidati"]["motivo"])
if RUG: difetto("ferri", "ferri arrugginiti con le colature rosse sotto", R.dati["segni"]["ferri_arrugginiti"]["motivo"])
if LIC: difetto("superficie", "licheni verdi e gialli sulle parti basse e sulle facce in alto", R.dati["segni"]["licheni_e_muschio"]["motivo"])
difetto("posto", {"piazza_del_mercato": "in piazza, sull'acciottolato", "contro_il_muro_del_palazzo": "contro il muro del palazzo, sull'acciottolato", "sagrato": "sul sagrato, erba rasa e terra calpestata"}[POS], "posto della scheda delle variabili")
