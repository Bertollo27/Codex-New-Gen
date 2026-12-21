# IL CONVERTITORE DEL BANCO: apre un file 3D con Blender e lo salva nel nostro formato, .glb (modificatori applicati).
# Uso (lo lancia il banco): blender --background --factory-startup --python avvio_blender.py -- converti.py <origine> <destinazione.glb>
import bpy, os, sys

origine, destinazione = sys.argv[1], sys.argv[2]
e = os.path.splitext(origine)[1].lower()
if e == '.blend':
    bpy.ops.wm.open_mainfile(filepath=origine, load_ui=False)
else:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    apri = {
        '.gltf': lambda f: bpy.ops.import_scene.gltf(filepath=f),
        '.glb': lambda f: bpy.ops.import_scene.gltf(filepath=f),
        '.obj': lambda f: bpy.ops.wm.obj_import(filepath=f),
        '.stl': lambda f: bpy.ops.wm.stl_import(filepath=f),
        '.ply': lambda f: bpy.ops.wm.ply_import(filepath=f),
        '.fbx': lambda f: bpy.ops.import_scene.fbx(filepath=f),
        '.dae': lambda f: bpy.ops.wm.collada_import(filepath=f),
        '.abc': lambda f: bpy.ops.wm.alembic_import(filepath=f),
        '.usd': lambda f: bpy.ops.wm.usd_import(filepath=f),
        '.usda': lambda f: bpy.ops.wm.usd_import(filepath=f),
        '.usdc': lambda f: bpy.ops.wm.usd_import(filepath=f),
        '.usdz': lambda f: bpy.ops.wm.usd_import(filepath=f),
    }
    if e not in apri:
        sys.exit(f'errore: formato non previsto {e}')
    apri[e](origine)

maglie = [o for o in bpy.context.scene.objects if o.type in ('MESH', 'CURVE', 'SURFACE', 'META', 'FONT')]
if not maglie:
    sys.exit('errore: nel file non ci sono forme da convertire')
bpy.ops.export_scene.gltf(filepath=destinazione, export_format='GLB', export_apply=True, use_selection=False)
# Blender aggiunge .glb se il nome non finisce così: il banco vuole esattamente il nome che ha chiesto
if not os.path.exists(destinazione) and os.path.exists(destinazione + '.glb'):
    os.replace(destinazione + '.glb', destinazione)
print('convertito', origine, '->', destinazione, len(maglie), 'oggetti')
