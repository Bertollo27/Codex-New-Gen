# Forma della macrocategoria BRACIERE (O12222 pezzo singolo): un letto di fuoco (carbone, braci, ceppi, cenere) e ciò
# che lo contiene (vasca di ferro battuto su gambe, vasca di terracotta, scaldino, vasca di bronzo fusa, cerchio di
# pietre del focolare a terra). Variabili dalla scheda (ricerca-reale/schede-variabili/braciere.json, mappata in
# regole/braciere.json): tipo, acceso (spento, braci, fiamma), piedi, prese, sopra (treppiede con pentola, spiedo,
# grata), posizione (centro della stanza, accanto al letto, bottega, corpo di guardia), vicini (legna, attizzatoio e
# paletta), decoro (traforo, stemma).
# Riferimenti dal vero: braciere di ferro battuto, Spagna XIII-XIV sec. (vasca battuta con l'orlo arrotolato, gambe
# piatte a ricciolo ribattute, anello di rinforzo); bracieri del V&A (O92547, O90175); riparazione a grappe delle
# ceramiche (fori ai due lati della crepa, grappa di ferro o piombo: Florida Museum, «mending pottery»).
# Ogni braciere porta il suo pavimento (terra battuta, assi accanto al letto, cotto della bottega, lastre del corpo di
# guardia): niente pezzi che galleggiano. Asse Z in alto, davanti = -Y; lati del modello: destra = -X, sinistra = +X.
import bpy, bmesh, math, json, os
import numpy as np
from legno import *
import legno
from regole import CARTELLA_REGOLE
exec(open(os.path.join(os.path.dirname(__file__), "attrezzi_geo.py"), encoding="utf-8").read())

def _matd(nome): return json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", nome + ".json"), encoding="utf-8"))
def _mat(nome): return {k: lin(v) for k, v in _matd(nome)["colori"].items()}
TIN = _mat("tinte-contenuti_e_segni"); TER = _mat("stoviglia-terracotta_grezza")
PIE = [lin(t) for t in _matd("pietra-calcare-chiaro")["tinte"]]; TERRA = [lin(t) for t in _matd("terra-battuta-bruna")["tinte"]]
ARE = [lin(t) for t in _matd("pietra-arenaria-bruna")["tinte"]]
FERRO = {"base": np.array([0.16, 0.155, 0.15]), "chiaro": np.array([0.46, 0.445, 0.43]), "patina": lin([0.42, 0.22, 0.1])}
BRONZO = {"base": np.array([0.6, 0.43, 0.2]), "chiaro": np.array([0.88, 0.7, 0.38]), "patina": lin([0.24, 0.42, 0.34])}

TIPO = R.scheda("tipo") or "braciere_di_ferro_su_piedi"; ACC = R.scheda("acceso") or "braci"
PIEDI = R.scheda("piedi") or "tre"; PRESE = R.scheda("prese") or "due_anelli"; SOPRA = R.scheda("sopra") or "niente"
POS = R.scheda("posizione") or "centro_stanza"; VIC = R.scheda("vicini") or "niente"; DEC = R.scheda("decoro") or "nessuno"
_var = R.registro.get("variabili", {})
def non_si_applica(g, perche):
    if g in _var: _var[g]["stato"] = f"non si applica: {perche}"
def nota(g, testo):
    if g in _var: _var[g]["nota"] = testo
RR = R.caso("braciere"); LUS = float(R.lusso if R.lusso is not None else 0.2)
M = {"tipo": TIPO}

# ---------------------------------------------------------------- coerenze (la scelta del master può averle scavalcate)
if TIPO == "focolare_a_terra":
    for g_, v_ in (("piedi", PIEDI), ("prese", PRESE), ("decoro", DEC)):
        if v_ not in ("nessuno", "nessuna"): non_si_applica(g_, "il focolare è un cerchio di pietre nel pavimento")
    PIEDI, PRESE, DEC = "nessuno", "nessuna", "nessuno"
    if POS == "accanto_al_letto": non_si_applica("posizione", "il fuoco aperto non si fa accanto al letto: centro della stanza"); POS = "centro_stanza"
if TIPO == "braciere_di_ferro_su_piedi" and PIEDI == "nessuno":
    non_si_applica("piedi", "il braciere di ferro sta sulle sue gambe"); PIEDI = "tre"
if TIPO == "braciere_di_terracotta" and PRESE == "manico_lungo":
    non_si_applica("prese", "la terracotta non regge un manico lungo: due prese a orecchia"); PRESE = "due_anelli"
if TIPO == "scaldino_portatile":
    if SOPRA != "niente": non_si_applica("sopra", "sullo scaldino non si cucina"); SOPRA = "niente"
    if PRESE != "nessuna": nota("prese", "lo scaldino si porta per il suo manico ad arco")
    if ACC == "fiamma": non_si_applica("acceso", "nello scaldino solo braci coperte di cenere"); ACC = "braci"
MATE = {"braciere_di_ferro_su_piedi": "ferro", "braciere_di_terracotta": "terracotta", "braciere_di_bronzo": "bronzo",
        "focolare_a_terra": "pietra", "scaldino_portatile": "ottone" if LUS >= 0.45 else "terracotta"}[TIPO]
MET = BRONZO if MATE in ("bronzo", "ottone") else FERRO
ACCESO = ACC != "spento"; FIAMMA = ACC == "fiamma"
RUGG = R.segno("ruggine") if MATE == "ferro" or SOPRA != "niente" else None
N_AMM = R.conta("ammaccature") if MATE in ("ferro", "bronzo", "ottone") else 0
SBEC = R.segno("sbeccature") if MATE == "terracotta" else None
CREPA = R.segno("crepa_graffata") if MATE == "terracotta" and TIPO == "braciere_di_terracotta" else None
CENERE = R.segno("cenere_sparsa")
STORTA = R.segno("gamba_storta") if TIPO == "braciere_di_ferro_su_piedi" else None
difetto("braciere", f"{TIPO.replace('_', ' ')}, {ACC}", "tipo e variabili dalla scheda delle variabili")

OFF = np.zeros(3)
def mondo(P): return P + OFF
APPOGGIO = []                   # parti che toccano il pavimento
FIAMME = []                     # (centro, forza) per le luci
LETTO = None                    # nome del letto di fuoco (carbone o cenere)

def ruota_su(dirv):
    """Matrice che porta l'asse Z sulla direzione dirv."""
    z = np.array([0, 0, 1.0]); dirv = np.asarray(dirv, float) / np.linalg.norm(dirv)
    ax = np.cross(z, dirv); s = np.linalg.norm(ax); c_ = float(np.dot(z, dirv))
    if s < 1e-9: return np.eye(3) if c_ > 0 else np.diag([1, -1, -1.0])
    ax /= s; K_ = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
    return np.eye(3) + s * K_ + (1 - c_) * K_ @ K_

def unisci_bm(lista):
    """Più maglie bmesh in una (pezzi minuti come i carboni: un oggetto solo, meno peso)."""
    tot = bmesh.new(); me = bpy.data.meshes.new("tmp_unione")
    for b in lista: b.to_mesh(me); b.free(); tot.from_mesh(me)
    bpy.data.meshes.remove(me); return tot

def tinta_ferro(P, N, c):
    """Ferro battuto: scaglia nera di forgia, nudo dove si strofina, ruggine fine nei cavi; vicino al fuoco
    il ferro rinvenuto si fa grigio violaceo e la scaglia si sfoglia."""
    if RUGG: c = mescola(c, smooth(0.35, 0.85, rumore(P, 70, 3, 501)) * smooth(0.25, 0.85, rumore(P, 9, 3, 503)), FERRO["patina"], 0.7 * RUGG)
    return c

def tinta_bronzo(P, N, c):
    """Ottone e bronzo d'uso (V&A O92547): bruniti scuri e caldi in modo uniforme, appena più chiari dove si
    strofinano (orli e parti sporgenti in alto), il verderame solo in puntini fini nei sottosquadri. Niente macchie
    larghe: su una materia tutta metallica una macchia di patina riflette il buio e si legge come mimetica."""
    c = c * (0.82 + 0.1 * smooth(0.3, 0.8, rumore(P, 3, 2, 509)))[:, None]                      # brunitura uniforme, ondeggia appena
    c = mescola(c, smooth(0.2, 0.9, N[:, 2]) * smooth(0.6, 0.9, rumore(P, 4, 2, 511)), BRONZO["chiaro"], 0.25)   # lucido dove passa lo straccio
    return mescola(c, smooth(-0.2, -0.7, N[:, 2]) * smooth(0.82, 0.95, rumore(P, 260, 2, 505)), BRONZO["patina"], 0.35)

def tinta_terracotta(P, N, c):
    c = mescola(c, smooth(0.2, 0.9, rumore(P, 14, 3, 621)), TER["scuro"], 0.35)
    return mescola(c, smooth(0.5, 0.95, rumore(P, 120, 2, 623)), TER["chiaro"], 0.25)

def metallo(nome, bm, vox, extra=None, unito=(), colore=None, locale=None, foglio=None):
    ex = extra or (tinta_bronzo if MET is BRONZO else tinta_ferro)
    pezzo(nome, bm, vox, 2, smusso=0.0, spigoli=0.0, materia="metallo", colore=MET["base"] if colore is None else colore,
          extra=ex, posa=mondo, locale=locale, foglio=foglio)
    if unito: unisci(nome, *unito)

def ferro(nome, bm, vox, unito=(), extra=None):
    pezzo(nome, bm, vox, 2, smusso=0.0, spigoli=0.0, materia="metallo", colore=FERRO["base"], extra=extra or tinta_ferro, posa=mondo)
    if unito: unisci(nome, *unito)

