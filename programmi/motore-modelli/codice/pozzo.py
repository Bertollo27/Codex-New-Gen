# Pozzo, fontana e abbeveratoio della piazza (ambienti del villaggio medievale, 25/12).
# Uso a sé:  python3 pozzo.py SEME CARTELLA      (SCHEDE='{"tipo":"pozzo_a_vera","vera":"tonda","sopra":"tettoia_a_due_falde"}')
#   -> CARTELLA/pozzo.blend + pozzo.json (registro: scelte, misure, variabili con stato, righe dell'etichetta)
# Struttura minima nel codice: il terreno attorno, l'opera che dà l'acqua (vera del pozzo, bilanciere, fontanella,
# vasca con cannella, sorgente col lavatoio, fontana di piazza), ciò che sta sopra (carrucola, arco, tettoia, cupola,
# coperchio), gli accessori, ciò che sta addosso e attorno. Frequenze, «sposta» e coerenze dalla scheda
# ricerca-reale/schede-variabili/pozzo.json; misure per tipo, tinte e danni dai casi reali in regole/pozzo.json.
# Casi reali (scansioni con le trame, riferimenti-reali/pozzo/): vera di Dinan (coronamento di conci a toro sbrecciati,
# licheni, colature), «Day 234» (lastre sottili, tettoia a due falde con saettoni), doghe rotte fra i sassi, «Poor Man's
# Well» (vasca a lastre), «Quellbrunnen» (sorgente a muro curvo). Centro dell'opera in (0, 0), terreno a z=0, si guarda da y<0.
import math, os, sys, json, glob
import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from muro import lin, smooth, vrum, faccia
import muro_facce as MF
from porta import _variabile, lastra, legno, ferro_col, immagine
import geo_acque as G


