# Manti a ELEMENTI VERI per tetto.py (25/12): ogni lastra, tegola, coppo, scandola è un pezzo con spessore, bordo smussato e
# inclinazione propria, posato sopra quelli del corso di sotto (m strati: il corso sotto si vede davvero dove un pezzo manca).
# Sotto ci sono listelli e travicelli veri. Addosso: muschio a cuscinetti lungo le teste dei corsi, licheni sul tratto esposto,
# rattoppi di altro materiale, pezzi scivolati, neve come strato a sé. Solo numpy: i pezzi di Blender li fa tetto.py.
#
# Fonti delle forme (foto di casi reali, viste il 25/12):
#  - ardesia con licheni arancio sulle teste e spigoli tondi: commons «Slate roof in Andorra.jpg» (CC BY-SA 3.0)
#  - lastre mancanti e rattoppi: commons «Slate roof, Sosnová čp. 28, Opava District, Czech Republic 18.jpg» (CC BY-SA 4.0):
#    dove manca un pezzo si vede la lastra del corso sotto (più chiara e pulita, un gradino più in basso), non il buio;
#    il buio solo dove mancano pezzi uno sopra l'altro; i rattoppi sono pezzi di cotto rosso o lamiera infilati fra le lastre;
#    qualche lastra scivolata di traverso sopra le vicine.
#  - muschio: commons «A moss covered roof, Sedgwick Lane, Nuthurst, West Sussex, England.JPG» (CC BY-SA 4.0): cuscinetti
#    in rilievo lungo le teste di ogni corso e nei giunti, più fitti in alto e sul lato in ombra, verdi e bruni secchi,
#    con le tegole sotto scurite; non chiazze tonde piatte.
import math
import numpy as np
from scipy.ndimage import gaussian_filter, zoom


LEGGERO = False          # versione per il set da 10: meno punti per pezzo (stessa forma), muschio più rado; la imposta tetto.py


