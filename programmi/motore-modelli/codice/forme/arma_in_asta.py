# Forma della macrocategoria ARMA IN ASTA (lancia, alabarda, roncone o falcione, spiedo, partigiana, picca, forcone o falce
# inastata) con innesto, asta, puntale, ornamenti, finitura del ferro e posizione.
# Struttura minima: un'asta di legno; in cima un ferro forgiato in un piano solo (lama, becco, cuspide) col cannone che
# abbraccia l'asta e, se ci sono, le bandelle inchiodate lungo l'asta; in fondo, se c'è, un puntale. Tutto il resto viene dalla
# scheda delle variabili (ricerca-reale/schede-variabili/arma_in_asta.json, mappata in regole/arma_in_asta.json).
# I ferri sono sagome piane come i pezzi veri del Met: il contorno (in x, z) diventa una lamina con lo spessore che cala verso
# il filo (distanza dal bordo) e la costola in mezzo, così filo, smusso e costola nascono dalla stessa regola.
# Asse dell'arma: Z locale, z = 0 al piede dell'asta; piano del ferro = X Z, la lama verso +X.
import bpy, bmesh, math, json, os
import numpy as np
from scipy.ndimage import distance_transform_edt
from legno import *
import legno
from regole import CARTELLA_REGOLE

def _matd(nome): return json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", nome + ".json"), encoding="utf-8"))
def _mat(nome): return {k: lin(v) for k, v in _matd(nome)["colori"].items()}
TIN = _mat("tinte-contenuti_e_segni"); FER = _mat("metallo-ferro_battuto")
TER_B = [lin(t) for t in _matd("terra-battuta-bruna")["tinte"]]

TIPO = R.scheda("tipo") or "lancia_semplice"; USO = R.scheda("uso") or "ronda"; POS = R.scheda("posizione") or "appoggiata_al_muro"
INN = R.scheda("innesto") or "a_cannone_semplice"; ASTA = R.scheda("asta") or "frassino_tondo"; PUNT = (R.scheda("puntale_in_fondo") or "no") == "sì"
ORN = R.scheda("ornamenti") or "nessuno"; TESTA = R.scheda("testa") or "ferro_grezzo"
_var = R.registro.get("variabili", {})
def non_si_applica(g, perche):
    if g in _var: _var[g]["stato"] = f"non si applica: {perche}"
def non_costruibile(g, perche):
    if g in _var: _var[g]["stato"] = f"non costruibile: {perche}"
RR = R.caso("arma")
LUSSO = float(R.registro.get("cursori", {}).get("lusso", 0.25)) if isinstance(R.registro.get("cursori"), dict) else 0.25
def mixv(c, m, col, f=1.0):
    m = np.asarray(m, float)[:, None] * f; return c * (1 - m) + np.asarray(col) * m

# ---------------------------------------------------------------- coerenze che la scelta del master può aver scavalcato
if POS == "in_mano": non_costruibile("posizione", "serve la figura della guardia (abitanti del villaggio): resta appoggiata al muro"); POS = "appoggiata_al_muro"
if USO == "rastrelliera" and POS != "rastrelliera": non_si_applica("posizione", "l'uso «rastrelliera» la mette nella rastrelliera"); POS = "rastrelliera"
if POS == "rastrelliera" and USO != "rastrelliera": non_si_applica("uso", "nella rastrelliera l'arma è a riposo"); USO = "rastrelliera"
if TIPO == "forcone_o_falce_inastata":
    for g, v, d in (("ornamenti", ORN, "nessuno"), ("testa", TESTA, "ferro_grezzo"), ("asta", ASTA, "frassino_tondo"), ("innesto", INN, "a_cannone_semplice")):
        if v != d: non_si_applica(g, "l'attrezzo del contadino non ha stemma, oro, velluto né bandelle")
    ORN, TESTA, ASTA, INN = "nessuno", "ferro_grezzo", "frassino_tondo", "a_cannone_semplice"
if ORN == "stemma_inciso" and TIPO in ("lancia_semplice", "picca"): non_si_applica("ornamenti", "il ferro è troppo stretto per uno stemma: nappa"); ORN = "nappa"
RUGG = R.segno("ruggine") if TESTA == "ferro_grezzo" else 0.0; TACCHE = R.segno("tacche_al_filo"); UNTO = R.segno("asta_scurita")

COL_F = {"ferro_grezzo": FER["base"] * 0.6 + TIN["acciaio_chiaro"] * 0.4, "acciaio_brunito": TIN["acciaio_brunito"], "inciso_e_dorato": TIN["acciaio_chiaro"] * 0.85}[TESTA]

# ---------------------------------------------------------------- costruttori comuni
def rot(asse, a):
    c, s = math.cos(a), math.sin(a)
    if asse == "x": return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
    if asse == "y": return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
def tubo_in(bm, pts, r, giri=8, chiudi=True):
    pts = np.asarray(pts, float); tg = np.gradient(pts, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None] + 1e-12
    up = np.array([0.0, 0.0, 1.0]); an = []; rr = np.broadcast_to(np.asarray(r, float), (len(pts),))
    for p, t, r_ in zip(pts, tg, rr):
        a = np.cross(t, up if abs(t[2]) < 0.9 else np.array([1.0, 0, 0])); a /= np.linalg.norm(a); b = np.cross(t, a)
        an.append([bm.verts.new(tuple(p + r_ * (math.cos(f) * a + math.sin(f) * b))) for f in np.linspace(0, 2 * math.pi, giri, endpoint=False)])
    for i in range(len(an) - 1):
        for j in range(giri): bm.faces.new((an[i][j], an[i][(j + 1) % giri], an[i + 1][(j + 1) % giri], an[i + 1][j]))
    if chiudi: bm.faces.new(an[0][::-1]); bm.faces.new(an[-1])
    return bm
