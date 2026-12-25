# Pietra lavorata e oggetti composti per i pezzi dei luoghi sacri e delle difese (G4: altare, fonte, campana, cimitero,
# porta della palizzata, torre, casa del signore). Solo funzioni: le scelte stanno nei pezzi e nelle loro regole.
# Usa la libreria comune del legno (legno.pezzo: rifusione a voxel, spigoli a tratti, pittura a vertici, posa) anche per
# pietra, metallo e stoffa: cambia solo la pittura (extra) e il materiale finale (ruvidità, metallo).
# Coordinate di ogni parte: locali, poi «posa» la mette al suo posto. Lati del pezzo: il pezzo guarda verso -Y.
import math, os, json
import numpy as np
import bpy, bmesh
import legno as LG
from legno import rumore, smooth, mescola, lin
from regole import CARTELLA_REGOLE

PIETRE = {"calcare_chiaro": "pietra-calcare-chiaro", "arenaria": "pietra-arenaria-bruna", "calcare_arenaria": "pietra-calcare-arenaria",
          "granito": "pietra-granito", "basalto": "pietra-basalto", "ardesia": "pietra-ardesia", "gneiss": "pietra-gneiss"}

def materiale(nome):
    return json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", nome + ".json"), encoding="utf-8"))

# ---------------------------------------------------------------- materiali finali (dopo il montaggio)
_MAT = {}
def _mat(tipo):
    if tipo in _MAT: return _MAT[tipo]
    ru, me, bump = {"pietra": (0.86, 0.0, 0.12), "tessuto": (0.92, 0.0, 0.05), "metallo": (0.38, 0.85, 0.03), "oro": (0.3, 0.9, 0.02),
                    "cera": (0.55, 0.0, 0.0), "dipinto": (0.7, 0.0, 0.03), "ferro": (0.6, 0.7, 0.08), "cuoio": (0.6, 0.0, 0.05)}[tipo]
    m = bpy.data.materials.new(tipo); m.use_nodes = True; nt = m.node_tree; p = nt.nodes["Principled BSDF"]
    p.inputs["Roughness"].default_value = ru; p.inputs["Metallic"].default_value = me
    at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "Col"; nt.links.new(at.outputs["Color"], p.inputs["Base Color"])
    if bump:
        nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 180; nz.inputs["Detail"].default_value = 6
        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump
        nt.links.new(nz.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs[0], p.inputs["Normal"])
    _MAT[tipo] = m; return m

TIPO = {}            # nome del pezzo -> tipo di materiale finale
def _liscio(nome, loc, giri):
    """Lisciatura subito dopo la rifusione: sulle facce non allineate agli assi la rifusione a voxel lascia gradini di mezzo voxel,
    che la curvatura di dipingi_oggetto (cavi scuri, rilievi chiari) trasforma in una trama a tela sulla pietra."""
    def f(P, N):
        o = bpy.data.objects[nome]; m = o.modifiers.new("liscio", "SMOOTH"); m.factor = 0.7; m.iterations = giri; LG.applica(o)
        P, N = LG.leggi(o); return loc(P.copy(), N) if loc else P
    return f

def parte(nome, bm, voxel, tipo, colore=None, extra=None, posa=None, smusso=0.0, spigoli=0.0, locale=None, incidi=None, foglio=None, asse=2, liscio=None):
    """Una parte: legno.pezzo con la pittura del suo materiale. tipo: legno | pietra | metallo | oro | ferro | tessuto | cera | dipinto | cuoio.
    liscio: giri di lisciatura dopo la rifusione (predefinito 4 per la pietra, 0 per il resto)."""
    giri = (4 if tipo == "pietra" else 0) if liscio is None else liscio
    if giri and not foglio: locale = _liscio(nome, locale, giri)
    if tipo == "legno":
        o = LG.pezzo(nome, bm, voxel, asse, smusso=smusso, locale=locale, spigoli=spigoli, incidi=incidi, extra=extra, posa=posa, foglio=foglio)
    else:
        o = LG.pezzo(nome, bm, voxel, asse, smusso=smusso, locale=locale, spigoli=spigoli, incidi=incidi, extra=extra, posa=posa,
                     materia="oggetto", colore=np.asarray(colore, float), foglio=foglio)
        TIPO[nome] = tipo
    return o

def materiali_finali():
    for o in LG.pezzi:
        t = TIPO.get(o.name)
        if t and len(o.data.materials): o.data.materials[0] = _mat(t)

