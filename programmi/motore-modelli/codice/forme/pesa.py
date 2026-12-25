# Forma della PESA pubblica del mercato: bilancia grande appesa, stadera appesa, pietra delle misure, banco del pesatore,
# misure murate. Struttura minima: un sostegno (o la pietra, il banco, il muro) e lo strumento che misura. Il resto dalla
# scheda delle variabili (ricerca-reale/schede-variabili/pesa.json, mappata in regole/pesa.json): sostegno, piatti, pesi,
# carico, posto, vicino, metallo del giogo e stato. Il davanti guarda verso -Y (la piazza).
# Sacchi, ceste e botti NON si rifanno qui: vengono dai loro generatori (catena.py, come fa abitante.py) e si posano.
# Casi reali (riferimenti-reali/pesa/, scansioni rese in foto):
# - serie di pesi a bicchiere di Norimberga (museo della farmacia di Cracovia, CC0): bicchieri a tronco di cono annidati,
#   il più grande fa da custodia col coperchio a cerniera, il fermo a molla e il manico ad arco; fasce di perline e di
#   punzonature sui fianchi; bronzo scurito con l'oro vivo dove si tocca (orli, manico, fermo).
import bpy, bmesh, math, json, os, sys, subprocess, hashlib, shutil
import numpy as np
from mathutils import Vector
from scipy.spatial import cKDTree
from legno import *
import legno
from regole import CARTELLA_REGOLE
import g1_forme as G
rumore = G.rumore_v                                    # rumore a valori: niente righe regolari sulle superfici grandi
from g1_forme import rot_z, rot_x, muovi, scatola, prisma_xz, asta, tubo, griglia, sfera, fondi, rivolta, sottrai, h01

def _matd(nome): return json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", nome + ".json"), encoding="utf-8"))
def _mat(nome): return {k: lin(v) for k, v in _matd(nome)["colori"].items()}
FER = _mat("metallo-ferro_battuto"); TIN = _mat("tinte-contenuti_e_segni"); BRO = _mat("stoviglia-ottone_bronzo")

TIPO = R.scheda("pesa") or "bilancia_grande_appesa"; SOS = R.scheda("sostegno_pesa") or "cavalletto_a_treppiede"
PIA = R.scheda("piatti_pesa") or "tavole_a_catene"; PES = R.scheda("pesi_pesa") or "pesi_a_campana"
CAR = R.scheda("carico_pesa") or "niente"; POS = R.scheda("posto_pesa") or "piazza_del_mercato"; VIC = R.scheda("vicino_pesa") or "niente"
MET = R.scheda("metallo_pesa") or R.dati["schede"]["pronti"]["metallo_pesa"][0].split(".")[1]; COND = R.scheda("condizione_pesa") or "vecchia_e_consumata"
_var = R.registro.get("variabili", {})
def non_si_applica(g, perche):
    # il valore scelto resta in «scelto»: la prova di copertura non lo conta fra quelli costruiti
    if g in _var: _var[g].update(scelto=_var[g].get("valore"), valore="non_si_applica", stato=f"non si applica: {perche}")
RR = R.caso("pesa")
APPESA = TIPO in ("bilancia_grande_appesa", "stadera_appesa")

# ---------------------------------------------------------------- coerenze
if not APPESA:
    non_si_applica("sostegno_pesa", {"pietra_delle_misure": "la pietra sta sui suoi piedritti", "banco_del_pesatore": "la bilancia piccola sta sul banco",
                                     "misure_murate": "le misure sono murate nella parete"}[TIPO])
if TIPO in ("pietra_delle_misure", "misure_murate"):
    non_si_applica("piatti_pesa", "qui non c'è bilancia"); non_si_applica("pesi_pesa", "si misura a volume o a lunghezza, non a peso")
    non_si_applica("metallo_pesa", "niente giogo")
if TIPO == "misure_murate" and POS != "contro_il_muro_del_palazzo":
    non_si_applica("posto_pesa", "le misure stanno murate nella parete del palazzo"); POS = "contro_il_muro_del_palazzo"
if APPESA and POS == "sotto_la_loggia":   # nelle logge delle pese pubbliche lo strumento pende dalla trave del tetto, non da un sostegno suo
    non_si_applica("sostegno_pesa", "sotto la loggia lo strumento pende da una catena del tetto"); SOS = "trave_della_loggia"
MEZZO = []                     # x della catena della loggia da cui pende lo strumento
if TIPO == "stadera_appesa":   # coerenza «giogo e pesi» della scheda: la stadera non ha la serie, ha il romano; la forma del romano viene dai pesi
    pass
KC = {"tenuta_bene": 0.15, "vecchia_e_consumata": 1.0}[COND]

# ---------------------------------------------------------------- misure, legno, segni
LG = R.misura("lunghezza_giogo"); DP = R.misura("diametro_piatto"); HA = R.misura("altezza_appensione"); LS = R.misura("lunghezza_stadera")
LPM = R.misura("lato_pietra_misure"); HB = R.misura("altezza_banco"); HPT = R.misura("altezza_piatti_da_terra"); HLG = R.misura("altezza_tettoia_loggia")
legno.imposta(legno.SEME, R.cursori, _matd("legno-" + R.dati["schede"]["legno_pesa"]))
def seg(n):
    v = R.segno(n); return None if v is None else v * KC
SPA = seg("legno_spaccato"); RUG = seg("ferri_arrugginiti"); PAT = seg("patina_bronzo"); LUC = R.segno("conche_lucidate"); AMM = seg("piatti_ammaccati"); LIC = seg("licheni_e_muschio")
if COND == "tenuta_bene": LIC = None; SPA = (SPA or 0) * 0.5 or None
PIETRA = ["pietra-calcare-arenaria", "pietra-arenaria-bruna", "pietra-calcare-chiaro", "pietra-granito"][int(RR.integers(0, 4))]
_pd = _matd(PIETRA); PIE = [lin(t) for t in _pd["tinte"]]; MALTA = lin(_pd.get("malta", (0.62, 0.58, 0.51)))
G.imposta(SEME_P, PIE, MALTA)
difetto("pesa", f"{TIPO.replace('_', ' ')}" + (f" su {SOS.replace('_', ' ')}" if APPESA else "") + f", {COND.replace('_', ' ')}", "tipo e misure dalla scheda delle variabili")

def legno_(nome, bm, asse, extra=None, vox=0.004, posa=None, smusso=0.003, spig=0.0025, locale=None):
    pezzo(nome, bm, vox, asse, smusso=smusso, spigoli=spig, extra=extra, posa=posa, locale=locale); return nome
RUGGINI = []                                   # (x, y, z, larghezza): sotto ogni ferro la pioggia porta la ruggine
def colature(P):
    if not RUG or not RUGGINI: return np.zeros(len(P))
    out = np.zeros(len(P)); L = 0.25 + 0.6 * RUG
    for (x, y, z, w) in RUGGINI:
        dz = z - P[:, 2]; giu = (dz > 0) & (dz < L) & (np.abs(P[:, 1] - y) < 0.05)
        larg = w * (1 - dz / L).clip(0.2, 1)
        fil = 0.6 + 0.4 * smooth(-0.3, 0.5, rumore(np.c_[P[:, 0], P[:, 1] * 0, P[:, 2] * 0.12], 40, 2, int(abs(x) * 1000) % 997))
        out = np.maximum(out, giu * (1 - smooth(larg * 0.5, larg, np.abs(P[:, 0] - x))) * fil * np.clip(1 - dz / L, 0, 1) ** 0.6)
    return out * min(1.0, RUG)
def ferro(nome, bm, vox=0.002, extra=None, locale=None, posa=None, sotto=None):
    def _t(P, N, c):
        c = mescola(c, smooth(0.1, 0.8, rumore(P, 25, 3, 5)), FER["ruggine"], 0.2 + 0.55 * min(1, RUG or 0.05))
        return extra(P, N, c) if extra else c
    pezzo(nome, bm, vox, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=FER["base"], extra=_t, locale=locale, posa=posa)
    if sotto: unisci(nome, *sotto)
    return nome
def bronzo(nome, bm, vox=0.002, extra=None, locale=None, sotto=None, toccato=None):
    """Bronzo come la serie di Norimberga: scurito e olivastro, verde nei solchi (dove la normale guarda in giù o il rumore
    scava), oro vivo sugli orli e dove la mano lo tocca (toccato(P) 0-1)."""
    def _t(P, N, c):
        p = PAT or 0.05
        cc = mescola(c, np.ones(len(P)), TIN["bronzo_scurito"], 0.25 + 0.6 * min(1, p))
        cc = mescola(cc, smooth(0.3, 0.9, rumore(P, 40, 3, 31)) * smooth(0.2, -0.6, N[:, 2]), BRO["patina"], 0.55 * min(1, p))
        if toccato is not None: cc = mescola(cc, toccato(P, N), TIN["bronzo_toccato"], 0.85)
        cc = cc * (1 + 0.1 * rumore(P, 90, 2, 33))[:, None]
        return extra(P, N, cc) if extra else cc
    pezzo(nome, bm, vox, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=BRO["base"], extra=_t, locale=locale)
    if sotto: unisci(nome, *sotto)
    return nome
def metallo(nome, bm, vox=0.002, sotto=None, toccato=None, locale=None):
    """Il metallo del giogo dalla scheda: ferro battuto o bronzo."""
    if MET == "bronzo" and TIPO not in ("pietra_delle_misure", "misure_murate"): return bronzo(nome, bm, vox, sotto=sotto, toccato=toccato, locale=locale)
    return ferro(nome, bm, vox, sotto=sotto, locale=locale)
def oggetto(nome, bm, colore, vox=0.004, extra=None, foglio=None, locale=None, smusso=0.0, posa=None, sotto=None):
    pezzo(nome, bm, vox, 2, smusso=smusso, spigoli=0.0, materia="oggetto", colore=colore, extra=extra, foglio=foglio, locale=locale, posa=posa)
    if sotto: unisci(nome, *sotto)
    return nome

# ---------------------------------------------------------------- suolo
def quota(X, Y):
    X = np.asarray(X, float); Y = np.asarray(Y, float)
    z = 0.005 * np.sin(X * 1.2 + 0.4) * np.cos(Y * 1.6 + 1.0)
    if POS == "sotto_la_loggia" and LOGGIA_EXT[0] is not None:            # lastrico sotto la loggia: lastre quasi piane
        x0, x1, y0, y1 = LOGGIA_EXT
        dentro = (X > x0) & (X < x1) & (Y > y0) & (Y < y1)
        u, v = (X - x0) / 0.42, (Y - y0) / 0.34; iu = np.floor(u); iv = np.floor(v + 0.5 * (iu % 2))
        fu = u - iu; fv = v + 0.5 * (iu % 2) - iv
        cell = np.sin(iu * 12.9898 + iv * 78.233) * 43758.5453 % 1
        bordo = np.minimum.reduce([fu, 1 - fu, fv, 1 - fv]) * 0.38
        lastra = 0.009 + 0.003 * cell - 0.005 * (1 - smooth(0.0, 0.012, bordo))     # alla quota media dei ciottoli: le cose posate prima restano a filo
        zc = z
        u2, v2 = X / 0.105, Y / 0.105; ju = np.floor(u2); jv = np.floor(v2 + 0.5 * (ju % 2)); gu = u2 - ju - 0.5; gv = v2 + 0.5 * (ju % 2) - jv - 0.5
        c2 = np.sin(ju * 12.9898 + jv * 78.233) * 43758.5453 % 1
        dd = np.hypot(gu * (0.85 + 0.3 * c2), gv * (1.15 - 0.3 * c2)) / (0.42 + 0.05 * c2)
        ciot = z + (0.008 + 0.006 * c2) * np.sqrt(np.clip(1 - dd ** 2, 0, 1)) - 0.004 * (dd >= 1)
        return np.where(dentro, zc + lastra, ciot)
    u, v = X / 0.105, Y / 0.105; iu = np.floor(u); iv = np.floor(v + 0.5 * (iu % 2)); fu = u - iu - 0.5; fv = v + 0.5 * (iu % 2) - iv - 0.5
    cell = np.sin(iu * 12.9898 + iv * 78.233) * 43758.5453 % 1
    dd = np.hypot(fu * (0.85 + 0.3 * cell), fv * (1.15 - 0.3 * cell)) / (0.42 + 0.05 * cell)
    return z + (0.008 + 0.006 * cell) * np.sqrt(np.clip(1 - dd ** 2, 0, 1)) - 0.004 * (dd >= 1)
LOGGIA_EXT = [None, None, None, None]
def zq(x, y): return float(np.ravel(quota(x, y))[0])
IMPRONTE = []
def impronta(nome, cx, cy, rx, ry, *parti):
    IMPRONTE.append((nome, cx - rx, cx + rx, cy - ry, cy + ry)); unisci(nome, "suolo")
    for p in parti: unisci(p, nome)
    return nome
Z0 = zq(0, 0)
EXT = [-2.0, 2.0, -2.0, 1.8]
def estendi(x0, x1, y0, y1): EXT[0] = min(EXT[0], x0); EXT[1] = max(EXT[1], x1); EXT[2] = min(EXT[2], y0); EXT[3] = max(EXT[3], y1)
INS = [1e9, -1e9, 1e9, -1e9]                      # ingombro dello strumento (per la loggia e il muro)
def ingombro(x0, x1, y0, y1):
    INS[0] = min(INS[0], x0); INS[1] = max(INS[1], x1); INS[2] = min(INS[2], y0); INS[3] = max(INS[3], y1); estendi(x0 - 0.5, x1 + 0.5, y0 - 0.5, y1 + 0.5)

