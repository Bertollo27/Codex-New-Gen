# Forma della macrocategoria BARCA (mezzi d'acqua: piroga monossile, barchino a fondo piatto, barca a fasciame sovrapposto,
# barca a fasciame a paro, chiatta o traghetto, nave da carico (cocca), galea).
# Struttura minima: uno scafo fatto a stazioni (sezioni a superellisse fra chiglia e capodibanda, larghezza e insellatura
# che cambiano lungo la lunghezza), il fasciame che lo chiude, le ordinate dentro e qualcosa per muoverlo.
# Tutto il resto viene dalla scheda delle variabili (ricerca-reale/schede-variabili/barca.json, mappata in regole/barca.json):
# famiglia, propulsione, uso, carico, posizione, poppa, timone, finitura.
# La esegue l'anello «forma» della catena con R, CTX, SEME_P. La barca va lungo X con la prua verso +X; Z in alto.
# Nelle coordinate della barca il fondo interno a metà scafo sta a z = 0; la posizione (in acqua, in secco, capovolta,
# in cantiere) la mette al suo posto con una posa unica per tutte le parti. Sinistra della barca = +Y.
# Il fasciame è un solo foglio (spessore verso fuori): sovrapposto = gradino a dente di sega a ogni corso, a paro = liscio
# coi comenti scuri. Le ordinate sono pezzi dello stesso foglio (stessi vertici, spessore verso dentro), quindi toccano
# per costruzione; le parti solide toccano il fasciame attraverso «toppe» fitte stese sulla sua faccia (il controllo dei
# contatti misura da vertice a vertice). Persone e animali sono creature: non si fanno qui.
import bpy, bmesh, math, json, os
import numpy as np
from mathutils import Vector
from legno import *
import legno
from regole import CARTELLA_REGOLE

def _matd(nome): return json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", nome + ".json"), encoding="utf-8"))
def _mat(nome): return {k: lin(v) for k, v in _matd(nome)["colori"].items()}
FER = _mat("metallo-ferro_battuto"); TIN = _mat("tinte-contenuti_e_segni"); VER = _mat("verghe-nocciolo")
TER_B = [lin(t) for t in _matd("terra-battuta-bruna")["tinte"]]; TER_C = [lin(t) for t in _matd("terra-battuta-chiara")["tinte"]]
PIE_ = [lin(t) for t in _matd("pietra-arenaria-bruna")["tinte"]]

FAM = R.scheda("famiglia") or "barca_a_fasciame_sovrapposto"; PRO = R.scheda("propulsione") or "remi"; USO = R.scheda("uso") or "pesca"
CAR = R.scheda("carico") or "vuota"; POS = R.scheda("posizione") or "in_acqua_ormeggiata"; POP = R.scheda("poppa") or "a_punta"
TIM = R.scheda("timone") or "remo_laterale"; FIN = R.scheda("finitura") or "legno_catramato"
_var = R.registro.get("variabili", {})
def non_si_applica(g, perche):
    if g in _var: _var[g]["stato"] = f"non si applica: {perche}"
RR = R.caso("barca")
PIROGA = FAM == "piroga_monossile"; BARCHINO = FAM == "barchino_a_fondo_piatto"; SOVR = FAM == "barca_a_fasciame_sovrapposto"
PARO = FAM == "barca_a_fasciame_a_paro"; CHIATTA = FAM == "chiatta_o_traghetto"; COGGA = FAM == "nave_da_carico_cogga"; GALEA = FAM == "galea"
PICCOLA = PIROGA or BARCHINO or SOVR or PARO

# ---------------------------------------------------------------- coerenze che la scelta del master può aver scavalcato
if PRO == "vela_latina" and (SOVR or COGGA or BARCHINO or CHIATTA): non_si_applica("propulsione", "la vela latina sta sugli scafi a paro del Mediterraneo"); PRO = "vela_quadra"
if PRO == "vela_quadra" and (PARO or GALEA): non_si_applica("propulsione", "sullo scafo a paro va la vela latina"); PRO = "vela_latina"
if PIROGA and PRO in ("vela_quadra", "vela_latina"): non_si_applica("propulsione", "la piroga va a pagaia"); PRO = "remi"
if COGGA and PRO != "vela_quadra": non_si_applica("propulsione", "la cocca va a vela quadra"); PRO = "vela_quadra"
if PRO == "pertica" and not (PIROGA or BARCHINO or CHIATTA): non_si_applica("propulsione", "la pertica spinge solo gli scafi bassi d'acqua ferma"); PRO = "remi"
if POS == "capovolta_sulla_riva" and not PICCOLA: non_si_applica("posizione", "si capovolgono solo le barche piccole"); POS = "tirata_in_secco"
if POS == "tirata_in_secco" and COGGA: non_si_applica("posizione", "la cocca non si tira in secco a braccia"); POS = "in_acqua_ormeggiata"
if POS == "capovolta_sulla_riva":
    if CAR != "vuota": non_si_applica("carico", "una barca capovolta è vuota"); CAR = "vuota"
    if PRO in ("vela_quadra", "vela_latina"): non_si_applica("propulsione", "l'albero si toglie prima di capovolgerla"); PRO = "remi"
if CAR in ("persone", "animali"): non_si_applica("carico", "persone e animali sono creature, non si fanno qui"); CAR = "vuota"
if USO == "pesca" and (COGGA or GALEA or CHIATTA): non_si_applica("uso", "non è una barca da pesca"); USO = "trasporto_merci"
if USO == "guerra" and not (SOVR or COGGA or GALEA): non_si_applica("uso", "non è una barca da guerra"); USO = "trasporto_merci"
if CHIATTA and POP != "a_specchio": non_si_applica("poppa", "la chiatta ha le teste piatte"); POP = "a_specchio"
if PIROGA and POP == "a_specchio": non_si_applica("poppa", "la piroga è un tronco scavato"); POP = "tonda"
if GALEA and POP == "a_specchio": non_si_applica("poppa", "la galea ha la poppa tonda o a punta"); POP = "tonda"
if PIROGA and TIM != "nessuno": non_si_applica("timone", "la piroga si governa con la pagaia"); TIM = "nessuno"
if COGGA and TIM != "timone_assiale": non_si_applica("timone", "la cocca ha il timone sul dritto di poppa"); TIM = "timone_assiale"
if TIM == "timone_assiale" and POP == "tonda": non_si_applica("timone", "il timone assiale vuole un dritto o uno specchio"); TIM = "remo_laterale"
if TIM == "nessuno" and not PICCOLA: non_si_applica("timone", "uno scafo grande ha sempre un timone"); TIM = "remo_laterale"
if PIROGA and FIN != "legno_catramato": non_si_applica("finitura", "la piroga è legno nudo, scurito dall'acqua"); FIN = "legno_catramato"
if PIROGA: non_si_applica("finitura", "la piroga è legno nudo, scurito dall'acqua e dal fuoco con cui è stata scavata")
VELA = PRO in ("vela_quadra", "vela_latina"); DIPINTA = FIN == "dipinta_a_bande"; POLENA = FIN == "polena_scolpita"
CLINKER = SOVR or COGGA; CARVEL = PARO or GALEA or BARCHINO or CHIATTA

# ---------------------------------------------------------------- misure e forma dello scafo
L = R.misura("lunga_" + FAM); H = L / R.misura("lunga_su_alta_" + FAM); B = H * R.misura("larga_su_alta_" + FAM)
SC = max(1.0, L / 7.0) ** 0.6                                   # legnami più grossi sulle navi grandi
TP = 0.045 if PIROGA else R.misura("fasciame") * SC
N = (R.scelta("corsi_sovrapposto") + (6 if COGGA else 0)) if CLINKER else ((R.scelta("corsi_paro") + (4 if GALEA else 0)) if CARVEL else 1)
#        pe_prua q_prua pe_poppa q_poppa  n   svaso insell_prua insell_poppa cavallino slancio
FORMA = {"piroga_monossile":             (3.0, .7, 3.0, .7, 2.6, .05, .25, .25, .03, .4),
         "barchino_a_fondo_piatto":      (2.0, 1.0, 3.5, .8, 9.0, .30, .45, .20, .18, .6),
         "barca_a_fasciame_sovrapposto": (2.0, 1.0, 2.0, 1.0, 1.8, .18, .70, .70, .40, .55),
         "barca_a_fasciame_a_paro":      (2.2, .9, 2.6, .8, 2.3, .12, .55, .45, .20, .45),
         "chiatta_o_traghetto":          (7.0, .5, 7.0, .5, 12.0, .05, .50, .50, .05, 1.4),
         "nave_da_carico_cogga":         (2.5, .9, 4.5, .7, 3.5, .12, .45, .25, .18, .7),
         "galea":                        (2.4, 1.0, 2.4, .9, 2.2, .15, .40, .40, .10, .3)}
PE_P, Q_P, PE_S, Q_S, NS, FL, IN_P, IN_S, CAV, SL = FORMA[FAM]
U_B, U_S = 0.999, -0.999                                         # estremi dello scafo in u = x / (L/2)
if POP == "tonda": PE_S, Q_S = 1.6, 0.6
if POP == "a_specchio": PE_S, Q_S = max(PE_S, 3.5), min(Q_S, 0.7); U_S = -0.88; IN_S = min(IN_S, 0.3)
if CHIATTA: U_B, U_S = 0.9, -0.9
SPECCHIO_P = CHIATTA                                             # la chiatta ha la testa piatta anche a prua

def bmezza(u):
    u = np.asarray(u, float); au = np.abs(u)
    pe = np.where(u >= 0, PE_P, PE_S); q = np.where(u >= 0, Q_P, Q_S)
    return B / 2 * np.clip(1 - au ** pe, 0, 1) ** q
EK = 8.0 if CHIATTA else 3.5
def zkel(u):
    u = np.asarray(u, float); return H * np.where(u >= 0, IN_P, IN_S) * np.abs(u) ** EK
def zsh(u):
    u = np.asarray(u, float); return H * (1 + CAV * np.abs(u) ** 2.2)
def _sec(t):
    th = np.clip(t, 0, 1) * np.pi / 2
    return np.sin(th) ** (2 / NS) * (1 - FL * (1 - t)), 1 - np.cos(th) ** (2 / NS)
_k = max(1.0, NS / 2); _s = np.linspace(0, 1, 6001)          # campioni fitti agli estremi: la superellisse è ripida in t≈0 e t≈1
TT = _s ** _k / (_s ** _k + (1 - _s) ** _k); _y0, _z0 = _sec(TT)
_arc = np.r_[0, np.cumsum(np.hypot(np.diff(_y0 * B / 2), np.diff(_z0 * H)))]
GIRO = float(_arc[-1]); AA = _arc / GIRO
def t_di_a(a): return np.interp(a, AA, TT)
def a_di_t(t): return np.interp(t, TT, AA)
def a_di_z0(z0):
    z0 = np.clip(z0, 0, 1); return a_di_t(np.arccos(np.clip(1 - z0, 0, 1) ** (NS / 2)) * 2 / np.pi)

def spost(a):
    """Gradino del fasciame sovrapposto: il corso di sopra copre quello di sotto e sporge del suo spessore."""
    if not CLINKER: return np.zeros_like(np.asarray(a, float))
    a = np.asarray(a, float); s = (a * N) % 1.0
    return TP * (1 - s) * (a < 0.9999)

def sez(u, a, side, gradino=True):
    """Punto della faccia interna del fasciame: stazione u (−1 poppa, +1 prua), girata a (0 chiglia, 1 capodibanda), lato ±1."""
    u, a, side = np.broadcast_arrays(np.asarray(u, float), np.asarray(a, float), np.asarray(side, float))
    t = t_di_a(a); y0, z0 = _sec(t); b = bmezza(u); zk = zkel(u); zs = zsh(u)
    y = side * b * y0; z = zk + (zs - zk) * z0
    if gradino and CLINKER:
        dt = 2e-4; y1, z1 = _sec(np.clip(t + dt, 0, 1)); y2, z2 = _sec(np.clip(t - dt, 0, 1))
        dy = b * (y1 - y2); dz = (zs - zk) * (z1 - z2); nn = np.hypot(dy, dz) + 1e-12
        d = spost(a); y = y + side * dz / nn * d; z = z - dy / nn * d
    x = u * L / 2 + np.sign(u) * SL * np.abs(u) ** 6 * (z - zk)
    return np.stack([x, y, z], -1)

def normale(u, a, side):
    """Normale verso fuori della faccia del fasciame (differenze finite sulla superficie)."""
    e = 2e-4; u, a, side = np.broadcast_arrays(np.asarray(u, float), np.asarray(a, float), np.asarray(side, float))
    Pu = sez(u + e, a, side) - sez(u - e, a, side); Pa = sez(u, np.clip(a + e, 0, 1), side) - sez(u, np.clip(a - e, 0, 1), side)
    n = np.cross(Pu, Pa); n /= (np.linalg.norm(n, axis=-1, keepdims=True) + 1e-12)
    P = sez(u, a, side); zm = zkel(u) + 0.6 * (zsh(u) - zkel(u))
    ref = np.stack([np.zeros_like(u), P[..., 1], P[..., 2] - zm], -1)
    sg = np.sign((n * ref).sum(-1)); sg = np.where(sg == 0, 1.0, sg)
    return n * sg[..., None]

def u_di_x(x): return np.asarray(x, float) / (L / 2)
def y_dentro(u, z):
    """Mezza larghezza interna del fasciame alla quota z (stazione u)."""
    zk, zs = zkel(u), zsh(u); a = a_di_z0((z - zk) / np.maximum(zs - zk, 1e-6))
    return sez(u, a, 1.0)[..., 1]
Z_WL = R.misura("immersione") * H                                # linea di galleggiamento a metà scafo
difetto("barca", f"{FAM.replace('_', ' ')} lunga {L:.2f} m, larga {B:.2f} m, alta {H:.2f} m" + (f", {N} corsi di fasciame per lato" if not PIROGA else ""),
        "famiglia e proporzioni dalla scheda delle variabili")

# ---------------------------------------------------------------- posa: dove sta la barca (una sola posa per tutte le parti)
M_B = np.eye(3); T_B = np.zeros(3)
def POSA_B(P): return P @ M_B.T + T_B
def posa_pt(P): return np.asarray(P, float) @ M_B.T + T_B

# ---------------------------------------------------------------- costruttori (come nel carro)
def rot_x(a): c, s = math.cos(a), math.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def rot_y(a): c, s = math.cos(a), math.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rot_z(a): c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
ZY = np.array([[1.0, 0, 0], [0, 0, 1], [0, -1, 0]]); ZX = np.array([[0.0, 0, 1], [0, 1, 0], [-1, 0, 0]])
def muovi(bm, M=None, T=(0, 0, 0)):
    M = np.eye(3) if M is None else np.asarray(M, float); T = np.asarray(T, float)
    for v in bm.verts: v.co = Vector(tuple(M @ np.array(v.co) + T))
    if np.linalg.det(M) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.normal_update(); return bm
