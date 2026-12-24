# Motore procedurale a catena: una RICETTA passa dagli ANELLI nell'ordine scritto in regole/catena.json.
# Ogni anello è uno script comune a tutti gli oggetti (codice/anelli/<id>.py); le regole stanno nelle schede (regole/).
# Uso:
#   python3 catena.py RICETTA CARTELLA     RICETTA = nome in regole/ricette/, percorso .json o testo json
#   es. python3 catena.py sedia-lussuosa-noce /tmp/s1
#       python3 catena.py '{"pezzo":"tavolo","seme":4,"scelte":{"livello":"povera"}}' /tmp/t4
# Una ricetta con «figli» è COMPOSTA (es. una tavolata): ogni figlio passa dalla catena per conto suo e riceve
# il contesto e le scelte ereditate (campo «eredita»); poi i figli si montano insieme secondo la «disposizione».
import json, os, sys, time, importlib, subprocess, math
QUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, QUI)
from regole import CARTELLA_REGOLE

def carica_catena():
    c = json.load(open(os.path.join(CARTELLA_REGOLE, "catena.json"), encoding="utf-8"))
    visti = set()
    for a in c["anelli"]:
        manca = [d for d in a.get("dopo", []) if d not in visti]
        if manca: raise SystemExit(f"catena.json: l'anello «{a['id']}» deve venire dopo {manca}")
        if not os.path.exists(os.path.join(QUI, "anelli", a["id"] + ".py")): raise SystemExit(f"manca codice/anelli/{a['id']}.py")
        visti.add(a["id"])
    return c

class Stato:
    def __init__(self, ricetta, out):
        self.ricetta = ricetta; self.out = out; self.tempi = []; self.registro_catena = {}; self.R = None; self.ns = {}

def esegui(ricetta, out):
    from anelli.ricetta import carica
    r = carica(ricetta)
    if "figli" in r: return componi(r, out)
    S = Stato(r, out)
    for a in carica_catena()["anelli"]:
        t = time.time(); importlib.import_module("anelli." + a["id"]).esegui(S)
        S.tempi.append({"anello": a["id"], "secondi": round(time.time() - t, 2)})
    return S

# ---------------------------------------------------------------- ricette composte
def _breve(i): return i.split(".")[-1]

def evento(**k):
    """Riga per chi ascolta (il banco della scena): una per pezzo pronto e una alla fine."""
    print(json.dumps(k, ensure_ascii=False), flush=True)

