# Libreria comune del legno (dalla sedia v1) · primo modello fatto applicando le regole imparate (24/12).
# Misure dal reale: zero della sedia con schienale (O1223-mobili, provvisorio): alta 95 cm, W/H 0,60, D/H 0,58.
# Stile: toon come il lampione v6/v8 (riferimento di qualità di Nico), ma proporzioni vere
#   (regola 24/12: i modelli stilizzati danno solo la griglia di partenza, mai proporzioni o misure).
# Metodo:
#   1. ogni PARTE nasce simmetrica nel suo sistema locale (gambe, grembiali, sedile, traverse, schienale, cavicchi);
#   2. tronco -> smusso piccolo -> rifusione a voxel -> scostamenti di fattura (0,2-0,6%: legno usato al chiuso, USU-L)
#      -> spigoli alterni vivi/smussati a tratti -> incisioni a canale (fondo piatto) -> colori dipinti -> posa;
#   3. caratterizzazione ASIMMETRICA solo con un motivo (registro DIFETTI): usura dove si tocca, danni dove si urta.
# Lati: «destra/sinistra» sono sempre quelli della SEDIA (di chi ci siede), non di chi guarda.
#   La sedia guarda verso -Y: la sua destra è -X, la sua sinistra +X.
# Uso: python3 sedia.py CARTELLA_USCITA     (bpy 5.x)
import bpy, bmesh, math, sys, json, os
import numpy as np
from mathutils import Matrix

bpy.ops.wm.read_factory_settings(use_empty=True)
# Cursori e seme impostati dal pezzo che usa la libreria (sedia.py, tavolo.py) prima di creare le parti.
SEME = 0                     # seme del pezzo: entra nel seme di ogni parte
K = {"usura": 1.0, "eta": 1.0, "asimmetria": 1.0}
MAT = {"passo_anelli": 0.0045, "contrasto_vena": 0.55, "nodi_per": 1.0, "intarsio": (0.86, 0.74, 0.55)}
def imposta(seme, cursori, materiale=None, tessuto=None):
    """Seme, cursori e scheda del materiale (regole/materiali/legno-*.json): colori e venatura vengono da lì, mai dal codice del pezzo."""
    global SEME; SEME = int(seme); K.update(cursori)
    if materiale:
        for k, v in materiale.get("colori", {}).items(): COL0[k] = lin(v)
        for k in ("passo_anelli", "contrasto_vena", "nodi_per", "intarsio"):
            if k in materiale: MAT[k] = materiale[k]
        COL0["consumato"] = np.minimum(COL0["chiaro"] * 1.25, 1); COL0["testa"] = COL0["vena"] * 0.85; COL0["nodo"] = COL0["vena"] * 0.55
    COL0["intarsio"] = lin(MAT["intarsio"])
    if tessuto:      # scheda del tessuto (regole/materiali/tessuto-*.json): colori e disegno di cuscini, imbottiture, tovaglie
        for k, v in tessuto.get("colori", {}).items(): TES[k] = lin(v)
        TES["disegno"] = tessuto.get("disegno", "liscio"); TES["passo"] = tessuto.get("passo", 0.04); TES["lucido"] = tessuto.get("lucido", 0.0)
    # età: il legno al chiuso si scurisce e si spegne un poco (studio usura: interni non misurati, provvisorio)
    e = K["eta"] - 1.0
    for k, v in COL0.items(): COL[k] = v * (1 - 0.10 * e) if k in ("base", "vena", "chiaro") else v.copy()

DIFETTI = []
def difetto(pezzo, cosa, motivo): DIFETTI.append({"pezzo": pezzo, "cosa": cosa, "motivo": motivo})

# ---------------------------------------------------------------- colori (sRGB -> lineare): predefiniti, sostituiti dalla scheda del materiale
# USU-L01/L02 (usato): saturazione ~0,52, luminosità ~0,38. Contrasto da toon: colonna 7, forza alta (Nico 22/12).
def lin(c): c = np.asarray(c, float); return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
COL = {
    "base": lin((0.50, 0.345, 0.225)), "vena": lin((0.34, 0.215, 0.13)), "chiaro": lin((0.60, 0.44, 0.30)),
    "sporco": lin((0.13, 0.085, 0.055)), "consumato": lin((0.72, 0.56, 0.40)), "testa": lin((0.30, 0.19, 0.11)),
    "nodo": lin((0.20, 0.12, 0.07)),
}
COL0 = {k: v.copy() for k, v in COL.items()}
COL0["oro"] = lin((0.86, 0.66, 0.26)); DORATURA = False
TES = {"base": lin((0.55, 0.50, 0.42)), "scuro": lin((0.30, 0.26, 0.21)), "chiaro": lin((0.75, 0.70, 0.60)), "disegno": "liscio", "passo": 0.04, "lucido": 0.0}

