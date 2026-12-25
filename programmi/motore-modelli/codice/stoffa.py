# Simulazione di stoffa comune ai pezzi del motore (tessuti della casa, sacchi, panni stesi, tende...).
# La stoffa è una griglia (nu × nv punti) che cade su sostegni (maglie di collisione) con la fisica della stoffa di Blender;
# alcuni punti possono essere fermati (mollette, anelli, chiodi) e portati in una posizione nuova durante la caduta
# (arricciatura sul bastone, laccio che tira la tenda di lato). La griglia resta una griglia: ogni punto conserva le sue
# coordinate di stoffa (u, v), così trame, righe, orli e ricami si disegnano sulla stoffa e seguono le pieghe.
# I parametri dei materiali stanno in regole/stoffa.json (rigidezza → passo delle pieghe, studio dei tessuti del 22/12:
# la stoffa vera si assesta in 0,1-0,4 s, quindi smorzamento alto).
# Gira in una scena a parte, così la caduta non tocca i pezzi già fatti.
import bpy, bmesh, json, os, math
import numpy as np

QUI = os.path.dirname(os.path.abspath(__file__))
MATERIALI = json.load(open(os.path.join(QUI, "..", "regole", "stoffa.json"), encoding="utf-8"))["materiali"]


def arrays(bm):
    """Copia vertici e facce di un bmesh (prima di darlo a pezzo, che lo libera): serve come sostegno della caduta."""
    bm.verts.ensure_lookup_table()
    V = np.array([v.co[:] for v in bm.verts], float); F = [tuple(v.index for v in f.verts) for f in bm.faces]
    return V, F


def _maglia(sc, V, F, nome):
    me = bpy.data.meshes.new(nome); me.from_pydata([tuple(map(float, v)) for v in V], [], [tuple(map(int, f)) for f in F]); me.update()
    o = bpy.data.objects.new(nome, me); sc.collection.objects.link(o); return o


def griglia(L, W, cella):
    """Punti (u, v) di una stoffa L × W con passo «cella»: torna U, V (nu, nv)."""
    nu, nv = max(3, int(round(L / cella)) + 1), max(3, int(round(W / cella)) + 1)
    return np.meshgrid(np.linspace(0, L, nu), np.linspace(0, W, nv), indexing="ij")


def simula(P0, sostegni=(), fermi=None, materiale="lino", fotogrammi=50, arriva=20, attrito=None, distanza=0.003,
           autocollisione=False, qualita=6, vento=0.0, seme=0, scala_materiale=None):
    """P0 (nu, nv, 3) posizione di partenza; sostegni = lista di (V, F); fermi = {(i, j): punto d'arrivo o None (fermo dov'è)}.
    I fermi vanno dal punto di partenza all'arrivo fra il fotogramma 1 e «arriva». Torna la griglia (nu, nv, 3) assestata."""
    M = dict(MATERIALI[materiale]); M.update(scala_materiale or {})
    nu, nv = P0.shape[:2]
    sc = bpy.data.scenes.new("_caduta"); sc.frame_start = 1; sc.frame_end = fotogrammi
    sc.gravity = (0, 0, -9.81)
    oggetti = []
    for k, (V, F) in enumerate(sostegni):
        o = _maglia(sc, V, F, f"_sostegno{k}"); o.modifiers.new("urto", "COLLISION")
        o.collision.thickness_outer = distanza * 0.6; o.collision.cloth_friction = M.get("attrito", 10) if attrito is None else attrito
        o.collision.damping = 0.6; oggetti.append(o)
    F = [(i * nv + j, (i + 1) * nv + j, (i + 1) * nv + j + 1, i * nv + j + 1) for i in range(nu - 1) for j in range(nv - 1)]
    st_o = _maglia(sc, P0.reshape(-1, 3), F, "_stoffa"); oggetti.append(st_o)
    if fermi:
        idx = [i * nv + j for (i, j) in fermi]
        vg = st_o.vertex_groups.new(name="fermi"); vg.add(idx, 1.0, "REPLACE")
        st_o.shape_key_add(name="base"); k = st_o.shape_key_add(name="arrivo")
        for (i, j), q in fermi.items():
            if q is not None: k.data[i * nv + j].co = tuple(map(float, q))
        k.value = 0; k.keyframe_insert("value", frame=1); k.value = 1; k.keyframe_insert("value", frame=max(2, arriva))
    cl = st_o.modifiers.new("stoffa", "CLOTH"); s = cl.settings
    # la massa in regole/stoffa.json è per un punto di una griglia a passo 2 cm: con un passo diverso si scala con l'area della cella
    cella = float(np.median(np.linalg.norm(np.diff(P0, axis=0), axis=-1)))
    s.quality = qualita; s.mass = M["massa"] * (cella / 0.02) ** 2; s.tension_stiffness = M["tensione"]; s.compression_stiffness = M["tensione"]
    s.shear_stiffness = M["taglio"]; s.bending_stiffness = M["flessione"]; s.air_damping = M["aria"]
    s.bending_damping = M.get("smorza_flessione", 0.5); s.tension_damping = M.get("smorza", 8); s.compression_damping = M.get("smorza", 8)
    s.shear_damping = M.get("smorza", 8)
    if fermi: s.vertex_group_mass = "fermi"; s.pin_stiffness = 5
    cs = cl.collision_settings; cs.distance_min = distanza; cs.collision_quality = 4; cs.friction = 5
    cs.use_self_collision = autocollisione
    if autocollisione: cs.self_distance_min = distanza * 0.8; cs.self_friction = 5
    if vento:
        bpy.ops.object.select_all(action="DESELECT")
        v = bpy.data.objects.new("_vento", None); sc.collection.objects.link(v); v.field = None
    cl.point_cache.frame_start = 1; cl.point_cache.frame_end = fotogrammi
    for f in range(1, fotogrammi + 1): sc.frame_set(f)
    dg = sc.view_layers[0].depsgraph; ev = st_o.evaluated_get(dg); me = ev.to_mesh()
    P = np.array([v.co[:] for v in me.vertices], float) @ np.array(st_o.matrix_world)[:3, :3].T + np.array(st_o.matrix_world)[:3, 3]
    ev.to_mesh_clear()
    for o in oggetti:
        m = o.data; bpy.data.objects.remove(o, do_unlink=True)
        if m.users == 0: bpy.data.meshes.remove(m)
    bpy.data.scenes.remove(sc)
    return P.reshape(nu, nv, 3)


