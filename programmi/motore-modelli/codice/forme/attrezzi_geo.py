# Costruttori di maglia e appoggi comuni ai pezzi del thread «attrezzi e lumi» (lume, braciere, banco da lavoro,
# attrezzi agricoli e di bottega). Si carica DENTRO la forma del pezzo con exec (stesso spazio dei nomi: pezzo, unisci,
# difetto, TIN, R… vengono dalla forma), così non tocca le parti comuni della libreria.
#   exec(open(os.path.join(os.path.dirname(__file__), "attrezzi_geo.py"), encoding="utf-8").read())
# Asse: Z in alto, «davanti» = -Y. Lati del modello: destra = -X, sinistra = +X (come la sedia).

# ---------------------------------------------------------------- maglie
def griglia(Pg, chiudi_u=False, chiudi_v=False):
    """Superficie da una griglia di punti (ni, nj, 3); chiudi_u = la seconda direzione fa il giro."""
    bm = bmesh.new(); ni, nj = Pg.shape[:2]
    V = [[bm.verts.new(tuple(map(float, Pg[i, j]))) for j in range(nj)] for i in range(ni)]
    for i in range(ni if chiudi_v else ni - 1):
        i2 = (i + 1) % ni
        for j in range(nj if chiudi_u else nj - 1):
            j2 = (j + 1) % nj; bm.faces.new((V[i][j], V[i2][j], V[i2][j2], V[i][j2]))
    bm.normal_update(); return bm

