# Forma della macrocategoria LUME (O12222 pezzo singolo, O1215 cavo con manico): qualcosa che brucia (stoppino in olio
# o grasso, candela, torcia, schegge di resinosa) e qualcosa che lo regge (piede, manico, gancio, catena, staffa).
# Tipi dalla scheda delle variabili (ricerca-reale/schede-variabili/lume.json, mappata in regole/lume.json):
# lucerna a olio aperta, lampada a grasso di pietra, candela di sego su bugia, candeliere, lanterna di corno,
# portatorcia a muro, lampada appesa a catena, lampadario a corona, braciere di resinosa, torcia.
# Altre variabili: luce (spenta/accesa), punte (una, due-tre, molte), appiglio (piede, manico ad anello, gancio, punta
# da muro), cera (colature), fuliggine (macchia sul muro), posizione (sul tavolo, nella nicchia, appeso, al muro,
# a terra), materia (terracotta, ferro, ottone/bronzo, argento, legno).
# Ogni lume porta con sé il suo appoggio vero (piano del tavolo, muro con la nicchia, trave col gancio, muro, pavimento):
# niente pezzi che galleggiano. Asse Z in alto, davanti = -Y; lati del modello: destra = -X, sinistra = +X.
# Asimmetrie e danni solo con un motivo nel registro DIFETTI (fumo, colature, ammaccature, corno spaccato).
import bpy, bmesh, math, json, os
import numpy as np
from mathutils import Matrix
from legno import *
import legno
from regole import CARTELLA_REGOLE
exec(open(os.path.join(os.path.dirname(__file__), "attrezzi_geo.py"), encoding="utf-8").read())

def _matd(nome): return json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", nome + ".json"), encoding="utf-8"))
def _mat(nome): return {k: lin(v) for k, v in _matd(nome)["colori"].items()}
TIN = _mat("tinte-contenuti_e_segni"); TER = _mat("stoviglia-terracotta_grezza")
PIE = [lin(t) for t in _matd("pietra-calcare-chiaro")["tinte"]]; TERRA = [lin(t) for t in _matd("terra-battuta-bruna")["tinte"]]
# metalli: il colore è il riflesso (F0) lineare per materia «metallo» (ricerca-reale/usura/colori/colori-materiali.json,
# metalli); il ferro del fabbro è quasi sempre coperto dalla scaglia nera di forgia, nudo solo dove si strofina
METALLI = {
    "ferro": {"base": np.array([0.16, 0.155, 0.15]), "chiaro": np.array([0.46, 0.445, 0.43]), "patina": lin([0.42, 0.22, 0.1])},
    "ottone_bronzo": {"base": np.array([0.62, 0.46, 0.2]), "chiaro": np.array([0.9, 0.74, 0.4]), "patina": lin([0.24, 0.42, 0.34])},
    "argento": {"base": np.array([0.72, 0.71, 0.69]), "chiaro": np.array([0.95, 0.94, 0.92]), "patina": np.array([0.16, 0.15, 0.14])},
}

TIPO = R.scheda("tipo") or "candeliere"; LUCE = R.scheda("luce") or "accesa"; PUNTE = R.scheda("punte") or "una"
APP = R.scheda("appiglio") or "piede"; CERA = R.scheda("cera") or "nessuna"; FUL = R.scheda("fuliggine") or "nessuna"
POS = R.scheda("posizione") or "sul_tavolo"; MATE = R.scheda("materia") or "ferro"
_var = R.registro.get("variabili", {})
def non_si_applica(g, perche):
    if g in _var: _var[g]["stato"] = f"non si applica: {perche}"
def nota(g, testo):
    if g in _var: _var[g]["nota"] = testo
RR = R.caso("lume"); LUS = float(R.lusso if R.lusso is not None else 0.2)
ACCESA = LUCE == "accesa"
M = {"tipo": TIPO}

# ---------------------------------------------------------------- coerenze (la scelta del master può averle scavalcate)
MAT_AMMESSE = {"lucerna_a_olio_aperta": ["terracotta", "ferro", "ottone_bronzo"], "lampada_a_grasso_di_pietra": [],
               "candela_di_sego_su_bugia": ["ferro", "ottone_bronzo", "terracotta", "legno", "argento"],
               "candeliere": ["ferro", "ottone_bronzo", "argento", "legno"], "lanterna_di_corno": ["ferro", "ottone_bronzo"],
               "portatorcia_a_muro": ["ferro"], "lampada_appesa_a_catena": ["ottone_bronzo", "ferro", "argento"],
               "lampadario_a_corona": ["ferro", "legno", "ottone_bronzo"], "braciere_di_resinosa": ["ferro"], "torcia_in_mano": ["legno"]}
am = MAT_AMMESSE[TIPO]
if not am: non_si_applica("materia", "è un blocco di pietra scavato"); MATE = "pietra"
elif MATE not in am:
    non_si_applica("materia", f"{MATE} non si usa per questo lume: {am[0]}"); MATE = am[0]
APP_AMMESSI = {"lucerna_a_olio_aperta": ["piede", "manico_ad_anello", "gancio"], "lampada_a_grasso_di_pietra": ["piede", "manico_ad_anello"],
               "candela_di_sego_su_bugia": ["manico_ad_anello", "piede"], "candeliere": ["piede", "punta_da_muro", "gancio"],
               "lanterna_di_corno": ["manico_ad_anello", "gancio"], "portatorcia_a_muro": ["punta_da_muro"],
               "lampada_appesa_a_catena": ["gancio"], "lampadario_a_corona": ["gancio"], "braciere_di_resinosa": ["piede", "punta_da_muro"],
               "torcia_in_mano": ["piede"]}
if APP not in APP_AMMESSI[TIPO]:
    non_si_applica("appiglio", f"«{APP}» non è un modo di reggere questo lume"); APP = APP_AMMESSI[TIPO][0]
# l'appiglio decide la posizione possibile (punta da muro → al muro; gancio della lucerna → al muro o appeso)
if APP == "punta_da_muro" and POS != "al_muro" and TIPO in ("candeliere", "braciere_di_resinosa"):
    if TIPO == "braciere_di_resinosa" and POS == "a_terra": APP = "piede"
    else: non_si_applica("appiglio", "la punta da muro si pianta nel muro: qui il lume non è al muro"); APP = "piede"
if TIPO == "candeliere" and POS == "al_muro" and APP == "piede": APP = "punta_da_muro"; nota("appiglio", "al muro il candeliere è una punta piantata nel muro")
if TIPO == "braciere_di_resinosa" and POS == "al_muro": APP = "punta_da_muro"
if TIPO == "lucerna_a_olio_aperta" and POS == "al_muro":
    if MATE == "terracotta": nota("materia", "al muro la lucerna è di ferro, appesa a un gancio (lucerna a becco)"); MATE = "ferro"
    APP = "gancio"
if TIPO == "lucerna_a_olio_aperta" and APP == "gancio" and MATE == "terracotta": APP = "manico_ad_anello"; non_si_applica("appiglio", "la terracotta non ha il gancio di ferro")
if TIPO == "lanterna_di_corno" and POS == "appeso": APP = "manico_ad_anello"
if TIPO == "torcia_in_mano":
    if POS in ("sul_tavolo", "a_terra", "nella_nicchia") and ACCESA:
        non_si_applica("luce", "una torcia posata non si lascia accesa"); ACCESA = False; LUCE = "spenta"
    nota("posizione", "senza la mano degli abitanti la torcia è posata (o appoggiata al muro)")
if PUNTE != "una" and TIPO in ("candela_di_sego_su_bugia", "lanterna_di_corno", "torcia_in_mano", "portatorcia_a_muro"):
    non_si_applica("punte", "questo lume ha un solo fuoco"); PUNTE = "una"
if CERA == "colature" and TIPO not in ("candela_di_sego_su_bugia", "candeliere", "lanterna_di_corno", "lampadario_a_corona"):
    non_si_applica("cera", "niente candela: niente colature"); CERA = "nessuna"
if FUL == "macchia_sul_muro" and POS in ("sul_tavolo", "a_terra"):
    non_si_applica("fuliggine", "senza muro vicino il fumo non lascia la macchia"); FUL = "nessuna"
if FUL == "macchia_sul_muro" and not ACCESA: nota("fuliggine", "spento ora, ma la macchia resta dalle sere prima")
MET = METALLI.get(MATE, METALLI["ferro"])
SEGO = LUS < 0.55                               # sopra il patrizio candele di cera d'api
COL_CANDELA = TIN["sego"] if SEGO else TIN["cera_api"]
RUGG = R.segno("ruggine") if MATE == "ferro" or TIPO in ("portatorcia_a_muro", "braciere_di_resinosa", "lanterna_di_corno", "lampadario_a_corona") else None
VERD = R.segno("verderame") if MATE in ("ottone_bronzo", "argento") else None
N_AMM = R.conta("ammaccature") if MATE in ("ottone_bronzo", "argento", "ferro") and TIPO in ("lampada_appesa_a_catena", "candela_di_sego_su_bugia", "lanterna_di_corno") else 0
difetto("lume", f"{TIPO.replace('_', ' ')} di {MATE.replace('_', ' ')}, {'acceso' if ACCESA else 'spento'}", "tipo e variabili dalla scheda delle variabili")

# ---------------------------------------------------------------- posa: tutto il lume sta sul suo appoggio
OFF = np.zeros(3)
def mondo(P): return P + OFF
FIAMME = []                     # (centro locale, alto) per luce e fuliggine
APPOGGIO = []                   # parti del lume che toccano l'appoggio
SPEC = []                       # (parte, [appoggi]) quando parti diverse toccano appoggi diversi
SPESS = R.misura("spessore_ferro")

def tinta_metallo(P, N, c):
    """Ferro: scaglia nera, nudo e più chiaro dove si strofina (spigoli, curvatura negativa la dà già dipingi_oggetto),
    ruggine fine nei cavi e in basso. Ottone e argento: lucido sui rilievi, verde e scuro nei cavi."""
    if MATE == "ferro" or MET is METALLI["ferro"]:
        if RUGG: c = mescola(c, smooth(0.35, 0.85, rumore(P, 70, 3, 501)) * smooth(0.25, 0.85, rumore(P, 9, 3, 503)), METALLI["ferro"]["patina"], 0.7 * RUGG)
    else:
        if VERD: c = mescola(c, smooth(0.55, 0.9, rumore(P, 55, 3, 505)) * smooth(0.3, 0.9, rumore(P, 8, 3, 507)), MET["patina"], 0.55 * VERD)
        c = c * (1 - 0.18 * smooth(0.2, 0.9, rumore(P, 12, 3, 509)))[:, None]
    return c

def metallo(nome, bm, vox, extra=None, unito=(), colore=None, locale=None, foglio=None):
    pezzo(nome, bm, vox, 2, smusso=0.0, spigoli=0.0, materia="metallo", colore=MET["base"] if colore is None else colore,
          extra=extra or tinta_metallo, posa=mondo, locale=locale, foglio=foglio)
    if unito: unisci(nome, *unito)

def stoppino(nome, base, verso, lungo, unito, nuovo=False):
    """Stoppino: filo ritorto che esce dal combustibile, annerito e piegato in punta; ritorna la punta."""
    base = np.asarray(base, float); verso = np.asarray(verso, float) / np.linalg.norm(verso)
    t = np.linspace(0, 1, 9); piega = np.array([0.2, 0.0, 0.0]) * lungo
    P = base[None] + np.outer(t, verso) * lungo + np.outer(t ** 2, piega)
    pezzo(nome, tubo(P, 0.0011 + 0.0006 * (1 - t), 6), 0.0006, 2, smusso=0.0, spigoli=0.0, materia="oggetto",
          colore=TIN["stoppino_nuovo"] if nuovo else TIN["stoppino"], posa=mondo,
          extra=lambda P_, N_, c: mescola(c, smooth(base[2] + lungo * 0.3, base[2] + lungo, P_[:, 2]), TIN["carbonizzato"], 1.0) if not nuovo else c)
    unisci(nome, *unito); return P[-1]

