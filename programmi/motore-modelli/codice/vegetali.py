# Libreria comune dei vegetali (alberi, conifere, cespugli) della libreria di regole (25/12).
# Thread «Creare alberi e cespugli del villaggio». Solo geometria e colori: i numeri stanno in regole/<pezzo>.json.
#   rumore locale senza periodicità, crescita a colonizzazione dello spazio dentro un involucro di chioma,
#   raggi col modello a tubi (regola di Leonardo, E111-R07), piede allargato (E111-R01/R02), tubi con corteccia
#   in rilievo, foglie a rametti, erba/terra al piede, esportazione in Blender raggruppata per materiale.
import numpy as np
from scipy.ndimage import map_coordinates
from scipy.spatial import cKDTree

# ---------------------------------------------------------------- rumore
class Rumore:
    """Rumore a valori 3D su una griglia casuale interpolata, valido nel riquadro [lo, hi] a frequenza f (celle/m)."""
    def __init__(self, rng, lo, hi, f):
        self.lo = np.asarray(lo, float); self.f = f
        n = np.ceil((np.asarray(hi, float) - self.lo) * f).astype(int) + 5
        self.g = rng.normal(size=tuple(np.maximum(n, 5))).astype(np.float32)
    def __call__(self, P):
        c = ((np.asarray(P, float) - self.lo) * self.f + 2.0).T
        return map_coordinates(self.g, c, order=3, mode="nearest") / 0.62

def rumore_punti(rng, P, f):
    P = np.asarray(P, float)
    if len(P) == 0: return np.zeros(0)
    return Rumore(rng, P.min(0), P.max(0), f)(P)

# ---------------------------------------------------------------- scelte dalle schede delle variabili
def pesi_variabile(var, scale):
    """Pesi dei valori di una variabile della scheda: frequenza × «sposta» delle scale del contesto (gradino assente = 1)."""
    out = {}
    for x in var["valori"]:
        w = x.get("frequenza", 0.0)
        for sc, grad in (scale or {}).items():
            f = x.get("sposta", {}).get(sc, {})
            if grad in f: w *= f[grad]
        out[x["id"]] = w
    return out

def estrai(rng, pesi, ammessi=None, escludi=()):
    ids = [k for k in pesi if (ammessi is None or k in ammessi) and k not in escludi and pesi[k] > 0]
    if not ids: ids = [k for k in pesi if k not in escludi] or list(pesi)
    p = np.array([max(pesi.get(k, 0.0), 1e-9) for k in ids]); return ids[int(rng.choice(len(ids), p=p / p.sum()))]

def variabile(sv, sez, vid):
    return next(v for v in sv["sezioni"][sez] if v["id"] == vid)

# ---------------------------------------------------------------- grafo dei rami
class Grafo:
    def __init__(self):
        self.P = []; self.par = []; self.tipo = []      # tipo: 0 fusto, 1 ramo, 2 radice
    def nodo(self, p, par, tipo=1):
        self.P.append(np.asarray(p, float)); self.par.append(par); self.tipo.append(tipo); return len(self.P) - 1
    def array(self):
        return np.array(self.P), np.array(self.par), np.array(self.tipo)

def figli_di(par):
    F = [[] for _ in par]
    for i, p in enumerate(par):
        if p >= 0: F[p].append(i)
    return F

def colonizza(G, attrattori, passo, raggio_inf, raggio_kill, rng, tropismo=(0, 0, 0), storto=0.0, max_iter=400,
              sorgenti=None, peso_tropismo=0.0, alto_max=None):
    """Colonizzazione dello spazio (Runions 2007): ogni attrattore tira il nodo più vicino entro raggio_inf;
    il nodo cresce di un passo verso la media delle direzioni (+ tropismo, + zig-zag «storto»)."""
    A = np.asarray(attrattori, float); trop = np.asarray(tropismo, float)
    attivi = set(sorgenti) if sorgenti is not None else None
    vivi = np.ones(len(A), bool)
    for it in range(max_iter):
        if not vivi.any(): break
        P = np.array(G.P); idx = np.arange(len(P))
        if attivi is not None:
            idx = np.array(sorted(attivi));
        tree = cKDTree(P[idx]); Av = A[vivi]
        d, j = tree.query(Av, distance_upper_bound=raggio_inf)
        ok = np.isfinite(d)
        if not ok.any(): break
        jj = idx[j[ok]]; dv = Av[ok] - P[jj]; dv /= np.linalg.norm(dv, axis=1, keepdims=True) + 1e-9
        somma = {}
        for n, v in zip(jj, dv): somma.setdefault(int(n), []).append(v)
        nuovi = []
        for n, vs in somma.items():
            v = np.mean(vs, 0); nv = np.linalg.norm(v)
            if nv < 1e-6: v = rng.normal(size=3); nv = np.linalg.norm(v)
            v = v / nv + peso_tropismo * trop
            if storto: v = v + rng.normal(size=3) * storto
            v /= np.linalg.norm(v) + 1e-9
            q = P[n] + v * passo
            if alto_max is not None: q[2] = min(q[2], alto_max)
            # niente doppioni: se un figlio del nodo sta già quasi lì, salta
            nuovi.append((n, q))
        aggiunti = 0
        for n, q in nuovi:
            k = G.nodo(q, n, 1); aggiunti += 1
            if attivi is not None: attivi.add(k)
        P = np.array(G.P)
        tree2 = cKDTree(P[-aggiunti:]) if aggiunti else None
        if tree2 is not None:
            dd, _ = tree2.query(A, distance_upper_bound=raggio_kill)
            vivi &= ~np.isfinite(dd)
        if aggiunti == 0: break
    return G

def raggi_tubi(par, r_punta, leo=1.0, esponente=2.0):
    """Modello a tubi: d_padre^e = Σ d_figli^e / leo (Leonardo, E111-R07: Σd²/d² 0,67-1,40 alla prima divisione).
    Lungo un tratto senza divisioni il raggio resta (poi si rastrema nel tubo)."""
    N = len(par); r = np.zeros(N); F = figli_di(par)
    for i in range(N - 1, -1, -1):
        if not F[i]: r[i] = r_punta
        elif len(F[i]) == 1: r[i] = r[F[i][0]] * 1.012
        else: r[i] = (np.sum(r[F[i]] ** esponente) / leo) ** (1 / esponente)
    return r

