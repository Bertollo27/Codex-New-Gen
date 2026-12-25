# Prova da 10 (Nico 24/12): 10 esemplari dallo stesso script, semi diversi, in griglia 5x2 in un solo .glb.
# Sopra ognuno: numero, seme e i valori che lo distinguono. A sinistra l'archetipo 0 uomo adulto normale per la scala.
# Uso: python3 set10.py PEZZO CARTELLA [SEME_INIZIALE]     (semi SEME_INIZIALE .. +9)
#   PEZZO = muro | masso | pavimento (script a sé)  oppure  sedia | tavolo | ... (dalla catena: catena.py con la ricetta
#   {"pezzo": PEZZO, "seme": s}; schede, lusso e stato estratti dal seme, come farebbe una storia senza preferenze).
#   SCELTE='{"tipo":"sedia"}': schede fissate per tutto il set (come una ricetta); il seme varia il resto.
#   STRATI='[{...}, ...]': scelte per esemplare (estrazione a strati per la prova di copertura), una per seme.
#   TRIANGOLI=80000: tetto di triangoli per esemplare nel .glb del set (la maglia del pezzo resta intera in pezzi/NN/).
#  -> CARTELLA/<pezzo>-set10.glb, CARTELLA/<pezzo>-set10.json (registro di ogni esemplare), CARTELLA/pezzi/<n>/
import os, sys, json, subprocess
import numpy as np
A_SE = {"muro", "masso", "pavimento", "porta", "finestra", "camino", "scala", "tetto", "campo", "recinzione",
        "pozzo", "ponte", "acqua", "albero", "conifera", "cespuglio",
        "pollaio", "porcile", "granaio", "tettoia", "latrina", "capanno", "piccionaia", "letamaio", "arnia", "mangiatoia", "trogolo", "aratro",
        "chiesa", "mulino", "fucina", "taverna", "stalla", "casa"}            # pezzi con uno script a sé; gli altri passano dalla catena
SENZA_SFOLTIRE = {"muro", "masso", "pavimento", "albero", "conifera", "cespuglio"}   # la maglia la tiene già il generatore (le foglie sfoltite si rompono)
QUI = os.path.dirname(os.path.abspath(__file__))
PEZZO, OUT = sys.argv[1], sys.argv[2]; S0 = int(sys.argv[3]) if len(sys.argv) > 3 else 1
os.makedirs(OUT, exist_ok=True)
# Un pezzo nuovo si dichiara da sé, senza toccare questo file: in regole/<pezzo>.json
#   "set": {"a_se": true, "sfoltire": false, "terreno_sotto": false}   (a_se: lanciato come codice/<pezzo>.py SEME CARTELLA; sfoltire: DECIMATE nel set; terreno_sotto: piano chiaro sotto il set)
try:
    _set = json.load(open(os.path.join(QUI, "..", "regole", PEZZO + ".json"), encoding="utf-8")).get("set", {})
except (OSError, ValueError):
    _set = {}
if _set.get("a_se"): A_SE.add(PEZZO)
if _set.get("sfoltire") is False: SENZA_SFOLTIRE.add(PEZZO)
elif _set.get("sfoltire") is True: SENZA_SFOLTIRE.discard(PEZZO)

