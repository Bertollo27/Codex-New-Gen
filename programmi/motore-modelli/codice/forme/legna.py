# Forma della macrocategoria LEGNA ACCATASTATA (catasta contro il muro, catasta libera tra pali, fascine, tronchi interi,
# mucchio disordinato) con la sua pezzatura (ciocchi spaccati, rami, tondelli, ceppi).
# Struttura minima: pezzi di legno posati a strati su un piano, ciascuno appoggiato a quelli sotto (profilo di appoggio).
# Tutto il resto viene dalla scheda delle variabili (ricerca-reale/schede-variabili/legna_accatastata.json, mappata in
# regole/legna.json): forma, pezzatura, copertura, base, cose sopra, posizione, essenza.
# Ogni pezzo è una maglia costruita qui, senza rifusione: sezione (spicchio spaccato o tondo con la corteccia) estrusa
# lungo l'asse in anelli fitti, con le fibre della spaccatura, i solchi della corteccia, le teste tagliate a colpi d'ascia o
# di sega, e le teste chiuse da anelli concentrici. Ogni vertice porta chi è (corteccia, spacco, testa), la distanza dal
# midollo e il pezzo: il colore (anelli, alburno, durame, fessure, corteccia) si legge da lì. La catasta è una parte sola;
# i contatti fra i pezzi li dà la posa a strati, il controllo guarda gli appoggi a terra, sui traversi e sotto le coperture.
import bpy, bmesh, math, json, os
import numpy as np
from scipy.spatial import cKDTree
from legno import *
import legno
from regole import CARTELLA_REGOLE

def _matd(nome): return json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", nome + ".json"), encoding="utf-8"))
def _mat(nome): return {k: lin(v) for k, v in _matd(nome)["colori"].items()}
TIN = _mat("tinte-contenuti_e_segni"); FER = _mat("metallo-ferro_battuto")
TER_B = [lin(t) for t in _matd("terra-battuta-bruna")["tinte"]]

FORMA = R.scheda("forma") or "catasta_contro_il_muro"; PEZ = R.scheda("pezzatura") or "ciocchi_spaccati"; COP = R.scheda("copertura") or "nessuna"
BASE = R.scheda("base") or "a_terra"; SOPRA = R.scheda("sopra") or "niente"; POS = R.scheda("posizione") or "muro_della_casa"; ESS = R.scheda("essenza") or "faggio_quercia"
_var = R.registro.get("variabili", {})
def non_si_applica(g, perche):
    if g in _var: _var[g]["stato"] = f"non si applica: {perche}"
RR = R.caso("legna")
def mixv(c, m, col, f=1.0):
    m = np.asarray(m, float)[:, None] * f; return c * (1 - m) + np.asarray(col) * m

# ---------------------------------------------------------------- coerenze che la scelta del master può aver scavalcato
if FORMA == "fascine" and PEZ != "rami": non_si_applica("pezzatura", "le fascine sono di rami"); PEZ = "rami"
if FORMA == "tronchi_interi" and PEZ != "tondelli": non_si_applica("pezzatura", "i tronchi interi sono tondi, non ancora tagliati"); PEZ = "tondelli"
if FORMA == "catasta_contro_il_muro" and POS == "cortile": non_si_applica("posizione", "la catasta contro il muro vuole il muro di casa"); POS = "muro_della_casa"
if POS == "sotto_la_tettoia" and COP != "nessuna": non_si_applica("copertura", "sta già sotto la tettoia"); COP = "nessuna"
if FORMA in ("mucchio_disordinato",) and COP != "nessuna": non_si_applica("copertura", "un mucchio non si copre"); COP = "nessuna"
if FORMA == "fascine" and COP == "cortecce_sopra": non_si_applica("copertura", "sulle fascine non si mettono cortecce"); COP = "nessuna"
if SOPRA == "neve" and (COP == "tettoia" or POS == "sotto_la_tettoia"): non_si_applica("sopra", "al coperto non nevica"); SOPRA = "niente"
if BASE == "su_traversi" and FORMA == "mucchio_disordinato": non_si_applica("base", "il mucchio sta a terra"); BASE = "a_terra"
INGR = R.segno("ingrigito"); FESS = R.segno("fessure")

# essenze: una per catasta (faggio o quercia, o conifera), o mescolate pezzo per pezzo
SPECIE = {"faggio": (TIN["corteccia_faggio"], TIN["legno_faggio"], TIN["legno_faggio"] * 0.85, "liscia"),
          "quercia": (TIN["corteccia_quercia"], TIN["legno_quercia"], TIN["durame_quercia"], "solchi"),
          "conifera": (TIN["corteccia_conifera"], TIN["legno_conifera"], TIN["legno_conifera"] * 0.8, "scaglie")}
if ESS == "faggio_quercia": SP0 = "faggio" if RR.random() < 0.5 else "quercia"
elif ESS == "conifera": SP0 = "conifera"
else: SP0 = None
def specie_pezzo():
    return SP0 or ["faggio", "quercia", "conifera"][int(RR.integers(0, 3))]

# ---------------------------------------------------------------- misure
if FORMA == "tronchi_interi": LUNGO, DIAM = "lungo_tronchi", "diametro_tronchi"
else: LUNGO, DIAM = {"ciocchi_spaccati": ("lungo_ciocchi", "diametro_ciocchi"), "rami": ("lungo_rami", "diametro_rami"),
                     "tondelli": ("lungo_tondelli", "diametro_tondelli"), "ceppi": ("lungo_ceppi", "diametro_ceppi")}[PEZ]
L0 = R.misura(LUNGO); D0 = R.misura(DIAM); HC = R.misura("alta_catasta"); LC = R.misura("lunga_catasta")
if PEZ == "rami" and FORMA != "fascine": LC = min(LC, 1.6); HC = min(HC, 0.9)
if PEZ == "ceppi": HC = min(HC, 1.1)
if FORMA == "fascine": D0 = R.misura("diametro_fascina")
lo_d, hi_d = R.dati["misure"][DIAM]["campo"] if FORMA != "fascine" else R.dati["misure"]["diametro_rami"]["campo"]
difetto("legna", f"{FORMA.replace('_', ' ')} di {PEZ.replace('_', ' ')}, pezzi lunghi ~{L0:.2f} m, Ø ~{D0:.2f} m, essenza {(SP0 or 'mista')}", "forma, pezzatura ed essenza dalla scheda delle variabili")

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
    bm = bmesh.new(); n = giri or int(np.clip(2 * (lx + ly) / 0.01, 20, 200)); an = []
    th = np.linspace(0, 2 * math.pi, n, endpoint=False); ca, sa = np.cos(th), np.sin(th)
    def se(c): return np.sign(c) * np.abs(c) ** (2 / esp)
    for t in np.linspace(0, 1, 14):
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
def legno_(nome, bm, vox=0.004, asse=0, posa=None, extra=None, smusso=0.003):
    pezzo(nome, bm, vox, asse, smusso=smusso, spigoli=0.0015, posa=posa, extra=extra)

