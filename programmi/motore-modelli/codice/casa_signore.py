# Casa del signore (G4 sacro, potere e difesa, 25/12). Uso a sé:  python3 casa_signore.py SEME CARTELLA
#   SCHEDE='{"tipo":"sala_su_volte","difesa":"muro_di_cinta","annessi":["stalla","piccionaia"]}' -> CARTELLA/casa_signore.blend + .json
# Scheda delle variabili: ricerca-reale/schede-variabili/casa_signore.json (Boothby Pagnell, Stokesay, Longthorpe); numeri di
# montaggio in regole/casa_signore.json.
# Struttura minima nel codice: la sala (e l'ala della camera) coi muri, le aperture vere e i segni presi dal reale; il resto dai
# generatori già fatti, lanciati come processi e montati attorno al cortile:
#   pareti, aperture, ghiere, cantonali, blocchi da edifici_speciali.py; tetti da tetto.py; battenti da porta.py; luci da
#   finestra.py; scala esterna da scala.py; torre da torre.py; casa lunga di graticcio da casa.py; stalla da stalla.py;
#   granaio e piccionaia da annesso.py; cappella da chiesa.py; cinta di pali dalla bottega delle difese (difese_legno.py).
# Coordinate: sala centrata nell'origine, lunga lungo x, fronte (porta e cortile) verso -y, z in alto.
import math, os, sys, json, shutil
import numpy as np
QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)