def smooth(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def rumore(sh, cella, seme, wrap=True):
    """Rumore morbido a media 0 e varianza 1; cella in pixel."""
    r = np.random.default_rng(seme)
    g = r.normal(size=(max(2, sh[0] // max(cella, 1) + 3), max(2, sh[1] // max(cella, 1) + 3)))
    z = zoom(g, (sh[0] + 3 * cella) / g.shape[0], order=3)[:sh[0], :sh[1]]
    return (z - z.mean()) / (z.std() + 1e-9)


def frattale(sh, cella, seme, ottave=4):
    z = np.zeros(sh); a = 1.0; t = 0
    for o in range(ottave):
        z += a * rumore(sh, max(1, cella >> o), seme + o * 17); t += a; a *= 0.55
    return z / t


# ============================================================ tipi di elemento: misure e forma (dalle schede e dalle foto)
TIPI = {
    #             largo (m, media, dev)   strati  spess   forma della testa     smusso   ruvido  spigoli irregolari
    "lastre_di_pietra": dict(largo=(0.5, 0.15), strati=2, spess=(0.028, 0.008), testa="irregolare", smusso=0.008, irr=0.05, giunto=0.006, pend_jit=0.03, rot_jit=0.03, materia="pietra"),
    "ardesia":          dict(largo=(0.21, 0.05), strati=3, spess=(0.009, 0.003), testa="tonda_irregolare", smusso=0.003, irr=0.018, giunto=0.006, pend_jit=0.02, rot_jit=0.05, materia="ardesia"),
    "tegole_piane":     dict(largo=(0.17, 0.004), strati=3, spess=(0.014, 0.001), testa="segmento", smusso=0.003, irr=0.003, giunto=0.004, pend_jit=0.012, rot_jit=0.015, materia="cotto"),
    "scandole":         dict(largo=(0.13, 0.04), strati=3, spess=(0.013, 0.003), testa="dritta_spaccata", smusso=0.002, irr=0.006, giunto=0.006, pend_jit=0.02, rot_jit=0.03, materia="legno"),
    "corteccia":        dict(largo=(0.38, 0.08), strati=2, spess=(0.016, 0.004), testa="sfrangiata", smusso=0.004, irr=0.03, giunto=0.0, pend_jit=0.03, rot_jit=0.04, materia="corteccia"),
}


def contorno(tipo, w, L, seme, n=None):
    """Contorno del pezzo nel suo piano: a lungo la gronda (-w/2..w/2), b lungo la falda (0 = testa, in basso; L = coda).
    Ritorna (a, b) chiusi in senso antiorario, n punti."""
    P = TIPI[tipo]; rg = np.random.default_rng(seme)
    n = n or (40 if tipo in ("lastre_di_pietra", "ardesia", "corteccia") else 24)
    if tipo == "lastre_di_pietra": return contorno_lastra(w, L, rg, n)
    # rettangolo con angoli tondi, parametrizzato sul perimetro
    r = min(w, L) * {"lastre_di_pietra": 0.22, "ardesia": 0.3, "tegole_piane": 0.05, "scandole": 0.03, "corteccia": 0.1}[tipo]
    per = 2 * (w + L - 4 * r) + 2 * math.pi * r
    s = (np.arange(n) / n + rg.uniform(0, 1 / n)) * per
    a = np.zeros(n); b = np.zeros(n)
    segs = [("lin", (-w / 2 + r, 0), (w / 2 - r, 0)), ("arc", (w / 2 - r, r), -math.pi / 2), ("lin", (w / 2, r), (w / 2, L - r)), ("arc", (w / 2 - r, L - r), 0.0),
            ("lin", (w / 2 - r, L), (-w / 2 + r, L)), ("arc", (-w / 2 + r, L - r), math.pi / 2), ("lin", (-w / 2, L - r), (-w / 2, r)), ("arc", (-w / 2 + r, r), math.pi)]
    lens = [w - 2 * r, math.pi * r / 2, L - 2 * r, math.pi * r / 2] * 2
    acc = np.concatenate([[0], np.cumsum(lens)])
    for i, (k, p, q) in enumerate(segs):
        m = (s >= acc[i]) & (s < acc[i + 1] + (1e-9 if i == 7 else 0)); f = (s[m] - acc[i]) / max(lens[i], 1e-9)
        if k == "lin": a[m] = p[0] + f * (q[0] - p[0]); b[m] = p[1] + f * (q[1] - p[1])
        else: th = q + f * math.pi / 2; a[m] = p[0] + r * np.cos(th); b[m] = p[1] + r * np.sin(th)
    # forma della testa (solo la parte bassa conta: è quella che si vede)
    x = np.clip(a / (w / 2), -1, 1); basso = smooth(L * 0.45, L * 0.1, b)
    T = P["testa"]
    if T == "segmento": b = b - basso * 0.012 * (1 - x ** 2)
    elif T == "tonda_irregolare":
        sh = rg.uniform(-0.4, 0.4); b = b - basso * L * 0.12 * (1 - np.clip(np.abs(x - sh * (1 - x ** 2)), 0, 1) ** 1.6)
    elif T == "irregolare": b = b - basso * L * rg.uniform(0.0, 0.08) * (1 - x ** 2) * rg.choice([-0.6, 1.0])
    # bordi irregolari: scheggiature e ondulazioni, più forti sulla testa
    ph = rg.uniform(0, 6.28, 4)
    ond = sum(np.sin((k + 2) * 2 * math.pi * s / per + ph[k]) / (k + 2) for k in range(4))
    sch = np.zeros(n)
    for _ in range(int(rg.integers(0, 4 if P["irr"] > 0.01 else 2))):     # scheggiature (morsi) di forma triangolare
        c = rg.uniform(0, per); larg = rg.uniform(0.02, 0.07) * per / 2; prof = rg.uniform(0.3, 1.0) * P["irr"] * 2
        d = np.abs(((s - c + per / 2) % per) - per / 2); sch += prof * np.clip(1 - d / larg, 0, 1)
    cx, cy = 0.0, L / 2; dx, dy = a - cx, b - cy; nr = np.hypot(dx, dy) + 1e-9
    k_ = (P["irr"] * 0.35 * ond + sch * (0.5 + basso))
    if T == "dritta_spaccata": k_ = k_ + basso * rg.uniform(0, 0.008) * np.sign(np.sin(23 * x + ph[0]))
    if T == "sfrangiata": k_ = k_ + basso * 0.02 * np.abs(np.sin(17 * x + ph[1]))
    a = a - dx / nr * k_; b = b - dy / nr * k_
    return a, b


def contorno_lastra(w, L, rg, n):
    """Lastra di pietra spaccata: poligono di 6-9 lati (rettangolo con angoli tagliati a caso, testa storta), lati quasi dritti
    con piccole scheggiature; gli spigoli si arrotondano appena (pietra consumata)."""
    cu = [rg.uniform(0.0, 0.2) * w * (rg.random() < 0.7) for _ in range(4)]; cv = [rg.uniform(0.0, 0.14) * min(L, 0.5) for _ in range(4)]
    storta = rg.uniform(-0.06, 0.06) * w
    pts = [(-w / 2 + cu[0], -storta), (w / 2 - cu[1], storta), (w / 2, cv[1]), (w / 2 + rg.normal(0, 0.01), L * 0.5), (w / 2, L - cv[2]), (w / 2 - cu[2] * 0.5, L),
           (-w / 2 + cu[3] * 0.5, L), (-w / 2, L - cv[3]), (-w / 2 + rg.normal(0, 0.01), L * 0.5), (-w / 2, cv[0])]
    if rg.random() < 0.5:                                         # un vertice in più sulla testa (testa spezzata in due tratti)
        x = rg.uniform(-0.25, 0.25) * w; pts.insert(1, (x, rg.uniform(-0.05, 0.03) * w - storta * 2 * x / w))
    P = np.array(pts + [pts[0]]); seg = np.hypot(*np.diff(P, axis=0).T); acc = np.concatenate([[0], np.cumsum(seg)])
    s = np.linspace(0, acc[-1], n, endpoint=False) + rg.uniform(0, acc[-1] / n)
    a = np.interp(s, acc, P[:, 0]); b = np.interp(s, acc, P[:, 1])
    k = 1; a = np.convolve(np.r_[a[-k:], a, a[:k]], np.ones(2 * k + 1) / (2 * k + 1), "valid"); b = np.convolve(np.r_[b[-k:], b, b[:k]], np.ones(2 * k + 1) / (2 * k + 1), "valid")
    cx, cy = a.mean(), b.mean(); d = np.hypot(a - cx, b - cy) + 1e-9
    j = rg.normal(0, 0.004, n); j = np.convolve(np.r_[j[-2:], j, j[:2]], np.ones(5) / 5, "valid")
    for _ in range(int(rg.integers(1, 4))):                       # scheggiature
        c = rg.integers(n); larg = rg.integers(2, 5); prof = rg.uniform(0.008, 0.025)
        idx = (np.arange(-larg, larg + 1) + c) % n; j[idx] -= prof * (1 - np.abs(np.arange(-larg, larg + 1)) / (larg + 1))
    return a + (a - cx) / d * j, b + (b - cy) / d * j


def pezzo_piatto(tipo, w, L, th, seme, h_fn, n=None, anelli=3, sotto=True):
    """Maglia di un pezzo piatto (lastra, tegola, scandola): faccia sopra ad anelli, bordo smussato, faccia sotto.
    h_fn(a, b) -> quota della faccia sotto rispetto al piano del tetto. Ritorna V (k,3) in (a, b, h), F (m,3), UV (m,3,2)."""
    P = TIPI[tipo]; rg = np.random.default_rng(seme + 5)
    if LEGGERO: n = n or (14 if tipo in ("lastre_di_pietra", "ardesia", "corteccia") else 10); anelli = 1
    a0, b0 = contorno(tipo, w, L, seme, n); n = len(a0)
    cx, cy = a0.mean(), b0.mean(); sm = P["smusso"]
    # anelli verso il centro: 0 = bordo sotto, 1 = bordo sopra (meno lo smusso), 2.. = sopra
    fr = [1.0, 1.0] + list(np.linspace(1.0 - 2.2 * sm / max(min(w, L), 0.05), 0.15, anelli))
    V = []; ring_idx = []
    # gobbe e ondulazione della faccia sopra (pietra e ardesia non sono piane; la tegola piana è curva di traverso)
    gob = rg.normal(0, 1, 6)
    def bombe(a, b):
        x = a / max(w, 1e-3); y = b / max(L, 1e-3)
        z = gob[0] * 0.25 * np.sin(math.pi * y) * np.cos(math.pi * x) + gob[1] * 0.15 * np.sin(2 * math.pi * x + gob[2]) * y + gob[3] * 0.1 * np.sin(3 * math.pi * y + gob[4])
        if tipo == "tegole_piane": z = z * 0.15 + 0.6 * (1 - (2 * x) ** 2)           # curva di traverso (le tegole piane sono «arcuate»)
        return z
    amp = {"lastre_di_pietra": 0.25, "ardesia": 0.25, "tegole_piane": 0.25, "scandole": 0.12, "corteccia": 0.6}[tipo] * th
    for i, f in enumerate(fr):
        a = cx + (a0 - cx) * f; b = cy + (b0 - cy) * f
        if i == 0: h = h_fn(a, b)
        elif i == 1: h = h_fn(a, b) + th - sm * 0.8
        else: h = h_fn(a, b) + th + amp * bombe(a, b) * smooth(1.0, 0.85, f)
        ring_idx.append(np.arange(len(V), len(V) + n) if not isinstance(V, np.ndarray) else None)
        V.extend(np.stack([a, b, h], -1))
    ic_top = len(V); V.append([cx, cy, h_fn(np.array([cx]), np.array([cy]))[0] + th + amp * bombe(np.array([cx]), np.array([cy]))[0]])
    ic_bot = len(V); V.append([cx, cy, h_fn(np.array([cx]), np.array([cy]))[0]])
    V = np.array(V); F = []
    R = [np.arange(k * n, (k + 1) * n) for k in range(len(fr))]
    def striscia(r0, r1):
        for j in range(n):
            j2 = (j + 1) % n; F.append([r0[j], r0[j2], r1[j2]]); F.append([r0[j], r1[j2], r1[j]])
    striscia(R[0], R[1])                                   # fianco
    for k in range(1, len(fr) - 1): striscia(R[k], R[k + 1])
    for j in range(n): F.append([R[-1][j], R[-1][(j + 1) % n], ic_top])
    if sotto or not LEGGERO:
        for j in range(n): F.append([R[0][(j + 1) % n], R[0][j], ic_bot])
    F = np.array(F)
    # UV normalizzate sul pezzo: u di traverso, v lungo la falda (0 = testa); il fianco e il sotto prendono v<0 (cella scura)
    uvv = np.stack([(V[:, 0] + w / 2) / max(w, 1e-3), np.clip(V[:, 1] / max(L, 1e-3), 0, 1)], -1)
    lato = np.zeros(len(V), bool); lato[R[0]] = True; lato[ic_bot] = True
    UV = uvv[F]; fl = lato[F].all(1) | (np.isin(F, np.concatenate([R[0], [ic_bot]])).sum(1) >= 2)
    return V, F, UV, fl


def coppo(r1, r2, L, th, seme, sopra, h_fn, na=9, nb=6):
    """Coppo (sopra=True: convesso, coperta) o canale (sopra=False: concavo): mezzo tronco di cono, raggio r1 in testa (b=0)
    e r2 in coda (b=L), spessore th. Ritorna V (a, b, h), F, UV, maschera delle facce di fianchi e sotto."""
    rg = np.random.default_rng(seme)
    tm = math.radians(rg.uniform(74, 84)); ang = np.linspace(-tm, tm, na); bb = np.linspace(0, L, nb)
    rr = r1 + (r2 - r1) * bb / L; V = np.zeros((2, nb, na, 3))
    for lay in (0, 1):                                    # 0 = faccia di sotto, 1 = faccia di sopra (quella vista)
        for j in range(nb):
            if sopra: rad = rr[j] + (th if lay == 1 else 0.0); z = rad * np.cos(ang) - r1 * math.cos(tm)
            else: rad = rr[j] + (th if lay == 0 else 0.0); z = -rad * np.cos(ang) + max(r1, r2) + th
            V[lay, j, :, 0] = rad * np.sin(ang); V[lay, j, :, 1] = bb[j]; V[lay, j, :, 2] = z + rg.normal(0, 0.0005, na)
    idx = np.arange(2 * nb * na).reshape(2, nb, na); F = []; lat = []
    def q(p, s_, t_, u_, lt): F.extend([[p, s_, t_], [p, t_, u_]]); lat.extend([lt, lt])
    for j in range(nb - 1):
        for i in range(na - 1):
            q(idx[1, j, i], idx[1, j, i + 1], idx[1, j + 1, i + 1], idx[1, j + 1, i], False)
            q(idx[0, j, i], idx[0, j + 1, i], idx[0, j + 1, i + 1], idx[0, j, i + 1], True)
    for j in range(nb - 1):
        for i in (0, na - 1): q(idx[0, j, i], idx[0, j + 1, i], idx[1, j + 1, i], idx[1, j, i], True)
    for j in (0, nb - 1):
        for i in range(na - 1): q(idx[0, j, i], idx[0, j, i + 1], idx[1, j, i + 1], idx[1, j, i], j == nb - 1)
    V = V.reshape(-1, 3); F = np.array(F); lat = np.array(lat)
    V[:, 2] += h_fn(V[:, 0], V[:, 1])
    UV = np.stack([V[:, 0] / (2.2 * max(r1, r2) + 2 * th) + 0.5, V[:, 1] / L], -1)[F]
    return V, F, UV, lat


# ============================================================ disposizione sulla falda
def disponi(tipo, falda, righe, seme, campi, celle, solo_gronda=False):
    """Pezzi di una falda. falda: dict di tetto.falda (O, eu, eh, ul, ur, T, quota, A); righe = quote s delle teste dei corsi.
    campi(u, s) -> dict di campi 0..1 («muschio», «licheni», «manca», «rattoppo»); celle = dizionario delle celle dell'atlante.
    Ritorna (V mondo, F, UV atlante, registro dei pezzi)."""
    P = TIPI[tipo] if tipo in TIPI else None
    rg = np.random.default_rng(seme); A = falda["A"]; ca = math.cos(A); T = falda["T"]; Smax = T / ca
    m = P["strati"] if P else 2
    VV, FF, UU, REG = [], [], [], []
    nvert = 0
    for k in range(len(righe) - 1):
        s0 = righe[k]
        if s0 > Smax - 0.02: break
        sL = righe[min(k + m, len(righe) - 1)] if k + m < len(righe) else righe[-1]
        Lk = max(sL - s0 + 0.03, (righe[k + 1] - s0) * m)
        t0 = s0 * ca; tm = min(Smax, s0 + Lk * 0.5) * ca
        ul0, ur0 = float(falda["ul"](t0)), float(falda["ur"](t0))
        if ur0 - ul0 < 0.04: continue
        # larghezze del corso, sfalsate di mezzo pezzo rispetto al corso sotto
        u = ul0 - (0.5 if k % 2 else 0.0) * P["largo"][0] - rg.uniform(0, 0.3) * P["largo"][0]
        while u < ur0:
            w = float(np.clip(rg.normal(*P["largo"]), P["largo"][0] * 0.5, P["largo"][0] * 1.9))
            uc = u + w / 2; u += w
            if uc + w / 2 < ul0 - 0.01 or uc - w / 2 > ur0 + 0.01: continue
            REG.append(dict(k=k, uc=uc, s0=s0, w=w - P["giunto"], L=min(Lk, Smax - s0 + 0.04), id=len(REG)))
    # corso di partenza in gronda: pezzi corti sotto il primo corso, sfalsati, così il primo corso non si alza dal nulla
    if len(righe) > 1:
        e0 = righe[1] - righe[0]; u = float(falda["ul"](0)) - rg.uniform(0.1, 0.4) * P["largo"][0]
        while u < float(falda["ur"](0)):
            w = float(np.clip(rg.normal(*P["largo"]), P["largo"][0] * 0.5, P["largo"][0] * 1.9)); uc = u + w / 2; u += w
            REG.append(dict(k=-1, uc=uc, s0=righe[0] + 0.005, w=w - P["giunto"], L=e0 * (m - 1) + 0.02, id=len(REG), partenza=True))
    # campi sui pezzi
    for r in REG:
        c = campi(np.array([r["uc"]]), np.array([r["s0"] + 0.05]))
        r.update({k_: float(np.asarray(v).ravel()[0]) for k_, v in c.items()})
    # pezzi mancanti: estrazione con un po' di grappoli (dove ne manca uno spesso ne manca un altro vicino)
    hh = np.random.default_rng(seme + 9)
    per_corso = {}
    for r in REG: per_corso.setdefault(r["k"], []).append(r)
    for r in REG:
        r["stato"] = "posato"
        if not r.get("partenza") and hh.random() < r.get("manca", 0.0): r["stato"] = "manca" if hh.random() < 0.72 else "scivolato"
    for r in REG:                     # vicini dello stesso corso o del corso sopra
        if r["stato"] == "manca" and hh.random() < 0.35:
            vic = [x for x in per_corso.get(r["k"] + int(hh.integers(0, 2)), []) if abs(x["uc"] - r["uc"]) < r["w"] * 1.2 and x["stato"] == "posato"]
            if vic: vic[int(hh.integers(len(vic)))]["stato"] = "manca"
    # rattoppi: pezzi di altro materiale (o nuovi) dentro la zona del rattoppo
    for r in REG:
        if r["stato"] == "posato" and r.get("rattoppo", 0) > 0.5: r["stato"] = "rattoppo"
    th0 = P["spess"][0]
    for r in REG:
        if r["stato"] == "manca": continue
        sd = seme * 7919 + r["id"] * 31
        rr = np.random.default_rng(sd)
        th = float(np.clip(rr.normal(*P["spess"]), P["spess"][0] * 0.5, P["spess"][0] * 1.8))
        w, L = r["w"], r["L"]
        # faccia sotto: poggia sui pezzi del corso sotto (m strati alla testa, 0 alla coda) + un po' di mano d'opera
        ex = max(righe[min(r["k"] + 1, len(righe) - 1)] - r["s0"], 0.03) if not r.get("partenza") else L
        hb = th0 * (m if not r.get("partenza") else 0.3); pj = rr.normal(0, P["pend_jit"]); rj = rr.normal(0, P["rot_jit"])
        lift = abs(rr.normal(0, th0 * 0.25))
        def h_fn(a, b, hb=hb, L=L, pj=pj, lift=lift): return lift + hb * np.clip(1 - b / max(L, 1e-3), 0, 1) * 1.0 + pj * a * 0.5
        V, F, UV, lato = pezzo_piatto(tipo, w, L, th, sd, h_fn, sotto=bool(r.get("partenza")) or r["k"] == 0)
        # rotazione nel piano (pezzi non perfettamente in squadra) e posizione
        du, ds = V[:, 0] * math.cos(rj) - V[:, 1] * math.sin(rj), V[:, 0] * math.sin(rj) + V[:, 1] * math.cos(rj)
        Uw, Sw, H = r["uc"] + du, r["s0"] + ds, V[:, 2]
        if r["stato"] == "scivolato":            # scende di 0,3-0,8 dell'esposto, ruota e resta sopra i vicini
            Sw = Sw - rr.uniform(0.3, 0.8) * ex; ang = rr.uniform(-0.35, 0.35)
            cu, cs = Uw.mean(), Sw.mean(); Uw, Sw = cu + (Uw - cu) * math.cos(ang) - (Sw - cs) * math.sin(ang), cs + (Uw - cu) * math.sin(ang) + (Sw - cs) * math.cos(ang)
            H = H + th0 * 1.2
        # ritaglio sui bordi della falda (lastre tagliate al displuvio e sul bordo del timpano)
        tw = np.clip(Sw, -0.2, Smax + 0.05) * ca
        lo, hi = falda["ul"](tw), falda["ur"](tw)
        Uw = np.clip(Uw, lo - 0.01, hi + 0.01); Sw = np.minimum(Sw, Smax + 0.04)
        cella = scegli_cella(r, celle, rr)
        ox, oy, cw, chh = celle["rett"][cella]
        UVa = np.stack([ox + UV[..., 0] * cw, oy + UV[..., 1] * chh], -1)
        if lato is not None:
            lx, ly, lw, lh = celle["rett"][celle["lato"]]
            UVa[lato] = np.stack([lx + UV[lato][..., 0] * lw, ly + UV[lato][..., 1] * lh], -1)
        VV.append(np.stack([Uw, Sw, H], -1)); FF.append(F + nvert); UU.append(UVa); nvert += len(V)
        r["th"] = th; r["ex"] = ex; r["hb"] = hb
    if not VV: return np.zeros((0, 3)), np.zeros((0, 3), int), np.zeros((0, 3, 2)), REG
    return np.concatenate(VV), np.concatenate(FF), np.concatenate(UU), REG


def disponi_coppi(falda, righe, seme, campi, celle, passo, sovr=0.08):
    """Coppi e canali: file lungo la falda (non corsi sfalsati). Canali concavi sotto, coppi convessi sopra, sovrapposti di 7-9 cm."""
    rg = np.random.default_rng(seme); A = falda["A"]; ca = math.cos(A); T = falda["T"]; Smax = T / ca
    VV, FF, UU, REG = [], [], [], []; nvert = 0
    Lc = 0.45                                                              # coppo lungo 0,45 (r 0,08 in testa 0,06 in coda)
    ul_min = min(float(falda["ul"](0)), float(falda["ul"](T))); ur_max = max(float(falda["ur"](0)), float(falda["ur"](T)))
    u = ul_min + passo * 0.25; fila = 0
    while u < ur_max:
        for sopra in (False, True):
            uc = u + (passo if sopra else 0.0)
            s = -0.02; k = 0
            while s < Smax - 0.05:
                REG.append(dict(k=k, uc=uc + rg.normal(0, 0.004), s0=s, sopra=sopra, w=passo, L=Lc, id=len(REG), fila=fila)); s += Lc - sovr + rg.normal(0, 0.006); k += 1
        u += 2 * passo; fila += 1
    for r in REG:
        c = campi(np.array([r["uc"]]), np.array([r["s0"] + 0.05])); r.update({k_: float(np.asarray(v).ravel()[0]) for k_, v in c.items()})
        t = np.clip(r["s0"] + r["L"] / 2, 0, Smax) * ca
        r["fuori"] = not (float(falda["ul"](t)) - 0.05 < r["uc"] < float(falda["ur"](t)) + 0.05)
    hh = np.random.default_rng(seme + 9)
    for r in REG:
        r["stato"] = "posato"
        if r["sopra"] and hh.random() < r.get("manca", 0.0) * 1.3: r["stato"] = "manca" if hh.random() < 0.6 else "scivolato"
        if r["stato"] == "posato" and r.get("rattoppo", 0) > 0.5: r["stato"] = "rattoppo"
    th = 0.015
    for r in REG:
        if r["stato"] == "manca" or r["fuori"]: continue
        sd = seme * 7919 + r["id"] * 31; rr = np.random.default_rng(sd)
        r1, r2 = (0.085, 0.065) if r["sopra"] else (0.10, 0.12)          # coppo: largo in testa; canale: largo in coda
        r1 *= rr.uniform(0.95, 1.05); r2 *= rr.uniform(0.95, 1.05)
        base = 0.0 if not r["sopra"] else 0.02                             # il coppo poggia sui bordi dei canali
        def h_fn(a, b, base=base): return base + 0.03 * np.clip(1 - b / Lc, 0, 1) + 0.0 * a
        V, F, UV, lato = coppo(r1, r2, Lc, th, sd, r["sopra"], h_fn, na=7 if LEGGERO else 9, nb=3 if LEGGERO else 6)
        rj = rr.normal(0, 0.015)
        du, ds = V[:, 0] * math.cos(rj) - V[:, 1] * math.sin(rj), V[:, 0] * math.sin(rj) + V[:, 1] * math.cos(rj)
        Uw, Sw, H = r["uc"] + du, r["s0"] + ds, V[:, 2]
        if r["stato"] == "scivolato": Sw = Sw - rr.uniform(0.08, 0.2); H = H + 0.01
        tw = np.clip(Sw, -0.2, Smax + 0.05) * ca
        Uw = np.clip(Uw, falda["ul"](tw) - 0.01, falda["ur"](tw) + 0.01); Sw = np.minimum(Sw, Smax + 0.04)
        cella = scegli_cella(r, celle, rr); ox, oy, cw, chh = celle["rett"][cella]
        UVa = np.stack([ox + np.clip(UV[..., 0], 0, 1) * cw, oy + np.clip(UV[..., 1], 0, 1) * chh], -1)
        lx, ly, lw, lh = celle["rett"][celle["lato"]]
        UVa[lato] = np.stack([lx + np.clip(UV[lato][..., 0], 0, 1) * lw, ly + np.clip(UV[lato][..., 1], 0, 1) * lh], -1)
        VV.append(np.stack([Uw, Sw, H], -1)); FF.append(F + nvert); UU.append(UVa); nvert += len(V)
        r["th"] = th; r["ex"] = Lc - sovr; r["hb"] = 0.05 if r["sopra"] else 0.0
    if not VV: return np.zeros((0, 3)), np.zeros((0, 3), int), np.zeros((0, 3, 2)), REG
    return np.concatenate(VV), np.concatenate(FF), np.concatenate(UU), REG


def scegli_cella(r, celle, rr):
    if r["stato"] == "rattoppo" and celle.get("rattoppo"): return celle["rattoppo"][int(rr.integers(len(celle["rattoppo"])))]
    if r.get("muschio", 0) > 0.35 and celle.get("muschio") and rr.random() < 0.4 + r["muschio"] * 0.6: return celle["muschio"][int(rr.integers(len(celle["muschio"])))]
    if r.get("licheni", 0) > 0.3 and celle.get("licheni") and rr.random() < r["licheni"]: return celle["licheni"][int(rr.integers(len(celle["licheni"])))]
    return celle["normale"][int(rr.integers(len(celle["normale"])))]


# ============================================================ atlante delle trame dei pezzi
def atlante(materia, tinte, seme, strati=3, px=384, licheni_col=None, rattoppo_tinte=None, sporco=1.0, grigio=0.0, fattore=1.0):
    """Atlante 4×4 di celle (una cella = un pezzo intero, v=0 la testa). tinte = colori LINEARI del materiale.
    Ritorna col (N,N,3 lineare), nrm (N,N,3), celle {rett: [(x,y,w,h) in UV], normale, licheni, muschio, rattoppo, lato}."""
    G = 4; N = G * px; col = np.zeros((N, N, 3)); alt = np.zeros((N, N)); rg = np.random.default_rng(seme)
    U, Vv = np.meshgrid(np.linspace(0, 1, px), np.linspace(0, 1, px), indexing="ij")     # [i=u, j=v]
    esp = 1.0 / strati                                                                   # tratto esposto (in v)
    ruoli = ["normale"] * 9 + ["licheni"] * 2 + ["muschio"] * 2 + ["rattoppo"] * 2 + ["lato"]
    celle = {"rett": [], "normale": [], "licheni": [], "muschio": [], "rattoppo": [], "lato": None}
    tinte = [np.asarray(t, float) for t in tinte]
    for c in range(G * G):
        ruolo = ruoli[c]; gx, gy = c % G, c // G; sd = seme * 101 + c
        t = tinte[c % len(tinte)] * rg.uniform(0.9, 1.1, 3) ** 0.3 * rg.uniform(0.85, 1.12)
        if ruolo == "rattoppo" and rattoppo_tinte: t = np.asarray(rattoppo_tinte[c % len(rattoppo_tinte)], float) * rg.uniform(0.9, 1.1)
        n1 = frattale((px, px), 48, sd); n2 = rumore((px, px), 6, sd + 1); n3 = rumore((px, px), 2, sd + 2)
        h = 0.3 * n1
        if materia in ("pietra",):
            strati_ = np.sin(Vv * rg.uniform(30, 60) + 2.0 * n1 + rg.uniform(0, 6)) * 0.5        # letti della pietra spaccata
            gradini = np.floor((Vv * rg.uniform(5, 11) + 0.6 * n1) * 1.0) / 6.0 % 1.0                  # sfogli a gradini (spigoli netti)
            h = 0.5 * n1 + 0.25 * strati_ + 0.25 * n2 + 0.08 * n3 + 0.5 * gradini
            c_ = t[None, None] * (1 + 0.2 * n1 + 0.09 * n2 + 0.05 * strati_ + 0.08 * (gradini - 0.5) + 0.05 * n3)[..., None]
            pori = smooth(1.6, 2.4, n2) * 0.35; c_ = c_ * (1 - pori)[..., None]; h = h - pori
        elif materia == "ardesia":
            lam = np.sin(U * rg.uniform(8, 18) + 1.5 * n1) ; scal = smooth(0.2, 0.5, rumore((px, px), 40, sd + 3))
            h = 0.25 * n1 + 0.35 * (lam > 0.6) * scal + 0.1 * n3
            c_ = t[None, None] * (1 + 0.1 * n1 + 0.05 * n2 + 0.08 * (lam > 0.6) * scal)[..., None]
        elif materia == "cotto":
            maculo = smooth(0.8, 1.8, rumore((px, px), 24, sd + 4)) * 0.25
            c_ = t[None, None] * (1 + 0.1 * n1 + 0.04 * n2)[..., None] * (1 - maculo)[..., None]
            sabbia = smooth(2.0, 2.8, n3) * 0.15; c_ = c_ * (1 + sabbia)[..., None]; h = 0.15 * n1 + 0.15 * n3
        elif materia in ("legno", "corteccia"):
            vena = np.sin(U * (90 if materia == "legno" else 40) + 3.0 * rumore((px, px), 30, sd + 5) + 0.5 * n2) * 0.5
            fessure = smooth(0.92, 0.99, np.abs(np.sin(U * rg.uniform(10, 25) + 0.8 * n1)))
            fessure = fessure * smooth(0.5, 0.0, Vv) * rg.uniform(0.3, 1.0)
            c_ = t[None, None] * (1 + 0.12 * vena + 0.08 * n1)[..., None] * (1 - 0.55 * fessure)[..., None]
            h = 0.3 * vena + 0.2 * n1 - 0.8 * fessure
            if materia == "corteccia": h = h + 0.5 * np.abs(np.sin(U * 25 + 2 * n1)); c_ = c_ * (0.85 + 0.15 * np.abs(np.sin(U * 25 + 2 * n1)))[..., None]
        else:
            c_ = t[None, None] * (1 + 0.1 * n1)[..., None]
        # tratto esposto: più scuro e sporco (acqua e tempo), la coda coperta resta più pulita
        vis = smooth(esp + 0.08, esp - 0.04, Vv)
        if ruolo != "lato":
            sp = (0.18 + 0.12 * n1) * sporco
            c_ = c_ * (1 - sp * vis)[..., None]
            g = c_.mean(-1, keepdims=True); c_ = c_ * (1 - grigio * vis[..., None]) + g * grigio * vis[..., None]
            c_ = c_ * (fattore * vis + 1.0 * (1 - vis))[..., None]
            testa = smooth(0.06, 0.0, Vv); c_ = c_ * (1 - 0.25 * testa)[..., None]               # filo della testa scurito
        if ruolo == "licheni":
            lc = licheni_col or [[0.72, 0.38, 0.08], [0.58, 0.6, 0.52]]                                   # sRGB: arancio e grigio verde
            lc = [np.where(np.asarray(c) <= 0.04045, np.asarray(c) / 12.92, ((np.asarray(c) + 0.055) / 1.055) ** 2.4) for c in lc]
            for q, cc in enumerate(lc):
                # rosette che crescono dal filo della testa e dai fianchi esposti (foto di Andorra)
                vicino = smooth(0.3, 0.0, Vv) * 0.7 + smooth(0.12, 0.0, np.minimum(U, 1 - U)) * vis * 0.5
                ros = smooth(0.75, 0.95, frattale((px, px), 8, sd + 11 + q, 3) * 0.5 + vicino * 0.8 - 0.15 * q) * vis * (0.85 if q == 0 else 0.4) * (0.6 if materia in ("legno", "corteccia") else 1.0)
                c_ = c_ * (1 - ros[..., None]) + np.asarray(cc)[None, None] * ros[..., None]; h = h + 0.25 * ros
        if ruolo == "muschio":
            ms = smooth(0.55, 0.95, frattale((px, px), 10, sd + 21, 3) * 0.45 + smooth(0.16, 0.0, Vv) * 0.8 + smooth(0.1, 0.0, np.minimum(U, 1 - U)) * 0.5) * vis
            mc = np.array([0.08, 0.12, 0.035]) * (1 + 0.4 * n2)[..., None]
            c_ = c_ * (1 - 0.75 * ms[..., None]) + mc * 0.75 * ms[..., None]
            alone = smooth(esp, 0.0, Vv) * (0.3 + 0.1 * n1); c_ = c_ * (1 - alone)[..., None] + np.array([0.04, 0.05, 0.02]) * alone[..., None]
        if ruolo == "lato":                         # fianchi e sotto: scuri, appena granulosi
            c_ = t[None, None] * 0.45 * (1 + 0.08 * n2)[..., None]
        sl = (slice(gx * px, (gx + 1) * px), slice(gy * px, (gy + 1) * px))
        col[sl] = c_; alt[sl] = h
        m_ = 1.0 / N
        r_ = (gx * px / N + m_ * 2, gy * px / N + m_ * 2, px / N - m_ * 4, px / N - m_ * 4)
        celle["rett"].append(r_)
        if ruolo == "lato": celle["lato"] = c
        else: celle[ruolo].append(c)
    gu, gv = np.gradient(gaussian_filter(alt, 0.7))
    s_ = 2.5
    nn = np.stack([-gu * s_, -gv * s_, np.ones_like(gu)], -1); nn /= np.linalg.norm(nn, axis=-1, keepdims=True)
    return np.clip(col, 0, 1), nn * 0.5 + 0.5, celle


def atlante_muschio(seme, px=256):
    """Atlante 2×2 dei cuscinetti di muschio: verde vivo, verde oliva, bruno secco, giallastro."""
    tinte = [[0.07, 0.11, 0.03], [0.09, 0.1, 0.035], [0.13, 0.09, 0.045], [0.15, 0.14, 0.05]]   # oliva, scuro, bruno secco, giallastro (foto di Nuthurst)
    G = 2; N = G * px; col = np.zeros((N, N, 3)); alt = np.zeros((N, N))
    for c in range(4):
        gx, gy = c % 2, c // 2; n1 = frattale((px, px), 12, seme + c, 3); n2 = rumore((px, px), 2, seme + c + 7)
        cc = np.asarray(tinte[c])[None, None] * (1 + 0.35 * n1 + 0.25 * n2)[..., None]
        col[gx * px:(gx + 1) * px, gy * px:(gy + 1) * px] = cc; alt[gx * px:(gx + 1) * px, gy * px:(gy + 1) * px] = 0.5 * n1 + 0.8 * n2
    gu, gv = np.gradient(gaussian_filter(alt, 0.6)); nn = np.stack([-gu * 3, -gv * 3, np.ones_like(gu)], -1); nn /= np.linalg.norm(nn, axis=-1, keepdims=True)
    return np.clip(col, 0, 1), nn * 0.5 + 0.5


def cuscinetti(REG, seme, quanti=1.0, sopra_th=0.0):
    """Cuscinetti di muschio lungo le teste dei corsi e nei giunti (foto di Nuthurst). Ritorna V (u, s, h), F, UV."""
    rg = np.random.default_rng(seme); VV, FF, UU = [], [], []; nv = 0
    na, nr = (6, 2) if LEGGERO else (7, 3)
    tot_att = sum(r.get("muschio", 0) ** 2 * quanti * r["w"] * 70 for r in REG if r.get("muschio", 0) >= 0.12)
    fatt = min(1.0, (900 if LEGGERO else 4000) / max(tot_att, 1))          # tetto di ciuffi: con pezzi piccoli e fitti si ingrandiscono
    grand = 1.0 / math.sqrt(fatt)
    th_ = np.linspace(0, 2 * math.pi, na, endpoint=False); ph_ = np.linspace(0, math.pi / 2, nr + 1)[:-1]
    for r in REG:
        m = r.get("muschio", 0.0)
        if m < 0.12 or r.get("stato") == "manca" or r.get("fuori") or r.get("partenza"): continue
        n = rg.poisson(m * m * quanti * r["w"] * 70 * fatt)
        for _ in range(n):
            lungo_testa = rg.random() < 0.78
            if lungo_testa: u = r["uc"] + rg.uniform(-0.5, 0.5) * r["w"]; s = r["s0"] + rg.uniform(-0.01, 0.03)
            else: u = r["uc"] + r["w"] / 2 * rg.choice([-1, 1]); s = r["s0"] + rg.uniform(0.02, max(0.04, r.get("ex", 0.15) * 0.9))
            rad = rg.uniform(0.018, 0.05) * (0.6 + 0.8 * m) * min(grand, 1.8) * (1.6 if rg.random() < 0.15 * m else 1.0)
            hb = r.get("hb", 0.0) * 0.9 + sopra_th
            ax, ay, az = rad * rg.uniform(1.0, 2.2 if lungo_testa else 1.2), rad * rg.uniform(0.7, 1.1), rad * rg.uniform(0.45, 0.8)
            Vs = []
            for p in ph_:
                for t in th_:
                    j = 1 + 0.18 * rg.normal()
                    Vs.append([u + ax * math.cos(t) * math.cos(p) * j, s + ay * math.sin(t) * math.cos(p) * j, hb - az * 0.3 + az * math.sin(p) * j])
            Vs.append([u, s, hb + az * (0.9 + 0.2 * rg.random())])
            Vs = np.array(Vs); F = []
            for i in range(nr - 1):
                for k in range(na):
                    a_, b_ = i * na + k, i * na + (k + 1) % na; F += [[a_, b_, b_ + na], [a_, b_ + na, a_ + na]]
            top = len(Vs) - 1
            for k in range(na): F.append([(nr - 1) * na + k, (nr - 1) * na + (k + 1) % na, top])
            F = np.array(F)
            c = int(rg.choice(4, p=[0.4, 0.3, 0.2, 0.1])); ox, oy = (c % 2) * 0.5, (c // 2) * 0.5
            uv = np.stack([ox + 0.03 + 0.44 * (Vs[:, 0] - Vs[:, 0].min()) / (np.ptp(Vs[:, 0]) + 1e-6), oy + 0.03 + 0.44 * (Vs[:, 1] - Vs[:, 1].min()) / (np.ptp(Vs[:, 1]) + 1e-6)], -1)
            VV.append(Vs); FF.append(F + nv); UU.append(uv[F]); nv += len(Vs)
    if not VV: return np.zeros((0, 3)), np.zeros((0, 3), int), np.zeros((0, 3, 2))
    return np.concatenate(VV), np.concatenate(FF), np.concatenate(UU)


def listelli_travicelli(falda, righe, strati, seme, passo_trav=0.6):
    """Listelli (uno per corso, alla coda) e travicelli (ogni ~0,6 m) sotto il manto, come scatole (u, s, h) + UV in metri."""
    A = falda["A"]; ca = math.cos(A); T = falda["T"]; Smax = T / ca; VV, FF, UU = [], [], []; nv = 0
    def scatola(c0, c1, larg, alt, asse):
        """scatola fra c0 e c1 (u, s, h) lungo asse 'u' o 's', larga larg (nell'altro asse del piano), alta alt (giù)."""
        c0, c1 = np.array(c0, float), np.array(c1, float); d = c1 - c0; L = np.linalg.norm(d)
        if L < 1e-3: return
        e1 = d / L; e2 = np.array([0, 1.0, 0]) if asse == "u" else np.array([1.0, 0, 0]); e3 = np.array([0, 0, 1.0])
        P = []
        for x in (0, L):
            for y in (-larg / 2, larg / 2):
                for z in (-alt, 0): P.append(c0 + e1 * x + e2 * y + e3 * z)
        P = np.array(P)
        F = np.array([[0, 4, 6], [0, 6, 2], [1, 3, 7], [1, 7, 5], [0, 1, 5], [0, 5, 4], [2, 6, 7], [2, 7, 3], [0, 2, 3], [0, 3, 1], [4, 5, 7], [4, 7, 6]])
        uv = np.stack([np.array([0, 0, 0, 0, L, L, L, L]), np.array([0, alt, larg, larg + alt] * 2)], -1)
        nonlocal nv
        VV.append(P); FF.append(F + nv); UU.append(uv[F]); nv += 8
    rg = np.random.default_rng(seme)
    for k in range(len(righe)):
        s = righe[k] + (righe[min(k + strati, len(righe) - 1)] - righe[k]) * 0.85 if k + strati < len(righe) else righe[k] + 0.1
        if s > Smax: s = Smax - 0.03
        if s < 0.05: continue
        t = s * ca; lo, hi = float(falda["ul"](t)), float(falda["ur"](t))
        if hi - lo < 0.1: continue
        scatola((lo, s, 0.0), (hi, s, 0.0), 0.05, 0.022, "u")
    ul0, ur0 = float(falda["ul"](0)), float(falda["ur"](0))
    for u in np.arange(ul0 + 0.15, ur0 - 0.05, passo_trav):
        ts = np.linspace(0, T, 60); dentro = (falda["ul"](ts) < u - 0.03) & (u + 0.03 < falda["ur"](ts))
        if not dentro.any(): continue
        t1 = ts[dentro].max(); t0 = ts[dentro].min()
        uu = u + rg.normal(0, 0.01); ss = np.linspace(t0 / ca, t1 / ca, max(2, int((t1 - t0) / ca / 0.3) + 1))
        for a_, b_ in zip(ss[:-1], ss[1:]): scatola((uu, a_, -0.022), (uu, b_ + 0.01, -0.022), 0.07, 0.1, "s")
    if not VV: return np.zeros((0, 3)), np.zeros((0, 3), int), np.zeros((0, 3, 2))
    return np.concatenate(VV), np.concatenate(FF), np.concatenate(UU)


def neve_falda(falda, seme, alto, sopra, du=0.06):
    """Strato di neve sulla falda come griglia (u, s, h): spessore da un rumore largo, più sottile verso la gronda, buchi dove
    si scioglie (lì la griglia scende sotto il manto e sparisce), cornice arrotondata che sporge in gronda."""
    A = falda["A"]; ca = math.cos(A); T = falda["T"]; Smax = T / ca
    ul0 = min(float(falda["ul"](0)), float(falda["ul"](T))); ur0 = max(float(falda["ur"](0)), float(falda["ur"](T)))
    if not LEGGERO: du = min(du, 0.035)
    ext = 0.1                                                          # oltre il colmo e i displuvi: si incastra con la neve dell'altra falda
    nu, ns = max(4, int((ur0 - ul0 + 2 * ext) / du) + 1), max(4, int((Smax + 0.1 + ext) / du) + 1)
    sv, uu = np.meshgrid(np.linspace(-0.1, Smax + ext, ns), np.linspace(0, 1, nu))
    tt = np.clip(sv, 0, Smax) * ca; lo, hi = falda["ul"](tt), falda["ur"](tt)
    U = lo - ext + uu * (hi - lo + 2 * ext)
    n1 = rumore(U.shape, max(2, int(1.2 / du)), seme); n2 = rumore(U.shape, max(1, int(0.35 / du)), seme + 1)
    n3 = rumore(U.shape, max(1, int(0.12 / du)), seme + 2)
    # cumuli portati dal vento: onde lunghe di traverso alla falda, più un grano fine (la neve vera non è un lenzuolo)
    onde = np.sin(U * 2 * math.pi / 1.7 + 1.3 * n1 + 0.6 * sv) * 0.12
    d = alto * (0.75 + 0.25 * n1 + 0.12 * n2 + 0.05 * n3 + onde) * (0.55 + 0.45 * smooth(0.0, 1.2, sv))
    # dove la neve se ne va (foto di tetti che si sgelano): dal colmo in giù, perché il caldo della casa sale, e a strisce
    # fra un travicello e l'altro (sopra i travicelli il tetto è più freddo e la neve resta); niente buchi tondi a caso
    rg_ = np.random.default_rng(seme + 9); q = rg_.uniform(0.15, 0.55); off = rg_.uniform(0, 0.6)
    da_colmo = smooth(Smax * (1 - q) - 0.3, Smax * (1 - q) + 0.5, sv + 0.35 * n2 + 0.2 * n1)
    fra_travi = smooth(0.2, 0.75, 0.5 + 0.5 * np.cos(2 * math.pi * (U - off) / 0.6) + 0.15 * n3)
    via = da_colmo * (0.35 + 0.65 * fra_travi) + 0.25 * smooth(0.5, 1.3, n2 - n1) * smooth(0.6, 0.0, sv / max(Smax, 0.1))
    buchi = smooth(0.62, 0.45, via)
    d = d * buchi
    H = sopra + np.where(d > 0.008, d, -0.06)
    H = gaussian_filter(H, 0.8)
    # cornice in gronda: la neve sporge e si arrotonda in giù
    g = sv < 0; H = np.where(g, sopra + d * np.sqrt(np.clip(1 - (sv / 0.1) ** 2, 0, 1)) - 0.02 * (-sv / 0.1), H)
    idx = np.arange(nu * ns).reshape(nu, ns)
    q = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
    F = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
    V = np.stack([U.ravel(), sv.ravel(), H.ravel()], -1)
    UV = np.stack([V[:, 0] / 2.0, V[:, 1] / 2.0], -1)[F]
    return V, F, UV, d


def nel_mondo(falda, V):
    """(u, s, h) della falda -> coordinate del mondo, con la normale locale del profilo (campana compresa)."""
    if falda.get("mappa") is not None: return falda["mappa"](V[:, 0], V[:, 1] * math.cos(falda["A"]), V[:, 2])
    O, eu, eh, A = falda["O"], falda["eu"], falda["eh"], falda["A"]; ez = np.array([0, 0, 1.0]); ca = math.cos(A)
    t = V[:, 1] * ca; q = falda["quota"](t); dq = (falda["quota"](t + 0.01) - falda["quota"](t - 0.01)) / 0.02
    nloc = -dq[:, None] * eh[None] + ez[None]; nloc /= np.linalg.norm(nloc, axis=1, keepdims=True)
    return O[None] + V[:, :1] * eu[None] + t[:, None] * eh[None] + q[:, None] * ez[None] + V[:, 2:3] * nloc


def ciuffi_erba(falda, seme, densita, h_base, alt=(0.06, 0.2), secco=0.3, campo=None):
    """Ciuffi d'erba sulle zolle (o sui tetti trascurati): ogni ciuffo è un ventaglio di fili piatti che si piegano col peso.
    Ritorna V (u, s, h), F, UV su una striscia di colori (u = colore del ciuffo, v = altezza del filo)."""
    rg = np.random.default_rng(seme); A = falda["A"]; ca = math.cos(A); T = falda["T"]; Smax = T / ca
    lo0 = min(float(falda["ul"](0)), float(falda["ul"](T))); hi0 = max(float(falda["ur"](0)), float(falda["ur"](T)))
    area = (hi0 - lo0) * Smax; n = int(area * densita)
    VV, FF, UU = [], [], []; nv = 0
    for _ in range(n):
        s = rg.uniform(0.02, Smax - 0.05); t = s * ca; lo, hi = float(falda["ul"](t)), float(falda["ur"](t))
        if hi - lo < 0.1: continue
        u = rg.uniform(lo + 0.03, hi - 0.03)
        f = 1.0 if campo is None else float(campo(np.array([u]), np.array([s]))[0])
        if rg.random() > f: continue
        k = int(rg.integers(7, 14)); col_u = (0.9 if rg.random() < secco else rg.uniform(0.05, 0.6))
        H0 = rg.uniform(*alt) * (0.6 + 0.6 * f)
        for j in range(k):
            az = rg.uniform(0, 2 * math.pi); H = H0 * rg.uniform(0.6, 1.1); pieg = rg.uniform(0.2, 0.8)
            dx, dy = math.cos(az), math.sin(az); w = rg.uniform(0.006, 0.012); px, py = -dy, dx
            P = []
            for q, z in enumerate((0.0, 0.5, 1.0)):
                off = pieg * H * z * z; ww = w * (1 - z * 0.9)
                cx, cy, cz = u + dx * off + rg.normal(0, 0.003), s + dy * off, h_base + H * z * (1 - 0.35 * pieg * z) - 0.01
                P += [[cx - px * ww, cy - py * ww, cz], [cx + px * ww, cy + py * ww, cz]]
            P = np.array(P); F = np.array([[0, 1, 3], [0, 3, 2], [2, 3, 5], [2, 5, 4]])
            uv = np.array([[col_u, 0.02], [col_u + 0.02, 0.02], [col_u, 0.5], [col_u + 0.02, 0.5], [col_u, 0.98], [col_u + 0.02, 0.98]])
            VV.append(P); FF.append(F + nv); UU.append(uv[F]); nv += 6
    if not VV: return np.zeros((0, 3)), np.zeros((0, 3), int), np.zeros((0, 3, 2))
    return np.concatenate(VV), np.concatenate(FF), np.concatenate(UU)


def striscia_erba(px=64):
    """Colori dei fili: verde scuro alla base, verde chiaro alla punta; a destra (u>0.8) l'erba secca paglierina. sRGB."""
    U, Vv = np.meshgrid(np.linspace(0, 1, px), np.linspace(0, 1, px), indexing="ij")
    verde = np.array([0.16, 0.3, 0.07]) * (1 - U[..., None] * 0.5) + np.array([0.36, 0.45, 0.14]) * (U[..., None] * 0.5)
    secca = np.array([0.6, 0.53, 0.3])
    c = np.where((U > 0.8)[..., None], secca, verde)
    c = c * (0.55 + 0.45 * Vv[..., None]); return np.clip(c, 0, 1)


# ------------------------------------------------------------------ paglia e canna da vicino (tasselli ripetibili)
# Fonti (foto di casi reali, Wikimedia Commons): «Thatched roof detail» e simili: nella paglia lunga si vedono steli interi
# pettinati lungo la falda (3-5 mm, lunghi 20-50 cm, leggermente storti, quelli sopra coprono quelli sotto); nella canna
# palustre e nella paglia pettinata la falda mostra quasi solo le TESTE degli steli (tagliate e battute col «leggett»):
# tratti corti e fitti con l'estremità scura e cava. In gronda il taglio mostra le teste come puntini fitti.
def steli_tile(px, L, seme, tipo="paglia", sovra=3):
    """Tassello ripetibile px×px (lato L metri; asse 0 = lungo la gronda, asse 1 = su per la falda).
    Ritorna (molt_colore, quota 0-1, grigio 0-1): il colore va moltiplicato per molt (media ~1)."""
    from PIL import Image, ImageDraw
    rg = np.random.default_rng(seme); P = px * sovra; k = P / L
    C = Image.new("L", (P, P), 60); H = Image.new("L", (P, P), 0); G = Image.new("L", (P, P), 0)
    dc, dh, dg = ImageDraw.Draw(C), ImageDraw.Draw(H), ImageDraw.Draw(G)
    if tipo == "paglia": w_m, lung, ang, cop = (0.0032, 0.0052), (0.12, 0.45), 0.10, 3.2
    elif tipo == "canna": w_m, lung, ang, cop = (0.0045, 0.0075), (0.025, 0.07), 0.05, 2.6
    else: w_m, lung, ang, cop = (0.0035, 0.0055), (0.0, 0.0), 0.0, 1.0       # «teste»: puntini del taglio in gronda
    if tipo == "teste":
        n = int(cop * L * L / (0.0045 ** 2 * 0.9))
        for i in range(n):
            x, y = rg.uniform(0, P, 2); r = rg.uniform(*w_m) * k / 2; v = int(np.clip(rg.normal(150, 28), 80, 230)); h = int(rg.uniform(60, 250))
            for ox in (-P, 0, P):
                for oy in (-P, 0, P):
                    X, Y = x + ox, y + oy
                    if -2 * r < X < P + 2 * r and -2 * r < Y < P + 2 * r:
                        dc.ellipse([X - r, Y - r, X + r, Y + r], fill=v); dh.ellipse([X - r, Y - r, X + r, Y + r], fill=h)
                        ri = r * 0.45; dc.ellipse([X - ri, Y - ri, X + ri, Y + ri], fill=int(v * 0.35))      # stelo cavo
    else:
        n = int(cop * L * L / (np.mean(w_m) * np.mean(lung)))
        for i in range(n):
            x0, y0 = rg.uniform(0, P, 2); l = rg.uniform(*lung) * k; a = rg.normal(0, ang); w = rg.uniform(*w_m) * k
            curva = rg.normal(0, 0.04) * l
            pts = [(x0 + t * l, y0 + t * l * math.sin(a) + curva * math.sin(math.pi * t)) for t in np.linspace(0, 1, 6)]
            v = float(np.clip(rg.normal(1.0, 0.14), 0.6, 1.35)); grig = int(np.clip(rg.normal(0.25, 0.25), 0, 1) * 255)
            h = int(40 + 215 * i / n)                                          # quelli tirati dopo stanno sopra
            for ox in (-P, 0, P):
                for oy in (-P, 0, P):
                    q = [(px_ + ox, py_ + oy) for px_, py_ in pts]
                    if max(p[0] for p in q) < -w or min(p[0] for p in q) > P + w or max(p[1] for p in q) < -w or min(p[1] for p in q) > P + w: continue
                    dc.line(q, fill=int(v * 95), width=max(1, int(w + 1.5)))              # bordo in ombra
                    dc.line(q, fill=int(v * 150), width=max(1, int(w * 0.6)))             # dorso illuminato
                    dh.line(q, fill=h, width=max(1, int(w))); dg.line(q, fill=grig, width=max(1, int(w)))
                    if tipo == "canna":                                        # la testa tagliata, in basso: scura e cava
                        X, Y = q[0]; r = w * 0.55; dc.ellipse([X - r, Y - r * 0.8, X + r * 0.6, Y + r * 0.8], fill=int(v * 75))
    f = lambda im: np.asarray(im.resize((px, px), Image.LANCZOS), float).T / 255.0       # [x=lungo la falda] -> [u, s]
    c, h, g = f(C).T, f(H).T, f(G).T       # in PIL x è la colonna: le righe (y) sono u, le colonne (x) sono s
    c = c / max(c.mean(), 1e-3)
    return c, h, g


# ------------------------------------------------------------------ foglie secche cadute sul tetto (vere, non macchie)
# Caso reale: le foglie cadute stanno in poche, accartocciate e brune (non arancioni accese), radunate in basso, contro gli
# ostacoli e nelle conche; ognuna ha la sua sagoma e le venature, e alza un poco gli orli.
def atlante_foglie(px=256):
    """Atlante RGBA 2×2 di foglie secche (quercia lobata, faggio ovale, tiglio a cuore, salice stretta). sRGB, alfa 0/1."""
    c = np.zeros((px, px, 4)); h = px // 2
    rg = np.random.default_rng(5)
    for i, tipo in enumerate(("quercia", "faggio", "tiglio", "salice")):
        X, Y = np.meshgrid(np.linspace(-1, 1, h), np.linspace(-1, 1, h), indexing="ij")    # X lungo la foglia
        r = np.abs(Y)
        if tipo == "quercia": w = 0.55 * np.sin(np.pi * np.clip((X + 1) / 2, 0, 1)) ** 0.7 * (0.75 + 0.25 * np.cos(X * 14))
        elif tipo == "faggio": w = 0.5 * np.sin(np.pi * np.clip((X + 1) / 2, 0, 1)) ** 0.8
        elif tipo == "tiglio": w = 0.7 * np.sin(np.pi * np.clip((X + 1) / 2, 0, 1)) ** 0.5 * (1 - 0.3 * np.exp(-((X + 0.9) / 0.15) ** 2))
        else: w = 0.22 * np.sin(np.pi * np.clip((X + 1) / 2, 0, 1)) ** 0.9
        a = (r < w * 0.95).astype(float) * (X > -0.95) * (X < 0.95)
        a = np.maximum(a, (r < 0.03) * (X < -0.85) * (X > -1))                  # picciolo
        base = np.array([[0.42, 0.27, 0.12], [0.5, 0.33, 0.15], [0.36, 0.24, 0.11], [0.45, 0.36, 0.17]][i])
        sec = np.exp(-((np.mod(X * 6 - np.abs(Y) * 5, 1.0) - 0.5) / 0.08) ** 2) * (r < w * 0.8)
        col = base[None, None] * (0.85 + 0.25 * rg.random((h, h)) ** 3)[..., None]
        col = col * (1 - 0.3 * np.exp(-(r / 0.03) ** 2))[..., None] * (1 - 0.18 * sec)[..., None]
        col = col * (0.75 + 0.25 * np.clip(1 - r / np.maximum(w, 1e-3), 0, 1))[..., None]      # orli più scuri e secchi
        ox, oy = (i % 2) * h, (i // 2) * h
        c[ox:ox + h, oy:oy + h, :3] = col; c[ox:ox + h, oy:oy + h, 3] = a
    return np.clip(c, 0, 1)


def foglie(falda, seme, n, sopra, campo=None):
    """n foglie posate sulla falda: griglia 3×2 accartocciata (orli in su), ruotate a caso, più fitte in basso.
    Ritorna V (u, s, h), F, UV nell'atlante 2×2."""
    rg = np.random.default_rng(seme); A = falda["A"]; ca = math.cos(A); T = falda["T"]; Smax = T / ca
    VV, FF, UU = [], [], []; nv = 0; prove = 0
    while len(VV) < n and prove < n * 20:
        prove += 1
        s = Smax * rg.random() ** 1.8; t = s * ca; lo, hi = float(falda["ul"](t)), float(falda["ur"](t))
        if hi - lo < 0.2: continue
        u = rg.uniform(lo + 0.08, hi - 0.08)
        if campo is not None and rg.random() > campo(u, s): continue
        L = rg.uniform(0.04, 0.09); k = int(rg.integers(4)); W = L * (0.3 if k == 3 else 0.55)
        a = rg.uniform(0, 2 * math.pi); ca_, sa_ = math.cos(a), math.sin(a); arr = rg.uniform(0.15, 0.6)
        xs, ys = np.linspace(-1, 1, 4), np.linspace(-1, 1, 3)
        X, Y = np.meshgrid(xs, ys, indexing="ij")
        hloc = sopra + 0.002 + L * 0.25 * arr * (Y ** 2) + L * 0.08 * arr * X ** 2   # orli e punte alzati
        du = X * L / 2 * ca_ - Y * W / 2 * sa_; ds = X * L / 2 * sa_ + Y * W / 2 * ca_
        V = np.stack([u + du, s + ds, hloc], -1).reshape(-1, 3)
        idx = np.arange(12).reshape(4, 3)
        q = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
        F = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]) + nv
        ox, oy = (k % 2) * 0.5, (k // 2) * 0.5
        uvv = np.stack([ox + (X.ravel() + 1) / 4, oy + (Y.ravel() + 1) / 4], -1)
        VV.append(V); FF.append(F); UU.append(uvv); nv += 12
    if not VV: return np.zeros((0, 3)), np.zeros((0, 3), int), np.zeros((0, 3, 2))
    V = np.concatenate(VV); F = np.concatenate(FF); UVv = np.concatenate(UU)
    return V, F, UVv[F]


# ------------------------------------------------------------------ steli sciolti sopra la paglia (carte, come nei campi)
# Da vicino la paglia vera non è una superficie liscia dipinta: gli steli dello strato in vista sporgono di qualche millimetro,
# fanno ombra fra loro e rompono la sagoma. Si fa col metodo delle carte (campo.py): quad quasi distesi sulla falda, con
# mazzetti di steli disegnati in un atlante RGBA; il capo tagliato verso la gronda, appena sollevato, l'altro infilato sotto.
def atlante_steli(tinte_srgb, px=512, tipo="paglia", seme=7):
    """Atlante RGBA 2 colonne × 4 righe di mazzetti di steli; nella cella x = lungo lo stelo (0 = capo tagliato)."""
    from PIL import Image, ImageDraw
    rg = np.random.default_rng(seme); cw, ch = px // 2, px // 8; S = 3
    out = np.zeros((px, px, 4))
    for c in range(8):
        im = Image.new("RGBA", (cw * S, ch * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        n = int(rg.integers(7, 14)) if tipo == "paglia" else int(rg.integers(5, 9))
        for k in range(n):
            y0 = rg.uniform(0.15, 0.85) * ch * S; dy = rg.normal(0, 0.06) * ch * S
            x0 = rg.uniform(0, 0.12) * cw * S; x1 = rg.uniform(0.75, 1.0) * cw * S
            w = (rg.uniform(2.0, 3.4) if tipo == "paglia" else rg.uniform(3.0, 4.5)) * S
            t = np.array(tinte_srgb[int(rg.integers(len(tinte_srgb)))]) * rg.uniform(0.8, 1.15)
            sc = tuple(int(255 * np.clip(v * 0.6, 0, 1)) for v in t) + (255,); ch_ = tuple(int(255 * np.clip(v * 1.1, 0, 1)) for v in t) + (255,)
            pts = [(x0 + (x1 - x0) * u, y0 + dy * u + rg.normal(0, 0.3) * S) for u in np.linspace(0, 1, 5)]
            d.line(pts, fill=sc, width=int(w)); d.line([(p[0], p[1] - w * 0.15) for p in pts], fill=ch_, width=max(1, int(w * 0.45)))
            if tipo == "canna": d.ellipse([x0 - w * 0.3, y0 - w * 0.5, x0 + w * 0.4, y0 + w * 0.5], fill=(40, 32, 22, 255))   # testa cava
        a = np.asarray(im.resize((cw, ch), Image.LANCZOS), float) / 255.0       # [y, x, 4]
        ox, oy = (c % 2) * cw, (c // 2) * ch
        out[ox:ox + cw, oy:oy + ch] = a.transpose(1, 0, 2)
    out[..., :3] = np.where(out[..., 3:] > 0.01, out[..., :3] / np.maximum(out[..., 3:], 1e-3), 0)   # colore non premoltiplicato
    out[..., 3] = (out[..., 3] > 0.5).astype(float)
    return np.clip(out, 0, 1)


def carte_steli(falda, seme, densita, sopra, campo=None, lung=(0.18, 0.4), larg=(0.035, 0.07)):
    """Carte di steli sulla falda: (u, s, h) con il capo tagliato in basso sollevato di 0,5-2,5 cm e la coda infilata;
    campo(u, s) 0-1 = probabilità (meno dove c'è muschio o dove la paglia è consumata)."""
    rg = np.random.default_rng(seme); A = falda["A"]; ca = math.cos(A); T = falda["T"]; Smax = T / ca
    lo0 = min(float(falda["ul"](0)), float(falda["ul"](T))); hi0 = max(float(falda["ur"](0)), float(falda["ur"](T)))
    n = int((hi0 - lo0) * Smax * densita)
    s = rg.uniform(0.05, Smax - 0.1, n); u = rg.uniform(lo0, hi0, n); t = s * ca
    lo, hi = np.asarray(falda["ul"](t), float) * np.ones(n), np.asarray(falda["ur"](t), float) * np.ones(n)
    ok = (u > lo + 0.08) & (u < hi - 0.08)
    if campo is not None: ok &= rg.random(n) < campo(u, s)
    u, s = u[ok], s[ok]; m = len(u)
    if m == 0: return np.zeros((0, 3)), np.zeros((0, 3), int), np.zeros((0, 3, 2))
    L = rg.uniform(*lung, m); W = rg.uniform(*larg, m); a = rg.normal(0, 0.07, m)          # quasi tutte lungo la falda
    alza = rg.uniform(0.005, 0.025, m); cella = rg.integers(0, 8, m)
    xs = np.array([0.0, 0.5, 1.0]); ys = np.array([-0.5, 0.5])
    X, Y = np.meshgrid(xs, ys, indexing="ij"); X, Y = X.ravel(), Y.ravel()            # 6 vertici per carta
    du = (-np.sin(a))[:, None] * X[None] * L[:, None] + np.cos(a)[:, None] * Y[None] * W[:, None]
    ds = np.cos(a)[:, None] * X[None] * L[:, None] + np.sin(a)[:, None] * Y[None] * W[:, None]
    uu_, ss_ = u[:, None] + du, s[:, None] + ds
    base = sopra(uu_, ss_) if callable(sopra) else sopra                    # quota vera del manto sotto ogni vertice
    h = base + alza[:, None] * (1 - X[None]) ** 1.5 - 0.004 * X[None]
    V = np.stack([uu_, ss_, h], -1).reshape(-1, 3)
    ox, oy = (cella % 2) * 0.5, (cella // 2) * 0.125
    UVv = np.stack([ox[:, None] + X[None] * 0.5 * 0.98 + 0.005, oy[:, None] + (Y[None] + 0.5) * 0.125 * 0.96 + 0.0025], -1).reshape(-1, 2)
    q = np.array([[0, 2, 3], [0, 3, 1], [2, 4, 5], [2, 5, 3]])                    # indici in (x, y) ravel: (0,0)=0 (0,1)=1 (.5,0)=2 ...
    F = (q[None] + 6 * np.arange(m)[:, None, None]).reshape(-1, 3)
    return V, F, UVv[F]
