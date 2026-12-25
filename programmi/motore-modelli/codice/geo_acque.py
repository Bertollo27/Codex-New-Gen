# Geometria comune di pozzo, ponte e acqua (villaggio medievale, 25/12).
# Tutto passa da griglie (punti + normali + rilievo + colore) posate con porta.lastra: stessa qualità di porte e camini.
#  - spazza(...)   : un profilo chiuso (conci, lastre, travi, doghe) trascinato lungo un percorso (arco, retta), coi tappi
#  - tornio(...)   : solido girato (vasche, fusti, calici, secchi) da un profilo (r, z)
#  - parete_tonda(...) : una faccia di muratura (muro.faccia / muro_facce.pezzi) avvolta su un cilindro
#  - scheggia / invecchia : danni e patina presi dai casi reali (riferimenti-reali/pozzo/: vera di Dinan, doghe rotte fra i sassi)
#  - acqua_piana, getto, corda, secchio
# Regole d'usura dagli studi: USU-P02 (segni isolati forti), P04 (muschi e licheni solo all'aperto), P05 (cavi più scuri),
# P06 (patina che scurisce e ingiallisce il calcare), L01/L08 (legno all'aperto grigio), L02 (legno a lungo in acqua scurissimo),
# L05 (legno marcio che si deforma).
import math, json, os
import numpy as np
from scipy.ndimage import gaussian_filter
from muro import lin, smooth, vrum
import muro_facce as MF
from porta import lastra, legno, ferro_col

SRGB = lambda c: np.where(c <= 0.0031308, c * 12.92, 1.055 * np.clip(c, 0, 1) ** (1 / 2.4) - 0.055)


# ------------------------------------------------------------------ griglie
def dentro_poligono(a, b, poly):
    """Punti (a, b) dentro il poligono chiuso poly [(a, b), ...] (raggio che attraversa i lati)."""
    poly = np.asarray(poly); inside = np.zeros(a.shape, bool); n = len(poly)
    for i in range(n):
        a1, b1 = poly[i]; a2, b2 = poly[(i + 1) % n]
        c = ((b1 > b) != (b2 > b)) & (a < (a2 - a1) * (b - b1) / (b2 - b1 + 1e-12) + a1)
        inside ^= c
    return inside


def griglia_in_blender(nome, U, V, Pg, Ng, dep, col, ridotto=1.0, maschera=None, ruvido=0.85, metallo=0.0, norm=True):
    """Pg, Ng: punti e normali (nu, nv, 3) della superficie; il rilievo dep va lungo Ng. Controlla il verso delle facce."""
    du = Pg[1:, :-1] - Pg[:-1, :-1]; dv = Pg[:-1, 1:] - Pg[:-1, :-1]
    if (np.cross(du, dv) * Ng[:-1, :-1]).sum() < 0:          # facce girate al contrario: si ribalta la griglia
        U, V, Pg, Ng, dep, col = (x[::-1] for x in (U, V, Pg, Ng, dep, col))
        if maschera is not None: maschera = maschera[::-1]
    posa = lambda U_, V_, d: Pg + d[..., None] * Ng
    return lastra(nome, U, V, dep, col, posa, ridotto, maschera=maschera, ruvido=ruvido, metallo=metallo, norm=norm)


def profilo_arrotondato(w, h, r, n_ang=5, centro=(0.0, 0.0), irregolare=0.0, rng=None):
    """Rettangolo w×h (a orizzontale, b verticale) con gli spigoli arrotondati di raggio r (anche diverso per spigolo)."""
    rs = r if np.ndim(r) else [r] * 4
    ca, cb = centro; pts = []
    cs = [(w / 2, -h / 2, -90), (w / 2, h / 2, 0), (-w / 2, h / 2, 90), (-w / 2, -h / 2, 180)]
    for (x, y, a0), rr in zip(cs, rs):
        rr = max(min(rr, w / 2 - 1e-4, h / 2 - 1e-4), 1e-4); cx = x - math.copysign(rr, x); cy = y - math.copysign(rr, y)
        for t in np.linspace(a0, a0 + 90, n_ang):
            t = math.radians(t); pts.append((ca + cx + rr * math.cos(t), cb + cy + rr * math.sin(t)))
    pts = np.array(pts)
    if irregolare and rng is not None: pts = pts + rng.normal(0, irregolare, pts.shape)
    return pts


def ricampiona(poly, passo, chiuso=True):
    """Polilinea ricampionata a passo costante: punti, ascissa curvilinea, tangenti e normali (verso l'esterno se antioraria)."""
    P = np.vstack([poly, poly[:1]]) if chiuso else np.asarray(poly)
    seg = np.linalg.norm(np.diff(P, axis=0), axis=1); s = np.r_[0, np.cumsum(seg)]; L = s[-1]
    n = max(int(L / passo), 8); ss = np.linspace(0, L, n + 1)
    a = np.interp(ss, s, P[:, 0]); b = np.interp(ss, s, P[:, 1])
    ta = np.gradient(a); tb = np.gradient(b)
    if chiuso: ta[0] = ta[-1] = (a[1] - a[-2]) / 2; tb[0] = tb[-1] = (b[1] - b[-2]) / 2
    tn = np.hypot(ta, tb) + 1e-12; ta, tb = ta / tn, tb / tn
    return a, b, ss, tb, -ta                               # normale (tb, -ta): esterna per un poligono antiorario