def tubo(pts, r, giri=8, chiudi=True):
    bm = tubo_in(bmesh.new(), pts, r, giri, chiudi); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm
def fitto(pts, passo=0.004):
    pts = np.asarray(pts, float); Ls = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    s = np.linspace(0, Ls[-1], max(2, int(Ls[-1] / passo) + 1)); return np.c_[[np.interp(s, Ls, pts[:, i]) for i in range(3)]].T
def griglia_pts(P):
    bm = bmesh.new(); ni, nj = P.shape[:2]
    V = [[bm.verts.new(tuple(map(float, P[i, j]))) for j in range(nj)] for i in range(ni)]
    for i in range(ni - 1):
        for j in range(nj - 1): bm.faces.new((V[i][j], V[i + 1][j], V[i + 1][j + 1], V[i][j + 1]))
    bm.normal_update(); return bm
def su(bm):
    if next(iter(bm.faces)).normal[2] < 0:
        for f in bm.faces: f.normal_flip()
    return bm
def scatola(x0, x1, y0, y1, z0, z1): return prisma([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1)
def unisci_bm(lista):
    out = bmesh.new()
    for b in lista:
        me = bpy.data.meshes.new("_t"); b.to_mesh(me); b.free(); out.from_mesh(me); bpy.data.meshes.remove(me)
    return out
def ogg(nome, bm, vox, colore, posa=None, extra=None, foglio=None, materia="oggetto"):
    pezzo(nome, bm, vox, 2, smusso=0.0, spigoli=0.0, materia=materia, colore=colore, posa=posa, extra=extra, foglio=foglio)
def legno_(nome, bm, vox=0.003, asse=2, posa=None, extra=None, smusso=0.002):
    pezzo(nome, bm, vox, asse, smusso=smusso, spigoli=0.001, posa=posa, extra=extra)

def dentro(poly, X, Z):
    """Punti (X, Z) dentro il contorno chiuso poly (n, 2): conteggio dei raggi."""
    x, z = poly[:, 0], poly[:, 1]; x2, z2 = np.roll(x, -1), np.roll(z, -1); ins = np.zeros(X.shape, bool)
    for a, b, c, d in zip(x, z, x2, z2):
        if b == d: continue
        cond = ((b > Z) != (d > Z)); xi = a + (Z - b) * (c - a) / (d - b); ins ^= cond & (X < xi)
    return ins

def lamina(poly, t_max, rampa, costola=None, cella=0.0009, tacche=0.0, seme=0, fori=()):
    """Ferro piano dal contorno (x, z): spessore che cresce dal filo (t ~ 0,4 mm) fino a t_max entro «rampa» dal bordo;
    costola = funzione (X, Z) -> spessore in più (nervatura). Torna bmesh chiusa (faccia di sopra, sotto e fianchi)."""
    poly = np.asarray(poly, float); x0, z0 = poly.min(0) - 2 * cella; x1, z1 = poly.max(0) + 2 * cella
    xs = np.arange(x0, x1, cella); zs = np.arange(z0, z1, cella); X, Z = np.meshgrid(xs, zs, indexing="ij")
    M = dentro(poly, X, Z)
    for (fx, fz, fr) in fori: M &= ~((X - fx) ** 2 + (Z - fz) ** 2 < fr ** 2)       # trafori della scure
    if tacche:        # tacche del filo usato: piccoli morsi sul bordo affilato
        rg = np.random.default_rng(seme); d0 = distance_transform_edt(M) * cella
        for _ in range(int(6 + 10 * tacche)):
            I = np.argwhere((d0 > 0) & (d0 < cella * 1.5));
            if not len(I): break
            i, j = I[rg.integers(len(I))]; r = rg.uniform(0.0015, 0.004)
            M &= ~((X - X[i, j]) ** 2 + (Z - Z[i, j]) ** 2 < r ** 2)
    d = distance_transform_edt(M) * cella
    T = 0.0004 + (t_max - 0.0004) * np.clip(d / rampa, 0, 1) ** 0.75
    if costola is not None: T = T + costola(X, Z) * np.clip(d / rampa, 0, 1)
    bm = bmesh.new(); ni, nj = X.shape; top = {}; bot = {}
    for i in range(ni):
        for j in range(nj):
            if M[i, j]:
                top[(i, j)] = bm.verts.new((float(X[i, j]), float(T[i, j] / 2), float(Z[i, j])))
                bot[(i, j)] = bm.verts.new((float(X[i, j]), float(-T[i, j] / 2), float(Z[i, j])))
    for i in range(ni - 1):
        for j in range(nj - 1):
            q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            if all(M[a] for a in q):
                bm.faces.new([top[a] for a in q]); bm.faces.new([bot[a] for a in q[::-1]])
    # il bordo a gradini della griglia si porta sul contorno vero: il filo resta una linea pulita
    seg_a = poly; seg_b = np.roll(poly, -1, 0); dd = seg_b - seg_a; ll = (dd ** 2).sum(1) + 1e-12
    for (i, j), vt in top.items():
        if i in (0, ni - 1) or j in (0, nj - 1) or not (M[i - 1, j] and M[i + 1, j] and M[i, j - 1] and M[i, j + 1]):
            p = np.array([X[i, j], Z[i, j]]); t = np.clip(((p - seg_a) * dd).sum(1) / ll, 0, 1); q = seg_a + dd * t[:, None]
            k = np.argmin(((q - p) ** 2).sum(1))
            for (fx, fz, fr) in fori:          # bordo di un foro: sul cerchio
                dv_ = p - np.array([fx, fz]); r_ = np.linalg.norm(dv_)
                if abs(r_ - fr) < 2.5 * cella and abs(r_ - fr) < np.sqrt(((q[k] - p) ** 2).sum()): q[k] = np.array([fx, fz]) + dv_ / (r_ + 1e-9) * fr
            if ((q[k] - p) ** 2).sum() < (2.5 * cella) ** 2:
                vt.co.x, vt.co.z = float(q[k, 0]), float(q[k, 1]); vb = bot[(i, j)]; vb.co.x, vb.co.z = vt.co.x, vt.co.z
    bm.edges.ensure_lookup_table()
    ritop = {v: k for k, v in top.items()}
    for e in list(bm.edges):
        if len(e.link_faces) == 1 and e.verts[0] in ritop and e.verts[1] in ritop:
            a, b = ritop[e.verts[0]], ritop[e.verts[1]]
            try: bm.faces.new((top[a], bot[a], bot[b], top[b]))
            except ValueError: pass
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm

def arco(cx, cz, r, a0, a1, n=24):
    a = np.linspace(a0, a1, n); return np.c_[cx + r * np.cos(a), cz + r * np.sin(a)]

# ---------------------------------------------------------------- misure
LT = R.misura("lunga_" + TIPO); HT = R.misura("testa_" + TIPO); RA = R.misura("raggio_asta"); LB = R.misura("lunga_bandelle")
R_C = RA + 0.0035                       # raggio del cannone sull'asta
CAN = {"lancia_semplice": 0.11, "spiedo": 0.13, "partigiana": 0.12, "alabarda": 0.1, "roncone_o_falcione": 0.11, "picca": 0.09, "forcone_o_falce_inastata": 0.1}[TIPO]
CAN = min(CAN, HT * 0.4)
ZC = LT - HT                            # quota del piede del cannone (fine dell'asta coperta)
rgf = np.random.default_rng(int(RR.integers(1, 10 ** 9)))
difetto("arma", f"{TIPO.replace('_', ' ')} lunga {LT:.2f} m, ferro {HT:.2f} m", "tipo e misure dalla scheda delle variabili (Met)")

# ---------------------------------------------------------------- contorni dei ferri (x, z dal piede del ferro: z = 0 fine del cannone)
def foglia(L, W, base=0.0, punta=0.65, gola=0.012, z0=0.0):
    """Lama a foglia (lancia, picca, spiedo): mezza larghezza che sale dalla gola, il massimo a un terzo, la punta tesa."""
    z = np.linspace(0, 1, 60); w = W / 2 * np.sin(np.pi * np.clip(z, 0, 1) ** punta) ** 0.9
    w = np.maximum(w, gola * (1 - z) ** 2); w[-1] = 0.0
    zz = z0 + base + z * L
    return np.r_[np.c_[w, zz], np.c_[-w[::-1], zz[::-1]]]

def ferro_testa():
    """Torna (lista di (contorno, t_max, rampa, costola)), punti di innesto, z della cima."""
    H = HT - CAN; parti = []
    rib = lambda h, w: (lambda X, Z: h * np.exp(-(X / w) ** 2))
    if TIPO in ("lancia_semplice", "picca"):
        W = (0.045 if TIPO == "lancia_semplice" else 0.03) * rgf.uniform(0.85, 1.15)
        parti.append((foglia(H, W, punta=rgf.uniform(0.5, 0.75)), 0.004, 0.012, rib(0.003, W * 0.12)))
    elif TIPO == "spiedo":
        W = 0.07 * rgf.uniform(0.85, 1.15); parti.append((foglia(H * 0.9, W, base=H * 0.1, punta=0.55), 0.0045, 0.016, rib(0.004, W * 0.1)))
        parti.append(("tubo", H * 0.1 + 0.01))
    elif TIPO == "partigiana":
        W = 0.06 * rgf.uniform(0.9, 1.1); Lb = H * 0.82
        z = np.linspace(0, 1, 50); w = W / 2 * (1 - z) ** 0.9; w[-1] = 0
        lama = np.r_[np.c_[w, H - Lb + z * Lb], np.c_[-w[::-1], (H - Lb + z * Lb)[::-1]]]
        parti.append((lama, 0.005, 0.014, rib(0.004, W * 0.12)))
        orecchie = []                    # le due alette ricurve alla base della lama
        for s in (1, -1):
            a = np.c_[s * np.r_[R_C * 0.8, 0.03, 0.055, 0.07, 0.072, 0.06, 0.04, R_C * 0.8], np.r_[H - Lb - 0.03, H - Lb - 0.03, H - Lb - 0.018, H - Lb + 0.01, H - Lb + 0.045, H - Lb + 0.02, H - Lb + 0.004, H - Lb + 0.004]]
            parti.append((a if s > 0 else a[::-1], 0.0045, 0.008, None))
        parti.append(("tubo", H - Lb + 0.01))
    elif TIPO == "alabarda":
        # sagoma svizzera del '400-'500 (Met 14.25.285, 04.3.79): cuspide a quattro facce, scure col filo appena convesso,
        # punta alta della scure, bordo basso incurvato verso il cannone, becco ricurvo dietro, spesso due o tre trafori
        Hs = H * rgf.uniform(0.38, 0.5); zs = H - Hs; Ws = 0.024 * rgf.uniform(0.85, 1.2)
        parti.append((foglia(Hs + 0.03, Ws, z0=zs - 0.03, punta=0.45), 0.007, 0.009, rib(0.004, 0.0035)))
        Ax = 0.15 * rgf.uniform(0.85, 1.15); az1 = zs + 0.005; az0 = max(0.02, zs - rgf.uniform(0.15, 0.2)); bul = rgf.uniform(-0.012, 0.025)
        u = np.linspace(0, 1, 30); xf = Ax - 0.012 * u + bul * np.sin(np.pi * u); zf = az1 + 0.035 - u * (az1 + 0.035 - (az0 - 0.035))
        lb = np.array([[Ax * 0.62, az0 - 0.012], [Ax * 0.35, az0 + 0.005], [Ax * 0.16, az0 + 0.022], [R_C * 0.6, az0 + 0.03]])
        scure = np.r_[[[R_C * 0.6, az1], [Ax * 0.4, az1 + 0.008], [Ax * 0.8, az1 + 0.022]], np.c_[xf, zf], lb]
        fori = []; STEMMA_C[:] = [Ax * 0.5, (az0 + az1) / 2]
        if rgf.random() < 0.6 and ORN != "stemma_inciso":
            cz_ = (az0 + az1) / 2; cx_ = Ax * 0.5; rr_ = 0.0055
            fori = [(cx_, cz_ + 0.012, rr_), (cx_ - 0.011, cz_ - 0.007, rr_), (cx_ + 0.011, cz_ - 0.007, rr_)] if rgf.random() < 0.6 else [(cx_ - 0.018, cz_, 0.008), (cx_ + 0.018, cz_, 0.008)]
        parti.append((scure, 0.0055, 0.024, None, fori))
        Bx = 0.1 * rgf.uniform(0.8, 1.25); bz = (az0 + az1) / 2 + rgf.uniform(-0.01, 0.02)
        becco = np.array([[-R_C * 0.6, bz + 0.024], [-0.04, bz + 0.014], [-Bx * 0.7, bz - 0.004], [-Bx, bz - 0.04], [-Bx * 0.68, bz - 0.02], [-0.035, bz - 0.014], [-R_C * 0.6, bz - 0.02]])
        parti.append((becco, 0.008, 0.012, rib(0.002, 0.004)))
        parti.append(("tubo", zs + 0.01))
    elif TIPO == "roncone_o_falcione":
        # roncone italiano del '500 (Met 14.25.351): lama a un filo che in cima si piega in avanti in un rostro a uncino,
        # cuspide dritta sopra, sperone dietro; il filo corre sul davanti e dentro l'uncino
        W = 0.08 * rgf.uniform(0.88, 1.15); z0l = H * 0.12; zh = H * rgf.uniform(0.68, 0.76)
        fronte = np.array([[R_C * 0.6, z0l], [W * 0.55, z0l + 0.04], [W * 0.9, H * 0.35], [W, zh - 0.08], [W * 1.02, zh - 0.03]])
        unc = np.array([[W * 1.2, zh - 0.005], [W * 1.45, zh - 0.02], [W * 1.62, zh - 0.06], [W * 1.55, zh - 0.025], [W * 1.42, zh + 0.012],
                        [W * 1.15, zh + 0.035], [W * 0.7, zh + 0.045], [0.012, zh + 0.05]])
        punta = np.array([[0.007, H * 0.93], [0.0, H], [-0.007, H * 0.93], [-0.01, zh + 0.04]])
        dietro = np.array([[-R_C * 0.6, zh], [-R_C * 0.6, z0l + 0.02]])
        parti.append((np.r_[fronte, unc, punta, dietro], 0.006, 0.02, rib(0.003, 0.006)))
        sz = H * rgf.uniform(0.4, 0.52)
        sp = np.array([[-R_C * 0.6, sz - 0.025], [-0.05, sz - 0.01], [-0.085, sz + 0.02], [-0.045, sz + 0.012], [-R_C * 0.6, sz + 0.02]])
        parti.append((sp, 0.007, 0.01, None))
        parti.append(("tubo", z0l + 0.03))
    else:   # forcone o falce inastata
        if rgf.random() < 0.5:
            parti.append(("forcone", int(rgf.integers(2, 5)), H, None))
        else:
            Wl = 0.06; zf = np.linspace(0.04, H, 40); curva = 0.03 * np.sin(np.pi * (zf / H) * 0.9)
            filo = np.c_[Wl * (1 - (zf / H) ** 2.5) * 0.9 + curva, zf]; dorso = np.c_[-0.004 + curva * 0.6, zf][::-1]
            parti.append((np.r_[[[R_C * 0.5, 0.0]], filo, dorso, [[-R_C * 0.5, 0.0]]], 0.004, 0.018, rib(0.002, 0.008)))
            parti.append(("tubo", 0.06))
    return parti

# ---------------------------------------------------------------- l'arma intera, nelle sue coordinate (z = 0 al piede)
def colore_ferro(P, N, c, lama=True, zb=0.0, zt=1.0, tz=0.0):
    """P nelle coordinate dell'arma (la superficie si dipinge prima della posa): y = spessore della lamina, z lungo l'asta."""
    base = COL_F
    c = mescola(c, np.ones(len(P)), base, 1.0)
    c = mescola(c, smooth(0.45, 0.8, rumore(P, 70, 3, 11)), base * 0.8, 0.22)                        # martellatura fine
    c = mescola(c, smooth(0.5, 0.8, rumore(P * [1, 1, 0.3], 25, 3, 14)), base * 1.18, 0.35)           # lucidato a strisce lungo il ferro
    if TESTA == "ferro_grezzo": c = mescola(c, smooth(0.6, 0.85, rumore(P, 40, 3, 12)), TIN["scaglia_di_forgia"], 0.3)
    if lama:
        filo = (np.abs(P[:, 1]) < 0.0013) & (np.abs(P[:, 0]) > R_C - 0.002)                          # la fascia affilata, chiara
        c = mixv(c, filo, TIN["acciaio_chiaro"], 0.55 if TESTA != "acciaio_brunito" else 0.4)
    else: filo = np.zeros(len(P), bool)
    if TESTA == "inciso_e_dorato" and lama:
        faccia = (np.abs(N[:, 1]) > 0.6) & ~filo; z = P[:, 2]; x = P[:, 0]
        z1 = max(zb + 0.07, tz)
        fascia = faccia & (z > zb) & (z < zb + 0.07) & (np.abs(x) > R_C - 0.003)                     # fascia incisa alla base del ferro
        pann = faccia & (np.abs(x) < 0.007) & (z > z1) & (z < z1 + (zt - z1) * 0.55)                 # pannello lungo la costola
        fondo = fascia | pann
        rabesco = np.sin(x * 120 + 4 * np.sin(z * 90)) * np.sin(z * 130 + 4 * np.sin(x * 80)) > 0.4
        orli = (fascia & ((np.abs(z - zb) < 0.002) | (np.abs(z - zb - 0.07) < 0.002))) | (faccia & (np.abs(np.abs(x) - 0.007) < 0.0012) & (z > z1) & (z < z1 + (zt - z1) * 0.55))
        c = mixv(c, fondo, TIN["acciaio_brunito"], 0.85); c = mixv(c, (fondo & rabesco) | orli, TIN["oro_dorato"], 0.95)
    if RUGG:
        pit = smooth(0.55, 0.9, rumore(P, 140, 3, 13)) * smooth(0.3, 0.7, rumore(P, 12, 3, 15))      # puntinatura raccolta a chiazze
        c = mescola(c, pit * (1 - 0.8 * filo), FER["ruggine"] * 0.7, 0.75 * RUGG)
    return c

STEMMA_C = [0.07, 0.15]          # centro dello stemma sul ferro (x, z dal piede del ferro): lo fissa la sagoma
def colore_stemma(P, N, c, zb=0.0, zt=1.0):
    """Stemma inciso e dorato sulla scure: scudo a mandorla con una banda, le linee incise scure e l'oro."""
    c = colore_ferro(P, N, c, True, zb, zt); x, z = P[:, 0] - STEMMA_C[0], P[:, 2] - zb - STEMMA_C[1] - 0.008
    scudo = (np.abs(x) < 0.03 * np.clip(1 - np.maximum(0, -z) / 0.04, 0, 1) ** 0.5) & (z < 0.025) & (z > -0.04) & (np.abs(N[:, 1]) > 0.6)
    bordo = scudo & ~((np.abs(x) < 0.025 * np.clip(1 - np.maximum(0, -z) / 0.036, 0, 1) ** 0.5) & (z < 0.02) & (z > -0.035))
    banda = scudo & (np.abs(z - x * 0.8) < 0.007)
    c = mixv(c, scudo, TIN["acciaio_brunito"], 0.7); c = mixv(c, bordo | banda, TIN["oro_dorato"], 0.95)
    return c

def arma(prefisso, posa, lungo=None, alto=None):
    """Costruisce asta, ferro, innesto, puntale e ornamenti con la posa data. Torna i nomi delle parti e la posa."""
    L_ = lungo or LT; H_ = alto or HT; zc = L_ - H_; nomi = {}
    # asta
    lati = 8 if ASTA == "ottagonale" else 14; z_a1 = zc + CAN - 0.01
    prof = [(0.0, RA * 0.97), (0.02, RA), (z_a1, RA * 0.96)]
    na = prefisso + "asta"
    def col_asta(P, N, c, zc=zc):
        if UNTO: c = mescola(c, smooth(0.25, 0.0, np.abs(P[:, 2] - zc * 0.55) / 0.35), TIN["unto_della_mano"], 0.55 * UNTO)
        return c
    legno_(na, tornio(prof, lati=lati), 0.0022, posa=posa, extra=col_asta, smusso=0.0012 if lati == 8 else 0.0); nomi["asta"] = na
    if ASTA == "rivestita_di_velluto_e_chiodi":
        z0v, z1v = zc - 0.7, zc - 0.02
        ogg(prefisso + "velluto", tornio([(z0v, RA + 0.0012), (z1v, RA + 0.0012)], lati=24), 0.0012, TIN["velluto_cremisi"], posa=posa, materia="tessuto",
            extra=lambda P, N, c: mescola(c, np.ones(len(P)), TIN["velluto_cremisi"], 1.0) * (0.8 + 0.3 * rumore(P, 300, 1, 21)[:, None])); unisci(prefisso + "velluto", na)
        chi = []
        for k in range(int((z1v - z0v) / 0.035)):
            for j in range(4):
                a = j * math.pi / 2 + k * math.pi / 4; zz = z0v + 0.02 + k * 0.035
                b = tornio([(0.0, 0.0028), (0.0016, 0.0024), (0.0026, 0.0008)], lati=10)
                M = rot("z", a) @ rot("y", math.pi / 2)
                for v in b.verts: p = M @ np.array(v.co[:]); v.co = (p[0] + (RA + 0.0006) * math.cos(a), p[1] + (RA + 0.0006) * math.sin(a), p[2] + zz)
                chi.append(b)
        ogg(prefisso + "chiodi_asta", unisci_bm(chi), 0.0006, TIN["oro_dorato"], posa=posa, materia="metallo"); unisci(prefisso + "chiodi_asta", prefisso + "velluto")
    # cannone
    nc = prefisso + "cannone"
    ogg(nc, tornio([(zc - 0.002, R_C + 0.0012), (zc + 0.008, R_C + 0.0015), (zc + 0.012, R_C), (zc + CAN, R_C - 0.0035)], lati=18), 0.0009, COL_F,
        posa=posa, extra=lambda P, N, c: colore_ferro(P, N, c, lama=False), materia="metallo"); unisci(nc, na); nomi["cannone"] = nc
    if INN == "a_cannone_con_bandelle":
        nb = []
        for s in (1, -1):
            z0b = zc - LB; bmb = scatola(-0.006, 0.006, s * RA - 0.0008 if s > 0 else -RA - 0.0012, s * RA + 0.0012 if s > 0 else -RA + 0.0008, z0b, zc + 0.01)
            for v in bmb.verts:          # punta della bandella che si stringe e segue l'asta
                t = (v.co.z - z0b) / LB; v.co.x *= 0.45 + 0.55 * min(1.0, t * 3)
            n_ = prefisso + f"bandella_{'a' if s > 0 else 'b'}"
            def colb(P, N, c, z0b=z0b):
                c = colore_ferro(P, N, c, lama=False); ch = (np.abs(((P[:, 2] - z0b) / 0.07) % 1 - 0.5) < 0.05) & (np.abs(P[:, 0]) < 0.0025)
                return mixv(c, ch, COL_F * 0.4, 0.9)                     # le teste dei chiodi
            ogg(n_, bmb, 0.0008, COL_F, posa=posa, extra=colb, materia="metallo"); unisci(n_, na); nb.append(n_)
    # ferro
    parti = ferro_testa(); bms = []; forcone = None; tz = zc + CAN
    for p in parti:
        if isinstance(p[0], str) and p[0] == "tubo":       # il cannone prosegue lungo il ferro, rastremato, dentro le lame
            b = tornio([(-0.002, R_C - 0.0035), (p[1] * 0.6, R_C - 0.0055), (p[1], R_C - 0.0065), (p[1] + 0.012, 0.002)], lati=14)
            for v in b.verts: v.co.z += zc + CAN
            bms.append(b); tz = zc + CAN + p[1] + 0.012; continue
        if isinstance(p[0], str): forcone = p; continue
        poly, tm, rp, cs = p[:4]; b = lamina(poly, tm, rp, cs, tacche=TACCHE if rp >= 0.014 else 0.0, seme=int(rgf.integers(1, 999)), fori=p[4] if len(p) > 4 else ())
        for v in b.verts: v.co.z += zc + CAN
        bms.append(b)
    if forcone:
        _, nr, Hf, _ = forcone; xs = np.linspace(-0.05, 0.05, nr) if nr > 1 else [0.0]
        b = tornio([(-0.004, R_C - 0.0035), (0.03, 0.0075), (0.05, 0.0065)], lati=10)          # collo forgiato
        for v in b.verts: v.co.z += zc + CAN
        bms.append(b)
        for x in xs:
            u = np.linspace(0, 1, 40); zt = 0.05 + u * (Hf - 0.05)
            xt = x * np.clip(np.sin(np.clip((zt - 0.04) / 0.1, 0, 1) * math.pi / 2), 0, 1)      # si aprono a ventaglio e poi salgono paralleli
            yt = 0.025 * np.clip((zt - Hf * 0.5) / (Hf * 0.5), 0, 1) ** 2                           # le punte piegano un poco in avanti
            pts = np.c_[xt, yt, zt]; pts = np.r_[[[0.0, 0.0, 0.03]], pts]
            r_ = np.r_[0.0055, 0.0055 - 0.0042 * u ** 1.4]; b = tubo(pts, r_, 6)
            for v in b.verts: v.co.z += zc + CAN
            bms.append(b)
    nf = prefisso + "ferro"
    cz = zc + CAN + (HT - CAN) * 0.3
    ogg(nf, unisci_bm(bms), 0.0008, COL_F, posa=posa, extra=(lambda P, N, c, zb=zc + CAN, zt=L_: colore_stemma(P, N, c, zb, zt)) if ORN == "stemma_inciso" else (lambda P, N, c, zb=zc + CAN, zt=L_, tz=tz: colore_ferro(P, N, c, True, zb, zt, tz)), materia="metallo",
        foglio=0.00001)     # la lamina è già un solido chiuso col filo sottile: la rifusione lo mangerebbe
    unisci(nf, nc); nomi["ferro"] = nf
    if PUNT:
        npu = prefisso + "puntale"
        ogg(npu, tornio([(-0.012, 0.0), (-0.004, RA * 0.75), (0.0, RA + 0.0015), (0.06, RA + 0.0012), (0.065, RA + 0.0006)], lati=16), 0.0009, COL_F, posa=posa, extra=lambda P, N, c: colore_ferro(P, N, c, lama=False), materia="metallo")
        unisci(npu, na); nomi["puntale"] = npu
    if ORN == "nappa":
        nn = prefisso + "nappa"; zn = zc - 0.005; col = TIN["nappa_rossa"] if rgf.random() < 0.6 else TIN["nappa_gialla"]
        bl = [tubo(np.c_[(RA + 0.0025) * np.cos(np.linspace(0, 2 * math.pi, 30)), (RA + 0.0025) * np.sin(np.linspace(0, 2 * math.pi, 30)), np.full(30, zn)], 0.0025, 6)]
        for k in range(16):
            a = 2 * math.pi * k / 16 + rgf.uniform(-0.1, 0.1); r0 = RA + 0.004
            pts = fitto([(r0 * math.cos(a), r0 * math.sin(a), zn), ((r0 + 0.01) * math.cos(a), (r0 + 0.01) * math.sin(a), zn - 0.04), ((r0 + 0.012) * math.cos(a), (r0 + 0.012) * math.sin(a), zn - 0.1 - rgf.uniform(0, 0.02))], 0.004)
            bl.append(tubo(pts, 0.0016, 5))
        ogg(nn, unisci_bm(bl), 0.0012, col, posa=posa, materia="tessuto", extra=lambda P, N, c, col=col: mescola(c, np.ones(len(P)), col, 1.0) * (0.8 + 0.35 * rumore(P, 200, 1, 22)[:, None])); unisci(nn, na)
    return nomi

# ---------------------------------------------------------------- posizione nella scena
IMPR_P, IMPR_M = [], []
def impronta_pav(nome, cx, cy, rx, ry, *parti):
    IMPR_P.append((nome, cx - rx, cx + rx, cy - ry, cy + ry)); unisci(nome, "pavimento")
    for p in parti: unisci(p, nome)
def impronta_muro(nome, cx, cz, rx, rz, *parti):
    IMPR_M.append((nome, cx - rx, cx + rx, cz - rz, cz + rz)); unisci(nome, "muro")
    for p in parti: unisci(p, nome)
MURO = POS in ("appoggiata_al_muro", "rastrelliera") or USO == "porta_o_ponte"; YW = 0.45

def vertici(nomi):
    """Vertici locali (prima della posa) delle parti già fatte, con il nome della parte di ciascuno."""
    P, Q = [], []
    for n_ in nomi:
        o = bpy.data.objects.get(n_)
        if o is None: continue
        V = np.array([v.co[:] for v in o.data.vertices]); P.append(V); Q += [n_] * len(V)
    return np.concatenate(P), np.array(Q)
class Posa:
    """Posa che si fissa dopo aver costruito l'arma: M e t si calcolano dai vertici veri (contatti esatti col muro e col suolo)."""
    def __init__(self, M): self.M = M; self.t = np.zeros(3)
    def __call__(self, P): return P @ self.M.T + self.t
def parti_di(n): return [v for k, v in n.items() if k in ("asta", "cannone", "ferro", "puntale")]

USO_PORTA = USO == "porta_o_ponte"
if POS == "appoggiata_al_muro":
    # il piano del ferro quasi parallelo al muro (come si appoggia davvero un'alabarda), la lama a destra o a sinistra;
    # il punto più alto dell'arma tocca il muro, il piede sta a terra
    rzf = float(RR.uniform(-0.25, 0.25)) + (math.pi if RR.random() < 0.5 else 0.0); a = float(RR.uniform(0.09, 0.17))
    pm = Posa(rot("x", -a) @ rot("z", rzf)); n = arma("", pm)
    V, chi = vertici(parti_di(n)); Q = V @ pm.M.T
    k = int(np.argmax(Q[:, 1])); pm.t = np.array([0.0, YW - 0.0004 - Q[k, 1], -Q[:, 2].min() + 0.0004])
    cm = Q[k] + pm.t; kp = int(np.argmin(Q[:, 2])); cp = Q[kp] + pm.t
    impronta_muro("impronta_muro", cm[0], cm[2], 0.03, 0.03, chi[k])
    impronta_pav("impronta_piede", cp[0], cp[1], 0.03, 0.03, chi[kp])
    difetto("posizione", f"appoggiata al muro inclinata di {math.degrees(a):.0f}°, la punta contro il muro e il piede a terra", "posizione della scheda delle variabili")
elif POS == "a_terra":
    a_z = float(RR.uniform(-0.3, 0.3))
    M0 = rot("z", a_z) @ rot("y", math.pi / 2) @ rot("z", math.pi / 2)    # coricata col piano del ferro orizzontale
    pm = Posa(M0); n = arma("", pm)
    V, chi = vertici(parti_di(n)); Q = V @ M0.T
    # poggia su due punti: il più basso della metà del ferro e il più basso della metà del piede; si inclina per toccarli entrambi
    ax = np.array([math.cos(a_z), math.sin(a_z), 0.0]); s_ = Q @ ax; testa = s_ > s_.mean()
    k1 = np.where(testa)[0][np.argmin(Q[testa, 2])]; k0 = np.where(~testa)[0][np.argmin(Q[~testa, 2])]
    b = math.atan2(Q[k1, 2] - Q[k0, 2], s_[k1] - s_[k0])
    perp = np.array([-math.sin(a_z), math.cos(a_z), 0.0]); c_, sn = math.cos(b), math.sin(b)
    K = np.array([[0, -perp[2], perp[1]], [perp[2], 0, -perp[0]], [-perp[1], perp[0], 0]]); Rb = np.eye(3) + sn * K + (1 - c_) * K @ K
    pm.M = Rb @ M0; Q = V @ pm.M.T; pm.t = np.array([0, 0, -min(Q[k0, 2], Q[k1, 2]) - 0.0004])
    for nome_i, kk in (("impronta_testa", k1), ("impronta_piede", k0)):
        c0 = Q[kk] + pm.t; impronta_pav(nome_i, c0[0], c0[1], 0.03, 0.03, chi[kk])
    difetto("posizione", "posata a terra col ferro piatto, appoggiata sul ferro (o sul cannone) e sul piede", "posizione della scheda delle variabili")
else:   # rastrelliera a muro: due stanghe e le armi della guardia in fila, dritte, la lama verso chi guarda
    nr = int(RR.integers(3, 6)); passo = 0.2; Lr = nr * passo + 0.2
    serie = LUSSO >= 0.55                        # coerenza: a corte la serie è uguale, al villaggio mista
    mista = ["lancia_semplice", "alabarda", "roncone_o_falcione", "spiedo", "forcone_o_falce_inastata"]
    tipi = [TIPO] + [TIPO if serie else mista[int(RR.integers(0, len(mista)))] for _ in range(nr - 1)]
    zs = (1.25, 0.32); yb_r = YW - 0.07; ALTO_R = 0.0
    for k, zr in enumerate(zs):
        nm = f"stanga_{k + 1}"; legno_(nm, scatola(-Lr / 2, Lr / 2, yb_r - 0.035, YW, zr - 0.035, zr + 0.035), 0.003, asse=0)
        for s in (-1, 1):
            im = "impronta_stanga_%d_%s" % (k + 1, "a" if s < 0 else "b"); impronta_muro(im, s * (Lr / 2 - 0.06), zr, 0.05, 0.04); unisci(nm, im)
    MIS = {"lancia_semplice": (2.2, 0.3), "alabarda": (2.35, 0.55), "roncone_o_falcione": (2.5, 0.8), "spiedo": (2.1, 0.44), "forcone_o_falce_inastata": (1.9, 0.45), "picca": (4.2, 0.22), "partigiana": (2.4, 0.55)}
    salva = (TIPO, LT, HT, CAN)
    for j in range(nr):
        x = -(nr - 1) / 2 * passo + j * passo; t_ = tipi[j]
        if j > 0:      # le armi accanto: stesse regole, misure dalla moda del loro tipo con un poco di scarto
            TIPO = t_; LT = MIS[t_][0] * float(RR.uniform(0.95, 1.05)); HT = MIS[t_][1] * float(RR.uniform(0.92, 1.08))
            CAN = min({"lancia_semplice": 0.11, "spiedo": 0.13, "partigiana": 0.12, "alabarda": 0.1, "roncone_o_falcione": 0.11, "picca": 0.09, "forcone_o_falce_inastata": 0.1}[t_], HT * 0.4)
        pm = Posa(rot("z", -math.pi / 2 + float(RR.uniform(-0.15, 0.15)))); pre = "" if j == 0 else f"arma_{j + 1}_"
        n = arma(pre, pm); V, chi = vertici(parti_di(n)); Q = V @ pm.M.T
        asta_ = chi == n["asta"]; ya = Q[asta_, 1].max()
        pm.t = np.array([x, yb_r - 0.035 - 0.0004 - ya, -Q[:, 2].min() + 0.0004])
        for k, zr in enumerate(zs):
            if LT - HT > zr + 0.04: unisci(n["asta"], f"stanga_{k + 1}")
        kp = int(np.argmin(Q[:, 2])); cp = Q[kp] + pm.t; impronta_pav(f"impronta_piede_{j + 1}", cp[0], cp[1], 0.03, 0.03, chi[kp])
        ALTO_R = max(ALTO_R, LT)
        TIPO, LT, HT, CAN = salva
    difetto("posizione", f"rastrelliera a muro con {nr} armi della guardia ({'serie uguale' if serie else 'miste, come nelle guardie di villaggio'})", "posizione e coerenza della scheda delle variabili")
if USO_PORTA and MURO:
    # stipite di legno della porta accanto: l'arma della guardia sta vicino al passaggio
    xs_ = -0.55; bmj = scatola(xs_ - 0.22, xs_, YW - 0.06, YW + 0.05, 0.0, 2.1)
    legno_("stipite", bmj, 0.004, smusso=0.006)
    impronta_pav("impronta_stipite", xs_ - 0.11, YW - 0.005, 0.12, 0.06, "stipite"); unisci("stipite", "impronta_stipite")

# ---------------------------------------------------------------- pavimento (e muro) come fogli radi con impronte fitte
def colore_pav(P, N, c):
    c = mescola(c, np.ones(len(P)), TER_B[0], 0.9); c = mescola(c, smooth(0.3, 0.8, rumore(P * [1, 1, 0], 3, 4, 99)), TER_B[2], 0.5)
    return mescola(c, smooth(0.65, 0.85, rumore(P * [1, 1, 0], 22, 3, 100)), TIN["paglia"], 0.3)
xs = [a for r in IMPR_P for a in (r[1], r[2])] or [-0.5, 0.5]; ys = [a for r in IMPR_P for a in (r[3], r[4])] or [-0.5, 0.5]
x0, x1 = min(xs) - 0.5, max(xs) + 0.5; y0, y1 = min(ys) - 0.5, max(ys) + 0.5
if POS == "a_terra": x0, x1 = min(x0, -LT / 2 - 0.3), max(x1, LT / 2 + 0.3)
if MURO: y1 = YW
passo_g = 0.04; xs_g = np.r_[np.arange(x0, x1 - 1e-6, passo_g), x1]; ys_g = np.r_[np.arange(y0, y1 - 1e-6, passo_g), y1]
X_, Y_ = np.meshgrid(xs_g, ys_g, indexing="ij"); bm = su(griglia_pts(np.stack([X_, Y_, np.full_like(X_, -0.012)], -1)))   # lo spessore va verso l'alto: la faccia di sopra resta a z = 0
ogg("pavimento", bm, 0.004, TER_B[0], foglio=0.012, extra=colore_pav)
for nome, a0, a1, b0, b1 in IMPR_P:
    xs_ = np.arange(a0, a1 + 1e-6, 0.0034); ys_ = np.arange(b0, b1 + 1e-6, 0.0034); X_, Y_ = np.meshgrid(xs_, ys_, indexing="ij")
    ogg(nome, su(griglia_pts(np.stack([X_, Y_, np.full_like(X_, 0.0008)], -1))), 0.004, TER_B[0], foglio=0.0006, extra=colore_pav)
if MURO:
    hw = max(2.6, LT + 0.3) if POS != "rastrelliera" else max(2.6, ALTO_R + 0.2); zs_g = np.r_[np.arange(0.0, hw, passo_g), hw]; X_, Z_ = np.meshgrid(xs_g, zs_g, indexing="ij")
    bm = griglia_pts(np.stack([X_, np.full_like(X_, YW + 0.012), Z_], -1))      # lo spessore va verso la stanza: la faccia resta a y = YW
    if next(iter(bm.faces)).normal[1] > 0:
        for f in bm.faces: f.normal_flip()
    def colm(P, N, c):
        c = mescola(c, np.ones(len(P)), TIN["intonaco"], 0.95); c = mescola(c, smooth(0.45, 0.75, rumore(P, 3, 4, 104)), TIN["intonaco_scuro"], 0.4)
        return mescola(c, smooth(0.3, 0.0, P[:, 2]) * 0.6, TIN["fango"], 0.6)
    ogg("muro", bm, 0.004, TIN["intonaco"], foglio=0.012, extra=colm); unisci("muro", "pavimento")
    for nome, a0, a1, z0, z1 in IMPR_M:
        xs_ = np.arange(a0, a1 + 1e-6, 0.0034); zs_ = np.arange(z0, z1 + 1e-6, 0.0034); X_, Z_ = np.meshgrid(xs_, zs_, indexing="ij")
        bm = griglia_pts(np.stack([X_, np.full_like(X_, YW - 0.0008), Z_], -1))
        if next(iter(bm.faces)).normal[1] > 0:
            for f in bm.faces: f.normal_flip()
        ogg(nome, bm, 0.004, TIN["intonaco"], foglio=0.0006, extra=colm)
