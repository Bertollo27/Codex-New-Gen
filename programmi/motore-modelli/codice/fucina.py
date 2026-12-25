# Fucina del villaggio (edifici speciali, villaggio medievale, 25/12).
# Uso a sé:  python3 fucina.py SEME CARTELLA      (SCHEDE='{"disposizione":"tettoia_addossata","parti":["travaglio_per_ferrare"],"lusso":0.3}')
#   -> CARTELLA/fucina.blend + fucina.json (registro: scelte, misure, variabili con stato, righe dell'etichetta, agganci)
# Struttura minima nel codice: casa del fabbro, posto della forgia (tettoia addossata, tettoia staccata o bottega chiusa),
# forgia col mantice, incudine sul ceppo, parti di lavoro (travaglio, mola, rastrelliera, banco con la morsa), ciò che sta
# addosso (fuliggine, ferri appesi, cerchioni) e attorno (carbone, legna, carro, botte). Frequenze, «sposta», misure e
# coerenze dalla scheda ricerca-reale/schede-variabili/fucina.json (Southwater, incudini a blocco, ferro da bue).
# Riuso senza copiare: la casa da casa.py (scelte fissate dalla fucina), la forgia da forgia.py, i tetti delle tettoie da
# tetto.py, legna, carro e botte dai loro generatori; incudine, travaglio, mola, banco, rastrelliera e ferri sono fatti con
# l'accumulatore per materiale di annesso_geo.py (una maglia per materiale, trame in metri veri).
# Coordinate: casa centrata nell'origine, colmo lungo x, la strada verso y < 0; suolo a z = 0.
import math, os, sys, json, subprocess
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import edifici_speciali as E
import annesso_geo as G
from muro import lin, smooth, vrum

QUI = os.path.dirname(os.path.abspath(__file__))


def t_testa(seme, nu=256):
    """Testa di un ceppo (legno di testa): anelli lungo v (la v del tornio cresce col raggio), spacchi radiali lungo u."""
    tile = (0.6, 0.6); v = np.arange(nu) * tile[1] / nu; u = np.arange(nu) * tile[0] / nu
    Uu, Vv = np.meshgrid(u, v, indexing="ij"); g = G.rumore(nu, nu, 6, 6, seme)
    anelli = 0.5 + 0.5 * np.sin(2 * math.pi * (Vv + 0.004 * g) / 0.0045)
    spacco = smooth(2.2, 2.8, G.rumore(nu, nu, 1, 40, seme + 1)) * smooth(0.0, 0.25, Vv)
    col = lin(np.array([0.52, 0.4, 0.27])) * (0.78 + 0.16 * anelli + 0.08 * g)[..., None]
    col = col * (1 - 0.75 * spacco[..., None])
    col = col * (1 - 0.35 * smooth(0.35, 0.6, G.rumore(nu, nu, 20, 20, seme + 2)))[..., None]     # segni scuri di bruciato
    return dict(col=col, alt=0.0005 * anelli - 0.004 * spacco, tile=tile, ruvido=0.9, forza=1.0)


def t_ferro(seme, base=(0.1, 0.085, 0.075), ruggine=0.35, nu=256, tile=(0.4, 0.4), metallo=0.55, ruvido=0.7):
    """Ferro battuto: scaglia scura di forgia, ruggine a chiazze dove non si tocca (studio delle usure: ferro 0,53 lin. lucidato)."""
    g = G.rumore(nu, nu, 10, 10, seme); f = G.rumore(nu, nu, 3, 3, seme + 1)
    col = lin(np.array(base)) * (0.85 + 0.15 * g)[..., None]
    rug = smooth(0.7, 1.7, G.rumore(nu, nu, 18, 18, seme + 2) + 0.4 * f) * ruggine
    col = col * (1 - rug[..., None]) + lin(np.array([0.36, 0.17, 0.07])) * (0.8 + 0.2 * f)[..., None] * rug[..., None]
    return dict(col=col, alt=0.0004 * g + 0.0006 * rug, tile=tile, ruvido=ruvido, forza=0.8, metallo=metallo * (1 - 0.6 * float(ruggine)))


def t_acciaio(seme, nu=256):
    """Faccia dell'incudine: lucidata dal martello, graffi incrociati, bordi un po' più scuri."""
    tile = (0.4, 0.2); g = G.rumore(nu, nu, 2, 40, seme) * 0.5 + G.rumore(nu, nu, 40, 2, seme + 1) * 0.5
    col = lin(np.array([0.5, 0.5, 0.52])) * (0.85 + 0.12 * g)[..., None]
    return dict(col=col, alt=0.0002 * g, tile=tile, ruvido=0.3, forza=0.5, metallo=1.0)


def t_carbone(seme, nu=256):
    """Carbone di legna: nero bluastro con riflessi, fibre del legno ancora visibili, polvere grigia."""
    tile = (0.3, 0.3); g = G.rumore(nu, nu, 2, 24, seme); p = G.rumore(nu, nu, 14, 14, seme + 1)
    col = lin(np.array([0.05, 0.05, 0.055])) * (0.8 + 0.25 * g)[..., None]
    col = col + lin(np.array([0.2, 0.2, 0.2])) * smooth(1.0, 2.2, p)[..., None] * 0.6
    return dict(col=col, alt=0.002 * g + 0.002 * p, tile=tile, ruvido=0.55, forza=1.2, metallo=0.15)


def decalco(nome, O, ex, ey, w, h, rgba, seme=0):
    """Velo con trasparenza (fuliggine, colature) su un piano O + u·ex + v·ey, u in [0, w], v in [0, h]. rgba (nu, nv, 4) lineare."""
    import bpy
    O, ex, ey = (np.asarray(x, float) for x in (O, ex, ey))
    V = np.array([O, O + w * ex, O + w * ex + h * ey, O + h * ey])
    me = bpy.data.meshes.new(nome); me.from_pydata([tuple(p) for p in V], [], [(0, 1, 2, 3)]); me.update()
    uv = me.uv_layers.new(name="UV")
    for i, c in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]): uv.data[i].uv = c
    nu, nv = rgba.shape[:2]; img = bpy.data.images.new(nome, nu, nv, alpha=True, float_buffer=False)
    px = np.concatenate([E.srgb(np.clip(rgba[..., :3], 0, 1)), np.clip(rgba[..., 3:4], 0, 1)], -1).transpose(1, 0, 2)
    img.pixels.foreach_set(px.astype(np.float32).ravel()); img.file_format = "PNG"; img.pack()
    m = bpy.data.materials.new(nome); m.use_nodes = True; nt = m.node_tree; p = nt.nodes["Principled BSDF"]
    p.inputs["Roughness"].default_value = 0.95
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = img
    nt.links.new(tx.outputs["Color"], p.inputs["Base Color"]); nt.links.new(tx.outputs["Alpha"], p.inputs["Alpha"])
    try: m.blend_method = "BLEND"
    except Exception: pass
    try: m.surface_render_method = "BLENDED"
    except Exception: pass
    m.use_backface_culling = False
    me.materials.append(m); o = bpy.data.objects.new(nome, me); bpy.context.scene.collection.objects.link(o); return o


