# Misure standard del ramo E sulle rocce (criteri E211-v1, 24/12/2026)
import numpy as np, trimesh, json
from trimesh.path.polygons import polygon_obb
from shapely.geometry import MultiPoint, Polygon
VERSIONE = "E211-misure-v1 (trimesh %s)" % trimesh.__version__
N = 96  # lato delle sagome

def carica(p):
    s = trimesh.load(p, force='scene')
    m = s.dump(concatenate=True) if hasattr(s, 'dump') else s
    m = trimesh.Trimesh(m.vertices, m.faces, process=True)
    cc = m.split(only_watertight=False)
    tot = m.area
    cc = [c for c in cc if c.area > 0.01 * tot]
    m = trimesh.util.concatenate(cc)
    if len(m.faces) > 60000:
        import fast_simplification
        v, f = fast_simplification.simplify(m.vertices.astype(np.float32), m.faces.astype(np.int32), 1 - 60000 / len(m.faces))
        m = trimesh.Trimesh(v, f, process=True)
    return m

def taglio_suolo(m):
    """Se la scansione è aperta con un grande bordo, il bordo è il taglio a terra: restituisce la normale verso l'alto."""
    e = m.edges_sorted; u, inv, cnt = np.unique(e, axis=0, return_inverse=True, return_counts=True)
    bordo = u[cnt == 1]
    if len(bordo) == 0: return None, 0.0
    import networkx as nx
    g = nx.Graph(); g.add_edges_from(bordo)
    best, blen = None, 0
    for comp in nx.connected_components(g):
        idx = np.array(list(comp)); sub = g.subgraph(comp)
        L = sum(np.linalg.norm(m.vertices[a] - m.vertices[b]) for a, b in sub.edges)
        if L > blen: best, blen = idx, L
    ob = m.bounding_box_oriented.primitive.extents
    if blen < 0.6 * (ob[0] + ob[1] + ob[2]) / 3 * 2: return None, blen  # bordo piccolo: buco, non taglio
    P = m.vertices[best]; c = P.mean(0)
    _, _, vt = np.linalg.svd(P - c); n = vt[2]
    if np.dot(m.centroid - c, n) < 0: n = -n
    return (n, c), blen

def ruota_su(m, n):
    T = trimesh.geometry.align_vectors(n, [0, 0, 1]); m = m.copy(); m.apply_transform(T); return m

def posa(m):
    t, blen = taglio_suolo(m)
    if t is not None:
        return ruota_su(m, t[0]), 'taglio'
    T, p = trimesh.poses.compute_stable_poses(m, n_samples=1, threshold=0.0)
    m = m.copy(); m.apply_transform(T[0]); return m, 'stabile p=%.2f' % p[0]

def sagome(m, L):
    v = m.vertices - m.bounds.mean(0); v = v / L * 0.9  # in unità di L, centrata
    out = []
    for ax in [(0, 2), (1, 2), (0, 1)]:  # davanti, lato, sopra
        img = np.zeros((N, N), bool)
        tri = v[m.faces][:, :, ax]
        from PIL import Image, ImageDraw
        im = Image.new('1', (N, N), 0); d = ImageDraw.Draw(im)
        for t in ((tri + 0.5) * N):
            d.polygon([tuple(p) for p in t], fill=1)
        out.append(np.array(im))
    return np.stack(out)

