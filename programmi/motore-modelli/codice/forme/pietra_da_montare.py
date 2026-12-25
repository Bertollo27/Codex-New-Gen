# Forma della PIETRA DA MONTARE A CAVALLO (montatoio): gradini di pietra presso la porta della chiesa, dell'osteria o
# del signore, addossati al muro e paralleli a esso o isolati davanti al cancello. Casi reali (Historic England, montatoi
# elencati): «ragstone with large stone flag steps, 5 steps, parallel to the churchyard wall, about 3 feet» (1344264),
# «four steps to a top slab, about 3 feet» (1084555). Tipi: monolito coi gradini scavati, blocchi squadrati sovrapposti,
# corpo di pietrame con le lastre per pedate, due ceppi (il montatoio del povero). Stato: nuovo (colpi di subbia),
# consumato (pedate incavate e lucide, spigoli tondi), sbrecciato (schegge agli spigoli, una crepa, una pedata spostata),
# abbandonato (muschio, licheni, erba alta, inclinato). La pietra nasce da un campo di distanza (marching cubes), poi
# erosione lungo la normale, schegge piane dentro una sfera, licheni a rosetta messi uno per uno.
# Coordinate: Z in alto, il davanti verso −Y; il muro (se c'è) a y = YW, dietro; i gradini salgono verso +X.
import bpy, bmesh, math, json, os
import numpy as np
from legno import *
import legno
from regole import CARTELLA_REGOLE

def mescola(c, mask, col, forza=1.0):
    m = np.broadcast_to(np.clip(np.asarray(mask, float), 0, 1) * forza, (len(c),))[:, None]; col = np.asarray(col, float)
    return c * (1 - m) + (col[None, :] if col.ndim == 1 else col) * m
def _matd(nome): return json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", nome + ".json"), encoding="utf-8"))
def _mat(nome): return {k: lin(v) for k, v in _matd(nome)["colori"].items()}
TIN = _mat("tinte-contenuti_e_segni"); FER = _mat("metallo-ferro_battuto")
TER_B = [lin(t) for t in _matd("terra-battuta-bruna")["tinte"]]

TIPO = R.scheda("tipo") or "blocchi_squadrati"; GRAD = R.scheda("gradini") or "tre"; ANELLO = R.scheda("anello") or "nessuno"
STATO = R.scheda("stato") or "consumato"; POS = R.scheda("posizione") or "contro_il_muro"; MATERIA = R.scheda("materia") or "calcare"
LUS = R.lusso if R.lusso is not None else 0.3
_var = R.registro.get("variabili", {})
def non_si_applica(g, perche):
    if g in _var: _var[g]["stato"] = f"non si applica: {perche}"
def nota_var(g, testo):
    if g in _var: _var[g]["nota"] = testo
RR = R.caso("pietra_da_montare"); rg = np.random.default_rng(int(RR.integers(1, 10 ** 9)))
LICH = R.segno("licheni") or 0.0; SPORCO = R.segno("sporco") or 0.0
LICH = {"nuovo": min(LICH, 0.05), "consumato": max(LICH, 0.3), "sbrecciato": max(LICH, 0.35), "abbandonato": max(LICH, 0.8)}[STATO]

if TIPO == "ceppo_a_scalino":
    if GRAD != "due": non_si_applica("gradini", "due ceppi: uno scalino e il piano"); GRAD = "due"
    non_si_applica("materia", "il montatoio povero è di legno, due ceppi")
NG = {"due": 2, "tre": 3, "quattro_cinque": int(rg.integers(4, 6))}[GRAD]
MURO = POS == "contro_il_muro"; YW = 0.0
PIETRA = {"calcare": "pietra-calcare-chiaro", "arenaria": "pietra-arenaria-bruna", "granito": "pietra-granito"}[MATERIA]
PIE = [lin(t) for t in _matd(PIETRA)["tinte"]]

# ---------------------------------------------------------------- strumenti comuni
def scuro(c, k=0.8): return np.asarray(c) * k
def rot(asse, a):
    c, s = math.cos(a), math.sin(a)
    if asse == "x": return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
    if asse == "y": return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
def mixv(c, m, col, f=1.0):
    m = np.clip(np.asarray(m, float), 0, 1)[:, None] * f; return c * (1 - m) + np.asarray(col) * m
def fitto(pts, passo=0.003):
    pts = np.asarray(pts, float); Ls = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    s = np.linspace(0, Ls[-1], max(2, int(Ls[-1] / passo) + 1)); return np.c_[[np.interp(s, Ls, pts[:, i]) for i in range(3)]].T
