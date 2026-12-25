# Utensili di bottega e da campo costruiti a parti, comuni ai pezzi del thread «attrezzi e lumi» (attrezzo di bottega,
# banco da lavoro, attrezzo agricolo). Si carica dentro la forma con exec dopo attrezzi_geo.py (stesso spazio dei nomi:
# pezzo, unisci, difetto, mondo, TIN, R…). Ogni utensile è costruito «coricato»: poggia sul piano z = 0 del suo sistema
# locale, lungo +X (il manico verso -X, la testa verso +X); la posa (posizione, giro, inclinazione) lo porta nel mondo.
# Fonti delle forme: Mary Rose 1545 (attrezzi del carpentiere di bordo), Mendelsche Hausbuch (Norimberga 1425-1600),
# P. Ottaway, Coppergate (York) ironwork; misure dalla scheda delle variabili (ricerca-reale/schede-variabili).
# Restituiscono {"parti": [...], "base": [parti che toccano l'appoggio], "lungo": m, "alto": m}.

FERRO_U = {"base": np.array([0.16, 0.155, 0.15]), "chiaro": np.array([0.5, 0.49, 0.47]), "patina": lin([0.42, 0.22, 0.1])}
U_RUGG = 0.0        # la forma ospite lo fissa dal segno «ruggine»
U_ACCIAIO = False   # filo d'acciaio saldato sul taglio (più chiaro, la linea di bollitura si vede)
U_MARCHIO = False   # marchio del fabbro impresso sulla guancia
U_MANICO = None     # colore dei manici (stesso legno per la bottega); None = legno del pezzo
U_FULIG = 0.0       # fuliggine e polvere di scaglia della forgia sull'attrezzo (0-1)

def ruota_z(a): return np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1.0]])
def ruota_x(a): return np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
def ruota_y(a): return np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])

def posa_u(pos, Rm):
    pos = np.asarray(pos, float); Rm = np.asarray(Rm, float)
    return lambda P: mondo(P @ Rm.T + pos)

def tinta_u(filo=None, faccia=None):
    """Ferro dell'utensile: scaglia nera di forgia, metallo nudo e chiaro dove lavora (filo del taglio, faccia del
    martello: maschere in coordinate locali), ruggine fine se l'attrezzo è vecchio o tenuto all'umido."""
    def f(P, N, c):
        if U_RUGG:   # ruggine: velo sui fianchi e sotto, dove la mano e il lavoro non strofinano, a grana di pori; mai a chiazze larghe
            m = (0.35 + 0.45 * smooth(0.3, -0.5, N[:, 2])) * (0.55 + 0.45 * smooth(0.1, 0.8, rumore(P, 80, 3, 1501)))
            c = mescola(c, m, FERRO_U["patina"], 0.75 * U_RUGG)
        if filo is not None:
            m = filo(P); c = mescola(c, m, FERRO_U["chiaro"] * (1.15 if U_ACCIAIO else 1.0), 0.85)
            if U_ACCIAIO: c = mescola(c, smooth(0.25, 0.3, m) * smooth(0.36, 0.31, m), FERRO_U["base"] * 0.6, 0.8)      # linea di bollitura
        if faccia is not None: c = mescola(c, faccia(P), FERRO_U["chiaro"], 0.8)
        c = mescola(c, smooth(0.6, 0.9, rumore(P, 140, 2, 1505)), FERRO_U["base"] * 0.7, 0.25)                       # grana della scaglia
        if U_FULIG: c = mescola(c, np.ones(len(P)), FERRO_U["base"] * 0.45, 0.45 * U_FULIG)                          # annerito dal fumo della forgia
        return c
    return f

def ferro_u(nome, bm, vox, posa, filo=None, faccia=None, locale=None):
    pezzo(nome, bm, vox, 2, smusso=0.0, spigoli=0.0012, materia="metallo", colore=FERRO_U["base"], extra=tinta_u(filo, faccia), posa=posa, locale=locale)

def manico_u(nome, P, r, posa, asse=0, locale_extra=None, sporco=True):
    """Manico di legno lungo la curva P (r può variare): sezione appena ovale, levigato e scurito dove si impugna."""
    def _loc(Q, N):
        Q = Q + N * (0.0006 * rumore(Q, 35, 3, 1511))[:, None]
        return locale_extra(Q, N) if locale_extra else Q
    P_ = np.asarray(P, float); x0, x1 = P_[:, 0].min(), P_[:, 0].max(); Lm = max(x1 - x0, 1e-3)
    def _tm(Q, N, c):
        if U_MANICO is not None: c = mescola(c, np.ones(len(Q)), U_MANICO, 0.6)
        if sporco:   # unto delle mani: dove si impugna (in fondo e, meno, sotto il ferro), con la grana fine del legno lisciato
            u = (Q[:, 0] - x0) / Lm; m = np.maximum(smooth(0.42, 0.12, u), 0.5 * smooth(0.62, 0.8, u) * smooth(0.95, 0.85, u))
            c = mescola(c, m * (0.75 + 0.25 * rumore(Q, 60, 2, 1513)), COL["sporco"], 0.45)
        if U_FULIG: c = mescola(c, np.ones(len(Q)), COL["sporco"] * 0.6, 0.4 * U_FULIG)
        return c
    bm = tubo(P, r, 12)
    for v in bm.verts: v.co.y *= 1.0
    pezzo(nome, bm, 0.0012, asse, smusso=0.0, spigoli=0.0, locale=_loc, extra=_tm, posa=posa)

def zeppa_u(nome, c, lx, ly, h, posa, ferro=False):
    """Zeppa che allarga il manico nell'occhio (legno o ferro): si vede in cima come un listello."""
    bm = prisma([(-lx / 2, -ly / 2), (lx / 2, -ly / 2), (lx / 2, ly / 2), (-lx / 2, ly / 2)], 0, h)
    for v in bm.verts: v.co.x += c[0]; v.co.y += c[1]; v.co.z += c[2]
    if ferro: ferro_u(nome, bm, 0.0006, posa)
    else: pezzo(nome, bm, 0.0007, 1, smusso=0.0, spigoli=0.0005, posa=posa, extra=lambda P, N, c_: c_ * 0.8)

def zeppa_testa(nome, xend, zc, ly, posa, ferro=False):
    """Zeppa vista sulla testa del manico, dove sbuca dall'occhio: una lista sottile piantata nel legno di testa,
    di traverso all'occhio (lungo y), che sporge un poco. Spesso è di legno; nei ferri da fabbro anche di ferro."""
    bm = prisma([(xend - 0.0028, -ly / 2), (xend + 0.0012, -ly / 2), (xend + 0.0012, ly / 2), (xend - 0.0028, ly / 2)], zc - 0.0016, zc + 0.0016)
    if ferro: ferro_u(nome, bm, 0.0005, posa)
    else: pezzo(nome, bm, 0.0005, 1, smusso=0.0, spigoli=0.0004, posa=posa, extra=lambda P, N, c_: c_ * 0.75)

