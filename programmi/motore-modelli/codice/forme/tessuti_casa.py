# Forma della macrocategoria TESSUTI DELLA CASA (lenzuolo, coperta, tovaglia, asciugamano o tovagliolo, panno dipinto al muro,
# arazzo, cortina, cuscino, stuoia o giunchi a terra).
# Struttura minima: un foglio di stoffa con le sue coordinate di stoffa (u lungo la lunghezza, v lungo la larghezza) che cade
# sul suo sostegno con la simulazione di stoffa comune (codice/stoffa.py, parametri per fibra in regole/stoffa.json), oppure
# piegato in pila, arrotolato (stuoia) o imbottito (cuscino). Il sostegno fa parte della scena: letto con pagliericcio,
# tavola, cassa, muro con chiodi, bastone e anelli o pertica, pavimento. Tutto il resto viene dalla scheda delle variabili
# (ricerca-reale/schede-variabili/tessuti_casa.json, mappata in regole/tessuti_casa.json): telo, stato d'uso, orli,
# tessitura, disegno, dove, fibra, tinta. Trame, righe, orli, ricami e stemmi si disegnano nelle coordinate di stoffa,
# così seguono le pieghe. La esegue l'anello «forma» della catena con R, CTX, SEME_P. Asse Z in alto, davanti -Y, muro dietro (+Y).
import bpy, bmesh, math, json, os
import numpy as np
from legno import *
import legno, stoffa
from regole import CARTELLA_REGOLE

def _matd(nome): return json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", nome + ".json"), encoding="utf-8"))
def _mat(nome): return {k: lin(v) for k, v in _matd(nome)["colori"].items()}
TIN = _mat("tinte-contenuti_e_segni"); FER = _mat("metallo-ferro_battuto")
TER_B = [lin(t) for t in _matd("terra-battuta-bruna")["tinte"]]
FERRO = FER.get("ferro", TIN["piombo"])

TELO = R.scheda("telo") or "lenzuolo"; STATO = R.scheda("stato_d_uso") or "steso_in_uso"; ORLI = R.scheda("orli") or "orlo_semplice"
TESS = R.scheda("tessitura") or "tela"; DIS = R.scheda("disegno") or "tinta_unita"; DOVE = R.scheda("dove") or "letto"
FIB = R.scheda("fibra") or "lino"; TINTA = R.scheda("tinta") or "naturale_grezzo"
LUS = R.lusso if R.lusso is not None else 0.3
_var = R.registro.get("variabili", {})
def non_si_applica(g, perche):
    if g in _var: _var[g]["stato"] = f"non si applica: {perche}"
RR = R.caso("tessuti")
def mixv(c, m, col, f=1.0):
    """Come mescola, ma col colore di arrivo anche per vertice."""
    m = np.asarray(m, float)[:, None] * f; return c * (1 - m) + np.asarray(col) * m

# ---------------------------------------------------------------- coerenze che la scelta del master può aver scavalcato
STUOIA = TELO == "stuoia_o_giunchi_a_terra"
if STUOIA:
    if STATO == "appeso_ad_asciugare": DOVE_OK = ("muro",)
    else: DOVE_OK = ("pavimento",)
    if DOVE not in DOVE_OK: non_si_applica("dove", "la stuoia sta a terra (o battuta, appesa al muro)"); DOVE = DOVE_OK[0]
    non_si_applica("fibra", "la stuoia è di giunchi");
    if ORLI != "orlo_semplice": non_si_applica("orli", "la stuoia ha il bordo legato"); ORLI = "orlo_semplice"
    if DIS in ("ricamato", "stemma", "dipinto_o_stampato"): non_si_applica("disegno", "nella stuoia il disegno è nell'intreccio"); DIS = "tinta_unita"
    if TINTA == "sbiancato": non_si_applica("tinta", "i giunchi non si sbiancano"); TINTA = "naturale_grezzo"
if TELO in ("panno_dipinto_al_muro", "arazzo"):
    if STATO == "appeso_ad_asciugare": non_si_applica("stato_d_uso", "un panno da parete non si stende ad asciugare"); STATO = "steso_in_uso"
    if STATO == "piegato" and DOVE != "cassa": DOVE = "cassa"
    if STATO == "steso_in_uso" and DOVE != "muro": non_si_applica("dove", "il panno da parete sta appeso al muro"); DOVE = "muro"
    if TELO == "arazzo" and FIB in ("canapa", "lino"): non_si_applica("fibra", "l'arazzo è di lana (o seta)"); FIB = "lana"
    if TELO == "panno_dipinto_al_muro" and FIB in ("lana", "seta"): non_si_applica("fibra", "il panno si dipinge su tela di lino"); FIB = "lino"
    if TELO == "panno_dipinto_al_muro" and DIS in ("tinta_unita", "righe_colorate_ai_capi"): non_si_applica("disegno", "il panno dipinto è dipinto"); DIS = "dipinto_o_stampato"
if TELO == "tovaglia" and DOVE in ("letto", "pavimento"): non_si_applica("dove", "la tovaglia sta sulla tavola"); DOVE = "tavola"
if TELO == "lenzuolo" and DOVE in ("tavola", "pavimento", "muro") and STATO != "appeso_ad_asciugare": non_si_applica("dove", "il lenzuolo sta sul letto"); DOVE = "letto"
if TELO in ("lenzuolo", "asciugamano_o_tovagliolo") and FIB == "lana": non_si_applica("fibra", "di lino o canapa"); FIB = "lino"
if TELO == "coperta" and DOVE == "tavola": non_si_applica("dove", "la coperta sta sul letto"); DOVE = "letto"
if TELO == "coperta" and FIB == "seta": non_si_applica("fibra", "coperta di lana"); FIB = "lana"
if TELO == "asciugamano_o_tovagliolo" and DOVE in ("letto", "pavimento"): non_si_applica("dove", "sta sulla tavola o appeso"); DOVE = "tavola" if STATO != "appeso_ad_asciugare" else "muro"
if TELO == "cortina":
    if STATO == "appeso_ad_asciugare": non_si_applica("stato_d_uso", "la cortina sta appesa al suo bastone"); STATO = "steso_in_uso"
    if STATO == "piegato": DOVE = "cassa"
    elif DOVE not in ("letto", "muro"): non_si_applica("dove", "la cortina sta attorno al letto o alla porta"); DOVE = "letto" if LUS >= 0.4 else "muro"
if TELO == "cuscino":
    if STATO != "steso_in_uso": non_si_applica("stato_d_uso", "il cuscino è imbottito, non si piega"); STATO = "steso_in_uso"
    if DOVE in ("tavola", "muro"): non_si_applica("dove", "il cuscino sta sul letto, sulla cassa o a terra"); DOVE = "cassa"
if STATO == "appeso_ad_asciugare" and DOVE in ("tavola", "pavimento"): non_si_applica("dove", "si stende sulla pertica al muro"); DOVE = "muro"
if STATO == "piegato" and DOVE == "muro": non_si_applica("dove", "piegato sta nella cassa o sulla tavola"); DOVE = "cassa"
if STATO == "piegato" and DOVE == "pavimento" and not STUOIA: non_si_applica("dove", "i panni piegati stanno sulla cassa"); DOVE = "cassa"
if DIS == "stemma" and FIB == "canapa": non_si_applica("fibra", "lo stemma va su lino, lana o seta"); FIB = "lino"
if TELO == "cuscino" and DOVE == "pavimento" and LUS < 0.25: pass

CONS = R.segno("consumato_agli_orli"); MACC = R.segno("macchie"); RAMM = R.segno("rammendi"); SBIAD = R.segno("sbiadito")
MAT_S = {"seta": "seta", "lino": "lino", "canapa": "canapa", "lana": "lana_fine"}[FIB]
if TELO == "coperta" and FIB == "lana": MAT_S = "lana"
if TELO == "arazzo": MAT_S = "lana"
if STUOIA: MAT_S = "stuoia"
SPESS = stoffa.MATERIALI[MAT_S]["spessore"]

# ---------------------------------------------------------------- colori della fibra e della tinta
def colore_fibra():
    if STUOIA: return TIN["giunco_secco"]
    nat = {"canapa": TIN["canapa"], "lino": TIN["lino_grezzo"], "lana": TIN["lana_grezza"], "seta": TIN["seta_avorio"]}[FIB]
    if TINTA == "naturale_grezzo": return nat
    if TINTA == "sbiancato": return {"canapa": TIN["canapa_sbiancata"], "lino": TIN["lino_sbiancato"], "lana": TIN["lana_chiara"], "seta": TIN["seta_avorio"] * 1.05}[FIB]
    poveri = ["guado_sbiadito", "robbia", "bruno_noce", "verde_erba", "giallo_reseda"]; ricchi = ["grana_scarlatta", "guado", "verde_scuro", "morello"]
    pool = ricchi if LUS >= 0.5 or FIB == "seta" else (poveri if LUS < 0.3 else poveri[:3] + ricchi[:2])
    k = str(RR.choice(pool)); R.registro.setdefault("scelte", {})["tinta_colore"] = k
    return TIN[k] * (0.92 if FIB == "canapa" else 1.0)
BASE = colore_fibra()
ACCENTO = TIN["blu_perugia"] if (TINTA != "tinto" or BASE[2] < BASE[0]) else TIN["grana_scarlatta"]
if LUS >= 0.55: FILO = TIN["oro_filato"]
else: FILO = TIN["robbia"] if BASE[0] < 0.4 or BASE[2] > BASE[0] else TIN["guado"]

