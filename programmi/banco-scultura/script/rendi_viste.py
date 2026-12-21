# Quattro viste di un corpo colorato per vertice (fronte, tre quarti, lato, retro) affiancate in una tavola.
# uso (col Blender del banco): rendi_viste.py uscita.png corpo.npz [viste]    npz: v, f, col (rgb 0-1 per vertice, facoltativo)
import bpy, numpy as np, math, sys, os, tempfile
from mathutils import Vector
out, fp = sys.argv[1], sys.argv[2]; viste = (sys.argv[3] if len(sys.argv) > 3 else 'fronte,tre,lato,retro').split(',')
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.samples = 20; sc.cycles.use_denoising = True
d = np.load(fp); v = d['v']; col = d['col'] if 'col' in d.files else np.full((len(v), 3), 0.8)
me = bpy.data.meshes.new('c'); me.from_pydata(v.tolist(), [], d['f'].tolist()); me.update()
for p in me.polygons: p.use_smooth = True
a = me.color_attributes.new('c', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.c_[col ** 2.2, np.ones(len(col))].astype(np.float32).ravel())
o = bpy.data.objects.new('c', me); sc.collection.objects.link(o)
m = bpy.data.materials.new('m'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
vc = nt.nodes.new('ShaderNodeVertexColor'); vc.layer_name = 'c'; nt.links.new(vc.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.45; me.materials.append(m)
bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, 0.002)); pv = bpy.context.object; pv.is_shadow_catcher = True; sc.render.film_transparent = True
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.95, 0.9, 0.8, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.9
bpy.ops.object.light_add(type='SUN', rotation=(math.radians(40), math.radians(-25), math.radians(-30))); bpy.context.object.data.energy = 3.0; bpy.context.object.data.angle = 0.2
cam = bpy.data.cameras.new('k'); cam.type = 'ORTHO'; co = bpy.data.objects.new('k', cam); sc.collection.objects.link(co); sc.camera = co
alt = v[:, 2].max(); larg = (v[:, 0].max() - v[:, 0].min())
sc.view_settings.view_transform = 'Standard'; sc.render.resolution_y = 900; sc.render.resolution_percentage = 100
# Ogni vista alta 900 px; si mettono in fila su un fondo carta con numpy e si salvano con Blender (niente PIL: il
# Python di Blender non l'ha).
FONDO = np.array([250, 243, 229, 255]) / 255
pezzi = []
for vi in viste:
    ang = dict(fronte=0, lato=90, retro=180, tre=35, latosx=-90)[vi]
    lw = larg * 1.1 if vi in ('fronte', 'retro', 'tre') else 0.6 * alt
    w = max(lw, 0.45 * alt); cam.ortho_scale = max(alt * 1.06, w)
    sc.render.resolution_x = max(1, round(900 * w / (alt * 1.06)))
    r = math.radians(ang); dd = Vector((math.sin(r), -math.cos(r), 0.05)).normalized() * 12
    co.location = Vector((0, 0, alt / 2)) + dd; co.rotation_euler = (-dd).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(tempfile.gettempdir(), f'_v_{vi}.png'); bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(sc.render.filepath); a = np.array(im.pixels[:], dtype=np.float32).reshape(im.size[1], im.size[0], 4)
    a = a[..., :3] * a[..., 3:] + FONDO[:3] * (1 - a[..., 3:])               # sopra la carta
    pezzi.append(a); bpy.data.images.remove(im)
H = max(p.shape[0] for p in pezzi); W = sum(p.shape[1] for p in pezzi)
tav = np.ones((H, W, 4), dtype=np.float32) * FONDO; x = 0
for p in pezzi: tav[:p.shape[0], x:x + p.shape[1], :3] = p; x += p.shape[1]
img = bpy.data.images.new('tavola', W, H); img.pixels.foreach_set(tav.astype(np.float32).ravel()); img.filepath_raw = out; img.file_format = 'PNG'; img.save()
