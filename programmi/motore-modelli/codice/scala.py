# Scala nel suo pezzo di casa (pezzo del guscio della casa, villaggio medievale, 24/12).
# Uso a sé:  python3 scala.py SEME CARTELLA      (SCHEDE='{"tipo":"scala_esterna_di_pietra","lusso":0.3}')
#   -> CARTELLA/scala.blend + scala.json (registro: scelte, misure, variabili con stato, righe dell'etichetta)
# Struttura minima nel codice: il muro, il piano che la scala raggiunge, i gradini (o pioli), la rampa e ciò che sta
# addosso e attorno. Alzata e pedata seguono la regola di Blondel (2 alzate + pedata 0,58-0,68 m) e l'irregolarità
# misurata dagli studi (E222); frequenze, «sposta» e coerenze dalla scheda ricerca-reale/schede-variabili/scala.json.
# Faccia del muro sul piano y=0 (lo spettatore sta a y<0), suolo a z=0; la scala sale verso +x.
import math, os, sys, json, glob
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from muro import lin, smooth, vrum, faccia
import muro_facce as MF
from porta import legno, immagine, lastra, griglia, _variabile
from finestra import piazza


if __name__ == "__main__":
    import bpy
    from schede import RegoleSchede, fattore_sposta
    from regole import RICERCA, CARTELLA_REGOLE
    SEME, OUT = int(sys.argv[-2]), sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
    _sc = json.loads(os.environ.get("SCHEDE", "{}") or "{}")
    R = RegoleSchede("scala", SEME, lusso=_sc.get("lusso"))
    SC = R._scelte; REG = json.load(open(os.path.join(CARTELLA_REGOLE, "scala.json"), encoding="utf-8"))
    FM = json.load(open(os.path.join(CARTELLA_REGOLE, "muro.json"), encoding="utf-8"))["facce"]
    sv = json.load(open(os.path.join(RICERCA, "schede-variabili", "scala.json"), encoding="utf-8"))
    CM = sv.get("caso_medio", "")
    contesto = {"V-LUS": R.scale.get("V-LUS"), "V-REG": "centro_europea", "V-EPO": "basso_medioevo", "V-MES": "casa", "V-STG": "estate", "V-USO": None}
    USURA, ETA = R.cursori.get("usura", 1.0), R.cursori.get("eta", 1.0)
    mat_ = lambda n: json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", n + ".json"), encoding="utf-8"))

    def freq(sez, vid):
        v = _variabile(sv, sez, vid); out = {}
        for x in v["valori"]:
            f = x.get("frequenza", 0.0)
            for cod, fatt in (x.get("sposta") or {}).items():
                if contesto.get(cod): f *= fattore_sposta(cod, fatt, contesto[cod], CM)
            out[x["id"]] = f
        return out
    def estrai(nome, sez, vid, ammessi=None, escludi=()):
        if nome in SC: return SC[nome]
        fq = freq(sez, vid); ids = [k for k in fq if (ammessi is None or k in ammessi) and k not in escludi] or list(ammessi or fq)
        p = np.array([max(fq.get(k, 0.0), 1e-6) for k in ids]); return ids[int(R.caso(nome).choice(len(ids), p=p / p.sum()))]

    # ---- scelte con le coerenze della scheda (tipo_e_dove, materiale)
    tipo = estrai("tipo", "forma_base", "tipo")
    dove_ok = {"scala_a_pioli": ["dentro_contro_il_muro", "dentro_libera_nella_stanza"], "scala_a_chiocciola": ["dentro_contro_il_muro", "dentro_libera_nella_stanza"],
               "scala_esterna_di_pietra": ["fuori_lungo_la_facciata"], "gradini_scavati_nel_pendio": ["fuori_nel_terreno"],
               "scala_di_pietra_interna_dritta": ["dentro_contro_il_muro"], "tronco_intagliato_a_gradini": ["dentro_contro_il_muro", "fuori_lungo_la_facciata"],
               "scala_a_gradini_di_legno_ripida": ["dentro_contro_il_muro", "dentro_libera_nella_stanza", "fuori_lungo_la_facciata"]}[tipo]
    dove = estrai("dove", "forma_base", "dove", ammessi=dove_ok)
    and_ok = {"scala_a_chiocciola": ["a_chiocciola"], "gradini_scavati_nel_pendio": ["che_segue_il_pendio", "dritta"],
              "scala_a_pioli": ["dritta"], "tronco_intagliato_a_gradini": ["dritta"]}.get(tipo, ["dritta", "a_L_con_pianerottolo"])
    andamento = estrai("andamento", "forma_base", "andamento", ammessi=and_ok)
    LEGNO_T = tipo in ("scala_a_pioli", "scala_a_gradini_di_legno_ripida", "tronco_intagliato_a_gradini")
    materiale = estrai("materiale", "materiali_finitura_decoro", "materiale", ammessi=["legno"] if LEGNO_T else
                       (["terra_e_pietre", "pietra_locale"] if tipo == "gradini_scavati_nel_pendio" else ["pietra_locale", "mattoni"] if tipo != "scala_a_chiocciola" else ["pietra_locale", "legno"]))
    parti_ok = ["nessun_corrimano", "corrimano_di_corda_o_palo", "parapetto_di_legno", "parapetto_di_pietra", "botola_in_cima"]
    if dove.startswith("fuori"): parti_ok.remove("botola_in_cima")
    if materiale == "legno": parti_ok.remove("parapetto_di_pietra")
    if tipo in ("scala_a_pioli", "tronco_intagliato_a_gradini"): parti_ok = [p for p in parti_ok if p in ("nessun_corrimano", "botola_in_cima", "corrimano_di_corda_o_palo")]
    if "parti" in SC: parti = SC["parti"] if isinstance(SC["parti"], list) else [SC["parti"]]
    else:
        parti = [estrai("parti", "struttura", "parti", ammessi=[p for p in parti_ok if p != "botola_in_cima"])]
        if "botola_in_cima" in parti_ok and R.caso("botola").random() < freq("struttura", "parti")["botola_in_cima"] * 2: parti.append("botola_in_cima")
    add_ok = ["niente", "gradini_consumati_al_centro", "vasi_o_ceste_sui_gradini", "gradino_rotto_o_mancante"]
    if dove.startswith("fuori"): add_ok += ["muschio_ed_erba", "neve"]
    if tipo == "scala_a_pioli": add_ok = ["niente", "gradino_rotto_o_mancante"]
    addosso = estrai("addosso", "sopra_addosso", "addosso", ammessi=add_ok)
    att_ok = ["muro", "porta_in_cima", "sotto_la_scala_ripostiglio_o_legna"] + (["ballatoio_in_cima"] if dove == "fuori_lungo_la_facciata" else [])
    if tipo in ("gradini_scavati_nel_pendio",): att_ok = ["muro", "porta_in_cima"]
    if tipo in ("scala_a_pioli", "scala_a_chiocciola", "tronco_intagliato_a_gradini"): att_ok = [a for a in att_ok if a != "sotto_la_scala_ripostiglio_o_legna"]
    attorno = estrai("attorno", "attorno", "attorno", ammessi=att_ok)
    cand = sorted(glob.glob(os.path.join(CARTELLA_REGOLE, "materiali", "pietra-*.json"))); PI = json.load(open(cand[int(R.caso("pietra").integers(len(cand)))], encoding="utf-8"))
    MAT, TB, LG = mat_("terracotta-mattone"), mat_("terra-battuta-bruna"), mat_({"quercia": "legno-quercia", "abete": "legno-abete", "castagno": "legno-castagno"}[["quercia", "abete", "castagno"][int(R.caso("legno").integers(3))]])
    muro_tipo = "pietra" if (dove.startswith("fuori") or materiale != "legno") and materiale != "mattoni" else ("intonaco" if materiale != "mattoni" else "mattoni")

    # ---- misure: alzata e pedata dalla regola di Blondel, irregolarità misurata
    rm = R.caso("misure_scala")
    LARGA = float(np.clip(rm.uniform(*REG["larghezza_per_tipo"][tipo]), 0.4, 1.5))
    BL = float(rm.uniform(*_variabile(sv, "misure", "blondel_2a_piu_p")["campo"]))
    ALZ = float(rm.uniform(*REG["alzata_per_tipo"].get(tipo, [0.17, 0.21])))
    PED = max(BL - 2 * ALZ, 0.12)
    IRR = float(rm.uniform(*_variabile(sv, "misure", "irregolarità_alzate")["campo"])) * (1.0 if materiale != "legno" else 0.4)
    H = {"dentro_contro_il_muro": 2.6, "dentro_libera_nella_stanza": 2.6, "fuori_lungo_la_facciata": 2.8, "fuori_nel_terreno": 1.6}[dove]
    if _sc.get("altezza"): H = float(_sc["altezza"])                       # da fuori (es. torre.py): quota della porta d'arrivo
    N = max(3, int(round(H / ALZ))); ALZ = H / N
    R.registro["scelte"].update({"tipo": tipo, "andamento": andamento, "dove": dove, "parti": parti, "addosso": addosso, "attorno": attorno, "materiale": materiale, "muro": muro_tipo})
    R.registro["misure"].update({"larghezza": round(LARGA, 2), "alzata": round(ALZ, 3), "pedata": round(PED, 3), "blondel": round(2 * ALZ + PED, 3), "gradini": N, "irregolarita": round(IRR, 2), "altezza": H})

    # ---- materiali a trama ripetuta per i corpi (UV a cubo in metri) e facce di dettaglio per le pedate
    def trama(tipo_s, seme, L=1.0, du=0.004):
        U, V = griglia(L, L, du); r = np.random.default_rng(seme)
        if tipo_s in ("pietra_locale", "pietra", "terra_e_pietre"):
            dep, col = faccia(L, L, seme, {"concio_h": 0.18, "concio_w_su_h": 1.6, "giunto_su_h": 0.07, "rilievo_su_h": 0.1, "pietra": PI}, du=du)[2:]
            if tipo_s == "terra_e_pietre": col = col * 0.6 + lin(TB["tinte"][0]) * 0.4
        elif tipo_s == "mattoni":
            righe, _ = MF.righe_mattoni(r, L, L, "mattoni_a_fascia", FM)
            dep, col, _ = MF.pezzi(U, V, seme, dict(MAT, tinte_b=[[k * 0.8 for k in t] for t in MAT["tinte"]]), righe, 0.005, 0.0012, 0.004)
        elif tipo_s == "intonaco":
            dep, col = faccia(L, L, seme, {"concio_h": 0.2, "concio_w_su_h": 1.6, "giunto_su_h": 0.07, "rilievo_su_h": 0.1, "pietra": PI}, du=du)[2:]
            dep, col = MF.intonaca(U, V, dep, col, seme + 3, FM["intonaci"]["scialbo_di_calce" if r.random() < 0.5 else "intonaco_di_terra"], 0.012, 0.1 * ETA, None)
        elif tipo_s == "terra":
            t = lin(np.array(TB["tinte"][int(r.integers(3))])); col = t * (1 + vrum(U.shape, 15, seme) * TB["grana"] + 0.08 * vrum(U.shape, 60, seme + 1))[..., None]; dep = 0 * U
        else:
            col, dep = legno(U, V, LG, seme, verticale=False, eta=ETA)
        return col, dep
    CACHE = {}
    def materiale_tiled(tipo_s, seme=1):
        if tipo_s in CACHE: return CACHE[tipo_s]
        col, _ = trama(tipo_s, SEME * 10 + seme, 1.0 if tipo_s != "legno" else 1.0, 0.004)
        srgb = np.where(col <= 0.0031308, col * 12.92, 1.055 * np.clip(col, 0, 1) ** (1 / 2.4) - 0.055)
        img = immagine("trama_" + tipo_s, srgb, True)
        m = bpy.data.materials.new("trama_" + tipo_s); m.use_nodes = True; nt = m.node_tree; p = nt.nodes["Principled BSDF"]; p.inputs["Roughness"].default_value = 0.85
        tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = img; nt.links.new(tx.outputs["Color"], p.inputs["Base Color"]); CACHE[tipo_s] = m; return m
    def corpo(dx, dy, dz, loc, tipo_s, rot=(0, 0, 0)):
        """Pezzo squadrato con la trama del materiale stesa a cubo (1 UV = 1 m)."""
        bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot); o = bpy.context.active_object; o.scale = (dx, dy, dz)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.cube_project(cube_size=1.0); bpy.ops.object.mode_set(mode="OBJECT")
        o.data.materials.append(materiale_tiled(tipo_s)); return o
    def materia(o, colore, ruvido=0.8, metallo=0.0):
        mt = bpy.data.materials.new("m"); mt.use_nodes = True; p = mt.node_tree.nodes["Principled BSDF"]
        p.inputs["Base Color"].default_value = (*lin(colore), 1); p.inputs["Roughness"].default_value = ruvido; p.inputs["Metallic"].default_value = metallo
        o.data.materials.append(mt); return o
    def cil(r, h, loc, rot=(0, 0, 0), col=(0.4, 0.3, 0.18), v=10):
        bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=loc, rotation=rot, vertices=v); return materia(bpy.context.active_object, col)
    def asta(a, b, r, col, v=8):
        """Cilindro fra due punti."""
        a, b = np.array(a, float), np.array(b, float); d = b - a; L = np.linalg.norm(d); c = (a + b) / 2
        bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=L, location=c, vertices=v); o = bpy.context.active_object
        o.rotation_mode = "QUATERNION"; from mathutils import Vector; o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(Vector(d / L)); return materia(o, col)
    def trave(a, b, sez, tipo_s="legno"):
        a, b = np.array(a, float), np.array(b, float); d = b - a; L = np.linalg.norm(d); c = (a + b) / 2
        o = corpo(sez[0], sez[1], L, tuple(c), tipo_s); o.rotation_mode = "QUATERNION"
        if os.environ.get("DEBUG"): print("TRAVE", np.round(a, 2), np.round(b, 2))
        from mathutils import Vector; o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(Vector(d / L)); return o
    rr = np.random.default_rng(SEME + 99)
    LEGNO_C = LG["colori"]["base"]

    def pedata(nome, x0, y0, z, lx, ly, ang=0.0, tipo_s=None, cx=None, cy=None):
        """Faccia di calpestio con consumo, muschio, neve (griglia di dettaglio sopra il corpo del gradino)."""
        tipo_s = tipo_s or materiale
        U, V = griglia(lx, ly, 0.012); col, dep = trama(tipo_s if tipo_s != "terra_e_pietre" else "terra", SEME + hash_(nome), max(lx, ly), 0.012)
        col, dep = col[:U.shape[0], :U.shape[1]], dep[:U.shape[0], :U.shape[1]]
        if addosso == "gradini_consumati_al_centro":
            w = np.exp(-((U - lx / 2) / (lx * 0.28)) ** 2) * np.exp(-((V - ly * 0.6) / (ly * 0.5)) ** 2) * USURA
            dep = dep - 0.018 * w; col = col * (1 + 0.25 * w)[..., None]
        if addosso == "muschio_ed_erba":
            e = np.minimum(np.minimum(U, lx - U), V) + 0.02 * vrum(U.shape, 4, SEME + hash_(nome))
            m_ = smooth(0.07, 0.0, e); col = col * (1 - m_[..., None]) + lin([0.25, 0.36, 0.14]) * m_[..., None]
        if addosso == "neve":
            s_ = smooth(-0.3, 0.6, vrum(U.shape, 6, SEME + hash_(nome))) * smooth(0.0, 0.05, np.minimum(U, lx - U))
            col = col * (1 - s_[..., None]) + lin([0.93, 0.95, 0.98]) * s_[..., None]; dep = dep + 0.03 * s_
        ca, sa = math.cos(ang), math.sin(ang)
        def posa(U_, V_, d):
            px, py = U_, V_
            if cx is not None: X = cx + px * ca - py * sa; Y = cy + px * sa + py * ca
            else: X = x0 + px; Y = y0 + py
            return np.stack([X, Y, z + 0.002 + d], -1)
        lastra(nome, U, V, dep, col, posa, 0.4, norm=False)
    def hash_(s): return sum(map(ord, s)) % 997

    bpy.ops.wm.read_factory_settings(use_empty=True)
    LUNGO = max(6.0, round(N * PED + (3.0 if tipo != "gradini_scavati_nel_pendio" else 2.2), 1)); X0 = -LUNGO / 2; HM = 3.4 if attorno != "porta_in_cima" and tipo != "scala_esterna_di_pietra" else H + 2.3
    # ---- muro (facciata o muro interno), suolo e piano di arrivo
    U, V = griglia(LUNGO, HM, 0.009); colm, depm = (lambda t: (t[1], t[0]))(faccia(LUNGO, HM, SEME * 10 + 1, {"concio_h": 0.22, "concio_w_su_h": 1.7, "giunto_su_h": 0.06, "rilievo_su_h": 0.1, "pietra": PI}, du=0.009)[2:])
    if muro_tipo == "intonaco": depm, colm = MF.intonaca(U, V, depm, colm, SEME + 3, FM["intonaci"]["scialbo_di_calce"], 0.012, 0.1 * ETA, None)
    if muro_tipo == "mattoni":
        righe, _ = MF.righe_mattoni(np.random.default_rng(SEME), LUNGO, HM, "mattoni_a_fascia", FM)
        depm, colm, _ = MF.pezzi(U, V, SEME, dict(MAT, tinte_b=[[k * 0.8 for k in t] for t in MAT["tinte"]]), righe, 0.005, 0.0012, 0.004)
    PORTA = None
    if attorno == "porta_in_cima" or (dove == "fuori_lungo_la_facciata" and tipo == "scala_esterna_di_pietra"):
        PORTA = (X0 + LUNGO - 1.0, H, 0.85, 1.85)                # x centro, quota soglia, larghezza, altezza
        px_, pz_, pw_, ph_ = PORTA; m_ = (np.abs(U + X0 - px_) < pw_ / 2) & (V > pz_) & (V < pz_ + ph_)
        colm[m_] = lin([0.03, 0.025, 0.02]); depm[m_] = -0.05
        if attorno != "porta_in_cima": attorno_porta = True
    if dove.startswith("fuori"):                                 # sul fuori il muro è la facciata, con lo zoccolo umido
        u_ = smooth(0.5, 0.0, V + 0.1 * vrum(U.shape, 20, SEME)); colm = colm * (1 - 0.3 * u_[..., None])
    lastra("muro", U, V, depm, colm, lambda U_, V_, d: np.stack([U_ + X0, -d, V_], -1), 0.1)
    corpo(LUNGO, 0.4, HM, (0, 0.2 + 0.01, HM / 2), muro_tipo if muro_tipo != "pietra" else "pietra_locale")
    Us, Vs = griglia(LUNGO, 2.4, 0.02); cs, ds = trama("terra" if not dove.startswith("fuori") or tipo != "gradini_scavati_nel_pendio" else "terra", SEME + 5, LUNGO, 0.02)
    cs = cs[:Us.shape[0], :Us.shape[1]]
    if dove.startswith("fuori"): cs = cs * 0.8 + lin([0.3, 0.38, 0.18]) * 0.2 * smooth(0.6, 2.4, Vs)[..., None]
    lastra("suolo", Us, Vs, np.zeros(Us.shape), cs, lambda U_, V_, d: np.stack([U_ + X0, -V_, 0 * U_ + d], -1), 0.3, norm=False)

    # piano di arrivo: solaio dentro (con o senza botola), pianerottolo fuori
    XT = None                                                    # x dove la scala arriva in alto
    if dove.startswith("dentro"):
        corpo(2.0, 1.6, 0.12, (X0 + LUNGO - 1.0, -0.8, H + 0.06), "legno")              # solaio sopra
        for k in range(4): corpo(0.12, 1.6, 0.16, (X0 + LUNGO - 1.9 + k * 0.6, -0.8, H - 0.08), "legno")
    # ---- la scala
    x_inizio = X0 + 0.6
    yfuori = -LARGA - (0.0 if dove != "dentro_libera_nella_stanza" else 0.7)
    yin = 0.0 if dove != "dentro_libera_nella_stanza" else -0.7
    gradini_pos = []                                             # (x0, y0, z, lx, ly) delle pedate per accessori
    rotto = int(rr.integers(2, max(3, N - 2))) if addosso == "gradino_rotto_o_mancante" else -1
    def alz(i): return ALZ * (1 + IRR * 0.25 * rr.uniform(-1, 1))
    if tipo in ("scala_esterna_di_pietra", "scala_di_pietra_interna_dritta", "scala_a_gradini_di_legno_ripida", "gradini_scavati_nel_pendio"):
        massiccia = tipo in ("scala_esterna_di_pietra", "scala_di_pietra_interna_dritta")
        X_FINE = X0 + LUNGO - (2.0 if dove.startswith("dentro") else 1.7 if dove == "fuori_lungo_la_facciata" else 1.0)
        Y0 = -LARGA if dove != "dentro_libera_nella_stanza" else -0.7 - LARGA
        if andamento == "a_L_con_pianerottolo":                 # primo volo verso il muro, pianerottolo, secondo volo lungo il muro
            n1 = max(2, N // 2); n2 = N - n1; voli = [(n1, "y"), (n2, "x")]
        else: voli = [(N, "x")]
        x = X_FINE - voli[-1][0] * PED; xL = x
        i = 0; zprec = 0.0; VOLI = []
        for vi, (n, asse) in enumerate(voli):
            VOLI.append([asse, len(gradini_pos), None])
            for k in range(n):
                dz = alz(i); z1 = min(zprec + dz, H) if i < N - 1 else H; i += 1
                if asse == "x":
                    gx0, lx, ly = x, PED + 0.02, LARGA
                    yy = Y0 + (0.12 * math.sin(k * 0.5) if andamento == "che_segue_il_pendio" else 0)
                else:
                    gx0, lx, ly = xL - LARGA, LARGA, PED + 0.02
                    yy = Y0 - (n - k) * PED
                if i - 1 != rotto:
                    if massiccia: corpo(lx, ly, z1, (gx0 + lx / 2, yy + ly / 2, z1 / 2), materiale)
                    elif tipo == "gradini_scavati_nel_pendio":
                        corpo(lx, ly, 0.08, (gx0 + lx / 2, yy + ly / 2, z1 - 0.04), "pietra_locale" if materiale == "pietra_locale" else "terra_e_pietre")
                    else: corpo(lx + (0.03 if asse == "x" else -0.1), ly - (0.1 if asse == "x" else -0.03), 0.045, (gx0 + lx / 2, yy + ly / 2, z1 - 0.022), "legno")
                    pedata(f"pedata_{i}", gx0, yy, z1, lx, ly)
                    gradini_pos.append((gx0, yy, z1, lx, ly))
                if asse == "x": x += PED
                zprec = z1
            VOLI[-1][2] = len(gradini_pos)
            if vi == 0 and len(voli) > 1:                        # pianerottolo contro il muro
                if massiccia: corpo(LARGA, LARGA, zprec, (xL - LARGA / 2, Y0 + LARGA / 2, zprec / 2), materiale)
                else:
                    corpo(LARGA, LARGA, 0.06, (xL - LARGA / 2, Y0 + LARGA / 2, zprec - 0.03), "legno")
                    for sx in (0, 1): cil(0.06, zprec, (xL - LARGA + sx * LARGA, Y0 + 0.05, zprec / 2), col=LEGNO_C)
                pedata("pianerottolo", xL - LARGA, Y0, zprec, LARGA, LARGA)
        yfuori = Y0
        XT = x
        if tipo == "scala_a_gradini_di_legno_ripida":           # cosciali inclinati, uno per lato di ogni volo
            for asse, a0, a1 in VOLI:
                g = gradini_pos[a0:a1]
                if len(g) < 2: continue
                z0_ = g[0][2] - ALZ - 0.08; z1_ = g[-1][2] - 0.08
                if asse == "x":
                    for yy in (Y0 + 0.03, Y0 + LARGA - 0.03): trave((g[0][0], yy, max(z0_, 0.0)), (g[-1][0] + PED, yy, z1_), (0.06, 0.2))
                else:
                    for xx in (xL - LARGA + 0.03, xL - 0.03): trave((xx, g[0][1], max(z0_, 0.0)), (xx, g[-1][1] + PED, z1_), (0.2, 0.06))
        if tipo == "gradini_scavati_nel_pendio":               # il pendio: terra che sale coi gradini
            Up, Vp = griglia(N * PED + 2.0, 2.4, 0.03); cp, _ = trama("terra", SEME + 7, max(N * PED + 2.0, 2.4), 0.03); cp = cp[:Up.shape[0], :Up.shape[1]] * 0.85 + lin([0.3, 0.4, 0.17]) * 0.15
            x0p = gradini_pos[0][0] - 1.0
            def zpend(xx): return np.clip((xx - x0p - 1.0) / (N * PED) * H, 0, H)
            def posa_p(U_, V_, d):
                X = U_ + x0p; Y = -V_ * (1.0 if True else 0); inside = (np.abs(Y + LARGA / 2) < LARGA / 2 + 0.05) & (X > x0p + 0.95) & (X < x0p + 1.0 + N * PED)
                Z = zpend(X) - 0.1 - 0.12 * inside + 0.015 * vrum(U_.shape, 10, SEME)
                return np.stack([X, Y, np.maximum(Z, 0.005)], -1)
            lastra("pendio", Up, Vp, 0 * Up, cp, posa_p, 0.3, norm=False)
    elif tipo == "scala_a_pioli":
        ang = math.radians(rm.uniform(68, 76)); L = H / math.sin(ang); xb = X0 + LUNGO - 1.0 - H / math.tan(ang) - 0.3; yc = -0.9 if dove != "dentro_contro_il_muro" else -0.35
        xt = xb + H / math.tan(ang)
        for s in (-1, 1): asta((xb, yc + s * LARGA / 2, 0), (xt + 0.15 / math.tan(ang), yc + s * LARGA / 2, H + 0.5), 0.03, LEGNO_C)
        n = int(L / 0.3)
        for k in range(1, n):
            if k == rotto: continue
            t = k / n; asta((xb + t * (xt - xb), yc - LARGA / 2, t * H), (xb + t * (xt - xb), yc + LARGA / 2, t * H), 0.017, [c * 0.9 for c in LEGNO_C], v=6)
        XT = xt
    elif tipo == "tronco_intagliato_a_gradini":
        ang = math.radians(rm.uniform(55, 65)); xb = X0 + LUNGO - 1.0 - H / math.tan(ang) - 0.3; yc = -0.35; xt = xb + H / math.tan(ang)
        asta((xb, yc, 0), (xt + 0.1, yc, H + 0.3), 0.15, [0.4, 0.3, 0.2], v=12)
        n = int(H / 0.3)
        for k in range(1, n + 1):
            t = k / (n + 1); cx_ = xb + t * (xt - xb); cz_ = t * H
            # tacca intagliata: piano d'appoggio chiaro e taglio verticale scuro, più largo del tronco così si legge di lato
            corpo(0.17, 0.30, 0.05, (cx_ - 0.05, yc, cz_ + 0.13), "legno")
            asta((cx_ + 0.035, yc - 0.15, cz_ + 0.06), (cx_ + 0.035, yc + 0.15, cz_ + 0.06), 0.045, [0.16, 0.11, 0.07], v=6)
            gradini_pos.append((cx_ - 0.135, yc - 0.15, cz_ + 0.155, 0.17, 0.30))
        XT = xt
    elif tipo == "scala_a_chiocciola":
        RC = max(0.75, LARGA + 0.15); cx_, cy_ = X0 + LUNGO - 1.0 - RC, -RC - (0.05 if dove == "dentro_contro_il_muro" else 0.6)
        cil(0.11, H + 0.2, (cx_, cy_, (H + 0.2) / 2), col=PI["tinte"][0] if materiale != "legno" else LEGNO_C, v=16)
        dth = math.radians(360 / 14)
        for k in range(N):
            if k == rotto: continue
            th = k * dth; z1 = (k + 1) * ALZ
            o = corpo(RC, RC * dth * 1.15, 0.06 if materiale == "legno" else ALZ, (cx_ + RC / 2 * math.cos(th), cy_ + RC / 2 * math.sin(th), z1 - (0.03 if materiale == "legno" else ALZ / 2)), materiale, rot=(0, 0, th))
            gradini_pos.append((cx_ + RC * 0.55 * math.cos(th) - 0.1, cy_ + RC * 0.55 * math.sin(th) - 0.1, z1, 0.2, 0.2))
        if "parapetto_di_pietra" in parti or materiale != "legno":   # anima della chiocciola: muro tondo basso su metà giro
            pass
        XT = cx_ + RC
        cx_ch, cy_ch, RC_ch = cx_, cy_, RC

    # ---- parti
    gp = gradini_pos
    if gp and ("corrimano_di_corda_o_palo" in parti or "parapetto_di_legno" in parti or "parapetto_di_pietra" in parti) and tipo not in ("scala_a_chiocciola",):
        lato_y = (lambda g: g[1]) if dove != "dentro_libera_nella_stanza" else (lambda g: g[1])
        pts = [(g[0] + g[3] / 2, lato_y(g) + 0.04, g[2]) for g in gp]
        if "parapetto_di_pietra" in parti:
            for g in gp: corpo(g[3] + 0.01, 0.25, 0.85, (g[0] + g[3] / 2, g[1] + 0.125 - 0.0, g[2] + 0.425), materiale if materiale != "legno" else "pietra_locale")
        else:
            passo = 3 if "parapetto_di_legno" in parti else 4; sel = pts[::passo] + [pts[-1]]
            for p in sel: cil(0.035 if "parapetto_di_legno" in parti else 0.03, 0.9, (p[0], p[1], p[2] + 0.45), col=LEGNO_C, v=8)
            for a_, b_ in zip(sel[:-1], sel[1:]):
                if "parapetto_di_legno" in parti:
                    trave((a_[0], a_[1], a_[2] + 0.9), (b_[0], b_[1], b_[2] + 0.9), (0.06, 0.05))
                    trave((a_[0], a_[1], a_[2] + 0.45), (b_[0], b_[1], b_[2] + 0.45), (0.04, 0.03))
                else:
                    corda = rr.random() < 0.5; R.registro["scelte"]["corrimano"] = "corda" if corda else "palo"
                    asta((a_[0], a_[1], a_[2] + 0.85), (b_[0], b_[1], b_[2] + 0.85), 0.012 if corda else 0.028, [0.7, 0.6, 0.42] if corda else LEGNO_C, v=6)
    if tipo == "scala_a_chiocciola" and ("corrimano_di_corda_o_palo" in parti or "parapetto_di_legno" in parti or "parapetto_di_pietra" in parti):
        pts = [(cx_ch + RC_ch * math.cos(k * dth), cy_ch + RC_ch * math.sin(k * dth), (k + 1) * ALZ + 0.85) for k in range(N)]
        for a_, b_ in zip(pts[:-1], pts[1:]): asta(a_, b_, 0.02, LEGNO_C if materiale == "legno" else PI["tinte"][1], v=6)
        for p in pts[::3]: cil(0.02, 0.85, (p[0], p[1], p[2] - 0.425), col=LEGNO_C, v=6)
    if "botola_in_cima" in parti and dove.startswith("dentro"):
        xb_ = (XT or 0.0) + 0.1
        corpo(0.9, 0.7, 0.04, (xb_ + 0.45, -0.85, H + 0.13 + 0.3), "legno", rot=(0, -1.2, 0))           # coperchio aperto
        bpy.ops.mesh.primitive_plane_add(size=1, location=(xb_ + 0.45, -0.85, H + 0.125)); o = bpy.context.active_object; o.scale = (0.9, 0.7, 1); materia(o, [0.03, 0.025, 0.02])

    # ---- addosso
    if addosso == "vasi_o_ceste_sui_gradini" and len(gp) > 3:
        for k in (1, 3):
            g = gp[min(k, len(gp) - 1)]; x_, y_, z_ = g[0] + g[3] / 2, g[1] + 0.15, g[2]
            if k == 1:
                bpy.ops.mesh.primitive_cone_add(radius1=0.09, radius2=0.12, depth=0.2, location=(x_, y_, z_ + 0.1), vertices=16); materia(bpy.context.active_object, [0.62, 0.35, 0.22])
                for j in range(6): cil(0.01, 0.15, (x_ + rr.normal(0, 0.03), y_ + rr.normal(0, 0.03), z_ + 0.25), col=[0.3, 0.45, 0.18], v=5)
            else:
                bpy.ops.mesh.primitive_cylinder_add(radius=0.15, depth=0.18, location=(x_, y_, z_ + 0.09), vertices=16); materia(bpy.context.active_object, [0.62, 0.5, 0.3])
    if addosso == "gradino_rotto_o_mancante" and rotto >= 0 and gp and tipo not in ("scala_a_pioli",):
        g = gp[min(rotto, len(gp) - 1)]; corpo(min(g[3], 0.3), 0.2, 0.04, (g[0] - 0.3, g[1] - 0.4, 0.03), "legno" if materiale == "legno" else materiale, rot=(0.1, 0, 0.6))
    if addosso == "gradino_rotto_o_mancante" and tipo == "scala_a_pioli":
        asta((XT - 0.4, -1.4, 0.02), (XT + 0.05, -1.5, 0.02), 0.017, LEGNO_C, v=6)

    # ---- attorno
    if PORTA:
        px_, pz_, pw_, ph_ = PORTA
        corpo(pw_ - 0.04, 0.05, ph_ - 0.02, (px_, 0.02, pz_ + ph_ / 2), "legno")
        corpo(pw_ + 0.2, 0.12, 0.16, (px_, -0.02, pz_ + ph_ + 0.08), "legno" if muro_tipo == "intonaco" else "pietra_locale")
        if dove.startswith("fuori") and attorno != "ballatoio_in_cima" and XT is not None and tipo == "scala_esterna_di_pietra":
            corpo(1.4, LARGA, H, (px_, yfuori + LARGA / 2, H / 2), materiale); pedata("arrivo", px_ - 0.7, yfuori, H, 1.4, LARGA)
        if dove.startswith("dentro"): pass
    if attorno == "ballatoio_in_cima":
        xb0 = (XT or X0 + LUNGO - 2.0) - 0.1; Lb = X0 + LUNGO - xb0
        corpo(Lb, 1.1, 0.08, (xb0 + Lb / 2, -0.55, H - 0.04), "legno")
        for k in range(int(Lb / 0.9) + 1):
            cil(0.06, H, (xb0 + 0.1 + k * 0.9, -1.05, H / 2), col=LEGNO_C)
            cil(0.025, 0.9, (xb0 + 0.1 + k * 0.9, -1.05, H + 0.45), col=LEGNO_C)
        trave((xb0, -1.05, H + 0.9), (X0 + LUNGO, -1.05, H + 0.9), (0.07, 0.06))
        for k in range(2): trave((xb0 + 0.6 * k + 0.3, 0.0, H + 2.0), (xb0 + 0.6 * k + 0.3, -1.3, H + 1.5), (0.08, 0.1))
    if attorno == "sotto_la_scala_ripostiglio_o_legna" and gp:
        g0 = gp[0]; xs = gp[len(gp) // 3][0]; ys = g0[1] + 0.1
        for k in range(12):
            fila, c_ = k // 4, k % 4
            asta((xs + c_ * 0.35, ys, 0.07 + fila * 0.13), (xs + c_ * 0.35, ys + min(LARGA, 0.7) - 0.15, 0.07 + fila * 0.13), 0.06, [0.45, 0.33, 0.2], v=8)

    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "scala.blend"))
    G = REG["variabili"]["gruppi"]
    def voce(nome, valore):
        return {"variabile": G[nome], "valore": valore, "stato": "non si applica" if valore in (None, []) else "costruito", "valori_non_costruibili": []}
    R.registro["variabili"] = {k: voce(k, v) for k, v in {"tipo": tipo, "andamento": andamento, "dove": dove, "parti": parti, "addosso": addosso,
                               "attorno": attorno, "materia": materiale}.items()}
    t_ = lambda s: (s or "").replace("_", " ")
    righe = [f"{t_(tipo)} · {t_(andamento)}", f"{t_(dove)} · {t_(materiale)}",
             f"{N} gradini: alzata {ALZ * 100:.0f} cm, pedata {PED * 100:.0f} cm (2a+p {2 * ALZ + PED:.2f}), larga {LARGA:.2f} m" if tipo not in ("scala_a_pioli", "tronco_intagliato_a_gradini") else f"alta {H:.1f} m, larga {LARGA:.2f} m",
             ", ".join(t_(x) for x in parti + ([addosso] if addosso != "niente" else []) + ([attorno] if attorno != "muro" else []))]
    json.dump({"seme": SEME, "tipo": tipo, "regole": R.registro, "avvisi": list(R.avvisi), "righe_pezzo": [x for x in righe if x],
               "ingombro_m": [LUNGO, 2.4, HM]}, open(os.path.join(OUT, "scala.json"), "w"), indent=1, ensure_ascii=False, default=float)
    print("SCALA OK", tipo, andamento, dove, parti, addosso, attorno, materiale, N, round(ALZ, 3), round(PED, 3))
