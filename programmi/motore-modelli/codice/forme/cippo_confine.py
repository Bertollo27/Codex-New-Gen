# Forma del CIPPO DI CONFINE (termine): pietra ritta piantata nel terreno fra due campi, due parrocchie o due signorie,
# col segno inciso. Casi reali: Lincolnshire HER MLI60397 (stele ~0,48 × 0,86 × 0,18 m con croce di Malta incisa,
# spezzata appena sopra terra e trovata a faccia in su), Historic England 1009233 (fusto ~0,8 m, cima arrotondata dal
# tempo, base quasi sepolta); canonico dei catasti: pilastrino squadrato con la linea di confine incisa sulla testa e i
# «testimoni», sassi piantati alla base. Forme: stele piatta, pilastrino squadrato, sasso grezzo; teste tonda, a punta,
# piana, a capanna; segno: croce, lettere, stemma, linea sulla testa, nessuno; stato: dritto, inclinato, spezzato (il
# moncone resta piantato, il pezzo alto giace accanto a faccia in su), affondato. La pietra nasce da un campo di
# distanza (marching cubes) con la stessa catena della pietra da montare: erosione, schegge, alveoli, licheni a rosetta.
# Coordinate: Z in alto, la faccia col segno verso −Y.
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

FORMA = R.scheda("forma") or "stele_piatta"; TESTA = R.scheda("testa") or "tonda"; TESTIM = R.scheda("testimoni") or "nessuno"
SEGNO = R.scheda("segno") or "croce"; STATO_C = R.scheda("stato") or "dritto"; LUOGO = R.scheda("luogo") or "campo"
MATERIA = R.scheda("materia") or "calcare"
LUS = R.lusso if R.lusso is not None else 0.3
_var = R.registro.get("variabili", {})
def non_si_applica(g, perche):
    if g in _var: _var[g]["stato"] = f"non si applica: {perche}"
def nota_var(g, testo):
    if g in _var: _var[g]["nota"] = testo
RR = R.caso("cippo_confine"); rg = np.random.default_rng(int(RR.integers(1, 10 ** 9)))
LICH = R.segno("licheni") or 0.0; SPORCO = R.segno("sporco") or 0.0
# la pietra di confine è vecchia per natura: il tempo si legge nello stato (affondata e inclinata = dimenticata)
STATO = {"dritto": "consumato" if LICH < 0.45 else "sbrecciato", "inclinato": "abbandonato" if LICH > 0.4 else "sbrecciato",
         "spezzato": "sbrecciato", "affondato": "abbandonato"}[STATO_C]
LICH = {"consumato": max(LICH, 0.3), "sbrecciato": max(LICH, 0.4), "abbandonato": max(LICH, 0.75)}[STATO]
if FORMA == "sasso_grezzo":
    if TESTA != "tonda": non_si_applica("testa", "sasso grezzo: la cima è quella del sasso")
    if SEGNO in ("lettere", "stemma", "linea_sulla_testa"): SEGNO = "croce"
if SEGNO == "linea_sulla_testa" and TESTA != "piana":
    nota_var("testa", f"chiesta {TESTA}, fatta piana: la linea di confine si incide su una testa piana (caso dei catasti)"); TESTA = "piana"
MURO = False; YW = 0.0
PIETRA = {"calcare": "pietra-calcare-chiaro", "arenaria": "pietra-arenaria-bruna", "granito": "pietra-granito"}[MATERIA]
PIE = [lin(t) for t in _matd(PIETRA)["tinte"]]

