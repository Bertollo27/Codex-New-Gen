# Casa intera del villaggio (villaggio medievale, 25/12).
# Uso a sé:  python3 casa.py SEME CARTELLA      (SCHEDE='{"pianta":"a_L","piani":"due_piani","muro":"graticcio","lusso":0.3}')
#   -> CARTELLA/casa.blend + casa.json (registro: scelte, misure, variabili con stato, righe dell'etichetta, agganci)
# Struttura minima nel codice: corpi (rettangoli: casa, ala, stalla; o tondo), piani, pareti con aperture vere, un tetto
# per corpo, porte, finestre, fuoco, annessi, dettagli, ciò che sta addosso e attorno. Frequenze, «sposta» e coerenze
# dalla scheda ricerca-reale/schede-variabili/casa.json; misure in regole/casa.json.
# Riuso senza copiare: pareti con aperture, ghiere e cantonali da edifici_speciali.py (trame di muro.py e muro_facce.py,
# qui si aggiungono graticcio, terra cruda e tronchi); tetti da tetto.py; battenti da porta.py; chiusure e scuri da
# finestra.py; scala esterna da scala.py; legna da legna.py; alberi da albero.py; pozzo da pozzo.py; recinto da recinzione.py.
# Coordinate: casa centrata nell'origine, colmo del corpo principale lungo x, la strada verso y < 0. Se il timpano dà
# sulla strada, alla fine tutto gira di 90° (la porta sta già sul timpano ovest, che diventa il fronte).
import math, os, sys, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import edifici_speciali as E
from regole import RICERCA as RICERCA_DIR, CARTELLA_REGOLE
import muro_facce as MF
from muro import lin, smooth, vrum

# ============================================================ trame in più per le case (come in muro.py)
CASA_MURO = {}
_trama_base = E.trama
def trama_casa(tipo, Lx, Hx, seme, du, pietra, P=None, mattone=None, legno_mat=None):
    """Le trame degli edifici speciali più graticcio, terra cruda e tronchi (muro_facce), con i parametri della casa."""
    if tipo not in ("graticcio", "terra_cruda", "tronchi"):
        return _trama_base(tipo, Lx, Hx, seme, du, pietra, P, mattone or CASA_MURO.get("mattone"), legno_mat)
    U, V = np.meshgrid(np.arange(0, Lx + du / 2, du), np.arange(0, Hx + du / 2, du), indexing="ij")
    P = P or E.parametri_pietra(seme, pietra)
    if tipo == "graticcio":
        dep, col, info = MF.graticcio(U, V, Lx, Hx, seme, CASA_MURO["apparecchio"], CASA_MURO["legno"], CASA_MURO["riempimento"], P, E.FM)
    elif tipo == "terra_cruda":
        dep, col, info = MF.terra_cruda(U, V, seme, CASA_MURO["terra"], E.FM)
    else:
        dep, col, info = MF.tronchi(U, V, seme, CASA_MURO["legno"], E.FM)
    return U, V, dep, col, info
E.trama = trama_casa


def trave(nome, P0, ax, lung, w, h, LG, seme, su=(0, 0, 1), du=0.006):
    """Trave squadrata di legno: quattro facce lunghe e due teste, fibra lungo l'asse (porta.legno)."""
    from porta import legno
    ax = np.asarray(ax, float); ax = ax / np.linalg.norm(ax); su = np.asarray(su, float)
    b = np.cross(su, ax); b = b / np.linalg.norm(b); c = np.cross(ax, b); P0 = np.asarray(P0, float); out = []
    facce = [("su", P0 - b * w / 2 + c * h / 2, ax, b, lung, w), ("giu", P0 + b * w / 2 - c * h / 2, ax, -b, lung, w),
             ("dx", P0 + b * w / 2 + c * h / 2, ax, -c, lung, h), ("sx", P0 - b * w / 2 - c * h / 2, ax, c, lung, h),
             ("t0", P0 - c * h / 2 - b * w / 2, c, b, h, w), ("t1", P0 + ax * lung - b * w / 2 - c * h / 2, b, c, w, h)]
    for k, (s, O, ex, ey, a, bb) in enumerate(facce):
        U, V = np.meshgrid(np.arange(0, a + du / 2, du), np.arange(0, bb + du / 2, du), indexing="ij")
        if s in ("t0", "t1"):                                   # testa: anelli
            rr = np.hypot(U - a / 2, V - bb / 2); co = LG["colori"]
            col = lin(np.array(co["chiaro"])) * (0.85 + 0.12 * np.sin(rr / 0.004))[..., None] * 0.8; dep = 0.0005 * np.sin(rr / 0.004)
        else:
            col, dep = legno(U, V, LG, seme + k, verticale=False)
            spig = smooth(0.012, 0.0, np.minimum(V, bb - V)); dep = dep - 0.004 * spig; col = col * (1 - 0.18 * spig[..., None])
        o = E.piano(f"{nome}_{s}", O, ex, ey, U, V, dep, col, 1.0)
        if o: out.append(o)
    return out


