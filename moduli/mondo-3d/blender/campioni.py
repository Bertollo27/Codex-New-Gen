# I CAMPIONI di un materiale della libreria (livello 2 del riconoscimento automatico, Nico 15/12/2026).
# La lancia il back del modulo: blender -b --factory-startup -P campioni.py -- <lavoro.json>
# Il lavoro porta la ricetta e, per ogni valore, la combinazione valida più vicina alla base che lo contiene.
# Per ognuno: un quadrato di 3 m cotto con la camera dei luoghi (ortografica, 80°, sole da sud-ovest), 100 px/m, e
# l'altezza del rilievo letta come luce pura. Poi il confronto con la base: quanto cambiano rilievo e colore (0-1).
# Escono <asse>-<valore>.png, base.png e analisi.json. Gira con Blender 4.5 LTS e 5.x.

import bpy, importlib, json, math, os, sys
import numpy as np
from mathutils import Matrix, Vector

LAVORO = json.load(open(sys.argv[sys.argv.index('--') + 1], encoding='utf-8'))
USCITA = LAVORO['uscita']
LATO = 300
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'materiali'))
ricetta = importlib.import_module(LAVORO['ricetta'])

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
bpy.ops.mesh.primitive_plane_add(size=3)
piano = bpy.context.object
e = math.radians(80)
cam = bpy.data.cameras.new('camera'); cam.type = 'ORTHO'; cam.ortho_scale = 3.0
co = bpy.data.objects.new('camera', cam); sc.collection.objects.link(co); sc.camera = co
d = Vector((0, math.cos(e), -math.sin(e))); u = Vector((0, math.sin(e), math.cos(e))); r = Vector((1, 0, 0)); p = -d * 10
co.matrix_world = Matrix(((r.x, u.x, -d.x, p.x), (r.y, u.y, -d.y, p.y), (r.z, u.z, -d.z, p.z), (0, 0, 0, 1)))
sole = bpy.data.objects.new('sole', bpy.data.lights.new('sole', 'SUN')); sole.data.energy = 3.5
a, z = math.radians(50), math.radians(225)
sole.rotation_euler = (-Vector((math.cos(a) * math.sin(z), math.cos(a) * math.cos(z), math.sin(a)))).to_track_quat('-Z', 'Y').to_euler()
sc.collection.objects.link(sole)
w = bpy.data.worlds.new('cielo'); sc.world = w
if w.node_tree is None: w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.78, 0.82, 0.9, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.7
sc.render.engine = 'CYCLES'; sc.render.resolution_x = sc.render.resolution_y = LATO
# la scheda video se Cycles la trova (come nella cottura), se no il processore
try:
    pref = bpy.context.preferences.addons['cycles'].preferences
    for tipo in ('OPTIX', 'CUDA', 'HIP', 'ONEAPI', 'METAL'):
        try:
            pref.compute_device_type = tipo
            pref.get_devices()
            if any(d.type == tipo for d in pref.devices):
                for d in pref.devices: d.use = d.type == tipo
                sc.cycles.device = 'GPU'
                print('[campioni] dispositivo', tipo, flush=True)
                break
        except Exception:
            continue
except Exception as x:
    print('[campioni] scheda video non usata:', x, flush=True)
sc.view_settings.view_transform = 'Standard'

def foto(file, campioni, filtro):
    sc.cycles.samples = campioni; sc.cycles.use_denoising = filtro
    sc.cycles.pixel_filter_type = 'BLACKMAN_HARRIS' if filtro else 'BOX'
    sc.render.filepath = file
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(file)
    pix = np.empty(LATO * LATO * 4, np.float32); img.pixels.foreach_get(pix)
    bpy.data.images.remove(img)
    return pix.reshape(LATO, LATO, 4)

def campione(c):
    m = ricetta.crea(c['combinazione'], c['valori'])
    piano.data.materials.clear(); piano.data.materials.append(m)
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_depth = '8'
    sole.hide_render = False
    colore = foto(f"{USCITA}/{c['file']}", 24, True)[..., :3]
    # il rilievo come luce pura: l'altezza che la ricetta manda all'uscita AOV «rilievo»
    nt = m.node_tree
    aov = next(n for n in nt.nodes if n.bl_idname == 'ShaderNodeOutputAOV')
    out = next(n for n in nt.nodes if n.bl_idname == 'ShaderNodeOutputMaterial')
    em = nt.nodes.new('ShaderNodeEmission')
    nt.links.new(aov.inputs['Value'].links[0].from_socket, em.inputs['Color']); nt.links.new(em.outputs[0], out.inputs[0])
    sole.hide_render = True
    sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.image_settings.color_depth = '32'
    alt = foto(f'{USCITA}/rilievo.exr', 1, False)[..., 0]
    os.remove(f'{USCITA}/rilievo.exr')
    bpy.data.materials.remove(m)
    return colore, alt

uscita = []
base = None
for c in LAVORO['campioni']:
    c['file'] = ('base' if not c['asse'] else f"{c['asse']}-{c['valore']}").replace(' ', '-') + '.png'
    colore, alt = campione(c)
    if base is None: base = (colore, alt, max(1e-3, float(np.percentile(alt, 95) - np.percentile(alt, 5))))
    voce = {k: c[k] for k in ('asse', 'valore', 'combinazione', 'file')}
    if c['asse']:
        voce['colore'] = round(float(np.abs(colore - base[0]).mean()), 4)
        voce['rilievo'] = round(float(np.abs(alt - base[1]).mean()) / base[2], 4)
    uscita.append(voce)
    print('[campioni]', voce, flush=True)
json.dump({'ricetta': LAVORO['ricetta'], 'campioni': uscita}, open(f'{USCITA}/analisi.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
