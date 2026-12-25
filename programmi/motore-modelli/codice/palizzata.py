# Palizzata: tratto di difesa di pali (villaggio fortificato, alto-pieno medioevo). Uso a sé: python3 palizzata.py SEME CARTELLA
#   SCHEDE='{"tipo":"pali_con_camminamento","parti":["fossato_davanti","torrette_di_legno"]}' -> CARTELLA/palizzata.blend + palizzata.json
# Scheda delle variabili: ricerca-reale/schede-variabili/palizzata.json; numeri in regole/palizzata.json («aggancio» fissato
# con la porta della palizzata, che è un pezzo a sé del thread delle difese: qui il varco con gli stipiti dove la porta si aggancia).
# Pezzi scolpiti da forme/recinzione.py (pali con corteccia, taglio d'ascia e punta, traverse spaccate, verghe, prato a carte).
# Danni e rattoppi: dal reale (palizzate ricostruite e lasciate al tempo): il palo marcisce al piede, a filo del terreno
# (strozzatura scura), poi si inclina o si spezza lì e cade; la punta si sfibra e si apre; i buchi si chiudono con pali nuovi,
# chiari e spesso più sottili, legati ai correnti con la corda. Fonti delle foto nel registro (fonti_foto) quando arrivano.
# La linea corre lungo x; fuori (verso il nemico, col fossato) è y<0, dentro y>0. Si guarda da y<0.
import math, os, sys, json, subprocess
import numpy as np
from scipy.ndimage import gaussian_filter, zoom
QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
from porta import _variabile
import importlib.util as _iu
_spec = _iu.spec_from_file_location("forme_recinzione", os.path.join(QUI, "forme", "recinzione.py")); FR = _iu.module_from_spec(_spec); _spec.loader.exec_module(FR)
lin, smooth = FR.lin, FR.smooth