# ---------------------------------------------------------------- utilità di maglia
def leggi(o):
    me = o.data; n = len(me.vertices)
    P = np.empty(n * 3); me.vertices.foreach_get("co", P)
    N = np.empty(n * 3); me.vertices.foreach_get("normal", N)
    return P.reshape(-1, 3), N.reshape(-1, 3)

def scrivi(o, P):
    o.data.vertices.foreach_set("co", np.ascontiguousarray(P).ravel()); o.data.update()

def applica(o):
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    vecchia = o.data; o.modifiers.clear(); o.data = me; bpy.data.meshes.remove(vecchia)

def tronco(anelli):
    """Solido a sezione rettangolare da anelli (t, sx, sy, dx, dy) lungo Z locale."""
    bm = bmesh.new(); prec = None; primi = None
    for (z, sx, sy, dx, dy) in anelli:
        vs = [bm.verts.new((dx + a * sx / 2, dy + b * sy / 2, z)) for (a, b) in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        if prec:
            for i in range(4): bm.faces.new((prec[i], prec[(i + 1) % 4], vs[(i + 1) % 4], vs[i]))
        else: primi = vs
        prec = vs
    bm.faces.new(list(reversed(primi))); bm.faces.new(prec)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm

def prisma(punti_xy, z0, z1):
    """Prisma da un poligono (x, y) fra z0 e z1."""
    bm = bmesh.new()
    giu = [bm.verts.new((x, y, z0)) for x, y in punti_xy]; su = [bm.verts.new((x, y, z1)) for x, y in punti_xy]
    n = len(punti_xy)
    for i in range(n): bm.faces.new((giu[i], giu[(i + 1) % n], su[(i + 1) % n], su[i]))
    bm.faces.new(list(reversed(giu))); bm.faces.new(su)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm

def cilindro(r, z0, z1, lati=16):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=lati, radius1=r, radius2=r, depth=z1 - z0,
                          matrix=Matrix.Translation((0, 0, (z0 + z1) / 2)))
    return bm

def rumore(P, freq, n=6, seme=0):
    """Rumore liscio a somma di onde, circa in [-1, 1]."""
    r = np.random.default_rng(seme); acc = np.zeros(len(P))
    for i in range(n):
        d = r.normal(size=3); d /= np.linalg.norm(d)
        f = freq * (0.6 + 0.8 * r.random()); acc += np.sin(2 * np.pi * f * (P @ d) + r.random() * 6.283)
    return acc / math.sqrt(n / 2)


_CELLE = {}
def celle(P, cella, seme=0, ottave=3):
    """Rumore a celle (griglia casuale interpolata, a ottave) sul piano XY, valori in -1..1. Per terreni e macchie:
    rumore() con n basso è fatto di poche onde piane e lascia righe o «lamiera ondulata» (thread degli attrezzi, 25/12)."""
    from scipy.ndimage import map_coordinates
    P = np.asarray(P, float); acc = np.zeros(len(P)); amp = 1.0; tot = 0.0
    for o in range(ottave):
        c = cella / (2 ** o); k = (seme, o, round(c, 5))
        if k not in _CELLE: _CELLE[k] = np.random.default_rng(seme * 7 + o).uniform(-1, 1, (int(6.0 / c) + 8, int(6.0 / c) + 8))
        G = _CELLE[k]; u = (P[:, 0] + 3.0) / c + 2; v = (P[:, 1] + 3.0) / c + 2
        acc += amp * map_coordinates(G, [u, v], order=3, mode="wrap"); tot += amp; amp *= 0.5
    return np.clip(acc / tot * 1.6, -1, 1)