def candela(nome, base, d, h, unito, inclina=None, fiamma_alta=None, seme=0):
    """Candela a immersione: leggermente rastremata, conca in cima con l'orlo irregolare; colature se CERA, stoppino,
    fiamma se accesa. Ritorna la punta della fiamma (o dello stoppino)."""
    base = np.asarray(base, float); r = d / 2; g = np.random.default_rng(SEME_P * 13 + seme)
    usata = h < 0.09
    prof = [(0.0, r * 1.0), (h * 0.3, r * 0.99), (h * 0.7, r * 0.965), (h - 0.004, r * 0.95), (h, r * 0.9), (h - 0.002, r * 0.72), (h - 0.006, r * 0.32), (h - 0.0065, 0.0)]
    bm = girato(prof, 28)
    inc = inclina if inclina is not None else 0.0
    def _cl(P, N):
        top = smooth(h - 0.008, h, P[:, 2]); P[:, 2] += top * 0.0025 * rumore(P, 90, 3, 601 + seme)     # orlo della conca irregolare
        P[:, 0] += inc * (P[:, 2] / h) ** 2 * h                                                        # piegata dal caldo
        return P + base
    COLS = COL_CANDELA * (0.94 + 0.06 * g.random())
    def _cc(P, N, c):
        c = mescola(c, smooth(0.3, 0.9, rumore(P, 25, 3, 603 + seme)) * 0.4, TIN["sego_vecchio"] if SEGO else TIN["cera_api"] * 0.85, 0.5)
        return mescola(c, smooth(base[2] + h - 0.012, base[2] + h, P[:, 2]) * (1 - smooth(0.0, 0.002, np.hypot(P[:, 0] - base[0], P[:, 1] - base[1]) - r * 0.85)) * 0.6, TIN["fuliggine"], 0.4 if ACCESA else 0.0)
    pezzo(nome, bm, max(0.0007, d / 26), 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=COLS, locale=_cl, extra=_cc, posa=mondo)
    unisci(nome, *unito)
    cima = base + np.array([inc * h, 0, h - 0.006])
    if CERA == "colature":
        n = int(g.integers(2, 6));
        for k in range(n):
            a = g.uniform(0, 2 * math.pi); L = g.uniform(0.15, 0.85) * min(h, 0.12); w = g.uniform(0.0016, 0.003)
            zs = np.linspace(h - 0.001, h - L, 10); ofs = np.sin(np.linspace(0, 2, 10) * g.uniform(0.5, 2)) * 0.15
            pts = np.c_[(r * 0.99 + w * 0.3) * np.cos(a + ofs * w / r), (r * 0.99 + w * 0.3) * np.sin(a + ofs * w / r), zs]
            pts[:, 0] += inc * (zs / h) ** 2 * h
            rr = w * (0.7 + 0.5 * np.linspace(0, 1, 10) ** 3)                                     # si ingrossa in fondo (goccia)
            pezzo(f"{nome}_colatura_{k + 1}", tubo(pts + base, rr, 8), 0.0007, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=COLS * 1.02, posa=mondo)
            unisci(f"{nome}_colatura_{k + 1}", nome)
        difetto(nome, f"{n} colature di {'sego' if SEGO else 'cera'} lungo la candela", "il sego che fonde trabocca dalla conca e cola raffreddando")
    punta = stoppino(f"{nome}_stoppino", cima - np.array([0, 0, 0.003]), [0.05, 0.0, 1.0], 0.009 if ACCESA else 0.007, [nome], nuovo=(not ACCESA and not usata and g.random() < 0.3))
    if ACCESA:
        fa = fiamma_alta or R.misura("fiamma_candela") * (1.15 if SEGO else 0.9)
        fiamma(f"{nome}_fiamma", punta - np.array([0, 0, 0.004]), fa, fa * 0.36, mondo, piega=(g.normal(0, 0.002), g.normal(0, 0.002)), seme=SEME_P + seme, unito=[f"{nome}_stoppino"])
        FIAMME.append((punta + np.array([0, 0, fa * 0.4]), fa))
    return punta

def piattello(nome, R0, alto_orlo, z0=0.0, spess=0.0025, lati=40, unito=(), colore=None, extra=None, materia="metallo", cx=0.0, cy=0.0):
    """Piattello girato (bugia, salvagocce): fondo piatto e orlo rialzato, spessore come foglio."""
    prof = [(z0, 0.0)] + [(z0, R0 * f) for f in np.linspace(0.06, 0.85, 14)] + [(z0 + alto_orlo * 0.3, R0 * 0.97), (z0 + alto_orlo, R0 * 1.03), (z0 + alto_orlo + 0.0015, R0 * 1.06)]
    A = np.linspace(0, 2 * math.pi, lati, endpoint=False); Pg = np.zeros((len(prof), lati, 3))
    for i, (z, r) in enumerate(prof): Pg[i, :, 0] = cx + r * np.cos(A); Pg[i, :, 1] = cy + r * np.sin(A); Pg[i, :, 2] = z
    Pg[0, :, 0] = cx; Pg[0, :, 1] = cy
    bm = griglia(Pg, chiudi_u=True)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    pezzo(nome, bm, 0.0012, 2, smusso=0.0, spigoli=0.0, materia=materia, colore=MET["base"] if colore is None else colore,
          extra=extra or tinta_metallo, foglio=spess, posa=mondo)
    if unito: unisci(nome, *unito)

def bossolo(nome, r, h, z0, unito, colore=None, materia="metallo", extra=None, cx=0.0, cy=0.0):
    """Bocciolo della candela: tubo corto con l'orlo un po' svasato."""
    prof = [(z0, r * 0.9), (z0 + h * 0.2, r * 0.95), (z0 + h * 0.85, r), (z0 + h, r * 1.18), (z0 + h + 0.0012, r * 1.18), (z0 + h + 0.0012, r * 0.86), (z0 + h * 0.3, r * 0.82), (z0 + h * 0.3, 0.0)]
    bm = girato(prof, 28)
    for v in bm.verts: v.co.x += cx; v.co.y += cy
    pezzo(nome, bm, 0.0009, 2, smusso=0.0, spigoli=0.0, materia=materia, colore=MET["base"] if colore is None else colore, extra=extra or tinta_metallo, posa=mondo)
    unisci(nome, *unito)

# ================================================================ i tipi
H_LUME = 0.1; R_LUME = 0.06; TOP = np.array([0, 0, 0.1]); ATT = np.array([0, 0, 0.0])   # altezza, ingombro, punto d'appendere / d'attacco al muro
WALL_Y = None                   # y locale della faccia del muro (lumi al muro)

def tipo_lucerna():
    global H_LUME, R_LUME, TOP, ATT, WALL_Y
    H = R.misura("alto_lucerna"); L = R.misura("lungo_lucerna"); nb = R.scelta("becchi_lucerna") if PUNTE == "una" else (2 if PUNTE == "due_tre" else 3)
    if PUNTE != "una": nota("punte", f"{nb} becchi")
    # scodellina bassa, larga più che alta, con il becco pizzicato (lucerne medievali di terracotta e di ferro: Met)
    terracotta = MATE == "terracotta"; Rb = L * 0.28; Rt = L * 0.47; SP = 0.004 if terracotta else 0.0018; H = H * 0.8
    z0 = 0.0
    piede_h = 0.0
    if APP == "piede":
        piede_h = max(0.012, H * 0.45)          # piedino corto ad anello, non un calice
        prof = [(0.0, Rb * 1.1), (0.003, Rb * 1.14), (0.006, Rb * 0.95), (piede_h * 0.6, Rb * 0.82), (piede_h + 0.002, Rb * 0.92), (piede_h + 0.002, 0.0)]
        if terracotta: pezzo("piede", girato(prof, 40), 0.0016, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TER["base"], extra=tinta_terracotta, posa=mondo)
        else: metallo("piede", girato(prof, 40), 0.0014)
        APPOGGIO.append("piede"); z0 = piede_h
    becchi = [(-math.pi / 2 + (k - (nb - 1) / 2) * 2 * math.pi / max(nb, 3) * (1 if nb < 3 else 1)) for k in range(nb)]
    def lobo(a, t):
        """Raggio relativo a un angolo e a un'altezza relativa: i becchi si stringono in cima (pizzicati a mano)."""
        k = np.ones_like(a)
        for ab in becchi:
            da = np.abs(((a - ab + math.pi) % (2 * math.pi)) - math.pi)
            k += 0.85 * t ** 1.6 * np.exp(-(da / 0.26) ** 2) - 0.14 * t * np.exp(-((da - 0.45) / 0.16) ** 2)
        return k
    na = 72; A = np.linspace(0, 2 * math.pi, na, endpoint=False); rows = []
    for u in np.linspace(0.0, 1.0, 6): rows.append((z0, Rb * u, 0.0))
    for t in np.linspace(0.1, 1.0, 12):
        zz = z0 + H * t; rr = Rb + (Rt - Rb) * math.sin(t * math.pi / 2) ** 0.55; rows.append((zz, rr, t))
    Pg = np.zeros((len(rows), na, 3))
    for i, (zz, rr, t) in enumerate(rows):
        k = lobo(A, t) if t > 0 else np.ones(na); Pg[i, :, 0] = rr * k * np.cos(A); Pg[i, :, 1] = rr * k * np.sin(A); Pg[i, :, 2] = zz
    bm = griglia(Pg, chiudi_u=True); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    SBEC = R.segno("orlo_sbeccato") if terracotta else None
    def _rim(P, N):
        # orlo tirato a mano: ondula di 1-2 mm; sbeccature sull'orlo (scheggia a V che toglie l'orlo)
        top = smooth(z0 + H * 0.85, z0 + H, P[:, 2]); P[:, 2] += top * 0.0012 * rumore(P, 30, 3, 611)
        if SBEC:
            a = np.arctan2(P[:, 1], P[:, 0]); ac = becchi[0] + math.pi * 0.7
            da = np.abs(((a - ac + math.pi) % (2 * math.pi)) - math.pi) * Rt
            P[:, 2] -= top * np.clip(0.006 * SBEC - da * 0.6, 0, None)
        return P
    BEC = R.segno("becco_annerito")
    def _tl(P, N, c):
        a = np.arctan2(P[:, 1], P[:, 0])
        if terracotta: c = tinta_terracotta(P, N, c)
        else: c = tinta_metallo(P, N, c)
        for ab in becchi:
            da = np.abs(((a - ab + math.pi) % (2 * math.pi)) - math.pi)
            if BEC: c = mescola(c, np.exp(-(da / 0.35) ** 2) * smooth(z0 + H * 0.4, z0 + H, P[:, 2]), TIN["fuliggine"], 0.85 * BEC)
        OLI = R.segno("colature_olio")
        if OLI: c = mescola(c, smooth(0.2, 0.0, np.abs(((a - becchi[0] + math.pi) % (2 * math.pi)) - math.pi)) * smooth(z0 + H, z0, P[:, 2]), TIN["olio_lume"] * 0.6, 0.6 * OLI)
        return c
    if terracotta:
        pezzo("lucerna", bm, 0.0016, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TER["base"], foglio=-SP, locale=_rim, extra=_tl, posa=mondo)
        if SBEC: difetto("lucerna", "orlo sbeccato dietro", R.dati["segni"]["orlo_sbeccato"]["motivo"])
    else:
        metallo("lucerna", bm, 0.0012, extra=_tl, foglio=-SP, locale=_rim)
    if BEC: difetto("becco", "becco annerito dal fumo", R.dati["segni"]["becco_annerito"]["motivo"])
    if piede_h: unisci("lucerna", "piede")
    else: APPOGGIO.append("lucerna")
    # olio: pelo liscio dentro, alla stessa forma (più stretto dello spessore)
    zo = z0 + H * 0.55; t_ = 0.55
    ring = [(Rb + (Rt - Rb) * math.sin(t_ * math.pi / 2) ** 0.8) * lobo(np.array([a]), t_)[0] - SP * 0.85 for a in A]
    Pg = np.zeros((5, na, 3))
    for i, s in enumerate(np.linspace(0.05, 1, 5)):
        Pg[i, :, 0] = np.array(ring) * s * np.cos(A); Pg[i, :, 1] = np.array(ring) * s * np.sin(A); Pg[i, :, 2] = zo
    pezzo("olio", griglia(Pg, chiudi_u=True), 0.0012, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["olio_lume"], foglio=0.002, posa=mondo,
          extra=lambda P, N, c: mescola(c, smooth(0.5, 0.9, rumore(P, 30, 2, 613)), TIN["olio_lume"] * 1.4, 0.3))
    unisci("olio", "lucerna")
    # stoppini: dall'olio salgono lungo il becco e sporgono di 5-10 mm
    for k, ab in enumerate(becchi):
        rr_ = (Rb + (Rt - Rb)) * lobo(np.array([ab]), 1.0)[0]
        # lo stoppino giace nel canale del becco: segue la parete interna (raggio → quota) e sporge appena dalla punta
        ts_ = np.linspace(0.1, 1.0, 40); rads = np.array([(Rb + (Rt - Rb) * math.sin(t * math.pi / 2) ** 0.55) * lobo(np.array([ab]), t)[0] for t in ts_])
        def zpar(r): return z0 + H * float(np.interp(r, rads, ts_)) + 0.0004
        u_ = np.array([math.cos(ab), math.sin(ab), 0.0]); rp = [0.35 * rr_, 0.6 * rr_] + list(np.linspace(rads[np.searchsorted(ts_, 0.6)], rr_ * 0.97, 8))
        P = np.array([u_ * r + [0, 0, (zo - 0.001) if i == 0 else max(zpar(r) - SP * 0.6, zo + 0.0005)] for i, r in enumerate(rp)])
        p1 = u_ * rr_ * 1.04 + [0, 0, z0 + H + 0.003]; P = np.r_[P, [p1]]; P = liscia(P, 0.002)
        nm = f"stoppino_{k + 1}"
        pezzo(nm, tubo(P, 0.0018, 6), 0.0007, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["stoppino"], posa=mondo,
              extra=lambda P_, N_, c, p1=p1: mescola(mescola(c, smooth(0.02, 0.006, np.linalg.norm(P_ - p1, axis=1)), TIN["carbonizzato"], 1.0), smooth(0.0, 0.004, zo - P_[:, 2]), TIN["olio_lume"] * 0.5, 0.7))
        unisci(nm, "lucerna", "olio")
        if ACCESA:
            fa = R.misura("fiamma_candela") * 0.85
            fiamma(f"fiamma_{k + 1}", p1 - np.array([0, 0, 0.002]), fa, fa * 0.42, mondo, piega=(0.0, -0.002), seme=SEME_P + k, unito=[nm])
            FIAMME.append((p1 + np.array([0, 0, fa * 0.4]), fa))
    # manico ad anello dietro (terracotta: ansa tirata; metallo: anello)
    if APP == "manico_ad_anello":
        ab = becchi[0] + math.pi; rr_ = Rt * 1.0
        t = np.linspace(-0.15, math.pi + 0.15, 22); c0 = np.array([rr_ * math.cos(ab), rr_ * math.sin(ab), z0 + H * 0.55])
        u = np.array([math.cos(ab), math.sin(ab), 0.0])
        P = c0[None] + np.outer(np.sin(t) * 0.016, u) + np.outer(np.cos(t) * H * 0.42, [0, 0, 1.0])
        if terracotta: pezzo("ansa", tubo(P, 0.0042, 10), 0.0012, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TER["base"], extra=tinta_terracotta, posa=mondo)
        else: metallo("ansa", tubo(P, 0.0025, 8), 0.0009)
        unisci("ansa", "lucerna")
    if APP == "gancio":
        # lucerna di ferro a becco (crusie): asta che sale da dietro e finisce col gancio e la punta da piantare
        ab = becchi[0] + math.pi; u = np.array([math.cos(ab), math.sin(ab), 0.0]); p0 = u * (Rt - 0.002) + np.array([0, 0, z0 + H * 0.8])
        P = liscia([p0, p0 + u * 0.012 + [0, 0, 0.01], p0 + u * 0.02 + [0, 0, 0.06], p0 + u * 0.022 + [0, 0, 0.1], p0 + u * 0.005 + [0, 0, 0.115], p0 + u * -0.006 + [0, 0, 0.1]], 0.002)
        metallo("gancio", piatto(P, 0.006, 0.003, su=(-u[1], u[0], 0)), 0.0009, unito=["lucerna"])
        TOP = P[-3].copy(); ATT = p0 + u * 0.022 + np.array([0, 0, 0.09]); WALL_Y = float((p0 + u * 0.03)[1])
    H_LUME = z0 + H; R_LUME = Rt * 1.5
    M.update({"alto": round(H, 3), "lungo": round(L, 3), "becchi": nb})