def catene(par, r, quota_spezza=0.45):
    """Catene di nodi da far diventare tubi: il figlio più grosso continua la catena del padre, gli altri ne aprono una.
    Una catena si spezza quando il raggio scende sotto quota_spezza di quello d'inizio (lati del tubo diversi)."""
    F = figli_di(par); out = []
    radici = [i for i, p in enumerate(par) if p < 0]
    pila = [(i, None) for i in radici]
    while pila:
        i, padre = pila.pop(); cat = [padre] if padre is not None else []
        cat.append(i); r0 = r[i]
        while True:
            f = F[cat[-1]]
            if not f: break
            f = sorted(f, key=lambda k: -r[k]); princ = f[0]
            for k in f[1:]: pila.append((k, cat[-1]))
            if r[princ] < quota_spezza * r0 and len(cat) > 3:
                pila.append((princ, cat[-1])); break
            cat.append(princ)
        out.append(cat)
    return out

def leviga(P, catena, volte=2, peso=0.5):
    """Leviga le catene (toglie lo zig-zag dei passi) tenendo fermi gli estremi."""
    Q = P.copy()
    for c in catena:
        if len(c) < 3: continue
        idx = np.array(c)
        for _ in range(volte):
            m = 0.5 * (Q[idx[:-2]] + Q[idx[2:]]); Q[idx[1:-1]] = Q[idx[1:-1]] * (1 - peso) + m * peso
    return Q

# ---------------------------------------------------------------- tubi
def _spline(P, n):
    """Catmull-Rom lungo i punti P, n campioni per arco medio: ritorna punti e parametro."""
    P = np.asarray(P, float)
    if len(P) == 2:
        t = np.linspace(0, 1, n)[:, None]; return P[0] * (1 - t) + P[1] * t, np.linspace(0, 1, n)
    Pe = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    seg = len(P) - 1; ts = np.linspace(0, seg, n); out = []
    for t in ts:
        i = min(int(t), seg - 1); u = t - i
        p0, p1, p2, p3 = Pe[i], Pe[i + 1], Pe[i + 2], Pe[i + 3]
        out.append(0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3))
    return np.array(out), ts / seg

def cornici(C):
    """Cornici a trasporto parallelo lungo la curva C."""
    T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-12
    a = np.array([0, 0, 1.0]) if abs(T[0, 2]) < 0.9 else np.array([1.0, 0, 0])
    N = np.zeros_like(C); B = np.zeros_like(C)
    n = np.cross(T[0], a); n /= np.linalg.norm(n); N[0] = n; B[0] = np.cross(T[0], n)
    for i in range(1, len(C)):
        v = np.cross(T[i - 1], T[i]); s = np.linalg.norm(v)
        if s > 1e-8:
            v /= s; ang = np.arccos(np.clip(T[i - 1] @ T[i], -1, 1))
            n = N[i - 1]; n = n * np.cos(ang) + np.cross(v, n) * np.sin(ang) + v * (v @ n) * (1 - np.cos(ang))
        else: n = N[i - 1]
        n = n - T[i] * (n @ T[i]); n /= np.linalg.norm(n) + 1e-12; N[i] = n; B[i] = np.cross(T[i], n)
    return T, N, B

def tubo(punti, raggi, lati, passo_anelli, chiudi=True):
    """Tubo lungo la poligonale (spline), con raggi interpolati. Ritorna dict con V, F, e per vertice:
    th (angolo), s (arco in m), rr (raggio), anello, e la curva centrale C, cornici."""
    punti = np.asarray(punti, float); raggi = np.asarray(raggi, float)
    lung = np.sum(np.linalg.norm(np.diff(punti, axis=0), axis=1))
    n = int(np.clip(np.ceil(lung / passo_anelli), 2, 4000)) + 1
    C, t = _spline(punti, n)
    s_nodi = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(punti, axis=0), axis=1))]); s_nodi /= max(s_nodi[-1], 1e-9)
    R = np.interp(t, s_nodi, raggi)
    T, N, B = cornici(C)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))])
    th = np.linspace(0, 2 * np.pi, lati + 1)          # colonna della cucitura doppia (UV continue)
    return {"C": C, "T": T, "N": N, "B": B, "R": R, "s": s, "th": th, "lati": lati, "chiudi": chiudi}

def tubo_maglia(tb, spost=None):
    """Vertici e facce del tubo; spost (anelli × lati) = moltiplicatore del raggio (rilievo della corteccia)."""
    C, N, B, R, th = tb["C"], tb["N"], tb["B"], tb["R"], tb["th"]; L = len(th); M = len(C)
    k = np.ones((M, L)) if spost is None else spost
    V = C[:, None, :] + (R[:, None] * k)[..., None] * (np.cos(th)[None, :, None] * N[:, None, :] + np.sin(th)[None, :, None] * B[:, None, :])
    V = V.reshape(-1, 3)
    a = np.arange(M - 1)[:, None] * L + np.arange(L - 1)[None, :]; b = a + 1
    F = np.concatenate([np.stack([a, b, a + L], -1).reshape(-1, 3), np.stack([b, b + L, a + L], -1).reshape(-1, 3)])
    if tb["chiudi"]:
        c = len(V); V = np.vstack([V, C[-1] + tb["T"][-1] * R[-1] * 0.3])
        F = np.vstack([F, np.stack([(M - 1) * L + np.arange(L - 1), (M - 1) * L + np.arange(1, L), np.full(L - 1, c)], -1)])
    return V, F

# ---------------------------------------------------------------- piede (E111-R01/R02)
CURVA_PIEDE = ([0.0, 0.1, 0.25, 0.5, 1.0, 2.0], [1.25, 1.0, 0.71, 0.44, 0.19, 0.0])   # quota dell'allargamento a z/D (E111-R01)
def piede(z, D, ampiezza):
    """Moltiplicatore del raggio a quota z (m) per un fusto di diametro D: 1 + ampiezza·forma(z/D)."""
    return 1 + ampiezza * np.interp(z / max(D, 1e-3), *CURVA_PIEDE)