# ---------------------------------------------------------------- misure
HF = float(np.clip(R.misura("alto_fuori") * rg.uniform(0.9, 1.1), 0.35, 0.95))
W = float(np.clip(R.misura("largo") * rg.uniform(0.9, 1.1), 0.16, 0.5)); S = float(np.clip(R.misura("spesso") * rg.uniform(0.9, 1.1), 0.12, 0.3))
if FORMA == "pilastrino_squadrato": W = float(np.clip(min(W, 0.3), 0.18, 0.3)); S = W * float(rg.uniform(0.92, 1.0))
if FORMA == "stele_piatta": W = max(W, S * 1.8)
if FORMA == "sasso_grezzo": W = float(np.clip(W, 0.2, 0.42)); S = W * float(rg.uniform(0.6, 0.85))
HF0 = HF
if STATO_C == "affondato": HF *= float(rg.uniform(0.45, 0.65))
SEPOLTO = 0.12 if STATO_C != "affondato" else 0.2                    # la parte piantata (si vede solo dove la terra è smossa)
PASSO = 0.004 if max(W, S) < 0.3 else 0.005
TILT = 0.0; LARGO = 1e-4; Y0 = -S / 2; Y1 = S / 2
nota_var("forma", {"stele_piatta": f"stele piatta {W:.2f} × {S:.2f} m, alta {HF:.2f} m fuori terra",
                   "pilastrino_squadrato": f"pilastrino {W:.2f} × {S:.2f} m, alto {HF:.2f} m fuori terra",
                   "sasso_grezzo": f"sasso lungo appena sbozzato, {W:.2f} m, alto {HF:.2f} m fuori terra"}[FORMA])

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


# ---------------------------------------------------------------- il cippo: corpo locale, poi montato (inclinato, spezzato) nel campo di distanza
SUB = 0.0
AMP = {"consumato": 0.0035, "sbrecciato": 0.0042, "abbandonato": 0.005}[STATO]       # pietra all'aperto da secoli: più mangiata della pietra da montare
_rp = np.random.default_rng(int(rg.integers(1, 9999)))
PIANI_SASSO = []                                                     # sasso di campo: facce di spacco piane e spigoli smussati dal tempo (non un ciottolo liscio)
for _ in range(7):
    n_ = _rp.normal(0, 1, 3); n_[2] *= 0.6; n_ /= np.linalg.norm(n_)
    if n_[1] < -0.8: continue                                        # il davanti è già la faccia sbozzata del segno
    PIANI_SASSO.append((n_, float(_rp.uniform(0.72, 0.9))))
R_SP = {"consumato": 0.012, "sbrecciato": 0.006, "abbandonato": 0.01}[STATO]
hx, hy = W / 2, S / 2
ZB = -SEPOLTO                                                        # piede della pietra (sottoterra)
HT = HF0 if STATO_C == "affondato" else HF                           # la pietra è lunga quanto era: affondata vuol dire calata nel terreno
CALA = HF0 - HF if STATO_C == "affondato" else 0.0
fz = rg.uniform(0, 6, 6)

def smax(a, b, k): return -smin(-a, -b, k)

def corpo(X, Y, Z):
    """Distanza dalla pietra nel suo sistema: faccia del segno verso −Y, piede a ZB, cima a HT."""
    if FORMA == "sasso_grezzo":                                       # sasso lungo, appena sbozzato sul davanti dove sta il segno
        rz = (HT - ZB) / 2 + 0.01; zc = (HT + ZB) / 2; u = np.clip((Z - ZB) / (HT - ZB), 0, 1)
        sc = 0.82 + 0.3 * np.sin(np.pi * np.clip(u * 0.9 + 0.05, 0, 1)) ** 0.6 + 0.06 * np.sin(Z * 7 + fz[0])
        rx, ry = hx * sc, hy * sc
        k = np.sqrt((X / rx) ** 2 + (Y / ry) ** 2 + ((Z - zc) / rz) ** 2)
        d = (k - 1) * np.minimum(np.minimum(rx, ry), rz) * 0.9
        d = d + 0.010 * np.sin(X * 19 + fz[1]) * np.sin(Y * 15 + fz[2]) * np.sin(Z * 11 + fz[3]) + 0.008 * np.sin(np.arctan2(Y, X) * 3 + Z * 5 + fz[4])
        for n_, k_ in PIANI_SASSO:
            off = k_ * (abs(n_[0]) * rx + abs(n_[1]) * ry + abs(n_[2]) * rz) / (abs(n_[0]) + abs(n_[1]) + abs(n_[2]) + 1e-9)
            d = smax(d, X * n_[0] + Y * n_[1] + (Z - zc) * n_[2] - off, 0.015)
        return smax(d, -(Y + hy * 0.72), 0.01)                       # faccia sbozzata piana per il segno
    d = sd_scatola(X, Y, Z, (0.0, 0.0, (HT + ZB) / 2), (hx, hy, (HT - ZB) / 2), R_SP)
    if TESTA == "tonda":
        if FORMA == "stele_piatta":
            zc = HT - hx; dc = np.where(Z > zc, np.hypot(X, Z - zc) - hx, np.abs(X) - hx); d = smax(d, dc, R_SP)
        else:
            hd = hx * 0.4; Rr = (2 * hx * hx + hd * hd) / (2 * hd); d = smax(d, np.sqrt(X * X + Y * Y + (Z - (HT - Rr)) ** 2) - Rr, R_SP)
    elif TESTA in ("a_punta", "a_capanna"):
        hp = hx * (0.5 if TESTA == "a_capanna" else 0.6); nn = math.hypot(hp, hx)
        d = smax(d, (np.abs(X) * hp + (Z - HT) * hx) / nn, R_SP * 0.6)
        if TESTA == "a_punta": nn2 = math.hypot(hp, hy); d = smax(d, (np.abs(Y) * hp + (Z - HT) * hy) / nn2, R_SP * 0.6)
    return d