def vasca(nome, prof, spess, lati, colore, materia, extra, locale=None, togli=None, unito=()):
    """Vasca girata come foglio (lamiera battuta, terracotta): prof = [(z, r)] dal centro del fondo all'orlo, fitto.
    togli(centri) → maschera delle facce da togliere (traforo vero: fori passanti)."""
    A = np.linspace(0, 2 * math.pi, lati, endpoint=False); Pg = np.zeros((len(prof), lati, 3))
    for i, (z, r) in enumerate(prof): Pg[i, :, 0] = r * np.cos(A); Pg[i, :, 1] = r * np.sin(A); Pg[i, :, 2] = z
    bm = griglia(Pg, chiudi_u=True); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    if togli is not None:
        bm.faces.ensure_lookup_table()
        C = np.array([tuple(f.calc_center_median()) for f in bm.faces]); m = togli(C)
        bmesh.ops.delete(bm, geom=[f for f, k in zip(list(bm.faces), m) if k], context="FACES_ONLY")
    pezzo(nome, bm, 0.0012, 2, smusso=0.0, spigoli=0.0, materia=materia, colore=colore, extra=extra, foglio=spess, posa=mondo, locale=locale)
    if unito: unisci(nome, *unito)
    if nome == "vasca": VASCA_PROF[:] = list(prof); VASCA_SP[0] = spess

VASCA_PROF = []; VASCA_SP = [0.0]

def profilo_fitto(curva, n=26):
    """Ricampiona una curva (z, r) a passo uniforme (vertici fitti per i contatti)."""
    P = np.asarray(curva, float); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    s = np.linspace(0, L[-1], n); return list(zip(np.interp(s, L, P[:, 0]), np.interp(s, L, P[:, 1])))

def fori_traforo(zc, hz, n, rf):
    """Traforo: corona di fori tondi e a goccia alternati, centrati a quota zc (il fabbro li buca a punzone)."""
    def f(C):
        a = np.arctan2(C[:, 1], C[:, 0]); u = (a * n / (2 * math.pi)) % 1.0
        d1 = np.hypot((u - 0.5) * 2 * math.pi * np.hypot(C[:, 0], C[:, 1]) / n, C[:, 2] - zc)
        u2 = (u + 0.5) % 1.0; d2 = np.hypot((u2 - 0.5) * 2 * math.pi * np.hypot(C[:, 0], C[:, 1]) / n, (C[:, 2] - (zc + hz * 0.55)) * 1.4)
        return (d1 < rf) | (d2 < rf * 0.55)
    return f

# ================================================================ il letto di fuoco
def letto_di_fuoco(zfondo, curva_in, livello, cupola, unito, rmax=None):
    """Carbone (o cenere) che riempie la vasca fino a «livello»: solido girato che segue la parete interna (curva_in:
    funzione r → z della faccia interna) e si alza a cupola. Sopra: pezzi di carbone, braci che ardono sotto un velo
    di cenere, fiamme basse se acceso a fiamma."""
    global LETTO
    rl = rmax if rmax is not None else 0.0
    if rmax is None:                                   # il raggio dove la parete interna arriva al livello del carbone
        rs = np.linspace(0, ORLO_R, 400); zz = np.array([curva_in(r) for r in rs]); i = int(np.argmax(zz >= livello))
        rl = float(rs[i - 1]) if i > 0 else float(rs[-1]) * 0.95
    # il letto sta 4 mm dentro la parete: sulla parete quasi verticale la quota letta da curva_in cade sul foglio
    # della vasca e il carbone usciva attraverso il metallo (macchie bianche e nere sul fianco)
    prof = [(curva_in(r) + 0.0012, max(r - 0.004 * (r / rl) ** 3, 0.0)) for r in np.linspace(0.0, rl * 0.985, 14)]
    prof += [(livello + cupola * (1 - (r / rl) ** 2), r) for r in np.linspace(rl * 0.985, 0.0, 12)]
    if VASCA_PROF:                                     # mai oltre la parete: raggio della vasca a quella quota meno spessore e 2 mm
        zv = np.array([q[0] for q in VASCA_PROF]); rv = np.array([q[1] for q in VASCA_PROF]); o = np.argsort(zv)
        def rmur(z): return float(np.interp(z, zv[o], np.maximum.accumulate(rv[o]))) - VASCA_SP[0] - 0.002
        prof = [(z, min(r, max(rmur(z), 0.0))) for z, r in prof]
    prof[0] = (prof[0][0], 1e-6); prof[-1] = (prof[-1][0], 1e-6)
    def sup(r): return livello + cupola * (1 - (np.clip(r / rl, 0, 1)) ** 2)
    def _tl(P, N, c):
        # cenere fine e grigia (grana minuta, non macchie): dove è sottile traspare il nero, la brace solo a puntini
        c = mescola(c, 0.55 + 0.45 * smooth(0.3, 0.8, rumore(P, 160, 2, 801)), TIN["forgia_cenere"] * 0.8, 0.8 if not ACCESO else 0.55)
        if ACCESO: c = mescola(c, smooth(0.8, 0.92, rumore(P, 120, 2, 803)) * smooth(0.0, 0.6, N[:, 2]), TIN["forgia_brace_rossa"] * 0.45, 0.6)
        return c
    pezzo("letto", girato(prof, 48), 0.003, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["forgia_carbone"], extra=_tl, posa=mondo,
          locale=lambda P, N: P + N * (0.004 * rumore(P, 18, 3, 805) * smooth(0.2, 0.8, N[:, 2]))[:, None])
    unisci("letto", *unito); LETTO = "letto"
    # pezzi di carbone di legna (spigolosi, con le fessure della fibra) e braci
    g = np.random.default_rng(SEME_P + 81); sc0 = float(np.clip(rl / 0.2, 0.45, 1.0)); n = int(np.clip(rl * 300 / sc0 ** 1.5, 24, 140))
    spenti, accese = [], []
    for k in range(n):
        a = g.uniform(0, 6.28); r = rl * math.sqrt(g.uniform(0, 0.8)); x, y = r * math.cos(a), r * math.sin(a)
        sc = float(np.clip(rl / 0.2, 0.45, 1.0))                  # in un vaso piccolo il carbone è minuto (spezzato a mano)
        L = g.uniform(0.014, 0.038) * sc; w = g.uniform(0.01, 0.022) * sc; h = g.uniform(0.008, 0.017) * sc
        bm = prisma([(-L / 2, -w / 2), (L / 2, -w / 2 + g.normal(0, 0.002)), (L / 2 * 0.8, w / 2), (-L / 2 * 0.9, w / 2 * 0.9)], -h / 2, h / 2)
        Rm = ruota_su([g.normal(0, 0.35), g.normal(0, 0.35), 1.0]) @ np.array([[math.cos(a * 3), -math.sin(a * 3), 0], [math.sin(a * 3), math.cos(a * 3), 0], [0, 0, 1]])
        cen = np.array([x, y, sup(r) + h * 0.15])
        for v in bm.verts: v.co = tuple(Rm @ np.array(v.co) + cen)
        (accese if ACCESO and g.random() < (0.45 if FIAMMA else 0.3) * (1.3 - r / rl) else spenti).append(bm)
    def _tc(P, N, c):                                  # fessure della fibra e cenere chiara sugli spigoli in alto
        c = mescola(c, (np.sin(P[:, 0] * 900 + 3 * rumore(P, 30, 2, 811)) > 0.82), TIN["carbone"] * 0.4, 0.7)
        return mescola(c, smooth(0.5, 0.9, N[:, 2]) * smooth(0.4, 0.8, rumore(P, 60, 2, 813)), TIN["cenere"] * 0.75, 0.5)
    if spenti:
        pezzo("carboni", unisci_bm(spenti), 0.0016, 2, smusso=0.0, spigoli=0.0015, materia="oggetto", colore=TIN["carbone_lucido"], extra=_tc, posa=mondo)
        unisci("carboni", "letto")
    if accese:
        def _tb(P, N, c):                              # la brace arde nelle fessure, la cenere la vela sopra
            c = mescola(c, smooth(0.55, 0.85, rumore(P, 50, 2, 815)), TIN["forgia_brace_gialla"] * 0.6, 0.5)
            c = mescola(c, smooth(0.2, 0.6, rumore(P, 35, 2, 819)), TIN["forgia_carbone"], 0.75)                 # parte del pezzo ancora nera
            return mescola(c, smooth(0.5, 0.9, N[:, 2]) * smooth(0.35, 0.7, rumore(P, 45, 2, 817)), TIN["cenere"] * 0.35, 0.9)
        pezzo("braci", unisci_bm(accese), 0.0016, 2, smusso=0.0, spigoli=0.0015, materia="fiamma", colore=TIN["forgia_brace_rossa"] * 0.55, extra=_tb, posa=mondo)
        unisci("braci", "letto")
        FIAMME.append((np.array([0, 0, sup(0) + 0.03 + 0.1 * min(1.0, rl / 0.2)]), (0.15 if not FIAMMA else 0.5) * min(1.0, (rl / 0.2) ** 2)))
    if FIAMMA:
        for j in range(int(g.integers(3, 6))):
            a = g.uniform(0, 6.28); r = rl * g.uniform(0, 0.5)
            fiamma(f"fiamma_{j + 1}", np.array([r * math.cos(a), r * math.sin(a), sup(r) - 0.006]), g.uniform(0.08, 0.2), g.uniform(0.04, 0.07), mondo,
                   piega=(g.normal(0, 0.02), g.normal(0, 0.02)), lingue=2, seme=SEME_P + 90 + j, unito=["letto"])
    difetto("fuoco", {"spento": "carbone spento sotto la cenere", "braci": "braci rosse velate di cenere", "fiamma": "fiamma viva sul carbone"}[ACC], "variabile «acceso» della scheda")
    return sup

# ================================================================ i tipi
H_TOT = 0.4; R_ING = 0.3; ORLO_Z = 0.3; ORLO_R = 0.25; INTERNO = None; SUP = None