if __name__ == "__main__":
    import bpy, bmesh
    from schede import RegoleSchede, fattore_sposta
    from regole import RICERCA, CARTELLA_REGOLE
    SEME, OUT = int(sys.argv[-2]), sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _sc = json.loads(os.environ.get("SCHEDE", "{}") or "{}")
    R = RegoleSchede("pozzo", SEME, lusso=_sc.get("lusso"))
    SC = R._scelte; REG = json.load(open(os.path.join(CARTELLA_REGOLE, "pozzo.json"), encoding="utf-8"))
    MT = REG["misure_per_tipo"]; TI = REG["tinte"]
    sv = json.load(open(os.path.join(RICERCA, "schede-variabili", "pozzo.json"), encoding="utf-8"))
    CM = sv.get("caso_medio", "")
    contesto = {"V-LUS": R.scale.get("V-LUS"), "V-REG": SC.get("regione", "centro_europea"), "V-EPO": "basso_medioevo", "V-INS": SC.get("insediamento", "villaggio"),
                "V-CLI": SC.get("clima", "temperato"), "V-STG": SC.get("stagione", "estate"), "V-ABB": SC.get("abbandono", "abitato"),
                "V-MES": SC.get("mestiere"), "V-MET": SC.get("meteo"), "V-STA": SC.get("stato_scala")}
    USURA, ETA = R.cursori.get("usura", 1.0), R.cursori.get("eta", 1.0)
    mat_ = lambda n: json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", n + ".json"), encoding="utf-8"))
    rr = np.random.default_rng(SEME + 91)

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
    def insieme(nome, sez, vid, ammessi=None, vuoto=("niente", "nessuno")):
        if nome in SC: v = SC[nome]; v = v if isinstance(v, list) else [x for x in str(v).split(",") if x]
        else:
            r = R.caso(nome); v = [k for k, f in freq(sez, vid).items() if (ammessi is None or k in ammessi) and k not in vuoto and r.random() < f]
        return [x for x in v if x not in vuoto]

    # ---------------------------------------------------------------- scelte, con le coerenze della scheda
    tipo = estrai("tipo", "forma_base", "tipo")
    POZZO = tipo in ("pozzo_a_vera", "pozzo_a_bilanciere", "pozzo_con_argano_e_tettoia")
    FONTANA = not POZZO
    materia = estrai("materia", "materiali_finitura_decoro", "materiale",
                     ammessi=None if POZZO else ["pietra_locale", "conci_squadrati"] + (["mattoni"] if tipo == "sorgente_con_lavatoio" else []))
    if tipo in ("fontanella_a_calice", "fontana_monumentale_con_statua") and "materia" not in SC: materia = "conci_squadrati"     # pietra lavorata al tornio
    vera = None
    if POZZO:
        v_ok = ["di_doghe_o_tronco_cavo"] if materia == "legno" else ["tonda", "quadrata", "poligonale"]            # vera_e_materiale
        vera = estrai("vera", "forma_base", "vera", ammessi=v_ok)
        if vera == "di_doghe_o_tronco_cavo": materia = "legno"
    if POZZO and tipo == "pozzo_a_bilanciere": sopra = "niente"                                                   # sopra_e_tipo
    elif POZZO and tipo == "pozzo_con_argano_e_tettoia":
        sopra = estrai("sopra", "struttura", "sopra", ammessi=["tettoia_a_due_falde", "copertura_a_cupola"] if vera != "di_doghe_o_tronco_cavo" else ["tettoia_a_due_falde"])
    elif POZZO:
        s_ok = ["niente", "carrucola_su_due_pali", "arco_di_ferro", "tettoia_a_due_falde", "copertura_a_cupola", "coperchio_di_tavole"]
        if vera == "di_doghe_o_tronco_cavo": s_ok = ["niente", "carrucola_su_due_pali", "coperchio_di_tavole"]
        if vera == "quadrata": s_ok = [s for s in s_ok if s != "copertura_a_cupola"]
        sopra = estrai("sopra", "struttura", "sopra", ammessi=s_ok)
    else: sopra = None
    acc_ok = ["secchio_e_corda", "catena", "mestolo", "abbeveratoio_di_pietra", "lavatoio", "gradino_attorno"]
    if tipo == "pozzo_a_bilanciere": acc_ok = ["secchio_e_corda", "abbeveratoio_di_pietra", "lavatoio", "mestolo"]
    if FONTANA: acc_ok = ["mestolo", "abbeveratoio_di_pietra", "gradino_attorno"] + (["lavatoio"] if tipo != "sorgente_con_lavatoio" else [])   # fontana: niente secchio a corda
    if tipo == "fontana_monumentale_con_statua": acc_ok = ["mestolo", "gradino_attorno"]
    accessori = insieme("accessori", "struttura", "accessori", ammessi=acc_ok)
    if "catena" in accessori and "secchio_e_corda" not in accessori: accessori.append("secchio_e_corda")      # la catena regge il secchio
    if POZZO and sopra in ("carrucola_su_due_pali", "arco_di_ferro", "tettoia_a_due_falde", "copertura_a_cupola") and "secchio_e_corda" not in accessori and "accessori" not in SC:
        accessori.append("secchio_e_corda")                                                                     # chi ha la carrucola ha anche il secchio
    add_ok = None
    if FONTANA: add_ok = ["muschio_e_bagnato", "felci_e_capelvenere", "edicola_o_croce", "neve_o_ghiaccio", "pietre_sbreccate"]
    addosso = insieme("addosso", "sopra_addosso", "addosso", ammessi=add_ok)
    if "secchio_rotto_o_corda_marcia" in addosso and "secchio_e_corda" not in accessori: accessori.append("secchio_e_corda")
    if "neve_o_ghiaccio" in addosso: contesto["V-STG"] = "inverno"
    att_ok = None if tipo != "fontana_monumentale_con_statua" else ["selciato", "piazzetta", "panca", "albero_vicino"]
    attorno = estrai("attorno", "attorno", "attorno", ammessi=att_ok)
    dec_ok = ["nessuno", "segno_o_data", "stemma"]
    if FONTANA and tipo != "fontanella_a_calice": dec_ok += ["maschera_sulla_cannella"]
    if sopra == "tettoia_a_due_falde": dec_ok += ["intaglio_della_tettoia"]
    if materia == "legno": dec_ok = ["nessuno", "segno_o_data"] + (["intaglio_della_tettoia"] if sopra == "tettoia_a_due_falde" else [])
    decoro = estrai("decoro", "materiali_finitura_decoro", "decoro", ammessi=dec_ok)
    SBRECCATE = "pietre_sbreccate" in addosso; MUSCHIO = "muschio_e_bagnato" in addosso; NEVE = "neve_o_ghiaccio" in addosso
    ROTTO = "secchio_rotto_o_corda_marcia" in addosso
    ETAP = ETA * (1.6 if SBRECCATE else 1.0) * (1.5 if ROTTO else 1.0)

    # ---------------------------------------------------------------- materiali
    cand = sorted(glob.glob(os.path.join(CARTELLA_REGOLE, "materiali", "pietra-*.json")))
    cand = [c for c in cand if "ardesia" not in c] or cand
    PI = json.load(open(cand[int(R.caso("pietra").integers(len(cand)))], encoding="utf-8"))
    FM = json.load(open(os.path.join(CARTELLA_REGOLE, "muro.json"), encoding="utf-8"))["facce"]
    MAT = mat_("terracotta-mattone"); FE = mat_("metallo-ferro_battuto")
    LG = mat_(["legno-quercia", "legno-castagno", "legno-abete", "legno-olmo"][int(R.caso("legno").integers(4))]); LGQ = mat_("legno-quercia")
    rm = R.caso("misure_pozzo")
    U01 = lambda a: float(rm.uniform(*a))
    def misura_scheda(nome):
        v = next(x for x in sv["sezioni"]["misure"] if x["id"] == nome); return float(rm.triangular(v["campo"][0], v.get("moda", sum(v["campo"]) / 2), v["campo"][1]))
    FERRO_M = G.ferro_materiale("ferro", FE, 0.5 + 0.3 * min(ETA, 2) / 2)

    def materia_(o, colore, ruvido=0.85, metallo=0.0, emissione=0.0):
        m = bpy.data.materials.new("m"); m.use_nodes = True; p = m.node_tree.nodes["Principled BSDF"]
        p.inputs["Base Color"].default_value = (*lin(colore), 1); p.inputs["Roughness"].default_value = ruvido; p.inputs["Metallic"].default_value = metallo
        o.data.materials.append(m); return o

    # ---------------------------------------------------------------- superfici
    def sup_muratura(tipo_s, seme):
        def f(L, H, s_, du):
            U, V = np.meshgrid(np.arange(0, L + du / 2, du), np.arange(0, H + du / 2, du), indexing="ij"); r = np.random.default_rng(seme + s_)
            if tipo_s == "pietra_locale":
                corsi = "irregolari" if r.random() < 0.6 else "filari"
                dep, col = faccia(L, H, seme + s_, {"concio_h": r.uniform(0.11, 0.2), "concio_w_su_h": r.uniform(1.4, 2.2), "giunto_su_h": 0.08, "rilievo_su_h": 0.1, "pietra": PI}, du=du, corsi=corsi)[2:]
            elif tipo_s == "conci_squadrati":
                dep, col, _ = MF.pezzi(U, V, seme + s_, PI, MF.righe_conci(r, L, H, r.random() < 0.3, FM), 0.004, 0.003, 0.009, ruvido=0.0015)
            else:
                righe, _ = MF.righe_mattoni(r, L, H, "mattoni_a_fascia", FM)
                dep, col, _ = MF.pezzi(U, V, seme + s_, dict(MAT, tinte_b=[[k * 0.8 for k in t] for t in MAT["tinte"]]), righe, 0.005, 0.0012, 0.004)
            return U, V, dep, col
        return f

    def patina(fuori=True, umido_piede=True, sporco=1.0, licheni=1.0):
        """extra() per parete_tonda e facce piane: patina dei casi reali sul piano (U, V) della faccia (V = altezza)."""
        def ex(U, V, dep, col):
            Pw = np.stack([U * 0, U * 0, V], -1); Nw = np.zeros(U.shape + (3,)); Nw[..., 0] = 1
            col, dep = G.invecchia(col, dep, U, V, Pw, Nw, SEME + 3, ETAP, (0.7 if MUSCHIO else 0.15) if fuori else 0.0, licheni if fuori else 0.0,
                                   0.0, sporco * min(1.5, ETAP) * (1 - smooth(0, 0.8, V / max(V.max(), 1e-6)) * 0.5), 0.0)
            if umido_piede:
                pie = smooth(0.18 + 0.06 * vrum(U.shape, 50, SEME + 7), 0.0, V)
                col = col * (1 - 0.3 * pie[..., None])
            return dep, col
        return ex

    def colore_pietra(k, chips=0, bordo_secchio=None, licheni=1.0, sporco=1.0, mattone=False, liscia=False):
        """colore() per spazza(): tinta del concio k, scaglie sugli spigoli (vera di Dinan), patina, neve sulle facce in su."""
        def c(U, V, Pw, Nw, parte):
            r = np.random.default_rng(SEME * 31 + k)
            if mattone:
                t = lin(np.array(MAT["tinte"][k % len(MAT["tinte"])])) * (0.85 + 0.3 * r.random())
                col = t[None, None, :] * (1 + 0.08 * vrum(U.shape, 5, k + 3))[..., None]; dep = 0.0008 * vrum(U.shape, 3, k + 4)
            else:
                col = G.tinta_pietra(PI, U, V, SEME + k, k)
                dep = (0.0004 if liscia else 0.0012) * vrum(U.shape, 4, SEME + k) + (0.0006 if liscia else 0.0018) * vrum(U.shape, 14, SEME + k + 1)
            if chips and parte == "fianco":
                up = Nw[..., 2]
                def dove(U_, V_):
                    w = smooth(0.25, 0.75, np.abs(up)) * 0 + (1 - np.abs(np.abs(up) - 0.5) * 2) ** 2      # spigoli: normale a metà fra su e lato
                    if bordo_secchio is not None: w = w * (1 + 3 * bordo_secchio(Pw))
                    return np.clip(w, 0, None)
                d, fr = G.scheggiature(U, V, SEME * 7 + k, chips, (0.02, 0.07), (0.006, 0.022), dove)
                dep = dep + d; col = col * (1 + 0.28 * fr[..., None]) * (1 - 0.15 * smooth(-0.002, -0.015, d))[..., None]
            col, dep = G.invecchia(col, dep, U, V, Pw, Nw, SEME + k, ETAP, 0.55 if MUSCHIO else 0.1, licheni, 0.0, sporco * min(1.5, ETAP), 1.0 if NEVE else 0.0)
            return dep, col
        return c

    def colore_legno(k, mat=None, marcio=0.0, lungo_v=True, bagnato=0.0):
        def c(U, V, Pw, Nw, parte):
            col, dep = G.legno_fuori(U, V, mat or LG, SEME * 13 + k, ETAP, lungo_v=(parte == "fianco") == lungo_v, marcio=marcio, bagnato=bagnato)
            if parte != "fianco": col = col * 0.82                                                     # testa: fibra di testa più scura
            if NEVE:
                nv = smooth(0.45, 0.85, Nw[..., 2]) * smooth(-0.5, 0.4, vrum(U.shape, 20, k) + 0.6)
                col = col * (1 - nv[..., None]) + lin([0.93, 0.95, 0.98]) * nv[..., None]; dep = dep + 0.02 * nv
            return dep, col
        return c

    def colore_ferro(k, ruggine=0.6):
        def c(U, V, Pw, Nw, parte):
            return 0.0006 * vrum(U.shape, 4, k), ferro_col(FE, U, V, SEME + k, ruggine * min(1.4, 0.6 + 0.4 * ETAP))
        return c

    def trave(nome, A, B, w, h, k, mat=None, r=0.008, marcio=0.0, rotondo=False, su=(0, 0, 1), irregolare=0.0):
        """Trave squadrata (o palo tondo) di legno da A a B, sezione w×h."""
        if rotondo:
            n = 14; th = np.linspace(0, 2 * math.pi, n, endpoint=False); rg = np.random.default_rng(k)
            prof = np.stack([w / 2 * np.cos(th) * (1 + rg.normal(0, irregolare, n)), w / 2 * np.sin(th) * (1 + rg.normal(0, irregolare, n))], -1)
        else:
            prof = G.profilo_arrotondato(w, h, r)
        return G.spazza(nome, prof, G.percorso_retta(A, B, su), k, colore_legno(k, mat, marcio), passo=0.007, ridotto=0.3)

    def blocco_pietra(nome, centro, dx, dy, dz, k, ang=0.0, raggio=0.015, chips=0, liscia=False, licheni=1.0, rot_su=None):
        """Concio o lastra squadrata come spazzata (spigoli arrotondati veri, non sei facce separate)."""
        c = np.array(centro, float); d = np.array([math.cos(ang), math.sin(ang), 0.0])
        rg = np.random.default_rng(SEME * 17 + k); rs = list(raggio * rg.uniform(0.6, 1.5, 4))
        prof = G.profilo_arrotondato(dy, dz, rs)
        return G.spazza(nome, prof, G.percorso_retta(c - d * dx / 2, c + d * dx / 2), k, colore_pietra(k, chips, licheni=licheni, liscia=liscia), passo=0.008, ridotto=0.3)

    # ---------------------------------------------------------------- terreno attorno (casi reali: selciato a cerchio di «Day 234», anello di terra battuta di «Well in the woods»)
    LATO = 6.4 if tipo != "fontana_monumentale_con_statua" else 7.6
    if tipo == "sorgente_con_lavatoio": LATO = 7.2
    if tipo == "pozzo_a_bilanciere": LATO = 10.0                                    # il palo sta a 3-4,5 m dal pozzo: il terreno lo comprende
    BUCO = None                                                      # (raggio o poligono) dove il terreno si apre sul pozzo
    def terreno(buco_r=None, buco_poly=None, pendio=None):
        du = 0.02; X, Y = np.meshgrid(np.arange(-LATO / 2, LATO / 2 + du / 2, du), np.arange(-LATO / 2, LATO / 2 + du / 2, du), indexing="ij")
        sh = X.shape; r = np.hypot(X, Y); seme = SEME + 501
        Z = 0.03 * vrum(sh, 60, seme) + 0.01 * vrum(sh, 15, seme + 1)
        terra = lin(TI["terra"]); erba = lin(TI["erba"])
        col = erba * (1 + 0.15 * vrum(sh, 12, seme + 2) + 0.1 * vrum(sh, 3, seme + 3))[..., None]
        R0 = OPERA_R
        battuto = smooth(R0 + 1.4 + 0.3 * vrum(sh, 40, seme + 4), R0 + 0.1, r)                         # anello calpestato attorno (7c82001e)
        sentiero = smooth(0.55, 0.15, np.abs(X - 0.4 * np.sin(Y * 0.7))) * smooth(R0, R0 + 0.6, r) * (Y < 0)
        calp = np.clip(battuto + sentiero, 0, 1)
        col = col * (1 - calp[..., None]) + lin(TI["terra_battuta"]) * (1 + 0.12 * vrum(sh, 8, seme + 5))[..., None] * calp[..., None]
        if attorno == "fango" or contesto.get("V-MET") == "bagnato":
            fa = np.clip(calp * 1.2 + 0.3 * smooth(0.3, 1.2, vrum(sh, 30, seme + 6)), 0, 1)
            col = col * (1 - fa[..., None]) + lin(TI["fango"]) * (1 + 0.15 * vrum(sh, 6, seme + 7))[..., None] * fa[..., None]
            Z = Z - 0.015 * fa + 0.012 * fa * vrum(sh, 4, seme + 8)
        pav = np.zeros(sh)
        if attorno in ("selciato", "piazzetta"):
            RP = R0 + (1.4 if attorno == "selciato" else 2.6) + (0.25 * vrum(sh, 50, seme + 9) if attorno == "selciato" else 0)
            if attorno == "selciato":                                                                     # ciottoli a cerchio (27be621a)
                rg = np.random.default_rng(seme + 10); pts = []
                for rad in np.arange(R0 + 0.06, R0 + 3.0, 0.1):
                    n = int(2 * math.pi * rad / 0.1); th0 = rg.uniform(0, 6.3)
                    for i in range(n): th = th0 + 2 * math.pi * i / n; pts.append((rad * math.cos(th) + rg.normal(0, 0.012), rad * math.sin(th) + rg.normal(0, 0.012)))
                pts = np.array(pts); tr = cKDTree(pts); dd, ii = tr.query(np.c_[X.ravel(), Y.ravel()], k=2)
                b = ((dd[:, 1] - dd[:, 0]) / 2).reshape(sh); ii = ii[:, 0].reshape(sh); pav = smooth(RP + 0.05, RP - 0.05, r) * smooth(R0 - 0.05, R0 + 0.02, r)
                cupola = 0.025 * smooth(0.006, 0.035, b) ** 0.7; tinte = lin(np.array(PI["tinte"]))
                tc = tinte[rg.integers(0, len(tinte), len(pts))][ii] * rg.uniform(0.8, 1.15, len(pts))[ii][..., None]
                giunto = smooth(0.012, 0.004, b)
                cc = tc * (1 + 0.06 * vrum(sh, 3, seme + 11))[..., None]
                cc = cc * (1 - giunto[..., None]) + lin(TI["sabbia_giunti"]) * 0.7 * giunto[..., None]
                erbag = giunto * smooth(0.8, 1.6, vrum(sh, 15, seme + 12)) * (0.4 if attorno != "fango" else 0.1)
                cc = cc * (1 - erbag[..., None]) + erba * erbag[..., None]
                usura = smooth(R0 + 1.2, R0, r)                                                            # ciottoli lisciati vicino all'opera (USU-P01)
                Z = Z * (1 - pav) + pav * (0.03 + cupola * (1 - 0.4 * usura))
                col = col * (1 - pav[..., None]) + cc * pav[..., None]
            else:                                                                                           # lastre squadrate di piazza
                righe = MF.righe_conci(np.random.default_rng(seme + 13), LATO + 1, LATO + 1, False, {"concio_alto": [0.35, 0.55], "concio_lungo_su_alto": [1.0, 1.8]})
                dpv, cpv, _ = MF.pezzi(X + LATO / 2 + 0.5, Y + LATO / 2 + 0.5, seme + 14, PI, righe, 0.005, 0.003, 0.012, ruvido=0.001)
                pav = smooth(RP + 0.05, RP - 0.05, np.maximum(np.abs(X), np.abs(Y)) * 1.15) * smooth(R0 - 0.05, R0 + 0.02, r)
                Z = Z * (1 - pav) + pav * (0.035 + dpv); col = col * (1 - pav[..., None]) + cpv * pav[..., None]
        if NEVE:
            nv = smooth(-0.6, 0.3, vrum(sh, 25, seme + 15) + 0.5) * (1 - 0.6 * calp)
            col = col * (1 - nv[..., None]) + lin([0.92, 0.94, 0.97]) * nv[..., None]; Z = Z + 0.04 * nv
        if MUSCHIO or FONTANA:                                                                              # bagnato attorno all'opera
            bg = smooth(R0 + 0.9, R0 + 0.05, r) * (0.5 if MUSCHIO else 0.3)
            col = col * (1 - 0.35 * bg[..., None])
        if pendio is not None: Z = Z + pendio(X, Y)
        m = np.ones(sh, bool)
        if buco_r is not None: m = r > buco_r
        if buco_poly is not None: m = ~G.dentro_poligono(X, Y, buco_poly)
        posa = lambda U_, V_, d: np.stack([U_, V_, d], -1)
        o = lastra("terreno", X, Y, gaussian_filter(Z, 0.6), np.clip(col, 0, 1), posa, 0.25, maschera=m, ruvido=0.95)
        return o, (X, Y, gaussian_filter(Z, 0.6))
    def quota(TZ, x, y):
        X, Y, Z = TZ; du = X[1, 0] - X[0, 0]
        i = int(np.clip(round((x - X[0, 0]) / du), 0, X.shape[0] - 1)); j = int(np.clip(round((y - Y[0, 0]) / du), 0, X.shape[1] - 1)); return float(Z[i, j])

    # ---------------------------------------------------------------- pezzi piccoli
    def secchio(nome, centro, k, rotto=False, appeso=False, rovescio=False, acqua=True):
        """Secchio di doghe con due cerchi e il manico di ferro. Rotto: doghe spezzate ad altezze diverse e una mancante (c5885ff9)."""
        H = U01(MT["secchio"]["alto"]); Rb = U01(MT["secchio"]["bocca"]) / 2; Rf = Rb * 0.85; nd = int(2 * math.pi * Rb / 0.055)
        c = np.array(centro, float); objs = []; rg = np.random.default_rng(SEME * 5 + k)
        manca = int(rg.integers(nd)) if rotto else -1
        for i in range(nd):
            if i == manca: continue
            t0, t1 = 2 * math.pi * i / nd + 0.004, 2 * math.pi * (i + 1) / nd - 0.004; tm = (t0 + t1) / 2
            hh = H * (rg.uniform(0.35, 0.8) if rotto and rg.random() < 0.4 else 1.0)
            A = c + np.array([Rf * math.cos(tm), Rf * math.sin(tm), 0.0]); B = c + np.array([Rb * math.cos(tm), Rb * math.sin(tm), hh])
            w = 2 * Rb * math.sin((t1 - t0) / 2)
            prof = G.profilo_arrotondato(w, 0.012, 0.003)
            objs += G.spazza(f"{nome}_doga{i}", prof, G.percorso_retta(A, B, su=(math.cos(tm), math.sin(tm), 0)), k * 50 + i,
                             colore_legno(k * 50 + i, LGQ, marcio=0.6 if rotto else 0.1, bagnato=0.5), passo=0.006, ridotto=0.5)
        fondo = G.tornio(f"{nome}_fondo", [(0, 0.015), (Rf - 0.005, 0.015), (Rf - 0.005, 0.035), (0, 0.035)], k, colore_legno(k + 7, LGQ), passo=0.008)
        fondo.location = tuple(c); objs.append(fondo)
        for j, zz in enumerate((0.18, 0.8) if not rotto else (0.18,)):
            rz = Rf + (Rb - Rf) * zz + 0.004
            o = G.tornio(f"{nome}_cerchio{j}", [(rz, H * zz - 0.012), (rz + 0.003, H * zz - 0.01), (rz + 0.003, H * zz + 0.01), (rz, H * zz + 0.012)], k + j, colore_ferro(k + j), passo=0.004, metallo=0.6)
            o.location = tuple(c); objs.append(o)
        if not rotto:
            pts = [c + (Rb * math.cos(a_) * 1.03, 0, H * 0.82 + Rb * 1.1 * math.sin(a_)) for a_ in np.linspace(0, math.pi, 16)]
            objs.append(G.tubo(f"{nome}_manico", pts, 0.004, FE["colori"]["base"], materiale=FERRO_M, lati=6))
            if acqua and not rovescio: objs.append(G.acqua_piana(f"{nome}_acqua", [(c[0] + Rf * 0.95 * math.cos(t), c[1] + Rf * 0.95 * math.sin(t)) for t in np.linspace(0, 6.28, 20)], c[2] + H * 0.7, k, torbida=0.4, passo=0.01))
        if rovescio or rotto:
            par = bpy.data.objects.new(nome, None); bpy.context.scene.collection.objects.link(par)
            for o in objs: o.parent = par
            par.location = (0, 0, 0)
            if rotto:                                                                                         # a terra, coricato
                par.rotation_euler = (math.radians(rg.uniform(80, 95)), 0, rg.uniform(0, 6.3)); par.location = (0, 0, 0)
                for o in objs: o.location = (o.location[0] - c[0], o.location[1] - c[1], o.location[2] - c[2])
                par.location = (c[0], c[1], c[2] + Rb * 0.95)
        return H, Rb

    def corda(nome, punti, marcia=False, r=0.009):
        return G.tubo(nome, punti, r, TI["corda_marcia" if marcia else "corda"], torto=0.035, lati=8)

    def catena(nome, A, B, r=0.03):
        A, B = np.array(A, float), np.array(B, float); L = np.linalg.norm(B - A); n = int(L / (r * 1.5)); d = (B - A) / L
        for i in range(n):
            c = A + d * (i + 0.5) * r * 1.5
            bpy.ops.mesh.primitive_torus_add(major_radius=r * 0.55, minor_radius=r * 0.14, location=tuple(c), major_segments=10, minor_segments=5,
                                             rotation=(math.pi / 2, 0, (math.pi / 2) * (i % 2)))
            o = bpy.context.active_object; o.scale = (1, 1.5, 1); o.data.materials.append(FERRO_M)

    def carrucola(nome, centro, asse, r=0.12):
        """Puleggia di legno con gola, sul suo perno di ferro."""
        c = np.array(centro, float)
        o = G.tornio(nome, [(0.015, -0.025), (r, -0.025), (r, -0.012), (r - 0.025, 0), (r, 0.012), (r, 0.025), (0.015, 0.025)], 3, colore_legno(77, LGQ, lungo_v=False), passo=0.005)
        o.location = tuple(c); o.rotation_euler = (math.pi / 2, 0, asse); return o

    def felce(c, k, scala=1.0, verso=(0, -1, 0)):
        """Ciuffo di felci nelle fessure umide: fronde a pinne, curve verso fuori."""
        rg = np.random.default_rng(SEME * 3 + k); me = bpy.data.meshes.new("felce"); bm = bmesh.new()
        for f_ in range(int(rg.integers(4, 8))):
            az = math.atan2(verso[1], verso[0]) + rg.normal(0, 0.9); L = scala * rg.uniform(0.18, 0.35); n = 10
            for i in range(n):
                t = i / n; base = np.array(c) + np.array([math.cos(az) * L * t, math.sin(az) * L * t, L * (0.6 * t - 0.55 * t * t)])
                w = L * 0.22 * math.sin(math.pi * min(1, t * 1.15 + 0.05))
                for s in (-1, 1):
                    q = base + np.array([-math.sin(az), math.cos(az), 0]) * w * s
                    v = [bm.verts.new(tuple(base)), bm.verts.new(tuple(base + np.array([math.cos(az), math.sin(az), 0.2]) * L / n)), bm.verts.new(tuple(q - np.array([0, 0, 0.01])))]
                    bm.faces.new(v)
        bm.to_mesh(me); bm.free(); o = bpy.data.objects.new("felce", me); bpy.context.scene.collection.objects.link(o)
        materia_(o, [0.22, 0.36, 0.12] if not NEVE else [0.3, 0.33, 0.25], 0.7); return o

    def albero(c, k):
        """Tiglio o noce accanto alla piazza: tronco che si allarga al piede, rami che si dividono (Leonardo: Σd² ≈ d², E111), foglie a carte."""
        rg = np.random.default_rng(SEME * 11 + k); H = rg.uniform(5.5, 8.0); d0 = rg.uniform(0.32, 0.5)
        corteccia = [0.3, 0.27, 0.23]; foglie = []
        def ramo(p0, dirz, L, d, liv):
            p1 = p0 + dirz * L; pts = [p0 + dirz * L * t + rg.normal(0, 0.03 * L, 3) * (0 < t < 1) for t in np.linspace(0, 1, 6)]
            G.tubo(f"ramo{liv}", pts, np.linspace(d / 2, d / 2 * 0.72, 6), corteccia, lati=8 if liv < 2 else 5)
            if liv >= 3 or d < 0.04:
                for _ in range(int(60 * L) + 20): foglie.append(p1 + rg.normal(0, 0.45, 3) * [1, 1, 0.6])
                return
            for j in range(int(rg.integers(2, 4))):
                nd = d * (0.55 + 0.15 * rg.random()); dd = dirz + rg.normal(0, 0.6, 3); dd[2] = abs(dd[2]) + 0.25; dd /= np.linalg.norm(dd)
                ramo(p1, dd, L * rg.uniform(0.55, 0.75), nd, liv + 1)
        pie = [np.array(c) + np.array([0, 0, z]) for z in (-0.1, 0.25, H * 0.45)]
        G.tubo("tronco", pie, [d0 * 0.75, d0 / 2, d0 / 2 * 0.85], corteccia, lati=12)
        for j in range(3):
            dd = rg.normal(0, 0.5, 3); dd[2] = 0.8; dd /= np.linalg.norm(dd); ramo(pie[-1], dd, H * 0.3, d0 * 0.55, 1)
        me = bpy.data.meshes.new("foglie"); bm = bmesh.new()
        if contesto["V-STG"] != "inverno":
            for p in foglie:
                a_ = rg.uniform(0, 6.3); s = rg.uniform(0.07, 0.11); u = np.array([math.cos(a_), math.sin(a_), rg.normal(0, 0.4)]) * s; v = np.array([-u[1], u[0], s * 0.6])
                bm.faces.new([bm.verts.new(tuple(p)), bm.verts.new(tuple(p + u)), bm.verts.new(tuple(p + u + v)), bm.verts.new(tuple(p + v))])
        bm.to_mesh(me); bm.free(); o = bpy.data.objects.new("foglie", me); bpy.context.scene.collection.objects.link(o)
        materia_(o, [0.2, 0.33, 0.1] if contesto["V-STG"] != "autunno" else [0.6, 0.42, 0.12], 0.6)

    def albero_vero(c, k):
        """Albero vicino dal generatore degli alberi della libreria (albero.py, thread degli alberi): specie da piazza
        (tiglio, olmo, castagno giovani o un albero da frutto), stessa stagione del pozzo; se ne prendono fusto, radici e fogliame."""
        import subprocess, tempfile
        rg = np.random.default_rng(SEME * 11 + k)
        sp, et = [("tiglio", "giovane"), ("olmo", "giovane"), ("castagno", "giovane"), ("melo_pero_o_noce", "adulto"), ("tiglio", "adulto")][int(rg.integers(5))]
        out = tempfile.mkdtemp(prefix="albero_pozzo_")
        stg = {"primavera": "primavera_foglie_nuove_o_fiori", "autunno": "autunno_foglie_colorate", "inverno": "inverno_spoglio"}.get(contesto.get("V-STG"), "estate_piena_chioma")
        env = dict(os.environ, SCHEDE=json.dumps({"specie": sp, "età": et, "portamento": "isolato", "al_piede": "erba", "stagione": stg}), CONTESTO="{}")
        r_ = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "albero.py"), str(SEME * 7 + k), out],
                            env=env, capture_output=True, text=True, timeout=600)
        if "ALBERO OK" not in r_.stdout:
            R.avvisi.append("albero vicino non riuscito: " + (r_.stderr or r_.stdout)[-200:]); return albero(c, k)
        with bpy.data.libraries.load(os.path.join(out, "albero.blend")) as (src, dst): dst.objects = [n for n in src.objects if n not in ("erba", "terra")]
        for o in dst.objects:
            if o is None: continue
            bpy.context.scene.collection.objects.link(o); o.location = (o.location[0] + c[0], o.location[1] + c[1], o.location[2] + c[2])
        info = json.load(open(os.path.join(out, "albero.json"), encoding="utf-8"))
        MIS["albero_vicino"] = f"{sp.replace('_', ' ')} {et}, {info['ingombro_m'][2]:.1f} m"
        return info["ingombro_m"]

    def panca(c, ang, k):
        """Panca: tavola grossa su due ceppi di pietra."""
        d = np.array([math.cos(ang), math.sin(ang), 0]); L = rr.uniform(1.4, 1.9)
        for s in (-1, 1): blocco_pietra(f"ceppo{s}", np.array(c) + d * s * (L / 2 - 0.2) + (0, 0, 0.21), 0.22, 0.32, 0.42, 300 + s, ang, 0.03)
        A = np.array(c) + (0, 0, 0.46) - d * L / 2; B = np.array(c) + (0, 0, 0.46) + d * L / 2
        G.spazza("panca", G.profilo_arrotondato(0.32, 0.07, 0.012), G.percorso_retta(A, B), 310, colore_legno(310, LGQ), passo=0.007, ridotto=0.3)

    def vasca_a_lastre(nome, centro, ang, L, W, H, parete, k, acqua_z=None, lati_alti=None, beccuccio=None):
        """Vasca di lastre squadrate su un fondo (abbeveratoio, lavatoio, vasca della cannella: «Poor Man's Well»)."""
        c = np.array(centro, float); d = np.array([math.cos(ang), math.sin(ang), 0]); n = np.array([-d[1], d[0], 0])
        blocco_pietra(f"{nome}_fondo", c + (0, 0, 0.06), L, W, 0.12, k, ang, 0.01)
        for s in (-1, 1):
            blocco_pietra(f"{nome}_lungo{s}", c + n * s * (W / 2 - parete / 2) + (0, 0, H / 2), L, parete, H, k + 1 + s, ang, 0.018, chips=6 if SBRECCATE else 1)
            blocco_pietra(f"{nome}_testa{s}", c + d * s * (L / 2 - parete / 2) + (0, 0, H / 2 - 0.004), W - 2 * parete - 0.006, parete, H - 0.01, k + 5 + s, ang + math.pi / 2, 0.018, chips=4 if SBRECCATE else 0)
        az = acqua_z if acqua_z is not None else H - 0.08
        Li, Wi = L / 2 - parete - 0.002, W / 2 - parete - 0.002
        poly = [tuple(c + d * a_ * Li + n * b_ * Wi)[:2] for a_, b_ in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        anelli = [beccuccio] if beccuccio else []
        G.acqua_piana(f"{nome}_acqua", poly, c[2] + az, k, colore=lin(TI["acqua_vasca"]) * 3, torbida=0.45, anelli=anelli, passo=0.012)
        # alghe verdi e calcare sulla linea dell'acqua (dentro): una fascia sottile sulle pareti
        for s in (-1, 1):
            for (cc, ln, a2) in ((c + n * s * (Wi - 0.002), 2 * Li, ang), (c + d * s * (Li - 0.002), 2 * Wi, ang + math.pi / 2)):
                bpy.ops.mesh.primitive_cube_add(size=1, location=tuple(cc + (0, 0, az - 0.03))); o = bpy.context.active_object
                o.scale = (ln, 0.004, 0.07); o.rotation_euler = (0, 0, a2); materia_(o, [0.2, 0.3, 0.14], 0.6)
        return poly

    def maschera(c, ang, r, k):
        """Mascherone sulla cannella: volto in rilievo (fronte, occhi, naso, bocca aperta da cui esce il tubo)."""
        U, V = np.meshgrid(np.linspace(-r, r, 90), np.linspace(-r, r, 90), indexing="ij"); q = (U / r) ** 2 + (V / (r * 1.15)) ** 2
        dep = 0.035 * np.sqrt(np.clip(1 - q, 0, 1))
        for sx in (-1, 1):
            e = ((U - sx * 0.38 * r) / (0.16 * r)) ** 2 + ((V - 0.25 * r) / (0.1 * r)) ** 2; dep -= 0.008 * smooth(1, 0, e)
            br = ((U - sx * 0.38 * r) / (0.24 * r)) ** 2 + ((V - 0.42 * r) / (0.06 * r)) ** 2; dep += 0.006 * smooth(1, 0, br)
        naso = (U / (0.12 * r)) ** 2 + ((V - 0.02 * r) / (0.28 * r)) ** 2; dep += 0.012 * smooth(1, 0, naso)
        bocca = (U / (0.2 * r)) ** 2 + ((V + 0.38 * r) / (0.12 * r)) ** 2; dep -= 0.015 * smooth(1, 0, bocca)
        for sx in (-1, 1):
            g = ((U - sx * 0.55 * r) / (0.2 * r)) ** 2 + ((V + 0.15 * r) / (0.25 * r)) ** 2; dep += 0.006 * smooth(1, 0, g)
        col = G.tinta_pietra(PI, U, V, k, 2) * (1 - 0.4 * smooth(0, -0.01, dep - gaussian_filter(dep, 3)))[..., None]
        col = col * (1 - 0.3 * smooth(0, -0.3, V / r)[..., None] * 0.5)
        dd = np.array([math.cos(ang), math.sin(ang), 0]); nn = np.array([-math.sin(ang), math.cos(ang), 0]) * -1
        nn = np.array([math.sin(ang), -math.cos(ang), 0])                         # fuori dalla faccia su cui sta
        posa = lambda U_, V_, d_: np.array(c) + U_[..., None] * dd + V_[..., None] * np.array([0, 0, 1.0]) + d_[..., None] * nn
        lastra("maschera", U, V, dep, col, posa, 0.5, maschera=q < 1.02, ruvido=0.8)

    def incisione_data(dep, col, U, V, cu, cv, h=0.07):
        """Data incisa (cifre a sette segmenti), come nel camino: sul fianco di un concio."""
        cifre = {"1": "bc", "3": "abcdg", "4": "bcfg", "7": "abc", "2": "abged", "5": "afgcd"}
        anno = "1" + str(int(rr.integers(2, 5))) + str(int(rr.integers(0, 10))) + str(int(rr.integers(0, 10)))
        seg = {"a": ((0, 1), (1, 1)), "b": ((1, 1), (1, 0.5)), "c": ((1, 0.5), (1, 0)), "d": ((0, 0), (1, 0)), "e": ((0, 0), (0, 0.5)), "f": ((0, 0.5), (0, 1)), "g": ((0, 0.5), (1, 0.5))}
        for i, ch in enumerate(anno):
            ox = cu - 0.11 + i * 0.06
            for s in cifre.get(ch, "abcdef"):
                (a0, a1), (b0, b1) = seg[s]; A = np.array([ox + a0 * h * 0.5, cv + a1 * h - h / 2]); B = np.array([ox + b0 * h * 0.5, cv + b1 * h - h / 2])
                t = np.clip(((U - A[0]) * (B[0] - A[0]) + (V - A[1]) * (B[1] - A[1])) / (np.linalg.norm(B - A) ** 2 + 1e-9), 0, 1)
                dd = np.hypot(U - A[0] - t * (B[0] - A[0]), V - A[1] - t * (B[1] - A[1])); m = dd < 0.0045
                dep[m] -= 0.004; col[m] *= 0.6
        return anno

    def stemma_su(dep, col, U, V, cu, cv, s=0.09):
        """Scudo a punta in rilievo con una banda (stemma del signore o della comunità)."""
        x = (U - cu) / s; y = (V - cv) / s
        dentro = (np.abs(x) < 0.8) & (y < 0.9) & (y > -1.0 + np.abs(x) * 0.9 - 0.2) & ((y > 0) | (x ** 2 + (y * 0.9) ** 2 < 0.9))
        bordo = dentro & ~((np.abs(x) < 0.68) & (y < 0.78) & (y > -0.88 + np.abs(x) * 0.9 - 0.2))
        banda = dentro & (np.abs(x + y * 0.7) < 0.18)
        dep[dentro] += 0.006; dep[bordo] += 0.004; dep[banda] += 0.003; col[bordo] *= 0.85

    # ================================================================ l'opera
    OPERA_R = 0.8; SECCHIO_PUNTO = None; RIGHE = []; MIS = R.registro["misure"]
    HV = misura_scheda("altezza_vera") if POZZO else 0
    if POZZO:
        D = misura_scheda("diametro_esterno_vera"); SP = D * misura_scheda("spessore_su_diametro")
        if vera == "di_doghe_o_tronco_cavo": D = min(D, 1.35); SP = U01(MT["doghe"]["doga_spessa"])
        Ro = D / 2; Ri = Ro - SP; OPERA_R = Ro
        if vera == "poligonale": NL = int(rm.choice([6, 8]))
        elif vera == "quadrata": NL = 4
        else: NL = 0
        MIS.update({"diametro_vera": round(D, 2), "spessore_vera": round(SP, 2), "altezza_vera": round(HV, 2)})
        if NL: OPERA_R = Ro / math.cos(math.pi / NL)
        TZ_ = terreno(buco_r=Ri + 0.01)[1]
        z_acqua = -U01(MT["pozzo"]["acqua_sotto_terra"]); PROF = U01(MT["pozzo"]["profondo_visibile"])
        # ------------------------------------------------ vera di muratura
        if vera != "di_doghe_o_tronco_cavo":
            kind = {"pietra_locale": "conci_a_toro" if rm.random() < 0.55 else "lastre", "conci_squadrati": "conci_a_toro", "mattoni": "mattoni_a_coltello"}[materia]
            HC = U01(MT["pozzo"]["coronamento_alto"][kind]); SPORGE = U01(MT["pozzo"]["coronamento_sporge"]); HS = HV - HC
            MIS.update({"coronamento": kind, "coronamento_alto": round(HC, 2)})
            sup = sup_muratura(materia, SEME + 1)
            def bordo_secchio(Pw): return smooth(Ri + 0.06, Ri, np.hypot(Pw[..., 0], Pw[..., 1]))
            if NL == 0:
                G.parete_tonda("vera_fuori", Ro, -0.15, HS + 0.15, sup, SEME + 2, 1, extra=patina())
                G.parete_tonda("vera_dentro", Ri, -PROF, PROF + HS, sup, SEME + 3, -1, extra=lambda U, V, d, c: (d, c * (0.25 + 0.75 * smooth(PROF - 1.6, PROF + HS, V))[..., None]))
                # coronamento: conci a toro (Dinan) o lastre sottili (Day 234) o mattoni a coltello
                if kind == "mattoni_a_coltello":
                    Rm = (Ri + Ro) / 2; nb = int(2 * math.pi * Rm / 0.07)
                    for i in range(nb):
                        t0, t1 = 2 * math.pi * i / nb + 0.0035 / Rm, 2 * math.pi * (i + 1) / nb - 0.0035 / Rm
                        prof = G.profilo_arrotondato(SP + 2 * SPORGE, HC, 0.006) + [(Ri + Ro) / 2, HS + HC / 2]
                        G.spazza(f"coltello{i}", prof, G.percorso_anello(Rm, t0, t1), i, colore_pietra(i, 1 if SBRECCATE else 0, bordo_secchio, mattone=True), passo=0.008, ridotto=0.35)
                else:
                    Lc = U01(MT["pozzo"]["concio_lungo"]) * (1.0 if kind == "conci_a_toro" else 1.25)
                    nb = max(6, int(round(2 * math.pi * (Ri + Ro) / 2 / Lc))); cuts = np.sort(rm.uniform(0, 1, nb)) if kind == "lastre" else None
                    ang = 2 * math.pi * (np.cumsum(rm.uniform(0.75, 1.25, nb)) / 1.0); ang = np.r_[0, ang] / ang[-1] * 2 * math.pi + rm.uniform(0, 6.3)
                    data_k = int(rm.integers(nb)) if decoro in ("segno_o_data", "stemma") else -1
                    for i in range(nb):
                        gap = 0.006 / Ri; t0, t1 = ang[i] + gap, ang[i + 1] - gap
                        hh = HC * (rm.uniform(0.85, 1.15) if kind == "lastre" else rm.uniform(0.96, 1.04)); sp_o = SPORGE * rm.uniform(0.6, 1.4)
                        rs = [0.03, 0.06, 0.05, 0.02] if kind == "conci_a_toro" else [0.006, 0.015, 0.012, 0.006]
                        rs = list(np.array(rs) * rm.uniform(0.7, 1.4, 4) * (1 + 0.35 * min(ETAP, 2)))
                        prof = G.profilo_arrotondato(SP + sp_o + 0.01, hh, rs) + [Ri - 0.01 + (SP + sp_o + 0.01) / 2, HS + hh / 2]
                        ch = int((4 + 10 * SBRECCATE) * (hh * (t1 - t0) * Ro) / 0.05) + (1 if ETA > 1 else 0)
                        base_c = colore_pietra(100 + i, ch, bordo_secchio)
                        if i == data_k:
                            def cc(U, V, Pw, Nw, parte, base_c=base_c, i=i):
                                dep, col = base_c(U, V, Pw, Nw, parte)
                                if parte == "fianco":
                                    out = Nw[..., 0] * Pw[..., 0] + Nw[..., 1] * Pw[..., 1] > 0; vu = V.max() / 2; su_ = U[np.abs(Nw[..., 2]) < 0.2].mean() if (np.abs(Nw[..., 2]) < 0.2).any() else U.mean()
                                    # lato esterno: U lungo il profilo, V lungo il giro → disegno sul piano (V, U)
                                    sel = out & (np.abs(Nw[..., 2]) < 0.35)
                                    if sel.any():
                                        uu, vv = np.where(sel, V, -9), np.where(sel, U, -9)
                                        cu = V[sel].mean(); cv = U[sel].mean()
                                        if decoro == "segno_o_data": R.registro["scelte"]["data_incisa"] = incisione_data(dep, col, uu, vv, cu, cv, min(0.07, hh * 0.45))
                                        else: stemma_su(dep, col, uu, vv, cu, cv, min(0.09, hh * 0.42))
                                return dep, col
                            G.spazza(f"corona{i}", prof, G.percorso_anello((Ri + Ro) / 2, t0, t1), i, cc, passo=0.007, ridotto=0.3)
                        else:
                            G.spazza(f"corona{i}", prof, G.percorso_anello((Ri + Ro) / 2, t0, t1), i, base_c, passo=0.008, ridotto=0.3)
                    # letto di malta fra i conci (si vede nei giunti)
                    prof = G.profilo_arrotondato(SP - 0.02, HC * 0.85, 0.005) + [(Ri + Ro) / 2, HS + HC * 0.42]
                    G.spazza("malta_corona", prof, G.percorso_anello((Ri + Ro) / 2, 0, 2 * math.pi), 999,
                             lambda U, V, Pw, Nw, parte: (0.001 * vrum(U.shape, 5, 9), lin(PI["malta"]) * 0.8 * np.ones(U.shape + (3,))), passo=0.01, tappi=False, ridotto=0.2)
                ZTOP = HV
            else:
                # vera poligonale o quadrata: una faccia per lato, coronamento a lastre con giunti a ugnatura
                ap_o = Ro; ap_i = Ri; k_ = math.tan(math.pi / NL); rot0 = rm.uniform(0, 2 * math.pi / NL) if NL > 4 else math.pi / 4 * 0
                for s in range(NL):
                    th = rot0 + 2 * math.pi * s / NL; nrm = np.array([math.cos(th), math.sin(th), 0]); tg = np.array([-math.sin(th), math.cos(th), 0])
                    for nome_, ap, verso, z0, hh in (("fuori", ap_o, 1, -0.15, HS + 0.15), ("dentro", ap_i, -1, -PROF, PROF + HS)):
                        Ls = 2 * ap * k_; U, V, dep, col = sup(Ls, hh, s, 0.006)
                        if verso > 0: dep, col = patina()(U, V, dep, col)
                        else: col = col * (0.25 + 0.75 * smooth(PROF - 1.6, PROF + HS, V))[..., None]
                        O = nrm * ap - tg * ap * k_ * verso + (0, 0, z0)
                        G.griglia_in_blender(f"vera_{nome_}{s}", U, V, O + U[..., None] * tg * verso + V[..., None] * np.array([0, 0, 1.0]),
                                             np.broadcast_to(nrm * verso, U.shape + (3,)).copy(), dep, col, 0.2)
                    hh = HC * rm.uniform(0.96, 1.04); wv = SP + SPORGE + 0.01
                    rs = list(np.array([0.025, 0.05, 0.04, 0.02] if kind == "conci_a_toro" else [0.006, 0.014, 0.012, 0.006]) * rm.uniform(0.7, 1.4, 4))
                    prof = G.profilo_arrotondato(wv, hh, rs) + [wv / 2 - 0.01, HS + hh / 2]
                    f, _ = G.percorso_retta(nrm * ap_i - tg * ap_i * k_, nrm * ap_i + tg * ap_i * k_)
                    def fp(t, f=f, nrm=nrm):
                        P, T, N, B = f(t); return P, T, np.broadcast_to(nrm, N.shape).copy(), np.broadcast_to([0, 0, 1.0], B.shape).copy()
                    ch = int((4 + 10 * SBRECCATE) * 2 * ap_o * k_ * hh / 0.05)
                    G.spazza(f"corona{s}", prof, (fp, 2 * ap_i * k_), s, colore_pietra(200 + s, ch, bordo_secchio), passo=0.008, ridotto=0.3, smusso_testa=k_ * 0.995)
                ZTOP = HV
        else:
            # ------------------------------------------------ vera di doghe (c5885ff9): doghe, cerchi, cime spezzate, una mancante
            HS = HV; nd = int(2 * math.pi * Ro / U01(MT["doghe"]["doga_larga"])); ncer = int(rm.integers(*MT["doghe"]["cerchi"]) if not ROTTO else 0)
            rg = R.caso("doghe"); manca = set(rg.choice(nd, size=1 + int(ROTTO or SBRECCATE), replace=False)) if (ROTTO or SBRECCATE or ETA > 1.5) else set()
            G.parete_tonda("vera_dentro", Ri, -PROF, PROF - 0.02, sup_muratura("pietra_locale", SEME + 3), SEME + 3, -1,
                           extra=lambda U, V, d, c: (d, c * (0.2 + 0.6 * smooth(PROF - 1.5, PROF, V))[..., None]))
            for i in range(nd):
                if i in manca: continue
                t0, t1 = 2 * math.pi * i / nd + 0.003 / Ro, 2 * math.pi * (i + 1) / nd - 0.003 / Ro; tm = (t0 + t1) / 2
                rotta = (ROTTO or SBRECCATE or ETA > 1.2) and rg.random() < 0.35
                hh = HS * (rg.uniform(0.45, 0.85) if rotta else rg.uniform(0.97, 1.03))
                w = 2 * Ro * math.sin((t1 - t0) / 2); Rm_ = (Ri + Ro) / 2
                prof = G.profilo_arrotondato(w, SP, [0.004, 0.006, 0.006, 0.004])
                A = np.array([Rm_ * math.cos(tm), Rm_ * math.sin(tm), -0.2]); B = A + (0, 0, hh + 0.2)
                def dente(aa, bb, kk, hh=hh, rotta=rotta, i=i):
                    if kk == 0: return 0 * aa
                    if rotta: return 0.06 * np.abs(np.sin(bb * 90 + i)) + 0.03 * vrum(aa.shape, 2, i)                     # rottura a dente
                    return 0.004 * vrum(aa.shape, 2, i)
                G.spazza(f"doga{i}", prof, G.percorso_retta(A, B, su=(math.cos(tm), math.sin(tm), 0)), 400 + i,
                         colore_legno(400 + i, LGQ, marcio=(0.7 if rotta else 0.25) * min(ETAP, 2), bagnato=0.35), passo=0.006, ridotto=0.35, tappo_rilievo=dente)
            for j in range(ncer):
                zz = HS * (0.25 + 0.5 * j / max(ncer - 1, 1))
                o = G.tornio(f"cerchio{j}", [(Ro + 0.002, zz - 0.022), (Ro + 0.006, zz - 0.02), (Ro + 0.006, zz + 0.02), (Ro + 0.002, zz + 0.022)], j, colore_ferro(j, 0.8), passo=0.005, metallo=0.6)
            for i in range(int(rm.integers(6, 14))):                                                               # sassi attorno (c5885ff9)
                a_ = rm.uniform(0, 6.3); rad = Ro + rm.uniform(0.1, 0.9); s_ = rm.uniform(0.08, 0.2)
                G.sasso_vero(f"sasso{i}", (rad * math.cos(a_), rad * math.sin(a_), 0.0), s_ * 1.5, SEME * 50 + i, PI, ETAP, 0.6 if MUSCHIO else 0.15, a_)
            ZTOP = HS; MIS.update({"doghe": nd, "doghe_mancanti": len(manca), "cerchi": ncer})
        # ------------------------------------------------ acqua in fondo al pozzo
        G.acqua_piana("acqua_pozzo", [((Ri - 0.01) * math.cos(t), (Ri - 0.01) * math.sin(t)) for t in np.linspace(0, 6.28, 40)], z_acqua, SEME, colore=lin(TI["acqua_pozzo"]), torbida=0.85)
        MIS["acqua_sotto_terra"] = round(-z_acqua, 2)
        SECCHIO_PUNTO = np.array([0.0, 0.0, ZTOP])

    # ------------------------------------------------ sopra la vera
    PALI_SU = None; CORDA_ALTO = None
    def tettoia(con_argano):
        global CORDA_ALTO
        Hp = U01(MT["tettoia"]["pali_alti_sulla_vera"]); inc = math.radians(U01(MT["tettoia"]["falda_inclinata_gradi"])); sporto = U01(MT["tettoia"]["sporto"])
        xs = Ro + (0.0 if rm.random() < 0.5 else -SP / 2)                                                       # ritti fuori dalla vera o sul coronamento
        z0 = ZTOP if xs < Ro else 0.0; zt = ZTOP + Hp; w = 0.13
        for s in (-1, 1):
            trave(f"ritto{s}", (s * xs, 0, z0 - (0.0 if xs < Ro else 0.3)), (s * xs, 0, zt), w, w, 600 + s, marcio=0.2 if ETA > 1.3 else 0.0)
            trave(f"saettone{s}", (s * xs, 0, zt - 0.55), (s * (xs + 0.45), 0, zt), 0.07, 0.07, 610 + s)
            trave(f"saettone_b{s}", (s * xs, 0, zt - 0.55), (s * (xs - 0.4), 0, zt - 0.02), 0.07, 0.07, 615 + s)
        Lr = xs + 0.6; trave("catena", (-Lr, 0, zt + 0.04), (Lr, 0, zt + 0.04), 0.12, 0.14, 620)
        hcol = (Ro + sporto) * math.tan(inc); trave("monaco", (0, 0, zt + 0.1), (0, 0, zt + 0.1 + hcol * 0.9), 0.1, 0.1, 621)
        Lx = Lr + sporto; trave("colmo", (-Lx, 0, zt + 0.12 + hcol * 0.9), (Lx, 0, zt + 0.12 + hcol * 0.9), 0.11, 0.12, 622)
        zc = zt + 0.18 + hcol * 0.9; halfw = Ro + sporto + 0.15; Lf = halfw / math.cos(inc)
        for s in (-1, 1):                                                                                          # falde di tavole larghe (27be621a)
            trave(f"puntone{s}a", (-Lr + 0.05, 0, zc - 0.08), (-Lr + 0.05, s * halfw, zc - 0.08 - halfw * math.tan(inc)), 0.08, 0.1, 630 + s, su=(0, -s * math.sin(inc), math.cos(inc)))
            trave(f"puntone{s}b", (Lr - 0.05, 0, zc - 0.08), (Lr - 0.05, s * halfw, zc - 0.08 - halfw * math.tan(inc)), 0.08, 0.1, 632 + s, su=(0, -s * math.sin(inc), math.cos(inc)))
            nb = int(2 * Lx / rm.uniform(0.18, 0.28)); bw = 2 * Lx / nb
            for i in range(nb):
                x = -Lx + bw * (i + 0.5); A = np.array([x, 0.02 * s, zc]); B = np.array([x, s * halfw, zc - halfw * math.tan(inc)])
                pr = G.profilo_arrotondato(0.022, bw - 0.006, 0.004)
                f, L = G.percorso_retta(A, B, su=(0, -s * math.sin(inc), math.cos(inc)))
                def fp(t, f=f, i=i, s=s):                                                                          # tavola imbarcata (USU-L05 col tempo)
                    P, T, N, B_ = f(t); P = P + N * 0.0 + B_ * 0.0
                    return P, T, N, B_
                def rot(U, V, i=i):
                    return 0.004 * min(ETAP, 2) * np.sin(U * 40) ** 2
                intaglio = decoro == "intaglio_della_tettoia"
                G.spazza(f"tavola{s}_{i}", pr, (fp, L), 700 + i * 2 + s, colore_legno(700 + i * 2 + s, LG, marcio=0.25 * max(0, ETAP - 0.8)), passo=0.008, ridotto=0.3, rilievo=rot,
                         tappo_rilievo=(lambda aa, bb, kk: (0.05 * (np.abs(np.sin(bb * 25)) if kk == 1 else 0) * aa * 0)) if not intaglio else None)
            if decoro == "intaglio_della_tettoia":                                                                 # mantovana intagliata sul bordo della falda
                for side in (-1, 1):
                    x0 = side * (Lx + 0.02); P0 = np.array([x0, 0, zc + 0.03]); P1 = np.array([x0, s * halfw, zc + 0.03 - halfw * math.tan(inc)])
                    nn = int(np.linalg.norm(P1 - P0) / 0.12)
                    for q in range(nn):
                        c_ = P0 + (P1 - P0) * (q + 0.5) / nn
                        bpy.ops.mesh.primitive_cylinder_add(radius=0.05, depth=0.025, location=tuple(c_ - np.array([0, 0, 0.08])), rotation=(0, math.pi / 2, 0), vertices=10)
                        colore_ = colore_legno(800 + q, LG); materia_(bpy.context.active_object, [0.38, 0.32, 0.25])
        G.spazza("cappa_colmo", G.profilo_arrotondato(0.18, 0.03, 0.006), G.percorso_retta((-Lx - 0.02, 0, zc + 0.03), (Lx + 0.02, 0, zc + 0.03)), 690, colore_legno(690, LG), passo=0.008)
        if con_argano:                                                                                             # rullo con la manovella e la corda avvolta
            ra = 0.09; zr = ZTOP + Hp * 0.55
            o = G.tornio("rullo", [(0.03, -xs + 0.07), (ra, -xs + 0.07), (ra, xs - 0.07), (0.03, xs - 0.07)], 5, colore_legno(640, LGQ, lungo_v=False), passo=0.008)
            o.rotation_euler = (0, math.pi / 2, 0); o.location = (0, 0, zr)
            spire = [(x, (ra + 0.009) * math.cos(x * 70), zr + (ra + 0.009) * math.sin(x * 70)) for x in np.linspace(-xs * 0.5, xs * 0.35, 300)]
            corda("corda_avvolta", spire, ROTTO)
            mx = xs + 0.08
            G.tubo("manovella", [(mx - 0.2, 0, zr), (mx + 0.06, 0, zr), (mx + 0.06, 0, zr - 0.32), (mx + 0.22, 0, zr - 0.32)], 0.014, FE["colori"]["base"], materiale=FERRO_M, lati=8)
            return np.array([0, ra + 0.009, zr])
        carrucola("carrucola", (0, 0, zt - 0.15), 0, 0.12)
        G.tubo("staffa", [(0, 0, zt), (0, 0, zt - 0.15)], 0.012, FE["colori"]["base"], materiale=FERRO_M)
        return np.array([0, 0.12, zt - 0.15])

    if POZZO and tipo != "pozzo_a_bilanciere":
        if sopra == "tettoia_a_due_falde" or (tipo == "pozzo_con_argano_e_tettoia" and sopra != "copertura_a_cupola"):
            CORDA_ALTO = tettoia(tipo == "pozzo_con_argano_e_tettoia")
        elif sopra == "carrucola_su_due_pali":
            Hp = rm.uniform(1.25, 1.6); xs = Ro + 0.12                                          # 27be621a: pali poco sopra la testa
            for s in (-1, 1): trave(f"palo{s}", (s * xs, 0, -0.4), (s * xs + rm.normal(0, 0.03), rm.normal(0, 0.03), ZTOP + Hp), 0.13, 0.13, 650 + s, rotondo=True, irregolare=0.04)
            trave("traversa", (-xs - 0.12, 0, ZTOP + Hp - 0.05), (xs + 0.12, 0, ZTOP + Hp - 0.08), 0.1, 0.1, 652, rotondo=True, irregolare=0.03)
            carrucola("carrucola", (0, 0, ZTOP + Hp - 0.25), 0, 0.11); G.tubo("staffa", [(0, 0, ZTOP + Hp - 0.1), (0, 0, ZTOP + Hp - 0.25)], 0.012, FE["colori"]["base"], materiale=FERRO_M)
            CORDA_ALTO = np.array([0, 0.11, ZTOP + Hp - 0.25])
        elif sopra == "arco_di_ferro":                                                                              # arco battuto con le volute
            Ha = rm.uniform(1.3, 1.7); xs = Ri + SP * 0.5; pts = []
            for t in np.linspace(0, 1, 40):
                x = -xs + 2 * xs * t; pts.append((x, 0, ZTOP + Ha * (1 - (2 * t - 1) ** 4) * 0.35 + Ha * 0.65 * (1 - (2 * t - 1) ** 2) ** 0.5))
            pts = [(-xs, 0, ZTOP)] + pts + [(xs, 0, ZTOP)]
            G.tubo("arco", pts, 0.016, FE["colori"]["base"], materiale=FERRO_M, lati=4)
            for s in (-1, 1):
                sp_ = [(s * (xs - 0.05 - 0.17 * (1 - t) * (0.5 + 0.5 * math.cos(t * 9))), 0, ZTOP + 0.45 + 0.17 * (1 - t) * math.sin(t * 9) + t * 0.3) for t in np.linspace(0, 1, 40)]
                G.tubo(f"voluta{s}", sp_, 0.008, FE["colori"]["base"], materiale=FERRO_M, lati=4)
            ztop = max(p[2] for p in pts); carrucola("carrucola", (0, 0, ztop - 0.2), 0, 0.1)
            G.tubo("staffa", [(0, 0, ztop), (0, 0, ztop - 0.2)], 0.01, FE["colori"]["base"], materiale=FERRO_M); CORDA_ALTO = np.array([0, 0.1, ztop - 0.2])
            if "edicola_o_croce" in addosso:
                G.tubo("croce_v", [(0, 0, ztop), (0, 0, ztop + 0.35)], 0.01, FE["colori"]["base"], materiale=FERRO_M, lati=4)
                G.tubo("croce_o", [(-0.1, 0, ztop + 0.25), (0.1, 0, ztop + 0.25)], 0.01, FE["colori"]["base"], materiale=FERRO_M, lati=4)
        elif sopra == "copertura_a_cupola":                                                                         # quattro pilastrini e cupoletta di conci
            Hp = rm.uniform(1.5, 1.9); xs = Ri + SP / 2
            for s in range(4):
                a_ = math.pi / 4 + s * math.pi / 2
                blocco_pietra(f"pilastrino{s}", (xs * math.cos(a_), xs * math.sin(a_), ZTOP + Hp / 2), Hp, min(SP, 0.22), min(SP, 0.22), 660 + s, a_ + math.pi / 2, 0.012, liscia=True,
                              rot_su=None) if False else None
                c_ = np.array([xs * math.cos(a_), xs * math.sin(a_), 0])
                G.spazza(f"pilastrino{s}", G.profilo_arrotondato(min(SP, 0.2), min(SP, 0.2), 0.012), G.percorso_retta(c_ + (0, 0, ZTOP), c_ + (0, 0, ZTOP + Hp), su=(1, 0, 0)),
                         660 + s, colore_pietra(660 + s, 3 if SBRECCATE else 0, liscia=True), passo=0.008, ridotto=0.3)
            zc = ZTOP + Hp; Rd = xs + 0.2
            prof = [(0.001, zc + Rd * 0.9)] + [(Rd * math.sin(t), zc + Rd * 0.9 * math.cos(t)) for t in np.linspace(0.05, math.pi / 2, 30)] + [(Rd, zc - 0.08), (Rd - 0.15, zc - 0.08), (0.001, zc - 0.02)]
            prof = prof[::-1]
            def cup(U, V, Pw, Nw, parte):
                righe = MF.righe_conci(np.random.default_rng(SEME + 5), V.max() + 0.1, U.max() + 0.1, False, {"concio_alto": [0.14, 0.2], "concio_lungo_su_alto": [1.4, 2.2]})
                dep, col, _ = MF.pezzi(V, U, SEME + 6, PI, righe, 0.004, 0.003, 0.008, ruvido=0.001)
                col, dep = G.invecchia(col, dep, U, V, Pw, Nw, SEME + 7, ETAP, 0.6 if MUSCHIO else 0.2, 1.2, 0, 0.6, 1.0 if NEVE else 0.0); return dep, col
            G.tornio("cupola", prof, 8, cup, passo=0.01, ridotto=0.3)
            o = G.tornio("pigna", [(0.001, 0), (0.06, 0.02), (0.07, 0.1), (0.04, 0.2), (0.001, 0.26)], 9, colore_pietra(9, liscia=True), passo=0.006)
            o.location = (0, 0, zc + Rd * 0.9 - 0.01)
            carrucola("carrucola", (0, 0, zc - 0.25), 0, 0.1); G.tubo("staffa", [(0, 0, zc - 0.05), (0, 0, zc - 0.25)], 0.012, FE["colori"]["base"], materiale=FERRO_M)
            CORDA_ALTO = np.array([0, 0.1, zc - 0.25])
        elif sopra == "coperchio_di_tavole":                                                                         # coperchio di tavole, una metà sollevata
            nb = int(2 * Ro / 0.16); bw = 2 * Ro / nb; aperto = rm.random() < 0.5
            for i in range(nb):
                y = -Ro + bw * (i + 0.5); half = math.sqrt(max(Ro ** 2 - y ** 2, 0.01)) + 0.02
                if aperto and y > 0: continue
                trave(f"coperchio{i}", (-half, y, ZTOP + 0.012), (half, y, ZTOP + 0.012), bw - 0.006, 0.024, 670 + i, LG)
            for x in (-Ro * 0.5, Ro * 0.5): trave(f"traverso{x:.1f}", (x, -Ro + 0.05, ZTOP + 0.04), (x, 0 if aperto else Ro - 0.05, ZTOP + 0.04), 0.07, 0.03, 680 + int(x * 10), LG)
            G.tubo("maniglia", [(-0.1, -Ro * 0.4, ZTOP + 0.05), (-0.1, -Ro * 0.4, ZTOP + 0.11), (0.1, -Ro * 0.4, ZTOP + 0.11), (0.1, -Ro * 0.4, ZTOP + 0.05)], 0.008, FE["colori"]["base"], materiale=FERRO_M)

    # ------------------------------------------------ bilanciere (shaduf): forcella, pertica, contrappeso, asta col secchio
    if tipo == "pozzo_a_bilanciere":
        Hp = U01(MT["bilanciere"]["palo_alto"]); Lp = U01(MT["bilanciere"]["pertica_lunga"]); fr_ = U01(MT["bilanciere"]["fulcro_su_pertica"])
        Ll = Lp * (1 - fr_)                                                                                         # braccio lungo, verso il pozzo
        # posa: alzata (secchio fuori, contrappeso a terra) o abbassata (secchio nel pozzo); la punta sta SEMPRE sopra il centro
        # posa a riposo (alzata): il contrappeso tira giù la coda, la punta sta in alto e il secchio pende fuori sopra la vera;
        # posa abbassata: la punta scende sopra la vera e l'asta entra nel pozzo. La punta sta SEMPRE sopra il centro.
        alzata = rm.random() < 0.6; L_asta = rm.uniform(2.2, 3.0)
        z_punta = (ZTOP + 0.5 + 0.45 + L_asta) if alzata else (ZTOP + rm.uniform(0.35, 0.6))
        dzp = float(np.clip(z_punta - Hp, -0.75 * Ll, 0.75 * Ll)); reach = math.sqrt(Ll ** 2 - dzp ** 2)
        reach = min(max(reach, Ro + 0.9), LATO / 2 - 0.5); dzp = math.copysign(math.sqrt(max(Ll ** 2 - reach ** 2, 0.0)), dzp)
        az = rm.uniform(0, 2 * math.pi); d_lungo = np.array([-math.cos(az), -math.sin(az), 0.0])                  # dal palo verso il pozzo
        top = -d_lungo * reach + np.array([0, 0, Hp]); px, py = top[0], top[1]
        tip = top + d_lungo * reach + np.array([0, 0, dzp])                                                       # = (0, 0, Hp + dzp)
        tail = top - (tip - top) * fr_ / (1 - fr_)
        n_l = np.array([-d_lungo[1], d_lungo[0], 0.0])                                                            # di lato alla pertica
        trave("forcella", (px, py, -0.5), top - (0, 0, 0.28), 0.22, 0.22, 690, rotondo=True, irregolare=0.05)
        for s in (-1, 1): trave(f"rebbio{s}", top - (0, 0, 0.3), top + n_l * s * 0.13 + (0, 0, 0.14), 0.1, 0.1, 691 + s, rotondo=True, irregolare=0.06)
        G.tubo("perno", [top - n_l * 0.17, top + n_l * 0.17], 0.016, FE["colori"]["base"], materiale=FERRO_M)
        # pertica: tronco che si rastrema verso la punta (0,15 m al contrappeso, 0,09 m in punta)
        trave("pertica", tail, top, 0.15, 0.15, 693, rotondo=True, irregolare=0.03)
        trave("pertica_punta", top - d_lungo * 0.05, tip, 0.11, 0.11, 694, rotondo=True, irregolare=0.04)
        # contrappeso: pietre vere legate sotto la coda (posa alzata: quasi a terra)
        dcoda = (tail - top) / np.linalg.norm(tail - top)
        for j in range(int(rm.integers(2, 4))):
            cp = top + dcoda * (np.linalg.norm(tail - top) * (0.72 + 0.12 * j)) - np.array([0, 0, 0.2])
            G.sasso_vero(f"contrappeso{j}", cp - np.array([0, 0, 0.12]), rm.uniform(0.3, 0.42), SEME * 60 + j, PI, ETAP, 0.0, az + j, affonda=0.0)
            corda(f"legaccio{j}", [cp + n_l * 0.17 + (0, 0, 0.22), cp + n_l * 0.2 - (0, 0, 0.05), cp - (0, 0, 0.2),
                                   cp - n_l * 0.2 - (0, 0, 0.05), cp - n_l * 0.17 + (0, 0, 0.22)], r=0.009)
        corda("legatura_punta", [tip + n_l * 0.05 + (0, 0, 0.03), tip - n_l * 0.05 + (0, 0, 0.03)], r=0.008)
        if alzata: L_asta = tip[2] - (ZTOP + 0.55)                                   # il secchio pende appena sopra il bordo
        bottom = tip - np.array([0, 0, L_asta])
        trave("asta", tip, bottom, 0.05, 0.05, 699, rotondo=True)
        CORDA_ALTO = None; SECCHIO_PUNTO = bottom
        MIS.update({"palo_alto": round(Hp, 2), "pertica": round(Lp, 2), "posa_bilanciere": "alzata" if alzata else "abbassata"})

    # ================================================================ fontane
    BECCUCCIO = None
    def cannella(A, d, lungo=0.22, k=0):
        """Cannella di ferro o di bronzo che esce dal muro o dal ceppo, col getto che cade."""
        A = np.array(A, float); B = A + np.array(d) * lungo - (0, 0, 0.02)
        bronzo = rm.random() < 0.5; col = TI["bronzo"] if bronzo else FE["colori"]["base"]
        m = bpy.data.materials.new("cannella"); m.use_nodes = True; p = m.node_tree.nodes["Principled BSDF"]
        p.inputs["Base Color"].default_value = (*lin(np.array(col) * 0.7 + np.array(TI["verderame"]) * 0.3 * bronzo), 1); p.inputs["Metallic"].default_value = 0.8; p.inputs["Roughness"].default_value = 0.45
        G.tubo("cannella", [A, A + np.array(d) * lungo * 0.7, B], 0.016, col, materiale=m, lati=10)
        if NEVE: G.tubo("ghiacciolo", [B, B - (0, 0, 0.18)], [0.012, 0.002], (0.9, 0.95, 1.0), materiale=G.materiale_acqua("ghiaccio", (0.85, 0.9, 0.95), 0.2, 0.1), lati=6)
        return B
    if FONTANA:
        if tipo == "fontanella_a_calice":
            H = U01(MT["calice"]["alto"]); qv = U01(MT["calice"]["vasca_a_quota"]); Dp = H / rm.uniform(1.3, 2.5) / 1.25; Dp = max(Dp, 0.45)
            Rp = Dp / 2; Rf = Rp * U01(MT["calice"]["fusto_su_piede"]); Rv = Rp * U01(MT["calice"]["vasca_su_piede"]); zv = H * qv
            prof = [(0.001, 0), (Rp, 0), (Rp, 0.1), (Rp * 0.92, 0.13), (Rp * 0.92, 0.2), (Rf * 1.25, 0.26), (Rf, 0.34), (Rf * 0.96, zv - 0.22), (Rf * 1.1, zv - 0.15),
                    (Rv * 0.7, zv - 0.08), (Rv, zv - 0.01), (Rv, zv + 0.06), (Rv - 0.04, zv + 0.065), (Rv - 0.05, zv + 0.02), (Rv * 0.5, zv - 0.04), (0.001, zv - 0.05)]
            OPERA_R = Rp + 0.1; terreno()
            def cal(U, V, Pw, Nw, parte):
                col = G.tinta_pietra(PI, U, V, SEME + 1, 1); dep = 0.0008 * vrum(U.shape, 4, 3) + 0.001 * vrum(U.shape, 15, 4)
                if SBRECCATE:
                    d, fr = G.scheggiature(U, V, SEME + 9, 12, (0.02, 0.05), (0.005, 0.015), lambda U_, V_: smooth(zv - 0.05, zv + 0.06, Pw[..., 2]) + 0.3)
                    dep += d; col = col * (1 + 0.28 * fr[..., None])
                col, dep = G.invecchia(col, dep, U, V, Pw, Nw, SEME + 2, ETAP, 0.6 if MUSCHIO else 0.15, 1.0, 0.0, 0.8, 1.0 if NEVE else 0.0)
                bag = smooth(zv - 0.02, zv - 0.4, Pw[..., 2]) * smooth(0.0, 0.3, Pw[..., 2]) * 0.0
                return dep, col
            G.tornio("calice", prof, 1, cal, passo=0.007, ridotto=0.35)
            G.acqua_piana("acqua_calice", [((Rv - 0.05) * math.cos(t), (Rv - 0.05) * math.sin(t)) for t in np.linspace(0, 6.28, 40)], zv + 0.035, SEME, colore=lin(TI["acqua_vasca"]) * 3, torbida=0.4, anelli=[(0, 0, 1.0)])
            o = G.tornio("bottone", [(0.001, zv - 0.03), (0.05, zv - 0.03), (0.045, zv + 0.12), (0.03, zv + 0.15), (0.001, zv + 0.16)], 2, colore_pietra(2, liscia=True), passo=0.006)
            G.getto("zampillo", (0, 0, zv + 0.16), (0.15, 0, 1), 0.9, zv + 0.035, r=0.005)
            MIS.update({"alto": round(H, 2), "piede": round(Dp, 2), "vasca": round(2 * Rv, 2), "vasca_a_quota": round(qv, 2)}); ZTOP = H
        elif tipo == "fontana_a_vasca_con_cannella":
            M_ = MT["vasca_cannella"]; L_, W_, H_, pa = U01(M_["lunga"]), U01(M_["larga"]), U01(M_["alta"]), U01(M_["parete"]); Hp = U01(M_["pilastro_alto"])
            OPERA_R = L_ / 2 + 0.3; terreno()
            c0 = np.array([0, 0, 0.0]); impatto = (0.0, W_ / 2 - pa - 0.18, 1.0)
            vasca_a_lastre("vasca", c0, 0, L_, W_, H_, pa, 30, beccuccio=impatto)
            py = W_ / 2 + 0.2
            blocco_pietra("ceppo", (0, py, Hp / 2), 0.42, 0.38, Hp, 40, 0.0, 0.02, chips=6 if SBRECCATE else 1)
            blocco_pietra("cappello", (0, py, Hp + 0.06), 0.52, 0.48, 0.12, 41, 0.0, 0.03, chips=4 if SBRECCATE else 0)
            B = cannella((0, py - 0.19, H_ + 0.32), (0, -1, 0), 0.24); G.getto("getto", B, (0, -1, -0.1), 0.6, H_ - 0.08, r=0.009)
            if decoro == "maschera_sulla_cannella": maschera((0, py - 0.19, H_ + 0.32), 0.0, 0.13, 42)
            if decoro in ("stemma", "segno_o_data"):
                U, V = np.meshgrid(np.linspace(-0.16, 0.16, 70), np.linspace(-0.16, 0.16, 70), indexing="ij"); dep = np.zeros(U.shape); col = G.tinta_pietra(PI, U, V, 43, 3)
                if decoro == "stemma": stemma_su(dep, col, U, V, 0, 0, 0.12)
                else: R.registro["scelte"]["data_incisa"] = incisione_data(dep, col, U, V, 0, 0, 0.06)
                lastra("targa", U, V, dep, col, lambda U_, V_, d_: np.stack([U_, py - 0.191 - d_, Hp - 0.3 + V_], -1), 0.6, ruvido=0.8)
            # troppopieno che scola a terra: rivolo e pozzanghera
            G.acqua_piana("pozzanghera", [(L_ / 2 + 0.05 + 0.35 * math.cos(t), 0.4 * math.sin(t) * 0.6) for t in np.linspace(0, 6.28, 24)], 0.012, SEME + 3, torbida=0.6, passo=0.02)
            MIS.update({"vasca": f"{L_:.2f}×{W_:.2f}×{H_:.2f}", "ceppo_alto": round(Hp, 2)}); ZTOP = Hp
        elif tipo == "sorgente_con_lavatoio":
            M_ = MT["lavatoio"]; Hm = U01(M_["muro_alto"]); Lv = U01(M_["vasca_lunga"]); Wv = U01(M_["vasca_larga"]); Rw = rm.uniform(2.2, 3.0); arco = math.radians(rm.uniform(60, 95))
            OPERA_R = 1.6; yw = 1.2                                                                                    # muro curvo che tiene il pendio (5d504f06)
            pend = lambda X, Y: 1.2 * smooth(yw - 0.3, yw + 2.5, Y + 0.0 * X) * (1 + 0.1 * vrum(X.shape, 40, 3))
            terreno(pendio=pend)
            sup = sup_muratura(materia, SEME + 1); t0 = math.pi / 2 - arco / 2; t1 = math.pi / 2 + arco / 2
            def parete(nome, Rr, verso, z0, hh):
                o = G.parete_tonda(nome, Rr, z0, hh, sup, SEME + 7, verso, giri=(t0, t1), extra=patina(umido_piede=True, sporco=1.4))
                o.location = (0, yw - Rw * 0 - Rr * 0, 0); return o
            cy = yw + Rw * 0.0
            for nome, Rr, verso in (("muro_fronte", Rw, -1), ("muro_retro", Rw + 0.5, 1)):
                o = G.parete_tonda(nome, Rr, -0.2, Hm + 0.2, sup, SEME + (7 if verso < 0 else 8), verso, giri=(t0 + 0.002, t1 - 0.002), extra=patina(umido_piede=True, sporco=1.4))
                o.location = (0, yw - Rw * math.sin(math.pi / 2) * 0 - Rw, 0) if False else (0, yw - Rw + Rw, 0)
                o.location = (0, yw - Rw, 0)
            # muro curvo con centro in (0, yw - Rw): la faccia concava guarda verso -y (lo spettatore)
            nb = int(arco * (Rw + 0.25) / 0.55)
            for i in range(nb):
                a0 = t0 + arco * i / nb + 0.004; a1 = t0 + arco * (i + 1) / nb - 0.004
                prof = G.profilo_arrotondato(0.62, 0.16, [0.02, 0.04, 0.04, 0.02]) + [Rw + 0.25, Hm + 0.08]
                objs = G.spazza(f"copertina{i}", prof, G.percorso_anello(Rw + 0.25, a0, a1), i, colore_pietra(150 + i, 5 if SBRECCATE else 1), passo=0.008, ridotto=0.3)
                for o in objs: o.location = (0, yw - Rw, 0)
            for s in (-1, 1):                                                                                           # testate del muro
                a_ = t0 if s < 0 else t1; c_ = np.array([(Rw + 0.25) * math.cos(a_), yw - Rw + (Rw + 0.25) * math.sin(a_), Hm / 2])
                blocco_pietra(f"testata{s}", c_, 0.62, 0.3, Hm + 0.3, 160 + s, a_, 0.03, chips=3 if SBRECCATE else 0)
            B = cannella((0, yw - 0.02, Hm * 0.55), (0, -1, 0), 0.26)
            if decoro == "maschera_sulla_cannella": maschera((0, yw - 0.03, Hm * 0.55), 0.0, 0.14, 44)
            vy = yw - 0.35 - Wv / 2
            G.getto("getto", B, (0, -1, -0.1), 0.5, 0.45, r=0.01)
            poly = vasca_a_lastre("lavatoio_vasca", (0, vy, 0), 0, Lv, Wv, 0.62, 0.14, 50, acqua_z=0.5, beccuccio=(0, vy + Wv / 2 - 0.25, 1.0))
            for i in range(int(Lv / 0.5)):                                                                             # pietre inclinate per battere i panni
                x = -Lv / 2 + 0.3 + i * 0.5
                objs = G.spazza(f"battitoio{i}", G.profilo_arrotondato(0.36, 0.06, [0.01, 0.02, 0.02, 0.01]),           # sul bordo davanti, inclinata verso l'acqua
                                G.percorso_retta((x - 0.21, vy - Wv / 2 + 0.1, 0.61), (x + 0.21, vy - Wv / 2 + 0.1, 0.61), su=(0, 0.34, 0.94)), 60 + i,
                                colore_pietra(60 + i, 2, licheni=0.3, liscia=True), passo=0.007, ridotto=0.35)
            for i in range(2):                                                                                          # gradini davanti
                blocco_pietra(f"gradino{i}", (0, vy - Wv / 2 - 0.35 - 0.3 * i, 0.08 - 0.06 * i), Lv * 0.7, 0.32, 0.16, 70 + i, 0.0, 0.02, chips=2)
            if rm.random() < 0.5:                                                                                        # panni da lavare sul bordo
                for j in range(2):
                    bpy.ops.mesh.primitive_plane_add(size=1, location=(-Lv / 4 + j * 0.6, vy - Wv / 2 - 0.03, 0.62)); o = bpy.context.active_object
                    o.scale = (0.4, 0.3, 1); o.rotation_euler = (math.radians(-22), 0, rm.uniform(-0.3, 0.3)); materia_(o, [[0.85, 0.82, 0.74], [0.45, 0.4, 0.55]][j], 0.9)
            MIS.update({"muro_alto": round(Hm, 2), "vasca": f"{Lv:.2f}×{Wv:.2f}", "raggio_muro": round(Rw, 2)}); ZTOP = Hm
        else:                                                                                                            # fontana di piazza con la statua
            M_ = MT["monumentale"]; Rv = U01(M_["vasca_raggio"]); NL = int(rm.choice(M_["lati"])); Hc = U01(M_["colonna_alta"]); Hs = U01(M_["statua_alta"])
            OPERA_R = Rv + 0.1; terreno()
            k_ = math.tan(math.pi / NL); hv = rm.uniform(0.5, 0.7); pw = 0.22; rot0 = math.pi / NL
            for s in range(NL):                                                                                         # sponde della vasca: lastre con cornice modanata, giunti a ugnatura
                th = rot0 + 2 * math.pi * s / NL; nrm = np.array([math.cos(th), math.sin(th), 0]); tg = np.array([-math.sin(th), math.cos(th), 0])
                ap = Rv * math.cos(math.pi / NL) - pw
                prof = [(0.0, -0.05), (pw, -0.05), (pw, hv - 0.1), (pw + 0.04, hv - 0.06), (pw + 0.04, hv), (pw * 0.5, hv + 0.03), (-0.02, hv), (-0.02, hv - 0.05), (0.0, hv - 0.07)]
                f, _ = G.percorso_retta(nrm * ap - tg * ap * k_, nrm * ap + tg * ap * k_)
                def fp(t, f=f, nrm=nrm):
                    P, T, N, B = f(t); return P, T, np.broadcast_to(nrm, N.shape).copy(), np.broadcast_to([0, 0, 1.0], B.shape).copy()
                G.spazza(f"sponda{s}", np.array(prof), (fp, 2 * ap * k_), s, colore_pietra(170 + s, 8 if SBRECCATE else 2, licheni=0.8), passo=0.008, ridotto=0.3, smusso_testa=k_ * 0.995)
            apw = Rv * math.cos(math.pi / NL) - pw - 0.01
            poly = [tuple((apw / math.cos(math.pi / NL)) * np.array([math.cos(rot0 + 2 * math.pi * (s + 0.5) / NL), math.sin(rot0 + 2 * math.pi * (s + 0.5) / NL)])) for s in range(NL)]
            G.acqua_piana("acqua_vasca", poly, hv - 0.12, SEME, colore=lin(TI["acqua_vasca"]) * 3, torbida=0.5, anelli=[(0.45, 0, 0.8), (-0.45, 0, 0.8), (0, 0.45, 0.8), (0, -0.45, 0.8)], passo=0.02)
            blocco_pietra("fondo_vasca", (0, 0, 0.02), 2 * apw, 2 * apw, 0.04, 175, 0.0, 0.005)
            Rc = rm.uniform(0.16, 0.22); Rt = rm.uniform(0.45, 0.65); zt = Hc * 0.62
            prof = [(0.001, 0.0), (Rc * 1.9, 0.0), (Rc * 1.9, 0.25), (Rc * 1.4, 0.32), (Rc * 1.15, 0.4), (Rc, 0.5), (Rc * 0.95, zt - 0.3), (Rc * 1.2, zt - 0.2), (Rt * 0.6, zt - 0.08),
                    (Rt, zt), (Rt, zt + 0.07), (Rt - 0.04, zt + 0.07), (Rt - 0.05, zt + 0.02), (Rc * 1.1, zt + 0.03), (Rc * 0.9, zt + 0.15), (Rc * 0.9, Hc - 0.1), (Rc * 1.4, Hc - 0.05), (Rc * 1.5, Hc), (0.001, Hc)]
            def col_c(U, V, Pw, Nw, parte):
                col = G.tinta_pietra(PI, U, V, SEME + 11, 1); dep = 0.0008 * vrum(U.shape, 4, 3) + 0.0012 * vrum(U.shape, 15, 4)
                col, dep = G.invecchia(col, dep, U, V, Pw, Nw, SEME + 12, ETAP, 0.7 if MUSCHIO else 0.3, 1.0, 0.0, 1.2, 1.0 if NEVE else 0.0)
                verde = smooth(zt + 0.02, zt - 0.6, Pw[..., 2]) * smooth(hv - 0.3, hv, Pw[..., 2]) * 0.5                 # colature verdi sotto la tazza
                col = col * (1 - verde[..., None]) + lin([0.25, 0.3, 0.2]) * verde[..., None]
                return dep, col
            G.tornio("colonna", prof, 12, col_c, passo=0.008, ridotto=0.3)
            G.acqua_piana("acqua_tazza", [((Rt - 0.05) * math.cos(t), (Rt - 0.05) * math.sin(t)) for t in np.linspace(0, 6.28, 40)], zt + 0.05, SEME + 1, colore=lin(TI["acqua_vasca"]) * 3, torbida=0.45)
            for s in range(4):                                                                                           # quattro cannelle dalla tazza (maschere se c'è il decoro)
                a_ = s * math.pi / 2; d = np.array([math.cos(a_), math.sin(a_), 0])
                B = cannella(d * (Rt - 0.02) + (0, 0, zt - 0.02), d, 0.12)
                G.getto(f"getto{s}", B, d + (0, 0, -0.2), 0.45, hv - 0.12, r=0.007)
                if decoro == "maschera_sulla_cannella": maschera(tuple(d * (Rt + 0.005) + (0, 0, zt + 0.0)), a_ + math.pi / 2, 0.07, 45 + s)
            # statua in pietra: l'archetipo 0 (uomo o donna adulti) scolpito, sul suo dado (E2232: statue = forma di creatura)
            # archetipo 0: prima la copia accanto alla libreria (dati/, per il PC), poi la base 0 del progetto
            A0 = next((q for q in (os.environ.get("ARCHETIPI0", ""), os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "dati", "archetipi0-adulti-liv2.npz"),
                       "/mnt/project-files/base-0/pacchetto/archetipi0-adulti-liv2.npz") if q and os.path.exists(q)), None)
            if A0 is None: R.avvisi.append("statua non fatta: manca archetipi0-adulti-liv2.npz (libreria-regole/dati/ o variabile ARCHETIPI0)")
            if A0:
                ad = np.load(A0); chiave = "normale_uomo" if rm.random() < 0.5 or "normale_donna" not in ad.files else "normale_donna"
                Vv = ad[chiave].astype(float); Ff = ad["f"]; Vv = Vv - [Vv[:, 0].mean(), Vv[:, 1].min(), Vv[:, 2].mean()]; Vv *= Hs / Vv[:, 1].max()
                me = bpy.data.meshes.new("statua"); bm = bmesh.new(); vs = [bm.verts.new((p[0], -p[2], p[1] + Hc + 0.12)) for p in Vv]
                for q in Ff: bm.faces.new([vs[kk] for kk in q])
                bm.to_mesh(me); bm.free(); me.shade_smooth(); o = bpy.data.objects.new("statua", me); bpy.context.scene.collection.objects.link(o)
                o.rotation_euler = (0, 0, rm.uniform(-0.6, 0.6)); sub = o.modifiers.new("liscia", "SUBSURF"); sub.levels = 1
                tinta = np.array(PI["tinte"][0]) * 1.05; m = bpy.data.materials.new("statua"); m.use_nodes = True; nt = m.node_tree; p = nt.nodes["Principled BSDF"]
                n_ = nt.nodes.new("ShaderNodeTexNoise"); n_.inputs["Scale"].default_value = 18; cr = nt.nodes.new("ShaderNodeValToRGB")
                cr.color_ramp.elements[0].color = (*lin(tinta * 0.7), 1); cr.color_ramp.elements[1].color = (*lin(tinta * 1.05), 1)
                nt.links.new(n_.outputs["Fac"], cr.inputs["Fac"]); nt.links.new(cr.outputs["Color"], p.inputs["Base Color"]); p.inputs["Roughness"].default_value = 0.8
                me.materials.append(m); R.registro["scelte"]["statua"] = chiave.replace("normale_", "archetipo 0 ")
            blocco_pietra("dado_statua", (0, 0, Hc + 0.06), 0.4, 0.4, 0.12, 176, 0.0, 0.01, liscia=True)
            MIS.update({"vasca_raggio": round(Rv, 2), "lati": NL, "colonna_alta": round(Hc, 2), "statua_alta": round(Hs, 2)}); ZTOP = Hc + Hs + 0.12

    # ================================================================ secchio, corda, catena
    if "secchio_e_corda" in accessori and POZZO:
        if CORDA_ALTO is not None:
            giu = rm.random() < 0.5                                                                                      # secchio calato nel pozzo o tirato su sul bordo
            if giu:
                zb = rm.uniform(-1.0, ZTOP - 0.4); H_, Rb = secchio("secchio", (CORDA_ALTO[0], CORDA_ALTO[1], zb), 1, acqua=True)
                fune = [CORDA_ALTO, (CORDA_ALTO[0], CORDA_ALTO[1], zb + H_ + 0.15)]
            else:
                pos = np.array([(Ri + SP / 2) * 0.0 + Ro * 0.75, -Ro * 0.45, ZTOP]) if vera != "di_doghe_o_tronco_cavo" else np.array([Ro + 0.35, -0.3, 0.0])
                H_, Rb = secchio("secchio", tuple(pos), 1, acqua=True)
                fune = [CORDA_ALTO, CORDA_ALTO * [1, 1, 0] + (0.05, 0.05, CORDA_ALTO[2] - 0.4), pos + (0, 0, H_ + 0.12)]
            if "catena" in accessori: catena("catena", fune[0], fune[1] if giu else fune[-1])
            else: corda("fune", fune, ROTTO)
        elif SECCHIO_PUNTO is not None and tipo == "pozzo_a_bilanciere":
            H_, Rb = secchio("secchio", tuple(SECCHIO_PUNTO - (0, 0, 0.42)), 1)
            corda("fune", [SECCHIO_PUNTO, SECCHIO_PUNTO - (0, 0, 0.42 - 0.3)], ROTTO, 0.008)
        else:
            pos = (Ro + 0.3, -0.35, 0.0); H_, Rb = secchio("secchio", pos, 1)
            spire = [(pos[0] + 0.35 + 0.12 * math.cos(t), pos[1] + 0.12 * math.sin(t), 0.01 + 0.006 * t) for t in np.linspace(0, 6 * math.pi, 120)]
            corda("rotolo", spire, ROTTO)
        if ROTTO:                                                                                                        # secchio rotto a terra (stessa rottura delle doghe di c5885ff9)
            secchio("secchio_rotto", (-(OPERA_R + 0.45), -0.5, 0.0), 2, rotto=True)
    if "mestolo" in accessori:
        col_m = colore_ferro(3, 0.4) if rm.random() < 0.5 else colore_legno(3, LGQ)
        bordo = None
        if FONTANA:                                                                            # il mestolo sta appeso col manico a uncino sull'orlo della vasca, la coppa contro la parete di fuori
            pref = {"fontanella_a_calice": ("calice",), "fontana_a_vasca_con_cannella": ("vasca",), "sorgente_con_lavatoio": ("lavatoio_vasca",),
                    "fontana_monumentale_con_statua": ("sponda",)}.get(tipo, ())
            from mathutils import Vector
            bb = [o_.matrix_world @ Vector(c_) for o_ in bpy.data.objects if o_.type == "MESH" and o_.name.startswith(pref) for c_ in o_.bound_box]
            if bb:
                B_ = np.array(bb); xr = float(B_[:, 0].max()); zr = float(B_[:, 2].max()); yr = float(B_[:, 1].mean()) + rm.uniform(-0.15, 0.15)
                bordo = (xr - 0.004, 0.0 if tipo == "fontanella_a_calice" else yr, zr)            # sulla coppa tornita l'orlo più in fuori sta sull'asse y
        if bordo is not None:
            xr, yr, zr = bordo; lm = rm.uniform(0.26, 0.34)
            G.tubo("mestolo_manico", [(xr - 0.05, yr, zr - 0.02), (xr - 0.03, yr, zr + 0.012), (xr + 0.0, yr, zr + 0.02), (xr + 0.022, yr, zr + 0.0),
                                       (xr + 0.03, yr, zr - lm * 0.5), (xr + 0.05, yr, zr - lm)], 0.006, FE["colori"]["base"], materiale=FERRO_M)
            o = G.tornio("mestolo_coppa", [(0.001, -0.06), (0.05, -0.05), (0.06, -0.01), (0.055, 0.0), (0.045, -0.035), (0.001, -0.045)], 3, col_m, passo=0.004)
            o.rotation_euler = (0, math.radians(-90), 0); o.location = (xr + 0.05, yr, zr - lm - 0.055)       # il manico è ribattuto sull'orlo: la coppa pende di fianco, la bocca verso la pietra
        else:
            hook = (Ro * 0.95, 0, ZTOP - 0.02) if POZZO and vera != "di_doghe_o_tronco_cavo" else (OPERA_R * 0.7, -OPERA_R * 0.7, ZTOP * 0.8 if FONTANA else 0.6)
            o = G.tornio("mestolo_coppa", [(0.001, -0.06), (0.05, -0.05), (0.06, -0.01), (0.055, 0.0), (0.045, -0.035), (0.001, -0.045)], 3, col_m, passo=0.004)
            o.location = (hook[0], hook[1] - 0.09, hook[2] - 0.32)
            G.tubo("mestolo_manico", [(hook[0], hook[1], hook[2]), (hook[0], hook[1] - 0.04, hook[2] - 0.05), (hook[0], hook[1] - 0.09, hook[2] - 0.32)], 0.007, FE["colori"]["base"], materiale=FERRO_M)
    # ================================================================ accessori in pietra attorno
    if "gradino_attorno" in accessori:
        Rg = OPERA_R + 0.28; ng = max(8, int(2 * math.pi * Rg / 0.6))
        for i in range(ng):
            t0, t1 = 2 * math.pi * i / ng + 0.004, 2 * math.pi * (i + 1) / ng - 0.004
            prof = G.profilo_arrotondato(0.42, 0.16, [0.01, 0.03, 0.03, 0.01]) + [OPERA_R + 0.12, 0.06]
            G.spazza(f"gradino{i}", prof, G.percorso_anello(OPERA_R + 0.12, t0, t1), 800 + i, colore_pietra(800 + i, 3 if SBRECCATE else 1, licheni=0.4), passo=0.009, ridotto=0.3)
    if "abbeveratoio_di_pietra" in accessori:
        M_ = MT["abbeveratoio"]; L_, W_, H_ = U01(M_["lungo"]), U01(M_["largo"]), U01(M_["alto"])
        cx = OPERA_R + 0.5 + W_ / 2 + (0.3 if "gradino_attorno" in accessori else 0)
        vasca_a_lastre("abbeveratoio", (cx, 0.3, 0.0), math.pi / 2, L_, W_, H_, 0.11, 90)
        MIS["abbeveratoio"] = f"{L_:.2f}×{W_:.2f}×{H_:.2f}"
    if "lavatoio" in accessori:
        cx = -(OPERA_R + 1.1 + (0.3 if "gradino_attorno" in accessori else 0))
        vasca_a_lastre("lavatoio", (cx, 0.2, 0.0), math.pi / 2, 1.3, 0.75, 0.6, 0.11, 95)
        objs = G.spazza("battitoio", G.profilo_arrotondato(0.36, 0.06, [0.01, 0.02, 0.02, 0.01]), G.percorso_retta((cx + 0.25, -0.15, 0.6), (cx + 0.25, 0.5, 0.6), su=(-0.34, 0, 0.94)), 97,
                        colore_pietra(97, 2, licheni=0.3, liscia=True), passo=0.007, ridotto=0.35)
    # ================================================================ addosso
    if "felci_e_capelvenere" in addosso:
        for i in range(int(rm.integers(3, 7))):
            a_ = rm.uniform(math.pi * 1.1, math.pi * 1.9); rad = OPERA_R + 0.01
            felce((rad * math.cos(a_), rad * math.sin(a_), rm.uniform(0.02, 0.25)), i, rm.uniform(0.7, 1.2), (math.cos(a_), math.sin(a_), 0))
        if POZZO and vera != "di_doghe_o_tronco_cavo":
            for i in range(3): a_ = rm.uniform(0, 6.3); felce(((Ri + 0.01) * math.cos(a_), (Ri + 0.01) * math.sin(a_), ZTOP - 0.5 - 0.3 * i), 10 + i, 0.8, (-math.cos(a_), -math.sin(a_), 0))
    if "edicola_o_croce" in addosso and sopra != "arco_di_ferro":
        if sopra == "tettoia_a_due_falde" or (POZZO and tipo == "pozzo_con_argano_e_tettoia"):
            pass
        xe = -(OPERA_R + 0.7); ye = 0.9
        trave("palo_edicola", (xe, ye, -0.3), (xe, ye, 1.55), 0.12, 0.12, 900)
        blocco = G.spazza("nicchia", G.profilo_arrotondato(0.3, 0.32, 0.01), G.percorso_retta((xe, ye - 0.14, 1.55), (xe, ye + 0.14, 1.55)), 901, colore_legno(901, LG), passo=0.007)
        for s in (-1, 1):
            G.spazza(f"tettuccio{s}", G.profilo_arrotondato(0.24, 0.02, 0.004), G.percorso_retta((xe - 0.2, ye + s * 0.0, 1.78), (xe + 0.2, ye + s * 0.0, 1.78)), 902 + s, colore_legno(902 + s, LG), passo=0.007)
        bpy.ops.mesh.primitive_plane_add(size=1, location=(xe, ye - 0.151, 1.6)); o = bpy.context.active_object; o.scale = (0.16, 0.22, 1); o.rotation_euler = (math.pi / 2, 0, 0)
        materia_(o, [0.55, 0.38, 0.18], 0.5)                                                                             # immaginetta dipinta
        G.tubo("crocetta_v", [(xe, ye, 1.8), (xe, ye, 2.05)], 0.012, FE["colori"]["base"], materiale=FERRO_M, lati=4)
        G.tubo("crocetta_o", [(xe - 0.08, ye, 1.97), (xe + 0.08, ye, 1.97)], 0.012, FE["colori"]["base"], materiale=FERRO_M, lati=4)
    # ================================================================ attorno
    if attorno == "albero_vicino":                                                                                  # a 2,5-3,5 m: la chioma fa ombra sul pozzo
        a_ = rm.uniform(0.5, 2.6); d_ = rm.uniform(2.5, 3.3) + (0.6 if tipo == "sorgente_con_lavatoio" else 0)
        ING_ALBERO = albero_vero((d_ * math.cos(a_) - (0.0), d_ * math.sin(a_) + (1.2 if tipo == "sorgente_con_lavatoio" else 0), 0), 1)
    if attorno == "panca": panca((rm.uniform(-0.6, 0.6), OPERA_R + 1.0 + (0.3 if "gradino_attorno" in accessori else 0), 0), rm.uniform(-0.2, 0.2), 1)
    if attorno == "fango":
        for i in range(int(rm.integers(2, 5))):
            a_ = rm.uniform(math.pi * 1.1, math.pi * 1.9); rad = OPERA_R + rm.uniform(0.4, 1.4); rp = rm.uniform(0.18, 0.45)
            G.acqua_piana(f"pozza{i}", [(rad * math.cos(a_) + rp * math.cos(t) * (1 + 0.2 * math.sin(3 * t)), rad * math.sin(a_) + rp * 0.7 * math.sin(t)) for t in np.linspace(0, 6.28, 20)],
                          0.003, SEME + i, colore=(0.06, 0.05, 0.035), torbida=0.7, passo=0.02)

    # ================================================================ registro ed etichetta
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "pozzo.blend"))
    GR = REG["variabili"]["gruppi"]
    def voce(nome, valore):
        st = "non si applica" if valore in (None, []) else "costruito"
        return {"variabile": GR[nome], "valore": valore, "stato": st, "valori_non_costruibili": []}
    R.registro["scelte"].update({"tipo": tipo, "vera": vera, "sopra": sopra, "accessori": accessori or ["nessuno"], "addosso": addosso or ["niente"], "attorno": attorno,
                                 "materia": materia, "decoro": decoro, "pietra": PI.get("titolo")})
    R.registro["variabili"] = {k: voce(k, v) for k, v in {"tipo": tipo, "vera": vera, "sopra": sopra, "accessori": accessori or ["nessuno"], "addosso": addosso or ["niente"],
                               "attorno": attorno, "materia": materia, "decoro": decoro}.items()}
    t_ = lambda s: (s or "").replace("_", " ")
    misu = (f"vera Ø {MIS['diametro_vera']:.2f} × {MIS['altezza_vera']:.2f} m" if POZZO else
            {"fontanella_a_calice": f"alta {MIS.get('alto', 0):.2f} m", "fontana_a_vasca_con_cannella": f"vasca {MIS.get('vasca', '')} m",
             "sorgente_con_lavatoio": f"muro {MIS.get('muro_alto', 0):.2f} m", "fontana_monumentale_con_statua": f"vasca Ø {2 * MIS.get('vasca_raggio', 0):.2f} m"}[tipo])
    righe = [f"{t_(tipo)} · {misu}",
             " · ".join(x for x in (t_(vera) if vera else "", t_(sopra) if sopra and sopra != "niente" else "", t_(materia), PI.get("titolo", "")) if x),
             ", ".join(t_(x) for x in accessori) + ((" · " + t_(decoro)) if decoro != "nessuno" else ""),
             ", ".join(t_(x) for x in addosso + [attorno])]
    # ingombro misurato sul modello (terreno escluso): lo usa la griglia del set per distanziare i pezzi
    from mathutils import Vector
    lo_ = np.array([1e9] * 3); hi_ = -lo_
    for o in bpy.context.scene.objects:
        if o.type != "MESH" or o.name.startswith(("terreno", "terra")): continue
        bb = np.array([o.matrix_world @ Vector(c) for c in o.bound_box]); lo_ = np.minimum(lo_, bb.min(0)); hi_ = np.maximum(hi_, bb.max(0))
    ing = [float(hi_[0] - lo_[0]), float(hi_[1] - lo_[1]), float(hi_[2] - max(lo_[2], 0.0))]
    json.dump({"seme": SEME, "tipo": tipo, "regole": R.registro, "avvisi": list(R.avvisi), "righe_pezzo": [x for x in righe if x.strip(" ·")],
               "ingombro_m": [round(x, 2) for x in ing]}, open(os.path.join(OUT, "pozzo.json"), "w"), indent=1, ensure_ascii=False, default=float)
    print("POZZO OK", tipo, vera, sopra, accessori, addosso, attorno, materia, decoro)
