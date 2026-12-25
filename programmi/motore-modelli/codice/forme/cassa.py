# Forma della macrocategoria CASSA (cavi che si chiudono: cassa a tavole, tronco scavato, cassone a telaio, cassone ferrato,
# baule, madia, cassone nuziale, cofanetto). Struttura minima: corpo (fronte, retro, fianchi, fondo) + coperchio.
# Tutto il resto viene dalla scheda delle variabili (ricerca-reale/schede-variabili/cassa.json, mappata in regole/cassa.json):
# famiglia, coperchio, piedi, ferramenta, maniglie, sopra, posizione, decoro. Colori dalle schede dei materiali.
# La esegue l'anello «forma» della catena con R, CTX, SEME_P. Il davanti è -Y; i lati sono quelli della cassa vista da davanti.
# Simmetrica di forma; coerenza della scheda: ferramenta dello stesso ferro, decoro dello stesso stile (fianchi più semplici),
# piedi gemelli, cuscino solo su coperchio piano. L'asimmetria viene solo da fattura e uso, con un motivo (DIFETTI).
import bpy, bmesh, math, json, os
import numpy as np
from legno import *
import legno
from regole import CARTELLA_REGOLE

def _mat(nome):
    d = json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", nome + ".json"), encoding="utf-8"))
    return {k: lin(v) for k, v in d["colori"].items()}
FER = _mat("metallo-ferro_battuto"); TIN = _mat("tinte-contenuti_e_segni")

FAM = R.scheda("famiglia") or "cassa_a_tavole"; COP = R.scheda("coperchio") or "piatto"; PIEDI = R.scheda("piedi") or "a_terra"
FERR = R.scheda("ferramenta") or "cerniere_e_serratura"; MAN = R.scheda("maniglie") or "nessuna"; SOPRA = R.scheda("sopra") or "niente"
POS = R.scheda("posizione") or "contro_il_muro"; DEC = R.scheda("decoro") or "nessuno"
_var = R.registro.get("variabili", {})
def non_si_applica(g, perche):
    if g in _var: _var[g]["stato"] = f"non si applica: {perche}"
RR = R.caso("cassa")

# ---------------------------------------------------------------- misure
W = R.misura("larga_" + FAM); D = W * R.misura("profonda_su_larga")
H = R.misura("alta_madia") if FAM == "madia_per_il_pane" else W * R.misura("alta_su_larga")
SC = min(1.0, W / 0.6)                                                       # i cofanetti scalano spessori e ferri
T = max(0.006, R.misura("spessore") * (SC if FAM == "cofanetto" else 1.0))
HP = 0.0 if PIEDI == "a_terra" else R.misura("piede_alto") * (SC if FAM == "cofanetto" else 1.0)
if FAM == "cassa_scavata_nel_tronco": HP = 0.0                               # il tronco sta a terra
if FAM == "madia_per_il_pane": HP = H * 0.55                                 # la madia sta su gambe: il trogolo nella metà alta
OV = R.misura("sporgenza_coperchio") * (SC if FAM == "cofanetto" else 1.0)
WF = R.misura("fascia_ferro") * (0.5 + 0.5 * SC)
if COP == "curvo": HL = D * R.misura("freccia_coperchio_curvo")
elif COP == "a_schiena_d_asino": HL = D * R.misura("colmo_schiena_d_asino") + T
elif COP == "a_sarcofago": HL = D * 0.28
else: HL = T * 1.2
if FAM == "madia_per_il_pane": HL = T * 1.2
ZT = H - HL                                                                  # filo superiore del corpo
HB = ZT - HP
M = {"famiglia": FAM, "larga": round(W, 3), "profonda": round(D, 3), "alta": round(H, 3), "corpo_alto": round(HB, 3), "spessore": round(T, 4),
     "piede": round(HP, 3), "coperchio_alto": round(HL, 3)}
difetto("cassa", f"{FAM.replace('_', ' ')} {W:.2f}×{D:.2f}×{H:.2f} m, coperchio {COP.replace('_', ' ')}", "famiglia e coperchio dalla scheda delle variabili")
VOX = float(np.clip(T / 5, 0.0018, 0.0045))