def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def curvatura(o):
    me = o.data; P, N = leggi(o); n = len(P)
    E = np.empty(len(me.edges) * 2, dtype=np.int64); me.edges.foreach_get("vertices", E); E = E.reshape(-1, 2)
    Sm = np.zeros((n, 3)); C = np.zeros(n)
    np.add.at(Sm, E[:, 0], P[E[:, 1]]); np.add.at(Sm, E[:, 1], P[E[:, 0]]); np.add.at(C, E[:, 0], 1); np.add.at(C, E[:, 1], 1)
    el = np.linalg.norm(P[E[:, 0]] - P[E[:, 1]], axis=1).mean()
    k = ((Sm / np.maximum(C, 1)[:, None] - P) * N).sum(1) / el
    for _ in range(3):
        T = np.zeros(n); np.add.at(T, E[:, 0], k[E[:, 1]]); np.add.at(T, E[:, 1], k[E[:, 0]]); k = 0.5 * k + 0.5 * T / np.maximum(C, 1)
    return P, N, k

REG_SPIGOLI = {}
def spigoli_irregolari(o, ampiezza, seme, freq=6):
    """Alternanza di spigoli vivi e smussati a tratti (Nico 22/12): ~4 su 10 restano vivi, gli altri si arrotondano e si rovinano."""
    P, N, k = curvatura(o)
    largo = np.clip(-k * 6, 0, 1) ** 0.7; stretto = np.clip(-k * 15, 0, 1)
    r = rumore(P, freq, n=6, seme=seme)
    tratti = smooth(-0.15, 0.35, r)
    fine = 0.5 + 0.5 * np.clip(rumore(P, freq * 3.5, n=4, seme=seme + 1), -1, 1)
    scrivi(o, P - N * (ampiezza * (0.4 + 0.6 * K["usura"]) * tratti * (1.4 * largo + 0.5 * stretto * fine))[:, None])
    REG_SPIGOLI[o.name] = round(float((tratti < 0.05).mean()), 2)

# ---------------------------------------------------------------- pittura del legno (in coordinate locali, prima della posa)
def dipingi(o, asse, seme, extra=None, venatura=1.0, testa=True):
    """Venatura lungo la fibra (asse locale 0/1/2), sporco nei cavi, chiaro sugli spigoli consumati, teste più scure."""
    P, N, k = curvatura(o)
    r = np.random.default_rng(seme)
    u, v = [i for i in range(3) if i != asse]
    # centro del tronco d'origine fuori dal pezzo: anelli quasi paralleli = legno segato tangenziale
    # centro in diagonale: le due facce in vista mostrano entrambe le vene lungo la fibra
    cu, cv = r.choice([-1, 1]) * (0.05 + 0.05 * r.random()), r.choice([-1, 1]) * (0.05 + 0.05 * r.random())
    w = rumore(P * np.where(np.arange(3) == asse, 0.08, 1.0), 9, n=5, seme=seme + 3)
    rr = np.hypot(P[:, u] - cu, P[:, v] - cv) + 0.0011 * w
    anelli = 0.5 + 0.5 * np.sin(rr * 2 * np.pi / MAT["passo_anelli"])
    anelli = smooth(0.55, 0.95, anelli) * venatura
    macchia = smooth(-0.6, 0.9, rumore(P, 3.5, n=5, seme=seme + 5))          # zone più chiare/scure del legno
    c = COL["base"][None, :] * (1 - 0.18 * macchia[:, None]) + COL["chiaro"][None, :] * 0.18 * macchia[:, None]
    cv_ = MAT["contrasto_vena"]; c = c * (1 - cv_ * anelli[:, None]) + COL["vena"][None, :] * cv_ * anelli[:, None]
    if testa:   # legno di testa (normale lungo la fibra): più scuro, assorbe
        t = smooth(0.75, 0.95, np.abs(N[:, asse]))
        c = c * (1 - 0.55 * t[:, None]) + COL["testa"][None, :] * 0.55 * t[:, None]
    cav = np.clip(k * 7.0, 0, 1); usu = np.clip(-k * 5.5, 0, 1)
    c = c * (1 - 0.75 * cav[:, None]) + COL["sporco"][None, :] * 0.75 * cav[:, None]
    c = c * (1 - 0.6 * usu[:, None]) + COL["consumato"][None, :] * 0.6 * usu[:, None]
    if DORATURA:   # doratura (parte della scheda «regale»): oro sui rilievi e sugli spigoli, consumato dove si tocca
        oro = np.clip(-k * 9.0, 0, 1) ** 0.7
        c = c * (1 - 0.85 * oro[:, None]) + COL0["oro"][None, :] * 0.85 * oro[:, None]
    if extra: c = extra(P, N, c)
    at = o.data.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    at.data.foreach_set("color", np.concatenate([np.clip(c, 0, 1), np.ones((len(c), 1))], 1).ravel())

