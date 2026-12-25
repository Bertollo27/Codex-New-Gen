# Forma del FORNO COMUNE del villaggio (forno banale: uno per villaggio, del signore o della comunità).
# Struttura minima: basamento, piano di cottura, cupola cava con la bocca davanti (arco), sfiato per il fumo.
# Tutto il resto viene dalla scheda delle variabili (ricerca-reale/schede-variabili/forno_comune.json, mappata in
# regole/forno_comune.json): tipo (isolato, sotto tettoia, casetta del forno), cupola (argilla, pietra, mattoni), basamento,
# copertura, attrezzi a portata, bocca, luogo, vicini, superficie. La bocca guarda verso -Y; i lati sono quelli del forno
# visto da chi inforna (sinistra = -X). Il fuoco e il fumo sono effetti: qui restano cenere e fuliggine.
# Danni dal reale (letteratura di conservazione, foto non raggiungibili dal container: registro-limiti):
# - argilla cotta e raffreddata a ogni cotta: crepe lunghe che partono dall'arco della bocca e salgono, rete fine in cima;
# - intonaco che si stacca a scaglie: si vede sotto la muratura vera, con un orlo vivo più chiaro (Historic England,
#   «Earth and clay plasters»); i frammenti restano al piede;
# - terra battuta: il piede si consuma per gli schizzi della pioggia (sottosquadro), i corsi di battitura si leggono;
# - scandole: una scandola caduta lascia vedere quella del corso sotto, meno scura; la paglia si assottiglia alla gronda.
import bpy, bmesh, math, json, os
import numpy as np
from mathutils import Vector
from scipy.spatial import cKDTree
from legno import *
import legno
from regole import CARTELLA_REGOLE

def _matd(nome): return json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", nome + ".json"), encoding="utf-8"))
def _mat(nome): return {k: lin(v) for k, v in _matd(nome)["colori"].items()}
FER = _mat("metallo-ferro_battuto"); TIN = _mat("tinte-contenuti_e_segni"); VER = _mat("verghe-nocciolo")

FORNO = R.scheda("forno") or "forno_a_cupola_isolato"; CUP = R.scheda("cupola") or "argilla_su_centina"
BAS = R.scheda("basamento") or "muretto_di_pietra"; TET = R.scheda("tetto_forno") or "nessuna"
APO = R.scheda("a_portata") or "niente"; BOC = R.scheda("bocca_forno") or "aperta"; LUO = R.scheda("luogo_forno") or "piazza"
VIC = R.scheda("accanto_forno") or "niente"; SUP = R.scheda("superficie_forno") or "argilla_crepata"
_var = R.registro.get("variabili", {})
def non_si_applica(g, perche):
    # il valore scelto resta in «scelto»: la prova di copertura non lo conta fra quelli costruiti
    if g in _var: _var[g].update(scelto=_var[g].get("valore"), valore="non_si_applica", stato=f"non si applica: {perche}")
RR = R.caso("forno_comune")
LUS = float(getattr(R, "lusso", None) if getattr(R, "lusso", None) is not None else 0.25)

# ---------------------------------------------------------------- coerenze che la scelta del master può aver scavalcato
if FORNO == "forno_a_cupola_isolato" and TET != "nessuna": non_si_applica("tetto_forno", "il forno isolato sta all'aperto"); TET = "nessuna"
if FORNO != "forno_a_cupola_isolato" and TET == "nessuna":
    non_si_applica("tetto_forno", "tettoia e casetta hanno sempre un tetto"); TET = "tettoia_di_scandole" if RR.random() < 0.5 else "tettoia_di_paglia"
if SUP == "argilla_crepata" and CUP != "argilla_su_centina": non_si_applica("superficie_forno", "le crepe dell'argilla vogliono una cupola d'argilla"); SUP = "pietra_annerita"
if SUP == "pietra_annerita" and CUP == "argilla_su_centina": non_si_applica("superficie_forno", "la cupola d'argilla non mostra pietra"); SUP = "argilla_crepata"
if FORNO == "casetta_del_forno" and VIC == "panca": pass          # la panca sta fuori, contro il muro della casetta

# ---------------------------------------------------------------- misure
DC = R.misura("diametro_camera"); HC = R.misura("altezza_cupola"); HB = R.misura("altezza_bocca"); WB = R.misura("larghezza_bocca")
HP = R.misura("altezza_piano_cottura"); SP = R.misura("spessore_cupola"); SI = R.misura("spessore_intonaco")
HC = max(HC, DC * 0.42 + SP * 0.6)                       # la camera non si schiaccia sotto un terzo del diametro
RI = DC / 2; RO = RI + SP; HI = HC - SP * 0.9
HB = min(HB, HI * 0.62); WB = min(WB, DC * 0.4)
ROZZO = LUS < 0.2
difetto("forno", f"{FORNO.replace('_', ' ')}: camera Ø {DC:.2f} m, cupola alta {HC:.2f} m sul piano a {HP:.2f} m, bocca {WB:.2f}×{HB:.2f} m", "tipo e misure dalla scheda delle variabili")

# pietra e mattoni del forno: tinte dalle schede dei materiali
PIETRA = ["pietra-calcare-arenaria", "pietra-arenaria-bruna", "pietra-calcare-chiaro", "pietra-granito"][int(RR.integers(0, 4))]
_pd = _matd(PIETRA); PIE = [lin(t) for t in _pd["tinte"]]; MALTA = lin(_pd.get("malta", (0.62, 0.58, 0.51)))
_md = _matd("terracotta-mattone"); MAT_ = [lin(t) for t in _md["tinte"]]; MALTA_M = lin(_md.get("malta", (0.63, 0.59, 0.52)))
_td = _matd("terra-battuta-bruna" if RR.random() < 0.6 else "terra-battuta-chiara"); TERRA = [lin(t) for t in _td["tinte"]]
ARG = TIN["argilla"]; ARG_C = TIN["argilla_cotta"]

# ---------------------------------------------------------------- costruttori (come nella bancarella: ogni forma è a sé)
def rot_z(a): c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
def rot_x(a): c, s = math.cos(a), math.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def muovi(bm, M=None, T_=(0, 0, 0)):
    M = np.eye(3) if M is None else np.asarray(M, float); T_ = np.asarray(T_, float)
    for v in bm.verts: v.co = Vector(tuple(M @ np.array(v.co) + T_))
    bm.normal_update(); return bm
