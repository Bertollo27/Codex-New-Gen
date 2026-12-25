# Forma delle INSEGNE DI STOFFA E ADDOBBI DELLA FESTA: un sostegno (asta infissa a terra e rincalzata con le pietre,
# asta inclinata infilata negli anelli murati, asta su piede a croce di travi, due pali con un filo teso) e la stoffa
# che ci pende con la fisica della stoffa comune: bandiera legata all'asta, gonfalone appeso alla traversa con le nappe,
# fiamma a coda di rondine, drappo steso dal davanzale di una finestra, bandierine a triangolo sul filo, festone di
# fronde e fiori. Disegno araldico (metallo accanto a smalto: oro o argento con rosso, azzurro, verde, nero, porpora)
# nelle coordinate della stoffa, così segue le pieghe; orlo dritto, a code, a punte o frangiato; stoffa nuova, sbiadita
# dal sole o lacera (caso reale: bandiere conservate, il lato libero si sfilaccia in fili lunghi e si strappa per primo).
# Il vento entra nella caduta come gravità di lato, poi un'onda che cresce verso il lato libero.
# Coordinate: Z in alto, il davanti verso −Y; il muro (se c'è) a y = YW, dietro.
import bpy, bmesh, math, json, os
import numpy as np
from legno import *
import legno
import stoffa
from regole import CARTELLA_REGOLE
exec(open(os.path.join(os.path.dirname(__file__), "attrezzi_geo.py"), encoding="utf-8").read())

def mescola(c, mask, col, forza=1.0):
    """Come legno.mescola, ma il colore può essere uno solo (3,) o uno per punto (n, 3)."""
    m = np.broadcast_to(np.clip(np.asarray(mask, float), 0, 1) * forza, (len(c),))[:, None]; col = np.asarray(col, float)
    return c * (1 - m) + (col[None, :] if col.ndim == 1 else col) * m
def _matd(nome): return json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", nome + ".json"), encoding="utf-8"))
def _mat(nome): return {k: lin(v) for k, v in _matd(nome)["colori"].items()}
TIN = _mat("tinte-contenuti_e_segni"); FER = _mat("metallo-ferro_battuto")
TER_B = [lin(t) for t in _matd("terra-battuta-bruna")["tinte"]]; PIE = [lin(t) for t in _matd("pietra-calcare-chiaro")["tinte"]]

TIPO = R.scheda("tipo") or "bandiera_su_asta"; SOST = R.scheda("sostegno") or "asta_infissa_a_terra"; ORLO = R.scheda("orlo") or "dritto"
PUNT = R.scheda("puntale") or "punta_di_lancia"; DIS = R.scheda("disegno") or "croce"; STATO = R.scheda("stato") or "sbiadito"
VENTO = R.scheda("vento") or "brezza"; STOFFA = R.scheda("stoffa") or "lana"
LUS = R.lusso if R.lusso is not None else 0.35
_var = R.registro.get("variabili", {})
def non_si_applica(g, perche):
    if g in _var: _var[g]["stato"] = f"non si applica: {perche}"
def nota_var(g, testo):
    if g in _var: _var[g]["nota"] = testo
RR = R.caso("stendardo"); rg = np.random.default_rng(int(RR.integers(1, 10 ** 9)))
SBIAD = R.segno("sbiadito") or 0.0; SPORCO = R.segno("sporco") or 0.0
if STATO == "sbiadito": SBIAD = max(SBIAD, 0.45)
if STATO == "lacero": SBIAD = max(SBIAD, 0.6); SPORCO = max(SPORCO, 0.4)
if STATO == "nuovo": SBIAD = min(SBIAD, 0.08); SPORCO = min(SPORCO, 0.1)

# ---------------------------------------------------------------- coerenze (la scelta del master può averle scavalcate)
ASTA = TIPO in ("bandiera_su_asta", "gonfalone", "fiamma_a_coda_di_rondine")
if TIPO == "drappo_alla_finestra" and SOST != "asta_al_muro":
    non_si_applica("sostegno", "il drappo sta sul davanzale della finestra, cioè al muro"); SOST = "asta_al_muro"
if TIPO in ("bandierine_a_filo", "festone_di_fronde") and SOST != "pali_e_filo":
    non_si_applica("sostegno", "bandierine e festoni stanno su un filo teso fra due pali"); SOST = "pali_e_filo"
if ASTA and SOST == "pali_e_filo":
    non_si_applica("sostegno", "bandiera, gonfalone e fiamma stanno su un'asta"); SOST = "asta_infissa_a_terra"
if not ASTA: non_si_applica("puntale", "il puntale sta solo in cima a un'asta")
if TIPO == "festone_di_fronde":
    non_si_applica("disegno", "il festone è di fronde e fiori, non ha un disegno"); non_si_applica("orlo", "il festone non ha orlo di stoffa")
    non_si_applica("stoffa", "il festone non è di stoffa")
if TIPO == "bandierine_a_filo" and ORLO in ("a_code", "frangiato"): non_si_applica("orlo", "le bandierine sono triangoli o a punte"); ORLO = "a_punte"
if TIPO == "fiamma_a_coda_di_rondine" and ORLO != "dritto": nota_var("orlo", "la fiamma ha già la coda di rondine in punta")
MURO = SOST == "asta_al_muro"
YW = 0.0 if MURO else 2.0
MAT_S = {"lana": "lana_fine", "lino_dipinto": "lino", "seta": "seta"}.get(STOFFA, "lana_fine")
VF = {"calma": 0.0, "brezza": 1.0, "vento_forte": 2.0}[VENTO]
VDIR = np.array([1.0, -0.25, 0.0]); VDIR /= np.linalg.norm(VDIR)              # il vento viene da sinistra e un po' da dietro

# ---------------------------------------------------------------- strumenti comuni
def scuro(c, k=0.8): return np.asarray(c) * k
def rot(asse, a):
    c, s = math.cos(a), math.sin(a)
    if asse == "x": return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
    if asse == "y": return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
def mixv(c, m, col, f=1.0):
    m = np.clip(np.asarray(m, float), 0, 1)[:, None] * f; return c * (1 - m) + np.asarray(col) * m
def fitto(pts, passo=0.003):
    pts = np.asarray(pts, float); Ls = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    s = np.linspace(0, Ls[-1], max(2, int(Ls[-1] / passo) + 1)); return np.c_[[np.interp(s, Ls, pts[:, i]) for i in range(3)]].T