def etichetta(j):
    """Le 2-3 cose che distinguono l'esemplare, in parole."""
    m = j["regole"].get("misure", {})
    if j.get("righe_pezzo"): return j["righe_pezzo"]          # il pezzo scrive da sé cosa lo distingue (muro)
    if PEZZO not in A_SE:                           # dalla catena: le schede scelte dicono cosa lo distingue
        u = j["regole"]["schede"]["usate"]; t = lambda g: u[g]["titolo"] if g in u else None
        ing = j["ingombro_m"]; vr = j["regole"].get("variabili")
        _conf = json.load(open(os.path.join(QUI, "..", "regole", PEZZO + ".json"), encoding="utf-8")).get("variabili", {})
        if vr and _conf.get("etichetta"):                # righe dell'etichetta scritte nelle regole del pezzo (gruppi per riga)
            q = lambda k: (", ".join(vr[k]["valore"]) if isinstance(vr[k]["valore"], list) else str(vr[k]["valore"])).replace("_", " ") if k in vr and vr[k].get("valore") not in (None, [], "nessuna", "nessuno", "niente") else None
            return [f"{ing[0]:.2f} × {ing[1]:.2f} × {ing[2]:.2f} m"] + [" · ".join(x for x in map(q, riga) if x) for riga in _conf["etichetta"]]
        if vr and "piano" in vr:                         # variabili della scheda del tavolo (catena con «tutte»)
            q = lambda k: (", ".join(vr[k]["valore"]) if isinstance(vr[k]["valore"], list) else str(vr[k]["valore"])).replace("_", " ") if k in vr and vr[k].get("valore") not in (None, [], "nessuna", "nessuno") else None
            return [f"{ing[0]:.2f} × {ing[1]:.2f} m", " · ".join(x for x in (q("piano"), q("sostegno"), t("materiale"), t("livello")) if x),
                    " · ".join(x for x in (q("copertura"), q("apparecchiatura")) if x) or "senza tovaglia",
                    " · ".join(x for x in (("sedute: " + q("sedute")) if q("sedute") else None,) if x)]
        r1 = " · ".join(x for x in (t("tipo"), t("livello")) if x) or PEZZO
        r2 = " · ".join(x for x in (t("materiale"), t("tessuto") if any(p in j["regole"]["schede"].get("parti", []) for p in ("cuscino", "imbottitura", "tovaglia")) else None, t("stato")) if x)
        r3 = " · ".join(x for x in (t("gambe"), t("schienale")) if x)
        return [f"{ing[0]:.2f} × {ing[1]:.2f} × {ing[2]:.2f} m", r1, r2] + ([r3] if r3 else [])
    if PEZZO == "pavimento":
        return [f"{j['ingombro_m'][0]:.2f} × {j['ingombro_m'][1]:.2f} m", f"{j.get('tipo', 'assi_di_legno').replace('_', ' ')} · posa {j.get('posa', 'a correre')}", j.get("materiale", j["legno"]) + (" · " + j["sopra"].replace("_", " ") if j.get("sopra") and j["sopra"] != "niente" else "")]
    if PEZZO == "muro":
        um = j["regole"]["segni"].get("umido_piede")
        return [f"{j['ingombro_m'][0]:.2f} × {j['ingombro_m'][2]:.2f} m, spessore {j['ingombro_m'][1]:.2f}",
                f"conci alti {m['concio_h'] * 100:.0f} cm, larghi {m['concio_w_su_h']:.1f}×", j["pietra"] + (", umido al piede" if um else "")]
    return [f"{j['ingombro_m'][0]:.2f} × {j['ingombro_m'][1]:.2f} × {j['ingombro_m'][2]:.2f} m",
            f"b/a {m['b_su_a']:.2f}  c/a {m['c_su_a']:.2f}  fratture {j['K']:.0f}", j["pietra"]]

REG = []
for i in range(10):
    seme = S0 + i; cart = os.path.join(OUT, "pezzi", f"{i + 1:02d}")
    if os.environ.get("RIUSA") and os.path.exists(os.path.join(cart, PEZZO + ".json")):   # rifà solo la griglia
        r = subprocess.CompletedProcess([], 0, stdout="già fatto", stderr="")
    else:
        sc_ = {**json.loads(os.environ.get("SCELTE", "{}") or "{}"), **(json.loads(os.environ.get("STRATI", "[]") or "[]") or [{}] * 10)[i]}
        cmd = [os.path.join(QUI, PEZZO + ".py"), str(seme), cart] if PEZZO in A_SE else \
              [os.path.join(QUI, "catena.py"), json.dumps({"pezzo": PEZZO, "seme": seme, "scelte": {k: v for k, v in sc_.items() if k != "lusso"}, **({"lusso": sc_["lusso"]} if "lusso" in sc_ else {})}), cart]
        r = subprocess.run([sys.executable] + cmd, capture_output=True, text=True, env={**os.environ, "SCHEDE": json.dumps(sc_)})
    if r.returncode: print(r.stdout[-2000:], r.stderr[-3000:]); sys.exit(1)
    j = json.load(open(os.path.join(cart, PEZZO + ".json"))); j["n"] = i + 1; REG.append(j)
    print(i + 1, r.stdout.strip().splitlines()[-1], flush=True)