def tubo(pts, r, giri=10, chiudi=True, anello=False, torsione=0.0, fase=0.0):
    """Tubo lungo una linea; torsione = giri di torsione dall'inizio alla fine (verga quadra ritorta con giri=4)."""
    pts = np.asarray(pts, float); bm = bmesh.new(); tg = np.gradient(pts, axis=0)
    if anello: tg = np.roll(pts, -1, 0) - np.roll(pts, 1, 0)
    tg /= np.linalg.norm(tg, axis=1)[:, None] + 1e-12
    rr = np.broadcast_to(np.asarray(r, float), (len(pts),)); an = []; a_prec = None
    for k, (p, t, r_) in enumerate(zip(pts, tg, rr)):
        if a_prec is None:
            a = np.cross(t, [0, 0, 1.0] if abs(t[2]) < 0.9 else [1.0, 0, 0])
        else: a = a_prec - np.dot(a_prec, t) * t                     # trasporto parallelo: niente avvitamenti non voluti
        a /= np.linalg.norm(a); b = np.cross(t, a); a_prec = a
        f0 = fase + 2 * math.pi * torsione * k / max(1, len(pts) - 1)
        an.append([bm.verts.new(tuple(p + r_ * (math.cos(f + f0) * a + math.sin(f + f0) * b))) for f in np.linspace(0, 2 * math.pi, giri, endpoint=False)])
    n = len(an) if anello else len(an) - 1
    for i in range(n):
        i2 = (i + 1) % len(an)
        for j in range(giri): bm.faces.new((an[i][j], an[i][(j + 1) % giri], an[i2][(j + 1) % giri], an[i2][j]))
    if chiudi and not anello: bm.faces.new(an[0][::-1]); bm.faces.new(an[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm
def scatola(x0, x1, y0, y1, z0, z1): return prisma([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1)
def unisci_bm(lista):
    out = bmesh.new()
    for b in lista:
        me = bpy.data.meshes.new("_t"); b.to_mesh(me); b.free(); out.from_mesh(me); bpy.data.meshes.remove(me)
    return out
def trasforma(bm, M, t):
    for v in bm.verts: v.co = tuple(M @ np.array(v.co[:]) + t)
    bm.normal_update(); return bm
def copia_bm(bm):
    me = bpy.data.meshes.new("_c"); bm.to_mesh(me); b2 = bmesh.new(); b2.from_mesh(me); bpy.data.meshes.remove(me); return b2
def verts_bm(bm): return np.array([v.co[:] for v in bm.verts])
def lungo_x(bm):
    """Tornio fatto attorno a z, girato lungo x (z → x)."""
    return trasforma(bm, np.array([[0, 0, 1.0], [0, 1, 0], [-1, 0, 0]]), np.zeros(3))
def ribattino(p, n, r=0.0035, h=0.0018):
    b = tornio([(0.0, r), (h * 0.5, r * 0.85), (h * 0.9, r * 0.4), (h, 0.0)], lati=12)
    n = np.asarray(n, float) / np.linalg.norm(n); z = np.array([0.0, 0, 1]); v = np.cross(z, n); c = float(np.dot(z, n))
    if np.linalg.norm(v) < 1e-9: M = np.eye(3) if c > 0 else rot("x", math.pi)
    else:
        K_ = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); M = np.eye(3) + K_ + K_ @ K_ / (1 + c)
    return trasforma(b, M, np.asarray(p, float) - n * 0.0004)

# ---------------------------------------------------------------- contorni a distanza con segno (positivo dentro)
def smax(a, b, k):
    h = np.clip(0.5 + 0.5 * (a - b) / k, 0, 1); return a * h + b * (1 - h) + k * h * (1 - h)
def sd_cerchio(X, Y, cx, cy, r): return r - np.hypot(X - cx, Y - cy)
def sd_ellisse(X, Y, cx, cy, a, b, k=0.0):
    """Ellisse (k > 0: a uovo, più larga verso +x)."""
    bb = b * (1 + k * np.clip((X - cx) / a, -1, 1)); q = np.hypot((X - cx) / a, (Y - cy) / bb); return (1 - q) * np.minimum(a, bb)
def sd_poligono(poly):
    poly = np.asarray(poly, float)
    def f(X, Y):
        sh = np.shape(X); P = np.c_[np.ravel(X), np.ravel(Y)]; d = np.full(len(P), np.inf); den = np.zeros(len(P), bool)
        for a, b in zip(poly, np.roll(poly, -1, 0)):
            ab = b - a; t = np.clip(((P - a) @ ab) / (ab @ ab + 1e-15), 0, 1); q = a + t[:, None] * ab
            d = np.minimum(d, np.hypot(P[:, 0] - q[:, 0], P[:, 1] - q[:, 1]))
            den ^= ((a[1] > P[:, 1]) != (b[1] > P[:, 1])) & (P[:, 0] < (b[0] - a[0]) * (P[:, 1] - a[1]) / (b[1] - a[1] + 1e-15) + a[0])
        return np.where(den, d, -d).reshape(sh)
    return f

def solido(sdf, box, cella, quote):
    """Solido da un contorno: griglia dentro il contorno, vertici del bordo portati sulla curva esatta, quota di sopra e
    di sotto per ogni punto (quote(X, Y, D) -> sopra, sotto; D = distanza dal bordo), fianchi a chiudere."""
    x0, x1, y0, y1 = box
    xs = np.arange(x0 - 2 * cella, x1 + 2 * cella, cella); ys = np.arange(y0 - 2 * cella, y1 + 2 * cella, cella)
    X, Y = np.meshgrid(xs, ys, indexing="ij"); M = sdf(X, Y) > 0
    Q = M[:-1, :-1] & M[1:, :-1] & M[1:, 1:] & M[:-1, 1:]
    cnt = np.zeros(M.shape, int); cnt[:-1, :-1] += Q; cnt[1:, :-1] += Q; cnt[1:, 1:] += Q; cnt[:-1, 1:] += Q
    usato = cnt > 0; bordo = usato & (cnt < 4)
    PX, PY = X.copy(), Y.copy(); e = cella * 0.2
    for _ in range(6):
        px, py = PX[bordo], PY[bordo]; d = sdf(px, py)
        gx = (sdf(px + e, py) - sdf(px - e, py)) / (2 * e); gy = (sdf(px, py + e) - sdf(px, py - e)) / (2 * e)
        g2 = gx * gx + gy * gy + 1e-12; lun = np.abs(d) / np.sqrt(g2); f = np.minimum(1.0, cella * 0.7 / (lun + 1e-12))
        PX[bordo] = px - f * d * gx / g2; PY[bordo] = py - f * d * gy / g2
    D = np.clip(sdf(PX, PY), 0, None); D[bordo] = 0.0
    TOP, BOT = quote(PX, PY, D); TOP = np.maximum(TOP, BOT + 0.0004)
    bm = bmesh.new(); vt = {}; vb = {}
    for i, j in zip(*np.nonzero(usato)):
        vt[(i, j)] = bm.verts.new((float(PX[i, j]), float(PY[i, j]), float(TOP[i, j])))
        vb[(i, j)] = bm.verts.new((float(PX[i, j]), float(PY[i, j]), float(BOT[i, j])))
    for i, j in zip(*np.nonzero(Q)):
        q4 = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
        bm.faces.new([vt[a] for a in q4]); bm.faces.new([vb[a] for a in q4[::-1]])
    Qp = np.pad(Q, 1)
    for i, j in zip(*np.nonzero(Q)):
        ii, jj = i + 1, j + 1
        for (dq, a, b) in (((0, -1), (i, j), (i + 1, j)), ((1, 0), (i + 1, j), (i + 1, j + 1)), ((0, 1), (i + 1, j + 1), (i, j + 1)), ((-1, 0), (i, j + 1), (i, j))):
            if not Qp[ii + dq[0], jj + dq[1]]:
                try: bm.faces.new((vt[a], vb[a], vb[b], vt[b]))
                except ValueError: pass
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm

def faccette(u, pt):
    """Sezione a faccette del coltello dell'intagliatore: spessore relativo su |y|/mezza larghezza."""
    return np.interp(np.clip(u, 0, 1), [0.0, 0.42, 0.78, 1.0], pt)
def tondo(D, w):
    """Spessore di una verga tonda di mezza larghezza w alla distanza D dal bordo."""
    D = np.minimum(D, w); return 2 * np.sqrt(np.clip(w * w - (w - D) ** 2, 0, None))



# ---------------------------------------------------------------- pietra lavorata: campo di distanza, maglia, erosione, schegge, incisioni
from skimage.measure import marching_cubes
from scipy.ndimage import map_coordinates
def sd_scatola(X, Y, Z, c, h, r):
    """Distanza (negativa dentro) da una scatola di mezze misure h con gli spigoli tondi di raggio r."""
    qx, qy, qz = np.abs(X - c[0]) - (h[0] - r), np.abs(Y - c[1]) - (h[1] - r), np.abs(Z - c[2]) - (h[2] - r)
    fuori = np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qy, 0) ** 2 + np.maximum(qz, 0) ** 2)
    return fuori + np.minimum(np.maximum(qx, np.maximum(qy, qz)), 0) - r
def d_spezzata(U, V, pts):
    """Distanza nel piano da una spezzata (lista di punti 2D)."""
    d = np.full(np.shape(U), np.inf); pts = np.asarray(pts, float)
    for a, b in zip(pts[:-1], pts[1:]):
        ab = b - a; t = np.clip(((U - a[0]) * ab[0] + (V - a[1]) * ab[1]) / (ab @ ab + 1e-15), 0, 1)
        d = np.minimum(d, np.hypot(U - a[0] - t * ab[0], V - a[1] - t * ab[1]))
    return d

class Campo:
    """Griglia di distanze su cui si sommano e si tolgono volumi; la maglia esce coi marching cubes."""
    def __init__(self, lo, hi, passo):
        self.lo = np.asarray(lo, float) - 2 * passo; self.passo = passo
        n = np.ceil((np.asarray(hi, float) + 2 * passo - self.lo) / passo).astype(int) + 1; self.n = n
        self.F = np.full(tuple(n), 1.0, np.float32); self.schegge = []; self.incisioni = []
    def assi(self, sel=None):
        g = [self.lo[k] + np.arange(self.n[k]) * self.passo for k in range(3)]
        return np.meshgrid(*g, indexing="ij")
    def finestra(self, lo, hi):
        i0 = np.clip(np.floor((np.asarray(lo) - self.lo) / self.passo).astype(int), 0, self.n - 1)
        i1 = np.clip(np.ceil((np.asarray(hi) - self.lo) / self.passo).astype(int) + 1, 1, self.n)
        sl = tuple(slice(a, b) for a, b in zip(i0, i1))
        g = [self.lo[k] + np.arange(i0[k], i1[k]) * self.passo for k in range(3)]
        return sl, np.meshgrid(*g, indexing="ij")
    def scatola(self, c, h, r, k=0.0):
        c = np.asarray(c, float); h = np.asarray(h, float)
        sl, (X, Y, Z) = self.finestra(c - h - 3 * self.passo - k, c + h + 3 * self.passo + k)
        d = sd_scatola(X, Y, Z, c, h, r).astype(np.float32)
        self.F[sl] = smin(self.F[sl], d, k) if k > 0 else np.minimum(self.F[sl], d)
    def funzione(self, lo, hi, f, togli=False):
        sl, (X, Y, Z) = self.finestra(lo, hi); d = f(X, Y, Z).astype(np.float32)
        self.F[sl] = np.maximum(self.F[sl], -d) if togli else np.minimum(self.F[sl], d)
    def scheggia(self, e, m, prof, rc, seme):
        """Scheggia da caso reale (spigoli e angoli dei gradini battuti): un piano obliquo che taglia l'angolo dentro una
        sfera, con la superficie concoide appena ondulata."""
        e = np.asarray(e, float); m = np.asarray(m, float); m = m / np.linalg.norm(m)
        def f(X, Y, Z):
            dx, dy, dz = X - e[0], Y - e[1], Z - e[2]; s = dx * m[0] + dy * m[1] + dz * m[2]; r = np.sqrt(dx * dx + dy * dy + dz * dz)
            onda = 0.0009 * np.sin(r / 0.005 + seme)
            return np.maximum(-(s + prof + onda), r - rc)
        self.funzione(e - rc - self.passo * 2, e + rc + self.passo * 2, f, togli=True); self.schegge.append((e, m, prof, rc))
    def incidi(self, o, u, v, n, tratti, larg, prof, ext):
        """Incisione a V sulla faccia di origine o (assi u, v nel piano, n fuori): tratti = spezzate in metri sul piano."""
        o, u, v, n = (np.asarray(a, float) for a in (o, u, v, n))
        cs = [o + u * a + v * b for a in (ext[0], ext[1]) for b in (ext[2], ext[3])]
        lo = np.min(cs, 0) - (prof + 2 * self.passo) * np.abs(n) - 2 * self.passo; hi = np.max(cs, 0) + (prof + 2 * self.passo) * np.abs(n) + 2 * self.passo
        def f(X, Y, Z):
            dx, dy, dz = X - o[0], Y - o[1], Z - o[2]
            U = dx * u[0] + dy * u[1] + dz * u[2]; V = dx * v[0] + dy * v[1] + dz * v[2]; T = -(dx * n[0] + dy * n[1] + dz * n[2])
            d = np.full(X.shape, np.inf)
            for t in tratti: d = np.minimum(d, d_spezzata(U, V, t))
            return np.maximum(d - larg * np.clip(1 - T / prof, 0, 1.2), np.abs(T) - prof - 0.004) * 0.7
        self.funzione(lo, hi, f, togli=True); self.incisioni.append((o, u, v, n, tratti, larg, prof))
    def maglia(self, sm=0.6):
        from scipy.ndimage import gaussian_filter
        F = gaussian_filter(self.F, sm) if sm else self.F
        vv, ff, _, _ = marching_cubes(F, 0.0); vv = vv * self.passo + self.lo
        bm = bmesh.new(); vs = [bm.verts.new(tuple(map(float, p))) for p in vv]
        for a, b, c in ff:
            try: bm.faces.new((vs[a], vs[b], vs[c]))
            except ValueError: pass
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=self.passo * 0.05)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.normal_update(); return bm
    def valore(self, P):
        idx = ((np.asarray(P) - self.lo) / self.passo).T
        return map_coordinates(self.F, idx, order=1, mode="nearest")
