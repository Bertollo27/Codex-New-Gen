# Forma della macrocategoria LETTO (dove si dorme: paglia a terra, pagliericcio, cassa letto, letto a telaio, carriola,
# letto chiuso ad armadio, baldacchino, lettuccio da giorno). Struttura minima: un piano su cui si dorme e ciò che ci sta sopra.
# Tutto il resto viene dalla scheda delle variabili (ricerca-reale/schede-variabili/letto.json, mappata in regole/letto.json):
# famiglia, posti, testata, fondo, biancheria, cortine, tessuti, posizione, vicini, legno. Colori dalle schede dei materiali.
# La esegue l'anello «forma» della catena con R, CTX, SEME_P. Lungo X (testa a -X), largo Y, il lato da cui si sale è -Y.
# Coerenze della scheda: legno unico per testata, sponde e colonne; cortine complete solo col cielo; coltre, cortine e cielo
# dello stesso tessuto (TES); materasso di piuma solo su fondo a corde o ad assi. Asimmetria solo da uso e fattura (DIFETTI).
import bpy, bmesh, math, json, os
import numpy as np
from legno import *
import legno
from regole import CARTELLA_REGOLE

def _mat(nome):
    d = json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", nome + ".json"), encoding="utf-8"))
    return {k: lin(v) for k, v in d["colori"].items()}
FER = _mat("metallo-ferro_battuto"); TIN = _mat("tinte-contenuti_e_segni"); LINO = _mat("tessuto-lino-bianco")

FAM = R.scheda("famiglia") or "letto_a_telaio_con_testata"; POSTI = R.scheda("posti") or "due"; TEST = R.scheda("testata") or "nessuna"
FONDO = R.scheda("fondo") or "assi"; BIA = R.scheda("biancheria") or "materasso_di_lana_lenzuola"; CORT = R.scheda("cortine") or "nessuna"
TESS = R.scheda("tessuti") or "lana_grezza"; POS = R.scheda("posizione") or "camera_propria"; VIC = R.scheda("vicini") or "niente"
_var = R.registro.get("variabili", {})
def non_si_applica(g, perche):
    if g in _var: _var[g]["stato"] = f"non si applica: {perche}"
RR = R.caso("letto")

A_TERRA = FAM in ("paglia_a_terra", "pagliericcio_arrotolabile")
TELAIO = FAM in ("letto_a_telaio_con_testata", "letto_a_baldacchino", "letto_estraibile_carriola", "cassa_letto_a_tavole")
# coerenze che la scelta del master può aver scavalcato: si scrive nel registro, non si inventa
if A_TERRA:
    if FONDO != "a_terra": non_si_applica("fondo", "giaciglio a terra"); FONDO = "a_terra"
    if TEST != "nessuna": non_si_applica("testata", "giaciglio a terra, niente testata"); TEST = "nessuna"
    if CORT != "nessuna": non_si_applica("cortine", "niente che regga le cortine"); CORT = "nessuna"
else:
    if FONDO == "a_terra": non_si_applica("fondo", "il letto ha un piano: assi"); FONDO = "assi"
if FAM == "letto_chiuso_ad_armadio":
    if TEST != "nessuna": non_si_applica("testata", "la parete di fondo dell'armadio fa da testata"); TEST = "nessuna"
    if CORT in ("cortine_su_tre_lati", "cielo_e_cortine_complete"): non_si_applica("cortine", "l'armadio è chiuso: al più una tenda"); CORT = "una_tenda"
if FAM == "letto_estraibile_carriola":
    if TEST != "nessuna": non_si_applica("testata", "deve entrare sotto il letto grande"); TEST = "nessuna"
    if CORT != "nessuna": non_si_applica("cortine", "deve entrare sotto il letto grande"); CORT = "nessuna"
if FAM == "lettuccio_da_giorno":
    if CORT != "nessuna": non_si_applica("cortine", "letto da giorno"); CORT = "nessuna"
    if TEST in ("nessuna", "semplice"): non_si_applica("testata", "il lettuccio ha la sua spalliera a pannelli"); TEST = "pannellata_alta"
if FAM == "letto_a_baldacchino" and TEST == "nessuna": non_si_applica("testata", "il baldacchino ha sempre la testata"); TEST = "semplice"
if CORT == "cielo_e_cortine_complete" and FAM != "letto_a_baldacchino": non_si_applica("cortine", "cortine complete solo col cielo del baldacchino"); CORT = "cortine_su_tre_lati"
if BIA in ("materasso_di_piuma_lenzuola_capezzale", "coltre_ricamata") and A_TERRA:
    non_si_applica("biancheria", "materasso di piuma solo su fondo a corde o ad assi"); BIA = "materasso_di_lana_lenzuola"

# ---------------------------------------------------------------- misure
L = R.misura("lungo_carriola" if FAM == "letto_estraibile_carriola" else "lungo")
W = R.misura({"uno": "largo_uno", "due": "largo_due"}.get(POSTI, "largo_famiglia"))
if FAM == "lettuccio_da_giorno": W = R.misura("lettuccio_profondo")
HPI = 0.0 if A_TERRA else R.misura("alto_piano_" + FAM)
Z0 = R.misura("soppalco_alto") if POS == "soppalco" else 0.0                # piano su cui poggia il letto
ZR = Z0 + HPI                                                                # filo superiore delle sponde: ci poggia il materasso
G = R.misura("gamba"); SA = R.misura("sponda_alta"); SS = R.misura("sponda_spessa")
if FAM == "letto_estraibile_carriola": G *= 0.8; SA *= 0.8
if FAM == "letto_a_baldacchino": G = R.misura("colonna_baldacchino") * 1.25
if BIA == "paglia_e_coperta_di_lana": HM = R.misura("pagliericcio")
elif BIA == "materasso_di_lana_lenzuola": HM = R.misura("materasso_lana")
else: HM = R.misura("materasso_piuma")
if FAM == "lettuccio_da_giorno": HM *= 0.45
CAD = R.misura("caduta_coperta")
VOX = 0.005
M = {"famiglia": FAM, "lungo": round(L, 3), "largo": round(W, 3), "piano": round(HPI, 3), "materasso": round(HM, 3)}
difetto("letto", f"{FAM.replace('_', ' ')} {L:.2f}×{W:.2f} m, piano a {HPI:.2f} m, {POSTI.replace('_', ' ')} posti", "famiglia e posti dalla scheda delle variabili")

