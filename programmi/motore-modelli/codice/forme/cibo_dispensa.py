# Forma della macrocategoria CIBO IN DISPENSA: una mensola a muro su due beccatelli (o una pertica posata su due ganci
# murati) e quello che ci sta sopra o appeso: pani (pagnotta tonda incisa, filone, corona, pane nero schiacciato),
# formaggi (forma grande, caciotte, formaggio nella fascera), salumi (prosciutto, salsicce a collana, salami legati,
# lardo), frutta (mele, pere) e trecce di cipolle o d'aglio; interi, tagliati (con la fetta accanto) o stagionati
# (fiore di muffa, crosta più scura). Ogni cibo è girato o costruito fitto (un vertice ogni 2-3 mm) e posato a contatto.
# Coordinate: Z in alto, il muro a y = YW, il davanti verso −Y.
import bpy, bmesh, math, json, os
import numpy as np
from legno import *
import legno
from regole import CARTELLA_REGOLE
exec(open(os.path.join(os.path.dirname(__file__), "attrezzi_geo.py"), encoding="utf-8").read())

def _matd(nome): return json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", nome + ".json"), encoding="utf-8"))
def _mat(nome): return {k: lin(v) for k, v in _matd(nome)["colori"].items()}
TIN = _mat("tinte-contenuti_e_segni"); FER = _mat("metallo-ferro_battuto")
TER_B = [lin(t) for t in _matd("terra-battuta-bruna")["tinte"]]

TIPO = R.scheda("tipo") or "dispensa_mista"; PANE = R.scheda("pane") or "pagnotta_tonda"; FORM = R.scheda("formaggio") or "forma_grande"
SAL = R.scheda("salume") or "salsicce_a_collana"; FRU = R.scheda("frutta") or "mele"; STATO = R.scheda("stato") or "intero"; POS = R.scheda("posizione") or "sulla_mensola"
LUS = R.lusso if R.lusso is not None else 0.25
_var = R.registro.get("variabili", {})
def non_si_applica(g, perche):
    if g in _var: _var[g]["stato"] = f"non si applica: {perche}"
def nota_var(g, testo):
    if g in _var: _var[g]["nota"] = testo                      # lo stato resta «costruito»: la nota dice come
RR = R.caso("cibo"); rg = np.random.default_rng(int(RR.integers(1, 10 ** 9)))
MUFFA = R.segno("muffa") or 0.0; UNTO = R.segno("unto") or 0.0
if STATO == "stagionato": MUFFA = max(MUFFA, 0.5)

USA = {"pani": {"pane"}, "formaggi": {"formaggio"}, "salumi_appesi": {"salume"}, "frutta": {"frutta"}, "trecce_di_cipolle": set(),
       "dispensa_mista": {"pane", "formaggio", "salume", "frutta"}}[TIPO]
for g in ("pane", "formaggio", "salume", "frutta"):
    if g not in USA: non_si_applica(g, f"il tipo «{TIPO.replace('_', ' ')}» non mette in scena {g}")
if TIPO in ("salumi_appesi", "trecce_di_cipolle") and POS != "appeso_alla_pertica":
    non_si_applica("posizione", "salumi e trecce stanno appesi alla pertica"); POS = "appeso_alla_pertica"
if TIPO == "frutta" and POS in ("sul_tagliere", "appeso_alla_pertica"): non_si_applica("posizione", "la frutta sta nella ciotola o sulla mensola"); POS = "nella_ciotola"
if TIPO == "pani" and POS in ("appeso_alla_pertica", "nella_ciotola"): non_si_applica("posizione", "il pane si posa sulla mensola"); POS = "sulla_mensola"
if TIPO == "formaggi" and POS in ("appeso_alla_pertica", "nella_ciotola"): non_si_applica("posizione", "il formaggio si posa sul tagliere o sulla mensola"); POS = "sul_tagliere"
if TIPO == "dispensa_mista" and POS == "appeso_alla_pertica": nota_var("posizione", "i salumi sono appesi alla pertica, il resto è sulla mensola")
MENSOLA = TIPO not in ("salumi_appesi", "trecce_di_cipolle"); PERTICA = POS == "appeso_alla_pertica" or "salume" in USA or TIPO == "trecce_di_cipolle"
TRECCE = TIPO == "trecce_di_cipolle" or (TIPO == "dispensa_mista" and LUS < 0.5 and rg.random() < 0.5)
QUANTI = 1 + int(round(LUS * 2.5 + rg.uniform(0, 0.8)))            # l'abbondanza cresce col lusso
YW = 0.0

# ---------------------------------------------------------------- strumenti comuni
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



# ---------------------------------------------------------------- aiuti
def vmap(bm, f):
    P = np.array([v.co[:] for v in bm.verts]); Q = f(P)
    for v, q in zip(bm.verts, Q): v.co = tuple(map(float, q))
    bm.normal_update(); return bm
def scuro(c, k=0.8): return np.asarray(c) * k                    # i cibi piccoli e convessi escono più chiari (curvatura): si parte più scuri
def lati_r(R_, passo=0.0028): return int(np.clip(2 * math.pi * R_ / passo, 48, 480))
def prof_cupola(R_, h, fondo=0.012, n=26, esp=2.4, spalla=0.6):
    """Profilo (z, r) di una cupola con fondo piatto e spigolo tondo: pane, formaggio molle, caciotta."""
    pr = [(0.0, 0.0006)] + [(0.0, R_ * u) for u in np.linspace(0.12, 0.92, 7)]
    for t in np.linspace(0, 1, 6)[1:]: pr.append((fondo * (1 - math.cos(t * math.pi / 2)), R_ * (0.92 + 0.08 * math.sin(t * math.pi / 2))))
    for u in np.linspace(0, 1, n)[1:]:
        r = R_ * (1 - u); z = fondo + (h - fondo) * (1 - (r / R_) ** esp) ** spalla
        pr.append((z, max(r, 0.0006)))
    return pr
def taglia_piano(bm, n, d):
    """Taglio netto: i vertici oltre il piano n·p = d vanno sul piano (faccia tagliata). Torna la maschera dei tagliati."""
    n = np.asarray(n, float) / np.linalg.norm(n); P = np.array([v.co[:] for v in bm.verts]); e = P @ n - d; m = e > 0
    P[m] -= np.outer(e[m], n); [setattr(v, "co", tuple(map(float, p))) for v, p in zip(bm.verts, P)]; bm.normal_update(); return m
def cuneo_via(bm, a0, a1):
    """Toglie lo spicchio fra gli angoli a0 e a1 (attorno a z): i vertici dentro vanno sul piano più vicino."""
    P = np.array([v.co[:] for v in bm.verts]); a = np.mod(np.arctan2(P[:, 1], P[:, 0]) - a0, 2 * math.pi); w = (a1 - a0) % (2 * math.pi)
    den = (a > 0) & (a < w); r = np.hypot(P[:, 0], P[:, 1])
    for i in np.nonzero(den)[0]:
        aa = a0 if a[i] < w / 2 else a1; n = np.array([-math.sin(aa), math.cos(aa)])
        q = P[i, :2]; q = q - n * (q @ n); P[i, :2] = q if q @ np.array([math.cos(aa), math.sin(aa)]) > 0 else 0.0
    [setattr(v, "co", tuple(map(float, p))) for v, p in zip(bm.verts, P)]; bm.normal_update(); return den

# ---------------------------------------------------------------- pani
def pagnotta(rr, D=None, h=None, tagli=None):
    D = D or R.misura("pane_diametro") * float(rr.uniform(0.9, 1.1)); R_ = D / 2; h = h or D * float(rr.uniform(0.38, 0.5))
    f2, f3 = float(rr.uniform(0, 6)), float(rr.uniform(0, 6))       # fasi fisse: estratte dentro la lambda cambiavano a ogni anello e davano gradini
    bm = girato(prof_cupola(R_, h, 0.014, 30, float(rr.uniform(2.0, 2.8)), 0.55), lati_r(R_), raggio_ang=lambda A: 1 + 0.025 * np.sin(2 * A + f2) + 0.015 * np.sin(3 * A + f3))
    tagli = tagli or rr.choice(["croce", "paralleli", "stella", "corona"]); a0 = float(rr.uniform(0, math.pi))
    def incisione(P):
        u = P[:, :2] @ np.array([math.cos(a0), math.sin(a0)]); w_ = P[:, :2] @ np.array([-math.sin(a0), math.cos(a0)]); r = np.hypot(P[:, 0], P[:, 1])
        if tagli == "croce": d = np.minimum(np.abs(u), np.abs(w_))
        elif tagli == "paralleli": d = np.min([np.abs(w_ - k * R_ * 0.35) for k in (-1, 0, 1)], axis=0)
        elif tagli == "stella": d = np.min([np.abs(P[:, :2] @ np.array([-math.sin(a0 + k * math.pi / 3), math.cos(a0 + k * math.pi / 3)])) for k in range(3)], axis=0)
        else: d = np.abs(r - R_ * 0.55)
        return d, r
    def scolpisci(P):
        d, r = incisione(P); top = P[:, 2] > h * 0.45; lungo = smooth(R_ * 0.85, R_ * 0.6, r)
        sol = smooth(0.007, 0.0015, d) * top * lungo; orlo = (smooth(0.012, 0.007, d) - smooth(0.007, 0.004, d)) * top * lungo
        P[:, 2] += -0.007 * sol + 0.0025 * orlo + 0.0012 * rumore(P, 30, 6, 5) * (P[:, 2] > 0.02)
        return P
    vmap(bm, scolpisci)
    def col(P, N, c):
        z = P[:, 2] / h; d, r = incisione(P)
        c = mescola(c, np.ones(len(P)), scuro(TIN["cib_crosta"]), 0.95); c = mixv(c, smooth(0.5, 1.0, z) * smooth(R_ * 0.9, R_ * 0.3, r), scuro(TIN["cib_crosta_scura"]), 0.55)
        c = mixv(c, smooth(0.006, 0.002, d) * (z > 0.45) * smooth(R_ * 0.85, R_ * 0.6, r), scuro(TIN["cib_mollica"], 0.85), 0.8)            # il taglio si apre chiaro
        c = mixv(c, (0.55 * smooth(0.2, 1.1, rumore(P, 14, 6, 7)) + 0.45 * smooth(0.5, 1.5, rumore(P, 45, 6, 77))) * smooth(0.3, 0.9, N[:, 2]), TIN["cib_farina"], 0.38)                          # farina
        return mixv(c, smooth(0.2, 0.0, z), TIN["cib_farina"] * 0.85, 0.6)
    return bm, col, {"R": R_, "h": h, "nome": "pagnotta", "tagli": tagli}