def mescola(c, mask, col, forza=1.0):
    m = (np.clip(mask, 0, 1) * forza)[:, None]; return c * (1 - m) + np.asarray(col)[None, :] * m

# ---------------------------------------------------------------- materiale unico: colore dei vertici + leggera grana
mat = bpy.data.materials.new("legno"); mat.use_nodes = True; nt = mat.node_tree
p = nt.nodes["Principled BSDF"]; p.inputs["Roughness"].default_value = 0.62
at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "Col"; nt.links.new(at.outputs["Color"], p.inputs["Base Color"])
nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 260; nz.inputs["Detail"].default_value = 4
bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.08
nt.links.new(nz.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs[0], p.inputs["Normal"])

mat_t = bpy.data.materials.new("tessuto"); mat_t.use_nodes = True; _p = mat_t.node_tree.nodes["Principled BSDF"]
_p.inputs["Roughness"].default_value = 0.88
_a = mat_t.node_tree.nodes.new("ShaderNodeAttribute"); _a.attribute_name = "Col"; mat_t.node_tree.links.new(_a.outputs["Color"], _p.inputs["Base Color"])

mat_o = bpy.data.materials.new("oggetto"); mat_o.use_nodes = True; _po = mat_o.node_tree.nodes["Principled BSDF"]
_po.inputs["Roughness"].default_value = 0.5
_ao = mat_o.node_tree.nodes.new("ShaderNodeAttribute"); _ao.attribute_name = "Col"; mat_o.node_tree.links.new(_ao.outputs["Color"], _po.inputs["Base Color"])

def _mat_colore(nome, **ingressi):
    """Materiale comune col colore dei vertici (attributo Col) e ingressi fissi del Principled; lo usano tutti i pezzi."""
    m = bpy.data.materials.new(nome); m.use_nodes = True; pr = m.node_tree.nodes["Principled BSDF"]
    a = m.node_tree.nodes.new("ShaderNodeAttribute"); a.attribute_name = "Col"
    m.node_tree.links.new(a.outputs["Color"], pr.inputs["Base Color"])
    for k, v in ingressi.items():
        if k == "emissione":                       # la fiamma prende il suo colore come luce
            m.node_tree.links.new(a.outputs["Color"], pr.inputs["Emission Color"]); pr.inputs["Emission Strength"].default_value = v
        elif k in pr.inputs: pr.inputs[k].default_value = v
    return m

# materie comuni oltre a legno, tessuto e oggetto: pezzo(..., materia="metallo"|"fiamma"|"corno", colore=...)
mat_metallo = _mat_colore("metallo", Metallic=1.0, Roughness=0.55)            # ferro battuto, latta, ottone: il colore dice quale
mat_fiamma = _mat_colore("fiamma", Roughness=1.0, emissione=6.0)               # fiamme, braci: emettono la loro tinta
mat_corno = _mat_colore("corno", Roughness=0.35, **{"Transmission Weight": 0.6}) # corno, pergamena oliata, vetro grezzo: lasciano passare luce
mat_terra = _mat_colore("terra", Roughness=0.95)                                # terra, paglia, foglie, fango: opachi (oggetto ha ruvido 0,5 e luccica)
MATERIE = {"tessuto": mat_t, "oggetto": mat_o, "metallo": mat_metallo, "fiamma": mat_fiamma, "corno": mat_corno, "terra": mat_terra}

def dipingi_oggetto(o, seme, colore, extra=None):
    """Oggetti sopra il tavolo (stoviglie, candele, pane): colore pieno, cavi più scuri, rilievi più chiari."""
    P, N, k = curvatura(o)
    c = np.repeat(np.asarray(colore, float)[None, :], len(P), 0)
    m = smooth(-0.8, 0.9, rumore(P, 30, n=3, seme=seme + 3)); c = c * (1 - 0.1 * m[:, None])
    cav = (np.clip(k * 6.0, 0, 1) * 0.6)[:, None]; ril = (np.clip(-k * 5.0, 0, 1) * 0.4)[:, None]
    c = c * (1 - cav) + c * 0.55 * cav; c = c * (1 - ril) + np.minimum(c * 1.6 + 0.03, 1) * ril
    if extra: c = extra(P, N, c)
    at = o.data.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    at.data.foreach_set("color", np.concatenate([np.clip(c, 0, 1), np.ones((len(c), 1))], 1).ravel())