def infittisci(P, k):
    """Griglia più fitta (k volte) con interpolazione bicubica (spline) dei punti assestati: pieghe lisce, coordinate di stoffa esatte."""
    from scipy.interpolate import RectBivariateSpline
    nu, nv = P.shape[:2]; a, b = np.arange(nu), np.arange(nv)
    A, B = np.linspace(0, nu - 1, (nu - 1) * k + 1), np.linspace(0, nv - 1, (nv - 1) * k + 1)
    return np.stack([RectBivariateSpline(a, b, P[:, :, c], kx=3, ky=3)(A, B) for c in range(3)], -1)


def normali(P):
    """Normali per punto di una griglia (nu, nv, 3)."""
    du = np.gradient(P, axis=0); dv = np.gradient(P, axis=1); n = np.cross(du, dv)
    return n / (np.linalg.norm(n, axis=-1, keepdims=True) + 1e-12)


def bm_griglia(P, tieni=None, verso=None):
    """bmesh dalla griglia; tieni (nu-1, nv-1) toglie i quadrati esclusi (strappi, bordi sfrangiati).
    verso: vettore; le facce si girano in modo che la normale media lo segua (lo spessore del foglio va lungo la normale)."""
    nu, nv = P.shape[:2]; bm = bmesh.new()
    vs = [[bm.verts.new(tuple(map(float, P[i, j]))) for j in range(nv)] for i in range(nu)]
    for i in range(nu - 1):
        for j in range(nv - 1):
            if tieni is None or tieni[i, j]: bm.faces.new((vs[i][j], vs[i + 1][j], vs[i + 1][j + 1], vs[i][j + 1]))
    for v in [v for v in bm.verts if not v.link_faces]: bm.verts.remove(v)
    bm.normal_update()
    if verso is not None:
        n = np.mean([f.normal[:] for f in bm.faces], axis=0)
        if np.dot(n, verso) < 0:
            for f in bm.faces: f.normal_flip()
            bm.normal_update()
    return bm


class Mappa:
    """Dal punto finale (dopo il foglio e la posa locale) alle coordinate di stoffa (u, v): per trame, righe, orli e ricami."""
    def __init__(s, P, U, V):
        from scipy.spatial import cKDTree
        s.t = cKDTree(P.reshape(-1, 3)); s.u = U.ravel(); s.v = V.ravel()
    def __call__(s, Q):
        _, i = s.t.query(Q); return s.u[i], s.v[i]