def copertura(REG):
    """Prova di copertura (schede delle variabili): per ogni variabile principale i valori coperti, in quali esemplari,
    e quelli non coperti col motivo. Regole: ogni valore con frequenza ≥10% almeno una volta, nessuno oltre 10×freq+2,
    almeno 3 valori diversi. La mappa variabile → campo del registro sta in regole/<pezzo>.json, voce «variabili»."""
    sys.path.insert(0, QUI); from regole import RICERCA, CARTELLA_REGOLE
    conf = json.load(open(os.path.join(CARTELLA_REGOLE, PEZZO + ".json"), encoding="utf-8")).get("variabili")
    if not conf: return None
    sv = json.load(open(os.path.join(RICERCA, "schede-variabili", conf["scheda"] + ".json"), encoding="utf-8")) if "scheda" in conf else None
    norma = lambda v: str(v).replace(" ", "_")
    def valore(j, campo):
        """Valore di una variabile per un esemplare: campo del registro, valore fisso del motore, segno presente o no,
        oppure classe di un numero (es. fratture, ingombro più lungo)."""
        if isinstance(campo, str): return j["regole"].get("scelte", {}).get(campo)
        if "fisso" in campo: return campo["fisso"]
        if "segno" in campo: return campo["se"] if j["regole"].get("segni", {}).get(campo["segno"]) else campo["altrimenti"]
        v = max(j["ingombro_m"]) if campo.get("ingombro_max") else j.get(campo.get("numero"))
        return [c for soglia, c in campo["classi"] if v >= soglia][-1]
    out = []
    if conf.get("tutte"):     # pezzi della catena: ogni modello scrive regole.variabili, nessuna mappa a mano
        sv = json.load(open(os.path.join(RICERCA, conf["file"]), encoding="utf-8"))
        gruppi = conf["gruppi"] or json.loads(os.environ.get("GRUPPI", "{}") or "{}")
        sotto = json.loads(os.environ.get("SOTTOINSIEME", "{}") or "{}")      # set di una parte dell'entità (es. sedute singole)
        alias = {"sgabello": "sgabello_piantato", "sedia_a_x": "sedia_a_X", "sedia_imbottita": "sedia"}
        def nv(val):
            v = str(val).split(".", 1)[-1].replace("-", "_") if isinstance(val, str) and "." in str(val) else str(val)
            return alias.get(v.lower(), v)
        for nome, chiave in gruppi.items():
            sez, vid = chiave.split(".", 1); var = next(v for v in sv["sezioni"][sez] if v["id"] == vid)
            if nome in sotto:
                tot = sum(x.get("frequenza", 0) for x in var["valori"] if x["id"] in sotto[nome]) or 1
                var = {**var, "valori": [{**x, "frequenza": x.get("frequenza", 0) / tot} for x in var["valori"] if x["id"] in sotto[nome]]}
            nonc = set(x for j in REG for x in j["regole"].get("variabili", {}).get(nome, {}).get("valori_non_costruibili", []))
            pz = json.load(open(os.path.join(CARTELLA_REGOLE, PEZZO + ".json"), encoding="utf-8"))
            gr = conf.get("equivalenze", {}).get(nome)                      # variabile che passa da una scheda d'uso
            pronti = pz.get("schede", {}).get("pronti", {}).get(gr) if gr else None
            if pronti is not None:
                ok_ = {nv(p) for p in pronti}; nonc |= {x["id"] for x in var["valori"] if x["id"] not in ok_}
            valori = []
            for x in var["valori"]:
                dove, stati = [], set()
                for j in REG:
                    vv = j["regole"].get("variabili", {}).get(nome, {}); val = vv.get("valore")
                    if str(vv.get("stato", "")).startswith("non si applica"): continue      # esemplare dove la variabile non c'è: non conta
                    ids_ = {y["id"] for y in var["valori"]}                        # l'alias vale solo se il valore non è già un id della scheda
                    if (x["id"] in val) if isinstance(val, list) else ((str(val) if str(val) in ids_ else nv(val)) == x["id"]): dove.append(j["n"]); stati.add(vv.get("stato", ""))
                f = x.get("frequenza", 0.0)
                if dove: stato = "troppi" if len(dove) > 10 * f + 2 else ("coperto" if any(st == "costruito" or st.startswith("dalle schede") for st in stati) else "scelto, non costruito")
                elif x["id"] in nonc: stato = "non ancora nel motore"
                elif f < 0.10: stato = "raro, non richiesto"
                else: stato = "manca nel set"
                valori.append({"id": x["id"], "frequenza": f, "esemplari": dove, "stato": stato})
            diversi = sum(1 for v in valori if v["esemplari"])
            ok = diversi >= min(3, len(valori)) and all(v["stato"] not in ("troppi", "manca nel set") for v in valori)
            out.append({"variabile": chiave, "titolo": nome.replace("_", " "), "valori": valori, "diversi": diversi, "passa": ok})
        return out
    for chiave, campo in conf["campi"].items():
        sez, vid = chiave.split(".", 1); var = next(v for v in sv["sezioni"][sez] if v["id"] == vid)
        fatti = set(conf.get("fatti", {}).get(chiave, [])); valori = []
        for x in var["valori"]:
            dove = [j["n"] for j in REG if (lambda v_: x["id"] in [norma(a_) for a_ in v_] if isinstance(v_, list) else norma(v_) == x["id"])(valore(j, campo))]
            f = x.get("frequenza", 0.0)
            def fatto(j, xid=x["id"]):
                # il registro può dire, valore per valore, che un valore scelto non è stato costruito («a: non costruibile …»)
                for vv in (j["regole"].get("variabili") or {}).values():
                    if isinstance(vv, dict) and vv.get("variabile") == chiave and isinstance(vv.get("stato"), str):
                        return f"{xid}: non" not in vv["stato"] and f"{xid}: chiesto" not in vv["stato"]
                return True
            if dove: stato = "troppi" if len(dove) > 10 * f + 2 else ("coperto" if any(fatto(j) for j in REG if j["n"] in dove) else "scelto, non costruito")
            elif fatti and x["id"] not in fatti: stato = "non ancora nel motore"
            elif f < 0.10: stato = "raro, non richiesto"
            else: stato = "manca nel set"
            valori.append({"id": x["id"], "frequenza": f, "esemplari": dove, "stato": stato})
        diversi = sum(1 for v in valori if v["esemplari"])
        ok = diversi >= min(3, len(valori)) and all(v["stato"] not in ("troppi", "manca nel set") for v in valori)
        out.append({"variabile": chiave, "titolo": vid.replace("_", " "), "valori": valori, "diversi": diversi, "passa": ok})
    return out