# ---------------------------------------------------------------- primitive in un bmesh (si fondono nella rifusione a voxel)
def _m(c=(0, 0, 0), rot=(0, 0, 0), sc=(1, 1, 1)):
    from mathutils import Matrix, Euler
    return Matrix.Translation(c) @ Euler(rot).to_matrix().to_4x4() @ Matrix.Diagonal((*sc, 1))
def cubo(bm, c, s, rot=(0, 0, 0)):
    bmesh.ops.create_cube(bm, size=1.0, matrix=_m(c, rot, s)); return bm
def sfera(bm, c, r, sc=(1, 1, 1), sud=2):
    bmesh.ops.create_icosphere(bm, subdivisions=sud, radius=r, matrix=_m(c, (0, 0, 0), sc)); return bm
def cil(bm, c, r, h, rot=(0, 0, 0), lati=16, r2=None):
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=lati, radius1=r, radius2=r if r2 is None else r2, depth=h, matrix=_m(c, rot)); return bm
def anello(bm, c, R, r, rot=(0, 0, 0), lati=24, giri=8, sc=(1, 1, 1)):
    """Toro (anello di catena, orlo, cerchio): raggio R, sezione r."""
    M = _m(c, rot, sc); V = []
    for i in range(lati):
        a = 2 * math.pi * i / lati
        V.append([bm.verts.new(M @ __import__("mathutils").Vector(((R + r * math.cos(b)) * math.cos(a), (R + r * math.cos(b)) * math.sin(a), r * math.sin(b))))
                  for b in np.linspace(0, 2 * math.pi, giri, endpoint=False)])
    for i in range(lati):
        for j in range(giri): bm.faces.new((V[i][j], V[(i + 1) % lati][j], V[(i + 1) % lati][(j + 1) % giri], V[i][(j + 1) % giri]))
    return bm
def tornio(bm, profilo, c=(0, 0, 0), rot=(0, 0, 0), lati=24):
    """Solido di rotazione (z, r) aggiunto al bmesh, asse Z locale."""
    t = LG.tornio(profilo, lati); me = bpy.data.meshes.new("_t"); t.to_mesh(me); t.free()
    me.transform(_m(c, rot)); bm.from_mesh(me); bpy.data.meshes.remove(me); return bm
def unito(*fns):
    bm = bmesh.new()
    for f in fns: f(bm)
    return bm

def catena(bm, a, b, maglia=0.032, filo=0.0045):
    """Catena di maglie ovali da a a b, una girata di 90° sull'asse rispetto all'altra."""
    from mathutils import Vector, Matrix
    a, b = Vector(a), Vector(b); d = b - a; L = d.length; u = d.normalized()
    q = u.to_track_quat("Y", "Z").to_matrix().to_4x4(); n = max(2, int(L / (maglia * 0.62)))
    for i in range(n):
        p = a + u * ((i + 0.5) * L / n)
        M = Matrix.Translation(p) @ q @ Matrix.Rotation(math.pi / 2 * (i % 2), 4, "Y") @ Matrix.Diagonal((1, 1.7, 1, 1))
        V = []
        for k in range(12):
            t = 2 * math.pi * k / 12
            V.append([bm.verts.new(M @ Vector(((maglia * 0.3 + filo * math.cos(s_)) * math.cos(t), (maglia * 0.3 + filo * math.cos(s_)) * math.sin(t), filo * math.sin(s_))))
                      for s_ in np.linspace(0, 2 * math.pi, 6, endpoint=False)])
        for k in range(12):
            for j in range(6): bm.faces.new((V[k][j], V[(k + 1) % 12][j], V[(k + 1) % 12][(j + 1) % 6], V[k][(j + 1) % 6]))
    return bm