def percorso_arco(R, t0, t1):
    """Arco di cerchio di raggio R da angolo t0 a t1 (radianti): restituisce la funzione t→(P, T, N, B) a lunghezza d'arco."""
    L = abs(t1 - t0) * R; sg = 1 if t1 >= t0 else -1
    def f(t):
        th = t0 + sg * t / R; c, s = np.cos(th), np.sin(th); z = np.zeros_like(th)
        P = np.stack([R * c, R * s, z], -1); T = np.stack([-s * sg, c * sg, z], -1); N = np.stack([c, s, z], -1)
        B = np.stack([z, z, np.ones_like(th)], -1); return P, T, N, B
    return f, L


def percorso_anello(Rm, t0, t1):
    """Come percorso_arco ma col punto sull'asse: la coordinata a del profilo è il raggio vero. Lunghezza misurata a Rm."""
    f, L = percorso_arco(Rm, t0, t1)
    def g(t):
        P, T, N, B = f(t); return P * 0.0, T, N, B
    return g, L


def percorso_retta(A, Bp, su=(0, 0, 1)):
    A, Bp = np.asarray(A, float), np.asarray(Bp, float); d = Bp - A; L = float(np.linalg.norm(d)); T0 = d / L
    up = np.asarray(su, float)
    if abs(np.dot(up, T0)) > 0.95: up = np.array([1.0, 0, 0]) if abs(T0[0]) < 0.9 else np.array([0, 1.0, 0])
    N0 = np.cross(T0, up); N0 /= np.linalg.norm(N0); B0 = np.cross(N0, T0)
    def f(t):
        t = np.asarray(t, float)[..., None]; o = np.ones_like(t)
        return A + t * T0, T0 * o, N0 * o, B0 * o
    return f, L


def percorso_polilinea(pts, su=(0, 0, 1)):
    """Percorso morbido lungo punti 3D (corde, ferri piegati, rami): cornice che non si attorciglia."""
    pts = np.asarray(pts, float); seg = np.linalg.norm(np.diff(pts, axis=0), axis=1); s = np.r_[0, np.cumsum(seg)]; L = s[-1]
    def f(t):
        t = np.clip(np.asarray(t, float), 0, L); P = np.stack([np.interp(t, s, pts[:, k]) for k in range(3)], -1)
        h = 1e-3 * L; P2 = np.stack([np.interp(np.clip(t + h, 0, L), s, pts[:, k]) for k in range(3)], -1)
        P1 = np.stack([np.interp(np.clip(t - h, 0, L), s, pts[:, k]) for k in range(3)], -1)
        T = P2 - P1; T /= np.linalg.norm(T, axis=-1, keepdims=True) + 1e-12
        up = np.broadcast_to(np.asarray(su, float), T.shape).copy()
        par = np.abs((up * T).sum(-1)) > 0.95; up[par] = [1.0, 0, 0]
        N = np.cross(T, up); N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-12; B = np.cross(N, T)
        return P, T, N, B
    return f, L


def spazza(nome, prof, percorso, seme, colore, passo=0.008, tappi=True, rilievo=None, ridotto=0.25, ruvido=0.85, metallo=0.0,
           tappo_rilievo=None, smusso_testa=0.0):
    """Profilo chiuso prof [(a, b)] (a lungo N, b lungo B, antiorario) trascinato lungo percorso=(f, L).
    colore(U, V, Pw, Nw, parte) -> (dep, col) dà rilievo e tinta; rilievo(U, V) facoltativo si somma. Tappi alle due teste."""
    f, L = percorso
    a, b, s, na, nb = ricampiona(prof, passo)
    t = np.linspace(0, L, max(int(L / passo), 2) + 1)
    U, V = np.meshgrid(s, t, indexing="ij")
    P, T, N, B = f(t)
    Pg = P[None] + a[:, None, None] * N[None] + b[:, None, None] * B[None]
    if smusso_testa:                                    # teste tagliate a 45° fra due lati (giunto a ugnatura nei poligoni)
        Pg = Pg + (smusso_testa * a[:, None] * (2 * t[None] / L - 1))[..., None] * T[None]
    Ng = na[:, None, None] * N[None] + nb[:, None, None] * B[None]
    dep, col = colore(U, V, Pg, Ng, "fianco")
    if rilievo is not None: dep = dep + rilievo(U, V)
    out = [griglia_in_blender(nome, U, V, Pg, Ng, dep, col, ridotto, ruvido=ruvido, metallo=metallo)]
    if tappi:
        amin, amax, bmin, bmax = a.min(), a.max(), b.min(), b.max()
        aa, bb = np.meshgrid(np.arange(amin - passo, amax + passo * 1.5, passo), np.arange(bmin - passo, bmax + passo * 1.5, passo), indexing="ij")
        m = dentro_poligono(aa, bb, prof)
        for k, (tt, sg) in enumerate(((0.0, -1), (L, 1))):
            P1, T1, N1, B1 = (x[0] if x.ndim > 1 else x for x in f(np.array([tt])))
            Pc = P1 + aa[..., None] * N1 + bb[..., None] * B1 + (smusso_testa * aa * sg)[..., None] * T1
            Nc = np.broadcast_to(T1 * sg, Pc.shape).copy()
            if smusso_testa:
                nm = T1 * sg - smusso_testa * N1; Nc = np.broadcast_to(nm / np.linalg.norm(nm), Pc.shape).copy()
            d2, c2 = colore(aa, bb, Pc, Nc, "tappo%d" % k)
            if tappo_rilievo is not None: d2 = d2 + tappo_rilievo(aa, bb, k)
            o = griglia_in_blender(f"{nome}_t{k}", aa, bb, Pc, Nc, d2, c2, min(1.0, ridotto * 2), maschera=m, ruvido=ruvido, metallo=metallo, norm=False)
            if o: out.append(o)
    return out