# ---------------------------------------------------------------- costruttori comuni
def scatola(x0, x1, y0, y1, z0, z1): return prisma([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1)
def rot(asse, a):
    c, s = math.cos(a), math.sin(a)
    if asse == "x": return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
    if asse == "y": return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
def tubo_in(bm, pts, r, giri=8, chiudi=True):
    pts = np.asarray(pts, float); tg = np.gradient(pts, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None] + 1e-12
    up = np.array([0.0, 0.0, 1.0]); an = []; rr = np.broadcast_to(np.asarray(r, float), (len(pts),))
    for p, t, r_ in zip(pts, tg, rr):
        a = np.cross(t, up if abs(t[2]) < 0.9 else np.array([1.0, 0, 0])); a /= np.linalg.norm(a); b = np.cross(t, a)
        an.append([bm.verts.new(tuple(p + r_ * (math.cos(f) * a + math.sin(f) * b))) for f in np.linspace(0, 2 * math.pi, giri, endpoint=False)])
    for i in range(len(an) - 1):
        for j in range(giri): bm.faces.new((an[i][j], an[i][(j + 1) % giri], an[i + 1][(j + 1) % giri], an[i + 1][j]))
    if chiudi: bm.faces.new(an[0][::-1]); bm.faces.new(an[-1])
    return bm
def tubo(pts, r, giri=8, chiudi=True):
    bm = tubo_in(bmesh.new(), pts, r, giri, chiudi); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm
def fitto(pts, passo=0.004):
    pts = np.asarray(pts, float); Ls = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    s = np.linspace(0, Ls[-1], max(2, int(Ls[-1] / passo) + 1)); return np.c_[[np.interp(s, Ls, pts[:, i]) for i in range(3)]].T
def griglia_pts(P, chiudi_j=False):
    bm = bmesh.new(); ni, nj = P.shape[:2]
    V = [[bm.verts.new(tuple(map(float, P[i, j]))) for j in range(nj)] for i in range(ni)]
    for i in range(ni - 1):
        for j in range(nj - (0 if chiudi_j else 1)): bm.faces.new((V[i][j], V[i + 1][j], V[i + 1][(j + 1) % nj], V[i][(j + 1) % nj]))
    bm.normal_update(); return bm
def su(bm):
    if next(iter(bm.faces)).normal[2] < 0:
        for f in bm.faces: f.normal_flip()
    return bm
def cilindro(p0, p1, r, lati=16):
    return tubo(fitto([p0, p1], 0.01), r, lati)

SOST = []           # maglie su cui cade la stoffa (copiate prima che pezzo le liberi)
def sost(bm, urta=True):
    if urta: SOST.append(stoffa.arrays(bm))
    return bm
def legno_(nome, bm, vox=0.004, asse=0, smusso=0.003, extra=None, urta=True):
    pezzo(nome, sost(bm, urta), vox, asse, smusso=smusso, spigoli=0.0012, extra=extra)
def ogg(nome, bm, vox, colore, extra=None, foglio=None, materia="oggetto", urta=True):
    pezzo(nome, sost(bm, urta), vox, 2, smusso=0.0, spigoli=0.0, materia=materia, colore=colore, extra=extra, foglio=foglio)
def ferro(nome, bm, vox=0.002, urta=True):
    ogg(nome, bm, vox, FERRO, materia="metallo", urta=urta)

# ---------------------------------------------------------------- pavimento e muro (fogli radi + impronte fitte dove si appoggia)
IMPR_P, IMPR_M = [], []
def impronta_pav(nome, cx, cy, rx, ry, *parti):
    rx, ry = max(rx, 0.03), max(ry, 0.03)
    IMPR_P.append((nome, cx - rx, cx + rx, cy - ry, cy + ry)); unisci(nome, "pavimento")
    for p in parti: unisci(p, nome)
def impronta_muro(nome, cx, cz, rx, rz, *parti):
    rx, rz = max(rx, 0.03), max(rz, 0.03)
    IMPR_M.append((nome, cx - rx, cx + rx, cz - rz, cz + rz)); unisci(nome, "muro")
    for p in parti: unisci(p, nome)
YW = 0.6                         # piano del muro (lo fissa la scena)
PIANO_PAV = [(np.array([[-4, -4, 0], [4, -4, 0], [4, 4, 0], [-4, 4, 0]], float), [(0, 1, 2, 3)])]
def piano_muro(): return (np.array([[-4, YW, -0.1], [4, YW, -0.1], [4, YW, 3.5], [-4, YW, 3.5]], float), [(0, 1, 2, 3)])

# ---------------------------------------------------------------- arredi di sostegno (semplici ma veri: assi, montanti, ferri)
LEGNO_A = None
def piede(nome, x, y, s, h):
    legno_(nome, scatola(x - s / 2, x + s / 2, y - s / 2, y + s / 2, 0.0, h), asse=2)
    impronta_pav(f"impronta_{nome}", x, y, s / 2 + 0.01, s / 2 + 0.01, nome)

def letto(cortine=False, spalliera_piedi=False):
    """Letto a cassa con montanti, sponde, doghe su listelli e pagliericcio; testa al muro (+Y)."""
    global BW, BL, ZM, YH, YF
    BW = 0.95 if LUS < 0.3 else (1.2 if LUS < 0.6 else 1.45); BL = 2.0
    YH, YF = BL / 2, -BL / 2; s = 0.075; hp = 2.0 if cortine else 0.5; hh = 2.0 if cortine else 1.0
    for nome, x, y, h in (("montante_piedi_sx", -BW / 2, YF, hp), ("montante_piedi_dx", BW / 2, YF, hp),
                          ("montante_testa_sx", -BW / 2, YH, hh), ("montante_testa_dx", BW / 2, YH, hh)):
        piede(nome, x, y, s, h)
    for lato, x in (("sx", -BW / 2), ("dx", BW / 2)):
        legno_(f"sponda_{lato}", scatola(x - 0.022, x + 0.022, YF + s / 2 - 0.006, YH - s / 2 + 0.006, 0.22, 0.40), asse=1)
        unisci(f"sponda_{lato}", f"montante_piedi_{lato}", f"montante_testa_{lato}")
        xi = x + (0.022 + 0.011) * (1 if x < 0 else -1)
        legno_(f"listello_{lato}", scatola(xi - 0.012, xi + 0.012, YF + 0.05, YH - 0.05, 0.255, 0.28), asse=1, smusso=0.0015)
        unisci(f"listello_{lato}", f"sponda_{lato}")
    for nome, y in (("traversa_piedi", YF), ("traversa_testa", YH)):
        legno_(nome, scatola(-BW / 2 + s / 2 - 0.006, BW / 2 - s / 2 + 0.006, y - 0.022, y + 0.022, 0.22, 0.40), asse=0)
        unisci(nome, *(["montante_piedi_*"] if y < 0 else ["montante_testa_*"]))
    nd = 7; yy = np.linspace(YF + 0.14, YH - 0.14, nd)
    for k, y in enumerate(yy):
        legno_(f"doga_{k + 1}", scatola(-BW / 2 + 0.024, BW / 2 - 0.024, y - 0.05, y + 0.05, 0.279, 0.299), asse=0, smusso=0.0015)
        unisci(f"doga_{k + 1}", "listello_*")
    # testata ad assi orizzontali fra i montanti di testa
    for k in range(3):
        z0 = 0.46 + k * 0.17
        legno_(f"testata_{k + 1}", scatola(-BW / 2 + s / 2 - 0.006, BW / 2 - s / 2 + 0.006, YH - 0.016, YH + 0.016, z0, z0 + 0.15), asse=0)
        unisci(f"testata_{k + 1}", "montante_testa_*")
    if spalliera_piedi:
        legno_("spalliera_piedi", scatola(-BW / 2 + s / 2 - 0.006, BW / 2 - s / 2 + 0.006, YF - 0.016, YF + 0.016, 0.42, 0.62), asse=0)
        unisci("spalliera_piedi", "montante_piedi_*")
    if cortine:      # cielo del letto: traverse in alto fra i montanti
        for nome, a, b in (("cielo_sx", (-BW / 2, YF), (-BW / 2, YH)), ("cielo_dx", (BW / 2, YF), (BW / 2, YH)),
                           ("cielo_piedi", (-BW / 2, YF), (BW / 2, YF)), ("cielo_testa", (-BW / 2, YH), (BW / 2, YH))):
            if a[0] == b[0]: bm = scatola(a[0] - 0.02, a[0] + 0.02, a[1] + s / 2 - 0.006, b[1] - s / 2 + 0.006, 1.86, 1.94)
            else: bm = scatola(a[0] + s / 2 - 0.006, b[0] - s / 2 + 0.006, a[1] - 0.02, a[1] + 0.02, 1.86, 1.94)
            legno_(nome, bm, asse=1 if a[0] == b[0] else 0)
        unisci("cielo_sx", "montante_piedi_sx", "montante_testa_sx"); unisci("cielo_dx", "montante_piedi_dx", "montante_testa_dx")
        unisci("cielo_piedi", "montante_piedi_*"); unisci("cielo_testa", "montante_testa_*")
    # pagliericcio: sacco di tela grossa pieno di paglia, gonfio e bitorzoluto, più basso dove si dorme (USU-X07)
    lx, ly, h = BW - 0.06, BL - 0.1, 0.17 if LUS < 0.5 else 0.2
    ZM = 0.299 + h
    n_u, n_v = int(lx / 0.02) + 1, int(ly / 0.02) + 1
    th = np.linspace(-math.pi, math.pi, 4 * (n_u + n_v), endpoint=False); ca, sa = np.cos(th), np.sin(th)
    se = lambda c, e: np.sign(c) * np.abs(c) ** e
    rg = np.random.default_rng(int(RR.integers(1, 10 ** 9)))
    an = []
    ph = np.linspace(-math.pi / 2, math.pi / 2, 15)
    for p in ph:
        cp, sp = math.cos(p), math.sin(p)
        x = lx / 2 * se(cp, 0.22) * se(ca, 0.18); y = ly / 2 * se(cp, 0.22) * se(sa, 0.18); z = h / 2 * se(sp, 0.35)
        an.append(np.c_[x, y, np.full_like(x, z + h / 2 + 0.299)])
    A = np.array(an)                                   # (15, n, 3)
    # bozzi della paglia e conca dove si dorme
    from scipy.ndimage import gaussian_filter
    Pf = A.reshape(-1, 3); top = (Pf[:, 2] - 0.299) / h
    bozzi = rumore(Pf * [1, 1, 0], 9, 3, int(rg.integers(1, 999))) * 0.012 + rumore(Pf * [1, 1, 0], 22, 2, int(rg.integers(1, 999))) * 0.004
    conca = -0.035 * np.exp(-((Pf[:, 0] / (lx * 0.35)) ** 2 + ((Pf[:, 1] + 0.05) / (ly * 0.38)) ** 2)) * smooth(0.5, 1.0, top)
    Pf[:, 2] += (bozzi * smooth(0.25, 0.9, top) + conca)
    A = Pf.reshape(A.shape)
    bm = bmesh.new(); V = [[bm.verts.new(tuple(map(float, A[i, j]))) for j in range(A.shape[1])] for i in range(A.shape[0])]
    n = A.shape[1]
    for i in range(A.shape[0] - 1):
        for j in range(n): bm.faces.new((V[i][j], V[i][(j + 1) % n], V[i + 1][(j + 1) % n], V[i + 1][j]))
    bm.faces.new([V[0][j] for j in range(n)][::-1]); bm.faces.new([V[-1][j] for j in range(n)])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.002); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    def colp(P, N, c):
        c = mixv(c, np.ones(len(P)), TIN["ticchio_pagliericcio"], 0.9)
        rig = smooth(0.32, 0.4, np.abs(((P[:, 0] / 0.05) % 1) - 0.5)) * (LUS >= 0.35)
        c = mixv(c, rig, TIN["guado_sbiadito"], 0.35)
        c = mixv(c, smooth(0.6, 0.9, rumore(P, 14, 3, 301)), TIN["paglia"], 0.25)
        return c
    ogg("pagliericcio", bm, 0.005, TIN["ticchio_pagliericcio"], extra=colp, materia="tessuto")
    unisci("pagliericcio", "doga_*")

def tavola():
    """Tavola con piano a tre assi, grembiale e quattro gambe; lungo X, davanti -Y."""
    global TL, TW, ZT
    TL = float(RR.uniform(1.3, 1.8)) if LUS < 0.5 else float(RR.uniform(1.7, 2.1)); TW = float(RR.uniform(0.72, 0.84)); ZT = 0.76
    nb = 3; w = TW / nb
    for k in range(nb):
        y0 = -TW / 2 + k * w + 0.0015; y1 = y0 + w - 0.003
        legno_(f"piano_asse_{k + 1}", scatola(-TL / 2, TL / 2, y0, y1, ZT - 0.035, ZT), asse=0)
    ins = 0.07; s = 0.06; hz = ZT - 0.035
    for nome, x, y in (("gamba_1", -TL / 2 + ins, -TW / 2 + ins), ("gamba_2", TL / 2 - ins, -TW / 2 + ins),
                       ("gamba_3", -TL / 2 + ins, TW / 2 - ins), ("gamba_4", TL / 2 - ins, TW / 2 - ins)):
        piede(nome, x, y, s, hz + 0.002); unisci(nome, "piano_asse_*")
    for nome, bm, a in (("grembiale_davanti", scatola(-TL / 2 + ins + s / 2 - 0.004, TL / 2 - ins - s / 2 + 0.004, -TW / 2 + ins - 0.012, -TW / 2 + ins + 0.008, hz - 0.11, hz + 0.001), 0),
                        ("grembiale_dietro", scatola(-TL / 2 + ins + s / 2 - 0.004, TL / 2 - ins - s / 2 + 0.004, TW / 2 - ins - 0.008, TW / 2 - ins + 0.012, hz - 0.11, hz + 0.001), 0),
                        ("grembiale_sx", scatola(-TL / 2 + ins - 0.012, -TL / 2 + ins + 0.008, -TW / 2 + ins + s / 2 - 0.004, TW / 2 - ins - s / 2 + 0.004, hz - 0.11, hz + 0.001), 1),
                        ("grembiale_dx", scatola(TL / 2 - ins - 0.008, TL / 2 - ins + 0.012, -TW / 2 + ins + s / 2 - 0.004, TW / 2 - ins - s / 2 + 0.004, hz - 0.11, hz + 0.001), 1)):
        legno_(nome, bm, asse=a); unisci(nome, "gamba_*", "piano_asse_*")

