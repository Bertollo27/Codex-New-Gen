# Parti comuni degli edifici speciali del villaggio (chiesa, mulino, fucina, taverna, stalla e fienile), 25/12.
# Qui solo la STRUTTURA che serve a montare un edificio dai pezzi già fatti della libreria:
#   - trame delle murature (riusa muro.faccia e muro_facce: pietrame, pietra a corsi, conci, mattoni; tavolato nuovo);
#   - pareti a griglia con aperture vere (foro, ghiera di conci a raggiera, stipiti, strombatura), cantonali, strati;
#   - piani a griglia qualunque (contrafforti, cornici, soglie, tettoie), superfici girate (abside);
#   - pezzi presi dagli altri generatori come processi: tetto.py (falde, colmo), porta.py (battenti, ferri),
#     finestra.py (chiusura della luce), importati dal loro .blend senza copiarne il codice.
# I numeri stanno in regole/<edificio>.json (fonte per ogni numero); qui solo come si costruisce.
# Coordinate di un edificio: facciata (ovest) a x = 0, asse lungo +x (est), y di traverso, z in alto, suolo a z = 0.
import math, os, sys, json, glob, subprocess, tempfile, shutil
import numpy as np
from scipy.ndimage import gaussian_filter
QUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, QUI)
from muro import lin, smooth, vrum, faccia
import muro_facce as MF
from regole import CARTELLA_REGOLE, RICERCA, Regole

FM = json.load(open(os.path.join(CARTELLA_REGOLE, "muro.json"), encoding="utf-8"))["facce"]
def materiale(nome): return json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", nome + ".json"), encoding="utf-8"))
def pietre(): return sorted(glob.glob(os.path.join(CARTELLA_REGOLE, "materiali", "pietra-*.json")))
def srgb(c): return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.clip(c, 0, 1) ** (1 / 2.4) - 0.055)


# ============================================================ trame delle murature (U lungo, V alto, metri)
def parametri_pietra(seme, pietra):
    """Misure dei conci dalle regole del muro (stesse del pezzo muro, studio E2231)."""
    R = Regole("muro", seme); P = {k: R.misura(k) for k in ("concio_h", "concio_w_su_h", "giunto_su_h", "rilievo_su_h")}
    P["pietra"] = pietra; return P


def trama(tipo, Lx, Hx, seme, du, pietra, P=None, mattone=None, legno_mat=None):
    """Faccia di muratura del tipo dato: U, V, profondità (verso chi guarda), colore lineare, info (giunto, pid)."""
    U, V = np.meshgrid(np.arange(0, Lx + du / 2, du), np.arange(0, Hx + du / 2, du), indexing="ij")
    r = np.random.default_rng(seme); info = {}
    P = P or parametri_pietra(seme, pietra)
    if tipo in ("pietrame", "pietra_a_corsi"):
        dep, col = faccia(Lx, Hx, seme, P, du=du, corsi="irregolari" if tipo == "pietrame" else "filari", info=info)[2:]
        info["giunto"] = np.asarray(info.get("giunto", np.zeros(U.shape)))
    elif tipo == "conci_squadrati":
        dep, col, info = MF.pezzi(U, V, seme, pietra, MF.righe_conci(r, Lx, Hx, False, FM), 0.004, 0.003, 0.01, ruvido=0.0015)
    elif tipo == "mattoni":
        righe, _ = MF.righe_mattoni(r, Lx, Hx, "mattoni_a_fascia", FM)
        m = mattone or materiale("terracotta-mattone")
        dep, col, info = MF.pezzi(U, V, seme, dict(m, tinte_b=[[c * 0.8 for c in t] for t in m["tinte"]]), righe, 0.005, 0.0012, 0.004)
    elif tipo == "tavolato":
        dep, col, info = tavolato(U, V, seme, legno_mat or materiale("legno-abete"))
    else:
        raise ValueError(tipo)
    return U, V, dep, col, info


def tavolato(U, V, seme, LG, larghe=(0.18, 0.34), coprifili=True, eta=1.0):
    """Muro a tavole verticali (stalle, fienili, mulini): tavole di larghezza diversa, fessure scure, coprifilo sui giunti
    nelle tavole larghe, fibra lungo V, piede scurito e marcio, chiodi dei correnti a 0,4 m e a 2/3 dell'altezza."""
    from porta import legno
    r = np.random.default_rng(seme); L = U.max(); H = V.max()
    xs = [-r.uniform(0, 0.1)]
    while xs[-1] < L + 0.05: xs.append(xs[-1] + r.uniform(*larghe))
    xs = np.array(xs); k = np.clip(np.searchsorted(xs, U, side="right") - 1, 0, len(xs) - 2)
    a, b = xs[k], xs[k + 1]; bd = np.minimum(U - a, b - U)
    # ogni tavola un po' storta (bombata, imbarcata) e col suo tono; la fibra ricomincia a ogni tavola
    col = np.zeros(U.shape + (3,)); dep = np.zeros(U.shape)
    c_l, d_l = legno(U * 1.0 + k * 0.37, V, LG, seme, verticale=True, usura=1.0, eta=eta)
    tono = (0.82 + 0.3 * r.random(len(xs)))[k]
    col = c_l * tono[..., None]; dep = d_l * 0.5
    imb = r.normal(0, 0.004, len(xs))[k] * np.cos(np.pi * (U - (a + b) / 2) / (b - a + 1e-9)) ** 2
    dep = dep + imb + r.normal(0, 0.003, len(xs))[k]
    fes = smooth(0.006, 0.0015, bd); dep = dep - 0.012 * fes; col = col * (1 - 0.8 * fes[..., None])
    # testa delle tavole al piede: tagliata storta, marcia e scura sotto 0,3 m
    piede = smooth(0.35 + 0.1 * vrum(U.shape, 25, seme + 1), 0.0, V)
    col = col * (1 - 0.45 * piede[..., None]) + lin([0.12, 0.13, 0.08]) * 0.15 * piede[..., None]
    if coprifili:                                    # listelli sui giunti (coprifilo), larghi 5-7 cm
        cw = r.uniform(0.05, 0.07); dist = bd
        cp = dist < cw / 2
        c2, d2 = legno(U * 1.0 + 11.3, V, LG, seme + 7, verticale=True)
        dep = np.where(cp, 0.022 + d2 * 0.4 + 0.004 * smooth(cw / 2, cw / 2 - 0.006, dist), dep)
        col = np.where(cp[..., None], c2 * 0.9, col)
    for zc in (0.42, H * 0.66):                       # chiodi dei correnti interni
        for x in (xs[:-1] + xs[1:]) / 2:
            for dx in (-0.04, 0.04):
                sl, aa, bb = MF.finestra(U, V, x + dx, zc + r.normal(0, 0.006), 0.012)
                if sl is None: continue
                mm = aa * aa + bb * bb < 0.006 ** 2
                col[sl] = np.where(mm[..., None], lin([0.2, 0.12, 0.08]) * 0.6, col[sl]); dep[sl] = np.where(mm, dep[sl] + 0.002, dep[sl])
                ma = (aa * aa + bb * bb < 0.013 ** 2) & (bb < 0)                     # colatura di ruggine sotto il chiodo
                col[sl] = np.where((ma & ~mm)[..., None], col[sl] * 0.82, col[sl])
    return dep, col, {"giunto": fes, "pid": k, "bd": bd}