def dipingi_tessuto(o, seme, extra=None):
    """Tessuto: colore della scheda, pieghe più scure nei cavi, lucido sui rilievi (velluto), disegno (quadri, righe, bordo)."""
    P, N, k = curvatura(o)
    m = smooth(-0.8, 0.9, rumore(P, 6, n=4, seme=seme + 7))                       # macchie lievi del colore
    c = TES["base"][None, :] * (1 - 0.12 * m[:, None]) + TES["chiaro"][None, :] * 0.12 * m[:, None]
    d = TES["disegno"]; ps = TES["passo"]
    if d == "quadri":
        q = (np.floor(P[:, 0] / ps) + np.floor(P[:, 1] / ps)) % 2
        c = mescola(c, q * 0.85, TES["scuro"], 1.0)
    elif d == "righe":
        c = mescola(c, smooth(0.35, 0.5, np.abs(((P[:, 0] / ps) % 1) - 0.5)), TES["scuro"], 0.8)
    cav = np.clip(k * 6.0, 0, 1); ril = np.clip(-k * 5.0, 0, 1)
    c = mescola(c, cav, TES["scuro"], 0.7)
    c = mescola(c, ril, TES["chiaro"], 0.25 + 0.5 * TES["lucido"])
    c = mescola(c, cav * 0.6, COL["sporco"], 0.25 * K["usura"])                  # sporco nelle pieghe
    if extra: c = extra(P, N, c)
    at = o.data.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    at.data.foreach_set("color", np.concatenate([np.clip(c, 0, 1), np.ones((len(c), 1))], 1).ravel())

pezzi = []
# ---------------------------------------------------------------- lavorazioni a fasi (anelli della catena, regole/catena.json)
# Ogni parte passa da quattro fasi: forma (smusso, rifusione, scostamenti di forma) · usura (spigoli a tratti, incisioni)
# · superficie (colore, venatura, sporco) · montaggio (posa al suo posto). Con DIFFERITO = True (lo imposta catena.py)
# pezzo() registra solo il lavoro e ogni anello esegue la sua fase su tutte le parti; altrimenti tutto subito, come prima.
DIFFERITO = False
LAVORI = []
DOPO = {}            # fase -> funzioni da eseguire a fine fase (es. fori dei cavicchi mancanti, che servono a parti già montate)
UNIONI = []          # (parte, [parti a cui si unisce]) per il controllo «ogni parte tocca ciò a cui si unisce»

def dopo(fase, fn):
    if DIFFERITO: DOPO.setdefault(fase, []).append(fn)
    else: fn()

def unisci(parte, *altre):
    """Dichiara a cosa si unisce una parte (nomi esatti o prefissi che finiscono con «*»)."""
    UNIONI.append((parte, list(altre)))

# modalità banco: rifusione più rada (VOXEL_SCALA, predefinita 1) al posto della decimazione dopo, che costa di più
VOXEL_SCALA = float(os.environ.get("VOXEL_SCALA") or (os.environ.get("VOXEL_BANCO", "2.5") if os.environ.get("MOTORE_BANCO") == "1" else "1"))
VOXEL_MAX = 0.0      # voxel più grande usato: il controllo dei contatti allarga la soglia di quanto la rifusione rada allontana i vertici
def _forma(L):
    o = L["o"]
    if L["smusso"]:
        b = o.modifiers.new("smusso", "BEVEL"); b.width = L["smusso"]; b.segments = 2; b.limit_method = "ANGLE"; applica(o)
    if L.get("foglio"):      # tessuto in foglio (tovaglia): spessore invece della rifusione, che chiuderebbe il foglio
        so = o.modifiers.new("spessore", "SOLIDIFY"); so.thickness = L["foglio"]; so.offset = 1.0; applica(o); o["foglio"] = 1
    elif L["voxel"]:         # voxel=None o 0: senza rifusione, il solido resta com'è (lamine sottili, ferri delle armi)
        global VOXEL_MAX; VOXEL_MAX = max(VOXEL_MAX, L["voxel"])
        r = o.modifiers.new("rifondi", "REMESH"); r.mode = "VOXEL"; r.voxel_size = L["voxel"] * VOXEL_SCALA; applica(o)
    if L["locale"]:
        P, N = leggi(o); scrivi(o, L["locale"](P.copy(), N))