def misura(m):
    ob = np.sort(m.bounding_box_oriented.primitive.extents)[::-1]
    a, b, c = ob
    mp, modo = posa(m)
    v = mp.vertices; z = v[:, 2]; H = z.max() - z.min()
    fp = MultiPoint(v[:, :2]).convex_hull
    ext = sorted(polygon_obb(fp)[1])[::-1]; L, W = ext
    basso = v[z < z.min() + 0.03 * H][:, :2]
    cont = MultiPoint(basso).convex_hull if len(basso) >= 3 else Polygon()
    if modo == 'taglio':
        cont = fp  # appoggio = impronta tagliata
    if mp.is_watertight:
        g = mp.center_mass; gtipo = 'volume'
    else:
        g = (mp.triangles_center * mp.area_faces[:, None]).sum(0) / mp.area; gtipo = 'superficie'
    from shapely.geometry import Point
    hull = mp.convex_hull
    solid = mp.volume / hull.volume if mp.is_watertight else None
    # spigolosità: quota d'area in facce quasi piane (crescita di regione a 10°) e numero di faccette grandi
    fa = mp.facets_area if hasattr(mp, 'facets_area') else []
    return dict(
        posa=modo, unita_grezza=float(max(L, W, H)),
        zingg=dict(a=1.0, b_su_a=b / a, c_su_b=c / b, c_su_a=c / a),
        sfericita_sneed_folk=float((c * c / (a * b)) ** (1 / 3)),
        forma_corey=float(c / np.sqrt(a * b)),
        ingombro=dict(L=1.0, W=W / L, H=H / L),
        rapporto_altezza_base=float(H / np.sqrt(L * W)),
        contatto=dict(quota_impronta=float(cont.area / fp.area) if fp.area > 0 else 0.0),
        baricentro=dict(tipo=gtipo, quota_h=float((g[2] - z.min()) / H),
                        dentro_appoggio=bool(cont.buffer(1e-9).contains(Point(g[0], g[1]))) if cont.area > 0 else False),
        solidita=solid,
        quota_area_convessa=float(hull.area / mp.area),
    ), mp, L

def faccette(m, soglia=12.0, nfacce=3000):
    """Spigolosità: regioni quasi piane (crescita a soglia gradi su mesh ridotta). Ritorna n faccette >2% area e quota d'area."""
    import fast_simplification, networkx as nx
    v, f = m.vertices.astype(np.float32), m.faces.astype(np.int32)
    if len(f) > nfacce:
        v, f = fast_simplification.simplify(v, f, 1 - nfacce / len(f))
    r = trimesh.Trimesh(v, f, process=True)
    adj = r.face_adjacency; ang = np.degrees(r.face_adjacency_angles)
    # regione = componenti con angolo tra normali sotto soglia rispetto al vicino (e la media resta vicina: controllo semplice)
    g = nx.Graph(); g.add_nodes_from(range(len(r.faces))); g.add_edges_from(adj[ang < soglia])
    A = r.area_faces; tot = A.sum(); big = []
    for comp in nx.connected_components(g):
        idx = list(comp); a = A[idx].sum()
        if a > 0.02 * tot:
            nn = (r.face_normals[idx] * A[idx, None]).sum(0); nn /= np.linalg.norm(nn)
            dev = np.degrees(np.arccos(np.clip(r.face_normals[idx] @ nn, -1, 1)))
            if np.average(dev, weights=A[idx]) < 2 * soglia: big.append(a)
    return dict(n=len(big), quota=float(sum(big) / tot))

def allinea(mp):
    """Dopo la posa: L lungo x, W lungo y, base a z=0, centro dell'impronta all'origine."""
    from shapely.geometry import MultiPoint
    fp = MultiPoint(mp.vertices[:, :2]).convex_hull
    T2, ext = polygon_obb(fp)
    T = np.eye(4); T[:2, :2] = T2[:2, :2]; T[:2, 3] = T2[:2, 2]
    m = mp.copy(); m.apply_transform(T)
    if ext[1] > ext[0]:
        R = trimesh.transformations.rotation_matrix(np.pi / 2, [0, 0, 1]); m.apply_transform(R)
    b = m.bounds; m.apply_translation([-(b[0][0] + b[1][0]) / 2, -(b[0][1] + b[1][1]) / 2, -b[0][2]])
    return m

def iou_sagome(A, B):
    """1 - sovrapposizione media delle tre viste, migliore fra i 4 ribaltamenti orizzontali."""
    best = 0
    for fx in (1, -1):
        for fy in (1, -1):
            Bf = B.copy()
            if fx < 0: Bf[0] = Bf[0][:, ::-1]; Bf[2] = Bf[2][:, ::-1]   # viste: 0=(x,z) 1=(y,z) 2=(x,y), colonne=primo asse
            if fy < 0: Bf[1] = Bf[1][:, ::-1]; Bf[2] = Bf[2][::-1]
            s = np.mean([(A[i] & Bf[i]).sum() / max((A[i] | Bf[i]).sum(), 1) for i in range(3)])
            best = max(best, s)
    return 1 - best
