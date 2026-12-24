# Foto di una scena composta (angolo): camera dentro la stanza come stanza.py, luce di finestra. Solo per vedere, il banco non la usa.
# Uso: python3 foto_scena.py CARTELLA_SCENA FOTO.png   (PX, CAMPIONI)
import bpy, sys, os, json, math
from mathutils import Vector
CART, FOTO = sys.argv[-2], sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=os.path.join(CART, "angolo.blend")); sc = bpy.context.scene
j = json.load(open(os.path.join(CART, "angolo.json"))); st = json.load(open(os.path.join(CART, "pezzi", "01-stanza", "stanza.json")))
X0, X1 = st["stanza"]["x"]; Y0, Y1 = st["stanza"]["y"]; TX, TY, _ = st["tavolo"]["posa"]
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = int(os.environ.get("CAMPIONI", "48")); sc.cycles.use_denoising = True
PX = int(os.environ.get("PX", "1200")); sc.render.resolution_x = PX; sc.render.resolution_y = int(PX * 0.75)
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
w = bpy.data.worlds.new("w"); w.use_nodes = True; bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.55, 0.62, 0.75, 1); bg.inputs[1].default_value = 0.15; sc.world = w
fin = bpy.data.lights.new("finestra", "AREA"); fin.shape = "RECTANGLE"; fin.size = 1.0; fin.size_y = 1.3; fin.energy = 600; fin.color = (1.0, 0.88, 0.72)
fo = bpy.data.objects.new("finestra", fin); sc.collection.objects.link(fo); fo.location = (X1 - 0.4, (Y0 + Y1) / 2, 1.55); fo.rotation_euler = (0, math.radians(-75), 0)
sol = bpy.data.lights.new("sole", "SUN"); sol.energy = 4.0; sol.angle = math.radians(2); sol.color = (1.0, 0.85, 0.65)
so = bpy.data.objects.new("sole", sol); sc.collection.objects.link(so); so.rotation_euler = (math.radians(62), 0, math.radians(68))
ri = bpy.data.lights.new("riempimento", "AREA"); ri.size = 3; ri.energy = 60
ro = bpy.data.objects.new("riempimento", ri); sc.collection.objects.link(ro); ro.location = ((X0 + X1) / 2, Y0 + 0.3, 2.1); ro.rotation_euler = (math.radians(60), 0, 0)
cam = bpy.data.cameras.new("cam"); cam.lens = 24; co = bpy.data.objects.new("cam", cam); sc.collection.objects.link(co); sc.camera = co
gx, gy = (X0 + 0.25 + TX) / 2 + 0.15, (Y1 - 0.25 + TY) / 2
d = Vector((min(gx + 1.9, X1 - 0.2), max(gy - 2.3, Y0 + 0.2), 1.6)); g = Vector((gx, gy, 0.55))
co.location = d; co.rotation_euler = (g - d).to_track_quat("-Z", "Y").to_euler()
sc.render.filepath = FOTO; bpy.ops.render.render(write_still=True); print("FOTO OK")
