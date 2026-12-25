# Pezzi comuni di geometria dei pezzi di piazza e mercato (croce, gogna, pesa, insegne): rotazioni, prismi, aste, tubi,
# griglie, solidi di rotazione, booleane, corsi di pietre e mattoni. Le forme li importano: «from g1_forme import *».
# Le tinte delle murature arrivano con imposta_tinte(PIE, MALTA, MAT_, MALTA_M) dalla forma che le sceglie.
import bpy, bmesh, math
import numpy as np
from mathutils import Vector
import legno
from legno import prisma, mescola, smooth, rumore
SEME_P = 0
PIE = MALTA = MAT_ = MALTA_M = None
def imposta(seme, pie, malta, mat_=None, malta_m=None):
    global SEME_P, PIE, MALTA, MAT_, MALTA_M
    SEME_P, PIE, MALTA, MAT_, MALTA_M = seme, pie, malta, (mat_ if mat_ is not None else pie), (malta_m if malta_m is not None else malta)
def rot_z(a): c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
def rot_x(a): c, s = math.cos(a), math.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def muovi(bm, M=None, T_=(0, 0, 0)):
    M = np.eye(3) if M is None else np.asarray(M, float); T_ = np.asarray(T_, float)
    for v in bm.verts: v.co = Vector(tuple(M @ np.array(v.co) + T_))
    bm.normal_update(); return bm