# ---------------------------------------------------------------- foglie
def foglie(centri, normali, assi, lung, sagoma, piega, colori, rng):
    """Una foglia per centro: sagoma 2D (x largo, y lungo, 0 = picciolo) piegata sulla nervatura e girata
    nella cornice (asse = direzione della foglia, normale = verso la faccia). Ritorna V, F, colori per vertice."""
    S = np.asarray(sagoma, float); K = len(S); n = len(centri)
    if n == 0: return np.zeros((0, 3)), np.zeros((0, 3), int), np.zeros((0, 3))
    ax = assi / (np.linalg.norm(assi, axis=1, keepdims=True) + 1e-9)
    nm = normali - ax * np.sum(normali * ax, 1, keepdims=True); nm /= np.linalg.norm(nm, axis=1, keepdims=True) + 1e-9
    lat = np.cross(ax, nm)
    x = S[:, 0][None, :] * lung[:, None]; y = S[:, 1][None, :] * lung[:, None]; z = -piega * np.abs(x) + 0.05 * piega * y
    V = centri[:, None, :] + x[..., None] * lat[:, None, :] + y[..., None] * ax[:, None, :] + z[..., None] * nm[:, None, :]
    V = V.reshape(-1, 3)
    base = (np.arange(n) * K)[:, None]
    f = np.array([(0, i, i + 1) for i in range(1, K - 1)])
    F = (base[:, None, :] + f[None, :, :]).reshape(-1, 3)
    C = np.repeat(colori, K, axis=0)
    C = C * (0.9 + 0.15 * (S[:, 1][None, :].repeat(n, 0).reshape(-1, 1)))     # punta un po' più chiara
    return V, F, C

def rametti(P0, dirs, lung, n_foglie, rng, sagoma, foglia_l, piega, colori, raggio_r=0.0025, pendulo=0.0, opposte=False, scala_foglie=None):
    """Rametti dell'anno (vettoriale): ogni rametto è un ramoscello a 3 lati e 3 anelli, curvo per il peso (pendulo),
    con n foglie alterne (o opposte) e una di punta. colori: (n_rametti, 3) colore di base di ogni rametto.
    Ritorna (V, F, C) delle foglie e (V, F) dei ramoscelli, più i punti d'attacco (per frutti e fiori)."""
    P0 = np.asarray(P0, float); n = len(P0)
    if n == 0: return (np.zeros((0, 3)), np.zeros((0, 3), int), np.zeros((0, 3))), (np.zeros((0, 3)), np.zeros((0, 3), int)), np.zeros((0, 3))
    d = dirs / (np.linalg.norm(dirs, axis=1, keepdims=True) + 1e-9); L = np.asarray(lung, float)
    giu = np.array([0, 0, -1.0])
    def punto(t): return P0 + d * (L * t)[:, None] + giu[None, :] * (pendulo * L * t * t)[:, None]
    # ramoscello
    anelli = [punto(t) for t in (0.0, 0.5, 1.0)]; rr = [raggio_r, raggio_r * 0.7, raggio_r * 0.45]
    up = np.array([0, 0, 1.0]); lat = np.cross(d, up); bad = np.linalg.norm(lat, axis=1) < 1e-3; lat[bad] = [1, 0, 0]
    lat /= np.linalg.norm(lat, axis=1, keepdims=True); nor = np.cross(lat, d)
    VT = []
    for k in range(3):
        for j in range(3):
            a = 2 * np.pi * j / 3; VT.append(anelli[k] + rr[k] * (np.cos(a) * lat + np.sin(a) * nor))
    VT = np.stack(VT, 1).reshape(-1, 3)
    base = (np.arange(n) * 9)[:, None]; ft = []
    for k in range(2):
        for j in range(3):
            a0 = k * 3 + j; a1 = k * 3 + (j + 1) % 3; ft += [(a0, a1, a0 + 3), (a1, a1 + 3, a0 + 3)]
    FT = (base[:, None, :] + np.array(ft)[None]).reshape(-1, 3)
    # foglie
    m = int(max(n_foglie)) if np.ndim(n_foglie) else int(n_foglie)
    nf = np.broadcast_to(np.asarray(n_foglie), (n,))
    cen, ass, nrm, ll, cc, att = [], [], [], [], [], []
    for k in range(1, m + 1):
        t = k / (m + 1); vivo = nf >= k
        if not vivo.any(): continue
        p = punto(t)[vivo]; tg = (punto(min(t + 0.05, 1)) - punto(max(t - 0.05, 0)))[vivo]; tg /= np.linalg.norm(tg, axis=1, keepdims=True) + 1e-9
        lt = lat[vivo]
        lati = [1, -1] if opposte else [1 if k % 2 else -1]
        for sg in lati:
            a = tg * 0.5 + lt * sg * 0.85 + rng.normal(0, 0.2, (len(p), 3)); a[:, 2] += 0.08 - 0.45 * pendulo
            nn = up[None, :] + rng.normal(0, 0.4, (len(p), 3)) - 0.25 * tg
            cen.append(p); ass.append(a); nrm.append(nn); ll.append(foglia_l * rng.uniform(0.72, 1.12, len(p)) * (0.75 + 0.35 * t)); cc.append(colori[vivo]); att.append(p)
    p = punto(1.0); cen.append(p); ass.append(d + rng.normal(0, 0.12, (n, 3))); nrm.append(up[None, :] + rng.normal(0, 0.3, (n, 3))); ll.append(np.full(n, foglia_l * 0.85)); cc.append(colori)
    cen = np.vstack(cen); ass = np.vstack(ass); nrm = np.vstack(nrm); ll = np.concatenate(ll); cc = np.vstack(cc)
    if scala_foglie is not None: ll = ll * scala_foglie
    tinta = cc * rng.uniform(0.82, 1.12, (len(cc), 1)) * (1 + rng.normal(0, 0.05, cc.shape))
    V, F, C = foglie(cen, nrm, ass, ll, sagoma, piega, tinta, rng)
    return (V, F, C), (VT, FT), (np.vstack(att) if att else np.zeros((0, 3)))