def tubo(pts, r, giri=10, chiudi=True, anello=False, torsione=0.0, fase=0.0):
    """Tubo lungo una linea; torsione = giri di torsione dall'inizio alla fine (verga quadra ritorta con giri=4)."""
    pts = np.asarray(pts, float); bm = bmesh.new(); tg = np.gradient(pts, axis=0)
    if anello: tg = np.roll(pts, -1, 0) - np.roll(pts, 1, 0)
    tg /= np.linalg.norm(tg, axis=1)[:, None] + 1e-12
    rr = np.broadcast_to(np.asarray(r, float), (len(pts),)); an = []; a_prec = None
    for k, (p, t, r_) in enumerate(zip(pts, tg, rr)):
        if a_prec is None:
            a = np.cross(t, [0, 0, 1.0] if abs(t[2]) < 0.9 else [1.0, 0, 0])
        else: a = a_prec - np.dot(a_prec, t) * t                     # trasporto parallelo: niente avvitamenti non voluti
        a /= np.linalg.norm(a); b = np.cross(t, a); a_prec = a
        f0 = fase + 2 * math.pi * torsione * k / max(1, len(pts) - 1)
        an.append([bm.verts.new(tuple(p + r_ * (math.cos(f + f0) * a + math.sin(f + f0) * b))) for f in np.linspace(0, 2 * math.pi, giri, endpoint=False)])
    n = len(an) if anello else len(an) - 1
    for i in range(n):
        i2 = (i + 1) % len(an)
        for j in range(giri): bm.faces.new((an[i][j], an[i][(j + 1) % giri], an[i2][(j + 1) % giri], an[i2][j]))
    if chiudi and not anello: bm.faces.new(an[0][::-1]); bm.faces.new(an[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm
def scatola(x0, x1, y0, y1, z0, z1): return prisma([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1)
def unisci_bm(lista):
    out = bmesh.new()
    for b in lista:
        me = bpy.data.meshes.new("_t"); b.to_mesh(me); b.free(); out.from_mesh(me); bpy.data.meshes.remove(me)
    return out
def trasforma(bm, M, t):
    for v in bm.verts: v.co = tuple(M @ np.array(v.co[:]) + t)
    bm.normal_update(); return bm
def copia_bm(bm):
    me = bpy.data.meshes.new("_c"); bm.to_mesh(me); b2 = bmesh.new(); b2.from_mesh(me); bpy.data.meshes.remove(me); return b2
def verts_bm(bm): return np.array([v.co[:] for v in bm.verts])
def lungo_x(bm):
    """Tornio fatto attorno a z, girato lungo x (z → x)."""
    return trasforma(bm, np.array([[0, 0, 1.0], [0, 1, 0], [-1, 0, 0]]), np.zeros(3))
def ribattino(p, n, r=0.0035, h=0.0018):
    b = tornio([(0.0, r), (h * 0.5, r * 0.85), (h * 0.9, r * 0.4), (h, 0.0)], lati=12)
    n = np.asarray(n, float) / np.linalg.norm(n); z = np.array([0.0, 0, 1]); v = np.cross(z, n); c = float(np.dot(z, n))
    if np.linalg.norm(v) < 1e-9: M = np.eye(3) if c > 0 else rot("x", math.pi)
    else:
        K_ = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); M = np.eye(3) + K_ + K_ @ K_ / (1 + c)
    return trasforma(b, M, np.asarray(p, float) - n * 0.0004)

# ---------------------------------------------------------------- contorni a distanza con segno (positivo dentro)
def smax(a, b, k):
    h = np.clip(0.5 + 0.5 * (a - b) / k, 0, 1); return a * h + b * (1 - h) + k * h * (1 - h)
def sd_cerchio(X, Y, cx, cy, r): return r - np.hypot(X - cx, Y - cy)
def sd_ellisse(X, Y, cx, cy, a, b, k=0.0):
    """Ellisse (k > 0: a uovo, più larga verso +x)."""
    bb = b * (1 + k * np.clip((X - cx) / a, -1, 1)); q = np.hypot((X - cx) / a, (Y - cy) / bb); return (1 - q) * np.minimum(a, bb)
def sd_poligono(poly):
    poly = np.asarray(poly, float)
    def f(X, Y):
        sh = np.shape(X); P = np.c_[np.ravel(X), np.ravel(Y)]; d = np.full(len(P), np.inf); den = np.zeros(len(P), bool)
        for a, b in zip(poly, np.roll(poly, -1, 0)):
            ab = b - a; t = np.clip(((P - a) @ ab) / (ab @ ab + 1e-15), 0, 1); q = a + t[:, None] * ab
            d = np.minimum(d, np.hypot(P[:, 0] - q[:, 0], P[:, 1] - q[:, 1]))
            den ^= ((a[1] > P[:, 1]) != (b[1] > P[:, 1])) & (P[:, 0] < (b[0] - a[0]) * (P[:, 1] - a[1]) / (b[1] - a[1] + 1e-15) + a[0])
        return np.where(den, d, -d).reshape(sh)
    return f

def solido(sdf, box, cella, quote):
    """Solido da un contorno: griglia dentro il contorno, vertici del bordo portati sulla curva esatta, quota di sopra e
    di sotto per ogni punto (quote(X, Y, D) -> sopra, sotto; D = distanza dal bordo), fianchi a chiudere."""
    x0, x1, y0, y1 = box
    xs = np.arange(x0 - 2 * cella, x1 + 2 * cella, cella); ys = np.arange(y0 - 2 * cella, y1 + 2 * cella, cella)
    X, Y = np.meshgrid(xs, ys, indexing="ij"); M = sdf(X, Y) > 0
    Q = M[:-1, :-1] & M[1:, :-1] & M[1:, 1:] & M[:-1, 1:]
    cnt = np.zeros(M.shape, int); cnt[:-1, :-1] += Q; cnt[1:, :-1] += Q; cnt[1:, 1:] += Q; cnt[:-1, 1:] += Q
    usato = cnt > 0; bordo = usato & (cnt < 4)
    PX, PY = X.copy(), Y.copy(); e = cella * 0.2
    for _ in range(6):
        px, py = PX[bordo], PY[bordo]; d = sdf(px, py)
        gx = (sdf(px + e, py) - sdf(px - e, py)) / (2 * e); gy = (sdf(px, py + e) - sdf(px, py - e)) / (2 * e)
        g2 = gx * gx + gy * gy + 1e-12; lun = np.abs(d) / np.sqrt(g2); f = np.minimum(1.0, cella * 0.7 / (lun + 1e-12))
        PX[bordo] = px - f * d * gx / g2; PY[bordo] = py - f * d * gy / g2
    D = np.clip(sdf(PX, PY), 0, None); D[bordo] = 0.0
    TOP, BOT = quote(PX, PY, D); TOP = np.maximum(TOP, BOT + 0.0004)
    bm = bmesh.new(); vt = {}; vb = {}
    for i, j in zip(*np.nonzero(usato)):
        vt[(i, j)] = bm.verts.new((float(PX[i, j]), float(PY[i, j]), float(TOP[i, j])))
        vb[(i, j)] = bm.verts.new((float(PX[i, j]), float(PY[i, j]), float(BOT[i, j])))
    for i, j in zip(*np.nonzero(Q)):
        q4 = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
        bm.faces.new([vt[a] for a in q4]); bm.faces.new([vb[a] for a in q4[::-1]])
    Qp = np.pad(Q, 1)
    for i, j in zip(*np.nonzero(Q)):
        ii, jj = i + 1, j + 1
        for (dq, a, b) in (((0, -1), (i, j), (i + 1, j)), ((1, 0), (i + 1, j), (i + 1, j + 1)), ((0, 1), (i + 1, j + 1), (i, j + 1)), ((-1, 0), (i, j + 1), (i, j))):
            if not Qp[ii + dq[0], jj + dq[1]]:
                try: bm.faces.new((vt[a], vb[a], vb[b], vt[b]))
                except ValueError: pass
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm

def faccette(u, pt):
    """Sezione a faccette del coltello dell'intagliatore: spessore relativo su |y|/mezza larghezza."""
    return np.interp(np.clip(u, 0, 1), [0.0, 0.42, 0.78, 1.0], pt)
def tondo(D, w):
    """Spessore di una verga tonda di mezza larghezza w alla distanza D dal bordo."""
    D = np.minimum(D, w); return 2 * np.sqrt(np.clip(w * w - (w - D) ** 2, 0, None))



# ---------------------------------------------------------------- caduta della stoffa con la sagoma e il vento (copia di stoffa.simula)
SOST_M = []                                                       # maglie di collisione (V, F) per la caduta
def sost_add(bm): SOST_M.append(stoffa.arrays(bm)); return bm
def simula_sagoma(P0, tieni, fermi, materiale, fotogrammi=55, arriva=2, distanza=0.0025, vento=(0.0, 0.0), scala=None, autoc=False):
    M = dict(stoffa.MATERIALI[materiale]); M.update(scala or {})
    nu, nv = P0.shape[:2]
    sc = bpy.data.scenes.new("_caduta"); sc.frame_start = 1; sc.frame_end = fotogrammi; sc.gravity = (vento[0], vento[1], -9.81)
    oggetti = []
    for k, (V_, F_) in enumerate(SOST_M):
        o = stoffa._maglia(sc, V_, F_, f"_sostegno{k}"); o.modifiers.new("urto", "COLLISION")
        o.collision.thickness_outer = distanza * 0.6; o.collision.cloth_friction = M.get("attrito", 10); o.collision.damping = 0.6; oggetti.append(o)
    F = [(i * nv + j, (i + 1) * nv + j, (i + 1) * nv + j + 1, i * nv + j + 1) for i in range(nu - 1) for j in range(nv - 1) if tieni is None or tieni[i, j]]
    st_o = stoffa._maglia(sc, P0.reshape(-1, 3), F, "_stoffa"); oggetti.append(st_o)
    if fermi:
        vg = st_o.vertex_groups.new(name="fermi"); vg.add([i * nv + j for (i, j) in fermi], 1.0, "REPLACE")
        st_o.shape_key_add(name="base"); kk = st_o.shape_key_add(name="arrivo")
        for (i, j), q in fermi.items():
            if q is not None: kk.data[i * nv + j].co = tuple(map(float, q))
        kk.value = 0; kk.keyframe_insert("value", frame=1); kk.value = 1; kk.keyframe_insert("value", frame=max(2, arriva))
    cl = st_o.modifiers.new("stoffa", "CLOTH"); s = cl.settings
    cella = float(np.median(np.linalg.norm(np.diff(P0, axis=0), axis=-1)))
    s.quality = 6; s.mass = M["massa"] * (cella / 0.02) ** 2; s.tension_stiffness = M["tensione"]; s.compression_stiffness = M["tensione"]
    s.shear_stiffness = M["taglio"]; s.bending_stiffness = M["flessione"]; s.air_damping = M["aria"]
    s.bending_damping = M.get("smorza_flessione", 0.5); s.tension_damping = M.get("smorza", 8); s.compression_damping = M.get("smorza", 8); s.shear_damping = M.get("smorza", 8)
    if fermi: s.vertex_group_mass = "fermi"; s.pin_stiffness = 5
    cs = cl.collision_settings; cs.distance_min = distanza; cs.collision_quality = 4; cs.friction = 5; cs.use_self_collision = autoc
    if autoc: cs.self_distance_min = distanza * 0.8; cs.self_friction = 5
    cl.point_cache.frame_start = 1; cl.point_cache.frame_end = fotogrammi
    for f in range(1, fotogrammi + 1): sc.frame_set(f)
    dg = sc.view_layers[0].depsgraph; ev = st_o.evaluated_get(dg); me = ev.to_mesh()
    P = np.array([v.co[:] for v in me.vertices], float) @ np.array(st_o.matrix_world)[:3, :3].T + np.array(st_o.matrix_world)[:3, 3]
    ev.to_mesh_clear()
    for o in oggetti:
        m = o.data; bpy.data.objects.remove(o, do_unlink=True)
        if m.users == 0: bpy.data.meshes.remove(m)
    bpy.data.scenes.remove(sc)
    return P.reshape(nu, nv, 3)

# ---------------------------------------------------------------- colori araldici: metallo accanto a smalto
SMALTI = ["ste_rosso", "ste_azzurro", "ste_verde", "ste_nero", "ste_porpora"]; METALLI = ["ste_oro", "ste_argento"]
def smalti_scelti():
    p = np.array([0.36, 0.3, 0.16, 0.1, 0.08]); p = p * (1 + (np.arange(5) == 4) * 4 * LUS); p /= p.sum()  # la porpora è dei ricchi
    s1, s2 = rg.choice(SMALTI, 2, replace=False, p=p); m = rg.choice(METALLI, p=[0.45 + 0.3 * LUS, 0.55 - 0.3 * LUS])
    return TIN[s1], TIN[s2], TIN[m], (s1, s2, m)
C_S1, C_S2, C_MET, NOMI_C = smalti_scelti()

def stella(X, Y, cx, cy, r, punte=5, rot0=math.pi / 2):
    a = np.arctan2(Y - cy, X - cx) - rot0; d = np.hypot(X - cx, Y - cy)
    k = np.cos(math.pi / punte) / np.cos((a % (2 * math.pi / punte)) - math.pi / punte)        # raggio della stella in quella direzione
    rr_ = r * (0.42 + 0.58 * np.clip((np.cos(punte * a) + 1) / 2, 0, 1) ** 1.6)
    return rr_ - d
def figura(s, t, H_L):
    """Figura dello stemma in coordinate 0-1 (s lungo, t alto); H_L = alto/lungo per tenerla diritta. Valore > 0 dentro."""
    X = (s - 0.5) / H_L; Y = t - 0.5
    if FIG == "stella": return stella(X, Y, 0, 0, 0.3) * 1.0
    if FIG == "scaglione":
        v = 0.11 - np.abs(Y + 0.1 - (0.55 - np.abs(X) * 1.1) + 0.3)
        return np.minimum(v, 0.42 - np.abs(X))
    if FIG == "chiave":
        anello = 0.05 - np.abs(np.hypot(X, Y - 0.2) - 0.11); fusto = np.minimum(0.04 - np.abs(X), np.minimum(Y + 0.32, 0.12 - Y))
        ingegno = np.minimum(np.minimum(X - 0.0, 0.14 - X), np.minimum(Y + 0.32, -0.18 - Y))
        return np.maximum(np.maximum(anello, fusto), ingegno * (np.abs(X - 0.1) > 0.03))
    # giglio: petalo centrale a goccia, due petali piegati in fuori, la fascia che li lega, il piede
    cen = np.minimum(0.07 * (1 - np.clip((Y - 0.0) / 0.38, 0, 1)) ** 0.6 - np.abs(X), np.minimum(Y + 0.06, 0.38 - Y))
    lat = []
    for sx in (-1, 1):
        u_ = sx * X - 0.12; v_ = Y + 0.02
        lat.append(0.05 - np.abs(np.hypot(u_ - 0.02, v_ - 0.06) - 0.12) - 0.02 * (v_ < -0.02) - 1.0 * ((u_ < -0.12) | (v_ > 0.2)))
    fascia = np.minimum(0.24 - np.abs(X), 0.03 - np.abs(Y + 0.08))
    piede = np.minimum(0.09 - np.abs(X) - 0.6 * np.abs(Y + 0.2), np.minimum(Y + 0.3, -0.1 - Y))
    return np.maximum.reduce([cen, lat[0], lat[1], fascia, piede])
FIG = rg.choice(["stella", "giglio", "chiave", "scaglione"])
ORIENT = rg.choice(["verticale", "orizzontale", "diagonale"]); NBANDE = int(rg.integers(3, 7))

def disegno(u, v, L, W, tieni_info=None):
    """Colore della stoffa nelle coordinate di stoffa (u lungo il lato che sventola, v in alto). Torna colore e rilievo."""
    n = len(u); s = u / L; t = v / W; c = np.tile(C_S1, (n, 1)); rel = np.zeros(n)
    if DIS == "partito":
        m = (s > 0.5) if ORIENT != "orizzontale" else (t > 0.5); c[m] = C_MET
    elif DIS == "bande":
        if ORIENT == "verticale": k = np.floor(s * NBANDE)
        elif ORIENT == "orizzontale": k = np.floor(t * NBANDE)
        else: k = np.floor((s * L + t * W) / (L + W) * NBANDE * 1.4)
        c[(k % 2) == 1] = C_MET
    elif DIS == "croce":
        lw = 0.09 * W; cx = L * (0.5 if TIPO != "bandiera_su_asta" or rg is None else 0.5); m = (np.abs(u - cx) < lw) | (np.abs(v - W / 2) < lw)
        c[m] = C_MET
    elif DIS == "scaccato":
        q = min(L, W) / 5.0; c[((np.floor(u / q) + np.floor(v / q)) % 2) == 1] = C_MET
    elif DIS == "stemma":
        H_L = min(1.0, W / L) if L > W else 1.0
        dentro = figura(s, t, W / L if L > W else 1.0); c = mescola(c, smooth(-0.004, 0.004, dentro), C_MET, 1.0)
        c = mescola(c, smooth(0.012, 0.0, np.abs(dentro)) * 0.6, C_MET * 0.55, 0.6)          # contorno più scuro del dipinto
        rel += 0.0006 * smooth(-0.003, 0.003, dentro) * (STOFFA != "lino_dipinto")              # figura ricamata: appena in rilievo
    # trama della stoffa, orlo ripiegato con la cucitura, manica sull'asta
    grosso = STOFFA == "lana"
    fu = np.abs(np.sin(v * (220 if grosso else 420))); fv = np.abs(np.sin(u * (220 if grosso else 420)))
    c = c * (1 - 0.04 * (smooth(0.97, 1.0, fu) + smooth(0.97, 1.0, fv)))[:, None] * (0.96 + 0.07 * legno.celle(np.c_[u, v, u * 0], 0.1, 31))[:, None]
    bordo = np.minimum(np.minimum(u, L - u), np.minimum(v, W - v))
    orlo = bordo < 0.012; c = mescola(c, orlo, c * 0.84, 1.0); rel += 0.001 * orlo
    cuc = np.abs(bordo - 0.01) < 0.0014; c = mescola(c, cuc, c * 0.7, 0.55)
    if STOFFA == "seta": c = mescola(c, np.ones(n), np.minimum(c * 1.08 + 0.02, 1), 0.4)
    # sole e sporco: il colore perde forza, di più dove sventola (lato libero) e in alto; lo sporco sull'orlo basso
    grigio = np.mean(c, 1, keepdims=True) * 0.7 + 0.25
    sole = SBIAD * (0.45 + 0.55 * smooth(0.0, 1.0, s)) * (0.8 + 0.2 * t) * (0.85 + 0.3 * legno.celle(np.c_[u, v, u * 0], 0.25, 33))
    c = c * (1 - sole[:, None] * 0.75) + grigio * sole[:, None] * 0.75
    c = mescola(c, SPORCO * smooth(0.18, 0.0, t) * (0.5 + 0.5 * smooth(-0.3, 0.6, legno.celle(np.c_[u, v, u * 0], 0.06, 34))), TIN["fango"] * 0.6, 0.5)
    return c, rel

def maschera(U, V, L, W, seme=1, cella=None):
    """Quadrati tenuti della griglia: sagoma (fiamma, code, punte) e strappi del lacero."""
    rm = np.random.default_rng(seme)                                    # stessa sagoma su griglia grossa e fine
    uc = (U[:-1, :-1] + U[1:, 1:]) / 2; vc = (V[:-1, :-1] + V[1:, 1:]) / 2; tieni = np.ones(uc.shape, bool)
    lato = "basso" if TIPO in ("gonfalone", "drappo_alla_finestra", "bandierine_a_filo") else "libero"
    if TIPO == "bandierine_a_filo": pass                                  # la sagoma delle bandierine la dà chi le monta
    elif TIPO == "fiamma_a_coda_di_rondine":
        meta = W / 2 * (1 - 0.72 * uc / L); tieni &= np.abs(vc - W / 2) < meta
        tieni &= ~((uc > L * 0.82) & (np.abs(vc - W / 2) < (uc - L * 0.82) / (L * 0.18) * meta * 0.9))     # coda di rondine
    elif ORLO == "a_code":
        if lato == "libero":
            nc = 2 if W < 0.8 else 3; prof = L * float(rm.uniform(0.22, 0.32)); k = vc / W * nc; f = np.abs((k % 1) - 0.5) * 2
            tieni &= ~((uc > L - prof * (1 - f)) & (f < 0.98))
        else:
            nc = 3 if L > 0.7 else 2; prof = W * float(rm.uniform(0.2, 0.3)); k = uc / L * nc; f = 1 - np.abs((k % 1) - 0.5) * 2
            tieni &= ~(vc < prof * (1 - f))
    elif ORLO == "a_punte":
        nd = int(rm.integers(5, 9))
        if lato == "libero": f = np.abs(((vc / W * nd) % 1) - 0.5) * 2; tieni &= ~(uc > L - 0.1 * L * f)
        else: f = np.abs(((uc / L * nd) % 1) - 0.5) * 2; tieni &= ~(vc < 0.12 * W * f)
    if STATO == "lacero":                                                # il lato libero sfilacciato e due strappi lungo il filo
        if lato == "libero": fr = L - (0.06 + 0.16 * smooth(-0.6, 0.8, legno.celle(np.c_[vc.ravel() * 3, vc.ravel() * 0, vc.ravel() * 0], 0.25, 41)).reshape(vc.shape) + 0.05 * rm.random(vc.shape)) * L; tieni &= uc < fr
        else: fr = (0.05 + 0.14 * smooth(-0.6, 0.8, legno.celle(np.c_[uc.ravel() * 3, uc.ravel() * 0, uc.ravel() * 0], 0.25, 41)).reshape(uc.shape) + 0.04 * rm.random(uc.shape)) * W; tieni &= vc > fr
        cella = cella or float(U[1, 0] - U[0, 0])
        for k in range(2):
            v0 = W * float(rm.uniform(0.2, 0.8)); u1 = L * float(rm.uniform(0.6, 0.85)); lu = L * float(rm.uniform(0.1, 0.22))
            if lato == "libero": tieni &= ~((np.abs(vc - v0) < cella * 0.55) & (uc > u1 - lu))
            else: tieni &= ~((np.abs(uc - L * float(rm.uniform(0.2, 0.8))) < cella * 0.55) & (vc < W * float(rm.uniform(0.15, 0.35))))
        for k in range(int(rm.integers(1, 4))):                          # buchi di tarma e di logoro
            hu, hv = L * float(rm.uniform(0.3, 0.8)), W * float(rm.uniform(0.2, 0.8)); r_ = float(rm.uniform(0.01, 0.03))
            tieni &= np.hypot((uc - hu) / 1.6, vc - hv) > r_
    return tieni


# ---------------------------------------------------------------- sostegni: aste, puntali, pietre, piede, anelli murati, pali e filo
IMPR_P, IMPR_M = [], []                                           # impronte fitte sul pavimento e sul muro (contatti)
def impronta_pav(nome, cx, cy, rx, ry, *parti):
    IMPR_P.append((nome, cx - rx, cx + rx, cy - ry, cy + ry)); unisci(nome, "pavimento")
    for p in parti: unisci(p, nome)
def impronta_muro(nome, cx, cz, rx, rz, *parti):
    IMPR_M.append((nome, cx - rx, cx + rx, cz - rz, cz + rz)); unisci(nome, "muro")
    for p in parti: unisci(p, nome)
def col_asta(P, N, c):
    c = mescola(c, np.ones(len(P)), TIN["ste_asta"], 0.6)
    c = mixv(c, smooth(0.985, 1.0, np.abs(np.sin(P[:, 2] * 9 + 3 * rumore(P, 4, 6, 201)))), scuro(TIN["ste_asta"], 0.6), 0.4)    # nodi
    return mixv(c, smooth(0.6, 1.4, rumore(P, 18, 6, 202)) * SPORCO, TIN["fango"] * 0.6, 0.4)
def asta(nome, p0, p1, r0, r1=None, collidi=True, giri=20):
    r1 = r0 * 0.82 if r1 is None else r1; P = fitto(np.array([p0, p1]), 0.006)
    t = np.linspace(0, 1, len(P)); rr_ = r0 + (r1 - r0) * t
    P = P + np.c_[0.004 * np.sin(t * 3.1 + 1.0), 0.003 * np.sin(t * 2.3), 0 * t] * np.linalg.norm(np.subtract(p1, p0)) / 3   # mai dritta del tutto
    b = tubo(P, rr_, giri)
    if collidi: sost_add(b)
    pezzo(nome, b, 0.003, 2, smusso=0.0, spigoli=0.0, materia="legno", colore=TIN["ste_asta"], foglio=0.00001, extra=col_asta)
    return P, rr_
def metallo_col(P, N, c, oro=False):
    base = TIN["ste_oro"] * 0.85 if oro else FER["base"] if "base" in FER else c[0]
    c = mescola(c, np.ones(len(P)), base, 0.9)
    return mixv(c, smooth(0.5, 1.3, rumore(P, 25, 6, 211)) * (0.2 if oro else 0.6) * (STATO != "nuovo"), FER.get("ruggine", TIN["fango"]), 0.6)
def puntale(cima, d, r):
    """In cima all'asta: punta di lancia a foglia con la gorbia, pomo tornito (dorato se ricco), crocetta di ferro."""
    d = np.asarray(d, float) / np.linalg.norm(d); z = np.array([0, 0, 1.0]); v = np.cross(z, d); cth = float(z @ d)
    K_ = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); M = np.eye(3) + K_ + K_ @ K_ / (1 + cth) if np.linalg.norm(v) > 1e-9 else np.eye(3)
    oro = LUS > 0.6
    if PUNT == "punta_di_lancia":
        H_ = float(rg.uniform(0.18, 0.28)); Wl = H_ * float(rg.uniform(0.17, 0.24))
        gorbia = girato([(0.0, r * 1.05), (0.06, r * 0.95), (0.075, r * 0.55), (0.09, r * 0.3), (0.0901, 0.0006)], 20)
        lama = solido(lambda X, Y: Wl * np.sin(np.clip(Y / H_, 0, 1) * math.pi) ** 0.7 * (1 - 0.3 * np.clip(Y / H_, 0, 1)) - np.abs(X), (-Wl, Wl, 0.0, H_), 0.002,
                      lambda X, Y, Dd: (0.0005 + 0.004 * smooth(0.0, Wl, Dd), -(0.0005 + 0.004 * smooth(0.0, Wl, Dd))))
        trasforma(lama, np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float).T, np.array([0, 0, 0.085]))
        b = unisci_bm([gorbia, lama])
        pezzo("puntale", trasforma(b, M, np.asarray(cima) - d * 0.06), 0.002, 2, smusso=0.0, spigoli=0.0, materia="metallo", colore=FER.get("base", TIN["ste_nero"]),
              foglio=0.00001, extra=lambda P, N, c: metallo_col(P, N, c))
        nota_var("puntale", "punta di lancia a foglia sulla gorbia")
    elif PUNT == "pomo":
        R_ = r * float(rg.uniform(1.6, 2.2))
        prof = [(0.0, r * 1.02), (0.01, r * 1.1), (0.02, r * 1.0), (0.03, R_ * 0.55)] + [(0.03 + R_ * (1 - math.cos(a)), R_ * math.sin(a)) for a in np.linspace(0.6, math.pi, 12)][1:]
        prof[-1] = (prof[-1][0], 0.0006)
        b = girato(prof, 24)
        pezzo("puntale", trasforma(b, M, np.asarray(cima) - d * 0.012), 0.002, 2, smusso=0.0, spigoli=0.0, materia="metallo" if oro else "legno",
              colore=TIN["ste_oro"] if oro else TIN["ste_asta"], foglio=0.00001, extra=(lambda P, N, c: metallo_col(P, N, c, True)) if oro else col_asta)
        nota_var("puntale", "pomo tornito" + (" e dorato" if oro else ""))
    else:
        g = girato([(0.0, r * 1.05), (0.05, r * 0.9), (0.06, r * 0.4), (0.0601, 0.0006)], 16)
        a1 = scatola(-0.006, 0.006, -0.004, 0.004, 0.05, 0.22); a2 = scatola(-0.05, 0.05, -0.004, 0.004, 0.15, 0.162)
        b = unisci_bm([g, a1, a2])
        pezzo("puntale", trasforma(b, M, np.asarray(cima) - d * 0.04), 0.002, 2, smusso=0.0, spigoli=0.0, materia="metallo", colore=TIN["ste_oro"] if oro else FER.get("base", TIN["ste_nero"]),
              foglio=0.00001, extra=(lambda P, N, c: metallo_col(P, N, c, oro)))
        nota_var("puntale", "crocetta di ferro" + (" dorata" if oro else ""))
    unisci("puntale", "asta")

