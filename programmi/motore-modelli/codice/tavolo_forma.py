# Forma del piano del tavolo, comune alla forma del pezzo (forme/tavolo.py) e alla disposizione della stanza (stanza.py):
# così le sedute si dispongono attorno allo stesso piano che il tavolo costruirà.
import math
import numpy as np

QUADRE = ("quadrato", "rotondo", "poligonale")

def dimensioni(R):
    """(forma, lungo, profondo) dalle schede e misure del tavolo. Misure dalla scheda delle variabili (regole/tavolo.json)."""
    forma = R.scheda("piano") or "rettangolare"
    L = R.misura("lungo"); P = R.misura("profondo")
    if forma in QUADRE: L = P = R.misura("diametro_" + forma)
    elif forma == "ovale": P = min(P, L * 0.72)
    elif forma == "a_mezzaluna_da_muro": L = R.misura("diametro_rotondo") * 1.15; P = L / 2
    if (R.scheda("sostegno") or "") == "piede_centrale": L = min(L, R.misura("lungo_piede_centrale_max")); P = min(P, L)
    return forma, float(L), float(P)

def contorno(forma, L, P, n=48):
    """Poligono convesso del piano in senso antiorario, centro in 0, davanti = -Y."""
    if forma in ("rettangolare", "quadrato"):
        return [(-L / 2, -P / 2), (L / 2, -P / 2), (L / 2, P / 2), (-L / 2, P / 2)]
    if forma in ("rotondo", "ovale"):
        return [(L / 2 * math.cos(t), P / 2 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, n, endpoint=False)]
    if forma == "poligonale":   # ottagono coi lati piatti davanti e dietro
        r = L / 2 / math.cos(math.pi / 8)
        return [(r * math.cos(t), r * math.sin(t)) for t in np.radians(np.arange(8) * 45 + 22.5)]
    if forma == "a_mezzaluna_da_muro":   # lato dritto dietro (contro il muro)
        ts = np.linspace(math.pi, 2 * math.pi, n // 2 + 1)
        return [(L / 2 * math.cos(t), P / 2 + P * math.sin(t)) for t in ts]
    raise ValueError(forma)

def ritaglia_striscia(poly, ya, yb):
    """Parte del poligono fra y = ya e y = yb (un'asse del piano)."""
    def taglia(pts, keep):
        out = []
        for i in range(len(pts)):
            a, b = pts[i], pts[(i + 1) % len(pts)]; ka, kb = keep(a), keep(b)
            if ka: out.append(a)
            if ka != kb:
                yc = ya if (keep is sopra) != (a[1] < ya) and keep is sopra else None
                lim = ya if keep is sopra else yb
                t = (lim - a[1]) / (b[1] - a[1]); out.append((a[0] + t * (b[0] - a[0]), lim))
        return out
    def sopra(p): return p[1] >= ya
    def sotto(p): return p[1] <= yb
    return taglia(taglia(list(poly), sopra), sotto)

def distanza(poly, X, Y):
    """Per punti (X, Y): distanza fuori dal piano (0 dentro), punto più vicino del bordo, normale verso fuori, ascissa sul bordo."""
    pts = np.asarray(poly); A = pts; B = np.roll(pts, -1, axis=0); D = B - A; Ls = np.hypot(D[:, 0], D[:, 1])
    s0 = np.r_[0, np.cumsum(Ls)[:-1]]
    PX = X.ravel()[:, None]; PY = Y.ravel()[:, None]
    t = ((PX - A[:, 0]) * D[:, 0] + (PY - A[:, 1]) * D[:, 1]) / (Ls ** 2); t = np.clip(t, 0, 1)
    CX = A[:, 0] + t * D[:, 0]; CY = A[:, 1] + t * D[:, 1]; d = np.hypot(PX - CX, PY - CY)
    k = np.argmin(d, axis=1); r = np.arange(len(k))
    cx, cy, dd = CX[r, k], CY[r, k], d[r, k]
    cross = D[:, 0] * (PY - A[:, 1]) - D[:, 1] * (PX - A[:, 0]); dentro = np.all(cross >= -1e-12, axis=1)
    nx_ = D[k, 1] / Ls[k]; ny_ = -D[k, 0] / Ls[k]                     # normale esterna del lato (poligono antiorario)
    e = np.where(dentro, 0.0, dd)
    s = s0[k] + t[r, k] * Ls[k]
    sh = X.shape
    return e.reshape(sh), cx.reshape(sh), cy.reshape(sh), nx_.reshape(sh), ny_.reshape(sh), s.reshape(sh)

def raggio_in(poly, ang):
    """Distanza dal centro al bordo nella direzione ang (radianti)."""
    best = None; dx, dy = math.cos(ang), math.sin(ang)
    for i in range(len(poly)):
        (ax, ay), (bx, by) = poly[i], poly[(i + 1) % len(poly)]
        ex, ey = bx - ax, by - ay; den = dx * ey - dy * ex
        if abs(den) < 1e-12: continue
        t = (ax * ey - ay * ex) / den; u = (ax * dy - ay * dx) / den
        if t > 0 and -1e-9 <= u <= 1 + 1e-9: best = t if best is None else min(best, t)
    return best or 0.0
