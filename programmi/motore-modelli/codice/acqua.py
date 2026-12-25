# Acque del villaggio a regole (25/12), pezzo della libreria di regole. Thread «Creare pozzi, ponti e acqua del villaggio».
# Variabili dalla scheda ricerca-reale/schede-variabili/acqua.json (tipo, corso, sponda, opere, in acqua, lungo la riva,
# fondo, misure); numeri con la fonte in regole/acqua.json.
# Casi reali (riferimenti-reali/acqua/, scansioni CC BY rese in foto): lavatoio di Tréanton (vasca di pietra col bordo di
# lastre inclinate e la lenticchia a chiazze radunata ai bordi), briglia di pietra, ruscello a ghiaia (barre chiare nei
# tratti bassi), ruscello a meandri nel prato (alveo stretto e incassato, sponda esterna ripida), stagno con le sponde
# erbose (l'erba pende sull'acqua, sotto una fascia di fango), ruscello fra sponde di pietra con la cascatella, muro di
# sponda di mattoni, sponda con tronco e foglie, radici sulla riva, paratoia della gora (tavola in due scanalature,
# cremagliera di ferro col verricello).
# Catena: scelte con le coerenze della scheda -> forma dell'acqua (distanza dalla riva su una griglia) -> livello (scende
# lungo il corso, a gradini se a salti) -> terreno (fondo, sponde col loro profilo, riva, sentiero) -> opere di sponda
# (muro, argine a secco, palizzata col graticcio) -> superficie dell'acqua (colore e trasparenza dalla profondità,
# schiuma, lenticchia o ghiaccio) -> in acqua (ninfee, foglie, anatre o oche, nebbia) -> opere (guado o passerella,
# paratoia, pietre per lavare, nasse, pontile con la barca, ruota del mulino) -> riva (salici, canneto, prato, massi,
# mulino) -> registro delle variabili.
# Uso: python3 acqua.py SEME CARTELLA   (SCHEDE='{"tipo":"stagno_o_peschiera","in_acqua":["limpida","ninfee"]}')
#  -> CARTELLA/acqua.blend + acqua.json
import math, os, sys, json, glob
import numpy as np
from scipy.ndimage import gaussian_filter, distance_transform_edt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from muro import lin, smooth, vrum, faccia
import muro_facce as MF
from porta import _variabile, lastra
import geo_acque as G