# montaggio: rotazione attorno al piede (inclinato, affondato) e calata nel terreno
if STATO_C in ("inclinato", "affondato"):
    ang = math.radians(float(rg.uniform(8, 16) if STATO_C == "inclinato" else rg.uniform(2.5, 6))); az = float(rg.uniform(0, 2 * math.pi))
    ax = np.array([math.cos(az), math.sin(az), 0.0])
else: ang = 0.0; ax = np.array([1.0, 0, 0])
def rot_m(ax, a):
    ax = ax / np.linalg.norm(ax); K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
    return np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K
RM = rot_m(ax, ang); TM = np.array([0.0, 0.0, -CALA])
def monta(f, Rm, t):
    Ri = Rm.T
    def g(X, Y, Z):
        x, y, z = X - t[0], Y - t[1], Z - t[2]
        return f(Ri[0, 0] * x + Ri[0, 1] * y + Ri[0, 2] * z, Ri[1, 0] * x + Ri[1, 1] * y + Ri[1, 2] * z, Ri[2, 0] * x + Ri[2, 1] * y + Ri[2, 2] * z)
    return g
def pt(p, Rm=None, t=None): Rm = RM if Rm is None else Rm; t = TM if t is None else t; return Rm @ np.asarray(p, float) + t
def campo_attorno(Rm, t, lo, hi):
    cs = np.array([[a, b, c] for a in (lo[0], hi[0]) for b in (lo[1], hi[1]) for c in (lo[2], hi[2])]) @ Rm.T + t
    return Campo(cs.min(0) - 0.03, cs.max(0) + 0.03, PASSO)

# ---------------------------------------------------------------- il segno inciso (sulla faccia −Y, o sulla testa)
ZS = float(np.clip(HT * 0.6, 0.12, HT - 0.12)) if FORMA != "sasso_grezzo" else float(np.clip(HT * 0.55, 0.1, HT - 0.1))
def tratti_segno():
    """Tratti (U, V) in metri sulla faccia, centrati nel segno; larghezza e profondità del solco."""
    r_ = np.random.default_rng(int(rg.integers(1, 9999))); dim = min(W, HT) * 0.3
    if SEGNO == "croce":
        if FORMA != "sasso_grezzo" and r_.random() < 0.6:            # croce di Malta (caso reale MLI60397): quattro bracci a coda di rondine
            Rc = dim; a = Rc * 0.42; n = Rc * 0.22; out = []
            for k in range(4):
                c_, s_ = math.cos(k * math.pi / 2), math.sin(k * math.pi / 2)
                arm = [(0, 0), (-a, Rc), (0, Rc - n), (a, Rc), (0, 0)]
                out.append([(x * c_ - y * s_, x * s_ + y * c_) for x, y in arm])
            return out, 0.006, 0.01, "croce di Malta incisa (caso reale: Lincolnshire HER MLI60397)"
        Rc = dim * 0.95
        return [[(-Rc, 0), (Rc, 0)], [(0, -Rc * 1.25), (0, Rc)]], 0.008, 0.009, "croce greca incisa a solchi larghi"
    if SEGNO == "lettere":
        k = list(LETTERE); t = "".join(r_.choice(k, int(r_.integers(2, 4))))
        alto = float(np.clip(W * 0.32 / (len(t) * 0.75), 0.06, 0.11))
        return scritta(t, alto, 0.0, 0.0), 0.0045, 0.006, f"iniziali dei confinanti «{t}» incise"
    if SEGNO == "stemma":
        a = min(W * 0.32, 0.09); b = a * 1.15
        scudo = [(-a, b), (a, b), (a, 0.0)] + [(a * math.cos(t), -b * 1.05 * math.sin(t)) for t in np.linspace(0.15, math.pi - 0.15, 9)] + [(-a, 0.0), (-a, b)]
        div = r_.choice(["palo", "fascia", "banda", "capriolo"])
        dd = {"palo": [[(0, b), (0, -b * 1.05)]], "fascia": [[(-a, b * 0.25), (a, b * 0.25)], [(-a, -b * 0.25), (a, -b * 0.25)]],
              "banda": [[(-a, b), (a * 0.9, -b * 0.6)]], "capriolo": [[(-a, -b * 0.2), (0, b * 0.6), (a, -b * 0.2)]]}[div]
        return [scudo] + dd, 0.0045, 0.006, f"scudetto inciso del signore, partizione a {div}"
    return [], 0, 0, ""

