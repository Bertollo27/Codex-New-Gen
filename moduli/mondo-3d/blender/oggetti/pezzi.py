# GLI ATTREZZI DELLE SAGOME (server/sagome.ts): pezzi semplici in metri con cui le ricette montano un oggetto.
# Ogni ricetta (tavolo.py, sedia.py…) ha crea(valori, L, P, A, seme) e restituisce i Pezzi dentro l'ingombro della
# forma: x lungo la larghezza L, y lungo la profondità P (il davanti verso -y), z in su da 0 (il pavimento) ad A.
# Un pezzo è una maglia bmesh in metri con il suo RUOLO (principale = il materiale della forma; gli altri come dice la
# scheda) e tondo (torniti: il disegno del materiale gira intorno). Smussi fatti nella maglia, così restano veri.
# La cottura (cuoci.py) mette ogni pezzo nel mondo con la posizione e la rotazione della forma.
import bmesh, math
from mathutils import Matrix, Vector

class Pezzo:
    def __init__(self, bm, ruolo='principale', tondo=False, morbido=False):
        self.bm, self.ruolo, self.tondo, self.morbido = bm, ruolo, tondo, morbido

    def muovi(self, m):
        bmesh.ops.transform(self.bm, matrix=m, verts=self.bm.verts)
        return self

    def gira(self, asse, gradi, perno=(0, 0, 0)):
        p = Vector(perno)
        return self.muovi(Matrix.Translation(p) @ Matrix.Rotation(math.radians(gradi), 4, asse) @ Matrix.Translation(-p))

def smussa(bm, w):
    if w > 0: bmesh.ops.bevel(bm, geom=list(bm.edges), offset=w, segments=2, profile=0.5, affect='EDGES', clamp_overlap=True)

def blocco(centro, dim, ruolo='principale', smusso=0.004):
    """Una tavola, una gamba quadrata, un traverso: scatola con gli spigoli smussati."""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=Vector(dim), verts=bm.verts)
    smussa(bm, min(smusso, min(dim) / 3))
    bmesh.ops.translate(bm, vec=Vector(centro), verts=bm.verts)
    return Pezzo(bm, ruolo)

def tornito(base, profilo, ruolo='principale', seg=20):
    """Un pezzo al tornio: profilo [(raggio, altezza)] dal basso in alto, girato intorno a z a partire da «base»."""
    bm = bmesh.new()
    anelli = [[bm.verts.new((base[0] + r * math.cos(2 * math.pi * i / seg), base[1] + r * math.sin(2 * math.pi * i / seg), base[2] + z))
               for i in range(seg)] for r, z in profilo]
    for a, b in zip(anelli, anelli[1:]):
        for i in range(seg): bm.faces.new((a[i], a[(i + 1) % seg], b[(i + 1) % seg], b[i]))
    bm.faces.new(list(reversed(anelli[0]))); bm.faces.new(anelli[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return Pezzo(bm, ruolo, tondo=True)

def bastone(a, b, raggio, ruolo='principale', seg=12, punta=1.0):
    """Un bastone tondo da a a b (gambe rustiche divaricate, pioli); punta < 1 lo assottiglia verso b."""
    a, b = Vector(a), Vector(b)
    p = tornito((0, 0, 0), [(raggio, 0), (raggio * punta, (b - a).length)], ruolo, seg)
    q = (b - a).normalized().to_track_quat('Z', 'Y')
    return p.muovi(Matrix.Translation(a) @ q.to_matrix().to_4x4())

def cuscino(centro, dim, gonfio, ruolo='imbottitura', asse=2):
    """Imbottitura: scatola fitta gonfiata al centro della faccia libera (asse 2 = in su, 1 = verso -y), morbida."""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=6, use_grid_fill=True)
    for v in bm.verts:
        x, y, z = v.co
        if asse == 2 and z > 0.49: z += gonfio * (1 - (2 * x) ** 2) * (1 - (2 * y) ** 2)
        if asse == 1 and y < -0.49: y -= gonfio * (1 - (2 * x) ** 2) * (1 - (2 * z) ** 2)
        v.co = Vector((x * dim[0] + centro[0], y * dim[1] + centro[1], z * dim[2] + centro[2]))
    return Pezzo(bm, ruolo, morbido=True)

def estruso(punti, y0, spessore, ruolo='principale', smusso=0.003):
    """Una sagoma piatta (punti in x, z) estrusa da y0 per lo spessore: fianchi di panca, fasce intagliate."""
    bm = bmesh.new()
    f = bm.faces.new([bm.verts.new((x, y0, z)) for x, z in punti])
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    for v in [g for g in r['geom'] if isinstance(g, bmesh.types.BMVert)]: v.co.y += spessore
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    smussa(bm, smusso)
    return Pezzo(bm, ruolo)

def disco(centro, rx, ry, alto, ruolo='principale', seg=40, smusso=0.006):
    """Un piano tondo o ovale."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=1, radius2=1, depth=alto)
    bmesh.ops.scale(bm, vec=Vector((rx, ry, 1)), verts=bm.verts)
    smussa(bm, smusso)
    bmesh.ops.translate(bm, vec=Vector(centro), verts=bm.verts)
    return Pezzo(bm, ruolo)

def profilo_gamba(alto, r, ricco=False):
    """Il profilo di una gamba tornita alta «alto» e grossa r: piede, vaso, anelli; più mosso se ricco."""
    k = [(0.75, 0), (0.85, 0.03), (0.6, 0.08), (0.95, 0.2), (0.55, 0.38), (0.7, 0.5), (0.95, 0.56), (0.95, 0.62), (0.6, 0.7), (0.8, 0.85), (1, 0.9), (1, 1)]
    if ricco: k = k[:5] + [(0.5, 0.3), (1, 0.44)] + k[5:]
    return [(r * a, alto * min(1, z)) for a, z in sorted(k, key=lambda x: x[1])]

def stato(pezzi, valore, L, P, A, seme):
    """Il pezzo come l'ha lasciato il luogo: sbilenco (inclinato su un piede, un po' girato) o rovesciato sul fianco."""
    if valore == 'sbilenco':
        lato = 1 if seme % 2 else -1
        for p in pezzi: p.gira('Y', 3.5 * lato, (lato * L / 2, 0, 0)).gira('Z', 6 * lato)
    elif valore == 'rovesciato':
        avanti = seme % 2   # cade in avanti (sul davanti) o all'indietro
        for p in pezzi: p.gira('X', 90 if avanti else -90, (0, -P / 2 if avanti else P / 2, 0))
    return pezzi