if __name__ == "__main__":
    import bpy, mathutils
    from schede import RegoleSchede, fattore_sposta
    from regole import RICERCA, CARTELLA_REGOLE
    SEME, OUT = int(sys.argv[-2]), sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    QUI = os.path.dirname(os.path.abspath(__file__))
    _sc = json.loads(os.environ.get("SCHEDE", "{}") or "{}")
    R = RegoleSchede("acqua", SEME, lusso=_sc.get("lusso"))
    SC = R._scelte; REG = json.load(open(os.path.join(CARTELLA_REGOLE, "acqua.json"), encoding="utf-8"))
    MT = REG["misure_per_tipo"]; TI = REG["tinte"]; SP = REG["sponde"]; OP = REG["opere"]; IA = REG["in_acqua"]
    sv = json.load(open(os.path.join(RICERCA, "schede-variabili", "acqua.json"), encoding="utf-8"))
    CM = sv.get("caso_medio", "")
    contesto = {"V-LUS": R.scale.get("V-LUS"), "V-REG": SC.get("regione", "centro_europea"), "V-EPO": "basso_medioevo", "V-INS": SC.get("insediamento", "villaggio"),
                "V-CLI": SC.get("clima", "temperato"), "V-STG": SC.get("stagione", "estate"), "V-ABB": SC.get("abbandono", "abitato"),
                "V-MES": SC.get("mestiere"), "V-MET": SC.get("meteo"), "V-STA": SC.get("stato_scala")}
    ETA = R.cursori.get("eta", 1.0)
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
        if nome in SC: R.avvisi.append(f"{nome} «{SC[nome]}» non va con quest'acqua: scelto un altro valore")
        fq = freq(sez, vid); ids = [k for k in fq if (ammessi is None or k in ammessi) and k not in escludi] or list(ammessi or fq)
        p = np.array([max(fq.get(k, 0.0), 1e-6) for k in ids]); return ids[int(R.caso(nome).choice(len(ids), p=p / p.sum()))]
    def insieme(nome, sez, vid, ammessi=None, vuoto=("nessuna", "niente")):
        if nome in SC:
            v = SC[nome]; v = v if isinstance(v, list) else [x for x in str(v).split(",") if x]
            tolti = [x for x in v if not (ammessi is None or x in ammessi or x in vuoto)]
            if tolti: R.avvisi.append(f"{nome}: {', '.join(tolti)} non vanno con quest'acqua")
            v = [x for x in v if ammessi is None or x in ammessi or x in vuoto]
        else:
            r = R.caso(nome); v = [k for k, f in freq(sez, vid).items() if (ammessi is None or k in ammessi) and k not in vuoto and r.random() < f]
        return [x for x in v if x not in vuoto]

    # ---------------------------------------------------------------- scelte, con le coerenze della scheda
    tipo = estrai("tipo", "forma_base", "tipo")
    CANALE = tipo in ("ruscello", "fiume", "fosso_di_scolo", "gora_del_mulino", "fossato")
    corso_ok = {"fosso_di_scolo": ["dritto_scavato"], "gora_del_mulino": ["dritto_scavato"], "stagno_o_peschiera": ["fermo"], "palude": ["fermo"],
                "fossato": ["fermo"], "lavatoio_o_abbeveratoio": ["fermo"], "ruscello": ["a_meandri", "a_salti_e_sassi"], "fiume": ["a_meandri"]}[tipo]   # corso_e_tipo
    corso = estrai("corso", "forma_base", "corso", ammessi=corso_ok)
    FERMO = corso == "fermo"; SALTI = corso == "a_salti_e_sassi"
    sp_ok = {"lavatoio_o_abbeveratoio": ["muro_di_pietra"], "palude": ["canne_e_giunchi", "erba_e_terra"],
             "fossato": ["erba_e_terra", "muro_di_pietra", "palizzata_di_pali"], "fosso_di_scolo": ["erba_e_terra", "canne_e_giunchi", "palizzata_di_pali"],
             "gora_del_mulino": ["erba_e_terra", "argine_di_pietre_a_secco", "palizzata_di_pali", "muro_di_pietra"],
             "stagno_o_peschiera": ["erba_e_terra", "canne_e_giunchi", "argine_di_pietre_a_secco", "palizzata_di_pali", "muro_di_pietra"]}.get(tipo)
    if tipo == "ruscello": sp_ok = ["sassi", "erba_e_terra", "argine_di_pietre_a_secco"] if SALTI else ["erba_e_terra", "canne_e_giunchi", "sassi", "palizzata_di_pali", "argine_di_pietre_a_secco"]
    sponda = estrai("sponda", "forma_base", "sponda", ammessi=sp_ok)
    MURO = sponda == "muro_di_pietra"; ARGINE = sponda == "argine_di_pietre_a_secco"; PALI = sponda == "palizzata_di_pali"; OPERA_SP = MURO or ARGINE or PALI
    PESCHIERA = tipo == "stagno_o_peschiera" and OPERA_SP                                   # peschiera dei monasteri e dei signori: vasca regolare
    op_ok = {"fosso_di_scolo": ["passerella_o_pietre_di_guado", "chiusa_o_paratoia"],
             "ruscello": ["passerella_o_pietre_di_guado", "pietre_per_lavare", "nassa_o_rete_da_pesca", "chiusa_o_paratoia"] + ([] if SALTI else ["ruota_del_mulino"]),
             "fiume": ["passerella_o_pietre_di_guado", "pietre_per_lavare", "nassa_o_rete_da_pesca", "pontile_o_approdo", "ruota_del_mulino"],
             "stagno_o_peschiera": ["pontile_o_approdo", "nassa_o_rete_da_pesca", "chiusa_o_paratoia", "pietre_per_lavare"],
             "gora_del_mulino": ["chiusa_o_paratoia", "ruota_del_mulino", "pietre_per_lavare", "passerella_o_pietre_di_guado"],
             "lavatoio_o_abbeveratoio": ["pietre_per_lavare"], "palude": ["passerella_o_pietre_di_guado", "nassa_o_rete_da_pesca"],
             "fossato": ["pontile_o_approdo", "nassa_o_rete_da_pesca"]}[tipo]
    opere = insieme("opere", "struttura", "opere", ammessi=op_ok)
    if tipo == "lavatoio_o_abbeveratoio" and "pietre_per_lavare" not in opere: opere.append("pietre_per_lavare")   # il lavatoio è fatto di pietre per lavare
    if tipo == "gora_del_mulino" and not ({"ruota_del_mulino", "chiusa_o_paratoia"} & set(opere)):
        opere.append(["ruota_del_mulino", "chiusa_o_paratoia"][int(R.caso("gora").integers(2))])         # la gora porta l'acqua alla ruota
    if "ponte" in SC.get("opere", []): R.avvisi.append("opera «ponte»: il ponte è il pezzo ponte.py, si posa sopra l'acqua nella scena")
    BASE = ("limpida", "torbida", "ghiaccio")
    ia_ok = ["limpida", "torbida", "ghiaccio", "foglie_galleggianti", "anatre_o_oche", "nebbia_sull_acqua"]
    if FERMO or tipo in ("fiume", "fosso_di_scolo"): ia_ok += ["lenticchia_d_acqua"]                 # i fossi di scolo lenti d'estate se ne coprono
    if FERMO and tipo not in ("lavatoio_o_abbeveratoio",): ia_ok += ["ninfee"]
    if tipo in ("fosso_di_scolo", "lavatoio_o_abbeveratoio"): ia_ok = [x for x in ia_ok if x != "anatre_o_oche"]
    in_acqua = insieme("in_acqua", "sopra_addosso", "in_acqua", ammessi=ia_ok)
    basi = [x for x in in_acqua if x in BASE]
    if len(basi) != 1:                                                                     # stato dell'acqua: uno solo
        b = basi[0] if basi else estrai("stato_acqua", "sopra_addosso", "in_acqua", ammessi=["limpida", "torbida", "ghiaccio"] if not SALTI else ["limpida", "ghiaccio"])
        in_acqua = [x for x in in_acqua if x not in BASE] + [b]
    GHIACCIO = "ghiaccio" in in_acqua
    if GHIACCIO: in_acqua = [x for x in in_acqua if x not in ("ninfee", "lenticchia_d_acqua", "foglie_galleggianti", "anatre_o_oche")]   # stagione_e_meteo
    if GHIACCIO: contesto["V-STG"] = "inverno"
    elif "ninfee" in in_acqua: contesto["V-STG"] = "estate"
    elif "foglie_galleggianti" in in_acqua: contesto["V-STG"] = "autunno"
    STG = contesto.get("V-STG") or "estate"
    riva_ok = ["salici_e_ontani", "canneto", "prato", "sentiero", "massi"]
    if tipo in ("ruscello", "fiume", "gora_del_mulino") and not SALTI: riva_ok += ["case_o_mulino"]
    if tipo == "lavatoio_o_abbeveratoio": riva_ok = ["prato", "sentiero", "massi", "salici_e_ontani"]
    riva = insieme("riva", "attorno", "lungo_la_riva", ammessi=riva_ok)
    if "ruota_del_mulino" in opere and "case_o_mulino" not in riva: riva.append("case_o_mulino")        # la ruota sta sul fianco del mulino
    if "case_o_mulino" in riva and "ruota_del_mulino" not in opere and "ruota_del_mulino" in op_ok: opere.append("ruota_del_mulino")
    fondo_ok = {"lavatoio_o_abbeveratoio": ["roccia"], "palude": ["fango"], "fosso_di_scolo": ["fango", "sabbia"], "fossato": ["fango"],
                "gora_del_mulino": ["fango", "sassi_e_ghiaia"], "stagno_o_peschiera": ["fango", "sabbia"], "fiume": ["sassi_e_ghiaia", "fango", "sabbia"]}.get(tipo)
    if tipo == "ruscello": fondo_ok = ["sassi_e_ghiaia", "roccia"] if SALTI else ["sassi_e_ghiaia", "sabbia", "fango"]
    fondo = estrai("fondo", "materiali_finitura_decoro", "fondo", ammessi=fondo_ok)
    R.registro["scelte"].update({"tipo": tipo, "corso": corso, "sponda": sponda, "opere": opere, "in_acqua": in_acqua, "riva": riva, "fondo": fondo, "stagione": STG})

    # ---------------------------------------------------------------- materiali e misure
    cand = sorted(glob.glob(os.path.join(CARTELLA_REGOLE, "materiali", "pietra-*.json")))
    cand = [c for c in cand if "ardesia" not in c] or cand
    PI = json.load(open(cand[int(R.caso("pietra").integers(len(cand)))], encoding="utf-8"))
    LG = mat_(["legno-quercia", "legno-castagno"][int(R.caso("legno").integers(2))])
    FE = mat_("metallo-ferro_battuto"); FERRO_M = G.ferro_materiale("ferro", FE, 0.6)
    rm = R.caso("misure_acqua"); U01 = lambda a: float(rm.uniform(*a))
    M = MT[tipo]
    LARGO = U01(M["largo_m"]); PROF = U01(M["profondo_m"]); SOTTO = U01(M["sotto_riva_m"])
    LUNGO = U01(M["lungo_m"]) if "lungo_m" in M else None
    LX, LY = M["tessera_m"]
    if CANALE and tipo != "fiume": LX = max(LX, LARGO + 9.0)
    if "case_o_mulino" in riva: LX = max(LX, LARGO + 2 * 9.0); LY = max(LY, 16.0)
    DU = max(0.025, max(LX, LY) / 760.0)
    PEND = math.radians(U01(SP["pendenza_gradi"][sponda]))
    RUN = 0.04 if (MURO or PALI) else SOTTO / math.tan(PEND)                                # proiezione della sponda
    ZW0 = -SOTTO; MUSCHIO = rm.random() < 0.5
    PEN_Y = 0.0 if FERMO else {"fiume": 0.004, "fosso_di_scolo": 0.008, "gora_del_mulino": 0.003}.get(tipo, 0.018 if not SALTI else 0.0)
    rx = np.random.default_rng(SEME + 5)
    LENT = {}; SGOMBRA = []
    MIS = {"larghezza_m": round(LARGO, 2), "profondità_m": round(PROF, 2), "sponda_pendenza_gradi": round(math.degrees(PEND), 1), "livello_sotto_la_riva_m": round(SOTTO, 2)}

    # ---------------------------------------------------------------- forma dell'acqua: distanza con segno dalla riva (negativa dentro)
    A_M = rx.uniform(0.4, 0.7) * LARGO if corso == "a_meandri" else 0.0                     # meandro: ampiezza e lunghezza d'onda
    LAM = rx.uniform(6, 9) * LARGO if tipo == "ruscello" else rx.uniform(4, 6) * LARGO; PH = rx.uniform(0, 6.3)
    LAM = max(LAM, LY * 0.8)
    def xc(y): return A_M * np.sin(2 * math.pi * y / LAM + PH) + (0.15 * LARGO * np.sin(y * 0.7 + PH) * (not FERMO and SALTI))
    def xcd2(y): return -A_M * (2 * math.pi / LAM) ** 2 * np.sin(2 * math.pi * y / LAM + PH)
    def hw(y): return LARGO / 2 * (1 + (0.0 if (OPERA_SP or tipo in ("gora_del_mulino",)) else 0.12) * np.sin(y * 1.3 + PH * 2) + (0.08 * np.sin(y * 3.1) if SALTI else 0))
    R_P = np.array([rx.uniform(-0.12, 0.12) for _ in range(5)]); F_P = rx.uniform(0, 6.3, 5); ALL = rx.uniform(1.15, 1.5)
    def r_stagno(th): return LARGO / 2 * (1 + sum(R_P[k] * np.cos((k + 2) * th + F_P[k]) for k in range(5)))
    if tipo == "lavatoio_o_abbeveratoio": BX, BY = LARGO / 2, LUNGO / 2                        # vasca: semiassi
    elif PESCHIERA: BX, BY = LARGO / 2, LARGO * ALL / 2
    def dist_griglia(X, Y):
        if CANALE:
            d = np.abs(X - xc(Y)) - hw(Y)
            return d / np.sqrt(1 + (A_M * 2 * math.pi / LAM * np.cos(2 * math.pi * Y / LAM + PH)) ** 2)
        if tipo == "lavatoio_o_abbeveratoio" or PESCHIERA:
            qx, qy = np.abs(X) - BX, np.abs(Y) - BY; d = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0)
            if tipo == "lavatoio_o_abbeveratoio":                                                  # il ruscello che lo riempie e lo vuota, ai due capi
                dr = np.abs(X - 0.3 * np.sin(Y * 0.4 + PH)) - 0.35; dr = np.where(np.abs(Y) > BY - 0.1, dr, 9.0); d = np.minimum(d, dr)
            return d
        if tipo == "stagno_o_peschiera":
            th = np.arctan2(Y / ALL, X); rr = np.hypot(X, Y / ALL); return (rr - r_stagno(th)) * min(1.0, 1 / ALL ** 0.5)
        # palude: pozze sparse fra i cespi (soglia di un rumore), una più grande in mezzo
        n = vrum(X.shape, int(1.1 / DU), SEME + 7) + 0.6 * vrum(X.shape, int(0.4 / DU), SEME + 8)
        pozza = (n > 0.35) | (np.hypot(X / 1.4, Y) < LARGO * 0.22)
        dentro = distance_transform_edt(pozza) * DU; fuori = distance_transform_edt(~pozza) * DU
        return np.where(pozza, -dentro, fuori)
    def scarto_salto(X):
        """Il ciglio di ogni salto non è una riga dritta: segue i massi che lo fanno, avanza e arretra lungo la larghezza (d068dcfe, 22e3c4e6)."""
        return 0.28 * np.sin(np.asarray(X) * 1.9 + PH) + 0.14 * np.sin(np.asarray(X) * 4.7 + 2 * PH) + 0.06 * np.sin(np.asarray(X) * 11.3 + 3 * PH)
    def livello(X, Y):
        """Quota del pelo dell'acqua: scende lungo il corso; a salti, gradini con la cascatella fra un tratto e l'altro."""
        z = ZW0 - PEN_Y * Y
        if SALTI:
            Ls = LY / int(rx.integers(3, 5)) if not hasattr(livello, "Ls") else livello.Ls; livello.Ls = Ls
            k = (Y + LY / 2 + scarto_salto(X)) / Ls; f = np.floor(k) + smooth(0.88, 1.0, k - np.floor(k))
            z = ZW0 + 0.35 - 0.22 * f
        return z

    X, Y = np.meshgrid(np.arange(-LX / 2, LX / 2 + DU / 2, DU), np.arange(-LY / 2, LY / 2 + DU / 2, DU), indexing="ij"); sh = X.shape; s0 = SEME + 500
    D = dist_griglia(X, Y); ZWg = livello(X, Y)
    if SALTI: MIS["salti_n"] = int(round(LY / livello.Ls)) - 1
    def dist_pt(x, y):
        i = int(np.clip(round((x - X[0, 0]) / DU), 0, sh[0] - 1)); j = int(np.clip(round((y - Y[0, 0]) / DU), 0, sh[1] - 1)); return float(D[i, j])

    # ---------------------------------------------------------------- terreno: fondo, sponde col loro profilo, riva
    EDGE_D = PROF if OPERA_SP else 0.06
    W_FONDO = 0.35 if OPERA_SP else (min(LARGO * 0.4, 1.6) if CANALE else 2.0)
    run = np.full(sh, RUN)
    if corso == "a_meandri" and not OPERA_SP:                                                  # sponda esterna ripida, barra di ghiaia dentro la curva (af62d0e1)
        lato = np.sign(X - xc(Y)); k = xcd2(Y) / max(A_M * (2 * math.pi / LAM) ** 2, 1e-6)
        esterna = smooth(0.1, 0.8, -lato * k); interna = smooth(0.1, 0.8, lato * k)
        run = RUN * (1 - 0.6 * esterna + 1.2 * interna)
    else: esterna = interna = np.zeros(sh)
    zb_edge = ZWg - EDGE_D
    Zin = ZWg - EDGE_D - (PROF - EDGE_D) * smooth(0, W_FONDO, -D) if not OPERA_SP else ZWg - PROF
    tt = np.clip(D / np.maximum(run, 1e-3), 0, 1)
    Zbank = zb_edge + (0 - zb_edge) * (smooth(0, 1, tt) ** (0.8 if sponda != "canne_e_giunchi" else 1.3))
    if tipo == "lavatoio_o_abbeveratoio":                                                    # il ruscello che lo alimenta: sponde di terra, poco fondo
        ch = smooth(BY - 0.05, BY + 0.25, np.abs(Y)); run = run * (1 - ch) + 0.3 * ch
        tt = np.clip(D / np.maximum(run, 1e-3), 0, 1); zb2 = ZWg - 0.06
        Zbank = Zbank * (1 - ch) + (zb2 + (0 - zb2) * smooth(0, 1, tt)) * ch
        Zin = Zin * (1 - ch) + (ZWg - 0.06 - 0.12 * smooth(0, 0.3, -D)) * ch
    Z = np.where(D < 0, Zin, np.where(D < run, Zbank, 0.0))
    fuori = smooth(0.0, 0.6, D - run); letto = smooth(0.02, -0.15, D)
    Z = Z + 0.045 * vrum(sh, int(2.5 / DU), s0) * fuori + 0.015 * vrum(sh, int(0.5 / DU), s0 + 1) * fuori
    Z = Z + (0.05 * vrum(sh, int(1.0 / DU), s0 + 2) + 0.012 * vrum(sh, int(0.2 / DU), s0 + 3)) * letto * (0 if OPERA_SP else 1)
    if tipo == "palude":                                                                       # cespi e dossi fra le pozze
        Z = Z + 0.12 * smooth(0.2, 0.9, vrum(sh, int(0.6 / DU), s0 + 4)) * fuori
    erba = lin(TI["erba"] if STG != "autunno" else [0.42, 0.44, 0.22]) * (1 + 0.15 * vrum(sh, int(0.35 / DU), s0 + 5) + 0.1 * vrum(sh, int(0.08 / DU), s0 + 6))[..., None]
    if STG == "inverno": erba = lin(TI["erba_secca"]) * (1 + 0.12 * vrum(sh, 10, s0 + 5))[..., None]
    terra = lin(TI["terra"]) * (1 + 0.15 * vrum(sh, int(0.25 / DU), s0 + 7))[..., None]
    fango = lin(TI["fango"]) * (1 + 0.12 * vrum(sh, int(0.3 / DU), s0 + 8))[..., None]
    sponda_m = smooth(0.0, 0.5, run - D) * (D > -0.05)
    col = erba * (1 - sponda_m[..., None]) + terra * sponda_m[..., None]
    banda = smooth(ZWg + 0.32, ZWg + 0.08, Z) * (D > -0.3)                                     # fascia di fango nudo sotto l'erba che pende (d40e9dd0)
    col = col * (1 - banda[..., None]) + fango * banda[..., None]
    tinta_fondo = {"sassi_e_ghiaia": TI["ghiaia"], "fango": TI["fango"], "sabbia": TI["sabbia"], "roccia": None}[fondo]
    if fondo == "roccia": cf = G.tinta_pietra(PI, X, Y, s0 + 9, 1) * (0.8 + 0.25 * vrum(sh, int(0.5 / DU), s0 + 10))[..., None]
    else: cf = lin(tinta_fondo) * (1 + 0.16 * vrum(sh, int(0.15 / DU), s0 + 11) + 0.1 * vrum(sh, int(0.9 / DU), s0 + 12))[..., None]
    if fondo == "sassi_e_ghiaia":                                                              # ghiaia: puntini chiari e scuri, barre chiare dove è basso (474bbd83)
        gr = vrum(sh, 1, s0 + 13); cf = cf * (1 + 0.28 * np.sign(gr) * smooth(0.5, 1.2, np.abs(gr)))[..., None]
        Z = Z + 0.01 * smooth(0.3, 1.2, gr) * letto
    if fondo == "sabbia":                                                                      # increspature della sabbia sul fondo
        Z = Z + 0.008 * np.sin(Y * 18 + 2 * vrum(sh, int(0.5 / DU), s0 + 14)) * letto
    if fondo == "roccia" and not OPERA_SP:
        Z = Z + letto * (0.05 * smooth(0.0, 0.6, vrum(sh, int(0.8 / DU), s0 + 15)) + 0.02 * vrum(sh, int(0.15 / DU), s0 + 16))
    col = col * (1 - letto[..., None]) + cf * letto[..., None]
    barra = interna * smooth(ZWg + 0.25, ZWg - 0.05, Z) * (D > -0.4) * (fondo != "fango")          # barra di ghiaia o sabbia nell'ansa
    col = col * (1 - barra[..., None]) + lin(TI["ghiaia"] if fondo == "sassi_e_ghiaia" else TI["sabbia"]) * barra[..., None]
    bagn = smooth(ZWg + 0.12, ZWg - 0.02, Z); col = col * (1 - 0.35 * bagn[..., None])
    gz = np.hypot(*np.gradient(Z, DU)); ripida = smooth(0.9, 1.5, gz) * (1 - letto) * (not OPERA_SP)   # sponda esterna erosa: terra nuda, radici
    col = col * (1 - ripida[..., None]) + terra * 0.85 * ripida[..., None]
    SENT = None
    if "sentiero" in riva:                                                                     # sentiero che segue la riva, a un paio di metri dall'acqua
        d0 = rx.uniform(1.2, 2.2); SENT = d0
        lato_s = (X - (xc(Y) if CANALE else 0)) > 0 if CANALE else (Y > 0)
        sent = smooth(0.45, 0.2, np.abs(D - run - d0 + 0.2 * np.sin(Y * 0.6 + X * 0.3))) * lato_s
        col = col * (1 - sent[..., None]) + lin([0.5, 0.44, 0.35]) * (1 + 0.1 * vrum(sh, 6, s0 + 17))[..., None] * sent[..., None]; Z = Z - 0.02 * sent
    if STG == "inverno" and (GHIACCIO or rx.random() < 0.5):                                   # neve sulla riva
        nv = smooth(-0.6, 0.3, vrum(sh, int(0.6 / DU), s0 + 18) + 0.5) * smooth(-0.05, 0.3, D) * (Z > ZWg + 0.02)
        col = col * (1 - nv[..., None]) + lin([0.92, 0.94, 0.97]) * nv[..., None]; Z = Z + 0.04 * nv
        NEVE = True
    else: NEVE = False
    Zs = gaussian_filter(Z, 0.6)
    lastra("terreno", X, Y, 0 * Zs, np.clip(col, 0, 1), lambda U_, V_, d: np.stack([U_, V_, Zs + d], -1), 0.25, ruvido=0.95)
    TERRA = Zs
    def quota(x, y):
        i = int(np.clip(round((x - X[0, 0]) / DU), 0, sh[0] - 1)); j = int(np.clip(round((y - Y[0, 0]) / DU), 0, sh[1] - 1)); return float(TERRA[i, j])
    def zw(x, y): return float(livello(np.array([x]), np.array([y]))[0])

    # ---------------------------------------------------------------- utensili di legno e pietra
    def colore_legno(k, marcio=0.0, bagnato=0.0):
        def c(U, V, Pw, Nw, parte):
            cc, dd = G.legno_fuori(U, V, LG, SEME * 13 + k, ETA * 1.2, lungo_v=(parte == "fianco"), marcio=marcio, bagnato=bagnato)
            if parte != "fianco": cc = cc * 0.8
            w = smooth(ZW0 + 0.4, ZW0 - 0.02, Pw[..., 2]); cc = cc * (1 - 0.45 * w[..., None])
            return dd, cc
        return c
    def trave(nome, A, B, w, h, k, rotondo=False, irregolare=0.0, marcio=0.2, bagnato=0.3, su=(0, 0, 1)):
        if rotondo:
            n = 14; th = np.linspace(0, 2 * math.pi, n, endpoint=False); rg = np.random.default_rng(k)
            prof = np.stack([w / 2 * np.cos(th) * (1 + rg.normal(0, irregolare, n)), w / 2 * np.sin(th) * (1 + rg.normal(0, irregolare, n))], -1)
        else: prof = G.profilo_arrotondato(w, h, 0.008)
        return G.spazza(nome, prof, G.percorso_retta(np.asarray(A, float), np.asarray(B, float), su), k, colore_legno(k, marcio, bagnato), passo=0.008, ridotto=0.3)
    def colore_pietra(k, grezza=1.0, chips=0):
        def c(U, V, Pw, Nw, parte):
            cc = G.tinta_pietra(PI, U, V, SEME + k, k)
            dd = grezza * (0.0015 * vrum(U.shape, 4, SEME + k) + 0.002 * vrum(U.shape, 14, SEME + k + 1))
            if chips and parte == "fianco":
                d_, fr = G.scheggiature(U, V, SEME * 7 + k, chips, (0.02, 0.07), (0.006, 0.022), lambda U_, V_: (1 - np.abs(np.abs(Nw[..., 2]) - 0.5) * 2) ** 2)
                dd = dd + d_; cc = cc * (1 + 0.25 * fr[..., None])
            cc, dd = G.invecchia(cc, dd, U, V, Pw, Nw, SEME + k, ETA, 0.55 if MUSCHIO else 0.15, 0.6, 0.0, 1.0, 1.0 if NEVE else 0.0)
            w = smooth(ZW0 + 0.3, ZW0 - 0.02, Pw[..., 2]); cc = cc * (1 - 0.35 * w[..., None])
            al = smooth(ZW0 + 0.04, ZW0 - 0.2, Pw[..., 2]); cc = cc * (1 - 0.55 * al[..., None]) + lin([0.18, 0.22, 0.1]) * 0.55 * al[..., None]
            return dd, cc
        return c
    def blocco(nome, centro, dx, dy, dz, k, ang=0.0, raggio=0.02, chips=0, grezza=1.0, su=(0, 0, 1)):
        c = np.array(centro, float); d = np.array([math.cos(ang), math.sin(ang), 0.0]); rg = np.random.default_rng(SEME * 17 + k)
        return G.spazza(nome, G.profilo_arrotondato(dy, dz, list(raggio * rg.uniform(0.6, 1.5, 4))), G.percorso_retta(c - d * dx / 2, c + d * dx / 2, su), k,
                        colore_pietra(k, grezza, chips), passo=0.009, ridotto=0.3)

    # ---------------------------------------------------------------- linee di riva (per muri, argini, palizzate, canneti)
    def linee_riva(off=0.0, passo=0.05):
        """Polilinee della riva spostate di off verso terra; ognuna con la normale verso l'acqua."""
        out = []
        if CANALE:
            ys = np.arange(-LY / 2, LY / 2 + passo / 2, passo)
            for s in (-1, 1):
                xs = xc(ys) + s * (hw(ys) + off); P = np.c_[xs, ys]
                T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); N = -s * np.c_[T[:, 1], -T[:, 0]]   # verso l'acqua
                out.append((P, N))
        elif tipo == "lavatoio_o_abbeveratoio" or PESCHIERA:
            bx, by = BX + off, BY + off
            for (a, b, n) in (((-bx, -by), (bx, -by), (0, 1)), ((bx, -by), (bx, by), (-1, 0)), ((bx, by), (-bx, by), (0, -1)), ((-bx, by), (-bx, -by), (1, 0))):
                m = max(int(math.hypot(b[0] - a[0], b[1] - a[1]) / passo), 2); t = np.linspace(0, 1, m)[:, None]
                P = np.array(a) * (1 - t) + np.array(b) * t; out.append((P, np.tile(n, (m, 1)).astype(float)))
        elif tipo == "stagno_o_peschiera":
            th = np.linspace(0, 2 * math.pi, max(int(2 * math.pi * LARGO / 2 * ALL / passo), 60)); r = r_stagno(th) + off
            P = np.c_[r * np.cos(th), r * np.sin(th) * ALL]; T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)
            N = np.c_[T[:, 1], -T[:, 0]]; N = np.where((N * P).sum(1, keepdims=True) > 0, -N, N); out.append((P, N))
        return out

    # ---------------------------------------------------------------- opere di sponda
    def muro_sponda():
        """Muro di sponda: la faccia del muro approvato (muro.py) stesa lungo la riva, dal fondo a un palmo sopra la riva, con la copertina."""
        for i, (P, N) in enumerate(linee_riva(0.0, 0.012 if tipo == "lavatoio_o_abbeveratoio" else 0.02)):
            S = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; L = S[-1]
            z0 = ZW0 - PROF - 0.15 - (PEN_Y * LY / 2 if CANALE else 0); z1 = 0.12 if tipo != "lavatoio_o_abbeveratoio" else 0.28
            du = 0.012; V = np.arange(0, z1 - z0, du); UU, VV = np.meshgrid(S, V, indexing="ij")
            inf = {}; r = np.random.default_rng(SEME + 900 + i)
            Uf, Vf, df, cf = faccia(L + 0.1, z1 - z0 + 0.1, SEME + 900 + i, {"concio_h": r.uniform(0.14, 0.24), "concio_w_su_h": r.uniform(1.3, 2.2), "giunto_su_h": 0.09,
                                                                            "rilievo_su_h": 0.12, "pietra": PI}, du=du, corsi="irregolari" if r.random() < 0.6 else "filari", info=inf)
            ii = (UU / du).astype(int).clip(0, Uf.shape[0] - 1); jj = (VV / du).astype(int).clip(0, Uf.shape[1] - 1)
            dep, col = df[ii, jj], cf[ii, jj]
            Pg = np.concatenate([P[:, None, :].repeat(len(V), 1), (z0 + VV)[..., None]], -1); Ng = np.concatenate([N[:, None, :].repeat(len(V), 1), np.zeros(UU.shape + (1,))], -1)
            col, dep = G.invecchia(col, dep, UU, VV, Pg, Ng, SEME + 901 + i, ETA, 0.6 if MUSCHIO else 0.2, 0.5, 0.0, 1.2, 1.0 if NEVE else 0.0)
            zz = Pg[..., 2]; w = smooth(ZW0 + 0.35, ZW0 - 0.02, zz); col = col * (1 - 0.35 * w[..., None])
            al = smooth(ZW0 + 0.05, ZW0 - 0.25, zz); col = col * (1 - 0.6 * al[..., None]) + lin([0.17, 0.22, 0.1]) * 0.6 * al[..., None]
            G.griglia_in_blender(f"muro_sponda{i}", UU, VV, Pg, Ng, dep, col, 0.3, ruvido=0.9)
            rg = np.random.default_rng(SEME + 950 + i); s = 0.0; j = 0                          # copertina di lastre (lavatoio: inclinate verso l'acqua, 7e2c21a2)
            while s < L - 0.1:
                l = rg.uniform(0.45, 0.9) if tipo != "lavatoio_o_abbeveratoio" else rg.uniform(0.6, 0.95); a = int(np.searchsorted(S, s)); b = int(np.searchsorted(S, min(s + l, L))) - 1
                if b <= a: break
                pa, pb = P[a], P[b]; n = N[(a + b) // 2]; c = (pa + pb) / 2 - n * 0.14; dz = rg.uniform(0.09, 0.14)
                tilt = (n[0] * 0.3, n[1] * 0.3, 0.95) if tipo == "lavatoio_o_abbeveratoio" else (rg.normal(0, 0.02), rg.normal(0, 0.02), 1)
                blocco(f"copertina{i}_{j}", (c[0], c[1], z1 + dz / 2 - 0.01), np.linalg.norm(pb - pa) - 0.012, rg.uniform(0.4, 0.55), dz, 960 + 37 * i + j,
                       ang=math.atan2(pb[1] - pa[1], pb[0] - pa[0]), raggio=0.025, chips=3, su=tilt)
                s += l; j += 1

    def argine_secco():
        """Argine di pietre a secco: corsi di blocchi grezzi che rientrano (scarpa 60-75°), dal fondo alla riva."""
        scarpa = 1 / math.tan(PEND)
        for i, (P, N) in enumerate(linee_riva(0.0, 0.05)):
            S = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; rg = np.random.default_rng(SEME + 1000 + i)
            z = ZW0 - PROF - 0.1 - (PEN_Y * LY / 2 if CANALE else 0); corso = 0
            while z < 0.02:
                hh = rg.uniform(0.18, 0.32); s = -rg.uniform(0, 0.4); arr = (0.02 - z) * scarpa
                while s < S[-1]:
                    l = rg.uniform(0.35, 0.75) * (1.3 if corso == 0 else 1.0); a = int(np.clip(np.searchsorted(S, max(s, 0)), 0, len(S) - 1)); b = int(np.clip(np.searchsorted(S, min(s + l, S[-1])), 0, len(S) - 1))
                    if b > a:
                        pa, pb = P[a], P[b]; n = N[(a + b) // 2]; c = (pa + pb) / 2 - n * (0.2 + arr * 0.5) + rg.normal(0, 0.02, 2)
                        blocco(f"argine{i}_{corso}_{int(s * 10)}", (c[0], c[1], z + hh / 2), np.linalg.norm(pb - pa) - 0.02, rg.uniform(0.35, 0.5), hh - 0.012, 1000 + 97 * i + 13 * corso + int(s * 10),
                               ang=math.atan2(pb[1] - pa[1], pb[0] - pa[0]) + rg.normal(0, 0.04), raggio=0.035, chips=5, grezza=2.0, su=(rg.normal(0, 0.03), rg.normal(0, 0.03), 1))
                    s += l
                z += hh * 0.97; corso += 1

    def palizzata():
        """Pali battuti lungo la riva con il graticcio di vimini intrecciato (un vimine passa davanti a un palo e dietro al seguente)."""
        cv = lin(TI["vimini"]); n_tot = 0
        for i, (P, N) in enumerate(linee_riva(0.05, 0.02)):
            S = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; rg = np.random.default_rng(SEME + 1100 + i)
            passo = rg.uniform(*SP["palo_passo_m"]); ss = np.arange(0.1, S[-1] - 0.05, passo); zb = ZW0 - PROF - 0.3 - (PEN_Y * LY / 2 if CANALE else 0)
            for j, s in enumerate(ss):
                a = int(np.searchsorted(S, s)); p = P[min(a, len(P) - 1)]; d = rg.uniform(*SP["palo_d_m"]); top = rg.uniform(0.05, 0.22)
                trave(f"palo{i}_{j}", (p[0], p[1], zb), (p[0] + rg.normal(0, 0.02), p[1] + rg.normal(0, 0.02), top), d, d, 1100 + 211 * i + j, rotondo=True, irregolare=0.07, marcio=0.5, bagnato=0.6)
                n_tot += 1
            nrow = int((0.02 - (ZW0 - PROF - 0.05)) / 0.035)
            for r_ in range(nrow):
                z = ZW0 - PROF - 0.05 + r_ * 0.035 + rg.normal(0, 0.004); fase = (r_ % 2) * math.pi
                if z > 0.0: break
                sp_ = np.arange(0, S[-1], 0.03); idx = np.searchsorted(S, sp_).clip(0, len(P) - 1)
                off = 0.055 * np.cos(math.pi * (sp_ - 0.1) / passo + fase)
                pts = [(P[k][0] - N[k][0] * o, P[k][1] - N[k][1] * o, z) for k, o in zip(idx, off)]
                tinta = cv * rg.uniform(0.75, 1.1) * (0.6 if z < ZW0 else 1.0)
                G.tubo(f"vimine{i}_{r_}", pts, rg.uniform(*SP["vimini_d_m"]) / 2, np.clip(tinta, 0, 1) ** (1 / 2.2), lati=6)
        MIS["pali_palizzata"] = n_tot

    if MURO: muro_sponda()
    elif ARGINE: argine_secco()
    elif PALI: palizzata()

    # ---------------------------------------------------------------- superficie dell'acqua: colore e trasparenza dalla profondità
    def acqua():
        du = max(0.03, DU * 1.2); Xw, Yw = np.meshgrid(np.arange(-LX / 2, LX / 2 + du / 2, du), np.arange(-LY / 2, LY / 2 + du / 2, du), indexing="ij"); shw = Xw.shape
        ii = ((Xw - X[0, 0]) / DU).round().astype(int).clip(0, sh[0] - 1); jj = ((Yw - Y[0, 0]) / DU).round().astype(int).clip(0, sh[1] - 1)
        Zw = livello(Xw, Yw); prof = Zw - TERRA[ii, jj]; mask = prof > -0.01
        if not mask.any(): return None
        corrente = 0.0 if FERMO else (2.5 if SALTI else 1.0)
        onde = 0.002 + 0.004 * corrente * smooth(0.5, 0.05, prof)
        def filoni(cella, seme):                                                               # increspature allungate nel verso della corrente
            nv4 = shw[1] // 4 + 2; r_ = vrum((shw[0], nv4), cella, seme); return np.repeat(r_, 4, axis=1)[:, :shw[1]]
        Zs = Zw + onde * (0.6 * vrum(shw, int(0.25 / du) + 1, SEME + 31) + 0.4 * vrum(shw, 2, SEME + 32))
        if not FERMO: Zs = Zs + 0.006 * corrente * filoni(int(0.12 / du) + 1, SEME + 30) * smooth(0.02, 0.15, prof)
        if "torbida" in in_acqua: c = np.broadcast_to(lin(TI["acqua_torbida"]), shw + (3,)).copy(); a = 0.7 + 0.28 * smooth(0, 0.4, prof)
        elif FERMO:
            t = smooth(0.0, 0.8, prof)[..., None]; c = lin(TI["acqua_limpida_basso"]) * 0.7 * (1 - t) + lin(TI["acqua_ferma"]) * t; a = 0.6 + 0.4 * smooth(0, 0.35, prof)
        else:
            t = smooth(0.0, 1.0, prof)[..., None]; c = lin(TI["acqua_limpida_basso"]) * (1 - t) + lin(TI["acqua_limpida_fondo"]) * t; a = 0.5 + 0.48 * smooth(0.02, 0.4, prof)
        c = c * (1 + 0.06 * vrum(shw, int(0.6 / du) + 1, SEME + 33))[..., None]
        if SALTI or not FERMO:                                                                  # schiuma: dove l'acqua scende a gradini e sopra i sassi bassi
            dz = np.hypot(np.gradient(Zw, du, axis=1), np.gradient(Zw, du, axis=0))
            lingue = smooth(-0.3, 0.6, vrum(shw, max(int(0.18 / du), 1), SEME + 39)) if SALTI else 1.0     # sul ciglio lingue d'acqua lisce e verdi fra i getti bianchi
            sch = smooth(0.15, 0.6, dz) * (0.3 + 0.7 * lingue) * (0.5 + 0.5 * smooth(-0.5, 0.8, vrum(shw, 1, SEME + 34))) + (0.5 if SALTI else 0.15) * smooth(0.06, 0.01, prof) * smooth(0.2, 1.0, vrum(shw, 4, SEME + 35))
            if SALTI:
                Ls = livello.Ls; kk = (Yw + LY / 2 + scarto_salto(Xw)) / Ls; fr = kk - np.floor(kk)                  # subito a valle del gradino (la y cresce verso valle)
                sotto_salto = smooth(0.0, 0.03, fr) * smooth(0.35, 0.05, fr) * (np.floor(kk) >= 0)
                bolle = smooth(0.1, 0.9, filoni(max(int(0.05 / du), 1) + 1, SEME + 36) + 0.5 * vrum(shw, 1, SEME + 38))   # strisce di schiuma nel verso della corrente
                sch = sch + sotto_salto * bolle * 0.85
                Zs = Zs + 0.02 * sotto_salto * vrum(shw, 2, SEME + 37)
            sch = np.clip(sch, 0, 1); c = c * (1 - sch[..., None]) + np.array([0.85, 0.88, 0.86]) * sch[..., None]; a = np.maximum(a, sch)
        if "lenticchia_d_acqua" in in_acqua:                                                   # lenticchia a chiazze radunate ai bordi e negli angoli (7e2c21a2)
            Dw = D[ii, jj]; cop = U01(IA["lenticchia_copre"])
            fascia = min(1.2, 0.22 * LARGO)                                                    # la lenticchia si raduna lungo le rive, ma in un fosso stretto non lo copre tutto
            m = smooth(cop * 2 - 1.2, cop * 2 - 0.9, vrum(shw, int(0.7 / du) + 1, SEME + 36) + 0.9 * smooth(-fascia, -0.05, Dw))
            m = np.clip(m * (0.85 + 0.15 * vrum(shw, 1, SEME + 37)), 0, 1)
            c = c * (1 - m[..., None]) + lin(TI["lenticchia"]) * (0.6 + 0.5 * smooth(-1, 1, vrum(shw, 1, SEME + 38)))[..., None] * m[..., None]; a = np.maximum(a, m); Zs = Zs + 0.002 * m
            MIS["lenticchia_copre"] = round(float(m[mask].mean()), 2); LENT["m"] = m
        if GHIACCIO:                                                                            # lastra di ghiaccio con le crepe e la neve verso riva
            g = lin(TI["ghiaccio"]) * (0.9 + 0.12 * vrum(shw, int(0.8 / du) + 1, SEME + 39))[..., None]
            cr = vrum(shw, int(0.9 / du) + 1, SEME + 40); crepe = smooth(0.06, 0.0, np.abs(cr)) * 0.5 + smooth(0.03, 0.0, np.abs(vrum(shw, int(0.35 / du) + 1, SEME + 41))) * 0.3
            g = g * (1 - crepe[..., None] * 0.5); nv = smooth(-0.2, -0.9, D[ii, jj]) < 0.5
            nev = (1 - smooth(-1.4, -0.2, D[ii, jj])) * 0 + smooth(-0.9, -0.1, D[ii, jj]) * smooth(-0.3, 0.6, vrum(shw, int(0.5 / du) + 1, SEME + 42))
            g = g * (1 - nev[..., None]) + np.array([0.9, 0.92, 0.95]) * nev[..., None]
            c, a = g, np.full(shw, 0.96); Zs = Zw + 0.01 + 0.004 * nev
            MIS["ghiaccio_spesso_m"] = round(U01(IA["ghiaccio_spesso_m"]), 3)
        nu, nv_ = shw; idx = np.arange(nu * nv_).reshape(nu, nv_)
        q = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1); mc = mask[:-1, :-1] | mask[1:, :-1] | mask[1:, 1:] | mask[:-1, 1:]; q = q[mc]
        usati = np.unique(q); nn = -np.ones(nu * nv_, int); nn[usati] = np.arange(len(usati)); q2 = nn[q]
        Pw = np.stack([Xw, Yw, Zs], -1).reshape(-1, 3)[usati]
        me = bpy.data.meshes.new("acqua"); me.vertices.add(len(usati)); me.vertices.foreach_set("co", Pw.astype(np.float32).ravel())
        me.loops.add(q2.size); me.loops.foreach_set("vertex_index", q2.ravel()); me.polygons.add(len(q2))
        me.polygons.foreach_set("loop_start", np.arange(0, q2.size, 4)); me.polygons.foreach_set("loop_total", np.full(len(q2), 4)); me.update()
        C = np.concatenate([np.clip(c, 0, 1).reshape(-1, 3)[usati], np.clip(a, 0, 1).reshape(-1, 1)[usati]], 1)
        at = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT"); at.data.foreach_set("color", C.astype(np.float32).ravel())
        mt = bpy.data.materials.new("acqua"); mt.use_nodes = True; nt = mt.node_tree; p = nt.nodes["Principled BSDF"]
        p.inputs["Roughness"].default_value = 0.25 if GHIACCIO else 0.04; p.inputs["IOR"].default_value = 1.31 if GHIACCIO else 1.333
        at_ = nt.nodes.new("ShaderNodeVertexColor"); at_.layer_name = "Col"; nt.links.new(at_.outputs["Color"], p.inputs["Base Color"]); nt.links.new(at_.outputs["Alpha"], p.inputs["Alpha"])
        for k_, v_ in (("surface_render_method", "BLENDED"), ("blend_method", "BLEND")):
            try: setattr(mt, k_, v_)
            except Exception: pass
        me.materials.append(mt); o = bpy.data.objects.new("acqua", me); bpy.context.scene.collection.objects.link(o); me.shade_smooth()
        if "m" in LENT:                                                                       # tappeto di lenticchia: pelle opaca e opaca al tatto sopra l'acqua, orlo sfrangiato, grana di foglioline
            mL = LENT["m"]; rgL = np.random.default_rng(SEME + 39)
            cel = (mL[:-1, :-1] + mL[1:, :-1] + mL[1:, 1:] + mL[:-1, 1:]) / 4 + rgL.normal(0, 0.12, (nu - 1, nv_ - 1))
            qL = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1)[(cel > 0.55) & mc]
            if len(qL):
                uL = np.unique(qL); nL = -np.ones(nu * nv_, int); nL[uL] = np.arange(len(uL)); qL2 = nL[qL]
                PL = np.stack([Xw, Yw, Zs + 0.004], -1).reshape(-1, 3)[uL]
                tL = lin(np.array(TI["lenticchia"])); gr = 1 + rgL.normal(0, 0.09, len(uL))
                CL = np.clip(tL[None, :] * gr[:, None] * (0.85 + 0.3 * mL.reshape(-1)[uL])[:, None], 0, 1)
                CL[rgL.random(len(uL)) < 0.06] *= 0.55                                            # varchi fra le foglioline, più scuri
                mel = bpy.data.meshes.new("lenticchia"); mel.vertices.add(len(uL)); mel.vertices.foreach_set("co", PL.astype(np.float32).ravel())
                mel.loops.add(qL2.size); mel.loops.foreach_set("vertex_index", qL2.ravel()); mel.polygons.add(len(qL2))
                mel.polygons.foreach_set("loop_start", np.arange(0, qL2.size, 4)); mel.polygons.foreach_set("loop_total", np.full(len(qL2), 4)); mel.update()
                atl = mel.color_attributes.new("Col", "FLOAT_COLOR", "POINT"); atl.data.foreach_set("color", np.concatenate([CL, np.ones((len(uL), 1))], 1).astype(np.float32).ravel())
                ml = bpy.data.materials.new("lenticchia"); ml.use_nodes = True; pl = ml.node_tree.nodes["Principled BSDF"]; pl.inputs["Roughness"].default_value = 0.55
                vl = ml.node_tree.nodes.new("ShaderNodeVertexColor"); vl.layer_name = "Col"; ml.node_tree.links.new(vl.outputs["Color"], pl.inputs["Base Color"])
                mel.materials.append(ml); ol = bpy.data.objects.new("lenticchia", mel); bpy.context.scene.collection.objects.link(ol); mel.shade_smooth()
        return o
    acqua()

    # ---------------------------------------------------------------- vegetazione di riva e cose in acqua
    rg = np.random.default_rng(SEME + 1300); OCC = []; ARCO_C = rg.uniform(0, 6.3)                                          # posti occupati (x, y, raggio)
    def libero(x, y, r): return all(math.hypot(x - a, y - b) > r + c for a, b, c in OCC)
    def punto_a_distanza(d0, d1, prove=400, lato=None):
        for _ in range(prove):
            x = rg.uniform(-LX / 2 + 0.3, LX / 2 - 0.3); y = rg.uniform(-LY / 2 + 0.3, LY / 2 - 0.3); d = dist_pt(x, y)
            if d0 <= d <= d1 and (lato is None or np.sign(x - (xc(y) if CANALE else 0)) == lato): return x, y
        return None
    stg_erba = [TI["erba"], [0.4, 0.46, 0.22], [0.5, 0.5, 0.3]] if STG in ("estate", "primavera") else [[0.5, 0.48, 0.3], TI["erba_secca"], [0.45, 0.44, 0.25]]
    # erba che pende sull'acqua dal ciglio (d40e9dd0) e erba alta sulla riva
    pe = []
    for _ in range(int(LX * LY * 0.9)):
        p = punto_a_distanza(run.min() * 0.6 if not OPERA_SP else 0.25, (RUN + 1.6) if not OPERA_SP else 1.6, 30)
        if p: pe.append((p[0], p[1], quota(*p)))
    if pe: G.ciuffi("erba_riva", pe, (0.2, 0.5), stg_erba, SEME + 1301, fili=(6, 14), piega=0.45, largo=(0.004, 0.009), spargi=0.08)
    if "prato" in riva:                                                                         # prato fiorito più in là dalla riva
        pp = [(p[0], p[1], quota(*p)) for p in (punto_a_distanza(RUN + 1.0, 99, 20) for _ in range(int(LX * LY * 1.2))) if p]
        G.ciuffi("prato", pp, (0.12, 0.3), stg_erba + ([[0.85, 0.82, 0.3], [0.9, 0.9, 0.85], [0.6, 0.45, 0.7]] if STG in ("estate", "primavera") else []), SEME + 1302, fili=(5, 10), piega=0.3)
    if sponda == "canne_e_giunchi" or "canneto" in riva or tipo == "palude":                    # canne e giunchi nell'acqua bassa e sul ciglio, tife in cima
        nc = int(LX * LY * (0.7 if tipo == "palude" else 0.5 if CANALE else 0.3) * (1.6 if "canneto" in riva else 1.0)); pc = []
        for _ in range(nc):
            p = punto_a_distanza(-0.7, 0.4, 30)
            if p is None: continue
            if "canneto" in riva and sponda != "canne_e_giunchi" and tipo != "palude" and (p[1] > LY * 0.15): continue   # canneto: un tratto solo
            if tipo == "stagno_o_peschiera" and math.cos(math.atan2(p[1], p[0]) - ARCO_C) < -0.2: continue           # lo stagno resta aperto da un lato (d40e9dd0)
            pc.append((p[0], p[1], max(quota(*p), zw(*p) - 0.3)))
        colc = [[0.42, 0.5, 0.22], [0.5, 0.55, 0.28], TI["canne"]] if STG in ("estate", "primavera") else [TI["canne"], [0.62, 0.55, 0.38]]
        if pc:
            G.ciuffi("canne", pc, (0.9, 1.8) if tipo == "stagno_o_peschiera" else (1.0, 2.1), colc, SEME + 1303, fili=(14, 30), piega=0.12, largo=(0.006, 0.012), spargi=0.2)
            ct = lin(TI["tifa_spiga"])
            for j, p in enumerate(pc[:: max(1, len(pc) // 18)]):                                # spighe di tifa sui fusti più alti
                h = rg.uniform(1.4, 1.9); x, y = p[0] + rg.normal(0, 0.05), p[1] + rg.normal(0, 0.05)
                G.tubo(f"tifa_fusto{j}", [(x, y, p[2]), (x + rg.normal(0, 0.03), y + rg.normal(0, 0.03), p[2] + h)], 0.004, np.array([0.45, 0.48, 0.25]), lati=5)
                G.tubo(f"tifa_spiga{j}", [(x, y, p[2] + h - 0.28), (x, y, p[2] + h - 0.06)], [0.014, 0.017, 0.016, 0.012], ct ** (1 / 2.2), lati=8)
        MIS["canne_cespi"] = len(pc)
    if tipo == "palude":                                                                       # cespi di carici sui dossi
        pk = [(p[0], p[1], quota(*p)) for p in (punto_a_distanza(0.05, 3.0, 20) for _ in range(int(LX * LY * 0.3))) if p]
        G.ciuffi("carici", pk, (0.25, 0.6), [[0.45, 0.5, 0.25], [0.55, 0.52, 0.3], [0.38, 0.42, 0.2]], SEME + 1304, fili=(25, 45), piega=0.5, largo=(0.003, 0.006), spargi=0.1)
    sassi = []
    if sponda == "sassi" or SALTI or fondo in ("sassi_e_ghiaia", "roccia"):                     # sassi nel letto e sulla sponda
        n = int((LY * LARGO) * (1.4 if SALTI else 0.5)) + (int(LY * 2.2) if sponda == "sassi" else 0)
        for _ in range(n):
            p = punto_a_distanza(-LARGO, 0.6 if sponda == "sassi" else 0.0, 20)
            if p is None: continue
            L = rg.uniform(0.15, 0.6) if (SALTI or sponda == "sassi") else rg.uniform(0.08, 0.3)
            sassi.append(((p[0], p[1], quota(*p)), L, rg.uniform(0, 6.3), None, rg.uniform(0.25, 0.55), None))
        if SALTI:                                                                               # la soglia di ogni salto: una fila di massi che trattiene l'acqua (d068dcfe)
            Ls = livello.Ls
            for k in range(1, int(round(LY / Ls))):
                ys0 = -LY / 2 + k * Ls; xx = xc(ys0); x = xx - hw(ys0) - 0.15
                while x < xx + hw(ys0) + 0.15:                                                  # massi di grandezza diversa, con varchi dove l'acqua passa
                    L = rg.uniform(0.3, 0.75); ys = ys0 - float(scarto_salto(x)) - 0.12 * Ls - 0.05
                    if rg.random() > 0.22 or abs(x - xx) > hw(ys0) * 0.8:
                        sassi.append(((x + rg.normal(0, 0.05), ys + rg.normal(0, 0.07), quota(x, ys) - L * rg.uniform(0.12, 0.25)), L, rg.uniform(0, 6.3), (0.8, rg.uniform(0.45, 0.65)), 0.3, None))
                    x += L * rg.uniform(0.7, 1.05)
    if "massi" in riva:
        for _ in range(int(rg.integers(4, 9))):
            p = punto_a_distanza(-0.3, 2.5, 50)
            if p: sassi.append(((p[0], p[1], quota(*p)), rg.uniform(0.5, 1.2), rg.uniform(0, 6.3), None, rg.uniform(0.25, 0.4), None)); OCC.append((p[0], p[1], 0.6))
    if sassi: G.sassi_uniti("sassi", sassi, SEME + 1310, PI, ETA, 0.5 if MUSCHIO else 0.2, bagnato_sotto=None if SALTI else ZW0, suddivisioni=3)
    MIS["sassi"] = len(sassi)

    if "ninfee" in in_acqua:                                                                   # ninfee: foglie tonde col taglio, a gruppi, qualche fiore
        V_, F_, C_ = [], [], []; nf = 0; cfg = lin(TI["ninfea_foglia"]); cfl = lin(TI["ninfea_fiore"])
        for g in range(int(rg.integers(3, 7))):
            p = punto_a_distanza(-LARGO, -0.4, 100)
            if p is None: continue
            for _ in range(int(rg.integers(6, 18))):
                x, y = p[0] + rg.normal(0, 0.45), p[1] + rg.normal(0, 0.45)
                if dist_pt(x, y) > -0.15: continue
                r = U01(IA["ninfee_foglia_d_m"]) / 2; z = zw(x, y) + 0.004 + rg.uniform(0, 0.003); a0 = rg.uniform(0, 6.3); taglio = 0.35
                th = np.linspace(a0 + taglio / 2, a0 + 2 * math.pi - taglio / 2, 22); rr = r * (1 + 0.04 * np.sin(th * 5 + g))
                base = len(V_); V_.append((x, y, z)); C_.append(cfg * rg.uniform(0.8, 1.15))
                for t_, r_ in zip(th, rr):
                    V_.append((x + r_ * math.cos(t_), y + r_ * math.sin(t_), z + 0.006 * (r_ / r) ** 2)); C_.append(cfg * rg.uniform(0.75, 1.0) * (0.8 if rg.random() < 0.2 else 1.0))
                for k in range(len(th) - 1): F_.append((base, base + 1 + k, base + 2 + k))
                nf += 1
                if rg.random() < 0.18 and STG in ("estate", "primavera"):                    # fiore: due corone di petali appuntiti
                    for corona, (n_p, lp, alz) in enumerate(((10, r * 0.55, 0.035), (8, r * 0.38, 0.06))):
                        for k in range(n_p):
                            t_ = 2 * math.pi * k / n_p + corona * 0.3; b0 = len(V_)
                            V_ += [(x + 0.01 * math.cos(t_ + 1.2), y + 0.01 * math.sin(t_ + 1.2), z + 0.01), (x + lp * math.cos(t_), y + lp * math.sin(t_), z + alz), (x + 0.01 * math.cos(t_ - 1.2), y + 0.01 * math.sin(t_ - 1.2), z + 0.01)]
                            C_ += [cfl * 0.95, cfl, cfl * 0.9]; F_.append((b0, b0 + 1, b0 + 2))
                    b0 = len(V_); V_ += [(x, y, z + 0.02)]; C_.append(np.array([0.9, 0.75, 0.15]))
        if V_: G.maglia_colori("ninfee", V_, F_, np.clip(np.array(C_), 0, 1) ** (1 / 2.2), 0.5, True, True)
        MIS["ninfee_foglie"] = nf
    if "foglie_galleggianti" in in_acqua:                                                      # foglie d'autunno: più fitte ai bordi e dietro i sassi
        V_, F_, C_ = [], [], []; tin = [lin(c) for c in ([0.75, 0.45, 0.12], [0.62, 0.3, 0.1], [0.8, 0.65, 0.2], [0.45, 0.3, 0.15])]
        nfo = int(rg.integers(*IA["foglie_n"]))
        for _ in range(nfo):
            p = punto_a_distanza(-LARGO, -0.02, 30)
            if p is None or (rg.random() < 0.6 and dist_pt(*p) < -0.6): continue
            x, y = p; l = rg.uniform(0.04, 0.09); a0 = rg.uniform(0, 6.3); z = zw(x, y) + 0.003; c = tin[int(rg.integers(len(tin)))] * rg.uniform(0.8, 1.1)
            u = np.array([math.cos(a0), math.sin(a0)]); v = np.array([-u[1], u[0]]); b0 = len(V_)
            for t_ in np.linspace(0, 1, 6):
                w = l * 0.32 * math.sin(math.pi * t_) ** 0.8
                for s in (-1, 1): q = np.array([x, y]) + u * l * (t_ - 0.5) + v * w * s; V_.append((q[0], q[1], z + 0.004 * math.sin(math.pi * t_))); C_.append(c)
            for k in range(5): F_ += [(b0 + 2 * k, b0 + 2 * k + 2, b0 + 2 * k + 3), (b0 + 2 * k, b0 + 2 * k + 3, b0 + 2 * k + 1)]
        if V_: G.maglia_colori("foglie", V_, F_, np.clip(np.array(C_), 0, 1) ** (1 / 2.2), 0.7, True, False)

    def uccello(nome, c, ang, oca, maschio, k):
        """Anatra o oca a metaball (corpo, petto, coda alzata, collo, testa, becco), colori per vertice dalla zona del corpo."""
        s = 1.65 if oca else 1.0; mb = bpy.data.metaballs.new(nome); mb.resolution = 0.008 * s; mb.render_resolution = 0.008 * s
        ob = bpy.data.objects.new(nome + "_mb", mb); bpy.context.scene.collection.objects.link(ob)
        def el(co, semi):                                                                   # semiassi in metri: in Blender la superficie sta a ~0,57 del raggio
            sx, sy, sz = semi if np.ndim(semi) else (semi, semi, semi)
            e = mb.elements.new(type="ELLIPSOID"); e.co = tuple(np.array(co) * s); e.radius = 1.0
            e.size_x, e.size_y, e.size_z = sx * s / 0.57, sy * s / 0.57, sz * s / 0.57
        hn = 0.2 if oca else 0.085                                                       # collo: corto e grosso nell'anatra, lungo nell'oca
        el((0, 0, 0), (0.15, 0.08, 0.058)); el((0.085, 0, -0.004), (0.07, 0.066, 0.056)); el((-0.15, 0, 0.032), (0.05, 0.026, 0.016))
        for sy in (-1, 1): el((-0.03, sy * 0.045, 0.03), (0.11, 0.03, 0.028))                     # ali chiuse sui fianchi
        for t_ in np.linspace(0, 1, 4): el((0.115 + 0.035 * t_, 0, 0.04 + hn * t_), (0.034 if not oca else 0.026))
        el((0.16, 0, 0.06 + hn), (0.05, 0.036, 0.04)); el((0.215, 0, 0.05 + hn), (0.04, 0.02, 0.009))
        dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg)); bpy.data.objects.remove(ob); bpy.data.metaballs.remove(mb)
        Vv = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get("co", Vv); Vv = Vv.reshape(-1, 3) / s
        x_, y_, z_ = Vv[:, 0], Vv[:, 1], Vv[:, 2]; rgn = np.random.default_rng(k)
        becco = (x_ > 0.195) & (z_ > 0.035 + hn) & (z_ < 0.068 + hn); testa = (x_ > 0.11) & (z_ > 0.03 + hn) & ~becco
        collo = (x_ > 0.08) & (z_ > 0.035) & ~testa & ~becco; coda = x_ < -0.14; sotto = z_ < -0.03
        ala = (np.abs(y_) > 0.04) & (z_ > 0.0) & (x_ < 0.06) & (x_ > -0.13)
        occhio = (np.abs(x_ - 0.185) < 0.008) & (np.abs(np.abs(y_) - 0.03) < 0.012) & (np.abs(z_ - (0.07 + hn)) < 0.008)
        piume = smooth(0.35, 0.9, np.sin(x_ * 115 + 3 * np.sin(y_ * 70)) * np.sin(y_ * 95 + z_ * 120))            # orli scuri delle penne a scaglie
        if oca:
            base = np.array([0.9, 0.9, 0.87]) if rgn.random() < 0.5 else np.array([0.58, 0.55, 0.5])
            C = np.tile(base, (len(Vv), 1)) * (1 - 0.12 * piume * (base[0] < 0.8))[:, None]; C[ala] *= 0.92; C[becco] = [0.92, 0.52, 0.16]
        elif maschio:                                                                          # germano reale maschio
            C = np.tile([0.64, 0.62, 0.58], (len(Vv), 1)) * (1 - 0.08 * np.sin(z_ * 900) ** 2)[:, None]
            C[testa | (collo & (z_ > 0.035 + hn * 0.45))] = [0.06, 0.28, 0.14]
            C[collo & (np.abs(z_ - (0.035 + hn * 0.42)) < 0.007)] = [0.93, 0.93, 0.9]
            C[(x_ > 0.04) & (z_ < 0.035 + hn * 0.38) & (z_ > -0.035) & ~testa & ~collo | (collo & (z_ < 0.035 + hn * 0.38))] = [0.4, 0.22, 0.13]
            C[ala] = [0.52, 0.47, 0.4]; spec = ala & (np.abs(y_) > 0.062) & (z_ > 0.012) & (z_ < 0.05); C[spec & (np.abs(x_ + 0.075) < 0.016)] = [0.13, 0.2, 0.52]; C[spec & (np.abs(np.abs(x_ + 0.075) - 0.019) < 0.004)] = [0.9, 0.9, 0.88]; C[coda] = [0.08, 0.08, 0.08]; C[becco] = [0.82, 0.74, 0.22]
        else:                                                                                  # femmina: bruno a scaglie, striscia scura sull'occhio, specchio blu sull'ala
            C = np.tile([0.55, 0.42, 0.27], (len(Vv), 1)) * (1 - 0.4 * piume)[:, None]
            C[testa] = np.array([0.6, 0.5, 0.36]) * (1 - 0.15 * piume[testa])[:, None]
            C[testa & (np.abs(z_ - (0.07 + hn)) < 0.006)] = [0.25, 0.18, 0.12]
            spec = ala & (np.abs(y_) > 0.062) & (z_ > 0.012) & (z_ < 0.05)                  # specchio solo sul fianco dell'ala chiusa, orlato di bianco
            C[spec & (np.abs(x_ + 0.075) < 0.016)] = [0.13, 0.2, 0.52]; C[spec & (np.abs(np.abs(x_ + 0.075) - 0.019) < 0.004)] = [0.9, 0.9, 0.88]; C[becco] = [0.72, 0.48, 0.2]
        C[occhio] = [0.03, 0.03, 0.03]; C[sotto & ~becco] *= 0.88
        V2 = Vv * s; R2 = np.array([[math.cos(ang), -math.sin(ang), 0], [math.sin(ang), math.cos(ang), 0], [0, 0, 1]]); V2 = V2 @ R2.T + np.array(c)
        F2 = np.array([list(p.vertices) for p in me.polygons], dtype=object); bpy.data.meshes.remove(me)
        tri = []
        for f in F2:
            for q in range(1, len(f) - 1): tri.append((f[0], f[q], f[q + 1]))
        return G.maglia_colori(nome, V2, tri, np.clip(C, 0, 1), 0.6, False, True)
    def oca_vera(nome, c, ang, posa, k):
        """Oca dal generatore degli animali (stesso modello del cortile): accovacciata sull'acqua sembra a nuoto."""
        try:
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import animale
            og = animale.costruisci("oca", c, math.degrees(ang), int(k), {"posa": posa})
            og[0].name = nome; return True
        except Exception as e:
            R.avvisi.append(f"oca dal generatore degli animali non riuscita ({type(e).__name__}: {e}): fatta a metaball"); return False
    if "anatre_o_oche" in in_acqua:
        oca = (_sc["uccelli"] == "oca") if "uccelli" in _sc else rg.random() < 0.3; na = int(rg.integers(*IA["anatre_n"])); p0 = punto_a_distanza(-LARGO, -0.6, 200); ang0 = rg.uniform(0, 6.3); fatti = 0
        for j in range(na):
            if p0 is None: break
            x, y = p0[0] + rg.normal(0, 0.6), p0[1] + rg.normal(0, 0.6)
            if dist_pt(x, y) > -0.25: continue
            if not (oca and oca_vera(f"oca{j}", (x, y, zw(x, y) - 0.11), ang0 + rg.normal(0, 0.5), "accovacciata", SEME + 1400 + j)):
                uccello(f"{'oca' if oca else 'anatra'}{j}", (x, y, zw(x, y) - 0.02), ang0 + rg.normal(0, 0.5), oca, rg.random() < 0.5, SEME + 1400 + j)
            fatti += 1
        if rg.random() < 0.5:                                                                  # una sulla riva, a riposo
            p = punto_a_distanza(0.3, 1.2, 100)
            if p and oca and oca_vera("oca_riva", (p[0], p[1], quota(*p)), rg.uniform(0, 6.3), str(rg.choice(["in_piedi", "pascolo", "allerta"])), SEME + 1450): fatti += 1
            elif p: uccello(f"{'oca' if oca else 'anatra'}_riva", (p[0], p[1], quota(*p) + 0.06 * (1.65 if oca else 1)), rg.uniform(0, 6.3), oca, False, SEME + 1450); fatti += 1
        MIS["uccelli"] = {"specie": "oca" if oca else "anatra", "n": fatti}
    if "nebbia_sull_acqua" in in_acqua:                                                        # nebbia: veli a strati bassi sull'acqua, trasparenti a chiazze
        for k in range(3):
            du = 0.12; Xn, Yn = np.meshgrid(np.arange(-LX / 2, LX / 2 + du / 2, du), np.arange(-LY / 2, LY / 2 + du / 2, du), indexing="ij")
            a = np.clip(0.045 * smooth(0.1, 0.95, vrum(Xn.shape, 30 - 4 * k, SEME + 1500 + k)) * smooth(2.5, -0.5, dist_griglia(Xn, Yn)) * (1 - k * 0.2), 0, 1)
            me = bpy.data.meshes.new(f"nebbia{k}"); nu, nv_ = Xn.shape; idx = np.arange(nu * nv_).reshape(nu, nv_)
            q = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
            Pn = np.stack([Xn, Yn, np.full(Xn.shape, ZW0 + 0.15 + 0.22 * k) + 0.05 * vrum(Xn.shape, 6, SEME + 1510 + k)], -1).reshape(-1, 3)
            me.vertices.add(len(Pn)); me.vertices.foreach_set("co", Pn.astype(np.float32).ravel()); me.loops.add(q.size); me.loops.foreach_set("vertex_index", q.ravel())
            me.polygons.add(len(q)); me.polygons.foreach_set("loop_start", np.arange(0, q.size, 4)); me.polygons.foreach_set("loop_total", np.full(len(q), 4)); me.update()
            at = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT"); C = np.concatenate([np.full((len(Pn), 3), 0.85), a.reshape(-1, 1)], 1); at.data.foreach_set("color", C.astype(np.float32).ravel())
            mt = bpy.data.materials.new(f"nebbia{k}"); mt.use_nodes = True; nt = mt.node_tree; p = nt.nodes["Principled BSDF"]; p.inputs["Roughness"].default_value = 1.0
            at_ = nt.nodes.new("ShaderNodeVertexColor"); at_.layer_name = "Col"; nt.links.new(at_.outputs["Color"], p.inputs["Base Color"]); nt.links.new(at_.outputs["Alpha"], p.inputs["Alpha"])
            for k_, v_ in (("surface_render_method", "BLENDED"), ("blend_method", "BLEND")):
                try: setattr(mt, k_, v_)
                except Exception: pass
            mt.use_backface_culling = False; me.materials.append(mt); o = bpy.data.objects.new(f"nebbia{k}", me); bpy.context.scene.collection.objects.link(o)

    # ---------------------------------------------------------------- opere
    def lato_canale(y, s): return float(xc(y) + s * hw(y))
    if "passerella_o_pietre_di_guado" in opere:
        y0 = rg.uniform(-LY * 0.3, LY * 0.3)
        if (PROF < 0.4 or tipo == "palude") and not OPERA_SP and CANALE:                        # pietre del guado (22e3c4e6)
            posti = []; x = lato_canale(y0, -1) - 0.2; j = 0
            while x < lato_canale(y0, 1) + 0.2:
                Lp = U01(OP["pietre_di_guado"]["pietra_m"]); zt = zw(x, y0) + rg.uniform(0.06, 0.14); zq = quota(x, y0); ca = float(np.clip((zt - zq + 0.1) / (0.9 * Lp), 0.35, 0.95))
                posti.append(((x, y0 + 0.12 * math.sin(j * 1.3), zt - 0.9 * ca * Lp * 0.75), Lp, rg.uniform(0, 6.3), (rg.uniform(0.7, 0.95), ca), 0.0, rg.integers(4, 10)))
                x += U01(OP["pietre_di_guado"]["passo_m"]); j += 1
            G.sassi_uniti("pietre_del_guado", posti, SEME + 1600, PI, ETA, 0.4, bagnato_sotto=ZW0, suddivisioni=3); MIS["guado_pietre"] = len(posti)
        elif tipo == "palude":                                                                  # passerella di tavole sui paletti fra le pozze
            wv = U01(OP["passerella"]["larga_m"]); x0, x1 = -LX / 2 + 1, LX / 2 - 1; zt = ZW0 + 0.35
            for j, x in enumerate(np.arange(x0, x1, 1.6)):
                for s in (-1, 1): trave(f"paletto{j}_{s}", (x, y0 + s * wv / 2, quota(x, y0) - 0.5), (x, y0 + s * wv / 2, zt - 0.06), 0.09, 0.09, 1610 + 2 * j + (s > 0), rotondo=True, marcio=0.4)
                trave(f"traversa{j}", (x, y0 - wv / 2 - 0.08, zt - 0.08), (x, y0 + wv / 2 + 0.08, zt - 0.08), 0.08, 0.06, 1650 + j)
            for q in range(2 if wv < 0.7 else 3):
                yy = y0 - wv / 2 + wv * (q + 0.5) / (2 if wv < 0.7 else 3)
                trave(f"tavola{q}", (x0 - 0.2, yy, zt - 0.025), (x1 + 0.2, yy + rg.normal(0, 0.02), zt - 0.025), wv / (2 if wv < 0.7 else 3) - 0.015, 0.05, 1670 + q, marcio=0.3)
        else:                                                                                  # passerella di tavole fra le sponde
            wv = U01(OP["passerella"]["larga_m"]); xa = lato_canale(y0, -1) - 0.6 if CANALE else -BX - 0.6; xb = lato_canale(y0, 1) + 0.6 if CANALE else BX + 0.6
            zt = 0.12
            for s in (-1, 1): trave(f"soglia{s}", (xa if s < 0 else xb, y0 - wv / 2 - 0.2, 0.02), (xa if s < 0 else xb, y0 + wv / 2 + 0.2, 0.02), 0.16, 0.16, 1680 + s, rotondo=True, marcio=0.4)
            if wv < 0.75 and rg.random() < 0.35:                                               # la più povera: due assi lunghe appoggiate sulle soglie
                for q in range(2):
                    yy = y0 - wv / 2 + wv * (q + 0.5) / 2
                    trave(f"asse{q}", (xa - 0.1, yy, zt - 0.04), (xb + 0.1, yy + rg.normal(0, 0.02), zt - 0.04 + rg.normal(0, 0.01)), wv / 2 - 0.01, 0.07, 1690 + q, marcio=0.3)
                MIS["passerella"] = "due assi sulle soglie"
            else:                                                                              # due tronchi da sponda a sponda, traversine chiodate di larghezza diversa, a volte un corrimano
                ds = rg.uniform(0.13, 0.2)
                for q, sy in enumerate((-1, 1)):
                    yy = y0 + sy * wv * 0.33
                    trave(f"longherone{q}", (xa - 0.25, yy, zt - 0.03 - ds / 2), (xb + 0.25, yy + rg.normal(0, 0.03), zt - 0.03 - ds / 2 + rg.normal(0, 0.015)), ds, ds, 1691 + q, rotondo=True, marcio=0.35, bagnato=0.3)
                x = xa - 0.2; q = 0
                while x < xb + 0.2:
                    lt = rg.uniform(0.16, 0.28); sk = rg.normal(0, 0.03); lg = wv + rg.uniform(-0.06, 0.1)
                    trave(f"traversina{q}", (x + lt / 2 + sk, y0 - lg / 2, zt - 0.02 + rg.normal(0, 0.006)), (x + lt / 2 - sk, y0 + lg / 2 + rg.normal(0, 0.03), zt - 0.02 + rg.normal(0, 0.006)),
                          lt, 0.04, 1720 + q, marcio=rg.uniform(0.2, 0.55), su=(0, 0, 1))
                    x += lt + rg.uniform(0.01, 0.035); q += 1
                if rg.random() < 0.45:                                                         # corrimano da un lato: due paletti piantati sulle sponde e una pertica
                    sy = 1 if rg.random() < 0.5 else -1; yr = y0 + sy * (wv / 2 + 0.06)
                    for s_, xp in ((-1, xa + 0.05), (1, xb - 0.05)):
                        trave(f"corrimano_palo{s_}", (xp, yr, quota(xp, yr) - 0.4), (xp + rg.normal(0, 0.03), yr, zt + 0.95), 0.08, 0.08, 1760 + s_, rotondo=True, marcio=0.3)
                    trave("corrimano", (xa - 0.05, yr, zt + 0.9), (xb + 0.05, yr, zt + 0.9 + rg.normal(0, 0.04)), 0.06, 0.06, 1765, rotondo=True, marcio=0.2)
                MIS["passerella"] = f"due tronchi Ø {ds:.2f} m e {q} traversine" + (" · corrimano" if "corrimano" in str(bpy.data.objects.keys()) else "")
        OCC.append((xc(y0) if CANALE else 0, y0, LARGO / 2 + 0.8))
    if "chiusa_o_paratoia" in opere:                                                           # paratoia: due pali scanalati, traversa, tavola, cremagliera e verricello (1e6405c5)
        if CANALE: y0 = rg.uniform(-LY * 0.15, LY * 0.15); x0 = float(xc(y0)); wl = 2 * float(hw(y0)) + 0.1
        else: y0 = (BY if (tipo == "lavatoio_o_abbeveratoio" or PESCHIERA) else LARGO * ALL / 2 * 0.9) - 0.05; x0 = 0.0; wl = U01(OP["paratoia"]["luce_m"])
        ps = U01(OP["paratoia"]["pali_sezione_m"]); zb = quota(x0, y0) - 0.25; zt = 0.55; alza = rg.uniform(0.1, 0.4)
        for s in (-1, 1):
            xp = x0 + s * (wl / 2 + ps / 2)
            trave(f"paratoia_palo{s}", (xp, y0, zb - 0.3), (xp, y0, zt + 0.35), ps, ps, 1700 + s, marcio=0.3, bagnato=0.5)
            trave(f"paratoia_rinfianco{s}", (xp + s * 0.25, y0 - 0.3, quota(xp + s * 0.3, y0 - 0.3) - 0.1), (xp, y0 - 0.02, zt), 0.1, 0.12, 1705 + s, su=(1, 0, 0))
        trave("paratoia_traversa", (x0 - wl / 2 - ps - 0.1, y0, zt + 0.42), (x0 + wl / 2 + ps + 0.1, y0, zt + 0.42), 0.2, 0.18, 1710)
        zt_tav = zw(x0, y0) + 0.12 + alza
        for q in range(int((zt_tav - zb) / 0.2) + 1):                                         # tavole orizzontali della paratoia, chiodate a due listelli
            z = zb + q * 0.2 + 0.1; trave(f"paratoia_tavola{q}", (x0 - wl / 2 - 0.04, y0, z + alza), (x0 + wl / 2 + 0.04, y0, z + alza), 0.06, 0.19, 1720 + q, marcio=0.4, bagnato=0.7, su=(0, 1, 0))
        for s in (-0.25, 0.25): trave(f"paratoia_listello{s}", (x0 + s * wl, y0 - 0.04, zb + alza), (x0 + s * wl, y0 - 0.04, zt_tav + 0.1), 0.08, 0.04, 1740 + int(s * 8), su=(0, 1, 0))
        G.tubo("cremagliera", [(x0, y0 - 0.05, zt_tav + 0.05), (x0, y0 - 0.05, zt + 0.9)], 0.022, None, materiale=FERRO_M, lati=4)   # asta di ferro dentata
        for q in range(int((zt + 0.9 - zt_tav) / 0.04)):
            z = zt_tav + 0.07 + q * 0.04; G.tubo(f"dente{q}", [(x0 - 0.024, y0 - 0.072, z), (x0 + 0.024, y0 - 0.072, z)], 0.008, None, materiale=FERRO_M, lati=4)
        G.tubo("verricello", [(x0 - 0.35, y0 - 0.16, zt + 0.62), (x0 + 0.35, y0 - 0.16, zt + 0.62)], 0.035, None, materiale=FERRO_M, lati=10)
        G.tubo("manovella", [(x0 + 0.35, y0 - 0.16, zt + 0.62), (x0 + 0.42, y0 - 0.16, zt + 0.62), (x0 + 0.42, y0 - 0.16 - 0.25, zt + 0.62), (x0 + 0.42, y0 - 0.16 - 0.25, zt + 0.5)], 0.014, None, materiale=FERRO_M, lati=6)
        OCC.append((x0, y0, wl / 2 + 0.6)); MIS["paratoia_luce_m"] = round(wl, 2)
    if "pietre_per_lavare" in opere:                                                           # lastre inclinate verso l'acqua, panni stesi sui sassi
        if tipo == "lavatoio_o_abbeveratoio": posti_l = [(s * (BX + 0.25), y, -s, 0) for s in (-1, 1) for y in np.arange(-BY + 0.5, BY - 0.4, 0.8)]
        elif CANALE:
            s = rg.choice([-1, 1]); y_ = rg.uniform(-LY * 0.3, LY * 0.3); posti_l = [(lato_canale(y, s) + s * 0.25, y, -s, 0) for y in np.arange(y_, y_ + 0.8 * int(rg.integers(3, 6)), 0.8)]
        else:
            th0 = rg.uniform(0, 6.3); posti_l = []
            for k in range(int(rg.integers(3, 5))):
                th = th0 + k * 0.22; r = (r_stagno(th) if not PESCHIERA else BX) + 0.2; posti_l.append((r * math.cos(th), r * math.sin(th) * ALL, -math.cos(th), -math.sin(th)))
        for j, (x, y, nx, ny) in enumerate(posti_l):
            if tipo == "lavatoio_o_abbeveratoio": continue                                    # nel lavatoio le lastre inclinate sono la copertina del muro
            n = np.array([nx, ny]); n = n / (np.linalg.norm(n) + 1e-9); inc = math.radians(U01(OP["lavare"]["inclinazione_gradi"]))
            blocco(f"lavare{j}", (x, y, zw(x, y) + 0.08), U01(OP["lavare"]["lastra_m"]), 0.5, 0.1, 1800 + j, ang=math.atan2(n[1], n[0]) + math.pi / 2, raggio=0.02, chips=2,
                   su=(n[0] * math.sin(inc), n[1] * math.sin(inc), math.cos(inc)))
            OCC.append((x, y, 0.5))
        for j in range(int(rg.integers(2, 4))):                                                # panni lasciati ad asciugare sull'erba
            p = punto_a_distanza(0.6, 2.5, 100)
            if p is None: continue
            du = 0.01; Up, Vp = np.meshgrid(np.arange(0, rg.uniform(0.5, 0.9), du), np.arange(0, rg.uniform(0.4, 0.7), du), indexing="ij")
            tinta = lin(np.array([[0.85, 0.82, 0.74], [0.55, 0.6, 0.75], [0.7, 0.45, 0.35], [0.8, 0.78, 0.66]][int(rg.integers(4))]))
            colp = tinta * (0.85 + 0.15 * vrum(Up.shape, 4, SEME + 1810 + j))[..., None] * (1 - 0.15 * smooth(0.0, 0.02, np.minimum(Up, Vp)) * 0)[..., None]
            pieghe = 0.025 * np.sin(Up * rg.uniform(9, 15) + 3 * vrum(Up.shape, 12, SEME + 1820 + j)) * smooth(0, 0.08, Vp)
            zq = quota(*p) + 0.025; a0 = rg.uniform(0, 6.3); ca, sa = math.cos(a0), math.sin(a0)
            posa = lambda U_, V_, d, p=p, zq=zq, ca=ca, sa=sa, pg=pieghe: np.stack([p[0] + ca * U_ - sa * V_, p[1] + sa * U_ + ca * V_, zq + np.maximum(pg, 0) + d], -1)
            lastra(f"panno{j}", Up, Vp, 0 * Up, colp, posa, 0.6, ruvido=0.95)
    if "nassa_o_rete_da_pesca" in opere:                                                       # nasse di vimini a cono legate a un palo, mezze in acqua
        cv = np.clip(lin(TI["vimini"]), 0, 1)
        for j in range(int(rg.integers(1, 3))):
            p = punto_a_distanza(-0.9, -0.2, 200)
            if p is None: continue
            x, y = p; Ln = U01(OP["nassa"]["lunga_m"]); Rb = U01(OP["nassa"]["bocca_d_m"]) / 2; a0 = rg.uniform(0, 6.3); u = np.array([math.cos(a0), math.sin(a0), -0.12]); u /= np.linalg.norm(u)
            v = np.cross(u, [0, 0, 1]); v /= np.linalg.norm(v); w = np.cross(v, u); c0 = np.array([x, y, zw(x, y) - Rb * 0.3])
            for k in range(14):                                                                # stecche lungo il cono
                t_ = 2 * math.pi * k / 14; pts = [c0 + u * Ln * s + (v * math.cos(t_) + w * math.sin(t_)) * Rb * (1 - s) ** 0.7 for s in np.linspace(0, 1, 12)]
                G.tubo(f"nassa{j}_stecca{k}", [tuple(q) for q in pts], 0.004, cv ** (1 / 2.2) * 0.8, lati=4)
            for s in np.linspace(0.0, 0.9, 9):                                                  # cerchi di vimini intrecciati
                r = Rb * (1 - s) ** 0.7; pts = [c0 + u * Ln * s + (v * math.cos(t_) + w * math.sin(t_)) * r for t_ in np.linspace(0, 2 * math.pi, 28)]
                G.tubo(f"nassa{j}_cerchio{int(s * 10)}", [tuple(q) for q in pts], 0.006 if s in (0.0,) else 0.0045, cv ** (1 / 2.2), lati=5)
            for k in range(10):                                                                # imbuto interno della bocca
                t_ = 2 * math.pi * k / 10; pts = [c0 + (v * math.cos(t_) + w * math.sin(t_)) * Rb * (1 - 0.8 * s) + u * Ln * 0.3 * s for s in np.linspace(0, 1, 6)]
                G.tubo(f"nassa{j}_imbuto{k}", [tuple(q) for q in pts], 0.0035, cv ** (1 / 2.2) * 0.7, lati=4)
            pp = c0 + u * Ln + np.array([0.0, 0.0, 0.0]); trave(f"nassa{j}_palo", (pp[0], pp[1], quota(pp[0], pp[1]) - 0.4), (pp[0], pp[1], zw(x, y) + 0.7), 0.06, 0.06, 1850 + j, rotondo=True, marcio=0.4)
            G.tubo(f"nassa{j}_corda", [tuple(c0 + u * Ln * 0.95), (pp[0], pp[1], zw(x, y) + 0.55)], 0.005, np.array([0.55, 0.48, 0.35]), lati=5)
            OCC.append((x, y, Ln))
    if "pontile_o_approdo" in opere:                                                           # pontile di tavole su pali, con la barca legata (barca.py)
        if CANALE: s = rg.choice([-1, 1]); y0 = rg.uniform(-LY * 0.25, LY * 0.25); xe = lato_canale(y0, s); nrm = np.array([-s, 0.0])
        else:
            th = rg.uniform(0, 6.3); r = r_stagno(th) if not PESCHIERA else BX; xe, y0 = r * math.cos(th), r * math.sin(th) * ALL; nrm = -np.array([math.cos(th), math.sin(th)])
        Lp = min(U01(OP["pontile"]["lungo_m"]), LARGO * 0.45); Wp = U01(OP["pontile"]["largo_m"]); zt = 0.15; tg = np.array([-nrm[1], nrm[0]])
        a = np.array([xe, y0]) - nrm * 0.8; b = np.array([xe, y0]) + nrm * Lp
        for j, t_ in enumerate(np.linspace(0, 1, max(int((Lp + 0.8) / 1.3), 2) + 1)):
            q = a + (b - a) * t_
            for s2 in (-1, 1):
                pq = q + tg * s2 * (Wp / 2 - 0.06); trave(f"pontile_palo{j}_{s2}", (pq[0], pq[1], quota(*pq) - 0.6), (pq[0], pq[1], zt - 0.12), 0.14, 0.14, 1900 + 2 * j + (s2 > 0), rotondo=True, marcio=0.4, bagnato=0.6)
            c1 = q - tg * (Wp / 2 + 0.05); c2 = q + tg * (Wp / 2 + 0.05); trave(f"pontile_traversa{j}", (c1[0], c1[1], zt - 0.12), (c2[0], c2[1], zt - 0.12), 0.12, 0.1, 1950 + j)
        for s2 in (-1, 1):
            c1 = a + tg * s2 * (Wp / 2 - 0.06); c2 = b + tg * s2 * (Wp / 2 - 0.06); trave(f"pontile_corrente{s2}", (c1[0], c1[1], zt - 0.065), (c2[0], c2[1], zt - 0.065), 0.08, 0.1, 1980 + s2)
        for k, t_ in enumerate(np.arange(0.0, 1.0, 0.2 / np.linalg.norm(b - a))):              # tavole di traverso, una che manca a volte
            if rg.random() < 0.04: continue
            q = a + (b - a) * t_; c1 = q - tg * (Wp / 2 + rg.uniform(0, 0.04)); c2 = q + tg * (Wp / 2 + rg.uniform(0, 0.04))
            trave(f"pontile_tavola{k}", (c1[0], c1[1], zt - 0.015), (c2[0], c2[1], zt - 0.015 + rg.normal(0, 0.004)), 0.18, 0.035, 2000 + k, marcio=0.25, su=(0, 0, 1))
        import subprocess, tempfile
        out = tempfile.mkdtemp(prefix="barca_acqua_")
        for prova in range(4):                                                                 # la barca della catena: se un seme non riesce si prova il seguente
            sb = SEME * 3 + 1 + prova
            fam_ = ["barchino_a_fondo_piatto", "piroga_monossile"] if (FERMO or tipo == "palude") else ["barchino_a_fondo_piatto", "barca_a_fasciame_sovrapposto", "barca_a_fasciame_a_paro"] + (["chiatta_o_traghetto"] if tipo == "fiume" else [])
            sc_b = {"famiglia": fam_[int(rg.integers(len(fam_)))], "propulsione": "pertica" if (FERMO and rg.random() < 0.4) else "remi", "uso": "pesca" if rg.random() < 0.7 else "traghetto",
                    "posizione": "in_acqua_ormeggiata", "carico": str(rg.choice(["vuota", "reti_e_ceste", "reti_e_ceste"]))}
            if sc_b["famiglia"] == "chiatta_o_traghetto": sc_b["uso"] = "traghetto"; sc_b["propulsione"] = "pertica"
            r_ = subprocess.run([sys.executable, os.path.join(QUI, "barca.py"), str(sb), out], capture_output=True, text=True, timeout=900,
                                env=dict(os.environ, SCHEDE=json.dumps(sc_b), CONTESTO="{}"))   # barca da villaggio: niente vele né navi da carico su uno stagno
            bl = glob.glob(os.path.join(out, "**", "*.blend"), recursive=True)
            if bl: break
        if bl:
            via_b = ("terreno", "pavimento", "suolo", "acqua", "palo", "impronta_palo", "tavolato", "corrente", "edera", "fune_ormeggio")   # l'approdo della barca lo fa già il pontile
            with bpy.data.libraries.load(bl[0]) as (src, dst): dst.objects = [n_ for n_ in src.objects if not n_.lower().startswith(via_b)]
            cb = b - nrm * Lp * 0.45 + tg * (Wp / 2 + 0.9); angb = math.atan2(nrm[1], nrm[0]) + math.pi / 2
            for o in dst.objects:
                if o is None: continue
                bpy.context.scene.collection.objects.link(o)
                o.matrix_world = mathutils.Matrix.Translation((cb[0], cb[1], zw(cb[0], cb[1]))) @ mathutils.Matrix.Rotation(angb, 4, "Z") @ o.matrix_world
            ob_ = [o for o in dst.objects if o is not None and o.type == "MESH"]               # la barca accosta al pontile senza entrarci: si scosta di fianco finché non tocca
            if ob_:
                bpy.context.view_layer.update()
                Pb = []
                for o in ob_:
                    n_ = len(o.data.vertices)
                    if not n_: continue
                    co = np.zeros(n_ * 3); o.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3)[::7]
                    M_ = np.array(o.matrix_world); Pb.append((co @ M_[:3, :3].T + M_[:3, 3])[:, :2])
                Pb = np.concatenate(Pb)
                sd = (Pb - a) @ tg; al = (Pb - a) @ nrm; Lr = float((b - a) @ nrm)
                sopra = (al > -0.1) & (al < Lr + 0.1)
                if sopra.any():
                    spost = max(0.0, Wp / 2 + 0.1 - float(sd[sopra].min()))
                    for o in dst.objects:
                        if o is not None and o.parent is None: o.location = (o.location[0] + tg[0] * spost, o.location[1] + tg[1] * spost, o.location[2])
            MIS["barca"] = "barca.py seme %d · %s" % (sb, " · ".join(str(v).replace("_", " ") for v in sc_b.values()))
        else: R.avvisi.append("barca non riuscita: " + (r_.stderr or r_.stdout)[-200:])
        OCC.append((float(b[0]), float(b[1]), Lp))
        SGOMBRA.append((a - tg * 0.25 - nrm * 0.2, b + nrm * 0.3 + tg * (Wp / 2 + 2.0), tg, nrm, Wp / 2 + 0.25))   # pontile e posto della barca: niente canne che li attraversano
    if "case_o_mulino" in riva and tipo in ("ruscello", "fiume", "gora_del_mulino"):             # il mulino vero (mulino.py), con la ruota nell'acqua
        import subprocess, tempfile
        out = tempfile.mkdtemp(prefix="mulino_acqua_"); sx = rg.choice([-1, 1])
        env = dict(os.environ, SCHEDE=json.dumps({"tipo": "ruota_per_di_sotto", "posizione_ruota": "sul_fianco"}), CONTESTO="{}")
        r_ = subprocess.run([sys.executable, os.path.join(QUI, "mulino.py"), str(SEME * 11 + 5), out], env=env, capture_output=True, text=True, timeout=1200)
        if "MULINO OK" in r_.stdout:
            inf = json.load(open(os.path.join(out, "mulino.json"), encoding="utf-8")); ru = inf["ruota"]; cz = ru["centro"][2] - ru["diametro"] / 2; yg = ru["centro"][1]
            yc = -ru["centro"][0] if sx > 0 else ru["centro"][0]; ywheel = 0.0
            dz = max(min(zw(lato_canale(0, sx), 0) - 0.1 - cz, 0.0), -0.35)
            ang = sx * math.pi / 2; ox = lato_canale(0, sx) + sx * (yg - 0.35)
            with bpy.data.libraries.load(os.path.join(out, "mulino.blend")) as (src, dst):
                dst.objects = [n_ for n_ in src.objects if n_.split("_")[0] not in ("acqua", "albero0", "albero1", "albero2", "terreno", "sponda-1", "sponda1") and not n_.startswith("acqua")]
            for o in dst.objects:
                if o is None: continue
                bpy.context.scene.collection.objects.link(o)
                o.matrix_world = mathutils.Matrix.Translation((ox, yc, dz)) @ mathutils.Matrix.Rotation(ang, 4, "Z") @ o.matrix_world
            MIS["mulino"] = {"ingombro_m": inf.get("ingombro_m"), "ruota_diametro": ru["diametro"], "affondato_m": round(-dz, 2)}
            OCC.append((ox + sx * 3, 0.0, 7.0))
        else: R.avvisi.append("mulino non riuscito: " + (r_.stderr or r_.stdout)[-200:])
    if "salici_e_ontani" in riva:                                                              # salice (e un pioppo nei fiumi) dal generatore degli alberi
        import subprocess, tempfile
        stg_a = {"primavera": "primavera_foglie_nuove_o_fiori", "autunno": "autunno_foglie_colorate", "inverno": "inverno_spoglio"}.get(STG, "estate_piena_chioma")
        specie = [("salice", "giovane")] + ([("pioppo", "giovane")] if tipo == "fiume" and rg.random() < 0.6 else [])
        for k, (sp_, eta_) in enumerate(specie):
            p = None
            for d0, d1, lib in ((0.6, 2.5, 2.5), (0.4, 4.0, 1.8), (0.3, 6.0, 1.2)):              # prima vicino all'acqua e lontano da tutto, poi si allarga
                for _ in range(40):
                    q_ = punto_a_distanza(max(RUN, 0.3) + d0, max(RUN, 0.3) + d1, 60)
                    if q_ is not None and libero(q_[0], q_[1], lib): p = q_; break
                if p is not None: break
            if p is None: R.avvisi.append(f"{sp_}: nessun posto libero sulla riva"); continue
            out = tempfile.mkdtemp(prefix="albero_acqua_")
            env = dict(os.environ, SCHEDE=json.dumps({"specie": sp_, "età": eta_, "portamento": "isolato", "al_piede": "erba", "stagione": stg_a}), CONTESTO="{}")
            r_ = subprocess.run([sys.executable, os.path.join(QUI, "albero.py"), str(SEME * 7 + 3 + k), out], env=env, capture_output=True, text=True, timeout=900)
            if "ALBERO OK" in r_.stdout:
                with bpy.data.libraries.load(os.path.join(out, "albero.blend")) as (src, dst): dst.objects = [n_ for n_ in src.objects if n_ not in ("erba", "terra")]
                for o in dst.objects:
                    if o is None: continue
                    bpy.context.scene.collection.objects.link(o); o.location = (o.location[0] + p[0], o.location[1] + p[1], o.location[2] + quota(*p) - 0.02)
                OCC.append((p[0], p[1], 2.5)); MIS.setdefault("alberi", []).append({"specie": sp_, "ingombro_m": json.load(open(os.path.join(out, "albero.json"), encoding="utf-8"))["ingombro_m"]})
            else: R.avvisi.append(f"{sp_} non riuscito: " + (r_.stderr or r_.stdout)[-200:])

    if SGOMBRA:                                                                                # le piante cresciute prima delle opere si tolgono dove poi stanno pontile e barca
        import bmesh
        def dentro(P):
            ok = np.zeros(len(P), bool)
            for a_, b_, tg_, nrm_, mezza in SGOMBRA:
                d_ = P[:, :2] - a_; along = d_ @ nrm_; Lr = float((b_ - a_) @ nrm_); side = d_ @ tg_
                ok |= (along > -0.2) & (along < Lr + 0.2) & (side > -mezza) & (side < float((b_ - a_) @ tg_) + 0.2)
            return ok
        for o_ in list(bpy.data.objects):
            if o_.type != "MESH" or not o_.name.startswith(("canne", "tifa", "carici", "erba_riva", "giunchi")): continue
            V_ = np.array([(o_.matrix_world @ v.co)[:] for v in o_.data.vertices])
            if not len(V_): continue
            if o_.name.startswith("tifa"):
                if dentro(V_[[int(np.argmin(V_[:, 2]))]])[0]: bpy.data.objects.remove(o_)
                continue
            via = dentro(V_)
            if via.any():
                bm = bmesh.new(); bm.from_mesh(o_.data); bm.verts.ensure_lookup_table()
                # si toglie il ciuffo intero: ogni pezzo connesso con la base dentro l'area
                isole = []; vis = set()
                for v in bm.verts:
                    if v.index in vis: continue
                    st = [v]; isl = []; vis.add(v.index)
                    while st:
                        x = st.pop(); isl.append(x)
                        for e in x.link_edges:
                            w = e.other_vert(x)
                            if w.index not in vis: vis.add(w.index); st.append(w)
                    isole.append(isl)
                togli = [v for isl in isole if dentro(np.array([V_[min(isl, key=lambda q: V_[q.index][2]).index]]))[0] for v in isl]
                bmesh.ops.delete(bm, geom=togli, context="VERTS"); bm.to_mesh(o_.data); bm.free()
    # ---------------------------------------------------------------- registro
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "acqua.blend"))
    NC = REG["variabili"].get("non_costruibili", {}); GR = REG["variabili"]["gruppi"]
    def voce(nome, valore):
        return {"variabile": GR[nome], "valore": valore, "stato": "costruito", "valori_non_costruibili": NC.get(nome, [])}
    if "salici_e_ontani" in riva and not MIS.get("alberi"): R.avvisi.append("salici e ontani chiesti ma nessun albero fatto")
    R.registro["variabili"] = {k: voce(k, v) for k, v in (("tipo", tipo), ("corso", corso), ("sponda", sponda), ("opere", opere or ["nessuna"]),
                               ("in_acqua", in_acqua), ("riva", riva or ["niente"]), ("fondo", fondo))}
    R.registro["misure"] = MIS
    from mathutils import Vector
    lo_ = np.array([1e9] * 3); hi_ = -lo_
    for o in bpy.context.scene.objects:
        if o.type != "MESH" or o.name.startswith(("nebbia",)): continue
        bb = np.array([o.matrix_world @ Vector(c) for c in o.bound_box]); lo_ = np.minimum(lo_, bb.min(0)); hi_ = np.maximum(hi_, bb.max(0))
    ing = [float(hi_[0] - lo_[0]), float(hi_[1] - lo_[1]), float(hi_[2] - lo_[2])]
    t_ = lambda x: str(x).replace("_", " ")
    righe = [f"{t_(tipo)} · largo {LARGO:.1f} m, fondo {PROF:.2f} m" + (f" · vasca {LUNGO:.1f} m" if LUNGO else ""),
             " · ".join([t_(corso), "sponda " + t_(sponda), "fondo di " + t_(fondo)]),
             ", ".join(t_(x) for x in opere) or "nessuna opera",
             ", ".join(t_(x) for x in in_acqua + riva) + f" · {STG}"]
    json.dump({"seme": SEME, "tipo": tipo, "regole": R.registro, "avvisi": list(R.avvisi), "righe_pezzo": righe, "ingombro_m": [round(x, 3) for x in ing]},
              open(os.path.join(OUT, "acqua.json"), "w"), indent=1, ensure_ascii=False)
    print("ACQUA OK", tipo, corso, sponda, opere, in_acqua, riva, fondo, [round(x, 1) for x in ing])