if __name__ == "__main__":
    import bpy
    from schede import RegoleSchede, fattore_sposta
    from regole import RICERCA, CARTELLA_REGOLE
    SEME, OUT = int(sys.argv[-2]), sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _sc = json.loads(os.environ.get("SCHEDE", "{}") or "{}")
    R = RegoleSchede("palizzata", SEME, lusso=_sc.get("lusso"))
    SC = R._scelte; REG = json.load(open(os.path.join(CARTELLA_REGOLE, "palizzata.json"), encoding="utf-8"))
    RC = json.load(open(os.path.join(CARTELLA_REGOLE, "recinzione.json"), encoding="utf-8"))       # tinte, cortecce, prato: comuni alle chiusure
    sv = json.load(open(os.path.join(RICERCA, "schede-variabili", "palizzata.json"), encoding="utf-8"))
    SUP = json.load(open(FR.USURA, encoding="utf-8"))["materiali"]
    CM = sv.get("caso_medio", "")
    STATO = (R.usate.get("stato") or {}).get("id", "stato.usato").split(".")[-1]
    if "stato" in SC: STATO = SC["stato"].split(".")[-1]
    contesto = {"V-LUS": R.scale.get("V-LUS"), "V-STA": STATO, "V-STG": SC.get("stagione", "estate")}
    rr = np.random.default_rng(SEME + 5)
    mat_ = lambda n: json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", n + ".json"), encoding="utf-8"))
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
        fq = freq(sez, vid); ids = [k for k in fq if ammessi is None or k in ammessi]
        p = np.array([max(fq.get(k, 0.0), 1e-6) for k in ids]); return ids[int(R.caso(nome).choice(len(ids), p=p / p.sum()))]
    def molti(nome, sez, vid, vuoto=None):
        if nome in SC: return SC[nome] if isinstance(SC[nome], list) else [SC[nome]]
        out = [k for k, f in freq(sez, vid).items() if k != vuoto and R.caso(nome + k).random() < f]
        if vuoto and not out: out = [vuoto]
        return out

    # ================================================================ scelte (coerenze: il graticcio sta su un terrapieno; la doppia ha la terra in mezzo)
    tipo = estrai("tipo", "forma_base", "tipo")
    andamento = estrai("andamento", "forma_base", "andamento")
    porta = estrai("porta", "forma_base", "porta")
    parti = molti("parti", "struttura", "parti")
    if tipo == "graticcio_su_terrapieno" and "terrapieno" not in parti: parti.append("terrapieno")
    if tipo == "graticcio_su_terrapieno": parti = [p for p in parti if p != "feritoie"]        # il graticcio non ha feritoie: si tira sopra
    addosso = molti("addosso", "sopra_addosso", "addosso", vuoto="niente")
    if "niente" in addosso and len(addosso) > 1: addosso.remove("niente")
    attorno = estrai("attorno", "attorno", "attorno")
    if attorno == "fossato" and "fossato_davanti" not in parti: parti.append("fossato_davanti")
    legno = estrai("legno", "materiali_finitura_decoro", "legno")
    if STATO in ("vecchio", "in_rovina") and "pali_marci_o_mancanti" not in addosso and "addosso" not in SC:    # senza scelta: il vecchio marcisce
        if R.caso("marci").random() < 0.6: addosso = [a for a in addosso if a != "niente"] + ["pali_marci_o_mancanti"]

    # ================================================================ misure
    AG = REG["aggancio"]; rm = R.caso("misure_pal")
    D_P = float(np.clip(rm.normal(AG["palo"]["moda_diametro_m"], 0.035), *AG["palo"]["diametro_m"]))
    H = float(np.clip(rm.normal(AG["palo"]["moda_fuori_terra_m"], 0.3), *AG["palo"]["fuori_terra_m"]))
    if tipo == "graticcio_su_terrapieno": H = float(rm.uniform(*REG["graticcio"]["alto_m"]))
    LUNGO = float(rm.uniform(*REG["tratto_lungo_m"]))
    VARCO = float(rm.uniform(*AG["varco"]["luce_prevista_m"])); XV = float(rm.uniform(-0.12, 0.12) * LUNGO)
    # porta a gomito (ingresso a gomito dei castellari e delle palizzate altomedievali): dietro il varco uno schermo di pali
    # parallelo alla linea e un ritorno che lo lega alla palizzata; chi entra deve girare nel corridoio fra linea e schermo
    GOMITO = porta == "porta_a_gomito"; cg = R.caso("gomito"); GW = REG["gomito"]
    GOM = float(cg.uniform(*GW["corridoio_m"])) if GOMITO else 0.0; OVG = float(cg.uniform(*GW["sormonto_m"])) if GOMITO else 0.0
    LATO_G = 1 if cg.random() < 0.5 else -1
    R.registro["scelte"].update({"tipo": tipo, "andamento": andamento, "porta": porta, "parti": parti, "addosso": addosso, "attorno": attorno, "legno": legno, "stato": STATO})
    R.registro["misure"].update({"altezza_fuori_terra": round(H, 2), "diametro_palo": round(D_P, 3), "lungo": round(LUNGO, 1), "luce_varco": round(VARCO, 2)})
    QW = {"nuovo": 0.0, "usato": 0.6, "vecchio": 1.0, "in_rovina": 1.0}.get(STATO, 0.6); VECCHIO = {"nuovo": 0.0, "usato": 0.4, "vecchio": 0.8, "in_rovina": 1.0}.get(STATO, 0.4)
    if "muschio" in addosso: VECCHIO = min(1.0, VECCHIO + 0.3)

    # ================================================================ linea e terreno
    FASE = float(rm.uniform(0, 6)); PEND = float(rm.uniform(0.5, 1.1)) if andamento == "segue_il_pendio" else float(rm.uniform(0.05, 0.15))
    ANG_P = float(rm.uniform(0.25, 0.45)) * (1 if rm.random() < 0.5 else -1)                     # angolo della poligonale
    def linea_y(x):
        x = np.asarray(x, float)
        if andamento == "cerchio_irregolare": return -(x ** 2) / (2 * float(REG["raggio_cerchio_m"])) + 0.08 * np.sin(x * 0.7 + FASE)
        if andamento == "poligonale": return np.where(x > 0, x * math.tan(ANG_P), 0.0) + 0.04 * np.sin(x * 0.9 + FASE)
        return 0.05 * np.sin(x * 0.4 + FASE)
    def tg(x):
        d = np.array([1.0, float((linea_y(x + 0.01) - linea_y(x - 0.01)) / 0.02)]); return d / np.linalg.norm(d)
    def nrm_l(x): t = tg(x); return np.array([-t[1], t[0]])
    def quota0(x, y): return PEND * np.sin(np.asarray(x) / LUNGO * 2.2 + FASE) + 0.05 * np.sin(np.asarray(y) * 0.8 + np.asarray(x) * 0.3)
    HT = float(rm.uniform(*REG["terrapieno"]["alto_m"])) if "terrapieno" in parti else 0.0
    LT = float(rm.uniform(*REG["terrapieno"]["largo_m"])); FL = float(rm.uniform(*AG["fossato"]["largo_m"])) if "fossato_davanti" in parti else 0.0
    FP = float(rm.uniform(*AG["fossato"]["profondo_m"])); FB = float(rm.uniform(*AG["fossato"]["bordo_interno_dai_pali_m"]))
    DOPPIA = float(rm.uniform(*REG["doppia"]["distanza_m"])) if tipo == "doppia_con_terra_in_mezzo" else 0.0
    TM = REG["terreno"]                                               # il terreno è una striscia attorno alla linea: la palizzata deve dominarlo
    GX0, GX1 = -LUNGO / 2 - TM["margine_x_m"], LUNGO / 2 + TM["margine_x_m"]; GY0 = -(FB + FL + TM["oltre_fossato_m"]) if FL else -TM["fuori_m"]; GY1 = TM["dentro_m"] + (LT if HT else 0)
    if andamento == "poligonale": GY1 += abs(math.tan(ANG_P)) * LUNGO / 2; GY0 -= 0.5
    if andamento == "cerchio_irregolare": GY0 -= LUNGO ** 2 / 8 / REG["raggio_cerchio_m"]
    D = 0.07; xs_g = np.arange(GX0, GX1 + D / 2, D); ys_g = np.arange(GY0, GY1 + D / 2, D); Xg, Yg = np.meshgrid(xs_g, ys_g, indexing="ij"); sh = Xg.shape
    dy = Yg - linea_y(Xg); Zg = quota0(Xg, Yg)
    def taglio_varco(x): return smooth(VARCO / 2 + 0.9, VARCO / 2 + 0.15, np.abs(np.asarray(x) - XV))   # 1 nel varco: il terrapieno è tagliato, il fosso ha il passaggio di terra
    VM = taglio_varco(Xg)
    # davanti alla porta: ponte di legno sul fosso (lo fa la porta, con le misure del nostro fosso) o passaggio di terra (fosso interrotto)
    cp_ = R.caso("fuori_porta"); FUORI_P = None
    if FL: FUORI_P = "passaggio_di_terra" if cp_.random() < REG["porta"]["passaggio_di_terra"] else str(cp_.choice(["ponte_di_legno_sul_fosso", "ponte_con_tavole_levabili"]))
    PTERRA = (FUORI_P == "passaggio_di_terra")
    if HT:                                                             # terrapieno dentro, con la terra del fossato: dorso tondo, scarpa verso l'interno
        Zg = Zg + HT * smooth(LT * 0.5 + 0.9, LT * 0.15, np.abs(dy - LT * 0.35)) * smooth(-0.6, 0.15, dy) * (1 - VM)
    if FL:                                                             # fossato fuori, a V aperta / fondo stretto
        cy = -(FB + FL / 2); Zg = Zg - FP * np.clip(1 - (np.abs(dy - cy) / (FL / 2)) ** 1.6, 0, 1) * (1 - VM * PTERRA)
    if DOPPIA: Zg = Zg + (H * 0.8) * smooth(DOPPIA / 2 + 0.05, DOPPIA / 2 - 0.05, np.abs(dy - DOPPIA / 2)) * (1 - VM)   # terra fra le due file
    Zg = Zg + 0.12 * smooth(0.35, 0.0, np.abs(dy)) * (tipo != "doppia_con_terra_in_mezzo")          # rinterro della trincea al piede
    if VARCO:                                                          # strada che passa nel varco (terra battuta)
        Zg = Zg - 0.04 * smooth(VARCO / 2 + 0.4, VARCO / 2 - 0.2, np.abs(Xg - XV))
    Zs = gaussian_filter(Zg, 0.8)
    # trama del suolo a lunghezza d'arco lungo y: sulle scarpe (terrapieno, fossato, terra fra le file) i pixel restano quadrati,
    # mentre con la proiezione dall'alto una scarpa ripida prende pochi pixel e la terra si vede stirata a strisce sfocate
    S_c = np.concatenate([np.zeros((sh[0], 1)), np.cumsum(np.sqrt(D ** 2 + np.diff(Zs, axis=1) ** 2), axis=1)], 1); SMAX = float(S_c[:, -1].max())
    SUB = 4; nxi = sh[0] * SUB; nsi = int(round(sh[1] * SUB * SMAX / (GY1 - GY0)))
    xs_i = np.linspace(GX0, GX1, nxi); S_i = np.linspace(0, SMAX, nsi)
    fxi = np.clip((xs_i - GX0) / D, 0, sh[0] - 1.001); i0x = np.floor(fxi).astype(int); axi = fxi - i0x
    S_col = S_c[i0x] * (1 - axi[:, None]) + S_c[i0x + 1] * axi[:, None]
    Yi = np.stack([np.interp(S_i, S_col[k], ys_g[:sh[1]]) for k in range(nxi)]); Xi = np.repeat(xs_i[:, None], nsi, 1)
    dyi = Yi - linea_y(Xi); shi = Xi.shape
    def j_di(x, y):                                                    # riga della trama sotto il punto (x, y)
        fx = np.clip((np.asarray(x, float) - GX0) / D, 0, sh[0] - 1.001); i_ = np.floor(fx).astype(int); a_ = fx - i_
        fy = np.clip((np.asarray(y, float) - GY0) / D, 0, sh[1] - 1.001); j_ = np.floor(fy).astype(int); b_ = fy - j_
        s_ = (S_c[i_, j_] * (1 - b_) + S_c[i_, j_ + 1] * b_) * (1 - a_) + (S_c[i_ + 1, j_] * (1 - b_) + S_c[i_ + 1, j_ + 1] * b_) * a_
        return np.clip((s_ / SMAX * (nsi - 1)).astype(int), 0, nsi - 1)
    def rum2(shp, cella, s):
        z = np.asarray(zoom(np.random.default_rng(s).normal(size=(shp[0] // cella + 3, shp[1] // cella + 3)), cella, order=3)[:shp[0], :shp[1]]); return z / (z.std() + 1e-9)
    n1 = rum2(shi, 24, SEME + 1); n2 = rum2(shi, 5, SEME + 2); n4 = rum2(shi, 2, SEME + 4)
    nudo = smooth(0.6, 0.1, np.abs(dyi)) * 0.7 * smooth(-0.8, 0.6, n2)
    if VARCO: nudo = np.maximum(nudo, smooth(VARCO / 2 + 0.5, VARCO / 2 - 0.3, np.abs(Xi - XV)) * smooth(-1.2, 0.8, n2 + 0.5 * n1))
    if GOMITO:                                                         # la strada gira nel corridoio ed esce dal capo aperto dello schermo
        xa_ = XV - LATO_G * (VARCO / 2 + OVG + 1.2); lo_, hi_ = min(XV, xa_), max(XV, xa_)
        nudo = np.maximum(nudo, smooth(0.15, 0.6, dyi) * smooth(GOM - 0.1, GOM - 0.6, dyi) * smooth(lo_ - 0.3, lo_ + 0.2, Xi) * smooth(hi_ + 0.3, hi_ - 0.2, Xi) * smooth(-1.4, 0.6, n2 + 0.5 * n1))
        nudo = np.maximum(nudo, smooth(1.0, 0.4, np.abs(Xi - xa_)) * smooth(GOM * 0.4, GOM + 0.4, dyi) * smooth(GOM + 2.5, GOM + 1.0, dyi) * smooth(-1.4, 0.6, n2))
    if attorno == "sentiero": nudo = np.maximum(nudo, smooth(0.9, 0.5, np.abs(dyi - (2.2 + LT * 0.7 if HT else 2.0))) * smooth(-1.3, 0.6, n2 + 0.6 * n1))
    if attorno == "campo_spoglio": nudo = np.maximum(nudo, smooth(-4.0, -2.0, -dyi * 0 + (dyi - (-(FB + FL) - 0.6 if FL else -1.2)) * -1) * 0.95)
    if FL: fi = np.clip(1 - (np.abs(dyi + FB + FL / 2) / (FL / 2)) ** 1.6, 0, 1) * (1 - taglio_varco(Xi) * PTERRA); nudo = np.maximum(nudo, smooth(0.2, 0.7, fi) * 0.8)
    if HT: nudo = np.maximum(nudo, smooth(0.6, 1.0, n1 * 0.5 + 0.6) * smooth(-0.3, 0.3, dyi) * smooth(LT + 0.5, LT - 0.3, dyi) * 0.6)    # terra smossa del terrapieno
    erba_c, terra_c = np.array(RC["tinte"]["erba"]), np.array(RC["tinte"]["terra"])
    COLI = lin(erba_c)[None, None] * (1 + 0.14 * n1[..., None] + 0.1 * n2[..., None])
    TERRAI = lin(terra_c)[None, None] * (1 + 0.15 * n2[..., None] + 0.12 * n1[..., None]) * (1 - 0.35 * smooth(0.6, 1.8, -n2)[..., None])
    if attorno == "campo_spoglio": TERRAI = TERRAI * (1 + 0.25 * np.sin(Xi * 9 + n2)[..., None] * smooth(-1.0, -2.0, dyi)[..., None])   # solchi d'aratura
    COLI = COLI * (1 - nudo[..., None]) + TERRAI * nudo[..., None]
    if FL: COLI = COLI * (1 - 0.55 * smooth(0.5, 0.9, fi)[..., None]) + lin([0.2, 0.19, 0.14])[None, None] * (0.55 * smooth(0.5, 0.9, fi))[..., None]
    HI = 0.12 * n4 + 0.06 * n2
    def zq(x, y):
        fx = np.clip((np.asarray(x, float) - GX0) / D, 0, sh[0] - 1.001); fy = np.clip((np.asarray(y, float) - GY0) / D, 0, sh[1] - 1.001)
        i0, j0 = np.floor(fx).astype(int), np.floor(fy).astype(int); a, b = fx - i0, fy - j0
        return Zs[i0, j0] * (1 - a) * (1 - b) + Zs[i0 + 1, j0] * a * (1 - b) + Zs[i0, j0 + 1] * (1 - a) * b + Zs[i0 + 1, j0 + 1] * a * b
    def punto(x, dyo=0.0, h=0.0):
        nl = nrm_l(x); xx = x + dyo * nl[0]; y = float(linea_y(x)) + dyo * nl[1]; return np.array([xx, y, float(zq(xx, y)) + h])
    nu, nv = sh; idx = np.arange(nu * nv).reshape(nu, nv)
    Fq = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
    Vt = np.stack([Xg, Yg, Zs], -1).reshape(-1, 3); Ut = np.stack([(Xg - GX0) / (GX1 - GX0), S_c / SMAX], -1).reshape(-1, 2)
    msu = FR.Maglia("suolo"); msu.aggiungi(Vt, Fq, np.ones((len(Vt), 3)), Ut)
    def mat_suolo():
        m = bpy.data.materials.new("suolo"); m.use_nodes = True; nt = m.node_tree; p = nt.nodes["Principled BSDF"]; p.inputs["Roughness"].default_value = 0.95
        img = bpy.data.images.new("suolo_c", shi[0], shi[1]); px = np.concatenate([FR.srgb(COLI), np.ones(shi + (1,))], -1).transpose(1, 0, 2)
        img.pixels.foreach_set(px.astype(np.float32).ravel()); img.file_format = "JPEG"; img.pack()
        tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = img; nt.links.new(tx.outputs[0], p.inputs["Base Color"])
        nn = FR.normali(HI.T, 1.2); img2 = bpy.data.images.new("suolo_n", shi[0], shi[1]); img2.colorspace_settings.name = "Non-Color"
        img2.pixels.foreach_set(np.concatenate([nn, np.ones(nn.shape[:2] + (1,))], -1).astype(np.float32).ravel()); img2.file_format = "JPEG"; img2.pack()
        tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = img2; nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 0.5
        nt.links.new(tn.outputs[0], nm.inputs["Color"]); nt.links.new(nm.outputs[0], p.inputs["Normal"]); return m

    # ================================================================ materiali
    NT = RC["trame"]["pixel"]
    LG = mat_({"quercia": "legno-quercia", "castagno": "legno-castagno", "pino_o_abete": "legno-abete"}[legno])
    CO = RC["cortecce"][{"quercia": "quercia", "castagno": "castagno", "pino_o_abete": "abete"}[legno]]
    grigio = FR.lab_srgb(*SUP["legno_aperto"]["V-STA"]["vecchio"]["verso"]["lab"])
    def ingr(c, q): c = np.asarray(c, float); return list(c * (1 - q) + np.array(grigio) * q)
    col_f = {"base": ingr(LG["colori"]["base"], QW), "scuro": ingr(LG["colori"]["vena"], QW), "chiaro": ingr(LG["colori"]["chiaro"], QW)}
    col_n = {"base": list(np.array(LG["colori"]["chiaro"]) * 0.8 + np.array(grigio) * 0.2), "scuro": list(np.array(LG["colori"]["base"]) * 0.8 + np.array(grigio) * 0.2), "chiaro": list(np.array(LG["colori"]["chiaro"]) * 0.7 + 0.25)}
    MAT = {}
    def M(nome):
        if nome in MAT: return MAT[nome]
        s = SEME * 17 + len(MAT)
        if nome == "corteccia": c, h = FR.trama_corteccia(NT, s, {k: ingr(CO[k], QW * 0.35) for k in ("base", "scuro", "chiaro")}, solcata=CO["solcata"]); MAT[nome] = FR.materiale(nome, c, h, 0.9, 5, 1.0)
        elif nome == "corteccia_nuova": c, h = FR.trama_corteccia(NT, s, {k: CO[k] for k in ("base", "scuro", "chiaro")}, solcata=CO["solcata"]); MAT[nome] = FR.materiale(nome, c, h, 0.9, 5, 1.0)
        elif nome == "fibra": c, h = FR.trama_fibra(NT, s, col_f, True); MAT[nome] = FR.materiale(nome, c, h, 0.85, 6, 1.0)
        elif nome == "fibra_nuova": c, h = FR.trama_fibra(NT, s, col_n, False); MAT[nome] = FR.materiale(nome, c, h, 0.75, 4, 0.8)
        elif nome == "tavola": c, h = FR.trama_fibra(NT, s, col_f, False); MAT[nome] = FR.materiale(nome, c, h, 0.8, 5, 0.9)
        elif nome == "testa": c, h = FR.trama_fibra(NT // 2, s, {k: list(np.array(v) * 0.85) for k, v in col_f.items()}, True); MAT[nome] = FR.materiale(nome, c, h, 0.9, 4, 0.8)
        elif nome == "verghe": c, h = FR.trama_corteccia(NT // 2, s, {k: ingr(RC["cortecce"]["nocciolo"][k], QW * 0.3) for k in ("base", "scuro", "chiaro")}, solcata=False); MAT[nome] = FR.materiale(nome, c, h, 0.8, 4, 0.8)
        elif nome == "corda": c, h = FR.trama_fibra(64, s, {"base": [0.62, 0.55, 0.42], "scuro": [0.42, 0.36, 0.27], "chiaro": [0.7, 0.64, 0.5]}, False); MAT[nome] = FR.materiale(nome, c, h, 0.95, 3, 0.6)
        else: MAT[nome] = FR.materiale_vertici(nome, {"ferro": 0.5, "osso": 0.6, "tessuto": 0.9, "acqua": 0.05, "piume": 0.8}.get(nome, 0.8))
        return MAT[nome]
    MG = {}
    def G(nome):
        if nome not in MG: MG[nome] = FR.Maglia(nome)
        return MG[nome]
    def tinta(V, seme, nuovo=False, piede=None):
        f = FR.rumore3(V, 1.3, 4, seme); c = np.ones((len(V), 3)) * (0.92 + 0.1 * f)[:, None]
        z0 = piede if piede is not None else V[:, 2].min()
        bag = smooth(0.45, 0.0, V[:, 2] - z0) * (0.45 + 0.35 * VECCHIO); c = c * (1 - bag[:, None]) + np.array([0.42, 0.38, 0.33]) * bag[:, None]
        if not nuovo:
            li = smooth(0.55, 1.0, FR.rumore3(V, 4.5, 5, seme + 2)) * VECCHIO; c = c * (1 - 0.5 * li[:, None]) + np.array([1.35, 1.38, 1.25]) * 0.5 * li[:, None]
            mu = smooth(0.45, 1.0, FR.rumore3(V, 3.0, 4, seme + 3) + 0.9 * smooth(0.8, 0.0, V[:, 2] - z0)) * VECCHIO * 0.8
            c = c * (1 - 0.7 * mu[:, None]) + np.array([0.6, 0.76, 0.36]) * 0.7 * mu[:, None]
        return c
    def metti(V, F, U, info, ml, mt="testa", seme=0, nuovo=False, piede=None):
        C = tinta(V, seme, nuovo, piede); cap = info.get("cap")
        if cap is not None and mt:
            fc = cap[F].mean(1) > 0.5
            if fc.any(): G(mt).aggiungi(V, F[fc], C, U * 2.5); F = F[~fc]
        G(ml).aggiungi(V, F, C, U)
    def palo(p, h, r, seme, punta=True, nuovo=False, inclina=(0, 0), marcio=0.0, spezzato=False, scort=False, infisso=None):
        inf_ = infisso if infisso is not None else float(rr.uniform(*AG["palo"]["infissione_m"])) * 0.5    # sotto terra se ne mostra metà
        base = p - np.array([0, 0, inf_]); cima = p + np.array([inclina[0] * h, inclina[1] * h, h])
        cr = int(rr.integers(2, 6)) if scort and r > 0.07 else 0
        V, F, U, info = FR.palo_tondo(base, cima, r, seme, lati=(32 if cr else 14) if r > 0.08 else 10, quota_piede=inf_, crepe=cr, taglio=("spezzato" if spezzato else "ascia"), punta=(r * float(rr.uniform(2.4, 3.6)) if punta and not spezzato else None),
                                      piede_marcio=marcio, storto=0.012, tile=(0.35, 0.7))
        metti(V, F, U, info, ("fibra_nuova" if nuovo else "fibra") if scort else ("corteccia_nuova" if nuovo else "corteccia"), "fibra_nuova" if nuovo else "testa", seme, nuovo, piede=p[2])
        return cima
    def traversa(a, b, r, seme, nuovo=False):
        V, F, U, info = FR.traversa_spaccata(a, b, r, seme, lati=10, rotazione=rr.uniform(-0.5, 0.5) + math.pi / 2, cedimento=0.004)
        fd = info["dorso"][F].mean(1) > 0.6; fc = info["cap"][F].mean(1) > 0.5; C = tinta(V, seme, nuovo)
        G("corteccia_nuova" if nuovo else "corteccia").aggiungi(V, F[fd & ~fc], C, U); G("fibra_nuova" if nuovo else "fibra").aggiungi(V, F[~fd & ~fc], C * 1.04, U); G("testa").aggiungi(V, F[fc], C, U * 2)
    def asse(c0, lungo, largo, sp, seme, asse_, ldir, punta="piatta", nuovo=False):
        V, F, U, info = FR.asse_legno(c0, lungo, largo, sp, seme, asse=asse_, larghezza_dir=ldir, punta=punta, passo=0.04, nl=3, ns=2)
        metti(V, F, U, info, "fibra_nuova" if nuovo else "tavola", "testa", seme, nuovo)
    def legatura(c, r, seme, asse_=(0, 0, 1), giri=3, corda=True):
        A = np.asarray(asse_, float); A /= np.linalg.norm(A); u = np.cross(A, [0.3, 1, 0.1]); u /= np.linalg.norm(u); w = np.cross(A, u)
        t = np.linspace(0, giri * 2 * math.pi, 30 * giri)
        P = np.asarray(c)[None] + np.cos(t)[:, None] * u[None] * r[0] + np.sin(t)[:, None] * w[None] * r[1] + A[None] * (t / (2 * math.pi) * 0.024)[:, None]
        V, F, U, info = FR.verga(P, 0.008, 0.007, seme, lati=5); G("corda" if corda else "verghe").aggiungi(V, F, np.ones((len(V), 3)), U)

    # ================================================================ i pali (struttura minima: la fila di pali affiancati con i correnti dietro)
    X0, X1 = -LUNGO / 2, LUNGO / 2
    tratti = [(X0, XV - VARCO / 2 - 0.2, 0.0), (XV + VARCO / 2 + 0.2, X1, 0.0)]
    if GOMITO: tratti.append((XV - VARCO / 2 - OVG, XV + VARCO / 2 + OVG, GOM))   # schermo dietro il varco
    marci = "pali_marci_o_mancanti" in addosso; ratt = "rattoppi_di_pali_chiari" in addosso
    lato_d = 1 if XV < 0 else -1
    BUCO = None
    if marci: b0 = XV + lato_d * (VARCO / 2 + float(rm.uniform(1.2, 2.5))); BUCO = (min(b0, b0 + lato_d * float(rm.uniform(0.6, 1.4))), max(b0, b0 + lato_d * float(rm.uniform(0.6, 1.4))))
    RATT = None
    if ratt: r0 = XV + lato_d * (VARCO / 2 + float(rm.uniform(3.2, 4.2))); RATT = (min(r0, r0 + lato_d * float(rm.uniform(0.8, 1.6))), max(r0, r0 + lato_d * float(rm.uniform(0.8, 1.6))))
    def dentro(x, t): return t is not None and t[0] <= x <= t[1]
    FERI = []
    if "feritoie" in parti:
        for x_ in np.arange(X0 + 1.0, X1 - 0.5, float(rm.uniform(*REG["feritoie"]["ogni_m"]))):
            if abs(x_ - XV) > VARCO / 2 + 0.6 and not dentro(x_, BUCO) and not dentro(x_, RATT): FERI.append(x_)
    CIME = []; righe_pali = [0.0] + ([DOPPIA] if DOPPIA else [])
    def fila(dyo, alto, r_m, seme0, punta=True, solo_linea=False):
        for a, b, off in tratti:
            if solo_linea and off: continue
            x = a; k = 0
            while x < b - r_m * 0.8:
                r_ = r_m * float(rr.uniform(0.82, 1.15)) / 2; xc = x + r_
                s_ = seme0 + k + int((a + 50) * 10); nuovo = dentro(xc, RATT); scort = False
                p = punto(xc, dyo + off + rr.normal(0, 0.012))
                h = alto + rr.normal(0, 0.09)
                if nuovo: r_ *= float(rr.uniform(0.7, 0.9)); h += rr.normal(0, 0.15)                 # pali di rattoppo: chiari, più sottili, irregolari
                if dentro(xc, BUCO) and dyo == 0 and off == 0:
                    c_ = rr.random()
                    if c_ < 0.45: x += 2 * r_ + 0.01; k += 1; continue                                # mancante: resta il buco nella trincea
                    if c_ < 0.75:                                                                     # moncone marcio a filo del terreno
                        palo(p, float(rr.uniform(0.15, 0.6)), r_, s_, punta=False, marcio=1.0, spezzato=True); x += 2 * r_ + 0.01; k += 1; continue
                    palo(p, h, r_, s_, punta=True, marcio=0.9, inclina=(rr.normal(0, 0.05), -float(rr.uniform(0.12, 0.3))))  # inclinato verso fuori, piede mangiato
                    x += 2 * r_ + 0.01; k += 1; continue
                fe = [f for f in FERI if abs(xc - f) < r_ * 1.2] if dyo == 0 and off == 0 else []
                if fe:
                    FERI.remove(fe[0])                                                                                # feritoia: fessura verticale fra due pali, chiusa dietro
                    zf = float(rr.uniform(*REG["feritoie"]["quota_m"])); lf = float(rr.uniform(*REG["feritoie"]["alta_m"]))   # da una tavola sopra e una sotto
                    gap = float(rr.uniform(*REG["feritoie"]["larga_m"])); xg = x - gap / 2; n_ = nrm_l(xg); t_ = tg(xg)
                    pb = punto(xg, r_ + 0.03)
                    asse(pb + np.array([0, 0, -0.05]), zf + 0.05, gap + 0.2, 0.04, s_ + 11, (0, 0, 1), (t_[0], t_[1], 0))
                    asse(pb + np.array([0, 0, zf + lf]), h - zf - lf - 0.35, gap + 0.2, 0.04, s_ + 12, (0, 0, 1), (t_[0], t_[1], 0))
                    x += gap; xc += gap; p = punto(xc, dyo + off + rr.normal(0, 0.012))
                    cima = palo(p, h, r_, s_, punta=punta, scort=rr.random() < REG["scortecciati"])
                else:
                    m_ = 0.25 * VECCHIO * (rr.random() < 0.4)
                    cima = palo(p, h, r_, s_, punta=punta, nuovo=nuovo, marcio=m_, scort=rr.random() < REG["scortecciati"],
                                inclina=(rr.normal(0, 0.008), rr.normal(0, 0.008 + 0.02 * VECCHIO)))
                    if k % 3 == 0: CIME.append(cima)
                if nuovo and dyo == 0 and off == 0 and rr.random() < 0.6: legatura(p + np.array([0, 0, alto * 0.62]) + np.array([0, 0.02, 0]), (r_ * 1.25, r_ * 1.4), s_ + 3)
                x += 2 * r_ + float(rr.uniform(*REG["fessura_m"])); k += 1

    if tipo == "graticcio_su_terrapieno":
        # graticcio di verghe su paletti in cima al terrapieno: sopra la terra del fossato (canonico altomedievale)
        rv = 0.011; passo_r = 0.026
        for a, b, off in tratti:
            pal = np.linspace(a + 0.05, b - 0.05, max(2, int((b - a) / 0.5) + 1))
            for k, x in enumerate(pal):
                p = punto(x, off); cima = palo(p, H + 0.12 + rr.normal(0, 0.04), float(rr.uniform(0.035, 0.05)), SEME * 30 + k + int((a + 50) * 10), punta=True, infisso=0.4)
                if k % 4 == 0: CIME.append(cima)
            for j, hz in enumerate(np.arange(0.1, H, passo_r)):
                x = a + rr.uniform(-0.2, 0.1)
                while x < b - 0.05:
                    Lr = float(rr.uniform(1.6, 3.0)); xs_ = np.arange(max(x, a + 0.03), min(x + Lr, b - 0.03), 0.05)
                    if len(xs_) < 3: break
                    if BUCO and BUCO[0] < xs_.mean() < BUCO[1] and hz > H * 0.3: x += Lr * 0.9; continue
                    ph = (np.interp(xs_, pal, np.arange(len(pal))) + j) * math.pi
                    P = np.array([punto(float(xx), float(math.cos(p_) * 0.035) + off, hz) for xx, p_ in zip(xs_, ph)])
                    V, F, U, info = FR.verga(P, rv * rr.uniform(1.0, 1.3), rv * 0.55, SEME * 9 + j * 31 + int((x + 50) * 10), lati=5)
                    G("verghe").aggiungi(V, F, np.ones((len(V), 3)) * (0.85 + 0.3 * rr.random()), U); x += Lr * float(rr.uniform(0.75, 0.9))
    else:
        fila(0.0, H, D_P, SEME * 100, punta=True)
        if DOPPIA: fila(DOPPIA, H - float(rr.uniform(0.2, 0.5)), D_P * 0.85, SEME * 200, punta=True, solo_linea=True)
        # correnti dietro i pali (dentro), legati o inchiodati con caviglie: due o tre file
        for a, b, off in tratti:
            for hz in ((0.45, H * 0.62) if H < 3.0 else (0.45, H * 0.45, H * 0.75)):
                xs_ = np.arange(a, b, 3.2)
                for x0 in xs_:
                    x1 = min(x0 + 3.4, b)
                    if x1 - x0 < 0.5: continue
                    if BUCO and (BUCO[0] < x0 < BUCO[1] or BUCO[0] < x1 < BUCO[1]) and hz > 0.5: continue
                    traversa(punto(x0, D_P * 0.5 + 0.06 + off, hz), punto(x1, D_P * 0.5 + 0.06 + off, hz), float(rr.uniform(0.05, 0.07)), SEME * 7 + int((x0 + 50) * 10) + int(hz * 10), nuovo=dentro(0.5 * (x0 + x1), RATT))
        if tipo == "pali_con_camminamento":
            CW = REG["camminamento"]; zc = H - float(rr.uniform(*AG["camminamento"]["piano_sotto_la_punta_m"])); lw = float(rr.uniform(*AG["camminamento"]["largo_m"]))
            R.registro["misure"]["camminamento_quota"] = round(zc, 2); R.registro["misure"]["camminamento_largo"] = round(lw, 2)
            for a, b, off in tratti:
                if off: continue                                       # niente camminamento sullo schermo del gomito
                for k, x in enumerate(np.arange(a + 0.4, b, CW["passo_ritti_m"])):
                    p = punto(x, D_P / 2 + lw + 0.05); palo(p, zc + 0.05, 0.075, SEME * 40 + k + int((a + 50) * 10), punta=False, infisso=0.5)   # ritti dentro
                    traversa(punto(x, D_P / 2 + 0.02, zc - 0.06), punto(x, D_P / 2 + lw + 0.14, zc - 0.06), 0.06, SEME * 41 + k)   # trave che entra fra i pali
                xs_ = np.arange(a + 0.05, b - 0.05, CW["asse_m"])                            # piano di tavole messe di traverso
                for k, x in enumerate(xs_):
                    p = punto(x, D_P / 2 + 0.03, zc); n_ = nrm_l(x); t_ = tg(x)
                    asse(p, lw + 0.05, CW["asse_m"] * 0.95, 0.04, SEME * 43 + k, (n_[0], n_[1], 0), (t_[0], t_[1], 0), nuovo=dentro(x, RATT))
            for s_ in range(2):                                        # scala a pioli appoggiata
                xl = XV + lato_d * (VARCO / 2 + 1.6); base = punto(xl, D_P / 2 + lw + 1.3); top = punto(xl, D_P / 2 + lw + 0.05, zc)
                for q in (-0.22, 0.22):
                    t_ = np.array([*tg(xl), 0]); traversa(base + t_ * q, top + t_ * q + np.array([0, 0, 0.6]), 0.035, SEME * 50 + int(q * 10))
                for k, f in enumerate(np.linspace(0.12, 0.9, 6)):
                    pp = base + (top + np.array([0, 0, 0.6]) - base) * f; t_ = np.array([*tg(xl), 0]); traversa(pp - t_ * 0.26, pp + t_ * 0.26, 0.022, SEME * 51 + k)
                break
    if GOMITO:                                                         # ritorno: pali di traverso che chiudono il corridoio da un lato
        xr = XV + LATO_G * (VARCO / 2 + OVG); yy = D_P * 0.6; k = 0; hr = (H + 0.12) if tipo == "graticcio_su_terrapieno" else H
        rm_ = float(rr.uniform(0.035, 0.05)) * 2 if tipo == "graticcio_su_terrapieno" else D_P
        while yy < GOM - rm_ * 0.5:
            r_ = rm_ * float(rr.uniform(0.82, 1.15)) / 2
            palo(punto(xr, yy + r_), hr + rr.normal(0, 0.09), r_, SEME * 300 + k, punta=True, scort=rr.random() < REG["scortecciati"])
            yy += 2 * r_ + float(rr.uniform(*REG["fessura_m"])); k += 1
        tr_ = np.array([-LATO_G * (rm_ * 0.5 + 0.06), 0.0])          # correnti sul lato del corridoio
        for hz in (0.45, hr * 0.62):
            pa, pb = punto(xr, D_P * 0.6, hz), punto(xr, GOM, hz); pa[:2] += tr_; pb[:2] += tr_
            traversa(pa, pb, 0.055, SEME * 301 + int(hz * 10))
        R.registro["misure"]["gomito"] = {"corridoio_m": round(GOM, 2), "sormonto_m": round(OVG, 2), "ritorno_x": round(xr, 2)}
    # stipiti del varco: due pali grossi più alti dove la porta si aggancia (la porta è un pezzo a sé)
    PORTA_ESTERNA = bool(_sc.get("porta_esterna"))                    # la scena mette la porta della palizzata (thread delle difese)
    PORTA_QUI = (not PORTA_ESTERNA) and bool(REG["porta"]["dal_generatore"]) and porta in REG["porta"]["tipo_della_porta"]   # la palizzata la lancia da sé
    PORTA_STATO, PORTA_REG, PORTA_TMP = "costruito altrove", None, os.path.join(OUT, "_porta")
    if FUORI_P: R.registro["misure"]["davanti_alla_porta"] = FUORI_P
    if PORTA_QUI:                                                      # la porta vera, dal suo generatore, nel varco (aggancio di regole/palizzata.json)
        PR_ = REG["porta"]; tipo_p = PR_["tipo_della_porta"][porta]
        if isinstance(tipo_p, list): tipo_p = tipo_p[int(R.caso("tipo_porta").integers(len(tipo_p)))]
        scp = {"tipo": tipo_p, "legno": legno, "stato": STATO}
        if FL: scp["fuori"] = "strada_sterrata" if PTERRA else FUORI_P   # ponte della porta sul nostro fosso (FOSSO) o passaggio di terra
        else: scp["fuori"] = "strada_sterrata"
        if GOMITO or tipo == "pali_con_camminamento": scp["dentro"] = "niente"   # il posto di guardia starebbe nello schermo o sotto il camminamento
        os.makedirs(PORTA_TMP, exist_ok=True)
        env_p = {**os.environ, "SCHEDE": json.dumps(scp), "LUCE": f"{VARCO:.3f}", "PALIZZATA_ACCANTO": "0", "PALIZZATA_ALTA": f"{max(H, REG['porta']['palizzata_alta_min_m']):.3f}", "PALO_D": f"{max(D_P, 0.2):.3f}"}
        if FL: env_p["FOSSO"] = json.dumps({"largo": FL, "profondo": FP, "dai_pali": FB})
        try:
            subprocess.run([sys.executable, os.path.join(QUI, "porta_palizzata.py"), str(SEME + 13), PORTA_TMP], env=env_p, check=True, timeout=1500, capture_output=True)
            PORTA_REG = json.load(open(os.path.join(PORTA_TMP, "porta_palizzata.json"), encoding="utf-8")); PORTA_STATO = "costruito"
        except Exception as e:
            PORTA_STATO = f"non costruito ({type(e).__name__}): restano gli stipiti"; PORTA_QUI = False
            R.avvisi.append("porta della palizzata non costruita: " + type(e).__name__)
    for s_ in (-1, 1):
        if PORTA_ESTERNA or PORTA_QUI: break
        x_ = XV + s_ * (VARCO / 2 + 0.12); p = punto(x_); palo(p, H + 0.5, D_P * 0.75, SEME * 3 + s_ + 10, punta=False, scort=True, infisso=0.6)
    R.registro["misure"]["stipiti_x"] = [round(XV - VARCO / 2 - 0.12, 3), round(XV + VARCO / 2 + 0.12, 3)]

    # ================================================================ torretta di legno su quattro pali, a un capo del tratto
    if "torrette_di_legno" in parti:
        TW = REG["torretta"]; L_t = float(rr.uniform(*TW["lato_m"])); zt = H + float(rr.uniform(*TW["piano_sopra_pali_m"])) - 1.2
        xt = X1 - L_t / 2 - 0.4 if XV < 0 else X0 + L_t / 2 + 0.4
        t_ = np.array([*tg(xt), 0]); n_ = np.array([*nrm_l(xt), 0]); c = punto(xt, L_t / 2 + D_P / 2 + 0.18)
        cant = []
        for sx in (-1, 1):
            for sy in (-1, 1):
                p = c + t_ * sx * L_t / 2 + n_ * sy * L_t / 2; p[2] = zq(p[0], p[1]); cant.append(p)
                palo(p, zt + 1.3 + 1.0, 0.13, SEME * 60 + sx * 3 + sy + 9, punta=False, infisso=0.7)
        for sx in (-1, 1):                                             # crociere fra i pali
            p0 = c + t_ * sx * L_t / 2 - n_ * L_t / 2; p1 = c + t_ * sx * L_t / 2 + n_ * L_t / 2
            traversa(p0 + np.array([0, 0, 0.4]), p1 + np.array([0, 0, zt - 0.3]), 0.06, SEME * 61 + sx); traversa(p1 + np.array([0, 0, 0.4]), p0 + np.array([0, 0, zt - 0.3]), 0.06, SEME * 62 + sx)
        zb = c[2] + zt
        for k, f in enumerate(np.linspace(-L_t / 2 - 0.1, L_t / 2 + 0.1, int((L_t + 0.2) / 0.2))):   # piano di tavole
            asse(c + t_ * f - n_ * (L_t / 2 + 0.12) + np.array([0, 0, zt - c[2] + c[2] - c[2]]) * 0 + np.array([0, 0, zt]), L_t + 0.24, 0.19, 0.045, SEME * 63 + k, n_, t_)
        for sy in (-1, 1):                                             # parapetto di tavole verticali sui quattro lati
            for k, f in enumerate(np.linspace(-L_t / 2, L_t / 2, int(L_t / 0.2) + 1)):
                p = c + t_ * f + n_ * sy * (L_t / 2 + 0.13); p[2] = zb
                asse(p, 1.15, 0.19, 0.035, SEME * 64 + k + sy * 50, (0, 0, 1), t_, punta="piatta")
            for k, f in enumerate(np.linspace(-L_t / 2, L_t / 2, int(L_t / 0.2) + 1)):
                p = c + n_ * f + t_ * sy * (L_t / 2 + 0.13); p[2] = zb
                asse(p, 1.15, 0.19, 0.035, SEME * 65 + k + sy * 50, (0, 0, 1), n_, punta="piatta")
        zr = zb + 2.3                                                  # tetto a quattro falde di scandole
        for k in range(4):
            ang = k * math.pi / 2; dA = math.cos(ang) * t_ + math.sin(ang) * n_; dB = -math.sin(ang) * t_ + math.cos(ang) * n_
            for r_ in range(6):
                f = r_ / 6; w_ = (L_t / 2 + 0.35) * (1 - f)
                for q in np.arange(-w_, w_, 0.12):
                    p0 = c + dA * ((L_t / 2 + 0.35) * (1 - f)) + dB * q; p0[2] = zr + f * 1.1 - 0.05
                    A_ = dA * 0.75 - np.array([0, 0, 0.66]); A_ /= np.linalg.norm(A_)
                    V, F, U, info = FR.asse_legno(p0 - A_ * 0.28, 0.32, 0.11, 0.014, SEME * 66 + k * 100 + r_ * 20 + int((q + 3) * 10), asse=-A_, larghezza_dir=dB, punta="tonda" if rr.random() < 0.5 else "piatta", passo=0.05, nl=2, ns=1)
                    metti(V, F, U, info, "tavola", None, SEME + k + r_)
        for sx in (-1, 1):
            for sy in (-1, 1):
                p = c + t_ * sx * L_t / 2 + n_ * sy * L_t / 2; p[2] = zb; palo(p, 2.3, 0.07, SEME * 67 + sx * 3 + sy + 9, punta=False, infisso=0.0)
        R.registro["misure"]["torretta"] = {"lato": round(L_t, 2), "piano": round(zt, 2)}

    # ================================================================ addosso
    if "frecce_conficcate" in addosso:
        for k in range(int(rr.integers(6, 15))):
            x = float(rr.uniform(X0 + 0.4, X1 - 0.4))
            if abs(x - XV) < VARCO / 2 + 0.3 or dentro(x, BUCO): continue
            p = punto(x, -D_P * 0.45, float(rr.uniform(0.8, H - 0.3))); dirz = np.array([rr.normal(0, 0.15), -1.0, rr.uniform(0.1, 0.45)]); dirz /= np.linalg.norm(dirz)
            P = np.linspace(p + dirz * 0.02, p + dirz * 0.62, 8)
            V, F, U, info = FR.verga(P, 0.0045, 0.0045, SEME + k, lati=5); G("tessuto").aggiungi(V, F, lin([0.55, 0.45, 0.3]) * np.ones((len(V), 3)))
            sd = np.cross(dirz, [0, 0, 1.0]); sd /= np.linalg.norm(sd) + 1e-9; up = np.cross(sd, dirz)
            for q in range(3):                                         # impennaggio: tre piume
                a = q * 2 * math.pi / 3; e = math.cos(a) * sd + math.sin(a) * up; b0 = p + dirz * 0.5; b1 = p + dirz * 0.6
                Vp = np.array([b0, b1, b1 + e * 0.018, b0 + e * 0.012]); G("piume").aggiungi(Vp, np.array([[0, 1, 2, 3]]), lin([0.75, 0.72, 0.65] if q else [0.35, 0.22, 0.15]) * np.ones((4, 3)))
    if "bandiera_o_teschi" in addosso and CIME:
        if rr.random() < 0.5:                                          # teschi infilzati sulle punte (canonico, monito)
            for k, c in enumerate(CIME[1:4]):
                c = np.asarray(c) - np.array([0, 0, 0.06]); col = lin([0.82, 0.78, 0.66])
                Vb, Fb, _ = FR.blocco((0.15, 0.19, 0.16), 5, SEME + k, spigolo=0.8, rumore=0.06, fratture=0); G("osso").aggiungi(Vb + c, Fb, col * np.ones((len(Vb), 3)))
                Vm, Fm, _ = FR.blocco((0.1, 0.09, 0.07), 4, SEME + k + 3, spigolo=0.7, rumore=0.05, fratture=0); G("osso").aggiungi(Vm + c + np.array([0, -0.07, -0.08]), Fm, col * np.ones((len(Vm), 3)))
                for s_ in (-1, 1):
                    Vo, Fo, _ = FR.blocco((0.04, 0.03, 0.035), 3, SEME + s_ + k, spigolo=0.8, rumore=0.05, fratture=0); G("osso").aggiungi(Vo + c + np.array([s_ * 0.035, -0.09, 0.0]), Fo, lin([0.06, 0.05, 0.05]) * np.ones((len(Vo), 3)))
            R.registro["scelte"]["bandiera_o_teschi"] = "teschi"
        else:                                                          # asta con un drappo sulla torretta o sul palo più alto
            c = np.asarray(CIME[len(CIME) // 2]); base = c - np.array([0, 0.25, 1.2]); top = c + np.array([0, -0.25, 1.6])
            V, F, U, info = FR.verga(np.linspace(base, top, 6), 0.025, 0.02, SEME + 99, lati=7); G("tessuto").aggiungi(V, F, lin([0.45, 0.36, 0.25]) * np.ones((len(V), 3)))
            nu_, nv_ = 18, 12; Vd = []
            for i in range(nu_):
                for j in range(nv_):
                    u = i / (nu_ - 1) * 0.9; v = j / (nv_ - 1) * 0.6
                    Vd.append(top - np.array([0, 0, 0.05 + v]) + np.array([u, 0.06 * math.sin(u * 7 + v * 2), -0.08 * u * u]))
            Vd = np.array(Vd); col = lin([[0.55, 0.12, 0.1], [0.15, 0.25, 0.5], [0.8, 0.7, 0.3]][int(rr.integers(3))])
            G("tessuto").aggiungi(Vd, FR.griglia_facce(nu_, nv_, chiuso=False), col * (0.85 + 0.2 * FR.rumore3(Vd, 10, 3, SEME)[:, None]))
            R.registro["scelte"]["bandiera_o_teschi"] = "bandiera"

    # ================================================================ prato a carte
    PR = RC["prato"]; PP = REG["prato_passo_m"]                       # palizzata lunga: prato un po' più rado (il set da 10 deve stare sotto i 32 MB)
    gx, gy = np.meshgrid(np.arange(GX0 + 0.1, GX1 - 0.1, PP), np.arange(GY0 + 0.1, GY1 - 0.1, PP), indexing="ij")
    gx = (gx + rr.uniform(-0.45, 0.45, gx.shape) * PP).ravel(); gy = (gy + rr.uniform(-0.45, 0.45, gy.shape) * PP).ravel()
    ii = np.clip(((gx - GX0) / (GX1 - GX0) * (shi[0] - 1)).astype(int), 0, shi[0] - 1); jj = j_di(gx, gy)
    dyc = np.abs(gy - linea_y(gx)); ok = (rr.random(len(gx)) > nudo[ii, jj] * 1.15) & (dyc > D_P * 0.6)
    if DOPPIA: ok &= ~((gy - linea_y(gx) > 0) & (gy - linea_y(gx) < DOPPIA))
    gx, gy, dyc = gx[ok], gy[ok], dyc[ok]
    alto = rr.uniform(*PR["alta_m"]["falciata"], len(gx)) * (1 + 1.2 * smooth(0.8, 0.05, dyc)) * (0.75 + 0.5 * smooth(-1, 1, n1[ii[ok], jj[ok]]))
    FR.carte_da_tela("prato", FR.tela_erba(SEME + 61, RC["tinte"]["erba_ciuffo"], [0.66, 0.6, 0.4], quota_secco=0.2, fiori=PR["fiori"]), FR.quad_incrociati(gx, gy, zq(gx, gy), alto, PR["largo_m"], SEME + 62))
    R.registro["misure"]["carte_prato"] = int(len(gx) * 2)
    if FL:                                                             # acqua ferma nel fondo del fossato
        xs_a = np.arange(GX0, GX1 + 0.1, 0.25)
        for xs_ in ((xs_a[xs_a < XV - VARCO / 2 - 0.55], xs_a[xs_a > XV + VARCO / 2 + 0.55]) if PTERRA else (xs_a,)):   # due specchi, interrotti dal passaggio di terra
            if len(xs_) < 2: continue
            Vw = []
            for x in xs_:
                y0 = float(linea_y(x)) - FB - FL / 2; zw = float(zq(x, y0)) + FP * 0.25
                for s_ in (-1, 1): Vw.append([x, y0 + s_ * FL * 0.2, zw])
            Vw = np.array(Vw); G("acqua").aggiungi(Vw, FR.griglia_facce(len(xs_), 2, chiuso=False), lin([0.1, 0.12, 0.09]) * np.ones((len(Vw), 3)))

    # ================================================================ scrittura
    msu.scrivi(mat_suolo())
    for nome, m in MG.items(): m.scrivi(M(nome))
    ntri = sum(m.ntri for m in MG.values()) + msu.ntri
    if PORTA_QUI:                                                      # oggetti della porta: al centro del varco, girati sulla tangente della linea
        from mathutils import Matrix
        with bpy.data.libraries.load(os.path.join(PORTA_TMP, "porta_palizzata.blend")) as (src, dst):
            dst.objects = [n for n in src.objects if not any(n.startswith(t) for t in REG["porta"]["togli"])]
        t_p = tg(XV); yv = float(linea_y(XV))
        Mp = Matrix.Translation((XV, yv, float(zq(XV, yv)) + REG["porta"]["quota_m"])) @ Matrix.Rotation(math.atan2(t_p[1], t_p[0]), 4, "Z")
        for o in dst.objects:
            if o is None: continue
            bpy.context.scene.collection.objects.link(o); o.matrix_world = Mp @ o.matrix_basis; o.name = "porta_" + o.name.replace(" ", "_")
            if o.type == "MESH": ntri += len(o.data.polygons)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "palizzata.blend"))
    G_ = REG["variabili"]["gruppi"]
    def voce(nome, valore, stato="costruito", nota=None):
        d_ = {"variabile": G_.get(nome, nome), "valore": valore, "stato": stato if valore not in (None, []) else "non si applica", "valori_non_costruibili": []}
        if nota: d_["nota"] = nota
        return d_
    R.registro["variabili"] = {"tipo": voce("tipo", tipo), "andamento": voce("andamento", andamento), "parti": voce("parti", parti), "addosso": voce("addosso", addosso),
                               "attorno": voce("attorno", attorno), "legno": voce("legno", legno),
                               "porta": voce("porta", porta, PORTA_STATO, "costruita dal generatore della porta (porta_palizzata.py), messa nel varco" if PORTA_REG else
                                             "la porta è un pezzo a sé (porta della palizzata): qui il varco con gli stipiti dove si aggancia")}
    if PORTA_REG: R.registro["porta"] = {"scelte": PORTA_REG.get("regole", {}).get("scelte"), "righe": PORTA_REG.get("righe_pezzo")}
    R.registro["fonti_foto"] = REG.get("fonti_foto", [])
    t_ = lambda s: (s or "").replace("_", " ")
    righe = [f"{t_(tipo)} · {t_(andamento)} · {STATO}", f"pali {D_P * 100:.0f} cm, fuori terra {H:.1f} m · {t_(legno)} · varco {VARCO:.1f} m",
             ", ".join(t_(x) for x in parti + [a for a in addosso if a != "niente"] + [attorno])]
    json.dump({"seme": SEME, "tipo": tipo, "regole": R.registro, "avvisi": list(R.avvisi), "righe_pezzo": righe, "quad": int(ntri),
               "ingombro_m": [GX1 - GX0, GY1 - GY0, H + (3.5 if "torrette_di_legno" in parti else 0.6)]}, open(os.path.join(OUT, "palizzata.json"), "w"), indent=1, ensure_ascii=False, default=float)
    print("PALIZZATA OK", tipo, andamento, porta, parti, addosso, attorno, legno, STATO, round(H, 2), round(D_P, 3), "quad", ntri)
