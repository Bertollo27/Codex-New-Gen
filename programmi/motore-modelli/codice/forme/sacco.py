# Forma della macrocategoria SACCO (sacco pieno in piedi, sacco coricato, sacco vuoto piegato, bisaccia doppia, sacchetto legato).
# Struttura minima: un involucro di tela (o cuoio) che prende la forma di ciò che contiene, chiuso in cima (legato o cucito)
# o aperto col bordo arrotolato. Tutto il resto viene dalla scheda delle variabili (ricerca-reale/schede-variabili/sacco.json,
# mappata in regole/sacco.json): forma, contenuto, chiusura, segni, posizione, tela.
# La esegue l'anello «forma» della catena con R, CTX, SEME_P. Asse Z in alto, davanti -Y.
# Ogni sacco si costruisce in piedi, nelle sue coordinate (fondo a z = 0), come una griglia (anelli × giro) con le pieghe
# scolpite: pancia che si siede sul fondo, spalle che si stringono nelle pieghe verso il collo legato, cresta di cucitura o
# bordo arrotolato. Il sacco coricato è lo stesso sacco girato e «seduto» sotto il suo peso (fondo piatto, fianchi che si
# allargano). La posa lo porta al suo posto (pila, muro, carro, basto, mulino); i colori si calcolano nelle coordinate del sacco.
import bpy, bmesh, math, json, os
import numpy as np
from legno import *
import legno
from regole import CARTELLA_REGOLE

def _matd(nome): return json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", nome + ".json"), encoding="utf-8"))
def _mat(nome): return {k: lin(v) for k, v in _matd(nome)["colori"].items()}
TIN = _mat("tinte-contenuti_e_segni"); FER = _mat("metallo-ferro_battuto")
TER_B = [lin(t) for t in _matd("terra-battuta-bruna")["tinte"]]

FORMA = R.scheda("forma") or "sacco_pieno_in_piedi"; CON = R.scheda("contenuto") or "grano"; CHI = R.scheda("chiusura") or "legato_in_cima"
SEG = R.scheda("segni") or "niente"; POS = R.scheda("posizione") or "impilati"; TELA = R.scheda("tela") or "canapa"
_var = R.registro.get("variabili", {})
def non_si_applica(g, perche):
    if g in _var: _var[g]["stato"] = f"non si applica: {perche}"
RR = R.caso("sacco")
def mixv(c, m, col, f=1.0):
    """Come mescola, ma col colore di arrivo anche per vertice."""
    m = np.asarray(m, float)[:, None] * f; return c * (1 - m) + np.asarray(col) * m

# ---------------------------------------------------------------- coerenze che la scelta del master può aver scavalcato
if FORMA == "sacco_vuoto_piegato" and CON != "vuoto": non_si_applica("contenuto", "il sacco piegato è vuoto"); CON = "vuoto"
if CON == "vuoto" and FORMA != "sacco_vuoto_piegato": non_si_applica("forma", "un sacco vuoto si piega"); FORMA = "sacco_vuoto_piegato"
if FORMA == "bisaccia_doppia" and POS != "sulla_soma": non_si_applica("posizione", "la bisaccia sta a cavallo del basto"); POS = "sulla_soma"
if POS == "sulla_soma" and FORMA in ("sacco_pieno_in_piedi", "sacco_vuoto_piegato"):
    non_si_applica("forma", "sul basto il sacco va coricato a cavallo"); FORMA = "sacco_coricato"
if CHI == "ripiegato" and FORMA != "sacco_pieno_in_piedi": non_si_applica("chiusura", "solo un sacco in piedi sta aperto"); CHI = "legato_in_cima"
if CHI == "cucito" and FORMA in ("sacchetto_legato", "bisaccia_doppia"): non_si_applica("chiusura", "si chiude a laccio"); CHI = "legato_in_cima"
if FORMA == "sacco_vuoto_piegato": non_si_applica("chiusura", "il sacco vuoto è piegato, non chiuso")
if FORMA == "sacchetto_legato" and CHI != "legato_in_cima": CHI = "legato_in_cima"
if TELA == "cuoio" and FORMA in ("sacco_pieno_in_piedi", "sacco_coricato", "sacco_vuoto_piegato"):
    non_si_applica("tela", "il cuoio fa bisacce e sacchetti"); TELA = "canapa"
if CON in ("lana", "rape_o_cipolle") and FORMA == "sacchetto_legato": non_si_applica("contenuto", "non sta in un sacchetto"); CON = "legumi"
if SEG == "farina_sparsa" and CON not in ("farina", "grano"): non_si_applica("segni", "niente farina da spargere"); SEG = "niente"
if POS == "mulino_o_granaio" and CON in ("lana", "carbone", "sale", "rape_o_cipolle"): non_si_applica("posizione", "al mulino vanno grano, farina e legumi"); POS = "impilati"

TOPPE = R.segno("toppe"); SPORCO = R.segno("sporco_al_fondo"); SBIAD = R.segno("sbiadito")
COL_T = {"canapa": TIN["canapa"], "lino_grezzo": TIN["lino_grezzo"], "juta": TIN["juta"], "cuoio": TIN["cuoio"]}[TELA]
if SBIAD: COL_T = COL_T * (1 - 0.25 * SBIAD) + TIN["grigio_esposto"] * 0.25 * SBIAD
COL_C = {"grano": TIN["grano"], "farina": TIN["farina"], "lana": TIN["lana_grezza"], "legumi": TIN["legumi"], "carbone": TIN["carbone"],
         "sale": TIN["sale"], "rape_o_cipolle": TIN["cipolla"], "vuoto": TIN["polvere"]}[CON]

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
def cumulo(cx, cy, z0, lx, ly, h, esp=2.6, gonfio=0.0, base=0.98, giri=None):
    bm = bmesh.new(); n = giri or int(np.clip(2 * (lx + ly) / 0.01, 20, 160)); an = []
    th = np.linspace(0, 2 * math.pi, n, endpoint=False); ca, sa = np.cos(th), np.sin(th)
    def se(c): return np.sign(c) * np.abs(c) ** (2 / esp)
    for t in np.linspace(0, 1, 12):
        k = base if t == 0 else math.sqrt(max(0.0, 1 - t ** 2)) * (1 + gonfio * math.sin(math.pi * min(1, t * 1.6)))
        an.append([bm.verts.new((cx + lx / 2 * k * se(a), cy + ly / 2 * k * se(b), z0 + h * t)) for a, b in zip(ca, sa)])
    top = bm.verts.new((cx, cy, z0 + h))
    for A, Bn in zip(an, an[1:]):
        for i in range(n): bm.faces.new((A[i], A[(i + 1) % n], Bn[(i + 1) % n], Bn[i]))
    bm.faces.new(an[0][::-1])
    for i in range(n): bm.faces.new((an[-1][i], an[-1][(i + 1) % n], top))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm
def ogg(nome, bm, vox, colore, posa=None, extra=None, foglio=None):
    pezzo(nome, bm, vox, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=colore, posa=posa, extra=extra, foglio=foglio)
def legno_(nome, bm, vox=0.004, asse=0, posa=None, extra=None):
    pezzo(nome, bm, vox, asse, smusso=0.003, spigoli=0.0015, posa=posa, extra=extra)
def trasla(dx, dy, dz, rz=0.0, rx=0.0):
    M = rot("z", rz) @ rot("x", rx); return lambda P: P @ M.T + np.array([dx, dy, dz])

# ---------------------------------------------------------------- colore della tela (nelle coordinate del sacco)
def colore_tela(frame="piedi", Hs=0.8, marchio=False, toppa=None, farina=False):
    def f(P, N, c):
        X, Y, Z = P[:, 0], P[:, 1], P[:, 2]
        if TELA == "cuoio":
            c = c * (0.93 + 0.1 * rumore(P, 6, 3, 81)[:, None]); c = mescola(c, smooth(0.0, 0.5, N[:, 2]) * 0.3, TIN["cuoio_scuro"], 0.5)
        else:
            # trama grossa: fili diritti nei due versi, più qualche filo più scuro
            a = rumore(P * [1, 1, 12], 30, 2, 82); b = rumore(P * [12, 12, 1], 30, 2, 83)
            c = c * (0.93 + 0.07 * a[:, None] + 0.05 * b[:, None])
            c = mescola(c, smooth(0.8, 0.95, rumore(P * [1, 1, 30], 12, 2, 84)), TIN["canapa_scura"] if TELA != "juta" else TIN["juta"] * 0.7, 0.35)
        if frame == "piedi":
            cuc = (X < 0) & (np.abs(Y) < 0.004)
            c = mixv(c, cuc, c * 0.6, 0.7)
            if SPORCO: c = mescola(c, smooth(0.09, 0.0, Z), TIN["fango"], 0.6 * SPORCO)
        else:
            if SPORCO: c = mescola(c, smooth(0.04, 0.0, Z), TIN["fango"], 0.6 * SPORCO)
        if farina: c = mescola(c, smooth(0.25 * Hs, 0.0, Z if frame == "piedi" else Z * 2) * smooth(0.35, 0.7, rumore(P, 9, 3, 85)), TIN["farina"], 0.85)
        if marchio:
            if frame == "piedi": u, w, fr = X, Z - Hs * 0.45, smooth(-0.3, -0.6, N[:, 1])
            else: u, w, fr = X, Y, smooth(0.3, 0.6, N[:, 2])
            rr = np.sqrt(u ** 2 + w ** 2); m = (np.abs(rr - 0.075) < 0.009) | ((np.abs(u) < 0.008) & (rr < 0.075)) | ((np.abs(w - 0.02) < 0.008) & (rr < 0.075)) | ((np.abs(u - w * 0.6 - 0.035) < 0.008) & (w > 0.02) & (rr < 0.075))
            ink = TIN["marchio"] if "marchio" in TIN else TIN["pittura_rossa"]
            c = mescola(c, m.astype(float) * fr * (0.75 + 0.25 * rumore(P, 40, 2, 86)), ink, 0.9)
        if toppa is not None:
            u0, w0, lu, lw = toppa
            if frame == "piedi": u, w = np.arctan2(Y, X), Z
            else: u, w = X, Y
            m = (np.abs(u - u0) < lu) & (np.abs(w - w0) < lw); bordo = m & ((np.abs(np.abs(u - u0) - lu) < 0.012 * (1 if frame != "piedi" else 6)) | (np.abs(np.abs(w - w0) - lw) < 0.012))
            c = mescola(c, m.astype(float), (TIN["lino_grezzo"] if TELA != "lino_grezzo" else TIN["canapa"]) * 0.95, 0.85)
            c = mescola(c, bordo.astype(float), TIN["corda"] * 0.55, 0.8)
        return c
    return f