def scatola(x0, x1, y0, y1, z0, z1): return prisma([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1)
def prisma_xz(pts, y0, y1):
    """Prisma da un poligono nel piano XZ, esteso lungo Y fra y0 e y1."""
    bm = prisma([(x, z) for x, z in pts], y0, y1)
    for v in bm.verts: x, a, b = v.co; v.co = Vector((x, b, a))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm

def sezioni(cent, lat, su, larghi, alti, tondo=False, n_t=10):
    bm = bmesh.new(); an = []
    for p, l, u, w, h in zip(cent, lat, su, larghi, alti):
        if tondo: pts = [p + l * w / 2 * math.cos(a) + u * h / 2 * math.sin(a) for a in np.linspace(0, 2 * math.pi, n_t, endpoint=False)]
        else: pts = [p + l * w / 2 * a + u * h / 2 * b for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        an.append([bm.verts.new(tuple(q)) for q in pts])
    k = len(an[0])
    for A, B in zip(an, an[1:]):
        for i in range(k): bm.faces.new((A[i], A[(i + 1) % k], B[(i + 1) % k], B[i]))
    bm.faces.new(an[0][::-1]); bm.faces.new(an[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm

def asta(pts, w0, h0, w1=None, h1=None, tondo=False, su=(0, 0, 1), passo=0.05, n_t=10):
    P = np.asarray(pts, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    n = max(2, int(s[-1] / passo) + 1); ss = np.linspace(0, s[-1], n)
    C = np.c_[[np.interp(ss, s, P[:, i]) for i in range(3)]].T
    tg = np.gradient(C, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None]
    up = np.asarray(su, float); lat = np.cross(up, tg)
    bad = np.linalg.norm(lat, axis=1) < 1e-6
    if bad.any(): lat[bad] = np.cross([1.0, 0, 0], tg[bad])
    bad = np.linalg.norm(lat, axis=1) < 1e-6
    if bad.any(): lat[bad] = np.cross([0, 1.0, 0], tg[bad])
    lat /= np.linalg.norm(lat, axis=1)[:, None]; uu = np.cross(tg, lat)
    t = ss / s[-1]; w1 = w0 if w1 is None else w1; h1 = h0 if h1 is None else h1
    return sezioni(C, lat, uu, w0 + (w1 - w0) * t, h0 + (h1 - h0) * t, tondo=tondo, n_t=n_t)

def tubo(pts, r, giri=8):
    pts = np.asarray(pts, float); tg = np.gradient(pts, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None]
    up = np.array([0.0, 0.0, 1.0]); bm = bmesh.new(); an = []
    rr_ = np.broadcast_to(np.asarray(r, float), (len(pts),))
    for p, t, r_ in zip(pts, tg, rr_):
        a = np.cross(t, up if abs(t[2]) < 0.9 else np.array([1.0, 0, 0])); a /= np.linalg.norm(a); b = np.cross(t, a)
        an.append([bm.verts.new(tuple(p + r_ * (math.cos(f) * a + math.sin(f) * b))) for f in np.linspace(0, 2 * math.pi, giri, endpoint=False)])
    for i in range(len(an) - 1):
        for j in range(giri): bm.faces.new((an[i][j], an[i][(j + 1) % giri], an[i + 1][(j + 1) % giri], an[i + 1][j]))
    bm.faces.new(an[0][::-1]); bm.faces.new(an[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm

def griglia(xs, ys, fz, fxy=None):
    U, V_ = np.meshgrid(xs, ys, indexing="ij"); X, Y = (U, V_) if fxy is None else fxy(U, V_); Z = fz(X, Y) if fxy is None else fz(U, V_); bm = bmesh.new()
    VV = [[bm.verts.new((float(X[i, j]), float(Y[i, j]), float(Z[i, j]))) for j in range(len(ys))] for i in range(len(xs))]
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1): bm.faces.new((VV[i][j], VV[i + 1][j], VV[i + 1][j + 1], VV[i][j + 1]))
    bm.normal_update(); return bm

def sfera(c, r, sq=(1, 1, 1), sud=2):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sud, radius=r)
    for v in bm.verts: v.co = Vector(tuple(np.array(v.co) * np.asarray(sq) + np.asarray(c)))
    return bm

def fondi(bms):
    out = bmesh.new()
    for b in bms:
        me = bpy.data.meshes.new("_t"); b.to_mesh(me); b.free(); out.from_mesh(me); bpy.data.meshes.remove(me)
    return out

def rivolta(profilo, lati=72):
    """Solido di rotazione da un profilo CHIUSO (r, z): anelli collegati anche dall'ultimo al primo (corone, gusci cavi)."""
    bm = bmesh.new(); an = []
    for (r, z) in profilo:
        an.append([bm.verts.new((r * math.cos(2 * math.pi * k / lati), r * math.sin(2 * math.pi * k / lati), z)) for k in range(lati)])
    n = len(an)
    for i in range(n):
        A, B = an[i], an[(i + 1) % n]
        for k in range(lati): bm.faces.new((A[k], A[(k + 1) % lati], B[(k + 1) % lati], B[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm

def sottrai(bm, tagli):
    """Differenza booleana esatta: bm meno ciascun taglio (bmesh), torna un bmesh."""
    def ogg(b, nome):
        me = bpy.data.meshes.new(nome); b.to_mesh(me); b.free()
        o = bpy.data.objects.new(nome, me); bpy.context.scene.collection.objects.link(o); return o
    base = ogg(bm, "_base")
    for k, t in enumerate(tagli):
        c = ogg(t, f"_taglio{k}")
        b = base.modifiers.new("taglio", "BOOLEAN"); b.operation = "DIFFERENCE"; b.object = c; b.solver = "EXACT"; legno.applica(base)
        bpy.data.objects.remove(c)
    out = bmesh.new(); out.from_mesh(base.data); bpy.data.objects.remove(base); return out

def h01(*a):
    """Numero fisso in [0,1) da interi (stesso pezzo, stesso seme): per la tinta di una pietra o di un mattone."""
    a = np.asarray(a[0], float) * 12.9898 + (np.asarray(a[1], float) * 78.233 if len(a) > 1 else 0) + SEME_P * 0.618
    return np.sin(a) * 43758.5453 % 1

# ---------------------------------------------------------------- muratura: corsi di pietre o di mattoni in coordinate (u, v)
def corsi(u, v, tipo, seme):
    """Per ogni punto (u lungo il corso, v in altezza, metri): distanza dal giunto più vicino, chiave della pietra,
    distanza normalizzata dal centro della pietra. Pietre: corsi da 11-20 cm, lunghe 18-45 cm; mattoni: 6,5 × 25 cm sfalsati."""
    rg = np.random.default_rng(seme)
    if tipo == "mattoni": hs = np.full(160, 0.075)
    else: hs = rg.uniform(0.11, 0.2, 120)
    b = np.r_[0.0, np.cumsum(hs)] - (1.0 if tipo == "mattoni" else 6.0)
    k = np.clip(np.searchsorted(b, v) - 1, 0, len(hs) - 1)
    dv = np.minimum(v - b[k], b[k + 1] - v); hv = hs[k]
    du = np.zeros_like(u); key = np.zeros_like(u); cu = np.zeros_like(u)
    for kk in np.unique(k):
        m = k == kk
        if tipo == "mattoni": L_ = np.full(200, 0.265); off = 0.1325 * (kk % 2)
        else: L_ = rg.uniform(0.18, 0.45, 200) if (kk % 3) else rg.uniform(0.25, 0.6, 200); off = float(rg.uniform(0, 0.3))
        o = np.r_[0.0, np.cumsum(L_)] - 20.0 - off
        j = np.clip(np.searchsorted(o, u[m]) - 1, 0, len(L_) - 1)
        du[m] = np.minimum(u[m] - o[j], o[j + 1] - u[m]); key[m] = kk * 1000 + j
        cu[m] = np.abs((u[m] - (o[j] + o[j + 1]) / 2) / (L_[j] / 2))
    cv = np.abs((v - (b[k] + b[k + 1]) / 2) / (hv / 2))
    return np.minimum(du, dv), key, np.maximum(cu, cv)

def rilievo_muratura(u, v, tipo, seme, P):
    """Scostamento lungo la normale: giunti incassati, facce delle pietre bombate e scabre, mattoni piatti con lo smusso."""
    g, key, cc = corsi(u, v, tipo, seme)
    if tipo == "mattoni":
        jw, jd = 0.006, 0.009
        d = -jd * (1 - smooth(jw, jw + 0.006, g)) + 0.0015 * rumore(P, 40, 3, seme + 1)
    else:
        jw, jd = 0.008, 0.022
        bomba = 0.012 * (1 - np.clip(cc, 0, 1) ** 2) * (0.6 + 0.8 * h01(key, 3))
        d = -jd * (1 - smooth(jw, jw + 0.035, g)) + bomba * smooth(jw, jw + 0.035, g) + 0.004 * rumore(P, 22, 4, seme + 2)
    return d, g, key, jw

def colore_muratura(c, g, key, jw, tipo, P):
    if tipo == "mattoni":
        tin = MAT_; mal = MALTA_M
    else: tin = PIE; mal = MALTA
    idx = (h01(key, 7) * len(tin)).astype(int) % len(tin)
    col = np.asarray(tin)[idx]
    c = col * (0.8 + 0.4 * h01(key, 11))[:, None]
    c = mescola(c, smooth(0.5, 0.9, rumore(P, 9, 3, 77)), np.asarray(tin).mean(0) * 0.7, 0.3)
    c = mescola(c, 1 - smooth(jw * 0.6, jw + 0.004, g), mal, 0.9)
    return mescola(c, 1 - smooth(jw * 0.2, jw * 0.7, g), mal * 0.55, 0.7)        # fondo del giunto in ombra


def rumore_v(P, freq, n=4, seme=0):
    """Rumore a valori su reticolo 3D con interpolazione morbida, a ottave: niente strisce regolari
    (la somma di poche onde di legno.rumore dà interferenze a righe sulle superfici grandi). Circa in [-1, 1]."""
    P = np.asarray(P, float); acc = np.zeros(len(P)); amp = 1.0; tot = 0.0; f = float(freq)
    rg = np.random.default_rng(seme)
    for o in range(max(1, int(n))):
        off = rg.uniform(0, 1000, 3); Q = P * f + off
        i0 = np.floor(Q).astype(np.int64); t = Q - i0; t = t * t * (3 - 2 * t)
        def h(ix, iy, iz):
            v = (ix * 73856093) ^ (iy * 19349663) ^ (iz * 83492791) ^ (seme * 2654435761 + o * 97)
            v = (v ^ (v >> 13)) * 1274126177
            return ((v ^ (v >> 16)) & 0xFFFF) / 32767.5 - 1.0
        x, y, z = i0[:, 0], i0[:, 1], i0[:, 2]; tx, ty, tz = t[:, 0], t[:, 1], t[:, 2]
        c00 = h(x, y, z) * (1 - tx) + h(x + 1, y, z) * tx; c10 = h(x, y + 1, z) * (1 - tx) + h(x + 1, y + 1, z) * tx
        c01 = h(x, y, z + 1) * (1 - tx) + h(x + 1, y, z + 1) * tx; c11 = h(x, y + 1, z + 1) * (1 - tx) + h(x + 1, y + 1, z + 1) * tx
        acc += amp * ((c00 * (1 - ty) + c10 * ty) * (1 - tz) + (c01 * (1 - ty) + c11 * ty) * tz)
        tot += amp; amp *= 0.5; f *= 2.03
    return acc / tot * 2.5
rumore = rumore_v                     # le murature usano il rumore a valori: niente righe diagonali sulle pietre
