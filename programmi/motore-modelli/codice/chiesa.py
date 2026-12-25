# Chiesa o cappella del villaggio (edifici speciali, villaggio medievale, 25/12).
# Uso a sé:  python3 chiesa.py SEME CARTELLA      (SCHEDE='{"pianta":"navata_e_abside","campanile":"a_vela_sulla_facciata","lusso":0.3}')
#   -> CARTELLA/chiesa.blend + chiesa.json (registro: scelte, misure, variabili con stato, righe dell'etichetta, agganci)
# Struttura minima nel codice: celle (navata, coro, abside) che scendono verso est, campanile (vela o torre), portale,
# finestre, contrafforti, coronamento, parti, ciò che sta addosso e attorno. Frequenze, «sposta» e coerenze dalla scheda
# ricerca-reale/schede-variabili/chiesa.json (misure di Escomb, Heath, High Worsall); misure d'uso in regole/chiesa.json.
# Riuso senza copiare: murature (muro.py, muro_facce.py) e aperture in edifici_speciali.py; tetti da tetto.py; battenti
# del portale da porta.py; chiusura delle finestre da finestra.py; alberi da albero.py.
# Coordinate: facciata (ovest) a x = 0, asse della navata lungo +x verso est, y di traverso (sud a y < 0), suolo a z = 0.
import math, os, sys, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import edifici_speciali as E
from muro import lin, smooth, vrum