def sasso(nome, centro, r, seme):
    """Sasso di rincalzo: ellissoide spianato sotto, con facce di frattura (piani) e appena ruvido."""
    b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=4, radius=1.0); rr_ = np.random.default_rng(seme)
    ax = np.array([r * rr_.uniform(0.9, 1.3), r * rr_.uniform(0.7, 1.0), r * rr_.uniform(0.5, 0.75)])
    piani = [(n_ / np.linalg.norm(n_), rr_.uniform(0.55, 0.8)) for n_ in rr_.normal(0, 1, (5, 3))]
    def f(P):
        Q = P * ax
        for n_, dd in piani:
            k = Q @ n_ - dd * np.linalg.norm(ax * n_); Q = Q - np.clip(k, 0, None)[:, None] * n_[None, :]
        Q[:, 2] = np.maximum(Q[:, 2], -ax[2] * 0.55)
        return Q + 0.0015 * rumore(Q, 40, 6, seme)[:, None] * P
    vmap(b, f); trasforma(b, rot("z", rr_.uniform(0, 6.3)), np.asarray(centro, float))
    def cs(P, N, c):
        c = mescola(c, np.ones(len(P)), PIE[int(seme) % len(PIE)], 0.9); c = mixv(c, smooth(0.3, 1.2, rumore(P, 30, 6, seme + 1)), PIE[(int(seme) + 1) % len(PIE)], 0.4)
        return mixv(c, smooth(0.04, 0.0, P[:, 2]), TIN["fango"] * 0.7, 0.5)
    pezzo(nome, b, 0.0025, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=PIE[0], foglio=None, extra=cs)