# ---------------------------------------------------------------- il pezzo di legno (maglia, nelle sue coordinate: asse Z da 0 a L)
def sezione(kind, Rl, rg):
    """Contorno della sezione attorno al midollo (0, 0): punti (n, 2) e per ciascuno «corteccia» (1) o «spacco» (0)."""
    if kind == "ciocco":
        k = int(rg.choice([2, 3, 4, 4, 5], p=[0.25, 0.2, 0.25, 0.15, 0.15])) if Rl > 0.075 else 1
        if k == 1: kind = "tondo"
        else:
            span = 2 * math.pi / k * rg.uniform(0.85, 1.15); a0 = rg.uniform(0, 2 * math.pi); pts, cort = [], []
            ne = max(4, int(Rl / 0.012))
            for t in np.linspace(0.04, 0.97, ne):                      # primo spacco, dal midollo alla corteccia
                pts.append((t * Rl * math.cos(a0), t * Rl * math.sin(a0))); cort.append(0)
            na = max(6, int(span * Rl / 0.009))
            for a in np.linspace(a0, a0 + span, na):
                pts.append((Rl * math.cos(a), Rl * math.sin(a))); cort.append(1)
            for t in np.linspace(0.97, 0.04, ne):
                pts.append((t * Rl * math.cos(a0 + span), t * Rl * math.sin(a0 + span))); cort.append(0)
            P = np.array(pts); n_ = np.array(cort)
            # il midollo spesso resta su uno spicchio: punta smussata e spigolo dello spacco non dritto
            P += rg.normal(0, 0.0012, P.shape) * (1 - n_[:, None])
            return P, n_
    n = {"tondo": max(12, int(2 * math.pi * Rl / 0.008)), "ramo": 8 if Rl < 0.02 else 10, "ceppo": max(28, int(2 * math.pi * Rl / 0.01)), "tronco": max(28, int(2 * math.pi * Rl / 0.012))}[kind]
    a = np.linspace(0, 2 * math.pi, n, endpoint=False) + rg.uniform(0, 1)
    ov = rg.uniform(0.9, 1.0)
    return np.c_[Rl * np.cos(a), Rl * ov * np.sin(a)], np.ones(n, int)

def maglia_pezzo(kind, Rl, L, sp, rg, ascia=True):
    """Ritorna (V (n,3), facce (m,4 o 3), attributi (n,4): tipo 0 corteccia/1 spacco/2 testa, distanza dal midollo/R, angolo, specie)."""
    P2, cort = sezione(kind, Rl, rg); n = len(P2)
    if kind == "ciocco" and cort.min() == 1: kind = "tondo"
    passo = {"ciocco": 0.018, "tondo": 0.022, "ramo": 0.05, "ceppo": 0.02, "tronco": 0.045}[kind]
    ns = max(4, int(L / passo)); zs = np.linspace(0, L, ns + 1)
    tipo_cort = SPECIE[sp][3]; f_ph = rg.uniform(0, 6, 3)
    nf = {"liscia": 0, "solchi": max(10, int(2 * math.pi * Rl / 0.014)), "scaglie": max(10, int(2 * math.pi * Rl / 0.03))}[tipo_cort]
    ang = np.arctan2(P2[:, 1], P2[:, 0]); rr0 = np.hypot(P2[:, 0], P2[:, 1])
    piega = (rg.uniform(-1, 1, 2) * L * (0.03 if kind == "ramo" else 0.006))
    rastr = rg.uniform(0.0, 0.08) if kind in ("ramo", "tondo", "tronco") else 0.0
    V, A = [], []
    for z in zs:
        t = z / L; s = 1 - rastr * t
        Q = P2 * s
        # corteccia: solchi verticali (quercia), scaglie (conifera), liscia con lenticelle (faggio)
        if nf:
            fz = np.sin(nf * ang + 2.2 * np.sin(z * 9 + f_ph[0]) + 0.8 * np.sin(z * 23 + ang * 3))
            prof = (0.006 if tipo_cort == "solchi" else 0.005) * min(1.0, Rl / 0.1 + 0.25)
            d = -prof * np.clip(np.abs(fz) ** 3 * 1.6 - 0.3, 0, 1) if tipo_cort == "solchi" else -prof * ((np.sin(nf * ang + 1.5 * np.sin(z * 25)) * np.sin(z * 70 + ang * 4 + f_ph[1])) > 0.25)
        else: d = -0.0008 * (np.sin(ang * 23 + z * 13) > 0.92)
        Q = Q + (cort * d)[:, None] * np.c_[np.cos(ang), np.sin(ang)]
        # fibre dello spacco: costole lungo l'asse, strappi
        if kind == "ciocco":
            nrm = np.c_[-np.sin(ang), np.cos(ang)]
            fib = 0.0022 * np.sin(rr0 * 260 + f_ph[2]) * np.sin(z * 17 + rr0 * 40) + 0.0014 * np.sin(z * 61 + rr0 * 90)
            Q = Q + ((1 - cort) * fib)[:, None] * nrm
        Q = Q + piega * math.sin(math.pi * t)
        V.append(np.c_[Q, np.full(n, z)])
        A.append(np.c_[np.where(cort == 1, 0, 1), np.hypot(Q[:, 0] - piega[0] * math.sin(math.pi * t), Q[:, 1] - piega[1] * math.sin(math.pi * t)) / Rl, ang, np.zeros(n)])
    V = np.array(V); A = np.array(A)          # (ns+1, n, 3)
    # teste: colpo d'ascia (spigolo a tetto, lato lungo storto) o taglio di sega (piano un poco storto)
    def testa(lato):
        k = 0 if lato == 0 else ns; zt = V[k, :, 2].copy(); Q = V[k, :, :2]
        if ascia and kind in ("ciocco", "tondo", "ramo") and rg.random() < 0.7:
            dirn = rg.normal(size=2); dirn /= np.linalg.norm(dirn); u = Q @ dirn
            zt = zt + (1 if lato else -1) * (-np.abs(u) * rg.uniform(0.25, 0.6))
        else:
            tl = rg.normal(0, 0.06, 2); zt = zt + (Q @ tl)
        return zt
    V[0, :, 2] = testa(0); V[-1, :, 2] = testa(1)
    # le teste: anelli concentrici verso il midollo (o verso il baricentro dello spicchio)
    cen = P2.mean(0) * (0.0 if kind != "ciocco" else 1.0)
    Vf = [V.reshape(-1, 3)]; Af = [A.reshape(-1, 4)]; facce = []
    def idx(i, j): return i * n + (j % n)
    for i in range(ns):
        for j in range(n): facce.append((idx(i, j), idx(i, j + 1), idx(i + 1, j + 1), idx(i + 1, j)))
    base_n = (ns + 1) * n; nr = max(3, int(Rl / 0.008))
    for lato, i_r in ((0, 0), (1, ns)):
        anello_prec = [idx(i_r, j) for j in range(n)]; Qr = V[i_r]
        for kk, sfr in enumerate(np.linspace(1, 0, nr + 1)[1:-1]):
            Qn = cen + (Qr[:, :2] - cen) * sfr
            zt = Qr[:, 2] * sfr + Qr[:, 2].mean() * (1 - sfr)
            # incisioni della testa: anelli appena in rilievo e fessure a raggiera (legno che stagiona)
            rrn = np.hypot(Qn[:, 0], Qn[:, 1]) / Rl; an_ = np.arctan2(Qn[:, 1], Qn[:, 0])
            dz = 0.0004 * np.sin(rrn * Rl / 0.004 * 2 * math.pi)
            if FESS: dz -= 0.003 * FESS * (np.cos(an_ * 3 + rg.uniform(0, 6)) > 0.985) * (rrn > 0.2)
            zt = zt + (dz if lato else -dz)
            Vn = np.c_[Qn, zt]; i0 = sum(len(v) for v in Vf); Vf.append(Vn)
            Af.append(np.c_[np.full(n, 2), rrn, an_, np.zeros(n)])
            nuovo = list(range(i0, i0 + n))
            for j in range(n):
                q = (anello_prec[j], anello_prec[(j + 1) % n], nuovo[(j + 1) % n], nuovo[j])
                facce.append(q if lato else q[::-1])
            anello_prec = nuovo
        i0 = sum(len(v) for v in Vf); zc = np.array([[cen[0], cen[1], V[i_r, :, 2].mean()]]); Vf.append(zc)
        Af.append(np.array([[2, np.hypot(*cen) / Rl, 0.0, 0.0]]))
        for j in range(n):
            t_ = (anello_prec[j], anello_prec[(j + 1) % n], i0)
            facce.append(t_ if lato else t_[::-1])
    Vall = np.concatenate(Vf); Aall = np.concatenate(Af)
    # la testa (tipo 2) anche sull'anello di bordo, perché il colore della testa arrivi allo spigolo
    return Vall, facce, Aall

