# Angolo di stanza a regole (libreria di regole, 24/12): stesso script, seme diverso -> angolo diverso ma credibile.
# Dal seme: misure della stanza e dei muri, porta, posto del tavolo e delle sedie; da lì il CONTESTO dei segni:
#   passaggio consumato dalla porta al posto a tavola, lato dei mobili verso il passaggio, sporco lungo i muri.
# Regole: regole/stanza.json (+ E2231 dagli studi sul reale), regole/tavolo.json, regole/sedia.json, cursori in regole/cursori.json.
# Uso: python3 stanza.py SEME CARTELLA_USCITA      (CURSORI='{"usura":1,"eta":1,"asimmetria":1}')
import time; _T0 = time.time(); TEMPI = {}
def _segna(fase): TEMPI[fase] = round(time.time() - _T0, 2)     # secondi dall'avvio a fine fase (registro «tempi» di stanza.json)
import bpy, math, sys, os, json
import numpy as np
from scipy.spatial import cKDTree
import subprocess, zlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from regole import Regole
from schede import RegoleSchede
SEME, OUT = int(sys.argv[-2]), sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
R = RegoleSchede("stanza", SEME); CODICE = os.path.dirname(os.path.abspath(__file__))   # pietra dei muri dalle schede (regole/materiali/pietra-*.json)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
def lin(c): c = np.asarray(c, float); return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def smooth(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def rumore2(U, V, freq, n=6, seme=0):
    r = np.random.default_rng(seme); acc = np.zeros_like(U)
    for i in range(n):
        a = r.random() * math.pi; f = freq * (0.6 + 0.8 * r.random())
        acc += np.sin(2 * math.pi * f * (U * math.cos(a) + V * math.sin(a)) + r.random() * 6.283)
    return acc / math.sqrt(n / 2)
DIFETTI = []
from scipy.ndimage import zoom
def vrum(shape, cella, seme):
    """Rumore a valori (griglia casuale interpolata): niente trama regolare, a differenza delle onde."""
    r = np.random.default_rng(seme); g = r.normal(size=(shape[0] // cella + 3, shape[1] // cella + 3))
    z = zoom(g, cella, order=3)[:shape[0], :shape[1]]; return z / (z.std() + 1e-9)

BANCO_RADO = bool(os.environ.get("SOLO_GUSCIO")) and os.environ.get("MOTORE_BANCO") == "1"
def griglia_rada(nome, U, V, pos, col, rough, passo=int(os.environ.get("PASSO_RADO", "3"))):
    """Modalità banco: colori in un'immagine alla risoluzione piena, maglia presa un punto ogni `passo` (~1,4 cm):
    aspetto come la griglia decimata al 6%, senza la decimazione (34 s a cache vuota nel container)."""
    from muro import immagine
    nu, nv = U.shape; iu = np.r_[0:nu:passo, nu - 1] if (nu - 1) % passo else np.r_[0:nu:passo]
    iv = np.r_[0:nv:passo, nv - 1] if (nv - 1) % passo else np.r_[0:nv:passo]
    P = pos[np.ix_(iu, iv)]; mu, mv = len(iu), len(iv)
    me = bpy.data.meshes.new(nome); idx = np.arange(mu * mv).reshape(mu, mv)
    q = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
    me.vertices.add(mu * mv); me.vertices.foreach_set("co", P.reshape(-1, 3).ravel())
    me.loops.add(q.size); me.loops.foreach_set("vertex_index", q.ravel())
    me.polygons.add(len(q)); me.polygons.foreach_set("loop_start", np.arange(0, q.size, 4)); me.polygons.foreach_set("loop_total", np.full(len(q), 4))
    me.update(); me.validate()
    uu = np.repeat((iu / (nu - 1))[:, None], mv, 1).ravel(); vv = np.repeat((iv / (nv - 1))[None, :], mu, 0).ravel()
    me.uv_layers.new(name="UV").data.foreach_set("uv", np.stack([uu[q.ravel()], vv[q.ravel()]], -1).ravel())
    c = np.clip(col, 0, 1); srgb = np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)
    img = immagine(nome, srgb, True)
    # niente mappa delle normali: provata (24/12), dava una grana a bolle che la griglia piena non ha; la maglia a ~1,4 cm tiene giunti e rilievi
    m = bpy.data.materials.new(nome); m.use_nodes = True; nt = m.node_tree; p = nt.nodes["Principled BSDF"]
    p.inputs["Roughness"].default_value = rough
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = img; nt.links.new(tx.outputs["Color"], p.inputs["Base Color"])
    me.materials.append(m)
    o = bpy.data.objects.new(nome, me); sc.collection.objects.link(o); me.shade_smooth(); o["rada"] = 1
    return o

def griglia(nome, U, V, pos, col, rough):
    """Superficie a griglia: pos (nu, nv, 3) posizioni, col (nu, nv, 3) colori lineari."""
    if BANCO_RADO: return griglia_rada(nome, U, V, pos, col, rough)
    nu, nv = U.shape
    me = bpy.data.meshes.new(nome)
    P = pos.reshape(-1, 3)
    idx = np.arange(nu * nv).reshape(nu, nv)
    q = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
    me.vertices.add(len(P)); me.vertices.foreach_set("co", P.ravel())
    me.loops.add(q.size); me.loops.foreach_set("vertex_index", q.ravel())
    me.polygons.add(len(q)); me.polygons.foreach_set("loop_start", np.arange(0, q.size, 4)); me.polygons.foreach_set("loop_total", np.full(len(q), 4))
    me.update(); me.validate()
    at = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    at.data.foreach_set("color", np.concatenate([np.clip(col.reshape(-1, 3), 0, 1), np.ones((len(P), 1))], 1).ravel())
    m = bpy.data.materials.new(nome); m.use_nodes = True; nt = m.node_tree; p = nt.nodes["Principled BSDF"]
    p.inputs["Roughness"].default_value = rough
    a = nt.nodes.new("ShaderNodeAttribute"); a.attribute_name = "Col"; nt.links.new(a.outputs["Color"], p.inputs["Base Color"])
    me.materials.append(m)
    o = bpy.data.objects.new(nome, me); sc.collection.objects.link(o)
    for f in me.polygons: pass
    me.shade_smooth()
    return o

# ================================================================ STANZA (metri)
X0, Y1 = -1.45, 1.25                                  # angolo in fondo a sinistra fisso (la camera lo inquadra)
X1 = X0 + R.misura("stanza_x"); Y0 = Y1 - R.misura("stanza_y"); HM = R.misura("muro_alto")
CH = R.misura("concio_h"); CWH = R.misura("concio_w_su_h"); GIU = R.misura("giunto_su_h"); RIL = R.misura("rilievo_su_h")
U_PIEDE = R.segno("umido_piede") or 0.0; SPORCO = R.segno("sporco_muri") or 0.0; PAS = R.segno("passaggio") or 0.0
ASTORTE = R.segno("assi_storte") or 0.0

_segna("avvio_e_regole")
# ---------------------------------------------------------------- disposizione: porta, tavolo, sedie (prima dei muri: serve il contesto)
def ruota(x, y, a): c, s_ = math.cos(a), math.sin(a); return x * c - y * s_, x * s_ + y * c
rp = R.caso("porta")
if rp.random() < 0.5: PORTA = (float(rp.uniform(X0 + 1.6, X1 - 0.5)), Y0)        # muro davanti
else: PORTA = (X1, float(rp.uniform(Y0 + 0.5, Y1 - 1.4)))                         # muro destro
# tavolo: misure lette dalle sue regole (stesso seme che userà tavolo.py)
RT = RegoleSchede("tavolo", SEME * 10 + 1, scelte=json.loads(os.environ.get("SCHEDE", "{}") or "{}"))   # stesse schede della catena: col lusso il tavolo cambia misura
from tavolo_forma import dimensioni
FORMA_T, TL, TP = dimensioni(RT)                     # stessa forma e misure che costruirà forme/tavolo.py (tondo, ovale, mezzaluna…)
SCELTE_T = {g: RT.usate[g]["id"] for g in ("piano", "sostegno", "copertura", "apparecchiatura", "sedute") if g in RT.usate}
dove = R.scelta("tavolo_al_muro", "disposizione"); sc_ = R.campo("tavolo_scosta_muro"); gi = math.radians(R.campo("tavolo_giro"))
SCELTE_T["posizione"] = "centro_stanza" if dove == "libero" else "contro_il_muro"     # variabile dello studio dalla disposizione
rt = R.caso("tavolo")
if dove == "muro dietro":   TX, TY, TA = X0 + 0.15 + rt.uniform(0, 0.8) + TL / 2, Y1 - TP / 2 - sc_, gi
elif dove == "muro sinistro": TX, TY, TA = X0 + TP / 2 + sc_, Y1 - 0.25 - rt.uniform(0, 0.7) - TL / 2, math.pi / 2 + gi
else: TX, TY, TA = rt.uniform(-0.4, 0.3), rt.uniform(-0.1, 0.35), rt.choice([0, math.pi / 2]) + math.radians(rt.uniform(-15, 15))
def in_tavolo(x, y): return ruota(x - TX, y - TY, -TA)                # coordinate locali del tavolo (davanti = -Y)
# sedute: gruppo attorno al tavolo (codice/disposizioni.py sedute_tavola, regole/sedute.json): funzione nel contesto,
# poi posti e ingombro, poi lusso, poi seme. Composizione e posti dalla ricetta (SEDUTE='{"composizione":"panche","posti":4}').
from disposizioni import sedute_tavola, AVVISI as AVVISI_SEDUTE
_sed = json.loads(os.environ.get("SEDUTE", "{}") or "{}")
SEDUTE, COMPOSIZIONE = sedute_tavola(TL, TP, FORMA_T, dove != "libero", RT.lusso if RT.lusso is not None else 0.5, SEME * 10 + 2,
                                     _sed.get("composizione"), _sed.get("posti"), RT.scheda("sedute"), RT.scheda("uso_del_tavolo"))
SEDIE = [(q["xl"], q["yl"], q["fuori"], q["giro"]) for q in SEDUTE]
if not SEDIE: SEDIE = [(0.0, -TP / 2 - 0.5, 0.4, 0.0)]       # nessuna seduta: il passaggio va comunque verso il davanti del tavolo
# posto a tavola = prima sedia: il passaggio va dalla porta lì
xl, yl = SEDIE[0][0], SEDIE[0][1]; dx, dy = ruota(xl, yl, TA); POSTO = (TX + dx, TY + dy)
# lato verso il passaggio: dove sta la porta vista da ogni mobile
pxl, pyl = in_tavolo(*PORTA)
CTX_T = {"passaggio": "destra" if pxl > 0 else "sinistra"}
DISPOSIZIONE = {"porta": PORTA, "tavolo": {"dove": dove, "centro": (round(TX, 3), round(TY, 3)), "giro_gradi": round(math.degrees(TA), 1)},
                "sedie": [], "posto": POSTO}

_segna("disposizione")
# ---------------------------------------------------------------- muro in pietra «non a corsi»
def muro(nome, L, seme, posa):
    """Muro in pietra «non a corsi»: la faccia la fa codice/muro.py (giunti senza cucitura, 24/12), pietra dalle schede."""
    from muro import faccia
    P = {"concio_h": CH, "concio_w_su_h": CWH, "giunto_su_h": GIU, "rilievo_su_h": RIL, "pietra": R.materiale}
    U, V, dep, col = faccia(L + 0.06, HM + 0.03, seme, P, du=0.0045, umido=U_PIEDE)
    U = U - 0.06; V = V - 0.03
    return griglia(nome, U, V, posa(U, V, dep), col, 0.9)

def posa_dietro(U, V, d): return np.stack([X0 + U, Y1 - d, V], -1)          # faccia verso -Y
def posa_sx(U, V, d): return np.stack([X0 + d, Y1 - U, V], -1)              # faccia verso +X
muro("muro_dietro", X1 - X0, SEME * 100 + 3, posa_dietro)
muro("muro_sinistro", Y1 - Y0, SEME * 100 + 8, posa_sx)
if U_PIEDE: DIFETTI.append({"pezzo": "muri", "cosa": f"fascia più scura al piede, fino a ~{U_PIEDE * 100:.0f} cm, irregolare", "motivo": "umido che risale e scopa che sporca"})

_segna("muri")
# ---------------------------------------------------------------- pavimento in assi (misure e segni da regole/stanza.json)
du = 0.005
U, V = np.meshgrid(np.arange(X0, X1 + du, du), np.arange(Y0, Y1 + du, du), indexing="ij")
r = np.random.default_rng(SEME * 100 + 5)
# assi per il lungo della stanza; coordinate (a lungo l'asse, b di traverso) misurate dai muri dietro/sinistro
PER_X = (X1 - X0) >= (Y1 - Y0)
A, B = (U - X0, Y1 - V) if PER_X else (Y1 - V, U - X0)
LA, LB = (X1 - X0, Y1 - Y0) if PER_X else (Y1 - Y0, X1 - X0)
AL_m = R.misura("asse_largo"); AL_c = R.dati["misure"]["asse_largo"]["campo"]
AS_m = R.misura("asse_lungo"); AS_c = R.dati["misure"]["asse_lungo"]["campo"]
yb = [0.0]
while yb[-1] < LB + 0.2: yb.append(yb[-1] + float(np.clip(r.uniform(0.85, 1.15) * AL_m, *AL_c)))
yb = np.array(yb)
fila = np.clip(np.searchsorted(yb, B, side="right") - 1, 0, len(yb) - 2)
ya_, yz_ = yb[fila], yb[fila + 1]
# teste delle assi sfalsate per fila
nt = int(LA / AS_c[0]) + 3
teste = [np.cumsum(np.r_[-r.uniform(0, AS_m), np.clip(r.uniform(0.6, 1.4, nt) * AS_m, *AS_c)]) for _ in range(len(yb))]
pezzo = np.zeros(U.shape, int); xa = np.zeros(U.shape); xz = np.zeros(U.shape)
for f in range(len(yb) - 1):
    m = fila == f; tt = teste[f]; j = np.clip(np.searchsorted(tt, A[m], side="right") - 1, 0, len(tt) - 2)
    pezzo[m] = f * 100 + j; xa[m] = tt[j]; xz[m] = tt[j + 1]
bordo = np.minimum(np.minimum(B - ya_, yz_ - B), np.minimum(A - xa, xz - A) * 1.0)
fes = 0.0016
dentro = smooth(fes, fes + 0.0025, bordo)
pid = pezzo
off = r.normal(0, ASTORTE, pid.max() + 1)[pid]                               # assi non complanari
coppa = 0.0005 * (1 - ((B - (ya_ + yz_) / 2) / ((yz_ - ya_) / 2)) ** 2)
dep = dentro * (off - coppa) - (1 - dentro) * 0.003
# passaggio consumato: dalla porta al posto a tavola (calcolato dalla disposizione, non scritto a mano)
def passaggio(U, V):
    a = np.array(PORTA, float); b = np.array(POSTO, float); ab = b - a
    t = np.clip(((U - a[0]) * ab[0] + (V - a[1]) * ab[1]) / (ab @ ab), 0, 1)
    d = np.hypot(U - (a[0] + ab[0] * t), V - (a[1] + ab[1] * t))
    return smooth(0.42, 0.1, d + 0.06 * rumore2(U, V, 1.8, 4, SEME + 11))
pas = passaggio(U, V) * min(PAS / 0.6, 1.6)
dep = dep - 0.0006 * pas * dentro                                           # il passaggio abbassa e liscia
pas = np.clip(pas, 0, 1)
# venatura (anelli quasi paralleli, centro per asse)
cu = r.normal(0, 0.06, pid.max() + 1)[pid]; cv = r.choice([-1, 1], pid.max() + 1)[pid] * r.uniform(0.05, 0.12, pid.max() + 1)[pid]
w = rumore2(A * 0.08, B, 9, 5, SEME + 12)
rr = np.hypot((B - (ya_ + yz_) / 2) - cu, cv) + 0.0012 * w + 0.002 * np.sin(A * 3 + pid)
anelli = smooth(0.55, 0.95, 0.5 + 0.5 * np.sin(rr * 2 * math.pi / 0.0050))
tinta = 1 - 0.10 * (R.cursori["eta"] - 1)                                   # come legno.py: col tempo un po' più scuro
base = lin((0.47, 0.33, 0.21)) * tinta * (0.85 + 0.3 * r.random(pid.max() + 1))[pid][..., None]
col = base * (1 - 0.5 * anelli * (1 - 0.6 * pas))[..., None] + lin((0.31, 0.20, 0.12))[None, None, :] * (0.5 * anelli * (1 - 0.6 * pas))[..., None]
col = col + lin((0.62, 0.48, 0.34)) * 0.35 * pas[..., None] - col * 0.35 * pas[..., None]
col = col * (1 - 0.8 * (1 - dentro))[..., None] + lin((0.08, 0.055, 0.04)) * 0.8 * (1 - dentro)[..., None]
# sporco lungo i muri (dove la scopa non arriva)
mur = smooth(0.09, 0.0, np.minimum(U - X0, Y1 - V))
col = col * (1 - SPORCO * mur[..., None]) + lin((0.12, 0.09, 0.07)) * SPORCO * mur[..., None]
# chiodi: due per asse a ogni travetto
passo_t = R.misura("travetti_passo")
for xt in np.arange(r.uniform(0.15, passo_t), LA, passo_t):
    for f in range(len(yb) - 1):
        for yy in (yb[f] + 0.03, yb[f + 1] - 0.03):
            sel = (np.abs(A - xt) < 0.02) & (np.abs(B - yy) < 0.02)
            if not sel.any(): continue
            d = np.hypot(A[sel] - xt - r.normal(0, 0.004), B[sel] - yy)
            ch = smooth(0.0045, 0.0028, d); col[sel] = col[sel] * (1 - 0.85 * ch[:, None]) + lin((0.05, 0.05, 0.05)) * 0.85 * ch[:, None]
            dep[sel] = dep[sel] - 0.0006 * ch
pos = np.stack([U, V, dep], -1)
griglia("pavimento", U, V, pos, col, 0.72)
_segna("pavimento")
DIFETTI += [{"pezzo": "pavimento", "cosa": "fascia più chiara e liscia dalla porta al posto a tavola", "motivo": "passaggio: i piedi consumano la vernice e la venatura"},
            {"pezzo": "pavimento", "cosa": "sporco scuro lungo i muri", "motivo": "la scopa non arriva negli angoli"},
            {"pezzo": "pavimento", "cosa": f"assi per il lungo ({'X' if PER_X else 'Y'}), larghe ~{AL_m * 100:.0f} cm, non complanari, teste sfalsate", "motivo": "assi segate a mano e posate in opera"}]

# ================================================================ SOLO GUSCIO (per il banco della libreria: i mobili li monta la catena)
# SOLO_GUSCIO=1: muri e pavimento, niente mobili né render; stanza.blend + stanza.json con la disposizione già calcolata.
# LUSSO (0-1) per ora non cambia muri e pavimento: la pianta a parità di seme resta uguale.
if os.environ.get("SOLO_GUSCIO"):
    def _posa_sedia(xl, yl, giro, ang=180):
        a = TA + math.radians(ang + giro); dx, dy = ruota(xl, yl, TA); x, y = TX + dx, TY + dy
        px, py = ruota(PORTA[0] - x, PORTA[1] - y, -a)
        return {"posa": [round(x, 4), round(y, 4), round(math.degrees(a), 2)], "contesto": {"passaggio": "sinistra" if px > 0 else "destra"}}
    if os.environ.get("MOTORE_BANCO") == "1":
        # modalità banco: niente .blend, glb del guscio già leggero (6% dei triangoli, come il montaggio della catena)
        from cache_decimata import decima
        bpy.ops.object.select_all(action="DESELECT")
        for o in list(bpy.context.scene.objects):
            if o.type == "MESH" and o.get("rada"): o.select_set(True); continue      # già rada: niente decimazione
            if o.type == "MESH": TEMPI["cache_" + o.name] = decima(o, 0.06); print("decimazione", o.name, TEMPI["cache_" + o.name]); o.select_set(True)
        _segna("decimazione")
        bpy.ops.export_scene.gltf(filepath=os.path.abspath(OUT.rstrip("/\\") + ".glb"), export_format="GLB", use_selection=True,
                                  export_apply=True, export_vertex_color="ACTIVE", export_image_format="JPEG", export_jpeg_quality=88)
    else: bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "stanza.blend"))
    _segna("scrittura")
    json.dump({"seme": SEME, "cursori": R.cursori, "stanza": {"x": [X0, X1], "y": [Y0, Y1], "muro_alto": HM},
               "porta": [round(PORTA[0], 4), round(PORTA[1], 4)],
               "tavolo": {"seme": SEME * 10 + 1, "posa": [round(TX, 4), round(TY, 4), round(math.degrees(TA), 2)], "contesto": CTX_T, "dove": dove,
                          "scelte": SCELTE_T},
               "sedie": [dict(_posa_sedia(q["xl"], q["yl"], q["giro"], q["ang"]), seme=SEME * 10 + 2 + k, scelte=q.get("scelte", {}),
                              misure=q.get("misure"), uso=q.get("uso", "attorno_tavola_pasto"), lato=q.get("lato"), servizio=q.get("servizio"))
                         for k, q in enumerate(SEDUTE)],
               "sedute": {"avvisi": list(AVVISI_SEDUTE), "composizione": COMPOSIZIONE, "posti": sum(q.get("posti", 1) for q in SEDUTE), "forma_tavolo": FORMA_T,
                          "tavolo": {"lungo": round(TL, 3), "profondo": round(TP, 3)}},
               "posto": POSTO, "difetti_stanza": DIFETTI, "regole": R.registro, "tempi": TEMPI},
              open(os.path.join(OUT, "stanza.json"), "w"), indent=1, ensure_ascii=False, default=float)
    print("GUSCIO OK"); sys.exit(0)

