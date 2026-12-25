# Forgia del fabbro col suo mantice (impianto dei mestieri, villaggio medievale, 25/12).
# Uso a sé:  python3 forgia.py SEME CARTELLA      (SCHEDE='{"focolare":"rialzato_in_muratura","mantice":"a_due_camere_grande","lusso":0.3}')
#   -> CARTELLA/forgia.blend + forgia.json (registro: scelte, misure, variabili con stato, righe dell'etichetta, aggancio)
# Struttura minima nel codice: focolare (rialzato, a terra, in cassa, su arco), fuoco, mantice con il suo ugello che
# entra nel fuoco, azionamento, cappa e canna, tinozza, carbone, attrezzi. Frequenze, «sposta», misure e coerenze dalla
# scheda ricerca-reale/schede-variabili/forgia.json; tinte in regole/materiali/tinte/forgia.json; colori del cuoio e
# del ferro dallo studio delle usure. L'incudine è del thread degli attrezzi: qui solo il suo posto (aggancio).
# Coordinate (comuni agli impianti): faccia posteriore sul piano y=0, chi guarda sta a y<0, z=0 pavimento.
# Lati del PEZZO (del fabbro che guarda il fuoco, verso +y): la sua destra è +x, la sinistra -x.
import math, os, sys, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from muro import lin, smooth, vrum
import muro_facce as MF
from mestieri_comune import (annerisci, Scelte, Murature, colori_studio, materiale_vertici, colora, solido, ruota, posa_rt, tubo, sasso,
                             unisci_maglie, doghe, aggancio, trave, trave_fra, sacco_bm, legatura_bm, colore_tela)

