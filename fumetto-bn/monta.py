# Mette la texture a fumetto sul modello e salva un .blend pronto da aprire, poi rende alcune viste.
# Materiale senza luce (emissione della texture: la luce è già dipinta) + contorno a «guscio rovesciato»
# (Solidify con normali girate: si vede solo il bordo nero oltre la sagoma, anche nella vista di Blender).
# Uso: python3 monta.py modello.glb texture.png uscita.blend cartella_viste RES
import bpy, sys, math, mathutils
ARG = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]   # anche da blender.exe -b --python monta.py -- ...
glb, tex, blend, viste, RES = ARG[0], ARG[1], ARG[2], ARG[3], int(ARG[4])
bpy.ops.wm.read_factory_settings(use_empty=False)
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
bpy.ops.import_scene.gltf(filepath=glb)
sc = bpy.context.scene
ob = [o for o in sc.objects if o.type == 'MESH'][0]; ob.name = 'Bryvora fumetto'
bb = [ob.matrix_world @ mathutils.Vector(c) for c in ob.bound_box]; zmin = min(v.z for v in bb); ob.location.z -= zmin
H = max(v.z for v in bb) - zmin
# materiale china
img = bpy.data.images.load(tex); img.name = 'fumetto_bn'
m = bpy.data.materials.new('Fumetto bianco e nero'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission'); ti = nt.nodes.new('ShaderNodeTexImage')
ti.image = img; ti.location = (-400, 0); em.location = (-150, 0)
nt.links.new(ti.outputs[0], em.inputs[0]); nt.links.new(em.outputs[0], out.inputs[0])
# contorno
c = bpy.data.materials.new('Contorno china'); c.use_nodes = True; c.use_backface_culling = True; nt = c.node_tree; nt.nodes.clear()
o2 = nt.nodes.new('ShaderNodeOutputMaterial'); e2 = nt.nodes.new('ShaderNodeEmission'); e2.inputs[0].default_value = (0.004, 0.004, 0.005, 1)
tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader'); g = nt.nodes.new('ShaderNodeNewGeometry')
nt.links.new(g.outputs['Backfacing'], mx.inputs[0]); nt.links.new(e2.outputs[0], mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], o2.inputs[0])
ob.data.materials.clear(); ob.data.materials.append(m); ob.data.materials.append(c)
sol = ob.modifiers.new('Contorno', 'SOLIDIFY'); sol.thickness = -0.007 * H / 1.9; sol.use_flip_normals = True; sol.material_offset = 1; sol.use_rim = False
# luce e mondo: nessuna luce serve; fondo color carta
w = bpy.data.worlds.new('carta'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.92, 0.91, 0.86, 1)
sc.view_settings.view_transform = 'Standard'
# camera
cam = bpy.data.cameras.new('cam'); cam.type = 'ORTHO'; cam.ortho_scale = H * 1.12
co = bpy.data.objects.new('Camera', cam); sc.collection.objects.link(co); sc.camera = co
def punta(az, el):
    t = math.radians(az); e = math.radians(el)
    co.location = (10 * math.sin(t) * math.cos(e), -10 * math.cos(t) * math.cos(e), H / 2 + 10 * math.sin(e))
    co.rotation_euler = (math.radians(90) - e, 0, t)
punta(30, 15)
# vista di Blender: anteprima materiali, guardando dalla camera
for scr in bpy.data.screens:
    for a in scr.areas:
        if a.type == 'VIEW_3D':
            for s in a.spaces:
                if s.type == 'VIEW_3D':
                    s.shading.type = 'MATERIAL'; s.region_3d.view_perspective = 'CAMERA'
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=blend, compress=True)
print('salvato', blend)
if RES > 0:
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 16; sc.cycles.use_denoising = False
    sc.render.resolution_x = sc.render.resolution_y = RES; sc.render.film_transparent = False
    for nome, az, el in [('tre-quarti', 30, 15), ('fianco', -70, 10), ('dietro', 200, 15)]:
        punta(az, el); sc.render.filepath = f'{viste}/{nome}.png'; bpy.ops.render.render(write_still=True); print('vista', nome)
