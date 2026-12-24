# Muro in pietra «non a corsi» (E2231) come pezzo della libreria di regole (24/12).
# Libreria: faccia(L, H, seme, P) -> U, V, profondità, colore (griglie numpy) per una faccia del muro.
#   La usano stanza.py (muri dell'angolo) e questo script (tratto di muro a sé, per la prova da 10).
# Uso a sé:  python3 muro.py SEME CARTELLA      (CURSORI='{"usura":1,"eta":1,"asimmetria":1}')
#   -> CARTELLA/muro.blend + muro.json (registro: seme, misure, segni con motivo)
# Regole: regole/muro.json (misure del tratto a sé) e le stesse E2231-R02/R03 della stanza.
#
# Correzione 24/12 (bordi «a cucitura» lungo i giunti nei 6 angoli): il bordo del concio si calcolava solo
# contro il SECONDO centro più vicino, quindi dove cambiava il vicino il bordo saltava a zig-zag; in più la malta
# aveva un rumore fine (cella 13 mm) che faceva perline lungo il giunto. Ora la distanza dal bordo è la minima
# fra i bordi con i 4 vicini, misurata in metri (non nello spazio stirato), e la malta ha solo rumore largo.
import math, os, sys, json
import numpy as np
from scipy.spatial import cKDTree
from scipy.ndimage import zoom, gaussian_filter