# ================================================================ MOBILI (ognuno generato dal suo script col suo seme e il contesto)
def genera(script, seme, ctx, cartella):
    env = dict(os.environ, CONTESTO=json.dumps(ctx), CURSORI=json.dumps(R.cursori))
    subprocess.run([sys.executable, os.path.join(CODICE, script), str(seme), cartella], env=env, check=True, capture_output=True)
    nome = script.replace(".py", ""); return os.path.join(cartella, nome + ".blend"), json.load(open(os.path.join(cartella, nome + ".json")))
def carica(blend, nome, x, y, z, rot):
    with bpy.data.libraries.load(blend) as (src, dst): dst.objects = list(src.objects)
    e = bpy.data.objects.new(nome, None); sc.collection.objects.link(e)
    for o in dst.objects:
        if o is None or o.type != "MESH": continue
        sc.collection.objects.link(o); o.parent = e
    e.location = (x, y, z); e.rotation_euler = (0, 0, rot)
    return e
REG = {"stanza": None, "tavolo": None, "sedie": []}
bl, REG["tavolo"] = genera("tavolo.py", SEME * 10 + 1, CTX_T, os.path.join(OUT, "pezzi", "tavolo"))
carica(bl, "tavolo", TX, TY, 0, TA)
for k, (xl, yl, fuori, giro) in enumerate(SEDIE):
    # la sedia guarda -Y: girata di 180° guarda il tavolo, più il giro che dicono le regole
    a = TA + math.pi + math.radians(giro); dx, dy = ruota(xl, yl, TA); x, y = TX + dx, TY + dy
    # lato della sedia verso la porta: porta in coordinate della sedia; la sinistra della sedia è +X
    px, py = ruota(PORTA[0] - x, PORTA[1] - y, -a)
    bl, reg = genera("sedia.py", SEME * 10 + 2 + k, {"passaggio": "sinistra" if px > 0 else "destra"}, os.path.join(OUT, "pezzi", f"sedia{k + 1}"))
    REG["sedie"].append(reg); carica(bl, f"sedia{k + 1}", x, y, 0, a)
    DISPOSIZIONE["sedie"].append({"centro": (round(x, 3), round(y, 3)), "scostata_m": round(fuori, 2), "giro_gradi": round(giro, 1)})