def tornio(nome, prof, seme, colore, passo=0.008, ridotto=0.3, ruvido=0.85, metallo=0.0, a_giri=1.0, t0=0.0):
    """Solido girato attorno a z dal profilo aperto prof [(r, z)] (dall'asse in basso verso l'alto, poi dentro)."""
    prof = np.asarray(prof, float)
    a, b, s, na, nb = ricampiona(prof, passo, chiuso=False)
    rmax = max(a.max(), 0.02); nt = max(int(2 * math.pi * rmax * a_giri / passo), 24)
    th = t0 + np.linspace(0, 2 * math.pi * a_giri, nt + 1)
    U, V = np.meshgrid(s, th * rmax, indexing="ij")
    c, sn = np.cos(th), np.sin(th)
    Pg = np.stack([a[:, None] * c[None], a[:, None] * sn[None], np.broadcast_to(b[:, None], U.shape)], -1)
    # normale del profilo: (tb, -ta) → per un profilo che sale lungo l'esterno è verso fuori
    Ng = np.stack([na[:, None] * c[None], na[:, None] * sn[None], np.broadcast_to(nb[:, None], U.shape)], -1)
    dep, col = colore(U, V, Pg, Ng, "giro")
    return griglia_in_blender(nome, U, V, Pg, Ng, dep, col, ridotto, ruvido=ruvido, metallo=metallo)


def cucitura(dep, col, n):
    """Rende periodica lungo l'asse 0 una griglia fatta più lunga di n colonne (giro chiuso senza scalino)."""
    w = np.linspace(0, 1, n)[:, None]
    dep2 = dep[:-n].copy(); col2 = col[:-n].copy()
    dep2[:n] = dep[-n:] * (1 - w) + dep[:n] * w
    col2[:n] = col[-n:] * (1 - w[..., None]) + col[:n] * w[..., None]
    return dep2, col2


def parete_tonda(nome, R, z0, H, superficie, seme, verso=1, du=0.006, ridotto=0.2, ruvido=0.88, extra=None, giri=(0.0, 2 * math.pi)):
    """Faccia di muratura avvolta sul cilindro di raggio R (verso=1 fuori, -1 dentro). superficie(L, H, seme, du) -> U, V, dep, col."""
    t0, t1 = giri; L = (t1 - t0) * R; chiuso = abs(t1 - t0 - 2 * math.pi) < 1e-6
    ov = 0.12 if chiuso else 0.0
    U, V, dep, col = superficie(L + ov, H, seme, du)
    if chiuso:
        n = int(round(ov / du)); dep, col = cucitura(dep, col, n); U, V = U[:-n], V[:-n]
        U = U * (L / max(U.max(), 1e-9))
    if extra is not None: dep, col = extra(U, V, dep, col)
    th = t0 + U / R if verso > 0 else t1 - U / R
    c, s = np.cos(th), np.sin(th)
    Pg = np.stack([R * c, R * s, z0 + V], -1); Ng = np.stack([c * verso, s * verso, np.zeros_like(c)], -1)
    return griglia_in_blender(nome, U, V, Pg, Ng, dep, col, ridotto, ruvido=ruvido)


# ------------------------------------------------------------------ pietra: tinta, scaglie, patina
def tinta_pietra(PI, U, V, seme, k=0, chiazze=1.0):
    tinte = lin(np.array(PI["tinte"])); t = tinte[k % len(tinte)] * (0.9 + 0.2 * ((k * 0.618) % 1))
    g = 1 + PI.get("grana", 0.08) * vrum(U.shape, 9, seme) + 0.05 * vrum(U.shape, 3, seme + 1) + 0.06 * chiazze * vrum(U.shape, 40, seme + 2)
    return t[None, None, :] * g[..., None]