def componi(r, out):
    """Ricetta composta: ogni figlio passa dalla catena per conto suo (processo a parte, scena pulita), riceve contesto,
    lusso, cursori e le scelte ereditate; appena pronto si monta al suo posto e si esporta un glb già montato (evento «pezzo»)."""
    from disposizioni import DISPOSIZIONI
    from anelli.ricetta import carica
    # modalità banco (ricetta «banco»: true o MOTORE_BANCO=1): ogni figlio esporta da sé il suo glb già al suo posto,
    # niente .blend, niente glb unico; «fine» appena c'è l'ultimo pezzo. Stessa geometria della modalità piena.
    banco = bool(r.get("banco")) or os.environ.get("MOTORE_BANCO") == "1"
    os.makedirs(out, exist_ok=True)
    if not banco:
        import bpy
        bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    seme = int(r.get("seme", 1)); comuni = dict(r.get("scelte", {})); eredita = r.get("eredita", [])
    ctx = dict(r.get("contesto", {})); figli = []; k = 0
    lusso = r.get("lusso"); cursori = r.get("cursori", {})
    env = dict(os.environ, CURSORI=json.dumps(cursori), MOTORE_BANCO="1" if banco else "")
    if lusso is not None: env["LUSSO"] = str(lusso)
    for f in r["figli"]:
        if f.get("guscio"):                       # stanza (muri e pavimento) dallo script del villaggio, senza mobili né foto
            k += 1; cart = os.path.join(out, "pezzi", f"{k:02d}-stanza")
            evento(evento="passo", n=k, nome="stanza")       # il banco mostra «costruisco: stanza» mentre aspetta
            e2 = dict(env, SOLO_GUSCIO="1", SCHEDE=json.dumps(comuni), SEDUTE=json.dumps(r.get("sedute", {})))
            p = subprocess.run([sys.executable, os.path.join(QUI, f.get("script", "stanza.py")), str(seme), cart], capture_output=True, text=True, env=e2)
            if p.returncode: print(p.stdout[-1500:], p.stderr[-3000:]); raise SystemExit("stanza fallita")
            j = json.load(open(os.path.join(cart, "stanza.json"))); ctx["stanza"] = j
            for a in (j.get("sedute") or {}).get("avvisi", []): evento(evento="avviso", testo=a)
            figli.append({"n": k, "pezzo": "stanza", "cartella": cart, "posa": [0, 0, 0], "json": j, "blend": os.path.join(cart, "stanza.blend")})
            _monta(figli[-1], out, banco); continue
        pose = DISPOSIZIONI[f.get("disposizione", "al_centro")](f, figli, seme + 17 * len(figli), ctx)
        # i figli della stessa voce (es. le sedie) partono insieme, ognuno nel suo processo; si montano man mano che finiscono
        lanci = []
        for posa in pose:
            k += 1
            fr = carica(f["ricetta"]) if "ricetta" in f else {"pezzo": f["pezzo"]}
            fr["seme"] = int(posa.get("seme", seme * 1000 + k))
            fr["scelte"] = {**comuni, **fr.get("scelte", {}), **posa.get("scelte", {}), **f.get("scelte", {})}   # servizio delle sedute dalla disposizione
            if posa.get("misure"): fr["misure"] = {**fr.get("misure", {}), **posa["misure"]}                     # es. panca lunga quanto i posti
            fr["contesto"] = {**{k: v for k, v in ctx.items() if k in ("luogo", "abbandono", "scale")}, **fr.get("contesto", {}), **posa.get("contesto", {})}
            if posa.get("uso"): fr["contesto"]["uso"] = posa["uso"]
            if lusso is not None: fr["lusso"] = lusso
            fr["posa"] = posa["posa"]
            fr["cursori"] = {**cursori, **fr.get("cursori", {})}
            cart = os.path.join(out, "pezzi", f"{k:02d}-{fr['pezzo']}")
            evento(evento="passo", n=k, nome=fr["pezzo"])
            pr = subprocess.Popen([sys.executable, os.path.abspath(__file__), json.dumps(fr), cart], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env)
            lanci.append((k, fr, cart, posa, pr))
        attesi = list(lanci)
        while attesi:
            pronti = [x for x in attesi if x[4].poll() is not None] or [attesi[0]]
            for x in pronti: x[4].wait()
            for (k_, fr, cart, posa, pr) in pronti:
              attesi.remove((k_, fr, cart, posa, pr))
              so, se = pr.communicate()
              if pr.returncode: print(so[-1500:], se[-3000:]); raise SystemExit(f"figlio {k_} fallito")
              j = json.load(open(os.path.join(cart, fr["pezzo"] + ".json")))
              for g in eredita:
                  u = j["regole"].get("schede", {}).get("usate", {}).get(g)
                  if u and g not in comuni: comuni[g] = u["id"]
              figli.append({"n": k_, "pezzo": fr["pezzo"], "cartella": cart, "posa": posa["posa"], "json": j,
                            "blend": os.path.join(cart, fr["pezzo"] + ".blend")})
              _monta(figli[-1], out, banco)
    nome = r.get("id", "composta")
    if not banco:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, f"{nome}.blend"))
        for o in sc.objects:      # glb intero leggero anche lui
            if o.type == "MESH": d = o.modifiers.new("dec", "DECIMATE"); d.ratio = 0.06 if o.parent and o.parent.name.endswith("stanza") else 0.2
        bpy.ops.object.select_all(action="SELECT")
        bpy.ops.export_scene.gltf(filepath=os.path.join(out, f"{nome}.glb"), export_format="GLB", export_apply=True, export_vertex_color="ACTIVE")
    reg = {"ricetta": r, "seme": seme, "lusso": lusso, "scelte_ereditate": comuni, "figli": [{"n": f["n"], "pezzo": f["pezzo"], "posa": f["posa"],
            "glb": f.get("glb"), "schede": {g: u["id"] for g, u in f["json"].get("regole", {}).get("schede", {}).get("usate", {}).items()} if f["pezzo"] != "stanza" else None,
            "parti": f["json"].get("regole", {}).get("schede", {}).get("parti") if f["pezzo"] != "stanza" else None,
            "passaggio": f["json"].get("passaggio"), "controllo": (f["json"].get("controllo") or {}).get("esito")} for f in figli]}
    reg["controllo_scena"] = compenetrazioni(figli)
    if reg["controllo_scena"]["esito"] != "ok": evento(evento="avviso", testo="pezzi compenetrati: " + "; ".join(reg["controllo_scena"]["coppie"]))
    pj = os.path.join(out, f"{nome}.json"); json.dump(reg, open(pj, "w"), indent=1, ensure_ascii=False)
    evento(evento="fine", json=os.path.abspath(pj), glb=None if banco else os.path.abspath(os.path.join(out, f"{nome}.glb")))
    return reg

def _rettangolo(box, posa, margine):
    x0, y0, x1, y1 = box[0] + margine, box[1] + margine, box[3] - margine, box[4] - margine
    x, y, g = posa; c, s_ = math.cos(math.radians(g)), math.sin(math.radians(g))
    return [(x + px * c - py * s_, y + px * s_ + py * c) for px, py in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]

