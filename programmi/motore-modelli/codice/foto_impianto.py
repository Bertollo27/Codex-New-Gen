# Foto di controllo di un impianto dei mestieri (forgia, forno, bancone…): tre quarti dal davanti, luce calda di bottega.
# Uso: python3 foto_impianto.py FILE.blend FOTO.png [AZIMUT_gradi] [ALTEZZA_m]     (PX, CAMPIONI)   · thread degli impianti, 25/12
import bpy, sys, os, math, json
from mathutils import Vector
F, FOTO = sys.argv[-4] if len(sys.argv) > 4 and sys.argv[-4].endswith(".blend") else sys.argv[-2], None
a = [x for x in sys.argv[1:]]
i = next(k for k, x in enumerate(a) if x.endswith(".blend")); F, FOTO = a[i], a[i + 1]
AZ = float(a[i + 2]) if len(a) > i + 2 else 35.0; ALT = float(a[i + 3]) if len(a) > i + 3 else 1.9
bpy.ops.wm.open_mainfile(filepath=F); sc = bpy.context.scene
j = json.load(open(F[:-6] + ".json")); ag = j.get("aggancio", {}); ing = j["ingombro_m"]
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = int(os.environ.get("CAMPIONI", "40")); sc.cycles.use_denoising = True
PX = int(os.environ.get("PX", "1100")); sc.render.resolution_x = PX; sc.render.resolution_y = int(PX * 0.75)
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
w = bpy.data.worlds.new("w"); w.use_nodes = True; bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.6, 0.65, 0.75, 1); bg.inputs[1].default_value = 0.35; sc.world = w
sol = bpy.data.lights.new("sole", "SUN"); sol.energy = 3.2; sol.angle = math.radians(3); sol.color = (1.0, 0.9, 0.75)
so = bpy.data.objects.new("sole", sol); sc.collection.objects.link(so); so.rotation_euler = (math.radians(55), 0, math.radians(-30))
ri = bpy.data.lights.new("rip", "AREA"); ri.size = 4; ri.energy = 250
ro = bpy.data.objects.new("rip", ri); sc.collection.objects.link(ro); ro.location = (0, -4, 3); ro.rotation_euler = (math.radians(55), 0, 0)
# centro dell'inquadratura: dagli oggetti che non sono muri
pts = [o.matrix_world @ Vector(c) for o in sc.objects if o.type == "MESH" and not o.name.startswith(("muro", "pavimento")) for c in o.bound_box]
cx = sum(p.x for p in pts) / len(pts); cy = sum(p.y for p in pts) / len(pts)
lar = max(max(p.x for p in pts) - min(p.x for p in pts), 1.5)
cam = bpy.data.cameras.new("cam"); cam.lens = 28; co = bpy.data.objects.new("cam", cam); sc.collection.objects.link(co); sc.camera = co
d = 0.95 * lar + 1.6
if ag.get("vista_azimut") and len(a) <= i + 2: AZ = float(ag["vista_azimut"])          # dal lato dove stanno gli attrezzi
if (ag.get("macine") or {}).get("vista_azimut"): AZ = float(ag["macine"]["vista_azimut"])     # dove il davanti è chiuso da travi (cassa del mulino a vento)
az = math.radians(AZ)
g = Vector((cx, cy, 0.85))
if not os.environ.get("MIRA") and ag.get("focolare"):    # mira predefinita: il cuore dell'impianto scritto nell'aggancio
    fo = ag["focolare"]; os.environ["MIRA"] = f"{fo['x'] + 0.5},{fo['y'] - 0.1},0.9,{3.2 + 0.5 * max(0, ing[0] - 3.6)}"
if not os.environ.get("MIRA") and ag.get("banco"):       # banchi di mescita e di vendita: il centro del piano
    bc = ag["banco"]; os.environ["MIRA"] = f"{(bc['x0'] + bc['x1']) / 2},{(bc['y_fronte'] + bc['y_dietro']) / 2 + 0.4},{bc['altezza'] * 0.85},{3.4 + 0.5 * max(0, bc['x1'] - bc['x0'] - 2.4)}"