def cassa(aperta=False):
    """Cassa ad assi con fianchi che fanno da piedi, coperchio con regoli e due bandelle di ferro; schiena al muro."""
    global CL, CD, CH, ZC
    CL = float(RR.uniform(0.95, 1.25)); CD = float(RR.uniform(0.46, 0.56)); CH = float(RR.uniform(0.5, 0.6)); ZC = CH + 0.03
    t = 0.025; zf = 0.07
    for lato, x in (("sx", -CL / 2 + t / 2), ("dx", CL / 2 - t / 2)):
        legno_(f"fianco_{lato}", scatola(x - t / 2, x + t / 2, -CD / 2, CD / 2, 0.0, CH), asse=1)
        impronta_pav(f"impronta_fianco_{lato}", x, 0.0, t / 2 + 0.01, CD / 2, f"fianco_{lato}")
    legno_("fronte", scatola(-CL / 2 + t - 0.003, CL / 2 - t + 0.003, -CD / 2, -CD / 2 + t, zf, CH), asse=0)
    legno_("schiena", scatola(-CL / 2 + t - 0.003, CL / 2 - t + 0.003, CD / 2 - t, CD / 2, zf, CH), asse=0)
    legno_("fondo", scatola(-CL / 2 + t - 0.003, CL / 2 - t + 0.003, -CD / 2 + t - 0.003, CD / 2 - t + 0.003, zf, zf + 0.02), asse=0)
    unisci("fronte", "fianco_*"); unisci("schiena", "fianco_*"); unisci("fondo", "fronte", "schiena")
    # coperchio: due assi + regoli sotto le teste, ruotato sulla cerniera dietro se aperto
    ang = -math.radians(95) if aperta else 0.0          # aperto: il bordo davanti sale e va appena oltre la cerniera
    yc, zc = CD / 2 + 0.005, CH
    def gira(P):
        P = np.asarray(P, float).copy(); y, z = P[:, 1] - yc, P[:, 2] - zc
        P[:, 1] = yc + y * math.cos(ang) - z * math.sin(ang); P[:, 2] = zc + y * math.sin(ang) + z * math.cos(ang); return P
    def bm_girato(bm):
        for v in bm.verts: v.co = tuple(gira(np.array([v.co[:]]))[0])
        return bm
    for k in range(2):
        y0 = -CD / 2 - 0.015 + k * (CD + 0.03) / 2; y1 = y0 + (CD + 0.03) / 2 - 0.002
        legno_(f"coperchio_{k + 1}", bm_girato(scatola(-CL / 2 - 0.012, CL / 2 + 0.012, y0, y1, CH, CH + 0.028)), asse=0)
    for lato, x in (("sx", -CL / 2 + 0.035), ("dx", CL / 2 - 0.035)):
        legno_(f"regolo_{lato}", bm_girato(scatola(x - 0.02, x + 0.02, -CD / 2 + 0.03, CD / 2 - 0.03, CH - 0.022, CH + 0.001)), asse=1)
        unisci(f"regolo_{lato}", "coperchio_*")
    unisci("coperchio_1", "fianco_*", "fronte") if not aperta else None
    unisci("coperchio_2", "fianco_*", "schiena") if not aperta else unisci("coperchio_2", "schiena")
    if aperta: unisci("coperchio_1", "coperchio_2")
    # bandelle di ferro sul coperchio, che scendono sul davanti (cassa chiusa) e serratura
    for k, x in enumerate((-CL * 0.3, CL * 0.3)):
        pts = [(x, CD / 2 + 0.006, CH + 0.029), (x, -CD / 2 - 0.016, CH + 0.029)]
        bm = scatola(x - 0.018, x + 0.018, -CD / 2 - 0.0165, CD / 2 + 0.006, CH + 0.0275, CH + 0.0315)
        ferro(f"bandella_{k + 1}", bm_girato(bm)); unisci(f"bandella_{k + 1}", "coperchio_*")
        if not aperta:
            ferro(f"bandella_giu_{k + 1}", scatola(x - 0.018, x + 0.018, -CD / 2 - 0.004, -CD / 2 + 0.0005, CH - 0.16, CH + 0.002))
            unisci(f"bandella_giu_{k + 1}", "fronte")
    ferro("serratura", scatola(-0.05, 0.05, -CD / 2 - 0.006, -CD / 2 + 0.0005, CH - 0.13, CH - 0.04)); unisci("serratura", "fronte")
    ZC = CH + 0.028 if not aperta else CH

def chiodo(nome, x, z, y_testa):
    """Chiodo da muro col suo cappello, piantato fino al muro."""
    bm = cilindro((x, YW + 0.004, z), (x, y_testa, z), 0.0022, 8); bmesh.ops.join_triangles if False else None
    bm2 = cilindro((x, y_testa + 0.002, z), (x, y_testa - 0.001, z), 0.006, 12)
    ferro(nome, bm); ferro(nome + "_cappello", bm2); unisci(nome + "_cappello", nome)
    impronta_muro(f"impronta_{nome}", x, z, 0.012, 0.012, nome)

def bastone_con_anelli(x0, x1, z, sporge=0.07, passo=0.22, nome="bastone"):
    """Bastone tondo su due ganci di ferro piantati nel muro, con anelli di ferro dove si appende la stoffa."""
    yb = YW - sporge
    legno_(nome, cilindro((x0 - 0.06, yb, z), (x1 + 0.06, yb, z), 0.016, 16), asse=0, smusso=0.0)
    for k, x in enumerate((x0 + 0.02, x1 - 0.02)):
        pts = [(x, YW + 0.01, z + 0.05), (x, YW - 0.03, z + 0.05), (x, yb + 0.012, z + 0.02), (x, yb + 0.006, z - 0.012), (x, yb - 0.02, z - 0.012), (x, yb - 0.026, z + 0.01)]
        ferro(f"gancio_{k + 1}", tubo(fitto(pts, 0.004), 0.0045, 8)); unisci(nome, f"gancio_{k + 1}")
        impronta_muro(f"impronta_gancio_{k + 1}", x, z + 0.05, 0.015, 0.015, f"gancio_{k + 1}")
    xs = np.arange(x0, x1 + 1e-6, passo) if x1 - x0 > passo else np.array([x0, x1])
    xs = np.linspace(x0, x1, max(2, len(xs)))
    anelli = []
    for k, x in enumerate(xs):
        th = np.linspace(0, 2 * math.pi, 40); r = 0.024
        pts = np.c_[np.full(40, x), yb + r * np.cos(th), z - 0.006 + r * np.sin(th) - (r - 0.016)]
        bm = tubo(pts, 0.0032, 8, chiudi=False); ferro(f"anello_{k + 1}", bm); unisci(f"anello_{k + 1}", nome)
        anelli.append((x, yb, z - 0.006 - r - (r - 0.016)))
    return anelli

def pertica(x0, x1, z, sporge=0.2, nome="pertica"):
    """Pertica per stendere: palo tondo appoggiato su due pioli piantati nel muro."""
    yb = YW - sporge
    legno_(nome, cilindro((x0, yb, z), (x1, yb, z), 0.019, 18), asse=0, smusso=0.0)
    for k, x in enumerate((x0 + 0.12, x1 - 0.12)):
        legno_(f"piolo_{k + 1}", cilindro((x, YW + 0.02, z - 0.034), (x, yb - 0.04, z - 0.034), 0.016, 12), asse=1, smusso=0.0)
        legno_(f"fermo_{k + 1}", cilindro((x, yb - 0.03, z - 0.04), (x, yb - 0.03, z + 0.01), 0.008, 8), asse=2, smusso=0.0)
        unisci(f"fermo_{k + 1}", f"piolo_{k + 1}"); unisci(nome, f"piolo_{k + 1}")
        impronta_muro(f"impronta_piolo_{k + 1}", x, z - 0.034, 0.02, 0.02, f"piolo_{k + 1}")
    return yb

# ---------------------------------------------------------------- disegno sulla stoffa (u lungo, v largo, in metri)
def sdf_rombo(x, y, a): return (np.abs(x) + np.abs(y)) - a
def rosetta(x, y, r, petali=8):
    th = np.arctan2(y, x); d = np.hypot(x, y); f = r * (0.55 + 0.45 * np.abs(np.cos(petali / 2 * th)))
    return (d < f) & (d > r * 0.18), d < r * 0.18
def scudo(x, y, w, h):
    """Dentro lo scudo (centro in alto a 0): parte diritta in alto, punta tonda in basso; y verso il basso."""
    top = (np.abs(x) < w / 2) & (y > 0) & (y < h * 0.45)
    yy = (y - h * 0.45) / (h * 0.55); bot = (y >= h * 0.45) & (np.abs(x) < w / 2 * np.sqrt(np.clip(1 - yy ** 2, 0, 1))) & (yy <= 1)
    return top | bot

STEMMA = None
if DIS == "stemma":
    metalli = [TIN["oro_filato"], TIN["argento_filato"]]; smalti = [TIN["grana_scarlatta"], TIN["guado"], TIN["verde_scuro"], TIN["nero_galla"], TIN["morello"]]
    STEMMA = {"campo": smalti[int(RR.integers(0, len(smalti)))], "pezza": metalli[int(RR.integers(0, 2))],
              "partizione": str(RR.choice(["palo", "fascia", "banda", "croce", "capriolo", "inquartato"]))}
    R.registro.setdefault("scelte", {})["stemma"] = STEMMA["partizione"]