def incidi_segno(C, Rm, t, zs):
    tr, larg, prof, nota = tratti_segno()
    if SEGNO == "linea_sulla_testa":
        r_ = np.random.default_rng(int(rg.integers(1, 9999))); tr = [[(-hx * 0.95, 0), (hx * 0.95, 0)]]
        if r_.random() < 0.3: tr.append([(0, -hy * 0.95), (0, hy * 0.95)]); nota = "croce di solchi sulla testa: qui s'incontrano tre confini"
        else: nota = "solco sulla testa: dà la direzione del confine (canonico dei catasti)"
        C.incidi(pt((0, 0, HT), Rm, t), Rm @ [1, 0, 0], Rm @ [0, 1, 0], Rm @ [0, 0, 1], tr, 0.005, 0.008, (-hx, hx, -hy, hy))
        return nota
    if not tr: return "pietra muta, senza segno"
    yf = -hy * (0.72 if FORMA == "sasso_grezzo" else 1.0)
    uv = np.array([p for s in tr for p in s]); ext = (uv[:, 0].min() - 0.02, uv[:, 0].max() + 0.02, uv[:, 1].min() - 0.02, uv[:, 1].max() + 0.02)
    C.incidi(pt((0, yf, zs), Rm, t), Rm @ [1, 0, 0], Rm @ [0, 0, 1], Rm @ [0, -1, 0], tr, larg, prof, ext)
    return nota + (" (in parte sotto terra: la pietra è affondata)" if zs - CALA < 0.09 and STATO_C == "affondato" else "")

def schegge_testa(C, Rm, t, n, zmax):
    r_ = np.random.default_rng(int(rg.integers(1, 9999)))
    for _ in range(n):
        sx = r_.choice([-1, 1]); k = int(r_.integers(0, 3)); z_ = zmax - (0.02 if TESTA != "piana" else 0.0)
        if k == 0: e, m = (r_.uniform(-hx * 0.7, hx * 0.7), -hy, z_ - r_.uniform(0, 0.1)), (0, -1.0, 0.6)
        elif k == 1: e, m = (sx * hx, -hy, r_.uniform(0.05, zmax - 0.05)), (sx, -1.0, 0.0)
        else: e, m = (sx * hx, r_.uniform(-hy, hy), z_ - r_.uniform(0, 0.08)), (sx, 0.0, 0.5)
        C.scheggia(pt(e, Rm, t), Rm @ (np.array(m) + r_.normal(0, 0.25, 3)), float(r_.uniform(0.006, 0.016)), float(r_.uniform(0.025, 0.06)), float(r_.uniform(0, 6)))

