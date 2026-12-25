# Forma della PANCA PUBBLICA di piazza: asse su due ceppi, panca a quattro gambe, lastra su pietre, panca di pietra murata
# lungo la facciata, panca attorno all'albero della piazza, mezzo tronco spianato.
# Struttura minima: un piano per sedersi e ciò che lo regge. Il resto dalla scheda delle variabili
# (ricerca-reale/schede-variabili/panca_pubblica.json, mappata in regole/panca_pubblica.json): tipo, schienale, bordo, cose
# posate sopra, posto, vicino, legno, pietra e stato. La panca corre lungo X, il davanti guarda verso -Y (la piazza).
# Casi reali (riferimenti-reali/panca_pubblica/, scansioni CC BY rese in foto):
# - asse su ceppi (zdenkoroman): asse spessa ingrigita coi nodi, più scura e lisciata dove ci si siede, che sporge oltre i
#   ceppi; ceppi tondi senza corteccia con spacchi radiali in testa e un taglio verticale sul fianco;
# - lastra su pietre (terrielsimmons): lastra con un angolo rotto e le coste sbrecciate, pietre di rincalzo infilate sotto un
#   capo, appena inclinata;
# - sedile di pietra (terrielsimmons): muschio sulle facce verticali e in basso, licheni a rosette sul piano, felci all'ombra
#   sotto, terra battuta attorno;
# - mezzo tronco (parelaxel): piano spianato e lisciato, teste con gli spacchi radiali.
import bpy, bmesh, math, json, os, sys, subprocess, hashlib, shutil, tempfile, re
import numpy as np
from mathutils import Vector
from scipy.spatial import cKDTree
from legno import *
import legno
from regole import CARTELLA_REGOLE
import g1_forme as G
rumore = G.rumore_v                                    # rumore a valori: niente righe regolari sulle superfici grandi
from g1_forme import rot_z, muovi, scatola, asta, tubo, griglia, sfera, fondi, rivolta, sottrai, h01

def _matd(nome): return json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", nome + ".json"), encoding="utf-8"))
def _mat(nome): return {k: lin(v) for k, v in _matd(nome)["colori"].items()}
FER = _mat("metallo-ferro_battuto"); TIN = _mat("tinte-contenuti_e_segni")
PRONTI = R.dati["schede"]["pronti"]
def _p(g): return PRONTI[g][0].split(".")[1]

TIPO = R.scheda("panca_pubblica") or _p("panca_pubblica"); SCH = R.scheda("schienale_panca") or _p("schienale_panca")
BOR = R.scheda("bordo_panca") or _p("bordo_panca"); SOP = R.scheda("sopra_panca") or _p("sopra_panca")
POS = R.scheda("posto_panca") or _p("posto_panca"); VIC = R.scheda("vicino_panca") or _p("vicino_panca")
MATL = R.scheda("legno_panca") or _p("legno_panca"); MATP = R.scheda("pietra_panca") or _p("pietra_panca")
STATO = R.scheda("stato_panca") or "consumata_dall_uso"
_var = R.registro.get("variabili", {})
def non_si_applica(g, perche):
    # il valore scelto resta in «scelto»: la prova di copertura non lo conta fra quelli costruiti
    if g in _var: _var[g].update(scelto=_var[g].get("valore"), valore="non_si_applica", stato=f"non si applica: {perche}")
RR = R.caso("panca_pubblica")
LUSSO = float(R.lusso if isinstance(R.lusso, (int, float)) else 0.25)

# ---------------------------------------------------------------- coerenze
LEGNO_T = ("asse_su_ceppi", "panca_a_quattro_gambe", "mezzo_tronco")
if TIPO == "panca_di_pietra_murata" and SCH != "il_muro_dietro":
    non_si_applica("schienale_panca", "la panca murata sta sempre contro la facciata, che fa da schienale"); SCH = "il_muro_dietro"
if TIPO in ("lastra_su_pietre", "mezzo_tronco") and SCH == "spalliera_di_assi":
    non_si_applica("schienale_panca", "una lastra o un tronco posati non reggono una spalliera"); SCH = "nessuno"
if TIPO == "panca_attorno_all_albero":
    if SCH != "nessuno": non_si_applica("schienale_panca", "attorno all'albero la schiena va al tronco"); SCH = "nessuno"
    if VIC == "albero_che_fa_ombra": non_si_applica("vicino_panca", "l'albero è già quello della panca"); VIC = "niente"
    if POS == "contro_la_facciata": non_si_applica("posto_panca", "l'albero della piazza sta in mezzo, non contro una casa"); POS = "piazza"
if TIPO == "mezzo_tronco" and BOR == "sagomato_a_toro":
    non_si_applica("bordo_panca", "il mezzo tronco ha la sua costa spaccata, non si sagoma"); BOR = "smussato_dall_uso"
MURO = SCH == "il_muro_dietro" or POS == "contro_la_facciata"
KC = {"nuova": 0.12, "consumata_dall_uso": 1.0, "sbrecciata_e_rincalzata": 1.4}[STATO]
ROTTA = STATO == "sbrecciata_e_rincalzata"

# ---------------------------------------------------------------- misure, materiali, segni
H = R.misura("altezza_seduta"); D = R.misura("profondita_seduta"); L = R.misura("lunghezza_panca")
TA = R.misura("spessore_asse"); TL = R.misura("spessore_lastra")
if TIPO == "mezzo_tronco": L = min(L, 2.6)
if TIPO == "lastra_su_pietre": L = min(L, 2.2); D = max(D, 0.32)
legno.imposta(legno.SEME, R.cursori, _matd("legno-" + MATL))
def seg(n):
    v = R.segno(n); return None if v is None else v * KC
SPA = seg("spacchi_legno"); LUC = seg("seduta_lucidata"); LIC = seg("licheni_e_muschio"); RUG = seg("ferri_arrugginiti"); SBR = seg("pietra_sbrecciata")
if STATO == "nuova": LIC = None; SBR = None; SPA = (SPA or 0) * 0.4 or None; LUC = (LUC or 0) * 0.3 or None
if ROTTA: SBR = max(SBR or 0, 0.8); SPA = max(SPA or 0, 0.8)
STR = R.dati["struttura"]; PIETRA = STR["pietre"]["valori"][MATP]
_pd = _matd(PIETRA); PIE = [lin(t) for t in _pd["tinte"]]; MALTA = lin(_pd.get("malta", (0.62, 0.58, 0.51)))
G.imposta(SEME_P, PIE, MALTA)
USA = {"legno": False, "pietra": False}
difetto("panca", f"{TIPO.replace('_', ' ')}, lunga {L:.2f} m, seduta a {H:.2f} m, {STATO.replace('_', ' ')}", "tipo e misure dalla scheda delle variabili")

def legno_(nome, bm, asse, extra=None, vox=0.004, posa=None, smusso=0.003, spig=0.0025, locale=None):
    USA["legno"] = True
    pezzo(nome, bm, vox, asse, smusso=smusso, spigoli=spig, extra=extra, posa=posa, locale=locale); return nome
def pietra_(nome, bm, extra, locale=None, vox=0.005, smusso=0.004):
    USA["pietra"] = True
    pezzo(nome, bm, vox, 2, smusso=smusso, spigoli=0.0, materia="oggetto", colore=PIE[0], extra=extra, locale=locale); return nome
def mix(cc, m, C):
    """Come mescola, ma col secondo colore per vertice (mescola vuole un colore solo)."""
    m = np.clip(m, 0, 1)[:, None]; return cc * (1 - m) + np.asarray(C) * m
RUGGINI = []
def ferro(nome, bm, vox=0.0018, extra=None):
    def _t(P, N, c):
        return mescola(c, smooth(0.1, 0.8, rumore(P, 25, 3, 5)), FER["ruggine"], 0.3 + 0.5 * min(1, RUG or 0.2))
    pezzo(nome, bm, vox, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=FER["base"], extra=_t); return nome
def oggetto(nome, bm, colore, vox=0.004, extra=None, foglio=None, smusso=0.0, locale=None):
    pezzo(nome, bm, vox, 2, smusso=smusso, spigoli=0.0, materia="oggetto", colore=colore, extra=extra, foglio=foglio, locale=locale); return nome

# ---------------------------------------------------------------- suolo
def quota(X, Y):
    X = np.asarray(X, float); Y = np.asarray(Y, float); sh = X.shape
    z = 0.005 * np.sin(X * 1.2 + 0.4) * np.cos(Y * 1.6 + 1.0)
    if POS != "sagrato":
        u, v = X / 0.105, Y / 0.105; iu = np.floor(u); iv = np.floor(v + 0.5 * (iu % 2)); fu = u - iu - 0.5; fv = v + 0.5 * (iu % 2) - iv - 0.5
        cell = np.sin(iu * 12.9898 + iv * 78.233) * 43758.5453 % 1
        dd = np.hypot(fu * (0.85 + 0.3 * cell), fv * (1.15 - 0.3 * cell)) / (0.42 + 0.05 * cell)
        return z + (0.008 + 0.006 * cell) * np.sqrt(np.clip(1 - dd ** 2, 0, 1)) - 0.004 * (dd >= 1)
    P = np.c_[X.ravel(), Y.ravel(), np.zeros(X.size)]
    return z + (0.01 * rumore(P, 1.0, 4, 301) + 0.003 * rumore(P, 6, 3, 302)).reshape(sh)
def zq(x, y): return float(np.ravel(quota(x, y))[0])
IMPRONTE = []
def impronta(nome, cx, cy, rx, ry, *parti):
    IMPRONTE.append((nome, cx - rx, cx + rx, cy - ry, cy + ry)); unisci(nome, "suolo")
    for p in parti: unisci(p, nome)
    return nome
Z0 = zq(0, 0); ZS = Z0 + H
EXT = [-L / 2 - 0.9, L / 2 + 0.9, -1.2, 1.0]
def estendi(x0, x1, y0, y1): EXT[0] = min(EXT[0], x0); EXT[1] = max(EXT[1], x1); EXT[2] = min(EXT[2], y0); EXT[3] = max(EXT[3], y1)