# ---------------------------------------------------------------- erba e terra
def fili_d_erba(rng, punti_xy, h, col, piega=0.25):
    V, F, C = [], [], []
    for (x, y) in punti_xy:
        a = rng.uniform(0, 2 * np.pi); hh = rng.uniform(*h); w = rng.uniform(0.004, 0.009)
        lx, ly = rng.normal(0, piega) * hh, rng.normal(0, piega) * hh
        k = len(V)
        V += [(x - w * np.cos(a), y - w * np.sin(a), 0.0), (x + w * np.cos(a), y + w * np.sin(a), 0.0),
              (x + lx * 0.4 - w * 0.5 * np.cos(a), y + ly * 0.4 - w * 0.5 * np.sin(a), hh * 0.55), (x + lx, y + ly, hh)]
        F += [(k, k + 1, k + 2), (k + 1, k + 3, k + 2)]
        t = np.array(col[rng.integers(len(col))]) * rng.uniform(0.75, 1.2); C += [t * 0.55, t * 0.55, t * 0.85, t]
    return np.array(V).reshape(-1, 3), np.array(F, int).reshape(-1, 3), np.array(C).reshape(-1, 3)

def disco_terra(rng, raggio, colore, rilievo=0.02, n_ang=64, anelli=8, buco=None):
    """Zolla di terra irregolare centrata nell'origine (a 4 mm sopra il terreno del set)."""
    ang = np.linspace(0, 2 * np.pi, n_ang, endpoint=False); bordo = 1 + 0.07 * rumore_punti(rng, np.c_[np.cos(ang), np.sin(ang), np.zeros(n_ang)] * 2, 1.0)
    V = [(0, 0, 0.004 + rilievo)]
    for k in range(1, anelli + 1):
        f = k / anelli
        for i, a in enumerate(ang):
            rr = raggio * f * bordo[i]; V.append((rr * np.cos(a), rr * np.sin(a), 0.004 + rilievo * (1 - f) ** 1.5))
    V = np.array(V); F = [(0, 1 + i, 1 + (i + 1) % n_ang) for i in range(n_ang)]
    for k in range(anelli - 1):
        for i in range(n_ang):
            a0, a1 = 1 + k * n_ang + i, 1 + k * n_ang + (i + 1) % n_ang; F += [(a0, a0 + n_ang, a1 + n_ang), (a0, a1 + n_ang, a1)]
    V[:, 2] += rilievo * 0.4 * rumore_punti(rng, V * 3, 1.0) * (np.linalg.norm(V[:, :2], axis=1) < raggio * 0.95)
    V[:, 2] = np.maximum(V[:, 2], 0.004)
    C = np.array(colore)[None, :] * (0.82 + 0.3 * rng.random((len(V), 1)))
    C *= (1 + 0.15 * rumore_punti(rng, V * 4, 1.0))[:, None]
    return V, np.array(F), C

# ---------------------------------------------------------------- esportazione
class Raccolta:
    """Pezzi di maglia raggruppati per materiale: alla fine un oggetto per materiale (pochi oggetti nel .glb).
    Un materiale con immagine (carte di fogliame) ha anche le UV e la sua tela RGBA (racc.tele[mat])."""
    def __init__(self): self.g = {}; self.uv = {}; self.tele = {}
    def aggiungi(self, mat, V, F, C, UV=None):
        if len(V) == 0 or len(F) == 0: return
        self.g.setdefault(mat, []).append((np.asarray(V, float), np.asarray(F, int), np.asarray(C, float)))
        if UV is not None: self.uv.setdefault(mat, []).append(np.asarray(UV, float))
    def unito(self, mat):
        V, F, C, n = [], [], [], 0
        for v, f, c in self.g.get(mat, []): V.append(v); F.append(f + n); C.append(c); n += len(v)
        return np.vstack(V), np.vstack(F), np.vstack(C)
    def triangoli(self): return sum(len(f) for v in self.g.values() for _, f, _ in v)
    def triangoli_per(self): return {m: sum(len(f) for _, f, _ in v) for m, v in self.g.items()}
    def vertici(self): return np.vstack([v for vv in self.g.values() for v, _, _ in vv])

MATERIALI = {   # ruvidezza, liscio (auto smooth), due facce
    "corteccia": (0.92, True), "legno_vivo": (0.8, True), "foglie": (0.65, False), "rametti": (0.85, True), "frutti": (0.45, True),
    "fiori": (0.6, False), "terra": (0.97, True), "erba": (0.9, False), "funghi": (0.7, True), "edera": (0.55, False),
    "legno_lavorato": (0.8, True), "corda": (0.95, True), "neve": (0.6, True), "aghi": (0.7, False), "muschio": (0.95, True),
    "resina": (0.2, True), "pigne": (0.85, True), "licheni": (0.9, False), "sassi": (0.9, True), "bacche": (0.35, True),
    "acqua": (0.04, True), "steli": (0.8, False), "foglie_secche": (0.85, False),
}

