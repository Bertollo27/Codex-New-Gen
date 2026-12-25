# Foto di controllo di un annesso (solo per vedere): python3 annesso_foto.py FILE.blend FOTO.png  (PX, CAMPIONI, VISTA=tre_quarti|fronte|alto)
import bpy, sys, os, math
from mathutils import Vector
BL, FOTO = sys.argv[-2], sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=BL); sc = bpy.context.scene
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = int(os.environ.get("CAMPIONI", "24")); sc.cycles.use_denoising = True
PX = int(os.environ.get("PX", "1000")); sc.render.resolution_x = PX; sc.render.resolution_y = int(PX * 0.75)
sc.view_settings.view_transform = "AgX"
w = bpy.data.worlds.new("w"); w.use_nodes = True; bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.6, 0.7, 0.85, 1); bg.inputs[1].default_value = 0.9; sc.world = w
sol = bpy.data.lights.new("sole", "SUN"); sol.energy = 3.5; sol.angle = math.radians(3); sol.color = (1.0, 0.92, 0.8)
so = bpy.data.objects.new("sole", sol); sc.collection.objects.link(so); so.rotation_euler = (math.radians(50), 0, math.radians(-35))
ogg = [o for o in sc.objects if o.type == "MESH" and "suolo" not in o.name]
pts = [o.matrix_world @ Vector(c) for o in ogg for c in o.bound_box]
lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))); hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
c = (lo + hi) / 2; r = (hi - lo).length / 2
cam = bpy.data.cameras.new("cam"); cam.lens = 40; co = bpy.data.objects.new("cam", cam); sc.collection.objects.link(co); sc.camera = co
v = os.environ.get("VISTA", "tre_quarti")
d = {"tre_quarti": Vector((-0.75, -1.0, 0.55)), "fronte": Vector((0, -1, 0.25)), "alto": Vector((-0.3, -0.5, 1.2)), "retro": Vector((0.8, 1.0, 0.5))}[v].normalized()
co.location = c + d * r * 2.6; co.rotation_euler = (c - co.location).to_track_quat("-Z", "Y").to_euler()
sc.render.filepath = FOTO; bpy.ops.render.render(write_still=True); print("FOTO OK")
