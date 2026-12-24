# Set a griglia (come gli archetipi): carica N modelli .blend uno accanto all'altro e fa una foto di tre quarti con i numeri.
# Serve alla prova da 10 di Nico: stesso script, semi diversi, tutti visibili insieme.
# Uso: python3 griglia.py FOTO.png PASSO_m COLONNE a.blend b.blend ...   (PX, CAMPIONI opzionali)
import bpy, sys, os, math
from mathutils import Vector
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
FOTO, PASSO, COL = args[0], float(args[1]), int(args[2]); FILE = args[3:]
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
alto = 0.0
ETICHETTE = [e for e in os.environ.get("ETICHETTE", "").split("|") if e]      # testi sotto i modelli (facoltativi), separati da |
nero = bpy.data.materials.new("nero"); nero.use_nodes = True
nero.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.02, 0.02, 0.02, 1)
nero.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.9
for k, f in enumerate(FILE):
    with bpy.data.libraries.load(f) as (src, dst): dst.objects = list(src.objects)
    e = bpy.data.objects.new(f"m{k}", None); sc.collection.objects.link(e)
    for o in dst.objects:
        if o is None or o.type != "MESH": continue
        sc.collection.objects.link(o); o.parent = e
        alto = max(alto, max((o.matrix_world @ Vector(c)).z for c in o.bound_box))
    r, c = divmod(k, COL); e.location = (c * PASSO, -r * PASSO, 0); e.rotation_euler = (0, 0, math.radians(float(os.environ.get("GIRO", "0"))))   # GIRO: modelli girati di tre quarti
    # numero in piedi davanti al modello, rivolto alla camera, scuro (materiale a nodi: Cycles ignora diffuse_color)
    t = bpy.data.curves.new(f"n{k}", "FONT"); t.body = (ETICHETTE[k] if k < len(ETICHETTE) else str(k + 1)); t.size = PASSO * 0.11
    t.align_x = "CENTER"; t.extrude = 0.004
    to = bpy.data.objects.new(f"n{k}", t); sc.collection.objects.link(to)
    to.location = (c * PASSO, -r * PASSO - PASSO * 0.42, 0.01); to.rotation_euler = (math.radians(90), 0, 0)
    t.materials.append(nero)
nr = math.ceil(len(FILE) / COL)
bpy.ops.mesh.primitive_plane_add(size=1, location=((COL - 1) * PASSO / 2, -(nr - 1) * PASSO / 2, 0))
pi = bpy.context.object; pi.scale = (COL * PASSO + 2, nr * PASSO + 2, 1)
mp = bpy.data.materials.new("fondo"); mp.use_nodes = True; mp.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.62, 0.6, 0.56, 1); pi.data.materials.append(mp)
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = int(os.environ.get("CAMPIONI", "48")); sc.cycles.use_denoising = True
PX = int(os.environ.get("PX", "1600")); sc.render.resolution_x = PX
_ang = math.atan(float(os.environ.get("ALZO", "0.45")))
LARGO = COL * PASSO; ALTO_V = nr * (PASSO * math.sin(_ang) + alto * math.cos(_ang)) + 0.45 * PASSO      # ingombro della vista
sc.render.resolution_y = int(PX * ALTO_V / LARGO)
sc.view_settings.view_transform = "AgX"
w = bpy.data.worlds.new("w"); w.use_nodes = True; w.node_tree.nodes["Background"].inputs[1].default_value = 0.6; sc.world = w
so = bpy.data.objects.new("sole", bpy.data.lights.new("sole", "SUN")); sc.collection.objects.link(so); so.data.energy = 3.5
so.rotation_euler = (math.radians(50), 0, math.radians(35))
cam = bpy.data.cameras.new("cam"); cam.type = "ORTHO"; co = bpy.data.objects.new("cam", cam); sc.collection.objects.link(co); sc.camera = co
centro = Vector(((COL - 1) * PASSO / 2, -(nr - 1) * PASSO / 2 - PASSO * 0.2, alto * 0.42))
d = Vector((0.0, -1.0, float(os.environ.get("ALZO", "0.45")))).normalized(); co.location = centro + d * 30   # camera dritta, di fronte
co.rotation_euler = (centro - co.location).to_track_quat("-Z", "Y").to_euler()
cam.ortho_scale = max(LARGO, ALTO_V) * 1.04
sc.render.filepath = FOTO; bpy.ops.render.render(write_still=True); print("GRIGLIA OK")
