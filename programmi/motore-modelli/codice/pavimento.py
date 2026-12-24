# Pavimento in assi (a correre, a spina di pesce, a quadrotti), come pezzo della libreria di regole (24/12).
# Libreria: assi(X0, X1, Y0, Y1, seme, P, mat, eta, porta, posto, sporco, passaggio, rumore) -> U, V, profondità, colore.
#   La usano stanza.py (pavimento dell'angolo, con il passaggio porta -> posto a tavola) e questo script (tratto a sé).
# Uso a sé:  python3 pavimento.py SEME CARTELLA   (SCHEDE='{"materiale":"quercia"}', CURSORI='{"usura":1,...}')
#   -> CARTELLA/pavimento.blend + pavimento.json. Il tratto a sé ha una porta su un lato scelta dal seme:
#      il passaggio consumato va dalla porta a un punto dentro, come in una stanza vera.
# Colori: dalla scheda del legno (regole/materiali/legno-*.json); misure da regole/pavimento.json.
import math, os, sys, json
import numpy as np

def lin(c): c = np.asarray(c, float); return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def smooth(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def rumore2(U, V, freq, n=6, seme=0):
    r = np.random.default_rng(seme); acc = np.zeros_like(U)
    for i in range(n):
        a = r.random() * math.pi; f = freq * (0.6 + 0.8 * r.random())
        acc += np.sin(2 * math.pi * f * (U * math.cos(a) + V * math.sin(a)) + r.random() * 6.283)
    return acc / math.sqrt(n / 2)

def assi(X0, X1, Y0, Y1, seme, P, mat, eta=1.0, porta=None, posto=None, sporco=0.0, passaggio=0.0, storte=0.0006, du=0.005):
    """P: asse_largo, asse_largo_campo, asse_lungo, asse_lungo_campo, travetti_passo. mat: scheda materiale/1 del legno.
    Lo sporco sta lungo i lati X0 e Y1 (i muri dietro e sinistro della stanza)."""
    U, V = np.meshgrid(np.arange(X0, X1 + du, du), np.arange(Y0, Y1 + du, du), indexing="ij")
    r = np.random.default_rng(seme)
    PER_X = (X1 - X0) >= (Y1 - Y0)
    AL_m, AL_c, AS_m, AS_c = P["asse_largo"], P["asse_largo_campo"], P["asse_lungo"], P["asse_lungo_campo"]
    posa = P.get("posa", "a correre")
    if posa == "a correre":
        A, B = (U - X0, Y1 - V) if PER_X else (Y1 - V, U - X0)
        LA, LB = (X1 - X0, Y1 - Y0) if PER_X else (Y1 - Y0, X1 - X0)
        yb = [0.0]
        while yb[-1] < LB + 0.2: yb.append(yb[-1] + float(np.clip(r.uniform(0.85, 1.15) * AL_m, *AL_c)))
        yb = np.array(yb)
        fila = np.clip(np.searchsorted(yb, B, side="right") - 1, 0, len(yb) - 2)
        ya_, yz_ = yb[fila], yb[fila + 1]
        nt = int(LA / AS_c[0]) + 3                                    # teste delle assi sfalsate per fila
        teste = [np.cumsum(np.r_[-r.uniform(0, AS_m), np.clip(r.uniform(0.6, 1.4, nt) * AS_m, *AS_c)]) for _ in range(len(yb))]
        pezzo = np.zeros(U.shape, int); xa = np.zeros(U.shape); xz = np.zeros(U.shape)
        for f in range(len(yb) - 1):
            m = fila == f; tt = teste[f]; j = np.clip(np.searchsorted(tt, A[m], side="right") - 1, 0, len(tt) - 2)
            pezzo[m] = f * 100 + j; xa[m] = tt[j]; xz[m] = tt[j + 1]
        lungo = A - xa; lung = xz - xa; trav = B - (ya_ + yz_) / 2; mezza = (yz_ - ya_) / 2
    else:
        # posature a moduli (spina di pesce, quadrotti): assi tutte uguali, larghezza w e lunghezza n·w
        w = float(np.clip(AL_m * 0.6, 0.07, 0.12)); n = int(P.get("assi_per_modulo", 5)); Lp = n * w
        ang = math.radians(45.0 if posa == "a spina di pesce" else 0.0)
        Uc, Vc = U - X0, V - Y0
        x = Uc * math.cos(ang) + Vc * math.sin(ang); y = -Uc * math.sin(ang) + Vc * math.cos(ang)
        pezzo = np.full(U.shape, -1); lungo = np.zeros(U.shape); lung = np.full(U.shape, Lp); trav = np.zeros(U.shape); mezza = np.full(U.shape, w / 2)
        if posa == "a spina di pesce":
            # reticolo t1 = (w, w), t2 = (L, -L): ogni cella ha un'asse orizzontale in (o) e una verticale in (o + (0, w))
            M = np.linalg.inv(np.array([[w, Lp], [w, -Lp]])); fi = M[0, 0] * x + M[0, 1] * y; fj = M[1, 0] * x + M[1, 1] * y
            i0 = np.floor(fi).astype(int); j0 = np.floor(fj).astype(int)
            for di in range(-n - 1, 2):
                for dj in (-1, 0, 1):
                    i = i0 + di; j = j0 + dj; ox = i * w + j * Lp; oy = i * w - j * Lp
                    h = (pezzo < 0) & (x >= ox) & (x < ox + Lp) & (y >= oy) & (y < oy + w)
                    pezzo[h] = ((i * 7919 + j * 104729) % 100000 * 2)[h]; lungo[h] = (x - ox)[h]; trav[h] = (y - oy - w / 2)[h]
                    v = (pezzo < 0) & (x >= ox) & (x < ox + w) & (y >= oy + w) & (y < oy + w + Lp)
                    pezzo[v] = ((i * 7919 + j * 104729) % 100000 * 2 + 1)[v]; lungo[v] = (y - oy - w)[v]; trav[v] = (x - ox - w / 2)[v]
        else:   # a quadrotti: quadrati di n assi, il verso si alterna a scacchiera
            qi = np.floor(x / Lp).astype(int); qj = np.floor(y / Lp).astype(int); lx = x - qi * Lp; ly = y - qj * Lp
            oriz = (qi + qj) % 2 == 0
            k = np.where(oriz, np.floor(ly / w), np.floor(lx / w)).astype(int)
            pezzo = ((qi + 500) * 1000 + (qj + 500)) * n + k
            lungo = np.where(oriz, lx, ly); trav = np.where(oriz, ly, lx) - (k + 0.5) * w
        pezzo = np.unique(np.maximum(pezzo, 0), return_inverse=True)[1].reshape(U.shape)
        A, B = lungo, trav; LA = 0
    bordo = np.minimum(mezza - np.abs(trav), np.minimum(lungo, lung - lungo))
    fes = 0.0016; dentro = smooth(fes, fes + 0.0025, bordo); pid = pezzo
    off = r.normal(0, storte, pid.max() + 1)[pid]                      # assi non complanari
    coppa = 0.0005 * (1 - (trav / mezza) ** 2)
    dep = dentro * (off - coppa) - (1 - dentro) * 0.003
    pas = np.zeros(U.shape)
    if porta is not None and posto is not None and passaggio > 0:      # passaggio consumato porta -> posto
        a = np.array(porta, float); b = np.array(posto, float); ab = b - a
        t = np.clip(((U - a[0]) * ab[0] + (V - a[1]) * ab[1]) / (ab @ ab), 0, 1)
        d = np.hypot(U - (a[0] + ab[0] * t), V - (a[1] + ab[1] * t))
        pas = smooth(0.42, 0.1, d + 0.06 * rumore2(U, V, 1.8, 4, seme + 11)) * min(passaggio / 0.6, 1.6)
    dep = dep - 0.0006 * pas * dentro; pas = np.clip(pas, 0, 1)
    # venatura (anelli quasi paralleli, centro per asse), colori dalla scheda del legno
    c0 = {k: lin(v) for k, v in mat["colori"].items()}; passo = mat.get("passo_anelli", 0.005); contr = mat.get("contrasto_vena", 0.5)
    cu = r.normal(0, 0.06, pid.max() + 1)[pid]; cv = r.choice([-1, 1], pid.max() + 1)[pid] * r.uniform(0.05, 0.12, pid.max() + 1)[pid]
    w = rumore2(lungo * 0.08, trav, 9, 5, seme + 12)
    rr = np.hypot(trav - cu, cv) + 0.0012 * w + 0.002 * np.sin(lungo * 3 + pid)
    anelli = smooth(0.55, 0.95, 0.5 + 0.5 * np.sin(rr * 2 * math.pi / passo)) * contr
    tinta = 1 - 0.10 * (eta - 1)                                       # come legno.py: col tempo un po' più scuro
    base = c0["base"] * tinta * (0.85 + 0.3 * r.random(pid.max() + 1))[pid][..., None]
    col = base * (1 - anelli * (1 - 0.6 * pas))[..., None] + c0["vena"][None, None, :] * (anelli * (1 - 0.6 * pas))[..., None]
    col = col + np.minimum(c0["chiaro"] * 1.15, 1) * 0.35 * pas[..., None] - col * 0.35 * pas[..., None]
    fessura = c0["vena"] * 0.18
    col = col * (1 - 0.8 * (1 - dentro))[..., None] + fessura * 0.8 * (1 - dentro)[..., None]
    if sporco > 0:                                                     # sporco lungo i muri: la scopa non arriva
        mur = smooth(0.09, 0.0, np.minimum(U - X0, Y1 - V))
        col = col * (1 - sporco * mur[..., None]) + c0["vena"] * 0.3 * sporco * mur[..., None]
    if posa != "a correre":                                            # chiodi alle teste di ogni asse, due per testa
        dl = np.minimum(np.abs(lungo - 0.025), np.abs(lung - lungo - 0.025)); dt = np.abs(np.abs(trav) - (mezza - 0.02))
        ch = smooth(0.0045, 0.0028, np.hypot(dl, dt)) * (mezza > 0.03)
        col = col * (1 - 0.85 * ch[..., None]) + c0["vena"] * 0.12 * 0.85 * ch[..., None]; dep = dep - 0.0006 * ch
    for xt in (np.arange(r.uniform(0.15, P["travetti_passo"]), LA, P["travetti_passo"]) if posa == "a correre" else []):   # chiodi: due per asse a ogni travetto
        for f in range(len(yb) - 1):
            for yy in (yb[f] + 0.03, yb[f + 1] - 0.03):
                sel = (np.abs(A - xt) < 0.02) & (np.abs(B - yy) < 0.02)
                if not sel.any(): continue
                d = np.hypot(A[sel] - xt - r.normal(0, 0.004), B[sel] - yy)
                ch = smooth(0.0045, 0.0028, d); col[sel] = col[sel] * (1 - 0.85 * ch[:, None]) + c0["vena"] * 0.12 * 0.85 * ch[:, None]
                dep[sel] = dep[sel] - 0.0006 * ch
    return U, V, dep, col, {"per_x": PER_X, "asse_largo_m": AL_m, "posa": posa}

def passaggio(U, V, porta, posto, seme, forza):
    """Fascia consumata dalla porta a un punto dentro (0-1), calcolata dalla disposizione."""
    if porta is None or posto is None or forza <= 0: return np.zeros(U.shape)
    a = np.array(porta, float); b = np.array(posto, float); ab = b - a
    t = np.clip(((U - a[0]) * ab[0] + (V - a[1]) * ab[1]) / (ab @ ab), 0, 1)
    d = np.hypot(U - (a[0] + ab[0] * t), V - (a[1] + ab[1] * t))
    return np.clip(smooth(0.42, 0.1, d + 0.06 * rumore2(U, V, 1.8, 4, seme + 11)) * min(forza / 0.6, 1.6), 0, 1)

def moduli(x, y, w, l, posa, r):
    """Pezzi tagliati tutti uguali (w × l) in una posa: indice del pezzo, coordinate lungo/traverso, mezza larghezza,
    lunghezza, colore alterno (scacchiera). x, y già nel verso della stanza."""
    if posa in ("a quadri diagonale",):
        c, s_ = math.cos(math.pi / 4), math.sin(math.pi / 4); x, y = x * c + y * s_, -x * s_ + y * c
    sh = x.shape; alt = np.zeros(sh, bool); mezza = np.full(sh, w / 2); lung = np.full(sh, l)
    if posa in ("a correre", "sfalsata"):
        fila = np.floor(y / w).astype(int)
        off = (fila % 2) * l / 2 if posa == "sfalsata" else np.random.default_rng(int(r.integers(1 << 30))).uniform(0, l, fila.max() - fila.min() + 1)[fila - fila.min()]
        xx = x + off; k = np.floor(xx / l).astype(int)
        pid = (fila + 5000) * 100000 + (k + 50000); lungo = xx - k * l; trav = y - (fila + 0.5) * w
    elif posa == "a spina di pesce":
        n = max(2, int(round(l / w))); Lp = n * w; lung[:] = Lp
        M = np.linalg.inv(np.array([[w, Lp], [w, -Lp]])); fi = M[0, 0] * x + M[0, 1] * y; fj = M[1, 0] * x + M[1, 1] * y
        i0 = np.floor(fi).astype(int); j0 = np.floor(fj).astype(int)
        pid = np.full(sh, -1); lungo = np.zeros(sh); trav = np.zeros(sh)
        for di in range(-n - 1, 2):
            for dj in (-1, 0, 1):
                i = i0 + di; j = j0 + dj; ox = i * w + j * Lp; oy = i * w - j * Lp; base = (i * 7919 + j * 104729) % 100000 * 2
                h = (pid < 0) & (x >= ox) & (x < ox + Lp) & (y >= oy) & (y < oy + w)
                pid[h] = base[h]; lungo[h] = (x - ox)[h]; trav[h] = (y - oy - w / 2)[h]
                v = (pid < 0) & (x >= ox) & (x < ox + w) & (y >= oy + w) & (y < oy + w + Lp)
                pid[v] = base[v] + 1; lungo[v] = (y - oy - w)[v]; trav[v] = (x - ox - w / 2)[v]
    elif posa == "a quadrotti":
        n = max(2, int(round(l / w))); Lp = n * w; lung[:] = Lp
        qi = np.floor(x / Lp).astype(int); qj = np.floor(y / Lp).astype(int); lx = x - qi * Lp; ly = y - qj * Lp
        oriz = (qi + qj) % 2 == 0; k = np.where(oriz, np.floor(ly / w), np.floor(lx / w)).astype(int)
        pid = ((qi + 500) * 1000 + (qj + 500)) * n + k; lungo = np.where(oriz, lx, ly); trav = np.where(oriz, ly, lx) - (k + 0.5) * w
    else:   # a scacchiera due colori, a quadri diagonale: quadrati l × l
        qi = np.floor(x / l).astype(int); qj = np.floor(y / l).astype(int); mezza[:] = l / 2
        pid = (qi + 5000) * 100000 + (qj + 50000); lungo = x - qi * l; trav = y - (qj + 0.5) * l; alt = (qi + qj) % 2 == 1
    pid = np.unique(np.maximum(pid, 0), return_inverse=True)[1].reshape(sh)
    bordo = np.minimum(mezza - np.abs(trav), np.minimum(lungo, lung - lungo))
    return pid, bordo, alt

def tessere(U, V, seme, mat, pid, bordo, alt, giunto, pas, sporco, rilievo=0.0012, smusso=0.004, eta=1.0):
    """Superficie di pezzi tagliati (cotto, mattoni, piastrelle, lastre): giunto di malta, smusso, piano un po' storto
    per pezzo, grana; colori dalla scheda del materiale (tinte, tinte_b per il secondo colore, malta)."""
    from muro import vrum
    r = np.random.default_rng(seme); n = pid.max() + 1
    dentro = smooth(giunto, giunto + smusso, bordo)
    storto = r.normal(0, 0.0007, n)[pid] + r.normal(0, 0.0015, n)[pid] * 0  # pezzi non complanari
    grana = vrum(U.shape, 6, seme + 1); larga = vrum(U.shape, 30, seme + 2)
    dep = dentro * (storto + rilievo * smooth(0, 0.02, bordo - giunto) + 0.00025 * grana) - (1 - dentro) * 0.003
    # spigoli scheggiati dove si cammina e col tempo
    sch = smooth(0.012, 0.0, bordo - giunto) * np.clip(vrum(U.shape, 3, seme + 3) - 1.2 + 0.5 * (eta - 1) + 0.6 * pas, 0, 1)
    dep = dep - 0.002 * sch * dentro - 0.0005 * pas * dentro
    ta = lin(np.array(mat["tinte"])); tb = lin(np.array(mat.get("tinte_b", mat["tinte"])))
    ia = r.integers(0, len(ta), n)[pid]; ib = r.integers(0, len(tb), n)[pid]
    t = np.where(alt[..., None], tb[ib], ta[ia]) * (0.9 + 0.2 * r.random(n))[pid][..., None]
    col = t * (1 + mat.get("grana", 0.06) * grana + mat.get("chiazze", 0.1) * 0.5 * larga)[..., None]
    col = col * (1 - 0.25 * sch[..., None])
    col = col + (np.minimum(t * 1.2, 1) - col) * 0.35 * pas[..., None]                 # consumato e lucido nel passaggio
    mal = lin(mat.get("malta", (0.6, 0.56, 0.5))) * (0.9 + 0.1 * grana[..., None])
    col = col * dentro[..., None] + mal * (1 - dentro)[..., None]
    col = col * (1 - 0.45 * (smooth(giunto + smusso, giunto, bordo) * dentro)[..., None])  # parete del giunto
    return dep, col

def irregolari(U, V, seme, mat, pas, ciottoli=False, eta=1.0):
    """Lastre di pietra a corsi irregolari o acciottolato: celle di Voronoi (muro.bordo), malta o terra fra i pezzi."""
    from muro import bordo, vrum
    r = np.random.default_rng(seme); X1, Y1 = U.max(), V.max(); pts = []
    if ciottoli:
        p = r.uniform(0.08, 0.12)
        for x in np.arange(-0.05, X1 + 0.1, p):
            for y in np.arange(-0.05, Y1 + 0.1, p):
                d = p * r.uniform(0.8, 1.15); pts.append((x + r.normal(0, p * 0.15) + (p / 2 if round(y / p) % 2 else 0), y + r.normal(0, p * 0.15), d, d))
    else:
        y = -r.uniform(0, 0.2)
        while y < Y1 + 0.3:
            h = r.uniform(0.28, 0.55); x = -r.uniform(0, 0.3)
            while x < X1 + 0.4:
                ww = h * r.uniform(0.9, 1.9); pts.append((x + ww / 2, y + h / 2 + r.normal(0, 0.03), ww, h)); x += ww
            y += h
    pts = np.array(pts); b, i1 = bordo(U, V, pts, 1.0); n = len(pts)
    g = (0.012 if ciottoli else 0.006) + 0.002 * vrum(U.shape, 20, seme + 1)
    sz = np.minimum(pts[i1, 2], pts[i1, 3])
    if ciottoli:   # ciottoli tondi e allungati, ognuno nella sua cella: cupola, terra/sabbia fra l'uno e l'altro
        from scipy.spatial import cKDTree
        A_ = r.uniform(0, math.pi, n); EL = r.uniform(1.0, 1.5, n); RAD = 0.5 * np.minimum(pts[:, 2], pts[:, 3]) * 1.12
        _, kk = cKDTree(pts[:, :2]).query(np.c_[U.ravel(), V.ravel()], k=4)
        q = np.zeros(U.size); q2 = np.zeros(U.size); qi_ = np.zeros(U.size, int); Uf, Vf = U.ravel(), V.ravel()
        for j in range(4):      # ogni ciottolo intero (ellisse), il più alto vince: niente tagli lungo le celle
            k = kk[:, j]; dx, dy = Uf - pts[k, 0], Vf - pts[k, 1]
            e1 = (dx * np.cos(A_[k]) + dy * np.sin(A_[k])) / EL[k]; e2 = -dx * np.sin(A_[k]) + dy * np.cos(A_[k])
            qq = np.clip(1 - (e1 ** 2 + e2 ** 2) / (RAD[k] / np.sqrt(EL[k])) ** 2, 0, 1) * RAD[k]
            m = qq > q; q2 = np.where(m, q, np.maximum(q2, qq)); q[m] = qq[m]; qi_[m] = k[m]
        sea = (smooth(0.012, 0.0, q - q2) * (q2 > 0)).reshape(U.shape)      # dove due ciottoli si toccano: fessura
        q = q.reshape(U.shape); i1 = qi_.reshape(U.shape); sz = 2 * RAD[i1]; q = q / RAD[i1]
        cup = 0.28 * sz * np.sqrt(q); dentro = smooth(0.0, 0.12, q)
        dep = cup * (1 - 0.35 * pas) * (1 - 0.6 * sea) + 0.0006 * vrum(U.shape, 4, seme + 2) - 0.006
        dentro = dentro * (1 - sea)
    else:
        dentro = smooth(g, g + 0.006, b)
        tilt = r.normal(0, 0.012, (n, 2))[i1]
        dep = dentro * (r.normal(0, 0.0015, n)[i1] + tilt[..., 0] * (U - pts[i1, 0]) * 0.1 + tilt[..., 1] * (V - pts[i1, 1]) * 0.1
                        + 0.0008 * vrum(U.shape, 8, seme + 3) + 0.0012 * smooth(0, 0.03, b - g)) - (1 - dentro) * 0.004
        dep = dep - 0.0012 * pas * dentro
    ta = lin(np.array(mat["tinte"])); t = ta[r.integers(0, len(ta), n)][i1] * ((0.7 + 0.5 * r.random(n)) if ciottoli else (0.88 + 0.24 * r.random(n)))[i1][..., None]
    if ciottoli: t = t * (1 + 0.035 * r.normal(0, 1, (n, 3)))[i1] * 0.85                # ciottoli di fiume: ognuno di una pietra un po' diversa
    grana = vrum(U.shape, 5, seme + 4)
    col = t * (1 + mat.get("grana", 0.08) * grana + mat.get("chiazze", 0.1) * 0.5 * vrum(U.shape, 25, seme + 5))[..., None]
    col = col + (np.minimum(t * 1.2, 1) - col) * 0.3 * pas[..., None]
    fra = lin((0.36, 0.30, 0.23)) if ciottoli else lin(mat.get("malta", (0.6, 0.56, 0.5)))
    col = col * dentro[..., None] + fra * (0.85 + 0.15 * grana[..., None]) * (1 - dentro)[..., None]
    if ciottoli: col = col * (1 - 0.35 * smooth(0.25, 0.0, q)[..., None] * dentro[..., None])
    return dep, col

def terra(U, V, seme, mat, pas, eta=1.0):
    """Terra battuta: ondulazione larga, grana, sassolini, crepe sottili dove è secca; il passaggio la compatta e la scurisce."""
    from muro import vrum
    r = np.random.default_rng(seme)
    dep = 0.004 * vrum(U.shape, 120, seme + 1) + 0.0012 * vrum(U.shape, 20, seme + 2) + 0.0004 * vrum(U.shape, 3, seme + 3)
    crepe = smooth(0.08, 0.0, np.abs(vrum(U.shape, 40, seme + 4))) * smooth(0.2, 0.8, vrum(U.shape, 90, seme + 5)) * (1 - pas)
    dep = dep - 0.0015 * crepe - 0.003 * pas
    sas = np.clip(vrum(U.shape, 2, seme + 6) - 2.4, 0, 1)                 # sassolini e granuli
    dep = dep + 0.002 * sas * (1 - pas)
    ta = lin(np.array(mat["tinte"])); t0 = ta[0] * np.ones(U.shape + (3,))
    mix = (vrum(U.shape, 60, seme + 7) * 0.5 + 0.5)[..., None]
    t = t0 * (1 - mix * 0.5) + ta[min(1, len(ta) - 1)] * mix * 0.5 + ta[-1] * 0.0
    col = t * (1 + mat.get("grana", 0.1) * vrum(U.shape, 4, seme + 8))[..., None]
    col = col * (1 - 0.25 * pas[..., None]) * (1 - 0.4 * crepe[..., None]) + lin((0.55, 0.52, 0.48)) * 0.5 * sas[..., None]
    return dep, col

def sopra(U, V, dep, col, cosa, seme, porta, posto, X0, Y1):
    """Ciò che sta sul pavimento (scheda delle variabili, sezione «sopra»): giunchi o paglia, stuoia, macchie e cenere,
    fango portato dentro, polvere, segatura. Tappeto e pelle ancora non costruiti (restano «niente», con avviso)."""
    from muro import vrum
    r = np.random.default_rng(seme); du = U[1, 0] - U[0, 0]; avv = None
    if cosa == "giunchi_o_paglia_sparsi":
        zona = smooth(-0.2, 0.6, vrum(U.shape, 140, seme + 1))
        for _ in range(int(U.size * du * du * 260)):
            cx, cy = r.uniform(U.min(), U.max()), r.uniform(V.min(), V.max())
            i, j = int((cx - U.min()) / du), int((cy - V.min()) / du)
            if r.random() > zona[min(i, U.shape[0] - 1), min(j, U.shape[1] - 1)]: continue
            L = r.uniform(0.08, 0.3); a = r.uniform(0, math.pi); rr = int(L / du / 2) + 3
            sl = (slice(max(i - rr, 0), i + rr), slice(max(j - rr, 0), j + rr)); x = U[sl] - cx; y = V[sl] - cy
            t = np.clip(x * math.cos(a) + y * math.sin(a), -L / 2, L / 2); d = np.hypot(x - t * math.cos(a), y - t * math.sin(a))
            m = smooth(0.0022, 0.0008, d); tinta = lin((0.72, 0.62, 0.34)) * r.uniform(0.75, 1.1) if r.random() < 0.7 else lin((0.48, 0.52, 0.28))
            col[sl] = col[sl] * (1 - m[..., None]) + tinta * m[..., None]; dep[sl] = np.maximum(dep[sl], dep[sl] * (1 - m) + (0.0015 + dep[sl]) * m)
    elif cosa == "stuoia_intrecciata":
        cx, cy = posto; w_, h_ = r.uniform(0.9, 1.4), r.uniform(0.6, 0.9); a = r.uniform(-0.3, 0.3)
        x = (U - cx) * math.cos(a) + (V - cy) * math.sin(a); y = -(U - cx) * math.sin(a) + (V - cy) * math.cos(a)
        m = smooth(0.006, 0.0, np.maximum(np.abs(x) - w_ / 2, np.abs(y) - h_ / 2))
        p = 0.025; tr = ((np.floor(x / p) + np.floor(y / p)) % 2 == 0)
        onda = np.where(tr, np.sin(x / p * math.pi) ** 2, np.sin(y / p * math.pi) ** 2)
        tinta = lin((0.66, 0.56, 0.32)) * (0.85 + 0.15 * onda)[..., None] * np.where(tr, 1.0, 0.88)[..., None]
        bordo_ = smooth(0.03, 0.02, np.minimum(w_ / 2 - np.abs(x), h_ / 2 - np.abs(y)))
        tinta = tinta * (1 - 0.25 * bordo_[..., None])
        col = col * (1 - m[..., None]) + tinta * m[..., None]; dep = dep * (1 - m) + (0.005 + 0.0008 * onda) * m + dep * m * 0.2
    elif cosa == "macchie_e_cenere":
        for _ in range(r.integers(3, 7)):
            cx, cy = r.uniform(U.min(), U.max()), r.uniform(V.min(), V.max()); rr = r.uniform(0.08, 0.35)
            d = np.hypot(U - cx, V - cy) + 0.05 * vrum(U.shape, 15, int(r.integers(1 << 20)))
            m = smooth(rr, rr * 0.4, d) * r.uniform(0.3, 0.6)
            tinta = lin((0.30, 0.29, 0.28)) if r.random() < 0.5 else lin((0.12, 0.09, 0.07))
            col = col * (1 - m[..., None]) + tinta * m[..., None]
    elif cosa == "fango_portato_dentro":
        m = smooth(1.2, 0.0, np.hypot(U - porta[0], V - porta[1])) * smooth(-0.3, 0.8, vrum(U.shape, 25, seme + 2)) * 0.7
        col = col * (1 - m[..., None]) + lin((0.22, 0.16, 0.11)) * m[..., None]; dep = dep + 0.0008 * m
    elif cosa in ("polvere_e_detriti", "segatura_o_trucioli"):
        mur = smooth(0.35, 0.0, np.minimum(U - X0, Y1 - V)) if cosa == "polvere_e_detriti" else smooth(0.5, 0.0, np.hypot(U - posto[0], V - posto[1]))
        sp = np.clip(vrum(U.shape, 2, seme + 3) - 1.6, 0, 1) * mur
        tinta = lin((0.62, 0.58, 0.52)) if cosa == "polvere_e_detriti" else lin((0.82, 0.68, 0.45))
        m = np.clip(0.35 * mur + sp, 0, 1)
        col = col * (1 - m[..., None]) + tinta * m[..., None]; dep = dep + 0.0008 * sp
    elif cosa in ("tappeto", "pelle_di_animale"):
        avv = f"sopra: «{cosa}» non ancora costruito"
    return dep, col, avv

def misure_assi(R):
    d = R.dati["misure"]
    return {"asse_largo": R.misura("asse_largo"), "asse_largo_campo": d["asse_largo"]["campo"],
            "asse_lungo": R.misura("asse_lungo"), "asse_lungo_campo": d["asse_lungo"]["campo"], "travetti_passo": R.misura("travetti_passo")}

# tipi di pavimento (scheda delle variabili, forma_base.materiale) → famiglia del materiale e pose ammesse (sezione «coerenza»)
TIPI = {
    "terra_battuta":       {"famiglia": "terra",      "pose": ["libera"]},
    "assi_di_legno":       {"famiglia": "legno",      "pose": ["a_correre", "a_spina_di_pesce", "a_quadrotti"]},
    "cotto_o_pianelle":    {"famiglia": "terracotta", "nome": "cotto", "pose": ["sfalsata", "a_correre", "a_quadri_diagonale", "a_spina_di_pesce"], "w": (0.14, 0.2), "l_su_w": (1.0, 2.0)},
    "mattoni":             {"famiglia": "terracotta", "nome": "mattone", "pose": ["a_spina_di_pesce", "sfalsata", "a_quadrotti"], "w": (0.11, 0.13), "l_su_w": (2.0, 2.0)},
    "lastre_di_pietra":    {"famiglia": "pietra",     "pose": ["a_corsi_irregolari", "sfalsata", "a_quadri_diagonale"], "w": (0.35, 0.55), "l_su_w": (1.0, 1.6)},
    "ciottoli":            {"famiglia": "pietra",     "pose": ["libera"]},
    "piastrelle_decorate": {"famiglia": "invetriata", "pose": ["a_scacchiera_due_colori", "a_quadri_diagonale"], "w": (0.11, 0.16), "l_su_w": (1.0, 1.0)},
}
SOPRA_FATTI = ["niente", "giunchi_o_paglia_sparsi", "stuoia_intrecciata", "macchie_e_cenere", "fango_portato_dentro", "polvere_e_detriti", "segatura_o_trucioli"]

def _variabile(sv, sezione, vid):
    for v in sv["sezioni"][sezione]:
        if v["id"] == vid: return {x["id"]: x.get("frequenza", 0.0) for x in v["valori"]}
    return {}

def _estrai(r, freq, ammessi=None):
    ids = [k for k in freq if ammessi is None or k in ammessi]
    p = np.array([max(freq[k], 1e-6) for k in ids]); return ids[int(r.choice(len(ids), p=p / p.sum()))]

if __name__ == "__main__":
    import bpy, glob
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from schede import RegoleSchede
    from muro import lastra_blender
    from regole import RICERCA, CARTELLA_REGOLE
    SEME, OUT = int(sys.argv[-2]), sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
    R = RegoleSchede("pavimento", SEME)        # stato (e legno, per le assi) dalle schede
    SC = R._scelte; avvisi = []
    sv = json.load(open(os.path.join(RICERCA, "schede-variabili", "pavimento.json"), encoding="utf-8"))   # frequenze e coerenza
    tipo = SC.get("tipo") or _estrai(R.caso("tipo"), _variabile(sv, "forma_base", "materiale"), TIPI)
    T = TIPI[tipo]
    posa = (SC.get("posa") or _estrai(R.caso("posa"), _variabile(sv, "forma_base", "disposizione"), T["pose"])).replace(" ", "_")
    if posa not in T["pose"]: avvisi.append(f"posa «{posa}» contro la coerenza con «{tipo}»")
    cosa_sopra = SC.get("sopra") or _estrai(R.caso("sopra"), _variabile(sv, "sopra_addosso", "sopra"), SOPRA_FATTI)
    if T["famiglia"] == "legno": mat = R.materiale
    else:   # materiale della famiglia: scelta del master o estratto coi pesi delle schede
        cand = [json.load(open(f, encoding="utf-8")) for f in sorted(glob.glob(os.path.join(CARTELLA_REGOLE, "materiali", T["famiglia"] + "-*.json")))]
        if "nome" in T: cand = [c for c in cand if c["id"].endswith("." + T["nome"])] or cand
        scelto = [c for c in cand if SC.get("materiale") and c["id"].split(".", 1)[1] == SC["materiale"]]
        pesi = np.array([c.get("peso", 1.0) for c in cand]); mat = scelto[0] if scelto else cand[int(R.caso("materiale_" + tipo).choice(len(cand), p=pesi / pesi.sum()))]
    R.registro["scelte"].update({"tipo": tipo, "posa": posa, "sopra": cosa_sopra, "materiale": mat["id"]})
    LX, LY = R.misura("lato_x"), R.misura("lato_y")
    rp = R.caso("porta"); lato = int(rp.integers(4))
    porta = [(rp.uniform(0.3, LX - 0.3), 0.0), (LX, rp.uniform(0.3, LY - 0.3)), (rp.uniform(0.3, LX - 0.3), LY), (0.0, rp.uniform(0.3, LY - 0.3))][lato]
    posto = (rp.uniform(0.3 * LX, 0.7 * LX), rp.uniform(0.3 * LY, 0.7 * LY))
    PAS = R.segno("passaggio") or 0.0; SP = R.segno("sporco_bordi") or 0.0; eta = R.cursori["eta"]; ruvido = 0.85
    if tipo == "assi_di_legno":
        P = misure_assi(R); P["posa"] = posa.replace("_", " ")
        if P["posa"] != "a correre": P["assi_per_modulo"] = int(R.scelta("assi_per_modulo"))
        U, V, dep, col, info = assi(0.0, LX, 0.0, LY, SEME * 100 + 5, P, mat, eta, porta, posto, SP, PAS, storte=R.segno("assi_storte") or 0.0)
    else:
        du = 0.005; U, V = np.meshgrid(np.arange(0, LX + du, du), np.arange(0, LY + du, du), indexing="ij")
        pas = passaggio(U, V, porta, posto, SEME, PAS); rr = R.caso("pezzi")
        if tipo == "terra_battuta": dep, col = terra(U, V, SEME * 100 + 7, mat, pas, eta)
        elif tipo == "ciottoli": dep, col = irregolari(U, V, SEME * 100 + 7, mat, pas, ciottoli=True, eta=eta)
        elif posa == "a_corsi_irregolari": dep, col = irregolari(U, V, SEME * 100 + 7, mat, pas, eta=eta)
        else:
            w = rr.uniform(*T["w"]); l = w * rr.uniform(*T["l_su_w"])
            if posa in ("a_quadri_diagonale", "a_scacchiera_due_colori"): l = w
            R.registro["misure"].update({"pezzo_largo": round(w, 3), "pezzo_lungo": round(l, 3)})
            PER_X = LX >= LY; x, y = (U, V) if PER_X else (V, U)
            pid, bd, alt = moduli(x, y, w, l, posa.replace("_", " "), rr)
            g = 0.0015 if tipo == "piastrelle_decorate" else (0.004 if tipo != "lastre_di_pietra" else 0.005)
            dep, col = tessere(U, V, SEME * 100 + 7, mat, pid, bd, alt, g, pas, SP, rilievo=0.0008 if tipo == "piastrelle_decorate" else 0.0015, eta=eta)
            if mat.get("lucido"): ruvido = 0.35
        if SP > 0:
            mur = smooth(0.09, 0.0, np.minimum(U, LY - V)); col = col * (1 - SP * mur[..., None]) + lin((0.12, 0.09, 0.07)) * SP * mur[..., None]
    dep, col, avv = sopra(U, V, dep, col, cosa_sopra, SEME * 100 + 9, porta, posto, 0.0, LY)
    if avv: avvisi.append(avv)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    lastra_blender("pavimento", U, V, dep, col, lambda U, V, d: np.stack([U - LX / 2, V - LY / 2, d], -1), 0.08, ruvido=ruvido)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "pavimento.blend"))
    json.dump({"seme": SEME, "tipo": tipo, "materiale": mat["titolo"], "legno": mat["titolo"], "posa": posa.replace("_", " "), "sopra": cosa_sopra,
               "regole": R.registro, "avvisi": avvisi, "porta": porta, "posto": posto, "ingombro_m": [round(LX, 3), round(LY, 3), 0.01]},
              open(os.path.join(OUT, "pavimento.json"), "w"), indent=1, ensure_ascii=False, default=float)
    print("PAVIMENTO OK", round(LX, 2), round(LY, 2), tipo, posa, mat["titolo"], cosa_sopra, *avvisi)