# ---------------------------------------------------------------- lastra profilata (mense, gradini, coperchi, lapidi)
def lastra_profilata(contorno, t, ch, lati, profilo="smusso", sotto=True):
    """Lastra dal contorno (x, y) in senso antiorario, faccia di sopra a z=0, sotto a z=-t. lati: dict con le chiavi
    «sx», «dx», «davanti», «dietro» -> (coordinata, smussato sì/no): il profilo rientra di ch solo sui lati smussati.
    profilo: spigolo_vivo | smusso | cavetto (smusso concavo con listello) | toro (orlo arrotondato)."""
    P = np.asarray(contorno, float); off = np.zeros_like(P)
    for k, (asse, verso) in {"sx": (0, 1), "dx": (0, -1), "davanti": (1, 1), "dietro": (1, -1)}.items():
        if k not in lati: continue
        val, sm = lati[k]
        if not sm: continue
        su = np.abs(P[:, asse] - val) < 1e-6; off[su, asse] += verso
    if profilo == "spigolo_vivo" or ch <= 0: anelli_ = [(0.0, 0.0), (-t, 0.0)]
    elif profilo == "smusso": anelli_ = [(0.0, 0.0), (-(t - ch), 0.0), (-t, 1.0)]
    elif profilo == "toro":
        anelli_ = [(0.0, 0.25)] + [(-(t * 0.5) * (1 - math.cos(a)) - 0.0 if False else -t * 0.5 + t * 0.5 * math.cos(a), 0.25 * (1 - math.sin(a))) for a in np.linspace(math.pi / 2, 0, 5)][1:]
        anelli_ = [(0.0, 0.3), (-0.08 * t, 0.08), (-0.2 * t, 0.0), (-0.5 * t, 0.0), (-0.8 * t, 0.08), (-t, 0.3)]
    else:   # cavetto: listello in alto, poi gola concava che rientra fino a ch
        h = t * 0.7; anelli_ = [(0.0, 0.0), (-(t - h), 0.0)] + [(-(t - h) - h * (1 - math.cos(a)), math.sin(a)) for a in np.linspace(0, math.pi / 2, 7)[1:]]
        anelli_[-1] = (-t, 1.0)
    if not sotto: anelli_ = [(z, k) for z, k in anelli_]
    bm = bmesh.new(); R = []
    for z, k in anelli_:
        R.append([bm.verts.new((p[0] + o[0] * ch * k, p[1] + o[1] * ch * k, z)) for p, o in zip(P, off)])
    n = len(P)
    for i in range(len(R) - 1):
        for j in range(n): bm.faces.new((R[i][j], R[i + 1][j], R[i + 1][(j + 1) % n], R[i][(j + 1) % n]))
    f1 = bm.faces.new(R[0]); f2 = bm.faces.new(list(reversed(R[-1])))
    bmesh.ops.triangulate(bm, faces=[f1, f2])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm

def rettangolo(x0, x1, y0, y1, passo=0.03):
    """Contorno antiorario di un rettangolo con punti ogni «passo» (servono alla rifusione e alle crepe)."""
    def tr(a, b, n): return [a + (b - a) * i / n for i in range(n)]
    nx = max(2, int((x1 - x0) / passo)); ny = max(2, int((y1 - y0) / passo))
    pts = [(x, y0) for x in tr(x0, x1, nx)] + [(x1, y) for y in tr(y0, y1, ny)] + [(x, y1) for x in tr(x1, x0, nx)] + [(x0, y) for y in tr(y1, y0, ny)]
    return pts

def crepa(y0, y1, xc, r, ampiezza=0.02, n=14):
    """Linea di frattura irregolare da y0 a y1 attorno a x = xc (frattura vera: zig-zag a più scale)."""
    ys = np.linspace(y0, y1, n); xs = xc + np.cumsum(r.normal(0, ampiezza * 0.45, n)); xs -= np.linspace(0, xs[-1] - xc, n)
    xs[0] = xc + r.normal(0, ampiezza * 0.3); xs += r.normal(0, ampiezza * 0.15, n)
    return list(zip(xs, ys))

def pezzi_rotti(x0, x1, y0, y1, crepe, gioco=0.0015, passo=0.03):
    """Divide il rettangolo in pezzi lungo le crepe (ognuna da y0 a y1, ordinate per x). Torna i contorni antiorari."""
    out = []; bordi = [None] + crepe + [None]
    def lato_y(xa, xb, y, n):  # punti sul lato orizzontale fra xa e xb
        k = max(1, int(abs(xb - xa) / passo)); return [(xa + (xb - xa) * i / k, y) for i in range(k)]
    for i in range(len(bordi) - 1):
        sx, dx = bordi[i], bordi[i + 1]
        L = [(x0, y1), (x0, y0)] if sx is None else [(x + gioco, y) for x, y in reversed(sx)]
        Rr = [(x1, y0), (x1, y1)] if dx is None else [(x - gioco, y) for x, y in dx]
        if sx is None:
            ny = max(2, int((y1 - y0) / passo)); L = [(x0, y1 - (y1 - y0) * k / ny) for k in range(ny + 1)]
        if dx is None:
            ny = max(2, int((y1 - y0) / passo)); Rr = [(x1, y0 + (y1 - y0) * k / ny) for k in range(ny + 1)]
        pts = L[:-1] + lato_y(L[-1][0], Rr[0][0], y0, 0) + Rr[:-1] + lato_y(Rr[-1][0], L[0][0], y1, 0)
        out.append(pts)
    return out