def base_asta(x, y, r):
    """Piede dell'asta: rincalzo di pietre a terra, oppure piede a croce di travi con le saette."""
    if SOST == "asta_infissa_a_terra":
        n = int(rg.integers(6, 10)); nomi = []
        for k in range(n):
            a = 2 * math.pi * k / n + float(rg.normal(0, 0.15)); rs = float(rg.uniform(0.05, 0.085))
            cx, cy = x + (r + rs * 0.55) * math.cos(a), y + (r + rs * 0.55) * math.sin(a)
            nm = f"sasso_{k + 1}"; sasso(nm, (cx, cy, rs * 0.3), rs, int(rg.integers(1, 9999))); nomi.append(nm)
            impronta_pav(f"impronta_{nm}", cx, cy, rs * 1.1, rs * 1.0, nm)
        impronta_pav("impronta_asta", x, y, r + 0.01, r + 0.01, "asta")
        for nm in nomi: unisci(nm, "asta")
        nota_var("sostegno", f"asta piantata nel terreno e rincalzata con {n} pietre")
        return 0.0
    if SOST == "asta_su_piede":
        Lp = float(rg.uniform(0.8, 1.1)); sz = 0.085
        t1 = scatola(-Lp / 2, Lp / 2, -sz / 2, sz / 2, 0.0, sz); t2 = scatola(-sz / 2, sz / 2, -Lp / 2, Lp / 2, 0.0, sz)
        for nm, b in (("trave_1", t1), ("trave_2", t2)):
            trasforma(b, np.eye(3), np.array([x, y, 0.0]))
            pezzo(nm, b, 0.003, 2, smusso=0.006, spigoli=0.005, materia="legno", colore=TIN["ste_asta"])
        unisci("trave_1", "trave_2")
        for k, (dx, dy) in enumerate(((1, 0), (-1, 0), (0, 1), (0, -1))):
            p0 = np.array([x + dx * Lp * 0.36, y + dy * Lp * 0.36, sz - 0.01]); p1 = np.array([x + dx * r * 0.3, y + dy * r * 0.3, 0.42])
            P = fitto(np.array([p0, p1]), 0.006); b = tubo(P, 0.022, 4, torsione=0.0, fase=math.pi / 4)
            nm = f"saetta_{k + 1}"; pezzo(nm, b, 0.003, 2, smusso=0.004, spigoli=0.003, materia="legno", colore=TIN["ste_asta"]); unisci(nm, "asta", "trave_1" if dy == 0 else "trave_2")
        for k, (dx, dy) in enumerate(((1, 0), (-1, 0), (0, 1), (0, -1))):
            impronta_pav(f"impronta_trave_{k + 1}", x + dx * Lp * 0.32, y + dy * Lp * 0.32, 0.12 if dy == 0 else 0.03, 0.03 if dy == 0 else 0.12, "trave_1" if dy == 0 else "trave_2")
        unisci("asta", "trave_1")
        nota_var("sostegno", "asta su piede a croce di travi con quattro saette")
        return sz - 0.02
    return 0.0

def anelli_murati(p_basso, p_alto, r):
    """Asta al muro: anello di ferro in alto e forcella in basso, ciascuno su una piastra murata con due chiodi."""
    for k, p in enumerate((p_basso, p_alto)):
        nm = f"anello_{k + 1}"; d_muro = YW - p[1]
        anel = tubo(np.array([[p[0] + (r + 0.009) * math.cos(a), p[1] + (r + 0.009) * math.sin(a), p[2]] for a in np.linspace(0, 2 * math.pi, 40, endpoint=False)]), 0.006, 8, anello=True)
        gambo = tubo(fitto(np.array([[p[0], p[1] + r + 0.012, p[2]], [p[0], YW + 0.004, p[2]]]), 0.004), 0.007, 8)
        piastra = scatola(p[0] - 0.035, p[0] + 0.035, YW - 0.008, YW + 0.004, p[2] - 0.06, p[2] + 0.06)
        b = unisci_bm([anel, gambo, piastra])
        pezzo(nm, b, 0.002, 2, smusso=0.0, spigoli=0.0, materia="metallo", colore=FER.get("base", TIN["ste_nero"]), foglio=0.00001, extra=lambda P, N, c: metallo_col(P, N, c))
        impronta_muro(f"impronta_{nm}", p[0], p[2], 0.045, 0.07, nm); unisci("asta", nm)
    nota_var("sostegno", "asta inclinata infilata in un anello e in una forcella murati")


def vmap(bm, f):
    P = np.array([v.co[:] for v in bm.verts]); Q = f(P.copy())
    for v, q in zip(bm.verts, Q): v.co = tuple(map(float, q))
    bm.normal_update(); return bm

# ---------------------------------------------------------------- un telo che cade (bandiera, gonfalone, fiamma, drappo, bandierina)
def onda(P, U, L, forza, seme):
    """Il vento non è solo gravità di lato: onde che corrono verso il lato libero e crescono andando in fuori."""
    if forza <= 0: return P
    rr_ = np.random.default_rng(seme); N = stoffa.normali(P); lam = L * float(rr_.uniform(0.38, 0.55)); f0 = float(rr_.uniform(0, 6.3))
    A = 0.018 * forza * (1 + 0.6 * (forza > 1.5)) * (U / L) ** 1.1
    return P + (A * np.sin(2 * math.pi * U / lam - f0) * (1 + 0.25 * np.sin(U / lam * 1.7 + f0)))[..., None] * N