def scatola(x0, x1, y0, y1, z0, z1): return prisma([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1)
def prisma_xz(pts, y0, y1):
    """Prisma da un poligono nel piano XZ, esteso lungo Y fra y0 e y1."""
    bm = prisma([(x, z) for x, z in pts], y0, y1)
    for v in bm.verts: x, a, b = v.co; v.co = Vector((x, b, a))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm

def sezioni(cent, lat, su, larghi, alti, tondo=False, n_t=10):
    bm = bmesh.new(); an = []
    for p, l, u, w, h in zip(cent, lat, su, larghi, alti):
        if tondo: pts = [p + l * w / 2 * math.cos(a) + u * h / 2 * math.sin(a) for a in np.linspace(0, 2 * math.pi, n_t, endpoint=False)]
        else: pts = [p + l * w / 2 * a + u * h / 2 * b for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        an.append([bm.verts.new(tuple(q)) for q in pts])
    k = len(an[0])
    for A, B in zip(an, an[1:]):
        for i in range(k): bm.faces.new((A[i], A[(i + 1) % k], B[(i + 1) % k], B[i]))
    bm.faces.new(an[0][::-1]); bm.faces.new(an[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm

def asta(pts, w0, h0, w1=None, h1=None, tondo=False, su=(0, 0, 1), passo=0.05, n_t=10):
    P = np.asarray(pts, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    n = max(2, int(s[-1] / passo) + 1); ss = np.linspace(0, s[-1], n)
    C = np.c_[[np.interp(ss, s, P[:, i]) for i in range(3)]].T
    tg = np.gradient(C, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None]
    up = np.asarray(su, float); lat = np.cross(up, tg)
    bad = np.linalg.norm(lat, axis=1) < 1e-6
    if bad.any(): lat[bad] = np.cross([1.0, 0, 0], tg[bad])
    bad = np.linalg.norm(lat, axis=1) < 1e-6
    if bad.any(): lat[bad] = np.cross([0, 1.0, 0], tg[bad])
    lat /= np.linalg.norm(lat, axis=1)[:, None]; uu = np.cross(tg, lat)
    t = ss / s[-1]; w1 = w0 if w1 is None else w1; h1 = h0 if h1 is None else h1
    return sezioni(C, lat, uu, w0 + (w1 - w0) * t, h0 + (h1 - h0) * t, tondo=tondo, n_t=n_t)

def tubo(pts, r, giri=8):
    pts = np.asarray(pts, float); tg = np.gradient(pts, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None]
    up = np.array([0.0, 0.0, 1.0]); bm = bmesh.new(); an = []
    rr_ = np.broadcast_to(np.asarray(r, float), (len(pts),))
    for p, t, r_ in zip(pts, tg, rr_):
        a = np.cross(t, up if abs(t[2]) < 0.9 else np.array([1.0, 0, 0])); a /= np.linalg.norm(a); b = np.cross(t, a)
        an.append([bm.verts.new(tuple(p + r_ * (math.cos(f) * a + math.sin(f) * b))) for f in np.linspace(0, 2 * math.pi, giri, endpoint=False)])
    for i in range(len(an) - 1):
        for j in range(giri): bm.faces.new((an[i][j], an[i][(j + 1) % giri], an[i + 1][(j + 1) % giri], an[i + 1][j]))
    bm.faces.new(an[0][::-1]); bm.faces.new(an[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm

def griglia(xs, ys, fz, fxy=None):
    U, V_ = np.meshgrid(xs, ys, indexing="ij"); X, Y = (U, V_) if fxy is None else fxy(U, V_); Z = fz(X, Y) if fxy is None else fz(U, V_); bm = bmesh.new()
    VV = [[bm.verts.new((float(X[i, j]), float(Y[i, j]), float(Z[i, j]))) for j in range(len(ys))] for i in range(len(xs))]
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1): bm.faces.new((VV[i][j], VV[i + 1][j], VV[i + 1][j + 1], VV[i][j + 1]))
    bm.normal_update(); return bm

def sfera(c, r, sq=(1, 1, 1), sud=2):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sud, radius=r)
    for v in bm.verts: v.co = Vector(tuple(np.array(v.co) * np.asarray(sq) + np.asarray(c)))
    return bm

def fondi(bms):
    out = bmesh.new()
    for b in bms:
        me = bpy.data.meshes.new("_t"); b.to_mesh(me); b.free(); out.from_mesh(me); bpy.data.meshes.remove(me)
    return out

def rivolta(profilo, lati=72):
    """Solido di rotazione da un profilo CHIUSO (r, z): anelli collegati anche dall'ultimo al primo (corone, gusci cavi)."""
    bm = bmesh.new(); an = []
    for (r, z) in profilo:
        an.append([bm.verts.new((r * math.cos(2 * math.pi * k / lati), r * math.sin(2 * math.pi * k / lati), z)) for k in range(lati)])
    n = len(an)
    for i in range(n):
        A, B = an[i], an[(i + 1) % n]
        for k in range(lati): bm.faces.new((A[k], A[(k + 1) % lati], B[(k + 1) % lati], B[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm

def sottrai(bm, tagli):
    """Differenza booleana esatta: bm meno ciascun taglio (bmesh), torna un bmesh."""
    def ogg(b, nome):
        me = bpy.data.meshes.new(nome); b.to_mesh(me); b.free()
        o = bpy.data.objects.new(nome, me); bpy.context.scene.collection.objects.link(o); return o
    base = ogg(bm, "_base")
    for k, t in enumerate(tagli):
        c = ogg(t, f"_taglio{k}")
        b = base.modifiers.new("taglio", "BOOLEAN"); b.operation = "DIFFERENCE"; b.object = c; b.solver = "EXACT"; legno.applica(base)
        bpy.data.objects.remove(c)
    out = bmesh.new(); out.from_mesh(base.data); bpy.data.objects.remove(base); return out

CONS = R.segno("soglia_consumata"); MUSCHIO = R.segno("muschio_tetto")
def legno_(nome, bm, asse, extra=None, vox=0.005, posa=None, smusso=0.003, spig=0.0018, locale=None):
    pezzo(nome, bm, vox, asse, smusso=smusso, spigoli=spig * (1.5 if ROZZO else 1), extra=extra, posa=posa, locale=locale); return nome
def ferro(nome, bm, vox=0.002, extra=None):
    def _t(P, N, c):
        c = mescola(c, smooth(0.2, 0.8, rumore(P, 25, 3, 5)), FER["ruggine"], 0.5)
        return extra(P, N, c) if extra else c
    pezzo(nome, bm, vox, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=FER["base"], extra=_t); return nome
def oggetto(nome, bm, colore, vox=0.004, extra=None, foglio=None, locale=None, smusso=0.0):
    pezzo(nome, bm, vox, 2, smusso=smusso, spigoli=0.0, materia="oggetto", colore=colore, extra=extra, foglio=foglio, locale=locale); return nome
def palo_scorza(P, N, c):
    return mescola(c, smooth(0.55, 0.75, rumore(P * [1, 1, 0.25], 9, 4, 41)), TIN["corteccia"], 0.85) if ROZZO else c
def h01(*a):
    """Numero fisso in [0,1) da interi (stesso pezzo, stesso seme): per la tinta di una pietra o di un mattone."""
    a = np.asarray(a[0], float) * 12.9898 + (np.asarray(a[1], float) * 78.233 if len(a) > 1 else 0) + SEME_P * 0.618
    return np.sin(a) * 43758.5453 % 1

# ---------------------------------------------------------------- muratura: corsi di pietre o di mattoni in coordinate (u, v)
def corsi(u, v, tipo, seme):
    """Per ogni punto (u lungo il corso, v in altezza, metri): distanza dal giunto più vicino, chiave della pietra,
    distanza normalizzata dal centro della pietra. Pietre: corsi da 11-20 cm, lunghe 18-45 cm; mattoni: 6,5 × 25 cm sfalsati."""
    rg = np.random.default_rng(seme)
    if tipo == "mattoni": hs = np.full(160, 0.075)
    else: hs = rg.uniform(0.11, 0.2, 120)
    b = np.r_[0.0, np.cumsum(hs)] - (1.0 if tipo == "mattoni" else 6.0)
    k = np.clip(np.searchsorted(b, v) - 1, 0, len(hs) - 1)
    dv = np.minimum(v - b[k], b[k + 1] - v); hv = hs[k]
    du = np.zeros_like(u); key = np.zeros_like(u); cu = np.zeros_like(u)
    for kk in np.unique(k):
        m = k == kk
        if tipo == "mattoni": L_ = np.full(200, 0.265); off = 0.1325 * (kk % 2)
        else: L_ = rg.uniform(0.18, 0.45, 200) if (kk % 3) else rg.uniform(0.25, 0.6, 200); off = float(rg.uniform(0, 0.3))
        o = np.r_[0.0, np.cumsum(L_)] - 20.0 - off
        j = np.clip(np.searchsorted(o, u[m]) - 1, 0, len(L_) - 1)
        du[m] = np.minimum(u[m] - o[j], o[j + 1] - u[m]); key[m] = kk * 1000 + j
        cu[m] = np.abs((u[m] - (o[j] + o[j + 1]) / 2) / (L_[j] / 2))
    cv = np.abs((v - (b[k] + b[k + 1]) / 2) / (hv / 2))
    return np.minimum(du, dv), key, np.maximum(cu, cv)

def rilievo_muratura(u, v, tipo, seme, P):
    """Scostamento lungo la normale: giunti incassati, facce delle pietre bombate e scabre, mattoni piatti con lo smusso."""
    g, key, cc = corsi(u, v, tipo, seme)
    if tipo == "mattoni":
        jw, jd = 0.006, 0.009
        d = -jd * (1 - smooth(jw, jw + 0.006, g)) + 0.0015 * rumore(P, 40, 3, seme + 1)
    else:
        jw, jd = 0.008, 0.022
        bomba = 0.012 * (1 - np.clip(cc, 0, 1) ** 2) * (0.6 + 0.8 * h01(key, 3))
        d = -jd * (1 - smooth(jw, jw + 0.035, g)) + bomba * smooth(jw, jw + 0.035, g) + 0.004 * rumore(P, 22, 4, seme + 2)
    return d, g, key, jw

def colore_muratura(c, g, key, jw, tipo, P):
    if tipo == "mattoni":
        tin = MAT_; mal = MALTA_M
    else: tin = PIE; mal = MALTA
    idx = (h01(key, 7) * len(tin)).astype(int) % len(tin)
    col = np.asarray(tin)[idx]
    c = col * (0.8 + 0.4 * h01(key, 11))[:, None]
    c = mescola(c, smooth(0.5, 0.9, rumore(P, 9, 3, 77)), np.asarray(tin).mean(0) * 0.7, 0.3)
    c = mescola(c, 1 - smooth(jw * 0.6, jw + 0.004, g), mal, 0.9)
    return mescola(c, 1 - smooth(jw * 0.2, jw * 0.7, g), mal * 0.55, 0.7)        # fondo del giunto in ombra

# ---------------------------------------------------------------- suolo: piazza (ciottoli), margine (terra ed erba), cortile (lastre)
def quota(X, Y):
    X = np.asarray(X, float); Y = np.asarray(Y, float)
    z = 0.006 * np.sin(X * 1.1 + 0.5) * np.cos(Y * 1.7 + 1.1)
    if LUO == "piazza":
        u, v = X / 0.11, Y / 0.11; iu = np.floor(u); iv = np.floor(v + 0.5 * (iu % 2)); fu = u - iu - 0.5; fv = v + 0.5 * (iu % 2) - iv - 0.5
        cell = np.sin(iu * 12.9898 + iv * 78.233) * 43758.5453 % 1
        dd = np.hypot(fu * (0.85 + 0.3 * cell), fv * (1.15 - 0.3 * cell)) / (0.42 + 0.05 * cell)
        return z + (0.008 + 0.006 * cell) * np.sqrt(np.clip(1 - dd ** 2, 0, 1)) - 0.004 * (dd >= 1)
    if LUO == "cortile_del_signore":
        g = lastre(X, Y)[0]
        return z * 0.4 - 0.008 * (1 - smooth(0.004, 0.012, g)) + 0.002 * h01(lastre(X, Y)[1], 5)
    sh = X.shape; P = np.c_[X.ravel(), Y.ravel(), np.zeros(X.size)]
    return z + (0.012 * rumore(P, 1.2, 4, 301) + 0.004 * rumore(P, 6, 3, 302)).reshape(sh)
def lastre(X, Y):
    """Lastre squadrate del cortile: file larghe 45-70 cm lungo X, lunghezze 50-90 cm."""
    g, key, _ = corsi(np.asarray(X, float) * 1.0, np.asarray(Y, float) * 0.36 / 0.6 + 0.37, "pietre", 901)
    return g * 1.4, key
def zq(x, y): return float(np.ravel(quota(x, y))[0])
IMPRONTE = []
def impronta(nome, cx, cy, rx, ry, *parti):
    IMPRONTE.append((nome, cx - rx, cx + rx, cy - ry, cy + ry)); unisci(nome, "suolo")
    for p in parti: unisci(p, nome)
    return nome

# ---------------------------------------------------------------- pianta: basamento, eventuale casetta, tettoia
XB0, XB1 = -RO - 0.15, RO + 0.15                     # basamento: cupola al centro, piano di lavoro davanti alla bocca
YB0, YB1 = -RO - 0.48, RO + 0.15
YC0 = -RO - 0.06; YC1 = -RI - 0.035                  # collo della bocca (muro di facciata del forno)
WC = WB + 0.75; ZS_ARCO = HP + HB * 0.45; FRECCIA = HB * 0.55
RARCO = ((WB / 2) ** 2 + FRECCIA ** 2) / (2 * FRECCIA); ZC_ARCO = HP + HB - RARCO
HCOL = HB + 0.38 + (0.08 if CUP == "mattoni" else 0.0)
EXT = [XB0 - 1.3, XB1 + 1.3, YB0 - 1.6, YB1 + 1.0]
def estendi(x0, x1, y0, y1): EXT[0] = min(EXT[0], x0); EXT[1] = max(EXT[1], x1); EXT[2] = min(EXT[2], y0); EXT[3] = max(EXT[3], y1)

def bocca_poligono(allarga=0.0, giu=0.012):
    a0 = math.atan2(ZS_ARCO - ZC_ARCO, WB / 2)
    arco = [((RARCO + allarga) * math.cos(t), ZC_ARCO + (RARCO + allarga) * math.sin(t)) for t in np.linspace(a0, math.pi - a0, 28)]
    return [(-WB / 2 - allarga, HP - giu), (WB / 2 + allarga, HP - giu)] + arco[::1][:0] + [(WB / 2 + allarga, ZS_ARCO)] + arco + [(-WB / 2 - allarga, ZS_ARCO)]

# ---------------------------------------------------------------- basamento
FULIGGINE = R.segno("fuliggine"); CREPE = R.segno("crepe_argilla") if SUP == "argilla_crepata" else None
CADUTO = R.segno("intonaco_caduto") if SUP == "intonaco" else None; CENERE = R.segno("cenere_davanti")
ERBA = R.segno("erba_al_piede") if LUO == "margine" else None
ZCROWN = HP + HB
def fumo(P, N):
    """Fuliggine dal fumo che esce dalla bocca: ventaglio che sale e si allarga, più nero vicino all'arco (coerenza «fuliggine»)."""
    if not FULIGGINE: return np.zeros(len(P))
    dz = P[:, 2] - (ZCROWN - 0.06); w = WB * 0.42 + 0.38 * np.clip(dz, 0, None)
    m = (dz > 0) * smooth(w, w * 0.45, np.abs(P[:, 0])) * smooth(1.5, 0.0, dz) * (P[:, 1] < -RI * 0.2)
    m = m * (0.75 + 0.25 * smooth(-0.6, 0.6, rumore(P, 7, 3, 401)))
    dentro = (np.abs(P[:, 0]) < WB / 2 + 0.02) & (P[:, 2] < ZCROWN + 0.02) & (P[:, 2] > HP + 0.01) & (P[:, 1] > YC0 - 0.02) & (P[:, 1] < -RI * 0.3)
    return np.clip(m * FULIGGINE + dentro * 1.0, 0, 1)

def vert_uv(P, N):
    """Coordinate (u, v) delle facce verticali di un parallelepipedo: u lungo la faccia, v in altezza (corsi continui sugli spigoli)."""
    ax = np.abs(N[:, 0]) > np.abs(N[:, 1])
    u = np.where(ax, P[:, 1] * np.sign(N[:, 0] + 1e-9) * -1 + 7.0 * np.sign(N[:, 0]), P[:, 0] * np.sign(N[:, 1] + 1e-9) + 3.0 * np.sign(N[:, 1]))
    return u, P[:, 2]

def bas_locale(P, N):
    lato = np.abs(N[:, 2]) < 0.6
    if BAS == "muretto_di_pietra":
        u, v = vert_uv(P, N); d, *_ = rilievo_muratura(u, v, "pietre", 511, P)
        P = P + (N * (d * lato)[:, None])
        su = N[:, 2] > 0.6               # lastre di coronamento: giunti sopra
        g, key, _ = corsi(P[:, 0], P[:, 1] + 3.0, "pietre", 512)
        P[:, 2] -= su * (0.012 * (1 - smooth(0.006, 0.02, g)))
        return P
    # terra battuta: corsi di battitura (gradini di 1-3 mm ogni 10-15 cm), piede consumato dagli schizzi, spigoli arrotondati
    z = P[:, 2]; lift = 0.0025 * np.sign(np.sin(z / 0.125 * math.pi)) * lato
    piede = 0.035 * smooth(0.35, 0.02, z - zq(0, 0)) * (0.6 + 0.4 * rumore(P, 5, 3, 513)) * lato
    P = P + N * (lift - piede + 0.004 * rumore(P, 12, 3, 514) * lato)[:, None]
    return P

def bas_colore(P, N, c):
    lato = np.abs(N[:, 2]) < 0.6
    if BAS == "muretto_di_pietra":
        u, v = vert_uv(P, N); d, g, key, jw = rilievo_muratura(u, v, "pietre", 511, P)
        c2 = colore_muratura(c, g, key, jw, "pietre", P)
        g2, key2, _ = corsi(P[:, 0], P[:, 1] + 3.0, "pietre", 512)
        c3 = colore_muratura(c, g2, key2, 0.006, "pietre", P)
        c = np.where(lato[:, None], c2, c3)
    else:
        band = (np.floor(P[:, 2] / 0.125) % 3) / 2
        c = np.asarray(TERRA)[0] * (0.92 + 0.12 * band)[:, None]
        c = mescola(c, smooth(0.55, 0.85, rumore(P, 30, 3, 515)), np.asarray(TERRA)[-1], 0.4)
        c = mescola(c, (rumore(P, 90, 2, 516) > 0.92).astype(float), PIE[0], 0.8)          # sassolini nella terra
    c = mescola(c, fumo(P, N) * 0.8, TIN["fuliggine"], 0.85)
    if CENERE:                            # cenere caduta dalla bocca giù per la faccia davanti
        m = smooth(WB * 0.8, WB * 0.3, np.abs(P[:, 0])) * (P[:, 1] < YB0 + 0.03) * smooth(HP - 0.5, HP, P[:, 2]) * (N[:, 1] < -0.6)
        c = mescola(c, m * smooth(-0.2, 0.6, rumore(P, 8, 3, 517)), TIN["cenere"], 0.6 * CENERE)
        c = mescola(c, (N[:, 2] > 0.6) * smooth(0.45, 0.0, np.abs(P[:, 1] - (YB0 + 0.2))) * smooth(WB, WB * 0.3, np.abs(P[:, 0])), TIN["cenere"], 0.55 * CENERE)
    if ERBA: c = mescola(c, smooth(0.25, 0.0, P[:, 2] - zq(0, 0)) * smooth(0.2, 0.7, rumore(P, 6, 3, 518)), TIN["muschio"], 0.5 * ERBA)
    return c

bm = scatola(XB0, XB1, YB0, YB1, zq(0, 0) - 0.1, HP)
oggetto("basamento", bm, PIE[0], vox=0.008, locale=bas_locale, extra=bas_colore)
unisci("basamento", "suolo")            # il basamento affonda 10 cm nel suolo
difetto("basamento", "muretto di pietre a corsi con giunti incassati e lastre di coronamento" if BAS == "muretto_di_pietra" else
        "terra battuta a corsi, piede consumato dagli schizzi della pioggia", "basamento della scheda delle variabili")

# ---------------------------------------------------------------- cupola cava con la bocca
def profilo_cupola():
    est = [(RO * math.cos(a) * (1 + 0.035 * (1 - math.sin(a))), HP + HC * math.sin(a)) for a in np.linspace(0, math.pi / 2 - 0.02, 34)]
    est += [(0.004, HP + HC)]
    inn = [(0.004, HP + HI)] + [(RI * math.cos(a), HP + HI * math.sin(a)) for a in np.linspace(math.pi / 2 - 0.02, 0, 30)]
    return est + inn
tunnel = prisma_xz(bocca_poligono(), YC0 - 0.4, -RI * 0.2)
cup_bm = sottrai(rivolta(profilo_cupola(), 96), [tunnel])

def esterno(P, N):
    """Vertici della faccia esterna della cupola (non la camera, non il passaggio della bocca)."""
    e = (P[:, 0] ** 2 + P[:, 1] ** 2) / RO ** 2 + ((P[:, 2] - HP) / HC) ** 2
    rad = (N[:, 0] * P[:, 0] + N[:, 1] * P[:, 1]) / (np.hypot(P[:, 0], P[:, 1]) + 1e-6) * 0.7 + N[:, 2] * 0.3
    tun = (np.abs(P[:, 0]) < WB / 2 + 0.01) & (P[:, 1] < 0) & (P[:, 2] < ZCROWN + 0.01)
    return (e > ((RO - SP * 0.45) / RO) ** 2) & (rad > 0.2) & ~tun
def cup_uv(P):
    rxy = np.hypot(P[:, 0], P[:, 1]); th = np.arctan2(P[:, 1], P[:, 0])
    a = np.arctan2((P[:, 2] - HP) / HC, rxy / RO); s = a * (RO + HC) / 2
    return th * np.maximum(rxy, 0.05), s

# crepe dell'argilla: poche crepe lunghe dall'arco della bocca verso l'alto e dalla base, rete fine in cima
CREPE_PTS = None
if CREPE:
    rg = np.random.default_rng(SEME_P + 77); pts = []; wid = []
    partenze = [(-math.pi / 2 + rg.uniform(-0.25, 0.25), math.asin(min(0.95, (ZCROWN - HP + 0.05) / HC))) for _ in range(int(2 + 3 * CREPE))]
    partenze += [(rg.uniform(-math.pi, math.pi), rg.uniform(0.02, 0.15)) for _ in range(int(2 + 4 * CREPE))]
    for th0, a0 in partenze:
        th, a = th0, a0; dth = rg.normal(0, 0.15); lun = rg.uniform(0.5, 1.4) * (0.6 + 0.6 * CREPE)
        n = int(lun / 0.004)
        for i in range(n):
            t = i / n; r_ = RO * math.cos(a) * (1 + 0.035 * (1 - math.sin(a))); z = HP + HC * math.sin(a)
            pts.append((r_ * math.cos(th), r_ * math.sin(th), z)); wid.append(0.0045 * (1 - 0.8 * t) * (0.6 + 0.6 * CREPE))
            dth += rg.normal(0, 0.03); dth = float(np.clip(dth, -0.6, 0.6))
            sa = 0.004 / max(0.15, (RO + HC) / 2); a = min(math.pi / 2 - 0.05, a + sa * math.cos(dth)); th += 0.004 * math.sin(dth) / max(0.15, r_)
    CREPE_PTS = (cKDTree(np.array(pts)), np.array(wid))

# scaglie d'intonaco cadute: macchie dai bordi irregolari, più in basso e attorno alla bocca (umidità, colpi della pala)
SCAGLIE = []
if CADUTO:
    rg = np.random.default_rng(SEME_P + 79)
    for _ in range(int(2 + 5 * CADUTO)):
        th = rg.uniform(-math.pi, math.pi) if rg.random() < 0.6 else -math.pi / 2 + rg.uniform(-0.6, 0.6)
        a = rg.uniform(0.05, 0.9); r_ = RO * math.cos(a); SCAGLIE.append((np.array([r_ * math.cos(th), r_ * math.sin(th), HP + HC * math.sin(a)]), rg.uniform(0.09, 0.28) * (0.7 + 0.5 * CADUTO)))
def scaglie(P):
    if not SCAGLIE: return np.zeros(len(P))
    f = np.full(len(P), -1.0)
    for c_, r_ in SCAGLIE: f = np.maximum(f, 1 - np.linalg.norm(P - c_, axis=1) / r_ + 0.35 * rumore(P, 11, 4, int(r_ * 1000)))
    return f

TIPO_MUR = "mattoni" if CUP == "mattoni" else "pietre"
def cup_locale(P, N):
    est = esterno(P, N); u, v = cup_uv(P); d = np.zeros(len(P))
    if CUP != "argilla_su_centina":
        d_m, *_ = rilievo_muratura(u, v, TIPO_MUR, 531, P); d = d_m
    else:
        d = 0.006 * rumore(P, 4, 4, 532) + 0.002 * rumore(P, 18, 3, 533)              # argilla lisciata a mano
    if SUP == "intonaco":
        sc = scaglie(P); via = smooth(-0.01, 0.01, sc)
        base = 0.003 * rumore(P, 6, 3, 534) + SI
        d = base * (1 - via) + d * via                     # dove l'intonaco è caduto si vede la muratura (o l'argilla) sotto
    if CREPE_PTS is not None:
        dist, i = CREPE_PTS[0].query(P, distance_upper_bound=0.02); w = np.where(np.isfinite(dist), CREPE_PTS[1][np.minimum(i, len(CREPE_PTS[1]) - 1)], 0)
        dist = np.where(np.isfinite(dist), dist, 1.0)
        d = d - 0.009 * (1 - smooth(w * 0.5, w + 0.0015, dist)) * (w > 0)
    return P + N * (d * est)[:, None]

def cup_colore(P, N, c):
    est = esterno(P, N); u, v = cup_uv(P)
    if CUP == "argilla_su_centina":
        cc = np.repeat(ARG[None, :], len(P), 0)
        cotto = smooth(1.2, 0.2, np.hypot(P[:, 0], P[:, 1] - YC0)) * 0.6 + smooth(HP + HC * 0.5, HP + HC, P[:, 2]) * 0.4
        cc = mescola(cc, cotto + 0.12 * rumore(P, 2.5, 3, 541), ARG_C, 0.55)                     # più cotta verso la bocca e in cima
        cc = cc * (1 + 0.05 * rumore(P, 30, 3, 546))[:, None]
        cc = mescola(cc, smooth(0.9, 0.97, rumore(P, 140, 2, 542)), TIN["paglia_scura"], 0.3)   # fili di paglia nell'impasto, minuti
    else:
        d, g, key, jw = rilievo_muratura(u, v, TIPO_MUR, 531, P); cc = colore_muratura(c, g, key, jw, TIPO_MUR, P)
    if SUP == "intonaco":
        sc = scaglie(P); via = smooth(-0.005, 0.005, sc); orlo = smooth(0.0, 0.025, -sc) * smooth(-0.06, -0.0, sc)
        ci = mescola(np.repeat(TIN["intonaco"][None, :], len(P), 0), smooth(0.4, 0.9, rumore(P, 5, 3, 543)), TIN["intonaco_scuro"], 0.5)
        ci = mescola(ci, smooth(0.0, -0.4, N[:, 2]) * 0 + (N[:, 2] < 0.3) * smooth(0.6, 0.95, rumore(P * [1, 1, 0.15], 14, 3, 544)), TIN["intonaco_scuro"], 0.35)   # colature verticali
        ci = mescola(ci, orlo * (1 - via), np.minimum(TIN["intonaco"] * 1.12, 1), 0.7)          # orlo vivo e chiaro della caduta recente
        cc = ci * (1 - via[:, None]) + cc * via[:, None]
    elif SUP == "pietra_annerita":
        cc = mescola(cc, smooth(HP, HP + HC, P[:, 2]) * 0.6 + 0.2, TIN["fuliggine"], 0.55)
    if CREPE_PTS is not None:
        dist, i = CREPE_PTS[0].query(P, distance_upper_bound=0.02); dist = np.where(np.isfinite(dist), dist, 1.0)
        cc = mescola(cc, smooth(0.008, 0.0, dist), TIN["fuliggine"], 0.55)
    cc = mescola(cc, fumo(P, N), TIN["fuliggine"], 0.9)
    camera = ~est
    cc = np.where(camera[:, None], mescola(np.repeat(TIN["fuliggine"][None, :], len(P), 0), smooth(HP + 0.3, HP, P[:, 2]), TIN["cenere"], 0.4), cc)
    if MUSCHIO_C: cc = mescola(cc, est * (N[:, 2] > 0.4) * smooth(0.5, 0.85, rumore(P, 5, 4, 545)), TIN["muschio"], 0.5 * MUSCHIO_C)
    return cc
MUSCHIO_C = R.segno("erba_al_piede") if (LUO == "margine" and FORNO == "forno_a_cupola_isolato") else None
oggetto("cupola", cup_bm, ARG, vox=0.0075, locale=cup_locale, extra=cup_colore); unisci("cupola", "basamento")
difetto("cupola", {"argilla_su_centina": "cupola d'argilla lisciata a mano (impasto con paglia) su centina", "pietra": "cupola di pietre a corsi aggettanti, giunti incassati",
                   "mattoni": "cupola di mattoni ad anelli sfalsati"}[CUP], "cupola della scheda delle variabili")
if CREPE: difetto("cupola", "crepe lunghe dall'arco della bocca verso l'alto e alla base", R.dati["segni"]["crepe_argilla"]["motivo"])
if CADUTO: difetto("cupola", f"{len(SCAGLIE)} scaglie d'intonaco cadute: sotto si vede la muratura, orlo vivo e frammenti al piede", R.dati["segni"]["intonaco_caduto"]["motivo"])
if FULIGGINE: difetto("cupola", "fuliggine a ventaglio sopra la bocca, nera dentro l'arco", R.dati["segni"]["fuliggine"]["motivo"])

# collo della bocca: muro di facciata del forno con il passaggio, arco di conci o di mattoni, soglia, sfiato
def col_locale(P, N):
    lato = (np.abs(N[:, 2]) < 0.7)
    tun = (np.abs(P[:, 0]) < WB / 2 + 0.012) & (P[:, 2] < ZCROWN + 0.012)
    if CUP == "argilla_su_centina": d = 0.005 * rumore(P, 5, 3, 551)
    else: d = rilievo_muratura(P[:, 0] * np.sign(-N[:, 1] + 1e-9) + 0.3 * (N[:, 0] != 0) * P[:, 1], P[:, 2], TIPO_MUR, 552, P)[0]
    if SUP == "intonaco":
        via = smooth(-0.01, 0.01, scaglie(P)); d = (SI + 0.003 * rumore(P, 6, 3, 534)) * (1 - via) + d * via
    return P + N * (d * lato * ~tun)[:, None]
def col_colore(P, N, c):
    if CUP == "argilla_su_centina": cc = mescola(np.repeat(ARG[None, :], len(P), 0), 0.55 + 0.1 * rumore(P, 2.5, 3, 541), ARG_C, 0.55) * (1 + 0.05 * rumore(P, 30, 3, 546))[:, None]
    else:
        d, g, key, jw = rilievo_muratura(P[:, 0] * np.sign(-N[:, 1] + 1e-9) + 0.3 * (N[:, 0] != 0) * P[:, 1], P[:, 2], TIPO_MUR, 552, P); cc = colore_muratura(c, g, key, jw, TIPO_MUR, P)
    if SUP == "intonaco":
        via = smooth(-0.005, 0.005, scaglie(P)); ci = mescola(np.repeat(TIN["intonaco"][None, :], len(P), 0), smooth(0.4, 0.9, rumore(P, 5, 3, 543)), TIN["intonaco_scuro"], 0.5)
        cc = ci * (1 - via[:, None]) + cc * via[:, None]
    elif SUP == "pietra_annerita": cc = mescola(cc, np.full(len(P), 0.45), TIN["fuliggine"], 0.55)
    return mescola(cc, fumo(P, N), TIN["fuliggine"], 0.92)
_cp = [(-WC / 2, HP - 0.02), (WC / 2, HP - 0.02)] + [(WC / 2 * math.cos(t), HP + HCOL - 0.2 + 0.2 * math.sin(t)) for t in np.linspace(0, math.pi, 24)]
col_bm = sottrai(prisma_xz(_cp, YC0, YC1), [prisma_xz(bocca_poligono(), YC0 - 0.4, YC1 + 0.4)])
oggetto("collo_bocca", col_bm, ARG, vox=0.0065, locale=col_locale, extra=col_colore); unisci("collo_bocca", "basamento", "cupola")

ARCO_MAT = "mattoni" if CUP == "mattoni" or (CUP == "argilla_su_centina" and RR.random() < 0.4) else "pietre"
a0 = math.atan2(ZS_ARCO - ZC_ARCO, WB / 2); TV = 0.16 if ARCO_MAT == "pietre" else 0.24
NV = (int(round((math.pi - 2 * a0) * (RARCO + TV / 2) / 0.26)) | 1) if ARCO_MAT == "pietre" else max(9, int((math.pi - 2 * a0) * RARCO / 0.072))
def conci_colore(tipo):
    def f(P, N, c):
        tin = MAT_ if tipo == "mattoni" else PIE
        k = int(abs(hash_nome(P)) * len(tin)) % len(tin)
        cc = np.repeat(np.asarray(tin[k])[None, :] * (0.95 + 0.1 * float(RR.random())), len(P), 0)
        cc = mescola(cc, smooth(0.5, 0.9, rumore(P, 14, 3, 561)), np.asarray(tin).mean(0) * 0.7, 0.3)
        if SUP == "pietra_annerita" or FULIGGINE: cc = mescola(cc, fumo(P, N), TIN["fuliggine"], 0.92)
        return cc
    return f
def hash_nome(P): return float(np.sin(P[:, 0].mean() * 91.7 + P[:, 2].mean() * 37.1) * 43758.5453 % 1)
for k in range(NV):
    t0 = a0 + (math.pi - 2 * a0) * k / NV + 0.003 / RARCO; t1 = a0 + (math.pi - 2 * a0) * (k + 1) / NV - 0.003 / RARCO
    poly = [(RARCO * math.cos(t), ZC_ARCO + RARCO * math.sin(t)) for t in np.linspace(t0, t1, 6)]
    poly += [((RARCO + TV) * math.cos(t), ZC_ARCO + (RARCO + TV) * math.sin(t)) for t in np.linspace(t1, t0, 6)]
    bm = prisma_xz(poly, YC0 - 0.014, YC0 + 0.2)
    nm = oggetto(f"concio_arco_{k + 1}", bm, PIE[0], vox=0.0045, extra=conci_colore(ARCO_MAT), smusso=0.004); unisci(nm, "collo_bocca")
for k, sx in enumerate((-1, 1)):               # stipiti: due pietre o corsi di mattoni fino all'imposta
    nz = 2 if ARCO_MAT == "pietre" else max(2, int((ZS_ARCO - HP) / 0.075))
    for j in range(nz):
        za = HP + 0.012 + (ZS_ARCO - HP - 0.012) * j / nz + 0.003; zb = HP + 0.012 + (ZS_ARCO - HP - 0.012) * (j + 1) / nz - 0.003
        wj = (0.17 if j % 2 == 0 else 0.12) if ARCO_MAT == "pietre" else (0.13 if j % 2 else 0.25)
        x0, x1 = (WB / 2, WB / 2 + wj) if sx > 0 else (-WB / 2 - wj, -WB / 2)
        nm = oggetto(f"stipite_{k + 1}_{j + 1}", scatola(x0, x1, YC0 - 0.014, YC0 + 0.2, za, zb), PIE[0], vox=0.0045, extra=conci_colore(ARCO_MAT), smusso=0.004)
        unisci(nm, "collo_bocca")
difetto("bocca", f"arco di {NV} {'conci di pietra' if ARCO_MAT == 'pietre' else 'mattoni di coltello'} sopra la bocca, stipiti fino all'imposta", "bocca dei forni a cupola (canonico)")

# soglia di pietra: la pala ci striscia sopra, incavo lisciato al centro
def soglia_loc(P, N):
    if not CONS: return P
    P[:, 2] -= (N[:, 2] > 0.6) * 0.012 * CONS * smooth(WB * 0.45, 0.0, np.abs(P[:, 0])) * smooth(0.0, 0.08, YC0 + 0.12 - P[:, 1])
    return P
def soglia_col(P, N, c):
    c = mescola(np.repeat(PIE[1][None, :], len(P), 0), smooth(0.5, 0.9, rumore(P, 10, 3, 571)), PIE[2], 0.4)
    if CONS: c = mescola(c, (N[:, 2] > 0.6) * smooth(WB * 0.45, 0.0, np.abs(P[:, 0])), np.minimum(PIE[1] * 1.2, 1), 0.5 * CONS)
    if CENERE: c = mescola(c, (N[:, 2] > 0.6) * smooth(0.3, 0.9, rumore(P, 9, 3, 572)), TIN["cenere"], 0.7 * CENERE)
    return c
oggetto("soglia", scatola(-WB / 2 - 0.16, WB / 2 + 0.16, YC0 - 0.3, YC0 + 0.1, HP - 0.07, HP + 0.012), PIE[1], vox=0.0045, smusso=0.006, locale=soglia_loc, extra=soglia_col)
unisci("soglia", "basamento")
if CONS: difetto("soglia", "incavo lisciato al centro della soglia, dove striscia la pala", R.dati["segni"]["soglia_consumata"]["motivo"])

# sfiato: comignolo basso sopra il collo, bocca annerita in cima
ZSF = HP + HCOL; HSF = float(RR.uniform(0.35, 0.6)); WSF = 0.32
def sf_colore(P, N, c):
    if CUP == "argilla_su_centina" and ARCO_MAT == "pietre": cc = mescola(np.repeat(ARG_C[None, :], len(P), 0), smooth(0.3, 0.9, rumore(P, 6, 3, 581)), ARG, 0.4)
    else:
        u = P[:, 0] + P[:, 1]; d, g, key, jw = rilievo_muratura(u, P[:, 2], "mattoni" if ARCO_MAT == "mattoni" else "pietre", 582, P); cc = colore_muratura(c, g, key, jw, "mattoni" if ARCO_MAT == "mattoni" else "pietre", P)
    cc = mescola(cc, smooth(ZSF, ZSF + HSF, P[:, 2]) * 0.8 + 0.2, TIN["fuliggine"], 0.8)
    return mescola(cc, (P[:, 2] > ZSF + HSF - 0.01) * (np.maximum(np.abs(P[:, 0]), np.abs(P[:, 1] - (YC0 + 0.17))) < WSF / 2 - 0.04), TIN["interno_buio"], 1.0)
sfb = sottrai(scatola(-WSF / 2, WSF / 2, YC0 + 0.17 - WSF / 2, YC0 + 0.17 + WSF / 2, ZSF - 0.04, ZSF + HSF), [scatola(-WSF / 2 + 0.06, WSF / 2 - 0.06, YC0 + 0.17 - WSF / 2 + 0.06, YC0 + 0.17 + WSF / 2 - 0.06, ZSF + HSF - 0.15, ZSF + HSF + 0.1)])
oggetto("sfiato", sfb, ARG_C, vox=0.005, extra=sf_colore, smusso=0.004); unisci("sfiato", "collo_bocca")

# dentro la camera: cenere ammucchiata in fondo e un tizzone spento
oggetto("cenere_dentro", sfera((0.0, RI * 0.35, HP - 0.01), 1.0, (RI * 0.45, RI * 0.35, 0.06), 3), TIN["cenere"], vox=0.006,
        extra=lambda P, N, c: mescola(c, smooth(0.6, 0.9, rumore(P, 12, 3, 591)), TIN["carbone"], 0.7)); unisci("cenere_dentro", "basamento")
if BOC == "chiusa_con_lastra":
    # lastra appoggiata davanti alla bocca, inclinata contro il collo, bordo sigillato con l'argilla
    LEGNO_L = RR.random() < 0.35
    hl, wl, tl = HB + 0.1, WB + 0.12, 0.05 if not LEGNO_L else 0.035
    inc = math.radians(6)
    bm = scatola(-wl / 2, wl / 2, -tl, 0.0, 0.0, hl)
    muovi(bm, rot_x(-inc), (0.0, YC0 - 0.016, HP + 0.008))
    def lastra_col(P, N, c):
        cc = mescola(c, smooth(0.5, 0.9, rumore(P, 9, 3, 601)), PIE[2] if not LEGNO_L else COL["vena"], 0.4)
        bordo = smooth(0.05, 0.0, np.minimum(np.abs(np.abs(P[:, 0]) - wl / 2), np.abs(P[:, 2] - (HP + hl))))
        return mescola(mescola(cc, bordo * (N[:, 1] < -0.5), ARG, 0.85), fumo(P, N) * 0.6, TIN["fuliggine"], 0.8)
    if LEGNO_L:
        legno_("lastra_bocca", bm, 2, extra=lastra_col);
        # maniglia ad arco sulla faccia davanti, nelle coordinate della tavola, poi inclinata con la tavola
        loc = np.array([(0.0, -tl + 0.004 - 0.05 * math.sin(t), hl * 0.6 + 0.06 * math.cos(t)) for t in np.linspace(0, math.pi, 14)])
        ferro("maniglia_lastra", tubo((rot_x(-inc) @ loc.T).T + np.array([0.0, YC0 - 0.016, HP + 0.008]), 0.007, 8))
        unisci("maniglia_lastra", "lastra_bocca")
    else: oggetto("lastra_bocca", bm, PIE[1], vox=0.005, extra=lastra_col, smusso=0.006)
    unisci("lastra_bocca", "soglia", "concio_arco_*")
    difetto("bocca", f"bocca chiusa da una {'tavola con la maniglia' if LEGNO_L else 'lastra di pietra'} inclinata contro l'arco, bordo sigillato d'argilla", "bocca della scheda delle variabili")
else: difetto("bocca", "bocca aperta: dentro la camera nera di fuliggine e la cenere in fondo", "bocca della scheda delle variabili")

# frammenti d'intonaco caduti al piede, sotto le scaglie
if CADUTO:
    rg = np.random.default_rng(SEME_P + 83); bms = []
    for c_, r_ in SCAGLIE:
        dirr = c_[:2] / (np.linalg.norm(c_[:2]) + 1e-6)
        for _ in range(int(2 + 4 * r_ / 0.2)):
            p = dirr * (max(XB1, -YB0) + rg.uniform(0.05, 0.35)) + rg.normal(0, 0.12, 2)
            if abs(p[0]) < XB1 + 0.02 and YB0 - 0.02 < p[1] < YB1 + 0.02: continue
            s = rg.uniform(0.02, 0.06)
            b = prisma([(s * math.cos(t) * rg.uniform(0.6, 1.2), s * math.sin(t) * rg.uniform(0.6, 1.2)) for t in np.linspace(0, 2 * math.pi, 6, endpoint=False)], 0, SI)
            muovi(b, rot_z(rg.uniform(0, 6)) @ rot_x(rg.uniform(-0.3, 0.3)), (p[0], p[1], zq(p[0], p[1]) - 0.004)); bms.append(b)
    if bms:
        oggetto("frammenti_intonaco", fondi(bms), TIN["intonaco"], vox=0.003, extra=lambda P, N, c: mescola(c, (N[:, 2] < 0.5).astype(float), ARG, 0.6)); unisci("frammenti_intonaco", "suolo")

# ---------------------------------------------------------------- tettoia o casetta del forno
HE = R.misura("altezza_tettoia"); FALDA = math.radians(R.misura("falda")); SPO = R.misura("sporto")
if TET == "tettoia_di_paglia": FALDA = max(FALDA, math.radians(45))
CASETTA = FORNO == "casetta_del_forno"
LR = 2.3 if CASETTA else 0.0                                   # stanza davanti al forno nella casetta
WT = (XB1 - XB0) / 2 + (0.55 if not CASETTA else 0.45)          # mezza larghezza fra i dormienti
YT0, YT1 = YB0 - (0.85 if not CASETTA else LR), YB1 + 0.35
if TET != "nessuna":
    while HE + WT * math.tan(FALDA) - 0.35 < HP + HC + 0.35: HE += 0.05
    ZCOL = HE + WT * math.tan(FALDA)
    def z_falda(x): return HE + (WT - np.abs(x)) * math.tan(FALDA)
    CF = math.cos(FALDA); RT_OFF = -0.06 + 0.05 / CF           # asse dei puntoni 6 cm sotto la linea della falda; cima del puntone
    NP_ = R.scelta("pali_tettoia") if not CASETTA else 4
    YP = np.linspace(YT0 + 0.12, YT1 - 0.12, NP_ // 2)
    PALI = []
    if not CASETTA:
        for k, y in enumerate(YP):
            for sx in (-1, 1):
                x = sx * (WT - 0.0); nm = legno_(f"palo_{len(PALI) + 1}", asta([(x, y, zq(x, y) - 0.05), (x, y, HE - 0.12)], 0.16, 0.16, tondo=ROZZO, n_t=12), 2, extra=palo_scorza)
                impronta(f"impronta_{nm}", x, y, 0.1, 0.1, nm); PALI.append(nm)
                # pietra sotto il palo contro l'umido
                pass
    for sx in (-1, 1):                                          # dormienti lungo Y sopra i pali (o sopra i muri della casetta)
        legno_(f"dormiente_{'sx' if sx < 0 else 'dx'}", scatola(sx * WT - 0.09, sx * WT + 0.09, YT0 - SPO * 0.6 - 0.02, YT1 + SPO * 0.6 + 0.02, HE - 0.13, HE - 0.06 - 0.05 / math.cos(FALDA) + 0.012), 1)
        unisci(f"dormiente_{'sx' if sx < 0 else 'dx'}", "palo_*" if not CASETTA else "muro_*")
    for k, y in enumerate(YP if not CASETTA else [YT0 + 0.15, YT1 - 0.15]):   # catene da palo a palo
        nm = legno_(f"catena_{k + 1}", scatola(-WT - 0.12, WT + 0.12, y - 0.07, y + 0.07, HE - 0.3, HE - 0.12), 0); unisci(nm, "dormiente_*")
        if not CASETTA:
            for sx in (-1, 1):                                  # saette dal palo alla catena
                nm2 = legno_(f"saetta_{k + 1}_{'sx' if sx < 0 else 'dx'}", asta([(sx * WT, y, HE - 0.75), (sx * (WT - 0.48), y, HE - 0.24)], 0.09, 0.09), 0)
                unisci(nm2, "palo_*", f"catena_{k + 1}")
    ZCB = ZCOL - 0.06 - 0.05 / math.cos(FALDA) + 0.012          # faccia sopra della trave di colmo, sotto i puntoni
    legno_("colmo", scatola(-0.08, 0.08, YT0 - SPO * 0.6, YT1 + SPO * 0.6, ZCB - 0.17, ZCB), 1)
    for k, y in enumerate(YP if not CASETTA else [YT0 + 0.15, YT1 - 0.15]):      # un monaco su ogni catena regge il colmo
        nm = legno_(f"monaco_{k + 1}", scatola(-0.07, 0.07, y - 0.07, y + 0.07, HE - 0.14, ZCB - 0.15), 2); unisci(nm, "colmo", f"catena_{k + 1}")
    unisci("colmo", "monaco_*", "puntone_*")
    NPU = max(4, int((YT1 - YT0 + SPO * 1.2) / 0.55) + 1); YPU = np.linspace(YT0 - SPO * 0.6 + 0.05, YT1 + SPO * 0.6 - 0.05, NPU)
    xg = WT + SPO; zg = HE - SPO * math.tan(FALDA)
    for k, y in enumerate(YPU):                                 # puntoni dal colmo oltre il dormiente fino alla gronda
        for sx in (-1, 1):
            nm = legno_(f"puntone_{k + 1}_{'sx' if sx < 0 else 'dx'}", asta([(0.0, y, ZCOL - 0.06), (sx * xg, y, zg - 0.06)], 0.07, 0.1, su=(0, 1, 0)), 0)
            unisci(nm, "colmo", f"dormiente_{'sx' if sx < 0 else 'dx'}")
    # listelli lungo Y sopra i puntoni, a passo del manto
    PL = 0.13 if TET == "tettoia_di_scandole" else 0.3
    nL = int(math.hypot(xg, ZCOL - zg) / PL)
    for sx in (-1, 1):
        for j in range(nL):
            t = (j + 0.5) / nL; x = sx * (xg - xg * t); z = z_falda(x) + RT_OFF + 0.0105 / CF
            legno_(f"listello_{'sx' if sx < 0 else 'dx'}_{j + 1}", asta([(x, YT0 - SPO * 0.6, z), (x, YT1 + SPO * 0.6, z)], 0.05, 0.025, su=(-sx * math.sin(FALDA), 0, math.cos(FALDA))), 1, vox=0.004)
            unisci(f"listello_{'sx' if sx < 0 else 'dx'}_{j + 1}", "puntone_*")

    # manto: foglio per falda in coordinate (s dalla gronda in su, y)
    LS = math.hypot(xg, ZCOL - zg) + 0.04; Y0m, Y1m = YT0 - SPO * 0.6 - 0.04, YT1 + SPO * 0.6 + 0.04
    nrm = lambda sx: np.array([sx * math.sin(FALDA), 0.0, math.cos(FALDA)])
    MB = RT_OFF + 0.023 / CF                                   # sopra i listelli, rispetto alla linea della falda
    def zn_s(S): return z_falda(xg + 0.02 - S * CF) if True else 0
    MANCA = R.segno("muschio_tetto")
    if TET == "tettoia_di_scandole":
        EX = 0.125
        rgm = np.random.default_rng(SEME_P + 91)
        mancanti = [(int(rgm.integers(2, max(3, int(LS / EX) - 2))), float(rgm.uniform(Y0m + 0.3, Y1m - 0.3))) for _ in range(int(rgm.integers(0, 3)))]
        def scandole(s, y, sx):
            k = np.floor(s / EX); f = s / EX - k
            rg_ = (k * 7.13 + sx * 3.1)
            larg = 0.1 + 0.08 * (np.sin(rg_ * 12.9898) * 43758.5453 % 1)
            off = (np.sin(rg_ * 3.7) * 43758.5453 % 1) * larg
            jy = (y + off) / larg; iy = np.floor(jy); fy = jy - iy
            punta = 0.006 * ((np.sin((iy + k * 31) * 17.3) * 43758.5453) % 1)                     # testate non tutte allineate
            h = 0.016 * (1 - f) + 0.004 - 0.006 * (1 - smooth(0.0, 0.02, np.minimum(fy, 1 - fy) * larg))   # spessore a cuneo, fessure fra le scandole
            h = h - 0.004 * smooth(0.03, 0.0, f * EX - punta) * 0
            for km, ym in mancanti:            # scandola caduta: si vede la scandola del corso sotto (geometria, non macchia)
                h = h - 0.014 * ((k == km) & (np.abs(y - ym) < 0.08))
            return h, k, iy
        def falda_bm(sx):
            ss = np.arange(0, LS + 1e-6, 0.008); yy = np.arange(Y0m, Y1m + 1e-6, 0.01)
            def fxy(S, Y): return sx * (xg + 0.02 - S * math.cos(FALDA)), Y
            def fz(S, Y): return z_falda(xg + 0.02 - S * CF) + MB + scandole(S, Y, sx)[0] / CF
            return griglia(ss, yy, fz, fxy)
        def sc_colore(sx):
            def f(P, N, c):
                S = (xg + 0.02 - np.abs(P[:, 0])) / math.cos(FALDA); h, k, iy = scandole(S, P[:, 1], sx)
                t = (np.sin((iy * 13 + k * 7) * 5.31) * 43758.5453) % 1
                cc = mescola(np.repeat(TIN["legno_grigio"][None, :], len(P), 0), t, TIN["trave_scura"], 0.35)
                cc = mescola(cc, smooth(0.5, 0.9, rumore(P, 14, 3, 611)), TIN["legno_bagnato"], 0.3)
                for km, ym in mancanti: cc = mescola(cc, ((k == km) & (np.abs(P[:, 1] - ym) < 0.08)).astype(float), np.minimum(TIN["legno_grigio"] * 1.12, 1), 0.5)   # scandola del corso sotto: stesso legno, appena meno esposto
                if MANCA and sx > 0: cc = mescola(cc, smooth(0.45, 0.8, rumore(P, 4, 4, 612)), TIN["muschio"], 0.6 * MANCA)
                cc = mescola(cc, (N[:, 2] < -0.3) * smooth(0.9, 0.2, np.abs(P[:, 1] - YC0)) * smooth(WT, 0, np.abs(P[:, 0])) * (FULIGGINE or 0), TIN["fuliggine"], 0.6)
                return cc
            return f
        for sx in (-1, 1):
            nm = f"manto_{'sx' if sx < 0 else 'dx'}"
            pezzo(nm, falda_bm(sx), 0.004, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["legno_grigio"], foglio=0.012, extra=sc_colore(sx))
            unisci(nm, f"listello_{'sx' if sx < 0 else 'dx'}_*")
        difetto("tettoia", f"manto di scandole a corsi di {EX * 100:.0f} cm, testate non allineate" + (f", {len(mancanti)} scandole cadute: si vede quella del corso sotto" if mancanti else ""), "copertura della scheda delle variabili; scandola caduta dal reale")
    else:
        SPP = 0.28                                                  # paglia spessa ~30 cm
        def paglia(S, Y):
            sh = np.shape(S); fil = 0.004 * rumore(np.c_[np.ravel(S) * 0.2, np.ravel(Y) * 9, np.ravel(Y) * 3], 6, 3, 621).reshape(sh)
            corso = 0.008 * (0.5 + 0.5 * np.sin(S / 0.28 * 2 * math.pi))
            gronda = -0.06 * smooth(0.45, 0.0, S) * (R.segno("muschio_tetto") or 0.5)           # alla gronda si assottiglia
            return fil + corso + gronda
        def falda_bm(sx):
            ss = np.arange(0, LS + 0.05, 0.012); yy = np.arange(Y0m - 0.05, Y1m + 0.05 + 1e-6, 0.012)
            def fxy(S, Y): return sx * (xg + 0.03 - S * math.cos(FALDA)), Y
            def fz(S, Y): return z_falda(np.minimum(xg + 0.03 - S * CF, 1e9) * np.sign(1)) + MB + (SPP + paglia(S, Y)) / CF
            return griglia(ss, yy, fz, fxy)
        def pg_colore(sx):
            def f(P, N, c):
                S = (xg + 0.03 - np.abs(P[:, 0])) / math.cos(FALDA)
                cc = mescola(np.repeat(TIN["paglia"][None, :], len(P), 0), smooth(-0.2, 0.8, rumore(np.c_[S * 0.3, P[:, 1] * 14, P[:, 2]], 5, 3, 622)), TIN["paglia_scura"], 0.6)
                cc = mescola(cc, smooth(0.6, 0.0, S), TIN["paglia_scura"], 0.4)
                if MANCA and sx > 0: cc = mescola(cc, smooth(0.35, 0.75, rumore(P, 3, 4, 623)), TIN["muschio"], 0.65 * MANCA)
                return cc
            return f
        for sx in (-1, 1):
            nm = f"manto_{'sx' if sx < 0 else 'dx'}"
            bm = falda_bm(sx)
            if sum(f_.normal.z for f_ in bm.faces) > 0:            # normali verso il basso: lo spessore cresce sotto la faccia
                for f_ in bm.faces: f_.normal_flip()
            pezzo(nm, bm, 0.004, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["paglia"], foglio=SPP, extra=pg_colore(sx))
            unisci(nm, f"listello_{'sx' if sx < 0 else 'dx'}_*")
        # colmo di paglia legato: rotolo con le verghe incrociate (liggers)
        oggetto("colmo_paglia", asta([(0, Y0m - 0.04, ZCOL + MB + SPP / CF + 0.02), (0, Y1m + 0.04, ZCOL + MB + SPP / CF + 0.02)], 0.5, 0.32, tondo=True, n_t=20, passo=0.04),
                TIN["paglia_scura"], vox=0.008, locale=lambda P, N: P + N * (0.006 * rumore(P, 9, 3, 624))[:, None]); unisci("colmo_paglia", "manto_*")
        bms = []
        for sx in (-1, 1):
            x = sx * 0.2; z = ZCOL + MB + SPP / CF + 0.02 + 0.09
            bms.append(tubo([(x, y, z) for y in np.linspace(Y0m, Y1m, 40)], 0.011, 6))
            for y in np.arange(Y0m + 0.1, Y1m - 0.1, 0.22):
                bms.append(tubo([(x, y, z), (x * 0.25, y + 0.11 * sx, z + 0.062)], 0.008, 6))
        oggetto("verghe_colmo", fondi(bms), VER["base"] if "base" in VER else TIN["vimini_scuro"], vox=0.003); unisci("verghe_colmo", "colmo_paglia")
        difetto("tettoia", "manto di paglia spesso ~30 cm a corsi, assottigliato alla gronda, colmo legato con verghe incrociate", "copertura della scheda delle variabili")
    estendi(-xg - 0.3, xg + 0.3, Y0m - 0.3, Y1m + 0.3)

# ---------------------------------------------------------------- casetta: muri di pietra attorno alla stanza davanti al forno
if CASETTA:
    tw_ = 0.42; X0, X1 = -WT - 0.09 + 0.0, WT + 0.09; Y0w = YT0 - 0.05; Y1w = 0.0
    def mur_loc(P, N):
        lato = np.abs(N[:, 2]) < 0.6
        u, v = vert_uv(P, N); d, *_ = rilievo_muratura(u, v, "pietre", 641, P)
        return P + N * (d * lato)[:, None]
    def mur_col(P, N, c):
        u, v = vert_uv(P, N); d, g, key, jw = rilievo_muratura(u, v, "pietre", 641, P)
        cc = colore_muratura(c, g, key, jw, "pietre", P)
        return mescola(cc, smooth(0.4, 0.0, P[:, 2] - zq(0, 0)) * smooth(0.0, 0.8, rumore(P, 5, 3, 642)), TIN["fango"], 0.4)
    z0w = zq(0, 0) - 0.08; z1w = HE - 0.13
    porta = scatola(-0.45, 0.45, Y0w - 0.5, Y0w + tw_ + 0.5, z0w + 0.06, z0w + 0.08 + 1.85)
    fin = scatola(X0 - 0.5, X0 + tw_ + 0.5, (Y0w + Y1w) / 2 - 0.25, (Y0w + Y1w) / 2 + 0.25, HP + 0.25, HP + 0.85)
    oggetto("muro_fronte", sottrai(scatola(X0, X1, Y0w, Y0w + tw_, z0w, z1w), [porta]), PIE[0], vox=0.009, locale=mur_loc, extra=mur_col)
    oggetto("muro_sx", sottrai(scatola(X0, X0 + tw_, Y0w + tw_ - 0.01, Y1w, z0w, z1w), [fin]), PIE[0], vox=0.009, locale=mur_loc, extra=mur_col)
    oggetto("muro_dx", scatola(X1 - tw_, X1, Y0w + tw_ - 0.01, Y1w, z0w, z1w), PIE[0], vox=0.009, locale=mur_loc, extra=mur_col)
    cup_out = rivolta([(RO + 0.05, HP - 0.3)] + [((RO + 0.05) * math.cos(a), HP + (HC + 0.05) * math.sin(a)) for a in np.linspace(0, math.pi / 2, 20)] + [(0.0, HP + HC + 0.05), (0.0, HP - 0.3)], 64)
    oggetto("muro_retro", sottrai(scatola(X0, X1, Y1w - 0.0, Y1w + tw_, z0w, z1w), [cup_out]), PIE[0], vox=0.009, locale=mur_loc, extra=mur_col)
    for nm in ("muro_fronte", "muro_sx", "muro_dx", "muro_retro"): impronta(f"impronta_{nm}", 0, 0, 0, 0) if False else None
    unisci("muro_fronte", "muro_sx", "muro_dx", "suolo"); unisci("muro_sx", "muro_fronte", "muro_retro", "suolo"); unisci("muro_dx", "muro_fronte", "muro_retro", "suolo")
    unisci("muro_retro", "muro_sx", "muro_dx", "cupola")
    # timpano davanti di tavole, sopra il muro
    zt0 = z1w + 0.16
    def timp(x): return z_falda(x) - 0.06
    bms = []
    nT = int(2 * WT / 0.22)
    for k in range(nT):
        xa = -WT + 2 * WT * k / nT + 0.003; xb = -WT + 2 * WT * (k + 1) / nT - 0.003
        top = min(timp(xa), timp(xb))
        if top > zt0 + 0.05: bms.append(scatola(xa, xb, YT0 + 0.047, YT0 + 0.082, z1w - 0.02, top))
    if bms:
        legno_("timpano", fondi(bms), 2, vox=0.004); unisci("timpano", "catena_1", "muro_fronte")
    # porta di tavole socchiusa e architrave
    legno_("architrave_porta", scatola(-0.6, 0.6, Y0w - 0.01, Y0w + tw_ + 0.01, z0w + 0.08 + 1.85, z0w + 0.08 + 2.03), 0); unisci("architrave_porta", "muro_fronte")
    bm = scatola(0.0, 0.88, -0.04, 0.0, 0.0, 1.84); muovi(bm, rot_z(math.radians(-25)), (-0.44, Y0w + 0.02, z0w + 0.085))
    legno_("anta_porta", bm, 2, vox=0.004); unisci("anta_porta", "muro_fronte")
    estendi(X0 - 0.6, X1 + 0.6, Y0w - 1.2, Y1w + 0.6)
    difetto("casetta", "casetta di pietra davanti al forno: porta socchiusa, finestrella, timpano di tavole; la cupola sporge dal muro di fondo", "tipo «casetta del forno» della scheda delle variabili")
elif TET != "nessuna":
    difetto("tettoia", f"tettoia su {len(PALI)} pali con catene, saette e monaco; il forno sta sotto, la bocca verso la gronda", "tipo «forno sotto tettoia» della scheda delle variabili")

# ---------------------------------------------------------------- attrezzi a portata e vicini
def fascina(nome, c0, c1, r=0.13, seme=0, sotto=None):
    """Fascina: rami sottili di lunghezza diversa legati con due ritorte."""
    rg = np.random.default_rng(seme); c0 = np.asarray(c0, float); c1 = np.asarray(c1, float); ax = c1 - c0; L_ = np.linalg.norm(ax); ax /= L_
    a = np.cross(ax, [0, 0, 1.0]); a = a / (np.linalg.norm(a) + 1e-9) if np.linalg.norm(a) > 1e-6 else np.array([1.0, 0, 0]); b = np.cross(ax, a)
    bms = []
    for i in range(28):         # 14 rami sul giro esterno (la fascina è legata stretta: il giro è regolare), gli altri dentro
        rr_ = r * 0.9 if i < 14 else r * math.sqrt(rg.random()) * 0.8
        t = (2 * math.pi * i / 14 + rg.uniform(-0.08, 0.08)) if i < 14 else rg.uniform(0, 2 * math.pi); off = a * rr_ * math.cos(t) + b * rr_ * math.sin(t)
        l0 = rg.uniform(-0.08, 0.05); l1 = rg.uniform(-0.1, 0.12)
        p0 = c0 + ax * l0 + off * rg.uniform(1.0, 1.08); p1 = c1 + ax * l1 + off * rg.uniform(0.92, 1.0)
        mid = (p0 + p1) / 2 + (rg.normal(0, 0.012, 3) if i >= 14 else 0.0)
        pts = [p0 + (mid - p0) * t_ * 2 if t_ < 0.5 else mid + (p1 - mid) * (t_ - 0.5) * 2 for t_ in np.linspace(0, 1, 8)]
        bms.append(tubo(pts, np.linspace(rg.uniform(0.008, 0.014), 0.004, 8), 6))
    oggetto(nome, fondi(bms), TIN["forgia_rametti"], vox=0.0042, extra=lambda P, N, c: mescola(c, smooth(0.4, 0.8, rumore(P, 30, 2, seme)), TIN["corteccia"], 0.5))
    for k, t in enumerate((0.3, 0.7)):
        cc = c0 + (c1 - c0) * t
        pts = [cc + (a * math.cos(f) + b * math.sin(f)) * r * 0.82 for f in np.linspace(0, 2 * math.pi, 24)]
        oggetto(f"{nome}_ritorta_{k + 1}", tubo(pts, 0.009, 6), TIN["ritorta"], vox=0.0025); unisci(f"{nome}_ritorta_{k + 1}", nome)
    if sotto: unisci(nome, *sotto)
    return nome

def pala(nome, base, cima, lama=(0.3, 0.36), ferro_=False):
    """Pala da forno a manico lungo appoggiata: lama di tavola sottile (o di ferro) e manico tondo."""
    base = np.asarray(base, float); cima = np.asarray(cima, float); d = cima - base; L_ = np.linalg.norm(d); d /= L_
    legno_(nome + "_manico", asta([base, cima], 0.036, 0.036, tondo=True, n_t=10), 2, vox=0.003)
    w, l = lama; lat = np.cross(d, [0, 0, 1.0]); lat /= np.linalg.norm(lat)
    c0 = cima - d * 0.02; pts = [c0, c0 + d * l]
    if ferro_: ferro(nome + "_lama", asta(pts, w, 0.006, w * 1.05, 0.004, su=tuple(np.cross(lat, d))), vox=0.0025)
    else: legno_(nome + "_lama", asta(pts, w * 0.8, 0.02, w, 0.008, su=tuple(np.cross(lat, d))), 0, vox=0.003)
    unisci(nome + "_lama", nome + "_manico")

ATTREZZI = []
if APO == "pale_da_forno":
    # appoggiate al fianco del basamento: manico a terra, lama in alto contro lo spigolo del piano
    xs = XB1 + 0.02
    for k, (y, lun, fer) in enumerate(((YB0 + 0.35, R.misura("lunghezza_pala"), False), (YB0 + 0.75, R.misura("lunghezza_pala") * 0.92, True))):
        top_z = HP; dx = 0.65 + 0.1 * k
        base = (xs + dx, y + 0.05 * k, zq(xs + dx, y) + 0.006); edge = np.array([XB1 - 0.006, y, HP - 0.006])
        dirr = edge - np.array(base); dirr /= np.linalg.norm(dirr)
        cima = np.array(base) + dirr * lun
        pala(f"pala_{k + 1}", base, cima, ferro_=fer); impronta(f"impronta_pala_{k + 1}", base[0], base[1], 0.04, 0.04, f"pala_{k + 1}_manico")
        unisci(f"pala_{k + 1}_manico", "basamento"); ATTREZZI.append(f"pala_{k + 1}")
    # rastrello per la brace: lama di ferro a T su un'asta, steso sul piano accanto alla bocca
    y_r = YB0 + 0.1
    legno_("rastrello_asta", asta([(XB0 + 0.036, y_r, HP + 0.014), (XB0 + 0.036 + 1.9, y_r - 0.02, HP + 0.014)], 0.032, 0.032, tondo=True), 0, vox=0.003)
    ferro("rastrello_ferro", scatola(XB0 + 0.03, XB0 + 0.045, y_r - 0.13, y_r + 0.13, HP - 0.002, HP + 0.09)); unisci("rastrello_ferro", "rastrello_asta", "basamento"); unisci("rastrello_asta", "basamento")
    estendi(XB1 + 0.9, XB1 + 1.2, YB0, YB1)
    difetto("attrezzi", "due pale a manico lungo (una di legno, una di ferro) appoggiate al basamento, rastrello della brace sul piano", "a portata della scheda delle variabili")
elif APO == "fascine":
    for k in range(int(RR.integers(2, 4))):
        y = YB0 - 0.35 - 0.05 * k; x0 = -RO - 0.1 + k * 0.42
        z = zq(x0 + 0.5, y) + 0.118
        fascina(f"fascina_bocca_{k + 1}", (x0, y - 0.05 * k, z), (x0 + 1.05, y + 0.25, z), seme=SEME_P + 700 + k)
        impronta(f"impronta_fascina_bocca_{k + 1}", x0 + 0.52, y + 0.1, 0.4, 0.2, f"fascina_bocca_{k + 1}")
    difetto("attrezzi", "fascine pronte davanti alla bocca, legate con due ritorte", "a portata della scheda delle variabili")
if VIC == "catasta_di_fascine":
    n = R.scelta("fascine_catasta"); x0 = (XB0 - 0.25) if not CASETTA else (X0 - 0.3); strati = []
    rimasti = n; liv = 0; per = max(2, int(math.ceil((math.sqrt(8 * n + 1) - 1) / 2)))
    while rimasti > 0 and per > 0:
        strati.append(min(per, rimasti)); rimasti -= per; per -= 1
    ytop = YB1 - 0.1
    for s, m in enumerate(strati):
        for j in range(m):
            yc = ytop - 0.232 * j - 0.116 * s; z = (zq(x0 - 0.55, yc) + 0.118) if s == 0 else 0.118 + s * 0.168 + zq(x0 - 0.55, ytop - 0.116 * s)
            nm = fascina(f"catasta_{s + 1}_{j + 1}", (x0 - 1.1, yc, z), (x0, yc, z), r=0.13, seme=SEME_P + 800 + s * 10 + j)
            if s == 0: impronta(f"impronta_{nm}", x0 - 0.55, yc, 0.55, 0.12, nm)
            else: unisci(nm, f"catasta_{s}_{j + 1}", f"catasta_{s}_{j + 2}") if j + 1 < strati[s - 1] else unisci(nm, f"catasta_{s}_*")
    estendi(x0 - 1.4, x0 + 0.2, ytop - 0.22 * strati[0] - 0.3, ytop + 0.3)
    difetto("vicino", f"catasta di {sum(strati)} fascine a strati contro il fianco", "vicino della scheda delle variabili: la scorta per una cotta")
elif VIC == "panca":
    xp = XB1 + 0.55 if APO != "pale_da_forno" else XB0 - 0.55; yp = (YB0 + YB1) / 2; Lp = 1.6
    if CASETTA: xp = X1 + 0.35
    zt = 0.45
    legno_("panca_asse", scatola(xp - 0.15, xp + 0.15, yp - Lp / 2, yp + Lp / 2, zt - 0.05, zt), 1)
    for k, sy in enumerate((-1, 1)):
        for j, sx in enumerate((-1, 1)):
            top = (xp + sx * 0.08, yp + sy * (Lp / 2 - 0.15), zt - 0.045); bot = (xp + sx * 0.14, yp + sy * (Lp / 2 - 0.1), zq(xp + sx * 0.14, yp + sy * (Lp / 2 - 0.1)) - 0.004)
            nm = legno_(f"panca_gamba_{k + 1}_{j + 1}", asta([top, bot], 0.045, 0.045, tondo=True, n_t=9), 2); unisci(nm, "panca_asse"); impronta(f"impronta_{nm}", bot[0], bot[1], 0.04, 0.04, nm)
    estendi(xp - 0.4, xp + 0.4, yp - Lp / 2 - 0.3, yp + Lp / 2 + 0.3)
    difetto("vicino", "panca di un'asse su quattro gambe divaricate per chi aspetta la cotta", "vicino della scheda delle variabili")

# ---------------------------------------------------------------- suolo
if CENERE:
    rgc = np.random.default_rng(SEME_P + 66); bms = []
    for i in range(int(4 + 5 * CENERE)):
        x = float(rgc.normal(0, 0.22)); y = YB0 - 0.18 - abs(float(rgc.normal(0, 0.3))); rx, ry = rgc.uniform(0.06, 0.2), rgc.uniform(0.05, 0.14)
        bms.append(sfera((x, y, zq(x, y) - 0.004), 1.0, (rx, ry, 0.012), 3))
    oggetto("cenere_davanti", fondi(bms), TIN["cenere"], vox=0.004, locale=lambda P, N: P + N * (0.004 * rumore(P, 18, 3, 662))[:, None],
            extra=lambda P, N, c: mescola(mescola(c, smooth(0.8, 0.95, rumore(P, 40, 3, 661)), TIN["carbone"], 0.5), smooth(0.3, 0.8, rumore(P, 6, 3, 663)), TIN["polvere_grigia"], 0.3)); unisci("cenere_davanti", "suolo")
    difetto("cenere", "cenere e carboni tirati fuori col rastrello davanti alla bocca", R.dati["segni"]["cenere_davanti"]["motivo"])
xm, xM, ym, yM = EXT
passo_s = 0.018
bm = griglia(np.arange(xm, xM + 1e-6, passo_s), np.arange(ym, yM + 1e-6, passo_s), quota)
for f in bm.faces: f.normal_flip()
def colore_suolo(P, N, c):
    X, Y = P[:, 0], P[:, 1]
    if LUO == "piazza":
        u, v = X / 0.11, Y / 0.11; iu = np.floor(u); iv = np.floor(v + 0.5 * (iu % 2)); fu = u - iu - 0.5; fv = v + 0.5 * (iu % 2) - iv - 0.5
        cell = np.sin(iu * 12.9898 + iv * 78.233) * 43758.5453 % 1
        dd = np.hypot(fu * (0.85 + 0.3 * cell), fv * (1.15 - 0.3 * cell)) / (0.42 + 0.05 * cell)
        c = mescola(c, np.ones(len(P)), TIN["ciottolo"], 0.85); c = mescola(c, cell, TIN["ciottolo_scuro"], 0.6)
        c = mescola(c, smooth(0.8, 1.0, dd), TIN["fango"], 0.85)
    elif LUO == "cortile_del_signore":
        g, key = lastre(X, Y); c = colore_muratura(c, g / 1.4, key, 0.006, "pietre", P); c = mescola(c, 1 - smooth(0.004, 0.012, g), TIN["fango"], 0.6)
    else:
        c = mescola(np.repeat(TIN["erba"][None, :], len(P), 0), 0.25 + 0.2 * rumore(P, 0.6, 3, 671), TIN["erba_secca"], 0.8)
        c = c * (1 + 0.08 * rumore(P, 7, 3, 672))[:, None]
        c = mescola(c, smooth(1.2, 0.3, np.hypot(X, Y - YB0 + 0.3)) * smooth(0.0, 0.7, rumore(P, 5, 3, 673) + 0.6), TIN["fango"], 0.8)    # calpestato davanti
    if CENERE: c = mescola(c, smooth(1.0, 0.1, np.hypot(X / 1.4, Y - (YB0 - 0.4))) * smooth(0.2, 0.7, rumore(P, 6, 3, 674)), TIN["cenere"], 0.55 * CENERE)
    return c
pezzo("suolo", bm, 0.004, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["ciottolo"], foglio=0.01, extra=colore_suolo)
for nome, x0, x1, y0, y1 in IMPRONTE:
    if x1 - x0 < 1e-3: continue
    bm = griglia(np.arange(x0, x1 + 1e-6, 0.0035), np.arange(y0, y1 + 1e-6, 0.0035), lambda X, Y: quota(X, Y) + 0.0008)
    for f in bm.faces: f.normal_flip()
    pezzo(nome, bm, 0.004, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["ciottolo"], foglio=0.004, extra=colore_suolo)

# ciuffi d'erba al piede del basamento e attorno (margine): fili sottili a ciuffi, non una pelle
if LUO == "margine":
    rg = np.random.default_rng(SEME_P + 99); bm = bmesh.new()
    def ciuffo(cx, cy, h):
        z0 = zq(cx, cy) - 0.006
        for i in range(int(rg.integers(7, 14))):
            a = rg.uniform(0, 2 * math.pi); r0 = rg.uniform(0, 0.03); bx, by = cx + r0 * math.cos(a), cy + r0 * math.sin(a)
            hh = h * rg.uniform(0.6, 1.2); lean = rg.uniform(0.1, 0.5); w = rg.uniform(0.007, 0.012)
            tx, ty = bx + math.cos(a) * hh * lean, by + math.sin(a) * hh * lean
            px, py = -math.sin(a) * w, math.cos(a) * w
            v0 = bm.verts.new((bx - px, by - py, z0)); v1 = bm.verts.new((bx + px, by + py, z0)); v2 = bm.verts.new((tx, ty, z0 + hh))
            bm.faces.new((v0, v1, v2))
    n = 0
    for _ in range(2600):
        x = rg.uniform(EXT[0] + 0.1, EXT[1] - 0.1); y = rg.uniform(EXT[2] + 0.1, EXT[3] - 0.1)
        dentro = (XB0 - 0.02 < x < XB1 + 0.02) and (YB0 - 0.02 < y < YB1 + 0.02)
        vicino = min(abs(x - XB0), abs(x - XB1), abs(y - YB0), abs(y - YB1)) < 0.25 and (XB0 - 0.3 < x < XB1 + 0.3) and (YB0 - 0.3 < y < YB1 + 0.3)
        davanti = math.hypot(x, y - YB0 + 0.3) < 1.1
        if dentro or davanti: continue
        if vicino or rg.random() < 0.35: ciuffo(x, y, rg.uniform(0.06, 0.2) * (1.4 if vicino else 1.0)); n += 1
    pezzo("erba", bm, 0.003, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=np.minimum(TIN["erba"] * 1.35, 1), foglio=0.0015,
          extra=lambda P, N, c: mescola(np.repeat(np.minimum(TIN["erba"] * 1.35, 1)[None, :], len(P), 0), smooth(0.0, 0.2, P[:, 2] - quota(P[:, 0], P[:, 1])), TIN["erba_secca"], 0.55))
    unisci("erba", "suolo")
    if ERBA: difetto("erba", f"{n} ciuffi d'erba, più fitti contro il basamento dove non si calpesta", R.dati["segni"]["erba_al_piede"]["motivo"])

difetto("luogo", {"piazza": "in piazza, sull'acciottolato", "margine": "al margine del villaggio, su terra battuta ed erba, calpestato davanti alla bocca",
                  "cortile_del_signore": "nel cortile del signore, su lastre di pietra squadrate"}[LUO], "luogo della scheda delle variabili")