def invecchia(col, dep, U, V, Pw, Nw, seme, eta=1.0, muschio=0.0, licheni=1.0, bagnato=0.0, sporco_giu=0.0, neve=0.0):
    """Patina dei casi reali (vera di Dinan): licheni a chiazze chiare sulle facce in alto, colature scure sotto i bordi,
    muschio verde-oliva nei cavi e verso terra (USU-P04/P05/P06), bagnato che scurisce; neve sulle facce in su."""
    sh = U.shape; up = np.clip(Nw[..., 2], -1, 1); z = Pw[..., 2]
    cav = smooth(0.0, -0.006, dep - gaussian_filter(dep, 3))                   # cavi (giunti, scaglie): più scuri
    col = col * (1 - 0.35 * cav[..., None])
    col = col * (1 - min(0.12 * eta, 0.2)) + lin([0.42, 0.38, 0.3]) * min(0.12 * eta, 0.2)    # patina gialla-bruna
    if licheni > 0:
        n1 = vrum(sh, 22, seme + 11) + 0.5 * vrum(sh, 6, seme + 12)
        m = smooth(1.25, 1.8, n1) * (0.2 + 0.8 * smooth(-0.2, 0.8, up)) * min(1.0, 0.45 * eta * licheni)
        col = col * (1 - 0.55 * m[..., None]) + lin([0.68, 0.68, 0.62]) * (0.55 * m[..., None])
        n2 = vrum(sh, 6, seme + 13) + 0.5 * vrum(sh, 2, seme + 19); m2 = smooth(1.9, 2.4, n2) * min(1.0, 0.3 * eta * licheni)
        col = col * (1 - 0.6 * m2[..., None]) + lin([0.66, 0.6, 0.4]) * (0.6 * m2[..., None])        # lichene giallo-ocra
    if np.any(np.asarray(sporco_giu) > 0):                                                          # colature: più scure verso il basso delle facce
        st = (0.6 + 0.4 * np.abs(np.sin(U * 23.0 + vrum(sh, 30, seme + 14) * 0.8))) * smooth(0.3, -0.6, up)
        col = col * (1 - (0.28 * sporco_giu * st)[..., None])
    if muschio > 0:
        n3 = vrum(sh, 10, seme + 15) + 0.6 * vrum(sh, 3, seme + 16)
        m3 = np.clip((smooth(0.5, 1.4, n3) * (0.4 + 0.6 * cav) + 0.5 * smooth(0.35, 0.0, z) * smooth(0.2, 1.2, n3)) * muschio, 0, 1)
        m3 = m3 * smooth(-0.95, -0.2, up) ** 0.5 if False else m3
        col = col * (1 - 0.85 * m3[..., None]) + lin([0.26, 0.33, 0.12]) * (0.85 * m3[..., None]) * (0.8 + 0.3 * vrum(sh, 2, seme + 17))[..., None]
        dep = dep + 0.002 * m3 * smooth(0.6, 1.5, n3)
    if bagnato > 0:
        col = col * (1 - 0.3 * bagnato)
    if neve > 0:
        nv = smooth(0.35, 0.8, up) * smooth(-0.6, 0.4, vrum(sh, 25, seme + 18) + 0.6) * neve
        col = col * (1 - nv[..., None]) + lin([0.93, 0.95, 0.98]) * nv[..., None]; dep = dep + 0.025 * nv
    return col, dep


def scheggiature(U, V, seme, n, ru=(0.03, 0.08), prof=(0.008, 0.03), dove=None):
    """Scaglie staccate (USU-P02: segni isolati più forti del resto): conche a fondo piatto, chiare dove la pietra è fresca.
    dove(U, V) -> peso 0-1 di dove possono cadere (spigoli, bordo battuto dal secchio)."""
    r = np.random.default_rng(seme); d = np.zeros(U.shape); fresco = np.zeros(U.shape)
    pw = dove(U, V) if dove is not None else np.ones(U.shape)
    flat = pw.ravel(); tot = flat.sum()
    if tot <= 0 or n <= 0: return d, fresco
    idx = r.choice(len(flat), size=n, p=flat / tot)
    for i in idx:
        cu, cv = U.ravel()[i], V.ravel()[i]; a_ = r.uniform(*ru); b_ = a_ * r.uniform(0.5, 1.0); ang = r.uniform(0, math.pi)
        x = (U - cu) * math.cos(ang) + (V - cv) * math.sin(ang); y = -(U - cu) * math.sin(ang) + (V - cv) * math.cos(ang)
        q = (x / a_) ** 2 + (y / b_) ** 2
        if not (q < 1).any(): continue
        pr = r.uniform(*prof); conca = pr * np.clip(1 - q, 0, 1) ** 0.35                    # fondo piatto, bordo vivo
        d = np.minimum(d, -conca); fresco = np.maximum(fresco, smooth(0.0, 0.4, 1 - q))
    return d, fresco