def disegno(U, V, L, W, c, rel):
    """Colore (c, per punto) e rilievo (rel, metri lungo la normale) del disegno, delle tessiture e degli orli."""
    n = len(U); rg = np.random.default_rng(int(SEME_P) * 13 + 5)
    du = np.minimum(U, L - U); dv = np.minimum(V, W - V); bordo = np.minimum(du, dv)
    # tessitura: fili irregolari del telaio a mano (righe più grosse o più scure ogni tanto), saia a diagonali, occhio di pernice a rombi
    if STUOIA:
        p = 0.035
        if TESS == "tela": a = ((np.floor(U / p) + np.floor(V / p)) % 2); fase_u = (U / p) % 1; fase_v = (V / p) % 1
        elif TESS == "saia": a = (np.floor((U + V) / p) % 2); fase_u = ((U + V) / p) % 1; fase_v = ((U - V) / p) % 1
        else: a = ((np.abs(((U / 0.12) % 1) - 0.5) + np.abs(((V / 0.12) % 1) - 0.5)) < 0.25).astype(float); fase_u = (U / p) % 1; fase_v = (V / p) % 1
        gob = np.where(a > 0.5, np.sin(np.pi * fase_u), np.sin(np.pi * fase_v)); rel += 0.0018 * gob
        c = mixv(c, a, TIN["giunco_fresco"], 0.35); c = mixv(c, 1 - gob, TIN["giunco_scuro"], 0.35)
        c = c * (0.9 + 0.2 * rumore(np.c_[U, V, U * 0] * [1, 1, 0], 40, 2, 311)[:, None])
        if DIS == "righe_colorate_ai_capi": c = mixv(c, (np.abs(((U / 0.4) % 1) - 0.5) < 0.06).astype(float), TIN["giunco_scuro"] * 0.6, 0.9)
        if TINTA == "tinto": c = mixv(c, (np.abs(((V / 0.25) % 1) - 0.5) < 0.08).astype(float), TIN["robbia"] * 0.8, 0.7)
        orlo = bordo < 0.025; c = mixv(c, orlo, TIN["corda"], 0.85); rel += 0.003 * orlo
        return c, rel
    grosso = FIB in ("canapa", "lana")
    fu = rumore(np.c_[U * 0, V, U * 0] * [0, 1, 0] + np.c_[U * 0 + 3.1, V * 0, V * 0], 60 if grosso else 120, 2, 321)
    fv = rumore(np.c_[U, U * 0, U * 0] + np.c_[U * 0, V * 0 + 7.3, U * 0], 60 if grosso else 120, 2, 322)
    sl = smooth(0.72, 0.95, fu) + smooth(0.72, 0.95, fv)
    c = c * (1 - (0.07 if grosso else 0.035) * sl[:, None])
    if TESS == "saia": c = c * (1 - 0.05 * smooth(0.3, 0.5, np.abs(((U + V) / 0.012) % 1 - 0.5))[:, None])
    if TESS == "occhio_di_pernice_o_damasco":
        if FIB == "seta" or LUS >= 0.7:      # damasco: grandi fiori tono su tono, lucido e opaco
            mot = np.zeros(n, bool); pu, pv = 0.22, 0.16
            for k in (0, 1):
                x = ((U + k * pu / 2) % pu) - pu / 2; y = ((V + k * pv / 2) % pv) - pv / 2
                a, b = rosetta(x, y, 0.05, 6); mot |= a | b
            c = mixv(c, mot, np.minimum(c * 1.18 + 0.02, 1), 0.8)
        else:                               # occhio di pernice: piccoli rombi concentrici
            x = ((U / 0.024) % 1) - 0.5; y = ((V / 0.024) % 1) - 0.5; d = np.abs(x) + np.abs(y)
            c = c * (1 - 0.08 * ((np.abs(d - 0.25) < 0.07) | (d < 0.06))[:, None])
    # disegno
    if DIS == "righe_colorate_ai_capi":
        d0 = 0.08 if TELO != "coperta" else 0.12; s = du - d0
        bande = ((s > 0) & (s < 0.022)) | ((s > 0.032) & (s < 0.040)) | ((s > 0.05) & (s < 0.058))
        if LUS >= 0.35 or TELO == "tovaglia":          # fascia figurata fra le righe, alla maniera delle tovaglie di Perugia
            fx = s - 0.075; inb = (fx > 0) & (fx < 0.06)
            x = ((V / 0.07) % 1) - 0.5; y = (fx / 0.06) - 0.5
            fig = inb & ((sdf_rombo(x, y * 1.2, 0.32) < 0) & (sdf_rombo(x, y * 1.2, 0.18) > 0) | (np.hypot(x, y) < 0.07))
            bande |= ((s > 0.142) & (s < 0.150)) | fig
        c = mixv(c, bande, ACCENTO, 0.9)
    elif DIS == "dipinto_o_stampato":
        if TELO == "panno_dipinto_al_muro":
            # panno dipinto: cornice a due fasce, campo a strisce verticali rosse e verdi, motivi sparsi (stelle e rosette)
            c = mixv(c, np.ones(n), TIN["lino_sbiancato"] * 0.95, 0.6)
            cor = bordo < 0.07; cor2 = (bordo > 0.085) & (bordo < 0.1)
            strisce = (np.floor(U / 0.18) % 2 == 0) & (bordo >= 0.1)
            c = mixv(c, strisce, TIN["robbia"] * 0.85, 0.85); c = mixv(c, (~strisce) & (bordo >= 0.1), TIN["verde_erba"] * 0.8, 0.8)
            c = mixv(c, cor, TIN["bruno_noce"] * 0.8, 0.9); c = mixv(c, cor2, TIN["giallo_reseda"], 0.9)
            x = ((U / 0.18) % 1) - 0.5; y = ((V / 0.2) % 1) - 0.5; a, b = rosetta(x, y, 0.28, 5)
            c = mixv(c, (a | b) & (bordo >= 0.12), TIN["giallo_reseda"], 0.85)
            # foglie sulla cornice
            fx = ((U / 0.09) % 1) - 0.5; fol = cor & (bordo > 0.015) & (bordo < 0.055) & (np.abs(fx) < 0.25 * np.cos(np.clip((bordo - 0.035) / 0.03, -1.5, 1.5)))
            c = mixv(c, fol, TIN["verde_scuro"], 0.8)
        else:
            # stampato a matrice di legno: rosette sfalsate a inchiostro scuro su tutto il campo
            pu, pv = 0.11, 0.11; x = ((U % pu) - pu / 2) / pu; y = (((V + pv / 2 * (np.floor(U / pu) % 2)) % pv) - pv / 2) / pv
            a, b = rosetta(x, y, 0.36, 4); ink = TIN["nero_galla"] if TINTA != "tinto" else np.minimum(BASE * 0.45, 1)
            imp = (a | b) * smooth(0.25, 0.75, rumore(np.c_[U, V, U * 0], 30, 2, 331))         # stampa non uniforme
            c = mixv(c, imp, ink, 0.75)
    elif DIS == "ricamato":
        cu, cv = L / 2, W / 2; x, y = U - cu, V - cv; r = min(L, W) * 0.2
        a, b = rosetta(x, y, r, 8); ring = np.abs(np.hypot(x, y) - r * 1.12) < 0.006
        mot = a | ring; c = mixv(c, mot, FILO, 0.9); c = mixv(c, b, ACCENTO, 0.9); rel += 0.0008 * (mot | b)
        for sx in (-1, 1):
            for sy in (-1, 1):
                xx, yy = U - (cu + sx * (L / 2 - min(L, W) * 0.16)), V - (cv + sy * (W / 2 - min(L, W) * 0.16))
                a2, b2 = rosetta(xx, yy, min(L, W) * 0.07, 6); c = mixv(c, a2 | b2, FILO, 0.9); rel += 0.0008 * (a2 | b2)
        cr = ((np.abs(((U / 0.05) % 1) - 0.5) < 0.12) & (np.abs(((V / 0.05) % 1) - 0.5) < 0.04) | (np.abs(((U / 0.05) % 1) - 0.5) < 0.04) & (np.abs(((V / 0.05) % 1) - 0.5) < 0.12))
        cr &= (np.hypot(x, y) > r * 1.3) & (bordo > 0.06) & (rumore(np.c_[U, V, U * 0], 6, 2, 341) > 0.55)
        c = mixv(c, cr, ACCENTO, 0.8)
    elif DIS == "stemma" and STEMMA:
        if TELO in ("arazzo", "panno_dipinto_al_muro", "cortina"): cx, cy, w = L / 2, W * 0.3, min(L, W) * 0.36     # in alto al centro (v dall'alto)
        else: cx, cy, w = L / 2, W / 2 - min(L, W) * 0.22, min(L, W) * 0.36
        h = w * 1.2; x, y = U - cx, V - cy
        dentro = scudo(x, y, w, h); bordo_s = dentro & ~scudo(x * 1.08, (y - h * 0.03) * 1.08, w, h)
        p = STEMMA["partizione"]; xx, yy = x / w, (y - h * 0.4) / h
        pz = {"palo": np.abs(xx) < 0.16, "fascia": np.abs(yy) < 0.13, "banda": np.abs(xx - yy * 0.8) < 0.14, "croce": (np.abs(xx) < 0.1) | (np.abs(yy + 0.08) < 0.09),
              "capriolo": np.abs(yy + np.abs(xx) * 1.1 - 0.1) < 0.12, "inquartato": (xx > 0) ^ (yy > -0.05)}[p]
        c = mixv(c, dentro, STEMMA["campo"], 0.95); c = mixv(c, dentro & pz, STEMMA["pezza"], 0.95); c = mixv(c, bordo_s, TIN["nero_galla"], 0.8)
        rel += 0.0006 * dentro
    if TELO == "arazzo":
        # arazzo a «mille fiori»: fondo scuro, fiorellini fitti di più colori, bordura a fogliame; tratteggi orizzontali delle trame
        campo = bordo > 0.13; fondo = TIN["verde_scuro"] * 0.7 if rg.random() < 0.5 else TIN["guado"] * 0.65
        ok = campo & ~(scudo(U - L / 2, V - W * 0.3, min(L, W) * 0.36 * 1.15, min(L, W) * 0.36 * 1.38) if STEMMA else np.zeros(n, bool))
        c = np.where(ok[:, None], fondo[None, :] * (0.9 + 0.2 * rumore(np.c_[U, V, U * 0], 8, 2, 351))[:, None], c)
        cols = [TIN["robbia"], TIN["giallo_reseda"], TIN["lino_sbiancato"], TIN["guado_sbiadito"], TIN["verde_erba"]]
        for k, col in enumerate(cols):
            pu = 0.075 + 0.013 * k; x = (((U + k * 0.031) % pu) - pu / 2); y = (((V + k * 0.047 + (np.floor((U + k * 0.031) / pu) % 2) * pu / 2) % pu) - pu / 2)
            a, b = rosetta(x, y, 0.014 + 0.003 * (k % 2), 5 + k % 3); c = mixv(c, (a | b) & ok, col, 0.9)
            st = ok & (np.abs(x) < 0.0025) & (y > 0.004) & (y < 0.03); c = mixv(c, st, TIN["verde_erba"] * 0.8, 0.7)
        bor = (bordo > 0.02) & (bordo <= 0.13); c = np.where(bor[:, None], (TIN["robbia"] * 0.55)[None, :], c)
        fx = ((np.where(du < dv, V, U) / 0.12) % 1) - 0.5; fy = (bordo - 0.075) / 0.05
        fol = bor & (np.hypot(fx, fy) < 0.42) & (np.hypot(fx - 0.12, fy) > 0.25); c = mixv(c, fol, TIN["verde_erba"], 0.85)
        c = mixv(c, bor & (np.hypot(fx, fy) < 0.12), TIN["giallo_reseda"], 0.85)
        c = mixv(c, (bordo <= 0.02), TIN["bruno_noce"] * 0.6, 0.9)
        rel += 0.0006 * (np.abs(((V / 0.004) % 1) - 0.5) < 0.2)
    # orli
    if ORLI == "balza_ricamata":
        d0 = 0.03; s = bordo - d0; band = (s > 0) & (s < 0.07)
        alon = np.where(du < dv, V, U); x = ((alon / 0.06) % 1) - 0.5; y = (s / 0.07) - 0.5
        mot = band & ((sdf_rombo(x, y, 0.38) < 0) & (sdf_rombo(x, y, 0.22) > 0) | (np.hypot(x, y) < 0.1))
        lin_b = (np.abs(s) < 0.0035) | (np.abs(s - 0.07) < 0.0035)
        c = mixv(c, band, np.minimum(BASE * 0.6 + ACCENTO * 0.4, 1), 0.5); c = mixv(c, mot | lin_b, FILO, 0.92); rel += 0.0009 * (mot | lin_b)
    orlo = bordo < 0.012
    c = mixv(c, orlo, c * 0.82, 1.0); rel += SPESS * 0.8 * orlo
    cuc = np.abs(bordo - 0.01) < 0.0018; c = mixv(c, cuc, c * 0.7, 0.6)
    # segni: consumato agli orli, macchie, rammendi
    if CONS:
        c = mixv(c, smooth(0.06, 0.0, bordo) * smooth(0.4, 0.8, rumore(np.c_[U, V, U * 0], 20, 2, 361)), np.minimum(c * 1.15 + 0.04, 1), 0.6 * CONS)
    if MACC:
        nm = int(2 + 6 * MACC)
        for k in range(nm):
            mu, mv, mr = float(rg.uniform(0.2, 0.8)) * L, float(rg.uniform(0.25, 0.75)) * W, float(rg.uniform(0.02, 0.07))
            d = np.hypot(U - mu, V - mv) * (1 + 0.35 * rumore(np.c_[U, V, U * 0], 15, 2, 370 + k))
            col = TIN["vino_macchia"] if (TELO == "tovaglia" and k % 2 == 0) else TIN["unto"]
            c = mixv(c, smooth(mr, mr * 0.6, d) * 0.5 + (np.abs(d - mr * 0.9) < 0.004) * 0.35, col, 0.8 * MACC)
    TOPPE = []
    if RAMM:
        for k in range(1 + int(RAMM > 0.7)):
            tu, tv = float(rg.uniform(0.25, 0.75)) * L, float(rg.uniform(0.3, 0.7)) * W; lu, lv = float(rg.uniform(0.05, 0.1)), float(rg.uniform(0.04, 0.08))
            m_ = (np.abs(U - tu) < lu) & (np.abs(V - tv) < lv); bd = m_ & ((np.abs(np.abs(U - tu) - lu) < 0.005) | (np.abs(np.abs(V - tv) - lv) < 0.005))
            altro = TIN["canapa"] if FIB != "canapa" else TIN["lino_grezzo"]
            c = mixv(c, m_, altro * (0.85 if TINTA == "tinto" else 1.0), 0.9); c = mixv(c, bd, TIN["corda"] * 0.6, 0.8); rel += 0.0008 * m_
            TOPPE.append((tu, tv))
    return c, rel

# ---------------------------------------------------------------- la stoffa che cade: griglia → caduta → infittita → rilievo → parte
def dimensioni():
    if TELO == "lenzuolo": W = R.misura("lenzuolo"); return W * 1.25, W
    if TELO == "coperta": W = R.misura("coperta"); return W * 1.15, W
    if TELO == "tovaglia": return None
    if TELO == "asciugamano_o_tovagliolo": return R.misura("asciugamano"), R.misura("largo_asciugamano")
    if TELO == "panno_dipinto_al_muro": return R.misura("panno_largo"), R.misura("panno_alto")
    if TELO == "arazzo": return R.misura("arazzo_largo"), R.misura("arazzo_alto")
    if TELO == "cortina": return R.misura("cortina"), 1.9
    if TELO == "cuscino": s = R.misura("cuscino"); return s * (1.0 if RR.random() < 0.6 else 1.35), s
    return R.misura("stuoia_lunga"), R.misura("stuoia_larga")

STOFFE = []
def a_cavallo(U, V, wv, x_c, y_c, z_c, r, sh=0.0, asse="x"):
    """Stoffa già piegata sopra un sostegno lungo X (pertica, spalliera, bordo): mezza davanti, arco sopra, mezza dietro."""
    s_ = V - wv / 2 - sh; arco = math.pi * r
    y = np.where(s_ < -arco / 2, y_c - r, np.where(s_ > arco / 2, y_c + r, y_c - r * np.cos(np.pi * (s_ + arco / 2) / arco)))
    z = np.where(np.abs(s_) <= arco / 2, z_c + r * np.sin(np.pi * (s_ + arco / 2) / arco), z_c - (np.abs(s_) - arco / 2))
    return np.stack([U + x_c, y, z], -1)
def fermi_in_cima(P0fn, zp, r):
    """Fissa la riga di stoffa che sta sopra il bastone (la piega sul legno): un panno appeso non scivola né si attorciglia."""
    def f(U, V, nu, nv):
        P = P0fn(U, V); I = np.argwhere(P[..., 2] > zp + r * 0.75)
        return {(int(i), int(j)): None for i, j in I}
    return f