def tela_fogliame(rng, sagoma, palette, foglia_px, ramo_col, n=4, cella=256, opposte=False, fiori=None, frutti=None,
                  foglie_per=1.0, rami=3, pendulo=0.0, spoglio=False):
    """Tela RGBA (uint8) di n×n varianti di rametti con foglie disegnate dalla sagoma della specie (sopracampionata ×2):
    nervatura scura, mezza foglia più chiara, picciolo. Il rametto parte dal bordo basso della cella (attacco della carta)."""
    from PIL import Image, ImageDraw
    k = 2; C = cella * k; im = Image.new("RGBA", (n * C, n * C), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
    S = np.asarray(sagoma, float); pal = np.asarray(palette, float)
    def col8(c, a=255): c = np.clip(c, 0, 1); return (int(c[0] * 255), int(c[1] * 255), int(c[2] * 255), a)
    for v in range(n * n):
        ox, oy = (v % n) * C, (v // n) * C
        def P(x, y): return (ox + x * C, oy + (1 - y) * C)
        # stelo principale curvo e 2-4 rametti laterali
        cur = rng.normal(0, 0.12); steli = []
        pts = [(0.5 + cur * t * t + rng.normal(0, 0.01), 0.02 + 0.9 * t - pendulo * 0.25 * t * t) for t in np.linspace(0, 1, 8)]
        steli.append(pts)
        for j in range(int(rng.integers(max(1, rami - 1), rami + 2))):
            t0 = rng.uniform(0.2, 0.7); i0 = int(t0 * 7); x0, y0 = pts[i0]; ang = rng.choice([-1, 1]) * rng.uniform(0.5, 1.1)
            L = rng.uniform(0.3, 0.5) * (1 - t0 * 0.5)
            steli.append([(x0 + np.sin(ang) * L * t + cur * 0.3 * t * t, y0 + np.cos(ang) * L * t - pendulo * 0.3 * t * t) for t in np.linspace(0, 1, 5)])
        for si, st in enumerate(steli):
            w = (4 if si == 0 else 2.5) * k
            dr.line([P(*p) for p in st], fill=col8(ramo_col), width=int(w))
        if spoglio: continue
        for si, st in enumerate(steli):
            st = np.array(st); seg = np.diff(st, axis=0); lt = np.concatenate([[0], np.cumsum(np.linalg.norm(seg, axis=1))])
            nf = max(2, int(lt[-1] / (foglia_px / cella * 0.55) * foglie_per))
            for q in range(nf + 1):
                t = (q + 0.5) / (nf + 1) * lt[-1] if q < nf else lt[-1]
                i = min(np.searchsorted(lt, t) - 1, len(seg) - 1); i = max(i, 0); u = (t - lt[i]) / max(lt[i + 1] - lt[i], 1e-9)
                p = st[i] + seg[i] * u; tg = seg[i] / (np.linalg.norm(seg[i]) + 1e-9)
                lati = ([1, -1] if opposte else [1 if q % 2 else -1]) if q < nf else [0]
                for sg in lati:
                    a = np.arctan2(tg[0], tg[1]) + sg * rng.uniform(0.6, 1.1) - pendulo * 0.5 * sg * 0
                    if pendulo: a = a + sg * 0.3 + np.pi * 0.0
                    L = foglia_px / cella * rng.uniform(0.75, 1.15); ca, sa = np.cos(a), np.sin(a)
                    base = p + np.array([sa, ca]) * L * 0.08      # picciolo
                    poly = [(base[0] + (x * ca + y * sa) * L, base[1] + (-x * sa + y * ca) * L) for x, y in S]
                    c = pal[rng.integers(len(pal))] * rng.uniform(0.78, 1.15) * np.array([rng.uniform(0.93, 1.07), 1, rng.uniform(0.9, 1.08)])
                    dr.line([P(*p), P(*base)], fill=col8(c * 0.7), width=int(1.5 * k))
                    dr.polygon([P(*pp) for pp in poly], fill=col8(c * 0.88))
                    meta = [(base[0] + (x * ca + y * sa) * L, base[1] + (-x * sa + y * ca) * L) for x, y in S if x >= 0] + [(base[0] + sa * L, base[1] + ca * L)]
                    if len(meta) >= 3: dr.polygon([P(*pp) for pp in meta], fill=col8(c * 1.06))
                    dr.line([P(*base), P(base[0] + sa * L * 0.95, base[1] + ca * L * 0.95)], fill=col8(c * 0.62), width=max(1, int(1.2 * k)))
                    if fiori is not None and rng.random() < 0.55:
                        fc = np.asarray(fiori[rng.integers(len(fiori))]); cxy = P(*(base + np.array([sa, ca]) * L * 0.3 + rng.normal(0, 0.01, 2)))
                        for pe in range(5):
                            aa = 2 * np.pi * pe / 5; rr_ = foglia_px * 0.22 * k
                            dr.ellipse([cxy[0] + np.cos(aa) * rr_ * 0.7 - rr_ * 0.55, cxy[1] + np.sin(aa) * rr_ * 0.7 - rr_ * 0.55, cxy[0] + np.cos(aa) * rr_ * 0.7 + rr_ * 0.55, cxy[1] + np.sin(aa) * rr_ * 0.7 + rr_ * 0.55], fill=col8(fc))
                        dr.ellipse([cxy[0] - rr_ * 0.3, cxy[1] - rr_ * 0.3, cxy[0] + rr_ * 0.3, cxy[1] + rr_ * 0.3], fill=col8([0.85, 0.75, 0.3]))
    im = im.resize((n * cella, n * cella), Image.LANCZOS); a = np.array(im)
    a[..., 3] = np.where(a[..., 3] > 110, 255, 0)
    # bordo: colore steso sotto l'alfa ritagliata, così i bordi non diventano neri
    return a

def campo_periodico(rng, h, w, sx, sy):
    """Rumore periodico (si ripete senza cuciture) con grana sx × sy pixel: bianco filtrato in frequenza."""
    fy = np.fft.fftfreq(h)[:, None]; fx = np.fft.fftfreq(w)[None, :]
    G = np.exp(-2 * np.pi ** 2 * ((sx * fx) ** 2 + (sy * fy) ** 2))
    n = np.real(np.fft.ifft2(np.fft.fft2(rng.normal(size=(h, w))) * G)); return (n - n.mean()) / (n.std() + 1e-9)

def tela_corteccia(rng, tipo, colore, largo_m, allungato, metri=0.5, px=512, lichene=0.0, solco_col=None):
    """Tela della corteccia (metri × metri, periodica): altezza 0..1 (0 = fondo del solco) e colore RGBA uint8.
    Tipi: a_solchi (placche fra solchi allungati), a_solchi_rombi (rete a rombi), a_placche (pero vecchio, platano), ruvida_a_scaglie, liscia, a_strisce_bianche."""
    ppm = px / metri; sx = max(1.5, largo_m * ppm * 0.14); col = np.asarray(colore, float)
    fine = campo_periodico(rng, px, px, 1.5, 1.5 * min(allungato, 3))
    if tipo in ("a_solchi", "a_solchi_spirale", "a_solchi_rombi"):
        # solchi lungo le linee di zero di un campo molto allungato (creste lunghe), allargati; crepe trasversali a blocchi
        al = allungato * (2.2 if tipo != "a_solchi_rombi" else 1.4)
        n = campo_periodico(rng, px, px, sx, sx * al)
        cr = campo_periodico(rng, px, px, sx * 1.5, sx * 0.4)
        h = np.clip(np.abs(n) / 0.6, 0, 1) ** 0.7
        h = h * (1 - 0.5 * (1 - np.clip(np.abs(cr) / 0.12, 0, 1)) * np.clip(np.abs(n) / 0.6, 0, 1))
        h = h * (0.86 + 0.14 * np.clip(campo_periodico(rng, px, px, sx * 0.25, sx * 0.25 * al) * 0.5 + 0.5, 0, 1))
    elif tipo == "ruvida_a_scaglie":
        n = campo_periodico(rng, px, px, sx, sx * allungato); n2 = campo_periodico(rng, px, px, sx * 0.5, sx * 0.5)
        h = np.clip(np.minimum(np.abs(n) / 0.45, np.abs(n2) / 0.4), 0, 1) ** 0.6
    elif tipo == "a_placche":
        # placche squadrate fra fessure (pero vecchio, platano): celle di Voronoi periodiche un po' allungate,
        # placca leggermente bombata, fessura stretta e profonda, bordi che si sfogliano
        npt = max(6, int((px / (largo_m * ppm * 1.7)) ** 2 * 1.3)); pts = rng.uniform(0, px, (npt, 2))
        yy, xx = np.mgrid[0:px, 0:px].astype(np.float32); d1 = np.full((px, px), 1e9, np.float32); d2 = d1.copy()
        toni = rng.uniform(0.82, 1.12, npt).astype(np.float32); tono = np.ones((px, px), np.float32)
        for dx in (-px, 0, px):
            for dy in (-px, 0, px):
                for p, tc in zip(pts, toni):
                    d = np.hypot((xx - p[0] - dx) * 1.0, (yy - p[1] - dy) / 1.7)
                    m = d < d1; d2 = np.where(m, d1, np.minimum(d2, d)); d1 = np.where(m, d, d1); tono = np.where(m, tc, tono)
        bordo = (d2 - d1); w = max(1.5, largo_m * ppm * 0.11)
        h = np.clip(bordo / w, 0, 1) ** 0.6 * (0.85 + 0.15 * np.clip(1 - d1 / (largo_m * ppm * 0.7), 0, 1))
        sfoglia = campo_periodico(rng, px, px, sx * 0.4, sx * 0.4) > 0.9
        h = np.where(sfoglia & (bordo < w * 3), h * 0.75, h)
        h = h * (0.9 + 0.1 * np.clip(fine * 0.5 + 0.5, 0, 1))
        tono_placche = tono
    elif tipo == "fibrosa":
        # strisce lunghe e fibrose che si staccano (cipresso, tasso, ginepro): creste molto allungate, qualche striscia sollevata più chiara
        n = campo_periodico(rng, px, px, sx * 0.8, sx * allungato)
        h = np.clip(np.abs(n) / 0.5, 0, 1) ** 0.5
        stacca = campo_periodico(rng, px, px, sx * 1.5, sx * allungato * 0.5) > 1.0
        h = np.where(stacca, np.minimum(1, h * 1.1 + 0.08), h)
        tono_fibre = np.where(stacca, 1.25, 1.0) * (1 + 0.1 * campo_periodico(rng, px, px, sx * 0.5, sx * allungato))
    elif tipo == "a_strisce_bianche":
        h = 0.92 + 0.06 * campo_periodico(rng, px, px, 20, 6)
        lent = campo_periodico(rng, px, px, 14, 1.6) > 1.7
        h = np.where(lent, 0.55, h)
    else:   # liscia
        h = 0.9 + 0.05 * campo_periodico(rng, px, px, 30, 12) + 0.02 * fine
    macchie = campo_periodico(rng, px, px, 40, 25)
    sc = np.asarray(solco_col if solco_col is not None else col * 0.35, float)
    hc_ = h[..., None] ** 1.6
    c = sc[None, None, :] * (1 - hc_) + col[None, None, :] * hc_ * (1.05 + 0.08 * macchie[..., None])
    c *= (1 + 0.07 * fine[..., None])
    if tipo == "a_placche": c = c * tono_placche[..., None]
    if tipo == "fibrosa": c = c * tono_fibre[..., None]
    if tipo == "a_strisce_bianche":
        c = np.where((h < 0.6)[..., None], np.array([0.14, 0.12, 0.11]), c)
    if tipo == "liscia":
        c = c / (1.05 + 0.08 * macchie[..., None]) * (1.0 + 0.035 * macchie[..., None])
    if lichene > 0:     # licheni: crosticine chiare a puntini dentro chiazze, solo sulle creste
        zona = campo_periodico(rng, px, px, 45, 45) > 1.1 - 0.6 * lichene
        punti = campo_periodico(rng, px, px, 2.2, 2.2) > 0.6
        m = zona & punti & (h > 0.5)
        lc = np.array([0.66, 0.68, 0.55]) * (0.9 + 0.1 * fine[..., None])
        c = np.where(m[..., None], c * 0.25 + lc * 0.75, c)
    rgba = np.concatenate([np.clip(c, 0, 1), np.ones((px, px, 1))], -1)
    return np.clip(h, 0, 1), (rgba * 255).astype(np.uint8)

def campiona(h, u, v):
    """Valore della tela periodica h alle coordinate UV (ripetute)."""
    H, W = h.shape
    return map_coordinates(h, [(1 - (np.asarray(v) % 1.0)) * H, (np.asarray(u) % 1.0) * W], order=1, mode="wrap")

def carte(base, asse, normale, lung, larg, var, n=4, piega=0.35):
    """Carte di fogliame piegate a V lungo l'asse (4 triangoli): base = attacco, asse = verso del rametto.
    Ritorna V, F, UV (per vertice) e l'indice dei vertici di base (per l'ombra)."""
    base = np.asarray(base, float); m = len(base)
    ax = asse / (np.linalg.norm(asse, axis=1, keepdims=True) + 1e-9)
    nm = normale - ax * np.sum(normale * ax, 1, keepdims=True); nm /= np.linalg.norm(nm, axis=1, keepdims=True) + 1e-9
    lat = np.cross(ax, nm); L = np.asarray(lung, float)[:, None]; Wd = L * np.asarray(larg, float).reshape(-1, 1) / 2
    V = np.stack([base - lat * Wd - nm * Wd * piega, base, base + lat * Wd - nm * Wd * piega,
                  base + ax * L - lat * Wd - nm * Wd * piega, base + ax * L, base + ax * L + lat * Wd - nm * Wd * piega], 1).reshape(-1, 3)
    f = np.array([(0, 1, 4), (0, 4, 3), (1, 2, 5), (1, 5, 4)])
    F = (np.arange(m)[:, None, None] * 6 + f[None]).reshape(-1, 3)
    cu = (var % n) / n; cv = (var // n) / n; d = 1 / n
    u0, u1, um = cu + d * 0.01, cu + d * 0.99, cu + d * 0.5; v0, v1 = 1 - (cv + d * 0.99), 1 - (cv + d * 0.01)
    UV = np.stack([np.c_[u0, v0], np.c_[um, v0], np.c_[u1, v0], np.c_[u0, v1], np.c_[um, v1], np.c_[u1, v1]], 1).reshape(-1, 2)
    return V, F, UV

def esporta(racc, percorso_blend):
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    for mat in racc.g:
        V, F, C = racc.unito(mat)
        me = bpy.data.meshes.new(mat)
        me.vertices.add(len(V)); me.vertices.foreach_set("co", V.ravel())
        me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.ravel())
        me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, F.size, 3)); me.polygons.foreach_set("loop_total", np.full(len(F), 3))
        me.update()
        at = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
        at.data.foreach_set("color", np.concatenate([np.clip(C, 0, 1) ** 2.2, np.ones((len(V), 1))], 1).ravel())
        rv, liscio = MATERIALI.get(mat.split(":")[0], (0.9, True))
        mt = bpy.data.materials.new(mat); mt.use_nodes = True; nt = mt.node_tree; p = nt.nodes["Principled BSDF"]
        p.inputs["Roughness"].default_value = rv
        a = nt.nodes.new("ShaderNodeAttribute"); a.attribute_name = "Col"
        if mat in racc.tele:          # carta di fogliame: tela × colore del vertice, trasparenza ritagliata (MASK nel glTF)
            UV = np.vstack(racc.uv[mat]); me.uv_layers.new(name="UV").data.foreach_set("uv", UV[F.ravel()].ravel())
            tela = racc.tele[mat]; img = bpy.data.images.new("tela_" + mat.replace(":", "_"), tela.shape[1], tela.shape[0], alpha=True)
            img.pixels.foreach_set(np.flipud(tela.astype(np.float32) / 255.0).ravel()); img.file_format = "PNG"; img.pack()
            t_ = nt.nodes.new("ShaderNodeTexImage"); t_.image = img; t_.interpolation = "Closest" if False else "Linear"
            mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 1.0
            nt.links.new(t_.outputs["Color"], mx.inputs[6]); nt.links.new(a.outputs["Color"], mx.inputs[7]); nt.links.new(mx.outputs[2], p.inputs["Base Color"])
            rnd = nt.nodes.new("ShaderNodeMath"); rnd.operation = "ROUND"; nt.links.new(t_.outputs["Alpha"], rnd.inputs[0]); nt.links.new(rnd.outputs[0], p.inputs["Alpha"])
            try: mt.blend_method = "CLIP"
            except Exception: pass
        else:
            nt.links.new(a.outputs["Color"], p.inputs["Base Color"])
        mt.use_backface_culling = False
        me.materials.append(mt); o = bpy.data.objects.new(mat, me); sc.collection.objects.link(o)
        if liscio:
            for pl in me.polygons: pl.use_smooth = True
    bpy.ops.wm.save_as_mainfile(filepath=percorso_blend)