def tipo_ferro():
    """Vasca battuta a mano da una lamiera, orlo arrotolato su un tondino, gambe piatte ribattute che finiscono a
    ricciolo, anello di rinforzo a metà; segni dei colpi di martello sulla vasca."""
    global H_TOT, R_ING, ORLO_Z, ORLO_R, SUP
    D = R.misura("diametro_vasca"); Rv = D / 2; Hv = Rv * RR.uniform(0.36, 0.48); sp = R.misura("lamiera")
    Ht = max(R.misura("alto_braciere"), Hv + 0.16); zb = Ht - Hv
    zf = lambda r: zb + Hv * (np.clip(r / Rv, 0, 1)) ** 1.9
    prof = profilo_fitto([(zf(r), r) for r in np.linspace(0, Rv, 60)], 30)
    gm = np.random.default_rng(SEME_P + 3); colpi = gm.uniform(-1, 1, (90, 3)) * [Rv, Rv, 0] + [0, 0, 0]
    dents = []
    for k in range(N_AMM):
        a = gm.uniform(0, 6.28); dents.append(np.array([Rv * math.cos(a), Rv * math.sin(a), zb + Hv]))
    def _bat(P, N):
        # colpi di martello: fossette larghe 1,5-2,5 cm e profonde mezzo millimetro, fitte su tutta la vasca
        from scipy.spatial import cKDTree
        Q = np.c_[P[:, 0], P[:, 1]]; tr = cKDTree(colpi[:, :2] * 0.98); d, _ = tr.query(Q)
        P = P + N * (0.0006 * np.clip(1 - (d / 0.012) ** 2, 0, 1))[:, None]
        for q in dents:                                       # ammaccatura: l'orlo spinto verso dentro
            dd = np.linalg.norm(P - q, axis=1); rad = np.hypot(P[:, 0], P[:, 1])[:, None] + 1e-6
            P = P - np.c_[P[:, 0], P[:, 1], np.zeros(len(P))] / rad * (0.007 * np.exp(-(dd / 0.035) ** 2))[:, None]
        return P
    if N_AMM: difetto("vasca", f"{N_AMM} ammaccature sull'orlo", R.dati["segni"]["ammaccature"]["motivo"])
    tog = fori_traforo(zb + Hv * 0.72, Hv * 0.2, int(Rv * 2 * math.pi / 0.05), 0.0075) if DEC == "traforo" else None
    if tog is not None:
        prof = profilo_fitto([(zf(r), r) for r in np.linspace(0, Rv, 120)], 64)
        difetto("vasca", "corona di fori punzonati sotto l'orlo", "decoro «traforo»: il fabbro buca la lamiera a punzone; l'aria tira meglio")
    def _tv(P, N, c):
        c = tinta_ferro(P, N, c)
        if ACCESO or RR.random() < 0.8: c = mescola(c, smooth(zb + Hv * 0.9, zb + Hv * 0.3, P[:, 2]) * (np.hypot(P[:, 0], P[:, 1]) < Rv * 0.97), TIN["fuliggine"], 0.6)
        c = mescola(c, smooth(zb + Hv * 0.2, zb, P[:, 2]) * smooth(0.4, 0.8, rumore(P, 30, 3, 821)), TIN["ferro_temprato"], 0.6)   # rinvenuto dal fuoco sul fondo
        return c
    vasca("vasca", prof, sp, 160 if tog is not None else 96, FERRO["base"], "metallo", _tv, locale=_bat, togli=tog)
    # orlo arrotolato: tondino sotto la lamiera ripiegata
    ferro("orlo", anello_toro(Rv + 0.002, 0.0055, (0, 0, zb + Hv - 0.002), "z", 120, 10), 0.001, unito=["vasca"])
    ORLO_Z = zb + Hv + 0.004; ORLO_R = Rv
    # gambe
    n = {"tre": 3, "quattro": 4}.get(PIEDI, 3); g = np.random.default_rng(SEME_P + 5)
    storta = int(g.integers(0, n)) if STORTA else -1
    rr_top = Rv * 0.62; zt = float(zf(rr_top)) - sp - 0.001
    curve = []
    for k in range(n):
        a = k * 2 * math.pi / n + math.pi / 2 + (math.pi / n if n == 4 else 0); u = np.array([math.cos(a), math.sin(a), 0]); t_ = np.array([-u[1], u[0], 0])
        rp = Rv * 1.02 + 0.03; pie = 0.035
        pts = [u * rr_top + [0, 0, zt], u * (rr_top + 0.04) + [0, 0, zt - 0.03], u * (rp - pie) + [0, 0, 0.11], u * (rp - pie * 0.6) + [0, 0, 0.028]]
        # ricciolo del piede: spirale verso fuori che appoggia a terra
        for s in np.linspace(0, 1.6 * math.pi, 9)[1:]:
            rad = 0.02 * (1 - s / (2.4 * math.pi)); pts.append(u * (rp - pie * 0.25 + rad * math.sin(s)) + [0, 0, 0.022 - rad * (1 - math.cos(s)) * 0.95 + 0.0 * s])
        P = liscia(pts, 0.004)
        P[:, 2] -= P[:, 2].min() - 0.004 + 0.0055
        if k == storta:
            P = P + (np.clip((zt - P[:, 2]) / zt, 0, 1) ** 2)[:, None] * t_ * 0.03
        curve.append(P)
        ferro(f"gamba_{k + 1}", piatto(P, 0.024, 0.008, su=t_), 0.0012, unito=["vasca"]); APPOGGIO.append(f"gamba_{k + 1}")
        # ribattini che fissano la gamba alla vasca (la testa tonda si vede dentro, sotto la cenere: qui quella di sotto)
        for j, dz in enumerate((0.0, -0.022)):
            q = u * (rr_top + 0.004 + j * 0.022) + [0, 0, zt + dz * 0.6 - 0.006]
            bm = girato([(-0.009, 1e-6), (-0.009, 0.0055), (-0.006, 0.006), (-0.003, 0.004), (-0.001, 1e-6)], 16)
            for v in bm.verts: v.co.x += q[0]; v.co.y += q[1]; v.co.z += q[2]
            ferro(f"ribattino_{k + 1}_{j + 1}", bm, 0.0008, unito=[f"gamba_{k + 1}"])
    if storta >= 0: difetto(f"gamba_{storta + 1}", "gamba piegata di lato da un urto", R.dati["segni"]["gamba_storta"]["motivo"])
    if R.scelta("cerchio_rinforzo"):
        zr = 0.16
        rs = [float(np.interp(-zr, -P[:, 2], np.hypot(P[:, 0], P[:, 1]))) for P in curve[:max(1, n)] if True]
        rm = float(np.median(rs)) + 0.004 + 0.004
        ferro("rinforzo", anello_toro(rm, 0.0045, (0, 0, zr), "z", 140, 8), 0.0009, unito=[f"gamba_{k + 1}" for k in range(n) if k != storta] or ["gamba_1"])
        M["rinforzo"] = True
    H_TOT = Ht; R_ING = Rv + 0.06
    SUP = letto_di_fuoco(zb + sp, lambda r: float(zf(r)) + sp, zb + Hv * 0.62, 0.035, ["vasca"])
    prese_vasca(Rv, zb + Hv, "ferro")
    M.update({"diametro": round(D, 3), "alto": round(Ht, 3), "gambe": n})

def prese_vasca(Rr, zr, mat):
    """Due anelli pendenti da due staffe sull'orlo (ferro e bronzo), o un manico lungo ribattuto."""
    if PRESE == "due_anelli":
        for s in (-1, 1):
            x = s * (Rr + 0.004); zs = zr - 0.006
            P = liscia([[x - s * 0.016, -0.012, zs], [x + s * 0.012, -0.01, zs], [x + s * 0.014, 0.0, zs], [x + s * 0.012, 0.01, zs], [x - s * 0.016, 0.012, zs]], 0.002)
            metallo(f"staffa_{'sx' if s > 0 else 'dx'}", tubo(P, 0.0032, 8), 0.0008, unito=["vasca"])
            R0 = 0.032; ang = math.radians(25) * s          # l'anello pende, la pancia della vasca lo spinge un poco in fuori
            t = np.linspace(0, 2 * math.pi, 49); P = np.c_[R0 * np.sin(t), np.zeros_like(t), R0 * np.cos(t) - R0]   # cima in (0,0,0)
            Rm = np.array([[math.cos(ang), 0, math.sin(ang)], [0, 1, 0], [-math.sin(ang), 0, math.cos(ang)]])
            P = P @ Rm.T + np.array([x + s * 0.011, 0.0, zs - 0.001])
            metallo(f"anello_{'sx' if s > 0 else 'dx'}", tubo(P, 0.0042, 8, chiudi=False), 0.0009, unito=[f"staffa_{'sx' if s > 0 else 'dx'}"])
    elif PRESE == "manico_lungo":
        L = 0.38; P = liscia([[ORLO_R - 0.03, 0, zr + 0.002], [ORLO_R + 0.02, 0, zr + 0.004], [ORLO_R + L * 0.5, 0, zr + 0.03], [ORLO_R + L, 0, zr + 0.05], [ORLO_R + L + 0.03, 0, zr + 0.075], [ORLO_R + L + 0.015, 0, zr + 0.095]], 0.004)
        metallo("manico", piatto(P, 0.022, 0.007, su=(0, 1, 0)), 0.0011, unito=["vasca", "orlo"] if TIPO == "braciere_di_ferro_su_piedi" else ["vasca"])
        difetto("manico", "manico lungo ribattuto sull'orlo, ricurvo in punta per appenderlo", "prese «manico lungo»: si sposta il braciere caldo senza toccarlo")