COP = copertura(REG)
if COP: print("COPERTURA", [(c["variabile"], c["diversi"], "passa" if c["passa"] else "NO") for c in COP])
import bpy
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
# passo della griglia dall'esemplare più grande
dim = np.array([j["ingombro_m"] for j in REG]); W = dim[:, 0].max() * 1.25 + 0.6
D = dim[:, 2].max() * 2.2 if PEZZO == "muro" else (dim[:, 1].max() * 1.6 + 1.0 if PEZZO == "masso" else dim[:, 1].max() + dim[:, 2].max() * 1.3 + 1.2)   # muri: la fila davanti non copre quella dietro
if PEZZO == "pavimento": W = dim[:, 0].max() + 0.5; D = dim[:, 1].max() + 0.9
TETTO = int(os.environ.get("TRIANGOLI", "80000"))
mt = bpy.data.materials.new("scritta"); mt.use_nodes = True; b = mt.node_tree.nodes["Principled BSDF"]
b.inputs["Base Color"].default_value = (0.04, 0.04, 0.05, 1); b.inputs["Roughness"].default_value = 0.9
def scritta(testo, x, y, z, h, nome, dentro=None):
    # senza operatori (text_add/convert rivalutano tutta la scena già caricata: con gli edifici ore)
    cu = bpy.data.curves.new(nome, "FONT"); cu.body = testo; cu.align_x = "CENTER"; cu.size = h; cu.extrude = 0.003; cu.resolution_u = 2
    tmp = bpy.data.objects.new(nome + "_tmp", cu); me = bpy.data.meshes.new_from_object(tmp)
    bpy.data.objects.remove(tmp); bpy.data.curves.remove(cu)
    o = bpy.data.objects.new(nome, me); sc.collection.objects.link(o); o.location = (x, y, z); o.rotation_euler = (1.5708, 0, 0)
    o.data.materials.append(mt)
    if dentro: o.parent = dentro; o.location = (x - dentro.location.x, y - dentro.location.y, z)
    return o
