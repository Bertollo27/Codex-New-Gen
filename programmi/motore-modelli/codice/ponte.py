# Ponte del villaggio a regole (25/12), pezzo della libreria di regole. Thread «Creare pozzi, ponti e acqua del villaggio».
# Variabili dalla scheda ricerca-reale/schede-variabili/ponte.json (tipo, arco, profilo, campate, parti, addosso,
# sotto e attorno, materiale, decoro); numeri con la fonte in regole/ponte.json.
# Casi reali (riferimenti-reali/ponte/, scansioni CC BY rese in foto): ponte da some a schiena d'asino di High Sweden
# (arco di pietrame, parapetti bassi a secco con la copertina a coltello, selciato di ciottoli, sponde di massi),
# arco con la ghiera di conci e copertina (New River), impalcato di tavole con montanti e correnti su spalle di pietra
# (Point Reyes), passerella di tavole col corrimano (Waggoners Wells), tavole su due tronchi col tronco di bordo
# (Charlotte), tavole sconnesse con una che manca (Pond Bridge), ponte da some a più archi (Moulton).
# Catena: scelte con le coerenze della scheda -> alveo (profilo, acqua, sassi) -> struttura del tipo -> parapetto ->
# piano di calpestio -> addosso (muschio, edera, erba, segni di piena, tavole rotte, croce o santo, neve) -> attorno
# (salici e canne, mulino, lavandaie) -> registro delle variabili.
# Uso: python3 ponte.py SEME CARTELLA   (SCHEDE='{"tipo":"ad_arco_di_pietra","arco":"a_sesto_acuto"}')
#  -> CARTELLA/ponte.blend + ponte.json
import math, os, sys, json, glob
import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from muro import lin, smooth, vrum, faccia
import muro_facce as MF
from porta import _variabile, lastra, ferro_col
import geo_acque as G