def tipo_terracotta():
    """Vasca di terracotta a pareti spesse con l'orlo ingrossato, su piede a tronco di cono o su tre-quattro piedini,
    due prese a orecchia; annerita dal fuoco dentro e sull'orlo."""
    global H_TOT, R_ING, ORLO_Z, ORLO_R, SUP
    D = min(R.misura("diametro_vasca"), 0.6); Rv = D / 2; Hv = Rv * RR.uniform(0.5, 0.7); sp = R.misura("parete_terracotta")
    Ht = max(min(R.misura("alto_braciere"), 0.45), Hv + 0.06)
    zb = Ht - Hv; rf = Rv * 0.55
    curva = [(zb, 0.0), (zb, rf * 0.5), (zb, rf * 0.97), (zb + 0.008, rf * 1.02), (zb + Hv * 0.5, Rv * 0.88), (zb + Hv * 0.88, Rv * 0.98), (zb + Hv, Rv)]
    prof = profilo_fitto(curva, 36)
    gs = np.random.default_rng(SEME_P + 9)
    sbec = []
    if SBEC:
        for k in range(int(gs.integers(1, 4))): a = gs.uniform(0, 6.28); sbec.append((a, gs.uniform(0.02, 0.045) * SBEC))
        difetto("vasca", f"{len(sbec)} sbeccature sull'orlo", R.dati["segni"]["sbeccature"]["motivo"])
    acr = gs.uniform(0, 6.28) if CREPA else None
    def _loc(P, N):
        P = P + N * (0.0012 * rumore(P, 10, 3, 831))[:, None]                   # tornio a mano: pareti appena ondulate
        a = np.arctan2(P[:, 1], P[:, 0])
        for a0, w in sbec:                                                        # scheggia a conchiglia sull'orlo
            d = np.abs(((a - a0 + math.pi) % (2 * math.pi)) - math.pi) * Rv
            m = np.clip(1 - (d / w) ** 2, 0, 1) * smooth(zb + Hv - w * 0.7, zb + Hv, P[:, 2])
            P[:, 2] -= m * w * 0.45
        return P
    def _tt(P, N, c):
        c = tinta_terracotta(P, N, c); a = np.arctan2(P[:, 1], P[:, 0]); r = np.hypot(P[:, 0], P[:, 1])
        c = mescola(c, smooth(zb + Hv * 0.95, zb + Hv * 0.35, P[:, 2]) * smooth(0.0, 0.5, -N[:, 0] * P[:, 0] - N[:, 1] * P[:, 1]), TIN["fuliggine"], 0.75)
        c = mescola(c, smooth(zb + Hv - 0.03, zb + Hv, P[:, 2]) * smooth(0.4, 0.8, rumore(P, 12, 3, 833)), TIN["fuliggine"], 0.5)
        for a0, w in sbec:
            d = np.abs(((a - a0 + math.pi) % (2 * math.pi)) - math.pi) * Rv
            c = mescola(c, np.clip(1 - (d / w) ** 2, 0, 1) * smooth(zb + Hv - w * 0.6, zb + Hv - w * 0.3, P[:, 2]), TIN["impasto_chiaro"], 0.85)
        if acr is not None:                                                         # la crepa: filo scuro che scende dall'orlo e si perde
            d = np.abs(((a - acr + math.pi) % (2 * math.pi)) - math.pi) * Rv + 0.004 * rumore(P, 30, 2, 835)
            c = mescola(c, smooth(0.0016, 0.0004, d) * smooth(zb + Hv * 0.25, zb + Hv * 0.5, P[:, 2]), TIN["interno_buio"], 1.0)
        return c
    vasca("vasca", prof, sp, 96, TER["base"], "oggetto", _tt, locale=_loc)
    pezzo("orlo", anello_toro(Rv + sp * 0.2, sp * 0.75, (0, 0, zb + Hv), "z", 120, 10), 0.0015, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TER["base"], extra=_tt, posa=mondo, locale=_loc)
    unisci("orlo", "vasca")
    if acr is not None:
        for j, zz in enumerate((zb + Hv * 0.78, zb + Hv * 0.55)):
            # grappa di ferro: due fori ai lati della crepa, la grappa li cavalca sull'esterno
            a1, a2 = acr - 0.022 / Rv * 1.6, acr + 0.022 / Rv * 1.6
            rr = float(np.interp(zz, [p[0] for p in prof], [p[1] for p in prof])) + 0.0045
            P = np.array([[ (rr - 0.008) * math.cos(a1), (rr - 0.008) * math.sin(a1), zz], [rr * math.cos(a1), rr * math.sin(a1), zz],
                           [(rr + 0.003) * math.cos(acr), (rr + 0.003) * math.sin(acr), zz], [rr * math.cos(a2), rr * math.sin(a2), zz],
                           [(rr - 0.008) * math.cos(a2), (rr - 0.008) * math.sin(a2), zz]])
            ferro(f"grappa_{j + 1}", tubo(liscia(P, 0.002), 0.0022, 8), 0.0007, unito=["vasca"])
        difetto("vasca", "crepa da calore riparata con due grappe di ferro", R.dati["segni"]["crepa_graffata"]["motivo"])
    # piede
    if PIEDI == "nessuno":
        pz = [(0.0, rf * 1.08), (0.006, rf * 1.1), (zb * 0.3, rf * 0.92), (zb * 0.75, rf * 0.8), (zb + 0.004, rf * 0.86)]
        pezzo("piede", girato(profilo_fitto(pz, 14) + [(zb + 0.004, 1e-6)], 72), 0.002, 2, smusso=0.0, spigoli=0.0015, materia="oggetto", colore=TER["base"], extra=_tt, posa=mondo, locale=_loc)
        pz_ = None; unisci("piede", "vasca"); APPOGGIO.append("piede")
    else:
        n = 3 if PIEDI == "tre" else 4
        for k in range(n):
            a = k * 2 * math.pi / n + 0.4; c = np.array([rf * 0.85 * math.cos(a), rf * 0.85 * math.sin(a)])
            pr = [(0.0, 0.022), (0.004, 0.024), (zb * 0.6, 0.019), (zb + 0.006, 0.024), (zb + 0.006, 1e-6)]
            bm = girato(profilo_fitto(pr[:-1], 10) + [pr[-1]], 18)
            for v in bm.verts: v.co.x += c[0]; v.co.y += c[1]
            pezzo(f"piedino_{k + 1}", bm, 0.0015, 2, smusso=0.0, spigoli=0.001, materia="oggetto", colore=TER["base"], extra=_tt, posa=mondo)
            unisci(f"piedino_{k + 1}", "vasca"); APPOGGIO.append(f"piedino_{k + 1}")
    if PRESE != "nessuna":
        for s in (-1, 1):
            zz = zb + Hv * 0.72; rr = float(np.interp(zz, [p[0] for p in prof], [p[1] for p in prof])) + sp * 0.5
            P = liscia([[s * (rr - 0.004), -0.035, zz], [s * (rr + 0.025), -0.03, zz + 0.004], [s * (rr + 0.034), 0.0, zz + 0.006], [s * (rr + 0.025), 0.03, zz + 0.004], [s * (rr - 0.004), 0.035, zz]], 0.003)
            pezzo(f"presa_{'sx' if s > 0 else 'dx'}", tubo(P, 0.009, 12), 0.0015, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TER["base"], extra=_tt, posa=mondo)
            unisci(f"presa_{'sx' if s > 0 else 'dx'}", "vasca")
        nota("prese", "due prese a orecchia modellate nell'impasto")
    ORLO_Z = zb + Hv + sp * 0.75; ORLO_R = Rv; H_TOT = Ht; R_ING = Rv + 0.07
    zi = lambda r: float(np.interp(r, [p[1] for p in prof], [p[0] for p in prof])) + sp
    SUP = letto_di_fuoco(zb + sp, zi, zb + Hv * 0.6, 0.03, ["vasca"])
    M.update({"diametro": round(D, 3), "alto": round(Ht, 3)})

def tipo_scaldino():
    """Scaldino: vaso basso e panciuto con il manico ad arco sopra la bocca (terracotta) o secchiello d'ottone col
    manico a staffa; dentro braci coperte di cenere."""
    global H_TOT, R_ING, ORLO_Z, ORLO_R, SUP
    D = R.misura("diametro_scaldino"); Rv = D / 2; Hv = Rv * RR.uniform(0.9, 1.15); terr = MATE == "terracotta"
    sp = 0.007 if terr else 0.0018; zb = 0.012 if PIEDI == "nessuno" else 0.024
    curva = [(zb, 0.0), (zb, Rv * 0.4), (zb, Rv * 0.6), (zb + Hv * 0.1, Rv * 0.82), (zb + Hv * 0.45, Rv), (zb + Hv * 0.8, Rv * 0.9), (zb + Hv, Rv * 0.86)]
    prof = profilo_fitto(curva, 34)
    col = TER["base"] if terr else BRONZO["base"]; mat = "oggetto" if terr else "metallo"
    def _ts(P, N, c):
        c = tinta_terracotta(P, N, c) if terr else tinta_bronzo(P, N, c)
        if not terr: return mescola(c, smooth(zb + Hv - 0.025, zb + Hv, P[:, 2]), TIN["fuliggine"], 0.35)     # il fumo vela l'orlo d'ottone, uniforme
        return mescola(c, smooth(zb + Hv - 0.02, zb + Hv, P[:, 2]) * smooth(0.3, 0.8, rumore(P, 15, 3, 841)), TIN["fuliggine"], 0.55)
    tog = fori_traforo(zb + Hv * 0.82, Hv * 0.12, int(Rv * 2 * math.pi / 0.03), 0.004) if DEC == "traforo" else None
    if tog is not None:
        prof = profilo_fitto(curva, 70); difetto("scaldino", "fori traforati sotto la bocca per far respirare le braci", "decoro «traforo»")
    vasca("vasca", prof, sp, 120 if tog is not None else 72, col, mat, _ts, togli=tog)
    rb = Rv * 0.86
    pezzo("orlo", anello_toro(rb + sp * 0.3, max(sp * 0.7, 0.0028), (0, 0, zb + Hv), "z", 96, 8), 0.001, 2, smusso=0.0, spigoli=0.0, materia=mat, colore=col, extra=_ts, posa=mondo)
    unisci("orlo", "vasca")
    if PIEDI != "nessuno":
        n = 3 if PIEDI == "tre" else 4
        for k in range(n):
            a = k * 2 * math.pi / n + 0.3; c = (Rv * 0.45 * math.cos(a), Rv * 0.45 * math.sin(a))
            pezzo(f"piedino_{k + 1}", cumulo(c[0], c[1], 0.0, 0.026, 0.026, zb + 0.004, esp=2.0), 0.0012, 2, smusso=0.0, spigoli=0.0, materia=mat, colore=col, extra=_ts, posa=mondo)
            unisci(f"piedino_{k + 1}", "vasca"); APPOGGIO.append(f"piedino_{k + 1}")
    else:
        pezzo("piede", girato([(0.0, Rv * 0.52), (zb + 0.003, Rv * 0.55), (zb + 0.003, 1e-6)], 48), 0.0015, 2, smusso=0.0, spigoli=0.001, materia=mat, colore=col, extra=_ts, posa=mondo)
        unisci("piede", "vasca"); APPOGGIO.append("piede")
    # manico ad arco da un lato all'altro della bocca
    ha = Hv * 0.75; t = np.linspace(0, math.pi, 30)
    P = np.c_[-(rb - 0.004) * np.cos(t), np.zeros_like(t), zb + Hv - 0.004 + ha * np.sin(t) ** 0.85]
    if terr:
        pezzo("manico", tubo(P, 0.008, 12), 0.0015, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=col, extra=_ts, posa=mondo); unisci("manico", "vasca", "orlo")
    else:
        metallo("manico", piatto(P, 0.012, 0.0028, su=(0, 1, 0)), 0.0009, unito=["orlo"])
    ORLO_Z = zb + Hv; ORLO_R = rb; H_TOT = zb + Hv + ha; R_ING = Rv + 0.05
    zi = lambda r: float(np.interp(r, [p[1] for p in prof][:20], [p[0] for p in prof][:20])) + sp
    SUP = letto_di_fuoco(zb + sp, zi, zb + Hv * 0.55, 0.02, ["vasca"], rmax=Rv * 0.92)
    M.update({"diametro": round(D, 3), "materia": MATE})