def filone(rr):
    L = float(rr.uniform(0.3, 0.42)); W = float(rr.uniform(0.1, 0.13)); h = W * float(rr.uniform(0.6, 0.75)); k = L / W
    bm = girato(prof_cupola(W / 2, h, 0.012, 30, 2.2, 0.55), lati_r(W / 2 * k * 0.8))
    vmap(bm, lambda P: P * [k, 1, 1])
    n = int(rr.integers(3, 6)); ang = float(rr.uniform(0.5, 0.8))
    def scolpisci(P):
        u = P[:, 0] * math.cos(ang) + P[:, 1] * math.sin(ang) * 2.2; sp = L / n
        d = np.abs(((u + sp / 2) % sp) - sp / 2); dentro = (np.abs(P[:, 0]) < L / 2 * 0.82) & (P[:, 2] > h * 0.55)
        P[:, 2] += (-0.006 * smooth(0.006, 0.0015, d) + 0.002 * (smooth(0.011, 0.006, d) - smooth(0.006, 0.003, d))) * dentro + 0.0012 * rumore(P, 30, 6, 6) * (P[:, 2] > 0.02)
        return P
    vmap(bm, scolpisci)
    def col(P, N, c):
        u = P[:, 0] * math.cos(ang) + P[:, 1] * math.sin(ang) * 2.2; sp = L / n; d = np.abs(((u + sp / 2) % sp) - sp / 2)
        c = mescola(c, np.ones(len(P)), scuro(TIN["cib_crosta"]), 0.95); c = mixv(c, smooth(0.5, 1.0, P[:, 2] / h), scuro(TIN["cib_crosta_scura"]), 0.5)
        c = mixv(c, smooth(0.006, 0.002, d) * (np.abs(P[:, 0]) < L / 2 * 0.82) * (P[:, 2] > h * 0.55), scuro(TIN["cib_mollica"], 0.85), 0.8)
        return mixv(c, (0.55 * smooth(0.2, 1.1, rumore(P, 14, 6, 8)) + 0.45 * smooth(0.5, 1.5, rumore(P, 45, 6, 78))) * smooth(0.3, 0.9, N[:, 2]), TIN["cib_farina"], 0.32)
    return bm, col, {"R": L / 2, "W": W, "h": h, "nome": "filone", "allungato": True}

def corona(rr):
    Rc = float(rr.uniform(0.09, 0.13)); r0 = float(rr.uniform(0.03, 0.04)); n = int(rr.integers(7, 11)); t = np.linspace(0, 2 * math.pi, 220, endpoint=False)
    rad = r0 * (0.82 + 0.18 * np.abs(np.sin(t * n / 2)) ** 0.7)
    P = np.c_[Rc * np.cos(t), Rc * np.sin(t), np.zeros_like(t)]; bm = tubo(P, rad, 40, anello=True)
    def piatta(Q):
        Q[:, 2] = np.where(Q[:, 2] < -r0 * 0.45, -r0 * 0.45 + (Q[:, 2] + r0 * 0.45) * 0.08, Q[:, 2]); Q[:, 2] += r0 * 0.5
        return Q + np.c_[0 * Q[:, 0], 0 * Q[:, 0], 0.0012 * rumore(Q, 30, 6, 9) * (Q[:, 2] > 0.01)]
    vmap(bm, piatta)
    def col(P, N, c):
        a = np.arctan2(P[:, 1], P[:, 0]); gola = smooth(0.25, 0.0, np.abs(np.sin(a * n / 2)))
        c = mescola(c, np.ones(len(P)), scuro(TIN["cib_crosta"]), 0.95); c = mixv(c, smooth(0.3, 0.9, N[:, 2]) * (1 - gola), scuro(TIN["cib_crosta_scura"]), 0.55)
        c = mixv(c, gola * (N[:, 2] > 0.2), scuro(TIN["cib_mollica"], 0.85), 0.5)
        return mixv(c, (0.5 * smooth(0.2, 1.1, rumore(P, 14, 6, 10)) + 0.5 * smooth(0.6, 1.5, rumore(P, 45, 6, 79))) * smooth(0.2, 0.9, N[:, 2]), TIN["cib_farina"], 0.3)
    return bm, col, {"R": Rc + r0, "h": r0 * 1.05, "nome": "corona", "foro": Rc - r0}

def pane_nero(rr):
    D = R.misura("pane_diametro") * float(rr.uniform(0.95, 1.2)); R_ = D / 2; h = float(rr.uniform(0.04, 0.06))
    bm = girato(prof_cupola(R_, h, 0.016, 26, 3.5, 0.4), lati_r(R_), raggio_ang=lambda A: 1 + 0.03 * np.sin(2 * A + 1) + 0.02 * np.sin(5 * A))
    def crepe(P):                                                  # crosta screpolata a zolle: crepe dove il rumore a celle cambia
        c1 = celle(P, 0.035, 11); c2 = celle(P + 0.0012, 0.035, 11); g = np.abs(c1 - c2) * 60
        top = P[:, 2] > h * 0.5; P[:, 2] -= 0.004 * smooth(0.25, 0.9, g) * top; P[:, 2] += 0.001 * rumore(P, 40, 6, 12); return P
    vmap(bm, crepe)
    def col(P, N, c):
        c = mescola(c, np.ones(len(P)), scuro(TIN["cib_pane_nero"]), 0.95); c = mixv(c, smooth(0.5, 1.4, rumore(P, 25, 6, 13)), scuro(TIN["cib_pane_nero"], 0.6), 0.5)
        c1 = celle(P, 0.035, 11); c2 = celle(P + 0.0012, 0.035, 11); fes = smooth(0.25, 0.9, np.abs(c1 - c2) * 60)
        c = mixv(c, fes * smooth(0.4, 0.8, N[:, 2]), scuro(TIN["cib_pane_nero"], 1.45), 0.5)                                # le crepe aprono la crosta sulla mollica più chiara
        c = mixv(c, smooth(0.5, 0.85, N[:, 2]) * smooth(-0.2, 0.8, celle(P, 0.04, 15)), TIN["cib_farina"] * 0.75, 0.22)      # velo di farina di segale, non puntini
        return c
    return bm, col, {"R": R_, "h": h, "nome": "pane_nero"}

def fetta_di(info, spess, rr, colore_mollica, colore_crosta):
    """Fetta tagliata dal pane o dal formaggio: la sezione al taglio, distesa sul piano."""
    R_, h = info["R"], info["h"]; c0 = info["taglio"]; yy = math.sqrt(max(R_ ** 2 - c0 ** 2, 1e-6))
    def sez(u):
        r = np.sqrt(c0 ** 2 + u ** 2); return np.interp(r, [0, R_ * 0.5, R_ * 0.85, R_ * 0.97, R_], [h, h * 0.93, h * 0.6, h * 0.25, 0.0])
    def sdf(X, Y): return np.minimum(sez(X) - Y, Y) if True else 0
    b = solido(lambda X, Y: np.minimum(sez(X) - Y, Y + 0.0), (-yy, yy, 0.0, h), 0.0025, lambda X, Y, Dd: (np.full_like(X, spess), np.zeros_like(X)))
    def col(P, N, c):
        d = np.minimum(sez(P[:, 0]) - P[:, 1], 0.03); c = mescola(c, np.ones(len(P)), colore_mollica, 0.95)
        c = mixv(c, smooth(0.7, 1.5, rumore(P, 120, 6, 15)), colore_mollica * 0.75, 0.6)                                     # alveoli
        return mixv(c, smooth(0.005, 0.002, d), colore_crosta, 0.95)
    return b, col

# ---------------------------------------------------------------- formaggi
def forma(rr, D=None, H=None, piccola=False):
    D = D or (R.misura("formaggio_diametro") * float(rr.uniform(0.9, 1.1)) if not piccola else float(rr.uniform(0.1, 0.14))); R_ = D / 2
    H = H or (D * float(rr.uniform(0.28, 0.38)) if not piccola else D * float(rr.uniform(0.5, 0.65))); sp = 0.012 if not piccola else 0.016
    pr = [(0.0, 0.0006)] + [(0.0, R_ * u) for u in np.linspace(0.12, 0.93, 8)]
    for t in np.linspace(0, 1, 7)[1:]: pr.append((sp * (1 - math.cos(t * math.pi / 2)), R_ * (0.93 + 0.07 * math.sin(t * math.pi / 2))))
    for z in np.linspace(sp, H - sp, 18)[1:-1]: pr.append((z, R_ * (1 + (0.05 if not piccola else 0.07) * math.sin(math.pi * (z / H)))))
    for t in np.linspace(0, 1, 7): pr.append((H - sp + sp * math.sin(t * math.pi / 2), R_ * (0.93 + 0.07 * math.cos(t * math.pi / 2))))
    pr += [(H + 0.002 * (1 - u), R_ * (0.93 - 0.93 * u) + 0.0006) for u in np.linspace(0.1, 1, 8)]
    f3 = float(rr.uniform(0, 6)); bm = girato(pr, lati_r(R_), raggio_ang=lambda A: 1 + 0.01 * np.sin(3 * A + f3))
    canestro = piccola and rr.random() < 0.7
    def segni(P):
        a = np.arctan2(P[:, 1], P[:, 0]); fianco = (P[:, 2] > sp) & (P[:, 2] < H - sp); r = np.hypot(P[:, 0], P[:, 1]) + 1e-9
        if canestro: d = 0.0012 * (np.abs(np.sin(a * R_ / 0.004)) * np.abs(np.sin(P[:, 2] / 0.004))) ** 0.5            # impronta del canestro di giunco
        else: d = 0.00035 * np.sin(a * R_ / 0.0035) ** 2 + 0.0007 * celle(np.c_[a * R_, P[:, 2] * 2, a * 0], 0.05, 17)     # fascera di legno: righine verticali appena accennate, scalzo liscio
        P[:, :2] += (P[:, :2] / r[:, None]) * (d * fianco)[:, None]; return P
    vmap(bm, segni)
    def col(P, N, c):
        c = mescola(c, np.ones(len(P)), scuro(TIN["cib_formaggio_crosta"], 0.85), 0.95); c = mixv(c, smooth(-0.3, 1.4, rumore(P, 12, 6, 18)), scuro(TIN["cib_formaggio_crosta"], 0.6), 0.5)
        if STATO == "stagionato": c = mixv(c, np.ones(len(P)), scuro(TIN["cib_crosta_scura"]), 0.45)
        c = mixv(c, smooth(1.0 - 0.6 * MUFFA, 1.5, rumore(P, 40, 6, 19)) * MUFFA, TIN["cib_muffa"], 0.75)                       # fiore di muffa
        return c
    return bm, col, {"R": R_ * 1.06, "h": H, "nome": "caciotta" if piccola else "forma"}