def tubo(pts, r, giri=10, chiudi=True):
    """Tubo lungo una curva per punti; r può variare lungo la curva."""
    pts = np.asarray(pts, float); tg = np.gradient(pts, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None] + 1e-12
    up = np.array([0.0, 0.0, 1.0]); bm = bmesh.new(); an = []
    rr = np.broadcast_to(np.asarray(r, float), (len(pts),)); prec = None
    for p, t, r_ in zip(pts, tg, rr):
        a = np.cross(t, up if abs(t[2]) < 0.9 else np.array([1.0, 0, 0])); a /= np.linalg.norm(a)
        if prec is not None and np.dot(a, prec) < 0: a = -a
        prec = a; b = np.cross(t, a)
        an.append([bm.verts.new(tuple(p + r_ * (math.cos(f) * a + math.sin(f) * b))) for f in np.linspace(0, 2 * math.pi, giri, endpoint=False)])
    for i in range(len(an) - 1):
        for j in range(giri): bm.faces.new((an[i][j], an[i][(j + 1) % giri], an[i + 1][(j + 1) % giri], an[i + 1][j]))
    if chiudi: bm.faces.new(an[0][::-1]); bm.faces.new(an[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm

def piatto(pts, larg, spess, su=(0.0, 0.0, 1.0)):
    """Bandella (ferro piatto) lungo una curva: sezione rettangolare larg × spess; il lato largo va nella direzione «su»."""
    pts = np.asarray(pts, float); tg = np.gradient(pts, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None] + 1e-12
    bm = bmesh.new(); an = []; su = np.asarray(su, float); prec = None
    for p, t in zip(pts, tg):
        a = np.cross(t, su); n_ = np.linalg.norm(a)
        a = a / n_ if n_ > 1e-6 else np.cross(t, [1.0, 0, 0]) / max(1e-9, np.linalg.norm(np.cross(t, [1.0, 0, 0])))
        if prec is not None and np.dot(a, prec) < 0: a = -a
        prec = a; b = np.cross(t, a)
        an.append([bm.verts.new(tuple(p + sa * larg / 2 * b + sb * spess / 2 * a)) for sa, sb in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    for i in range(len(an) - 1):
        for j in range(4): bm.faces.new((an[i][j], an[i][(j + 1) % 4], an[i + 1][(j + 1) % 4], an[i + 1][j]))
    bm.faces.new(an[0][::-1]); bm.faces.new(an[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm

def fitto(pts, passo=0.003):
    pts = np.asarray(pts, float); Ls = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    s = np.linspace(0, Ls[-1], max(2, int(Ls[-1] / passo) + 1)); return np.c_[[np.interp(s, Ls, pts[:, i]) for i in range(3)]].T

def liscia(pts, passo=0.003):
    """Curva per punti addolcita (Catmull-Rom) e ricampionata fitta."""
    P = np.asarray(pts, float); P = np.r_[P[:1] * 2 - P[1:2], P, P[-1:] * 2 - P[-2:-1]]; out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for t in np.linspace(0, 1, 8, endpoint=False):
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(P[-2]); return fitto(np.array(out), passo)

def cumulo(cx, cy, z0, lx, ly, h, esp=2.4, gonfio=0.0, giri=None):
    """Mucchio a cupola su base superellittica (grasso, colature raccolte, terra)."""
    bm = bmesh.new(); n = giri or int(np.clip(2 * (lx + ly) / 0.01, 20, 120)); an = []
    th = np.linspace(0, 2 * math.pi, n, endpoint=False); ca, sa = np.cos(th), np.sin(th)
    def se(c): return np.sign(c) * np.abs(c) ** (2 / esp)
    for t in np.linspace(0, 1, 10):
        k = 0.98 if t == 0 else math.sqrt(max(0.0, 1 - t ** 2)) * (1 + gonfio * math.sin(math.pi * min(1, t * 1.6)))
        an.append([bm.verts.new((cx + lx / 2 * k * se(a), cy + ly / 2 * k * se(b), z0 + h * t)) for a, b in zip(ca, sa)])
    top = bm.verts.new((cx, cy, z0 + h))
    for A, B in zip(an, an[1:]):
        for i in range(n): bm.faces.new((A[i], A[(i + 1) % n], B[(i + 1) % n], B[i]))
    bm.faces.new(an[0][::-1])
    for i in range(n): bm.faces.new((an[-1][i], an[-1][(i + 1) % n], top))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm

def girato(profilo, lati=32, raggio_ang=None):
    """Solido girato fitto (z, r) con tappi a ventaglio (vertici anche al centro, per i contatti); raggio_ang(a) moltiplica r."""
    bm = bmesh.new(); A = np.linspace(0, 2 * math.pi, lati, endpoint=False); an = []
    for z, r in profilo:
        k = raggio_ang(A) if raggio_ang else np.ones(lati)
        an.append([bm.verts.new((float(r * k_ * math.cos(a)), float(r * k_ * math.sin(a)), float(z))) for a, k_ in zip(A, k)])
    for X, Y in zip(an, an[1:]):
        for i in range(lati): bm.faces.new((X[i], X[(i + 1) % lati], Y[(i + 1) % lati], Y[i]))
    for anello, z, su in ((an[0], profilo[0][0], False), (an[-1], profilo[-1][0], True)):
        if profilo[0 if not su else -1][1] < 1e-5: continue
        c = bm.verts.new((0.0, 0.0, float(z)))
        for i in range(lati):
            f = (anello[i], anello[(i + 1) % lati], c)
            bm.faces.new(f if su else f[::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm

def anello_toro(R0, r, centro=(0, 0, 0), asse="z", lati=28, giri=10):
    """Toro (anello di ferro, maglia di catena) con l'asse dato."""
    t = np.linspace(0, 2 * math.pi, lati + 1)
    P = np.c_[R0 * np.cos(t), R0 * np.sin(t), np.zeros_like(t)]
    if asse == "x": P = P[:, [2, 0, 1]]
    elif asse == "y": P = P[:, [0, 2, 1]]
    return tubo(P + np.asarray(centro, float), r, giri, chiudi=False)

def catena_maglie(p0, p1, rm, filo, nome, posa, colore, materia="metallo", extra=None, unito=()):
    """Catena da p0 a p1 (leggermente pendente se lunga): maglie ovali alternate di 90°, tutte in una maglia sola."""
    p0 = np.asarray(p0, float); p1 = np.asarray(p1, float); L = np.linalg.norm(p1 - p0); d = (p1 - p0) / L
    passo = rm * 2.6; n = max(2, int(L / passo)); bm_tot = bmesh.new()
    a = np.cross(d, [0, 0, 1.0]); a = a / np.linalg.norm(a) if np.linalg.norm(a) > 1e-6 else np.array([1.0, 0, 0]); b = np.cross(d, a)
    me_tmp = bpy.data.meshes.new("tmp_catena")
    for k in range(n):
        c = p0 + d * (k + 0.5) * (L / n); u = a if k % 2 == 0 else b
        t = np.linspace(0, 2 * math.pi, 20)
        P = c[None] + np.outer(np.cos(t) * rm * 1.35, d) + np.outer(np.sin(t) * rm * 0.75, u)
        bm = tubo(P, filo, 6, chiudi=False); bm.to_mesh(me_tmp); bm.free(); bm_tot.from_mesh(me_tmp)
    bpy.data.meshes.remove(me_tmp)
    pezzo(nome, bm_tot, max(0.0009, filo * 0.6), 2, smusso=0.0, spigoli=0.0, materia=materia, colore=colore, posa=posa, extra=extra)
    if unito: unisci(nome, *unito)

# ---------------------------------------------------------------- fiamma e fumo
def fiamma(nome, base, alto, largo, posa, piega=(0.0, 0.0), lingue=1, seme=0, unito=()):
    """Fiamma a goccia (candela, lucerna) o a lingue (torcia, resinosa): base azzurrina e scura, corpo giallo chiaro,
    punta aranciata; si piega un poco (aria) e non è mai perfettamente tonda."""
    g = np.random.default_rng(seme); base = np.asarray(base, float)
    for k in range(lingue):
        h = alto * (1.0 if k == 0 else g.uniform(0.45, 0.8)); w = largo * (1.0 if k == 0 else g.uniform(0.45, 0.7))
        off = np.zeros(3) if k == 0 else np.r_[g.normal(0, largo * 0.18, 2), 0.0]
        prof = []
        for t in np.linspace(0, 1, 16):
            r = w / 2 * (math.sin(math.pi * min(1.0, t * 1.15)) ** 0.75) * (1 - t) ** 0.35 if t < 1 else 0.0
            prof.append((t * h, max(r, 1e-5 if 0 < t < 1 else 0.0)))
        prof[0] = (0.0, w * 0.18)
        bm = girato(prof, 18)
        def _pf(P, N, off=off, h=h, k=k):
            t = np.clip(P[:, 2] / h, 0, 1); P[:, 0] += piega[0] * t ** 2 + off[0] + 0.12 * largo * np.sin(7 * t + k) * t
            P[:, 1] += piega[1] * t ** 2 + off[1]; P[:, :] += base; return P
        def _cf(P, N, c, h=h, off=off):
            t = np.clip((P[:, 2] - base[2]) / h, 0, 1)
            c = np.repeat(TIN["fiamma_punta"][None], len(P), 0)
            c = mescola(c, smooth(0.45, 0.1, t), TIN["fiamma_corpo"], 1.0)
            c = mescola(c, smooth(0.12, 0.0, t), TIN["fiamma_base"], 0.9)
            return c
        pezzo(f"{nome}_{k + 1}" if lingue > 1 else nome, bm, max(0.0008, largo / 14), 2, smusso=0.0, spigoli=0.0, materia="fiamma",
              colore=TIN["fiamma_corpo"], locale=_pf, extra=_cf, posa=posa)
        if lingue > 1 and k > 0: unisci(f"{nome}_{k + 1}", f"{nome}_1")                 # le lingue nascono dalla prima
        elif unito: unisci(f"{nome}_{k + 1}" if lingue > 1 else nome, *unito)

def luce_puntiforme(pos, watt, colore=(1.0, 0.62, 0.28)):
    """Luce vera della fiamma (solo nel .blend e nelle foto; il glb ha la fiamma che emette)."""
    def _l():
        L_ = bpy.data.lights.new("luce_fiamma", "POINT"); L_.energy = watt; L_.color = colore; L_.shadow_soft_size = 0.02
        o = bpy.data.objects.new("luce_fiamma", L_); bpy.context.scene.collection.objects.link(o); o.location = tuple(map(float, pos))
    legno.dopo("montaggio", _l)

def pennacchio(P, cx, cz, y_faccia, w0, alto, verso_y=None):
    """Macchia di fuliggine sopra una fiamma su una parete (pennacchio): stretta in basso, si apre e sfuma in alto,
    con qualche striatura verticale più carica (fumo grasso del sego). Restituisce la maschera 0..1."""
    dz = P[:, 2] - cz; dx = P[:, 0] - cx
    w = w0 + 0.45 * np.clip(dz, 0, None)
    m = np.exp(-(dx / w) ** 2) * smooth(-0.01, 0.03, dz) * smooth(alto, alto * 0.25, dz)
    stri = 0.75 + 0.25 * np.sin(dx / max(w0, 0.01) * 5.0 + 0.7) * smooth(0.0, 0.1, dz)
    return np.clip(m * stri * (0.85 + 0.15 * rumore(P, 40, 3, 401)), 0, 1)