def tipo_bronzo():
    """Vasca di bronzo fusa: profilo modanato (fondo, pancia, cordone, tesa piatta), tre-quattro gambe a zampa di
    leone fuse a parte e imperniate, anelli pendenti da borchie; patina verde nei cavi, lucido dove si tocca."""
    global H_TOT, R_ING, ORLO_Z, ORLO_R, SUP
    D = max(R.misura("diametro_vasca"), 0.4); Rv = D / 2; Hv = Rv * RR.uniform(0.38, 0.5); sp = 0.005
    n = {"tre": 3, "quattro": 4}.get(PIEDI, 3)
    if PIEDI == "nessuno": nota("piedi", "il bronzo fuso posa su un piede ad anello basso")
    Ht = max(R.misura("alto_braciere"), Hv + (0.14 if PIEDI != "nessuno" else 0.02)); zb = Ht - Hv
    curva = [(zb, 0.0), (zb, Rv * 0.4), (zb + 0.004, Rv * 0.5), (zb + Hv * 0.25, Rv * 0.78), (zb + Hv * 0.6, Rv * 0.93), (zb + Hv * 0.8, Rv * 0.96),
             (zb + Hv * 0.86, Rv * 0.99), (zb + Hv * 0.92, Rv * 0.97), (zb + Hv, Rv * 1.02), (zb + Hv + 0.002, Rv * 1.12)]
    prof = profilo_fitto(curva, 44)
    tog = fori_traforo(zb + Hv * 0.55, Hv * 0.16, int(Rv * 2 * math.pi / 0.06), 0.009) if DEC == "traforo" else None
    if tog is not None:
        prof = profilo_fitto(curva, 90); difetto("vasca", "fascia traforata nella pancia", "decoro «traforo» (bracieri di bronzo traforati del V&A)")
    def _tb(P, N, c):
        c = tinta_bronzo(P, N, c)
        return mescola(c, smooth(zb + Hv * 0.95, zb + Hv * 0.4, P[:, 2]) * (np.hypot(P[:, 0], P[:, 1]) < Rv * 0.95), TIN["fuliggine"], 0.55)
    vasca("vasca", prof, sp, 144 if tog is not None else 96, BRONZO["base"], "metallo", _tb, togli=tog)
    metallo("cordone", anello_toro(Rv * 0.99 + sp * 0.5, 0.006, (0, 0, zb + Hv * 0.86), "z", 140, 10), 0.001, unito=["vasca"])
    metallo("tesa", anello_toro(Rv * 1.12, 0.0045, (0, 0, zb + Hv + 0.002), "z", 140, 8), 0.001, unito=["vasca"])
    if PIEDI == "nessuno":
        metallo("piede", girato([(0.0, Rv * 0.5), (0.012, Rv * 0.52), (zb + 0.003, Rv * 0.44), (zb + 0.003, 1e-6)], 72), 0.0015, unito=["vasca"]); APPOGGIO.append("piede")
    else:
        for k in range(n):
            a = k * 2 * math.pi / n + math.pi / 2; u = np.array([math.cos(a), math.sin(a), 0])
            r0 = Rv * 0.6; z0 = float(np.interp(r0, [p[1] for p in prof][:30], [p[0] for p in prof][:30])) - 0.002
            # gamba fusa: attacco a voluta sotto la vasca, fusto che scende in curva, zampa a terra
            pts = [u * r0 + [0, 0, z0 + 0.004], u * (r0 + 0.05) + [0, 0, z0 - 0.01], u * (Rv * 0.92) + [0, 0, z0 * 0.55], u * (Rv * 0.98) + [0, 0, 0.06], u * (Rv * 0.96) + [0, 0, 0.03]]
            P = liscia(pts, 0.004); rr = np.interp(np.linspace(0, 1, len(P)), [0, 0.3, 0.8, 1], [0.017, 0.012, 0.011, 0.016])
            metallo(f"gamba_{k + 1}", tubo(P, rr, 12), 0.0012, unito=["vasca"])
            cz = P[-1]; zampa = []
            zampa.append(cumulo(cz[0], cz[1], 0.0, 0.05, 0.045, 0.036, esp=2.2))
            for j in range(4):                       # quattro dita con l'unghia, a ventaglio verso fuori
                b = a + (j - 1.5) * 0.32; v = np.array([math.cos(b), math.sin(b), 0])
                q = cz + v * 0.024
                zampa.append(cumulo(q[0], q[1], 0.0, 0.022, 0.018, 0.02, esp=2.0))
            metallo(f"zampa_{k + 1}", unisci_bm(zampa), 0.0012, unito=[f"gamba_{k + 1}"]); APPOGGIO.append(f"zampa_{k + 1}")
        difetto("gambe", f"{n} gambe fuse a zampa di leone", "canonico: bracieri e calderoni di bronzo su zampe ferine")
    # borchie (dischi a rosetta) con gli anelli
    if PRESE == "due_anelli":
        for s in (-1, 1):
            zz = zb + Hv * 0.68; rr = float(np.interp(zz, [p[0] for p in prof], [p[1] for p in prof])) + sp
            prb = [(0.0, 0.03), (0.004, 0.028), (0.008, 0.018), (0.013, 0.008), (0.015, 1e-6)]
            bm = girato(prb, 32); Rm = ruota_su([s, 0, 0])
            for v in bm.verts: v.co = tuple(Rm @ np.array(v.co) + [s * (rr - 0.002), 0, zz])
            metallo(f"borchia_{'sx' if s > 0 else 'dx'}", bm, 0.0009, unito=["vasca"])
            R0 = 0.036; t = np.linspace(0, 2 * math.pi, 49)
            P = np.c_[s * (rr + 0.016) + 0.0 * t, R0 * np.cos(t) * 0.0 + R0 * np.sin(t) * 0.0 + 0.0 * t, 0.0 * t]
            P = np.c_[np.full_like(t, s * (rr + 0.017)), R0 * np.sin(t), zz - R0 + R0 * np.cos(t) + 0.004]
            metallo(f"anello_{'sx' if s > 0 else 'dx'}", tubo(P, 0.0048, 8, chiudi=False), 0.0009, unito=[f"borchia_{'sx' if s > 0 else 'dx'}"])
    elif PRESE == "manico_lungo":
        prese_vasca(Rv * 1.1, zb + Hv, "bronzo")
    ORLO_Z = zb + Hv + 0.006; ORLO_R = Rv; H_TOT = Ht; R_ING = Rv * 1.15 + 0.04
    zi = lambda r: float(np.interp(r, [p[1] for p in prof][:36], [p[0] for p in prof][:36])) + sp
    SUP = letto_di_fuoco(zb + sp, zi, zb + Hv * 0.6, 0.035, ["vasca"])
    M.update({"diametro": round(D, 3), "alto": round(Ht, 3), "gambe": n if PIEDI != "nessuno" else 0})