# ------------------------------------------------------------------ legno all'aperto
def legno_fuori(U, V, mat, seme, eta=1.0, lungo_v=True, marcio=0.0, bagnato=0.0):
    """Legno di travi, doghe e assi all'aperto: grigio (USU-L01/L08), fibra in rilievo (L03), marcio scuro e cedevole (L02/L05)."""
    col, dep = legno(U, V, mat, seme, verticale=not lungo_v, eta=eta * 2.2)
    sh = U.shape; g = vrum(sh, 3, seme + 3) if lungo_v else vrum(sh, 3, seme + 3)
    fib = MF.vrum_a(sh, 1, 40, seme + 4) if lungo_v else MF.vrum_a(sh, 40, 1, seme + 4)
    dep = dep + 0.0012 * min(eta, 2) * fib
    if marcio > 0:
        m = np.clip(marcio * smooth(0.2, 1.4, vrum(sh, 18, seme + 5) + 0.4), 0, 1)
        col = col * (1 - 0.55 * m[..., None]) + lin([0.12, 0.1, 0.08]) * (0.55 * m[..., None]); dep = dep - 0.004 * m
    if bagnato > 0: col = col * (1 - 0.4 * bagnato)
    return col, dep


# ------------------------------------------------------------------ acqua
def materiale_acqua(nome, colore=(0.04, 0.09, 0.08), torbida=0.35, ruvido=0.04):
    import bpy
    m = bpy.data.materials.new(nome); m.use_nodes = True; p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*colore, 1); p.inputs["Roughness"].default_value = ruvido
    p.inputs["IOR"].default_value = 1.333; p.inputs["Transmission Weight"].default_value = 1 - torbida
    p.inputs["Alpha"].default_value = 0.92
    return m


def acqua_piana(nome, poly, z, seme, colore=(0.04, 0.09, 0.08), torbida=0.35, anelli=(), passo=0.015, onde=0.002, verde_bordo=0.0):
    """Specchio d'acqua dentro il poligono [(x, y)] alla quota z: increspature fini e cerchi dove cade un getto."""
    import bpy
    poly = np.asarray(poly, float); x0, y0 = poly.min(0) - passo; x1, y1 = poly.max(0) + passo
    X, Y = np.meshgrid(np.arange(x0, x1 + passo / 2, passo), np.arange(y0, y1 + passo / 2, passo), indexing="ij")
    m = dentro_poligono(X, Y, poly); m = m | np.roll(m, 1, 0) | np.roll(m, -1, 0) | np.roll(m, 1, 1) | np.roll(m, -1, 1)
    Zw = onde * (0.6 * vrum(X.shape, 8, seme) + 0.4 * vrum(X.shape, 3, seme + 1))
    for (cx, cy, forza) in anelli:
        r = np.hypot(X - cx, Y - cy); Zw = Zw + forza * 0.006 * np.cos(r * 60) * np.exp(-r / 0.25)
    nu, nv = X.shape; me = bpy.data.meshes.new(nome); idx = np.arange(nu * nv).reshape(nu, nv)
    q = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1)
    mc = m[:-1, :-1] & m[1:, :-1] & m[1:, 1:] & m[:-1, 1:]; q = q[mc].reshape(-1, 4)
    usati = np.unique(q); nn = -np.ones(nu * nv, int); nn[usati] = np.arange(len(usati)); q2 = nn[q]
    P = np.stack([X, Y, z + Zw], -1).reshape(-1, 3)[usati]
    me.vertices.add(len(usati)); me.vertices.foreach_set("co", P.astype(np.float32).ravel())
    me.loops.add(q2.size); me.loops.foreach_set("vertex_index", q2.ravel()); me.polygons.add(len(q2))
    me.polygons.foreach_set("loop_start", np.arange(0, q2.size, 4)); me.polygons.foreach_set("loop_total", np.full(len(q2), 4)); me.update()
    me.materials.append(materiale_acqua(nome, colore, torbida)); o = bpy.data.objects.new(nome, me); bpy.context.scene.collection.objects.link(o)
    o.data.shade_smooth(); return o