PARTI = []
if STATO_C == "spezzato":
    # caso reale MLI60397: spezzata appena sopra terra; il moncone resta piantato, il pezzo alto giace accanto a faccia in su
    zb = float(rg.uniform(0.07, 0.17)); fb = rg.uniform(0, 6, 3)
    rott = lambda X, Y: zb + 0.022 * np.sin(X * 23 + fb[0]) * np.cos(Y * 19 + fb[1]) + 0.03 * np.sin(X * 7 + Y * 5 + fb[2]) + 0.012 * (X / max(hx, 0.05))
    C = campo_attorno(RM, TM, (-hx - 0.02, -hy - 0.02, ZB - 0.01), (hx + 0.02, hy + 0.02, zb + 0.08))
    C.funzione(C.lo, C.lo + C.n * C.passo, lambda X, Y, Z: smax(corpo(X, Y, Z), Z - rott(X, Y), 0.003))
    pietra_da_campo("moncone", C, AMP, int(rg.integers(1, 999)), SUB); PARTI.append(("moncone", (-hx, hx, -hy, hy, ZB, zb)))
    impronta_pav("impronta_moncone", 0.0, 0.0, hx + 0.03, hy + 0.03, "moncone")
    # il pezzo alto: ruotato a faccia in su (−Y diventa +Z) e girato a caso, posato accanto
    phi = float(rg.uniform(-0.6, 0.6)); Rf = rot_m(np.array([0, 0, 1.0]), phi) @ rot_m(np.array([1.0, 0, 0]), -math.pi / 2)
    xoff = hx + 0.16 + (HT - zb) * 0.0; tf = np.array([xoff + hx, -0.1 - zb, hy - 0.002])
    # dopo la rotazione il vecchio retro (+Y) sta sotto a z = −hy: alzo di hy così il dorso sfiora il terreno
    Cf = campo_attorno(Rf, tf, (-hx - 0.02, -hy - 0.02, zb - 0.06), (hx + 0.02, hy + 0.02, HT + 0.02))
    Cf.funzione(Cf.lo, Cf.lo + Cf.n * Cf.passo, monta(lambda X, Y, Z: smax(corpo(X, Y, Z), rott(X, Y) + 0.004 - Z, 0.003), Rf, tf))
    nota_s = incidi_segno(Cf, Rf, tf, max(ZS, zb + 0.12))
    schegge_testa(Cf, Rf, tf, 2, HT)
    pietra_da_campo("pezzo_alto", Cf, AMP, int(rg.integers(1, 999)), SUB)
    cs = np.array([[a, b, c] for a in (-hx, hx) for b in (-hy, hy) for c in (zb, HT)]) @ Rf.T + tf
    lo_, hi_ = cs.min(0), cs.max(0); PARTI.append(("pezzo_alto", (lo_[0], hi_[0], lo_[1], hi_[1], 0.0, hi_[2])))
    impronta_pav("impronta_pezzo_alto", float((lo_[0] + hi_[0]) / 2), float((lo_[1] + hi_[1]) / 2), float((hi_[0] - lo_[0]) / 2) * 0.8, float((hi_[1] - lo_[1]) / 2) * 0.8, "pezzo_alto")
    nota_var("stato", f"spezzato a {zb:.2f} m da terra: il moncone resta piantato, il pezzo alto giace accanto col segno verso il cielo (caso reale MLI60397)")
else:
    C = campo_attorno(RM, TM, (-hx - 0.03, -hy - 0.03, ZB - 0.01), (hx + 0.03, hy + 0.03, HT + 0.02))
    C.funzione(C.lo, C.lo + C.n * C.passo, monta(corpo, RM, TM))
    nota_s = incidi_segno(C, RM, TM, ZS)
    if STATO in ("sbrecciato", "abbandonato"): schegge_testa(C, RM, TM, {"sbrecciato": 3, "abbandonato": 2}[STATO], HT)
    pietra_da_campo("cippo", C, AMP, int(rg.integers(1, 999)), SUB); PARTI.append(("cippo", (-hx, hx, -hy, hy, ZB, HF)))
    cb = pt((0, 0, 0)); impronta_pav("impronta_cippo", float(cb[0]), float(cb[1]), hx + 0.05 + HF * math.sin(ang) * 0.3, hy + 0.05 + HF * math.sin(ang) * 0.3, "cippo")
    nota_var("stato", {"dritto": "dritto, ben piantato", "inclinato": f"inclinato di {math.degrees(ang):.0f}°: il terreno ha ceduto o l'aratro l'ha urtato",
                       "affondato": f"affondato: fuori terra solo {HF:.2f} m di {HF0:.2f}, inclinato di {math.degrees(ang):.0f}°"}[STATO_C])