# ---------------------------------------------------------------- costruttori
def lastra(p0, p1, p2, p3, t):
    """Asse a quattro spigoli qualsiasi (p0..p3 in giro sulla faccia di fuori), spessa t verso dentro."""
    P = np.array([p0, p1, p2, p3], float); n = np.cross(P[1] - P[0], P[3] - P[0]); n /= np.linalg.norm(n)
    bm = bmesh.new(); a = [bm.verts.new(tuple(p)) for p in P]; b = [bm.verts.new(tuple(p - n * t)) for p in P]
    bm.faces.new(a); bm.faces.new(b[::-1])
    for i in range(4): bm.faces.new((a[i], b[i], b[(i + 1) % 4], a[(i + 1) % 4]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm

def scatola(x0, x1, y0, y1, z0, z1): return prisma([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1)

def nastro(pts, nor, w):
    """Nastro (fascia di ferro, voluta) lungo pts con la faccia verso nor; da ispessire con «foglio» (cresce verso nor)."""
    pts = np.asarray(pts, float); nor = np.asarray(nor, float)
    if nor.ndim == 1: nor = np.repeat(nor[None], len(pts), 0)
    L_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]; k_ = max(2, int(L_[-1] / 0.005) + 1); s_ = np.linspace(0, L_[-1], k_)
    pts = np.c_[[np.interp(s_, L_, pts[:, i]) for i in range(3)]].T; nor = np.c_[[np.interp(s_, L_, nor[:, i]) for i in range(3)]].T
    nor /= np.linalg.norm(nor, axis=1)[:, None]
    tg = np.gradient(pts, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None] + 1e-12
    l = np.cross(nor, tg); l /= np.linalg.norm(l, axis=1)[:, None] + 1e-12
    bm = bmesh.new(); fil = [[bm.verts.new(tuple(p + q * w * f)) for p, q in zip(pts, l)] for f in (-0.5, -0.17, 0.17, 0.5)]
    for A, B in zip(fil, fil[1:]):
        for i in range(len(pts) - 1): bm.faces.new((A[i], A[i + 1], B[i + 1], B[i]))
    bm.normal_update()
    f0 = next(iter(bm.faces))
    if np.dot(np.array(f0.normal), nor[0]) < 0:
        for f in bm.faces: f.normal_flip()
    return bm

def tubo(pts, r, giri=8):
    """Corda: sezione tonda lungo una spezzata."""
    pts = np.asarray(pts, float); tg = np.gradient(pts, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None]
    up = np.array([0.0, 0.0, 1.0]); bm = bmesh.new(); anelli = []
    for p, t in zip(pts, tg):
        a = np.cross(t, up if abs(t[2]) < 0.9 else np.array([1.0, 0, 0])); a /= np.linalg.norm(a); b = np.cross(t, a)
        anelli.append([bm.verts.new(tuple(p + r * (math.cos(f) * a + math.sin(f) * b))) for f in np.linspace(0, 2 * math.pi, giri, endpoint=False)])
    for i in range(len(anelli) - 1):
        for j in range(giri): bm.faces.new((anelli[i][j], anelli[i][(j + 1) % giri], anelli[i + 1][(j + 1) % giri], anelli[i + 1][j]))
    bm.faces.new(anelli[0][::-1]); bm.faces.new(anelli[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm

# ---------------------------------------------------------------- profilo del coperchio: quota del dorso alla profondità y
Y0, Y1 = -D / 2 - OV, D / 2 + OV
def dorso(y, x=0.0):
    y = np.asarray(y, float); u = np.clip((y - Y0) / (Y1 - Y0), 0, 1)
    if COP == "curvo": return ZT + T * 0.2 + (HL - T * 0.2) * np.sqrt(np.clip(1 - (2 * u - 1) ** 2, 0, 1))
    if COP == "a_schiena_d_asino": return ZT + T + (HL - T) * (1 - np.abs(2 * u - 1))
    if COP == "a_sarcofago":
        wb, wt = (W + 2 * OV - 0.02) / 2, W * 0.36; hx = np.clip((wb - abs(x)) / (wb - wt), 0, 1)
        return ZT + T + (HL - T) * np.minimum(np.clip((1 - np.abs(2 * u - 1)) / 0.55, 0, 1), hx)
    return ZT + HL + 0 * u
PIANO_SOPRA = COP in ("piatto", "ribalta_davanti") or FAM == "madia_per_il_pane"

# ---------------------------------------------------------------- superfici: decoro, posizione, segni
SPACCO = R.segno("spacco"); CONSUMO = R.segno("angoli_consumati"); RUGG = R.segno("ruggine") if FERR != "nessuna_perni_di_legno" else None
TOPPA = R.segno("toppa")
PIT = [TIN["pittura_rossa"], TIN["pittura_verde"], TIN["pittura_blu"]][int(RR.integers(0, 3))]
def campo_fronte(P):
    """Coordinate (u lungo X, v lungo Z) normalizzate sul fronte: 0-1 dentro il corpo."""
    return (P[:, 0] + W / 2) / W, (P[:, 2] - HP) / max(HB, 1e-6)


rg_c = np.random.default_rng(int(RR.integers(1, 99999)))
def gocce_sparse(P, n, raggi, seme, allunga=1.0):
    """Poche macchie tonde (gocce di cera) o allungate (trucioli) messe una per una sulla faccia di sopra,
    con l'orlo morbido: una soglia sul rumore dà invece chiazze sparse come vernice."""
    r_ = np.random.default_rng(seme + len(P)); top = np.where(P[:, 2] >= np.percentile(P[:, 2], 60))[0]
    m = np.zeros(len(P))
    if len(top) == 0: return m
    for q in r_.choice(top, min(n, len(top)), replace=False):
        r0 = r_.uniform(*raggi); a = r_.uniform(0, math.pi); ca, sa = math.cos(a), math.sin(a)
        dx, dy, dz = (P - P[q]).T; u = (dx * ca + dy * sa) / allunga; v = -dx * sa + dy * ca
        d = np.sqrt(u * u + v * v + dz * dz * 4) * (1 + 0.12 * np.sin(np.arctan2(v, u) * 3 + r_.uniform(0, 6)))
        m = np.maximum(m, smooth(r0, r0 * 0.75, d))
    return m

def tinta(P, N, c, faccia):
    fr = faccia in ("fronte", "coperchio")
    if DEC == "cuoio_inciso" and faccia != "fondo":                          # cuoio steso su tutto il fuori, inciso a losanghe, borchie
        c = mescola(c, np.ones(len(P)), TIN["cuoio"], 0.9)
        k = 0.06 * (0.6 + 0.4 * SC); los = np.minimum(np.abs(((P[:, 0] + P[:, 2]) / k) % 1 - 0.5), np.abs(((P[:, 0] - P[:, 2]) / k) % 1 - 0.5))
        c = mescola(c, smooth(0.06, 0.02, los) * (0.5 if not fr else 1.0), TIN["cuoio_scuro"], 0.7)
    if DEC == "dipinto_e_dorato" and fr:
        c = mescola(c, np.ones(len(P)), PIT, 0.85)
        if faccia == "fronte":
            u, v = campo_fronte(P); bordo = np.minimum(np.minimum(u, 1 - u) * W, np.minimum(v, 1 - v) * HB)
            c = mescola(c, smooth(0.022, 0.012, bordo) * smooth(0.006, 0.012, bordo), TIN["oro"], 0.95)
            los = np.abs(((u * W) % 0.16) - 0.08) + np.abs(v * HB - HB / 2)
            c = mescola(c, smooth(0.075, 0.065, los) * smooth(0.055, 0.065, los), TIN["oro"], 0.9)
    if DEC == "intarsio" and fr:
        if faccia == "fronte":
            u, v = campo_fronte(P); bordo = np.minimum(np.minimum(u, 1 - u) * W, np.minimum(v, 1 - v) * HB)
            c = mescola(c, (np.abs(bordo - 0.03) < 0.004).astype(float), COL["intarsio"], 0.9)
            st = np.abs(np.abs((u - 0.5) * W) + np.abs((v - 0.5) * HB) - HB * 0.3) < 0.004
            c = mescola(c, st.astype(float), COL["intarsio"], 0.9)
        else:
            b = np.minimum(np.minimum(P[:, 0] + W / 2, W / 2 - P[:, 0]), np.minimum(P[:, 1] - Y0, Y1 - P[:, 1]))
            c = mescola(c, (np.abs(b - 0.035) < 0.004).astype(float), COL["intarsio"], 0.9)
    if DEC == "traforo_gotico" and faccia == "fronte":                       # archetti acuti scuri nella fascia alta (resa approssimata)
        u, v = campo_fronte(P); x = (u * W) % 0.1 - 0.05; z = (v - 0.55) * HB
        arco = (np.abs(x) < 0.035) & (z > 0) & (z < 0.1 * HB / 0.4 * 0.4 + 0.08) & ((z < 0.06) | (np.hypot(np.abs(x) + 0.03, z - 0.06) < 0.065))
        c = mescola(c, arco.astype(float), COL["sporco"], 0.85)
    if DEC == "intaglio_a_pergamena" and faccia == "fronte":                 # le valli delle pieghe raccolgono lo sporco
        u, v = campo_fronte(P); x = (u * W) % 0.07; valle = np.cos(x / 0.07 * 2 * math.pi) ** 8
        dentro = (np.minimum(u, 1 - u) * W > 0.06) & (np.minimum(v, 1 - v) * HB > 0.05)
        c = mescola(c, valle * dentro, COL["sporco"], 0.55)
    if FERR == "nessuna_perni_di_legno" and faccia in ("fronte", "retro"):   # teste dei cavicchi agli angoli
        u, v = campo_fronte(P); du = np.minimum(u * W, (1 - u) * W) - T / 2; righe = np.abs(((v * HB) % 0.08) - 0.04)
        c = mescola(c, ((np.abs(du) < 0.006) & (righe < 0.006)).astype(float), COL["testa"] * 0.6, 0.9)
    if POS == "ai_piedi_del_letto":
        if faccia == "coperchio": c = mescola(c, smooth(0.25 * D, 0.0, np.abs(P[:, 1] + D * 0.1)) * 0.6, COL["consumato"], 0.7)
        if faccia == "fronte": c = mescola(c, smooth(HP + 0.14, HP, P[:, 2]) * (0.55 + 0.45 * smooth(-0.6, 0.9, legno.celle(np.c_[P[:, 0], P[:, 2] * 3, P[:, 0] * 0], 0.09, 3))), COL["sporco"], 0.45)   # sporco di piedi: velo che sale dal basso
    elif POS == "contro_il_muro":
        if faccia == "retro": c = mescola(c, np.ones(len(P)), COL["chiaro"] * 0.9 + TIN["polvere_grigia"] * 0.1, 0.5)
        if faccia == "coperchio": c = mescola(c, smooth(D * 0.2, D * 0.45, P[:, 1]), TIN["polvere_grigia"], 0.45)
    elif POS == "sacrestia_o_tesoro":
        c = c * 0.78
        if faccia == "coperchio":                                             # gocce di cera (caso reale: cassoni di sacrestia): poche gocce tonde, rade, non chiazze
            c = mescola(c, gocce_sparse(P, int(rg_c.integers(6, 13)), tuple(np.array((0.008, 0.017)) * float(np.clip(W / 1.2, 0.35, 1.0))), 7, allunga=1.0), TIN["cera"] * 0.86, 0.7)
    elif POS == "bottega":
        if faccia == "coperchio":
            gr = np.abs(np.sin(P[:, 0] * 140 + 3 * rumore(P, 4, 3, 9))) < 0.03
            c = mescola(c, gr * smooth(0.3, 0.7, rumore(P, 6, 3, 10)), COL["sporco"], 0.7)
            c = mescola(c, gocce_sparse(P, int(rg_c.integers(10, 22)), (0.004, 0.009), 12, allunga=3.0), TIN["truciolo"], 0.8)   # trucioli: scaglie sottili sparse
    elif POS == "carro":                                                     # fango agli spigoli bassi, schizzi dal viaggio
        c = mescola(c, smooth(HP + 0.15, HP, P[:, 2]) * (0.5 + 0.5 * smooth(-0.6, 0.9, legno.celle(np.c_[P[:, 0], P[:, 2] * 3, P[:, 0] * 0], 0.07, 14))), COL["sporco"], 0.5)
    if SPACCO and faccia == "coperchio":
        sp = np.abs(P[:, 1] - D * 0.12 - 0.01 * rumore(P, 8, 3, 15)) < 0.0025 * SPACCO
        c = mescola(c, sp * (np.abs(P[:, 0]) < W * 0.35 * SPACCO + 0.05), COL["sporco"], 0.95)
    return c

def legno_(nome, bm, asse, faccia, locale=None, spig=0.0012):
    pezzo(nome, bm, VOX, asse, smusso=min(0.002, T / 8), spigoli=spig * (0.6 + 0.6 * (CONSUMO or 0)), locale=locale,
          extra=lambda P, N, c, f=faccia: tinta(P, N, c, f))

def pieghe(P, N):
    """Intaglio a pergamena (linenfold): pieghe verticali nel fronte, dentro gli specchi o al centro dell'asse."""
    u, v = campo_fronte(P); fuori = P[:, 1] < -D / 2 + T * 0.5
    x = (u * W) % 0.07; prof = 0.007 * np.sin(x / 0.07 * 2 * math.pi) ** 2
    dentro = (np.minimum(u, 1 - u) * W > 0.06) & (np.minimum(v, 1 - v) * HB > 0.05)
    P[:, 1] += prof * dentro * fuori; return P

# ---------------------------------------------------------------- corpo
y_fr, y_re = -D / 2, D / 2
S_M = 0.12 * D if FAM == "madia_per_il_pane" else 0.0                         # svasatura della madia
def yfr(z): return y_fr + S_M * float(np.clip(1 - (z - HP) / max(HB, 1e-6), 0, 1))
def xfi(z): return W / 2 - S_M * float(np.clip(1 - (z - HP) / max(HB, 1e-6), 0, 1))
LOC_FR = pieghe if DEC == "intaglio_a_pergamena" and FAM != "cassone_a_telaio_pannellato" else None
if FAM == "cassa_scavata_nel_tronco":
    # un solo pezzo: tronco squadrato a ascia, angoli arrotondati, fianchi un poco convessi
    prof = []
    for t_ in np.linspace(0, 2 * math.pi, 40, endpoint=False):
        cy, sz = math.cos(t_), math.sin(t_); e = 8.0
        prof.append((np.sign(cy) * abs(cy) ** (2 / e) * D / 2, HP + HB / 2 + 0.005 + np.sign(sz) * abs(sz) ** (2 / e) * (HB / 2 + 0.005)))   # 1 cm sotto il coperchio: l'ascia non fa spigoli netti
    bm = prisma(prof, -W / 2, W / 2)
    def _loc(P, N):
        P = P.copy(); Q = np.empty_like(P); Q[:, 0] = P[:, 2]; Q[:, 1] = P[:, 0]; Q[:, 2] = P[:, 1]
        Q += N[:, [2, 0, 1]] * 0.0025 * rumore(Q, 7, 5, 21)[:, None]; return Q
    pezzo("corpo_tronco", bm, VOX * 1.3, 0, smusso=0.01, spigoli=0.003, locale=_loc, extra=lambda P, N, c: tinta(P, N, c, "fronte"))
    unisci("corpo_tronco", "coperchio_*")
    difetto("corpo_tronco", "superfici a colpi d'ascia, spigoli irregolari", "cassa scavata in un tronco")
elif FAM == "madia_per_il_pane":
    # trogolo svasato: il fondo più stretto della bocca, su quattro gambe con traverse
    s = 0.12 * D; z0, z1 = HP, ZT
    pts = lambda x, y, z: (x, y, z)
    legno_("fronte", lastra((-W / 2, y_fr, z1), (W / 2, y_fr, z1), (W / 2 - s, y_fr + s, z0), (-W / 2 + s, y_fr + s, z0), T), 0, "fronte", locale=LOC_FR)
    legno_("retro", lastra((W / 2, y_re, z1), (-W / 2, y_re, z1), (-W / 2 + s, y_re - s, z0), (W / 2 - s, y_re - s, z0), T), 0, "retro")
    legno_("fianco_sx", lastra((-W / 2, y_re, z1), (-W / 2, y_fr, z1), (-W / 2 + s, y_fr + s, z0), (-W / 2 + s, y_re - s, z0), T), 1, "fianco")
    legno_("fianco_dx", lastra((W / 2, y_fr, z1), (W / 2, y_re, z1), (W / 2 - s, y_re - s, z0), (W / 2 - s, y_fr + s, z0), T), 1, "fianco")
    legno_("fondo", scatola(-W / 2 + s - T * 0.6, W / 2 - s + T * 0.6, y_fr + s - T * 0.6, y_re - s + T * 0.6, z0 - T, z0 + T * 0.3), 0, "fondo")
    for p_ in ("fronte", "retro", "fianco_sx", "fianco_dx"): unisci(p_, "fondo")
    g = 0.05; spl = 0.05
    for nome, sx, sy in (("gamba_davanti_sx", -1, -1), ("gamba_davanti_dx", 1, -1), ("gamba_dietro_dx", 1, 1), ("gamba_dietro_sx", -1, 1)):
        xa, ya = sx * (W / 2 - s - g / 2), sy * (D / 2 - s - g / 2)
        bm = tronco([(0, g, g, sx * spl, sy * spl), (HP, g, g, 0, 0)])
        def _pg(P, xa=xa, ya=ya): P[:, 0] += xa; P[:, 1] += ya; return P
        pezzo(nome, bm, VOX, 2, smusso=0.003, spigoli=0.0016, posa=_pg, extra=lambda P, N, c: tinta(P, N, c, "fianco")); unisci(nome, "fondo")
    for lato, sy in (("davanti", -1), ("dietro", 1)):
        za = 0.15; ya = sy * (D / 2 - s - g / 2 + spl * (1 - za / HP))
        xa_ = W / 2 - s - g / 2 + spl * (1 - za / HP)
        legno_(f"traversa_{lato}", scatola(-xa_, xa_, ya - 0.015, ya + 0.015, za, za + 0.035), 0, "fianco")
        unisci(f"traversa_{lato}", "gamba_*")
    if PIEDI != "fianchi_prolungati": difetto("gambe", f"gambe della madia ({PIEDI.replace('_', ' ')} reso come gambe svasate)", "la madia sta sempre su gambe")
    if PIEDI == "zoccolo": non_si_applica("piedi", "la madia sta su gambe, lo zoccolo diventa la traversa bassa")
else:
    pannellato = FAM == "cassone_a_telaio_pannellato"
    zb0 = HP if PIEDI != "fianchi_prolungati" else HP
    # fronte e retro: assi orizzontali (oppure telaio con specchi), larghe quanto la cassa
    if pannellato:
        n_sp = R.scelta("specchi_fronte"); sw = 0.07 * SC + 0.02; rh = 0.07
        z_s0 = 0.0 if PIEDI == "fianchi_prolungati" else HP
        for nome, x0 in (("fronte_montante_sx", -W / 2), ("fronte_montante_dx", W / 2 - sw)):
            legno_(nome, scatola(x0, x0 + sw, y_fr, y_fr + T, z_s0, ZT), 2, "fronte"); unisci(nome, "fronte_traversa_*")
        legno_("fronte_traversa_alta", scatola(-W / 2 + sw - 0.002, W / 2 - sw + 0.002, y_fr, y_fr + T, ZT - rh, ZT), 0, "fronte")
        legno_("fronte_traversa_bassa", scatola(-W / 2 + sw - 0.002, W / 2 - sw + 0.002, y_fr, y_fr + T, HP, HP + rh), 0, "fronte")
        xs = np.linspace(-W / 2 + sw, W / 2 - sw, n_sp + 1)
        for i in range(1, n_sp):
            legno_(f"fronte_traversa_mezzo_{i}", scatola(xs[i] - sw * 0.4, xs[i] + sw * 0.4, y_fr, y_fr + T, HP + rh - 0.002, ZT - rh + 0.002), 2, "fronte")
        for i in range(n_sp):
            x0 = xs[i] + (sw * 0.4 if i else 0) - 0.004; x1 = xs[i + 1] - (sw * 0.4 if i < n_sp - 1 else 0) + 0.004
            loc = pieghe if DEC == "intaglio_a_pergamena" else None
            legno_(f"fronte_specchio_{i + 1}", scatola(x0, x1, y_fr + T * 0.35, y_fr + T * 0.75, HP + rh - 0.004, ZT - rh + 0.004), 2, "fronte", locale=loc)
            unisci(f"fronte_specchio_{i + 1}", "fronte_traversa_*")
        legno_("retro", scatola(-W / 2, W / 2, y_re - T, y_re, HP, ZT), 0, "retro")
        for nome, x0 in (("fianco_sx", -W / 2), ("fianco_dx", W / 2 - T)):
            legno_(nome, scatola(x0, x0 + T, y_fr + T - 0.001, y_re - T + 0.001, HP if PIEDI != "fianchi_prolungati" else 0.0, ZT), 1, "fianco")
            unisci(nome, "fronte_montante_*", "retro")
    else:
        n_as = R.scelta("assi_fronte") if FAM != "cofanetto" else 1
        zs = np.linspace(HP, ZT, n_as + 1)
        for i in range(n_as):
            legno_(f"fronte_{i + 1}", scatola(-W / 2, W / 2, y_fr, y_fr + T, zs[i] + 0.0006, zs[i + 1] - 0.0006), 0, "fronte", locale=LOC_FR)
            legno_(f"retro_{i + 1}", scatola(-W / 2, W / 2, y_re - T, y_re, zs[i] + 0.0006, zs[i + 1] - 0.0006), 0, "retro")
            unisci(f"fronte_{i + 1}", "fianco_*"); unisci(f"retro_{i + 1}", "fianco_*")
        # fianchi: con i piedi «fianchi prolungati» scendono a terra con l'arco ritagliato (cassa a sei assi)
        for nome, x0 in (("fianco_sx", -W / 2 - 0.0005), ("fianco_dx", W / 2 - T + 0.0005)):
            if PIEDI == "fianchi_prolungati":
                fw = max(0.03, 0.18 * (D - 2 * T)); ys_ = np.linspace(y_fr + T + fw, y_re - T - fw, 9)
                arco = [(y, HP * 0.85 * math.sin(math.pi * (y - ys_[0]) / (ys_[-1] - ys_[0]))) for y in ys_]
                prof = [(y_fr + T, 0.0)] + arco + [(y_re - T, 0.0), (y_re - T, ZT), (y_fr + T, ZT)]
                prof = [(y_fr + T, 0.0), (ys_[0], 0.0)] + arco[1:-1] + [(ys_[-1], 0.0), (y_re - T, 0.0), (y_re - T, ZT), (y_fr + T, ZT)]
                bm = prisma(prof, x0, x0 + T)
                def _lf(P, N):
                    Q = np.empty_like(P); Q[:, 0] = P[:, 2]; Q[:, 1] = P[:, 0]; Q[:, 2] = P[:, 1]; return Q
                legno_(nome, bm, 1, "fianco", locale=_lf)
            else:
                legno_(nome, scatola(x0, x0 + T, y_fr + T - 0.001, y_re - T + 0.001, HP, ZT), 1, "fianco")
    legno_("fondo", scatola(-W / 2 + T * 0.5, W / 2 - T * 0.5, y_fr + T * 0.5, y_re - T * 0.5, HP, HP + T), 0, "fondo")
    unisci("fondo", "fianco_*")
    # piedi: zoccolo (cornice bassa), zampe ferine (piedi torniti a artiglio), a terra
    if PIEDI == "zoccolo":
        sp = 0.012
        for nome, x0, x1, y0, y1, asse in (("zoccolo_davanti", -W / 2 - sp, W / 2 + sp, y_fr - sp, y_fr + 0.03, 0), ("zoccolo_dietro", -W / 2 - sp, W / 2 + sp, y_re - 0.03, y_re + sp, 0),
                                           ("zoccolo_sx", -W / 2 - sp, -W / 2 + 0.03, y_fr + 0.03, y_re - 0.03, 1), ("zoccolo_dx", W / 2 - 0.03, W / 2 + sp, y_fr + 0.03, y_re - 0.03, 1)):
            legno_(nome, scatola(x0, x1, y0, y1, 0.0, HP + 0.002), asse, "fianco"); unisci(nome, "zoccolo_*")
    elif PIEDI == "zampe_ferine":
        for nome, sx, sy in (("zampa_davanti_sx", -1, -1), ("zampa_davanti_dx", 1, -1), ("zampa_dietro_dx", 1, 1), ("zampa_dietro_sx", -1, 1)):
            r = HP * 0.55; bm = tornio([(0, r * 0.95), (r * 0.25, r * 1.08), (r * 0.6, r * 0.8), (HP * 0.75, r * 0.55), (HP * 0.9, r * 0.75), (HP + 0.003, r * 0.8)], lati=16)
            def _pz(P, sx=sx, sy=sy):
                a = np.arctan2(P[:, 1], P[:, 0]); dito = 0.12 * np.clip(np.cos(4 * a), 0, 1) * smooth(HP * 0.4, 0.0, P[:, 2])   # artigli
                P[:, 0] *= 1 + dito; P[:, 1] *= 1 + dito; P[:, 0] += sx * (W / 2 - r * 1.1); P[:, 1] += sy * (D / 2 - r * 1.1); return P
            pezzo(nome, bm, VOX, 2, smusso=0.002, spigoli=0.0015, posa=_pz, extra=lambda P, N, c: tinta(P, N, c, "fianco")); unisci(nome, "fondo", "fianco_*")
        difetto("zampe", "zampe ferine tornite con artigli accennati (intaglio approssimato)", "piedi della scheda delle variabili")

# ---------------------------------------------------------------- coperchio
BASE = "corpo_*" if FAM == "cassa_scavata_nel_tronco" else "fianco_*"
if COP in ("piatto", "ribalta_davanti") or FAM == "madia_per_il_pane":
    n_c = R.scelta("assi_coperchio") if FAM != "cofanetto" else 1
    ys = np.linspace(Y0, Y1, n_c + 1)
    for i in range(n_c):
        legno_(f"coperchio_{i + 1}", scatola(-W / 2 - OV, W / 2 + OV, ys[i] + 0.0006, ys[i + 1] - 0.0006, ZT, ZT + T * 1.2), 0, "coperchio")
        unisci(f"coperchio_{i + 1}", BASE)
    if n_c > 1 and FAM != "cofanetto":   # testate sotto il coperchio a più assi
        for nome, x0 in (("coperchio_testata_sx", -W / 2 - OV), ("coperchio_testata_dx", W / 2 + OV - 0.05)):
            legno_(nome, scatola(x0, x0 + 0.05, Y0, Y1, ZT + T * 1.2 - 0.001, ZT + T * 1.2 + T * 0.8), 1, "coperchio"); unisci(nome, "coperchio_*")
    if COP == "ribalta_davanti":
        legno_("ribalta", scatola(-W / 2 + 0.03, W / 2 - 0.03, y_fr - 0.008, y_fr + 0.0005, HP + 0.03, ZT - 0.03), 0, "fronte"); unisci("ribalta", "fronte*")
        for k, x in enumerate((-W * 0.3, W * 0.3)):
            pezzo(f"ribalta_cerniera_{k + 1}", tornio([(0, 0.008), (0.06, 0.008)], lati=10), 0.0015, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=FER["base"],
                  posa=lambda P, x=x: np.c_[P[:, 2] + x - 0.03, P[:, 0] + y_fr - 0.009, P[:, 1] + HP + 0.03])
            unisci(f"ribalta_cerniera_{k + 1}", "ribalta")
        difetto("ribalta", "fronte a ribalta su due cerniere in basso", "coperchio a ribalta (madia)")
elif COP == "curvo":
    a_ = np.linspace(0, math.pi, 28); cy = (Y0 + Y1) / 2; ry = (Y1 - Y0) / 2
    est = [(cy - ry * math.cos(t), ZT + (HL - T * 0.2) * math.sin(t) + T * 0.2) for t in a_]
    inn = [(cy - (ry - T) * math.cos(t), ZT + (HL - T * 1.2) * math.sin(t) + T * 0.2) for t in a_]
    bm = prisma(est + inn[::-1], -W / 2 - OV + T, W / 2 + OV - T)
    def _lc(P, N): Q = np.empty_like(P); Q[:, 0] = P[:, 2]; Q[:, 1] = P[:, 0]; Q[:, 2] = P[:, 1]; return Q
    legno_("coperchio_volta", bm, 0, "coperchio", locale=_lc); unisci("coperchio_volta", "coperchio_testa_*")
    for nome, x0 in (("coperchio_testa_sx", -W / 2 - OV), ("coperchio_testa_dx", W / 2 + OV - T)):
        bm = prisma(est + [(Y1, ZT), (Y0, ZT)], x0, x0 + T)
        legno_(nome, bm, 1, "coperchio", locale=_lc); unisci(nome, BASE)
elif COP == "a_schiena_d_asino":
    yc = (Y0 + Y1) / 2; zc = ZT + HL
    legno_("coperchio_falda_davanti", lastra((-W / 2 - OV, Y0, ZT + T), (W / 2 + OV, Y0, ZT + T), (W / 2 + OV, yc + 0.004, zc), (-W / 2 - OV, yc + 0.004, zc), T), 0, "coperchio")
    legno_("coperchio_falda_dietro", lastra((W / 2 + OV, Y1, ZT + T), (-W / 2 - OV, Y1, ZT + T), (-W / 2 - OV, yc - 0.004, zc), (W / 2 + OV, yc - 0.004, zc), T), 0, "coperchio")
    unisci("coperchio_falda_davanti", "coperchio_*"); unisci("coperchio_falda_dietro", "coperchio_*")
    for nome, x0 in (("coperchio_timpano_sx", -W / 2 - OV + T), ("coperchio_timpano_dx", W / 2 + OV - 2 * T)):
        bm = prisma([(Y0 + T, ZT), (Y1 - T, ZT), (Y1 - T, ZT + T), (yc, zc - T * 0.5), (Y0 + T, ZT + T)], x0, x0 + T)
        def _lt(P, N): Q = np.empty_like(P); Q[:, 0] = P[:, 2]; Q[:, 1] = P[:, 0]; Q[:, 2] = P[:, 1]; return Q
        legno_(nome, bm, 1, "coperchio", locale=_lt); unisci(nome, BASE)
else:   # a sarcofago: base piana e tronco di piramide sopra
    legno_("coperchio_base", scatola(-W / 2 - OV, W / 2 + OV, Y0, Y1, ZT, ZT + T), 0, "coperchio"); unisci("coperchio_base", BASE)
    bm = tronco([(ZT + T - 0.001, W + 2 * OV - 0.02, (Y1 - Y0) - 0.02, 0, 0), (ZT + HL, W * 0.72, (Y1 - Y0) * 0.45, 0, 0)])
    legno_("coperchio_tronco", bm, 0, "coperchio"); unisci("coperchio_tronco", "coperchio_base")

# ---------------------------------------------------------------- ferramenta (coerenza: stesso ferro, stessa fattura)
def ferro(nome, bm, unito, spessore=0.0025):
    def _t(P, N, c):
        if RUGG: c = mescola(c, smooth(0.15, 0.75, rumore(P, 50, 4, 31)) * (0.5 + 0.5 * smooth(H, 0.0, P[:, 2])), FER["ruggine"], 0.8 * RUGG)
        return c
    pezzo(nome, bm, 0.0015, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=FER["base"], foglio=spessore * (0.6 + 0.4 * SC), extra=_t); unisci(nome, unito)

def giro(x):
    """Spezzata che fascia la cassa alla x data: su dal fondo del fronte, sopra il coperchio, giù dal retro (con le normali)."""
    p, n = [], []
    for z in np.linspace(HP + 0.01, ZT - 0.002, 6): p.append((x, y_fr - 0.0004, z)); n.append((0, -1, 0))
    ys = np.linspace(Y0 - 0.0004, Y1 + 0.0004, 30)
    zs = dorso(ys, x); dz = np.gradient(zs, ys)
    for y, z, d in zip(ys, zs, dz):
        nn = np.array([0, -d, 1.0]); nn /= np.linalg.norm(nn); p.append((x, y, z + 0.0004)); n.append(tuple(nn))
    for z in np.linspace(ZT - 0.002, HP + 0.01, 6): p.append((x, y_re + 0.0004, z)); n.append((0, 1, 0))
    return p, n

def serratura(nome, x, w_=0.07, h_=0.09):
    w_ *= 0.5 + 0.5 * SC; h_ *= 0.5 + 0.5 * SC; z = ZT - h_ / 2 - 0.02 * SC
    pts = [(x, yfr(zz) - 0.0004, zz) for zz in np.linspace(z - h_ / 2, z + h_ / 2, 4)]
    ferro(nome, nastro(pts, (0, -1, 0), w_), "fronte*", 0.003)
    if FAM == "cassa_scavata_nel_tronco": legno.UNIONI[-1] = (nome, ["corpo_*"])
    # bocchetta (foro della chiave) scura e catenaccio che scende dal coperchio
    pts = [(x, yfr(zz) - 0.0045, zz) for zz in np.linspace(z + h_ * 0.1, dorso(Y0) + 0.002, 4)]
    ferro(nome + "_catenaccio", nastro(pts, (0, -1, 0), w_ * 0.35), nome, 0.003)

STRAPS = []
if FERR in ("cerniere_e_serratura", "tre_serrature"):
    for k, x in enumerate((-W * 0.3, W * 0.3)):     # bandelle delle cerniere: sul coperchio dal retro verso il davanti, poi giù sul retro
        p, n = giro(x); keep = [i for i, q in enumerate(p) if q[1] > -D * 0.1 and q[2] > ZT - 0.12 * SC]
        ferro(f"cerniera_{k + 1}", nastro([p[i] for i in keep], [n[i] for i in keep], WF * 0.9), "coperchio_*")
    if FERR == "cerniere_e_serratura": serratura("serratura", 0.0)
    else:
        for k, x in enumerate((-W * 0.3, 0.0, W * 0.3)): serratura(f"serratura_{k + 1}", x, 0.06, 0.08)
        difetto("serrature", "tre serrature: tre chiavi per tre custodi", "ferramenta della scheda delle variabili")
elif FERR == "fasce_di_ferro_fitte":
    passo = R.misura("passo_fasce_fitte") * (0.5 + 0.5 * SC); n = max(2, int(W / passo))
    for k, x in enumerate(np.linspace(-W / 2 + W / (2 * n), W / 2 - W / (2 * n), n)):
        p, n_ = giro(x); ferro(f"fascia_{k + 1:02d}", nastro(p, n_, WF), "coperchio_*")
    for nome, z in (("fascia_bassa", HP + 0.02), ("fascia_alta", ZT - 0.02)):
        pts = [(x, y_fr - 0.0045, z) for x in np.linspace(-W / 2 + 0.005, W / 2 - 0.005, 24)]
        ferro(nome, nastro(pts, (0, -1, 0), WF * 0.8), "fascia_*")
    serratura("serratura", 0.0)
    difetto("ferro", f"{n} fasce di ferro che fasciano fronte, coperchio e retro", "ferramenta della scheda delle variabili")
else:
    difetto("cavicchi", "nessun ferro: teste dei cavicchi di legno agli angoli", "ferramenta della scheda delle variabili")

if DEC == "ferri_decorativi_a_volute":   # volute di ferro sul fronte, simmetriche (coerenza: stesso ferro della ferramenta)
    for k, (cx, sgn) in enumerate(((-W * 0.25, 1), (W * 0.25, -1))):
        t_ = np.linspace(0, 3.2 * math.pi, 60); rr = 0.012 + 0.022 * SC * t_ / (3.2 * math.pi) * 2.2
        pts = [(cx + sgn * r * math.cos(t), y_fr - 0.0004, HP + HB * 0.5 + r * math.sin(t)) for t, r in zip(t_, rr)]
        ferro(f"voluta_{k + 1}", nastro(pts, (0, -1, 0), 0.012 * (0.5 + 0.5 * SC)), "fronte*", 0.003)
        if FAM in ("cassa_scavata_nel_tronco",): legno.UNIONI[-1] = (f"voluta_{k + 1}", ["corpo_*"])
    difetto("volute", "due volute di ferro sul fronte, una specchio dell'altra", "decoro della scheda delle variabili")

if MAN == "anelli_di_ferro_ai_fianchi":
    for k, sx in enumerate((-1, 1)):
        zr = HP + HB * 0.7; xf = sx * (xfi(zr + 0.01) + 0.0004); rA = 0.035 * (0.5 + 0.5 * SC)
        ferro(f"maniglia_piastra_{k + 1}", nastro([(xf, -0.03 * SC, zr + 0.01), (xf, 0.03 * SC, zr + 0.01)], (sx, 0, 0), 0.04 * (0.5 + 0.5 * SC)), "fianco_*")
        if FAM in ("cassa_scavata_nel_tronco",): legno.UNIONI[-1] = (f"maniglia_piastra_{k + 1}", ["corpo_*"])
        bm = bmesh.new(); r_ = 0.004 * (0.6 + 0.4 * SC); V_ = []; cen = np.array([xf + sx * 0.0055, 0.0, zr - rA])
        for i in range(36):
            a = 2 * math.pi * i / 36; rad = np.array([0.0, math.cos(a), math.sin(a)])
            V_.append([bm.verts.new(tuple(cen + (rA + r_ * math.cos(b)) * rad + r_ * math.sin(b) * np.array([sx, 0.0, 0.0]))) for b in np.linspace(0, 2 * math.pi, 8, endpoint=False)])
        for i in range(36):
            for j in range(8): bm.faces.new((V_[i][j], V_[(i + 1) % 36][j], V_[(i + 1) % 36][(j + 1) % 8], V_[i][(j + 1) % 8]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        pezzo(f"maniglia_anello_{k + 1}", bm, 0.002, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=FER["base"]); unisci(f"maniglia_anello_{k + 1}", f"maniglia_piastra_{k + 1}")
    if FAM == "madia_per_il_pane": difetto("maniglie", "anelli sui fianchi svasati (resi diritti)", "maniglie della scheda delle variabili")
if RUGG: difetto("ferro", "ruggine sulla ferramenta, più forte in basso", R.dati["segni"]["ruggine"]["motivo"])
if CONSUMO: difetto("spigoli", "spigoli consumati e chiari", R.dati["segni"]["angoli_consumati"]["motivo"])
if SPACCO: difetto("coperchio", "spacco lungo la fibra del coperchio", R.dati["segni"]["spacco"]["motivo"])
if TOPPA and FAM not in ("cassa_scavata_nel_tronco",):
    xt = float(RR.uniform(-W * 0.3, W * 0.3)); zt_ = HP + HB * float(RR.uniform(0.25, 0.6)); wt = 0.12 * SC + 0.04
    legno_("toppa", scatola(xt - wt / 2, xt + wt / 2, y_fr - 0.008, y_fr + 0.0006, zt_ - wt * 0.35, zt_ + wt * 0.35), 0, "toppa")
    unisci("toppa", "fronte*")
    difetto("toppa", "tavoletta inchiodata sul fronte", R.dati["segni"]["toppa"]["motivo"])

# ---------------------------------------------------------------- sopra: panni, cuscino, candela e oggetti, coperta di cuoio
ZS = float(dorso(0.0))
def stoffa(nome, x0, x1, y0, y1, z0, z1, gonfio=0.0):
    bm = tronco([(z0, x1 - x0, y1 - y0, (x0 + x1) / 2, (y0 + y1) / 2), (z0 + (z1 - z0) * 0.5, (x1 - x0) * (1 + gonfio), (y1 - y0) * (1 + gonfio), (x0 + x1) / 2, (y0 + y1) / 2), (z1, x1 - x0, y1 - y0, (x0 + x1) / 2, (y0 + y1) / 2)])
    pezzo(nome, bm, 0.004, 0, smusso=min(0.015, (z1 - z0) * 0.4), spigoli=0.0, materia="tessuto")
if SOPRA == "panni_piegati":
    n = R.scelta("panni"); z = ZS
    for i in range(n):
        dx, dy = RR.uniform(-0.02, 0.02, 2); h_ = float(RR.uniform(0.03, 0.05)); w_ = min(0.45, W * 0.5) * float(RR.uniform(0.85, 1.0))
        stoffa(f"panno_{i + 1}", -w_ / 2 + dx, w_ / 2 + dx, -D * 0.3 + dy, D * 0.3 + dy, z - 0.002, z + h_); z += h_ - 0.004
        unisci(f"panno_{i + 1}", "coperchio_*" if i == 0 else f"panno_{i}")
    difetto("sopra", f"{n} panni piegati sul coperchio", "sopra della scheda delle variabili")
elif SOPRA == "cuscino_seduta":
    stoffa("cuscino", -W * 0.38, W * 0.38, Y0 + 0.03, Y1 - 0.03, ZS - 0.002, ZS + 0.07, gonfio=0.04); unisci("cuscino", "coperchio_*")
    difetto("sopra", "cuscino da seduta sul coperchio piano", "sopra della scheda delle variabili (coerenza coperchio_e_seduta)")
elif SOPRA == "candela_o_oggetti":
    xs_ = -W * 0.25 * SC
    pezzo("candeliere", tornio([(0, 0.05 * SC + 0.02), (0.012, 0.045 * SC + 0.015), (0.03, 0.012), (0.12 * SC + 0.04, 0.01), (0.13 * SC + 0.045, 0.025), (0.14 * SC + 0.05, 0.0)], lati=16),
          0.0015, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["ottone"], posa=lambda P: np.c_[P[:, 0] + xs_, P[:, 1], P[:, 2] + ZS - 0.002])
    pezzo("candela", tornio([(0, 0.01), (0.08 * SC + 0.04, 0.0095), (0.085 * SC + 0.045, 0.0)], lati=12), 0.0015, 2, smusso=0.0, spigoli=0.0, materia="oggetto",
          colore=TIN["cera"], posa=lambda P: np.c_[P[:, 0] + xs_, P[:, 1], P[:, 2] + ZS + 0.14 * SC + 0.045])
    xb = W * 0.2 * SC
    legno_("scatolina", scatola(xb - 0.06 * SC - 0.02, xb + 0.06 * SC + 0.02, -0.04, 0.04, ZS - 0.002, ZS + 0.05 * SC + 0.02), 0, "fianco")
    unisci("candeliere", "coperchio_*"); unisci("candela", "candeliere"); unisci("scatolina", "coperchio_*")
    difetto("sopra", "candeliere e una scatolina sul coperchio", "sopra della scheda delle variabili")
elif SOPRA == "coperta_di_cuoio":
    xs_ = np.linspace(-W * 0.32, W * 0.42, 14); ys_ = np.linspace(Y0, Y1, 26)
    bm = bmesh.new(); grid = []
    for x in xs_:
        riga = []
        for y in [Y0 - 0.0005] * 1 + list(ys_):
            z = float(dorso(y)) + 0.003 + 0.004 * math.sin(x * 23 + y * 9)
            riga.append(bm.verts.new((x, y, z)))
        cad = [bm.verts.new((x, Y0 - 0.004, float(dorso(Y0)) - h)) for h in np.linspace(0.02, 0.16 * (0.5 + 0.5 * SC), 6)]   # falda che cade sul davanti
        grid.append(cad[::-1] + riga)
    for i in range(len(grid) - 1):
        for j in range(len(grid[0]) - 1): bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
    bm.normal_update(); f0 = next(iter(bm.faces))
    pezzo("coperta_cuoio", bm, 0.004, 0, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["cuoio"], foglio=0.004,
          extra=lambda P, N, c: mescola(c, smooth(0.3, 0.9, rumore(P, 9, 4, 41)), TIN["cuoio_scuro"], 0.4))
    unisci("coperta_cuoio", "coperchio_*")
    difetto("sopra", "coperta di cuoio gettata sul coperchio, ricade sul davanti", "sopra della scheda delle variabili")

# ---------------------------------------------------------------- posizione: corde del carro
if POS == "carro":
    for k, x in enumerate((-W * 0.32, W * 0.32)):
        p, n_ = giro(x + 0.03); P_ = np.array(p) + np.array(n_) * 0.008
        pezzo(f"corda_{k + 1}", tubo(P_, 0.007), 0.0025, 0, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["corda"],
              extra=lambda P, N, c: mescola(c, smooth(0.2, 0.7, np.sin(P[:, 0] * 300 + P[:, 1] * 300 + P[:, 2] * 300)), COL["sporco"], 0.35))
        unisci(f"corda_{k + 1}", "coperchio_*")
    difetto("carro", "legata con due corde per il trasporto", "posizione della scheda delle variabili")
elif POS == "ai_piedi_del_letto": difetto("posizione", "coperchio consumato al centro davanti, ci si siede", "ai piedi del letto")
elif POS == "contro_il_muro": difetto("posizione", "retro grezzo e polvere sul bordo di dietro del coperchio", "contro il muro")
elif POS == "sacrestia_o_tesoro": difetto("posizione", "patina scura e gocce di cera sul coperchio", "sacrestia o tesoro")
elif POS == "bottega": difetto("posizione", "graffi e trucioli sul coperchio", "in bottega")
if DEC in ("intaglio_a_pergamena", "traforo_gotico", "dipinto_e_dorato", "intarsio", "cuoio_inciso"):
    difetto("decoro", f"{DEC.replace('_', ' ')} sul fronte e sul coperchio, fianchi più semplici", "decoro della scheda (coerenza decoro_unico)")
if FAM == "cassa_scavata_nel_tronco" and PIEDI == "fianchi_prolungati": non_si_applica("piedi", "un tronco scavato non ha fianchi da prolungare: sta a terra")
LATO_P = None