def tubo(nome, punti, r, colore, seme=0, passo=None, materiale=None, metallo=0.0, ruvido=0.7, lati=10, torto=0.0):
    """Tubo lungo una polilinea 3D (corda, catena di ferro piegato, getto d'acqua, ramo). torto: righe della corda ritorta."""
    import bpy
    f, L = percorso_polilinea(punti)
    n = max(int(L / (passo or max(float(np.max(r)) * 1.2, 0.004))), 2); t = np.linspace(0, L, n + 1); P, T, N, B = f(t)
    rr = np.interp(t, np.linspace(0, L, len(r)), np.asarray(r, float)) if np.ndim(r) else np.full(t.shape, float(r))
    th = np.linspace(0, 2 * math.pi, lati + 1)
    Pg = P[None] + rr[None, :, None] * (np.cos(th)[:, None, None] * N[None] + np.sin(th)[:, None, None] * B[None])
    me = bpy.data.meshes.new(nome); nu, nv = Pg.shape[:2]; idx = np.arange(nu * nv).reshape(nu, nv)
    q = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4)
    me.vertices.add(nu * nv); me.vertices.foreach_set("co", Pg.reshape(-1, 3).astype(np.float32).ravel())
    me.loops.add(q.size); me.loops.foreach_set("vertex_index", q.ravel()); me.polygons.add(len(q))
    me.polygons.foreach_set("loop_start", np.arange(0, q.size, 4)); me.polygons.foreach_set("loop_total", np.full(len(q), 4)); me.update()
    if materiale is None:
        m = bpy.data.materials.new(nome); m.use_nodes = True; p = m.node_tree.nodes["Principled BSDF"]
        p.inputs["Roughness"].default_value = ruvido; p.inputs["Metallic"].default_value = metallo
        if torto:                                                                 # corda: trefoli a spirale dipinti in un'immagine
            from porta import immagine
            Uc, Vc = np.meshgrid(np.linspace(0, 1, 32), np.linspace(0, L, max(int(L / 0.004), 8)), indexing="ij")
            sp = np.sin(2 * math.pi * (Uc * 3 + Vc / torto)); c = lin(np.array(colore)) * (0.75 + 0.25 * smooth(-0.6, 0.9, sp))[..., None]
            tx = m.node_tree.nodes.new("ShaderNodeTexImage"); tx.image = immagine(nome + "_c", SRGB(c), True)
            m.node_tree.links.new(tx.outputs["Color"], p.inputs["Base Color"])
            uv = me.uv_layers.new(name="UV"); uu, vv = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv), indexing="ij")
            uv.data.foreach_set("uv", np.stack([uu.ravel()[q.ravel()], vv.ravel()[q.ravel()]], -1).ravel())
        else:
            p.inputs["Base Color"].default_value = (*lin(np.array(colore)), 1)
        materiale = m
    me.materials.append(materiale); o = bpy.data.objects.new(nome, me); bpy.context.scene.collection.objects.link(o); o.data.shade_smooth()
    return o


def getto(nome, origine, direzione, v0, z_fine, r=0.007, seme=0):
    """Getto d'acqua da una cannella: parabola di caduta fino a z_fine, che si assottiglia e si apre un poco."""
    o = np.asarray(origine, float); d = np.asarray(direzione, float); d = d / np.linalg.norm(d)
    pts = []; t = 0.0
    while True:
        p = o + d * v0 * t + np.array([0, 0, -4.9 * t * t]); pts.append(p)
        if p[2] <= z_fine or t > 2: break
        t += 0.01
    rr = np.linspace(r, r * 0.7, len(pts))
    return tubo(nome, pts, rr, (0.7, 0.8, 0.85), materiale=materiale_acqua(nome, (0.6, 0.7, 0.72), 0.1, 0.02), lati=8)


def ferro_materiale(nome, FE, ruggine=0.5):
    import bpy
    m = bpy.data.materials.new(nome); m.use_nodes = True; p = m.node_tree.nodes["Principled BSDF"]
    c = np.array(FE["colori"]["base"]) * (1 - ruggine * 0.3) + np.array(FE["colori"].get("ruggine", [0.42, 0.24, 0.14])) * ruggine * 0.3
    p.inputs["Base Color"].default_value = (*lin(c), 1); p.inputs["Metallic"].default_value = 0.7; p.inputs["Roughness"].default_value = 0.6
    return m