nota_var("segno", nota_s)
if FORMA != "sasso_grezzo": nota_var("testa", {"tonda": "cima arrotondata", "a_punta": "cima a piramide bassa", "piana": "cima piana", "a_capanna": "cima a due spioventi"}[TESTA])
nota_var("materia", {"calcare": "calcare chiaro locale", "arenaria": "arenaria bruna a letti", "granito": "granito grigio a grana fine"}[MATERIA])

# ---------------------------------------------------------------- testimoni: sassi piantati alla base
if TESTIM == "sassi_alla_base":
    r_ = np.random.default_rng(int(rg.integers(1, 9999))); nt = int(r_.integers(2, 4)); a0 = r_.uniform(0, 2 * math.pi)
    for k in range(nt):
        a = a0 + k * 2 * math.pi / nt + r_.uniform(-0.4, 0.4); dist = max(hx, hy) + r_.uniform(0.07, 0.16)
        cx, cy = dist * math.cos(a), dist * math.sin(a); rr = float(r_.uniform(0.04, 0.07)); hz = rr * r_.uniform(0.45, 0.7); f3 = r_.uniform(0, 6, 3)
        pn = [(lambda v: v / np.linalg.norm(v))(r_.normal(0, 1, 3) * [1, 1, 0.4] + [0, 0, 0.3]) for _ in range(4)]   # scaglie spaccate: facce piane
        Ct = Campo((cx - rr - 0.02, cy - rr - 0.02, -hz - 0.02), (cx + rr + 0.02, cy + rr + 0.02, hz * 0.7 + 0.02), PASSO)
        Ct.funzione(Ct.lo, Ct.lo + Ct.n * Ct.passo, lambda X, Y, Z, cx=cx, cy=cy, rr=rr, hz=hz, f3=f3:
                    np.maximum.reduce([(np.sqrt(((X - cx) / rr) ** 2 + ((Y - cy) / (rr * 0.8)) ** 2 + ((Z + hz * 0.45) / hz) ** 2) - 1) * rr * 0.8 + 0.004 * np.sin(X * 60 + f3[0]) * np.sin(Y * 50 + f3[1]) * np.sin(Z * 40 + f3[2])]
                                      + [(X - cx) * n_[0] + (Y - cy) * n_[1] + (Z + hz * 0.45) * n_[2] - rr * 0.62 for n_ in pn]))
        nm = f"testimone_{k + 1}"; pietra_da_campo(nm, Ct, AMP * 0.6, int(r_.integers(1, 999)), 0.0); PARTI.append((nm, (cx - rr, cx + rr, cy - rr, cy + rr, -hz, hz)))
        impronta_pav(f"impronta_{nm}", cx, cy, rr + 0.02, rr + 0.02, nm)
    nota_var("testimoni", f"{nt} sassi piantati alla base, i «testimoni» del termine")