def tipo_focolare():
    """Focolare aperto al centro della casa: cerchio di pietre di campo affondate nel battuto, letto di cenere,
    ceppi spaccati disposti a stella con le teste che bruciano al centro."""
    global H_TOT, R_ING, ORLO_Z, ORLO_R, SUP, LETTO
    Df = R.misura("diametro_focolare"); Rf = Df / 2; n = R.scelta("pietre_cerchio"); g = np.random.default_rng(SEME_P + 11)
    for k in range(n):
        a = k * 2 * math.pi / n + g.normal(0, 0.08); s = R.misura("pietra_focolare") * g.uniform(0.8, 1.2)
        c = np.array([Rf * math.cos(a), Rf * math.sin(a)]) * g.uniform(0.97, 1.04)
        lx, ly, h = s * g.uniform(1.0, 1.4), s * g.uniform(0.75, 1.0), s * g.uniform(0.45, 0.7)
        bm = cumulo(0.0, 0.0, -0.03, lx, ly, h + 0.03, esp=2.6, gonfio=0.15)
        Rz = np.array([[math.cos(a + 1.57), -math.sin(a + 1.57), 0], [math.sin(a + 1.57), math.cos(a + 1.57), 0], [0, 0, 1]])
        for v in bm.verts: v.co = tuple(Rz @ np.array(v.co) + [c[0], c[1], 0])
        pt = ARE[int(g.integers(0, len(ARE)))] if g.random() < 0.5 else PIE[int(g.integers(0, len(PIE)))]
        def _tp(P, N, c_, cc=c, pt=pt):
            dentro = smooth(0.0, 0.8, -(N[:, 0] * cc[0] + N[:, 1] * cc[1]) / (np.linalg.norm(cc) + 1e-9)) * smooth(0.0, 0.08, P[:, 2])
            c_ = mescola(c_, smooth(0.35, 0.9, rumore(P, 22, 3, 851)), pt * 0.7, 0.4)
            c_ = mescola(c_, np.clip(dentro + 0.4 * smooth(0.6, 0.95, N[:, 2]), 0, 1), TIN["pietra_annerita"], 0.8)
            return mescola(c_, smooth(0.01, -0.01, P[:, 2]), TIN["fango"], 0.4)
        pezzo(f"pietra_{k + 1}", bm, 0.004, 2, smusso=0.0, spigoli=0.004, materia="oggetto", colore=pt, extra=_tp, posa=mondo,
              locale=lambda P, N, k=k: P + N * (0.006 * rumore(P, 9, 3, 853 + k) + 0.0015 * rumore(P, 40, 2, 857))[:, None])
        APPOGGIO.append(f"pietra_{k + 1}")
    # letto di cenere (largo quanto il cerchio, basso, con il carbone nel mezzo)
    def _tc(P, N, c):
        r = np.hypot(P[:, 0], P[:, 1])
        c = mescola(c, smooth(Rf * 0.5, Rf * 0.1, r), TIN["forgia_carbone"], 0.75)
        if ACCESO: c = mescola(c, smooth(Rf * 0.3, 0.0, r) * smooth(0.55, 0.85, rumore(P, 25, 2, 861)), TIN["forgia_brace_rossa"] * 0.6, 0.7)
        return mescola(c, smooth(0.3, 0.8, rumore(P, 30, 3, 863)), TIN["cenere_chiara"], 0.35)
    hc = 0.035
    pezzo("letto", cumulo(0.0, 0.0, -0.004, Df * 0.98, Df * 0.98, hc, esp=3.0), 0.004, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["forgia_cenere"], extra=_tc, posa=mondo,
          locale=lambda P, N: P + N * (0.004 * rumore(P, 10, 3, 865))[:, None])
    unisci("letto", "pietra_*"); APPOGGIO.append("letto"); LETTO = "letto"
    sup = lambda r: -0.004 + hc * math.sqrt(max(0.0, 1 - (r / (Df * 0.49)) ** 2))
    # ceppi a stella
    nc = int(g.integers(3, 6)); Lc = R.misura("ceppo_lungo"); dc = R.misura("ceppo_diametro")
    for k in range(nc):
        a = k * 2 * math.pi / nc + g.normal(0, 0.2); u = np.array([math.cos(a), math.sin(a), 0])
        r_out = min(Rf * 0.82, Lc * 0.9); z_out = sup(r_out) + dc * 0.36; z_in = 0.035 + dc * (0.5 + 0.4 * (k % 2))
        p_out = u * r_out + [0, 0, z_out]; p_in = u * 0.03 + [0, 0, z_in]
        dirv = p_in - p_out; L = np.linalg.norm(dirv)
        lati = 7; ang = np.linspace(0, 2 * math.pi, lati, endpoint=False) + g.uniform(0, 1)
        rad = dc / 2 * (0.85 + 0.15 * g.random(lati)); rad[0] *= 0.6                  # una faccia di spacco piatta
        pts = [(rad[i] * math.cos(ang[i]), rad[i] * math.sin(ang[i])) for i in range(lati)]
        bm = prisma(pts, 0.0, L); Rm = ruota_su(dirv)
        def _pos(P, Rm=Rm, p0=p_out): return mondo(P @ Rm.T + p0)
        def _tl(P, N, c, L=L):
            c = mescola(c, smooth(0.6, 0.95, np.hypot(P[:, 0], P[:, 1]) / (dc / 2)) * smooth(0.0, 0.02, P[:, 2]) * smooth(L, L - 0.01, P[:, 2]), TIN["corteccia"], 0.85)
            c = mescola(c, smooth(L * 0.45, L * 0.85, P[:, 2]), TIN["forgia_legno_carbonizzato"], 1.0)
            if ACCESO: c = mescola(c, smooth(L * 0.85, L, P[:, 2]) * smooth(0.5, 0.8, rumore(P, 40, 2, 871)), TIN["forgia_brace_rossa"], 0.85)
            return c
        pezzo(f"ceppo_{k + 1}", bm, 0.003, 2, smusso=0.003, spigoli=0.003, extra=_tl, posa=_pos,
              locale=lambda P, N, L=L: P + N * (0.002 * rumore(P, 20, 3, 873) * smooth(L * 0.6, L, P[:, 2]))[:, None] - N * (0.004 * smooth(L * 0.8, L, P[:, 2]))[:, None])
        unisci(f"ceppo_{k + 1}", "letto") if k == 0 else unisci(f"ceppo_{k + 1}", "letto", "ceppo_*")
    difetto("ceppi", f"{nc} ceppi spaccati a stella, le teste bruciate al centro", "canonico: il fuoco si alimenta spingendo i ceppi verso il centro")
    if ACCESO:
        FIAMME.append((np.array([0, 0, 0.12]), 0.3 if not FIAMMA else 0.9))
        for j in range(int(g.integers(4, 7)) if FIAMMA else 0):
            a = g.uniform(0, 6.28); r = g.uniform(0, 0.06)
            fiamma(f"fiamma_{j + 1}", np.array([r * math.cos(a), r * math.sin(a), 0.05]), g.uniform(0.15, 0.32), g.uniform(0.06, 0.1), mondo,
                   piega=(g.normal(0, 0.03), g.normal(0, 0.03)), lingue=3, seme=SEME_P + 95 + j, unito=["ceppo_*"])
    ORLO_Z = 0.06; ORLO_R = Rf; H_TOT = 0.12; R_ING = Rf + 0.15
    SUP = sup
    M.update({"diametro": round(Df, 3), "pietre": n, "ceppi": nc})

{"braciere_di_ferro_su_piedi": tipo_ferro, "braciere_di_terracotta": tipo_terracotta, "scaldino_portatile": tipo_scaldino,
 "braciere_di_bronzo": tipo_bronzo, "focolare_a_terra": tipo_focolare}[TIPO]()

# ================================================================ sopra: pentola, spiedo, grata
BORDO = "tesa" if TIPO == "braciere_di_bronzo" else "orlo"
def pentola(nome, cx, cy, z0, Rp, unito):
    """Olla o paiolo: corpo panciuto girato con orlo, manico a staffa di ferro."""
    rame = LUS >= 0.3
    prof = profilo_fitto([(z0, 0.0), (z0, Rp * 0.55), (z0 + Rp * 0.15, Rp * 0.85), (z0 + Rp * 0.6, Rp), (z0 + Rp * 1.05, Rp * 0.9), (z0 + Rp * 1.2, Rp * 0.82), (z0 + Rp * 1.26, Rp * 0.9)], 26)
    A = np.linspace(0, 2 * math.pi, 64, endpoint=False); Pg = np.zeros((len(prof), 64, 3))
    for i, (z, r) in enumerate(prof): Pg[i, :, 0] = cx + r * np.cos(A); Pg[i, :, 1] = cy + r * np.sin(A); Pg[i, :, 2] = z
    bm = griglia(Pg, chiudi_u=True); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    col = lin([0.62, 0.32, 0.18]) if rame else TER["base"]
    def _tp(P, N, c):
        c = mescola(c, smooth(z0 + Rp * 0.8, z0, P[:, 2]), TIN["fuliggine"], 0.95)      # il fondo nero di fumo
        return mescola(c, smooth(0.5, 0.9, rumore(P, 20, 3, 881)), col * 0.7, 0.3)
    pezzo(nome, bm, 0.0012, 2, smusso=0.0, spigoli=0.0, materia="metallo" if rame else "oggetto", colore=col, extra=_tp, foglio=0.003 if rame else 0.006, posa=mondo)
    unisci(nome, *unito)
    zt = z0 + Rp * 1.2; t = np.linspace(0, math.pi, 26)
    P = np.c_[cx - (Rp * 0.9 + 0.004) * np.cos(t), np.full_like(t, cy), zt + Rp * 0.9 * np.sin(t) ** 0.9]
    ferro(f"{nome}_staffa", tubo(P, 0.003, 8), 0.0008, unito=[nome])
    # dentro: la zuppa, con la schiuma all'orlo
    zz = z0 + Rp * 1.0
    pezzo(f"{nome}_zuppa", girato([(zz - 0.01, Rp * 0.86), (zz, Rp * 0.9), (zz + 0.002, Rp * 0.6), (zz + 0.002, 1e-6)], 48), 0.0015, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["zuppa"],
          extra=lambda P, N, c: mescola(c, smooth(Rp * 0.7, Rp * 0.88, np.hypot(P[:, 0] - cx, P[:, 1] - cy)), TIN["schiuma"], 0.6), posa=lambda P: mondo(P + [cx, cy, 0]))
    unisci(f"{nome}_zuppa", nome)
    return zt + Rp * 0.9

if SOPRA == "treppiede_con_pentola":
    if TIPO == "focolare_a_terra":
        # treppiede alto da focolare: tre pertiche di ferro unite in cima, catena col paiolo appeso sopra i ceppi
        ht = 1.15; ap = np.array([0, 0, ht]); g = np.random.default_rng(SEME_P + 17)
        for k in range(3):
            a = k * 2 * math.pi / 3 + 0.5; base = np.array([(ORLO_R + 0.22) * math.cos(a), (ORLO_R + 0.22) * math.sin(a), 0.0])
            P = fitto(np.array([base + [0, 0, -0.005], ap + (ap - base) * 0.07]), 0.01)          # le pertiche si incrociano in cima
            ferro(f"pertica_{k + 1}", tubo(P, 0.009, 8), 0.0012); APPOGGIO.append(f"pertica_{k + 1}")
        unisci("pertica_2", "pertica_1"); unisci("pertica_3", "pertica_1")
        zl = ht - 0.05; rl_ = (ht - zl) / ht * (ORLO_R + 0.22) + 0.009 + 0.002
        ferro("legatura", anello_toro(rl_, 0.006, (0, 0, zl), "z", 32, 8), 0.0009, unito=["pertica_1"])        # corda di ferro attorno alle tre pertiche
        Rp = 0.13; zp = 0.3
        catena_maglie(np.array([0, 0, ht - 0.004]), np.array([0, 0, zp + Rp * 1.2 + Rp * 0.9 + 0.004]), 0.012, 0.003, "catena", mondo, FERRO["base"], extra=tinta_ferro, unito=["pertica_1"])
        pentola("pentola", 0.0, 0.0, zp, Rp, [])
        unisci("pentola_staffa", "catena")
        difetto("sopra", "paiolo appeso alla catena del treppiede, il fondo nero di fumo", "sopra «treppiede con pentola»")
    else:
        # crocera: anello che posa sull'orlo con tre bracci verso il centro; la pentola posa sui bracci
        Rt = ORLO_R * (1.11 if TIPO == "braciere_di_bronzo" else 0.97); zt = ORLO_Z + 0.004
        ferro("treppiede", anello_toro(Rt, 0.006, (0, 0, zt - 0.0015), "z", 160, 8), 0.001, unito=[BORDO])
        Rp = min(0.16, ORLO_R * 0.6)
        for k in range(3):
            a = k * 2 * math.pi / 3 + 0.3; u = np.array([math.cos(a), math.sin(a), 0])
            P = fitto(np.array([u * Rt + [0, 0, zt], u * (Rp * 0.3) + [0, 0, zt + 0.01]]), 0.004)
            ferro(f"braccio_{k + 1}", piatto(P, 0.016, 0.007, su=(0, 0, 1)), 0.001, unito=["treppiede"])
        pentola("pentola", 0.0, 0.0, zt + 0.0135, Rp, ["braccio_*"])
        difetto("sopra", "pentola sulla crocera di ferro posata sull'orlo", "sopra «treppiede con pentola»")
