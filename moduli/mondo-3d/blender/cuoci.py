# LA COTTURA del modulo Mondo 3D (grado 2): dal progetto grezzo a immagini precise, con la camera del livello.
# La lancia il back del modulo: blender -b --factory-startup -P cuoci.py -- <lavoro.json>
# Il lavoro (scritto dal back) porta forme, colori, materiale della libreria, strato di ognuna, inclinazione, pixel per metro e cartella d'uscita.
# Escono: colore.png (le forme sotto il tetto), tetto.png (lo strato dei tetti, se c'è), forme.png e profondita.png
# (maschere a 16 bit: id della forma e profondità lungo lo sguardo) e dati.json (camera, legenda, formule).
# Gira con Blender 4.5 LTS e 5.x. Camera come nelle BM costruite in 3D: ortografica, rivolta a nord, inclinata sul terreno.

import bpy, bmesh, importlib, json, math, os, struct, sys, time, zlib
import numpy as np
from mathutils import Euler, Matrix, Vector

t0 = time.time()
LAVORO = json.load(open(sys.argv[sys.argv.index('--') + 1], encoding='utf-8'))
USCITA = LAVORO['uscita']
def di(*x): print('[cottura]', *x, flush=True)
def nodi(x):
    # Blender 4.5 vuole use_nodes acceso; in 5.x i nodi ci sono già e use_nodes è in via di sparizione
    if x.node_tree is None: x.use_nodes = True

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

# ---------- le forme base, misure unitarie centrate come nel visore della pagina ----------
def unitaria(bm):
    xs = [v.co for v in bm.verts]
    lo = Vector((min(c.x for c in xs), min(c.y for c in xs), min(c.z for c in xs)))
    hi = Vector((max(c.x for c in xs), max(c.y for c in xs), max(c.z for c in xs)))
    for v in bm.verts:
        for i in range(3):
            v.co[i] = (v.co[i] - (lo[i] + hi[i]) / 2) / ((hi[i] - lo[i]) or 1)

def maglia(primitiva):
    bm = bmesh.new()
    if primitiva == 'blocco': bmesh.ops.create_cube(bm, size=1)
    elif primitiva == 'piano': bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=1)
    elif primitiva == 'cilindro': bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=0.5, radius2=0.5, depth=1)
    elif primitiva == 'cono': bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=0.5, radius2=0, depth=1)
    elif primitiva == 'sfera': bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=12, radius=0.5)
    else: raise ValueError(primitiva)
    unitaria(bm)
    return chiudi_maglia(bm, primitiva, primitiva in ('sfera', 'cilindro', 'cono'))

