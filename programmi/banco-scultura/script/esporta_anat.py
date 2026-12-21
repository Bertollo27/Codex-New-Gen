# esporta il modello anatomico in .glb: un oggetto per muscolo (nome italiano + lato), materiali per gruppo, il corpo sotto
import bpy, numpy as np, sys
src, dst = sys.argv[1], sys.argv[2]; scelta = sys.argv[3]   # destro | sinistro | fondo
d = np.load(src); bpy.ops.wm.read_factory_settings(use_empty=True)
mats = {}
def mat(nome, rgb):
    if nome in mats: return mats[nome]
    m = bpy.data.materials.new(nome); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = 0.5; mats[nome] = m; return m
hx = lambda c: tuple((int(c[i:i + 2], 16) / 255) ** 2.2 for i in (1, 3, 5))
coll = bpy.data.collections.new('Muscoli'); bpy.context.scene.collection.children.link(coll)
grs = sorted(set(d['gruppi']))
for i, (n, g) in enumerate(zip(d['nomi'], d['gruppi'])):
    if scelta == 'fondo' or not str(n).endswith(scelta): continue
    me = bpy.data.meshes.new(str(n)); me.from_pydata(d[f'v{i}'].tolist(), [], d[f'f{i}'].tolist()); me.update()
    for p in me.polygons: p.use_smooth = True
    if g in ('tend', 'osso'): m = mat('Tendine e osso', hx('#efe6d2'))
    elif g == 'pelle': m = mat('Pelle (mani e piedi)', hx('#e2c6a8'))
    elif g == 'seno': m = mat('Seno (ghiandola e grasso)', hx('#f2d27a'))
    else: m = mat('Muscolo ' + ('A' if grs.index(g) % 2 == 0 else 'B'), hx('#b8473f') if grs.index(g) % 2 == 0 else hx('#9c3c35'))
    me.materials.append(m); o = bpy.data.objects.new(str(n), me); coll.objects.link(o)
if scelta == 'fondo':
  me = bpy.data.meshes.new('Corpo sotto i muscoli'); me.from_pydata(d['fondo_v'].tolist(), [], d['fondo_f'].tolist()); me.update()
  for p in me.polygons: p.use_smooth = True
  me.materials.append(mat('Fondo', hx('#5a2a26'))); o = bpy.data.objects.new('Corpo sotto i muscoli', me); bpy.context.scene.collection.objects.link(o)
bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB', export_apply=True, export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=6)
print('ok', len(d['nomi']))