def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)

def erodi(bm, amp, seme, rugoso=1.0, subbia=0.0, liscio=None):
    """Superficie della pietra spostata lungo la normale: ondulazione larga della sbozzatura, grana fine; per la pietra
    nuova i colpi della subbia in righe oblique parallele (casi reali di conci e montatoi a vista)."""
    P = verts_bm(bm); N = np.array([v.normal[:] for v in bm.verts])
    d = amp * (0.65 * legno.celle(P * [1, 1, 1], 0.07, seme) + 0.35 * rugoso * legno.celle(np.c_[P[:, 0] + P[:, 2], P[:, 1] - P[:, 2], P[:, 0] * 0], 0.018, seme + 1))
    if subbia > 0:
        a = (P[:, 0] + P[:, 1]) * 0.7 + P[:, 2] * 0.7
        colpi = smooth(0.55, 1.0, np.abs(np.sin(a / 0.009 * math.pi + 2.5 * legno.celle(P, 0.05, seme + 2))))
        d = d - subbia * 0.0009 * colpi
    if liscio is not None: d = d * (1 - liscio(P, N))
    for v, q in zip(bm.verts, P + N * d[:, None]): v.co = tuple(map(float, q))
    bm.normal_update(); return bm

def rosette(P, N, n, raggi, seme, dove):
    """Licheni a rosetta messi uno per uno: orlo lobato, centro più vecchio e scuro. dove(P, N) -> peso dei punti adatti."""
    r_ = np.random.default_rng(seme); w = dove(P, N); idx = np.where(w > 0.5)[0]; m = np.zeros(len(P)); cen = np.zeros(len(P))
    if len(idx) == 0: return m, cen
    semi = r_.choice(idx, max(1, min(n // 3, len(idx))), replace=False); scelti = []
    for q in semi:                                                    # i licheni crescono a gruppi: attorno a ogni seme altri più piccoli
        scelti.append((q, 1.0)); vic = np.where((np.linalg.norm(P[idx] - P[q], axis=1) < raggi[1] * 3))[0]
        for j in r_.choice(vic, min(len(vic), int(r_.integers(1, 4))), replace=False): scelti.append((idx[j], r_.uniform(0.35, 0.7)))
    for q, sc in scelti:
        r0 = r_.uniform(*raggi) * sc; dv = P - P[q]; dist = np.linalg.norm(dv, axis=1)
        vic = dist < r0 * 1.5
        if not vic.any(): continue
        # orlo frastagliato fine e irregolare (licheni crostosi veri: niente lobi regolari, che sembrano fiori)
        # (celle con semi e celle fissi: ogni coppia nuova costruisce una griglia di 6 m, e con un seme per lichene la memoria esplode)
        Pv = P[vic] + r_.uniform(-2, 2, 3) * [1, 1, 0]
        rl = r0 * (0.8 + 0.35 * legno.celle(Pv / (r0 / 0.02), 0.007, 501, ottave=2) + 0.12 * legno.celle(Pv, 0.004, 502, ottave=1))
        mm = smooth(rl, rl * 0.8, dist[vic]) * (0.75 + 0.25 * smooth(-0.3, 0.5, legno.celle(Pv, 0.005, 503, ottave=1)))
        m[vic] = np.maximum(m[vic], mm); cen[vic] = np.maximum(cen[vic], smooth(rl * 0.6, rl * 0.15, dist[vic]))
    return m, cen

# lettere a tratti (font da scalpellino, maiuscole squadrate), in un riquadro 1 × 1,4
LETTERE = {"A": [[(0, 0), (0.5, 1.4), (1, 0)], [(0.22, 0.6), (0.78, 0.6)]], "B": [[(0, 0), (0, 1.4), (0.7, 1.4), (0.9, 1.2), (0.7, 0.72), (0, 0.72)], [(0.7, 0.72), (1, 0.4), (0.75, 0), (0, 0)]],
    "C": [[(1, 1.2), (0.7, 1.4), (0.25, 1.4), (0, 1.0), (0, 0.4), (0.25, 0), (0.7, 0), (1, 0.2)]], "D": [[(0, 0), (0, 1.4), (0.6, 1.4), (1, 1.0), (1, 0.4), (0.6, 0), (0, 0)]],
    "E": [[(1, 1.4), (0, 1.4), (0, 0), (1, 0)], [(0, 0.72), (0.7, 0.72)]], "F": [[(1, 1.4), (0, 1.4), (0, 0)], [(0, 0.72), (0.7, 0.72)]],
    "G": [[(1, 1.2), (0.7, 1.4), (0.25, 1.4), (0, 1.0), (0, 0.4), (0.25, 0), (0.75, 0), (1, 0.3), (1, 0.62), (0.55, 0.62)]], "H": [[(0, 0), (0, 1.4)], [(1, 0), (1, 1.4)], [(0, 0.72), (1, 0.72)]],
    "I": [[(0.5, 0), (0.5, 1.4)]], "L": [[(0, 1.4), (0, 0), (0.9, 0)]], "M": [[(0, 0), (0, 1.4), (0.5, 0.6), (1, 1.4), (1, 0)]], "N": [[(0, 0), (0, 1.4), (1, 0), (1, 1.4)]],
    "P": [[(0, 0), (0, 1.4), (0.75, 1.4), (1, 1.15), (0.75, 0.7), (0, 0.7)]], "R": [[(0, 0), (0, 1.4), (0.75, 1.4), (1, 1.15), (0.75, 0.7), (0, 0.7), (1, 0)]],
    "S": [[(1, 1.2), (0.7, 1.4), (0.25, 1.4), (0, 1.1), (0.25, 0.75), (0.75, 0.65), (1, 0.3), (0.75, 0), (0.25, 0), (0, 0.2)]], "T": [[(0, 1.4), (1, 1.4)], [(0.5, 1.4), (0.5, 0)]],
    "V": [[(0, 1.4), (0.5, 0), (1, 1.4)]]}
def scritta(testo, alto, cx, cy, spazio=0.35):
    """Tratti di una scritta centrata in (cx, cy), lettere alte «alto» metri (sul piano della faccia)."""
    s = alto / 1.4; w = len(testo) * s + (len(testo) - 1) * s * spazio; x0 = cx - w / 2; out = []
    for k, ch in enumerate(testo):
        for t in LETTERE.get(ch, []): out.append([(x0 + k * s * (1 + spazio) + a * s, cy - alto / 2 + b * s) for a, b in t])
    return out

def ciuffi(nome, punti, alta, seme, secca=0.3, contro=("pavimento",)):
    """Erba a ciuffi: fili sottili e affusolati, curvi, piantati nel terreno; più alti dove nessuno calpesta."""
    r_ = np.random.default_rng(seme); V = []; F = []
    for (cx, cy, h) in punti:
        for _ in range(int(r_.integers(7, 15))):
            b = np.array([cx + r_.normal(0, 0.012), cy + r_.normal(0, 0.012), -0.0028]); L = h * r_.uniform(0.5, 1.0) * alta
            a = r_.uniform(0, 2 * math.pi); incl = r_.uniform(0.15, 0.7); dl = np.array([math.cos(a) * incl, math.sin(a) * incl, 1.0]); dl /= np.linalg.norm(dl)
            lato = np.array([-math.sin(a), math.cos(a), 0.0]); w = r_.uniform(0.0025, 0.0045)
            k0 = len(V)
            for i, t in enumerate(np.linspace(0, 1, 5)):
                p = b + dl * L * t + np.array([math.cos(a), math.sin(a), 0]) * (L * 0.35 * t * t) - np.array([0, 0, L * 0.12 * t * t])
                ww = w * (1 - t) ** 0.8 + 0.0003
                V += [p - lato * ww, p + lato * ww]
            for i in range(4): F.append((k0 + 2 * i, k0 + 2 * i + 2, k0 + 2 * i + 3, k0 + 2 * i + 1))
    bm = bmesh.new(); vs = [bm.verts.new(tuple(map(float, p))) for p in V]
    for f in F: bm.faces.new([vs[i] for i in f])
    bm.normal_update()
    def colf(P, N, c):
        c = mescola(c, np.ones(len(P)), TIN["pie_erba_viva"], 0.95)
        c = mixv(c, smooth(-0.3, 0.6, legno.celle(P, 0.09, seme + 3)) * secca * 1.6, TIN["erba_secca"], 0.85)
        c = mixv(c, smooth(-0.5, 0.8, legno.celle(P, 0.03, seme + 4)), TIN["erba"], 0.5)
        return mixv(c, smooth(0.05, 0.0, P[:, 2]), scuro(TIN["erba"], 0.55), 0.6)
    pezzo(nome, bm, 0.002, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["erba"], foglio=0.0004, extra=colf)
    unisci(nome, *contro)


# ---------------------------------------------------------------- sostegni: aste, puntali, pietre, piede, anelli murati, pali e filo
IMPR_P, IMPR_M = [], []                                           # impronte fitte sul pavimento e sul muro (contatti)
def impronta_pav(nome, cx, cy, rx, ry, *parti):
    IMPR_P.append((nome, cx - rx, cx + rx, cy - ry, cy + ry)); unisci(nome, "pavimento")
    for p in parti: unisci(p, nome)
def impronta_muro(nome, cx, cz, rx, rz, *parti):
    IMPR_M.append((nome, cx - rx, cx + rx, cz - rz, cz + rz)); unisci(nome, "muro")


# ---------------------------------------------------------------- misure
H = R.misura("alto") * float(rg.uniform(0.92, 1.06)); H = float(np.clip(H * {2: 0.8, 3: 0.95, 4: 1.12, 5: 1.2}[NG], 0.5, 0.97))
PED = R.misura("pedata") * float(rg.uniform(0.92, 1.08)); PIANO = R.misura("piano") * float(rg.uniform(0.9, 1.1))
LARGO = R.misura("largo") * float(rg.uniform(0.85, 1.1)) * (0.85 if NG <= 2 else 1.0)
LX = PED * (NG - 1) + PIANO; X0 = -LX / 2
Y1 = YW if MURO else LARGO / 2; Y0 = Y1 - LARGO                         # contro il muro: la schiena tocca il muro
XS = [X0 + PED * i for i in range(NG)] + [X0 + LX]; HS = [H * (i + 1) / NG for i in range(NG)]
SEP = 0.003                                                          # giunto fra i blocchi (a secco o con poca malta)
R_SP = {"nuovo": 0.003, "consumato": 0.012, "sbrecciato": 0.006, "abbandonato": 0.01}[STATO]
SEPOLTO = 0.04 if STATO == "abbandonato" else 0.02
PASSO = 0.005
TILT = math.radians(float(rg.uniform(1.5, 3.5))) * (STATO == "abbandonato")
nota_var("gradini", f"{NG} gradini, alto {H:.2f} m, pedata {PED:.2f} m, piano {PIANO:.2f} m, largo {LARGO:.2f} m")

def inclina(P):                                                      # abbandonato: il terreno ha ceduto da un lato
    if not TILT: return P
    a = TILT; y0 = Y1; Q = P.copy(); Q[:, 2] = P[:, 2] * math.cos(a) - (P[:, 1] - y0) * math.sin(a); Q[:, 1] = y0 + (P[:, 1] - y0) * math.cos(a) + P[:, 2] * math.sin(a)
    return Q

def colore_pietra(campo, fresco=0.0):
    """Colore della pietra: toni larghi della cava, grana (puntinata solo nel granito, ma fine), sporco nei recessi
    (si legge dal campo: un punto con altra pietra vicino davanti è in un angolo o in un solco), pedate lucide se consumato,
    schegge fresche più chiare, terra alla base, muschio nei recessi e sulle pedate se abbandonato, licheni a rosetta."""
    sem = int(rg.integers(1, 9999))
    def f(P, N, c):
        Pl = P
        def tri(Q, cella, seme_, ottave=1):
            """Rumore a celle proiettato sui tre piani e pesato con la normale: sulle facce verticali non si stira in righe."""
            w = np.abs(N) ** 4; w = w / (w.sum(1, keepdims=True) + 1e-9)
            return (w[:, 2] * legno.celle(Q, cella, seme_, ottave=ottave) + w[:, 1] * legno.celle(Q[:, [0, 2, 1]], cella, seme_, ottave=ottave)
                    + w[:, 0] * legno.celle(Q[:, [1, 2, 0]], cella, seme_, ottave=ottave))
        t = tri(Pl, 0.18, sem); c = mescola(c, np.ones(len(P)), PIE[0], 0.95)
        for k in range(1, len(PIE)): c = mixv(c, smooth(-0.6 + 0.3 * k, 0.4 + 0.3 * k, t), PIE[k], 0.6)
        c = mixv(c, smooth(-0.4, 0.9, tri(Pl, 0.04, sem + 1)), scuro(PIE[0], 0.84), 0.4)
        c = mixv(c, smooth(-0.2, 0.9, tri(Pl, 0.01, sem + 10, ottave=2)), scuro(PIE[0], 0.9), 0.3)                # grana fine della pietra
        if campo is not None and getattr(campo, "fori", None) is not None:                                                 # alveoli della pietra esposta, scuri dentro
            c = mixv(c, campo.fori(P), scuro(PIE[0], 0.5), 0.6)
        if MATERIA == "granito":
            g = tri(Pl, 0.004, sem + 2, ottave=1)
            c = mixv(c, smooth(0.6, 0.85, g), np.array([0.14, 0.14, 0.14]), 0.4); c = mixv(c, smooth(-0.6, -0.85, g), np.array([0.64, 0.62, 0.59]), 0.2)   # sale e pepe fine, poco contrasto a 1-2 m
        elif MATERIA == "arenaria":                                     # letti di sedimentazione: righe orizzontali sfumate
            c = mixv(c, smooth(-0.2, 0.9, np.sin(P[:, 2] / 0.018 * math.pi + 2 * tri(Pl, 0.2, sem + 3))), scuro(PIE[0], 0.85), 0.25)
        if campo is not None and getattr(campo, "toni", None) is not None and len(campo.toni):   # pietrame: ogni pietra il suo tono (pietre raccolte, non di una cava)
            from scipy.spatial import cKDTree
            j = cKDTree(campo.toni[:, :2]).query(np.c_[P[:, 0], P[:, 2]])[1]; tono = campo.toni[j, 2]; cols = campo.toni_col
            pick = ((tono + 1) / 2 * (len(cols) - 0.001)).astype(int)
            c = mixv(c, np.ones(len(P)) * 0.75, np.array([cols[k] for k in pick]), 1.0)
        dentro = 0.0
        if campo is not None:
            q = campo.valore(P + N * 0.012); dentro = smooth(0.009, 0.0, q)    # recessi, giunti, solchi
            c = mixv(c, dentro, scuro(PIE[0], 0.45) * 0.8 + TIN["fango"] * 0.2, 0.7)
            if getattr(campo, "incisioni", None):                    # solchi incisi: terra e licheni scuri dentro, così il segno si legge da lontano
                q2 = campo.valore(P + N * 0.004); c = mixv(c, smooth(0.0035, 0.0, q2), scuro(PIE[0], 0.4) * 0.7 + TIN["fango"] * 0.3, 0.75)
        top = smooth(0.75, 0.95, N[:, 2])
        if STATO == "consumato":
            via = top * smooth(LARGO * 0.45, LARGO * 0.05, np.abs(P[:, 1] - (Y0 + Y1) / 2))
            c = mixv(c, via, np.minimum(PIE[0] * 1.12, 1), 0.45)
        for (e, m, prof, rc) in (campo.schegge if campo is not None else []):
            s = np.linalg.norm(P - e, axis=1); pl = (P - e) @ m + prof
            c = mixv(c, smooth(rc, rc * 0.8, s) * smooth(0.004, 0.0, np.abs(pl)), np.minimum(PIE[0] * 1.07, 1), 0.45)
        c = mixv(c, smooth(0.14, 0.0, P[:, 2]) * (0.4 + 0.6 * SPORCO), TIN["pie_terra"], 0.55)               # terra e schizzi alla base
        if STATO in ("abbandonato", "sbrecciato"):                    # muschio solo dove l'acqua resta: giunti, recessi, piede; non sulle pedate battute
            k_ = 1.0 if STATO == "abbandonato" else 0.4
            # caso reale (scalini abbandonati in foto): il muschio parte dagli angoli interni fra pedata e alzata, dal piede e dai
            # giunti, e sulle pedate fa cuscinetti sparsi con l'orlo sfrangiato, non macchie a bordo netto
            dove = np.clip(np.clip(dentro, 0, 1) * 1.0 + smooth(0.16, 0.0, P[:, 2]) * 0.7 + top * 0.3 * (STATO == "abbandonato"), 0, 1)
            fr = tri(Pl, 0.06, sem + 5) + 0.45 * tri(Pl, 0.012, sem + 11) + 0.25 * tri(Pl, 0.004, sem + 12)
            mu = smooth(0.45, 0.85, dove + 0.3 * fr) * k_
            cusc = smooth(-0.4, 0.6, tri(Pl, 0.006, sem + 9, ottave=2))                     # cuscinetti di muschio: grana fine chiaro-scuro
            c = mixv(c, np.clip(mu, 0, 1), TIN["muschio"] * (0.75 + 0.5 * cusc[:, None]), 0.9)
        if LICH > 0.02:
            n = int(6 + 40 * LICH); _sopra = 0.2 if STATO == "abbandonato" else 2.0
            fuori = lambda P_, N_: ((N_[:, 2] > _sopra) | ((N_[:, 2] < 0.6) & ((N_[:, 1] < -0.5) | (N_[:, 0] < -0.5)))).astype(float) * (P_[:, 2] > 0.06)
            m1, c1 = rosette(P, N, n, (0.006, 0.02), sem + 6, fuori); m2, c2 = rosette(P, N, n // 2, (0.005, 0.016), sem + 7, fuori)
            m3, _ = rosette(P, N, n // 4, (0.005, 0.012), sem + 8, fuori)
            c = mixv(c, m1, TIN["lichene_grigio"] * 0.6 + PIE[0] * 0.4, 0.5); c = mixv(c, c1 * m1, scuro(TIN["lichene_grigio"], 0.7), 0.5)
            c = mixv(c, m2, TIN["lichene_giallo"] if MATERIA != "granito" else TIN["lichene_verde"], 0.85); c = mixv(c, c2 * m2, TIN["pie_lichene_arancio"] * 0.7 + PIE[0] * 0.3, 0.35)
            c = mixv(c, m3, TIN["pie_lichene_nero"] * 0.6 + PIE[0] * 0.4, 0.55)
        return c
    return f

def alveoli(bm, campo, seme):
    """Pietra esposta (calcare, arenaria): piccoli alveoli tondi dove la pietra più tenera se n'è andata, messi uno per uno."""
    if STATO == "nuovo" or MATERIA == "granito": campo.fori = None; return
    P = verts_bm(bm); N = np.array([v.normal[:] for v in bm.verts]); r_ = np.random.default_rng(seme)
    n = int(len(P) / 900 * {"consumato": 0.6, "sbrecciato": 1.0, "abbandonato": 1.6}[STATO]); cen = P[r_.choice(len(P), max(1, n), replace=False)]
    rad = r_.uniform(0.002, 0.007, len(cen)); from scipy.spatial import cKDTree
    t = cKDTree(cen); d, j = t.query(P); w = smooth(rad[j], rad[j] * 0.4, d)
    for v, q in zip(bm.verts, P - N * (w * rad[j] * 0.8)[:, None]): v.co = tuple(map(float, q))
    bm.normal_update()
    campo.fori = lambda Q, t=t, rad=rad: smooth(rad[t.query(Q)[1]], rad[t.query(Q)[1]] * 0.4, t.query(Q)[0])

def faccette(C, lo, hi, r_):
    """Pietra spaccata a martello (caso reale: muri a secco e pietrame di cava): 2-4 piani obliqui tagliano gli spigoli
    della faccia a vista, così la pietra ha facce piane e spigoli vivi invece di un cuscino arrotondato."""
    lo = np.asarray(lo, float); hi = np.asarray(hi, float); c = (lo + hi) / 2
    for _ in range(int(r_.integers(2, 5))):
        lato = int(r_.integers(0, 4)); dx, dz = [(-1, 0), (1, 0), (0, -1), (0, 1)][lato]
        dx += r_.uniform(-0.35, 0.35) * (dz != 0); dz += r_.uniform(-0.35, 0.35) * (dx != 0)
        n = np.array([dx, -r_.uniform(0.5, 1.3), dz]); n /= np.linalg.norm(n)
        e = np.array([lo[0] if dx < -0.5 else hi[0] if dx > 0.5 else c[0] + r_.uniform(-0.3, 0.3) * (hi[0] - lo[0]),
                      lo[1], lo[2] if dz < -0.5 else hi[2] if dz > 0.5 else c[2] + r_.uniform(-0.3, 0.3) * (hi[2] - lo[2])])
        p = e - n * r_.uniform(min(0.006, 0.2 * (hi[2] - lo[2])), min(0.03, 0.3 * (hi[2] - lo[2])))
        C.funzione(lo - 0.002, hi + [0.002, 0, 0.002], lambda X, Y, Z, n=n, p=p: -((X - p[0]) * n[0] + (Y - p[1]) * n[1] + (Z - p[2]) * n[2]), togli=True)

def pietra_da_campo(nome, campo, amp, seme, subbia=0.0, dopo=None, unito=()):
    bm = campo.maglia(); erodi(bm, amp, seme, subbia=subbia); alveoli(bm, campo, seme + 5)
    if dopo: dopo(bm)
    P = inclina(verts_bm(bm))
    for v, q in zip(bm.verts, P): v.co = tuple(map(float, q))
    bm.normal_update()
    pezzo(nome, bm, PASSO, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=PIE[0], foglio=0.00001, extra=colore_pietra(campo))
    if unito: unisci(nome, *unito)
    return bm

def incava_pedate(bm):
    """Consumato: le pedate si incavano nel mezzo, dove si appoggia il piede (caso reale delle scale di pietra)."""
    if STATO != "consumato": return
    for v in bm.verts:
        if v.normal.z > 0.7:
            for i in range(NG):
                if XS[i] < v.co.x < XS[i + 1] and abs(v.co.z - HS[i]) < 0.03:
                    xc = (XS[i] + XS[i + 1]) / 2; yc = (Y0 + Y1) / 2 - LARGO * 0.08
                    v.co.z -= 0.012 * math.exp(-((v.co.x - xc) / (PED * 0.35)) ** 2 - ((v.co.y - yc) / (LARGO * 0.28)) ** 2)
    bm.normal_update()

def schegge_su(campo, box, n, seme):
    """Schegge sugli spigoli vivi di una scatola (x0, x1, y0, y1, z0, z1): agli angoli e lungo gli spigoli in vista."""
    r_ = np.random.default_rng(seme); x0, x1, y0, y1, z0, z1 = box
    for _ in range(n):
        sx = r_.choice([x0, x1]); sz = z1; sy = y0                      # spigoli in vista: davanti in alto e di testa
        k = r_.integers(0, 3)
        if k == 0: e = np.array([r_.uniform(x0 + 0.03, x1 - 0.03), y0, z1])
        elif k == 1: e = np.array([sx, y0, r_.uniform(z0 + 0.03, z1)])
        else: e = np.array([sx, r_.uniform(y0 + 0.03, min(y1, y0 + 0.4)), z1])
        m = np.array([0.0 if k == 0 else np.sign(sx - (x0 + x1) / 2), -1.0 if k != 2 else 0.0, 1.0 if k != 1 else 0.0]) + r_.normal(0, 0.25, 3)
        campo.scheggia(e, m, float(r_.uniform(0.008, 0.02)), float(r_.uniform(0.03, 0.07)), float(r_.uniform(0, 6)))

def schegge_gradini(campo, n, seme):
    """Schegge del monolito a gradini solo sugli spigoli veri: orlo di ogni pedata, testa di ogni alzata, spigoli
    verticali alle due estremità. (Un punto preso sulla scatola del primo gradino cadeva in mezzo alle facce alte
    e scavava una buca tonda: nessuna pietra vera si rompe così.)"""
    r_ = np.random.default_rng(seme); x0, x1 = XS[0], XS[-1]
    for _ in range(n):
        k = int(r_.integers(0, 4)); i = int(r_.integers(0, NG))
        xa, xb = XS[i], (XS[i + 1] if i + 1 < NG else x1)
        if k == 0: e = np.array([r_.uniform(xa + 0.03, max(xa + 0.04, xb - 0.03)), Y0, HS[i]]); m = np.array([0, -1.0, 1.0])
        elif k == 1: e = np.array([xa, r_.uniform(Y0 + 0.03, Y0 + min(0.4, LARGO - 0.03)), HS[i]]); m = np.array([-1.0, 0, 1.0])
        elif k == 2: e = np.array([x0, Y0, r_.uniform(0.03, HS[0])]); m = np.array([-1.0, -1.0, 0])
        else: e = np.array([x1, Y0, r_.uniform(0.03, HS[-1])]); m = np.array([1.0, -1.0, 0])
        campo.scheggia(e, m + r_.normal(0, 0.25, 3), float(r_.uniform(0.008, 0.02)), float(r_.uniform(0.03, 0.07)), float(r_.uniform(0, 6)))

def crepa(campo, box, seme):
    r_ = np.random.default_rng(seme); x0, x1, y0, y1, z0, z1 = box
    xa = r_.uniform(x0 + 0.05, x1 - 0.05); pts = [(xa, z1 + 0.01)]; x, z = xa, z1
    while z > z0 + 0.02:
        z -= r_.uniform(0.02, 0.05); x += r_.normal(0, 0.015); pts.append((x, z))
    campo.incidi((0, y0, 0), (1, 0, 0), (0, 0, 1), (0, -1, 0), [pts], 0.0018, 0.02, (x0, x1, z0, z1 + 0.02))

# ---------------------------------------------------------------- i gradini secondo il tipo
PARTI = []
def campo_per(box, extra=0.0):
    x0, x1, y0, y1, z0, z1 = box; return Campo((x0 - 0.02 - extra, y0 - 0.02 - extra, z0 - 0.02), (x1 + 0.02 + extra, y1 + 0.02 + extra, z1 + 0.03 + extra), PASSO)
sch = {"nuovo": 0, "consumato": 1, "sbrecciato": 5, "abbandonato": 2}[STATO]
SUB = 1.0 if STATO == "nuovo" else (0.35 if STATO == "sbrecciato" else 0.0)
AMP = {"nuovo": 0.0018, "consumato": 0.0022, "sbrecciato": 0.0028, "abbandonato": 0.0035}[STATO]

if TIPO == "monolito_a_gradini":
    box = (X0, X0 + LX, Y0, Y1, -SEPOLTO, H); C = campo_per(box)
    for i in range(NG):
        C.scatola(((XS[i] + XS[-1]) / 2, (Y0 + Y1) / 2, (HS[i] - SEPOLTO) / 2), ((XS[-1] - XS[i]) / 2, LARGO / 2, (HS[i] + SEPOLTO) / 2), R_SP, k=0.006)
    if sch: schegge_gradini(C, sch, int(rg.integers(1, 999)))
    if STATO == "sbrecciato": crepa(C, (X0, X0 + PED, Y0, Y1, 0, HS[0]), int(rg.integers(1, 999)))
    pietra_da_campo("montatoio", C, AMP, int(rg.integers(1, 999)), SUB, incava_pedate); PARTI.append(("montatoio", box))
    nota_var("tipo", f"un solo blocco di {MATERIA} con {NG} gradini scavati")
elif TIPO == "blocchi_squadrati":
    k = 0; sposta = int(rg.integers(0, NG)) if STATO == "sbrecciato" else -1
    for i in range(NG):                                              # un corso per gradino; i corsi lunghi in due blocchi
        z0 = (HS[i - 1] if i else -SEPOLTO); z1 = HS[i]; xa = XS[i]; xb = XS[-1]
        tagli = [xa, xb] if (xb - xa) < 0.75 else [xa, xa + (xb - xa) * float(rg.uniform(0.4, 0.6)), xb]
        for a, b in zip(tagli[:-1], tagli[1:]):
            k += 1; nome = f"blocco_{k}"; dy = float(rg.uniform(0.005, 0.02)) if i == sposta else 0.0; dx = -dy * 0.6
            box = (a + SEP / 2 + dx, b - SEP / 2 + dx, Y0 - dy, Y1 - dy - (0.0 if MURO else 0.0), z0 + (SEP / 2 if i else 0), z1 - SEP / 2)
            C = campo_per(box); C.scatola(((box[0] + box[1]) / 2, (box[2] + box[3]) / 2, (box[4] + box[5]) / 2), ((box[1] - box[0]) / 2, (box[3] - box[2]) / 2, (box[5] - box[4]) / 2),
                                         R_SP * float(rg.uniform(0.7, 1.2)))
            if sch: schegge_su(C, box, max(1, sch // 2), int(rg.integers(1, 999)))
            if STATO == "sbrecciato" and k == 1: crepa(C, box, int(rg.integers(1, 999)))
            pietra_da_campo(nome, C, AMP, int(rg.integers(1, 999)), SUB, incava_pedate); PARTI.append((nome, box))
    for a in range(len(PARTI)):                                       # chi tocca chi
        for b in range(a):
            A, B = PARTI[a][1], PARTI[b][1]
            if A[0] <= B[1] + 0.01 and B[0] <= A[1] + 0.01 and A[4] <= B[5] + 0.01 and B[4] <= A[5] + 0.01: unisci(PARTI[a][0], PARTI[b][0])
    nota_var("tipo", f"{k} blocchi squadrati di {MATERIA} in {NG} corsi" + (", una pedata spostata" if sposta >= 0 else ""))
elif TIPO == "muratura_e_lastre":
    TL = float(rg.uniform(0.06, 0.09)); SB = 0.025                    # lastre: spessore e sporgenza sul davanti
    box = (X0, X0 + LX, Y0 + SB, Y1, -SEPOLTO, H - TL); C = campo_per(box, 0.05); r_ = np.random.default_rng(int(rg.integers(1, 999))); TONI = []
    for i in range(NG):                                              # pietrame a corsi grossolani sotto ogni lastra
        zt = HS[i] - TL; z = -SEPOLTO
        while z < zt - 0.03:                                          # pietrame a corsi spezzati: pezzi di misure diverse, facce storte
            hz = min(float(r_.uniform(0.07, 0.16)), zt - z); x = XS[i] + 0.005
            while x < XS[-1] - 0.02:
                lx = float(r_.uniform(0.09, 0.34)); y_f = Y0 + SB + float(r_.uniform(-0.01, 0.016)); h_ = hz * float(r_.uniform(0.7, 1.0)); dz = float(r_.uniform(0, hz - h_))
                cz = z + dz + h_ / 2
                C.scatola((x + lx / 2, (y_f + Y1) / 2, cz), (lx / 2 - 0.007, (Y1 - y_f) / 2, h_ / 2 - 0.007), float(r_.uniform(0.005, 0.011)), k=0.002)
                faccette(C, (x + 0.007, y_f, z + dz + 0.007), (x + lx - 0.007, Y1, z + dz + h_ - 0.007), r_)
                if h_ < hz * 0.82 and r_.random() < 0.6:                 # zeppa: scaglia piatta a riempire
                    C.scatola((x + lx * 0.5, (y_f + 0.01 + Y1) / 2, z + (dz * 0.5 if dz > 0.03 else hz - (hz - h_ - dz) * 0.5)), (lx * 0.3, (Y1 - y_f - 0.01) / 2, 0.012), 0.008, k=0.003)
                TONI.append((x + lx / 2, cz, float(r_.uniform(-1, 1)))); x += lx
            z += hz
    malta = Campo((X0 - 0.03, Y0, -SEPOLTO - 0.02), (X0 + LX + 0.03, Y1 + 0.02, H), PASSO)
    for i in range(NG): malta.scatola(((XS[i] + XS[-1]) / 2, (Y0 + SB + 0.018 + Y1) / 2, (HS[i] - TL - SEPOLTO) / 2), ((XS[-1] - XS[i]) / 2 - 0.006, (Y1 - Y0 - SB - 0.018) / 2, (HS[i] - TL + SEPOLTO) / 2 - 0.002), 0.01)
    C.toni = np.array(TONI); PIE_P = [lin(t) for t in _matd("pietra-calcare-arenaria")["tinte"]] + [lin(t) for t in _matd("pietra-granito")["tinte"]][:2]
    C.toni_col = PIE_P
    pietra_da_campo("pietrame", C, AMP * 0.7, int(rg.integers(1, 999)), 0.0); PARTI.append(("pietrame", box))
    bm = malta.maglia(); erodi(bm, 0.003, 77)
    P = inclina(verts_bm(bm))
    for v, q in zip(bm.verts, P): v.co = tuple(map(float, q))
    pezzo("malta", bm, PASSO, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["intonaco_scuro"], foglio=0.00001,
          extra=lambda P, N, c: mixv(mescola(c, np.ones(len(P)), TIN["intonaco_scuro"] * 0.85 + TIN["pie_terra"] * 0.15, 0.95), smooth(-0.3, 0.8, legno.celle(P, 0.05, 78)), TIN["pie_terra"], 0.35))
    unisci("malta", "pietrame")
    for i in range(NG):
        nome = f"lastra_{i + 1}"; xa = XS[i] - SB * 0.6; xb = XS[i + 1] + (0.0 if i == NG - 1 else 0.0)
        box = (xa, XS[-1] + (SB * 0.5 if i == NG - 1 else 0.0) if i == NG - 1 else xb + 0.02, Y0, Y1 - 0.004, HS[i] - TL - 0.006, HS[i])
        Cl = campo_per(box); Cl.scatola(((box[0] + box[1]) / 2, (box[2] + box[3]) / 2, (box[4] + box[5]) / 2), ((box[1] - box[0]) / 2, (box[3] - box[2]) / 2, (box[5] - box[4]) / 2), R_SP * 0.8 + 0.004)
        if sch: schegge_su(Cl, box, max(1, sch // 2), int(rg.integers(1, 999)))
        pietra_da_campo(nome, Cl, AMP * 0.8, int(rg.integers(1, 999)), SUB * 0.6, incava_pedate, unito=("pietrame",)); PARTI.append((nome, box))
    nota_var("tipo", f"corpo di pietrame con malta e {NG} lastre di {MATERIA} per pedate (caso reale: «ragstone with large stone flag steps»)")
else:                                                                # due ceppi: alto e basso
    def cresta(a, Z, fase):
        """Corteccia di quercia/castagno (foto di ceppi veri): solchi profondi, storti e interrotti; le placche fra un
        solco e l'altro hanno larghezze diverse e si spezzano in altezza."""
        w = a * 17 + 2.4 * np.sin(Z * 10 + fase[3]) + 1.4 * np.sin(a * 4 + fase[1]) + 0.8 * np.sin(Z * 37 + a * 9 + fase[2])
        solco = np.abs(np.sin(w)) ** 0.35
        rotta = smooth(-0.85, -0.55, np.sin(Z * 29 + a * 5 + 3 * np.sin(a * 2 + fase[0])))           # spacchi orizzontali delle placche
        return solco * (0.35 + 0.65 * rotta)
    RAGGIO = {}
    def ceppo(nome, cx, cy, r0, h, seme):
        r_ = np.random.default_rng(seme); C = Campo((cx - r0 * 1.4, cy - r0 * 1.4, -SEPOLTO - 0.05), (cx + r0 * 1.4, cy + r0 * 1.4, h + 0.03), PASSO)
        fase = r_.uniform(0, 6, 4)
        def f(X, Y, Z):
            a = np.arctan2(Y - cy, X - cx); rr = r0 * (1 + 0.06 * np.sin(3 * a + fase[0]) + 0.04 * np.sin(5 * a + fase[1]) + 0.12 * smooth(0.15, -0.05, Z) * (1 + np.sin(4 * a + fase[2])) / 2)
            rr = rr + 0.0055 * cresta(a, Z, fase)                                     # placche della corteccia
            d = np.hypot(X - cx, Y - cy) - rr; top = Z - (h - 0.012 * np.sin(a + fase[0]) - 0.008)
            return np.maximum(d, np.maximum(top, -(Z + SEPOLTO + 0.04)))
        C.funzione(C.lo, C.lo + C.n * C.passo, f)
        RAGGIO[nome] = lambda a_, z_: float(np.hypot(cx, cy) * 0 + (f(np.array([cx + 1.0 * math.cos(a_)]), np.array([cy + 1.0 * math.sin(a_)]), np.array([z_]))[0] * -1 + 1.0))   # raggio vero a quell'angolo e quota
        bm = C.maglia(); erodi(bm, 0.0015, seme)
        def colc(P, N, c):
            rr = np.hypot(P[:, 0] - cx, P[:, 1] - cy); a = np.arctan2(P[:, 1] - cy, P[:, 0] - cx)
            testa = smooth(0.6, 0.85, N[:, 2])
            cort = mescola(c, np.ones(len(P)), TIN["pie_corteccia"], 0.95); cort = mixv(cort, smooth(0.55, 0.05, cresta(a, P[:, 2], fase)), scuro(TIN["pie_corteccia"], 0.5), 0.7)
            anelli = 0.5 + 0.5 * np.sin(rr / 0.006 * math.pi + 0.6 * np.sin(a * 3 + seme))
            legn = mixv(np.tile(TIN["pie_legno_testa"] if STATO == "nuovo" else TIN["pie_legno_grigio"], (len(P), 1)), anelli, scuro(TIN["pie_legno_grigio"], 0.8), 0.35)
            cre = smooth(0.06, 0.0, np.abs(np.sin(a * 2.5 + seme) )) * smooth(r0 * 0.15, r0 * 0.5, rr)        # spacchi radiali
            legn = mixv(legn, cre, np.array([0.06, 0.05, 0.04]), 0.85)
            c = cort * (1 - testa[:, None]) + legn * testa[:, None]
            c = mixv(c, smooth(0.12, 0.0, P[:, 2]), TIN["pie_terra"], 0.5)
            if STATO == "abbandonato": c = mixv(c, smooth(-0.2, 0.7, legno.celle(P[:, [0, 2, 1]] + P[:, [1, 0, 2]] * [1, 0, 0], 0.06, seme)) * (0.5 + 0.5 * smooth(0.3, 0.0, P[:, 2])), TIN["muschio"], 0.8)
            return c
        pezzo(nome, bm, PASSO, 2, smusso=0.0, spigoli=0.0, materia="legno", colore=TIN["pie_corteccia"], foglio=0.00001, extra=colc)
    rA = float(rg.uniform(0.22, 0.3)); rB = float(rg.uniform(0.18, 0.24)); hA = H * 0.85; hB = hA * 0.5
    cxA = X0 + LX - rA; cxB = cxA - rA - rB + 0.01; cy = (Y0 + Y1) / 2 if not MURO else Y1 - rA - 0.01
    ceppo("ceppo_alto", cxA, cy, rA, hA, int(rg.integers(1, 999))); ceppo("ceppo_basso", cxB, cy - 0.04, rB, hB, int(rg.integers(1, 999)))
    unisci("ceppo_basso", "ceppo_alto"); PARTI += [("ceppo_alto", (cxA - rA, cxA + rA, cy - rA, cy + rA, 0, hA)), ("ceppo_basso", (cxB - rB, cxB + rB, cy - 0.04 - rB, cy - 0.04 + rB, 0, hB))]
    nota_var("tipo", f"due ceppi di quercia, alto {hA:.2f} m e scalino {hB:.2f} m")
    H = hA

# ---------------------------------------------------------------- anello per legare il cavallo
if ANELLO == "anello_per_legare":
    if MURO and TIPO != "ceppo_a_scalino":
        pa = np.array([X0 + LX + float(rg.uniform(0.15, 0.35)), YW, H + float(rg.uniform(0.3, 0.5))])
    else:
        if TIPO == "ceppo_a_scalino":                                    # sul davanti del ceppo alto, dove la corteccia è davvero (il ceppo è tondo)
            pa = np.array([cxA, cy - RAGGIO["ceppo_alto"](-math.pi / 2, hA - 0.1) + 0.002, hA - 0.1]); PARTE_ANELLO = "ceppo_alto"
        else:
            top = PARTI[-1][1]; pa = np.array([top[1] - 0.12, top[2], top[5] - 0.09])
    rr_ = 0.045; filo = 0.007; fr = np.array([0, -1.0, 0])
    ring = np.array([pa + np.array([0, -0.03, 0]) + rr_ * np.array([math.sin(t) * 0.35, -math.sin(t) * 0.94 * 0 - 0.0, -math.cos(t)]) * [1, 1, 1] for t in np.linspace(0, 2 * math.pi, 48, endpoint=False)])
    ring = np.array([pa + np.array([0, -0.022 - rr_ * 0.25 * (1 - math.cos(t)), -rr_ * (1 - math.cos(t)) + 0.0]) + np.array([rr_ * math.sin(t), 0, 0]) for t in np.linspace(0, 2 * math.pi, 48, endpoint=False)])
    pezzo("anello", tubo(ring, filo, 8, anello=True), 0.002, 2, smusso=0.0, spigoli=0.0, materia="metallo", colore=FER.get("base", np.array([0.2, 0.2, 0.2])), foglio=0.00001,
          extra=lambda P, N, c: mixv(c, smooth(0.2, 1.0, legno.celle(P, 0.01, 41)) * (STATO != "nuovo"), FER.get("ruggine", TIN["fango"]), 0.7))
    occhio = tubo(fitto(np.array([pa + np.array([0, 0.01, 0]), pa + np.array([0, -0.028, 0])]), 0.003), 0.009, 12)
    pezzo("occhiolo", occhio, 0.002, 2, smusso=0.0, spigoli=0.0, materia="metallo", colore=FER.get("base", np.array([0.2, 0.2, 0.2])), foglio=0.00001)
    _pp = fitto(np.array([pa + np.array([0, 0.003, 0]), pa + np.array([0, -0.006, 0])]), 0.0015)     # colletto di piombo colato: largo sulla pietra, stretto attorno al gambo
    piombo = tubo(_pp, np.linspace(0.022, 0.0098, len(_pp)) ** 1.0, 28)
    pezzo("piombatura", piombo, 0.002, 2, smusso=0.0, spigoli=0.0, materia="metallo", colore=TIN["pie_piombo"], foglio=0.00001)
    unisci("anello", "occhiolo"); unisci("occhiolo", "piombatura")
    if MURO and TIPO != "ceppo_a_scalino": impronta_muro("impronta_piombatura", pa[0], pa[2], 0.03, 0.03, "piombatura")
    else: unisci("piombatura", PARTE_ANELLO if TIPO == "ceppo_a_scalino" else PARTI[-1][0])
    nota_var("anello", "anello di ferro nell'occhiolo, impiombato " + ("nel muro" if MURO and TIPO != "ceppo_a_scalino" else "nella pietra"))

# ---------------------------------------------------------------- appoggi: impronte sotto e dietro
for nome, b in PARTI:
    if b[4] <= 0.01:
        impronta_pav(f"impronta_{nome}", (b[0] + b[1]) / 2, (b[2] + b[3]) / 2, (b[1] - b[0]) / 2 + 0.03, (b[3] - b[2]) / 2 + 0.03, nome)
    if MURO and b[3] >= YW - 0.006 and TIPO != "ceppo_a_scalino":
        impronta_muro(f"impronta_m_{nome}", (b[0] + b[1]) / 2, (max(b[4], 0) + b[5]) / 2, max(0.02, (b[1] - b[0]) / 2 - 0.03), max(0.02, (b[5] - max(b[4], 0)) / 2 - 0.03), nome)   # dentro la faccia di dietro: non si vede
EXT = [X0 - 0.7, X0 + LX + 0.7, Y0 - 0.7, YW if MURO else Y1 + 0.5]
# erba: alta e fitta dove non si passa (ai lati e dietro), rada davanti ai gradini
r_ = np.random.default_rng(int(rg.integers(1, 999))); pt = []
dens = {"nuovo": 25, "consumato": 45, "sbrecciato": 55, "abbandonato": 120}[STATO]; alta = {"nuovo": 0.07, "consumato": 0.1, "sbrecciato": 0.12, "abbandonato": 0.22}[STATO]
for _ in range(dens):
    lato = r_.integers(0, 3)
    if lato == 0: x, y = r_.uniform(X0 - 0.3, X0 + LX + 0.3), Y0 - r_.uniform(0.0, 0.25)
    elif lato == 1: x, y = X0 + LX + r_.uniform(0.0, 0.25), r_.uniform(Y0 - 0.2, Y1 - 0.02)
    else: x, y = X0 - r_.uniform(0.0, 0.35), r_.uniform(Y0 - 0.2, Y1 - 0.02)
    if lato == 2 and STATO != "abbandonato" and r_.random() < 0.6: continue    # davanti al primo gradino si passa
    pt.append((x, y, alta * r_.uniform(0.6, 1.2)))
pa_ = np.array([(x, y) for x, y, _ in pt]); impronta_pav("impronta_erba", float(pa_[:, 0].mean()), float(pa_[:, 1].mean()), float(np.ptp(pa_[:, 0])) / 2 + 0.06, float(np.ptp(pa_[:, 1])) / 2 + 0.06)
ciuffi("erba", pt, 1.0, int(r_.integers(1, 999)), secca=0.25 + 0.4 * (STATO == "abbandonato"), contro=("impronta_erba",))
nota_var("stato", {"nuovo": "spigoli vivi e colpi di subbia in righe oblique", "consumato": "pedate incavate e lucide nel mezzo, spigoli arrotondati",
                   "sbrecciato": "schegge agli spigoli, una crepa" + (", una pedata spostata" if TIPO == "blocchi_squadrati" else ""),
                   "abbandonato": "muschio e licheni fitti, erba alta, inclinato di qualche grado"}[STATO])
nota_var("posizione", "addossato al muro, parallelo a esso (caso reale)" if MURO else "isolato, si sale di fianco")


# ---------------------------------------------------------------- pavimento (terra battuta con l'erba) e muro (se c'è)
def colore_pav(P, N, c):
    c = mescola(c, np.ones(len(P)), TER_B[0], 0.9); c = mescola(c, smooth(-0.6, 0.9, legno.celle(P, 0.4, 99)), TER_B[2], 0.3)
    c = mescola(c, smooth(-0.4, 0.9, legno.celle(P, 0.3, 98)), TIN["pie_erba_viva"] * 0.8 + TER_B[0] * 0.2, 0.25)
    return mescola(c, smooth(0.25, 0.9, rumore(P * [1, 1, 0], 5, 6, 100)) * smooth(-0.2, 0.7, legno.celle(P, 0.14, 97)), TIN["paglia"], 0.2)   # velo d'erba secca, non puntini
def griglia_pts(P):
    bm = bmesh.new(); ni, nj = P.shape[:2]
    Vv = [[bm.verts.new(tuple(map(float, P[i, j]))) for j in range(nj)] for i in range(ni)]
    for i in range(ni - 1):
        for j in range(nj - 1): bm.faces.new((Vv[i][j], Vv[i + 1][j], Vv[i + 1][j + 1], Vv[i][j + 1]))
    bm.normal_update(); return bm
def su(bm):
    if next(iter(bm.faces)).normal[2] < 0:
        for f in bm.faces: f.normal_flip()
    return bm
x0, x1, y0, y1 = EXT[0], EXT[1], EXT[2], (YW if MURO else EXT[3])
passo_g = 0.04
xs_g = np.unique(np.r_[np.arange(x0, x1, passo_g), x1]); ys_g = np.unique(np.r_[np.arange(y0, y1, passo_g), y1])
X_, Y_ = np.meshgrid(xs_g, ys_g, indexing="ij"); bm = su(griglia_pts(np.stack([X_, Y_, np.full_like(X_, -0.012)], -1)))
pezzo("pavimento", bm, 0.004, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TER_B[0], foglio=0.012, extra=colore_pav)
for nome, a0, a1, b0, b1 in IMPR_P:
    xs_ = np.arange(a0, a1 + 1e-6, 0.0034); ys_ = np.arange(b0, b1 + 1e-6, 0.0034); X2, Y2 = np.meshgrid(xs_, ys_, indexing="ij")
    pezzo(nome, su(griglia_pts(np.stack([X2, Y2, np.full_like(X2, -0.0011)], -1))), 0.004, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TER_B[0], foglio=0.0006, extra=colore_pav)
if MURO:
    ALTO_M = max(2.0, H + 0.9)
    zs_g = np.unique(np.r_[np.arange(0.0, ALTO_M, passo_g), ALTO_M, [z for r in IMPR_M for z in np.arange(r[3], r[4] + 1e-6, 0.0068)]])
    X_, Z_ = np.meshgrid(xs_g, zs_g, indexing="ij")
    bm = griglia_pts(np.stack([X_, np.full_like(X_, YW + 0.012), Z_], -1))
    if next(iter(bm.faces)).normal[1] > 0:
        for f in bm.faces: f.normal_flip()
    def colm(P, N, c):
        c = mescola(c, np.ones(len(P)), TIN["intonaco"], 0.95); c = mescola(c, smooth(-0.5, 1.0, legno.celle(np.c_[P[:, 0], P[:, 2], P[:, 0] * 0], 0.7, 104, ottave=3)) * 0.6, TIN["intonaco_scuro"], 0.35)   # toni larghi e sfumati dell'intonaco
        c = mescola(c, smooth(0.3, 0.0, P[:, 2]) * 0.6, TIN["fango"], 0.6)                     # schizzi di fango al piede
        dil = smooth(0.35, 0.0, P[:, 2]) + 0.6 * smooth(0.55, 0.95, rumore(P, 1.2, 6, 106)) * smooth(0.2, 1.0, rumore(P * [1, 1, 0.25], 6, 6, 107))
        return mescola(c, np.clip(dil, 0, 1), TIN["intonaco_scuro"] * 0.85, 0.25)            # colature d'acqua morbide, non chiazze
    pezzo("muro", bm, 0.004, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["intonaco"], foglio=0.012, extra=colm)
    unisci("muro", "pavimento")
    for nome, a0, a1, z0, z1 in IMPR_M:
        xs_ = np.arange(a0, a1 + 1e-6, 0.0034); zs_ = np.arange(z0, z1 + 1e-6, 0.0034); X2, Z2 = np.meshgrid(xs_, zs_, indexing="ij")
        bm = griglia_pts(np.stack([X2, np.full_like(X2, YW + 0.0011), Z2], -1))
        if next(iter(bm.faces)).normal[1] > 0:
            for f in bm.faces: f.normal_flip()
        pezzo(nome, bm, 0.004, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["intonaco"], foglio=0.0006, extra=colm)