# ---------------------------------------------------------------- raccolta dei pezzi in un'unica maglia con gli attributi
class Mucchio:
    def __init__(s): s.V, s.F, s.A, s.n, s.pid = [], [], [], 0, 0
    def aggiungi(s, V, F, A, M, t, sp, tono):
        W = V @ M.T + t; s.V.append(W); s.F.extend([tuple(i + s.n for i in f) for f in F])
        A = A.copy(); A[:, 3] = ["faggio", "quercia", "conifera"].index(sp) + 0.1 * tono; s.A.append(A); s.n += len(V); s.pid += 1
        return W
    def bm(s):
        bm = bmesh.new(); V = np.concatenate(s.V); vs = [bm.verts.new(tuple(map(float, p))) for p in V]
        for f in s.F:
            try: bm.faces.new([vs[i] for i in f])
            except ValueError: pass
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        for f in bm.faces: f.normal_flip()        # lo spessore del foglio va verso dentro
        return bm, V, np.concatenate(s.A)

def colore_legna(V, A):
    """Colore dagli attributi del vertice originale più vicino."""
    albero = cKDTree(V)
    def f(P, N, c):
        _, ii = albero.query(P, k=1); a = A[ii]; tipo, rr, an, sp = a[:, 0], a[:, 1], a[:, 2], a[:, 3]
        spi = np.floor(sp + 0.01).astype(int); tono = (sp - spi)[:, None]
        cort = np.array([SPECIE[k][0] for k in ("faggio", "quercia", "conifera")])[spi]
        legn = np.array([SPECIE[k][1] for k in ("faggio", "quercia", "conifera")])[spi]
        dur = np.array([SPECIE[k][2] for k in ("faggio", "quercia", "conifera")])[spi]
        out = np.zeros((len(P), 3))
        # corteccia: più scura nei solchi (normali che guardano di lato rispetto al raggio non le abbiamo: rumore lungo l'asse)
        cc = cort * (0.82 + 0.22 * rumore(P * [1, 1, 1], 30, 2, 111)[:, None]) * (0.9 + 0.2 * tono)
        cc = mixv(cc, smooth(0.6, 0.85, rumore(P, 70, 2, 112)), cort * 0.5, 0.6)
        if SOPRA == "muschio": cc = mixv(cc, smooth(0.62, 0.8, rumore(P, 5, 3, 113)) * smooth(0.5, 0.15, P[:, 2]) * smooth(-0.1, 0.6, N[:, 2]), TIN["muschio"], 0.6)
        # spacco: legno chiaro con fibre
        cs = legn * (0.82 + 0.22 * rumore(P * [1, 1, 1], 55, 2, 114)[:, None]) * (0.9 + 0.2 * tono)
        cs = mixv(cs, smooth(0.5, 0.0, rr) * 0.6, dur, 0.7)
        # testa: anelli, alburno chiaro, durame, midollo, fessure
        ring = 0.5 + 0.5 * np.sin(rr * 2 * math.pi * (8 + 4 * tono[:, 0]) + 0.6 * np.sin(an * 5))
        ct = legn * (0.82 + 0.16 * ring[:, None])
        ct = mixv(ct, smooth(0.62, 0.35, rr), dur, 0.75)
        ct = mixv(ct, smooth(0.93, 1.0, rr), cort, 0.9)
        ct = mixv(ct, smooth(0.06, 0.0, rr), dur * 0.6, 0.9)
        if INGR: ct = mixv(ct, np.full(len(P), 0.6 * INGR), TIN["legno_grigio"], 1.0); cs = mixv(cs, np.full(len(P), 0.3 * INGR), TIN["legno_grigio"], 1.0)
        out = np.where((tipo == 0)[:, None], cc, np.where((tipo == 1)[:, None], cs, ct))
        if SOPRA == "neve": out = mixv(out, smooth(0.55, 0.9, N[:, 2]) * smooth(ZNEVE - 0.15, ZNEVE, P[:, 2]) * smooth(0.3, 0.6, rumore(P, 12, 2, 115)), TIN["neve"], 0.9)
        return out
    return f

# ---------------------------------------------------------------- posa a strati (profilo di appoggio lungo un asse)
PEN = 0.0025
class Profilo:
    """Altezza della cima della pila lungo u (passo 5 mm)."""
    def __init__(s, u0, u1, z0=0.0):
        s.u0 = u0; s.du = 0.005; s.h = np.full(int((u1 - u0) / s.du) + 2, z0)
    def i(s, u): return np.clip(((np.asarray(u) - s.u0) / s.du).astype(int), 0, len(s.h) - 1)
    def prova(s, Q):           # quanto va alzato (dz) il contorno Q (n,2) in (u, z) perché poggi, senza posarlo
        E = fitto(np.c_[np.r_[Q[:, 0], Q[0, 0]], np.zeros(len(Q) + 1), np.r_[Q[:, 1], Q[0, 1]]], 0.003)
        return np.max(s.h[s.i(E[:, 0])] - E[:, 2]) - PEN, E
    def posa(s, Q):
        dz, E = s.prova(Q); E[:, 2] += dz; ii = s.i(E[:, 0]); np.maximum.at(s.h, ii, E[:, 2]); return dz
    def media(s, a, b): return float(np.mean(s.h[s.i(a):s.i(b) + 1]))

def gira_sezione(P2, a): c, s_ = math.cos(a), math.sin(a); return P2 @ np.array([[c, -s_], [s_, c]]).T

MU = Mucchio(); SP_USATE = set()
def kind_di(pez): return {"ciocchi_spaccati": "ciocco", "rami": "ramo", "tondelli": "tondo", "ceppi": "ceppo"}[pez]

def catasta(u0, u1, z0, prof_base, asse_lungo="y", y_fronte=0.0, L_med=L0, H=HC, rastrema=0.18, kind=None, diam=D0, lo_hi=None):
    """Riempie la catasta fra u0 e u1 (u = x se i pezzi vanno lungo y, u = y se vanno lungo x) fino ad altezza H."""
    kind = kind or kind_di(PEZ); lo, hi = lo_hi or (diam * 0.75, diam * 1.25)
    pr = Profilo(u0 - 0.3, u1 + 0.3, z0); pr.h[:] = prof_base(np.arange(len(pr.h)) * pr.du + pr.u0)
    cur = u0; riga = 0; n = 0; tent = 0
    while n < 900 and tent < 5000:
        tent += 1
        hm = pr.media(u0 + 0.05, u1 - 0.05)
        if hm >= z0 + H: break
        a_ = u0 + rastrema * (hm - z0); b_ = u1 - rastrema * (hm - z0)
        if cur > b_: cur = a_ + float(RR.uniform(0, 0.4)) * diam * 0.5; riga += 1
        rg = np.random.default_rng(int(RR.integers(1, 10 ** 9))); Rl = float(rg.uniform(lo, hi)) / 2
        L = float(np.clip(L_med * rg.uniform(0.85, 1.12), *R.dati["misure"][LUNGO]["campo"])) if FORMA != "tronchi_interi" else L_med * rg.uniform(0.9, 1.05)
        sp = specie_pezzo(); SP_USATE.add(sp)
        V, F, A = maglia_pezzo(kind, Rl, L, sp, rg)
        # sezione nel piano (u, z): chi accatasta gira il pezzo finché si incastra meglio fra quelli sotto (prova 10 giri e 3 posti)
        L2 = V[:, 2]; mid = np.abs(L2 - L / 2) < max(L / 8, 0.02)
        best = None
        for aa in list(rg.uniform(0, 2 * math.pi, 10)):
            Rz = np.array([[math.cos(aa), -math.sin(aa), 0], [math.sin(aa), math.cos(aa), 0], [0, 0, 1]])
            cs = (V[mid] @ Rz.T)[:, :2]; um = cs[:, 0].min(); uM = cs[:, 0].max()
            for sh in (-0.01, 0.0, 0.012):
                du = cur - um + sh
                if du + uM > b_ + 0.02: continue
                dz, _ = pr.prova(np.c_[cs[:, 0] + du, cs[:, 1]]); cima_ = dz + cs[:, 1].max(); fondo = dz + cs[:, 1].min()
                sc = cima_ + 0.6 * fondo
                if best is None or sc < best[0]: best = (sc, aa, du, Rz, um, uM, cs)
        if best is None: cur = b_ + 1; continue
        _, aa, du, Rz, um, uM, cs = best
        dz = pr.posa(np.c_[cs[:, 0] + du, cs[:, 1]])
        if dz + cs[:, 1].min() > z0 + H - 0.3 * diam and hm > z0 + H - diam:      # non si posa sopra la cima voluta
            cur = du + uM; continue
        yoff = y_fronte + float(rg.uniform(-0.025, 0.025))
        if asse_lungo == "y":
            M = np.array([[1, 0, 0], [0, 0, 1], [0, 1, 0]]) @ Rz; t = np.array([du, yoff, dz])
        else:
            M = np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0]]) @ Rz; t = np.array([yoff, du, dz])
        MU.aggiungi(V, F, A, M, t, sp, float(rg.random()))
        cur = du + uM - 0.003; n += 1
    return pr, n