elif SOPRA == "spiedo":
    g = np.random.default_rng(SEME_P + 19); zs = ORLO_Z + (0.16 if TIPO != "focolare_a_terra" else 0.32)
    xs = ORLO_R + (0.02 if TIPO != "focolare_a_terra" else 0.2)
    for s in (-1, 1):
        if TIPO == "focolare_a_terra":
            P = fitto(np.array([[s * xs, 0, -0.08], [s * xs, 0, zs - 0.02]]), 0.01)
            ferro(f"forcella_{'sx' if s > 0 else 'dx'}", piatto(P, 0.022, 0.008, su=(0, 1, 0)), 0.0012); APPOGGIO.append(f"forcella_{'sx' if s > 0 else 'dx'}")
        else:
            P = liscia([[s * (ORLO_R - 0.01), 0, ORLO_Z - 0.02], [s * (ORLO_R + 0.012), 0, ORLO_Z + 0.004], [s * (ORLO_R + 0.02), 0, ORLO_Z + 0.03], [s * xs, 0, zs - 0.02]], 0.004)
            ferro(f"forcella_{'sx' if s > 0 else 'dx'}", piatto(P, 0.02, 0.007, su=(0, 1, 0)), 0.0011, unito=["vasca", "orlo"] if TIPO == "braciere_di_ferro_su_piedi" else ["vasca"])
        for d in (-1, 1):                     # i due rebbi della forcella
            Q = liscia([[s * xs, 0, zs - 0.024], [s * xs, d * 0.012, zs - 0.012], [s * xs, d * 0.02, zs + 0.012]], 0.003)
            ferro(f"rebbio_{'sx' if s > 0 else 'dx'}_{d + 1}", tubo(Q, 0.004, 8), 0.0008, unito=[f"forcella_{'sx' if s > 0 else 'dx'}"])
    L = 2 * xs + 0.16; zs -= 0.013; P = np.array([[-L / 2 + 0.06, 0, zs - 0.004], [L / 2 - 0.04, 0, zs - 0.004]])
    Pm = np.r_[fitto(P, 0.006), liscia([[L / 2 - 0.04, 0, zs - 0.004], [L / 2, 0, zs - 0.004], [L / 2 + 0.01, 0, zs - 0.06], [L / 2 + 0.06, 0, zs - 0.065]], 0.004)]
    ferro("spiedo", tubo(Pm, 0.0045, 8), 0.0009, unito=["rebbio_*"])
    carne = []
    for k in range(int(g.integers(3, 6))):
        x = (k - 2) * 0.055 + g.normal(0, 0.008); w = g.uniform(0.04, 0.06)
        carne.append(cumulo(x, 0.0, zs - 0.004 - w * 0.45, w, w * 0.8, w * 0.9, esp=2.2, gonfio=0.2))
    def _tm(P, N, c): return mescola(mescola(c, smooth(0.4, 0.85, rumore(P, 30, 3, 891)), TIN["carne_scura"], 0.6), smooth(0.0, -0.6, N[:, 2]), TIN["carbonizzato"], 0.5)
    pezzo("carne", unisci_bm(carne), 0.0018, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["carne_arrosto"], extra=_tm, posa=mondo,
          locale=lambda P, N: P + N * (0.003 * rumore(P, 25, 3, 893))[:, None])
    unisci("carne", "spiedo")
    difetto("sopra", "spiedo con pezzi di carne sulle forcelle, la manovella da un lato", "sopra «spiedo»")
elif SOPRA == "grata":
    W = (ORLO_R * 1.41 if TIPO != "braciere_di_bronzo" else ORLO_R * 1.56) if TIPO != "focolare_a_terra" else 0.42; zg = ORLO_Z + 0.0015 if TIPO != "focolare_a_terra" else 0.13
    fr = np.array([[-W / 2, -W / 2], [W / 2, -W / 2], [W / 2, W / 2], [-W / 2, W / 2], [-W / 2, -W / 2]])
    P = fitto(np.c_[fr, np.full(5, zg)], 0.004)
    ferro("grata", piatto(P, 0.014, 0.006, su=(0, 0, 1)), 0.0011, unito=([BORDO] if TIPO != "focolare_a_terra" else []))
    for k in range(7):
        y = -W / 2 + (k + 1) * W / 8
        ferro(f"sbarra_{k + 1}", tubo(fitto(np.array([[-W / 2, y, zg + 0.002], [W / 2, y, zg + 0.002]]), 0.004), 0.0035, 6), 0.0008, unito=["grata"])
    Pm = liscia([[W / 2, 0, zg], [W / 2 + 0.12, 0, zg + 0.01], [W / 2 + 0.2, 0, zg + 0.02], [W / 2 + 0.22, 0, zg + 0.04], [W / 2 + 0.205, 0, zg + 0.055]], 0.004)
    ferro("manico_grata", piatto(Pm, 0.016, 0.006, su=(0, 1, 0)), 0.001, unito=["grata"])
    if TIPO == "focolare_a_terra":
        for k, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
            Q = fitto(np.array([[sx * W / 2 * 0.95, sy * W / 2 * 0.95, zg], [sx * W / 2 * 1.02, sy * W / 2 * 1.02, SUP(W * 0.7) - 0.004]]), 0.004)
            ferro(f"piede_grata_{k + 1}", tubo(Q, 0.005, 8), 0.0009, unito=["grata"]); unisci(f"piede_grata_{k + 1}", "letto")
    difetto("sopra", "grata posata sul fuoco col manico ricurvo", "sopra «grata»")

# ================================================================ decoro: stemma applicato
if DEC == "stemma":
    if TIPO in ("braciere_di_ferro_su_piedi", "braciere_di_terracotta", "braciere_di_bronzo"):
        # scudetto di lamiera d'ottone sbalzato, ribattuto sul davanti della vasca (sotto l'orlo)
        zc = ORLO_Z - 0.07; hs = 0.075; ws = 0.06
        o = bpy.data.objects
        t = np.linspace(0, 1, 24)
        sx = np.r_[ws / 2 * np.ones(6), ws / 2 * np.cos(np.linspace(0, math.pi / 2, 12)) ** 1.2, ]
        cont = [(-ws / 2, hs / 2), (ws / 2, hs / 2)] + [(ws / 2 * math.cos(a) ** 0.8, hs / 2 - hs * 0.45 - (hs * 0.55) * math.sin(a)) for a in np.linspace(0, math.pi / 2, 10)[1:]]
        cont += [(-x, z) for x, z in reversed(cont[2:-1])]
        cont = [(x, z) for x, z in cont]
        def _rad(z):
            return 0.0
        # lo scudo segue la curva della vasca: costruito piatto in xz e piegato sul raggio della vasca a quella quota
        bm = prisma([(x, z) for x, z in cont], -0.002, 0.002)
        Rloc = ORLO_R * 0.97
        for v in bm.verts:
            x, z_, y = v.co.x, v.co.y, v.co.z
            a = x / Rloc - math.pi / 2; rr = Rloc + 0.0025 + y + 0.003 * (1 - (x / (ws / 2)) ** 2) * (1 - abs(z_) / hs)     # sbalzo al centro
            v.co = (rr * math.cos(a), rr * math.sin(a), zc + z_)
        def _ts(P, N, c):
            c = mescola(c, smooth(0.004, 0.0015, np.abs(P[:, 0])) * smooth(-0.03, -0.02, P[:, 2] - zc) * 0 + 0, TIN["scudo_rosso"], 0.0)
            return tinta_bronzo(P, N, c)
        pezzo("stemma", bm, 0.0009, 2, smusso=0.0, spigoli=0.0, materia="metallo", colore=BRONZO["chiaro"], extra=_ts, posa=mondo)
        unisci("stemma", "vasca")
        difetto("stemma", "scudetto d'ottone sbalzato ribattuto sul davanti", "decoro «stemma»: il braciere di una casa che ha un'arme")
    else:
        non_si_applica("decoro", "qui non c'è dove applicare lo scudetto")

# ================================================================ il pavimento e i vicini
g = np.random.default_rng(SEME_P + 31)
RP = max(0.45, R_ING + 0.22)
if VIC != "niente": RP += 0.2
cont = [((RP * (0.9 + 0.1 * g.random())) * math.cos(t), (RP * (0.9 + 0.1 * g.random())) * math.sin(t) * 0.9) for t in np.linspace(0, 2 * math.pi, 26, endpoint=False)]
cen_m = R.segno("cenere_sparsa")
def _cenere(P, c):
    if CENERE: c = mescola(c, smooth(R_ING + 0.25, R_ING * 0.9, np.hypot(P[:, 0], P[:, 1])) * smooth(0.3, 0.8, rumore(P, 18, 3, 901)), TIN["cenere"], 0.6 * CENERE)
    return c
if POS == "centro_stanza":
    tt = TERRA[int(g.integers(0, len(TERRA)))]
    pezzo("pavimento", prisma(cont, -0.04, 0.0), 0.006, 2, smusso=0.01, spigoli=0.003, materia="oggetto", colore=tt,
          locale=lambda P, N: P + np.c_[np.zeros((len(P), 2)), 0.0012 * rumore(P, 5, 3, 911) * (P[:, 2] > -0.01)],
          extra=lambda P, N, c: _cenere(P, mescola(mescola(c, smooth(0.3, 0.9, rumore(P, 20, 3, 913)), tt * 0.7, 0.35), smooth(0.4, 0.95, rumore(P, 70, 2, 915)), TIN["paglia_scura"], 0.2)))
    difetto("appoggio", "sul battuto di terra al centro della stanza", "posizione «centro della stanza»")
