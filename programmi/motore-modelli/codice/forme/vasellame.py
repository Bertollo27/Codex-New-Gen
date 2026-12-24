# Forma della macrocategoria VASELLAME (cavi aperti e con manico: ciotola, scodella con tesa, piatto o tagliere, brocca,
# boccale con coperchio, bicchiere o coppa, bottiglia o fiasca, pentola tripode, paiolo, padella, catino, orcio).
# Struttura minima: un corpo cavo girato attorno all'asse (tornito, a doghe o battuto) con fondo e bordo.
# Tutto il resto viene dalla scheda delle variabili (ricerca-reale/schede-variabili/vasellame.json, mappata in regole/vasellame.json):
# forma, materiale, manici, bocca, piede, coperchio, contenuto, residui, posizione, servizio, decoro, colore della vetrina.
# La esegue l'anello «forma» della catena con R, CTX, SEME_P. Asse Z; il davanti (beccuccio, stemma) è -Y, il manico a +Y.
# Il corpo è la superficie di fuori girata attorno all'asse e ispessita verso dentro (parete costante per materiale).
# Coerenze della scheda: anse gemelle e simmetriche, servizio coordinato = stesso materiale e stesso decoro, vetrina solo
# su ceramica invetriata, gres o maiolica. L'asimmetria viene da fattura e uso (beccuccio, ammaccature, schegge: DIFETTI).
import bpy, bmesh, math, json, os
import numpy as np
from legno import *
import legno
from regole import CARTELLA_REGOLE

def _matd(nome): return json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", nome + ".json"), encoding="utf-8"))
def _mat(nome): return {k: lin(v) for k, v in _matd(nome)["colori"].items()}
FER = _mat("metallo-ferro_battuto"); TIN = _mat("tinte-contenuti_e_segni"); VER = _mat("verghe-nocciolo")
PIE_ = [lin(t) for t in _matd("pietra-arenaria-bruna")["tinte"]]; TER_ = [lin(t) for t in _matd("terra-battuta-bruna")["tinte"]]
def STOV(m):
    d = _matd("stoviglia-" + m); c = {k: lin(v) for k, v in d["colori"].items()}
    c["_metallico"] = d.get("metallico", 0.0); c["_ruvido"] = d.get("ruvido", 0.5); c["_trasparente"] = d.get("trasparente", 0.0); return c

FORMA = R.scheda("forma") or "ciotola"; MATP = R.scheda("materiale_principale") or "terracotta_grezza"
MAN = R.scheda("manici") or "nessuno"; BOC = R.scheda("bocca") or "tonda"; PIE = R.scheda("piede") or "fondo_piatto"
COPE = R.scheda("coperchio") or "nessuno"; CONT = R.scheda("contenuto") or "vuoto"; FUL = R.scheda("fuliggine_o_residui") or "nessuno"
POS = R.scheda("posizione") or "sul_tavolo"; SERV = R.scheda("servizio") or "pezzi_spaiati"; DEC = R.scheda("decoro") or "nessuno"
VET = R.scheda("colore_vetrina") or "verde"
_var = R.registro.get("variabili", {})
def non_si_applica(g, perche):
    if g in _var: _var[g]["stato"] = f"non si applica: {perche}"
RR = R.caso("vasellame")
CERAMICHE = ("terracotta_grezza", "ceramica_invetriata", "gres", "maiolica")
METALLI = ("peltro", "ottone_bronzo", "argento", "argento_dorato")
PIANI = ("piatto_o_tagliere",)
# coerenze che la scelta del master può aver scavalcato: si scrive nel registro, non si inventa
if FORMA in ("brocca", "boccale_con_coperchio", "padella_con_manico") and MAN in ("nessuno", "manico_ad_arco"):
    non_si_applica("manici", f"{FORMA.replace('_', ' ')} ha sempre un manico"); MAN = "uno"
if FORMA == "paiolo_appeso" and MAN != "manico_ad_arco": non_si_applica("manici", "il paiolo si appende al manico ad arco"); MAN = "manico_ad_arco"
if FORMA == "pentola_tripode" and PIE != "tre_piedi": non_si_applica("piede", "la pentola tripode sta sui suoi tre piedi"); PIE = "tre_piedi"
if FORMA == "boccale_con_coperchio" and COPE == "nessuno": non_si_applica("coperchio", "il boccale ha il coperchio"); COPE = "a_cerniera" if MATP in METALLI + ("gres",) else "appoggiato"
if FORMA in PIANI:
    if BOC != "tonda": non_si_applica("bocca", "il piatto non versa"); BOC = "tonda"
    if COPE != "nessuno": non_si_applica("coperchio", "il piatto non si copre"); COPE = "nessuno"
    if CONT not in ("vuoto", "pane_frutta"): non_si_applica("contenuto", "sul piatto non sta un liquido"); CONT = "vuoto"
if COPE == "a_cerniera" and MAN != "uno": non_si_applica("coperchio", "la cerniera sta sull'attacco del manico: senza manico il coperchio si appoggia"); COPE = "appoggiato"
if MATP not in ("ceramica_invetriata", "gres", "maiolica"): non_si_applica("colore_vetrina", f"{MATP.replace('_', ' ')} non ha vetrina")
if FORMA == "bottiglia_o_fiasca" and CONT in ("zuppa_o_porridge", "pane_frutta"): non_si_applica("contenuto", "la bocca stretta non lo fa entrare"); CONT = "vuoto"
if FORMA == "padella_con_manico" and CONT in ("acqua", "vino_o_birra", "fiori_o_altro"): non_si_applica("contenuto", "nella padella si cuoce"); CONT = "zuppa_o_porridge"

def tipo_appeso(forma, man, mat):
    """Come si appende un pezzo al muro: dal manico (pende inclinato), dall'occhiello, dall'arco, su due chiodi, o con una corda al collo."""
    if man == "uno" and forma == "padella_con_manico" and mat in METALLI: return "padella"
    if man == "manico_ad_arco": return "arco"
    if forma in PIANI: return "piatto"
    if man == "uno" and forma not in ("ciotola", "scodella_con_tesa", "catino_o_bacile", "pentola_tripode", "padella_con_manico"): return "ansa"
    return "corda"
if POS == "appeso_al_muro" and CONT != "vuoto" and (tipo_appeso(FORMA, MAN, MATP) in ("ansa", "padella", "piatto") or CONT in ("pane_frutta", "zuppa_o_porridge")):
    non_si_applica("contenuto", "appeso al muro, inclinato o di piatto: si appende vuoto"); CONT = "vuoto"

S = STOV(MATP)
difetto("vasellame", f"{FORMA.replace('_', ' ')} in {MATP.replace('_', ' ')}", "forma e materiale dalla scheda delle variabili")
PARETE = R.misura("parete_" + MATP)