def marchio_u(P, cx, cy, r=0.006):
    """Marchio del fabbro impresso a punzone: un piccolo segno a croce dentro un tondo (maschera)."""
    d = np.hypot(P[:, 0] - cx, P[:, 1] - cy)
    return np.clip(smooth(r, r * 0.8, d) * smooth(r * 0.55, r * 0.7, d) + smooth(0.0012, 0.0004, np.minimum(np.abs(P[:, 0] - cx), np.abs(P[:, 1] - cy))) * smooth(r * 0.6, r * 0.4, d), 0, 1)

# ---------------------------------------------------------------- martello e mazza
def u_martello(nome, pos, Rm, L=None, testa=None, mazza=False, g=None):
    """Martello da carpentiere o da fabbro (testa con la bocca tonda e la penna a cuneo) o mazza a due bocche.
    Coricato sul fianco: la testa poggia di piatto, il manico passa nell'occhio."""
    g = g or np.random.default_rng(1)
    th = testa or (R.misura("testa_martello_lunga") if not mazza else g.uniform(0.11, 0.15))
    s = 0.026 if not mazza else 0.05; L = L or (g.uniform(0.28, 0.34) if not mazza else g.uniform(0.6, 0.8))
    posa = posa_u(pos, Rm); xe = L - s * 0.5
    # testa vista dall'alto (x lungo il manico, y lungo la testa): bocca, guance rigonfie attorno all'occhio, penna
    a, b = -th * 0.45, th * 0.55
    if mazza: prof = [(xe - s / 2, -th / 2), (xe + s / 2, -th / 2), (xe + s * 0.6, 0), (xe + s / 2, th / 2), (xe - s / 2, th / 2), (xe - s * 0.6, 0)]
    else: prof = [(xe - s * 0.5, a), (xe + s * 0.5, a), (xe + s * 0.62, -0.002), (xe + s * 0.35, b * 0.6), (xe + s * 0.12, b), (xe - s * 0.12, b), (xe - s * 0.35, b * 0.6), (xe - s * 0.62, -0.002)]
    bm = prisma(prof, 0.0, s)
    def _lt(P, N):
        P = P + N * (0.0007 * rumore(P, 50, 3, 1521))[:, None]                           # colpi della forgia
        y = P[:, 1]
        if not mazza:   # la penna si assottiglia a cuneo in z
            k = np.clip((y - b * 0.3) / (b * 0.7), 0, 1); P[:, 2] = s / 2 + (P[:, 2] - s / 2) * (1 - 0.75 * k)
        # bocca ricalcata: l'orlo della bocca si apre un poco a fungo
        P[:, :1] += 0  # (x)
        fun = smooth(a + 0.004, a, y) if not mazza else np.maximum(smooth(a * 0 - th / 2 + 0.004, -th / 2, y), smooth(th / 2 - 0.004, th / 2, y))
        dx = P[:, 0] - xe; dz = P[:, 2] - s / 2
        P[:, 0] += dx * 0.12 * fun; P[:, 2] = s / 2 + dz * (1 + 0.12 * fun)
        return P
    fac = lambda P: smooth(a + 0.003, a - 0.001, P[:, 1]) if not mazza else np.maximum(smooth(-th / 2 + 0.003, -th / 2, P[:, 1]), smooth(th / 2 - 0.003, th / 2, P[:, 1]))
    ferro_u(f"{nome}_testa", bm, 0.0009, posa, faccia=fac, locale=_lt)
    r0 = 0.011 if not mazza else 0.016
    P = np.array([[x, 0.0, s / 2 + (r0 * 0.15) * math.sin(x / L * math.pi)] for x in np.linspace(0.0, xe + s * 0.5 + 0.004, 40)])
    rr = np.interp(P[:, 0], [0, L * 0.15, L * 0.7, xe - s * 0.6, xe + s], [r0 * 1.15, r0 * 1.05, r0 * 0.82, r0 * 0.95, r0 * 1.0])
    P[:, 2] = np.maximum(P[:, 2], rr - 0.0004)
    manico_u(f"{nome}_manico", P, rr, posa)
    unisci(f"{nome}_manico", f"{nome}_testa")
    zeppa_testa(f"{nome}_zeppa", xe + s * 0.5 + 0.004, s / 2, r0 * 1.7, posa, ferro=g.random() < 0.3)
    unisci(f"{nome}_zeppa", f"{nome}_manico")
    return {"parti": [f"{nome}_testa", f"{nome}_manico", f"{nome}_zeppa"], "base": [f"{nome}_testa", f"{nome}_manico"], "lungo": L, "alto": s}

# ---------------------------------------------------------------- asce
def u_ascia(nome, pos, Rm, squadro=False, L=None, g=None):
    """Ascia a barba (carpentiere) o ascia da squadro (lama larga, smussata da un lato solo, manico storto).
    Coricata sul fianco: la lama si assottiglia verso il filo, l'occhio è la parte più spessa."""
    g = g or np.random.default_rng(2)
    tl = R.misura("testa_ascia_lunga") if not squadro else g.uniform(0.2, 0.28)
    L = L or (g.uniform(0.5, 0.75) if not squadro else g.uniform(0.45, 0.6)); posa = posa_u(pos, Rm)
    e = 0.034                                                     # spessore all'occhio
    xe = L - 0.02
    # testa vista dall'alto: tallone (dietro l'occhio), occhio, collo stretto, barba che scende, filo curvo
    w_eye = 0.03; yt = -0.025
    if not squadro:
        filo_y = tl; barba = tl * 0.55
        prof = [(xe - w_eye / 2 - 0.004, yt), (xe + w_eye / 2 + 0.004, yt), (xe + w_eye / 2, 0.02), (xe + w_eye / 2 - 0.002, filo_y * 0.55)]
        prof += [(xe + w_eye / 2 + 0.012 * math.sin(t * math.pi) , filo_y * (0.55 + 0.45 * t)) for t in np.linspace(0, 1, 6)[1:]]
        prof += [(xe - w_eye / 2 - barba * (1 - math.cos(t * 1.4)) * 0.8, filo_y - 0.004 * math.sin(t * math.pi)) for t in np.linspace(0, 1, 7)[1:]]
        prof += [(xe - w_eye / 2 - barba * 0.55, filo_y * 0.72), (xe - w_eye / 2, filo_y * 0.5), (xe - w_eye / 2, 0.02)]
    else:
        filo_y = 0.17
        prof = [(xe - w_eye / 2 - 0.004, yt), (xe + w_eye / 2 + 0.004, yt), (xe + w_eye / 2, 0.025), (xe + w_eye / 2 + 0.01, 0.07)]
        prof += [(xe + w_eye / 2 + 0.02 + 0.03 * t, 0.07 + (filo_y - 0.07) * t ** 0.7) for t in np.linspace(0, 1, 5)[1:]]
        prof += [(xe + w_eye / 2 + 0.05 - tl * t, filo_y + 0.008 * math.sin(t * math.pi)) for t in np.linspace(0, 1, 8)[1:]]
        prof += [(xe + w_eye / 2 + 0.05 - tl, filo_y - 0.03), (xe - w_eye / 2 - 0.03, 0.075), (xe - w_eye / 2, 0.03)]
    bm = prisma(prof, 0.0, e)
    def _la(P, N):
        y = P[:, 1]; k = np.clip((y - 0.02) / (filo_y - 0.02), 0, 1)
        sp = e * (1 - 0.88 * k ** 0.7)                             # dall'occhio al filo
        zc = e / 2 if not squadro else e - sp / 2                    # da squadro: faccia piatta da un lato
        P[:, 2] = zc + (P[:, 2] - e / 2) * (sp / e)
        P = P + N * (0.0005 * rumore(P, 45, 3, 1531) * (1 - k))[:, None]
        return P
    filo = lambda P: smooth(filo_y - 0.016, filo_y - 0.004, P[:, 1])
    ferro_u(f"{nome}_testa", bm, 0.0009, posa, filo=filo, locale=_la)
    # manico: curva a «S» leggera (da squadro: storto di lato per non sbucciarsi le nocche)
    P = np.array([[x, (0.01 * math.sin(x / L * math.pi * 1.2) if not squadro else 0.04 * (1 - x / L) ** 2), 0.0] for x in np.linspace(0.0, xe + w_eye / 2 + 0.006, 50)])
    rr = np.interp(P[:, 0], [0, L * 0.1, L * 0.6, xe - 0.03, xe + w_eye], [0.016, 0.014, 0.012, 0.014, 0.0135])
    P[:, 2] = e / 2
    manico_u(f"{nome}_manico", P, rr, posa)
    unisci(f"{nome}_manico", f"{nome}_testa")
    zeppa_testa(f"{nome}_zeppa", xe + w_eye / 2 + 0.006, e / 2, 0.0135 * 1.7, posa, ferro=g.random() < 0.3)
    unisci(f"{nome}_zeppa", f"{nome}_manico")
    return {"parti": [f"{nome}_testa", f"{nome}_manico", f"{nome}_zeppa"], "base": [f"{nome}_testa", f"{nome}_manico"], "lungo": L, "alto": e}