# ---------------------------------------------------------------- terreno: campo arato o bordo di strada, erba alta attorno al termine (l'aratro gli gira attorno)
xs_all = [b[0] for _, b in PARTI] + [b[1] for _, b in PARTI]
EXT = [min(-0.9, min(xs_all) - 0.4), max(0.9, max(xs_all) + 0.4), -0.9, 0.9]
STRADA_Y = -0.32                                                      # bordo di strada: la carreggiata passa davanti, dalla parte del segno
r_ = np.random.default_rng(int(rg.integers(1, 999)))
def colore_pav(P, N, c):
    c = mescola(c, np.ones(len(P)), TER_B[0], 0.9); c = mescola(c, smooth(-0.6, 0.9, legno.celle(P, 0.4, 99)), TER_B[2], 0.3)
    if LUOGO == "bordo_strada":
        via = smooth(STRADA_Y + 0.06, STRADA_Y - 0.06, P[:, 1])
        sol = smooth(0.06, 0.0, np.abs(P[:, 1] - (STRADA_Y - 0.28))) + smooth(0.06, 0.0, np.abs(P[:, 1] - (STRADA_Y - 0.28 - 1.2)))   # solchi delle ruote
        c = mescola(c, via, TIN["pie_ghiaia"] * 0.6 + TER_B[1] * 0.4, 0.7); c = mescola(c, via * sol, scuro(TER_B[0], 0.7), 0.5)
        c = mescola(c, via * smooth(0.3, 0.9, legno.celle(P, 0.012, 96)), TIN["pie_ghiaia"], 0.35)
        erb = 1 - via
    else:
        sol = smooth(0.4, 1.0, np.abs(np.sin((P[:, 0] * 0.3 + P[:, 1]) / 0.28 * math.pi)))          # solchi dell'aratura che girano al largo
        c = mescola(c, sol * smooth(0.45, 0.7, np.hypot(P[:, 0], P[:, 1])), scuro(TER_B[0], 0.78), 0.45); erb = smooth(0.6, 0.35, np.hypot(P[:, 0], P[:, 1]))
    c = mescola(c, erb * smooth(-0.4, 0.9, legno.celle(P, 0.3, 98)), TIN["pie_erba_viva"] * 0.8 + TER_B[0] * 0.2, 0.3)
    if STATO_C in ("inclinato", "affondato"): c = mescola(c, smooth(0.32, 0.12, np.hypot(P[:, 0], P[:, 1])), scuro(TER_B[0], 0.7), 0.4)   # terra smossa al piede
    return mescola(c, smooth(0.25, 0.9, rumore(P * [1, 1, 0], 5, 6, 100)) * smooth(-0.2, 0.7, legno.celle(P, 0.14, 97)), TIN["paglia"], 0.2)
pt_ = []
dens = {"consumato": 70, "sbrecciato": 80, "abbandonato": 140}[STATO]; alta = min({"consumato": 0.12, "sbrecciato": 0.14, "abbandonato": 0.24}[STATO], HF * 0.4)   # l'erba non nasconde il termine: chi ara gli taglia attorno
for _ in range(dens):
    a = r_.uniform(0, 2 * math.pi); d = max(hx, hy) + abs(r_.normal(0.0, 0.22)) + 0.02; x, y = d * math.cos(a), d * math.sin(a)
    if LUOGO == "bordo_strada" and y < STRADA_Y: continue
    if any(b[0] - 0.01 < x < b[1] + 0.01 and b[2] - 0.01 < y < b[3] + 0.01 for _, b in PARTI): continue
    pt_.append((x, y, alta * r_.uniform(0.6, 1.25) * (1.3 if d < 0.4 else 0.8)))
pa_ = np.array([(x, y) for x, y, _ in pt_]); impronta_pav("impronta_erba", float(pa_[:, 0].mean()), float(pa_[:, 1].mean()), float(np.ptp(pa_[:, 0])) / 2 + 0.06, float(np.ptp(pa_[:, 1])) / 2 + 0.06)
ciuffi("erba", pt_, 1.0, int(r_.integers(1, 999)), secca=0.3 + 0.35 * (STATO == "abbandonato"), contro=("impronta_erba",))
nota_var("luogo", "bordo di strada: la carreggiata con la ghiaia e i solchi delle ruote passa davanti al segno" if LUOGO == "bordo_strada" else "fra due campi: i solchi dell'aratura girano al largo e attorno al termine resta l'erba alta")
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
passo_g = 0.04
xs_g = np.unique(np.r_[np.arange(EXT[0], EXT[1], passo_g), EXT[1]]); ys_g = np.unique(np.r_[np.arange(EXT[2], EXT[3], passo_g), EXT[3]])
X_, Y_ = np.meshgrid(xs_g, ys_g, indexing="ij"); bm = su(griglia_pts(np.stack([X_, Y_, np.full_like(X_, -0.012)], -1)))
pezzo("pavimento", bm, 0.004, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TER_B[0], foglio=0.012, extra=colore_pav)
for nome, a0, a1, b0, b1 in IMPR_P:
    xs_ = np.arange(a0, a1 + 1e-6, 0.0034); ys_ = np.arange(b0, b1 + 1e-6, 0.0034); X2, Y2 = np.meshgrid(xs_, ys_, indexing="ij")
    pezzo(nome, su(griglia_pts(np.stack([X2, Y2, np.full_like(X2, -0.0011)], -1))), 0.004, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TER_B[0], foglio=0.0006, extra=colore_pav)