if __name__ == "__main__":
    import bpy, bmesh
    from schede import RegoleSchede, fattore_sposta
    from regole import RICERCA, CARTELLA_REGOLE
    import geo_acque as GA
    SEME, OUT = int(sys.argv[-2]), sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
    PARTI = os.path.join(OUT, "parti"); os.makedirs(PARTI, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _sc = json.loads(os.environ.get("SCHEDE", "{}") or "{}")
    # valori come «coppi» o «quercia» sono anche nomi di famiglie di schede degli studi: le scelte del pezzo si tolgono prima di RegoleSchede
    _gr = json.load(open(os.path.join(CARTELLA_REGOLE, "fucina.json"), encoding="utf-8"))["variabili"]["gruppi"]
    os.environ["SCHEDE"] = json.dumps({k: v for k, v in _sc.items() if k not in _gr and k != "copertura"})   # le scelte del pezzo non vanno alle schede comuni (quercia, coppi… sono famiglie di schede)
    R = RegoleSchede("fucina", SEME, lusso=_sc.get("lusso"))
    SC = {**R._scelte, **_sc}; LUS = R.lusso
    REG = json.load(open(os.path.join(CARTELLA_REGOLE, "fucina.json"), encoding="utf-8"))
    sv = json.load(open(os.path.join(RICERCA, "schede-variabili", "fucina.json"), encoding="utf-8")); CM = sv.get("caso_medio", "")
    contesto = {"V-LUS": R.scale.get("V-LUS"), "V-REG": SC.get("regione", "centro_europea"), "V-EPO": SC.get("epoca", "basso_medioevo"),
                "V-ABB": SC.get("abbandono", "abitato"), "V-STA": None}
    ETA = R.cursori.get("eta", 1.0); avvisi = []; stati = {}

    def var(sez, vid):
        for v in sv["sezioni"][sez]:
            if v["id"] == vid: return v
    def freq(sez, vid):
        out = {}
        for x in var(sez, vid)["valori"]:
            f = x.get("frequenza", 0.0)
            for cod, fatt in (x.get("sposta") or {}).items():
                if contesto.get(cod): f *= fattore_sposta(cod, fatt, contesto[cod], CM)
            out[x["id"]] = f
        return out
    def estrai(nome, sez, vid, ammessi=None, escludi=()):
        if nome in SC: return SC[nome]
        fq = freq(sez, vid); ids = [k for k in fq if (ammessi is None or k in ammessi) and k not in escludi] or list(ammessi or fq)
        p = np.array([max(fq.get(k, 0.0), 1e-6) for k in ids]); return ids[int(R.caso(nome).choice(len(ids), p=p / p.sum()))]
    def insieme(nome, sez, vid, escludi=(), massimo=3):
        if nome in SC: v = SC[nome]; return v if isinstance(v, list) else [x for x in str(v).split(",") if x]
        r = R.caso(nome); fq = freq(sez, vid)
        return [k for k, f in fq.items() if k not in escludi and r.random() < f * 1.5][:massimo]
    rr = np.random.default_rng(SEME + 5)

    # ================================================================== scelte, con le coerenze della scheda
    disp = estrai("disposizione", "forma_base", "disposizione")
    copertura = estrai("copertura", "materiali_finitura_decoro", "copertura", escludi=() if disp == "tettoia_staccata" else ("paglia",))
    if copertura == "paglia" and disp != "tettoia_staccata":
        avvisi.append("paglia sopra la forgia: la fucina passa alla tettoia staccata (coerenza fuoco_e_paglia)"); disp = "tettoia_staccata"
    corpo = estrai("corpo", "forma_base", "corpo")
    if disp == "tettoia_addossata" and corpo == "un_piano":
        corpo = "un_piano_e_soppalco"      # la tettoia addossata vuole il muro alto sotto la gronda della casa
    muro_s = estrai("muro", "materiali_finitura_decoro", "muro")
    parti = [p for p in insieme("parti", "struttura", "parti") if p != "niente"]
    addosso = [a for a in insieme("addosso", "sopra_addosso", "addosso") if a != "niente"]
    attorno = estrai("attorno", "attorno", "attorno")
    MANTO_TETTOIA = {"paglia": "scandole", "tegole_piane": "scandole", "ardesia": "lastre_di_pietra"}
    PEND_MIN = {"scandole": 17.0, "coppi": 16.0, "lastre_di_pietra": 15.0, "tegole_piane": 22.0, "ardesia": 22.0}

    L = G.Lavoro(SEME)
    LGQ = E.materiale("legno-quercia")
    L.materiale("legno", G.t_legno(SEME + 1, LGQ, 1.4 + 0.4 * ETA, tile=(0.3, 1.6)))
    L.materiale("legno_lavoro", G.sporca(G.t_legno(SEME + 2, LGQ, 1.1 + 0.3 * ETA, tile=(0.3, 1.2)), SEME + 3, [0.08, 0.07, 0.06], 0.45, macchia=10))
    L.materiale("ceppo", G.sporca(G.t_legno(SEME + 4, LGQ, 1.6, tile=(0.5, 1.0), segato=False), SEME + 5, [0.07, 0.06, 0.05], 0.35, macchia=8))
    L.materiale("testa", t_testa(SEME + 6))
    L.materiale("ferro", t_ferro(SEME + 7))
    L.materiale("ferro_rugginoso", t_ferro(SEME + 8, ruggine=0.75))
    L.materiale("acciaio", t_acciaio(SEME + 9))
    L.materiale("buco", G.t_tinta([0.02, 0.02, 0.02], 0.9))
    L.materiale("corda", G.t_tinta([0.55, 0.46, 0.32], 0.9))
    L.materiale("tela", G.sporca(G.t_tinta([0.62, 0.55, 0.42], 0.95), SEME + 10, [0.25, 0.2, 0.14], 0.5, macchia=6))
    L.materiale("carbone", t_carbone(SEME + 11))
    PIA = E.materiale("pietra-arenaria-bruna") if rr.random() < 0.6 else E.materiale("pietra-calcare-arenaria")
    L.materiale("mola", G.t_pietra(SEME + 12, PIA))
    rp = R.caso("pietra"); cand = [p for p in E.pietre() if "ardesia" not in p]
    PI = json.load(open(cand[int(rp.integers(len(cand)))], encoding="utf-8"))
    L.materiale("pietra", G.t_pietra(SEME + 13, PI))
    oggetti = []
    def aggiungi(x):
        if x is None: return
        if isinstance(x, (list, tuple)): oggetti.extend(o for o in x if o is not None)
        else: oggetti.append(x)
    agganci = {}

    # ================================================================== casa e forgia dai loro generatori (in parallelo)
    def avvia(script, seme, cart, schede):
        os.makedirs(cart, exist_ok=True)
        return subprocess.Popen([sys.executable, os.path.join(QUI, script), str(seme), cart], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                env={**os.environ, "SCHEDE": json.dumps(schede)})
    def aspetta(pr, script, cart):
        out, err = pr.communicate()
        if pr.returncode: raise RuntimeError(f"{script}: " + out[-600:] + err[-1500:])
        return json.load(open(os.path.join(cart, os.path.splitext(script)[0] + ".json"), encoding="utf-8"))
    casa_sc = {"pianta": "rettangolare", "piani": corpo, "verso_la_strada": "gronda_sulla_strada", "accostamento": "isolata",
               "muro": muro_s, "copertura": copertura, "porte": "carraia_più_pedonale" if disp == "bottega_chiusa" else "una",
               "finestre_per_lato": "una_o_due", "fuoco": "focolare_centrale_foro_nel_tetto" if disp == "bottega_chiusa" else "un_camino",
               "annessi": ["bottega_sulla_strada_con_banco"] if disp == "bottega_chiusa" else [],
               "dettagli": ["anello_per_legare_le_bestie"], "vicino": [], "recinto_della_casa": "nessuno", "decoro": "nessuno",
               "su_muri_e_tetto": (["edera_o_rampicante"] if "edera" in addosso else []), "stagione_e_meteo": "niente", "lusso": LUS}
    forgia_sc = {"posizione": "isolato_con_muretto" if disp == "tettoia_staccata" else "addossato_al_muro",
                 "cappa": "cappa_sul_muretto_dell_ugello" if False else "nessuna_fumo_dal_tetto", "posto": "tettoia_aperta" if disp != "bottega_chiusa" else "fucina",
                 "lusso": LUS}
    if forgia_sc["posizione"] == "isolato_con_muretto": forgia_sc["cappa"] = "nessuna_fumo_dal_tetto"
    cart_c, cart_f = os.path.join(PARTI, "casa"), os.path.join(PARTI, "forgia")
    pc = avvia("casa.py", SEME * 10 + 1, cart_c, casa_sc); pf = avvia("forgia.py", SEME * 10 + 2, cart_f, forgia_sc)
    extra = {}
    if attorno == "legna_accatastata": extra["legna"] = avvia("legna.py", SEME * 10 + 3, os.path.join(PARTI, "legna"), {})
    if attorno == "carro_da_riparare": extra["carro"] = avvia("carro.py", SEME * 10 + 4, os.path.join(PARTI, "carro"), {})
    if attorno == "botte_dell_acqua": extra["botte"] = avvia("botte.py", SEME * 10 + 5, os.path.join(PARTI, "botte"), {})
    JF = aspetta(pf, "forgia.py", cart_f); JC = aspetta(pc, "casa.py", cart_c)
    Lc = JC["regole"]["misure"]["lungo"]; Wc = JC["regole"]["misure"]["largo"]; SPc = JC["regole"]["misure"]["muro_spesso"]
    Hg = JC["regole"]["misure"]["muro_alto_gronda"]
    aggiungi(E.importa(os.path.join(cart_c, "casa.blend"), ("",), ("suolo", "terreno", "aia", "orto", "recinto", "vicino"), prefisso="casa_"))
    porte = JC.get("agganci", {}).get("porte", []); xp = porte[0]["centro"][0] if porte else 0.0
    AGF = JF["aggancio"]; foc = AGF["focolare"]; inc = AGF["incudine"]
    F_largo = foc["largo"]; X0f = foc["x"] - F_largo / 2 - 1.0; LARGO_f = JF["ingombro_m"][0]
    scarta_f = ("pavimento", "Point", "muro") if forgia_sc["posizione"] == "addossato_al_muro" else ("pavimento", "Point")

    def Rz(p, th): c, s = math.cos(th), math.sin(th); return np.array([p[0] * c - p[1] * s, p[0] * s + p[1] * c])
    def tetto_tettoia(nome, forma, manto, Lt, Pt, H, centro, pend, ruota=0.0, seme=0):
        cart = os.path.join(PARTI, "tetto_" + nome)
        sc = {"sul_tetto": ["niente"], "superficie": ["pulito"], "bordo": "niente", "pendenza": pend}
        j = E.tetto(SEME * 10 + 20 + seme, cart, forma, manto, Lt, Pt, H, sc)
        aggiungi(E.importa(os.path.join(cart, "tetto.blend"), E.TETTO_TIENI, E.TETTO_SCARTA, sposta=(centro[0], centro[1], 0.0), ruota_z=ruota, prefisso=f"{nome}_"))
        return j
    def palo(x, y, h, lato=0.18, seme=0, plinto=True):
        G.asse(L, "legno", (x, y, 0.12 if plinto else 0.0), (x, y, h), lato, lato, (1, 0, 0), SEME + seme, smusso=0.012, storta=0.01)
        if plinto: G.sasso(L, "pietra", (x, y, 0.06), (0.3, 0.3, 0.16), SEME + seme + 7, piatto=0.6, squadra=0.7)
    def saetta(p_palo, p_trave, seme):
        a, b = np.asarray(p_palo, float), np.asarray(p_trave, float); d = b - a
        su = np.cross(d, [0, 0, 1]); su = su if np.linalg.norm(su) > 1e-6 else np.array([1.0, 0, 0])
        G.asse(L, "legno", a, b, 0.11, 0.09, np.cross(d, su), SEME + seme, smusso=0.008)

    lato_lavoro = 1.0 if xp <= 0 else -1.0          # la forgia sta sulla metà del fronte senza la porta
    posti = {}
    # ================================================================== A) tettoia di lavoro addossata al fronte della casa
    if disp == "tettoia_addossata":
        D = R.misura("tettoia_profonda"); Hl = R.misura("tettoia_alta_gronda"); Hh = Hg - 0.18
        manto = MANTO_TETTOIA.get(copertura, copertura); pmin = PEND_MIN.get(manto, 17.0)
        if math.degrees(math.atan((Hh - Hl) / D)) < pmin:
            D = max(3.0, (Hh - Hl) / math.tan(math.radians(pmin)))
            if math.degrees(math.atan((Hh - Hl) / D)) < pmin: Hl = max(1.95, Hh - D * math.tan(math.radians(pmin)))
        pend = math.degrees(math.atan((Hh - Hl) / D))
        Lt = min(Lc - 0.3, max(LARGO_f + 2.2, 0.62 * Lc)); xc = lato_lavoro * (Lc / 2 - Lt / 2 - 0.15)
        y0, y1 = -Wc / 2 - D, -Wc / 2
        tetto_tettoia("tettoia", "una_falda", manto, Lt, D, Hl, (xc, (y0 + y1) / 2), pend, seme=1)
        yp = y0 + 0.15; n = max(2, int(Lt / 2.3) + 1)
        for i in range(n):
            x = xc - Lt / 2 + 0.15 + i * (Lt - 0.3) / (n - 1); palo(x, yp, Hl - 0.17, seme=20 + i)
            for s in (-1, 1):
                if (i == 0 and s < 0) or (i == n - 1 and s > 0): continue
                saetta((x, yp, Hl - 0.75), (x + s * 0.55, yp, Hl - 0.2), 40 + 2 * i + s)
            saetta((x, yp, Hl - 0.7), (x, yp + 0.5, Hl - 0.17 + 0.5 * math.tan(math.radians(pend)) - 0.05), 60 + i)
        G.asse(L, "legno", (xc - Lt / 2, yp, Hl - 0.08), (xc + Lt / 2, yp, Hl - 0.08), 0.18, 0.18, (0, 0, 1), SEME + 30, smusso=0.01)
        G.asse(L, "legno", (xc - Lt / 2, y1 - 0.08, Hh - 0.12), (xc + Lt / 2, y1 - 0.08, Hh - 0.12), 0.16, 0.14, (0, 0, 1), SEME + 31)
        tp = math.tan(math.radians(pend)); nr = int(Lt / 0.75)
        for i in range(nr + 1):                                           # puntoni sotto la falda, dal muro alla gronda
            x = xc - Lt / 2 + 0.1 + i * (Lt - 0.2) / nr
            za = Hh - 0.12 + 0.02; zb = Hl - 0.08 + 0.1
            G.asse(L, "legno", (x, y1 - 0.05, za), (x, yp - 0.25, zb - 0.25 * tp), 0.08, 0.1, (0, tp, 1), SEME + 70 + i, smusso=0.006)
        aggiungi(E.suolo("terra_tettoia", xc - Lt / 2 - 0.2, xc + Lt / 2 + 0.2, y0 - 0.3, y1, "terra_battuta", SEME + 80))
        # forgia contro il muro, all'estremo della tettoia lontano dalla porta
        xf = xc + lato_lavoro * (Lt / 2 - 0.3) - (X0f + LARGO_f if lato_lavoro > 0 else X0f)
        aggiungi(E.importa(os.path.join(cart_f, "forgia.blend"), ("",), scarta_f, sposta=(xf, y1, 0.0), prefisso="forgia_"))
        Pinc = np.array([xf + inc["x"], y1 + inc["y"]]); th_inc = 0.0
        Pfoc = np.array([xf + foc["x"], y1 + foc["y"]])
        posti["banco"] = (xc - lato_lavoro * (Lt / 2 - 1.3), y1 - 0.45, 0.0)
        posti["rastrelliera"] = (xc - lato_lavoro * (Lt / 2 - 0.35), y1, 0.0)
        posti["pertica"] = (xc, yp + 0.12, Hl - 0.3, 0.0)
        posti["travaglio"] = (xc - lato_lavoro * 0.4, y0 - 1.9, 0.0)
        posti["mola"] = (xc - lato_lavoro * (Lt / 2 + 1.1), y0 + 0.6, math.pi / 2)
        posti["cerchioni"] = (xc - lato_lavoro * (Lt / 2 + 0.25) * 0 - lato_lavoro * (Lt / 2 - 2.3), y1, 0.0)
        zona = (xc - Lt / 2 - 0.2, xc + Lt / 2 + 0.2, y0 - 0.3, y1)
        fuliggine = [("muro", (xf + X0f - 0.2, y1 - 0.04, 0.9), (1, 0, 0), (0, 0, 1), LARGO_f + 0.4, Hh - 0.9),
                     ("tetto", (xf + X0f - 0.3, y1 - 0.02, Hh - 0.24), (1, 0, 0), (0, -math.cos(math.radians(pend)), -math.sin(math.radians(pend))), LARGO_f + 0.6, 1.8)]
        stati["disposizione"] = f"costruito (tettoia {Lt:.1f} × {D:.1f} m, falda a {pend:.0f}°)"
        agganci["tettoia"] = {"x": [round(xc - Lt / 2, 2), round(xc + Lt / 2, 2)], "y": [round(y0, 2), round(y1, 2)], "gronda": round(Hl, 2), "muro": round(Hh, 2)}
    # ================================================================== B) tettoia staccata sopra la forgia isolata
    elif disp == "tettoia_staccata":
        Ws = R.misura("tettoia_staccata_larga"); Hs = R.misura("tettoia_alta_gronda") + 0.1
        span = -inc["y"] + 1.0; Ls = max(R.misura("tettoia_staccata_lunga"), span + 0.6)
        cx = Lc / 2 + 1.6 + Ls / 2; cy = 0.2
        manto = "lastre_di_pietra" if copertura == "paglia" and rr.random() < 0.4 else MANTO_TETTOIA.get(copertura, copertura)
        pend = max(PEND_MIN.get(manto, 18.0) + 6, 26.0)
        tetto_tettoia("tettoia", "capanna", manto, Ls, Ws, Hs, (cx, cy), pend, seme=2)
        xs = [cx - Ls / 2 + 0.15, cx, cx + Ls / 2 - 0.15] if Ls > 4.6 else [cx - Ls / 2 + 0.15, cx + Ls / 2 - 0.15]
        for j, sy in enumerate((-1, 1)):
            y = cy + sy * (Ws / 2 - 0.15)
            for i, x in enumerate(xs):
                palo(x, y, Hs - 0.17, seme=100 + 10 * j + i)
                for s in (-1, 1):
                    if (i == 0 and s < 0) or (i == len(xs) - 1 and s > 0): continue
                    saetta((x, y, Hs - 0.75), (x + s * 0.55, y, Hs - 0.2), 130 + 10 * j + 2 * i + s)
            G.asse(L, "legno", (cx - Ls / 2, y, Hs - 0.11), (cx + Ls / 2, y, Hs - 0.11), 0.18, 0.18, (0, 0, 1), SEME + 150 + j, smusso=0.01)
        for i, x in enumerate(xs):                                        # catene e monaco di ogni capriata
            G.asse(L, "legno", (x, cy - Ws / 2 + 0.05, Hs - 0.3), (x, cy + Ws / 2 - 0.05, Hs - 0.3), 0.16, 0.18, (0, 0, 1), SEME + 160 + i)   # catena sotto i dormienti
            hc = (Ws / 2) * math.tan(math.radians(pend))
            G.asse(L, "legno", (x, cy, Hs - 0.21), (x, cy, Hs + hc - 0.3), 0.14, 0.14, (1, 0, 0), SEME + 170 + i)                          # monaco
            for sy in (-1, 1):                                                                                                         # saettoni sotto la falda
                G.asse(L, "legno", (x, cy + sy * (Ws / 2 - 0.35), Hs - 0.22), (x, cy + sy * 0.08, Hs + hc - 0.42), 0.12, 0.14, (1, 0, 0), SEME + 180 + 2 * i + sy)
        aggiungi(E.suolo("terra_tettoia", cx - Ls / 2 - 0.3, cx + Ls / 2 + 0.3, cy - Ws / 2 - 0.3, cy + Ws / 2 + 0.3, "terra_battuta", SEME + 80))
        th = math.pi / 2                                                  # davanti della forgia verso est, mantice verso la casa
        o_ = np.array([cx - Ls / 2 + 0.35, cy])
        aggiungi(E.importa(os.path.join(cart_f, "forgia.blend"), ("",), scarta_f, sposta=(o_[0], o_[1], 0.0), ruota_z=th, prefisso="forgia_"))
        Pinc = o_ + Rz([inc["x"], inc["y"]], th); th_inc = th; Pfoc = o_ + Rz([foc["x"], foc["y"]], th)
        posti["banco"] = (cx + 0.2, cy + Ws / 2 - 0.55, math.pi)
        posti["rastrelliera"] = (Lc / 2, 1.2, -math.pi / 2)
        posti["pertica"] = (cx, cy - Ws / 2 + 0.27, Hs - 0.3, 0.0)
        posti["travaglio"] = (cx, cy - Ws / 2 - 2.2, 0.0)
        posti["mola"] = (cx + Ls / 2 + 1.1, cy - 0.8, math.pi / 2)
        posti["cerchioni"] = (Lc / 2, -0.8, -math.pi / 2)
        zona = (cx - Ls / 2 - 0.3, cx + Ls / 2 + 0.3, cy - Ws / 2 - 0.3, cy + Ws / 2 + 0.3)
        hc = (Ws / 2) * math.tan(math.radians(pend))
        fuliggine = [("tetto", (Pfoc[0] - 1.2, cy - 0.02, Hs + hc - 0.1), (1, 0, 0), (0, -math.cos(math.radians(pend)), -math.sin(math.radians(pend))), 2.4, Ws / 2 * 0.9),
                     ("tetto2", (Pfoc[0] + 1.2, cy + 0.02, Hs + hc - 0.1), (-1, 0, 0), (0, math.cos(math.radians(pend)), -math.sin(math.radians(pend))), 2.4, Ws / 2 * 0.9)]
        stati["disposizione"] = f"costruito (tettoia {Ls:.1f} × {Ws:.1f} m su {2 * len(xs)} pali)"
        agganci["tettoia"] = {"x": [round(cx - Ls / 2, 2), round(cx + Ls / 2, 2)], "y": [round(cy - Ws / 2, 2), round(cy + Ws / 2, 2)], "gronda": round(Hs, 2)}
    # ================================================================== C) bottega chiusa: forgia dentro, contro il muro di fondo
    else:
        y_in = Wc / 2 - SPc; xf = -lato_lavoro * 0.0 + lato_lavoro * 0.6 - (X0f + LARGO_f / 2)
        aggiungi(E.importa(os.path.join(cart_f, "forgia.blend"), ("",), scarta_f, sposta=(xf, y_in, 0.0), prefisso="forgia_"))
        Pinc = np.array([xf + inc["x"], y_in + inc["y"]]); th_inc = 0.0; Pfoc = np.array([xf + foc["x"], y_in + foc["y"]])
        posti["banco"] = (-lato_lavoro * (Lc / 2 - 1.6), -Wc / 2 - 0.5, 0.0)
        posti["rastrelliera"] = (lato_lavoro * (Lc / 2 - 0.6), -Wc / 2, 0.0)
        posti["pertica"] = (lato_lavoro * (Lc / 4), -Wc / 2 - 0.12, 2.1, 0.0)
        posti["travaglio"] = (lato_lavoro * Lc * 0.2, -Wc / 2 - 2.6, 0.0)
        posti["mola"] = (lato_lavoro * (Lc / 2 + 1.0), -Wc / 2 + 0.5, math.pi / 2)
        posti["cerchioni"] = (-lato_lavoro * (Lc / 2 - 0.4) * 0 + lato_lavoro * (Lc / 2 - 1.6), -Wc / 2, 0.0)
        zona = (-Lc / 2, Lc / 2, -Wc / 2 - 1.2, -Wc / 2)
        fuliggine = [("muro", (xf + X0f - 0.2, y_in - 0.04, 0.9), (1, 0, 0), (0, 0, 1), LARGO_f + 0.4, Hg - 1.0)]
        stati["disposizione"] = "costruito (forgia dentro contro il muro di fondo, fumo dal foro del tetto, portone e banco sul fronte)"
    agganci["forgia"] = {"focolare": [round(float(Pfoc[0]), 2), round(float(Pfoc[1]), 2)], "incudine": [round(float(Pinc[0]), 2), round(float(Pinc[1]), 2)]}

    # ================================================================== incudine sul ceppo (sempre: coerenza «incudine»)
    def incudine(P2, th, seme):
        r = np.random.default_rng(seme)
        l, w, h = R.misura("incudine_lunga"), R.misura("incudine_larga"), R.misura("incudine_alta")
        rc = R.misura("ceppo_diametro") / 2; Hc = R.misura("piano_incudine") - h
        cx, cy = float(P2[0]), float(P2[1]); ex = np.array([math.cos(th + math.pi / 2), math.sin(th + math.pi / 2), 0.0])
        ey = np.array([-ex[1], ex[0], 0.0]); C = np.array([cx, cy, 0.0])
        prof = [(0, 0), (rc * 1.06, 0.0), (rc * 1.05, 0.04), (rc * 0.99, 0.2), (rc * 1.0, Hc * 0.7), (rc * 0.98, Hc - 0.015), (rc * 0.96, Hc)]
        G.tornio(L, "ceppo", prof, (cx, cy, 0.0), k=22, seme=seme, irr=0.05)
        G.tornio(L, "testa", [(rc * 0.96, Hc), (rc * 0.5, Hc + 0.004), (0.0, Hc + 0.002)], (cx, cy, 0.0), k=22, seme=seme, irr=0.05)
        for zb in ((Hc - 0.12,) if r.random() < 0.6 else (Hc - 0.12, 0.18)):   # cerchiature di ferro contro lo spacco
            G.tornio(L, "ferro_rugginoso", [(rc * 0.99 + 0.002, zb), (rc * 0.99 + 0.007, zb + 0.004), (rc * 0.99 + 0.007, zb + 0.036), (rc * 0.99 + 0.002, zb + 0.04)], (cx, cy, 0.0), k=26)
        # corpo a blocco con la vita stretta (anvilfire: forma libera, corno e coda appena accennati)
        z0 = Hc + 0.002; zm = z0 + 0.55 * h; hh = h
        pr = [(-0.45 * l, 0), (-0.32 * l, 0.08 * hh), (-0.27 * l, 0.36 * hh), (-0.3 * l, 0.55 * hh), (-0.42 * l, 0.78 * hh), (-0.5 * l, 0.92 * hh), (-0.5 * l, hh),
              (0.5 * l, hh), (0.5 * l, 0.92 * hh), (0.42 * l, 0.78 * hh), (0.3 * l, 0.55 * hh), (0.27 * l, 0.36 * hh), (0.32 * l, 0.08 * hh), (0.45 * l, 0)]
        prof2 = np.array([(px, -(pz - 0.55 * hh)) for px, pz in pr])
        Pw = np.array([C + np.array([0, 0, zm]) + s * ey for s in np.linspace(-w / 2 * 1.15, w / 2 * 1.15, 6)])
        sc = np.array([0.82, 0.97, 1.0, 1.0, 0.97, 0.82])
        G.estrudi(L, "ferro", Pw, prof2, scala=np.c_[np.ones(6), np.ones(6)] * 1.0, su=ex)
        # faccia lucida (piastra sottile appena sopra), foro quadro e foro tondo
        fa = np.array([(-0.49 * l, -0.004), (0.49 * l, -0.004), (0.49 * l, 0.004), (-0.49 * l, 0.004)])
        Pf = np.array([C + np.array([0, 0, z0 + hh + 0.002]) + s * ey for s in (-w * 0.56, w * 0.56)])
        G.estrudi(L, "acciaio", Pf, fa, su=ex)
        for (u_, d_, nm) in ((0.32 * l, 0.024, "q"), (0.2 * l, 0.012, "t")):
            c_ = C + np.array([0, 0, z0 + hh + 0.0065]) + u_ * ex
            pq = G.rettangolo(d_, d_, 0.0005) if nm == "q" else G.tondo(d_ / 2, 10)
            G.estrudi(L, "buco", np.array([c_ - ey * 0.0005, c_ + ey * 0.0005]) if False else np.array([c_, c_ + np.array([0, 0, 0.0008])]), pq, su=ex)
        corno = LUS > 0.3 and r.random() < 0.55
        if corno:                                                        # corno corto, un po' piegato verso il basso
            n_ = 9; t = np.linspace(0, 1, n_)
            P = np.array([C + np.array([0, 0, z0 + hh * 0.8]) + (0.49 * l + 0.55 * l * tt) * ex - np.array([0, 0, 0.04 * tt * tt]) for tt in t])
            G.estrudi(L, "ferro", P, G.tondo(hh * 0.19, 14), scala=np.c_[1 - 0.85 * t, (1 - 0.85 * t) * 0.85], su=ey)
        # quattro grappe di ferro che la tengono sul ceppo
        for su_ in (-1, 1):
            for sv_ in (-1, 1):
                a = C + su_ * 0.38 * l * ex + sv_ * (w * 0.62) * ey
                G.estrudi(L, "ferro_rugginoso", np.array([a + np.array([0, 0, z0 + 0.05]), a + sv_ * 0.035 * ey + np.array([0, 0, z0 + 0.05]),
                                                          a + sv_ * 0.035 * ey + np.array([0, 0, z0 - 0.07])]), G.rettangolo(0.012, 0.012, 0.002), su=ex, tappi=True)
        # martello e tenaglie appoggiati sul ceppo
        a = C + 0.28 * ey * 1.6 + np.array([0, 0, Hc + 0.012]) - 0.08 * ex
        G.estrudi(L, "legno_lavoro", np.array([a, a + 0.34 * ex + 0.06 * ey]), G.tondo(0.014, 8), su=np.array([0, 0, 1.0]))
        hc_ = a + 0.34 * ex + 0.06 * ey
        G.estrudi(L, "ferro", np.array([hc_ - 0.045 * ey, hc_ + 0.065 * ey]), G.rettangolo(0.032, 0.032, 0.004), su=ex)
        return {"faccia_z": round(z0 + hh, 3), "corno": corno, "lunga": round(l, 3)}
    info_inc = incudine(Pinc, th_inc, SEME + 300)
    stati["incudine"] = "costruito (blocco su ceppo" + (", corno corto)" if info_inc["corno"] else ", senza corno)")

    # ================================================================== parti di lavoro
    def loc(p):                                                          # (x, y, rot) del posto -> funzione locale -> mondo
        x, y, th = p[0], p[1], p[-1]; c, s = math.cos(th), math.sin(th)
        return lambda u, v, z: np.array([x + u * c - v * s, y + u * s + v * c, z])
    def travaglio(p, seme):
        r = np.random.default_rng(seme); T = loc(p)
        Lt_, Wt, Ht, Pp = R.misura("travaglio_lungo"), R.misura("travaglio_largo"), R.misura("travaglio_alto"), R.misura("travaglio_palo")
        ex = T(1, 0, 0) - T(0, 0, 0); ey = T(0, 1, 0) - T(0, 0, 0)
        for su in (-1, 1):
            for sv in (-1, 1):
                G.asse(L, "legno", T(su * Lt_ / 2, sv * Wt / 2, -0.3), T(su * Lt_ / 2, sv * Wt / 2, Ht), Pp, Pp, ex, seme + su * 3 + sv, smusso=0.02, storta=0.01)
        for sv in (-1, 1):                                               # traverse dei fianchi e cappello
            for z in (0.85, 1.42):
                G.asse(L, "legno", T(-Lt_ / 2 - 0.12, sv * (Wt / 2 + Pp / 2 + 0.05), z), T(Lt_ / 2 + 0.12, sv * (Wt / 2 + Pp / 2 + 0.05), z), 0.1, 0.16, ey * sv, seme + 10 + int(z * 10) + sv, smusso=0.01, insella=0.01)
            G.asse(L, "legno", T(-Lt_ / 2 - 0.25, sv * Wt / 2, Ht + 0.09), T(Lt_ / 2 + 0.25, sv * Wt / 2, Ht + 0.09), 0.18, 0.18, (0, 0, 1), seme + 20 + sv, smusso=0.015)
        for su in (-1, 1):
            G.asse(L, "legno", T(su * Lt_ / 2, -Wt / 2 - 0.2, Ht + 0.27), T(su * Lt_ / 2, Wt / 2 + 0.2, Ht + 0.27), 0.18, 0.18, (0, 0, 1), seme + 25 + su, smusso=0.015)
        # davanti: traversa bassa, collare (due stanti per il collo) e giogo dove si legano le corna
        G.asse(L, "legno", T(Lt_ / 2, -Wt / 2, 0.55), T(Lt_ / 2, Wt / 2, 0.55), 0.14, 0.16, ex, seme + 30)
        for sv in (-1, 1):
            G.asse(L, "legno", T(Lt_ / 2 + 0.02, sv * 0.13, 0.55), T(Lt_ / 2 + 0.02, sv * 0.13, Ht), 0.1, 0.12, ex, seme + 31 + sv)
        G.asse(L, "legno", T(Lt_ / 2 + 0.1, -Wt / 2 - 0.15, 1.22), T(Lt_ / 2 + 0.1, Wt / 2 + 0.15, 1.22), 0.12, 0.2, ex, seme + 34, insella=0.02)
        G.asse(L, "legno", T(-Lt_ / 2, -Wt / 2, 0.9), T(-Lt_ / 2, Wt / 2, 0.9), 0.14, 0.16, ex, seme + 35)
        # due subbi con le manovelle e la ventriera di tela che passa sotto la pancia
        zr = Ht - 0.22
        for sv in (-1, 1):
            y_ = sv * (Wt / 2 - Pp / 2 - 0.04)
            G.verga(L, "legno_lavoro", np.array([T(-Lt_ / 2 - 0.2, y_, zr), T(Lt_ / 2 + 0.2, y_, zr)]), 0.075, seme + 40 + sv, rastrema=0.0, k=10)
            xm = Lt_ / 2 + 0.2
            for k in range(4):
                a_ = k * math.pi / 4
                G.asse(L, "legno_lavoro", T(xm + 0.05, y_ - 0.33 * math.cos(a_), zr - 0.33 * math.sin(a_)), T(xm + 0.05, y_ + 0.33 * math.cos(a_), zr + 0.33 * math.sin(a_)), 0.035, 0.04, ex, seme + 45 + k)
        nu, nv = 9, 17; uu = np.linspace(-0.32, 0.32, nu); vv = np.linspace(-1, 1, nv)
        sag = 0.62 + r.uniform(-0.08, 0.08)
        Pt = np.array([[T(u, v_ * (Wt / 2 - Pp / 2 - 0.04 - 0.07), zr - 0.06 - sag * (1 - v_ * v_) + 0.02 * math.sin(u * 9)) for v_ in vv] for u in uu])
        UVt = np.stack(np.meshgrid(uu, vv * Wt / 2, indexing="ij"), -1)
        G.foglio(L, "tela", nu, nv, Pt, UVt)
        # ferratoio: palo basso di lato col braccio dove si appoggia il piede
        G.asse(L, "legno", T(Lt_ / 2 - 0.45, -Wt / 2 - 0.55, -0.2), T(Lt_ / 2 - 0.45, -Wt / 2 - 0.55, 0.62), 0.16, 0.16, ex, seme + 50, smusso=0.015)
        G.asse(L, "legno_lavoro", T(Lt_ / 2 - 0.45, -Wt / 2 - 0.55, 0.62), T(Lt_ / 2 - 0.45, -Wt / 2 - 0.05, 0.6), 0.1, 0.1, ex, seme + 51)
        for k in range(3):                                               # anelli di ferro e corde ai pali
            c_ = T(Lt_ / 2, (-1) ** k * Wt / 2, 0.95 + 0.25 * k)
            G.tornio(L, "ferro_rugginoso", [(0.045, -0.006), (0.05, 0.0), (0.045, 0.006), (0.04, 0.0), (0.045, -0.006)], tuple(c_ + ex * (Pp / 2 + 0.03)), k=12)
        G.verga(L, "corda", np.array([T(Lt_ / 2 + 0.1, 0.25, 1.22), T(Lt_ / 2 + 0.22, 0.3, 1.0), T(Lt_ / 2 + 0.18, 0.36, 0.7)]), 0.012, seme + 55, rastrema=0.0, k=6)
        if False:                                                        # tettuccio di tavole: tolto (sembrava una panca), da rifare da una foto
            for sv in (-1, 1):
                for k in range(int((Wt / 2 + 0.35) / 0.2)):
                    y_a = sv * k * 0.2; y_b = sv * (k * 0.2 + 0.2)
                    G.asse(L, "legno", T(-Lt_ / 2 - 0.35, sv * (k * 0.2 + 0.1), Ht + 0.75 - (k * 0.2 + 0.1) * 0.75), T(Lt_ / 2 + 0.35, sv * (k * 0.2 + 0.1), Ht + 0.75 - (k * 0.2 + 0.1) * 0.75),
                           0.21, 0.025, (0, sv * 0.6, 1), seme + 60 + 10 * k + sv, smusso=0.003)
            for su in (-1, 1):
                G.asse(L, "legno", T(su * Lt_ / 2, 0, Ht + 0.36), T(su * Lt_ / 2, 0, Ht + 0.72), 0.12, 0.12, ex, seme + 90 + su)
            stati["travaglio_per_ferrare"] = "costruito (con tettuccio di tavole)"
    def mola(p, seme):
        T = loc(p); ex = T(1, 0, 0) - T(0, 0, 0); ey = T(0, 1, 0) - T(0, 0, 0)
        D_, t_ = R.misura("mola_diametro"), R.misura("mola_spessa"); Lm, Wm, zr = 1.05, 0.36, 0.78
        for su in (-1, 1):
            for sv in (-1, 1):
                G.asse(L, "legno", T(su * (Lm / 2 - 0.05), sv * (Wm / 2 + 0.03), 0), T(su * (Lm / 2 - 0.05) + su * 0.08, sv * (Wm / 2 + 0.1), zr), 0.08, 0.08, ex, seme + su * 2 + sv)
        for sv in (-1, 1):
            G.asse(L, "legno_lavoro", T(-Lm / 2, sv * Wm / 2, zr - 0.34), T(Lm / 2, sv * Wm / 2, zr - 0.34), 0.34, 0.04, ey * sv, seme + 10 + sv, smusso=0.004)
        for su in (-1, 1):
            G.asse(L, "legno_lavoro", T(su * Lm / 2, -Wm / 2 - 0.02, zr - 0.34), T(su * Lm / 2, Wm / 2 + 0.02, zr - 0.34), 0.34, 0.04, ex * su, seme + 14 + su)
        G.asse(L, "legno_lavoro", T(-Lm / 2, 0, zr - 0.5), T(Lm / 2, 0, zr - 0.5), Wm, 0.04, (0, 0, 1), seme + 17)
        aggiungi(GA.acqua_piana(f"acqua_mola{seme}", [tuple(T(u, v, 0)[:2]) for u, v in ((-Lm / 2 + 0.03, -Wm / 2 + 0.03), (Lm / 2 - 0.03, -Wm / 2 + 0.03), (Lm / 2 - 0.03, Wm / 2 - 0.03), (-Lm / 2 + 0.03, Wm / 2 - 0.03))],
                                 zr - 0.2, seme, colore=(0.12, 0.1, 0.08), torbida=0.85, onde=0.001))
        za = zr - 0.2 - 0.1 + D_ / 2                                     # la pietra pesca 10 cm nell'acqua
        for sv in (-1, 1):                                               # spalle con la sede dell'albero
            G.asse(L, "legno", T(0, sv * (Wm / 2 + 0.05), zr - 0.4), T(0, sv * (Wm / 2 + 0.05), za + 0.06), 0.12, 0.06, ey * sv, seme + 20 + sv)
        G.estrudi(L, "mola", np.array([T(0, -t_ / 2, za), T(0, t_ / 2, za)]), G.tondo(D_ / 2, 48, 0.006, seme), su=ex)
        G.estrudi(L, "ferro", np.array([T(0, -Wm / 2 - 0.12, za), T(0, Wm / 2 + 0.12, za)]), G.rettangolo(0.035, 0.035, 0.004), su=ex)
        G.estrudi(L, "ferro", np.array([T(0, Wm / 2 + 0.12, za), T(0, Wm / 2 + 0.16, za), T(0, Wm / 2 + 0.16, za + 0.28), T(0, Wm / 2 + 0.32, za + 0.28)]),
                  G.tondo(0.012, 8), su=ex)
        G.verga(L, "legno_lavoro", np.array([T(0, Wm / 2 + 0.2, za + 0.28), T(0, Wm / 2 + 0.34, za + 0.28)]), 0.02, seme + 30, rastrema=0.0)
    def banco(p, seme):
        r = np.random.default_rng(seme); T = loc(p); ex = T(1, 0, 0) - T(0, 0, 0); ey = T(0, 1, 0) - T(0, 0, 0)
        Lb, Wb, Hb = 1.9, 0.55, 0.82
        G.asse(L, "legno_lavoro", T(-Lb / 2, 0, Hb - 0.045), T(Lb / 2, 0, Hb - 0.045), Wb, 0.09, (0, 0, 1), seme, smusso=0.012)
        for su in (-1, 1):
            for sv in (-1, 1):
                G.asse(L, "legno", T(su * (Lb / 2 - 0.15), sv * (Wb / 2 - 0.08), 0), T(su * (Lb / 2 - 0.15), sv * (Wb / 2 - 0.08), Hb - 0.09), 0.1, 0.1, ex, seme + su * 2 + sv)
            G.asse(L, "legno", T(su * (Lb / 2 - 0.15), -Wb / 2 + 0.08, 0.18), T(su * (Lb / 2 - 0.15), Wb / 2 - 0.08, 0.18), 0.08, 0.06, ex, seme + 8 + su)
        G.asse(L, "legno", T(-Lb / 2 + 0.15, Wb / 2 - 0.08, 0.18), T(Lb / 2 - 0.15, Wb / 2 - 0.08, 0.18), 0.08, 0.06, ey, seme + 12)
        # morsa a gamba sul davanti, a sinistra del banco (sinistra del fabbro che guarda il banco)
        xm = -Lb / 2 + 0.25; yf = -Wb / 2 - 0.03
        G.asse(L, "ferro", T(xm, yf - 0.02, 0.0), T(xm, yf - 0.02, Hb + 0.07), 0.07, 0.04, ey * -1, seme + 20, smusso=0.005)
        G.asse(L, "ferro", T(xm, yf - 0.09, 0.3), T(xm, yf - 0.09, Hb + 0.07), 0.065, 0.035, ey * -1, seme + 21, smusso=0.005)
        G.estrudi(L, "ferro", np.array([T(xm, yf + 0.05, Hb - 0.08), T(xm, yf - 0.22, Hb - 0.08)]), G.tondo(0.016, 10), su=ex)
        G.estrudi(L, "ferro", np.array([T(xm - 0.17, yf - 0.2, Hb - 0.08), T(xm + 0.17, yf - 0.2, Hb - 0.08)]), G.tondo(0.01, 8), su=ey)
        G.estrudi(L, "ferro", np.array([T(xm, yf - 0.06, 0.3), T(xm, yf - 0.06, 0.33)]), G.rettangolo(0.03, 0.1, 0.003), su=ex)
        # attrezzi sul piano: tenaglie, martelli, verghe e un ferro da cavallo
        for k in range(int(r.integers(3, 6))):
            u0 = r.uniform(-Lb / 2 + 0.5, Lb / 2 - 0.2); v0 = r.uniform(-Wb / 2 + 0.08, Wb / 2 - 0.08); a_ = r.uniform(0, math.pi)
            d = np.array([math.cos(a_), math.sin(a_)]); z_ = Hb + 0.008
            if k % 3 == 0:
                G.estrudi(L, "ferro", np.array([T(u0 - 0.25 * d[0], v0 - 0.25 * d[1], z_), T(u0 + 0.25 * d[0], v0 + 0.25 * d[1], z_)]), G.rettangolo(0.014, 0.014, 0.002), su=(0, 0, 1))
            elif k % 3 == 1:
                G.estrudi(L, "legno_lavoro", np.array([T(u0, v0, z_ + 0.007), T(u0 + 0.3 * d[0], v0 + 0.3 * d[1], z_ + 0.007)]), G.tondo(0.014, 8), su=(0, 0, 1))
                pp = T(u0 + 0.3 * d[0], v0 + 0.3 * d[1], z_ + 0.016)
                G.estrudi(L, "ferro", np.array([pp - 0.05 * (d[1] * ex - d[0] * ey) * -1, pp + 0.06 * (d[1] * ex - d[0] * ey) * -1]), G.rettangolo(0.03, 0.03, 0.004), su=(0, 0, 1))
            else:
                for s in (-1, 1):
                    G.estrudi(L, "ferro", np.array([T(u0, v0, z_ + 0.004), T(u0 + 0.32 * math.cos(a_ + s * 0.06), v0 + 0.32 * math.sin(a_ + s * 0.06), z_ + 0.004)]), G.rettangolo(0.012, 0.008, 0.002), su=(0, 0, 1))
    def ferro_cavallo(c, en, eu, seme, bue=False):
        """Ferro appeso nel piano (eu orizzontale, verticale z), en = verso fuori dal muro."""
        c = np.asarray(c, float); ez = np.array([0, 0, 1.0])
        if not bue:
            r_ = R.misura("ferro_cavallo_lungo") / 2; a = np.linspace(math.radians(-60), math.radians(240), 22)
            P = np.array([c + r_ * (math.cos(t) * eu + math.sin(t) * ez) * np.array([1, 1, 1]) * (1 + 0.08 * math.sin(t)) for t in a])
            G.estrudi(L, "ferro_rugginoso", P, G.rettangolo(0.007, 0.022, 0.002), su=en)
        else:                                                             # mezzo ferro da bue: piastra trapezia con l'uncino
            lb = R.misura("ferro_bue_lungo")
            prof = np.array([(-0.028, -lb / 2), (0.022, -lb / 2), (0.028, lb / 2 - 0.01), (0.0, lb / 2), (-0.028, lb / 2 - 0.02)])
            G.estrudi(L, "ferro_rugginoso", np.array([c, c + en * 0.006]), np.c_[prof[:, 1], prof[:, 0]], su=ez)
            G.estrudi(L, "ferro_rugginoso", np.array([c + ez * lb / 2, c + ez * (lb / 2 + 0.03) + en * 0.02]), G.rettangolo(0.012, 0.004, 0.001), su=eu)
    def pertica(p, seme):
        r = np.random.default_rng(seme); x, y, z, th = p
        eu = np.array([math.cos(th), math.sin(th), 0.0]); en = np.array([-eu[1], eu[0], 0.0]) * -1
        a = np.array([x, y, z]) - eu * 0.8; b = np.array([x, y, z]) + eu * 0.8
        G.verga(L, "legno_lavoro", np.array([a, b]), 0.02, seme, rastrema=0.0)
        n = int(r.integers(6, 12))
        for k in range(n):
            c = a + (b - a) * (0.08 + 0.84 * k / max(1, n - 1)) - np.array([0, 0, 0.075])
            ferro_cavallo(c + en * 0.012 * ((k % 2) - 0.5), en, eu, seme + k, bue=r.random() < 0.35)
    def rastrelliera(p, seme):
        r = np.random.default_rng(seme); T = loc(p); ex = T(1, 0, 0) - T(0, 0, 0)
        for z in (0.45, 1.55):
            G.asse(L, "legno", T(-0.55, -0.07, z), T(0.55, -0.07, z), 0.08, 0.06, (0, 0, 1), seme + int(z * 10))
            for su in (-1, 1): G.asse(L, "legno", T(su * 0.45, -0.035, z), T(su * 0.45, 0.0, z), 0.06, 0.06, ex, seme + 3 + su)
        for k in range(int(r.integers(8, 15))):
            u = r.uniform(-0.48, 0.48); top = r.uniform(1.2, 2.1); q = r.random()
            pr = G.tondo(r.uniform(0.008, 0.014), 8) if q < 0.5 else G.rettangolo(r.uniform(0.012, 0.03), r.uniform(0.008, 0.016), 0.001)
            G.estrudi(L, "ferro_rugginoso" if r.random() < 0.6 else "ferro", np.array([T(u + r.uniform(-0.04, 0.04), -0.34, 0.0), T(u, -0.12 + 0.0, top)]), pr, su=ex)
    def cerchioni(p, seme):
        r = np.random.default_rng(seme); T = loc(p)
        for k in range(int(r.integers(2, 4))):
            R_ = r.uniform(0.45, 0.7); inc_ = math.radians(r.uniform(8, 14)); u0 = k * 0.12
            th = np.linspace(0, 2 * math.pi, 49)
            P = np.array([T(u0 + R_ * math.cos(t) * 0.0 + (R_ * math.cos(t)), -(R_ * (1 + math.sin(t))) * math.sin(inc_) - 0.05 - 0.03 * k, R_ * (1 + math.sin(t)) * math.cos(inc_) + 0.01) for t in th])
            G.estrudi(L, "ferro_rugginoso", P, G.rettangolo(0.055, 0.012, 0.002), su=(0, 0, 1), tappi=False)
    def carbone_mucchio(c, seme):
        r = np.random.default_rng(seme); R_ = r.uniform(0.6, 0.95); H_ = r.uniform(0.35, 0.55)
        prof = [(R_ * (1 - t) ** 0.8 + 0.001, H_ * (1 - (1 - t) ** 2.2) if t < 1 else H_) for t in np.linspace(0, 1, 12)]
        prof = [(R_ * 1.05, 0.0)] + [(rr_, zz) for rr_, zz in prof] + [(0.0, H_)]
        G.tornio(L, "carbone", prof, (c[0], c[1], -0.01), k=28, seme=seme, irr=0.12)
        for k in range(160):
            a = r.uniform(0, 2 * math.pi); t = r.uniform(0, 1) ** 0.7; rr_ = R_ * t * 1.02
            z_ = H_ * (1 - t ** (1 / 0.8)) ** 1.0 * 0.98 if t < 1 else 0.0
            G.sasso(L, "carbone", (c[0] + rr_ * math.cos(a), c[1] + rr_ * math.sin(a), max(0.0, H_ * (1 - (t) ** 2) - 0.005)),
                    (r.uniform(0.04, 0.1), r.uniform(0.03, 0.06), r.uniform(0.025, 0.045)), seme + k, sud=1, squadra=0.5)

    for pz in parti:
        try:
            if pz == "travaglio_per_ferrare": travaglio(posti["travaglio"], SEME + 400); stati.setdefault(pz, "costruito")
            elif pz == "mola_a_manovella": mola(posti["mola"], SEME + 450); stati[pz] = "costruito"
            elif pz == "rastrelliera_dei_ferri": rastrelliera(posti["rastrelliera"], SEME + 470); stati[pz] = "costruito"
            elif pz == "banco_con_morsa": banco(posti["banco"], SEME + 490); stati[pz] = "costruito"
        except Exception as e:
            stati[pz] = f"non costruito ({str(e)[:80]})"
    for a in addosso:
        try:
            if a == "ferri_appesi": pertica(posti["pertica"], SEME + 520); stati[a] = "costruito (ferri da cavallo e mezzi ferri da bue)"
            elif a == "cerchioni_appoggiati": cerchioni(posti["cerchioni"], SEME + 540); stati[a] = "costruito"
            elif a == "edera": stati[a] = "costruito (edera della casa)"
            elif a == "fuliggine_sul_muro_e_sul_tetto":
                for k, (nm, O_, ex_, ey_, w_, h_) in enumerate(fuliggine):
                    nu, nv = 256, max(64, int(256 * h_ / w_)); U, V = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv), indexing="ij")
                    sopra = V if nm.startswith("muro") else 1 - V                      # più denso verso l'alto (dove il fumo si ferma)
                    lat = np.exp(-((U - 0.5) / 0.32) ** 2)
                    g = vrum(U.shape, 24, SEME + 560 + k) * 0.5 + vrum(U.shape, 6, SEME + 561 + k) * 0.5
                    a_ = np.clip((sopra ** 1.6) * lat * (0.75 + 0.35 * g), 0, 1) * 0.85
                    a_ = a_ * smooth(0.0, 0.08, U) * smooth(1.0, 0.92, U)
                    rgba = np.concatenate([np.ones(U.shape + (3,)) * lin(np.array([0.025, 0.022, 0.02])), a_[..., None]], -1)
                    aggiungi(decalco(f"fuliggine_{nm}", O_, ex_, ey_, w_, h_, rgba))
                stati[a] = "costruito (velo di nero fumo sopra la forgia)"
        except Exception as e:
            stati[a] = f"non costruito ({str(e)[:80]})"

    # ================================================================== attorno
    stato_att = "costruito"
    x_att = -lato_lavoro * (Lc / 2 + 1.8); y_att = -Wc / 2 - 1.2
    try:
        if attorno == "mucchio_di_carbone":
            carbone_mucchio((x_att, y_att + 0.4), SEME + 600)
        elif attorno in ("legna_accatastata", "carro_da_riparare", "botte_dell_acqua"):
            nome = {"legna_accatastata": "legna", "carro_da_riparare": "carro", "botte_dell_acqua": "botte"}[attorno]
            aspetta(extra[nome], nome + ".py", os.path.join(PARTI, nome))
            pos = {"legna": (-lato_lavoro * (Lc / 2 - 1.2), Wc / 2 + 0.6, 0.0), "carro": (x_att - lato_lavoro * 1.0, y_att - 1.0, 0.4), "botte": (x_att * 0.95, -Wc / 2 - 0.6, 0.0)}[nome]
            aggiungi(E.importa(os.path.join(PARTI, nome, nome + ".blend"), ("",), ("suolo", "terreno", "pavimento", "impronta"), sposta=pos[:2] + (0.0,), ruota_z=pos[2], prefisso=nome + "_"))
        elif attorno == "niente": stato_att = "non si applica"
    except Exception as e:
        stato_att = f"non costruito ({str(e)[:80]})"; avvisi.append("attorno: " + str(e)[:200])

    # ================================================================== suolo
    m = 6.0; bx = (-Lc / 2 - m, Lc / 2 + m + (8.0 if disp == "tettoia_staccata" else 0.0), -Wc / 2 - m, Wc / 2 + m * 0.6)
    aggiungi(E.suolo("suolo", bx[0], bx[1], bx[2], bx[3], "erba", SEME + 700, buchi=[(-Lc / 2 + 0.05, Lc / 2 - 0.05, -Wc / 2 + 0.05, Wc / 2 - 0.05), (zona[0] + 0.25, zona[1] - 0.25, zona[2] + 0.25, zona[3] - 0.25)]))   # il buco più stretto della terra: niente fessure
    nuovi = L.costruisci("fucina"); aggiungi(nuovi)
    for o in nuovi:                                                       # facce tutte verso fuori (estrusioni e tappi)
        bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()

    # ================================================================== salvataggio e registro
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "fucina.blend"))
    mesh = [o for o in bpy.context.scene.objects if o.type == "MESH" and not o.name.startswith(("suolo", "terra_", "acqua", "fuliggine"))]
    lo_, hi_ = E.ingombro(mesh)
    gr = REG["variabili"]["gruppi"]
    def voce(nome, valore, st=None):
        if st is None: st = "non si applica" if valore in (None, [], "non_si_applica") else "costruito"
        return {"variabile": gr[nome], "valore": valore, "stato": st, "valori_non_costruibili": []}
    def st_lista(v):
        if not v: return None
        bad = [p for p in v if not str(stati.get(p, "costruito")).startswith("costruito")]
        return "costruito" if not bad else "; ".join(f"{p}: {stati[p]}" for p in bad)
    R.registro["scelte"].update({"disposizione": disp, "corpo": corpo, "parti": parti, "addosso": addosso, "attorno": attorno, "muro": muro_s,
                                 "copertura": copertura, "forgia": JF["regole"]["scelte"], "incudine": info_inc})
    R.registro["variabili"] = {"disposizione": voce("disposizione", disp), "corpo": voce("corpo", corpo), "parti": voce("parti", parti or ["niente"], st_lista(parti) or "costruito"),
                               "addosso": voce("addosso", addosso or ["niente"], st_lista(addosso) or "costruito"), "attorno": voce("attorno", attorno, stato_att if attorno != "niente" else "costruito"),
                               "muro": voce("muro", muro_s), "manto": voce("manto", copertura)}
    q = lambda v: (", ".join(v) if isinstance(v, list) else str(v)).replace("_", " ") if v else ""
    fs = JF["regole"]["scelte"]
    righe = [f"{hi_[0] - lo_[0]:.1f} × {hi_[1] - lo_[1]:.1f} m, alto {hi_[2]:.1f} m",
             " · ".join(x for x in (q(disp), q(corpo)) if x),
             " · ".join(x for x in ("forgia " + q(fs.get("focolare")), q(fs.get("mantice")), "incudine" + (" col corno" if info_inc["corno"] else " a blocco")) if x),
             " · ".join(x for x in (q(parti), q(addosso)) if x) or "solo forgia e incudine",
             " · ".join(x for x in (q(muro_s), q(copertura), q(attorno)) if x)]
    json.dump({"seme": SEME, "regole": R.registro, "avvisi": avvisi, "stati": stati, "righe_pezzo": righe, "agganci": agganci,
               "ingombro_m": [round(float(hi_[0] - lo_[0]), 2), round(float(hi_[1] - lo_[1]), 2), round(float(hi_[2]), 2)],
               "origine": "centro della casa a terra, strada verso y negativo"},
              open(os.path.join(OUT, "fucina.json"), "w"), indent=1, ensure_ascii=False, default=float)
    print("FUCINA OK", disp, corpo, parti, addosso, attorno, muro_s, copertura, *avvisi)