# ---------------------------------------------------------------- licheni a rosette (niente chiazze)
def rosette(P, N, seme, densita, scala=1.0):
    rg = np.random.default_rng(seme); n = int(700 * densita)
    lo = P.min(0) - 0.05; hi = P.max(0) + 0.05
    nuclei = rg.uniform(lo, hi, (max(3, n // 12), 3))
    C = nuclei[rg.integers(0, len(nuclei), max(1, n))] + rg.normal(0, 0.1, (max(1, n), 3)); Rr = (rg.gamma(2.0, 0.009, max(1, n)) * scala).clip(0.006, 0.05)
    d, i = cKDTree(C).query(P, k=1)
    lobi = 1 + 0.28 * rumore(P, 70, 2, seme + 1) + 0.12 * rumore(P, 180, 1, seme + 2)
    q = d / (Rr[i] * lobi)
    m = (1 - smooth(0.9, 1.0, q)) * smooth(-0.2, 0.5, N[:, 2] + 0.4 * smooth(Z0 + 0.6, Z0, P[:, 2]) + 0.15 * rumore(P, 3, 2, seme + 3))
    centro_rotto = smooth(0.45, 0.0, q) * smooth(0.1, 0.5, rumore(P, 120, 2, seme + 4))
    return m * (1 - 0.5 * centro_rotto), (h01(i, 5) > 0.7)

# ---------------------------------------------------------------- legno all'aperto e pietra
def legno_colore(seme, piede=None):
    zp = Z0 if piede is None else piede
    def f(P, N, c):
        g = 0.1 + 0.55 * min(1.0, KC)
        cc = mescola(c, np.full(len(P), 1.0), TIN["legno_argentato"], g)
        cc = mescola(cc, smooth(0.5, 0.9, rumore(P * [1, 1, 0.15], 9, 3, seme)), TIN["trave_scura"], 0.3 * min(1, KC))
        cc = cc * (1 + 0.07 * rumore(P, 30, 2, seme + 1))[:, None]
        cc = mescola(cc, smooth(zp + 0.5, zp + 0.05, P[:, 2]), TIN["legno_bagnato"], 0.55 * min(1, KC))
        if LIC:
            m, gi = rosette(P, N, seme + 2, min(1.2, LIC) * 0.5, 0.8)
            m = m * smooth(zp + 1.0, zp + 0.2, P[:, 2]) ** 0.5
            cc = mescola(cc, m * (~gi), TIN["lichene_verde"], 0.55); cc = mescola(cc, m * gi, TIN["lichene_giallo"], 0.45)
        return mescola(cc, colature(P), TIN["colatura_ruggine"], 0.75)
    return f
def spacchi(seme, asse=2, forza=1.0):
    def f(P, N):
        if not SPA: return P
        rg = np.random.default_rng(seme); out = np.zeros(len(P))
        lun = [0, 1, 2]; lun.remove(asse); a, b = lun
        for _ in range(int((3 + 6 * SPA) * forza)):
            c_a = rg.uniform(P[:, a].min(), P[:, a].max()); c_b = rg.uniform(P[:, b].min(), P[:, b].max())
            z0, z1 = sorted(rg.uniform(P[:, asse].min(), P[:, asse].max(), 2))
            if rg.random() < 0.4: z0 = P[:, asse].min() - 0.01
            w = 0.0025 * min(1.5, SPA) + 0.002
            d = np.minimum(np.abs(P[:, a] - c_a - 0.003 * np.sin(P[:, asse] * 19)), np.abs(P[:, b] - c_b - 0.003 * np.sin(P[:, asse] * 16)))
            dentro = smooth(0.0, 0.07, P[:, asse] - z0) * smooth(0.0, 0.07, z1 - P[:, asse])
            out = np.maximum(out, (1 - smooth(w * 0.35, w, d)) * dentro)
        return P - N * (0.012 * out)[:, None]
    return f
def pietra_colore(base, seme, lisce=None):
    """Pietra all'aperto: grana, vene, sporco al piede, licheni a rosette, ruggine sotto i ferri; lisce(P,N) 0-1 = parti lisciate dall'uso."""
    def f(P, N, c):
        cc = mescola(c, smooth(0.3, 0.9, rumore(P, 6, 3, seme)), base * 0.82, 0.6) * (1 + 0.08 * rumore(P, 45, 2, seme + 1))[:, None]
        cc = mescola(cc, smooth(0.6, 0.95, rumore(P * [1, 1, 3], 3, 3, seme + 2)), base * 0.7, 0.35)
        cc = mescola(cc, smooth(Z0 + 0.35, Z0, P[:, 2] + 0.05 * rumore(P, 7, 3, seme + 3)), TIN["sporco_al_piede"], 0.5)
        if lisce is not None: cc = mescola(cc, lisce(P, N), base * 1.18, 0.75)
        if LIC:
            m, gi = rosette(P, N, seme + 4, min(1.2, LIC) * 0.7)
            if lisce is not None: m = m * (1 - lisce(P, N))
            cc = mescola(cc, m * (~gi), TIN["lichene_grigio"], 0.6); cc = mescola(cc, m * gi, TIN["lichene_giallo"], 0.55)
        return mescola(cc, colature(P), TIN["colatura_ruggine"], 0.7)
    return f
def pietra_loc(seme, forza=1.0):
    def f(P, N):
        return P + N * (0.004 * forza * rumore(P, 14, 3, seme) + 0.0015 * rumore(P, 60, 2, seme + 1))[:, None]
    return f

# ---------------------------------------------------------------- catene, ganci, anelli
def catena(nome, p0, p1, n=None, r=0.026, filo=0.0045, abbassa=0.0, sotto=None):
    """Catena di maglie ovali alternate fra due punti (maglie da ~4 cm se n non è dato)."""
    p0 = np.asarray(p0, float); p1 = np.asarray(p1, float); bms = []
    if n is None: n = max(2, int(round(np.linalg.norm(p1 - p0) / (r * 1.55))))
    for k in range(n):
        t0 = k / n; t1 = (k + 1) / n
        a = p0 + (p1 - p0) * t0 - np.array([0, 0, abbassa * 4 * t0 * (1 - t0)]); b = p0 + (p1 - p0) * t1 - np.array([0, 0, abbassa * 4 * t1 * (1 - t1)])
        d = b - a; L = np.linalg.norm(d); d /= L; c = (a + b) / 2
        e = np.cross(d, [0, 0, 1.0]) if abs(d[2]) < 0.95 else np.cross(d, [1.0, 0, 0]); e /= np.linalg.norm(e)
        if k % 2: e = np.cross(d, e)
        th = np.linspace(0, 2 * math.pi, 18)
        bms.append(tubo([c + d * (L * 0.64) * math.cos(t) + e * (r * 0.5) * math.sin(t) for t in th], filo, 6))
    ferro(nome, fondi(bms), vox=0.0015, sotto=sotto)
    RUGGINI.append((float(p1[0]), float(p1[1]), float(p1[2]), 0.02)); return nome
def anello(nome, c, r, filo, normale=(0, 1, 0), sotto=None, fn=ferro):
    c = np.asarray(c, float); nn = np.asarray(normale, float); nn /= np.linalg.norm(nn)
    a = np.cross(nn, [0, 0, 1.0]) if abs(nn[2]) < 0.9 else np.cross(nn, [1.0, 0, 0]); a /= np.linalg.norm(a); b = np.cross(nn, a)
    pts = [c + r * (math.cos(t) * a + math.sin(t) * b) for t in np.linspace(0, 2 * math.pi, 28)]
    return fn(nome, tubo(pts, filo, 7), vox=0.0015, sotto=sotto)
def gancio_s(nome, top, h=0.09, r=0.022, filo=0.006, sotto=None, fn=ferro, piano="xz"):
    """Gancio a S: occhio in alto attorno a «top», ricciolo in basso aperto; torna il punto basso dove si aggancia."""
    top = np.asarray(top, float); pts = []
    for t in np.linspace(-0.3, math.pi * 1.25, 14): pts.append(top + np.array([r * math.sin(t), 0, -r + r * math.cos(t)]))
    mid0 = pts[-1]
    for t in np.linspace(0, 1, 5)[1:]: pts.append(mid0 + np.array([0.004 * t, 0, -(h - 3.4 * r) * t]))
    b0 = pts[-1]
    for t in np.linspace(math.pi * 0.25, -math.pi * 1.3, 14)[1:]: pts.append(b0 + np.array([r * math.sin(t) - r * math.sin(math.pi * 0.25), 0, -r + r * math.cos(t) - (math.cos(math.pi * 0.25) - 1) * r]))
    pts = np.array(pts)
    if piano == "yz": pts = top + (pts - top)[:, [1, 0, 2]]
    fn(nome, tubo(pts, filo, 7), vox=0.0015, sotto=sotto)
    return pts[:, 2].min() + r * 0.15 + filo, pts[np.argmin(pts[:, 2])]

# ---------------------------------------------------------------- pezzi dagli altri generatori (catena.py)
QUI = os.path.dirname(os.path.abspath(legno.__file__)); import tempfile; CACHE = os.environ.get("PESA_CACHE") or os.path.join(tempfile.gettempdir(), "pesa_cache")   # /tmp nel container, la cartella temporanea di Windows sul PC
LANCI = {}
import re
# le scene dei generatori portano cose accanto al pezzo (secondo sacco, staio e mucchio del granaio, frutta caduta, secchio
# della botte, muro, pavimento): qui serve il pezzo solo
ALTRI_DELLA_SCENA = re.compile(r"^(sacco_\d|impronta|muro|pavimento|telo_a_terra|terreno|suolo|caduto|secchio)|staio|mucchio")
def lancia(chiave, ric):
    """Lancia subito il generatore del pezzo (in parallelo alla costruzione); in cache per ricetta: lo stesso sacco non si rifà."""
    ric = dict(ric); h = hashlib.md5(json.dumps(ric, sort_keys=True).encode()).hexdigest()[:10]
    cart = os.path.join(CACHE, f"{ric['pezzo']}-{h}"); glb = os.path.join(cart, ric["pezzo"] + ".glb")
    if os.path.exists(glb): LANCI[chiave] = (ric, cart, None); return
    os.makedirs(CACHE, exist_ok=True)
    pr = subprocess.Popen([sys.executable, os.path.join(QUI, "catena.py"), json.dumps(ric), cart + ".tmp"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    LANCI[chiave] = (ric, cart, pr)
def prendi(chiave, tri_max=40000):
    """Aspetta il pezzo, lo importa senza gli appoggi della sua scena (pavimento, terreno), sfoltito; torna gli oggetti, base al centro in (0,0,0)."""
    ric, cart, pr = LANCI[chiave]; glb = os.path.join(cart, ric["pezzo"] + ".glb")
    if pr is not None:
        so, se = pr.communicate()
        tmp = cart + ".tmp"
        if pr.returncode or not os.path.exists(os.path.join(tmp, ric["pezzo"] + ".glb")):
            R.registro.setdefault("avvisi", []).append(f"{ric['pezzo']} non costruito: " + (se or so)[-200:]); return []
        if os.path.exists(cart): shutil.rmtree(cart, ignore_errors=True)
        os.replace(tmp, cart)
        LANCI[chiave] = (ric, cart, None)
    prima = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=glb)
    nuovi = [o for o in bpy.data.objects if o not in prima and o.type == "MESH"]
    for o in [o for o in bpy.data.objects if o not in prima and o.type != "MESH"]:
        for ch in o.children: mw = ch.matrix_world.copy(); ch.parent = None; ch.matrix_world = mw
        bpy.data.objects.remove(o)
    for o in list(nuovi):
        Pq = np.array([(o.matrix_world @ v.co)[:] for v in o.data.vertices]); ext = np.ptp(Pq, 0)
        if (ext[2] <= 0.013 and max(ext[0], ext[1]) > 0.6) or ALTRI_DELLA_SCENA.search(o.name.split(".")[0]):
            nuovi.remove(o); bpy.data.objects.remove(o)
    for o in nuovi:
        mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
        for x in bpy.context.selected_objects: x.select_set(False)
        bpy.context.view_layer.objects.active = o; o.select_set(True)
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        n_t = sum(len(p.vertices) - 2 for p in o.data.polygons)
        if n_t > tri_max:
            d = o.modifiers.new("sfoltisci", "DECIMATE"); d.ratio = tri_max / n_t; bpy.ops.object.modifier_apply(modifier="sfoltisci")
    if not nuovi: return []
    P = np.concatenate([np.array([v.co[:] for v in o.data.vertices]) for o in nuovi]); lo, hi = P.min(0), P.max(0)
    for o in nuovi:
        o.data.transform(__import__("mathutils").Matrix.Translation((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2])))
        o.name = f"{chiave}_{o.name.split('.')[0]}"
        o["dal_generatore"] = ric["pezzo"]
    return nuovi
def ingombro_lib(objs):
    P = np.concatenate([np.array([v.co[:] for v in o.data.vertices]) for o in objs]); return P.min(0), P.max(0)
def posa_lib(objs, x, y, z, rot=0.0, larg_max=None, alto_max=None):
    """Posa i pezzi importati con la base al punto (x, y, z), girati di rot; rimpiccioliti se più larghi di larg_max."""
    if not objs: return 1.0, np.zeros(3)
    lo, hi = ingombro_lib(objs); s = 1.0
    if larg_max: s = min(s, larg_max / max(hi[0] - lo[0], hi[1] - lo[1]))
    if alto_max: s = min(s, alto_max / (hi[2] - lo[2]))
    for o in objs:
        o.scale = (s, s, s); o.rotation_euler = (0, 0, rot); o.location = (x, y, z)
    return s, (hi - lo) * s

# ---------------------------------------------------------------- ricette dei pezzi presi altrove (partono subito)
CONT_SACCO = ["grano", "farina", "legumi", "sale"][int(RR.integers(0, 4))]
if CAR == "sacco_sul_piatto":
    lancia("carico", {"pezzo": "sacco", "seme": int(SEME_P % 3) + 1, "scelte": {"forma": "sacchetto_legato" if TIPO == "banco_del_pesatore" else "sacco_pieno_in_piedi", "contenuto": CONT_SACCO, "chiusura": "legato_in_cima", "posizione": "mulino_o_granaio"}})
elif CAR == "cesta_di_merce":
    lancia("carico", {"pezzo": "cesta", "seme": int(SEME_P % 3) + 1, "scelte": {"forma": "cesta_grande_da_raccolta" if TIPO != "banco_del_pesatore" else "cesto_basso_a_vassoio", "contenuto": "frutta_o_verdura", "manico": "due_prese", "posizione": "al_mercato"}})
elif CAR == "balla_di_lana":
    lancia("carico", {"pezzo": "sacco", "seme": int(SEME_P % 3) + 1, "scelte": {"forma": "sacco_coricato", "contenuto": "lana", "chiusura": "cucito", "tela": "canapa", "posizione": "contro_il_muro"}})   # «sul_carro» portava il carretto intero, rimpicciolito sul piatto
if PIA == "ceste_appese" and TIPO in ("bilancia_grande_appesa", "stadera_appesa"):
    for k in range(2 if TIPO == "bilancia_grande_appesa" else 1):
        lancia(f"cesta_piatto_{k + 1}", {"pezzo": "cesta", "seme": 11, "scelte": {"forma": "cesto_basso_a_vassoio", "contenuto": "vuota", "manico": "nessuno", "fondo": "intrecciato", "posizione": "appesa"}})
NSAC = 0
if VIC == "sacchi_in_attesa":
    NSAC = int(RR.integers(2, 5))
    for k in range(NSAC):
        lancia(f"sacco_attesa_{k + 1}", {"pezzo": "sacco", "seme": int((SEME_P + k) % 4) + 1, "scelte": {"forma": "sacco_pieno_in_piedi" if k < 3 else "sacco_coricato", "contenuto": CONT_SACCO, "chiusura": ["legato_in_cima", "ripiegato", "cucito"][k % 3], "posizione": "impilati"}})
elif VIC == "botte_e_misure_del_vino":
    lancia("botte_vino", {"pezzo": "botte", "seme": int(SEME_P % 3) + 1, "scelte": {"forma": "botte_a_pancia", "funzione": "vino", "posa": "coricata_su_cavalletti", "aperture": "rubinetto_sulla_testa", "vicini": "cavalletti", "posizione": "bottega_o_taverna"}})

# ================================================================ PESI (serie a bicchiere, a campana, pietre tarate)
def peso_campana(nome, x, y, z, m, sotto, fn=ferro):
    """Peso a campana di ferro: base piana, fianchi incavati, cupola, occhio e anello in cima. m = massa relativa (1 = il più grande)."""
    rb = 0.065 * m ** (1 / 3); h = 1.15 * rb
    prof = [(0.001, 0.0), (rb, 0.0), (rb, 0.07 * h), (rb * 0.93, 0.13 * h), (rb * 0.74, 0.36 * h), (rb * 0.63, 0.58 * h), (rb * 0.6, 0.72 * h),
            (rb * 0.5, 0.86 * h), (rb * 0.28, 0.97 * h), (0.001, h)]
    corpo = muovi(rivolta(prof, 40), None, (x, y, z))
    occhio = tubo([(x + rb * 0.16 * math.cos(t), y, z + h + rb * 0.16 + rb * 0.16 * math.sin(t)) for t in np.linspace(-0.4, math.pi + 0.4, 12)], rb * 0.06, 6)
    loc = lambda P, N: P - N * (0.0012 * smooth(0.55, 0.9, rumore(P, 70, 2, int(m * 97)))  + 0.002 * (KC > 0.5) * smooth(0.7, 0.95, rumore(P, 25, 2, 3)))[:, None]
    fn(nome, fondi([corpo, occhio]), vox=0.0015, locale=loc, sotto=sotto)
    ang = float(RR.uniform(0, math.pi))
    anello(nome + "_anello", (x + rb * 0.0, y, z + h + rb * 0.36), rb * 0.26, rb * 0.045, normale=(math.cos(ang), math.sin(ang), 0.25), sotto=[nome], fn=fn)
    return h
def peso_pietra(nome, x, y, z, m, sotto, rot=0.0):
    """Pietra tarata: blocco squadrato smussato col bollo inciso sopra e l'anello di ferro piombato in una staffa."""
    a = 0.12 * m ** (1 / 3); h = a * 0.72
    bm = muovi(scatola(-a / 2, a / 2, -a * 0.42, a * 0.42, 0, h), rot_z(rot), (x, y, z))
    def bollo(P, N):
        Q = (P - np.array([x, y, z + h])) @ rot_z(rot)
        r = np.hypot(Q[:, 0] + a * 0.2, Q[:, 1]); su = N[:, 2] > 0.7
        croce = (np.minimum(np.abs(Q[:, 0] + a * 0.2), np.abs(Q[:, 1])) < a * 0.025) & (r < a * 0.13)
        cerchio = np.abs(r - a * 0.16) < a * 0.018
        return P - N * (0.0025 * su * (croce | cerchio))[:, None] + N * (0.003 * rumore(P, 30, 3, int(m * 31)))[:, None]
    oggetto(nome, bm, PIE[int(m * 7) % len(PIE)], vox=0.0025, smusso=0.012, extra=pietra_colore(PIE[0], 900 + int(m * 50)), locale=bollo, sotto=sotto)
    cx, cy = np.array([x, y]) + rot_z(rot)[:2, :2] @ np.array([a * 0.18, 0])
    ferro(nome + "_staffa", tubo([(cx + 0.018 * math.cos(t) * math.cos(rot + 1.57), cy + 0.018 * math.cos(t) * math.sin(rot + 1.57), z + h - 0.004 + 0.016 * math.sin(t)) for t in np.linspace(0, math.pi, 10)], 0.0045, 6), sotto=[nome])
    oggetto(nome + "_piombo", muovi(rivolta([(0.001, 0), (0.022, 0), (0.02, 0.003), (0.001, 0.004)], 20), None, (cx, cy, z + h - 0.002)), TIN["piombo_ossidato"], vox=0.0015, sotto=[nome])
    ra = 0.032 * m ** (1 / 3) + 0.012
    anello(nome + "_anello", (cx + ra * 0.7 * math.cos(rot), cy + ra * 0.7 * math.sin(rot), z + h + 0.008), ra, 0.005, normale=(0.3 * math.cos(rot + 1.57), 0.3 * math.sin(rot + 1.57), 1.0), sotto=[nome + "_staffa"])
    return h
def serie_bicchiere(pref, x, y, z, n, sotto, R1=None, fuori=2):
    """Serie di pesi a bicchiere (Norimberga): il bicchiere grande è la custodia col coperchio a cerniera aperto, dentro gli
    orli dei bicchieri annidati; due bicchieri piccoli tolti e posati accanto. Fasce di perline e punzonature."""
    R1 = R1 or (0.07 + 0.02 * RR.random()); H = 0.78 * R1; R0 = 0.74 * R1; th = 0.0035
    def tocc(P, N):                                   # oro vivo sugli orli e sul fermo
        return smooth(-0.3, 0.3, rumore(P, 60, 2, 41)) * 0 + smooth(0.85, 1.0, (P[:, 2] - z) / H) * 0.8
    def deco(P, N):                                   # fasce di perline e una fascia a zig zag punzonata
        hz = (P[:, 2] - z) / H; ang = np.arctan2(P[:, 1] - y, P[:, 0] - x); fianco = np.abs(N[:, 2]) < 0.6
        out = np.zeros(len(P))
        for hb in (0.18, 0.52, 0.86):
            per = 0.5 + 0.5 * np.cos(ang * 46); out += (np.abs(hz - hb) < 0.035) * smooth(0.55, 0.95, per)
        zz = np.abs(hz - 0.35 - 0.06 * np.abs(((ang * 14 / math.pi) % 2) - 1)) < 0.03
        out += zz * 0.8
        return P + N * (0.0012 * fianco * out.clip(0, 1))[:, None]
    def bicchiere(nome, cx, cy, cz, s, cassa=False):
        r1, r0, hh = R1 * s, R0 * s, H * s
        prof = [(r0, 0), (r1, hh), (r1 + 0.003, hh), (r1 + 0.003, hh + 0.004), (r1 - th, hh + 0.004), (r0 - th + 0.002, th * 1.6), (0.001, th * 1.6), (0.001, 0)]
        b = muovi(rivolta(prof, 48), None, (cx, cy, cz))
        bronzo(nome, b, vox=0.0012, toccato=lambda P, N: smooth(0.82, 1.0, (P[:, 2] - cz) / hh) * 0.85, locale=deco if cassa or s > 0.5 else None)
        return nome
    bicchiere(f"{pref}_custodia", x, y, z, 1.0, True); unisci(f"{pref}_custodia", *sotto)
    # orli dei bicchieri annidati dentro la custodia: ognuno 6 mm più giù e più stretto
    k_in = []
    for k in range(1, n - fuori):
        s = (1 - k * 0.14) if k < 6 else 0.2
        if s < 0.18: break
        zz = z + H - H * s - 0.006 * k + 0.003
        nm = bicchiere(f"{pref}_bicchiere_{k + 1}", x, y, max(z + th * 1.7 * k, zz), s)
        unisci(nm, f"{pref}_custodia" if k == 1 else f"{pref}_bicchiere_{k}"); k_in.append(nm)
    # cerniera dietro (+Y) e coperchio aperto ritto, girato di ~105° attorno alla cerniera
    yh = y + R1 + 0.006; zh = z + H + 0.004
    bronzo(f"{pref}_cerniera", fondi([tubo([(x - 0.022, yh, zh), (x + 0.022, yh, zh)], 0.0055, 8),
                                       scatola(x - 0.02, x + 0.02, yh - 0.012, yh - 0.002, zh - 0.022, zh - 0.004)]), vox=0.0012, sotto=[f"{pref}_custodia"],
           toccato=lambda P, N: np.full(len(P), 0.6))
    a_cop = math.radians(105 + 10 * RR.random())
    disco = rivolta([(0.001, 0), (R1 + 0.006, 0), (R1 + 0.006, 0.008), (R1 * 0.9, 0.011), (R1 * 0.5, 0.013), (0.001, 0.014)], 48)
    for v in disco.verts:                                                          # centro del coperchio a distanza R1 dalla cerniera
        p = np.array(v.co) + np.array([0, -R1 - 0.006, 0]); q = rot_x(a_cop) @ p; v.co = Vector(tuple(q + np.array([x, yh, zh])))
    def fasce(P, N):
        Q = (P - np.array([x, yh, zh])) @ rot_x(a_cop); r = np.hypot(Q[:, 0], Q[:, 1] + R1 + 0.006)
        return P + N * (0.0012 * ((np.abs(r - R1 * 0.72) < 0.004) | (np.abs(r - R1 * 0.4) < 0.003)))[:, None]
    bronzo(f"{pref}_coperchio", disco, vox=0.0012, sotto=[f"{pref}_cerniera"], toccato=lambda P, N: smooth(0.4, 0.9, rumore(P, 30, 2, 44)) * 0.5, locale=fasce)
    # manico ad arco sul coperchio (gira col coperchio) e fermo davanti
    pts = [np.array([R1 * 0.55 * math.cos(t), -R1 - 0.006 + 0.0, 0.014 + R1 * 0.4 * math.sin(t)]) for t in np.linspace(0, math.pi, 16)]
    pts = [rot_x(a_cop) @ (p + np.array([0, 0, 0])) + np.array([x, yh, zh]) for p in pts]
    bronzo(f"{pref}_manico", tubo(pts, 0.004, 7), vox=0.0012, sotto=[f"{pref}_coperchio"], toccato=lambda P, N: np.full(len(P), 0.9))
    bronzo(f"{pref}_fermo", fondi([scatola(x - 0.012, x + 0.012, y - R1 - 0.009, y - R1 - 0.002, z + H - 0.03, z + H + 0.004),
                                   tubo([(x - 0.008, y - R1 - 0.011, z + H - 0.026), (x + 0.008, y - R1 - 0.011, z + H - 0.026)], 0.003, 6)]),
           vox=0.0012, sotto=[f"{pref}_custodia"], toccato=lambda P, N: np.full(len(P), 0.8))
    # due bicchieri tolti, uno dentro l'altro, posati accanto
    s1 = 1 - (n - fuori) * 0.14 if n - fuori < 6 else 0.22; s1 = max(0.2, s1)
    xo, yo = x + R1 * 1.55, y - R1 * 0.4
    bicchiere(f"{pref}_fuori_1", xo, yo, z, s1); unisci(f"{pref}_fuori_1", *sotto)
    if fuori > 1:
        s2 = s1 * 0.8; bicchiere(f"{pref}_fuori_2", xo, yo, z + R0 * s1 * 0 + th * 1.7, s2); unisci(f"{pref}_fuori_2", f"{pref}_fuori_1")
    return H, R1
def pesi_serie(pref, x, y, z, sotto, quanti=None, larghezza=0.5):
    """La serie di pesi della scheda posata in fila a partire da (x, y, z); torna i nomi."""
    n = quanti or R.scelta("numero_pesi"); nomi = []
    if PES == "serie_a_bicchiere":
        serie_bicchiere(pref, x, y, z, n, sotto); return [f"{pref}_custodia"]
    xx = x
    for k in range(n):
        m = 0.5 ** k
        if PES == "pesi_a_campana":
            rb = 0.065 * m ** (1 / 3); xx += rb; peso_campana(f"{pref}_{k + 1}", xx, y + 0.01 * (k % 2), z, m, sotto, fn=ferro); xx += rb + 0.012
        else:
            a = 0.12 * m ** (1 / 3); xx += a / 2; peso_pietra(f"{pref}_{k + 1}", xx, y + 0.012 * (k % 2), z, m, sotto, rot=float(RR.uniform(-0.15, 0.15))); xx += a / 2 + 0.015
        nomi.append(f"{pref}_{k + 1}")
        if xx - x > larghezza: break
    return nomi

# ================================================================ PIATTI
def piatto(pref, cx, cy, zp, D, ncat=None):
    """Piatto della scheda appeso alle catene: torna (punti d'attacco delle catene, quota del piano di carico, nome del piano)."""
    if PIA == "tavole_a_catene":
        n_a = 3 + int(D > 0.6); w = D / n_a; nomi = []
        for k in range(n_a):
            x0 = cx - D / 2 + k * w + 0.004; x1 = x0 + w - 0.008
            nm = legno_(f"{pref}_asse_{k + 1}", scatola(x0, x1, cy - D / 2, cy + D / 2, zp - 0.028, zp), 1, vox=0.003, extra=legno_colore(300 + k, zp - 0.5), locale=spacchi(300 + k, 1, 0.5))
            nomi.append(nm)
        for j, sy in enumerate((-1, 1)):
            nm = legno_(f"{pref}_traverso_{j + 1}", scatola(cx - D / 2 + 0.01, cx + D / 2 - 0.01, cy + sy * D * 0.32 - 0.03, cy + sy * D * 0.32 + 0.03, zp - 0.062, zp - 0.026), 0, vox=0.003, extra=legno_colore(310 + j, zp - 0.5))
            unisci(nm, *nomi)
        att = []
        for k, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):      # occhi di ferro chiodati negli angoli
            px, py = cx + sx * (D / 2 - 0.035), cy + sy * (D / 2 - 0.035)
            ferro(f"{pref}_occhio_{k + 1}", fondi([scatola(px - 0.018, px + 0.018, py - 0.018, py + 0.018, zp - 0.001, zp + 0.004),
                                                 tubo([(px + 0.012 * math.cos(t) * sx * 0.7, py + 0.012 * math.cos(t) * sy * 0.7, zp + 0.004 + 0.016 * math.sin(t)) for t in np.linspace(0, math.pi, 10)], 0.0035, 6)]),
                  vox=0.0015, sotto=[nomi[0] if sx < 0 else nomi[-1]])
            att.append((np.array([px, py, zp + 0.016]), f"{pref}_occhio_{k + 1}"))
        return att, zp, nomi
    if PIA == "piatti_di_rame" or TIPO == "banco_del_pesatore" and PIA != "tavole_a_catene" and PIA != "ceste_appese":
        r = D / 2; d = 0.055 + 0.04 * D; th = 0.003
        prof = [(0.001, zp - d), (r * 0.55, zp - d + 0.004), (r * 0.85, zp - d * 0.55), (r, zp), (r + 0.006, zp + 0.003), (r + 0.006, zp + 0.008), (r - th, zp + 0.004),
                (r * 0.85 - th, zp - d * 0.55 + th), (r * 0.55, zp - d + 0.004 + th), (0.001, zp - d + th)]
        b = muovi(rivolta(prof, 64), None, (cx, cy, 0))
        rgp = np.random.default_rng(SEME_P + int(cx * 100) + 401)
        bozze = [(cx + rgp.uniform(-r, r) * 0.8, cy + rgp.uniform(-r, r) * 0.8, rgp.uniform(0.02, 0.05)) for _ in range(int(2 + 6 * (AMM or 0)))]
        def ammacca(P, N):
            if not AMM: return P
            out = np.zeros(len(P))
            for (bx, by, br) in bozze: out += np.exp(-((P[:, 0] - bx) ** 2 + (P[:, 1] - by) ** 2) / (br * br))
            orlo = smooth(r * 0.9, r, np.hypot(P[:, 0] - cx, P[:, 1] - cy)) * smooth(0.6, 0.85, rumore(P, 8, 2, 402))
            return P - np.array([0, 0, 1.0]) * (0.006 * AMM * out.clip(0, 1))[:, None] - np.array([0, 0, 1.0]) * (0.008 * (AMM or 0) * orlo)[:, None]
        def col_rame(P, N, c):
            dentro = N[:, 2] > 0.2
            cc = mescola(c, dentro * smooth(-0.2, 0.6, rumore(P, 20, 2, 403)), TIN["rame_scurito"], 0.6)
            cc = mescola(cc, smooth(0.5, 0.9, rumore(P, 35, 3, 404)) * (N[:, 2] < 0) * min(1, KC), TIN["verderame"], 0.55)
            return mescola(cc, smooth(r - 0.004, r + 0.004, np.hypot(P[:, 0] - cx, P[:, 1] - cy)), TIN["bronzo_toccato"], 0.5)
        nm = oggetto(f"{pref}_piatto", b, TIN["rame"], vox=0.0015, locale=ammacca, extra=col_rame)
        nc = ncat or R.scelta("catene_piatto"); att = []
        for k in range(nc):                                    # orecchie col foro sull'orlo
            a = 2 * math.pi * k / nc + math.pi / 2; px, py = cx + (r + 0.008) * math.cos(a), cy + (r + 0.008) * math.sin(a)
            oggetto(f"{pref}_orecchia_{k + 1}", tubo([(px + 0.009 * math.cos(t) * -math.sin(a), py + 0.009 * math.cos(t) * math.cos(a), zp + 0.006 + 0.012 * math.sin(t)) for t in np.linspace(-0.3, math.pi + 0.3, 10)], 0.003, 6),
                    TIN["rame"], vox=0.0012, sotto=[nm], extra=col_rame)
            att.append((np.array([px, py, zp + 0.016]), f"{pref}_orecchia_{k + 1}"))
        return att, zp - d + th, [nm]
    # ceste appese: dal generatore delle ceste; tre catene all'orlo
    objs = prendi(LANCI_CESTA.pop(0)) if LANCI_CESTA else []
    if not objs: return piatto_ripiego(pref, cx, cy, zp, D)
    s, ext = posa_lib(objs, cx, cy, zp - 0.12, larg_max=D)
    rim_z = zp - 0.12 + ext[2]; r = min(ext[0], ext[1]) / 2 * 0.96; att = []
    oggetto(f"{pref}_cerchio_orlo", tubo([(cx + (r + 0.004) * math.cos(t), cy + (r + 0.004) * math.sin(t), rim_z - 0.01) for t in np.linspace(0, 2 * math.pi, 64)], 0.005, 6), TIN["corda_canapa"], vox=0.0015)
    for k in range(3):
        a = 2 * math.pi * k / 3 + math.pi / 2
        att.append((np.array([cx + (r + 0.004) * math.cos(a), cy + (r + 0.004) * math.sin(a), rim_z - 0.004]), f"{pref}_cerchio_orlo"))
    return att, zp - 0.12 + 0.03, [f"{pref}_cerchio_orlo"]
LANCI_CESTA = [k for k in ("cesta_piatto_1", "cesta_piatto_2") if k in LANCI]
def piatto_ripiego(pref, cx, cy, zp, D):
    global PIA
    PIA_ = PIA; PIA = "tavole_a_catene"; out = piatto(pref, cx, cy, zp, D); PIA = PIA_; return out

def sospendi(pref, punto, att, sotto, cat_r=0.022):
    """Dal punto di sospensione: gancio a S, anello, e una catena per ogni attacco del piatto."""
    zb, pb = gancio_s(f"{pref}_gancio", punto, 0.09, 0.02, 0.0055, sotto=sotto, fn=metallo_fn)
    ra = 0.028; ca = np.array([pb[0], pb[1], zb - ra + 0.006])
    anello(f"{pref}_anello", ca, ra, 0.0055, normale=(0, 1, 0), sotto=[f"{pref}_gancio"])
    for k, (p, nm) in enumerate(att):
        top = ca + np.array([0, 0, -ra * 0.85])
        catena(f"{pref}_catena_{k + 1}", top, p, sotto=[f"{pref}_anello", nm], r=cat_r)
def metallo_fn(nome, bm, vox=0.002, sotto=None, locale=None):
    return metallo(nome, bm, vox, sotto=sotto, locale=locale)

# ================================================================ BILANCIA A BRACCI UGUALI
def forcella(pref, x, y, zpiv, alto=0.22, sotto=None, larg=0.026):
    """Forcella (cesoia) che regge il giogo: due guance forate, archetto in cima con l'occhio; torna il punto dell'occhio."""
    bms = []
    for sy in (-1, 1):
        bms.append(scatola(x - 0.018, x + 0.018, y + sy * larg - 0.004, y + sy * larg + 0.004, zpiv - 0.045, zpiv + alto))
    bms.append(scatola(x - 0.018, x + 0.018, y - larg - 0.004, y + larg + 0.004, zpiv + alto - 0.008, zpiv + alto + 0.012))
    bms.append(tubo([(x + 0.016 * math.sin(t), y, zpiv + alto + 0.012 + 0.018 - 0.018 * math.cos(t)) for t in np.linspace(-math.pi * 0.9, math.pi * 0.9, 14)], 0.006, 7))
    metallo(f"{pref}_forcella", fondi(bms), vox=0.0015, sotto=sotto, toccato=lambda P, N: smooth(0.6, 1.0, rumore(P, 25, 2, 51)) * 0.6)
    return np.array([x, y, zpiv + alto + 0.044])
def giogo(pref, xc, yc, zpiv, L, tlt):
    """Giogo di ferro o di bronzo: sezione che si assottiglia verso le punte, rombo al centro, punte rialzate a pomolo e
    occhio sotto ogni punta; ago ritto al centro. Torna i due punti di sospensione (sinistra, destra del modello verso -Y: -X, +X)."""
    M = np.array([[math.cos(tlt), 0, -math.sin(tlt)], [0, 1, 0], [math.sin(tlt), 0, math.cos(tlt)]])
    def T(p): return M @ (np.asarray(p, float)) + np.array([xc, yc, zpiv])
    bms = []
    for s in (-1, 1):
        pts = [T((s * f * L / 2, 0, 0.012 * f * f)) for f in np.linspace(0, 1, 18)]
        bms.append(asta(pts, 0.02, 0.05, 0.013, 0.022, su=tuple(M @ np.array([0, 0, 1.0]))))
        tip = T((s * (L / 2 + 0.012), 0, 0.02)); bms.append(sfera(tuple(tip), 0.016, (1, 0.8, 1.15), 2))
    rombo = muovi(scatola(-0.045, 0.045, -0.013, 0.013, -0.045, 0.045), M @ rot_x(0) @ np.array([[math.cos(0.785), 0, -math.sin(0.785)], [0, 1, 0], [math.sin(0.785), 0, math.cos(0.785)]]), (xc, yc, zpiv))
    bms.append(rombo)
    bms.append(asta([T((0, 0, 0.03)), T((0, 0, 0.19))], 0.012, 0.008, 0.003, 0.004, su=(1, 0, 0)))          # ago
    metallo(f"{pref}_giogo", fondi(bms), vox=0.0015, toccato=lambda P, N: smooth(0.85, 1.0, np.abs(P[:, 0] - xc) / (L / 2)) * 0.8)
    metallo(f"{pref}_perno", tubo([T((0, -0.036, 0)), T((0, 0.036, 0))], 0.0065, 8), vox=0.0012, sotto=[f"{pref}_giogo"])
    ends = []
    for s in (-1, 1):
        p = T((s * L / 2 * 0.985, 0, 0.012 * 0.97)) + M @ np.array([0, 0, -0.012])
        anello(f"{pref}_occhio_{'sx' if s < 0 else 'dx'}", p + np.array([0, 0, -0.012]), 0.014, 0.0045, normale=(0, 1, 0), sotto=[f"{pref}_giogo"])
        ends.append(p + np.array([0, 0, -0.022]))
    return ends
def bilancia(xc, yc, zs, sotto):
    """Bilancia grande a bracci uguali appesa al gancio (zs): forcella, giogo, piatti alle catene. Carico sul piatto di sinistra
    (-X), pesi su quello di destra; il giogo pende appena verso il più pesante."""
    zpiv = zs - 0.3
    occhio = forcella("bilancia", xc, yc, zpiv, 0.22)
    anello("bilancia_anello_gancio", occhio + np.array([0, 0, -0.004]), 0.024, 0.006, normale=(1, 0, 0), sotto=["bilancia_forcella"] + sotto)
    unisci("bilancia_forcella", "bilancia_anello_gancio")
    tlt = float(RR.uniform(-0.02, 0.02)) if CAR != "niente" else float(RR.uniform(-0.006, 0.006))
    ends = giogo("bilancia", xc, yc, zpiv, LG, tlt); unisci("bilancia_perno", "bilancia_forcella")
    zp = Z0 + HPT; piani = []
    for s, e in zip(("sx", "dx"), ends):
        att, ztop, nomi = piatto(f"piatto_{s}", e[0], yc, zp + (e[2] - ends[0][2]) * 0.0, DP)
        sospendi(f"piatto_{s}", e, att, [f"bilancia_occhio_{s}"])
        piani.append((e[0], yc, ztop, nomi))
    ingombro(xc - LG / 2 - DP / 2, xc + LG / 2 + DP / 2, yc - DP / 2, yc + DP / 2)
    difetto("bilancia", f"giogo di {'bronzo' if MET == 'bronzo' else 'ferro battuto'} lungo {LG:.2f} m con l'ago, forcella e piatti {PIA.replace('_', ' ')} di {DP:.2f} m a {HPT:.2f} m da terra", "tipo «bilancia grande appesa» della scheda")
    return piani

# ================================================================ STADERA
def stadera(xh, yc, zs, sotto):
    """Stadera: braccio corto col gancio del carico, braccio lungo graduato a tacche col romano che scorre; il romano
    prende la forma dei pesi della scheda (campana di ferro, pera di bronzo a fasce, pietra nella staffa)."""
    a = 0.13 + 0.04 * RR.random(); L = LS; zb = zs - 0.23
    occhio = forcella("stadera", xh, yc, zb, 0.15, larg=0.022)
    anello("stadera_anello_gancio", occhio + np.array([0, 0, -0.004]), 0.024, 0.006, normale=(1, 0, 0), sotto=["stadera_forcella"] + sotto)
    unisci("stadera_forcella", "stadera_anello_gancio")
    x0 = xh - a; x1 = xh + L - a; ntac = R.scelta("tacche_stadera"); xt0 = xh + 0.08; dx = (x1 - 0.06 - xt0) / ntac
    def tacche(P, N):
        su = (N[:, 2] > 0.6) & (P[:, 0] > xt0 - 0.005) & (P[:, 0] < x1 - 0.05)
        f = ((P[:, 0] - xt0) / dx) % 1; k = np.floor((P[:, 0] - xt0) / dx)
        lunga = (k % 4 == 0); larg = np.where(lunga, 1.0, 0.45)
        sol = (np.minimum(f, 1 - f) * dx < 0.0012) & (np.abs(P[:, 1] - yc) < 0.009 * larg + 0.001)
        punti = lunga & (np.hypot((f - 0.5) * dx, P[:, 1] - yc) < 0.0022)
        return P - N * (0.0016 * su * (sol | punti))[:, None]
    pts = [(x0, yc, zb), (xh, yc, zb), (x1, yc, zb)]
    bms = [asta([(x0 - 0.01, yc, zb), (xh + 0.03, yc, zb)], 0.032, 0.05, 0.03, 0.04), asta([(xh + 0.03, yc, zb), (x1, yc, zb)], 0.026, 0.03, 0.014, 0.016),
           sfera((x1 + 0.01, yc, zb), 0.014, (1.3, 1, 1), 2), sfera((x0 - 0.012, yc, zb), 0.02, (0.8, 1, 1.3), 2)]
    metallo("stadera_braccio", fondi(bms), vox=0.0014, locale=tacche, toccato=lambda P, N: smooth(0.4, 0.9, (P[:, 0] - xh) / (x1 - xh)) * 0.4)
    metallo("stadera_perno", tubo([(xh, yc - 0.03, zb), (xh, yc + 0.03, zb)], 0.006, 8), vox=0.0012, sotto=["stadera_braccio", "stadera_forcella"])
    # gancio del carico sotto la testa corta: staffa, gancio a S, anello, catene al piatto
    xl = x0 + 0.02
    metallo("stadera_staffa_carico", fondi([scatola(xl - 0.012, xl + 0.012, yc - 0.024, yc - 0.017, zb - 0.07, zb + 0.012), scatola(xl - 0.012, xl + 0.012, yc + 0.017, yc + 0.024, zb - 0.07, zb + 0.012),
                                            scatola(xl - 0.012, xl + 0.012, yc - 0.024, yc + 0.024, zb - 0.078, zb - 0.068)]), vox=0.0014, sotto=["stadera_braccio"])
    zp = Z0 + HPT; Dc = DP * 0.85
    att, ztop, nomi = piatto("piatto_carico", xl, yc, zp, Dc)
    sospendi("piatto_carico", np.array([xl, yc, zb - 0.078]), att, ["stadera_staffa_carico"])
    # romano: anello a cavallo del braccio, gancio a S, corpo
    f = 0.12 if CAR == "niente" else float(RR.uniform(0.4, 0.8)); xr = xt0 + (x1 - 0.08 - xt0) * f
    anello("romano_cavallotto", (xr, yc, zb - 0.002), 0.022, 0.005, normale=(1, 0, 0), sotto=["stadera_braccio"])
    zg, pg = gancio_s("romano_gancio", (xr, yc, zb - 0.024), 0.07, 0.016, 0.005, sotto=["romano_cavallotto"], fn=metallo_fn)
    zt = zg - 0.004
    if PES == "pesi_a_campana":
        hh = 0.06; rb = 0.05
        prof = [(0.001, -hh * 1.2), (rb, -hh * 1.2), (rb, -hh * 1.1), (rb * 0.76, -hh * 0.75), (rb * 0.62, -hh * 0.4), (rb * 0.5, -hh * 0.15), (rb * 0.25, -0.004), (0.001, 0)]
        ferro("romano", fondi([muovi(rivolta(prof, 40), None, (pg[0], yc, zt - 0.012)), tubo([(pg[0] + 0.012 * math.sin(t), yc, zt - 0.012 + 0.012 * math.cos(t) * -1 + 0.012) for t in np.linspace(0, 2 * math.pi, 14)], 0.004, 6)]), vox=0.0014, sotto=["romano_gancio"])
        forma_r = "a campana di ferro"
    elif PES == "serie_a_bicchiere":
        prof = [(0.001, -0.14), (0.02, -0.138), (0.042, -0.12), (0.052, -0.09), (0.05, -0.06), (0.036, -0.035), (0.016, -0.018), (0.012, -0.006), (0.001, 0)]
        def fas(P, N):
            hz = P[:, 2] - zt; out = (np.abs(hz + 0.1) < 0.004) | (np.abs(hz + 0.05) < 0.003)
            per = (np.abs(hz + 0.075) < 0.006) & (np.cos(np.arctan2(P[:, 1] - yc, P[:, 0] - pg[0]) * 24) > 0.4)
            return P + N * (0.0012 * (out | per))[:, None]
        bronzo("romano", fondi([muovi(rivolta(prof, 48), None, (pg[0], yc, zt - 0.006)), tubo([(pg[0] + 0.01 * math.sin(t), yc, zt + 0.004 - 0.01 * math.cos(t)) for t in np.linspace(0, 2 * math.pi, 14)], 0.004, 6)]),
               vox=0.0012, locale=fas, sotto=["romano_gancio"], toccato=lambda P, N: smooth(0.5, 1.0, rumore(P, 18, 2, 61)) * 0.5)
        forma_r = "a pera di bronzo con le fasce"
    else:
        a_ = 0.11
        oggetto("romano", scatola(pg[0] - a_ / 2, pg[0] + a_ / 2, yc - a_ * 0.4, yc + a_ * 0.4, zt - 0.03 - a_ * 0.8, zt - 0.03), PIE[0], vox=0.0025, smusso=0.01, extra=pietra_colore(PIE[0], 950), locale=pietra_loc(951))
        ferro("romano_staffa", fondi([scatola(pg[0] - 0.012, pg[0] + 0.012, yc - a_ * 0.4 - 0.005, yc + a_ * 0.4 + 0.005, zt - 0.034, zt - 0.026),
                                      tubo([(pg[0] + 0.012 * math.sin(t), yc, zt - 0.026 + 0.014 * (1 - math.cos(t)) * 0.5 + 0.004) for t in np.linspace(0, 2 * math.pi, 14)], 0.004, 6)] +
                                     [scatola(pg[0] - 0.012, pg[0] + 0.012, yc + sy * (a_ * 0.4 + 0.001) - 0.004, yc + sy * (a_ * 0.4 + 0.001) + 0.004, zt - 0.03 - a_ * 0.6, zt - 0.026) for sy in (-1, 1)]), vox=0.0014, sotto=["romano_gancio", "romano"])
        forma_r = "di pietra tarata nella staffa di ferro"
    ingombro(min(x0, xl - Dc / 2), x1 + 0.03, yc - Dc / 2, yc + Dc / 2)
    difetto("stadera", f"stadera di {'bronzo' if MET == 'bronzo' else 'ferro'} lunga {L:.2f} m con {ntac} tacche, romano {forma_r} a {xr - xh:.2f} m dal fulcro, piatto del carico {PIA.replace('_', ' ')}",
            "tipo «stadera appesa»; coerenza della scheda: la stadera ha il romano, non la serie; la forma del romano segue i pesi")
    return [(xl, yc, ztop, nomi)]

# ================================================================ SOSTEGNI DELLA PESA APPESA
def zeppe(pref, x, y, r, n, sotto):
    """Ciottoli piantati attorno al piede di un palo (rinzeppatura)."""
    rg = np.random.default_rng(SEME_P + int(abs(x) * 100 + abs(y) * 37)); bms = []
    for k in range(n):
        a = 2 * math.pi * k / n + rg.uniform(-0.3, 0.3); d = r + rg.uniform(0.01, 0.03)
        bms.append(sfera((x + d * math.cos(a), y + d * math.sin(a), zq(x, y) + 0.005), rg.uniform(0.03, 0.05), (1.2, 0.9, 0.6), 2))
    oggetto(f"{pref}_zeppe", fondi(bms), PIE[1], vox=0.0035, extra=pietra_colore(PIE[1], 970), locale=pietra_loc(971, 1.5), sotto=sotto)
def legatura(nome, apice, dirs, r0, sotto):
    """Legatura di corda all'incrocio delle pertiche: giri a otto fitti attorno all'incrocio."""
    pts = []; apice = np.asarray(apice, float)
    for k in range(90):
        t = k / 90; a = t * 2 * math.pi * 9; zz = apice[2] - 0.06 + 0.11 * t
        rr = r0 * (1.0 + 0.12 * math.sin(a * 1.5))
        pts.append(apice * [1, 1, 0] + np.array([rr * math.cos(a), rr * math.sin(a), zz]))
    oggetto(nome, tubo(pts, 0.0065, 6), TIN["corda_canapa"], vox=0.0015, sotto=sotto,
            extra=lambda P, N, c: c * (0.8 + 0.3 * smooth(-0.5, 0.5, np.sin(np.arctan2(P[:, 1] - apice[1], P[:, 0] - apice[0]) * 30 + P[:, 2] * 200)))[:, None])
def sostegno(xc, yc, zs, campata):
    """Costruisce il sostegno e torna (gancio, nomi a cui si aggancia). campata = (x min, x max) dello strumento appeso."""
    if SOS == "cavalletto_a_treppiede":
        top = zs + 0.16
        def libero(Rt):                                       # le gambe davanti non toccano piatti e catene
            for ang in (math.radians(210), math.radians(330)):
                foot = np.array([xc + Rt * math.cos(ang), yc + Rt * math.sin(ang), Z0])
                for h in np.linspace(Z0 + HPT - 0.1, zs - 0.35, 12):
                    f = (h - Z0) / (top - Z0); p = foot + (np.array([xc, yc, top]) - foot) * f
                    for xs_ in campata:
                        if math.hypot(p[0] - xs_, p[1] - yc) < DP / 2 + 0.12: return False
            return True
        Rt = 1.1
        while not libero(Rt) and Rt < 3.5: Rt += 0.08
        apice = np.array([xc, yc, top]); nomi = []
        for k, ang in enumerate((math.radians(90), math.radians(210), math.radians(330))):
            foot = np.array([xc + Rt * math.cos(ang), yc + Rt * math.sin(ang), zq(xc + Rt * math.cos(ang), yc + Rt * math.sin(ang)) - 0.03])
            d = apice - foot; d /= np.linalg.norm(d); cima = apice + d * (0.16 + 0.03 * k)
            nm = legno_(f"pertica_{k + 1}", asta([foot, cima], 0.11, 0.11, 0.075, 0.075, tondo=True, n_t=12), 2, vox=0.004, extra=legno_colore(500 + k), locale=spacchi(500 + k, 2, 0.6))
            impronta(f"impronta_pertica_{k + 1}", foot[0], foot[1], 0.1, 0.1, nm); nomi.append(nm)
        unisci("pertica_2", "pertica_1"); unisci("pertica_3", "pertica_1", "pertica_2")
        legatura("legatura_pertiche", apice, None, 0.046, nomi)
        ferro("gancio_cima", tubo([(xc, yc + 0.0, top + 0.03)] + [(xc + 0.02 * math.sin(t), yc, top - 0.05 - 0.02 + 0.02 * math.cos(t)) for t in np.linspace(0, math.pi * 1.4, 10)], 0.008, 7), vox=0.0015, sotto=["pertica_*"])
        estendi(xc - Rt - 0.4, xc + Rt + 0.4, yc - Rt * 0.6 - 0.4, yc + Rt + 0.4)
        difetto("sostegno", f"tre pertiche scortecciate legate in cima con la corda, piedi a {Rt:.2f} m, gancio di ferro", "sostegno «cavalletto a treppiede» della scheda")
        return np.array([xc, yc, top - 0.062]), ["gancio_cima"]
    if SOS == "trave_della_loggia":
        ztl = Z0 + max(HLG, HA + 0.5); zb = ztl + 0.22; MEZZO[:] = [xc]          # sotto della catena di mezzo della loggia
        # staffa a U attorno alla catena (che corre lungo y), con l'occhio sotto; poi una catena fino all'occhio dello strumento
        ferro("staffa_loggia", fondi([scatola(xc - 0.096, xc - 0.09, yc - 0.025, yc + 0.025, zb - 0.03, zb + 0.185), scatola(xc + 0.09, xc + 0.096, yc - 0.025, yc + 0.025, zb - 0.03, zb + 0.185),
                                      scatola(xc - 0.096, xc + 0.096, yc - 0.025, yc + 0.025, zb + 0.177, zb + 0.185), scatola(xc - 0.096, xc + 0.096, yc - 0.025, yc + 0.025, zb - 0.036, zb - 0.028),
                                      tubo([(xc + 0.018 * math.sin(t), yc, zb - 0.036 - 0.018 + 0.018 * math.cos(t)) for t in np.linspace(0, 2 * math.pi, 14)], 0.006, 7)]), vox=0.0015)
        anello("occhio_appensione", (xc, yc, zs), 0.018, 0.006, normale=(0, 1, 0))
        catena("catena_appensione", (xc, yc, zb - 0.072), (xc, yc, zs + 0.018), sotto=["staffa_loggia", "occhio_appensione"])
        RUGGINI.append((xc, yc - 0.03, zb - 0.03, 0.05))
        ingombro(xc - 0.1, xc + 0.1, yc - 0.1, yc + 0.1)
        difetto("sostegno", f"appesa alla catena di mezzo della loggia con una staffa a U e una catena di {zb - zs:.2f} m", "coerenza «sotto la loggia» della scheda")
        return np.array([xc, yc, zs + 0.006]), ["occhio_appensione"]
    if SOS == "trave_su_due_pali":
        XP = max(abs(campata[0] - xc), abs(campata[1] - xc)) + DP / 2 + 0.3; zt = zs + 0.12; LP_ = 0.17; nomi = []
        for k, sx in enumerate((-1, 1)):
            x = xc + sx * XP
            nm = legno_(f"palo_{k + 1}", asta([(x, yc, zq(x, yc) - 0.08), (x, yc, zt)], LP_, LP_, 0.15, 0.15), 2, vox=0.004, extra=legno_colore(520 + k), locale=spacchi(520 + k, 2))
            impronta(f"impronta_palo_{k + 1}", x, yc, 0.14, 0.14, nm); zeppe(f"palo_{k + 1}", x, yc, LP_ * 0.62, 5, [f"impronta_palo_{k + 1}", nm]); nomi.append(nm)
        legno_("trave", scatola(xc - XP - 0.22, xc + XP + 0.22, yc - 0.1, yc + 0.1, zt - 0.005, zt + 0.19), 0, vox=0.004, extra=legno_colore(530), locale=spacchi(530, 0))
        unisci("trave", *nomi)
        for k, sx in enumerate((-1, 1)):
            x = xc + sx * XP; xa = x - sx * 0.5
            nm = legno_(f"saetta_{k + 1}", asta([(x - sx * 0.07, yc, zt - 0.55), (xa, yc, zt + 0.01)], 0.1, 0.1), 0, vox=0.0035, extra=legno_colore(535 + k))
            unisci(nm, nomi[k], "trave")
            ferro(f"chiodo_saetta_{k + 1}", sfera((x - sx * 0.08, yc - 0.055, zt - 0.5), 0.013, (1, 0.4, 1), 1), vox=0.0015, sotto=[nm])
        # staffa a U attorno alla trave con l'occhio sotto
        ferro("staffa_trave", fondi([scatola(xc - 0.025, xc + 0.025, yc - 0.106, yc - 0.1, zt - 0.03, zt + 0.2), scatola(xc - 0.025, xc + 0.025, yc + 0.1, yc + 0.106, zt - 0.03, zt + 0.2),
                                     scatola(xc - 0.025, xc + 0.025, yc - 0.106, yc + 0.106, zt + 0.19, zt + 0.198), scatola(xc - 0.025, xc + 0.025, yc - 0.106, yc + 0.106, zt - 0.036, zt - 0.028),
                                     tubo([(xc + 0.018 * math.sin(t), yc, zt - 0.036 - 0.018 + 0.018 * math.cos(t)) for t in np.linspace(0, 2 * math.pi, 14)], 0.006, 7)]), vox=0.0015, sotto=["trave"])
        RUGGINI.append((xc, yc - 0.11, zt - 0.03, 0.05))
        estendi(xc - XP - 0.6, xc + XP + 0.6, yc - 0.8, yc + 0.8); ingombro(xc - XP - 0.22, xc + XP + 0.22, yc - 0.15, yc + 0.15)
        difetto("sostegno", f"trave su due pali squadrati a {2 * XP:.2f} m con le saette e le zeppe al piede, staffa di ferro a U col gancio", "sostegno «trave su due pali» della scheda")
        return np.array([xc, yc, zt - 0.048]), ["staffa_trave"]
    # braccio murato: nel muro del palazzo, oppure in un pilastro di pietra (piazza, loggia)
    zt = zs + 0.1; LB = (DP / 2 + 0.5) if TIPO == "bilancia_grande_appesa" else (DP * 0.85 / 2 + 0.45); yw = yc + LB; nomi = []
    if POS != "contro_il_muro_del_palazzo":
        lp = 0.5
        oggetto("pilastro_pesa", scatola(xc - lp / 2, xc + lp / 2, yw, yw + lp, Z0 - 0.1, zt + 0.55), PIE[0], vox=0.006, smusso=0.01,
                locale=lambda P, N: P + N * (G.rilievo_muratura(P[:, 0] * 1.0 + P[:, 1] + 3, P[:, 2], "pietre", 541, P)[0] * (np.abs(N[:, 2]) < 0.5))[:, None],
                extra=lambda P, N, c: mescola(G.colore_muratura(c, *G.rilievo_muratura(P[:, 0] + P[:, 1] + 3, P[:, 2], "pietre", 541, P)[1:], "pietre", P), colature(P), TIN["colatura_ruggine"], 0.7))
        oggetto("cappello_pilastro", scatola(xc - lp / 2 - 0.05, xc + lp / 2 + 0.05, yw - 0.05, yw + lp + 0.05, zt + 0.55, zt + 0.66), PIE[1], vox=0.004, smusso=0.015,
                extra=pietra_colore(PIE[1], 542), locale=pietra_loc(543), sotto=["pilastro_pesa"])
        impronta("impronta_pilastro", xc, yw + lp / 2, lp / 2 + 0.06, lp / 2 + 0.06, "pilastro_pesa"); dove = "pilastro_pesa"
        estendi(xc - 0.9, xc + 0.9, yc - 1.2, yw + lp + 0.5)
    else:
        dove = "muro_palazzo"
    legno_("braccio", scatola(xc - 0.08, xc + 0.08, yc - 0.12, yw + 0.04, zt - 0.005, zt + 0.17), 1, vox=0.004, extra=legno_colore(545), locale=spacchi(545, 1))
    legno_("saetta_braccio", asta([(xc, yw + 0.03, zt - 0.75), (xc, yc + LB * 0.42, zt + 0.01)], 0.11, 0.11), 1, vox=0.0035, extra=legno_colore(546))
    unisci("braccio", dove); unisci("saetta_braccio", "braccio", dove)
    ferro("bandella_braccio", fondi([scatola(xc - 0.088, xc - 0.082, yw - 0.32, yw + 0.01, zt + 0.02, zt + 0.15), scatola(xc + 0.082, xc + 0.088, yw - 0.32, yw + 0.01, zt + 0.02, zt + 0.15)] +
                                    [sfera((xc + sx * 0.09, yw - 0.06 - 0.12 * k, zt + 0.085), 0.011, (0.4, 1, 1), 1) for sx in (-1, 1) for k in range(2)]), vox=0.0015, sotto=["braccio"])
    ferro("staffa_braccio", fondi([scatola(xc - 0.085, xc + 0.085, yc - 0.05, yc - 0.035, zt - 0.035, zt + 0.18), scatola(xc - 0.085, xc + 0.085, yc - 0.05, yc - 0.035, zt - 0.035, zt - 0.025),
                                   tubo([(xc + 0.018 * math.sin(t), yc - 0.042, zt - 0.035 - 0.018 + 0.018 * math.cos(t)) for t in np.linspace(0, 2 * math.pi, 14)], 0.006, 7)]), vox=0.0015, sotto=["braccio"])
    RUGGINI.append((xc, yc - 0.05, zt - 0.035, 0.08))
    ingombro(xc - 0.1, xc + 0.1, yc - 0.15, yw)
    difetto("sostegno", f"braccio di legno con la saetta murato nel {'muro del palazzo' if dove == 'muro_palazzo' else 'pilastro di pietra della pesa'}, sporgente {LB:.2f} m, staffa di ferro col gancio",
            "sostegno «braccio murato» della scheda")
    return np.array([xc, yc - 0.042, zt - 0.047]), ["staffa_braccio"]

# ================================================================ PIETRA DELLE MISURE
def pietra_misure(xc, yc):
    """Pietra dei rasieri: lastra spessa su due piedritti, conche di capacità che si dimezzano col foro di scarico sotto,
    cornice incisa e stemma in rilievo davanti, rasiere e tappi di legno posati sopra."""
    n = R.scelta("numero_conche"); L = LPM; D = 0.5 + 0.12 * RR.random(); T = 0.26 + 0.05 * RR.random(); Zt = Z0 + 0.86 + 0.06 * RR.random()
    r0 = min(0.2, D * 0.36); rs = [r0 * 0.79 ** k for k in range(n)]
    while sum(2 * r + 0.07 for r in rs) > L - 0.14: rs = [r * 0.95 for r in rs]
    xs = []; xx = xc - sum(2 * r + 0.07 for r in rs) / 2 + 0.035
    for r in rs: xx += r; xs.append(xx); xx += r + 0.07
    lastra = scatola(xc - L / 2, xc + L / 2, yc - D / 2, yc + D / 2, Zt - T, Zt)
    tagli = []
    for x, r in zip(xs, rs):
        tagli.append(sfera((x, yc, Zt + r * 0.12), r, (1, 1, 0.92), 3))
        tagli.append(muovi(rivolta([(0.001, -0.02), (0.026 * (r / r0) ** 0.4 + 0.012, -0.02), (0.026 * (r / r0) ** 0.4 + 0.012, T + 0.05), (0.001, T + 0.05)], 20), None, (x, yc, Zt - T - 0.01)))
    rgc = np.random.default_rng(SEME_P + 611)
    if KC > 0.5:                                          # spigoli smangiati: scaglie tolte lungo gli orli di sopra
        for _ in range(int(3 + 5 * RR.random())):
            sx = rgc.choice([-1, 1]); ex = rgc.uniform(-L / 2, L / 2)
            tagli.append(sfera((xc + ex, yc + sx * D / 2, Zt), rgc.uniform(0.02, 0.05), (1.6, 0.7, 0.8), 2))
    bm = sottrai(lastra, tagli)
    def lisce(P, N):                                       # conche e piano lisciati dal grano e dal rasiere
        if not LUC: return np.zeros(len(P))
        dd = np.min([np.hypot(P[:, 0] - x, P[:, 1] - yc) / (r * 1.08) for x, r in zip(xs, rs)], axis=0)
        return (smooth(1.05, 0.7, dd) * 0.9 + smooth(Zt - 0.005, Zt, P[:, 2]) * 0.35) * LUC
    def fronte(P, N):
        dav = N[:, 1] < -0.6; u = P[:, 0] - xc; v = P[:, 2] - (Zt - T / 2)
        corn = (np.abs(np.maximum(np.abs(u) - (L / 2 - 0.06), np.abs(v) - (T / 2 - 0.045))) < 0.006)
        # stemma: scudo a punta in basso, in rilievo, con la croce incisa dentro
        su = v + 0.01; sc = np.where(su > -0.02, np.abs(u) / 0.075, np.hypot(u, (su + 0.02) * 0.9) / 0.075)
        scudo = (sc < 1) & (su < 0.085) & (su > -0.11 + 0.0 * u)
        croce = scudo & ((np.abs(u) < 0.008) | (np.abs(su - 0.01) < 0.008))
        return P + N * (dav * (-0.003 * corn + 0.005 * scudo - 0.003 * croce) + 0.003 * rumore(P, 16, 3, 612) + 0.0012 * rumore(P, 70, 2, 613))[:, None]
    oggetto("pietra_misure", bm, PIE[0], vox=0.003, extra=pietra_colore(PIE[0], 614, lisce), locale=fronte)
    # piedritti e zoccolo
    for k, sx in enumerate((-1, 1)):
        x = xc + sx * (L / 2 - 0.2)
        oggetto(f"piedritto_{k + 1}", scatola(x - 0.13, x + 0.13, yc - D / 2 + 0.06, yc + D / 2 - 0.06, Z0 - 0.04, Zt - T + 0.004), PIE[1], vox=0.004, smusso=0.012,
                extra=pietra_colore(PIE[1], 620 + k), locale=pietra_loc(622 + k), sotto=["pietra_misure"])
        impronta(f"impronta_piedritto_{k + 1}", x, yc, 0.17, D / 2 - 0.02, f"piedritto_{k + 1}")
    # rasiere e tappi
    xr0 = xs[0] - rs[0] * 0.9; xr1 = xs[min(1, n - 1)] + rs[min(1, n - 1)] * 1.1
    a = float(RR.uniform(-0.25, 0.25)); yr = yc - D / 2 + 0.07
    legno_("rasiere", asta([(xr0, yr, Zt + 0.016), (xr1, yr + (xr1 - xr0) * math.tan(a) * 0.3, Zt + 0.016)], 0.032, 0.032, tondo=True, n_t=10), 0, vox=0.0025, extra=legno_colore(630))
    unisci("rasiere", "pietra_misure")
    for k in range(int(1 + RR.integers(0, 3))):
        x = xs[-1] + rs[-1] + 0.06 + 0.06 * k
        if x > xc + L / 2 - 0.05: break
        legno_(f"tappo_{k + 1}", muovi(rivolta([(0.001, 0), (0.024, 0), (0.03, 0.05), (0.034, 0.06), (0.001, 0.06)], 16), rot_x(math.pi / 2), (x, yc + 0.06 + 0.03 * k, Zt + 0.03)), 1, vox=0.002, extra=legno_colore(640 + k))
        unisci(f"tappo_{k + 1}", "pietra_misure")
    ingombro(xc - L / 2, xc + L / 2, yc - D / 2, yc + D / 2)
    difetto("pietra_misure", f"lastra di {L:.2f} × {D:.2f} m spessa {T:.2f} m su due piedritti, {n} conche da {2 * rs[0] * 100:.0f} a {2 * rs[-1] * 100:.0f} cm col foro di scarico, cornice e stemma davanti, rasiere e tappi",
            "tipo «pietra delle misure» della scheda")
    return [(xs[-1] if n > 1 else xs[0], yc, Zt, ["pietra_misure"])], (xs, rs, Zt, T, D)

# ================================================================ BANCO DEL PESATORE
def bilancina(xb, yb, zb):
    """Bilancia piccola sul banco: zoccolo di legno, colonna di metallo, giogo corto, due piattini a tre catenelle."""
    Lg = LG * 0.32; Hc = 0.36
    legno_("zoccolo_bilancina", scatola(xb - 0.1, xb + 0.1, yb - 0.07, yb + 0.07, zb, zb + 0.045), 0, vox=0.002, smusso=0.004, extra=legno_colore(700, zb - 0.5)); unisci("zoccolo_bilancina", "asse_banco_*")
    metallo("colonna_bilancina", fondi([muovi(rivolta([(0.001, 0), (0.035, 0), (0.035, 0.012), (0.016, 0.03), (0.011, 0.06), (0.009, Hc - 0.03), (0.014, Hc - 0.02), (0.014, Hc), (0.001, Hc)], 28), None, (xb, yb, zb + 0.045))]),
           vox=0.0012, sotto=["zoccolo_bilancina"], toccato=lambda P, N: smooth(0.3, 0.8, rumore(P, 20, 2, 701)) * 0.4)
    zpiv = zb + 0.045 + Hc + 0.035
    metallo("forcella_bilancina", fondi([scatola(xb - 0.01, xb + 0.01, yb + sy * 0.014 - 0.003, yb + sy * 0.014 + 0.003, zb + 0.045 + Hc - 0.004, zpiv + 0.05) for sy in (-1, 1)] +
                                        [scatola(xb - 0.01, xb + 0.01, yb - 0.017, yb + 0.017, zb + 0.045 + Hc - 0.004, zb + 0.045 + Hc + 0.004)]), vox=0.0012, sotto=["colonna_bilancina"])
    tlt = float(RR.uniform(-0.03, 0.03))
    M = np.array([[math.cos(tlt), 0, -math.sin(tlt)], [0, 1, 0], [math.sin(tlt), 0, math.cos(tlt)]])
    T = lambda p: M @ np.asarray(p, float) + np.array([xb, yb, zpiv])
    metallo("giogo_bilancina", fondi([asta([T((-Lg / 2, 0, 0.006)), T((0, 0, 0)), T((Lg / 2, 0, 0.006))], 0.008, 0.016, 0.006, 0.008), asta([T((0, 0, 0.01)), T((0, 0, 0.08))], 0.005, 0.004, 0.002, 0.002)]),
           vox=0.0012, toccato=lambda P, N: np.full(len(P), 0.4))
    metallo("perno_bilancina", tubo([(xb, yb - 0.019, zpiv), (xb, yb + 0.019, zpiv)], 0.0032, 8), vox=0.001, sotto=["giogo_bilancina", "forcella_bilancina"])
    zp = zb + 0.115; piani = []                  # i piattini pendono liberi sopra il banco
    for s, sx in (("sx", -1), ("dx", 1)):
        e = T((sx * Lg / 2 * 0.97, 0, 0.0))
        Dp = 0.17
        att, ztop, nomi = piatto(f"piattino_{s}", e[0], yb, zp, Dp, ncat=3)
        anello(f"piattino_{s}_occhio", e + np.array([0, 0, -0.008]), 0.007, 0.0025, normale=(0, 1, 0), sotto=["giogo_bilancina"])
        for k, (p, nm) in enumerate(att):
            catena(f"piattino_{s}_catenella_{k + 1}", e + np.array([0, 0, -0.014]), p, r=0.012, filo=0.0018, sotto=[f"piattino_{s}_occhio", nm])
        piani.append((e[0], yb, ztop, nomi))
    return piani
def banco(xc, yc):
    """Banco del pesatore: piano di tavole su due cavalletti, bilancia piccola, serie di pesi, cassetta dei denari aperta, sgabello dietro."""
    L = 1.5 + 0.3 * RR.random(); D = 0.62 + 0.08 * RR.random(); zt = Z0 + HB; nomi = []
    na = 3
    for k in range(na):
        y0 = yc - D / 2 + k * D / na + 0.003; y1 = y0 + D / na - 0.006
        nm = legno_(f"asse_banco_{k + 1}", scatola(xc - L / 2, xc + L / 2, y0, y1, zt - 0.04, zt), 0, vox=0.003, extra=legno_colore(710 + k, Z0), locale=spacchi(710 + k, 0, 0.6)); nomi.append(nm)
    for k, sx in enumerate((-1, 1)):
        x = xc + sx * (L / 2 - 0.22)
        nm = legno_(f"testa_cavalletto_{k + 1}", scatola(x - 0.045, x + 0.045, yc - D / 2 + 0.02, yc + D / 2 - 0.02, zt - 0.12, zt - 0.04), 1, vox=0.003, extra=legno_colore(720 + k, Z0))
        unisci(nm, *nomi)
        for j, sy in enumerate((-1, 1)):
            ya = yc + sy * (D / 2 - 0.08); yb_ = yc + sy * (D / 2 + 0.06)
            g = legno_(f"gamba_cavalletto_{k + 1}_{j + 1}", asta([(x + sx * 0.06, yb_, zq(x + sx * 0.06, yb_) - 0.02), (x, ya, zt - 0.1)], 0.05, 0.05, tondo=True, n_t=10), 2, vox=0.003, extra=legno_colore(724 + k * 2 + j))
            unisci(g, nm); impronta(f"impronta_cavalletto_{k + 1}_{j + 1}", x + sx * 0.06, yb_, 0.05, 0.05, g)
        legno_(f"traverso_cavalletto_{k + 1}", asta([(x + sx * 0.04, yc - D / 2 + 0.02, Z0 + 0.3), (x + sx * 0.04, yc + D / 2 - 0.02, Z0 + 0.3)], 0.035, 0.035, tondo=True), 1, vox=0.003, extra=legno_colore(730 + k))
        unisci(f"traverso_cavalletto_{k + 1}", f"gamba_cavalletto_{k + 1}_1", f"gamba_cavalletto_{k + 1}_2")
    return L, D, zt, nomi
def cassetta(nome, x, y, z, sotto):
    """Cassetta dei denari col coperchio aperto, monete dentro, bandelle e serratura."""
    w, d, h = 0.24, 0.16, 0.09; t = 0.012
    legno_(nome, fondi([scatola(x - w / 2, x + w / 2, y - d / 2, y + d / 2, z, z + t), scatola(x - w / 2, x + w / 2, y - d / 2, y - d / 2 + t, z, z + h),
                        scatola(x - w / 2, x + w / 2, y + d / 2 - t, y + d / 2, z, z + h), scatola(x - w / 2, x - w / 2 + t, y - d / 2, y + d / 2, z, z + h),
                        scatola(x + w / 2 - t, x + w / 2, y - d / 2, y + d / 2, z, z + h)]), 0, vox=0.002, smusso=0.002, extra=legno_colore(760, Z0)); unisci(nome, *sotto)
    a = math.radians(100); cop = scatola(-w / 2, w / 2, -d, 0, 0, t)
    legno_(nome + "_coperchio", muovi(cop, rot_x(a), (x, y + d / 2, z + h)), 0, vox=0.002, smusso=0.002, extra=legno_colore(761, Z0)); unisci(nome + "_coperchio", nome)
    ferro(nome + "_bandelle", fondi([scatola(x + sx * 0.07 - 0.008, x + sx * 0.07 + 0.008, y + d / 2 - 0.002, y + d / 2 + 0.003, z + h - 0.05, z + h + 0.004) for sx in (-1, 1)]), vox=0.0012, sotto=[nome])
    ferro(nome + "_toppa", scatola(x - 0.015, x + 0.015, y - d / 2 - 0.003, y - d / 2 + 0.001, z + h - 0.04, z + h - 0.006), vox=0.0012, sotto=[nome])
    rg = np.random.default_rng(SEME_P + 762); bms = []
    for k in range(int(12 + 10 * rg.random())):
        cx, cy = x + rg.uniform(-w / 2 + 0.025, w / 2 - 0.025), y + rg.uniform(-d / 2 + 0.025, d / 2 - 0.025); cz = z + t + 0.002 + 0.0022 * (k // 6)
        bms.append(muovi(rivolta([(0.001, 0), (0.011, 0), (0.011, 0.0016), (0.001, 0.0016)], 14), rot_x(rg.uniform(-0.25, 0.25)), (cx, cy, cz)))
    oggetto(nome + "_monete", fondi(bms), np.asarray(BRO["chiaro"]) * 0.9, vox=0.0012, sotto=[nome],
            extra=lambda P, N, c: mescola(c, smooth(0.4, 0.8, rumore(P, 50, 2, 763)), np.array([0.75, 0.75, 0.72]), 0.5))
def sgabello(nome, x, y):
    zs = Z0 + 0.5; r = 0.17
    legno_(nome, muovi(rivolta([(0.001, -0.04), (r, -0.04), (r + 0.004, -0.02), (r, 0), (0.001, 0)], 28), None, (x, y, zs)), 2, vox=0.003, extra=legno_colore(770))
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.3; xa, ya = x + 0.09 * math.cos(a), y + 0.09 * math.sin(a); xb, yb = x + 0.18 * math.cos(a), y + 0.18 * math.sin(a)
        g = legno_(f"{nome}_gamba_{k + 1}", asta([(xb, yb, zq(xb, yb) - 0.02), (xa, ya, zs - 0.03)], 0.04, 0.04, 0.035, 0.035, tondo=True, n_t=10), 2, vox=0.0025, extra=legno_colore(771 + k))
        unisci(g, nome); impronta(f"impronta_{nome}_{k + 1}", xb, yb, 0.045, 0.045, g)

# ================================================================ MISURE MURATE
def misure_murate(xc, YM):
    """Sbarre di ferro della canna e del braccio murate nella parete coi piombi, e una lapide col mattone e il coppo
    campione e il piede, incisi; croci incise ai capi."""
    yf = YM - 0.005; nomi = []
    Lc = 2.2 + 0.25 * RR.random(); Lb = 0.6 + 0.08 * RR.random(); zc = Z0 + 1.7 + 0.1 * RR.random(); zb = zc - 0.3
    def sbarra(nome, x0, x1, z):
        # il piombo riempie il foro nel muro (tassello) e si spiana a disco sulla faccia: prima stava 3 mm davanti (seme 610)
        bms = [scatola(x0, x1, yf - 0.012, yf, z - 0.018, z + 0.018)]
        for x in (x0, x1): bms.append(scatola(x - 0.009, x + 0.009, yf - 0.012, yf + 0.06, z - 0.018, z + 0.018))
        ferro(nome, fondi(bms), vox=0.0015, sotto=["muro_palazzo"]); RUGGINI.append(((x0 + x1) / 2, yf, z - 0.02, x1 - x0))
        for k, x in enumerate((x0, x1)):
            oggetto(f"{nome}_piombo_{k + 1}", muovi(rivolta([(0.001, -0.05), (0.012, -0.05), (0.012, 0), (0.032, 0), (0.028, 0.004), (0.001, 0.005)], 18), rot_x(math.pi / 2), (x, yf + 0.007, z)), TIN["piombo_ossidato"], vox=0.0015, sotto=[nome, "muro_palazzo"])
        return nome
    sbarra("canna", xc - Lc / 2, xc + Lc / 2, zc); sbarra("braccio_misura", xc - Lc / 2, xc - Lc / 2 + Lb, zb)
    # lapide
    lx0, lx1, lz0, lz1 = xc - Lc / 2 + Lb + 0.25, xc + Lc / 2, Z0 + 0.95, zb + 0.06
    def incisi(P, N):
        dav = N[:, 1] < -0.6; u = P[:, 0]; v = P[:, 2]; g = 0.004
        mat = np.abs(np.maximum(np.abs(u - (lx0 + 0.25)) - 0.14, np.abs(v - (lz0 + 0.2)) - 0.07)) < g             # mattone 28 × 14 cm
        cu = u - (lx0 + 0.62); cv = v - (lz0 + 0.12); ww = 0.09 + 0.03 * (cv / 0.26).clip(0, 1)
        cop = ((np.abs(np.abs(cu) - ww) < g) & (cv > 0) & (cv < 0.26)) | ((np.abs(cv) < g) & (np.abs(cu) < 0.09)) | ((np.abs(cv - 0.26) < g) & (np.abs(cu) < 0.12))
        pie = (np.abs(v - (lz1 - 0.07)) < g) & (u > lx0 + 0.08) & (u < lx0 + 0.38)
        croci = np.zeros(len(P), bool)
        for (cx_, cz_) in ((lx0 + 0.08, lz1 - 0.07), (lx0 + 0.38, lz1 - 0.07)):
            croci |= ((np.abs(u - cx_) < g) & (np.abs(v - cz_) < 0.025)) | ((np.abs(v - cz_) < g) & (np.abs(u - cx_) < 0.025))
        corn = np.abs(np.maximum(np.abs(u - (lx0 + lx1) / 2) - ((lx1 - lx0) / 2 - 0.03), np.abs(v - (lz0 + lz1) / 2) - ((lz1 - lz0) / 2 - 0.03))) < g
        return P - N * (0.004 * dav * (mat | cop | pie | croci | corn))[:, None] + N * (0.0025 * rumore(P, 18, 3, 801))[:, None]
    oggetto("lapide_misure", scatola(lx0, lx1, yf - 0.025, yf + 0.04, lz0, lz1), PIE[2 % len(PIE)], vox=0.0025, smusso=0.006, extra=pietra_colore(PIE[2 % len(PIE)], 802), locale=incisi, sotto=["muro_palazzo"])
    # croci incise sulla parete ai capi delle sbarre (sopra), segno del comune che ha fissato la misura
    ingombro(xc - Lc / 2, xc + Lc / 2, YM - 0.4, YM)
    difetto("misure_murate", f"canna di ferro lunga {Lc:.2f} m e braccio di {Lb:.2f} m murati coi piombi a {zc - Z0:.2f} e {zb - Z0:.2f} m; lapide col mattone e il coppo campione e il piede incisi",
            "tipo «misure murate» della scheda")
    return [(xc, YM - 0.5, Z0, ["suolo"])]

# ================================================================ LOGGIA E MURO
def coppi(x0, x1, ya, yb, za, zb, nome, sotto):
    """Falda di coppi fra la gronda (ya, za) e il colmo (yb, zb): canali e coppi a file lungo la falda, corsi sfalsati che
    sporgono a ogni coppo, tinta per coppo, muschio e licheni verso la gronda."""
    LC = 0.4; PC = 0.17
    xs = np.arange(x0, x1 + 1e-6, 0.012); ss = np.arange(0, 1 + 1e-6, 0.012 / math.hypot(yb - ya, zb - za))
    Ls = math.hypot(yb - ya, zb - za); dy, dz = (yb - ya) / Ls, (zb - za) / Ls; nz = np.array([0, -dz, dy])
    def h(X, S):
        u = (X - x0) / PC; fila = np.floor(u); f = u - fila - 0.5
        s_m = S * Ls; corso = np.floor(s_m / LC + 0.5 * (fila % 2)); g = s_m / LC + 0.5 * (fila % 2) - corso
        coppo = (fila % 2 == 0)
        prof = np.where(coppo, 0.045 * np.sqrt(np.clip(1 - (2 * f) ** 2, 0, 1)), -0.01 * np.cos(math.pi * f))
        return prof + 0.012 * (1 - g) * coppo
    U, Sg = np.meshgrid(xs, ss, indexing="ij"); Hh = h(U, Sg); bm = bmesh.new()
    VV = [[bm.verts.new((float(U[i, j]), float(ya + Sg[i, j] * (yb - ya) + Hh[i, j] * nz[1]), float(za + Sg[i, j] * (zb - za) + Hh[i, j] * nz[2]))) for j in range(len(ss))] for i in range(len(xs))]
    for i in range(len(xs) - 1):
        for j in range(len(ss) - 1): bm.faces.new((VV[i][j], VV[i + 1][j], VV[i + 1][j + 1], VV[i][j + 1]))
    bm.normal_update()
    def col(P, N, c):
        s = ((P[:, 1] - ya) * dy + (P[:, 2] - za) * dz); fila = np.floor((P[:, 0] - x0) / PC); corso = np.floor(s / LC + 0.5 * (fila % 2))
        t = h01((fila * 131 + corso * 17).astype(int), 7)
        cc = mescola(c, t, TIN["coppo_pesa_scuro"], 0.5) * (1 + 0.1 * rumore(P, 40, 2, 811))[:, None]
        if KC > 0.5:
            m = smooth(0.3, 0.8, rumore(P, 4, 3, 812)) * smooth(Ls * 0.6, 0.0, s) * (h(P[:, 0], s / Ls) < 0.01)
            cc = mescola(cc, m, TIN["lichene_verde"], 0.6)
        return cc
    oggetto(nome, bm, TIN["coppo_pesa"], vox=0.004, foglio=0.012, extra=col)
    if sotto: unisci(nome, *sotto)
def loggia():
    """Loggia aperta di travi: pali su plinti di pietra con le saette, architravi, tetto a capanna o a una falda di coppi."""
    x0, x1, y0, y1 = INS[0] - 0.55, INS[1] + 0.55, INS[2] - 0.6, INS[3] + 0.55
    if x1 - x0 < 3.0: c = (x0 + x1) / 2; x0, x1 = c - 1.5, c + 1.5
    if y1 - y0 < 2.6: c = (y0 + y1) / 2; y0, y1 = c - 1.3, c + 1.3
    LOGGIA_EXT[:] = [x0 - 0.3, x1 + 0.3, y0 - 0.3, y1 + 0.3]
    HL = max(HLG, (HA + 0.5) if APPESA else HLG); zt = Z0 + HL
    npx = 2 if x1 - x0 < 4.5 else 3; pali = []
    xs = np.linspace(x0, x1, npx)
    if MEZZO:                                       # un palo di mezzo vicino allo strumento si allinea alla sua catena
        for k in range(1, npx - 1):
            if abs(xs[k] - MEZZO[0]) < 0.3: xs[k] = MEZZO[0]
    for j, y in enumerate((y0, y1)):
        for k, x in enumerate(xs):
            zp = zq(x, y); nmp = f"plinto_loggia_{j + 1}_{k + 1}"
            oggetto(nmp, scatola(x - 0.15, x + 0.15, y - 0.15, y + 0.15, zp - 0.05, zp + 0.16), PIE[1], vox=0.005, smusso=0.012, extra=pietra_colore(PIE[1], 820 + k + 3 * j), locale=pietra_loc(830 + k))
            impronta(f"impronta_{nmp}", x, y, 0.19, 0.19, nmp)
            nm = legno_(f"palo_loggia_{j + 1}_{k + 1}", asta([(x, y, zp + 0.15), (x, y, zt + 0.01)], 0.16, 0.16), 2, vox=0.005, extra=legno_colore(840 + k + 3 * j), locale=spacchi(840 + k + 3 * j))
            unisci(nm, nmp); pali.append(nm)
            for sx in (-1, 1):
                if (k == 0 and sx < 0) or (k == npx - 1 and sx > 0): continue
                s = legno_(f"saetta_loggia_{j + 1}_{k + 1}_{'a' if sx < 0 else 'b'}", asta([(x + sx * 0.06, y, zt - 0.6), (x + sx * 0.55, y, zt + 0.01)], 0.1, 0.1), 0, vox=0.004, extra=legno_colore(850 + k))
                unisci(s, nm, f"architrave_{j + 1}")
        legno_(f"architrave_{j + 1}", scatola(x0 - 0.25, x1 + 0.25, y - 0.1, y + 0.1, zt, zt + 0.22), 0, vox=0.005, extra=legno_colore(860 + j), locale=spacchi(860 + j, 0))
        unisci(f"architrave_{j + 1}", *[p for p in pali if p.startswith(f"palo_loggia_{j + 1}")])
    capanna = RR.random() < 0.55
    for k, x in enumerate(xs):
        legno_(f"catena_loggia_{k + 1}", scatola(x - 0.09, x + 0.09, y0 - 0.3, y1 + 0.3, zt + 0.22, zt + 0.4), 1, vox=0.005, extra=legno_colore(870 + k))
        unisci(f"catena_loggia_{k + 1}", "architrave_1", "architrave_2")
    if MEZZO:                                       # la catena da cui pende lo strumento
        xm_ = MEZZO[0]; vicina = [k for k, x in enumerate(xs) if abs(x - xm_) < 0.3]   # già allineata sopra
        if vicina: nmz = f"catena_loggia_{vicina[0] + 1}"
        else:
            nmz = legno_("catena_loggia_mezzo", scatola(xm_ - 0.09, xm_ + 0.09, y0 - 0.3, y1 + 0.3, zt + 0.22, zt + 0.4), 1, vox=0.005, extra=legno_colore(877))
            unisci(nmz, "architrave_1", "architrave_2")
        unisci("staffa_loggia", nmz)
    pend = math.radians(24 if capanna else 17); zr = zt + 0.4; tg = math.tan(pend)
    # i travicelli posano sulle radici (dormienti) stese sulle catene sopra le due file di pali,
    # come nelle logge e nelle tettoie vere: la catena sta solo sui pali, la radice corre per tutta la lunghezza
    zR = zr + 0.182                       # asse del travicello sopra la radice di fronte
    def radice(nome, y, zb, zc_):
        legno_(nome, scatola(x0 - 0.45, x1 + 0.45, y - 0.08, y + 0.08, zb, zc_), 0, vox=0.004, extra=legno_colore(886 + len(nome)), locale=spacchi(886 + len(nome), 0))
    if capanna:
        ym = (y0 + y1) / 2; zcl = zR + (ym - y0) * tg; zc = zcl + 0.03
        for k, x in enumerate(xs):
            legno_(f"monaco_{k + 1}", scatola(x - 0.07, x + 0.07, ym - 0.07, ym + 0.07, zr - 0.02, zc - 0.05), 2, vox=0.004, extra=legno_colore(880 + k)); unisci(f"monaco_{k + 1}", f"catena_loggia_{k + 1}")
        legno_("colmo_loggia", scatola(x0 - 0.45, x1 + 0.45, ym - 0.08, ym + 0.08, zc - 0.17, zc - 0.03), 0, vox=0.004, extra=legno_colore(885)); unisci("colmo_loggia", "monaco_*")
        for j, (yr, ya, sgn) in enumerate(((y0, y0 - 0.5, 1), (y1, y1 + 0.5, -1))):
            radice(f"radice_loggia_{j + 1}", yr, zr - 0.006, zr + 0.155); unisci(f"radice_loggia_{j + 1}", "catena_loggia_*")
            za = zR - 0.5 * tg
            for k, x in enumerate(np.arange(x0 - 0.35, x1 + 0.36, 0.55)):
                legno_(f"travicello_{j + 1}_{k + 1}", asta([(x, ya, za), (x, ym - sgn * 0.02, zcl)], 0.07, 0.09), 1, vox=0.004, extra=legno_colore(890 + k))
                unisci(f"travicello_{j + 1}_{k + 1}", "colmo_loggia", f"radice_loggia_{j + 1}")
            coppi(x0 - 0.45, x1 + 0.45, ya, ym, za + 0.10, zc + 0.04, f"coppi_{j + 1}", ["travicello_*"])
    else:
        za = zR - 0.5 * tg; zcl = zR + (y1 - y0 + 0.5) * tg; zc = zcl + 0.03
        z_dietro = zR + (y1 - y0) * tg     # asse del travicello sopra la radice di dietro
        radice("radice_loggia_1", y0, zr - 0.006, zr + 0.155); unisci("radice_loggia_1", "catena_loggia_*")
        # la falda sale verso il dietro: sulle catene, dietro, un ritto per palo regge la radice alta
        for k, x in enumerate(xs):
            legno_(f"ritto_falda_{k + 1}", scatola(x - 0.07, x + 0.07, y1 - 0.07, y1 + 0.07, zr - 0.006, z_dietro - 0.19), 2, vox=0.004, extra=legno_colore(895 + k), locale=spacchi(895 + k))
            unisci(f"ritto_falda_{k + 1}", f"catena_loggia_{k + 1}")
        radice("radice_loggia_2", y1, z_dietro - 0.2, z_dietro - 0.027); unisci("radice_loggia_2", "ritto_falda_*")
        for k, x in enumerate(np.arange(x0 - 0.35, x1 + 0.36, 0.55)):
            legno_(f"travicello_{k + 1}", asta([(x, y0 - 0.5, za), (x, y1 + 0.5, zcl)], 0.07, 0.09), 1, vox=0.004, extra=legno_colore(890 + k))
            unisci(f"travicello_{k + 1}", "radice_loggia_1", "radice_loggia_2")
        coppi(x0 - 0.45, x1 + 0.45, y0 - 0.5, y1 + 0.5, za + 0.10, zc + 0.04, "coppi_1", ["travicello_*"])
    estendi(x0 - 0.9, x1 + 0.9, y0 - 1.0, y1 + 0.9)
    difetto("posto", f"sotto una loggia di {x1 - x0:.1f} × {y1 - y0:.1f} m: pali su plinti, saette, tetto {'a capanna' if capanna else 'a una falda'} di coppi, lastrico di pietra", "posto della scheda delle variabili")
    return zt
def muro(YM, LW=None):
    LW = LW or max(4.4, (INS[1] - INS[0]) + 1.8); HW = 3.8; xm = (INS[0] + INS[1]) / 2 if INS[0] < 1e8 else 0.0
    TM = "pietre" if RR.random() < 0.65 else "mattoni"
    def m_loc(P, N):
        front = N[:, 1] < -0.6
        d, *_ = G.rilievo_muratura(P[:, 0] + 4, P[:, 2], TM, 901, P)
        return P + N * (d * front)[:, None]
    def m_col(P, N, c):
        cc = G.colore_muratura(c, *G.rilievo_muratura(P[:, 0] + 4, P[:, 2], TM, 901, P)[1:], TM, P)
        cc = mescola(cc, smooth(Z0 + 0.5, Z0, P[:, 2] + 0.08 * rumore(P, 6, 3, 902)), TIN["sporco_al_piede"], 0.55)
        return mescola(cc, colature(P), TIN["colatura_ruggine"], 0.7)
    oggetto("muro_palazzo", scatola(xm - LW / 2, xm + LW / 2, YM, YM + 0.5, Z0 - 0.12, Z0 + HW), PIE[0], vox=0.008, locale=m_loc, extra=m_col)
    unisci("muro_palazzo", "suolo"); estendi(xm - LW / 2 - 0.3, xm + LW / 2 + 0.3, EXT[2], YM + 0.6)
    oggetto("zoccolo_palazzo", scatola(xm - LW / 2, xm + LW / 2, YM - 0.12, YM + 0.02, Z0 - 0.05, Z0 + 0.35), PIE[1], vox=0.006, smusso=0.01,
            extra=lambda P, N, c: mescola(G.colore_muratura(c, *G.rilievo_muratura(P[:, 0] * 0.7 + 9, P[:, 2] * 2, "pietre", 903, P)[1:], "pietre", P), smooth(Z0 + 0.3, Z0, P[:, 2]), TIN["sporco_al_piede"], 0.5),
            sotto=["muro_palazzo", "suolo"])
    difetto("muro", f"muro del palazzo in {TM} con lo zoccolo sporco al piede", "posto «contro il muro del palazzo» della scheda")
    return YM

# ================================================================ COSTRUZIONE
XC, YC = 0.0, 0.0; YM = None; PIANI = []
if APPESA:
    zs = Z0 + HA
    if TIPO == "bilancia_grande_appesa":
        campata = (XC - LG / 2, XC + LG / 2); xh = XC
    else:
        a_ = 0.15; campata = (XC - (LS - 2 * a_) / 2 - 0.15, XC + (LS - 2 * a_) / 2 + 0.15); xh = XC - (LS - 2 * a_) / 2 + 0.0
    if SOS == "braccio_murato" and POS == "contro_il_muro_del_palazzo":
        LB = (DP / 2 + 0.5) if TIPO == "bilancia_grande_appesa" else (DP * 0.85 / 2 + 0.45); YM = YC + LB
    hook, sotto_h = sostegno(xh if SOS == "braccio_murato" else (campata[0] + campata[1]) / 2, YC, zs, campata)
    if TIPO == "bilancia_grande_appesa": PIANI = bilancia(hook[0], hook[1], hook[2], sotto_h)
    else: PIANI = stadera(hook[0], hook[1], hook[2], sotto_h)
elif TIPO == "pietra_delle_misure":
    PIANI, INFO_PIETRA = pietra_misure(XC, YC)
elif TIPO == "banco_del_pesatore":
    Lb_, Db_, ZB, ASSI = banco(XC, YC)
    PIANI = bilancina(XC - Lb_ * 0.18, YC + 0.02, ZB)
    cassetta("cassetta_denari", XC + Lb_ * 0.36, YC + Db_ * 0.2, ZB, ["asse_banco_*"])
    sgabello("sgabello", XC - 0.1, YC + Db_ / 2 + 0.38)
    ingombro(XC - Lb_ / 2, XC + Lb_ / 2, YC - Db_ / 2, YC + Db_ / 2 + 0.6)
    difetto("banco", f"banco di tre tavole lungo {Lb_:.2f} m su due cavalletti a {HB:.2f} m, bilancia piccola di {'bronzo' if MET == 'bronzo' else 'ferro'} coi piattini {PIA.replace('_', ' ')}, cassetta dei denari aperta, sgabello del pesatore",
            "tipo «banco del pesatore» della scheda")
else:
    YM = 0.9
if POS == "contro_il_muro_del_palazzo":
    if YM is None: YM = (INS[3] + 0.45) if INS[0] < 1e8 else 0.9
    muro(YM)
    if TIPO == "misure_murate": PIANI = misure_murate(XC, YM)

# ---------------------------------------------------------------- pesi della scheda
def posa_pesi(x, y, z, sotto, larghezza):
    return pesi_serie("pesi", x, y, z, sotto, larghezza=larghezza)
if TIPO == "bilancia_grande_appesa":
    xd, yd, zd, nd = PIANI[1]
    # piatto di tavole: i pesi posano su una o due assi, non su tutte (unisci vuole toccato ogni bersaglio: si passa il gruppo)
    if isinstance(nd, (list, tuple)) and len(nd) > 1: nd = [re.sub(r"_\d+$", "_*", nd[0])]
    if CAR != "niente":                                               # sul piatto di destra i pesi che fanno la tara
        if PES == "serie_a_bicchiere": serie_bicchiere("pesi", xd - DP * 0.12, yd, zd, R.scelta("numero_pesi"), nd, R1=min(0.11, DP * 0.2))
        else: pesi_serie("pesi", xd - DP * 0.34, yd - 0.02, zd, nd, quanti=4, larghezza=DP * 0.6)
    else:                                                             # a riposo i pesi stanno sulla panchetta accanto al sostegno
        xp_, yp_ = XC + 0.1, YC - DP / 2 - 0.45
        legno_("panchetta_pesi", scatola(xp_ - 0.35, xp_ + 0.35, yp_ - 0.13, yp_ + 0.13, Z0 + 0.3, Z0 + 0.34), 0, vox=0.003, extra=legno_colore(910))
        for k, sx in enumerate((-1, 1)):
            legno_(f"piede_panchetta_{k + 1}", scatola(xp_ + sx * 0.3 - 0.025, xp_ + sx * 0.3 + 0.025, yp_ - 0.11, yp_ + 0.11, zq(xp_ + sx * 0.3, yp_) - 0.01, Z0 + 0.305), 2, vox=0.003, extra=legno_colore(911 + k))
            unisci(f"piede_panchetta_{k + 1}", "panchetta_pesi"); impronta(f"impronta_panchetta_{k + 1}", xp_ + sx * 0.3, yp_, 0.04, 0.13, f"piede_panchetta_{k + 1}")
        posa_pesi(xp_ - 0.3, yp_, Z0 + 0.34, ["panchetta_pesi"], 0.58)
    difetto("pesi", {"serie_a_bicchiere": "serie di pesi a bicchiere di bronzo nella custodia col coperchio aperto (Norimberga)", "pesi_a_campana": "pesi di ferro a campana con l'anello, a raddoppio",
                     "pietre_tarate": "pietre tarate col bollo e l'anello piombato, a raddoppio"}[PES] + (" sul piatto di destra" if CAR != "niente" else " sulla panchetta"), "pesi della scheda delle variabili")
elif TIPO == "banco_del_pesatore":
    posa_pesi(XC + 0.02, YC - 0.12, ZB, ["asse_banco_*"], 0.42)
    difetto("pesi", f"{PES.replace('_', ' ')} sul banco accanto alla bilancia", "pesi della scheda delle variabili")
elif TIPO == "stadera_appesa":
    difetto("pesi", "la stadera non ha la serie: il romano prende la forma dei pesi scelti", "coerenza «giogo e pesi» della scheda")

# ---------------------------------------------------------------- carico (dal generatore dei sacchi o delle ceste)
if CAR != "niente" and "carico" in LANCI:
    objs = prendi("carico")
    if objs:
        if TIPO in ("bilancia_grande_appesa", "stadera_appesa"):
            xs_, ys_, zs_, ns_ = PIANI[0]; s, ext = posa_lib(objs, xs_, ys_, zs_, rot=float(RR.uniform(-0.4, 0.4)), larg_max=DP * (0.85 if TIPO == "bilancia_grande_appesa" else 0.72), alto_max=0.9)
            dove_c = "sul piatto di sinistra" if TIPO == "bilancia_grande_appesa" else "sul piatto della stadera"
        elif TIPO == "banco_del_pesatore":
            if CAR == "sacco_sul_piatto":
                xs_, ys_, zs_, ns_ = PIANI[0]; posa_lib(objs, xs_, ys_, zs_, larg_max=0.14, alto_max=0.16); dove_c = "sul piattino della bilancia"
            elif CAR == "cesta_di_merce":
                posa_lib(objs, XC - Lb_ * 0.4, YC - 0.05, ZB, larg_max=0.34, alto_max=0.3); dove_c = "sul banco, in attesa"
            else:
                posa_lib(objs, XC - Lb_ / 2 - 0.55, YC - 0.35, zq(XC - Lb_ / 2 - 0.55, YC - 0.35) - 0.005, rot=0.3, larg_max=1.0); dove_c = "a terra davanti al banco"
                estendi(XC - Lb_ / 2 - 1.2, EXT[1], EXT[2], EXT[3])
        elif TIPO == "pietra_delle_misure":
            xs__, rs__, Zt_, T_, D_ = INFO_PIETRA
            if CAR == "sacco_sul_piatto":
                posa_lib(objs, xs__[0], YC, zq(xs__[0], YC) - 0.005, larg_max=0.38, alto_max=Zt_ - T_ - Z0 - 0.05); dove_c = "sotto lo scarico della conca grande"
            else:
                posa_lib(objs, XC - LPM / 2 - 0.5, YC - 0.25, zq(XC - LPM / 2 - 0.5, YC - 0.25) - 0.005, rot=0.4, larg_max=0.9); dove_c = "a terra accanto alla pietra"
                estendi(XC - LPM / 2 - 1.2, EXT[1], EXT[2], EXT[3])
        else:
            posa_lib(objs, XC + 0.3, YM - 0.55, zq(XC + 0.3, YM - 0.55) - 0.005, rot=0.15, larg_max=0.95); dove_c = "a terra sotto le misure"
        difetto("carico", f"{CAR.replace('_', ' ')} {dove_c} (dal generatore {'delle ceste' if CAR == 'cesta_di_merce' else 'dei sacchi'})", "carico della scheda delle variabili")

# ---------------------------------------------------------------- vicino
if VIC == "sacchi_in_attesa":
    xv = (INS[1] if INS[0] < 1e8 else 0.8) + 0.55; yv = (INS[2] if INS[0] < 1e8 else -0.5) - 0.1; messi = 0
    for k in range(NSAC):
        objs = prendi(f"sacco_attesa_{k + 1}")
        if not objs: continue
        x, y = xv + 0.42 * (k % 3), yv + 0.05 * (k % 2)
        if k == 3: x, y = xv + 0.42, yv + 0.5
        s, ext = posa_lib(objs, x, y, zq(x, y) - 0.005, rot=float(RR.uniform(-0.6, 0.6)), larg_max=0.45 if k < 3 else 0.95)
        messi += 1
    estendi(xv - 0.4, xv + 1.4, yv - 0.6, yv + 1.0)
    difetto("vicino", f"{messi} sacchi in attesa di pesare, accanto (dal generatore dei sacchi)", "vicino della scheda delle variabili")
elif VIC == "botte_e_misure_del_vino":
    xv = (INS[0] if INS[0] < 1e8 else -0.8) - 0.9; yv = (INS[2] if INS[0] < 1e8 else -0.5) + 0.2
    objs = prendi("botte_vino")
    if objs: posa_lib(objs, xv, yv, zq(xv, yv) - 0.005, rot=math.pi / 2 + float(RR.uniform(-0.2, 0.2)), larg_max=1.3)
    # misure del vino: boccali di doghe con due cerchi, la quarta e la mezzetta, e l'imbuto di legno
    for k, (r_, h_) in enumerate(((0.11, 0.26), (0.085, 0.2), (0.065, 0.15))):
        x, y = xv + 0.5 + 0.26 * k, yv - 0.65 + 0.04 * k; zz = zq(x, y) - 0.003; nd = 14; bms = []
        for j in range(nd):
            a0 = 2 * math.pi * j / nd; a1 = 2 * math.pi * (j + 1) / nd - 0.025
            bm = bmesh.new(); vs = []
            for (rr_, zz_) in ((r_, 0.0), (r_ * 0.88, h_)):
                for a in (a0, a1): vs.append(np.array([x + rr_ * math.cos(a), y + rr_ * math.sin(a), zz + zz_]))
            q = vs + [np.array([x, y, 0]) + (v - np.array([x, y, 0])) * np.array([0.86, 0.86, 1]) + np.array([(1 - 0.86) * 0, 0, 0]) for v in vs]
            q = [v if i < 4 else np.array([x + (v[0] - x), y + (v[1] - y), v[2]]) for i, v in enumerate(q)]
            vv = [bm.verts.new(tuple(p)) for p in (q[0], q[1], q[3], q[2], q[4], q[5], q[7], q[6])]
            for fc in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)): bm.faces.new([vv[i] for i in fc])
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bms.append(bm)
        bms.append(muovi(rivolta([(0.001, 0.012), (r_ * 0.86, 0.012), (r_ * 0.86, 0.03), (0.001, 0.03)], 24), None, (x, y, zz)))
        nm = legno_(f"misura_vino_{k + 1}", fondi(bms), 2, vox=0.0025, extra=legno_colore(920 + k))
        impronta(f"impronta_misura_{k + 1}", x, y, r_ + 0.03, r_ + 0.03, nm)
        for j, zf in enumerate((0.04, h_ - 0.035)):
            rr_ = r_ + (r_ * 0.88 - r_) * zf / h_ + 0.0015
            ferro(f"cerchio_misura_{k + 1}_{j + 1}", muovi(rivolta([(rr_, zf - 0.01), (rr_ + 0.0035, zf - 0.01), (rr_ + 0.0035, zf + 0.01), (rr_, zf + 0.01)], 32), None, (x, y, zz)), vox=0.0015, sotto=[nm])
        oggetto(f"vino_misura_{k + 1}", muovi(rivolta([(0.001, h_ - 0.05), (r_ * 0.85 * 0.9, h_ - 0.05), (r_ * 0.85 * 0.9, h_ - 0.04), (0.001, h_ - 0.04)], 24), None, (x, y, zz)), TIN["vino"], vox=0.002, sotto=[nm])
    xi, yi = xv + 0.5, yv - 0.25
    legno_("imbuto", muovi(rivolta([(0.012, 0), (0.02, 0), (0.02, 0.06), (0.13, 0.2), (0.13, 0.215), (0.12, 0.215), (0.012, 0.07)], 28), rot_x(math.radians(100)), (xi, yi, zq(xi, yi) + 0.13)), 2, vox=0.0025, extra=legno_colore(930))
    impronta("impronta_imbuto", xi, yi, 0.16, 0.16, "imbuto")
    estendi(xv - 1.0, xv + 1.4, yv - 1.0, yv + 0.8)
    difetto("vicino", "botte del vino sui cavalletti (dal generatore delle botti), le misure del vino di doghe cerchiate e l'imbuto", "vicino della scheda delle variabili")

# ---------------------------------------------------------------- loggia (dopo lo strumento: ne prende l'ingombro)
if POS == "sotto_la_loggia":
    if INS[0] > 1e8: ingombro(-1, 1, -0.6, 0.6)
    loggia()

# ---------------------------------------------------------------- suolo
xm, xM, ym, yM = EXT
bm = griglia(np.arange(xm, xM + 1e-6, 0.025), np.arange(ym, yM + 1e-6, 0.025), quota)
for f in bm.faces: f.normal_flip()
def colore_suolo(P, N, c):
    X, Y = P[:, 0], P[:, 1]
    if POS == "sotto_la_loggia":
        x0, x1, y0, y1 = LOGGIA_EXT; dentro = (X > x0) & (X < x1) & (Y > y0) & (Y < y1)
        u, v = (X - x0) / 0.42, (Y - y0) / 0.34; iu = np.floor(u); iv = np.floor(v + 0.5 * (iu % 2)); fu = u - iu; fv = v + 0.5 * (iu % 2) - iv
        cell = np.sin(iu * 12.9898 + iv * 78.233) * 43758.5453 % 1; bordo = np.minimum.reduce([fu, 1 - fu, fv, 1 - fv]) * 0.38
        cl = mescola(np.repeat(PIE[0][None, :], len(P), 0), cell, PIE[1], 0.6) * (1 + 0.08 * rumore(P, 30, 2, 941))[:, None]
        cl = mescola(cl, smooth(0.012, 0.0, bordo), TIN["fango"], 0.8)
    u, v = X / 0.105, Y / 0.105; iu = np.floor(u); iv = np.floor(v + 0.5 * (iu % 2)); fu = u - iu - 0.5; fv = v + 0.5 * (iu % 2) - iv - 0.5
    cell = np.sin(iu * 12.9898 + iv * 78.233) * 43758.5453 % 1
    dd = np.hypot(fu * (0.85 + 0.3 * cell), fv * (1.15 - 0.3 * cell)) / (0.42 + 0.05 * cell)
    cc = mescola(c, np.ones(len(P)), TIN["ciottolo"], 0.85); cc = mescola(cc, cell, TIN["ciottolo_scuro"], 0.6)
    cc = mescola(cc, smooth(0.8, 1.0, dd), TIN["fango"], 0.85)
    if POS == "sotto_la_loggia": cc = np.where(dentro[:, None], cl, cc)
    return cc
pezzo("suolo", bm, 0.004, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["ciottolo"], foglio=0.01, extra=colore_suolo)
for nome, x0, x1, y0, y1 in IMPRONTE:
    bm = griglia(np.arange(x0, x1 + 1e-6, 0.0035), np.arange(y0, y1 + 1e-6, 0.0035), lambda X, Y: quota(X, Y) + 0.0008)
    for f in bm.faces: f.normal_flip()
    pezzo(nome, bm, 0.004, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["ciottolo"], foglio=0.004, extra=colore_suolo)
if SPA: difetto("legno", "legno ingrigito, spacchi lungo la vena e dalle teste, piede bagnato", R.dati["segni"]["legno_spaccato"]["motivo"])
if RUG: difetto("ferri", "ferri e catene arrugginiti con le colature rosse sotto", R.dati["segni"]["ferri_arrugginiti"]["motivo"])
if PAT and MET == "bronzo": difetto("bronzo", "bronzo scurito, verde nei solchi, lucido dove si tocca", R.dati["segni"]["patina_bronzo"]["motivo"])
if LUC and TIPO == "pietra_delle_misure": difetto("conche", "conche e piano lisciati e schiariti dall'uso", R.dati["segni"]["conche_lucidate"]["motivo"])
if AMM and PIA == "piatti_di_rame" and TIPO in ("bilancia_grande_appesa", "stadera_appesa"): difetto("piatti", "piatti di rame ammaccati sul fondo e sull'orlo", R.dati["segni"]["piatti_ammaccati"]["motivo"])
if LIC: difetto("superficie", "licheni a rosette sulla pietra e sul legno in basso", R.dati["segni"]["licheni_e_muschio"]["motivo"])
if POS == "piazza_del_mercato": difetto("posto", "in piazza, sull'acciottolato", "posto della scheda delle variabili")