# ---------------------------------------------------------------- tenaglie
def u_tenaglie(nome, pos, Rm, g=None, aperte=0.12):
    """Tenaglie da fabbro: due bracci di ferro piatto incrociati sul perno, ganasce ricurve, bracci un po' aperti."""
    g = g or np.random.default_rng(3); L = g.uniform(0.38, 0.5); posa = posa_u(pos, Rm); t = 0.009
    parti = []; xp = L * 0.8                      # i bracci ruotano sul perno: manici aperti, ganasce chiuse
    for s in (-1, 1):
        a = s * aperte / 2; Ra = ruota_z(a)
        pts = [[0.0, 0.0, 0.0], [L * 0.5, s * 0.004, 0.0], [L * 0.8, 0.0, 0.0], [L * 0.86, -s * 0.012, 0.0], [L * 0.94, -s * 0.022, 0.0], [L, -s * 0.012, 0.0], [L * 1.01, s * 0.002, 0.0]]
        P = liscia((np.array(pts) - [xp, 0, 0]) @ Ra.T + [xp, 0, 0], 0.004); P[:, 2] = t / 2 + (t if s > 0 else 0.0) * 0.98
        larg = np.interp(np.linspace(0, 1, len(P)), [0, 0.7, 0.8, 0.9, 1], [0.014, 0.016, 0.024, 0.018, 0.01])
        bm = piatto(P, 0.016, t, su=(0, 0, 1)) if False else piatto(P, 0.016, t, su=(0, 1, 0))
        nm = f"{nome}_braccio_{'a' if s > 0 else 'b'}"
        ferro_u(nm, bm, 0.0009, posa, faccia=lambda Q: smooth(L * 0.93, L, Q[:, 0]) * 0.6)
        parti.append(nm)
    bm = girato([(0.0, 0.0065), (0.0018, 0.0068), (2 * t + 0.0005, 0.0068), (2 * t + 0.0025, 0.0062), (2 * t + 0.0025, 1e-6)], 18)
    for v in bm.verts: v.co.x += xp; v.co.y += 0.0
    ferro_u(f"{nome}_perno", bm, 0.0006, posa)
    unisci(parti[1], parti[0]); unisci(f"{nome}_perno", *parti)
    return {"parti": parti + [f"{nome}_perno"], "base": [f"{nome}_braccio_b"], "lungo": L, "alto": 2 * t}     # il braccio di sotto poggia