def fascina(cx, cy, cz, Lf, Df, asse="y", rg=None):
    """Fascina: rami fitti dentro un cerchio, due ritorte attorno; posta col suo asse lungo «asse»."""
    rg = rg or np.random.default_rng(int(RR.integers(1, 10 ** 9))); nr = int((Df / 0.04) ** 2 * 0.75); pts = []
    for k in range(nr * 4):
        a, r = rg.uniform(0, 2 * math.pi), Df / 2 * math.sqrt(rg.random()) * 0.92
        if all((r * math.cos(a) - p[0]) ** 2 + (r * math.sin(a) - p[1]) ** 2 > 0.03 ** 2 for p in pts): pts.append((r * math.cos(a), r * math.sin(a)))
        if len(pts) >= nr: break
    sp = specie_pezzo(); SP_USATE.add(sp)
    M = np.array([[1, 0, 0], [0, 0, 1], [0, 1, 0]]) if asse == "y" else np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0]])
    for (px, py) in pts:
        Rl = float(rg.uniform(0.012, 0.024)); L = Lf * rg.uniform(0.95, 1.05)
        V, F, A = maglia_pezzo("ramo", Rl, L, sp, rg)
        # verso le ritorte i rami si stringono
        V[:, 0] = V[:, 0] + px; V[:, 1] = V[:, 1] + py
        z = V[:, 2]; stretta = 1 - 0.12 * (np.exp(-((z - L * 0.28) / 0.06) ** 2) + np.exp(-((z - L * 0.72) / 0.06) ** 2))
        V[:, 0] *= stretta; V[:, 1] *= stretta; V[:, 2] += float(rg.uniform(-0.025, 0.025)) - L / 2 + Lf / 2
        MU.aggiungi(V, F, A, M, np.array([cx, cy, cz]) - M @ np.array([0, 0, Lf / 2]), sp, float(rg.random()))
    # ritorte: due giri di vimine ritorto
    for k, f_ in enumerate((0.28, 0.72)):
        bm = bmesh.new(); th = np.linspace(0, 2 * math.pi * 2, 160)
        for s in range(2):
            ph = th * 7 + s * math.pi; rr = Df / 2 * 0.88 + 0.006 * np.cos(ph)
            loc = np.c_[rr * np.cos(th), rr * np.sin(th), Lf * f_ - Lf / 2 + 0.01 * th / (4 * math.pi) + 0.006 * np.sin(ph)]
            tubo_in(bm, loc @ M.T + np.array([cx, cy, cz]), 0.005, 6)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        RITORTE.append(bm)
RITORTE = []

# ---------------------------------------------------------------- dove sta: muro, tettoia, forno, cortile
IMPR_P, IMPR_M = [], []
def impronta_pav(nome, cx, cy, rx, ry, *parti):
    rx, ry = max(rx, 0.03), max(ry, 0.03)          # almeno un passo e mezzo del pavimento rado (4 cm), sennò cade fra i suoi punti
    IMPR_P.append((nome, cx - rx, cx + rx, cy - ry, cy + ry)); unisci(nome, "pavimento")
    for p in parti: unisci(p, nome)
MURO = POS in ("muro_della_casa", "accanto_al_forno") or FORMA == "catasta_contro_il_muro"
DEP = L0 if FORMA not in ("tronchi_interi",) else D0 * 4      # profondità della catasta
if FORMA == "fascine": DEP = L0
YW = DEP / 2 + 0.04 if MURO else None
LCx = LC if FORMA not in ("mucchio_disordinato", "tronchi_interi") else (1.5 if FORMA == "mucchio_disordinato" else L0)
X0, X1 = -LCx / 2, LCx / 2
TRAV = []
if BASE == "su_traversi" and FORMA != "tronchi_interi":
    for k, yy in enumerate((-DEP * 0.3, DEP * 0.3)):
        rg = np.random.default_rng(int(RR.integers(1, 10 ** 9))); r_ = 0.05
        pts = [(X0 - 0.12, yy, r_), (X1 + 0.12, yy + float(rg.uniform(-0.02, 0.02)), r_)]
        legno_(f"traverso_{k + 1}", tornio([(0, r_), (X1 - X0 + 0.24, r_ * 0.9)], lati=16), vox=0.004, asse=2,
               posa=lambda P, yy=yy, r_=r_: np.c_[P[:, 2] + X0 - 0.12, P[:, 1] + yy, P[:, 0] * 0 + P[:, 0] * 0 + P[:, 1] * 0 + r_ + P[:, 0]] if False else np.c_[P[:, 2] + X0 - 0.12, P[:, 0] + yy, P[:, 1] + r_ - 0.001],
               extra=lambda P, N, c: mixv(c, np.ones(len(P)) * 0.85, TIN["corteccia"], 1.0), smusso=0.0)
        impronta_pav(f"impronta_traverso_{k + 1}", 0, yy, (X1 - X0) / 2 + 0.12, 0.04, f"traverso_{k + 1}"); TRAV.append(f"traverso_{k + 1}")
    difetto("base", "due traversi tondi sotto la catasta, che la tengono sollevata dall'umido", "base della scheda delle variabili")
Z_BASE = 0.1 - 0.001 if TRAV else 0.0008