DA_SFOLTIRE = []
for j in REG:
    i = j["n"] - 1; col, riga = i % 5, i // 5
    x, y = (col - 2) * W, riga * D
    # copia locale prima di caricare: sulla cartella di rete il .blend appena scritto a volte non si apre subito
    import shutil, tempfile, time
    loc = os.path.join(tempfile.mkdtemp(), PEZZO + ".blend"); sorg = os.path.join(OUT, "pezzi", f"{j['n']:02d}", PEZZO + ".blend")
    for _ in range(30):
        try: shutil.copy(sorg, loc); break
        except OSError: time.sleep(1)
    with bpy.data.libraries.load(loc) as (src, dst): dst.objects = list(src.objects)
    e = bpy.data.objects.new(f"{j['n']:02d} · seme {j['seme']}", None); sc.collection.objects.link(e); e.location = (x, y, 0)
    mesh = [o for o in dst.objects if o is not None and o.type == "MESH"]
    tot = sum(len(o.data.loops) - 2 * len(o.data.polygons) for o in mesh if not o.name.startswith(("carte", "piante")))   # triangoli senza scorrere i poligoni
    for o in mesh:
        sc.collection.objects.link(o); o.parent = e if o.parent is None or o.parent.name not in sc.objects else o.parent
        if o.name.startswith(("carte", "piante")): continue                    # le carte (steli, foglie, paglia) sono già leggere: sfoltirle le rovina
        if PEZZO not in SENZA_SFOLTIRE and tot > TETTO:          # sfoltisce la maglia per il set (forma intera in pezzi/NN/)
            DA_SFOLTIRE.append((o, max(TETTO / tot, 0.02)))     # il DECIMATE si mette solo prima dell'esportazione: messo qui, ogni bpy.ops dopo (scritte) lo rivaluta
    H = j["ingombro_m"][2] if PEZZO != "pavimento" else 0.0
    righe = etichetta(j); j["righe"] = righe
    ys = y - j["ingombro_m"][1] / 2 - 0.25 if PEZZO == "pavimento" else y     # pavimento: scritte in piedi sul bordo davanti
    scritta(f"{j['n']}", x, ys, H + 0.55, 0.28, f"numero {j['n']}", e).location.y = ys - y
    o = scritta(f"seme {j['seme']}\n" + "\n".join(righe), x, ys, H + 0.42, 0.07, f"scritta {j['n']}", e); o.location.z = H + 0.12 + 0.07 * 3; o.location.y = ys - y