if __name__ == "__main__":
    import bpy, mathutils
    from schede import RegoleSchede, fattore_sposta
    from regole import RICERCA, CARTELLA_REGOLE
    SEME, OUT = int(sys.argv[-2]), sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _sc = json.loads(os.environ.get("SCHEDE", "{}") or "{}")
    R = RegoleSchede("ponte", SEME, lusso=_sc.get("lusso"))
    SC = R._scelte; REG = json.load(open(os.path.join(CARTELLA_REGOLE, "ponte.json"), encoding="utf-8"))
    MT = REG["misure_per_tipo"]; TI = REG["tinte"]
    sv = json.load(open(os.path.join(RICERCA, "schede-variabili", "ponte.json"), encoding="utf-8"))
    CM = sv.get("caso_medio", "")
    contesto = {"V-LUS": R.scale.get("V-LUS"), "V-REG": SC.get("regione", "centro_europea"), "V-EPO": "basso_medioevo", "V-INS": SC.get("insediamento", "villaggio"),
                "V-CLI": SC.get("clima", "temperato"), "V-STG": SC.get("stagione", "estate"), "V-ABB": SC.get("abbandono", "abitato"),
                "V-MES": SC.get("mestiere"), "V-MET": SC.get("meteo"), "V-STA": SC.get("stato_scala")}
    USURA, ETA = R.cursori.get("usura", 1.0), R.cursori.get("eta", 1.0)
    LUSSO = float(R.lusso if R.lusso is not None else 0.25)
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
        if nome in SC and (ammessi is None or SC[nome] in ammessi): return SC[nome]
        if nome in SC: R.avvisi.append(f"{nome} «{SC[nome]}» non va con questo ponte: scelto un altro valore")
        fq = freq(sez, vid); ids = [k for k in fq if (ammessi is None or k in ammessi) and k not in escludi] or list(ammessi or fq)
        p = np.array([max(fq.get(k, 0.0), 1e-6) for k in ids]); return ids[int(R.caso(nome).choice(len(ids), p=p / p.sum()))]
    def insieme(nome, sez, vid, ammessi=None, vuoto=("niente", "nessuno")):
        if nome in SC: v = SC[nome]; v = v if isinstance(v, list) else [x for x in str(v).split(",") if x]; v = [x for x in v if ammessi is None or x in ammessi or x in vuoto]
        else:
            r = R.caso(nome); v = [k for k, f in freq(sez, vid).items() if (ammessi is None or k in ammessi) and k not in vuoto and r.random() < f]
        return [x for x in v if x not in vuoto]

    # ---------------------------------------------------------------- scelte, con le coerenze della scheda
    tipo = estrai("tipo", "forma_base", "tipo")
    ARCO = tipo == "ad_arco_di_pietra"; LEGNO_T = tipo in ("tronco_o_tavole_su_sponde", "passerella_su_cavalletti", "di_legno_a_campate_su_pali", "coperto")
    LASTRE = tipo == "lastre_di_pietra_su_pile"; GUADO = tipo == "guado_con_pietre"
    sotto_ok = None
    if GUADO: sotto_ok = ["torrente_sassoso", "fiume_lento", "salici_e_canne", "lavandaie_o_guado", "mulino_vicino"]
    if tipo == "tronco_o_tavole_su_sponde": sotto_ok = ["torrente_sassoso", "fosso_asciutto", "salici_e_canne", "lavandaie_o_guado", "mulino_vicino"]   # dove_puo_stare: niente fiume largo
    sotto = estrai("sotto", "attorno", "sotto_e_attorno", ammessi=sotto_ok)
    mat_ok = {"ad_arco_di_pietra": ["pietra_locale", "mattoni"], "lastre_di_pietra_su_pile": ["pietra_locale"], "guado_con_pietre": ["pietra_locale"]}.get(tipo, ["quercia", "castagno_o_larice"])
    materia = estrai("materia", "materiali_finitura_decoro", "materiale", ammessi=mat_ok)
    arco = estrai("arco", "forma_base", "arco") if ARCO else None
    prof_ok = None
    if ARCO and arco in ("ribassato", "irregolare"): prof_ok = ["piano", "spezzato"]                      # coerenza profilo_e_arco
    if not ARCO: prof_ok = ["piano"]
    profilo = estrai("profilo", "forma_base", "profilo", ammessi=prof_ok) if not GUADO else None
    camp_ok = {"ad_arco_di_pietra": ["una", "due", "tre", "molte"], "lastre_di_pietra_su_pile": ["due", "tre", "molte"], "tronco_o_tavole_su_sponde": ["una"],
               "passerella_su_cavalletti": ["tre", "molte"], "di_legno_a_campate_su_pali": ["due", "tre", "molte"], "coperto": ["una", "due", "tre"]}.get(tipo)
    campate = estrai("campate", "forma_base", "campate", ammessi=camp_ok) if not GUADO else None
    DA_SOME = ARCO and (R.caso("larghezza").random() < (0.65 if LUSSO < 0.3 else 0.35))
    parti_ok = {"ad_arco_di_pietra": ["parapetto_di_pietra", "parapetto_di_legno", "nessun_parapetto", "rostri_contro_la_corrente", "piazzole_sopra_i_rostri",
                                      "edicola_o_cappella", "torre_o_porta", "rampe_d_accesso"],
                "lastre_di_pietra_su_pile": ["nessun_parapetto", "parapetto_di_legno", "rostri_contro_la_corrente"],
                "coperto": ["parapetto_di_legno", "rostri_contro_la_corrente", "edicola_o_cappella"],
                "guado_con_pietre": ["nessun_parapetto"]}.get(tipo, ["parapetto_di_legno", "nessun_parapetto", "rostri_contro_la_corrente"] if tipo == "di_legno_a_campate_su_pali" else ["parapetto_di_legno", "nessun_parapetto"])
    if campate == "una" or tipo in ("tronco_o_tavole_su_sponde", "passerella_su_cavalletti"): parti_ok = [p for p in parti_ok if p not in ("rostri_contro_la_corrente", "piazzole_sopra_i_rostri")]
    if DA_SOME or LUSSO < 0.4: parti_ok = [p for p in parti_ok if p != "torre_o_porta"]
    parti = insieme("parti", "struttura", "parti", ammessi=parti_ok)
    PAR = [p for p in parti if p.startswith("parapetto") or p == "nessun_parapetto"]
    if len(PAR) != 1:                                                                                      # un solo parapetto: il primo, o dal tipo
        scelto = PAR[0] if PAR else ("parapetto_di_pietra" if ARCO else "parapetto_di_legno" if tipo in ("coperto", "di_legno_a_campate_su_pali") else
                                     "nessun_parapetto" if tipo in ("guado_con_pietre", "lastre_di_pietra_su_pile") else ["parapetto_di_legno", "nessun_parapetto"][int(R.caso("par").integers(2))])
        if not PAR and "nessun_parapetto" in parti_ok and scelto not in parti_ok: scelto = "nessun_parapetto"
        parti = [p for p in parti if p not in PAR] + [scelto]
    if tipo == "coperto" and "parapetto_di_legno" not in parti: parti = [p for p in parti if p not in PAR] + ["parapetto_di_legno"]
    if "piazzole_sopra_i_rostri" in parti and "rostri_contro_la_corrente" not in parti: parti.append("rostri_contro_la_corrente")
    PARAPETTO = next(p for p in parti if p.startswith("parapetto") or p == "nessun_parapetto")
    add_ok = ["muschio_ed_edera", "erba_fra_le_pietre", "segni_di_piena", "neve", "croce_o_statua_del_santo"]
    if LEGNO_T: add_ok = ["muschio_ed_edera", "segni_di_piena", "tavole_rotte_o_mancanti", "neve", "croce_o_statua_del_santo"]
    if GUADO: add_ok = ["muschio_ed_edera", "segni_di_piena", "neve"]
    if sotto == "fosso_asciutto": add_ok = [a for a in add_ok if a != "segni_di_piena"]
    addosso = insieme("addosso", "sopra_addosso", "addosso", ammessi=add_ok)
    if "neve" in addosso: contesto["V-STG"] = "inverno"
    dec_ok = ["nessuno", "stemma_o_iscrizione"] if (ARCO or LASTRE) else ["nessuno"]
    if ARCO: dec_ok += ["chiave_d_arco_scolpita"]
    if tipo == "coperto" or "edicola_o_cappella" in parti: dec_ok += ["dipinto"]
    decoro = estrai("decoro", "materiali_finitura_decoro", "decoro", ammessi=dec_ok)
    MUSCHIO = "muschio_ed_edera" in addosso; NEVE = "neve" in addosso; PIENA = "segni_di_piena" in addosso; ERBA = "erba_fra_le_pietre" in addosso
    ROTTE = "tavole_rotte_o_mancanti" in addosso
    ETAP = ETA * (1.3 if MUSCHIO else 1.0) * (1.4 if ROTTE else 1.0)
    R.registro["scelte"].update({"tipo": tipo, "arco": arco, "profilo": profilo, "campate": campate, "parti": parti, "addosso": addosso,
                                 "sotto": sotto, "materia": materia, "decoro": decoro, "da_some": DA_SOME})

    # ---------------------------------------------------------------- materiali
    cand = sorted(glob.glob(os.path.join(CARTELLA_REGOLE, "materiali", "pietra-*.json")))
    cand = [c for c in cand if "ardesia" not in c] or cand
    if tipo == "lastre_di_pietra_su_pile":                                        # clapper bridge: lastre di spacco di granito o gneiss (Postbridge, Tarr Steps)
        cand = [c for c in cand if "granito" in c or "gneiss" in c] or cand
    PI = json.load(open(cand[int(R.caso("pietra").integers(len(cand)))], encoding="utf-8"))
    FM = json.load(open(os.path.join(CARTELLA_REGOLE, "muro.json"), encoding="utf-8"))["facce"]
    MAT = mat_("terracotta-mattone"); FE = mat_("metallo-ferro_battuto")
    LG = mat_({"quercia": "legno-quercia", "castagno_o_larice": "legno-castagno"}.get(materia, ["legno-quercia", "legno-castagno"][int(R.caso("legno").integers(2))]))
    LGQ = mat_("legno-quercia")
    FERRO_M = G.ferro_materiale("ferro", FE, 0.6)
    rm = R.caso("misure_ponte")
    U01 = lambda a: float(rm.uniform(*a))
    MIS = R.registro["misure"]

    # ---------------------------------------------------------------- superfici
    def righe_pietrame(r, L, H, alti=(0.12, 0.26), lungo=(1.1, 2.6)):
        """Corsi di pietrame spaccato (casi reali di High Sweden e New River): altezze e lunghezze che cambiano pezzo per pezzo."""
        righe, z = [], -r.uniform(0, 0.1)
        while z < H + 0.01:
            h = r.uniform(*alti); xs = [-r.uniform(0, 0.5)]
            while xs[-1] < L + 0.05: xs.append(xs[-1] + h * r.uniform(*lungo))
            righe.append((z, h, np.array(xs), [0] * (len(xs) - 1), r.normal(0, 0.04))); z += h
        return righe

    def muratura(U, V, seme, tipo_m=None):
        """Rilievo e tinta della muratura del ponte sulla griglia (U lungo, V in alto), qualunque sia la forma della faccia."""
        tipo_m = tipo_m or materia; u0, v0 = float(U.min()), float(V.min()); L, H = float(U.max() - u0) + 0.1, float(V.max() - v0) + 0.1
        r = np.random.default_rng(seme)
        if tipo_m == "mattoni":
            righe, _ = MF.righe_mattoni(r, L, H, "mattoni_a_fascia", FM)
            dep, col, info = MF.pezzi(U - u0, V - v0, seme, dict(MAT, tinte_b=[[k * 0.8 for k in t] for t in MAT["tinte"]]), righe, 0.006, 0.0015, 0.004)
        elif tipo_m == "conci":
            dep, col, info = MF.pezzi(U - u0, V - v0, seme, PI, MF.righe_conci(r, L, H, r.random() < 0.3, FM), 0.005, 0.003, 0.01, ruvido=0.0015)
        else:                                                                       # pietrame: la faccia del muro approvato (muro.py), letta nei punti
            du = 0.012; inf = {}
            Uf, Vf, df, cf = faccia(L, H, seme, {"concio_h": r.uniform(0.13, 0.22) if not DA_SOME else r.uniform(0.1, 0.17), "concio_w_su_h": r.uniform(1.3, 2.1),
                                                 "giunto_su_h": 0.09, "rilievo_su_h": 0.12, "pietra": PI}, du=du, corsi="irregolari" if r.random() < 0.65 else "filari", info=inf)
            i = ((U - u0) / du).astype(int).clip(0, Uf.shape[0] - 1); j = ((V - v0) / du).astype(int).clip(0, Uf.shape[1] - 1)
            return df[i, j], cf[i, j], inf["giunto"][i, j]
        return dep, col, info["giunto"]

    def patina(col, dep, U, V, Pw, Nw, seme, giunto=None, piede=None, licheni=0.8):
        """Patina dei casi reali: licheni, colature, muschio nei giunti e verso l'acqua, segni di piena, neve sulle facce in su."""
        col, dep = G.invecchia(col, dep, U, V, Pw, Nw, seme, ETAP, 0.55 if MUSCHIO else 0.12, licheni, 0.0, min(1.5, ETAP), 1.0 if NEVE else 0.0)
        z = Pw[..., 2]
        if ZW is not None:                                                   # bagnato e alghe vicino al pelo dell'acqua
            w = smooth(ZW + 0.35, ZW - 0.02, z); col = col * (1 - 0.35 * w[..., None])
            al = smooth(ZW + 0.05, ZW - 0.2, z); col = col * (1 - 0.6 * al[..., None]) + lin([0.18, 0.22, 0.1]) * 0.6 * al[..., None]
        if PIENA:                                                            # fascia di piena: limo secco fino a una quota, linea netta
            zl = Z_PIENA + 0.06 * vrum(U.shape, 40, seme + 77)
            f = smooth(zl + 0.02, zl - 0.03, z) * smooth(ZW - 0.1 if ZW is not None else -99, (ZW if ZW is not None else -99) + 0.25, z)
            col = col * (1 - 0.45 * f[..., None]) + lin(TI["limo"]) * 0.45 * f[..., None]
            riga = smooth(0.03, 0.0, np.abs(z - zl)); col = col * (1 - 0.35 * riga[..., None])
        if MUSCHIO and giunto is not None:
            m = giunto * smooth(0.6, 1.4, vrum(U.shape, 25, seme + 5) + 0.6) * 0.8
            col = col * (1 - m[..., None]) + lin([0.22, 0.3, 0.1]) * m[..., None]
        if ERBA and giunto is not None:
            e = giunto * smooth(1.0, 1.6, vrum(U.shape, 30, seme + 6)) * smooth(-0.3, 0.5, Nw[..., 2])
            col = col * (1 - e[..., None]) + lin([0.3, 0.4, 0.15]) * e[..., None]
        return col, dep

    def colore_legno(k, marcio=0.0, lungo_v=True, bagnato=0.0, mat=None):
        def c(U, V, Pw, Nw, parte):
            col, dep = G.legno_fuori(U, V, mat or LG, SEME * 13 + k, ETAP, lungo_v=(parte == "fianco") == lungo_v, marcio=marcio, bagnato=bagnato)
            if parte != "fianco": col = col * 0.8
            if ZW is not None:
                w = smooth(ZW + 0.4, ZW - 0.02, Pw[..., 2]); col = col * (1 - 0.4 * w[..., None])
            if PIENA:
                f = smooth(Z_PIENA + 0.02, Z_PIENA - 0.03, Pw[..., 2]) * smooth(ZW - 0.1, ZW + 0.2, Pw[..., 2]) if ZW is not None else 0 * U
                col = col * (1 - 0.4 * f[..., None]) + lin(TI["limo"]) * 0.4 * f[..., None]
            if NEVE:
                nv = smooth(0.45, 0.85, Nw[..., 2]) * smooth(-0.5, 0.4, vrum(U.shape, 20, k) + 0.6)
                col = col * (1 - nv[..., None]) + lin([0.93, 0.95, 0.98]) * nv[..., None]; dep = dep + 0.02 * nv
            return dep, col
        return c

    def colore_pietra(k, liscia=False, chips=0, grezza=1.0):
        def c(U, V, Pw, Nw, parte):
            col = G.tinta_pietra(PI, U, V, SEME + k, k)
            dep = grezza * ((0.0005 if liscia else 0.0015) * vrum(U.shape, 4, SEME + k) + (0.0006 if liscia else 0.002) * vrum(U.shape, 14, SEME + k + 1))
            if grezza > 1:                                                     # lastra grezza di spacco (Postbridge): onde larghe e buche, non grana fine
                dep = dep * 0.35 + 0.0035 * grezza * vrum(U.shape, 25, SEME + k + 2) + 0.005 * grezza * vrum(U.shape, 70, SEME + k + 3)
                col = col * (1 + 0.1 * vrum(U.shape, 45, SEME + k + 4))[..., None]
            if grezza > 1: col = col * (1 + 0.25 * (dep - gaussian_filter(dep, 4)) / max(grezza * 0.002, 1e-6))[..., None].clip(0.75, 1.2)
            if chips and parte == "fianco":
                up = Nw[..., 2]
                d, fr = G.scheggiature(U, V, SEME * 7 + k, chips, (0.02, 0.07), (0.006, 0.022), lambda U_, V_: (1 - np.abs(np.abs(up) - 0.5) * 2) ** 2)
                dep = dep + d; col = col * (1 + 0.25 * fr[..., None])
            col, dep = patina(col, dep, U, V, Pw, Nw, SEME + k)
            return dep, col
        return c

    def colore_muratura(k, quota_rel=None):
        """Muratura su una spazzata (parapetti): corsi lungo il percorso, altezza dalla quota vera."""
        def c(U, V, Pw, Nw, parte):
            vv = Pw[..., 2] - (quota_rel(Pw[..., 0]) if quota_rel else 0)
            dep, col, gm = muratura(V if parte == "fianco" else U, vv if parte == "fianco" else V, SEME + k)
            col, dep = patina(col, dep, U, V, Pw, Nw, SEME + k, gm)
            return dep, col
        return c

    def trave(nome, A, B, w, h, k, r=0.008, marcio=0.0, rotondo=False, su=(0, 0, 1), irregolare=0.0, mat=None, bagnato=0.0):
        """Trave squadrata (o palo tondo) di legno da A a B, sezione w×h."""
        if rotondo:
            n = 16; th = np.linspace(0, 2 * math.pi, n, endpoint=False); rg = np.random.default_rng(k)
            prof = np.stack([w / 2 * np.cos(th) * (1 + rg.normal(0, irregolare, n)), w / 2 * np.sin(th) * (1 + rg.normal(0, irregolare, n))], -1)
        else:
            prof = G.profilo_arrotondato(w, h, r)
        return G.spazza(nome, prof, G.percorso_retta(np.asarray(A, float), np.asarray(B, float), su), k, colore_legno(k, marcio, mat=mat, bagnato=bagnato), passo=0.008, ridotto=0.3)

    def blocco(nome, centro, dx, dy, dz, k, ang=0.0, raggio=0.015, chips=0, liscia=False, su=(0, 0, 1), grezza=1.0):
        c = np.array(centro, float); d = np.array([math.cos(ang), math.sin(ang), 0.0])
        rg = np.random.default_rng(SEME * 17 + k); rs = list(raggio * rg.uniform(0.6, 1.5, 4))
        return G.spazza(nome, G.profilo_arrotondato(dy, dz, rs), G.percorso_retta(c - d * dx / 2, c + d * dx / 2, su), k, colore_pietra(k, liscia, chips, grezza), passo=0.009, ridotto=0.3)

    def piano_griglia(nome, X, Y, Z, dep, col, maschera=None, ruvido=0.9, ridotto=0.3):
        posa = lambda U_, V_, d: np.stack([U_, V_, Z + d], -1)
        return lastra(nome, X, Y, dep, np.clip(col, 0, 1), posa, ridotto, maschera=maschera, ruvido=ruvido)

    def selciato(X, Y, seme, su_coltello=False, passo=0.1):
        """Ciottoli del piano (0751476c: ciottoli messi di taglio, a file di traverso): rilievo e tinta da celle di Voronoi."""
        rg = np.random.default_rng(seme); sh = X.shape
        x0, x1, y0, y1 = X.min(), X.max(), Y.min(), Y.max(); pts = []
        py = passo * (0.6 if su_coltello else 1.0); px = passo * (1.4 if su_coltello else 1.0)
        for x in np.arange(x0 - px, x1 + px, px):
            for y in np.arange(y0 - py, y1 + py, py): pts.append((x + rg.normal(0, px * 0.18), y + rg.normal(0, py * 0.18)))
        pts = np.array(pts); tr = cKDTree(pts * [1 / px, 1 / py]); dd, ii = tr.query(np.c_[X.ravel() / px, Y.ravel() / py], k=2)
        b = ((dd[:, 1] - dd[:, 0]) / 2).reshape(sh) * min(px, py); ii = ii[:, 0].reshape(sh)
        cup = 0.028 * smooth(0.005, 0.035, b) ** 0.7 * rg.uniform(0.7, 1.2, len(pts))[ii]
        tinte = lin(np.array(PI["tinte"])); tc = tinte[rg.integers(0, len(tinte), len(pts))][ii] * rg.uniform(0.78, 1.12, len(pts))[ii][..., None]
        g = smooth(0.012, 0.004, b); cc = tc * (1 + 0.06 * vrum(sh, 3, seme + 11))[..., None]
        cc = cc * (1 - g[..., None]) + lin(TI["terra"]) * 0.8 * g[..., None]
        return cup, cc, g

    # ================================================================ misure e impianto per tipo
    tri = lambda a, b, m=None: float(rm.triangular(a, m if m is not None else (a + b) / 2, b))
    NCAMP = {"una": 1, "due": 2, "tre": 3, "molte": int(rm.integers(4, 6)), None: 1}[campate]
    ALV = MT["alveo"].get(sotto, {"acqua_m": [0.3, 0.6]}); ACQUA_M = U01(ALV["acqua_m"])
    SPANS = []                  # campate: (x0, x1) lungo il ponte
    W = 2.0; XE = 4.0; ZD0 = 0.0; HS = 0.0; ZB = -1.2; XB = 2.0; ZW = None; Z_PIENA = None; RAMPA = 0.0
    if ARCO:
        MA = MT["arco"]
        luce_rng = MA["luce_m"]["una" if NCAMP == 1 else "piu"]
        if DA_SOME: luce_rng = [luce_rng[0], min(luce_rng[1], 9.0)]
        luci = [tri(luce_rng[0], luce_rng[1], 0.45 * (luce_rng[0] + luce_rng[1]))]
        for i in range(1, NCAMP): luci.append(luci[0] * rm.uniform(0.82, 1.0))
        if NCAMP >= 3:                                                                               # campata di mezzo più larga (campate_gemelle)
            mid = NCAMP // 2; luci = sorted(luci); luci = luci[:-1][::2][::-1] + [luci[-1]] + luci[:-1][1::2]
            luci = luci[:NCAMP]
        fs = [U01(MA["freccia_su_luce"][arco]) for _ in luci]
        if arco != "irregolare": fs = [fs[0]] * NCAMP
        PILA = U01(MA["pila_su_luce"]) * float(np.mean(luci)) if NCAMP > 1 else 0.0
        GH = [(0.25 + l / 14) * rm.uniform(0.85, 1.15) for l in luci]; RIEMP = U01(MA["riempimento_sopra_chiave"])
        W = U01(MA["larghezza_m"]["da_some" if DA_SOME else "carraio"])
        LT = sum(luci) + PILA * (NCAMP - 1); x = -LT / 2
        for l in luci: SPANS.append((x, x + l)); x += l + PILA
        SCH = U01(MA["schiena_gradi"])
        A_SP = rm.uniform(1.2, 2.0)
        HR = rm.uniform(0.8, 1.5) if "rampe_d_accesso" in parti else 0.0; LR = HR / math.tan(math.radians(rm.uniform(8, 12))) if HR else 0.0
        def zd_di(xx, XE_, HS_):
            xx = np.abs(np.asarray(xx, float)); t = np.clip(xx / XE_, 0, 1)
            rampa = HR * np.clip(1 - (xx - XE_) / max(LR, 1e-6), 0, 1) if HR else 0 * t
            if profilo == "a_schiena_d_asino": base = HS_ * (1 - t ** 2) ** 1.0 * (xx < XE_)
            elif profilo == "spezzato": base = HS_ * (1 - t) * (xx < XE_)
            else: base = 0 * t
            return np.where(xx < XE_, base + HR, rampa)
        for _ in range(3):                                                                           # spalle lunghe quanto serve alla sponda
            XE = LT / 2 + A_SP
            HS = math.tan(math.radians(SCH)) * XE * (0.5 if profilo == "a_schiena_d_asino" else 1.0) if profilo in ("a_schiena_d_asino", "spezzato") else 0.0
            ZS = [float(zd_di((a + b) / 2, XE, HS)) - l * f_ - g - RIEMP for (a, b), l, f_, g in zip(SPANS, luci, fs, GH)]
            ZB = min(ZS) - (rm.uniform(0.25, 0.6) if sotto == "fosso_asciutto" else rm.uniform(0.5, 1.1))
            A_SP = max(A_SP, 1.15 * abs(ZB))
        XB = LT / 2; zd = lambda xx: zd_di(xx, XE, HS)
        MIS.update({"luci": [round(l, 2) for l in luci], "freccia_su_luce": [round(f_, 3) for f_ in fs], "pila": round(PILA, 2), "ghiera": round(GH[0], 2),
                    "larghezza": round(W, 2), "lunghezza": round(2 * XE, 2), "schiena_gradi": round(SCH, 1) if HS else 0})
    elif tipo == "tronco_o_tavole_su_sponde":
        M_ = MT["tronco"]; LT = tri(*M_["luce_m"]); W = U01(M_["larghezza_m"]); XB = LT / 2 - 0.9; XE = LT / 2 - 0.35; ZB = -rm.uniform(0.8, 1.6)
        SPANS = [(-LT / 2, LT / 2)]; ZD0 = 0.0
    elif tipo == "passerella_su_cavalletti":
        M_ = MT["cavalletti"]; LT = tri(*M_["luce_m"]); W = U01(M_["larghezza_m"]); passo = U01(M_["passo_m"])
        nn = max(int(round(LT / passo)), 3); LT = nn * passo; XB = LT / 2 - 0.8; XE = LT / 2 - 0.2; ZB = -rm.uniform(0.9, 1.5)
        SPANS = [(-LT / 2 + i * passo, -LT / 2 + (i + 1) * passo) for i in range(nn)]
    elif LASTRE:
        M_ = MT["lastre"]; nn = NCAMP; ll = [U01(M_["lastra_lunga"]) for _ in range(nn)]; LT = sum(ll) + 0.2 * (nn - 1)
        W = U01(M_["lastra_larga"]) * (1 if rm.random() < 0.6 else 2); XB = LT / 2 - 0.3; XE = LT / 2 + 0.6; ZB = -rm.uniform(0.8, 1.3)
        x = -LT / 2
        for l in ll: SPANS.append((x, x + l)); x += l + 0.2
        ACQUA_M = min(ACQUA_M, 0.5)
    elif tipo == "di_legno_a_campate_su_pali":
        M_ = MT["pali"]; nn = max(NCAMP, 2); cl = U01(M_["campata_m"]); LT = nn * cl; W = U01(M_["larghezza_m"]); XB = LT / 2 - 1.0; XE = LT / 2 - 0.2
        ZB = -rm.uniform(1.6, 2.8); SPANS = [(-LT / 2 + i * cl, -LT / 2 + (i + 1) * cl) for i in range(nn)]
    elif tipo == "coperto":
        nn = NCAMP; cl = rm.uniform(6.0, 9.0) if nn == 1 else rm.uniform(5.0, 7.0); LT = nn * cl; W = rm.uniform(2.6, 3.6)
        XB = LT / 2 - 0.6; XE = LT / 2 + 0.4; ZB = -rm.uniform(2.0, 3.2); SPANS = [(-LT / 2 + i * cl, -LT / 2 + (i + 1) * cl) for i in range(nn)]
    else:                                                                                            # guado con pietre
        M_ = MT["guado"]; LT = rm.uniform(4.0, 8.0); W = 0.6; XB = LT / 2 - 0.4; XE = LT / 2 + 1.2; ZB = -rm.uniform(0.35, 0.6)
        ACQUA_M = min(max(ACQUA_M, 0.15), 0.32); SPANS = [(-LT / 2, LT / 2)]
    if not ARCO:
        zd = lambda xx: 0 * np.asarray(xx, float) + ZD0
        HR = LR = 0.0
    XR = XE + LR
    if sotto == "fosso_asciutto": ACQUA_M = 0.0
    ZW = ZB + ACQUA_M if ACQUA_M > 0.02 else None
    if sotto == "mulino_vicino": ZW = max(ZW if ZW is not None else -9, -0.32)       # la pescaia del mulino alza l'acqua quasi alla riva
    if ARCO and ZW is not None: ZW = min(ZW, min(ZS) - 0.15)
    Z_PIENA = (ZW if ZW is not None else ZB) + rm.uniform(0.6, 1.4) if PIENA else None
    if PIENA and ARCO: Z_PIENA = min(Z_PIENA, min(ZS) + 0.8)
    if PIENA and not ARCO: Z_PIENA = min(Z_PIENA, -0.25)
    MIS.update({"lunghezza": round(2 * max(XE, LT / 2), 2), "larghezza": round(W, 2), "fondo_alveo": round(ZB, 2), "acqua": round(ACQUA_M, 2)})

    # ================================================================ alveo: sponde, fondo, acqua
    LX = 2 * max(XR, LT / 2) + 6.0 if sotto != "mulino_vicino" else max(2 * max(XR, LT / 2) + 6.0, 2 * (XB + 8.0)); LY = max(10.0, W + 8.0) if sotto != "mulino_vicino" else W + 2 * 14.5; DU_T = max(0.025, LX / 1100)
    def profilo_alveo(X, Y):
        """Quota del terreno: fondo piatto con buche, sponde che salgono più ripide verso l'acqua, campagna a 0."""
        mea = 0.35 * np.sin(Y * 0.33 + SEME) * smooth(W / 2 + 1.5, W / 2 + 4.0, np.abs(Y))      # l'alveo serpeggia lontano dal ponte
        ax = np.abs(X + mea); t = np.clip((ax - XB) / max(XE - XB, 0.3), 0, 1)
        z = ZB + (0 - ZB) * (t ** 0.8 * (3 - 2 * t)) / 1.0 ** 1
        z = np.where(ax <= XB, ZB, np.where(ax >= XE, 0.0, ZB + (0 - ZB) * smooth(0, 1, t) ** 0.85))
        return z
    def terreno():
        X, Y = np.meshgrid(np.arange(-LX / 2, LX / 2 + DU_T / 2, DU_T), np.arange(-LY / 2, LY / 2 + DU_T / 2, DU_T), indexing="ij")
        sh = X.shape; s0 = SEME + 501
        Z = profilo_alveo(X, Y)
        fondo = smooth(ZB + 0.5, ZB + 0.05, Z); sponda = smooth(-0.05, -0.4, Z) * (1 - fondo)
        Z = Z + 0.04 * vrum(sh, 60, s0) * (1 - fondo) + 0.06 * vrum(sh, 40, s0 + 1) * fondo + 0.015 * vrum(sh, 10, s0 + 2)
        erba = lin(TI["erba"]) * (1 + 0.15 * vrum(sh, 12, s0 + 3) + 0.1 * vrum(sh, 3, s0 + 4))[..., None]
        terra = lin(TI["terra"]) * (1 + 0.15 * vrum(sh, 8, s0 + 5))[..., None]
        col = erba * (1 - sponda[..., None]) + terra * sponda[..., None]
        letto = lin(TI["ghiaia"] if sotto in ("torrente_sassoso", "lavandaie_o_guado") else TI["limo"]) * (1 + 0.18 * vrum(sh, 5, s0 + 6) + 0.1 * vrum(sh, 30, s0 + 7))[..., None]
        if sotto in ("torrente_sassoso", "lavandaie_o_guado", "mulino_vicino"):                   # ghiaia: punti chiari e scuri
            gr = vrum(sh, 1, s0 + 8); letto = letto * (1 + 0.25 * np.sign(gr) * smooth(0.5, 1.2, np.abs(gr)))[..., None]
            Z = Z + 0.012 * smooth(0.3, 1.2, gr) * fondo
        col = col * (1 - fondo[..., None]) + letto * fondo[..., None]
        gz = np.hypot(*np.gradient(Z, DU_T)); ripida = smooth(0.7, 1.2, gz) * (1 - fondo)            # dove la sponda è ripida affiora la roccia
        if ripida.any():
            roccia = G.tinta_pietra(PI, X, Y, s0 + 20, 2) * (0.8 + 0.25 * vrum(sh, 15, s0 + 21))[..., None]
            col = col * (1 - ripida[..., None]) + roccia * ripida[..., None]
            Z = Z + ripida * (0.06 * vrum(sh, 25, s0 + 22) + 0.025 * vrum(sh, 8, s0 + 23))
        if ZW is not None:                                                                       # riva bagnata e fangosa
            riva = smooth(ZW + 0.35, ZW + 0.02, Z); col = col * (1 - 0.35 * riva[..., None]) + lin(TI["fango"]) * 0.25 * riva[..., None]
        if PIENA:
            pl = smooth(Z_PIENA + 0.05, Z_PIENA - 0.1, Z) * (1 - fondo * 0.5)
            col = col * (1 - 0.5 * pl[..., None]) + lin(TI["limo"]) * 0.5 * pl[..., None]
        # strada che arriva al ponte (terra battuta, con le carreggiate se è carraio)
        Wr = (W - 0.2) / 2 if not GUADO else 0.5
        strada = smooth(Wr + 0.25, Wr - 0.1, np.abs(Y + 0.08 * np.sin(X * 0.5))) * smooth(XE - 0.4, XE + 0.2, np.abs(X))
        if GUADO: strada = smooth(0.6, 0.3, np.abs(Y)) * smooth(XB, XB + 0.6, np.abs(X))
        tb = lin(TI["terra_battuta"]) * (1 + 0.12 * vrum(sh, 8, s0 + 9))[..., None]
        if ARCO and not DA_SOME:
            solco = sum(smooth(0.12, 0.03, np.abs(Y - s * 0.75)) for s in (-1, 1)); tb = tb * (1 - 0.25 * solco[..., None]); Z = Z - 0.03 * solco * strada
        col = col * (1 - strada[..., None]) + tb * strada[..., None]
        if RAMPA:                                                                                # terra riportata che sale al piano di legno
            rp = smooth(XE + 1.6, XE, np.abs(X)) * smooth(Wr + 0.8, Wr, np.abs(Y)) * (np.abs(X) >= XE - 0.3)
            Z = Z + RAMPA * rp
        if NEVE:
            nv = smooth(-0.6, 0.3, vrum(sh, 25, s0 + 10) + 0.5) * (1 - 0.6 * strada) * smooth(ZB + 0.2, ZB + 0.6, Z)
            col = col * (1 - nv[..., None]) + lin([0.92, 0.94, 0.97]) * nv[..., None]; Z = Z + 0.05 * nv
        Zs = gaussian_filter(Z, 0.6)
        piano_griglia("terreno", X, Y, Zs, 0 * Zs, col, ruvido=0.95, ridotto=0.25)
        return X, Y, Zs
    def quota(x, y):
        X, Y, Z = TERRA; i = int(np.clip(round((x - X[0, 0]) / DU_T), 0, X.shape[0] - 1)); j = int(np.clip(round((y - Y[0, 0]) / DU_T), 0, X.shape[1] - 1)); return float(Z[i, j])

    # ================================================================ ponte ad arco di pietra
    def intradosso(i, passo):
        """Linea d'imposta dell'arco i: punti (x, z) dall'imposta sinistra a quella destra, normali verso il vuoto (in basso/dentro),
        ascissa curvilinea. Tutto sesto e ribassato: arco di cerchio (E222: freccia/luce); acuto: due archi che si incontrano
        in chiave; irregolare: arco di cerchio storto a mano (pietrame dei ponti da some)."""
        a, b = SPANS[i]; l = b - a; f = l * fs[i]; zs = ZS[i]; cx = (a + b) / 2
        if arco == "a_sesto_acuto":
            Rr = (l * l / 4 + f * f) / l; c1 = np.array([a + Rr, zs]); c2 = np.array([b - Rr, zs])
            t1 = math.atan2(f, cx - c1[0]); n = max(int(Rr * (math.pi - t1) / passo), 8)
            th = np.linspace(math.pi, t1, n); P1 = c1 + Rr * np.c_[np.cos(th), np.sin(th)]; N1 = (c1 - P1) / Rr
            th = np.linspace(math.pi - t1, 0, n); P2 = c2 + Rr * np.c_[np.cos(th), np.sin(th)]; N2 = (c2 - P2) / Rr
            P = np.vstack([P1, P2[1:]]); Nn = np.vstack([N1, N2[1:]])
        else:
            Rr = (l * l / 4 + f * f) / (2 * f); zc = zs + f - Rr
            t0 = math.atan2(zs - zc, -l / 2); t1 = math.atan2(zs - zc, l / 2); n = max(int(Rr * (t0 - t1) / passo), 8)
            th = np.linspace(t0, t1, n); P = np.c_[cx + Rr * np.cos(th), zc + Rr * np.sin(th)]; Nn = -np.c_[np.cos(th), np.sin(th)]
            if arco == "irregolare":
                tt = (P[:, 0] - a) / l; rg = np.random.default_rng(SEME + 40 + i)
                P[:, 1] += l * 0.035 * np.sin(math.pi * tt) * (rg.normal() + 0.6 * np.sin(2 * math.pi * tt + rg.uniform(0, 6)))
        S = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        return P, Nn, S

    def conci_ghiera(sa, dd, g, smid, seme):
        """I conci si disegnano su una griglia regolare (ascissa, distanza) e si leggono nei punti della faccia."""
        du = 0.008; s0 = float(sa.min()) - 0.02; SS, DD = np.meshgrid(np.arange(s0, float(sa.max()) + 0.03, du), np.arange(0, g + 0.02, du), indexing="ij")
        dg, cg, gg = _conci_ghiera(SS, DD, g, smid, seme)
        i = ((sa - s0) / du).astype(int).clip(0, SS.shape[0] - 1); j = (dd / du).astype(int).clip(0, SS.shape[1] - 1)
        return dg[i, j], cg[i, j], gg[i, j]

    def _conci_ghiera(sa, dd, g, smid, seme):
        """Conci della ghiera (ascissa sa lungo l'arco, dd fuori dall'intradosso): blocchi radiali con la chiave in mezzo
        (caso reale New River); di mattoni: due o tre rotoli di mattoni di testa."""
        r = np.random.default_rng(seme)
        if materia == "mattoni":
            hb = g / max(int(round(g / 0.12)), 2); righe = []
            for j in range(int(round(g / hb))):
                xs = [smid - 200 * 0.065 - (j % 2) * 0.03]
                while xs[-1] < smid + 200 * 0.065: xs.append(xs[-1] + 0.065 * r.uniform(0.97, 1.03))
                righe.append((j * hb, hb, np.array(xs), [1] * (len(xs) - 1), 0.0))
            dep, col, info = MF.pezzi(sa - sa.min() + 1, dd, seme, dict(MAT, tinte_b=[[k * 0.8 for k in t] for t in MAT["tinte"]]), [(z, h, xs - sa.min() + 1, fl, i_) for z, h, xs, fl, i_ in righe], 0.005, 0.0015, 0.004)
        else:
            wv = r.uniform(0.2, 0.32) if materia != "pietra_locale" or LUSSO > 0.3 else r.uniform(0.12, 0.22)
            xs = [smid - wv / 2]; xd = [smid + wv / 2]
            for _ in range(80): xs.insert(0, xs[0] - wv * r.uniform(0.85, 1.15)); xd.append(xd[-1] + wv * r.uniform(0.85, 1.15))
            xs = np.array(xs + xd) - sa.min() + 1
            dep, col, info = MF.pezzi(sa - sa.min() + 1, dd, seme, PI, [(0.0, g, xs, [0] * (len(xs) - 1), 0.0)], 0.006, 0.005, 0.012, ruvido=0.0012)
        return dep, col, info["giunto"]

    def faccia_ponte(nome, sgn, k):
        """Faccia di testa del ponte (lato a monte o a valle): muratura dal fondo dell'alveo al piano, tagliata dagli archi;
        la ghiera sporge di 2-3 cm; segni dell'acqua e del tempo dalla patina."""
        du = max(0.02, 2 * XR / 1000)
        xg = np.arange(-XR, XR + du / 2, du); arcs = []
        lo = np.maximum(ZB - 0.5, profilo_alveo(xg, np.full(xg.shape, sgn * W / 2)) - 0.45)              # sotto terra non serve
        for i in range(len(SPANS)):
            P, Nn, S = intradosso(i, du / 2); a, b = SPANS[i]; m = (xg > a) & (xg < b)
            lo[m] = np.interp(xg[m], P[:, 0], P[:, 1]); arcs.append((P, Nn, S))
        hi = zd(xg) + 0.0
        nt = int(math.ceil((hi - lo).max() / du)) + 1; T = np.linspace(0, 1, nt)
        X, TT = np.meshgrid(xg, T, indexing="ij"); Z = lo[:, None] + TT * (hi - lo)[:, None]
        dep, col, gm = muratura(X, Z, SEME + k)
        for i, (P, Nn, S) in enumerate(arcs):                                         # ghiera
            a, b = SPANS[i]; g = GH[i]; m = (X > a - g * 1.2) & (X < b + g * 1.2) & (Z > ZS[i] - 0.05)
            if not m.any(): continue
            tr = cKDTree(P); dd, ii = tr.query(np.c_[X[m], Z[m]]); sa = S[ii]
            sopra = ((np.c_[X[m], Z[m]] - P[ii]) * -Nn[ii]).sum(1) >= -0.002
            dpr, cr, gr = conci_ghiera(sa, dd, g, S[-1] / 2, SEME + 60 + i)
            ring = sopra & (dd <= g)
            dm = dep[m]; cm = col[m]; gmm = gm[m]
            dm[ring] = dpr[ring] + 0.025 * smooth(g, g - 0.01, dd[ring]); cm[ring] = cr[ring]; gmm[ring] = gr[ring]
            if decoro == "chiave_d_arco_scolpita":                                    # chiave sporgente con una rosa scolpita
                kc = ring & (np.abs(sa - S[-1] / 2) < 0.16)
                rr = np.hypot(sa[kc] - S[-1] / 2, dd[kc] - g * 0.55)
                dm[kc] += 0.03 + 0.012 * np.cos(rr * 70) * smooth(0.12, 0.0, rr) + 0.008 * np.cos(np.arctan2(dd[kc] - g * 0.55, sa[kc] - S[-1] / 2) * 6) * smooth(0.1, 0.03, rr)
            dep[m] = dm; col[m] = cm; gm[m] = gmm
        if decoro == "stemma_o_iscrizione" and sgn > 0:                               # lapide con lo stemma sopra la chiave della campata maggiore
            i = int(np.argmax([b - a for a, b in SPANS])); a, b = SPANS[i]; cx = (a + b) / 2; cz = ZS[i] + (b - a) * fs[i] + GH[i] + 0.35
            cz = min(cz, float(zd(cx)) - 0.35); q = np.maximum(np.abs(X - cx) / 0.32, np.abs(Z - cz) / 0.42); lap = q < 1
            sc = ((X - cx) / 0.2) ** 2 + ((Z - cz - 0.05) / 0.26) ** 2 * (1 + 0.6 * (Z < cz))
            dep[lap] = 0.03 + 0.004 * vrum(X.shape, 2, SEME + 9)[lap] - 0.006 * (smooth(1.02, 0.98, q[lap]))
            dep[lap] += 0.012 * smooth(1.05, 0.9, sc[lap]) - 0.006 * smooth(0.3, 0.2, np.abs(sc[lap] - 0.6))
            col[lap] = G.tinta_pietra(PI, X, Z, SEME + 8, 1)[lap] * 1.08
        Pw = np.stack([X, np.full(X.shape, sgn * W / 2), Z], -1); Nw = np.zeros(X.shape + (3,)); Nw[..., 1] = sgn
        col, dep = patina(col, dep, X, Z, Pw, Nw, SEME + k, gm)
        if MUSCHIO:                                                                   # edera che cade dalla spalla (4a739ba8)
            for sx in (-1, 1):
                if np.random.default_rng(SEME + k + sx).random() < 0.65:
                    xs0 = sx * (LT / 2 + rm.uniform(-0.3, 0.8)); ztop = float(zd(xs0)); edera_su(X, Z, dep, col, xs0 - 0.9, xs0 + 0.9, ztop, max(ZB, ztop - 3.5), SEME + k + 5 + sx)
        Pg = Pw.copy(); Ng = Nw
        return G.griglia_in_blender(nome, X, TT, Pg, Ng, dep, col, 0.3, ruvido=0.9)

    def edera_su(X, Z, dep, col, x0, x1, ztop, zbot, seme):
        """Edera che pende da una quota (MF.edera cresce dal basso: si disegna su una griglia regolare capovolta e si riporta)."""
        du = 0.01; Lw, Hw = x1 - x0, ztop - zbot
        Ue, Ve = np.meshgrid(np.arange(0, Lw, du), np.arange(0, Hw, du), indexing="ij")
        de, ce = MF.edera(Ue, Ve, Lw, Hw, np.zeros(Ue.shape), np.full(Ue.shape + (3,), -1.0), seme, FM)
        m = (X >= x0) & (X < x1 - du) & (Z <= ztop) & (Z > zbot + du)
        i = ((X[m] - x0) / du).astype(int).clip(0, Ue.shape[0] - 1); j = ((ztop - Z[m]) / du).astype(int).clip(0, Ue.shape[1] - 1)
        ok = ce[i, j, 0] >= 0
        dm = dep[m]; cm = col[m]; dm[ok] = np.maximum(dm[ok], de[i, j][ok]); cm[ok] = ce[i, j][ok]; dep[m] = dm; col[m] = cm

    def sottarco(i, k):
        """Intradosso della volta: filari di conci (o mattoni) che corrono lungo la larghezza, sfalsati; umido e calcare colato."""
        P, Nn, S = intradosso(i, 0.02)
        yy = np.arange(-W / 2 - 0.004, W / 2 + 0.005, 0.02); SS, YY = np.meshgrid(S, yy, indexing="ij")
        Xp = np.interp(SS, S, P[:, 0]); Zp = np.interp(SS, S, P[:, 1])
        Nx = np.interp(SS, S, Nn[:, 0]); Nz = np.interp(SS, S, Nn[:, 1])
        r = np.random.default_rng(SEME + 70 + i)
        if materia == "mattoni":
            righe, _ = MF.righe_mattoni(r, W + 0.1, S[-1] + 0.1, "mattoni_a_fascia", FM)
            dep, col, info = MF.pezzi(YY + W / 2 + 0.01, SS, SEME + 70 + i, dict(MAT, tinte_b=[[k_ * 0.8 for k_ in t] for t in MAT["tinte"]]), righe, 0.006, 0.0015, 0.004)
        else:
            wv = r.uniform(0.2, 0.32) if LUSSO > 0.3 else r.uniform(0.13, 0.22); righe = []; z = -r.uniform(0, wv)
            while z < S[-1] + 0.01:
                xs = [-r.uniform(0, 0.4)]
                while xs[-1] < W + 0.1: xs.append(xs[-1] + r.uniform(0.3, 0.75))
                righe.append((z, wv * r.uniform(0.85, 1.15), np.array(xs), [0] * (len(xs) - 1), 0.0)); z = righe[-1][0] + righe[-1][1]
            dep, col, info = MF.pezzi(YY + W / 2 + 0.01, SS, SEME + 70 + i, PI, righe, 0.008, 0.006, 0.014, ruvido=0.002)
        col = col * 0.82                                                                   # sotto l'arco: ombra umida
        calc = smooth(0.5, 1.3, vrum(SS.shape, 20, SEME + 71)) * info["giunto"] * smooth(0.3, 0.0, np.abs(SS / S[-1] - 0.5))
        col = col * (1 - 0.5 * calc[..., None]) + lin([0.86, 0.85, 0.8]) * 0.5 * calc[..., None]
        Pg = np.stack([Xp, YY, Zp], -1); Ng = np.stack([Nx, 0 * Nx, Nz], -1)
        Nw = Ng.copy(); col, dep = patina(col, dep, SS, YY, Pg, Nw, SEME + 72 + i, info["giunto"])
        return G.griglia_in_blender(f"sottarco{i}", SS, YY, Pg, Ng, dep, col, 0.3, ruvido=0.92)

    def piano_verticale(nome, x, verso, z0, z1, y0, y1, k):
        """Fianco di pila o di spalla sotto l'imposta (piano x = cost.), muratura e patina."""
        du = 0.02; yy = np.arange(y0, y1 + du / 2, du); zz = np.arange(z0, z1 + du / 2, du); YY, ZZ = np.meshgrid(yy, zz, indexing="ij")
        dep, col, gm = muratura(YY, ZZ, SEME + k)
        Pg = np.stack([np.full(YY.shape, x), YY, ZZ], -1); Ng = np.zeros(YY.shape + (3,)); Ng[..., 0] = verso
        col, dep = patina(col, dep, YY, ZZ, Pg, Ng, SEME + k, gm)
        return G.griglia_in_blender(nome, YY, ZZ, Pg, Ng, dep, col, 0.3, ruvido=0.9)

    def faccia_piana(nome, A, B, z0, z1, k, cima=None):
        """Faccia verticale da A a B (in pianta) fra z0 e z1 (cima(u) facoltativa): rostri, torre, muri delle rampe."""
        A = np.asarray(A, float); B = np.asarray(B, float); L = float(np.linalg.norm(B - A)); d = (B - A) / max(L, 1e-6); n = np.array([d[1], -d[0]])
        du = 0.02; uu = np.arange(0, L + du / 2, du); hi = np.full(uu.shape, z1) if cima is None else cima(uu)
        nt = int(math.ceil((hi - z0).max() / du)) + 1; T = np.linspace(0, 1, nt); UU, TT = np.meshgrid(uu, T, indexing="ij")
        ZZ = z0 + TT * (hi - z0)[:, None]
        dep, col, gm = muratura(UU, ZZ, SEME + k)
        Pg = np.stack([A[0] + UU * d[0], A[1] + UU * d[1], ZZ], -1); Ng = np.zeros(UU.shape + (3,)); Ng[..., 0] = n[0]; Ng[..., 1] = n[1]
        col, dep = patina(col, dep, UU, ZZ, Pg, Ng, SEME + k, gm)
        return G.griglia_in_blender(nome, UU, TT, Pg, Ng, dep, col, 0.3, ruvido=0.9)

    # ================================================================ parti comuni: piano, parapetti, alveo con acqua e sassi
    def piano_strada(nome, x0, x1, y0, y1, k, quota=None, maschera_fn=None, tipo_p=None):
        """Piano di calpestio di pietra: ciottoli (di taglio sul ponte da some), o terra battuta con le carreggiate."""
        du = 0.02; X, Y = np.meshgrid(np.arange(x0, x1 + du / 2, du), np.arange(y0, y1 + du / 2, du), indexing="ij"); sh = X.shape
        Zb = zd(X) if quota is None else quota(X, Y)
        tipo_p = tipo_p or ("terra" if (not DA_SOME and LUSSO < 0.22) else "ciottoli")
        if tipo_p == "ciottoli":
            cup, cc, g = selciato(X, Y, SEME + k, su_coltello=DA_SOME, passo=0.09 if DA_SOME else 0.12)
            usura = smooth(W * 0.45, 0.0, np.abs(Y)) if DA_SOME else sum(smooth(0.25, 0.0, np.abs(Y - s * 0.75)) for s in (-1, 1))
            dep = cup * (1 - 0.45 * usura); col = cc * (1 + 0.08 * usura)[..., None]
        else:
            dep = 0.01 * vrum(sh, 30, SEME + k) + 0.004 * vrum(sh, 5, SEME + k + 1); g = np.zeros(sh)
            solco = sum(smooth(0.12, 0.03, np.abs(Y - s * min(0.75, W / 2 - 0.4))) for s in (-1, 1)); dep = dep - 0.03 * solco
            col = lin(TI["terra_battuta"]) * (1 + 0.12 * vrum(sh, 8, SEME + k + 2))[..., None] * (1 - 0.2 * solco[..., None])
            ghi = smooth(0.8, 1.6, vrum(sh, 2, SEME + k + 3)); col = col * (1 - 0.4 * ghi[..., None]) + lin(TI["ghiaia"]) * 0.4 * ghi[..., None]
        Pw = np.stack([X, Y, Zb], -1); Nw = np.zeros(sh + (3,)); Nw[..., 2] = 1
        col, dep = patina(col, dep, X, Y, Pw, Nw, SEME + k, g if tipo_p == "ciottoli" else None)
        if ERBA:                                                                     # erba ai bordi del selciato (0751476c)
            bordo = smooth(W / 2 - 0.5, W / 2 - 0.05, np.abs(Y)) * smooth(0.8, 1.5, vrum(sh, 12, SEME + k + 4) + 0.5)
            col = col * (1 - bordo[..., None]) + lin(TI["erba"]) * bordo[..., None]
        m = maschera_fn(X, Y) if maschera_fn else None
        return piano_griglia(nome, X, Y, Zb, dep, col, maschera=m, ruvido=0.92)

    def parapetto_pietra(nome, pts, k, tp, hp, coltello=False):
        """Parapetto di muratura lungo la polilinea pts (al piede), con la copertina di lastre giuntate o di pietre a coltello."""
        pts = np.asarray(pts, float)
        prof = G.profilo_arrotondato(tp, hp, [0.01, 0.01, 0.02, 0.02], centro=(0.0, hp / 2 - 0.04))
        G.spazza(nome, prof, G.percorso_polilinea(pts), k, colore_muratura(k, lambda x: np.interp(x, pts[:, 0], pts[:, 2]) if np.all(np.diff(pts[:, 0]) > 0) else zd(x)),
                 passo=0.02, ridotto=0.3, ruvido=0.9)
        if coltello:                                                                  # copertina a coltello (High Sweden): pietre ritte e sfalsate
            f, L = G.percorso_polilinea(pts); tt = []; t = 0.0; rg = np.random.default_rng(SEME + k)
            while t < L: tt.append(t); t += rg.uniform(0.1, 0.17)
            P, T, N, B = f(np.array(tt)); posti = []
            for p, tv in zip(P, T):
                ang = math.atan2(tv[1], tv[0]) + math.pi / 2 + rg.normal(0, 0.12)
                posti.append((p + np.array([0, 0, hp - 0.06]), tp * rg.uniform(0.95, 1.15), ang, (rg.uniform(0.22, 0.35), rg.uniform(0.5, 0.85)), 0.15, rg.integers(12, 20)))
            G.sassi_uniti(nome + "_coltello", posti, SEME + k + 1, PI, ETAP, 0.4 if MUSCHIO else 0.05, suddivisioni=2, rug=0.05, tinta=np.clip(np.array(PI["tinte"]) * 1.25, 0, 1))
        else:
            sp = rm.uniform(*MT["parapetto"]["copertina_sporge"]); hc = rm.uniform(0.1, 0.16)
            pr2 = G.profilo_arrotondato(tp + 2 * sp, hc, [0.008, 0.008, 0.03, 0.03], centro=(0.0, hp - 0.04 + hc / 2))
            rg = np.random.default_rng(SEME + k + 3); f, L = G.percorso_polilinea(pts)
            giunti = np.cumsum(rg.uniform(0.5, 1.0, int(L / 0.5) + 3)) - rg.uniform(0, 0.5)
            def ccop(U, V, Pw, Nw, parte):
                idx = np.searchsorted(giunti, V); dg = np.minimum(np.abs(V - giunti[np.clip(idx - 1, 0, len(giunti) - 1)]), np.abs(giunti[np.clip(idx, 0, len(giunti) - 1)] - V))
                col = G.tinta_pietra(PI, U, V, SEME + k + 4, k) * (0.9 + 0.2 * ((idx * 0.618) % 1))[..., None]
                dep = 0.0015 * vrum(U.shape, 4, SEME + k) - 0.006 * smooth(0.008, 0.0, dg) + 0.003 * ((idx * 0.37) % 1)
                if parte == "fianco":
                    d, fr = G.scheggiature(U, V, SEME + k + 5, int(L * (1.5 if ETAP > 1.2 else 0.5)), (0.02, 0.06), (0.005, 0.018), lambda U_, V_: (1 - np.abs(np.abs(Nw[..., 2]) - 0.5) * 2) ** 2)
                    dep = dep + d; col = col * (1 + 0.25 * fr[..., None])
                col, dep = patina(col, dep, U, V, Pw, Nw, SEME + k + 6, smooth(0.01, 0.0, dg))
                return dep, col
            G.spazza(nome + "_copertina", pr2, (f, L), k + 1, ccop, passo=0.012, ridotto=0.3, ruvido=0.85)

    def parapetto_legno(nome, pts, k, alto=None, passo=None, un_lato_corrimano=False):
        """Montanti e due correnti (Point Reyes), o un solo corrimano (Waggoners Wells); saettoni verso fuori ogni due montanti."""
        pts = np.asarray(pts, float); f, L = G.percorso_polilinea(pts)
        alto = alto or U01(MT["parapetto"]["legno_alto"]); passo = passo or U01(MT["parapetto"]["montanti_passo"])
        n = max(int(L / passo), 1); tt = np.linspace(0, L, n + 1); P, T, N, B = f(tt); rg = np.random.default_rng(SEME + k)
        for j, (p, tv) in enumerate(zip(P, T)):
            trave(f"{nome}_montante{j}", p - (0, 0, 0.25), p + (0, 0, alto + rg.normal(0, 0.01)), 0.11, 0.11, k + j, marcio=0.2 * ETAP)
        for h, nm in ((alto - 0.02, "corrimano"), (alto * 0.5, "corrente")):
            if un_lato_corrimano and nm == "corrente": continue
            pp = P + np.array([0, 0, h]) + N * 0.07 * (1 if pts[0][1] > 0 else -1)
            for j in range(len(pp) - 1):
                trave(f"{nome}_{nm}{j}", pp[j] - T[j] * 0.06, pp[j + 1] + T[j] * 0.06, 0.08, 0.1, k + 40 + j + (0 if nm == "corrimano" else 70), rotondo=nm == "corrimano" and LUSSO < 0.3, irregolare=0.05, marcio=0.15 * ETAP)

    def alveo():
        global_obs = []
        if ZW is not None:
            xs = np.linspace(0, LX / 2, 3000); zz = profilo_alveo(xs, np.full(xs.shape, 0.0)); xw = float(xs[np.argmax(zz >= ZW)] if (zz >= ZW).any() else LX / 2) + 0.45
            onde = 0.009 if sotto in ("torrente_sassoso", "lavandaie_o_guado") else 0.003
            colw = lin(TI["acqua_torrente"] if sotto in ("torrente_sassoso", "lavandaie_o_guado") else TI["acqua_fiume"])
            G.acqua_piana("acqua", [(-xw, -LY / 2), (xw, -LY / 2), (xw, LY / 2), (-xw, LY / 2)], ZW, SEME, colore=colw,
                          torbida=0.5 if sotto in ("torrente_sassoso", "lavandaie_o_guado") else 0.75, passo=0.03, onde=onde)
        rg = np.random.default_rng(SEME + 300); posti = []
        n_letto = {"torrente_sassoso": 110, "lavandaie_o_guado": 50, "mulino_vicino": 40, "salici_e_canne": 20, "fiume_lento": 12, "fosso_asciutto": 25}.get(sotto, 20)
        for _ in range(n_letto):
            x = rg.uniform(-XB, XB); y = rg.uniform(-LY / 2 + 0.3, LY / 2 - 0.3)
            if OSTACOLI and any(abs(x - ox) < hx and abs(y - oy) < hy for ox, oy, hx, hy in OSTACOLI): continue
            L = rg.uniform(0.12, 0.5) if sotto == "torrente_sassoso" else rg.uniform(0.08, 0.3)
            posti.append(((x, y, quota(x, y)), L, rg.uniform(0, 6.3), None, rg.uniform(0.2, 0.5), None))
        for _ in range(int(rg.integers(10, 20))):                                               # massi sulle sponde (0751476c)
            sx = rg.choice([-1, 1]); x = sx * rg.uniform(XB - 0.2, XB + 0.6 * (XE - XB)); y = rg.uniform(-LY / 2 + 0.5, LY / 2 - 0.5)
            if abs(y) < W / 2 + 0.6: continue                                                   # niente massi sull'impalcato né sotto
            posti.append(((x, y, quota(x, y)), rg.uniform(0.35, 0.9), rg.uniform(0, 6.3), None, rg.uniform(0.25, 0.45), None))
        if sotto in ("torrente_sassoso", "lavandaie_o_guado"):                                  # sponda ripida del torrente: massi incastrati nella scarpata, non una parete liscia (0751476c)
            for _ in range(int(LY * 10)):
                sx = rg.choice([-1, 1]); x = sx * rg.uniform(XB - 0.6, XE + 0.3); y = rg.uniform(-LY / 2 + 0.3, LY / 2 - 0.3)
                if abs(y) < W / 2 + 0.5: continue                                               # mai sotto o sopra l'impalcato
                if OSTACOLI and any(abs(x - ox) < hx and abs(y - oy) < hy for ox, oy, hx, hy in OSTACOLI): continue
                pend = abs(quota(x + 0.25, y) - quota(x - 0.25, y)) / 0.5
                if pend < 0.55: continue
                posti.append(((x, y, quota(x, y)), rg.uniform(0.3, 0.85), rg.uniform(0, 6.3), None, rg.uniform(0.3, 0.5), None))
        G.sassi_uniti("sassi_alveo", posti, SEME + 301, PI, ETAP, 0.5 if MUSCHIO or sotto == "salici_e_canne" else 0.15, bagnato_sotto=ZW, suddivisioni=3)
        # erba lunga sul ciglio delle sponde
        pe = []
        for _ in range(140):
            sx = rg.choice([-1, 1]); x = sx * rg.uniform(XE - 0.4, XE + 1.6); y = rg.uniform(-LY / 2 + 0.3, LY / 2 - 0.3)
            if abs(y) < W / 2 + 0.3: continue
            pe.append((x, y, quota(x, y)))
        G.ciuffi("erba_sponde", pe, (0.18, 0.45), [TI["erba"], [0.4, 0.46, 0.22], [0.5, 0.5, 0.3]] if not NEVE else [[0.55, 0.5, 0.35]], SEME + 302, fili=(5, 12), piega=0.3)

    # ================================================================ costruzione
    OSTACOLI = []; PIAZZOLE = []; ROSTRI = []
    if ARCO:
        for i in range(len(SPANS) - 1):
            xa, xb = SPANS[i][1], SPANS[i + 1][0]; xm = (xa + xb) / 2; e = PILA * U01(MT["rostro"]["sporge_su_pila"])
            OSTACOLI.append((xm, 0.0, PILA / 2 + 0.3, W / 2 + e + 0.3))
            if "rostri_contro_la_corrente" in parti:
                for sgn in (-1, 1):
                    if sgn > 0 and rm.random() < 0.4: continue                                          # a valle non sempre
                    ROSTRI.append((i, sgn, xa, xb, xm, e))
        if "piazzole_sopra_i_rostri" in parti:
            for r_ in ROSTRI:
                if rm.random() < 0.7 or not PIAZZOLE: PIAZZOLE.append(r_)
    # piano dei ponti senza arco: sopra la sponda di quanto lo alzano soglie, travi e tavole
    if tipo == "tronco_o_tavole_su_sponde":
        D_TR = U01(MT["tronco"]["diametro_m"]); T_TV = U01(MT["tronco"]["tavola_spessa"]); ZD0 = 0.04 + D_TR + T_TV
    elif tipo == "passerella_su_cavalletti":
        T_TV = 0.05; ZD0 = rm.uniform(0.3, 0.55)
    elif tipo in ("di_legno_a_campate_su_pali", "coperto"):
        T_TV = 0.07; ZD0 = rm.uniform(0.25, 0.45)
    elif LASTRE:
        T_SL = U01(MT["lastre"]["lastra_spessa"]); Z_PT = max((ZW if ZW is not None else ZB + 0.3) + U01(MT["lastre"]["pila_alta_sopra_acqua"]), -0.2); ZD0 = Z_PT + T_SL
    if not ARCO and not GUADO: RAMPA = max(ZD0 - 0.03, 0.0)
    if LEGNO_T or LASTRE:
        for (a, b) in SPANS[1:]: OSTACOLI.append((a, 0.0, 0.6, W / 2 + 1.0))
    TERRA = terreno()
    alveo()

    if ARCO:
        TP = U01(MT["parapetto"]["spesso"]); HP = U01(MT["parapetto"]["pietra_basso_da_some" if DA_SOME else "pietra_alto"])
        for sgn in (-1, 1): faccia_ponte(f"testa{'_monte' if sgn < 0 else '_valle'}", sgn, 100 + (sgn > 0))
        for i in range(len(SPANS)): sottarco(i, 200 + i)
        for i, (a, b) in enumerate(SPANS):
            piano_verticale(f"fianco{i}_s", a, 1, ZB - 0.5, ZS[i] + 0.03, -W / 2, W / 2, 220 + 2 * i)
            piano_verticale(f"fianco{i}_d", b, -1, ZB - 0.5, ZS[i] + 0.03, -W / 2, W / 2, 221 + 2 * i)
        for (i, sgn, xa, xb, xm, e) in ROSTRI:                                                          # rostri a cuneo, col cappello
            piaz = any(p[0] == i and p[1] == sgn for p in PIAZZOLE)
            zr = float(zd(xm)) - 0.02 if piaz else min(ZS[i], ZS[i + 1]) + rm.uniform(0.2, 0.6); hcap = 0.0 if piaz else min(0.5, e * 0.6)
            A = np.array([xa, sgn * W / 2]); C = np.array([xm, sgn * (W / 2 + e)]); B = np.array([xb, sgn * W / 2]); ct = (A + B + C) / 3
            for j, (P0, P1, giu) in enumerate(((A, C, True), (C, B, False))):
                Lf = float(np.linalg.norm(P1 - P0)); d = (P1 - P0) / Lf; n = np.array([d[1], -d[0]])
                if np.dot(n, (P0 + P1) / 2 - ct) < 0: P0, P1, giu = P1, P0, not giu
                cima = (lambda u, Lf=Lf, giu=giu: zr + hcap * (1 - u / Lf) if giu else zr + hcap * (u / Lf))
                faccia_piana(f"rostro{i}_{sgn}_{j}", P0, P1, ZB - 0.5, zr, 260 + 4 * i + j + (sgn > 0) * 2, cima=cima)
            if piaz:
                tri_m = lambda X, Y, A=A, B=B, C=C: G.dentro_poligono(X, Y, [tuple(A), tuple(C), tuple(B)])
                piano_strada(f"piazzola{i}_{sgn}", xa - 0.02, xb + 0.02, min(A[1], C[1]) - 0.02, max(A[1], C[1]) + 0.02, 280 + i, quota=lambda X, Y, xm=xm: zd(xm) + 0 * X, maschera_fn=tri_m)
            else:
                du = 0.02; X, Y = np.meshgrid(np.arange(xa - 0.02, xb + 0.03, du), np.arange(min(A[1], C[1]) - 0.02, max(A[1], C[1]) + 0.03, du), indexing="ij")
                mk = G.dentro_poligono(X, Y, [tuple(A + [0, -sgn * 0.01]), tuple(C), tuple(B + [0, -sgn * 0.01])])
                Zc = zr + hcap * (1 - np.clip((np.abs(Y) - W / 2) / e, 0, 1))
                dep, col, gm = muratura(X, np.abs(Y), SEME + 290 + i, "conci"); Pw = np.stack([X, Y, Zc], -1); Nw = np.zeros(X.shape + (3,)); Nw[..., 2] = 0.8; Nw[..., 1] = sgn * 0.6
                col, dep = patina(col, dep, X, Y, Pw, Nw, SEME + 291 + i, gm)
                piano_griglia(f"cappello{i}_{sgn}", X, Y, Zc, dep, col, maschera=mk)
            if PIENA and sgn < 0:                                                                       # rami e paglia portati dalla piena, contro il rostro a monte
                rg = np.random.default_rng(SEME + 330 + i)
                for q in range(int(rg.integers(5, 10))):
                    a0 = C + np.array([rg.normal(0, 0.3), -abs(rg.normal(0.15, 0.1))]); ln = rg.uniform(0.6, 1.8); an = rg.uniform(0, 6.3)
                    p0 = np.array([a0[0], a0[1], (ZW or ZB) + rg.uniform(0.0, 0.3)]); p1 = p0 + np.array([ln * math.cos(an), ln * math.sin(an) * 0.4, rg.uniform(-0.1, 0.3)])
                    G.tubo(f"ramo_piena{i}_{q}", [p0, (p0 + p1) / 2 + rg.normal(0, 0.05, 3), p1], np.linspace(rg.uniform(0.02, 0.05), 0.01, 3), [0.32, 0.27, 0.2], lati=6)
        # parapetti: polilinea al piede, con le piazzole e le ali che si aprono alle teste
        def linea_parapetto(sgn):
            yb = sgn * (W / 2 - TP / 2); pts = [(-(XR + 0.8), sgn * (W / 2 + 0.45), 0.0)]
            xs_ = list(np.arange(-XR, XR + 0.001, 0.25))
            for (i, s2, xa, xb, xm, e) in PIAZZOLE:
                if s2 == sgn: xs_ = [x for x in xs_ if not (xa - 0.05 < x < xb + 0.05)] + [xa, xm, xb]
            for x in sorted(xs_):
                y = yb
                for (i, s2, xa, xb, xm, e) in PIAZZOLE:
                    if s2 == sgn and abs(x - xm) < 1e-6: y = sgn * (W / 2 + e - TP * 1.2)
                pts.append((x, y, float(zd(x))))
            pts.append((XR + 0.8, sgn * (W / 2 + 0.45), 0.0)); return pts
        if PARAPETTO == "parapetto_di_pietra":
            for sgn in (-1, 1): parapetto_pietra(f"parapetto{'_monte' if sgn < 0 else '_valle'}", linea_parapetto(sgn), 500 + 10 * (sgn > 0), TP, HP, coltello=DA_SOME and materia == "pietra_locale" and rm.random() < 0.75)
        elif PARAPETTO == "parapetto_di_legno":
            TP = 0.14
            for sgn in (-1, 1): parapetto_legno(f"parapetto{'_monte' if sgn < 0 else '_valle'}", [p for p in linea_parapetto(sgn)[1:-1]], 500 + 10 * (sgn > 0))
        else:
            TP = 0.0
        piano_strada("piano", -XR - 0.02, XR + 0.02, -W / 2 - 0.01, W / 2 + 0.01, 400)
        MIS.update({"parapetto_alto": round(HP, 2) if PARAPETTO == "parapetto_di_pietra" else None, "rampe_alte": round(HR, 2) if HR else None})


    # ================================================================ ponti di legno, lastre e guado
    def tavolato(x0, x1, y0, y1, z_top, k, larga=None, spessa=None, gioco=(0.008, 0.025), su_y=True):
        """Tavole di traverso (lungo y) da x0 a x1, una per una: gioco fra le tavole, teste storte, rotte o mancanti (Pond Bridge)."""
        rg = np.random.default_rng(SEME + k); x = x0; j = 0; mancano = []
        larga = larga or MT["tronco"]["tavola_larga"]; spessa = spessa or T_TV
        n_tot = int((x1 - x0) / np.mean(larga)); rotte = set(rg.choice(n_tot, size=min(n_tot, int(rg.integers(1, 3))), replace=False)) if ROTTE and n_tot > 4 else set()
        manca = set(list(rotte)[:1]) if ROTTE and rg.random() < 0.8 else set()
        while x < x1 - 0.05:
            w = rg.uniform(*larga); xc = x + w / 2
            if j in manca: mancano.append(round(xc, 2))
            else:
                a0 = y0 - rg.uniform(0, 0.05); a1 = y1 + rg.uniform(0, 0.05); tilt = rg.normal(0, 0.008)
                if j in rotte: a1 = y0 + (y1 - y0) * rg.uniform(0.45, 0.75)                     # tavola spezzata: ne resta un pezzo
                zc = z_top - spessa / 2 + rg.normal(0, 0.004)
                trave(f"tavola{k}_{j}", (xc + tilt * 3, a0, zc), (xc - tilt * 3, a1, zc + rg.normal(0, 0.006)), w - rg.uniform(*gioco), spessa, k + j * 3,
                      r=0.004, marcio=(0.5 if j in rotte else 0.15) * min(ETAP, 2), su=(0, 0, 1))
            x += w; j += 1
        if mancano: MIS["tavole_mancanti"] = mancano
        return j

    def palo(nome, x, y, z_top, d, k, sotto_m=0.6):
        zb = quota(x, y) - sotto_m
        return trave(nome, (x, y, zb), (x, y, z_top), d, d, k, rotondo=True, irregolare=0.05, marcio=0.35 * min(ETAP, 2), bagnato=0.3)

    def crib(nome, xs, z_top, k):
        """Spalla a gabbia di tronchi sulla sponda: tronchi lungo y uno sull'altro fino al piano."""
        zq = quota(xs, 0.0) - 0.3; d = 0.26; j = 0
        while zq < z_top - 0.05:
            trave(f"{nome}{j}", (xs, -W / 2 - 0.35, zq + d / 2), (xs, W / 2 + 0.35, zq + d / 2), d, d, k + j, rotondo=True, irregolare=0.06, marcio=0.3)
            zq += d * 0.85; j += 1

    def legno_e_lastre():
        global_ = None
        lati = (-1, 1)
        if tipo == "tronco_o_tavole_su_sponde":
            for sx in (-1, 1):                                                                       # soglie mezze interrate sulle sponde
                trave(f"soglia{sx}", (sx * (LT / 2 - 0.4), -W / 2 - 0.3, 0.02), (sx * (LT / 2 - 0.4), W / 2 + 0.3, 0.02), 0.3, 0.3, 600 + sx, rotondo=True, irregolare=0.06, marcio=0.4)
            ns = 2 if W < 1.4 else 3; ys = np.linspace(-W / 2 + 0.18, W / 2 - 0.18, ns)
            for j, y in enumerate(ys):                                                               # travi di tronco (Charlotte)
                trave(f"tronco{j}", (-LT / 2, y, 0.04 + D_TR / 2), (LT / 2, y + rm.normal(0, 0.03), 0.04 + D_TR / 2 + rm.normal(0, 0.02)), D_TR, D_TR, 610 + j, rotondo=True, irregolare=0.05, marcio=0.25 * ETAP)
            tavolato(-LT / 2 + 0.05, LT / 2 - 0.05, -W / 2, W / 2, ZD0, 620, larga=MT["tronco"]["tavola_larga"])
            if PARAPETTO == "nessun_parapetto" and rm.random() < 0.7:                                # tronchi di bordo inchiodati sopra (Charlotte)
                for sg in lati: trave(f"bordo{sg}", (-LT / 2 + 0.1, sg * (W / 2 - 0.08), ZD0 + 0.08), (LT / 2 - 0.1, sg * (W / 2 - 0.08), ZD0 + 0.08), 0.16, 0.16, 650 + sg, rotondo=True, irregolare=0.06, marcio=0.3)
            elif PARAPETTO == "parapetto_di_legno":
                for sg in lati: parapetto_legno(f"parapetto{sg}", [(x, sg * (W / 2 - 0.06), ZD0) for x in np.linspace(-LT / 2 + 0.15, LT / 2 - 0.15, 6)], 660 + 20 * (sg > 0))
        elif tipo == "passerella_su_cavalletti":
            xs = [a for a, b in SPANS[1:]]; zc = ZD0 - T_TV - 0.2
            for i, x in enumerate(xs):                                                               # cavalletti: gambe aperte, cappello, croce
                for sg in lati:
                    yb = sg * (W / 2 + 0.28); yt = sg * (W / 2 - 0.02)
                    trave(f"gamba{i}_{sg}", (x, yb, quota(x, yb) - 0.4), (x, yt, zc - 0.05), U01(MT["cavalletti"]["gamba_d"]), 0.12, 700 + 4 * i + (sg > 0), rotondo=True, irregolare=0.05, marcio=0.3, bagnato=0.3)
                trave(f"cappello{i}", (x, -W / 2 - 0.2, zc), (x, W / 2 + 0.2, zc), 0.12, 0.12, 702 + 4 * i, marcio=0.2)
                zq = quota(x, 0) + 0.15
                if zc - zq > 0.4:
                    trave(f"croce{i}a", (x, -W / 2 - 0.15, zq), (x, W / 2 + 0.1, zc - 0.1), 0.05, 0.1, 703 + 4 * i, su=(1, 0, 0))
                    trave(f"croce{i}b", (x, W / 2 + 0.15, zq), (x, -W / 2 - 0.1, zc - 0.1), 0.05, 0.1, 704 + 4 * i, su=(1, 0, 0))
            for sx in (-1, 1): trave(f"soglia{sx}", (sx * (LT / 2 - 0.3), -W / 2 - 0.2, zc - 0.1), (sx * (LT / 2 - 0.3), W / 2 + 0.2, zc - 0.1), 0.2, 0.2, 690 + sx, rotondo=True, marcio=0.4)
            for sg in lati:                                                                          # due longherine di coltello
                trave(f"longherina{sg}", (-LT / 2, sg * (W / 2 - 0.1), zc + 0.1), (LT / 2, sg * (W / 2 - 0.1), zc + 0.1), 0.07, 0.2, 720 + sg, su=(0, 0, 1))
            tavolato(-LT / 2, LT / 2, -W / 2, W / 2, ZD0, 730, larga=[0.14, 0.22])
            if PARAPETTO == "parapetto_di_legno":
                sg = 1 if rm.random() < 0.5 else -1; un = rm.random() < 0.6
                for s_ in ((sg,) if un else lati): parapetto_legno(f"corrimano{s_}", [(x, s_ * (W / 2 - 0.05), ZD0) for x in np.linspace(-LT / 2 + 0.1, LT / 2 - 0.1, len(SPANS) + 1)], 760 + 20 * (s_ > 0), un_lato_corrimano=True)
        elif tipo in ("di_legno_a_campate_su_pali", "coperto"):
            zc = ZD0 - T_TV - 0.3; npal = int(rm.integers(*MT["pali"]["pali_per_stilata"])) if W > 2.6 else 3; dp = U01(MT["pali"]["palo_d"])
            for i, (a, b) in enumerate(SPANS[1:]):                                                   # stilate di pali col cappello e le croci
                x = a; ys = np.linspace(-W / 2 + 0.15, W / 2 - 0.15, npal)
                for j, y in enumerate(ys): palo(f"palo{i}_{j}", x + rm.normal(0, 0.03), y, zc - 0.1, dp, 800 + 10 * i + j)
                trave(f"cappello{i}", (x, -W / 2 - 0.3, zc), (x, W / 2 + 0.3, zc), 0.3, 0.28, 808 + 10 * i, marcio=0.2)
                zq = max(quota(x, 0), (ZW if ZW is not None else ZB)) + 0.3
                if zc - zq > 0.6:
                    trave(f"croce{i}a", (x + dp / 2 + 0.03, ys[0], zq), (x + dp / 2 + 0.03, ys[-1], zc - 0.15), 0.06, 0.18, 809 + 10 * i, su=(1, 0, 0))
                    trave(f"croce{i}b", (x - dp / 2 - 0.03, ys[-1], zq), (x - dp / 2 - 0.03, ys[0], zc - 0.15), 0.06, 0.18, 810 + 10 * i, su=(1, 0, 0))
                if "rostri_contro_la_corrente" in parti:                                            # rompighiaccio a monte: puntone inclinato e due pali
                    y0 = -W / 2 - 1.6
                    trave(f"rompighiaccio{i}", (x, y0, quota(x, y0) - 0.2), (x, -W / 2 - 0.1, zc - 0.15), 0.26, 0.26, 812 + 10 * i, rotondo=True, irregolare=0.05, marcio=0.4, bagnato=0.4)
                    for q in (0.5, 1.0): palo(f"rompi_palo{i}_{q}", x, -W / 2 - 0.1 - q, zc - 0.15 - (zc - quota(x, y0)) * q / 1.6, 0.22, 813 + 10 * i + int(q * 2))
            if tipo == "coperto" and NCAMP == 1:                                                     # spalle di pietra per la campata unica coperta
                for sx in (-1, 1):
                    A, B = ((sx * LT / 2, -W / 2 - 0.4), (sx * LT / 2, W / 2 + 0.4)) if sx < 0 else ((sx * LT / 2, W / 2 + 0.4), (sx * LT / 2, -W / 2 - 0.4))
                    faccia_piana(f"spalla{sx}", A, B, ZB - 0.3, zc + 0.14, 830 + (sx > 0))
            else:
                for sx in (-1, 1): crib(f"spalla{sx}_", sx * (LT / 2 - 0.25), zc, 840 + 10 * (sx > 0))
            nl = 4 if W < 3 else 5
            for j, y in enumerate(np.linspace(-W / 2 + 0.15, W / 2 - 0.15, nl)):                     # longherine squadrate
                for i, (a, b) in enumerate(SPANS):
                    trave(f"longherina{j}_{i}", (a - (0.3 if i == 0 else 0.15), y, zc + 0.28), (b + (0.3 if i == len(SPANS) - 1 else 0.15), y, zc + 0.28), 0.2, 0.28, 860 + 10 * j + i, marcio=0.15)
            tavolato(-LT / 2 - 0.25, LT / 2 + 0.25, -W / 2, W / 2, ZD0, 900, larga=[0.22, 0.32], spessa=T_TV)
            for sg in lati: trave(f"paraturno{sg}", (-LT / 2 - 0.2, sg * (W / 2 - 0.12), ZD0 + 0.07), (LT / 2 + 0.2, sg * (W / 2 - 0.12), ZD0 + 0.07), 0.15, 0.14, 950 + sg, marcio=0.2)
            if tipo == "coperto":
                coperto_sopra()
            elif PARAPETTO == "parapetto_di_legno":
                for sg in lati: parapetto_legno(f"parapetto{sg}", [(x, sg * (W / 2 + 0.02), ZD0) for x in np.linspace(-LT / 2 - 0.2, LT / 2 + 0.2, max(len(SPANS) * 3, 4) + 1)], 960 + 30 * (sg > 0))
        elif LASTRE:
            posti = []; rg = np.random.default_rng(SEME + 980)
            fine = [(SPANS[0][0] - 0.3, 0.0)] + [((SPANS[i][1] + SPANS[i + 1][0]) / 2, 1.0) for i in range(len(SPANS) - 1)] + [(SPANS[-1][1] + 0.3, 0.0)]
            for ip, (xp, interna) in enumerate(fine):                                                # pile a secco: corsi di blocchi grossi e grezzi (Postbridge, Tarr Steps)
                z = quota(xp, 0.0) - 0.2; corso = 0; lp = rg.uniform(0.8, 1.1)
                while z < Z_PT - 0.06:
                    hh = min(rg.uniform(0.22, 0.34), Z_PT - z); n_ = int(rg.integers(2, 4)); y = -W / 2 - 0.12
                    lati_ = rg.dirichlet(np.ones(n_) * 4) * (W + 0.24)
                    for q in range(n_):
                        wq = lati_[q]; xx = xp + rg.normal(0, 0.04)
                        blocco(f"pila{ip}_{corso}_{q}", (xx, y + wq / 2, z + hh / 2), lp * rg.uniform(0.85, 1.05), wq - 0.02, hh - 0.015, 1700 + 31 * ip + 5 * corso + q,
                               ang=rg.normal(0, 0.06), raggio=0.04, chips=6, grezza=2.5)
                        y += wq
                    z += hh; corso += 1
            for i, (a, b) in enumerate(SPANS):                                                        # lastre grezze da pila a pila (Postbridge: spigoli rotti, superficie a buche)
                L_ = (b - a) + 0.45; nsl = 1 if W < 1.05 else 2
                for q in range(nsl):
                    wq = W / nsl; yy = -W / 2 + wq * (q + 0.5); tq = T_SL * rg.uniform(0.85, 1.15)
                    blocco(f"lastra{i}_{q}", ((a + b) / 2 + rg.normal(0, 0.03), yy + rg.normal(0, 0.02), Z_PT + tq / 2 - 0.02), L_, wq * rg.uniform(0.9, 1.0), tq,
                           982 + 7 * i + q, ang=rg.normal(0, 0.04), raggio=0.035, chips=9, grezza=3.0, su=(0, rg.normal(0, 0.025), 1))
            if PARAPETTO == "parapetto_di_legno":
                parapetto_legno("corrimano", [(x, W / 2 + 0.08, ZD0) for x in np.linspace(SPANS[0][0], SPANS[-1][1], len(SPANS) + 1)], 990, un_lato_corrimano=True)
        elif GUADO:
            rg = np.random.default_rng(SEME + 995); posti = []; x = -XB - 0.4; passo_ = U01(MT["guado"]["passo_m"]); y = 0.0; j = 0
            while x < XB + 0.4:
                L_ = U01(MT["guado"]["pietra_m"]); zt = (ZW or ZB) + rg.uniform(0.07, 0.16); zq = quota(x, y)
                ca = float(np.clip((zt - zq + 0.1) / (0.9 * L_), 0.35, 0.95)); H = 0.9 * ca * L_
                posti.append(((x, y, zt - H * 0.75), L_, rg.uniform(0, 6.3), (rg.uniform(0.7, 0.95), ca), 0.0, rg.integers(4, 10)))
                x += passo_ * rg.uniform(0.9, 1.1); y = 0.15 * math.sin(j * 1.3) + rg.normal(0, 0.05); j += 1
            G.sassi_uniti("pietre_del_guado", posti, SEME + 996, PI, ETAP, 0.5 if MUSCHIO else 0.25, bagnato_sotto=ZW, suddivisioni=3)
            MIS["pietre_del_guado"] = len(posti)

    def coperto_sopra():
        """Ponte coperto (Kapellbrücke, ponti del Vallese): montanti e saettoni, tavolato basso alle pareti, capriate, tetto a scandole."""
        Hw = rm.uniform(2.3, 2.7); Hb = rm.uniform(0.9, 1.2); xs = np.arange(-LT / 2 - 0.2, LT / 2 + 0.21, rm.uniform(1.5, 2.0))
        xs = np.linspace(-LT / 2 - 0.2, LT / 2 + 0.2, len(xs)); z0 = ZD0
        for sg in (-1, 1):
            y = sg * (W / 2 + 0.05)
            for j, x in enumerate(xs): trave(f"montante{sg}_{j}", (x, y, z0 - 0.3), (x, y, z0 + Hw), 0.18, 0.18, 1000 + 40 * (sg > 0) + j, marcio=0.1)
            trave(f"dormiente{sg}", (xs[0] - 0.3, y, z0 + Hw + 0.09), (xs[-1] + 0.3, y, z0 + Hw + 0.09), 0.2, 0.18, 1080 + sg)
            for j in range(len(xs) - 1):                                                         # croci di Sant'Andrea sopra il tavolato
                a, b = xs[j], xs[j + 1]
                trave(f"saettone{sg}_{j}", (a + 0.05, y + sg * 0.02, z0 + Hb + 0.05), (b - 0.05, y + sg * 0.02, z0 + Hw - 0.05), 0.08, 0.14, 1100 + 40 * (sg > 0) + j, su=(0, sg, 0) if False else (0, 0, 1))
            # tavolato verticale basso
            du = 0.01; UU, VV = np.meshgrid(np.arange(0, xs[-1] - xs[0], du), np.arange(0, Hb + 0.3, du), indexing="ij")
            larga = rm.uniform(0.16, 0.26); col, dep = G.legno_fuori(VV, UU, LG, SEME + 1150 + sg, ETAP, lungo_v=False)
            fu = (UU % larga) / larga; dep = dep - 0.006 * smooth(0.04, 0.0, np.minimum(fu, 1 - fu)); col = col * (1 - 0.35 * smooth(0.04, 0.0, np.minimum(fu, 1 - fu)))[..., None]
            col = col * (0.85 + 0.3 * ((np.floor(UU / larga) * 0.618) % 1))[..., None]
            posa = lambda U_, V_, d, y=y, sg=sg: np.stack([xs[0] + U_, 0 * U_ + y + sg * (0.1 + d), z0 - 0.3 + V_], -1)
            lastra(f"tavolato_parete{sg}", UU, VV, dep, col, posa, 0.3)
        # capriate e tetto
        sl = math.radians(U01(MT["coperto"]["tetto_pendenza_gradi"])); ov = U01(MT["coperto"]["gronda_m"]); half = W / 2 + 0.05 + ov
        zg = z0 + Hw + 0.18 - ov * math.tan(sl); zcol = z0 + Hw + 0.18 + (W / 2 + 0.05) * math.tan(sl)
        for j, x in enumerate(xs):
            trave(f"catena{j}", (x, -W / 2 - 0.1, z0 + Hw + 0.1), (x, W / 2 + 0.1, z0 + Hw + 0.1), 0.16, 0.18, 1200 + j)
            for sg in (-1, 1): trave(f"puntone{j}_{sg}", (x, sg * half, zg), (x, 0, zcol), 0.12, 0.16, 1250 + 2 * j + (sg > 0))
            trave(f"monaco{j}", (x, 0, z0 + Hw + 0.15), (x, 0, zcol), 0.12, 0.12, 1300 + j)
        trave("colmo", (xs[0] - ov, 0, zcol + 0.05), (xs[-1] + ov, 0, zcol + 0.05), 0.14, 0.14, 1350)
        Lr = (xs[-1] - xs[0]) + 2 * ov; Sr = half / math.cos(sl)
        for sg in (-1, 1):                                                                       # falde di scandole di larice
            du = 0.012; UU, VV = np.meshgrid(np.arange(0, Lr, du), np.arange(0, Sr, du), indexing="ij"); r = np.random.default_rng(SEME + 1360 + sg)
            righe = []; z = 0.0
            while z < Sr + 0.01:
                xs_ = [-r.uniform(0, 0.12)]
                while xs_[-1] < Lr + 0.05: xs_.append(xs_[-1] + r.uniform(0.08, 0.16))
                righe.append((z, 0.12, np.array(xs_), [0] * (len(xs_) - 1), 0.0)); z += 0.12
            dep, col, info = MF.pezzi(UU, Sr - VV, SEME + 1360 + sg, {"tinte": [LG["colori"]["base"], LG["colori"].get("chiaro", LG["colori"]["base"])], "grana": 0.12}, righe, 0.003, 0.0, 0.01)
            dep = dep + 0.012 * (((Sr - VV) % 0.12) / 0.12)                                          # ogni fila sporge sulla successiva
            col = col * (0.75 + 0.15 * vrum(UU.shape, 10, SEME + 1365))[..., None] * 0.8
            Pg = np.stack([xs[0] - ov + UU, sg * (half - VV * math.cos(sl)), zg + VV * math.sin(sl)], -1)
            nrm = np.array([0, sg * math.sin(sl), math.cos(sl)]); Ng = np.broadcast_to(nrm, Pg.shape).copy()
            col, dep = patina(col, dep, UU, VV, Pg, Ng, SEME + 1366 + sg, info["giunto"], licheni=0.12)     # sul legno i licheni sono rari e piccoli
            G.griglia_in_blender(f"falda{sg}", UU, VV, Pg, Ng, dep, col, 0.3, ruvido=0.85)
        MIS.update({"coperto_alto": round(zcol - z0, 2)})


    # ================================================================ attorno: salici e canne, mulino, lavandaie
    def attorno():
        rg = np.random.default_rng(SEME + 1400)
        xw = XB + 0.2
        if sotto in ("salici_e_canne", "fiume_lento", "mulino_vicino") or (sotto == "lavandaie_o_guado" and rg.random() < 0.5):
            n = 26 if sotto == "salici_e_canne" else 8; pc = []
            for _ in range(n):
                sx = rg.choice([-1, 1]); y = rg.uniform(-LY / 2 + 0.5, LY / 2 - 0.5)
                if abs(y) < W / 2 + 1.0: continue
                x = sx * (xw + rg.uniform(-0.5, 0.4)); pc.append((x, y, max(quota(x, y), ZW or -9) - 0.05))
            stg = contesto.get("V-STG")
            colc = [[0.42, 0.5, 0.22], [0.5, 0.55, 0.28], TI["canne"]] if stg not in ("autunno", "inverno") else [TI["canne"], [0.62, 0.55, 0.38]]
            G.ciuffi("canne", pc, (1.0, 2.0), colc, SEME + 1401, fili=(18, 34), piega=0.12, largo=(0.006, 0.012), spargi=0.18)
        if sotto == "salici_e_canne":                                                               # salice sulla riva, dal generatore degli alberi
            import subprocess, tempfile
            out = tempfile.mkdtemp(prefix="salice_ponte_"); sx = rg.choice([-1, 1]); sy = rg.choice([-1, 1])
            stg = {"primavera": "primavera_foglie_nuove_o_fiori", "autunno": "autunno_foglie_colorate", "inverno": "inverno_spoglio"}.get(contesto.get("V-STG"), "estate_piena_chioma")
            env = dict(os.environ, SCHEDE=json.dumps({"specie": "salice", "età": "giovane", "portamento": "isolato", "al_piede": "erba", "stagione": stg}), CONTESTO="{}")
            r_ = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "albero.py"), str(SEME * 7 + 3), out], env=env, capture_output=True, text=True, timeout=600)
            if "ALBERO OK" in r_.stdout:
                cx, cy = sx * (XB + 1.6), sy * (W / 2 + 4.5)                                         # a valle sulla riva, non davanti al ponte
                with bpy.data.libraries.load(os.path.join(out, "albero.blend")) as (src, dst): dst.objects = [n_ for n_ in src.objects if n_ not in ("erba", "terra")]
                for o in dst.objects:
                    if o is None: continue
                    bpy.context.scene.collection.objects.link(o); o.location = (o.location[0] + cx, o.location[1] + cy, o.location[2] + quota(cx, cy))
                MIS["salice"] = json.load(open(os.path.join(out, "albero.json"), encoding="utf-8"))["ingombro_m"]
            else: R.avvisi.append("salice non riuscito: " + (r_.stderr or r_.stdout)[-200:])
        if sotto == "mulino_vicino":                                                                # il mulino vero (mulino.py), con la ruota per di sotto nel fiume
            import subprocess, tempfile
            out = tempfile.mkdtemp(prefix="mulino_ponte_"); sx = rg.choice([-1, 1]); sy = rg.choice([-1, 1])
            env = dict(os.environ, SCHEDE=json.dumps({"tipo": "ruota_per_di_sotto", "posizione_ruota": "sul_fianco"}), CONTESTO="{}")
            r_ = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "mulino.py"), str(SEME * 11 + 5), out], env=env, capture_output=True, text=True, timeout=1200)
            if "MULINO OK" in r_.stdout:
                inf = json.load(open(os.path.join(out, "mulino.json"), encoding="utf-8")); ru = inf["ruota"]; cz = ru["centro"][2] - ru["diametro"] / 2
                yg = ru["centro"][1]                                                                 # fianco della ruota: va sul filo della riva
                dz = max(min(ZW - 0.1 - cz, 0.0), -0.2)                                              # la ruota pesca nell'acqua, la casa al più 20 cm nel terreno
                ang = sx * math.pi / 2; ca_, sa_ = math.cos(ang), math.sin(ang)
                Lc = inf["agganci"]["corpo"]["lungo"]; yc = sy * (W / 2 + 1.5 + Lc / 2 + 0.6)            # la casa del mulino tutta a valle del ponte
                ox = sx * (XB - 0.35 + yg)                                                           # locale +y (lato della gora) verso il fiume
                with bpy.data.libraries.load(os.path.join(out, "mulino.blend")) as (src, dst):
                    dst.objects = [n_ for n_ in src.objects if not n_.split("_")[0] in ("acqua", "albero0", "albero1", "albero2", "terreno", "sponda-1", "sponda1") and not n_.startswith("acqua")]
                for o in dst.objects:
                    if o is None: continue
                    bpy.context.scene.collection.objects.link(o)
                    M = mathutils.Matrix.Translation((ox, yc, dz)) @ mathutils.Matrix.Rotation(ang, 4, "Z")
                    o.matrix_world = M @ o.matrix_world
                MIS["mulino"] = {"ingombro_m": inf.get("ingombro_m"), "ruota_diametro": ru["diametro"], "affondato_m": round(-dz, 2)}
            else: R.avvisi.append("mulino non riuscito: " + (r_.stderr or r_.stdout)[-200:])
        if sotto == "lavandaie_o_guado":                                                            # pietre inclinate per lavare e panni stesi
            sx = rg.choice([-1, 1]); y0 = -(W / 2 + rg.uniform(1.5, 2.5)) * rg.choice([-1, 1])
            for j in range(int(rg.integers(3, 6))):
                yy = y0 + j * 0.7 * np.sign(y0); xx = sx * (XB + 0.1)
                blocco(f"lavatoio{j}", (xx, yy, (ZW or ZB) + 0.06), 0.6, 0.45, 0.1, 1500 + j, 0.0, 0.02, chips=2, liscia=True, su=(-sx * 0.35, 0, 0.94))
            for j in range(int(rg.integers(2, 4))):                                                  # panni sui sassi della riva
                cxp, cyp = sx * (XE + rg.uniform(0.2, 1.2)), y0 + rg.uniform(-1, 1); du = 0.01
                Up, Vp = np.meshgrid(np.arange(0, rg.uniform(0.5, 0.9), du), np.arange(0, rg.uniform(0.4, 0.7), du), indexing="ij")
                tinta = lin(np.array([[0.85, 0.82, 0.74], [0.55, 0.6, 0.75], [0.7, 0.45, 0.35]][int(rg.integers(3))]))
                colp = tinta * (0.85 + 0.15 * vrum(Up.shape, 4, SEME + 1510 + j))[..., None]
                zq = quota(cxp, cyp) + 0.03; posa = lambda U_, V_, d, cxp=cxp, cyp=cyp, zq=zq: np.stack([cxp + U_, cyp + V_, zq + 0.02 * vrum(U_.shape, 8, j) + d], -1)
                lastra(f"panno{j}", Up, Vp, 0 * Up, colp, posa, 0.6, ruvido=0.95)


    # ================================================================ ornamenti: torre o porta, edicola, croce o santo
    def griglia_verticale(nome, A, B, z0, z1, k, buco=None, scuri=(), tipo_m=None, du=0.02):
        """Muro piano da A a B (in pianta) fra z0 e z1; buco(u, z) toglie il passaggio, scuri = feritoie [(u0, u1, z0, z1)]."""
        A = np.asarray(A, float); B = np.asarray(B, float); L = float(np.linalg.norm(B - A)); d = (B - A) / L; n = np.array([d[1], -d[0]])
        UU, ZZ = np.meshgrid(np.arange(0, L + du / 2, du), np.arange(z0, z1 + du / 2, du), indexing="ij")
        dep, col, gm = muratura(UU, ZZ, SEME + k, tipo_m)
        for (u0, u1, a0, a1) in scuri:
            m = (UU > u0) & (UU < u1) & (ZZ > a0) & (ZZ < a1); dep[m] = -0.18; col[m] = col[m] * 0.08
            bordo = ((np.abs(UU - u0) < 0.03) | (np.abs(UU - u1) < 0.03)) & (ZZ > a0) & (ZZ < a1); col[bordo] *= 1.15
        Pg = np.stack([A[0] + UU * d[0], A[1] + UU * d[1], ZZ], -1); Ng = np.zeros(UU.shape + (3,)); Ng[..., 0] = n[0]; Ng[..., 1] = n[1]
        col, dep = patina(col, dep, UU, ZZ, Pg, Ng, SEME + k, gm)
        m = None if buco is None else ~buco(UU, ZZ)
        return G.griglia_in_blender(nome, UU, ZZ, Pg, Ng, dep, col, 0.3, maschera=m, ruvido=0.9)

    def falda(nome, P0, P1, P2, k, coppi=True):
        """Falda triangolare (P0-P1 gronda, P2 colmo) di coppi o di lastre di pietra, a file parallele alla gronda."""
        P0, P1, P2 = (np.asarray(p, float) for p in (P0, P1, P2)); e = P1 - P0; L = float(np.linalg.norm(e)); eu = e / L
        h = P2 - P0 - eu * np.dot(P2 - P0, eu); H = float(np.linalg.norm(h)); ev = h / H; nn = np.cross(eu, ev)
        if nn[2] < 0: nn = -nn
        du = 0.015; UU, VV = np.meshgrid(np.arange(0, L + du / 2, du), np.arange(0, H + du / 2, du), indexing="ij")
        u2 = float(np.dot(P2 - P0, eu)); m = (UU >= VV / H * u2 - du) & (UU <= L - VV / H * (L - u2) + du)
        r = np.random.default_rng(SEME + k)
        if coppi:
            righe = []; z = 0.0
            while z < H + 0.01:
                xs = [-r.uniform(0, 0.15)]
                while xs[-1] < L + 0.05: xs.append(xs[-1] + 0.15 * r.uniform(0.95, 1.05))
                righe.append((z, 0.3, np.array(xs), [0] * (len(xs) - 1), 0.0)); z += 0.3
            dep, col, info = MF.pezzi(UU, VV, SEME + k, MAT, righe, 0.006, 0.0, 0.03)
            ond = np.cos((UU % 0.15) / 0.15 * 2 * math.pi); dep = dep + 0.025 * (0.5 + 0.5 * ond)            # coppi: canali e coperte
            col = col * (0.85 + 0.15 * (0.5 + 0.5 * ond))[..., None]
        else:
            dep, col, info = MF.pezzi(UU, VV, SEME + k, PI, righe_pietrame(r, L, H, (0.18, 0.3), (1.2, 2.0)), 0.006, 0.01, 0.02, ruvido=0.002)
        Pg = P0 + UU[..., None] * eu + VV[..., None] * ev; Ng = np.broadcast_to(nn, Pg.shape).copy()
        col, dep = patina(col, dep, UU, VV, Pg, Ng, SEME + k + 1, info["giunto"])
        return G.griglia_in_blender(nome, UU, VV, Pg, Ng, dep, col, 0.3, maschera=m, ruvido=0.85)

    def statua_santo(nome, base, Hs, ang, k):
        """Santo di pietra dall'archetipo 0 (come la statua della fontana), con l'aureola di ferro."""
        import bmesh
        # archetipo 0: prima la copia accanto alla libreria (dati/, per il PC), poi la base 0 del progetto
        A0 = next((q for q in (os.environ.get("ARCHETIPI0", ""), os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "dati", "archetipi0-adulti-liv2.npz"),
                   "/mnt/project-files/base-0/pacchetto/archetipi0-adulti-liv2.npz") if q and os.path.exists(q)), None)
        if A0 is None:
            R.avvisi.append("statua non fatta: manca archetipi0-adulti-liv2.npz (libreria-regole/dati/ o variabile ARCHETIPI0)"); return False
        ad = np.load(A0); chiave = "normale_uomo" if rm.random() < 0.7 or "normale_donna" not in ad.files else "normale_donna"
        Vv = ad[chiave].astype(float); Ff = ad["f"]; Vv = Vv - [Vv[:, 0].mean(), Vv[:, 1].min(), Vv[:, 2].mean()]; Vv *= Hs / Vv[:, 1].max()
        ca, sa = math.cos(ang), math.sin(ang)
        me = bpy.data.meshes.new(nome); bm = bmesh.new()
        vs = [bm.verts.new((base[0] + ca * p[0] + sa * p[2], base[1] + sa * p[0] - ca * p[2], base[2] + p[1])) for p in Vv]
        for q in Ff: bm.faces.new([vs[kk] for kk in q])
        bm.to_mesh(me); bm.free(); me.shade_smooth(); o = bpy.data.objects.new(nome, me); bpy.context.scene.collection.objects.link(o)
        sub = o.modifiers.new("liscia", "SUBSURF"); sub.levels = 1
        tinta = np.array(PI["tinte"][0]) * 1.05; m = bpy.data.materials.new(nome); m.use_nodes = True; nt = m.node_tree; p = nt.nodes["Principled BSDF"]
        n_ = nt.nodes.new("ShaderNodeTexNoise"); n_.inputs["Scale"].default_value = 14; cr = nt.nodes.new("ShaderNodeValToRGB")
        cr.color_ramp.elements[0].color = (*lin(tinta * 0.55), 1); cr.color_ramp.elements[1].color = (*lin(tinta * 1.0), 1)
        nt.links.new(n_.outputs["Fac"], cr.inputs["Fac"]); nt.links.new(cr.outputs["Color"], p.inputs["Base Color"]); p.inputs["Roughness"].default_value = 0.85
        me.materials.append(m)
        cz = base[2] + Hs * 1.02; th = np.linspace(0, 2 * math.pi, 40)
        G.tubo(nome + "_aureola", [(base[0] + 0.13 * math.cos(t) * sa * 0 + 0.13 * math.cos(t), base[1] + 0.13 * math.sin(t), cz) for t in th], 0.006, FE["colori"]["base"], materiale=FERRO_M, lati=6)
        R.registro["scelte"]["santo"] = chiave.replace("normale_", "archetipo 0 ")
        return True

    def croce(nome, base, alta, ang, k, legno=False):
        d = np.array([math.cos(ang), math.sin(ang), 0.0])
        if legno:
            trave(nome + "_palo", base, np.asarray(base) + (0, 0, alta), 0.1, 0.1, k)
            trave(nome + "_braccio", np.asarray(base) + (0, 0, alta * 0.72) - d * alta * 0.22, np.asarray(base) + (0, 0, alta * 0.72) + d * alta * 0.22, 0.08, 0.08, k + 1)
            for s_ in (-1, 1):                                                                               # tettuccio di tavole del crocifisso di campagna
                n_ = np.array([-d[1], d[0], 0])
                trave(nome + f"_tetto{s_}", np.asarray(base) + (0, 0, alta + 0.1) - d * 0.3 + n_ * s_ * 0.0, np.asarray(base) + (0, 0, alta + 0.1) + d * 0.3, 0.26, 0.02, k + 3 + s_,
                      su=(n_[0] * s_ * 0.6, n_[1] * s_ * 0.6, 0.8))
        else:
            G.spazza(nome + "_fusto", G.profilo_arrotondato(0.16, 0.16, 0.012), G.percorso_retta(np.asarray(base, float), np.asarray(base, float) + (0, 0, alta), (d[0], d[1], 0)), k, colore_pietra(k, True, 3), passo=0.008)
            c = np.asarray(base, float) + (0, 0, alta * 0.72)
            blocco(nome + "_braccio", c, alta * 0.48, 0.16, 0.16, k + 1, ang, 0.012, chips=2, liscia=True)

    def ornamenti():
        if "torre_o_porta" in parti:
            st = 1 if rm.random() < 0.5 else -1; Dt = rm.uniform(2.6, 3.4); xt = st * (XE - Dt / 2 - 0.2); Wt = W + rm.uniform(1.0, 1.6)
            Ht = rm.uniform(5.5, 7.5); wp = min(W - 0.3, 3.2); hpr = rm.uniform(2.4, 3.0)
            z0 = float(min(zd(xt - Dt / 2), zd(xt + Dt / 2))) - 0.3; zt = z0 + Ht; x0, x1 = xt - Dt / 2, xt + Dt / 2
            buco = lambda u, z, Wt=Wt: (np.abs(u - Wt / 2) < wp / 2) & (z < z0 + 0.3 + hpr + np.sqrt(np.clip((wp / 2) ** 2 - (u - Wt / 2) ** 2, 0, None)))
            fer = [(Wt / 2 - 0.06, Wt / 2 + 0.06, z0 + hpr + wp / 2 + 0.9, z0 + hpr + wp / 2 + 1.7)]
            griglia_verticale("torre_testa_a", (x0, Wt / 2), (x0, -Wt / 2), z0, zt, 700, buco=buco, scuri=fer, tipo_m="conci" if LUSSO > 0.5 and materia != "mattoni" else None)
            griglia_verticale("torre_testa_b", (x1, -Wt / 2), (x1, Wt / 2), z0, zt, 701, buco=buco, scuri=fer, tipo_m="conci" if LUSSO > 0.5 and materia != "mattoni" else None)
            for sg in (-1, 1):
                A, B = ((x1, sg * Wt / 2), (x0, sg * Wt / 2)) if sg > 0 else ((x0, sg * Wt / 2), (x1, sg * Wt / 2))
                griglia_verticale(f"torre_fianco{sg}", A, B, z0 - 1.5, zt, 702 + (sg > 0), scuri=[(Dt / 2 - 0.05, Dt / 2 + 0.05, zt - 2.2, zt - 1.4)], tipo_m="conci" if LUSSO > 0.5 and materia != "mattoni" else None)
                A, B = ((x0, sg * wp / 2), (x1, sg * wp / 2)) if sg > 0 else ((x1, sg * wp / 2), (x0, sg * wp / 2))
                griglia_verticale(f"androne{sg}", A, B, z0, z0 + 0.3 + hpr + 0.02, 704 + (sg > 0))
            # volta dell'androne
            th = np.linspace(0, math.pi, 60); xx = np.arange(x0, x1 + 0.01, 0.02); TT_, XX = np.meshgrid(th, xx, indexing="ij")
            Pg = np.stack([XX, wp / 2 * np.cos(TT_), z0 + 0.3 + hpr + wp / 2 * np.sin(TT_)], -1); Ng = np.stack([0 * XX, -np.cos(TT_), -np.sin(TT_)], -1)
            dep, col, gm = muratura(TT_ * wp / 2, XX, SEME + 706); col = col * 0.75
            G.griglia_in_blender("androne_volta", TT_, XX, Pg, Ng, dep, col, 0.3)
            ov = 0.35; hr = rm.uniform(2.0, 3.0); ap = (xt, 0, zt + hr); c_ = [(x0 - ov, -Wt / 2 - ov, zt - 0.15), (x1 + ov, -Wt / 2 - ov, zt - 0.15), (x1 + ov, Wt / 2 + ov, zt - 0.15), (x0 - ov, Wt / 2 + ov, zt - 0.15)]
            for j in range(4): falda(f"torre_falda{j}", c_[j], c_[(j + 1) % 4], ap, 710 + j, coppi=LUSSO > 0.35)
            du = 0.03; X, Y = np.meshgrid(np.arange(x0, x1 + du / 2, du), np.arange(-Wt / 2, Wt / 2 + du / 2, du), indexing="ij")
            piano_griglia("torre_cima", X, Y, 0 * X + zt - 0.05, 0 * X, np.broadcast_to(lin([0.2, 0.18, 0.15]), X.shape + (3,)).copy())
            MIS["torre_alta"] = round(Ht + hr, 1)
        if "edicola_o_cappella" in parti:
            if PIAZZOLE: (i, sg, xa, xb, xm, e) = PIAZZOLE[0]; cx, cy = xm, sg * (W / 2 + e * 0.45)
            else: sg = -1 if rm.random() < 0.5 else 1; cx, cy = rm.uniform(-0.3, 0.3) * (XE - 1), sg * (W / 2 + 0.05)
            z0 = float(zd(cx)) - 0.05; Hp = rm.uniform(1.8, 2.3); a = 0.36; b = 0.3
            for j, (A, B) in enumerate((((cx - a, cy - sg * b), (cx + a, cy - sg * b)), ((cx + a, cy - sg * b), (cx + a, cy + sg * b)), ((cx + a, cy + sg * b), (cx - a, cy + sg * b)), ((cx - a, cy + sg * b), (cx - a, cy - sg * b)))):
                if sg > 0: A, B = B, A
                scuri = [(a - 0.22, a + 0.22, z0 + 1.0, z0 + 1.65)] if j == 0 else []
                griglia_verticale(f"edicola{j}", A, B, z0 - 0.4, z0 + Hp, 720 + j, scuri=scuri, tipo_m="conci")
            if decoro == "dipinto":                                                                           # l'immagine dipinta in fondo alla nicchia
                du = 0.005; Uq, Vq = np.meshgrid(np.arange(-0.2, 0.2, du), np.arange(0, 0.6, du), indexing="ij")
                colq = np.broadcast_to(lin([0.55, 0.45, 0.3]), Uq.shape + (3,)).copy()
                manto = (Uq / (0.09 + 0.12 * (0.45 - Vq).clip(0))) ** 2 + ((Vq - 0.22) / 0.24) ** 2 < 1; colq[manto] = lin([0.2, 0.25, 0.55])
                volto = (Uq / 0.04) ** 2 + ((Vq - 0.5) / 0.05) ** 2 < 1; colq[volto] = lin([0.8, 0.62, 0.48])
                aur = np.abs(np.hypot(Uq, Vq - 0.5) - 0.075) < 0.012; colq[aur] = lin([0.85, 0.7, 0.25])
                colq = colq * (0.75 + 0.25 * vrum(Uq.shape, 6, SEME + 730))[..., None]
                yq = cy - sg * (b - 0.17); posa = lambda U_, V_, d: np.stack([cx + U_, 0 * U_ + yq, z0 + 1.03 + V_], -1)
                lastra("dipinto", Uq, Vq, 0 * Uq, colq, posa, 0.6)
            for s_ in (-1, 1):
                falda(f"edicola_falda{s_}", (cx - a - 0.12, cy + s_ * (b + 0.12), z0 + Hp), (cx + a + 0.12, cy + s_ * (b + 0.12), z0 + Hp), (cx, cy, z0 + Hp + 0.45), 740 + s_, coppi=False)
            croce("edicola_croce", (cx, cy, z0 + Hp + 0.4), 0.45, 0.0, 745)
        if "croce_o_statua_del_santo" in addosso:
            if LEGNO_T:
                cx = 0.0; sg = 1; croce("croce_legno", (cx, sg * (W / 2 + 0.12), float(zd(cx)) - 0.2), 2.2, 0.0, 760, legno=True)
            else:
                sg = 1 if "edicola_o_cappella" not in parti else -R.registro["scelte"].get("_sg_edicola", 1)
                cx = 0.0 if "edicola_o_cappella" not in parti else (XE - 1.0) * 0.5
                if PIAZZOLE and "edicola_o_cappella" not in parti: (i, sg, xa, xb, xm, e) = PIAZZOLE[0]; cx = xm; cy = sg * (W / 2 + e * 0.4)
                else: cy = sg * (W / 2 - (TP if TP else 0.3) / 2)
                ztop = float(zd(cx)) + (HP if PARAPETTO == "parapetto_di_pietra" else 0.0)
                blocco("santo_dado", (cx, cy, ztop + 0.3), 0.55, 0.55, 0.6, 770, 0.0, 0.015, chips=3)
                blocco("santo_cimasa", (cx, cy, ztop + 0.65), 0.65, 0.65, 0.1, 771, 0.0, 0.02, liscia=True)
                if LUSSO >= 0.35 and statua_santo("santo", (cx, cy, ztop + 0.7), rm.uniform(1.5, 1.75), (-math.pi / 2 if sg > 0 else math.pi / 2), 772): pass
                else: croce("croce_pietra", (cx, cy, ztop + 0.7), 1.3, 0.0, 775)

    if LEGNO_T or LASTRE or GUADO:
        legno_e_lastre()
    attorno()
    ornamenti()

    # ================================================================ FINE_TIPI (sotto: registro)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "ponte.blend"))
    NC = REG["variabili"].get("non_costruibili", {}); GR = REG["variabili"]["gruppi"]
    def voce(nome, valore):
        si_applica = valore is not None
        return {"variabile": GR[nome], "valore": valore if si_applica else None, "stato": "costruito" if si_applica else "non si applica", "valori_non_costruibili": NC.get(nome, [])}
    R.registro["variabili"] = {k: voce(k, v) for k, v in (("tipo", tipo), ("arco", arco), ("profilo", profilo), ("campate", campate), ("parti", parti or ["niente"]),
                               ("addosso", addosso or ["niente"]), ("sotto", sotto), ("materia", materia), ("decoro", decoro))}
    from mathutils import Vector
    lo_ = np.array([1e9] * 3); hi_ = -lo_
    for o in bpy.context.scene.objects:
        if o.type != "MESH" or o.name.startswith(("terreno", "acqua", "erba_sponde", "sassi_alveo")): continue
        bb = np.array([o.matrix_world @ Vector(c) for c in o.bound_box]); lo_ = np.minimum(lo_, bb.min(0)); hi_ = np.maximum(hi_, bb.max(0))
    ing = [float(hi_[0] - lo_[0]), float(hi_[1] - lo_[1]), float(hi_[2] - lo_[2])]
    t_ = lambda x: str(x).replace("_", " ")
    misu = f"{2 * max(XE, LT / 2):.1f} m × {W:.1f} m" + (f" · luce {max(b - a for a, b in SPANS):.1f} m" if SPANS else "")
    righe = [f"{t_(tipo)} · {misu}",
             " · ".join(x for x in (t_(arco) if arco else "", t_(profilo) if profilo and profilo != "piano" else "", f"{t_(campate)} campat{'a' if campate == 'una' else 'e'}" if campate else "",
                                    t_(materia), PI.get("titolo", "") if not LEGNO_T else LG.get("titolo", "")) if x),
             ", ".join(t_(x) for x in parti) + ((" · " + t_(decoro)) if decoro != "nessuno" else ""),
             ", ".join(t_(x) for x in addosso + [sotto])]
    json.dump({"seme": SEME, "tipo": tipo, "regole": R.registro, "avvisi": list(R.avvisi), "righe_pezzo": [x for x in righe if x.strip(" ·")],
               "ingombro_m": [round(x, 3) for x in ing]}, open(os.path.join(OUT, "ponte.json"), "w"), indent=1, ensure_ascii=False)
    print("PONTE OK", tipo, arco, profilo, campate, parti, addosso, sotto, materia, decoro, [round(x, 1) for x in ing])