# ================================================================ LUCE E CAMERA
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = int(os.environ.get("CAMPIONI", "64")); sc.cycles.use_denoising = True
PX = int(os.environ.get("PX", "1200")); sc.render.resolution_x = PX; sc.render.resolution_y = int(PX * 0.75)
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
w = bpy.data.worlds.new("w"); w.use_nodes = True; bg = w.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.55, 0.62, 0.75, 1); bg.inputs[1].default_value = 0.12; sc.world = w
# finestra fuori quadro a destra: luce larga e calda del pomeriggio
fin = bpy.data.lights.new("finestra", "AREA"); fin.shape = "RECTANGLE"; fin.size = 1.0; fin.size_y = 1.3; fin.energy = 600
fin.color = (1.0, 0.88, 0.72)
fo = bpy.data.objects.new("finestra", fin); sc.collection.objects.link(fo); fo.location = (2.3, 0.35, 1.55)
fo.rotation_euler = (0, math.radians(-75), 0)
# sole radente che entra dalla finestra
sol = bpy.data.lights.new("sole", "SUN"); sol.energy = 4.5; sol.angle = math.radians(2); sol.color = (1.0, 0.85, 0.65)
so = bpy.data.objects.new("sole", sol); sc.collection.objects.link(so); so.rotation_euler = (math.radians(62), 0, math.radians(68))
riemp = bpy.data.lights.new("riempimento", "AREA"); riemp.size = 3; riemp.energy = 50; riemp.color = (0.8, 0.86, 1.0)
ro = bpy.data.objects.new("riempimento", riemp); sc.collection.objects.link(ro); ro.location = (0.5, -3.0, 2.2); ro.rotation_euler = (math.radians(60), 0, 0)
cam = bpy.data.cameras.new("cam"); co = bpy.data.objects.new("cam", cam); sc.collection.objects.link(co); sc.camera = co
from mathutils import Vector
# camera: guarda fra l'angolo e il tavolo, da davanti a destra (dentro la stanza)
gx, gy = (X0 + 0.25 + TX) / 2 + 0.15, (Y1 - 0.25 + TY) / 2
cx_, cy_ = min(gx + 1.75, X1 - 0.25), max(gy - 2.15, Y0 + 0.25)
VISTE = {"angolo": ((cx_, cy_, 1.55), (gx, gy, 0.55), 28)}
# da vicino sul piano del tavolo, dal lato dove ci si siede (si vedono tagli, aloni, spigolo consumato)
_ZT = RT.misura("alto"); _c = ruota(0.12, -0.78, TA); _g = ruota(0.0, -0.05, TA)
VISTE["piano"] = ((TX + _c[0], TY + _c[1], _ZT + 0.55), (TX + _g[0], TY + _g[1], _ZT), 32)
solo = os.environ.get("SOLO")
for n, (d, g, l) in VISTE.items():
    if solo and n not in solo.split(","): continue
    cam.lens = l; co.location = d; co.rotation_euler = (Vector(g) - Vector(d)).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(OUT, n + ".png"); bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "angolo.blend"), relative_remap=True)
REG["stanza"] = R.registro
json.dump({"seme": SEME, "cursori": R.cursori, "disposizione": DISPOSIZIONE, "difetti_stanza": DIFETTI, "regole": REG},
          open(os.path.join(OUT, "angolo.json"), "w"), indent=1, ensure_ascii=False, default=float)
print("SCENA OK")