if not os.environ.get("MIRA") and ag.get("macine"):      # mulino: a metà fra le macine e gli ingranaggi sotto
    mc = ag["macine"]; os.environ["MIRA"] = f"{mc.get('x_vista', mc['x'])},{mc.get('y_vista', mc['y'] + 0.2)},{max(0.9, mc['base_z'] * 0.75)},{4.6 + 0.4 * max(0, ing[0] - 4.4) + mc.get('vista_in_piu', 0)}"
if not os.environ.get("MIRA") and ag.get("bocca"):       # forni: la bocca e quel che c'è attorno (madia, pale)
    bo = ag["bocca"]; os.environ["MIRA"] = f"{bo['x']},{bo['y'] - 0.3},{bo['altezza_piano'] * 0.9},{4.6 + 0.3 * max(0, ing[0] - 4.6)}"
if not os.environ.get("MIRA") and ag.get("tornio"):       # tornio del vasaio: la ruota e la bottega attorno
    to = ag["tornio"]; os.environ["MIRA"] = f"{to['x']},{to['y'] + 0.2},{to['testa_z'] * 0.8},4.8"
if not os.environ.get("MIRA") and ag.get("torchio"):      # torchio: il letto col carico, la vite e la tinozza davanti
    tc = ag["torchio"]; xm = tc["x"] + tc.get("leva", 0) * 0.3; os.environ["MIRA"] = f"{xm},{tc['y'] - 0.4},{tc['alto'] * 0.35},{3.0 + 0.5 * tc.get('leva', 0) + tc['lato']}"
if not os.environ.get("MIRA") and ag.get("carbonaia"):    # carbonaia nel bosco: il cumulo con l'aia attorno
    cb = ag["carbonaia"]; os.environ["MIRA"] = f"{cb['x']},{cb['y'] - 0.5},{cb['alta'] * 0.4},{5.0 + 1.4 * cb['raggio']}"
if not os.environ.get("MIRA") and ag.get("vasche"):       # conceria all'aperto: le vasche col cortile davanti
    vs = ag["vasche"]; os.environ["MIRA"] = f"{(vs['x0'] + vs['x1']) / 2},{(vs['y0'] + vs['y1']) / 2 - 0.8},0.2,{3.8 + 0.6 * max(vs['x1'] - vs['x0'], vs['y1'] - vs['y0'])}"
if not os.environ.get("MIRA") and ag.get("fornace"):      # fornace all'aperto: la bocca, la fornace e quel che c'è attorno
    fn = ag["fornace"]; os.environ["MIRA"] = f"{fn['x']},{fn['y'] - 0.6},{fn['cima_z'] * 0.45},{6.2 + 1.2 * max(0, fn['raggio'] - 1.0)}"
if not os.environ.get("MIRA") and ag.get("telaio"):      # telaio: il centro del telaio all'altezza del petto
    te = ag["telaio"]; os.environ["MIRA"] = f"{(te['x0'] + te['x1']) / 2},{(te['y_davanti'] + te['y_dietro']) / 2},{te.get('petto_z', 1.1) * 0.9},{4.4 + 0.5 * max(0, te['x1'] - te['x0'] - 1.6)}"
if os.environ.get("MIRA"):                     # MIRA="x,y,z,distanza": inquadratura da vicino
    mx, my, mz, d = map(float, os.environ["MIRA"].split(",")); g = Vector((mx, my, mz)); cx, cy = mx, my; co.location = Vector((cx + d * math.sin(az), cy - d * math.cos(az), ALT))
co.rotation_euler = (g - co.location).to_track_quat("-Z", "Y").to_euler()
sc.render.filepath = FOTO; bpy.ops.render.render(write_still=True); print("FOTO OK", FOTO)