def sasso_vero(nome, centro, L, seme, PI, eta=1.0, muschio=0.0, ang=0.0, affonda=0.25, schiaccia=None, ruvido=0.9):
    """Sasso irregolare dal generatore del masso (E2111: ellissoide, piani di frattura, rugosità a legge di potenza,
    faccia d'appoggio), con la tinta della pietra del pezzo per vertice; mezzo affondato nel terreno (affonda = quota di H)."""
    import bpy, trimesh, masso as MSS
    REGM = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "regole", "masso.json"), encoding="utf-8"))
    rng = np.random.default_rng(seme)
    m, disp = MSS.sasso(L, rng, ca=schiaccia, su=REGM["superficie"]["rugosita"])
    R = np.array([[math.cos(ang), -math.sin(ang), 0], [math.sin(ang), math.cos(ang), 0], [0, 0, 1]])
    V = m.vertices @ R.T; H = V[:, 2].max(); V = V + np.array(centro) - (0, 0, affonda * H); F = np.asarray(m.faces)
    P = m.vertices / max(L, 0.05)
    base = np.array(np.mean(PI["tinte"], 0)) if "tinte" in PI else np.array([0.5, 0.48, 0.44])
    ch = 0.08 * MSS.rumore3(P, 3, rng) + 0.05 * MSS.rumore3(P, 12, rng)
    col = lin(base * 0.78)[None, :] * (1 + ch)[:, None] * (1 - 0.25 * np.clip(-disp / (disp.std() + 1e-9), 0, 2) / 2)[:, None]
    nz = m.vertex_normals[:, 2]; zrel = (V[:, 2] - V[:, 2].min()) / max(H, 1e-6)
    lic = np.clip(MSS.rumore3(P, 5, rng) - 1.0, 0, 1) * smooth(-0.2, 0.6, nz) * min(1.0, 0.5 * eta)
    col = col * (1 - 0.6 * lic[:, None]) + lin([0.72, 0.72, 0.66]) * 0.6 * lic[:, None]
    if muschio > 0:
        mu = np.clip((MSS.rumore3(P, 4, rng) * 0.5 + 0.6) * smooth(0.55, 0.1, zrel) * muschio, 0, 1)
        col = col * (1 - 0.8 * mu[:, None]) + lin([0.26, 0.33, 0.12]) * 0.8 * mu[:, None]
    col = col * (1 - 0.3 * smooth(0.35, 0.05, zrel))[:, None]                        # piede umido, sporco di terra
    me = bpy.data.meshes.new(nome)
    me.vertices.add(len(V)); me.vertices.foreach_set("co", V.astype(np.float32).ravel())
    me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.ravel())
    me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, F.size, 3)); me.polygons.foreach_set("loop_total", np.full(len(F), 3))
    me.update()
    at = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    at.data.foreach_set("color", np.concatenate([np.clip(col, 0, 1), np.ones((len(V), 1))], 1).astype(np.float32).ravel())
    mt = bpy.data.materials.new(nome); mt.use_nodes = True; nt = mt.node_tree; p = nt.nodes["Principled BSDF"]
    p.inputs["Roughness"].default_value = ruvido
    a = nt.nodes.new("ShaderNodeAttribute"); a.attribute_name = "Col"; nt.links.new(a.outputs["Color"], p.inputs["Base Color"])
    me.materials.append(mt); o = bpy.data.objects.new(nome, me); bpy.context.scene.collection.objects.link(o)
    me.shade_smooth() if hasattr(me, "shade_smooth") else None
    return o


def maglia_colori(nome, V, F, C, ruvido=0.9, due_facce=True, liscio=True):
    """Maglia a triangoli con colore per vertice (C in sRGB 0-1), come le maglie dei vegetali."""
    import bpy
    V = np.asarray(V, np.float32); F = np.asarray(F, int); C = np.asarray(C, float)
    if len(V) == 0 or len(F) == 0: return None
    me = bpy.data.meshes.new(nome)
    me.vertices.add(len(V)); me.vertices.foreach_set("co", V.ravel())
    me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.ravel())
    me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, F.size, 3)); me.polygons.foreach_set("loop_total", np.full(len(F), 3))
    me.update()
    at = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    at.data.foreach_set("color", np.concatenate([np.clip(C, 0, 1) ** 2.2, np.ones((len(V), 1))], 1).astype(np.float32).ravel())
    mt = bpy.data.materials.new(nome); mt.use_nodes = True; nt = mt.node_tree; p = nt.nodes["Principled BSDF"]
    p.inputs["Roughness"].default_value = ruvido
    a = nt.nodes.new("ShaderNodeAttribute"); a.attribute_name = "Col"; nt.links.new(a.outputs["Color"], p.inputs["Base Color"])
    mt.use_backface_culling = not due_facce
    me.materials.append(mt); o = bpy.data.objects.new(nome, me); bpy.context.scene.collection.objects.link(o)
    if liscio:
        for pl in me.polygons: pl.use_smooth = True
    return o


def ciuffi(nome, punti, h, colori, seme, fili=(6, 14), piega=0.25, largo=(0.004, 0.009), spargi=0.05):
    """Ciuffi di fili (erba fra le pietre, canne lungo le sponde): ogni punto 3D è la base di un ciuffo; fili come
    vegetali.fili_d_erba (lama a due triangoli che si piega), colori sRGB scelti a caso fra quelli dati."""
    rng = np.random.default_rng(seme); V, F, C = [], [], []
    for p in punti:
        for _ in range(int(rng.integers(*fili))):
            x, y, z = p[0] + rng.normal(0, spargi), p[1] + rng.normal(0, spargi), p[2]
            a = rng.uniform(0, 2 * np.pi); hh = rng.uniform(*h); w = rng.uniform(*largo)
            lx, ly = rng.normal(0, piega) * hh, rng.normal(0, piega) * hh; k = len(V)
            V += [(x - w * np.cos(a), y - w * np.sin(a), z - 0.01), (x + w * np.cos(a), y + w * np.sin(a), z - 0.01),
                  (x + lx * 0.4 - w * 0.5 * np.cos(a), y + ly * 0.4 - w * 0.5 * np.sin(a), z + hh * 0.55), (x + lx, y + ly, z + hh * (1 - 0.3 * piega))]
            F += [(k, k + 1, k + 2), (k + 1, k + 3, k + 2)]
            t = np.array(colori[rng.integers(len(colori))]) * rng.uniform(0.75, 1.2); C += [t * 0.55, t * 0.55, t * 0.85, t]
    return maglia_colori(nome, V, F, C, 0.85, True, False)


