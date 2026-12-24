# Angolo di stanza v1: pavimento in assi, due muri in pietra, tavolo e sedia (24/12).
# Regole usate:
#  - muro «non a corsi» (E2231, provvisorio): corsi irregolari, giunto ~0,11 e rilievo ~0,056 dell'altezza del concio;
#  - legno al chiuso usato (USU-L): colori come la sedia, venatura piatta (piallato);
#  - segni MIRATI con motivo, mai rumore uniforme (Nico 22/12): passaggio consumato, sporco lungo i muri, umido al piede del muro, chiodi.
# Uso: python3 scena.py sedia.blend tavolo.blend CARTELLA_USCITA
import bpy, math, sys, os, json
import numpy as np
from scipy.spatial import cKDTree
SEDIA, TAVOLO, OUT = sys.argv[-3], sys.argv[-2], sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
def lin(c): c = np.asarray(c, float); return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def smooth(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def rumore2(U, V, freq, n=6, seme=0):
    r = np.random.default_rng(seme); acc = np.zeros_like(U)
    for i in range(n):
        a = r.random() * math.pi; f = freq * (0.6 + 0.8 * r.random())
        acc += np.sin(2 * math.pi * f * (U * math.cos(a) + V * math.sin(a)) + r.random() * 6.283)
    return acc / math.sqrt(n / 2)
DIFETTI = []
from scipy.ndimage import zoom
def vrum(shape, cella, seme):
    """Rumore a valori (griglia casuale interpolata): niente trama regolare, a differenza delle onde."""
    r = np.random.default_rng(seme); g = r.normal(size=(shape[0] // cella + 3, shape[1] // cella + 3))
    z = zoom(g, cella, order=3)[:shape[0], :shape[1]]; return z / (z.std() + 1e-9)

def griglia(nome, U, V, pos, col, rough):
    """Superficie a griglia: pos (nu, nv, 3) posizioni, col (nu, nv, 3) colori lineari."""
    nu, nv = U.shape
    me = bpy.data.meshes.new(nome)
    P = pos.reshape(-1, 3)
    idx = np.arange(nu * nv).reshape(nu, nv)
    q = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
    me.vertices.add(len(P)); me.vertices.foreach_set("co", P.ravel())
    me.loops.add(q.size); me.loops.foreach_set("vertex_index", q.ravel())
    me.polygons.add(len(q)); me.polygons.foreach_set("loop_start", np.arange(0, q.size, 4)); me.polygons.foreach_set("loop_total", np.full(len(q), 4))
    me.update(); me.validate()
    at = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    at.data.foreach_set("color", np.concatenate([np.clip(col.reshape(-1, 3), 0, 1), np.ones((len(P), 1))], 1).ravel())
    m = bpy.data.materials.new(nome); m.use_nodes = True; nt = m.node_tree; p = nt.nodes["Principled BSDF"]
    p.inputs["Roughness"].default_value = rough
    a = nt.nodes.new("ShaderNodeAttribute"); a.attribute_name = "Col"; nt.links.new(a.outputs["Color"], p.inputs["Base Color"])
    me.materials.append(m)
    o = bpy.data.objects.new(nome, me); sc.collection.objects.link(o)
    for f in me.polygons: pass
    me.shade_smooth()
    return o

# ================================================================ STANZA (metri)
X0, X1, Y0, Y1, HM = -1.45, 2.4, -2.6, 1.25, 2.4

# ---------------------------------------------------------------- muro in pietra «non a corsi»
def muro(nome, L, seme, posa):
    du = 0.0045; U, V = np.meshgrid(np.arange(-0.06, L + du, du), np.arange(-0.03, HM + du, du), indexing="ij")
    r = np.random.default_rng(seme)
    # conci: punti su una griglia sfalsata e mossa molto (corsi irregolari: regolarità ~0,1), conci più larghi che alti
    pts = []
    zc = 0.0
    while zc < HM + 0.2:
        h = r.uniform(0.17, 0.30); xc = -r.uniform(0, 0.2)
        while xc < L + 0.3:
            w = r.uniform(0.26, 0.52); pts.append((xc + w / 2, zc + h / 2 + r.normal(0, 0.035), w, h)); xc += w
        zc += h * r.uniform(0.75, 1.0)
    pts = np.array(pts)
    S = 1.8   # anisotropia: distanze orizzontali contano meno -> conci allungati
    tree = cKDTree(np.c_[pts[:, 0] / S, pts[:, 1]])
    Q = np.c_[U.ravel() / S, V.ravel()]
    d, k = tree.query(Q, k=2)
    i1 = k[:, 0]; c1 = tree.data[k[:, 0]]; c2 = tree.data[k[:, 1]]
    # distanza vera dal bordo fra i due più vicini (proiezione sulla congiungente)
    m = (c1 + c2) / 2; n = (c2 - c1) / np.linalg.norm(c2 - c1, axis=1)[:, None]
    b = ((m - Q) * n).sum(1)                                   # >0 dentro il concio
    b = b.reshape(U.shape); i1 = i1.reshape(U.shape)
    hc = pts[i1, 3]                                            # altezza del concio
    giunto = 0.11 * hc; rilievo = 0.056 * hc                   # E2231 (provvisorio)
    jw = 0.007 + 0.003 * rumore2(U, V, 3, 4, seme + 1)         # mezza larghezza del giunto di malta
    dentro = smooth(jw, jw + 0.03, b)
    # faccia del concio: orlo a volte vivo a volte smussato (alternanza, Nico 22/12), poi quasi piatta con due falde (scaglie grandi)
    morb = r.uniform(0.013, 0.045, len(pts))[i1]
    cupola = rilievo * smooth(0.0, 1.0, np.maximum(b - jw, 0) / morb) ** 0.8
    ang = r.uniform(0, math.pi, len(pts))[i1]; cresta = r.uniform(0.0, 0.08, len(pts))[i1]
    cupola = cupola - cresta * np.abs((U - pts[i1, 0]) * np.cos(ang) + (V - pts[i1, 1]) * np.sin(ang)) * smooth(jw, jw + 0.02, b)
    # ogni concio un po' girato (piano inclinato) e con scaglie (rumore a 2 scale, più forte sui bordi)
    tu = r.normal(0, 0.03, len(pts))[i1]; tv = r.normal(0, 0.03, len(pts))[i1]
    piano = tu * (U - pts[i1, 0]) + tv * (V - pts[i1, 1])
    scaglie = 0.0014 * vrum(U.shape, 14, seme + 2) + 0.0005 * vrum(U.shape, 4, seme + 3)
    malta = -giunto + 0.0025 * vrum(U.shape, 3, seme + 4)
    dep = dentro * (cupola + piano + scaglie * (1 + 1.5 * smooth(0.05, 0.0, b - jw))) + (1 - dentro) * malta
    # colore: ogni concio una tinta (pietra calcarea/arenaria grigio-bruna), malta più chiara, giunti scuri
    tinte = lin(np.array([(0.57, 0.52, 0.45), (0.53, 0.49, 0.43), (0.60, 0.54, 0.46), (0.51, 0.48, 0.44), (0.56, 0.50, 0.42)]))
    t = 0.82 * tinte[r.integers(0, len(tinte), len(pts))][i1] * (0.9 + 0.2 * r.random(len(pts)))[i1][..., None]
    grana = 1 + 0.07 * vrum(U.shape, 10, seme + 5) + 0.04 * vrum(U.shape, 2, seme + 6)
    col = t * grana[..., None]
    col = col * (1 - (1 - dentro)[..., None]) + lin((0.62, 0.58, 0.51))[None, None, :] * (1 - dentro)[..., None] * (0.9 + 0.1 * grana[..., None])
    cav = smooth(jw + 0.012, jw - 0.004, b)                    # parete del giunto: scura
    col = col * (1 - 0.55 * (cav * dentro)[..., None])
    # umido e sporco al piede del muro (risalita e scopa): fascia scura irregolare fino a ~25 cm
    pie = smooth(0.28 + 0.06 * rumore2(U, V, 2.5, 4, seme + 7), 0.0, V)
    col = col * (1 - 0.35 * pie[..., None])
    pos = posa(U, V, dep)
    return griglia(nome, U, V, pos, col, 0.9)

def posa_dietro(U, V, d): return np.stack([X0 + U, Y1 - d, V], -1)          # faccia verso -Y
def posa_sx(U, V, d): return np.stack([X0 + d, Y1 - U, V], -1)              # faccia verso +X
muro("muro_dietro", X1 - X0, 3, posa_dietro)
muro("muro_sinistro", Y1 - Y0, 8, posa_sx)
DIFETTI.append({"pezzo": "muri", "cosa": "fascia più scura al piede, fino a ~25 cm, irregolare", "motivo": "umido che risale e scopa che sporca"})

# ---------------------------------------------------------------- pavimento in assi
du = 0.005
U, V = np.meshgrid(np.arange(X0, X1 + du, du), np.arange(Y0, Y1 + du, du), indexing="ij")
r = np.random.default_rng(5)
# assi per il lungo (X), larghezze diverse
yb = [Y1]
while yb[-1] > Y0 - 0.2: yb.append(yb[-1] - r.uniform(0.15, 0.21))
yb = np.array(yb[::-1])
fila = np.clip(np.searchsorted(yb, V, side="right") - 1, 0, len(yb) - 2)
ya_, yz_ = yb[fila], yb[fila + 1]
# teste delle assi sfalsate per fila
teste = [np.cumsum(np.r_[X0 - r.uniform(0, 1.2), r.uniform(0.9, 2.2, 6)]) for _ in range(len(yb))]
pezzo = np.zeros(U.shape, int); xa = np.zeros(U.shape); xz = np.zeros(U.shape)
for f in range(len(yb) - 1):
    m = fila == f; tt = teste[f]; j = np.clip(np.searchsorted(tt, U[m], side="right") - 1, 0, len(tt) - 2)
    pezzo[m] = f * 10 + j; xa[m] = tt[j]; xz[m] = tt[j + 1]
bordo = np.minimum(np.minimum(V - ya_, yz_ - V), np.minimum(U - xa, xz - U) * 1.0)
fes = 0.0016
dentro = smooth(fes, fes + 0.0025, bordo)
pid = pezzo
off = r.normal(0, 0.0006, pid.max() + 1)[pid]                               # assi non complanari
coppa = 0.0005 * (1 - ((V - (ya_ + yz_) / 2) / ((yz_ - ya_) / 2)) ** 2)
dep = dentro * (off - coppa) - (1 - dentro) * 0.003
# passaggio consumato: dalla porta (fuori quadro, davanti a destra) verso il tavolo
def passaggio(U, V):
    # segmento da (1.4, -1.1) a (0.25, 0.1): distanza
    a = np.array([1.5, -1.2]); b = np.array([0.2, 0.05]); ab = b - a
    t = np.clip(((U - a[0]) * ab[0] + (V - a[1]) * ab[1]) / (ab @ ab), 0, 1)
    d = np.hypot(U - (a[0] + ab[0] * t), V - (a[1] + ab[1] * t))
    return smooth(0.42, 0.1, d + 0.06 * rumore2(U, V, 1.8, 4, 11))
pas = passaggio(U, V)
dep = dep - 0.0006 * pas * dentro                                           # il passaggio abbassa e liscia
# venatura (anelli quasi paralleli, centro per asse)
cu = r.normal(0, 0.06, pid.max() + 1)[pid]; cv = r.choice([-1, 1], pid.max() + 1)[pid] * r.uniform(0.05, 0.12, pid.max() + 1)[pid]
w = rumore2(U * 0.08, V, 9, 5, 12)
rr = np.hypot((V - (ya_ + yz_) / 2) - cu, cv) + 0.0012 * w + 0.002 * np.sin(U * 3 + pid)
anelli = smooth(0.55, 0.95, 0.5 + 0.5 * np.sin(rr * 2 * math.pi / 0.0050))
base = lin((0.47, 0.33, 0.21)) * (0.85 + 0.3 * r.random(pid.max() + 1))[pid][..., None]
col = base * (1 - 0.5 * anelli * (1 - 0.6 * pas))[..., None] + lin((0.31, 0.20, 0.12))[None, None, :] * (0.5 * anelli * (1 - 0.6 * pas))[..., None]
col = col * (1 - 0.0 * pas[..., None]) + lin((0.62, 0.48, 0.34)) * 0.35 * pas[..., None] - col * 0.35 * pas[..., None]
col = col * (1 - 0.8 * (1 - dentro))[..., None] + lin((0.08, 0.055, 0.04)) * 0.8 * (1 - dentro)[..., None]
# sporco lungo i muri (dove la scopa non arriva)
mur = smooth(0.09, 0.0, np.minimum(U - X0, Y1 - V))
col = col * (1 - 0.5 * mur[..., None]) + lin((0.12, 0.09, 0.07)) * 0.5 * mur[..., None]
# chiodi: due per asse a ogni travetto (ogni 60 cm)
for xt in np.arange(X0 + 0.25, X1, 0.6):
    for f in range(len(yb) - 1):
        for yy in (yb[f] + 0.03, yb[f + 1] - 0.03):
            d = np.hypot(U - xt - r.normal(0, 0.004), V - yy)
            ch = smooth(0.0045, 0.0028, d); col = col * (1 - 0.85 * ch[..., None]) + lin((0.05, 0.05, 0.05)) * 0.85 * ch[..., None]
            dep = dep - 0.0006 * ch
pos = np.stack([U, V, dep], -1)
griglia("pavimento", U, V, pos, col, 0.72)
DIFETTI += [{"pezzo": "pavimento", "cosa": "fascia più chiara e liscia dalla porta al tavolo", "motivo": "passaggio: i piedi consumano la vernice e la venatura"},
            {"pezzo": "pavimento", "cosa": "sporco scuro lungo i muri", "motivo": "la scopa non arriva negli angoli"},
            {"pezzo": "pavimento", "cosa": "assi di larghezze diverse, non complanari, teste sfalsate", "motivo": "assi segate a mano e posate in opera"}]

# ================================================================ MOBILI
def carica(blend, nome, x, y, z, rot):
    with bpy.data.libraries.load(blend) as (src, dst): dst.objects = list(src.objects)
    e = bpy.data.objects.new(nome, None); sc.collection.objects.link(e)
    for o in dst.objects:
        if o is None or o.type != "MESH": continue
        sc.collection.objects.link(o); o.parent = e
    e.location = (x, y, z); e.rotation_euler = (0, 0, math.radians(rot))
    return e
carica(TAVOLO, "tavolo", -0.15, 0.62, 0, 3.0)
# sedia scostata dal tavolo, girata verso di esso (la sedia guarda -Y: 180° la fa guardare il tavolo)
carica(SEDIA, "sedia", 0.18, -0.08, 0.0, 180 - 21)
# la gamba davanti sinistra della sedia è 3,5 mm più corta: resta sollevata, va bene così

# ================================================================ LUCE E CAMERA
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = int(os.environ.get("CAMPIONI", "64")); sc.cycles.use_denoising = True
PX = int(os.environ.get("PX", "1200")); sc.render.resolution_x = PX; sc.render.resolution_y = int(PX * 0.75)
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
w = bpy.data.worlds.new("w"); w.use_nodes = True; bg = w.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.55, 0.62, 0.75, 1); bg.inputs[1].default_value = 0.12; sc.world = w
# finestra fuori quadro a destra: luce larga e calda del pomeriggio
fin = bpy.data.lights.new("finestra", "AREA"); fin.shape = "RECTANGLE"; fin.size = 1.0; fin.size_y = 1.3; fin.energy = 600
fin.color = (1.0, 0.88, 0.72)
fo = bpy.data.objects.new("finestra", fin); sc.collection.objects.link(fo); fo.location = (2.3, 0.35, 1.55)
fo.rotation_euler = (0, math.radians(-75), 0)
# sole radente che entra dalla finestra
sol = bpy.data.lights.new("sole", "SUN"); sol.energy = 4.5; sol.angle = math.radians(2); sol.color = (1.0, 0.85, 0.65)
so = bpy.data.objects.new("sole", sol); sc.collection.objects.link(so); so.rotation_euler = (math.radians(62), 0, math.radians(68))
riemp = bpy.data.lights.new("riempimento", "AREA"); riemp.size = 3; riemp.energy = 50; riemp.color = (0.8, 0.86, 1.0)
ro = bpy.data.objects.new("riempimento", riemp); sc.collection.objects.link(ro); ro.location = (0.5, -3.0, 2.2); ro.rotation_euler = (math.radians(60), 0, 0)
cam = bpy.data.cameras.new("cam"); co = bpy.data.objects.new("cam", cam); sc.collection.objects.link(co); sc.camera = co
from mathutils import Vector
VISTE = {"angolo": ((1.55, -1.75, 1.5), (-0.2, 0.45, 0.6), 30),
         "basso": ((1.2, -1.5, 0.55), (-0.2, 0.5, 0.5), 30),
         "piano-tavolo": ((0.35, -0.55, 1.25), (-0.15, 0.5, 0.74), 40)}
solo = os.environ.get("SOLO")
for n, (d, g, l) in VISTE.items():
    if solo and n not in solo.split(","): continue
    cam.lens = l; co.location = d; co.rotation_euler = (Vector(g) - Vector(d)).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(OUT, n + ".png"); bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "angolo.blend"))
json.dump({"difetti": DIFETTI}, open(os.path.join(OUT, "angolo.json"), "w"), indent=1, ensure_ascii=False)
print("SCENA OK")