def tinta_terracotta(P, N, c):
    c = mescola(c, smooth(0.2, 0.9, rumore(P, 14, 3, 621)), TER["scuro"], 0.35)              # cottura a chiazze (forno a legna)
    return mescola(c, smooth(0.5, 0.95, rumore(P, 120, 2, 623)), TER["chiaro"], 0.25)        # grana

def tipo_grasso():
    global H_LUME, R_LUME
    W = R.misura("largo_grasso"); rc = R.misura("coppa_grasso") / 2
    n = 1 if PUNTE == "una" else (int(RR.integers(2, 4)) if PUNTE == "due_tre" else int(RR.integers(4, 7)))
    Hs = max(0.05, rc * 1.4 + 0.03)
    if n == 1: Lx = max(W * 0.75, rc * 2 + 0.05); Ly = Lx * 0.92
    else: Lx = max(W, n * (rc * 2 + 0.018) + 0.03) if n <= 3 else max(W, math.ceil(n / 2) * (rc * 2 + 0.018) + 0.03); Ly = (rc * 2 + 0.04) if n <= 3 else (rc * 4 + 0.06)
    cups = []
    if n <= 3: cups = [((k - (n - 1) / 2) * (Lx - 0.03) / max(n, 1), 0.0) for k in range(n)] if n > 1 else [(0.0, 0.0)]
    else:
        m = math.ceil(n / 2)
        for k in range(n): cups.append((((k % m) - (m - 1) / 2) * (Lx - 0.03) / m, (0.5 - k // m) * (rc * 2 + 0.012)))
    g = np.random.default_rng(SEME_P + 7); nn = 20
    cont = []
    for t in np.linspace(0, 2 * math.pi, nn, endpoint=False):
        cx, cy = math.cos(t), math.sin(t)
        cont.append((Lx / 2 * np.sign(cx) * abs(cx) ** 0.45 * (0.95 + 0.05 * g.random()), Ly / 2 * np.sign(cy) * abs(cy) ** 0.45 * (0.95 + 0.05 * g.random())))
    lug = APP == "manico_ad_anello"
    if lug: cont += []
    def _scava(P, N):
        for cx, cy in cups:
            d = np.hypot(P[:, 0] - cx, P[:, 1] - cy) / rc
            m = (P[:, 2] > Hs * 0.6); prof = np.clip(1 - d ** 2, 0, None) * (rc * 1.1)
            P[:, 2] -= m * prof
            P[:, 2] += m * smooth(1.25, 1.0, d) * smooth(0.85, 1.0, d) * 0.0025          # labbro appena rialzato
        # colpi di subbia: righe parallele sui fianchi, larghe 6-8 mm, profonde ~0,6 mm (canonico: lavorata a mano)
        # (pietre-lampada vere, ollare e calcare sbozzati a subbia: faccette piane larghe 2-4 cm, ognuna inclinata
        #  a suo modo, con lo spigolo vivo dove due faccette si incontrano; non solchi regolari)
        from scipy.spatial import cKDTree
        fianco = smooth(0.8, 0.5, np.abs(N[:, 2]))
        gf = np.random.default_rng(SEME_P + 61); idx = gf.choice(len(P), size=min(len(P), 34), replace=False)
        C = P[idx]; _, near = cKDTree(C).query(P)
        T = gf.normal(0, 1, (len(C), 3)); T -= N[idx] * np.sum(T * N[idx], 1)[:, None]; T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9
        k_ = gf.uniform(0.04, 0.09, len(C))
        dz = np.sum((P - C[near]) * T[near], 1) * k_[near]
        P -= N * (fianco * np.clip(dz + 0.001, 0, 0.0022))[:, None]
        sopra = smooth(0.6, 0.9, N[:, 2])                                          # piano superiore spianato a raspa: grana fine
        P -= N * (sopra * 0.0004 * (rumore(P, 140, 2, 639) > 0.15))[:, None]
        P += N * (0.0015 * rumore(P, 5, 2, 633))[:, None]
        # due o tre scheggiature sullo spigolo superiore (colpi presi negli anni)
        gk = np.random.default_rng(SEME_P + 77)
        for _ in range(int(gk.integers(2, 4))):
            t = gk.uniform(0, 6.28); q = np.array([Lx / 2 * math.cos(t), Ly / 2 * math.sin(t), Hs])
            d = np.linalg.norm((P - q) / [0.016, 0.016, 0.012], axis=1)
            P -= N * (np.clip(1 - d, 0, 1) ** 0.5 * 0.004)[:, None]
        return P
    pt = PIE[int(g.integers(0, len(PIE)))]
    def _tp(P, N, c):
        for cx, cy in cups:
            d = np.hypot(P[:, 0] - cx, P[:, 1] - cy) / rc
            c = mescola(c, smooth(1.0, 0.6, d) * (P[:, 2] > Hs * 0.3), TIN["grasso"] * 0.7, 0.6)                 # unto nella coppa
            if FUL != "x": c = mescola(c, smooth(1.6, 1.0, d) * smooth(0.9, 1.0, d + 0.1) * (P[:, 2] > Hs * 0.8), TIN["fuliggine"], 0.55 if ACCESA or RR.random() < 0.8 else 0.0)
        return mescola(c, smooth(0.4, 0.9, rumore(P, 20, 3, 635)), pt * 0.8, 0.3)
    pezzo("blocco", prisma(cont, 0.0, Hs), 0.0016, 2, smusso=0.003, spigoli=0.0025, materia="oggetto", colore=pt, locale=_scava, extra=_tp, posa=mondo)
    APPOGGIO.append("blocco")
    if lug:
        # presa sporgente forata dietro, per prenderla o appenderla
        y0 = Ly / 2 - 0.004
        pezzo("presa", prisma([(-0.022, y0), (0.022, y0), (0.016, y0 + 0.03), (-0.016, y0 + 0.03)], Hs * 0.45, Hs * 0.85), 0.0022, 2, smusso=0.004, spigoli=0.002,
              materia="oggetto", colore=pt, posa=mondo, extra=lambda P, N, c: mescola(c, smooth(0.008, 0.004, np.hypot(P[:, 0], P[:, 1] - y0 - 0.018)), TIN["interno_buio"], 0.9))
        unisci("presa", "blocco")
    for k, (cx, cy) in enumerate(cups):
        zg = Hs - rc * 0.35
        pezzo(f"grasso_{k + 1}", cumulo(cx, cy, zg - 0.003, rc * 1.55, rc * 1.55, 0.004, esp=2.0), 0.0012, 2, smusso=0.0, spigoli=0.0, materia="oggetto",
              colore=TIN["grasso"], posa=mondo, extra=lambda P, N, c: mescola(c, smooth(0.3, 0.9, rumore(P, 50, 3, 641)), TIN["sego_vecchio"], 0.4))
        unisci(f"grasso_{k + 1}", "blocco")
        a = RR.uniform(0, 6.28); p0 = np.array([cx + 0.3 * rc * math.cos(a), cy + 0.3 * rc * math.sin(a), zg])
        punta = stoppino(f"stoppino_{k + 1}", p0, [0.25 * math.cos(a), 0.25 * math.sin(a), 1.0], 0.012, [f"grasso_{k + 1}"])
        if ACCESA:
            fa = R.misura("fiamma_candela") * 1.2
            fiamma(f"fiamma_{k + 1}", punta - np.array([0, 0, 0.004]), fa, fa * 0.45, mondo, seme=SEME_P + k, unito=[f"stoppino_{k + 1}"])
            FIAMME.append((punta + np.array([0, 0, fa * 0.4]), fa))
    H_LUME = Hs; R_LUME = max(Lx, Ly) / 2
    M.update({"largo": round(Lx, 3), "coppe": n})
    difetto("blocco", f"blocco di calcare scavato a {n} coppe, colpi di subbia sui fianchi", "lampada a grasso di pietra: si scava a mano")

def tipo_bugia():
    global H_LUME, R_LUME
    R0 = R.misura("piatto_bugia") / 2; mat = "oggetto" if MATE in ("terracotta", "legno") else "metallo"
    col = TER["base"] if MATE == "terracotta" else (COL["base"] if MATE == "legno" else MET["base"])
    ex = tinta_terracotta if MATE == "terracotta" else (None if MATE == "legno" else tinta_metallo)
    sp = 0.0045 if MATE in ("terracotta", "legno") else 0.0018
    if MATE == "legno":
        prof = [(0.0, R0 * 0.98), (0.012, R0), (0.014, R0 * 0.92), (0.009, R0 * 0.85), (0.009, 0.0)]
        pezzo("piattello", girato(prof, 48), 0.0016, 2, smusso=0.0, spigoli=0.0015, posa=mondo)
    else: piattello("piattello", R0, 0.014, 0.0, sp, 48, colore=col, extra=ex, materia=mat)
    APPOGGIO.append("piattello")
    zb = 0.009 if MATE == "legno" else sp
    d = R.misura("candela_diametro"); rb = d / 2 + 0.0022; hb = 0.035
    bossolo("bossolo", rb, hb, zb - 0.001, ["piattello"], colore=col, materia=mat, extra=ex)
    if APP == "manico_ad_anello":
        a = 0.0; c0 = np.array([R0 * 1.05, 0, zb + 0.016]); t = np.linspace(-math.pi * 0.85, math.pi * 0.85, 26)
        P = c0[None] + np.c_[0.014 + 0.014 * np.cos(t), np.zeros_like(t), 0.014 * np.sin(t)]
        P = np.r_[[c0 + [-0.012, 0, -0.004]], P]
        if mat == "metallo": metallo("anello", piatto(P, 0.007, 0.0022, su=(0, 1, 0)), 0.0009, unito=["piattello"], colore=col)
        else: pezzo("anello", tubo(P, 0.0045, 10), 0.0012, 2, smusso=0.0, spigoli=0.0, materia="oggetto" if MATE == "terracotta" else "legno", colore=col if MATE == "terracotta" else None, extra=ex, posa=mondo); unisci("anello", "piattello")
    usa = R.scelta("candela_usata"); hc = {"nuova": R.misura("candela_alta"), "a_metà": R.misura("candela_alta") * 0.55, "mozzicone": 0.045}[usa]
    STO = R.segno("candela_storta")
    candela("candela", [0, 0, zb + 0.004], d, max(0.04, hc), ["bossolo"], inclina=(STO or 0.0))
    if STO: difetto("candela", "candela piegata da un lato", R.dati["segni"]["candela_storta"]["motivo"])
    if CERA == "colature":     # gocce raccolte nel piattello
        for k in range(int(RR.integers(1, 4))):
            a = RR.uniform(0, 6.28); rr_ = RR.uniform(rb + 0.006, R0 * 0.7); s_ = RR.uniform(0.008, 0.016)
            pezzo(f"goccia_{k + 1}", cumulo(rr_ * math.cos(a), rr_ * math.sin(a), zb - 0.0005, s_, s_ * 0.8, 0.0025, esp=2.0), 0.0008, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=COL_CANDELA, posa=mondo)
            unisci(f"goccia_{k + 1}", "piattello")
    H_LUME = zb + hc + 0.04; R_LUME = R0 * 1.4
    M.update({"piattello": round(2 * R0, 3), "candela": usa})

def fusto_tornito(z0, z1, rmax, seme=0, n_bozzi=None):
    """Profilo del fusto di candeliere: nodi (bozzi), gole e anelli, come al tornio/fuso nella forma."""
    g = np.random.default_rng(SEME_P * 3 + seme); L = z1 - z0; nb = n_bozzi or int(g.integers(2, 4)); prof = []
    zs = np.linspace(0, 1, 60); r = np.full(60, rmax * 0.38)
    for k in range(nb):
        c = (k + 1) / (nb + 1) + g.normal(0, 0.04); w = g.uniform(0.04, 0.08); a = g.uniform(0.35, 0.65)
        r += rmax * a * np.exp(-((zs - c) / w) ** 2)
        r += rmax * 0.15 * np.exp(-((zs - c - w * 1.6) / 0.012) ** 2) + rmax * 0.15 * np.exp(-((zs - c + w * 1.6) / 0.012) ** 2)   # anellini
    return [(z0 + L * t, float(rr)) for t, rr in zip(zs, r)]

def tipo_candeliere():
    global H_LUME, R_LUME, ATT, WALL_Y
    terra = POS == "a_terra"
    Hc = R.misura("alto_candeliere_da_terra") if terra else R.misura("alto_candeliere")
    if terra and MATE != "ferro": nota("materia", "i candelieri da terra sono di ferro");
    legn = MATE == "legno"; col = COL["base"] if legn else MET["base"]
    nb = 1 if PUNTE == "una" else (int(RR.integers(2, 4)) if PUNTE == "due_tre" else int(RR.integers(5, 8)))
    d = R.misura("candela_diametro"); punta_spina = (MATE == "ferro") and (RR.random() < 0.6 or terra)   # spina (pricket) o bocciolo
    usa = R.scelta("candela_usata"); hc = {"nuova": R.misura("candela_alta"), "a_metà": R.misura("candela_alta") * 0.55, "mozzicone": 0.045}[usa]
    def parte(nome, bm, vox):
        if legn: pezzo(nome, bm, vox, 2, smusso=0.0, spigoli=0.0012, posa=mondo)
        else: metallo(nome, bm, vox, colore=col)
    if APP == "punta_da_muro":
        # candeliere da muro: punta piantata nel muro, braccio piatto con ricciolo, piattello e spina
        WALL_Y = 0.13; ATT = np.array([0.0, WALL_Y, 0.0])
        P = liscia([[0, WALL_Y + 0.03, -0.02], [0, WALL_Y, -0.02], [0, WALL_Y * 0.6, -0.022], [0, 0.03, -0.01], [0, 0.0, 0.0]], 0.002)
        metallo("braccio", piatto(P, 0.012, SPESS, su=(1, 0, 0)), 0.0012, colore=METALLI["ferro"]["base"])
        t = np.linspace(0, 1.6 * math.pi, 30); Pr = np.c_[np.zeros(30), WALL_Y * 0.55 + 0.012 * np.cos(t) * (1 - t / 12), -0.022 - 0.012 * np.sin(t) * (1 - t / 12) - 0.012]
        metallo("ricciolo", piatto(Pr, 0.01, SPESS * 0.8, su=(1, 0, 0)), 0.001, colore=METALLI["ferro"]["base"], unito=["braccio"])
        APPOGGIO.append("braccio"); zt = 0.0; nb = 1
        piattello("salvagocce", 0.04, 0.008, zt, 0.0018, 40, unito=["braccio"])
        top_parts = [("salvagocce", np.array([0, 0, zt + 0.002]))]
        H_LUME = 0.03
    else:
        # piede: a campana (ottone, argento, legno) o tre zampe (ferro)
        Rp = Hc * (0.22 if not terra else 0.18)
        if MATE == "ferro":
            for k in range(3):
                a = k * 2 * math.pi / 3 + math.pi / 2; u = np.array([math.cos(a), math.sin(a), 0])
                P = liscia([u * 0.012 + [0, 0, Hc * 0.12], u * Rp * 0.5 + [0, 0, Hc * 0.06], u * Rp * 0.92 + [0, 0, 0.012], u * Rp + [0, 0, 0.004], u * Rp * 1.08 + [0, 0, 0.01]], 0.002)
                metallo(f"zampa_{k + 1}", piatto(P, 0.012 if terra else 0.008, SPESS, su=(-u[1], u[0], 0)), 0.0012); unisci(f"zampa_{k + 1}", "fusto"); APPOGGIO.append(f"zampa_{k + 1}")
            zf = Hc * 0.12
            parte("fusto", girato([(zf - 0.01, 0.006), (zf, 0.0075), (zf + 0.004, 0.0055)] + [(z, r) for z, r in fusto_tornito(zf + 0.004, Hc - 0.02, 0.012 if not terra else 0.016)] + [(Hc - 0.018, 0.005)], 20), 0.0012)
        else:
            Rp = Hc * 0.24; hp = Hc * 0.14
            prof = [(0.0, Rp), (0.004, Rp * 1.01), (0.007, Rp * 0.94), (hp * 0.35, Rp * 0.62), (hp * 0.6, Rp * 0.3), (hp, Rp * 0.16), (hp, 0.0)]
            parte("piede", girato(prof, 48), 0.0014); APPOGGIO.append("piede")
            parte("fusto", girato([(hp - 0.004, Rp * 0.18)] + fusto_tornito(hp, Hc - 0.02, Hc * 0.05) + [(Hc - 0.018, Hc * 0.016), (Hc - 0.018, 0.0)], 32), 0.0012)
            unisci("fusto", "piede")
        zt = Hc - 0.02
        if nb == 1:
            piattello("salvagocce", max(0.035, Hc * 0.11), 0.008, zt, 0.0018, 40, unito=["fusto"], colore=col, materia="legno" if legn else "metallo") if not legn else \
                (pezzo("salvagocce", girato([(zt, 0.04), (zt + 0.01, 0.045), (zt + 0.012, 0.038), (zt + 0.006, 0.03), (zt + 0.006, 0.0)], 40), 0.0012, 2, smusso=0.0, spigoli=0.001, posa=mondo), unisci("salvagocce", "fusto"))
            top_parts = [("salvagocce", np.array([0, 0, zt + 0.002]))]
        else:
            # bracci a S che escono dal fusto (uno o due giri), ciascuno col suo piattello; il fusto prosegue con una punta
            top_parts = []; giri = 1 if nb <= 4 else 2
            for k in range(nb):
                g2 = k % giri if giri > 1 else 0; per = nb if giri == 1 else math.ceil(nb / 2)
                a = (k // giri if giri > 1 else k) * 2 * math.pi / per + (g2 * math.pi / per) + math.pi / 2
                u = np.array([math.cos(a), math.sin(a), 0]); Lb = Hc * (0.32 if g2 == 0 else 0.22); zb_ = zt - Hc * (0.18 if g2 == 0 else 0.05)
                P = liscia([u * 0.008 + [0, 0, zb_], u * Lb * 0.35 + [0, 0, zb_ - 0.025], u * Lb * 0.8 + [0, 0, zb_ + 0.01], u * Lb + [0, 0, zb_ + 0.05]], 0.0025)
                nm = f"braccio_{k + 1}"
                if legn: pezzo(nm, tubo(P, 0.0055, 10), 0.0013, 2, smusso=0.0, spigoli=0.001, posa=mondo)
                else: metallo(nm, tubo(P, 0.0035 if MATE == "ferro" else 0.0045, 10), 0.0011, colore=col)
                unisci(nm, "fusto")
                piattello(f"salvagocce_{k + 1}", 0.03, 0.006, P[-1, 2] - 0.001, 0.0016, 36, unito=[nm], colore=col, materia="legno" if legn else "metallo", cx=P[-1, 0], cy=P[-1, 1])
                OFFP = P[-1] - np.array([0, 0, 0.001])
                top_parts.append((f"salvagocce_{k + 1}", np.array([OFFP[0], OFFP[1], OFFP[2] + 0.001])))
            piattello("salvagocce", 0.034, 0.007, zt, 0.0016, 36, unito=["fusto"], colore=col, materia="legno" if legn else "metallo"); top_parts.append(("salvagocce", np.array([0, 0, zt + 0.002])))
        H_LUME = Hc
    # su ogni piattello: spina (pricket) o bocciolo, e la candela
    for k, (pp, c0) in enumerate(top_parts):
        nm = f"candela_{k + 1}" if len(top_parts) > 1 else "candela"
        if punta_spina:
            metallo(f"spina_{k + 1}", girato([(c0[2] - 0.001, 0.003), (c0[2] + 0.02, 0.0012), (c0[2] + 0.026, 0.0)], 10, ) if False else tubo(np.array([c0 + [0, 0, t] for t in np.linspace(-0.001, 0.024, 6)]), np.linspace(0.0028, 0.0006, 6), 8), 0.0008, colore=MET["base"] if not legn else METALLI["ferro"]["base"], unito=[pp])
            candela(nm, c0 + np.array([0, 0, 0.0005]), d * 1.15, max(0.04, hc * (0.9 + 0.2 * RR.random())), [f"spina_{k + 1}"], seme=k)
        else:
            bossolo(f"bossolo_{k + 1}", d / 2 + 0.002, 0.028, c0[2] - 0.001, [pp], colore=col, materia="legno" if legn else "metallo", cx=c0[0], cy=c0[1])
            if legn: pass
            candela(nm, c0 + np.array([0, 0, 0.005]), d, max(0.04, hc * (0.9 + 0.2 * RR.random())), [f"bossolo_{k + 1}"], seme=k)
    if CERA == "colature" and top_parts:
        pp, c0 = top_parts[-1]
        for k in range(int(RR.integers(1, 3))):
            a = RR.uniform(0, 6.28); rr_ = RR.uniform(0.012, 0.022)
            pezzo(f"goccia_{k + 1}", cumulo(c0[0] + rr_ * math.cos(a), c0[1] + rr_ * math.sin(a), c0[2] - 0.001, 0.01, 0.008, 0.0025, esp=2.0), 0.0008, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=COL_CANDELA, posa=mondo)
            unisci(f"goccia_{k + 1}", pp)
    H_LUME += hc + 0.03; R_LUME = max(0.06, Hc * 0.3) if APP != "punta_da_muro" else 0.06
    M.update({"alto": round(Hc, 3), "punte": nb, "spina": punta_spina})

def tipo_lanterna():
    global H_LUME, R_LUME, TOP
    Hl = R.misura("alto_lanterna"); Rl = Hl * R.misura("largo_lanterna_su_alto") / 2; lati = R.scelta("lati_lanterna")
    zb = 0.012; zt = Hl * 0.7; col = MET["base"]
    Rmax = Rl / math.cos(math.pi / lati) if lati else Rl
    # fondo: piatto con orlo e tre piedini
    piattello("fondo", Rmax * 1.04, 0.012, 0.004, 0.0016, 48, colore=col)
    for k in range(3):
        a = k * 2 * math.pi / 3 + 0.3
        metallo(f"piedino_{k + 1}", cumulo(Rl * 0.8 * math.cos(a), Rl * 0.8 * math.sin(a), 0.0, 0.012, 0.012, 0.0055, esp=2.0), 0.0009, unito=["fondo"]); APPOGGIO.append(f"piedino_{k + 1}")
    # montanti: 3 su cilindro, uno per spigolo sulle facce piane
    nm = 3 if lati == 0 else lati
    angs = [k * 2 * math.pi / nm + math.pi / 2 + (math.pi / nm if lati else 0) for k in range(nm)]
    def r_lato(a):
        if lati == 0: return Rl
        k = math.pi / lati; da = ((a - math.pi / 2) % (2 * k)) - k; return Rl * math.cos(k) / math.cos(da)
    for k, a in enumerate(angs):
        rr_ = r_lato(a) + 0.0012
        P = np.array([[rr_ * math.cos(a), rr_ * math.sin(a), z] for z in np.linspace(0.006, zt - 0.006, 14)] + [[Rmax * 1.05 * math.cos(a), Rmax * 1.05 * math.sin(a), zt]])
        metallo(f"montante_{k + 1}", piatto(P, 0.012, 0.0022, su=(-math.sin(a), math.cos(a), 0)), 0.0009, colore=col, unito=["fondo", "tetto"])
    # cerchi in alto e in basso che stringono il corno
    for nome, z in (("cerchio_basso", zb + 0.006), ("cerchio_alto", zt - 0.004)):
        A = np.linspace(0, 2 * math.pi, 96)
        P = np.array([[ (r_lato(a) + 0.0015) * math.cos(a), (r_lato(a) + 0.0015) * math.sin(a), z] for a in A])
        metallo(nome, piatto(P, 0.012, 0.0018, su=(0, 0, 1.0)) if False else tubo(P, 0.0028, 6, chiudi=False), 0.0009, colore=col, unito=["montante_*"])
    # lastre di corno fra i montanti (corno: traslucido, a strati ondulati); una è lo sportello coi cardini
    ROT = R.segno("corno_rotto"); rotta = int(RR.integers(0, nm)) if ROT else -1; porta = (rotta + 1) % nm
    for k in range(nm):
        a0 = angs[k] + 0.06; a1 = angs[(k + 1) % nm] - 0.06
        if a1 < a0: a1 += 2 * math.pi
        As = np.linspace(a0, a1, 18); Zs = np.linspace(zb + 0.004, zt - 0.002, 16)
        lim = np.full(len(As), zt - 0.002)
        if k == rotta:
            # lastra spaccata: resta un pezzo in basso, con l'orlo di frattura frastagliato e sfaldato a strati
            g = np.random.default_rng(SEME_P + 77); base_h = zb + (zt - zb) * g.uniform(0.18, 0.42)
            lim = base_h + np.cumsum(g.normal(0, 0.006, len(As))) * 0.6 + 0.02 * np.sin(np.linspace(0, g.uniform(2, 5), len(As)))
            lim = np.clip(lim, zb + 0.015, zt - 0.03)
        Pg = np.zeros((len(Zs), len(As), 3))
        for i, z in enumerate(Zs):
            for j, a in enumerate(As):
                zz = min(z, lim[j]) if k == rotta else z; rr_ = r_lato(a) + 0.0002 * math.sin(z * 90 + a * 7)
                Pg[i, j] = (rr_ * math.cos(a), rr_ * math.sin(a), zz)
        nmz = f"corno_{k + 1}"
        def _tc(P, N, c):
            v = np.sin(P[:, 2] * 160 + 3 * rumore(P, 18, 3, 651)) * 0.5 + 0.5                          # strati ondulati del corno
            c = mescola(c, v * 0.6, TIN["corno_scuro"], 0.45)
            c = mescola(c, smooth(0.5, 0.9, rumore(P, 40, 3, 653)), TIN["corno_scuro"], 0.25)
            if FUL == "macchia_sul_muro" or ACCESA: c = mescola(c, smooth(zt - 0.05, zt, P[:, 2]), TIN["fuliggine"], 0.55)   # il fumo annerisce il corno in alto
            return c
        pezzo(nmz, griglia(Pg), 0.001, 2, smusso=0.0, spigoli=0.0, materia="corno", colore=TIN["corno_lastra"], foglio=0.0012, extra=_tc, posa=mondo)
        unisci(nmz, "montante_*")
        if k == rotta: difetto(nmz, "lastra di corno spaccata: ne resta un pezzo in basso, il resto manca", R.dati["segni"]["corno_rotto"]["motivo"])
    # cardini e chiavistello dello sportello
    a = angs[porta]; rr_ = r_lato(a) + 0.003
    for j, z in enumerate((zb + 0.03, zt - 0.03)):
        metallo(f"cardine_{j + 1}", anello_toro(0.004, 0.0013, (rr_ * math.cos(a), rr_ * math.sin(a), z), asse="z", lati=12, giri=6), 0.0007, colore=col, unito=[f"montante_{porta + 1}"])
    a2 = angs[(porta + 1) % nm]; rr2 = r_lato(a2) + 0.003; zc = (zb + zt) / 2
    metallo("chiavistello", piatto(np.array([[rr2 * math.cos(a2 + d_), rr2 * math.sin(a2 + d_), zc] for d_ in np.linspace(-0.12, 0.03, 8)]), 0.006, 0.0018, su=(0, 0, 1)), 0.0007, colore=col, unito=[f"montante_{(porta + 1) % nm + 1}"])
    # tetto a cono traforato (fori per il fumo: piccoli e in giro), coronato da un anello
    ht = Hl - zt - 0.02
    prof = [(zt - 0.003, Rmax * 1.05), (zt + 0.004, Rmax * 1.08), (zt + ht * 0.3, Rl * 0.72), (zt + ht * 0.85, Rl * 0.22), (zt + ht, Rl * 0.12)]
    A = np.linspace(0, 2 * math.pi, 160, endpoint=False); Pg = np.zeros((len(prof), 160, 3))
    for i, (z, r) in enumerate(prof): Pg[i, :, 0] = r * np.cos(A); Pg[i, :, 1] = r * np.sin(A); Pg[i, :, 2] = z
    def _tt(P, N, c):
        a = np.arctan2(P[:, 1], P[:, 0]); z = P[:, 2]
        fori = (np.abs(((a * 12 / (2 * math.pi)) % 1) - 0.5) < 0.18) & (np.abs(z - (zt + ht * 0.45)) < 0.005)
        fori |= (np.abs(((a * 8 / (2 * math.pi) + 0.5) % 1) - 0.5) < 0.16) & (np.abs(z - (zt + ht * 0.7)) < 0.004)
        c = mescola(c, fori, TIN["interno_buio"], 1.0)
        c = mescola(c, smooth(zt, zt + ht, z) * 0.6, TIN["fuliggine"], 0.5)
        return tinta_metallo(P, N, c)
    metallo("tetto", griglia(Pg, chiudi_u=True), 0.001, extra=_tt, foglio=-0.0015)
    if N_AMM:
        difetto("tetto", f"{N_AMM} ammaccature sul tetto", R.dati["segni"]["ammaccature"]["motivo"])
    zr = zt + ht
    if APP == "manico_ad_anello":
        metallo("anello", anello_toro(0.022, 0.0028, (0, 0, zr + 0.022), asse="x", lati=30, giri=8), 0.0009, colore=col, unito=["tetto"])
        TOP = np.array([0, 0, zr + 0.044])
    else:
        P = liscia([[0, 0, zr - 0.004], [0, 0, zr + 0.03], [0, 0.006, zr + 0.045], [0, 0.018, zr + 0.04], [0, 0.02, zr + 0.028]], 0.002)
        metallo("gancio", tubo(P, 0.0025, 8), 0.0008, colore=col, unito=["tetto"]); TOP = np.array([0, 0.006, zr + 0.045])
    # candela dentro sul suo bocciolo
    d = R.misura("candela_diametro") * 0.9; bossolo("bossolo", d / 2 + 0.002, 0.024, 0.008, ["fondo"], colore=col)
    hc = min(R.misura("candela_alta"), zt - 0.07)
    candela("candela", [0, 0, 0.013], d, max(0.035, hc), ["bossolo"])
    H_LUME = float(TOP[2]); R_LUME = Rl * 1.2
    M.update({"alto": round(Hl, 3), "lati": lati, "corno_rotto": bool(ROT)})

def torcia(nome, base, verso, L, testa, unito, legn_asse=2):
    """Torcia: bastone rastremato (legno), testa fasciata di stoppa a giri sovrapposti e imbevuta di pece; accesa: lingue
    di fiamma; spenta: testa carbonizzata. Ritorna la cima."""
    base = np.asarray(base, float); v = np.asarray(verso, float); v /= np.linalg.norm(v)
    g = np.random.default_rng(SEME_P + 91)
    # bastone (asse lungo Z locale, poi ruotato)
    def _rot(P):
        z = np.array([0, 0, 1.0]); ax = np.cross(z, v); s = np.linalg.norm(ax); c_ = float(np.dot(z, v))
        if s < 1e-6: return P + base
        ax /= s; K_ = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); Rm = np.eye(3) + s * K_ + (1 - c_) * K_ @ K_
        return P @ Rm.T + base
    prof = [(0.0, 0.013), (0.01, 0.0145), (L * 0.5, 0.016), (L - testa, 0.018), (L, 0.017), (L + 0.004, 0.0)]
    pezzo(nome + "_bastone", girato(prof, 14), 0.0018, 2, smusso=0.0, spigoli=0.002, posa=lambda P: mondo(_rot(P)),
          extra=lambda P, N, c: mescola(c, smooth(L - testa - 0.06, L - testa, P[:, 2]) * 0.8, TIN["pece_torcia"], 0.7))
    if unito: unisci(nome + "_bastone", *unito)
    SFI = R.segno("stoppa_sfilacciata")
    # fascia di stoppa: tre nastri a elica che si sovrappongono, ingrossano al centro della testa
    for k in range(3):
        t = np.linspace(0, 1, 70); z = L - testa + testa * t
        rr = 0.019 + 0.012 * np.sin(math.pi * t) ** 0.8 + 0.002 * k
        a = t * 2 * math.pi * 3.2 + k * 2.1
        P = np.c_[rr * np.cos(a), rr * np.sin(a), z]
        nm = f"{nome}_stoppa_{k + 1}"
        def _ts(P_, N_, c, k=k):
            c = mescola(c, smooth(0.3, 0.8, rumore(P_, 30, 3, 661 + k)), TIN["pece_torcia"], 0.85)
            if ACCESA or g.random() < 0.7: c = mescola(c, smooth(L - testa * 0.5, L, P_[:, 2]), TIN["carbonizzato"], 0.9)
            return c
        pezzo(nm, piatto(P, 0.02, 0.005, su=(0, 0, 1.0)), 0.0016, 2, smusso=0.0, spigoli=0.0, materia="tessuto" if False else "oggetto", colore=TIN["stoppa"],
              locale=(lambda P_, N_: P_ + N_ * (0.0025 * rumore(P_, 60, 3, 671) * (SFI or 0))[:, None]), extra=_ts, posa=lambda P_: mondo(_rot(P_)))
        unisci(nm, nome + "_bastone")
    if SFI: difetto(nome, "stoppa sfilacciata a lembi bruciati", R.dati["segni"]["stoppa_sfilacciata"]["motivo"])
    cima = _rot(np.array([[0, 0, L]]))[0]
    if ACCESA:
        fa = 0.16 + 0.06 * g.random()
        fiamma(nome + "_fiamma", cima - v * testa * 0.55, fa, 0.06, mondo, piega=(0.015, 0.0), lingue=4, seme=SEME_P + 5, unito=[nome + "_stoppa_*"])
        FIAMME.append((cima + np.array([0, 0, fa * 0.4]), fa))
    return cima

def tipo_portatorcia():
    global H_LUME, R_LUME, ATT, WALL_Y
    rA = R.misura("anello_portatorcia") / 2; Sp = R.misura("sporgenza_portatorcia"); WALL_Y = Sp + 0.01
    # piastra al muro con due chiodi, braccio piatto che esce e anello; sotto, un secondo anello più piccolo (fermo)
    yA = 0.0
    metallo("piastra", piatto(np.array([[0, WALL_Y - 0.002, z] for z in np.linspace(-0.1, 0.06, 12)]), 0.04, 0.005, su=(1, 0, 0)), 0.0012)
    for j, z in enumerate((-0.08, 0.04)):
        metallo(f"chiodo_{j + 1}", cumulo(0, WALL_Y - 0.0045, z, 0.012, 0.012, 0.004, esp=2.0) if False else girato([(0, 0.006), (0.002, 0.0065), (0.004, 0.003), (0.0045, 0.0)], 12), 0.0006,
                unito=["piastra"])
    # i chiodi: girati attorno a Y (testa verso chi guarda)
    for j, z in enumerate((-0.08, 0.04)):
        pass
    P = liscia([[0, WALL_Y - 0.004, 0.0], [0, WALL_Y * 0.6, 0.004], [0, rA + 0.01, 0.0], [0, rA * 0.95, 0.0]], 0.002)
    metallo("braccio", piatto(P, 0.016, 0.006, su=(0, 0, 1)), 0.0012, unito=["piastra", "anello"])
    metallo("anello", anello_toro(rA, 0.0042, (0, 0, 0.0), "z", 32, 8), 0.001)
    P2 = liscia([[0, WALL_Y - 0.004, -0.09], [0, WALL_Y * 0.55, -0.085], [0, 0.0175 + 0.006, -0.1]], 0.002)
    metallo("braccio_basso", piatto(P2, 0.012, 0.005, su=(0, 0, 1)), 0.001, unito=["piastra", "anello_basso"])
    metallo("anello_basso", anello_toro(0.0175, 0.0035, (0, 0, -0.1), "z", 28, 8), 0.0009)
    APPOGGIO.append("piastra"); ATT = np.array([0, WALL_Y, 0.0])
    # torcia infilata, inclinata in fuori di ~12° (canonico)
    L = R.misura("lungo_torcia"); te = R.misura("testa_torcia"); inc = math.radians(12)
    v = np.array([0, -math.sin(inc), math.cos(inc)]); b0 = np.array([0, 0.0, -0.1]) - v * 0.22
    torcia("torcia", b0, v, L, te, ["anello", "anello_basso"])
    H_LUME = 0.3; R_LUME = 0.12
    M.update({"anello": round(2 * rA, 3), "sporgenza": round(Sp, 3), "torcia": round(L, 3)})
    # i chiodi stanno girati verso chi guarda: si sistemano dopo la forma (girato attorno a Z → asse Y)
    def _chiodi():
        for j, z in enumerate((-0.08, 0.04)):
            o = bpy.data.objects.get(f"chiodo_{j + 1}")
            if o is None: continue
            Pc, _ = leggi(o); Q = np.c_[Pc[:, 0], WALL_Y - 0.004 - Pc[:, 2], z + Pc[:, 1]]; scrivi(o, Q)
    legno.dopo("forma", _chiodi)

def tipo_appesa():
    global H_LUME, R_LUME, TOP
    Rc = R.misura("ciotola_appesa") / 2; Lc = R.misura("catena_appesa"); hc = Rc * 0.75
    prof = [(0.0, 0.0), (0.0, Rc * 0.25), (hc * 0.15, Rc * 0.62), (hc * 0.55, Rc * 0.92), (hc, Rc), (hc + 0.002, Rc * 1.06)]
    A = np.linspace(0, 2 * math.pi, 56, endpoint=False); Pg = np.zeros((len(prof), 56, 3))
    for i, (z, r) in enumerate(prof): Pg[i, :, 0] = r * np.cos(A); Pg[i, :, 1] = r * np.sin(A); Pg[i, :, 2] = z
    def _amm(P, N):
        g = np.random.default_rng(SEME_P + 3)
        for _ in range(N_AMM):
            a = g.uniform(0, 6.28); z = g.uniform(0.2, 0.8) * hc; rg = g.uniform(0.01, 0.02)
            d = np.hypot((np.arctan2(P[:, 1], P[:, 0]) - a) * Rc, P[:, 2] - z); P -= N * (np.exp(-(d / rg) ** 2) * 0.003)[:, None]
        return P
    metallo("ciotola", griglia(Pg, chiudi_u=True), 0.0012, foglio=-0.0018, locale=_amm)
    if N_AMM: difetto("ciotola", f"{N_AMM} ammaccature", R.dati["segni"]["ammaccature"]["motivo"])
    # puntale sotto (goccia) e tre occhielli all'orlo
    metallo("puntale", girato([(0.002, 0.008), (-0.01, 0.006), (-0.02, 0.003), (-0.026, 0.0)], 14), 0.0008, unito=["ciotola"])
    Ztop = hc + Lc; occ = []
    for k in range(3):
        a = k * 2 * math.pi / 3 + math.pi / 2; p = np.array([Rc * 1.06 * math.cos(a), Rc * 1.06 * math.sin(a), hc + 0.006])
        metallo(f"occhiello_{k + 1}", anello_toro(0.0055, 0.0016, p, "z" if False else "x", 14, 6) if False else anello_toro(0.0055, 0.0016, p, "x" if abs(math.cos(a)) < 0.5 else "y", 14, 6), 0.0007, unito=["ciotola"])
        catena_maglie(p + [0, 0, 0.004], np.array([0, 0, Ztop - 0.012]), 0.0045, 0.0011, f"catena_{k + 1}", mondo, MET["base"], extra=tinta_metallo, unito=[f"occhiello_{k + 1}", "anello_alto"])
    metallo("anello_alto", anello_toro(0.014, 0.0025, (0, 0, Ztop - 0.006), "x", 28, 8), 0.0009)
    TOP = np.array([0, 0, Ztop + 0.008])
    # olio e stoppini galleggianti (uno per punta)
    zo = hc * 0.6; zz_ = [z for z, r in prof]; ro = float(np.interp(zo, zz_, [r for z, r in prof])) - 0.0018 - 0.0006
    pezzo("olio", griglia(np.array([[[ro * s * math.cos(a), ro * s * math.sin(a), zo] for a in A] for s in np.linspace(0.05, 1, 5)]), chiudi_u=True), 0.0012, 2, smusso=0.0, spigoli=0.0,
          materia="oggetto", colore=TIN["olio_lume"], foglio=0.002, posa=mondo); unisci("olio", "ciotola")
    nb = 1 if PUNTE == "una" else (3 if PUNTE == "due_tre" else 5)
    for k in range(nb):
        a = k * 2 * math.pi / nb; rr_ = 0.0 if nb == 1 else ro * 0.55
        p0 = np.array([rr_ * math.cos(a), rr_ * math.sin(a), zo + 0.002])
        metallo(f"galleggiante_{k + 1}", girato([(zo - 0.001, 0.009), (zo + 0.003, 0.009), (zo + 0.003, 0.0)], 14) if nb == 1 else girato([(zo - 0.001, 0.007), (zo + 0.003, 0.007), (zo + 0.003, 0.0)], 12), 0.0007, unito=["olio"])
        if nb > 1:
            o_ = None
        punta = stoppino(f"stoppino_{k + 1}", p0 + [0, 0, 0.001], [0, 0, 1], 0.008, [f"galleggiante_{k + 1}"])
        if ACCESA:
            fa = R.misura("fiamma_candela") * 0.9
            fiamma(f"fiamma_{k + 1}", punta - [0, 0, 0.003], fa, fa * 0.4, mondo, seme=SEME_P + k, unito=[f"stoppino_{k + 1}"]); FIAMME.append((punta + [0, 0, fa * 0.4], fa))
    H_LUME = float(TOP[2]); R_LUME = Rc * 1.3
    M.update({"ciotola": round(2 * Rc, 3), "catena": round(Lc, 3), "fuochi": nb})
    # i galleggianti fuori centro vanno spostati al loro posto
    def _sposta():
        for k in range(nb):
            if nb == 1: break
            a = k * 2 * math.pi / nb; o = bpy.data.objects.get(f"galleggiante_{k + 1}")
            Pc, _ = leggi(o); Pc[:, 0] += ro * 0.55 * math.cos(a); Pc[:, 1] += ro * 0.55 * math.sin(a); scrivi(o, Pc)
    legno.dopo("forma", _sposta)

def tipo_corona():
    global H_LUME, R_LUME, TOP
    D = R.misura("diametro_corona"); Rr = D / 2; Lc = R.misura("catena_corona")
    n = {"una": 6, "due_tre": 8, "molte": 12}[PUNTE]
    if PUNTE == "una": nota("punte", "una corona ha sempre più candele: 6")
    legn = MATE == "legno"
    if legn:
        # ruota di legno: cerchione a segmenti, quattro raggi, mozzo
        A = np.linspace(0, 2 * math.pi, 120)
        P = np.c_[Rr * np.cos(A), Rr * np.sin(A), np.zeros_like(A)]
        pezzo("cerchione", piatto(P, 0.05, 0.035, su=(0, 0, 1.0)), 0.003, 2, smusso=0.0, spigoli=0.003, posa=mondo)
        pezzo("mozzo", girato([(-0.04, 0.035), (-0.035, 0.045), (0.035, 0.045), (0.04, 0.035), (0.04, 0.0)], 20), 0.0025, 2, smusso=0.0, spigoli=0.003, posa=mondo)
        for k in range(4):
            a = k * math.pi / 2 + math.pi / 4
            P = np.array([[r * math.cos(a), r * math.sin(a), 0.0] for r in np.linspace(0.03, Rr - 0.01, 10)])
            pezzo(f"raggio_{k + 1}", tubo(P, np.linspace(0.016, 0.012, 10), 10), 0.0025, 2, smusso=0.0, spigoli=0.002, posa=mondo)
            unisci(f"raggio_{k + 1}", "mozzo", "cerchione")
        anello_c = "cerchione"; zc = 0.0175
    else:
        A = np.linspace(0, 2 * math.pi, 160)
        P = np.c_[Rr * np.cos(A), Rr * np.sin(A), np.zeros_like(A)]
        metallo("cerchione", piatto(P, 0.04, 0.005, su=(1, 0, 0)) if False else piatto(P, 0.035, 0.005, su=(0, 0, 1)) , 0.0014)
        # cresta di gigli ritagliati sul bordo (lusso) o semplici punte
        anello_c = "cerchione"; zc = 0.003
    usa = R.scelta("candela_usata"); hc = {"nuova": R.misura("candela_alta"), "a_metà": R.misura("candela_alta") * 0.55, "mozzicone": 0.045}[usa]
    d = R.misura("candela_diametro")
    for k in range(n):
        a = k * 2 * math.pi / n + math.pi / n; p = np.array([Rr * math.cos(a), Rr * math.sin(a), zc])
        piattello(f"salvagocce_{k + 1}", 0.026, 0.006, zc - 0.0005, 0.0015, 28, unito=[anello_c], colore=METALLI["ferro"]["base"] if legn else MET["base"])
        def _sp(k=k, p=p):
            for nm in (f"salvagocce_{k + 1}",):
                o = bpy.data.objects.get(nm); Pc, _ = leggi(o); Pc[:, 0] += p[0]; Pc[:, 1] += p[1]; scrivi(o, Pc)
        legno.dopo("forma", _sp)
        metallo(f"spina_{k + 1}", tubo(np.array([p + [0, 0, t] for t in np.linspace(0.0, 0.022, 6)]), np.linspace(0.0026, 0.0006, 6), 8), 0.0007, colore=METALLI["ferro"]["base"], unito=[f"salvagocce_{k + 1}"])
        candela(f"candela_{k + 1}", p + [0, 0, 0.002], d * 1.1, max(0.04, hc * (0.8 + 0.4 * RR.random())), [f"spina_{k + 1}"], seme=k)
    Ztop = Lc; nk = 4 if n >= 8 else 3
    for k in range(nk):
        a = k * 2 * math.pi / nk; p = np.array([(Rr - 0.004) * math.cos(a), (Rr - 0.004) * math.sin(a), zc + 0.01])
        catena_maglie(p, np.array([0, 0, Ztop - 0.02]), 0.006, 0.0016, f"catena_{k + 1}", mondo, METALLI["ferro"]["base"], extra=tinta_metallo, unito=[anello_c, "anello_alto"])
    metallo("anello_alto", anello_toro(0.022, 0.004, (0, 0, Ztop - 0.012), "x", 28, 8), 0.001, colore=METALLI["ferro"]["base"])
    TOP = np.array([0, 0, Ztop + 0.01]); H_LUME = float(TOP[2]); R_LUME = Rr + 0.03
    M.update({"diametro": round(D, 3), "candele": n, "materia": MATE})

def tipo_resinosa():
    global H_LUME, R_LUME, ATT, WALL_Y
    Rc = R.misura("cesto_resinosa") / 2; hc_ = Rc * 1.1; col = METALLI["ferro"]["base"]
    muro = APP == "punta_da_muro"
    if muro:
        WALL_Y = 0.32; zc = 0.0
        P = liscia([[0, WALL_Y + 0.02, zc - 0.12], [0, WALL_Y - 0.003, zc - 0.12], [0, WALL_Y * 0.5, zc - 0.08], [0, 0.02, zc - 0.012], [0, 0.0, zc - 0.006]], 0.003)
        metallo("braccio", piatto(P, 0.02, 0.007, su=(1, 0, 0)), 0.0014, colore=col); APPOGGIO.append("braccio"); ATT = np.array([0, WALL_Y, zc - 0.12])
        base_parte = "braccio"
    else:
        Ha = R.misura("alto_asta_resinosa"); zc = Ha
        metallo("asta", tubo(np.array([[0, 0, z] for z in np.linspace(0.11, Ha + 0.004, 20)]), 0.009, 10), 0.0014, colore=col)
        for k in range(3):
            a = k * 2 * math.pi / 3 + math.pi / 2; u = np.array([math.cos(a), math.sin(a), 0])
            P = liscia([[0, 0, 0.16], u * 0.08 + [0, 0, 0.07], u * 0.2 + [0, 0, 0.006], u * 0.24 + [0, 0, 0.012]], 0.003)
            metallo(f"zampa_{k + 1}", piatto(P, 0.016, 0.007, su=(-u[1], u[0], 0)), 0.0013, colore=col, unito=["asta"]); APPOGGIO.append(f"zampa_{k + 1}")
        base_parte = "asta"
    # cestello: 8 bandelle curve dal fondo all'orlo, due cerchi, i capi in alto ricurvi in fuori
    nb = 8
    for k in range(nb):
        a = k * 2 * math.pi / nb; u = np.array([math.cos(a), math.sin(a), 0])
        P = liscia([[0, 0, zc - 0.004], u * Rc * 0.45 + [0, 0, zc + 0.004], u * Rc * 0.95 + [0, 0, zc + hc_ * 0.5], u * Rc * 1.08 + [0, 0, zc + hc_], u * Rc * 1.25 + [0, 0, zc + hc_ * 1.12]], 0.003)
        metallo(f"bandella_{k + 1}", piatto(P, 0.012, 0.004, su=(-u[1], u[0], 0)), 0.0011, colore=col, unito=[base_parte])
    for j, (t, rr_) in enumerate(((0.5, 0.95), (1.0, 1.08))):
        A = np.linspace(0, 2 * math.pi, 120)
        P = np.c_[(Rc * rr_ + 0.004) * np.cos(A), (Rc * rr_ + 0.004) * np.sin(A), np.full(120, zc + hc_ * t)]
        metallo(f"cerchio_{j + 1}", piatto(P, 0.012, 0.004, su=(0, 0, 1)) if False else tubo(P, 0.0035, 6, chiudi=False), 0.0011, colore=col, unito=["bandella_*"])
    # schegge di resinosa (ceppi di pino): prismi irregolari ammucchiati, resina lucida sulle facce di spacco
    g = np.random.default_rng(SEME_P + 21); ns = int(g.integers(9, 15)); PUNTE_S = []; FONDO_S = []
    for k in range(ns):
        L = g.uniform(0.08, 0.15); w = g.uniform(0.014, 0.026); th = g.uniform(0.01, 0.018)
        a = g.uniform(0, 6.28)
        if k < 3:     # in fondo, quasi coricate attraverso il centro, sulle bandelle che si stringono
            inc = g.uniform(0.05, 0.2); cen = np.array([g.normal(0, 0.006), g.normal(0, 0.006), zc + 0.004 + th * 0.4 + k * th * 0.8])
            dirv = np.array([math.cos(a) * math.cos(inc), math.sin(a) * math.cos(inc), math.sin(inc)])
        else:         # ritte e inclinate, col piede sul mucchio di fondo
            inc = g.uniform(0.9, 1.35); dirv = np.array([math.cos(a) * math.cos(inc), math.sin(a) * math.cos(inc), math.sin(inc)])
            cen = np.array([0.0, 0.0, zc + 0.006 + th * 2.4]) + dirv * (L / 2 - 0.012) + np.r_[g.normal(0, 0.004, 2), 0.0]
        nm = f"scheggia_{k + 1}"
        (PUNTE_S if k >= 3 else FONDO_S).append((cen + dirv * L * 0.45, cen + np.array([0, 0, th * 0.45]), dirv))
        bm = prisma([(-w / 2, -th / 2), (w / 2, -th / 2 + g.normal(0, 0.002)), (w / 2 * 0.8, th / 2), (-w / 2 * 0.9, th / 2)], -L / 2, L / 2)
        def _pos(P, cen=cen, dirv=dirv):
            z = np.array([0, 0, 1.0]); ax = np.cross(z, dirv); s = np.linalg.norm(ax); c_ = float(np.dot(z, dirv)); ax /= max(s, 1e-9)
            K_ = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); Rm = np.eye(3) + s * K_ + (1 - c_) * K_ @ K_
            return mondo(P @ Rm.T + cen)
        def _ts(P, N, c, L=L):
            c = mescola(c, smooth(0.4, 0.9, rumore(P, 25, 3, 681)), TIN["resina_lucida"], 0.5)
            if ACCESA: c = mescola(c, smooth(L * 0.1, L / 2, P[:, 2]), TIN["carbonizzato"], 0.9)
            return c
        pezzo(nm, bm, 0.0018, 2, smusso=0.002, spigoli=0.002, locale=lambda P, N: P + N * (0.0015 * rumore(P, 40, 3, 683))[:, None], extra=_ts, posa=_pos)
        unisci(nm, "bandella_*") if k == 0 else unisci(nm, "scheggia_*")
    difetto("schegge", f"{ns} schegge di resinosa nel cestello", "il ceppo di pino resinoso brucia a lungo con fiamma fumosa (canonico)")
    if ACCESA:
        # come nei cestelli veri (fiaccole di pino resinoso): un corpo di fiamma basso sul mucchio e lingue
        # separate che salgono dalle punte delle schegge ritte, ciascuna piegata dal tiraggio
        fiamma("fiamma", np.array([0, 0, zc + hc_ * 0.55]), 0.15, 0.08, mondo, piega=(0.015, 0.0), lingue=3, seme=SEME_P + 9, unito=["scheggia_*"])
        punte = sorted(PUNTE_S, key=lambda t: -t[0][2])[:5]
        for j, (pt, _, dv) in enumerate(punte):
            fiamma(f"lingua_{j + 1}", pt - np.array([0, 0, 0.01]), g.uniform(0.07, 0.13), g.uniform(0.022, 0.034), mondo,
                   piega=(dv[0] * 0.03 + 0.01, dv[1] * 0.03), lingue=1, seme=SEME_P + 30 + j, unito=["scheggia_*"])
        FIAMME.append((np.array([0, 0, zc + hc_ + 0.06]), 0.2))
        for k in range(6):
            _, top, _ = FONDO_S[k % len(FONDO_S)]; a = g.uniform(0, 6.28); rr_ = g.uniform(0.004, 0.02)
            pezzo(f"brace_{k + 1}", cumulo(top[0] + rr_ * math.cos(a), top[1] + rr_ * math.sin(a), top[2] - 0.004, 0.02, 0.016, 0.016, esp=2.0), 0.0012, 2, smusso=0.0, spigoli=0.0, materia="fiamma",
                  colore=TIN["brace"], posa=mondo, extra=lambda P, N, c: mescola(c, smooth(0.0, 0.8, rumore(P, 60, 3, 691)), TIN["carbonizzato"], 0.7))
            unisci(f"brace_{k + 1}", "scheggia_*")
    H_LUME = zc + hc_ * 1.2 + (0.3 if ACCESA else 0.0); R_LUME = Rc * 1.4 if muro else 0.26
    M.update({"cesto": round(2 * Rc, 3), "schegge": ns, "al_muro": muro})

def tipo_torcia():
    global H_LUME, R_LUME, WALL_Y
    L = R.misura("lungo_torcia"); te = R.misura("testa_torcia")
    if POS == "al_muro":
        WALL_Y = 0.2; inc = math.radians(14); v = np.array([0, math.sin(inc), math.cos(inc)])
        b0 = np.array([0, WALL_Y - 0.002 - 0.031 - (L - te / 2) * math.sin(inc), 0.0])
        torcia("torcia", b0, v, L, te, [])
        SPEC.append(("torcia_bastone", ["pavimento"])); SPEC.append(("torcia_stoppa_*", ["muro"])); H_LUME = L
    else:
        v = np.array([1.0, 0.25, 0.0]); v /= np.linalg.norm(v)
        b0 = np.array([-L / 2, -0.05, 0.0155])
        # posata: il bastone appoggia sul piano, la testa (più grossa) lo solleva in punta
        a = math.atan2(0.034 - 0.0175, L); v = np.array([math.cos(a) * 0.97, 0.25 * math.cos(a), math.sin(a)]); v /= np.linalg.norm(v)
        torcia("torcia", b0, v, L, te, [])
        APPOGGIO.append("torcia_bastone"); H_LUME = 0.07
    R_LUME = L * 0.6
    M.update({"lungo": round(L, 3), "testa": round(te, 3)})

{"lucerna_a_olio_aperta": tipo_lucerna, "lampada_a_grasso_di_pietra": tipo_grasso, "candela_di_sego_su_bugia": tipo_bugia,
 "candeliere": tipo_candeliere, "lanterna_di_corno": tipo_lanterna, "portatorcia_a_muro": tipo_portatorcia,
 "lampada_appesa_a_catena": tipo_appesa, "lampadario_a_corona": tipo_corona, "braciere_di_resinosa": tipo_resinosa,
 "torcia_in_mano": tipo_torcia}[TIPO]()

if POS == "appeso" or (POS == "al_muro" and TIPO in ("lanterna_di_corno", "lucerna_a_olio_aperta")):
    APPOGGIO = ["anello_alto"] if TIPO in ("lampada_appesa_a_catena", "lampadario_a_corona") else (["anello"] if APP == "manico_ad_anello" and TIPO == "lanterna_di_corno" else ["gancio"])
# ================================================================ l'appoggio vero
FUMO = FUL == "macchia_sul_muro"
def tinta_intonaco(P, N, c, fiamme_mondo):
    c = mescola(c, smooth(0.25, 0.9, rumore(P, 6, 3, 701)) * 0.5, TIN["intonaco_scuro"], 0.3)
    c = mescola(c, smooth(0.15, 0.0, P[:, 2] + 0.03 * rumore(P, 9, 3, 703)), COL["sporco"], 0.45)
    if FUMO:
        for f, h in fiamme_mondo:
            c = mescola(c, pennacchio(P, f[0], f[2], 0, 0.02 + h * 0.15, 0.35 + h * 2.0), TIN["fuliggine"], 0.85)
    return c

def muro_con(nome, x0, x1, z0, z1, y0, y1, fiamme_mondo, buco=None):
    """Tratto di muro intonacato da terra; buco = (xa, xb, za, zb, prof) apre una nicchia profonda prof con fondo e
    piano di pietra. Il muro arriva a terra: niente pezzi sospesi."""
    CR = R.segno("crepa_intonaco") if nome == "muro" else None
    def _ex(P, N, c): return tinta_intonaco(P, N, c, fiamme_mondo)
    loc = lambda P, N: P + np.c_[np.zeros(len(P)), 0.003 * rumore(P, 4, 3, 705) * (P[:, 1] < y0 + 0.01), np.zeros(len(P))]
    if buco is None:
        pezzo(nome, prisma([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1), 0.009, 0, smusso=0.01, spigoli=0.004, materia="oggetto", colore=TIN["intonaco"], locale=loc, extra=_ex)
        return [nome]
    xa, xb, za, zb, prof = buco; parti = []
    for k, (a_, b_, c_, d_) in enumerate(((x0, x1, z0, za), (x0, x1, zb, z1), (x0, xa, za - 0.02, zb + 0.02), (xb, x1, za - 0.02, zb + 0.02))):   # i fianchi entrano nei corsi sopra e sotto: niente fessure agli angoli
        nm = f"{nome}_{k + 1}"; pezzo(nm, prisma([(a_, y0), (b_, y0), (b_, y1), (a_, y1)], c_, d_), 0.009, 0, smusso=0.006, spigoli=0.004, materia="oggetto", colore=TIN["intonaco"], locale=loc, extra=_ex)
        parti.append(nm)
    for k in range(1, 4): unisci(f"{nome}_{k + 1}", f"{nome}_1", f"{nome}_2") if k > 1 else None
    pt = PIE[1]
    def _tn(P, N, c):
        c = mescola(c, smooth(0.3, 0.9, rumore(P, 18, 3, 711)), pt * 0.75, 0.35)
        if FUMO:
            for f, h in fiamme_mondo: c = mescola(c, pennacchio(P, f[0], f[2], 0, 0.015 + h * 0.2, 0.25), TIN["fuliggine"], 0.9)
        return c
    pezzo(f"{nome}_fondo", prisma([(xa - 0.01, y0 + prof), (xb + 0.01, y0 + prof), (xb + 0.01, y1), (xa - 0.01, y1)], za - 0.01, zb + 0.01), 0.006, 0, smusso=0.004, spigoli=0.004, materia="oggetto", colore=pt * 0.9, extra=_tn)
    pezzo(f"{nome}_piano", prisma([(xa - 0.005, y0 - 0.025), (xb + 0.005, y0 - 0.025), (xb + 0.005, y0 + prof + 0.005), (xa - 0.005, y0 + prof + 0.005)], za - 0.04, za + 0.001), 0.005, 0, smusso=0.006, spigoli=0.004,
          materia="oggetto", colore=pt, extra=_tn, locale=lambda P, N: P + N * (0.0007 * rumore(P, 8, 2, 713))[:, None])
    unisci(f"{nome}_fondo", f"{nome}_3", f"{nome}_4"); unisci(f"{nome}_piano", f"{nome}_1")
    unisci(f"{nome}_3", f"{nome}_1"); unisci(f"{nome}_4", f"{nome}_1"); unisci(f"{nome}_2", f"{nome}_3", f"{nome}_4")
    return parti + [f"{nome}_piano"]

def fiamme_mondo(): return [(f + OFF, h) for f, h in FIAMME]

if POS == "sul_tavolo":
    w = max(0.42, R_LUME * 3.2); dd = max(0.3, R_LUME * 2.4)
    if TIPO == "torcia_in_mano": w = max(w, 0.85)
    OFF = np.array([0.0, 0.0, 0.0])
    def _tp(P, N, c):
        c = mescola(c, smooth(0.45, 0.9, rumore(P, 6, 3, 721)), COL["sporco"], 0.25)
        if TIPO == "lucerna_a_olio_aperta": c = mescola(c, smooth(R_LUME * 0.9, R_LUME * 0.5, np.hypot(P[:, 0] + 0.01, P[:, 1] + 0.01)) * (P[:, 2] > -0.003), TIN["olio_lume"] * 0.5, 0.45)
        return c
    # piano del tavolo: due assi accostate (spigolo di un tavolo, non un'asse nel vuoto: il pezzo è il tavolo intero nella stanza)
    yg = 0.03 + dd * 0.15
    def _tp2(P, N, c): return mescola(_tp(P, N, c), smooth(0.0022, 0.0006, np.abs(P[:, 1] - yg)), COL["sporco"], 0.9)    # giunto fra due assi
    pezzo("piano", prisma([(-w / 2, -dd / 2), (w / 2, -dd / 2), (w / 2, dd / 2), (-w / 2, dd / 2)], -0.035, 0.0), 0.004, 0, smusso=0.003, spigoli=0.002, extra=_tp2,
          incidi=lambda P, N: P - np.c_[np.zeros((len(P), 2)), 0.0015 * smooth(0.0025, 0.0008, np.abs(P[:, 1] - yg)) * (P[:, 2] > -0.004)])
    BASE = ["piano"]
    difetto("appoggio", "sul piano di un tavolo (due assi)", "posizione sul tavolo: si vede il tratto di piano attorno")
elif POS == "a_terra":
    rr = max(0.32, R_LUME * 1.8); g = np.random.default_rng(SEME_P + 31)
    cont = [((rr * (0.85 + 0.15 * g.random())) * math.cos(t), (rr * (0.85 + 0.15 * g.random())) * math.sin(t) * 0.85) for t in np.linspace(0, 2 * math.pi, 22, endpoint=False)]
    tt = TERRA[int(g.integers(0, len(TERRA)))]
    pezzo("pavimento", prisma(cont, -0.03, 0.0), 0.006, 2, smusso=0.01, spigoli=0.003, materia="oggetto", colore=tt,
          locale=lambda P, N: P + np.c_[np.zeros((len(P), 2)), 0.0015 * rumore(P, 14, 3, 731) * (P[:, 2] > -0.01)],
          extra=lambda P, N, c: mescola(mescola(c, smooth(0.3, 0.9, rumore(P, 20, 3, 733)), tt * 0.7, 0.35), smooth(0.4, 0.95, rumore(P, 70, 2, 735)), TIN["paglia_scura"], 0.2))
    BASE = ["pavimento"]
    if TIPO == "torcia_in_mano": pass
    difetto("appoggio", "su un tratto di pavimento in terra battuta", "posizione a terra")
elif POS == "nella_nicchia":
    zn = 1.05; OFF = np.array([0.0, 0.0, zn])
    wn = max(0.22, R_LUME * 2 + 0.08); hn = max(0.26, H_LUME + 0.12); prof = max(0.18, R_LUME * 2 + 0.06)
    y0 = -prof + 0.06
    fm = fiamme_mondo()
    BASE = muro_con("muro", -max(0.4, wn / 2 + 0.25), max(0.4, wn / 2 + 0.25), 0.0, zn + hn + 0.45, y0, y0 + prof + 0.12, fm, buco=(-wn / 2, wn / 2, zn, zn + hn, prof))
    BASE = ["muro_piano"]
    # l'architrave annerito dal fumo dentro e sopra l'apertura (fm già nella tinta del muro)
    difetto("appoggio", f"in una nicchia larga {wn:.2f} m, alta {hn:.2f} m, scavata nel muro", "posizione nella nicchia")
elif POS == "appeso":
    zf = R.misura("zona_appeso"); OFF = np.array([0.0, 0.0, zf - (0.0 if TIPO != "lanterna_di_corno" else 0.0)])
    zt = OFF[2] + TOP[2] + 0.05
    # gancio a S dalla trave al punto d'appendere
    P = liscia([[0, 0, zt + 0.02], [0, 0, zt - 0.01], [0, 0.012, zt - 0.03], [0, 0.0, zt - 0.048], [0, -0.006, zt - 0.04]], 0.002)
    pezzo("gancio_trave", tubo(P, 0.003, 8), 0.0009, 2, smusso=0.0, spigoli=0.0, materia="metallo", colore=METALLI["ferro"]["base"], extra=tinta_metallo)
    OFF = OFF + np.array([0, 0, 0])
    # il lume si alza o si abbassa perché il punto d'appendere stia sul fondo del gancio
    OFF[2] = (zt - 0.048) - TOP[2] + 0.004
    fm = fiamme_mondo()
    def _tv(P, N, c):
        if FUMO:
            for f, h in fm:
                d = np.hypot(P[:, 0] - f[0], P[:, 1] - f[1]); c = mescola(c, np.exp(-(d / (0.06 + 0.3 * (zt - f[2])))**2) * smooth(zt + 0.03, zt + 0.0, P[:, 2]), TIN["fuliggine"], 0.85)
        return c
    XT = max(0.4, R_LUME + 0.18)
    pezzo("trave", prisma([(-XT - 0.06, -0.07), (XT + 0.06, -0.07), (XT + 0.06, 0.07), (-XT - 0.06, 0.07)], zt, zt + 0.16), 0.006, 0, smusso=0.008, spigoli=0.005, extra=_tv)
    unisci("gancio_trave", "trave")
    BASE = ["gancio_trave"]
    difetto("appoggio", "appeso al gancio di una trave del soffitto", "posizione appeso: la trave regge il peso")
    # la trave poggia su due pali (pezzo di struttura della stanza): niente travi nel vuoto
    for k, x in enumerate((-XT, XT)):
        pezzo(f"palo_{k + 1}", prisma([(x - 0.06, -0.06), (x + 0.06, -0.06), (x + 0.06, 0.06), (x - 0.06, 0.06)], 0.0, zt + 0.004), 0.007, 2, smusso=0.008, spigoli=0.005)
        unisci(f"palo_{k + 1}", "trave")
elif POS == "al_muro":
    zm = R.misura("zona_muro")
    wy = WALL_Y if WALL_Y is not None else 0.03
    if TIPO in ("lanterna_di_corno", "lucerna_a_olio_aperta"):
        # appesa a un chiodo a gancio piantato nel muro, il cui fondo arriva al punto d'appendere (TOP)
        OFF = np.array([0.0, 0.0, zm]); tp = TOP + OFF; wy = float(tp[1]) + 0.045
        P = liscia([[tp[0], wy + 0.03, tp[2] + 0.004], [tp[0], wy, tp[2] + 0.004], [tp[0], (wy + tp[1]) / 2, tp[2] + 0.003], [tp[0], tp[1], tp[2] - 0.003], [tp[0], tp[1] - 0.008, tp[2] + 0.008]], 0.002)
        pezzo("chiodo_muro", tubo(P, 0.0032, 8), 0.0009, 2, smusso=0.0, spigoli=0.0, materia="metallo", colore=METALLI["ferro"]["base"], extra=tinta_metallo)
        BASE = ["chiodo_muro"]
    elif TIPO == "torcia_in_mano":
        OFF = np.array([0.0, 0.0, 0.0]); BASE = None
    else:
        OFF = np.array([0.0, 0.0, zm - ATT[2]]); BASE = None
    fm = fiamme_mondo()
    parti_muro = muro_con("muro", -0.4, 0.4, 0.0, max(zm + 0.75, H_LUME + 0.4), wy - 0.002, wy + 0.08, fm)
    if TIPO == "torcia_in_mano":
        pezzo("pavimento", prisma([(-0.4, -0.3), (0.4, -0.3), (0.4, wy + 0.08), (-0.4, wy + 0.08)], -0.03, 0.0), 0.007, 2, smusso=0.008, spigoli=0.003, materia="oggetto",
              colore=TERRA[0], extra=lambda P, N, c: mescola(c, smooth(0.3, 0.9, rumore(P, 20, 3, 741)), TERRA[0] * 0.7, 0.35))
        unisci("muro", "pavimento"); BASE = ["pavimento", "muro"]
    elif BASE is None: BASE = ["muro"]
    else: unisci(BASE[0], "muro")
    difetto("appoggio", "al muro intonacato", "posizione al muro")
for p in APPOGGIO: unisci(p, *BASE)
for p, b_ in SPEC: unisci(p, *b_)
for f, h in FIAMME: luce_puntiforme(f + OFF, 1.2 + 14 * h)
M["fuochi"] = len(FIAMME)
LATO_P = None