# ---------------------------------------------------------------- incudine e ceppo
def u_incudine(nome, pos, Rm, forma="a_blocco", ceppo="tronco", g=None):
    """Incudine di ferro su un ceppo (tronco cerchiato o telaio di legno): a blocco, con un corno o a due corni.
    La faccia è lucida e segnata, gli spigoli consumati; il ceppo ha la corteccia e due cerchi di ferro."""
    g = g or np.random.default_rng(4); posa = posa_u(pos, Rm)
    # «incudine_alta» della scheda (0,3-0,45 m, stima) è l'incudine col suo zoccolo; il corpo di ferro ne fa circa 6/10.
    # La faccia sta all'altezza del polso del fabbro in piedi (~0,75 m da terra): il ceppo prende il resto.
    hi = R.misura("incudine_alta") * g.uniform(0.5, 0.65); Ht = g.uniform(0.7, 0.8); hc = Ht - hi
    parti = []
    if ceppo == "tronco":
        rc = g.uniform(0.17, 0.22)
        prof = [(0.0, rc * 1.04), (0.01, rc * 1.06), (hc * 0.5, rc), (hc - 0.01, rc * 0.98), (hc, rc * 0.96), (hc, 1e-6)]
        def _tc(P, N, c):
            r = np.hypot(P[:, 0], P[:, 1])
            c = mescola(c, smooth(0.6, 0.0, N[:, 2]) * smooth(rc * 0.9, rc * 0.97, r), TIN["corteccia_quercia"], 0.9)
            c = mescola(c, smooth(0.7, 0.95, N[:, 2]) * (0.5 + 0.5 * np.sin(r * 2 * math.pi / 0.006)), TIN["durame_quercia"], 0.35)   # anelli sulla testa
            return mescola(c, smooth(0.0, 0.08, P[:, 2]) * 0 + smooth(0.12, 0.0, P[:, 2]), COL["sporco"], 0.5)
        def _lc(P, N):   # corteccia a solchi verticali sul fianco, testa segata con due spacchi radiali
            r = np.hypot(P[:, 0], P[:, 1]); th = np.arctan2(P[:, 1], P[:, 0]); fi = smooth(rc * 0.85, rc * 0.97, r) * smooth(0.6, 0.2, np.abs(N[:, 2]))
            w = th * 23 + 1.6 * rumore(P * [1, 1, 0.15], 6, 3, 1541) + 0.8 * rumore(P, 25, 2, 1542)
            P = P - N * (0.006 * fi * smooth(0.55, 0.95, np.abs(np.sin(w))))[:, None]
            top = smooth(0.6, 0.95, N[:, 2]) * smooth(hc - 0.02, hc - 0.002, P[:, 2])
            for a0 in (0.4, 2.9):
                d = np.abs(np.sin(th - a0)) * r
                P[:, 2] -= 0.012 * top * smooth(0.0035, 0.0, d) * smooth(rc * 0.25, rc * 0.9, r) * (np.cos(th - a0) > 0)
            return P
        pezzo(f"{nome}_ceppo", girato(profilo_fitto_u(prof[:-1], 16) + [prof[-1]], 64), 0.003, 2, smusso=0.0, spigoli=0.0, extra=_tc, posa=posa, locale=_lc)
        for j, zz in enumerate((hc * 0.18, hc * 0.82)):
            ferro_u(f"{nome}_cerchio_{j + 1}", anello_toro(float(np.interp(zz, [p[0] for p in prof[:-1]], [p[1] for p in prof[:-1]])) + 0.002, 0.004, (0, 0, zz), "z", 80, 6), 0.0009, posa)
            unisci(f"{nome}_cerchio_{j + 1}", f"{nome}_ceppo"); parti.append(f"{nome}_cerchio_{j + 1}")
        base = [f"{nome}_ceppo"]; parti.insert(0, f"{nome}_ceppo")
    else:
        w = 0.32
        pezzo(f"{nome}_ceppo", prisma([(-w / 2, -w / 2), (w / 2, -w / 2), (w / 2, w / 2), (-w / 2, w / 2)], hc - 0.08, hc), 0.004, 0, smusso=0.006, spigoli=0.004, posa=posa)
        base = []
        for k, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
            P = fitto(np.array([[sx * w * 0.42, sy * w * 0.42, hc - 0.04], [sx * w * 0.55, sy * w * 0.55, 0.0]]), 0.01)
            pezzo(f"{nome}_gamba_{k + 1}", tubo(P, 0.03, 10), 0.003, 2, smusso=0.0, spigoli=0.0, posa=posa,          # tondello sbozzato a coltello: faccette lunghe
                  locale=lambda Q, N: Q - N * (0.0025 * np.abs(np.sin(np.arctan2(Q[:, 1] - Q[:, 1].mean(), Q[:, 0] - Q[:, 0].mean()) * 4 + 0.6 * rumore(Q * [1, 1, 0.2], 8, 2, 1546))))[:, None])
            unisci(f"{nome}_gamba_{k + 1}", f"{nome}_ceppo"); base.append(f"{nome}_gamba_{k + 1}"); parti.append(f"{nome}_gamba_{k + 1}")
        parti.insert(0, f"{nome}_ceppo")
    # incudine: corpo a vita stretta, faccia rettangolare, corni conici
    lx, ly = g.uniform(0.2, 0.28), g.uniform(0.1, 0.13)
    sez = lambda t: (lx * (0.62 + 0.38 * t ** 2 if t > 0.3 else 0.75 - 0.4 * t), ly * (0.7 + 0.3 * t ** 2 if t > 0.3 else 0.9 - 0.6 * t))
    an = []
    bm = bmesh.new()
    for t in np.linspace(0, 1, 12):
        a_, b_ = sez(t); z = hc + hi * t
        cont = [(-a_ / 2, -b_ / 2), (a_ / 2, -b_ / 2), (a_ / 2, b_ / 2), (-a_ / 2, b_ / 2)]
        cc = np.array([(x, y, z) for x, y in cont + cont[:1]]); Ls = np.r_[0, np.cumsum(np.linalg.norm(np.diff(cc, axis=0), axis=1))]
        s_ = np.linspace(0, Ls[-1], 49)[:-1]; cont = np.c_[[np.interp(s_, Ls, cc[:, i]) for i in range(3)]].T     # stesso numero di punti a ogni livello
        an.append([bm.verts.new(tuple(p)) for p in cont])
    m = len(an[0])
    for A_, B_ in zip(an, an[1:]):
        for i in range(m): bm.faces.new((A_[i], A_[(i + 1) % m], B_[(i + 1) % m], B_[i]))
    bm.faces.new(an[0][::-1]); bm.faces.new(an[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ferro_u(f"{nome}_corpo", bm, 0.0015, posa, faccia=lambda P: smooth(hc + hi - 0.005, hc + hi - 0.001, P[:, 2]),
            locale=lambda P, N: P + N * (0.0009 * rumore(P, 30, 3, 1543))[:, None])
    unisci(f"{nome}_corpo", f"{nome}_ceppo"); parti.append(f"{nome}_corpo")
    corni = {"a_blocco": [], "con_un_corno": [1], "a_due_corni": [1, -1]}[forma]
    for s in corni:
        Lc = (0.16 if s > 0 else 0.1) * g.uniform(0.85, 1.15); zt = hc + hi
        prof = [(0.0, ly * 0.42), (Lc * 0.4, ly * 0.3), (Lc * 0.8, ly * 0.14), (Lc, 0.006), (Lc + 0.004, 1e-6)]
        bm = girato(profilo_fitto_u(prof[:-1], 14) + [prof[-1]], 20)
        Rr = ruota_y(math.pi / 2 if s > 0 else -math.pi / 2)
        for v in bm.verts:
            p = Rr @ np.array(v.co); p[2] *= 0.85; v.co = tuple(p + [s * lx * 0.46, 0.0, zt - ly * 0.36])
        ferro_u(f"{nome}_corno_{'a' if s > 0 else 'b'}", bm, 0.0012, posa, faccia=lambda P: smooth(0.5, 0.9, rumore(P, 4, 2, 1545)) * 0.0)
        unisci(f"{nome}_corno_{'a' if s > 0 else 'b'}", f"{nome}_corpo"); parti.append(f"{nome}_corno_{'a' if s > 0 else 'b'}")
    return {"parti": parti, "base": base, "lungo": 0.45, "alto": Ht}

def N_dummy(P): return np.ones(len(P))

def profilo_fitto_u(curva, n=20):
    P = np.asarray(curva, float); Ls = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    s = np.linspace(0, Ls[-1], n); return list(zip(np.interp(s, Ls, P[:, 0]), np.interp(s, Ls, P[:, 1])))

# ---------------------------------------------------------------- mola
def u_mola(nome, pos, Rm, supporto="telaio_con_manovella", g=None):
    """Mola di arenaria su un asse di ferro con la manovella: telaio di legno a quattro gambe, oppure a pedale
    (pedana e biella), oppure sopra una vaschetta d'acqua di doghe in cui la pietra pesca."""
    g = g or np.random.default_rng(5); posa = posa_u(pos, Rm)
    D = R.misura("mola_diametro"); Rw = D / 2; sw = g.uniform(0.07, 0.12); za = Rw + (0.32 if supporto != "vasca_d_acqua" else 0.22)
    parti = []; base = []
    # la pietra: disco con il foro quadro, consumato più al centro della fascia, segni di cote
    prof = [(-sw / 2, 0.03), (-sw / 2, Rw * 0.97), (-sw / 2 + 0.006, Rw), (sw / 2 - 0.006, Rw * (1 - 0.01)), (sw / 2, Rw * 0.97), (sw / 2, 0.03)]
    bm = girato(profilo_fitto_u(prof, 22), 96)
    for v in bm.verts:
        x, y, z = v.co; v.co = (z, y, x)                         # asse lungo X
        v.co.z += za
    pt = lin([0.62, 0.55, 0.45])
    def _tm(P, N, c):
        c = mescola(c, smooth(0.3, 0.9, rumore(P, 20, 3, 1551)), pt * 0.75, 0.4)
        c = mescola(c, (np.sin(np.hypot(P[:, 1], P[:, 2] - za) * 900) > 0.6) * 0.5, pt * 0.85, 0.4)          # righe di cote
        return mescola(c, smooth(za - Rw * 0.5, za - Rw, P[:, 2]), TIN["fango"], 0.4 if supporto == "vasca_d_acqua" else 0.15)
    pezzo(f"{nome}_pietra", bm, 0.0035, 0, smusso=0.0, spigoli=0.0, materia="oggetto", colore=pt, extra=_tm, posa=posa,
          locale=lambda P, N: P + N * (0.0006 * rumore(P, 70, 3, 1553))[:, None])        # arenaria: grana fine, facce piane (niente onde)
    parti.append(f"{nome}_pietra")
    La = sw + 0.5
    P = np.r_[fitto(np.array([[-La / 2, 0, za], [La / 2, 0, za]]), 0.005)]
    ferro_u(f"{nome}_asse", tubo(P, 0.011, 8), 0.0009, posa); unisci(f"{nome}_asse", f"{nome}_pietra"); parti.append(f"{nome}_asse")
    # manovella a gomito con la manopola di legno
    Q = np.array([[La / 2 - 0.005, 0, za], [La / 2 + 0.02, 0, za], [La / 2 + 0.028, 0, za - 0.02], [La / 2 + 0.028, 0, za - 0.16], [La / 2 + 0.03, 0, za - 0.175]])
    ferro_u(f"{nome}_manovella", piatto(liscia(Q, 0.004), 0.02, 0.008, su=(0, 1, 0)), 0.0009, posa); unisci(f"{nome}_manovella", f"{nome}_asse"); parti.append(f"{nome}_manovella")
    manico_u(f"{nome}_manopola", fitto(np.array([[La / 2 + 0.034, 0, za - 0.17], [La / 2 + 0.15, 0, za - 0.17]]), 0.006), 0.014, posa)
    unisci(f"{nome}_manopola", f"{nome}_manovella"); parti.append(f"{nome}_manopola")
    # telaio: due fiancate a cavalletto con il cuscinetto, legate da due traverse
    for s in (-1, 1):
        x = s * (sw / 2 + 0.09)
        for d in (-1, 1):
            Pg = fitto(np.array([[x, d * 0.3, 0.0], [x, d * 0.03, za - 0.02]]), 0.01)
            pezzo(f"{nome}_gamba_{'sx' if s > 0 else 'dx'}{'d' if d > 0 else 'f'}", piatto(Pg, 0.07, 0.05, su=(1, 0, 0)), 0.004, 2, smusso=0.004, spigoli=0.003, posa=posa)
            base.append(f"{nome}_gamba_{'sx' if s > 0 else 'dx'}{'d' if d > 0 else 'f'}")
        pezzo(f"{nome}_cuscinetto_{'sx' if s > 0 else 'dx'}", prisma([(x - 0.035, -0.06), (x + 0.035, -0.06), (x + 0.035, 0.06), (x - 0.035, 0.06)], za - 0.05, za - 0.008), 0.004, 0, smusso=0.004, spigoli=0.003, posa=posa,
              extra=lambda P, N, c: mescola(c, smooth(0.03, 0.0, np.abs(P[:, 1])), TIN["grasso"] * 0.5, 0.7))           # sego sul cuscinetto
        unisci(f"{nome}_cuscinetto_{'sx' if s > 0 else 'dx'}", f"{nome}_gamba_{'sx' if s > 0 else 'dx'}d", f"{nome}_gamba_{'sx' if s > 0 else 'dx'}f")
        unisci(f"{nome}_asse", f"{nome}_cuscinetto_{'sx' if s > 0 else 'dx'}")
    for k, zz in enumerate((0.12,)):
        for d in (-1, 1):
            yy = d * (0.3 - (0.27 * zz / (za - 0.02)))
            pezzo(f"{nome}_traversa_{'d' if d > 0 else 'f'}", prisma([(-sw / 2 - 0.12, yy - 0.025), (sw / 2 + 0.12, yy - 0.025), (sw / 2 + 0.12, yy + 0.025), (-sw / 2 - 0.12, yy + 0.025)], zz, zz + 0.05), 0.004, 0, smusso=0.004, spigoli=0.003, posa=posa)
            unisci(f"{nome}_traversa_{'d' if d > 0 else 'f'}", f"{nome}_gamba_sx{'d' if d > 0 else 'f'}", f"{nome}_gamba_dx{'d' if d > 0 else 'f'}")
    if supporto == "a_pedale":
        # pedana lunga incernierata dietro su un ceppetto, la punta davanti sale e scende con la biella che prende la manopola
        xb = La / 2 + 0.08; y0, y1 = 0.27, -0.47; zl = lambda y: 0.04 + (y0 - y) / (y0 - y1) * 0.05
        pezzo(f"{nome}_fulcro", prisma([(xb - 0.06, y0 - 0.06), (xb + 0.06, y0 - 0.06), (xb + 0.06, y0 + 0.02), (xb - 0.06, y0 + 0.02)], 0.0, 0.042), 0.004, 0, smusso=0.004, spigoli=0.003, posa=posa)
        bm = prisma([(xb - 0.045, y1), (xb + 0.045, y1), (xb + 0.045, y0), (xb - 0.045, y0)], 0.0, 0.026)
        for v in bm.verts: v.co.z += zl(v.co.y) - 0.002
        pezzo(f"{nome}_pedale", bm, 0.004, 1, smusso=0.004, spigoli=0.003, posa=posa,
              extra=lambda P, N, c: mescola(c, smooth(0.5, 0.9, N[:, 2]) * smooth(-0.1, -0.35, P[:, 1]) * smooth(0.6, 0.2, np.abs(rumore(P, 9, 2, 1601))), TIN["sporco_al_piede"], 0.5))   # consumato e sporco dove poggia la scarpa
        base.append(f"{nome}_fulcro"); unisci(f"{nome}_pedale", f"{nome}_fulcro")
        yb = y1 + 0.04
        ferro_u(f"{nome}_biella", tubo(fitto(np.array([[xb, -0.0, za - 0.17], [xb, yb, zl(yb) + 0.02]]), 0.005), 0.005, 8), 0.0008, posa)
        unisci(f"{nome}_biella", f"{nome}_manopola", f"{nome}_pedale"); parti += [f"{nome}_fulcro", f"{nome}_pedale", f"{nome}_biella"]
    if supporto == "vasca_d_acqua":
        rv = 0.0; hv = za - Rw + 0.07
        bm = prisma([(-sw / 2 - 0.05, -Rw * 0.75), (sw / 2 + 0.05, -Rw * 0.75), (sw / 2 + 0.05, Rw * 0.75), (-sw / 2 - 0.05, Rw * 0.75)], 0.0, hv)
        pezzo(f"{nome}_vasca", bm, 0.004, 1, smusso=0.004, spigoli=0.003, posa=posa,
              extra=lambda P, N, c: mescola(c, smooth(hv - 0.02, hv, P[:, 2]) * smooth(0.5, 0.9, N[:, 2]), TIN["acqua_fonda"], 0.9))
        base.append(f"{nome}_vasca"); parti.append(f"{nome}_vasca"); unisci(f"{nome}_pietra", f"{nome}_vasca")
    return {"parti": parti + base, "base": base, "lungo": 0.8, "alto": za + Rw}

# ---------------------------------------------------------------- pialla
def u_pialla(nome, pos, Rm, g=None):
    """Pialla di legno: cassa con la bocca, ferro inclinato tenuto dal cuneo, corno davanti (Mary Rose); suola
    consumata e lucida, spigoli smussati."""
    g = g or np.random.default_rng(6); posa = posa_u(pos, Rm)
    L = g.uniform(0.22, 0.3); w = g.uniform(0.055, 0.07); h = g.uniform(0.055, 0.07)
    xm = L * 0.42
    bm = prisma([(0, -w / 2), (L, -w / 2), (L, w / 2), (0, w / 2)], 0.0, h)
    def _lp(P, N):
        x, z = P[:, 0], P[:, 2]
        top = smooth(h * 0.5, h, z)
        P[:, 2] -= top * (0.012 * smooth(xm + 0.03, L, x) + 0.008 * smooth(xm - 0.03, 0, x))     # dorso che scende alle teste
        # la bocca: incavo davanti al ferro
        m = np.exp(-((x - xm) / 0.012) ** 2) * smooth(h * 0.6, h, z) * smooth(w * 0.42, w * 0.3, np.abs(P[:, 1]))
        P[:, 2] -= m * h * 0.55
        return P + N * (0.0005 * rumore(P, 40, 3, 1561))[:, None]
    def _tp(P, N, c):
        c = mescola(c, smooth(0.004, 0.0, P[:, 2]) * smooth(-0.5, -0.9, N[:, 2]), COL["chiaro"], 0.6)              # suola lucida
        return mescola(c, smooth(0.3, 0.9, rumore(P, 6, 2, 1563)) * 0.6, COL["sporco"], 0.4)
    pezzo(f"{nome}_cassa", bm, 0.0018, 0, smusso=0.004, spigoli=0.003, locale=_lp, extra=_tp, posa=posa)
    # ferro (lama) inclinato a 45°, sporge appena sotto la suola e sopra la cassa
    a = math.radians(45); d = np.array([-math.cos(a), 0, math.sin(a)])
    p0 = np.array([xm + 0.004, 0, -0.0006]); p1 = p0 + d * (h * 1.5)
    ferro_u(f"{nome}_ferro", piatto(fitto(np.array([p0, p1]), 0.004), w * 0.7, 0.004, su=(0, 1, 0)), 0.0007, posa,
            faccia=lambda P: smooth(0.006, 0.0, P[:, 2]))
    unisci(f"{nome}_ferro", f"{nome}_cassa")
    q0 = p0 + d * h * 0.55 + np.array([-0.006, 0, 0]); q1 = q0 + d * h * 0.75 + np.array([-0.004, 0, 0])
    pezzo(f"{nome}_cuneo", piatto(fitto(np.array([q0, q1]), 0.004), w * 0.55, 0.011, su=(0, 1, 0)), 0.0012, 2, smusso=0.0, spigoli=0.0015, posa=posa,
          extra=lambda P, N, c: c * 0.85)
    unisci(f"{nome}_cuneo", f"{nome}_ferro")
    # corno davanti (impugnatura a pomo)
    Pc = liscia([[L * 0.82, 0, h - 0.014], [L * 0.86, 0, h + 0.02], [L * 0.9, 0, h + 0.035], [L * 0.94, 0, h + 0.03]], 0.003)
    pezzo(f"{nome}_corno", tubo(Pc, np.linspace(0.012, 0.009, len(Pc)), 12), 0.0012, 2, smusso=0.0, spigoli=0.0, posa=posa)
    unisci(f"{nome}_corno", f"{nome}_cassa")
    return {"parti": [f"{nome}_cassa", f"{nome}_ferro", f"{nome}_cuneo", f"{nome}_corno"], "base": [f"{nome}_cassa"], "lungo": L, "alto": h + 0.04}

# ---------------------------------------------------------------- sega a telaio
def u_sega(nome, pos, Rm, g=None):
    """Sega a telaio: due bracci (guance) con la traversa in mezzo, la lama coi denti in basso, la corda ritorta in
    alto con il nottolino che la tende. Coricata sul fianco."""
    g = g or np.random.default_rng(7); posa = posa_u(pos, Rm)
    L = g.uniform(0.55, 0.75); H = g.uniform(0.3, 0.4); t = 0.022
    parti = []
    for s in (-1, 1):
        x = s * L / 2
        P = liscia([[x - s * 0.01, 0.0, t / 2], [x, H * 0.5, t / 2], [x + s * 0.012, H, t / 2]], 0.004)
        pezzo(f"{nome}_braccio_{'a' if s > 0 else 'b'}", piatto(P, 0.034, t, su=(1, 0, 0)), 0.0016, 1, smusso=0.0, spigoli=0.002, posa=posa); parti.append(f"{nome}_braccio_{'a' if s > 0 else 'b'}")
    pezzo(f"{nome}_traversa", prisma([(-L / 2 + 0.012, H * 0.47), (L / 2 - 0.012, H * 0.47), (L / 2 - 0.012, H * 0.53), (-L / 2 + 0.012, H * 0.53)], 0.0, t * 0.85), 0.0016, 0, smusso=0.002, spigoli=0.002, posa=posa)
    unisci(f"{nome}_traversa", *parti)
    # lama: lamiera sottile coi denti, tesa fra i bracci in basso
    yl = 0.03; hl = 0.03; n = int(L / 0.006)
    xs = np.linspace(-L / 2 - 0.005, L / 2 + 0.005, n * 2 + 1)
    cont = [(x, yl - hl / 2 - (0.004 if i % 2 == 0 else 0.0)) for i, x in enumerate(xs)] + [(L / 2 + 0.005, yl + hl / 2), (-L / 2 - 0.005, yl + hl / 2)]
    bm = prisma(cont, t / 2 - 0.0006, t / 2 + 0.0006)
    ferro_u(f"{nome}_lama", bm, 0.0005, posa, filo=lambda P: smooth(yl - hl / 2 + 0.002, yl - hl / 2 - 0.002, P[:, 1]))
    unisci(f"{nome}_lama", *parti)
    # corda ritorta a più giri in alto, nottolino infilato in mezzo
    for k in range(3):
        P = np.array([[x, H - 0.012 + 0.003 * math.sin(x * 40 + k * 2.1), t / 2 + 0.003 * math.cos(x * 40 + k * 2.1)] for x in np.linspace(-L / 2 - 0.004, L / 2 + 0.004, 70)])
        pezzo(f"{nome}_corda_{k + 1}", tubo(P, 0.0025, 6), 0.0008, 0, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["corda"], posa=posa)
        unisci(f"{nome}_corda_{k + 1}", *parti); parti.append(f"{nome}_corda_{k + 1}")
    Pn = fitto(np.array([[-0.004, H - 0.008, t / 2], [0.004, H * 0.53 - 0.004, t / 2]]), 0.004)          # il nottolino entra nella traversa
    pezzo(f"{nome}_nottolino", tubo(Pn, 0.006, 8), 0.001, 1, smusso=0.0, spigoli=0.0, posa=posa)
    unisci(f"{nome}_nottolino", f"{nome}_corda_1", f"{nome}_traversa")
    return {"parti": parti + [f"{nome}_traversa", f"{nome}_lama", f"{nome}_nottolino"], "base": parti[:2], "lungo": L, "alto": t}

# ---------------------------------------------------------------- scalpello, trivella, coltello, lesina, forbici
def u_scalpello(nome, pos, Rm, g=None):
    """Scalpello a cannone: ferro che finisce in un cannone conico in cui entra il manico; il manico ha la testa
    sfibrata dai colpi del mazzuolo."""
    g = g or np.random.default_rng(8); posa = posa_u(pos, Rm)
    Lb = R.misura("scalpello_lungo"); Lm = g.uniform(0.1, 0.14); w = g.uniform(0.012, 0.03); r = 0.013
    # manico (x da 0 a Lm), cannone (Lm-0.01 .. Lm+0.035), lama fino a Lm+0.035+Lb
    P = fitto(np.array([[0.0, 0, r], [Lm, 0, r]]), 0.004)
    rr = np.interp(P[:, 0], [0, 0.01, Lm * 0.7, Lm], [r * 1.1, r * 1.05, r, r * 0.85])
    manico_u(f"{nome}_manico", P, rr, posa, locale_extra=lambda Q, N: Q + np.c_[np.maximum(0.0025 - Q[:, 0], 0) * 0, np.zeros(len(Q)), np.zeros(len(Q))] + N * (0.0012 * smooth(0.006, 0.0, Q[:, 0]) * rumore(Q, 120, 2, 1571))[:, None])
    prof = [(Lm - 0.012, r * 0.95), (Lm + 0.02, r * 0.7), (Lm + 0.035, r * 0.45), (Lm + 0.04, 1e-6)]
    bm = girato(profilo_fitto_u(prof[:-1], 10) + [prof[-1]], 16)
    for v in bm.verts: x, y, z = v.co; v.co = (z, y, x + r)
    ferro_u(f"{nome}_cannone", bm, 0.0008, posa)
    x0 = Lm + 0.035; x1 = x0 + Lb
    cont = [(x0, -0.004), (x1 - 0.01, -w / 2), (x1, -w / 2), (x1, w / 2), (x1 - 0.01, w / 2), (x0, 0.004)]
    bm = prisma(cont, r - 0.004, r + 0.004)
    ferro_u(f"{nome}_lama", bm, 0.0007, posa, filo=lambda Q: smooth(x1 - 0.012, x1 - 0.002, Q[:, 0]),
            locale=lambda Q, N: np.c_[Q[:, 0], Q[:, 1], r + (Q[:, 2] - r) * (1 - 0.8 * smooth(x1 - 0.03, x1, Q[:, 0]))])
    unisci(f"{nome}_cannone", f"{nome}_manico"); unisci(f"{nome}_lama", f"{nome}_cannone")
    return {"parti": [f"{nome}_manico", f"{nome}_cannone", f"{nome}_lama"], "base": [f"{nome}_manico"], "lungo": x1, "alto": 2 * r}

def u_trivella(nome, pos, Rm, g=None):
    """Trivella a succhiello: gruccia di legno a T, gambo di ferro con la punta a cucchiaio (sgorbia ritorta in punta)."""
    g = g or np.random.default_rng(9); posa = posa_u(pos, Rm)
    Lt = R.misura("trivella_lunga") + 0.2; Lg = g.uniform(0.25, 0.4); r = 0.016
    P = fitto(np.array([[0.0, -Lg / 2, r], [0.0, Lg / 2, r]]), 0.005)
    manico_u(f"{nome}_gruccia", P, np.interp(P[:, 1], [-Lg / 2, 0, Lg / 2], [r * 0.85, r * 1.15, r * 0.85]), posa, asse=1)
    P = fitto(np.array([[-0.004, 0, r], [Lt, 0, r]]), 0.004)
    rr = np.interp(P[:, 0], [0, 0.03, Lt - 0.07, Lt - 0.06, Lt], [0.007, 0.006, 0.006, 0.008, 0.002])
    def _cu(Q, N):    # cucchiaio: la punta incavata da un lato
        m = smooth(Lt - 0.065, Lt - 0.04, Q[:, 0]) * smooth(0.0, 0.006, Q[:, 2] - r)
        return Q - np.c_[np.zeros(len(Q)), np.zeros(len(Q)), m * 0.004]
    ferro_u(f"{nome}_gambo", tubo(P, rr, 10), 0.0007, posa, filo=lambda Q: smooth(Lt - 0.03, Lt, Q[:, 0]), locale=_cu)
    unisci(f"{nome}_gambo", f"{nome}_gruccia")
    return {"parti": [f"{nome}_gruccia", f"{nome}_gambo"], "base": [f"{nome}_gruccia", f"{nome}_gambo"], "lungo": Lt, "alto": 2 * r}

def u_coltello(nome, pos, Rm, g=None, mannaia=False):
    """Coltello da lavoro (lama a dorso dritto e filo che risale in punta, codolo piatto fra due guancette di legno
    fermate da tre ribattini) o mannaia da macellaio."""
    g = g or np.random.default_rng(10); posa = posa_u(pos, Rm)
    Lm = g.uniform(0.1, 0.13); Ll = g.uniform(0.13, 0.2) if not mannaia else g.uniform(0.2, 0.26); hl = 0.025 if not mannaia else g.uniform(0.09, 0.12); t = 0.003 if not mannaia else 0.006
    hm = 0.022 if not mannaia else 0.03
    # manico: due guancette
    pezzo(f"{nome}_manico", prisma([(0.0, -hm / 2), (Lm, -hm / 2 * 0.9), (Lm, hm / 2 * 0.9), (0.0, hm / 2), (-0.006, 0.0)], 0.0, 0.016), 0.0012, 0, smusso=0.003, spigoli=0.002, posa=posa,
          extra=lambda P, N, c: mescola(c, smooth(0.3, 0.9, rumore(P, 8, 2, 1581)) * 0.7, COL["sporco"], 0.5))
    for k, x in enumerate((Lm * 0.2, Lm * 0.5, Lm * 0.8)):
        bm = girato([(0.0158, 0.0028), (0.0172, 0.0024), (0.0178, 1e-6)], 12)
        for v in bm.verts: v.co.x += x
        ferro_u(f"{nome}_ribattino_{k + 1}", bm, 0.0005, posa, faccia=lambda P: np.ones(len(P)) * 0.7)
        unisci(f"{nome}_ribattino_{k + 1}", f"{nome}_manico")
    x0 = Lm - 0.002; x1 = x0 + Ll
    if not mannaia: cont = [(x0, -hm * 0.35), (x0 + 0.01, -hl / 2), (x1 - 0.03, -hl / 2), (x1, hl / 2 - 0.002), (x1 - 0.004, hl / 2), (x0 + 0.01, hl / 2), (x0, hm * 0.35)]
    else: cont = [(x0, -hm * 0.4), (x0 + 0.02, -hl * 0.3), (x1, -hl * 0.36), (x1 + 0.004, hl * 0.6), (x0 + 0.04, hl * 0.64), (x0, hm * 0.4)]
    bm = prisma(cont, 0.008 - t / 2, 0.008 + t / 2)
    ycut = (-hl / 2) if not mannaia else (hl * 0.62)
    filo = lambda P: smooth(0.005, 0.0, np.abs(P[:, 1] - ycut))
    ferro_u(f"{nome}_lama", bm, 0.0005, posa, filo=filo,
            locale=lambda P, N: np.c_[P[:, 0], P[:, 1], 0.008 + (P[:, 2] - 0.008) * (1 - 0.7 * smooth(0.012, 0.0, np.abs(P[:, 1] - ycut)))])
    unisci(f"{nome}_lama", f"{nome}_manico")
    return {"parti": [f"{nome}_manico", f"{nome}_lama"] + [f"{nome}_ribattino_{k + 1}" for k in range(3)], "base": [f"{nome}_manico"], "lungo": x1, "alto": 0.018}

def u_lesina(nome, pos, Rm, g=None):
    """Lesina da calzolaio (manico a pera, punta d'acciaio a losanga) e l'ago grosso col filo impeciato accanto."""
    g = g or np.random.default_rng(11); posa = posa_u(pos, Rm); r = 0.016
    prof = [(0.0, 1e-6), (0.003, r * 0.6), (0.02, r), (0.06, r * 0.85), (0.08, r * 0.45), (0.085, r * 0.4)]
    bm = girato(profilo_fitto_u(prof, 14) + [(0.085, 1e-6)], 20)
    for v in bm.verts: x, y, z = v.co; v.co = (z, y, x + r)
    pezzo(f"{nome}_manico", bm, 0.0009, 0, smusso=0.0, spigoli=0.0, posa=posa, extra=lambda P, N, c: mescola(c, np.ones(len(P)) * 0.5, COL["sporco"], 0.5))
    P = fitto(np.array([[0.08, 0, r], [0.14, 0, r]]), 0.003)
    ferro_u(f"{nome}_punta", tubo(P, np.linspace(0.0025, 0.0004, len(P)), 6), 0.0005, posa, filo=lambda Q: smooth(0.1, 0.14, Q[:, 0]))
    unisci(f"{nome}_punta", f"{nome}_manico")
    Pa = fitto(np.array([[0.02, 0.045, 0.0012], [0.1, 0.05, 0.0012]]), 0.003)
    ferro_u(f"{nome}_ago", tubo(Pa, np.linspace(0.0012, 0.0004, len(Pa)), 6), 0.0004, posa, faccia=lambda Q: np.ones(len(Q)) * 0.6)
    Pf = np.array([[0.02 - 0.12 * t, 0.045 + 0.03 * math.sin(t * 7), 0.0012 + 0.0 * t] for t in np.linspace(0, 1, 40)])
    pezzo(f"{nome}_filo", tubo(Pf, 0.0011, 5), 0.0004, 0, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["pece"], posa=posa)
    unisci(f"{nome}_filo", f"{nome}_ago")
    return {"parti": [f"{nome}_manico", f"{nome}_punta", f"{nome}_ago", f"{nome}_filo"], "base": [f"{nome}_manico", f"{nome}_ago", f"{nome}_filo"], "lungo": 0.14, "alto": 2 * r}

def u_forbici(nome, pos, Rm, g=None):
    """Forbici a molla (cesoie): un solo ferro piegato a U, la molla in fondo, le due lame che si sovrappongono."""
    g = g or np.random.default_rng(12); posa = posa_u(pos, Rm)
    L = R.misura("forbici_a_molla_lunghe"); t = 0.003; parti = []
    for s in (-1, 1):
        Lb = L * 0.45
        P = liscia([[0.0, s * 0.014, 0.004 + (t if s > 0 else 0)], [L * 0.3, s * 0.012, 0.004 + (t if s > 0 else 0)], [L * 0.55, s * 0.004, 0.0015 + (t if s > 0 else 0)]], 0.003)
        ferro_u(f"{nome}_gamba_{'a' if s > 0 else 'b'}", piatto(P, 0.012, 0.004, su=(0, 1, 0)), 0.0005, posa)
        x0 = L * 0.53
        cont = [(x0, s * 0.006), (x0, -s * 0.002), (L - 0.004, -s * 0.0005), (L, s * 0.002), (x0 + 0.02, s * 0.011)]
        bm = prisma(cont, (t if s > 0 else 0) + 0.0003, (t if s > 0 else 0) + 0.0003 + t)
        ferro_u(f"{nome}_lama_{'a' if s > 0 else 'b'}", bm, 0.0004, posa, filo=lambda Q, s=s: smooth(0.003, 0.0, np.abs(Q[:, 1] + s * 0.0005)))
        unisci(f"{nome}_lama_{'a' if s > 0 else 'b'}", f"{nome}_gamba_{'a' if s > 0 else 'b'}")
        parti += [f"{nome}_gamba_{'a' if s > 0 else 'b'}", f"{nome}_lama_{'a' if s > 0 else 'b'}"]
    t_ = np.linspace(-math.pi / 2, math.pi / 2, 24)
    P = np.c_[-0.016 * np.cos(t_), 0.0145 * np.sin(t_), 0.004 + 0.0015 * (np.sin(t_) + 1)]
    ferro_u(f"{nome}_molla", piatto(P, 0.012, 0.0035, su=(0, 0, 1)), 0.0005, posa)
    unisci(f"{nome}_molla", f"{nome}_gamba_a", f"{nome}_gamba_b"); unisci(f"{nome}_lama_a", f"{nome}_lama_b")
    return {"parti": parti + [f"{nome}_molla"], "base": [f"{nome}_lama_b", f"{nome}_molla"], "lungo": L, "alto": 0.012}

UTENSILI = {"martello": lambda n, p, R_, g: u_martello(n, p, R_, g=g), "mazza": lambda n, p, R_, g: u_martello(n, p, R_, mazza=True, g=g),
            "ascia": lambda n, p, R_, g: u_ascia(n, p, R_, g=g), "ascia_da_squadro": lambda n, p, R_, g: u_ascia(n, p, R_, squadro=True, g=g),
            "tenaglie": lambda n, p, R_, g: u_tenaglie(n, p, R_, g=g), "pialla": lambda n, p, R_, g: u_pialla(n, p, R_, g=g),
            "sega_a_telaio": lambda n, p, R_, g: u_sega(n, p, R_, g=g), "scalpello": lambda n, p, R_, g: u_scalpello(n, p, R_, g=g),
            "trivella_a_succhiello": lambda n, p, R_, g: u_trivella(n, p, R_, g=g), "coltello_da_lavoro": lambda n, p, R_, g: u_coltello(n, p, R_, g=g),
            "mannaia": lambda n, p, R_, g: u_coltello(n, p, R_, g=g, mannaia=True),
            "lesina_e_ago": lambda n, p, R_, g: u_lesina(n, p, R_, g=g), "forbici_a_molla": lambda n, p, R_, g: u_forbici(n, p, R_, g=g)}