def _poligono(pts, posa):
    x, y, g = posa; c, s_ = math.cos(math.radians(g)), math.sin(math.radians(g))
    return [(x + px * c - py * s_, y + px * s_ + py * c) for px, py in pts]

def _si_toccano(a, b):
    """Due poligoni convessi (rettangoli orientati, piano del tavolo) si sovrappongono (assi separatori)."""
    for poly in (a, b):
        for i in range(len(poly)):
            (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % len(poly)]; nx, ny = y2 - y1, x1 - x2
            pa = [nx * px + ny * py for px, py in a]; pb = [nx * px + ny * py for px, py in b]
            if max(pa) < min(pb) or max(pb) < min(pa): return False
    return True

def compenetrazioni(figli, margine=0.01):
    """Controllo della scena: due mobili non si compenetrano. Fra sedute si confronta tutto l'ingombro; fra una seduta e
    il tavolo solo le parti sopra i 62 cm (schienale, braccioli, fianchi), perché il sedile entra sotto il piano.
    Regola in regole/controllo.json («compenetrazioni»). La stanza ha la sua disposizione e non entra qui."""
    mob = [f for f in figli if f["pezzo"] != "stanza" and (f["json"].get("ingombro_locale") or {}).get("tutto")]
    coppie = []
    for i in range(len(mob)):
        for j in range(i + 1, len(mob)):
            a, b = mob[i], mob[j]
            if "tavolo" in (a["pezzo"], b["pezzo"]):
                t, s_ = (a, b) if a["pezzo"] == "tavolo" else (b, a)
                bs = s_["json"]["ingombro_locale"].get("sopra_062")
                if not bs: continue
                cp = t["json"].get("contorno_piano")         # il piano vero (tondo, ovale…), non il suo riquadro
                ra = _poligono(cp, t["posa"]) if cp else _rettangolo(t["json"]["ingombro_locale"]["tutto"], t["posa"], margine)
                rb = _rettangolo(bs, s_["posa"], margine)
            else:
                ra, rb = (_rettangolo(f["json"]["ingombro_locale"]["tutto"], f["posa"], margine) for f in (a, b))
            if _si_toccano(ra, rb): coppie.append(f"{a['n']:02d}-{a['pezzo']} con {b['n']:02d}-{b['pezzo']}")
    return {"esito": "ok" if not coppie else "rifiutata", "coppie": coppie, "controllati": len(mob)}

def _monta(fg, out, banco=False):
    """Carica il figlio, lo mette al suo posto e ne esporta subito un glb già montato (coordinate della scena).
    In modalità banco il glb l'ha già scritto il figlio (cartella + .glb): qui si annuncia e basta."""
    if banco:
        g = os.path.abspath(fg["cartella"].rstrip("/\\") + ".glb")
        if not os.path.exists(g): raise SystemExit(f"modalità banco: manca {g}")
        fg["glb"] = g; evento(evento="pezzo", n=fg["n"], nome=fg["pezzo"], glb=g); return
    import bpy
    sc = bpy.context.scene
    with bpy.data.libraries.load(fg["blend"]) as (src, dst): dst.objects = list(src.objects)
    e = bpy.data.objects.new(f"{fg['n']:02d}-{fg['pezzo']}", None); sc.collection.objects.link(e)
    x, y, gradi = fg["posa"]; e.location = (x, y, 0); e.rotation_euler = (0, 0, math.radians(gradi))
    bpy.ops.object.select_all(action="DESELECT")
    for o in dst.objects:
        if o is not None and o.type == "MESH": sc.collection.objects.link(o); o.parent = e; o.select_set(True)
    bpy.context.view_layer.update()
    # glb leggero per il banco (< 10 MB): la stanza fino al 6%, i mobili al 20% dei triangoli; il .blend resta pieno
    rapporto = 0.06 if fg["pezzo"] == "stanza" else 0.2
    for o in dst.objects:
        if o is not None and o.type == "MESH": d = o.modifiers.new("dec", "DECIMATE"); d.ratio = rapporto
    g = os.path.abspath(os.path.join(out, "pezzi", f"{fg['n']:02d}-{fg['pezzo']}.glb"))
    bpy.ops.export_scene.gltf(filepath=g, export_format="GLB", use_selection=True, export_apply=True, export_vertex_color="ACTIVE")
    for o in dst.objects:
        if o is not None and o.type == "MESH": o.modifiers.clear()
    fg["glb"] = g
    evento(evento="pezzo", n=fg["n"], nome=fg["pezzo"], glb=g)

if __name__ == "__main__":
    esegui(sys.argv[1], sys.argv[2])
