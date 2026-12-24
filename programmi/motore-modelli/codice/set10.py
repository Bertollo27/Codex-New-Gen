# Prova da 10 (Nico 24/12): 10 esemplari dallo stesso script, semi diversi, in griglia 5x2 in un solo .glb.
# Sopra ognuno: numero, seme e i valori che lo distinguono. A sinistra l'archetipo 0 uomo adulto normale per la scala.
# Uso: python3 set10.py PEZZO CARTELLA [SEME_INIZIALE]     (PEZZO = muro | masso; semi SEME_INIZIALE .. +9)
#  -> CARTELLA/<pezzo>-set10.glb, CARTELLA/<pezzo>-set10.json (registro di ogni esemplare), CARTELLA/pezzi/<n>/
import os, sys, json, subprocess
import numpy as np
QUI = os.path.dirname(os.path.abspath(__file__))
PEZZO, OUT = sys.argv[1], sys.argv[2]; S0 = int(sys.argv[3]) if len(sys.argv) > 3 else 1
os.makedirs(OUT, exist_ok=True)

def etichetta(j):
    """Le 2-3 cose che distinguono l'esemplare, in parole."""
    m = j["regole"]["misure"]
    if PEZZO == "muro":
        um = j["regole"]["segni"].get("umido_piede")
        return [f"{j['ingombro_m'][0]:.2f} × {j['ingombro_m'][2]:.2f} m, spessore {j['ingombro_m'][1]:.2f}",
                f"conci alti {m['concio_h'] * 100:.0f} cm, larghi {m['concio_w_su_h']:.1f}×", j["pietra"] + (", umido al piede" if um else "")]
    return [f"{j['ingombro_m'][0]:.2f} × {j['ingombro_m'][1]:.2f} × {j['ingombro_m'][2]:.2f} m",
            f"b/a {m['b_su_a']:.2f}  c/a {m['c_su_a']:.2f}  fratture {j['K']:.0f}", j["pietra"]]

REG = []
for i in range(10):
    seme = S0 + i; cart = os.path.join(OUT, "pezzi", f"{i + 1:02d}")
    if os.environ.get("RIUSA") and os.path.exists(os.path.join(cart, PEZZO + ".json")):   # rifà solo la griglia
        r = subprocess.CompletedProcess([], 0, stdout="già fatto", stderr="")
    else:
        r = subprocess.run([sys.executable, os.path.join(QUI, PEZZO + ".py"), str(seme), cart], capture_output=True, text=True)
    if r.returncode: print(r.stdout[-2000:], r.stderr[-3000:]); sys.exit(1)
    j = json.load(open(os.path.join(cart, PEZZO + ".json"))); j["n"] = i + 1; REG.append(j)
    print(i + 1, r.stdout.strip().splitlines()[-1], flush=True)

import bpy
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
# passo della griglia dall'esemplare più grande
dim = np.array([j["ingombro_m"] for j in REG]); W = dim[:, 0].max() * 1.25 + 0.6
D = dim[:, 1].max() * 1.8 + 1.0 if PEZZO == "masso" else dim[:, 2].max() * 2.2   # muri: la fila davanti non copre quella dietro
mt = bpy.data.materials.new("scritta"); mt.use_nodes = True; b = mt.node_tree.nodes["Principled BSDF"]
b.inputs["Base Color"].default_value = (0.04, 0.04, 0.05, 1); b.inputs["Roughness"].default_value = 0.9
def scritta(testo, x, y, z, h, nome, dentro=None):
    bpy.ops.object.text_add(location=(x, y, z), rotation=(1.5708, 0, 0)); o = bpy.context.object
    o.data.body = testo; o.data.align_x = "CENTER"; o.data.size = h; o.data.extrude = 0.003; o.data.resolution_u = 2; o.name = nome
    bpy.ops.object.convert(target="MESH"); o.data.materials.append(mt)
    if dentro: o.parent = dentro; o.location = (x - dentro.location.x, y - dentro.location.y, z)
    return o
for j in REG:
    i = j["n"] - 1; col, riga = i % 5, i // 5
    x, y = (col - 2) * W, riga * D
    with bpy.data.libraries.load(os.path.join(OUT, "pezzi", f"{j['n']:02d}", PEZZO + ".blend")) as (src, dst): dst.objects = list(src.objects)
    e = bpy.data.objects.new(f"{j['n']:02d} · seme {j['seme']}", None); sc.collection.objects.link(e); e.location = (x, y, 0)
    for o in dst.objects:
        if o is None or o.type != "MESH": continue
        sc.collection.objects.link(o); o.parent = e
    H = j["ingombro_m"][2]
    righe = etichetta(j)
    scritta(f"{j['n']}", x, y, H + 0.55, 0.28, f"numero {j['n']}", e)
    scritta(f"seme {j['seme']}\n" + "\n".join(righe), x, y, H + 0.42 - 0.0, 0.07, f"scritta {j['n']}", e).location.z = H + 0.12 + 0.07 * 3
# scala: archetipo 0 uomo adulto normale (1,80 m circa), a sinistra della prima colonna
A = "/mnt/project-files/base-0/"
V = np.load(A + "archetipi0/ufficiali/A0-019_normale-uomo-adulto.npz")["v"].astype(float)
F = np.load(A + "pacchetto/archetipi-liv2.npz")["f"]
V = V - [V[:, 0].mean(), V[:, 1].min(), V[:, 2].mean()]
import bmesh
me = bpy.data.meshes.new("scala"); bm = bmesh.new(); vs = [bm.verts.new((p[0], -p[2], p[1])) for p in V]
for q in F: bm.faces.new([vs[k] for k in q])
bm.to_mesh(me); bm.free()
mp = bpy.data.materials.new("pelle"); mp.use_nodes = True; mp.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.72, 0.66, 0.6, 1)
me.materials.append(mp); me.shade_smooth()
o = bpy.data.objects.new("scala · archetipo 0 uomo adulto", me); sc.collection.objects.link(o)
xs = -2 * W - dim[:, 0].max() / 2 - 0.9; o.location = (xs, 0, 0)
scritta(f"scala: archetipo 0\nuomo adulto {V[:, 1].max():.2f} m", xs, 0, V[:, 1].max() + 0.25, 0.08, "scritta scala")
# terreno chiaro sotto tutto (aiuta a leggere appoggio e grandezza)
bpy.ops.mesh.primitive_plane_add(size=1, location=(-0.45, D / 2, -0.002)); t = bpy.context.object; t.name = "terreno"
t.scale = (5 * W + 3, 2 * D + 3, 1)
mg = bpy.data.materials.new("terreno"); mg.use_nodes = True; mg.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.55, 0.53, 0.5, 1)
t.data.materials.append(mg)
glb = os.path.join(OUT, f"{PEZZO}-set10.glb")
bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", export_apply=True, export_image_format="JPEG", export_jpeg_quality=85)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f"{PEZZO}-set10.blend"))
json.dump({"pezzo": PEZZO, "semi": [S0, S0 + 9], "passo_griglia_m": [round(W, 2), round(D, 2)], "esemplari": REG},
          open(os.path.join(OUT, f"{PEZZO}-set10.json"), "w"), indent=1, ensure_ascii=False)
print("SET OK", glb, round(os.path.getsize(glb) / 1e6, 1), "MB")