elif POS == "accanto_al_letto":
    # assi del pavimento e l'angolo del letto: piede e sponda (il braciere scalda la camera prima di coricarsi)
    W = RP * 2; nA = int(W / 0.22) + 1; ww = W / nA
    for k in range(nA):
        x0 = -W / 2 + k * ww
        pezzo(f"asse_{k + 1}", prisma([(x0 + 0.0008, -RP), (x0 + ww - 0.0008, -RP), (x0 + ww - 0.0008, RP), (x0 + 0.0008, RP)], -0.03, 0.0), 0.005, 1, smusso=0.003, spigoli=0.002,
              extra=lambda P, N, c: _cenere(P, mescola(c, smooth(0.45, 0.9, rumore(P, 6, 3, 921)), COL["sporco"], 0.3)))
        if k: unisci(f"asse_{k + 1}", f"asse_{k}")
    pavi = [f"asse_{k + 1}" for k in range(nA)]
    xl = R_ING + 0.12
    pezzo("letto_piede", prisma([(xl, RP - 0.2), (xl + 0.09, RP - 0.2), (xl + 0.09, RP - 0.11), (xl, RP - 0.11)], 0.0, 0.62), 0.005, 2, smusso=0.006, spigoli=0.004)
    pezzo("letto_sponda", prisma([(xl + 0.01, RP - 0.2), (xl + 0.08, RP - 0.2), (xl + 0.08, -RP + 0.05), (xl + 0.01, -RP + 0.05)], 0.3, 0.42), 0.005, 1, smusso=0.005, spigoli=0.004)
    unisci("letto_sponda", "letto_piede"); unisci("letto_piede", "asse_*")
    difetto("appoggio", "sulle assi della camera, accanto all'angolo del letto", "posizione «accanto al letto»")
elif POS == "bottega":
    # pavimento di cotto a quadrelle da 20 cm, fughe incise, quadrelle di tono diverso, qualcuna sbeccata
    lato = 0.2
    def _tq(P, N, c):
        ix = np.floor(P[:, 0] / lato); iy = np.floor(P[:, 1] / lato); h = (np.sin(ix * 12.9898 + iy * 78.233) * 43758.5453) % 1.0
        c = mescola(c, h, TIN["cotto_scuro"], 0.6)
        fx = np.abs(((P[:, 0] / lato) % 1.0) - 0.5); fy = np.abs(((P[:, 1] / lato) % 1.0) - 0.5)
        c = mescola(c, smooth(0.47, 0.495, np.maximum(fx, fy)), COL["sporco"], 0.9)
        return _cenere(P, c)
    def _iq(P, N):
        fx = np.abs(((P[:, 0] / lato) % 1.0) - 0.5); fy = np.abs(((P[:, 1] / lato) % 1.0) - 0.5)
        return P - np.c_[np.zeros((len(P), 2)), 0.002 * smooth(0.475, 0.495, np.maximum(fx, fy)) * (P[:, 2] > -0.004)]
    pezzo("pavimento", prisma(cont, -0.04, 0.0), 0.004, 2, smusso=0.006, spigoli=0.002, materia="oggetto", colore=TIN["cotto_pavimento"], extra=_tq, incidi=_iq)
    difetto("appoggio", "sul pavimento di cotto della bottega", "posizione «bottega»")
elif POS == "corpo_di_guardia":
    # lastre di pietra irregolari: fughe dove due centri di lastra sono quasi alla stessa distanza
    from scipy.spatial import cKDTree
    gq = np.random.default_rng(SEME_P + 33); Cq = gq.uniform(-RP, RP, (int((2 * RP / 0.32) ** 2) + 4, 2)); trq = cKDTree(Cq)
    def _fuga(P):
        d, i = trq.query(P[:, :2], k=2); return d[:, 1] - d[:, 0], i[:, 0]
    pt = PIE[int(g.integers(0, len(PIE)))]
    def _tl(P, N, c):
        f, i = _fuga(P); h = (i * 0.618) % 1.0
        c = mescola(c, h, pt * 0.75, 0.5); c = mescola(c, smooth(0.014, 0.004, f), COL["sporco"], 0.9)
        return _cenere(P, mescola(c, smooth(0.4, 0.9, rumore(P, 25, 3, 931)), pt * 0.6, 0.25))
    def _il(P, N):
        f, _ = _fuga(P); return P - np.c_[np.zeros((len(P), 2)), 0.004 * smooth(0.012, 0.003, f) * (P[:, 2] > -0.006)]
    pezzo("pavimento", prisma(cont, -0.05, 0.0), 0.004, 2, smusso=0.008, spigoli=0.002, materia="oggetto", colore=pt, extra=_tl, incidi=_il)
    difetto("appoggio", "sulle lastre di pietra del corpo di guardia", "posizione «corpo di guardia»")
BASE = ["asse_*"] if POS == "accanto_al_letto" else ["pavimento"]

if VIC == "legna":
    # catasta di legna spaccata accanto, a sinistra del braciere (lato +X), ceppi coricati e uno appoggiato
    nl = int(g.integers(4, 7)); Lc = R.misura("ceppo_lungo"); dc = R.misura("ceppo_diametro"); x0 = R_ING + 0.12
    if POS == "accanto_al_letto": x0 = -(R_ING + 0.12) - Lc * 0.2
    sgn = 1 if POS != "accanto_al_letto" else -1
    pos = []
    for k in range(nl):
        if k < 3: c = np.array([sgn * (abs(x0) + dc * 0.5), -0.1 + k * dc * 1.02, dc * 0.45])
        elif k < 5: c = np.array([sgn * (abs(x0) + dc * 0.5), -0.1 + (k - 3) * dc * 1.02 + dc * 0.5, dc * 1.12])
        else: c = np.array([sgn * (abs(x0) + dc * 0.5), -0.1 + dc * 1.0, dc * 1.85])
        pos.append(c)
        lati = 6; ang = np.linspace(0, 2 * math.pi, lati, endpoint=False) + g.uniform(0, 1); rad = dc / 2 * (0.85 + 0.15 * g.random(lati)); rad[int(g.integers(0, lati))] *= 0.55
        bm = prisma([(rad[i] * math.cos(ang[i]), rad[i] * math.sin(ang[i])) for i in range(lati)], -Lc / 2, Lc / 2)
        Rm = ruota_su([1.0, g.normal(0, 0.06), 0.0]); cc = c
        def _pos(P, Rm=Rm, cc=cc): return mondo(P @ Rm.T + cc)
        def _tl(P, N, c_, Lc=Lc):
            c_ = mescola(c_, smooth(0.65, 0.95, np.hypot(P[:, 0], P[:, 1]) / (dc / 2)) * smooth(Lc / 2, Lc / 2 - 0.01, np.abs(P[:, 2])), TIN["corteccia"], 0.85)
            return c_
        pezzo(f"legna_{k + 1}", bm, 0.003, 2, smusso=0.003, spigoli=0.003, extra=_tl, posa=_pos, locale=lambda P, N: P + N * (0.0015 * rumore(P, 25, 3, 941))[:, None])
        if k < 3: unisci(f"legna_{k + 1}", *BASE)
        else: unisci(f"legna_{k + 1}", "legna_*")
    difetto("vicini", f"{nl} ceppi di legna spaccata accatastati accanto", "vicini «legna»")
elif VIC == "attizzatoio_e_paletta":
    # attizzatoio (tondino con l'uncino) e paletta (pala di lamiera), coricati a terra davanti, i manici ad anello
    yv = -(R_ING + 0.12); L = 0.6
    P = np.r_[fitto(np.array([[-L / 2, yv, 0.0055], [L / 2 - 0.05, yv + 0.04, 0.0055]]), 0.006), liscia([[L / 2 - 0.05, yv + 0.04, 0.0055], [L / 2, yv + 0.045, 0.0055], [L / 2 + 0.02, yv + 0.03, 0.0055], [L / 2 + 0.012, yv + 0.012, 0.0055]], 0.003)]
    ferro("attizzatoio", tubo(P, 0.0055, 8), 0.0009); unisci("attizzatoio", *BASE)
    ferro("attizzatoio_anello", anello_toro(0.025, 0.0045, (-L / 2 - 0.025, yv, 0.0045), "z", 24, 8), 0.0008, unito=["attizzatoio"]); unisci("attizzatoio_anello", *BASE)
    yp = yv - 0.1
    Pm = fitto(np.array([[-0.28, yp, 0.0022], [0.12, yp - 0.02, 0.01]]), 0.006)
    ferro("paletta_manico", tubo(Pm, 0.005, 8), 0.0009); unisci("paletta_manico", *BASE)
    pala = [(0.11, -0.055), (0.27, -0.065), (0.29, 0.0), (0.27, 0.065), (0.11, 0.055)]
    bm = griglia(np.array([[[0.11 + (0.29 - 0.11) * i / 10, (j / 8 - 0.5) * (0.11 + 0.02 * i / 10), 0.004 + 0.012 * (abs(j / 8 - 0.5) * 2) ** 2 - 0.0022] for j in range(9)] for i in range(11)]))
    for v in bm.verts: v.co.y += yp - 0.02
    ferro("paletta", bm, 0.0009) if False else pezzo("paletta", bm, 0.001, 2, smusso=0.0, spigoli=0.0, materia="metallo", colore=FERRO["base"], extra=lambda P, N, c: mescola(tinta_ferro(P, N, c), smooth(0.3, 0.8, rumore(P, 30, 3, 951)), TIN["cenere"], 0.6), foglio=0.002, posa=mondo)
    unisci("paletta", "paletta_manico"); unisci("paletta", *BASE)
    difetto("vicini", "attizzatoio e paletta coricati a terra davanti", "vicini «attizzatoio e paletta»")

for p in APPOGGIO: unisci(p, *BASE)
for f, h in FIAMME: luce_puntiforme(f + OFF, 6 + 60 * h)
M["fuochi"] = len(FIAMME)
LATO_P = None