if __name__ == "__main__":
    import bpy, mathutils
    from schede import RegoleSchede, fattore_sposta
    from regole import RICERCA, CARTELLA_REGOLE
    SEME, OUT = int(sys.argv[-2]), sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
    PARTI = os.path.join(OUT, "parti"); os.makedirs(PARTI, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _sc = json.loads(os.environ.get("SCHEDE", "{}") or "{}")
    R = RegoleSchede("casa", SEME, lusso=_sc.get("lusso"))
    SC = R._scelte; LUS = R.lusso
    REG = json.load(open(os.path.join(CARTELLA_REGOLE, "casa.json"), encoding="utf-8"))
    sv = json.load(open(os.path.join(RICERCA, "schede-variabili", "casa.json"), encoding="utf-8")); CM = sv.get("caso_medio", "")
    contesto = {"V-LUS": R.scale.get("V-LUS"), "V-REG": SC.get("regione", "centro_europea"), "V-EPO": SC.get("epoca", "basso_medioevo"),
                "V-ABB": SC.get("abbandono", "abitato"), "V-STG": SC.get("stagione", "estate"), "V-INS": "villaggio", "V-STA": None}
    USURA, ETA = R.cursori.get("usura", 1.0), R.cursori.get("eta", 1.0)
    avvisi = []; stato = {}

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
    def insieme(nome, sez, vid, escludi=(), almeno_uno=True, massimo=3):
        if nome in SC: v = SC[nome]; return v if isinstance(v, list) else [x for x in str(v).split(",") if x]
        r = R.caso(nome); fq = freq(sez, vid)
        out = [k for k, f in fq.items() if k not in escludi and r.random() < f * 1.4]
        if not out and almeno_uno:
            ids = [k for k in fq if k not in escludi]; p = np.array([fq[k] for k in ids]); out = [ids[int(r.choice(len(ids), p=p / p.sum()))]]
        return out[:massimo]
    def scegli(nome, valori, pesi=None):
        r = R.caso(nome); p = np.array(pesi if pesi is not None else [1.0] * len(valori), float); return valori[int(r.choice(len(valori), p=p / p.sum()))]

    # ================================================================== scelte (coerenze della scheda casa)
    pianta = estrai("pianta", "forma_base", "pianta")
    piani = estrai("piani", "forma_base", "piani", escludi=("due_piani", "tre_piani_o_più") if pianta == "tonda" else ())
    if pianta == "tonda" and piani in ("due_piani", "tre_piani_o_più"): piani = "un_piano"
    verso = estrai("verso_la_strada", "forma_base", "verso_la_strada")
    accost = estrai("accostamento", "forma_base", "accostamento",
                    escludi=("a_schiera",) if pianta in ("tonda", "a_corte", "a_L") else ())
    porte = estrai("porte", "struttura", "porte", escludi=("carraia_più_pedonale", "tre_o_più") if piani == "capanna_un_vano" else ())
    finestre = estrai("finestre_per_lato", "struttura", "finestre_per_lato",
                      escludi=("molte_e_ai_piani",) if piani in ("capanna_un_vano", "un_piano") else ())
    fuoco = estrai("fuoco", "struttura", "fuoco")
    muro_s = estrai("muro", "materiali_finitura_decoro", "muro")
    copertura = estrai("copertura", "materiali_finitura_decoro", "copertura")
    decoro = estrai("decoro", "materiali_finitura_decoro", "decoro", escludi=() if muro_s in ("graticcio", "tronchi") else ("intaglio_delle_travi",))
    npiani = {"capanna_un_vano": 1, "un_piano": 1, "un_piano_e_soppalco": 1, "due_piani": 2, "tre_piani_o_più": 3}[piani]
    ann_esc = ["nessuno"]
    if npiani < 2: ann_esc += ["ballatoio_di_legno"]
    if piani in ("capanna_un_vano", "un_piano"): ann_esc += ["scala_esterna"]
    if pianta == "tonda": ann_esc += ["loggia_o_portico", "ballatoio_di_legno", "scala_esterna", "bottega_sulla_strada_con_banco"]
    annessi = insieme("annessi", "struttura", "annessi", escludi=tuple(ann_esc), almeno_uno=False, massimo=2)
    dettagli = insieme("dettagli", "struttura", "dettagli", almeno_uno=False, massimo=3)
    if muro_s not in ("pietra_non_a_corsi", "pietra_a_corsi", "conci", "mattoni"):
        dettagli = [d for d in dettagli if d not in ("buche_pontaie", "aperture_murate")]
    addosso = insieme("su_muri_e_tetto", "sopra_addosso", "su_muri_e_tetto", escludi=("niente",), almeno_uno=False, massimo=3)
    if "insegna_della_bottega" in addosso and "bottega_sulla_strada_con_banco" not in annessi and R.caso("insegna").random() < 0.5: addosso.remove("insegna_della_bottega")
    if "nido_sul_comignolo" in addosso and fuoco not in ("un_camino", "due_camini_o_più"): addosso.remove("nido_sul_comignolo")
    meteo = estrai("stagione_e_meteo", "sopra_addosso", "stagione_e_meteo")
    vicino = insieme("vicino", "attorno", "vicino", almeno_uno=True, massimo=2)
    recinto = estrai("recinto_della_casa", "attorno", "recinto_della_casa", escludi=("muro_di_cinta",) if LUS < 0.4 else ())
    if accost == "a_schiera" and recinto != "nessuno": recinto = "nessuno"
    # camino e tetto (coerenza): paglia o canna -> comignolo alto di pietra o niente camino (foro del fumo)
    comignolo_alto = copertura in ("paglia", "canna") and fuoco in ("un_camino", "due_camini_o_più")

    # ---- materiali del muro
    rp = R.caso("pietra"); cand = [p for p in E.pietre() if "ardesia" not in p]
    PI = json.load(open(cand[int(rp.integers(len(cand)))], encoding="utf-8"))
    LG = E.materiale(scegli("legno", ["legno-quercia", "legno-abete"], [0.6, 0.4]))
    tipo_m = REG["muro_per_scheda"][muro_s]
    import glob
    terre = sorted(glob.glob(os.path.join(CARTELLA_REGOLE, "materiali", "terra-battuta-*.json")))
    CASA_MURO.update(legno=LG, terra=json.load(open(terre[int(R.caso("terra").integers(len(terre)))], encoding="utf-8")) if terre else None)
    finitura = "a_vista"
    if tipo_m == "graticcio":
        app = scegli("apparecchio", ["graticcio_maglia_quadra", "graticcio_stecche_fitte", "graticcio_decorato"], [0.5, 0.4, 0.1 + 0.6 * LUS])
        fin_g = scegli("riempimento", ["a_vista", "intonaco_di_terra", "scialbo_di_calce", "intonaco_dipinto"], [0.3, 0.3, 0.3, 0.05 + 0.3 * LUS])
        CASA_MURO.update(apparecchio=app, riempimento=E.FM["riempimento_a_vista"] if fin_g == "a_vista" else E.FM["intonaci"][fin_g])
        finitura = fin_g
    elif tipo_m in ("pietrame", "pietra_a_corsi", "mattoni"):
        finitura = scegli("finitura", ["a_vista", "scialbo_di_calce", "intonaco"], [0.55, 0.3, 0.15])
    if tipo_m == "mattoni":
        CASA_MURO["mattone"] = E.materiale(scegli("mattone", ["terracotta-mattone", "terracotta-mattone_giallo"], [0.75, 0.25]))
    pietrosa = tipo_m in ("pietrame", "pietra_a_corsi", "conci_squadrati", "mattoni")
    strati = []
    if "edera_o_rampicante" in addosso: strati.append("edera")
    if R.caso("muschio").random() < 0.25 * ETA and pietrosa: strati.append("muschio_e_licheni")
    if finitura in ("scialbo_di_calce", "intonaco") and R.caso("caduto").random() < 0.3 * ETA: strati.append("intonaco_caduto")
    UM = 0.25 * (0.6 + 0.4 * ETA)
    M = E.Muratura(tipo_m, PI, SEME * 10 + 1, finitura=finitura if tipo_m != "graticcio" else "a_vista", strati=strati,
                   cantonali=tipo_m in ("pietrame", "pietra_a_corsi"), legno_mat=LG, du=0.006, eta=ETA, umido=UM)
    M.nord = 0.6

    # ================================================================== misure
    W = R.misura("largo")
    if pianta == "casa_lunga":
        pv = var("misure", "lungo_su_largo")["per_valore"]["casa_lunga"]; rr_ = R.caso("lungo_casa_lunga")
        rap = float(rr_.triangular(pv["campo"][0], pv["moda"], min(pv["campo"][1], 4.2)))
    elif pianta in ("quadrata", "tonda"): rap = float(R.caso("quadra").uniform(1.0, 1.15)); R.misura("lungo_su_largo")
    else: rap = R.misura("lungo_su_largo")
    if piani == "capanna_un_vano": W = min(W, 4.4); rap = min(rap, 1.5)
    if pianta == "a_corte": rap = max(rap, 2.0)
    L = W * rap
    Hp = R.misura("alto_piano")
    Hg1 = float(np.clip(R.misura("alto_gronda"), 1.8, 2.6))
    Hg = {"capanna_un_vano": float(R.caso("hcap").uniform(1.5, 1.85)), "un_piano": Hg1, "un_piano_e_soppalco": Hg1 + R.misura("soppalco_in_più"),
          "due_piani": 2 * Hp + 0.25, "tre_piani_o_più": 3 * Hp + 0.4}[piani]
    SPm = R.misura("spessore_muro_pietra_o_terra")
    SP = {"graticcio": 0.24, "tronchi": 0.3}.get(tipo_m, SPm)
    sporto = R.misura("sporto_piano_alto") if (tipo_m == "graticcio" and npiani >= 2) else 0.0
    if sporto < 0.18 or verso != "gronda_sulla_strada": sporto = 0.0       # il piano alto sporge sulla strada, che qui è il lato di gronda
    zb = 0.0                                                     # piede dei muri della casa (sul pendio: sopra il seminterrato)
    Hsem = 2.1 if accost == "su_un_pendio_con_piano_seminterrato" else 0.0
    zb = Hsem
    R.registro["misure"].update({"lungo": round(L, 2), "largo": round(W, 2), "muro_alto_gronda": round(Hg, 2), "muro_spesso": round(SP, 2),
                                 "sporto_piano_alto": round(sporto, 2)})

    oggetti = []
    def aggiungi(x):
        if x is None: return
        if isinstance(x, (list, tuple)): oggetti.extend(o for o in x if o is not None)
        else: oggetti.append(x)
    piatto = lambda h: (lambda u: np.full(np.shape(u), h, float))

    # ================================================================== tetti: forma per corpo (pianta_e_tetto) e pendenza
    forme_t = REG["tetto_per_pianta"]["capanna_un_vano" if piani == "capanna_un_vano" else pianta]
    forma_t = SC.get("forma_tetto") or forme_t[int(R.caso("forma_tetto").choice(len(forme_t), p=np.array([0.6, 0.25, 0.15][:len(forme_t)]) / sum([0.6, 0.25, 0.15][:len(forme_t)])))]
    if verso == "timpano_sulla_strada" and forma_t in ("padiglione",): forma_t = "capanna"
    if accost == "a_schiera": forma_t = "capanna"
    # soppalco con la scala esterna: la porta alta sta nel timpano, quindi serve un timpano pieno (niente falda di testa)
    if piani == "un_piano_e_soppalco" and "scala_esterna" in annessi and forma_t in ("padiglione", "mezzo_padiglione"): forma_t = "capanna"
    sul = ["niente"]
    if fuoco in ("un_camino", "due_camini_o_più"): sul = ["comignolo"]
    elif fuoco == "focolare_centrale_foro_nel_tetto": sul = ["foro_o_lanterna_del_fumo"]
    sup_t = ["neve"] if meteo == "neve_sul_tetto" else (["muschio"] if "muschio_e_licheni" in strati else ["pulito"])
    sc_tetto = {"sul_tetto": sul, "superficie": sup_t, "lusso": LUS}
    if "nido_sul_comignolo" in addosso: sc_tetto["nido"] = True

    def tetto_corpo(nome, forma, Lr, Pr, H, centro, ruota=0.0, z0=0.0, sc=None, seme=0):
        cart = os.path.join(PARTI, "tetto_" + nome)
        try:
            j = E.tetto(SEME * 10 + 2 + seme, cart, forma, copertura, Lr, Pr, H, sc or sc_tetto)
        except RuntimeError as e:
            avvisi.append(f"tetto {nome} {forma}: rifatto a capanna ({str(e)[-120:]})"); forma = "capanna"
            j = E.tetto(SEME * 10 + 2 + seme, cart, forma, copertura, Lr, Pr, H, sc or sc_tetto)
        ob = E.importa(os.path.join(cart, "tetto.blend"), E.TETTO_TIENI, E.TETTO_SCARTA, sposta=(centro[0], centro[1], z0), ruota_z=ruota, prefisso=f"tetto_{nome}_")
        aggiungi(ob)
        # quota più bassa delle falde di testa (mezzo padiglione): il muro di timpano si ferma lì, non a una frazione fissa
        te = [o for o in ob if "testa_" in o.name and o.type == "MESH"]
        TESTA[nome] = min(min((o.matrix_world @ v.co).z for v in o.data.vertices) for o in te) if te else None
        return j, math.radians(j["regole"]["misure"]["pendenza"]), forma
    TESTA = {}

    # ================================================================== porte e finestre dai loro generatori
    tp_porta = REG["porta_per_muro"][muro_s]
    if isinstance(tp_porta, list): tp_porta = tp_porta[int(R.caso("testata_porta").integers(len(tp_porta)))]
    if copertura == "paglia" and piani == "capanna_un_vano": tp_porta = "architrave_dritto_di_legno"
    TESTATA = {"architrave_dritto_di_legno": "dritta", "architrave_dritto_di_pietra": "dritta", "arco_a_tutto_sesto": "tutto_sesto",
               "arco_ribassato": "ribassato", "arco_a_sesto_acuto": "acuto", "piattabanda_di_mattoni": "dritta", "a_mensole_o_arco_a_spalla": "dritta"}
    def modello_porta(nome, schede):
        cart = os.path.join(PARTI, nome); j = E.lancia("porta.py", SEME * 10 + 4 + len(nome), cart, schede)
        ob = E.importa(os.path.join(cart, "porta.blend"), ("battente", "Torus", "spalla_porta", "tenda"), (), prefisso=nome + "_")
        sp = [o for o in ob if "spalla_porta" in o.name]; lo, hi = E.ingombro(sp or ob)
        for o in ob: bpy.context.scene.collection.objects.unlink(o)
        tieni = [o for o in ob if "spalla_porta" not in o.name]
        return {"ogg": tieni, "w": float(hi[0] - lo[0]), "hd": float(hi[2]), "sp": float(j["regole"]["misure"].get("spessore_muro") or 0.6),
                "testata": TESTATA.get(j["regole"]["scelte"].get("testata", schede.get("testata")), "dritta"), "j": j}
    tipo_porta = "graticcio_o_vimini" if (piani == "capanna_un_vano" and LUS < 0.1) else scegli("tipo_porta", ["a_un_battente", "divisa_in_alto_e_basso"], [0.82, 0.18])
    sc_porta = {"tipo": tipo_porta, "testata": tp_porta, "attorno": "nessuno", "lusso": LUS,
                "addosso": "croce_o_segno_di_benedizione" if "croce_o_segno_sopra_la_porta" in addosso else "niente"}
    PORTA = modello_porta("porta", sc_porta)
    CARRAIA = modello_porta("carraia", {"tipo": "carraia", "testata": "architrave_dritto_di_legno" if not pietrosa else tp_porta, "attorno": "nessuno",
                                        "lusso": LUS, "addosso": "niente"}) if porte == "carraia_più_pedonale" else None
    forma_f = [f for lim, f in REG["finestra_per_lusso"] if LUS >= lim][-1]
    if tipo_m in ("conci_squadrati", "pietra_a_corsi") and LUS > 0.35 and R.caso("arco_f").random() < 0.4: forma_f = "ad_arco"
    chius = [c for lim, c in REG["chiusura_per_lusso"] if LUS >= lim][-1]
    scuri = scegli("scuri", ["nessuno", "un_anta_interna", "due_ante_esterne", "anta_a_ribalta_in_alto"], [0.15, 0.35, 0.35, 0.15])
    if chius == "aperta_solo_scuri" and scuri == "nessuno": scuri = "un_anta_interna"
    def modello_finestra(nome, schede):
        cart = os.path.join(PARTI, nome); j = E.lancia("finestra.py", SEME * 10 + 5 + len(nome), cart, schede)
        ob = E.importa(os.path.join(cart, "finestra.blend"), ("luce", "scuro", "Cylinder", "spalla", "tenda"), (), prefisso=nome + "_")
        sp = [o for o in ob if "spalla" in o.name]; lo, hi = E.ingombro(sp or ob)
        for o in ob: bpy.context.scene.collection.objects.unlink(o)
        cx = float(lo[0] + hi[0]) / 2
        tieni = [o for o in ob if "spalla" not in o.name]
        for o in tieni: o.matrix_world = mathutils.Matrix.Translation((-cx, 0, 0)) @ o.matrix_world
        return {"ogg": tieni, "w": float(hi[0] - lo[0]), "h": float(hi[2] - lo[2]), "dav": float(lo[2]),
                "sp": float(j["regole"]["misure"].get("spessore_muro") or 0.6), "testata": "tutto_sesto" if schede["forma"] == "ad_arco" else "dritta", "j": j}
    FIN = modello_finestra("finestra", {"forma": forma_f, "chiusura": chius, "scuri": scuri, "cornice": "nessuna", "accessori": [], "addosso": "niente",
                                        "attorno": "muro_pieno", "lusso": LUS})
    if FIN["testata"] == "tutto_sesto": FIN["h"] = FIN["h"] - FIN["w"] / 2
    BOTTEGA = modello_finestra("bottega", {"forma": "a_banco_di_bottega", "chiusura": "aperta_solo_scuri", "scuri": "anta_a_ribalta_in_basso_da_banco",
                                           "cornice": "nessuna", "accessori": [], "addosso": "niente", "attorno": "muro_pieno", "lusso": LUS}) \
        if "bottega_sulla_strada_con_banco" in annessi else None

    def monta(mod, a, dz):
        """Copie dei pezzi del modello (porta o finestra) nel vano a: x del modello lungo il muro, y del modello verso
        dentro; i pezzi dentro lo spessore restano alla stessa frazione dello spessore del muro della casa."""
        mw = a["mondo"]; t = np.array(mw["t"]); c = np.array(mw["centro"]); spm = mw["spesso"]
        for o in mod["ogg"]:
            lo, hi = E.ingombro([o]) if o.type == "MESH" else (np.zeros(3), np.zeros(3)); yc = float(lo[1] + hi[1]) / 2
            dy = yc * (spm / mod["sp"] - 1.0) if yc > 0.05 else 0.0
            k = o.copy()
            if o.data is not None: k.data = o.data.copy()
            bpy.context.scene.collection.objects.link(k)
            k.matrix_world = (mathutils.Matrix.Translation((c[0], c[1], mw["z0"] + dz)) @ mathutils.Matrix.Rotation(math.atan2(t[1], t[0]), 4, "Z") @
                              mathutils.Matrix.Translation((0, dy, 0))) @ o.matrix_world
            oggetti.append(k)

    def vano_porta(u, mod=None, z=0.0):
        mod = mod or PORTA; ts = mod["testata"]; w = mod["w"]; hd = mod["hd"]
        h = hd - (w / 2 if ts == "tutto_sesto" else 0.22 * w / 2 if ts == "ribassato" else 0)
        if ts == "acuto": c_ = w / 2; Rr = 1.7 * c_; h = hd - math.sqrt(Rr * Rr - (c_ - Rr) ** 2)
        return dict(u=u, z=z, w=w, h=h, testata=ts, spalla="dritta", ghiera=(0.2 if ts != "dritta" and pietrosa else 0.0), stipiti=pietrosa,
                    passo_conci=0.22, tipo="porta", mod=mod)
    def vano_finestra(u, z, mod=None):
        mod = mod or FIN
        return dict(u=u, z=z, w=mod["w"], h=mod["h"], testata=mod["testata"], spalla="strombata" if SP > 0.45 else "dritta", rapporto=1.25,
                    ghiera=(0.16 if mod["testata"] != "dritta" and pietrosa else 0.0), stipiti=pietrosa, passo_conci=0.17, davanzale=False,
                    stipite_largo=(0.14, 0.22), stipite_alto=(0.16, 0.24), finestra=True, tipo="finestra", mod=mod)
    def posti(Lw, n, evita, w, margine=0.9):
        """n posti lungo un muro, lontani dagli angoli e dai vani già presi."""
        out = []
        if n <= 0: return out
        for k in range(n):
            u = margine + (Lw - 2 * margine) * (k + 0.5) / n
            for e, half in evita:
                if abs(u - e) < half + w / 2 + 0.6: u = e + math.copysign(half + w / 2 + 0.7, u - e if u != e else 1)
            if margine * 0.7 < u < Lw - margine * 0.7 and all(abs(u - x) > w + 0.3 for x in out): out.append(u)
        return out
    nfin = {"nessuna": (0, 0, 0), "una_o_due": (int(R.caso("nf").integers(1, 3)), int(R.caso("nf2").integers(0, 2)), 1),
            "tre_quattro": (int(R.caso("nf").integers(3, 5)), int(R.caso("nf2").integers(1, 3)), 1),
            "molte_e_ai_piani": (int(R.caso("nf").integers(3, 6)), int(R.caso("nf2").integers(2, 4)), 2)}[finestre]

    # ================================================================== corpi
    TA = math.tan(math.radians(40))
    corpi = []
    def corpo(nome, x0, x1, y0, y1, z0, Hg_, forma, colmo="x", salta=(), sp=SP, alto_verso=None):
        b = dict(nome=nome, x0=x0, x1=x1, y0=y0, y1=y1, z0=z0, Hg=Hg_, forma=forma, colmo=colmo, salta=set(salta), sp=sp,
                 ap={k: [] for k in "SENW"}, alto_verso=alto_verso, TA=TA); corpi.append(b); return b
    tonda = pianta == "tonda"
    if not tonda:
        if sporto > 0:
            basso = corpo("casa_terra", -L / 2, L / 2, -W / 2, W / 2, zb, Hp, None)
            casa = corpo("casa", -L / 2, L / 2, -W / 2 - sporto, W / 2, zb + Hp, Hg - Hp, forma_t)
        else:
            casa = basso = corpo("casa", -L / 2, L / 2, -W / 2, W / 2, zb, Hg, forma_t)
        if pianta in ("a_L", "a_corte"):
            wl = W * R.misura("ala_larga_su_largo"); ll = W * R.misura("ala_lunga_su_largo")
            corpo("ala_est", L / 2 - wl, L / 2, W / 2 - 0.05, W / 2 + ll, zb, min(Hg, Hg1 + (0.6 if npiani > 1 else 0)), "capanna", colmo="y", salta=("S",))
            if pianta == "a_corte":
                corpo("ala_ovest", -L / 2, -L / 2 + wl, W / 2 - 0.05, W / 2 + ll, zb, min(Hg, Hg1), "capanna", colmo="y", salta=("S",))
    # annessi chiusi: stalla o porcile contro il timpano ovest, più bassa, a una falda
    if "stalla_o_porcile" in annessi and not tonda:
        ls = R.misura("stalla_lunga")
        if verso == "gronda_sulla_strada":                         # contro il timpano ovest, di fianco al fronte
            corpo("stalla", -L / 2 - ls, -L / 2 + 0.03, -W / 2 + 0.25, W / 2 - 0.25, zb, max(1.6, Hg1 * 0.75), "una_falda", colmo="x",
                  salta=("E",), sp=min(SP, 0.5), alto_verso="+x")
        else:                                                      # il timpano ovest è il fronte: la stalla va dietro, a est
            corpo("stalla", L / 2 - 0.03, L / 2 + ls, -W / 2 + 0.25, W / 2 - 0.25, zb, max(1.6, Hg1 * 0.75), "una_falda", colmo="x",
                  salta=("W",), sp=min(SP, 0.5), alto_verso="-x")

    # ---- tetti, poi le altezze dei muri (pendenza vera dal registro del tetto)
    for i, b in enumerate(corpi):
        if b["forma"] is None: continue
        cx, cy = (b["x0"] + b["x1"]) / 2, (b["y0"] + b["y1"]) / 2; lx, ly = b["x1"] - b["x0"], b["y1"] - b["y0"]
        sc = dict(sc_tetto)
        if b["nome"] != "casa": sc["sul_tetto"] = ["niente"]
        if b["forma"] == "una_falda":
            # una falda: tetto.py la fa salire verso +y; qui deve salire verso «alto_verso»
            if b["alto_verso"] == "+x": j, A, f = tetto_corpo(b["nome"], "una_falda", ly, lx, b["Hg"], (cx, cy), ruota=-math.pi / 2, z0=b["z0"], sc=sc, seme=i)
            elif b["alto_verso"] == "-x": j, A, f = tetto_corpo(b["nome"], "una_falda", ly, lx, b["Hg"], (cx, cy), ruota=math.pi / 2, z0=b["z0"], sc=sc, seme=i)
            else: j, A, f = tetto_corpo(b["nome"], "una_falda", lx, ly, b["Hg"], (cx, cy), z0=b["z0"], sc=sc, seme=i)
        elif b["colmo"] == "y": j, A, f = tetto_corpo(b["nome"], b["forma"], ly, lx, b["Hg"], (cx, cy), ruota=math.pi / 2, z0=b["z0"], sc=sc, seme=i)
        else: j, A, f = tetto_corpo(b["nome"], b["forma"], lx, ly, b["Hg"], (cx, cy), z0=b["z0"], sc=sc, seme=i)
        b["TA"] = math.tan(A); b["forma"] = f
        if b["nome"] == "casa": R.registro["misure"]["pendenza_tetto"] = round(math.degrees(A), 1)

    def alto_muro(b, k, Lw):
        """Cielo del muro k del corpo b: timpano per capanna, troncato per mezzo padiglione, inclinato per una falda."""
        H0 = b["Hg"]; TA_ = b["TA"]; f = b["forma"]
        gable = ("E", "W") if b["colmo"] == "x" else ("S", "N")
        if f in ("capanna", "capanna_bassa_fino_a_terra", "mezzo_padiglione") and k in gable:
            tri = lambda u: H0 + (Lw / 2 - np.abs(np.asarray(u) - Lw / 2)) * TA_ - 0.03
            if f == "mezzo_padiglione":
                zt_ = TESTA.get(b["nome"]); cap = (zt_ - b["z0"] - 0.02) if zt_ is not None else H0 + 0.55 * Lw / 2 * TA_
                return lambda u: np.minimum(tri(u), cap)
            return tri
        if f == "una_falda":
            if b["alto_verso"] == "-x":
                if k == "S": return lambda u: H0 + (Lw - np.asarray(u)) * TA_ - 0.02
                if k == "N": return lambda u: H0 + np.asarray(u) * TA_ - 0.02
                if k == "W": return piatto(H0 + (b["x1"] - b["x0"]) * TA_ - 0.02)
            elif b["alto_verso"] == "+x":
                if k == "S": return lambda u: H0 + np.asarray(u) * TA_ - 0.02
                if k == "N": return lambda u: H0 + (Lw - np.asarray(u)) * TA_ - 0.02
                if k == "E": return piatto(H0 + (b["x1"] - b["x0"]) * TA_ - 0.02)
            else:
                if k == "E": return lambda u: H0 + np.asarray(u) * TA_ - 0.02
                if k == "W": return lambda u: H0 + (Lw - np.asarray(u)) * TA_ - 0.02
                if k == "N": return piatto(H0 + (b["y1"] - b["y0"]) * TA_ - 0.02)
        if b["forma"] is None: return piatto(H0 + 0.02)
        return piatto(H0)

    # ================================================================== aperture
    fronte = "S" if (verso == "gronda_sulla_strada" or tonda) else "W"
    def lung(b, k): return (b["x1"] - b["x0"]) if k in "SN" else (b["y1"] - b["y0"])
    evita = {k: [] for k in "SENW"}
    def porta_su(b, k, u, mod=None):
        a = vano_porta(u, mod); b["ap"][k].append(a); evita[k].append((u, a["w"] / 2)); return a
    if not tonda:
        bt = basso
        Lf = lung(bt, fronte)
        u_p = Lf * float(R.caso("u_porta").uniform(0.3, 0.45)) if fronte == "S" else Lf / 2
        if porte == "carraia_più_pedonale":
            porta_su(bt, fronte, Lf * 0.62 if fronte == "S" else Lf * 0.5, CARRAIA)
            porta_su(bt, fronte, Lf * 0.25 if fronte == "S" else Lf * 0.5 - CARRAIA["w"] / 2 - PORTA["w"] / 2 - 0.6 if Lf > CARRAIA["w"] + 2.4 else Lf * 0.2)
            if fronte == "W" and not (Lf > CARRAIA["w"] + 2.4): bt["ap"]["W"].pop(); porta_su(bt, "S", lung(bt, "S") * 0.3)
        else:
            porta_su(bt, fronte, u_p)
        dietro = {"S": "N", "W": "E"}[fronte]
        if porte in ("due_opposte", "tre_o_più"):
            porta_su(bt, dietro, lung(bt, dietro) - u_p if dietro == "N" else lung(bt, dietro) / 2)
        if porte == "tre_o_più":
            lato = "E" if fronte == "S" else "S"
            if not any(c_["nome"] == "stalla" for c_ in corpi) or lato != "W": porta_su(bt, lato, lung(bt, lato) * 0.5)
        # finestre: fronte, retro, timpani; una fila per piano (aperture_gemelle)
        n_f, n_r, n_t = nfin
        for k, n in ((fronte, n_f), (dietro, n_r), ({"S": "E", "W": "S"}[fronte], n_t), ({"S": "W", "W": "N"}[fronte], n_t if finestre != "una_o_due" else 0)):
            if n == 0: continue
            for piano_i in range(npiani):
                b_ = basso if (piano_i == 0 or sporto == 0) else casa
                zp = piano_i * Hp + (0 if b_ is basso else -Hp)
                dav = min(max(FIN["dav"], 0.75), (Hg if npiani == 1 else Hp) - FIN["h"] - 0.3)
                if dav < 0.5: continue
                Lw = lung(b_, k); us = posti(Lw, n if piano_i == 0 or finestre == "molte_e_ai_piani" or k in (fronte, dietro) else 0, evita[k] if piano_i == 0 else [], FIN["w"])
                if piano_i > 0 and k == fronte and sporto > 0: us = [u + 0.0 for u in us]
                for u in us: b_["ap"][k].append(vano_finestra(u + (sporto if (b_ is casa and sporto > 0 and k in ("E",)) else 0), zp + dav))
        # finestrella nel timpano per soppalco e piani alti (e per la lanterna del fieno)
        if piani in ("un_piano_e_soppalco", "due_piani", "tre_piani_o_più") and casa["forma"] in ("capanna", "mezzo_padiglione") and n_t > 0:
            for k in ("E", "W"):
                Lw = lung(casa, k); hz = casa["Hg"] + 0.25
                if Lw / 2 * casa["TA"] > FIN["h"] + 0.9 and not any(a.get("tipo") == "porta" and a["z"] > 0.5 for a in casa["ap"][k]):
                    casa["ap"][k].append(vano_finestra(Lw / 2, hz))
        if BOTTEGA:
            Lw = lung(basso, fronte); us = posti(Lw, 1, evita[fronte], BOTTEGA["w"], margine=0.6)
            if us: basso["ap"][fronte].append(vano_finestra(us[0], max(0.6, BOTTEGA["dav"]), BOTTEGA)); evita[fronte].append((us[0], BOTTEGA["w"] / 2))
            else: stato["bottega"] = "non costruita (manca posto sul fronte)"
        # porta alta per la scala esterna o il ballatoio
        porta_alta = None
        if ("scala_esterna" in annessi or "ballatoio_di_legno" in annessi) and npiani >= 2:
            bt2 = casa if sporto > 0 else basso; Lw = lung(bt2, fronte); ua = Lw - 1.2
            zpa = Hp + 0.05 - (bt2["z0"] - zb)        # quota del pavimento di sopra, misurata dal piede del corpo che porta la porta
            a = vano_porta(ua, z=zpa); bt2["ap"][fronte].append(a); porta_alta = (bt2, a)
            for a2 in list(bt2["ap"][fronte]):
                if a2 is not a and a2.get("finestra") and abs(a2["u"] - ua) < a["w"] / 2 + a2["w"] / 2 + 0.3 and abs(a2["z"] - zpa) < 1.5: bt2["ap"][fronte].remove(a2)
        elif "scala_esterna" in annessi and piani == "un_piano_e_soppalco":
            k = "E" if fronte == "S" else "N"; Lw = lung(casa, k)
            for a2 in list(casa["ap"][k]):
                if a2.get("finestra") and a2["z"] > casa["Hg"]: casa["ap"][k].remove(a2)
            a = vano_porta(Lw / 2, z=casa["Hg"] - 0.4); a["w"] = min(a["w"], 0.8); casa["ap"][k].append(a); porta_alta = (casa, a)
        # stalla: la sua porta sul fronte, una finestrella
        for b in corpi:
            if b["nome"] == "stalla":
                porta_su(b, "S", lung(b, "S") * 0.45)
            if b["nome"].startswith("ala"):
                k_ = "W" if b["nome"] == "ala_est" else "E"; Lw = lung(b, k_)
                porta_su(b, k_, Lw * 0.6)
                for u in posti(Lw, 1, evita[k_], FIN["w"]): b["ap"][k_].append(vano_finestra(u, max(0.8, FIN["dav"])))
    # ---- muri del seminterrato (sul pendio): pietra, porta sul fronte, terra che sale dietro
    if Hsem > 0 and not tonda:
        Ms = E.Muratura("pietrame", PI, SEME * 10 + 7, strati=["muschio_e_licheni"], cantonali=True, du=0.007, eta=ETA, umido=0.4)
        sem = dict(nome="seminterrato", x0=-L / 2, x1=L / 2, y0=-W / 2, y1=W / 2, z0=0.0, Hg=Hsem, forma=None, colmo="x", salta={"N"}, sp=max(SP, 0.6),
                   ap={k: [] for k in "SENW"}, alto_verso=None, TA=0, M=Ms)
        sem["ap"]["S"].append(vano_porta(L * 0.7)); corpi.insert(0, sem)

    # ================================================================== dettagli della faccia (buche pontaie, aperture murate)
    ferro = E.materiale("metallo-ferro_battuto")
    def decori_muro(b, k):
        if not any(d in dettagli for d in ("buche_pontaie", "aperture_murate")) or b.get("M") is not None: return None
        P = M.P
        def f(U, V, dep, col, salva):
            if "buche_pontaie" in dettagli:
                dep, col, _ = MF.parti_muro(U, V, U.max(), V.max(), dep, col, SEME + 31 + ord(k), ["buche_pontaie"], "pietra_non_a_corsi", P, E.FM, ferro)
            if "aperture_murate" in dettagli and k in ("N", "E") and b["nome"] == "casa":
                cx = U.max() * 0.55; m = (np.abs(U - cx) < 0.42) & (V > 0.95) & (V < 2.05) & (V < b["Hg"] - 0.25)
                ra = np.random.default_rng(SEME + 77)
                pid = np.floor((U - cx) / 0.22 + 0.5 * np.floor(V / 0.14)).astype(int) * 100 + np.floor(V / 0.14).astype(int)
                bd = np.minimum(((U - cx) / 0.22 + 0.5 * np.floor(V / 0.14)) % 1, 1 - ((U - cx) / 0.22 + 0.5 * np.floor(V / 0.14)) % 1) * 0.22
                bd = np.minimum(bd, np.minimum(V % 0.14, 0.14 - V % 0.14))
                taglio = dict(M.taglio, tinte=[[c * 0.92 for c in t] for t in M.taglio["tinte"]])
                dep, col = E._blocchi(U, V, m, pid, bd, taglio, SEME + 78, dep, col, sporgi=-0.012)
                salva = salva | m
            return dep, col, salva
        return f

    # ================================================================== pareti
    agganci = {"porte": [], "finestre": []}
    def pareti(b):
        Mb = b.get("M") or M
        if b["nome"] == "tonda": return
        pts = {"S": ((b["x0"], b["y0"]), (b["x1"], b["y0"])), "E": ((b["x1"], b["y0"]), (b["x1"], b["y1"])),
               "N": ((b["x1"], b["y1"]), (b["x0"], b["y1"])), "W": ((b["x0"], b["y1"]), (b["x0"], b["y0"]))}
        for i, k in enumerate("SENW"):
            if k in b["salta"]: continue
            A, B = pts[k]; Lw = lung(b, k)
            if accost == "a_schiera" and b["nome"] in ("casa", "casa_terra") and ((k in ("E", "W") and fronte == "S") or (k in ("S", "N") and fronte == "W")):
                b["ap"][k] = [a for a in b["ap"][k] if not a.get("finestra")]
            o_, ap = E.parete(f"{b['nome']}_{k}", A, B, b["z0"], alto_muro(b, k, Lw), Mb, b["ap"][k], b["sp"], SEME * 10 + 20 + 7 * len(corpi) + i + 31 * len(oggetti) % 97,
                              teste=(True, True), decori=decori_muro(b, k))
            aggiungi(o_)
            for a0, a1 in zip(b["ap"][k], ap): a0["mondo"] = a1.get("mondo")       # parete lavora su copie: il mondo torna agli originali
            for a in ap:
                if a.get("tipo") == "porta":
                    monta(a["mod"], a, a["z"]); agganci["porte"].append({"centro": a["mondo"]["centro"], "n": a["mondo"]["n"], "z": a["mondo"]["z0"] + a["z"]})
                    if not pietrosa or a["mod"]["testata"] == "dritta" and tp_porta == "architrave_dritto_di_legno":
                        mw = a["mondo"]; t = np.array(mw["t"]); n = np.array(mw["n"]); c = np.array(mw["centro"])
                        p0 = c - t * (a["w"] / 2 + 0.18) - n * 0.0 + np.array([0, 0])
                        aggiungi(trave(f"{b['nome']}_{k}_architrave{len(oggetti)}", (p0[0] - n[0] * 0.07, p0[1] - n[1] * 0.07, mw["z0"] + a["z"] + a["h"] + 0.09),
                                       (t[0], t[1], 0), a["w"] + 0.36, 0.16, 0.18, LG, SEME + len(oggetti)))
                elif a.get("tipo") == "finestra":
                    monta(a["mod"], a, a["z"] - a["mod"]["dav"]); agganci["finestre"].append({"centro": a["mondo"]["centro"], "z": a["mondo"]["z0"] + a["z"]})
                    if not pietrosa:
                        mw = a["mondo"]; t = np.array(mw["t"]); n = np.array(mw["n"]); c = np.array(mw["centro"]); p0 = c - t * (a["w"] / 2 + 0.12)
                        aggiungi(trave(f"{b['nome']}_{k}_architrave{len(oggetti)}", (p0[0] - n[0] * 0.05, p0[1] - n[1] * 0.05, mw["z0"] + a["z"] + a["h"] + 0.07),
                                       (t[0], t[1], 0), a["w"] + 0.24, 0.12, 0.13, LG, SEME + len(oggetti)))
    if tonda:
        Ra = W * 1.1 / 2; th0 = -math.pi / 2 - math.pi
        j, A, f = tetto_corpo("casa", "cono", 2 * Ra, 2 * Ra, Hg, (0, 0), z0=zb)
        R.registro["misure"]["pendenza_tetto"] = round(math.degrees(A), 1)
        ap_t = [vano_porta(Ra * math.pi)]
        n_f = nfin[0]
        for kf in range(min(n_f, 3)):
            ang = math.pi + (kf + 1) * (2 * math.pi / (min(n_f, 3) + 1)) * 0.8 - 0.8 * math.pi
            ap_t.append(vano_finestra(Ra * ((ang - th0) % (2 * math.pi)), min(max(FIN["dav"], 0.7), Hg - FIN["h"] - 0.25)))
        o_, ap = E.parete("tonda", None, None, zb, piatto(Hg), M, ap_t, SP, SEME * 10 + 21, arco=((0, 0), Ra, th0, th0 + 2 * math.pi - 1e-3))
        aggiungi(o_)
        for a in ap: monta(a["mod"], a, a["z"] if a.get("tipo") == "porta" else a["z"] - a["mod"]["dav"])
        xs_, ys_ = (-Ra, Ra), (-Ra, Ra)
    else:
        for b in corpi: pareti(b)
        xs_ = (min(b["x0"] for b in corpi), max(b["x1"] for b in corpi)); ys_ = (min(b["y0"] for b in corpi), max(b["y1"] for b in corpi))

    # ---- sporto del piano alto: trave di bordo e teste dei travetti sotto il piano che sporge
    if sporto > 0:
        aggiungi(trave("sporto_trave", (-L / 2 - 0.1, -W / 2 - sporto + 0.1, zb + Hp - 0.11), (1, 0, 0), L + 0.2, 0.2, 0.22, LG, SEME + 401))
        for kx in range(int(L / 0.55) + 1):
            x = -L / 2 + 0.15 + kx * (L - 0.3) / max(1, int(L / 0.55))
            aggiungi(trave(f"travetto{kx}", (x, -W / 2 + 0.05, zb + Hp - 0.2), (0, -1, 0), sporto + 0.05, 0.12, 0.14, LG, SEME + 410 + kx))
        U_, V_ = np.meshgrid(np.arange(0, L + 0.003, 0.006), np.arange(0, sporto + 0.003, 0.006), indexing="ij")
        col_, dep_ = __import__("porta").legno(U_, V_, LG, SEME + 420, verticale=False)
        aggiungi(E.piano("sporto_tavolato", (-L / 2, -W / 2, zb + Hp - 0.27), (1, 0, 0), (0, -1, 0), U_, V_, dep_, col_ * 0.7, 0.5))

    # ================================================================== travi sporgenti, sedile, anello (dettagli)
    porta0 = agganci["porte"][0] if agganci["porte"] else None
    if "travi_sporgenti" in dettagli and not tonda:
        k_ = fronte; b_ = basso
        for z_ in ([Hp * i for i in range(1, npiani)] or [b_["Hg"] - 0.25]):
            Lw = lung(b_, k_)
            for i_ in range(int(Lw / 0.9)):
                u = 0.45 + i_ * 0.9
                if any(abs(u - e) < h_ + 0.25 for e, h_ in evita[k_]): continue
                if k_ == "S": P0 = (b_["x0"] + u, b_["y0"] + 0.1, b_["z0"] + z_); d = (0, -1, 0)
                else: P0 = (b_["x0"] + 0.1, b_["y1"] - u, b_["z0"] + z_); d = (-1, 0, 0)
                aggiungi(trave(f"testa_trave{i_}_{z_:.1f}", P0, d, 0.32, 0.16, 0.18, LG, SEME + 500 + i_))
    if "sedile_in_pietra_accanto_alla_porta" in dettagli and porta0:
        c = np.array(porta0["centro"]); n = np.array(porta0["n"]); t = np.array([-n[1], n[0]])
        p = c + n * 0.25 + t * (PORTA["w"] / 2 + 0.75)
        aggiungi(E.blocco_pietra("sedile", (p[0], p[1], porta0["z"] - zb + zb + 0.22), 1.1, 0.42, 0.44, M.taglio, SEME + 600, ruota_z=math.atan2(t[1], t[0])))
    if "anello_per_legare_le_bestie" in dettagli and porta0:
        c = np.array(porta0["centro"]); n = np.array(porta0["n"]); t = np.array([-n[1], n[0]])
        p = c - t * (PORTA["w"] / 2 + 0.55) + n * 0.04
        bpy.ops.mesh.primitive_torus_add(major_radius=0.06, minor_radius=0.011, location=(p[0], p[1], porta0["z"] + 1.15),
                                         rotation=(math.pi / 2, 0, math.atan2(t[1], t[0])))
        o = bpy.context.active_object; o.name = "anello"; mt = bpy.data.materials.new("ferro_anello"); mt.use_nodes = True
        pb = mt.node_tree.nodes["Principled BSDF"]; pb.inputs["Base Color"].default_value = (*lin(ferro["colori"]["base"]), 1); pb.inputs["Metallic"].default_value = 0.8
        pb.inputs["Roughness"].default_value = 0.6; o.data.materials.append(mt); aggiungi(o)

    # ================================================================== annessi aperti: tettoia, loggia, ballatoio, scala
    def pend_min_manto():
        RT = json.load(open(os.path.join(CARTELLA_REGOLE, "tetto.json"), encoding="utf-8"))
        if copertura in RT.get("copertura_scheda", {}):
            d = json.load(open(os.path.join(RICERCA_DIR, RT["cartella_coperture"], RT["copertura_scheda"][copertura] + ".json"), encoding="utf-8"))
            return float(d.get("vincoli", {}).get("pendenza_minima", 15))
        return float(RT.get("coperture_senza_scheda", {}).get(copertura, {}).get("pendenza_minima", 15))
    def pali_e_falda(nome, x0, x1, y0, y1, h_basso, alto_verso, seme, pendenza=None):
        """Tettoia su pali: pali squadrati sul lato libero, trave di gronda, tetto a una falda che sale verso il muro."""
        lx, ly = x1 - x0, y1 - y0; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        if alto_verso in ("+y", "-y"):
            j, A, f = tetto_corpo(nome, "una_falda", lx, ly, h_basso, (cx, cy), ruota=0.0 if alto_verso == "+y" else math.pi, z0=zb,
                                  sc={"sul_tetto": ["niente"], "superficie": sup_t, **({"pendenza": pendenza} if pendenza else {})}, seme=seme)
            yp = y0 + 0.15 if alto_verso == "+y" else y1 - 0.15; n = max(2, int(lx / 2.4) + 1)
            for i_ in range(n):
                x = x0 + 0.15 + i_ * (lx - 0.3) / (n - 1)
                aggiungi(trave(f"{nome}_palo{i_}", (x, yp, zb), (0, 0, 1), h_basso, 0.16, 0.16, LG, SEME + seme * 20 + i_, su=(0, 1, 0)))
            aggiungi(trave(f"{nome}_gronda", (x0, yp, zb + h_basso - 0.08), (1, 0, 0), lx, 0.16, 0.18, LG, SEME + seme * 20 + 15))
        else:
            j, A, f = tetto_corpo(nome, "una_falda", ly, lx, h_basso, (cx, cy), ruota=-math.pi / 2 if alto_verso == "+x" else math.pi / 2, z0=zb,
                                  sc={"sul_tetto": ["niente"], "superficie": sup_t, **({"pendenza": pendenza} if pendenza else {})}, seme=seme)
            xp = x0 + 0.15 if alto_verso == "+x" else x1 - 0.15; n = max(2, int(ly / 2.4) + 1)
            for i_ in range(n):
                y = y0 + 0.15 + i_ * (ly - 0.3) / (n - 1)
                aggiungi(trave(f"{nome}_palo{i_}", (xp, y, zb), (0, 0, 1), h_basso, 0.16, 0.16, LG, SEME + seme * 20 + i_, su=(1, 0, 0)))
            aggiungi(trave(f"{nome}_gronda", (xp, y0, zb + h_basso - 0.08), (0, 1, 0), ly, 0.16, 0.18, LG, SEME + seme * 20 + 15))
    st_ann = {}
    if not tonda:
        hb = max(1.9, min(Hg1, Hg) - 0.15)
        if "tettoia_laterale" in annessi:
            # tettoia addossata al timpano est: la falda sale verso il muro e si ferma sotto la falda grande;
            # più la copertura è ripida, più la tettoia si stringe verso il centro del timpano (dove il muro è più alto)
            D = R.misura("tettoia_profonda"); PT = max(pend_min_manto(), 24.0); tp = math.tan(math.radians(PT))
            bc = casa; TAc = bc.get("TA", 1.0); H0c = bc["Hg"] + bc["z0"] - zb
            alto_req = 1.85 + D * tp
            if alto_req <= H0c - 0.12: hw = W / 2 - 0.2; alto = H0c - 0.12
            else:
                hw = max(W / 4, min(W / 2 - 0.2, W / 2 - (alto_req - H0c + 0.15) / max(TAc, 0.2)))
                alto = min(alto_req, H0c + (W / 2 - hw) * TAc - 0.15)
            D = min(D, max(1.2, (alto - 1.85) / tp))
            pali_e_falda("tettoia", L / 2 - 0.05, L / 2 + D, -hw, hw, alto - D * tp, "-x", 40, pendenza=PT); st_ann["tettoia_laterale"] = "costruito"
        if "loggia_o_portico" in annessi:
            D = 1.8; k_ = fronte
            if k_ == "S": pali_e_falda("loggia", -L / 2 + 0.3, L / 2 - 0.3, -W / 2 - D, -W / 2 + 0.05, hb, "+y", 41)
            else: pali_e_falda("loggia", -L / 2 - D, -L / 2 + 0.05, -W / 2 + 0.3, W / 2 - 0.3, hb, "+x", 41)
            st_ann["loggia_o_portico"] = "costruito"
        if "ballatoio_di_legno" in annessi and porta_alta:
            b2, a = porta_alta; zt = b2["z0"] + a["z"] - 0.05; D = 1.1
            if fronte == "S":
                x0b, x1b = -L / 2 + 0.4, L / 2 - 0.3; y0b = b2["y0"] - D
                U_, V_ = np.meshgrid(np.arange(0, x1b - x0b + 0.003, 0.006), np.arange(0, D + 0.003, 0.006), indexing="ij")
                tv = E.tavolato(V_.T, U_.T, SEME + 700, LG, larghe=(0.16, 0.24), coprifili=False)
                aggiungi(E.piano("ballatoio_assi", (x0b, y0b, zt), (1, 0, 0), (0, 1, 0), U_, V_, tv[0].T, tv[1].transpose(1, 0, 2), 0.5))
                n = max(2, int((x1b - x0b) / 2.2) + 1)
                for i_ in range(n):
                    x = x0b + 0.1 + i_ * (x1b - x0b - 0.2) / (n - 1)
                    aggiungi(trave(f"ballatoio_palo{i_}", (x, y0b + 0.08, 0.0), (0, 0, 1), zt + 1.0, 0.14, 0.14, LG, SEME + 710 + i_, su=(0, 1, 0)))
                aggiungi(trave("ballatoio_corrimano", (x0b, y0b + 0.08, zt + 0.95), (1, 0, 0), x1b - x0b, 0.1, 0.08, LG, SEME + 730))
                for i_ in range(int((x1b - x0b) / 0.14)):
                    aggiungi(trave(f"ballatoio_stecca{i_}", (x0b + 0.07 + i_ * 0.14, y0b + 0.08, zt + 0.05), (0, 0, 1), 0.88, 0.04, 0.03, LG, SEME + 740 + i_, su=(0, 1, 0)))
                aggiungi(trave("ballatoio_trave", (x0b, y0b + 0.08, zt - 0.1), (1, 0, 0), x1b - x0b, 0.16, 0.18, LG, SEME + 731))
                st_ann["ballatoio_di_legno"] = "costruito"
            else: st_ann["ballatoio_di_legno"] = "non costruito (ballatoio solo sul fronte di gronda)"
        if "scala_esterna" in annessi and porta_alta:
            b2, a = porta_alta; zt = b2["z0"] + a["z"]
            cart = os.path.join(PARTI, "scala")
            js = E.lancia("scala.py", SEME * 10 + 9, cart, {"tipo": "scala_esterna_di_pietra" if pietrosa else "scala_a_gradini_di_legno_ripida",
                                                             "dove": "fuori_lungo_la_facciata", "andamento": "dritta", "lusso": LUS})
            ob = E.importa(os.path.join(cart, "scala.blend"), ("",), ("suolo", "terreno"), prefisso="scala_")
            # nel modello della scala il muro e la porta d'arrivo stanno a y > 0: qui c'è già il muro vero della casa
            via = [o for o in ob if o.type == "MESH" and E.ingombro([o])[1][1] > 0.03]
            for o in via: bpy.data.objects.remove(o)
            ob = [o for o in ob if o not in via]
            arr = [o for o in ob if "arrivo" in o.name]; la, ha = E.ingombro(arr) if arr else (np.array([1.7, 0, 2.8]), np.array([3.1, 0, 2.8]))
            x_porta = float(la[0] + ha[0]) / 2; sz = zt / max(float(ha[2]), 0.5)
            mw = a["mondo"]; t = np.array(mw["t"]); c = np.array(mw["centro"])
            Mx = (mathutils.Matrix.Translation((c[0], c[1], 0)) @ mathutils.Matrix.Rotation(math.atan2(t[1], t[0]), 4, "Z") @
                  mathutils.Matrix.Diagonal((1, 1, sz, 1)) @ mathutils.Matrix.Translation((-x_porta, 0, 0)))
            for o in ob: o.matrix_world = Mx @ o.matrix_world
            aggiungi(ob); st_ann["scala_esterna"] = "costruito (scala.py, alzata scalata alla porta alta)"
        if "stalla_o_porcile" in annessi: st_ann["stalla_o_porcile"] = "costruito"
        if "bottega_sulla_strada_con_banco" in annessi: st_ann["bottega_sulla_strada_con_banco"] = stato.get("bottega", "costruito (banco e ribalta da finestra.py)")

    # ================================================================== addosso (legna, panni, insegna) e attorno
    st_add = {}
    def pezzo(script, schede, nome, pos, rot, tieni=("",), scarta=("suolo", "terreno", "pavimento", "muro", "parete", "interno", "sfondo")):
        cart = os.path.join(PARTI, nome)
        try:
            jj = E.lancia(script, SEME * 10 + 50 + len(nome), cart, schede)
        except Exception as e:
            avvisi.append(f"{nome}: {str(e)[-160:]}"); return None
        blend = [f for f in os.listdir(cart) if f.endswith(".blend")]
        ob = E.importa(os.path.join(cart, blend[0]), tieni, scarta, prefisso=nome + "_")
        if not ob: return None
        lo, hi = E.ingombro(ob); cx, cy = (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2
        Mx = mathutils.Matrix.Translation((pos[0], pos[1], pos[2] if len(pos) > 2 else 0)) @ mathutils.Matrix.Rotation(rot, 4, "Z") @ mathutils.Matrix.Translation((-cx, -cy, -lo[2]))
        for o in ob: o.matrix_world = Mx @ o.matrix_world
        aggiungi(ob); return jj, (hi - lo)
    # punti liberi lungo i muri: retro (N) e timpano est, fuori dalle aperture
    def lungo_muro(k, w, dist=0.0):
        b = basso if not tonda else None
        if tonda: return (0.0, W * 0.55 + 0.6), 0.0
        Lw = lung(b, k); us = posti(Lw, 1, [(a["u"], a["w"] / 2) for a in b["ap"][k]], w, margine=w / 2 + 0.4) or [Lw / 2]; u = us[0]
        if k == "N": return (b["x1"] - u, b["y1"] + dist), math.pi
        if k == "E": return (b["x1"] + dist, b["y0"] + u), math.pi / 2
        if k == "S": return (b["x0"] + u, b["y0"] - dist), 0.0
        return (b["x0"] - dist, b["y1"] - u), -math.pi / 2
    if "legna_accatastata_al_muro" in addosso:
        k = "E" if "tettoia_laterale" not in annessi and fronte == "S" else "N"
        pos, rot = lungo_muro(k, 2.4, 0.45)
        r_ = pezzo("legna.py", {"forma": "catasta_contro_il_muro", "posizione": "muro_della_casa", "lusso": LUS}, "legna", (pos[0], pos[1], zb), rot)
        st_add["legna_accatastata_al_muro"] = "costruito (legna.py)" if r_ else "non costruito"
    if "attrezzi_appesi" in addosso:
        # rastrelliera degli attrezzi contro il muro (scaffale.py, set approvato), sul lato libero dalla legna
        k = "N" if ("legna_accatastata_al_muro" not in addosso or ("tettoia_laterale" not in annessi and fronte == "S")) else "E"
        if fronte == "W" and k == "E": k = "N"
        pos, rot = lungo_muro(k, 1.8, 0.2)
        r_ = pezzo("scaffale.py", {"tipo": "rastrelliera_per_attrezzi", "ripiani": "due_tre", "appoggio": "al_muro", "fianchi": "nessuno",
                                   "contenuto": "attrezzi", "posizione": "stalla", "decoro": "nessuno", "lusso": min(LUS, 0.25)}, "attrezzi", (pos[0], pos[1], zb), rot)
        st_add["attrezzi_appesi"] = "costruito (scaffale.py, rastrelliera con gli attrezzi)" if r_ else "non costruito"
    if "panni_stesi" in addosso:
        pos, rot = lungo_muro("N" if fronte == "S" else "E", 3.0, 0.6)
        cz, sz_ = math.cos(rot), math.sin(rot); t = np.array([cz, sz_]); p0 = np.array(pos) - t * 1.4; p1 = np.array(pos) + t * 1.4
        zc = zb + 1.95; rr = np.random.default_rng(SEME + 800)
        for q, pp in enumerate((p0, p1)):
            aggiungi(trave(f"palo_panni{q}", (pp[0], pp[1], zb), (0, 0, 1), 2.05, 0.08, 0.08, LG, SEME + 801 + q, su=(t[0], t[1], 0)))
        pts = [np.array([*(p0 + (p1 - p0) * s), zc - 0.12 * math.sin(math.pi * s)]) for s in np.linspace(0, 1, 24)]
        cu = bpy.data.curves.new("corda", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 0.006; sp_ = cu.splines.new("POLY"); sp_.points.add(len(pts) - 1)
        for i_, p in enumerate(pts): sp_.points[i_].co = (*p, 1)
        oc = bpy.data.objects.new("corda", cu); bpy.context.scene.collection.objects.link(oc); aggiungi(oc)
        colori = [(0.78, 0.74, 0.64), (0.55, 0.5, 0.42), (0.6, 0.32, 0.22), (0.42, 0.46, 0.55), (0.82, 0.8, 0.72)]
        s = 0.1
        while s < 0.9:
            wq = rr.uniform(0.35, 0.7); hq = rr.uniform(0.45, 0.85); s1 = min(0.95, s + wq / 2.8)
            pa = p0 + (p1 - p0) * s; pb_ = p0 + (p1 - p0) * s1
            U_, V_ = np.meshgrid(np.linspace(0, 1, 30), np.linspace(0, 1, 40), indexing="ij")
            me = bpy.data.meshes.new("panno"); vv = []
            for i_ in range(30):
                for k_ in range(40):
                    u_, v_ = U_[i_, k_], V_[i_, k_]; xy = pa + (pb_ - pa) * u_
                    z_ = zc - 0.12 * math.sin(math.pi * (s + (s1 - s) * u_)) - v_ * hq
                    off = 0.03 * math.sin(u_ * 9 + v_ * 3 + s * 20) * v_ + 0.015 * math.sin(v_ * 14)
                    vv.append((xy[0] - t[1] * off, xy[1] + t[0] * off, z_))
            ff = [(i_ * 40 + k_, (i_ + 1) * 40 + k_, (i_ + 1) * 40 + k_ + 1, i_ * 40 + k_ + 1) for i_ in range(29) for k_ in range(39)]
            me.from_pydata(vv, [], ff); me.shade_smooth()
            mt = bpy.data.materials.new("panno"); mt.use_nodes = True; pb2 = mt.node_tree.nodes["Principled BSDF"]
            cc = colori[int(rr.integers(len(colori)))]; pb2.inputs["Base Color"].default_value = (*lin(np.array(cc)), 1); pb2.inputs["Roughness"].default_value = 0.95
            me.materials.append(mt); op = bpy.data.objects.new("panno", me); bpy.context.scene.collection.objects.link(op); aggiungi(op)
            s = s1 + rr.uniform(0.03, 0.08)
        st_add["panni_stesi"] = "costruito"
    if "insegna_della_bottega" in addosso and porta0:
        c = np.array(porta0["centro"]); n = np.array(porta0["n"]); t = np.array([-n[1], n[0]])
        p = c + t * (PORTA["w"] / 2 + 0.4)
        aggiungi(trave("insegna_braccio", (p[0], p[1], porta0["z"] + 2.35), (n[0], n[1], 0), 0.9, 0.05, 0.05, LG, SEME + 820))
        U_, V_ = np.meshgrid(np.arange(0, 0.62, 0.004), np.arange(0, 0.46, 0.004), indexing="ij")
        col_, dep_ = __import__("porta").legno(U_, V_, LG, SEME + 821, verticale=False)
        seg = (np.hypot(U_ - 0.31, V_ - 0.23) < 0.12) & (np.hypot(U_ - 0.31, V_ - 0.23) > 0.09)
        col_ = np.where(seg[..., None], lin(np.array([0.5, 0.15, 0.1])) * np.ones_like(col_), col_)
        pc = p + n * 0.25
        for sgn, dd in ((1, 0.0), (-1, 0.02)):
            O = (pc[0] - n[0] * 0.31 * sgn + t[0] * dd, pc[1] - n[1] * 0.31 * sgn + t[1] * dd, porta0["z"] + 1.8)
            aggiungi(E.piano(f"insegna{sgn}", O, (n[0] * sgn, n[1] * sgn, 0), (0, 0, 1), U_, V_, dep_, col_, 1.0))
        st_add["insegna_della_bottega"] = "costruito"
    if "trecce_di_aglio_cipolle_pannocchie" in addosso and porta0:
        # trecce appese a un chiodo accanto alla porta: bulbi (aglio, cipolle) intrecciati sul gambo, uno sotto l'altro
        c = np.array(porta0["centro"]); n = np.array(porta0["n"]); t = np.array([-n[1], n[0]]); rr = np.random.default_rng(SEME + 830)
        for q in range(int(rr.integers(2, 4))):
            p = c + t * (PORTA["w"] / 2 + 0.35 + 0.22 * q) + n * 0.07; ztop = porta0["z"] + 1.95 - 0.05 * q
            tipo_b = ["aglio", "cipolla", "pannocchia"][int(rr.integers(3))]
            colb = {"aglio": (0.86, 0.82, 0.72), "cipolla": (0.62, 0.38, 0.18), "pannocchia": (0.85, 0.62, 0.15)}[tipo_b]
            nb = int(rr.integers(9, 15))
            for k_ in range(nb):
                z_ = ztop - 0.06 - k_ * (0.055 if tipo_b != "pannocchia" else 0.09); a_ = k_ * 2.4
                off = (0.035 if tipo_b != "pannocchia" else 0.05) * np.array([math.cos(a_), math.sin(a_)])
                pos = (p[0] + t[0] * off[0] + n[0] * (off[1] + 0.04), p[1] + t[1] * off[0] + n[1] * (off[1] + 0.04), z_)
                if tipo_b == "pannocchia":
                    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.03, location=pos); o = bpy.context.active_object; o.scale = (1, 1, 2.6)
                else:
                    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.028 if tipo_b == "aglio" else 0.034, location=pos); o = bpy.context.active_object
                    o.scale = (1, 1, 0.85)
                for v in o.data.vertices: v.co *= 1 + 0.08 * rr.normal()
                o.rotation_euler = (rr.normal() * 0.4, rr.normal() * 0.4, rr.uniform(0, 6.3)); o.name = f"treccia{q}_{k_}"
                mt = bpy.data.materials.new("bulbo"); mt.use_nodes = True; pb2 = mt.node_tree.nodes["Principled BSDF"]
                pb2.inputs["Base Color"].default_value = (*lin(np.array(colb) * rr.uniform(0.85, 1.05)), 1); pb2.inputs["Roughness"].default_value = 0.7
                o.data.materials.append(mt); o.data.shade_smooth(); aggiungi(o)
            pts = [(p[0] + n[0] * 0.04, p[1] + n[1] * 0.04, ztop + 0.03), (p[0] + n[0] * 0.04, p[1] + n[1] * 0.04, ztop - 0.06 - nb * 0.055)]
            cu = bpy.data.curves.new("gambo", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 0.008; sp_ = cu.splines.new("POLY"); sp_.points.add(1)
            for i_, pp in enumerate(pts): sp_.points[i_].co = (*pp, 1)
            og = bpy.data.objects.new(f"treccia{q}_gambo", cu); bpy.context.scene.collection.objects.link(og)
            mg = bpy.data.materials.new("paglia_gambo"); mg.use_nodes = True; mg.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*lin(np.array([0.6, 0.5, 0.3])), 1)
            cu.materials.append(mg); aggiungi(og)
        st_add["trecce_di_aglio_cipolle_pannocchie"] = "costruito"
    for a_ in addosso:
        if a_ in ("edera_o_rampicante",): st_add[a_] = "costruito (strato del muro)"
        elif a_ == "croce_o_segno_sopra_la_porta": st_add[a_] = "costruito (porta.py)"
        elif a_ == "nido_sul_comignolo": st_add[a_] = "chiesto al tetto"
        elif a_ not in st_add: st_add[a_] = "non costruibile (aspetta il pezzo dal suo thread)"

    st_vic = {}
    lotto = R.misura("lotto_davanti")
    for v_ in vicino:
        if v_ == "albero_accanto":
            r_ = pezzo("albero.py", {"portamento": "isolato", "stagione": "inverno_spoglio" if meteo == "neve_sul_tetto" else "estate_piena_chioma"}, "albero",
                       (xs_[1] + 4.5, ys_[1] + 2.5), 0.0)
            st_vic[v_] = "costruito (albero.py)" if r_ else "non costruito"
        elif v_ == "pozzo":
            r_ = pezzo("pozzo.py", {"tipo": "pozzo_a_vera", "attorno": "erba"}, "pozzo", (xs_[0] - 2.5, ys_[0] - 2.2), 0.3)
            st_vic[v_] = "costruito (pozzo.py)" if r_ else "non costruito"
        elif v_ == "recinto_bestie" and os.environ.get("RECINTI_PRONTI"):
            r_ = pezzo("recinzione.py", {"tipo": "staccionata_a_pali_e_traverse", "cosa_chiude": "recinto_bestie", "andamento": "dritto"}, "recinto_bestie",
                       (xs_[1] + 3.0, (ys_[0] + ys_[1]) / 2), math.pi / 2)
            st_vic[v_] = "costruito in parte (un tratto di recinto da recinzione.py)" if r_ else "non costruito"
        elif v_ == "aia_o_cortile":
            st_vic[v_] = "costruito (terra battuta davanti)"
        else:
            st_vic[v_] = "non costruibile (aspetta il pezzo dal suo thread)"
    st_rec = "non si applica"
    if recinto != "nessuno" and not os.environ.get("RECINTI_PRONTI"):
        st_rec = "non costruito (il recinto nuovo lo sta rifacendo il thread delle recinzioni)"
    elif recinto != "nessuno":
        tipo_r = REG["recinto_per_scheda"][recinto]
        r_ = pezzo("recinzione.py", {"tipo": tipo_r, "cosa_chiude": "cortile_della_casa", "andamento": "dritto", "aperture": "cancello_di_pali"}, "recinto",
                   ((xs_[0] + xs_[1]) / 2 + 0.5, ys_[0] - lotto + 0.4), 0.0)
        st_rec = "costruito in parte (tratto sul fronte da recinzione.py)" if r_ else "non costruito"

    # ================================================================== a schiera, addossata: i vicini e il muro dietro
    if accost == "a_schiera" and not tonda and fronte == "W":
        for s_ in (-1, 1):
            Wv = W * float(R.caso(f"wv{s_}").uniform(0.85, 1.1)); Hv = Hg * float(R.caso(f"hv{s_}").uniform(0.85, 1.1))
            yc = (ys_[1] + Wv / 2 + 0.02) if s_ > 0 else (ys_[0] - Wv / 2 - 0.02)
            Mv = E.Muratura(tipo_m, PI, SEME * 10 + 90 + s_, finitura=scegli(f"fin_vicino{s_}", ["a_vista", "scialbo_di_calce", "intonaco"]) if pietrosa else "a_vista",
                            cantonali=False, legno_mat=LG, du=0.008, eta=ETA, umido=UM)
            jv, Av, _ = tetto_corpo(f"vicino{s_}", "capanna", L * 0.9, Wv, Hv, (-L / 2 + L * 0.45, yc), z0=zb, sc={"sul_tetto": ["niente"], "superficie": sup_t}, seme=60 + s_)
            TAv = math.tan(Av)
            o_, apv = E.parete(f"vicino{s_}_fronte", (-L / 2, yc + Wv / 2), (-L / 2, yc - Wv / 2), zb,
                             (lambda u, Hv=Hv, Wv=Wv, TAv=TAv: Hv + (Wv / 2 - np.abs(np.asarray(u) - Wv / 2)) * TAv - 0.03), Mv,
                             [vano_finestra(Wv / 2, Hp + 0.9)] if npiani > 1 else [], SP, SEME * 10 + 95 + s_, teste=(True, True))
            aggiungi(o_)
            for a in apv: monta(a["mod"], a, a["z"] - a["mod"]["dav"])
        ys_ = (ys_[0] - W * 1.1, ys_[1] + W * 1.1)
    elif accost == "a_schiera" and not tonda:
        for s_, x_ in ((-1, xs_[0]), (1, xs_[1])):
            Lv = 2.6; Mv = E.Muratura(tipo_m, PI, SEME * 10 + 90 + s_, finitura=scegli(f"fin_vicino{s_}", ["a_vista", "scialbo_di_calce", "intonaco"]) if pietrosa else "a_vista",
                                      cantonali=False, legno_mat=LG, du=0.008, eta=ETA, umido=UM)
            xa, xb = (x_ - Lv, x_) if s_ < 0 else (x_, x_ + Lv)
            Hv = Hg * float(R.caso(f"hv{s_}").uniform(0.9, 1.15))
            o_, _ = E.parete(f"vicino{s_}_S", (xa, -W / 2 + 0.05 * s_), (xb, -W / 2 + 0.05 * s_), zb, piatto(Hv), Mv, [], SP, SEME * 10 + 95 + s_, teste=(s_ > 0, s_ < 0))
            aggiungi(o_)
            tetto_corpo(f"vicino{s_}", "capanna", Lv, W, Hv, ((xa + xb) / 2, 0.05 * s_), z0=zb, sc={"sul_tetto": ["niente"], "superficie": sup_t}, seme=60 + s_)
        xs_ = (xs_[0] - 2.6, xs_[1] + 2.6)
    if accost == "addossata_a_un_muro" and not tonda:
        Mc = E.Muratura("pietrame", PI, SEME * 10 + 97, strati=["muschio_e_licheni"], cantonali=False, du=0.008, eta=ETA, umido=0.3)
        yb = ys_[1] + 0.02; hm = Hg + 1.2
        o_, _ = E.parete("muro_dietro", (xs_[0] - 3.0, yb), (xs_[1] + 3.0, yb), 0.0, piatto(hm), Mc, [], 0.7, SEME * 10 + 98, interno=False, testa=True, teste=(True, True))
        aggiungi(o_)

    # ================================================================== suolo (e pendio)
    x0s, x1s, y0s, y1s = xs_[0] - 3.5, xs_[1] + 3.5, ys_[0] - lotto - 0.5, ys_[1] + 3.0
    buchi = [(b["x0"] + 0.05, b["x1"] - 0.05, b["y0"] + 0.05, b["y1"] - 0.05) for b in corpi if b["z0"] < 0.1] if not tonda else []
    sl = E.suolo("suolo", x0s, x1s, y0s, y1s, "erba" if "aia_o_cortile" not in vicino else "terra", SEME * 10 + 99, buchi=buchi)
    if Hsem > 0 and sl is not None:
        for v in sl.data.vertices:
            p = sl.matrix_world @ v.co; v.co.z += Hsem * float(smooth(-W / 2 - 0.2, W / 2 + 0.6, p.y))
    aggiungi(sl)
    if not tonda:                                                     # pavimento di terra battuta dentro (si vede dalle porte aperte)
        U_, V_ = np.meshgrid(np.arange(0, L + 0.01, 0.02), np.arange(0, W + 0.01, 0.02), indexing="ij")
        colp = lin(np.array([0.33, 0.27, 0.2])) * (0.85 + 0.15 * vrum(U_.shape, 20, SEME + 990))[..., None]
        aggiungi(E.piano("pavimento", (-L / 2, -W / 2, zb + 0.005), (1, 0, 0), (0, 1, 0), U_, V_, 0.004 * vrum(U_.shape, 10, SEME + 991), colp, 0.3))

    # ================================================================== timpano sulla strada: gira tutto di 90°
    if fronte == "W":
        Rz = mathutils.Matrix.Rotation(math.pi / 2, 4, "Z")
        for o in bpy.context.scene.objects:
            if o.parent is None: o.matrix_world = Rz @ o.matrix_world

    # ================================================================== registro, salvataggio
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "casa.blend"))
    mesh = [o for o in bpy.context.scene.objects if o.type == "MESH" and not o.name.startswith(("suolo",))]
    lo_, hi_ = E.ingombro(mesh)
    G = REG["variabili"]["gruppi_casa"]
    def voce(nome, valore, st=None):
        if st is None: st = "non si applica" if valore in (None, []) else "costruito"
        return {"variabile": G[nome], "valore": valore, "stato": st, "valori_non_costruibili": []}
    def st_lista(d, lst): return "; ".join(f"{k}: {d.get(k, 'costruito')}" for k in lst) if lst else None
    st_pianta = "costruito (come rettangolo: il lotto a trapezio non c'è ancora)" if pianta == "a_trapezio_su_lotto" else None
    st_fuoco = {"focolare_centrale_foro_nel_tetto": "costruito (foro del fumo nel tetto)", "un_camino": "costruito (comignolo del tetto)",
                "due_camini_o_più": "costruito in parte (un comignolo)", "forno_addossato": "non costruito (il forno lo fa il thread dei mestieri)"}[fuoco]
    if comignolo_alto: st_fuoco += "; paglia: comignolo alto chiesto al tetto"
    st_meteo = {"niente": None, "neve_sul_tetto": "costruito (neve del tetto)", "fumo_dal_camino": "non si applica (effetti fuori dai modelli)"}[meteo]
    st_acc = {"isolata": None, "a_schiera": "costruito (vicini a fianco con muro e tetto)", "addossata_a_un_muro": "costruito (muro dietro)",
              "su_un_pendio_con_piano_seminterrato": "costruito (seminterrato di pietra e terreno che sale)"}[accost]
    st_dec = {"nessuno": None, "segno": "non costruito (aspetta i segni della porta)", "dipinto": "costruito (intonaco dipinto)" if finitura == "intonaco_dipinto" else "non costruito",
              "intaglio_delle_travi": "costruito (graticcio)" if tipo_m == "graticcio" else "non si applica", "stemma_o_iscrizione": "non costruito"}[decoro]
    R.registro["scelte"].update({"pianta": pianta, "piani": piani, "verso_la_strada": verso, "accostamento": accost, "porte": porte, "finestre_per_lato": finestre,
                                 "fuoco": fuoco, "annessi": annessi, "dettagli": dettagli, "su_muri_e_tetto": addosso, "stagione_e_meteo": meteo, "vicino": vicino,
                                 "recinto_della_casa": recinto, "muro": muro_s, "copertura": copertura, "decoro": decoro, "forma_tetto": forma_t,
                                 "finitura": finitura, "pietra": PI["titolo"], "finestra": forma_f, "chiusura": chius, "scuri": scuri, "testata_porta": tp_porta})
    R.registro["variabili"] = {
        "pianta": voce("pianta", pianta, st_pianta), "piani": voce("piani", piani), "verso_la_strada": voce("verso_la_strada", verso, "non si applica" if tonda else None),
        "accostamento": voce("accostamento", accost, st_acc), "porte": voce("porte", porte), "finestre_per_lato": voce("finestre_per_lato", finestre),
        "fuoco": voce("fuoco", fuoco, st_fuoco), "annessi": voce("annessi", annessi, st_lista(st_ann, annessi)), "dettagli": voce("dettagli", dettagli),
        "su_muri_e_tetto": voce("su_muri_e_tetto", addosso, st_lista(st_add, addosso)), "stagione_e_meteo": voce("stagione_e_meteo", meteo, st_meteo),
        "vicino": voce("vicino", vicino, st_lista(st_vic, vicino)), "recinto_della_casa": voce("recinto_della_casa", recinto, st_rec if recinto != "nessuno" else None),
        "muro": voce("muro", muro_s), "copertura": voce("copertura", copertura), "decoro": voce("decoro", decoro, st_dec)}
    q = lambda v: (", ".join(v) if isinstance(v, list) else str(v)).replace("_", " ")
    righe = [f"{hi_[0] - lo_[0]:.1f} × {hi_[1] - lo_[1]:.1f} m, alta {hi_[2]:.1f} m",
             " · ".join([q(pianta), q(piani), q(verso) if not tonda else ""]).strip(" ·"),
             " · ".join([q(muro_s), q(finitura) if finitura != "a_vista" else "", q(copertura), q(forma_t)]).replace(" ·  ·", " ·").strip(" ·"),
             " · ".join(x for x in [q(porte), q(finestre), q(fuoco)] if x),
             ", ".join(q(x) for x in annessi + dettagli + addosso + vicino) or ""]
    json.dump({"seme": SEME, "tipo": pianta, "regole": R.registro, "avvisi": avvisi + R.avvisi, "righe_pezzo": [r for r in righe if r], "agganci": agganci,
               "ingombro_m": [round(float(hi_[0] - lo_[0]), 2), round(float(hi_[1] - lo_[1]), 2), round(float(hi_[2]), 2)],
               "origine": [round(float(lo_[0]), 2), round(float(lo_[1]), 2)]},
              open(os.path.join(OUT, "casa.json"), "w"), indent=1, ensure_ascii=False, default=float)
    print("CASA OK", pianta, piani, verso, accost, porte, finestre, fuoco, annessi, dettagli, addosso, meteo, vicino, recinto, muro_s, copertura, decoro, *avvisi)