# ---------------------------------------------------------------- la legna
PR = None
if FORMA in ("catasta_contro_il_muro", "catasta_libera_tra_pali"):
    yf = (YW - 0.03 - DEP / 2) if MURO and FORMA == "catasta_contro_il_muro" else 0.0
    ras = 0.0 if FORMA == "catasta_libera_tra_pali" else 0.22
    def base_prof(u):
        if TRAV: return np.full_like(u, 0.1 - 0.0005)
        return np.full_like(u, 0.0008)
    PR, NP = catasta(X0, X1, Z_BASE, base_prof, "y", yf - DEP / 2 + L0 / 2 if False else yf - L0 / 2, L0, HC, ras)
    difetto("catasta", f"{NP} pezzi posati a file, ciascuno sui due sotto; {'teste sfalsate a mano' if PEZ == 'ciocchi_spaccati' else 'pezzi tondi'}", "forma della scheda delle variabili; coerenza catasta_ordinata: stessa pezzatura e direzione")
    if FORMA == "catasta_libera_tra_pali":
        for k, (xx, yy) in enumerate(((X0 - 0.06, -DEP * 0.42 + yf), (X0 - 0.06, DEP * 0.42 + yf), (X1 + 0.06, -DEP * 0.42 + yf), (X1 + 0.06, DEP * 0.42 + yf))):
            rg = np.random.default_rng(int(RR.integers(1, 10 ** 9))); hp = HC + 0.18 + float(rg.uniform(-0.05, 0.05)); lean = float(rg.normal(0, 0.02))
            prof = [(-0.05, 0.045), (hp - 0.06, 0.04), (hp, 0.008)]
            legno_(f"palo_{k + 1}", tornio(prof, lati=14), vox=0.004, asse=2, posa=lambda P, xx=xx, yy=yy, lean=lean: (P @ rot("y", lean).T) + np.array([xx, yy, 0.0]),
                   extra=lambda P, N, c: mixv(c, smooth(0.3, 0.6, rumore(P, 20, 2, 116)), TIN["corteccia"], 0.7), smusso=0.0)
            impronta_pav(f"impronta_palo_{k + 1}", xx, yy, 0.06, 0.06, f"palo_{k + 1}")
        difetto("pali", "quattro pali piantati alle teste reggono le file", "forma della scheda delle variabili")
elif FORMA == "fascine":
    yf = (YW - 0.03 - L0 / 2) if MURO else 0.0
    pr = Profilo(X0 - 0.3, X1 + 0.3); pr.h[:] = (0.1 - 0.0005) if TRAV else 0.0008; cur = X0; nf = 0; tent = 0
    while tent < 200:
        tent += 1; hm = pr.media(X0 + 0.1, X1 - 0.1)
        if hm >= HC: break
        Df = R.misura("diametro_fascina") * float(RR.uniform(0.9, 1.1))
        if cur + Df > X1: cur = X0 + float(RR.uniform(0, 0.5)) * Df * 0.5
        th = np.linspace(0, 2 * math.pi, 40); Q = np.c_[cur + Df / 2 + Df / 2 * np.cos(th), Df / 2 + Df / 2 * np.sin(th) * 0.92]
        dz = pr.posa(Q) + PEN * 0.0 + 0.01
        fascina(cur + Df / 2, yf, dz + Df / 2, L0, Df, "y"); cur += Df * 0.95; nf += 1
    PR = pr
    difetto("fascine", f"{nf} fascine di rami legate con due ritorte, posate a file", "forma della scheda delle variabili")
elif FORMA == "tronchi_interi":
    yf = (YW - 0.03 - DEP / 2) if MURO else 0.0
    if TRAV:
        for k, xx in enumerate((-L0 * 0.32, L0 * 0.32)):
            r_ = 0.06
            legno_(f"traverso_{k + 1}", tornio([(0, r_), (DEP + 0.5, r_ * 0.92)], lati=16), vox=0.004, asse=2,
                   posa=lambda P, xx=xx, r_=r_: np.c_[P[:, 0] + xx, P[:, 2] - (DEP + 0.5) / 2 + yf, P[:, 1] + r_ - 0.001],
                   extra=lambda P, N, c: mixv(c, np.ones(len(P)) * 0.85, TIN["corteccia"], 1.0), smusso=0.0)
            impronta_pav(f"impronta_traverso_{k + 1}", xx, yf, 0.05, (DEP + 0.5) / 2, f"traverso_{k + 1}"); TRAV.append(f"traverso_{k + 1}")
        difetto("base", "due traversi sotto i tronchi", "base della scheda delle variabili")
    base = (0.12 - 0.0005) if TRAV else 0.0008
    nb = int(RR.integers(3, 5)); y0 = yf - DEP / 2
    PR, NP = catasta(y0, y0 + DEP, base, lambda u: np.full_like(u, base), "x", -L0 / 2, L0, D0 * (nb - 0.6), 0.9, kind="tronco", diam=D0)
    # puntelli ai piedi: due cunei piantati che non li fanno rotolare
    for k, yy in enumerate((y0 - 0.05, y0 + DEP + 0.05)):
        legno_(f"cuneo_{k + 1}", prisma([(-0.05, -0.03), (0.05, -0.03), (0.05, 0.03), (-0.05, 0.03)], -0.05, 0.16), vox=0.003, asse=2,
               posa=lambda P, yy=yy: P @ rot("x", 0.25 if yy > y0 else -0.25).T + np.array([0.0, yy, 0.0]))
        impronta_pav(f"impronta_cuneo_{k + 1}", 0.0, yy, 0.06, 0.05, f"cuneo_{k + 1}")
    difetto("tronchi", f"{NP} tronchi interi a piramide, fermati da due cunei", "forma della scheda delle variabili")
else:   # mucchio disordinato: pezzi buttati su una mappa d'altezza a celle da 1 cm
    kind = kind_di(PEZ); Ax, Ay = max(1.8, D0 * 7), max(1.4, D0 * 5.5)
    yf = (YW - 0.03 - Ay / 2) if MURO else 0.0
    nx, ny = int(Ax / 0.01) + 1, int(Ay / 0.01) + 1; HM = np.full((nx, ny), 0.0008)
    kind = kind_di(PEZ); NP = {"ciocco": 60, "ramo": 110, "tondo": 60, "ceppo": 13}[kind]
    for k in range(NP):
        rg = np.random.default_rng(int(RR.integers(1, 10 ** 9))); Rl = float(rg.uniform(D0 * 0.75, D0 * 1.25)) / 2
        L = float(np.clip(L0 * rg.uniform(0.85, 1.12), *R.dati["misure"][LUNGO]["campo"])); sp = specie_pezzo(); SP_USATE.add(sp)
        V, F, A = maglia_pezzo(kind, Rl, L, sp, rg)
        ritto = kind == "ceppo" and rg.random() < 0.35
        M = rot("z", float(rg.uniform(0, 2 * math.pi))) @ (np.eye(3) if ritto else rot("y", math.pi / 2) @ rot("z", float(rg.uniform(0, 2 * math.pi))))
        W = V @ M.T; W -= W.mean(0)
        best = None
        for _ in range(24):
            cx = float(np.clip(rg.normal(0, Ax * 0.25), -Ax / 2 + L / 2, Ax / 2 - L / 2)); cy = float(np.clip(rg.normal(0, Ay * 0.25), -Ay / 2 + L / 2, Ay / 2 - L / 2))
            ix = np.clip(((W[:, 0] + cx + Ax / 2) / 0.01).astype(int), 0, nx - 1); iy = np.clip(((W[:, 1] + cy + Ay / 2) / 0.01).astype(int), 0, ny - 1)
            dz = np.max(HM[ix, iy] - W[:, 2]) - PEN; sc = dz + W[:, 2].min() + 0.12 * math.hypot(cx / Ax, cy / Ay)
            if best is None or sc < best[0]: best = (sc, cx, cy, dz, ix, iy)
        _, cx, cy, dz, ix, iy = best; W[:, 0] += cx; W[:, 1] += cy; W[:, 2] += dz
        np.maximum.at(HM, (ix, iy), W[:, 2])
        W[:, 1] += yf; MU.aggiungi(V, F, A, M, (W - V @ M.T)[0], sp, float(rg.random()))
    PR = None
    difetto("mucchio", f"{NP} pezzi buttati alla rinfusa, ciascuno appoggiato dove cade", "forma della scheda delle variabili")

