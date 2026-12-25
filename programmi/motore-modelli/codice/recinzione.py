# Recinzione: un tratto di chiusura fra due campi, attorno all'orto o al cortile (ambienti del villaggio medievale).
# Uso a sé:  python3 recinzione.py SEME CARTELLA      (SCHEDE='{"tipo":"muretto_a_secco","aperture":"scavalco_a_scalini"}')
#   -> CARTELLA/recinzione.blend + recinzione.json (registro: scelte, misure, variabili con stato, righe dell'etichetta)
# Rifatta il 25/12 (thread «recinzioni e strade») dopo il giudizio di Nico sulla bozza: «la semplificazione non è accettabile».
# Livello di riferimento: sedia v1, angolo, porte e camini. Ogni parte è scolpita (forme/recinzione.py): pali con corteccia e
# taglio d'ascia, traverse spaccate, stecche con chiodi, verghe intrecciate su e giù, sassi a facce di frattura, foglie vere.
# Difetti presi da casi reali (Nico 25/12: «cerca una foto da cui prendere esempio di un caso reale»):
#  - muretto crollato: Wikimedia Commons «Collapsed dry stone wall - geograph.org.uk - 6680622» (CC BY-SA 2.0): il crollo
#    è una sella a V/U larga 1,5-2,5 m che scende a 1/3-1/2 dell'altezza, con gli orli a gradini; pochi sassi (4-12) rotolati
#    per lo più da un lato entro ~1,5 m, mezzo affondati nell'erba; il varco chiuso alla buona con un cancello legato con lo
#    spago -> qui un graticcio mobile legato con la corda (il rattoppo medievale dello stesso caso).
# Struttura minima nel codice: la linea che corre sul terreno, gli elementi che la tengono, l'apertura; più dettagli, ciò che sta
# addosso e attorno. Frequenze, «sposta» e coerenze dalla scheda ricerca-reale/schede-variabili/recinzione.json; misure per tipo,
# cortecce e tinte in regole/recinzione.json; grigio del legno all'aperto da ricerca-reale/usura/superfici-villaggio.json.
# La linea corre lungo x, si guarda da y<0.
import math, os, sys, json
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
    R = RegoleSchede("recinzione", SEME, lusso=_sc.get("lusso"))
    SC = R._scelte; REG = json.load(open(os.path.join(CARTELLA_REGOLE, "recinzione.json"), encoding="utf-8"))
    sv = json.load(open(os.path.join(RICERCA, "schede-variabili", "recinzione.json"), encoding="utf-8"))
    SUP = json.load(open(FR.USURA, encoding="utf-8"))["materiali"]
    CM = sv.get("caso_medio", "")
    STATO = (R.usate.get("stato") or {}).get("id", "stato.usato").split(".")[-1]
    if "stato" in SC: STATO = SC["stato"].split(".")[-1]
    contesto = {"V-LUS": R.scale.get("V-LUS"), "V-REG": SC.get("regione", "centro_europea"), "V-EPO": "basso_medioevo", "V-STG": SC.get("stagione", "estate"),
                "V-MES": SC.get("mestiere", "casa"), "V-INS": "villaggio", "V-CLI": SC.get("clima"), "V-DIS": None, "V-RIP": None,
                "V-STA": STATO, "V-ABB": None}
    rr = np.random.default_rng(SEME + 3)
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
        fq = freq(sez, vid); ids = [k for k in fq if ammessi is None or k in ammessi] or list(ammessi or fq)
        p = np.array([max(fq.get(k, 0.0), 1e-6) for k in ids]); return ids[int(R.caso(nome).choice(len(ids), p=p / p.sum()))]
    def estrai_molti(nome, sez, vid, ammessi=None, vuoto="niente"):
        if nome in SC: return SC[nome] if isinstance(SC[nome], list) else [SC[nome]]
        primo = estrai(nome, sez, vid, ammessi); out = [primo]
        if primo == vuoto: return out
        fq = freq(sez, vid); rc = R.caso(nome + "_altri")
        for k, f in fq.items():
            if k not in out and k != vuoto and (ammessi is None or k in ammessi) and rc.random() < f * 0.5: out.append(k)
        return out

    # ================================================================ scelte con le coerenze della scheda
    chiude = estrai("chiude", "forma_base", "cosa_chiude")
    tipo_ok = ["vimini_intrecciato", "siepe_viva", "muretto_a_secco", "steccato_a_tavole"] if chiude == "orto" else None   # orto: chiuso fitto
    tipo = estrai("tipo", "forma_base", "tipo", ammessi=tipo_ok)
    and_ok = ["a_zig_zag"] if tipo == "a_zig_zag_di_tronchi" else ["dritto", "che_segue_il_terreno", "curvo_attorno_al_campo"]
    if tipo == "muro_di_cinta_intonacato": and_ok = ["dritto", "che_segue_il_terreno"]
    andamento = estrai("andamento", "forma_base", "andamento", ammessi=and_ok)
    LEGNO_T = tipo in ("vimini_intrecciato", "staccionata_a_pali_e_traverse", "steccato_a_tavole", "palizzata_a_pali_appuntiti", "a_zig_zag_di_tronchi")
    mat_ok = {"vimini_intrecciato": ["nocciolo_o_salice"], "muretto_a_secco": ["pietra_locale"], "muro_di_cinta_intonacato": ["pietra_locale", "mattone"],
              "siepe_viva": [], "argine_con_fosso": []}.get(tipo, ["castagno_o_quercia", "abete"])
    materia = estrai("materia", "materiali_finitura_decoro", "materiale", ammessi=mat_ok) if mat_ok else None
    fin_ok = ["grezzo", "scortecciato", "dipinto_o_imbiancato"] if LEGNO_T and tipo != "vimini_intrecciato" else (["grezzo", "dipinto_o_imbiancato"] if tipo == "muro_di_cinta_intonacato" else ["grezzo"])
    rifinitura = estrai("rifinitura", "materiali_finitura_decoro", "finitura", ammessi=fin_ok)
    ap_ok = ["nessuna", "varco_aperto", "cancello_di_pali", "cancello_a_tavole"]
    if tipo in ("muretto_a_secco", "muro_di_cinta_intonacato", "staccionata_a_pali_e_traverse", "argine_con_fosso"): ap_ok += ["scavalco_a_scalini"]
    if tipo in ("muretto_a_secco", "muro_di_cinta_intonacato", "steccato_a_tavole", "palizzata_a_pali_appuntiti"): ap_ok += ["portone_coperto"]
    if tipo in ("muretto_a_secco", "muro_di_cinta_intonacato"): ap_ok += ["passaggio_a_buca_per_le_pecore"]
    if tipo in ("steccato_a_tavole", "muro_di_cinta_intonacato", "palizzata_a_pali_appuntiti"): ap_ok = [a for a in ap_ok if a != "cancello_di_pali"]      # mai più povero
    if tipo == "a_zig_zag_di_tronchi": ap_ok = ["nessuna", "varco_aperto"]
    if tipo == "argine_con_fosso": ap_ok = ["nessuna", "varco_aperto", "cancello_di_pali", "scavalco_a_scalini"]
    aperture = estrai("aperture", "struttura", "aperture", ammessi=ap_ok)
    det_ok = ["tratto_rattoppato", "tratto_caduto"] + (["pali_storti", "legacci_di_vimini_o_corda"] if LEGNO_T else []) + (["copertina_di_pietre_a_coltello"] if tipo == "muretto_a_secco" else [])
    if tipo == "argine_con_fosso": det_ok = []
    dettagli = (SC["dettagli"] if isinstance(SC.get("dettagli"), list) else [SC["dettagli"]]) if "dettagli" in SC else \
        [k for k, f in freq("struttura", "dettagli").items() if k in det_ok and R.caso("det_" + k).random() < f]
    dettagli = [d for d in dettagli if d in det_ok]
    add_ok = ["niente", "rovi_e_ortiche", "panni_o_pelli_stese", "muschio_e_licheni", "zucche_o_rampicanti", "teschio_o_amuleto", "neve"] + (["fiori_della_siepe"] if tipo in ("siepe_viva", "argine_con_fosso") else [])
    if tipo == "siepe_viva": add_ok = [a for a in add_ok if a not in ("muschio_e_licheni", "teschio_o_amuleto")]
    addosso = estrai_molti("addosso", "sopra_addosso", "addosso", ammessi=add_ok)
    att_ok = ["erba_alta", "sentiero", "fosso", "alberi_in_filare", "bestie", "orto"]
    if tipo == "argine_con_fosso": att_ok.remove("fosso")
    attorno = estrai("attorno", "attorno", "lungo", ammessi=att_ok)
    NEVE = "neve" in addosso
    if NEVE:
        contesto["V-STG"] = "inverno"
        addosso = [a for a in addosso if a not in ("fiori_della_siepe", "zucche_o_rampicanti")]

    # ================================================================ misure
    rm = R.caso("misure_rec"); MT = REG["misure_per_tipo"][tipo]
    H = float(rm.uniform(*MT["alta"])); PASSO = float(rm.uniform(*MT.get("passo", [1.0, 1.0])))
    if chiude == "recinto_bestie": H = max(H, 1.1)
    LUNGO = float(rm.uniform(*REG["tratto_lungo_m"]))
    VARCO = REG["luce_apertura_m"][aperture]; VARCO = float(rm.uniform(*VARCO)) if isinstance(VARCO, list) else float(VARCO)
    XV = float(rm.uniform(-0.18, 0.18) * LUNGO)                     # centro dell'apertura
    R.registro["scelte"].update({"tipo": tipo, "andamento": andamento, "aperture": aperture, "dettagli": dettagli, "addosso": addosso, "attorno": attorno,
                                 "materia": materia, "rifinitura": rifinitura, "chiude": chiude, "stato": STATO})
    R.registro["misure"].update({"altezza": round(H, 2), "passo": round(PASSO, 2), "lungo": round(LUNGO, 1), "luce_apertura": round(VARCO, 2)})
    QW = {"nuovo": 0.0, "usato": 0.7, "vecchio": 1.0, "in_rovina": 1.0}.get(STATO, 0.7)     # USU-L08 legno_aperto: quanto grigio
    VECCHIO = {"nuovo": 0.0, "usato": 0.45, "vecchio": 0.85, "in_rovina": 1.0}.get(STATO, 0.45)
    if "muschio_e_licheni" in addosso: VECCHIO = min(1.0, VECCHIO + 0.35)

    # ================================================================ linea e terreno
    PEND = float(rm.uniform(0.35, 0.7)) if andamento == "che_segue_il_terreno" else float(rm.uniform(0.04, 0.12))
    FASE = float(rm.uniform(0, 6))
    def linea_y(x):
        x = np.asarray(x, float)
        if andamento == "curvo_attorno_al_campo": return 1.4 - 2.8 * (2 * x / LUNGO) ** 2
        return 0.06 * np.sin(x * 0.4 + FASE)
    def quota0(x, y):
        x, y = np.asarray(x, float), np.asarray(y, float)
        return PEND * np.sin(x / LUNGO * 2.4 + FASE) + 0.06 * np.sin(y * 0.9 + x * 0.35 + FASE) + 0.025 * np.sin(x * 2.1 + y * 1.7)
    def tg(x):
        d = np.array([1.0, float((linea_y(x + 0.01) - linea_y(x - 0.01)) / 0.02)]); return d / np.linalg.norm(d)
    def nrm_l(x): t = tg(x); return np.array([-t[1], t[0]])
    GX0, GX1 = -LUNGO / 2 - 1.6, LUNGO / 2 + 1.6
    GY0, GY1 = -3.6, 4.2
    if andamento == "curvo_attorno_al_campo": GY0 = -4.4
    if attorno in ("alberi_in_filare", "orto"): GY1 += 1.0
    D = 0.06; xs_g = np.arange(GX0, GX1 + D / 2, D); ys_g = np.arange(GY0, GY1 + D / 2, D)
    Xg, Yg = np.meshgrid(xs_g, ys_g, indexing="ij"); sh = Xg.shape
    dy = Yg - linea_y(Xg)                                             # distanza (con segno) dalla linea: <0 davanti
    Zg = quota0(Xg, Yg)
    SUB = 4; Xi, Yi = np.meshgrid(np.linspace(GX0, GX1, sh[0] * SUB), np.linspace(GY0, GY1, sh[1] * SUB), indexing="ij"); dyi = Yi - linea_y(Xi); shi = Xi.shape
    erba_c = np.array(REG["tinte"]["erba"]); terra_c = np.array(REG["tinte"]["terra"])
    def rum2(shp, cella, s):
        z = np.asarray(zoom(np.random.default_rng(s).normal(size=(shp[0] // cella + 3, shp[1] // cella + 3)), cella, order=3)[:shp[0], :shp[1]]); return z / (z.std() + 1e-9)
    n1 = rum2(shi, 24, SEME + 1); n2 = rum2(shi, 5, SEME + 2); n3 = rum2(shi, 60, SEME + 9); n4 = rum2(shi, 2, SEME + 4)
    COLI = lin(erba_c)[None, None] * (1 + 0.14 * n1[..., None] + 0.1 * n2[..., None]) * (1 + 0.1 * n3[..., None])
    COLI = COLI * (1 - 0.25 * smooth(0.8, 2.2, -n1)[..., None]) + lin([0.48, 0.48, 0.24])[None, None] * (0.25 * smooth(0.8, 2.2, -n1))[..., None]   # chiazze secche
    HI = 0.12 * n4 + 0.06 * n2                                        # rilievo fine per le normali (grumi di terra, non bolle)
    nudo = smooth(0.45, 0.1, np.abs(dyi)) * 0.45 * smooth(-0.6, 0.8, n2)     # piede della recinzione calpestato
    yf = 1.5; LF = 1.6; PF = 0.45
    if tipo == "argine_con_fosso" or attorno == "fosso":
        yf = 1.5 if tipo == "argine_con_fosso" else 1.7
        LF = float(rm.uniform(*_variabile(sv, "misure", "fosso_di_confine_largo")["campo"])) * 0.6
        LF = min(max(LF, 1.0), 2.4); PF = float(rm.uniform(0.35, 0.6))
        fos = lambda d_: np.exp(-((d_ + yf) / (LF / 2.6)) ** 2)
        Zg = Zg - PF * fos(dy); fi = fos(dyi); nudo = np.maximum(nudo, smooth(0.3, 0.8, fi) * 0.6)
        R.registro["misure"]["fosso_largo"] = round(LF, 2); R.registro["misure"]["fosso_profondo"] = round(PF, 2)
    if tipo == "argine_con_fosso":
        A_H = float(rm.uniform(*_variabile(sv, "misure", "argine_dei_lotti_alto")["campo"])) + 0.25
        Zg = Zg + A_H * smooth(0.95, 0.35, np.abs(dy)); R.registro["misure"]["argine_alto"] = round(A_H, 2)
    if attorno == "sentiero":
        YS = -1.5; LS = float(rm.uniform(*_variabile(sv, "misure", "sentiero_al_cancello")["campo"])) * 0.8
        s_ = lambda d_: smooth(LS / 2 + 0.2, LS / 2 - 0.15, np.abs(d_ - YS)); Zg = Zg - 0.035 * s_(dy)
        si = s_(dyi) * smooth(-1.4, 0.6, n2 + 0.6 * n1); nudo = np.maximum(nudo, si)
        for k in (-1, 1):                                             # due solchi di ruote o di piedi, più bagnati
            so = smooth(0.11, 0.0, np.abs(dyi - YS - k * LS * 0.22)); HI = HI - 0.6 * so * smooth(-0.5, 0.5, n1); nudo = np.maximum(nudo, so)
    if aperture not in ("nessuna", "scavalco_a_scalini", "passaggio_a_buca_per_le_pecore"):     # passaggio consumato attraverso l'apertura
        pa = smooth(VARCO / 2 + 0.25, VARCO / 2 - 0.35, np.abs(Xi - XV)) * smooth(3.2, 1.0, np.abs(dyi)) * smooth(-1.2, 0.9, n2 + 0.5 * n1)
        nudo = np.maximum(nudo, pa)
        Zg = Zg - 0.03 * smooth(VARCO / 2 + 0.2, VARCO / 2 - 0.3, np.abs(Xg - XV)) * smooth(3.0, 1.0, np.abs(dy))
    if attorno == "bestie":                                           # le bestie sono creature a sé: qui le loro tracce (fango calpestato, orme, sterco)
        fb = smooth(2.6, 0.3, np.abs(dyi - 1.2)) * smooth(-0.9, 0.7, n1 + 0.4 * n2)
        if aperture != "nessuna": fb = np.maximum(fb, smooth(2.0, 0.2, np.hypot(Xi - XV, dyi - 0.8)))
        nudo = np.maximum(nudo, fb)
        orme = (np.sin(Xi * 19 + n2 * 2.5) * np.sin(Yi * 17 + n1 * 2.5) > 0.82) * fb
        HI = HI - 1.2 * orme
    if attorno == "orto":
        o_ = lambda d_, x_: ((d_ > 1.2) & (d_ < 4.0) & ((((x_ - GX0) % 1.5)) < 1.05)).astype(float)
        Zg = Zg + 0.12 * gaussian_filter(o_(dy, Xg), 1.0); oi = gaussian_filter(o_(dyi, Xi), 2.0)
        nudo = np.maximum(nudo, oi); HI = HI + 0.5 * oi * np.sin(Xi * 30)
    TERRAI = lin(terra_c)[None, None] * (1 + 0.15 * n2[..., None] + 0.12 * n1[..., None])
    TERRAI = TERRAI * (1 - 0.35 * smooth(0.6, 1.8, -n2)[..., None])
    COLI = COLI * (1 - nudo[..., None]) + TERRAI * nudo[..., None]
    if attorno == "bestie":
        COLI = COLI * (1 - 0.5 * fb[..., None]) + lin([0.26, 0.21, 0.15])[None, None] * (0.5 * fb)[..., None]
    if tipo == "argine_con_fosso" or attorno == "fosso":
        COLI = COLI * (1 - 0.6 * smooth(0.4, 0.8, fi)[..., None]) + lin([0.22, 0.2, 0.15])[None, None] * (0.6 * smooth(0.4, 0.8, fi))[..., None]
    if NEVE:
        nv_ = smooth(-0.9, -0.2, n1 + 0.3 * n2) * (1 - 0.6 * nudo)
        nv_ = 1 - (1 - nv_) * 0.25                                     # la neve copre quasi tutto, l'erba spunta a chiazze
        COLI = COLI * (1 - nv_[..., None]) + lin([0.9, 0.92, 0.96])[None, None] * nv_[..., None]; HI = HI * (1 - 0.7 * nv_)
    Zs = gaussian_filter(Zg, 0.8)
    def zq(x, y):
        fx = np.clip((np.asarray(x, float) - GX0) / D, 0, sh[0] - 1.001); fy = np.clip((np.asarray(y, float) - GY0) / D, 0, sh[1] - 1.001)
        i0, j0 = np.floor(fx).astype(int), np.floor(fy).astype(int); a, b = fx - i0, fy - j0
        return (Zs[i0, j0] * (1 - a) * (1 - b) + Zs[i0 + 1, j0] * a * (1 - b) + Zs[i0, j0 + 1] * (1 - a) * b + Zs[i0 + 1, j0 + 1] * a * b)
    def punto(x, dyo=0.0, h=0.0):
        """Punto sulla linea (x), spostato di dyo lungo la normale, a quota h dal terreno."""
        nl = nrm_l(x); xx = x + dyo * nl[0]; y = float(linea_y(x)) + dyo * nl[1]; return np.array([xx, y, float(zq(xx, y)) + h])
    nu, nv = sh; idx = np.arange(nu * nv).reshape(nu, nv)
    Fq = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
    Vt = np.stack([Xg, Yg, Zs], -1).reshape(-1, 3)
    Ut = np.stack([((Xg - GX0) / (GX1 - GX0)), ((Yg - GY0) / (GY1 - GY0))], -1).reshape(-1, 2)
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

    # ================================================================ materiali delle parti (trame dai dati)
    TR = REG["trame"]; NT = TR["pixel"]
    LEGNI = {"castagno_o_quercia": "legno-castagno" if R.caso("specie").random() < 0.55 else "legno-quercia", "abete": "legno-abete"}
    LG = mat_(LEGNI.get(materia, "legno-castagno")) if LEGNO_T and materia != "nocciolo_o_salice" else mat_("legno-castagno")
    specie = LEGNI.get(materia, "legno-castagno").split("-")[-1] if materia != "nocciolo_o_salice" else "nocciolo"
    CO = REG["cortecce"][specie if specie in REG["cortecce"] else "castagno"]
    grigio = FR.lab_srgb(*SUP["legno_aperto"]["V-STA"]["vecchio"]["verso"]["lab"])          # USU-L08
    def ingrigisci(c, q):
        c = np.asarray(c, float); g = np.array(grigio) * (0.95 + 0.1 * (c.mean() / 0.45 - 1)); return list(c * (1 - q) + g * q)
    col_fibra = {k: ingrigisci(v, QW) for k, v in {"base": LG["colori"]["base"], "scuro": LG["colori"]["vena"], "chiaro": LG["colori"]["chiaro"]}.items()}
    col_nuovo = {"base": LG["colori"]["chiaro"], "scuro": LG["colori"]["base"], "chiaro": list(np.minimum(np.array(LG["colori"]["chiaro"]) * 1.12, 1))}
    col_cort = {k: ingrigisci(v, QW * 0.35) for k, v in CO.items() if k in ("base", "scuro", "chiaro")}
    PIT = mat_(["pietra-calcare-arenaria", "pietra-granito", "pietra-arenaria-bruna", "pietra-gneiss"][int(R.caso("pietra").integers(4))])["tinte"]
    MAT = {}
    def M(nome):
        if nome in MAT: return MAT[nome]
        s = SEME * 13 + len(MAT)
        if nome == "corteccia": c, h = FR.trama_corteccia(NT, s, col_cort, solcata=CO.get("solcata", True)); MAT[nome] = FR.materiale(nome, c, h, 0.9, 5, 1.0)
        elif nome == "corteccia_nuova": c, h = FR.trama_corteccia(NT, s, {k: v for k, v in CO.items() if k in ("base", "scuro", "chiaro")}, solcata=CO.get("solcata", True)); MAT[nome] = FR.materiale(nome, c, h, 0.9, 5, 1.0)
        elif nome == "verghe": c, h = FR.trama_corteccia(NT // 2, s, {k: ingrigisci(v, QW * 0.3) for k, v in REG["cortecce"]["nocciolo"].items() if k in ("base", "scuro", "chiaro")}, solcata=False); MAT[nome] = FR.materiale(nome, c, h, 0.8, 4, 0.8)
        elif nome == "verghe_nuove": c, h = FR.trama_corteccia(NT // 2, s, {k: v for k, v in REG["cortecce"]["nocciolo_fresco"].items() if k in ("base", "scuro", "chiaro")}, solcata=False); MAT[nome] = FR.materiale(nome, c, h, 0.7, 4, 0.8)
        elif nome == "fibra": c, h = FR.trama_fibra(NT, s, col_fibra, True); MAT[nome] = FR.materiale(nome, c, h, 0.85, 6, 1.0)
        elif nome == "fibra_nuova": c, h = FR.trama_fibra(NT, s, col_nuovo, False); MAT[nome] = FR.materiale(nome, c, h, 0.75, 4, 0.8)
        elif nome == "tavola": c, h = FR.trama_fibra(NT, s, col_fibra, False); MAT[nome] = FR.materiale(nome, c, h, 0.8, 5, 0.9)
        elif nome == "testa": c, h = FR.trama_fibra(NT // 2, s, {k: list(np.array(v) * 0.85) for k, v in col_fibra.items()}, True); MAT[nome] = FR.materiale(nome, c, h, 0.9, 4, 0.8)
        elif nome in ("pietra", "pietra_nuova"):
            t = PIT; lic = (0.15 + 0.9 * VECCHIO) if nome == "pietra" else 0.0; mus = 0.25 * VECCHIO if nome == "pietra" else 0.0
            c, h = FR.trama_pietra(NT, s, {"base": t[0], "scuro": list(np.array(t[0]) * 0.62), "chiaro": list(np.minimum(np.array(t[-1]) * 1.15, 1))}, lic, mus)
            MAT[nome] = FR.materiale(nome, c, h, 0.9, 7, 1.0)
        elif nome == "intonaco":
            cc = SUP["intonaco_calce"]["imbiancatura" if rifinitura == "dipinto_o_imbiancato" else "base"]["srgb"]
            if rifinitura == "dipinto_o_imbiancato" and STATO != "nuovo": cc = list(np.array(cc) * 0.55 + np.array(SUP["intonaco_calce"]["base"]["srgb"]) * 0.45)
            c, h = FR.trama_intonaco(NT, s, cc); MAT[nome] = FR.materiale(nome, c, h, 0.95, 5, 0.8)
        elif nome == "coppi":
            t = mat_("terracotta-cotto"); tc = t.get("tinte") or [t["colori"]["base"]]
            c, h = FR.trama_pietra(NT // 2, s, {"base": tc[0], "scuro": list(np.array(tc[0]) * 0.7), "chiaro": list(np.minimum(np.array(tc[0]) * 1.2, 1))}, 0.4 * VECCHIO, 0.2 * VECCHIO)
            MAT[nome] = FR.materiale(nome, c, h, 0.85, 4, 0.8)
        elif nome == "corda": c, h = FR.trama_fibra(64, s, {"base": [0.62, 0.55, 0.42], "scuro": [0.42, 0.36, 0.27], "chiaro": [0.7, 0.64, 0.5]}, False); MAT[nome] = FR.materiale(nome, c, h, 0.95, 3, 0.6)
        else: MAT[nome] = FR.materiale_vertici(nome, {"neve": 0.6, "erba": 0.8, "foglie": 0.65, "ferro": 0.5, "osso": 0.6, "tessuto": 0.9, "acqua": 0.05, "nucleo": 1.0}.get(nome, 0.75))
        return MAT[nome]
    MG = {}
    def G(nome):
        if nome not in MG: MG[nome] = FR.Maglia(nome)
        return MG[nome]

    # ---------------------------------------------------------------- colore dei vertici del legno
    def tinta_legno(V, seme, nuovo=False, dipinto=False, piede=None):
        n = len(V); f = FR.rumore3(V, 1.3, 4, seme); g = FR.rumore3(V, 7.0, 4, seme + 1)
        c = np.ones((n, 3)) * (0.92 + 0.1 * f)[:, None]
        z0 = piede if piede is not None else V[:, 2].min()
        bagnato = smooth(0.32, 0.0, V[:, 2] - z0) * (0.5 + 0.3 * VECCHIO)            # piede umido e scuro (fango che schizza)
        c = c * (1 - bagnato[:, None]) + np.array([0.45, 0.4, 0.36]) * bagnato[:, None]
        if not nuovo:
            lich = smooth(0.55, 1.0, FR.rumore3(V, 4.5, 5, seme + 2)) * VECCHIO                       # licheni grandi chiari
            c = c * (1 - 0.55 * lich[:, None]) + np.array([1.35, 1.38, 1.25]) * 0.55 * lich[:, None]
            mus = smooth(0.45, 1.0, FR.rumore3(V, 3.0, 4, seme + 3) + 0.8 * smooth(0.5, 0.0, V[:, 2] - z0)) * VECCHIO * 0.8
            c = c * (1 - 0.7 * mus[:, None]) + np.array([0.62, 0.78, 0.38]) * 0.7 * mus[:, None]
        if dipinto:                                                    # calce sul legno, scrostata a chiazze dove l'acqua batte
            sc_ = smooth(-0.2, 0.4, g + 0.6 * f - 0.6 * VECCHIO)
            c = c * (1 - 0.85 * sc_[:, None]) + np.array([2.1, 2.05, 1.95]) * 0.85 * sc_[:, None]
        if NEVE and not dipinto:                                       # legno sotto la neve: bagnato dalla neve che si scioglie, molto più scuro
            c = c * REG["neve"]["legno_bagnato"]                       # (foto di staccionate innevate: legno quasi nero sotto il cappello bianco)
        return c
    def metti(V, F, U, info, mat_lato, mat_testa="testa", seme=0, nuovo=False, dipinto=False, piede=None, tinta=None):
        C = tinta if tinta is not None else tinta_legno(V, seme, nuovo=nuovo, dipinto=dipinto, piede=piede)
        cap = info.get("cap")
        if cap is not None and mat_testa:
            fc = cap[F].mean(1) > 0.5
            if fc.any():
                G(mat_testa).aggiungi(V, F[fc], C * (np.array([1.12, 1.08, 1.0]) if nuovo else 1.0), U * 2.5); F = F[~fc]
        G(mat_lato).aggiungi(V, F, C, U)

    # ================================================================ parti ricorrenti
    def neve_su(c, rx, hz, seme, ry=None, ang=0.0):
        V, F, _ = FR.blocco((2 * rx, 2 * (ry or rx), hz * 2), 4, seme, spigolo=0.9, rumore=0.12, fratture=0)
        V[:, 2] = np.maximum(V[:, 2], -hz * 0.2); V = FR.ruota(V, ang) + np.asarray(c)[None]
        G("neve").aggiungi(V, F, lin([0.92, 0.94, 0.98]) * np.ones((len(V), 3)))
    def palo(x, h, r, seme, dyo=0.0, punta=None, nuovo=False, inclina=None, taglio=None, spezzato=False, marcio=0.0, scort=None):
        p = punto(x, dyo); st_ = "pali_storti" in dettagli
        lean = np.array(inclina if inclina is not None else (rr.normal(0, 0.03 if st_ else 0.008), rr.normal(0, 0.03 if st_ else 0.008), 0))
        base = p - np.array([0, 0, 0.35]); cima = p + np.array([0, 0, h]) + lean * h
        sc_ = (rifinitura != "grezzo") if scort is None else scort
        V, F, U, info = FR.palo_tondo(base, cima, r, seme, lati=12 if r > 0.05 else 9, taglio=("spezzato" if spezzato else (taglio or ("ascia" if rr.random() < 0.75 else "segato"))),
                                      punta=punta, piede_marcio=marcio, storto=(0.025 if st_ else 0.008), tile=(0.3, 0.6))
        ml = ("fibra_nuova" if nuovo else "fibra") if sc_ else ("corteccia_nuova" if nuovo else "corteccia")
        metti(V, F, U, info, ml, "fibra_nuova" if nuovo else "testa", seme, nuovo=nuovo, dipinto=(rifinitura == "dipinto_o_imbiancato" and not nuovo), piede=p[2])
        if NEVE and not spezzato and punta is None: neve_su(cima + np.array([0, 0, 0.005]), r * 1.05, r * 0.6, seme)
        return cima
    def traversa(a, b, r, seme, nuovo=False, ced=0.0):
        V, F, U, info = FR.traversa_spaccata(a, b, r, seme, lati=10, rotazione=rr.uniform(-0.6, 0.6) + math.pi / 2, cedimento=ced)
        dorso = info["dorso"]; C = tinta_legno(V, seme, nuovo=nuovo, dipinto=(rifinitura == "dipinto_o_imbiancato" and not nuovo))
        fd = dorso[F].mean(1) > 0.6; fc = info["cap"][F].mean(1) > 0.5
        if rifinitura == "grezzo" and not nuovo: G("corteccia").aggiungi(V, F[fd & ~fc], C, U)     # dorso con la corteccia
        else: G("fibra_nuova" if nuovo else "fibra").aggiungi(V, F[fd & ~fc], C, U)
        G("fibra_nuova" if nuovo else "fibra").aggiungi(V, F[~fd & ~fc], C * 1.04, U)               # facce di spacco
        G("fibra_nuova" if nuovo else "testa").aggiungi(V, F[fc], C, U * 2)
        if NEVE:
            a, b = np.asarray(a, float), np.asarray(b, float); L = np.linalg.norm(b - a); n = max(int(L / 0.05), 3); t = np.linspace(0, 1, n)
            P = a[None] + t[:, None] * (b - a)[None] + np.array([0, 0, r * 0.95]) - np.array([0, 0, 1]) * ced * L * 4 * t[:, None] * (1 - t[:, None])
            dd = (b - a) / L; sd = np.cross(dd, [0, 0, 1.0]); sd /= np.linalg.norm(sd) + 1e-9; th = np.linspace(0, math.pi, 7)
            # cappello di neve: stretto (più stretto del dorso, la neve scivola dai fianchi tondi), sottile, interrotto dove il vento l'ha tolta
            pieno = (np.sin(t * L * 2.3 + seme) + 0.7 * np.sin(t * L * 5.9 + seme * 1.7)) > REG["neve"]["soglia_buchi"]
            rs = r * REG["neve"]["largo_su_r"] * (0.55 + 0.45 * np.abs(np.sin(t * 9 + seme))) * pieno
            Vn = (P[:, None, :] + rs[:, None, None] * (np.cos(th)[None, :, None] * sd[None, None] + REG["neve"]["alto_su_largo"] * np.sin(th)[None, :, None] * np.array([0, 0, 1.0])[None, None])).reshape(-1, 3)
            Fn = FR.griglia_facce(n, 7, chiuso=False)
            G("neve").aggiungi(Vn, Fn, lin([0.92, 0.94, 0.98]) * np.ones((len(Vn), 3)))
    def legaccio(c, r_giro, seme, asse=(0, 0, 1), giri=3):
        """Legatura di vimini o corda: giri attorno a un nodo (palo + traversa)."""
        A = np.asarray(asse, float); A /= np.linalg.norm(A); u = np.cross(A, [0.3, 1, 0.1]); u /= np.linalg.norm(u); w = np.cross(A, u)
        n = 30 * giri; t = np.linspace(0, giri * 2 * math.pi, n)
        P = np.asarray(c)[None] + np.cos(t)[:, None] * u[None] * r_giro[0] + np.sin(t)[:, None] * w[None] * r_giro[1] + A[None] * (t / (2 * math.pi) * 0.022)[:, None]
        V, F, U, info = FR.verga(P, 0.006, 0.005, seme, lati=5)
        if "legacci_di_vimini_o_corda" in dettagli and rr.random() < 0.5: G("corda").aggiungi(V, F, np.ones((len(V), 3)) * (0.85 + 0.15 * VECCHIO), U)
        else: G("verghe").aggiungi(V, F, np.ones((len(V), 3)), U)
    def sasso(c, dim, seme, ang=0.0, nuovo=False, tilt=(0.0, 0.0), n=4, fratture=4, scuro_sotto=True, mat=None):
        V, F, nrm = FR.blocco(dim, n, seme, spigolo=float(rr.uniform(0.1, 0.24)), rumore=0.06, fratture=fratture, piatto=0.5)
        V = FR.ruota(V, ang, tilt[0], tilt[1]) + np.asarray(c)[None]
        N = FR.normali_vertici(V, F); U = FR.uv_box(V, N, 0.55)
        t = np.array(PIT[int(rr.integers(len(PIT)))]) / np.array(PIT[0])
        C = np.ones((len(V), 3)) * t[None] * float(rr.uniform(0.78, 1.18)) * np.array([1 + rr.normal(0, 0.06), 1 + rr.normal(0, 0.04), 1 + rr.normal(0, 0.06)])[None]
        C = C * (0.9 + 0.2 * FR.rumore3(V, 9.0, 3, seme + 5))[:, None]
        zl = V[:, 2] - zq(V[:, 0], V[:, 1])
        if scuro_sotto: C = C * (1 - 0.45 * smooth(0.25, 0.0, zl)[:, None]) + np.array([0.5, 0.48, 0.38]) * (0.45 * smooth(0.25, 0.0, zl))[:, None]
        if not nuovo:
            mus = smooth(0.35, 1.0, np.clip(N[:, 2], 0, 1) * 0.6 + FR.rumore3(V, 3.0, 4, seme) * 0.5) * VECCHIO
            C = C * (1 - 0.6 * mus[:, None]) + np.array([0.62, 0.75, 0.4]) * 0.6 * mus[:, None]
        G(mat or ("pietra_nuova" if nuovo else "pietra")).aggiungi(V, F, C, U)
        if NEVE and not nuovo:
            sel = N[:, 2] > 0.75
            if sel.any() and rr.random() < 0.85:
                cc = V[sel].mean(0); neve_su(np.array([cc[0], cc[1], V[:, 2].max() - 0.01]), dim[0] * 0.4, 0.025, seme, ry=dim[1] * 0.38, ang=ang)
        return V
    def ciuffi(n, y_fn, alto, seme, spighe=False, secco=None, vicino=None):
        """Ciuffi d'erba: y_fn() -> scarto dalla linea; vicino = (x, y) attorno a cui stare."""
        for k in range(n):
            if vicino is not None: x = vicino[0] + rr.normal(0, 0.25); y = vicino[1] + rr.normal(0, 0.25)
            else: x = float(rr.uniform(GX0 + 0.3, GX1 - 0.3)); y = float(linea_y(x)) + float(y_fn())
            c = np.array([x, y, float(zq(x, y)) - 0.01])
            V, F, C = FR.ciuffo_erba(c, alto * rr.uniform(0.6, 1.2), SEME * 1000 + seme + k, fili=int(rr.integers(6, 12)),
                                     colore=REG["tinte"]["erba_ciuffo"], secco=(secco if secco is not None else (0.6 if NEVE else rr.uniform(0, 0.35))), spighe=spighe)
            G("erba").aggiungi(V, F, C)

    # ================================================================ tratti (dove si apre, dove è caduto, dove è rattoppato)
    X0, X1 = -LUNGO / 2, LUNGO / 2
    tratti = [(X0, XV - VARCO / 2), (XV + VARCO / 2, X1)] if VARCO > 0 else [(X0, X1)]
    lato_c = 1 if XV < 0 else -1                                      # i difetti stanno nel tratto più lungo
    caduto = None
    if "tratto_caduto" in dettagli:
        c0_ = XV + lato_c * (VARCO / 2 + 1.0); c1_ = c0_ + lato_c * float(rm.uniform(1.6, 2.4)); caduto = (min(c0_, c1_), max(c0_, c1_))
    rattoppo = None
    if "tratto_rattoppato" in dettagli:
        if caduto is not None and tipo == "muretto_a_secco": rattoppo = caduto            # il varco del crollo chiuso alla buona (foto)
        else:
            a_ = XV + lato_c * (VARCO / 2 + (4.0 if caduto else 1.2)); rattoppo = (min(a_, a_ + lato_c * 1.6), max(a_, a_ + lato_c * 1.6))
            rattoppo = (max(rattoppo[0], X0 + 0.2), min(rattoppo[1], X1 - 0.2))
    def in_tr(x, tr): return tr is not None and tr[0] <= x <= tr[1]
    R.registro["misure"]["tratto_caduto"] = [round(v, 2) for v in caduto] if caduto else None
    R.registro["misure"]["tratto_rattoppato"] = [round(v, 2) for v in rattoppo] if rattoppo else None
    SPOSTA_ALTO = []                                                   # punti in cima (per ciò che sta addosso)
    RAIL_TOP = []                                                      # (a, b) delle traverse più alte (per panni)
    SP = 0.5; Ws = 0.8
    CARTE_SIEPE = []                                                   # carte di fogliame delle siepi (tutte in un oggetto)

    # ================================================================ la recinzione per tipo
    if tipo == "vimini_intrecciato":
        # graticcio intessuto sul posto: paletti, verghe che passano davanti e dietro, cima legata a torciglione
        rv = float(rm.uniform(0.008, 0.012)); passo_r = rv * float(rm.uniform(2.1, 2.5))
        for a, b in tratti:
            if b - a < 0.3: continue
            n_p = max(2, int(round((b - a) / PASSO)) + 1); pal = np.linspace(a + 0.04, b - 0.04, n_p)
            for k, x in enumerate(pal):
                cad = in_tr(x, caduto)
                inc = (rr.normal(0, 0.03), (0.35 if k % 2 == 0 else 0.0) + rr.normal(0, 0.02), 0) if cad else None
                top = palo(x, H + 0.08 + rr.normal(0, 0.03), float(rm.uniform(0.018, 0.028)), SEME * 100 + k + int(a * 10), inclina=inc,
                           scort=False, nuovo=in_tr(x, rattoppo), marcio=(0.6 * VECCHIO if cad else 0))
                SPOSTA_ALTO.append(top)
            righe = np.arange(0.08, H, passo_r)
            sag = np.cumsum(rr.normal(0, 0.004, n_p))                  # le verghe battute non sono a livello
            for j, hz in enumerate(righe):
                x = a + rr.uniform(-0.3, 0.2)
                while x < b - 0.05:
                    Lr = float(rr.uniform(1.4, 2.8)); xa, xb = max(x, a + 0.02), min(x + Lr, b - 0.02)
                    xs_ = np.arange(xa, xb, 0.05)
                    if len(xs_) < 3: break
                    nuovo = in_tr(0.5 * (xa + xb), rattoppo)
                    if caduto and caduto[0] < xs_.mean() < caduto[1] and hz > H * 0.35:     # la parte alta cede per prima
                        x += Lr * 0.9; continue
                    ph = (np.interp(xs_, pal, np.arange(n_p)) + j) * math.pi
                    dd = np.cos(ph) * (rv * 1.6 + 0.018)
                    zz = hz + np.interp(xs_, pal, sag) + 0.003 * np.sin(xs_ * 3 + j)
                    P = np.array([punto(float(xx), float(d_), float(z_)) for xx, d_, z_ in zip(xs_, dd, zz)])
                    V, F, U, info = FR.verga(P, rv * rr.uniform(1.0, 1.25), rv * 0.55, SEME * 7 + j * 31 + int(x * 10), lati=5)
                    c = np.ones((len(V), 3)) * (0.85 + 0.3 * rr.random())
                    if rr.random() < 0.3: c *= np.array([1.08, 0.95, 0.85])   # verghe rossicce di salice
                    G("verghe_nuove" if nuovo else "verghe").aggiungi(V, F, c, U)
                    x += Lr * float(rr.uniform(0.75, 0.92))             # la nuova verga parte sovrapposta alla vecchia
            segs = [(a, b)] if not (caduto and a <= caduto[0] <= b) else [(a, caduto[0]), (caduto[1], b)]
            for sg in segs:                                            # cima: due verghe ritorte
                if sg[1] - sg[0] < 0.4: continue
                p0 = punto(sg[0] + 0.02, 0, righe[-1] + passo_r); p1 = punto(sg[1] - 0.02, 0, righe[-1] + passo_r)
                for (V, F, U, info) in FR.torciglione(p0, p1, rv * 1.3, (sg[1] - sg[0]) / 0.25, SEME + int(sg[0] * 10), fili=2):
                    G("verghe").aggiungi(V, F, np.ones((len(V), 3)) * 0.95, U)
                RAIL_TOP.append((p0, p1))
            if caduto and a <= caduto[0] <= b:                          # verghe cadute a terra davanti
                for k in range(6):
                    x = float(rr.uniform(*caduto)); p = punto(x, -rr.uniform(0.15, 0.6), 0.012)
                    q = p + np.array([rr.uniform(-1, 1), rr.uniform(-0.3, 0.3), 0.0]); q[2] = zq(q[0], q[1]) + 0.012
                    P = np.linspace(p, q, 14) + np.array([0, 0, 0.01]) * np.sin(np.linspace(0, math.pi, 14))[:, None]
                    V, F, U, info = FR.verga(P, rv, rv * 0.5, SEME + 900 + k, lati=5); G("verghe").aggiungi(V, F, np.ones((len(V), 3)) * 0.8, U)

    elif tipo == "staccionata_a_pali_e_traverse":
        # pali e traverse spaccate che entrano nei pali, pietre di rincalzo al piede
        nrail = 2 if H < 1.15 else 3
        for a, b in tratti:
            if b - a < 0.3: continue
            n_p = max(2, int(round((b - a) / PASSO)) + 1); pal = np.linspace(a + 0.06, b - 0.06, n_p)
            rp = float(rm.uniform(0.06, 0.085))
            for k, x in enumerate(pal):
                cad = in_tr(x, caduto) and k % 2 == 1
                SPOSTA_ALTO.append(palo(x, H + 0.12, rp * rr.uniform(0.9, 1.12), SEME * 50 + k + int(a * 10), inclina=((rr.normal(0, 0.04), 0.42, 0) if cad else None),
                                        nuovo=in_tr(x, rattoppo), marcio=(0.8 if cad else 0.25 * VECCHIO)))
                for q in range(int(rr.integers(2, 4))):                 # pietre di rincalzo al piede
                    ang = rr.uniform(0, 6.28); c = punto(x) + np.array([math.cos(ang) * rp * 1.8, math.sin(ang) * rp * 1.8, 0.01])
                    sasso(c, (rr.uniform(0.08, 0.14), rr.uniform(0.07, 0.12), rr.uniform(0.04, 0.07)), SEME * 3 + k * 5 + q, ang=ang, n=3, fratture=2)
            for i in range(nrail):
                hz = H * (0.28 + 0.62 * i / max(nrail - 1, 1))
                for k in range(n_p - 1):
                    x0, x1 = pal[k], pal[k + 1]; nuovo = in_tr(0.5 * (x0 + x1), rattoppo)
                    t0, t1 = tg(x0), tg(x1)
                    a3 = punto(x0, 0.0, hz) - np.array([0.1 * t0[0], 0.1 * t0[1], 0]); b3 = punto(x1, 0.0, hz) + np.array([0.1 * t1[0], 0.1 * t1[1], 0])
                    if caduto and (in_tr(x0, caduto) or in_tr(x1, caduto)) and i >= nrail - 2:
                        if i == nrail - 1:                              # traversa uscita dal foro: un capo a terra
                            bb = np.array([b3[0] - 0.3, b3[1] - 0.45, 0]); bb[2] = zq(bb[0], bb[1]) + 0.05; traversa(a3, bb, 0.05, SEME * 9 + k * 7 + i)
                        else:                                           # spezzata a metà: due monconi
                            mid = 0.5 * (a3 + b3) + np.array([0, -0.05, -0.12])
                            traversa(a3, mid, 0.05, SEME * 9 + k * 7 + i); traversa(b3, mid + np.array([0.05, -0.2, -0.25]), 0.05, SEME * 9 + k * 7 + i + 1)
                        continue
                    traversa(a3, b3, float(rr.uniform(0.04, 0.055)), SEME * 9 + k * 7 + i, nuovo=nuovo, ced=float(rr.uniform(0.004, 0.012)))
                    if i == nrail - 1: RAIL_TOP.append((a3, b3))
                    if "legacci_di_vimini_o_corda" in dettagli or nuovo:     # rattoppo: traversa nuova legata, non incastrata
                        legaccio(punto(x0, 0.0, hz), (rp * 1.15, rp * 1.3), SEME * 11 + k * 3 + i)

    elif tipo == "steccato_a_tavole":
        punta_t = ["lancia", "tonda", "piatta", "smussata"][int(R.caso("punta").choice(4, p=[0.35, 0.2, 0.25, 0.2]))]
        R.registro["scelte"]["punta_stecche"] = punta_t                  # coerenza «un tipo per tratto»
        lw = float(rm.uniform(0.09, 0.14)); gap = float(rm.uniform(0.015, 0.06)); sp = float(rm.uniform(0.018, 0.026))
        for a, b in tratti:
            if b - a < 0.3: continue
            n_p = max(2, int(round((b - a) / 2.0)) + 1); pal = np.linspace(a + 0.05, b - 0.05, n_p)
            for k, x in enumerate(pal): SPOSTA_ALTO.append(palo(x, H * 0.86, float(rm.uniform(0.05, 0.065)), SEME * 60 + k + int(a * 10), nuovo=in_tr(x, rattoppo)))
            zr = (H * 0.22, H * 0.72)
            for hz in zr:
                for k in range(n_p - 1):
                    traversa(punto(pal[k], -0.07, hz) - np.array([0.05, 0, 0]), punto(pal[k + 1], -0.07, hz) + np.array([0.05, 0, 0]), 0.038, SEME * 4 + k + int(hz * 100), nuovo=in_tr(pal[k], rattoppo))
            RAIL_TOP.append((punto(a, -0.07, zr[1]), punto(b, -0.07, zr[1])))
            x = a + 0.04; k = 0
            while x < b - lw / 2:
                ww = lw * rr.uniform(0.85, 1.15); xc = x + ww / 2; nuovo = in_tr(xc, rattoppo)
                hh = H + 0.02 * math.sin(k * 1.3) + rr.normal(0, 0.012); ang = math.atan2(tg(xc)[1], tg(xc)[0])
                cad = caduto is not None and in_tr(xc, caduto)
                manca = cad and rr.random() < 0.5
                pu = punta_t
                if cad and not manca and rr.random() < 0.5: pu = "spezzata"; hh *= rr.uniform(0.5, 0.85)
                if not manca:
                    c0 = punto(xc, -0.1 - sp / 2, -0.05); tilt = rr.normal(0, 0.012) + (0.12 * rr.normal() if cad else 0)
                    A_ = np.array([math.sin(tilt) * math.cos(ang), math.sin(tilt) * math.sin(ang), math.cos(tilt)]); Wd = np.array([math.cos(ang), math.sin(ang), 0])
                    V, F, U, info = FR.asse_legno(c0, hh + 0.05, ww, sp, SEME * 13 + k, asse=A_, larghezza_dir=Wd, punta=pu, passo=0.03, spacco=(0.15 if VECCHIO > 0.6 and rr.random() < 0.3 else 0))
                    metti(V, F, U, info, "fibra_nuova" if nuovo else "tavola", "fibra_nuova" if nuovo else "testa", SEME * 13 + k, nuovo=nuovo,
                          dipinto=(rifinitura == "dipinto_o_imbiancato" and not nuovo), piede=c0[2] + 0.05)
                    for hz in zr:                                          # due chiodi per traversa
                        for s_ in (-1, 1):
                            pc = c0 + A_ * (hz + 0.05) + Wd * s_ * ww * 0.25 + np.array([math.sin(ang), -math.cos(ang), 0]) * (sp / 2 + 0.001)
                            Vc, Fc = FR.chiodo(pc, (math.sin(ang), -math.cos(ang), 0), 0.006, SEME + k * 4 + int(hz * 10))
                            G("ferro").aggiungi(Vc, Fc, lin([0.22, 0.2, 0.19]) * (1 + 0.6 * VECCHIO * np.array([0.9, 0.35, 0.1])))
                    if NEVE and pu not in ("spezzata", "lancia"): neve_su(c0 + A_ * (hh + 0.02), ww * 0.45, 0.02, SEME + k, ry=sp * 0.8, ang=ang)
                x += ww + gap * rr.uniform(0.7, 1.3); k += 1

    elif tipo == "palizzata_a_pali_appuntiti":
        for a, b in tratti:
            x = a + 0.08; k = 0
            while x < b - 0.06:
                r_ = float(rr.uniform(0.065, 0.095)); xc = x + r_
                cad = in_tr(xc, caduto)
                if not (cad and rr.random() < 0.35):
                    top = palo(xc, H + rr.normal(0, 0.07) - (rr.uniform(0.3, 0.9) if cad else 0), r_, SEME * 70 + k, punta=(None if cad else r_ * 3.2),
                               spezzato=cad, nuovo=in_tr(xc, rattoppo), marcio=(0.7 if cad else 0.2 * VECCHIO))
                    if k % 5 == 0: SPOSTA_ALTO.append(top)
                x += 2 * r_ + float(rr.uniform(0.003, 0.02)); k += 1
            for hz in (H * 0.25, H * 0.68):                               # correnti dietro
                if b - a > 0.3: traversa(punto(a, 0.12, hz), punto(b, 0.12, hz), 0.055, SEME * 5 + int(hz * 100))

    elif tipo == "a_zig_zag_di_tronchi":
        # staccionata a serpente: traverse spaccate impilate a zig zag, senza pali infissi; un sasso sotto ogni incrocio (canonico)
        seg = float(rm.uniform(2.4, 3.0)); amp = float(rm.uniform(0.45, 0.7)); n_ = max(2, int(LUNGO / (seg * 0.9)))
        nr = 5 if H > 1.1 else 4
        xs_c = np.linspace(X0, X1, n_ + 1)
        for k in range(n_ + 1):
            c = punto(xs_c[k], amp * (1 if k % 2 else -1)); sasso(c + np.array([0, 0, 0.02]), (0.3, 0.26, 0.14), SEME * 2 + k, n=3)
        for k in range(n_):
            xm = 0.5 * (xs_c[k] + xs_c[k + 1])
            if VARCO and abs(xm - XV) < VARCO / 2: continue
            p0 = punto(xs_c[k], amp * (1 if k % 2 else -1)); p1 = punto(xs_c[k + 1], amp * (1 if (k + 1) % 2 else -1))
            d = (p1 - p0) / np.linalg.norm(p1 - p0)
            for j in range(nr):
                if caduto and in_tr(xm, caduto) and j >= 2:
                    if j == nr - 1:
                        a3 = p0 + np.array([0, 0, 0.14]); b3 = np.array([p1[0] - 0.3, p1[1] - 0.6, 0]); b3[2] = zq(b3[0], b3[1]) + 0.06
                        traversa(a3, b3, 0.065, SEME * 8 + k * 10 + j)
                    continue
                hz = 0.14 + j * 0.2 + (0.1 if k % 2 else 0)
                traversa(p0 - d * 0.3 + np.array([0, 0, hz]), p1 + d * 0.3 + np.array([0, 0, hz]), float(rr.uniform(0.055, 0.075)), SEME * 8 + k * 10 + j, nuovo=in_tr(xm, rattoppo))
            RAIL_TOP.append((p0 + np.array([0, 0, 0.14 + (nr - 1) * 0.2]), p1 + np.array([0, 0, 0.14 + (nr - 1) * 0.2])))
            SPOSTA_ALTO.append(p1 + np.array([0, 0, 0.14 + nr * 0.2]))
        if H > 1.15:                                                     # paletti incrociati agli angoli
            for k in range(1, n_):
                for s_ in (-1, 1):
                    palo(xs_c[k] + s_ * 0.18, H + 0.25, 0.04, SEME * 6 + k * 2 + s_, dyo=amp * (1 if k % 2 else -1), inclina=(-s_ * 0.18, 0, 0), scort=False)

    elif tipo in ("siepe_viva", "argine_con_fosso"):
        Hs = H if tipo == "siepe_viva" else float(rm.uniform(0.6, 1.1)); Ws = float(rm.uniform(0.7, 1.1)) * (Hs / 1.4) ** 0.5
        R.registro["misure"]["siepe_alta"] = round(Hs, 2); R.registro["misure"]["siepe_larga"] = round(Ws, 2)
        fol = ["biancospino"] * 6 + ["nocciolo"] * 2 + ["rovo"]
        dens = REG["siepe"]["foglie_m2"]
        for a, b in tratti:
            Lt = b - a
            if Lt < 0.3: continue
            for k in range(int(Lt / 0.45)):                              # polloni alla base (siepe piegata e tagliata, canonico)
                x = a + (k + rr.uniform(0.2, 0.8)) * 0.45
                if caduto and in_tr(x, caduto) and rr.random() < 0.6: continue
                p = punto(x, rr.normal(0, Ws * 0.12)); ang_ = rr.uniform(-0.6, -0.25) if k % 2 else rr.uniform(0.25, 0.6)
                q = p + np.array([math.sin(ang_) * Hs * 0.5, rr.normal(0, 0.08), Hs * 0.55])
                P = np.linspace(p - np.array([0, 0, 0.1]), q, 12) + np.cumsum(rr.normal(0, 0.012, (12, 3)), 0)
                V, F, U, info = FR.verga(P, rr.uniform(0.02, 0.035), 0.012, SEME * 20 + k, lati=7)
                G("corteccia").aggiungi(V, F, tinta_legno(V, SEME + k) * 0.8, U)
            xs_ = np.arange(a + 0.15, b - 0.15, 0.08)                     # nucleo scuro: fra le foglie si vede l'ombra, non il vuoto
            if len(xs_) > 3:
                P = np.array([punto(float(x), 0, Hs * 0.5) for x in xs_])
                nP = len(P); cap_ = np.minimum(1, np.minimum(np.arange(nP), nP - 1 - np.arange(nP)) / 3.0) ** 0.5     # chiuso e arrotondato in testa
                def sez(i, th): return (0.5 * Ws * 0.8 * (0.15 + 0.85 * cap_[i]) * (1 + 0.12 * math.sin(i * 0.7 + SEME))) * (1 + 0.25 * np.sin(th) ** 2 * (Hs / Ws - 1))
                Vn, Fn, inf = FR.tubo(P, 0.4, 14, sezione=sez)
                Vn = Vn + (FR.rumore3(Vn, 2.5, 3, SEME + 7) * 0.07)[:, None] * np.array([1, 1, 0.7])[None]
                Vn[:, 2] = np.maximum(Vn[:, 2], zq(Vn[:, 0], Vn[:, 1]) - 0.05)
                ci_ = len(Vn); Vn = np.vstack([Vn, P[0], P[-1]]); Fn = np.vstack([Fn, FR.tappo(ci_, np.arange(14)[::-1]), FR.tappo(ci_ + 1, np.arange((nP - 1) * 14, nP * 14))])
                G("nucleo").aggiungi(Vn, Fn, lin([0.07, 0.09, 0.04]) * np.ones((len(Vn), 3)))
            area = Lt * (Hs * 2 + Ws) * 1.1
            # carte di fogliame sulla pelle della siepe: chiudono la massa (le foglie 3D sotto fanno il bordo e la silhouette)
            nc = int(area * REG["siepe"]["carte_m2"]); xc_ = rr.uniform(a + 0.1, b - 0.1, nc); thc = rr.uniform(-0.45, math.pi + 0.45, nc)
            if caduto: kc = ~((xc_ > caduto[0]) & (xc_ < caduto[1]) & (rr.random(nc) < 0.75)); xc_, thc = xc_[kc], thc[kc]
            hxc = Hs * (1 + 0.1 * np.sin(xc_ * 2.3 + SEME) + 0.06 * np.sin(xc_ * 7.1)); exc = Ws * 0.5 * (1 + 0.15 * np.sin(xc_ * 3.1 + 1 + SEME))
            NLc = np.array([nrm_l(float(v)) for v in xc_]); oxc = np.stack([np.cos(thc) * exc, np.sin(thc) * hxc * 0.55], -1) * rr.uniform(0.82, 1.0, (len(xc_), 1))
            pc = np.stack([xc_ + NLc[:, 0] * oxc[:, 0], linea_y(xc_) + NLc[:, 1] * oxc[:, 0], zq(xc_, linea_y(xc_)) + hxc * 0.45 + oxc[:, 1]], -1)
            nc_ = np.c_[NLc[:, 0] * np.cos(thc), NLc[:, 1] * np.cos(thc), np.sin(thc)]
            CARTE_SIEPE.extend(FR.carte_su_superficie(pc, nc_, rr.uniform(*REG["siepe"]["carta_m"], len(pc)), SEME + int(a * 10) + 500))
            nf = int(area * dens)
            x = rr.uniform(a + 0.05, b - 0.05, nf); th = rr.uniform(-0.15, math.pi + 0.15, nf); prof = rr.uniform(0, 0.22, nf) ** 1.5
            keep = np.ones(nf, bool)
            if caduto: keep &= ~((x > caduto[0]) & (x < caduto[1]) & (rr.random(nf) < 0.8))      # varco delle bestie: rado
            x, th, prof = x[keep], th[keep], prof[keep]
            hx = Hs * (1 + 0.1 * np.sin(x * 2.3 + SEME) + 0.06 * np.sin(x * 7.1))
            ex = Ws * 0.5 * (1 + 0.15 * np.sin(x * 3.1 + 1 + SEME))
            ox = (1 - prof)[:, None] * np.stack([np.cos(th) * ex, np.sin(th) * hx * 0.55], -1)
            NL = np.array([nrm_l(float(v)) for v in x]); BY = linea_y(x)
            pts = np.stack([x + NL[:, 0] * ox[:, 0], BY + NL[:, 1] * ox[:, 0], np.zeros(len(x))], -1)
            pts[:, 2] = zq(pts[:, 0] - NL[:, 0] * ox[:, 0], pts[:, 1] - NL[:, 1] * ox[:, 0]) + hx * 0.45 + ox[:, 1]
            pts += FR.rumore3(pts, 2.2, 3, SEME)[:, None] * 0.06 * np.c_[NL, np.full(len(x), 0.6)]
            nrms = np.c_[NL[:, 0] * np.cos(th), NL[:, 1] * np.cos(th), np.sin(th)]
            tipi = rr.choice(len(fol), len(pts))
            for tf in sorted(set(fol)):
                sel = np.array([fol[t] == tf for t in tipi])
                if not sel.any(): continue
                g = {"biancospino": 0.035, "nocciolo": 0.07, "rovo": 0.05}[tf] * rr.uniform(0.75, 1.25, sel.sum())
                pal_ = REG["siepe"]["colori_foglie"] if not NEVE else [[0.82, 0.84, 0.86], [0.88, 0.9, 0.92], [0.3, 0.34, 0.24]]
                V, F, C = FR.foglie(pts[sel], nrms[sel], g, SEME * 31 + len(tf), tipo=tf, colori=pal_)
                dep = np.repeat(prof[sel], 21); C = C * (1 - 0.55 * smooth(0.02, 0.2, dep))[:, None]          # dentro più scure
                if caduto:
                    xv = np.repeat(pts[sel][:, 0], 21); bru = ((xv > caduto[0] - 0.3) & (xv < caduto[1] + 0.3)).astype(float) * 0.6
                    C = C * (1 - bru[:, None]) + lin([0.42, 0.3, 0.16]) * bru[:, None]
                G("foglie").aggiungi(V, F, C)
            if "fiori_della_siepe" in addosso:
                sel = rr.random(len(pts)) < 0.12
                V, F, C = FR.fiori(pts[sel] + nrms[sel] * 0.02, SEME + 77, colore=REG["siepe"]["fiori"], r=0.008); G("foglie").aggiungi(V, F, C)
            if caduto and a <= caduto[0] <= b:                          # rami secchi nudi nel varco
                for k in range(8):
                    p = punto(float(rr.uniform(*caduto)), rr.normal(0, 0.2), 0.05)
                    P = p[None] + np.cumsum(np.r_[[np.zeros(3)], rr.normal([0, 0, 0.08], 0.04, (9, 3))], 0)
                    V, F, U, info = FR.verga(P, 0.012, 0.003, SEME + 400 + k, lati=5); G("corteccia").aggiungi(V, F, tinta_legno(V, k) * 0.7, U)
            SPOSTA_ALTO += [punto(float(x_), 0, Hs) for x_ in np.linspace(a + 0.3, b - 0.3, 4)]
            RAIL_TOP.append((punto(a + 0.3, 0, Hs * 0.95), punto(b - 0.3, 0, Hs * 0.95)))

    elif tipo == "muretto_a_secco":
        SP = float(rm.uniform(*_variabile(sv, "misure", "spessore_muretto")["campo"])); SP = min(SP, H * 0.75 + 0.1)
        R.registro["misure"]["spessore"] = round(SP, 2)
        batter = REG["muretto"]["scarpa"]                                # la faccia rientra salendo
        fondo_c = H * float(R.caso("crollo").uniform(0.3, 0.5))
        def hmax(x):
            if not caduto: return H
            c_ = 0.5 * (caduto[0] + caduto[1]); w_ = 0.5 * (caduto[1] - caduto[0])
            return fondo_c + (H - fondo_c) * smooth(0.25, 1.0, abs(x - c_) / w_) + 0.04 * math.sin(x * 23)
        for a, b in tratti:
            if b - a < 0.2: continue
            for s_ in (-1, 1):                                           # due facce
                z = 0.0; j = 0
                while z < H - 0.08:
                    hc = float(rm.uniform(*REG["muretto"]["filare_h"])) * (1.2 - 0.45 * z / H)
                    off = SP / 2 * (1 - batter * 2 * z / H)
                    x = a + (rr.uniform(0, 0.15) if j % 2 else 0.0)
                    while x < b - 0.06:
                        ks_ = rr.random(); hs_ = hc * (rr.uniform(0.55, 0.8) if ks_ < 0.25 else rr.uniform(0.85, 1.15))     # filari irregolari: pietre basse e alte
                        w = min(hs_ * float(rr.uniform(0.9, 1.6) if ks_ < 0.25 else rr.uniform(1.4, 3.4)), b - x); xc = x + w / 2
                        if w < 0.07: break
                        if z + hc * 0.5 > hmax(xc): x += w; continue
                        if aperture == "passaggio_a_buca_per_le_pecore" and abs(xc - XV) < 0.32 and z < 0.5: x += w; continue
                        nuovo = in_tr(xc, rattoppo) and not caduto
                        dep_ = float(rr.uniform(0.22, 0.32)); pass_ = (j % 4 == 2 and rr.random() < 0.25)        # pietra passante
                        c = punto(xc, s_ * (off - dep_ / 2 + (0.06 if pass_ else 0) + rr.normal(0, 0.012)), z + hs_ / 2 + rr.normal(0, 0.008))
                        ang = math.atan2(tg(xc)[1], tg(xc)[0])
                        sasso(c, (w * 1.02, dep_ + (SP * 0.5 if pass_ else 0), hs_ * 1.05), SEME * 1000 + j * 97 + int(x * 37) + (s_ + 1) * 5, ang=ang + rr.normal(0, 0.06),
                              tilt=(s_ * batter * 0.8 + rr.normal(0, 0.05), rr.normal(0, 0.07)), nuovo=nuovo)
                        if hs_ < hc * 0.85 and rr.random() < 0.8:          # zeppa: scaglia infilata sopra la pietra bassa (canonico dei muri a secco)
                            sasso(punto(xc + rr.normal(0, w * 0.2), s_ * (off - 0.05), z + hs_ + (hc - hs_) * 0.5), (w * rr.uniform(0.35, 0.7), 0.12, (hc - hs_) * 0.9),
                                  SEME * 2000 + j * 31 + int(x * 53), ang=ang + rr.normal(0, 0.2), n=2, fratture=2, nuovo=nuovo)
                        x += w + float(rr.uniform(0.0, 0.02))
                    z += hc * 0.97; j += 1
            xs_a = np.arange(a, b + 0.05, 0.1); Va = []                      # anima di pietrame minuto dietro le facce (scura nelle fessure)
            for x_ in xs_a:
                for z_ in (0.0, min(hmax(float(x_)), H) - 0.06):
                    for s2 in (-1, 1): Va.append(punto(float(x_), s2 * SP * 0.28 * (1 - batter * 2 * z_ / H), z_))
            Va = np.array(Va).reshape(len(xs_a), 2, 2, 3); Va = np.concatenate([Va[:, :, 0], Va[:, ::-1, 1]], 1).reshape(-1, 3)
            Fa = FR.griglia_facce(len(xs_a), 4, chiuso=True); G("pietra").aggiungi(Va, Fa, lin([0.12, 0.12, 0.1]) * np.ones((len(Va), 3)), Va[:, [0, 2]] / 0.4)
            xx = a + 0.04; k = 0                                         # copertina: pietre a coltello o lastre
            while xx < b - 0.04:
                if hmax(xx) < H - 0.05: xx += 0.12; continue
                ang = math.atan2(tg(xx)[1], tg(xx)[0])
                if "copertina_di_pietre_a_coltello" in dettagli:
                    t_ = float(rr.uniform(0.06, 0.11)); hh = float(rr.uniform(0.2, 0.3)); c = punto(xx + t_ / 2, 0, H + hh / 2 - 0.02)
                    sasso(c, (t_, SP * (1 - batter * 2) * rr.uniform(0.95, 1.15), hh), SEME * 5 + k, ang=ang, tilt=(0, rr.normal(0, 0.12)), n=3)
                    if k % 8 == 0: SPOSTA_ALTO.append(c + np.array([0, 0, hh / 2]))
                    xx += t_ + 0.008
                else:
                    w = float(rr.uniform(0.3, 0.55)); c = punto(xx + w / 2, 0, H + 0.04)
                    sasso(c, (w, SP * (1 - batter * 2) * 1.1, 0.08), SEME * 5 + k, ang=ang, n=3)
                    if k % 3 == 0: SPOSTA_ALTO.append(c + np.array([0, 0, 0.05]))
                    xx += w + 0.01
                k += 1
            RAIL_TOP.append((punto(a, 0, H), punto(b, 0, H)))
        if caduto:                                                       # sassi rotolati giù, per lo più da un lato (foto)
            lato = -1 if R.caso("lato_crollo").random() < 0.7 else 1
            for k in range(int(rm.integers(5, 13))):
                x = float(rr.uniform(caduto[0] - 0.2, caduto[1] + 0.2)); d_ = lato * float(rr.uniform(SP / 2 + 0.05, 1.6)) * (1 if rr.random() < 0.85 else -1)
                c = punto(x, d_, 0.02); hc = float(rr.uniform(0.12, 0.25))
                sasso(c, (hc * rr.uniform(1.3, 2.2), hc * rr.uniform(1.0, 1.6), hc), SEME * 77 + k, ang=rr.uniform(0, 6.28), tilt=(rr.normal(0, 0.4), rr.normal(0, 0.4)))
                ciuffi(3, None, 0.18, 500 + k * 7, vicino=(c[0], c[1]))

    else:                                                                # muro di cinta intonacato
        SP = float(rm.uniform(0.45, 0.6)); R.registro["misure"]["spessore"] = round(SP, 2)
        Dm = 0.04
        for a, b in tratti:
            if b - a < 0.3: continue
            xs_ = np.arange(a, b + Dm / 2, Dm); zs_ = np.arange(-0.15, H + Dm / 2, Dm); nX = len(xs_); nZ = len(zs_)
            # chiazze d'intonaco caduto (al piede dove sale l'umido e sotto la copertina): dentro si vedono i conci veri
            nch = int(rm.integers(1, 4)) + (2 if STATO in ("vecchio", "in_rovina") else 0) + (2 if caduto else 0)
            ch = []
            for q in range(nch):
                cx = float(rr.uniform(a + 0.3, b - 0.3)); cz = float([rr.uniform(0.05, 0.5), rr.uniform(H - 0.6, H - 0.15), rr.uniform(0.3, H - 0.3)][int(rr.choice(3, p=[0.45, 0.3, 0.25]))])
                if caduto and q >= nch - 2 and a <= caduto[0] <= b: cx = float(rr.uniform(*caduto)); cz = float(rr.uniform(0.2, H - 0.3))
                ch.append((cx, cz, float(rr.uniform(0.18, 0.55)), float(rr.uniform(0.12, 0.4)), int(rr.choice([-1, 1]))))
            Xm, Zm = np.meshgrid(xs_, zs_, indexing="ij")
            nl_all = np.array([nrm_l(float(x)) for x in xs_]); b0_all = np.array([punto(float(x)) for x in xs_])
            for s_ in (-1, 1):
                P = np.zeros((nX, nZ, 3)); lost = np.zeros((nX, nZ))
                P[..., 0] = (b0_all[:, 0] + nl_all[:, 0] * s_ * SP / 2)[:, None]; P[..., 1] = (b0_all[:, 1] + nl_all[:, 1] * s_ * SP / 2)[:, None]
                P[..., 2] = b0_all[:, 2][:, None] + zs_[None, :]
                for (cx, cz, wx, wz, lato_) in ch:
                    if lato_ != s_ and rr.random() < 0.7: continue
                    e = ((Xm - cx) / wx) ** 2 + ((Zm - cz) / wz) ** 2 + 0.35 * FR.rumore3(np.c_[Xm.ravel(), Zm.ravel(), np.zeros(Xm.size)], 7, 4, int(cx * 100)).reshape(Xm.shape)
                    lost = np.maximum(lost, smooth(1.05, 0.9, e))
                rug = FR.fbm3(np.c_[Xm.ravel(), Zm.ravel(), np.full(Xm.size, s_)], 2.0, 3, SEME).reshape(Xm.shape) * 0.006
                off = rug - 0.022 * lost
                P[..., 0] += nl_all[:, None, 0] * s_ * off; P[..., 1] += nl_all[:, None, 1] * s_ * off
                V = P.reshape(-1, 3); F = FR.griglia_facce(nX, nZ, chiuso=False)
                if s_ < 0: F = F[:, ::-1]
                U = np.stack([Xm.ravel() / 0.9, Zm.ravel() / 0.9], -1)
                cc = np.ones((len(V), 3)); zl = Zm.ravel()
                pie = smooth(0.55 * (0.5 + VECCHIO), 0.0, zl) * (0.25 + 0.3 * VECCHIO)       # piede scuro (superfici-villaggio, intonaco_calce)
                cc = cc * (1 - pie[:, None]) + np.array([0.48, 0.44, 0.38]) * pie[:, None]
                col_ = smooth(0.55, 1.0, np.sin(Xm.ravel() * 6.0 + FR.rumore3(V, 1.5, 3, SEME) * 2) * 0.5 + 0.5) * smooth(H - 0.9, H, zl) * 0.35 * VECCHIO   # colature
                cc = cc * (1 - col_[:, None]) + np.array([0.55, 0.58, 0.48]) * col_[:, None]
                fl = lost.ravel()[F].mean(1)
                G("intonaco").aggiungi(V, F[fl < 0.5], cc, U)
                for (cx, cz, wx, wz, lato_) in ch:                       # conci veri nelle chiazze (Nico 25/12: niente «macchie di vernice»)
                    zc = cz - wz; kk = 0
                    while zc < cz + wz:
                        hcc = float(rr.uniform(0.09, 0.16)); xc = cx - wx
                        while xc < cx + wx:
                            wcc = hcc * float(rr.uniform(1.3, 2.4))
                            ii = int(np.clip((xc + wcc / 2 - a) / Dm, 0, nX - 1)); jj = int(np.clip((zc + hcc / 2 + 0.15) / Dm, 0, nZ - 1))
                            if lost[ii, jj] > 0.4:
                                x_ = xc + wcc / 2; b0 = punto(x_); nl = nrm_l(x_)
                                c = b0 + np.array([nl[0], nl[1], 0]) * s_ * (SP / 2 - 0.082) + np.array([0, 0, zc + hcc / 2])
                                sasso(c, (wcc, 0.14, hcc), SEME * 400 + kk + int(cx * 50) + s_, ang=math.atan2(tg(x_)[1], tg(x_)[0]), n=3, scuro_sotto=False, mat="pietra")
                            xc += wcc + 0.012; kk += 1
                        zc += hcc + 0.012
            for xe in (a, b):                                            # testate intonacate
                b0 = punto(xe); nl = nrm_l(xe); Vs = []; nn_ = 12
                for u_ in np.linspace(-1, 1, nn_):
                    for v_ in np.linspace(-0.15, H, nn_): Vs.append(b0 + np.array([nl[0], nl[1], 0]) * u_ * SP / 2 + np.array([0, 0, v_]))
                Vs = np.array(Vs); Fs = FR.griglia_facce(nn_, nn_, chiuso=False)
                if xe == b: Fs = Fs[:, ::-1]
                G("intonaco").aggiungi(Vs, Fs, np.ones((len(Vs), 3)), np.stack([(Vs[:, 1] + Vs[:, 0]) / 0.9, Vs[:, 2] / 0.9], -1))
            xs2 = np.arange(a, b + 0.05, 0.1); Vt_ = []                    # cima del muro sotto i coppi
            for x_ in xs2:
                b0 = punto(float(x_)); nl = nrm_l(float(x_))
                for s_ in (-1, 1): Vt_.append(b0 + np.array([nl[0], nl[1], 0]) * s_ * SP / 2 + np.array([0, 0, H + 0.01]))
            Vt_ = np.array(Vt_); G("intonaco").aggiungi(Vt_, FR.griglia_facce(len(xs2), 2, chiuso=False), np.ones((len(Vt_), 3)) * 0.7, Vt_[:, :2] / 0.9)
            ncop = int((b - a) / 0.17)                                   # copertina a due falde con coppi (canonico per i muri di cinta)
            for k in range(ncop):
                x_ = a + (k + 0.5) * (b - a) / ncop; nl = nrm_l(x_); ang = math.atan2(tg(x_)[1], tg(x_)[0])
                for s_ in (-1, 1):
                    for q, rgt in enumerate((0.07, 0.055)):               # canale sotto, coppo sopra
                        xx_ = x_ + (0.0 if q == 0 else 0.085)
                        if xx_ > b - 0.03: continue
                        p0 = punto(xx_) + np.array([0, 0, H + 0.02 + 0.03 * q]); p1 = p0 + np.array([nl[0], nl[1], 0]) * s_ * (SP / 2 + 0.08) - np.array([0, 0, (SP / 2 + 0.08) * 0.45])
                        n_ = 6; P = np.linspace(p0, p1, n_)
                        def sez(i, th, rgt=rgt, q=q): return rgt * (1 - 0.15 * i / (n_ - 1)) * np.where(np.sin(th) * (1 if q == 1 else -1) >= -0.05, 1.0, 0.25)
                        Vc, Fc, inf = FR.tubo(P, rgt, 10, sezione=sez)
                        G("coppi").aggiungi(Vc, Fc, np.ones((len(Vc), 3)) * rr.uniform(0.85, 1.12), np.c_[inf["th"] * rgt / 0.3, inf["s"] / 0.4])
                pc = punto(x_) + np.array([0, 0, H + 0.06]); tt = np.array([tg(x_)[0], tg(x_)[1], 0])
                Vc, Fc, inf = FR.tubo(np.linspace(pc - tt * 0.1, pc + tt * 0.1, 4), 0.075, 10, sezione=lambda i, th: 0.075 * np.where(np.sin(th) > -0.1, 1.0, 0.3))
                G("coppi").aggiungi(Vc, Fc, np.ones((len(Vc), 3)) * 0.9, np.c_[inf["th"] * 0.075 / 0.3, inf["s"] / 0.4])
                if k % 4 == 0: SPOSTA_ALTO.append(pc + np.array([0, 0, 0.08]))
                if NEVE and k % 2 == 0: neve_su(pc + np.array([0, 0, 0.05]), 0.12, 0.04, SEME + k, ry=SP * 0.55, ang=ang)
            RAIL_TOP.append((punto(a, 0, H), punto(b, 0, H)))

    if CARTE_SIEPE:
        colf = [np.array(c) for c in REG["siepe"]["colori_foglie"]]
        if NEVE: colf = [c * 0.4 + np.array([0.85, 0.87, 0.9]) * 0.6 for c in colf] + colf[:1]
        tela_s = FR.tela_fogliame(SEME + 71, colf, "biancospino", fiori=(0.08 if "fiori_della_siepe" in addosso else 0.0), fiore_col=REG["siepe"]["fiori"])
        FR.carte_da_tela("siepe", tela_s, CARTE_SIEPE); R.registro["misure"]["carte_siepe"] = len(CARTE_SIEPE)

    # ================================================================ apertura
    pv = punto(XV); av = math.atan2(tg(XV)[1], tg(XV)[0]); T_ = np.array([math.cos(av), math.sin(av), 0]); N_ = np.array([-math.sin(av), math.cos(av), 0])
    APERTO = float(R.caso("aperto").uniform(0.0, 1.1)) if R.caso("aperto_si").random() < 0.6 else 0.0
    R.registro["misure"]["cancello_aperto_rad"] = round(APERTO, 2)
    MURO_T = tipo in ("muretto_a_secco", "muro_di_cinta_intonacato")
    def stipiti(hp):
        """Stipiti del varco: monoliti di pietra (muretto), pilastri intonacati (muro), pali grossi (legno, siepe)."""
        for s_ in (-1, 1):
            q = pv + T_ * s_ * (VARCO / 2 + 0.12)
            if tipo == "muretto_a_secco":
                sasso(q + np.array([0, 0, hp / 2 - 0.2]), (0.32, 0.36, hp + 0.4), SEME * 3 + s_, ang=av, n=5, fratture=2)
            elif tipo == "muro_di_cinta_intonacato":
                Vb, Fb, _ = FR.blocco((0.6, SP + 0.1, hp + 0.3), 6, SEME + s_, spigolo=0.15, rumore=0.01, fratture=0)
                Vb = FR.ruota(Vb, av) + (q + T_ * s_ * 0.18 + np.array([0, 0, (hp + 0.3) / 2 - 0.15]))[None]
                G("intonaco").aggiungi(Vb, Fb, np.ones((len(Vb), 3)), FR.uv_box(Vb, FR.normali_vertici(Vb, Fb), 0.9))
                Vc, Fc, _ = FR.blocco((0.68, SP + 0.18, 0.1), 3, SEME + s_ + 9, spigolo=0.3, rumore=0.05, fratture=1)
                Vc = FR.ruota(Vc, av) + (q + T_ * s_ * 0.18 + np.array([0, 0, hp + 0.2]))[None]
                G("pietra").aggiungi(Vc, Fc, np.ones((len(Vc), 3)), FR.uv_box(Vc, FR.normali_vertici(Vc, Fc), 0.5))
            else:
                palo(XV + s_ * (VARCO / 2 + 0.1), hp, float(rm.uniform(0.1, 0.13)), SEME * 17 + s_, inclina=(0, 0, 0), taglio="ascia")
    def anta(cardine, larga, alta, verso, seme, a_tavole=True):
        """Anta appesa al cardine (punto a terra sull'asse del cardine), aperta di APERTO verso l'interno (+y)."""
        ga = av + (0 if verso > 0 else math.pi) + APERTO * verso
        Wd = np.array([math.cos(ga), math.sin(ga), 0]); Nd = np.array([-math.sin(ga), math.cos(ga), 0]) * verso
        z0 = 0.08
        if a_tavole:                                                     # assi verticali, due traverse e saetta dietro, bandelle di ferro
            nas = max(int(larga / 0.13), 3); w_ = larga / nas
            for k in range(nas):
                c0 = cardine + Wd * (w_ * (k + 0.5)) + np.array([0, 0, z0])
                V, F, U, info = FR.asse_legno(c0, alta, w_ * 0.97, 0.024, seme + k, asse=(0, 0, 1), larghezza_dir=Wd, punta=("lancia" if tipo == "steccato_a_tavole" else "piatta"), passo=0.03)
                metti(V, F, U, info, "tavola", "testa", seme + k, dipinto=(rifinitura == "dipinto_o_imbiancato"))
            for hz in (0.18, alta - 0.2):
                c0 = cardine + Nd * 0.03 + np.array([0, 0, z0 + hz])
                V, F, U, info = FR.asse_legno(c0, larga, 0.11, 0.028, seme + int(hz * 100), asse=Wd, larghezza_dir=(0, 0, 1), punta="smussata", passo=0.04)
                metti(V, F, U, info, "tavola", "testa", seme + 3)
                cb = cardine - Nd * 0.014 + np.array([0, 0, z0 + hz])
                V, F, U, info = FR.asse_legno(cb, larga * 0.62, 0.045, 0.006, seme + 9, asse=Wd, larghezza_dir=(0, 0, 1), punta="tonda", passo=0.03, nl=2, ns=1)
                G("ferro").aggiungi(V, F, lin([0.2, 0.19, 0.18]) * (1 + VECCHIO * np.array([0.7, 0.2, 0.0])))
                for q in range(4):
                    Vc, Fc = FR.chiodo(cb + Wd * (0.08 + q * larga * 0.15) - Nd * 0.004, -Nd, 0.006, seme + q); G("ferro").aggiungi(Vc, Fc, lin([0.17, 0.16, 0.15]))
            a3 = cardine + Nd * 0.03 + np.array([0, 0, z0 + 0.25]); b3 = cardine + Wd * larga * 0.9 + Nd * 0.03 + np.array([0, 0, z0 + alta - 0.25])
            V, F, U, info = FR.asse_legno(a3, np.linalg.norm(b3 - a3), 0.1, 0.026, seme + 50, asse=(b3 - a3), larghezza_dir=np.cross(Nd, (b3 - a3)), punta="smussata", passo=0.04)
            metti(V, F, U, info, "tavola", "testa", seme + 50)
        else:                                                            # cancello di pali: montanti, 4 correnti, saetta; appeso a cerchi di vimini ritorti
            for s_, hh in ((0, alta + 0.12), (larga, alta)):
                b_ = cardine + Wd * s_ + np.array([0, 0, z0 - 0.02])
                V, F, U, info = FR.palo_tondo(b_, b_ + np.array([0, 0, hh]), 0.035, seme + int(s_ * 10), lati=9, taglio="segato", tile=(0.3, 0.6))
                metti(V, F, U, info, "corteccia" if rifinitura == "grezzo" else "fibra", "testa", seme)
            for i in range(4):
                hz = z0 + 0.12 + i * (alta - 0.2) / 3
                traversa(cardine + np.array([0, 0, hz]) - Wd * 0.03, cardine + Wd * (larga + 0.04) + np.array([0, 0, hz]), 0.028, seme + 10 + i, ced=0.003)
            traversa(cardine + np.array([0, 0, z0 + 0.12]), cardine + Wd * larga + np.array([0, 0, z0 + alta - 0.08]), 0.026, seme + 20)
            for hz in (0.2, alta - 0.1): legaccio(cardine + np.array([0, 0, z0 + hz]) - Wd * 0.06, (0.12, 0.08), seme + int(hz * 10), giri=2)
            legaccio(cardine + Wd * larga + np.array([0, 0, z0 + alta - 0.05]), (0.07, 0.07), seme + 99, giri=2)

    if aperture in ("varco_aperto", "cancello_di_pali", "cancello_a_tavole") and tipo != "a_zig_zag_di_tronchi":
        hp = max(H, 1.15) + 0.12; stipiti(hp)
        if aperture != "varco_aperto":
            ah = min(max(H, 1.1), 1.35); la = VARCO - 0.04; car = pv - T_ * (VARCO / 2 - 0.02)
            anta(car, la, ah, 1, SEME * 23, a_tavole=(aperture == "cancello_a_tavole"))
            if aperture == "cancello_a_tavole":                          # cardini di ferro
                for hz in (0.26, ah - 0.12):
                    Vc, Fc, _ = FR.blocco((0.05, 0.05, 0.05), 2, SEME + int(hz * 10), spigolo=0.4, rumore=0.05, fratture=0)
                    G("ferro").aggiungi(Vc + (car + np.array([0, 0, hz]))[None], Fc, lin([0.2, 0.18, 0.17]))
    elif aperture == "portone_coperto":
        # portale coperto con tettoia a due falde su quattro ritti squadrati (canonico, cimiteri e cortili), a scandole
        hp = 2.15
        if MURO_T: stipiti(hp)
        for sx in (-1, 1):
            for sy in (-1, 1):
                c0 = pv + T_ * sx * (VARCO / 2 + 0.1) + N_ * sy * 0.45 - np.array([0, 0, 0.3])
                V, F, U, info = FR.asse_legno(c0, hp + 0.55, 0.16, 0.16, SEME + sx * 3 + sy, asse=(0, 0, 1), larghezza_dir=T_, punta="piatta", passo=0.04, nl=4, ns=4)
                metti(V, F, U, info, "tavola", "testa", SEME + sx * 3 + sy, piede=pv[2])
        zt = pv[2] + hp + 0.25
        for sy in (-1, 1):                                               # dormienti
            c0 = pv - T_ * (VARCO / 2 + 0.45) + N_ * sy * 0.45; c0[2] = zt
            V, F, U, info = FR.asse_legno(c0, VARCO + 0.9, 0.16, 0.14, SEME + 40 + sy, asse=T_, larghezza_dir=(0, 0, 1), punta="piatta", passo=0.05, nl=3, ns=3)
            metti(V, F, U, info, "tavola", "testa", SEME + 40)
        nfalda = int((VARCO + 1.1) / 0.11)
        for sy in (-1, 1):
            for k in range(nfalda):                                       # scandole a file sovrapposte
                for r_ in range(4):
                    xk = -(VARCO + 1.1) / 2 + (k + 0.5 * (r_ % 2)) * 0.11
                    if abs(xk) > (VARCO + 1.1) / 2: continue
                    down = 0.12 + r_ * 0.17; c0 = pv + T_ * xk + N_ * sy * (0.05 + down * 0.82); c0[2] = zt + 0.48 - down * 0.62
                    A_ = N_ * sy * 0.82 - np.array([0, 0, 0.62]); A_ /= np.linalg.norm(A_)
                    V, F, U, info = FR.asse_legno(c0 - A_ * 0.02, 0.32, 0.1, 0.014, SEME * 3 + k * 7 + r_ + sy, asse=A_, larghezza_dir=T_, punta="tonda" if rr.random() < 0.5 else "piatta", passo=0.05, nl=2, ns=1)
                    metti(V, F, U, info, "tavola", None, SEME + k, tinta=tinta_legno(V, SEME + k) * (0.75 + 0.2 * rr.random()))
            if NEVE: cn = pv + N_ * sy * 0.35; cn[2] = zt + 0.3; neve_su(cn, (VARCO + 1.1) / 2, 0.04, SEME + sy, ry=0.32, ang=av)
        anta(pv - T_ * (VARCO / 2 - 0.02), VARCO / 2 - 0.03, 1.8, 1, SEME * 29, True)
        anta(pv + T_ * (VARCO / 2 - 0.02), VARCO / 2 - 0.03, 1.8, -1, SEME * 31, True)
    elif aperture == "scavalco_a_scalini":
        if MURO_T or tipo == "argine_con_fosso":                         # pietre passanti a gradini, sporgenti dalle due facce
            for k in range(3):
                for s_ in (-1, 1):
                    h_ = 0.28 + k * 0.27; sp_ = (SP if MURO_T else 0.6) / 2 + 0.2 - k * 0.05
                    sasso(pv + N_ * s_ * sp_ + np.array([0, 0, h_]), (0.48, 0.36 + (SP if MURO_T else 0.2) * 0.5, 0.09), SEME * 7 + k * 2 + s_, ang=av, n=3, fratture=2)
        else:                                                            # scaletta di legno: due gradini per lato e il ritto
            for s_ in (-1, 1):
                for k, hz in enumerate((0.32, 0.64)):
                    c0 = pv + N_ * s_ * (0.55 - k * 0.22) - T_ * 0.3 + np.array([0, 0, hz])
                    V, F, U, info = FR.asse_legno(c0, 0.6, 0.2, 0.04, SEME + k * 3 + s_, asse=T_, larghezza_dir=N_, punta="piatta", passo=0.04, nl=3, ns=1)
                    metti(V, F, U, info, "tavola", "testa", SEME + k)
                    for q in (-1, 1):
                        bq = c0 + T_ * (0.3 + q * 0.32) - np.array([0, 0, hz + 0.3])
                        V2, F2, U2, i2 = FR.palo_tondo(bq, bq + np.array([0, 0, hz + 0.32]), 0.04, SEME + k * 5 + q + s_, lati=9, taglio="segato")
                        metti(V2, F2, U2, i2, "corteccia" if rifinitura == "grezzo" else "fibra", "testa", SEME + k)
            V2, F2, U2, i2 = FR.palo_tondo(pv - np.array([0, 0, 0.35]), pv + np.array([0, 0, H + 0.55]), 0.05, SEME + 88, lati=10, taglio="ascia")
            metti(V2, F2, U2, i2, "corteccia" if rifinitura == "grezzo" else "fibra", "testa", SEME + 88)
    elif aperture == "passaggio_a_buca_per_le_pecore":                  # buca alla base con l'architrave di pietra
        sasso(pv + np.array([0, 0, 0.56]), (0.85, SP + 0.06, 0.13), SEME * 5 + 1, ang=av, n=4, fratture=2)
        if tipo == "muro_di_cinta_intonacato":
            for s_ in (-1, 1): sasso(pv + T_ * s_ * 0.3 + np.array([0, 0, 0.25]), (0.18, SP + 0.02, 0.5), SEME + s_ * 2, ang=av, n=3)

    # rattoppo del crollo: graticcio mobile legato con la corda (Commons 6680622: cancello legato con lo spago sul crollo)
    if caduto and "tratto_rattoppato" in dettagli and MURO_T:
        c = 0.5 * (caduto[0] + caduto[1]); Lg = 1.8; Hg = 0.94                        # graticcio mobile 1,8 × 0,94 m (scheda)
        zz0 = punto(c, -(SP / 2 + 0.06))[2] + 0.02; npal = 7; xp = np.linspace(c - Lg / 2, c + Lg / 2, npal)
        for k, x in enumerate(xp):
            b_ = punto(float(x), -(SP / 2 + 0.06)); b_[2] = zz0 - 0.05
            V, F, U, info = FR.palo_tondo(b_, b_ + np.array([0, 0, Hg + 0.08]), 0.016, SEME * 40 + k, lati=7, taglio="ascia", tile=(0.2, 0.5))
            metti(V, F, U, info, "verghe", "testa", SEME * 40 + k)
        for j, hz in enumerate(np.arange(0.06, Hg, 0.045)):
            xs_ = np.arange(c - Lg / 2, c + Lg / 2, 0.06); ph = (np.interp(xs_, xp, np.arange(npal)) + j) * math.pi
            P = np.array([punto(float(x), -(SP / 2 + 0.06) + float(math.cos(p_) * 0.022), 0) for x, p_ in zip(xs_, ph)]); P[:, 2] = zz0 + hz
            V, F, U, info = FR.verga(P, 0.011, 0.007, SEME * 41 + j, lati=5); G("verghe").aggiungi(V, F, np.ones((len(V), 3)), U)
        for s_ in (-1, 1): legaccio(punto(c + s_ * Lg / 2, -(SP / 2 + 0.02), Hg * 0.7), (0.08, 0.12), SEME + 300 + s_, asse=(1, 0, 0), giri=3)
    if rattoppo and tipo == "siepe_viva":                                # buco della siepe chiuso con rami e un graticcio (canonico)
        c = 0.5 * (rattoppo[0] + rattoppo[1]); Lg = min(1.8, rattoppo[1] - rattoppo[0]); xp = np.linspace(c - Lg / 2, c + Lg / 2, 6)
        for k, x in enumerate(xp):
            b_ = punto(float(x), -0.55); V, F, U, info = FR.palo_tondo(b_ - np.array([0, 0, 0.2]), b_ + np.array([0, 0, 1.0]), 0.016, SEME * 44 + k, lati=7, taglio="ascia")
            metti(V, F, U, info, "verghe_nuove", "testa", SEME + k, nuovo=True)
        for j, hz in enumerate(np.arange(0.06, 0.95, 0.045)):
            xs_ = np.arange(c - Lg / 2, c + Lg / 2, 0.06); ph = (np.interp(xs_, xp, np.arange(6)) + j) * math.pi
            P = np.array([punto(float(x), -0.55 + float(math.cos(p_) * 0.02), hz) for x, p_ in zip(xs_, ph)])
            V, F, U, info = FR.verga(P, 0.01, 0.006, SEME * 45 + j, lati=5); G("verghe_nuove").aggiungi(V, F, np.ones((len(V), 3)), U)

    # ================================================================ addosso
    def cime(n):
        p = [t for t in SPOSTA_ALTO if t is not None]
        return p[:: max(1, len(p) // max(n, 1))][:n] if p else []
    if "rovi_e_ortiche" in addosso:
        for k in range(int(LUNGO * 1.3)):
            x = float(rr.uniform(X0 + 0.3, X1 - 0.3))
            if VARCO and abs(x - XV) < VARCO / 2 + 0.2: continue
            lato = float(rr.choice([-1, 1])); base_ = punto(x, lato * (float(rr.uniform(0.25, 0.5)) + (SP / 2 if MURO_T else 0)))
            if rr.random() < 0.55:                                       # rovo: polloni ad arco con foglie e more
                for q in range(int(rr.integers(3, 6))):
                    an = rr.uniform(0, 6.28); L_ = rr.uniform(0.6, 1.3); t = np.linspace(0, 1, 14); d = np.array([math.cos(an), math.sin(an), 0])
                    P = base_[None] + d[None] * (L_ * t)[:, None] + np.array([0, 0, 1])[None] * (L_ * 0.75 * np.sin(math.pi * t * 0.9))[:, None]
                    V, F, U, info = FR.verga(P, 0.006, 0.003, SEME + k * 10 + q, lati=5); G("foglie").aggiungi(V, F, lin([0.32, 0.18, 0.2]) * np.ones((len(V), 3)))
                    pts = np.repeat(P[2:], 3, 0) + rr.normal(0, 0.012, (len(P[2:]) * 3, 3)); nn = np.tile([0, 0, 1.0], (len(pts), 1))
                    Vf, Ff, Cf = FR.foglie(pts, nn, rr.uniform(0.05, 0.08, len(pts)), SEME + k * 7 + q, tipo="rovo", colori=[[0.18, 0.3, 0.1], [0.24, 0.34, 0.12]] if not NEVE else [[0.35, 0.3, 0.2]])
                    G("foglie").aggiungi(Vf, Ff, Cf)
                    if not NEVE and contesto["V-STG"] in ("estate", "autunno"):
                        for p_ in P[4::3]:
                            for m_ in range(3):
                                Vb, Fb, _ = FR.blocco((0.016, 0.016, 0.018), 2, SEME + m_, spigolo=0.9, rumore=0.15, fratture=0)
                                G("foglie").aggiungi(Vb + (p_ + rr.normal(0, 0.015, 3))[None], Fb, lin([0.08, 0.04, 0.08]) if m_ else lin([0.5, 0.08, 0.1]))
            else:                                                        # ortiche: fusti dritti, foglie opposte a cuore dentate
                for q in range(int(rr.integers(4, 9))):
                    b2 = base_ + np.array([rr.normal(0, 0.12), rr.normal(0, 0.12), 0]); h_ = rr.uniform(0.4, 0.9)
                    P = np.linspace(b2, b2 + np.array([rr.normal(0, 0.05), rr.normal(0, 0.05), h_]), 8)
                    V, F, U, info = FR.verga(P, 0.004, 0.002, SEME + k * 13 + q, lati=4); G("foglie").aggiungi(V, F, lin([0.25, 0.35, 0.14]) * np.ones((len(V), 3)))
                    pts = []; nn = []
                    for zz in np.linspace(0.25, 0.95, 5):
                        p_ = P[0] + (P[-1] - P[0]) * zz; an = rr.uniform(0, 3.14) + zz * 5
                        for s_ in (-1, 1): pts.append(p_); nn.append([s_ * math.cos(an), s_ * math.sin(an), 0.6])
                    Vf, Ff, Cf = FR.foglie(np.array(pts), np.array(nn, float), rr.uniform(0.04, 0.08, len(pts)), SEME + k * 17 + q, tipo="ortica",
                                           colori=[[0.2, 0.32, 0.12], [0.16, 0.27, 0.1]] if not NEVE else [[0.4, 0.36, 0.25]])
                    G("foglie").aggiungi(Vf, Ff, Cf)
    if "panni_o_pelli_stese" in addosso and RAIL_TOP:
        for k in range(min(2, len(RAIL_TOP))):
            a3, b3 = RAIL_TOP[int(rr.integers(len(RAIL_TOP)))]; a3, b3 = np.asarray(a3, float), np.asarray(b3, float)
            t0 = float(rr.uniform(0.2, 0.6)); W_ = float(rr.uniform(0.7, 1.2))
            d = (b3 - a3) / np.linalg.norm(b3 - a3); nl = np.cross([0, 0, 1], d); nl /= np.linalg.norm(nl)
            sw = SP / 2 if MURO_T else (Ws * 0.45 if tipo in ("siepe_viva", "argine_con_fosso") else 0.035)
            c0 = a3 + (b3 - a3) * t0 + np.array([0, 0, 0.06 if MURO_T else 0.045])
            pelle = rr.random() < 0.4; giu = float(rr.uniform(0.35, 0.65)); nu_, nv_ = 34, 44; Vc = []
            fase_p = rr.uniform(0, 6, 4); amp_p = rr.uniform(0.015, 0.035, 4)
            for i in range(nu_):
                for j in range(nv_):
                    u = (i / (nu_ - 1) - 0.5) * W_; v = (j / (nv_ - 1) * 2 - 1)                    # v: da davanti (-1) a dietro (+1) passando sopra
                    if abs(v) < 0.18: pos = c0 + d * u + nl * (v / 0.18) * sw + np.array([0, 0, 0.012 * math.cos(v / 0.18 * 1.57)])
                    else:
                        tt = (abs(v) - 0.18) / 0.82; pos = c0 + d * u + nl * np.sign(v) * (sw + 0.02 * tt) - np.array([0, 0, giu * tt * (1 + 0.15 * math.sin(u * 4))])
                        pieghe = sum(amp_p[q_] * math.sin(u * (9 + 6 * q_) + fase_p[q_] + tt * (1 + q_)) for q_ in range(4))
                        pos = pos + nl * np.sign(v) * pieghe * (0.3 + tt) + d * 0.02 * math.sin(tt * 5 + u * 3) * tt
                        if pelle: pos = pos - np.array([0, 0, 0.12 * tt * (abs(u) / (W_ / 2)) ** 3])      # le zampe della pelle pendono
                    Vc.append(pos)
            Vc = np.array(Vc); Fc = FR.griglia_facce(nu_, nv_, chiuso=False)
            col = lin([0.82, 0.78, 0.68]) if not pelle else lin([0.55, 0.42, 0.28])
            if not pelle and rr.random() < 0.4: col = lin([0.45, 0.32, 0.22])
            cv = np.ones((len(Vc), 3)) * col * (0.85 + 0.2 * FR.rumore3(Vc, 14, 4, SEME + k)[:, None])
            zr_ = Vc[:, 2] - Vc[:, 2].min(); cv = cv * (0.8 + 0.2 * smooth(0.0, 0.25, zr_))[:, None]          # orlo in basso più sporco
            if pelle: cv = cv * (0.75 + 0.35 * FR.rumore3(Vc, 40, 2, SEME + 9)[:, None])                       # pelo
            G("tessuto").aggiungi(Vc, Fc, cv)
    if "zucche_o_rampicanti" in addosso:
        for k in range(max(1, int(LUNGO / 2.2))):
            x = float(rr.uniform(X0 + 0.5, X1 - 0.5))
            if VARCO and abs(x - XV) < VARCO / 2 + 0.3: continue
            base_ = punto(x, -0.25 - (SP / 2 if MURO_T else 0)); pts = []; nn = []
            for q in range(3):                                           # tralci che salgono e corrono lungo la recinzione
                P = [base_]; p_ = base_.copy()
                for s in range(18):
                    p_ = p_ + np.array([rr.normal(0.06, 0.04) * (1 if q % 2 else -1), rr.normal(0.02, 0.02), 0.05 if p_[2] - base_[2] < H * 0.8 else rr.normal(0, 0.02)]); P.append(p_.copy())
                P = np.array(P); V, F, U, info = FR.verga(P, 0.007, 0.003, SEME + k * 5 + q, lati=5); G("foglie").aggiungi(V, F, lin([0.3, 0.42, 0.16]) * np.ones((len(V), 3)))
                pts += list(P[2::2]); nn += [[0, -1, 0.4]] * len(P[2::2])
            Vf, Ff, Cf = FR.foglie(np.array(pts), np.array(nn, float), rr.uniform(0.12, 0.2, len(pts)), SEME + k * 19, tipo="zucca", colori=[[0.24, 0.4, 0.14], [0.3, 0.46, 0.16]])
            G("foglie").aggiungi(Vf, Ff, Cf)
            for q in range(int(rr.integers(1, 3))):                       # zucche a coste col picciolo
                c = punto(x + rr.normal(0, 0.4), -rr.uniform(0.3, 0.7) - (SP / 2 if MURO_T else 0)); r_ = rr.uniform(0.1, 0.18)
                th = np.linspace(0, 2 * math.pi, 24, endpoint=False); ph = np.linspace(0.05, math.pi - 0.05, 12); Vz = []
                for p_ in ph:
                    for t_ in th:
                        rad = r_ * (1 + 0.07 * math.cos(10 * t_)) * math.sin(p_); Vz.append(c + np.array([rad * math.cos(t_), rad * math.sin(t_), r_ * 0.85 * (1 - math.cos(p_)) - 0.02]))
                Vz = np.array(Vz); Fz = FR.griglia_facce(len(ph), len(th))
                colz = lin([[0.85, 0.48, 0.12], [0.8, 0.6, 0.2], [0.55, 0.6, 0.3]][int(rr.integers(3))])
                G("foglie").aggiungi(Vz, Fz[:, ::-1], np.ones((len(Vz), 3)) * colz * (0.8 + 0.2 * np.cos(10 * np.tile(th, len(ph))))[:, None])
                Vp, Fp, Up, _ = FR.verga(np.linspace(c + np.array([0, 0, r_ * 1.65]), c + np.array([0.02, 0.01, r_ * 1.85]), 4), 0.012, 0.009, SEME + q, lati=6)
                G("foglie").aggiungi(Vp, Fp, lin([0.4, 0.42, 0.2]) * np.ones((len(Vp), 3)))
    if "teschio_o_amuleto" in addosso:
        tp = cime(3)
        if tp:                                                           # cranio di bue (osso ingiallito) sulla cima di un palo o del muro
            c = np.asarray(tp[len(tp) // 2], float) + np.array([0, -0.02, 0.1]); col = lin([0.84, 0.8, 0.68])
            Vb, Fb, _ = FR.blocco((0.2, 0.18, 0.16), 5, SEME + 1, spigolo=0.75, rumore=0.08, fratture=0)
            Vm, Fm, _ = FR.blocco((0.11, 0.3, 0.09), 5, SEME + 2, spigolo=0.7, rumore=0.06, fratture=0)
            for Vx, Fx in ((Vb + c, Fb), (Vm + c + np.array([0, -0.2, -0.04]), Fm)): G("osso").aggiungi(Vx, Fx, col * (0.85 + 0.15 * FR.rumore3(Vx, 20, 3, SEME)[:, None]))
            for s_ in (-1, 1):
                Vo, Fo, _ = FR.blocco((0.05, 0.03, 0.045), 3, SEME + s_, spigolo=0.8, rumore=0.05, fratture=0)
                G("osso").aggiungi(Vo + c + np.array([s_ * 0.075, -0.1, 0.02]), Fo, lin([0.08, 0.07, 0.06]))
                t = np.linspace(0, 1, 12); P = c[None] + np.stack([s_ * (0.09 + 0.18 * t), -0.02 + 0.05 * t, 0.06 + 0.12 * t ** 1.5], -1)
                Vh, Fh, Uh, _ = FR.verga(P, 0.03, 0.006, SEME + 5 + s_, lati=8); G("osso").aggiungi(Vh, Fh, col * 0.95)
    if attorno == "bestie":
        if tipo in ("vimini_intrecciato", "staccionata_a_pali_e_traverse", "steccato_a_tavole", "siepe_viva"):
            for k in range(int(LUNGO * 0.8)):                            # bioccoli di lana impigliati (canonico)
                c = punto(float(rr.uniform(X0 + 0.3, X1 - 0.3)), rr.uniform(-0.06, 0.06), rr.uniform(0.15, min(H, 0.9)))
                Vb, Fb, _ = FR.blocco((rr.uniform(0.04, 0.09), 0.03, rr.uniform(0.03, 0.06)), 3, SEME + k, spigolo=0.9, rumore=0.3, fratture=0)
                G("tessuto").aggiungi(Vb + c, Fb, lin([0.88, 0.85, 0.76]) * np.ones((len(Vb), 3)))
        for k in range(10):                                              # sterco
            c = punto(float(rr.uniform(X0, X1)), rr.uniform(0.6, 2.4), 0.0)
            for q in range(int(rr.integers(3, 8))):
                Vb, Fb, _ = FR.blocco((0.025, 0.025, 0.02), 2, SEME + k * 10 + q, spigolo=0.9, rumore=0.2, fratture=0)
                G("osso").aggiungi(Vb + c + np.array([rr.normal(0, 0.04), rr.normal(0, 0.04), 0.005]), Fb, lin([0.16, 0.12, 0.08]))

    # ================================================================ attorno
    # prato a carte: fitto dove la terra non è nuda, più alto al piede della recinzione (la falce non ci arriva) e se «erba alta»
    PASSO_E = REG["prato"]["passo_m"]; ALTE = REG["prato"]["alta_m"]["erba_alta" if attorno == "erba_alta" else ("neve" if NEVE else "falciata")]
    gx, gy = np.meshgrid(np.arange(GX0 + 0.1, GX1 - 0.1, PASSO_E), np.arange(GY0 + 0.1, GY1 - 0.1, PASSO_E), indexing="ij")
    gx = (gx + rr.uniform(-0.45, 0.45, gx.shape) * PASSO_E).ravel(); gy = (gy + rr.uniform(-0.45, 0.45, gy.shape) * PASSO_E).ravel()
    ii = np.clip(((gx - GX0) / (GX1 - GX0) * (shi[0] - 1)).astype(int), 0, shi[0] - 1); jj = np.clip(((gy - GY0) / (GY1 - GY0) * (shi[1] - 1)).astype(int), 0, shi[1] - 1)
    nud = nudo[ii, jj]; ok = rr.random(len(gx)) > nud * 1.15
    if NEVE: ok &= rr.random(len(gx)) < 0.35
    dyc = np.abs(gy - linea_y(gx)) - (SP / 2 if MURO_T else (Ws / 2 if tipo in ("siepe_viva", "argine_con_fosso") else 0.05))
    ok &= dyc > 0.02                                                   # niente erba dentro il muro o la siepe
    gx, gy, dyc = gx[ok], gy[ok], dyc[ok]
    alto = rr.uniform(*ALTE, len(gx)) * (1 + REG["prato"]["piede_in_piu"] * smooth(0.7, 0.05, dyc)) * (0.75 + 0.5 * smooth(-1, 1, n1[ii[ok], jj[ok]]))
    tela_p = FR.tela_erba(SEME + 61, REG["tinte"]["erba_ciuffo"], [0.66, 0.6, 0.4], quota_secco=(0.6 if NEVE else (0.35 if contesto["V-STG"] == "autunno" else 0.15)),
                          fiori=(0.0 if NEVE else REG["prato"]["fiori"]))
    FR.carte_da_tela("prato", tela_p, FR.quad_incrociati(gx, gy, zq(gx, gy), alto, REG["prato"]["largo_m"], SEME + 62))
    R.registro["misure"]["carte_prato"] = int(len(gx) * 2)
    ciuffi(int(LUNGO * 6), lambda: float(rr.choice([-1, 1])) * (float(rr.uniform(0.05, 0.35)) + (SP / 2 if MURO_T else 0.04)), 0.3, 12, spighe=(attorno == "erba_alta"))
    if attorno == "alberi_in_filare":                                    # salici o gelsi capitozzati (canonico nei campi chiusi)
        for k, x in enumerate(np.arange(X0 + 1.2, X1, float(rm.uniform(3.2, 4.2)))):
            y0 = float(linea_y(x)) + 2.0; b_ = np.array([x, y0, float(zq(x, y0)) - 0.3]); h = float(rr.uniform(1.8, 2.6))
            V, F, U, info = FR.palo_tondo(b_, b_ + np.array([rr.normal(0, 0.1), rr.normal(0, 0.1), h]), float(rr.uniform(0.16, 0.24)), SEME * 3 + k, lati=14, taglio="segato", nodi=5, storto=0.05, tile=(0.4, 0.7))
            G("corteccia").aggiungi(V, F, tinta_legno(V, SEME + k), U)
            top = b_ + np.array([0, 0, h]); Vh, Fh, _ = FR.blocco((0.55, 0.5, 0.35), 5, SEME + k, spigolo=0.85, rumore=0.25, fratture=0)
            G("corteccia").aggiungi(Vh + top, Fh, tinta_legno(Vh + top, SEME + k), FR.uv_box(Vh, FR.normali_vertici(Vh, Fh), 0.4))
            for q in range(int(rr.integers(6, 12))):                     # polloni dritti con le foglie (spogli d'inverno)
                an = rr.uniform(0, 6.28); L_ = rr.uniform(1.0, 2.2)
                P = np.linspace(top, top + np.array([math.cos(an) * L_ * 0.35, math.sin(an) * L_ * 0.35, L_]), 10) + rr.normal(0, 0.02, (10, 3))
                Vp, Fp, Up, _ = FR.verga(P, 0.025, 0.006, SEME + k * 20 + q, lati=6); G("verghe").aggiungi(Vp, Fp, np.ones((len(Vp), 3)), Up)
                if not NEVE:
                    pts = np.repeat(P[3:], 7, 0) + rr.normal(0, 0.1, (len(P[3:]) * 7, 3))
                    Vf, Ff, Cf = FR.foglie(pts, rr.normal(0, 1, (len(pts), 3)) + np.array([0, 0, 1]), rr.uniform(0.06, 0.1, len(pts)), SEME + q * 3 + k, tipo="salice",
                                           colori=[[0.38, 0.46, 0.25], [0.45, 0.52, 0.32], [0.33, 0.42, 0.22]])
                    G("foglie").aggiungi(Vf, Ff, Cf)
    if attorno == "orto":                                                # aiuole con cavoli e porri
        for x in np.arange(GX0 + 0.5, GX1 - 0.4, 1.5):
            for y in np.arange(1.45, 3.8, 0.42):
                xx = x + 0.5 + rr.normal(0, 0.04); yy = y + float(linea_y(xx)) + rr.normal(0, 0.04); c = np.array([xx, yy, float(zq(xx, yy)) + 0.02])
                if rr.random() < 0.65:
                    n_f = 16; an = np.linspace(0, 6.28 * 2.6, n_f); rad = np.linspace(0.03, 0.15, n_f)
                    pts = c[None] + np.stack([np.cos(an) * rad * 0.3, np.sin(an) * rad * 0.3, 0.05 + 0.12 * (1 - rad / 0.15)], -1)
                    nn = np.stack([np.cos(an) * rad * 4, np.sin(an) * rad * 4, np.ones(n_f) * 1.2], -1)
                    Vf, Ff, Cf = FR.foglie(pts, nn, 0.08 + rad * 1.2, SEME + int(xx * 100 + yy * 10), tipo="cavolo", colori=[[0.42, 0.55, 0.45], [0.36, 0.5, 0.4], [0.5, 0.6, 0.48]], piega=0.6)
                    G("foglie").aggiungi(Vf, Ff, Cf)
                else:
                    for q in range(3):
                        b2 = c + np.array([q * 0.07 - 0.07, 0, 0]); Vp, Fp, Up, _ = FR.verga(np.linspace(b2, b2 + np.array([0, 0, 0.18]), 4), 0.011, 0.01, SEME + q, lati=6)
                        G("foglie").aggiungi(Vp, Fp, lin([0.82, 0.84, 0.72]) * np.ones((len(Vp), 3)))
                        Vf, Ff, Cf = FR.foglie(np.repeat((b2 + np.array([0, 0, 0.16]))[None], 4, 0), np.array([[1, 0, 2], [-1, 0, 2], [0, 1, 2], [0, -1, 2]], float), np.full(4, 0.22), SEME + q, tipo="salice", colori=[[0.3, 0.42, 0.3]], piega=0.1)
                        G("foglie").aggiungi(Vf, Ff, Cf)
    if tipo == "argine_con_fosso" or attorno == "fosso":                 # acqua nel fondo del fosso e canne
        xs_ = np.arange(GX0, GX1 + 0.1, 0.25); Vw = []
        for x in xs_:
            y0 = float(linea_y(x)) - yf; zw = float(zq(x, y0)) + PF * 0.28
            for s_ in (-1, 1): Vw.append([x, y0 + s_ * LF * 0.22, zw])
        Vw = np.array(Vw); Fw = FR.griglia_facce(len(xs_), 2, chiuso=False)
        G("acqua" if not NEVE else "neve").aggiungi(Vw, Fw, (lin([0.12, 0.14, 0.1]) if not NEVE else lin([0.75, 0.8, 0.88])) * np.ones((len(Vw), 3)))
        for k in range(int(LUNGO * 2)):
            x = float(rr.uniform(GX0 + 0.3, GX1 - 0.3)); y0 = float(linea_y(x)) - yf + float(rr.choice([-1, 1])) * LF * rr.uniform(0.18, 0.3)
            V, F, C = FR.ciuffo_erba(np.array([x, y0, float(zq(x, y0))]), rr.uniform(0.6, 1.1), SEME + k, fili=7, colore=[0.42, 0.5, 0.26], secco=(0.7 if NEVE else 0.2))
            G("erba").aggiungi(V, F, C)

    # ================================================================ scrittura
    msu.scrivi(mat_suolo())
    for nome, m in MG.items(): m.scrivi(M(nome))
    ntri = sum(m.ntri for m in MG.values()) + msu.ntri
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "recinzione.blend"))
    G_ = REG["variabili"]["gruppi"]
    def voce(nome, valore):
        return {"variabile": G_.get(nome, nome), "valore": valore, "stato": "non si applica" if valore in (None, []) else "costruito", "valori_non_costruibili": []}
    R.registro["variabili"] = {k: voce(k, v) for k, v in {"tipo": tipo, "andamento": andamento, "aperture": aperture, "dettagli": dettagli, "addosso": addosso, "attorno": attorno,
                               "materia": materia, "rifinitura": rifinitura, "chiude": chiude}.items()}
    if attorno == "bestie": R.registro["variabili"]["attorno"]["nota"] = "le bestie sono creature a sé: qui le loro tracce (fango calpestato, orme, sterco, lana impigliata)"
    if attorno == "alberi_in_filare": R.registro["variabili"]["attorno"]["nota"] = "alberi capitozzati dietro la recinzione; l'albero intero è un'altra entità (albero.json)"
    t_ = lambda s: (s or "").replace("_", " ")
    righe = [f"{t_(tipo)} · {t_(andamento)} · {STATO}", f"alta {H:.2f} m · {t_(aperture)} · chiude {t_(chiude)}" + (f" · {t_(materia)}" if materia else ""),
             ", ".join(t_(x) for x in dettagli + [v for v in addosso if v != "niente"] + [attorno] + ([rifinitura] if rifinitura != "grezzo" else []))]
    json.dump({"seme": SEME, "tipo": tipo, "regole": R.registro, "avvisi": list(R.avvisi), "righe_pezzo": [x for x in righe if x], "quad": int(ntri),
               "ingombro_m": [GX1 - GX0, GY1 - GY0, max(H, 2.6) + 0.5]}, open(os.path.join(OUT, "recinzione.json"), "w"), indent=1, ensure_ascii=False, default=float)
    print("RECINZIONE OK", tipo, andamento, aperture, dettagli, addosso, attorno, materia, rifinitura, chiude, STATO, round(H, 2), "quad", ntri)
