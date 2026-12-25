# Parti a sé dei quadrupedi (25/12): orecchie, corna, coda e fiocco, occhi, criniera e ciuffo, peli lunghi.
# Ogni funzione ritorna maglie numpy (vertici, facce quad/tri, colori per vertice) che animale.py porta in Blender.
# Le forme sono regole con un motivo; le misure arrivano da regole/animale.json.
import numpy as np


def _tubo(curva, raggi, n=10, colori=None, chiudi=True, schiaccia=None, ondula=None):
    """Tubo lungo una curva (N×3) con raggio per punto. schiaccia = rapporto della sezione (lato/alto).
    ondula = (ampiezza relativa, numero di creste lungo il tubo) per gli anelli delle corna."""
    curva = np.asarray(curva, float); N = len(curva)
    T = np.gradient(curva, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-12
    # trasporto parallelo del riferimento
    ref = np.array([0, 0, 1.0]) if abs(T[0, 2]) < 0.9 else np.array([1.0, 0, 0])
    Nn = np.cross(T[0], ref); Nn /= np.linalg.norm(Nn); Ns = [Nn]
    for i in range(1, N):
        v = Ns[-1] - T[i] * (Ns[-1] @ T[i]); v /= np.linalg.norm(v) + 1e-12; Ns.append(v)
    Ns = np.array(Ns); B = np.cross(T, Ns)
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    V = []
    for i in range(N):
        r = raggi[i]
        if ondula is not None: r = r * (1 + ondula[0] * np.sin(2 * np.pi * ondula[1] * i / (N - 1)) ** 8)
        sx = 1.0 if schiaccia is None else schiaccia
        for t in a: V.append(curva[i] + r * (np.cos(t) * Ns[i] + sx * np.sin(t) * B[i]))
    V = np.array(V); F = []
    for i in range(N - 1):
        for j in range(n):
            F.append([i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j])
    if chiudi:
        c0 = len(V); V = np.vstack([V, curva[0], curva[-1]])
        for j in range(n):
            F.append([c0, (j + 1) % n, j]); F.append([c0 + 1, (N - 1) * n + j, (N - 1) * n + (j + 1) % n])
    return V, F


def orecchio(base, f, su, lat, lato, L, W, tipo, rng, spess=0.006, cavo=0.35):
    """Orecchio a foglia incavata. tipo: orizzontale (bovino), eretto (cavallo, asino, gatto, cane da pastore),
    pendente (maiale di razza lunga, segugio), semi (pecora, capra). Ritorna V, F, e la direzione della punta."""
    if tipo == "visiera":
        # maiale a orecchie grandi (Cinta, maiali neri di bosco): l'orecchio parte in alto, va in avanti e cade sugli occhi
        d = f * 0.80 + lat * lato * 0.28 + su * 0.40; d = d / np.linalg.norm(d)
        n0 = -(su * 0.55 + lat * lato * 0.85)       # a tetto sopra l'occhio: la faccia interna (rosa) guarda giù verso la tempia, fuori resta il colore del corpo
    else:
        ang = {"orizzontale": (0.10, 0.85), "eretto": (0.95, 0.30), "pendente": (-0.85, 0.40), "semi": (-0.25, 0.85), "semieretto": (0.80, 0.40)}[tipo]
        up, out = ang
        d = su * up * 0.6 + np.array([0, 0, 1.0]) * up * 0.4 + lat * lato * out - f * 0.25
        d = d / np.linalg.norm(d)
        # piano dell'orecchio: la conca guarda in avanti e di lato
        n0 = f * 0.8 + lat * lato * 0.3
    n0 = n0 - d * (n0 @ d); n0 /= np.linalg.norm(n0)
    w0 = np.cross(d, n0); w0 /= np.linalg.norm(w0)
    nu, nv = 14, 9
    V = []; Vb = []
    for i in range(nu):
        u = i / (nu - 1)
        larg = W * 0.5 * np.sin(np.pi * np.clip(0.12 + 0.88 * u, 0, 1)) ** (0.75 if tipo != "eretto" else 1.1) * (1 - 0.35 * u ** 3)
        if tipo == "eretto": larg *= (1 - 0.55 * u ** 1.6)
        if tipo == "visiera":   # orecchio del maiale: triangolo a base larga che finisce a punta, bordi appena convessi
            larg = W * 0.5 * (min(1.0, 0.55 + 3.0 * u) * (1 - u) ** 0.85)
        caduta = (-0.35 * L * u ** 2) if tipo == "pendente" else (-0.55 * L * u ** 1.6) if tipo == "visiera" else 0.0
        for j in range(nv):
            v = (j / (nv - 1)) * 2 - 1
            conca = -cavo * larg * (1 - v * v) * np.sin(np.pi * min(u * 1.05, 1)) ** 0.5
            p = base + d * (L * u) + w0 * (larg * v) + n0 * conca + np.array([0, 0, caduta])
            if tipo == "semieretto" and u > 0.5:      # cane: orecchio che sale e piega la punta in avanti (orecchio «a rosa» o semieretto)
                k_ = (u - 0.5) / 0.5
                p = p + (f * 0.55 - d * 0.55 + np.array([0, 0, -0.35])) * L * 0.5 * k_ ** 1.5
            V.append(p); Vb.append(p - n0 * spess * (1 - 0.6 * u))
    V = np.array(V + Vb); F = []
    off = nu * nv
    for i in range(nu - 1):
        for j in range(nv - 1):
            a, b, c, d_ = i * nv + j, i * nv + j + 1, (i + 1) * nv + j + 1, (i + 1) * nv + j
            F.append([a, b, c, d_]); F.append([a + off, d_ + off, c + off, b + off])
    for i in range(nu - 1):          # bordo
        for j in (0, nv - 1):
            a, b = i * nv + j, (i + 1) * nv + j
            F.append([a, b, b + off, a + off] if j == 0 else [b, a, a + off, b + off])
    for j in range(nv - 1):
        a, b = (nu - 1) * nv + j, (nu - 1) * nv + j + 1
        F.append([b, a, a + off, b + off])
    interno = np.r_[np.ones(off), np.zeros(off)]       # per il colore: dentro più chiaro
    punta = (np.linspace(0, 1, nu)[:, None] * np.ones(nv)).ravel(); punta = np.r_[punta, punta]
    return V, F, interno, punta


def corno(base, f, su, lat, lato, L, R, tipo, rng, anelli=0.0):
    """Corno conico lungo una curva. tipo: lira (bovino: fuori, avanti, su), corto (bovino corto o giovane),
    scimitarra (capra: indietro e fuori), spirale (montone: avvolto attorno all'orecchio), dritto (in alto, indietro).
    Ritorna V, F e la coordinata lungo il corno (0 base -> 1 punta) per il colore."""
    n = 26; t = np.linspace(0, 1, n); P = []
    for u in t:
        if tipo in ("lira", "corto"):
            p = lat * lato * (u * 0.75) + su * (0.10 * u + 0.30 * u * u) - f * (0.05 * u + 0.40 * u * u)
        elif tipo == "mezzaluna":     # bovino a mezzaluna: fuori, poi avanti e in su in curva larga
            p = lat * lato * np.sin(u * 1.4) * 0.7 + su * (0.35 * u * u) - f * (0.10 * u + 0.45 * u * u)
        elif tipo == "scimitarra":    # capra: in su dalla nuca, poi all'indietro in arco
            p = -f * (0.55 * u + 0.15 * u * u) - su * (0.55 * u * u) + lat * lato * (0.20 * u)
        elif tipo == "spirale":       # montone: esce in alto e indietro, gira in basso e torna avanti attorno all'orecchio
            a = u * 1.6 * np.pi
            p = (-f * np.sin(a) * 0.34 + su * (np.cos(a) - 1) * 0.30 * -1.0 * 0 + (-su) * (1 - np.cos(a)) * 0.0 +
                 np.array([0, 0, 1.0]) * 0 + lat * lato * (0.10 + 0.32 * u))
            p = p + (su * 0.0)
            # nella cornice della testa: «indietro» = -f, «sopra» = su; spirale nel piano (-f, -su) che si allontana di lato
            p = (-f) * (np.sin(a) * 0.34) + (su) * ((np.cos(a) - 1) * 0.34) + lat * lato * (0.10 + 0.30 * u)
        else:
            p = su * u * 0.7 - f * u * 0.35 + lat * lato * u * 0.12
        P.append(p)
    P = np.array(P); l = np.sum(np.linalg.norm(np.diff(P, axis=0), axis=1)); P = base + P * (L / max(l, 1e-6))
    raggi = R * (1 - t) ** 0.85 + R * 0.04
    V, F = _tubo(P, raggi, n=12, ondula=(anelli, 14) if anelli else None, schiaccia=0.85 if tipo in ("scimitarra", "spirale") else 1.0)
    lungo = np.r_[np.repeat(t, 12), 0, 1]
    return V, F, lungo


def coda(base, H, L, R, tipo, rng, verso=(0, 0, -1), punta=0.75):
    """Coda: tubo che pende dall'attaccatura, con una leggera curva. tipo: pendente (bovino, cavallo, pecora a coda lunga),
    riccia (maiale), alta (cane, gatto in su), a falce. Ritorna V, F e la coordinata lungo la coda."""
    n = 22; t = np.linspace(0, 1, n); P = []
    for u in t:
        if tipo == "pendente":
            p = np.array([-0.10 * u, 0.02 * np.sin(u * 3) * rng.uniform(-1, 1), -1.0 * u])
        elif tipo == "riccia":
            a = u * 3.2 * np.pi; p = np.array([-0.25 * u - 0.12 * np.sin(a), 0.12 * (1 - np.cos(a)) * 0.6, 0.15 * np.cos(a) - 0.25 * u])
        elif tipo == "alta":
            p = np.array([-0.55 * u, 0.0, 0.35 * u + 0.25 * u * u])
        elif tipo == "falce":
            p = np.array([-0.35 * np.sin(u * 2.2), 0.0, 0.45 * np.sin(u * 2.8) * 0.8])
        else:   # bassa (cane rilassato, gatto)
            p = np.array([-0.45 * u, 0.0, -0.8 * u + 0.35 * u * u])
        P.append(p)
    P = np.array(P); l = np.sum(np.linalg.norm(np.diff(P, axis=0), axis=1)); P = base + P * (L / l)
    # la coda non passa sotto terra: quando tocca si stende sul suolo all'indietro (animale sdraiato), stessa lunghezza
    # a terra la coda piega di lato lungo la coscia (come nei bovini e negli ovini sdraiati), con una curva morbida
    segl = np.linalg.norm(np.diff(P, axis=0), axis=1); Q = [P[0]]; a_terra = 0
    lato = 1 if rng.random() < 0.5 else -1; giro = lato * rng.uniform(0.5, 1.1); dprec = None
    for i in range(1, len(P)):
        d = P[i] - P[i - 1]
        if a_terra or Q[-1][2] + d[2] < R * 0.8 + segl[i - 1] * 0.6:
            a_terra += 1; g = np.array([-np.cos(giro), np.sin(giro), 0.0])
            w = min(1.0, a_terra / 3.0)                      # tre segmenti di raccordo fra la caduta e il tratto a terra
            d = (dprec / np.linalg.norm(dprec)) * (1 - w) + g * w if dprec is not None else g
            d = d / np.linalg.norm(d) * segl[i - 1]; giro += lato * 0.10
        q = Q[-1] + d; q[2] = max(q[2], R * 0.8); Q.append(q); dprec = d
    P = np.array(Q)
    raggi = R * (1 - punta * t ** 0.8)          # punta: quanto si assottiglia (bue 0,75; gatto poco, coda piena fino in fondo)
    raggi[-2:] *= [0.8, 0.45] if punta < 0.4 else [1, 1]   # coda piena: punta arrotondata
    V, F = _tubo(P, raggi, n=8)
    return V, F, np.r_[np.repeat(t, 8), 0, 1], P


def ciocche(radici, direzioni, lunghezze, larghezza, rng, gravita=0.8, arriccia=0.0, segmenti=7, spess=0.004, ondula=0.0):
    """Peli lunghi a ciocche (criniera, ciuffo, fiocco della coda, barba, frange): nastri affusolati che cadono.
    Ogni ciocca è un nastro con spessore (due facce). Ritorna V, F e la coordinata lungo la ciocca."""
    V, F, U = [], [], []
    for r0, d0, L in zip(radici, direzioni, lunghezze):
        d0 = np.asarray(d0, float); d0 /= np.linalg.norm(d0)
        lato = np.cross(d0, [0, 0, 1.0]);
        if np.linalg.norm(lato) < 1e-3: lato = np.array([1.0, 0, 0])
        lato /= np.linalg.norm(lato)
        p = np.asarray(r0, float).copy(); d = d0.copy(); pts = [p.copy()]
        ph = rng.uniform(0, 6.28)
        for k in range(segmenti):
            d = d + np.array([0, 0, -gravita]) * (1.0 / segmenti) * 2 + rng.normal(0, 0.08, 3)
            if arriccia: d = d + np.cross(d, [0, 0, 1.0]) * arriccia * np.sin(ph + k * 1.3)
            d /= np.linalg.norm(d); p = p + d * (L / segmenti); pts.append(p.copy())
        pts = np.array(pts); b = len(V)
        nrm = np.cross(np.gradient(pts, axis=0), lato); nrm /= np.linalg.norm(nrm, axis=1)[:, None] + 1e-9
        for k, q in enumerate(pts):
            u = k / segmenti; w = larghezza * (1 - 0.85 * u) * (0.7 + 0.6 * rng.random())
            wave = lato * ondula * np.sin(ph + u * 9) * larghezza
            for s_, o in ((-1, 0), (1, 0), (1, 1), (-1, 1)):
                V.append(q + lato * s_ * w * 0.5 + wave + nrm[k] * (o * spess * (1 - u)))
                U.append(u)
        for k in range(segmenti):
            i0 = b + k * 4; i1 = i0 + 4
            F += [[i0, i0 + 1, i1 + 1, i1], [i0 + 3, i1 + 3, i1 + 2, i0 + 2], [i0, i1, i1 + 3, i0 + 3], [i0 + 1, i0 + 2, i1 + 2, i1 + 1]]
    return np.array(V), F, np.array(U)


def occhio(centro, r, n=10):
    """Bulbo dell'occhio: sfera (la pupilla scura la mette il colore)."""
    V, F = [], []
    for i in range(n + 1):
        th = np.pi * i / n
        for j in range(2 * n):
            ph = np.pi * j / n; V.append(centro + r * np.array([np.sin(th) * np.cos(ph), np.sin(th) * np.sin(ph), np.cos(th)]))
    for i in range(n):
        for j in range(2 * n):
            a, b = i * 2 * n + j, i * 2 * n + (j + 1) % (2 * n)
            F.append([a, b, b + 2 * n, a + 2 * n])
    return np.array(V), F


def zoccolo(piede, avanti, tipo, zh, zl, w, n=14, k=7, su=(0, 0, 1)):
    """Zoccolo a sezioni impilate. tipo zoccolo (equini): ellisse con la punta inclinata in avanti;
    doppio_zoccolo (bovini, ovini, suini): due unghioni a D separati da una fessura. Ritorna V, F e l'altezza relativa."""
    su = np.asarray(su, float); su = su / np.linalg.norm(su)
    avanti = np.asarray(avanti, float); avanti = avanti - su * (avanti @ su)
    if np.linalg.norm(avanti) < 1e-6: avanti = np.cross(su, [0, 1.0, 0])
    avanti /= np.linalg.norm(avanti); lato = np.cross(su, avanti)
    pezzi = [(0.0, 1.0)] if tipo == "zoccolo" else [(-1.0, 0.5), (1.0, 0.5)]
    V, F, Z = [], [], []
    for off, sc in pezzi:
        b = len(V)
        for i in range(k):
            h = i / (k - 1); z = zh * h
            avanzo = (1 - h) * zl * (0.35 if tipo == "zoccolo" else 0.45)        # la punta sporge in basso
            ll, ww = zl * (0.55 + 0.45 * (1 - h)), w * (0.85 + 0.15 * (1 - h)) * sc
            c = piede + avanti * (avanzo * 0.5) + lato * off * w * 0.27 + su * z
            for j in range(n):
                t = 2 * np.pi * j / n; x, y = np.cos(t), np.sin(t)
                if tipo != "zoccolo":          # D: il lato verso la fessura è dritto
                    if y * off < 0: y = y * 0.25
                    x = x * (1.0 + 0.35 * max(x, 0))       # punta più lunga davanti
                V.append(c + avanti * (x * ll * 0.5) + lato * (y * ww * 0.5)); Z.append(h)
        for i in range(k - 1):
            for j in range(n):
                F.append([b + i * n + j, b + i * n + (j + 1) % n, b + (i + 1) * n + (j + 1) % n, b + (i + 1) * n + j])
        c0 = len(V); V.append(piede + lato * off * w * 0.27 + avanti * zl * 0.15); Z.append(0)
        c1 = len(V); V.append(piede + lato * off * w * 0.27 + su * zh); Z.append(1)
        for j in range(n):
            F.append([c0, b + (j + 1) % n, b + j]); F.append([c1, b + (k - 1) * n + j, b + (k - 1) * n + (j + 1) % n])
    return np.array(V), F, np.array(Z)