# ---------------------------------------------------------------- pezzi dagli altri generatori (lanciati subito, in parallelo)
QUI = os.path.dirname(os.path.abspath(legno.__file__)); CACHE = os.environ.get("PANCA_CACHE") or os.path.join(tempfile.gettempdir(), "panca_cache")
LANCI = {}
ALTRI_DELLA_SCENA = re.compile(r"^(sacco_\d|impronta|muro|pavimento|telo_a_terra|terreno|suolo|caduto|secchio|tavolo|piano_|parete|mensola|traversa|braccio|ripiano)|staio|mucchio")
def lancia(chiave, ric):
    ric = dict(ric); h = hashlib.md5(json.dumps(ric, sort_keys=True).encode()).hexdigest()[:10]
    cart = os.path.join(CACHE, f"{ric['pezzo']}-{h}"); glb = os.path.join(cart, ric["pezzo"] + ".glb")
    if os.path.exists(glb): LANCI[chiave] = (ric, cart, None); return
    os.makedirs(CACHE, exist_ok=True)
    pr = subprocess.Popen([sys.executable, os.path.join(QUI, "catena.py"), json.dumps(ric), cart + ".tmp"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    LANCI[chiave] = (ric, cart, pr)
def prendi(chiave, tri_max=40000):
    """Aspetta il pezzo, lo importa senza gli appoggi della sua scena, sfoltito; base al centro in (0,0,0)."""
    ric, cart, pr = LANCI[chiave]; glb = os.path.join(cart, ric["pezzo"] + ".glb")
    if pr is not None:
        so, se = pr.communicate(); tmp = cart + ".tmp"
        if pr.returncode or not os.path.exists(os.path.join(tmp, ric["pezzo"] + ".glb")):
            R.registro.setdefault("avvisi", []).append(f"{ric['pezzo']} non costruito: " + (se or so)[-200:]); return []
        if os.path.exists(cart): shutil.rmtree(cart, ignore_errors=True)
        os.replace(tmp, cart); LANCI[chiave] = (ric, cart, None)
    prima = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=glb)
    nuovi = [o for o in bpy.data.objects if o not in prima and o.type == "MESH"]
    for o in [o for o in bpy.data.objects if o not in prima and o.type != "MESH"]:
        for ch in o.children: mw = ch.matrix_world.copy(); ch.parent = None; ch.matrix_world = mw
        bpy.data.objects.remove(o)
    for o in list(nuovi):
        Pq = np.array([(o.matrix_world @ v.co)[:] for v in o.data.vertices]); ext = np.ptp(Pq, 0)
        if (ext[2] <= 0.013 and max(ext[0], ext[1]) > 0.6) or ALTRI_DELLA_SCENA.search(o.name.split(".")[0]):
            nuovi.remove(o); bpy.data.objects.remove(o)
    for o in nuovi:
        mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
        for x in bpy.context.selected_objects: x.select_set(False)
        bpy.context.view_layer.objects.active = o; o.select_set(True)
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        n_t = sum(len(p.vertices) - 2 for p in o.data.polygons)
        if n_t > tri_max:
            d = o.modifiers.new("sfoltisci", "DECIMATE"); d.ratio = tri_max / n_t; bpy.ops.object.modifier_apply(modifier="sfoltisci")
    if not nuovi: return []
    P = np.concatenate([np.array([v.co[:] for v in o.data.vertices]) for o in nuovi]); lo, hi = P.min(0), P.max(0)
    for o in nuovi:
        o.data.transform(__import__("mathutils").Matrix.Translation((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2])))
        o.name = f"{chiave}_{o.name.split('.')[0]}"; o["dal_generatore"] = ric["pezzo"]
    return nuovi
def posa_lib(objs, x, y, z, rot=0.0, larg_max=None):
    if not objs: return np.zeros(3)
    P = np.concatenate([np.array([v.co[:] for v in o.data.vertices]) for o in objs]); lo, hi = P.min(0), P.max(0); s = 1.0
    if larg_max: s = min(1.0, larg_max / max(hi[0] - lo[0], hi[1] - lo[1]))
    for o in objs: o.scale = (s, s, s); o.rotation_euler = (0, 0, rot); o.location = (x, y, z)
    return (hi - lo) * s

ALBERI = {}
def lancia_albero(chiave, seme, lista="alberi_di_piazza"):
    """Albero dal generatore degli alberi (albero.py): specie da piazza, isolato, in estate."""
    rg = np.random.default_rng(seme)
    ops = STR[lista]["opzioni"]; sp, et = ops[int(rg.integers(len(ops)))]
    out = tempfile.mkdtemp(prefix="albero_panca_")
    env = dict(os.environ, SCHEDE=json.dumps({"specie": sp, "età": et, "portamento": "isolato", "al_piede": "erba", "stagione": "estate_piena_chioma"}), CONTESTO="{}")
    ALBERI[chiave] = (sp, et, out, subprocess.Popen([sys.executable, os.path.join(QUI, "albero.py"), str(seme), out], env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True))
def prendi_albero(chiave, x, y):
    sp, et, out, pr = ALBERI[chiave]; so, se = pr.communicate()
    if "ALBERO OK" not in so:
        R.registro.setdefault("avvisi", []).append("albero non riuscito: " + (se or so)[-200:]); return None
    with bpy.data.libraries.load(os.path.join(out, "albero.blend")) as (src, dst): dst.objects = [n for n in src.objects if n not in ("erba", "terra")]
    objs = []
    for o in dst.objects:
        if o is None: continue
        bpy.context.scene.collection.objects.link(o); o.location = (o.location[0] + x, o.location[1] + y, o.location[2] + Z0 - 0.01); objs.append(o)
    bpy.context.view_layer.update()
    # raggio del fusto vicino a terra e all'altezza della seduta: la panca gli gira attorno
    P = np.concatenate([np.array([(o.matrix_world @ v.co)[:] for v in o.data.vertices]) for o in objs if o.type == "MESH" and len(o.data.vertices)])
    rr_ = np.hypot(P[:, 0] - x, P[:, 1] - y)
    def r_a(z0, z1):
        m = (P[:, 2] > z0) & (P[:, 2] < z1) & (rr_ < 1.6); return float(np.percentile(rr_[m], 97)) if m.sum() > 20 else 0.3
    info = json.load(open(os.path.join(out, "albero.json"), encoding="utf-8"))
    return {"specie": sp, "eta": et, "alto": info["ingombro_m"][2], "r_piede": r_a(Z0, Z0 + 0.15), "r_seduta": r_a(ZS - 0.1, ZS + 0.3)}

CHI_SOPRA = None
if SOP == "cesta_posata":
    lancia("sopra", {"pezzo": "cesta", "seme": int(SEME_P % 4) + 1, "scelte": {"forma": ["cesta_grande_da_raccolta", "cesto_basso_a_vassoio"][int(SEME_P) % 2], "contenuto": "frutta_o_verdura", "manico": "manico_ad_arco" if SEME_P % 3 else "due_prese", "posizione": "al_mercato"}})
elif SOP == "sacco_posato":
    lancia("sopra", {"pezzo": "sacco", "seme": int(SEME_P % 4) + 1, "scelte": {"forma": "sacco_pieno_in_piedi" if SEME_P % 2 else "sacchetto_legato", "contenuto": ["grano", "farina", "legumi"][int(SEME_P) % 3], "chiusura": "legato_in_cima", "posizione": "mulino_o_granaio"}})
elif SOP == "brocca_e_boccali":
    lancia("sopra", {"pezzo": "vasellame", "seme": int(SEME_P % 5) + 1, "scelte": {"forma": "brocca", "materiale_principale": ["terracotta_grezza", "ceramica_invetriata", "gres"][int(SEME_P) % 3], "manici": "uno", "bocca": "beccuccio_pizzicato", "coperchio": "nessuno", "contenuto": "vino_o_birra", "posizione": "a_terra", "decoro": "nessuno"}})
    lancia("sopra_boccale", {"pezzo": "vasellame", "seme": int(SEME_P % 5) + 11, "scelte": {"forma": "boccale_con_coperchio", "materiale_principale": ["legno_tornito", "gres", "peltro"][int(SEME_P) % 3], "manici": "uno", "coperchio": "a_cerniera", "contenuto": "vino_o_birra", "posizione": "a_terra", "decoro": "nessuno"}})
if TIPO == "panca_attorno_all_albero": lancia_albero("albero", int(SEME_P * 7 + 1))
if VIC == "albero_che_fa_ombra": lancia_albero("vicino", int(SEME_P * 7 + 2), "alberi_vicini")

