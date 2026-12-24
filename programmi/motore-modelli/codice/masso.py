# Masso intero appoggiato (E2111) come pezzo della libreria di regole (24/12).
# Dallo zero generativo dello studio (ricerca-reale/ambienti/E211/script/genera.py): ellissoide 1 : b/a : c/a ->
# K piani di frattura -> rugosità a legge di potenza -> posa stabile con faccia d'appoggio.
# Differenza dallo studio: la rugosità usa rumore a VALORI in 3D (reticolo casuale interpolato) invece della somma
# di seni, che lasciava un disegno a griglia (LIM-E211-04). Ampiezza ed esponente restano quelli tarati (E211-R11).
# Uso: python3 masso.py SEME CARTELLA  -> CARTELLA/masso.blend + masso.json
import os, sys, json
import numpy as np, trimesh
from scipy.ndimage import map_coordinates
QUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, QUI)
E211 = "/mnt/project-files/ricerca-reale/ambienti/E211"
sys.path.insert(1, os.path.join(E211, "script"))
from schede import RegoleSchede

def rumore3(P, f, rng):
    """Rumore a valori 3D a frequenza f (celle per unità), media 0, scarto 1: niente periodicità."""
    lo = P.min(0); n = int(np.ceil((P.max(0) - lo).max() * f)) + 4
    g = rng.normal(size=(n, n, n)).astype(np.float32)
    c = ((P - lo) * f + 1.5).T
    v = map_coordinates(g, c, order=3, mode="nearest"); return v / (v.std() + 1e-9)

def roccia(ba, ca, K, rug, beta, freq, seme, suddivisioni=6):
    rng = np.random.default_rng(seme)
    s = trimesh.creation.icosphere(subdivisions=suddivisioni)
    v = s.vertices * np.array([1.0, ba, ca]) * 0.5
    n0 = trimesh.Trimesh(v.copy(), s.faces, process=False).vertex_normals.copy()   # normali dell'ellissoide: continue
    for _ in range(int(round(K))):                                   # fratture: piani che tagliano 4-30% del raggio
        n = rng.normal(size=3); n /= np.linalg.norm(n)
        h = (v @ n).max(); d = h * (1 - rng.uniform(0.04, 0.30))
        o = v @ n - d; sel = o > 0; v[sel] -= o[sel, None] * n
    m = trimesh.Trimesh(v, s.faces, process=False)
    P = m.vertices; disp = np.zeros(len(P))
    for fq in freq: disp += rumore3(P, fq, rng) * fq ** (-beta)
    disp *= rug / (disp.std() + 1e-9)
    m.vertices = P + n0 * disp[:, None]          # lungo le normali dell'ellissoide: niente crepe sugli spigoli
    return m, disp

def appoggia(m, t):
    """Regola «faccia d'appoggio»: nella posa stabile la base si spiana fino a t·H."""
    from rlib_e import posa
    mp, _ = posa(m); v = mp.vertices.copy(); z0 = v[:, 2].min(); H = v[:, 2].max() - z0
    v[:, 2] = np.maximum(v[:, 2], z0 + t * H); mp.vertices = v; return mp

def da_tabella(x, tab, kx, ky): xs = [r[kx] for r in tab]; o = np.argsort(xs); return float(np.interp(x, np.array(xs)[o], np.array([r[ky] for r in tab])[o]))

if __name__ == "__main__":
    SEME, OUT = int(sys.argv[-2]), sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
    R = RegoleSchede("masso", SEME)       # tipo di pietra e stato dalle schede (SCHEDE='{"materiale":"granito"}')
    ba, ca = R.misura("b_su_a"), R.misura("c_su_a"); ca = min(ca, ba * 0.98)
    cont, fac, L = R.misura("contatto"), R.misura("faccette"), R.misura("lungo")
    CA = json.load(open(os.path.join(E211, "dati/calibrazione_appoggio.json")))
    cal = json.load(open(os.path.join(E211, "dati/calibrazione.json")))
    medie = {}
    for r in cal:
        if r["raccordo"] == 0: medie.setdefault(r["K"], []).append(r["quota"])
    tabK = [{"K": k, "q": float(np.mean(q))} for k, q in medie.items() if k <= 24]   # oltre 24 la quota non cresce più
    K = da_tabella(fac, tabK, "q", "K"); t = da_tabella(cont, CA, "contatto", "t")
    su = R.dati["superficie"]["rugosita"]
    m, disp = roccia(ba, ca, K, su["ampiezza_su_L"], su["esponente"], su["frequenze"], SEME * 100 + 7)
    m = appoggia(m, t)
    s = L / m.extents[:2].max(); m.apply_scale(s)
    b = m.bounds; m.apply_translation([-(b[0, 0] + b[1, 0]) / 2, -(b[0, 1] + b[1, 1]) / 2, -b[0, 2]])
    # colore: tinta della pietra, chiazze a rumore a valori, cavi più scuri, base a terra sporca di suolo
    rng = np.random.default_rng(SEME * 100 + 8)
    sk = R.materiale; pietra = sk["titolo"]; base = np.mean(sk["tinte"], 0)   # tipo di pietra: regole/materiali/pietra-*.json
    P = m.vertices / L
    chiazze = sk["chiazze"] * rumore3(P, 6, rng) + sk["grana"] * rumore3(P, 30, rng)
    cavi = np.clip(-disp / (np.abs(disp).std() + 1e-9), 0, 2.5) * 0.12
    z = m.vertices[:, 2] / m.extents[2]; terra = np.clip(1 - z / 0.12, 0, 1) * 0.35
    col = np.array(base)[None, :] * (1 + chiazze - cavi)[:, None]
    col = col * (1 - terra[:, None]) + np.array([0.30, 0.25, 0.19])[None, :] * terra[:, None]
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    me = bpy.data.meshes.new("masso"); V = m.vertices; F = m.faces
    me.vertices.add(len(V)); me.vertices.foreach_set("co", V.ravel())
    me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.ravel())
    me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, F.size, 3)); me.polygons.foreach_set("loop_total", np.full(len(F), 3))
    me.update()
    at = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    lin = np.clip(col, 0, 1) ** 2.2
    at.data.foreach_set("color", np.concatenate([lin, np.ones((len(V), 1))], 1).ravel())
    mt = bpy.data.materials.new("pietra"); mt.use_nodes = True; nt = mt.node_tree; p = nt.nodes["Principled BSDF"]
    p.inputs["Roughness"].default_value = 0.9
    a = nt.nodes.new("ShaderNodeAttribute"); a.attribute_name = "Col"; nt.links.new(a.outputs["Color"], p.inputs["Base Color"])
    me.materials.append(mt)
    o = bpy.data.objects.new("masso", me); sc.collection.objects.link(o)
    # spigoli delle fratture vivi: smussatura dell'ombreggiatura solo sotto 35° (le facce schiacciate sul piano davano righe scure)
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    d = o.modifiers.new("sfoltisci", "DECIMATE"); d.ratio = 0.3; bpy.ops.object.modifier_apply(modifier=d.name)   # ~25k facce: leggero da guardare
    bpy.ops.object.shade_auto_smooth(angle=0.61)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "masso.blend"))
    json.dump({"seme": SEME, "regole": R.registro, "K": round(K, 1), "taglio_base_t": round(t, 3), "pietra": pietra,
               "ingombro_m": [round(float(x), 3) for x in m.extents]}, open(os.path.join(OUT, "masso.json"), "w"), indent=1, ensure_ascii=False)
    print("MASSO OK", [round(float(x), 2) for x in m.extents], round(K, 1), pietra)