def lin(c): c = np.asarray(c, float); return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def smooth(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def vrum(shape, cella, seme):
    """Rumore a valori (griglia casuale interpolata): niente trama regolare, a differenza delle onde."""
    r = np.random.default_rng(seme); g = r.normal(size=(shape[0] // cella + 3, shape[1] // cella + 3))
    z = zoom(g, cella, order=3)[:shape[0], :shape[1]]; return z / (z.std() + 1e-9)

def bordo(U, V, pts, S):
    """Distanza in metri dal bordo del concio più vicino (>0 dentro), nella metrica stirata di S in orizzontale.
    Minimo sui bordi con i 4 vicini: niente salti dove cambia il secondo vicino."""
    tree = cKDTree(np.c_[pts[:, 0] / S, pts[:, 1]])
    Q = np.c_[U.ravel() / S, V.ravel()]
    _, k = tree.query(Q, k=5)
    c1 = tree.data[k[:, 0]]; b = np.full(len(Q), np.inf)
    for j in range(1, 5):
        cj = tree.data[k[:, j]]; d = cj - c1; nd = np.linalg.norm(d, axis=1)[:, None] + 1e-12; n = d / nd
        bs = (((c1 + cj) / 2 - Q) * n).sum(1)                       # distanza dal bordo nello spazio stirato
        g = np.sqrt((n[:, 0] / S) ** 2 + n[:, 1] ** 2)               # quanto cresce per metro vero
        b = np.minimum(b, bs / g)
    return b.reshape(U.shape), k[:, 0].reshape(U.shape)

def faccia(L, H, seme, P, du=0.0045, umido=0.0):
    """Una faccia del muro, L x H metri. P: concio_h, concio_w_su_h, giunto_su_h, rilievo_su_h, pietra (materiale/1)."""
    U, V = np.meshgrid(np.arange(0, L + du / 2, du), np.arange(0, H + du / 2, du), indexing="ij")
    r = np.random.default_rng(seme)
    CH, CWH = P["concio_h"], P["concio_w_su_h"]
    pts = []; zc = -0.05
    while zc < H + 0.2:                                              # corsi irregolari (regolarità ~0,1 per «non a corsi»)
        h = CH * r.uniform(0.75, 1.3); xc = -r.uniform(0, 0.2)
        while xc < L + 0.3:
            w = h * CWH * r.uniform(0.7, 1.35); pts.append((xc + w / 2, zc + h / 2 + r.normal(0, 0.035), w, h)); xc += w
        zc += h * r.uniform(0.75, 1.0)
    pts = np.array(pts)
    b, i1 = bordo(U, V, pts, 1.8)
    hc = pts[i1, 3]; giunto = P["giunto_su_h"] * hc; rilievo = P["rilievo_su_h"] * hc   # E2231-R02/R03 (dubbio)
    jw = 0.007 + 0.0025 * vrum(U.shape, 40, seme + 1)                # mezza larghezza del giunto, varia piano (18 cm)
    dentro = smooth(jw, jw + 0.03, b)
    morb = r.uniform(0.013, 0.045, len(pts))[i1]                     # orlo vivo o smussato, concio per concio
    cupola = rilievo * smooth(0.0, 1.0, np.maximum(b - jw, 0) / morb) ** 0.8
    ang = r.uniform(0, math.pi, len(pts))[i1]; cresta = r.uniform(0.0, 0.08, len(pts))[i1]
    cupola = cupola - cresta * np.abs((U - pts[i1, 0]) * np.cos(ang) + (V - pts[i1, 1]) * np.sin(ang)) * smooth(jw, jw + 0.02, b)
    tu = r.normal(0, 0.03, len(pts))[i1]; tv = r.normal(0, 0.03, len(pts))[i1]
    piano = tu * (U - pts[i1, 0]) + tv * (V - pts[i1, 1])
    scaglie = 0.0014 * vrum(U.shape, 14, seme + 2) + 0.0005 * vrum(U.shape, 4, seme + 3)
    malta = -giunto + 0.0012 * vrum(U.shape, 12, seme + 4)          # malta: solo ondulazione larga, niente perline
    dep = dentro * (cupola + piano + scaglie * (1 + 1.5 * smooth(0.05, 0.0, b - jw))) + (1 - dentro) * malta
    pi = P["pietra"]                                                 # tipo di pietra: regole/materiali/pietra-*.json
    tinte = lin(np.array(pi["tinte"]))
    t = 0.82 * tinte[r.integers(0, len(tinte), len(pts))][i1] * (0.9 + 0.2 * r.random(len(pts)))[i1][..., None]
    grana = 1 + pi["grana"] * vrum(U.shape, 10, seme + 5) + 0.04 * vrum(U.shape, 2, seme + 6)
    col = t * grana[..., None]
    col = col * dentro[..., None] + lin(pi["malta"])[None, None, :] * (1 - dentro)[..., None] * (0.92 + 0.08 * grana[..., None])
    cav = smooth(jw + 0.012, jw - 0.004, b)                          # parete del giunto: scura
    col = col * (1 - 0.55 * (cav * dentro)[..., None])
    if umido > 0:                                                    # umido che risale al piede
        pie = smooth(umido + 0.06 * vrum(U.shape, 60, seme + 7), 0.0, V)
        col = col * (1 - 0.35 * pie[..., None])
    return U, V, dep, col

# ---- in Blender: una faccia come griglia, colore in un'immagine (UV piana) + mappa delle normali del dettaglio fine,
#      poi la maglia si sfoltisce tenendo i bordi. La usano muro.py e pavimento.py.
from scipy.ndimage import gaussian_filter
def immagine(nome, arr, colore):
    import bpy
    nu, nv = arr.shape[:2]; img = bpy.data.images.new(nome, nu, nv, float_buffer=False)
    if not colore: img.colorspace_settings.name = "Non-Color"
    px = np.concatenate([np.clip(arr, 0, 1), np.ones((nu, nv, 1))], -1).transpose(1, 0, 2)   # righe = V
    img.pixels.foreach_set(px.astype(np.float32).ravel()); img.file_format = "JPEG" if colore else "PNG"; img.pack(); return img
def lastra_blender(nome, U, V, dep, col, posa, ridotto, ruvido=0.92):
    """Faccia come griglia; colore in un'immagine (UV piana), poi la maglia si sfoltisce tenendo i bordi."""
    import bpy
    nu, nv = U.shape; me = bpy.data.meshes.new(nome)
    dep = gaussian_filter(dep, 0.8)                                  # orli senza scalini della griglia
    Pp = posa(U, V, dep).reshape(-1, 3); idx = np.arange(nu * nv).reshape(nu, nv)
    q = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
    me.vertices.add(len(Pp)); me.vertices.foreach_set("co", Pp.ravel())
    me.loops.add(q.size); me.loops.foreach_set("vertex_index", q.ravel())
    me.polygons.add(len(q)); me.polygons.foreach_set("loop_start", np.arange(0, q.size, 4)); me.polygons.foreach_set("loop_total", np.full(len(q), 4))
    me.update()
    uv = me.uv_layers.new(name="UV"); uu = (U / U.max()).ravel(); vv = (V / V.max()).ravel()
    uv.data.foreach_set("uv", np.stack([uu[q.ravel()], vv[q.ravel()]], -1).ravel())
    srgb = np.where(col <= 0.0031308, col * 12.92, 1.055 * np.clip(col, 0, 1) ** (1 / 2.4) - 0.055)
    img = immagine(nome, srgb, True)
    # mappa delle normali dal dettaglio fine (sopra ~2 cm): la maglia sfoltita tiene le forme, la mappa scaglie e giunti
    du_ = U[1, 0] - U[0, 0]; fine = dep - gaussian_filter(dep, 0.02 / du_)
    gu, gv = np.gradient(gaussian_filter(fine, 1.2), du_)   # 1,2 px: niente scalini della griglia sugli orli
    nn = np.stack([-gu, -gv, np.ones_like(gu)], -1); nn /= np.linalg.norm(nn, axis=-1, keepdims=True)
    nimg = immagine(nome + "_normali", nn * 0.5 + 0.5, False)
    m = bpy.data.materials.new(nome); m.use_nodes = True; nt = m.node_tree; p = nt.nodes["Principled BSDF"]
    p.inputs["Roughness"].default_value = ruvido
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = img; nt.links.new(tx.outputs["Color"], p.inputs["Base Color"])
    tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = nimg; nm = nt.nodes.new("ShaderNodeNormalMap"); nm.uv_map = "UV"; nm.inputs["Strength"].default_value = 0.7
    nt.links.new(tn.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], p.inputs["Normal"])
    me.materials.append(m)
    o = bpy.data.objects.new(nome, me); bpy.context.scene.collection.objects.link(o)
    d = o.modifiers.new("sfoltisci", "DECIMATE"); d.ratio = ridotto
    bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier=d.name)
    o.data.shade_smooth(); return o


# ======================================================================= tratto di muro a sé
if __name__ == "__main__":
    import bpy
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from schede import RegoleSchede
    SEME, OUT = int(sys.argv[-2]), sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
    R = RegoleSchede("muro", SEME)        # tipo di pietra e stato dalle schede (SCHEDE='{"materiale":"granito"}')
    L = R.misura("lungo"); H = R.misura("alto"); SP = R.misura("spessore")
    P = {k: R.misura(k) for k in ("concio_h", "concio_w_su_h", "giunto_su_h", "rilievo_su_h")}
    P["pietra"] = R.materiale; PIETRA = R.materiale["titolo"]
    UM = R.segno("umido_piede") or 0.0
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene

    U, V, dep, col = faccia(L, H, SEME * 100 + 3, P, du=0.0045, umido=UM)
    lastra_blender("davanti", U, V, dep, col, lambda U, V, d: np.stack([U - L / 2, -SP / 2 - d, V], -1), 0.05)
    U, V, dep, col = faccia(L, H, SEME * 100 + 9, P, du=0.009, umido=UM)
    lastra_blender("dietro", U, V, dep, col, lambda U, V, d: np.stack([L / 2 - U, SP / 2 + d, V], -1), 0.1)
    # testa del muro e fianchi: pietrame visto in sezione, piano (lo spessore non è misurato: misura d'uso)
    for nome, (Lx, Hx, posa) in {
        "sopra": (L, SP, lambda U, V, d: np.stack([U - L / 2, V - SP / 2, H + d * 0.5], -1)),
        "fianco_sx": (SP, H, lambda U, V, d: np.stack([-L / 2 - d * 0.5 + 0 * U, U - SP / 2, V], -1)),
        "fianco_dx": (SP, H, lambda U, V, d: np.stack([L / 2 + d * 0.5 + 0 * U, SP / 2 - U, V], -1))}.items():
        Q = dict(P, concio_h=P["concio_h"] * 0.8)
        U, V, dep, col = faccia(Lx, Hx, SEME * 100 + 20 + len(nome), Q, du=0.009)
        lastra_blender(nome, U, V, dep, col, posa, 0.1)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "muro.blend"))
    json.dump({"seme": SEME, "pietra": PIETRA, "regole": R.registro, "ingombro_m": [round(L, 3), round(SP, 3), round(H, 3)]},
              open(os.path.join(OUT, "muro.json"), "w"), indent=1, ensure_ascii=False)
    print("MURO OK", round(L, 2), round(H, 2), round(SP, 2))