def telo(nome, L, W, P0f, fermo, vento, unisci_a=(), lato="libero", colori=None, onde=0.0, autoc=False, seme=0, vola=None, pieghe=None):
    """P0f(U, V) -> punti di partenza; fermo(U, V) -> maschera dei punti fermati (restano dove partono)."""
    global C_S1, C_S2, C_MET
    if colori: C_S1, C_S2, C_MET = colori
    cella = max(0.012, max(L, W) / 70); U, V = stoffa.griglia(L, W, cella)
    sm = int(rg.integers(1, 99999))
    tieni = maschera(U, V, L, W, sm, cella) if lato != "nessuno" else np.ones((U.shape[0] - 1, U.shape[1] - 1), bool)
    if callable(lato): tieni &= lato(U, V)
    from scipy.ndimage import binary_dilation
    tieni_f = tieni; tieni = binary_dilation(tieni, iterations=1)           # si simula un orlo di celle in più, poi la sagoma si taglia fine
    P0 = P0f(U, V); I = np.argwhere(fermo(U, V)); fermi = {(int(i), int(j)): None for i, j in I}
    scala = {"massa": stoffa.MATERIALI[MAT_S]["massa"] * (1.3 if STOFFA == "lana" else 1.0)}
    if vola is not None: P = vola(U, V)                              # al vento: forma data, niente caduta
    else: P = simula_sagoma(P0, tieni, fermi, MAT_S, 55, 2, distanza=0.0025, vento=vento, scala=scala, autoc=autoc)
    usati = np.zeros(P.shape[:2], bool); usati[:-1, :-1] |= tieni; usati[1:, :-1] |= tieni; usati[:-1, 1:] |= tieni; usati[1:, 1:] |= tieni
    if not usati.all():
        from scipy.ndimage import distance_transform_edt
        _, (ii, jj) = distance_transform_edt(~usati, return_indices=True); P = P[ii, jj]
    if vola is None: P = onda(P, U, L, onde, seme)
    if pieghe: P = pieghe_appese(P, U, V, *pieghe, seme=seme)
    k = int(math.ceil(cella / 0.0045)); Pd = stoffa.infittisci(P, k); nu, nv = Pd.shape[:2]
    Ud, Vd = np.meshgrid(np.linspace(0, L, nu), np.linspace(0, W, nv), indexing="ij")
    td = np.repeat(np.repeat(tieni, k, 0), k, 1)[:nu - 1, :nv - 1]
    if lato != "nessuno" and not (tieni_f.all()):                       # sagoma tagliata sulla griglia fine: orli dritti e obliqui senza scalini
        tf = maschera(Ud, Vd, L, W, sm, cella)
        if callable(lato): tf &= lato(Ud, Vd)
        td = td & tf
    Nd = stoffa.normali(Pd); cs = (C_S1, C_S2, C_MET)
    _, rel = disegno(Ud.ravel(), Vd.ravel(), L, W)
    gr = legno.celle(np.c_[Ud.ravel(), Vd.ravel() * 3, Ud.ravel() * 0], 0.03, 4501) * 0.0003
    Pd = Pd + ((rel + gr)[:, None] * Nd.reshape(-1, 3)).reshape(nu, nv, 3)
    bm = stoffa.bm_griglia(Pd, td); mp = stoffa.Mappa(Pd, Ud, Vd)
    liscia_orlo(bm)
    def col(Pq, N, c, mp=mp, cs=cs):
        global C_S1, C_S2, C_MET
        old = (C_S1, C_S2, C_MET); C_S1, C_S2, C_MET = cs
        u, v = mp(Pq); ratio = np.clip(c / (np.mean(c, 0, keepdims=True) + 1e-6), 0.5, 1.3)
        h = 0.0024; cb = sum(disegno(u + du, v + dv, L, W)[0] for du, dv in ((-h, -h), (h, -h), (-h, h), (h, h))) / 4   # orli del disegno sfumati di mezza cella, senza zig-zag
        C_S1, C_S2, C_MET = old
        return cb * (0.62 + 0.38 * ratio)
    sp = stoffa.MATERIALI[MAT_S]["spessore"] * (1.4 if TIPO in ("gonfalone", "drappo_alla_finestra") else 1.0)
    pezzo(nome, bm, 0.004, 2, smusso=0.0, spigoli=0.0, materia="tessuto", foglio=max(sp, 0.0012), extra=col)
    if unisci_a: unisci(nome, *unisci_a)
    return Pd, Ud, Vd, td

def liscia_orlo(bm, giri=4):
    """La sagoma tagliata sulla griglia lascia l'orlo a scalini di una cella: si lisciano i vertici dell'orlo
    verso la media dei due vicini d'orlo (gli angoli veri, dove l'orlo gira più di ~60°, restano fermi)."""
    bm.verts.ensure_lookup_table(); orlo = [v for v in bm.verts if v.is_boundary]
    for _ in range(giri):
        nuovo = {}
        for v in orlo:
            nb = [e.other_vert(v) for e in v.link_edges if e.is_boundary]
            if len(nb) != 2: continue
            a, b = np.array(nb[0].co), np.array(nb[1].co); p = np.array(v.co)
            d1, d2 = a - p, b - p; c = np.dot(d1, d2) / (np.linalg.norm(d1) * np.linalg.norm(d2) + 1e-12)
            if c > -0.45 and np.linalg.norm(d1 + d2) > 0.012: continue    # angolo vero della sagoma (punta, coda): resta
            nuovo[v] = p * 0.5 + (a + b) * 0.25
        for v, q in nuovo.items(): v.co = tuple(map(float, q))
    bm.normal_update()

def pieghe_appese(P, U, V, A, lam, da_v, seme=0):
    """Telo appeso fermo (gonfalone, drappo, bandierina): la simulazione col bordo fissato lo lascia piatto come un'asse.
    Le foto di gonfaloni e drappi appesi mostrano pieghe verticali morbide che nascono fra i punti di presa e si aprono in basso:
    onde lungo la larghezza, nulle sulla riga fissata, piene dopo ~12 cm, un po' più ampie verso l'orlo basso."""
    rr_ = np.random.default_rng(seme + 7); N = stoffa.normali(P); W = V.max(); dv = (W - V) - da_v
    lam_ = lam * (1 + 0.25 * np.sin(U / lam * 1.3 + rr_.uniform(0, 6)))
    a = A * smooth(0.0, 0.12, dv) * (0.75 + 0.5 * np.clip(dv / max(W - da_v, 1e-3), 0, 1))
    return P + (a * (np.sin(2 * math.pi * U / lam_ + rr_.uniform(0, 6.3)) + 0.35))[..., None] * N

def vola_bandiera(U, V, L, W, testa, d, f, rh, forza, seme):
    """Bandiera al vento (foto di bandiere in brezza e in vento forte): il telo esce dritto dall'asta e corre sottovento;
    onde che partono quasi nulle all'asta, crescono verso il lato libero e corrono un po' in diagonale; in brezza il lato
    libero cade (l'angolo basso più dell'alto), col vento forte il telo sta quasi orizzontale con onde corte e fitte.
    Ogni riga del telo ha la sua lunghezza vera (si integra la direzione, non si sposta la forma): il telo non si allunga."""
    rr_ = np.random.default_rng(seme); n = np.cross(d, f); n /= np.linalg.norm(n)
    if forza < 1.5: amax, lam, beta0, kap = rr_.uniform(0.5, 0.65), L * rr_.uniform(0.38, 0.5), rr_.uniform(0.38, 0.55), rr_.uniform(0.7, 1.2)
    else: amax, lam, beta0, kap = rr_.uniform(0.32, 0.42), L * rr_.uniform(0.22, 0.3), rr_.uniform(0.08, 0.16), rr_.uniform(1.2, 2.0)
    f0, f1 = float(rr_.uniform(0, 6.3)), float(rr_.uniform(0, 6.3)); k = 2 * math.pi / lam
    s = U[:, :1] * np.ones_like(V); v = V / W
    cresce = (s / L) ** 0.85
    alfa = amax * cresce * (np.cos(k * s - f0 + kap * v * math.pi) + 0.3 * np.cos(2.3 * k * s - f1 + 1.4 * kap * v * math.pi) * (s / L) ** 2)
    beta = beta0 * (s / L) ** 1.4 * (1 + 0.35 * (1 - v))
    t = (np.cos(beta) * np.cos(alfa))[..., None] * f + (np.cos(beta) * np.sin(alfa))[..., None] * n - np.sin(beta)[..., None] * d
    ds = np.diff(U, axis=0)[..., None]; P = np.zeros(U.shape + (3,))
    P[1:] = np.cumsum((t[1:] + t[:-1]) / 2 * ds, axis=0)
    return P + testa[None, None, :] - d[None, None, :] * (W - V)[..., None] + f[None, None, :] * rh

def bordo_libero(Pd, td, Ud, Vd, quale):
    """Punti dell'orlo della sagoma tenuta (quadrati tenuti accanto a quadrati tolti o al bordo) dal lato chiesto."""
    nu, nv = Pd.shape[:2]; usato = np.zeros((nu, nv), bool)
    usato[:-1, :-1] |= td; usato[1:, :-1] |= td; usato[:-1, 1:] |= td; usato[1:, 1:] |= td
    pad = np.pad(usato, 1, constant_values=False)
    vic = pad[:-2, 1:-1] & pad[2:, 1:-1] & pad[1:-1, :-2] & pad[1:-1, 2:]
    ed = usato & ~vic
    L = Ud.max(); W = Vd.max()
    if quale == "libero": ed &= Ud > L * 0.45
    elif quale == "basso": ed &= Vd < W * 0.5
    return np.argwhere(ed)

def frangia(nome, Pd, td, Ud, Vd, quale, col_f, unisci_a, giu=np.array([0, 0, -1.0])):
    """Frangia sull'orlo: fili ritorti fitti che pendono (per gravità, appena spinti dal vento)."""
    idx = bordo_libero(Pd, td, Ud, Vd, quale)
    if len(idx) == 0: return
    sel = idx[::2]; parti = []; rr_ = np.random.default_rng(77)
    for (i, j) in sel:
        p = Pd[i, j]; Lf = float(rr_.uniform(0.035, 0.06)); d = giu + np.r_[VDIR[:2] * 0.25 * VF, 0] + rr_.normal(0, 0.08, 3); d /= np.linalg.norm(d)
        pts = np.array([p - d * 0.003, p + d * Lf * 0.5, p + d * Lf + np.array([0, 0, -0.004])]); parti.append(tubo(fitto(pts, 0.004), 0.0013, 4))
    b = unisci_bm(parti)
    pezzo(nome, b, 0.002, 2, smusso=0.0, spigoli=0.0, materia="tessuto", colore=col_f, foglio=0.00001,
          extra=lambda P, N, c: mixv(mescola(c, np.ones(len(P)), col_f, 0.9), smooth(0.5, 1.0, np.abs(np.sin(P[:, 2] * 900))), col_f * 0.7, 0.3))
    unisci(nome, *unisci_a)