# ---------------------------------------------------------------- licheni a rosette e muschio (niente chiazze)
def rosette(P, N, seme, densita, scala=1.0):
    """Licheni crostosi: rosette da 1-5 cm a orlo lobato, in gruppi; più fitte sulle facce in alto. Torna peso, giallo, orlo."""
    rg = np.random.default_rng(seme); n = max(1, int(700 * densita))
    lo = P.min(0) - 0.05; hi = P.max(0) + 0.05
    nuclei = rg.uniform(lo, hi, (max(3, n // 12), 3))
    C = nuclei[rg.integers(0, len(nuclei), n)] + rg.normal(0, 0.1, (n, 3)); Rr = (rg.gamma(2.0, 0.009, n) * scala).clip(0.006, 0.05)
    d, i = cKDTree(C).query(P, k=1)
    lobi = 1 + 0.28 * rumore(P, 70, 2, seme + 1) + 0.12 * rumore(P, 180, 1, seme + 2)
    q = d / (Rr[i] * lobi)
    m = (1 - smooth(0.9, 1.0, q)) * smooth(-0.2, 0.5, N[:, 2] + 0.15 * rumore(P, 3, 2, seme + 3))
    centro_rotto = smooth(0.45, 0.0, q) * smooth(0.1, 0.5, rumore(P, 120, 2, seme + 4))
    return m * (1 - 0.5 * centro_rotto), (h01(i, 5) > 0.7), smooth(0.7, 0.92, q) * m
def muschio(P, N, seme, forza):
    """Muschio come nella scansione del sedile di pietra: sulle facce verticali e in basso, a cuscinetti fitti col bordo
    sfrangiato (rumore fine sopra una soglia), mai una macchia piatta."""
    basso = smooth(Z0 + 0.32, Z0 + 0.02, P[:, 2] + 0.06 * rumore(P, 5, 2, seme))
    vert = smooth(0.8, 0.3, np.abs(N[:, 2]))
    cus = smooth(0.05, 0.35, rumore(P, 22, 3, seme + 1) + 0.25 * rumore(P, 90, 2, seme + 2) + 0.4 * (basso - 0.5))
    return np.clip(basso * (0.35 + 0.65 * vert) * cus * min(1.0, forza), 0, 1)

# ---------------------------------------------------------------- legno all'aperto
SEDUTE = []                                    # (x0, x1, y_davanti, y_dietro, z_piano): dove ci si siede, per il lucido
def posti_lucidi(P, N):
    if not LUC or not SEDUTE: return np.zeros(len(P))
    out = np.zeros(len(P))
    for (x0, x1, yf, yb, zt) in SEDUTE:
        n = max(1, int((x1 - x0) / 0.55))
        cx = x0 + (np.arange(n) + 0.5) * (x1 - x0) / n
        d = np.min(np.abs(P[:, 0][:, None] - cx[None, :]), axis=1)
        sopra = smooth(zt - 0.02, zt - 0.003, P[:, 2]) * smooth(0.3, 0.8, N[:, 2])
        costa = smooth(zt - 0.05, zt - 0.01, P[:, 2]) * smooth(yf + 0.03, yf - 0.005, P[:, 1])       # anche la costa davanti
        dentro = (P[:, 0] > x0 - 0.01) & (P[:, 0] < x1 + 0.01)
        f = smooth(0.24, 0.08, d) * smooth(yb, yf + 0.04, P[:, 1])
        out = np.maximum(out, dentro * f * np.maximum(sopra, costa * 0.7))
    return out * min(1.0, LUC)
NODI = {}
def nodi(seme, x0, x1, n):
    rg = np.random.default_rng(seme); NODI[seme] = [(rg.uniform(x0 + 0.1, x1 - 0.1), rg.uniform(-0.4, 0.4), rg.uniform(0.008, 0.022)) for _ in range(n)]
def maschera_nodi(P, seme, yc, zc, mezzo):
    if seme not in NODI: return np.zeros(len(P)), np.zeros(len(P))
    nn = np.zeros(len(P)); anello = np.zeros(len(P))
    for (x, t, r) in NODI[seme]:
        # il nodo attraversa l'asse: sul piano e sulle coste nello stesso punto x, allungato lungo la vena
        d = np.hypot((P[:, 0] - x) / 2.4, (P[:, 1] - (yc + t * mezzo)) * 0.6 + (P[:, 2] - zc) * 0.6)
        nn = np.maximum(nn, 1 - smooth(r * 0.6, r, d)); anello = np.maximum(anello, smooth(r * 0.9, r * 1.3, d) * (1 - smooth(r * 1.3, r * 2.2, d)))
    return nn, anello
def legno_colore(seme, piede=None, nodo=None):
    """Legno esposto come nell'asse della scansione: ingrigito (più col tempo), venatura appena più scura, piede bagnato,
    nodi scuri col loro anello, posti lucidati e più scuri dove ci si siede; licheni a rosette e muschio in basso."""
    zp = Z0 if piede is None else piede
    def f(P, N, c):
        g = 0.12 + 0.55 * min(1.0, KC)
        cc = mescola(c, np.full(len(P), 1.0), TIN["legno_argentato"], g)
        cc = cc * (1 + 0.06 * rumore(P * [0.25, 1, 1], 20, 3, seme))[:, None]                          # vena lungo X, a reticolo
        cc = cc * (1 + 0.05 * rumore(P, 45, 2, seme + 1))[:, None]
        cc = mescola(cc, smooth(zp + 0.4, zp + 0.03, P[:, 2]), TIN["legno_bagnato"], 0.5 * min(1, KC))
        if nodo:
            nn, an = maschera_nodi(P, *nodo); cc = mescola(cc, nn, TIN["trave_scura"], 0.85); cc = mescola(cc, an, TIN["trave_scura"], 0.35)
        cc = mescola(cc, posti_lucidi(P, N), TIN["legno_lucidato_mani"], 0.55)
        if LIC:
            m, gi, orlo = rosette(P, N, seme + 2, min(1.2, LIC) * 0.4, 0.8)
            m = m * (1 - posti_lucidi(P, N))                                                    # dove ci si siede i licheni non attecchiscono
            cc = mescola(cc, m * (~gi), TIN["lichene_verde"], 0.5); cc = mescola(cc, m * gi, TIN["lichene_giallo"], 0.4)
            cc = mescola(cc, muschio(P, N, seme + 7, LIC), TIN["muschio"], 0.8)
        return cc
    return f
def spacchi(seme, asse=0, forza=1.0, w=None, prof=0.01):
    """Spacchi lungo la vena: solchi lunghi, più aperti al centro della faccia; tanti partono dalla testa."""
    def f(P, N):
        if not SPA: return P
        rg = np.random.default_rng(seme); out = np.zeros(len(P))
        a, b = [k for k in (0, 1, 2) if k != asse]
        for _ in range(int((2 + 5 * SPA) * forza)):
            c_a = rg.uniform(P[:, a].min(), P[:, a].max()); c_b = rg.uniform(P[:, b].min(), P[:, b].max())
            z0, z1 = sorted(rg.uniform(P[:, asse].min(), P[:, asse].max(), 2))
            if rg.random() < 0.45: z0 = P[:, asse].min() - 0.01
            ww = (w or 0.0025) * min(1.5, SPA) + 0.0015
            d = np.minimum(np.abs(P[:, a] - c_a - 0.003 * np.sin(P[:, asse] * 19)), np.abs(P[:, b] - c_b - 0.003 * np.sin(P[:, asse] * 16)))
            dentro = smooth(0.0, 0.06, P[:, asse] - z0) * smooth(0.0, 0.06, z1 - P[:, asse])
            out = np.maximum(out, (1 - smooth(ww * 0.35, ww, d)) * dentro)
        return P - N * (prof * out)[:, None] + N * (0.0008 * rumore(P, 25, 2, seme))[:, None]
    return f
def spacchi_radiali(seme, cx, cy, ztop, r, n=None):
    """Teste dei ceppi e dei tronchi (scansioni): spacchi radiali dal midollo verso la corteccia, aperti a cuneo verso fuori."""
    rg = np.random.default_rng(seme); k = n or int(3 + 4 * min(1.5, SPA or 0.3)); angs = rg.uniform(0, 2 * math.pi, k); lun = rg.uniform(0.45, 1.0, k)
    def f(P, N):
        dx, dy = P[:, 0] - cx, P[:, 1] - cy; rr_ = np.hypot(dx, dy); a = np.arctan2(dy, dx); out = np.zeros(len(P))
        for ag, lu in zip(angs, lun):
            da = np.abs((a - ag + math.pi) % (2 * math.pi) - math.pi) * rr_
            ww = 0.0015 + 0.006 * (rr_ / r) * min(1.3, SPA or 0.3)
            out = np.maximum(out, (1 - smooth(ww * 0.4, ww, da)) * smooth(r * (1 - lu), r * (1 - lu) + 0.02, rr_) * smooth(ztop - 0.25 * lu, ztop - 0.02, P[:, 2]))
        return P - N * (0.018 * out)[:, None]
    return f
def anelli_testa(cx, cy, seme):
    """Colore della testa tagliata: anelli d'accrescimento, midollo scuro, alburno chiaro, ingrigita sul bordo."""
    def f(P, N, c):
        rr_ = np.hypot(P[:, 0] - cx, P[:, 1] - cy) * (1 + 0.04 * rumore(P, 8, 2, seme))
        an = 0.5 + 0.5 * np.sin(rr_ * 2 * math.pi / 0.0045)
        cc = mescola(c, np.ones(len(P)), TIN["testa_legno"], 0.7); cc = cc * (0.9 + 0.12 * an)[:, None]
        return mescola(cc, np.ones(len(P)), TIN["legno_argentato"], 0.25 + 0.4 * min(1, KC))
    return f
def colore_testa_e_fianco(base, cx, cy, ztop, seme):
    testa = anelli_testa(cx, cy, seme)
    def f(P, N, c):
        cc = base(P, N, c); t = smooth(0.6, 0.85, N[:, 2]) * smooth(ztop - 0.03, ztop - 0.005, P[:, 2])
        return mix(cc, t, testa(P, N, c))
    return f

# ---------------------------------------------------------------- pietra all'aperto
SCHEGGE = []                                    # centri delle sbrecciature: lì la pietra è fresca, più chiara e senza patina
def pietra_colore(seme, k=0, lucida=False):
    """Pietra esposta: tinta della pietra scelta con la grana, patina più scura in basso, muschio sulle facce verticali basse e
    licheni a rosette sul piano (scansione del sedile); fratture fresche chiare dove è sbrecciata; posti lucidi se ci si siede."""
    base = PIE[k % len(PIE)]
    def f(P, N, c):
        cc = np.repeat(base[None, :], len(P), 0) * (1 + 0.07 * rumore(P, 18, 3, seme) + 0.05 * rumore(P, 120, 2, seme + 1))[:, None]
        if MATP in STR["pietre"]["grana_a_cristalli"]:   # grana a cristalli: puntini chiari e scuri fitti, non chiazze
            gr = rumore(P, 380, 1, seme + 2); cc = cc * (1 + 0.16 * np.sign(gr) * smooth(0.25, 0.6, np.abs(gr)))[:, None]
        cc = mescola(cc, smooth(Z0 + 0.45, Z0, P[:, 2]), TIN["sporco_al_piede"], 0.45 * min(1, KC))
        cc = cc * (1 - 0.12 * min(1, KC) * smooth(0.0, -0.8, N[:, 2]))[:, None]                    # sotto, all'ombra, più scura
        if SCHEGGE:
            C = np.array([s[:3] for s in SCHEGGE]); Rr = np.array([s[3] for s in SCHEGGE]); d, i = cKDTree(C).query(P)
            fr = smooth(Rr[i] * 1.15, Rr[i] * 0.85, d)
            cc = mescola(cc, fr, base * 1.18 + 0.02, 0.8)
        else: fr = np.zeros(len(P))
        if lucida: cc = mescola(cc, posti_lucidi(P, N), base * 1.12, 0.6)
        if LIC:
            m, gi, orlo = rosette(P, N, seme + 3, min(1.2, LIC) * 0.6, 1.0); m = m * (1 - fr) * (1 - (posti_lucidi(P, N) if lucida else 0))
            cc = mescola(cc, m * (~gi), TIN["lichene_verde"], 0.5); cc = mescola(cc, m * gi, TIN["lichene_giallo"], 0.45)
            cc = mescola(cc, muschio(P, N, seme + 8, LIC) * (1 - fr), TIN["muschio"], 0.85)
        return cc
    return f
def pietra_loc(seme, amp=0.004, freq=9):
    def f(P, N): return P + N * (amp * rumore(P, freq, 4, seme) + 0.0012 * rumore(P, 60, 2, seme + 1))[:, None]
    return f
def masso(c, r, sq, seme, sud=3):
    """Pietra di appoggio sbozzata: un ellissoide schiacciato coi lati spianati a colpi (piani di taglio casuali)."""
    bm = sfera(c, r, sq, sud); rg = np.random.default_rng(seme); cc = np.asarray(c, float)
    piani = [(rg.normal(0, 1, 3), rg.uniform(0.55, 0.85)) for _ in range(7)]
    for v in bm.verts:
        p = np.array(v.co) - cc
        for nrm, d in piani:
            nrm = nrm / np.linalg.norm(nrm); s = p @ nrm; lim = d * r * np.linalg.norm(np.asarray(sq) * nrm)
            if s > lim: p = p - nrm * (s - lim)
        v.co = Vector(tuple(p + cc))
    return bm
def adatta(bm, zb, zt):
    """Stira la pietra in verticale perché tocchi davvero sotto (zb) e sopra (zt): i piani di taglio di masso la accorciano."""
    Z = np.array([v.co.z for v in bm.verts]); z0, z1 = Z.min(), Z.max()
    for v in bm.verts: v.co.z = zb + (v.co.z - z0) * (zt - zb) / (z1 - z0)
    return bm
def irregolare(bm, seme, amp_xy=0.02, amp_z=0.012):
    """Lastra spaccata, non segata: contorno che ondeggia piano, spessore che cambia, faccia di sotto grezza."""
    P = np.array([v.co[:] for v in bm.verts]); zc = (P[:, 2].min() + P[:, 2].max()) / 2
    dx = amp_xy * rumore(P * [1, 1, 0], 2.2, 3, seme); dy = amp_xy * rumore(P * [1, 1, 0], 2.2, 3, seme + 1)
    dz = amp_z * rumore(P * [1, 1, 0], 3.0, 3, seme + 2) * (P[:, 2] < zc) + 0.004 * rumore(P * [1, 1, 0], 6, 2, seme + 3) * (P[:, 2] >= zc)
    for v, a, b, c in zip(bm.verts, dx, dy, dz): v.co.x += a; v.co.y += b; v.co.z += c
    return bm
def sbreccia(bm, x0, x1, y0, y1, z0, z1, quanti, seme, angolo=False):
    """Sbrecciature come nella lastra della scansione: scaglie a conchiglia lungo gli spigoli alti; con angolo, un angolo rotto."""
    rg = np.random.default_rng(seme); tagli = []
    for _ in range(quanti):
        lato = rg.integers(0, 4)
        if lato == 0: cx, cy = rg.uniform(x0, x1), y0
        elif lato == 1: cx, cy = rg.uniform(x0, x1), y1
        elif lato == 2: cx, cy = x0, rg.uniform(y0, y1)
        else: cx, cy = x1, rg.uniform(y0, y1)
        cz = z1 if rg.random() < 0.7 else z0; r = rg.uniform(0.012, 0.035) * (0.6 + 0.6 * min(1.5, SBR or 0.5))
        tagli.append(sfera((cx, cy, cz), r, (rg.uniform(1.2, 2.2), rg.uniform(1.0, 1.6), rg.uniform(0.5, 0.8)), 2)); SCHEGGE.append((cx, cy, cz, r * 1.6))
    if angolo:
        sx = x0 if rg.random() < 0.5 else x1; sy = y0 if rg.random() < 0.6 else y1; r = rg.uniform(0.07, 0.13)
        t = masso((sx, sy, (z0 + z1) / 2 + rg.uniform(-0.02, 0.03)), r, (1.2, 1.0, 1.4), seme + 5, 2); tagli.append(t); SCHEGGE.append((sx, sy, (z0 + z1) / 2, r * 1.3))
        difetto("pietra", "un angolo della lastra rotto, a frattura fresca e chiara", "scansione della lastra su pietre (terrielsimmons)")
    return sottrai(bm, tagli) if tagli else bm

# ---------------------------------------------------------------- sezione del piano: bordo vivo, smussato o a toro
def sezione(yf, yb, z0, z1, bordo, legno_piano=False):
    """Profilo (y, z) del piano: davanti a yf (verso -Y), dietro a yb."""
    t = z1 - z0
    if bordo == "spigolo_vivo": return [(yf, z0), (yb, z0), (yb, z1), (yf, z1)]
    if bordo == "smussato_dall_uso":   # l'uso arrotonda la costa davanti sopra, molto più di quella dietro
        r = min(0.025, t * 0.45); pts = [(yf + 0.004, z0), (yb, z0), (yb, z1 - 0.004), (yb - 0.004, z1)]
        for a in np.linspace(math.pi / 2, math.pi, 7): pts.append((yf + r + r * math.cos(a), z1 - r + r * math.sin(a)))
        return pts
    r = t / 2; ry = r if not legno_piano else min(r, 0.022)   # toro: la costa davanti a mezzo tondo (sul legno più schiacciato)
    pts = [(yb, z0), (yb, z1)]
    for a in np.linspace(math.pi / 2, 3 * math.pi / 2, 13): pts.append((yf + ry + ry * math.cos(a), z0 + r + r * math.sin(a)))
    return pts
def prisma_yz(pts, x0, x1, nx=None):
    """Prisma dal profilo (y, z) esteso lungo X, con sezioni intermedie (per il rumore e per i nodi)."""
    n = nx or max(2, int((x1 - x0) / 0.05) + 1); xs = np.linspace(x0, x1, n); bm = bmesh.new(); an = []
    for x in xs: an.append([bm.verts.new((float(x), float(y), float(z))) for y, z in pts])
    k = len(pts)
    for A, B in zip(an, an[1:]):
        for i in range(k): bm.faces.new((A[i], A[(i + 1) % k], B[(i + 1) % k], B[i]))
    bm.faces.new(an[0][::-1]); bm.faces.new(an[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm

# ---------------------------------------------------------------- muro della facciata dietro
YM = None
def muro(yb):
    """Facciata di una casa dietro la panca: muratura di pietre o mattoni, zoccolo sporco al piede."""
    global YM
    YM = yb; LW = max(4.2, L + 2.4); HW = 3.2
    TM = "pietre" if RR.random() < 0.65 else "mattoni"
    def m_loc(P, N):
        d, *_ = G.rilievo_muratura(P[:, 0] + 4, P[:, 2], TM, 601, P); return P + N * (d * (N[:, 1] < -0.6))[:, None]
    def m_col(P, N, c):
        cc = G.colore_muratura(c, *G.rilievo_muratura(P[:, 0] + 4, P[:, 2], TM, 601, P)[1:], TM, P)
        return mescola(cc, smooth(Z0 + 0.6, Z0, P[:, 2] + 0.08 * rumore(P, 6, 3, 602)), TIN["sporco_al_piede"], 0.55)
    oggetto("muro_facciata", scatola(-LW / 2, LW / 2, yb, yb + 0.5, Z0 - 0.12, Z0 + HW), PIE[0], vox=0.008, locale=m_loc, extra=m_col)
    unisci("muro_facciata", "suolo"); estendi(-LW / 2 - 0.3, LW / 2 + 0.3, EXT[2], yb + 0.6)
    difetto("posto", f"contro la facciata di una casa ({TM}), sporca al piede", "posto della scheda delle variabili")

# ---------------------------------------------------------------- tipi
def asse_seduta(nome, x0, x1, yf, yb, z1, t, seme, bordo=None, crepa=None):
    """L'asse del sedile, coi nodi; con crepa, l'asse spaccata da una testa e fermata da una graffa (caso d'uso)."""
    bm = prisma_yz(sezione(yf, yb, z1 - t, z1, bordo or BOR, legno_piano=True), x0, x1)
    nodi(seme, x0, x1, int(2 + RR.integers(0, 4)))
    rgc = np.random.default_rng(seme + 50); nc = int((1 + 4 * min(1.5, SPA or 0)) if SPA else 0)
    CREPE = []
    for k_ in range(nc):
        xa_, xb_ = sorted(rgc.uniform(x0, x1, 2))
        if k_ % 2 == 0:                                   # metà partono da una testa, come le fessure vere
            if rgc.random() < 0.5: xa_ = x0 - 0.01
            else: xb_ = x1 + 0.01
        CREPE.append((rgc.uniform(yf + 0.03, yb - 0.03), xa_, xb_, rgc.uniform(0.0008, 0.0016)))
    def crepe(P, N):
        """Fessure da ritiro come nell'asse della scansione: righe sottili e quasi dritte lungo la vena, sul piano e sulle
        teste; non sulle coste, che restano integre."""
        out = np.zeros(len(P)); sopra = smooth(0.6, 0.85, N[:, 2])
        for yc, xa, xb, w in CREPE:
            d = np.abs(P[:, 1] - yc - 0.002 * np.sin(P[:, 0] * 7 + yc * 50))
            lungo = smooth(xa, xa + 0.05, P[:, 0]) * smooth(xb, xb - 0.05, P[:, 0])
            out = np.maximum(out, (1 - smooth(w * 0.5, w * 1.6, d)) * lungo * sopra)
        return out
    def loc(P, N):
        P = P - N * (0.004 * crepe(P, N))[:, None] + N * (0.0006 * rumore(P * [0.2, 1, 1], 40, 2, seme))[:, None]
        if crepa:   # spaccatura dalla testa: solco che attraversa lo spessore, aperto verso la testa
            xc, yc, lu = crepa; dx = (P[:, 0] - xc) * np.sign(x1 - xc if xc < (x0 + x1) / 2 else x0 - xc)
            dentro = smooth(lu, lu * 0.6, dx) * smooth(-0.01, 0.0, dx)
            ww = 0.0015 + 0.004 * smooth(lu, 0, dx)
            m = (1 - smooth(ww * 0.4, ww, np.abs(P[:, 1] - yc - 0.004 * np.sin(P[:, 0] * 31)))) * dentro
            P = P - N * (0.03 * m)[:, None]
        return P
    SEDUTE.append((x0, x1, yf, yb, z1))
    base = legno_colore(seme, nodo=(seme, (yf + yb) / 2, z1 - t / 2, (yb - yf) / 2))
    def col(P, N, c):   # teste dell'asse: anelli ad arco (asse tagliata di fianco al midollo, che sta sotto)
        cc = mescola(base(P, N, c), crepe(P, N), TIN["trave_scura"] * 0.5, 0.9); rr_ = np.hypot(P[:, 1] - (yf + yb) / 2 * 0.7, P[:, 2] - (z1 - t - 0.25)) * (1 + 0.03 * rumore(P, 9, 2, seme))
        tc = mescola(cc, np.ones(len(P)), TIN["testa_legno"], 0.55) * (0.9 + 0.1 * (0.5 + 0.5 * np.sin(rr_ * 2 * math.pi / 0.004)))[:, None]
        return mix(cc, smooth(0.6, 0.85, np.abs(N[:, 0])) * smooth(min(abs(x0), abs(x1)) - 0.02, min(abs(x0), abs(x1)), np.abs(P[:, 0])), tc)
    return legno_(nome, bm, 0, extra=col, locale=loc, vox=0.003)
def graffa(nome, xc, yc, z, larg=0.09, sotto=None):
    """Graffa di ferro a U battuta a cavallo della crepa, con le punte nel legno."""
    p0 = np.array([xc, yc - larg / 2, z - 0.03]); p1 = np.array([xc, yc - larg / 2, z + 0.004]); p2 = np.array([xc, yc + larg / 2, z + 0.004]); p3 = np.array([xc, yc + larg / 2, z - 0.03])
    bm = fondi([asta([p0, p1], 0.008, 0.008), asta([p1, p2], 0.014, 0.005), asta([p2, p3], 0.008, 0.008)])
    ferro(nome, bm); RUGGINI.append((xc, yc, z, 0.03))
    if sotto: unisci(nome, sotto)
    difetto("riparazione", "asse spaccata da una testa, tenuta con una graffa di ferro", "uso delle panche di legno all'aperto (canonico)")

def ceppo(nome, x, y, z_top, r, seme, corteccia=False):
    """Ceppo tondo come nella scansione: un po' rastremato e storto, senza corteccia (o con qualche lembo), spacchi radiali in
    testa e un taglio lungo il fianco; piantato nel suolo."""
    rg = np.random.default_rng(seme); zb = zq(x, y) - 0.06; prof = [(0.001, zb)]
    for k in range(9):
        z = zb + (z_top - zb) * k / 8; prof.append((r * (1.04 - 0.06 * k / 8) * (1 + 0.02 * math.sin(k * 1.7 + seme)), z))
    prof.append((r * 0.97, z_top)); prof.append((0.001, z_top))
    bm = muovi(rivolta(prof, 40), None, (x, y, 0))
    taglio_a = rg.uniform(0, 2 * math.pi)
    def loc(P, N):
        P = spacchi_radiali(seme, x, y, z_top, r)(P, N)
        a = np.arctan2(P[:, 1] - y, P[:, 0] - x); da = np.abs((a - taglio_a + math.pi) % (2 * math.pi) - math.pi) * r
        m = (1 - smooth(0.002, 0.006, da)) * smooth(zb + 0.08, zb + 0.2, P[:, 2]) * smooth(z_top - 0.02, z_top - 0.12, P[:, 2]) * min(1, (SPA or 0.4) * 1.5)
        P = P - N * (0.02 * m)[:, None]
        return P + N * (0.0025 * rumore(P * [1, 1, 0.2], 30, 2, seme))[:, None]                    # fibra lungo il fusto
    base = legno_colore(seme, piede=zq(x, y))
    def col(P, N, c):
        cc = base(P, N, c)
        if corteccia:     # qualche lembo di corteccia rimasto in basso, col bordo strappato
            m = smooth(0.1, 0.35, rumore(P, 9, 3, seme + 4) + 0.6 * smooth(z_top, zb, P[:, 2]) - 0.3) * smooth(0.6, 0.3, np.abs(N[:, 2]))
            cc = mescola(cc, m, TIN["corteccia_quercia"], 0.9)
        return colore_testa_e_fianco(lambda P_, N_, c_: cc, x, y, z_top, seme)(P, N, c)
    legno_(nome, bm, 2, extra=col, locale=loc, vox=0.0035)
    impronta(f"impronta_{nome}", x, y, r + 0.04, r + 0.04, nome)
    return nome

SEDILE = None
def fai_asse_su_ceppi():
    global SEDILE
    yf, yb = -D / 2, D / 2; sp = float(RR.uniform(0.12, 0.28)); r = float(RR.uniform(0.12, 0.165)); xs = (-L / 2 + sp + r, L / 2 - sp - r)
    crepa = None
    if ROTTA: lato = 1 if RR.random() < 0.5 else -1; crepa = (lato * L / 2, float(RR.uniform(-D * 0.2, D * 0.2)), float(RR.uniform(0.3, 0.55)))
    SEDILE = asse_seduta("asse", -L / 2, L / 2, yf, yb, ZS, TA, 101, crepa=crepa)
    cort = MATL in STR["legni_coi_lembi_di_corteccia"]["valori"] or RR.random() < STR["legni_coi_lembi_di_corteccia"]["probabilita_altri"]
    for k, x in enumerate(xs):
        zt = ZS - TA + 0.004
        if ROTTA and k == (0 if (crepa or (0,))[0] > 0 else 1):     # un ceppo più corto, rincalzato con una pietra piatta
            zt2 = zt - float(RR.uniform(0.03, 0.05))
            n = ceppo(f"ceppo_{k + 1}", x, 0.0, zt2, r, 110 + k, cort)
            pietra_("rincalzo_ceppo", adatta(masso((x + 0.02, 0.01, (zt + zt2) / 2), r * 0.9, (1.0, 0.8, 0.3), 115, 3), zt2 - 0.006, zt + 0.006), pietra_colore(115, 1), pietra_loc(115, 0.0015))
            unisci("rincalzo_ceppo", n, "asse")
            difetto("rincalzo", "un ceppo più corto, con una pietra piatta infilata sotto l'asse", "scansione della lastra su pietre (pietre di rincalzo)")
        else:
            n = ceppo(f"ceppo_{k + 1}", x, 0.0, zt, r, 110 + k, cort); unisci(n, "asse")
    if crepa: graffa("graffa", crepa[0] - np.sign(crepa[0]) * 0.12, crepa[1], ZS, sotto="asse")
    difetto("forma", f"asse da {TA * 100:.0f} cm che sporge {sp * 100:.0f} cm oltre i ceppi", "scansione dell'asse su ceppi (zdenkoroman)")

def fai_quattro_gambe():
    global SEDILE
    yf, yb = -D / 2, D / 2; t = max(TA, 0.07); crepa = None
    if ROTTA: lato = 1 if RR.random() < 0.5 else -1; crepa = (lato * L / 2, 0.0, float(RR.uniform(0.25, 0.45)))
    SEDILE = asse_seduta("asse", -L / 2, L / 2, yf, yb, ZS, t, 201, crepa=crepa)
    rg_ = float(RR.uniform(0.026, 0.034)); xin = L / 2 - float(RR.uniform(0.18, 0.3)); div = float(RR.uniform(0.07, 0.12))
    for j, sx in enumerate((-1, 1)):
        for k, sy in enumerate((-1, 1)):
            xa, ya = sx * xin, sy * (D / 2 - 0.07); xb, yb_ = xa + sx * div * 0.6, ya + sy * div
            zb = zq(xb, yb_) - 0.04; nome = f"gamba_{j + 1}_{k + 1}"
            bm = asta([(xb, yb_, zb), (xa, ya, ZS + 0.002)], rg_ * 2.1, rg_ * 2.1, rg_ * 1.9, rg_ * 1.9, tondo=True, n_t=12)
            testa = anelli_testa(xa, ya, 210 + j * 2 + k)
            base = legno_colore(210 + j * 2 + k, piede=zq(xb, yb_))
            def col(P, N, c, base=base, testa=testa):   # in cima la testa della gamba col cuneo, a filo del piano
                cc = base(P, N, c); return mix(cc, smooth(ZS - 0.006, ZS - 0.001, P[:, 2]) * smooth(0.5, 0.8, N[:, 2]), testa(P, N, c))
            legno_(nome, bm, 2, extra=col, locale=spacchi(210 + j * 2 + k, 2, 0.3), vox=0.003)
            oggetto(f"cuneo_{j + 1}_{k + 1}", scatola(xa - rg_ * 0.9, xa + rg_ * 0.9, ya - 0.003, ya + 0.003, ZS - 0.03, ZS + 0.0025), TIN["trave_scura"], vox=0.0015)
            unisci(f"cuneo_{j + 1}_{k + 1}", nome); unisci(nome, "asse"); impronta(f"impronta_{nome}", xb, yb_, 0.05, 0.05, nome)
    if crepa: graffa("graffa", crepa[0] - np.sign(crepa[0]) * 0.1, 0.0, ZS, sotto="asse")
    difetto("forma", "gambe divaricate infilate in fori passanti, fermate in testa da un cuneo", "panche di piazza (canonico)")

def fai_lastra():
    global SEDILE
    yf, yb = -D / 2, D / 2; t = TL; z1 = ZS; z0 = z1 - t
    tilt = float(RR.uniform(0.006, 0.02)) * (1 if RR.random() < 0.5 else -1) if STATO != "nuova" else 0.0
    # contorno un po' irregolare: lastra spaccata, non segata
    rg = np.random.default_rng(301); n = 16
    pts = []
    for k in range(n):
        u = k / n
        if u < 0.25: x, y = -L / 2 + L * (u / 0.25), yf
        elif u < 0.5: x, y = L / 2, yf + D * ((u - 0.25) / 0.25)
        elif u < 0.75: x, y = L / 2 - L * ((u - 0.5) / 0.25), yb
        else: x, y = -L / 2, yb - D * ((u - 0.75) / 0.25)
        pts.append((x + rg.normal(0, 0.012), y + rg.normal(0, 0.008)))
    bm = prisma_yz(sezione(yf, yb, z0, z1, BOR), -L / 2, L / 2)
    if BOR == "spigolo_vivo":   # la lastra a spacco ha le coste smussate dal tempo, non vive come una tavola
        bm = prisma_yz([(yf + 0.012, z0), (yb - 0.01, z0), (yb, z0 + 0.012), (yb, z1 - 0.01), (yb - 0.01, z1), (yf + 0.008, z1), (yf, z1 - 0.008), (yf, z0 + 0.012)], -L / 2, L / 2)
    bm = irregolare(bm, 302)
    if SBR: bm = sbreccia(bm, -L / 2, L / 2, yf, yb, z0, z1, int(4 + 8 * min(1.5, SBR)), 305, angolo=ROTTA)
    for v in bm.verts: v.co.z += tilt * v.co.x / (L / 2)
    SEDUTE.append((-L / 2, L / 2, yf, yb, z1))
    SEDILE = pietra_("lastra", bm, pietra_colore(301, 0, lucida=True), pietra_loc(301, 0.004), vox=0.005, smusso=0.006 if BOR == "spigolo_vivo" else 0.003)
    # appoggi: due (o tre) pietre sbozzate sotto, schiacciate dal peso, un po' affondate
    npie = 3 if L > 1.8 else 2
    xs = np.linspace(-L / 2 + 0.28, L / 2 - 0.28, npie)
    for k, x in enumerate(xs):
        if ROTTA and k == npie - 1 and RR.random() < 0.7: continue      # una pietra è scivolata via: al suo posto i rincalzi
        zb = zq(x, 0) - 0.05; zt = z0 + tilt * x / (L / 2) + 0.012; hz = (zt - zb) / 2; rx = float(RR.uniform(0.15, 0.22)); ry = D * float(RR.uniform(0.38, 0.5))
        nm = pietra_(f"pietra_{k + 1}", adatta(masso((x, float(RR.uniform(-0.02, 0.02)), zb + hz), 1.0, (rx, ry, hz), 310 + k), zb, zt), pietra_colore(310 + k, k + 1), pietra_loc(310 + k, 0.004))
        unisci(nm, "lastra"); impronta(f"impronta_pietra_{k + 1}", x, 0, rx + 0.04, ry + 0.04, nm)
    if ROTTA or (STATO != "nuova" and RR.random() < 0.5):
        # pietre di rincalzo infilate sotto un capo (scansione della lastra su pietre)
        x = xs[-1] if ROTTA else xs[0] + 0.12; zt = z0 + tilt * x / (L / 2)
        prec = None
        for j in range(3 if ROTTA else 2):
            zz0 = zq(x, 0) - 0.01 if j == 0 else ztop_; hh = ((zt + 0.006) - zz0) / (3 - j if ROTTA else 2 - j)
            rx, ry = float(RR.uniform(0.07, 0.12)), float(RR.uniform(0.06, 0.1))
            ztop_ = zz0 + hh * 1.08
            nm = pietra_(f"rincalzo_{j + 1}", adatta(masso((x + RR.uniform(-0.015, 0.015), RR.uniform(-0.015, 0.015), zz0 + hh / 2), 1.0, (rx, ry, hh * 0.62), 320 + j), zz0 - 0.004, ztop_), pietra_colore(320 + j, 2 + j), pietra_loc(320 + j, 0.0015))
            if j == 0: impronta("impronta_rincalzo", x, 0, 0.16, 0.14, nm)
            else: unisci(nm, prec)
            prec = nm
        unisci(prec, "lastra")
        difetto("rincalzo", "pietre piatte di rincalzo infilate sotto un capo della lastra", "scansione della lastra su pietre (terrielsimmons)")
    difetto("forma", f"lastra di {MATP} spessa {t * 100:.0f} cm su pietre sbozzate{', appena inclinata' if tilt else ''}", "scansioni della lastra e del sedile di pietra")

def fai_murata():
    global SEDILE
    yb = D / 2; yf = -D / 2; muro(yb)
    t = TL; z0 = ZS - t
    TM = "pietre"
    def b_loc(P, N):
        d, *_ = G.rilievo_muratura(P[:, 0] * 1.0 + 2, P[:, 2] * 1.0, TM, 401, P); return P + N * (d * (N[:, 1] < -0.6))[:, None]
    def b_col(P, N, c):
        cc = G.colore_muratura(c, *G.rilievo_muratura(P[:, 0] + 2, P[:, 2], TM, 401, P)[1:], TM, P)
        cc = mescola(cc, smooth(Z0 + 0.3, Z0, P[:, 2]), TIN["sporco_al_piede"], 0.5)
        return mescola(cc, muschio(P, N, 402, LIC) if LIC else np.zeros(len(P)), TIN["muschio"], 0.8)
    rient = float(RR.uniform(0.03, 0.06))      # il dado murato sta un po' indietro rispetto alla lastra che sporge
    USA["pietra"] = True
    oggetto("dado_murato", scatola(-L / 2 + 0.02, L / 2 - 0.02, yf + rient, yb + 0.03, Z0 - 0.08, z0 + 0.006), PIE[1], vox=0.006, locale=b_loc, extra=b_col)
    unisci("dado_murato", "suolo", "muro_facciata")
    bm = prisma_yz(sezione(yf, yb + 0.02, z0, ZS, BOR), -L / 2, L / 2)
    if SBR: bm = sbreccia(bm, -L / 2, L / 2, yf, yb, z0, ZS, int(3 + 6 * min(1.5, SBR)), 405, angolo=ROTTA)
    SEDUTE.append((-L / 2, L / 2, yf, yb, ZS))
    SEDILE = pietra_("lastra", bm, pietra_colore(403, 0, lucida=True), pietra_loc(403, 0.002), vox=0.0045, smusso=0.003)
    unisci("lastra", "dado_murato", "muro_facciata")
    if LUSSO >= 0.45 and BOR == "sagomato_a_toro":   # alle teste le spallette a voluta delle panche di via dei palazzi
        for k, sx in enumerate((-1, 1)):
            x = sx * (L / 2 - 0.04)
            rz = float(RR.uniform(0.17, 0.24))   # testata a quarto di cerchio: alta dietro, scende fino alla costa davanti
            prof = [(yf + rient, Z0 - 0.06), (yb, Z0 - 0.06), (yb, ZS + 0.03 + rz)]
            for a_ in np.linspace(math.pi / 2, 0, 10)[1:]: prof.append((yb - (yb - yf + 0.01) * math.cos(a_), ZS + 0.03 + rz * math.sin(a_)))
            prof += [(yf - 0.01, ZS - TL), (yf + rient, ZS - TL)]
            pietra_(f"spalletta_{k + 1}", prisma_yz(prof, x - 0.04, x + 0.04, 3), pietra_colore(410 + k, 0), pietra_loc(410 + k, 0.0015), vox=0.004)
            unisci(f"spalletta_{k + 1}", "lastra", "muro_facciata")
        difetto("decoro", "spallette a voluta alle teste, come le panche di via dei palazzi", "panche di via di Firenze (palazzi Medici, Strozzi, Rucellai)")
    difetto("forma", f"panca di via murata: dado di pietre e lastra di {MATP} {'col bordo a toro' if BOR == 'sagomato_a_toro' else ''}", "panche di via lungo le facciate (canonico)")

def fai_attorno_albero():
    global SEDILE
    info = prendi_albero("albero", 0.0, 0.0)
    rp = (info or {}).get("r_piede", 0.35); rs = (info or {}).get("r_seduta", 0.3)
    NS = 8 if LUSSO >= 0.45 else 6; ri = max(rs + 0.1, rp + 0.04); ro = ri + D
    pietra_ring = LUSSO >= 0.6 or (LUSSO >= 0.5 and RR.random() < 0.5)
    angs = [2 * math.pi * k / NS + math.pi / NS for k in range(NS)]
    poli = lambda r, a: (r * math.cos(a) / math.cos(math.pi / NS), r * math.sin(a) / math.cos(math.pi / NS))
    if pietra_ring:
        # anello di muratura a gradino con la lastra sopra, a segmenti
        bms = []
        for k in range(NS):
            a0, a1 = angs[k], angs[(k + 1) % NS]
            q = [poli(ri + 0.03, a0), poli(ro - 0.04, a0), poli(ro - 0.04, a1), poli(ri + 0.03, a1)]
            bms.append(prisma(q, Z0 - 0.08, ZS - TL + 0.006))
        USA["pietra"] = True
        oggetto("anello_murato", fondi(bms), PIE[1], vox=0.006,
                locale=lambda P, N: P + N * (G.rilievo_muratura(np.arctan2(P[:, 1], P[:, 0]) * ro + 7, P[:, 2], "pietre", 501, P)[0] * (np.abs(N[:, 2]) < 0.4))[:, None],
                extra=lambda P, N, c: mescola(G.colore_muratura(c, *G.rilievo_muratura(np.arctan2(P[:, 1], P[:, 0]) * ro + 7, P[:, 2], "pietre", 501, P)[1:], "pietre", P), smooth(Z0 + 0.3, Z0, P[:, 2]), TIN["sporco_al_piede"], 0.5))
        unisci("anello_murato", "suolo")
        for k in range(NS):
            a0, a1 = angs[k], angs[(k + 1) % NS]
            q = [poli(ri, a0), poli(ro, a0), poli(ro, a1), poli(ri, a1)]
            bm = prisma(q, ZS - TL, ZS); bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=4, use_grid_fill=True)
            if SBR and k % 3 == 0:
                cx, cy = poli(ro, (a0 + a1) / 2); r = float(RR.uniform(0.02, 0.04)); bm = sottrai(bm, [sfera((cx, cy, ZS), r, (1.8, 1.8, 0.7), 2)]); SCHEGGE.append((cx, cy, ZS, r * 1.6))
            nm = pietra_(f"lastra_{k + 1}", bm, pietra_colore(510 + k, k, lucida=False), pietra_loc(510 + k, 0.0015), vox=0.0045, smusso=0.004)
            unisci(nm, "anello_murato")
        SEDILE = "lastra_1"
        difetto("forma", f"panca a {NS} lati attorno al tronco: anello di pietre con le lastre sopra", "panche di pietra attorno al tiglio di piazza (canonico)")
    else:
        # assi a trapezio su pioli: due pioli per angolo (dentro e fuori), le assi si toccano a quartabuono
        for k in range(NS):
            a0, a1 = angs[k], angs[(k + 1) % NS]
            q = [poli(ri, a0), poli(ro, a0), poli(ro, a1), poli(ri, a1)]
            bm = prisma(q, ZS - TA, ZS); bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=5, use_grid_fill=True)
            nm = legno_(f"asse_{k + 1}", bm, 0, extra=legno_colore(520 + k), locale=spacchi(520 + k, 0, 0.4), vox=0.0035)
            if k: unisci(nm, f"asse_{k}")
        unisci(f"asse_{NS}", "asse_1")
        for k, a in enumerate(angs):
            for j, r in enumerate((ri + 0.04, ro - 0.04)):
                x, y = poli(r, a); zb = zq(x, y) - 0.05; nm = f"piolo_{k + 1}_{j + 1}"
                legno_(nm, asta([(x, y, zb), (x, y, ZS - TA + 0.004)], 0.075, 0.075, tondo=True, n_t=12), 2, extra=legno_colore(540 + k * 2 + j, piede=zq(x, y)), locale=spacchi(540 + k * 2 + j, 2, 0.3), vox=0.003)
                unisci(nm, f"asse_{k + 1}", f"asse_{(k - 1) % NS + 1}"); impronta(f"impronta_{nm}", x, y, 0.06, 0.06, nm)
        for k in range(NS):                 # i posti sono sul mezzo di ogni asse
            a = (angs[k] + angs[(k + 1) % NS]) / 2
        SEDILE = "asse_1"
        difetto("forma", f"panca a {NS} lati attorno al tronco: assi a trapezio su pioli", "panca attorno al tiglio o all'olmo del paese (canonico)")
    estendi(-ro - 1.2, ro + 1.2, -ro - 1.2, ro + 1.2)
    if info: difetto("albero", f"{info['specie']} {info['eta']}, {info['alto']:.1f} m, dal generatore degli alberi", "albero della piazza")

def fai_mezzo_tronco():
    global SEDILE
    R0 = float(RR.uniform(0.2, 0.28)); zepp = (H - R0 * 1.35) > 0.06 and RR.random() < 0.7
    ztop = ZS if zepp else Z0 + R0 * 1.3 - 0.03          # a terra il tronco affonda un poco
    # sezioni lungo X: il piano spianato sta sopra il centro (il mezzo tronco è più di metà), sotto il ventre tondo
    n = int(L / 0.04) + 1; xs = np.linspace(-L / 2, L / 2, n); bm = bmesh.new(); an = []; m = 22
    for x in xs:
        rr_ = R0 * (1 - 0.06 * (x + L / 2) / L) * (1 + 0.015 * math.sin(x * 5.3))
        a0 = math.asin(0.3 + 0.05 * math.sin(x * 3))
        an.append([bm.verts.new((float(x), rr_ * math.cos(a), rr_ * math.sin(a))) for a in np.linspace(a0, -math.pi - a0, m + 1)])
    for A, B in zip(an, an[1:]):
        for i in range(m + 1): bm.faces.new((A[i], A[(i + 1) % (m + 1)], B[(i + 1) % (m + 1)], B[i]))
    bm.faces.new(an[0][::-1]); bm.faces.new(an[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    Pz = np.array([v.co[:] for v in bm.verts]); zmax = Pz[:, 2].max()
    for v in bm.verts: v.co.z += ztop - zmax
    ymax = np.abs(Pz[:, 1]).max()
    SEDUTE.append((-L / 2, L / 2, -ymax, ymax, ztop))
    def loc(P, N):
        P = spacchi(601, 0, 0.5)(P, N)
        zcen = ztop - R0 * 0.3; dy, dz = P[:, 1], P[:, 2] - zcen; rr_ = np.hypot(dy, dz); aa = np.arctan2(dz, dy)
        for sx in (-1, 1):   # teste: spacchi radiali dal midollo, aperti a cuneo verso il bordo (scansione)
            rgt = np.random.default_rng(605 + sx); testa = smooth(0.6, 0.85, sx * N[:, 0]); out = np.zeros(len(P))
            for ag, lu in zip(rgt.uniform(-math.pi, 0.3, 5), rgt.uniform(0.4, 1.0, 5)):
                da = np.abs((aa - ag + math.pi) % (2 * math.pi) - math.pi) * rr_; ww = 0.0015 + 0.006 * (rr_ / R0) * min(1.3, SPA or 0.4)
                out = np.maximum(out, (1 - smooth(ww * 0.4, ww, da)) * smooth(R0 * (1 - lu), R0 * (1 - lu) + 0.02, rr_))
            P = P - N * (0.016 * out * testa)[:, None]
        corteccia = (N[:, 2] < 0.6) & (P[:, 2] < ztop - 0.02)
        solchi = 0.009 * smooth(-0.1, 0.6, rumore(P * [0.12, 1, 1], 26, 3, 603))           # corteccia a solchi lungo il fusto
        return P - N * (solchi * corteccia)[:, None]
    base = legno_colore(601)
    def col(P, N, c):
        cc = base(P, N, c)
        cort = smooth(0.55, 0.3, N[:, 2]) * smooth(ztop - 0.015, ztop - 0.04, P[:, 2]) * smooth(0.8, 0.5, np.abs(N[:, 0]))
        cc = mescola(cc, cort, TIN["corteccia_quercia"], 0.9)
        cc = mescola(cc, cort * (1 - smooth(-0.1, 0.6, rumore(P * [0.12, 1, 1], 26, 3, 603))), TIN["trave_scura"], 0.5)
        for sx in (-1, 1):   # teste coi loro anelli
            t = smooth(0.6, 0.85, sx * N[:, 0]) * smooth(sx * L / 2 - 0.03, sx * L / 2, sx * P[:, 0])
            rr_ = np.hypot(P[:, 1], P[:, 2] - (ztop - R0 * 0.35))
            an_ = 0.5 + 0.5 * np.sin(rr_ * 2 * math.pi / 0.005)
            tc = mescola(cc, np.ones(len(P)), TIN["testa_legno"], 0.75) * (0.9 + 0.12 * an_)[:, None]
            cc = mix(cc, t, tc)
            cc = mescola(cc, t * smooth(R0 * 0.86, R0 * 0.93, rr_ * (1 + 0.04 * rumore(P, 12, 2, 607))), TIN["corteccia"], 0.95)   # l'orlo di corteccia sulla testa
        return cc
    SEDILE = legno_("mezzo_tronco", bm, 0, extra=col, locale=loc, vox=0.004)
    # spacchi radiali sulle teste (scansione): come solchi scuri sul colore della testa, già nella forma dei solchi lungo la vena
    zb_ = Pz[:, 2].min() + (ztop - zmax)
    if zepp:
        for k, sx in enumerate((-1, 1)):
            x = sx * (L / 2 - 0.3); zz = zq(x, 0)
            for j, sy in enumerate((-1, 1)):    # due zeppe a cuneo per lato, che tengono il tronco dritto
                y = sy * R0 * 0.55; hz = (zb_ + R0 * 0.3) - zz
                p = [(x - 0.07, y - sy * 0.0), (x + 0.07, y - sy * 0.0), (x + 0.07, y + sy * 0.12), (x - 0.07, y + sy * 0.12)]
                bmz = prisma_yz([(y, zz - 0.03), (y + sy * 0.14, zz - 0.03), (y + sy * 0.14, zz + 0.02), (y, zz + hz)] if sy > 0 else [(y + sy * 0.14, zz - 0.03), (y, zz - 0.03), (y, zz + hz), (y + sy * 0.14, zz + 0.02)], x - 0.06, x + 0.06, 3)
                nm = legno_(f"zeppa_{k + 1}_{j + 1}", bmz, 1, extra=legno_colore(620 + k * 2 + j), vox=0.003)
                unisci(nm, "mezzo_tronco"); impronta(f"impronta_zeppa_{k + 1}_{j + 1}", x, y + sy * 0.07, 0.09, 0.1, nm)
            # traversino sotto il ventre
            nm = legno_(f"traversino_{k + 1}", scatola(x - 0.05, x + 0.05, -R0 * 0.8, R0 * 0.8, zz - 0.03, zb_ + 0.01), 1, extra=legno_colore(630 + k), vox=0.0035)
            unisci(nm, "mezzo_tronco"); impronta(f"impronta_traversino_{k + 1}", x, 0, 0.09, R0 * 0.85, nm)
        difetto("forma", "mezzo tronco su due traversini con le zeppe", "mezzo tronco spianato (scansione parelaxel)")
    else:
        impronta("impronta_tronco", 0, 0, L / 2 + 0.03, R0 * 0.7, "mezzo_tronco")
        difetto("forma", "mezzo tronco posato a terra, un poco affondato", "mezzo tronco spianato (scansione parelaxel)")

# ---------------------------------------------------------------- spalliera di assi
def spalliera():
    yb = D / 2; xs = (-L / 2 + 0.22, L / 2 - 0.22); hp = ZS + float(RR.uniform(0.38, 0.5))
    for k, x in enumerate(xs):
        nm = legno_(f"ritto_spalliera_{k + 1}", asta([(x, yb + 0.032, zq(x, yb + 0.032) - 0.06), (x, yb + 0.032, hp)], 0.07, 0.06), 2,
                    extra=legno_colore(700 + k, piede=zq(x, yb)), locale=spacchi(700 + k, 2, 0.4), vox=0.0035)
        unisci(nm, SEDILE); impronta(f"impronta_ritto_{k + 1}", x, yb + 0.035, 0.06, 0.06, nm)
    z1 = hp - 0.02; z0 = z1 - float(RR.uniform(0.12, 0.16))
    bm = prisma_yz([(yb - 0.012, z0), (yb + 0.0, z0), (yb + 0.0, z1), (yb - 0.012, z1)], -L / 2 + 0.12, L / 2 - 0.12)
    nodi(710, -L / 2 + 0.12, L / 2 - 0.12, 2)
    legno_("schienale", bm, 0, extra=legno_colore(710, nodo=(710, yb + 0.01, (z0 + z1) / 2, 0.01)), locale=spacchi(710, 0, 0.4), vox=0.003)
    unisci("schienale", "ritto_spalliera_1", "ritto_spalliera_2")
    for k, x in enumerate(xs):       # due chiodi a testa larga per ritto
        for j, z in enumerate((z0 + 0.035, z1 - 0.035)):
            ferro(f"chiodo_{k + 1}_{j + 1}", sfera((x, yb - 0.0125, z), 0.008, (1, 0.45, 1), 1), vox=0.0012); unisci(f"chiodo_{k + 1}_{j + 1}", "schienale")
            RUGGINI.append((x, yb, z, 0.015))
    difetto("schienale", "spalliera: due ritti piantati dietro e un'asse traversa inchiodata", "panche con spalliera davanti alle case (canonico)")

# ---------------------------------------------------------------- costruzione
{"asse_su_ceppi": fai_asse_su_ceppi, "panca_a_quattro_gambe": fai_quattro_gambe, "lastra_su_pietre": fai_lastra,
 "panca_di_pietra_murata": fai_murata, "panca_attorno_all_albero": fai_attorno_albero, "mezzo_tronco": fai_mezzo_tronco}[TIPO]()
if SCH == "spalliera_di_assi": spalliera()
if MURO and TIPO != "panca_di_pietra_murata":
    gap = 0.02 if SCH == "il_muro_dietro" else float(RR.uniform(0.15, 0.3))
    muro(D / 2 + (0.06 if SCH == "spalliera_di_assi" else 0) + gap)
    if SCH == "il_muro_dietro" and TIPO == "lastra_su_pietre": unisci("muro_facciata", "suolo")
    if SCH == "il_muro_dietro": difetto("schienale", "la panca sta contro la facciata: la schiena va al muro", "schienale della scheda delle variabili")

# ---------------------------------------------------------------- cose posate sopra
ZTOP_SED = max(s[4] for s in SEDUTE) if SEDUTE else ZS
if SOP in ("cesta_posata", "sacco_posato", "brocca_e_boccali"):
    objs = prendi("sopra")
    if TIPO == "panca_attorno_all_albero":
        a = math.pi / (6 if LUSSO < 0.45 else 8) * 3; px, py = (D * 0.5 + 0.45) * math.cos(a), (D * 0.5 + 0.45) * math.sin(a)
    else: px, py = float(RR.uniform(-L * 0.3, L * 0.3)), float(RR.uniform(-0.03, 0.03))
    ext = posa_lib(objs, px, py, ZTOP_SED - 0.004, rot=float(RR.uniform(0, math.pi)), larg_max=D * 0.95 if SOP != "brocca_e_boccali" else None)
    if SOP == "brocca_e_boccali":
        b = prendi("sopra_boccale"); posa_lib(b, px + max(0.16, ext[0] * 0.5 + 0.08) * (1 if px < 0 else -1), py - 0.04, ZTOP_SED - 0.003, rot=float(RR.uniform(0, math.pi)))
    difetto("sopra", {"cesta_posata": "una cesta posata da chi si è seduto a riposare", "sacco_posato": "un sacco posato sulla panca",
                      "brocca_e_boccali": "una brocca e un boccale di chi beve all'ombra"}[SOP], "sopra della scheda delle variabili")

# ---------------------------------------------------------------- vicino
if VIC == "albero_che_fa_ombra":
    x, y = (L / 2 + float(RR.uniform(1.0, 1.6))) * (1 if RR.random() < 0.5 else -1), float(RR.uniform(0.6, 1.3))
    if MURO: y = min(y, (YM or 1) - 0.9)
    info = prendi_albero("vicino", x, y)
    estendi(x - 1.4, x + 1.4, y - 1.4, y + 1.4)
    if info: difetto("vicino", f"{info['specie']} {info['eta']} di fianco che fa ombra ({info['alto']:.1f} m)", "vicino della scheda delle variabili")
elif VIC == "paracarro_di_pietra":
    x = (L / 2 + float(RR.uniform(0.35, 0.6))) * (1 if RR.random() < 0.5 else -1); y = float(RR.uniform(-0.1, 0.15)); zz = zq(x, y)
    hpc = float(RR.uniform(0.45, 0.7)); r0 = float(RR.uniform(0.13, 0.18))
    prof = [(0.001, zz - 0.12), (r0 * 1.05, zz - 0.12), (r0, zz + hpc * 0.6), (r0 * 0.85, zz + hpc * 0.9)]
    for a in np.linspace(0, math.pi / 2, 6)[1:]: prof.append((r0 * 0.85 * math.cos(a) + 0.001, zz + hpc * 0.9 + r0 * 0.5 * math.sin(a)))
    bm = muovi(rivolta(prof, 32), None, (x, y, 0))
    if SBR:   # una scaglia sul bordo della testa, dove battono le ruote
        a_ = float(RR.uniform(0, 2 * math.pi)); cx_, cy_, cz_ = x + r0 * 0.85 * math.cos(a_), y + r0 * 0.85 * math.sin(a_), zz + hpc * 0.9
        bm = sottrai(bm, [sfera((cx_, cy_, cz_), 0.03, (1.6, 1.6, 0.7), 2)]); SCHEGGE.append((cx_, cy_, cz_, 0.045))
    pietra_("paracarro", bm, pietra_colore(801, 2), pietra_loc(801, 0.004))
    impronta("impronta_paracarro", x, y, r0 + 0.05, r0 + 0.05, "paracarro"); estendi(x - 0.5, x + 0.5, y - 0.5, y + 0.5)
    difetto("vicino", "un paracarro di pietra smussato in cima accanto alla panca", "vicino della scheda delle variabili")

# ---------------------------------------------------------------- felci all'ombra sotto (scansione del sedile di pietra)
if LIC and TIPO in ("lastra_su_pietre", "panca_di_pietra_murata", "asse_su_ceppi") and (ROTTA or POS == "sagrato" or RR.random() < 0.4) and TIPO != "panca_di_pietra_murata":
    rgf = np.random.default_rng(SEME_P + 901)
    for k in range(int(rgf.integers(2, 4))):
        cx, cy = float(rgf.uniform(-L * 0.25, L * 0.25)), float(rgf.uniform(-0.02, D * 0.3)); z0f = zq(cx, cy) - 0.005; bms = []
        for f in range(int(rgf.integers(4, 7))):
            a = rgf.uniform(0, 2 * math.pi); lu = rgf.uniform(0.16, min(0.3, H - TA - 0.08)); cur = rgf.uniform(0.4, 0.8)
            pts = [np.array([cx + math.cos(a) * lu * t * 0.7, cy + math.sin(a) * lu * t * 0.7, z0f + lu * (t * 1.0 - cur * t * t * 0.9)]) for t in np.linspace(0, 1, 9)]
            bms.append(tubo(pts, np.linspace(0.0025, 0.0012, 9), 5))
            for i in range(2, 9):    # pinnule: foglioline strette ai due lati della costa, più corte verso la punta
                p = pts[i]; tg = pts[i] - pts[i - 1]; tg /= np.linalg.norm(tg); lat = np.cross(tg, [0, 0, 1.0]); lat /= np.linalg.norm(lat)
                lp = 0.045 * (1 - (i - 2) / 8)
                for s in (-1, 1):
                    q = p + lat * s * lp + tg * lp * 0.35 + np.array([0, 0, -0.004])
                    bms.append(asta([p, q], 0.012 * (1 - (i - 2) / 9), 0.0016, 0.003, 0.0012, su=tuple(np.cross(lat, tg) if np.cross(lat, tg)[2] > 0 else -np.cross(lat, tg)), passo=0.01))
        oggetto(f"felce_{k + 1}", fondi(bms), TIN["muschio"] * 0.8 + TIN["erba"] * 0.4, vox=0.0016,
                extra=lambda P, N, c: c * (0.8 + 0.3 * smooth(-0.5, 0.6, rumore(P, 40, 2, 905)))[:, None])
        impronta(f"impronta_felce_{k + 1}", cx, cy, 0.04, 0.04, f"felce_{k + 1}")
    difetto("felci", "felci all'ombra sotto la panca", "scansione del sedile di pietra (terrielsimmons)")

# ---------------------------------------------------------------- suolo
xm, xM, ym, yM = EXT
bm = griglia(np.arange(xm, xM + 1e-6, 0.025), np.arange(ym, yM + 1e-6, 0.025), quota)
for f in bm.faces: f.normal_flip()
def colore_suolo(P, N, c):
    X, Y = P[:, 0], P[:, 1]
    sotto = smooth(0.25, 0.0, np.maximum(np.abs(X) - L / 2, np.abs(Y) - D / 2)) if TIPO != "panca_attorno_all_albero" else smooth(0.4, 0.0, np.hypot(X, Y) - (D + 0.5))
    if POS != "sagrato":
        u, v = X / 0.105, Y / 0.105; iu = np.floor(u); iv = np.floor(v + 0.5 * (iu % 2)); fu = u - iu - 0.5; fv = v + 0.5 * (iu % 2) - iv - 0.5
        cell = np.sin(iu * 12.9898 + iv * 78.233) * 43758.5453 % 1
        dd = np.hypot(fu * (0.85 + 0.3 * cell), fv * (1.15 - 0.3 * cell)) / (0.42 + 0.05 * cell)
        c = mescola(c, np.ones(len(P)), TIN["ciottolo"], 0.85); c = mescola(c, cell, TIN["ciottolo_scuro"], 0.6)
        c = mescola(c, smooth(0.8, 1.0, dd), TIN["fango"], 0.85)
        c = mescola(c, smooth(0.9, 1.05, dd) * sotto * smooth(0.2, 0.6, rumore(P, 9, 3, 851)), TIN["erba"], 0.6)   # fili d'erba nelle fughe dove non si calpesta
        if LIC: c = mescola(c, smooth(0.85, 1.05, dd) * sotto, TIN["muschio"], 0.5)
        return c
    c = mescola(np.repeat(TIN["erba"][None, :], len(P), 0), 0.25 + 0.2 * rumore(P, 0.6, 3, 852), TIN["erba_secca"], 0.8) * (1 + 0.08 * rumore(P, 7, 3, 853))[:, None]
    davanti = smooth(0.0, 0.25, -Y - D / 2) * smooth(0.9, 0.3, -Y - D / 2) * smooth(L / 2 + 0.2, L / 2 - 0.1, np.abs(X))
    return mescola(c, davanti * smooth(-0.2, 0.5, rumore(P, 5, 3, 854) + 0.4), TIN["fango"], 0.7)        # terra battuta dove si posano i piedi
pezzo("suolo", bm, 0.004, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["ciottolo"], foglio=0.01, extra=colore_suolo)
for nome, x0, x1, y0, y1 in IMPRONTE:
    bm = griglia(np.arange(x0, x1 + 1e-6, 0.0035), np.arange(y0, y1 + 1e-6, 0.0035), lambda X, Y: quota(X, Y) + 0.0005)
    for f in bm.faces: f.normal_flip()
    pezzo(nome, bm, 0.004, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["ciottolo"], foglio=0.004, extra=colore_suolo)

# ---------------------------------------------------------------- variabili che non entrano in questo pezzo
if not USA["legno"]: non_si_applica("legno_panca", "nessuna parte di legno in questa panca")
if not USA["pietra"]: non_si_applica("pietra_panca", "nessuna parte di pietra in questa panca")
if SPA and USA["legno"]: difetto("legno", f"{MATL} ingrigito, spacchi lungo la vena e radiali sulle teste", R.dati["segni"]["spacchi_legno"]["motivo"])
if LUC: difetto("seduta", "posti lisciati e più scuri (lucidi sulla pietra) dove ci si siede", R.dati["segni"]["seduta_lucidata"]["motivo"])
if LIC: difetto("superficie", "licheni a rosette sul piano, muschio sulle facce verticali in basso", R.dati["segni"]["licheni_e_muschio"]["motivo"])
if SBR and USA["pietra"]: difetto("pietra", "coste sbrecciate a scaglie, fratture fresche più chiare", R.dati["segni"]["pietra_sbrecciata"]["motivo"])
difetto("posto", {"piazza": "in piazza, sull'acciottolato", "contro_la_facciata": "contro una facciata, sull'acciottolato", "sagrato": "sul sagrato, erba rasa e terra battuta davanti"}[POS], "posto della scheda delle variabili")