def scatola(x0, x1, y0, y1, z0, z1): return prisma([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1)
def sezioni(cent, lat, su, larghi, alti, tondo=False, n_t=10):
    bm = bmesh.new(); anelli = []
    for p, l, u, w, h in zip(cent, lat, su, larghi, alti):
        if tondo: pts = [p + l * w / 2 * math.cos(a) + u * h / 2 * math.sin(a) for a in np.linspace(0, 2 * math.pi, n_t, endpoint=False)]
        else: pts = [p + l * w / 2 * a + u * h / 2 * b for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        anelli.append([bm.verts.new(tuple(q)) for q in pts])
    k = len(anelli[0])
    for A, Bn in zip(anelli, anelli[1:]):
        for i in range(k): bm.faces.new((A[i], A[(i + 1) % k], Bn[(i + 1) % k], Bn[i]))
    bm.faces.new(anelli[0][::-1]); bm.faces.new(anelli[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm
def _ricampiona(pts, passo):
    P = np.asarray(pts, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    n = max(2, int(s[-1] / passo) + 1); ss = np.linspace(0, s[-1], n)
    return np.c_[[np.interp(ss, s, P[:, i]) for i in range(3)]].T, ss / s[-1]
def asta(pts, w0, h0, w1=None, h1=None, tondo=False, su=(0, 0, 1), passo=0.05, larghi=None, alti=None, n_t=10):
    """Trave o palo lungo i punti pts; sezione da w0×h0 a w1×h1 (o profili larghi/alti in funzione di t ∈ [0,1])."""
    C, t = _ricampiona(pts, passo)
    tg = np.gradient(C, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None]
    up = np.asarray(su, float); lat = np.cross(up, tg)
    bad = np.linalg.norm(lat, axis=1) < 1e-6
    if bad.any(): lat[bad] = np.cross([1.0, 0, 0], tg[bad])
    lat /= np.linalg.norm(lat, axis=1)[:, None]; uu = np.cross(tg, lat)
    w1 = w0 if w1 is None else w1; h1 = h0 if h1 is None else h1
    W = larghi(t) if larghi else w0 + (w1 - w0) * t; Hh = alti(t) if alti else h0 + (h1 - h0) * t
    return sezioni(C, lat, uu, W, Hh, tondo=tondo, n_t=n_t)
def tubo(pts, r, giri=8):
    pts = np.asarray(pts, float); tg = np.gradient(pts, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None]
    up = np.array([0.0, 0.0, 1.0]); bm = bmesh.new(); an = []
    for p, t in zip(pts, tg):
        a = np.cross(t, up if abs(t[2]) < 0.9 else np.array([1.0, 0, 0])); a /= np.linalg.norm(a); b = np.cross(t, a)
        an.append([bm.verts.new(tuple(p + r * (math.cos(f) * a + math.sin(f) * b))) for f in np.linspace(0, 2 * math.pi, giri, endpoint=False)])
    for i in range(len(an) - 1):
        for j in range(giri): bm.faces.new((an[i][j], an[i][(j + 1) % giri], an[i + 1][(j + 1) % giri], an[i + 1][j]))
    bm.faces.new(an[0][::-1]); bm.faces.new(an[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm
def griglia_pts(P, chiudi_su=False):
    """Foglio da una griglia di punti P[i, j] (mondo); le facce seguono l'ordine i, j."""
    bm = bmesh.new(); ni, nj = P.shape[:2]
    V = [[bm.verts.new(tuple(map(float, P[i, j]))) for j in range(nj)] for i in range(ni)]
    for i in range(ni - 1):
        for j in range(nj - 1): bm.faces.new((V[i][j], V[i + 1][j], V[i + 1][j + 1], V[i][j + 1]))
    bm.normal_update(); return bm
def griglia(xs, ys, fz):
    X, Y = np.meshgrid(xs, ys, indexing="ij"); return griglia_pts(np.stack([X, Y, fz(X, Y)], -1))
def cumulo(cx, cy, z0, lx, ly, h, giri=None, esp=2.6, gonfio=0.0, base=0.98):
    bm = bmesh.new(); n = giri or int(np.clip(2 * (lx + ly) / 0.03, 24, 200)); an = []
    th = np.linspace(0, 2 * math.pi, n, endpoint=False); ca, sa = np.cos(th), np.sin(th)
    def se(c): return np.sign(c) * np.abs(c) ** (2 / esp)
    for t in np.linspace(0, 1, 14):
        k = base if t == 0 else math.sqrt(max(0.0, 1 - t ** 2)) * (1 + gonfio * math.sin(math.pi * min(1, t * 1.6)))
        an.append([bm.verts.new((cx + lx / 2 * k * se(a), cy + ly / 2 * k * se(b), z0 + h * t)) for a, b in zip(ca, sa)])
    top = bm.verts.new((cx, cy, z0 + h))
    for A, Bn in zip(an, an[1:]):
        for i in range(n): bm.faces.new((A[i], A[(i + 1) % n], Bn[(i + 1) % n], Bn[i]))
    bm.faces.new(an[0][::-1])
    for i in range(n): bm.faces.new((an[-1][i], an[-1][(i + 1) % n], top))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm
def fondi(bms):
    out = bmesh.new()
    for b in bms:
        me = bpy.data.meshes.new("_t"); b.to_mesh(me); b.free(); out.from_mesh(me); bpy.data.meshes.remove(me)
    return out
def lastra_xz(pts_xz, y0, y1):
    """Lastra col profilo nel piano XZ, spessa da y0 a y1 (timone, specchio di poppa visto di fianco)."""
    bm = prisma([(float(x), float(z)) for x, z in pts_xz], y0, y1)
    return muovi(bm, np.array([[1.0, 0, 0], [0, 0, 1], [0, 1, 0]]))
CONSUMO = R.segno("spigoli_consumati")
def legno_(nome, bm, asse, extra=None, vox=0.005, posa=POSA_B, smusso=0.003, spig=0.0016, locale=None):
    pezzo(nome, bm, vox, asse, smusso=smusso, spigoli=spig * (0.7 + 0.6 * (CONSUMO or 0)), extra=extra, posa=posa, locale=locale)
    return nome
def ferro(nome, bm, vox=0.002, posa=POSA_B, extra=None):
    pezzo(nome, bm, vox, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=FER["base"], posa=posa, extra=extra)
    return nome
def oggetto(nome, bm, colore, vox=0.004, extra=None, posa=POSA_B, foglio=None, locale=None, smusso=0.0):
    pezzo(nome, bm, vox, 2, smusso=smusso, spigoli=0.0, materia="oggetto", colore=colore, extra=extra, posa=posa, foglio=foglio, locale=locale)
    return nome
def tela(nome, bm, colore, extra=None, posa=POSA_B, spessore=0.002):
    pezzo(nome, bm, 0.004, 2, smusso=0.0, spigoli=0.0, materia="tessuto", colore=colore, extra=extra, posa=posa, foglio=spessore)
    return nome

# ---------------------------------------------------------------- colori dello scafo
PITT = [TIN["pittura_rossa"], TIN["pittura_bianca"], TIN["pittura_gialla"], TIN["pittura_blu"], TIN["pittura_verde"]]
i_p = int(RR.integers(0, len(PITT))); BANDE = [PITT[i_p], PITT[(i_p + 1 + int(RR.integers(0, 4))) % len(PITT)]]
ALGHE = R.segno("alghe"); COLATO = R.segno("catrame_colato"); SCROST = R.segno("pittura_scrostata") if (DIPINTA or POLENA) else None
RIFATTA = R.segno("tavola_rifatta") if not PIROGA else None
K_RIF = int(RR.integers(1, max(2, N - 1))); X_RIF = float(RR.uniform(-0.3, 0.3)) * L / 2; LR_RIF = float(RR.uniform(0.9, 1.6))
def a_k_di(P):
    """Girata e corso di un punto (coordinate della barca, prima della posa): per bande, comenti, tavola rifatta."""
    u = np.clip(u_di_x(P[:, 0]), -1, 1); zk, zs = zkel(u), zsh(u); a = a_di_z0((P[:, 2] - zk) / np.maximum(zs - zk, 1e-6))
    return a, np.minimum((a * N).astype(int), N - 1), (a * N) % 1.0
def colore_scafo(P, N_, c):
    a, k, s = a_k_di(P); z = P[:, 2]
    if PIROGA:
        c = mescola(c, np.ones(len(P)), COL["sporco"], 0.35); c = mescola(c, smooth(0.3, 0.9, rumore(P * [0.3, 1, 1], 6, 4, 11)), COL["sporco"], 0.35)
        c = mescola(c, smooth(0.55, 0.85, rumore(P, 30, 3, 12)), TIN["cenere"], 0.35)           # segni del fuoco con cui è scavata
    else:
        tar = TIN["catrame_scuro"]
        sopra = z > Z_WL + 0.04
        if DIPINTA:
            band = np.where(k % 2 == 0, 1.0, 0.0)
            c = mescola(c, sopra.astype(float) * band, BANDE[0], 0.85); c = mescola(c, sopra.astype(float) * (1 - band), BANDE[1], 0.85)
            c = mescola(c, (~sopra).astype(float), tar, 0.93)
        elif POLENA:
            c = mescola(c, np.ones(len(P)), tar, 0.9); c = mescola(c, (k >= N - 1).astype(float), BANDE[0], 0.85)
        else:
            c = mescola(c, np.ones(len(P)), tar, 0.9 + 0.06 * smooth(0.3, 0.8, rumore(P, 4, 3, 13)))
        if SCROST: c = mescola(c, sopra * smooth(0.95 - 0.04 * SCROST, 0.99 - 0.03 * SCROST, rumore(P * [0.5, 1, 1], 5, 3, 14)), COL["consumato"], 0.8)
        if CLINKER: c = mescola(c, (s < 0.07).astype(float), COL["sporco"] * 0.5, 0.6)            # ombra sotto il labbro del corso
        else: c = mescola(c, (np.minimum(s, 1 - s) < 0.025).astype(float), tar * 0.6, 0.85)        # comenti calafatati
        if COLATO: c = mescola(c, smooth(0.72, 0.9, rumore(P * [1, 1, 0.06], 7, 3, 15)) * smooth(0.6, 0.0, s), tar * 0.5, 0.8 * COLATO)
        if RIFATTA: c = mescola(c, ((k == K_RIF) & (np.abs(P[:, 0] - X_RIF) < LR_RIF / 2)).astype(float), COL["consumato"] * 1.15, 0.75)
    if ALGHE: c = mescola(c, smooth(Z_WL + 0.03, Z_WL - 0.1, z) * smooth(0.2, 0.8, rumore(P, 12, 3, 16)), TIN["alga"], 0.7 * ALGHE)
    c = mescola(c, smooth(Z_WL - 0.05, Z_WL - 0.3, z), COL["sporco"] * 0.6, 0.35)
    return c
def colore_dentro(P, N_, c):
    c = mescola(c, smooth(0.2, 0.9, rumore(P, 5, 3, 17)), COL["sporco"], 0.35)
    if not PIROGA and (FIN == "legno_catramato"): c = mescola(c, np.ones(len(P)), TIN["catrame_scuro"], 0.55)
    return c
def vernice(col, forza=0.85):
    def f(P, N_, c):
        c = mescola(c, np.ones(len(P)), col, forza)
        if SCROST: c = mescola(c, smooth(0.95 - 0.04 * SCROST, 0.99 - 0.03 * SCROST, rumore(P, 5, 3, 18)), COL["consumato"], 0.8)
        return c
    return f
COL_LEGNI = vernice(BANDE[0], 0.8) if (DIPINTA or POLENA) else (lambda P, N_, c: mescola(c, np.ones(len(P)), TIN["catrame_scuro"], 0.45) if not PIROGA else c)

# ---------------------------------------------------------------- fasciame: un foglio solo, spessore verso fuori
DS = float(np.clip(L / 700, 0.008, 0.05))
U = np.arange(U_S, U_B + 1e-9, DS / (L / 2)); U[-1] = U_B
if CLINKER:
    m_ = max(4, int(GIRO / N / 0.025) + 1)
    A = np.unique(np.r_[[(k + j / (m_ - 1) * 0.985) / N for k in range(N) for j in range(m_)], 1.0])
else:
    A = np.linspace(0, 1, max(24, int(GIRO / max(0.015, GIRO / 120)) + 1))
V = np.r_[-A[::-1], A[1:]]; SIDE = np.sign(V); AV = np.abs(V)
UU, VV = np.meshgrid(U, V, indexing="ij"); PM = sez(UU, np.abs(VV), np.sign(VV))
CANTIERE_BUCO = (POS == "in_cantiere" and not PIROGA and N >= 4)
def fasciame():
    bm = bmesh.new(); ni, nj = PM.shape[:2]
    Vt = [[bm.verts.new(tuple(map(float, PM[i, j]))) for j in range(nj)] for i in range(ni)]
    a_cut = (N - 2) / N
    for i in range(ni - 1):
        for j in range(nj - 1):
            if CANTIERE_BUCO and SIDE[j] > 0 and AV[j] >= a_cut - 1e-6 and -0.15 < U[i] < 0.45: continue   # corsi non ancora messi
            bm.faces.new((Vt[i][j], Vt[i + 1][j], Vt[i + 1][j + 1], Vt[i][j + 1]))
    # verso: in basso a metà scafo la normale deve guardare in giù (fuori)
    i0, j0 = ni // 2, nj // 2
    nrm = np.cross(PM[i0 + 1, j0] - PM[i0, j0], PM[i0, j0 + 1] - PM[i0, j0])
    if nrm[2] > 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.normal_update(); return bm
loc_piroga = (lambda P, N_: P + N_ * (0.004 * rumore(P * [0.25, 1, 1], 9, 3, 19))[:, None]) if PIROGA else None
pezzo("fasciame", fasciame(), 0.0, 0, smusso=0.0, spigoli=0.0, materia="oggetto" if (DIPINTA or POLENA) else "legno", colore=COL["consumato"] if (DIPINTA or POLENA) else None, foglio=TP, extra=colore_scafo, posa=POSA_B, locale=loc_piroga)
if CANTIERE_BUCO: difetto("cantiere", "gli ultimi due corsi del fianco sinistro non sono ancora messi: si vedono le ordinate", "posizione in cantiere")
difetto("fasciame", {True: f"sovrapposto: {N} corsi per lato, ognuno sporge sul corso di sotto", False: f"a paro: {N} corsi per lato, liscio, coi comenti calafatati"}[CLINKER] if not PIROGA
        else "tronco scavato: le pareti spesse quattro dita, segni d'ascia e di fuoco", "famiglia della scheda delle variabili")

# toppe fitte sulla faccia del fasciame: lì le parti solide misurano il contatto
TOPPE = []
def toppa(nome, x0, a0, side, hx, ha, fuori=False):
    """Pezzetto di superficie fitto (3,5 mm) stesa sulla faccia interna (o esterna) del fasciame attorno a (x0, a0, lato)."""
    du = 0.0034 / (L / 2); u0 = x0 / (L / 2)
    _a = np.linspace(0, 1, 400); _P = sez(np.full_like(_a, u0), _a, np.ones_like(_a), gradino=False)
    G = max(float(np.linalg.norm(np.diff(_P, axis=0), axis=1).sum()), 0.05)      # girata della sezione in quel punto (verso le teste è più corta)
    us = np.arange(u0 - hx / (L / 2), u0 + hx / (L / 2) + 1e-12, du)
    a_lo, a_hi = max(0.0, a0 - ha / G), min(1.0, a0 + ha / G); as_ = np.arange(a_lo, a_hi + 1e-12, 0.0034 / G)
    if len(as_) < 2: as_ = np.array([a_lo, a_hi])
    UU_, AA_ = np.meshgrid(us, as_, indexing="ij"); S_ = np.full_like(UU_, float(side))
    P = sez(UU_, AA_, S_); n = normale(UU_, AA_, S_)
    P = P + n * ((TP + 0.0006) if fuori else -0.0006)
    bm = griglia_pts(P)
    c = np.cross(P[1, 0] - P[0, 0], P[0, 1] - P[0, 0]); nm = n[0, 0]
    via = 1 if fuori else -1                                     # la toppa guarda lontano dal fasciame
    if np.dot(c, nm) * via < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.normal_update()
    pezzo(nome, bm, 0.0, 0, smusso=0.0, spigoli=0.0, materia="legno", foglio=0.0003, extra=colore_scafo if fuori else colore_dentro, posa=POSA_B)
    unisci(nome, "fasciame"); TOPPE.append(nome); return nome

# ---------------------------------------------------------------- ordinate: strisce dello stesso foglio, spessore verso dentro
PASSO_O = R.misura("ordinate_passo") * (1.6 if (COGGA or GALEA) else 1.0)
ORD_X = []
if not PIROGA:
    x_lo = (U_S + (0.06 if POP == "a_specchio" else 0.2)) * L / 2; x_hi = (U_B - (0.06 if SPECCHIO_P else 0.2)) * L / 2
    xs_o = np.arange(0, x_hi, PASSO_O); xs_o = np.r_[-np.arange(PASSO_O, -x_lo, PASSO_O)[::-1], xs_o]
    wr = 0.055 * SC; k_r = max(1, int(round(wr / 2 / DS)))
    bm = bmesh.new()
    for xo in xs_o:
        i_r = int(np.argmin(np.abs(U * L / 2 - xo))); i0, i1 = max(0, i_r - k_r), min(len(U) - 1, i_r + k_r)
        js = np.where(AV <= 0.975)[0]
        sub = PM[i0:i1 + 1][:, js]
        Vt = [[bm.verts.new(tuple(map(float, sub[i, j]))) for j in range(sub.shape[1])] for i in range(sub.shape[0])]
        for i in range(sub.shape[0] - 1):
            for j in range(sub.shape[1] - 1): bm.faces.new((Vt[i][j], Vt[i][j + 1], Vt[i + 1][j + 1], Vt[i + 1][j]))   # verso opposto al fasciame
        ORD_X.append(float(U[i_r] * L / 2))
    i0, j0 = len(U) // 2, len(V) // 2
    nrm = np.cross(PM[i0 + 1, j0] - PM[i0, j0], PM[i0, j0 + 1] - PM[i0, j0])
    if nrm[2] > 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)      # verso opposto al fasciame: spessore verso dentro
    bm.normal_update()
    pezzo("ordinate", bm, 0.0, 2, smusso=0.0, spigoli=0.0, materia="legno", foglio=0.03 * SC, extra=colore_dentro, posa=POSA_B)
    unisci("ordinate", "fasciame")
    difetto("ordinate", f"{len(ORD_X)} ordinate ogni {PASSO_O:.2f} m, dalla chiglia al capodibanda", "regole/barca.json misure.ordinate_passo")

# ---------------------------------------------------------------- chiglia, ruota di prua, dritto di poppa, specchi
def x_di(u, z): return u * L / 2 + np.sign(u) * SL * np.abs(u) ** 6 * (z - zkel(u))
if not PIROGA:
    if BARCHINO or CHIATTA: WK, HK = 0.14 * SC, 0.035 * SC
    else: WK, HK = 0.08 * SC, 0.13 * SC
    th_s = 0.0225 * SC / (L / 2)                                  # la chiglia entra a metà nello spessore degli specchi
    u_lo = (U_S - th_s) if POP == "a_specchio" else -0.8; u_hi = (U_B + th_s) if SPECCHIO_P else 0.8
    us = np.linspace(u_lo, u_hi, max(8, int((u_hi - u_lo) * L / 2 / 0.05)))
    zc = zkel(us) - TP - HK / 2 + 0.012
    legno_("chiglia", asta(np.c_[us * L / 2, 0 * us, zc], WK, HK, su=(0, 0, 1)), 0, extra=COL_LEGNI, vox=0.005 * SC ** 0.5)
    unisci("chiglia", toppa("toppa_chiglia", 0.0, 0.0, 1, 0.07, WK / 2 + 0.04, fuori=True))
    difetto("chiglia", "chiglia di trave" if HK > WK else "listone piatto sotto il fondo", "famiglia della scheda delle variabili")

WS, HS = 0.075 * SC, 0.11 * SC                                    # ruota: spessore in Y, profondità nel piano
def linea_testa(s, testa=0.0, riccio=False):
    """Linea della ruota di prua (s=+1) o del dritto di poppa (s=−1): lungo la chiglia, su per la testa dello scafo, oltre il capodibanda."""
    ue = U_B if s > 0 else U_S
    uk = np.linspace(0.72 * s, ue, 12); low = np.c_[x_di(uk, zkel(uk)), 0 * uk, zkel(uk) - TP * 0.5]
    a = np.linspace(0, 1, 16)[1:]; E = sez(np.full_like(a, ue), a, np.zeros_like(a), gradino=False)
    pts = np.r_[low, E]
    if testa > 0:
        d = pts[-1] - pts[-3]; d /= np.linalg.norm(d)
        ext = [pts[-1] + d * testa * f for f in (0.35, 0.7, 1.0)]
        pts = np.r_[pts, ext]
        if riccio:
            c = pts[-1]; r = testa * 0.35; ang0 = math.atan2(d[2], d[0] * s)
            for k, th in enumerate(np.linspace(0, 1.6 * math.pi, 14)[1:]):
                rr = r * (1 - 0.45 * th / (1.6 * math.pi))
                pts = np.r_[pts, [[c[0] + s * (rr * math.cos(ang0 + math.pi / 2 + th) - rr * math.cos(ang0 + math.pi / 2)), 0.0,
                                   c[2] + rr * math.sin(ang0 + math.pi / 2 + th) - rr * math.sin(ang0 + math.pi / 2)]]]
    # spostata verso fuori di poco: le teste del fasciame entrano nella battura
    tg = np.gradient(pts, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None]
    nrm = np.c_[tg[:, 2] * s, 0 * tg[:, 0], -tg[:, 0] * s]
    return pts + nrm * (HS / 2 - 0.036 * SC)
TESTA_P = (0.32 * H if SOVR else 0.12 * H if not CHIATTA else 0)
ATTACCO_P = None
if not SPECCHIO_P:
    nome_p = "testata_prua" if PIROGA else "ruota_prua"
    pts = linea_testa(+1, TESTA_P if not PIROGA else 0.04, riccio=SOVR and not POLENA)
    legno_(nome_p, asta(pts, HS if not PIROGA else 0.16, WS if not PIROGA else 0.2, su=(0, 1, 0), passo=0.03), 0, extra=COL_LEGNI, vox=0.004 * SC ** 0.5)
    unisci(nome_p, toppa("toppa_prua", 0.85 * L / 2, 0.0, 1, 0.06, (0.1 if PIROGA else WS / 2) + 0.05, fuori=True))
    if not PIROGA: unisci(nome_p, "chiglia")
    ATTACCO_P = (nome_p, pts[-1] if not (SOVR and not POLENA) else pts[-16])
if POP != "a_specchio":
    nome_s = "testata_poppa" if PIROGA else "dritto_poppa"
    pts_s = linea_testa(-1, TESTA_P if not PIROGA else 0.04, riccio=SOVR)
    legno_(nome_s, asta(pts_s, HS if not PIROGA else 0.16, WS if not PIROGA else 0.2, su=(0, 1, 0), passo=0.03), 0, extra=COL_LEGNI, vox=0.004 * SC ** 0.5)
    unisci(nome_s, toppa("toppa_poppa", -0.85 * L / 2, 0.0, 1, 0.06, (0.1 if PIROGA else WS / 2) + 0.05, fuori=True))
    if not PIROGA: unisci(nome_s, "chiglia")
    PTS_S = pts_s

def specchio(nome, s):
    """Specchio (testa piatta) all'estremo u = U_S (s=−1) o U_B (s=+1): il profilo della sezione, inclinato come lo scafo."""
    ue = U_S if s < 0 else U_B; th = 0.045 * SC
    a = np.linspace(0, 1, 30); Pp = sez(np.full_like(a, ue), a, np.ones_like(a)); Pm = sez(np.full_like(a, ue), a[::-1], -np.ones_like(a))
    n_p = normale(np.full_like(a, ue), a, np.ones_like(a)); n_m = normale(np.full_like(a, ue), a[::-1], -np.ones_like(a))
    ring = np.r_[Pp + n_p * (TP + 0.012), Pm + n_m * (TP + 0.012)]
    ring[:, 2] = np.minimum(ring[:, 2], zsh(ue) + 0.015)
    ring = ring + np.array([-s * 0.012, 0, 0])                    # entra di poco nelle teste del fasciame
    dirx = np.array([s * th, 0, 0]); bm = bmesh.new()
    A_ = [bm.verts.new(tuple(p - dirx * 0.0 - np.array([-s * 0.0, 0, 0]))) for p in ring]
    B_ = [bm.verts.new(tuple(p + dirx)) for p in ring]
    k = len(ring)
    for i in range(k): bm.faces.new((A_[i], A_[(i + 1) % k], B_[(i + 1) % k], B_[i]))
    bm.faces.new(A_[::-1]); bm.faces.new(B_); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    legno_(nome, bm, 1, extra=COL_LEGNI, vox=0.005 * SC ** 0.5)
    unisci(nome, "chiglia")                                        # la chiglia entra nello spessore dello specchio
    return nome, ring
SPEC_S = specchio("specchio_poppa", -1) if POP == "a_specchio" else None
SPEC_P = specchio("specchio_prua", +1) if SPECCHIO_P else None
difetto("poppa", {"a_punta": "a punta come la prua, col dritto di poppa", "a_specchio": "a specchio: la poppa finisce con una tavola piatta",
                  "tonda": "tonda e piena, che si chiude sul dritto"}[POP], "poppa della scheda delle variabili")

# ---------------------------------------------------------------- capodibanda
WG, HG = 0.05 * SC, 0.06 * SC
if not PIROGA:
    for s, lato in ((1, "sx"), (-1, "dx")):
        u_lo = (U_S + 0.015) if POP == "a_specchio" else -0.9; u_hi = (U_B - 0.015) if SPECCHIO_P else 0.9
        us = np.linspace(u_lo, u_hi, max(10, int((u_hi - u_lo) * L / 2 / 0.05)))
        P = sez(us, np.ones_like(us), np.full_like(us, s)); n = normale(us, np.ones_like(us), np.full_like(us, s))
        nh = n.copy(); nh[:, 2] = 0; nh /= np.linalg.norm(nh, axis=1)[:, None]
        C = P - nh * (WG / 2 - 0.004) + np.array([0, 0, -HG / 2 + 0.012])
        legno_(f"capodibanda_{lato}", asta(C, WG, HG, su=(0, 0, 1), passo=0.04), 0, extra=COL_LEGNI, vox=0.0045 * SC ** 0.5)
        unisci(f"capodibanda_{lato}", toppa(f"toppa_capodibanda_{lato}", 0.0, 1.0, s, 0.06, HG + 0.02))
    CAPO = "capodibanda_*"
else:
    CAPO = "fasciame"

# ---------------------------------------------------------------- pagliolo (le tavole sul fondo, dove si posa il carico)
HP = (0.05 if (BARCHINO or CHIATTA) else 0.13 if PIROGA else 0.1) * H
Z_P = HP
def y_pag(x): return y_dentro(u_di_x(x), Z_P) + 0.005
xs_ok = np.linspace(-L / 2 * 0.95, L / 2 * 0.95, 400); ok = (zkel(u_di_x(xs_ok)) < Z_P - 0.02 * SC) & (u_di_x(xs_ok) > U_S + 0.04) & (u_di_x(xs_ok) < U_B - 0.04)
X_P0, X_P1 = float(xs_ok[ok].min()) * 0.92, float(xs_ok[ok].max()) * 0.92
if not COGGA:
    xp = np.linspace(X_P0, X_P1, max(8, int((X_P1 - X_P0) / 0.05)))
    yp = y_pag(xp)
    poly = [(float(x), float(y)) for x, y in zip(xp, yp)] + [(float(x), float(-y)) for x, y in zip(xp[::-1], yp[::-1])]
    def tavole_pag(P, N_, c):
        c = mescola(c, (np.abs(((P[:, 1] / 0.13) % 1) - 0.5) > 0.46).astype(float), COL["sporco"] * 0.5, 0.7)
        return colore_dentro(P, N_, c)
    legno_("pagliolo", prisma(poly, Z_P - 0.022, Z_P), 0, extra=tavole_pag, vox=0.007 * SC ** 0.5)
    unisci("pagliolo", toppa("toppa_pagliolo", 0.0, float(a_di_z0((Z_P - 0.011) / H)), 1, 0.06, 0.04))
Z_P1 = Z_P

# ---------------------------------------------------------------- banchi
BANCHI = []                                                         # (nome, x, z_sopra, y_dentro)
X_ALB = {"vela_quadra": 0.0, "vela_latina": 0.28}.get(PRO, None)
if X_ALB is not None: X_ALB = X_ALB * L / 2 + float(RR.uniform(-0.03, 0.03)) * L / 2
def banco(nome, x, wb=0.2 * SC, tb=0.035 * SC, frac=None):
    u = u_di_x(x); frac = frac or R.misura("banco_alto"); z = float(zkel(u) + frac * (zsh(u) - zkel(u)))
    x0, x1 = x - wb / 2, x + wb / 2; y0, y1 = float(y_dentro(u_di_x(x0), z)) + 0.006, float(y_dentro(u_di_x(x1), z)) + 0.006
    legno_(nome, prisma([(x0, -y0), (x1, -y1), (x1, y1), (x0, y0)], z - tb, z), 1, extra=COL_LEGNI, vox=0.0045 * SC ** 0.5)
    a_b = float(a_di_z0((z - zkel(u)) / (zsh(u) - zkel(u))))
    unisci(nome, toppa("toppa_" + nome, x, a_b, 1, wb / 2 + 0.02, 0.05))
    BANCHI.append((nome, x, z, min(y0, y1))); return nome
if PICCOLA and not PIROGA:
    nb = R.scelta("banchi")
    xs_b = list(np.linspace(-0.42, 0.42, nb) * L / 2) if nb > 1 else [0.0]
    if X_ALB is not None:
        k = int(np.argmin(np.abs(np.array(xs_b) - X_ALB))); xs_b[k] = X_ALB
    for k, x in enumerate(sorted(xs_b)): banco(f"banco_{k + 1}", float(x))
    difetto("banchi", f"{len(BANCHI)} banchi da voga, appoggiati sul fasciame", "regole/barca.json struttura.banchi")
elif GALEA:
    xs_b = np.arange(-0.38, 0.38, 1.15 / (L / 2)) * L / 2; bms = []
    u = 0.0; z = float(zsh(0) * 0.86)
    for x in xs_b:
        x0, x1 = x - 0.14, x + 0.14; y0, y1 = float(y_dentro(u_di_x(x0), z)) + 0.006, float(y_dentro(u_di_x(x1), z)) + 0.006
        bms.append(prisma([(x0, -y0), (x1, -y1), (x1, y1), (x0, y0)], z - 0.05, z))
    legno_("banchi", fondi(bms), 1, extra=COL_LEGNI, vox=0.008)
    unisci("banchi", toppa("toppa_banchi", float(xs_b[len(xs_b) // 2]), float(a_di_z0(0.86 - zkel(0) / H)), 1, 0.16, 0.05))
    BANCHI.append(("banchi", float(xs_b[len(xs_b) // 2]), z, float(y_dentro(0, z))))
    legno_("corsia", scatola(-0.4 * L / 2, 0.4 * L / 2, -0.3, 0.3, z + 0.002, z + 0.07), 0, extra=COL_LEGNI, vox=0.008); unisci("corsia", "banchi")
    difetto("banchi", f"{len(xs_b)} banchi di voga per lato e la corsia nel mezzo", "galea")
elif CHIATTA or COGGA:
    pass

# ---------------------------------------------------------------- ponte e castelli della cocca
if COGGA:
    Z_D = float(zkel(0) + 0.62 * (zsh(0) - zkel(0)))
    xd = np.linspace((U_S + 0.12) * L / 2, (U_B - 0.12) * L / 2, 200); okd = zkel(u_di_x(xd)) < Z_D - 0.3
    xd = xd[okd]; yd = y_dentro(u_di_x(xd), Z_D) + 0.006
    poly = [(float(x), float(y)) for x, y in zip(xd, yd)] + [(float(x), float(-y)) for x, y in zip(xd[::-1], yd[::-1])]
    legno_("ponte", prisma(poly, Z_D - 0.06, Z_D), 0, extra=lambda P, N_, c: mescola(c, (np.abs(((P[:, 1] / 0.2) % 1) - 0.5) > 0.47).astype(float), COL["sporco"] * 0.5, 0.7), vox=0.009)
    unisci("ponte", toppa("toppa_ponte", 0.0, float(a_di_z0((Z_D - 0.03 - zkel(0)) / (zsh(0) - zkel(0)))), 1, 0.08, 0.05))
    Z_P1 = Z_D
    for nome, ua, ub, hc in (("castello_poppa", U_S + 0.1, -0.55, 2.0), ("castello_prua", 0.62, U_B - 0.12, 1.6)):
        xc = np.linspace(ua * L / 2, ub * L / 2, 60); yc = np.minimum(y_dentro(u_di_x(xc), Z_D) + 0.004, y_dentro(u_di_x(xc), zsh(u_di_x(xc))) + 0.004)
        out = [(float(x), float(y)) for x, y in zip(xc, yc)] + [(float(x), float(-y)) for x, y in zip(xc[::-1], yc[::-1])]
        zt = float(zsh(0.5 * (ua + ub))) + hc
        legno_(nome, prisma(out, Z_D - 0.01, zt), 0, extra=COL_LEGNI, vox=0.012)
        merli = []
        for x, y in out[::6]:
            merli.append(scatola(x - 0.12, x + 0.12, y - 0.12, y + 0.12, zt - 0.02, zt + 0.35))
        legno_(nome + "_merli", fondi(merli), 2, extra=COL_LEGNI, vox=0.01); unisci(nome + "_merli", nome); unisci(nome, "ponte")
    difetto("ponte", "ponte coperto, castello di poppa e castello di prua merlati", "nave da carico (cocca)")

# ---------------------------------------------------------------- polena e sperone
if POLENA and ATTACCO_P:
    nome_p, cima = ATTACCO_P; s = 1
    d = np.array([0.55, 0, 0.84]); hd = 0.28 * H * SC ** 0.3
    collo = np.array([cima + d * hd * f + np.array([0.06 * hd * math.sin(f * 3), 0, 0]) for f in np.linspace(-0.25, 1.0, 9)])
    bm1 = asta(collo, HS * 0.95, WS * 0.95, HS * 0.7, WS * 0.8, su=(0, 1, 0), passo=0.02)
    c0 = collo[-1]; ax = np.array([0.85, 0, -0.35]); ax /= np.linalg.norm(ax); lt = 0.42 * hd
    path = np.array([c0 + ax * lt * f for f in np.linspace(-0.1, 1, 10)])
    prof = lambda t: (0.55 - 0.35 * t) * hd * 0.42
    bm2 = asta(path, 0, 0, tondo=True, su=(0, 1, 0), passo=0.015, larghi=lambda t: prof(t) * 0.8, alti=lambda t: prof(t) * (1.1 - 0.4 * t), n_t=14)
    occhi = []
    for sy in (1, -1):
        b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=2, radius=hd * 0.05); muovi(b, np.eye(3), c0 + ax * lt * 0.3 + np.array([0, sy * prof(0.3) * 0.38, prof(0.3) * 0.35])); occhi.append(b)
    cresta = asta(np.array([c0 - d * hd * 0.6 + np.array([-0.02, 0, 0]), c0 + np.array([0.0, 0, hd * 0.12])]), 0.02, hd * 0.12, 0.02, hd * 0.03, su=(0, 1, 0))
    def colora_polena(P, N_, c):
        c = mescola(c, np.ones(len(P)), BANDE[0] if not DIPINTA else TIN["oro"], 0.75)
        return mescola(c, smooth(hd * 0.06, hd * 0.03, np.linalg.norm(P - (c0 + ax * lt * 0.3), axis=1) - hd * 0.02), TIN["pittura_bianca"], 0.9)
    legno_("polena", fondi([bm1, bm2, cresta] + occhi), 2, extra=colora_polena, vox=0.004 * SC ** 0.5)
    unisci("polena", nome_p)
    difetto("polena", "testa di drago scolpita in cima alla ruota di prua, dipinta", "finitura della scheda delle variabili")
if GALEA and ATTACCO_P:
    xs0 = float(x_di(U_B, Z_WL + 0.4 * H)); pts = np.array([[xs0 - 0.4, 0, Z_WL + 0.45 * H], [xs0 + 0.08 * L, 0, Z_WL + 0.55 * H]])
    legno_("sperone", asta(pts, 0.28, 0.3, 0.06, 0.08, su=(0, 0, 1)), 0, extra=lambda P, N_, c: mescola(c, (P[:, 0] > xs0 + 0.07 * L).astype(float), FER["base"], 0.9), vox=0.008)
    unisci("sperone", ATTACCO_P[0]); difetto("sperone", "sperone a prua sopra l'acqua", "galea")

# ---------------------------------------------------------------- appoggio del carico e degli attrezzi dentro la barca
APPOGGIO = "ponte" if COGGA else "pagliolo"
def tornito(prof, lati=32): return tornio([(float(z), float(r)) for z, r in prof], lati=lati)
def remo_bm(a, b, r, pala_l, pala_w, su=(0, 0, 1), impugnatura=True):
    """Remo (o pagaia) da a (impugnatura) a b (punta della pala): girone tondo, pala piatta larga pala_w."""
    a, b = np.asarray(a, float), np.asarray(b, float); d = b - a; Lr = np.linalg.norm(d); d /= Lr
    r0 = a + d * (Lr - pala_l)
    girone = asta(np.array([a + d * (0.12 if impugnatura else 0.0), r0 + d * 0.06]), 2 * r, 2 * r, 1.7 * r, 1.7 * r, tondo=True, su=su, passo=0.04, n_t=12)
    pala = asta(np.array([r0, r0 + d * pala_l * 0.25, b]), 0, 0, su=su, passo=0.03,
                larghi=lambda t: 1.7 * r + (pala_w - 1.7 * r) * np.clip(t / 0.3, 0, 1) * (1 - 0.15 * np.clip((t - 0.85) / 0.15, 0, 1)),
                alti=lambda t: 1.6 * r - (1.6 * r - 0.018) * np.clip(t / 0.3, 0, 1))
    parti = [girone, pala]
    if impugnatura: parti.append(asta(np.array([a, a + d * 0.14]), 1.5 * r, 1.5 * r, tondo=True, su=su, passo=0.03, n_t=12))
    return fondi(parti)

ALBERO = None; CIMA = None; VELA_SPIEGATA = POS == "in_acqua_ormeggiata"
if VELA:
    LAT = PRO == "vela_latina"
    hm = (R.misura("albero_su_lunga_latina") if LAT else R.misura("albero_su_lunga")) * L
    if GALEA: hm = min(hm, 0.5 * L)
    if CHIATTA or BARCHINO: hm *= 0.85
    dm = 0.06 + 0.008 * L; xm = X_ALB if X_ALB is not None else 0.0; zb = Z_P1 - 0.003
    legno_("scassa", scatola(xm - 0.16 * SC, xm + 0.16 * SC, -0.09 * SC, 0.09 * SC, zb - 0.004, zb + 0.09 * SC), 0, extra=COL_LEGNI, vox=0.0045)
    unisci("scassa", APPOGGIO)
    rake = 0.07 * hm if LAT else 0.0
    base_m = np.array([xm, 0, zb + 0.02]); CIMA = np.array([xm + rake, 0, zb + hm])
    legno_("albero", asta(np.array([base_m, CIMA]), dm, dm, dm * 0.62, dm * 0.62, tondo=True, passo=0.05, n_t=16), 2, vox=0.005 * SC ** 0.5,
           extra=lambda P, N_, c: mescola(c, smooth(0.4, 0.9, rumore(P, 4, 3, 31)), COL["sporco"], 0.3))
    unisci("albero", "scassa"); ALBERO = "albero"
    pass_ = [n for n, x, z, y in BANCHI if abs(x - xm) < 0.15]
    if pass_: unisci("albero", pass_[0])
    elif GALEA: unisci("albero", "corsia")
    elif COGGA: unisci("albero", "ponte")
    r_top = dm * 0.31
    if not LAT:
        LY = min(R.misura("vela_quadra_su_lunga") * L, 1.7 * B); dy = dm * 0.55
        zy = zb + 0.86 * hm; xy = xm + r_top + dy / 2 - 0.007
        ys = np.linspace(-LY / 2, LY / 2, 21)
        legno_("pennone", asta(np.c_[0 * ys + xy, ys, 0 * ys + zy], 0, 0, tondo=True, su=(1, 0, 0), passo=0.05, n_t=12,
                                larghi=lambda t: dy * (1 - 0.45 * np.abs(2 * t - 1) ** 2), alti=lambda t: dy * (1 - 0.45 * np.abs(2 * t - 1) ** 2)), 1, vox=0.0045 * SC ** 0.5)
        unisci("pennone", "albero")
        if VELA_SPIEGATA:
            zf = max(float(zsh(0)) + 0.45 * SC, zb + 0.28 * hm); hv = zy - zf; nW = max(30, int(LY / 0.012)); nH = max(20, int(hv / 0.03))
            yy, ff = np.meshgrid(np.linspace(-0.47, 0.47, nW) * LY, np.linspace(0, 1, nH), indexing="ij")
            wid = 1 + 0.08 * ff; Y = yy * wid; Z = zy - (dy / 2 * (1 - 0.45 * (np.abs(yy) / (LY / 2)) ** 2) - 0.0012) - ff * hv
            bel = 0.16 * hv * np.sin(np.pi * (yy / (0.94 * LY) + 0.5)) * np.sin(np.pi * np.clip(ff * 0.9 + 0.05, 0, 1)) ** 1.2
            X = xy + bel + 0.02 * np.sin(yy * 7 + ff * 5) * ff
            P = np.stack([X, Y, Z], -1)
            strisce = DIPINTA or POLENA
            def col_vela(P, N_, c):
                if strisce: c = mescola(c, (((P[:, 1] / (LY / 7) + 0.5) % 2) < 1).astype(float), TIN["pittura_rossa"], 0.85)
                c = mescola(c, smooth(zf + hv * 0.3, zf, P[:, 2]) * smooth(0.3, 0.9, rumore(P, 3, 3, 32)), COL["sporco"], 0.4)
                return mescola(c, smooth(0.2, 0.9, rumore(P * [1, 0.3, 1], 1.2, 3, 33)), TIN["vela"] * 0.85, 0.35)
            tela("vela", griglia_pts(P), TIN["vela"], extra=col_vela, spessore=0.0025)
            unisci("vela", "pennone")
            for s, lato in ((1, "sx"), (-1, "dx")):
                c0 = P[-1 if s > 0 else 0, -1]; yg = float(y_dentro(u_di_x(xm - 0.5), zsh(u_di_x(xm - 0.5)))) - WG / 2
                g = np.array([xm - 0.5, s * yg, float(zsh(u_di_x(xm - 0.5))) - HG / 2 + 0.012])
                oggetto(f"scotta_{lato}", tubo(np.linspace(c0, g, 24), 0.007 * SC), TIN["corda"], vox=0.003); unisci(f"scotta_{lato}", "capodibanda_*")
            difetto("vela", "vela quadra spiegata sotto il pennone" + (", a strisce rosse" if strisce else ""), "propulsione della scheda delle variabili")
        else:
            legno_("vela_serrata", asta(np.c_[0 * ys[2:-2] + xy + dy * 0.1, ys[2:-2], 0 * ys[2:-2] + zy - dy * 0.95], dy * 1.6, dy * 1.5, tondo=True, su=(1, 0, 0), passo=0.04, n_t=12), 1, vox=0.0045,
                   extra=lambda P, N_, c: mescola(mescola(c, np.ones(len(P)), TIN["vela"], 0.9), (np.abs(((P[:, 1] / 0.45) % 1) - 0.5) < 0.04).astype(float), TIN["corda"], 0.9))
            unisci("vela_serrata", "pennone"); difetto("vela", "vela quadra serrata sul pennone", "barca fuori dall'acqua")
        CIMA_Y = np.array([xy, 0, zy])
    else:
        LA = R.misura("antenna_su_lunga") * L; da = dm * 0.5; al = math.radians(32)
        dA = np.array([-math.cos(al), 0, math.sin(al)]); hang = CIMA + np.array([r_top + da / 2 - 0.007, 0, -0.12])
        lo, hi = hang - dA * 0.4 * LA, hang + dA * 0.6 * LA
        legno_("antenna", asta(np.linspace(lo, hi, 12), 0, 0, tondo=True, su=(0, 1, 0), passo=0.05, n_t=12,
                               larghi=lambda t: da * (1 - 0.5 * np.abs(2 * t - 0.8) ** 2), alti=lambda t: da * (1 - 0.5 * np.abs(2 * t - 0.8) ** 2)), 0, vox=0.0045 * SC ** 0.5)
        unisci("antenna", "albero")
        Cl = np.array([xm - 0.42 * L / 2, 0, float(zsh(-0.4)) + 0.35 * SC])
        if VELA_SPIEGATA:
            nS = max(40, int(LA / 0.012)); nR = max(16, int(np.linalg.norm(Cl - hang) / 0.04))
            ss, rr_ = np.meshgrid(np.linspace(0.02, 0.98, nS), np.linspace(0, 1, nR), indexing="ij")
            Aa = lo[None, None, :] + (hi - lo)[None, None, :] * ss[..., None]
            e = Cl - (lo + hi) / 2; e = e - dA * np.dot(e, dA); e /= np.linalg.norm(e)
            top = Aa + e * (da / 2 * (1 - 0.5 * np.abs(2 * ss - 0.8) ** 2) - 0.0012)[..., None]
            P = top + (Cl - top) * (rr_ * (1 - 0.02))[..., None]
            P[..., 1] += 0.12 * LA * 0.25 * np.sin(np.pi * ss) * np.sin(np.pi * np.clip(rr_, 0, 1)) * (1 - rr_ * 0.3)
            tela("vela", griglia_pts(P), TIN["vela"], extra=lambda P, N_, c: mescola(c, smooth(0.2, 0.9, rumore(P, 1.2, 3, 33)), TIN["vela"] * 0.85, 0.35), spessore=0.0025)
            unisci("vela", "antenna")
            yg = float(y_dentro(u_di_x(Cl[0]), zsh(u_di_x(Cl[0])))) - WG / 2
            oggetto("scotta", tubo(np.linspace(P[-1, -2], [Cl[0] - 0.1, -yg, float(zsh(u_di_x(Cl[0]))) - HG / 2 + 0.012], 20), 0.007 * SC), TIN["corda"], vox=0.003)
            unisci("scotta", "capodibanda_*")
            difetto("vela", "vela latina spiegata sotto l'antenna inclinata", "propulsione della scheda delle variabili")
        else:
            legno_("vela_serrata", asta(np.linspace(lo + dA * 0.1 * LA, hi - dA * 0.05 * LA, 10) - np.array([0, 0, da * 0.9]), da * 1.6, da * 1.5, tondo=True, su=(0, 1, 0), passo=0.04, n_t=12), 0, vox=0.0045,
                   extra=lambda P, N_, c: mescola(c, np.ones(len(P)), TIN["vela"], 0.9))
            unisci("vela_serrata", "antenna"); difetto("vela", "vela latina serrata lungo l'antenna", "barca fuori dall'acqua")
    # sartie e strallo
    ns = 1 if (PICCOLA or CHIATTA) else 3
    for s, lato in ((1, "sx"), (-1, "dx")):
        for k in range(ns):
            xg = xm - 0.3 * SC - 0.35 * k * SC; ug = u_di_x(xg); yg = float(y_dentro(ug, zsh(ug))) - WG / 2; zg = float(zsh(ug)) - HG / 2 + 0.012
            a_ = CIMA - np.array([0, 0, 0.12 + 0.05 * k]); g = np.array([xg, s * yg, zg])
            oggetto(f"sartia_{lato}_{k + 1}", tubo(np.linspace(a_, g, 30), 0.007 * SC), TIN["corda"], vox=0.003)
            unisci(f"sartia_{lato}_{k + 1}", "albero", "capodibanda_*")
    if ATTACCO_P:
        g = ATTACCO_P[1]; oggetto("strallo", tubo(np.linspace(CIMA - np.array([0, 0, 0.1]), g, 40), 0.008 * SC), TIN["corda"], vox=0.003)
        unisci("strallo", "albero", ATTACCO_P[0])
    difetto("albero", f"albero alto {hm:.1f} m" + (" inclinato in avanti" if LAT else ""), "regole/barca.json misure.albero_su_lunga")

# ---------------------------------------------------------------- remi, pagaie, pertica (a bordo)
SCENA_REMI = []                                                   # remi da posare a terra (barca capovolta)
r_o = 0.022 * SC ** 0.5
if PRO == "remi" and not GALEA:
    Lr = R.misura("remo_su_lunga") * L if not PIROGA else 1.4
    coppie = 1 if (PIROGA or len(BANCHI) < 2) else min(2, len(BANCHI) - 1)
    if POS == "capovolta_sulla_riva":
        SCENA_REMI += [Lr] * (2 * coppie if not PIROGA else 2)
    elif PIROGA:
        for k, s in enumerate((1, -1)):
            y = s * 0.12; z = Z_P + r_o * 0.6
            a_, b_ = np.array([-Lr / 2 + 0.1 * k, y, z]), np.array([Lr / 2 + 0.1 * k, y, z])
            legno_(f"pagaia_{k + 1}", remo_bm(a_, b_, r_o, 0.5, 0.15, impugnatura=False), 0, vox=0.004, extra=COL_LEGNI); unisci(f"pagaia_{k + 1}", "pagliolo")
        difetto("remi", "due pagaie posate sul fondo", "propulsione della scheda delle variabili")
    else:
        (n1, x1, z1, y1), (n2, x2, z2, y2) = BANCHI[0], BANCHI[min(len(BANCHI) - 1, 1)] if len(BANCHI) > 1 else BANCHI[0]
        for k in range(2 * coppie):
            s = 1 if k % 2 == 0 else -1; y = s * min(y1, y2) * (0.55 - 0.18 * (k // 2))
            za, zb_ = z1 + r_o * 0.85, z2 + r_o * 0.85; xa = x1 - 0.2; xb = xa + Lr
            dz = (zb_ - za) / max(x2 - x1, 1e-3) if x2 != x1 else 0.0
            a_ = np.array([xa, y, za + dz * (xa - x1)]); b_ = np.array([xb, y, za + dz * (xb - x1)])
            legno_(f"remo_{k + 1}", remo_bm(a_, b_, r_o, 0.32 * Lr, 0.13 * SC, impugnatura=True), 0, vox=0.004, extra=COL_LEGNI)
            unisci(f"remo_{k + 1}", "banco_*")
        sc = []
        for n, xb, zb2, yb in BANCHI[:max(1, coppie)]:
            for s in (1, -1):
                xs_ = xb + 0.3 * SC; us_ = u_di_x(xs_); P = sez(us_, 1.0, s); n_ = normale(us_, 1.0, s); n_[2] = 0; n_ /= np.linalg.norm(n_)
                C = P - n_ * (WG / 2 - 0.004) + np.array([0, 0, 0.012])
                sc.append(muovi(tornito([(0, 0.016 * SC), (0.13 * SC, 0.014 * SC), (0.14 * SC, 0.0)], 12), np.eye(3), C - np.array([0, 0, HG * 0.6])))
        legno_("scalmi", fondi(sc), 2, vox=0.0035, extra=COL_LEGNI); unisci("scalmi", "capodibanda_*")
        difetto("remi", f"{2 * coppie} remi tirati a bordo sui banchi, gli scalmi sul capodibanda", "propulsione della scheda delle variabili")
if GALEA:
    zP = float(zsh(0)) + 0.18; yP = B / 2 + 0.7; xs_g = np.arange(-0.38, 0.38, 1.15 / (L / 2)) * L / 2
    for s, lato in ((1, "sx"), (-1, "dx")):
        legno_(f"posticcio_{lato}", scatola(-0.4 * L / 2, 0.4 * L / 2, s * yP - 0.07, s * yP + 0.07, zP, zP + 0.14), 0, vox=0.008, extra=COL_LEGNI)
        bms = []
        for xb in np.linspace(-0.36, 0.36, 6) * L / 2:
            yi = float(y_dentro(u_di_x(xb), zsh(u_di_x(xb)))) - WG
            bms.append(scatola(xb - 0.08, xb + 0.08, min(s * yi, s * (yP + 0.1)), max(s * yi, s * (yP + 0.1)), float(zsh(u_di_x(xb))) - 0.01, zP + 0.005))
        legno_(f"baglietti_{lato}", fondi(bms), 1, vox=0.008, extra=COL_LEGNI); unisci(f"baglietti_{lato}", "capodibanda_*"); unisci(f"posticcio_{lato}", f"baglietti_{lato}")
        rm = []
        for xb in xs_g:
            a_ = np.array([xb - 0.3, s * (yP - 2.6), zP + 0.75]); piv = np.array([xb, s * yP, zP + 0.14 + 0.03])
            d = piv - a_; d /= np.linalg.norm(d); b_ = piv + d * 7.5; b_[2] = max(b_[2], -Z_WL + 0.25 + Z_WL) if False else b_[2]
            rm.append(remo_bm(a_, b_, 0.045, 2.2, 0.22, impugnatura=True))
        legno_(f"remi_{lato}", fondi(rm), 0, vox=0.007, extra=COL_LEGNI); unisci(f"remi_{lato}", f"posticcio_{lato}")
    difetto("remi", f"{len(xs_g)} remi per lato sul posticcio, alzati sopra l'acqua", "galea")
PERTICA_A_BORDO = PRO == "pertica" and POS != "in_acqua_ormeggiata"
if PERTICA_A_BORDO:
    Lp = min(0.85 * L, 5.0); 
    if BANCHI:
        n1, x1, z1, y1 = BANCHI[0]; n2, x2, z2, y2 = BANCHI[-1]
        a_ = np.array([x1 - 0.3, 0.1, z1 + 0.028]); b_ = a_ + np.array([Lp, 0, (z2 - z1) / max(x2 - x1, 1e-3) * Lp])
        dest = "banco_*"
    else:
        a_ = np.array([X_P0 + 0.1, 0.15, Z_P1 + 0.026]); b_ = a_ + np.array([Lp, 0, 0]); dest = APPOGGIO
    legno_("pertica", fondi([asta(np.array([a_, b_]), 0.06, 0.06, 0.05, 0.05, tondo=True, passo=0.05, n_t=12),
                              muovi(tornito([(0, 0.026), (0.12, 0.028), (0.2, 0.01), (0.21, 0.0)], 12), ZX, b_ - np.array([0.02, 0, 0]))]), 0, vox=0.004,
           extra=lambda P, N_, c, b_=b_: mescola(c, (np.linalg.norm(P - b_, axis=1) < 0.2).astype(float), FER["base"], 0.9))
    unisci("pertica", dest); difetto("pertica", f"pertica lunga {Lp:.1f} m col puntale di ferro, posata a bordo", "propulsione della scheda delle variabili")

# ---------------------------------------------------------------- timone
TIMONE_A_TERRA = False
if TIM == "remo_laterale":
    ut = (U_S + 0.1) if POP == "a_specchio" else -0.78; xt = ut * L / 2; at = 0.86
    Pb = sez(ut, at, -1); nb = normale(ut, at, -1); Pc = Pb + nb * (TP + 0.035 * SC)
    bm = scatola(-0.07 * SC, 0.07 * SC, -0.045 * SC, 0.045 * SC, -0.08 * SC, 0.08 * SC); muovi(bm, np.eye(3), Pc)
    legno_("ceppo_timone", bm, 0, vox=0.0045, extra=COL_LEGNI)
    unisci("ceppo_timone", toppa("toppa_ceppo_timone", xt, at, -1, 0.1 * SC, 0.1 * SC, fuori=True))
    if POS == "capovolta_sulla_riva": TIMONE_A_TERRA = True
    else:
        d = np.array([-0.35, -0.18, -1.0]); d /= np.linalg.norm(d)
        top = Pc - d * (0.9 * H); zbot = float(zkel(ut)) - 0.12 * H; lb = (Pc[2] - zbot) / -d[2]
        bot = Pc + d * lb; rs = 0.03 * SC
        fusto = asta(np.array([top, Pc + d * lb * 0.45]), 2 * rs, 2 * rs, tondo=True, passo=0.04, n_t=12)
        pala = asta(np.array([Pc + d * lb * 0.4, bot]), 0, 0, su=(0, 1, 0), passo=0.03, larghi=lambda t: 2 * rs + (0.24 * SC - 2 * rs) * np.clip(t / 0.25, 0, 1), alti=lambda t: 2 * rs - (2 * rs - 0.04 * SC) * np.clip(t / 0.25, 0, 1))
        barra = asta(np.array([top - d * 0.02, top + np.array([0.12, 0.55, 0.0]) * SC]), 0.04 * SC, 0.04 * SC, tondo=True, passo=0.03, n_t=10)
        legno_("remo_timone", fondi([fusto, pala, barra]), 2, vox=0.0045, extra=COL_LEGNI); unisci("remo_timone", "ceppo_timone")
    difetto("timone", "remo di governo sul fianco destro a poppa, legato al ceppo", "timone della scheda delle variabili")
elif TIM == "timone_assiale":
    th = 0.045 * SC
    if POP == "a_specchio":
        zs_ = np.linspace(float(zkel(U_S)) - 0.22 * H, float(zsh(U_S)) + 0.22 * H, 16)
        le = x_di(U_S, np.clip(zs_, zkel(U_S), zsh(U_S))) + 0.012 - th + 0.015
        dest = "specchio_poppa"
    else:
        P = PTS_S; tg = np.gradient(P, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None]
        nrm = np.c_[-tg[:, 2], 0 * tg[:, 0], tg[:, 0]]; nrm[nrm[:, 0] > 0] *= -1
        F = P + nrm * (HS / 2 - 0.015); sel = (F[:, 2] > float(zkel(U_S)) - 0.05) & (F[:, 2] < float(zsh(U_S)) + 0.22 * H)
        F = F[sel]; F = F[np.argsort(F[:, 2])]; zs_ = F[:, 2]; le = F[:, 0]; dest = "dritto_poppa"
    w = 0.22 * H * SC ** 0.2 * (1 - 0.6 * (zs_ - zs_[0]) / (zs_[-1] - zs_[0]))
    poly = list(zip(le, zs_)) + list(zip((le - w)[::-1], zs_[::-1]))
    pala = lastra_xz(poly, -0.028 * SC, 0.028 * SC)
    zt = float(zs_[-1]); xt = float(le[-1])
    barra = asta(np.array([[xt - 0.06, 0, zt - 0.06], [xt + 0.18 * L, 0, zt + 0.04]]), 0.05 * SC, 0.05 * SC, 0.035 * SC, 0.035 * SC, tondo=True, passo=0.05, n_t=10)
    def agugliotti(P, N_, c):
        band = np.zeros(len(P))
        for f in (0.2, 0.5, 0.8): band = np.maximum(band, (np.abs(P[:, 2] - (zs_[0] + f * (zs_[-1] - zs_[0]))) < 0.03 * SC) & (P[:, 0] > np.interp(P[:, 2], zs_, le) - 0.25 * H))
        return mescola(COL_LEGNI(P, N_, c), band.astype(float), FER["base"], 0.9)
    legno_("timone", fondi([pala, barra]), 2, vox=0.005 * SC ** 0.5, extra=agugliotti); unisci("timone", dest)
    difetto("timone", "timone sul " + ("dritto" if dest == "dritto_poppa" else "specchio") + " di poppa con la barra", "timone della scheda delle variabili")
else:
    difetto("timone", "senza timone: si governa coi remi o con la pertica", "timone della scheda delle variabili")

# ---------------------------------------------------------------- uso: scudi, tenda, nassa, parapetti
if USO == "guerra" and (SOVR or COGGA):
    Rs = 0.42 if SOVR else 0.45
    us_ = np.arange(-0.55, 0.56, (2 * Rs * 0.92) / (L / 2))
    lati_s = ((-1, "dx"),) if CANTIERE_BUCO else ((1, "sx"), (-1, "dx"))       # sul fianco ancora aperto gli scudi non si appendono
    for s, lato in lati_s:
        bms = []; centri = []
        for u in us_:
            a_s = 0.96 if SOVR else 0.9
            P = sez(u, a_s, s); n_ = normale(u, a_s, s); C = P + n_ * (TP - 0.001)
            prof = [(0, Rs), (0.018, Rs), (0.022, Rs * 0.97), (0.022, Rs * 0.25), (0.05, Rs * 0.2), (0.075, Rs * 0.1), (0.08, 0.0)]
            b = tornito(prof, 40); M = np.eye(3)
            z_ = n_ / np.linalg.norm(n_); x_ = np.cross([0, 0, 1.0], z_); x_ /= np.linalg.norm(x_); y_ = np.cross(z_, x_)
            muovi(b, np.c_[x_, y_, z_], C); bms.append(b); centri.append(C)
        centri = np.array(centri); cols = [TIN["scudo_rosso"], TIN["pittura_gialla"], TIN["pittura_bianca"], TIN["pittura_blu"]]
        def col_scudi(P, N_, c, centri=centri):
            k = np.argmin(np.linalg.norm(P[:, None, :] - centri[None], axis=2), axis=1); d = np.linalg.norm(P - centri[k], axis=1)
            for i, col in enumerate(cols): c = mescola(c, (k % len(cols) == i).astype(float), col, 0.85)
            c = mescola(c, (d < Rs * 0.24).astype(float), FER["base"], 0.9)
            return mescola(c, (d > Rs * 0.95).astype(float), TIN["cuoio_scuro"], 0.9)
        oggetto(f"scudi_{lato}", fondi(bms), TIN["scudo_rosso"], vox=0.004, extra=col_scudi)
        unisci(f"scudi_{lato}", toppa(f"toppa_scudi_{lato}", float(us_[len(us_) // 2] * L / 2), a_s, s, 0.06, 0.06, fuori=True))
    difetto("uso", f"barca da guerra: {len(us_)} scudi dipinti per lato lungo il capodibanda" + (" (solo sul fianco chiuso)" if CANTIERE_BUCO else ""), "uso della scheda delle variabili")
elif USO == "diporto" and not PIROGA and not GALEA:
    xs_h = np.linspace(-0.72, -0.25, 4) * L / 2 if POP != "a_specchio" else np.linspace(U_S + 0.12, -0.25, 4) * L / 2
    arcs = []; Rh = []
    for xh in xs_h:
        uh = u_di_x(xh); yg = float(y_dentro(uh, zsh(uh))) - WG / 2; zg = float(zsh(uh)) - 0.02
        ang = np.linspace(0, np.pi, 30); rh_ = yg; pts = np.c_[0 * ang + xh, rh_ * np.cos(ang), zg + 0.85 * rh_ * np.sin(ang) + 0.0 * ang]
        arcs.append(asta(pts, 0.03, 0.03, tondo=True, su=(1, 0, 0), passo=0.03, n_t=10)); Rh.append((xh, rh_, zg))
    legno_("archi_tenda", fondi(arcs), 0, vox=0.004, extra=COL_LEGNI); unisci("archi_tenda", "capodibanda_*")
    xs_t = np.unique(np.r_[np.arange(xs_h[0] - 0.12, xs_h[-1] + 0.12, 0.02), xs_h]); ang = np.linspace(0.06, np.pi - 0.06, max(40, int(np.pi * Rh[0][1] / 0.02)))
    XX, AN = np.meshgrid(xs_t, ang, indexing="ij")
    rr = np.interp(XX, [r[0] for r in Rh], [r[1] for r in Rh]); zz = np.interp(XX, [r[0] for r in Rh], [r[2] for r in Rh])
    gap = xs_h[1] - xs_h[0]; ph = np.clip((XX - xs_h[0]) / gap, -0.6, len(xs_h) - 0.4)
    sag = 0.03 * np.abs(np.sin(np.pi * ph)) * (ph > 0) * (ph < len(xs_h) - 1)
    rad = rr + 0.015 - 0.0012 - sag
    P = np.stack([XX, rad * np.cos(AN), zz + 0.85 * rad * np.sin(AN)], -1)
    tela("tenda", griglia_pts(P), TIN["tela_carro"], extra=lambda P, N_, c: mescola(c, (((np.arctan2(P[:, 2], P[:, 1]) * 4) % 2) < 1).astype(float), BANDE[0], 0.7))
    unisci("tenda", "archi_tenda")
    if BANCHI:
        n, x, z, y = BANCHI[0]
        oggetto("cuscino", cumulo(x, 0, z - 0.005, 0.18, min(1.2 * y, 0.9), 0.07, esp=4.0, gonfio=0.1), TIN["scudo_rosso"], vox=0.004); unisci("cuscino", n)
    difetto("uso", "barca da diporto: tenda a strisce su quattro archi a poppa" + (" e un cuscino sul banco" if BANCHI else ""), "uso della scheda delle variabili")
elif USO == "traghetto" and CHIATTA:
    ritti = []; xs_r = np.arange(-0.85, 0.86, 0.9 / (L / 2)) * L / 2
    for s, lato in ((1, "sx"), (-1, "dx")):
        Cs = []
        for xr in xs_r:
            ur = u_di_x(xr); yg = float(y_dentro(ur, zsh(ur))) - WG / 2; zg = float(zsh(ur)) + 0.01
            ritti.append(scatola(xr - 0.035, xr + 0.035, s * yg - 0.035, s * yg + 0.035, zg - 0.03, zg + 0.85)); Cs.append([xr, s * yg, zg + 0.85])
        Cs = np.array(Cs)
        legno_(f"corrimano_{lato}", asta(Cs + np.array([0, 0, 0.02]), 0.06, 0.05, su=(0, 0, 1), passo=0.05), 0, vox=0.0045, extra=COL_LEGNI)
    legno_("ritti_parapetto", fondi(ritti), 2, vox=0.0045, extra=COL_LEGNI); unisci("ritti_parapetto", "capodibanda_*"); unisci("corrimano_sx", "ritti_parapetto"); unisci("corrimano_dx", "ritti_parapetto")
    difetto("uso", "traghetto: parapetti di ritti e corrimano sui due fianchi", "uso della scheda delle variabili")
else:
    difetto("uso", {"pesca": "barca da pesca", "traghetto": "barca da traghetto", "trasporto_merci": "barca da trasporto", "guerra": "barca da guerra", "diporto": "barca da diporto"}[USO], "uso della scheda delle variabili")

# ---------------------------------------------------------------- carico (sul pagliolo o sul ponte, fra i banchi)
def varchi():
    lo, hi = ((-0.5 * L / 2, 0.58 * L / 2) if COGGA else (X_P0 + 0.06, X_P1 - 0.06))
    occ = sorted([(x - 0.13 * SC, x + 0.13 * SC) for n, x, z, y in BANCHI if n != "banchi"] + ([(X_ALB - 0.22 * SC, X_ALB + 0.22 * SC)] if VELA else []))
    free, cur = [], lo
    for a, b in occ:
        if a > cur: free.append([cur, min(a, hi)])
        cur = max(cur, b)
    if hi > cur: free.append([cur, hi])
    return sorted([f for f in free if f[1] - f[0] > 0.3], key=lambda f: -(f[1] - f[0]))
VARCHI = varchi()
def y_lib(x0, x1):
    xs_ = np.linspace(x0, x1, 9); z_ = Z_P1 + 0.05
    return float((y_dentro(u_di_x(xs_), z_) if COGGA else y_pag(xs_)).min()) - 0.04
def prendi(lx):
    """Spazio lungo lx in un varco libero: torna (x0, x1, mezza larghezza) o None."""
    for v in VARCHI:
        if v[1] - v[0] >= lx:
            x0 = v[0]; v[0] += lx + 0.04; return x0, x0 + lx, y_lib(x0, x0 + lx)
    return None
Z0 = Z_P1
n_car = 0
if CAR == "reti_e_ceste":
    sp = prendi(min(1.1 * SC, max(0.5, VARCHI[0][1] - VARCHI[0][0] - 0.05)) if VARCHI else 0.6)
    if sp:
        x0, x1, yl = sp; xc = (x0 + x1) / 2; lx = x1 - x0; ly = min(2 * yl - 0.06, 1.0); h = 0.22
        def col_rete(P, N_, c):
            m1 = np.abs(((P[:, 0] + P[:, 1]) * 28) % 1 - 0.5) > 0.38; m2 = np.abs(((P[:, 0] - P[:, 1]) * 28) % 1 - 0.5) > 0.38
            c = mescola(c, (m1 | m2).astype(float), TIN["rete"] * 0.55, 0.7)
            return mescola(c, smooth(0.3, 0.8, rumore(P, 5, 3, 41)), TIN["alga"], 0.25)
        oggetto("rete", cumulo(xc, 0, Z0 - 0.006, lx, ly, h, esp=2.2, gonfio=0.12), TIN["rete"], vox=0.004, extra=col_rete,
                locale=lambda P, N_: P + N_ * (0.02 * rumore(P, 7, 4, 42) * (P[:, 2] > Z0 + 0.02))[:, None]); unisci("rete", APPOGGIO)
        bms = []
        for th in np.linspace(0, 2 * np.pi, 11)[:-1]:
            p = np.array([xc + lx / 2 * 0.6 * math.cos(th), ly / 2 * 0.6 * math.sin(th), Z0 - 0.006 + h * 0.8 - 0.014])
            t_ = np.array([-math.sin(th) * lx, math.cos(th) * ly, 0]); t_ /= np.linalg.norm(t_)
            z_ = t_; x_ = np.cross([0, 0, 1.0], z_); x_ /= np.linalg.norm(x_); y_ = np.cross(z_, x_)
            bms.append(muovi(tornito([(-0.035, 0.0), (-0.035, 0.028), (0.035, 0.028), (0.035, 0.0)], 14), np.c_[x_, y_, z_], p))
        oggetto("sugheri", fondi(bms), TIN["sughero"], vox=0.003); unisci("sugheri", "rete"); n_car += 1
    n_c = R.scelta("ceste"); fatte = 0
    for i in range(n_c):
        sp = prendi(0.42)
        if not sp: break
        x0, x1, yl = sp; xc = (x0 + x1) / 2; yc = (0.4 * yl) * (1 if i % 2 else -1) * (yl > 0.4)
        prof = [(0, 0.15), (0.03, 0.17), (0.26, 0.2), (0.28, 0.205), (0.28, 0.0)]
        def trama(P, N_, c, xc=xc, yc=yc):
            ang = np.arctan2(P[:, 1] - yc, P[:, 0] - xc)
            return mescola(c, (np.sin(P[:, 2] * 380) * np.sin(ang * 26) > 0.2).astype(float), VER["scuro"], 0.6)
        oggetto(f"cesta_{i + 1}", muovi(tornito(prof, 32), np.eye(3), (xc, yc, Z0 - 0.004)), VER["corteccia"], vox=0.0035, extra=trama); unisci(f"cesta_{i + 1}", APPOGGIO)
        if i < 2:
            oggetto(f"pesci_{i + 1}", cumulo(xc, yc, Z0 + 0.26, 0.34, 0.34, 0.08, esp=2.0), TIN["pesce"], vox=0.003,
                    extra=lambda P, N_, c: mescola(c, smooth(0.5, 0.9, rumore(P, 30, 3, 43)), TIN["pittura_bianca"], 0.5),
                    locale=lambda P, N_: P + N_ * (0.006 * np.abs(np.sin(P[:, 0] * 90) * np.sin(P[:, 1] * 70)))[:, None])
            unisci(f"pesci_{i + 1}", f"cesta_{i + 1}")
        fatte += 1
    difetto("carico", f"reti ammucchiate coi sugheri e {fatte} ceste" + (", due col pesce" if fatte >= 2 else ""), "carico della scheda delle variabili")
elif CAR == "sacchi_o_botti":
    nb_ = R.scelta("botti"); ns_ = int(RR.integers(2, 5)); fatte_b = fatte_s = 0
    Hb = float(RR.uniform(0.5, 0.65)); Db = Hb * 0.64
    for i in range(nb_):
        sp = prendi(Db + 0.04)
        if not sp: break
        x0, x1, yl = sp; xc = (x0 + x1) / 2; yc = float(RR.uniform(-0.3, 0.3)) * max(0.0, yl - Db / 2)
        prof = [(0, Db * 0.39), (0.012, Db * 0.41), (0.025, Db * 0.43)] + [(Hb * t, Db / 2 * (1 - 0.14 * (2 * t - 1) ** 2)) for t in np.linspace(0.08, 0.92, 9)] + [(Hb - 0.025, Db * 0.43), (Hb - 0.012, Db * 0.41), (Hb, Db * 0.39), (Hb, Db * 0.36), (Hb - 0.02, Db * 0.355), (Hb - 0.02, 0.0)]
        def cerchi(P, N_, c, xc=xc, yc=yc):
            z = P[:, 2] - Z0; band = np.zeros(len(P))
            for zz in (0.06, 0.16, Hb - 0.16, Hb - 0.06): band = np.maximum(band, (np.abs(z - zz) < 0.022).astype(float))
            c = mescola(c, band, FER["base"], 0.9); ang = np.arctan2(P[:, 1] - yc, P[:, 0] - xc)
            return mescola(c, (np.abs(((ang + math.pi) / (2 * math.pi) * 20) % 1 - 0.5) > 0.46).astype(float), COL["sporco"], 0.6)
        legno_(f"botte_{i + 1}", muovi(tornito(prof, 40), np.eye(3), (xc, yc, Z0 - 0.003)), 2, extra=cerchi, vox=0.0045); unisci(f"botte_{i + 1}", APPOGGIO); fatte_b += 1
    for i in range(ns_):
        sp = prendi(0.42)
        if not sp: break
        x0, x1, yl = sp; xc = (x0 + x1) / 2; ls = min(0.68, 2 * yl - 0.04); ds = 0.38
        prof = [(0, 0.0), (0.004, 0.05), (0.03, 0.16), (0.12, 0.2), (ls * 0.62, 0.2), (ls * 0.78, 0.15), (ls * 0.86, 0.06), (ls * 0.9, 0.035), (ls * 0.95, 0.05), (ls, 0.0)]
        prof = [(z, r * ds / 0.4) for z, r in prof]; bm = tornito(prof, 24); zc_ = Z0 - 0.004 + ds * 0.31
        for v in bm.verts:
            q = ZY @ np.array(v.co); q[2] = max(q[2] * 0.62, -ds * 0.31); q += np.array([xc, -ls / 2, zc_]); v.co = Vector(tuple(q))
        bm.normal_update()
        oggetto(f"sacco_{i + 1}", bm, TIN["sacco"], vox=0.0045, locale=lambda P, N_: P + N_ * (0.006 * rumore(P, 12, 3, 44))[:, None],
                extra=lambda P, N_, c, xc=xc: mescola(c, (np.abs(P[:, 1] - ls * 0.4 + ls / 2) < 0.012).astype(float), TIN["corda"], 0.9))
        unisci(f"sacco_{i + 1}", APPOGGIO); fatte_s += 1
    difetto("carico", f"{fatte_b} botti in piedi e {fatte_s} sacchi sul fondo", "carico della scheda delle variabili")
else:
    sp = prendi(0.5)
    if sp:
        x0, x1, yl = sp; xc = (x0 + x1) / 2; th = np.linspace(0, 2 * np.pi * 4.5, 300); rr_ = 0.06 + 0.035 * th / (2 * np.pi)
        coil = np.c_[xc + rr_ * np.cos(th), -yl * 0.3 + rr_ * np.sin(th), Z0 + 0.009 + 0.0 * th]
        oggetto("rotolo_corda", tubo(coil, 0.011, 8), TIN["corda"], vox=0.003); unisci("rotolo_corda", APPOGGIO)
        prof = [(0, 0.0), (0.0, 0.07), (0.03, 0.1), (0.075, 0.12), (0.08, 0.12), (0.08, 0.0)]
        b1 = muovi(tornito(prof, 24), np.eye(3), (xc + 0.05, yl * 0.4, Z0 - 0.003))
        b2 = asta(np.array([[xc + 0.05, yl * 0.4, Z0 + 0.06], [xc + 0.3, yl * 0.4, Z0 + 0.12]]), 0.03, 0.03, tondo=True, passo=0.03, n_t=10)
        legno_("sessola", fondi([b1, b2]), 2, vox=0.0035); unisci("sessola", APPOGGIO)
    difetto("carico", "vuota: sul fondo solo la sessola e un rotolo di corda", "carico della scheda delle variabili")
if USO == "pesca" and not COGGA:
    sp = prendi(0.62)
    if sp:
        x0, x1, yl = sp; xc = (x0 + x1) / 2; rn = min(0.2, yl * 0.6)
        prof = [(0, 0.0), (0, rn * 0.4), (0.12, rn), (0.45, rn), (0.58, rn * 0.6), (0.6, 0.0)]
        bm = muovi(tornito(prof, 24), ZX, (x0 + 0.01, 0.0, Z0 + rn * 0.985))
        oggetto("nassa", bm, VER["corteccia"], vox=0.0035, extra=lambda P, N_, c: mescola(c, (np.sin(P[:, 0] * 160) * np.sin(np.arctan2(P[:, 2] - Z0 - rn, P[:, 1]) * 18) > 0.3).astype(float), VER["scuro"], 0.7))
        unisci("nassa", APPOGGIO); difetto("pesca", "una nassa di vimini a bordo", "uso della scheda delle variabili")

# ---------------------------------------------------------------- posizione: dove sta la barca
def posati(P, M, T): return np.asarray(P, float) @ M.T + T
SLOPE = 0.07
def onde(X, Y): return 0.004 * np.sin(X * 3.1 + Y * 1.3) + 0.003 * np.sin(X * 1.7 - Y * 4.1) + 0.0015 * np.sin(X * 9 + Y * 7)
X_SH = U_S * L / 2 - 1.0
G0 = -SLOPE * X_SH
def g_terra(X, Y):
    X = np.asarray(X, float); Y = np.asarray(Y, float)
    base = 0.006 * np.sin(X * 1.7 + 0.5) * np.cos(Y * 2.3 + 1.1) + 0.003 * np.sin(X * 5.1 + Y * 3.7)
    if POS == "tirata_in_secco": return G0 + SLOPE * X + 0.6 * base
    if POS == "capovolta_sulla_riva": return base + 0.02 * np.sin(X * 0.6 + Y * 0.4)
    return base
def quota(X, Y):
    if POS == "in_acqua_ormeggiata": return onde(X, Y)
    g = g_terra(X, Y)
    if POS == "tirata_in_secco": return np.where(g > 0.003, g, 0.6 * onde(X, Y))
    return g
ACQUA = POS in ("in_acqua_ormeggiata", "tirata_in_secco")
IMPRONTE = []
def impronta(nome, cx, cy, rx, ry, *parti):
    IMPRONTE.append((nome, cx - rx, cx + rx, cy - ry, cy + ry)); unisci(nome, "suolo")
    for p in parti: unisci(p, nome)
    return nome
# punti del fondo (chiglia) e del guscio, per gli appoggi
us_k = np.linspace(-0.85 if POP != "a_specchio" else U_S + 0.02, 0.85 if not SPECCHIO_P else U_B - 0.02, 60)
if not PIROGA:
    zkb = zkel(us_k) - TP - HK + 0.012
    KEEL = np.r_[np.c_[us_k * L / 2, 0 * us_k + WK / 2, zkb], np.c_[us_k * L / 2, 0 * us_k - WK / 2, zkb]]
else:
    a_b = np.linspace(0, 0.3, 8); UU_, AA_ = np.meshgrid(us_k, a_b, indexing="ij")
    KEEL = np.r_[(sez(UU_, AA_, 1) + normale(UU_, AA_, 1) * TP).reshape(-1, 3), (sez(UU_, AA_, -1) + normale(UU_, AA_, -1) * TP).reshape(-1, 3)]
us_g = U[::max(1, len(U) // 80)]; a_g = A[::max(1, len(A) // 25)]
UG, AG = np.meshgrid(us_g, a_g, indexing="ij")
GUSCIO = np.r_[(sez(UG, AG, 1) + normale(UG, AG, 1) * TP).reshape(-1, 3), (sez(UG, AG, -1) + normale(UG, AG, -1) * TP).reshape(-1, 3)]
def contatto_fondo(nome_imp, punto_b, posa_M, posa_T, rx=0.1, ry=0.08):
    """Impronta sul suolo sotto un punto del fondo; la parte che tocca è la chiglia (o una toppa per la piroga)."""
    pw = posati(punto_b, posa_M, posa_T)
    if PIROGA:
        u = float(np.clip(punto_b[0] / (L / 2), -0.9, 0.9)); side = 1 if punto_b[1] >= 0 else -1
        a0 = float(a_di_z0((punto_b[2] + TP - zkel(u)) / (zsh(u) - zkel(u))))
        tp_ = toppa("toppa_" + nome_imp, punto_b[0], a0, side, 0.06, 0.06, fuori=True); impronta(nome_imp, pw[0], pw[1], rx, ry, tp_)
    else: impronta(nome_imp, pw[0], pw[1], rx, ry, "chiglia")
    return pw

ATT_W = None
if POS == "in_acqua_ormeggiata":
    M_B = rot_x(math.radians(float(RR.uniform(-1.0, 1.0)))); T_B = np.array([0, 0, -Z_WL])
elif POS == "tirata_in_secco":
    sg = 1 if RR.random() < 0.5 else -1
    def prova(phi):
        M = rot_x(sg * phi); kp = posati(KEEL, M, np.zeros(3)); Tz = -float((kp[:, 2] - g_terra(kp[:, 0], kp[:, 1])).min()) - 0.004
        gp = posati(GUSCIO, M, np.array([0, 0, Tz])); return M, Tz, float((gp[:, 2] - g_terra(gp[:, 0], gp[:, 1])).min())
    lo_, hi_ = 0.0, math.radians(22)
    if prova(lo_)[2] <= -0.008: phi = lo_
    else:
        for _ in range(18):
            mid = (lo_ + hi_) / 2
            if prova(mid)[2] > -0.008: lo_ = mid
            else: hi_ = mid
        phi = lo_
    M_B, Tz, pen = prova(phi); T_B = np.array([0, 0, Tz])
    kp = posati(KEEL, M_B, T_B); i_ = int(np.argmin(kp[:, 2] - g_terra(kp[:, 0], kp[:, 1])))
    contatto_fondo("impronta_chiglia", KEEL[i_], M_B, T_B)
    difetto("posizione", f"tirata in secco sulla spiaggia, coricata di {math.degrees(phi):.0f}° sul fianco " + ("sinistro" if sg < 0 else "destro") + ", l'acqua dietro la poppa", "posizione della scheda delle variabili")
elif POS == "capovolta_sulla_riva":
    M_B = rot_x(math.pi); u_sup = 0.5
    alti_ = [float(zsh(U_B)), float(zsh(U_S))]
    for nm in ("ruota_prua", "dritto_poppa", "testata_prua", "testata_poppa"): pass
    zmax = max(alti_ + ([float(pts[:, 2].max()) + HS] if ATTACCO_P else []) + ([float(PTS_S[:, 2].max()) + HS] if POP != "a_specchio" else []))
    if POLENA: zmax += 0.3 * H
    h_s = max(0.15, zmax - float(zsh(u_sup)) - 0.012 + 0.06); Tz = h_s + float(zsh(u_sup)) + 0.012 - 0.004
    T_B = np.array([0, 0, Tz])
    for k, us_ in enumerate((-u_sup, u_sup)):
        xs_ = us_ * L / 2; yl = B / 2 + 0.25
        if h_s <= 0.22:
            r = h_s / 2; z0 = float(g_terra(xs_, 0)) - 0.006
            b = asta(np.array([[xs_, -yl, z0 + r], [xs_, yl, z0 + r]]), 2 * r, 2 * r, tondo=True, su=(1, 0, 0), passo=0.05, n_t=18)
            pezzo(f"supporto_{k + 1}", b, 0.005, 1, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["corteccia"],
                  extra=lambda P, N_, c: mescola(c, smooth(0.4, 0.9, rumore(P, 8, 3, 51)), COL["sporco"], 0.4))
            impronta(f"impronta_supporto_{k + 1}", xs_, 0, r + 0.05, yl, f"supporto_{k + 1}")
        else:
            z0 = float(g_terra(xs_, 0)); bms = [scatola(xs_ - 0.06, xs_ + 0.06, -yl, yl, z0 + h_s - 0.11, z0 + h_s)]
            for sy in (-1, 1):
                for sx in (-1, 1):
                    bms.append(asta(np.array([[xs_ + 0.04 * sx, sy * (yl - 0.15), z0 + h_s - 0.05], [xs_ + 0.25 * sx, sy * (yl - 0.05), z0 - 0.01]]), 0.06, 0.06, su=(0, 0, 1), passo=0.04))
            pezzo(f"supporto_{k + 1}", fondi(bms), 0.005, 1, smusso=0.002, spigoli=0.0015, materia="legno")
            for sy in (-1, 1):
                impronta(f"impronta_supporto_{k + 1}{'ab'[sy > 0]}", xs_, sy * (yl - 0.05), 0.33, 0.08, f"supporto_{k + 1}")
    unisci("capodibanda_sx", "supporto_*"); unisci("capodibanda_dx", "supporto_*")
    difetto("posizione", "capovolta sulla riva, appoggiata sul capodibanda su due " + ("tronchi" if h_s <= 0.22 else "cavalletti"), "posizione della scheda delle variabili")
else:   # in cantiere
    M_B = np.eye(3); h_c = 0.38 * SC ** 0.5; xk_ = np.array([-0.55, 0.0, 0.55]) * L / 2 * 0.8
    def fondo_b(x):
        u = u_di_x(x); return float(zkel(u) - TP - (HK - 0.012 if not PIROGA else 0.0))
    Tz = h_c - min(fondo_b(x) for x in xk_); T_B = np.array([0, 0, Tz])
    for k, x in enumerate(xk_):
        top = fondo_b(x) + Tz + 0.004; z = float(g_terra(x, 0)) - 0.006; bms = []; j = 0
        while z < top - 0.01:
            hb = min(0.15, top - z)
            if j % 2 == 0: bms.append(scatola(x - 0.12, x + 0.12, -0.28, 0.28, z, z + hb))
            else: bms.append(scatola(x - 0.28, x + 0.28, -0.12, 0.12, z, z + hb))
            z += hb - 0.004; j += 1
        pezzo(f"taccata_{k + 1}", fondi(bms), 0.005, 0, smusso=0.003, spigoli=0.002, materia="legno")
        impronta(f"impronta_taccata_{k + 1}", x, 0, 0.33, 0.33, f"taccata_{k + 1}")
        if PIROGA:
            unisci(f"taccata_{k + 1}", toppa(f"toppa_taccata_{k + 1}", x, 0.0, 1, 0.13, 0.08, fuori=True))
        else: unisci(f"taccata_{k + 1}", "chiglia")
    for k, (u, s) in enumerate(((-0.35, 1), (0.35, 1), (-0.35, -1), (0.35, -1))):
        a_ = 0.55; P = sez(u, a_, s) + normale(u, a_, s) * (TP - 0.006); Pw = P + T_B
        F = np.array([Pw[0], s * (abs(Pw[1]) + 0.9 * SC), float(g_terra(Pw[0], s * (abs(Pw[1]) + 0.9 * SC))) - 0.01])
        pezzo(f"puntello_{k + 1}", asta(np.array([F, Pw]), 0.09, 0.09, tondo=True, passo=0.05, n_t=12), 0.005, 2, smusso=0.0, spigoli=0.0015, materia="legno")
        tp_ = toppa(f"toppa_puntello_{k + 1}", u * L / 2, a_, s, 0.08, 0.08, fuori=True)
        unisci(f"puntello_{k + 1}", tp_); impronta(f"impronta_puntello_{k + 1}", F[0], F[1], 0.1, 0.1, f"puntello_{k + 1}")
    difetto("posizione", "in cantiere: sulle taccate sotto la chiglia, coi puntelli ai fianchi" + (", il fianco sinistro ancora aperto" if CANTIERE_BUCO else ""), "posizione della scheda delle variabili")
if POS == "in_acqua_ormeggiata": difetto("posizione", "ormeggiata in acqua accanto a un pontile di legno, legata a una bitta", "posizione della scheda delle variabili")

# estensione della scena
BOX = posati(GUSCIO, M_B, T_B); XM, XMx = float(BOX[:, 0].min()) - 1.2, float(BOX[:, 0].max()) + 1.2
YM, YMx = float(BOX[:, 1].min()) - 1.0, float(BOX[:, 1].max()) + 1.0
def gw(P): return posati(P, M_B, T_B)                    # punto della barca nella scena

# ---------------------------------------------------------------- pontile, ormeggio, alaggio
PALI = 0
def palo(nome, x, y, z0, z1, r=0.08):
    b = asta(np.array([[x, y, z0], [x, y, z1]]), 2 * r, 2 * r, tondo=True, passo=0.05, n_t=16)
    pezzo(nome, b, 0.005, 2, smusso=0.0, spigoli=0.0015, materia="legno",
          extra=lambda P, N_, c: mescola(c, smooth(0.1, -0.15, P[:, 2]) * (1 if ACQUA else 0), TIN["alga"], 0.7))
    impronta("impronta_" + nome, x, y, r + 0.05, r + 0.05, nome); return nome
ATTACCO_W = None
if ATTACCO_P: ATTACCO_W = (ATTACCO_P[0], gw(ATTACCO_P[1]))
else:
    xa = (U_B - 0.06) * L / 2; ua = u_di_x(xa); ATTACCO_W = ("capodibanda_*", gw(sez(ua, 1.0, 1.0) - np.array([0, WG / 2, 0.0])))
if POS == "in_acqua_ormeggiata":
    yb1 = float(BOX[:, 1].max()) + 0.35; yb2 = yb1 + 1.3; zj = 0.5
    lx = min(L / 2 * 0.75, 3.0) if PICCOLA or CHIATTA else 0.4 * L; passo_p = 1.2 if L < 14 else 2.0
    xsj = np.arange(-lx, lx + 1e-6, passo_p)
    for k, x in enumerate(xsj):
        palo(f"palo_{k + 1}a", x, yb1, -0.9, zj - 0.02 + (0.45 if k == len(xsj) - 1 else 0.0))
        palo(f"palo_{k + 1}b", x, yb2, -0.9, zj - 0.02)
    for j, y in enumerate((yb1, yb2)):
        legno_(f"corrente_{j + 1}", scatola(xsj[0] - 0.2, xsj[-1] + 0.2, y - 0.14 * (1 if j == 0 else -1) - 0.06, y - 0.14 * (1 if j == 0 else -1) + 0.06, zj - 0.2, zj - 0.06), 0, vox=0.009, posa=None)
        unisci(f"corrente_{j + 1}", "palo_*")
    bms = []
    for x in np.arange(xsj[0] - 0.2, xsj[-1] + 0.2, 0.2):
        bms.append(scatola(x, x + 0.19, yb1 - 0.25, yb2 + 0.25, zj - 0.064, zj - 0.064 + 0.045))
    legno_("tavolato", fondi(bms), 1, vox=0.007, posa=None, extra=lambda P, N_, c: mescola(c, smooth(0.3, 0.9, rumore(P, 6, 3, 52)), COL["sporco"], 0.4))
    unisci("tavolato", "corrente_*")
    bitta = np.array([xsj[-1], yb1, zj + 0.3]); nm_a, pa = ATTACCO_W
    sag = 0.25; tt = np.linspace(0, 1, 40); fune = pa[None] + (bitta - pa)[None] * tt[:, None]; fune[:, 2] -= sag * np.sin(np.pi * tt)
    oggetto("fune_ormeggio", tubo(fune, 0.012 * SC ** 0.5), TIN["corda"], vox=0.003, posa=None); unisci("fune_ormeggio", f"palo_{len(xsj)}a", nm_a)
    if USO == "trasporto_merci" and not COGGA:
        ug = u_di_x(0.1 * L / 2); A_ = gw(sez(ug, 1.0, 1.0) - np.array([0, WG / 2, -HG / 2 + 0.006])); B_ = np.array([A_[0], yb1 + 0.5, zj - 0.064 + 0.045 + 0.006])
        legno_("passerella", asta(np.array([A_ + np.array([0, -0.06, 0.02]), B_]), 0.3, 0.04, su=(0, 0, 1), passo=0.04), 1, vox=0.0045, posa=None)
        unisci("passerella", "capodibanda_*", "tavolato"); difetto("passerella", "una passerella di tavola dal capodibanda al pontile", "uso: trasporto di merci")
elif POS == "tirata_in_secco":
    nm_a, pa = ATTACCO_W; xs_ = float(BOX[:, 0].max()) + 1.3; ys_ = pa[1]; zg = float(g_terra(xs_, ys_))
    palo("paletto", xs_, ys_, zg - 0.05, zg + 0.4, r=0.05)
    pt = np.array([xs_ - 0.04, ys_, zg + 0.3]); tt = np.linspace(0, 1, 40); fune = pa[None] + (pt - pa)[None] * tt[:, None]; fune[:, 2] -= 0.15 * np.sin(np.pi * tt)
    oggetto("fune_ormeggio", tubo(fune, 0.012 * SC ** 0.5), TIN["corda"], vox=0.003, posa=None); unisci("fune_ormeggio", "paletto", nm_a)
    XMx = max(XMx, xs_ + 0.6)
if PRO == "alaggio_o_corda" and POS == "in_acqua_ormeggiata":
    zc = float(BOX[:, 2].max()) + 0.6; xa_, xb_ = float(BOX[:, 0].min()) - 1.2, float(BOX[:, 0].max()) + 1.2
    palo("palo_alaggio_1", xa_, 0.0, -0.9, zc + 0.12, r=0.1); palo("palo_alaggio_2", xb_, 0.0, -0.9, zc + 0.12, r=0.1)
    zc_b = zc - T_B[2]
    legno_("forcella", fondi([asta(np.array([[0, 0, Z_P1 - 0.003], [0, 0, zc_b + 0.05]]), 0.09, 0.09, tondo=True, passo=0.05, n_t=12),
                              scatola(-0.03, 0.03, -0.07, 0.07, zc_b + 0.03, zc_b + 0.12)]), 2, vox=0.0045)
    unisci("forcella", APPOGGIO)
    oggetto("fune_alaggio", tubo(np.linspace([xa_, 0, zc], [xb_, 0, zc], 80), 0.014), TIN["corda"], vox=0.003, posa=None)
    unisci("fune_alaggio", "palo_alaggio_*", "forcella"); XM, XMx = xa_ - 0.6, xb_ + 0.6
    difetto("propulsione", "traghetto a fune: la fune tesa fra due pali passa nella forcella della barca", "propulsione della scheda delle variabili")
elif PRO == "alaggio_o_corda":
    difetto("propulsione", "a fune: la barca va tirata dalla riva con la fune legata a prua", "propulsione della scheda delle variabili")
if PRO == "pertica" and POS == "in_acqua_ormeggiata":
    ug = -0.45; C = sez(ug, 1.0, -1.0); n_ = normale(ug, 1.0, -1.0); n_[2] = 0; n_ /= np.linalg.norm(n_)
    Pp = gw(C - n_ * (WG / 2 - 0.012) + np.array([0, 0, -HG / 2 + 0.012])); d = np.array([0.25, 0.45, 1.0]); d /= np.linalg.norm(d)
    t0 = (Pp[2] + 0.9) / d[2]; bot = Pp - d * t0; top = Pp + d * 1.4; tw = Pp[2] / d[2]; Wp = Pp - d * tw
    legno_("pertica", asta(np.array([bot, top]), 0.06, 0.06, 0.05, 0.05, tondo=True, passo=0.05, n_t=12), 2, vox=0.004, posa=None)
    impronta("impronta_pertica", Wp[0], Wp[1], 0.07, 0.07, "pertica"); unisci("pertica", "capodibanda_*")
    difetto("pertica", "la pertica puntata sul fondo, appoggiata al capodibanda", "propulsione della scheda delle variabili")

# ---------------------------------------------------------------- a terra: remi della barca capovolta, attrezzi del cantiere, sassi
def sasso(nome, c, r, seme):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=r); rr = np.random.default_rng(seme); sq = rr.uniform(0.7, 1.3, 3) * [1, 1, 0.6]
    for v in bm.verts: v.co = Vector(tuple(np.array(v.co) * sq + c))
    col = PIE_[int(rr.integers(0, len(PIE_)))] * 0.7 + lin((0.3, 0.3, 0.29)) * 0.3
    oggetto(nome, bm, col, vox=0.004, posa=None, locale=lambda P, N_, s=seme: P + N_ * (0.25 * r * np.round(rumore(P, 6 / r * 0.1, 2, s) * 3) / 3)[:, None])
    impronta("impronta_" + nome, c[0], c[1], r * 1.4, r * 1.4, nome)
if SCENA_REMI or TIMONE_A_TERRA:
    y0 = float(BOX[:, 1].min()) - 0.35
    for k, Lr in enumerate(SCENA_REMI):
        y = y0 - 0.18 * k; x0 = -Lr / 2 + 0.15 * (k % 2); z = float(g_terra(x0 + Lr / 2, y)) + r_o * 0.8
        legno_(f"remo_{k + 1}", remo_bm([x0, y, z], [x0 + Lr, y, z], r_o, 0.32 * Lr, 0.13 * SC), 0, vox=0.004, posa=None, extra=COL_LEGNI)
        impronta(f"impronta_remo_{k + 1}", x0 + Lr * 0.45, y, 0.2, 0.04, f"remo_{k + 1}")
    if TIMONE_A_TERRA:
        y = y0 - 0.18 * len(SCENA_REMI) - 0.15; z = float(g_terra(0, y)) + 0.025
        legno_("remo_timone", remo_bm([-0.9 * H, y, z], [0.9 * H, y, z], 0.03, 0.7 * H, 0.24 * SC), 0, vox=0.0045, posa=None, extra=COL_LEGNI)
        impronta("impronta_remo_timone", 0.0, y, 0.25, 0.05, "remo_timone")
    YM = min(YM, y0 - 0.18 * (len(SCENA_REMI) + 1) - 0.6)
    difetto("remi", f"{len(SCENA_REMI)} remi posati a terra accanto allo scafo" + (" col remo di governo" if TIMONE_A_TERRA else ""), "barca capovolta")
if POS == "in_cantiere":
    xc_, yc_ = 0.25 * L / 2, float(BOX[:, 1].min()) - 1.0; z0 = float(g_terra(xc_, yc_))
    hc_ = 0.6; bms = [scatola(xc_ - 0.6, xc_ + 0.6, yc_ - 0.06, yc_ + 0.06, z0 + hc_ - 0.1, z0 + hc_)]; piedi = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            f_ = np.array([xc_ + sx * 0.5, yc_ + sy * 0.28, z0 - 0.01]); piedi.append(f_)
            bms.append(asta(np.array([[xc_ + sx * 0.45, yc_ + sy * 0.03, z0 + hc_ - 0.05], f_]), 0.06, 0.06, su=(0, 0, 1), passo=0.04))
    pezzo("cavalletto", fondi(bms), 0.005, 0, smusso=0.002, spigoli=0.0015, materia="legno")
    for k, f_ in enumerate(piedi): impronta(f"impronta_cavalletto_{k + 1}", f_[0], f_[1], 0.07, 0.07, "cavalletto")
    A_ = np.array([xc_ - 0.3, yc_, z0 + hc_ + 0.018]); B_ = np.array([xc_ - 0.3 + 2.0, yc_, float(g_terra(xc_ + 1.7, yc_)) + 0.012])
    d = B_ - A_; A2 = A_ - d / np.linalg.norm(d) * 0.4
    legno_("tavola_sciolta", asta(np.array([A2, B_]), 0.22, 0.03, su=(0, 0, 1), passo=0.04), 0, vox=0.0045, posa=None)
    unisci("tavola_sciolta", "cavalletto"); impronta("impronta_tavola", B_[0] - 0.08, B_[1], 0.14, 0.14, "tavola_sciolta")
    xs2, ys2 = xc_ - 1.2, yc_ - 0.1; z2 = float(g_terra(xs2, ys2)) - 0.006
    oggetto("secchio_catrame", muovi(tornito([(0, 0.0), (0, 0.13), (0.3, 0.16), (0.3, 0.145), (0.27, 0.14), (0.27, 0.0)], 28), np.eye(3), (xs2, ys2, z2)), TIN["legno_tagliato"], vox=0.0035, posa=None,
            extra=lambda P, N_, c: mescola(mescola(c, (P[:, 2] > z2 + 0.25).astype(float), TIN["catrame_scuro"], 0.95), smooth(0.6, 0.9, rumore(P * [1, 1, 0.3], 9, 3, 53)), TIN["catrame_scuro"], 0.8))
    impronta("impronta_secchio", xs2, ys2, 0.2, 0.2, "secchio_catrame")
    YM = min(YM, yc_ - 0.6)
    difetto("cantiere", "un cavalletto con una tavola da mettere in opera e il secchio del catrame", "posizione in cantiere")
if POS in ("tirata_in_secco", "capovolta_sulla_riva", "in_cantiere"):
    for k in range(3):
        x = XM + 0.5 + (XMx - XM - 1.0) * k / 2; y = (YMx - 0.4) if k % 2 else (YM + 0.4)
        if POS == "tirata_in_secco" and g_terra(x, y) < 0.05: x = XMx - 0.6
        sasso(f"sasso_{k + 1}", np.array([x, y, float(quota(x, y)) + 0.012]), 0.07 + 0.025 * k, 60 + k)
if POS == "in_acqua_ormeggiata": YMx = max(YMx, yb2 + 0.6)

# ---------------------------------------------------------------- suolo (acqua, sabbia, erba, terra di cantiere) e toppe fitte
def colore_suolo(P, N_, c):
    X, Y, Z = P[:, 0], P[:, 1], P[:, 2]
    if POS == "in_acqua_ormeggiata": acqua = np.ones(len(P))
    elif POS == "tirata_in_secco": acqua = (g_terra(X, Y) <= 0.003).astype(float)
    else: acqua = np.zeros(len(P))
    terra = TIN["sabbia"] if POS == "tirata_in_secco" else (TIN["erba"] if POS == "capovolta_sulla_riva" else TER_B[0])
    c = mescola(c, np.ones(len(P)), terra, 0.85)
    if POS == "tirata_in_secco":
        g = g_terra(X, Y); c = mescola(c, smooth(0.08, 0.0, g), TIN["sabbia_bagnata"], 0.8)
        c = mescola(c, smooth(0.75, 0.9, rumore(P, 14, 3, 54)) * (g > 0.01), TIN["ghiaia"], 0.6)
        c = mescola(c, smooth(0.06, 0.03, np.abs(g - 0.05)) * smooth(0.3, 0.8, rumore(P, 9, 3, 55)), TIN["alga"], 0.6)
    elif POS == "capovolta_sulla_riva":
        c = mescola(c, smooth(0.1, 0.9, rumore(P * [1, 1, 0], 0.8, 3, 56)), TIN["erba_secca"], 0.4); c = mescola(c, smooth(0.8, 0.97, rumore(P * [1, 1, 0], 0.6, 3, 57)), TIN["sabbia"], 0.35)
    elif POS == "in_cantiere":
        c = mescola(c, smooth(0.2, 0.9, rumore(P, 2.5, 4, 58)), TER_B[2], 0.5)
        c = mescola(c, smooth(0.72, 0.9, rumore(P * [1, 1, 0], 22, 5, 59)), TIN["truciolo"], 0.7)
        c = mescola(c, smooth(0.8, 0.95, rumore(P, 5, 3, 60)), TIN["catrame_scuro"], 0.5)
    w = mescola(c * 0, np.ones(len(P)), TIN["acqua_fiume"], 1.0)
    w = mescola(w, smooth(0.2, 0.9, rumore(P * [1, 1, 0], 0.5, 3, 61)), TIN["acqua_fonda"], 0.45)
    w = mescola(w, smooth(0.0055, 0.0075, onde(X, Y)), TIN["acqua_fiume"] * 1.25, 0.35)
    return c * (1 - acqua[:, None]) + w * acqua[:, None]
def buca(bm):
    """Toglie l'acqua dentro lo scafo e la stringe sul fasciame alla linea di galleggiamento."""
    vs = list(bm.verts); P = np.array([v.co[:] for v in vs]); Pb = (P - T_B) @ M_B
    u = np.clip(Pb[:, 0] / (L / 2), -1, 1); zk, zs = zkel(u), zsh(u); dentro_h = (zk < Z_WL) & (u > U_S) & (u < U_B)
    yw = np.where(dentro_h, sez(u, a_di_z0((Z_WL - zk) / np.maximum(zs - zk, 1e-6)), 1.0)[:, 1] + TP + 0.002, 0.0)
    ins = dentro_h & (np.abs(Pb[:, 1]) < yw)
    via = [f for f in bm.faces if sum(ins[v.index] for v in f.verts) >= 3]
    bmesh.ops.delete(bm, geom=via, context="FACES_ONLY")
    for i, v in enumerate(vs):
        if ins[i] and v.is_valid and v.link_faces:
            q = Pb[i].copy(); q[1] = np.sign(q[1] or 1) * yw[i]; v.co = Vector(tuple(q @ M_B.T + T_B))
    loose = [v for v in bm.verts if not v.link_faces]; bmesh.ops.delete(bm, geom=loose, context="VERTS")
passo_s = float(np.clip(L / 300, 0.035, 0.12))
bm = griglia(np.arange(XM, XMx + 1e-6, passo_s), np.arange(YM, YMx + 1e-6, passo_s), quota)
bm.verts.index_update()
if POS == "in_acqua_ormeggiata": buca(bm)
for f in bm.faces: f.normal_flip()
pezzo("suolo", bm, 0.004, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["acqua_fiume"], foglio=0.01, extra=colore_suolo)
for nome, x0, x1, y0, y1 in IMPRONTE:
    bm = griglia(np.arange(x0, x1 + 1e-6, 0.0035), np.arange(y0, y1 + 1e-6, 0.0035), lambda X, Y: quota(X, Y) + 0.0008)
    for f in bm.faces: f.normal_flip()
    pezzo(nome, bm, 0.004, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["acqua_fiume"], foglio=0.004, extra=colore_suolo)

if ALGHE: difetto("alghe", "alghe e incrostazioni sotto la linea di galleggiamento", R.dati["segni"]["alghe"]["motivo"])
if COLATO and not PIROGA: difetto("catrame", "colature di catrame sotto il labbro dei corsi", R.dati["segni"]["catrame_colato"]["motivo"])
if SCROST: difetto("pittura", "pittura scrostata a chiazze", R.dati["segni"]["pittura_scrostata"]["motivo"])
if RIFATTA: difetto("fasciame", f"un tratto del corso {K_RIF + 1} rifatto con legno più chiaro", R.dati["segni"]["tavola_rifatta"]["motivo"])
if CONSUMO: difetto("spigoli", "spigoli consumati su capodibanda, banchi e remi", R.dati["segni"]["spigoli_consumati"]["motivo"])
difetto("finitura", {"legno_catramato": "catramata, nera e lucida", "dipinta_a_bande": "dipinta a bande di due colori sopra l'acqua, catrame sotto",
                     "polena_scolpita": "catramata col corso di cinta dipinto e la polena scolpita"}[FIN] if not PIROGA else "legno nudo", "finitura della scheda delle variabili")
LATO_P = None