def fili_sfilati(nome, Pd, td, Ud, Vd, quale, unisci_a):
    """Lacero (caso reale: bandiere conservate): dal lato libero sfilacciato pendono fili lunghi dell'ordito, di lunghezze diverse."""
    idx = bordo_libero(Pd, td, Ud, Vd, quale); rr_ = np.random.default_rng(91)
    if len(idx) == 0: return
    sel = idx[rr_.random(len(idx)) < 0.22]; parti = []
    radici = np.array([Pd[i, j] for i, j in sel]); cr, _ = disegno(np.array([Ud[i, j] for i, j in sel]), np.array([Vd[i, j] for i, j in sel]), Ud.max(), Vd.max())
    from scipy.spatial import cKDTree; albero = cKDTree(radici)       # ogni filo ha il colore del telo da cui esce
    for (i, j) in sel:
        p = Pd[i, j]; Lf = float(rr_.uniform(0.02, 0.09)) * (1 + rr_.random() ** 3 * 1.5)
        d = np.array([0, 0, -1.0]) + np.r_[VDIR[:2] * 0.7 * VF, 0] + rr_.normal(0, 0.25, 3); d /= np.linalg.norm(d)
        pts = np.array([p - d * 0.002, p + d * Lf * 0.5 + rr_.normal(0, 0.004, 3), p + d * Lf]); parti.append(tubo(fitto(pts, 0.004), 0.0009, 4))
    pezzo(nome, unisci_bm(parti), 0.002, 2, smusso=0.0, spigoli=0.0, materia="tessuto", colore=C_S1, foglio=0.00001,
          extra=lambda P, N, c: mescola(c, np.ones(len(P)), cr[albero.query(P)[1]] * 0.92, 0.95))
    unisci(nome, *unisci_a)

def legacci(punti, assi, rp, unisci_a):
    """Lacci che legano la manica del telo all'asta."""
    for k, (p, d) in enumerate(zip(punti, assi)):
        d = d / np.linalg.norm(d); a = np.cross(d, [1.0, 0, 0] if abs(d[0]) < 0.9 else [0, 0, 1.0]); a /= np.linalg.norm(a); b = np.cross(d, a)
        ring = np.array([p + (rp + 0.0035) * (math.cos(t) * a + math.sin(t) * b) for t in np.linspace(0, 2 * math.pi, 36, endpoint=False)])
        nm = f"laccio_{k + 1}"; pezzo(nm, tubo(ring, 0.0026, 6, anello=True), 0.0015, 2, smusso=0.0, spigoli=0.0, materia="tessuto", colore=TIN["ste_corda"], foglio=0.00001)
        unisci(nm, *unisci_a)

def nappa(nome, p_su, lung, col_n, unisci_a):
    """Cordone che pende con la nappa: testa tornita e fiocco di fili."""
    p_giu = np.asarray(p_su) + np.array([0, 0, -lung])
    cord = tubo(fitto(np.array([p_su, (np.asarray(p_su) + p_giu) / 2 + np.r_[VDIR[:2] * 0.03 * VF, 0], p_giu]), 0.004), 0.003, 8, torsione=6)
    testa = girato([(0.0, 0.0006), (0.004, 0.008), (0.012, 0.011), (0.02, 0.006), (0.024, 0.0006)], 16); trasforma(testa, np.eye(3), p_giu + np.array([0, 0, -0.02]))
    fili = [tubo(fitto(np.array([p_giu + np.array([0.007 * math.cos(a), 0.007 * math.sin(a), -0.016]), p_giu + np.array([0.014 * math.cos(a), 0.014 * math.sin(a), -0.07 - 0.008 * math.sin(3 * a)])]), 0.004), 0.0014, 4)
            for a in np.linspace(0, 2 * math.pi, 18, endpoint=False)]
    b = unisci_bm([cord, testa] + fili)
    pezzo(nome, b, 0.002, 2, smusso=0.0, spigoli=0.0, materia="tessuto", colore=col_n, foglio=0.00001,
          extra=lambda P, N, c: mixv(mescola(c, np.ones(len(P)), col_n, 0.9), smooth(0.4, 1.0, np.abs(np.sin(P[:, 2] * 500 + np.arctan2(P[:, 1], P[:, 0]) * 3))), col_n * 0.7, 0.35))
    unisci(nome, *unisci_a)


# ---------------------------------------------------------------- composizione
EXT = [-1.0, 1.0, -1.0, 0.6]                                      # ingombro a terra per il pavimento
G = 9.81; GV = {0.0: 0.0, 1.0: 0.85, 2.0: 2.4}[VF]
VENTO_G = (float(VDIR[0] * G * GV), float(VDIR[1] * G * GV))
L_T = R.misura("telo_lungo") * float(rg.uniform(0.9, 1.1)); W_T = R.misura("telo_alto") * float(rg.uniform(0.9, 1.1))
if L_T < W_T * 1.15: L_T = W_T * float(rg.uniform(1.25, 1.6))
COL_FR = TIN["ste_oro"] if LUS > 0.5 else C_MET
FINESTRA = None
nota_var("vento", {"calma": "aria ferma: il telo pende in pieghe", "brezza": "brezza: il telo si apre e fa onde larghe", "vento_forte": "vento forte: il telo è teso con onde fitte verso il lato libero"}[VENTO])

def asse_dir(p0, p1): d = np.subtract(p1, p0); return d / np.linalg.norm(d)

if ASTA:
    rp = float(rg.uniform(0.02, 0.026)) * (1.15 if TIPO == "gonfalone" else 1.0)
    if MURO:
        ang = math.radians(float(rg.uniform(32, 48))); d = np.array([0.0, -math.sin(ang), math.cos(ang)])
        A = np.array([0.0, YW - 0.11, float(rg.uniform(1.8, 2.1))]); Lp = R.misura("asta_alta") * float(rg.uniform(0.7, 0.85))
        p0 = A - d * 0.22; p1 = A + d * Lp
        P_a, R_a = asta("asta", p0, p1, rp); anelli_murati(A, A + d * 0.55, rp)
        EXT = [-1.2, 1.6, min(-1.0, p1[1] - 0.8), YW]
    else:
        Hp = R.misura("asta_alta") * float(rg.uniform(0.9, 1.08)); x0, y0 = 0.0, 0.0
        z0 = base_asta(x0, y0, rp) if SOST != "asta_su_piede" else 0.0
        p0 = np.array([x0, y0, -0.05 if SOST == "asta_infissa_a_terra" else 0.02]); p1 = np.array([x0 + float(rg.normal(0, 0.02)), y0 + float(rg.normal(0, 0.02)), Hp])
        P_a, R_a = asta("asta", p0, p1, rp)
        if SOST == "asta_su_piede": base_asta(x0, y0, rp)
        EXT = [-1.0, max(1.2, L_T + 0.8), -1.0, 1.0]
    d = asse_dir(p0, p1); cima = p1; r_cima = float(R_a[-1]); puntale(cima, d, r_cima)
    if TIPO in ("bandiera_su_asta", "fiamma_a_coda_di_rondine"):
        L, W = (L_T, W_T) if TIPO == "bandiera_su_asta" else (min(2.8, L_T * float(rg.uniform(1.9, 2.4))), W_T * float(rg.uniform(0.55, 0.75)))
        f = np.array([1.0, 0, 0]) - d * d[0]; f /= np.linalg.norm(f)
        top_h = cima - d * float(rg.uniform(0.08, 0.14)); rh = r_cima * 0.85            # la guaina del telo abbraccia l'asta
        def P0f(U, V): return top_h[None, None, :] - d[None, None, :] * (W - V)[..., None] + f[None, None, :] * (U + rh)[..., None]
        cella_ = max(0.012, max(L, W) / 70)
        sv = int(rg.integers(1, 9999))
        vola = (lambda U, V: vola_bandiera(U, V, L, W, top_h, d, f, rh, VF, sv)) if VF > 0 else None
        Pd, Ud, Vd, td = telo("telo", L, W, P0f, lambda U, V: U < cella_ * 0.6, VENTO_G, ("asta",), "libero", onde=VF, seme=sv, autoc=VF == 0, vola=vola)
        nl = max(3, int(W / 0.16)); hs = [top_h - d * (W * (k + 0.5) / nl) for k in range(nl)]
        legacci(hs, [d] * nl, r_cima * 1.05, ("asta", "telo")); unisci("telo", *[f"laccio_{k + 1}" for k in range(nl)])
        if ORLO == "frangiato": frangia("frangia", Pd, td, Ud, Vd, "libero", COL_FR, ("telo",)); nota_var("orlo", "frangia sul lato libero")
        if STATO == "lacero": fili_sfilati("fili", Pd, td, Ud, Vd, "libero", ("telo",))
        nota_var("tipo", ("bandiera" if TIPO == "bandiera_su_asta" else "fiamma a coda di rondine") + f" {L:.2f} × {W:.2f} m legata all'asta con {nl} lacci")
    else:                                                          # gonfalone: telo verticale appeso alla traversa
        Lg, Hg = W_T * float(rg.uniform(0.85, 1.0)), L_T * float(rg.uniform(1.05, 1.3)); rb = 0.016
        zt = cima[2] - float(rg.uniform(0.1, 0.16)); ct = cima - d * (cima[2] - zt) / max(d[2], 0.3)
        ct = ct + np.array([0.0, -(r_cima + rb - 0.007), 0.0])
        trav = tubo(fitto(np.array([ct - [Lg / 2 + 0.05, 0, 0], ct + [Lg / 2 + 0.05, 0, 0]]), 0.006), rb, 14); sost_add(trav)
        pezzo("traversa", trav, 0.003, 2, smusso=0.0, spigoli=0.0, materia="legno", colore=TIN["ste_asta"], foglio=0.00001, extra=col_asta); unisci("traversa", "asta")
        for sx, nm in ((-1, "pomo_1"), (1, "pomo_2")):                 # pomelli alle teste della traversa
            pm = girato([(0.0, rb * 0.9), (0.012, rb * 1.4), (0.03, rb * 1.3), (0.04, 0.0006)], 16)
            trasforma(pm, np.array([[0, 0, sx], [0, 1, 0], [-sx, 0, 0]], float), ct + [sx * (Lg / 2 + 0.045), 0, 0])
            pezzo(nm, pm, 0.002, 2, smusso=0.0, spigoli=0.0, materia="metallo" if LUS > 0.6 else "legno", colore=TIN["ste_oro"] if LUS > 0.6 else TIN["ste_asta"],
                  foglio=0.00001, extra=(lambda P, N, c: metallo_col(P, N, c, True)) if LUS > 0.6 else col_asta); unisci(nm, "traversa")
        ytel = ct[1]
        def P0f(U, V): return np.stack([ct[0] + U - Lg / 2, np.full(U.shape, ytel - 0.0), ct[2] - rb * 0.6 - (Hg - V)], -1)     # il telo passa nella guaina attorno alla traversa
        cella_ = max(0.012, max(Lg, Hg) / 70)
        Pd, Ud, Vd, td = telo("telo", Lg, Hg, P0f, lambda U, V: V > Hg - cella_ * 0.6, (VENTO_G[0] * 0.15, -abs(VENTO_G[0]) * 0.35), ("traversa",), "basso",
                              onde=VF * 0.35, seme=int(rg.integers(1, 9999)), pieghe=(float(rg.uniform(0.022, 0.034)), Lg / max(2, len(np.linspace(-Lg / 2 + 0.04, Lg / 2 - 0.04, max(3, int(Lg / 0.15))))) * 2, 0.0))
        ls = [ct + [x, 0, 0] for x in np.linspace(-Lg / 2 + 0.04, Lg / 2 - 0.04, max(3, int(Lg / 0.15)))]
        legacci(ls, [np.array([1.0, 0, 0])] * len(ls), rb, ("traversa", "telo")); unisci("telo", *[f"laccio_{k + 1}" for k in range(len(ls))])
        for k, sx in enumerate((-1, 1)): nappa(f"nappa_{k + 1}", ct + [sx * (Lg / 2 + 0.02), 0, -rb + 0.002], float(rg.uniform(0.25, 0.45)), COL_FR, ("traversa",))
        if ORLO == "frangiato": frangia("frangia", Pd, td, Ud, Vd, "basso", COL_FR, ("telo",)); nota_var("orlo", "frangia sull'orlo basso")
        if STATO == "lacero": fili_sfilati("fili", Pd, td, Ud, Vd, "basso", ("telo",))
        nota_var("tipo", f"gonfalone {Lg:.2f} × {Hg:.2f} m sulla traversa, con due nappe")