# ---------------------------------------------------------------- il corpo del sacco (griglia), nelle sue coordinate
def corpo_scolpito(W, H, chi, cont, seme, piatto=1.0):
    """Ritorna (P griglia anelli × giro, aperto) ; fondo a z = 0, asse z. piatto < 1 schiaccia davanti-dietro (tasche della bisaccia)."""
    rg = np.random.default_rng(seme); R0 = W / math.pi * (1.04 if W > 0.3 else 1.3); nth = int(np.clip(2 * math.pi * R0 * 1.1 / 0.0048, 72, 240))
    TH = np.linspace(0, 2 * math.pi, nth, endpoint=False); rows = []          # (z, r, ampiezza pieghe, schiaccia_b)
    for s in np.linspace(0, 1, max(8, int(R0 / 0.006))): rows.append((0.022 * s ** 6, 0.002 + (R0 * 0.93 - 0.002) * s ** 0.9, 0.0, 1.0))
    for a in np.linspace(0, math.pi / 2, 9)[1:]: rows.append((0.022 + 0.06 * math.sin(a) ** 1.2, R0 * 0.93 + R0 * 0.13 * (1 - math.cos(a)), 0.0, 1.0))
    Hb = H * {"legato_in_cima": 0.66, "cucito": 0.8, "ripiegato": 0.84}[chi]
    nb = max(10, int((Hb - 0.082) / 0.005))
    for t in np.linspace(0, 1, nb)[1:]: rows.append((0.082 + (Hb - 0.082) * t, R0 * (1.06 - 0.1 * t) + R0 * 0.035 * math.sin(math.pi * t), 0.0, 1.0))
    Rb = rows[-1][1]; aperto = chi == "ripiegato"
    if chi == "legato_in_cima":
        rn = 0.022 * W / 0.5 + 0.008; Hn = H * 0.9
        for t in np.linspace(0, 1, max(8, int((Hn - Hb) / 0.004)))[1:]:
            r = rn + (Rb - rn) * math.cos(t * math.pi / 2) ** 1.3; rows.append((Hb + (Hn - Hb) * (1 - (1 - t) ** 1.4), r, 0.014 * (W / 0.5) * (1 - r / Rb) ** 0.9, 1.0))
        for t in np.linspace(0, 1, 5)[1:]: rows.append((Hn + 0.022 * t, rn * 0.92, 0.004, 1.0))
        for t in np.linspace(0, 1, 10)[1:]: rows.append((Hn + 0.022 + (H - Hn - 0.022) * t, rn + 0.04 * (W / 0.5) * math.sin(t * math.pi * 0.9) ** 0.6 * (1 - t) ** 0.3 + 0.002, 0.009 * (W / 0.5), 1.0))
    elif chi == "cucito":
        for t in np.linspace(0, 1, max(8, int((H - Hb) / 0.004)))[1:]:
            rows.append((Hb + (H - Hb) * (1 - (1 - t) ** 1.6), Rb * (1 + 0.16 * t), 0.006 * t, max(0.012, (1 - t) ** 1.25)))
        rows.append((H + 0.006, Rb * 1.12, 0.002, 0.008)); rows.append((H + 0.01, Rb * 1.08, 0.0, 0.002))
    else:
        rc = 0.013
        for a in np.linspace(0, math.pi, 12)[1:]: rows.append((Hb + rc * math.sin(a), Rb + rc * (1 - math.cos(a)), 0.003, 1.0))
        for t in np.linspace(0, 1, 10)[1:]: rows.append((Hb - 0.07 * t, Rb + 2 * rc + 0.004 * t, 0.002 + 0.002 * t, 1.0))
    Z = np.array([r[0] for r in rows]); Rr = np.array([r[1] for r in rows]); A = np.array([r[2] for r in rows]); Bq = np.array([r[3] for r in rows])
    T_, Z_ = np.meshgrid(TH, Z, indexing="xy"); Rm = Rr[:, None] * np.ones_like(T_)
    Np = int(rg.integers(9, 14)); ph = rg.uniform(0, 2 * math.pi)
    d = A[:, None] * np.sin(Np * T_ + ph + 3.0 * np.sin(Z_ * 9)) * (0.7 + 0.3 * np.sin(2.3 * Np * T_ + 1.7))
    # grinze lente sulla pancia e sul fondo seduto
    Pp = np.stack([np.cos(T_) * Rm, np.sin(T_) * Rm, Z_], -1).reshape(-1, 3)
    d += (0.0035 * rumore(Pp, 6, 3, seme % 97 + 3).reshape(T_.shape) - 0.0017) * (Z_ > 0.03) * (1 - 0.6 * (A[:, None] > 0))
    if cont == "lana": d += 0.012 * (rumore(Pp, 4, 2, seme % 89 + 5).reshape(T_.shape) - 0.5) * (Z_ > 0.06) * (Z_ < Hb)
    if cont == "carbone": d += 0.005 * np.abs(rumore(Pp, 9, 2, seme % 83 + 7).reshape(T_.shape) - 0.5) * (Z_ > 0.05) * (Z_ < Hb)
    if cont == "rape_o_cipolle":
        for k in range(int(28 * H / 0.85)):
            t0 = rg.uniform(0, 2 * math.pi); z0 = rg.uniform(0.1, Hb * 0.95); rad = rg.uniform(0.035, 0.05)
            dth = np.angle(np.exp(1j * (T_ - t0))) * Rm
            d += 0.022 * np.exp(-((dth ** 2 + (Z_ - z0) ** 2) / rad ** 2)) * (Z_ < Hb)
    if cont in ("grano", "legumi", "sale", "farina"): d += 0.0025 * (rumore(Pp, 3, 2, seme % 79 + 9).reshape(T_.shape) - 0.5)
    Re = np.maximum(Rm + d, 0.0015)
    X = Re * np.cos(T_) * 1.1; Y = Re * np.sin(T_) * 0.9 * piatto * Bq[:, None]
    return np.stack([X, Y, Z_], -1), aperto, Hb, Rb

def coricato_scolpito(P, seme):
    """Gira il sacco su un fianco (asse lungo X) e lo fa sedere sotto il suo peso: fondo piatto a z = 0, fianchi allargati."""
    H = P[..., 2].max(); Q = P.copy(); x, y, z = Q[..., 0].copy(), Q[..., 1].copy(), Q[..., 2].copy()
    Q[..., 0] = z - H * 0.45; Q[..., 1] = y; Q[..., 2] = x
    z = Q[..., 2]; z0, z1 = z.min(), z.max(); h = z1 - z0; zc = z0 + 0.42 * h
    low = np.clip((zc - z) / (zc - z0), 0, 1)
    Q[..., 1] *= 1 + 0.16 * low ** 0.7
    z = np.where(z < zc, zc + (z - zc) * 0.5, zc + (z - zc) * 0.82)
    zb = zc - 0.17 * h; z = np.maximum(z, zb + 0.0003 * np.sin(Q[..., 0] * 60) * 0); Q[..., 2] = z - zb
    return Q


# ---------------------------------------------------------------- il sacco che si riempie (stoffa simulata)
# Come un sacco vero (foto di sacchi di grano in piedi e coricati, sacchetti legati): una tela piana cucita a tubo col fondo
# piatto; il contenuto la spinge fuori mentre «cresce» dentro (nucleo), la gravità la fa sedere sul fondo; il legaccio stringe
# l'anello del collo e la tela in più fa le pieghe a raggiera, il ciuffo sopra resta arruffato. Le pieghe nascono dalla
# simulazione (codice/stoffa.py), non sono disegnate. Il contenuto dà la forma del nucleo: grano, legumi, sale e farina
# si siedono lisci e allargano il fondo, la lana gonfia tonda, rape e cipolle fanno bozzi, il carbone spigoli.
import stoffa
_CACHE_SACCHI = {}
MAT_SACCO = "tela_sacco"
SCALA_SACCO = {"flessione": 6.0, "tensione": 60} if TELA == "cuoio" else {"flessione": 0.9}     # il cuoio piega largo          # canapa, juta e lino grezzo da sacco: tela fitta e pesante

def _ellisse(a, b, n):
    t = np.linspace(0, 2 * math.pi, 1500); x, y = a * np.cos(t), b * np.sin(t)
    d = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(y)))]; q = np.linspace(0, d[-1], n, endpoint=False)
    return np.interp(q, d, x), np.interp(q, d, y)