# ============================================================ aperture
def contorno(testata, w, h_imposta):
    """Cielo dell'apertura (stessa forma di porta.profilo): top(x) per |x| <= w/2, quota d'imposta, quota in chiave,
    centri degli archi per la ghiera."""
    from porta import profilo
    c = w / 2
    if testata == "tondo":
        return (lambda x: c + np.sqrt(np.maximum(c * c - np.asarray(x) ** 2, 0))), c, w, "tondo"
    nome = {"tutto_sesto": "arco_a_tutto_sesto", "acuto": "arco_a_sesto_acuto", "dritta": "architrave_dritto_di_pietra",
            "ribassato": "arco_ribassato"}.get(testata, testata)
    if nome == "arco_a_tutto_sesto": Hd = h_imposta + c
    elif nome == "arco_a_sesto_acuto": R = 1.7 * c; x0 = c - R; Hd = h_imposta + math.sqrt(R * R - x0 * x0)
    elif nome == "arco_ribassato": Hd = h_imposta + 0.22 * c
    else: Hd = h_imposta
    top, Hs, _ = profilo(nome, c, Hd)
    return top, Hs, Hd, nome


def dentro_apertura(X, Z, a):
    """Maschera dei punti dentro l'apertura a (x locale centrato, z dalla base del muro)."""
    c = a["w"] / 2; x = X - a["u"]
    if a.get("nome") == "tondo": return x * x + (Z - a["z"] - c) ** 2 <= c * c
    return (np.abs(x) <= c) & (Z >= a["z"]) & (Z <= a["z"] + a["top"](np.clip(x, -c, c)) - 0.0)


def anello_conci(X, Z, a, spessore, passo, seme):
    """Ghiera dell'arco: conci a raggiera fra il cielo dell'apertura e una curva parallela a «spessore»; chiave in alto.
    Restituisce maschera, pid (concio), distanza dal bordo del concio in metri."""
    c = a["w"] / 2; x = X - a["u"]; z = Z - a["z"]; Hs = a["Hs"]; nome = a["nome"]
    if nome == "tondo":                                          # oculo: anello intero di conci
        rr = np.hypot(x, z - c); th = np.arctan2(z - c, x) % (2 * math.pi)
        m = (rr >= c) & (rr <= c + spessore); n = max(6, int(round(2 * math.pi * (c + spessore / 2) / passo)))
        s_ = th / (2 * math.pi) * n; kk = np.floor(s_).astype(int) % n
        bd = np.minimum.reduce([rr - c, c + spessore - rr, (s_ - np.floor(s_)) * 2 * math.pi / n * rr, (np.ceil(s_) - s_) * 2 * math.pi / n * rr])
        return m, kk, bd
    if nome == "arco_a_sesto_acuto":
        R = 1.7 * c; x0 = c - R
        cx = np.where(x >= 0, x0, -x0); rr = np.hypot(x - cx, z - Hs); r0, r1 = R, R + spessore
        ang = np.arctan2(z - Hs, np.abs(x - cx) * np.sign(x + 1e-9) * np.sign(-cx + 1e-9) * -1)
        th = np.arctan2(z - Hs, np.where(x >= 0, x - cx, cx - x))            # 0 all'imposta, sale verso la chiave
        th_max = math.acos(-x0 / R)
        m = (rr >= r0) & (rr <= r1) & (z >= Hs) & (th >= 0) & (th <= th_max)
        n = max(3, int(round(th_max * (R + spessore / 2) / passo)))
        s = th / th_max * (n - 0.5); kk = np.floor(s).astype(int)
        pid = np.where(x >= 0, kk, 100 + kk)
        bd = np.minimum.reduce([rr - r0, r1 - rr, (s - kk) / (n - 0.5) * th_max * rr, (kk + 1 - s) / (n - 0.5) * th_max * rr])
        return m, pid, bd
    if nome in ("arco_a_tutto_sesto", "arco_ribassato"):
        if nome == "arco_ribassato":
            f = 0.22 * c; R = (c * c + f * f) / (2 * f); cz = Hs - (R - f)
        else: R = c; cz = Hs
        rr = np.hypot(x, z - cz); r0, r1 = R, R + spessore
        th = np.arctan2(z - cz, x)                                            # 0 a destra, pi a sinistra
        th0 = math.asin(min(1.0, (Hs - cz) / R)) if nome == "arco_ribassato" else 0.0
        m = (rr >= r0) & (rr <= r1) & (th >= th0) & (th <= math.pi - th0)
        span = math.pi - 2 * th0
        n = max(3, int(round(span * (R + spessore / 2) / passo))); n += (n + 1) % 2            # dispari: chiave al centro
        s = (th - th0) / span * n; kk = np.clip(np.floor(s).astype(int), 0, n - 1)
        bd = np.minimum.reduce([rr - r0, r1 - rr, (s - kk) / n * span * rr, (kk + 1 - s) / n * span * rr])
        return m, kk, bd
    # architrave dritto: un blocco solo (o due) sopra il vano, che sporge di lato
    sp = spessore; m = (z >= Hs) & (z <= Hs + sp) & (np.abs(x) <= c + sp * 0.9)
    bd = np.minimum.reduce([z - Hs, Hs + sp - z, c + sp * 0.9 - np.abs(x)])
    return m, np.zeros(X.shape, int), bd


def stipiti(X, Z, a, larghi, alti, seme):
    """Conci degli stipiti ai lati del vano fino all'imposta: lunghi e corti alternati (ammorsati nella muratura)."""
    r = np.random.default_rng(seme); c = a["w"] / 2; x = X - a["u"]; z = Z - a["z"]
    m = np.zeros(X.shape, bool); pid = np.zeros(X.shape, int); bd = np.zeros(X.shape)
    zz, i = 0.0, 0
    while zz < a["Hs"] - 0.02:
        h = min(r.uniform(*alti), a["Hs"] - zz)
        for lato in (-1, 1):
            lw = r.uniform(*larghi) * (1.0 if (i + (lato > 0)) % 2 == 0 else 0.62)
            q = (z >= zz) & (z < zz + h) & (lato * x >= c) & (lato * x <= c + lw)
            m |= q; pid = np.where(q, i * 2 + (lato > 0), pid)
            bd = np.where(q, np.minimum.reduce([z - zz, zz + h - z, lato * x - c, c + lw - lato * x]), bd)
        zz += h; i += 1
    return m, pid, bd


# ============================================================ maglie in Blender