def curvo(angolo, ri):
    """Il muro curvo: tratto di anello attorno al centro (raggio esterno 0,5, interno ri), da 0 ad «angolo» gradi."""
    bm = bmesh.new()
    S, A = max(2, math.ceil(angolo / 7.5)), math.radians(angolo)
    giro = S if angolo < 360 else S - 1
    anelli = [[bm.verts.new((math.cos(A * i / S) * r, math.sin(A * i / S) * r, z)) for r, z in ((0.5, -0.5), (0.5, 0.5), (ri, 0.5), (ri, -0.5))] for i in range(giro + 1)]
    for i in range(S):
        a, b = anelli[i], anelli[(i + 1) % len(anelli)]
        for k in range(4): bm.faces.new((a[k], b[k], b[(k + 1) % 4], a[(k + 1) % 4]))
    if angolo < 360:
        bm.faces.new(anelli[0]); bm.faces.new(list(reversed(anelli[-1])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return chiudi_maglia(bm, f'curvo {angolo} {ri}', False)

def chiudi_maglia(bm, nome, liscia):
    me = bpy.data.meshes.new(nome)
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = liscia
    return me

MAGLIE, COLORI = {}, {}
def materiale(colore):
    if colore not in COLORI:
        m = bpy.data.materials.new(colore)
        nodi(m)
        b = m.node_tree.nodes.get('Principled BSDF')
        c = [int(colore[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        b.inputs['Base Color'].default_value = (*[x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c], 1)
        b.inputs['Roughness'].default_value = 0.9
        COLORI[colore] = m
    return COLORI[colore]

# i materiali della libreria: la ricetta procedurale della combinazione che il back ha scelto (una per combinazione e seme)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'materiali'))
LIBRERIA = {}
def dalla_libreria(m):
    k = (m['combinazione'], m['seme'])
    if k not in LIBRERIA: LIBRERIA[k] = importlib.import_module(m['ricetta']).crea(f"{m['combinazione']}/{m['seme']}", m['valori'], m['seme'])
    return LIBRERIA[k]

# le sagome degli oggetti: la ricetta monta i pezzi in metri dentro l'ingombro, poi ogni pezzo diventa un oggetto in
# misura unitaria scalato alle sue misure (come le forme base, così nodi.coordinate segue il pezzo) e messo nel mondo
# con la posizione e la rotazione della forma
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'oggetti'))
def sagoma(f):
    s = f['sagoma']; L, P, A = f['dim']
    piede = Matrix.Translation(Vector(f['pos']) - Vector((0, 0, A / 2))) @ Euler([math.radians(a) for a in f['rot']], 'XYZ').to_matrix().to_4x4()
    for i, p in enumerate(importlib.import_module(s['ricetta']).crea(s['valori'], L, P, A, s['seme'])):
        xs = [v.co.copy() for v in p.bm.verts]
        lo = Vector([min(c[k] for c in xs) for k in range(3)]); hi = Vector([max(c[k] for c in xs) for k in range(3)])
        cen, d = (lo + hi) / 2, [max(hi[k] - lo[k], 0.0005) for k in range(3)]
        for v in p.bm.verts: v.co = Vector([(v.co[k] - cen[k]) / d[k] for k in range(3)])
        me = chiudi_maglia(p.bm, f"{f['codice']} {i}", p.tondo or p.morbido)
        o = bpy.data.objects.new(f"{f['codice']} {i}", me); sc.collection.objects.link(o)
        o.matrix_world = piede @ Matrix.Translation(cen) @ Matrix.Diagonal((*d, 1))
        if p.morbido: m = o.modifiers.new('morbido', 'SUBSURF'); m.levels = m.render_levels = 1
        o['ng_ruolo'], o['ng_oggetto'], o['ng_dim'], o['ng_tondo'] = p.ruolo, 1.0, d, 1.0 if p.tondo else 0.0
        OGGETTI.append((o, f))

OGGETTI = []   # (oggetto, forma)
for f in LAVORO['forme']:
    if f.get('sagoma'): sagoma(f); continue
    c = f.get('curva')
    k = ('curvo', c['angolo'], round(0.5 - c['spessore'] / f['dim'][0], 4)) if c else f['primitiva']
    if k not in MAGLIE: MAGLIE[k] = curvo(*k[1:]) if c else maglia(k)
    o = bpy.data.objects.new(f['codice'], MAGLIE[k])
    sc.collection.objects.link(o)
    o.location = f['pos']
    o.rotation_mode = 'XYZ'
    o.rotation_euler = [math.radians(a) for a in f['rot']]
    o.scale = (f['dim'][0], f['dim'][1], 1 if f['primitiva'] == 'piano' else f['dim'][2])
    if f.get('taglio') and not f['rot'][0] and not f['rot'][1]:   # muro tagliato a 2,2 m dal piede: resta il piede
        o.scale[2] = f['taglio']; o.location[2] = f['pos'][2] - f['dim'][2] / 2 + f['taglio'] / 2
        o['ng_taglio'], o['ng_dim'] = 1.0, [float(f['dim'][0]), float(f['dim'][1]), float(f['taglio'])]
    if c:   # il muro curvo: misure e spessore in metri per le coordinate lungo la curva e per la sezione
        o['ng_curvo'], o['ng_dim'] = float(c['spessore']), [float(f['dim'][0]), float(f['dim'][1]), float(f.get('taglio') or f['dim'][2])]
    OGGETTI.append((o, f))
# ogni oggetto il suo materiale (la maglia è condivisa): il materiale va sull'oggetto, non sulla maglia
for o, f in OGGETTI:
    if not o.data.materials: o.data.materials.append(None)
    o.material_slots[0].link = 'OBJECT'
    ruolo = o.get('ng_ruolo', 'principale')
    if ruolo != 'principale':   # un pezzo della sagoma con il suo materiale (la stoffa dei cuscini)
        parte = f['sagoma']['parti'][ruolo]
        o.material_slots[0].material = dalla_libreria(parte['materiale']) if parte.get('materiale') else materiale(parte['colore'])
    else: o.material_slots[0].material = dalla_libreria(f['materiale']) if f.get('materiale') else materiale(f['colore'])
    if f.get('materiale', {}).get('oggetto') and not f.get('sagoma'):   # sugli oggetti il disegno segue il pezzo (nodi.coordinate)
        o['ng_oggetto'], o['ng_dim'] = 1.0, [float(x) for x in f['dim']]
        o['ng_tondo'] = 1.0 if f['primitiva'] in ('cilindro', 'cono', 'sfera') else 0.0
bpy.context.view_layer.update()

# ---------- la camera del livello ----------
e = math.radians(LAVORO['inclinazione'])
DESTRA, SU, AVANTI = Vector((1, 0, 0)), Vector((0, math.sin(e), math.cos(e))), Vector((0, math.cos(e), -math.sin(e)))
punti = [o.matrix_world @ Vector(c) for o, _ in OGGETTI for c in o.bound_box]
px = [p.dot(DESTRA) for p in punti]; py = [p.dot(SU) for p in punti]; pd = [p.dot(AVANTI) for p in punti]
margine = LAVORO.get('margine', 0.0)
x0, x1, y0, y1 = min(px) - margine, max(px) + margine, min(py) - margine, max(py) + margine
dmin, dmax = min(pd), max(pd)
pxm = LAVORO['pxm']
if max(x1 - x0, y1 - y0) * pxm > LAVORO['lato_max']:
    pxm = LAVORO['lato_max'] / max(x1 - x0, y1 - y0)
W, H = max(1, round((x1 - x0) * pxm)), max(1, round((y1 - y0) * pxm))
larg, alt = W / pxm, H / pxm                          # metri esatti dell'immagine
cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
x0, y1 = cx - larg / 2, cy + alt / 2
distanza = (dmax - dmin) + 1
cam = bpy.data.cameras.new('camera'); cam.type = 'ORTHO'; cam.ortho_scale = max(larg, alt); cam.sensor_fit = 'AUTO'
cam.clip_start = 0.5; cam.clip_end = distanza + 1
co = bpy.data.objects.new('camera', cam); sc.collection.objects.link(co); sc.camera = co
centro = DESTRA * cx + SU * cy + AVANTI * (dmin - 1)
co.matrix_world = Matrix((
    (DESTRA.x, SU.x, -AVANTI.x, centro.x), (DESTRA.y, SU.y, -AVANTI.y, centro.y),
    (DESTRA.z, SU.z, -AVANTI.z, centro.z), (0, 0, 0, 1)))
r = sc.render
r.resolution_x, r.resolution_y, r.resolution_percentage = W, H, 100
di(f'camera {LAVORO["inclinazione"]}°, {W}×{H} px, {pxm:g} px/m')

# ---------- luce: sole da sud-ovest alto 50°, cielo morbido ----------
alto = math.radians(LAVORO.get('sole_altezza', 50)); az = math.radians(225)
verso_sole = Vector((math.cos(alto) * math.sin(az), math.cos(alto) * math.cos(az), math.sin(alto)))
sole = bpy.data.objects.new('sole', bpy.data.lights.new('sole', 'SUN'))
sole.data.energy = 3.5; sole.data.angle = math.radians(2)
sole.rotation_euler = (-verso_sole).to_track_quat('-Z', 'Y').to_euler()
sc.collection.objects.link(sole)
mondo = bpy.data.worlds.new('cielo'); nodi(mondo); sc.world = mondo
sfondo = mondo.node_tree.nodes['Background']
sfondo.inputs[0].default_value = (0.78, 0.82, 0.9, 1); sfondo.inputs[1].default_value = 0.7

# ---------- motore: Cycles, sulla scheda video se c'è ----------
sc.render.engine = 'CYCLES'
dispositivo = 'CPU'
if LAVORO.get('scheda_video', True):
    try:
        pref = bpy.context.preferences.addons['cycles'].preferences
        for tipo in ('OPTIX', 'CUDA', 'HIP', 'ONEAPI', 'METAL'):
            try:
                pref.compute_device_type = tipo
                pref.get_devices()
                gpu = [d for d in pref.devices if d.type == tipo]
                if gpu:
                    for d in pref.devices: d.use = d.type == tipo
                    sc.cycles.device = 'GPU'; dispositivo = f'{tipo} {gpu[0].name}'
                    break
            except Exception:
                continue
    except Exception as x:
        di('scheda video non usata:', x)
di('dispositivo', dispositivo)
sc.view_settings.view_transform = 'Standard'
r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA'; r.image_settings.color_depth = '8'
r.film_transparent = True

def mostra(strato):
    for o, f in OGGETTI: o.hide_render = f['strato'] != strato

def foto(nome, campioni):
    sc.cycles.samples = campioni
    r.filepath = f'{USCITA}/{nome}'
    t = time.time()
    bpy.ops.render.render(write_still=True)
    di(f'{nome} in {time.time() - t:.1f} s')

strati = ['colore']
sc.cycles.use_denoising = True
mostra('base'); foto('colore.png', LAVORO['campioni'])
if any(f['strato'] == 'tetto' for _, f in OGGETTI):
    mostra('tetto'); foto('tetto.png', LAVORO['campioni']); strati.append('tetto')

# ---------- le maschere: ogni forma diventa luce pura (profondità, id) e si legge il valore esatto ----------
for o, f in OGGETTI:
    m = bpy.data.materials.new('dato'); nodi(m)
    nt = m.node_tree; nt.nodes.clear()
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    dot = nt.nodes.new('ShaderNodeVectorMath'); dot.operation = 'DOT_PRODUCT'; dot.inputs[1].default_value = AVANTI
    xyz = nt.nodes.new('ShaderNodeCombineXYZ'); xyz.inputs[1].default_value = f['id']; xyz.inputs[2].default_value = 1
    em = nt.nodes.new('ShaderNodeEmission'); out = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(geo.outputs['Position'], dot.inputs[0]); nt.links.new(dot.outputs['Value'], xyz.inputs[0])
    nt.links.new(xyz.outputs[0], em.inputs['Color']); nt.links.new(em.outputs[0], out.inputs[0])
    o.material_slots[0].material = m
sfondo.inputs[1].default_value = 0
sole.hide_render = True
sc.cycles.use_denoising = False
sc.cycles.max_bounces = 0
sc.cycles.pixel_filter_type = 'BOX'; sc.cycles.filter_width = 0.01
sc.cycles.seed = 0
r.film_transparent = False
r.image_settings.file_format = 'OPEN_EXR'; r.image_settings.color_mode = 'RGB'; r.image_settings.color_depth = '32'
mostra('base'); foto('dati.exr', 1)
img = bpy.data.images.load(f'{USCITA}/dati.exr')
pix = np.empty(W * H * 4, np.float32)
img.pixels.foreach_get(pix)
pix = pix.reshape(H, W, 4)[::-1]          # Blender tiene le righe dal basso

# PNG in scala di grigi a 16 bit, scritto a mano (dentro Blender c'è numpy ma non librerie d'immagini)
def png16(nome, a):
    righe = np.zeros((H, W * 2 + 1), np.uint8)
    righe[:, 1:] = a.astype('>u2').view(np.uint8).reshape(H, W * 2)
    blocco = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    with open(f'{USCITA}/{nome}', 'wb') as fp:
        fp.write(b'\x89PNG\r\n\x1a\n' + blocco(b'IHDR', struct.pack('>IIBBBBB', W, H, 16, 0, 0, 0, 0))
                 + blocco(b'IDAT', zlib.compress(righe.tobytes(), 6)) + blocco(b'IEND', b''))

passo = max(0.01, (dmax - dmin) / 65000)
ids = np.rint(pix[..., 1]).astype(np.int64)
pieno = ids > 0
prof = np.where(pieno, np.clip(np.rint((pix[..., 0] - dmin) / passo) + 1, 1, 65535), 0)
png16('forme.png', np.where(pieno, ids, 0)); png16('profondita.png', prof)
bpy.data.images.remove(img)
os.remove(f'{USCITA}/dati.exr')

json.dump({
    'inclinazione': LAVORO['inclinazione'], 'pxm': pxm, 'larghezza': W, 'altezza': H, 'strati': strati, 'dispositivo': dispositivo,
    'camera': {'destra': list(DESTRA), 'su': list(SU), 'avanti': list(AVANTI), 'x0': x0, 'y1': y1},
    'formule': 'colonna = (P·destra − x0)·pxm; riga = (y1 − P·su)·pxm; profondità = P·avanti (metri). '
               'profondita.png: 0 = vuoto, altrimenti da + (valore − 1)·passo. forme.png: 0 = vuoto, altrimenti id della legenda.',
    'profondita': {'da': dmin, 'passo': passo},
    'legenda': [{'id': f['id'], 'codice': f['codice'], 'nome': f['nome']} for _, f in OGGETTI],
    'secondi': round(time.time() - t0, 1),
}, open(f'{USCITA}/dati.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
di(f'fatto in {time.time() - t0:.1f} s')