def _a_per_perimetro(b, per):
    lo, hi = 0.005, per / 2
    for _ in range(36):
        a = (lo + hi) / 2; x, y = _ellisse(a, b, 300); p = np.sum(np.hypot(np.diff(np.r_[x, x[0]]), np.diff(np.r_[y, y[0]])))
        lo, hi = (a, hi) if p < per else (lo, a)
    return a

def corpo(W, H, chi, cont, seme, piatto=1.0, steso=False):
    """Ritorna (P griglia anelli × giro, aperto, Hb, Rb) come corpo_scolpito; steso=True: il sacco già coricato (asse lungo X,
    fondo seduto a z = 0), simulato steso perché il contenuto si sieda sul fianco."""
    chiave = (round(W, 4), round(H, 4), chi, cont, int(seme), round(piatto, 3), steso)
    if chiave in _CACHE_SACCHI: return tuple(np.copy(v) if isinstance(v, np.ndarray) else v for v in _CACHE_SACCHI[chiave])
    if TELA == "cuoio":
        # il cuoio non fa le pieghe della tela: tasca rigida, si scolpisce (foto di bisacce di cuoio: fianchi tesi, angoli tondi)
        P, ap, hb, rb = corpo_scolpito(W, H, chi, cont, seme, piatto); return P, ap, hb, rb
    if W < 0.4:
        # sacchetti piccoli: la simulazione a maglia minuta è instabile (pieghe a grumi); si simula il sacco in grande e si
        # riduce: le pieghe restano proporzionate, come in un sacchetto di tela fitta
        k_ = 0.5 / W; P, ap, hb, rb = corpo(W * k_, H * k_, chi, cont, seme, piatto, steso)
        ris = (P / k_, ap, hb / k_, rb / k_); _CACHE_SACCHI[chiave] = ris
        return tuple(np.copy(v) if isinstance(v, np.ndarray) else v for v in ris)
    rg = np.random.default_rng(seme); per = 2 * W
    piccolo = W < 0.3
    nth = 56 if piccolo else 72; cella = per / nth
    aperto = chi == "ripiegato"
    Hb = H * {"legato_in_cima": 0.66, "cucito": 0.8, "ripiegato": 0.84}[chi]
    Ht = Hb if aperto else (H * 0.97 if chi == "legato_in_cima" else H)          # quanta tela sale (il ripiegato la arrotola)
    nr = max(16, int(Ht / cella) + 1); Z = np.linspace(0, Ht, nr); P0 = np.zeros((nr, nth, 3))
    for i, z in enumerate(Z):
        b = (0.002 + 0.25 * W * min(1.0, z / (0.3 * W)) ** 0.7) * piatto
        a = _a_per_perimetro(b, per); x, y = _ellisse(a, b, nth); P0[i] = np.c_[x, y, np.full(nth, z + 0.004)]
    # nucleo del contenuto: perimetro un po' meno della tela, alto fino alle spalle
    k_per = {"lana": 0.95, "rape_o_cipolle": 0.9, "carbone": 0.88}.get(cont, 0.9)
    xe, ye = _ellisse(1.12, 0.86 * piatto, 400); per_u = np.sum(np.hypot(np.diff(np.r_[xe, xe[0]]), np.diff(np.r_[ye, ye[0]])))
    r0 = k_per * per / per_u                      # il nucleo sta nella tela anche nelle tasche schiacciate della bisaccia
    Hc = {"legato_in_cima": 0.79 * H, "cucito": 0.86 * H}.get(chi, Hb * 0.93)   # pieno fin sotto il legaccio
    nzc, ntc = 44, 96; THc = np.linspace(0, 2 * math.pi, ntc, endpoint=False); Vn = []
    seduto = {"lana": 0.1, "farina": 0.14, "sale": 0.12}.get(cont, 0.1)          # quanto si allarga il fondo sotto il peso
    for z in np.linspace(0, Hc, nzc):
        t = z / Hc; r = r0 * (1 + seduto - 2 * seduto * t + 0.04 * math.sin(math.pi * t))
        r = r * (1 - max(0.0, (t - 0.72) / 0.28) ** 2.0) ** 0.5 * min(1.0, (0.015 + z) / ((0.12 if steso else 0.07) * W)) ** (0.35 if steso else 0.45)   # fondo tondo ma seduto: la cucitura piatta fa le orecchie
        for th in THc: Vn.append([max(r, 0.006) * math.cos(th) * 1.12, max(r, 0.006) * math.sin(th) * 0.86 * piatto, z + 0.003])
    Vn = np.array(Vn)
    if cont in ("rape_o_cipolle", "carbone"):
        n_b = {"rape_o_cipolle": 26, "carbone": 34, "lana": 6}[cont]; ampi = {"rape_o_cipolle": 0.022, "carbone": 0.014, "lana": 0.02}[cont]
        rad = {"rape_o_cipolle": 0.045, "carbone": 0.03, "lana": 0.12}[cont]
        cc = Vn.mean(0); dirs = Vn - [cc[0], cc[1], Vn[:, 2]][0:2] + [0, 0, 0] if False else None
        for _ in range(int(n_b * H / 0.85)):
            th0 = rg.uniform(0, 2 * math.pi); z0 = rg.uniform(0.08, Hc * 0.9)
            p0 = np.array([r0 * 1.12 * math.cos(th0), r0 * 0.86 * math.sin(th0), z0]); d2 = np.sum((Vn - p0) ** 2, 1)
            radial = Vn.copy(); radial[:, 2] = 0; radial /= np.linalg.norm(radial, axis=1, keepdims=True) + 1e-9
            prof = np.exp(-d2 / rad ** 2) if cont != "carbone" else np.clip(1 - np.sqrt(d2) / rad, 0, 1)
            Vn += radial * (ampi * prof)[:, None]
    Fn = [(i * ntc + j, i * ntc + (j + 1) % ntc, (i + 1) * ntc + (j + 1) % ntc, (i + 1) * ntc + j) for i in range(nzc - 1) for j in range(ntc)]
    c0 = len(Vn); c1 = c0 + 1; Vn = np.vstack([Vn, [0, 0, Vn[0, 2]], [0, 0, Vn[-1, 2] + 0.005]])
    for j in range(ntc): Fn.append(((j + 1) % ntc, j, c0)); Fn.append(((nzc - 1) * ntc + j, (nzc - 1) * ntc + (j + 1) % ntc, c1))
    # chiusure: legaccio (anello stretto + ciuffo arruffato), cucitura piatta, bordo arrotolato
    fermi = {}
    if chi == "legato_in_cima":
        Hn = H * 0.9; rn = 0.022 * W / 0.5 + 0.008; i_n = int(np.argmin(np.abs(Z - Hn)))
        tilt = rg.uniform(-1, 1, 2) * 0.012
        for j in range(nth):
            a = 2 * math.pi * j / nth; fermi[(i_n, j)] = (rn * 1.1 * math.cos(a), rn * 0.9 * math.sin(a), Hn)
            for di, (fr, dz) in ((2, (1.7, 0.025)), (nr - 1 - i_n, (1.15, 0.05))):
                ii = min(nr - 1, i_n + di)
                if ii <= i_n: continue
                ra = rn * fr * (1 + 0.35 * math.sin(3 * a + seme) + 0.2 * rg.uniform(-1, 1))
                fermi[(ii, j)] = (ra * 1.1 * math.cos(a) + tilt[0] * dz / 0.025, ra * 0.9 * math.sin(a) + tilt[1] * dz / 0.025, Hn + dz * (0.8 + 0.4 * rg.random()))
    elif chi == "ripiegato":
        Rb_ = r0 * 1.06; fb = rg.uniform(0, 2 * math.pi, 3)
        for j in range(nth):
            a = 2 * math.pi * j / nth; rr_ = Rb_ * (1 + 0.035 * math.sin(2 * a + fb[0]) + 0.02 * math.sin(5 * a + fb[1]))
            fermi[(nr - 1, j)] = (rr_ * 1.12 * math.cos(a), rr_ * 0.86 * math.sin(a) * piatto, Hb + 0.012 * math.sin(3 * a + fb[2]))
    cuci = [0] + ([nr - 1] if chi == "cucito" else [])           # fondo cucito; la bocca cucita si cuce come il fondo
    def gira(X):
        # coricato sulla faccia larga: l'asse del sacco va lungo X, la faccia larga (asse y in piedi) guarda in basso
        X = np.asarray(X, float); return np.stack([X[..., 2] - 0.45 * H, X[..., 0], X[..., 1]], -1)
    if steso:
        zb = r0 * 0.86 + 0.01
        P0 = gira(P0); P0[..., 2] += zb
        Vn = gira(Vn)
        Vn[:, 2] = np.where(Vn[:, 2] < 0, Vn[:, 2] * 0.5, Vn[:, 2] * 0.78); Vn[:, 1] *= 1.1; Vn[:, 2] -= Vn[:, 2].min() - 0.004
        fermi = {k: tuple(gira(np.array(v)) + [0, 0, zb]) for k, v in fermi.items()}
    pav = (np.array([(-3, -3, 0), (3, -3, 0), (3, 3, 0), (-3, 3, 0)], float), [(0, 1, 2, 3)])
    cen_n = Vn.mean(0)          # il contenuto cresce dal mezzo
    P = stoffa.simula_riempito(P0, (Vn, Fn, cen_n), [pav], fermi, MAT_SACCO, fotogrammi=80, cresce=40,
                               distanza=0.0025, qualita=8, cuciture=cuci, scala_materiale=SCALA_SACCO)
    if aperto:
        # bordo arrotolato in cima: la tela continua oltre l'anello fermo e si avvolge in fuori
        top = P[-1]; c_ = top.mean(0); extra = []; ja = np.linspace(0, 2 * math.pi, len(top), endpoint=False); fr = rg.uniform(0, 6, 4)
        rc = 0.011 + 0.004 * np.sin(3 * ja + fr[0]) + 0.002 * np.sin(7 * ja + fr[1])          # arrotolato a mano: grosso dove la tela abbonda
        cala = 0.045 + 0.025 * (0.5 + 0.5 * np.sin(2 * ja + fr[2])) + 0.01 * np.sin(9 * ja + fr[3])   # il lembo che ricade, ora lungo ora corto
        d = top - [c_[0], c_[1], top[:, 2].mean()]; d[:, 2] = 0; d /= np.linalg.norm(d, axis=1, keepdims=True)
        for a in np.linspace(0, math.pi, 10)[1:]:
            extra.append(top + d * (rc * (1 - math.cos(a)))[:, None] + np.c_[0 * rc, 0 * rc, rc * math.sin(a)])
        for t in np.linspace(0, 1, 6)[1:]:
            extra.append(top + d * (2 * rc + 0.004 * t + 0.003 * t * np.sin(11 * ja))[:, None] - np.c_[0 * rc, 0 * rc, cala * t])
        P = np.concatenate([P, np.array(extra)], 0)
    k = 3 if not piccolo else 2
    Pc = np.concatenate([P, P[:, :1]], 1); Pd = stoffa.infittisci(Pc, k)[:, :-1]
    zmin = Pd[..., 2].min(); Pd[..., 2] -= zmin
    if steso: Rb = float(np.ptp(Pd[..., 1])) / 2
    else:
        sp = Pd[np.abs(Pd[..., 2] - Hb) < 0.03]; Rb = float(np.median(np.hypot(sp[:, 0] / 1.1, sp[:, 1] / 0.9))) if len(sp) else r0
    ris = (Pd, aperto, Hb - zmin, Rb); _CACHE_SACCHI[chiave] = ris
    return tuple(np.copy(v) if isinstance(v, np.ndarray) else v for v in ris)