def telo_cade(nome, L, W, P0fn, fermi_fn=None, fotogrammi=45, arriva=20, verso=(0, 0, -1), sostegni=None, cella=None, autoc=False,
              perturba=0.0, frange_capi=False, unisci_a=(), scala_m=None):
    """P0fn(U, V) → posizione di partenza (nu, nv, 3); fermi_fn(U, V, nu, nv) → {(i, j): arrivo o None}."""
    cella = cella or max(0.015, max(L, W) / 95)
    U, V = stoffa.griglia(L, W, cella); P0 = P0fn(U, V)
    if perturba:
        rg = np.random.default_rng(int(RR.integers(1, 10 ** 9)))
        P0 = P0 + perturba * np.stack([rumore(np.c_[U.ravel(), V.ravel(), U.ravel() * 0], 2.5, 2, int(rg.integers(1, 999))).reshape(U.shape) - 0.5 for _ in range(3)], -1)
    fermi = fermi_fn(U, V, *U.shape) if fermi_fn else None
    P = stoffa.simula(P0, (sostegni if sostegni is not None else SOST), fermi, MAT_S, fotogrammi, arriva, distanza=0.0025,
                      autocollisione=autoc, scala_materiale=scala_m)
    k = int(math.ceil(cella / max(0.0045, max(L, W) / 420)))
    Pd = stoffa.infittisci(P, k); nu, nv = Pd.shape[:2]
    Ud, Vd = np.meshgrid(np.linspace(0, L, nu), np.linspace(0, W, nv), indexing="ij")
    Nd = stoffa.normali(Pd)
    c0 = np.repeat(BASE[None, :], nu * nv, 0); rel = np.zeros(nu * nv)
    _, rel = disegno(Ud.ravel(), Vd.ravel(), L, W, c0, rel)
    # piccole grinze della stoffa (più fitte nel lino e nella seta), sempre poche: le pieghe vere le fa la caduta
    gr = (rumore(np.c_[Ud.ravel(), Vd.ravel(), Ud.ravel() * 0] * [1, 3, 0], 7, 3, 391) - 0.5) * (0.0012 if FIB in ("lino", "seta") else 0.0007)
    vs = np.asarray(verso, float); s = np.sign(np.sum(Nd.reshape(-1, 3) @ vs)) or 1.0
    Pd = Pd - (s * (rel + gr))[:, None].reshape(nu, nv, 1) * Nd
    tieni = None
    if CONS and CONS > 0.5 and not STUOIA:             # orlo sfilacciato: qualche quadratino dell'orlo che manca
        rg = np.random.default_rng(int(SEME_P) + 71); bu = np.minimum(np.arange(nu - 1), nu - 2 - np.arange(nu - 1))[:, None]
        bv = np.minimum(np.arange(nv - 1), nv - 2 - np.arange(nv - 1))[None, :]
        tieni = ~((np.minimum(bu, bv) == 0) & (rg.random((nu - 1, nv - 1)) < 0.08 * CONS))        # pochi fili mancanti sull'orlo
    bm = stoffa.bm_griglia(Pd, tieni, verso=vs)
    mp = stoffa.Mappa(Pd, Ud, Vd)
    def col(P, N, c, mp=mp):
        u, v = mp(P); ratio = np.clip(c / (np.mean(c, 0, keepdims=True) + 1e-6), 0.45, 1.35)
        cb = np.repeat(BASE[None, :], len(P), 0); cb, _ = disegno(u, v, L, W, cb, np.zeros(len(P)))
        cb = cb * (0.55 + 0.45 * ratio)                                  # le pieghe restano più scure
        if SBIAD:
            esp = smooth(0.0, 0.9, N[:, 2]) if not any(abs(x) > 0.5 for x in verso[:2]) else smooth(0.0, 0.9, -N[:, 1])
            cb = mixv(cb, esp * smooth(0.95, 1.1, ratio.mean(1)), np.minimum(cb * 1.2 + 0.05, 1), 0.45 * SBIAD)
        if FIB == "seta": cb = mixv(cb, smooth(1.05, 1.3, ratio.mean(1)), np.minimum(cb * 1.5 + 0.06, 1), 0.6)
        return cb
    pezzo(nome, bm, 0.004, 2, smusso=0.0, spigoli=0.0, materia="tessuto", foglio=SPESS, extra=col)
    if unisci_a: unisci(nome, *unisci_a)
    STOFFE.append((nome, Pd, Ud, Vd))
    if frange_capi and ORLI == "frange": frange(nome, Pd, Ud, Vd, capi=frange_capi)
    return Pd

def frange(nome, Pd, U, V, capi="u"):
    """Frange annodate a ciuffi sui capi corti: fili che continuano la stoffa e poi cadono."""
    bms = bmesh.new(); nu, nv = Pd.shape[:2]; lungo = float(RR.uniform(0.05, 0.09)) if TELO != "arazzo" else 0.1
    passo = max(1, int(round(0.006 / (V[0, 1] - V[0, 0])))) if capi == "u" else 1
    righe = [(0, 1), (nu - 1, -1)] if capi == "u" else [(nu - 1, -1)]
    for (i0, s) in righe:
        js = list(range(1, nv - 1, passo)); grp = 5
        for g0 in range(0, len(js), grp):
            gj = js[g0:g0 + grp]; nodo = np.mean([Pd[i0, j] for j in gj], 0)
            for j in gj:
                p0 = Pd[i0, j]; d = Pd[i0, j] - Pd[i0 + s * 2, j]; d /= np.linalg.norm(d) + 1e-9
                cade = d[2] < -0.4 or capi != "u"
                q1 = p0 + d * 0.012; q2 = nodo + d * 0.02 + (np.array([0, 0, -0.01]) if cade else 0)
                q3 = q2 + (np.array([0, 0, -lungo]) if cade else d * lungo) + RR.uniform(-0.004, 0.004, 3)
                tubo_in(bms, fitto([p0 - d * 0.004, q1, q2, q3], 0.004), 0.0012, 5)
    bmesh.ops.recalc_face_normals(bms, faces=bms.faces)
    ogg(nome + "_frange", bms, 0.0012, BASE * 0.92, materia="tessuto", urta=False)
    unisci(nome + "_frange", nome)

# ---------------------------------------------------------------- piegati in pila (cassa, tavola, piedi del letto)
def pila(nome, cx, cy, z0, L, W, n_pezzi=1, rz=0.0, sopra=()):
    """Pila di panni piegati: ogni panno è un pacco di strati, pieghe tonde da un lato, orli dall'altro, leggero scalino."""
    rg = np.random.default_rng(int(RR.integers(1, 10 ** 9)))
    na = max(1, int(math.ceil(L / 0.55))); nb = max(1, int(math.ceil(W / 0.45)))
    a, b = L / na, W / nb
    strati = min(16, na * nb) if na * nb > 1 else 2; t = SPESS * 0.8 + 0.0004            # un telo piegato: tanti strati sottili, poca aria
    z = z0; nomi = []
    for k in range(n_pezzi):
        h = strati * t; ox, oy, ang = float(rg.uniform(-0.012, 0.012)), float(rg.uniform(-0.012, 0.012)), rz + float(rg.uniform(-0.05, 0.05))
        nth = 160; th = np.linspace(-math.pi, math.pi, nth, endpoint=False)
        se = lambda c, e: np.sign(c) * np.abs(c) ** e
        zs = np.linspace(0, h, strati * 6 + 1); an = []
        for zz in zs:
            g = zz / (2 * t); lay = min(strati // 2, int(g)); s_ = g % 1             # strati a coppie: ogni coppia è una piega
            sx = a / 2 + 0.002 * math.sin(lay * 2.1 + k); sy = b / 2 + 0.0015 * math.cos(lay * 1.7 + k)
            x = sx * se(np.cos(th), 0.05); y = sy * se(np.sin(th), 0.05)
            piega = np.cos(th) > 0.7                                        # lato della piega: ogni coppia di strati fa un dorso tondo
            dent = np.where(piega, t * 0.5 * (math.sqrt(max(0.0, 1 - (2 * s_ - 1) ** 2)) - 1), -0.00035 * (abs(2 * s_ - 1) > 0.9))
            x = x + dent * np.cos(th) * (np.abs(np.cos(th)) > 0.7); y = y + dent * np.sin(th) * (np.abs(np.cos(th)) <= 0.7)
            x = x + 0.003 * math.sin(lay * 3.3 + k) * (np.cos(th) < -0.7)   # orli sfalsati dal lato aperto
            an.append(np.c_[x, y, np.full(nth, zz)])
        A = np.array(an)
        # cima appena gonfia, fondo piatto
        piega_c = lambda X: -0.0008 * np.exp(-(X / 0.004) ** 2)                     # piega di mezzo sulla cima
        bm = bmesh.new(); Vv = [[bm.verts.new(tuple(map(float, A[i, j]))) for j in range(nth)] for i in range(len(zs))]
        for i in range(len(zs) - 1):
            for j in range(nth): bm.faces.new((Vv[i][j], Vv[i][(j + 1) % nth], Vv[i + 1][(j + 1) % nth], Vv[i + 1][j]))
        # tappo in cima a griglia fitta (anelli concentrici), sotto un tappo semplice
        prev = Vv[-1]
        for r in [0.985, 0.96, 0.9, 0.75, 0.55, 0.35, 0.15]:
            ring = [bm.verts.new((float(A[-1, j, 0] * r), float(A[-1, j, 1] * r), float(h + 0.0015 * (1 - r ** 2) + piega_c(A[-1, j, 0] * r)))) for j in range(nth)]
            for j in range(nth): bm.faces.new((prev[j], prev[(j + 1) % nth], ring[(j + 1) % nth], ring[j]))
            prev = ring
        cen = bm.verts.new((0.0, 0.0, float(h + 0.0015 + piega_c(np.array([0.0]))[0])))
        for j in range(nth): bm.faces.new((prev[j], prev[(j + 1) % nth], cen))
        bm.faces.new(Vv[0][::-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        M = rot("z", ang)
        for v in bm.verts:
            p = M @ np.array(v.co[:]); v.co = (p[0] + cx + ox, p[1] + cy + oy, p[2] + z)
        nm = f"{nome}_{k + 1}" if n_pezzi > 1 else nome
        def colp(P, N, c, cx=cx + ox, cy=cy + oy, z0_=z, h=h, a=a, b=b, ang=ang):
            Q = (P - [cx, cy, z0_]) @ rot("z", ang)                          # nel pacco
            u = np.clip(Q[:, 0] + a / 2, 0, a); v = np.clip(Q[:, 1] + b / 2, 0, b)
            cb = np.repeat(BASE[None, :], len(P), 0); cb, _ = disegno(u, v, a * 4, b * 2, cb, np.zeros(len(P)))
            lato = np.abs(N[:, 2]) < 0.5; lay = np.floor((Q[:, 2]) / t)
            cb = mixv(cb, lato & (((Q[:, 2] / t) % 1) > 0.82), cb * 0.65, 0.8)
            if ORLI == "balza_ricamata" or DIS == "righe_colorate_ai_capi":
                cb = mixv(cb, lato & (Q[:, 0] < -a / 2 + 0.01) & (lay % 2 == 0), FILO if ORLI == "balza_ricamata" else ACCENTO, 0.6)
            ratio = np.clip(c / (np.mean(c, 0, keepdims=True) + 1e-6), 0.5, 1.3); return cb * (0.6 + 0.4 * ratio)
        pezzo(nm, bm, 0.0022, 2, smusso=0.0, spigoli=0.0, materia="tessuto", extra=colp, foglio=None)
        if k == 0: unisci(nm, *sopra) if sopra else None
        else: unisci(nm, nomi[-1])
        nomi.append(nm)
        if ORLI == "frange":            # le frange spuntano dal lato aperto di uno strato
            bms = bmesh.new(); zz = z + h * 0.5
            for j in range(9):
                yy = -b / 2 + 0.04 + j * (b - 0.08) / 8
                p0 = M @ np.array([-a / 2 + 0.004, yy, zz - z]) + [cx + ox, cy + oy, z]
                p1 = M @ np.array([-a / 2 - 0.035, yy + 0.004, zz - z - 0.004]) + [cx + ox, cy + oy, z]
                p2 = M @ np.array([-a / 2 - 0.05, yy + 0.006, zz - z - 0.03]) + [cx + ox, cy + oy, z]
                tubo_in(bms, fitto([p0, p1, p2], 0.004), 0.0015, 5)
            bmesh.ops.recalc_face_normals(bms, faces=bms.faces); ogg(nm + "_frange", bms, 0.0015, BASE * 0.92, materia="tessuto", urta=False); unisci(nm + "_frange", nm)
        z += h - 0.0006
    return z, nomi

# ---------------------------------------------------------------- cuscino imbottito
def cuscino(nome, cx, cy, z0, L, W, rz=0.0, sopra=(), inclina=0.0):
    rg = np.random.default_rng(int(RR.integers(1, 10 ** 9)))
    h = min(L, W) * (0.36 if FIB != "seta" else 0.32); n = 72
    a = np.linspace(-1, 1, n); A, B = np.meshgrid(a, a, indexing="ij")
    f = np.sqrt(np.clip(1 - np.abs(A) ** 2.6, 0, 1) * np.clip(1 - np.abs(B) ** 2.6, 0, 1))
    orecchie = 1 + 0.06 * (np.abs(A) * np.abs(B)) ** 3                            # angoli che sporgono
    X = A * L / 2 * orecchie; Y = B * W / 2 * orecchie
    gr = (rumore(np.c_[X.ravel(), Y.ravel(), X.ravel() * 0], 9, 3, int(rg.integers(1, 999))).reshape(X.shape) - 0.5)
    pieghe = 0.006 * np.sin(np.arctan2(B, A) * 7 + 0.4) * smooth(0.5, 1.0, np.maximum(np.abs(A), np.abs(B)))     # grinze dagli angoli
    ztop = h / 2 * (f ** 0.7) * (1 + 0.08 * gr) + pieghe * f
    zbot = -h / 2 * (f ** 0.7) * 0.55                                                 # sotto si siede sul piano
    zbot = np.maximum(zbot, -h * 0.2)
    cord = 0.004 * smooth(0.12, 0.0, f)                                               # cordoncino della cucitura sul bordo
    Pt = np.stack([X * (1 + cord), Y * (1 + cord), ztop], -1); Pb = np.stack([X * (1 + cord), Y * (1 + cord), zbot], -1)
    bm = bmesh.new()
    def g(P, flip):
        V_ = [[bm.verts.new(tuple(map(float, P[i, j]))) for j in range(n)] for i in range(n)]
        for i in range(n - 1):
            for j in range(n - 1):
                q = (V_[i][j], V_[i + 1][j], V_[i + 1][j + 1], V_[i][j + 1]); bm.faces.new(q[::-1] if flip else q)
    g(Pt, False); g(Pb, True); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0015); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    zsh = z0 - zbot.min() - 0.0015; M = rot("z", rz) @ rot("x", inclina)
    for v in bm.verts:
        p = M @ np.array(v.co[:]); v.co = (p[0] + cx, p[1] + cy, p[2] + zsh)
    def colc(P, N, c):
        Q = (P - [cx, cy, zsh]) @ M
        u = np.clip(Q[:, 0] + L / 2, 0, L); v = np.clip(Q[:, 1] + W / 2, 0, W)
        cb = np.repeat(BASE[None, :], len(P), 0); cb, _ = disegno(u, v, L, W, cb, np.zeros(len(P)))
        ratio = np.clip(c / (np.mean(c, 0, keepdims=True) + 1e-6), 0.5, 1.35); cb = cb * (0.55 + 0.45 * ratio)
        if FIB == "seta": cb = mixv(cb, smooth(1.05, 1.3, ratio.mean(1)), np.minimum(cb * 1.5 + 0.06, 1), 0.6)
        return cb
    pezzo(nome, bm, 0.004, 2, smusso=0.0, spigoli=0.0, materia="tessuto", extra=colc, foglio=None)
    if sopra: unisci(nome, *sopra)
    if LUS >= 0.5:        # nappe agli angoli
        for k, (sx, sy) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1))):
            p = M @ np.array([sx * L / 2 * 1.035, sy * W / 2 * 1.035, 0.0]) + [cx, cy, zsh]
            pts = fitto([p + [0, 0, 0.004], p + [0, 0, -0.004], p + [sx * 0.004, sy * 0.004, -0.03]], 0.003)
            tt = np.linspace(0, 1, len(pts)); bmn = tubo(pts, 0.0015 + 0.0045 * np.clip((tt - 0.3) / 0.5, 0, 1) * (tt < 0.95), 8)
            ogg(f"{nome}_nappa_{k + 1}", bmn, 0.002, FILO, materia="tessuto", urta=False); unisci(f"{nome}_nappa_{k + 1}", nome)
    return zsh + h / 2