def pasta_col(P, N, c, info):
    """Pasta del formaggio sulla faccia tagliata: color paglia, occhi radi, sottocrosta più scuro."""
    c = mescola(c, np.ones(len(P)), scuro(TIN["cib_formaggio_pasta"], 0.85), 0.95)
    c = mixv(c, smooth(0.9, 1.6, rumore(P, 70, 6, 21)), scuro(TIN["cib_formaggio_pasta"], 0.55), 0.7)
    r = np.hypot(P[:, 0], P[:, 1]); return mixv(c, smooth(info["R"] * 0.86, info["R"] * 0.97, r) + smooth(0.012, 0.004, P[:, 2]) + smooth(info["h"] - 0.012, info["h"] - 0.004, P[:, 2]), scuro(TIN["cib_formaggio_crosta"], 0.75), 0.7)

# ---------------------------------------------------------------- frutta
def frutto(rr, pera=False):
    if pera:
        R_ = float(rr.uniform(0.028, 0.036)); H = R_ * float(rr.uniform(2.6, 3.2))
        pr = [(0.0, 0.0006), (0.002, R_ * 0.35), (0.006, R_ * 0.65)] + [(H * t, R_ * (math.sin(math.pi * min(1, t / 0.42) * 0.5 + 0.0) if t < 0.42 else (1 - (t - 0.42) / 0.58 * 0.62) * (1 - 0.1 * math.sin((t - 0.42) * 6)))) for t in np.linspace(0.05, 0.96, 22)] + [(H * 0.985, R_ * 0.2), (H, 0.0006)]
    else:
        R_ = float(rr.uniform(0.032, 0.042)); H = R_ * float(rr.uniform(1.6, 1.85))
        pr = [(0.004, 0.0006), (0.0035, R_ * 0.18), (0.0005, R_ * 0.35), (0.0, R_ * 0.45)] + [(H * 0.5 * (1 - math.cos(math.pi * t)), R_ * (0.45 + 0.55 * math.sin(math.pi * t) ** 0.8) * (1 - 0.06 * t)) for t in np.linspace(0.08, 0.92, 20)] + [(H, R_ * 0.4), (H - 0.003, R_ * 0.2), (H - 0.006, 0.0006)]
    sm = rr.normal(0, 1, 3)
    bm = girato(pr, lati_r(R_, 0.0025), raggio_ang=lambda A: 1 + 0.035 * np.sin(5 * A + sm[0]) * (not pera) + 0.03 * np.sin(2 * A + sm[1]))
    vmap(bm, lambda P: P + np.c_[0.004 * sm[2] * (P[:, 2] / H) ** 2, 0 * P[:, 0], 0 * P[:, 0]])          # un po' storto
    tipo_m = rr.choice(["rossa", "gialla", "verde"], p=[0.5, 0.3, 0.2]); fase = rr.uniform(0, 6.28)
    def col(P, N, c):
        if pera:
            c = mescola(c, np.ones(len(P)), scuro(TIN["cib_pera"], 0.85), 0.95); c = mixv(c, smooth(0.4, 1.3, rumore(P, 18, 6, 31)), scuro(TIN["cib_pera_ruggine"]), 0.6)
            c = mixv(c, smooth(0.1, 0.9, np.cos(np.arctan2(P[:, 1], P[:, 0]) - fase)) * 0.6, scuro(TIN["cib_mela_rossa"], 0.9), 0.35)
        else:
            base = {"rossa": TIN["cib_mela_gialla"], "gialla": TIN["cib_mela_gialla"], "verde": TIN["cib_mela_verde"]}[tipo_m]
            c = mescola(c, np.ones(len(P)), scuro(base, 0.85), 0.95)
            # mela vera: guancia rossa dal lato del sole che sfuma, striature corte e storte di larghezza diversa (rumore
            # stirato lungo i meridiani), qualche zona dove il rosso si fa fitto e una dove manca
            ang = np.arctan2(P[:, 1], P[:, 0]); zr = P[:, 2] / H
            sole = smooth(-0.5, 0.9, np.cos(ang - fase) * 0.8 + 0.35 * rumore(P, 5, 6, 34)) * smooth(0.0, 0.35, zr) * smooth(1.0, 0.75, zr)
            gota = sole * (1.0 if tipo_m == "rossa" else 0.4)
            Q = np.c_[np.cos(ang) * 0.9, np.sin(ang) * 0.9, zr * 0.12]                  # vicino in verticale: le macchie si allungano in striature
            stri = smooth(0.25, 1.05, rumore(Q, 9, 6, 32)) * (0.55 + 0.45 * smooth(0.2, 1.0, rumore(Q, 3, 6, 35)))
            c = mixv(c, gota * (0.35 + 0.65 * stri), scuro(TIN["cib_mela_rossa"], 0.9), 0.92)
            c = mixv(c, gota * smooth(0.6, 1.0, sole) * 0.6, scuro(TIN["cib_mela_rossa"], 0.75), 0.6)                      # il cuore della guancia, rosso pieno
            c = mixv(c, smooth(1.2, 1.7, rumore(P, 150, 6, 33)), TIN["cib_mela_gialla"], 0.5)                                   # lenticelle
        return mixv(c, smooth(R_ * 0.25, 0.0, np.hypot(P[:, 0], P[:, 1])) * (P[:, 2] > H * 0.8), TIN["cib_pera_ruggine"] * 0.5, 0.7)
    gambo = tubo(fitto(np.array([(0, 0, H - 0.006), (0.002, 0, H + 0.008), (0.005 + 0.004 * sm[0], 0.002, H + 0.016 + 0.01 * pera)]), 0.0012), 0.0016, 6)
    return bm, col, gambo, {"R": R_, "H": H}