elif TIPO == "drappo_alla_finestra":
    Ld = float(rg.uniform(0.8, 1.15)); Wd = float(rg.uniform(1.1, 1.6)); wf, hf = float(rg.uniform(0.6, 0.8)), float(rg.uniform(0.8, 1.0))
    zs = Wd + float(rg.uniform(0.3, 0.7)); FINESTRA = (-wf / 2, wf / 2, zs, zs + hf)
    sd = 0.075; Ls = max(wf + 0.26, Ld + 0.08)
    # cornice di pietra: davanzale sporgente col gocciolatoio, stipiti, architrave
    dav = scatola(-Ls / 2, Ls / 2, YW - sd, YW + 0.22, zs - 0.07, zs); sost_add(dav)
    pezzo("davanzale", dav, 0.003, 2, smusso=0.006, spigoli=0.004, materia="oggetto", colore=PIE[0],
          extra=lambda P, N, c: mixv(mescola(c, np.ones(len(P)), PIE[0], 0.9), smooth(0.3, 1.2, rumore(P, 25, 6, 301)), PIE[1 % len(PIE)], 0.4))
    for k, sx in enumerate((-1, 1)):
        st = scatola(sx * wf / 2 - (0.12 if sx < 0 else 0), sx * wf / 2 + (0.12 if sx > 0 else 0), YW - 0.025, YW + 0.22, zs, zs + hf)
        pezzo(f"stipite_{k + 1}", st, 0.003, 2, smusso=0.005, spigoli=0.004, materia="oggetto", colore=PIE[0],
              extra=lambda P, N, c: mixv(mescola(c, np.ones(len(P)), PIE[0], 0.9), smooth(0.3, 1.2, rumore(P, 25, 6, 302)), PIE[1 % len(PIE)], 0.4)); unisci(f"stipite_{k + 1}", "davanzale")
        impronta_muro(f"impronta_stipite_{k + 1}", sx * (wf / 2 + 0.06), zs + hf / 2, 0.075, hf / 2 - 0.02, f"stipite_{k + 1}")
    arch = scatola(-wf / 2 - 0.13, wf / 2 + 0.13, YW - 0.025, YW + 0.22, zs + hf, zs + hf + 0.16)
    pezzo("architrave", arch, 0.003, 2, smusso=0.005, spigoli=0.004, materia="oggetto", colore=PIE[0]); unisci("architrave", "stipite_1", "stipite_2")
    impronta_muro("impronta_architrave", 0.0, zs + hf + 0.08, wf / 2 + 0.14, 0.09, "architrave")
    impronta_muro("impronta_davanzale", 0.0, zs - 0.035, Ls / 2 + 0.01, 0.045, "davanzale")
    buio = scatola(-wf / 2, wf / 2, YW + 0.2, YW + 0.23, zs, zs + hf)
    pezzo("vano", buio, 0.004, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=np.array([0.02, 0.018, 0.016])); unisci("vano", "stipite_1", "stipite_2")
    for k, sx in enumerate((-1, 1)):                               # scuri aperti contro il muro, sui cardini
        sc_ = scatola(sx * (wf / 2 + 0.12) + (0 if sx > 0 else -wf / 2), sx * (wf / 2 + 0.12) + (wf / 2 if sx > 0 else 0), YW - 0.026, YW + 0.001, zs + 0.02, zs + hf - 0.02)
        nm = f"scuro_{k + 1}"; pezzo(nm, sc_, 0.003, 2, smusso=0.004, spigoli=0.003, materia="legno", colore=TIN["ste_asta"])
        unisci(nm, f"stipite_{k + 1}"); impronta_muro(f"impronta_{nm}", sx * (wf / 2 + 0.12 + wf / 4), zs + hf / 2, wf / 4 - 0.01, hf / 2 - 0.05, nm)
    def P0f(U, V):
        s = Wd - V; y = np.where(s < sd, YW - s, YW - sd - 0.004); z = np.where(s < sd, zs + 0.004, zs - (s - sd) + 0.0)
        return np.stack([U - Ld / 2, y - 0.0, z], -1)
    Pd, Ud, Vd, td = telo("telo", Ld, Wd, P0f, lambda U, V: (Wd - V) < sd * 0.7, (0.0, 0.0), ("davanzale",), "basso", seme=int(rg.integers(1, 9999)),
                          pieghe=(float(rg.uniform(0.014, 0.024)), float(rg.uniform(0.16, 0.24)), sd + 0.01))
    if ORLO == "frangiato": frangia("frangia", Pd, td, Ud, Vd, "basso", COL_FR, ("telo",)); nota_var("orlo", "frangia sull'orlo basso")
    if STATO == "lacero": fili_sfilati("fili", Pd, td, Ud, Vd, "basso", ("telo",))
    EXT = [-1.2, 1.2, -1.0, YW]
    nota_var("tipo", f"drappo {Ld:.2f} × {Wd:.2f} m steso dal davanzale della finestra, con gli scuri aperti")
    nota_var("sostegno", "il davanzale di pietra della finestra murata")