# ---------------------------------------------------------------- stuoia arrotolata (in parte srotolata a terra)
def stuoia_arrotolata(nome, L, W):
    rg = np.random.default_rng(int(RR.integers(1, 10 ** 9)))
    t = 0.008; aperta = float(rg.uniform(0.25, 0.5)) * L; r0 = 0.035; nu = int(L / 0.006) + 1; nv = int(W / 0.006) + 1
    U, V = np.meshgrid(np.linspace(0, L, nu), np.linspace(0, W, nv), indexing="ij")
    s = np.maximum(U - aperta, 0)
    # spirale di Archimede: raggio che cresce di uno spessore a giro; rotolo che poggia a terra
    th = np.zeros_like(s); rr_ = r0 + t / (2 * math.pi) * 0
    giri_tot = (L - aperta)
    # lunghezza d'arco → angolo (dall'esterno: il punto u=aperta è a terra, il rotolo sale)
    Rext = math.sqrt(r0 ** 2 + t * giri_tot / math.pi)
    def r_di(sv): return np.sqrt(np.maximum(Rext ** 2 - t * sv / math.pi, r0 ** 2))
    r = r_di(s); ang = (Rext ** 2 - r ** 2) * math.pi / t / np.maximum((Rext + r) / 2, 1e-6) / np.maximum((Rext + r) / 2, 1e-6) * ((Rext + r) / 2)
    ang = 2 * math.pi * (Rext - r) / t                                     # giri fatti
    Xc = aperta + 0.0; Zc = Rext
    X = np.where(U <= aperta, U, Xc + r * np.sin(ang)); Z = np.where(U <= aperta, 0.0, Zc - r * np.cos(ang))
    P = np.stack([X - L * 0.3, V - W / 2, Z + t / 2 + 0.0009 + 0.002 * rumore(np.c_[U.ravel(), V.ravel(), U.ravel() * 0], 3, 2, 401).reshape(U.shape)], -1)
    c0 = np.repeat(BASE[None, :], nu * nv, 0); _, rel = disegno(U.ravel(), V.ravel(), L, W, c0, np.zeros(nu * nv))
    Nd = stoffa.normali(P); P = P + rel.reshape(nu, nv, 1) * Nd * np.sign(Nd[..., 2:3].mean() + 1e-9)
    bm = stoffa.bm_griglia(P, verso=(0, 0, -1)); mp = stoffa.Mappa(P, U, V)
    def col(Pp, N, c, mp=mp):
        u, v = mp(Pp); cb = np.repeat(BASE[None, :], len(Pp), 0); cb, _ = disegno(u, v, L, W, cb, np.zeros(len(Pp)))
        ratio = np.clip(c / (np.mean(c, 0, keepdims=True) + 1e-6), 0.5, 1.35); return cb * (0.6 + 0.4 * ratio)
    pezzo(nome, bm, 0.004, 2, smusso=0.0, spigoli=0.0, materia="tessuto", foglio=t * 0.8, extra=col)
    impronta_pav(f"impronta_{nome}", float(P[..., 0].min() + P[..., 0].max()) / 2, 0.0, float(np.ptp(P[..., 0])) / 2 + 0.01, W / 2 + 0.01, nome)
    difetto(nome, f"stuoia arrotolata, srotolata a terra per {aperta:.2f} m", "piegata: la stuoia si arrotola")
    return P

# ================================================================ la scena
tit = TELO.replace("_", " ")
_mod = None
DIM = dimensioni()
SOST.append(PIANO_PAV[0])
if DOVE == "letto":
    COR = TELO == "cortina"; SP = STATO == "appeso_ad_asciugare"
    letto(cortine=COR, spalliera_piedi=SP)
    YW = YH + 0.04; SOST.append(piano_muro())
    if TELO in ("lenzuolo", "coperta") and STATO == "steso_in_uso":
        # capezzale sotto le lenzuola, poi il telo che cade sul letto
        L, W = DIM; capo = YH - 0.22
        cuscino("capezzale", 0.0, capo, ZM - 0.02, BW - 0.16, 0.36, sopra=("pagliericcio",)) if False else None
        lx = L if TELO == "lenzuolo" else L * 0.92
        sh = (-0.1 if TELO == "lenzuolo" else -0.22)
        a = float(RR.uniform(-0.06, 0.06)) if TELO == "coperta" else float(RR.uniform(-0.02, 0.02))
        def P0(U, V, L=lx, W=W):
            x = V - W / 2; y = U - L / 2 + sh; return np.stack([x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a), np.full_like(U, ZM + 0.06)], -1)
        telo_cade(TELO, lx, W, P0, verso=(0, 0, -1), perturba=0.03 if TELO == "coperta" else 0.012, frange_capi="u", unisci_a=("pagliericcio",), fotogrammi=50)
        difetto(TELO, f"{tit} di {FIB} {L if TELO == 'lenzuolo' else lx:.2f} × {W:.2f} m steso sul letto, ricade ai lati", "stato d'uso dalla scheda delle variabili")
    elif TELO == "cuscino":
        L, W = DIM; cuscino("cuscino", float(RR.uniform(-0.1, 0.1)), YH - 0.28, ZM - 0.025, L, W, rz=float(RR.uniform(-0.25, 0.25)), sopra=("pagliericcio",), inclina=-0.25)
        difetto("cuscino", f"cuscino {L:.2f} × {W:.2f} m sul letto, appoggiato alla testata", "dove dalla scheda delle variabili")
    elif STATO == "piegato":
        L, W = DIM if DIM else (1.6, 1.1); n = 2 if TELO in ("lenzuolo", "coperta") else 1
        pila(TELO, 0.0, YF + 0.35, ZM - 0.02, L, W, n, rz=float(RR.uniform(-0.15, 0.15)), sopra=("pagliericcio",))
        difetto(TELO, f"{n} {tit} piegati in pila ai piedi del letto", "stato d'uso dalla scheda delle variabili")
    elif SP:
        L, W = DIM if DIM else (1.6, 1.1); lu, wv = (L, W) if L < W else (W, L)
        ztop = 0.62
        sh_ = float(RR.uniform(-0.12, 0.12))
        def P0(U, V, lu=lu, wv=wv): return a_cavallo(U, V, wv, -lu / 2, YF, ztop, 0.02, sh_)
        telo_cade(TELO, lu, wv, P0, verso=(0, 0, -1), perturba=0.02, unisci_a=("spalliera_piedi",), fotogrammi=55, frange_capi=False)
        difetto(TELO, f"{tit} buttato ad asciugare sulla spalliera ai piedi del letto", "appeso ad asciugare")
    elif COR:
        # due cortine: sul fianco davanti (tirata verso la testa e legata al montante) e ai piedi (mezza chiusa)
        Lc = DIM[0]; Hc = 1.86 - 0.04
        anelli_sx = []; zr = 1.86
        for k, x in enumerate(np.linspace(YF + 0.06, YH - 0.06, 9)):
            th = np.linspace(0, 2 * math.pi, 36); r = 0.03
            pts = np.c_[np.full(36, -BW / 2) + r * np.cos(th), np.full(36, x), zr - 0.005 + r * np.sin(th) - r + 0.0]
            ferro(f"anello_sx_{k + 1}", tubo(pts, 0.0032, 8, chiudi=False)); unisci(f"anello_sx_{k + 1}", "cielo_sx")
            anelli_sx.append((-BW / 2, x, zr - 0.005 - 2 * r))
        Lc1 = max(Lc, BL * 1.15)
        def P0(U, V, L=Lc1):
            return np.stack([np.full_like(U, -BW / 2 - 0.005), YF + 0.06 + U * (BL - 0.12) / L, anelli_sx[0][2] - V], -1)
        def fermi(U, V, nu, nv, L=Lc1):
            f = {}
            yt = np.linspace(YF + 0.06, YH - 0.06, nu)
            for i in range(nu):           # testa arricciata sugli anelli
                tt = i / (nu - 1); y = YF + 0.06 + tt * (BL - 0.12) * 0.62 + (BL - 0.12) * 0.38
                f[(i, 0)] = (-BW / 2 - 0.005 + 0.025 * math.sin(i * 1.3), y, anelli_sx[0][2])
            jt = int(nv * 0.55)
            for i in range(int(nu * 0.25), nu):     # laccio: la parte verso i piedi tirata e legata al montante di testa
                f[(i, jt)] = (-BW / 2 - 0.06 + 0.01 * math.sin(i), YH - 0.08 + 0.01 * math.cos(i * 2.1), 0.95)
            return f
        telo_cade("cortina", Lc1, Hc, P0, fermi, fotogrammi=60, arriva=25, verso=(1, 0, 0), cella=0.03, unisci_a=("anello_sx_*",))
        bm = tubo(fitto([(-BW / 2 - 0.06, YH - 0.12, 0.98), (-BW / 2 - 0.09, YH - 0.07, 0.95), (-BW / 2 - 0.05, YH - 0.0, 0.94), (-BW / 2 + 0.02, YH - 0.01, 0.95)], 0.004), 0.006, 8)
        ogg("laccio", bm, 0.002, TIN["corda"] if LUS < 0.55 else FILO, materia="tessuto", urta=False); unisci("laccio", "cortina", "montante_testa_sx")
        difetto("cortina", f"cortina di {FIB} arricciata sugli anelli del cielo del letto, tirata verso la testa e legata col laccio", "cortina attorno al letto")
    _mod = "letto"