# ---------------------------------------------------------------- costruttori
def curva(ctrl, passo):
    """Spezzata morbida (Catmull-Rom) per i punti (r, z), ricampionata ogni «passo» metri lungo il profilo."""
    C = np.asarray(ctrl, float); pts = []
    for i in range(len(C) - 1):
        p0, p1, p2, p3 = C[max(i - 1, 0)], C[i], C[i + 1], C[min(i + 2, len(C) - 1)]
        for t in np.linspace(0, 1, 24, endpoint=False):
            t2, t3 = t * t, t * t * t
            pts.append(0.5 * (2 * p1 + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    pts.append(C[-1]); P = np.array(pts)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; n = max(3, int(s[-1] / passo) + 1); ss = np.linspace(0, s[-1], n)
    return np.c_[np.interp(ss, s, P[:, 0]), np.interp(ss, s, P[:, 1])]

def lati_per(r, passo=0.0035): return int(np.clip(2 * math.pi * r / passo, 40, 440))

def giro(prof, lati=None, deforma=None, dentro=True):
    """Superficie girata attorno a Z dal profilo (r, z) che parte dall'asse; deforma(x, y, z, th, r) -> x, y, z.
    Normali verso dentro (dentro=True): il «foglio» la ispessisce verso l'interno e il fuori resta il profilo esatto."""
    prof = np.asarray(prof, float); lati = lati or lati_per(prof[:, 0].max())
    th = np.linspace(0, 2 * math.pi, lati, endpoint=False)
    bm = bmesh.new(); anelli = []
    for (r, z) in prof:
        if r < 1e-6: anelli.append(bm.verts.new((0.0, 0.0, z))); continue
        x, y, zz = r * np.cos(th), r * np.sin(th), np.full(lati, z)
        if deforma: x, y, zz = deforma(x, y, zz, th, np.full(lati, r))
        anelli.append([bm.verts.new((float(a), float(b), float(c))) for a, b, c in zip(x, y, zz)])
    for A, B in zip(anelli, anelli[1:]):
        if not isinstance(A, list): [bm.faces.new((A, B[(j + 1) % lati], B[j])) for j in range(lati)]
        elif not isinstance(B, list): [bm.faces.new((A[j], A[(j + 1) % lati], B)) for j in range(lati)]
        else: [bm.faces.new((A[j], A[(j + 1) % lati], B[(j + 1) % lati], B[j])) for j in range(lati)]
    bm.normal_update()
    # verso: la faccia più bassa vicino all'asse deve guardare in su (dentro il vaso) se dentro=True
    f0 = min(bm.faces, key=lambda f: f.calc_center_median().z + 0.001 * f.calc_center_median().length)
    su = f0.normal.z > 0
    if su != dentro:
        for f in bm.faces: f.normal_flip()
    return bm

def chiusa(sez, lati, cz=0.0):
    """Anello chiuso (orlo arrotolato, cerchio, piede ad anello) dalla sezione (r, z) chiusa girata attorno a Z."""
    sez = np.asarray(sez, float); th = np.linspace(0, 2 * math.pi, lati, endpoint=False); bm = bmesh.new()
    V = [[bm.verts.new((float(r * math.cos(t)), float(r * math.sin(t)), float(z + cz))) for (r, z) in sez] for t in th]
    n = len(sez)
    for i in range(lati):
        A, B = V[i], V[(i + 1) % lati]
        for j in range(n): bm.faces.new((A[j], A[(j + 1) % n], B[(j + 1) % n], B[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm

def cerchio_sez(rc, zc, rs, n=10, schiaccia=1.0): return [(rc + rs * math.cos(a), zc + rs * schiaccia * math.sin(a)) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)]

def solido(prof, lati):
    """Solido girato (pomolo, coperchio pieno, gambo): anelli (z, r) dal basso, tappi piatti."""
    return tornio([(z, r) for (r, z) in prof], lati=lati)

def nastro_tubo(pts, w, s, giri=12, su=(0.0, 0.0, 1.0), lato=None):
    """Ansa o manico: sezione ellittica (w di larghezza, s di spessore) lungo la spezzata pts; s verso «su» locale,
    oppure w lungo «lato» (direzione della larghezza, es. tangente al vaso per un'ansa a nastro)."""
    pts = np.asarray(pts, float); tg = np.gradient(pts, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None] + 1e-12
    bm = bmesh.new(); anelli = []; up = np.asarray(su, float)
    for i, (p, t) in enumerate(zip(pts, tg)):
        if lato is not None:
            a = np.asarray(lato, float) - np.dot(lato, t) * t; a /= np.linalg.norm(a) + 1e-12
        else: a = np.cross(t, up if abs(np.dot(t, up)) < 0.95 else np.array([1.0, 0, 0])); a /= np.linalg.norm(a)
        b = np.cross(a, t)
        ww = w[i] if np.ndim(w) else w; sv = s[i] if np.ndim(s) else s
        anelli.append([bm.verts.new(tuple(p + 0.5 * (ww * math.cos(f) * a + sv * math.sin(f) * b))) for f in np.linspace(0, 2 * math.pi, giri, endpoint=False)])
    for i in range(len(anelli) - 1):
        for j in range(giri): bm.faces.new((anelli[i][j], anelli[i][(j + 1) % giri], anelli[i + 1][(j + 1) % giri], anelli[i + 1][j]))
    bm.faces.new(anelli[0][::-1]); bm.faces.new(anelli[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm

def ricampiona(pts, passo):
    pts = np.asarray(pts, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    n = max(2, int(s[-1] / passo) + 1); ss = np.linspace(0, s[-1], n)
    return np.c_[[np.interp(ss, s, pts[:, i]) for i in range(3)]].T

def bezier(p0, p1, p2, p3, n=40):
    t = np.linspace(0, 1, n)[:, None]; p0, p1, p2, p3 = map(np.asarray, (p0, p1, p2, p3))
    return (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * p3

def scatola(x0, x1, y0, y1, z0, z1): return prisma([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1)

def griglia(x0, x1, y0, y1, passo, quota):
    """Foglio a griglia regolare (terra, cenere, paglia): quota(X, Y) -> Z; normali in su."""
    nx = max(2, int((x1 - x0) / passo) + 1); ny = max(2, int((y1 - y0) / passo) + 1)
    X, Y = np.meshgrid(np.linspace(x0, x1, nx), np.linspace(y0, y1, ny), indexing="ij"); Z = quota(X, Y)
    bm = bmesh.new(); V = [[bm.verts.new((float(X[i, j]), float(Y[i, j]), float(Z[i, j]))) for j in range(ny)] for i in range(nx)]
    for i in range(nx - 1):
        for j in range(ny - 1): bm.faces.new((V[i][j], V[i + 1][j], V[i + 1][j + 1], V[i][j + 1]))
    bm.normal_update(); return bm

def sposta(T, Rm=None):
    T = np.asarray(T, float)
    if Rm is None: return lambda P: P + T
    Rm = np.asarray(Rm, float); return lambda P: P @ Rm.T + T

def rot_x(a): c, s = math.cos(a), math.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def rot_y(a): c, s = math.cos(a), math.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rot_z(a): c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])

# materiali dei metalli e del vetro: stesso colore dei vertici, lucentezza e trasparenza dalla scheda del materiale
_MATS = {}
def materiale_di(st):
    k = (round(st["_metallico"], 2), round(st["_ruvido"], 2), round(st["_trasparente"], 2))
    if k in _MATS: return _MATS[k]
    m = bpy.data.materials.new(f"stoviglia_{len(_MATS)}"); m.use_nodes = True; p = m.node_tree.nodes["Principled BSDF"]
    a = m.node_tree.nodes.new("ShaderNodeAttribute"); a.attribute_name = "Col"; m.node_tree.links.new(a.outputs["Color"], p.inputs["Base Color"])
    p.inputs["Metallic"].default_value = k[0]; p.inputs["Roughness"].default_value = k[1]
    if k[2] > 0:
        p.inputs["Transmission Weight"].default_value = k[2]; p.inputs["IOR"].default_value = 1.5
        try: m.surface_render_method = "BLENDED"
        except Exception: pass
    _MATS[k] = m; return m
CAMBIA_MAT = []          # (nome parte, scheda del materiale) da rivestire dopo il montaggio
def _rivesti():
    for nome, st in CAMBIA_MAT:
        o = bpy.data.objects.get(nome)
        if o is not None and o.data.materials: o.data.materials[0] = materiale_di(st)
dopo("montaggio", _rivesti)

OST = []                 # pezzi d'appoggio (quota del piano, contorno) per posare i vicini

# ---------------------------------------------------------------- profili delle forme (superficie di fuori, r e z in metri)
def u_(rr, a, b): return float(rr.uniform(a, b))

def profilo(forma, mat, sc, rr, piede):
    """Punti di controllo del profilo (r, z) dall'asse al bordo e dati della forma (bocca, spalla, appigli)."""
    d = {"variante": "", "festone": False, "doghe": mat == "legno_tornito" and forma in ("brocca", "boccale_con_coperchio", "catino_o_bacile"),
         "fondo_su": 0.0, "lenticolare": False}
    if forma == "ciotola":
        D = R.misura("diam_ciotola") * sc; H = float(np.clip(R.misura("alta_ciotola") * sc, 0.26 * D, 0.55 * D)); Rm = D / 2
        rb = Rm * u_(rr, 0.38, 0.55); k = u_(rr, 0.35, 0.55)
        C = [(0, 0), (rb * 0.6, 0), (rb, 0.0015), (rb + (Rm - rb) * k, H * 0.28), (Rm * 0.95, H * 0.7), (Rm * 1.0, H)]
        d.update(H=H, R=Rm, rim=Rm, zrim=H, spalla=H * 0.8)
    elif forma == "scodella_con_tesa":
        D = R.misura("diam_scodella_con_tesa") * sc; H = R.misura("alta_scodella_con_tesa") * sc; Rm = D / 2
        tesa = D * u_(rr, 0.1, 0.16); R1 = Rm - tesa; rb = R1 * u_(rr, 0.5, 0.62)
        C = [(0, 0), (rb * 0.6, 0), (rb, 0.0015), (R1 * 0.86, H * 0.5), (R1 * 0.99, H * 0.9), (R1 + 0.004, H), (Rm - 0.006, H + 0.0015), (Rm, H + 0.005)]
        d.update(H=H + 0.005, R=Rm, rim=R1, zrim=H, spalla=H, tesa=(R1, Rm, H))
    elif forma == "piatto_o_tagliere":
        D = R.misura("diam_piatto_o_tagliere") * sc; H = R.misura("alta_piatto_o_tagliere") * sc; Rm = D / 2
        rb = Rm * u_(rr, 0.45, 0.6); rw = Rm * u_(rr, 0.66, 0.76)
        C = [(0, 0), (rb * 0.6, 0), (rb, 0.0015), (rw * 0.97, H * 0.55), (rw * 1.04, H * 0.7), (Rm * 0.9, H * 0.86), (Rm, H)]
        d.update(H=H, R=Rm, rim=Rm, zrim=H, spalla=H, pozzo=(rb, rw, H * 0.6))
        if mat == "legno_tornito": d["variante"] = "tagliere_quadro" if rr.random() < 0.35 else "tagliere_tondo"
    elif forma == "brocca":
        H = R.misura("alta_brocca") * sc; p = R.misura("pancia_brocca"); Rb = p * H / 2
        if d["doghe"]:
            C = [(0, 0), (Rb * 0.97, 0), (Rb, 0.004), (Rb * 0.86, H * 0.85), (Rb * 0.82, H)]
            d.update(H=H, R=Rb, rim=Rb * 0.82, zrim=H, spalla=H * 0.86, collo=Rb * 0.82, pancia_z=H * 0.2)
        elif mat == "gres" and rr.random() < 0.6:            # brocca alta di Siegburg col piede a festone
            Rb *= 0.85; rn = Rb * u_(rr, 0.42, 0.5); zb = H * 0.35
            C = [(0, 0), (Rb * 0.6, 0), (Rb * 0.66, 0.006), (Rb * 0.62, 0.012), (Rb * 0.95, zb * 0.7), (Rb, zb), (Rb * 0.7, H * 0.55),
                 (rn, H * 0.64), (rn * 0.98, H * 0.85), (rn * 1.1, H)]
            d.update(H=H, R=Rb, rim=rn * 1.1, zrim=H, spalla=H * 0.62, collo=rn, pancia_z=zb, festone=True, variante="siegburg")
        else:
            rbase = Rb * u_(rr, 0.55, 0.7); zb = H * u_(rr, 0.3, 0.45); rn = Rb * u_(rr, 0.38, 0.55); zn = H * u_(rr, 0.72, 0.82); rim = rn * u_(rr, 1.05, 1.3)
            C = [(0, 0), (rbase * 0.7, 0), (rbase, 0.002), (Rb * 0.92, zb * 0.6), (Rb, zb), (Rb * 0.86, (zb + zn) / 2), (rn * 1.06, zn * 0.97), (rn, zn), (rim * 0.98, H * 0.97), (rim, H)]
            d.update(H=H, R=Rb, rim=rim, zrim=H, spalla=zn, collo=rn, pancia_z=zb)
    elif forma == "boccale_con_coperchio":
        H = R.misura("alta_boccale_con_coperchio") * sc; Rb = R.misura("largo_boccale_con_coperchio") * H / 2
        if d["doghe"]: C = [(0, 0), (Rb * 0.98, 0), (Rb, 0.004), (Rb * 0.92, H * 0.9), (Rb * 0.9, H)]
        elif mat == "gres":
            C = [(0, 0), (Rb * 0.7, 0), (Rb * 0.78, 0.008), (Rb * 0.72, 0.016), (Rb, H * 0.4), (Rb * 0.96, H * 0.7), (Rb * 0.82, H * 0.9), (Rb * 0.84, H)]
            d["festone"] = True
        else: C = [(0, 0), (Rb * 1.05, 0), (Rb * 1.06, 0.006), (Rb, 0.014), (Rb * 0.95, H * 0.5), (Rb * 0.9, H * 0.96), (Rb * 0.92, H)]
        d.update(H=H, R=Rb, rim=C[-1][0], zrim=H, spalla=H * 0.82, collo=C[-1][0], pancia_z=H * 0.3)
    elif forma == "bicchiere_o_coppa":
        H = R.misura("alta_bicchiere_o_coppa") * sc; w = R.misura("largo_bicchiere_o_coppa")
        if piede == "piede_alto":
            hc = H * u_(rr, 0.42, 0.58); Rm = max(0.028, w * hc * 0.75)
            if mat in ("argento", "argento_dorato", "peltro") and rr.random() < 0.5: C = [(0, 0), (Rm * 0.25, 0.0005), (Rm * 0.7, hc * 0.18), (Rm * 0.96, hc * 0.55), (Rm, hc)]
            else: C = [(0, 0), (Rm * 0.18, 0.0005), (Rm * 0.55, hc * 0.35), (Rm * 0.9, hc * 0.8), (Rm, hc)]
            d.update(H=hc, R=Rm, rim=Rm, zrim=hc, spalla=hc * 0.7, gambo=H - hc, collo=Rm, pancia_z=hc * 0.4)
        else:
            Rm = max(0.025, w * H / 2); rb = Rm * u_(rr, 0.55, 0.75)
            if mat == "vetro" and rr.random() < 0.5:
                C = [(0, 0.007), (rb * 0.6, 0.004), (rb, 0), (rb * 1.06, H * 0.12), (rb * 1.1, H * 0.5), (rb * 1.06, H * 0.72), (Rm, H)]
                d["variante"] = "krautstrunk"
            else: C = [(0, 0.005 if mat == "vetro" else 0), (rb * 0.7, 0.003 if mat == "vetro" else 0), (rb, 0.0015), (Rm * 0.85, H * 0.5), (Rm, H)]
            d.update(H=H, R=Rm, rim=Rm, zrim=H, spalla=H * 0.75, collo=Rm, pancia_z=H * 0.3)
    elif forma == "bottiglia_o_fiasca":
        H = R.misura("alta_bottiglia_o_fiasca") * sc; p = R.misura("pancia_bottiglia_o_fiasca"); Rb = p * H / 2; rn = max(0.009, Rb * u_(rr, 0.22, 0.3))
        if mat == "vetro" and rr.random() < 0.55:            # inghistera: pancia tonda e collo lunghissimo
            Rb *= 1.15; zb = H * 0.22
            C = [(0, 0.012), (Rb * 0.5, 0.006), (Rb * 0.8, 0), (Rb, zb), (Rb * 0.6, H * 0.4), (rn * 1.1, H * 0.48), (rn * 0.9, H * 0.75), (rn, H * 0.97), (rn * 1.3, H)]
            d.update(variante="inghistera", pancia_z=zb)
        elif mat in ("terracotta_grezza", "ceramica_invetriata", "legno_tornito", "peltro", "argento", "maiolica") and rr.random() < 0.45:
            C = [(0, 0), (Rb * 0.45, 0), (Rb * 0.5, 0.008), (Rb * 0.92, H * 0.22), (Rb, H * 0.42), (Rb * 0.85, H * 0.6), (rn * 1.4, H * 0.76), (rn, H * 0.82), (rn, H * 0.96), (rn * 1.25, H)]
            d.update(variante="fiasca", lenticolare=True, pancia_z=H * 0.42)
        else:
            C = [(0, 0.006 if mat == "vetro" else 0), (Rb * 0.7, 0.002 if mat == "vetro" else 0), (Rb * 0.9, 0.004), (Rb, H * 0.28), (Rb * 0.82, H * 0.52), (rn * 1.3, H * 0.68), (rn, H * 0.78), (rn, H * 0.95), (rn * 1.25, H * 0.97), (rn * 1.2, H)]
            d.update(pancia_z=H * 0.28)
        d.update(H=H, R=Rb, rim=rn * 1.2, zrim=H, spalla=H * 0.6, collo=rn)
    elif forma == "pentola_tripode":
        H = R.misura("alta_pentola_tripode") * sc; Rm = R.misura("pancia_pentola_tripode") * H / 2
        C = [(0, 0), (Rm * 0.45, 0), (Rm * 0.82, H * 0.14), (Rm, H * 0.45), (Rm * 0.9, H * 0.76), (Rm * 0.8, H * 0.86), (Rm * 0.84, H * 0.95), (Rm * 0.94, H)]
        d.update(H=H, R=Rm, rim=Rm * 0.94, zrim=H, spalla=H * 0.72, collo=Rm * 0.8, pancia_z=H * 0.45)
    elif forma == "paiolo_appeso":
        D = R.misura("diam_paiolo_appeso") * sc; H = D * R.misura("alta_paiolo_appeso"); Rm = D / 2
        C = [(0, 0), (Rm * 0.42, 0), (Rm * 0.78, H * 0.18), (Rm * 0.96, H * 0.52), (Rm, H * 0.86), (Rm * 1.07, H)]
        d.update(H=H, R=Rm, rim=Rm * 1.07, zrim=H, spalla=H * 0.86, collo=Rm, pancia_z=H * 0.5)
    elif forma == "padella_con_manico":
        D = R.misura("diam_padella_con_manico") * sc; H = R.misura("alta_padella_con_manico") * sc; Rm = D / 2; rb = Rm * 0.82
        C = [(0, 0), (rb * 0.8, 0), (rb, 0.002), (Rm * 0.94, H * 0.6), (Rm, H)]
        d.update(H=H, R=Rm, rim=Rm, zrim=H, spalla=H * 0.8, collo=Rm, manico=R.misura("manico_padella") * sc, pancia_z=H * 0.4)
    elif forma == "catino_o_bacile":
        D = R.misura("diam_catino_o_bacile") * sc; H = R.misura("alta_catino_o_bacile") * sc; Rm = D / 2
        rb = Rm * u_(rr, 0.42, 0.58); tw = Rm * (0.18 if mat in METALLI else 0.1)
        if d["doghe"]: C = [(0, 0), (Rm * 0.8, 0), (Rm * 0.82, 0.004), (Rm * 0.96, H * 0.9), (Rm, H)]
        else: C = [(0, 0), (rb * 0.7, 0), (rb, 0.002), ((Rm - tw) * 0.85, H * 0.6), (Rm - tw, H * 0.97), (Rm - tw + 0.004, H), (Rm - 0.004, H + 0.002), (Rm, H + 0.006)]
        d.update(H=H, R=Rm, rim=Rm - tw if not d["doghe"] else Rm, zrim=H, spalla=H * 0.8, collo=Rm - tw, pancia_z=H * 0.5, tesa=(Rm - tw, Rm, H))
    else:  # orcio_da_dispensa
        H = R.misura("alta_orcio_da_dispensa") * sc; p = R.misura("pancia_orcio_da_dispensa"); Rb = p * H / 2
        if mat == "maiolica" and rr.random() < 0.6:          # albarello: cilindro strozzato in vita
            Rm = Rb * 0.75; C = [(0, 0), (Rm * 0.9, 0), (Rm, 0.008), (Rm * 0.94, H * 0.2), (Rm * 0.84, H * 0.5), (Rm * 0.94, H * 0.8), (Rm, H * 0.86), (Rm * 0.72, H * 0.92), (Rm * 0.7, H)]
            d.update(H=H, R=Rm, rim=Rm * 0.7, zrim=H, spalla=H * 0.86, collo=Rm * 0.7, variante="albarello", pancia_z=H * 0.2)
        else:
            rn = Rb * u_(rr, 0.32, 0.45); rbase = Rb * u_(rr, 0.45, 0.58)
            C = [(0, 0), (rbase * 0.7, 0), (rbase, 0.004), (Rb * 0.86, H * 0.3), (Rb, H * 0.55), (Rb * 0.8, H * 0.82), (rn * 1.2, H * 0.93), (rn, H * 0.97), (rn, H)]
            d.update(H=H, R=Rb, rim=rn, zrim=H, spalla=H * 0.78, collo=rn, orlo=True, pancia_z=H * 0.55)
    d["ctrl"] = C
    return d

def r_di(prof, z):
    """Raggio di fuori del profilo alla quota z (ramo che sale: dopo il fondo)."""
    P = np.asarray(prof); i0 = int(np.argmax(P[:, 0] > 1e-4)); Pz = P[i0:]
    # tratto monotono più vicino: prende il primo punto sopra z
    k = np.searchsorted(np.maximum.accumulate(Pz[:, 1]), z)
    k = int(np.clip(k, 1, len(Pz) - 1)); a, b = Pz[k - 1], Pz[k]
    t = 0.0 if abs(b[1] - a[1]) < 1e-9 else (z - a[1]) / (b[1] - a[1]); return float(a[0] + (b[0] - a[0]) * np.clip(t, 0, 1))

def z_fondo(prof, r):
    """Quota di fuori del fondo al raggio r (ramo basso del profilo, prima della pancia)."""
    P = np.asarray(prof); k = int(np.argmax(P[:, 0])); Pb = P[:k + 1]
    return float(np.interp(r, Pb[:, 0], Pb[:, 1]))

def applica_deforma(bm, deforma):
    if deforma is None: return bm
    V = list(bm.verts); X = np.array([v.co[:] for v in V]); r = np.hypot(X[:, 0], X[:, 1]); th = np.arctan2(X[:, 1], X[:, 0]) % (2 * math.pi)
    x, y, z = deforma(X[:, 0], X[:, 1], X[:, 2], th, r)
    for v, a, b, c in zip(V, x, y, z): v.co = (float(a), float(b), float(c))
    bm.normal_update(); return bm

DAVANTI = 1.5 * math.pi      # angolo del davanti (-Y)
def dang(th, a0): return (th - a0 + math.pi) % (2 * math.pi) - math.pi
def campana(x, s): return np.exp(-(x / s) ** 2)

def stoviglia(pref, forma, mat, o, T=(0.0, 0.0, 0.0), Rm=None, rr=None, posa_fn=None):
    """Costruisce una stoviglia intera (corpo, piede, manici, coperchio, contenuto) col fondo in T; torna i suoi dati.
    o: man, boc, pie, cop, cont, dec, vet, sc, apri (coperchio aperto o posato accanto), arco_su (manico ad arco alzato)."""
    rr = rr or R.caso("stoviglia:" + pref); st = STOV(mat); sc = o.get("sc", 1.0)
    pie = o["pie"]; man = o["man"]; boc = o["boc"]; cop = o["cop"]; cont = o["cont"]
    d = profilo(forma, mat, sc, rr, pie); C = d["ctrl"]; H = d["H"]; Rx = d["R"]
    t = R.misura("parete_" + mat) * (0.75 + 0.25 * min(1.0, sc * 1.2))
    if forma in ("orcio_da_dispensa",) and mat in CERAMICHE: t *= 1.4
    passo = float(np.clip(Rx / 40, 0.0022, 0.004)); prof = curva(C, passo)
    posa = posa_fn or (sposta(T) if Rm is None else sposta(T, Rm))
    info = {"forma": forma, "mat": mat, "H": H, "R": Rx, "parti": [], "st": st, "d": d}
    P_ = lambda n: pref + n
    # ---- piede: alza il corpo
    zf = 0.0; legs = []
    if pie == "tre_piedi":
        zf = (H * u_(rr, 0.25, 0.38)) if forma == "pentola_tripode" else max(0.025, H * 0.45) * (1.0 if forma != "paiolo_appeso" else 0.35)
    elif pie == "piede_ad_anello": zf = 0.004 + 0.004 * sc
    elif pie == "piede_alto": zf = d.get("gambo", H * u_(rr, 0.3, 0.55))
    info["zf"] = zf
    # ---- deformazioni del corpo: bocca, fiasca lenticolare, doghe, piede a festone, segni di fattura
    zr = d["zrim"]; rim = d["rim"]; nd = R.scelta("doghe") if d["doghe"] else 0
    lob = rim * (0.55 if boc == "beccuccio_pizzicato" else 0.36)
    def deforma(x, y, z, th, r):
        zz = z - zf; r2 = r.copy(); z2 = z.copy()
        top = np.clip((zz - zr * 0.8) / max(zr * 0.2, 1e-6), 0, 1) ** 2
        if boc == "beccuccio_pizzicato" and forma not in PIANI:
            dl = dang(th, DAVANTI); r2 += lob * campana(dl, 0.42) * top - 0.12 * lob * (campana(dl - 0.85, 0.3) + campana(dl + 0.85, 0.3)) * top
            z2 += 0.15 * lob * campana(dl, 0.4) * top
        elif boc == "trilobata" and forma not in PIANI:
            dl = dang(th, DAVANTI); r2 += lob * 0.6 * campana(dl, 0.38) * top - 0.32 * lob * (campana(dl - 0.95, 0.26) + campana(dl + 0.95, 0.26)) * top
        if d["festone"]:
            r2 += 0.0035 * np.sin(14 * th) * np.clip(1 - zz / 0.016, 0, 1)
        if nd:
            fase = (th * nd / (2 * math.pi)) % 1.0; r2 *= 1 + 0.006 * np.sin(fase * math.pi)
        xs, ys = r2 * np.cos(th), r2 * np.sin(th)
        if d["lenticolare"]:
            w_ = np.clip((d["H"] * 0.74 - zz) / (d["H"] * 0.08), 0, 1); ys *= 1 - 0.45 * w_
        return xs, ys, z2
    # ---- corpo
    if d["variante"].startswith("tagliere"):
        Dt = 2 * Rx; ht = max(0.014, 0.018 * sc)
        if d["variante"] == "tagliere_quadro":
            Lq, Wq = Dt * 1.1, Dt * 0.7
            bm = prisma([(-Lq / 2, -Wq / 2), (Lq / 2, -Wq / 2), (Lq / 2, Wq / 2), (-Lq / 2, Wq / 2)], 0.0, ht)
            pezzo(P_("corpo"), bm, 0.003, 0, smusso=0.0025, spigoli=0.0008, extra=tinta_corpo(pref, forma, mat, o, info), posa=lambda P, f=posa: f(P + [0, 0, zf]))
            info.update(R=max(Lq, Wq) / 2, Rb=min(Lq, Wq) / 2, rim=Rx, zrim=ht + zf, H=ht, piano=ht, quadro=(Lq, Wq))
        else:
            bm = solido([(0.0, 0.0), (Rx - 0.004, 0.0), (Rx, 0.004), (Rx, ht - 0.003), (Rx - 0.004, ht), (Rx * 0.8, ht), (Rx * 0.78, ht - 0.002), (0.0, ht - 0.002)], lati_per(Rx, 0.005))
            pezzo(P_("corpo"), bm, 0.003, 0, smusso=0.0, spigoli=0.0008, extra=tinta_corpo(pref, forma, mat, o, info), posa=lambda P, f=posa: f(P + [0, 0, zf]))
            info.update(Rb=Rx, rim=Rx, zrim=ht + zf, H=ht, piano=ht - 0.002)
        info["parti"].append(P_("corpo")); info["appoggio"] = P_("corpo")
    else:
        lati = lati_per(Rx) if not nd else nd * max(6, lati_per(Rx) // nd)
        bm = giro(prof + [0, zf], lati, deforma)
        mt = "legno" if mat == "legno_tornito" else "oggetto"
        loc = locale_corpo(pref, forma, mat, o, info, prof, zf)
        pezzo(P_("corpo"), bm, 0.003, 0, smusso=0.0, spigoli=0.0, materia=mt, foglio=t, colore=st["base"], locale=loc,
              extra=tinta_corpo(pref, forma, mat, o, info), posa=posa)
        if mt == "oggetto": CAMBIA_MAT.append((P_("corpo"), st))
        info["parti"].append(P_("corpo")); info["appoggio"] = P_("corpo")
        Pp = np.asarray(prof); k0 = int(np.argmax(Pp[:, 1] > 0.0025)) if forma not in ("bicchiere_o_coppa",) or mat != "vetro" else int(np.argmax(Pp[:, 0]))
        info.update(Rb=float(Pp[max(k0 - 1, 0), 0]) if k0 > 0 else Rx * 0.5, rim=rim, zrim=zr + zf, prof=prof, t=t, deforma=deforma)
        # orlo arrotolato dell'orcio, cerchi delle doghe
        if d.get("orlo"):
            rs = max(0.005, t * 0.9); bm = chiusa(cerchio_sez(rim + rs * 0.35, zr + zf - rs * 0.4, rs, 10), lati_per(rim))
            pezzo(P_("orlo"), bm, 0.002, 0, smusso=0.0, spigoli=0.0, materia="oggetto", foglio=0.0003, colore=st["base"], extra=tinta_corpo(pref, forma, mat, o, info), posa=posa)
            CAMBIA_MAT.append((P_("orlo"), st)); unisci(P_("orlo"), P_("corpo")); info["parti"].append(P_("orlo"))
        if nd:
            zs = [0.12, 0.88] if forma != "catino_o_bacile" else [0.5]
            if forma == "brocca": zs = [0.1, 0.5, 0.9]
            for k, f in enumerate(zs):
                zc = zr * f; rc = r_di(prof, zc); hh = 0.012 * (0.7 + 0.3 * sc)
                bm = chiusa([(rc - 0.0015, zf + zc - hh / 2), (rc + 0.0025, zf + zc - hh / 2), (rc + 0.003, zf + zc), (rc + 0.0025, zf + zc + hh / 2), (rc - 0.0015, zf + zc + hh / 2)], lati_per(rc))
                pezzo(P_(f"cerchio_{k + 1}"), bm, 0.002, 0, smusso=0.0, spigoli=0.0, materia="oggetto", foglio=0.0003, colore=VER["corteccia"],
                      extra=lambda P, N, c: mescola(c, smooth(0.3, 0.8, np.sin(np.arctan2(P[:, 1], P[:, 0]) * 40)), VER["scuro"], 0.4), posa=posa)
                unisci(P_(f"cerchio_{k + 1}"), P_("corpo")); info["parti"].append(P_(f"cerchio_{k + 1}"))
    # ---- piede
    if pie == "tre_piedi" and "prof" in info:
        ra = info["Rb"] * 0.75 if info["Rb"] > 0.02 else Rx * 0.5; za = z_fondo(prof, ra) + zf
        for k in range(3):
            a = DAVANTI + math.pi / 3 + k * 2 * math.pi / 3; ca, sa = math.cos(a), math.sin(a)
            top = np.array([ra * ca, ra * sa, za + 0.006]); bot = np.array([ra * 1.18 * ca, ra * 1.18 * sa, 0.0])
            pts = ricampiona([top, (top + bot) / 2 + [0.004 * ca, 0.004 * sa, 0], bot], 0.003)
            w = np.linspace(0.016, 0.009, len(pts)) * (0.6 + 0.4 * sc)
            nome = P_(f"piede_{k + 1}"); bm = nastro_tubo(pts, w, w, giri=10)
            pezzo(nome, bm, 0.002, 2, smusso=0.0, spigoli=0.0, materia="legno" if mat == "legno_tornito" else "oggetto", foglio=0.0003, colore=st["base"],
                  extra=tinta_corpo(pref, forma, mat, o, info), posa=posa)
            if mat != "legno_tornito": CAMBIA_MAT.append((nome, st))
            unisci(nome, P_("corpo")); info["parti"].append(nome)
        info["appoggio"] = P_("piede_*")
    elif pie == "piede_ad_anello":
        rb = info.get("Rb", Rx * 0.5) * (0.85 if forma not in PIANI else 0.8); hh = zf + 0.0015
        bm = chiusa([(rb - 0.004, 0.0), (rb + 0.003, 0.0), (rb + 0.002, hh), (rb - 0.005, hh)], lati_per(rb))
        pezzo(P_("piede"), bm, 0.002, 0, smusso=0.0, spigoli=0.0, materia="legno" if mat == "legno_tornito" else "oggetto", foglio=0.0003, colore=st["base"],
              extra=tinta_corpo(pref, forma, mat, o, info), posa=posa)
        if mat != "legno_tornito": CAMBIA_MAT.append((P_("piede"), st))
        unisci(P_("piede"), P_("corpo")); info["parti"].append(P_("piede")); info["appoggio"] = P_("piede")
    elif pie == "piede_alto":
        Rf = max(0.025, min(Rx * u_(rr, 0.6, 0.85), 0.07 * sc + 0.02)); rg = max(0.005, 0.008 * sc + 0.002) if forma == "bicchiere_o_coppa" else max(0.008, Rx * 0.2); hk = zf
        if forma != "bicchiere_o_coppa": Rf = max(Rf, info.get("Rb", Rx * 0.5) if False else Rx * 0.62)
        pr = [(0.0, 0.0), (Rf, 0.0), (Rf, 0.002), (Rf * 0.75, 0.006), (rg * 1.5, hk * 0.18), (rg, hk * 0.3), (rg * 1.9, hk * 0.5), (rg * 1.9, hk * 0.56),
              (rg, hk * 0.68), (rg * 1.2, hk * 0.95), (min(Rx * 0.3, rg * 2.6), hk + 0.004), (0.0, hk + 0.004)]
        bm = solido(pr, lati_per(Rf, 0.003))
        pezzo(P_("gambo"), bm, 0.0015, 2, smusso=0.0, spigoli=0.0, materia="legno" if mat == "legno_tornito" else "oggetto", foglio=0.0003, colore=st["base"],
              extra=tinta_corpo(pref, forma, mat, o, info), posa=posa)
        if mat != "legno_tornito": CAMBIA_MAT.append((P_("gambo"), st))
        unisci(P_("gambo"), P_("corpo")); info["parti"].append(P_("gambo")); info["appoggio"] = P_("gambo")
    manici(pref, forma, mat, o, info, posa, rr)
    coperchio(pref, forma, mat, o, info, posa, rr)
    contenuto(pref, forma, mat, o, info, posa, rr)
    info["Htot"] = info["zrim"] + 0.0
    return info

def parete(info, z, ang):
    """Raggio di fuori del corpo alla quota assoluta z nella direzione ang (tiene conto della fiasca schiacciata)."""
    r = r_di(info["prof"], z - info["zf"])
    if info["d"]["lenticolare"]:
        w_ = np.clip((info["d"]["H"] * 0.74 - (z - info["zf"])) / (info["d"]["H"] * 0.08), 0, 1); r *= math.hypot(math.cos(ang), math.sin(ang) * (1 - 0.45 * w_))
    return r

def _metallo(mat): return mat in METALLI
def _pz(nome, bm, mat, st, posa, extra=None, voxel=0.002, materia=None):
    materia = materia or ("legno" if mat == "legno_tornito" else "oggetto")
    pezzo(nome, bm, voxel, 2, smusso=0.0, spigoli=0.0, materia=materia, foglio=0.0003, colore=st["base"], extra=extra, posa=posa)
    if materia == "oggetto": CAMBIA_MAT.append((nome, st))

def ansa_verticale(nome, info, ang, z_t, z_b, L, w, s, posa, mat, extra, uscita=0.25):
    u = np.array([math.cos(ang), math.sin(ang), 0.0]); tg = np.array([-u[1], u[0], 0.0]); t = info.get("t", 0.004)
    r_t = parete(info, z_t, ang) - 0.5 * t; r_b = parete(info, z_b, ang) - 0.5 * t
    P0 = u * r_t + [0, 0, z_t]; P3 = u * r_b + [0, 0, z_b]
    P1 = P0 + u * L * 1.15 + [0, 0, uscita * L]; P2 = P3 + u * L * 1.25 + [0, 0, 0.5 * L]
    pts = ricampiona(bezier(P0, P1, P2, P3, 60), 0.0025)
    bm = nastro_tubo(pts, w, s, giri=12, lato=tg); _pz(nome, bm, mat, info["st"], posa, extra)
    return pts

def orecchia(nome, info, ang, z, lo, posa, mat, extra, spess=0.004):
    """Presa piatta al bordo (scodelle, catini): lobata, traforata a colori."""
    u = np.array([math.cos(ang), math.sin(ang)]); tg = np.array([-u[1], u[0]])
    tesa = info["d"].get("tesa"); r0 = (tesa[1] if tesa else info["rim"]) - info.get("t", 0.004) - 0.002
    Pp = np.asarray(info["prof"]); vicini = Pp[np.abs(Pp[:, 0] - r0) < 0.006]
    if len(vicini): z = info["zf"] + float(vicini[:, 1].max()) + 0.0005      # la presa sta a filo del bordo
    pol = [tuple(u * r0 - tg * lo * 0.75)]
    for f in np.linspace(-1, 1, 25):
        ex = lo * (1 - 0.25 * f * f) * (1 + 0.08 * math.cos(f * 3 * math.pi)); pol.append(tuple(u * (r0 + 0.002 + ex) + tg * f * lo * 0.75))
    pol.append(tuple(u * r0 + tg * lo * 0.75))
    bm = prisma(pol, z - spess, z); _pz(nome, bm, mat, info["st"], posa, extra, voxel=0.0015)

def manici(pref, forma, mat, o, info, posa, rr):
    man = o["man"]; P_ = lambda n: pref + n; st = info["st"]; ex = tinta_corpo(pref, forma, mat, o, info, parte="manico")
    info["anse"] = []
    if "prof" not in info:                                  # tagliere: presa a linguetta
        if man in ("uno", "due_anse") and info.get("quadro"):
            Lq, Wq = info["quadro"]; ht = info["H"]
            for k, sg in enumerate([1] if man == "uno" else [1, -1]):
                x0 = sg * Lq / 2; x1 = sg * (Lq / 2 + 0.09)
                bm = prisma([(min(x0, x1) - 0.005 * sg, -0.025), (max(x0, x1) + 0.005 * sg, -0.025), (max(x0, x1), 0.025), (min(x0, x1), 0.025)], info["zf"], info["zf"] + ht * 0.85)
                pezzo(P_(f"presa_{k + 1}"), bm, 0.003, 0, smusso=0.002, spigoli=0.0006, posa=posa); unisci(P_(f"presa_{k + 1}"), P_("corpo")); info["parti"].append(P_(f"presa_{k + 1}"))
        elif man != "nessuno": non_si_applica("manici", "il tagliere tondo non ha prese")
        return
    zf = info["zf"]; zr = info["zrim"]; Rx = info["R"]; d = info["d"]; t = info["t"]
    nastro = not _metallo(mat)
    w = float(np.clip(Rx * 0.28, 0.013, 0.032)) if nastro else float(np.clip(Rx * 0.12, 0.008, 0.014)); s = 0.008 if nastro else 0.006
    if mat == "legno_tornito": w, s = w * 1.1, 0.01
    piatte = forma in ("ciotola", "scodella_con_tesa", "catino_o_bacile", "piatto_o_tagliere")
    if man == "uno":
        if forma == "padella_con_manico":
            L = d["manico"]; ang = math.pi / 2; u = np.array([0.0, 1.0, 0.0])
            P0 = u * (info["rim"] - t * 1.5) + [0, 0, zr - 0.006]; P3 = P0 + u * L + [0, 0, L * 0.12]
            pts = ricampiona(bezier(P0, P0 + u * L * 0.3, P3 - u * L * 0.3 - [0, 0, L * 0.05], P3, 40), 0.003)
            if _metallo(mat): bm = nastro_tubo(pts, np.linspace(0.026, 0.02, len(pts)), 0.0045, giri=10, lato=(1, 0, 0))
            else: pts = pts[: len(pts) * 2 // 3]; bm = nastro_tubo(pts, np.linspace(0.03, 0.024, len(pts)), np.linspace(0.03, 0.024, len(pts)), giri=14)
            _pz(P_("manico"), bm, mat, st, posa, ex); unisci(P_("manico"), P_("corpo")); info["parti"].append(P_("manico"))
            fine = pts[-1]
            if _metallo(mat):            # anello in fondo per appenderla
                rg = 0.012; bm = chiusa(cerchio_sez(rg, 0.0, 0.0028, 8), 24)
                off = fine + [0, rg * 0.85, 0.0]          # occhiello piatto in fondo al manico
                _pz(P_("anello"), bm, mat, st, lambda P, f=posa, off=off: f(P + off), ex)
                unisci(P_("anello"), P_("manico")); info["parti"].append(P_("anello")); fine = off + [0, rg - 0.0028, 0]
            info["anse"].append({"tipo": "padella", "fine": fine})
        elif forma == "pentola_tripode":
            ang = math.pi / 2; u = np.array([0.0, 1.0, 0.0]); zs = zf + d["spalla"]; r0 = parete(info, zs, ang) - t
            P0 = u * r0 + [0, 0, zs]; P3 = P0 + u * Rx * 0.75 + [0, 0, Rx * 0.32]
            pts = ricampiona([P0, P3], 0.003); w_ = np.linspace(0.026, 0.018, len(pts)) * (0.6 + 0.4 * o.get("sc", 1))
            _pz(P_("manico"), nastro_tubo(pts, w_, w_, giri=14), mat, st, posa, ex); unisci(P_("manico"), P_("corpo")); info["parti"].append(P_("manico"))
            info["anse"].append({"tipo": "pipkin", "fine": P3})
        elif piatte:
            orecchia(P_("orecchia_1"), info, math.pi / 2, zr - 0.001, float(np.clip(Rx * 0.28, 0.022, 0.05)), posa, mat, ex)
            unisci(P_("orecchia_1"), P_("corpo")); info["parti"].append(P_("orecchia_1"))
        else:
            if forma in ("boccale_con_coperchio", "bicchiere_o_coppa"): z_t = zr - max(0.012, (zr - zf) * 0.1); z_b = zf + (zr - zf) * 0.22
            else: z_t = zf + d["spalla"] + (zr - zf - d["spalla"]) * 0.35; z_b = zf + d.get("pancia_z", (zr - zf) * 0.35)
            if forma == "bicchiere_o_coppa" and o["pie"] == "piede_alto": z_b = zf + (zr - zf) * 0.4
            L = float(np.clip(Rx * 0.55, 0.022, 0.07)); pts = ansa_verticale(P_("ansa_1"), info, math.pi / 2, z_t, z_b, L, w, s, posa, mat, ex)
            unisci(P_("ansa_1"), P_("corpo")); info["parti"].append(P_("ansa_1")); info["anse"].append({"tipo": "anello", "punti": pts, "z_t": z_t})
    elif man == "due_anse":
        for k, ang in enumerate((0.0, math.pi)):
            nome = P_(f"ansa_{k + 1}")
            if piatte:
                orecchia(nome, info, ang, zr - 0.001, float(np.clip(Rx * 0.22, 0.02, 0.045)), posa, mat, ex)
            else:
                if forma == "bottiglia_o_fiasca": z_b = zf + d["spalla"]; z_t = z_b + (zr - z_b) * 0.45; L = 0.016
                elif forma == "bicchiere_o_coppa": z_t = zr - (zr - zf) * 0.15; z_b = zf + (zr - zf) * 0.35; L = float(np.clip(Rx * 0.45, 0.018, 0.04))
                else: z_t = zf + d["spalla"]; z_b = zf + d.get("pancia_z", (zr - zf) * 0.45); L = float(np.clip(Rx * 0.3, 0.018, 0.05))
                if z_t - z_b < 0.025: z_b = z_t - 0.025
                ansa_verticale(nome, info, ang, z_t, z_b, L, w * 0.85, s, posa, mat, ex, uscita=0.35)
            unisci(nome, P_("corpo")); info["parti"].append(nome)
    elif man == "manico_ad_arco":
        ra = info["rim"]; zt = zr + 0.012; rg = 0.008
        for k, sg in enumerate((1, -1)):
            nome = P_(f"orecchia_{k + 1}")
            bm = scatola(min(sg * (ra - t * 1.5), sg * (ra + 0.005)), max(sg * (ra - t * 1.5), sg * (ra + 0.005)), -0.012, 0.012, zr - 0.03, zt + 0.004)
            pezzo(nome, bm, 0.0015, 0, smusso=0.002, spigoli=0.0, materia="oggetto", colore=st["base"], extra=ex, posa=posa)
            CAMBIA_MAT.append((nome, st)); unisci(nome, P_("corpo")); info["parti"].append(nome)
        su = o.get("arco_su", True); ang_a = 0.0 if su else math.radians(72)
        Ra = ra + 0.004; ff = np.linspace(0.04, math.pi - 0.04, 70)
        pts = np.c_[Ra * np.cos(ff), np.zeros_like(ff), zt + Ra * 0.95 * np.sin(ff)]
        pts = np.r_[[[Ra + 0.0, 0, zt - 0.002]], pts, [[-Ra - 0.0, 0, zt - 0.002]]]
        M = rot_x(ang_a); c0 = np.array([0, 0, zt]); pts = (pts - c0) @ M.T + c0
        pts = ricampiona(pts, 0.003); bm = nastro_tubo(pts, 0.007, 0.007, giri=8)
        pezzo(P_("arco"), bm, 0.0015, 0, smusso=0.0, spigoli=0.0, materia="oggetto", foglio=0.0003, colore=FER["base"],
              extra=lambda P, N, c: mescola(c, smooth(0.3, 0.9, rumore(P, 40, 3, 5)), FER["ruggine"], 0.35), posa=posa)
        unisci(P_("arco"), P_("orecchia_*")); info["parti"].append(P_("arco"))
        top = pts[np.argmax(pts[:, 2])]; info["anse"].append({"tipo": "arco", "fine": top})
    # beccuccio a cannello
    if o["boc"] == "beccuccio_a_cannello" and forma not in PIANI:
        u = np.array([math.cos(DAVANTI), math.sin(DAVANTI), 0.0]); zs = zf + d.get("pancia_z", (zr - zf) * 0.4) * 0.6 + d["spalla"] * 0.4
        r0 = parete(info, zs, DAVANTI) - t; P0 = u * r0 + [0, 0, zs]; P3 = u * (Rx * 1.25 + 0.02) + [0, 0, zr - 0.006]
        pts = ricampiona(bezier(P0, P0 + u * Rx * 0.35 + [0, 0, 0.01], P3 - u * 0.02 - [0, 0, 0.03], P3, 40), 0.0025)
        w_ = np.linspace(0.022, 0.011, len(pts)) * (0.7 + 0.3 * o.get("sc", 1))
        _pz(P_("cannello"), nastro_tubo(pts, w_, w_, giri=14), mat, st, posa, ex); unisci(P_("cannello"), P_("corpo")); info["parti"].append(P_("cannello"))

def coperchio(pref, forma, mat, o, info, posa, rr):
    cop = o["cop"]; P_ = lambda n: pref + n
    if cop == "nessuno" or "prof" not in info: return
    st = info["st"]; zr = info["zrim"]; rim = info["rim"]; t = info["t"]; ex = tinta_corpo(pref, forma, mat, o, info, parte="coperchio")
    if cop == "appoggiato" and forma == "bottiglia_o_fiasca":       # tappo di sughero o di legno nel collo
        rc = max(0.004, info["d"]["collo"] - t + 0.0004); bm = solido([(0, zr - 0.014), (rc * 0.92, zr - 0.014), (rc, zr - 0.006), (rc, zr + 0.004),
                                                                       (rc * 1.35, zr + 0.006), (rc * 1.35, zr + 0.012), (rc * 1.1, zr + 0.015), (0, zr + 0.015)], 28)
        pezzo(P_("tappo"), bm, 0.0012, 2, smusso=0.0, spigoli=0.0, materia="oggetto", foglio=0.0003, colore=TIN["truciolo"] * 0.8,
              extra=lambda P, N, c: mescola(c, smooth(0.2, 0.9, rumore(P, 300, 3, 9)), TIN["truciolo"] * 0.5, 0.5), posa=posa)
        unisci(P_("tappo"), P_("corpo")); info["parti"].append(P_("tappo")); info["zrim"] = zr + 0.015; return
    if cop == "a_cerniera":
        rl = rim + 0.003; hd = max(0.006, rl * 0.25); hz = np.array([0.0, rim + 0.006, zr + 0.004])
        pr = [(0, 0), (rl, 0), (rl, 0.003), (rl * 0.85, hd * 0.5), (rl * 0.35, hd), (0, hd * 1.05)]
        if mat == "legno_tornito": pr = [(0, 0), (rl, 0), (rl, 0.008), (0, 0.008)]
        bm = solido(pr, lati_per(rl))
        # pollice sopra la cerniera
        apri = math.radians(72) if o.get("apri") else 0.0
        M = rot_x(-apri)
        lid_off = np.array([0.0, 0.0, zr - 0.0005])
        def posa_l(P, f=posa, M=M, hz=hz, lid_off=lid_off): return f((P + lid_off - hz) @ M.T + hz)
        nome = P_("coperchio")
        pezzo(nome, bm, 0.0015, 2, smusso=0.0, spigoli=0.0, materia="legno" if mat == "legno_tornito" else "oggetto", foglio=0.0003, colore=st["base"], extra=ex, posa=posa_l)
        if mat != "legno_tornito": CAMBIA_MAT.append((nome, st))
        bm = prisma([(-0.009, rim - 0.004), (0.009, rim - 0.004), (0.006, rim + 0.012), (-0.006, rim + 0.012)], 0.0, 0.004)
        bm2 = scatola(-0.0035, 0.0035, rim + 0.004, rim + 0.011, 0.003, 0.02)
        pezzo(P_("pollice"), bm2, 0.0012, 2, smusso=0.001, spigoli=0.0, materia="oggetto", colore=st["base"], extra=ex, posa=posa_l)
        CAMBIA_MAT.append((P_("pollice"), st)); unisci(P_("pollice"), nome)
        bm = nastro_tubo(ricampiona([hz - [0.011, 0, 0], hz + [0.011, 0, 0]], 0.002), 0.008, 0.008, giri=10)
        _pz(P_("cerniera"), bm, mat if mat != "legno_tornito" else "peltro", st if mat != "legno_tornito" else STOV("peltro"), posa)
        # attacco: dal bordo alla cerniera, sopra l'ansa
        z_t = info["anse"][0]["z_t"] if info.get("anse") and "z_t" in info["anse"][0] else zr - 0.012
        bm = scatola(-0.007, 0.007, rim - t * 1.2, hz[1] + 0.002, min(z_t - 0.006, zr - 0.016), hz[2] - 0.001)
        pezzo(P_("attacco"), bm, 0.0012, 2, smusso=0.0015, spigoli=0.0, materia="oggetto", colore=st["base"] if mat != "legno_tornito" else STOV("peltro")["base"], extra=ex, posa=posa)
        CAMBIA_MAT.append((P_("attacco"), st if mat != "legno_tornito" else STOV("peltro")))
        unisci(nome, P_("cerniera")); unisci(P_("cerniera"), P_("attacco")); unisci(P_("attacco"), P_("corpo"))
        info["parti"] += [nome, P_("pollice"), P_("cerniera"), P_("attacco")]
        if not o.get("apri"): info["zrim"] = zr + hd
        return
    # appoggiato: coperchio a cupola con pomolo (di legno sugli orci di terracotta, a volte)
    legno_c = forma == "orcio_da_dispensa" and mat in CERAMICHE and rr.random() < 0.5
    rl = rim + 0.005; hd = max(0.008, rl * u_(rr, 0.18, 0.32)); rk = max(0.006, rl * 0.15); hk = max(0.01, rl * 0.2)
    if legno_c: pr = [(0, 0), (rl, 0), (rl, 0.012), (rk * 1.5, 0.012), (rk, 0.012 + hk * 0.6), (rk * 1.3, 0.012 + hk), (0, 0.012 + hk)]
    else: pr = [(0, 0), (rim - t, 0), (rim - t, -0.006), (rim - t - 0.003, -0.006), (rim - t - 0.003, 0.0005), (rl, 0.0), (rl, 0.003),
                (rl * 0.8, hd * 0.55), (rk * 1.3, hd), (rk, hd + 0.002), (rk * 1.4, hd + hk * 0.8), (rk * 1.2, hd + hk), (0, hd + hk)]
    bm = solido(pr, lati_per(rl))
    nome = P_("coperchio"); ac = o.get("coperchio_a")
    if o.get("apri") and ac is not None:            # posato accanto, per far vedere cosa c'è dentro
        pl = lambda P, f=o["posa_supporto"], ac=ac, dz=(-0.0062 if legno_c else -0.0008): f(P + ac + [0, 0, dz])
        info["coperchio_accanto"] = nome
    else: pl = lambda P, f=posa, z=zr - 0.0004: f(P + [0, 0, z]); info["zrim"] = zr + hd + hk
    mt = "legno" if (legno_c or mat == "legno_tornito") else "oggetto"
    pezzo(nome, bm, 0.0015, 0, smusso=0.0, spigoli=0.0, materia=mt, foglio=0.0003, colore=st["base"], extra=ex if mt == "oggetto" else None, posa=pl)
    if mt == "oggetto": CAMBIA_MAT.append((nome, st))
    if "coperchio_accanto" not in info: unisci(nome, P_("corpo"))
    info["parti"].append(nome)

def anello_interno(info, z):
    return max(0.002, parete(info, z, 0.0) - info["t"] * 1.08)

def contenuto(pref, forma, mat, o, info, posa, rr):
    cont = o["cont"]; P_ = lambda n: pref + n
    if cont == "vuoto": return
    sc = o.get("sc", 1.0); zf = info["zf"]
    if "prof" not in info:                       # tagliere: pane e frutta sul piano
        if cont == "pane_frutta": frutta(pref, info, posa, rr, lambda rho: zf + info["piano"], info["R"] * 0.8)
        return
    zr = info["zrim"] if forma != "bottiglia_o_fiasca" else info["d"]["zrim"] + zf
    t = info["t"]; prof = info["prof"]; z0 = zf + z_fondo(prof, 0.0) + t * 1.05
    if cont in ("acqua", "vino_o_birra", "zuppa_o_porridge") or (cont == "fiori_o_altro" and forma == "orcio_da_dispensa"):
        f = R.misura("riempito") if not pref else u_(rr, 0.45, 0.8)
        if forma in ("bottiglia_o_fiasca", "brocca"): f = max(f, 0.86)
        zl = z0 + f * (info["d"]["zrim"] + zf - z0)
        if cont == "fiori_o_altro":      # orcio di grano
            ri = anello_interno(info, zl) + 0.0008; pr = [(0, zl + min(0.03, ri * 0.5)), (ri * 0.5, zl + min(0.03, ri * 0.5) * 0.75), (ri, zl)]
            bm = giro(curva(pr, 0.003), dentro=False)
            pezzo(P_("grano"), bm, 0.002, 0, smusso=0.0, spigoli=0.0, materia="oggetto", foglio=0.002, colore=TIN["grano"],
                  extra=lambda P, N, c: mescola(c, smooth(0.0, 1.0, rumore(P, 400, 2, 3)), TIN["grano"] * 0.6, 0.5), posa=posa)
            unisci(P_("grano"), P_("corpo")); info["parti"].append(P_("grano")); return
        zz = np.linspace(z0, zl, max(3, int((zl - z0) / 0.004) + 1))
        rings = [(float(z), anello_interno(info, z)) for z in zz]; rings[-1] = (rings[-1][0], rings[-1][1] + 0.0008)
        rl = rings[-1][1]; pelo = [(float(r), zl) for r in np.arange(0.0, rl, 0.0035)] + [(r, z) for (z, r) in rings[::-1]] + [(0.0, z0)]
        bm = applica_deforma(giro(np.array(pelo), lati=lati_per(rl)), info.get("deforma"))
        if cont == "acqua": col = np.minimum(TIN["acqua"] * 1.7, 1)
        elif cont == "vino_o_birra": col = TIN["birra"] if (forma == "boccale_con_coperchio" or mat in ("legno_tornito", "gres")) else TIN["vino"]
        else: col = TIN["porridge"] if (mat == "legno_tornito" and rr.random() < 0.6) else TIN["zuppa"]
        liq = {"_metallico": 0.0, "_ruvido": 0.08 if cont != "zuppa_o_porridge" else 0.5, "_trasparente": 0.85 if cont == "acqua" else 0.0, "base": col}
        pezzo(P_("liquido"), bm, 0.002, 2, smusso=0.0, spigoli=0.0, materia="oggetto", foglio=0.0003, colore=col, posa=posa)
        CAMBIA_MAT.append((P_("liquido"), liq)); unisci(P_("liquido"), P_("corpo")); info["parti"].append(P_("liquido"))
        if cont == "zuppa_o_porridge":           # pezzi che galleggiano: pane, verdure, erbe
            ri = rings[-1][1]; n = int(rr.integers(4, 8))
            for k in range(n):
                a = rr.uniform(0, 2 * math.pi); rho = ri * math.sqrt(rr.uniform(0.0, 0.5)); rk = max(0.004, min(0.012, ri * 0.14)) * u_(rr, 0.6, 1.0)
                col_k = [TIN["pane"], lin((0.85, 0.45, 0.1)), lin((0.3, 0.45, 0.12)), TIN["crosta"]][k % 4]
                bm = solido([(0, -rk * 0.6), (rk * 0.8, -rk * 0.4), (rk, 0), (rk * 0.8, rk * 0.4), (0, rk * 0.5)], 12)
                nome = P_(f"boccone_{k + 1}")
                pezzo(nome, bm, 0.0015, 2, smusso=0.0, spigoli=0.0, materia="oggetto", foglio=0.0003, colore=col_k,
                      posa=lambda P, f=posa, c=(rho * math.cos(a), rho * math.sin(a), zl): f(P + c))
                unisci(nome, P_("liquido")); info["parti"].append(nome)
        return
    if cont == "pane_frutta":
        if info["rim"] < 0.05: non_si_applica("contenuto", "bocca troppo stretta per pane e frutta"); return
        rho_max = anello_interno(info, zf + info["d"]["zrim"] * 0.9) * 0.82
        frutta(pref, info, posa, rr, lambda rho: zf + z_fondo(prof, min(rho, info["Rb"] * 0.98 if forma in PIANI else rho)) + t * 1.05, rho_max)
        return
    # fiori: steli che partono dalla parete di dentro sotto la bocca
    n = int(rr.integers(5, 10)); zs = zr - min(0.03, (zr - zf) * 0.25)
    ri = anello_interno(info, zs); hfi = u_(rr, 0.14, 0.26) * (0.7 + 0.3 * sc); cols = [TIN["fiore_giallo"], TIN["fiore_bianco"], TIN["fiore_viola"]]
    for k in range(n):
        a = DAVANTI + k * 2 * math.pi / n + rr.uniform(-0.2, 0.2); ua = np.array([math.cos(a), math.sin(a), 0.0])
        P0 = ua * (ri - 0.0006) + [0, 0, zs]; out = rr.uniform(0.3, 0.9)
        P3 = ua * (ri * 0.3 + hfi * out * 0.5) + [0, 0, zr + hfi * rr.uniform(0.7, 1.0)]
        pts = ricampiona(bezier(P0, P0 - ua * ri * 0.6 + [0, 0, 0.02], P3 - ua * 0.02 - [0, 0, hfi * 0.4], P3, 30), 0.003)
        nome = P_(f"stelo_{k + 1}")
        pezzo(nome, nastro_tubo(pts, 0.003, 0.003, giri=6), 0.001, 2, smusso=0.0, spigoli=0.0, materia="oggetto", foglio=0.0002, colore=TIN["stelo"], posa=posa)
        unisci(nome, P_("corpo")); info["parti"].append(nome)
        rf = u_(rr, 0.01, 0.018); col = cols[k % 3]
        bm = solido([(0, -0.002), (rf * 0.4, -0.002), (rf, 0.0), (rf * 0.9, 0.002), (rf * 0.25, 0.003), (rf * 0.22, 0.005), (0, 0.006)], 16)
        nome2 = P_(f"fiore_{k + 1}"); petali = 5 + k % 3
        pezzo(nome2, bm, 0.001, 2, smusso=0.0, spigoli=0.0, materia="oggetto", foglio=0.0002, colore=col,
              locale=lambda P, N, rf=rf, pe=petali: P * np.c_[0.75 + 0.25 * np.cos(pe * np.arctan2(P[:, 1], P[:, 0])), 0.75 + 0.25 * np.cos(pe * np.arctan2(P[:, 1], P[:, 0])), np.ones(len(P))],
              extra=lambda P, N, c: mescola(c, (np.hypot(P[:, 0], P[:, 1]) < 0.004).astype(float), TIN["fiore_giallo"] * 0.7, 0.9), posa=lambda P, f=posa, c=P3: f(P + c - [0, 0, 0.001]))
        unisci(nome2, nome); info["parti"].append(nome2)

def frutta(pref, info, posa, rr, z_di, rho_max):
    """Pane e frutta (mele, pere, una pagnotta) posati sul fondo: ognuno tocca il piano o il fondo."""
    P_ = lambda n: pref + n; n = R.scelta("frutti"); messi = []
    pane = info["forma"] in PIANI and rr.random() < 0.6
    if pane:
        rp = min(rho_max * 0.55, 0.09); hp = rp * 0.55
        bm = solido([(0, 0), (rp * 0.9, 0), (rp, hp * 0.25), (rp * 0.85, hp * 0.7), (rp * 0.4, hp * 0.98), (0, hp)], 40)
        pezzo(P_("pane"), bm, 0.002, 2, smusso=0.0, spigoli=0.0, materia="oggetto", foglio=0.0003, colore=TIN["pane"],
              locale=lambda P, N, rp=rp: P - N * (0.004 * (((np.abs(P[:, 0]) < 0.004) | (np.abs(P[:, 1]) < 0.004)) & (P[:, 2] > rp * 0.2)))[:, None],
              extra=lambda P, N, c: mescola(mescola(c, smooth(0.0, 1.0, P[:, 2] / max(P[:, 2].max(), 1e-6)), TIN["crosta"], 0.6),
                                            ((np.abs(P[:, 0]) < 0.005) | (np.abs(P[:, 1]) < 0.005)).astype(float), TIN["farina"], 0.6),
              posa=lambda P, f=posa, z=z_di(0.0): f(P + [0, 0, z - 0.0008]))
        unisci(P_("pane"), P_("corpo")); info["parti"].append(P_("pane")); messi.append((0.0, 0.0, rp, z_di(0.0) + hp - rp * 1.45, None)); n = max(2, n - 2)
    sopra = {}                                   # frutti posati sopra altri (mucchio): nome -> (quota, su chi)
    for k in range(n):
        rf = float(np.clip(rho_max * u_(rr, 0.3, 0.42), 0.018, 0.04)); su = None
        for _ in range(40):
            a = rr.uniform(0, 2 * math.pi); rho = rr.uniform(0, max(0.0, rho_max - rf))
            x, y = rho * math.cos(a), rho * math.sin(a)
            if all(math.hypot(x - mx, y - my) > rf + mr - 0.003 for mx, my, mr, *_ in messi): break
        else:                                    # nessun posto libero sul fondo: sopra un frutto già messo
            if not messi: continue
            j = int(rr.integers(0, len(messi))); mx, my, mr, mz, mn = messi[j] + ((None, None) if len(messi[j]) == 3 else ())
            if mn is None: continue
            a = rr.uniform(0, 2 * math.pi); x, y = mx + 0.4 * mr * math.cos(a), my + 0.4 * mr * math.sin(a); su = (mz + mr * 1.45, mn)
        pera = rr.random() < 0.3; col = TIN["pera"] if pera else (TIN["mela"] if rr.random() < 0.6 else TIN["mela_gialla"])
        if pera: pr = [(0, 0.0), (rf * 0.6, 0.002), (rf, rf * 0.6), (rf * 0.7, rf * 1.3), (rf * 0.45, rf * 1.7), (0.002, rf * 1.9), (0, rf * 1.92)]
        else: pr = [(0, rf * 0.15), (rf * 0.5, 0.0), (rf * 0.95, rf * 0.5), (rf, rf * 0.9), (rf * 0.75, rf * 1.5), (rf * 0.25, rf * 1.6), (0, rf * 1.45)]
        bm = solido(pr, 28); nome = P_(f"frutto_{k + 1}"); zz = z_di(math.hypot(x, y)) if su is None else su[0]; tilt = rot_x(rr.uniform(-0.3, 0.3)) @ rot_y(rr.uniform(-0.3, 0.3))
        messi.append((x, y, rf, zz, nome))
        pezzo(nome, bm, 0.0015, 2, smusso=0.0, spigoli=0.0, materia="oggetto", foglio=0.0003, colore=col,
              extra=lambda P, N, c, rf=rf: c + (c * 0.6 + TIN["mela_gialla"][None, :] * 0.4 - c) * (0.6 * smooth(0.3, 0.9, rumore(P, 60, 3, 11)) * (P[:, 2] > rf * 0.6))[:, None],
              posa=lambda P, f=posa, c=(x, y, zz - 0.001), M=tilt: f(P @ M.T + c))
        unisci(nome, P_("corpo") if su is None else su[1])
        info["parti"].append(nome)

# ---------------------------------------------------------------- superfici: vetrina, decoro, segni
SCHEGGIA = R.segno("scheggiatura") if MATP in CERAMICHE else None
AMMACCA = R.segno("ammaccatura") if MATP in METALLI else None
CREPA = R.segno("crepa") if MATP in CERAMICHE + ("legno_tornito",) else None
PATINA = R.segno("patina") if MATP in METALLI else None
GRAFFI = R.segno("graffi_di_coltello") if FORMA in ("piatto_o_tagliere", "scodella_con_tesa") else None
MACCHIE = R.segno("macchie")
VISTA_DENTRO = ("piatto_o_tagliere", "catino_o_bacile", "scodella_con_tesa", "padella_con_manico")

def verso(P, N, rad):
    """+1 se le normali guardano fuori dal solido (lette sui vertici più lontani dall'asse), altrimenti -1."""
    m = rad >= np.percentile(rad, 97); v = np.mean((N[m, 0] * P[m, 0] + N[m, 1] * P[m, 1]) / rad[m]) if m.any() else 1.0
    return 1.0 if v >= 0 else -1.0

def scudo(u, v, w, h):
    """Maschera di uno scudo (alto 2h, largo 2w, punta in basso) e del suo partito: 1 dentro; metà destra 2."""
    dentro = (v < h * 0.65) & (v > -h) & (np.abs(u) < w * np.where(v > 0, 1.0, np.sqrt(np.clip(1 - (v / h) ** 2, 0, 1))))
    return dentro.astype(float), ((u > 0) & dentro).astype(float)

def dati_decoro(pref, forma, info, rr):
    if "dec" in info: return info["dec"]
    zr = info["d"]["zrim"]; d = {"zg": zr * u_(rr, 0.25, 0.5), "gocce": rr.uniform(0, 2 * math.pi, 5), "lg": rr.uniform(0.01, 0.04, 5),
         "a_sch": rr.uniform(0, 2 * math.pi), "a_cr": rr.uniform(0, 2 * math.pi), "a_amm": rr.uniform(0, 2 * math.pi), "z_amm": u_(rr, 0.25, 0.6) * zr,
         "a_mac": rr.uniform(0, 2 * math.pi, 3), "n_motivo": int(rr.choice([6, 8, 10, 12])), "fondo_fuoco": u_(rr, 0.4, 0.7),
         "doratura_piena": rr.random() < 0.45, "n_rot": int(rr.integers(40, 90)), "z_band": (u_(rr, 0.55, 0.7), u_(rr, 0.72, 0.85)), "seme": int(rr.integers(0, 999))}
    info["dec"] = d; return d

def tinta_corpo(pref, forma, mat, o, info, parte="corpo"):
    st = STOV(mat); dec = o["dec"]; vet = o["vet"]
    def ext(P, N, c):
        d = dati_decoro(pref, forma, info, R.caso("decoro:" + pref)); zf = info.get("zf", 0.0); zr = info["d"]["zrim"]
        zz = P[:, 2] - zf; rad = np.hypot(P[:, 0], P[:, 1]) + 1e-9; th = np.arctan2(P[:, 1], P[:, 0]) % (2 * math.pi)
        N = N * verso(P, N, rad)
        fuori = (N[:, 0] * P[:, 0] + N[:, 1] * P[:, 1]) / rad > -0.2 if parte == "corpo" else np.ones(len(P), bool)
        if parte == "corpo" and forma in VISTA_DENTRO: vista = ~fuori | (N[:, 2] > 0.6)
        else: vista = fuori
        vis = vista.astype(float); sd = d["seme"]
        # --- materiale
        if mat == "terracotta_grezza":
            c = mescola(c, smooth(0.2, 0.9, rumore(P, 12, 3, sd)), st["chiaro"], 0.35); c = mescola(c, smooth(0.55, 1.0, rumore(P, 5, 3, sd + 1)), st["scuro"], 0.45)
        elif mat == "ceramica_invetriata":
            vc = st.get(vet, st["verde"]); gl = (zz > d["zg"] - sum(l * campana(dang(th, a), 0.08) for a, l in zip(d["gocce"], d["lg"] * 2.5))) | ~fuori
            c = mescola(c, smooth(0.3, 0.9, rumore(P, 10, 3, sd)), st["chiaro"], 0.3)
            base_v = c * 0.35 + vc[None, :] * 0.65 if vet != "bianco_smaltato" else np.repeat(st["bianco_smaltato"][None, :], len(c), 0)
            c = c + (base_v - c) * (0.9 * gl.astype(float))[:, None]
            c = mescola(c, gl * smooth(0.4, 1.0, rumore(P, 25, 3, sd + 2)), vc * 0.75, 0.3)
        elif mat == "gres":
            vc = {"giallo_bruno": st["bruno"], "verde": st["verde"], "bianco_smaltato": st["bianco_smaltato"], "blu": st["bianco_smaltato"]}.get(vet, st["bruno"])
            c = mescola(c, np.ones(len(P)), vc, 0.7)
            mac = smooth(0.5, 0.75, rumore(P, 60, 2, sd) * 0.6 + rumore(P * [1, 1, 0.4], 25, 3, sd + 1) * 0.4)       # «pelle di tigre» del gres salino
            c = mescola(c, mac, vc * 0.5, 0.65 if vet == "giallo_bruno" else 0.25)
            if vet == "blu": c = mescola(c, ((zz > zr * d["z_band"][0]) & (zz < zr * d["z_band"][1])).astype(float) * fuori, st["blu"], 0.85)
        elif mat == "maiolica":
            c = mescola(c, ((zz < 0.006) & fuori & (forma not in PIANI)).astype(float), st["impasto"], 0.9)
        elif mat == "vetro":
            c = mescola(c, smooth(0.0, 1.0, rumore(P, 8, 2, sd)), st["chiaro"], 0.25)
        elif mat in METALLI:
            c = mescola(c, smooth(0.5, 1.0, rumore(P, 18, 3, sd)), st["chiaro"], 0.35)
            if mat == "argento_dorato" and not d["doratura_piena"]:
                oro = ((zz > zr * 0.88) | (zz < zr * 0.1) | (parte != "corpo")).astype(float); c = mescola(c, 1 - oro, st["argento"], 0.95)
        elif mat == "legno_tornito":
            k = R.scelta("giri_tornio"); righe = np.zeros(len(P))
            for f in np.linspace(0.15, 0.92, k): righe = np.maximum(righe, campana(zz - zr * f, 0.0009))
            c = mescola(c, righe * fuori, COL["vena"] * 0.7, 0.6)
            if info["d"]["doghe"]:
                nd = R.scelta("doghe"); fase = (th * nd / (2 * math.pi)) % 1.0
                c = mescola(c, (np.minimum(fase, 1 - fase) < 0.012).astype(float), COL["vena"] * 0.45, 0.9)
        # --- vetrina di maiolica e decoro
        col1 = st.get(vet, st.get("blu", st["scuro"])) if mat in ("maiolica", "ceramica_invetriata", "gres") else None
        if mat == "maiolica" and (vet == "bianco_smaltato" or col1 is None): col1 = st["blu"]
        col2 = st.get("giallo_bruno", st["scuro"]) if mat == "maiolica" else None
        u_v = zz / max(zr, 1e-6)
        if dec == "dipinto":
            if forma in VISTA_DENTRO:
                rr_ = rad / max(info["R"], 1e-6)
                motivo = (np.abs(rr_ - 0.92) < 0.025) | (np.abs(rr_ - 0.55) < 0.02) | ((rr_ < 0.4) & (np.cos(d["n_motivo"] * th) * (0.4 - rr_) > 0.06))
                motivo2 = (rr_ > 0.62) & (rr_ < 0.86) & (np.cos(d["n_motivo"] * 2 * th + rr_ * 20) > 0.6)
            else:
                motivo = (np.abs(u_v - 0.93) < 0.02) | (np.abs(u_v - d["z_band"][0]) < 0.015) | (np.abs(u_v - d["z_band"][1]) < 0.015)
                motivo2 = (u_v > d["z_band"][0] + 0.03) & (u_v < d["z_band"][1] - 0.03) & (np.cos(d["n_motivo"] * th + 6 * np.sin(u_v * 20)) > 0.55)
            if mat == "maiolica": c = mescola(mescola(c, motivo * vis, col1, 0.92), motivo2 * vis, col2, 0.85)
            elif mat == "ceramica_invetriata": c = mescola(mescola(c, motivo * vis, st["ingobbio"], 0.85), motivo2 * vis, st["bruno"], 0.7)
            elif mat == "terracotta_grezza": c = mescola(c, (motivo | motivo2) * vis, st["rosso"], 0.8)
            elif mat == "vetro": c = mescola(mescola(c, motivo * vis, st["smalto_bianco"], 0.9), motivo2 * vis, st["smalto_rosso"], 0.9)
            elif mat == "legno_tornito": c = mescola(mescola(c, motivo * vis, TIN["pittura_rossa"], 0.85), motivo2 * vis, lin((0.08, 0.07, 0.06)), 0.8)
        elif mat == "maiolica" and vet != "bianco_smaltato" and parte == "corpo":
            c = mescola(c, ((u_v > 0.94) & vis.astype(bool)).astype(float), col1, 0.9)
        if dec == "inciso_o_graffito":
            if mat in ("ceramica_invetriata", "terracotta_grezza"):          # graffito: ingobbio chiaro graffiato fino al corpo
                zona = vis * ((u_v > 0.3) if forma not in VISTA_DENTRO else 1.0)
                c = mescola(c, zona, st["ingobbio"] * (0.55 if mat == "ceramica_invetriata" else 1.0) + (st.get(vet, st["giallo_bruno"]) * 0.45 if mat == "ceramica_invetriata" else 0), 0.85)
            linee = incisioni(P, zz, th, rad, forma, info, d) * vis
            c = mescola(c, linee, (st["scuro"] if mat not in ("ceramica_invetriata", "terracotta_grezza") else st["base"] * 0.9), 0.85)
        if dec == "stampato_o_a_rotella":
            c = mescola(c, stampi(P, zz, th, rad, forma, info, d) * vis, st["scuro"], 0.45)
        if dec == "stemma" and parte == "corpo":
            m1, m2 = maschera_stemma(P, zz, th, rad, forma, info)
            t1, t2 = TIN["pittura_rossa"], (TIN["oro"] if mat not in ("argento",) else lin((0.12, 0.2, 0.55)))
            if mat == "legno_tornito": t1 = TIN["pittura_blu"]
            c = mescola(mescola(c, m1 * vis, t1, 0.92), m2 * vis, t2, 0.92)
        if dec == "sbalzato" and mat in METALLI:
            c = mescola(c, smooth(0.0002, 0.0015, sbalzo(P, zz, th, rad, forma, info, d)), st["chiaro"], 0.4)
        # --- segni
        if FUL == "fuliggine_sul_fondo" and not pref:
            c = mescola(c, smooth(zr * d["fondo_fuoco"], 0.0, zz) * fuori * smooth(0.2, 0.8, rumore(P, 9, 3, sd + 5) + 0.6), lin((0.05, 0.045, 0.04)), 0.95)
        if PATINA and mat in METALLI and parte != "liquido":
            k_ = smooth(0.35, 0.9, rumore(P, 14, 3, sd + 6)); verde = mat == "ottone_bronzo"
            c = mescola(c, k_, st["patina"], 0.55 * min(PATINA, 1.2) * (0.6 if verde else 1.0))
        if MACCHIE and not pref and mat not in ("vetro",):
            dr = sum(campana(dang(th, a), 0.05) for a in d["a_mac"]) * smooth(zr * 0.5, zr, zz) * fuori
            c = mescola(c, np.clip(dr, 0, 1), TIN["vino"] if CONT == "vino_o_birra" else COL["sporco"], 0.4 * MACCHIE)
        if CREPA and not pref and parte == "corpo":
            dl = dang(th, d["a_cr"]) * rad; zc = np.clip((zr - zz) / (zr * 0.45 * CREPA), 0, 1)
            linea = (np.abs(dl - 0.006 * np.sin(zz * 180)) < 0.0012) & (zc < 1)
            c = mescola(c, linea.astype(float), lin((0.06, 0.05, 0.04)), 0.9)
            if CREPA > 0.75:
                graffe = (np.abs(dl) < 0.007) & (np.abs(((zr - zz) / 0.022) % 1 - 0.5) < 0.12) & (zc < 1) & fuori
                c = mescola(c, graffe.astype(float), TIN["piombo"], 0.95)
        if SCHEGGIA and not pref and parte == "corpo":
            ch = (zz > zr - 0.008 * SCHEGGIA) & (np.abs(dang(th, d["a_sch"])) < 0.12 * SCHEGGIA)
            c = mescola(c, ch.astype(float), st["chiaro"] if mat != "maiolica" else st["impasto"], 0.85)
        if GRAFFI and not pref:
            g = (np.abs(((P[:, 0] * 0.7 + P[:, 1] * 0.7) / 0.011 + 3 * rumore(P, 6, 2, 7)) % 1 - 0.5) < 0.02) & (N[:, 2] > 0.5)
            c = mescola(c, g.astype(float), st["scuro"] if mat != "legno_tornito" else COL["vena"] * 0.6, 0.5 * GRAFFI)
        return c
    return ext

def incisioni(P, zz, th, rad, forma, info, d):
    zr = info["d"]["zrim"]
    if forma in VISTA_DENTRO:
        rr_ = rad / max(info["R"], 1e-6)
        return ((np.abs(rr_ - 0.85) < 0.012) | (np.abs(rr_ - 0.6) < 0.012) | (np.abs(rr_ - (0.72 + 0.05 * np.sin(d["n_motivo"] * th))) < 0.01)).astype(float)
    a, b = d["z_band"]; m = (a + b) / 2
    return ((np.abs(zz / zr - a) < 0.008) | (np.abs(zz / zr - b) < 0.008) | (np.abs(zz / zr - (m + (b - a) * 0.3 * np.sin(d["n_motivo"] * th))) < 0.007)).astype(float)

def stampi(P, zz, th, rad, forma, info, d):
    zr = info["d"]["zrim"]; a, b = d["z_band"]
    if forma in VISTA_DENTRO:
        rr_ = rad / max(info["R"], 1e-6); return ((rr_ > 0.8) & (rr_ < 0.88) & ((th * d["n_rot"] / (2 * math.pi)) % 1 < 0.5)).astype(float)
    rot = (zz / zr > a) & (zz / zr < a + 0.05) & ((th * d["n_rot"] / (2 * math.pi)) % 1 < 0.5)
    ros = np.zeros(len(P), bool)
    for k in range(d["n_motivo"]):
        ac = k * 2 * math.pi / d["n_motivo"]; ros |= np.hypot(dang(th, ac) * rad, zz - zr * b) < 0.007
    return (rot | ros).astype(float)

def maschera_stemma(P, zz, th, rad, forma, info):
    zr = info["d"]["zrim"]
    tesa = info["d"].get("tesa")
    if tesa and forma in VISTA_DENTRO:            # sulla tesa, davanti: il fondo resta per il cibo
        w = (tesa[1] - tesa[0]) * 0.42; return scudo(dang(th, DAVANTI) * rad, -(rad - (tesa[0] + tesa[1]) / 2), w, w * 1.2)
    if forma in VISTA_DENTRO: w = info["R"] * 0.25; return scudo(P[:, 0], -P[:, 1], w, w * 1.2)
    w = min(0.035, info["R"] * 0.32); zc = info["d"].get("pancia_z", zr * 0.45); zc = zc if zc > w * 1.3 else zr * 0.5
    return scudo(dang(th, DAVANTI) * rad, zz - zc, w, w * 1.2)

def sbalzo(P, zz, th, rad, forma, info, d):
    zr = info["d"]["zrim"]
    if forma in VISTA_DENTRO or forma == "ciotola":
        rb = info.get("Rb", info["R"] * 0.5); rr_ = rad / max(rb, 1e-6)
        return 0.004 * campana(rr_, 0.32) + 0.0018 * np.clip(np.cos(12 * th), 0, 1) * ((rr_ > 0.4) & (rr_ < 1.0))
    a, b = 0.12, d["z_band"][0]
    return 0.003 * np.clip(np.cos(d["n_motivo"] * 2 * th), 0, 1) ** 0.6 * smooth(zr * a, zr * (a + 0.08), zz) * smooth(zr * b, zr * (b - 0.08), zz)

def locale_corpo(pref, forma, mat, o, info, prof, zf):
    """Rilievi e cavi del corpo dopo l'ispessimento: incisioni, rotella, sbalzo, maschera barbuta, stemma, ammaccatura, scheggia."""
    dec = o["dec"]
    def loc(P, N):
        d = dati_decoro(pref, forma, info, R.caso("decoro:" + pref)); zr = info["d"]["zrim"]
        zz = P[:, 2] - zf; rad = np.hypot(P[:, 0], P[:, 1]) + 1e-9; th = np.arctan2(P[:, 1], P[:, 0]) % (2 * math.pi)
        N = N * verso(P, N, rad)
        fuori = ((N[:, 0] * P[:, 0] + N[:, 1] * P[:, 1]) / rad > -0.2).astype(float)
        vista = (1 - fuori) if forma in VISTA_DENTRO else fuori
        if forma in VISTA_DENTRO: vista = np.maximum(vista, (N[:, 2] > 0.6).astype(float))
        sp = np.zeros(len(P))
        if dec == "inciso_o_graffito": sp -= 0.0007 * incisioni(P, zz, th, rad, forma, info, d) * vista
        if dec == "stampato_o_a_rotella":
            sp -= 0.0008 * stampi(P, zz, th, rad, forma, info, d) * vista
            if mat == "gres" and forma in ("brocca", "bottiglia_o_fiasca"):      # maschera barbuta sul collo
                zc = info["d"]["spalla"] + (zr - info["d"]["spalla"]) * 0.2; dl = dang(th, DAVANTI)
                rn = max(info["d"].get("collo", 0.02), 0.012); u = dl * rn                    # coordinate sul collo, in metri
                volto = campana(u / 0.016, 1.0) * campana((zz - zc) / 0.014, 1.0)
                barba = campana(u / (0.02 + 0.3 * np.clip(zc - zz, 0, 0.05)), 1.0) * smooth(zc + 0.004, zc - 0.01, zz) * smooth(zc - 0.06, zc - 0.04, zz) * (0.75 + 0.25 * np.sin(u * 900))
                occhi = campana(np.hypot(np.abs(u) - 0.006, zz - zc - 0.004) / 0.0025, 1.0)
                sp += fuori * (0.0045 * volto + 0.004 * barba - 0.002 * occhi)
        if dec == "sbalzato": sp += sbalzo(P, zz, th, rad, forma, info, d) * vista * (1.0 if mat in METALLI else 0.5)
        if dec == "stemma": sp += 0.0007 * maschera_stemma(P, zz, th, rad, forma, info)[0] * vista
        if AMMACCA and not pref:
            dist = np.hypot(dang(th, d["a_amm"]) * rad, zz - d["z_amm"]); sp -= 0.005 * AMMACCA * campana(dist, 0.018) * fuori
        P = P + N * sp[:, None]
        if SCHEGGIA and not pref:
            ch = np.clip(1 - np.abs(dang(th, d["a_sch"])) / (0.12 * SCHEGGIA), 0, 1) * smooth(zr - 0.009 * SCHEGGIA, zr, zz)
            P[:, 2] -= 0.006 * SCHEGGIA * ch
        return P
    return loc

# ---------------------------------------------------------------- appoggi (posizione): tavolo, mensola, focolare, muro, terra, cesta
def legno_(nome, bm, asse, vox=0.004, smusso=0.003, spig=0.0015, posa=None):
    pezzo(nome, bm, vox, asse, smusso=smusso, spigoli=spig, posa=posa)

def tavola_assi(prefisso, x0, x1, y0, y1, z0, z1, n, asse=0):
    """Piano di n assi affiancate lungo X (asse 0) o lungo Y (asse 1), con fessure sottili."""
    nomi = []
    for k in range(n):
        if asse == 0: a, b = y0 + (y1 - y0) * k / n, y0 + (y1 - y0) * (k + 1) / n; bm = scatola(x0, x1, a + 0.0007, b - 0.0007, z0, z1)
        else: a, b = x0 + (x1 - x0) * k / n, x0 + (x1 - x0) * (k + 1) / n; bm = scatola(a + 0.0007, b - 0.0007, y0, y1, z0, z1)
        nome = f"{prefisso}_{k + 1}"; legno_(nome, bm, asse); nomi.append(nome)
    return nomi

def tavolo(larg, prof):
    h = R.misura("tavolo_alto"); sp = 0.034; g = 0.055; ri = 0.06
    nomi = tavola_assi("piano", -larg / 2, larg / 2, -prof / 2, prof / 2, h - sp, h, int(np.clip(round(prof / 0.2), 2, 4)))
    for k, (sx, sy) in enumerate([(-1, -1), (1, -1), (1, 1), (-1, 1)]):
        x, y = sx * (larg / 2 - ri), sy * (prof / 2 - ri)
        legno_(f"gamba_{k + 1}", scatola(x - g / 2, x + g / 2, y - g / 2, y + g / 2, 0.0, h - sp), 2)
    for k, (a, b, c_, d_) in enumerate([(-larg / 2 + ri, larg / 2 - ri, -prof / 2 + ri - 0.012, -prof / 2 + ri + 0.012), (-larg / 2 + ri, larg / 2 - ri, prof / 2 - ri - 0.012, prof / 2 - ri + 0.012)]):
        legno_(f"fascia_{k + 1}", scatola(a, b, c_, d_, h - sp - 0.09, h - sp), 0)
        unisci(f"fascia_{k + 1}", "gamba_*")
    for k, x in enumerate((-larg / 2 + ri + 0.06, larg / 2 - ri - 0.06)):     # traverse sotto il piano: tengono insieme le assi
        legno_(f"traversa_piano_{k + 1}", scatola(x - 0.025, x + 0.025, -prof / 2 + ri - 0.012, prof / 2 - ri + 0.012, h - sp - 0.03, h - sp + 0.003), 1)
        unisci(f"traversa_piano_{k + 1}", "fascia_*")
    for n_ in nomi: unisci(n_, "traversa_piano_*")
    return h, nomi

def parete_assi(larg, alta, y0, n=None):
    n = n or int(np.clip(round(larg / 0.2), 3, 6)); nomi = []
    for k in range(n):
        a, b = -larg / 2 + larg * k / n, -larg / 2 + larg * (k + 1) / n
        nome = f"parete_{k + 1}"; legno_(nome, scatola(a + 0.0004, b - 0.0004, y0, y0 + 0.024, 0.0, alta), 2, vox=0.005)
        if k: unisci(nome, f"parete_{k}")
        nomi.append(nome)
    for j, zt in enumerate((0.25, alta - 0.25)):
        legno_(f"traversa_{j + 1}", scatola(-larg / 2 + 0.03, larg / 2 - 0.03, y0 + 0.024, y0 + 0.046, zt - 0.05, zt + 0.05), 0, vox=0.005); unisci(f"traversa_{j + 1}", "parete_*")
    return nomi

def mensola(larg, prof, h, alta):
    y0 = prof / 2 + 0.002; parete_assi(larg, alta, y0 + 0.022)
    legno_("mensola", scatola(-larg / 2 + 0.02, larg / 2 - 0.02, -prof / 2, y0 + 0.022, h - 0.028, h), 0)
    for k, sx in enumerate((-1, 1)):
        x = sx * (larg / 2 - 0.09); prof_b = min(prof * 0.8, 0.25)
        bm = prisma([(y0 + 0.022, h - 0.028), (y0 + 0.022 - prof_b, h - 0.028), (y0 + 0.022, h - 0.028 - prof_b)], x - 0.012, x + 0.012)
        legno_(f"braccio_{k + 1}", bm, 1, posa=lambda P: np.c_[P[:, 2], P[:, 0], P[:, 1]])
        unisci(f"braccio_{k + 1}", "parete_*"); unisci("mensola", "braccio_*")
    return h

def sasso(nome, c, rs, h, seme):
    rr = R.caso("sasso:" + nome); bm = solido([(0, 0), (rs * 0.9, 0), (rs, h * 0.3), (rs * 0.8, h * 0.85), (rs * 0.3, h), (0, h)], 18)
    col = PIE_[int(rr.integers(0, len(PIE_)))] * 0.62 + lin((0.3, 0.3, 0.29)) * 0.38
    sq = rr.uniform(0.75, 1.25, 3)
    pezzo(nome, bm, 0.004, 2, smusso=0.0, spigoli=0.004, materia="oggetto", colore=col,
          locale=lambda P, N, s=seme: P * [sq[0], sq[1], 1] + N * (0.012 * np.round(rumore(P, 9, 2, s) * 3) / 3 + 0.003 * rumore(P, 40, 3, s + 1))[:, None],
          extra=lambda P, N, c: mescola(c, smooth(0.0, 0.08, h * 0.6 - P[:, 2]) * 0 + smooth(0.6, 1.0, rumore(P, 30, 3, seme)), lin((0.1, 0.09, 0.08)), 0.5),
          posa=lambda P, c=c, a=rr.uniform(0, 6.28): P @ rot_z(a).T + c)

def suolo(nome, Rs, quota=lambda X, Y: 0 * X, col=None):
    """Terra battuta: disco a griglia fitta (i pezzi posati toccano i suoi vertici)."""
    pr = curva([(0, 0), (Rs * 0.5, 0), (Rs, 0)], 0.004)
    bm = giro(pr, lati_per(Rs, 0.0045), dentro=False)
    pezzo(nome, bm, 0.004, 2, smusso=0.0, spigoli=0.0, materia="oggetto", foglio=0.006, colore=col if col is not None else TER_[0],
          locale=lambda P, N: P + np.c_[0 * P[:, 0], 0 * P[:, 0], quota(P[:, 0], P[:, 1]) * (P[:, 2] > -0.001)],
          extra=lambda P, N, c: mescola(mescola(c, smooth(0.3, 0.9, rumore(P, 8, 3, 3)), TER_[2], 0.5), smooth(Rs * 0.85, Rs, np.hypot(P[:, 0], P[:, 1])), TER_[1] * 0.8, 0.5))

def focolare(Rf, treppiede_alto=None):
    """Focolare a terra: suolo, cenere a cupola bassa, cerchio di pietre, tizzoni e legna; torna la quota della cenere."""
    Rh = Rf + 0.14; Rs = max(Rh + 0.22 + 2 * Rf, (treppiede_alto or 0) * 0.42 + 0.1)
    suolo("suolo", Rs)
    hc = 0.03; quota_c = lambda r: hc * np.clip(1 - (r / (Rh + 0.02)) ** 2, 0, 1)
    pr = curva([(0, hc), (Rh * 0.5, hc * 0.75), (Rh + 0.02, 0.0005)], 0.004)
    bm = giro(pr, lati_per(Rh, 0.0045), dentro=False)
    pezzo("cenere", bm, 0.004, 2, smusso=0.0, spigoli=0.0, materia="oggetto", foglio=0.004, colore=TIN["cenere"],
          locale=lambda P, N: P + np.c_[0 * P[:, 0], 0 * P[:, 0], 0.004 * rumore(P, 20, 3, 4)],
          extra=lambda P, N, c: mescola(mescola(c, smooth(0.55, 0.9, rumore(P, 18, 3, 9)) * (np.hypot(P[:, 0], P[:, 1]) < Rf * 0.9), TIN["brace"], 0.8),
                                        smooth(0.3, 0.8, rumore(P, 40, 3, 2)), lin((0.06, 0.05, 0.05)), 0.5))
    unisci("cenere", "suolo")
    n = int(np.clip(2 * math.pi * Rh / 0.13, 9, 18))
    for k in range(n):
        a = k * 2 * math.pi / n; rs = 0.065
        sasso(f"pietra_{k + 1}", np.array([(Rh + 0.03) * math.cos(a), (Rh + 0.03) * math.sin(a), -0.004]), rs, 0.07, 30 + k); unisci(f"pietra_{k + 1}", "suolo")
    rr = R.caso("legna")
    for k in range(3):
        a = k * 2 * math.pi / 3 + rr.uniform(-0.3, 0.3); L_ = Rh * 1.1; c0 = np.array([math.cos(a), math.sin(a), 0]) * (Rh * 0.55)
        p0 = c0 + np.array([math.cos(a), math.sin(a), 0]) * L_ * 0.5 + [0, 0, 0.03]; p1 = c0 - np.array([math.cos(a), math.sin(a), 0]) * L_ * 0.35 + [0, 0, quota_c(Rh * 0.2) + 0.01]
        pts = ricampiona([p0, p1], 0.004); rl = 0.024
        pezzo(f"legna_{k + 1}", nastro_tubo(pts, rl * 2, rl * 2, giri=10), 0.003, 0, smusso=0.0, spigoli=0.0, materia="oggetto", foglio=0.0003, colore=lin((0.18, 0.12, 0.08)),
              extra=lambda P, N, c, p1=p1: mescola(mescola(c, smooth(0.08, 0.0, np.linalg.norm(P - p1, axis=1)), lin((0.04, 0.035, 0.03)), 0.9),
                                                    smooth(0.03, 0.0, np.linalg.norm(P - p1, axis=1)) * smooth(0.5, 0.9, rumore(P, 60, 2, 3)), TIN["brace"], 0.9))
        unisci(f"legna_{k + 1}", "cenere", "pietra_*")
    return lambda r: quota_c(np.asarray(r))

def cesta(Rc, hc):
    pr = curva([(0, 0), (Rc * 0.8, 0), (Rc * 0.9, 0.012), (Rc, hc)], 0.004)
    bm = giro(pr, lati_per(Rc, 0.004))
    def trama(P, N, c):
        th = np.arctan2(P[:, 1], P[:, 0]); n = int(2 * math.pi * Rc / 0.018); q = (np.floor(th * n / (2 * math.pi)) + np.floor(P[:, 2] / 0.012)) % 2
        c = mescola(c, q, VER["scuro"], 0.45); return mescola(c, (np.abs((P[:, 2] / 0.012) % 1 - 0.5) > 0.42).astype(float), VER["scuro"] * 0.6, 0.6)
    pezzo("cesta", bm, 0.003, 2, smusso=0.0, spigoli=0.0, materia="oggetto", foglio=0.006, colore=VER["legatura"], extra=trama,
          locale=lambda P, N: P - N * 0.0012 * np.sin(np.arctan2(P[:, 1], P[:, 0]) * int(2 * math.pi * Rc / 0.018) + (np.floor(P[:, 2] / 0.012) % 2) * math.pi)[:, None])
    pezzo("cesta_orlo", chiusa(cerchio_sez(Rc + 0.002, hc, 0.009, 8), lati_per(Rc)), 0.002, 0, smusso=0.0, spigoli=0.0, materia="oggetto", foglio=0.0003,
          colore=VER["corteccia"], extra=lambda P, N, c: mescola(c, (np.sin(np.arctan2(P[:, 1], P[:, 0]) * 90 + P[:, 2] * 400) > 0.3).astype(float), VER["scuro"], 0.4))
    unisci("cesta_orlo", "cesta")
    ff = np.linspace(0.0, math.pi, 60); hm = max(0.18, Rc * 1.1)
    pts = np.c_[(Rc - 0.004) * np.cos(ff), np.zeros_like(ff), hc - 0.012 + hm * np.sin(ff)]
    pezzo("cesta_manico", nastro_tubo(ricampiona(pts, 0.004), 0.022, 0.014, giri=10, lato=(0, 1, 0)), 0.002, 0, smusso=0.0, spigoli=0.0, materia="oggetto", foglio=0.0003,
          colore=VER["corteccia"], extra=lambda P, N, c: mescola(c, (np.sin(np.arctan2(P[:, 2] - hc, P[:, 0]) * 70) > 0.2).astype(float), VER["scuro"], 0.4))
    unisci("cesta_manico", "cesta", "cesta_orlo")
    return 0.006

# ---------------------------------------------------------------- appesi al muro: perno, chiodo, corda
def perno(nome, p, lungo, r=0.011, ferro=False):
    """Piolo che esce dal muro (verso -Y) con la punta in p; leggermente in su."""
    a = np.array([0.0, 1.0, -0.18]); a /= np.linalg.norm(a); pts = ricampiona([p, p + a * lungo], 0.003)
    w = np.linspace(r * 2 * 0.85, r * 2, len(pts))
    if ferro: pezzo(nome, nastro_tubo(pts, w, w, giri=8), 0.0015, 1, smusso=0.0, spigoli=0.0, materia="oggetto", foglio=0.0003, colore=FER["base"],
                    extra=lambda P, N, c: mescola(c, smooth(0.4, 0.9, rumore(P, 50, 3, 1)), FER["ruggine"], 0.5))
    else: pezzo(nome, nastro_tubo(pts, w, w, giri=12), 0.002, 1, smusso=0.0, spigoli=0.0, foglio=0.0003)
    unisci(nome, "parete_*")

def appendi(info, forma, pivot_loc, peg_xy_z, wall_y, nome_perno, pref=""):
    """Rotazione e traslazione che fanno pendere la stoviglia dal punto pivot_loc (coordinate sue) sotto il piolo."""
    com = np.array([0.0, 0.0, info["zf"] + info["d"]["H"] * 0.42])
    v = com - pivot_loc; v[1] = 0.0                       # gira attorno a Y (il pezzo resta parallelo al muro)
    a = math.atan2(v[0], -v[2]); M = rot_y(a)
    T = np.asarray(peg_xy_z, float) - M @ pivot_loc
    return M, T

def corda(nome, pts, r=0.0035, unito=()):
    pezzo(nome, nastro_tubo(ricampiona(pts, 0.003), r * 2, r * 2, giri=8), 0.0015, 2, smusso=0.0, spigoli=0.0, materia="oggetto", foglio=0.0003, colore=TIN["corda"],
          extra=lambda P, N, c: mescola(c, (np.sin((P[:, 0] + P[:, 1] + P[:, 2]) * 900) > 0.3).astype(float), TIN["corda"] * 0.6, 0.5))
    if unito: unisci(nome, *unito)

# ---------------------------------------------------------------- servizio: il pezzo compagno
COMPAGNO = {"brocca": "bicchiere_o_coppa", "bottiglia_o_fiasca": "bicchiere_o_coppa", "boccale_con_coperchio": "bicchiere_o_coppa",
            "bicchiere_o_coppa": "brocca", "ciotola": "piatto_o_tagliere", "scodella_con_tesa": "piatto_o_tagliere", "piatto_o_tagliere": "ciotola",
            "pentola_tripode": "ciotola", "paiolo_appeso": "ciotola", "padella_con_manico": "piatto_o_tagliere", "catino_o_bacile": "brocca",
            "orcio_da_dispensa": "brocca"}
ESC = (R.dati.get("variabili") or {}).get("esclude_con", {})
def ammesso(mat, forma): return f"forma={forma}" not in ESC.get(f"materiale_principale.{mat}", [])
def opz_base(forma, mat, sc):
    man = "uno" if forma in ("brocca", "boccale_con_coperchio", "padella_con_manico") else ("manico_ad_arco" if forma == "paiolo_appeso" else "nessuno")
    pie = "tre_piedi" if forma == "pentola_tripode" else "fondo_piatto"
    return {"man": man, "boc": "tonda", "pie": pie, "cop": "nessuno" if forma != "boccale_con_coperchio" else "appoggiato", "cont": "vuoto",
            "dec": "nessuno", "vet": "verde", "sc": sc}

# ---------------------------------------------------------------- montaggio della scena
d0 = profilo(FORMA, MATP, 1.0, R.caso("stoviglia:"), PIE)
ingombro = d0["R"] + (d0.get("manico", 0.0) if FORMA == "padella_con_manico" else (0.06 if MAN in ("uno", "due_anse") else 0.0))
o_main = {"man": MAN, "boc": BOC, "pie": PIE, "cop": COPE, "cont": CONT, "dec": DEC, "vet": VET, "sc": 1.0, "arco_su": POS in ("appeso_al_muro", "sul_fuoco_o_focolare")}
# compagno
cf = COMPAGNO[FORMA]; rc_ = R.caso("servizio")
if SERV == "servizio_coordinato": mc = MATP
else:
    cand = [m for m in ("legno_tornito", "terracotta_grezza", "ceramica_invetriata", "peltro", "gres", "maiolica") if m != MATP and ammesso(m, cf)]
    mc = cand[int(rc_.integers(0, len(cand)))] if cand else "terracotta_grezza"
# misura del compagno rispetto al principale: un bicchiere è più basso della brocca, una brocca accanto al catino più alta del catino
QUOTA_C = {"bicchiere_o_coppa": (0.4, 0.6), "brocca": (0.8, 1.3), "ciotola": (0.6, 0.9), "piatto_o_tagliere": (1.0, 1.0)}
dc1 = profilo(cf, mc, 1.0, R.caso("stoviglia:c_"), "fondo_piatto")
if cf == "piatto_o_tagliere": scc = float(np.clip(d0["R"] * u_(rc_, 1.25, 1.5) / dc1["R"], 0.5, 1.3)) if FORMA in ("ciotola", "scodella_con_tesa") else u_(rc_, 0.85, 1.0)
elif cf == "brocca" and FORMA == "bicchiere_o_coppa": scc = float(np.clip(d0["H"] * u_(rc_, 1.6, 2.2) / dc1["H"], 0.6, 1.2))
elif cf == "brocca" and FORMA in ("catino_o_bacile", "orcio_da_dispensa"): scc = u_(rc_, 0.8, 1.0)
else: a_, b_ = QUOTA_C.get(cf, (0.7, 0.9)); scc = float(np.clip(d0["H"] * u_(rc_, a_, b_) / dc1["H"], 0.5, 1.1)) if cf == "bicchiere_o_coppa" else u_(rc_, 0.75, 0.95)
o_comp = opz_base(cf, mc, scc)
if SERV == "servizio_coordinato": o_comp.update(dec=DEC, vet=VET)
else: o_comp.update(vet=["verde", "giallo_bruno", "bianco_smaltato"][int(rc_.integers(0, 3))])
if cf == "bicchiere_o_coppa" and CONT == "vino_o_birra": o_comp["cont"] = "vino_o_birra"
if cf == "ciotola" and CONT == "zuppa_o_porridge": o_comp["cont"] = "zuppa_o_porridge"
if cf == "piatto_o_tagliere" and FORMA == "padella_con_manico": o_comp["cont"] = "pane_frutta"
dc = profilo(cf, mc, scc, R.caso("stoviglia:c_"), o_comp["pie"]); ing_c = dc["R"] + (0.05 if o_comp["man"] == "uno" else 0.0)
impila = FORMA in ("ciotola", "scodella_con_tesa") and cf == "piatto_o_tagliere" and POS in ("sul_tavolo", "sulla_mensola_o_credenza", "a_terra", "in_cesta")
mostra = CONT != "vuoto" and COPE == "appoggiato" and FORMA != "bottiglia_o_fiasca" and POS in ("sul_tavolo", "sulla_mensola_o_credenza", "a_terra", "sul_fuoco_o_focolare")
o_main["apri"] = (CONT != "vuoto" and COPE == "a_cerniera") or mostra
largo = (2 * ingombro + (0 if impila else 2 * ing_c + 0.06) + (2 * d0["R"] + 0.04 if mostra else 0.0))
x_main = -largo / 2 + ingombro + (2 * d0["R"] + 0.04 if mostra else 0.0); x_comp = x_main + ingombro + ing_c + 0.03
x_lid = x_main - ingombro - d0["R"] - 0.01
ID = np.eye(3)
def posa_compagno_e_principale(z_piano, nome_piano, y=0.0, quota=None):
    """Posa compagno e principale su un piano a quota z_piano (o quota(x, y) per la cenere)."""
    q = (lambda x: z_piano) if quota is None else quota
    if impila:
        ic = stoviglia("c_", cf, mc, o_comp, T=(x_main, y, q(x_main) - 0.0006)); unisci(ic["appoggio"], nome_piano)
        zt = q(x_main) - 0.0006 + ic["zf"] + z_fondo(ic["prof"], 0.0) + ic["t"] * 1.05 if "prof" in ic else q(x_main) + ic["zrim"]
        o_main["coperchio_a"] = (x_lid, y, q(x_lid) + 0.0062); o_main["posa_supporto"] = sposta((0, 0, 0))
        im = stoviglia("", FORMA, MATP, o_main, T=(x_main, y, zt - 0.0006)); unisci(im["appoggio"], "c_corpo")
        if im.get("coperchio_accanto"): unisci(im["coperchio_accanto"], nome_piano)
        return im, ic
    o_main["coperchio_a"] = (x_lid, y, q(x_lid) + 0.0062); o_main["posa_supporto"] = sposta((0, 0, 0))
    im = stoviglia("", FORMA, MATP, o_main, T=(x_main, y, q(x_main) - 0.0006)); unisci(im["appoggio"], nome_piano)
    if im.get("coperchio_accanto"): unisci(im["coperchio_accanto"], nome_piano)
    ic = stoviglia("c_", cf, mc, o_comp, T=(x_comp, y, q(x_comp) - 0.0006)); unisci(ic["appoggio"], nome_piano)
    return im, ic

if POS == "sul_tavolo":
    h, _ = tavolo(float(np.clip(largo + 0.2, 0.55, 1.2)), float(np.clip(2 * max(ingombro, ing_c) + 0.16, 0.45, 0.8)))
    IM, IC = posa_compagno_e_principale(h, "piano_*")
    difetto("posizione", f"sul tavolo alto {h:.2f} m", "posizione della scheda delle variabili")
elif POS == "sulla_mensola_o_credenza":
    hm = R.misura("mensola_alta"); pr_ = float(np.clip(2 * max(ingombro, ing_c) + 0.05, 0.2, 0.55)); lg = float(np.clip(largo + 0.25, 0.6, 1.3))
    mensola(lg, pr_, hm, hm + max(0.4, d0["H"] + 0.25))
    IM, IC = posa_compagno_e_principale(hm, "mensola")
    difetto("posizione", f"su una mensola a {hm:.2f} m, con le sue staffe e la parete di assi", "posizione della scheda delle variabili")
elif POS == "a_terra":
    suolo("suolo", float(max(0.35, largo / 2 + 0.2)))
    IM, IC = posa_compagno_e_principale(0.0, "suolo")
elif POS == "in_cesta":
    Rc = float(np.clip(largo / 2 + 0.04, 0.12, 0.4)); hcs = float(np.clip(0.55 * d0["H"], 0.1, 0.28)); zc0 = cesta(Rc, hcs)
    IM, IC = posa_compagno_e_principale(zc0, "cesta")
    difetto("posizione", f"in una cesta di vimini larga {2 * Rc:.2f} m", "posizione della scheda delle variabili")
elif POS == "sul_fuoco_o_focolare":
    if FORMA == "paiolo_appeso":
        Hp = d0["H"]; zap = 1.25 + Hp * 0.5; Rt = 0.55
        quota = focolare(d0["R"], treppiede_alto=zap)
        apex = np.array([0.0, 0.0, zap])
        for k in range(3):
            a = DAVANTI + k * 2 * math.pi / 3; foot = np.array([Rt * math.cos(a), Rt * math.sin(a), -0.004])
            top = apex + np.array([math.cos(a), math.sin(a), 0]) * 0.03 + [0, 0, 0.08]
            pts = ricampiona([foot, top], 0.006); w = np.linspace(0.045, 0.034, len(pts))
            pezzo(f"palo_{k + 1}", nastro_tubo(pts, w, w, giri=12), 0.004, 2, smusso=0.0, spigoli=0.0015, foglio=0.0003)
            unisci(f"palo_{k + 1}", "suolo")
        corda("legatura", [apex + [0.035 * math.cos(a), 0.035 * math.sin(a), 0.02] for a in np.linspace(0, 4 * math.pi, 40)], r=0.006, unito=("palo_*",))
        # catena: anelli alternati dalla legatura in giù, poi il gancio
        XC = 0.035; zc = apex[2] + 0.02 + 0.006 + 0.0025; n_l = 14; Lk = 0.026
        for k in range(n_l):
            zk = zc - 0.004 - k * (Lk - 0.008); rot = (k % 2) * math.pi / 2
            bm = chiusa(cerchio_sez(0.009, 0.0, 0.0025, 8), 16)
            pezzo(f"maglia_{k + 1}", bm, 0.0015, 2, smusso=0.0, spigoli=0.0, materia="oggetto", foglio=0.0003, colore=FER["base"],
                  posa=lambda P, zk=zk, rot=rot: (P @ np.array([[1, 0, 0], [0, 0, 1], [0, 1, 0]]).T * [1, 1, Lk / 0.018]) @ rot_z(rot).T + [XC, 0, zk - Lk / 2 + 0.004])
            unisci(f"maglia_{k + 1}", "legatura" if k == 0 else f"maglia_{k}")
        z_g = zc - 0.004 - (n_l - 1) * (Lk - 0.008) - Lk
        g = bezier((0, 0, z_g + 0.014), (0.03, 0, z_g - 0.01), (0.03, 0, z_g - 0.05), (0, 0, z_g - 0.055), 30)
        g = np.r_[g, bezier((0, 0, z_g - 0.055), (-0.02, 0, z_g - 0.06), (-0.025, 0, z_g - 0.03), (-0.012, 0, z_g - 0.02), 20)[1:]] + [XC, 0, 0]
        pezzo("gancio", nastro_tubo(ricampiona(g, 0.003), 0.007, 0.007, giri=8), 0.0015, 2, smusso=0.0, spigoli=0.0, materia="oggetto", foglio=0.0003, colore=FER["base"])
        unisci("gancio", f"maglia_{n_l}")
        # posizione: la cima dell'arco tocca il fondo del gancio
        tmp = profilo(FORMA, MATP, 1.0, R.caso("stoviglia:"), PIE); top_arco = tmp["zrim"] + 0.012 + (tmp["rim"] + 0.004) * 0.95 + (0.0 if PIE != "tre_piedi" else max(0.025, tmp["H"] * 0.45) * 0.35)
        zp = z_g - 0.055 - 0.0035 + 0.0045 - top_arco
        IM = stoviglia("", FORMA, MATP, o_main, T=(XC, 0.0, zp)); unisci("arco", "gancio")
        o_comp["coperchio_a"] = None; IC = stoviglia("c_", cf, mc, o_comp, T=(d0["R"] + 0.3, 0.0, -0.0006)); unisci(IC["appoggio"], "suolo")
        difetto("posizione", f"appeso alla catena di un treppiede di pali alto {zap:.2f} m, sopra il fuoco", "posizione della scheda delle variabili")
    else:
        quota = focolare(ingombro if FORMA != "padella_con_manico" else d0["R"])
        if FORMA == "padella_con_manico" and PIE != "tre_piedi":            # treppiede di ferro nella brace
            rt = d0["R"] * 0.72; zt_ = 0.09
            pezzo("treppiede_anello", chiusa(cerchio_sez(rt, zt_, 0.005, 8), lati_per(rt)), 0.0015, 2, smusso=0.0, spigoli=0.0, materia="oggetto", foglio=0.0003, colore=FER["base"],
                  extra=lambda P, N, c: mescola(c, smooth(0.4, 0.9, rumore(P, 50, 3, 1)), FER["ruggine"], 0.5))
            for k in range(3):
                a = DAVANTI + k * 2 * math.pi / 3; ca, sa = math.cos(a), math.sin(a)
                pts = ricampiona([(rt * ca, rt * sa, zt_), (rt * 1.15 * ca, rt * 1.15 * sa, float(quota(rt * 1.15)) - 0.004)], 0.003)
                pezzo(f"treppiede_piede_{k + 1}", nastro_tubo(pts, 0.009, 0.009, giri=8), 0.0015, 2, smusso=0.0, spigoli=0.0, materia="oggetto", foglio=0.0003, colore=FER["base"])
                unisci(f"treppiede_piede_{k + 1}", "treppiede_anello", "cenere")
            IM = stoviglia("", FORMA, MATP, o_main, T=(0.0, 0.0, zt_ + 0.005 - 0.0008)); unisci(IM["appoggio"], "treppiede_anello")
        else:
            if PIE == "tre_piedi":
                tmp = profilo(FORMA, MATP, 1.0, R.caso("stoviglia:"), PIE); ra = d0["R"] * 0.6
                zq = float(quota(ra)) - 0.004
            else: zq = float(quota(0.0)) - 0.004
            Rh = ingombro + 0.14; o_main["coperchio_a"] = (0.0, -(Rh + 0.16 + d0["R"]), 0.0062); o_main["posa_supporto"] = sposta((0, 0, 0))
            IM = stoviglia("", FORMA, MATP, o_main, T=(0.0, 0.0, zq)); unisci(IM["appoggio"], "cenere")
            if IM.get("coperchio_accanto"): unisci(IM["coperchio_accanto"], "suolo")
        Rh = ingombro + 0.14
        IC = stoviglia("c_", cf, mc, o_comp, T=(Rh + 0.12 + ing_c, 0.0, -0.0006)); unisci(IC["appoggio"], "suolo")
        difetto("posizione", "sul focolare a terra, nella brace, dentro il cerchio di pietre", "posizione della scheda delle variabili")
else:  # appeso_al_muro
    hp = R.misura("piolo_alto"); wall_y = 0.0
    parete_assi(float(np.clip(largo + 0.4, 0.7, 1.4)), hp + 0.45, wall_y)
    def appendi_pezzo(pref, forma, mat, o, x, dd):
        """Appende un pezzo al muro: dal manico, dall'occhiello della padella, dall'arco, il piatto su due chiodi, altrimenti con una corda al collo.
        Il pezzo si costruisce prima, con una posa che si fissa dopo (si applica al montaggio): così il punto di sospensione è quello vero."""
        tipo = tipo_appeso(forma, o["man"], mat)
        if tipo in ("ansa", "padella", "piatto") or o["cont"] in ("pane_frutta", "zuppa_o_porridge"): o["cont"] = "vuoto"
        nome_p = f"{pref}perno"; rp = 0.006 if tipo in ("arco", "padella") else 0.011
        if tipo == "piatto":
            M = rot_x(math.pi / 2); zc = hp - 0.05
            inf = stoviglia(pref, forma, mat, o, T=np.array([x, wall_y - 0.0012, zc]), Rm=M)
            for k, a in enumerate((-0.7, 0.7)):         # due chiodi sotto il bordo del piatto, che sporgono oltre la tesa
                rk = inf["R"] + 0.0024; p = np.array([x + math.sin(a) * rk, wall_y - (inf["H"] + 0.012), zc - math.cos(a) * rk])
                perno(f"{pref}chiodo_{k + 1}", p, (wall_y - p[1]) + 0.02, r=0.0016, ferro=True)
            unisci(inf["appoggio"], f"{pref}chiodo_*"); return inf
        H_ = {"M": np.eye(3), "T": np.zeros(3)}
        inf = stoviglia(pref, forma, mat, o, posa_fn=lambda P, H_=H_: P @ H_["M"].T + H_["T"])
        com = np.array([0.0, 0.0, inf["zf"] + inf["d"]["H"] * 0.42])
        if tipo == "padella":
            M = rot_x(math.pi / 2); piv = np.asarray(inf["anse"][0]["fine"], float); Ty = wall_y - 0.002
            Tz = hp - (M @ piv)[2]; T = np.array([x, Ty, Tz]); A = M @ piv + T - [0, 0, rp - 0.0006]
            unisci(f"{pref}anello", nome_p)
        elif tipo == "arco":
            M = np.eye(3); piv = np.asarray(inf["anse"][0]["fine"], float) - [0, 0, 0.0035]
            T = np.array([x, wall_y - (inf["R"] + 0.03), hp]) - piv; A = piv + T - [0, 0, rp - 0.0006]
            unisci(f"{pref}arco", nome_p)
        elif tipo == "ansa":
            pts = np.asarray(inf["anse"][0]["punti"]); top = pts[np.argmax(pts[:, 2])]; piv = top - [0, 0, 0.004]
            Rz = rot_z(-math.pi / 2); pv = Rz @ piv; v = Rz @ com - pv; a = math.atan2(v[0], -v[2]); M = rot_y(a) @ Rz
            T = np.array([x, wall_y - (inf["R"] + 0.03), hp]) - M @ piv; A = M @ piv + T - [0, 0, rp - 0.0008]
            unisci(f"{pref}ansa_1", nome_p)
        else:                                            # corda legata al collo
            zt_ = inf["zf"] + inf["d"]["spalla"] + (inf["d"]["zrim"] - inf["d"]["spalla"]) * 0.3; rn_ = parete(inf, zt_, 0.0)
            M = np.eye(3); Lc = 0.12; T = np.array([x, wall_y - (inf["R"] + 0.03), hp - rp - Lc - zt_]); A = np.array([x, T[1], hp])
            nl = f"{pref}legaccio"; pezzo(nl, chiusa(cerchio_sez(rn_ + 0.0032, zt_, 0.004, 8), lati_per(rn_)), 0.0015, 0, smusso=0.0, spigoli=0.0, materia="oggetto",
                                           foglio=0.0003, colore=TIN["corda"], posa=sposta(T))
            unisci(nl, f"{pref}corpo")
            for k, sg in enumerate((1, -1)):
                corda(f"{pref}corda_{k + 1}", [T + [sg * (rn_ + 0.004), 0, zt_], A + [0, 0, rp - 0.001]], r=0.003, unito=(nl, nome_p))
        H_["M"] = M; H_["T"] = T
        perno(nome_p, A + [0, -0.035, 0.035 * 0.18], (wall_y - A[1]) + 0.055, r=rp, ferro=tipo in ("arco", "padella"))
        return inf
    IM = appendi_pezzo("", FORMA, MATP, o_main, x_main, d0)
    IC = appendi_pezzo("c_", cf, mc, o_comp, x_comp + 0.05, dc)
    difetto("posizione", f"appeso al muro a {hp:.2f} m", "posizione della scheda delle variabili")

# ---------------------------------------------------------------- registro: difetti spiegati
if SERV == "servizio_coordinato": difetto("servizio", f"accanto un {cf.replace('_', ' ')} dello stesso {MATP.replace('_', ' ')} e dello stesso decoro", "coerenza «servizio» della scheda")
else: difetto("servizio", f"accanto un {cf.replace('_', ' ')} di {mc.replace('_', ' ')}, spaiato", "servizio della scheda delle variabili")
if FUL == "fuliggine_sul_fondo": difetto("residui", "fuliggine sul fondo e sulla pancia, più forte in basso", "residui della scheda")
if AMMACCA: difetto("ammaccatura", "un'ammaccatura sulla pancia", R.dati["segni"]["ammaccatura"]["motivo"])
if SCHEGGIA: difetto("scheggiatura", "una scheggia sul bordo che lascia vedere l'impasto", R.dati["segni"]["scheggiatura"]["motivo"])
if CREPA: difetto("crepa", "una crepa dal bordo" + (" ricucita con graffe di piombo" if CREPA > 0.75 else ""), R.dati["segni"]["crepa"]["motivo"])
