# Forma della macrocategoria ATTREZZO AGRICOLO (O1222 attrezzo: campo, orto, aia, bosco): un'asta di legno e una testa
# (ferro forgiato, legno con l'orlo di ferro, tutta di legno) unite a occhio, a codolo, legate o nate dallo stesso ramo,
# messe dove il contadino le lascia, con gli altri attrezzi dello stesso lavoro accanto.
# Variabili dalla scheda (ricerca-reale/schede-variabili/attrezzo_agricolo.json, mappata in regole/attrezzo_agricolo.json):
# attrezzo (12), uso, testa, innesto, manico, addosso (terra o fango, fieno o paglia, cote appesa), posizione
# (appoggiato al muro, appeso ai pioli, nel campo: coricato o piantato), legno del manico, finitura.
# Riferimenti dal vero: vanga di frassino d'un pezzo di Southwark (London Museum 739844, L 973 mm, lama larga 159 mm,
# una sola spalla per il piede), pala di quercia di Hen Domen (lama 315×160×18 mm), falcetto di Londra (London Museum
# 36160: L 414 mm, apertura 175 mm, lama 32 mm); forme canoniche dai calendari dei mesi (Salterio di Luttrell, Très
# Riches Heures, Tacuinum Sanitatis): zappa a occhio o legata su un gomito di ramo, forcone di un ramo biforcuto,
# rastrello con l'archetto, correggiato con la cappa di cuoio, falce con le due maniglie e l'anello col cuneo.
# Ogni attrezzo si costruisce «in piedi come appoggiato»: asse Z lungo l'asta (z = 0 in basso), il piano dell'attrezzo
# è XZ (la testa si allarga in X), davanti = -Y. La posa si ricava dopo, dall'attrezzo vero: appoggiato (piede a
# terra, punta al muro), appeso (baricentro sotto i pioli), coricato (sulla faccia dell'involucro più vicina al
# baricentro), piantato (testa nella terra). Lati del modello: destra = -X, sinistra = +X.
import bpy, bmesh, math, json, os
import numpy as np
from legno import *
import legno
from regole import CARTELLA_REGOLE
from scipy.spatial import ConvexHull, cKDTree
_DF = os.path.dirname(__file__)
exec(open(os.path.join(_DF, "attrezzi_geo.py"), encoding="utf-8").read())

def _matd(nome): return json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", nome + ".json"), encoding="utf-8"))
def _mat(nome): return {k: lin(v) for k, v in _matd(nome)["colori"].items()}
TIN = _mat("tinte-contenuti_e_segni")
TER_B = [lin(t) for t in _matd("terra-battuta-bruna")["tinte"]]; PIE = [lin(t) for t in _matd("pietra-calcare-chiaro")["tinte"]]
ARE = [lin(t) for t in _matd("pietra-arenaria-bruna")["tinte"]]
OFF = np.zeros(3)
def mondo(P): return P + OFF
exec(open(os.path.join(_DF, "utensili.py"), encoding="utf-8").read())
exec(open(os.path.join(_DF, "attrezzi_scena.py"), encoding="utf-8").read())

ATT = R.scheda("attrezzo") or "zappa"; USO = R.scheda("uso") or "campo"; TESTA = R.scheda("testa") or ""; INN = R.scheda("innesto") or ""
MAN = R.scheda("manico") or "dritto"; ADD = R.scheda("addosso") or "niente"; POS = R.scheda("posizione") or "appoggiato_al_muro"
LEG = R.scheda("legno_del_manico") or "frassino"; FIN = R.scheda("finitura") or "grezza"
_var = R.registro.get("variabili", {})
def non_si_applica(g, perche):
    if g in _var: _var[g]["stato"] = f"non si applica: {perche}"
def non_costruibile(g, perche):
    if g in _var: _var[g]["stato"] = f"non costruibile: {perche}"; _var[g].setdefault("valori_non_costruibili", []).append(_var[g].get("valore"))
def nota(g, testo):
    if g in _var: _var[g]["nota"] = testo
RR = R.caso("attrezzo"); LUS = float(R.lusso if R.lusso is not None else 0.12)

# ---------------------------------------------------------------- coerenze (scheda: «testa e manico», «denti uguali»)
AMMESSI = {   # testa, innesto, manico che quell'attrezzo può avere (il primo è quello di norma)
    "zappa": (["ferro_forgiato"], ["a_occhio", "legato"], ["dritto", "curvo_naturale"]),
    "vanga_di_legno_ferrata": (["legno_con_orlo_di_ferro", "tutta_di_legno"], ["ramo_naturale"], ["dritto"]),
    "vanga_tutta_ferro": (["ferro_forgiato"], ["a_occhio", "a_codolo"], ["dritto"]),
    "falcetto": (["ferro_forgiato"], ["a_codolo"], ["dritto"]),
    "falce_fienaia": (["ferro_forgiato"], ["legato"], ["con_maniglie_falce", "curvo_naturale"]),
    "forcone_di_legno": (["tutta_di_legno"], ["ramo_naturale"], ["dritto", "curvo_naturale"]),
    "forca_di_ferro": (["ferro_forgiato"], ["a_occhio", "a_codolo"], ["dritto"]),
    "rastrello_di_legno": (["tutta_di_legno"], ["a_occhio"], ["dritto", "curvo_naturale"]),
    "correggiato": (["tutta_di_legno"], ["legato"], ["dritto", "curvo_naturale"]),
    "roncola": (["ferro_forgiato"], ["a_codolo", "a_occhio"], ["dritto"]),
    "mazza_da_zolle": (["tutta_di_legno", "legno_con_orlo_di_ferro"], ["a_occhio"], ["dritto", "curvo_naturale"]),
    "vaglio_o_ventilabro": (["tutta_di_legno"], [], []),
}
_t, _i, _m = AMMESSI[ATT]
if TESTA not in _t:
    if TESTA: non_si_applica("testa", f"{ATT.replace('_', ' ')}: testa {' o '.join(x.replace('_', ' ') for x in _t)}")
    TESTA = _t[0]
if not _i: non_si_applica("innesto", "il vaglio non ha asta"); INN = ""
elif INN not in _i:
    if INN: non_si_applica("innesto", f"{ATT.replace('_', ' ')}: innesto {' o '.join(x.replace('_', ' ') for x in _i)}")
    INN = _i[0]
if not _m: non_si_applica("manico", "il vaglio non ha manico"); MAN = ""
elif MAN not in _m:
    if MAN: non_si_applica("manico", f"{ATT.replace('_', ' ')}: manico {' o '.join(x.replace('_', ' ') for x in _m)}")
    MAN = _m[0]
if ATT == "vanga_di_legno_ferrata": non_si_applica("innesto", "lama e manico d'un solo pezzo di legno (Southwark)")
if ATT in ("forcone_di_legno", "vaglio_o_ventilabro") and LEG != "frassino" and ATT == "vaglio_o_ventilabro": pass
if ATT == "forcone_di_legno" and LEG == "quercia": nota("legno_del_manico", "ramo biforcuto di quercia: raro, ma si trova")
PICCOLO = ATT in ("falcetto", "roncola")
if POS in ("in_mano", "sul_carro"):
    non_costruibile("posizione", {"in_mano": "serve l'abitante: il suo generatore aggancia l'attrezzo con costruisci_in_mano",
                                  "sul_carro": "serve il pianale del carro (pezzo del carro, non ancora agganciabile)"}[POS])
    POS = "appeso_a_pioli" if PICCOLO else "appoggiato_al_muro"
if POS == "appoggiato_al_muro" and PICCOLO:
    non_si_applica("posizione", "falcetto e roncola non stanno in piedi da soli: si appendono al piolo per la lama"); POS = "appeso_a_pioli"
if ADD == "cote_appesa" and ATT not in ("falce_fienaia", "falcetto"):
    non_si_applica("addosso", "la cote nel corno va con la falce"); ADD = "niente"
DENTI = ATT in ("forcone_di_legno", "forca_di_ferro", "rastrello_di_legno")
if ADD == "fieno_o_paglia" and not DENTI and ATT not in ("correggiato", "vaglio_o_ventilabro", "falce_fienaia", "falcetto"):
    nota("addosso", "paglia sparsa attorno: l'attrezzo non ha denti dove resti impigliata")
if FIN == "marchio_del_fabbro" and TESTA != "ferro_forgiato":
    non_si_applica("finitura", "il marchio del fabbro sta sul ferro: l'attrezzo è di legno"); FIN = "grezza"
CAMPO = POS == "nel_campo"

# ---------------------------------------------------------------- segni, legni, ferri
RUG = R.segno("ruggine"); CONS = R.segno("manico_consumato"); DM = R.segno("dente_mancante"); FC = R.segno("filo_consumato")
U_RUGG = (RUG or 0.0) * (1.2 if CAMPO else 1.0); U_ACCIAIO = False; U_FULIG = 0.0; U_MANICO = None
LEGNI = {"frassino": lin((0.74, 0.64, 0.48)), "nocciolo_o_salice": lin((0.72, 0.6, 0.44)), "quercia": lin((0.56, 0.43, 0.29)), "faggio": lin((0.72, 0.55, 0.41))}
CORTECCIA = {"frassino": lin((0.46, 0.43, 0.38)), "nocciolo_o_salice": lin((0.42, 0.33, 0.26)), "quercia": lin((0.36, 0.3, 0.25)), "faggio": lin((0.5, 0.48, 0.45))}
GRIGIO = lin((0.56, 0.54, 0.5))
M = {"attrezzo": ATT, "uso": USO}
difetto("attrezzo", f"{ATT.replace('_', ' ')} per {USO.replace('_', ' ')}, {POS.replace('_', ' ')}", "attrezzo, uso e posizione dalla scheda delle variabili")
if RUG: difetto("ferro", "ruggine dove la terra non lo lucida", R.dati["segni"]["ruggine"]["motivo"])