if __name__ == "__main__":
    import legno as LG                       # prima di tutto: azzera la scena e prepara i materiali del legno
    import bpy, bmesh
    from mathutils import Matrix
    from schede import RegoleSchede
    from regole import CARTELLA_REGOLE
    SEME, OUT = int(sys.argv[-2]), sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
    _sc = json.loads(os.environ.get("SCHEDE", "{}") or "{}")
    R = RegoleSchede("forgia", SEME, lusso=_sc.get("lusso"))
    st_ = (R.usate.get("stato") or {}).get("id", "stato.usato").split(".")[-1]
    ctx = {"V-LUS": R.scale.get("V-LUS"), "V-REG": "centro_europea", "V-EPO": "basso_medioevo", "V-INS": "villaggio",
           "V-STA": st_ if st_ in ("nuovo", "usato", "vecchio", "logoro", "rotto", "in_rovina", "rudere") else "usato", "V-ABB": "abitato",
           "V-DIS:acqua": "normale", **json.loads(os.environ.get("CONTESTO", "{}") or "{}")}
    S = Scelte(R, "forgia", ctx)
    TINTE = json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", "tinte", "forgia.json"), encoding="utf-8"))["colori"]
    TINTE = {k.replace("forgia_", "", 1): v for k, v in TINTE.items()}      # nomi propri nel file comune delle tinte
    USURA, ETA = R.cursori.get("usura", 1.0), R.cursori.get("eta", 1.0)
    rr = np.random.default_rng(SEME + 77)

    # ------------------------------------------------------------------ scelte, con le coerenze della scheda
    focolare = S.una("focolare", "forma_base", "focolare")
    A_TERRA = focolare == "a_terra"
    posizione = S.una("posizione", "forma_base", "posizione", ammessi=["addossato_al_muro"] if A_TERRA else None)
    mantice = S.una("mantice", "struttura", "mantice")
    if A_TERRA and mantice == "a_due_camere_grande": mantice = S.una("mantice_terra", "struttura", "mantice", ammessi=["coppia_di_soffietti", "a_sacco_di_pelle", "soffietto_singolo"])
    az_ok = {"a_due_camere_grande": ["leva_a_bilanciere_con_catena", "ruota_idraulica"], "coppia_di_soffietti": ["a_mano_coi_manici", "a_pedale"],
             "soffietto_singolo": ["leva_a_bilanciere_con_catena", "a_mano_coi_manici", "a_pedale"], "a_sacco_di_pelle": ["a_mano_coi_manici"]}[mantice]
    if A_TERRA: az_ok = [a for a in az_ok if a != "leva_a_bilanciere_con_catena"] or ["a_mano_coi_manici"]
    azionamento = S.una("azionamento", "struttura", "azionamento", ammessi=az_ok)
    az_costruito = azionamento
    if azionamento == "ruota_idraulica": az_costruito = "leva_a_bilanciere_con_catena"; R.avvisi.append("ruota idraulica: maglio e mantice ad acqua sono delle ferriere fuori dal villaggio; costruita la leva")
    cappa = S.una("cappa", "struttura", "cappa", ammessi=["nessuna_fumo_dal_tetto"] if A_TERRA else None)       # cappa_con_focolare
    if posizione == "isolato_con_muretto" and cappa == "cappa_piramidale_in_muratura": cappa = "cappa_sul_muretto_dell_ugello"
    parti_ok = ["ugello_di_ferro", "pozzetto_del_fuoco", "mensola_o_ferri_per_gli_attrezzi", "secchiello_e_aspersorio", "muretto_dell_ugello",
                "bordo_di_lastre_o_ferro", "cassone_del_carbone_accostato"]
    if A_TERRA: parti_ok = ["ugello_di_ferro", "pozzetto_del_fuoco", "secchiello_e_aspersorio", "mensola_o_ferri_per_gli_attrezzi"]
    parti = S.insieme("parti", "struttura", "parti", ammessi=parti_ok)
    if posizione == "isolato_con_muretto" and "muretto_dell_ugello" not in parti: parti.append("muretto_dell_ugello")   # mantice dietro il muretto
    if cappa == "cappa_sul_muretto_dell_ugello" and "muretto_dell_ugello" not in parti: parti.append("muretto_dell_ugello")
    fuoco = S.una("fuoco", "sopra_addosso", "fuoco")
    addosso = S.insieme("addosso", "sopra_addosso", "addosso")
    if fuoco == "spento" and "ferro_nel_fuoco" in addosso: addosso.remove("ferro_nel_fuoco")
    segni = S.insieme("segni", "sopra_addosso", "segni")
    tinozza = S.una("tinozza", "attorno", "tinozza")
    carbone = S.una("carbone", "attorno", "carbone")
    if "cassone_del_carbone_accostato" in parti and carbone == "cassone_di_tavole": carbone = S.una("carbone2", "attorno", "carbone", ammessi=["mucchio_a_terra", "cesta", "sacchi"])
    materia = S.una("materia", "materiali_finitura_decoro", "materia", ammessi=["argilla_e_pietre", "pietra_locale"] if A_TERRA else None)
    if focolare == "in_cassa_di_legno_con_argilla": materia = "argilla_e_pietre"
    legno_m = S.una("legno_del_mantice", "materiali_finitura_decoro", "legno_del_mantice")
    decoro = S.una("decoro", "materiali_finitura_decoro", "decoro")
    LEGNO = json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", f"legno-{legno_m}.json"), encoding="utf-8"))
    LG.imposta(SEME, R.cursori, materiale=LEGNO)

    # ------------------------------------------------------------------ misure
    H = S.misura("altezza_focolare", "a_terra" if A_TERRA else "rialzato")
    if not A_TERRA: H = max(H, 0.6)
    F = S.misura("lato_focolare"); D = S.misura("fondo_focolare") if not A_TERRA else F * 0.85
    LM = S.misura("mantice_lungo"); WM = LM * S.misura("mantice_largo_su_lungo")
    if mantice == "coppia_di_soffietti": LM, WM = LM * 0.7, WM * 0.65
    if mantice == "soffietto_singolo": LM, WM = LM * 0.8, WM * 0.8
    if mantice == "a_sacco_di_pelle": LM, WM = LM * 0.55, WM * 0.7
    if A_TERRA: LM = min(LM, 1.1); WM = min(WM, 0.6)
    PZ = S.misura("pozzetto_profondo"); UGZ = S.misura("ugello_alto_sul_piano"); TD = S.misura("tinozza_diametro")
    ALTO_MURO = 3.0
    ISOLATO = posizione == "isolato_con_muretto"
    # posto del focolare: addossato → centro x = 0, fondo contro il muro; isolato → mantice dietro (fra il muro e il focolare)
    if ISOLATO: YF0 = -(LM + 0.75); XF = 0.0
    else: YF0 = 0.0; XF = -0.35 if not A_TERRA else -0.2
    YC = YF0 - D / 2                                            # centro del focolare
    FUOCO = np.array([XF, YC + (0.12 if not ISOLATO else -0.05), H])
    R.registro["scelte"].update({"focolare": focolare, "posizione": posizione, "mantice": mantice, "azionamento": azionamento, "cappa": cappa,
                                 "parti": parti or ["nessuna"], "fuoco": fuoco, "addosso": addosso or ["niente"], "segni": segni or ["nessuno"],
                                 "tinozza": tinozza, "carbone": carbone, "materia": materia, "legno_del_mantice": legno_m, "decoro": decoro, "stato": st_})
    R.registro["misure"].update({k: round(v, 3) for k, v in {"altezza_focolare": H, "lato_focolare": F, "fondo_focolare": D, "mantice_lungo": LM,
                                                            "mantice_largo": WM, "pozzetto_profondo": PZ, "tinozza_diametro": TD}.items()})

    # ------------------------------------------------------------------ materiali e colori
    MU = Murature(R, SEME, ETA)
    FERRO = np.array(MU.FE["colori"]["base"]); FERRO_C = np.array(MU.FE["colori"]["chiaro"]); RUGGINE = np.array(MU.FE["colori"]["ruggine"])
    CUOIO = np.array(colori_studio("cuoi", "cuoio.annerito_ferro" if rr.random() < 0.3 else "cuoio.ingrassato_bruno"))
    CUOIO_TOPPA = np.array(colori_studio("cuoi", "cuoio.vegetale_invecchiato")) * 0.72
    m_cuoio = materiale_vertici(LG, "cuoio", None, ruvido=0.72); m_ferro = materiale_vertici(LG, "ferro", None, ruvido=0.55, metallo=0.75)
    m_carbone = materiale_vertici(LG, "carbone", None, ruvido=0.7); m_brace = materiale_vertici(LG, "brace", None, ruvido=0.8, emissione=1.6)
    m_pietra = materiale_vertici(LG, "pietra", None, ruvido=0.9); m_acqua = materiale_vertici(LG, "acqua", None, ruvido=0.08)
    m_fibra = materiale_vertici(LG, "fibra", None, ruvido=0.95)
    SC_ = lambda c: lin(np.asarray(c, float))                  # colori delle tinte e degli studi sono sRGB

    def c_ferro(seme, ruggine=0.4, calore=None):
        """Ferro battuto: scuro, più chiaro sugli spigoli consumati, ruggine nei cavi; calore=(punto, raggio) arrossa la punta."""
        def f(P, N, k):
            n = LG.rumore(P, 40, n=4, seme=seme); c = np.repeat(SC_(FERRO)[None], len(P), 0) * (1 + 0.12 * n)[:, None]
            c = LG.mescola(c, np.clip(-k * 4, 0, 1), SC_(FERRO_C), 0.6)
            c = LG.mescola(c, np.clip(k * 5, 0, 1) * smooth(-0.2, 0.6, LG.rumore(P, 18, n=4, seme=seme + 1)), SC_(RUGGINE), ruggine * (0.6 + 0.4 * USURA))
            return c
        return f

    def c_pietra(seme, base=None):
        PI = MU.PI["tinte"]
        def f(P, N, k):
            t = SC_(base if base is not None else PI[int(np.random.default_rng(seme).integers(len(PI)))])
            c = np.repeat(t[None], len(P), 0) * (1 + 0.15 * LG.rumore(P, 25, n=4, seme=seme))[:, None]
            return LG.mescola(c, np.clip(k * 5, 0, 1), SC_([0.1, 0.09, 0.08]), 0.5)
        return f

    # ------------------------------------------------------------------ muro di fondo e pavimento
    LARGO = max(F + LM + 1.9, 3.6) if not ISOLATO else max(F, WM) + 2.4
    X0 = XF - F / 2 - 1.0 if not ISOLATO else -LARGO / 2
    FONDO = (D + 2.0) if not ISOLATO else (LM + 0.75 + D + 1.8)
    muro_tipo = {"mattoni": "intonaco", "argilla_e_pietre": "argilla", "pietra_squadrata": "pietra_squadrata"}.get(materia, "pietra_locale")
    ful = 0.85 if "fuliggine" in addosso else 0.35

    def extra_muro(U, V, dep, col):
        X = U + X0
        # fumo sopra il fuoco: nuvola annerita più larga in alto (senza cappa) o solo attorno alla cappa
        larg = (F * 0.5 + (V - H) * (0.35 if cappa == "nessuna_fumo_dal_tetto" else 0.12))
        # pennacchio di fuliggine come sui muri delle fucine vere: più nero subito sopra il fuoco, sfuma verso l'alto e ai lati,
        # con colature verticali appena accennate; niente macchie a chiazze (sembrerebbero vernice)
        alto = (V - H) / max(ALTO_MURO - H, 0.5)
        s = smooth(H - 0.15, H + 0.35, V) * smooth(larg + 0.35, larg - 0.25, np.abs(X - XF)) * ful * (1 - 0.45 * np.clip(alto, 0, 1))
        # scurisce moltiplicando, senza rumore largo: col colore sostituito e il rumore a 5 cm usciva una nuvola a chiazze
        col = annerisci(col, np.clip(s, 0, 0.82))
        if decoro == "ferro_di_cavallo_appeso":
            pass
        return dep, col
    if not ISOLATO:
        MU.faccia_piana("muro", muro_tipo, (X0, 0, 0), (1, 0, 0), (0, 0, 1), (0, -1, 0), LARGO, ALTO_MURO, SEME * 100 + 1, 0.008, extra=extra_muro)
        MU.faccia_piana("muro_dietro", muro_tipo, (X0 + LARGO, 0.45, 0), (-1, 0, 0), (0, 0, 1), (0, 1, 0), LARGO, ALTO_MURO, SEME * 100 + 2, 0.02)
        MU.faccia_piana("muro_sopra", muro_tipo, (X0, 0, ALTO_MURO), (1, 0, 0), (0, 1, 0), (0, 0, 1), LARGO, 0.45, SEME * 100 + 3, 0.02)
        for s_, xs in ((-1, X0), (1, X0 + LARGO)):
            MU.faccia_piana(f"muro_fianco_{s_}", muro_tipo, (xs, 0.45 if s_ < 0 else 0, 0), (0, -s_, 0), (0, 0, 1), (s_, 0, 0), 0.45, ALTO_MURO, SEME + 4 + s_, 0.02)

    def extra_pav(U, V, dep, col):
        X = U + X0; Y = V - FONDO
        # scaglie di battitura (HMS 303: si accumulano attorno all'incudine) e polvere di carbone attorno al focolare
        xi, yi = INCUDINE[0], INCUDINE[1]; dI = np.hypot(X - xi, Y - yi)
        sc = (vrum(U.shape, 2, SEME + 11) > 1.7) & (dI < 1.1 + 0.3 * vrum(U.shape, 20, SEME + 12))
        if "scorie_e_scaglie" in addosso: col[sc] = col[sc] * 0.35 + lin([0.12, 0.1, 0.1]) * 0.65; dep[sc] += 0.001
        dF = np.hypot(np.maximum(np.abs(X - XF) - F / 2, 0), np.maximum(np.abs(Y - YC) - D / 2, 0))
        pol = smooth(0.9, 0.0, dF) * 0.55 * (0.7 + 0.3 * vrum(U.shape, 15, SEME + 13))
        col = col * (1 - pol)[..., None] + lin([0.05, 0.045, 0.04]) * pol[..., None]
        bat = smooth(0.9, 0.3, np.hypot(X - LAVORO[0], Y - LAVORO[1])) * 0.25          # terra battuta più liscia e scura dove sta il fabbro
        col = col * (1 - bat)[..., None]; dep *= (1 - bat)
        return dep, col

    # posto del fabbro e dell'incudine (coerenza incudine_vicina: 0,8-1,5 m dal fuoco, dal lato opposto al mantice)
    LAVORO = (XF, YF0 - D - 0.55)
    INCUDINE = (XF - F / 2 - 0.55, YF0 - D - 0.6) if not ISOLATO else (XF - 0.9, YF0 - D - 0.9)
    MU.faccia_piana("pavimento", "terra", (X0, -FONDO, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1), LARGO, FONDO, SEME * 100 + 5, 0.01, rid=0.3, extra=extra_pav)

    # ------------------------------------------------------------------ focolare
    TOP = H
    def extra_focolare(k, U, V, dep, col):
        """Facce del focolare: piano annerito e vetrificato attorno al fuoco, orlo sbrecciato sul davanti, segno inciso."""
        if k == "sopra":
            X = U + XF - F / 2; Y = V + YF0 - D
            d = np.hypot(X - FUOCO[0], Y - FUOCO[1])
            ann = smooth(0.55, 0.05, d) * 0.9; col = col * (1 - ann)[..., None] + lin([0.04, 0.035, 0.03]) * ann[..., None]
            if "piano_vetrificato_e_crepato" in segni:
                # scoria vetrosa (verde-nera, lucida) a chiazze attorno al pozzetto, con crepe da ritiro
                v = (smooth(0.42, 0.18, d) * (vrum(U.shape, 9, SEME + 21) > 0.2)).astype(float)
                col = col * (1 - v)[..., None] + lin([0.06, 0.08, 0.06]) * v[..., None]; dep += 0.003 * v
                cr = np.abs(np.sin(MF.vrum_a(U.shape, 14, 14, SEME + 22) * 6.0)) < 0.06
                cr &= d < 0.5; col[cr] *= 0.25; dep[cr] -= 0.004
        if k == "davanti" and "orlo_del_focolare_sbrecciato" in segni:
            # sbrecciature sull'orlo: tacche irregolari, fondo più chiaro (pietra fresca) e spigoli vivi
            X = U
            for j in range(int(rr.integers(2, 5))):
                cx = rr.uniform(0.1, F - 0.1); w = rr.uniform(0.05, 0.14); h = rr.uniform(0.03, 0.09)
                prof = np.clip(1 - np.abs(X - cx) / w, 0, 1) ** 0.6 * np.clip(1 - (TOP - V) / h, 0, 1) ** 0.8
                prof *= (0.7 + 0.3 * vrum(U.shape, 3, SEME + 30 + j) > 0.2)
                m = prof > 0.02; dep[m] -= 0.03 * prof[m]
                col[m] = col[m] * 0.4 + lin(MU.PI["tinte"][0]) * 1.15 * 0.6
                SBRECCIATURE.append((XF - F / 2 + cx, w))
        if k == "davanti" and decoro == "segno_del_fabbro_inciso":
            cx, cz = F * 0.75, TOP * 0.55
            MF.incidi(U, V, dep, col, [(cx - 0.05, cz - 0.05, cx + 0.05, cz + 0.05), (cx - 0.05, cz + 0.05, cx + 0.05, cz - 0.05),
                                       (cx, cz - 0.07, cx, cz + 0.07)], prof=0.004, larg=0.003, schiarisci=1.3)
        return dep, col
    SBRECCIATURE = []

    if focolare in ("rialzato_in_muratura", "rialzato_su_arco_con_carbonile"):
        cent = (XF, YF0 - D / 2, H / 2)
        senza = ("sotto", "dietro") if not ISOLATO else ("sotto",)
        if focolare == "rialzato_su_arco_con_carbonile":
            # arco del carbonile sul davanti: si toglie dalla faccia davanti e si mostra il vano annerito col carbone
            wa, ha = F * 0.55, H * 0.62
            facce = MU.scatola("focolare", materia, F, D, H, cent, SEME + 20, senza=senza + ("davanti",), extra=extra_focolare)
            U_, V_ = np.meshgrid(np.arange(0, F + 0.004, 0.008), np.arange(0, H + 0.004, 0.008), indexing="ij")
            xx = U_ - F / 2; top = ha - wa / 2 + np.sqrt(np.maximum((wa / 2) ** 2 - xx ** 2, 0)); mask = ~((np.abs(xx) < wa / 2) & (V_ < top))
            MU.faccia_piana("focolare_davanti", materia, (XF - F / 2, YF0 - D, 0), (1, 0, 0), (0, 0, 1), (0, -1, 0), F, H, SEME + 27, maschera=mask,
                            extra=lambda U, V, d, c: extra_focolare("davanti", U, V, d, c))
            MU.faccia_piana("carbonile_fondo", materia, (XF - wa / 2, YF0 - 0.12, 0), (1, 0, 0), (0, 0, 1), (0, -1, 0), wa, ha, SEME + 28, ful=0.9)
            MU.faccia_piana("carbonile_cielo", materia, (XF - wa / 2, YF0 - D, ha), (1, 0, 0), (0, 1, 0), (0, 0, -1), wa, D - 0.12, SEME + 29, ful=0.95)
            for s_ in (-1, 1):
                MU.faccia_piana(f"carbonile_fianco_{s_}", materia, (XF + s_ * wa / 2, YF0 - D if s_ < 0 else YF0 - 0.12, 0), (0, 1 if s_ < 0 else -1, 0),
                                (0, 0, 1), (-s_, 0, 0), D - 0.12, ha, SEME + 30 + s_, ful=0.8)
            CARBONILE = (XF, YF0 - D / 2 - 0.06, wa, D - 0.2)
        else:
            MU.scatola("focolare", materia, F, D, H, cent, SEME + 20, senza=senza, extra=extra_focolare)
            CARBONILE = None
    elif focolare == "in_cassa_di_legno_con_argilla":
        CARBONILE = None
        # cassone di tavole e ritti d'angolo, riempito di argilla e terra: il piano è d'argilla annerita
        tv = 0.035
        for s_ in (-1, 1):
            for t_ in (0, 1):
                bm = LG.tronco([(0, 0.08, 0.08, 0, 0), (H + 0.02, 0.08, 0.08, 0, 0)])
                LG.pezzo(f"ritto_{s_}_{t_}", bm, 0.006, 2, posa=posa_rt(0, (XF + s_ * (F / 2 - 0.04), YF0 - 0.04 - t_ * (D - 0.08), 0)), spigoli=0.002)
        n_ass = max(3, int(H / 0.2))
        for j in range(n_ass):
            z0 = j * H / n_ass; h_ = H / n_ass - 0.006
            for nome_, lung, centro_, rot_ in (("davanti", F, (XF, YF0 - D - tv / 2 + 0.01, z0 + h_ / 2), 0.0),
                                               ("fianco_s", D, (XF - F / 2 - tv / 2 + 0.01, YF0 - D / 2, z0 + h_ / 2), math.pi / 2),
                                               ("fianco_d", D, (XF + F / 2 + tv / 2 - 0.01, YF0 - D / 2, z0 + h_ / 2), math.pi / 2)):
                LG.pezzo(f"asse_{nome_}_{j}", trave(lung, tv, h_, centrata=True), 0.006, 0, posa=lambda P, c=centro_, r=rot_: posa_rt(r, c)(P), spigoli=0.002)
        MU.faccia_piana("focolare_sopra", "argilla", (XF - F / 2, YF0 - D, H), (1, 0, 0), (0, 1, 0), (0, 0, 1), F, D, SEME + 21,
                        extra=lambda U, V, d, c: extra_focolare("sopra", U, V, d, c))
        MU.faccia_piana("muretto_argilla", "argilla", (XF - F / 2, YF0 - 0.02, 0), (1, 0, 0), (0, 0, 1), (0, -1, 0), F, H, SEME + 22, ful=0.4)
    else:                                                       # a terra: fossa con sponda di pietre e pietra del mantice
        CARBONILE = None
        r0 = F / 2; n = max(12, int(2 * math.pi * r0 / 0.15)); pietre = []
        for k in range(n):
            a = 2 * math.pi * k / n + rr.normal(0, 0.05)
            bm = sasso(rr.uniform(0.07, 0.11), SEME + 300 + k, (1.25, 1.0, 0.7))
            pietre.append(solido(LG, f"sponda_{k}", bm, 0.008, c_pietra(SEME + 300 + k), m_pietra, posa=posa_rt(a, (XF + r0 * math.cos(a), YC + r0 * math.sin(a) * 0.9, 0.05))))
        unisci_maglie(pietre, "sponda")
        MU.faccia_piana("fondo_fossa", "terra", (XF - r0, YC - r0, 0.004), (1, 0, 0), (0, 1, 0), (0, 0, 1), 2 * r0, 2 * r0, SEME + 23,
                        extra=lambda U, V, d, c: (d, c * 0.25))
        H = TOP = 0.06; FUOCO = np.array([XF, YC, 0.05])

    # piano di fuoco: pozzetto, bordo di lastre o di ferro
    if not A_TERRA and "bordo_di_lastre_o_ferro" in parti:
        ferro_b = rr.random() < 0.45
        for s_ in (-1, 1):
            pass
        if ferro_b:
            solido(LG, "bordo_ferro", trave(F + 0.02, 0.05, 0.012, centrata=True), 0.004, c_ferro(SEME + 40, 0.5), m_ferro, posa=posa_rt(0, (XF, YF0 - D + 0.025, H + 0.006)))
            R.registro["scelte"]["bordo"] = "fascia di ferro"
        else:
            lastre = []; x = XF - F / 2
            while x < XF + F / 2 - 0.05:
                w = min(rr.uniform(0.25, 0.45), XF + F / 2 - x)
                bm = LG.tronco([(0, w - 0.008, 0.2, 0, 0), (0.05, w - 0.008, 0.2, 0, 0)])
                lastre.append(solido(LG, f"lastra_{len(lastre)}", bm, 0.008, c_pietra(SEME + 50 + len(lastre)), m_pietra,
                                     posa=posa_rt(0, (x + w / 2, YF0 - D + 0.1, H - 0.002)), smusso=0.006, spigoli=0.003, seme=SEME + 60 + len(lastre)))
                x += w
            unisci_maglie(lastre, "bordo_lastre"); R.registro["scelte"]["bordo"] = "lastre di pietra"
            TOP = H + 0.05
    if "pozzetto_del_fuoco" in parti:
        # conca del fuoco (firepot): anello di argilla cotta annerita, fondo di brace o cenere
        MU.anello("pozzetto", "argilla", FUOCO[0], FUOCO[1], H - 0.005, 0.2, 0.05, SEME + 70, ful=1.0)

    # ------------------------------------------------------------------ muretto dell'ugello (dal lato del mantice)
    LATO_M = 1                                                     # mantice alla destra del fabbro (+x), muretto sul fianco destro del focolare
    MURETTO = None
    if "muretto_dell_ugello" in parti and not A_TERRA:
        if ISOLATO:
            MU.scatola("muretto", materia, F, 0.22, 0.55, (XF, YF0 - 0.11, H + 0.275), SEME + 80, senza=("sotto",), ful=0.7)
            MURETTO = ("dietro", YF0 - 0.22)
        else:
            MU.scatola("muretto", materia, 0.2, D * 0.8, 0.5, (XF + F / 2 - 0.1, YF0 - D * 0.4 - 0.05, H + 0.25), SEME + 80, senza=("sotto", "dietro"), ful=0.7)
            MURETTO = ("fianco", XF + F / 2 - 0.2)

    # ------------------------------------------------------------------ fuoco, carbone sul piano, brace
    carboni, braci = [], []
    def pezzetti(cx, cy, z, raggio, n, seme, acceso=0.0, cumulo=0.08):
        g = np.random.default_rng(seme)
        for k in range(n):
            a = g.uniform(0, 2 * math.pi); d = raggio * math.sqrt(g.random())
            zz = z + cumulo * max(0, 1 - d / raggio) * g.uniform(0.3, 1.0)
            bm = sasso(g.uniform(0.018, 0.042), seme + k, (1.4, 1.0, 0.7), sub=1)
            calda = g.random() < acceso * (1 - d / raggio) ** 0.5
            def col(P, N, kk, calda=calda, s=seme + k):
                if calda:
                    t = 0.5 + 0.5 * LG.rumore(P, 60, n=3, seme=s)
                    c = SC_(TINTE["brace_rossa"])[None] * (1 - t[:, None]) + SC_(TINTE["brace_gialla"])[None] * t[:, None]
                    return LG.mescola(c, np.clip(kk * 4, 0, 1), SC_(TINTE["carbone"]), 0.7)
                c = np.repeat(SC_(TINTE["carbone"])[None], len(P), 0) * (1 + 0.25 * LG.rumore(P, 80, n=3, seme=s))[:, None]
                return LG.mescola(c, np.clip(-kk * 6, 0, 1), SC_(TINTE["carbone_lucido"]), 0.25)
            (braci if calda else carboni).append(solido(LG, f"carbone_{seme}_{k}", bm, 0, col, m_brace if calda else m_carbone,
                                                       posa=posa_rt(g.uniform(0, 6.28), (cx + d * math.cos(a), cy + d * math.sin(a), zz), ang_x=g.uniform(-0.5, 0.5))))
    acc = {"acceso": 0.4, "brace": 0.3, "spento": 0.0}[fuoco]
    if fuoco == "spento":
        MU.faccia_piana("cenere", "terra", (FUOCO[0] - 0.22, FUOCO[1] - 0.22, H + 0.004), (1, 0, 0), (0, 1, 0), (0, 0, 1), 0.44, 0.44, SEME + 90,
                        extra=lambda U, V, d, c: (d + 0.01 * smooth(0.22, 0.0, np.hypot(U - 0.22, V - 0.22)),
                                                  c * 0 + lin(TINTE["cenere"]) * (0.9 + 0.15 * vrum(U.shape, 6, SEME + 91))[..., None]),
                        maschera=None)
        pezzetti(FUOCO[0], FUOCO[1], H + 0.01, 0.2, 14, SEME + 92, 0.0, 0.03)
    else:
        pezzetti(FUOCO[0], FUOCO[1], H + 0.01, 0.24, 90, SEME + 92, acc, 0.13)
    if "carbone_sul_piano" in addosso and not A_TERRA:
        side = -1                                                  # carbone di scorta sul lato sinistro del piano, bagnato col secchiello
        pezzetti(XF - F / 2 + 0.22, YC, TOP + 0.005, 0.18, 34, SEME + 95, 0.0, 0.09)
    unisci_maglie(carboni, "carbone"); unisci_maglie(braci, "brace")
    if fuoco == "acceso":
        fiamme = []
        for k in range(7):
            bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=rr.uniform(0.03, 0.06), radius2=0.002, depth=rr.uniform(0.08, 0.2))
            def colf(P, N, kk):
                t = smooth(-0.15, 0.15, P[:, 2]); return SC_(TINTE["fiamma_base"])[None] * (1 - t[:, None]) + SC_(TINTE["fiamma_punta"])[None] * t[:, None]
            fiamme.append(solido(LG, f"fiamma_{k}", bm, 0, colf, materiale_vertici(LG, f"fiamma{k}", None, 1.0, 0, 3.0),
                                 posa=posa_rt(rr.uniform(0, 6), (FUOCO[0] + rr.normal(0, 0.06), FUOCO[1] + rr.normal(0, 0.05), H + 0.1), ang_x=rr.normal(0, 0.12))))
        bpy.ops.object.light_add(type="POINT", location=(FUOCO[0], FUOCO[1] - 0.3, H + 0.45)); L_ = bpy.context.active_object; L_.data.energy = 45; L_.data.color = (1.0, 0.55, 0.25)
    elif fuoco == "brace":
        bpy.ops.object.light_add(type="POINT", location=(FUOCO[0], FUOCO[1] - 0.2, H + 0.25)); L_ = bpy.context.active_object; L_.data.energy = 60; L_.data.color = (1.0, 0.4, 0.15)

    # ------------------------------------------------------------------ mantice
    def contorno(Lm, Wm, t0=0.0, inset=0.0, n=40):
        """Contorno a goccia della tavola (testa in u=0, coda in u=Lm): collo stretto, ventre largo, coda tonda."""
        ts = np.linspace(t0, 1, n); hw = []
        for t in ts:
            w = (Wm / 2) * (max(t, 1e-3) ** 0.55) * max(1 - t ** 5, 0) ** 0.45
            hw.append(max(w, Wm * 0.11) - inset)
        hw = np.array(hw); u = ts * Lm - np.where(ts > 0.97, (ts - 0.97) * Lm * 0.6, 0)
        dx = np.r_[u, u[::-1]]; dy = np.r_[hw, -hw[::-1]]
        return list(zip(dx, dy))

    def cuoio_col(seme, toppa=None):
        def f(P, N, k):
            n = LG.rumore(P, 30, n=4, seme=seme)
            c = np.repeat(SC_(CUOIO)[None], len(P), 0) * (0.8 + 0.14 * n + 0.1 * LG.rumore(P, 120, 4, seme + 2))[:, None]
            c = LG.mescola(c, np.clip(k * 6, 0, 1), SC_(CUOIO) * 0.4, 0.7)                     # pieghe più scure
            c = LG.mescola(c, np.clip(-k * 5, 0, 1) * (0.5 + 0.5 * USURA), SC_(CUOIO) * 1.7 + 0.03, 0.45)    # creste lucide e consumate
            if toppa:                                              # toppa di cuoio più chiaro con punti di cucitura
                cu, cv, wu, wv = toppa; du_ = np.abs(P[:, 0] - cu) / wu; dv_ = np.abs(P[:, 1] - cv) / wv
                m = (du_ < 1) & (dv_ < 1) & (P[:, 2] > 0)
                c[m] = SC_(CUOIO_TOPPA) * (1 + 0.08 * n[m])[:, None]
                bordo = m & ((du_ > 0.82) | (dv_ > 0.82)) & (np.sin(P[:, 0] * 260) + np.sin(P[:, 1] * 260) > 0.6)
                c[bordo] = SC_(CUOIO) * 0.3
            return c
        return f

    def mantice_uno(nome, Lm, Wm, base_xyz, ang_z, due_camere, aperto, seme, sacco=False):
        """Un mantice nel suo sistema (u lungo, v traverso, z in alto); testa in u=0, ugello verso -u.
        Ritorna il punto della coda della tavola di sopra (per la catena o il manico) e la punta dell'ugello."""
        th = 0.032; tH = 0.13                       # spessore delle tavole, frazione della testa
        hl = Wm * 0.32 if due_camere else 0.0       # camera di sotto (fissa, piena)
        uh = tH * Lm                                # cerniera della tavola di sopra
        posa = posa_rt(ang_z, base_xyz)
        pezzi_legno = []
        if sacco:
            # otre di pelle intera: corpo gonfio, bocca su due stecche di legno, bocchino di ferro
            bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=16, radius=1.0)
            for v in bm.verts:
                x, y, z = v.co; t = (x + 1) / 2
                v.co = (x * Lm / 2 + Lm / 2, y * Wm / 2 * (0.25 + 0.75 * math.sin(math.pi * min(t * 1.2, 1)) ** 0.7), (z * 0.5 + 0.5) * Wm * 0.5 * (0.4 + 0.6 * math.sin(math.pi * t)))
            def lp(P, N):
                return P + N * (0.006 * np.sin(P[:, 0] * 45 + np.sin(P[:, 1] * 30) * 2))[:, None]
            solido(LG, nome + "_otre", bm, 0.008, cuoio_col(seme, (Lm * 0.6, 0.0, 0.06, 0.05) if "cuoio_rattoppato" in segni else None), m_cuoio,
                   posa=posa, locale=lp)
            for s_ in (-1, 1):
                bm = LG.tronco([(0, 0.03, 0.025, 0, 0), (Wm * 0.9, 0.03, 0.025, 0, 0)])
                LG.pezzo(nome + f"_stecca_{s_}", bm, 0.005, 2, posa=lambda P, s_=s_: posa(ruota(P, "x", math.pi / 2) + [Lm * 0.98, Wm * 0.45, Wm * 0.25 + s_ * 0.02]))
            punta = posa(np.array([[-0.32, 0, Wm * 0.12]]))[0]
            bm = tubo([[0.02, 0, Wm * 0.12], [-0.32, 0, Wm * 0.12]], [0.03, 0.014], 10)
            solido(LG, nome + "_bocchino", bm, 0, c_ferro(seme + 5, 0.3), m_ferro, posa=posa)
            return posa(np.array([[Lm, 0, Wm * 0.5]]))[0], punta
        # tavole: sotto, (in mezzo), sopra aperta di «aperto» radianti attorno alla cerniera
        z_sotto = 0.0; z_mezzo = hl if due_camere else None
        z_cern = (z_mezzo if due_camere else z_sotto) + th
        tav = [("sotto", z_sotto, 0.0)] + ([("mezzo", z_mezzo, 0.0)] if due_camere else []) + [("sopra", z_cern + 0.012, aperto)]
        bruc = "legno_bruciato_all_ugello" in segni
        for nm, z0, ang in tav:
            bm = LG.prisma(contorno(Lm, Wm), 0.0, th)
            def pz(P, z0=z0, ang=ang):
                Q = P.copy(); Q[:, 2] += 0
                if ang:
                    Q[:, 0] -= uh; Q = ruota(Q, "y", -ang); Q[:, 0] += uh
                Q[:, 2] += z0; return posa(Q)
            def ex(P, N, c):
                # legno carbonizzato verso l'ugello (caso reale Ingenium 1969.1093.001): nero-bruno a crepe «a pelle di coccodrillo»
                if bruc:
                    d = smooth(0.28 * Lm, 0.02, P[:, 0]); cr = np.abs(np.sin(P[:, 0] * 90 + 3 * LG.rumore(P, 12, 3, seme)) * np.sin(P[:, 1] * 70)) < 0.15
                    c = LG.mescola(c, d * (0.8 + 0.2 * LG.rumore(P, 25, 3, seme + 1)), SC_(TINTE["legno_carbonizzato"]), 1.0)
                    c[cr & (d > 0.3)] *= 0.4
                return c
            pezzi_legno.append(LG.pezzo(f"{nome}_tavola_{nm}", bm, 0.006, 0, posa=pz, extra=ex, spigoli=0.003, seme=seme + len(pezzi_legno)))
        # testa: blocco che tiene le tavole e l'ugello
        Ht = (z_cern + th + 0.03)
        LG.pezzo(f"{nome}_testa", trave(uh + 0.05, Wm * 0.24, Ht, x0=-0.05), 0.006, 0,
                 posa=lambda P: posa(P + [0, 0, Ht / 2]), spigoli=0.004, extra=ex)
        # sacche di cuoio a pieghe fra le tavole (spicchi cuciti, cerchi di filo nelle pieghe: Wareham Forge)
        def sacca(tag, za, zb_fun, n_pieghe, seme_s, toppa):
            outl = contorno(Lm, Wm, t0=tH + 0.02, inset=0.012, n=34); m_ = len(outl)
            bm = bmesh.new(); anelli = []
            nr = 2 * n_pieghe + 1
            for kk in range(nr + 1):
                s = kk / nr; dentro = 0.8 if kk % 2 == 1 else 1.0
                ring = []
                for (u, v) in outl:
                    zb = zb_fun(u); z = za + th + (zb - za - th) * s
                    ring.append(bm.verts.new((uh + (u - uh) * (1 if kk % 2 == 0 else 0.985), v * dentro, z)))
                anelli.append(ring)
            for A, B in zip(anelli[:-1], anelli[1:]):
                for i in range(m_): bm.faces.new((A[i], A[(i + 1) % m_], B[(i + 1) % m_], B[i]))
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            me = bpy.data.meshes.new(tag); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(tag, me); bpy.context.scene.collection.objects.link(o)
            ss = o.modifiers.new("ss", "SUBSURF"); ss.levels = 2; LG.applica(o)
            # cuoio vero: grinze fini e pieghe molli fra un cerchio e l'altro (non lamiera): rilievo a rumore lungo la normale
            P, N = LG.leggi(o)
            gr = 0.0045 * LG.rumore(P, 16, n=6, seme=seme_s) + 0.0008 * LG.rumore(P, 55, n=5, seme=seme_s + 1)
            LG.scrivi(o, P + N * gr[:, None])
            sd = o.modifiers.new("sp", "SOLIDIFY"); sd.thickness = 0.004; LG.applica(o)
            P, N, k = LG.curvatura(o)
            if toppa: pass
            colora(o, cuoio_col(seme_s, toppa)(P, N, k))
            P, N = LG.leggi(o); LG.scrivi(o, posa(P)); o.data.materials.append(m_cuoio); o.data.shade_smooth(); return o
        top_z = lambda u: z_cern + 0.012 + max(u - uh, 0) * math.sin(aperto)
        def sul_coperchio(P, u_, dz):
            """Punti posati sopra la tavola mobile in u=u_ (inclinata attorno alla cerniera)."""
            Q = P.copy(); Q[:, 0] -= 0; Q = ruota(Q, "y", -aperto)
            Q[:, 0] += uh + (u_ - uh) * math.cos(aperto); Q[:, 2] += top_z(u_) + th + dz; return Q
        toppa = (Lm * rr.uniform(0.5, 0.8), Wm * 0.38 * rr.choice([-1, 1]), 0.06, 0.03) if "cuoio_rattoppato" in segni else None
        sacca(f"{nome}_sacca_sopra", z_cern - th, top_z, 3 if not due_camere else 4, seme + 11, toppa)
        if due_camere: sacca(f"{nome}_sacca_sotto", z_sotto, lambda u: z_mezzo, 2, seme + 12, None)
        # chiodi di ferro lungo gli orli delle tavole, dove la sacca è inchiodata
        bm = bmesh.new(); outl = contorno(Lm, Wm, t0=tH + 0.02, inset=0.006, n=60)
        for (z_, fun) in [(z_cern - th + th / 2, None), (z_cern + 0.012 + th / 2, top_z)] + ([(z_sotto + th / 2, None)] if due_camere else []):
            for i, (u, v) in enumerate(outl[::2]):
                zz = fun(u) + th / 2 if fun else z_
                vv = v + (0.006 if v > 0 else -0.006)
                bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.0065, matrix=Matrix.Translation((u, vv, zz)))
        solido(LG, f"{nome}_chiodi", bm, 0, c_ferro(seme + 7, 0.6), m_ferro, posa=posa)
        # ugello di ferro (tuyiron): tubo conico verso il fuoco
        zu = z_cern - th / 2 if due_camere else th + 0.03
        ln = 0.42
        bm = tubo([[-0.04, 0, zu], [-ln * 0.5, 0, zu - 0.005], [-ln, 0, zu - 0.01]], [0.038, 0.028, 0.017], 12)
        solido(LG, f"{nome}_ugello", bm, 0, c_ferro(seme + 8, 0.25), m_ferro, posa=posa)
        punta = posa(np.array([[-ln, 0, zu - 0.01]]))[0]
        # traverse sopra la tavola mobile e peso di pietra (mantice grande: piano zavorrato, HMS 303)
        for j, f_ in enumerate((0.45, 0.78)):
            u_ = Lm * f_; w_ = 2 * max((Wm / 2) * (f_ ** 0.55) * max(1 - f_ ** 5, 0) ** 0.45, Wm * 0.11) - 0.04
            LG.pezzo(f"{nome}_traversa_{j}", trave(w_, 0.05, 0.03, centrata=True), 0.005, 0, spigoli=0.002,
                     posa=lambda P, u_=u_: posa(sul_coperchio(ruota(P, "z", math.pi / 2), u_, 0.015)))
        if due_camere:
            bm = sasso(0.11, seme + 9, (1.3, 1.0, 0.55))
            solido(LG, f"{nome}_peso", bm, 0.008, c_pietra(seme + 9), m_pietra, posa=lambda P: posa(sul_coperchio(P, Lm * 0.62, 0.055)))
        coda = posa(np.array([[uh + (Lm - uh) * math.cos(aperto), 0, top_z(Lm) + th]]))[0]
        # cavalletto: due ritti e una traversa sotto la tavola di fondo (il mantice sta sollevato all'altezza del fuoco)
        return coda, punta


    # quanti mantici e dove: l'ugello entra nel fuoco attraverso il muretto o la sponda (coerenza mantice_lato)
    due = mantice == "a_due_camere_grande"; coppia = mantice == "coppia_di_soffietti"; sacco = mantice == "a_sacco_di_pelle"
    aperto = rr.uniform(0.12, 0.3) if not sacco else 0.0
    th_ = 0.032; hl_ = WM * 0.32 if due else 0.0; z_cern_ = hl_ + th_ if due else th_; uh_ = 0.13 * LM
    zu_loc = (z_cern_ - th_ / 2) if due else th_ + 0.03
    if sacco: zu_loc = WM * 0.12
    mantici = []
    if ISOLATO:                                                    # dietro il muretto, ugello verso -y
        ang = math.pi / 2; base = np.array([FUOCO[0], YF0 - 0.22 + 0.42 + 0.02, 0])
        mantici.append((base, ang))
    else:                                                          # sul fianco destro del focolare, ugello verso -x
        ang = 0.0; xb = XF + F / 2 + 0.42 - (0.2 if MURETTO else 0.0) + 0.02
        if coppia: mantici += [(np.array([xb, YC + WM * 0.55, 0]), ang), (np.array([xb, YC - WM * 0.55, 0]), ang)]
        else: mantici.append((np.array([xb, YC, 0]), ang))
    z_base = H + UGZ - zu_loc + 0.01                              # altezza del fondo del mantice: l'ugello arriva a UGZ sul piano
    if A_TERRA: z_base = 0.0
    code = []
    for j, (b, a) in enumerate(mantici):
        b = b.copy(); b[2] = z_base
        if coppia: aperto_j = aperto if j == 0 else 0.05            # soffietti alternati: uno su, uno giù
        else: aperto_j = aperto
        z_cern_j = z_cern_ + 0.012
        coda, punta = mantice_uno(f"mantice{j}", LM, WM, b, a, due, aperto_j, SEME + 500 + 50 * j, sacco)
        code.append(coda)
        # cavalletto di legno sotto il mantice (due cavalletti a ritti e traversa), se il mantice è sollevato
        if z_base > 0.1:
            for f_ in (0.3, 0.8):
                pu = posa_rt(a, b)(np.array([[LM * f_, 0, 0]]))[0]
                for s_ in (-1, 1):
                    pv = pu + posa_rt(a, (0, 0, 0))(np.array([[0, s_ * WM * 0.28, 0]]))[0]
                    bm = LG.tronco([(0, 0.06, 0.06, 0, 0), (z_base, 0.06, 0.06, 0, 0)])
                    LG.pezzo(f"cavalletto_{j}_{f_}_{s_}", bm, 0.006, 2, posa=posa_rt(rr.normal(0, 0.05), (pv[0], pv[1], 0)), spigoli=0.002)
                LG.pezzo(f"cavalletto_trav_{j}_{f_}", trave(WM * 0.72, 0.07, 0.05, centrata=True), 0.006, 0, spigoli=0.002,
                         posa=lambda P, pu=pu, a=a: posa_rt(a + math.pi / 2, (pu[0], pu[1], z_base - 0.025))(P))
    R.registro["misure"]["ugello_sul_piano"] = round(UGZ, 3)

    # ------------------------------------------------------------------ azionamento
    def catena(p0, p1, nome, r=0.03):
        """Catena di anelli di ferro da p0 a p1 (anelli alternati di 90°)."""
        p0, p1 = np.asarray(p0, float), np.asarray(p1, float); d = p1 - p0; L = np.linalg.norm(d); t = d / L
        a = np.cross(t, [1, 0, 0]) if abs(t[0]) < 0.9 else np.cross(t, [0, 1, 0]); a /= np.linalg.norm(a); b = np.cross(t, a)
        bm = bmesh.new(); n = max(2, int(L / (r * 1.5)))
        for k in range(n):
            c = p0 + t * (k + 0.5) * L / n; e = a if k % 2 == 0 else b
            for q in range(8):
                ang0 = 2 * math.pi * q / 8
            ring = [c + t * (r * math.cos(2 * math.pi * q / 10)) + e * (r * 0.55 * math.sin(2 * math.pi * q / 10)) for q in range(10)]
            sub = tubo(ring + [ring[0]], 0.005, 5); me = bpy.data.meshes.new("_c"); sub.to_mesh(me); sub.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)
        return solido(LG, nome, bm, 0, c_ferro(SEME + 900, 0.5), m_ferro)

    if az_costruito == "leva_a_bilanciere_con_catena" and not ISOLATO:
        # palo con la forcella del perno vicino alla testa, bilanciere sopra il mantice: la coda va giù con la catena,
        # la maniglia scende davanti, dove sta il fabbro (Mendelsche Hausbuch, canonico)
        cd = code[0]; zt = max(2.05, cd[2] + 0.9)
        piv = np.array([XF + F / 2 + 0.35, YF0 - 0.25, zt])
        man = np.array([XF + F / 2 - 0.05, YF0 - D - 0.5, zt - 0.2])
        cod = np.array([cd[0] + 0.15, cd[1], zt + 0.25])
        bm = LG.tronco([(0, 0.13, 0.13, 0, 0), (zt + 0.08, 0.12, 0.12, 0, 0)])
        LG.pezzo("palo_leva", bm, 0.007, 2, posa=posa_rt(0.1, (piv[0], piv[1] + 0.12, 0)), spigoli=0.004)
        for pa, pb, nm in ((piv, cod, "bilanciere_coda"), (man, piv, "bilanciere_maniglia")):
            bm, ps = trave_fra(pa, pb, 0.08, 0.1); LG.pezzo(nm, bm, 0.006, 0, spigoli=0.003, posa=ps)
        bm = tubo([piv + [0, -0.08, 0], piv + [0, 0.2, 0]], 0.015, 8); solido(LG, "perno_leva", bm, 0, c_ferro(SEME + 901), m_ferro)
        catena(cod - [0, 0, 0.05], cd + [0, 0, 0.02], "catena_coda")
        catena(man - [0, 0, 0.05], man - [0, 0, 0.55], "catena_maniglia")
        LG.pezzo("maniglia", trave(0.28, 0.035, 0.035, centrata=True), 0.004, 0, posa=posa_rt(0, man - [0, 0, 0.6]), spigoli=0.002,
                 extra=lambda P, N, c: LG.mescola(c, smooth(0.08, 0.0, np.abs(P[:, 2])), LG.COL["consumato"], 0.7))
        if due:   # il fabbro tira giù la maniglia: il peso richiude la camera di sopra
            pass
    elif az_costruito == "leva_a_bilanciere_con_catena" and ISOLATO:
        cd = code[0]; zt = max(2.0, cd[2] + 0.8)
        piv = np.array([XF + 0.6, cd[1] - 0.2, zt]); man = np.array([XF + 0.75, YF0 - D - 0.3, zt - 0.3]); cod = np.array([cd[0], cd[1] + 0.1, zt + 0.2])
        bm = LG.tronco([(0, 0.13, 0.13, 0, 0), (zt + 0.08, 0.12, 0.12, 0, 0)])
        LG.pezzo("palo_leva", bm, 0.007, 2, posa=posa_rt(0.05, (piv[0] + 0.12, piv[1], 0)), spigoli=0.004)
        for pa, pb, nm in ((piv, cod, "bilanciere_coda"), (man, piv, "bilanciere_maniglia")):
            bm, ps = trave_fra(pa, pb, 0.08, 0.1); LG.pezzo(nm, bm, 0.006, 0, spigoli=0.003, posa=ps)
        catena(cod - [0, 0, 0.05], cd + [0, 0, 0.02], "catena_coda"); catena(man - [0, 0, 0.05], man - [0, 0, 0.55], "catena_maniglia")
    elif az_costruito == "a_mano_coi_manici":
        for j, cd in enumerate(code):
            if sacco: continue
            # manico a U sulla coda della tavola di sopra (Wareham Forge: U largo quanto la mano)
            b, a = mantici[j]; dirx = np.array([math.cos(a), math.sin(a), 0])
            p0 = cd - dirx * 0.02; p1 = cd - dirx * 0.22 + [0, 0, 0.05]
            ort = np.array([-dirx[1], dirx[0], 0]) * 0.09
            bm = tubo([p0 + ort, p1 + ort, p1 - ort, p0 - ort], 0.016, 8)
            LG.pezzo(f"manico_{j}", bm, 0.004, 0, spigoli=0.0015)
    elif az_costruito == "a_pedale":
        # pedale a tavola incernierato a terra, corda alla coda del mantice attraverso un braccio a muro
        for j, cd in enumerate(code):
            b, a = mantici[j]; dirx = np.array([math.cos(a), math.sin(a), 0])
            pp = cd - dirx * 0.35; pp[2] = 0.0
            LG.pezzo(f"pedale_{j}", trave(0.75, 0.16, 0.035), 0.006, 0, spigoli=0.003, posa=posa_rt(math.atan2(-dirx[1], -dirx[0]) + 0.0, (pp[0], pp[1] - 0.25, 0.03), ang_y=-0.18))
            corda = tubo([cd + [0, 0, 0.02], cd + [0, 0, 0.55], pp + [-dirx[0] * 0.0, -0.25, 0.25]], 0.008, 6)
            solido(LG, f"corda_{j}", corda, 0, lambda P, N, k: np.repeat(SC_(TINTE["canapa"])[None], len(P), 0) * (1 + 0.1 * LG.rumore(P, 90, 3, 1))[:, None], m_fibra)

    # ------------------------------------------------------------------ cappa e canna
    CANNA = None
    if cappa in ("cappa_piramidale_in_muratura", "cappa_di_legno_e_argilla") and not ISOLATO:
        z1, z2, wc, dc = H + rr.uniform(0.85, 1.05), H + rr.uniform(1.7, 1.95), 0.55, 0.45
        mg = 0.1; P0 = [(XF - F / 2 - mg, YF0 - D - mg, z1), (XF + F / 2 + mg - (0.25 if MURETTO else 0), YF0 - D - mg, z1),
                         (XF + wc / 2, YF0 - dc, z2), (XF - wc / 2, YF0 - dc, z2)]
        tc = materia if cappa == "cappa_piramidale_in_muratura" else "argilla"
        facce_c = [("cappa_davanti", P0[0], P0[1], P0[2], P0[3]), ("cappa_sx", (P0[0][0], YF0, z1), P0[0], P0[3], (XF - wc / 2, YF0, z2)),
                   ("cappa_dx", P0[1], (P0[1][0], YF0, z1), (XF + wc / 2, YF0, z2), P0[2])]
        for nm, a, b, c, d in facce_c: MU.trapezio(nm, tc, a, b, c, d, SEME + sum(map(ord, nm)) % 50, ful=ful * 0.9)
        MU.scatola("canna", tc, wc, dc, ALTO_MURO - z2, (XF, YF0 - dc / 2, z2 + (ALTO_MURO - z2) / 2), SEME + 34, senza=("sotto", "dietro"), ful=ful * 0.6, du=0.012)
        if cappa == "cappa_di_legno_e_argilla":     # telaio di travetti sull'orlo della cappa e negli spigoli
            for nm, a, b in (("travetto_davanti", P0[0], P0[1]), ("travetto_sx", (P0[0][0], YF0, z1), P0[0]), ("travetto_dx", P0[1], (P0[1][0], YF0, z1)),
                             ("puntone_sx", P0[0], P0[3]), ("puntone_dx", P0[1], P0[2])):
                bm, ps = trave_fra(a, b, 0.07, 0.07)
                LG.pezzo(nm, bm, 0.006, 0, spigoli=0.003, posa=ps,
                         extra=lambda P, N, c: LG.mescola(c, np.ones(len(P)) * 0.55, np.array([0.02, 0.018, 0.016])))
            # mensole di legno che reggono la cappa sul muro
            for s_ in (-1, 1):
                LG.pezzo(f"mensola_cappa_{s_}", trave(D + mg, 0.08, 0.08), 0.006, 0, spigoli=0.003, posa=posa_rt(-math.pi / 2, (XF + s_ * (F / 2 + mg - 0.05) - (0.25 if (MURETTO and s_ > 0) else 0), YF0, z1 - 0.06)))
        CANNA = {"x": XF, "y": -dc / 2, "larga": wc, "profonda": dc, "z_tetto": ALTO_MURO}
    elif cappa == "cappa_sul_muretto_dell_ugello" and not A_TERRA:
        # cappa stretta appoggiata al muretto: per l'isolato sopra il muretto di dietro, per l'addossato contro il muro
        z1, z2, wc, dc = H + 0.55, H + 1.55, 0.45, 0.38
        yb = YF0 - 0.22 if ISOLATO else YF0; yf = yb - D * 0.6
        P0 = [(XF - F / 2, yf, z1), (XF + F / 2, yf, z1), (XF + wc / 2, yb - dc, z2), (XF - wc / 2, yb - dc, z2)]
        facce_c = [("cappa_davanti", P0[0], P0[1], P0[2], P0[3]), ("cappa_sx", (XF - F / 2, yb, z1), P0[0], P0[3], (XF - wc / 2, yb, z2)),
                   ("cappa_dx", P0[1], (XF + F / 2, yb, z1), (XF + wc / 2, yb, z2), P0[2])]
        if ISOLATO: facce_c.append(("cappa_dietro", (XF + F / 2, yb, z1), (XF - F / 2, yb, z1), (XF - wc / 2, yb, z2), (XF + wc / 2, yb, z2)))
        for nm, a, b, c, d in facce_c: MU.trapezio(nm, materia, a, b, c, d, SEME + sum(map(ord, nm)) % 50, ful=ful)
        if ISOLATO:
            MU.faccia_piana("muretto_alto", materia, (XF - F / 2, yb, H + 0.55), (1, 0, 0), (0, 0, 1), (0, -1, 0), F, 0.0001 + 0.0, SEME + 81)
        MU.scatola("canna", materia, wc, dc, ALTO_MURO - z2, (XF, yb - dc / 2, z2 + (ALTO_MURO - z2) / 2), SEME + 35, senza=("sotto",) if ISOLATO else ("sotto", "dietro"), ful=ful * 0.6, du=0.012)
        CANNA = {"x": XF, "y": yb - dc / 2, "larga": wc, "profonda": dc, "z_tetto": ALTO_MURO}

    # ------------------------------------------------------------------ attrezzi: tenaglie, attizzatoio, paletta, ferro nel fuoco, rastrelliera
    def tenaglie(nome, base, yaw, lung=None, aperte=0.06):
        lung = lung or rr.uniform(0.61, 0.91)                     # V&A: tenaglie 0,61-0,91 m (thread degli oggetti reali)
        pts_a = [[0, -0.012, 0], [lung * 0.22, -0.004, 0], [lung * 0.26, 0.004, 0], [lung, aperte / 2, 0]]
        pts_b = [[0, 0.012, 0], [lung * 0.22, 0.004, 0], [lung * 0.26, -0.004, 0], [lung, -aperte / 2, 0]]
        bm = tubo(pts_a, [0.007, 0.008, 0.008, 0.006], 6); bm2 = tubo(pts_b, [0.007, 0.008, 0.008, 0.006], 6)
        me = bpy.data.meshes.new("_t"); bm2.to_mesh(me); bm2.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.013, matrix=Matrix.Translation((lung * 0.24, 0, 0)))
        return solido(LG, nome, bm, 0, c_ferro(SEME + sum(map(ord, nome)), 0.35), m_ferro, posa=posa_rt(yaw, base))
    def attizzatoio(nome, base, yaw, pitch=0.0):
        bm = tubo([[0, 0, 0], [0.62, 0, 0], [0.7, 0, 0.0], [0.72, 0.04, 0]], 0.0085, 6)
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.018, matrix=Matrix.Translation((-0.01, 0, 0)))
        return solido(LG, nome, bm, 0, c_ferro(SEME + 33, 0.3), m_ferro, posa=posa_rt(yaw, base, ang_y=pitch))
    def paletta(nome, base, yaw):
        bm = tubo([[0, 0, 0], [0.55, 0, 0]], 0.008, 6)
        b2 = trave(0.17, 0.12, 0.004, x0=0.55); me = bpy.data.meshes.new("_p"); b2.to_mesh(me); b2.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)
        return solido(LG, nome, bm, 0, c_ferro(SEME + 34, 0.4), m_ferro, posa=posa_rt(yaw, base))
    if "tenaglie_e_attizzatoi_sul_bordo" in addosso and not A_TERRA:
        tenaglie("tenaglie_bordo", (XF - F / 2 + 0.15, YF0 - D - 0.05, TOP + 0.012), 0.35 + rr.normal(0, 0.15))
        attizzatoio("attizzatoio", (XF + F * 0.1, YF0 - D - 0.12, TOP + 0.01), 1.4 + rr.normal(0, 0.1))
    elif "tenaglie_e_attizzatoi_sul_bordo" in addosso:
        tenaglie("tenaglie_bordo", (XF - F / 2 - 0.3, YC - 0.4, 0.012), 0.2); attizzatoio("attizzatoio", (XF + 0.3, YC - F / 2 - 0.25, 0.012), 1.2)
    if "ferro_nel_fuoco" in addosso:
        # barra da lavorare: punta nel fuoco, arroventata (giallo-arancio), coda fuori dal bordo
        p_in = FUOCO + [0.02, 0.0, 0.05]; p_out = np.array([FUOCO[0] - 0.15, YF0 - D - 0.35, TOP + 0.08])
        bm = tubo([p_out, p_in], 0.011, 6)
        def caldo(P, N, k):
            d = np.linalg.norm(P - p_in, axis=1); t = smooth(0.3, 0.02, d)
            c = c_ferro(SEME + 35, 0.2)(P, N, k)
            g = SC_(TINTE["ferro_rovente"])[None] * (0.6 + 0.4 * t[:, None]); return c * (1 - t[:, None]) + g * t[:, None]
        solido(LG, "ferro_nel_fuoco", bm, 0, caldo, materiale_vertici(LG, "ferro_caldo", None, 0.5, 0.3, 2.5 if fuoco != "spento" else 0.0))
        if fuoco == "spento": R.avvisi.append("ferro nel fuoco tolto: fuoco spento")
    if "mensola_o_ferri_per_gli_attrezzi" in parti:
        # rastrelliera di ferro a muro (o barra sul fianco del focolare) con tenaglie e attizzatoi appesi
        if not ISOLATO:
            xr = XF - F / 2 - 0.5; zr = 1.45
            bm = tubo([[xr - 0.35, -0.05, zr], [xr + 0.35, -0.05, zr]], 0.011, 6)
            for s_ in (-1, 1): bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.012, radius2=0.012, depth=0.07, matrix=Matrix.Translation((xr + s_ * 0.33, -0.02, zr)) @ Matrix.Rotation(math.pi / 2, 4, "X"))
            solido(LG, "rastrelliera", bm, 0, c_ferro(SEME + 36, 0.5), m_ferro)
            for k in range(int(rr.integers(2, 5))):
                x_ = xr - 0.28 + 0.18 * k
                tenaglie(f"tenaglie_appese_{k}", (x_, -0.07, zr + 0.02), 0.0, rr.uniform(0.61, 0.85), 0.02).rotation_euler = (0, math.pi / 2, 0) if False else (0, 0, 0)
                o = bpy.data.objects[f"tenaglie_appese_{k}"]
                P, N = LG.leggi(o); Q = P - [x_, -0.07, zr + 0.02]; Q = ruota(Q, "y", math.pi / 2 - 0.05 * k); LG.scrivi(o, Q + [x_, -0.07, zr + 0.02])
        else:
            xr = XF + F / 2 + 0.03
            bm = tubo([[xr, YF0 - D + 0.1, H - 0.08], [xr, YF0 - 0.3, H - 0.08]], 0.011, 6); solido(LG, "barra_attrezzi", bm, 0, c_ferro(SEME + 36, 0.5), m_ferro)
            for k in range(3):
                tenaglie(f"tenaglie_appese_{k}", (xr + 0.02, YF0 - D + 0.2 + 0.18 * k, H - 0.06), 0.0, rr.uniform(0.61, 0.8), 0.02)
                o = bpy.data.objects[f"tenaglie_appese_{k}"]; P, N = LG.leggi(o); c0 = np.array([xr + 0.02, YF0 - D + 0.2 + 0.18 * k, H - 0.06])
                LG.scrivi(o, ruota(P - c0, "y", math.pi / 2) + c0)
    if "secchiello_e_aspersorio" in parti:
        # secchiello d'acqua sul piano o a terra e scopetta di rametti per bagnare il carbone attorno al fuoco (HMS 303)
        sx, sy, sz = (XF - F / 2 + 0.12, YF0 - D + 0.2, TOP) if not A_TERRA else (XF - F / 2 - 0.35, YC + 0.2, 0.0)
        for i_, bm in enumerate(doghe(sx, sy, 0.095, 0.11, 0.18, 10, SEME + 40, z0=sz, spess=0.012)):
            LG.pezzo(f"secchiello_doga_{i_}", bm, 0.004, 2, spigoli=0.001)
        for zz in (0.04, 0.14):
            r_ = 0.097 + (0.11 - 0.095) * zz / 0.18 + 0.004
            bm = tubo([[sx + r_ * math.cos(a), sy + r_ * math.sin(a), sz + zz] for a in np.linspace(0, 2 * math.pi, 25)], 0.004, 5)
            solido(LG, f"secchiello_cerchio_{zz}", bm, 0, c_ferro(SEME + 41, 0.6), m_ferro)
        MU.faccia_piana("secchiello_acqua", "terra", (sx - 0.1, sy - 0.1, sz + 0.15), (1, 0, 0), (0, 1, 0), (0, 0, 1), 0.2, 0.2, SEME + 42,
                        maschera=None, extra=lambda U, V, d, c: (d * 0, c * 0 + lin(TINTE["acqua_scura"])), )
        rametti = tubo([[sx + 0.05, sy, sz + 0.02], [sx - 0.02, sy - 0.05, sz + 0.45]], 0.012, 6)
        LG.pezzo("aspersorio_manico", rametti, 0.004, 2, spigoli=0.001)
        for k in range(9):
            a = 2 * math.pi * k / 9; tip = np.array([sx + 0.05 + 0.04 * math.cos(a), sy + 0.04 * math.sin(a), sz + 0.03])
            bm = tubo([[sx + 0.05, sy, sz + 0.09], tip + [0.01 * math.cos(a), 0.01 * math.sin(a), -0.07]], 0.003, 4)
            solido(LG, f"rametto_{k}", bm, 0, lambda P, N, k_: np.repeat(SC_(TINTE["rametti"])[None], len(P), 0), m_fibra)

    # ------------------------------------------------------------------ tinozza dal lato del fabbro (coerenza tinozza_a_portata)
    TX, TY = XF - F / 2 - 0.15 - TD / 2, YF0 - D + 0.15 + TD / 2 * 0.2
    if ISOLATO: TX, TY = XF - F / 2 - 0.2 - TD / 2, YC
    if A_TERRA: TX, TY = XF - F / 2 - 0.35 - TD / 2, YC - 0.3
    if tinozza in ("mezza_botte", "tino_di_doghe"):
        alta = TD * (0.6 if tinozza == "mezza_botte" else 1.05); r0 = TD / 2 * (0.9 if tinozza == "mezza_botte" else 0.95); r1 = TD / 2
        n_d = int(14 + 6 * TD)
        for i_, bm in enumerate(doghe(TX, TY, r0, r1, alta, n_d, SEME + 600, spess=0.022, rigonfia=0.012 if tinozza == "mezza_botte" else 0.0)):
            LG.pezzo(f"tinozza_doga_{i_}", bm, 0.005, 2, spigoli=0.0015,
                     extra=lambda P, N, c: LG.mescola(c, smooth(alta * 0.6, alta * 0.95, P[:, 2]) * 0 + smooth(0.0, 0.15, P[:, 2] * 0) * 0, LG.COL["sporco"]))
        for zz in ((0.06, alta * 0.5, alta - 0.05) if tinozza == "tino_di_doghe" else (0.05, alta - 0.06)):
            r_ = r0 + (r1 - r0) * zz / alta + (0.012 * math.sin(math.pi * zz / alta) if tinozza == "mezza_botte" else 0) + 0.004
            bm = LG.tronco([(0, 0.04, 0.004, 0, 0)]) if False else None
            bm = tubo([[TX + r_ * math.cos(a), TY + r_ * math.sin(a), zz] for a in np.linspace(0, 2 * math.pi, 41)], 0.006, 5)
            solido(LG, f"tinozza_cerchio_{zz:.2f}", bm, 0, c_ferro(SEME + 610, 0.75), m_ferro)
        rw = r0 + (r1 - r0) * 0.9 - 0.02
        bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=40, radius=rw)
        def acqua(P, N, k):
            n = LG.rumore(P * [1, 1, 0], 25, n=4, seme=SEME + 620)
            c = np.repeat(SC_(TINTE["acqua_scura"])[None], len(P), 0) * (1 + 0.2 * n)[:, None]
            # velo di scaglie e cenere che galleggia (acqua della tinozza del fabbro, canonico)
            return LG.mescola(c, smooth(0.5, 1.0, LG.rumore(P * [1, 1, 0], 60, 3, SEME + 621)), SC_(TINTE["cenere"]) * 0.6, 0.6)
        solido(LG, "tinozza_acqua", bm, 0, acqua, m_acqua, posa=posa_rt(0, (TX, TY, alta * 0.85)))
        bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=24, radius=r0 - 0.02)
        LG.pezzo("tinozza_fondo", LG.cilindro(r0 - 0.021, 0.0, 0.03, 24), 0.005, 2, posa=posa_rt(0, (TX, TY, 0.015)))
    elif tinozza == "vasca_di_pietra":
        L_, W_, Hh = TD * 1.3, TD * 0.75, 0.55
        MU.scatola("vasca", "pietra_squadrata" if materia == "pietra_squadrata" else "pietra_locale", L_, W_, Hh, (TX, TY, Hh / 2), SEME + 630, senza=("sotto", "sopra"))
        sp = 0.08
        for nm, O, ax, ay, an, a, b in (("vasca_orlo_d", (TX - L_ / 2, TY - W_ / 2, Hh), (1, 0, 0), (0, 1, 0), (0, 0, 1), L_, sp),
                                         ("vasca_orlo_t", (TX - L_ / 2, TY + W_ / 2 - sp, Hh), (1, 0, 0), (0, 1, 0), (0, 0, 1), L_, sp),
                                         ("vasca_orlo_s", (TX - L_ / 2, TY - W_ / 2 + sp, Hh), (1, 0, 0), (0, 1, 0), (0, 0, 1), sp, W_ - 2 * sp),
                                         ("vasca_orlo_x", (TX + L_ / 2 - sp, TY - W_ / 2 + sp, Hh), (1, 0, 0), (0, 1, 0), (0, 0, 1), sp, W_ - 2 * sp)):
            MU.faccia_piana(nm, "lastra_pietra", O, ax, ay, an, a, b, SEME + sum(map(ord, nm)) % 90)
        for nm, O, ax, an, a in (("vasca_dentro_d", (TX - L_ / 2 + sp, TY - W_ / 2 + sp, 0.1), (1, 0, 0), (0, 1, 0), L_ - 2 * sp),
                                  ("vasca_dentro_t", (TX + L_ / 2 - sp, TY + W_ / 2 - sp, 0.1), (-1, 0, 0), (0, -1, 0), L_ - 2 * sp),
                                  ("vasca_dentro_s", (TX - L_ / 2 + sp, TY + W_ / 2 - sp, 0.1), (0, -1, 0), (1, 0, 0), W_ - 2 * sp),
                                  ("vasca_dentro_x", (TX + L_ / 2 - sp, TY - W_ / 2 + sp, 0.1), (0, 1, 0), (-1, 0, 0), W_ - 2 * sp)):
            MU.faccia_piana(nm, "pietra_locale", O, ax, (0, 0, 1), an, a, Hh - 0.1, SEME + sum(map(ord, nm)) % 90,
                            extra=lambda U, V, d, c: (d, c * (1 - 0.55 * smooth(Hh - 0.25, 0.0, V))[..., None]))      # bagnato sotto il pelo
        solido(LG, "vasca_acqua", trave(L_ - 2 * sp, W_ - 2 * sp, 0.002, centrata=True), 0, lambda P, N, k: np.repeat(SC_(TINTE["acqua_scura"])[None], len(P), 0) * (1 + 0.15 * LG.rumore(P, 25, 3, 5))[:, None], m_acqua,
               posa=posa_rt(0, (TX, TY, Hh - 0.12)))

    # ------------------------------------------------------------------ carbone di scorta
    CX, CY = (XF + F / 2 + 0.5, YF0 - D - 0.55) if not ISOLATO else (XF + F / 2 + 0.7, YC - 0.4)
    if not A_TERRA and not ISOLATO and az_costruito == "leva_a_bilanciere_con_catena": CX = XF + F / 2 + LM * 0.6; CY = YF0 - D - 0.55
    if carbone == "mucchio_a_terra":
        carboni = []; g = np.random.default_rng(SEME + 700); rC = rr.uniform(0.28, 0.42)
        for k in range(110):
            a = g.uniform(0, 2 * math.pi); d = rC * math.sqrt(g.random()); zz = 0.02 + (rC * 0.8) * (1 - d / rC) ** 1.3 * g.uniform(0.75, 1.0)
            bm = sasso(g.uniform(0.02, 0.04), SEME + 700 + k, (1.3, 1, 0.8), sub=1)
            carboni.append(solido(LG, f"scorta_{k}", bm, 0, lambda P, N, kk, s=k: LG.mescola(np.repeat(SC_(TINTE["carbone"])[None], len(P), 0) * (1 + 0.25 * LG.rumore(P, 80, 3, s))[:, None],
                                                                                        np.clip(-kk * 6, 0, 1), SC_(TINTE["carbone_lucido"]), 0.5), m_carbone,
                                  posa=posa_rt(g.uniform(0, 6), (CX + d * math.cos(a), CY + d * math.sin(a), zz), ang_x=g.uniform(-0.6, 0.6))))
        bm = sasso(rC * 0.92, SEME + 799, (1, 1, 0.55), sub=3)
        carboni.append(solido(LG, "scorta_nucleo", bm, 0.01, lambda P, N, k: np.repeat(SC_(TINTE["carbone"])[None], len(P), 0) * 0.85, m_carbone, posa=posa_rt(0, (CX, CY, -0.05))))
        unisci_maglie(carboni, "carbone_di_scorta")
    elif carbone in ("cesta", "cassone_di_tavole", "sacchi"):
        if carbone == "cesta":
            # cesta di vimini intrecciati (verghe di nocciolo) piena di carbone
            rB, hB = 0.26, 0.38; bm = bmesh.new(); anelli = []
            for zi in range(16):
                z = hB * zi / 15; r_ = rB * (0.82 + 0.18 * zi / 15)
                anelli.append([bm.verts.new((r_ * math.cos(2 * math.pi * k / 48), r_ * math.sin(2 * math.pi * k / 48), z)) for k in range(48)])
            for A, B in zip(anelli[:-1], anelli[1:]):
                for k in range(48): bm.faces.new((A[k], A[(k + 1) % 48], B[(k + 1) % 48], B[k]))
            bm.faces.new(list(reversed(anelli[0])))
            def vimini(P, N, k):
                a = np.arctan2(P[:, 1], P[:, 0]); z = P[:, 2]
                trama = (np.sin(a * 24) * np.sin(z * 2 * math.pi / 0.035) > 0)
                c = np.where(trama[:, None], SC_(TINTE["vimini"]), SC_(TINTE["vimini"]) * 0.68)
                return c * (1 - 0.35 * smooth(hB * 0.5, 0, z) * USURA)[:, None]
            def gonfia(P, N):
                a = np.arctan2(P[:, 1], P[:, 0]); z = P[:, 2]
                return P + N * (0.006 * np.sin(a * 24) * np.sin(z * 2 * math.pi / 0.035))[:, None]
            o = solido(LG, "cesta", bm, 0, vimini, m_fibra, posa=posa_rt(0, (CX, CY, 0)), locale=None)
            sd = o.modifiers.new("sp", "SOLIDIFY"); sd.thickness = 0.012; LG.applica(o)
            pezzetti(CX, CY, hB * 0.85, rB * 0.85, 45, SEME + 710, 0.0, 0.1); unisci_maglie([o2 for o2 in bpy.data.objects if o2.name.startswith(f"carbone_{SEME + 710}_")], "carbone_cesta")
        elif carbone == "cassone_di_tavole":
            Lc, Wc, Hc = 0.8, 0.5, 0.45
            for nome_, lung, cen, rot in (("d", Lc, (CX, CY - Wc / 2, Hc / 2), 0.0), ("t", Lc, (CX, CY + Wc / 2, Hc / 2), 0.0),
                                          ("s", Wc, (CX - Lc / 2, CY, Hc / 2), math.pi / 2), ("x", Wc, (CX + Lc / 2, CY, Hc / 2), math.pi / 2)):
                LG.pezzo(f"cassone_{nome_}", trave(lung, 0.03, Hc, centrata=True), 0.006, 0, spigoli=0.003, posa=lambda P, c=cen, r=rot: posa_rt(r, c)(P))
            pezzetti(CX, CY, Hc * 0.8, 0.22, 50, SEME + 711, 0.0, 0.09)
        else:
            sacchi = []
            for k in range(2):
                Rs, Hs = rr.uniform(0.2, 0.24), rr.uniform(0.58, 0.7)
                ps = posa_rt(rr.uniform(0, 6), (CX + k * 0.44, CY + k * 0.1, 0.0))
                sacchi.append(solido(LG, f"sacco_{k}", sacco_bm(Rs, Hs, SEME + 730 + k, grumi=1.0), 0,
                                     colore_tela(TINTE.get("tela_canapa", [0.6, 0.53, 0.41]), SEME + 731 + k, sporco=TINTE["carbone"], sporco_forza=0.5,
                                                 polvere=TINTE["carbone"], polvere_forza=0.55), m_fibra, posa=ps))
                sacchi.append(solido(LG, f"sacco_{k}_spago", legatura_bm(Rs, Hs), 0, lambda P, N, kk: np.repeat(SC_([0.45, 0.38, 0.27])[None], len(P), 0), m_fibra, posa=ps))
            pezzetti(CX + 0.2, CY - 0.3, 0.0, 0.18, 30, SEME + 712, 0.0, 0.04)

    # ------------------------------------------------------------------ cocci caduti sotto l'orlo sbrecciato
    for j, (x_, w_) in enumerate(SBRECCIATURE[:4]):
        bm = sasso(w_ * 0.25, SEME + 800 + j, (1.2, 1, 0.6), sub=1)
        solido(LG, f"coccio_{j}", bm, 0, c_pietra(SEME + 800 + j), m_pietra, posa=posa_rt(rr.uniform(0, 6), (x_ + rr.normal(0, 0.05), YF0 - D - rr.uniform(0.08, 0.3), 0.012)))
    if decoro == "ferro_di_cavallo_appeso" and not ISOLATO:
        pts = [[0.07 * math.cos(a), 0, 0.08 * math.sin(a) + 0.0] for a in np.linspace(-0.35, math.pi + 0.35, 16)]
        bm = tubo(pts, 0.009, 6); solido(LG, "ferro_di_cavallo", bm, 0, c_ferro(SEME + 37, 0.7), m_ferro, posa=posa_rt(0, (XF + 0.9, -0.03, 2.1)))
    if CARBONILE:
        pezzetti(CARBONILE[0], CARBONILE[1], 0.0, min(CARBONILE[2], CARBONILE[3]) * 0.45, 60, SEME + 720, 0.0, 0.18)

    # ------------------------------------------------------------------ salva e registra
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "forgia.blend"))
    REG = json.load(open(os.path.join(CARTELLA_REGOLE, "forgia.json"), encoding="utf-8")); G = REG["variabili"]["gruppi"]
    valori = {"focolare": focolare, "mantice": mantice, "cappa": cappa, "tinozza": tinozza, "posizione": posizione, "azionamento": azionamento,
              "parti": parti or ["nessuna"], "fuoco": fuoco, "addosso": addosso or ["niente"], "segni": segni or ["nessuno"], "carbone": carbone,
              "materia": materia, "legno_del_mantice": legno_m, "decoro": decoro}
    def voce(nome, v):
        st = "costruito"
        if nome == "azionamento" and v == "ruota_idraulica": st = "non costruibile (ferriera): costruita la leva"
        return {"variabile": G[nome], "valore": v, "stato": st, "valori_non_costruibili": ["ruota_idraulica"] if nome == "azionamento" else []}
    R.registro["variabili"] = {k: voce(k, v) for k, v in valori.items() if k in G}
    t_ = lambda s: (s or "").replace("_", " ")
    righe = [f"{t_(focolare)} {F:.2f}×{D:.2f} m, alto {H:.2f} · {t_(materia)}",
             f"mantice {t_(mantice)} {LM:.2f} m · {t_(azionamento)}",
             f"{t_(cappa)} · tinozza: {t_(tinozza)} · carbone: {t_(carbone)}",
             ", ".join(t_(x) for x in (segni or [])) or f"fuoco {t_(fuoco)}"]
    ingombro = [LARGO, FONDO + (0.45 if not ISOLATO else 0), ALTO_MURO + 0.45]
    AG = aggancio([F + LM + 0.9, max(D, WM) + 0.2, ALTO_MURO] if not ISOLATO else [max(F, WM) + 1.2, LM + 0.75 + D, ALTO_MURO], "muro" if not ISOLATO else "libero",
                  canna=CANNA, lavoro=1.5, foro_nel_tetto=(cappa == "nessuna_fumo_dal_tetto"),
                  incudine={"x": round(INCUDINE[0], 3), "y": round(INCUDINE[1], 3), "altezza_lavoro_m": [0.6, 0.8], "nota": "pezzo del thread degli attrezzi: corpo basso 0,20-0,48 m sul ceppo"},
                  focolare={"x": round(XF, 3), "y": round(YC, 3), "largo": round(F, 3), "fondo": round(D, 3), "alto": round(H, 3)})
    json.dump({"seme": SEME, "tipo": focolare, "regole": R.registro, "avvisi": list(R.avvisi), "righe_pezzo": [x for x in righe if x.strip(" ·")],
               "ingombro_m": [round(x, 2) for x in ingombro], "aggancio": AG},
              open(os.path.join(OUT, "forgia.json"), "w"), indent=1, ensure_ascii=False, default=float)
    print("FORGIA OK", focolare, posizione, mantice, azionamento, cappa, tinozza, carbone, materia, segni)