# ---------------------------------------------------------------- costruttori
def scatola(x0, x1, y0, y1, z0, z1): return prisma([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1)

def tavola_yz(cont, x0, x1):
    """Tavola dal contorno (y, z), spessa lungo X (testate, pediere, fianchi dell'armadio)."""
    bm = prisma(cont, x0, x1)
    for v in bm.verts: a, b, c = v.co; v.co = (c, a, b)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm

def tavola_xz(cont, y0, y1):
    """Tavola dal contorno (x, z), spessa lungo Y (sponde, fronti, spalliere)."""
    bm = prisma(cont, y0, y1)
    for v in bm.verts: a, b, c = v.co; v.co = (a, c, b)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm

def arco_sopra(a0, a1, zb, zt, freccia, n=24):
    """Contorno di una tavola con il bordo alto ad arco ribassato (a lungo la tavola, z in su)."""
    pts = [(a0, zb), (a1, zb)]
    for t in np.linspace(1, 0, n):
        a = a0 + (a1 - a0) * t; pts.append((a, zt + freccia * math.sin(math.pi * t)))
    return pts

def tubo(pts, r, giri=8):
    pts = np.asarray(pts, float); tg = np.gradient(pts, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None]
    bm = bmesh.new(); anelli = []
    for p, t in zip(pts, tg):
        a = np.cross(t, [0, 0, 1.0] if abs(t[2]) < 0.9 else [1.0, 0, 0]); a /= np.linalg.norm(a); b = np.cross(t, a)
        anelli.append([bm.verts.new(tuple(p + r * (math.cos(f) * a + math.sin(f) * b))) for f in np.linspace(0, 2 * math.pi, giri, endpoint=False)])
    for i in range(len(anelli) - 1):
        for j in range(giri): bm.faces.new((anelli[i][j], anelli[i][(j + 1) % giri], anelli[i + 1][(j + 1) % giri], anelli[i + 1][j]))
    bm.faces.new(anelli[0][::-1]); bm.faces.new(anelli[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm

def retta(a, b, passo=0.005):
    a = np.asarray(a, float); b = np.asarray(b, float); n = max(2, int(np.linalg.norm(b - a) / passo) + 1)
    return a[None] + (b - a)[None] * np.linspace(0, 1, n)[:, None]

def gira_y(xc, yc, zc):
    """Posa di un solido di rotazione costruito lungo Z: l'asse va lungo Y (permutazione ciclica, le normali restano giuste)."""
    return lambda P: np.c_[P[:, 1] + xc, P[:, 2] + yc, P[:, 0] + zc]

def lum(c): return (c * np.array([0.3, 0.59, 0.11])).sum(1, keepdims=True)
def retinta(col):
    """Porta il colore del tessuto della scheda (TES) su un altro colore tenendo pieghe e lucidi (lenzuola, traliccio, sacco)."""
    l0 = float((legno.TES["base"] * np.array([0.3, 0.59, 0.11])).sum())
    return lambda c: np.clip(lum(c) / max(l0, 1e-4) * np.asarray(col)[None, :], 0, 1)

# ---- materasso, cuscini, piumino: guscio imbottito chiuso sopra una base (anche curva), con trapunte o bozze
def imbottito(x0, x1, y0, y1, zbase, h, p=8, trapunta=0.0, passo_t=0.16, bozze=0.0, seme=0, testa_alta=0.0):
    def ret(a, b):
        q = np.arange(math.ceil(a / PASSO_D), math.floor(b / PASSO_D) + 1) * PASSO_D; q = q[(q > a + 0.002) & (q < b - 0.002)]
        return np.r_[a, q, b]
    xs = ret(x0, x1); ys = ret(y0, y1); nx, ny = len(xs), len(ys); X, Y = np.meshgrid(xs, ys, indexing="ij")
    def f_(X, Y):
        u = 2 * (X - (x0 + x1) / 2) / (x1 - x0); v = 2 * (Y - (y0 + y1) / 2) / (y1 - y0)
        return (np.clip(1 - np.abs(u) ** p, 0, 1) ** 0.25) * (np.clip(1 - np.abs(v) ** p, 0, 1) ** 0.25)
    zb = (lambda X, Y: zbase(X, Y)) if callable(zbase) else (lambda X, Y: np.full(np.shape(X), zbase))
    def ztop(X, Y):
        X = np.asarray(X, float); Y = np.asarray(Y, float)
        return zb(X, Y) + h * (0.5 + 0.5 * f_(X, Y)) + testa_alta * smooth(x0 + 0.25 * (x1 - x0), x0, X)
    Zt = ztop(X, Y); Zb = zb(X, Y)
    if trapunta:          # punti della trapuntatura: piccole fossette a quinconce
        for i, xq in enumerate(np.arange(x0 + passo_t / 2, x1, passo_t)):
            for yq in np.arange(y0 + passo_t / 2 + (i % 2) * passo_t / 2, y1, passo_t):
                Zt -= trapunta * np.exp(-((X - xq) ** 2 + (Y - yq) ** 2) / 0.0004)
    if bozze:             # imbottitura grossolana (paglia): bozze irregolari
        Q = np.c_[X.ravel(), Y.ravel(), np.zeros(X.size)]
        Zt += (bozze * rumore(Q, 5, 5, seme) + bozze * 0.4 * rumore(Q, 13, 4, seme + 1)).reshape(X.shape) * f_(X, Y) ** 0.5
    OST_PTS.append(np.c_[X.ravel(), Y.ravel(), Zt.ravel()]); OST_PTS.append(np.c_[X.ravel(), Y.ravel(), Zb.ravel()])
    bm = bmesh.new()
    T_ = [[bm.verts.new((float(X[i, j]), float(Y[i, j]), float(Zt[i, j]))) for j in range(ny)] for i in range(nx)]
    B_ = [[bm.verts.new((float(X[i, j]), float(Y[i, j]), float(Zb[i, j]))) for j in range(ny)] for i in range(nx)]
    piatto = not callable(zbase)
    for i in range(nx - 1):
        for j in range(ny - 1):
            bm.faces.new((T_[i][j], T_[i + 1][j], T_[i + 1][j + 1], T_[i][j + 1]))
            if not piatto: bm.faces.new((B_[i][j], B_[i][j + 1], B_[i + 1][j + 1], B_[i + 1][j]))
    giro = [(i, 0) for i in range(nx - 1)] + [(nx - 1, j) for j in range(ny - 1)] + [(i, ny - 1) for i in range(nx - 1, 0, -1)] + [(0, j) for j in range(ny - 1, 0, -1)]
    for k in range(len(giro)):
        a = giro[k]; b = giro[(k + 1) % len(giro)]
        bm.faces.new((B_[a[0]][a[1]], B_[b[0]][b[1]], T_[b[0]][b[1]], T_[a[0]][a[1]]))
    if piatto:
        bm.faces.new([B_[i][j] for i, j in giro][::-1])
        for v in [v for v in bm.verts if not v.link_faces]: bm.verts.remove(v)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm, ztop

# ---- ostacoli per appoggiare i vicini: scatole delle tavole e punti di tessuti e imbottiti
OST_BOX = []; OST_PTS = []
def contatto(asse, verso, a0, a1, z0, z1):
    """Quota dove un oggetto che arriva da fuori (asse «y» da -inf o «x» da +inf) tocca per primo il letto, nella finestra (a0-a1 sull'altro asse, z0-z1)."""
    o = 1 if asse == "y" else 0; k = 0 if asse == "y" else 1; best = []
    for b in OST_BOX:
        lo, hi = (b[0], b[1]) if k == 0 else (b[2], b[3])
        if hi > a0 and lo < a1 and b[5] > z0 and b[4] < z1: best.append(b[2] if asse == "y" else b[1])
    for P in OST_PTS:
        m = (P[:, k] > a0) & (P[:, k] < a1) & (P[:, 2] > z0) & (P[:, 2] < z1)
        if m.any(): best.append(P[m, o].min() if asse == "y" else P[m, o].max())
    if not best: return None
    return min(best) if asse == "y" else max(best)

def soffice(nome, bm, **kw):
    """Imbottiti (materassi, cuscini, piumini): la maglia è già fine e liscia, niente rifusione."""
    pezzo(nome, bm, 0.004, 0, smusso=0.0, spigoli=0.0, foglio=0.0004, **kw)

def filo(nome, bm, colore):
    """Corde, aste e staffe: tubi già fitti, niente rifusione."""
    pezzo(nome, bm, 0.002, 0, smusso=0.0, spigoli=0.0, materia="oggetto", colore=colore, foglio=0.0003)

# ---- drappo: tessuto steso su una superficie (ztop) che ricade dai lati scelti con pieghe; reticolo comune a tutti i drappi
PASSO_D = 0.008
def drappo(nome, x0, x1, y0, y1, ztop, cad, lati=("fronte", "retro", "piedi"), alza=0.0015, foglio=0.0018, colore=None, extra=None,
           grinze=0.002, irregolare=False, seme_d=0, rimbocca=True, unito=None, z_min=None, strato=0):
    rr = np.random.default_rng([SEME_P, 77])           # pieghe uguali per tutti gli strati: quello sopra resta fuori da quello sotto
    ex0 = cad if "testa" in lati else 0.0; ex1 = cad if "piedi" in lati else 0.0
    ey0 = cad if "fronte" in lati else 0.0; ey1 = cad if "retro" in lati else 0.0
    us = np.arange(math.ceil((x0 - ex0) / PASSO_D), math.floor((x1 + ex1) / PASSO_D) + 1) * PASSO_D
    vs_ = np.arange(math.ceil((y0 - ey0) / PASSO_D), math.floor((y1 + ey1) / PASSO_D) + 1) * PASSO_D
    U, V = np.meshgrid(us, vs_, indexing="ij")
    cx = np.clip(U, x0, x1); cy = np.clip(V, y0, y1); dx = U - cx; dy = V - cy; e = np.hypot(dx, dy)
    with np.errstate(invalid="ignore", divide="ignore"):
        nx_ = np.where(e > 0, dx / np.maximum(e, 1e-9), 0); ny_ = np.where(e > 0, dy / np.maximum(e, 1e-9), 0)
    s_ = cx * 1.0 + cy * 1.3
    lam = float(rr.uniform(0.08, 0.13)); fase = float(rr.uniform(0, 6.28))
    ampi = 0.011 * smooth(0.0, 0.15, e) * (0.7 + 0.3 * np.sin(s_ * 2.3 + fase))
    onda = ampi * (1 + np.sin(s_ * 2 * np.pi / lam + fase)); fuori = (0.012 + 0.005 * strato) * (1 - np.exp(-e / 0.012))
    X = np.where(e > 0, cx + nx_ * (fuori + onda), U); Y = np.where(e > 0, cy + ny_ * (fuori + onda), V)
    def grz(X_, Y_):     # grinze sempre in su: lo strato sopra le porta con sé (nuovo_top)
        Q = np.c_[np.ravel(X_), np.ravel(Y_), np.zeros(np.size(X_))]
        g = 0.5 + 0.5 * (0.67 * rumore(Q, 6, 5, SEME_P + seme_d) + 0.33 * rumore(Q, 17, 4, SEME_P + seme_d + 1))
        return (grinze * np.clip(g, 0, 1.2)).reshape(np.shape(X_))
    gr = grz(U, V)
    Z = ztop(cx, cy) + alza + gr * smooth(0.01, 0.0, e) - e * 0.98
    if rimbocca:          # i lati senza ricaduta si rimboccano: il bordo scende un poco
        for lato, d_ in (("testa", U - x0), ("piedi", x1 - U), ("fronte", V - y0), ("retro", y1 - V)):
            if lato not in lati: Z -= 0.008 * smooth(0.03, 0.0, d_)
    tieni = e <= cad
    if z_min is not None: tieni &= Z >= z_min
    if irregolare:        # pelli: bordo frastagliato
        Qb = np.c_[cx.ravel(), cy.ravel(), np.zeros(U.size)]
        tieni &= (e <= cad * (0.55 + 0.45 * (0.5 + 0.5 * rumore(Qb, 4, 4, SEME_P + 9))).reshape(U.shape))
        for lato, d_ in (("testa", U - x0), ("piedi", x1 - U), ("fronte", V - y0), ("retro", y1 - V)):
            if lato not in lati: tieni &= d_ > 0.06 * (0.5 + 0.5 * rumore(Qb, 7, 3, SEME_P + 11)).reshape(U.shape)
    OST_PTS.append(np.c_[X[tieni], Y[tieni], Z[tieni]])
    nu, nv = U.shape; bm = bmesh.new(); vv = {}
    def vert(i, j):
        if (i, j) not in vv: vv[(i, j)] = bm.verts.new((float(X[i, j]), float(Y[i, j]), float(Z[i, j])))
        return vv[(i, j)]
    for i in range(nu - 1):
        for j in range(nv - 1):
            if tieni[i, j] and tieni[i + 1, j] and tieni[i + 1, j + 1] and tieni[i, j + 1]:
                bm.faces.new((vert(i, j), vert(i + 1, j), vert(i + 1, j + 1), vert(i, j + 1)))
    zo = float(np.min(ztop(np.array([x0]), np.array([y0])))) - cad * 0.98
    def ext(P, N, c):
        if colore is not None: c = retinta(colore)(c)
        c = c * (1 - 0.24 * smooth(0.012, 0.0, np.abs(P[:, 2] - zo)) * (cad > 0.05))[:, None]             # orlo cucito
        return extra(P, N, c) if extra else c
    pezzo(nome, bm, 0.004, 2, extra=ext, spigoli=0.0, smusso=0.0, materia="tessuto", foglio=foglio)
    if unito: unisci(nome, *unito)
    def nuovo_top(X_, Y_):
        X_ = np.asarray(X_, float); Y_ = np.asarray(Y_, float)
        dentro = (X_ >= x0) & (X_ <= x1) & (Y_ >= y0) & (Y_ <= y1)
        return ztop(X_, Y_) + (alza + foglio + grz(X_, Y_)) * dentro
    return nuovo_top

# ---- tenda appesa a un'asta da A a B, pieghe verso «fuori»; raccolta verso un capo (0 = A, 1 = B) con la fascia, o chiusa
def tenda(nome, A, B, fuori, ztop, zbot, raccolta=None, quota=0.5, extra=None, unito=None, seme_t=0):
    A = np.asarray(A, float); B = np.asarray(B, float); fu = np.asarray(fuori, float); fu = fu / np.linalg.norm(fu)
    Lr = float(np.linalg.norm(B - A)); di = (B - A) / Lr
    rr = np.random.default_rng([SEME_P, 91, seme_t])
    if raccolta is None: E, dd, wt_ = A, di, Lr; Wc = Lr * 1.35
    else:
        E, dd = (A, di) if raccolta == 0 else (B, -di); wt_ = Lr * quota; Wc = wt_ * 1.5
    npl = max(4, int(Wc / 0.11)); zt = zbot + (ztop - zbot) * float(rr.uniform(0.38, 0.48)); wl = 0.1 + 0.02 * float(rr.random())
    def larg(z):
        if raccolta is None: return np.full_like(z, Lr)
        alto = wl + (wt_ - wl) * np.clip((z - zt) / (ztop - zt), 0, 1) ** 1.4
        basso = wl * (1 + 0.9 * np.clip((zt - z) / (zt - zbot), 0, 1))
        return np.where(z >= zt, alto, basso)
    ns = npl * 10 + 1; nz = max(12, int((ztop - zbot) / 0.015))
    S_, Zg = np.meshgrid(np.linspace(0, 1, ns), np.linspace(ztop, zbot, nz), indexing="ij")
    w = larg(Zg); seg = Wc / npl / 2; pro = np.clip(w / npl / 2, 0, seg); amp = np.minimum(np.sqrt(np.maximum(seg ** 2 - pro ** 2, 0)), 0.07)
    amp = np.maximum(amp, 0.012)
    off = amp * (0.5 - 0.5 * np.cos(2 * np.pi * S_ * npl)) + 0.004 * np.sin(Zg * 9 + S_ * 5)
    Zg = Zg + 0.012 * (0.5 + 0.5 * np.sin(S_ * npl * 2 * np.pi)) * (Zg < zbot + 0.02)              # orlo che ondeggia
    P_ = E[None, None, :] + dd[None, None, :] * (S_ * w)[..., None] + fu[None, None, :] * off[..., None]
    P_[..., 2] = Zg
    OST_PTS.append(P_.reshape(-1, 3))
    bm = bmesh.new(); vv = [[bm.verts.new(tuple(P_[i, j])) for j in range(nz)] for i in range(ns)]
    for i in range(ns - 1):
        for j in range(nz - 1): bm.faces.new((vv[i][j], vv[i + 1][j], vv[i + 1][j + 1], vv[i][j + 1]))
    bm.normal_update()
    if np.dot(np.array(next(iter(bm.faces)).normal), fu) < 0:
        for f in bm.faces: f.normal_flip()
    def ext(P, N, c):
        c = mescola(c, smooth(zbot + 0.04, zbot + 0.02, P[:, 2]), legno.TES["scuro"], 0.5)          # orlo
        if CORT == "cielo_e_cortine_complete": c = mescola(c, smooth(zbot + 0.07, zbot + 0.05, P[:, 2]) * smooth(zbot + 0.03, zbot + 0.05, P[:, 2]), TIN["oro"], 0.9)
        return tinta_tes(P, N, c)
    pezzo(nome, bm, 0.004, 2, extra=ext, spigoli=0.0, smusso=0.0, materia="tessuto", foglio=0.0018)
    if unito: unisci(nome, *unito)
    if raccolta is not None:      # fascia che tiene la tenda raccolta
        a_t = float(np.minimum(np.sqrt(max(seg ** 2 - (wl / npl / 2) ** 2, 0)), 0.07)); a_t = max(a_t, 0.012)
        cen = E + dd * wl / 2 + fu * a_t; ra, rb = wl / 2 + 0.006, a_t + 0.006
        pts = [cen + ra * math.cos(t) * dd + rb * math.sin(t) * fu + np.array([0, 0, zt - cen[2]]) for t in np.linspace(0, 2 * math.pi, 140)]
        filo(nome + "_fascia", tubo(pts, 0.008), TIN["oro"] if CORT == "cielo_e_cortine_complete" else TIN["corda"])
        unisci(nome + "_fascia", nome)

# ---------------------------------------------------------------- tinte: legno, tessuto della scheda, segni
TARLO = R.segno("tarlo"); MACCHIE = R.segno("macchie"); TOPPA = R.segno("toppa")
PAGLIA_FUORI = R.segno("paglia_che_esce") if (A_TERRA or BIA == "paglia_e_coperta_di_lana") else None
LUSSO_ALTO = TEST in ("pannellata_alta", "intarsiata_con_stemma") or FAM == "letto_a_baldacchino" or BIA == "coltre_ricamata"
def tinta_legno(P, N, c, parte="", tarlo_p=None):
    if POS == "angolo_della_stanza_unica":                                   # fumo del focolare sulle parti alte
        c = mescola(c, smooth(Z0 + 0.4, Z0 + 1.4, P[:, 2]) * smooth(-0.2, 0.8, N[:, 2] + 0.3 * rumore(P, 5, 3, 31)), TIN["fumo"], 0.35)
    if POS == "soppalco": c = mescola(c, smooth(0.6, 1.0, N[:, 2]) * smooth(0.3, 0.9, rumore(P, 7, 3, 33)), TIN["polvere"], 0.25)
    if TARLO:
        fori = (rumore(P, 260, 3, 35) > 1.25 - 0.25 * TARLO) & (P[:, 2] < Z0 + 0.6 + 0.5 * TARLO)
        c = mescola(c, fori.astype(float), COL["sporco"] * 0.4, 0.95)
    if TEST == "intarsiata_con_stemma" and parte == "testata":
        y, z = P[:, 1], P[:, 2]; b = np.minimum(np.abs(np.abs(y) - (W / 2 - G - 0.05)), np.abs(z - ZT_T + 0.05))
        c = mescola(c, (b < 0.004).astype(float), MAT_INT, 0.9)
        st = np.abs(np.abs(y) + np.abs(z - (ZR + ZT_T) / 2) - 0.12) < 0.004
        c = mescola(c, st.astype(float), MAT_INT, 0.9)
    return c
MAT_INT = lin((0.86, 0.74, 0.55))

def tinta_tes(P, N, c):
    """Tessuto della scheda (coperte, coltre, cortine, cielo): pelli, righe della lana, segni e posizione."""
    if TESS == "pelli":
        c = mescola(c, smooth(-0.2, 0.9, rumore(P * np.array([1, 1, 0.3]), 22, 5, 41)), legno.TES["scuro"], 0.45)
        c = mescola(c, smooth(0.4, 1.0, rumore(P, 60, 3, 42)), legno.TES["chiaro"], 0.35)
    if MACCHIE: c = mescola(c, smooth(0.75 - 0.25 * MACCHIE, 1.1, rumore(P, 4, 4, 43)), COL["sporco"], 0.3 * MACCHIE)
    if POS == "angolo_della_stanza_unica": c = mescola(c, smooth(0.2, 1.0, rumore(P, 3, 3, 44)), TIN["fumo"], 0.12)
    return c

def legno_(nome, bm, asse, parte="", locale=None, spig=0.0013, smusso=0.002, vox=None):
    V_ = np.array([v.co[:] for v in bm.verts]); OST_BOX.append((*V_[:, 0].min(), V_[:, 0].max(), V_[:, 1].min(), V_[:, 1].max(), V_[:, 2].min(), V_[:, 2].max()) if False else
                                                                (V_[:, 0].min(), V_[:, 0].max(), V_[:, 1].min(), V_[:, 1].max(), V_[:, 2].min(), V_[:, 2].max()))
    pezzo(nome, bm, vox or VOX, asse, smusso=smusso, spigoli=spig, locale=locale, extra=lambda P, N, c, p=parte: tinta_legno(P, N, c, p))

def pomo(nome, x, y, z, r):
    pezzo(nome, tornio([(0, r * 0.55), (r * 0.35, r * 0.4), (r * 0.6, r * 0.75), (r * 1.1, r), (r * 1.7, r * 0.75), (r * 2.05, r * 0.2), (r * 2.12, 0.0)], lati=16),
          VOX * 0.6, 2, smusso=0.0, spigoli=0.0, posa=lambda P: np.c_[P[:, 0] + x, P[:, 1] + y, P[:, 2] + z], extra=lambda P, N, c: tinta_legno(P, N, c))

# ---------------------------------------------------------------- il piano: dove sta il materasso
XA, XB = -L / 2, L / 2           # tratto del materasso lungo X (si accorcia dove le gambe sporgono sopra il piano)
ZT_T = ZR                        # quota alta della testata (per l'intarsio)
SPORGE_TESTA = SPORGE_PIEDI = False
ASTE = CORT in ("cortine_su_tre_lati", "una_tenda") and FAM in ("letto_a_telaio_con_testata", "cassa_letto_a_tavole")
H_ASTE = R.misura("alto_aste_tenda") + Z0 if ASTE else 0.0
HB = Z0 + R.misura("alto_baldacchino") if FAM == "letto_a_baldacchino" else 0.0

def testata(x0, x1, ya, yb, zb):
    """Testata fra ya e yb (lungo Y), spessa da x0 a x1, dal basso zb: semplice, a pannelli, intarsiata con stemma."""
    global ZT_T
    if TEST == "semplice":
        zt = ZR + R.misura("testata_semplice_sopra"); ZT_T = zt
        legno_("testata", tavola_yz(arco_sopra(ya, yb, zb, zt, min(0.06, (yb - ya) * 0.05)), x0, x1), 1, "testata")
        unisci("testata", "fianco_*" if FAM == "cassa_letto_a_tavole" else "gamba_*")
        return zt + min(0.06, (yb - ya) * 0.05)
    zt = ZR + R.misura("testata_alta_sopra"); ZT_T = zt
    n = int(R.scelta("specchi_testata")); mont = 0.06; trav = 0.07
    xm = (x0 + x1) / 2; sp = x1 - x0
    legno_("testata_traversa_bassa", scatola(x0, x1, ya, yb, zb, ZR + 0.08), 1, "testata")
    legno_("testata_traversa_alta", scatola(x0, x1, ya, yb, zt - trav, zt), 1, "testata")
    zc = zt + 0.05
    legno_("testata_cimasa", tavola_yz(arco_sopra(ya - 0.02, yb + 0.02, zt, zc, 0.03 if TEST == "intarsiata_con_stemma" else 0.0), x0 - 0.012, x1 + 0.012), 1, "testata")
    unisci("testata_traversa_bassa", "fianco_*" if FAM == "cassa_letto_a_tavole" else "gamba_*")
    unisci("testata_traversa_alta", "colonna_*" if FAM == "letto_a_baldacchino" else ("testata_montante_*" if FAM == "cassa_letto_a_tavole" else "gamba_*"))
    unisci("testata_cimasa", "testata_traversa_alta")
    ys = np.linspace(ya, yb, n + 1)
    for k, y in enumerate(ys[1:-1]):
        legno_(f"testata_montante_{k + 1}", scatola(x0, x1, y - mont / 2, y + mont / 2, ZR + 0.08, zt - trav), 2, "testata")
        unisci(f"testata_montante_{k + 1}", "testata_traversa_*")
    for k in range(n):
        a = ys[k] + (mont / 2 if k else 0.0); b = ys[k + 1] - (mont / 2 if k < n - 1 else 0.0)
        legno_(f"testata_specchio_{k + 1}", scatola(xm - sp * 0.2, xm + sp * 0.2, a - 0.004, b + 0.004, ZR + 0.08 - 0.004, zt - trav + 0.004), 2, "testata",
)
        unisci(f"testata_specchio_{k + 1}", "testata_traversa_*")
        # cornice a bugna: lo specchio è smussato largo (piano rialzato al centro)
        pezzo(f"testata_bugna_{k + 1}", scatola(xm + sp * 0.2 - 0.001, xm + sp * 0.2 + 0.01, a + 0.035, b - 0.035, ZR + 0.08 + 0.035, zt - trav - 0.035),
              VOX * 0.7, 2, smusso=0.008, spigoli=0.0008, extra=lambda P, N, c: tinta_legno(P, N, c, "testata"))
        unisci(f"testata_bugna_{k + 1}", f"testata_specchio_{k + 1}")
    if TEST == "intarsiata_con_stemma":       # scudo in rilievo sullo specchio di mezzo, dipinto
        k = n // 2; yc = (ys[k] + ys[k + 1]) / 2 if n % 2 else ys[k]; zc_ = (ZR + 0.08 + zt - trav) / 2; s = min(0.13, (zt - ZR) * 0.18)
        sc = [(yc - s, zc_ + s), (yc + s, zc_ + s)] + [(yc + s * (1 - t) ** 0.7, zc_ + s - 2 * s * t) for t in np.linspace(0.05, 1, 12)] + \
             [(yc - s * t ** 0.7, zc_ + s - 2 * s * (1 - t)) for t in np.linspace(0.0, 0.95, 12)]
        xs_ = xm + sp * 0.2 + 0.009
        def stemma_col(P, N, c):
            c = mescola(c, np.ones(len(P)), TIN["pittura_blu"], 0.85)
            c = mescola(c, (P[:, 1] > yc).astype(float) * (P[:, 2] < zc_ + s * 0.2).astype(float), TIN["oro"], 0.9)
            return mescola(c, (np.abs(P[:, 2] - (zc_ + s * 0.45)) < s * 0.12).astype(float), TIN["pittura_rossa"], 0.9)
        pezzo("stemma", tavola_yz(sc, xs_ - 0.004, xs_ + 0.012), VOX * 0.5, 1, smusso=0.004, spigoli=0.0, extra=stemma_col)
        unisci("stemma", "testata_bugna_*")
        difetto("testata", "testata a pannelli intarsiata, scudo dipinto al centro", "testata della scheda: letto di rango")
    else: difetto("testata", f"testata a {n} specchi con cimasa", "testata della scheda")
    return zc + (0.03 if TEST == "intarsiata_con_stemma" else 0.0)

def corde_e_assi(x0, x1, y0, y1, z_top, fianchi="sponda_*"):
    """Fondo dentro il telaio: corde intrecciate (passate nei fori delle sponde) o assi su listelli."""
    if FONDO == "corde_intrecciate":
        pc = float(R.scelta("passo_corde")); zc = z_top - 0.03; r = 0.007
        xs = np.arange(x0 + pc / 2, x1, pc); ys = np.arange(y0 + pc / 2, y1, pc)
        for k, x in enumerate(xs):
            filo(f"corda_trasv_{k + 1}", tubo(retta((x, y0 - SS * 0.6, zc), (x, y1 + SS * 0.6, zc), 0.004), r), TIN["corda"]); unisci(f"corda_trasv_{k + 1}", fianchi)
        for k, y in enumerate(ys):
            filo(f"corda_lungo_{k + 1}", tubo(retta((x0 - SS * 0.6, y, zc + 2 * r), (x1 + SS * 0.6, y, zc + 2 * r), 0.004), r), TIN["corda"]); unisci(f"corda_lungo_{k + 1}", "corda_trasv_*")
        # la corda si vede fuori dalle sponde: tratti fra un foro e il successivo
        for lato, yy in (("davanti", y0 - SS - r * 0.8), ("dietro", y1 + SS + r * 0.8)):
            pts = [(x, yy, z_top - SA * 0.6 + (0.012 if i % 2 else -0.012)) for i, x in enumerate(np.linspace(xs[0], xs[-1], len(xs) * 2 - 1))]
            dens = np.concatenate([retta(pts[i], pts[i + 1], 0.006)[:-1] for i in range(len(pts) - 1)] + [np.array([pts[-1]])])
            filo(f"corda_fuori_{lato}", tubo(dens, r * 0.9), TIN["corda"])
            unisci(f"corda_fuori_{lato}", fianchi)
        difetto("fondo", f"corde intrecciate a {pc * 100:.0f} cm, passano nei fori delle sponde", "fondo della scheda")
        return z_top          # il materasso poggia sulle sponde
    # assi su listelli inchiodati dentro le sponde
    legno_("listello_davanti", scatola(x0, x1, y0, y0 + 0.025, z_top - 0.055, z_top - 0.025), 0, spig=0.0006)
    legno_("listello_dietro", scatola(x0, x1, y1 - 0.025, y1, z_top - 0.055, z_top - 0.025), 0, spig=0.0006)
    unisci("listello_davanti", fianchi); unisci("listello_dietro", fianchi)
    n = max(5, int((x1 - x0) / 0.17)); xs = np.linspace(x0, x1, n + 1)
    for k in range(n):
        a, b = xs[k] + 0.025, xs[k + 1] - 0.025
        legno_(f"asse_fondo_{k + 1}", scatola(a, b, y0 + 0.002, y1 - 0.002, z_top - 0.025, z_top), 1, spig=0.0008)
        unisci(f"asse_fondo_{k + 1}", "listello_*")
    difetto("fondo", f"{n} assi di traverso su due listelli", "fondo della scheda")
    return z_top

ZM = ZR          # base del materasso
if FAM in ("letto_a_telaio_con_testata", "letto_estraibile_carriola", "letto_a_baldacchino"):
    hx, fx = -L / 2 + G / 2, L / 2 - G / 2; fy, ry = -W / 2 + G / 2, W / 2 - G / 2
    sporge_t = TEST != "nessuna" or ASTE or FAM == "letto_a_baldacchino"
    pediera = FAM != "letto_estraibile_carriola" and TEST != "nessuna"
    sporge_p = pediera or ASTE or FAM == "letto_a_baldacchino"
    z_gamba0 = Z0 + (R.misura("ruota_carriola") * 0.6 if FAM == "letto_estraibile_carriola" else 0.0)
    # gambe (o colonne del baldacchino: base quadra, fusto tornito sopra)
    z_t_testa = ZR
    for k, (x, y) in enumerate(((hx, fy), (hx, ry), (fx, fy), (fx, ry))):
        testa_ = x < 0
        if FAM == "letto_a_baldacchino":
            zq = ZR + 0.12; d = G / 1.25
            legno_(f"gamba_{k + 1}", scatola(x - G / 2, x + G / 2, y - G / 2, y + G / 2, Z0, zq), 2, smusso=0.004)
            hcol = HB - 0.12 - zq; r = d / 2
            prof = [(0, r * 1.1), (0.03, r * 1.1), (0.045, r * 0.85), (hcol * 0.08, r * 0.8), (hcol * 0.16, r * 1.25), (hcol * 0.24, r * 1.0), (hcol * 0.3, r * 0.7),
                    (hcol * 0.33, r * 0.95), (hcol * 0.36, r * 0.7), (hcol * 0.92, r * 0.62), (hcol * 0.94, r * 0.85), (hcol * 0.97, r * 0.85), (hcol, r * 1.05)]
            pezzo(f"colonna_{k + 1}", tornio(prof, lati=18), VOX * 0.8, 2, smusso=0.0, spigoli=0.001, posa=lambda P, x=x, y=y, zq=zq: np.c_[P[:, 0] + x, P[:, 1] + y, P[:, 2] + zq],
                  extra=lambda P, N, c: tinta_legno(P, N, c))
            unisci(f"colonna_{k + 1}", f"gamba_{k + 1}")
            continue
        alta = True
        if ASTE and (CORT == "cortine_su_tre_lati" or y < 0): ztop_g = H_ASTE
        elif testa_ and TEST != "nessuna": ztop_g = ZR + (R.misura("testata_semplice_sopra") if TEST == "semplice" else R.misura("testata_alta_sopra") + 0.05)
        elif not testa_ and pediera: ztop_g = ZR + R.misura("pediera_sopra")
        else: ztop_g = ZR + 0.005; alta = False
        if FAM == "letto_estraibile_carriola": ztop_g = ZR
        legno_(f"gamba_{k + 1}", scatola(x - G / 2, x + G / 2, y - G / 2, y + G / 2, z_gamba0, ztop_g), 2, smusso=0.006)
        if alta and ztop_g > ZR + 0.06 and not (ASTE and ztop_g == H_ASTE):
            pomo(f"pomo_{k + 1}", x, y, ztop_g - 0.003, G * 0.42); unisci(f"pomo_{k + 1}", f"gamba_{k + 1}")
    if FAM == "letto_estraibile_carriola":      # rotelle sotto le gambe
        rw = R.misura("ruota_carriola")
        for k, (x, y) in enumerate(((hx, fy), (hx, ry), (fx, fy), (fx, ry))):
            yy = y + (-1 if y < 0 else 1) * (G / 2 + 0.012)
            pezzo(f"ruota_{k + 1}", tornio([(-0.011, 0), (-0.011, rw * 0.92), (-0.008, rw), (0.008, rw), (0.011, rw * 0.92), (0.011, 0)], lati=20), VOX * 0.5, 2,
                  smusso=0.0, spigoli=0.0008, posa=gira_y(x, yy, Z0 + rw), extra=lambda P, N, c: tinta_legno(P, N, c))
            pezzo(f"perno_{k + 1}", tornio([(-0.022, 0.0), (-0.022, 0.006), (0.022, 0.006), (0.022, 0.0)], lati=10), 0.0015, 2, smusso=0.0, spigoli=0.0,
                  materia="oggetto", colore=FER["base"], posa=gira_y(x, y + (-1 if y < 0 else 1) * (G / 2), Z0 + rw))
            unisci(f"ruota_{k + 1}", f"perno_{k + 1}"); unisci(f"perno_{k + 1}", f"gamba_{k + 1}"); OST_BOX.append((x - rw, x + rw, yy - 0.011, yy + 0.011, Z0, Z0 + 2 * rw))
        difetto("carriola", f"quattro rotelle di {rw * 200:.0f} cm: di giorno scorre sotto il letto grande", "famiglia della scheda")
    # sponde e traverse di testa e di piedi
    legno_("sponda_davanti", scatola(-L / 2 + G, L / 2 - G, -W / 2, -W / 2 + SS, ZR - SA, ZR), 0)
    legno_("sponda_dietro", scatola(-L / 2 + G, L / 2 - G, W / 2 - SS, W / 2, ZR - SA, ZR), 0)
    legno_("sponda_testa", scatola(-L / 2 + G / 2 - SS / 2, -L / 2 + G / 2 + SS / 2, -W / 2 + G, W / 2 - G, ZR - SA, ZR), 1)
    legno_("sponda_piedi", scatola(L / 2 - G / 2 - SS / 2, L / 2 - G / 2 + SS / 2, -W / 2 + G, W / 2 - G, ZR - SA, ZR), 1)
    for s_ in ("davanti", "dietro", "testa", "piedi"): unisci(f"sponda_{s_}", "gamba_*")
    corde_e_assi(-L / 2 + G, L / 2 - G, -W / 2 + SS, W / 2 - SS, ZR)
    if TEST != "nessuna":
        yy_ = G / 2 if FAM == "letto_a_baldacchino" else G
        z_t_testa = testata(-L / 2 + G / 2 - SS / 2, -L / 2 + G / 2 + SS / 2, -W / 2 + yy_, W / 2 - yy_, ZR - SA)
    if pediera:
        zp = ZR + R.misura("pediera_sopra") - 0.01
        legno_("pediera", tavola_yz(arco_sopra(-W / 2 + G, W / 2 - G, ZR - SA, zp, 0.0), L / 2 - G / 2 - SS / 2, L / 2 - G / 2 + SS / 2), 1, "testata")
        unisci("pediera", "gamba_*")
    SPORGE_TESTA, SPORGE_PIEDI = sporge_t, sporge_p
    if sporge_t: XA = -L / 2 + G
    if sporge_p: XB = L / 2 - G
elif FAM == "cassa_letto_a_tavole":
    # cassa di tavole fino a terra: fronte e retro lunghi con lo scasso sotto, testate fra di essi
    nas = int(R.scelta("assi_sponda")); TB = SS * 0.75
    for lato, (y0_, y1_) in (("davanti", (-W / 2, -W / 2 + TB)), ("dietro", (W / 2 - TB, W / 2))):
        zs = np.linspace(Z0, ZR, nas + 1)
        for k in range(nas):
            if k == 0:   # asse bassa con lo scasso: i «piedi» sono le teste delle tavole
                cont = [(-L / 2, zs[0]), (-L / 2 + 0.12, zs[0])] + [(-L / 2 + 0.12 + (L - 0.24) * t, Z0 + 0.055 + 0.03 * math.sin(math.pi * t)) for t in np.linspace(0, 1, 30)] + \
                       [(L / 2 - 0.12, zs[0]), (L / 2, zs[0]), (L / 2, zs[1] - 0.001), (-L / 2, zs[1] - 0.001)]
            else: cont = [(-L / 2, zs[k]), (L / 2, zs[k]), (L / 2, zs[k + 1]), (-L / 2, zs[k + 1])]
            legno_(f"fianco_{lato}_{k + 1}", tavola_xz(cont, y0_, y1_), 0)
            if k: unisci(f"fianco_{lato}_{k + 1}", f"fianco_{lato}_{k}")
    zt_head = ZR
    for lato, x in (("testa", -L / 2 + TB / 2), ("piedi", L / 2 - TB / 2)):
        legno_(f"fianco_{lato}", scatola(x - TB / 2, x + TB / 2, -W / 2 + TB, W / 2 - TB, Z0 + 0.06, ZR), 1)
        unisci(f"fianco_{lato}", "fianco_davanti_*", "fianco_dietro_*")
    for lato, y in (("davanti", -W / 2 - 0.003), ("dietro", W / 2 + 0.003)):      # chiodi a testa larga agli angoli
        for k, x in enumerate((-L / 2 + TB / 2, L / 2 - TB / 2)):
            for j, z in enumerate(np.linspace(Z0 + 0.1, ZR - 0.05, 3)):
                nome = f"chiodo_{lato}_{k}_{j}"
                pezzo(nome, tornio([(0, 0.007), (0.004, 0.006), (0.006, 0.0)], lati=8), 0.0012, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=FER["base"],
                      posa=(lambda P, x=x, y=y, z=z, s=(-1 if y < 0 else 1): np.c_[x - s * P[:, 0], y + s * P[:, 2] - s * 0.004, P[:, 1] + z]))
                unisci(nome, f"fianco_{lato}_*")
    corde_e_assi(-L / 2 + TB, L / 2 - TB, -W / 2 + TB, W / 2 - TB, ZR, fianchi="fianco_*")
    G = TB
    if TEST != "nessuna":
        z_t_testa = testata(-L / 2, -L / 2 + TB, -W / 2 + TB, W / 2 - TB, ZR - 0.02); XA = -L / 2 + TB; SPORGE_TESTA = True
    if ASTE:      # aste per la tenda: tavole ritte inchiodate agli angoli
        for k, (x, y) in enumerate(((-L / 2 + 0.03, -W / 2 - 0.02), (-L / 2 + 0.03, W / 2 + 0.02), (L / 2 - 0.03, -W / 2 - 0.02), (L / 2 - 0.03, W / 2 + 0.02))):
            if CORT == "una_tenda" and y > 0: continue
            legno_(f"gamba_{k + 1}", scatola(x - 0.03, x + 0.03, y - 0.02, y + 0.02, Z0, H_ASTE), 2)
            unisci(f"gamba_{k + 1}", "fianco_*")
        XA, XB = -L / 2 + 0.065, L / 2 - 0.065; SPORGE_TESTA = SPORGE_PIEDI = True
    difetto("cassa_letto", f"cassa di tavole chiusa fino a terra, fianchi di {nas} asse/i con lo scasso, chiodi agli angoli", "famiglia della scheda")
    hx, fx = -L / 2 + 0.03, L / 2 - 0.03; fy, ry = -W / 2 - 0.02, W / 2 + 0.02
elif FAM == "letto_chiuso_ad_armadio":
    TB = SS * 0.6; Lc = L + 2 * TB + 0.03; Wc = W + 2 * TB; Hc = R.misura("alto_armadio")
    x0c, x1c, y0c, y1c = -Lc / 2, Lc / 2, -Wc / 2, Wc / 2
    legno_("fianco_testa", tavola_yz([(y0c, Z0), (y1c, Z0), (y1c, Z0 + Hc - 0.05), (y0c, Z0 + Hc - 0.05)], x0c, x0c + TB), 2, vox=0.006)
    legno_("fianco_piedi", tavola_yz([(y0c, Z0), (y1c, Z0), (y1c, Z0 + Hc - 0.05), (y0c, Z0 + Hc - 0.05)], x1c - TB, x1c), 2, vox=0.006)
    legno_("fianco_fondo", scatola(x0c + TB, x1c - TB, y1c - TB, y1c, Z0, Z0 + Hc - 0.05), 2, vox=0.006)
    legno_("tetto", scatola(x0c - 0.03, x1c + 0.03, y0c - 0.05, y1c + 0.01, Z0 + Hc - 0.05, Z0 + Hc), 0, smusso=0.006, vox=0.008)
    legno_("cornice", scatola(x0c - 0.045, x1c + 0.045, y0c - 0.065, y0c - 0.03, Z0 + Hc - 0.11, Z0 + Hc - 0.035), 0, smusso=0.01)
    unisci("fianco_fondo", "fianco_testa", "fianco_piedi"); unisci("tetto", "fianco_*"); unisci("cornice", "tetto")
    Lo = Lc * float(RR.uniform(0.55, 0.65)); Zs = ZR + 0.13; Zt = Z0 + Hc - 0.3
    legno_("davanzale", scatola(x0c + TB, x1c - TB, y0c, y0c + TB, Z0 + 0.07, Zs), 0)
    legno_("zoccolo", scatola(x0c, x1c, y0c - 0.012, y0c + TB, Z0, Z0 + 0.07), 0)
    legno_("fronte_sx", scatola(x0c + TB, -Lo / 2, y0c, y0c + TB, Zs, Zt), 2)
    legno_("fronte_dx", scatola(Lo / 2, x1c - TB, y0c, y0c + TB, Zs, Zt), 2)
    legno_("architrave", scatola(x0c + TB, x1c - TB, y0c, y0c + TB, Zt, Z0 + Hc - 0.05), 0)
    for p_ in ("davanzale", "zoccolo", "fronte_sx", "fronte_dx", "architrave"): unisci(p_, "fianco_*")
    # binari e ante scorrevoli con la galleria di colonnine in alto
    legno_("binario_basso", scatola(x0c + TB, x1c - TB, y0c - 0.035, y0c, Zs - 0.03, Zs), 0, spig=0.0006)
    legno_("binario_alto", scatola(x0c + TB, x1c - TB, y0c - 0.035, y0c, Zt, Zt + 0.03), 0, spig=0.0006)
    unisci("binario_basso", "davanzale"); unisci("binario_alto", "architrave")
    wa = Lo / 2 + 0.05; aperta = float(RR.uniform(0.55, 0.9))
    for k, sgn in enumerate((-1, 1)):
        ap_ = aperta if k == 0 else float(RR.uniform(0.3, 0.9))
        xc = sgn * min(wa / 2 - 0.025 + ap_ * wa, (x1c - TB) - wa / 2)          # chiusa copre metà apertura; aperta scorre davanti al fianco
        ya, yb = y0c - 0.03 + 0.012 * k, y0c - 0.03 + 0.012 * k + 0.016
        za, zb = Zs, Zt; zm = za + (zb - za) * 0.62
        nm = f"anta_{k + 1}"
        legno_(nm + "_montante_a", scatola(xc - wa / 2, xc - wa / 2 + 0.05, ya, yb, za, zb), 2)
        legno_(nm + "_montante_b", scatola(xc + wa / 2 - 0.05, xc + wa / 2, ya, yb, za, zb), 2)
        legno_(nm + "_traversa_bassa", scatola(xc - wa / 2 + 0.05, xc + wa / 2 - 0.05, ya, yb, za, za + 0.06), 0)
        legno_(nm + "_traversa_mezzo", scatola(xc - wa / 2 + 0.05, xc + wa / 2 - 0.05, ya, yb, zm - 0.03, zm + 0.03), 0)
        legno_(nm + "_traversa_alta", scatola(xc - wa / 2 + 0.05, xc + wa / 2 - 0.05, ya, yb, zb - 0.06, zb), 0)
        legno_(nm + "_specchio", scatola(xc - wa / 2 + 0.045, xc + wa / 2 - 0.045, ya + 0.004, yb - 0.004, za + 0.055, zm - 0.025), 2)
        for p_ in ("_montante_a", "_montante_b"): unisci(nm + p_, "binario_*")
        for p_ in ("_traversa_bassa", "_traversa_mezzo", "_traversa_alta", "_specchio"): unisci(nm + p_, nm + "_montante_*")
        nc = max(4, int((wa - 0.1) / 0.055))
        for j, xx in enumerate(np.linspace(xc - wa / 2 + 0.05 + 0.03, xc + wa / 2 - 0.05 - 0.03, nc)):
            hh = (zb - 0.06) - (zm + 0.03); r = 0.011
            pezzo(f"{nm}_colonnina_{j + 1}", tornio([(0, r * 0.8), (hh * 0.15, r * 0.6), (hh * 0.35, r * 1.2), (hh * 0.5, r * 0.6), (hh * 0.65, r * 1.2), (hh * 0.85, r * 0.6), (hh, r * 0.8)], lati=10),
                  VOX * 0.5, 2, smusso=0.0, spigoli=0.0, posa=lambda P, xx=xx, ym=(ya + yb) / 2, z_=zm + 0.03: np.c_[P[:, 0] + xx, P[:, 1] + ym, P[:, 2] + z_],
                  extra=lambda P, N, c: tinta_legno(P, N, c))
            unisci(f"{nm}_colonnina_{j + 1}", nm + "_traversa_*")
    # letto dentro: assi su listelli fra i fianchi
    corde_e_assi(x0c + TB, x1c - TB, y0c + TB, y1c - TB, ZR, fianchi="fianco_*")
    XA, XB = x0c + TB - 0.0015, x1c - TB + 0.0015; YA_, YB_ = y0c + TB - 0.0015, y1c - TB + 0.0015
    difetto("armadio", f"armadio di tavole alto {Hc:.2f} m, ante scorrevoli aperte con la galleria di colonnine", "famiglia della scheda")
elif FAM == "lettuccio_da_giorno":
    TB = SS * 0.7; HS = Z0 + R.misura("lettuccio_spalliera")
    legno_("zoccolo", scatola(-L / 2 - 0.012, L / 2 + 0.012, -W / 2 - 0.012, W / 2, Z0, Z0 + 0.08), 0, smusso=0.008)
    legno_("fianco_davanti", scatola(-L / 2, L / 2, -W / 2, -W / 2 + TB, Z0 + 0.08, ZR - 0.03), 0, "testata")
    legno_("fianco_dietro", scatola(-L / 2, L / 2, W / 2 - TB, W / 2, Z0 + 0.08, HS - 0.07), 0, "testata", vox=0.008)
    for lato, x in (("testa", -L / 2 + TB / 2), ("piedi", L / 2 - TB / 2)):
        cont = [(-W / 2, Z0 + 0.08), (W / 2 - TB, Z0 + 0.08), (W / 2 - TB, ZR + 0.3)] + [(W / 2 - TB - (W - TB) * t, ZR + 0.3 + 0.05 * math.sin(math.pi * t) - 0.06 * t ** 3) for t in np.linspace(0.05, 1, 16)]
        legno_(f"bracciolo_{lato}", tavola_yz(cont, x - TB / 2, x + TB / 2), 2)
        unisci(f"bracciolo_{lato}", "zoccolo", "fianco_*")
    unisci("fianco_davanti", "zoccolo"); unisci("fianco_dietro", "zoccolo")
    legno_("sedile", scatola(-L / 2 + TB, L / 2 - TB, -W / 2 - 0.015, W / 2 - TB, ZR - 0.03, ZR), 0, smusso=0.006)
    unisci("sedile", "fianco_*", "bracciolo_*")
    # spalliera a pannelli sul fianco di dietro, cornice sporgente in cima
    n = int(R.scelta("specchi_testata")) + 1; xs = np.linspace(-L / 2 + TB, L / 2 - TB, n + 1)
    for k in range(n):
        a, b = xs[k] + 0.04, xs[k + 1] - 0.04
        pezzo(f"spalliera_bugna_{k + 1}", scatola(a, b, W / 2 - TB - 0.012, W / 2 - TB + 0.001, ZR + 0.12, HS - 0.2), VOX * 0.7, 0, smusso=0.01, spigoli=0.0008,
              extra=lambda P, N, c: tinta_legno(P, N, c, "testata")); unisci(f"spalliera_bugna_{k + 1}", "fianco_dietro")
    legno_("cornice", scatola(-L / 2 - 0.05, L / 2 + 0.05, -0.0 + W / 2 - TB - 0.08, W / 2 + 0.02, HS - 0.07, HS), 0, smusso=0.012)
    legno_("cornice_fregio", scatola(-L / 2 - 0.02, L / 2 + 0.02, W / 2 - TB - 0.05, W / 2 - TB, HS - 0.16, HS - 0.07), 0, smusso=0.006)
    unisci("cornice", "fianco_dietro", "cornice_fregio"); unisci("cornice_fregio", "fianco_dietro")
    ZT_T = HS
    XA, XB = -L / 2 + TB + 0.004, L / 2 - TB - 0.004; YA_, YB_ = -W / 2, W / 2 - TB - 0.004
    difetto("lettuccio", f"cassapanca lunga con spalliera a {n} pannelli alta {HS - Z0:.2f} m e cornice", "famiglia della scheda (lettuccio fiorentino)")
    if TEST == "intarsiata_con_stemma": difetto("testata", "fasce intarsiate sulla spalliera e sul fronte", "testata della scheda")
    if FONDO == "corde_intrecciate": non_si_applica("fondo", "il lettuccio ha il sedile di tavole")

# ---------------------------------------------------------------- sopra: giaciglio, materasso, lenzuola, coperte, cuscini
YA, YB = (YA_, YB_) if FAM in ("letto_chiuso_ad_armadio", "lettuccio_da_giorno") else (-W / 2 + 0.002, W / 2 - 0.002)
DENTRO = FAM == "letto_chiuso_ad_armadio"               # niente ricadute dentro l'armadio
LATI_C = () if DENTRO else (("fronte",) if FAM == "lettuccio_da_giorno" else ("fronte", "retro") + (() if SPORGE_PIEDI else ("piedi",)))
SOTTO = "asse_fondo_*" if FONDO == "assi" else "sponda_*"
if FAM == "cassa_letto_a_tavole": SOTTO = "asse_fondo_*" if FONDO == "assi" else "fianco_*"
if FAM == "lettuccio_da_giorno": SOTTO = "sedile"
n_post = {"uno": 1, "due": 2}.get(POSTI, 3)
def cuscini(ztop_sotto, sotto, x_testa, h=0.1, colore=None, n_per=None, nome="cuscino"):
    n_per = n_per or int(R.scelta("cuscini_per_posto")); lx = min(0.42, (XB - x_testa) * 0.25); ly = (YB - YA - 0.06) / n_post
    for i in range(n_post):
        y0 = YA + 0.03 + i * ly; y1 = y0 + ly - 0.02
        x0 = x_testa + 0.01; zb = ztop_sotto
        for j in range(n_per):
            nm = f"{nome}_{i + 1}_{j + 1}"; dx = 0.03 * j
            bm, zt = imbottito(x0 + dx, x0 + lx + dx, y0 + 0.01 * j, y1 - 0.01 * j, zb if j == 0 else (lambda X, Y, z=zt_prev: z(X, Y) - 0.003), h * (1 - 0.15 * j), p=4,
                               seme=SEME_P + 7 * i + j)
            ext = (lambda P, N, c, col=colore: tinta_tes(P, N, retinta(col)(c) if col is not None else c))
            soffice(nm, bm, materia="tessuto", extra=ext)
            unisci(nm, sotto if j == 0 else f"{nome}_{i + 1}_{j}")
            zt_prev = zt
    return lx

ZTOP = None
if FAM == "paglia_a_terra":
    # mucchio di paglia dal contorno irregolare, più alto al centro; una coperta stesa sopra; fili sparsi attorno
    hp = R.misura("mucchio_paglia"); cx0, cy0 = 0.0, 0.0; a_, b_ = L / 2, W / 2
    ph = RR.uniform(0, 6.28, 4)
    def R_(t): return 1 + 0.07 * np.sin(2 * t + ph[0]) + 0.05 * np.sin(3 * t + ph[1]) + 0.04 * np.sin(5 * t + ph[2])
    def sup(t): c, s = np.cos(t), np.sin(t); e = 3.5; return np.sign(c) * np.abs(c) ** (2 / e), np.sign(s) * np.abs(s) ** (2 / e)
    def raggio(X, Y):
        t = np.arctan2(Y / b_, X / a_); ux, uy = sup(t); rr_ = R_(t)
        return np.hypot(X / a_, Y / b_) / np.maximum(np.hypot(ux, uy) * rr_, 1e-6)
    def zmucchio(X, Y):
        r = raggio(np.asarray(X, float), np.asarray(Y, float)); Q = np.c_[np.ravel(X), np.ravel(Y), np.zeros(np.size(X))]
        return Z0 + np.maximum(hp * (1 - np.clip(r, 0, 1) ** 2.5) * (1 + 0.18 * rumore(Q, 3, 4, SEME_P + 3).reshape(np.shape(X))), 0) + 0.002 * (r <= 1)
    nr, nt = 40, 160; bm = bmesh.new(); anelli = []
    for i, r in enumerate(np.linspace(0, 1, nr)[1:]):
        riga = []
        for t in np.linspace(0, 2 * math.pi, nt, endpoint=False):
            ux, uy = sup(t); rr_ = R_(t); x = a_ * r * ux * rr_; y = b_ * r * uy * rr_
            riga.append(bm.verts.new((x, y, float(zmucchio(np.array([x]), np.array([y]))[0]) if r < 1 else Z0)))
        anelli.append(riga); OST_PTS.append(np.array([v.co[:] for v in riga]))
    cen = bm.verts.new((0, 0, float(zmucchio(np.array([0.0]), np.array([0.0]))[0])))
    for j in range(nt): bm.faces.new((cen, anelli[0][j], anelli[0][(j + 1) % nt]))
    for i in range(0, nr - 2):
        for j in range(nt): bm.faces.new((anelli[i][j], anelli[i + 1][j], anelli[i + 1][(j + 1) % nt], anelli[i][(j + 1) % nt]))
    bm.faces.new(anelli[-1][::-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    def paglia_col(P, N, c):
        c = mescola(c, np.ones(len(P)), TIN["paglia"], 0.95)
        st = np.abs(np.sin(P[:, 0] * 160 + 6 * rumore(P, 3, 3, 51)) * np.sin(P[:, 1] * 130 + 5 * rumore(P, 3, 3, 52)))
        c = mescola(c, smooth(0.6, 0.95, st), TIN["paglia_scura"], 0.6)
        c = mescola(c, smooth(Z0 + 0.03, Z0, P[:, 2]), TIN["paglia_scura"] * 0.6, 0.6)
        return tinta_legno(P, N, c)
    def paglia_loc(P, N):      # fili: la superficie è irta di piccole creste
        return P + N * (0.004 * np.abs(np.sin(P[:, 0] * 220 + 8 * rumore(P, 4, 3, 53)) * np.sin(P[:, 1] * 180 + 6 * rumore(P, 4, 3, 54))))[:, None]
    pezzo("paglia", bm, 0.004, 0, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["paglia"], locale=paglia_loc, extra=paglia_col)
    ZTOP = lambda X, Y: zmucchio(X, Y)
    SOTTO = "paglia"; XA, XB, YA, YB = -L / 2 * 0.8, L / 2 * 0.85, -W / 2 * 0.85, W / 2 * 0.85
    difetto("paglia", f"mucchio di paglia alto {hp * 100:.0f} cm dal contorno irregolare", "famiglia della scheda")
elif FAM == "pagliericcio_arrotolabile":
    # sacco steso a terra; i piedi arrotolati (si arrotola di giorno), legati con una corda
    lr = L * float(RR.uniform(0.22, 0.32)); hs = HM; rro = math.sqrt(lr * hs / math.pi + (hs / 2) ** 2)
    x_r = L / 2 - lr
    sacco = TIN["sacco"] if BIA == "paglia_e_coperta_di_lana" else None
    bm, ZTOP = imbottito(-L / 2, x_r, -W / 2, W / 2, Z0, hs * 0.85, p=6, bozze=0.012 if sacco is not None else 0.0, trapunta=0.0 if sacco is not None else 0.008, seme=SEME_P)
    def sacco_col(P, N, c):
        if sacco is not None: c = mescola(c, np.ones(len(P)), TIN["sacco"], 0.95); c = mescola(c, (np.abs(P[:, 1]) < 0.006).astype(float), COL["sporco"], 0.5)
        else:
            c = mescola(c, np.ones(len(P)), LINO["base"], 0.9); c = mescola(c, (np.abs(((P[:, 1] / 0.03) % 1) - 0.5) < 0.13).astype(float), TIN["traliccio_riga"], 0.8)
        return tinta_legno(P, N, c)
    soffice("pagliericcio", bm, materia="oggetto", colore=TIN["sacco"], extra=sacco_col)
    yl = W / 2
    def rot_col(P, N, c):      # in coordinate locali: asse lungo Z, la spirale si vede sulle teste
        c = sacco_col(P[:, [1, 2, 0]], N, c); r = np.hypot(P[:, 0], P[:, 1]); t = np.arctan2(P[:, 1], P[:, 0])
        spir = np.abs(((r - rro * t / (2 * math.pi) * (hs / rro)) / (hs * 0.9)) % 1 - 0.5) < 0.08
        return mescola(c, (spir & (np.abs(np.abs(P[:, 2]) - yl) < 0.01)).astype(float), COL["sporco"], 0.8)
    pr = [(-yl, 0.0), (-yl, rro * 0.85), (-yl + 0.01, rro * 0.97)] + [(z, rro * (1 + 0.02 * math.sin(z * 9))) for z in np.linspace(-yl + 0.03, yl - 0.03, 10)] + [(yl - 0.01, rro * 0.97), (yl, rro * 0.85), (yl, 0.0)]
    pezzo("rotolo", tornio(pr, lati=36), 0.004, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["sacco"], extra=rot_col,
          posa=gira_y(x_r + rro * 0.75, 0.0, Z0 + rro))
    unisci("rotolo", "pagliericcio")
    for k, yy in enumerate((-W * 0.28, W * 0.28)):
        pts = [(x_r + rro * 0.75 + (rro + 0.006) * math.cos(t), yy, Z0 + rro + (rro + 0.006) * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 240)]
        filo(f"corda_{k + 1}", tubo(pts, 0.006), TIN["corda"]); unisci(f"corda_{k + 1}", "rotolo")
    SOTTO = "pagliericcio"; XA, XB, YA, YB = -L / 2, x_r - 0.02, -W / 2, W / 2
    difetto("pagliericcio", f"sacco di {'paglia' if sacco is not None else 'lana'} steso a terra, i piedi arrotolati per {lr * 100:.0f} cm e legati", "famiglia della scheda (si arrotola di giorno)")
else:
    # materasso (o sacco di paglia) sul piano
    paglia_ = BIA == "paglia_e_coperta_di_lana"
    bm, ZTOP = imbottito(XA, XB, YA, YB, ZM, HM * (1.0 if BIA != "materasso_di_piuma_lenzuola_capezzale" and BIA != "coltre_ricamata" else 0.45),
                         p=8, trapunta=0.0 if paglia_ else 0.007, bozze=0.014 if paglia_ else 0.0, seme=SEME_P)
    def mat_col(P, N, c):
        if paglia_: c = mescola(c, np.ones(len(P)), TIN["sacco"], 0.95)
        else:
            c = mescola(c, np.ones(len(P)), LINO["base"], 0.9)
            c = mescola(c, (np.abs(((P[:, 1] / 0.03) % 1) - 0.5) < 0.13).astype(float), TIN["traliccio_riga"], 0.8)
        return c
    soffice("materasso", bm, materia="oggetto", colore=TIN["sacco"], extra=mat_col)
    unisci("materasso", {"cassa_letto_a_tavole": "fianco_*", "letto_chiuso_ad_armadio": "fianco_*", "lettuccio_da_giorno": "sedile"}.get(FAM, "sponda_*")); SOTTO = "materasso"
    if BIA in ("materasso_di_piuma_lenzuola_capezzale", "coltre_ricamata"):      # piumino sopra il materasso
        bm, ZTOP = imbottito(XA + 0.01, XB - 0.01, YA + 0.005, YB - 0.005, (lambda X, Y, z=ZTOP: z(X, Y) - 0.002), HM * 0.55, p=6, trapunta=0.012, passo_t=0.22, seme=SEME_P + 1)
        soffice("piumino", bm, materia="tessuto", extra=lambda P, N, c: retinta(LINO["base"])(c))
        unisci("piumino", "materasso"); SOTTO = "piumino"
        XA, XB, YA, YB = XA + 0.01, XB - 0.01, YA + 0.005, YB - 0.005
    difetto("materasso", {"paglia_e_coperta_di_lana": "sacco di paglia bozzoluto", "materasso_di_lana_lenzuola": "materasso di lana trapuntato, traliccio a righe"}.get(BIA, "materasso di lana e piumino trapuntato"),
            "biancheria della scheda")

# ---- lenzuola, coperte, coltre
zfloor = Z0 + 0.03
cad_max = lambda: max(0.0, min(CAD, float(np.min(ZTOP(np.array([XA, XB]), np.array([YA, YB])))) - zfloor))
fu = (lambda: max(0.0, float(np.min(ZTOP(np.array([XA, XB]), np.array([YA, YB])))) - zfloor - 0.01))
def coperta(top, sotto, x_da, cad, nome="coperta", foglio=0.003, grinze=0.004, lati=LATI_C):
    ext = lambda P, N, c: tinta_tes(P, N, c)
    if TESS == "lana_grezza":      # righe scure vicino al bordo dei piedi
        ext = lambda P, N, c: tinta_tes(P, N, mescola(c, (np.abs(P[:, 0] - (XB - 0.12)) < 0.015).astype(float) + (np.abs(P[:, 0] - (XB - 0.17)) < 0.008), legno.TES["scuro"], 0.8))
    if TOPPA:
        x_t, y_t = XB - (XB - x_da) * 0.4, YA + (YB - YA) * 0.3; s_t = 0.08 + 0.06 * TOPPA
        e0 = ext; ext = lambda P, N, c: mescola(e0(P, N, c), ((np.abs(P[:, 0] - x_t) < s_t) & (np.abs(P[:, 1] - y_t) < s_t * 0.8)).astype(float), legno.TES["scuro"] * 0.7 + COL["sporco"] * 0.3, 0.85)
    return drappo(nome, x_da, XB, YA, YB, top, cad, lati=lati, alza=0.0015, foglio=foglio, extra=ext, grinze=grinze, irregolare=(TESS == "pelli"), seme_d=3, unito=(sotto,), z_min=zfloor, strato=1)

LENZ = LINO["base"] * 0.5 + TIN["lenzuolo"] * 0.5
XC = XA          # dove iniziano i cuscini
if BIA == "paglia_e_coperta_di_lana":
    x_c = XA + (XB - XA) * float(RR.uniform(0.25, 0.4))
    if FAM == "paglia_a_terra":
        # la coperta segue il mucchio e posa a terra oltre il bordo
        us = np.arange(math.ceil((x_c - 0.05) / PASSO_D), math.floor((L / 2 * 1.05) / PASSO_D) + 1) * PASSO_D
        vs_ = np.arange(math.ceil((-W / 2 * 0.95) / PASSO_D), math.floor((W / 2 * 0.95) / PASSO_D) + 1) * PASSO_D
        U, V = np.meshgrid(us, vs_, indexing="ij"); Q = np.c_[U.ravel(), V.ravel(), np.zeros(U.size)]
        Zc = (np.maximum(zmucchio(U, V), Z0) + 0.006 + 0.012 * rumore(Q, 4, 4, SEME_P + 61).reshape(U.shape).clip(-0.4, 1) * (zmucchio(U, V) > Z0 + 0.03)).ravel()
        keep = np.ones(U.shape, bool)
        if TESS == "pelli": keep &= (np.hypot(U / (L / 2), V / (W / 2)) < 0.9 + 0.12 * rumore(Q, 4, 3, SEME_P + 62).reshape(U.shape))
        OST_PTS.append(np.c_[U[keep], V[keep], Zc.reshape(U.shape)[keep]])
        bm = bmesh.new(); vv = {}
        def vt(i, j):
            if (i, j) not in vv: vv[(i, j)] = bm.verts.new((float(U[i, j]), float(V[i, j]), float(Zc.reshape(U.shape)[i, j])))
            return vv[(i, j)]
        for i in range(U.shape[0] - 1):
            for j in range(U.shape[1] - 1):
                if keep[i, j] and keep[i + 1, j] and keep[i + 1, j + 1] and keep[i, j + 1]: bm.faces.new((vt(i, j), vt(i + 1, j), vt(i + 1, j + 1), vt(i, j + 1)))
        pezzo("coperta", bm, 0.004, 2, extra=lambda P, N, c: tinta_tes(P, N, c), spigoli=0.0, smusso=0.0, materia="tessuto", foglio=0.004)
        unisci("coperta", "paglia")
    else:
        coperta(ZTOP, SOTTO, x_c, cad_max() * 0.6, grinze=0.009)
    # cuscino: un sacchetto di paglia o un panno arrotolato
    xh = XA + 0.02 if FAM != "paglia_a_terra" else -L / 2 * 0.72
    pezzo("capezzale", tornio([(-W * 0.32, 0.0), (-W * 0.32, 0.05), (-W * 0.3, 0.065)] + [(z, 0.07 + 0.006 * math.sin(z * 17)) for z in np.linspace(-W * 0.27, W * 0.27, 8)] + [(W * 0.3, 0.065), (W * 0.32, 0.05), (W * 0.32, 0.0)], lati=20),
          0.005, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["sacco"], extra=lambda P, N, c: tinta_legno(P, N, c),
          posa=gira_y(xh + 0.07, 0.0, float(ZTOP(np.array([xh + 0.07]), np.array([0.0]))[0]) + 0.058))
    unisci("capezzale", SOTTO)
    difetto("coperta", f"coperta di {TESS.replace('_', ' ')} gettata sopra, niente lenzuola; un sacchetto di paglia per cuscino", "biancheria della scheda")
elif BIA in ("materasso_di_lana_lenzuola", "materasso_di_piuma_lenzuola_capezzale"):
    top_l = drappo("lenzuolo", XA, XB, YA, YB, ZTOP, (cad_max() * 0.55) if not DENTRO else 0.0, lati=LATI_C, colore=LENZ, unito=(SOTTO,), seme_d=1, z_min=zfloor,
)
    r_c = float(RR.uniform(0.08, 0.1)) if BIA == "materasso_di_piuma_lenzuola_capezzale" else 0.0
    fine_cuscini = XA + (2 * r_c + 0.01 if r_c else 0.0) + 0.01 + min(0.42, (XB - XA) * 0.25) + 0.03 * 1
    x_b = max(XA + (XB - XA) * float(RR.uniform(0.3, 0.38)), fine_cuscini + 0.05)
    top_c = coperta(top_l, "lenzuolo", x_b, cad_max() * (0.85 if FAM != "lettuccio_da_giorno" else 0.6))
    rv = drappo("risvolto", x_b - 0.004, x_b + float(RR.uniform(0.16, 0.24)), YA, YB, top_c, cad_max() * 0.4 if not DENTRO else 0.0, lati=LATI_C, alza=0.0012,
                colore=LENZ, unito=("coperta",), seme_d=5, z_min=zfloor, strato=2)
    XC = XA
    if BIA == "materasso_di_piuma_lenzuola_capezzale":
        xc_ = XA + r_c + 0.01; zc_ = float(top_l(np.array([xc_]), np.array([0.0]))[0]) + r_c - 0.006
        lc = (YB - YA) / 2 - 0.03
        pezzo("capezzale", tornio([(-lc, 0.0), (-lc, r_c * 0.7), (-lc + 0.02, r_c * 0.97)] + [(z, r_c) for z in np.linspace(-lc + 0.05, lc - 0.05, 6)] + [(lc - 0.02, r_c * 0.97), (lc, r_c * 0.7), (lc, 0.0)], lati=28),
              0.005, 2, smusso=0.0, spigoli=0.0, materia="tessuto", extra=lambda P, N, c: retinta(LENZ)(c), posa=gira_y(xc_, (YA + YB) / 2, zc_))
        unisci("capezzale", "lenzuolo"); XC = XA + 2 * r_c + 0.01
    cuscini(lambda X, Y: top_l(X, Y) - 0.0015, "lenzuolo", XC, h=0.14 if BIA != "materasso_di_lana_lenzuola" else 0.09, colore=LENZ)
    difetto("lenzuola", "lenzuolo che ricade dai lati, coperta dai piedi, risvolto del lenzuolo sopra la coperta" + (", capezzale e cuscini di piuma" if "piuma" in BIA else ", cuscini"), "biancheria della scheda")
elif BIA == "coltre_ricamata":
    top_l = drappo("lenzuolo", XA, XA + (XB - XA) * 0.42, YA, YB, ZTOP, 0.0, lati=(), colore=LENZ, unito=(SOTTO,), seme_d=1)
    def coltre_col(P, N, c):
        c = tinta_tes(P, N, c)
        b = np.minimum(np.minimum(P[:, 1] - YA, YB - P[:, 1]), XB - P[:, 0]); top_ = P[:, 2] > float(np.min(ZTOP(np.array([XA]), np.array([YA])))) - 0.01
        c = mescola(c, ((np.abs(b - 0.07) < 0.012) & top_).astype(float), TIN["oro"], 0.9)
        zl = float(np.min(ZTOP(np.array([XA]), np.array([YA])))) - cad_c * 0.98
        c = mescola(c, (np.abs(P[:, 2] - zl - 0.05) < 0.018).astype(float), TIN["oro"], 0.9)
        xm, ym = (XA + XB) / 2 + 0.15, (YA + YB) / 2
        med = np.abs(np.hypot((P[:, 0] - xm) / 0.32, (P[:, 1] - ym) / 0.24) - 1) < 0.06
        rete = (np.abs(((P[:, 0] + P[:, 1]) / 0.11) % 1 - 0.5) < 0.04) | (np.abs(((P[:, 0] - P[:, 1]) / 0.11) % 1 - 0.5) < 0.04)
        c = mescola(c, (med & top_).astype(float), TIN["oro"], 0.9)
        return mescola(c, rete.astype(float) * top_, TIN["oro"], 0.25)
    cad_c = fu() * 0.97
    top_c = drappo("coltre", XA + (XB - XA) * 0.3, XB, YA, YB, top_l, cad_c if not DENTRO else 0.0, lati=LATI_C, foglio=0.003, alza=0.0035, extra=coltre_col, grinze=0.0025,
                   unito=(SOTTO, "lenzuolo"), seme_d=2, z_min=Z0 + 0.012, strato=1)
    cuscini(lambda X, Y: top_l(X, Y) - 0.0015, "lenzuolo", XA, h=0.15, colore=LENZ)
    difetto("coltre", f"coltre di {TESS.replace('_', ' ')} ricamata d'oro (bordo, medaglione, rete) che ricade fin quasi a terra", "biancheria della scheda")
if PAGLIA_FUORI:       # fili di paglia che escono dalle cuciture del sacco
    bm = bmesh.new(); rr_p = R.caso("fili")
    n_f = int(25 + 60 * PAGLIA_FUORI) + (150 if FAM == "paglia_a_terra" else 0)
    for k in range(n_f):
        l_ = rr_p.uniform(0.05, 0.16); w_ = 0.0035
        if FAM == "paglia_a_terra":     # dal bordo del mucchio verso fuori, posati a terra
            t = rr_p.uniform(0, 2 * math.pi); x0_ = math.cos(t) * L / 2 * 0.9; y0_ = math.sin(t) * W / 2 * 0.9
            a = t + rr_p.normal(0, 0.6); d = np.array([math.cos(a), math.sin(a), 0.0])
            o_ = np.array([x0_, y0_, float(zmucchio(np.array([x0_]), np.array([y0_]))[0]) + 0.001]); fine_ = o_ + d * l_; fine_[2] = Z0 + 0.0015
        else:                            # dalla cucitura alta del sacco, verso fuori e in giù
            x0_ = rr_p.uniform(XA + 0.05, XB - 0.05); lato = -1 if rr_p.random() < 0.5 else 1; y0_ = (YA if lato < 0 else YB) - lato * 0.002
            o_ = np.array([x0_, y0_, float(ZTOP(np.array([x0_]), np.array([y0_]))[0]) - 0.002])
            a = rr_p.normal(0, 0.7); d = np.array([math.sin(a), lato * math.cos(a), -0.6]); d /= np.linalg.norm(d); fine_ = o_ + d * l_ * 0.6
        lin_ = retta(o_, fine_, 0.004); q_ = np.cross(fine_ - o_, [0, 0, 1.0]); q_ = q_ / (np.linalg.norm(q_) + 1e-9) * w_ / 2
        va_ = [bm.verts.new(tuple(p - q_)) for p in lin_]; vb_ = [bm.verts.new(tuple(p + q_)) for p in lin_]
        for i in range(len(lin_) - 1): bm.faces.new((va_[i], va_[i + 1], vb_[i + 1], vb_[i]))
    bm.normal_update()
    pezzo("fili_di_paglia", bm, 0.002, 0, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["paglia"], foglio=0.0012,
          extra=lambda P, N, c: mescola(c, smooth(0.0, 1.0, rumore(P, 40, 3, 71)), TIN["paglia_scura"], 0.5))
    unisci("fili_di_paglia", "paglia" if FAM == "paglia_a_terra" else ("pagliericcio" if FAM == "pagliericcio_arrotolabile" else "materasso"))
    difetto("paglia", "fili di paglia che escono dal sacco e sparsi a terra", "segno «paglia che esce» (usura)")

# ---------------------------------------------------------------- cortine, cielo, aste
TOP_TESSILE = float(np.max(ZTOP(np.linspace(XA, XB, 9), np.zeros(9)))) + 0.08
if FAM == "letto_a_baldacchino":
    zc0 = HB - 0.12; ext_c = 0.1
    xc0, xc1, yc0, yc1 = -L / 2 - ext_c, L / 2 + ext_c, -W / 2 - ext_c, W / 2 + ext_c
    for nome, (a, b, c_, d) in (("cornice_davanti", (xc0, xc1, yc0, yc0 + 0.06)), ("cornice_dietro", (xc0, xc1, yc1 - 0.06, yc1)),
                                 ("cornice_testa", (xc0, xc0 + 0.06, yc0 + 0.06, yc1 - 0.06)), ("cornice_piedi", (xc1 - 0.06, xc1, yc0 + 0.06, yc1 - 0.06))):
        legno_(nome, scatola(a, b, c_, d, zc0, HB), 0 if "davanti" in nome or "dietro" in nome else 1, smusso=0.006)
        unisci(nome, "mensola_*")
    for k, (x, y) in enumerate(((-L / 2 + G / 2, -W / 2 + G / 2), (-L / 2 + G / 2, W / 2 - G / 2), (L / 2 - G / 2, -W / 2 + G / 2), (L / 2 - G / 2, W / 2 - G / 2))):
        legno_(f"mensola_{k + 1}", scatola(min(x, x + np.sign(x) * ext_c * 1.1) - 0.03, max(x, x + np.sign(x) * ext_c * 1.1) + 0.03,
                                            min(y, y + np.sign(y) * ext_c * 1.1) - 0.03, max(y, y + np.sign(y) * ext_c * 1.1) + 0.03, zc0 - 0.03, zc0), 0)
        unisci(f"mensola_{k + 1}", f"colonna_{k + 1}")
    # cielo: panno teso sopra la cornice; balza tutt'intorno con frangia
    bm = bmesh.new(); xs_ = np.arange(xc0, xc1 + 1e-9, 0.02); ys_ = np.arange(yc0, yc1 + 1e-9, 0.02)
    gr_ = [[bm.verts.new((float(x), float(y), HB + 0.0005 - 0.012 * math.sin(math.pi * (x - xc0) / (xc1 - xc0)) * math.sin(math.pi * (y - yc0) / (yc1 - yc0)) * 0)) for y in ys_] for x in xs_]
    for i in range(len(xs_) - 1):
        for j in range(len(ys_) - 1): bm.faces.new((gr_[i][j], gr_[i + 1][j], gr_[i + 1][j + 1], gr_[i][j + 1]))
    bm.normal_update()
    pezzo("cielo", bm, 0.004, 2, spigoli=0.0, smusso=0.0, materia="tessuto", foglio=0.002, extra=lambda P, N, c: tinta_tes(P, N, c)); unisci("cielo", "cornice_*")
    hb_ = R.misura("cielo_balza"); per = [(xc0 - 0.0025, yc0 - 0.0025), (xc1 + 0.0025, yc0 - 0.0025), (xc1 + 0.0025, yc1 + 0.0025), (xc0 - 0.0025, yc1 + 0.0025)]
    pts = np.concatenate([retta((*per[i], 0), (*per[(i + 1) % 4], 0), 0.005)[:-1] for i in range(4)] + [np.array([[*per[0], 0]])])
    s_l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    bm = bmesh.new(); nzb = 14; col_ = []
    for p_, s in zip(pts, s_l):
        lob = hb_ * (0.78 + 0.22 * abs(math.sin(math.pi * s / 0.16)))       # smerli
        col_.append([bm.verts.new((float(p_[0]), float(p_[1]), HB + 0.004 - lob * t)) for t in np.linspace(0, 1, nzb + 6)])
    for i in range(len(col_) - 1):
        for j in range(nzb + 5): bm.faces.new((col_[i][j], col_[i + 1][j], col_[i + 1][j + 1], col_[i][j + 1]))
    bm.normal_update()
    if np.dot(np.array(next(iter(bm.faces)).normal), [0, -1, 0]) < 0:
        for f in bm.faces: f.normal_flip()
    def balza_col(P, N, c):
        c = tinta_tes(P, N, c); z_ = HB - P[:, 2]
        c = mescola(c, (np.abs(z_ - 0.04) < 0.012).astype(float), TIN["oro"], 0.9)
        return mescola(c, smooth(hb_ * 0.7, hb_ * 0.78, z_) * (0.5 + 0.5 * (np.sin(P[:, 0] * 900 + P[:, 1] * 900) > 0)), TIN["oro"], 0.85)
    pezzo("balza", bm, 0.004, 2, spigoli=0.0, smusso=0.0, materia="tessuto", foglio=0.0018, extra=balza_col); unisci("balza", "cornice_*")
    difetto("cielo", f"cielo di {TESS.replace('_', ' ')} sulla cornice, balza a smerli con frangia d'oro", "baldacchino (coerenza tessili_coordinati)")
    Y_ASTA = W / 2 + 0.07; X_ASTA = L / 2 + 0.07; Z_ASTA = zc0 - 0.03 - 0.0105
    def asta(nome, a, b):
        filo(nome, tubo(retta(a, b, 0.005), 0.011), FER["base"]); unisci(nome, "mensola_*")
elif ASTE:
    def asta(nome, a, b):
        filo(nome, tubo(retta(a, b, 0.005), 0.014), FER["base"]); unisci(nome, "staffa_*")
    Y_ASTA = W / 2 + 0.08; X_ASTA = L / 2 + 0.08; Z_ASTA = H_ASTE - 0.06
    pali = [(hx, fy), (hx, ry), (fx, fy), (fx, ry)] if CORT == "cortine_su_tre_lati" else [(hx, fy), (fx, fy)]
    for k, (x, y) in enumerate(pali):          # staffe di ferro dal palo all'asta
        tx = x + np.sign(x) * (X_ASTA - abs(x)) if CORT == "cortine_su_tre_lati" else x
        for j, (a, b) in enumerate((((x, y, Z_ASTA), (x, np.sign(y) * Y_ASTA, Z_ASTA)), ((x, y, Z_ASTA), (tx, y, Z_ASTA)))):
            if CORT == "una_tenda" and j == 1: continue
            if CORT == "cortine_su_tre_lati" and j == 1 and x < 0: continue
            filo(f"staffa_{k + 1}_{j}", tubo(retta(a, b, 0.004), 0.009), FER["base"])
            unisci(f"staffa_{k + 1}_{j}", "gamba_*")
z_bot = Z0 + 0.02
if CORT != "nessuna" and FAM != "letto_chiuso_ad_armadio":
    q = float(RR.uniform(0.3, 0.45))
    if CORT == "una_tenda":
        asta("asta_davanti", (hx, -Y_ASTA, Z_ASTA), (fx, -Y_ASTA, Z_ASTA))
        tenda("tenda", (hx, -Y_ASTA, Z_ASTA - 0.012), (fx, -Y_ASTA, Z_ASTA - 0.012), (0, -1, 0), Z_ASTA - 0.012, z_bot, raccolta=0, quota=0.4, unito=("asta_davanti",))
        difetto("cortine", "una tenda sull'asta davanti, raccolta verso la testa", "cortine della scheda")
    else:
        lati_t = [("davanti", (-X_ASTA, -Y_ASTA), (X_ASTA, -Y_ASTA), (0, -1, 0)), ("dietro", (-X_ASTA, Y_ASTA), (X_ASTA, Y_ASTA), (0, 1, 0)),
                  ("piedi", (X_ASTA, -Y_ASTA), (X_ASTA, Y_ASTA), (1, 0, 0))]
        if CORT == "cielo_e_cortine_complete": lati_t.append(("testa", (-X_ASTA, -Y_ASTA), (-X_ASTA, Y_ASTA), (-1, 0, 0)))
        for k, (nm, a, b, f_) in enumerate(lati_t):
            asta(f"asta_{nm}", (*a, Z_ASTA), (*b, Z_ASTA))
            if nm == "testa":        # dossale: telo chiuso dietro la testata
                tenda(f"tenda_{nm}", (a[0], a[1], Z_ASTA - 0.012), (b[0], b[1], Z_ASTA - 0.012), f_, Z_ASTA - 0.012, z_bot, raccolta=None, unito=(f"asta_{nm}",), seme_t=k)
                continue
            m_ = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            for j, (pa, pb, rac) in enumerate(((a, m_, 0), (m_, b, 1))):
                tenda(f"tenda_{nm}_{j + 1}", (pa[0], pa[1], Z_ASTA - 0.012), (pb[0], pb[1], Z_ASTA - 0.012), f_, Z_ASTA - 0.012, z_bot, raccolta=rac,
                      quota=float(RR.uniform(0.35, 0.55)), unito=(f"asta_{nm}",), seme_t=10 * k + j)
        difetto("cortine", {"cortine_su_tre_lati": "cortine su tre lati appese alle aste, raccolte verso gli angoli",
                            "cielo_e_cortine_complete": "cortine tutt'intorno sotto il cielo, raccolte alle colonne; telo chiuso dietro la testata"}[CORT], "cortine della scheda")
elif CORT == "una_tenda" and FAM == "letto_chiuso_ad_armadio":
    za = Zt - 0.025; ya_ = y0c + TB + 0.03
    filo("asta_davanti", tubo(retta((x0c + TB, ya_, za), (x1c - TB, ya_, za), 0.005), 0.01), FER["base"])
    unisci("asta_davanti", "fianco_*")
    tenda("tenda", (x0c + TB, ya_ + 0.012, za - 0.012), (x1c - TB, ya_ + 0.012, za - 0.012), (0, -1, 0), za - 0.012, TOP_TESSILE + 0.05, raccolta=1, quota=0.45, unito=("asta_davanti",))
    difetto("cortine", "una tenda dentro l'apertura dell'armadio, raccolta da un lato", "cortine della scheda")
if ASTE: difetto("aste", f"aste alte {H_ASTE - Z0:.2f} m prolungate dagli angoli per reggere {'la tenda' if CORT == 'una_tenda' else 'le cortine'}", "coerenza baldacchino_e_cortine: le cortine vogliono qualcosa che le regga")

# ---------------------------------------------------------------- posizione
XMIN, XMAX = -L / 2, L / 2
if FAM == "letto_chiuso_ad_armadio": XMIN, XMAX = x0c, x1c
cassa_dove = "piedi"
if POS == "camera_propria":
    # lo scendiletto passa un poco sotto il letto: ci posa una gamba o il bordo della cassa
    for xr_ in ([fx - 0.3] if FAM in ("letto_a_telaio_con_testata", "letto_a_baldacchino", "letto_estraibile_carriola") else []) + [0.0]:
        fr_ = contatto("y", -1, xr_ - 0.55, xr_ + 0.55, Z0 - 0.01, Z0 + 0.012)
        if fr_ is not None: break
    yr0 = (fr_ if fr_ is not None else -W / 2) + 0.05
    bm = bmesh.new(); xs_ = np.arange(xr_ - 0.55, xr_ + 0.55 + 1e-9, 0.012); ys_ = np.arange(yr0 - 0.65, yr0 + 1e-9, 0.012)
    gr_ = [[bm.verts.new((float(x), float(y), Z0 + 0.0008 + 0.002 * math.sin(x * 23 + y * 7))) for y in ys_] for x in xs_]
    for i in range(len(xs_) - 1):
        for j in range(len(ys_) - 1): bm.faces.new((gr_[i][j], gr_[i + 1][j], gr_[i + 1][j + 1], gr_[i][j + 1]))
    bm.normal_update()
    def tappeto(P, N, c):
        c = mescola(c, np.ones(len(P)), TIN["stoffa_scendiletto"], 0.9)
        b = np.minimum(0.55 - np.abs(P[:, 0] - xr_), np.minimum(P[:, 1] - (yr0 - 0.65), yr0 - P[:, 1]))
        c = mescola(c, ((b > 0.04) & (b < 0.07)).astype(float), LINO["base"], 0.7)
        return mescola(c, (np.abs(((P[:, 0] / 0.05) % 1) - 0.5) < 0.1).astype(float) * (b > 0.07), COL["sporco"], 0.25)
    pezzo("scendiletto", bm, 0.004, 2, spigoli=0.0, smusso=0.0, materia="oggetto", colore=TIN["stoffa_scendiletto"], foglio=0.006, extra=tappeto)
    difetto("posizione", "camera propria: scendiletto davanti al letto", "posizione della scheda")
elif POS == "angolo_della_stanza_unica":
    difetto("posizione", "stanza unica col focolare: fumo sulle parti alte del legno e sui panni", "posizione della scheda")
elif POS == "soppalco":
    dx0, dx1 = XMIN - 0.3, XMAX + (0.95 if VIC == "cassa_ai_piedi" else 0.3); dy0, dy1 = -W / 2 - 0.8, W / 2 + 0.2
    if FAM == "letto_chiuso_ad_armadio": dy0, dy1 = y0c - 0.8, y1c + 0.15
    nas = int((dy1 - dy0) / 0.2) + 1; ys_ = np.linspace(dy0, dy1, nas + 1)
    for k in range(nas):
        legno_(f"assito_{k + 1}", scatola(dx0, dx1, ys_[k] + 0.0015, ys_[k + 1] - 0.0015, Z0 - 0.035, Z0), 0, spig=0.0009, vox=0.008)
        unisci(f"assito_{k + 1}", "travetto_*")
    njo = int((dx1 - dx0) / 0.6) + 2
    for k, x in enumerate(np.linspace(dx0 + 0.06, dx1 - 0.06, njo)):
        legno_(f"travetto_{k + 1}", scatola(x - 0.04, x + 0.04, dy0, dy1, Z0 - 0.035 - 0.13, Z0 - 0.035), 1, spig=0.002)
        unisci(f"travetto_{k + 1}", "trave_*")
    for k, y in enumerate((dy0 + 0.08, dy1 - 0.08)):
        legno_(f"trave_{k + 1}", scatola(dx0 - 0.05, dx1 + 0.05, y - 0.08, y + 0.08, Z0 - 0.165 - 0.2, Z0 - 0.165), 0, spig=0.003)
        unisci(f"trave_{k + 1}", "palo_*")
        for j, x in enumerate((dx0 + 0.07, dx1 - 0.07)):
            legno_(f"palo_{k + 1}_{j + 1}", scatola(x - 0.07, x + 0.07, y - 0.07, y + 0.07, 0.0, Z0 - 0.365), 2, spig=0.003)
    # scala a pioli appoggiata al bordo davanti (non fa da appoggio ai vicini)
    n_ost = len(OST_BOX)
    xl = (dx0 + dx1) / 2 + 0.2; kk = 0.28; yb_ = dy0 - 0.022 - kk * (Z0 - 0.02); yt_ = yb_ + kk * (Z0 + 0.45)
    for s_, dxs in (("a", -0.2), ("b", 0.2)):
        legno_(f"scala_staggio_{s_}", tubo(retta((xl + dxs, yb_, 0.0), (xl + dxs, yt_, Z0 + 0.45), 0.01), 0.025, giri=8), 2, spig=0.002)
        unisci(f"scala_staggio_{s_}", "assito_1")
    for j, t in enumerate(np.arange(0.12, 0.93, 0.3 / (Z0 + 0.45))):
        y_ = yb_ + (yt_ - yb_) * t; z_ = (Z0 + 0.45) * t
        legno_(f"scala_piolo_{j + 1}", tubo(retta((xl - 0.215, y_, z_), (xl + 0.215, y_, z_), 0.008), 0.016, giri=8), 0, spig=0.001)
        unisci(f"scala_piolo_{j + 1}", "scala_staggio_*")
    del OST_BOX[n_ost:]
    difetto("posizione", f"sul soppalco a {Z0:.2f} m: assito su travetti e travi, scala a pioli", "posizione della scheda")
elif POS == "nicchia_o_armadio" and FAM != "letto_chiuso_ad_armadio":
    top_ = max(Z0 + 1.95, (HB if FAM == "letto_a_baldacchino" else 0) + 0.15, (H_ASTE + 0.1) if ASTE else 0)
    # il letto è spinto contro il fondo e il fianco di testa dell'alcova: le tavole toccano ciò che sporge di più
    yb2 = max([b[3] for b in OST_BOX] + [float(P[:, 1].max()) for P in OST_PTS if len(P)]) - 0.002
    xh2 = min([b[0] for b in OST_BOX] + [float(P[:, 0].min()) for P in OST_PTS if len(P)]) + 0.002
    yf = -W / 2 - 0.3 - (0.08 if CORT != "nessuna" else 0); xm_ = max(L / 2 + 0.05 + (0.12 if CORT != "nessuna" else 0), -xh2)
    legno_("alcova_fondo", scatola(xh2, xm_, yb2, yb2 + 0.025, Z0, top_), 2, spig=0.0008, vox=0.008)
    legno_("alcova_testa", scatola(xh2 - 0.025, xh2, yf, yb2 + 0.025, Z0, top_), 2, spig=0.0008, vox=0.008)
    legno_("alcova_piedi", scatola(xm_, xm_ + 0.025, yf, yb2 + 0.025, Z0, top_), 2, spig=0.0008, vox=0.008)
    legno_("alcova_architrave", scatola(xh2 - 0.025, xm_ + 0.025, yf, yf + 0.06, top_ - 0.2, top_), 0, smusso=0.006)
    for p_ in ("alcova_testa", "alcova_piedi"): unisci(p_, "alcova_fondo")
    unisci("alcova_architrave", "alcova_testa")
    cassa_dove = "davanti"
    difetto("posizione", "alcova di tavole: fondo, due fianchi e architrave", "posizione della scheda")
elif POS == "nicchia_o_armadio": difetto("posizione", "l'armadio stesso è la nicchia del letto", "posizione della scheda")
if FAM == "letto_chiuso_ad_armadio": cassa_dove = "davanti"
if POS == "camera_propria" and VIC == "sgabello_per_salire": pass

# ---------------------------------------------------------------- vicini: ognuno si appoggia a ciò che incontra per primo
LEGS = FAM in ("letto_a_telaio_con_testata", "letto_a_baldacchino", "letto_estraibile_carriola")
def davanti(semilargo, parti, preferiti):
    """Primo posto (centro x) dove l'oggetto, spinto verso il letto da davanti, tocca qualcosa; torna x e la y del suo retro.
    parti = [(z0, z1, sporgenza)]: fasce di quota dell'oggetto e quanto sporgono oltre il retro (coperchio, dondoli)."""
    for xc in preferiti:
        lim = []
        for pa in parti:          # (z0, z1, sporgenza[, [(dx0, dx1), ...] fasce in x dove c'è davvero materia])
            z0, z1, sp = pa[:3]
            for dx0, dx1 in (pa[3] if len(pa) > 3 else [(-semilargo, semilargo)]):
                c = contatto("y", -1, xc + dx0, xc + dx1, max(z0, Z0 + 0.001), z1)
                if c is not None: lim.append(c - sp)
        if lim: return xc, min(lim) + 0.002
    return preferiti[0], (y0c if FAM == "letto_chiuso_ad_armadio" else -W / 2) - 0.2
XM_ = (XMIN + XMAX) / 2
if VIC == "cassa_ai_piedi":
    lc, pc, hc = 0.75, 0.42, 0.48
    if FAM == "letto_chiuso_ad_armadio": lc, pc, hc = min(1.1, Lc * 0.6), 0.42, max(0.3, ZR - Z0 - 0.02)
    if cassa_dove == "piedi":
        ly_ = min(lc, W * 0.85); lx_ = pc; cy = 0.0
        lim = [c + sp for (z0, z1, sp, hw) in ((Z0 + 0.001, Z0 + hc - 0.03, 0.0, ly_ / 2), (Z0 + hc - 0.03, Z0 + hc, 0.012, ly_ / 2 + 0.012))
               for c in [contatto("x", 1, -hw, hw, z0, z1)] if c is not None]
        cx = (max(lim) - 0.002 if lim else XMAX + 0.1) + pc / 2
    else:
        lx_, ly_ = lc, pc; cx, yf_ = davanti(lc / 2 + 0.012, [(Z0, Z0 + hc - 0.03, 0.0), (Z0 + hc - 0.03, Z0 + hc, 0.012)], [XM_, XM_ + 0.3, XM_ - 0.3]); cy = yf_ - pc / 2
    t_ = 0.022
    legno_("cassa_corpo_davanti", scatola(cx - lx_ / 2, cx + lx_ / 2, cy - ly_ / 2, cy - ly_ / 2 + t_, Z0, Z0 + hc - 0.03), 0)
    legno_("cassa_corpo_dietro", scatola(cx - lx_ / 2, cx + lx_ / 2, cy + ly_ / 2 - t_, cy + ly_ / 2, Z0, Z0 + hc - 0.03), 0)
    legno_("cassa_corpo_sx", scatola(cx - lx_ / 2, cx - lx_ / 2 + t_, cy - ly_ / 2 + t_, cy + ly_ / 2 - t_, Z0, Z0 + hc - 0.03), 1)
    legno_("cassa_corpo_dx", scatola(cx + lx_ / 2 - t_, cx + lx_ / 2, cy - ly_ / 2 + t_, cy + ly_ / 2 - t_, Z0, Z0 + hc - 0.03), 1)
    legno_("cassa_coperchio", scatola(cx - lx_ / 2 - 0.012, cx + lx_ / 2 + 0.012, cy - ly_ / 2 - 0.012, cy + ly_ / 2 + 0.012, Z0 + hc - 0.03, Z0 + hc), 0, smusso=0.004)
    for p_ in ("davanti", "dietro", "sx", "dx"): unisci(f"cassa_corpo_{p_}", "cassa_corpo_*")
    unisci("cassa_coperchio", "cassa_corpo_*")
    for k, s in enumerate((-0.3, 0.3)):
        if cassa_dove == "piedi": a_, b_ = (cx - lx_ / 2 - 0.013, cy + s * ly_, Z0 + hc + 0.0005), (cx + lx_ / 2 + 0.013, cy + s * ly_, Z0 + hc + 0.0005)
        else: a_, b_ = (cx + s * lx_, cy - ly_ / 2 - 0.013, Z0 + hc + 0.0005), (cx + s * lx_, cy + ly_ / 2 + 0.013, Z0 + hc + 0.0005)
        pts = retta(a_, b_, 0.005)
        bm = bmesh.new(); r_ = []
        for p_ in pts:
            d_ = np.array([0, 0.012, 0]) if cassa_dove == "piedi" else np.array([0.012, 0, 0])
            r_.append([bm.verts.new(tuple(p_ + d_ * f)) for f in (-1, -0.33, 0.33, 1)])
        for i in range(len(r_) - 1):
            for j in range(3): bm.faces.new((r_[i][j], r_[i + 1][j], r_[i + 1][j + 1], r_[i][j + 1]))
        bm.normal_update()
        if next(iter(bm.faces)).normal.z < 0:
            for f in bm.faces: f.normal_flip()
        pezzo(f"cassa_cerniera_{k + 1}", bm, 0.0015, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=FER["base"], foglio=0.003)
        unisci(f"cassa_cerniera_{k + 1}", "cassa_coperchio")
    difetto("vicini", "cassa di tavole " + ("ai piedi del letto" if cassa_dove == "piedi" else "davanti al letto") + ", due bandelle di ferro", "vicini della scheda")
elif VIC == "sgabello_per_salire":
    hs_ = min(0.3, max(0.16, (ZR - Z0) * 0.55))
    xs0, yf_ = davanti(0.25, [(Z0 + hs_ - 0.03, Z0 + hs_, 0.0), (Z0, Z0 + hs_ - 0.03, -0.02, [(-0.212, -0.188), (0.188, 0.212)])], [XM_, XM_ + 0.4, XM_ - 0.4] + ([fx - 0.2, hx + 0.2] if LEGS else []))
    ys0 = yf_ - 0.15
    legno_("sgabello_piano", scatola(xs0 - 0.25, xs0 + 0.25, ys0 - 0.15, ys0 + 0.15, Z0 + hs_ - 0.03, Z0 + hs_), 0, smusso=0.004)
    for k, x in enumerate((xs0 - 0.2, xs0 + 0.2)):
        cont = [(ys0 - 0.13, Z0), (ys0 - 0.07, Z0), (ys0 - 0.05, Z0 + 0.06), (ys0 + 0.05, Z0 + 0.06), (ys0 + 0.07, Z0), (ys0 + 0.13, Z0), (ys0 + 0.13, Z0 + hs_ - 0.03), (ys0 - 0.13, Z0 + hs_ - 0.03)]
        legno_(f"sgabello_fianco_{k + 1}", tavola_yz(cont, x - 0.012, x + 0.012), 2); unisci(f"sgabello_fianco_{k + 1}", "sgabello_piano")
    unisci("sgabello_piano", "sgabello_fianco_*")
    difetto("vicini", f"sgabello alto {hs_ * 100:.0f} cm per salire sul letto, accostato al letto", "vicini della scheda: il letto è alto")
elif VIC == "vaso_da_notte":
    xv, yf_ = davanti(0.105, [(Z0 + 0.15, Z0 + 0.17, 0.0, [(-0.02, 0.02)]), (Z0 + 0.01, Z0 + 0.15, -0.006, [(-0.02, 0.02)])], ([hx, fx] if LEGS else []) + [XMIN + (XMAX - XMIN) * 0.3, XM_, XMAX - 0.3])
    yv = yf_ - 0.105
    prof = [(0, 0.0), (0, 0.07), (0.01, 0.085), (0.06, 0.1), (0.12, 0.095), (0.15, 0.085), (0.155, 0.1), (0.165, 0.105), (0.17, 0.095), (0.16, 0.08), (0.03, 0.08), (0.03, 0.0)]
    def vaso_col(P, N, c):
        return mescola(mescola(c, np.ones(len(P)), TIN["terracotta"], 0.9), smooth(0.05, 0.09, P[:, 2]), TIN["ceramica_verde"], 0.9)
    pezzo("vaso_da_notte", tornio(prof, lati=28), 0.002, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["terracotta"], extra=vaso_col,
          posa=lambda P: np.c_[P[:, 0] + xv, P[:, 1] + yv, P[:, 2] + Z0])
    pts = [(xv - 0.088 - 0.032 * math.cos(t), yv, Z0 + 0.097 + 0.032 * math.sin(t)) for t in np.linspace(-1.35, 1.35, 40)]
    filo("vaso_ansa", tubo(pts, 0.009), TIN["ceramica_verde"]); unisci("vaso_ansa", "vaso_da_notte")
    difetto("vicini", "vaso da notte invetriato accanto al letto", "vicini della scheda")
elif VIC == "culla":
    lq, wq, hq = 0.85, 0.42, 0.3; zq0 = Z0 + 0.09
    xq, yf_ = davanti(lq / 2, [(Z0 + 0.06, zq0 + 0.03, 0.08, [(-lq / 2 + 0.035, -lq / 2 + 0.065), (lq / 2 - 0.065, lq / 2 - 0.035)]), (zq0 + 0.03, zq0 + hq + 0.12, 0.0)], [XMIN + (XMAX - XMIN) * 0.62, XM_] + ([fx - lq / 2 + 0.05] if LEGS else []))
    yq = yf_ - wq / 2
    for k, x in enumerate((xq - lq / 2 + 0.05, xq + lq / 2 - 0.05)):
        cont = [(yq - wq / 2 - 0.08 + (wq + 0.16) * t, Z0 + 0.06 * (2 * t - 1) ** 2) for t in np.linspace(0, 1, 20)] + \
               [(yq + wq / 2 + 0.08, zq0 + 0.03), (yq - wq / 2 - 0.08, zq0 + 0.03)]
        legno_(f"culla_dondolo_{k + 1}", tavola_yz(cont, x - 0.015, x + 0.015), 1)
    legno_("culla_fondo", scatola(xq - lq / 2, xq + lq / 2, yq - wq / 2, yq + wq / 2, zq0 + 0.03, zq0 + 0.05), 0)
    for k, (a, b, c_, d) in enumerate(((xq - lq / 2, xq + lq / 2, yq - wq / 2, yq - wq / 2 + 0.018), (xq - lq / 2, xq + lq / 2, yq + wq / 2 - 0.018, yq + wq / 2),
                                       (xq - lq / 2, xq - lq / 2 + 0.018, yq - wq / 2, yq + wq / 2), (xq + lq / 2 - 0.018, xq + lq / 2, yq - wq / 2, yq + wq / 2))):
        zt_ = zq0 + hq + (0.12 if k == 2 else 0.0)
        legno_(f"culla_sponda_{k + 1}", scatola(a, b, c_, d, zq0 + 0.03, zt_), 0 if k < 2 else 1)
        unisci(f"culla_sponda_{k + 1}", "culla_fondo", "culla_sponda_*")
    unisci("culla_fondo", "culla_dondolo_*"); unisci("culla_dondolo_1", "culla_fondo"); unisci("culla_dondolo_2", "culla_fondo")
    bm, ztq = imbottito(xq - lq / 2 + 0.02, xq + lq / 2 - 0.02, yq - wq / 2 + 0.02, yq + wq / 2 - 0.02, zq0 + 0.05, 0.06, p=6, seme=SEME_P + 81)
    soffice("culla_materassino", bm, materia="tessuto", extra=lambda P, N, c: retinta(LENZ)(c)); unisci("culla_materassino", "culla_fondo")
    drappo("culla_copertina", xq - lq / 2 + 0.25, xq + lq / 2 - 0.02, yq - wq / 2 + 0.02, yq + wq / 2 - 0.02, ztq, 0.0, lati=(), foglio=0.003, extra=lambda P, N, c: tinta_tes(P, N, c),
           unito=("culla_materassino",), seme_d=9)
    difetto("vicini", "culla a dondolo accostata al letto, materassino e copertina", "vicini della scheda")

# ---------------------------------------------------------------- registro e cose che non si applicano
if FAM == "letto_chiuso_ad_armadio" and POS == "nicchia_o_armadio": pass
if A_TERRA and VIC == "sgabello_per_salire": non_si_applica("vicini", "giaciglio a terra: niente da salire")
LATO_P = None