def sassi_uniti(nome, posti, seme, PI, eta=1.0, muschio=0.0, bagnato_sotto=None, suddivisioni=3, rug=0.045, ruvido=0.9, tinta=None):
    """Molti sassi in un solo oggetto (letto del torrente, sponde, pile a secco, pietre del guado, copertina a coltello).
    posti = [(centro, L, ang, (b/a, c/a) o None, affonda, K)] ; ogni sasso dal generatore del masso (ellissoide, piani di
    frattura, rugosità a legge di potenza), base spianata, tinta della pietra per vertice, licheni sopra, muschio e
    bagnato sotto la quota bagnato_sotto (linea d'acqua)."""
    import masso as MSS
    REGM = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "regole", "masso.json"), encoding="utf-8"))
    su = REGM["superficie"]["rugosita"]; rng = np.random.default_rng(seme)
    tinte = lin(np.array(tinta if tinta is not None else PI.get("tinte", [[0.5, 0.48, 0.44]])))
    VV, FF, CC, n = [], [], [], 0
    for i, (c, L, ang, forma, aff, K) in enumerate(posti):
        ba, ca = forma if forma else (rng.uniform(0.6, 0.95), 0.0)
        if not ca: ca = rng.uniform(0.4, 0.7) * ba
        m, disp = MSS.roccia(ba, ca, K if K is not None else rng.integers(3, 12), rug, su["esponente"], su["frequenze"], int(rng.integers(1e9)), suddivisioni=suddivisioni)
        v = np.asarray(m.vertices); z0 = v[:, 2].min(); H0 = v[:, 2].max() - z0
        v[:, 2] = np.maximum(v[:, 2], z0 + rng.uniform(0.06, 0.16) * H0)
        s = L / max(np.ptp(v[:, 0]), np.ptp(v[:, 1]), 1e-6); v = v * s; disp = disp * s
        R = np.array([[math.cos(ang), -math.sin(ang), 0], [math.sin(ang), math.cos(ang), 0], [0, 0, 1]]) if np.ndim(ang) == 0 else np.asarray(ang)
        v = v - [(v[:, 0].max() + v[:, 0].min()) / 2, (v[:, 1].max() + v[:, 1].min()) / 2, v[:, 2].min()]
        H = v[:, 2].max(); v = v @ R.T + np.asarray(c, float) - (0, 0, aff * H)
        nz = m.vertex_normals @ R.T; nz = nz[:, 2]
        P = m.vertices / max(L, 0.05)
        t = tinte[rng.integers(len(tinte))] * rng.uniform(0.62, 0.9)                     # come sasso_vero: le tinte del json sono la pietra asciutta al sole
        col = t[None, :] * (1 + 0.14 * MSS.rumore3(P, 3, rng) + 0.08 * MSS.rumore3(P, 11, rng))[:, None] * (1 - 0.22 * np.clip(-disp / (disp.std() + 1e-9), 0, 2))[:, None]
        lic = np.clip(MSS.rumore3(P, 5, rng) - 1.1, 0, 1) * smooth(-0.1, 0.7, nz) * min(1.0, 0.45 * eta)
        col = col * (1 - 0.5 * lic[:, None]) + lin([0.66, 0.66, 0.6]) * 0.5 * lic[:, None]
        zr = (v[:, 2] - v[:, 2].min()) / max(np.ptp(v[:, 2]), 1e-6)
        if muschio > 0:
            mu = np.clip((MSS.rumore3(P, 4, rng) * 0.5 + 0.5) * (0.4 + 0.6 * smooth(0.6, 0.1, zr)) * muschio, 0, 1) * smooth(-0.6, 0.3, nz)
            col = col * (1 - 0.8 * mu[:, None]) + lin([0.24, 0.31, 0.11]) * 0.8 * mu[:, None]
        if bagnato_sotto is not None:
            w = smooth(bagnato_sotto + 0.05, bagnato_sotto - 0.02, v[:, 2]); col = col * (1 - 0.4 * w[:, None])
            al = smooth(bagnato_sotto + 0.01, bagnato_sotto - 0.06, v[:, 2]) * 0.5                            # velo d'alghe sotto il pelo
            col = col * (1 - al[:, None]) + lin([0.2, 0.24, 0.12]) * al[:, None]
        col = col * (1 - 0.25 * smooth(0.3, 0.0, zr))[:, None]
        VV.append(v); FF.append(np.asarray(m.faces) + n); CC.append(col); n += len(v)
    if not VV: return None
    C = np.vstack(CC); C = np.clip(C, 0, 1) ** (1 / 2.2)                     # maglia_colori vuole sRGB
    return maglia_colori(nome, np.vstack(VV), np.vstack(FF), C, ruvido, False, True)