# ---------------------------------------------------------------- pitture
def rumore_valori(P, freq, ottave=4, seme=0):
    """Rumore a valori su reticolo (fBm), circa in [-1, 1]. legno.rumore somma poche onde piane e, con 3-4 onde ad alta frequenza,
    dà una trama incrociata «a tela» ben visibile sulla pietra: per grana e chiazze serve un rumore senza direzioni."""
    acc = np.zeros(len(P)); amp = 1.0; tot = 0.0; f = freq
    for o in range(ottave):
        X = P * f + (seme * 17.31 + o * 5.17); i = np.floor(X); t = X - i; u = t * t * (3 - 2 * t)
        def h(dx, dy, dz):
            v = np.sin((i[:, 0] + dx) * 127.1 + (i[:, 1] + dy) * 311.7 + (i[:, 2] + dz) * 74.7 + seme * 13.37 + o * 3.1) * 43758.5453
            return (v - np.floor(v)) * 2 - 1
        x0 = h(0, 0, 0) * (1 - u[:, 0]) + h(1, 0, 0) * u[:, 0]; x1 = h(0, 1, 0) * (1 - u[:, 0]) + h(1, 1, 0) * u[:, 0]
        x2 = h(0, 0, 1) * (1 - u[:, 0]) + h(1, 0, 1) * u[:, 0]; x3 = h(0, 1, 1) * (1 - u[:, 0]) + h(1, 1, 1) * u[:, 0]
        y0 = x0 * (1 - u[:, 1]) + x1 * u[:, 1]; y1 = x2 * (1 - u[:, 1]) + x3 * u[:, 1]
        acc += amp * (y0 * (1 - u[:, 2]) + y1 * u[:, 2]); tot += amp; amp *= 0.5; f *= 2.03
    return acc / tot * 1.6

def pittura_pietra(pi, seme, chiazze=1.0, scalpello=1.0, altro=None):
    """Pietra in vista: tinta della scheda, grana, chiazze, segni di scalpello (St Teilo: «original chisel marks»),
    sporco nei cavi (lo fa già dipingi_oggetto). altro(P, N, c) aggiunge segni del pezzo."""
    r = np.random.default_rng(seme); tinte = lin(np.array(pi["tinte"])); base = tinte[int(r.integers(len(tinte)))]
    grana = pi.get("grana", 0.05)
    def ex(P, N, c):
        g = rumore_valori(P, 60, 3, seme + 1); ch = smooth(-0.3, 1.1, rumore_valori(P, 4.5, 4, seme + 2))
        c = c * (1 + grana * 2.0 * g)[:, None]
        c = mescola(c, ch * chiazze * pi.get("chiazze", 0.08) * 4, base * 0.82, 1.0)
        # scalpellatura: fasce di colpi di scalpello (larghe ~4 cm, colpi ogni ~2 cm) a direzione diversa per fascia;
        # il passo resta sopra 4 volte la maglia (3,5 mm), altrimenti le righe si incrociano in una trama a tela
        fa = np.floor((P[:, 2] + 0.03 * rumore_valori(P, 8, 2, seme + 5)) / 0.045); ang = 0.6 + 0.9 * np.sin(fa * 2.3 + seme)
        d = (P[:, 0] + P[:, 1]) * np.cos(ang) + P[:, 2] * np.sin(ang)
        rig = smooth(0.35, 0.95, np.sin(d * 2 * math.pi / 0.021 + 1.5 * rumore_valori(P, 12, 2, seme + 3)))
        rig *= smooth(0.6, 0.9, np.abs(N[:, 0]) + np.abs(N[:, 1])) * smooth(0.1, 0.7, rumore_valori(P, 5, 2, seme + 4))
        c = c * (1 - 0.06 * scalpello * rig)[:, None]
        if altro: c = altro(P, N, c)
        return c
    return base, ex

def pittura_metallo(col, seme, patina=None, consumo=0.5):
    col = np.asarray(col, float)
    def ex(P, N, c):
        m = smooth(-0.2, 1.2, rumore(P, 30, 3, seme)); c = c * (1 - 0.12 * m)[:, None]
        if patina is not None: c = mescola(c, smooth(0.4, 1.2, rumore(P, 12, 3, seme + 1)) * 0.6, patina, 0.7)
        return c
    return col, ex

def pittura_tessuto(base, seme, bordo=None, motivo=None):
    """Stoffa: colore pieno, pieghe scure nei cavi (dipingi_oggetto), trama a fili fitta; motivo(P) -> (maschera, colore)."""
    base = np.asarray(base, float)
    def ex(P, N, c):
        tr = 0.5 + 0.5 * np.sin(P[:, 0] * 2 * math.pi / 0.0025) * np.sin(P[:, 2] * 2 * math.pi / 0.0025 + P[:, 1] * 900)
        c = c * (1 - 0.05 * tr)[:, None]
        if motivo:
            for m, col in motivo(P): c = mescola(c, m, col, 1.0)
        return c
    return base, ex