def tela_aghi(rng, tipo, palette, ramo_col, n=4, cella=256, spoglio=False, punte_chiare=None):
    """Tela RGBA (uint8) di n×n rametti di conifera disegnati per tipo di aghi (sopracampionata ×2, alfa a soglia):
    attorno (abete rosso: aghi corti tutt'attorno, a scovolino), pettinati (abete bianco, tasso: due file piatte, riga chiara sotto),
    ciuffi_lunghi (pini: ciuffi di aghi lunghi alle punte), rosette (larice: ciuffetti radi), squame (cipresso: fronde a squame),
    pungenti (ginepro: aghi a tre, radi e rigidi). Il rametto parte dal bordo basso della cella (attacco della carta)."""
    from PIL import Image, ImageDraw
    k = 2; C = cella * k; im = Image.new("RGBA", (n * C, n * C), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
    pal = np.asarray(palette, float)
    def col8(c, a=255): c = np.clip(c, 0, 1); return (int(c[0] * 255), int(c[1] * 255), int(c[2] * 255), a)
    for v in range(n * n):
        ox, oy = (v % n) * C, (v // n) * C
        def P(x, y): return (ox + x * C, oy + (1 - y) * C)
        # stelo e rametti laterali (alterni, in avanti)
        cur = rng.normal(0, 0.1); steli = []
        pts = [(0.5 + cur * t * t, 0.02 + 0.93 * t) for t in np.linspace(0, 1, 12)]; steli.append((pts, 1.0))
        nl = int(rng.integers(4, 8)) if tipo not in ("ciuffi_lunghi",) else int(rng.integers(2, 4))
        for j in range(nl):
            t0 = 0.12 + 0.78 * (j + rng.uniform(0, 0.6)) / nl; x0, y0 = 0.5 + cur * t0 * t0, 0.02 + 0.93 * t0
            sg = 1 if j % 2 else -1; L = (0.42 - 0.28 * t0) * rng.uniform(0.8, 1.15)
            if tipo == "squame": L *= 0.8
            a = np.radians(rng.uniform(35, 60)); d = np.array([np.sin(a) * sg, np.cos(a)])
            lat_ = [(x0 + d[0] * L * u + 0.03 * sg * u * u, y0 + d[1] * L * u) for u in np.linspace(0, 1, 7)]; steli.append((lat_, 0.6))
            if tipo in ("attorno", "pettinati", "squame", "pungenti"):     # rametti di terzo ordine: la carta si riempie come un ramo vero
                for kk in range(int(rng.integers(2, 4))):
                    u1 = rng.uniform(0.25, 0.8); xa, ya = lat_[int(u1 * 6)]; sg2 = 1 if kk % 2 else -1
                    a2 = a + sg * sg2 * np.radians(rng.uniform(35, 55)); d2 = np.array([np.sin(a2) * sg, np.cos(a2)]); L2 = L * rng.uniform(0.28, 0.42)
                    steli.append(([(xa + d2[0] * L2 * u, ya + d2[1] * L2 * u) for u in np.linspace(0, 1, 4)], 0.4))
        cs = pal[rng.integers(len(pal))] * rng.uniform(0.9, 1.08)
        largo = {"attorno": 3.0, "pettinati": 3.2, "ciuffi_lunghi": 3.6, "rosette": 2.6, "squame": 5.0, "pungenti": 2.4}[tipo]
        for pts, w in steli:     # rametti (sotto gli aghi)
            q = [P(x, y) for x, y in pts]
            if tipo == "squame":   # fronde: nastro verde a lobi, le squame sono il bordo seghettato
                for a_, b_ in zip(q[:-1], q[1:]):
                    dr.line([a_, b_], fill=col8(cs * 0.85), width=int(largo * w * k))
                    for kk in range(3):
                        tt = rng.uniform(0, 1); m_ = (a_[0] + (b_[0] - a_[0]) * tt, a_[1] + (b_[1] - a_[1]) * tt)
                        rr_ = largo * w * k * 0.7; dr.ellipse([m_[0] - rr_, m_[1] - rr_, m_[0] + rr_, m_[1] + rr_], fill=col8(cs * rng.uniform(0.8, 1.15)))
            else:
                dr.line(q, fill=col8(np.asarray(ramo_col) * rng.uniform(0.85, 1.1)), width=max(2, int(2.2 * w * k)))
        if spoglio: continue
        for pts, w in steli:
            pts = np.array(pts); seg = np.diff(pts, axis=0); lseg = np.linalg.norm(seg, axis=1); tot = lseg.sum()
            def lungo(u):
                d_ = u * tot; i = min(int(np.searchsorted(np.cumsum(lseg), d_)), len(seg) - 1)
                t = (d_ - np.cumsum(lseg)[i] + lseg[i]) / max(lseg[i], 1e-6); return pts[i] + seg[i] * t, seg[i] / max(lseg[i], 1e-6)
            if tipo in ("attorno", "pungenti", "pettinati"):
                m = int(tot * (260 if tipo == "attorno" else 150 if tipo == "pettinati" else 190))
                la = {"attorno": 0.045, "pettinati": 0.06, "pungenti": 0.05}[tipo]
                for u in np.sort(rng.uniform(0.02, 1, m)):
                    p, d = lungo(u); nrm = np.array([-d[1], d[0]])
                    if tipo == "pettinati":
                        sg = 1 if rng.random() < 0.5 else -1; dd = nrm * sg * 0.92 + d * 0.38
                    else:
                        ang = rng.uniform(-1, 1); dd = nrm * ang + d * (0.55 + 0.3 * (1 - abs(ang)))
                    dd /= np.linalg.norm(dd); L = la * rng.uniform(0.75, 1.2) * (0.75 + 0.25 * (1 - u))
                    cc = cs * rng.uniform(0.8, 1.15)
                    if punte_chiare is not None and u > 0.82: cc = cc * 0.4 + np.asarray(punte_chiare) * 0.6
                    a_, b_ = P(*p), P(*(p + dd * L))
                    dr.line([a_, b_], fill=col8(cc), width=int(largo * k * (0.8 if tipo == "pungenti" else 1)))
                    if tipo == "pettinati":    # le due righe chiare di stomi sotto l'ago (si vedono dal basso)
                        dr.line([a_, ((a_[0] + b_[0]) / 2, (a_[1] + b_[1]) / 2)], fill=col8(cc * 1.5 + 0.08), width=max(1, int(k)))
            elif tipo == "ciuffi_lunghi":
                for u in (0.55, 0.75, 0.92, 1.0):
                    p, d = lungo(u); nrm = np.array([-d[1], d[0]])
                    for _ in range(int(rng.integers(14, 22))):
                        ang = rng.uniform(-1.1, 1.1); dd = d * np.cos(ang * 0.9) + nrm * np.sin(ang * 0.9); L = rng.uniform(0.13, 0.22) * (0.8 if u < 0.7 else 1)
                        cc = cs * rng.uniform(0.8, 1.15); q = [P(*(p + dd * L * t + nrm * 0.01 * np.sin(t * 3) * ang)) for t in (0, 0.5, 1)]
                        dr.line(q, fill=col8(cc), width=int(largo * k * 0.8))
            elif tipo == "rosette":
                for u in np.linspace(0.08, 1, int(tot * 22) + 2):
                    p, d = lungo(u + rng.uniform(-0.02, 0.02))
                    for _ in range(int(rng.integers(10, 18))):
                        a = rng.uniform(0, 2 * np.pi); dd = np.array([np.cos(a), np.sin(a) * 0.8 + 0.3]); L = rng.uniform(0.025, 0.045)
                        dr.line([P(*p), P(*(p + dd * L))], fill=col8(cs * rng.uniform(0.85, 1.2)), width=int(largo * k))
    a = np.array(im.resize((n * cella, n * cella), Image.LANCZOS))
    a[..., 3] = np.where(a[..., 3] > 110, 255, 0).astype(np.uint8)
    return a


def neve_sopra(racc, prefissi=("corteccia",), spessore=(0.015, 0.04), colore=(0.92, 0.94, 0.97), rng=None, soglia=0.3):
    """Neve fresca posata sui legni (caso reale: dopo una nevicata senza vento la neve resta solo sulle facce rivolte in alto,
    più spessa dove il ramo è orizzontale, assente sui fusti dritti). Copia le facce della corteccia rivolte in alto,
    alzate di uno spessore che cresce con quanto la faccia guarda il cielo. Generico per ogni pezzo con legni."""
    rng = rng or np.random.default_rng(0)
    for mat in [m for m in list(racc.g) if m.split(":")[0] in prefissi]:
        V, F, _ = racc.unito(mat)
        n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); a = np.linalg.norm(n, axis=1) + 1e-12; n /= a[:, None]
        if np.median(n[:, 2]) < 0 and (n[:, 2] < -soglia).sum() > (n[:, 2] > soglia).sum() * 1.5: n = -n   # facce girate al contrario
        sel = n[:, 2] > soglia
        if not sel.any(): continue
        Fs = F[sel]; usati, inv = np.unique(Fs, return_inverse=True); Vs = V[usati]
        nz = np.zeros(len(usati)); cnt = np.zeros(len(usati))
        np.add.at(nz, inv.reshape(-1, 3), np.repeat(n[sel, 2:3], 3, 1)); np.add.at(cnt, inv.reshape(-1, 3), 1); nz /= np.maximum(cnt, 1)
        th = (spessore[0] + (spessore[1] - spessore[0]) * np.clip((nz - soglia) / (1 - soglia), 0, 1) ** 1.5) * rng.uniform(0.7, 1.2, len(usati))
        Vn = Vs + np.c_[np.zeros((len(usati), 2)), th]
        C = np.tile(colore, (len(Vn), 1)) * (0.92 + 0.08 * rng.random((len(Vn), 1)))
        racc.aggiungi("neve", Vn, inv.reshape(-1, 3), C)