elif DOVE == "tavola":
    tavola(); YW = TW / 2 + 0.55; SOST.append(piano_muro())
    if TELO == "tovaglia" and STATO == "steso_in_uso":
        cad = R.misura("caduta_tovaglia"); L = TL + 2 * cad
        W = float(np.clip(R.misura("tovaglia"), TW + 2 * cad * 0.7, TW + 2 * cad * 1.05))       # copre il piano e scende anche sui lati lunghi
        a = float(RR.uniform(-0.02, 0.02)); ox = float(RR.uniform(-0.04, 0.04))
        def P0(U, V, L=L, W=W): return np.stack([U - L / 2 + ox, V - W / 2, np.full_like(U, ZT + 0.03)], -1)
        telo_cade("tovaglia", L, W, P0, verso=(0, 0, -1), perturba=0.006, frange_capi="u", unisci_a=("piano_asse_*",), fotogrammi=40)
        difetto("tovaglia", f"tovaglia di {FIB} {L:.2f} × {W:.2f} m che copre il piano e ricade di {cad * 100:.0f} cm alle teste", "coerenza tovaglia e tavola")
    elif TELO == "asciugamano_o_tovagliolo" and STATO == "steso_in_uso":
        L, W = DIM; x0 = -TL / 2 + 0.25; a = float(RR.uniform(0.2, 0.6))
        def P0(U, V, L=L, W=W):
            x = U - 0.15; y = V - W / 2
            return np.stack([x0 + y * math.sin(a), -TW / 2 + 0.12 - x * math.cos(a) * 0.0 - x * 1.0 if False else -TW / 2 + 0.2 - x * math.cos(a) - y * 0.0, np.full_like(U, ZT + 0.02)], -1) * 1.0
        def P0b(U, V, L=L, W=W):
            return np.stack([x0 + (V - W / 2) + 0.0 * U, -TW / 2 + L * 0.6 - U, np.full_like(U, ZT + 0.02)], -1)
        telo_cade("asciugamano", L, W, P0b, verso=(0, 0, -1), perturba=0.01, unisci_a=("piano_asse_*",), fotogrammi=45, frange_capi="u")
        difetto("asciugamano", "tovagliolo lungo posato sul bordo della tavola, che ricade davanti", "dove dalla scheda delle variabili")
    else:   # piegato sulla tavola
        L, W = DIM if DIM else (1.5, 1.1); n = 2 if TELO in ("tovaglia", "asciugamano_o_tovagliolo") else 1
        if TELO == "tovaglia": L, W = TL + 0.5, max(R.misura("tovaglia"), TW + 0.16)
        pila(TELO, -TL * 0.15, 0.0, ZT, L, W, n, rz=float(RR.uniform(-0.2, 0.2)), sopra=("piano_asse_*",))
        difetto(TELO, f"{n} {tit} piegati sulla tavola", "stato d'uso dalla scheda delle variabili")
    _mod = "tavola"
elif DOVE == "cassa":
    APERTA = STATO == "appeso_ad_asciugare"
    cassa(aperta=APERTA); YW = CD / 2 + (0.1 if APERTA else 0.05); SOST.append(piano_muro())
    if STATO == "piegato":
        L, W = DIM if DIM else (1.6, 1.1); n = 3 if TELO in ("lenzuolo", "tovaglia", "asciugamano_o_tovagliolo") else 2
        if TELO == "tovaglia": L, W = 2.0, 1.15
        pila(TELO, float(RR.uniform(-0.12, 0.12)), 0.0, ZC, L, W, n, rz=float(RR.uniform(-0.25, 0.25)), sopra=("coperchio_*",))
        difetto(TELO, f"{n} {tit} di {FIB} piegati sulla cassa: stessa fibra e stesso orlo (corredo)", "coerenza «corredo»")
    elif TELO == "cuscino":
        L, W = DIM; L, W = min(L, CL * 0.48), min(W, CD + 0.02); nn = 2 if (LUS >= 0.45 and CL > 2 * L * 0.98) else 1; z = ZC
        for k in range(nn):
            xk = 0.0 if nn == 1 else (-1 + 2 * k) * (L / 2 + 0.01)
            cuscino(f"cuscino_{k + 1}" if nn > 1 else "cuscino", xk, -0.01, ZC, L, W, rz=float(RR.uniform(-0.12, 0.12)),
                    sopra=("coperchio_*",), inclina=0.0)
        difetto("cuscino", f"{nn} cuscini {L:.2f} × {W:.2f} m sulla cassa, che fa da sedile", "dove dalla scheda delle variabili")
    elif APERTA:
        L, W = DIM if DIM else (1.4, 1.0); lu, wv = (L, W) if L > W else (W, L); lu = min(lu, CL + 0.2)
        ang = math.radians(95); yc, ext = CD / 2 + 0.005, CD / 2 + 0.015 + CD / 2 + 0.005
        yt = yc - ext * math.cos(ang) + 0.014 * math.sin(ang) * 0; zt = CH + ext * math.sin(ang)
        sh_ = float(RR.uniform(-0.08, 0.08))
        def P0(U, V, lu=lu, wv=wv): return a_cavallo(U, V, wv, -lu / 2, yt + 0.002, zt, 0.022, sh_)
        telo_cade(TELO, lu, wv, P0, verso=(0, 0, -1), perturba=0.02, unisci_a=("coperchio_*",), fotogrammi=55)
        difetto(TELO, f"{tit} steso ad asciugare sul coperchio aperto della cassa", "appeso ad asciugare")
    else:   # steso sulla cassa (coperta buttata, asciugamano, tovaglia a coprirla)
        L, W = DIM if DIM else (1.4, 1.0); a = float(RR.uniform(-0.35, 0.35))
        if TELO == "tovaglia": L, W = CL + 0.5, max(R.misura("tovaglia"), CD + 0.3)
        def P0(U, V, L=L, W=W):
            x = U - L / 2; y = V - W / 2 - 0.05; return np.stack([x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a), np.full_like(U, ZC + 0.06)], -1)
        telo_cade(TELO, L, W, P0, verso=(0, 0, -1), perturba=0.03, unisci_a=("coperchio_*",), fotogrammi=50, frange_capi="u")
        difetto(TELO, f"{tit} buttato sulla cassa", "dove dalla scheda delle variabili")
    _mod = "cassa"
elif DOVE == "muro":
    YW = 0.25; SOST.append(piano_muro())
    if TELO in ("panno_dipinto_al_muro", "arazzo"):
        L, W = DIM; zt = min(2.35, W + 0.45)
        if TELO == "arazzo":
            anelli = bastone_con_anelli(-L / 2, L / 2, zt, sporge=0.07, passo=0.24)
            ya = anelli[0][1]; za = anelli[0][2]
            def P0(U, V, L=L): return np.stack([U - L / 2, np.full_like(U, ya), za - V], -1)
            def fermi(U, V, nu, nv, L=L):
                xs = [a[0] for a in anelli]; return {(int(round((x + L / 2) / L * (nu - 1))), 0): None for x in xs}
            telo_cade("arazzo", L, W, P0, fermi, fotogrammi=55, verso=(0, 1, 0), unisci_a=("anello_*",), frange_capi="v")
            difetto("arazzo", f"arazzo di lana {L:.2f} × {W:.2f} m appeso con anelli al bastone; fra un anello e l'altro il bordo cala", "arazzo da parete")
        else:
            xs = np.linspace(-L / 2 + 0.02, L / 2 - 0.02, max(3, int(L / 0.35) + 1))
            for k, x in enumerate(xs): chiodo(f"chiodo_{k + 1}", float(x), zt - 0.015, YW - 0.006)
            def P0(U, V, L=L): return np.stack([U - L / 2, np.full_like(U, YW - 0.009), zt - V], -1)
            def fermi(U, V, nu, nv, L=L):
                return {(int(round((x + L / 2) / L * (nu - 1))), 1): None for x in xs}
            telo_cade("panno", L, W, P0, fermi, fotogrammi=50, verso=(0, 1, 0), unisci_a=("chiodo_*",))
            difetto("panno", f"panno dipinto {L:.2f} × {W:.2f} m inchiodato al muro lungo il bordo alto", "panno dipinto della sala")
    elif TELO == "cortina":
        # porta col suo telaio; cortina arricciata sul bastone, scostata e legata di lato
        Lp, Hp = 0.9, 1.95; L, Hc = DIM[0], 2.05
        for nome, bm in (("stipite_sx", scatola(-Lp / 2 - 0.1, -Lp / 2, YW - 0.03, YW + 0.03, 0, Hp)), ("stipite_dx", scatola(Lp / 2, Lp / 2 + 0.1, YW - 0.03, YW + 0.03, 0, Hp)),
                         ("architrave", scatola(-Lp / 2 - 0.16, Lp / 2 + 0.16, YW - 0.035, YW + 0.035, Hp, Hp + 0.14))):
            legno_(nome, bm, asse=2 if "stipite" in nome else 0)
        impronta_pav("impronta_stipite_sx", -Lp / 2 - 0.05, YW, 0.06, 0.04, "stipite_sx"); impronta_pav("impronta_stipite_dx", Lp / 2 + 0.05, YW, 0.06, 0.04, "stipite_dx")
        unisci("architrave", "stipite_sx", "stipite_dx"); PORTA = (Lp, Hp)
        anelli = bastone_con_anelli(-Lp / 2 - 0.12, Lp / 2 + 0.12, Hp + 0.22, sporge=0.09, passo=0.13)
        ya, za = anelli[0][1], anelli[0][2]; span = (Lp + 0.24)
        def P0(U, V, L=L): return np.stack([U - L / 2, np.full_like(U, ya - 0.004), za - V], -1)
        lato = 1 if RR.random() < 0.5 else -1
        def fermi(U, V, nu, nv, L=L):
            f = {}
            for i in range(nu):
                t_ = i / (nu - 1); f[(i, 0)] = (-span / 2 + t_ * span, ya - 0.004 + 0.02 * math.sin(i * 1.7), za)
            jt = int(nv * 0.5)
            for i in range(nu):
                t_ = i / (nu - 1)
                if (t_ > 0.15 if lato > 0 else t_ < 0.85): f[(i, jt)] = (lato * (Lp / 2 + 0.08) + 0.012 * math.sin(i), YW - 0.05 + 0.01 * math.cos(i), za - Hc * 0.5)
            return f
        telo_cade("cortina", L, Hc, P0, fermi, fotogrammi=60, arriva=25, verso=(0, 1, 0), cella=0.03, unisci_a=("anello_*",))
        ferro("gancio_laccio", tubo(fitto([(lato * (Lp / 2 + 0.06), YW + 0.01, za - Hc * 0.5), (lato * (Lp / 2 + 0.06), YW - 0.04, za - Hc * 0.5), (lato * (Lp / 2 + 0.06), YW - 0.045, za - Hc * 0.5 + 0.02)], 0.003), 0.004, 8))
        unisci("gancio_laccio", "stipite_" + ("dx" if lato > 0 else "sx"))
        bm = tubo(fitto([(lato * (Lp / 2 + 0.06), YW - 0.045, za - Hc * 0.5 + 0.01), (lato * (Lp / 2 + 0.12), YW - 0.08, za - Hc * 0.5 - 0.02), (lato * (Lp / 2 + 0.2), YW - 0.06, za - Hc * 0.5)], 0.004), 0.005, 8)
        ogg("laccio", bm, 0.002, TIN["corda"], materia="tessuto", urta=False); unisci("laccio", "gancio_laccio", "cortina")
        # dietro la porta: un vano scuro
        Xv, Zv = np.meshgrid(np.linspace(-Lp / 2 - 0.1, Lp / 2 + 0.1, 12), np.linspace(0.0, Hp + 0.1, 12), indexing="ij")
        ogg("vano", stoffa.bm_griglia(np.stack([Xv, np.full_like(Xv, YW + 0.6), Zv], -1), verso=(0, 1, 0)), 0.01, TIN["fuliggine"] * 0.4, urta=False, foglio=0.01)
        unisci("vano", "pavimento")
        difetto("cortina", "cortina di porta arricciata sul bastone e scostata di lato col laccio", "cortina della porta")
    elif STATO == "appeso_ad_asciugare":
        L, W = DIM if DIM else (1.2, 0.9)
        lungo, corto = (L, W) if L >= W else (W, L)
        if TELO == "stuoia_o_giunchi_a_terra": lungo, corto = W, L
        zp = float(np.clip(corto / 2 + 0.55, 1.5, 2.05)); xl = lungo / 2 + 0.25
        yb = pertica(-xl, xl, zp, sporge=0.2)
        sh = float(RR.uniform(0.04, 0.16)) * (1 if RR.random() < 0.5 else -1)
        sh = sh * 0.5; ox_ = float(RR.uniform(-0.08, 0.08)) - lungo / 2
        def P0(U, V, lu=lungo, wv=corto): return a_cavallo(U, V, wv, ox_, yb, zp, 0.019 + 0.006, sh)
        telo_cade(TELO if TELO != "asciugamano_o_tovagliolo" else "asciugamano", lungo, corto, P0, fermi_in_cima(P0, zp, 0.025), verso=(0, 0, -1), perturba=0.006, unisci_a=("pertica",), fotogrammi=60, autoc=True)
        difetto(TELO, f"{tit} steso ad asciugare a cavallo della pertica, una metà più lunga", "appeso ad asciugare")
    else:   # asciugamano appeso al piolo (in uso)
        L, W = DIM; zp = 1.45; yb = pertica(-0.4, 0.4, zp, sporge=0.12, nome="reggi_panno")
        sh_ = float(RR.uniform(0.0, 0.12)); ox_ = float(RR.uniform(-0.1, 0.1)) - W / 2
        def P0(U, V, L=L, W=W): return a_cavallo(V, U, L, ox_, yb, zp, 0.025, sh_)
        telo_cade("asciugamano", L, W, P0, fermi_in_cima(P0, zp, 0.025), verso=(0, 0, -1), perturba=0.006, autoc=True, unisci_a=("reggi_panno",), fotogrammi=55, frange_capi="u")
        difetto("asciugamano", "asciugamano appeso a cavallo del reggipanno al muro", "dove dalla scheda delle variabili")
    _mod = "muro"