if __name__ == "__main__":
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    import mathutils
    from porta import _variabile
    from schede import RegoleSchede, fattore_sposta
    from regole import RICERCA, CARTELLA_REGOLE
    from difese_legno import Bottega, FR, lin, smooth
    import edifici_speciali as E
    # maglia rada più larga di quella degli edifici piccoli (2,4 cm): le pareti di una torre fanno 8 × 280 mila triangoli e il set da 10
    # non sta in memoria; il rilievo fine dei conci resta nella mappa delle normali e nel colore a piena risoluzione
    PASSO_M = float(os.environ.get("PASSO_MAGLIA", "0.045"))
    E.passo_da = lambda U, ridotto: int(max(1, round((0.016 if (ridotto is not None and ridotto >= 1) else PASSO_M) / (abs(U[1, 0] - U[0, 0]) if U.shape[0] > 1 else 0.006))))
    from muro import vrum
    PEZZO = "casa_signore"
    SEME, OUT = int(sys.argv[-2]), sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
    PARTI = os.path.join(OUT, "_parti"); os.makedirs(PARTI, exist_ok=True)
    _sc = json.loads(os.environ.get("SCHEDE", "{}") or "{}")
    R = RegoleSchede(PEZZO, SEME, lusso=_sc.get("lusso"))
    SC = {**R._scelte, **{k: v for k, v in _sc.items() if k != "lusso"}}
    REG = json.load(open(os.path.join(CARTELLA_REGOLE, PEZZO + ".json"), encoding="utf-8"))
    sv = json.load(open(os.path.join(RICERCA, "schede-variabili", PEZZO + ".json"), encoding="utf-8"))
    CM = sv.get("caso_medio", "")
    STATO = (R.usate.get("stato") or {}).get("id", "stato.usato").split(".")[-1]
    if "stato" in SC: STATO = str(SC["stato"]).split(".")[-1]
    contesto = {"V-LUS": R.scale.get("V-LUS"), "V-STA": STATO}
    rr = np.random.default_rng(SEME + 5); USURA = R.cursori.get("usura", 1.0)
    LUS = float(np.clip(R.lusso if R.lusso is not None else 0.62, 0.45, 0.9))
    VECCHIO = {"nuovo": 0.0, "usato": 0.4, "vecchio": 0.8, "in_rovina": 1.0}.get(STATO, 0.4)
    def freq(sez, vid):
        v = _variabile(sv, sez, vid); out = {}
        for x in v["valori"]:
            f = x.get("frequenza", 0.0)
            for cod, fatt in (x.get("sposta") or {}).items():
                if contesto.get(cod):
                    try: f *= fattore_sposta(cod, fatt, contesto[cod], CM)
                    except Exception: pass
            out[x["id"]] = f
        return out
    def estrai(nome, sez, vid, ammessi=None):
        if nome in SC: return SC[nome]
        fq = freq(sez, vid); ids = [k for k in fq if ammessi is None or k in ammessi] or list(fq)
        p = np.array([max(fq.get(k, 0.0), 1e-6) for k in ids]); return ids[int(R.caso(nome).choice(len(ids), p=p / p.sum()))]
    def molti(nome, sez, vid):
        if nome in SC: return SC[nome] if isinstance(SC[nome], list) else [SC[nome]]
        return [k for k, f in freq(sez, vid).items() if R.caso(nome + k).random() < f]
    def misura(vid):
        m = next(x for x in sv["sezioni"]["misure"] if x["id"] == vid); lo, hi = m["campo"]
        return float(np.clip(R.caso("m_" + vid).normal(m["moda"], (hi - lo) / 5), lo, hi))

    # ================================================================ scelte e coerenze
    tipo = estrai("tipo", "forma_base", "tipo")
    muri = estrai("muri", "struttura", "muri", ammessi=None if tipo == "casa_lunga_grande" else ("pietra_a_corsi", "conci_squadrati", "pietrame"))
    if tipo != "casa_lunga_grande" and muri == "graticcio_su_zoccolo": muri = "pietra_a_corsi"
    difesa = estrai("difesa", "struttura", "difesa")
    manto = estrai("tetto", "sopra_addosso", "tetto", ammessi=None if muri == "graticcio_su_zoccolo" else ("lastre_di_pietra", "coppi", "scandole"))
    if manto == "paglia" and muri != "graticcio_su_zoccolo": manto = "scandole"          # paglia solo col graticcio
    camino = estrai("camino", "sopra_addosso", "camino", ammessi=None if tipo in ("sala_con_camera", "casa_lunga_grande") else ("fusto_tondo_su_base", "comignolo_quadro"))
    if camino == "lanterna_del_fumo" and tipo not in ("sala_con_camera", "casa_lunga_grande"): camino = "fusto_tondo_su_base"
    annessi = molti("annessi", "attorno", "annessi")
    finestre = estrai("finestre", "materiali_finitura_decoro", "finestre")
    stemma = estrai("stemma", "materiali_finitura_decoro", "stemma")
    stati = {}; SEG = {"aperture_murate": 0, "finestra_cambiata": False, "cinta_abbattuta": False}
    oggetti = []
    def aggiungi(x):
        if x is None: return
        if isinstance(x, (list, tuple)): oggetti.extend(o for o in x if o is not None)
        else: oggetti.append(x)
    B = Bottega(SEME, "quercia", STATO)
    piatto = lambda hh_: (lambda u: np.full(np.shape(u), hh_, float))
    TERRA = ("suolo", "terreno", "carte", "prato", "erba", "aia", "orto", "pavimento_esterno", "cinta", "recinto", "vicino")
    def pulisci(ob):
        """Toglie dai pezzi presi il loro terreno (il terreno è uno solo, quello della casa del signore)."""
        via = []
        for o in ob:
            n = o.name.lower(); lo, hi = E.ingombro([o]) if o.type == "MESH" else (np.zeros(3), np.zeros(3))
            piatto_ = o.type == "MESH" and (hi[2] - lo[2]) < 0.12 and max(hi[0] - lo[0], hi[1] - lo[1]) > 3.0 and hi[2] < 0.25
            if any(t in n for t in TERRA) or piatto_: via.append(o)
        for o in via: bpy.data.objects.remove(o)
        return [o for o in ob if o not in via]
    def sposta(ob, M4):
        for o in ob: o.matrix_world = M4 @ o.matrix_world
    def prendi(script, sc, nome, env=None):
        cart = os.path.join(PARTI, nome); os.makedirs(cart, exist_ok=True)
        try:
            j = E.lancia(script, SEME * 10 + len(stati) + 7, cart, sc, env)
            ob = E.importa(os.path.join(cart, os.path.splitext(script)[0] + ".blend"), ("",), ("Camera", "Light"), prefisso=nome + "_")
            return pulisci(ob), j, "costruito (da " + script + ")"
        except Exception as e:
            print("AVVISO", script, type(e).__name__, str(e)[-600:]); return [], None, f"non costruito ({type(e).__name__})"

    # ================================================================ misure
    L = misura("sala_lunga"); W = misura("sala_larga"); HV = misura("sottovolta_alta"); HS = misura("sala_alta"); HT = misura("altezza_torre")
    if tipo == "casaforte_a_torre": L = min(L, 12.0); W = min(W, 7.5)
    SP = float(rr.uniform(0.75, 1.0))
    Hw = (HV + 0.35 + 3.4) if tipo == "sala_su_volte" else (HS if tipo == "sala_con_camera" else HS * 0.85)
    misure = {"sala_lunga": round(L, 2), "sala_larga": round(W, 2), "muro_spesso": round(SP, 2), "gronda": round(Hw, 2)}
    x0, x1 = -L / 2, L / 2; y0, y1 = -W / 2, W / 2
    ingombri = [(x0, y0, x1, y1)]                                    # piante occupate (per cortile e cinta)

    # ================================================================ SALA (pietra): muri, aperture, tetto, porte, finestre, camino
    PI_tinte = [[0.5, 0.48, 0.44]]
    porta_alta = None
    if tipo != "casa_lunga_grande":
        cand = [p for p in E.pietre() if "ardesia" not in p and "basalto" not in p and "granito" not in p]
        PI = json.load(open(cand[int(R.caso("pietra").integers(len(cand)))], encoding="utf-8")); PI_tinte = PI["tinte"]
        TAGLIO = E.materiale("pietra-calcare-chiaro" if "calcare-chiaro" not in PI["id"] else "pietra-arenaria-bruna")   # pietra tagliata di cantonali e cornici
        TAGLIO = dict(TAGLIO, tinte=[[min(1, c * 1.05) for c in t] for t in TAGLIO["tinte"]])
        strati = ["muschio_e_licheni"] if VECCHIO >= 0.4 else []
        if VECCHIO >= 0.8 and rr.random() < 0.5: strati.append("edera")
        M = E.Muratura(REG["muro_per_scheda"][muri], PI, SEME * 10 + 1, finitura="a_vista", strati=strati, cantonali=muri != "conci_squadrati",
                       pietra_taglio=TAGLIO, du=0.008, eta=0.4 + 0.6 * VECCHIO, umido=0.35 + 0.4 * VECCHIO); M.nord = 0.6
        # ---- tetto della sala dal generatore dei tetti (la pendenza dà i timpani)
        sc_t = {"sul_tetto": ["foro_o_lanterna_del_fumo"] if camino == "lanterna_del_fumo" else ["niente"], "superficie": ["muschio"] if VECCHIO > 0.5 else ["pulito"], "attorno": "niente"}
        TN = E.tetto(SEME * 10 + 2, os.path.join(PARTI, "tetto_sala"), "capanna", manto, L, W, Hw, sc_t)
        PEND = math.radians(TN["regole"]["misure"]["pendenza"]); TA = math.tan(PEND); apice = Hw + W / 2 * TA
        aggiungi(E.importa(os.path.join(PARTI, "tetto_sala", "tetto.blend"), E.TETTO_TIENI, E.TETTO_SCARTA, prefisso="tetto_sala_"))
        stati["tetto"] = "costruito (da tetto.py)" + (", con la lanterna del fumo" if camino == "lanterna_del_fumo" else "")
        misure["colmo"] = round(apice, 2)
        # ---- battente (porta.py): la porta grande della sala; la sua misura dà i vani
        JP = E.lancia("porta.py", SEME * 10 + 4, os.path.join(PARTI, "porta"),
                      {"tipo": "a_un_battente", "testata": "arco_a_tutto_sesto" if tipo == "sala_su_volte" else "arco_a_sesto_acuto", "attorno": "nessuno",
                       "costruzione_del_battente": "assi_verticali_e_traverse", "cardini": "bandelle_decorate_a_volute" if LUS > 0.6 else "bandelle_e_cardini_di_ferro",
                       "chiusura": "serratura_a_chiave_con_bocchetta", "accessori": ["anello_o_battiporta", "borchie_o_chiodi_a_vista"], "legno": "quercia",
                       "addosso": "graffi_e_ammaccature" if VECCHIO > 0.5 else "niente", "finitura": "annerito_dal_fumo_e_dagli_anni" if VECCHIO > 0.6 else "grezzo", "lusso": LUS})
        bat = E.importa(os.path.join(PARTI, "porta", "porta.blend"), ("battente", "Torus"), (), prefisso="porta_")
        lo, hi = E.ingombro(bat); WP = float(hi[0] - lo[0]) + 0.01; HPb = float(hi[2]); SPP = JP["regole"]["misure"].get("spessore_muro") or 0.6
        for o in bat: bpy.context.scene.collection.objects.unlink(o)
        def vano(u, z, testata):
            a = dict(u=u, z=z, w=WP, testata=testata, ghiera=0.24, spalla="dritta", passo_conci=0.22, porta=True)
            c = WP / 2
            a["h"] = HPb - (c if testata == "tutto_sesto" else (math.sqrt((1.7 * c) ** 2 - (c - 1.7 * c) ** 2) if testata == "acuto" else 0.0)); return a
        # ---- luci (finestra.py)
        chius = "aperta_solo_scuri" if LUS < 0.55 else ("corno_o_pergamena" if LUS < 0.7 else "vetro_a_tondi_legati_a_piombo")
        JF = E.lancia("finestra.py", SEME * 10 + 5, os.path.join(PARTI, "finestra"),
                      {"forma": "rettangolare_alta", "chiusura": chius, "scuri": "nessuno", "cornice": "nessuna", "accessori": [], "addosso": "niente", "attorno": "muro_pieno", "lusso": LUS})
        luce_tmpl = E.importa(os.path.join(PARTI, "finestra", "finestra.blend"), ("luce",), (), prefisso="tmpl_")
        for o in luce_tmpl: bpy.context.scene.collection.objects.unlink(o)
        lo_l, hi_l = E.ingombro(luce_tmpl) if luce_tmpl else (np.zeros(3), np.ones(3))
        frac_luce = float(np.clip(((lo_l[1] + hi_l[1]) / 2) / max(JF["regole"]["misure"].get("spessore_muro", 0.6), 0.1), 0.08, 0.5))
        def luci(u, z, tipo_f):
            if tipo_f == "bifora":                                     # Boothby Pagnell: due luci a tutto sesto con la colonnina
                w1 = float(rr.uniform(0.36, 0.44)); h1 = float(rr.uniform(1.05, 1.3))
                base = dict(z=z, testata="tutto_sesto", h=h1, spalla="strombata", rapporto=1.7, ghiera=0.18, passo_conci=0.15, stipite_largo=(0.16, 0.24), stipite_alto=(0.18, 0.26), finestra=True, davanzale=True)
                return [dict(base, u=u - w1 / 2 - 0.09, w=w1, gruppo=u), dict(base, u=u + w1 / 2 + 0.09, w=w1, gruppo=u)]
            if tipo_f == "alta_a_due_luci":                            # Stokesay: finestre alte a due luci acute della sala aperta
                w1 = float(rr.uniform(0.4, 0.5)); h1 = float(rr.uniform(2.0, 2.5))
                base = dict(z=z, testata="acuto", h=h1, spalla="strombata", rapporto=1.6, ghiera=0.2, passo_conci=0.16, stipite_largo=(0.16, 0.24), stipite_alto=(0.2, 0.28), finestra=True, davanzale=True)
                return [dict(base, u=u - w1 / 2 - 0.08, w=w1, gruppo=u), dict(base, u=u + w1 / 2 + 0.08, w=w1, gruppo=u)]
            if tipo_f == "quattro_luci":                               # finestra cambiata (Boothby: XVI secolo, quattro luci acute)
                w1 = 0.36; h1 = 1.2; out = []
                for k in range(4):
                    out.append(dict(z=z, u=u + (k - 1.5) * (w1 + 0.12), w=w1, h=h1, testata="acuto", spalla="strombata", rapporto=1.4, ghiera=0.0, stipite_largo=(0.14, 0.2), stipite_alto=(0.18, 0.24), finestra=True, davanzale=k == 0, gruppo=u))
                return out
            if tipo_f == "alta_stretta":                               # luci alte e rettangolari nei timpani
                return [dict(u=u, z=z, w=float(rr.uniform(0.3, 0.38)), h=float(rr.uniform(1.2, 1.5)), testata="dritta", spalla="strombata", rapporto=2.0, ghiera=0.0, finestra=True)]
            if tipo_f == "quadra":
                return [dict(u=u, z=z, w=0.6, h=0.62, testata="dritta", spalla="strombata", rapporto=1.6, ghiera=0.0, stipite_largo=(0.2, 0.3), stipite_alto=(0.2, 0.3), finestra=False)]
            return [dict(u=u, z=z, w=float(rr.uniform(0.13, 0.18)), h=float(rr.uniform(0.9, 1.2)), testata="dritta", spalla="strombata", rapporto=4.5, ghiera=0.0, finestra=False, scende=0.3)]
        tf_luce = {"bifore": "bifora", "finestre_alte_a_due_luci": "alta_a_due_luci", "feritoie_e_monofore": "feritoia"}[finestre]
        # ---- aperture murate (Boothby): porta e luci chiuse con pietrame diverso, gli archi di scarico restano
        murate = {"S": [], "N": []}
        if VECCHIO >= 0.4 and R.caso("murate").random() < 0.4 + 0.5 * VECCHIO:
            murate["S"].append(dict(u=L * float(rr.uniform(0.72, 0.85)), z=0.0, w=1.0, h=1.75, testata="tutto_sesto"))
            for _ in range(int(rr.integers(1, 3))): murate["N"].append(dict(u=L * float(rr.uniform(0.15, 0.85)), z=float(rr.uniform(1.0, Hw - 2.0)), w=0.5, h=0.8, testata="tutto_sesto"))
            SEG["aperture_murate"] = len(murate["S"]) + len(murate["N"])
        cambiata = VECCHIO >= 0.4 and R.caso("cambiata").random() < 0.35
        stemma_su = []
        def decori(lato, Lw):
            def f(U, V, dep, col, salva):
                for a in murate.get(lato, []):
                    a = dict(a); top, Hs, Hd, nm = E.contorno(a["testata"], a["w"], a["h"]); a.update(top=top, Hs=Hs, Hd=Hd, nome=nm)
                    m_in = E.dentro_apertura(U, V, a) & ~salva
                    tinta = 0.8 + 0.12 * vrum(U.shape, 25, SEME + int(a["u"] * 10))                 # pietrame del tamponamento: più piccolo e più scuro
                    col = np.where(m_in[..., None], col * tinta[..., None] * 0.92, col); dep = np.where(m_in, dep - 0.012 + 0.006 * vrum(U.shape, 70, SEME + 5), dep)
                    mg, pg, bg = E.anello_conci(U, V, a, 0.22, 0.24, SEME + 900 + int(a["u"] * 10)); mg &= ~salva & ~m_in
                    dep, col = E._blocchi(U, V, mg, pg + 4000, bg, M.taglio, SEME + 901, dep, col); salva = salva | mg | m_in
                if lato in ("S", "N"):                                      # cornice smussata della gronda (Boothby: «chamfered eaves course»)
                    mc = (V > Hw - 0.24) & (V < Hw - 0.06) & ~salva
                    pid = np.floor(U / float(rr.uniform(0.6, 0.9))).astype(int) + 7000; bd = np.minimum(np.minimum(V - (Hw - 0.24), Hw - 0.06 - V), np.abs((U % 0.75) - 0.375) * 0 + 0.05)
                    dep, col = E._blocchi(U, V, mc, pid, bd, M.taglio, SEME + 902, dep, col, sporgi=0.05); salva = salva | mc
                for (cx, cz) in stemma_su if lato == "S" else []:            # scudo scolpito e dipinto sopra la porta
                    xx = U - cx; zz = V - cz; w_ = 0.3
                    m = (np.abs(xx) < w_) & (zz < 0.34) & (zz > -0.36 * np.sqrt(np.maximum(1 - (xx / w_) ** 2, 0)) - 0.02)
                    bordo = m & ((np.abs(xx) > w_ - 0.035) | (zz > 0.3))
                    t1 = np.array(REG["stemma"][int(R.caso("stemma_t").integers(len(REG["stemma"])))]); t2 = np.array([0.82, 0.76, 0.6])
                    part = (xx > 0) if R.caso("stemma_p").random() < 0.5 else (np.abs(zz - 0.04) < 0.08)
                    pit = np.where(part[..., None], lin(t2), lin(t1)); sb = 0.35 + 0.4 * (1 - VECCHIO)
                    col = np.where((m & ~bordo)[..., None], col * (1 - sb) + pit * sb, col); dep = np.where(m, dep + 0.028, dep); dep = np.where(bordo, dep + 0.014, dep); salva = salva | m
                return dep, col, salva
            return f
        # ---- aperture lato per lato (S = fronte verso il cortile)
        AP = {"S": [], "N": [], "W": [], "E": []}
        if tipo == "sala_su_volte":                                          # sottovolta: porta con architrave e arco di scarico, apertura quadra; sala: porta tonda alta
            AP["S"].append(dict(u=L * 0.5, z=0.0, w=1.0, h=1.95, testata="dritta", ghiera=0.0, spalla="dritta", lunetta=True, porta_bassa=True))
            AP["S"] += luci(L * 0.3, 1.1, "quadra")
            u_alta = L * float(rr.uniform(0.6, 0.68)); porta_alta = vano(u_alta, HV + 0.35, "tutto_sesto"); AP["S"].append(porta_alta)
            for u in (L * 0.18, L * 0.38): AP["S"] += luci(u, HV + 1.2, "quattro_luci" if (cambiata and u < L * 0.2) else tf_luce)
            for u in (L * 0.3, L * 0.7): AP["N"] += luci(u, HV + 1.2, tf_luce)
            AP["N"] += luci(L * 0.5, 1.3, "feritoia")
            for g in ("W", "E"): AP[g] += luci(W * 0.5, Hw + 0.3, "alta_stretta") + luci(W * float(rr.uniform(0.3, 0.7)), 1.2, "feritoia")
            if cambiata: SEG["finestra_cambiata"] = True
        elif tipo == "sala_con_camera":                                      # sala aperta: porte opposte del passaggio, finestre alte su tutti e due i lati
            up = L * float(rr.uniform(0.78, 0.86)); AP["S"].append(vano(up, 0.0, "acuto")); AP["N"].append(vano(L - up, 0.0, "acuto"))
            nf = 2 if L < 14 else 3
            for k in range(nf):
                u = L * (0.12 + 0.55 * (k + 0.5) / nf); AP["S"] += luci(u, 1.5, "alta_a_due_luci" if finestre != "feritoie_e_monofore" else "bifora")
                AP["N"] += luci(L - u, 1.5, "alta_a_due_luci" if finestre != "feritoie_e_monofore" else "bifora")
            AP["E"] += luci(W * 0.5, Hw + 0.4, "alta_stretta")
        else:                                                                # casaforte: sala bassa a un piano
            up = L * float(rr.uniform(0.35, 0.5)); AP["S"].append(vano(up, 0.0, "tutto_sesto"))
            for u in (L * 0.15, L * 0.75): AP["S"] += luci(u, 1.3, tf_luce)
            for u in (L * 0.3, L * 0.65): AP["N"] += luci(u, 1.3, tf_luce)
            AP["W"] += luci(W * 0.5, Hw + 0.3, "alta_stretta")
        if stemma == "sopra_la_porta":
            a = porta_alta or AP["S"][0]; stemma_su.append((a["u"], a["z"] + (HPb if a.get("porta") else a["h"]) + 0.75))
        tf = lambda u, half=W / 2: Hw + (half - np.abs(np.asarray(u) - half)) * TA - 0.03
        pareti = {"S": ((x0, y0), (x1, y0), piatto(Hw), L), "E": ((x1, y0), (x1, y1), tf, W), "N": ((x1, y1), (x0, y1), piatto(Hw), L), "W": ((x0, y1), (x0, y0), tf, W)}
        if tipo == "sala_con_camera": pareti["W"] = ((x0, y1), (x0, y0), tf, W)                 # il capo ovest lo copre l'ala della camera
        AMONDO = {}
        for k, (lato, (A_, B_, alto, Lw)) in enumerate(pareti.items()):
            o_, ap_ = E.parete(f"sala_{lato}", A_, B_, 0.0, alto, M, AP[lato], SP, SEME * 10 + 11 + k, teste=(True, True), decori=decori(lato, Lw)); aggiungi(o_); AMONDO[lato] = ap_
        def monta_porta(a):
            mw = a["mondo"]; t = np.array(mw["t"]); n = np.array(mw["n"]); c = np.array(mw["centro"]); prof = mw["spesso"] * 0.62 - SPP * 0.62
            for o in bat:
                k = o.copy(); k.data = o.data.copy(); bpy.context.scene.collection.objects.link(k)
                k.matrix_world = (mathutils.Matrix.Translation((c[0] - n[0] * prof, c[1] - n[1] * prof, mw["z0"] + a["z"])) @ mathutils.Matrix.Rotation(math.atan2(t[1], t[0]), 4, "Z")) @ o.matrix_world
                aggiungi(k)
        def monta_finestre(ap):
            for a2 in ap:
                if not a2.get("finestra"): continue
                mw = a2["mondo"]; t = np.array(mw["t"]); n = np.array(mw["n"]); c2 = np.array(mw["centro"])
                sx = a2["w"] / max(hi_l[0] - lo_l[0], 0.05); sz = a2["Hd"] / max(hi_l[2] - lo_l[2], 0.05); prof = mw["spesso"] * frac_luce
                for o in luce_tmpl:
                    k = o.copy(); k.data = o.data.copy(); bpy.context.scene.collection.objects.link(k)
                    Mx = (mathutils.Matrix.Translation((c2[0] - n[0] * prof, c2[1] - n[1] * prof, mw["z0"] + a2["z"])) @ mathutils.Matrix.Rotation(math.atan2(t[1], t[0]), 4, "Z") @
                          mathutils.Matrix.Diagonal((sx, 1, sz, 1)) @ mathutils.Matrix.Translation((-(lo_l[0] + hi_l[0]) / 2, -(lo_l[1] + hi_l[1]) / 2, -lo_l[2])))
                    k.matrix_world = Mx @ o.matrix_world; aggiungi(k)
        for lato, ap_ in AMONDO.items():
            for a in ap_:
                if a.get("porta") or a.get("porta_bassa"):
                    if a.get("porta"): monta_porta(a)
            monta_finestre(ap_)
        # porta bassa del sottovolta: battente più basso (stesso battente scalato al vano)
        for a in AMONDO["S"]:
            if a.get("porta_bassa"):
                mw = a["mondo"]; t = np.array(mw["t"]); n = np.array(mw["n"]); c = np.array(mw["centro"]); prof = mw["spesso"] * 0.62 - SPP * 0.62
                for o in bat:
                    k = o.copy(); k.data = o.data.copy(); bpy.context.scene.collection.objects.link(k)
                    k.matrix_world = (mathutils.Matrix.Translation((c[0] - n[0] * prof, c[1] - n[1] * prof, 0.0)) @ mathutils.Matrix.Rotation(math.atan2(t[1], t[0]), 4, "Z") @
                                      mathutils.Matrix.Diagonal((a["w"] / WP, 1, a["h"] / HPb, 1))) @ o.matrix_world
                    aggiungi(k)
        stati["porte"] = "costruito (battenti da porta.py)"
        # ---- solaio sopra il sottovolta e pavimento della sala (si vedono dalle finestre)
        LG = E.materiale("legno-quercia")
        for i, z_ in enumerate([HV + 0.35] if tipo == "sala_su_volte" else []):
            du_ = 0.02; Uf, Vf = np.meshgrid(np.arange(0, L - 2 * SP + 0.04, du_), np.arange(0, W - 2 * SP + 0.04, du_), indexing="ij")
            cf = E.tavolato(Uf, Vf, SEME + 300 + i, LG, coprifili=False)[1]
            aggiungi(E.piano(f"solaio{i}", (x0 + SP - 0.02, y0 + SP - 0.02, z_), (1, 0, 0), (0, 1, 0), Uf, Vf, np.zeros(Uf.shape), cf, 0.3))
        # ---- contrafforte sul retro (Boothby) e camino
        if tipo == "sala_su_volte":
            ub = L * float(rr.uniform(0.4, 0.6)); bw = 0.7
            for st in range(2):
                sp_ = 0.75 * (1 - 0.35 * st); hz_ = Hw * 0.5
                aggiungi(E.blocco_pietra(f"contrafforte_{st}", (x0 + ub, y1 + sp_ / 2 - 0.02, st * hz_ + hz_ / 2), bw, sp_, hz_, M.taglio, SEME * 60 + st, ruota_z=0.0))
                aggiungi(E.blocco_pietra(f"contrafforte_risega{st}", (x0 + ub, y1 + sp_ - 0.05, st * hz_ + hz_ - 0.03), bw + 0.02, 0.12, 0.08, M.taglio, SEME * 61 + st))
            stati["contrafforte"] = "costruito"
        lato_c = "S" if (tipo == "sala_su_volte" and R.caso("camino_lato").random() < 0.6) else "N"
        if camino == "fusto_tondo_su_base":                                  # Boothby: petto di pietra tagliata, base quadra col cappuccio, fusto tondo col toro
            uc = L * (0.27 if lato_c == "S" else 0.55); yc = y0 - 0.25 if lato_c == "S" else y1 + 0.25; sgn = -1 if lato_c == "S" else 1
            aggiungi(E.blocco_pietra("camino_petto", (x0 + uc, yc, (Hw - 0.1) / 2 + (HV if tipo == "sala_su_volte" else 0) / 2), 1.5, 0.5, Hw - 0.1 - (HV if tipo == "sala_su_volte" else 0), M.taglio, SEME * 70))
            zb_ = Hw - 0.1; aggiungi(E.blocco_pietra("camino_base", (x0 + uc, yc + sgn * 0.05, zb_ + 0.55), 1.0, 0.95, 1.1, M.taglio, SEME * 71))
            for s2 in (-1, 1):                                                # cappuccio a capanna della base: due lastre inclinate
                bl = E.blocco_pietra(f"camino_cappuccio{s2}", (0, 0, 0), 1.08, 0.62, 0.08, M.taglio, SEME * 72 + s2)
                for o in bl: o.matrix_world = mathutils.Matrix.Translation((x0 + uc, yc + sgn * 0.05 + s2 * 0.24, zb_ + 1.28)) @ mathutils.Matrix.Rotation(s2 * -0.6, 4, "X") @ o.matrix_world
                aggiungi(bl)
            hf = max(2.0, apice - zb_ - 0.6); prof = [(0.3, 0.0), (0.3, hf - 0.22), (0.37, hf - 0.16), (0.37, hf - 0.06), (0.31, hf), (0.2, hf)]
            aggiungi(E.gira("camino_fusto", prof, (x0 + uc, yc + sgn * 0.05, zb_ + 1.25), tuple(lin(np.array(TAGLIO["tinte"][0])) * 0.85), SEME * 73, n=28, ruvido=0.9, rugo=0.008))
            stati["camino"] = "costruito"
        elif camino == "comignolo_quadro":
            uc = L * float(rr.uniform(0.3, 0.7))
            aggiungi(E.blocco_pietra("comignolo", (x0 + uc, 0.0, apice + 0.3), 0.75, 0.6, 1.9, M.taglio, SEME * 74, filari=0.3))
            aggiungi(E.blocco_pietra("comignolo_cappello", (x0 + uc, 0.0, apice + 1.3), 0.9, 0.75, 0.1, M.taglio, SEME * 75))
            stati["camino"] = "costruito"
        else: stati["camino"] = "costruito (lanterna del fumo da tetto.py)"
        # ---- scala esterna alla porta alta (scala.py), Boothby
        if porta_alta is not None: porta_alta = next((a for a in AMONDO["S"] if a.get("porta") and a["z"] > 0.5), None)   # parete() lavora su copie: quella col «mondo»
        if porta_alta is not None:
            a = porta_alta; zt = a["mondo"]["z0"] + a["z"]; cart = os.path.join(PARTI, "scala")
            try:
                E.lancia("scala.py", SEME * 10 + 9, cart, {"tipo": "scala_esterna_di_pietra", "dove": "fuori_lungo_la_facciata", "andamento": "dritta", "lusso": LUS, "altezza": round(zt, 3),
                                                         "parti": ["parapetto_di_pietra"] if LUS > 0.6 else ["nessun_corrimano"], "addosso": "gradini_consumati_al_centro" if VECCHIO > 0.3 else "niente"})
                ob = E.importa(os.path.join(cart, "scala.blend"), ("",), ("suolo", "terreno"), prefisso="scala_")
                via = [o for o in ob if o.type == "MESH" and (E.ingombro([o])[1][1] > 0.03 or o.name.startswith("scala_muro"))]
                for o in via: bpy.data.objects.remove(o)
                ob = [o for o in ob if o not in via]
                cand_ = [(E.ingombro([o]), o) for o in ob if o.type == "MESH"]
                cand_ = [(lh, o) for lh, o in cand_ if abs(float(lh[1][2]) - zt) < 0.15 and float(lh[1][0] - lh[0][0]) > 0.9]
                la, ha = max(cand_, key=lambda c: float(c[0][1][0] - c[0][0][0]))[0] if cand_ else (np.array([1.7, 0, zt]), np.array([3.1, 0, zt]))
                x_porta = float(la[0] + ha[0]) / 2; mw = a["mondo"]; t = np.array(mw["t"]); c = np.array(mw["centro"])
                sposta(ob, mathutils.Matrix.Translation((c[0], c[1], 0)) @ mathutils.Matrix.Rotation(math.atan2(t[1], t[0]), 4, "Z") @ mathutils.Matrix.Diagonal((-1, 1, 1, 1)) @ mathutils.Matrix.Translation((-x_porta, 0, 0)))
                aggiungi(ob); stati["scala"] = "costruito (scala.py)"
            except Exception as e:
                stati["scala"] = f"non costruito ({type(e).__name__})"; print("AVVISO scala", e)
        # ---- ala della camera (Stokesay): corpo a due piani di traverso al capo ovest, col suo tetto e la scala esterna
        if tipo == "sala_con_camera":
            W2 = W * float(rr.uniform(0.75, 0.9)); L2 = W + float(rr.uniform(2.0, 3.5)); H2 = HS * float(rr.uniform(1.05, 1.2))
            ax0, ax1 = x0 - W2 + SP * 0.5, x0 + SP * 0.5; ay0, ay1 = -L2 / 2 - 0.6, L2 / 2 - 0.6
            T2 = E.tetto(SEME * 10 + 30, os.path.join(PARTI, "tetto_ala"), "capanna", manto, L2, W2, H2, {**sc_t, "sul_tetto": ["niente"], "pendenza": TN["regole"]["misure"]["pendenza"]})
            aggiungi(E.importa(os.path.join(PARTI, "tetto_ala", "tetto.blend"), E.TETTO_TIENI, E.TETTO_SCARTA, sposta=((ax0 + ax1) / 2, (ay0 + ay1) / 2, 0.0), ruota_z=math.pi / 2, prefisso="tetto_ala_"))
            TA2 = math.tan(math.radians(T2["regole"]["misure"]["pendenza"]))
            tf2 = lambda u, half=W2 / 2: H2 + (half - np.abs(np.asarray(u) - half)) * TA2 - 0.03
            AP2 = {"S": luci(W2 * 0.5, 1.1, "feritoia") + luci(W2 * 0.5, H2 * 0.5 + 0.9, tf_luce if tf_luce != "alta_a_due_luci" else "bifora"),
                   "W": luci(L2 * 0.3, 1.2, "feritoia") + luci(L2 * 0.65, H2 * 0.5 + 0.9, "bifora"), "N": luci(W2 * 0.5, H2 * 0.5 + 0.9, "alta_stretta"), "E": []}
            ua = (y0 - ay0) * 0.45; porta_ala = vano(ua, H2 * 0.5, "acuto"); AP2["E"] = [porta_ala] if (y0 - ay0) > 1.5 else []
            pa2 = {"S": ((ax0, ay0), (ax1, ay0), tf2, W2), "E": ((ax1, ay0), (ax1, ay1), piatto(H2), L2), "N": ((ax1, ay1), (ax0, ay1), tf2, W2), "W": ((ax0, ay1), (ax0, ay0), piatto(H2), L2)}
            for k, (lato, (A_, B_, alto, Lw)) in enumerate(pa2.items()):
                o_, ap_ = E.parete(f"ala_{lato}", A_, B_, 0.0, alto, M, AP2[lato], SP * 0.85, SEME * 10 + 51 + k, teste=(True, True)); aggiungi(o_)
                for a in ap_:
                    if a.get("porta"): monta_porta(a); porta_ala_m = a
                monta_finestre(ap_)
            ingombri.append((ax0, ay0, ax1, ay1)); stati["ala_della_camera"] = "costruito"
            # scala di legno esterna alla porta alta dell'ala (Stokesay: gradini ricavati da tronchi interi)
            if AP2["E"]:
                a = porta_ala_m; zt = a["mondo"]["z0"] + a["z"]; mw = a["mondo"]; c = np.array(mw["centro"])
                nst = int(zt / 0.24); ya = c[1] - 0.5 + nst * 0.28 * 0 ; y_start = c[1] - 0.55 - nst * 0.26
                for k in range(nst):
                    y_ = y_start + k * 0.26; z_ = (k + 1) * zt / nst
                    B.trave([ax1 + 0.1, y_, z_ - 0.12], [ax1 + 1.15, y_, z_ - 0.12], 0.13, SEME * 80 + k, cortec=k % 3 == 0)     # tronco intero squadrato sopra
                for s2 in (0.12, 1.12): B.trave([ax1 + s2, y_start - 0.1, 0.0], [ax1 + s2, c[1] - 0.4, zt - 0.2], 0.09, SEME * 81 + int(s2 * 10), cortec=False)
                B.trave([ax1 + 0.1, c[1] - 0.55, zt - 0.05], [ax1 + 1.15, c[1] - 0.55, zt - 0.05], 0.1, SEME * 82, cortec=False)
                stati["scala_ala"] = "costruito"
        misure.update({"sottovolta": round(HV, 2) if tipo == "sala_su_volte" else None})
    else:
        # ============================================================ casa lunga grande (casa.py, graticcio su zoccolo o pietra)
        ob, j, st = prendi("casa.py", {"pianta": "casa_lunga", "piani": "un_piano_e_soppalco", "muro": "graticcio" if muri == "graticcio_su_zoccolo" else {"pietra_a_corsi": "pietra_a_corsi", "conci_squadrati": "conci", "pietrame": "pietra_non_a_corsi"}[muri],
                                     "copertura": manto, "lusso": LUS, "fuoco": "focolare_centrale_foro_nel_tetto" if camino == "lanterna_del_fumo" else "un_camino", "finestre_per_lato": "tre_quattro",
                                     "porte": "due_opposte", "recinto_della_casa": "nessuno", "vicino": [], "su_muri_e_tetto": "niente", "decoro": "stemma_o_iscrizione" if stemma == "sopra_la_porta" else "intaglio_delle_travi",
                                     "verso_la_strada": "gronda_sulla_strada", "accostamento": "isolata", "annessi": ["loggia_o_portico"]}, "casa")
        if ob:
            lo, hi = E.ingombro([o for o in ob if o.type == "MESH"]); sposta(ob, mathutils.Matrix.Translation((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, 0)))
            if (hi[1] - lo[1]) > (hi[0] - lo[0]) * 1.1: sposta(ob, mathutils.Matrix.Rotation(math.pi / 2, 4, "Z"))
            lo, hi = E.ingombro([o for o in ob if o.type == "MESH"]); x0, y0, x1, y1 = lo[0], lo[1], hi[0], hi[1]; ingombri[0] = (x0, y0, x1, y1); L, W = x1 - x0, y1 - y0
            Hw = float(hi[2]); misure.update({"sala_lunga": round(L, 2), "sala_larga": round(W, 2)})
        aggiungi(ob); stati["casa"] = st
        for k in ("tetto", "porte", "camino"): stati[k] = st

    # ================================================================ torre (torre.py) a un capo della sala
    torre_ = tipo == "casaforte_a_torre" or (tipo == "sala_con_camera" and R.caso("torre_s").random() < 0.7)
    if "torre" in SC and tipo != "casaforte_a_torre": torre_ = bool(SC["torre"])              # dagli strati del set
    if torre_:
        obt, jt, st = prendi("torre.py", {"tipo": "torre_quadrata_di_pietra" if (tipo == "casaforte_a_torre" or R.caso("torre_t").random() < 0.6) else "torre_tonda_di_pietra",
                                          "dove": "accanto_alla_casa_del_signore", "muratura": muri if muri in ("pietrame", "pietra_a_corsi", "conci_squadrati") else "pietrame",
                                          "manto": manto if manto in ("lastre_di_pietra", "scandole", "coppi") else "scandole", "stato": "stato." + STATO, "lusso": LUS,
                                          "ingresso": "primo_piano_con_scala_di_pietra" if tipo == "casaforte_a_torre" else "piano_terra_con_stanga", "attorno": "prato",
                                          **({"pietra": PI["id"]} if tipo != "casa_lunga_grande" else {})}, "torre",
                            env={"ALTA_TORRE": str(round(HT, 2))})
        if obt:
            St = float(jt["agganci"]["lato_m"]) if jt else 7.0
            xt = x1 + St / 2 - 0.35; yt = (y1 - St / 2) if St < W else 0.0
            sposta(obt, mathutils.Matrix.Translation((xt, yt, 0)) @ mathutils.Matrix.Rotation(math.pi, 4, "Z") if R.caso("torre_r").random() < 0.0 else mathutils.Matrix.Translation((xt, yt, 0)))
            aggiungi(obt); ingombri.append((xt - St / 2, yt - St / 2, xt + St / 2, yt + St / 2))
            misure["torre"] = jt["regole"]["misure"] if jt else None
        stati["torre"] = st

    # ================================================================ cortile e annessi attorno (davanti, verso -y)
    X0 = min(i[0] for i in ingombri); X1 = max(i[2] for i in ingombri)
    Dc = float(rr.uniform(8.0, 10.5)) + 2.0 * len([a for a in annessi if a in ("stalla", "granaio")]); Lc = max(X1 - X0, 14.0)
    cx0, cx1 = (X0 + X1) / 2 - Lc / 2, (X0 + X1) / 2 + Lc / 2; cy1 = y0 - 1.0; cy0 = cy1 - Dc
    def metti(ob, ancora, lato_lungo_y=None):
        """Mette i pezzi presi: lungo l'asse chiesto, poi con l'angolo dell'ingombro sull'ancora (xmin|xmax|xc, ymin|ymax|yc)."""
        mesh = [o for o in ob if o.type == "MESH"]
        if not mesh: return None
        lo, hi = E.ingombro(mesh)
        if lato_lungo_y is not None and ((hi[1] - lo[1]) > (hi[0] - lo[0])) != lato_lungo_y:
            sposta(ob, mathutils.Matrix.Rotation(math.pi / 2, 4, "Z")); lo, hi = E.ingombro(mesh)
        (ax, vx), (ay, vy) = ancora
        dx = {"min": vx - lo[0], "max": vx - hi[0], "c": vx - (lo[0] + hi[0]) / 2}[ax]; dy = {"min": vy - lo[1], "max": vy - hi[1], "c": vy - (lo[1] + hi[1]) / 2}[ay]
        sposta(ob, mathutils.Matrix.Translation((dx, dy, 0))); lo, hi = E.ingombro(mesh); ingombri.append((lo[0], lo[1], hi[0], hi[1])); return lo, hi
    ingresso_cortile_x = (cx0 + cx1) / 2
    if "stalla" in annessi:
        ob, j, st = prendi("stalla.py", {"tipo": "stalla_con_fienile_sopra", "muro": {"pietra_a_corsi": "pietra_a_corsi", "conci_squadrati": "conci", "pietrame": "pietra_non_a_corsi"}.get(muri, "tavolato"),
                                         "copertura": manto, "attorno": "niente", "lusso": LUS * 0.7}, "stalla")
        metti(ob, (("max", cx0), ("c", (cy0 + cy1) / 2)), lato_lungo_y=True); aggiungi(ob); stati["stalla"] = st
    if "granaio" in annessi:
        ob, j, st = prendi("granaio.py", {"tipo": "grande_su_nove_funghi", "tetto": manto if manto in ("paglia", "scandole", "lastre_di_pietra") else "scandole", "vicino": "niente", "suolo": "terra_battuta"}, "granaio")
        metti(ob, (("min", cx1), ("c", (cy0 + cy1) / 2 + 1.0)), lato_lungo_y=True); aggiungi(ob); stati["granaio"] = st
    if "piccionaia" in annessi:                                             # la colombaia tonda di pietra era un privilegio del signore
        ob, j, st = prendi("piccionaia.py", {"tipo": "torre_tonda_in_pietra", "tetto": "lastre_di_pietra" if manto == "lastre_di_pietra" else "scandole", "suolo": "erba_rada"}, "piccionaia")
        metti(ob, (("min", cx0 + 1.2), ("min", cy0 + 1.2))); aggiungi(ob); stati["piccionaia"] = st
    if "cappella_privata" in annessi:
        ob, j, st = prendi("chiesa.py", {"pianta": "cappella_a_una_cella", "lusso": LUS, "attorno": "prato_falciato"}, "cappella")
        metti(ob, (("c", cx1 - 5.0), ("max", cy0 - 1.5)), lato_lungo_y=False); aggiungi(ob); stati["cappella_privata"] = st

    # ================================================================ difesa: fossato, muro di cinta o palizzata attorno a tutto
    PX0 = min(i[0] for i in ingombri) - 2.5; PX1 = max(i[2] for i in ingombri) + 2.5; PY0 = min(i[1] for i in ingombri + [(0, cy0, 0, 0)]) - 2.5; PY1 = max(i[3] for i in ingombri) + 2.5
    gate_x = ingresso_cortile_x; GW = 3.2
    misure["recinto"] = [round(PX1 - PX0, 1), round(PY1 - PY0, 1)]
    FOSSO = difesa == "fossato"; FL = float(rr.uniform(4.0, 6.0)) if FOSSO else 0.0; FP = float(rr.uniform(1.2, 1.8))
    if difesa == "muro_di_cinta":
        HC = float(rr.uniform(2.6, 3.4)); abbattuta = VECCHIO >= 0.8 and R.caso("abbattuta").random() < 0.6
        SEG["cinta_abbattuta"] = abbattuta
        pts = [("S", (PX0, PY0), (PX1, PY0)), ("E", (PX1, PY0), (PX1, PY1)), ("N", (PX1, PY1), (PX0, PY1)), ("W", (PX0, PY1), (PX0, PY0))]
        MC = M if tipo != "casa_lunga_grande" else E.Muratura("pietrame", json.load(open(E.pietre()[0])), SEME, du=0.01)
        rc = R.caso("cinta")
        for k, (l, A_, B_) in enumerate(pts):
            A_ = np.array(A_, float); B_ = np.array(B_, float); Lw_ = float(np.linalg.norm(B_ - A_)); t = (B_ - A_) / Lw_; n = np.array([t[1], -t[0]])
            if not (abbattuta and l != "S"):
                apc = [dict(u=gate_x - PX0, z=0.0, w=GW, h=2.6, testata="tutto_sesto", ghiera=0.3, spalla="dritta", passo_conci=0.26)] if l == "S" else []
                o_, _ = E.parete(f"cinta_{l}", tuple(A_), tuple(B_), 0.0, piatto(HC), MC, apc, 0.6, SEME * 90 + k, teste=(True, True), testa=True, interno=True, du=0.012)
                aggiungi(o_); continue
            # Stokesay: cinta abbattuta. Tratti rimasti in piedi (con la copertina) e tratti spianati a quote diverse, con la cresta
            # di pietrame sciolto dove il muro si è rotto, e qualche pietra caduta ai piedi
            u = 0.0; j = 0
            while u < Lw_ - 0.05:
                lt = min(float(rc.uniform(1.6, 4.5)), Lw_ - u); intero = rc.random() < 0.3
                hz = HC if intero else float(rc.uniform(0.35, HC * 0.75))
                a2 = A_ + t * u; b2 = A_ + t * (u + lt)
                o_, _ = E.parete(f"cinta_{l}{j}", tuple(a2), tuple(b2), 0.0, piatto(hz), MC, [], 0.6, SEME * 90 + k * 31 + j, teste=(j == 0, u + lt >= Lw_ - 0.05), testa=intero, interno=True, du=0.012)
                aggiungi(o_)
                if not intero:
                    for q in range(int(lt / 0.22)):
                        c3 = a2 + t * (q * 0.22 + 0.11) - n * float(rc.uniform(0.08, 0.52)); d_ = float(rc.uniform(0.12, 0.24))
                        V, F, _n = FR.blocco((d_ * 1.3, d_, d_ * 0.7), 3, SEME * 95 + k * 500 + j * 40 + q, spigolo=0.15, rumore=0.08, fratture=2)
                        V = FR.ruota(V, float(rc.uniform(0, 6.3)), float(rc.uniform(-0.4, 0.4))) + np.array([c3[0], c3[1], hz - d_ * 0.15 + float(rc.uniform(-0.05, 0.06))])
                        C = lin(np.array(PI_tinte[int(rc.integers(len(PI_tinte)))])) * (0.8 + 0.2 * FR.rumore3(V, 8, 3, q)[:, None]); B.G("pietra").aggiungi(V, F, np.clip(C, 0, 1))
                    for q in range(int(rc.integers(1, 5))):
                        c3 = a2 + t * float(rc.uniform(0, lt)) + n * float(rc.uniform(0.4, 1.8)) * (1 if rc.random() < 0.6 else -1); d_ = float(rc.uniform(0.15, 0.3))
                        V, F, _n = FR.blocco((d_ * 1.4, d_, d_ * 0.8), 3, SEME * 96 + k * 500 + j * 40 + q, spigolo=0.15, rumore=0.08, fratture=2)
                        V = FR.ruota(V, float(rc.uniform(0, 6.3))) + np.array([c3[0], c3[1], d_ * 0.2])
                        C = lin(np.array(PI_tinte[int(rc.integers(len(PI_tinte)))])) * (0.8 + 0.2 * FR.rumore3(V, 8, 3, q)[:, None]); B.G("pietra").aggiungi(V, F, np.clip(C, 0, 1))
                u += lt; j += 1
        stati["difesa"] = "costruito" + (" (abbattuta in parte)" if abbattuta else "")
    elif difesa == "palizzata":                                             # cinta di pali della bottega delle difese, con la porta
        D_P = 0.24; H_P = float(rr.uniform(2.6, 3.2))
        lati_p = [((PX0, PY0), (PX1, PY0)), ((PX1, PY0), (PX1, PY1)), ((PX1, PY1), (PX0, PY1)), ((PX0, PY1), (PX0, PY0))]
        k = 0
        for (A_, B_) in lati_p:
            A_ = np.array(A_); B_ = np.array(B_); Lw_ = float(np.linalg.norm(B_ - A_)); t = (B_ - A_) / Lw_; s = 0.0
            while s < Lw_:
                p = A_ + t * s
                if not (abs(A_[1] - PY0) < 0.01 and abs(B_[1] - PY0) < 0.01 and abs(p[0] - gate_x) < GW / 2 + 0.2):
                    B.palo(np.array([p[0], p[1], 0.0]), H_P * float(rr.uniform(0.95, 1.04)), D_P / 2 * float(rr.uniform(0.85, 1.1)), SEME * 3 + k, marcio=0.35 * VECCHIO); k += 1
                s += D_P * float(rr.uniform(0.98, 1.06))
            n3 = np.array([-t[1], t[0], 0.0]) * 0.22
            for zc in (0.5, H_P - 0.6):
                a3 = np.array([A_[0], A_[1], zc]) + n3; b3 = np.array([B_[0], B_[1], zc]) + n3; B.traversa(a3, b3, 0.07, SEME * 9 + k + int(zc * 10))
        for s_ in (-1, 1): B.palo(np.array([gate_x + s_ * (GW / 2 + 0.15), PY0, 0.0]), H_P + 0.6, 0.17, SEME * 4 + s_, punta=False, scort=True, infisso=0.9)
        B.trave([gate_x - GW / 2 - 0.5, PY0, H_P + 0.35], [gate_x + GW / 2 + 0.5, PY0, H_P + 0.35], 0.15, SEME * 5)
        stati["difesa"] = "costruito (pali della bottega delle difese)"
    elif FOSSO:
        stati["difesa"] = "costruito (fossato e ponte)"
    else: stati["difesa"] = "non si applica"
    # ================================================================ terreno unico: cortile di terra battuta, prato, fossato con l'acqua
    G0x, G1x, G0y, G1y = PX0 - 3.0 - FL, PX1 + 3.0 + FL, PY0 - 3.0 - FL, PY1 + 3.0 + FL
    D = 0.1; Xg, Yg = np.meshgrid(np.arange(G0x, G1x + D / 2, D), np.arange(G0y, G1y + D / 2, D), indexing="ij")
    dfuori = np.maximum.reduce([PX0 - Xg, Xg - PX1, PY0 - Yg, Yg - PY1])                 # distanza fuori dalla cinta
    Zg = 0.03 * np.sin(Xg * 0.5 + SEME) * np.cos(Yg * 0.4) + 0.02 * np.sin(Xg * 1.7 - Yg * 1.3)
    if FOSSO:                                                                # fossato: fondo concavo a 1,5 m dalla cinta, largo FL
        q = (dfuori - 1.2) / FL; Zg = Zg - FP * np.clip(np.sin(np.clip(q, 0, 1) * math.pi), 0, 1) ** 0.7
    nu_, nv_ = Xg.shape; idx = np.arange(nu_ * nv_).reshape(nu_, nv_)
    Fq = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4); Vt = np.stack([Xg, Yg, Zg - 0.012], -1).reshape(-1, 3)
    cortile = (Xg > cx0) & (Xg < cx1) & (Yg > cy0) & (Yg < cy1 + 1.0)
    sent = (np.abs(Xg - gate_x) < 1.4) & (Yg < cy0 + 0.5)
    # cortile di terra battuta: nudo dove si passa (dalla porta del recinto alle porte, lungo i muri), erba rada a chiazze negli angoli
    chiazze = smooth(0.35, 0.75, FR.rumore3(Vt, 0.35, 3, SEME + 7).reshape(Xg.shape) * 0.5 + 0.5)
    passaggio = smooth(2.2, 0.4, np.abs(Xg - gate_x)) * ((Yg > cy0) & (Yg < cy1 + 1.0))
    nudo = np.clip(cortile * np.maximum(0.95 - 0.7 * chiazze, passaggio) + sent * 0.9, 0, 1)
    for (a0, b0, a1, b1) in ingombri: nudo = np.maximum(nudo, smooth(1.2, 0.0, np.maximum.reduce([a0 - Xg, Xg - a1, b0 - Yg, Yg - b1])) * 0.8)
    RC = B.RC; COL = lin(RC["tinte"]["erba"]) * (1 - nudo[..., None]) + lin(RC["tinte"]["terra"]) * nudo[..., None]
    if FOSSO: fango = smooth(-0.3, -0.9, Zg); COL = COL * (1 - fango[..., None] * 0.6) + lin([0.22, 0.2, 0.14]) * fango[..., None] * 0.6
    COL = COL * (0.88 + 0.12 * FR.rumore3(Vt, 3, 3, SEME + 1).reshape(Xg.shape)[..., None])
    ms = FR.Maglia("suolo"); ms.aggiungi(Vt, Fq, COL.reshape(-1, 3)); ms.scrivi(FR.materiale_vertici("suolo", 0.95))
    if FOSSO:                                                                # acqua ferma e verde scura, col ponte di legno davanti alla porta del cortile
        zw = -FP * 0.55; xs_ = np.array([G0x, G1x]); ys_ = np.array([G0y, G1y])
        Vw = np.array([[G0x, G0y, zw], [G1x, G0y, zw], [G1x, G1y, zw], [G0x, G1y, zw]]); Fw = np.array([[0, 1, 2, 3]])
        mw_ = FR.Maglia("acqua"); mw_.aggiungi(Vw, Fw, np.tile(lin([0.12, 0.16, 0.1]), (4, 1))); mw_.scrivi(FR.materiale_vertici("acqua", 0.05))
        yb0, yb1 = PY0 - 1.0 - FL, PY0 + 0.3
        for s_ in (-1, 1):
            for yy in np.linspace(yb0 + 0.6, yb1 - 0.6, 3): B.palo(np.array([gate_x + s_ * 1.1, yy, -FP]), FP + 0.25, 0.11, SEME * 40 + int(yy * 3) + s_, punta=False, infisso=0.3)
            B.trave([gate_x + s_ * 1.1, yb0, 0.2], [gate_x + s_ * 1.1, yb1, 0.2], 0.12, SEME * 41 + s_, cortec=False)
        for k, yy in enumerate(np.arange(yb0, yb1, 0.24)): B.asse([gate_x - 1.3, yy + 0.12, 0.3], 2.6, 0.23, 0.05, SEME * 42 + k, (1, 0, 0), (0, 1, 0))
    PR = RC["prato"]; passo = PR["passo_m"] * 2.0
    gx, gy = np.meshgrid(np.arange(G0x + 0.2, G1x - 0.2, passo), np.arange(G0y + 0.2, G1y - 0.2, passo), indexing="ij")
    gx = (gx + rr.uniform(-0.45, 0.45, gx.shape) * passo).ravel(); gy = (gy + rr.uniform(-0.45, 0.45, gy.shape) * passo).ravel()
    keep = np.ones(len(gx), bool)
    for (a0, b0, a1, b1) in ingombri: keep &= ~((gx > a0 - 0.1) & (gx < a1 + 0.1) & (gy > b0 - 0.1) & (gy < b1 + 0.1))
    inc = (gx > cx0) & (gx < cx1) & (gy > cy0) & (gy < cy1 + 1.0)
    pc = np.clip(FR.rumore3(np.stack([gx, gy, np.zeros(len(gx))], -1), 0.35, 3, SEME + 7) * 0.5 + 0.5, 0, 1)
    keep &= ~(inc & ((rr.random(len(gx)) > smooth(0.45, 0.85, pc) * 0.8) | (np.abs(gx - gate_x) < 2.0)))
    keep &= ~((np.abs(gx - gate_x) < 1.4) & (gy < cy0 + 0.5))
    if FOSSO: dd = np.maximum.reduce([PX0 - gx, gx - PX1, PY0 - gy, gy - PY1]); keep &= ~((dd > 1.6) & (dd < 1.2 + FL - 0.4))
    gx, gy = gx[keep], gy[keep]
    FR.carte_da_tela("prato", FR.tela_erba(SEME + 61, RC["tinte"]["erba_ciuffo"], [0.66, 0.6, 0.4], quota_secco=0.25, fiori=PR["fiori"]),
                     FR.quad_incrociati(gx, gy, np.zeros(len(gx)), rr.uniform(*PR["alta_m"]["falciata"], len(gx)) * 1.3, PR["largo_m"], SEME + 62))
    ntri = B.scrivi()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, PEZZO + ".blend"))
    shutil.rmtree(PARTI, ignore_errors=True)

    G_ = REG["variabili"]["gruppi"]
    def voce(nome, valore, stato="costruito"): return {"variabile": G_.get(nome, nome), "valore": valore, "stato": stato, "valori_non_costruibili": []}
    st_ann = "; ".join(f"{a}: {stati.get(a, 'non costruito')}" for a in annessi) or "costruito"
    R.registro["variabili"] = {"tipo": voce("tipo", tipo), "muri": voce("muri", muri, stati.get("casa", "costruito")), "difesa": voce("difesa", difesa, stati.get("difesa")),
                               "tetto": voce("tetto", manto, stati.get("tetto")), "camino": voce("camino", camino, stati.get("camino", "non costruito")),
                               "annessi": voce("annessi", annessi, st_ann), "finestre": voce("finestre", finestre, "costruito" if tipo != "casa_lunga_grande" else "non si applica (casa.py)"),
                               "stemma": voce("stemma", stemma)}
    R.registro["scelte"].update({"tipo": tipo, "muri": muri, "difesa": difesa, "tetto": manto, "camino": camino, "annessi": annessi, "finestre": finestre, "stemma": stemma, "stato": STATO, "torre": bool(torre_)})
    R.registro["misure"].update(misure); R.registro["segni"].update(SEG); R.registro["parti"] = stati
    t_ = lambda s: (s if isinstance(s, str) else ", ".join(s)).replace("_", " ")
    segni = [x for x in (f"{SEG['aperture_murate']} aperture murate" if SEG["aperture_murate"] else "", "finestra cambiata" if SEG["finestra_cambiata"] else "", "cinta abbattuta" if SEG["cinta_abbattuta"] else "") if x]
    righe = [f"{t_(tipo)} · {STATO}" + (" · con la torre" if torre_ else ""), f"sala {L:.1f} × {W:.1f} m · {t_(muri)} · tetto {t_(manto)} · camino {t_(camino)}",
             f"difesa {t_(difesa)} · annessi: {t_(annessi) or 'nessuno'} · finestre {t_(finestre)}" + (" · stemma" if stemma != "nessuno" else ""), ", ".join(segni)]
    json.dump({"seme": SEME, "tipo": tipo, "regole": R.registro, "avvisi": list(R.avvisi), "righe_pezzo": [r for r in righe if r], "quad": int(ntri),
               "ingombro_m": [round(G1x - G0x, 1), round(G1y - G0y, 1), round(max(HT if torre_ else 0, Hw + W / 2 + 3), 1)],
               "agganci": {"origine": "centro della sala a terra; cortile e porta del recinto verso -y", "porta_recinto": [round(gate_x, 2), round(PY0, 2)], "recinto": [round(PX0, 2), round(PY0, 2), round(PX1, 2), round(PY1, 2)]}},
              open(os.path.join(OUT, PEZZO + ".json"), "w"), indent=1, ensure_ascii=False, default=float)
    print("SIGNORE OK", tipo, muri, difesa, manto, camino, annessi, finestre, stemma, STATO, "torre" if torre_ else "", SEG)