def lastra_rada(nome, U, V, dep, col, posa, passo=4, maschera=None, ruvido=0.88, metallo=0.0, normali=True, forza=0.65, tex_max=None):
    """Come porta.lastra, ma la maglia si fa a passo rado (un vertice ogni «passo» pixel) invece di sfoltire una maglia
    piena (lo sfoltimento di un milione di quadrati costava 70 s a parete); colore e dettaglio fine restano a piena
    risoluzione nelle immagini. Bordi della maschera (fori, timpano) esatti: i vertici fuori dalla maschera delle celle
    tenute si spostano sul pixel buono più vicino."""
    import bpy
    from muro import immagine
    from scipy.ndimage import distance_transform_edt
    nu, nv = U.shape; du_ = abs(U[1, 0] - U[0, 0]) if nu > 1 else 0.005
    dep_s = gaussian_filter(dep, 0.8)
    iu = np.unique(np.r_[np.arange(0, nu, passo), nu - 1]); iv = np.unique(np.r_[np.arange(0, nv, passo), nv - 1])
    IU, IV = np.meshgrid(iu, iv, indexing="ij")
    if maschera is not None:
        _, (ni, nj) = distance_transform_edt(~maschera, return_indices=True)
        dentro = maschera[IU, IV]
        c = dentro[:-1, :-1] | dentro[1:, :-1] | dentro[1:, 1:] | dentro[:-1, 1:]
        # una cella con un solo angolo dentro diventerebbe una scheggia: la tengo se almeno metà dei suoi pixel sono buoni
        frac = np.zeros(c.shape)
        cs = np.cumsum(np.cumsum(np.pad(maschera.astype(float), ((1, 0), (1, 0))), 0), 1)
        a0, a1, b0, b1 = IU[:-1, :-1], IU[1:, 1:] + 1, IV[:-1, :-1], IV[1:, 1:] + 1
        frac = (cs[a1, b1] - cs[a0, b1] - cs[a1, b0] + cs[a0, b0]) / ((a1 - a0) * (b1 - b0))
        c &= frac > 0.08
        JU, JV = np.where(dentro, IU, ni[IU, IV]), np.where(dentro, IV, nj[IU, IV])
    else:
        c = np.ones((len(iu) - 1, len(iv) - 1), bool); JU, JV = IU, IV
    Us, Vs = U[JU, JV], V[JU, JV]; Ds = dep_s[JU, JV]
    P = posa(Us, Vs, Ds).reshape(-1, 3)
    idx = np.arange(Us.size).reshape(Us.shape)
    q = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1)[c].reshape(-1, 4)
    if len(q) == 0: return None
    usati = np.unique(q); nuovo = -np.ones(Us.size, int); nuovo[usati] = np.arange(len(usati)); q2 = nuovo[q]
    me = bpy.data.meshes.new(nome)
    me.vertices.add(len(usati)); me.vertices.foreach_set("co", P[usati].ravel())
    me.loops.add(q2.size); me.loops.foreach_set("vertex_index", q2.ravel())
    me.polygons.add(len(q2)); me.polygons.foreach_set("loop_start", np.arange(0, q2.size, 4)); me.polygons.foreach_set("loop_total", np.full(len(q2), 4))
    me.update()
    uu = ((Us - U.min()) / (np.ptp(U) + 1e-9)).ravel(); vv = ((Vs - V.min()) / (np.ptp(V) + 1e-9)).ravel()
    me.uv_layers.new(name="UV").data.foreach_set("uv", np.stack([uu[q.ravel()], vv[q.ravel()]], -1).ravel())
    k = 1
    if tex_max and max(nu, nv) > tex_max: k = int(math.ceil(max(nu, nv) / tex_max))
    cimg = col[::k, ::k] if k > 1 else col
    img = immagine(nome, srgb(cimg), True)
    m = bpy.data.materials.new(nome); m.use_nodes = True; nt = m.node_tree; p = nt.nodes["Principled BSDF"]
    p.inputs["Roughness"].default_value = ruvido; p.inputs["Metallic"].default_value = metallo
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = img; nt.links.new(tx.outputs["Color"], p.inputs["Base Color"])
    if normali:
        fine = dep - gaussian_filter(dep, max(passo * 1.2, 0.015 / du_))
        gu, gv = np.gradient(gaussian_filter(fine, 1.0), du_)
        nn = np.stack([-gu, -gv, np.ones_like(gu)], -1); nn /= np.linalg.norm(nn, axis=-1, keepdims=True)
        tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = immagine(nome + "_n", (nn * 0.5 + 0.5)[::k, ::k], False)
        nm = nt.nodes.new("ShaderNodeNormalMap"); nm.uv_map = "UV"; nm.inputs["Strength"].default_value = forza
        nt.links.new(tn.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], p.inputs["Normal"])
    me.materials.append(m)
    o = bpy.data.objects.new(nome, me); bpy.context.scene.collection.objects.link(o)
    o.data.shade_smooth(); return o

def passo_da(U, ridotto):
    """Passo della maglia rada in pixel: circa 2,5 cm sulle grandi superfici, più fitto sui pezzi piccoli."""
    du_ = abs(U[1, 0] - U[0, 0]) if U.shape[0] > 1 else 0.006
    if ridotto is not None and ridotto >= 1: return 1
    return int(max(1, round(0.024 / du_)))


def piano(nome, O, ex, ey, U, V, dep, col, ridotto, maschera=None, ruvido=0.88, metallo=0.0, normali=True, forza=0.65):
    """Griglia (U, V) in metri su un piano O + U·ex + V·ey, spostata di «dep» lungo n = ex × ey (verso chi guarda)."""
    O, ex, ey = (np.asarray(v, float) for v in (O, ex, ey)); n = np.cross(ex, ey)
    posa = lambda U_, V_, d: O + U_[..., None] * ex + V_[..., None] * ey + d[..., None] * n
    return lastra_rada(nome, U, V, dep, col, posa, passo=passo_da(U, ridotto), maschera=maschera, ruvido=ruvido, metallo=metallo, normali=normali, forza=forza)


def superficie(nome, posa, U, V, dep, col, ridotto, maschera=None, ruvido=0.88, normali=True):
    """Griglia su una superficie qualunque (posa(U, V, dep) -> punti), es. il muro tondo dell'abside."""
    return lastra_rada(nome, U, V, dep, col, posa, passo=passo_da(U, ridotto), maschera=maschera, ruvido=ruvido, normali=normali)


def importa(blend, tieni, scarta=(), sposta=(0, 0, 0), ruota_z=0.0, prefisso=""):
    """Prende gli oggetti di un .blend di un altro generatore (copia locale prima: sulla cartella di rete il .blend
    appena scritto a volte non si apre). tieni/scarta: inizi dei nomi. Restituisce gli oggetti collegati alla scena."""
    import bpy, time
    from mathutils import Matrix
    loc = os.path.join(tempfile.mkdtemp(), "pezzo.blend")
    for _ in range(30):
        try: shutil.copy(blend, loc); break
        except OSError: time.sleep(1)
    with bpy.data.libraries.load(loc) as (src, dst):
        dst.objects = [n for n in src.objects if any(n.startswith(t) for t in tieni) and not any(n.startswith(s) for s in scarta)]
    M = Matrix.Translation(sposta) @ Matrix.Rotation(ruota_z, 4, "Z"); out = []
    for o in dst.objects:
        if o is None: continue
        bpy.context.scene.collection.objects.link(o)
        # matrix_world di un oggetto appena caricato non è ancora calcolata (identità): si parte da posizione,
        # rotazione (anche a quaternioni) e scala salvate, cioè matrix_basis (gli oggetti dei generatori non hanno genitori)
        o.matrix_world = M @ o.matrix_basis
        if prefisso: o.name = prefisso + o.name
        out.append(o)
    return out


def ingombro(oggetti):
    """Scatola [min, max] in coordinate del mondo di un gruppo di oggetti."""
    pts = []
    for o in oggetti:
        if o.type != "MESH": continue
        M = np.array(o.matrix_world); v = np.array([vv.co for vv in o.data.vertices])
        if len(v): pts.append(v @ M[:3, :3].T + M[:3, 3])
    p = np.concatenate(pts); return p.min(0), p.max(0)


def lancia(script, seme, cartella, schede, env_extra=None):
    """Lancia un generatore della libreria (script a sé) e aspetta. Restituisce il suo registro json."""
    nome = os.path.splitext(os.path.basename(script))[0]
    r = subprocess.run([sys.executable, os.path.join(QUI, script), str(seme), cartella], capture_output=True, text=True,
                       env={**os.environ, "SCHEDE": json.dumps(schede), **(env_extra or {})})
    if r.returncode: raise RuntimeError(f"{script} {seme}: " + r.stdout[-800:] + r.stderr[-2000:])
    return json.load(open(os.path.join(cartella, nome + ".json"), encoding="utf-8"))