if __name__ == "__main__":
    import bpy, mathutils
    from schede import RegoleSchede, fattore_sposta
    from regole import RICERCA, CARTELLA_REGOLE
    SEME, OUT = int(sys.argv[-2]), sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
    PARTI = os.path.join(OUT, "parti"); os.makedirs(PARTI, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)              # niente cubo di partenza
    _sc = json.loads(os.environ.get("SCHEDE", "{}") or "{}")
    R = RegoleSchede("chiesa", SEME, lusso=_sc.get("lusso"))
    SC = R._scelte; LUS = R.lusso
    REG = json.load(open(os.path.join(CARTELLA_REGOLE, "chiesa.json"), encoding="utf-8"))
    sv = json.load(open(os.path.join(RICERCA, "schede-variabili", "chiesa.json"), encoding="utf-8")); CM = sv.get("caso_medio", "")
    contesto = {"V-LUS": R.scale.get("V-LUS"), "V-REG": SC.get("regione", "centro_europea"), "V-EPO": SC.get("epoca", "basso_medioevo"),
                "V-ABB": SC.get("abbandono", "abitato"), "V-STA": None}
    USURA, ETA = R.cursori.get("usura", 1.0), R.cursori.get("eta", 1.0)
    avvisi = []; stato_var = {}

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
    def insieme(nome, sez, vid, escludi=(), almeno_uno=True):
        if nome in SC: v = SC[nome]; return v if isinstance(v, list) else [x for x in str(v).split(",") if x]
        r = R.caso(nome); fq = freq(sez, vid)
        out = [k for k, f in fq.items() if k not in escludi and r.random() < f * 1.6]
        if not out and almeno_uno:
            ids = [k for k in fq if k not in escludi]; p = np.array([fq[k] for k in ids]); out = [ids[int(r.choice(len(ids), p=p / p.sum()))]]
        return out

    # ---- scelte (coerenze della scheda: celle che scendono, vela sul timpano, finestre uguali, marcapiano sotto le finestre)
    pianta = estrai("pianta", "forma_base", "pianta")
    camp_esc = ("torre_sopra_il_coro", "a_vela_sull_arco_del_coro") if pianta == "cappella_a_una_cella" else ()
    campanile = estrai("campanile", "forma_base", "campanile", escludi=camp_esc)
    portale = estrai("portale", "forma_base", "portale")
    posizione = "in_facciata" if campanile == "torre_in_facciata" else estrai("posizione_portale", "forma_base", "posizione_portale")
    finestre = estrai("finestre", "struttura", "finestre")
    contrafforti = estrai("contrafforti", "struttura", "contrafforti")
    coronamento = estrai("coronamento", "struttura", "coronamento")
    parti = insieme("parti", "struttura", "parti", almeno_uno=False)
    if pianta == "cappella_a_una_cella" and "sacrestia" in parti: parti.remove("sacrestia")
    if campanile == "torre_in_facciata" and "oculo_in_facciata" in parti: parti.remove("oculo_in_facciata")
    if posizione == "in_facciata" and "portico" in parti and campanile == "torre_in_facciata": parti.remove("portico")
    addosso = insieme("addosso", "sopra_addosso", "addosso", escludi=("niente",))
    if campanile == "nessuno" and "campana_visibile" in addosso: addosso.remove("campana_visibile")
    attorno = estrai("attorno", "attorno", "attorno")
    muro_s = estrai("muro", "materiali_finitura_decoro", "muro")
    finitura = estrai("finitura", "materiali_finitura_decoro", "finitura")
    cantonali = estrai("cantonali", "materiali_finitura_decoro", "cantonali")
    manto = estrai("manto", "materiali_finitura_decoro", "manto")
    decoro = estrai("decoro", "materiali_finitura_decoro", "decoro",
                    escludi=() if portale == "architrave_e_lunetta" else ("affresco_in_lunetta",))
    rp = R.caso("pietra"); cand = [p for p in E.pietre() if "ardesia" not in p and "basalto" not in p]
    PI = json.load(open(cand[int(rp.integers(len(cand)))], encoding="utf-8"))
    TAGLIO = None
    if cantonali == "pietra_squadrata_chiara":
        TAGLIO = E.materiale("pietra-calcare-chiaro" if "calcare-chiaro" not in PI["id"] else "pietra-arenaria-bruna")
        TAGLIO = dict(TAGLIO, tinte=[[min(1, c * 1.06) for c in t] for t in TAGLIO["tinte"]])
    if decoro == "conci_bicromi":
        E.BICROMIA.update(attiva=True, scura=E.materiale(REG["pietra_scura_bicromia"]))
    strati = [s for s in ("muschio_e_licheni", "edera", "intonaco_caduto") if s in addosso]

    # ---- misure
    W = R.misura("navata_larga"); SP = R.misura("muro_spesso"); HW = R.misura("muro_alto_navata")
    if pianta == "cappella_a_una_cella":
        L = R.misura("cappella_lunga"); W = min(W, 6.2); HW = HW * 0.85
    else:
        L = max(R.misura("navata_lunga"), W * 1.6)
    wc = W * R.misura("coro_su_navata_larga"); lc = wc * R.misura("coro_lungo_su_largo"); HWc = HW * R.misura("coro_alto_su_navata")
    if campanile == "torre_sopra_il_coro": lc = wc
    ha_coro = pianta in ("navata_e_coro_quadrato", "navata_coro_e_abside")
    ha_abside = pianta in ("navata_e_abside", "navata_coro_e_abside")
    ra = (wc if pianta == "navata_coro_e_abside" else W) * R.misura("abside_raggio_su_navata_larga")
    if pianta == "navata_coro_e_abside": ra = min(ra, wc / 2 - 0.05)
    else: ra = min(ra, W / 2 - 0.35)
    HWa = (HWc if ha_coro else HW * R.misura("coro_alto_su_navata")) * 0.95
    UM = R.misura("umido_al_piede") * (0.6 + 0.4 * ETA)
    R.registro["misure"].update({"navata_lunga": round(L, 2), "navata_larga": round(W, 2), "muro_spesso": round(SP, 2), "muro_alto": round(HW, 2)})

    M = E.Muratura(REG["muro_per_scheda"][muro_s], PI, SEME * 10 + 1, finitura=finitura, strati=strati,
                   cantonali=(cantonali == "pietra_squadrata_chiara") or muro_s in ("pietrame", "pietra_a_corsi"), pietra_taglio=TAGLIO,
                   du=0.006, eta=ETA, umido=UM)
    sud = E.Muratura(M.tipo, PI, M.seme, finitura, strati, M.cantonali, TAGLIO, du=0.006, eta=ETA, umido=UM); sud.nord = 0.2
    M.nord = 0.9
    oggetti = []
    def aggiungi(x):
        if x is None: return
        if isinstance(x, (list, tuple)): oggetti.extend(o for o in x if o is not None)
        else: oggetti.append(x)

    # ---- tetti (dal generatore dei tetti): navata, coro; pendenza letta dal registro del tetto
    sup_tetto = ["muschio"] if "muschio_e_licheni" in addosso else ["pulito"]
    sc_tetto = {"sul_tetto": ["niente"], "superficie": sup_tetto, "bordo": "niente", "colmo": None}
    sc_tetto = {k: v for k, v in sc_tetto.items() if v is not None}
    TN = E.tetto(SEME * 10 + 2, os.path.join(PARTI, "tetto_navata"), "capanna", manto, L, W, HW, sc_tetto)
    PEND = math.radians(TN["regole"]["misure"]["pendenza"]); TA = math.tan(PEND)
    apice = HW + W / 2 * TA
    aggiungi(E.importa(os.path.join(PARTI, "tetto_navata", "tetto.blend"), ("",), (), sposta=(L / 2, 0, 0), prefisso="tetto_navata_"))
    if ha_coro and campanile != "torre_sopra_il_coro":
        TC = E.tetto(SEME * 10 + 3, os.path.join(PARTI, "tetto_coro"), "capanna", manto, lc + SP * 0.5, wc, HWc,
                     {**sc_tetto, "pendenza": TN["regole"]["misure"]["pendenza"]})
        aggiungi(E.importa(os.path.join(PARTI, "tetto_coro", "tetto.blend"), ("",), (), sposta=(L + lc / 2 - SP * 0.25, 0, 0), prefisso="tetto_coro_"))
        PEND_C = math.radians(TC["regole"]["misure"]["pendenza"]); apice_c = HWc + wc / 2 * math.tan(PEND_C)

    # ---- porta del portale (dal generatore delle porte): la sua misura dà il vano
    testata_p = REG["porta_per_portale"][portale]
    tipo_p = "a_due_battenti" if (W > 5.2 and LUS > 0.3) or portale == "arco_a_ordini" else "a_un_battente"
    JP = E.lancia("porta.py", SEME * 10 + 4, os.path.join(PARTI, "porta"),
                  {"tipo": tipo_p, "testata": testata_p, "attorno": "nessuno", "accessori": ["anello_o_battiporta"] if LUS > 0.2 else [],
                   "addosso": "croce_o_segno_di_benedizione" if R.caso("croce_porta").random() < 0.3 else "niente", "lusso": LUS})
    bat = E.importa(os.path.join(PARTI, "porta", "porta.blend"), ("battente", "Torus"), (), prefisso="porta_")
    lo, hi = E.ingombro(bat); WP = float(hi[0] - lo[0]) + 0.01; HP = float(hi[2]); SPP = JP["regole"]["misure"].get("spessore_muro") or 0.6
    for o in bat: bpy.context.scene.collection.objects.unlink(o)        # si rimontano dopo nel vano
    def vano_porta(u, z=0.0):
        a = dict(u=u, z=z, w=WP, testata={"arco_a_tutto_sesto": "tutto_sesto", "arco_a_sesto_acuto": "acuto"}.get(testata_p, "dritta"),
                 ghiera=R.misura("ghiera_portale"), spalla="dritta", passo_conci=0.24)
        a["h"] = HP - (WP / 2 if a["testata"] == "tutto_sesto" else 0) if a["testata"] != "acuto" else HP - math.sqrt((1.7 * WP / 2) ** 2 - (WP / 2 - 1.7 * WP / 2) ** 2)
        if portale == "arco_a_ordini": a.update(ordini=2 if LUS < 0.5 else 3, passo_ordini=R.misura("passo_ordini"), zig_zag=decoro == "portale_scolpito")
        if portale == "architrave_e_lunetta": a.update(lunetta=True, ghiera=0.3, affresco=decoro == "affresco_in_lunetta")
        if portale == "arco_semplice" and decoro == "portale_scolpito": a.update(ordini=1, passo_ordini=R.misura("passo_ordini"), zig_zag=True)
        return a

    # ---- finestre (dal generatore delle finestre): chiusura della luce; il vano lo dà la scheda della chiesa (Escomb)
    chius = [c for lim, c in REG["chiusura_per_lusso"] if LUS >= lim][-1]
    forma_f = REG["finestra_per_tipo"][finestre]
    JF = E.lancia("finestra.py", SEME * 10 + 5, os.path.join(PARTI, "finestra"),
                  {"forma": forma_f, "chiusura": chius, "scuri": "nessuno", "cornice": "nessuna", "accessori": [], "addosso": "niente",
                   "attorno": "muro_pieno", "lusso": LUS})
    wf = R.misura("finestra_larga_fuori") * (1.0 if finestre != "feritoie" else 0.7); hf = R.misura("finestra_alta_fuori") * (1.0 if finestre != "feritoie" else 1.25)
    zf = R.misura("davanzale_alto") * (HW / 5.2); zf = min(zf, HW - hf - wf / 2 - 0.5)
    rap = R.misura("strombo_dentro_su_fuori")
    def vani_finestra(u, z=None, scala=1.0):
        z = zf if z is None else z; w = wf * scala; h = hf * scala
        base = dict(z=z, testata="tutto_sesto", h=h, spalla="strombata", rapporto=rap, ghiera=R.misura("ghiera_finestra"), passo_conci=0.17,
                    davanzale=False, stipite_largo=(0.16, 0.26), stipite_alto=(0.18, 0.26), finestra=True)
        if finestre == "bifore":
            w1 = w * 0.85; return [dict(base, u=u - w1 / 2 - 0.09, w=w1, gruppo=u), dict(base, u=u + w1 / 2 + 0.09, w=w1, gruppo=u)]
        return [dict(base, u=u, w=w)]
    luce_tmpl = E.importa(os.path.join(PARTI, "finestra", "finestra.blend"), ("luce",), (), prefisso="tmpl_")
    for o in luce_tmpl: bpy.context.scene.collection.objects.unlink(o)
    lo_l, hi_l = E.ingombro(luce_tmpl) if luce_tmpl else (np.zeros(3), np.ones(3))
    frac_luce = float(np.clip(((lo_l[1] + hi_l[1]) / 2) / max(JF["regole"]["misure"].get("spessore_muro", 0.6), 0.1), 0.08, 0.5))
    montate = []
    def monta_finestre(ap):
        """Chiusura della luce di finestra.py scalata al vano (vetri, tela o corno), nel piano a frac dello spessore."""
        gruppi = {}
        for a in ap:
            if a.get("finestra"): gruppi.setdefault(a.get("gruppo", id(a)), []).append(a)
        for g, aa in gruppi.items():
            x0 = min(a["u"] - a["w"] / 2 for a in aa); x1 = max(a["u"] + a["w"] / 2 for a in aa); a = aa[0]
            mw = a["mondo"]; t = np.array(mw["t"]); n = np.array(mw["n"]); c = np.array(mw["centro"]) + t * ((x0 + x1) / 2 - a["u"])
            sx = (x1 - x0) / max(hi_l[0] - lo_l[0], 0.05); sz = (a["Hd"] - 0.0) / max(hi_l[2] - lo_l[2], 0.05)
            prof = mw["spesso"] * frac_luce
            for o in luce_tmpl:
                k = o.copy(); k.data = o.data.copy(); bpy.context.scene.collection.objects.link(k)
                Mx = (mathutils.Matrix.Translation((c[0] - n[0] * prof, c[1] - n[1] * prof, mw["z0"] + a["z"])) @
                      mathutils.Matrix.Rotation(math.atan2(t[1], t[0]), 4, "Z") @ mathutils.Matrix.Diagonal((sx, 1, sz, 1)) @
                      mathutils.Matrix.Translation((-(lo_l[0] + hi_l[0]) / 2, -(lo_l[1] + hi_l[1]) / 2, -lo_l[2])))
                k.matrix_world = Mx @ o.matrix_world; montate.append(k); oggetti.append(k)
    def monta_porta(a):
        mw = a["mondo"]; t = np.array(mw["t"]); n = np.array(mw["n"]); c = np.array(mw["centro"])
        prof = a.get("rientro", 0.0) + (mw["spesso"] - a.get("rientro", 0.0)) * 0.62 - SPP * 0.62
        for o in bat:
            k = o.copy(); k.data = o.data.copy(); bpy.context.scene.collection.objects.link(k)
            k.matrix_world = (mathutils.Matrix.Translation((c[0] - n[0] * prof, c[1] - n[1] * prof, mw["z0"] + a["z"])) @
                              mathutils.Matrix.Rotation(math.atan2(t[1], t[0]), 4, "Z")) @ o.matrix_world
            oggetti.append(k)

    # ---- contrafforti e lesene: posizioni lungo i fianchi (angoli e metà, Heath) da cui le finestre stanno lontane
    lesene_u = []
    if contrafforti != "nessuno":
        nmez = max(1, int(round(L / 6.5)))
        lesene_u = [L * k / (nmez + 1) for k in range(1, nmez + 1)]
    cw = R.misura("contrafforte_largo")
    def posti_finestre(Lw, n, evita, margine=1.0):
        if n <= 0: return []
        us = [margine + (Lw - 2 * margine) * (k + 0.5) / n for k in range(n)]
        out = []
        for u in us:
            for e, half in evita:
                if abs(u - e) < half + wf + 0.25: u = e + math.copysign(half + wf + 0.3, u - e)
            if margine * 0.6 < u < Lw - margine * 0.6: out.append(u)
        return out

    # ---- decori della faccia: archetti pensili sotto la gronda, meridiana sul fianco sud
    def decori_fianco(alto_muro, meridiana=False):
        def f(U, V, dep, col, salva):
            if coronamento == "archetti_pensili":
                s = R.misura("archetto_luce"); hb = alto_muro - 0.22; r0 = s / 2
                xx = (U % s) - s / 2; zz = V - (hb - r0 - 0.06)
                rr = np.hypot(xx, np.maximum(zz, 0)); anello = (zz >= 0) & (rr >= r0 - 0.05) & (rr <= r0 + 0.02)
                peduccio = (np.abs(np.abs(xx) - s / 2) < 0.045) & (zz < 0.0) & (zz > -0.16)
                fascia = (V > hb - 0.05) & (V < hb + 0.04)
                mm = (anello | peduccio | fascia) & (V < alto_muro)
                pid = np.floor(U / s).astype(int) + np.where(fascia, 5000, 0) + np.where(peduccio, 9000, 0)
                bd = np.where(anello, np.minimum(rr - r0 + 0.05, r0 + 0.02 - rr), np.where(fascia, np.minimum(V - hb + 0.05, hb + 0.04 - V), 0.02))
                dep, col = E._blocchi(U, V, mm, pid, bd, M.taglio, SEME + 777, dep, col, sporgi=0.035)
                salva = salva | mm
            if meridiana and "meridiana" in parti:
                cx = U.max() * 0.62; cz = min(alto_muro - 1.0, 4.9 * alto_muro / 6.0); rr = np.hypot(U - cx, V - cz); th = np.arctan2(cz - V, U - cx)
                m = (rr < 0.26) & (V <= cz)
                raggi = (np.abs(((th / (math.pi / 12)) + 0.5) % 1 - 0.5) < 0.04 * 0.26 / np.maximum(rr, 0.02)) & m & (rr > 0.03)
                bordo = (np.abs(rr - 0.25) < 0.006) & (V <= cz)
                col = np.where(m[..., None], col * 0.9 + 0.1 * lin(np.array([0.85, 0.82, 0.74])), col)
                col = np.where((raggi | bordo)[..., None], col * 0.45, col); dep = np.where(raggi | bordo, dep - 0.003, dep)
            return dep, col, salva
        return f

    # ================================================================== NAVATA
    tf = lambda u, half=W / 2: HW + (half - np.abs(np.asarray(u) - half)) * TA - 0.03
    piatto = lambda h: (lambda u: np.full(np.shape(u), h, float))
    # facciata (da nord a sud: l'esterno a ovest)
    ap_f = []
    if posizione == "in_facciata" and campanile != "torre_in_facciata": ap_f.append(vano_porta(W / 2))
    z_sopra = (HP + R.misura("ghiera_portale") if ap_f else 0) + 0.9
    if "oculo_in_facciata" in parti and apice - z_sopra > 1.6:
        ro = min(0.45, (apice - z_sopra - 0.8) / 2); ap_f.append(dict(u=W / 2, z=z_sopra, w=2 * ro, h=ro, testata="tondo", ghiera=0.2, passo_conci=0.16,
                                                                       spalla="strombata", rapporto=1.5, finestra=True))
    elif campanile != "torre_in_facciata" and apice - z_sopra > hf + 1.2:
        ap_f += vani_finestra(W / 2, z=max(z_sopra, zf))
    if "finestrelle_nel_timpano" in parti:
        zt = apice - 1.5
        for du_ in (-0.45, 0.45): ap_f.append(dict(u=W / 2 + du_, z=zt, w=0.16, h=0.45, testata="tutto_sesto", ghiera=0.12, passo_conci=0.14, spalla="strombata", rapporto=1.6, finestra=True, gruppo=f"t{du_}"))
    o_, ap_f = E.parete("facciata", (0, W / 2), (0, -W / 2), 0.0, tf, M, ap_f, SP, SEME * 10 + 11, teste=(True, True)); aggiungi(o_)
    porte = [a for a in ap_f if not a.get("finestra")]
    monta_finestre(ap_f)
    # fianco sud
    ap_s = []; u_porta_sud = None
    if posizione == "sul_fianco_sud":
        u_porta_sud = L * 0.28 if not ha_coro else L * 0.3; ap_s.append(vano_porta(u_porta_sud))
    n_fin = max(1, int(round((L - 2) / R.misura("passo_finestre"))))
    evita = [(u, cw / 2 + 0.2) for u in lesene_u] + ([(u_porta_sud, WP / 2 + 0.6)] if u_porta_sud else [])
    for u in posti_finestre(L, n_fin, evita): ap_s += vani_finestra(u)
    o_, ap_s = E.parete("fianco_sud", (0, -W / 2), (L, -W / 2), 0.0, piatto(HW), sud, ap_s, SP, SEME * 10 + 12, teste=(True, True),
                        decori=decori_fianco(HW, meridiana=True)); aggiungi(o_)
    porte += [a for a in ap_s if not a.get("finestra")]; monta_finestre(ap_s)
    # fianco nord (meno finestre: il lato freddo, Escomb ne ha una)
    ap_n = []
    for u in posti_finestre(L, max(1, n_fin - 1), [(L - u, h) for u, h in evita]): ap_n += vani_finestra(u)
    o_, ap_n = E.parete("fianco_nord", (L, W / 2), (0, W / 2), 0.0, piatto(HW), M, ap_n, SP, SEME * 10 + 13, teste=(True, True),
                        decori=decori_fianco(HW)); aggiungi(o_)
    monta_finestre(ap_n)
    # muro est della navata: arco del coro se c'è una cella dopo, altrimenti finestra
    ap_e = []
    if ha_coro or ha_abside:
        wi = (wc if ha_coro else 2 * ra) - 2 * SP * 0.9
        ap_e.append(dict(u=W / 2, z=0.0, w=max(1.2, wi * 0.8), h=min(HWc if ha_coro else HWa, HW) * 0.68, testata="tutto_sesto", ghiera=0.0, stipiti=False, spalla="dritta"))
    else:
        ap_e += vani_finestra(W / 2, z=zf * 0.9)
    o_, ap_e = E.parete("muro_est", (L, -W / 2), (L, W / 2), 0.0, tf, M, ap_e, SP, SEME * 10 + 14, teste=(True, True)); aggiungi(o_)
    monta_finestre(ap_e)
    agganci = {"celle": [{"nome": "navata", "forma": "rettangolo", "x0": SP, "x1": L - SP, "y0": -W / 2 + SP, "y1": W / 2 - SP, "pavimento": 0.0, "gronda": HW}]}
    fine_est = L

    # ================================================================== CORO
    if ha_coro:
        torre_c = campanile == "torre_sopra_il_coro"
        Ht_c = max(apice + 3.5, R.misura("campanile_alto") * 0.8) if torre_c else HWc
        tfc = (lambda u, half=wc / 2: HWc + (half - np.abs(np.asarray(u) - half)) * math.tan(PEND_C) - 0.03) if not torre_c else piatto(Ht_c)
        ap_cs, ap_cn, ap_ce = [], [], []
        ap_cs += vani_finestra(lc / 2, z=min(zf, HWc - hf - 0.8) if not torre_c else min(zf, HWc - hf - 0.8))
        if not ha_abside: ap_ce += vani_finestra(wc / 2, z=min(zf, HWc - hf - 0.6))
        if torre_c:
            zb = Ht_c - 2.4
            for lst, LL in ((ap_cs, lc), (ap_cn, lc), (ap_ce, wc)):
                lst.append(dict(u=LL / 2, z=zb, w=0.62, h=1.2, testata="tutto_sesto", ghiera=0.2, spalla="dritta", finestra=False, campanaria=True))
        o_, ap_cs = E.parete("coro_sud", (L - 0.02, -wc / 2), (L + lc, -wc / 2), 0.0, piatto(Ht_c), sud, ap_cs, SP * 0.9, SEME * 10 + 21, teste=(False, True)); aggiungi(o_)
        o_, ap_ce = E.parete("coro_est", (L + lc, -wc / 2), (L + lc, wc / 2), 0.0, tfc, M, ap_ce, SP * 0.9, SEME * 10 + 22, teste=(True, True),
                             interno=not ha_abside or True); aggiungi(o_)
        o_, ap_cn = E.parete("coro_nord", (L + lc, wc / 2), (L - 0.02, wc / 2), 0.0, piatto(Ht_c), M, ap_cn, SP * 0.9, SEME * 10 + 23, teste=(True, False)); aggiungi(o_)
        if torre_c:
            o_, _ = E.parete("torre_coro_ovest", (L, wc / 2), (L, -wc / 2), 0.0, piatto(Ht_c), M, [dict(u=wc / 2, z=Ht_c - 2.4, w=0.62, h=1.2, testata="tutto_sesto", ghiera=0.2, spalla="dritta")],
                             SP * 0.9, SEME * 10 + 24, teste=(True, True), interno=False); aggiungi(o_)
            TT = E.tetto(SEME * 10 + 25, os.path.join(PARTI, "tetto_torre"), "piramide_alta", manto if manto != "paglia" else "scandole", lc, wc, Ht_c, {**sc_tetto})
            aggiungi(E.importa(os.path.join(PARTI, "tetto_torre", "tetto.blend"), ("",), (), sposta=(L + lc / 2, 0, 0), prefisso="tetto_torre_"))
        for lst in (ap_cs, ap_ce, ap_cn): monta_finestre(lst)
        agganci["celle"].append({"nome": "coro", "forma": "rettangolo", "x0": L, "x1": L + lc - SP * 0.9, "y0": -wc / 2 + SP * 0.9, "y1": wc / 2 - SP * 0.9, "pavimento": 0.17, "gronda": HWc})
        fine_est = L + lc

    # ================================================================== ABSIDE (muro tondo, semicono)
    if ha_abside:
        C = (fine_est - 0.02, 0.0)
        ap_a = []
        n_a = 1 if ra < 2.2 or LUS < 0.25 else 3
        La = math.pi * ra
        for k in range(n_a): ap_a += vani_finestra(La * (k + 1) / (n_a + 1), z=min(zf, HWa - hf - 0.7))
        o_, ap_a = E.parete("abside", None, None, 0.0, piatto(HWa), M, ap_a, SP * 0.9, SEME * 10 + 31, arco=(C, ra, -math.pi / 2, math.pi / 2)); aggiungi(o_)
        monta_finestre(ap_a)
        # tetto a semicono dal generatore dei tetti (forma «semicono»: lato piatto a x = 0, mezzo cerchio verso x > 0)
        TA_ = E.tetto(SEME * 10 + 32, os.path.join(PARTI, "tetto_abside"), "semicono", manto, 2 * ra, 2 * ra, HWa,
                      {**sc_tetto, "raggio": ra + SP * 0.0, "pendenza": TN["regole"]["misure"]["pendenza"]})
        aggiungi(E.importa(os.path.join(PARTI, "tetto_abside", "tetto.blend"), ("",), (), sposta=(C[0], 0, 0), prefisso="tetto_abside_"))
        agganci["celle"].append({"nome": "abside", "forma": "semicerchio", "centro": [C[0], 0.0], "raggio_interno": ra - SP * 0.9, "pavimento": 0.17 if ha_coro else 0.17, "gronda": HWa})
        fine_est = C[0] + ra

    # ================================================================== CAMPANILE
    campane = []
    def campana(centro_asse, d):
        """Campana con il ceppo. Dal generatore delle campane (thread dei luoghi sacri) quando c'è; altrimenti provvisoria."""
        if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), "campana.py")):
            try:
                jc = E.lancia("campana.py", SEME * 10 + 60 + len(campane), os.path.join(PARTI, f"campana{len(campane)}"), {"diametro": d, "lusso": LUS})
                asse = jc.get("aggancio", {}).get("asse_ceppo", [0, 0, 0])
                ob = E.importa(os.path.join(PARTI, f"campana{len(campane)}", "campana.blend"), ("",), (), sposta=tuple(np.array(centro_asse) - np.array(asse)), prefisso="campana_")
                campane.append("dal generatore"); return ob
            except Exception as e: avvisi.append(f"campana.py: {str(e)[:120]}")
        bronzo = tuple(float(x) for x in lin(np.array([0.42, 0.33, 0.2])))
        r_ = d / 2; h = d * 0.95
        prof = [(0.02, -0.02), (r_ * 0.3, -0.03), (r_ * 0.45, -0.06), (r_ * 0.5, -0.12), (r_ * 0.55, -0.3 * h), (r_ * 0.62, -0.55 * h), (r_ * 0.78, -0.78 * h),
                (r_ * 0.97, -0.93 * h), (r_, -h), (r_ * 0.93, -h), (r_ * 0.8, -0.86 * h), (r_ * 0.55, -0.55 * h), (r_ * 0.45, -0.15 * h), (0.0, -0.1 * h)]
        cx, cy, cz = centro_asse
        ob = [E.gira(f"campana{len(campane)}", prof, (cx, cy, cz - 0.08), bronzo, SEME + len(campane), n=48, ruvido=0.45, metallo=0.85)]
        legno = tuple(float(x) for x in lin(np.array([0.33, 0.24, 0.16])))
        bpy.ops.mesh.primitive_cube_add(size=1, location=(cx, cy, cz)); ce = bpy.context.object; ce.scale = (0.18, d * 0.9 + 0.5, 0.16); ce.name = f"ceppo{len(campane)}"
        mt = bpy.data.materials.new("ceppo"); mt.use_nodes = True; mt.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*legno, 1)
        ce.data.materials.append(mt); ob.append(ce)
        campane.append("provvisoria"); return ob

    def vela(x_piano, rif):
        """Campanile a vela: muro forato che sale dal timpano (rif = apice di quel timpano), una o due luci con la campana."""
        n_l = 2 if (W > 5.0 and LUS > 0.15) or R.caso("vela2").random() < 0.3 else 1
        d_c = R.misura("campana_diametro"); wl = max(R.misura("arcata_vela_larga"), d_c + 0.25); hl = wl * 1.45
        wv = n_l * wl + (n_l + 1) * 0.38; hv = R.misura("vela_sopra_il_colmo") + hl * 0.4
        z0 = rif - wv / 2 * TA - 0.15
        Hs_v = rif + hv - z0
        alto_v = lambda u: Hs_v + (wv / 2 - np.abs(np.asarray(u) - wv / 2)) * 0.6
        luci = [dict(u=0.38 + wl / 2 + k * (wl + 0.38), z=rif - z0 + 0.2, w=wl, h=hl, testata="tutto_sesto", ghiera=0.18, spalla="dritta", stipiti=True) for k in range(n_l)]
        o_, luci = E.parete("vela", (x_piano, wv / 2), (x_piano, -wv / 2), z0, alto_v, M, luci, SP, SEME * 10 + 41, teste=(True, True), interno_trama=True, testa=True)
        aggiungi(o_)
        if "campana_visibile" in addosso:
            for a in luci:
                c = a["mondo"]["centro"]; aggiungi(campana((x_piano + SP / 2, c[1], z0 + a["z"] + a["Hs"] + 0.05), d_c))
        return z0 + Hs_v + wv / 2 * 0.6
    cima_vela = None
    if campanile == "a_vela_sulla_facciata": cima_vela = vela(0.0, apice)
    if campanile == "a_vela_sull_arco_del_coro": cima_vela = vela(L - SP, apice)
    torre = None
    if campanile in ("torre_in_facciata", "torre_sul_fianco"):
        tw = R.misura("torre_lato"); Ht = float(np.clip(apice * R.misura("torre_alta_su_navata"), apice + 3.5, R.misura("campanile_alto") * 1.2))
        if campanile == "torre_in_facciata": x0t, y0t = -tw + SP * 0.3, -tw / 2
        else: x0t, y0t = L * 0.62, W / 2 - 0.02
        spt = min(SP * 1.15, tw * 0.22)
        zb = Ht - 2.6
        def luci_c(Lw):
            if finestre == "bifore" or LUS > 0.35:
                w1 = 0.42; return [dict(u=Lw / 2 - w1 / 2 - 0.1, z=zb, w=w1, h=1.05, testata="tutto_sesto", ghiera=0.16, spalla="dritta", gruppo="c"),
                                   dict(u=Lw / 2 + w1 / 2 + 0.1, z=zb, w=w1, h=1.05, testata="tutto_sesto", ghiera=0.16, spalla="dritta", gruppo="c")]
            return [dict(u=Lw / 2, z=zb, w=0.6, h=1.15, testata="tutto_sesto", ghiera=0.2, spalla="dritta")]
        fer = lambda Lw, z: dict(u=Lw / 2, z=z, w=0.14, h=0.6, testata="tutto_sesto", ghiera=0.1, passo_conci=0.12, spalla="strombata", rapporto=2.0, finestra=True, gruppo=f"f{z}")
        lati = [("torre_ovest", (x0t, y0t + tw), (x0t, y0t)), ("torre_sud", (x0t, y0t), (x0t + tw, y0t)),
                ("torre_est", (x0t + tw, y0t), (x0t + tw, y0t + tw)), ("torre_nord", (x0t + tw, y0t + tw), (x0t, y0t + tw))]
        for k, (nm, A_, B_) in enumerate(lati):
            apt = luci_c(tw)
            if k in (0, 1, 3) and Ht > 9: apt.append(fer(tw, Ht * 0.45))
            if nm == "torre_ovest" and campanile == "torre_in_facciata": apt.append(vano_porta(tw / 2))
            o_, apt = E.parete(nm, A_, B_, 0.0, piatto(Ht), M if k != 1 else sud, apt, spt, SEME * 10 + 50 + k, teste=(True, True), interno=False)
            aggiungi(o_); porte += [a for a in apt if not a.get("finestra") and a.get("u") == tw / 2 and a.get("z") == 0.0 and a.get("w") == WP]
            monta_finestre(apt)
        for zc in (Ht * 0.45 - 0.5, zb - 0.35):                     # cornici marcapiano della torre
            for k, (nm, A_, B_) in enumerate(lati):
                A_, B_ = np.array(A_), np.array(B_); t_ = (B_ - A_) / tw; n_ = np.array([t_[1], -t_[0]])
                c3 = ((A_ + B_) / 2 + n_ * 0.05).tolist() + [zc]
                aggiungi(E.blocco_pietra(f"{nm}_cornice{zc:.1f}", c3, tw + 0.12, 0.12, 0.14, M.taglio, SEME + int(zc * 10) + k, ruota_z=math.atan2(t_[1], t_[0])))
        TT = E.tetto(SEME * 10 + 55, os.path.join(PARTI, "tetto_torre"), "piramide_alta", manto if manto != "paglia" else "scandole", tw, tw, Ht, {**sc_tetto})
        aggiungi(E.importa(os.path.join(PARTI, "tetto_torre", "tetto.blend"), ("",), (), sposta=(x0t + tw / 2, y0t + tw / 2, 0), prefisso="tetto_torre_"))
        if "campana_visibile" in addosso: aggiungi(campana((x0t + tw / 2, y0t + tw / 2, zb + 1.2), R.misura("campana_diametro")))
        torre = {"x0": x0t, "y0": y0t, "lato": tw, "alto": Ht}

    # ---- porte montate nei vani
    for a in porte: monta_porta(a)

    # ================================================================== CONTRAFFORTI, CORNICI, PARTI
    if contrafforti != "nessuno":
        sp_l = R.misura("lesena_sporto") if contrafforti == "lesene_piatte" else R.misura("gradoni_sporto")
        def contrafforte(nm, P2, t_, n_, h, k):
            if contrafforti == "lesene_piatte":
                c3 = (P2[0] + n_[0] * sp_l / 2, P2[1] + n_[1] * sp_l / 2, h / 2)
                aggiungi(E.blocco_pietra(nm, c3, cw, sp_l, h, M.taglio if M.cantonali else PI, SEME + 300 + k, ruota_z=math.atan2(t_[1], t_[0])))
            else:
                for g, (f0, f1, s) in enumerate(((0.0, 0.45, 1.0), (0.45, 0.8, 0.62), (0.8, 1.0, 0.32))):
                    hh = h * (f1 - f0) - 0.01; ss = sp_l * s
                    c3 = (P2[0] + n_[0] * ss / 2, P2[1] + n_[1] * ss / 2, h * f0 + hh / 2)
                    aggiungi(E.blocco_pietra(f"{nm}_{g}", c3, cw * (1 - 0.06 * g), ss, hh, M.taglio if M.cantonali else PI, SEME + 300 + k * 7 + g, ruota_z=math.atan2(t_[1], t_[0])))
        k = 0
        for u in lesene_u:
            contrafforte(f"contrafforte_s{k}", (u, -W / 2), (1, 0), (0, -1), HW - 0.05, k); k += 1
            contrafforte(f"contrafforte_n{k}", (L - u, W / 2), (-1, 0), (0, 1), HW - 0.05, k); k += 1
        for (px, py), (tx, ty), (nx, ny) in (((cw / 2, -W / 2), (1, 0), (0, -1)), ((L - cw / 2, -W / 2), (1, 0), (0, -1)), ((cw / 2, W / 2), (-1, 0), (0, 1)), ((L - cw / 2, W / 2), (-1, 0), (0, 1)),
                                            ((0, -W / 2 + cw / 2), (0, -1), (-1, 0)), ((0, W / 2 - cw / 2), (0, -1), (-1, 0))):
            if campanile == "torre_in_facciata" and px == 0: continue
            contrafforte(f"contrafforte_a{k}", (px, py), (tx, ty), (nx, ny), HW - 0.05, k); k += 1
    if coronamento in ("cornice_semplice", "archetti_pensili") or decoro == "mensole_scolpite":
        hcn = R.misura("cornice_alta")
        for nm, (a2, b2, n_) in {"s": ((0, -W / 2), (L, -W / 2), (0, -1)), "n": ((L, W / 2), (0, W / 2), (0, 1))}.items():
            a2, b2 = np.array(a2), np.array(b2); t_ = (b2 - a2) / L
            c3 = ((a2 + b2) / 2 + np.array(n_) * 0.06).tolist() + [HW - hcn / 2 - 0.02]
            aggiungi(E.blocco_pietra(f"cornice_{nm}", c3, L + 0.1, 0.14, hcn, M.taglio, SEME + 400 + len(nm), ruota_z=math.atan2(t_[1], t_[0])))
            if decoro == "mensole_scolpite":
                for kk, u in enumerate(np.arange(0.5, L, 0.9)):
                    p2 = a2 + t_ * u + np.array(n_) * 0.1
                    aggiungi(E.blocco_pietra(f"mensola_{nm}{kk}", (p2[0], p2[1], HW - hcn - 0.14), 0.14, 0.2, 0.16, M.taglio, SEME + 450 + kk, ruota_z=math.atan2(t_[1], t_[0]), du=0.006))
    if "marcapiano" in parti:
        zm = zf - 0.12
        for nm, (a2, b2, n_) in {"s": ((0, -W / 2), (L, -W / 2), (0, -1)), "n": ((L, W / 2), (0, W / 2), (0, 1))}.items():
            a2, b2 = np.array(a2), np.array(b2); t_ = (b2 - a2) / L
            tratti = [(0.0, L)]
            if nm == "s" and u_porta_sud:                             # interrotto dal portale (Heath)
                tratti = [(0.0, u_porta_sud - WP / 2 - 0.5), (u_porta_sud + WP / 2 + 0.5, L)]
            for kk, (u0, u1) in enumerate(tratti):
                if u1 - u0 < 0.3: continue
                p2 = a2 + t_ * (u0 + u1) / 2 + np.array(n_) * 0.04
                aggiungi(E.blocco_pietra(f"marcapiano_{nm}{kk}", (p2[0], p2[1], zm), u1 - u0, 0.09, 0.13, M.taglio, SEME + 480 + kk, ruota_z=math.atan2(t_[1], t_[0])))
    def croce(x, y, z, alta, nome):
        """Croce di pietra in cima al timpano, sulla sua base."""
        aggiungi(E.blocco_pietra(nome + "_base", (x, y, z + 0.09), 0.28, 0.24, 0.18, M.taglio, SEME + 501, du=0.006))
        aggiungi(E.blocco_pietra(nome + "_asta", (x, y, z + 0.18 + alta / 2), 0.1, 0.1, alta, M.taglio, SEME + 502, du=0.006))
        aggiungi(E.blocco_pietra(nome + "_braccia", (x, y, z + 0.18 + alta * 0.7), 0.1, alta * 0.62, 0.1, M.taglio, SEME + 503, du=0.006))
    if "croce_in_cima" in addosso:
        ca = R.misura("croce_alta")
        if cima_vela is None and campanile != "torre_in_facciata": croce(SP / 2, 0, apice + 0.05, ca, "croce_facciata")
        elif cima_vela is not None and campanile == "a_vela_sulla_facciata": croce(SP / 2, 0, cima_vela - 0.05, ca * 0.8, "croce_vela")
        if ha_coro and campanile != "torre_sopra_il_coro": croce(L + lc - SP * 0.45, 0, apice_c + 0.05, ca * 0.8, "croce_coro")
        elif not ha_coro and not ha_abside and campanile != "a_vela_sull_arco_del_coro": croce(L - SP / 2, 0, apice + 0.05, ca * 0.8, "croce_est")
    if "portico" in parti:
        pp = R.misura("portico_profondo"); pw = WP + 1.8; hp = 2.6
        if posizione == "in_facciata":
            A0, t_, n_ = np.array([0.0, pw / 2]), np.array([0.0, -1.0]), np.array([-1.0, 0.0])
        else:
            A0, t_, n_ = np.array([u_porta_sud - pw / 2, -W / 2]), np.array([1.0, 0.0]), np.array([0.0, -1.0])
        P0 = A0 + n_ * pp; P1 = P0 + t_ * pw
        tp = lambda u: hp + (pw / 2 - np.abs(np.asarray(u) - pw / 2)) * TA - 0.03
        ap_p = [dict(u=pw / 2, z=0.0, w=WP + 0.5, h=1.9, testata="tutto_sesto", ghiera=0.24, spalla="dritta")]
        o_, _ = E.parete("portico_fronte", P0, P1, 0.0, tp, M, ap_p, 0.45, SEME * 10 + 71, teste=(True, True), interno_trama=True); aggiungi(o_)
        o_, _ = E.parete("portico_lato1", A0, P0, 0.0, piatto(hp), M, [], 0.4, SEME * 10 + 72, teste=(False, True), interno_trama=True); aggiungi(o_)
        o_, _ = E.parete("portico_lato2", P1, A0 + t_ * pw, 0.0, piatto(hp), M, [], 0.4, SEME * 10 + 73, teste=(True, False), interno_trama=True); aggiungi(o_)
        E.tetto(SEME * 10 + 74, os.path.join(PARTI, "tetto_portico"), "capanna", manto, pp + 0.2, pw, hp, sc_tetto)
        cpx = A0 + n_ * (pp / 2) + t_ * (pw / 2)
        aggiungi(E.importa(os.path.join(PARTI, "tetto_portico", "tetto.blend"), ("",), (), sposta=(cpx[0], cpx[1], 0),
                           ruota_z=math.atan2(n_[1], n_[0]), prefisso="tetto_portico_"))
    if "sacrestia" in parti:
        ls = R.misura("sacrestia_lato"); hs = min(2.8, (HWc if ha_coro else HW) - 0.4); xs0 = (L + 0.3) if ha_coro else L - ls - 0.6
        ys0 = (wc / 2 if ha_coro else W / 2) - 0.02
        o_, _ = E.parete("sacrestia_est", (xs0 + ls, ys0), (xs0 + ls, ys0 + ls * 0.8), 0.0, piatto(hs), M, vani_finestra(ls * 0.4, z=1.2, scala=0.7), 0.5, SEME * 10 + 81, teste=(True, True)); aggiungi(o_)
        o_, _ = E.parete("sacrestia_nord", (xs0 + ls, ys0 + ls * 0.8), (xs0, ys0 + ls * 0.8), 0.0, piatto(hs), M, [], 0.5, SEME * 10 + 82, teste=(True, True)); aggiungi(o_)
        o_, _ = E.parete("sacrestia_ovest", (xs0, ys0 + ls * 0.8), (xs0, ys0), 0.0, piatto(hs), M, [], 0.5, SEME * 10 + 83, teste=(True, False)); aggiungi(o_)
        E.tetto(SEME * 10 + 84, os.path.join(PARTI, "tetto_sacrestia"), "una_falda", manto if manto != "paglia" else "scandole", ls, ls * 0.8, hs, sc_tetto)
        aggiungi(E.importa(os.path.join(PARTI, "tetto_sacrestia", "tetto.blend"), ("",), (), sposta=(xs0 + ls / 2, ys0 + ls * 0.4, 0),
                           ruota_z=math.pi, prefisso="tetto_sacrestia_"))

    # ================================================================== SUOLO, PAVIMENTO, ATTORNO
    xmin = (torre["x0"] if torre and campanile == "torre_in_facciata" else 0) - 4.5; xmax = fine_est + 4.0
    ymin = -W / 2 - 4.5 - (2.5 if "portico" in parti and posizione != "in_facciata" else 0); ymax = W / 2 + 4.5 + (torre["lato"] if torre and campanile == "torre_sul_fianco" else 0)
    tipo_suolo = {"sagrato_lastricato": "lastricato"}.get(attorno, "erba")
    aggiungi(E.suolo("suolo", xmin, xmax, ymin, ymax, tipo_suolo, SEME * 10 + 91, buchi=[(SP, L - SP, -W / 2 + SP, W / 2 - SP)]))
    aggiungi(E.suolo("pavimento", SP - 0.05, L - SP + 0.05, -W / 2 + SP - 0.05, W / 2 - SP + 0.05, "terra", SEME * 10 + 92))
    stato_att = "costruito"
    if attorno == "tasso_o_albero":
        try:
            ja = E.lancia("albero.py", SEME * 10 + 93, os.path.join(PARTI, "albero"), {})
            aggiungi(E.importa(os.path.join(PARTI, "albero", "albero.blend"), ("",), (), sposta=(-3.0, -W / 2 - 2.5, 0), prefisso="albero_"))
        except Exception as e:
            stato_att = "non costruito (albero.py: " + str(e)[:80] + ")"; avvisi.append(stato_att)
    elif attorno in ("cimitero_recintato", "croce_del_sagrato"):
        if attorno == "croce_del_sagrato":
            croce(-2.6, -W / 2 - 1.2, 0.0, 1.6, "croce_sagrato")
            aggiungi(E.blocco_pietra("croce_sagrato_gradino", (-2.6, -W / 2 - 1.2, 0.12), 0.9, 0.9, 0.24, M.taglio, SEME + 520))
        else:
            # cimitero: muro basso di cinta in pietra (il recinto vero e le tombe toccano al thread dei luoghi sacri)
            x_a, x_b, y_a, y_b = xmin + 0.8, xmax - 0.8, ymin + 0.8, ymax - 0.8; hm = 1.0
            cint = [((x_a, y_a), (x_b, y_a)), ((x_b, y_a), (x_b, y_b)), ((x_b, y_b), (x_a, y_b)), ((x_a, y_b), (x_a, -1.2)), ((x_a, 1.2 - 0 * y_a), (x_a, y_a))]
            Mc = E.Muratura("pietrame", PI, SEME * 10 + 95, strati=["muschio_e_licheni"], du=0.009, eta=ETA, umido=0.2)
            for k_, (a2, b2) in enumerate(cint):
                o_, _ = E.parete(f"cinta{k_}", a2, b2, 0.0, piatto(hm), Mc, [], 0.45, SEME * 10 + 96 + k_, interno_trama=False, interno=False, testa=True)
                aggiungi(o_)
            stato_att = "costruito in parte (muro di cinta; tombe dal thread dei luoghi sacri)"

    # ================================================================== registro, salvataggio
    for o in oggetti:
        if o.type == "MESH" and o.users_collection == (): bpy.context.scene.collection.objects.link(o)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "chiesa.blend"))
    lo_, hi_ = E.ingombro([o for o in bpy.context.scene.objects if o.type == "MESH" and not o.name.startswith(("suolo", "cinta"))])
    G = REG["variabili"]["gruppi"]
    def voce(nome, valore, st=None):
        if st is None: st = "non si applica" if valore in (None, []) else "costruito"
        return {"variabile": G[nome], "valore": valore, "stato": st, "valori_non_costruibili": []}
    st_add = "costruito" if not (("campana_visibile" in addosso) and "provvisoria" in campane) else "costruito (campana provvisoria)"
    R.registro["scelte"].update({"pianta": pianta, "campanile": campanile, "portale": portale, "posizione_portale": posizione, "finestre": finestre,
                                 "contrafforti": contrafforti, "coronamento": coronamento, "parti": parti, "addosso": addosso, "attorno": attorno,
                                 "muro": muro_s, "finitura": finitura, "cantonali": cantonali, "manto": manto, "decoro": decoro, "pietra": PI["titolo"]})
    R.registro["variabili"] = {"pianta": voce("pianta", pianta), "campanile": voce("campanile", campanile), "portale": voce("portale", portale),
                               "posizione_portale": voce("posizione_portale", posizione), "finestre": voce("finestre", finestre),
                               "contrafforti": voce("contrafforti", contrafforti), "coronamento": voce("coronamento", coronamento), "parti": voce("parti", parti),
                               "addosso": voce("addosso", addosso, st_add), "attorno": voce("attorno", attorno, stato_att), "muro": voce("muro", muro_s),
                               "finitura": voce("finitura", finitura), "cantonali": voce("cantonali", cantonali), "manto": voce("manto", manto),
                               "decoro": voce("decoro", decoro)}
    agganci["altare"] = {"x": fine_est - (0.9 if not ha_abside else ra * 0.55), "y": 0.0, "rotazione_gradi": 180, "pavimento": 0.17 if (ha_coro or ha_abside) else 0.0}
    agganci["presbiterio"] = {"gradini": 1, "alzata": 0.17, "pedata": 0.3, "da_x": L - SP if (ha_coro or ha_abside) else fine_est - 2.0}
    if cima_vela is not None: agganci["vela"] = {"cima": cima_vela}
    if torre: agganci["torre"] = torre
    q = lambda v: (", ".join(v) if isinstance(v, list) else str(v)).replace("_", " ")
    righe = [f"{hi_[0] - lo_[0]:.1f} × {hi_[1] - lo_[1]:.1f} m, alta {hi_[2]:.1f} m",
             " · ".join([q(pianta), q(campanile)]), " · ".join([q(portale), q(finestre), q(contrafforti)]),
             " · ".join([q(muro_s), PI["titolo"], q(manto), q(decoro) if decoro != "nessuno" else ""]).strip(" ·")]
    json.dump({"seme": SEME, "tipo": pianta, "regole": R.registro, "avvisi": avvisi, "righe_pezzo": righe, "agganci": agganci,
               "ingombro_m": [round(float(hi_[0] - lo_[0]), 2), round(float(hi_[1] - lo_[1]), 2), round(float(hi_[2]), 2)],
               "origine": [round(float(lo_[0]), 2), round(float(lo_[1]), 2)]},
              open(os.path.join(OUT, "chiesa.json"), "w"), indent=1, ensure_ascii=False, default=float)
    print("CHIESA OK", pianta, campanile, portale, finestre, contrafforti, coronamento, parti, addosso, attorno, muro_s, manto, decoro, *avvisi)