def _usura(L):
    o = L["o"]
    if L["spigoli"]: spigoli_irregolari(o, L["spigoli"], L["seme"])
    if L["incidi"]:
        P, N = leggi(o); scrivi(o, L["incidi"](P.copy(), N))

def _superficie(L):
    if L.get("materia") == "tessuto": dipingi_tessuto(L["o"], L["seme"], L["extra"])
    elif L.get("materia") in ("oggetto", "metallo", "fiamma", "corno", "terra"): dipingi_oggetto(L["o"], L["seme"], L["colore"], L["extra"])
    else: dipingi(L["o"], L["asse"], L["seme"], L["extra"])

def _montaggio(L):
    o = L["o"]
    if L["posa"]: P, N = leggi(o); scrivi(o, L["posa"](P.copy()))
    o.data.materials.append(MATERIE.get(L.get("materia"), mat)); o.data.shade_smooth()

FASI = {"forma": _forma, "usura": _usura, "superficie": _superficie, "montaggio": _montaggio}

def esegui_fase(fase):
    for L in LAVORI: FASI[fase](L)
    for fn in DOPO.pop(fase, []): fn()

def pezzo(nome, bm, voxel, asse, smusso=0.002, locale=None, spigoli=0.0015, incidi=None, extra=None, posa=None, seme=None,
          materia="legno", foglio=None, colore=None):
    seme = (seme if seme is not None else (sum(map(ord, nome)) * 7) % 10007) + SEME * 7919
    me = bpy.data.meshes.new(nome); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(nome, me); bpy.context.scene.collection.objects.link(o)
    L = {"o": o, "voxel": voxel, "asse": asse, "smusso": smusso, "locale": locale, "spigoli": spigoli, "incidi": incidi,
         "extra": extra, "posa": posa, "seme": seme, "materia": materia, "foglio": foglio, "colore": colore}
    pezzi.append(o)
    if DIFFERITO: LAVORI.append(L)
    else:
        for f in ("forma", "usura", "superficie", "montaggio"): FASI[f](L)
    return o

def flesso(P, asse, lungo, ampiezza_u, ampiezza_v, u, v, L):
    """Scostamento di fattura: leggera curva (arco) lungo il pezzo. 0,2-0,6% della lunghezza (USU-L, usato al chiuso)."""
    t = (P[:, lungo] / L); arco = 4 * t * (1 - t) * K["asimmetria"]
    P[:, u] += ampiezza_u * arco; P[:, v] += ampiezza_v * arco
    return P


def tornio(profilo, lati=14):
    """Solido di rotazione attorno a Z locale da anelli (z, raggio): gambe e pioli torniti."""
    bm = bmesh.new(); prec = None; primi = None
    for (z, r) in profilo:
        vs = [bm.verts.new((r * math.cos(2 * math.pi * k / lati), r * math.sin(2 * math.pi * k / lati), z)) for k in range(lati)]
        if prec:
            for i in range(lati): bm.faces.new((prec[i], prec[(i + 1) % lati], vs[(i + 1) % lati], vs[i]))
        else: primi = vs
        prec = vs
    bm.faces.new(list(reversed(primi))); bm.faces.new(prec)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm

def tavola_forata(contorno, spessore, fori):
    """Tavola dal contorno (x, y) spessa lungo Z, con fori passanti (liste di poligoni (x, y)); booleana esatta, torna un bmesh."""
    def ogg(bm, nome):
        me = bpy.data.meshes.new(nome); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new(nome, me); bpy.context.scene.collection.objects.link(o); return o
    base = ogg(prisma(contorno, -spessore / 2, spessore / 2), "_tavola")
    for k, f in enumerate(fori):
        c = ogg(prisma(f, -spessore, spessore), f"_foro{k}")
        b = base.modifiers.new("foro", "BOOLEAN"); b.operation = "DIFFERENCE"; b.object = c; b.solver = "EXACT"; applica(base)
        bpy.data.objects.remove(c)
    bm = bmesh.new(); bm.from_mesh(base.data); bpy.data.objects.remove(base)
    return bm