def tetto(seme, cartella, forma, copertura, L, P, H, scelte=None):
    """Tetto dal generatore dei tetti sopra un corpo L × P con muri alti H, centrato nell'origine, colmo lungo x.
    Se tetto.py accetta già pianta e altezza da fuori (SCHEDE lungo/profondo/muri_alti, solo_tetto) le passa così;
    altrimenti fissa il campo del corpo in una copia delle regole del tetto (stesse regole, campo chiuso sulle misure)."""
    sc = {"forma": forma, "copertura": copertura, "attorno": "niente", **(scelte or {})}
    src = open(os.path.join(QUI, "tetto.py"), encoding="utf-8").read()
    if '"solo_tetto"' in src and '"muri_alti"' in src:
        j = lancia("tetto.py", seme, cartella, {**sc, "lungo": L, "profondo": P, "muri_alti": H, "solo_tetto": True})
        return j
    tmp = tempfile.mkdtemp(prefix="regole-tetto-")
    for f in os.listdir(CARTELLA_REGOLE):
        if f != "tetto.json": os.symlink(os.path.join(os.path.abspath(CARTELLA_REGOLE), f), os.path.join(tmp, f))
    T = json.load(open(os.path.join(CARTELLA_REGOLE, "tetto.json"), encoding="utf-8"))
    cp = dict(T["corpo_per_forma"][forma]); cp.update({"L": [L, L], "P": [P, P], "H": [H, H]}); T["corpo_per_forma"][forma] = cp
    json.dump(T, open(os.path.join(tmp, "tetto.json"), "w"), ensure_ascii=False)
    lanciatore = os.path.join(tmp, "lancia_tetto.py")
    open(lanciatore, "w").write(
        "import sys, runpy\nsys.path.insert(0, %r)\nimport regole, schede\nregole.CARTELLA_REGOLE = %r\nschede.CARTELLA_REGOLE = %r\n"
        "sys.argv = [%r] + sys.argv[1:]\nrunpy.run_path(%r, run_name='__main__')\n" % (QUI, tmp, tmp, os.path.join(QUI, "tetto.py"), os.path.join(QUI, "tetto.py")))
    r = subprocess.run([sys.executable, lanciatore, str(seme), cartella], capture_output=True, text=True, env={**os.environ, "SCHEDE": json.dumps(sc)})
    if r.returncode: raise RuntimeError("tetto: " + r.stdout[-800:] + r.stderr[-2000:])
    return json.load(open(os.path.join(cartella, "tetto.json"), encoding="utf-8"))


TETTO_TIENI = ("falda", "testa", "Cylinder", "colmo", "cresta", "tavola", "bordo", "comignolo", "pietra", "sasso", "pertica", "Icosphere", "Cube.0")
TETTO_SCARTA = ("muro", "timpano", "vicino", "Cube", "abbaino", "ala_muro", "parete")


# ============================================================ una parete con le sue aperture
class Muratura:
    """Tutto ciò che serve per vestire le pareti di un edificio in modo coerente: tipo, pietra, misure dei conci,
    finitura, strati (muschio, umido, colature, edera), pietra chiara degli stipiti e dei cantonali."""
    def __init__(self, tipo, pietra, seme, finitura="a_vista", strati=(), cantonali=False, pietra_taglio=None,
                 legno_mat=None, du=0.006, eta=1.0, umido=0.35):
        self.tipo, self.pietra, self.seme, self.finitura = tipo, pietra, seme, finitura
        self.strati = set(strati); self.cantonali = cantonali; self.du = du; self.eta = eta; self.umido = umido
        self.legno = legno_mat
        self.taglio = pietra_taglio or dict(pietra, tinte=[[min(1, c * 1.1) for c in t] for t in pietra["tinte"]])
        self.P = parametri_pietra(seme, pietra)


BICROMIA = {"attiva": False, "scura": None}
def muschio(U, V, dep, col, seme, giunto, nord=0.5):
    """Licheni e muschio come sui muri delle chiese vere (foto di riferimento: muri di pietra e scialbo con licheni crostosi):
    i licheni sono rosette tonde da 1 a 8 cm, sparse a nuvole (più fitte in alto, sotto la gronda e sul lato nord), grigio-verdi
    pallide, qualcuna giallo-arancio (Xanthoria) o grigio scura; il muschio verde scuro sta solo al piede e nei giunti bassi,
    con un velo d'alghe verdastro dove l'acqua risale. Le chiazze larghe di prima sembravano una mimetica: tolte."""
    from scipy.spatial import cKDTree
    r = np.random.default_rng(seme); du_ = abs(float(U[1, 0] - U[0, 0])) if U.shape[0] > 1 else 0.006
    u0, u1, v0, v1 = float(U.min()), float(U.max()), float(V.min()), float(V.max()); area = (u1 - u0) * (v1 - v0)
    def dens(uu, vv):                                            # nuvole di licheni: rumore largo + più in alto e a nord
        k = np.clip(((uu - u0) / max(u1 - u0, 1e-6) * (U.shape[0] - 1)).astype(int), 0, U.shape[0] - 1)
        j = np.clip(((vv - v0) / max(v1 - v0, 1e-6) * (U.shape[1] - 1)).astype(int), 0, U.shape[1] - 1)
        return np.clip(F[k, j], 0, 1)
    F = np.clip(0.55 * vrum(U.shape, max(2, int(0.9 / du_)), seme + 1) + 0.25 * vrum(U.shape, max(2, int(0.25 / du_)), seme + 2)
                + 0.35 * smooth(v0 + 0.45 * (v1 - v0), v1, V) + 0.4 * nord - 0.15, 0, 1) ** 1.4
    n = int(area * (55 + 90 * nord))
    pu = r.uniform(u0, u1, n * 3); pv = r.uniform(v0, v1, n * 3); keep = r.random(n * 3) < dens(pu, pv)
    pu, pv = pu[keep][:n], pv[keep][:n]
    if len(pu) > 3:
        rad = np.clip(r.lognormal(math.log(0.018), 0.55, len(pu)), 0.006, 0.08)
        specie = r.choice(3, len(pu), p=[0.72, 0.16, 0.12])
        tinte = lin(np.array([[0.70, 0.72, 0.62], [0.80, 0.60, 0.24], [0.36, 0.37, 0.34]]))
        T = cKDTree(np.c_[pu, pv]); d, i = T.query(np.stack([U.ravel(), V.ravel()], -1), k=1, distance_upper_bound=0.09, workers=-1)
        ok = np.isfinite(d); i = np.where(ok, i, 0); d = np.where(ok, d, 9.0)
        ang = np.arctan2(V.ravel() - pv[i], U.ravel() - pu[i])
        lobi = 1 + 0.12 * np.sin(7 * ang + i * 1.7) + 0.05 * vrum(U.shape, 3, seme + 3).ravel()   # bordo a lobi
        q = (d / (rad[i] * lobi)).reshape(U.shape)
        l = smooth(1.0, 0.82, q) * (1 - 0.6 * giunto)            # nei giunti il lichene non attacca
        anello = smooth(0.55, 0.85, q) * l                         # bordo più chiaro, centro più vecchio e scuro
        tc = tinte[specie[i]].reshape(U.shape + (3,)) * (0.92 + 0.12 * anello[..., None])
        col = col * (1 - 0.78 * l[..., None]) + tc * 0.78 * l[..., None]; dep = dep + 0.0012 * l
    # muschio al piede e nei giunti bassi, velo d'alghe dove l'acqua risale
    piede = smooth(0.55 + 0.35 * nord + 0.25 * vrum(U.shape, max(2, int(0.4 / du_)), seme + 4), 0.0, V - v0)
    mm = np.clip(piede * (0.12 + 0.88 * giunto) * smooth(-0.3, 0.6, vrum(U.shape, max(2, int(0.03 / du_)), seme + 5) + 0.5 * vrum(U.shape, max(2, int(0.3 / du_)), seme + 7)), 0, 1)
    verde = lin(np.array([0.22, 0.29, 0.10])) * (0.75 + 0.4 * vrum(U.shape, max(2, int(0.02 / du_)), seme + 6))[..., None]
    col = col * (1 - 0.85 * mm[..., None]) + verde * 0.85 * mm[..., None]; dep = dep + 0.004 * mm
    alghe = smooth(1.1 + 0.4 * nord, 0.0, V - v0) * 0.28
    col = col * (1 - alghe[..., None] * (1 - lin(np.array([0.62, 0.68, 0.52]))))
    return dep, col