# ---------------------------------------------------------------- salumi e trecce (coordinate: punto d'appendimento in 0, giù verso −z)
def lungo_asse(Lz, rfun, rfun_y=None, giri=40, passo=0.003, seme=0):
    """Solido lungo l'asse −z con sezione ellittica: rfun(t) in x, rfun_y(t) in y (t da 0 in cima a 1 in fondo)."""
    n = max(12, int(Lz / passo)); t = np.linspace(0, 1, n); bm = bmesh.new(); an = []
    for ti in t:
        rx = rfun(ti); ry = (rfun_y or rfun)(ti)
        an.append([bm.verts.new((float(rx * math.cos(a)), float(ry * math.sin(a)), float(-Lz * ti))) for a in np.linspace(0, 2 * math.pi, giri, endpoint=False)])
    for A, B in zip(an, an[1:]):
        for i in range(giri): bm.faces.new((A[i], A[(i + 1) % giri], B[(i + 1) % giri], B[i]))
    for anello, z, su in ((an[0], 0.0, True), (an[-1], -Lz, False)):
        c = bm.verts.new((0.0, 0.0, float(z)))
        for i in range(giri): f = (anello[i], anello[(i + 1) % giri], c); bm.faces.new(f if su else f[::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm

def carne_di_coscia(P, base, fresca=False):
    """Faccia di carne della coscia (caso reale: prosciutto tagliato): muscoli a zone di tono diverso, divisi da filetti
    di grasso netti e sottili, fibra fine lungo la coscia, qualche filo di grasso dentro il muscolo. La faccia guarda
    verso −Y: le coordinate sul piano della faccia sono (x, z)."""
    n = len(P); Q = np.c_[P[:, 0], P[:, 2], np.zeros(n)]; c = np.tile(scuro(base, 0.72 if not fresca else 0.92), (n, 1))
    zona = legno.celle(Q, 0.06, 4071, ottave=2)                                            # gruppi muscolari, -1..1
    c = mixv(c, smooth(0.0, 0.6, zona), scuro(base, 0.55 if not fresca else 0.72), 0.65)
    c = mixv(c, smooth(0.0, -0.6, zona), np.minimum(base * 1.08, 1), 0.25)
    seam = smooth(0.035, 0.008, np.abs(legno.celle(Q, 0.14, 4074, ottave=2))) * smooth(-0.2, 0.4, legno.celle(Q, 0.2, 4075, ottave=1))   # pochi, e non dappertutto               # filetti di grasso: le linee dove il rumore passa per zero
    c = mixv(c, seam, scuro(TIN["cib_grasso"], 0.88), 0.8 if fresca else 0.35)
    fibra = smooth(0.6, 1.0, np.abs(np.sin(P[:, 0] * 260 + P[:, 2] * 90 + 3 * legno.celle(Q, 0.03, 4072))))
    c = mixv(c, fibra, scuro(base, 0.55), 0.16)                                                   # fibra del muscolo
    mar = smooth(0.72, 0.9, legno.celle(Q * [1, 0.35, 1], 0.01, 4073, ottave=2))              # marezzatura in fili corti
    if fresca: c = mixv(c, mar * (1 - seam), scuro(TIN["cib_grasso"], 0.8), 0.3)   # la marezzatura si vede solo sul taglio fresco
    return c

def prosciutto(rr):
    """Coscia stagionata appesa per lo zampetto (caso reale: prosciutto crudo intero). Zampetto con le due unghie,
    stinco stretto, culatta larga e schiacciata; davanti la faccia «rifilata a V»: carne scura sugnata, una fascia
    di grasso chiaro, e la cotenna dorata che copre dietro e i fianchi."""
    L = float(rr.uniform(0.66, 0.8)); Rm = float(rr.uniform(0.12, 0.15)); asim = float(rr.uniform(-1, 1))
    def rx_v(t):
        t = np.asarray(t, float)
        r = 0.021 + 0.019 * smooth(0.06, 0.34, t) + (Rm - 0.04) * smooth(0.3, 0.74, t) ** 1.3
        chiudi = np.sqrt(np.clip(1 - (np.clip(t - 0.74, 0, None) / 0.262) ** 2, 0.0, 1.0))
        return np.maximum(r * chiudi, 0.004)
    rx = lambda t: float(rx_v(t))
    bm = lungo_asse(L, rx, lambda t: max(rx(t) * 0.64, 0.004), 72, 0.0028)
    D_FR = lambda t: rx_v(t) * (0.64 - 0.2 * smooth(0.3, 0.55, t))          # davanti piatto dalla culatta in giù
    def W_V(t): return 0.86 * smooth(0.36, 0.62, t) ** 0.8                   # mezza larghezza della faccia a V
    def forma(P):
        t = np.clip(-P[:, 2] / L, 0, 1); r = rx_v(t); d = D_FR(t)
        fr = P[:, 1] < 0
        y = -P[:, 1]
        P[:, 1] = np.where(fr, -np.minimum(y, d + (y - d) * 0.15), P[:, 1])
        P[:, 0] += 0.022 * asim * smooth(0.45, 0.9, t) * (1 - smooth(0.92, 1.0, t)) + 0.03 * smooth(0.55, 1.0, t) ** 2     # noce più gonfia da una parte, culatta che pende
        P[:, 1] += 0.012 * smooth(0.6, 1.0, t) * (P[:, 1] > 0)                 # dietro la culatta è più tonda
        g = (W_V(t) - np.abs(P[:, 0] - 0.03 * smooth(0.55, 1.0, t) ** 2) / r) * r
        lean = fr & (y > d * 0.85)
        P[:, 1] += np.where(lean, 0.0028 * smooth(-0.003, 0.003, g), 0.0)        # la carne rifilata sta sotto il filo della cotenna
        P += 0.0012 * rumore(P, 22, 6, 401)[:, None] * np.c_[np.ones(len(P)), np.ones(len(P)), np.zeros(len(P))] * smooth(0.1, 0.3, t)[:, None]
        return P
    vmap(bm, forma)
    taglio = STATO == "tagliato"; cut = None
    if taglio: cut = taglia_piano(bm, (0, -1, 0.35), Rm * 0.35 - 0.35 * L * 0.55)
    def col(P, N, c):
        t = np.clip(-P[:, 2] / L, 0, 1); r = rx_v(t); d = D_FR(t)
        g = (W_V(t) - np.abs(P[:, 0] - 0.03 * smooth(0.55, 1.0, t) ** 2) / r) * r
        davanti = smooth(0.0, -0.35, N[:, 1]) * (P[:, 1] < 0)
        cot = scuro(TIN["cib_prosciutto"], 0.78)
        c = mescola(c, np.ones(len(P)), cot, 0.98)
        c = mixv(c, smooth(-0.4, 1.2, rumore(P, 7, 6, 402)), scuro(TIN["cib_prosciutto"], 0.62), 0.45)       # cotenna più cotta a chiazze larghe
        c = mixv(c, smooth(0.22, 0.06, t), scuro(TIN["cib_grasso"], 0.72), 0.5)                              # stinco pelato chiaro
        grasso = davanti * smooth(-0.024, -0.014, g) * (g < 0.0005)
        magro = davanti * smooth(-0.001, 0.003, g)
        c = mixv(c, grasso, scuro(TIN["cib_grasso"], 0.92), 0.92)
        mog = 0.55 * TIN["cib_magro"] + 0.45 * scuro(TIN["cib_prosciutto"], 0.7)                                # carne esposta stagionata: mogano, non rosso vivo
        carne = carne_di_coscia(P, mog)
        c = mixv(c, magro, carne, 0.95)
        sugna = magro * np.clip(smooth(0.025, 0.002, g) * (0.6 + 0.4 * smooth(-0.3, 0.6, legno.celle(np.c_[P[:, 0], P[:, 2], P[:, 0] * 0], 0.04, 4076))), 0, 1) * (0.5 + 0.4 * MUFFA)   # la sugna sta lungo il grasso
        c = mixv(c, sugna, scuro(TIN["cib_farina"], 0.8), 0.75)                                             # sugna: strutto, farina e pepe sulla carne
        c = mixv(c, sugna * smooth(1.25, 1.7, rumore(P, 140, 6, 405)), np.array([0.08, 0.06, 0.05]), 0.5)    # pepe
        if STATO == "stagionato" or MUFFA > 0.3: c = mixv(c, (0.55 + 0.45 * smooth(-0.6, 1.2, rumore(P, 6, 6, 43))) * MUFFA * (1 - magro), TIN["cib_muffa"] * 0.9, 0.18)   # velo della stagionatura
        if taglio:
            f = (P @ np.array([0, -1, 0.35]) / np.linalg.norm([0, -1, 0.35]) > (Rm * 0.35 - 0.35 * L * 0.55) / np.linalg.norm([0, -1, 0.35]) - 0.0015)
            rr_ = np.abs(P[:, 0]) / np.maximum(r, 1e-3)
            fetta = carne_di_coscia(P, TIN["cib_magro"] * 0.85, fresca=True)
            fetta = mixv(fetta, smooth(0.8, 0.86, rr_), scuro(TIN["cib_grasso"], 0.95), 0.95)                      # la corona di grasso bianco
            fetta = mixv(fetta, smooth(0.975, 1.0, rr_), scuro(TIN["cib_prosciutto"], 0.75), 0.9)                 # la cotenna sottile
            c = np.where(f[:, None], fetta, c)
        return c
    # zampetto: le due unghie scure e lo spago che lo stringe
    parti = []
    for sx in (-1, 1):
        u = bmesh.new(); bmesh.ops.create_uvsphere(u, u_segments=16, v_segments=10, radius=1.0)
        vmap(u, lambda P, sx=sx: (P * [0.0105, 0.014, 0.03]) * (0.55 + 0.45 * smooth(1.0, -0.6, P[:, 2]))[:, None] + [sx * 0.0098, -0.002, 0.008]); parti.append(u)   # unghia a cono, punta in su
    t_ = np.linspace(0, 2 * math.pi, 64, endpoint=False); zl = -L * 0.1; rl = rx(0.1)
    for k in range(3):
        parti.append(tubo(np.c_[(rl + 0.0012) * np.cos(t_), (rl * 0.64 + 0.0012) * np.sin(t_), np.full_like(t_, zl - k * 0.0042)], 0.0018, 6, anello=True))
    osso = unisci_bm(parti)
    def col_osso(P, N, c):
        un = P[:, 2] > -0.03
        return np.where(un[:, None], mixv(np.tile(np.array([0.09, 0.075, 0.065]), (len(P), 1)), smooth(0.3, 1.2, rumore(P, 40, 6, 406)), np.array([0.2, 0.17, 0.13]), 0.4),
                        mescola(c, np.ones(len(P)), TIN["cib_spago"], 1.0))
    return bm, col, osso, {"L": L, "R": Rm, "col_osso": col_osso}

def salame(rr, L=None):
    L = L or float(rr.uniform(0.22, 0.38)); r0 = float(rr.uniform(0.028, 0.04))
    bm = lungo_asse(L, lambda t: r0 * (0.35 + 0.65 * smooth(0.0, 0.12, t)) * (1 - 0.5 * smooth(0.9, 1.0, t) ** 2) * (1 + 0.04 * math.sin(t * 9)), giri=36, passo=0.0025)
    rete = rr.random() < 0.6
    def lega(P):
        r = np.hypot(P[:, 0], P[:, 1]) + 1e-9; a = np.arctan2(P[:, 1], P[:, 0]); z = -P[:, 2]
        if rete: d = smooth(0.0035, 0.0012, np.minimum(np.abs(((a * r0 + z * 0.7) % 0.025) - 0.0125), np.abs(((a * r0 - z * 0.7) % 0.025) - 0.0125)))
        else: d = smooth(0.003, 0.001, np.abs((z % 0.035) - 0.0175))
        P[:, :2] *= (1 - 0.06 * d * (z > 0.02) * (z < L - 0.02))[:, None]; return P
    vmap(bm, lega)
    def col(P, N, c):
        r = np.hypot(P[:, 0], P[:, 1]) + 1e-9; a = np.arctan2(P[:, 1], P[:, 0]); z = -P[:, 2]
        if rete: d = smooth(0.0035, 0.0012, np.minimum(np.abs(((a * r0 + z * 0.7) % 0.025) - 0.0125), np.abs(((a * r0 - z * 0.7) % 0.025) - 0.0125)))
        else: d = smooth(0.003, 0.001, np.abs((z % 0.035) - 0.0175))
        c = mescola(c, np.ones(len(P)), scuro(TIN["cib_salame"], 0.85), 0.95); c = mixv(c, 0.5 + 0.5 * smooth(-0.4, 1.2, rumore(P, 8, 6, 46)), TIN["cib_muffa"] * 0.85, 0.2 + 0.4 * MUFFA)   # fioritura a velo, più fitta dove la pelle si piega
        return mixv(c, d, TIN["cib_spago"], 0.9)
    return bm, col, {"L": L, "R": r0}

def collana(rr, p_su, n_lati=2):
    """Filza di salsicce drappeggiata sulla pertica: fa il giro sopra e scende dai due lati, rocchi strozzati e legati."""
    rp = PERT_R; rs = float(rr.uniform(0.011, 0.015)); seg = float(rr.uniform(0.08, 0.12)); cad = [float(rr.uniform(0.22, 0.42)) for _ in range(2)]
    pts = []
    for th in np.linspace(math.pi, 0, 24): pts.append((0.0, (rp + rs - 0.0012) * math.cos(th), (rp + rs - 0.0012) * math.sin(th)))
    pts = [(0.0, -(rp + rs - 0.0012) - 0.002 * k, -cad[0] * (1 - k / 12)) for k in range(12)] + pts + [(0.0, (rp + rs - 0.0012) + 0.004 * (1 - k / 12) * 0, -cad[1] * k / 12) for k in range(1, 13)]
    P = fitto(np.array(pts), 0.002); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    u = (s % seg) / seg; rad = rs * (0.3 + 0.7 * np.sin(np.pi * u) ** 0.35)
    on_top = (P[:, 2] > -0.005)
    rad = np.where(on_top, rs, rad)                                     # sopra la pertica non si strozza (tocca il legno)
    bm = tubo(P + p_su, rad, 14)
    def col(Q, N, c):
        c = mescola(c, np.ones(len(Q)), scuro(TIN["cib_salsiccia"], 0.85), 0.95); c = mixv(c, smooth(0.3, 1.3, rumore(Q, 60, 6, 47)), scuro(TIN["cib_grasso"], 0.8), 0.35)
        return mixv(c, smooth(0.8, 1.4, rumore(Q, 25, 6, 48)) * (0.3 + MUFFA), TIN["cib_muffa"] * 0.85, 0.5)
    return bm, col, len(np.nonzero(np.diff((s // seg).astype(int)))[0]) + 1

def cipolla(rr, aglio=False, rossa=False):
    R_ = float(rr.uniform(0.022, 0.03)) if aglio else float(rr.uniform(0.03, 0.045)); H = R_ * (1.5 if aglio else 1.9)
    pr = [(0.0, 0.0006), (0.002, R_ * 0.25)] + [(H * 0.55 * (1 - math.cos(math.pi * t / 2)) ** 0.9, R_ * math.sin(math.pi / 2 * t) ** 0.6) for t in np.linspace(0.1, 1, 10)]
    pr += [(H * 0.55 + (H * 0.45) * t, R_ * (1 - t) ** 1.6 * (1 - 0.0) + 0.0035 * t) for t in np.linspace(0.1, 1, 14)]
    sp = rr.normal(0, 1, 2)
    bm = girato(pr, lati_r(R_, 0.0025), raggio_ang=(lambda A: 1 + 0.12 * np.abs(np.sin(A * 4 + sp[0])) ** 0.5 - 0.06) if aglio else (lambda A: 1 + 0.03 * np.sin(3 * A + sp[1])))
    base = TIN["cib_aglio"] if aglio else (TIN["cib_cipolla_rossa"] if rossa else TIN["cib_cipolla"])
    def col(P, N, c):
        a = np.arctan2(P[:, 1], P[:, 0]); z = P[:, 2] / H
        c = mescola(c, np.ones(len(P)), scuro(base, 0.85), 0.95); c = mixv(c, smooth(0.6, 1.0, np.abs(np.sin(a * 11 + 2 * rumore(P, 6, 6, 51)))), scuro(base, 0.6), 0.45)   # venature della buccia
        c = mixv(c, smooth(0.75, 1.0, z), scuro(TIN["cib_gambo"], 0.9), 0.8)
        return mixv(c, smooth(0.08, 0.0, z), TIN["cib_pera_ruggine"] * 0.5, 0.8)
    radici = []
    for k in range(9):                                                  # ciuffo di radici secche sul fondo
        a = rr.uniform(0, 6.28); l = rr.uniform(0.006, 0.014)
        radici.append(tubo(np.array([(0, 0, 0.002), (0.004 * math.cos(a), 0.004 * math.sin(a), -l * 0.5), (0.007 * math.cos(a), 0.007 * math.sin(a), -l)]), 0.0007, 4))
    return bm, col, unisci_bm(radici), {"R": R_, "H": H}


# ---------------------------------------------------------------- sostegni: mensola sui beccatelli, pertica sui ganci
IMPR_P, IMPR_M = [], []
def impronta_muro(nome, cx, cz, rx, rz, *parti):
    IMPR_M.append((nome, cx - rx, cx + rx, cz - rz, cz + rz)); unisci(nome, "muro")
    for p in parti: unisci(p, nome)
def infittisci_bm(bm, L=0.0024, giri=5):
    """Spigoli più corti di L: i colori a vertice (farina, muffa, grasso) restano macchie morbide e non quadretti."""
    for _ in range(giri):
        lunghi = [e for e in bm.edges if e.calc_length() > L]
        if not lunghi: break
        bmesh.ops.subdivide_edges(bm, edges=lunghi, cuts=1, use_grid_fill=False)
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
def posa(nome, bm, col, mat, M, t, *sopra, colore=None, vox=0.002, foglio=0.00001, locale=None):
    trasforma(bm, M, t)
    if col and foglio is not None and foglio < 0.001: infittisci_bm(bm)
    def ex(P, N, c): return col((P - t) @ M, N, c) if col else c
    pezzo(nome, bm, vox, 2, smusso=0.0, spigoli=0.0, materia=mat, colore=colore if colore is not None else TIN["cib_crosta"], foglio=foglio, extra=ex, locale=locale)
    if sopra: unisci(nome, *sopra)
ALTO_M = 2.5; ZM = R.misura("mensola_alta") * float(rg.uniform(0.95, 1.05)); TH = float(rg.uniform(0.032, 0.042)); DM = float(rg.uniform(0.24, 0.3))
PERT_R = float(rg.uniform(0.018, 0.025)); ZP = max(R.misura("pertica_alta") * float(rg.uniform(0.95, 1.05)), (ZM + (1.08 if ("salume" in USA and SAL == "prosciutto") else 0.75)) if MENSOLA else 0.0); YP = YW - float(rg.uniform(0.15, 0.2))
SUL = []                                                     # cose da posare: (larghezza, funzione che le posa al centro x)
APPESI = []                                                  # cose da appendere: (larghezza, funzione)

def mensola(W):
    b = scatola(-W / 2, W / 2, YW - DM, YW + 0.004, ZM - TH, ZM)
    pezzo("mensola", b, 0.003, 2, smusso=0.005, spigoli=0.004, extra=lambda P, N, c: mixv(c, smooth(0.6, 1.3, rumore(P * [1, 1, 0], 9, 6, 61)) * UNTO * (N[:, 2] > 0.7), COL["sporco"], 0.5))
    impronta_muro("impronta_mensola", 0.0, ZM - TH / 2, W / 2 - 0.01, TH / 2 - 0.004, "mensola")
    for k, s_ in enumerate((-1, 1)):
        x = s_ * W * float(rg.uniform(0.3, 0.36)); hb = float(rg.uniform(0.18, 0.24)); lb = DM * 0.78
        pts = [(YW + 0.008, ZM - TH + 0.001), (YW - lb, ZM - TH + 0.001), (YW - lb, ZM - TH - 0.03)]
        pts += [(YW - lb + (lb - 0.03) * (1 - math.cos(t * math.pi / 2)), ZM - TH - 0.03 - (hb - 0.03) * math.sin(t * math.pi / 2)) for t in np.linspace(0.1, 1, 12)]
        pts += [(YW + 0.008, ZM - TH - hb)]               # entra nel muro: il dente murato
        b = prisma(pts, -0.022, 0.022); trasforma(b, np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0]], float), np.array([x, 0.0, 0.0]))
        nm = f"beccatello_{k + 1}"; pezzo(nm, b, 0.003, 2, smusso=0.004, spigoli=0.003); unisci("mensola", nm)
        impronta_muro(f"impronta_{nm}", x, ZM - TH - hb / 2, 0.027, hb / 2 - 0.01, nm)        # più larga del beccatello: i suoi fianchi la attraversano
def pertica(W):
    P = fitto(np.array([(-W / 2, YP, ZP), (W / 2, YP, ZP)]), 0.003)
    pezzo("pertica", tubo(P, PERT_R, 20), 0.002, 2, smusso=0.0, spigoli=0.0, materia="legno", colore=COL["base"], foglio=0.00001,
          extra=lambda P, N, c: mixv(mescola(c, np.ones(len(P)), COL["base"], 0.6), smooth(-0.2, 1.2, rumore(P, 30, 6, 62)), COL["sporco"], 0.4))
    for k, s_ in enumerate((-1, 1)):
        x = s_ * (W / 2 - float(rg.uniform(0.06, 0.12))); rh = 0.005; rho = PERT_R + rh - 0.0006
        pts = [(x, YW + 0.008, ZP - rho), (x, YP + 0.01, ZP - rho)] + [(x, YP - rho * math.sin(th), ZP - rho * math.cos(th)) for th in np.linspace(0.15, 1.9, 16)]
        pts += [(x, YP - rho - 0.006, ZP + 0.012)]
        nm = f"gancio_{k + 1}"; pezzo(nm, piatto(fitto(np.array(pts), 0.002), 0.014, 0.007, su=(1.0, 0.0, 0.0)), 0.0015, 2, smusso=0.0, spigoli=0.0, materia="metallo", colore=TIN["foc_ferro"],
                                       extra=lambda P, N, c: mixv(c, smooth(0.5, 1.3, rumore(P, 40, 6, 63)), FER["ruggine"], 0.5))
        unisci("pertica", nm); impronta_muro(f"impronta_{nm}", x, ZP - rho, 0.02, 0.02, nm)
def cordino(nome, x, y_top, z_top, sopra="pertica", lato=0.0):
    """Spago dal capo del salume (in x, y_top, z_top) che sale, gira sopra la pertica e torna giù."""
    rc = PERT_R + 0.0015 - 0.0004; pts = [(x - 0.004, y_top, z_top - 0.002), (x - 0.004, YP - rc * 0.9, ZP - rc * 1.2)]
    pts += [(x, YP - rc * math.cos(th), ZP + rc * math.sin(th)) for th in np.linspace(0.3, math.pi - 0.3, 18)]
    pts += [(x + 0.004, YP + rc * 0.9, ZP - rc * 1.2), (x + 0.004, y_top, z_top - 0.002)]
    pezzo(nome, tubo(fitto(np.array(pts), 0.002), 0.0015, 6), 0.001, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["cib_spago"], foglio=0.00001)
    unisci(nome, sopra)

# ---------------------------------------------------------------- cosa va in scena
def stato_txt(): return {"intero": "intero", "tagliato": "tagliato, con la fetta accanto", "stagionato": "stagionato, col fiore di muffa"}[STATO]
TAGLIERE = POS == "sul_tagliere" and MENSOLA; CIOTOLA = (POS == "nella_ciotola" or "frutta" in USA) and MENSOLA
def coltello(x, z, sopra, ang):
    Lb = float(rg.uniform(0.12, 0.16)); w = 0.022
    lam = solido(lambda X, Y: np.minimum(np.minimum(X, Lb - X), np.minimum(Y + 0.002, (w - 0.003) * (1 - (X / Lb) ** 3) + 0.001 - Y)), (0, Lb, -0.003, w), 0.002,
                 lambda X, Y, Dd: (np.full_like(X, 0.0022) - 0.0016 * smooth(0.0, 1.0, Y / w), np.zeros_like(X)))
    man = tubo(fitto(np.array([(-0.1, 0.008, 0.009), (0.0, 0.008, 0.009)]), 0.002), 0.009, 12)
    Mz = rot("z", ang); posa("coltello_lama", lam, lambda P, N, c: mixv(c, smooth(0.6, 1.3, rumore(P, 50, 6, 64)), FER["ruggine"], 0.4), "metallo", Mz, np.array([x, YW - DM * 0.35, z - 0.0006]), sopra, colore=TIN["foc_ferro"] * 1.6)
    posa("coltello_manico", man, None, "legno", Mz, np.array([x, YW - DM * 0.35, z - 0.0008]), sopra, "coltello_lama", colore=COL["base"])
def metti_pane(x, z, sopra, idx, piccolo=False):
    rr = np.random.default_rng(int(rg.integers(1e9)))
    if piccolo: bm, col, inf = pagnotta(rr, D=float(rr.uniform(0.08, 0.1)), h=float(rr.uniform(0.04, 0.05)))
    else: bm, col, inf = {"pagnotta_tonda": pagnotta, "filone": filone, "corona": corona, "pane_nero_schiacciato": pane_nero}[PANE](rr)
    taglio = STATO == "tagliato" and idx == 0 and not piccolo and PANE != "corona"
    if taglio:
        c0 = inf["R"] * float(rr.uniform(0.25, 0.45)) if not inf.get("allungato") else inf["R"] * 0.5
        m = taglia_piano(bm, (1, 0, 0), c0); inf["taglio"] = c0 if not inf.get("allungato") else 0.0
        colc = col
        def col(P, N, c, c0=c0):
            c = colc(P, N, c); f = (P[:, 0] > c0 - 0.0012) & (N[:, 0] > 0.6)
            cm = mixv(mescola(c, np.ones(len(P)), scuro(TIN["cib_mollica"] if PANE != "pane_nero_schiacciato" else TIN["cib_pane_nero"] * 1.5, 0.9), 1.0), smooth(0.7, 1.5, rumore(P, 120, 6, 65)), scuro(TIN["cib_mollica"], 0.6), 0.6)
            return np.where(f[:, None], cm, c)
    ang = float(rg.uniform(-0.4, 0.4)) if not inf.get("allungato") else float(rg.uniform(-0.15, 0.15))
    nm = f"pane_{idx + 1}"; posa(nm, bm, col, "terra", rot("z", ang), np.array([x, YW - DM * 0.5 - 0.01, z - 0.0008]), sopra)
    if taglio and not inf.get("allungato"):
        rrf = np.random.default_rng(3); inf["h"] = inf["h"]; fb, fc = fetta_di(inf, 0.014, rrf, scuro(TIN["cib_mollica"] if PANE != "pane_nero_schiacciato" else TIN["cib_pane_nero"] * 1.5, 0.9), scuro(TIN["cib_crosta_scura"]))
        posa(f"fetta_{idx + 1}", fb, fc, "terra", rot("z", ang + math.pi / 2 + float(rg.normal(0, 0.2))), np.array([x + inf["R"] + 0.03, YW - DM * 0.4, z - 0.0008]), sopra)
    return inf
def largh_pane(): return {"pagnotta_tonda": 0.27, "filone": 0.4, "corona": 0.27, "pane_nero_schiacciato": 0.32}[PANE]

def metti_formaggio(x, z, sopra, idx):
    rr = np.random.default_rng(int(rg.integers(1e9))); out = []
    if FORM == "caciotte":
        n = int(np.clip(QUANTI + 1, 2, 4)); xs = [x + (k - (n - 1) / 2) * 0.13 for k in range(n)]; prima = None
        for k in range(n):
            if k == n - 1 and n >= 3:                                   # l'ultima sopra un'altra
                bm, col, inf = forma(rr, piccola=True); zz = zs_top[0] - 0.0008; xx = xs[0] + 0.005; sotto = f"formaggio_{idx + 1}_1"
            else:
                bm, col, inf = forma(rr, piccola=True); zz = z - 0.0008; xx = xs[k]; sotto = sopra
            if k == 0: zs_top = [zz + inf["h"] + 0.002]
            nm = f"formaggio_{idx + 1}_{k + 1}"; posa(nm, bm, col, "terra", rot("z", float(rg.uniform(0, 6))), np.array([xx, YW - DM * 0.5, zz]), sotto)
        nota_var("formaggio", f"{n} caciotte coll'impronta del canestro, una sopra l'altra")
        return
    bm, col, inf = forma(rr)
    fascera = FORM == "formaggio_in_fascera"
    if STATO == "tagliato" and not fascera:
        a0 = float(rg.uniform(-0.6, 0.0)) - math.pi / 2; w = float(rg.uniform(0.6, 0.9)); m = cuneo_via(bm, a0, a0 + w); colc = col
        def col(P, N, c):
            c = colc(P, N, c); a = np.arctan2(P[:, 1], P[:, 0]); f = np.zeros(len(P), bool)
            for aa in (a0, a0 + w): f |= np.abs(P[:, :2] @ np.array([-math.sin(aa), math.cos(aa)])) < 0.0015
            return np.where((f & (np.abs(N[:, 2]) < 0.6))[:, None], pasta_col(P, N, c, inf), c)
        nota_var("stato", "la forma ha uno spicchio tolto, posato accanto")
    nm = f"formaggio_{idx + 1}"; posa(nm, bm, col, "terra", np.eye(3), np.array([x, YW - DM * 0.5, z - 0.0008]), sopra)
    if STATO == "tagliato" and not fascera:                               # lo spicchio tolto, disteso sul fianco tagliato
        Rr, H = inf["R"] / 1.06, inf["h"]; a_ = np.linspace(-w / 2, w / 2, 30)
        poly = [(0.0, 0.0)] + [(Rr * math.cos(t), Rr * math.sin(t)) for t in a_]
        sp = prisma(poly, 0.0, H); posa(f"spicchio_{idx + 1}", sp, lambda P, N, c: np.where((np.abs(N[:, 2]) > 0.7)[:, None] | (np.hypot(P[:, 0], P[:, 1]) < Rr * 0.97)[:, None], pasta_col(P, N, c, inf), mixv(c, np.ones(len(P)), scuro(TIN["cib_formaggio_crosta"], 0.85), 0.9)),
                                       "terra", rot("z", float(rg.uniform(0, 6))), np.array([x - inf["R"] - 0.06, YW - DM * 0.45, z - 0.0008]), sopra, vox=0.0025, foglio=None)
    if fascera:
        Rr = inf["R"] / 1.06 * 1.05; H = inf["h"] * 0.82; z0 = inf["h"] * 0.09
        Rr = inf["R"] / 1.06 * 1.045; zz_ = np.linspace(z0, z0 + H, 30)
        fb = girato([(z, Rr) for z in zz_] + [(z, Rr + 0.003) for z in zz_[::-1]] + [(z0, Rr)], lati_r(Rr))
        posa(f"fascera_{idx + 1}", fb, lambda P, N, c: mixv(mescola(c, np.ones(len(P)), scuro(TIN["cib_fascera"], 0.85), 0.9), smooth(0.3, 1.0, np.abs(np.sin(P[:, 2] * 400 + rumore(P, 8, 6, 66) * 2))), scuro(TIN["cib_fascera"], 0.6), 0.5),
             "legno", np.eye(3), np.array([x, YW - DM * 0.5, z - 0.0008]), nm, colore=TIN["cib_fascera"])
        t_ = np.linspace(0, 2 * math.pi, 120, endpoint=False); zc = z - 0.0008 + z0 + H * 0.5
        pezzo(f"legaccio_{idx + 1}", tubo(np.c_[x + (Rr + 0.0042) * np.cos(t_), YW - DM * 0.5 + (Rr + 0.0042) * np.sin(t_), np.full_like(t_, zc)], 0.0018, 6, anello=True), 0.001, 2, smusso=0.0, spigoli=0.0,
              materia="oggetto", colore=TIN["cib_spago"], foglio=0.00001); unisci(f"legaccio_{idx + 1}", f"fascera_{idx + 1}")
        nota_var("formaggio", "formaggio stretto nella fascera di legno, legata con lo spago")
def largh_form(): return {"caciotte": 0.42, "forma_grande": 0.48 if STATO == "tagliato" else 0.38, "formaggio_in_fascera": 0.38}[FORM]

def metti_frutta(x, z, sopra, nella_ciotola):
    rr = np.random.default_rng(int(rg.integers(1e9))); n0 = int(np.clip(4 + QUANTI * 2, 5, 10)); poste = []
    def tipo_k(k): return FRU == "pere" or (FRU == "mele_e_pere" and k % 3 == 1)
    if nella_ciotola:
        Dc = float(rg.uniform(0.28, 0.36)); Hc = Dc * float(rg.uniform(0.28, 0.34)); Rc = Dc / 2
        outer = [(0.0, 0.0006), (0.0, Rc * 0.35), (0.003, Rc * 0.42), (0.012, Rc * 0.45)] + [(0.012 + (Hc - 0.012) * t, Rc * (0.45 + 0.55 * math.sin(math.pi / 2 * t) ** 0.8)) for t in np.linspace(0.1, 1, 12)]
        inner = [(0.022 + (Hc - 0.022) * t, (Rc - 0.008) * (0.0 + 1.0 * math.sin(math.pi / 2 * t) ** 0.7)) for t in np.linspace(1, 0, 14)]
        inner[-1] = (0.022, 0.0006)
        prof = outer + [(Hc + 0.003, Rc - 0.004)] + inner
        bm = girato(prof, lati_r(Rc))
        def colc(P, N, c): return mixv(mescola(c, np.ones(len(P)), COL["base"], 0.5), smooth(0.4, 1.0, np.abs(np.sin(np.hypot(P[:, 0], P[:, 1]) * 300 + P[:, 2] * 80 + rumore(P, 6, 6, 67)))), COL["vena"], 0.5)
        posa("ciotola", bm, colc, "legno", np.eye(3), np.array([x, YW - DM * 0.5, z - 0.0008]), sopra, colore=COL["base"])
        IP = np.array(inner[::-1]); cx, cy, cz = x, YW - DM * 0.5, z - 0.0008
        rc1 = (Rc - 0.008) * 0.6; n1 = max(3, min(n0, int(2 * math.pi * rc1 / 0.088)))      # il giro tocca la parete e i frutti non si sovrappongono
        from scipy.spatial import cKDTree
        posati_P, posati_n = np.zeros((0, 3)), []
        rin = IP[:, 1]; zin = IP[:, 0]
        for k in range(n1 + min(3, max(0, n0 - n1))):
            pera = tipo_k(k); bmf, colf, gam, inf = frutto(rr, pera)
            if k < n1: a = 2 * math.pi * k / n1 + float(rr.normal(0, 0.05)); rc = rc1
            else: a = 2 * math.pi * (k - n1 + 0.5) / max(1, n1) * 2 + float(rr.normal(0, 0.2)); rc = rc1 * 0.35 * (k > n1)   # secondo strato nelle conche
            tilt = rot("y", float(rr.normal(0, 0.45))) @ rot("x", float(rr.normal(0, 0.45))) if not pera else rot("y", math.pi / 2 * 0.9) @ rot("x", float(rr.normal(0, 0.3)))
            V = np.array([v.co[:] for v in bmf.verts]) @ tilt.T; V -= V.mean(0)
            t = np.array([cx + rc * math.cos(a), cy + rc * math.sin(a), cz + Hc + 0.6]); W_ = V + t
            rho = np.hypot(W_[:, 0] - cx, W_[:, 1] - cy); zs = np.where(rho <= rin.max(), cz + np.interp(rho, rin, zin), -9.0)
            gap = np.min(W_[:, 2] - zs); su = "ciotola"
            if len(posati_P):                                             # e sui frutti già posati
                tr = cKDTree(posati_P[:, :2]); dd, ii = tr.query(W_[:, :2], k=1, distance_upper_bound=0.003); ok = np.isfinite(dd)
                if ok.any():
                    g2 = W_[ok, 2] - posati_P[ii[ok], 2]; g2 = np.where(g2 > -0.02, g2, np.inf)
                    if g2.size and g2.min() < gap: gap = float(g2.min()); su = posati_n[ii[ok][int(np.argmin(g2))]]
            t[2] -= gap + 0.0025
            nm = f"frutto_{k + 1}"
            off = (np.array([v.co[:] for v in bmf.verts]) @ tilt.T).mean(0)
            posa(nm, bmf, colf, "oggetto", tilt, t - off, su, colore=TIN["cib_mela_gialla"])
            posa(f"picciolo_{k + 1}", gam, None, "legno", tilt, t - off, nm, colore=COL["sporco"])
            posati_P = np.r_[posati_P, V + t]; posati_n += [nm] * len(V)
            poste.append(nm)
        nota_var("frutta", f"{len(poste)} {'pere' if FRU == 'pere' else ('mele e pere' if FRU == 'mele_e_pere' else 'mele')} nella ciotola di legno tornito")
        return
    for k in range(n0):
        pera = tipo_k(k); bmf, colf, gam, inf = frutto(rr, pera)
        xx = x + (k - (n0 - 1) / 2) * 0.078 + float(rr.normal(0, 0.006)); yy = YW - DM * 0.5 + float(rr.normal(0, 0.03))
        a = float(rr.uniform(0, 6.28)); M = rot("z", a)
        if pera and rr.random() < 0.5: M = M @ rot("x", math.pi / 2 * 0.97); t = np.array([xx, yy, z - 0.0008 + inf["R"] * 0.98])          # pera coricata
        else: t = np.array([xx, yy, z - 0.0008])
        nm = f"frutto_{k + 1}"; posa(nm, bmf, colf, "oggetto", M, t, sopra, colore=TIN["cib_mela_gialla"]); posa(f"picciolo_{k + 1}", gam, None, "legno", M, t, nm, colore=COL["sporco"])
    nota_var("frutta", f"{n0} frutti in fila sulla mensola")
def largh_frutta(nella): return 0.38 if nella else 0.08 * int(np.clip(4 + QUANTI * 2, 5, 10)) + 0.04

def metti_tagliere(x, W_, z):
    D_ = min(DM - 0.03, 0.24); h = 0.022
    b = solido(lambda X, Y: np.minimum(np.minimum(W_ / 2 - np.abs(X), D_ / 2 - np.abs(Y)), 0.03 - np.hypot(np.maximum(np.abs(X) - W_ / 2 + 0.03, 0), np.maximum(np.abs(Y) - D_ / 2 + 0.03, 0)) + 0.03),
               (-W_ / 2, W_ / 2, -D_ / 2, D_ / 2), 0.003, lambda X, Y, Dd: (np.full_like(X, h) - 0.003 * smooth(0.004, 0.0, Dd), np.zeros_like(X)))
    def ct(P, N, c): return mixv(mixv(mescola(c, np.ones(len(P)), COL["chiaro"], 0.6), smooth(0.2, 0.0, np.abs(np.sin(P[:, 0] * 330 + rumore(P, 4, 6, 68)))) * (N[:, 2] > 0.7), COL["sporco"], 0.6),
                                  smooth(0.9, 1.5, rumore(P, 25, 6, 69)) * (N[:, 2] > 0.7), COL["sporco"], 0.4)
    posa("tagliere", b, ct, "legno", np.eye(3), np.array([x, YW - DM * 0.5, z - 0.0008]), "mensola", colore=COL["chiaro"])
    return z - 0.0008 + h


# ---------------------------------------------------------------- composizione della scena
sul = []                                                       # (larghezza, funzione(x))
if MENSOLA:
    if "pane" in USA:
        n_p = (QUANTI + 1) if TIPO == "pani" else 1
        for i in range(n_p): sul.append((largh_pane() + (0.32 if (STATO == "tagliato" and i == 0 and PANE != "filone") else 0.0), ("pane", i)))
    if "formaggio" in USA: sul.append((largh_form(), ("formaggio", 0)))
    if "formaggio" in USA and TIPO == "formaggi" and FORM != "caciotte" and QUANTI >= 3: sul.append((0.34, ("formaggio", 1)))
    if "frutta" in USA: sul.append((largh_frutta(CIOTOLA), ("frutta", 0)))
W = max(0.9, sum(w for w, _ in sul) + 0.12 * len(sul) + 0.1); W = min(W, 2.2)
if MENSOLA: mensola(W)
pezzi_sul = []
if MENSOLA:
    x = -W / 2 + 0.08 + float(rg.uniform(0, 0.04)); ordine = sul[:]; rg.shuffle(ordine)
    with_tagliere = TAGLIERE
    for w, (cosa, i) in ordine:
        xc = x + w / 2; z0 = ZM; base = "mensola"
        if with_tagliere and cosa in ("pane", "formaggio"):
            z0 = metti_tagliere(xc, w + 0.02, ZM); base = "tagliere"; with_tagliere = False
            if STATO == "tagliato": coltello(xc + w * 0.1, z0, "tagliere", float(rg.uniform(-0.3, 0.3)))
        if cosa == "pane": metti_pane(xc - (0.13 if (STATO == "tagliato" and i == 0 and PANE != "filone") else 0.0), z0, base, i)
        elif cosa == "formaggio": metti_formaggio(xc + (0.06 if STATO == "tagliato" else 0.0), z0, base, i)
        else: metti_frutta(xc, z0, base, CIOTOLA)
        x += w + 0.1
    if TAGLIERE and with_tagliere: non_si_applica("posizione", "sul tagliere non c'è niente da tagliare")
    if POS == "nella_ciotola" and "frutta" not in USA: nota_var("posizione", "la ciotola va con la frutta")
    if "pane" in USA: nota_var("pane", f"{PANE.replace('_', ' ')}, {stato_txt()}")

if PERTICA:
    app = []
    if "salume" in USA:
        n_s = {"prosciutto": 1 + (QUANTI >= 3), "salsicce_a_collana": 1 + min(2, QUANTI), "salame_legato": 2 + QUANTI, "lardo": 1 + (QUANTI >= 2)}[SAL] if TIPO == "salumi_appesi" else {"prosciutto": 1, "salsicce_a_collana": 1, "salame_legato": 2, "lardo": 1}[SAL]
        for i in range(n_s): app.append(({"prosciutto": 0.3, "salsicce_a_collana": 0.12, "salame_legato": 0.12, "lardo": 0.22}[SAL], ("salume", i)))
    if TRECCE:
        for i in range(2 + (TIPO == "trecce_di_cipolle") * min(2, QUANTI)): app.append((0.16, ("treccia", i)))
    Wp = max(0.8, sum(w for w, _ in app) + 0.08 * len(app) + 0.24)
    pertica(Wp)
    x = -Wp / 2 + 0.14
    for w, (cosa, i) in app:
        xc = x + w / 2; rr = np.random.default_rng(int(rg.integers(1e9)))
        if cosa == "salume":
            if SAL == "salsicce_a_collana":
                bm, col, nseg = collana(rr, np.array([xc, YP, ZP])); pezzo(f"salsicce_{i + 1}", bm, 0.002, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["cib_salsiccia"], foglio=0.00001, extra=col)
                unisci(f"salsicce_{i + 1}", "pertica"); nota_var("salume", f"filze di salsicce drappeggiate sulla pertica ({nseg} rocchi l'ultima)")
            else:
                cad = float(rr.uniform(0.05, 0.12)); ztop = ZP - PERT_R - cad
                if SAL == "prosciutto":
                    bm, col, osso, inf = prosciutto(rr); M = rot("z", float(rr.uniform(-0.3, 0.3)))
                    posa(f"prosciutto_{i + 1}", bm, col, "terra", M, np.array([xc, YP, ztop]), colore=TIN["cib_prosciutto"])
                    posa(f"zampetto_{i + 1}", osso, inf["col_osso"], "oggetto", M, np.array([xc, YP, ztop]), f"prosciutto_{i + 1}", colore=TIN["cib_spago"])
                    cordino(f"spago_{i + 1}", xc, YP, ztop); unisci(f"prosciutto_{i + 1}", f"spago_{i + 1}")
                    nota_var("salume", f"prosciutto appeso per lo zampetto, {stato_txt()}")
                elif SAL == "salame_legato":
                    bm, col, inf = salame(rr, float(rr.uniform(0.22, 0.38))); posa(f"salame_{i + 1}", bm, col, "terra", np.eye(3), np.array([xc, YP, ztop]), colore=TIN["cib_salame"])
                    cordino(f"spago_{i + 1}", xc, YP, ztop); unisci(f"salame_{i + 1}", f"spago_{i + 1}")
                    nota_var("salume", "salami legati a rete o ad anelli, appesi per lo spago")
                else:
                    Lw, Ww, Tw = float(rr.uniform(0.2, 0.28)), float(rr.uniform(0.12, 0.16)), float(rr.uniform(0.04, 0.055))
                    # lardo vero (lardo di montagna, di Colonnata): lastra di grasso dorsale più spessa verso il basso, fianchi
                    # appena storti dal coltello, spigoli consumati; dietro la cotenna, sopra un filo di magro rosa, davanti
                    # la concia (sale grosso, pepe, rosmarino) a chiazze dove è stata strofinata; in cima il buco dello spago
                    sk = int(rr.integers(1, 9999)); kx = float(rr.uniform(-1, 1))
                    def cel2(X, Y, c, s): X = np.asarray(X, float); return legno.celle(np.c_[X.ravel(), np.asarray(Y, float).ravel(), X.ravel() * 0], c, s).reshape(X.shape)
                    def sdl(X, Y, kx=kx):
                        larg = Ww / 2 * (0.9 + 0.12 * (-Y / Lw)) + 0.004 * np.sin(Y * 19 + 2.0) + 0.003 * kx * (-Y / Lw)
                        return np.minimum(larg - np.abs(X - 0.006 * kx * (-Y / Lw) ** 2), np.minimum(Y + Lw + 0.006 * np.sin(X * 27 + 1.1) + 0.004 * (X / Ww), -Y + 0.003 * np.sin(X * 35)))
                    def ql(X, Y, Dd, Tw=Tw, sk=sk):
                        sp = Tw * (0.78 + 0.32 * (-Y / Lw)) * (1 + 0.06 * cel2(X, Y, 0.07, sk))
                        bordo = smooth(0.014, 0.0, Dd)
                        return (sp * 0.55 - 0.009 * bordo ** 1.5 + 0.0035 * cel2(X, Y, 0.045, sk + 1) + 0.0012 * cel2(X, Y, 0.015, sk + 5), -sp * 0.45 + 0.004 * bordo ** 1.5)
                    b = solido(sdl, (-Ww / 2 - 0.01, Ww / 2 + 0.01, -Lw - 0.01, 0.005), 0.0022, ql)
                    Mx = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float).T
                    def cl(P, N, c, Tw=Tw, sk=sk, Lw=Lw):
                        n = len(P); Q = np.c_[P[:, 0], P[:, 1], np.zeros(n)]
                        sp = Tw * (0.78 + 0.32 * (-P[:, 1] / Lw)); zz = (P[:, 2] + sp * 0.45) / sp      # 0 sulla cotenna, 1 sulla faccia davanti
                        avorio = scuro(TIN["cib_grasso"], 0.96) * 0.9 + scuro(TIN["cib_magro"], 1.0) * 0.1          # grasso avorio appena rosato
                        c = np.tile(avorio, (n, 1)); c = mixv(c, smooth(-0.2, 0.7, legno.celle(Q, 0.05, sk + 2)), scuro(TIN["cib_grasso"], 0.86), 0.3)
                        cot = smooth(0.1, 0.06, zz); c = mixv(c, cot, scuro(TIN["cib_prosciutto"], 0.7), 0.95)                       # cotenna
                        vena = smooth(0.07, 0.0, np.abs(zz - 0.3 - 0.05 * legno.celle(Q, 0.06, sk + 3)))                            # filo di magro
                        c = mixv(c, vena * (1 - cot), scuro(TIN["cib_magro"], 0.85), 0.6)
                        davanti = smooth(0.8, 0.95, zz)
                        concia = davanti * smooth(0.05, 0.5, legno.celle(Q, 0.09, sk + 4))                                       # poche chiazze larghe dove è stata strofinata
                        c = mixv(c, concia, scuro(TIN["cib_grasso"], 0.7) * 0.85 + np.array([0.04, 0.035, 0.02]), 0.3)          # velo di pepe macinato fine
                        c = mixv(c, concia * smooth(1.3, 1.65, rumore(P, 200, 6, 71)), np.array([0.05, 0.04, 0.035]), 0.8)        # grani di pepe, radi
                        c = mixv(c, concia * smooth(1.45, 1.75, rumore(P * [1, 5, 1], 110, 6, 74)), np.array([0.13, 0.19, 0.08]), 0.8)   # aghi di rosmarino
                        c = mixv(c, concia * smooth(1.5, 1.8, rumore(P, 160, 6, 75)), np.array([0.97, 0.97, 0.95]), 0.4)    # sale grosso
                        return mixv(c, smooth(0.6, 1.4, rumore(P, 20, 6, 72)) * MUFFA * davanti, TIN["cib_muffa"], 0.3)
                    posa(f"lardo_{i + 1}", b, cl, "oggetto", Mx, np.array([xc, YP, ztop]), colore=TIN["cib_grasso"])
                    cordino(f"spago_{i + 1}", xc, YP - Tw / 2 + 0.002, ztop - 0.03); unisci(f"lardo_{i + 1}", f"spago_{i + 1}")         # lo spago passa nel buco in cima
                    nota_var("salume", "pezzi di lardo col pepe, appesi per lo spago")
        else:                                                       # treccia di cipolle o d'aglio
            aglio = rr.random() < (0.3 if TIPO == "trecce_di_cipolle" else 0.4); rossa = (not aglio) and rr.random() < 0.35
            Lb = float(rr.uniform(0.4, 0.6)); ztop = ZP - PERT_R - 0.04; t = np.linspace(0, 1, int(Lb / 0.002))
            fili = []
            for k in range(3):
                ph = 2 * math.pi * k / 3
                P = np.c_[xc + 0.009 * np.sin(t * Lb / 0.035 * 2 * math.pi + ph), YP + 0.006 * np.cos(t * Lb / 0.035 * 2 * math.pi + ph), ztop - Lb * t]
                fili.append(tubo(P, np.linspace(0.006, 0.0045, len(t)), 8))
            pezzo(f"treccia_{i + 1}", unisci_bm(fili), 0.002, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["cib_gambo"], foglio=0.00001,
                  extra=lambda P, N, c: mixv(mescola(c, np.ones(len(P)), scuro(TIN["cib_gambo"], 0.85), 0.9), smooth(0.3, 1.0, np.abs(np.sin(P[:, 2] * 600))), scuro(TIN["cib_gambo"], 0.6), 0.5))
            cordino(f"spago_t{i + 1}", xc, YP, ztop + 0.004); unisci(f"treccia_{i + 1}", f"spago_t{i + 1}")
            nb = int(rr.integers(9, 15)) if not aglio else int(rr.integers(10, 18))
            for j in range(nb):
                tt = 0.12 + 0.85 * j / max(1, nb - 1); zc = ztop - Lb * tt; a = j * 2.4 + float(rr.normal(0, 0.2))
                bmc, colc, rad, inf = cipolla(rr, aglio, rossa and rr.random() < 0.8)
                d_ = np.array([math.cos(a), math.sin(a) * 0.8, -0.9]); d_ /= np.linalg.norm(d_)          # il collo va alla treccia, il fondo pende in fuori e in giù
                z_ = -d_; v = np.cross([0, 0, 1.0], z_); s = np.linalg.norm(v); cth = z_[2]
                K_ = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); M = np.eye(3) + K_ + K_ @ K_ * ((1 - cth) / (s * s)) if s > 1e-6 else np.eye(3)
                tip = np.array([xc, YP, zc]) + np.array([math.cos(a), math.sin(a), 0.0]) * 0.008
                t0 = tip - M @ np.array([0, 0, inf["H"]])
                nm = f"cipolla_{i + 1}_{j + 1}"; posa(nm, bmc, colc, "terra", M, t0, f"treccia_{i + 1}", colore=TIN["cib_cipolla"])
                posa(f"radici_{i + 1}_{j + 1}", rad, None, "terra", M, t0, nm, colore=TIN["cib_gambo"])
            nota_var("tipo" if TIPO == "trecce_di_cipolle" else "posizione", f"trecce di {'aglio' if aglio else ('cipolle rosse' if rossa else 'cipolle')} appese alla pertica")
        x += w + 0.08

# ---------------------------------------------------------------- pavimento e muro
def colore_pav(P, N, c):
    c = mescola(c, np.ones(len(P)), TER_B[0], 0.9); c = mescola(c, smooth(0.3, 0.8, rumore(P * [1, 1, 0], 3, 4, 99)), TER_B[2], 0.5)
    return mescola(c, smooth(0.65, 0.85, rumore(P * [1, 1, 0], 22, 3, 100)), TIN["paglia"], 0.3)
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
xs = [a_ for r in IMPR_M for a_ in (r[1], r[2])] + [-0.6, 0.6]; ys = [-0.9, YW]
x0, x1 = min(xs) - 0.3, max(xs) + 0.3; y0, y1 = min(ys), YW
passo_g = 0.04; xs_g = np.r_[np.arange(x0, x1 - 1e-6, passo_g), x1]; ys_g = np.r_[np.arange(y0, y1 - 1e-6, passo_g), y1]
X_, Y_ = np.meshgrid(xs_g, ys_g, indexing="ij"); bm = su(griglia_pts(np.stack([X_, Y_, np.full_like(X_, -0.012)], -1)))
pezzo("pavimento", bm, 0.004, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TER_B[0], foglio=0.012, extra=colore_pav)
for nome, a0, a1, b0, b1 in IMPR_P:
    xs_ = np.arange(a0, a1 + 1e-6, 0.0034); ys_ = np.arange(b0, b1 + 1e-6, 0.0034); X_, Y_ = np.meshgrid(xs_, ys_, indexing="ij")
    pezzo(nome, su(griglia_pts(np.stack([X_, Y_, np.full_like(X_, 0.0008)], -1))), 0.004, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TER_B[0], foglio=0.0006, extra=colore_pav)
zs_g = np.unique(np.r_[np.arange(0.0, ALTO_M, passo_g), ALTO_M, [z for r in IMPR_M for z in np.arange(r[3], r[4] + 1e-6, 0.0068)]]); X_, Z_ = np.meshgrid(xs_g, zs_g, indexing="ij")
bm = griglia_pts(np.stack([X_, np.full_like(X_, YW + 0.012), Z_], -1))
if next(iter(bm.faces)).normal[1] > 0:
    for f in bm.faces: f.normal_flip()
def colm(P, N, c):
    c = mescola(c, np.ones(len(P)), TIN["intonaco"], 0.95); c = mescola(c, smooth(0.45, 0.75, rumore(P, 3, 4, 104)), TIN["intonaco_scuro"], 0.4)
    c = mescola(c, smooth(0.3, 0.0, P[:, 2]) * 0.6, TIN["fango"], 0.6)
    c = mescola(c, smooth(0.6, 0.85, rumore(P, 7, 3, 105)) * smooth(1.0, 1.6, P[:, 2]), TIN["intonaco_scuro"] * 0.55, 0.25)
    if MENSOLA: c = mescola(c, smooth(0.05, 0.0, np.abs(P[:, 2] - ZM + 0.02)) * smooth(0.5, 1.3, rumore(P, 12, 6, 106)) * UNTO, COL["sporco"], 0.5)   # alone sotto la mensola
    return c
pezzo("muro", bm, 0.004, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["intonaco"], foglio=0.012, extra=colm); unisci("muro", "pavimento")
for nome, a0, a1, z0, z1 in IMPR_M:
    xs_ = np.arange(a0, a1 + 1e-6, 0.0034); zs_ = np.arange(z0, z1 + 1e-6, 0.0034); X_, Z_ = np.meshgrid(xs_, zs_, indexing="ij")
    bm = griglia_pts(np.stack([X_, np.full_like(X_, YW - 0.0008), Z_], -1))
    if next(iter(bm.faces)).normal[1] > 0:
        for f in bm.faces: f.normal_flip()
    pezzo(nome, bm, 0.004, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["intonaco"], foglio=0.0006, extra=colm)