bmL, VL, AL = MU.bm()
ogg("legna", bmL, 0.004, TIN["legno_faggio"], foglio=0.0012, extra=colore_legna(VL, AL))
# appoggi della legna: a terra (impronta fitta sotto le prime file) o sui traversi
bassi = VL[VL[:, 2] < (0.1 + 0.004 if TRAV else 0.004)]
if TRAV: unisci("legna", *TRAV)
else:
    x0, y0 = bassi[:, :2].min(0); x1, y1 = bassi[:, :2].max(0)
    impronta_pav("impronta_legna", (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2 + 0.01, (y1 - y0) / 2 + 0.01, "legna")
for k, bm in enumerate(RITORTE):
    ogg(f"ritorta_{k + 1}", bm, 0.0018, TIN["ritorta"], extra=lambda P, N, c: c * (0.85 + 0.25 * rumore(P, 60, 2, 117)[:, None])); unisci(f"ritorta_{k + 1}", "legna")
VMAX = VL.max(0); VMIN = VL.min(0); ZNEVE = float(np.percentile(VL[:, 2], 90))

# ---------------------------------------------------------------- coperture: tettoia sulla catasta, cortecce sopra
def cima(x, y):
    """Quota della cima della legna sopra (x, y) dai vertici (griglia da 2 cm)."""
    return CIMA[np.clip(((x - VMIN[0]) / 0.02).astype(int), 0, CIMA.shape[0] - 1), np.clip(((y - VMIN[1]) / 0.02).astype(int), 0, CIMA.shape[1] - 1)]
CIMA = np.zeros((int((VMAX[0] - VMIN[0]) / 0.02) + 2, int((VMAX[1] - VMIN[1]) / 0.02) + 2))
np.maximum.at(CIMA, (((VL[:, 0] - VMIN[0]) / 0.02).astype(int), ((VL[:, 1] - VMIN[1]) / 0.02).astype(int)), VL[:, 2])
from scipy.ndimage import maximum_filter, gaussian_filter, distance_transform_edt
# celle senza legna sopra (fra un pezzo e l'altro): prendono la quota della cella piena più vicina, così i fogli sopra non cadono a terra
_vuote = CIMA <= 0.0
if _vuote.any():
    _, (_ix, _iy) = distance_transform_edt(_vuote, return_indices=True); CIMA = CIMA[_ix, _iy]
CIMA_X = gaussian_filter(np.percentile(CIMA, 80, axis=1), 2.0)          # cima della legna lungo x
def cima_x(x): return CIMA_X[np.clip(((np.asarray(x) - VMIN[0]) / 0.02).astype(int), 0, len(CIMA_X) - 1)]

if COP == "cortecce_sopra":
    n = max(3, int((X1 - X0) / 0.35))
    for k in range(n):
        rg = np.random.default_rng(int(RR.integers(1, 10 ** 9))); xc = X0 + (k + 0.5) * (X1 - X0) / n + float(rg.uniform(-0.04, 0.04))
        wl = float(rg.uniform(0.3, 0.42)); ll = (VMAX[1] - VMIN[1]) * float(rg.uniform(0.95, 1.05)); yc = (VMIN[1] + VMAX[1]) / 2
        us = np.arange(-wl / 2, wl / 2 + 1e-6, 0.003); vs = np.arange(-ll / 2, ll / 2 + 1e-6, 0.003); U, Vv = np.meshgrid(us, vs, indexing="ij")
        X_ = xc + U; Y_ = yc + Vv
        Zs = cima_x(X_) - 0.006 + 0.014 * np.cos(U / (wl / 2) * math.pi / 2) + 0.004 * np.sin(Vv * 7 + k)
        bm = su(griglia_pts(np.stack([X_, Y_, Zs - 0.004], -1)))
        cort = SPECIE[SP0 or "quercia"][0]
        ogg(f"corteccia_{k + 1}", bm, 0.004, cort, foglio=0.007, extra=lambda P, N, c, cort=cort: mixv(c * (0.8 + 0.3 * rumore(P, 25, 2, 118)[:, None]), smooth(0.4, 0.9, np.abs(np.sin(P[:, 0] * 90 + 3 * np.sin(P[:, 1] * 8)))), cort * 0.45, 0.6))
        unisci(f"corteccia_{k + 1}", "legna")
    difetto("copertura", f"{n} cortecce larghe stese sulla cima, a tegola", "copertura della scheda delle variabili")
TETTO = []
def tettoia_su(x0, x1, y_dietro, y_davanti, z_dietro, z_davanti, nome="tettoia", pali_davanti=True, muro_dietro=True):
    """Tetto d'assi su due travicelli: dietro murati (o su pali), davanti su due pali."""
    for k, xx in enumerate((x0 + 0.08, x1 - 0.08)):
        legno_(f"{nome}_travicello_{k + 1}", tubo(fitto([(xx, y_dietro + 0.01, z_dietro), (xx, y_davanti - 0.06, z_davanti)], 0.01), 0.045, 4), asse=1)
        if muro_dietro:
            IMPR_M.append((f"impronta_{nome}_{k + 1}", xx - 0.07, xx + 0.07, z_dietro - 0.07, z_dietro + 0.07)); unisci(f"{nome}_travicello_{k + 1}", f"impronta_{nome}_{k + 1}")
        legno_(f"{nome}_palo_{k + 1}", scatola(xx - 0.045, xx + 0.045, y_davanti - 0.1, y_davanti - 0.01, -0.02, z_davanti - 0.02), asse=2)
        unisci(f"{nome}_travicello_{k + 1}", f"{nome}_palo_{k + 1}"); impronta_pav(f"impronta_{nome}_palo_{k + 1}", xx, y_davanti - 0.055, 0.06, 0.06, f"{nome}_palo_{k + 1}")
        if not muro_dietro:
            legno_(f"{nome}_palo_dietro_{k + 1}", scatola(xx - 0.045, xx + 0.045, y_dietro, y_dietro + 0.09, -0.02, z_dietro - 0.02), asse=2)
            unisci(f"{nome}_travicello_{k + 1}", f"{nome}_palo_dietro_{k + 1}"); impronta_pav(f"impronta_{nome}_palo_dietro_{k + 1}", xx, y_dietro + 0.045, 0.06, 0.06, f"{nome}_palo_dietro_{k + 1}")
    na = int((y_dietro - y_davanti) / 0.18) + 2; sl = (z_dietro - z_davanti) / (y_dietro - y_davanti)
    for j in range(na):
        ya = y_davanti - 0.12 + j * 0.18; yb = ya + 0.175; za = z_davanti + (ya - y_davanti) * sl + 0.04; zb = za + 0.175 * sl
        rg = np.random.default_rng(int(RR.integers(1, 10 ** 9)))
        bm = prisma([(x0 - 0.15, 0), (x1 + 0.15 + float(rg.uniform(-0.04, 0.04)), 0), (x1 + 0.15, 0.175), (x0 - 0.15, 0.175)], 0, 0.022)
        ang = math.atan(sl)
        legno_(f"{nome}_asse_{j + 1}", bm, asse=0, posa=lambda P, ya=ya, za=za, ang=ang: P @ rot("x", ang).T + np.array([0, ya, za]))
        unisci(f"{nome}_asse_{j + 1}", f"{nome}_travicello_1", f"{nome}_travicello_2"); TETTO.append(f"{nome}_asse_{j + 1}")
if COP == "tettoia":
    ztop = float(VMAX[2])
    if MURO: tettoia_su(X0 - 0.1, X1 + 0.1, YW, VMIN[1] - 0.15, ztop + 0.38, ztop + 0.16)
    else: tettoia_su(X0 - 0.1, X1 + 0.1, VMAX[1] + 0.12, VMIN[1] - 0.15, ztop + 0.3, ztop + 0.16, muro_dietro=False)
    difetto("copertura", "tettoietta d'assi a uno spiovente sopra la catasta, su due pali", "copertura della scheda delle variabili")
if POS == "sotto_la_tettoia":
    zt = R.misura("alta_tettoia"); ztop = max(float(VMAX[2]) + 0.35, zt)
    tettoia_su(X0 - 0.45, X1 + 0.45, (YW if MURO else VMAX[1] + 0.35), VMIN[1] - 0.6, ztop + 0.35, ztop, nome="legnaia", muro_dietro=MURO)
    difetto("posizione", "sotto la tettoia della legnaia: quattro pali e un tetto d'assi", "posizione della scheda delle variabili")

if SOPRA == "neve" and PR is not None:
    xs_ = np.arange(VMIN[0] + 0.03, VMAX[0] - 0.03, 0.003); ys_ = np.arange(VMIN[1] + 0.05, VMAX[1] - 0.05, 0.004)
    X_, Y_ = np.meshgrid(xs_, ys_, indexing="ij")
    Zn = cima_x(X_) - 0.008 + 0.03 * smooth(0.0, 0.08, np.minimum(X_ - VMIN[0], VMAX[0] - X_)) * smooth(0.0, 0.06, np.minimum(Y_ - VMIN[1], VMAX[1] - Y_)) + 0.006 * rumore(np.stack([X_, Y_, X_ * 0], -1).reshape(-1, 3), 8, 2, 132).reshape(X_.shape)
    bm = su(griglia_pts(np.stack([X_, Y_, Zn], -1)))
    ogg("neve", bm, 0.004, TIN["neve"], foglio=0.004, extra=lambda P, N, c: c * (0.95 + 0.06 * rumore(P, 20, 2, 119)[:, None])); unisci("neve", "legna")
    difetto("sopra", "una coltre di neve sulla cima delle file", "sopra della scheda delle variabili")

# ---------------------------------------------------------------- ceppo con l'ascia piantata
if SOPRA == "ascia_piantata_nel_ceppo":
    rg = np.random.default_rng(int(RR.integers(1, 10 ** 9))); Rc = 0.22; Hc_ = 0.42; sp = SP0 or "quercia"
    xc = (X1 + 0.55) if FORMA != "mucchio_disordinato" else 1.15; yc = (VMIN[1] - 0.15) if FORMA != "mucchio_disordinato" else -0.3
    V, F, A = maglia_pezzo("ceppo", Rc, Hc_, sp, rg, ascia=False)
    m2 = Mucchio(); W = m2.aggiungi(V, F, A, np.eye(3), np.array([xc, yc, 0.0]), sp, 0.5); bmc, Vc, Ac = m2.bm()
    ogg("ceppo", bmc, 0.004, TIN["legno_faggio"], foglio=0.0012, extra=colore_legna(Vc, Ac))
    impronta_pav("impronta_ceppo", xc, yc, Rc + 0.01, Rc + 0.01, "ceppo")
    # ascia: testa a cuneo piantata nella testa del ceppo, manico curvo
    a_ = float(rg.uniform(0, 2 * math.pi)); ztop = float(Vc[:, 2].max())
    prof = [(-0.06, 0.0), (0.06, 0.0), (0.075, 0.09), (0.03, 0.115), (-0.03, 0.115), (-0.075, 0.09)]
    bm = bmesh.new(); top_, bot_ = [], []
    for (u, w) in prof:
        sp_ = 0.016 * (1 - w / 0.115) ** 0.7 + 0.001 if w < 0.1 else 0.016
        top_.append(bm.verts.new((u, sp_ * 0 + 0.0, w))); bot_.append(None)
    bm.free()
    # cuneo: lama sottile in basso (dentro il ceppo), occhio spesso in alto
    pts3 = []
    bm = bmesh.new(); anelli = []
    for w in np.linspace(0.0, 0.13, 12):
        larg = 0.065 + 0.02 * (1 - w / 0.13) ** 2 if w < 0.1 else 0.03; sp_ = 0.002 + 0.016 * min(1, w / 0.1) ** 0.8
        anelli.append([bm.verts.new((u, v, w)) for u, v in ((-larg, -sp_), (larg, -sp_), (larg, sp_), (-larg, sp_))])
    for A_, B_ in zip(anelli, anelli[1:]):
        for i in range(4): bm.faces.new((A_[i], A_[(i + 1) % 4], B_[(i + 1) % 4], B_[i]))
    bm.faces.new(anelli[0][::-1]); bm.faces.new(anelli[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    Mh = rot("z", a_) @ rot("y", 0.25)
    ferro = FER.get("ferro", TIN["piombo"])
    ogg("ascia_testa", bm, 0.0015, ferro, posa=lambda P, Mh=Mh: P @ Mh.T + np.array([xc, yc, ztop - 0.045]),
        extra=lambda P, N, c: mixv(c * (0.8 + 0.3 * rumore(P, 40, 2, 120)[:, None]), smooth(0.03, 0.0, P[:, 2] - (ztop - 0.045)), TIN["pittura_bianca"] * 0.6, 0.5))
    unisci("ascia_testa", "ceppo")
    man = np.array([(0.0, 0.0, 0.115), (0.02, 0.0, 0.3), (0.0, 0.0, 0.5), (-0.03, 0.0, 0.68), (-0.02, 0.0, 0.76)])
    legno_("ascia_manico", tubo(fitto(man, 0.008), np.linspace(0.016, 0.019, max(2, len(fitto(man, 0.008)))), 10), vox=0.0025, asse=2,
           posa=lambda P, Mh=Mh: P @ Mh.T + np.array([xc, yc, ztop - 0.045]), smusso=0.0)
    unisci("ascia_manico", "ascia_testa")
    difetto("sopra", "ceppo da spaccare con l'ascia piantata nella testa", "sopra della scheda delle variabili")

# schegge e scaglie di corteccia per terra davanti alla legna
rg = np.random.default_rng(int(RR.integers(1, 10 ** 9))); bm = bmesh.new(); SCH = []
cxs = (VMIN[0] + VMAX[0]) / 2; yfr = VMIN[1] - 0.12
for k in range(40):
    x = float(rg.uniform(VMIN[0] - 0.1, VMAX[0] + 0.1)); y = float(rg.uniform(yfr - 0.3, yfr + 0.05)); l, w_ = float(rg.uniform(0.02, 0.07)), float(rg.uniform(0.006, 0.02))
    a = float(rg.uniform(0, math.pi)); c, s = math.cos(a), math.sin(a)
    q = [(x + c * u - s * v, y + s * u + c * v) for u, v in ((-l / 2, -w_ / 2), (l / 2, -w_ / 2 * 0.5), (l / 2, w_ / 2 * 0.5), (-l / 2, w_ / 2))]
    vb = [bm.verts.new((px, py, 0.0006)) for px, py in q]; vt = [bm.verts.new((px, py, 0.0006 + 0.004)) for px, py in q]
    bm.faces.new(vb[::-1]); bm.faces.new(vt)
    for i in range(4): bm.faces.new((vb[i], vb[(i + 1) % 4], vt[(i + 1) % 4], vt[i]))
    SCH.append((x, y))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
ogg("schegge", bm, 0.0015, TIN["legno_faggio"], extra=lambda P, N, c: mixv(c * (0.8 + 0.3 * rumore(P, 50, 2, 121)[:, None]), smooth(0.5, 0.7, rumore(P, 30, 2, 122)), TIN["corteccia"], 0.7))
xs_s = [p[0] for p in SCH]; ys_s = [p[1] for p in SCH]
impronta_pav("impronta_schegge", (min(xs_s) + max(xs_s)) / 2, (min(ys_s) + max(ys_s)) / 2, (max(xs_s) - min(xs_s)) / 2 + 0.05, (max(ys_s) - min(ys_s)) / 2 + 0.05, "schegge")

# ---------------------------------------------------------------- forno accanto alla legna
if POS == "accanto_al_forno":
    xf = VMIN[0] - 0.95; yf_ = (YW - 0.7) if MURO else 0.0; Rf = 0.75
    legno.LAVORI  # forno in muratura: zoccolo di pietra, cupola intonacata, bocca ad arco annerita
    pezzo("forno_zoccolo", scatola(xf - Rf, xf + Rf, yf_ - Rf, yf_ + Rf - 0.02, -0.02, 0.6), 0.008, 2, smusso=0.01, spigoli=0.004, materia="oggetto", colore=TIN["ciottolo"],
          extra=lambda P, N, c: mixv(c * (0.8 + 0.3 * rumore(P, 6, 3, 123)[:, None]), ((np.abs((P[:, 2] / 0.12) % 1 - 0.5) > 0.44) | (np.abs(((P[:, 0] + P[:, 1]) / 0.22 + 0.5 * np.floor(P[:, 2] / 0.12)) % 1 - 0.5) > 0.46)), TIN["intonaco_scuro"] * 0.6, 0.8))
    impronta_pav("impronta_forno", xf, yf_, Rf + 0.01, Rf + 0.01, "forno_zoccolo")
    bmf = cumulo(xf, yf_, 0.595, Rf * 1.85, Rf * 1.85, 0.62, esp=2.0, gonfio=0.0, base=1.0)
    def colf(P, N, c):
        c = mixv(c, np.ones(len(P)), TIN["intonaco"], 0.95); c = mixv(c, smooth(0.5, 0.8, rumore(P, 4, 3, 124)), TIN["intonaco_scuro"], 0.4)
        bocca = (P[:, 0] - xf) < -Rf * 0.6; du = np.abs(P[:, 1] - yf_); h = P[:, 2] - 0.6
        m = bocca & (du < 0.17) & (h < 0.28 - du * 0.6)
        c = mixv(c, m.astype(float), TIN["fuliggine"] * 0.4, 1.0)
        return mixv(c, bocca * smooth(0.45, 0.2, np.hypot(du, h - 0.15)) * smooth(0.0, 0.4, h), TIN["fuliggine"], 0.7)
    pezzo("forno_cupola", bmf, 0.008, 2, smusso=0.0, spigoli=0.003, materia="oggetto", colore=TIN["intonaco"], extra=colf); unisci("forno_cupola", "forno_zoccolo")
    difetto("posizione", "accanto al forno del pane: zoccolo di pietra e cupola intonacata con la bocca annerita", "posizione della scheda delle variabili")

# ---------------------------------------------------------------- pavimento (terra battuta) e muro di casa
def colore_pav(P, N, c):
    X, Y = P[:, 0], P[:, 1]
    c = mixv(c, np.ones(len(P)), TER_B[0], 0.9); c = mixv(c, smooth(0.3, 0.8, rumore(P * [1, 1, 0], 3, 4, 125)), TER_B[2], 0.5)
    c = mixv(c, smooth(0.6, 0.85, rumore(P * [1, 1, 0], 25, 3, 126)) * smooth(0.6, 0.0, np.abs(Y - yfr)), TIN["truciolo"], 0.6)
    if SOPRA == "neve": c = mixv(c, smooth(0.35, 0.65, rumore(P * [1, 1, 0], 2.5, 4, 127)), TIN["neve"], 0.9)
    if POS == "cortile": c = mixv(c, smooth(0.62, 0.82, rumore(P * [1, 1, 0], 4, 4, 128)), TIN["erba_secca"], 0.6)
    return c
xs = [a for r in IMPR_P for a in (r[1], r[2])] + [VMIN[0], VMAX[0]]; ys = [a for r in IMPR_P for a in (r[3], r[4])] + [VMIN[1], VMAX[1]]
x0, x1 = min(xs) - 0.45, max(xs) + 0.45; y0, y1 = min(ys) - 0.5, max(ys) + 0.45
if MURO: y1 = YW
passo_g = 0.04; xs_g = np.r_[np.arange(x0, x1 - 1e-6, passo_g), x1]; ys_g = np.r_[np.arange(y0, y1 - 1e-6, passo_g), y1]
X_, Y_ = np.meshgrid(xs_g, ys_g, indexing="ij"); bm = su(griglia_pts(np.stack([X_, Y_, np.zeros_like(X_)], -1)))
ogg("pavimento", bm, 0.004, TER_B[0], foglio=0.012, extra=colore_pav)
for nome, a0, a1, b0, b1 in IMPR_P:
    xs_ = np.arange(a0, a1 + 1e-6, 0.0034); ys_ = np.arange(b0, b1 + 1e-6, 0.0034); X_, Y_ = np.meshgrid(xs_, ys_, indexing="ij")
    ogg(nome, su(griglia_pts(np.stack([X_, Y_, np.full_like(X_, 0.0008)], -1))), 0.004, TER_B[0], foglio=0.0006, extra=colore_pav)
if MURO:
    hw = max([2.2, float(VMAX[2]) + 0.8] + [r[4] + 0.25 for r in IMPR_M]); zs_g = np.r_[np.arange(0.0, hw, passo_g), hw]; X_, Z_ = np.meshgrid(xs_g, zs_g, indexing="ij")
    # muro: zoccolo di pietre a corsi, sopra intonaco a calce con le macchie dell'umido; leggero rilievo delle pietre
    pietra = lambda X, Z: (Z < 0.55) * (np.abs(((X / 0.26 + 0.5 * np.floor(Z / 0.14)) % 1) - 0.5) < 0.46) * (np.abs((Z / 0.14) % 1 - 0.5) < 0.42)
    Yw = np.full_like(X_, YW) - 0.012 * pietra(X_, Z_)
    bm = griglia_pts(np.stack([X_, Yw, Z_], -1))
    if next(iter(bm.faces)).normal[1] > 0:
        for f in bm.faces: f.normal_flip()
    def colm(P, N, c):
        X, Z = P[:, 0], P[:, 2]
        c = mixv(c, np.ones(len(P)), TIN["intonaco"], 0.95); c = mixv(c, smooth(0.45, 0.75, rumore(P, 3, 4, 129)), TIN["intonaco_scuro"], 0.45)
        zoc = Z < 0.55; st = pietra(X, Z).astype(float)
        cz = TIN["ciottolo"] * (0.75 + 0.35 * rumore(P, 7, 3, 130)[:, None]); cz = mixv(cz, 1 - st, TIN["intonaco_scuro"] * 0.7, 0.9)
        c = np.where(zoc[:, None], cz, c)
        return mixv(c, smooth(0.9, 0.5, Z) * smooth(0.4, 0.8, rumore(P, 5, 3, 131)), TIN["fango"], 0.4)
    ogg("muro", bm, 0.004, TIN["intonaco"], foglio=0.012, extra=colm); unisci("muro", "pavimento")
    for nome, a0, a1, z0, z1 in IMPR_M:
        xs_ = np.arange(a0, a1 + 1e-6, 0.0034); zs_ = np.arange(z0, z1 + 1e-6, 0.0034); X_, Z_ = np.meshgrid(xs_, zs_, indexing="ij")
        bm = griglia_pts(np.stack([X_, np.full_like(X_, YW - 0.0008), Z_], -1))
        if next(iter(bm.faces)).normal[1] > 0:
            for f in bm.faces: f.normal_flip()
        ogg(nome, bm, 0.004, TIN["intonaco"], foglio=0.0006, extra=colm); unisci(nome, "muro")
if INGR: difetto("legna", "teste dei pezzi ingrigite", R.dati["segni"]["ingrigito"]["motivo"])
if FESS: difetto("legna", "fessure a raggiera sulle teste", R.dati["segni"]["fessure"]["motivo"])
if SOPRA == "muschio": difetto("sopra", "muschio sulla corteccia dei pezzi in basso e al nord", "sopra della scheda delle variabili")
LATO_P = None