def _blocchi(U, V, m, pid, bd, mat, seme, dep, col, sporgi=0.0, giunto=0.004, smusso=0.012, rilievo=0.004):
    """Dipinge pezzi tagliati (conci, stipiti) dentro la maschera m sopra la faccia. Con BICROMIA attiva (conci bicromi del
    romanico toscano) i pezzi pari prendono la pietra scura."""
    from pavimento import tessere
    if not m.any(): return dep, col
    alt = np.zeros(U.shape, bool)
    if BICROMIA["attiva"] and BICROMIA["scura"] is not None:
        mat = dict(mat, tinte_b=BICROMIA["scura"]["tinte"]); alt = (np.where(m, pid, 0) % 2 == 0)
    d2, c2 = tessere(U, V, seme, mat, np.where(m, pid, 0), np.where(m, bd, 1.0), alt, giunto,
                     np.zeros(U.shape), 0.0, rilievo=rilievo, smusso=smusso)
    base = np.where(m, np.maximum(gaussian_filter(dep, 6), 0) + sporgi, 0)
    return np.where(m, base + d2, dep), np.where(m[..., None], c2, col)


def parete(nome, A, B, z0, alto, M, aperture=(), spesso=0.7, seme=1, interno=True, interno_trama=False,
           teste=(False, False), salva_extra=None, du=None, ridotto=None, decori=None, arco=None, testa=False):
    """Parete esterna di un edificio da A a B (punti 2D della faccia esterna; l'esterno sta alla DESTRA andando da A a B),
    base a quota z0, cielo alto(u) (es. timpano). aperture: dict u, z (davanzale sopra z0), w, testata, h (imposta),
    spalla ("dritta" | "strombata"), rapporto (larghezza dentro / fuori), ghiera (spessore dei conci dell'arco),
    ordini (archi rientranti, solo portali), lunetta (bool). teste: cantonali all'inizio/alla fine.
    Restituisce gli oggetti e le aperture complete (con top, Hs, Hd) per montarci porte e finestre."""
    du = du or M.du
    if arco is not None:                                         # muro tondo (abside): centro, raggio esterno, angoli
        C_, Ra, th0, th1 = np.asarray(arco[0], float), float(arco[1]), float(arco[2]), float(arco[3])
        A = C_ + Ra * np.array([math.cos(th0), math.sin(th0)]); B = A + np.array([1e-3, 0])
        Lw = Ra * (th1 - th0); t = np.array([-math.sin(th0), math.cos(th0)])
    else:
        A, B = np.asarray(A, float), np.asarray(B, float); t = B - A; Lw = float(np.linalg.norm(t)); t = t / Lw
    n = np.array([t[1], -t[0]])                                  # esterno a destra
    us = np.linspace(0, Lw, 200); Hmax = float(np.max(alto(us))) + 0.01
    r = np.random.default_rng(seme)
    U, V, dep, col, info = trama(M.tipo, Lw, Hmax, seme, du, M.pietra, M.P, legno_mat=M.legno)
    giunto = np.asarray(info.get("giunto", np.zeros(U.shape))) * np.ones(U.shape)
    ap = []
    for a in aperture:
        a = dict(a); top, Hs, Hd, nm = contorno(a.get("testata", "tutto_sesto"), a["w"], a["h"])
        a.update(top=lambda x, top=top, z=a["z"]: top(x), Hs=Hs, Hd=Hd, nome=nm); ap.append(a)
    foro = np.zeros(U.shape, bool); salva = np.zeros(U.shape, bool)
    pietra_taglio = M.taglio if M.tipo != "tavolato" else None
    for k, a in enumerate(ap):
        # ordini: archi rientranti di passo «passo_ordini» (portali romanici). Gradino k (1 = esterno) largo
        # w + 2·(no-k+1)·passo, rientrato di k·passo; dentro all'ultimo il vano vero. Ogni gradino ha i suoi conci
        # (a raggiera nell'arco, stipiti a filari sotto l'imposta); lo zig-zag sull'esterno se «zig_zag».
        no = int(a.get("ordini", 0)); passo_o = a.get("passo_ordini", 0.14); a["rientro"] = no * passo_o * 0.9
        larg = [a["w"] + 2 * (no - k + 1) * passo_o for k in range(1, no + 1)] + [a["w"]]
        for k in range(1, no + 1):
            ao = dict(a, w=larg[k - 1]); top, Hs, Hd, nm = contorno(a.get("testata", "tutto_sesto"), ao["w"], a["h"]); ao.update(top=top, Hs=Hs, Hd=Hd, nome=nm)
            ai = dict(a, w=larg[k]); top2, Hs2, Hd2, nm2 = contorno(a.get("testata", "tutto_sesto"), ai["w"], a["h"]); ai.update(top=top2, Hs=Hs2, Hd=Hd2, nome=nm2)
            m_o = dentro_apertura(U, V, ao) & ~dentro_apertura(U, V, ai)
            if pietra_taglio is not None:
                mg, pg, bg = anello_conci(U, V, ai, passo_o * 1.0001, 0.2, seme + 30 + k); mg &= m_o
                xx = U - a["u"]; zz = V - a["z"]
                mj = m_o & ~mg; pj = np.floor(zz / 0.3).astype(int) * 2 + (xx > 0); bj = np.minimum(zz % 0.3, 0.3 - zz % 0.3)
                bj = np.minimum(bj, np.minimum(np.abs(np.abs(xx) - ai["w"] / 2), np.abs(np.abs(xx) - ao["w"] / 2)))
                pm = np.where(mg, pg + 1000 * k, pj + 3000 * k); bm_ = np.where(mg, bg, bj)
                dep, col = _blocchi(U, V, m_o, pm, bm_, pietra_taglio, seme + 40 + k, dep, col)
                if a.get("zig_zag") and k == 1:                       # zig-zag (chevron) sull'ordine esterno, nell'arco
                    rr = np.hypot(xx, zz - ai["Hs"]); th = np.arctan2(zz - ai["Hs"], xx)
                    zig = np.abs(((th * (ao["w"] / 2) / 0.09) % 2) - 1)
                    rel = smooth(0.22, 0.0, np.abs((rr - ai["w"] / 2) / passo_o - 0.25 - 0.5 * zig)) * mg
                    dep = dep + 0.02 * rel; col = col * (1 - 0.25 * rel[..., None]) + 0.25 * rel[..., None] * np.minimum(col * 1.4, 1)
            dep = np.where(m_o, dep - k * passo_o * 0.9, dep)
            salva |= m_o
        if no:                                                      # la ghiera e gli stipiti stanno fuori dal gradino esterno
            ae = dict(a, w=larg[0]); top, Hs, Hd, nm = contorno(a.get("testata", "tutto_sesto"), ae["w"], a["h"]); ae.update(top=top, Hs=Hs, Hd=Hd, nome=nm)
        else: ae = a
        m = dentro_apertura(U, V, a); foro |= m
        if pietra_taglio is not None and a.get("ghiera", 0) > 0:
            mg, pg, bg = anello_conci(U, V, ae, a["ghiera"], a.get("passo_conci", 0.22), seme + 10 + k)
            mg &= ~foro & ~salva
            if a.get("lunetta"):                                   # architrave + lunetta sotto l'arco di scarico
                pass
            dep, col = _blocchi(U, V, mg, pg, bg, pietra_taglio, seme + 11 + k, dep, col,
                                sporgi=a.get("sporgi_ghiera", 0.0))
            salva |= mg
        if pietra_taglio is not None and a.get("stipiti", True) and a["Hs"] > 0.3:
            ms, ps, bs = stipiti(U, V, ae, a.get("stipite_largo", (0.22, 0.38)), a.get("stipite_alto", (0.22, 0.34)), seme + 20 + k)
            ms &= ~foro & ~salva
            dep, col = _blocchi(U, V, ms, ps + 500, bs, pietra_taglio, seme + 21 + k, dep, col)
            salva |= ms
        if a.get("davanzale") and pietra_taglio is not None:     # soglia/davanzale di pietra sotto la finestra
            xx = U - a["u"]; zz = V - a["z"]; md = (np.abs(xx) <= a["w"] / 2 + 0.08) & (zz < 0) & (zz > -0.11)
            dep, col = _blocchi(U, V, md, np.zeros(U.shape, int) + 900 + k, np.minimum(-zz, 0.11 + zz), pietra_taglio, seme + 29 + k, dep, col, sporgi=0.035)
            salva |= md
        if a.get("lunetta"):
            # lunetta: campo liscio rientrato fra l'architrave e l'arco di scarico (portale «architrave e lunetta»)
            c = a["w"] / 2 + 0.25; xx = U - a["u"]; zz = V - a["z"] - a["Hs"] - 0.3
            ml = (zz >= 0) & (xx * xx + zz * zz <= c * c)
            dep = np.where(ml, -0.06 + 0.002 * vrum(U.shape, 9, seme + 5), dep)
            col = np.where(ml[..., None], lin(np.array(M.taglio["tinte"][0])) * (0.92 + 0.08 * vrum(U.shape, 20, seme + 6))[..., None], col)
            if a.get("affresco"):
                f = smooth(c * 0.95, c * 0.85, np.hypot(xx, zz)) * (zz > 0.03)
                tint = lin([0.55, 0.22, 0.14]) * (0.7 + 0.3 * vrum(U.shape, 40, seme + 7)[..., None])
                sb = np.clip(0.55 + 0.35 * vrum(U.shape, 15, seme + 8), 0, 1)[..., None] * f[..., None]
                fig = (np.abs(xx) < 0.12 * c) & (zz < c * 0.75)
                tint = np.where(fig[..., None], lin([0.78, 0.7, 0.55]), tint)
                col = col * (1 - sb) + tint * sb
            mg, pg, bg = anello_conci(U, V, dict(a, w=2 * c, h=a["Hs"] + 0.3, Hs=a["Hs"] + 0.3, nome="arco_a_tutto_sesto"), 0.24, 0.22, seme + 12 + k)
            dep, col = _blocchi(U, V, mg, pg + 700, bg, M.taglio, seme + 13 + k, dep, col)
            salva |= ml | mg
    if M.cantonali and M.tipo not in ("tavolato",):
        for lato, on in enumerate(teste):
            if not on: continue
            reg, cd, cc = MF.cantonali(U, V, Lw, Hmax, seme + 50 + lato, M.taglio, FM)
            reg = reg & ((U < Lw / 2) if lato == 0 else (U >= Lw / 2))
            dep = np.where(reg, cd, dep); col = np.where(reg[..., None], cc, col); salva |= reg
    if salva_extra is not None: salva |= salva_extra(U, V)
    if decori: dep, col, salva = decori(U, V, dep, col, salva)
    # finitura e strati
    if M.finitura in ("scialbo_di_calce", "intonaco") and M.tipo != "tavolato":
        colore = FM["intonaci"]["scialbo_di_calce"] if M.finitura == "scialbo_di_calce" else FM["intonaci"]["intonaco_dipinto"]
        if M.finitura == "intonaco":
            d2, c2 = MF.intonaca(U, V, dep, col, seme + 60, colore, r.uniform(*FM["intonaco_spesso"]),
                                 0.45 if "intonaco_caduto" in M.strati else 0.06 * M.eta, salva)
        else:
            d2, c2 = MF.scialbo(U, V, dep, col, seme + 60, colore, 0.6 if "intonaco_caduto" in M.strati else 0.25)
        dep = np.where(salva, dep, d2); col = np.where(salva[..., None], col, c2)
    elif "intonaco_caduto" in M.strati and M.tipo != "tavolato":
        d2, c2 = MF.intonaca(U, V, dep, col, seme + 60, FM["intonaci"]["scialbo_di_calce"], 0.008, 0.85, salva)
        dep = np.where(salva, dep, d2); col = np.where(salva[..., None], col, c2)
    if "muschio_e_licheni" in M.strati: dep, col = muschio(U, V, dep, col, seme + 61, giunto, M.nord if hasattr(M, "nord") else 0.5)
    # colature: sotto davanzali e ghiere l'acqua lascia righe scure; dalla gronda una fascia più scura
    for a in ap:
        xx = U - a["u"]; zz = V - a["z"]
        cl = smooth(a["w"] / 2 + 0.06, a["w"] / 2 - 0.05, np.abs(xx)) * smooth(-1.6 - 0.6 * vrum(U.shape, 60, seme + 70), 0.0, zz) * (zz < 0)
        cl = cl * (0.6 + 0.4 * np.clip(MF.vrum_a(U.shape, 3, 120, seme + 71), -1, 1))
        col = col * (1 - 0.22 * M.eta * cl[..., None])
    gr = smooth(0.9 + 0.3 * vrum(U.shape, 80, seme + 72), 0.0, alto(U[:, :1]) - V) * (alto(U[:, :1]) - V >= 0)
    col = col * (1 - 0.16 * M.eta * gr[..., None])
    if M.umido > 0:
        pie = smooth(M.umido + 0.08 * vrum(U.shape, 60, seme + 73), 0.0, V); col = col * (1 - 0.32 * pie[..., None])
    if "edera" in M.strati: dep, col = MF.edera(U, V, Lw, Hmax, dep, col, seme + 74, FM)
    cielo = V <= alto(U)
    mask = cielo & ~foro
    O = np.array([A[0], A[1], z0]); ex = np.array([t[0], t[1], 0.0]); ey = np.array([0, 0, 1.0])
    # n esterno = ex × ey? ex × ez = (t1, -t0, 0) = n: la faccia guarda fuori
    area = Lw * Hmax; rid = ridotto or float(np.clip(60000 / max(U.size, 1) * (area / 30) ** 0.5, 0.02, 0.5))
    if arco is None:
        oggetti = [piano(nome + "_fuori", O, ex, ey, U, V, dep, col, rid, maschera=mask)]
    else:
        def posa_c(U_, V_, d, rr=Ra):
            th = th0 + U_ / Ra; q = rr + d
            return np.stack([C_[0] + q * np.cos(th), C_[1] + q * np.sin(th), z0 + V_], -1)
        oggetti = [superficie(nome + "_fuori", posa_c, U, V, dep, col, rid, maschera=mask)]
    if interno or interno_trama:
        du_i = du if interno_trama else max(du * 3, 0.02)
        if interno_trama:
            Ui, Vi, di, ci, _ = trama(M.tipo, Lw, Hmax, seme + 500, du_i, M.pietra, M.P, legno_mat=M.legno)
        else:
            Ui, Vi = np.meshgrid(np.arange(0, Lw + du_i / 2, du_i), np.arange(0, Hmax + du_i / 2, du_i), indexing="ij")
            if M.tipo == "tavolato":
                ci, di, _ = tavolato(Ui, Vi, seme + 500, M.legno or materiale("legno-abete"), coprifili=False)[1], np.zeros(Ui.shape), None
            else:
                di, ci = MF.scialbo(Ui, Vi, 0.002 * vrum(Ui.shape, 6, seme + 501), lin(np.array(M.pietra["tinte"][0])) * np.ones(Ui.shape + (3,)), seme + 502, FM["intonaci"]["scialbo_di_calce"], 0.35)
        ui = Lw - Ui                                               # vista da dentro: u al contrario
        mi = (Vi <= alto(ui)) & ~np.any([dentro_apertura(ui, Vi, a) for a in ap] or [np.zeros(Ui.shape, bool)], axis=0)
        if arco is None:
            Oi = np.array([B[0], B[1], z0]) - spesso * np.array([n[0], n[1], 0]); exi = -ex
            oggetti.append(piano(nome + "_dentro", Oi, exi, ey, Ui, Vi, di, ci, 0.3 if not interno_trama else rid, maschera=mi, normali=interno_trama))
        else:
            ri_ = Ra - spesso
            posa_i = lambda U_, V_, d: np.stack([C_[0] + (ri_ - d) * np.cos(th0 + (Lw - U_) / Ra), C_[1] + (ri_ - d) * np.sin(th0 + (Lw - U_) / Ra), z0 + V_], -1)
            oggetti.append(superficie(nome + "_dentro", posa_i, Ui, Vi, di, ci, 0.3, maschera=mi, normali=interno_trama))
    for k, a in enumerate(ap):
        At, tt, nn_ = A, t, n
        if arco is not None:                                     # sistema locale tangente al muro tondo al centro del vano
            th = th0 + a["u"] / Ra; Pc = C_ + Ra * np.array([math.cos(th), math.sin(th)])
            tt = np.array([-math.sin(th), math.cos(th)]); nn_ = np.array([tt[1], -tt[0]]); At = Pc - tt * a["u"]
        oggetti += spalla(f"{nome}_spalla{k}", a, At, tt, nn_, z0, spesso, M, seme + 80 + k, dep_fuori=-a.get("rientro", 0.0))
        if a.get("ordini"): oggetti += colonnine(f"{nome}_colonne{k}", a, At, tt, nn_, z0, M, seme + 90 + k)
        a["mondo"] = {"centro": (At + tt * a["u"]).tolist(), "t": tt.tolist(), "n": nn_.tolist(), "z0": z0, "spesso": spesso}
    if testa and arco is None:                                   # sommità a vista (vela, muro di cinta): copertina di pietra
        ws = spesso + 0.06; ug = np.linspace(0, Lw, max(2, int(Lw / 0.5) + 1))
        for i0 in range(len(ug) - 1):
            ua, ub = ug[i0], ug[i0 + 1]; za, zb = float(alto(np.array([ua]))[0]), float(alto(np.array([ub]))[0])
            pa = A + t * ua - n * spesso / 2; pb = A + t * ub - n * spesso / 2
            c3 = ((pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2, z0 + (za + zb) / 2 + 0.06)
            lung = math.hypot(ub - ua, zb - za)
            bl = blocco_pietra(f"{nome}_copertina{i0}", c3, lung + 0.01, ws, 0.12, M.taglio, seme + 600 + i0, ruota_z=math.atan2(t[1], t[0]))
            ang = math.atan2(zb - za, ub - ua)
            for o in bl:
                import mathutils
                o.matrix_world = mathutils.Matrix.Translation(c3) @ mathutils.Matrix.Rotation(math.atan2(t[1], t[0]), 4, "Z") @ mathutils.Matrix.Rotation(-ang, 4, "Y") @ mathutils.Matrix.Translation(-mathutils.Vector(c3)) @ o.matrix_world
            oggetti += bl
    # testa del muro (sezione in cima, dove il tetto non copre: vela, muri bassi): piano orizzontale col cielo
    return oggetti, ap


def colonnine(nome, a, A, t, n, z0, M, seme):
    """Colonnine negli spigoli rientranti dei gradini di un portale a ordini: base, fusto, capitello cubico fino all'imposta."""
    no = int(a["ordini"]); p = a.get("passo_ordini", 0.14); out = []
    col = tuple(float(x) for x in lin(np.array(M.taglio["tinte"][0])) * 0.95)
    for k in range(1, no + 1):
        half = a["w"] / 2 + (no - k + 1) * p - p * 0.5          # nell'angolo del gradino k
        prof = (k - 0.5) * p * 0.9
        for lato in (-1, 1):
            u = a["u"] + lato * half; P = np.array([A[0] + t[0] * u - n[0] * prof, A[1] + t[1] * u - n[1] * prof])
            rf = p * 0.36; H = a["Hs"]; zb = z0 + a["z"]
            prof_rz = [(0.0, 0.0), (rf * 1.45, 0.0), (rf * 1.45, 0.06), (rf * 1.2, 0.09), (rf, 0.12), (rf * 0.98, H * 0.5), (rf * 0.9, H - 0.22),
                       (rf * 1.05, H - 0.2), (rf * 1.5, H - 0.08), (rf * 1.6, H - 0.06), (rf * 1.6, H), (0.0, H)]
            out.append(gira(f"{nome}_{k}_{lato}", prof_rz, (P[0], P[1], zb), col, seme + k, n=20, ruvido=0.85, rugo=0.01))
    return out


def spalla(nome, a, A, t, n, z0, spesso, M, seme, dep_fuori=0.0):
    """Superficie interna del vano (stipiti, cielo, davanzale) dalla faccia esterna a quella interna: dritta (porte)
    o strombata (finestre: più larga dentro, davanzale che scende verso l'interno). Conci di taglio nella prima parte,
    poi intonaco a calce; nel tavolato tavole."""
    c = a["w"] / 2; rap = a.get("rapporto", 1.0) if a.get("spalla", "dritta") == "strombata" else 1.0
    Hs = a["Hs"]; top = a["top"]
    # perimetro: davanzale (da destra a sinistra), stipite sinistro su, arco, stipite destro giù
    s_pts = []
    N = 120
    xs_arc = np.linspace(-c, c, N)
    per = [(c, 0.0)] + [(x, 0.0) for x in np.linspace(c, -c, 30)][1:] + [(-c, z) for z in np.linspace(0, Hs, 25)][1:] + \
          [(x, float(top(np.array([x]))[0])) for x in xs_arc][1:] + [(c, z) for z in np.linspace(Hs, 0, 25)][1:]
    if a.get("nome") == "tondo":
        th_ = np.linspace(-math.pi / 2, 1.5 * math.pi, 120); per = [(c * math.cos(q), c + c * math.sin(q)) for q in th_]; Hs = c
    per = np.array(per); seg = np.r_[0, np.cumsum(np.hypot(*np.diff(per, axis=0).T))]; Lp = seg[-1]
    d0 = -dep_fuori; prof = spesso - d0
    dus = 0.008; ss = np.arange(0, Lp + dus / 2, dus); tt = np.arange(0, prof + dus / 2, dus)
    S, T = np.meshgrid(ss, tt, indexing="ij")
    px = np.interp(S, seg, per[:, 0]); pz = np.interp(S, seg, per[:, 1])
    f = T / max(prof, 1e-6); sc = 1 + (rap - 1) * f
    X = px * sc; Z = np.where(pz <= 1e-6, pz - (a.get("scende", 0.25) * f if rap > 1 else 0), (pz - 0.0) * (1 + (rap - 1) * 0.6 * f))
    # conci di taglio nella prima fascia (0,18-0,3 m), poi intonaco
    r = np.random.default_rng(seme); fascia = r.uniform(0.18, 0.3) if M.tipo != "tavolato" else prof + 1
    giu = np.floor(S / r.uniform(0.24, 0.34)).astype(int)
    bd = np.minimum.reduce([(S % 0.3), 0.3 - (S % 0.3), np.abs(T - fascia), T + 0.02])
    col = np.zeros(S.shape + (3,)); dep = np.zeros(S.shape)
    if M.tipo == "tavolato":
        from porta import legno
        col, dep = legno(T, S, M.legno or materiale("legno-abete"), seme, verticale=False); dep = dep * 0.4
    else:
        dep, col = _blocchi(S, T, T < fascia, giu, bd, M.taglio, seme + 1, dep, col)
        di, ci = MF.scialbo(S, T, 0.0015 * vrum(S.shape, 6, seme + 2), lin(np.array(M.pietra["tinte"][0])) * np.ones(S.shape + (3,)), seme + 3, FM["intonaci"]["scialbo_di_calce"], 0.4)
        dep = np.where(T < fascia, dep, di); col = np.where((T < fascia)[..., None], col, ci)
        col = col * (1 - 0.25 * smooth(0.0, 0.25, f)[..., None] * (f > 0.6)[..., None])
    u0 = a["u"]
    def posa(S_, T_, d):
        xx = np.interp(S_, seg, per[:, 0]); zz = np.interp(S_, seg, per[:, 1]); ff = T_ / max(prof, 1e-6); scl = 1 + (rap - 1) * ff
        XX = xx * scl; ZZ = np.where(zz <= 1e-6, zz - (a.get("scende", 0.25) * ff if rap > 1 else 0), zz * (1 + (rap - 1) * 0.6 * ff))
        if a.get("nome") == "tondo": ZZ = c + (zz - c) * scl
        # normale verso il vuoto del vano: verso il centro dell'apertura (approssimata dalla direzione radiale)
        cx, cz = 0.0, Hs * 0.6; vx, vz = cx - XX, cz - ZZ; nn = np.hypot(vx, vz) + 1e-9
        XX = XX + d * vx / nn * 0.5; ZZ = ZZ + d * vz / nn * 0.5
        P = np.stack([A[0] + t[0] * (u0 + XX) - n[0] * (d0 + T_), A[1] + t[1] * (u0 + XX) - n[1] * (d0 + T_), z0 + a["z"] + ZZ], -1)
        return P
    return [superficie(nome, posa, S, T, dep, col, 0.35)]


# ============================================================ piccoli pezzi di pietra
def blocco_pietra(nome, centro, dx, dy, dz, mat, seme, ruota_z=0.0, du=0.008, smusso=0.012, filari=None):
    """Parallelepipedo di pietra con giunti (contrafforti, cornici, copertine): cinque facce a griglia (sotto no)."""
    import bpy
    from pavimento import tessere
    r = np.random.default_rng(seme); out = []
    c = np.asarray(centro, float); cz, sz = math.cos(ruota_z), math.sin(ruota_z)
    R = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    alto_c = filari or r.uniform(0.24, 0.34)
    facce = [("f", dx, dz, [-dx / 2, -dy / 2, -dz / 2], [1, 0, 0], [0, 0, 1]),
             ("b", dx, dz, [dx / 2, dy / 2, -dz / 2], [-1, 0, 0], [0, 0, 1]),
             ("l", dy, dz, [-dx / 2, dy / 2, -dz / 2], [0, -1, 0], [0, 0, 1]),
             ("r", dy, dz, [dx / 2, -dy / 2, -dz / 2], [0, 1, 0], [0, 0, 1]),
             ("t", dx, dy, [-dx / 2, -dy / 2, dz / 2], [1, 0, 0], [0, 1, 0])]
    for k, (s, a, b, O, ex, ey) in enumerate(facce):
        U, V = np.meshgrid(np.arange(0, a + du / 2, du), np.arange(0, b + du / 2, du), indexing="ij")
        righe = []; z = 0.0; i = 0
        while z < b - 1e-6:
            h = min(alto_c * r.uniform(0.85, 1.15), b - z) if s != "t" else b
            xs = [0.0]
            while xs[-1] < a - 1e-6: xs.append(min(a + 0.001, xs[-1] + h * r.uniform(1.3, 2.4) if s != "t" else a + 0.001))
            righe.append((z, h, np.array(xs), [0] * (len(xs) - 1), 0.0)); z += h; i += 1
        pid, bd, alt = MF.filari(U, V, righe)
        bd = np.minimum.reduce([bd, U + 0.02, a - U + 0.02, V + 0.02, b - V + 0.02])
        dep, col = tessere(U, V, seme + k, mat, pid, bd, alt, 0.004, np.zeros(U.shape), 0.0, rilievo=0.004, smusso=smusso)
        Ow = c + R @ np.asarray(O, float); exw = R @ np.asarray(ex, float); eyw = R @ np.asarray(ey, float)
        o = piano(f"{nome}_{s}", Ow, exw, eyw, U, V, dep, col, 0.25 if U.size > 20000 else 1.0)
        if o: out.append(o)
    return out


def gira(nome, profilo_rz, centro, mat_colore, seme, n=64, ruvido=0.5, metallo=0.0, rugo=0.0):
    """Solido di rivoluzione (campana, colonnina, pomo): profilo [(r, z)] attorno all'asse z."""
    import bpy, bmesh
    me = bpy.data.meshes.new(nome); bm = bmesh.new(); rng = np.random.default_rng(seme)
    anelli = []
    for (rr, zz) in profilo_rz:
        an = []
        for k in range(n):
            a = 2 * math.pi * k / n; q = rr * (1 + rugo * rng.normal())
            an.append(bm.verts.new((centro[0] + q * math.cos(a), centro[1] + q * math.sin(a), centro[2] + zz)))
        anelli.append(an)
    for i in range(len(anelli) - 1):
        for k in range(n): bm.faces.new([anelli[i][k], anelli[i][(k + 1) % n], anelli[i + 1][(k + 1) % n], anelli[i + 1][k]])
    bm.to_mesh(me); bm.free()
    m = bpy.data.materials.new(nome); m.use_nodes = True; p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*mat_colore, 1); p.inputs["Roughness"].default_value = ruvido; p.inputs["Metallic"].default_value = metallo
    me.materials.append(m); me.shade_smooth()
    o = bpy.data.objects.new(nome, me); bpy.context.scene.collection.objects.link(o); return o