def scatola(x0, x1, y0, y1, z0, z1): return prisma([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1)
def unit(v): v = np.asarray(v, float); return v / (np.linalg.norm(v) + 1e-12)

# registro delle parti dell'attrezzo in costruzione (per la posa e il baricentro)
GRUPPO = {"parti": [], "pesi": {}}
def nuovo_gruppo():
    GRUPPO["parti"] = []; GRUPPO["pesi"] = {}; GRUPPO["n0"] = len(legno.LAVORI)
def _reg(nome, peso): GRUPPO["parti"].append(nome); GRUPPO["pesi"][nome] = peso

def ferro(nome, bm, vox, filo=None, faccia=None, locale=None):
    ferro_u(nome, bm, vox, mondo, filo=filo, faccia=faccia, locale=locale); _reg(nome, 7.8)

def legno_p(nome, bm, asse, vox=0.002, locale=None, extra=None, smusso=0.0, spig=0.0, tinta=None, sporco_mani=None, peso=0.7):
    """Parte di legno dell'attrezzo: tinta del legno scelto, ingrigito dall'aperto, unto dove si impugna."""
    TM = tinta if tinta is not None else LEGNI[LEG]
    def _ex(P, N, c):
        c = mescola(c, np.ones(len(P)), TM, 0.7)
        Qf = P * [1.0, 1.0, 0.05] if asse == 2 else P
        c = c * (0.84 + 0.16 * smooth(0.15, 0.85, 0.5 + 0.5 * rumore(Qf, 70, 4, 2101)))[:, None]             # fibra
        c = mescola(c, smooth(0.6, 0.9, rumore(P * [1.0, 1.0, 0.03] if asse == 2 else P, 220, 3, 2102)), TM * 0.6, 0.5)   # righe scure della fibra
        c = mescola(c, (0.3 if FIN == "grezza" else 0.12) + 0.25 * smooth(0.2, 0.9, rumore(Qf, 9, 3, 2104)), GRIGIO, 1.0)    # all'aperto: ingrigito a strisce lunghe
        if sporco_mani is not None:
            m = sporco_mani(P); c = mescola(c, m * (0.75 + 0.25 * rumore(P, 70, 2, 2103)), COL["sporco"], 0.5 * (CONS or 0.4) + 0.15)
        return extra(P, N, c) if extra else c
    pezzo(nome, bm, vox, asse, smusso=smusso, spigoli=spig, locale=locale, extra=_ex, posa=mondo); _reg(nome, peso)

def asta(nome, P, r, prese=(), nodi=2, seme=0, corteccia=None, faccette=None):
    """Asta di legno lungo P (quasi lungo Z): sbozzata a coltello a faccette lunghe (grezza) o tonda e lisciata
    dall'uso, nodi rilevati, resti di corteccia in strisce lungo la fibra (nocciolo, salice). prese = [(z0, z1)]."""
    P = np.asarray(P, float); g = np.random.default_rng(SEME_P + 2111 + seme)
    zs = P[:, 2]; cx = lambda z: np.interp(z, zs, P[:, 0]); cy = lambda z: np.interp(z, zs, P[:, 1])
    rr = np.interp(np.linspace(0, 1, len(P)), np.linspace(0, 1, len(np.atleast_1d(r))), np.atleast_1d(r)) if np.ndim(r) else np.full(len(P), r)
    k = faccette if faccette is not None else (int(g.integers(7, 10)) if FIN == "grezza" else 0)
    ph = g.uniform(0, 6.28); kn = [(g.uniform(zs.min() + 0.1, zs.max() - 0.1), g.uniform(0, 6.28)) for _ in range(nodi)]
    cort = corteccia if corteccia is not None else (LEG == "nocciolo_o_salice" or (FIN == "grezza" and g.random() < 0.3))
    def _loc(Q, N):
        z = Q[:, 2]; dx, dy = Q[:, 0] - cx(z), Q[:, 1] - cy(z); th = np.arctan2(dy, dx); rq = np.hypot(dx, dy) + 1e-9
        if k:      # faccette del coltello: sezione a poligono che gira piano lungo l'asta
            a = np.mod(th + ph + 0.8 * rumore(Q * [1, 1, 0.1], 3, 2, 2113), 2 * math.pi / k) - math.pi / k
            f = math.cos(math.pi / k) / np.cos(a); s = np.clip(f, 0.9, 1.0)
            Q[:, 0] = cx(z) + dx * s; Q[:, 1] = cy(z) + dy * s
        for zk, ak in kn:                   # nodi: bozza bassa con la rosa più scura
            d = np.hypot(z - zk, (np.angle(np.exp(1j * (th - ak)))) * rq)
            Q = Q + N * (0.0028 * np.exp(-(d / 0.011) ** 2))[:, None]
        Q = Q + N * (0.0004 * rumore(Q * [1, 1, 0.1], 40, 2, 2115))[:, None]
        return Q
    def _ex(Q, N, c):
        z = Q[:, 2]; th = np.arctan2(Q[:, 1] - cy(z), Q[:, 0] - cx(z)); rq = np.hypot(Q[:, 1] - cy(z), Q[:, 0] - cx(z)) + 1e-9
        for zk, ak in kn:
            d = np.hypot(z - zk, (np.angle(np.exp(1j * (th - ak)))) * rq)
            c = mescola(c, smooth(0.016, 0.006, d), COL["sporco"] * 0.8, 0.55)
        if cort:   # resti di corteccia: strisce lunghe lungo la fibra, mai chiazze
            m = smooth(0.35, 0.6, rumore(Q * [1, 1, 0.06], 22, 3, 2117)) * (1 - np.clip(sum(smooth(0.04, 0.0, np.abs(z - (a + b) / 2) - (b - a) / 2) for a, b in prese) if prese else 0, 0, 1))
            c = mescola(c, m, CORTECCIA[LEG], 0.85)
        return c
    prese_m = (lambda Q: np.clip(sum(smooth(0.05, 0.0, np.abs(Q[:, 2] - (a + b) / 2) - (b - a) / 2) for a, b in prese), 0, 1)) if prese else None
    legno_p(nome, tubo(P, rr, 12), 2, vox=0.0016, locale=_loc, extra=_ex, sporco_mani=prese_m)

def nastro(nome, spina, filo, t_spina, t_filo, normale, vox=0.0009, filo_m=None, locale=None, costola=None):
    """Lama da due curve (spina e filo) con la sezione a cuneo: spessa sulla spina, sottile al filo; «normale» è la
    direzione dello spessore (per ogni stazione o una sola)."""
    S = np.asarray(spina, float); F = np.asarray(filo, float); n = len(S)
    Nn = np.tile(unit(normale), (n, 1)) if np.ndim(normale) == 1 else np.array([unit(v) for v in normale])
    ts = np.full(n, t_spina) if np.ndim(t_spina) == 0 else np.asarray(t_spina); tf = np.full(n, t_filo) if np.ndim(t_filo) == 0 else np.asarray(t_filo)
    bm = bmesh.new(); an = []
    for i in range(n):
        an.append([bm.verts.new(tuple(S[i] + Nn[i] * ts[i] / 2)), bm.verts.new(tuple(F[i] + Nn[i] * tf[i] / 2)),
                   bm.verts.new(tuple(F[i] - Nn[i] * tf[i] / 2)), bm.verts.new(tuple(S[i] - Nn[i] * ts[i] / 2))])
    for i in range(n - 1):
        for j in range(4): bm.faces.new((an[i][j], an[i][(j + 1) % 4], an[i + 1][(j + 1) % 4], an[i + 1][j]))
    bm.faces.new(an[0][::-1]); bm.faces.new(an[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if filo_m is None:
        kd = cKDTree(np.r_[F]); ks = cKDTree(np.r_[S])
        def filo_m(Q): ds, _ = ks.query(Q); df, _ = kd.query(Q); return smooth(0.3, 0.9, ds / (ds + df + 1e-9))
    ferro(nome, bm, vox, filo=filo_m, locale=locale)

def campiona(f, n): return np.array([f(t) for t in np.linspace(0, 1, n)])

def grafi_terra(P, c, asse_u):
    """graffi lucidi della terra lungo la direzione del lavoro"""
    v = np.cross(asse_u, [0.0, 1.0, 0.0]) if abs(asse_u[1]) < 0.9 else np.cross(asse_u, [1.0, 0, 0])
    s = P @ unit(v); m = (np.sin(s * 900 + 4 * rumore(P, 30, 2, 2121)) > 0.86).astype(float)
    return mescola(c, m * 0.6, FERRO_U["chiaro"], 0.6)

# ================================================================ i dodici attrezzi
def ghiera(nome, z, r, h=0.018, unito=(), x=0.0):
    """anello di ferro attorno al legno (ghiera, cerchio, anello della falce)"""
    bm = girato([(z - h / 2, r + 0.0025), (z - h / 2 + 0.002, r + 0.0032), (z + h / 2 - 0.002, r + 0.0032), (z + h / 2, r + 0.0025), (z + h / 2, 1e-6)][::1], 24)
    if x:
        for v in bm.verts: v.co.x += x
    ferro(nome, bm, 0.0008)
    for u in unito: unisci(nome, u)

def zeppa_cima(nome, z, r, unito, x=0.0):
    """cuneo piantato nella testa dell'asta che sbuca dall'occhio (si vede come una lista di traverso)"""
    bm = prisma([(x - r * 0.85, -0.0016), (x + r * 0.85, -0.0016), (x + r * 0.85, 0.0016), (x - r * 0.85, 0.0016)], z - 0.003, z + 0.004)
    legno_p(nome, bm, 0, vox=0.0005, tinta=LEGNI[LEG] * 0.7)
    for u in unito: unisci(nome, u)

def u_zappa(g):
    L = R.misura("asta_lunga") * g.uniform(0.8, 0.95); L = float(np.clip(L, 1.05, 1.4)); r0 = g.uniform(0.016, 0.019)
    bow = (0.012 if MAN == "dritto" else 0.04) * g.choice([-1, 1])
    zs = np.linspace(0, L, 40); P = np.c_[bow * np.sin(zs / L * math.pi) + (0.02 * smooth(0.6 * L, L, zs) * np.sign(bow) if MAN != "dritto" else 0), np.zeros(40), zs]
    asta("manico", P, np.interp(zs, [0, 0.05, L * 0.6, L - 0.08, L], [r0 * 1.08, r0 * 1.02, r0, r0 * 1.05, r0 * 1.12]), prese=[(0.05, 0.3), (L * 0.55, L * 0.8)])
    top = P[-1]; lb = R.misura("zappa_lama") * g.uniform(0.9, 1.1); w = g.uniform(0.13, 0.2); al = math.radians(g.uniform(58, 70))
    d = unit([math.sin(al), 0.0, -math.cos(al)]); yv = np.array([0.0, 1.0, 0.0]); nn = unit(np.cross(d, yv))
    if INN == "a_occhio":
        re = r0 * 1.12 + 0.0065; ze = top[2] - 0.075
        bm = girato([(0.0, re), (0.004, re + 0.0018), (0.066, re + 0.0018), (0.07, re), (0.07, 1e-6)], 28)
        for v in bm.verts: v.co.x = v.co.x * 1.25 + top[0]; v.co.y += top[1]; v.co.z += ze
        ferro("occhio", bm, 0.0009, locale=lambda Q, N: Q + N * (0.0006 * rumore(Q, 45, 3, 2131))[:, None])
        unisci("occhio", "manico"); zeppa_cima("cuneo", top[2] + 0.002, r0 * 1.12, ["manico"], x=top[0])
        O = np.array([top[0] + re * 1.25 - 0.006, 0.0, ze + 0.035]); base_lama = "occhio"
    else:   # legata su un gomito di ramo che prosegue l'asta verso la lama, con la legatura di cuoio
        kd_ = fitto(np.array([top - [0, 0, 0.02], top + d * 0.13 + [0, 0, 0.012]]), 0.004)
        legno_p("gomito", tubo(liscia(kd_, 0.004), np.linspace(r0 * 1.15, r0 * 0.9, len(kd_)), 12), 2, vox=0.0015)
        unisci("gomito", "manico")
        O = top + d * 0.04 - nn * (r0 * 0.9 + 0.002); base_lama = "gomito"
    # lama: collo stretto che si allarga, filo appena convesso, consumato più da un lato
    usura_lato = (FC or 0.0) * g.choice([-1, 1])
    def bordo(t):  # t da 0 a 1 attorno al contorno (u, v)
        return t
    cont = [(0.0, -0.022), (0.03, -0.026), (0.06, -w * 0.42), (lb - 0.03, -w / 2)]
    for v in np.linspace(-w / 2, w / 2, 13):
        cont.append((lb - 0.008 + 0.01 * math.cos(v / w * math.pi) - 0.025 * usura_lato * (0.5 + v / w) ** 2 * (usura_lato > 0) - 0.025 * abs(usura_lato) * (0.5 - v / w) ** 2 * (usura_lato < 0), v))
    cont += [(lb - 0.03, w / 2), (0.06, w * 0.42), (0.03, 0.026), (0.0, 0.022)]
    cont = profilo_fitto_u(cont + [cont[0]], 90)[:-1]
    bm = prisma(cont, -0.5, 0.5)
    for v in bm.verts:
        u_, v_, s_ = v.co.x, v.co.y, v.co.z
        t = 0.0075 - 0.0057 * smooth(0.02, lb, u_); dish = 0.007 * (v_ / (w / 2)) ** 2 * smooth(0.03, 0.08, u_)
        p = O + d * u_ + yv * v_ + nn * (s_ * t + dish)
        v.co = tuple(p)
    uu = lambda Q: (Q - O) @ d
    def _lt(Q, N):  # colpi della forgia sul collo, lama piana
        return Q + N * (0.0005 * rumore(Q, 50, 3, 2133) * smooth(0.12, 0.02, uu(Q)))[:, None]
    ferro("lama", bm, 0.0009, filo=lambda Q: smooth(lb - 0.03, lb - 0.006, uu(Q)) + 0.5 * smooth(0.5, 0.9, -(Q - O) @ nn / 0.004) * smooth(0.05, lb, uu(Q)), locale=_lt)
    unisci("lama", base_lama)
    if INN == "legato":    # legatura: giri di striscia di cuoio attorno al gomito e al codolo della lama
        pts = []
        for i in range(10 * 24):
            t = i / 24 * 2 * math.pi; s_ = 0.012 + 0.006 * i / 24
            c_ = top - [0, 0, 0.02] + d * (0.02 + s_); rr_ = r0 * 1.05 + 0.006
            pts.append(c_ + rr_ * (math.cos(t) * yv + math.sin(t) * nn))
        pezzo("legatura", piatto(np.array(pts), 0.006, 0.0022, su=d), 0.0009, 0, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["cuoio_scuro"], posa=mondo,
              extra=lambda Q, N, c: c * (0.85 + 0.15 * rumore(Q, 120, 2, 2135))[:, None]); _reg("legatura", 0.9)
        unisci("legatura", "gomito", "lama")
    LAMA["parti"] = ["lama"]; LAMA["O"] = O; LAMA["u"] = d; LAMA["lungo"] = lb; LAMA["largo"] = w; LAMA["n"] = nn
    return {"manico": "manico", "asse": (0.0, L), "r": r0, "testa_su": True, "lavoro": ["lama"]}

def u_vanga_legno(g):
    """Vanga d'un pezzo di frassino (Southwark): lama asimmetrica con una sola spalla per il piede, collo che si
    allarga, stampella in cima; orlo di ferro a U inchiodato sul filo (o niente: pala tutta di legno)."""
    L = R.misura("vanga_lunga") * g.uniform(0.97, 1.05); lb = R.misura("vanga_lama_alta"); W = R.misura("vanga_larga"); r0 = g.uniform(0.017, 0.02)
    sp = g.choice([-1, 1])           # lato della spalla
    cont = [(-W / 2, 0.016)]
    for x in np.linspace(-W / 2, W / 2, 15): cont.append((x, 0.016 * (2 * x / W) ** 2 * (1 + 0.3 * (FC or 0) * x / W)))
    cont += [(W / 2, 0.016), (W / 2, lb)]
    if sp > 0: cont += [(W / 2 - 0.004, lb + 0.006), (r0 + 0.012, lb + 0.012), (r0 * 1.05, lb + 0.05), (-r0 * 1.05, lb + 0.12), (-W / 2 * 0.95, lb - 0.07), (-W / 2, lb - 0.11)]
    else: cont += [(W / 2, lb - 0.11), (W / 2 * 0.95, lb - 0.07), (r0 * 1.05, lb + 0.12), (-r0 * 1.05, lb + 0.05), (-r0 - 0.012, lb + 0.012), (-W / 2 + 0.004, lb + 0.006), (-W / 2, lb)]
    cont = [c if sp > 0 else c for c in cont]
    if sp < 0: cont = [(-W / 2, 0.016)] + [(x, 0.016 * (2 * x / W) ** 2) for x in np.linspace(-W / 2, W / 2, 15)] + [(W / 2, 0.016), (W / 2, lb - 0.11), (W / 2 * 0.95, lb - 0.07), (r0 * 1.05, lb + 0.12), (-r0 * 1.05, lb + 0.05), (-r0 - 0.012, lb + 0.012), (-W / 2 + 0.004, lb + 0.006), (-W / 2, lb)]
    cont = profilo_fitto_u(cont + [cont[0]], 110)[:-1]
    bm = prisma([(x, z) for x, z in cont], -0.5, 0.5)
    for v in bm.verts:
        x, z, s_ = v.co.x, v.co.y, v.co.z
        t = 0.008 + 0.011 * smooth(0.0, lb, z); v.co = (x, s_ * t + 0.004 * (x / (W / 2)) ** 2 * smooth(0.04, 0.1, z) * 0, z)
    def _lv(Q, N):   # colpi d'ascia e di coltello sulle facce, filo un po' sbrecciato
        Q = Q + N * (0.0008 * np.tanh(2.5 * rumore(Q * [1, 0.3, 0.3], 14, 2, 2141)))[:, None]
        return Q - N * (0.002 * smooth(0.012, 0.0, Q[:, 2]) * smooth(0.55, 0.85, rumore(Q, 30, 2, 2143)))[:, None]
    def _ev(Q, N, c):
        c = mescola(c, smooth(0.6, 0.95, np.abs(N[:, 1])) * smooth(0.1, 0.0, Q[:, 2]) * 0, COL["sporco"], 0.3)
        return mescola(c, smooth(0.15, 0.02, Q[:, 2]), TIN["fango"] * 0.8, 0.35)          # la terra entra nel legno vicino al filo
    legno_p("lama", bm, 2, vox=0.0016, locale=_lv, extra=_ev)
    zs = np.linspace(lb - 0.02, L, 30); P = np.c_[np.zeros(30) + 0.004 * np.sin(zs * 3), np.zeros(30), zs]
    asta("manico", P, np.interp(zs, [lb, lb + 0.12, L - 0.1, L], [r0 * 1.25, r0, r0 * 0.97, r0 * 1.02]), prese=[(L - 0.12, L), (L * 0.5, L * 0.68)], nodi=1, corteccia=False)
    unisci("manico", "lama")
    if g.random() < 0.6:           # stampella a T in cima, col tenone passante e il cuneo
        Pc = fitto(np.array([[-0.07, 0, L + 0.012], [0.07, 0, L + 0.012]]), 0.004)
        legno_p("stampella", tubo(Pc, np.interp(np.linspace(0, 1, len(Pc)), [0, 0.15, 0.5, 0.85, 1], [0.014, 0.017, 0.019, 0.017, 0.014]), 12), 0, vox=0.0015,
                sporco_mani=lambda Q: smooth(0.016, 0.0, np.abs(Q[:, 2] - L - 0.012) - 0.01))
        unisci("stampella", "manico")
    lav = ["lama"]
    if TESTA == "legno_con_orlo_di_ferro":     # orlo a U sul filo e sui fianchi fino a 7-10 cm, con i chiodi
        hf = g.uniform(0.07, 0.1)
        path = [(-W / 2 - 0.002, hf)] + [(x, 0.016 * (2 * x / W) ** 2 - 0.006) for x in np.linspace(-W / 2 - 0.002, W / 2 + 0.002, 40)] + [(W / 2 + 0.002, hf)]
        path = [(-W / 2 - 0.002, hf), (-W / 2 - 0.002, 0.02)] + path[1:-1] + [(W / 2 + 0.002, 0.02), (W / 2 + 0.002, hf)]
        Pp = liscia(np.array([[x, 0.0, z] for x, z in path]), 0.004)
        tt = 0.008 + 0.011 * smooth(0.0, lb, Pp[:, 2]) + 0.003
        bm = bmesh.new(); an = []
        tg = np.gradient(Pp, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None]
        for p, t_, tz in zip(Pp, tg, tt):
            fuori = unit(np.cross(t_, [0, 1.0, 0])); fuori = fuori if fuori @ (p - [0, 0, lb / 2]) > 0 else -fuori
            an.append([bm.verts.new(tuple(p + fuori * a + np.array([0, b * tz / 2, 0]))) for a, b in ((-0.012, -1), (0.008, -1), (0.008, 1), (-0.012, 1))])
        for i in range(len(an) - 1):
            for j in range(4): bm.faces.new((an[i][j], an[i][(j + 1) % 4], an[i + 1][(j + 1) % 4], an[i + 1][j]))
        bm.faces.new(an[0][::-1]); bm.faces.new(an[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        ferro("orlo", bm, 0.0009, filo=lambda Q: smooth(0.012, -0.004, Q[:, 2]) + smooth(W / 2 - 0.004, W / 2 + 0.008, np.abs(Q[:, 0])) * 0.5)
        unisci("orlo", "lama")
        for k, (x, z) in enumerate([(-W / 2 + 0.008, hf * 0.7), (W / 2 - 0.008, hf * 0.7), (-W * 0.2, 0.016 * 0.16), (W * 0.2, 0.016 * 0.16), (0.0, 0.0)]):   # i chiodi di sotto stanno sulla falda dell'orlo
            for s in (-1, 1):
                tz = 0.008 + 0.011 * smooth(0.0, lb, z) + 0.003
                bmc = girato([(0.0, 0.0028), (0.0012, 0.0022), (0.0018, 1e-6)], 10)
                for v in bmc.verts:
                    a_, b_, c_ = v.co; v.co = (x + a_, s * (tz / 2 - 0.0004 + c_), z + b_)
                ferro(f"chiodo_{k}_{s + 1}", bmc, 0.0005); unisci(f"chiodo_{k}_{s + 1}", "orlo")
        lav.append("orlo")
    LAMA.update({"parti": lav, "O": np.array([0, 0, 0.0]), "u": np.array([0, 0, 1.0]), "lungo": 0.12, "largo": W, "n": np.array([0, 1.0, 0])})
    return {"manico": "manico", "asse": (lb, L), "r": r0, "testa_su": False, "lavoro": lav}

def u_vanga_ferro(g):
    """Vanga di ferro: lama con la costola, le spalle ripiegate per il piede, gorbia aperta con la cucitura e due
    ribattini (a occhio) o codolo con la ghiera (a codolo); asta con la stampella."""
    L = R.misura("vanga_lunga") * g.uniform(1.0, 1.12); lb = g.uniform(0.24, 0.29); W = R.misura("vanga_larga") * g.uniform(0.95, 1.08); r0 = g.uniform(0.017, 0.02)
    cont = [(-W / 2, 0.012)] + [(x, 0.012 * (2 * x / W) ** 2) for x in np.linspace(-W / 2, W / 2, 17)] + [(W / 2, 0.012), (W / 2, lb), (r0 + 0.006, lb + 0.008), (-r0 - 0.006, lb + 0.008), (-W / 2, lb)]
    cont = profilo_fitto_u(cont + [cont[0]], 120)[:-1]
    bm = prisma(cont, -0.5, 0.5)
    for v in bm.verts:
        x, z, s_ = v.co.x, v.co.y, v.co.z
        t = 0.0018 + 0.0022 * smooth(0.0, lb, z) + 0.002 * smooth(0.02, 0.0, abs(x)) * smooth(0.03, lb * 0.6, z)
        v.co = (x, s_ * t - 0.006 * (2 * x / W) ** 2, z)
    ferro("lama", bm, 0.0008, filo=lambda Q: smooth(0.035, 0.004, Q[:, 2]))
    for s in (-1, 1):   # spalle ripiegate (pedale)
        P = fitto(np.array([[s * (r0 + 0.012), -0.0, lb + 0.002], [s * (W / 2 - 0.004), -0.0, lb + 0.002]]), 0.004)
        ferro(f"pedale_{s + 1}", tubo(P, 0.0045, 10), 0.0008); unisci(f"pedale_{s + 1}", "lama")
    if INN == "a_occhio":
        hs = g.uniform(0.12, 0.16)
        def _ls(Q, N):  # gorbia aperta: la cucitura davanti resta una riga
            return Q - N * (0.0012 * smooth(0.0035, 0.0, np.abs(Q[:, 0])) * (Q[:, 1] < 0))[:, None]
        bm = girato([(lb - 0.01, r0 + 0.008), (lb + 0.02, r0 + 0.004), (lb + hs, r0 + 0.0022), (lb + hs, 1e-6)], 24)
        ferro("gorbia", bm, 0.0008, locale=_ls); unisci("gorbia", "lama")
        for k, z in enumerate((lb + hs * 0.35, lb + hs * 0.75)):
            bm = girato([(0, 0.0035), (0.002, 0.0028), (0.003, 1e-6)], 10)
            for v in bm.verts: a_, b_, c_ = v.co; v.co = (a_, -(r0 + 0.0028 + c_), z + b_)
            ferro(f"ribattino_{k}", bm, 0.0005); unisci(f"ribattino_{k}", "gorbia")
        z_ast = lb + 0.02; base = "gorbia"
    else:
        Pt = fitto(np.array([[0, 0, lb - 0.01], [0, 0, lb + 0.07]]), 0.004)
        ferro("codolo", tubo(Pt, np.linspace(0.008, 0.005, len(Pt)), 8), 0.0008); unisci("codolo", "lama")
        ghiera("ghiera", lb + 0.065, r0 * 1.08, 0.02, ["codolo"]); z_ast = lb + 0.05; base = "ghiera"
    zs = np.linspace(z_ast, L, 30); P = np.c_[np.zeros(30), np.zeros(30), zs]
    asta("manico", P, np.interp(zs, [z_ast, z_ast + 0.1, L], [r0 * 1.08, r0, r0]), prese=[(L - 0.12, L), (L * 0.5, L * 0.68)], nodi=1, corteccia=False)
    unisci("manico", base)
    Pc = fitto(np.array([[-0.065, 0, L + 0.01], [0.065, 0, L + 0.01]]), 0.004)
    legno_p("stampella", tubo(Pc, np.interp(np.linspace(0, 1, len(Pc)), [0, 0.15, 0.5, 0.85, 1], [0.014, 0.017, 0.019, 0.017, 0.014]), 12), 0, vox=0.0015,
            sporco_mani=lambda Q: smooth(0.016, 0.0, np.abs(Q[:, 2] - L - 0.01) - 0.01))
    unisci("stampella", "manico")
    LAMA.update({"parti": ["lama"], "O": np.array([0, 0, 0.0]), "u": np.array([0, 0, 1.0]), "lungo": 0.1, "largo": W, "n": np.array([0, 1.0, 0])})
    return {"manico": "manico", "asse": (z_ast, L), "r": r0, "testa_su": False, "lavoro": ["lama"]}

def u_falcetto(g):
    """Falcetto (London Museum 36160): manico corto col pomo, ghiera, lama a mezzaluna larga 32 mm col filo dentro,
    talvolta dentellato (righe fini oblique sul filo)."""
    c = R.misura("lama_falcetto_corda"); ap = 0.175 * c / 0.414; hm = g.uniform(0.105, 0.13); rm = g.uniform(0.015, 0.018)
    zs = np.linspace(0, hm, 16); P = np.c_[np.zeros(16), np.zeros(16), zs]
    asta("manico", P, np.interp(zs, [0, 0.012, 0.03, hm], [rm * 1.35, rm * 1.25, rm, rm * 0.92]), prese=[(0.01, hm)], nodi=0, corteccia=False, faccette=0)
    ghiera("ghiera", hm - 0.006, rm * 0.92, 0.016, ["manico"])
    # spina della lama: esce dal manico, sale, gira in avanti e torna verso il manico (mezzaluna)
    Rc = ap * 0.62; C = np.array([Rc * 0.85, 0.0, hm + Rc * 1.15])
    a0 = math.atan2(hm - C[2], 0.0 - C[0]); a1 = a0 - math.radians(g.uniform(215, 240))
    ang = np.linspace(a0, a1, 70); rad = Rc * (1 + 0.18 * np.linspace(0, 1, 70) ** 2 * 0)
    S = np.c_[C[0] + (Rc + 0.016) * np.cos(ang), np.zeros(70), C[2] + (Rc + 0.016) * np.sin(ang)]
    S[:6] = np.c_[np.linspace(0, S[6, 0], 6), np.zeros(6), np.linspace(hm, S[6, 2], 6)]
    wid = 0.032 * np.interp(np.linspace(0, 1, 70), [0, 0.08, 0.5, 0.85, 1], [0.45, 0.8, 1.0, 0.6, 0.02])
    inw = np.c_[C[0] - S[:, 0], np.zeros(70), C[2] - S[:, 2]]; inw /= np.linalg.norm(inw, axis=1)[:, None]
    F = S + inw * wid[:, None]
    nastro("lama", S, F, np.linspace(0.0028, 0.0012, 70), 0.0007, [0, 1.0, 0])
    unisci("lama", "ghiera")
    # aggancio al piolo: il punto più alto del filo (dentro la mezzaluna)
    ia = int(np.argmax(F[:, 2])); AGG["punti"] = [F[ia] + np.array([0, 0, -0.001])]; AGG["parte"] = "lama"
    LAMA.update({"parti": ["lama"], "O": C, "u": np.array([0, 0, 1.0]), "lungo": Rc, "largo": 0.03, "n": np.array([0, 1.0, 0])})
    return {"manico": "manico", "asse": (0.0, hm), "r": rm, "testa_su": True, "lavoro": ["lama"]}

def u_falce(g):
    """Falce fienaia: asta lunga appena a S con due maniglie, lama larga al tallone che si assottiglia in punta, con la
    costola sulla spina; tallone col codolo nell'asta, stretto dall'anello e dal cuneo."""
    L = R.misura("falce_asta") * g.uniform(0.97, 1.03); r0 = g.uniform(0.017, 0.02); lb = R.misura("lama_falce")
    zs = np.linspace(0, L, 50); amp = 0.05 if MAN == "curvo_naturale" else 0.025
    P = np.c_[amp * np.sin(zs / L * 2 * math.pi + 0.4), np.zeros(50), zs]
    z1, z2 = L * g.uniform(0.38, 0.45), L * g.uniform(0.74, 0.8)
    asta("manico", P, np.interp(zs, [0, L * 0.5, L], [r0 * 0.95, r0, r0 * 1.08]), prese=[(z1 - 0.06, z1 + 0.06), (z2 - 0.06, z2 + 0.06)], nodi=2)
    cx = lambda z: float(np.interp(z, zs, P[:, 0]))
    for k, zm in enumerate((z1, z2)):     # maniglie: piolo infilato di traverso, verso chi falcia (-Y)
        Pm = fitto(np.array([[cx(zm), 0.01, zm], [cx(zm), -0.13, zm + 0.02]]), 0.004)
        legno_p(f"maniglia_{k + 1}", tubo(Pm, np.interp(np.linspace(0, 1, len(Pm)), [0, 0.15, 0.6, 1], [0.012, 0.015, 0.016, 0.013]), 12), 1, vox=0.0014,
                sporco_mani=lambda Q: smooth(-0.04, -0.07, Q[:, 1]))
        unisci(f"maniglia_{k + 1}", "manico")
        if MAN == "con_maniglie_falce":   # legatura di spago che tiene il piolo
            pts = [[cx(zm) + (r0 + 0.003) * math.cos(t), (r0 + 0.003) * math.sin(t), zm - 0.02 + 0.04 * t / (12 * math.pi)] for t in np.linspace(0, 12 * math.pi, 220)]
            pezzo(f"spago_{k + 1}", tubo(np.array(pts), 0.0016, 6), 0.0006, 0, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["corda"], posa=mondo); _reg(f"spago_{k + 1}", 0.8)
            unisci(f"spago_{k + 1}", "manico", f"maniglia_{k + 1}")
    top = np.array([cx(L), 0.0, L])
    ghiera("anello", L - 0.045, r0 * 1.08, 0.03, ["manico"], x=cx(L - 0.045))
    # cuneo piantato fra l'anello e l'asta (dal basso): la testa sporge sotto l'anello, battuta
    xa = cx(L - 0.045) + r0 * 1.0
    bm = prisma([(xa - 0.001, -0.007), (xa + r0 * 0.08 + 0.004, -0.007), (xa + r0 * 0.08 + 0.004, 0.007), (xa - 0.001, 0.007)], L - 0.085, L - 0.035)
    for v in bm.verts:
        if v.co.z > L - 0.05: v.co.x = xa - 0.001 + (v.co.x - xa + 0.001) * 0.4
    ferro("cuneo_anello", bm, 0.0006); unisci("cuneo_anello", "anello")
    # lama: dal tallone in cima all'asta, quasi orizzontale verso +X, curva verso -Y (il filo dentro la curva)
    tilt = math.radians(g.uniform(4, 10)); n = 80; t = np.linspace(0, 1, n)
    Sx = top[0] + 0.02 + lb * t; Sy = -0.09 * lb * t ** 2 * 1.6 + 0.0 * t; Sz = L + 0.012 + np.sin(tilt) * lb * t - 0.03 * t ** 3
    S = np.c_[Sx, Sy, Sz]
    wid = np.interp(t, [0, 0.1, 0.6, 0.92, 1], [0.065, 0.06, 0.04, 0.016, 0.003])
    tg = np.gradient(S, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None]
    nrm = np.tile([0.0, 0.0, 1.0], (n, 1)); inw = np.cross(nrm, tg); inw /= np.linalg.norm(inw, axis=1)[:, None]
    inw = np.where((inw[:, 1:2] < 0), inw, -inw)          # verso -Y
    F = S + inw * wid[:, None]
    nastro("lama", S, F, np.full(n, 0.0032), 0.0006, nrm)
    Pc = S - inw * 0.002 + np.array([0, 0, 0.0025])
    ferro("costola", tubo(Pc[2:-6], np.interp(t[2:-6], [0, 0.9], [0.0035, 0.0018]), 8), 0.0007); unisci("costola", "lama")
    Pt = fitto(np.array([top + [0.02, 0, 0.012], top + [r0 + 0.004, 0, -0.02], top + [r0 + 0.002, 0, -0.06]]), 0.003)
    ferro("tallone", tubo(liscia(Pt, 0.003), 0.0055, 8), 0.0007); unisci("tallone", "lama", "anello")
    AGG["punti"] = None
    LAMA.update({"parti": ["lama"], "O": S[0], "u": unit(S[-1] - S[0]), "lungo": lb, "largo": 0.06, "n": np.array([0, 0, 1.0])})
    return {"manico": "manico", "asse": (0.0, L), "r": r0, "testa_su": True, "lavoro": ["lama"], "lega_z": z2 + 0.08}

def u_forcone(g):
    """Forcone d'un ramo biforcuto: l'asta continua in un rebbio, gli altri nascono dal nodo e piegano paralleli; punte
    indurite al fuoco (più scure), nodo gonfio alla biforcazione, resti di corteccia."""
    L = R.misura("asta_lunga") * g.uniform(1.0, 1.15); L = float(np.clip(L, 1.35, 1.75)); r0 = g.uniform(0.017, 0.021)
    nt = 3 if g.random() < 0.4 else 2; lt = g.uniform(0.3, 0.45)
    zs = np.linspace(0, L, 40); bow = (0.015 if MAN == "dritto" else 0.045) * g.choice([-1, 1])
    P = np.c_[bow * np.sin(zs / L * math.pi), np.zeros(40), zs]
    asta("manico", P, np.interp(zs, [0, L * 0.5, L - 0.05, L], [r0, r0, r0 * 1.12, r0 * 1.3]), prese=[(0.25, 0.55), (L * 0.6, L * 0.82)], nodi=3)
    base = P[-1]; gap = g.uniform(0.07, 0.1); xs = np.linspace(-gap * (nt - 1) / 2, gap * (nt - 1) / 2, nt)
    rebbi = []
    for k, x0 in enumerate(xs):
        tt = np.linspace(0, 1, 30); sp = x0 * smooth(0.0, 0.45, tt) + g.normal(0, 0.006) * tt ** 2
        Pr = np.c_[base[0] + sp + 0.004 * np.sin(tt * 7 + k), -0.025 * tt ** 2 * 1.2, base[2] - 0.01 + lt * tt]
        rr = np.interp(tt, [0, 0.15, 0.7, 1], [r0 * 1.05, r0 * 0.8, r0 * 0.55, 0.0025])
        nm = f"rebbio_{k + 1}"
        legno_p(nm, tubo(Pr, rr, 10), 2, vox=0.0013, locale=lambda Q, N: Q + N * (0.0004 * rumore(Q, 50, 2, 2151 + k))[:, None],
                extra=lambda Q, N, c, top_=base[2] - 0.01 + lt: mescola(c, smooth(top_ - 0.07, top_ - 0.01, Q[:, 2]), lin((0.22, 0.16, 0.11)), 0.7))   # punta indurita al fuoco
        unisci(nm, "manico"); rebbi.append(nm)
    bm = girato([(base[2] - 0.06, r0 * 1.2), (base[2] - 0.02, r0 * 1.6 + gap * (nt - 1) * 0.25), (base[2] + 0.03, gap * (nt - 1) * 0.42 + r0 * 0.8), (base[2] + 0.05, 1e-6)], 18)
    for v in bm.verts: v.co.x = v.co.x * 1.0 + base[0]; v.co.y *= 0.65
    legno_p("nodo", bm, 2, vox=0.0016, locale=lambda Q, N: Q + N * (0.0012 * rumore(Q, 30, 2, 2157))[:, None],
            extra=lambda Q, N, c: mescola(c, smooth(0.5, 0.7, rumore(Q * [1, 1, 0.2], 20, 2, 2159)), CORTECCIA[LEG], 0.6))
    unisci("nodo", "manico", *rebbi)
    DENTI_L.extend([(f"rebbio_{k + 1}", np.array([base[0] + x0, -0.02, base[2] + lt * 0.6])) for k, x0 in enumerate(xs)])
    LAMA.update({"parti": rebbi, "O": base, "u": np.array([0, 0, 1.0]), "lungo": lt, "largo": gap * nt, "n": np.array([0, 1.0, 0])})
    return {"manico": "manico", "asse": (0.0, L), "r": r0, "testa_su": True, "lavoro": rebbi}

def u_forca_ferro(g):
    L = R.misura("asta_lunga") * g.uniform(0.95, 1.1); L = float(np.clip(L, 1.3, 1.7)); r0 = g.uniform(0.016, 0.019)
    zs = np.linspace(0, L, 30); P = np.c_[0.008 * np.sin(zs / L * math.pi), np.zeros(30), zs]
    asta("manico", P, np.interp(zs, [0, L], [r0, r0 * 1.06]), prese=[(0.25, 0.55), (L * 0.6, L * 0.82)], nodi=1, corteccia=False)
    top = P[-1]
    if INN == "a_occhio":
        bm = girato([(top[2] - 0.09, r0 * 1.06 + 0.002), (top[2] - 0.01, r0 * 1.06 + 0.0045), (top[2] + 0.02, 0.008), (top[2] + 0.03, 1e-6)], 20)
        for v in bm.verts: v.co.x += top[0]
        ferro("gorbia", bm, 0.0008); base_ = "gorbia"; unisci("gorbia", "manico")
    else:
        ghiera("ghiera", top[2] - 0.012, r0 * 1.06, 0.022, ["manico"]); base_ = "ghiera"
        Pt = fitto(np.array([top - [0, 0, 0.06], top + [0, 0, 0.03]]), 0.003)
        ferro("codolo", tubo(Pt, np.linspace(0.005, 0.0075, len(Pt)), 8), 0.0008); unisci("codolo", "ghiera")
    gap = g.uniform(0.09, 0.12); lt = g.uniform(0.24, 0.3); z0 = top[2] + 0.025
    th = np.linspace(math.pi, 0, 30); U = np.c_[top[0] + gap / 2 * np.cos(th), np.zeros(30), z0 + 0.035 * np.sin(th) * 0 - 0.02 * (1 - np.sin(th))]
    ferro("forcella", tubo(U, 0.0065, 10), 0.0008); unisci("forcella", base_)
    reb = []
    for k, s in enumerate((-1, 1)):
        tt = np.linspace(0, 1, 30)
        Pr = np.c_[top[0] + s * gap / 2 + s * 0.006 * tt, -0.03 * tt ** 3, z0 - 0.02 + lt * tt]
        ferro(f"rebbio_{k + 1}", tubo(Pr, np.interp(tt, [0, 0.8, 1], [0.0065, 0.004, 0.0018]), 10), 0.0007, filo=lambda Q, zt=z0 - 0.02 + lt: smooth(zt - 0.05, zt, Q[:, 2]))
        unisci(f"rebbio_{k + 1}", "forcella"); reb.append(f"rebbio_{k + 1}")
        DENTI_L.append((f"rebbio_{k + 1}", np.array([top[0] + s * gap / 2, -0.01, z0 + lt * 0.55])))
    LAMA.update({"parti": reb, "O": top, "u": np.array([0, 0, 1.0]), "lungo": lt, "largo": gap, "n": np.array([0, 1.0, 0])})
    return {"manico": "manico", "asse": (0.0, L), "r": r0, "testa_su": True, "lavoro": reb}

def u_rastrello(g):
    """Rastrello: testata di legno coi denti a piolo passanti, l'asta che entra nel mezzo col cuneo, l'archetto di due
    verghe piegate che regge la testata; un dente perso lascia il foro vuoto o il moncone."""
    L = R.misura("asta_lunga") * g.uniform(1.05, 1.2); L = float(np.clip(L, 1.45, 1.8)); r0 = g.uniform(0.015, 0.018)
    Lh = g.uniform(0.4, 0.58); hy, hz = g.uniform(0.035, 0.042), g.uniform(0.04, 0.048); nd = int(np.clip(round(Lh / g.uniform(0.04, 0.055)), 8, 14))
    zs = np.linspace(0, L + hz / 2 + 0.002, 40); bow = (0.01 if MAN == "dritto" else 0.035) * g.choice([-1, 1])   # l'asta passa la testata
    P = np.c_[bow * np.sin(np.clip(zs / L, 0, 1) * math.pi), np.zeros(40), zs]
    asta("manico", P, np.interp(zs, [0, L], [r0, r0 * 1.05]), prese=[(0.3, 0.6), (L * 0.6, L * 0.85)], nodi=2)
    top = np.array([0.0, 0.0, L]); zc = L
    xs = np.linspace(-Lh / 2 + 0.03, Lh / 2 - 0.03, nd); manca = int(g.integers(1, nd - 1)) if DM else -1; moncone = DM and g.random() < 0.5
    def _lh(Q, N):
        Q = Q + N * (0.0007 * np.tanh(2.5 * rumore(Q * [0.3, 1, 1], 12, 2, 2161)))[:, None]
        if manca >= 0 and not moncone:   # foro vuoto del dente perso: si vede passante
            d = np.hypot(Q[:, 0] - xs[manca], Q[:, 2] - (zc - 0.004))
            Q = Q + np.c_[np.zeros(len(Q)), (smooth(0.0065, 0.0045, d) * 0.012 * np.sign(Q[:, 1] - top[1] + 1e-9)) * -1, np.zeros(len(Q))]
        return Q
    legno_p("testata", scatola(-Lh / 2, Lh / 2, -hy / 2, hy / 2, zc - hz / 2, zc + hz / 2), 0, vox=0.0015, locale=_lh, smusso=0.004, spig=0.0015,
            extra=lambda Q, N, c: mescola(c, smooth(0.6, 0.9, np.abs(N[:, 0])), COL["testa"], 0.5) if "testa" in COL else c)
    for v_ in []: pass
    unisci("testata", "manico"); zeppa_cima("cuneo", zc + hz / 2 + 0.001, r0, ["manico", "testata"])
    lt = g.uniform(0.065, 0.09); denti = []
    for k, x in enumerate(xs):
        if k == manca and not moncone: continue
        ln = lt if k != manca else g.uniform(0.01, 0.02)
        tt = np.linspace(0, 1, 12)
        Pd = np.c_[np.full(12, x) + 0.002 * np.sin(k * 3.1) * tt, hy / 2 + 0.003 - (hy + 0.003 + ln) * tt, np.full(12, zc - 0.004) - 0.012 * tt ** 2]
        rr = np.interp(tt, [0, 0.5, 0.92, 1], [0.0058, 0.0055, 0.0042, 0.0025 if k != manca else 0.005])
        nm = f"dente_{k + 1}"
        legno_p(nm, tubo(Pd, rr, 8), 1, vox=0.0009, tinta=LEGNI[LEG] * 1.05,
                locale=(lambda Q, N, x=x: Q - N * (0.0015 * smooth(0.55, 0.8, rumore(Q, 120, 2, 2165)) * smooth(-hy / 2 - ln + 0.006, -hy / 2 - ln, Q[:, 1]))[:, None]) if k == manca else None)
        unisci(nm, "testata"); denti.append(nm)
        DENTI_L.append((nm, np.array([x, -hy / 2 - ln * 0.6, zc - 0.01])))
    if manca >= 0: difetto("denti", "un dente perso: " + ("resta il moncone spezzato" if moncone else "resta il foro vuoto nella testata"), R.dati["segni"]["dente_mancante"]["motivo"])
    for s in (-1, 1):     # archetto: verga piegata dall'asta alla testata
        za = zc - g.uniform(0.24, 0.3); xa = s * Lh * 0.3
        tt = np.linspace(0, 1, 30); Pa = np.c_[top[0] * (1 - tt) + xa * tt + s * 0.02 * np.sin(tt * math.pi), 0.004 * np.sin(tt * math.pi), za + (zc - hz / 2 + 0.006 - za) * tt]
        legno_p(f"archetto_{s + 1}", tubo(Pa, 0.0065, 8), 2, vox=0.0011, tinta=LEGNI["nocciolo_o_salice"] * 0.95,
                extra=lambda Q, N, c: mescola(c, smooth(0.5, 0.75, rumore(Q * [1, 1, 0.15], 25, 2, 2167)), CORTECCIA["nocciolo_o_salice"], 0.7))
        unisci(f"archetto_{s + 1}", "manico", "testata")
    LAMA.update({"parti": denti, "O": np.array([0, -hy / 2, zc]), "u": np.array([0, -1.0, 0]), "lungo": lt, "largo": Lh, "n": np.array([0, 0, 1.0])})
    return {"manico": "manico", "asse": (0.0, L), "r": r0, "testa_su": True, "lavoro": denti}

def u_correggiato(g):
    """Correggiato: manfanile lungo e vetta corta e più grossa (legno duro), unite da due anelli di cuoio intrecciati:
    la cappa di cuoio in cima al manfanile e la ghiera di cuoio sulla vetta."""
    Lh = R.misura("asta_lunga") * g.uniform(0.9, 1.05); Lh = float(np.clip(Lh, 1.2, 1.55)); r0 = g.uniform(0.016, 0.019)
    Ls = g.uniform(0.6, 0.8); rs = g.uniform(0.022, 0.028); phi = PIEGA_FLAGELLO
    zs = np.linspace(0, Lh, 30); P = np.c_[0.01 * np.sin(zs / Lh * math.pi), np.zeros(30), zs]
    asta("manico", P, np.interp(zs, [0, Lh - 0.05, Lh], [r0, r0 * 1.05, r0 * 0.9]), prese=[(0.0, 0.25), (Lh * 0.55, Lh * 0.8)], nodi=2)
    top = P[-1]
    bm = girato([(Lh - 0.05, r0 * 1.05 + 0.0025), (Lh + 0.005, r0 * 0.9 + 0.003), (Lh + 0.012, r0 * 0.6), (Lh + 0.014, 1e-6)], 20)
    for v in bm.verts: v.co.x += top[0]
    pezzo("cappa", bm, 0.0009, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["cuoio_scuro"], posa=mondo,
          extra=lambda Q, N, c: c * (0.82 + 0.18 * rumore(Q, 90, 2, 2171))[:, None]); _reg("cappa", 1.0); unisci("cappa", "manico")
    J = top + np.array([0, 0, 0.03])                                  # giunto: dove si incrociano i due anelli
    bma = anello_toro(0.018, 0.0035, (0, 0, 0), "y", 24, 8)
    for v in bma.verts: v.co = tuple(np.array(v.co) + J - [0, 0, 0.01])     # già al suo posto: la posa del gruppo la sostituisce
    pezzo("anello_cappa", bma, 0.0009, 0, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["cuoio"], posa=mondo); _reg("anello_cappa", 1.0); unisci("anello_cappa", "cappa")
    dv = np.array([math.sin(phi), 0.0, math.cos(phi)])                # direzione della vetta dal giunto
    off = np.array([0.0, 0.0, 0.0]) if abs(math.cos(phi)) < 0.9 else np.array([(r0 + rs + 0.006) * (1 if math.cos(phi) < 0 else 0), 0, 0])
    s0 = J + dv * 0.035 + off; s1 = s0 + dv * Ls
    Ps = fitto(np.array([s0, s1]), 0.008)
    legno_p("vetta", tubo(Ps, np.interp(np.linspace(0, 1, len(Ps)), [0, 0.1, 0.9, 1], [rs * 0.85, rs, rs * 1.03, rs * 0.96]), 12), 2 if abs(dv[2]) > 0.7 else 0, vox=0.0017,
            tinta=lin((0.6, 0.5, 0.38)), locale=lambda Q, N: Q - N * (0.0015 * smooth(0.5, 0.8, rumore(Q, 18, 2, 2173)))[:, None] * 0 + N * (0.0004 * rumore(Q, 45, 2, 2175))[:, None],
            extra=lambda Q, N, c: mescola(c, smooth(0.6, 0.85, rumore(Q, 25, 2, 2177)), COL["sporco"], 0.35), peso=0.9)
    nb = 0.04; Pb = fitto(np.array([s0 - dv * 0.004, s0 + dv * nb]), 0.004)
    pezzo("ghiera_vetta", tubo(Pb, rs * 0.85 + 0.003, 16), 0.0009, 0, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["cuoio_scuro"], posa=mondo); _reg("ghiera_vetta", 1.0)
    unisci("ghiera_vetta", "vetta")
    e2 = s0 - dv * 0.012
    asse2 = "x" if abs(dv[2]) > 0.7 else "z"
    bmv = anello_toro(0.016, 0.0035, (0, 0, 0), asse2, 24, 8)
    for v in bmv.verts: v.co = tuple(np.array(v.co) + e2)
    pezzo("anello_vetta", bmv, 0.0009, 0, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["cuoio"], posa=mondo); _reg("anello_vetta", 1.0)
    unisci("anello_vetta", "ghiera_vetta", "anello_cappa")
    LAMA.update({"parti": ["vetta"], "O": s0, "u": dv, "lungo": Ls, "largo": rs * 2, "n": np.array([0, 1.0, 0])})
    return {"manico": "manico", "asse": (0.0, Lh), "r": r0, "testa_su": True, "lavoro": ["vetta"]}

def u_roncola(g):
    """Roncola: lama di schiena dritta che finisce a becco ricurvo (filo dentro il becco), codolo nel manico con la
    ghiera, pomo allargato; si appende per il becco."""
    hm = g.uniform(0.12, 0.15); rm = g.uniform(0.016, 0.019); lb = g.uniform(0.2, 0.28); wb = g.uniform(0.045, 0.06)
    zs = np.linspace(0, hm, 16); P = np.c_[np.zeros(16), np.zeros(16), zs]
    asta("manico", P, np.interp(zs, [0, 0.014, 0.035, hm], [rm * 1.35, rm * 1.25, rm, rm * 0.95]), prese=[(0.01, hm)], nodi=0, corteccia=False, faccette=0 if FIN != "grezza" else 8)
    if INN == "a_codolo": ghiera("ghiera", hm - 0.008, rm * 0.95, 0.02, ["manico"]); base_ = "ghiera"
    else:
        bm = girato([(hm - 0.05, rm * 0.95 + 0.0018), (hm, rm * 0.95 + 0.0032), (hm + 0.012, 0.008), (hm + 0.014, 1e-6)], 18)
        ferro("gorbia", bm, 0.0008); unisci("gorbia", "manico"); base_ = "gorbia"
    n = 70; t = np.linspace(0, 1, n); z0 = hm + 0.004
    # spina (dietro, +X): dritta poi gira in avanti sopra il becco; filo (davanti, -X): dritto poi rientra nel becco
    S = np.c_[0.006 + 0.0 * t - 0.05 * smooth(0.75, 1.0, t) ** 1.5, np.zeros(n), z0 + lb * t + 0.012 * smooth(0.8, 1.0, t)]
    hook = smooth(0.7, 1.0, t)
    F = np.c_[-wb * np.interp(t, [0, 0.1, 0.7, 1], [0.45, 0.85, 1.0, 1.25]) + 0.03 * hook ** 2, np.zeros(n), z0 + lb * t - 0.045 * hook ** 1.4]
    F[-1] = S[-1] + np.array([-0.002, 0, -0.002])
    nastro("lama", S, F, np.linspace(0.005, 0.0035, n), 0.0008, [0, 1.0, 0])
    unisci("lama", base_)
    ia = int(np.argmax(F[:, 2] * hook - (1 - hook) * 10)) if True else 0
    k = int(n * 0.9); AGG["punti"] = [F[k] + np.array([0.0, 0, 0.0])]; AGG["parte"] = "lama"
    LAMA.update({"parti": ["lama"], "O": np.array([0, 0, z0]), "u": np.array([0, 0, 1.0]), "lungo": lb, "largo": wb, "n": np.array([0, 1.0, 0])})
    return {"manico": "manico", "asse": (0.0, hm), "r": rm, "testa_su": True, "lavoro": ["lama"]}

def u_mazza_zolle(g):
    """Mazza da zolle: testa di legno a botticella sull'asta (testa in basso, a terra), teste sfibrate dai colpi con le
    spaccature; cerchiata di ferro alle teste se l'orlo è di ferro."""
    L = g.uniform(1.0, 1.2); r0 = g.uniform(0.017, 0.02); lh = g.uniform(0.16, 0.22); rh = g.uniform(0.045, 0.055)
    zc = rh
    prof = [(-lh / 2, rh * 0.9), (-lh / 2 + 0.008, rh * 0.96), (0.0, rh * 1.03), (lh / 2 - 0.008, rh * 0.96), (lh / 2, rh * 0.9), (lh / 2, 1e-6)]
    bm = girato([(-lh / 2, 1e-6)] + profilo_fitto_u(prof[:-1], 18) + [prof[-1]], 36)
    for v in bm.verts:
        x, y, z = v.co; v.co = (z, y, x + zc)
    ar = np.random.default_rng(SEME_P + 2181).uniform(0, 6.28, 4)
    def _lm(Q, N):
        testa = smooth(0.6, 0.9, np.abs(N[:, 0])); r = np.hypot(Q[:, 1], Q[:, 2] - zc)
        Q = Q - N * (testa * 0.002 * (0.5 + 0.5 * rumore(Q, 60, 2, 2183)) * smooth(rh * 0.6, rh, r))[:, None]       # orlo sfibrato
        A = np.arctan2(Q[:, 2] - zc, Q[:, 1])
        for a in ar: Q = Q - N * (testa * 0.004 * smooth(0.0025, 0.0, np.abs(np.angle(np.exp(1j * (A - a)))) * r) * smooth(rh * 0.15, rh * 0.7, r))[:, None]
        return Q + N * (0.0006 * rumore(Q, 35, 2, 2185))[:, None]
    legno_p("testa", bm, 0, vox=0.0018, locale=_lm, tinta=LEGNI["quercia"] if LEG != "faggio" else LEGNI["faggio"],
            extra=lambda Q, N, c: mescola(mescola(c, smooth(0.6, 0.9, np.abs(N[:, 0])), COL["testa"] if "testa" in COL else c * 0.8, 0.6), smooth(0.03, 0.0, Q[:, 2]), TIN["fango"], 0.5), peso=0.8)
    if TESTA == "legno_con_orlo_di_ferro":
        for s in (-1, 1):
            bm = girato([(-0.009, rh * 0.93 + 0.0025), (0.009, rh * 0.93 + 0.0025), (0.009, 1e-6)], 36)
            for v in bm.verts: x, y, z = v.co; v.co = (z + s * (lh / 2 - 0.014), y, x + zc)
            for v in bm.verts: pass
            ferro(f"cerchio_{s + 1}", bm, 0.0008); unisci(f"cerchio_{s + 1}", "testa")
    zs = np.linspace(zc - rh * 0.6, L, 30); bow = (0.008 if MAN == "dritto" else 0.03)
    P = np.c_[bow * np.sin((zs - zs[0]) / L * math.pi), np.zeros(30), zs]
    asta("manico", P, np.interp(zs, [zs[0], zc + rh, L], [r0 * 1.1, r0 * 1.05, r0]), prese=[(L - 0.3, L - 0.02), (L * 0.5, L * 0.7)], nodi=1)
    unisci("manico", "testa"); zeppa_cima("cuneo", zc - rh * 0.6 - 0.001 + 0.0, r0 * 1.1, ["manico"]) if False else None
    LAMA.update({"parti": ["testa"], "O": np.array([0, 0, zc]), "u": np.array([1.0, 0, 0]), "lungo": lh, "largo": rh * 2, "n": np.array([0, 1.0, 0])})
    return {"manico": "manico", "asse": (zc, L), "r": r0, "testa_su": False, "lavoro": ["testa"]}

def u_vaglio(g):
    """Vaglio: cerchio di legno piegato (la cucitura sormontata e legata), fondo di strisce di pelle o di giunco
    intrecciate sopra e sotto, tenute da un secondo cerchio dentro. In piedi sul suo orlo, piano XZ."""
    D = g.uniform(0.42, 0.58); R0 = D / 2; hh = g.uniform(0.07, 0.1); t = 0.0055
    zc = R0 + t
    def anello(nome, r_in, r_out, y0, y1, tinta, segm=96, sormonto=None):
        bm = bmesh.new(); an = []
        for i in range(segm):
            a = 2 * math.pi * i / segm
            ring = [(r_in, y0), (r_out, y0), (r_out, y1), (r_in, y1)]
            an.append([bm.verts.new((rr * math.cos(a), yy, zc + rr * math.sin(a))) for rr, yy in ring])
        for i in range(segm):
            A, B = an[i], an[(i + 1) % segm]
            for j in range(4): bm.faces.new((A[j], A[(j + 1) % 4], B[(j + 1) % 4], B[j]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        legno_p(nome, bm, 0, vox=0.0012, tinta=tinta,
                extra=lambda Q, N, c: c * (0.9 + 0.1 * np.sin(np.arctan2(Q[:, 2] - zc, Q[:, 0]) * 140 + 3 * rumore(Q, 20, 2, 2191)))[:, None])
    anello("cerchio", R0, R0 + t, -hh / 2, hh / 2, LEGNI[LEG] * 1.02)
    anello("cerchio_dentro", R0 - t * 0.9, R0 - 0.0002, hh / 2 - 0.03, hh / 2, LEGNI[LEG] * 0.95, segm=96)
    unisci("cerchio_dentro", "cerchio")
    # sormonto della cucitura con la legatura di giunco (in alto a destra)
    a0 = math.radians(g.uniform(20, 70)); aa = np.linspace(a0, a0 + 0.35, 20)
    Pq = []
    for k in range(5):
        a = a0 + 0.06 + k * 0.05
        for u in np.linspace(0, 2 * math.pi, 18):
            rr = R0 + t / 2 + (t / 2 + 0.0025) * math.cos(u); yy = (hh / 2 + 0.0025) * math.sin(u) * 0.95
            Pq.append((rr * math.cos(a + 0.003 * u), yy, zc + rr * math.sin(a + 0.003 * u)))
    pezzo("legatura", tubo(np.array(Pq), 0.0017, 6), 0.0006, 0, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["stoppia"] if "stoppia" in TIN else TIN["paglia"], posa=mondo); _reg("legatura", 0.6)
    unisci("legatura", "cerchio")
    # fondo intrecciato: strisce in X e in Z, sopra e sotto a scacchi
    yb = hh / 2 - 0.028; wl = g.uniform(0.006, 0.009); pas = wl + g.uniform(0.004, 0.007)
    tinta_f = TIN["cuoio"] * 1.25 if g.random() < 0.5 else TIN["paglia_scura"]
    strisce = []
    for d_ in (0, 1):
        for k, c_ in enumerate(np.arange(-R0 + pas, R0 - pas * 0.5, pas)):
            h = math.sqrt(max(R0 ** 2 - c_ ** 2, 0)) - 0.001
            s = np.arange(-h, h + 1e-6, 0.003)
            ph = (k % 2) * math.pi
            off = 0.0014 * np.cos(s / pas * math.pi + ph) * (1 if d_ == 0 else -1)
            pts = np.c_[s, yb + off, zc + np.full(len(s), c_)] if d_ == 0 else np.c_[np.full(len(s), c_), yb + off, zc + s]
            strisce.append(piatto(pts, wl, 0.0011, su=[0, 0, 1.0] if d_ == 0 else [1.0, 0, 0]))
    tot = bmesh.new(); me_ = bpy.data.meshes.new("tmp_fondo")
    for b in strisce: b.to_mesh(me_); b.free(); tot.from_mesh(me_)
    bpy.data.meshes.remove(me_)
    pezzo("fondo", tot, 0.0009, 0, smusso=0.0, spigoli=0.0, materia="oggetto", colore=tinta_f, posa=mondo, foglio=None,
          extra=lambda Q, N, c: c * (0.85 + 0.15 * rumore(Q, 150, 2, 2193))[:, None]); _reg("fondo", 0.8)
    unisci("fondo", "cerchio_dentro", "cerchio")
    AGG["punti"] = [np.array([0.0, 0.0, zc + R0 - 0.0005])]; AGG["parte"] = "cerchio"
    LAMA.update({"parti": ["fondo"], "O": np.array([0, yb, zc]), "u": np.array([1.0, 0, 0]), "lungo": D, "largo": D, "n": np.array([0, 1.0, 0])})
    return {"manico": None, "asse": None, "r": t, "testa_su": True, "lavoro": ["fondo"], "piano_n": np.array([0, 1.0, 0])}

COSTRUTTORI = {"zappa": u_zappa, "vanga_di_legno_ferrata": u_vanga_legno, "vanga_tutta_ferro": u_vanga_ferro, "falcetto": u_falcetto,
               "falce_fienaia": u_falce, "forcone_di_legno": u_forcone, "forca_di_ferro": u_forca_ferro, "rastrello_di_legno": u_rastrello,
               "correggiato": u_correggiato, "roncola": u_roncola, "mazza_da_zolle": u_mazza_zolle, "vaglio_o_ventilabro": u_vaglio}
LAMA = {}; AGG = {}; DENTI_L = []; PIEGA_FLAGELLO = math.pi

# ================================================================ nomi con prefisso (l'attrezzo principale e i compagni)
PREF = ""
def pezzo(nome, *a, **k): return legno.pezzo(PREF + nome, *a, **k)
def unisci(parte, *altre): legno.unisci(PREF + parte, *[PREF + x for x in altre])
def _reg(nome, peso): GRUPPO["parti"].append(PREF + nome); GRUPPO["pesi"][PREF + nome] = peso

def rot_x(a): return np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
def rot_z(a): return np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1.0]])
def rot_da_a(a, b):
    """rotazione che porta il versore a sul versore b (Rodrigues)"""
    a, b = unit(a), unit(b); v = np.cross(a, b); c = float(a @ b)
    if c < -0.999999: q = unit(np.cross(a, [1, 0, 0]) if abs(a[0]) < 0.9 else np.cross(a, [0, 1, 0])); return 2 * np.outer(q, q) - np.eye(3)
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3) + K + K @ K / (1 + c)

def parti_gruppo(n0):
    out = []
    for L_ in legno.LAVORI[n0:]:
        o = L_["o"]
        if len(o.data.vertices): out.append((o.name, np.array([v.co for v in o.data.vertices]), GRUPPO["pesi"].get(o.name, 0.7), L_))
    return out

def baricentro(PG):
    W = sum(len(V) * p for _, V, p, _ in PG); return sum(V.sum(0) * p for _, V, p, _ in PG) / W

TUTTI_W = []
def posa_gruppo(PG, Rm, t):
    for _, _, _, L_ in PG: L_["posa"] = (lambda P, Rm=Rm, t=t: mondo(P @ Rm.T + t))
    W = [(n, V @ Rm.T + t) for n, V, _, _ in PG]; TUTTI_W.append(np.vstack([V for _, V in W])); return W

def asse_manico(PG, nome, z):
    V = next(V for n, V, _, _ in PG if n == nome); sel = np.abs(V[:, 2] - z) < 0.02
    return V[sel].mean(0) if sel.any() else np.array([0, 0, z])

YW = 0.45                                                  # muro dietro (per appoggiato e appeso)
PIOLI = []                                                 # (nome, x, z, y_fine, parti che ci poggiano)
CONT_P = []; CONT_M = []                                   # impronte da fare a terra e al muro

def metti_appoggiato(PG, xc, lean):
    Rm = rot_x(-math.radians(lean)); W = [V @ Rm.T for _, V, _, _ in PG]; A = np.vstack(W)
    t = np.array([xc - A[:, 0].mean(), YW - 0.0006 - A[:, 1].max(), -A[:, 2].min() - 0.0004])
    WP = posa_gruppo(PG, Rm, t)
    piede = [n for n, V in WP if V[:, 2].min() < 0.004]; muro_ = [n for n, V in WP if V[:, 1].max() > YW - 0.004]
    Vp = np.vstack([V[V[:, 2] < 0.004] for n, V in WP if n in piede]); Vm = np.vstack([V[V[:, 1] > YW - 0.004] for n, V in WP if n in muro_])
    CONT_P.append((Vp, piede)); CONT_M.append((Vm, muro_))
    return Rm, t

def metti_appeso(PG, info, xc, zp, rp=0.011):
    C = baricentro(PG); n = info.get("piano_n", np.array([0, 1.0, 0]))
    if AGG.get("punti") and len(AGG["punti"]) == 1:           # appeso per un punto (becco, mezzaluna, orlo del cerchio)
        A0 = AGG["punti"][0]; Zw = unit(A0 - C); Yw = unit(n - (n @ Zw) * Zw); Xw = np.cross(Yw, Zw); Rm = np.array([Xw, Yw, Zw])
        W = np.vstack([V @ Rm.T for _, V, _, _ in PG]); a = Rm @ A0
        t = np.array([xc - a[0], 0.0, zp + rp - 0.0012 - a[2]]); t[1] = (YW - 0.005) - W[:, 1].max()
        WP = posa_gruppo(PG, Rm, t); aw = Rm @ A0 + t
        PIOLI.append(("piolo_1", aw[0], zp, aw[1] - 0.035, [PREF + AGG["parte"]]))
    else:
        z0, z1 = info["asse"]; Lm = z1 - z0
        A0 = asse_manico(PG, PREF + info["manico"], z0 + Lm * 0.3); A1 = asse_manico(PG, PREF + info["manico"], z0 + Lm * 0.72)
        Xw = unit(A1 - A0); Yw = unit(n - (n @ Xw) * Xw); Zw = np.cross(Xw, Yw); Rm = np.array([Xw, Yw, Zw])
        if (Rm @ (C - A0))[2] > 0: Rm = np.diag([1.0, -1.0, -1.0]) @ Rm        # il baricentro sta sotto i pioli
        W = np.vstack([V @ Rm.T for _, V, _, _ in PG]); a0, a1 = Rm @ A0, Rm @ A1
        t = np.array([xc - (a0[0] + a1[0]) / 2, 0.0, zp + rp + info["r"] - 0.0015 - a0[2]]); t[1] = (YW - 0.005) - W[:, 1].max()
        WP = posa_gruppo(PG, Rm, t)
        for k, a in enumerate((a0 + t, a1 + t)):
            PIOLI.append((f"piolo_{k + 1}", a[0], zp, a[1] - info["r"] - 0.03, [PREF + info["manico"]]))
    return Rm, t

def metti_coricato(PG, xc, yc, yaw, allinea=None):
    """sul fianco su cui sta fermo (la faccia dell'involucro più vicina al baricentro); allinea = direzione del solco
    o del sentiero (radianti): l'asse lungo dell'attrezzo ci si mette dentro, così non scavalca le creste"""
    C = baricentro(PG); A = np.vstack([V for _, V, _, _ in PG]); H = ConvexHull(A)
    best = None; visti = set()
    for eq in H.equations:
        nn_, d_ = eq[:3], eq[3]; key = tuple(np.round(np.r_[nn_, d_ * 10], 2))
        if key in visti: continue
        visti.add(key); dist = -(nn_ @ C + d_)
        # i punti dell'involucro su quel piano: il baricentro proiettato deve stare nel loro poligono (si regge)
        on = A[H.vertices][np.abs(A[H.vertices] @ nn_ + d_) < 0.002]
        if len(on) < 3: continue
        e1 = unit(np.cross(nn_, [0, 0, 1.0]) if abs(nn_[2]) < 0.9 else np.cross(nn_, [1.0, 0, 0])); e2 = np.cross(nn_, e1)
        Q2 = np.c_[on @ e1, on @ e2]; c2 = np.array([C @ e1, C @ e2])
        try:
            h2 = ConvexHull(Q2)
            if not np.all(h2.equations[:, :2] @ c2 + h2.equations[:, 2] <= -0.003): continue
        except Exception: continue
        if best is None or dist < best[0]: best = (dist, nn_)
    if best is None:
        for eq in H.equations:
            dist = -(eq[:3] @ C + eq[3])
            if best is None or dist < best[0]: best = (dist, eq[:3])
    R0 = rot_da_a(best[1], [0, 0, -1.0])
    if allinea is not None:
        W0 = A @ R0.T; W0 = W0[:, :2] - W0[:, :2].mean(0); ev, evec = np.linalg.eigh(W0.T @ W0); ax = evec[:, -1]
        yaw = allinea - math.atan2(ax[1], ax[0]) + yaw
    Rm = rot_z(yaw) @ R0
    W = np.vstack([V @ Rm.T for _, V, _, _ in PG])
    t = np.array([xc - (W[:, 0].min() + W[:, 0].max()) / 2, yc - (W[:, 1].min() + W[:, 1].max()) / 2, -W[:, 2].min() - 0.0006])
    WP = posa_gruppo(PG, Rm, t)
    giu = [n for n, V in WP if V[:, 2].min() < 0.0035]
    CONT_P.append((np.vstack([V[V[:, 2] < 0.0035] for n, V in WP if n in giu]), giu))
    FOOT.append(np.vstack([V for _, V in WP]))
    return Rm, t

def metti_piantato(PG, info, xc, yc, yaw, fondo):
    capovolgi = info["testa_su"]                     # le forche si piantano coi rebbi in basso; vanga e mazza stanno già così
    R0 = rot_x(math.pi) if capovolgi else np.eye(3)
    Rm = rot_z(yaw) @ rot_x(math.radians(RR.uniform(4, 10))) @ R0
    W = np.vstack([V @ Rm.T for _, V, _, _ in PG])
    t = np.array([xc - W[:, 0].mean(), yc - W[:, 1].mean(), -W[:, 2].min() - fondo])
    WP = posa_gruppo(PG, Rm, t)
    dentro = [n for n, V in WP if V[:, 2].min() < 0.0 < V[:, 2].max()]
    sez = np.vstack([V[np.abs(V[:, 2]) < 0.015] for n, V in WP if n in dentro])
    CONT_P.append((sez, dentro)); FOOT.append(np.vstack([V for _, V in WP]))
    MUCCHI.append(sez)
    return Rm, t

FOOT = []; MUCCHI = []

# ---------------------------------------------------------------- addosso: terra, paglia, cote (dopo la posa: si sa dov'è il basso)
def terra_addosso(prefisso, Rm, t):
    """terra o fango attaccati alla parte che lavora: zolline sulle facce vicino al filo, velo di fango che si asciuga
    con l'orlo netto (non a chiazze)."""
    g = np.random.default_rng(SEME_P + 2301 + len(prefisso)); O, u, n_ = LAMA["O"], unit(LAMA["u"]), unit(LAMA["n"])
    lav = [prefisso + p for p in LAMA["parti"]]; lumps = []
    for _, V, _, L_ in parti_gruppo(GRUPPO["n0"]):
        if L_["o"].name not in lav: continue
        uu = (V - O) @ u; sel = V[uu > np.quantile(uu, 0.55)] if len(V) > 20 else V
        for k in range(int(g.integers(5, 11))):
            p = sel[int(g.integers(len(sel)))]; r = g.uniform(0.006, 0.016)
            bm = cumulo(0, 0, -r * 0.35, r * 2, r * 1.6, r * 0.9, esp=2.2)
            Rl = rot_da_a([0, 0, 1.0], n_ if g.random() < 0.5 else -n_)
            for v in bm.verts: v.co = tuple(Rl @ np.array(v.co) + p)
            lumps.append(bm)
        break
    if lumps:
        legno.pezzo(prefisso + "terra_attaccata", sc_unisci_bm(lumps), 0.0012, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["fango"],
                    posa=lambda P: mondo(P @ Rm.T + t), locale=lambda Q, N: Q + N * (0.0012 * rumore(Q, 60, 2, 2303))[:, None],
                    extra=lambda Q, N, c: c * (0.8 + 0.25 * smooth(0.3, 0.8, rumore(Q, 90, 2, 2305)))[:, None])
        legno.unisci(prefisso + "terra_attaccata", lav[0])

def paglia_addosso(prefisso, Rm, t):
    """fili di paglia o fieno impigliati fra i denti (stesi a cavallo dei rebbi), pendenti verso il basso vero"""
    g = np.random.default_rng(SEME_P + 2311 + len(prefisso)); giu = Rm.T @ np.array([0, 0, -1.0]); fili = []
    PGd = {n: V for n, V, _, _ in parti_gruppo(GRUPPO["n0"])}
    D = []
    for n, p in DENTI_L:                    # il punto vero sul dente più vicino a quello indicato dal costruttore
        V = PGd.get(prefisso + n)
        if V is not None and len(V): D.append((n, V[int(np.argmin(np.linalg.norm(V - p, axis=1)))]))
    if len(D) < 2: return
    usati = set()
    for k in range(int(g.integers(5, 12))):
        i = int(g.integers(len(D) - 1)); a, b = D[i][1], D[i + 1][1]; usati.add(D[i][0])
        # il filo è a cavallo del dente: passa sul suo fianco (punto vero) e pende dai due lati verso il basso vero
        Lf = g.uniform(0.08, 0.25); d = unit(b - a + g.normal(0, 1, 3) * 0.01); d = unit(d - (d @ giu) * giu)
        s_ = np.linspace(-Lf * 0.35, Lf * 0.65, 26); pend = np.where(s_ < 0, (s_ / (Lf * 0.35)) ** 2, (s_ / (Lf * 0.65)) ** 2)
        pts = a + np.outer(s_, d) + np.outer(pend, giu * Lf * 0.3) - giu * 0.0006
        fili.append(tubo(pts, 0.0011, 5))
    legno.pezzo(prefisso + "paglia_impigliata", sc_unisci_bm(fili), 0.0006, 0, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["paglia"] if USO != "campo" else TIN["fieno_secco"],
                posa=lambda P: mondo(P @ Rm.T + t), extra=lambda Q, N, c: c * (0.8 + 0.3 * rumore(Q, 80, 3, 2313))[:, None])
    legno.unisci(prefisso + "paglia_impigliata", *[prefisso + n for n in sorted(usati)])

def cote_appesa(prefisso, info, Rm, t):
    """corno con la cote dentro, appeso con lo spago legato sotto la maniglia alta"""
    giu = Rm.T @ np.array([0, 0, -1.0]); z = info.get("lega_z", info["asse"][1] * 0.7)
    PG = parti_gruppo(GRUPPO["n0"]); c0 = asse_manico(PG, prefisso + info["manico"], z); r = info["r"] + 0.0022
    yv = np.array([0, 1.0, 0]); xv = np.array([1.0, 0, 0])
    giri = [c0 + np.array([0, 0, 0.006 * k / 30]) + r * (math.cos(a) * xv + math.sin(a) * yv) for k, a in enumerate(np.linspace(0, 4 * math.pi, 60))]
    gn = unit(giu - (giu @ [0, 0, 1.0]) * np.array([0, 0, 1.0]) * 0) ; p0 = giri[-1]; p1 = p0 + giu * 0.13
    legno.pezzo(prefisso + "spago_cote", tubo(np.r_[np.array(giri), fitto(np.array([p0, p1]), 0.004)], 0.0016, 6), 0.0006, 0, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["corda"], posa=lambda P: mondo(P @ Rm.T + t))
    legno.unisci(prefisso + "spago_cote", prefisso + info["manico"])
    lato = unit(np.cross(giu, [0, 0, 1.0]) if abs(giu[2]) < 0.9 else np.cross(giu, [1.0, 0, 0]))
    tt = np.linspace(0, 1, 30); Pc = p1 + np.outer(tt * 0.2, giu) + np.outer(0.05 * tt ** 2, lato)
    legno.pezzo(prefisso + "corno", tubo(Pc, np.interp(tt, [0, 0.1, 1], [0.024, 0.026, 0.006]), 16), 0.001, 0, smusso=0.0, spigoli=0.0, materia="corno", colore=TIN["corno_scuro"], posa=lambda P: mondo(P @ Rm.T + t),
                extra=lambda Q, N, c: c * (0.75 + 0.35 * (0.5 + 0.5 * np.sin(((Q - p1) @ giu) * 260)))[:, None])
    legno.unisci(prefisso + "corno", prefisso + "spago_cote")
    bm = prisma([(-0.012, -0.006), (0.012, -0.006), (0.012, 0.006), (-0.012, 0.006)], -0.05, 0.03)
    Rl = rot_da_a([0, 0, 1.0], -giu)
    for v in bm.verts: v.co = tuple(Rl @ np.array(v.co) + p1 + giu * 0.03)
    legno.pezzo(prefisso + "cote", bm, 0.001, 2, smusso=0.003, spigoli=0.001, materia="oggetto", colore=lin((0.55, 0.52, 0.47)), posa=lambda P: mondo(P @ Rm.T + t),
                extra=lambda Q, N, c: c * (0.85 + 0.15 * rumore(Q, 120, 2, 2321))[:, None])
    legno.unisci(prefisso + "cote", prefisso + "corno")

# ================================================================ rimessa ad assi (appoggiato e appeso)
def colore_asse_fn(bordi, toni):
    """assi di abete o di quercia ingrigite: tono per asse, fibra lungo Z, nodi a occhio, piede più scuro e muschiato,
    schizzi di fango fini (puntini, non chiazze) nei primi 30 cm"""
    def f(P, N, c):
        i = np.clip(np.searchsorted(bordi, P[:, 0]) - 1, 0, len(toni) - 1); c = toni[i].copy(); z = P[:, 2]
        Q = P * [1.0, 1.0, 0.04]
        c = c * (0.86 + 0.14 * smooth(0.2, 0.8, rumore(Q + i[:, None] * 3.1, 90, 2, 2401)))[:, None]          # fibra
        c = c * (1 - 0.21 * smooth(0.55, 0.85, rumore(P * [1.0, 1.0, 0.025], 160, 4, 2403)))[:, None]            # venature: righe scure lunghe lungo la fibra
        c = mescola(c, smooth(0.5, 0.9, rumore(P * [1.0, 1.0, 0.06], 35, 3, 2404)) * smooth(0.6, 2.2, z), lin((0.36, 0.35, 0.33)), 0.35)   # colature della pioggia
        z = P[:, 2]
        c = mescola(c, smooth(0.35, 0.02, z) * (0.6 + 0.4 * rumore(P * [1, 1, 0.3], 25, 2, 2405)), lin((0.27, 0.24, 0.2)), 0.6)
        c = mescola(c, smooth(0.09, 0.0, z) * smooth(0.45, 0.6, rumore(P, 60, 2, 2407)), TIN["muschio"], 0.55)
        c = mescola(c, smooth(0.3, 0.05, z) * smooth(0.72, 0.8, rumore(P, 140, 1, 2409)), TIN["fango"], 0.7)
        for (kx, kz, ra, rb) in NODI_ASSI:                                                                  # nodi: anelli scuri
            d = np.hypot((P[:, 0] - kx) / ra, (P[:, 2] - kz) / rb)
            c = mescola(c, smooth(1.0, 0.55, d), lin((0.22, 0.16, 0.11)), 0.75)
            c = mescola(c, smooth(0.25, 0.0, np.abs(d - 1.35)) * smooth(2.2, 1.0, d), lin((0.3, 0.23, 0.16)), 0.35)
        return c
    return f

NODI_ASSI = []; ASSI = []
def rimessa(x0, x1, z1, g):
    """parete di assi verticali inchiodate su due traverse (dietro): fessure scure fra le assi, chiodi in fila
    all'altezza delle traverse, un'asse più corta rattoppata in basso ogni tanto"""
    global YW
    SC["YW"] = YW
    bordi = [x0]; x = x0
    while x < x1 - 0.05:
        x += g.uniform(0.16, 0.3); bordi.append(min(x, x1))
    bordi = np.array(bordi)
    toni = np.array([mescola(TIN["asse_rimessa"][None], np.ones(1), TIN["asse_rimessa_grigia"], g.uniform(0.3, 0.9))[0] * g.uniform(0.85, 1.08) for _ in range(len(bordi) - 1)])
    for k in range(len(bordi) - 1):
        for _ in range(int(g.integers(0, 3))):
            NODI_ASSI.append((g.uniform(bordi[k] + 0.04, bordi[k + 1] - 0.04), g.uniform(0.2, z1 - 0.1), g.uniform(0.008, 0.018), g.uniform(0.012, 0.03)))
    col = colore_asse_fn(bordi, toni); zt = (0.35 + g.uniform(-0.05, 0.05), z1 - 0.3)
    # fondo scuro dietro le fessure (l'interno della rimessa)
    pezzo("muro", scatola(x0, x1, YW + 0.026, YW + 0.06, 0.0, z1), 0.004, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=lin((0.05, 0.045, 0.04)), posa=mondo)
    sc_impronta_pav("impronta_rimessa", (x0 + x1) / 2, YW - 0.008, (x1 - x0) / 2, 0.008)
    for k in range(len(bordi) - 1):
        a, b = bordi[k] + 0.003, bordi[k + 1] - 0.003 - g.uniform(0, 0.006)
        th = 0.0295; top = z1 - g.uniform(0, 0.03)
        bm = scatola(a, b, YW, YW + th, -0.01, top)
        # testa dell'asse marcita o scheggiata in basso: qualche asse finisce storta (taglio a mano)
        loc = (lambda Q, N, a=a, b=b: Q + N * (0.0004 * rumore(Q * [1, 1, 0.03], 160, 4, 2411 + k) + 0.0025 * smooth(0.06, 0.0, Q[:, 2]) * rumore(Q, 40, 3, 2413))[:, None])
        pezzo(f"asse_{k + 1}", bm, 0.003, 2, smusso=0.002, spigoli=0.0, materia="oggetto", colore=toni[k], extra=col, locale=loc, posa=mondo)
        unisci(f"asse_{k + 1}", "impronta_rimessa")
        if k == 0: unisci("muro", "asse_1")
        ASSI.append((f"asse_{k + 1}", a, b))
        # chiodi forgiati sulle traverse: due per asse per traversa, teste quadre ribattute
        for zz in zt:
            for s in (0.3, 0.7):
                cx = a + (b - a) * s + g.normal(0, 0.004); cz = zz + g.normal(0, 0.006); rh = g.uniform(0.005, 0.0075)
                bmn = cumulo(0, 0, 0, rh * 2, rh * 2, rh * 0.8, esp=4.0); Rn = rot_x(math.pi / 2)
                for v in bmn.verts: v.co = tuple(Rn @ np.array(v.co) + np.array([cx, YW + 0.0012, cz]))
                ferro_u(f"chiodo_{k + 1}_{int(zz * 100)}_{int(s * 10)}", bmn, 0.0008, mondo)
                unisci(f"chiodo_{k + 1}_{int(zz * 100)}_{int(s * 10)}", f"asse_{k + 1}")
    SC["colore_muro"] = col; SC["col_muro"] = TIN["asse_rimessa"]
    return bordi

def asse_di(x):
    for n, a, b in ASSI:
        if a <= x <= b: return n, a, b
    return min(ASSI, key=lambda r: min(abs(r[1] - x), abs(r[2] - x)))

def impronta_asse(nome, V, *parti):
    """foglio fitto 0,8 mm davanti all'asse dove l'attrezzo la tocca (il controllo misura da vertice a vertice)"""
    cx = float(np.median(V[:, 0])); n, a, b = asse_di(cx)
    xa, xb = max(V[:, 0].min() - 0.012, a + 0.002), min(V[:, 0].max() + 0.012, b - 0.002)
    if xb - xa < 0.007: xa, xb = cx - 0.004, cx + 0.004
    za, zb = V[:, 2].min() - 0.012, V[:, 2].max() + 0.012
    xs = np.arange(xa, xb + 1e-6, 0.0034); zs = np.arange(za, zb + 1e-6, 0.0034)
    X_, Z_ = np.meshgrid(xs, zs, indexing="ij"); bm = griglia(np.stack([X_, np.full_like(X_, YW - 0.0008), Z_], -1))
    for f in bm.faces:
        if f.normal[1] > 0: f.normal_flip()
    pezzo(nome, bm, 0.004, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=SC["col_muro"], foglio=0.0006, extra=SC["colore_muro"], posa=mondo)
    unisci(nome, n)
    for p in parti: legno.unisci(p, nome)

def impronta_terra(nome, V, *parti):
    cx, cy = (V[:, 0].min() + V[:, 0].max()) / 2, (V[:, 1].min() + V[:, 1].max()) / 2
    rx, ry = (V[:, 0].max() - V[:, 0].min()) / 2 + 0.012, (V[:, 1].max() - V[:, 1].min()) / 2 + 0.012
    SC_IMPR_P.append((nome, cx - rx, cx + rx, cy - ry, cy + ry)); unisci(nome, "pavimento")
    for p in parti: legno.unisci(p, nome)

# ================================================================ rumore a celle (2D, sul piano XY)
# rumore(P, f, 1, s) di legno.py è UNA sola onda piana: sul terreno dà lamiera ondulata e sui colori righe.
# Qui un rumore a valori su una griglia di celle con interpolazione cubica, in [-1, 1].
from scipy.ndimage import map_coordinates
_CELLE = {}
def celle(P, cella, seme, ottave=3):
    P = np.asarray(P, float); acc = np.zeros(len(P)); amp = 1.0; tot = 0.0
    for o in range(ottave):
        c = cella / (2 ** o); k = (seme, o, round(c, 5))
        if k not in _CELLE: _CELLE[k] = np.random.default_rng(seme * 7 + o).uniform(-1, 1, (int(6.0 / c) + 8, int(6.0 / c) + 8))
        G = _CELLE[k]; u = (P[:, 0] + 3.0) / c + 2; v = (P[:, 1] + 3.0) / c + 2
        acc += amp * map_coordinates(G, [u, v], order=3, mode="wrap"); tot += amp; amp *= 0.5
    return np.clip(acc / tot * 1.6, -1, 1)

def zolla_bm(x, y, z, r, g, piatta=0.7):
    """zolla rivoltata: pezzo di terra spaccato, a facce rotte (involucro di punti a caso), non una pallina"""
    n = int(g.integers(9, 15)); D = g.normal(0, 1, (n, 3)); D /= np.linalg.norm(D, axis=1)[:, None]
    D *= g.uniform(0.6, 1.0, (n, 1)); D[:, 0] *= g.uniform(1.0, 1.6); D[:, 2] *= piatta
    a = g.uniform(0, 2 * math.pi); Rz = rot_z(a) @ rot_x(g.normal(0, 0.35))
    P = (D * r) @ Rz.T + [x, y, z]; H = ConvexHull(P); bm = bmesh.new(); V = [bm.verts.new(tuple(p)) for p in P]
    for f in H.simplices:
        try: bm.faces.new([V[i] for i in f])
        except ValueError: pass
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm

def foglia_bm(base, a, L, W, alza, conca, g, ricade=0.0, nu=9, nv=5):
    """foglia a lamina: lunga L, larga W, esce da «base» verso l'angolo a, si alza di «alza» (0 = stesa,
    1 = dritta), conca = quanto si chiude a cucchiaio, ricade = quanto la punta torna giù"""
    u = np.linspace(0, 1, nu)[:, None]; v = np.linspace(-1, 1, nv)[None, :]
    larg = W / 2 * np.sin(np.pi * np.clip(u * 0.92 + 0.08, 0, 1)) ** 0.8
    th = alza * (math.pi / 2) * (1 - u) + (alza - ricade) * (math.pi / 2) * u
    # asse della foglia: s lungo, curva verso l'alto e poi giù
    s = u * L; ds = L / (nu - 1); ang = np.clip(alza * math.pi / 2 - ricade * u * math.pi / 2, -0.3, 1.5)
    x_ = np.cumsum(np.cos(ang) * ds, axis=0) - np.cos(ang[0:1]) * ds; z_ = np.cumsum(np.sin(ang) * ds, axis=0) - np.sin(ang[0:1]) * ds
    lat = v * larg; zc = conca * (v ** 2) * larg * 0.8 + 0.002 * g.normal(0, 1, (nu, nv))
    du = np.array([math.cos(a), math.sin(a)]); dl = np.array([-math.sin(a), math.cos(a)])
    X = base[0] + du[0] * x_ + dl[0] * lat; Y = base[1] + du[1] * x_ + dl[1] * lat; Z = base[2] + z_ + zc
    return griglia(np.stack([X, Y, Z], -1))

# ================================================================ terreno del campo (nel campo)
def terreno(uso, g, X0, X1, Y0, Y1):
    """foglio a quote: solchi d'aratura (campo), aiuole rialzate col sentiero (orto), lettiera (bosco), aia battuta;
    sotto gli attrezzi posati il terreno si spiana (lo schiacciano), così le impronte stanno a filo"""
    passo = 0.012; xs = np.arange(X0, X1 + 1e-6, passo); ys = np.arange(Y0, Y1 + 1e-6, passo)
    X_, Y_ = np.meshgrid(xs, ys, indexing="ij"); P2 = np.stack([X_.ravel(), Y_.ravel()], -1)
    per, ang, fase = TP["per"], TP["ang"], TP["fase"]
    def quota(Q):
        x, y = Q[:, 0], Q[:, 1]; v = -math.sin(ang) * x + math.cos(ang) * y
        P3 = np.c_[x, y, np.zeros(len(x))]
        if uso == "campo":
            s = (v / per + fase) % 1.0; prof = 0.045 * (1 - np.abs(2 * s - 1)) ** 1.6                       # schiena del solco
            return prof + 0.006 * celle(P3, 0.167, 2501) + 0.004 * celle(P3, 0.333, 2503)
        if uso == "orto":
            s = (v / 1.1 + fase) % 1.0; aiuola = smooth(0.05, 0.2, s) * smooth(0.95, 0.8, s)
            return 0.055 * aiuola + 0.008 * aiuola * celle(P3, 0.12, 2505) + 0.003 * celle(P3, 0.3, 2506)
        if uso == "bosco": return 0.02 * celle(P3, 0.500, 2507) + 0.008 * celle(P3, 0.200, 2509)
        return 0.004 * celle(P3, 0.250, 2511)
    Z = quota(P2)
    if FOOT:                                                     # spianato sotto gli attrezzi
        A = np.vstack([F[:, :2] for F in FOOT]); tr = cKDTree(A); d, _ = tr.query(P2, distance_upper_bound=0.2)
        d = np.where(np.isfinite(d), d, 0.2); Z = Z * smooth(0.008, 0.07, d)
    if MUCCHI:                                                   # terra smossa attorno a ciò che è piantato
        for S in MUCCHI:
            c = S.mean(0); d = np.hypot(P2[:, 0] - c[0], P2[:, 1] - c[1]); Z = Z + 0.03 * smooth(0.16, 0.03, d) * smooth(0.0, 0.03, d)
    bm = griglia(np.stack([X_, Y_, Z.reshape(X_.shape)], -1))
    for f in bm.faces:
        if f.normal[2] < 0: f.normal_flip()
    def col(P, N, c):
        z = P[:, 2]; P3 = P * [1, 1, 0]
        if uso == "campo":
            c = mescola(c, smooth(0.015, 0.04, z) * (0.6 + 0.4 * celle(P3, 0.200, 2521)), TIN["terra_arata_secca"], 0.7)   # creste asciutte
            c = mescola(c, smooth(0.012, 0.0, z), TIN["terra_arata"] * 0.8, 0.6)                                          # fondo del solco umido
        elif uso == "orto":
            c = mescola(c, smooth(0.02, 0.0, z), lin((0.3, 0.24, 0.18)), 0.6)                                               # il sentiero battuto
        elif uso == "bosco":
            c = mescola(c, smooth(0.3, 0.7, celle(P3, 0.250, 2523)), TIN["foglia_secca_scura"], 0.55)
        else:
            c = mescola(c, smooth(0.3, 0.8, celle(P3, 0.333, 2525)), TER_B[min(2, len(TER_B) - 1)], 0.35)
        return c * (0.92 + 0.08 * smooth(0.2, 0.8, celle(P3, 0.167, 2527)))[:, None]
    base = {"campo": TIN["terra_arata"], "orto": TIN["terra_orto"], "bosco": lin((0.17, 0.13, 0.09)), "fienile_o_aia": TER_B[1] if len(TER_B) > 1 else TER_B[0]}[uso]
    pezzo("pavimento", bm, 0.004, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=base, foglio=0.012, extra=col, posa=mondo)
    SC["col_pav"] = base; SC["colore_pav"] = col
    return quota

def sopra_terreno(uso, g, quota, X0, X1, Y0, Y1, n_fatti):
    """zolle (campo), stoppie in file, erbacce (orto), foglie secche (bosco), paglia sparsa (aia)."""
    X0, X1, Y0, Y1 = X0 + 0.05, X1 - 0.05, Y0 + 0.05, Y1 - 0.05      # niente che penzoli fuori dall'orlo del terreno
    cose = []; stop = []; T = cKDTree(np.vstack([F[:, :2] for F in FOOT])) if FOOT else None
    def libero(x, y, r):
        if T is None: return True
        d, _ = T.query([x, y]); return d > r + 0.02
    def qz(x, y): return float(quota(np.array([[x, y]]))[0])
    if uso == "campo":
        for _ in range(int(g.integers(160, 260))):                                                  # zolle rivoltate
            x, y = g.uniform(X0, X1), g.uniform(Y0, Y1); r = g.uniform(0.015, 0.05)
            if not libero(x, y, r): continue
            cose.append(zolla_bm(x, y, qz(x, y) + r * 0.15, r, g))
        if g.random() < 0.5:                                                                        # stoppie del raccolto mietuto
            for _ in range(int(g.integers(500, 900))):
                x, y = g.uniform(X0, X1), g.uniform(Y0, Y1)
                if not libero(x, y, 0.01): continue
                h = g.uniform(0.05, 0.14); z0 = qz(x, y) - 0.004; tl = g.normal(0, 0.15, 2) * h
                stop.append(tubo(np.array([[x, y, z0], [x + tl[0] * 0.5, y + tl[1] * 0.5, z0 + h * 0.5], [x + tl[0], y + tl[1], z0 + h]]), 0.0013, 5))
            difetto("terreno", "campo mietuto: stoppie in piedi fra le zolle", "uso della scheda: campo")
        else: difetto("terreno", "campo arato: solchi e zolle rivoltate", "uso della scheda: campo")
        tinta = TIN["terra_arata"]
    elif uso == "orto":
        for _ in range(int(g.integers(30, 60))):                                                    # cespi d'erbaccia: foglie a lancia
            x, y = g.uniform(X0, X1), g.uniform(Y0, Y1)
            if not libero(x, y, 0.05): continue
            z0 = qz(x, y) - 0.003
            for k in range(int(g.integers(4, 9))):
                a = g.uniform(0, 2 * math.pi); L_ = g.uniform(0.04, 0.1); t_ = np.linspace(0, 1, 6)
                pts = np.c_[x + np.cos(a) * L_ * t_, y + np.sin(a) * L_ * t_, z0 + L_ * 0.8 * np.sin(t_ * 2.2) * 0.6]
                cose.append(piatto(pts, 0.008, 0.0008, su=(0, 0, 1.0)))
        # file di ortaggi sulle aiuole (una coltura per aiuola): cavoli a rosetta col cuore chiuso, bietole a foglie
        # dritte, porri a ventaglio; passo regolare, qualche buco e qualche foglia mangiata o ingiallita
        a_ = TP["ang"]; du = np.array([math.cos(a_), math.sin(a_)]); dv = np.array([-math.sin(a_), math.cos(a_)]); verdi = []; cuori = []
        for kb in range(-3, 4):
            vb = (round(TP["fase"]) + kb - TP["fase"] + 0.5) * 1.1; coltura = ["cavolo", "bietola", "porro"][int(g.integers(3))]
            file_ = (-0.2, 0.2) if coltura != "porro" else (-0.25, -0.08, 0.08, 0.25)
            for fila in file_:
                passo_ = {"cavolo": g.uniform(0.32, 0.4), "bietola": g.uniform(0.22, 0.28), "porro": g.uniform(0.1, 0.14)}[coltura]; u0 = g.uniform(0, passo_)
                for uu in np.arange(-1.6 + u0, 1.6, passo_):
                    c2 = du * (uu + g.normal(0, 0.015)) + dv * (vb + fila + g.normal(0, 0.012)); x, y = c2
                    if not (X0 + 0.1 < x < X1 - 0.1 and Y0 + 0.1 < y < Y1 - 0.1) or not libero(x, y, 0.14) or g.random() < 0.08: continue
                    z0 = qz(x, y) - 0.003; gr = g.uniform(0.7, 1.15); b0 = np.array([x, y, z0]); a0 = g.uniform(0, 2 * math.pi)
                    if coltura == "cavolo":
                        nf = int(g.integers(9, 14))
                        for kf in range(nf):
                            q = kf / nf; L_ = (0.16 - 0.07 * q) * gr; W_ = L_ * 0.85
                            verdi.append(foglia_bm(b0 + [0, 0, 0.01 * q], a0 + kf * 2.4, L_, W_, 0.25 + 0.6 * q, 0.5 + 0.3 * q, g, ricade=0.35 * (1 - q)))
                        rc = 0.045 * gr; cuori.append(cumulo(x, y, z0 + 0.02, rc * 2, rc * 2, rc * 1.6, esp=2.0))
                    elif coltura == "bietola":
                        for kf in range(int(g.integers(5, 9))):
                            L_ = g.uniform(0.18, 0.28) * gr; verdi.append(foglia_bm(b0, a0 + kf * 2.4, L_, L_ * 0.45, g.uniform(0.6, 0.85), 0.35, g, ricade=g.uniform(0.1, 0.4)))
                    else:
                        for kf in range(int(g.integers(4, 7))):
                            L_ = g.uniform(0.18, 0.3) * gr; verdi.append(foglia_bm(b0 + [0, 0, 0.02 * kf], a0 + (kf % 2) * math.pi + g.normal(0, 0.15), L_, 0.022, g.uniform(0.75, 0.92), 0.6, g, ricade=g.uniform(0.2, 0.6), nv=3))
        if verdi:
            pezzo("ortaggi", sc_unisci_bm(verdi), 0.0012, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=lin((0.26, 0.4, 0.17)), posa=mondo, foglio=0.0012,
                  extra=lambda Q, N, c: mescola(mescola(c * (0.78 + 0.3 * smooth(-0.6, 0.8, rumore(Q, 45, 4, 2543)))[:, None], smooth(0.0, 0.15, Q[:, 2]), lin((0.42, 0.55, 0.3)), 0.35),
                                                smooth(0.72, 0.9, rumore(Q, 18, 4, 2545)), lin((0.55, 0.5, 0.22)), 0.7))
            unisci("ortaggi", "pavimento")
        if cuori:
            pezzo("ortaggi_cuori", sc_unisci_bm(cuori), 0.002, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=lin((0.5, 0.62, 0.36)), posa=mondo,
                  locale=lambda Q, N: Q + N * (0.003 * np.abs(rumore(Q, 60, 4, 2547)))[:, None], extra=lambda Q, N, c: c * (0.85 + 0.2 * rumore(Q, 80, 3, 2549))[:, None])
            unisci("ortaggi_cuori", "ortaggi")
        for _ in range(int(g.integers(60, 120))):
            x, y = g.uniform(X0, X1), g.uniform(Y0, Y1); r = g.uniform(0.01, 0.025)
            if libero(x, y, r): cose.append(zolla_bm(x, y, qz(x, y) + r * 0.1, r, g, 0.55))
        difetto("terreno", "orto: aiuole rialzate col sentiero battuto, zollette e qualche erbaccia", "uso della scheda: orto")
        tinta = TIN["terra_orto"]
    elif uso == "bosco":
        for _ in range(int(g.integers(1800, 2600))):                                                # foglie secche: lamine accartocciate, a strati
            x, y = g.uniform(X0, X1), g.uniform(Y0, Y1)
            if not libero(x, y, 0.015): continue
            L_ = g.uniform(0.035, 0.08); z0 = qz(x, y) + 0.0012 + g.uniform(0, 0.004)
            cose.append(foglia_bm(np.array([x, y, z0]), g.uniform(0, 2 * math.pi), L_, L_ * g.uniform(0.45, 0.7), g.uniform(-0.02, 0.08), g.uniform(-0.6, 0.9), g, ricade=g.uniform(-0.1, 0.1), nu=6, nv=4))
        for _ in range(int(g.integers(6, 14))):                                                     # rametti caduti
            x, y = g.uniform(X0, X1), g.uniform(Y0, Y1); a = g.uniform(0, math.pi); L_ = g.uniform(0.15, 0.5)
            if not libero(x, y, L_ / 2): continue
            p0 = np.array([x, y, qz(x, y) + 0.002]); d = np.array([math.cos(a), math.sin(a), 0])
            cose.append(tubo(np.array([p0 - d * L_ / 2, p0, p0 + d * L_ / 2 + [0, 0, 0.004]]), g.uniform(0.004, 0.009), 7))
        difetto("terreno", "bosco: lettiera di foglie secche e rametti", "uso della scheda: bosco")
        tinta = TIN["foglia_secca"]
    else:
        for _ in range(int(g.integers(400, 700))):                                                  # paglia sparsa sull'aia
            x, y = g.uniform(X0, X1), g.uniform(Y0, Y1)
            if not libero(x, y, 0.02): continue
            a = g.uniform(0, math.pi); L_ = g.uniform(0.06, 0.25); z0 = qz(x, y) + 0.0009; d = np.array([math.cos(a), math.sin(a), 0])
            cose.append(tubo(np.array([[x, y, z0], [x + d[0] * L_ / 2, y + d[1] * L_ / 2, z0 + 0.002], [x + d[0] * L_, y + d[1] * L_, z0]]), 0.0012, 5))
        difetto("terreno", "aia battuta con paglia sparsa", "uso della scheda: fienile o aia")
        tinta = TIN["paglia"]
    if uso in ("campo", "orto"):
        n_b = int((X1 - X0) * (Y1 - Y0) * (900 if uso == "campo" else 1300))
        for _ in range(n_b):
            x, y = g.uniform(X0, X1), g.uniform(Y0, Y1); r = g.uniform(0.004, 0.012)
            if libero(x, y, r): cose.append(zolla_bm(x, y, qz(x, y) + r * 0.05, r, g, 0.6))
    if uso == "bosco":   # muschio a cuscinetti fra le foglie
        pass
    if not cose: return
    tot = sc_unisci_bm(cose)
    def ex(P, N, c):
        if uso == "bosco":   # ogni foglia un colore: gialla, ruggine, bruna, qualcuna grigia e marcita
            t_ = 0.5 + 0.5 * rumore(P, 18, 4, 2531)
            c = mescola(c, smooth(0.55, 0.8, t_), lin((0.62, 0.46, 0.16)), 0.9); c = mescola(c, smooth(0.45, 0.2, t_), TIN["foglia_secca_scura"] * 0.8, 0.9)
            c = mescola(c, smooth(0.8, 0.95, 0.5 + 0.5 * rumore(P, 11, 3, 2532)), lin((0.42, 0.4, 0.34)), 0.6)
            return c * (0.85 + 0.2 * rumore(P, 120, 3, 2533))[:, None]
        return c * (0.85 + 0.2 * celle(P, 0.013, 2535))[:, None]
    pezzo("sopra_terreno", tot, 0.0015, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=tinta, extra=ex, posa=mondo, foglio=0.0008 if uso == "bosco" else None,
          locale=(lambda Q, N: Q + N * (0.002 * rumore(Q, 50, 4, 2539))[:, None]) if uso in ("campo", "orto") else None)
    unisci("sopra_terreno", "pavimento")
    if stop:
        pezzo("stoppie", sc_unisci_bm(stop), 0.0008, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["stoppia"], posa=mondo,
              extra=lambda P, N, c: mescola(c, smooth(0.03, 0.0, P[:, 2]), TIN["paglia_scura"], 0.6) * (0.85 + 0.25 * celle(P, 0.010, 2537))[:, None])
        unisci("stoppie", "pavimento")

def colore_terra_r(P, N, c):
    """terra battuta della rimessa: più scura e umida lungo il piede delle assi (lo sgocciolio del tetto passa sotto),
    calpestata e lucida davanti, sassolini chiari fini"""
    c = c * (0.9 + 0.1 * smooth(0.2, 0.8, celle(P, 0.833, 2621)))[:, None]
    c = mescola(c, smooth(0.3, 0.8, celle(P, 0.200, 2623)), TER_B[min(2, len(TER_B) - 1)], 0.25)
    c = mescola(c, smooth(YW - 0.25, YW, P[:, 1]), lin((0.2, 0.16, 0.12)), 0.45)
    return c

# ================================================================ costruzione: l'attrezzo, la posa, la scena
COMPAGNI_PER_USO = {"campo": ["zappa", "vanga_di_legno_ferrata", "falcetto", "mazza_da_zolle", "forcone_di_legno", "falce_fienaia"],
                    "orto": ["zappa", "vanga_tutta_ferro", "rastrello_di_legno", "vanga_di_legno_ferrata", "falcetto"],
                    "fienile_o_aia": ["forcone_di_legno", "rastrello_di_legno", "correggiato", "vaglio_o_ventilabro", "forca_di_ferro"],
                    "bosco": ["roncola", "falcetto", "zappa", "forca_di_ferro"]}
LEGA_SCELTE = {"zappa": None}

def costruisci_attrezzo(chiave, prefisso, g, piega=None):
    """costruisce un attrezzo nell'orientamento «da appoggiare» e ne dà le parti; testa, innesto e manico propri"""
    global PREF, TESTA, INN, MAN, PIEGA_FLAGELLO
    salva = (TESTA, INN, MAN)
    if prefisso:
        t_, i_, m_ = AMMESSI[chiave]
        TESTA = t_[int(g.integers(len(t_)))]; INN = i_[int(g.integers(len(i_)))] if i_ else ""; MAN = m_[0] if m_ else ""
    PREF = prefisso; LAMA.clear(); AGG.clear(); DENTI_L.clear()
    if piega is not None: PIEGA_FLAGELLO = piega
    nuovo_gruppo(); info = COSTRUTTORI[chiave](g); PG = parti_gruppo(GRUPPO["n0"])
    info["chiave"] = chiave; info["lama"] = dict(LAMA); info["agg"] = dict(AGG); info["denti"] = list(DENTI_L); info["n0"] = GRUPPO["n0"]
    info["testa"], info["innesto"], info["manico_t"] = TESTA, INN, MAN
    if prefisso: TESTA, INN, MAN = salva
    PREF = ""
    return info, PG

gS = np.random.default_rng(SEME_P + 9)
gT0 = np.random.default_rng(SEME_P + 17)
TP = {"per": gT0.uniform(0.55, 0.75), "ang": gT0.uniform(-0.25, 0.25), "fase": gT0.uniform(0, 1)}
def linea_bassa(k, lungo=0.0):
    """punto in fondo al k-esimo solco (campo) o in mezzo al k-esimo sentiero (orto), spostato di «lungo» lungo di esso;
    altrove (bosco, aia) un punto qualunque. Dà (x, y, direzione)"""
    a = TP["ang"]; dv = np.array([-math.sin(a), math.cos(a)]); du = np.array([math.cos(a), math.sin(a)])
    if USO in ("campo", "orto"):
        per = TP["per"] if USO == "campo" else 1.1; k0 = round(TP["fase"])
        v = (k0 + k - TP["fase"]) * per
        if abs(v) > 0.85: v -= math.copysign(per, v) * math.ceil((abs(v) - 0.85) / per)
        p = dv * v + du * lungo; return p[0], p[1], a
    return du[0] * lungo + dv[0] * k * 0.5, du[1] * lungo + dv[1] * k * 0.5, None
NC = int(R.scelta("compagni")); PIANTA = bool(R.scelta("piantato")) and ATT in ("vanga_di_legno_ferrata", "vanga_tutta_ferro", "forcone_di_legno", "forca_di_ferro")
if POS == "nel_campo" and not PIANTA and ATT in ("vanga_di_legno_ferrata", "vanga_tutta_ferro", "forcone_di_legno", "forca_di_ferro"):
    nota("posizione", "posato a terra (si poteva anche piantare)")
piega0 = None
if ATT == "correggiato": piega0 = gS.uniform(2.2, 2.9) if POS == "nel_campo" else math.pi

# ---- l'attrezzo principale
INFO, PG = costruisci_attrezzo(ATT, "", RR, piega0)
PREF = ""
if POS == "appoggiato_al_muro":
    lean = float(R.misura("inclinazione_al_muro")) + gS.normal(0, 1.5)
    if ATT == "vaglio_o_ventilabro": lean = gS.uniform(8, 14)
    Rm, t = metti_appoggiato(PG, 0.0, lean); difetto("posa", f"appoggiato al muro, inclinato {lean:.0f}°", "misura: inclinazione al muro")
elif POS == "appeso_a_pioli":
    ZP = float(R.misura("alto_pioli")) if not PICCOLO else gS.uniform(1.3, 1.6)
    Rm, t = metti_appeso(PG, INFO, 0.0, ZP); difetto("posa", f"appeso ai pioli a {ZP:.2f} m" if INFO.get("manico") and not (AGG.get("punti") and len(AGG["punti"]) == 1) else f"appeso al piolo per la {('lama' if PICCOLO else 'orlo')}", "misura: alto pioli")
else:
    if PIANTA:
        fondo = 0.12 if ATT.startswith("vanga") else 0.1
        Rm, t = metti_piantato(PG, INFO, 0.0, 0.0, gS.uniform(-0.6, 0.6), fondo); difetto("posa", f"piantato nella terra per {fondo * 100:.0f} cm", "struttura: piantato")
    else:
        x_, y_, al = linea_bassa(0, gS.uniform(-0.2, 0.2))
        Rm, t = metti_coricato(PG, x_, y_, gS.uniform(-0.06, 0.06) + (math.pi if gS.random() < 0.5 else 0) if al is not None else gS.uniform(-0.5, 0.5), allinea=al); difetto("posa", "posato a terra sul fianco su cui sta fermo", "posizione: nel campo")
MAIN_RT = (Rm, t)

# ---- addosso (sull'attrezzo principale, dopo la posa: si sa dov'è il basso)
LAMA.clear(); LAMA.update(INFO["lama"]); DENTI_L.clear(); DENTI_L.extend(INFO["denti"]); GRUPPO["n0"] = INFO["n0"]
if ADD == "terra_o_fango" and LAMA:
    terra_addosso("", Rm, t); difetto("addosso", "terra attaccata alla parte che lavora", "addosso della scheda")
elif ADD == "fieno_o_paglia" and DENTI and len(DENTI_L) > 1:
    paglia_addosso("", Rm, t); difetto("addosso", "fili di paglia impigliati fra i denti", "addosso della scheda")
elif ADD == "cote_appesa" and INFO.get("manico"):
    cote_appesa("", INFO, Rm, t); difetto("addosso", "cote nel corno appesa al manico con lo spago", "addosso della scheda")

# ---- i compagni: altri attrezzi dello stesso lavoro
cand = [c for c in COMPAGNI_PER_USO.get(USO, []) if c != ATT]; gS.shuffle(cand); FATTI = []
for k in range(min(NC, len(cand))):
    ch = cand[k]; pk = f"c{k + 1}_"; gk = np.random.default_rng(SEME_P + 3001 + k)
    piccolo = ch in ("falcetto", "roncola")
    pg_ = math.pi if ch == "correggiato" and POS != "nel_campo" else (gk.uniform(2.2, 2.9) if ch == "correggiato" else None)
    if POS in ("appoggiato_al_muro", "appeso_a_pioli"):
        sx = (1 if k == 0 else -1) * (gk.uniform(0.45, 0.6) + 0.1 * k)
        if ch == "vaglio_o_ventilabro" or piccolo or (POS == "appeso_a_pioli"):
            info_c, PGc = costruisci_attrezzo(ch, pk, gk, pg_); PREF = pk
            AGG.clear(); AGG.update(info_c["agg"])
            if POS == "appoggiato_al_muro" and not piccolo and ch != "vaglio_o_ventilabro":
                metti_appoggiato(PGc, sx, gk.uniform(10, 20))
            else:
                metti_appeso(PGc, info_c, sx, (float(R.misura("alto_pioli")) if not (piccolo or ch == "vaglio_o_ventilabro") else gk.uniform(1.25, 1.55)))
            PREF = ""
        else:
            info_c, PGc = costruisci_attrezzo(ch, pk, gk, pg_); PREF = pk; metti_appoggiato(PGc, sx, gk.uniform(10, 20)); PREF = ""
    else:
        info_c, PGc = costruisci_attrezzo(ch, pk, gk, pg_)
        if USO == "campo": x_, y_, al = linea_bassa((1 if k == 0 else -1) * int(gk.integers(1, 3)), gk.uniform(-0.4, 0.4))
        elif USO == "orto": x_, y_, al = linea_bassa(1 if k == 0 else -1, gk.uniform(-0.3, 0.3))
        else:
            a = gk.uniform(0, 2 * math.pi); r = gk.uniform(0.7, 1.0); x_, y_, al = r * math.cos(a), r * math.sin(a) * 0.6, None
        PREF = pk; metti_coricato(PGc, x_, y_, (gk.uniform(-0.06, 0.06) + (math.pi if gk.random() < 0.5 else 0)) if al is not None else gk.uniform(0, 2 * math.pi), allinea=al); PREF = ""
    FATTI.append(ch)
if FATTI: difetto("compagni", "accanto: " + ", ".join(f.replace("_", " ") for f in FATTI), "struttura: compagni dello stesso lavoro")

# ---- la scena
PREF = ""
if POS in ("appoggiato_al_muro", "appeso_a_pioli"):
    gR = np.random.default_rng(SEME_P + 11); AW = np.vstack(TUTTI_W)
    BX0, BX1 = AW[:, 0].min() - 0.3, AW[:, 0].max() + 0.3
    if BX1 - BX0 < 1.2: m_ = (BX0 + BX1) / 2; BX0, BX1 = m_ - 0.6, m_ + 0.6
    BY0 = min(AW[:, 1].min() - 0.35, YW - 0.8); BZ = max(AW[:, 2].max() + 0.3, 1.8)
    sc_pavimento(BX0 - 0.05, BX1 + 0.05, BY0, YW + 0.07, TER_B[0], colore_terra_r)
    rimessa(BX0, BX1, BZ, gR)
    for k, (Vm, parti) in enumerate(CONT_M): impronta_asse(f"impronta_muro_{k + 1}", Vm, *parti)
    for k, (Vp, parti) in enumerate(CONT_P): impronta_terra(f"impronta_terra_{k + 1}", Vp, *parti)
    for k, (nm, x, z, y1, parti) in enumerate(PIOLI):
        nmp = f"piolo_{k + 1}"; rp = 0.011; L_ = YW + 0.018 - y1
        tt = np.linspace(0, 1, 12); pts = np.c_[np.full(12, x), YW + 0.018 - tt * L_, z + 0.004 * tt ** 2]
        rr = np.interp(tt, [0, 0.85, 1], [rp * 1.1, rp, rp * 0.85])
        legno.pezzo(nmp, tubo(pts, rr, 14), 0.0012, 1, smusso=0.0, spigoli=0.0, materia="oggetto", colore=LEGNI["quercia"] * 0.85, posa=mondo,
                    locale=lambda Q, N: Q + N * (0.0006 * rumore(Q, 120, 2, 2601))[:, None],
                    extra=lambda Q, N, c: mescola(c, smooth(0.6, 0.95, (YW - Q[:, 1]) / max(L_, 0.01)), lin((0.42, 0.33, 0.22)), 0.4) * (0.88 + 0.12 * rumore(Q * [1, 0.1, 1], 80, 2, 2603))[:, None])
        legno.unisci(nmp, asse_di(x)[0])
        for p in parti: legno.unisci(p, nmp)
    gq = np.random.default_rng(SEME_P + 19); sassi = []
    for _ in range(int(gq.integers(140, 240))):                     # sassolini e briciole di terra, più fitti lungo il piede del muro
        x = gq.uniform(BX0, BX1); y = YW - abs(gq.normal(0, 0.35)) - 0.01 if gq.random() < 0.6 else gq.uniform(BY0 + 0.05, YW - 0.02)
        if y < BY0 + 0.05: continue
        r = gq.uniform(0.003, 0.012) if gq.random() < 0.85 else gq.uniform(0.015, 0.03)
        sassi.append(cumulo(x, y, -r * 0.3, r * 2, r * gq.uniform(1.3, 2), r * gq.uniform(0.8, 1.3), esp=gq.uniform(1.8, 3.0)))
    pezzo("sassolini", sc_unisci_bm(sassi), 0.0012, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=PIE[0] * 0.8, posa=mondo,
          locale=lambda Q, N: Q + N * (0.0006 * rumore(Q, 150, 3, 2631))[:, None],
          extra=lambda Q, N, c: mescola(c * (0.75 + 0.35 * rumore(Q, 40, 3, 2633))[:, None], smooth(0.2, 0.7, rumore(Q, 20, 3, 2635)), TER_B[0], 0.6))
    unisci("sassolini", "pavimento")
    if USO == "fienile_o_aia" or ADD == "fieno_o_paglia":
        sc_impronta_pav("impronta_paglia", (BX0 + BX1) / 2, (BY0 + YW) / 2 - 0.05, (BX1 - BX0) / 2 - 0.05, (YW - BY0) / 2 - 0.1)
        fili = []; gP = np.random.default_rng(SEME_P + 13)
        for _ in range(int(gP.integers(150, 300))):
            x, y = gP.uniform(BX0 + 0.05, BX1 - 0.3), gP.uniform(BY0 + 0.15, YW - 0.35); a = gP.uniform(0, math.pi); L_ = gP.uniform(0.06, 0.22); d = np.array([math.cos(a), math.sin(a), 0])
            fili.append(tubo(np.array([[x, y, 0.002], [x + d[0] * L_ / 2, y + d[1] * L_ / 2, 0.0035], [x + d[0] * L_, y + d[1] * L_, 0.002]]), 0.0012, 5))
        pezzo("paglia_a_terra", sc_unisci_bm(fili), 0.0006, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["paglia"], posa=mondo,
              extra=lambda P, N, c: c * (0.8 + 0.3 * celle(P, 0.011, 2611))[:, None])
        unisci("paglia_a_terra", "impronta_paglia")
    difetto("scena", "parete di assi della rimessa, pavimento di terra battuta", "dove sta: rimessa o portico")
else:
    gT = np.random.default_rng(SEME_P + 15); AW = np.vstack(TUTTI_W)
    X0, X1, Y0, Y1 = AW[:, 0].min() - 0.35, AW[:, 0].max() + 0.35, AW[:, 1].min() - 0.35, AW[:, 1].max() + 0.35
    if X1 - X0 < 1.3: m_ = (X0 + X1) / 2; X0, X1 = m_ - 0.65, m_ + 0.65
    if Y1 - Y0 < 1.3: m_ = (Y0 + Y1) / 2; Y0, Y1 = m_ - 0.65, m_ + 0.65
    quota = terreno(USO, gT, X0, X1, Y0, Y1)
    for k, (Vp, parti) in enumerate(CONT_P): impronta_terra(f"impronta_terra_{k + 1}", Vp, *parti)
    sopra_terreno(USO, gT, quota, X0, X1, Y0, Y1, len(FATTI))
sc_impronte()
# terra, foglie, paglia ed erbe sono opache: il materiale «oggetto» (ruvido 0,5) le fa lucide come plastica
MAT_OPACO = legno._mat_colore("terra_opaca", Roughness=0.96)
MAT_FOGLIA = legno._mat_colore("foglia_opaca", Roughness=0.7, **{"Subsurface Weight": 0.15})
def _opachi():
    for L_ in legno.LAVORI:
        o = L_["o"]; n = o.name
        if n.startswith(("pavimento", "impronta", "sopra_terreno", "stoppie", "sassolini", "paglia_a_terra", "terra_attaccata", "ortaggi_cuori")):
            o.data.materials.clear(); o.data.materials.append(MAT_OPACO)
        elif n.startswith("ortaggi"):
            o.data.materials.clear(); o.data.materials.append(MAT_FOGLIA)
legno.dopo("montaggio", _opachi)
M.update({"posizione": POS, "compagni": len(FATTI), "piantato": PIANTA, "parti_attrezzo": len(PG)})