# scala: archetipo 0 uomo adulto normale (1,80 m circa), a sinistra della prima colonna
_npz = [p for p in (os.environ.get("ARCHETIPI0", ""), os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "dati", "archetipi0-adulti-liv2.npz"),
        "/mnt/project-files/base-0/pacchetto/archetipi0-adulti-liv2.npz") if p and os.path.exists(p)][0]
_ad = np.load(_npz)     # vertici e facce dello stesso livello (gli «ufficiali» sono a 61 735 vertici)
V = _ad["normale_uomo"].astype(float); F = _ad["f"]
V = V - [V[:, 0].mean(), V[:, 1].min(), V[:, 2].mean()]
import bmesh
me = bpy.data.meshes.new("scala"); bm = bmesh.new(); vs = [bm.verts.new((p[0], -p[2], p[1])) for p in V]
for q in F: bm.faces.new([vs[k] for k in q])
bm.to_mesh(me); bm.free()
mp = bpy.data.materials.new("pelle"); mp.use_nodes = True; mp.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.72, 0.66, 0.6, 1)
me.materials.append(mp); me.shade_smooth()
o = bpy.data.objects.new("scala · archetipo 0 uomo adulto", me); sc.collection.objects.link(o)
xs = -2 * W - dim[:, 0].max() / 2 - 0.9; o.location = (xs, 0, 0)
scritta(f"scala: archetipo 0\nuomo adulto {V[:, 1].max():.2f} m", xs, 0, V[:, 1].max() + 0.25, 0.08, "scritta scala")
# terreno chiaro sotto tutto (aiuta a leggere appoggio e grandezza); "set": {"terreno_sotto": false} lo toglie
# per i pezzi che scendono sotto lo zero (pozzanghere, alvei, fossi), che il piano coprirebbe
if _set.get("terreno_sotto", True):
    bpy.ops.mesh.primitive_plane_add(size=1, location=(-0.45, D / 2, -0.012)); t = bpy.context.object; t.name = "terreno"
    t.scale = (5 * W + 3, 2 * D + 3, 1)
    mg = bpy.data.materials.new("terreno"); mg.use_nodes = True; mg.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.55, 0.53, 0.5, 1)
    t.data.materials.append(mg)
for o, r in DA_SFOLTIRE:
    d = o.modifiers.new("set", "DECIMATE"); d.ratio = r
    d.use_collapse_triangulate = True       # senza, BM_faces_join rifà le facce a n lati e su maglie grandi impiega ore (il glTF triangola comunque)
glb = os.path.join(OUT, f"{PEZZO}-set10.glb")
IMMAGINI_MAX = int(os.environ.get("IMMAGINI_MAX", "0"))   # lato massimo delle immagini nel .glb del set (0 = come sono); i pezzi in pezzi/NN/ restano interi
if IMMAGINI_MAX > 0:
    for im in bpy.data.images:
        if im.type != "IMAGE": continue                        # salta Render Result e Viewer Node
        w, h = im.size[:]
        if max(w, h) > IMMAGINI_MAX:
            k = IMMAGINI_MAX / max(w, h)
            try: im.scale(max(1, int(w * k)), max(1, int(h * k)))
            except RuntimeError as e: print("AVVISO immagine non rimpicciolita:", im.name, e)
bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", export_apply=True, export_image_format="JPEG", export_jpeg_quality=85)
# il json prima del .blend: un .blend enorme (carro, 640 MB) può fallire sulla cartella di rete
json.dump({"pezzo": PEZZO, "semi": [S0, S0 + 9], "passo_griglia_m": [round(W, 2), round(D, 2)], "copertura": COP, "esemplari": REG},
          open(os.path.join(OUT, f"{PEZZO}-set10.json"), "w"), indent=1, ensure_ascii=False)
if os.environ.get("SET_BLEND", "1") != "0":   # SET_BLEND=0 salta il .blend
    try:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f"{PEZZO}-set10.blend"))
    except Exception as e:
        print("AVVISO .blend non salvato:", e)
print("SET OK", glb, round(os.path.getsize(glb) / 1e6, 1), "MB")