def suolo(nome, x0, x1, y0, y1, tipo, seme, buchi=()):
    """Terreno attorno all'edificio: erba rasa e terra calpestata, lastricato, terra battuta. buchi: rettangoli (pianta)."""
    du = 0.02
    U, V = np.meshgrid(np.arange(0, x1 - x0 + du / 2, du), np.arange(0, y1 - y0 + du / 2, du), indexing="ij")
    X, Y = U + x0, V + y0
    r = np.random.default_rng(seme)
    if tipo == "lastricato":
        from pavimento import irregolari
        pi = materiale("pietra-calcare-chiaro") if r.random() < 0.5 else materiale("pietra-arenaria-bruna")
        dep, col = irregolari(U, V, seme, pi, np.zeros(U.shape))
    else:
        erba = lin([0.28, 0.34, 0.14]); terra = lin([0.36, 0.29, 0.2])
        n1 = vrum(U.shape, 40, seme) + 0.5 * vrum(U.shape, 8, seme + 1); g = vrum(U.shape, 2, seme + 2)
        quota = smooth(-0.3, 0.6, n1) if tipo == "erba" else smooth(0.6, 1.4, n1)
        col = terra * (1 - quota[..., None]) + erba * quota[..., None]
        col = col * (0.88 + 0.12 * g[..., None]) * (0.92 + 0.08 * vrum(U.shape, 120, seme + 3)[..., None])
        dep = 0.01 * n1 + 0.004 * g * quota
    m = np.ones(U.shape, bool)
    for (a0, a1, b0, b1) in buchi: m &= ~((X > a0) & (X < a1) & (Y > b0) & (Y < b1))
    return piano(nome, [x0, y0, -0.005], [1, 0, 0], [0, 1, 0], U, V, dep, col, 0.15, maschera=m)