def coricato(P, seme):
    return P          # il sacco coricato ora si simula già steso (corpo(..., steso=True))

def carne(P, aperto):
    bm = griglia_pts(P, chiudi_j=True)
    if aperto:
        c_ = P.reshape(-1, 3).mean(0); f0 = next(iter(bm.faces)); fc = np.array(f0.calc_center_median())
        for f in bm.faces:
            fc = np.array(f.calc_center_median()); break
    return bm

# ---------------------------------------------------------------- un sacco intero (corpo + legaccio + contenuto visibile)
PEZZI = []      # (nome, punti nel mondo per misure) dei sacchi fatti
CORDA = TIN["corda"]
def un_sacco(nome, forma, W, H, posa_m, seme, marchio=False, toppa=None, farina=False, piatto=1.0, chi=None):
    """posa_m: funzione P(locale, sacco già girato se coricato) -> mondo. Ritorna i punti nel mondo (per contatti e misure)."""
    chi = chi or CHI
    if forma == "sacchetto_legato": chi = "legato_in_cima"
    P, aperto, Hb, Rb = corpo(W, H, chi, CON, seme, piatto, steso=forma == "sacco_coricato")
    frame = "steso" if forma == "sacco_coricato" else "piedi"
    if forma == "bisaccia_doppia": P[..., 2] += H - P[..., 2].max()          # la tasca pende dalla cucitura sotto la fascia
    Pw = posa_m(P.reshape(-1, 3)).reshape(P.shape)
    bm = griglia_pts(P, chiudi_j=True)
    ex = colore_tela(frame, H, marchio, toppa, farina)
    # foglio di tela (anche chiuso): normali verso fuori dal centro del sacco, lo spessore va verso dentro
    cen = P.reshape(-1, 3).mean(0); fl = list(bm.faces); fs = fl[len(fl) // 3]; fc = np.array(fs.calc_center_median())
    if np.dot(np.array(fs.normal), fc - cen) > 0:
        for f in bm.faces: f.normal_flip()
    ogg(nome, bm, 0.004, COL_T, posa=posa_m, foglio=0.003, extra=ex)
    if chi == "legato_in_cima":
        Hn = H * 0.9
        # il legaccio va sul collo vero della stoffa simulata: l'anello più stretto nella parte alta del sacco
        cr = P.mean(1); rr_ = np.array([np.mean(np.linalg.norm(P[i] - cr[i], axis=1)) for i in range(len(P))])
        alto = np.arange(len(P)) > len(P) * 0.6; i_c = int(np.argmin(np.where(alto, rr_, 1e9))); rn = float(rr_[i_c]) + 0.0015
        th = np.linspace(0, 2 * math.pi, 40); giri = []
        for k in range(3): giri.append(np.c_[rn * 1.1 * np.cos(th) * 1.0, rn * 0.9 * np.sin(th), np.full(40, Hn + 0.004 + 0.006 * k)])
        coda = fitto([(rn * 1.1, 0, Hn + 0.01), (rn * 1.1 + 0.03, -0.01, Hn - 0.02), (rn * 1.1 + 0.045, -0.02, Hn - 0.09)], 0.004)
        bmc = bmesh.new()
        for g in giri: tubo_in(bmc, g, 0.0032, 6)
        tubo_in(bmc, coda, 0.003, 6); bmesh.ops.recalc_face_normals(bmc, faces=bmc.faces)
        Q = np.array([v.co[:] for v in bmc.verts])
        if forma == "sacco_coricato":
            for v in bmc.verts:
                x, y, z = v.co; v.co = (z - H * 0.45, x, y)
        cn = np.array([0.0, 0.0, Hn + 0.01]) if forma != "sacco_coricato" else np.array([Hn + 0.01 - H * 0.45, 0.0, 0.0])
        sp = cr[i_c] - cn
        for v in bmc.verts: v.co = (v.co.x + sp[0], v.co.y + sp[1], v.co.z + sp[2])
        ogg(nome + "_laccio", bmc, 0.0016, CORDA, posa=posa_m); unisci(nome + "_laccio", nome)
    if aperto:
        # il contenuto si vede: colmo dentro il bordo arrotolato
        zf = Hb - 0.035; rr = Rb * 0.97; nth = int(np.clip(2 * math.pi * rr / 0.004, 60, 400)); TH = np.linspace(0, 2 * math.pi, nth, endpoint=False)
        dome = {"farina": 0.03, "grano": 0.045, "legumi": 0.04, "sale": 0.035, "carbone": 0.03, "rape_o_cipolle": 0.02, "lana": 0.07}.get(CON, 0.03)
        rows = []
        for u in np.linspace(1.0, 0.02, max(6, int(rr / 0.004))):
            x, y = rr * u * np.cos(TH) * 1.1, rr * u * np.sin(TH) * 0.9; z = np.full(nth, zf + dome * (1 - u ** 2))
            if CON in ("lana",): z = z + 0.02 * rumore(np.c_[x, y, np.zeros(nth)], 10, 2, 87)
            rows.append(np.c_[x, y, z])
        bmc = su(griglia_pts(np.array(rows), chiudi_j=True))
        def exc(P, N, c):
            if CON == "grano": return mescola(c, smooth(0.45, 0.8, rumore(P, 260, 1, 88)), TIN["paglia_scura"], 0.5)
            if CON == "legumi": return mescola(c, smooth(0.5, 0.6, rumore(P, 180, 1, 89)), TIN["legumi_chiari"], 0.8)
            if CON == "sale": return c * (0.92 + 0.12 * rumore(P, 300, 1, 90)[:, None])
            if CON == "carbone": return mescola(c, smooth(0.6, 0.9, rumore(P, 120, 1, 91)), TIN["carbone_lucido"], 0.7)
            if CON == "rape_o_cipolle": return mescola(c, np.ones(len(P)), TIN["fango"], 0.6)
            return c * (0.95 + 0.08 * rumore(P, 30, 2, 92)[:, None])
        ogg(nome + "_colmo", bmc, 0.004, COL_C, posa=posa_m, foglio=0.004, extra=exc); unisci(nome + "_colmo", nome)
        rg = np.random.default_rng(seme + 1); zm = lambda x, y: zf + dome * (1 - min(1.0, ((x / 1.1) ** 2 + (y / 0.9) ** 2) / rr ** 2))
        if CON in ("carbone", "rape_o_cipolle"):
            for k in range(9 if CON == "carbone" else 5):
                a = rg.uniform(0, 2 * math.pi); u = math.sqrt(rg.random()) * 0.7; x, y = rr * u * math.cos(a) * 1.1, rr * u * math.sin(a) * 0.9
                if CON == "carbone":
                    s_ = rg.uniform(0.03, 0.055); bmk = cumulo(0, 0, 0, s_, s_ * 0.8, s_ * 0.6, esp=1.4, base=1.0, giri=10)
                    for v in bmk.verts: v.co.x += 0.004 * math.sin(v.co.y * 200); v.co.z += 0.003 * math.cos(v.co.x * 230)
                    ogg(f"{nome}_carbone_{k + 1}", bmk, 0.002, TIN["carbone"], posa=(lambda P, x=x, y=y, a=a: posa_m((P @ rot("z", a).T) + np.array([x, y, zm(x, y) - 0.006]))),
                        extra=lambda P, N, c: mescola(c, smooth(0.5, 0.9, N[:, 2]), TIN["carbone_lucido"], 0.6))
                else:
                    prof = [(0, 0.002), (0.01, 0.025), (0.03, 0.036), (0.055, 0.028), (0.075, 0.008), (0.095, 0.002)]
                    ogg(f"{nome}_cipolla_{k + 1}", tornio(prof, lati=14), 0.002, TIN["cipolla"], posa=(lambda P, x=x, y=y, a=a: posa_m((P @ rot("x", 0.5).T @ rot("z", a).T) + np.array([x, y, zm(x, y) - 0.012]))),
                        extra=lambda P, N, c: mescola(c, smooth(0.3, 0.8, rumore(P * [1, 1, 6], 40, 2, 93)), TIN["cipolla_chiara"], 0.5))
                unisci(f"{nome}_{'carbone' if CON == 'carbone' else 'cipolla'}_{k + 1}", nome + "_colmo")
    PEZZI.append(nome)
    return Pw

def piegato(nome, L, W, th, posa_m, seme):
    """Sacco vuoto piegato, come nelle foto di sacchi di juta vuoti: il sacco schiacciato (due teli) piegato a metà, tela
    sottile che si posa con la stoffa simulata: piega tonda da un lato, orli che non combaciano, un angolo che si alza,
    grinze larghe. L'altezza finale si porta a th * 1.12 (le pile la usano come passo)."""
    rg = np.random.default_rng(seme); rf = 0.005; z0 = 0.004
    U, V = stoffa.griglia(2 * L + math.pi * rf, W, 0.012)
    th_ = (U - L) / rf
    x = np.where(U <= L, U - L / 2, np.where(th_ <= math.pi, L / 2 + rf * np.sin(np.clip(th_, 0, math.pi)), L / 2 - (U - L - math.pi * rf)))
    z = np.where(U <= L, z0, np.where(th_ <= math.pi, z0 + rf * (1 - np.cos(np.clip(th_, 0, math.pi))), z0 + 2 * rf))
    y = V - W / 2 + 0.01 * (U > L) * rg.uniform(-1, 1)                    # il telo di sopra un po' sfalsato
    sopra = U > L + math.pi * rf
    for _ in range(int(rg.integers(1, 3))):                                 # un angolo che si alza (tela che ha preso la piega)
        cx, cy = -L / 2 - math.pi * rf * 0.5, (W / 2) * (1 if rg.random() < 0.5 else -1)
        d = np.hypot(x - cx, y - cy); z = z + sopra * 0.035 * np.exp(-(d / (0.09 + 0.05 * rg.random())) ** 2)
    P0 = np.stack([x, y, z], -1)
    P0 = P0 + 0.004 * np.stack([rumore(np.c_[U.ravel(), V.ravel(), U.ravel() * 0], 3, 2, int(rg.integers(1, 999))).reshape(U.shape) - 0.5 for _ in range(3)], -1) * [1, 1, 0.4]
    pav = (np.array([(-2, -2, 0), (2, -2, 0), (2, 2, 0), (-2, 2, 0)], float), [(0, 1, 2, 3)])
    P = stoffa.simula(P0, [pav], None, "tela_sacco", 40, 20, distanza=0.0025, autocollisione=True)
    Pd = stoffa.infittisci(P, 3)
    zmin, zmax = Pd[..., 2].min(), Pd[..., 2].max(); Pd[..., 2] = (Pd[..., 2] - zmin) * (th * 1.12 / max(zmax - zmin, 1e-3))
    bm = stoffa.bm_griglia(Pd, verso=(0, 0, 1))
    ex = colore_tela("steso", th, False, None, False)
    ogg(nome, bm, 0.003, COL_T, posa=posa_m, foglio=0.0025, extra=lambda P, N, c: mescola(ex(P, N, c), (np.abs(P[:, 1]) > W / 2 - 0.012).astype(float), COL_T * 0.65, 0.6))
    PEZZI.append(nome)

# ---------------------------------------------------------------- misure del pezzo
if FORMA == "sacchetto_legato": WS, HS = R.misura("largo_sacchetto"), R.misura("alto_sacchetto")
elif FORMA == "bisaccia_doppia": WS, HS = R.misura("largo_bisaccia"), R.misura("alto_bisaccia")
else: WS, HS = R.misura("largo"), R.misura("alto_pieno")
if CON in ("lana",) and FORMA != "sacchetto_legato": HS *= 1.12; WS *= 1.06
MARCH = SEG == "marchio_dipinto"; FARINA = SEG == "farina_sparsa"
def toppa_caso():
    if not TOPPE: return None
    return (float(RR.uniform(-2.5, -0.6)), float(RR.uniform(0.2, 0.55)) * HS, 0.3 + 0.2 * TOPPE, 0.05 + 0.05 * TOPPE)
difetto("sacco", f"{FORMA.replace('_', ' ')} di {TELA.replace('_', ' ')}, {CON.replace('_', ' ')}, largo {WS:.2f} m, alto {HS:.2f} m", "forma, contenuto e tela dalla scheda delle variabili")
if TOPPE: difetto("tela", "una toppa cucita a punti grossi", R.dati["segni"]["toppe"]["motivo"])
if SPORCO: difetto("tela", "fondo sporco di terra", R.dati["segni"]["sporco_al_fondo"]["motivo"])
if SBIAD: difetto("tela", "tela ingrigita", R.dati["segni"]["sbiadito"]["motivo"])
if MARCH: difetto("segni", "marchio del mercante dipinto sul davanti", "segni della scheda delle variabili")

# ---------------------------------------------------------------- posizione: chi sta sotto i sacchi
IMPR_P, IMPR_M = [], []          # impronte fitte su pavimento e muro
def impronta_pav(nome, cx, cy, rx, ry, *parti):
    IMPR_P.append((nome, cx - rx, cx + rx, cy - ry, cy + ry)); unisci(nome, "pavimento")
    for p in parti: unisci(p, nome)
MURO = POS in ("contro_il_muro", "mulino_o_granaio"); YW = 0.0; ASSI = POS == "mulino_o_granaio"
BASE_Z = 0.0; EXT = [0.0, 0.0, 0.0, 0.0]      # ingombro a terra (x0, x1, y0, y1)
PRIMO = "sacco"

def piede(P):       # punti del fondo nel mondo: per l'impronta
    Q = P.reshape(-1, 3); m = Q[:, 2] < Q[:, 2].min() + 0.004; return Q[m]
def appoggia(nome, P, piano="pavimento"):
    q = piede(P); x0, y0 = q[:, :2].min(0); x1, y1 = q[:, :2].max(0)
    if piano == "pavimento": impronta_pav("impronta_" + nome, (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2 + 0.01, (y1 - y0) / 2 + 0.01, nome)
    return (x0, x1, y0, y1)

def sacco_in(nome, forma, W, H, x, y, z, rz, seme, **kw):
    if forma == "sacco_vuoto_piegato":
        L = H * 0.5; th = 0.028 + 0.008 * float(RR.random()); piegato(nome, L, W * 0.98, th, trasla(x, y, z, rz), seme)
        return None
    return un_sacco(nome, forma, W, H, trasla(x, y, z, rz), seme, **kw)

def misura_corpo(forma, W, H, seme):
    if forma == "sacco_vuoto_piegato": return H * 0.5, W, 0.03
    P, _, _, _ = corpo(W, H, CHI if forma != "sacchetto_legato" else "legato_in_cima", CON, seme, steso=forma == "sacco_coricato")
    q = P.reshape(-1, 3); return q[:, 0].max() - q[:, 0].min(), q[:, 1].max() - q[:, 1].min(), q[:, 2].max()

S0 = int(RR.integers(1, 10 ** 6))
def var(k): return 1 + 0.07 * math.sin(k * 2.3 + S0 % 7)

if POS == "impilati":
    n = R.scelta("compagni_impilati") + 1
    if FORMA == "sacco_coricato":
        righe = {4: [3, 1], 5: [3, 2], 7: [4, 3]}[n]; lx, ly, hz = misura_corpo(FORMA, WS, HS, S0); passo = ly * 0.86; k = 0; righe_sacchi = []
        for r_, nr in enumerate(righe):
            fila = []
            for j in range(nr):
                y = (j - (nr - 1) / 2) * passo; z = r_ * hz * 0.62; nome = PRIMO if k == 0 else f"sacco_{k + 1}"
                P = sacco_in(nome, FORMA, WS * var(k), HS * var(k), float(RR.uniform(-0.03, 0.03)), y, z, float(RR.uniform(-0.06, 0.06)) + (math.pi if (k % 2) else 0), S0 + k,
                             marchio=MARCH and r_ == len(righe) - 1, toppa=toppa_caso() if k == 0 else None, farina=FARINA)
                fila.append((nome, y)); k += 1
                if r_ == 0: appoggia(nome, P)
                else:
                    sotto = sorted(righe_sacchi[-1], key=lambda t: abs(t[1] - y))[:2]; unisci(nome, *[s[0] for s in sotto])
            righe_sacchi.append(fila)
        difetto("pila", f"pila di {n} sacchi coricati a file sfalsate ({'+'.join(map(str, righe))})", "coerenza della scheda: stessa tela e stesso contenuto")
    elif FORMA == "sacco_vuoto_piegato":
        z = 0.0; L, W_, _ = misura_corpo(FORMA, WS, HS, S0)
        for k in range(n + 1):
            nome = PRIMO if k == 0 else f"sacco_{k + 1}"; th = 0.03
            piegato(nome, L * var(k), W_ * var(k + 1), th, trasla(float(RR.uniform(-0.02, 0.02)), float(RR.uniform(-0.02, 0.02)), z, float(RR.uniform(-0.08, 0.08))), S0 + k)
            if k == 0: impronta_pav("impronta_" + nome, 0, 0, L / 2 + 0.03, W_ / 2 + 0.03, nome)
            else: unisci(nome, PRIMO if k == 1 else f"sacco_{k}")
            z += th * 0.82
        difetto("pila", f"pila di {n + 1} sacchi vuoti piegati", "posizione della scheda delle variabili")
    else:
        lx, ly, hz = misura_corpo(FORMA, WS, HS, S0); pas = max(lx, ly) * 0.9; k = 0
        cols = 2 if n <= 4 else 3; prev = None
        for k in range(n):
            i, j = k % cols, k // cols; x = (i - (cols - 1) / 2) * pas + (0.06 if j % 2 else 0); y = j * ly * 0.82
            nome = PRIMO if k == 0 else f"sacco_{k + 1}"
            P = sacco_in(nome, FORMA, WS * var(k), HS * var(k), x, y, 0.0, float(RR.uniform(0, 2 * math.pi)), S0 + k, marchio=MARCH and k == 0, toppa=toppa_caso() if k == 0 else None, farina=FARINA)
            appoggia(nome, P)
        difetto("pila", f"{n} {('sacchetti' if FORMA == 'sacchetto_legato' else 'sacchi in piedi')} accostati", "posizione della scheda delle variabili")
elif POS == "contro_il_muro":
    lx, ly, hz = misura_corpo(FORMA, WS, HS, S0)
    if FORMA in ("sacco_pieno_in_piedi", "sacchetto_legato"):
        tilt = -0.09; P, _, _, _ = corpo(WS, HS, CHI if FORMA != "sacchetto_legato" else "legato_in_cima", CON, S0)
        q = P.reshape(-1, 3) @ rot("x", tilt).T; ymax = q[q[:, 2] > q[:, 2].max() * 0.55][:, 1].max()
        YW = ymax + 0.004
        pm = lambda P_, tilt=tilt: P_ @ rot("x", tilt).T + np.array([0, 0, 0.0])
        q0 = q[:, 2].min()
        pm2 = lambda P_, tilt=tilt, q0=q0: P_ @ rot("x", tilt).T - np.array([0, 0, q0])
        Pw = un_sacco(PRIMO, FORMA, WS, HS, pm2, S0, marchio=MARCH, toppa=toppa_caso(), farina=FARINA); appoggia(PRIMO, Pw)
        qq = Pw.reshape(-1, 3); top = qq[qq[:, 1] > qq[:, 1].max() - 0.004]; zt = top[:, 2].mean(); xt = top[:, 0].mean()
        IMPR_M.append(("impronta_muro", xt - 0.08, xt + 0.08, zt - 0.08, zt + 0.08)); unisci(PRIMO, "impronta_muro")
        # un compagno accanto: sacchetto o sacco vuoto piegato appoggiato
        nc = R.scelta("compagni_vicini")
        x2 = lx * 0.5 + 0.12
        if FORMA == "sacchetto_legato":
            Pw2 = un_sacco("sacco_2", "sacchetto_legato", WS * 0.9, HS * 0.92, trasla(x2 - 0.02, YW - ly * 0.55, 0.0, 0.7), S0 + 1); appoggia("sacco_2", Pw2)
        else:
            piegato("sacco_2", HS * 0.5, WS, 0.03, trasla(x2 + HS * 0.2, YW - WS * 0.5 - 0.02, 0.0, 0.05), S0 + 1); impronta_pav("impronta_sacco_2", x2 + HS * 0.2, YW - WS * 0.5 - 0.02, HS * 0.26, WS * 0.52, "sacco_2")
        difetto("posizione", "appoggiato al muro, un po' inclinato, con un compagno accanto", "posizione della scheda delle variabili")
    elif FORMA == "sacco_coricato":
        YW = ly / 2 + 0.002
        Pw = un_sacco(PRIMO, FORMA, WS, HS, trasla(0, 0, 0), S0, marchio=MARCH, toppa=toppa_caso(), farina=FARINA); appoggia(PRIMO, Pw)
        qq = Pw.reshape(-1, 3); YW = qq[:, 1].max() + 0.002; top = qq[qq[:, 1] > qq[:, 1].max() - 0.004]
        IMPR_M.append(("impronta_muro", top[:, 0].mean() - 0.1, top[:, 0].mean() + 0.1, top[:, 2].mean() - 0.06, top[:, 2].mean() + 0.06)); unisci(PRIMO, "impronta_muro")
        difetto("posizione", "coricato lungo il muro", "posizione della scheda delle variabili")
    else:
        L, W_, _ = misura_corpo(FORMA, WS, HS, S0); n = 3; z = 0.0; YW = W_ / 2 + 0.03
        for k in range(n):
            nome = PRIMO if k == 0 else f"sacco_{k + 1}"
            piegato(nome, L * var(k), W_ * var(k + 1), 0.03, trasla(float(RR.uniform(-0.02, 0.02)), float(RR.uniform(-0.015, 0.0)), z, float(RR.uniform(-0.06, 0.06))), S0 + k)
            if k == 0: impronta_pav("impronta_" + nome, 0, 0, L / 2 + 0.03, W_ / 2 + 0.03, nome)
            else: unisci(nome, PRIMO if k == 1 else f"sacco_{k}")
            z += 0.025
        difetto("posizione", "sacchi vuoti piegati accatastati contro il muro", "posizione della scheda delle variabili")
elif POS == "sul_carro":
    ZP = R.misura("quota_pianale"); Lc, Wc = 1.9, 1.15
    # pianale: assi su due longherine, asse delle ruote, due ruote a raggi, sponde a stanghe
    for k in range(6):
        y0 = -Wc / 2 + k * Wc / 6
        legno_(f"asse_pianale_{k + 1}", scatola(-Lc / 2, Lc / 2, y0 + 0.003, y0 + Wc / 6 - 0.003, ZP - 0.03, ZP), asse=0)
    for k, sy in enumerate((-1, 1)):
        legno_(f"longherina_{k + 1}", scatola(-Lc / 2 - 0.1, Lc / 2 + 0.25, sy * Wc * 0.32 - 0.05, sy * Wc * 0.32 + 0.05, ZP - 0.17, ZP - 0.079), asse=0)
    for j, x in enumerate((-Lc / 2 + 0.1, 0.0, Lc / 2 - 0.1)):
        legno_(f"traversa_{j + 1}", scatola(x - 0.04, x + 0.04, -Wc / 2, Wc / 2, ZP - 0.08, ZP - 0.0295), asse=1)
        unisci(f"traversa_{j + 1}", "longherina_1", "longherina_2")
        for k in range(6): unisci(f"asse_pianale_{k + 1}", f"traversa_{j + 1}")
    RW = ZP - 0.17 - 0.03
    pezzo("assale", tornio([(0, 0.035), (Wc + 0.3, 0.035)], lati=12), 0.004, 2, smusso=0.0, spigoli=0.001, posa=lambda P: np.c_[P[:, 0] * 0 + P[:, 0], P[:, 2] - (Wc + 0.3) / 2, P[:, 1]] @ np.eye(3) + np.array([0, 0, RW]) if False else np.c_[P[:, 0], P[:, 2] - (Wc + 0.3) / 2, P[:, 1] + RW])
    for k in (1, 2): unisci("assale", f"longherina_{k}")
    for k, sy in enumerate((-1, 1)):
        yr = sy * (Wc / 2 + 0.1); nm = f"ruota_{k + 1}"; bm = bmesh.new(); th = np.linspace(0, 2 * math.pi, 120)
        tubo_in(bm, np.c_[RW * np.cos(th), np.zeros(120), RW + RW * np.sin(th)], 0.035, 8)
        tubo_in(bm, np.c_[np.zeros(2), [-0.07, 0.07], [RW, RW]], 0.075, 12)
        for j in range(10):
            a = 2 * math.pi * j / 10; tubo_in(bm, np.c_[[0.06 * math.cos(a), (RW - 0.02) * math.cos(a)], [0, 0], [RW + 0.06 * math.sin(a), RW + (RW - 0.02) * math.sin(a)]], 0.018, 6)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        pezzo(nm, bm, 0.005, 0, smusso=0.0, spigoli=0.0015, posa=lambda P, yr=yr: P + np.array([0, yr, 0]))
        unisci(nm, "assale"); impronta_pav(f"impronta_{nm}", 0, yr, 0.06, 0.05, nm)
    for k, sy in enumerate((-1, 1)):
        for j, x in enumerate(np.linspace(-Lc / 2 + 0.08, Lc / 2 - 0.08, 4)):
            legno_(f"stanga_{k + 1}_{j + 1}", scatola(x - 0.025, x + 0.025, sy * (Wc / 2 - 0.035) - 0.025, sy * (Wc / 2 - 0.035) + 0.025, ZP - 0.002, ZP + 0.42), asse=2)
            unisci(f"stanga_{k + 1}_{j + 1}", "asse_pianale_1" if sy < 0 else "asse_pianale_6")
        legno_(f"sponda_{k + 1}", scatola(-Lc / 2 + 0.02, Lc / 2 - 0.02, sy * (Wc / 2 - 0.035) - 0.03, sy * (Wc / 2 - 0.035) + 0.03, ZP + 0.36, ZP + 0.42), asse=0)
        for j in range(4): unisci(f"stanga_{k + 1}_{j + 1}", f"sponda_{k + 1}")
    # stanghe di tiro poggiate a terra davanti
    for k, sy in enumerate((-1, 1)):
        pts = [(Lc / 2 + 0.2, sy * Wc * 0.32, ZP - 0.075), (Lc / 2 + 1.5, sy * Wc * 0.3, 0.022)]
        legno_(f"timone_{k + 1}", tubo(fitto(pts, 0.01), 0.035, 8), asse=0); unisci(f"timone_{k + 1}", f"longherina_{k + 1}")
        impronta_pav(f"impronta_timone_{k + 1}", Lc / 2 + 1.5, sy * Wc * 0.3, 0.06, 0.05, f"timone_{k + 1}")
    # sacchi sul pianale
    nc = R.scelta("compagni_vicini") + 1; lx, ly, hz = misura_corpo(FORMA, WS, HS, S0)
    if FORMA == "sacchetto_legato": nc = min(6, nc + 2)
    xs = np.linspace(-Lc / 2 + 0.15 + lx / 2, Lc / 2 - 0.15 - lx / 2, nc) if FORMA != "sacco_coricato" else np.zeros(nc)
    for k in range(nc):
        nome = PRIMO if k == 0 else f"sacco_{k + 1}"
        if FORMA == "sacco_coricato": x, y = 0.0, (k - (nc - 1) / 2) * ly * 0.88
        elif FORMA == "sacchetto_legato":     # i sacchetti si caricano a gruppo, in fondo al carro, verso chi guarda
            x = Lc / 2 - 0.2 - lx * 0.6 - (k // 2) * lx * 1.15; y = -0.12 - (k % 2) * ly * 1.1 + 0.05 * (k // 2 % 2)
        else: x, y = float(xs[k]) if nc > 1 else 0.0, float(RR.uniform(-0.12, 0.12))
        if FORMA == "sacco_vuoto_piegato":
            for j in range(3):
                nm = nome if j == 0 else f"{nome}_piega_{j + 1}"
                piegato(nm, HS * 0.5, WS, 0.03, trasla(x, y, ZP - 0.001 + j * 0.025, float(RR.uniform(-0.1, 0.1))), S0 + 10 * k + j)
                unisci(nm, "asse_pianale_3" if j == 0 else (nome if j == 1 else f"{nome}_piega_{j}"))
            continue
        P = sacco_in(nome, FORMA, WS * var(k), HS * var(k), x, y, ZP - 0.004, float(RR.uniform(-0.15, 0.15)) + (math.pi / 2 if FORMA != "sacco_coricato" else 0), S0 + k,
                     marchio=MARCH and k == 0, toppa=toppa_caso() if k == 0 else None, farina=FARINA)
        q = piede(P); ya = q[:, 1]
        cnt = [int(np.sum((ya > -Wc / 2 + j * Wc / 6 + 0.01) & (ya < -Wc / 2 + (j + 1) * Wc / 6 - 0.01))) for j in range(6)]
        sotto = [f"asse_pianale_{j + 1}" for j in np.argsort(cnt)[::-1][:2] if cnt[j] >= max(15, 0.15 * max(cnt))]
        unisci(nome, *sotto)
    difetto("posizione", f"{nc} sul pianale di un carro a due ruote con le sponde a stanghe", "posizione della scheda delle variabili")
elif POS == "sulla_soma":
    ZB = R.misura("altezza_basto"); Lb = 1.1; hb = ZB - 0.2
    # cavalletto al posto della groppa: trave su due cavalletti ad A
    legno_("trave_cavalletto", scatola(-Lb / 2, Lb / 2, -0.06, 0.06, hb - 0.12, hb), asse=0)
    for k, sx in enumerate((-1, 1)):
        for j, sy in enumerate((-1, 1)):
            nm = f"gamba_{k + 1}_{j + 1}"; x = sx * (Lb / 2 - 0.08)
            legno_(nm, tubo(fitto([(x, sy * 0.02, hb - 0.06), (x, sy * 0.42, -0.012)], 0.01), 0.032, 8), asse=2); unisci(nm, "trave_cavalletto")
            impronta_pav(f"impronta_{nm}", x, sy * 0.42, 0.05, 0.05, nm)
    # basto: cuscino di tela a sella sulla trave e due arcioni di legno
    bm = bmesh.new(); ni, nj = 40, 60; Pp = np.zeros((ni, nj, 3))
    for i in range(ni):
        x = -0.36 + 0.72 * i / (ni - 1)
        for j in range(nj):
            a = math.pi * j / (nj - 1); Pp[i, j] = (x, -0.2 * math.cos(a), hb - 0.002 + 0.16 * math.sin(a) ** 0.6 - 0.16 + 0.01 * math.sin(x * 30))
    bmc = su(griglia_pts(Pp)); ogg("cuscino_basto", bmc, 0.004, TIN["tela_carro"] * 0.8, foglio=0.03, extra=lambda P, N, c: c * (0.85 + 0.25 * rumore(P, 25, 2, 94)[:, None]))
    unisci("cuscino_basto", "trave_cavalletto")
    for k, sx in enumerate((-1, 1)):
        x = sx * 0.24; prof = [(-0.2, hb - 0.02), (-0.04, ZB - 0.02), (0.0, ZB + 0.06), (0.04, ZB - 0.02), (0.2, hb - 0.02)]
        pts = [(x, y, z) for y, z in prof]; legno_(f"arcione_{k + 1}", tubo(fitto(pts, 0.006), 0.025, 8), asse=2); unisci(f"arcione_{k + 1}", "cuscino_basto")
    for k, sy in enumerate((-1, 1)):
        legno_(f"banda_basto_{k + 1}", scatola(-0.3, 0.3, sy * 0.15 - 0.012, sy * 0.15 + 0.012, hb + 0.03, hb + 0.11), asse=0)
        unisci(f"banda_basto_{k + 1}", "arcione_1", "arcione_2")
    lato = []
    if FORMA == "bisaccia_doppia":
        # fascia di cuoio o tela: ponte sopra le bande del basto, poi scende fuori e regge le tasche
        path = [(-0.262, hb - 0.12), (-0.262, hb - 0.02), (-0.235, hb + 0.07), (-0.19, hb + 0.108), (-0.165, hb + 0.1135), (0.165, hb + 0.1135), (0.19, hb + 0.108), (0.235, hb + 0.07), (0.262, hb - 0.02), (0.262, hb - 0.12)]
        pf = fitto([(0, y, z) for y, z in path], 0.006); nx = 16; Pf = np.zeros((len(pf), nx, 3))
        for i, q in enumerate(pf):
            for j in range(nx): Pf[i, j] = (-WS * 0.4 + WS * 0.8 * j / (nx - 1), q[1], q[2])
        ogg("fascia_bisaccia", griglia_pts(Pf), 0.003, COL_T * 0.9, foglio=0.004, extra=colore_tela("steso", 0.3)); unisci("fascia_bisaccia", "banda_basto_1", "banda_basto_2")
        for k, sy in enumerate((-1, 1)):
            nome = PRIMO if k == 0 else "sacco_2"
            pm = (lambda P_, sy=sy: P_ + np.array([0, sy * 0.264, hb - 0.06 - HS - 0.01]))
            un_sacco(nome, "bisaccia_doppia", WS, HS, pm, S0 + k, marchio=MARCH and k == 0, toppa=None, piatto=0.55, chi="cucito")
            unisci(nome, "fascia_bisaccia")
        difetto("posizione", "bisaccia a cavallo di un basto: due tasche cucite appese a una fascia", "posizione della scheda delle variabili; l'animale è una creatura, il basto sta su un cavalletto")
    else:
        for k, sy in enumerate((-1, 1)):
            nome = PRIMO if k == 0 else "sacco_2"
            if FORMA == "sacco_coricato":
                P, _, _, _ = corpo(WS, HS, CHI, CON, S0 + k, steso=True); ly_ = P[..., 1].max() - P[..., 1].min()
                M = rot("x", -sy * math.pi / 2)          # il fondo piatto (z = 0) guarda il basto
                pm = (lambda P_, M=M, sy=sy, ly_=ly_: P_ @ M.T + np.array([0, sy * 0.1605, hb + 0.12 - ly_ / 2]))
                un_sacco(nome, FORMA, WS, HS, pm, S0 + k, marchio=MARCH and k == 0, toppa=toppa_caso() if k == 0 else None, farina=FARINA)
                unisci(nome, f"banda_basto_{k + 1}")
            else:
                yb = sy * 0.2; zt = hb + 0.06
                pm = (lambda P_, yb=yb, zt=zt: P_ + np.array([0, yb, zt - HS - 0.04]))
                un_sacco(nome, FORMA, WS, HS, pm, S0 + k, marchio=MARCH and k == 0)
                c_ = fitto([(0, sy * 0.15, hb + 0.07), (0, yb * 0.95, zt - 0.02), (0, yb, zt - 0.04 - HS * 0.08)], 0.004)
                ogg(f"corda_{k + 1}", tubo(c_, 0.003, 6), 0.0015, CORDA); unisci(f"corda_{k + 1}", f"banda_basto_{k + 1}", nome + "_laccio")
        # corda che lega i due carichi passando sopra il basto
        c_ = fitto([(0.0, -0.3, hb - 0.05), (0.0, -0.2, hb + 0.12), (0.0, 0.0, ZB - 0.0), (0.0, 0.2, hb + 0.12), (0.0, 0.3, hb - 0.05)], 0.004)
        ogg("corda_basto", tubo(c_, 0.004, 6), 0.0016, CORDA); unisci("corda_basto", "arcione_1" if False else "cuscino_basto")
        difetto("posizione", "due carichi a cavallo di un basto, legati con la corda", "posizione della scheda delle variabili; l'animale è una creatura, il basto sta su un cavalletto")
elif POS == "mulino_o_granaio":
    lx, ly, hz = misura_corpo(FORMA, WS, HS, S0); YW = max(ly, lx) / 2 + 0.25
    if FORMA == "sacco_vuoto_piegato":
        z = 0.0
        for k in range(3):
            nome = PRIMO if k == 0 else f"sacco_{k + 1}"
            piegato(nome, HS * 0.5, WS, 0.03, trasla(0.0, YW - WS / 2 - 0.05, z, float(RR.uniform(-0.06, 0.06))), S0 + k)
            if k == 0: impronta_pav("impronta_" + nome, 0, YW - WS / 2 - 0.05, HS * 0.26, WS * 0.52, nome)
            else: unisci(nome, PRIMO if k == 1 else f"sacco_{k}")
            z += 0.025
    else:
        Pw = sacco_in(PRIMO, FORMA, WS, HS, 0.0, YW - ly / 2 - 0.06, 0.0, 0.3, S0, marchio=MARCH, toppa=toppa_caso(), farina=FARINA); appoggia(PRIMO, Pw)
        if FORMA != "sacchetto_legato":
            P2 = sacco_in("sacco_2", FORMA, WS * 0.96, HS * 0.95, -lx * 0.74, YW - ly / 2 - 0.07, 0.0, -0.2, S0 + 1, chi="legato_in_cima" if CHI == "ripiegato" else CHI); appoggia("sacco_2", P2)
            unisci("sacco_2", PRIMO)
    # mucchio di grano (o farina) sull'impiantito e lo staio di legno cerchiato
    hx = lx * 0.9 + 0.35; cm = COL_C if CON in ("grano", "farina", "legumi") else TIN["grano"]
    bmh = cumulo(hx, YW - 0.5, 0.0005, 0.6, 0.45, 0.16, esp=2.0, gonfio=0.0, base=1.0)
    ogg("mucchio", bmh, 0.004, cm, extra=lambda P, N, c: mixv(c, smooth(0.45, 0.8, rumore(P, 200, 1, 95)), c * 0.7, 0.5)); impronta_pav("impronta_mucchio", hx, YW - 0.5, 0.31, 0.24, "mucchio")
    sx_ = -lx * 0.9 - 0.45 if FORMA != "sacchetto_legato" else -0.4; Rs = 0.17; Hs = 0.26
    prof = [(0, Rs), (0.004, Rs + 0.004), (Hs, Rs + 0.012), (Hs, Rs - 0.012), (0.03, Rs - 0.016), (0.03, 0.0)]
    bmst = tornio([(0.0, 0.0), (0.0, Rs), (Hs, Rs * 1.06), (Hs, Rs * 1.06 - 0.016), (0.03, Rs - 0.016), (0.03, 0.0)], lati=40)
    legno_("staio", bmst, 0.003, asse=2, posa=lambda P, sx_=sx_: P + np.array([sx_, YW - 0.45, 0.0]),
           extra=lambda P, N, c: mixv(c, (np.abs(((np.arctan2(P[:, 1] - (YW - 0.45), P[:, 0] - sx_)) * 16 / (2 * math.pi)) % 1 - 0.5) > 0.46) , c * 0.5, 0.8))
    impronta_pav("impronta_staio", sx_, YW - 0.45, Rs + 0.01, Rs + 0.01, "staio")
    for k, zh in enumerate((0.05, Hs - 0.05)):
        rh = Rs + (Rs * 0.06) * zh / Hs + 0.003; th = np.linspace(0, 2 * math.pi, 100)
        ogg(f"cerchio_staio_{k + 1}", tubo(np.c_[sx_ + rh * np.cos(th), YW - 0.45 + rh * np.sin(th), np.full(100, zh)], 0.006, 6), 0.002, FER.get("ferro", TIN["piombo"]))
        unisci(f"cerchio_staio_{k + 1}", "staio")
    bmc = su(cumulo(sx_, YW - 0.45, Hs - 0.04, Rs * 2.0, Rs * 2.0, 0.05, esp=2.0, base=1.0))
    ogg("staio_colmo", bmc, 0.004, cm, extra=lambda P, N, c: mixv(c, smooth(0.45, 0.8, rumore(P, 200, 1, 96)), c * 0.7, 0.5)); unisci("staio_colmo", "staio")
    difetto("posizione", "al mulino: impiantito d'assi, mucchio di grano, staio cerchiato di ferro", "posizione della scheda delle variabili")

# ---------------------------------------------------------------- pavimento (e muro) come fogli radi con impronte fitte
def colore_pav(P, N, c):
    X, Y = P[:, 0], P[:, 1]
    if ASSI:
        k = np.floor(X / 0.2); f = (X / 0.2) % 1; base = TIN["legno_tagliato"] * (0.75 + 0.1 * ((k * 7) % 3)[:, None])
        base = mixv(base, (np.minimum(f, 1 - f) < 0.03), base * 0.4, 0.9)
        base = base * (0.9 + 0.15 * rumore(P * [6, 1, 1], 12, 2, 97)[:, None])
        if CON in ("farina", "grano") or FARINA: base = mescola(base, smooth(0.55, 0.85, rumore(P, 4, 3, 98)), TIN["farina"], 0.5)
        return base
    c = mescola(c, np.ones(len(P)), TER_B[0], 0.9); c = mescola(c, smooth(0.3, 0.8, rumore(P * [1, 1, 0], 3, 4, 99)), TER_B[2], 0.5)
    c = mescola(c, smooth(0.65, 0.85, rumore(P * [1, 1, 0], 22, 3, 100)), TIN["paglia"], 0.35)
    if FARINA: c = mescola(c, smooth(0.6, 0.0, np.sqrt(X ** 2 + Y ** 2)) * smooth(0.4, 0.75, rumore(P, 6, 3, 101)), TIN["farina"], 0.85)
    if CON == "carbone": c = mescola(c, smooth(0.7, 0.0, np.sqrt(X ** 2 + Y ** 2)) * smooth(0.55, 0.8, rumore(P, 9, 3, 102)), TIN["carbone"], 0.6)
    return c
tutte = [v for o in bpy.data.objects if False for v in o]
# ingombro a terra: dalle impronte
xs = [a for r in IMPR_P for a in (r[1], r[2])] or [-0.5, 0.5]; ys = [a for r in IMPR_P for a in (r[3], r[4])] or [-0.5, 0.5]
x0, x1 = min(xs) - 0.4, max(xs) + 0.4; y0, y1 = min(ys) - 0.4, max(ys) + 0.4
if MURO: y1 = YW
passo_g = 0.04; xs_g = np.r_[np.arange(x0, x1 - 1e-6, passo_g), x1]; ys_g = np.r_[np.arange(y0, y1 - 1e-6, passo_g), y1]
X_, Y_ = np.meshgrid(xs_g, ys_g, indexing="ij"); bm = su(griglia_pts(np.stack([X_, Y_, np.zeros_like(X_)], -1)))
ogg("pavimento", bm, 0.004, TER_B[0], foglio=0.012, extra=colore_pav)
for nome, a0, a1, b0, b1 in IMPR_P:
    xs_ = np.arange(a0, a1 + 1e-6, 0.0034); ys_ = np.arange(b0, b1 + 1e-6, 0.0034); X_, Y_ = np.meshgrid(xs_, ys_, indexing="ij")
    ogg(nome, su(griglia_pts(np.stack([X_, Y_, np.full_like(X_, 0.0008)], -1))), 0.004, TER_B[0], foglio=0.0006, extra=colore_pav)
if MURO:
    hw = 2.0 if POS == "mulino_o_granaio" else 1.6; zs_g = np.r_[np.arange(0.0, hw, passo_g), hw]; X_, Z_ = np.meshgrid(xs_g, zs_g, indexing="ij")
    bm = griglia_pts(np.stack([X_, np.full_like(X_, YW), Z_], -1))
    if next(iter(bm.faces)).normal[1] > 0:
        for f in bm.faces: f.normal_flip()
    def colm(P, N, c):
        X, Z = P[:, 0], P[:, 2]
        if ASSI:
            k = np.floor(X / 0.24); f = (X / 0.24) % 1; b = TIN["legno_tagliato"] * (0.62 + 0.08 * ((k * 5) % 3)[:, None])
            b = mixv(b, (np.minimum(f, 1 - f) < 0.025), b * 0.35, 0.9); return b * (0.9 + 0.15 * rumore(P * [6, 1, 1], 10, 2, 103)[:, None])
        c = mescola(c, np.ones(len(P)), TIN["intonaco"], 0.95); c = mescola(c, smooth(0.45, 0.75, rumore(P, 3, 4, 104)), TIN["intonaco_scuro"], 0.4)
        return mescola(c, smooth(0.3, 0.0, Z) * 0.6, TIN["fango"], 0.6)
    ogg("muro", bm, 0.004, TIN["intonaco"], foglio=0.012, extra=colm); unisci("muro", "pavimento")
    for nome, a0, a1, z0, z1 in IMPR_M:
        xs_ = np.arange(a0, a1 + 1e-6, 0.0034); zs_ = np.arange(z0, z1 + 1e-6, 0.0034); X_, Z_ = np.meshgrid(xs_, zs_, indexing="ij")
        bm = griglia_pts(np.stack([X_, np.full_like(X_, YW - 0.0008), Z_], -1))
        if next(iter(bm.faces)).normal[1] > 0:
            for f in bm.faces: f.normal_flip()
        ogg(nome, bm, 0.004, TIN["intonaco"], foglio=0.0006, extra=colm); unisci(nome, "muro")
LATO_P = None