else:   # pavimento
    YW = 0.9; SOST.append(piano_muro())
    L, W = DIM
    if STUOIA and STATO == "piegato":
        stuoia_arrotolata("stuoia", L, W)
    elif STUOIA:
        a = float(RR.uniform(-0.15, 0.15))
        def P0(U, V, L=L, W=W):
            x = U - L / 2; y = V - W / 2; return np.stack([x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a), np.full_like(U, 0.03)], -1)
        P = telo_cade("stuoia", L, W, P0, verso=(0, 0, -1), perturba=0.01, sostegni=[PIANO_PAV[0]], fotogrammi=35)
        impronta_pav("impronta_stuoia", 0.0, 0.0, L / 2 * 1.02, W / 2 * 1.02, "stuoia")
        difetto("stuoia", f"stuoia di giunchi {L:.2f} × {W:.2f} m stesa a terra", "giunchi a terra")
        # giunchi sciolti sparsi attorno (stuoia o giunchi a terra)
        bms = bmesh.new(); rg = np.random.default_rng(int(RR.integers(1, 10 ** 9)))
        for k in range(26):
            r_ = float(rg.uniform(L * 0.55, L * 0.85)); th = float(rg.uniform(0, 2 * math.pi)); x, y = r_ * math.cos(th), r_ * math.sin(th) * 0.7
            if y > YW - 0.1: y = YW - 0.15
            b = float(rg.uniform(0, math.pi)); l_ = float(rg.uniform(0.2, 0.5))
            tubo_in(bms, fitto([(x - l_ / 2 * math.cos(b), y - l_ / 2 * math.sin(b), 0.0035), (x + l_ / 2 * math.cos(b), y + l_ / 2 * math.sin(b), 0.0035)], 0.004), 0.0025, 5)
        bmesh.ops.recalc_face_normals(bms, faces=bms.faces); ogg("giunchi_sparsi", bms, 0.002, TIN["giunco_fresco"], urta=False)
        impronta_pav("impronta_giunchi", 0.0, 0.0, L * 0.9, L * 0.65, "giunchi_sparsi")
    elif TELO == "cuscino":
        L, W = DIM; cuscino("cuscino", 0.0, 0.0, 0.0008, L * 1.2, W * 1.2, rz=float(RR.uniform(-0.4, 0.4)))
        impronta_pav("impronta_cuscino", 0.0, 0.0, L * 0.5, W * 0.5, "cuscino")
        difetto("cuscino", "cuscino grande a terra, da sedersi", "dove dalla scheda delle variabili")
    else:   # coperta a terra (giaciglio)
        a = float(RR.uniform(-0.3, 0.3))
        def P0(U, V, L=L, W=W):
            x = U - L / 2; y = V - W / 2; return np.stack([x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a), np.full_like(U, 0.12)], -1)
        telo_cade(TELO, L, W, P0, verso=(0, 0, -1), perturba=0.08, sostegni=[PIANO_PAV[0]], fotogrammi=45, frange_capi="u")
        impronta_pav("impronta_telo", 0.0, 0.0, L / 2, W / 2, TELO)
        difetto(TELO, f"{tit} a terra, giaciglio", "dove dalla scheda delle variabili")
    _mod = "pavimento"

if CONS: difetto("tessuto", "orli consumati e più chiari" + (", qualche filo sfilacciato" if CONS > 0.5 else ""), R.dati["segni"]["consumato_agli_orli"]["motivo"])
if MACC: difetto("tessuto", "macchie" + (" di vino e d'unto" if TELO == "tovaglia" else ""), R.dati["segni"]["macchie"]["motivo"])
if RAMM: difetto("tessuto", "toppa di altra stoffa cucita a punti grossi", R.dati["segni"]["rammendi"]["motivo"])
if SBIAD: difetto("tessuto", "più chiaro dove prende luce, più scuro dentro le pieghe", R.dati["segni"]["sbiadito"]["motivo"])

# ---------------------------------------------------------------- pavimento (terra battuta, assi dipinte dove la casa è più ricca) e muro
VV = []
for _, Pd, _, _ in STOFFE: VV.append(Pd.reshape(-1, 3))
for V_, F_ in SOST[2:]: VV.append(V_)
VV = np.concatenate(VV) if VV else np.zeros((1, 3))
VMIN, VMAX = VV.min(0), VV.max(0)
ASSI = LUS >= 0.45
def colore_pav(P, N, c):
    X, Y = P[:, 0], P[:, 1]
    if ASSI:
        b = 0.22; k = np.floor(X / b); f = (X / b) % 1
        c = mixv(c, np.ones(len(P)), TIN["legno_quercia"] * 0.55, 0.95); c = c * (0.85 + 0.25 * ((k * 0.37) % 1))[:, None]
        c = mixv(c, (np.abs(f - 0.5) > 0.485).astype(float), TIN["fuliggine"], 0.7)
        c = c * (0.92 + 0.12 * rumore(P * [6, 0.4, 0], 12, 2, 411))[:, None]
        return c
    c = mixv(c, np.ones(len(P)), TER_B[0], 0.9); c = mixv(c, smooth(0.3, 0.8, rumore(P * [1, 1, 0], 3, 4, 412)), TER_B[2], 0.5)
    if TELO == "stuoia_o_giunchi_a_terra": c = mixv(c, smooth(0.62, 0.82, rumore(P * [1, 1, 0], 9, 3, 413)), TIN["giunco_secco"], 0.5)
    return c
xs = [a for r in IMPR_P for a in (r[1], r[2])] + [VMIN[0], VMAX[0]]; ys = [a for r in IMPR_P for a in (r[3], r[4])] + [VMIN[1], VMAX[1]]
x0, x1 = min(xs) - 0.4, max(xs) + 0.4; y0 = min(ys) - 0.45; y1 = YW
passo_g = 0.04; xs_g = np.r_[np.arange(x0, x1 - 1e-6, passo_g), x1]; ys_g = np.r_[np.arange(y0, y1 - 1e-6, passo_g), y1]
X_, Y_ = np.meshgrid(xs_g, ys_g, indexing="ij"); bm = stoffa.bm_griglia(np.stack([X_, Y_, np.zeros_like(X_)], -1), verso=(0, 0, -1))   # spessore sotto
pezzo("pavimento", bm, 0.004, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TER_B[0], foglio=0.012, extra=colore_pav)
for nome, a0, a1, b0, b1 in IMPR_P:
    xs_ = np.arange(a0, a1 + 1e-6, 0.0034); ys_ = np.arange(b0, b1 + 1e-6, 0.0034); X_, Y_ = np.meshgrid(xs_, ys_, indexing="ij")
    pezzo(nome, stoffa.bm_griglia(np.stack([X_, Y_, np.full_like(X_, 0.0008)], -1), verso=(0, 0, -1)), 0.004, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TER_B[0], foglio=0.0006, extra=colore_pav)
hw = max([2.3, float(VMAX[2]) + 0.4] + [r[4] + 0.25 for r in IMPR_M]); zs_g = np.r_[np.arange(0.0, hw, passo_g), hw]; X_, Z_ = np.meshgrid(xs_g, zs_g, indexing="ij")
pietra = lambda X, Z: (Z < 0.45) * (np.abs(((X / 0.26 + 0.5 * np.floor(Z / 0.14)) % 1) - 0.5) < 0.46) * (np.abs((Z / 0.14) % 1 - 0.5) < 0.42)
Yw = np.full_like(X_, YW) - 0.006 * pietra(X_, Z_)
tieni = None
if DOVE == "muro" and TELO == "cortina":          # vano della porta
    Lp, Hp = PORTA; xc = 0.5 * (X_[1:, 1:] + X_[:-1, :-1]); zc = 0.5 * (Z_[1:, 1:] + Z_[:-1, :-1]); tieni = ~((np.abs(xc) < Lp / 2 + 0.1) & (zc < Hp + 0.14))
bm = stoffa.bm_griglia(np.stack([X_, Yw, Z_], -1), tieni, verso=(0, 1, 0))   # spessore dietro
def colm(P, N, c):
    X, Z = P[:, 0], P[:, 2]
    c = mixv(c, np.ones(len(P)), TIN["intonaco"], 0.95); c = mixv(c, smooth(0.45, 0.75, rumore(P, 3, 4, 421)), TIN["intonaco_scuro"], 0.45)
    zoc = Z < 0.45; st = pietra(X, Z).astype(float)
    cz = TIN["ciottolo"] * (0.75 + 0.35 * rumore(P, 7, 3, 422)[:, None]); cz = mixv(cz, 1 - st, TIN["intonaco_scuro"] * 0.7, 0.9)
    c = np.where(zoc[:, None], cz, c)
    return mixv(c, smooth(0.8, 0.45, Z) * smooth(0.4, 0.8, rumore(P, 5, 3, 423)), TIN["fango"], 0.3)
pezzo("muro", bm, 0.004, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["intonaco"], foglio=0.012, extra=colm); unisci("muro", "pavimento")
for nome, a0, a1, z0, z1 in IMPR_M:
    xs_ = np.arange(a0, a1 + 1e-6, 0.0034); zs_ = np.arange(z0, z1 + 1e-6, 0.0034); X_, Z_ = np.meshgrid(xs_, zs_, indexing="ij")
    bm = stoffa.bm_griglia(np.stack([X_, np.full_like(X_, YW - 0.0008), Z_], -1), verso=(0, 1, 0))
    pezzo(nome, bm, 0.004, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["intonaco"], foglio=0.0006, extra=colm); unisci(nome, "muro")
difetto(TELO, f"{tit}, {STATO.replace('_', ' ')}, su {DOVE}; {FIB}, {TINTA.replace('_', ' ')}, {DIS.replace('_', ' ')}, {ORLI.replace('_', ' ')}, {TESS.replace('_', ' ')}",
        "telo, stato, dove, fibra, tinta, disegno, orli e tessitura dalla scheda delle variabili")