else:                                                              # due pali e un filo teso: bandierine o festone
    Lf = R.misura("filo_lungo") * float(rg.uniform(0.7, 0.9)); Hp = float(rg.uniform(2.5, 3.1)); rp = 0.022
    for k, sx in enumerate((-1, 1)):
        x = sx * Lf / 2; nm = f"asta_{k + 1}"
        asta(nm, (x, 0.0, -0.05), (x + float(rg.normal(0, 0.015)), float(rg.normal(0, 0.015)), Hp), rp)
        impronta_pav(f"impronta_{nm}", x, 0.0, rp + 0.01, rp + 0.01, nm)
        for j in range(4):
            a = math.pi / 2 * j + float(rg.normal(0, 0.3)); rs = float(rg.uniform(0.045, 0.07)); cx, cy = x + (rp + rs * 0.55) * math.cos(a), (rp + rs * 0.55) * math.sin(a)
            sn = f"sasso_{k + 1}_{j + 1}"; sasso(sn, (cx, cy, rs * 0.3), rs, int(rg.integers(1, 9999))); unisci(sn, nm); impronta_pav(f"impronta_{sn}", cx, cy, rs * 1.1, rs, sn)
    abbassa = float(rg.uniform(0.05, 0.08)) if TIPO == "bandierine_a_filo" else float(rg.uniform(0.12, 0.18))
    xs = np.linspace(-Lf / 2 + rp, Lf / 2 - rp, 240); zc = Hp - 0.12 - abbassa * Lf * (1 - (2 * xs / Lf) ** 2)
    filo = np.c_[xs, np.zeros_like(xs), zc]; rf = 0.004 if TIPO == "bandierine_a_filo" else 0.007
    fb = tubo(filo, rf, 8, torsione=8); sost_add(fb)
    pezzo("filo", fb, 0.002, 2, smusso=0.0, spigoli=0.0, materia="tessuto", colore=TIN["ste_corda"], foglio=0.00001,
          extra=lambda P, N, c: mixv(mescola(c, np.ones(len(P)), TIN["ste_corda"], 0.9), smooth(0.5, 1.0, np.abs(np.sin(P[:, 0] * 700 + np.arctan2(P[:, 2] - zc.mean(), P[:, 1]) * 2))), TIN["ste_corda"] * 0.7, 0.35))
    for k, sx in enumerate((-1, 1)):                               # il filo annodato al palo: tre giri stretti
        x = sx * Lf / 2; z = Hp - 0.12
        giri = np.array([[x + (rp + 0.004) * math.cos(t), (rp + 0.004) * math.sin(t), z - 0.004 * t / (2 * math.pi)] for t in np.linspace(0, 6 * math.pi, 180)])
        nm = f"nodo_{k + 1}"; pezzo(nm, tubo(giri, rf * 0.9, 6), 0.0015, 2, smusso=0.0, spigoli=0.0, materia="tessuto", colore=TIN["ste_corda"], foglio=0.00001)
        unisci(nm, f"asta_{k + 1}", "filo")
    EXT = [-Lf / 2 - 0.5, Lf / 2 + 0.5, -0.8, 0.8]
    if TIPO == "bandierine_a_filo":
        wb, hb = float(rg.uniform(0.2, 0.26)), float(rg.uniform(0.28, 0.36)); passo = wb + float(rg.uniform(0.06, 0.12))
        nb = int((Lf - 0.3) / passo); cols = [(C_S1, C_S2, C_MET), (C_MET, C_S1, C_S2), (C_S2, C_S1, C_MET)]
        tri = ORLO == "a_punte"
        for k in range(nb):
            xc = -Lf / 2 + 0.15 + passo * (k + 0.5); zr = float(np.interp(xc, xs, zc)); dz = float(np.interp(xc + 0.01, xs, zc) - zr) / 0.01
            def P0f(U, V, xc=xc, zr=zr, dz=dz): x_ = xc + U - wb / 2; return np.stack([x_, np.full(U.shape, -rf * 0.4), zr + dz * (x_ - xc) - rf * 0.2 - (hb - V)], -1)   # la guaina ripiegata sul filo
            forma_b = (lambda U, V: np.ones((U.shape[0] - 1, U.shape[1] - 1), bool)) if not tri else \
                (lambda U, V: np.abs((U[:-1, :-1] + U[1:, 1:]) / 2 - wb / 2) < (wb / 2) * (((V[:-1, :-1] + V[1:, 1:]) / 2) / hb) + 0.004)
            cella_ = max(0.012, max(wb, hb) / 70)
            telo(f"bandierina_{k + 1}", wb, hb, P0f, lambda U, V: V > hb - cella_ * 0.6, (VENTO_G[0] * 0.2, -abs(VENTO_G[0]) * 0.5), ("filo",), forma_b,
                 colori=cols[k % 3], onde=VF * 0.3, seme=int(rg.integers(1, 9999)), pieghe=(0.004, wb * 0.6, 0.0))
        nota_var("tipo", f"{nb} bandierine " + ("a triangolo" if tri else "quadre") + f" su un filo di {Lf:.1f} m fra due pali")
        if not tri: nota_var("orlo", "bandierine quadre a orlo dritto")
    else:                                                          # festone: fronde e fiori legati attorno al filo
        foglie, fiori = [], []; rr_ = np.random.default_rng(int(rg.integers(1, 9999))); Ltot = np.r_[0, np.cumsum(np.linalg.norm(np.diff(filo, axis=0), axis=1))]
        secca = STATO == "sbiadito" or SBIAD > 0.4
        s_ = 0.0; tipo_f = rr_.choice(["alloro", "bosso", "edera"])
        while s_ < Ltot[-1] - 0.05:
            p = np.array([np.interp(s_, Ltot, filo[:, i]) for i in range(3)]); tg = np.array([np.interp(s_ + 0.01, Ltot, filo[:, i]) for i in range(3)]) - p; tg /= np.linalg.norm(tg)
            a0 = np.cross(tg, [0, 1.0, 0]); a0 /= np.linalg.norm(a0); b0 = np.cross(tg, a0)
            for q in range(4):
                th = rr_.uniform(0, 2 * math.pi); n_ = math.cos(th) * a0 + math.sin(th) * b0
                lf = {"alloro": rr_.uniform(0.05, 0.08), "bosso": rr_.uniform(0.018, 0.028), "edera": rr_.uniform(0.035, 0.05)}[tipo_f]
                wl = lf * {"alloro": 0.3, "bosso": 0.55, "edera": 0.9}[tipo_f]
                dl = n_ * 0.75 + tg * 0.55 + rr_.normal(0, 0.15, 3); dl /= np.linalg.norm(dl); sl = np.cross(dl, n_); sl /= np.linalg.norm(sl) + 1e-9
                base = p + n_ * (rf * 0.6)
                tt = np.linspace(0, 1, 7); larg = wl / 2 * np.sin(np.pi * tt) ** (0.8 if tipo_f != "edera" else 0.5) * (1 - 0.3 * tt)
                if tipo_f == "edera": larg = larg * (1 + 0.35 * np.cos(tt * 3 * np.pi) * (tt > 0.2))
                curva = -0.12 * lf * tt ** 2
                cen = base[None, :] + dl[None, :] * (lf * tt)[:, None] + n_[None, :] * curva[:, None]
                lb = bmesh.new(); vs = []
                for i in range(7):
                    vs.append((lb.verts.new(tuple(cen[i] - sl * larg[i])), lb.verts.new(tuple(cen[i] + n_ * 0.0015 * np.sin(np.pi * tt[i]))), lb.verts.new(tuple(cen[i] + sl * larg[i]))))
                for i in range(6):
                    for j in range(2): lb.faces.new((vs[i][j], vs[i + 1][j], vs[i + 1][j + 1], vs[i][j + 1]))
                foglie.append(lb)
            if rr_.random() < 0.12 and not secca:                       # fiore: cinque petali tondi e il bottone
                n_ = math.cos(rr_.uniform(0, 6.3)) * a0 * 0.4 - (np.array([0, 1.0, 0]) if True else 0); n_ /= np.linalg.norm(n_)
                rf_ = rr_.uniform(0.014, 0.022); cc = p + n_ * (rf + 0.012); e1 = np.cross(n_, tg); e1 /= np.linalg.norm(e1); e2 = np.cross(n_, e1)
                fb_ = bmesh.new(); ctr = fb_.verts.new(tuple(cc + n_ * 0.004)); ring = []
                for i in range(30):
                    a = 2 * math.pi * i / 30; rr2 = rf_ * (0.55 + 0.45 * abs(math.cos(2.5 * a)))
                    ring.append(fb_.verts.new(tuple(cc + rr2 * (math.cos(a) * e1 + math.sin(a) * e2) - n_ * 0.003 * (rr2 / rf_))))
                for i in range(30): fb_.faces.new((ctr, ring[i], ring[(i + 1) % 30]))
                fiori.append((fb_, rr_.choice(["ste_fiore_rosso", "ste_fiore_giallo", "ste_fiore_bianco"])))
            s_ += 0.012 if tipo_f != "bosso" else 0.008
        fr_col = TIN["ste_fronda_secca"] if secca else TIN["ste_fronda"]
        def colf(P, N, c):
            c = mescola(c, np.ones(len(P)), fr_col, 0.92); c = mixv(c, smooth(-0.4, 0.8, legno.celle(P, 0.05, 311)), scuro(fr_col, 0.7), 0.45)
            return mixv(c, smooth(0.4, 1.2, rumore(P, 40, 6, 312)), np.minimum(fr_col * 1.35, 1), 0.3)
        pezzo("fronde", unisci_bm(foglie), 0.002, 2, smusso=0.0, spigoli=0.0, materia="tessuto", colore=fr_col, foglio=0.0007, extra=colf); unisci("fronde", "filo")
        if fiori:
            for nmc in set(n for _, n in fiori):
                bms = [b for b, n in fiori if n == nmc]; nm = "fiori_" + nmc.split("_")[-1]
                pezzo(nm, unisci_bm(bms), 0.002, 2, smusso=0.0, spigoli=0.0, materia="tessuto", colore=TIN[nmc], foglio=0.0008,
                      extra=lambda P, N, c, k=nmc: mixv(mescola(c, np.ones(len(P)), TIN[k], 0.9), smooth(0.6, 1.2, rumore(P, 60, 6, 313)), scuro(TIN[k], 0.75), 0.4))
                unisci(nm, "fronde")
        nota_var("tipo", f"festone di {tipo_f} lungo {Lf:.1f} m" + (", fronde seccate" if secca else f", con {len(fiori)} fiori"))
        if secca: nota_var("stato", "le fronde seccano al sole: verde spento e giallo")


# ---------------------------------------------------------------- pavimento (terra battuta con l'erba) e muro (se c'è)
def colore_pav(P, N, c):
    c = mescola(c, np.ones(len(P)), TER_B[0], 0.9); c = mescola(c, smooth(0.3, 0.8, rumore(P * [1, 1, 0], 3, 6, 99)), TER_B[2], 0.5)
    c = mescola(c, smooth(0.1, 0.8, legno.celle(P, 0.35, 98)), TIN.get("muschio", TER_B[1]) * 0.8, 0.35)
    return mescola(c, smooth(0.25, 0.9, rumore(P * [1, 1, 0], 5, 6, 100)) * smooth(-0.2, 0.7, legno.celle(P, 0.14, 97)), TIN["paglia"], 0.2)   # velo d'erba secca, non puntini
def griglia_pts(P):
    bm = bmesh.new(); ni, nj = P.shape[:2]
    Vv = [[bm.verts.new(tuple(map(float, P[i, j]))) for j in range(nj)] for i in range(ni)]
    for i in range(ni - 1):
        for j in range(nj - 1): bm.faces.new((Vv[i][j], Vv[i + 1][j], Vv[i + 1][j + 1], Vv[i][j + 1]))
    bm.normal_update(); return bm
def su(bm):
    if next(iter(bm.faces)).normal[2] < 0:
        for f in bm.faces: f.normal_flip()
    return bm
x0, x1, y0, y1 = EXT[0], EXT[1], EXT[2], (YW if MURO else EXT[3])
passo_g = 0.04
xs_g = np.unique(np.r_[np.arange(x0, x1, passo_g), x1]); ys_g = np.unique(np.r_[np.arange(y0, y1, passo_g), y1])
X_, Y_ = np.meshgrid(xs_g, ys_g, indexing="ij"); bm = su(griglia_pts(np.stack([X_, Y_, np.full_like(X_, -0.012)], -1)))
pezzo("pavimento", bm, 0.004, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TER_B[0], foglio=0.012, extra=colore_pav)
for nome, a0, a1, b0, b1 in IMPR_P:
    xs_ = np.arange(a0, a1 + 1e-6, 0.0034); ys_ = np.arange(b0, b1 + 1e-6, 0.0034); X2, Y2 = np.meshgrid(xs_, ys_, indexing="ij")
    pezzo(nome, su(griglia_pts(np.stack([X2, Y2, np.full_like(X2, 0.0008)], -1))), 0.004, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TER_B[0], foglio=0.0006, extra=colore_pav)
if MURO:
    ALTO_M = 3.4 if TIPO != "drappo_alla_finestra" else max(3.2, FINESTRA[3] + 0.6)
    zs_g = np.unique(np.r_[np.arange(0.0, ALTO_M, passo_g), ALTO_M, [z for r in IMPR_M for z in np.arange(r[3], r[4] + 1e-6, 0.0068)]])
    X_, Z_ = np.meshgrid(xs_g, zs_g, indexing="ij")
    bm = griglia_pts(np.stack([X_, np.full_like(X_, YW + 0.012), Z_], -1))
    if next(iter(bm.faces)).normal[1] > 0:
        for f in bm.faces: f.normal_flip()
    if FINESTRA:                                                   # il buco della finestra
        fx0, fx1, fz0, fz1 = FINESTRA
        via = [f for f in bm.faces if fx0 + 0.01 < f.calc_center_median()[0] < fx1 - 0.01 and fz0 + 0.01 < f.calc_center_median()[2] < fz1 - 0.01]
        bmesh.ops.delete(bm, geom=via, context="FACES")
    def colm(P, N, c):
        c = mescola(c, np.ones(len(P)), TIN["intonaco"], 0.95); c = mescola(c, smooth(-0.5, 1.0, legno.celle(np.c_[P[:, 0], P[:, 2], P[:, 0] * 0], 0.7, 104, ottave=3)) * 0.6, TIN["intonaco_scuro"], 0.35)   # toni larghi e sfumati dell'intonaco
        c = mescola(c, smooth(0.3, 0.0, P[:, 2]) * 0.6, TIN["fango"], 0.6)                     # schizzi di fango al piede
        dil = smooth(0.35, 0.0, P[:, 2]) + 0.6 * smooth(0.55, 0.95, rumore(P, 1.2, 6, 106)) * smooth(0.2, 1.0, rumore(P * [1, 1, 0.25], 6, 6, 107))
        return mescola(c, np.clip(dil, 0, 1), TIN["intonaco_scuro"] * 0.85, 0.25)            # colature d'acqua morbide, non chiazze
    pezzo("muro", bm, 0.004, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["intonaco"], foglio=0.012, extra=colm)
    unisci("muro", "pavimento")
    for nome, a0, a1, z0, z1 in IMPR_M:
        xs_ = np.arange(a0, a1 + 1e-6, 0.0034); zs_ = np.arange(z0, z1 + 1e-6, 0.0034); X2, Z2 = np.meshgrid(xs_, zs_, indexing="ij")
        bm = griglia_pts(np.stack([X2, np.full_like(X2, YW - 0.0008), Z2], -1))
        if next(iter(bm.faces)).normal[1] > 0:
            for f in bm.faces: f.normal_flip()
        pezzo(nome, bm, 0.004, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["intonaco"], foglio=0.0006, extra=colm)