def conci_squadrati(L, H, seme, P, du=0.006, umido=0.0):
    """Paramento a conci squadrati (opera quadrata): corsi orizzontali di altezza un po' variabile, giunti verticali
    sfalsati, blocchi rettangolari con orli smussati a mano, facce lavorate piane con leggera bombatura e scaglie.
    muro.faccia dà celle di Voronoi: con concio_w_su_h vicino alla sua metrica S (1,8) le celle escono esagonali
    («a nido d'ape»), che vanno bene per il pietrame ma non per i conci. Stessi parametri e stesse uscite di faccia."""
    from muro import vrum
    U, V = np.meshgrid(np.arange(0, L + du / 2, du), np.arange(0, H + du / 2, du), indexing="ij")
    r = np.random.default_rng(seme); CH, CWH = P["concio_h"], P["concio_w_su_h"]
    zs = [0.0]
    while zs[-1] < H + 0.3: zs.append(zs[-1] + CH * r.uniform(0.85, 1.15))
    zs = np.array(zs); corso = np.clip(np.searchsorted(zs, V, side="right") - 1, 0, len(zs) - 2)
    z0, z1 = zs[corso], zs[corso + 1]
    pid = np.zeros(U.shape, int); x0 = np.zeros(U.shape); x1 = np.zeros(U.shape); n = 0
    for c in range(len(zs) - 1):
        xs = [-r.uniform(0.1, 0.6) * CH * CWH]
        while xs[-1] < L + 0.3: xs.append(xs[-1] + CH * CWH * r.uniform(0.6, 1.45))
        xs = np.array(xs); m = corso == c
        j = np.clip(np.searchsorted(xs, U[m], side="right") - 1, 0, len(xs) - 2)
        x0[m], x1[m], pid[m] = xs[j], xs[j + 1], n + j; n += len(xs)
    b = np.minimum.reduce([U - x0, x1 - U, V - z0, z1 - V])         # distanza dal bordo del concio (m)
    hc = z1 - z0; giunto = P["giunto_su_h"] * hc; rilievo = P["rilievo_su_h"] * hc
    jw = 0.004 + 0.0015 * vrum(U.shape, 40, seme + 1)
    dentro = smooth(jw, jw + 0.012, b)
    morb = r.uniform(0.006, 0.03, n)[pid]                           # orlo vivo o smussato, concio per concio
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    bomb = 1 - ((U - cx) / ((x1 - x0) / 2 + 1e-6)) ** 2 * 0.3 - ((V - cz) / (hc / 2 + 1e-6)) ** 2 * 0.3
    tu = r.normal(0, 0.015, n)[pid]; tv = r.normal(0, 0.015, n)[pid]
    faccia_ = rilievo * (smooth(0.0, 1.0, np.maximum(b - jw, 0) / morb) ** 0.7 * (0.6 + 0.4 * bomb)) + tu * (U - cx) + tv * (V - cz)
    rotti = (r.random(n) < 0.12)[pid] * smooth(0.6, 0.85, vrum(U.shape, 9, seme + 8)) * smooth(0.06, 0.0, b)   # spigoli sbrecciati
    scaglie = 0.0012 * vrum(U.shape, 12, seme + 2) + 0.0005 * vrum(U.shape, 4, seme + 3)
    malta = -giunto + 0.001 * vrum(U.shape, 12, seme + 4)
    dep = dentro * (faccia_ + scaglie - 0.012 * rotti) + (1 - dentro) * malta
    pi = P["pietra"]; tinte = lin(np.array(pi["tinte"]))
    t = 0.82 * tinte[r.integers(0, len(tinte), n)][pid] * (0.9 + 0.2 * r.random(n))[pid][..., None]
    grana = 1 + pi["grana"] * vrum(U.shape, 10, seme + 5) + 0.04 * vrum(U.shape, 2, seme + 6)
    col = t * grana[..., None]
    col = col * dentro[..., None] + lin(pi["malta"])[None, None, :] * (1 - dentro)[..., None] * (0.92 + 0.08 * grana[..., None])
    col = col * (1 - 0.45 * (smooth(jw + 0.008, jw - 0.002, b) * dentro)[..., None])
    if umido > 0:
        col = col * (1 - 0.35 * smooth(umido + 0.06 * vrum(U.shape, 60, seme + 7), 0.0, V)[..., None])
    return U, V, dep, col
