# Parti scolpite delle recinzioni, della palizzata e del suolo (thread «recinzioni e strade», 25/12).
# Libreria senza scelte: la usano codice/recinzione.py (e dopo palizzata.py e suolo.py). Le scelte (tipo, misure, difetti)
# stanno nel pezzo e nei dati; qui solo COME si fa una parte, dal reale:
#  - pali tondi con corteccia (solcata: quercia, castagno; liscia: nocciolo, salice, frassino), taglio d'ascia a 2-3 facce
#    in cima (o segato), legno di testa chiaro con anelli; marci al piede quando sono vecchi;
#  - traverse spaccate (sezione a spicchio, corteccia sul dorso, fibra sulle facce di spacco);
#  - assi e stecche (sezione piena, punta a lancia o tonda, chiodi a testa piatta);
#  - verghe intrecciate (graticcio: su e giù fra i paletti, si assottigliano, finiscono e ricominciano sovrapposte);
#  - sassi del muretto a secco (blocco piatto a facce di frattura, spigoli consumati, licheni a rosetta);
#  - foglie vere (siepe, rovi, ortiche, rampicanti, cavoli): ogni foglia è una lamina con la nervatura piegata.
# Superficie: colore nei vertici (varietà, muschio, umido al piede, licheni grandi) moltiplicato da trame
# generate qui (corteccia, fibra, pietra, intonaco) con mappa delle normali, ripetibili senza cuciture.
# Grigio del legno all'aperto: ricerca-reale/usura/superfici-villaggio.json, legno_aperto (USU-L08: L* 42-50, a* 1-3, b* 2-5).
import math, os, json
import numpy as np

QUI = os.path.dirname(os.path.abspath(__file__))
from regole import RICERCA as _RICERCA
USURA = os.path.join(_RICERCA, "usura", "superfici-villaggio.json")     # dalla cartella degli studi (RICERCA), non dal percorso del container


def lin(c):
    c = np.asarray(c, float); return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def srgb(c):
    c = np.clip(np.asarray(c, float), 0, 1); return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def lab_srgb(L, a, b):
    """CIELAB (D65) -> sRGB 0-1."""
    fy = (L + 16) / 116; fx = fy + a / 500; fz = fy - b / 200
    f = lambda t: np.where(t ** 3 > 0.008856, t ** 3, (t - 16 / 116) / 7.787)
    X, Y, Z = 0.95047 * f(fx), 1.0 * f(fy), 1.08883 * f(fz)
    r = 3.2406 * X - 1.5372 * Y - 0.4986 * Z; g = -0.9689 * X + 1.8758 * Y + 0.0415 * Z; bb = 0.0557 * X - 0.2040 * Y + 1.0570 * Z
    return srgb(np.array([r, g, bb]))


def smooth(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


# ======================================================================= rumore
def rumore3(P, freq, n=5, seme=0):
    """Rumore liscio 3D a somma di onde, circa in [-1, 1] (come legno.rumore)."""
    r = np.random.default_rng(abs(int(seme))); acc = np.zeros(len(P))
    for i in range(n):
        d = r.normal(size=3); d /= np.linalg.norm(d); f = freq * (0.6 + 0.8 * r.random())
        acc += np.sin(2 * np.pi * f * (P @ d) + r.random() * 6.283)
    return acc / math.sqrt(n / 2)


def fbm3(P, freq, ott=4, seme=0):
    out = np.zeros(len(P)); a = 1.0; s = 0
    for k in range(ott):
        out += a * rumore3(P, freq * 2 ** k, 5, seme + 17 * k); s += a; a *= 0.5
    return out / s


def periodico(n, sig, seme, aniso=(1.0, 1.0)):
    """Rumore gaussiano periodico n×n (si ripete senza cuciture), deviazione 1. sig = grandezza in pixel; aniso allunga."""
    r = np.random.default_rng(abs(int(seme))); w = r.normal(size=(n, n))
    kx = np.fft.fftfreq(n)[:, None] * aniso[0]; ky = np.fft.fftfreq(n)[None, :] * aniso[1]
    F = np.fft.fft2(w) * np.exp(-2 * (math.pi * sig) ** 2 * (kx ** 2 + ky ** 2))
    z = np.real(np.fft.ifft2(F)); return (z - z.mean()) / (z.std() + 1e-9)


def fbm2(n, sig, seme, ott=4, aniso=(1.0, 1.0)):
    out = np.zeros((n, n)); a = 1.0; s = 0
    for k in range(ott):
        out += a * periodico(n, max(sig / 2 ** k, 0.6), seme + 31 * k, aniso); s += a; a *= 0.55
    return out / s


def macchie(n, seme, quante, r_min, r_max, bordo=0.35):
    """Rosette periodiche (licheni, macchie): campo 0-1 con orli frastagliati. Raggi in pixel."""
    r = np.random.default_rng(abs(int(seme))); m = np.zeros((n, n)); yy, xx = np.mgrid[0:n, 0:n]
    fr = periodico(n, 2.5, seme + 1)
    for _ in range(quante):
        cx, cy, ra = r.uniform(0, n), r.uniform(0, n), r.uniform(r_min, r_max)
        dx = (xx - cx + n / 2) % n - n / 2; dy = (yy - cy + n / 2) % n - n / 2
        d = np.hypot(dx, dy) / ra + bordo * fr
        m = np.maximum(m, smooth(1.0, 0.75, d))
    return m


# ======================================================================= trame (immagini)
_IMG = {}


def _img(nome, arr, colore):
    import bpy
    n = arr.shape[0]; img = bpy.data.images.new(nome, n, n, float_buffer=False)
    if not colore: img.colorspace_settings.name = "Non-Color"
    px = np.concatenate([np.clip(arr, 0, 1), np.ones((n, n, 1))], -1)
    img.pixels.foreach_set(px.astype(np.float32).ravel()); img.file_format = "JPEG"; img.pack(); return img


def normali(h, forza):
    """Mappa delle normali (spazio tangente) da un campo d'altezza periodico."""
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * forza; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * forza
    nz = np.ones_like(h); L = np.sqrt(gx * gx + gy * gy + 1)
    return np.stack([(-gx / L + 1) / 2, (-gy / L + 1) / 2, (nz / L + 1) / 2], -1)


def trama_corteccia(n, seme, colori, solcata=True):
    """Corteccia: righe = lungo il tronco (v), colonne = attorno (u). solcata: placche e fessure (quercia, castagno);
    liscia: lenticelle orizzontali chiare (nocciolo, salice, frassino giovane)."""
    base, scuro, chiaro = lin(colori["base"]), lin(colori["scuro"]), lin(colori["chiaro"])
    if solcata:
        a = periodico(n, 5, seme, aniso=(0.12, 1.0))                   # placche lunghe lungo il tronco
        b = periodico(n, 2, seme + 1, aniso=(0.25, 1.0))
        cr = 1 - np.abs(a + 0.35 * b); h = smooth(0.15, 0.85, cr)   # creste alte, fessure basse
        f = fbm2(n, 1.5, seme + 2, 3)
        col = scuro[None, None] * (1 - h[..., None]) + base[None, None] * h[..., None]
        col = col * (1 + 0.12 * f[..., None]) + (chiaro - base)[None, None] * (0.5 * smooth(0.7, 1.0, h) * smooth(0.0, 1.5, f))[..., None]
        h = h + 0.15 * f
    else:
        f = fbm2(n, 3, seme + 2, 4)
        h = 0.3 * f
        col = base[None, None] * (1 + 0.1 * f[..., None])
        len_ = macchie(n, seme + 3, int(n * 0.35), 1.0, 2.2, 0.2)              # lenticelle: trattini orizzontali
        len_ = np.maximum(len_, np.roll(len_, 2, 1)); len_ = np.maximum(len_, np.roll(len_, -2, 1))
        col = col * (1 - 0.55 * len_[..., None]) + chiaro[None, None] * 0.55 * len_[..., None]; h = h + 0.4 * len_
        an = periodico(n, 1.2, seme + 4, aniso=(1.0, 0.08))                     # anellini di crescita attorno
        col = col * (1 - 0.06 * smooth(1.2, 2.2, an)[..., None])
    return col, h


def trama_fibra(n, seme, colori, spaccata=True):
    """Legno senza corteccia all'aperto: venatura lunga lungo v, fessure di ritiro lungo la fibra (USU legno vecchio)."""
    base, scuro, chiaro = lin(colori["base"]), lin(colori["scuro"]), lin(colori["chiaro"])
    v = periodico(n, 1.5, seme, aniso=(0.04 if spaccata else 0.06, 1.0))
    w = periodico(n, 4, seme + 1, aniso=(0.1, 1.0))
    vena = smooth(0.3, 1.6, v + 0.4 * w)
    col = base[None, None] * (1 - 0.45 * vena[..., None]) + scuro[None, None] * 0.45 * vena[..., None]
    col = col + (chiaro - base)[None, None] * (0.35 * smooth(0.5, 2.0, -w))[..., None]
    h = -0.25 * vena + 0.15 * w
    if spaccata:
        cr = periodico(n, 0.7, seme + 2, aniso=(0.02, 1.0)); fes = smooth(2.3, 3.0, cr) * smooth(-0.5, 0.5, periodico(n, 12, seme + 3))
        col = col * (1 - 0.7 * fes[..., None]); h = h - 1.0 * fes
    return col, h


def trama_pietra(n, seme, colori, licheni=0.5, muschio=0.0):
    """Pietra di muretto: chiazze della roccia, grana, rosette di licheni (grigio-bianche, qualche gialla) e muschio."""
    base, scuro, chiaro = lin(colori["base"]), lin(colori["scuro"]), lin(colori["chiaro"])
    f = fbm2(n, 14, seme, 5); g = periodico(n, 0.8, seme + 1)
    col = base[None, None] * (1 + 0.16 * f[..., None]) + (chiaro - base)[None, None] * (0.4 * smooth(0.8, 2.0, f))[..., None]
    col = col * (1 + 0.07 * g[..., None]) + (scuro - base)[None, None] * (0.45 * smooth(1.0, 2.4, -f))[..., None]
    h = 0.5 * f + 0.25 * g
    if licheni > 0:
        lb = macchie(n, seme + 2, int(40 * licheni), n * 0.01, n * 0.05)
        col = col * (1 - 0.8 * lb[..., None]) + lin([0.80, 0.80, 0.74])[None, None] * 0.8 * lb[..., None]; h = h + 0.4 * lb
        ly = macchie(n, seme + 3, int(8 * licheni), n * 0.006, n * 0.02)
        col = col * (1 - 0.85 * ly[..., None]) + lin([0.80, 0.62, 0.22])[None, None] * 0.85 * ly[..., None]
        lg = macchie(n, seme + 4, int(14 * licheni), n * 0.01, n * 0.035)
        col = col * (1 - 0.6 * lg[..., None]) + lin([0.55, 0.60, 0.45])[None, None] * 0.6 * lg[..., None]
    if muschio > 0:
        mu = smooth(1.2 - muschio, 2.0 - muschio, fbm2(n, 8, seme + 5, 4))
        col = col * (1 - 0.85 * mu[..., None]) + lin([0.26, 0.34, 0.12])[None, None] * (0.85 * mu * (1 + 0.2 * g))[..., None]; h = h + 0.6 * mu
    return col, h


def trama_intonaco(n, seme, colore):
    c = lin(colore); f = fbm2(n, 10, seme, 5); g = periodico(n, 0.7, seme + 1)
    cazz = periodico(n, 6, seme + 2, aniso=(1.0, 0.35))                     # passate di cazzuola larghe
    col = c[None, None] * (1 + 0.05 * f[..., None] + 0.03 * g[..., None] + 0.03 * cazz[..., None])
    return col, 0.35 * f + 0.2 * g + 0.25 * cazz


def trama_terra(n, seme, colori, sassolini=0.3):
    """Terra battuta e fango: grumi, crepe di ritiro dove è secca, sassolini."""
    base, scuro, chiaro = lin(colori["base"]), lin(colori["scuro"]), lin(colori["chiaro"])
    f = fbm2(n, 12, seme, 5); g = periodico(n, 0.9, seme + 1)
    col = base[None, None] * (1 + 0.15 * f[..., None] + 0.08 * g[..., None])
    col = col + (scuro - base)[None, None] * (0.6 * smooth(0.7, 2.0, -f))[..., None] + (chiaro - base)[None, None] * (0.4 * smooth(0.9, 2.2, f))[..., None]
    h = 0.4 * f + 0.3 * g
    if sassolini > 0:
        s = macchie(n, seme + 2, int(n * 0.25 * sassolini), 1.0, 3.5, 0.3)
        col = col * (1 - 0.6 * s[..., None]) + lin([0.62, 0.6, 0.55])[None, None] * 0.6 * s[..., None]; h = h + 0.8 * s
    return col, h


# ======================================================================= materiali di Blender
def materiale(nome, col_rgb, h, ruvido=0.85, forza_n=6.0, n_forza=0.9, tinta_vertici=True):
    """Materiale = trama di colore (lineare) × colore dei vertici, con mappa delle normali. Nel glb: baseColorTexture × COLOR_0."""
    import bpy
    m = bpy.data.materials.new(nome); m.use_nodes = True; nt = m.node_tree; p = nt.nodes["Principled BSDF"]
    p.inputs["Roughness"].default_value = ruvido
    uv = nt.nodes.new("ShaderNodeUVMap"); uv.uv_map = "UV"
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = _img(nome + "_c", srgb(col_rgb), True); nt.links.new(uv.outputs[0], tx.inputs[0])
    if tinta_vertici:
        ca = nt.nodes.new("ShaderNodeVertexColor"); ca.layer_name = "Col"
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1
        nt.links.new(tx.outputs[0], mx.inputs[6]); nt.links.new(ca.outputs[0], mx.inputs[7]); nt.links.new(mx.outputs[2], p.inputs["Base Color"])
    else:
        nt.links.new(tx.outputs[0], p.inputs["Base Color"])
    tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = _img(nome + "_n", normali(h, forza_n), False); nt.links.new(uv.outputs[0], tn.inputs[0])
    nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = n_forza; nm.uv_map = "UV"
    nt.links.new(tn.outputs[0], nm.inputs["Color"]); nt.links.new(nm.outputs[0], p.inputs["Normal"])
    return m


def materiale_vertici(nome, ruvido=0.7):
    """Solo colore dei vertici (foglie, fiori, ferro piccolo)."""
    import bpy
    m = bpy.data.materials.new(nome); m.use_nodes = True; nt = m.node_tree; p = nt.nodes["Principled BSDF"]
    p.inputs["Roughness"].default_value = ruvido
    ca = nt.nodes.new("ShaderNodeVertexColor"); ca.layer_name = "Col"; nt.links.new(ca.outputs[0], p.inputs["Base Color"])
    return m


# ======================================================================= maglia che si accumula
class Maglia:
    """Raccoglie parti (vertici, facce, colori lineari, uv in metri/tile) per materiale e le scrive come un oggetto."""
    def __init__(self, nome):
        self.nome = nome; self.V = []; self.F = []; self.C = []; self.U = []; self.n = 0; self.ntri = 0

    def aggiungi(self, V, F, C, U=None):
        V = np.asarray(V, float); F = np.asarray(F, np.int64)
        if len(V) == 0: return
        if U is None: U = V[:, :2]
        C = np.asarray(C, float)
        if C.ndim == 1: C = np.repeat(C[None], len(V), 0)
        self.V.append(V); self.F.append(F + self.n); self.C.append(C); self.U.append(np.asarray(U, float)); self.n += len(V)
        self.ntri += int(sum(len(f) - 2 for f in F)) if F.dtype == object else F.shape[0] * (F.shape[1] - 2)

    def scrivi(self, materiale, liscio=True):
        import bpy
        if not self.V: return None
        V = np.concatenate(self.V); F = np.concatenate(self.F); C = np.concatenate(self.C); U = np.concatenate(self.U)
        me = bpy.data.meshes.new(self.nome); k = F.shape[1]
        me.vertices.add(len(V)); me.vertices.foreach_set("co", V.astype(np.float32).ravel())
        me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.ravel().astype(np.int32))
        me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, F.size, k, dtype=np.int32))
        me.polygons.foreach_set("loop_total", np.full(len(F), k, np.int32)); me.update(calc_edges=True)
        at = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
        at.data.foreach_set("color", np.concatenate([np.clip(C, 0, 1), np.ones((len(C), 1))], 1).astype(np.float32).ravel())
        uv = me.uv_layers.new(name="UV"); uv.data.foreach_set("uv", U[F.ravel()].astype(np.float32).ravel())
        me.materials.append(materiale)
        if liscio: me.shade_smooth()
        o = bpy.data.objects.new(self.nome, me); bpy.context.scene.collection.objects.link(o); return o


# ======================================================================= geometria di base
def cornici(P):
    """Sistema di riferimento che scorre lungo un percorso (trasporto parallelo): tangenti T, normali N, binormali B."""
    P = np.asarray(P, float); m = len(P)
    T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-12
    a = np.array([0, 0, 1.0]) if abs(T[0, 2]) < 0.9 else np.array([1.0, 0, 0])
    N = np.zeros_like(P); N[0] = np.cross(T[0], a); N[0] /= np.linalg.norm(N[0])
    for i in range(1, m):
        v = N[i - 1] - T[i] * (N[i - 1] @ T[i]); nv = np.linalg.norm(v)
        N[i] = v / nv if nv > 1e-9 else N[i - 1]
    B = np.cross(T, N); return T, N, B


def griglia_facce(m, k, chiuso=True):
    """Quad fra m anelli di k vertici."""
    i = np.arange(m - 1)[:, None]; j = np.arange(k)[None, :]; j1 = (j + 1) % k if chiuso else j + 1
    if not chiuso: j = j[:, :-1]; j1 = j1[:, :-1]
    a = i * k + j; b = i * k + j1; c = (i + 1) * k + j1; d = (i + 1) * k + j
    return np.stack([a, b, c, d], -1).reshape(-1, 4)


def tappo(centro_idx, anello):
    """Ventaglio di quad degeneri (centro, a, b, b) per chiudere un anello: tutto a quad, la Maglia vuole facce uguali."""
    k = len(anello); return np.array([[centro_idx, anello[(j + 1) % k], anello[j], anello[j]] for j in range(k)])


def tubo(P, R, lati=10, sezione=None, ondula=None):
    """Tubo lungo il percorso P (m,3) con raggi R (m,) o sezione(i, theta) -> raggio. Torna V, F (senza tappi), info per vertice."""
    P = np.asarray(P, float); m = len(P); T, N, B = cornici(P)
    th = np.linspace(0, 2 * math.pi, lati, endpoint=False)
    R = np.broadcast_to(np.asarray(R, float), (m,))
    rr = np.array([sezione(i, th) for i in range(m)]) if sezione is not None else R[:, None] * np.ones((1, lati))
    if ondula is not None: rr = rr * ondula
    V = P[:, None, :] + rr[..., None] * (np.cos(th)[None, :, None] * N[:, None, :] + np.sin(th)[None, :, None] * B[:, None, :])
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    info = {"t": np.repeat(L / max(L[-1], 1e-9), lati), "s": np.repeat(L, lati), "th": np.tile(th, m),
            "nrm": (np.cos(th)[None, :, None] * N[:, None, :] + np.sin(th)[None, :, None] * B[:, None, :]).reshape(-1, 3),
            "r": rr.reshape(-1), "lati": lati, "m": m}
    return V.reshape(-1, 3), griglia_facce(m, lati), info


def blocco(dim, suddivisioni, seme, spigolo=0.25, rumore=0.06, fratture=3, piatto=1.0):
    """Sasso o concio: cubo suddiviso spinto verso un superellissoide (spigoli consumati), poi rumore e piani di frattura.
    dim = (lungo, profondo, alto). Torna V, F (quad), normali di riferimento."""
    n = suddivisioni; g = np.linspace(-1, 1, n + 1); V = []; F = []; base = 0
    for asse in range(3):
        for s in (-1, 1):
            u, v = np.meshgrid(g, g, indexing="ij"); p = np.zeros((n + 1, n + 1, 3))
            o = [a for a in range(3) if a != asse]; p[..., asse] = s; p[..., o[0]] = u; p[..., o[1]] = v
            V.append(p.reshape(-1, 3)); f = griglia_facce(n + 1, n + 1, chiuso=False) + base
            if (s > 0) != (asse == 1): f = f[:, ::-1]
            F.append(f); base += (n + 1) ** 2
    V = np.concatenate(V); F = np.concatenate(F)
    # fondi i vertici doppi degli spigoli
    key = np.round(V * 1e4).astype(np.int64); _, idx, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    V = V[idx]; F = inv.ravel()[F]
    e = 2.0 / max(spigolo, 0.05)                                       # esponente: alto = spigoli vivi
    Vs = np.sign(V) * np.abs(V) ** (2 / e) if False else V
    nrm = V / (np.linalg.norm(V, axis=1)[:, None] + 1e-9)
    # proiezione sul superellissoide |x|^e+|y|^e+|z|^e = 1
    q = (np.abs(V) ** e).sum(1) ** (1 / e); Vs = V / q[:, None]
    Vs = Vs * np.asarray(dim)[None] / 2
    rng = np.random.default_rng(abs(int(seme))); L = min(dim)
    d = fbm3(Vs / max(dim) * 3, 1.0, 3, seme) * rumore * L + rumore3(Vs, 6.0 / max(dim), 4, seme + 1) * rumore * 0.35 * L
    Vs = Vs + nrm * d[:, None]
    for _ in range(fratture):                                          # piani di frattura: facce piatte a spigolo vivo
        nn = rng.normal(size=3); nn[2] *= 0.6 * piatto; nn /= np.linalg.norm(nn)
        lim = (np.abs(Vs) @ np.abs(nn)).max() * rng.uniform(0.72, 0.9)
        pr = Vs @ nn; sopra = pr > lim; Vs[sopra] -= np.outer(pr[sopra] - lim, nn)
    return Vs, F, nrm


def ruota(V, ang_z=0.0, ang_x=0.0, ang_y=0.0):
    cz, sz, cx, sx, cy, sy = math.cos(ang_z), math.sin(ang_z), math.cos(ang_x), math.sin(ang_x), math.cos(ang_y), math.sin(ang_y)
    Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]); Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]); Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    return V @ (Rz @ Ry @ Rx).T


def normali_vertici(V, F):
    t = F[:, [0, 1, 2]]; n = np.cross(V[t[:, 1]] - V[t[:, 0]], V[t[:, 2]] - V[t[:, 0]])
    t2 = F[:, [0, 2, 3]]; n2 = np.cross(V[t2[:, 1]] - V[t2[:, 0]], V[t2[:, 2]] - V[t2[:, 0]])
    N = np.zeros_like(V)
    for c in range(4): np.add.at(N, F[:, c], n + n2)
    return N / (np.linalg.norm(N, axis=1)[:, None] + 1e-12)


def uv_box(V, N, scala):
    """UV a proiezione dalla faccia dominante (per sassi e conci), in tile di «scala» metri."""
    a = np.abs(N).argmax(1); U = np.where(a[:, None] == 0, V[:, [1, 2]], np.where(a[:, None] == 1, V[:, [0, 2]], V[:, [0, 1]]))
    return U / scala


# ======================================================================= parti di legno
def palo_tondo(base, cima, r, seme, lati=12, anelli_m=0.035, corteccia=True, taglio="ascia", punta=None, piede_marcio=0.0,
               storto=0.0, nodi=2, tile=(0.32, 0.64), quota_piede=0.28, crepe=0):
    """Palo tondo: base e cima (3,), raggio medio. taglio: ascia (2-3 facce), segato, spezzato. punta: lunghezza della punta
    appuntita in cima (palizzata). quota_piede: dove sta il terreno, in metri dalla base (lì marcisce). crepe: numero di
    fessure lunghe da ritiro del legno scortecciato (palizzate vere: 2-5 per palo, larghe 1-2 cm, lunghe metà del palo).
    Torna V, F, info (con «cap» = maschera del legno di testa) e uv in tile."""
    rng = np.random.default_rng(abs(int(seme))); base, cima = np.asarray(base, float), np.asarray(cima, float)
    L = np.linalg.norm(cima - base); m = max(int(L / anelli_m), 6)
    t = np.linspace(0, 1, m); t = np.concatenate([t, 1 + np.array([0.004, 0.012]) / max(L, 0.1)])
    t = np.clip(t, 0, 1.02)
    asse = (cima - base) / L; lato = np.cross(asse, [0, 0, 1.0] if abs(asse[2]) < 0.9 else [1.0, 0, 0]); lato /= np.linalg.norm(lato)
    su = np.cross(lato, asse)
    curva = storto * L * (np.sin(math.pi * t) * rng.uniform(0.5, 1.0))[:, None] * (lato * rng.normal() + su * rng.normal())[None]
    P = base[None] + t[:, None] * (cima - base)[None] + curva
    # raggio: rastremato, gonfio ai nodi, più sottile dove marcisce al piede
    rr = r * (1.06 - 0.12 * t) * (1 + 0.05 * np.sin(t * L * rng.uniform(3, 7) + rng.uniform(0, 6)))
    for _ in range(nodi):
        tn = rng.uniform(0.2, 0.9); rr = rr * (1 + 0.04 * np.exp(-((t - tn) * L / 0.14) ** 2))       # rigonfio largo, non anello
    if piede_marcio > 0:                                               # il palo marcisce dove l'aria incontra la terra umida
        zt = t * L; rr = rr * (1 - piede_marcio * 0.35 * np.exp(-((zt - quota_piede) / 0.12) ** 2))
    th0 = rng.uniform(0, 6.28); ovale = rng.uniform(0.9, 1.0)
    CR = [(rng.uniform(0, 6.28), rng.uniform(0.0, 0.4), rng.uniform(0.55, 1.0), rng.uniform(0.05, 0.12)) for _ in range(int(crepe))]
    def sez(i, th):
        f = 1 + (ovale - 1) * np.cos(2 * (th - th0)); tt = t[min(i, m - 1)]
        for thc, t0, t1, dp in CR:
            dth = np.angle(np.exp(1j * (th - thc))); fin = np.clip(np.minimum(tt - t0, t1 - tt) / 0.08, 0, 1)
            f = f * (1 - dp * fin * np.exp(-(dth / 0.1) ** 2))
        return rr[min(i, m - 1)] * f
    V, F, info = tubo(P, rr, lati, sezione=sez)
    k = lati; nm = len(t)
    # taglio in cima: piani che tagliano gli ultimi anelli
    top = cima + curva[-1] if False else P[m - 1]
    cap = np.zeros(len(V))
    if punta:                                                          # punta appuntita a 3-5 colpi d'ascia
        colpi = rng.integers(3, 6); dirs = [rng.uniform(0, 6.28) + j * 6.28 / colpi for j in range(colpi)]
        ztop = (V - P[m - 1]) @ asse
        for a_ in dirs:
            dv = np.cos(a_) * lato + np.sin(a_) * su; nn = asse * math.sin(0.35) + dv * math.cos(0.35); nn /= np.linalg.norm(nn)
            apice = P[m - 1] + asse * punta * 0.15
            pr = (V - apice) @ nn; fuori = pr > 0; V[fuori] -= np.outer(pr[fuori], nn)
            cap = np.maximum(cap, fuori * 1.0)
    elif taglio == "ascia":
        nf = rng.integers(2, 4)
        for j in range(nf):
            a_ = rng.uniform(0, 6.28); inc = rng.uniform(0.5, 0.9)
            dv = np.cos(a_) * lato + np.sin(a_) * su; nn = asse * math.cos(inc) + dv * math.sin(inc); nn /= np.linalg.norm(nn)
            q = P[m - 1] - asse * r * rng.uniform(0.0, 0.4)
            pr = (V - q) @ nn; fuori = pr > 0; V[fuori] -= np.outer(pr[fuori], nn); cap = np.maximum(cap, fuori * 1.0)
    elif taglio == "spezzato":                                         # rotto: schegge di altezze diverse
        sch = rumore3(V, 9.0 / max(r, 0.02), 4, seme + 9) * r * 1.2
        ztop = (V - P[m - 1]) @ asse; lim = -r * 0.3 + sch; fuori = ztop > lim
        V[fuori] -= np.outer(ztop[fuori] - lim[fuori], asse); cap = np.maximum(cap, fuori * 1.0)
    else:
        ztop = (V - P[m - 1]) @ asse; fuori = ztop > 0; V[fuori] -= np.outer(ztop[fuori], asse); cap = np.maximum(cap, fuori * 1.0)
    # chiude in cima e in fondo
    ci = len(V); V = np.vstack([V, P[-1], P[0] - asse * 0.01]); cap = np.concatenate([cap, [1.0, 0.0]])
    F = np.vstack([F, tappo(ci, np.arange((nm - 1) * k, nm * k)), tappo(ci + 1, np.arange(k)[::-1])])
    s = np.concatenate([info["s"], [L, 0.0]]); th = np.concatenate([info["th"], [0.0, 0.0]])
    circ = 2 * math.pi * r
    U = np.stack([th / (2 * math.pi) * circ / tile[0], s / tile[1]], -1)
    info = {"cap": cap, "s": s, "t": s / max(L, 1e-9), "L": L, "asse": asse, "P": P}
    return V, F, U, info


def traversa_spaccata(a, b, r, seme, lati=10, anelli_m=0.04, spicchio=None, rotazione=0.0, cedimento=0.0, tile=(0.3, 0.7)):
    """Traversa spaccata da un tronco: sezione a spicchio (dorso tondo con corteccia, due facce di spacco piatte)
    o mezzo tondo. Ritorna V, F, U, info con «dorso» = 1 dove resta la corteccia."""
    rng = np.random.default_rng(abs(int(seme))); a, b = np.asarray(a, float), np.asarray(b, float)
    L = np.linalg.norm(b - a); m = max(int(L / anelli_m), 4); t = np.linspace(0, 1, m)
    d = (b - a) / L; giu = np.array([0, 0, -1.0])
    P = a[None] + t[:, None] * (b - a)[None] + (cedimento * L * 4 * t * (1 - t))[:, None] * giu[None]
    P = P + (np.cross(d, [0, 0, 1])[None] * (0.012 * L * np.sin(math.pi * t * rng.uniform(1, 2)))[:, None])
    sp = spicchio if spicchio is not None else rng.uniform(1.4, 2.4)    # ampiezza dello spicchio in radianti
    th = np.linspace(0, 2 * math.pi, lati, endpoint=False)
    rr = r * (1 + 0.06 * np.sin(t * L * rng.uniform(2, 4) + rng.uniform(0, 6)))
    # contorno dello spicchio: dorso fra -sp/2 e sp/2 a raggio rr, poi due facce dritte verso il vertice (al centro del tronco)
    def contorno(i):
        R0 = rr[i]; pts = []
        nd = lati // 2; na = lati - nd
        for j in range(nd): an = -sp / 2 + sp * j / (nd - 1); pts.append((R0 * math.cos(an), R0 * math.sin(an)))
        for j in range(1, na // 2 + 1):
            f = j / (na // 2 + 1); an = sp / 2; pts.append((R0 * (1 - f) * math.cos(an) + 0.0, R0 * (1 - f) * math.sin(an)))
        pts.append((0.06 * R0, 0.0))
        for j in range(na // 2, 0, -1):
            f = j / (na // 2 + 1); an = -sp / 2; pts.append((R0 * (1 - f) * math.cos(an), R0 * (1 - f) * math.sin(an)))
        pts = np.array(pts[:lati]); c = pts.mean(0); return pts - c
    T, N, B = cornici(P); ca, sa = math.cos(rotazione), math.sin(rotazione)
    N2 = ca * N + sa * B; B2 = -sa * N + ca * B
    V = []; dorso = []
    for i in range(m):
        c = contorno(i); c = c + rumore3(np.c_[c, np.full(len(c), t[i] * L)], 8, 3, seme + i)[:, None] * 0.004
        V.append(P[i][None] + c[:, :1] * N2[i][None] + c[:, 1:] * B2[i][None]); dorso.append(np.r_[np.ones(lati // 2), np.zeros(lati - lati // 2)])
    V = np.concatenate(V); dorso = np.concatenate(dorso); F = griglia_facce(m, lati)
    ci = len(V); V = np.vstack([V, P[0], P[-1]]); dorso = np.r_[dorso, 0, 0]
    F = np.vstack([F, tappo(ci, np.arange(lati)[::-1]), tappo(ci + 1, np.arange((m - 1) * lati, m * lati))])
    s = np.r_[np.repeat(t * L, lati), 0, L]; uu = np.r_[np.tile(np.arange(lati) / lati * 2 * math.pi * r, m), 0, 0]
    U = np.stack([uu / tile[0], s / tile[1]], -1)
    cap = np.zeros(len(V)); cap[-2:] = 1; cap[:lati] = 0.6; cap[(m - 1) * lati:m * lati] = 0.6
    return V, F, U, {"dorso": dorso, "cap": cap, "s": s, "L": L}


def asse_legno(c, lungo, largo, spesso, seme, asse=(0, 0, 1), larghezza_dir=(1, 0, 0), punta="piatta", passo=0.025, nl=4, ns=2,
               storta=0.004, tile=(0.25, 0.8), spacco=0.0):
    """Asse o stecca: centro della base c, lungo l'asse, larga nella direzione data. punta: piatta, lancia, tonda, spezzata, smussata.
    Sezione suddivisa (nl × ns) per piegarsi e prendere colore. spacco: fessura dalla punta (asse vecchia)."""
    rng = np.random.default_rng(abs(int(seme))); c = np.asarray(c, float); A = np.asarray(asse, float); A /= np.linalg.norm(A)
    W = np.asarray(larghezza_dir, float); W = W - A * (W @ A); W /= np.linalg.norm(W); S = np.cross(A, W)
    m = max(int(lungo / passo), 3); t = np.linspace(0, 1, m)
    # contorno rettangolare suddiviso (in senso antiorario visto dalla punta)
    xs = np.linspace(-1, 1, nl + 1); ys = np.linspace(-1, 1, ns + 1)
    cont = [(x, -1) for x in xs[:-1]] + [(1, y) for y in ys[:-1]] + [(x, 1) for x in xs[::-1][:-1]] + [(-1, y) for y in ys[::-1][:-1]]
    cont = np.array(cont, float); k = len(cont)
    V = np.zeros((m, k, 3))
    lw = np.ones(m)
    if punta == "lancia": lw = np.where(t > 1 - 0.14 * largo / lungo * 3, np.clip((1 - t) / (0.14 * largo / lungo * 3), 0.05, 1), 1)
    if punta == "tonda":
        zt = (1 - t) * lungo; rr = largo / 2; lw = np.where(zt < rr, np.sqrt(np.clip(1 - ((rr - zt) / rr) ** 2, 0.02, 1)), 1)
    if punta == "smussata":
        zt = (1 - t) * lungo; lw = np.where(zt < largo * 0.3, 0.55 + 0.45 * zt / (largo * 0.3), 1)
    for i in range(m):
        w = largo / 2 * lw[i] * (1 + 0.02 * math.sin(i * 0.7 + seme)); s_ = spesso / 2
        x = cont[:, 0] * w; y = cont[:, 1] * s_
        if spacco > 0 and t[i] > 1 - spacco: x = x + np.sign(cont[:, 0]) * 0.004 * (t[i] - (1 - spacco)) / spacco * (np.abs(cont[:, 0]) < 0.5)
        flesso = storta * lungo * 4 * t[i] * (1 - t[i])
        V[i] = c[None] + A[None] * (t[i] * lungo) + W[None] * x[:, None] + S[None] * (y + flesso)[:, None]
    if punta == "spezzata":
        sch = rumore3(V.reshape(-1, 3), 25, 4, seme) * largo * 0.8
        zt = ((V.reshape(-1, 3) - c) @ A); lim = lungo - largo * 0.6 + sch
        Vf = V.reshape(-1, 3); fuori = zt > lim; Vf[fuori] -= np.outer(zt[fuori] - lim[fuori], A); V = Vf.reshape(m, k, 3)
    V = V.reshape(-1, 3)
    V = V + np.outer(rumore3(V, 30, 4, seme + 3) * 0.0012, S)            # superficie spaccata a mano, non piallata
    F = griglia_facce(m, k)
    ci = len(V); V = np.vstack([V, c + A * 0, c + A * lungo * (1 if punta not in ("lancia",) else 1)])
    F = np.vstack([F, tappo(ci, np.arange(k)[::-1]), tappo(ci + 1, np.arange((m - 1) * k, m * k))])
    s = np.r_[np.repeat(t * lungo, k), 0, lungo]
    per = np.r_[np.tile(np.where(np.abs(cont[:, 1]) > 0.99, cont[:, 0] * largo / 2, cont[:, 1] * spesso / 2 + largo), m), 0, 0]
    U = np.stack([per / tile[0], s / tile[1]], -1)
    cap = np.zeros(len(V)); cap[-2:] = 1
    return V, F, U, {"s": s, "cap": cap, "L": lungo}


def chiodo(p, normale, r=0.007, seme=0):
    """Testa di chiodo forgiato: cupoletta a 4 facce di martello."""
    n = np.asarray(normale, float); n /= np.linalg.norm(n)
    V, F, _ = blocco((2 * r, 2 * r, 0.9 * r), 2, seme, spigolo=0.5, rumore=0.08, fratture=0)
    # porta l'asse z del blocco sulla normale
    z = np.array([0, 0, 1.0]); v = np.cross(z, n); s = np.linalg.norm(v); c = z @ n
    if s > 1e-6:
        vx = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); Rm = np.eye(3) + vx + vx @ vx * ((1 - c) / s ** 2)
        V = V @ Rm.T
    return V + np.asarray(p)[None] + n[None] * r * 0.2, F


def verga(P, r0, r1, seme, lati=6, tile=(0.12, 0.5)):
    """Verga (pollone) lungo il percorso P: si assottiglia da r0 a r1, nodi leggeri, punta tagliata in sbieco."""
    P = np.asarray(P, float); m = len(P); t = np.linspace(0, 1, m)
    rng = np.random.default_rng(abs(int(seme)))
    rr = (r0 + (r1 - r0) * t) * (1 + 0.07 * np.exp(-((t * 7 + rng.uniform(0, 1)) % 1 - 0.5) ** 2 / 0.004))
    V, F, info = tubo(P, rr, lati)
    k = lati; ci = len(V); V = np.vstack([V, P[0], P[-1]])
    F = np.vstack([F, tappo(ci, np.arange(k)[::-1]), tappo(ci + 1, np.arange((m - 1) * k, m * k))])
    s = np.r_[info["s"], 0, info["s"][-1]]; th = np.r_[info["th"], 0, 0]
    U = np.stack([th / (2 * math.pi) * 2 * math.pi * r0 / tile[0], s / tile[1]], -1)
    cap = np.zeros(len(V)); cap[-2:] = 1
    return V, F, U, {"s": s, "t": np.r_[info["t"], 0, 1], "cap": cap}


def torciglione(a, b, r, giri, seme, fili=2, lati=5, passo=0.02):
    """Legatura ritorta (due o tre verghe attorcigliate) da a a b: cima del graticcio, legacci."""
    a, b = np.asarray(a, float), np.asarray(b, float); L = np.linalg.norm(b - a); m = max(int(L / passo), 6)
    d = (b - a) / L; u = np.cross(d, [0, 0, 1.0]); u = u / (np.linalg.norm(u) + 1e-9) if np.linalg.norm(u) > 1e-6 else np.array([1.0, 0, 0]); w = np.cross(d, u)
    out = []
    for f in range(fili):
        ph = f * 2 * math.pi / fili; t = np.linspace(0, 1, m); an = ph + t * giri * 2 * math.pi
        P = a[None] + t[:, None] * (b - a)[None] + (np.cos(an)[:, None] * u[None] + np.sin(an)[:, None] * w[None]) * r * 1.1
        out.append(verga(P, r, r * 0.8, seme + f, lati=lati))
    return out


# ======================================================================= foglie
def foglia_forma(tipo):
    """Contorno (x lungo la nervatura 0-1, y metà larghezza) di una foglia. Dal reale (iconografia botanica)."""
    x = np.linspace(0, 1, 7)
    if tipo == "biancospino":                                          # lobata, corta
        y = 0.42 * np.sin(math.pi * x ** 0.8) * (1 + 0.25 * np.sin(x * 14))
    elif tipo == "nocciolo":                                           # tonda a punta
        y = 0.5 * np.sin(math.pi * x ** 0.7) ** 0.8
    elif tipo == "ortica":                                             # cuore dentato
        y = 0.38 * np.sin(math.pi * x ** 0.6) * (1 + 0.15 * np.sign(np.sin(x * 40)))
    elif tipo == "rovo":
        y = 0.36 * np.sin(math.pi * x ** 0.75) * (1 + 0.1 * np.sign(np.sin(x * 30)))
    elif tipo == "zucca":                                              # larga a lobi
        y = 0.55 * np.sin(math.pi * x ** 0.55) * (1 + 0.3 * np.abs(np.sin(x * 9)))
    elif tipo == "cavolo":
        y = 0.6 * np.sin(math.pi * x ** 0.5) ** 0.7
    else:
        y = 0.3 * np.sin(math.pi * x)
    return x, y


def foglie(punti, normali, grandezze, seme, tipo="biancospino", colori=None, piega=0.35, dove_su=None):
    """Una lamina per punto: base nel punto, girata verso la normale (luce) con un po' di caso, piegata sulla nervatura.
    Ogni foglia: 7 sezioni × 3 vertici (bordo, nervatura, bordo) = 12 quad. Torna V, F, C (lineari)."""
    rng = np.random.default_rng(abs(int(seme))); x, y = foglia_forma(tipo); ns = len(x)
    n = len(punti); V = np.zeros((n, ns, 3, 3)); C = np.zeros((n, ns, 3, 3))
    pal = colori or [[0.20, 0.33, 0.10], [0.26, 0.40, 0.12], [0.16, 0.28, 0.09], [0.32, 0.42, 0.14]]
    pal = lin(np.array(pal))
    for i in range(n):
        nm = normali[i] + rng.normal(0, 0.55, 3); nm /= np.linalg.norm(nm) + 1e-9
        dl = np.cross(nm, rng.normal(size=3)); dl /= np.linalg.norm(dl) + 1e-9          # direzione della nervatura
        dl = dl * 0.6 + nm * 0.5; dl -= nm * (dl @ nm) * 0.6; dl /= np.linalg.norm(dl) + 1e-9
        side = np.cross(nm, dl); g = grandezze[i]
        cur = rng.uniform(0.1, 0.5)
        for j in range(ns):
            base = punti[i] + dl * x[j] * g - nm * cur * g * x[j] ** 2
            for q, s in enumerate((-1, 0, 1)):
                V[i, j, q] = base + side * s * y[j] * g + nm * (piega * g * y[j] * (abs(s)) * 0.4)
        c0 = pal[rng.integers(len(pal))] * rng.uniform(0.8, 1.15)
        sh = np.array([0.85, 1.0, 0.85])[None, :, None] * (0.9 + 0.2 * x[:, None, None])
        C[i] = c0[None, None] * sh
        C[i, :, 1] *= 1.12                                               # nervatura più chiara
    F1 = []
    for j in range(ns - 1):
        for q in range(2):
            a = j * 3 + q; F1.append([a, a + 1, a + 4, a + 3])
    F1 = np.array(F1); F = (F1[None] + (np.arange(n) * ns * 3)[:, None, None]).reshape(-1, 4)
    return V.reshape(-1, 3), F, C.reshape(-1, 3)


def fiori(punti, seme, colore=(0.96, 0.95, 0.9), r=0.008, petali=5):
    """Fiorellini a 5 petali (biancospino, rovo): disco + petali come quad, centro giallo."""
    rng = np.random.default_rng(abs(int(seme))); V = []; F = []; C = []; base = 0
    for p in punti:
        nm = rng.normal(size=3); nm[2] = abs(nm[2]) + 0.8; nm /= np.linalg.norm(nm)
        u = np.cross(nm, [1, 0, 0.3]); u /= np.linalg.norm(u); w = np.cross(nm, u)
        V.append(p); C.append(lin([0.85, 0.72, 0.25]))
        for k in range(petali):
            a = 2 * math.pi * k / petali; d1 = math.cos(a) * u + math.sin(a) * w; d2 = math.cos(a + 0.6) * u + math.sin(a + 0.6) * w; d0 = math.cos(a - 0.6) * u + math.sin(a - 0.6) * w
            V += [p + d0 * r * 0.5, p + d1 * r * 1.1 + nm * r * 0.15, p + d2 * r * 0.5]; C += [lin(colore)] * 3
            F.append([base, base + 1 + 3 * k, base + 2 + 3 * k, base + 3 + 3 * k])
        base += 1 + 3 * petali
    return np.array(V), np.array(F), np.array(C)


def ciuffo_erba(c, alto, seme, fili=9, colore=(0.42, 0.5, 0.22), secco=0.0, spighe=False):
    """Ciuffo di fili d'erba: ogni filo un nastro curvo a 3 tratti che si assottiglia."""
    rng = np.random.default_rng(abs(int(seme))); V = []; F = []; C = []; b = 0
    for k in range(fili):
        a = rng.uniform(0, 6.28); incl = rng.uniform(0.1, 0.7); h = alto * rng.uniform(0.6, 1.1); w = rng.uniform(0.004, 0.008)
        d = np.array([math.cos(a), math.sin(a), 0]); side = np.array([-math.sin(a), math.cos(a), 0])
        p0 = np.asarray(c) + d * rng.uniform(0, 0.03)
        col = lin(np.array(colore) * rng.uniform(0.8, 1.15)) * (1 - secco) + lin([0.62, 0.55, 0.36]) * secco * rng.uniform(0.8, 1.1)
        for j in range(4):
            t = j / 3; p = p0 + d * math.sin(incl) * h * t ** 1.6 + np.array([0, 0, h * t * (1 - 0.25 * incl * t)])
            ww = w * (1 - t * 0.95); V += [p - side * ww, p + side * ww]
            C += [col * (0.55 + 0.45 * t)] * 2
        for j in range(3): F.append([b + 2 * j, b + 2 * j + 1, b + 2 * j + 3, b + 2 * j + 2])
        b += 8
        if spighe and k % 3 == 0:
            p = V[-1]; e = np.array([0, 0, 0.05])
            V += [p - side * 0.004, p + side * 0.004, p + side * 0.003 + e, p - side * 0.003 + e]; C += [lin([0.6, 0.55, 0.35])] * 4
            F.append([b, b + 1, b + 2, b + 3]); b += 4
    return np.array(V), np.array(F), np.array(C)


# ------------------------------------------------------------------ prato a carte (metodo dei giochi: quad incrociati con steli
# disegnati in un atlante RGBA; una «pelle» d'erba vista da vicino sembra un piumone, le carte no: lezione dei campi, 25/12)
def tela_erba(seme, verde, secco_col, quota_secco=0.2, varianti=4, W=160, Hp=256, fiori=0.0, colori_fiori=((0.95, 0.93, 0.85), (0.95, 0.82, 0.2), (0.55, 0.45, 0.85))):
    """Atlante RGBA in sRGB (varianti in fila): fili d'erba che salgono dal basso, più scuri alla base, qualche spighetta e fiore."""
    rt = np.random.default_rng(abs(int(seme))); im = np.zeros((Hp, W * varianti, 4))
    verde = np.asarray(verde, float); secco_col = np.asarray(secco_col, float)
    def linea(v, x0, y0, x1, y1, w, col, curva=0.0):
        n = int(max(abs(y1 - y0), abs(x1 - x0))) * 2 + 2; t = np.linspace(0, 1, n)
        xs = x0 + (x1 - x0) * t ** (1 + curva) ; ys = y0 + (y1 - y0) * t
        for k in range(n):
            ww = w * (1 - 0.85 * t[k]); r = int(math.ceil(ww))
            for dx in range(-r, r + 1):
                if abs(dx) > ww + 0.5: continue
                xi = int(np.clip(round(xs[k] + dx), v * W, v * W + W - 1)); yi = int(np.clip(round(ys[k]), 0, Hp - 1))
                im[yi, xi, :3] = np.clip(col * (0.38 + 0.75 * t[k]) * (1 - 0.12 * (dx + r) / (2 * r + 1)), 0, 1); im[yi, xi, 3] = 1
    for v in range(varianti):
        for k in range(int(rt.integers(30, 44))):
            x0 = v * W + rt.uniform(10, W - 10); hgt = Hp * rt.uniform(0.35, 0.97); lean = rt.normal(0, 22)
            c = (secco_col if rt.random() < quota_secco else verde) * rt.uniform(0.75, 1.2)
            linea(v, x0, Hp - 1, x0 + lean, Hp - hgt, rt.uniform(1.6, 3.0), c, curva=rt.uniform(0.2, 1.4))
            if rt.random() < 0.12:                                     # spighetta da fieno
                xe = x0 + lean; ye = Hp - hgt
                for j in range(5):
                    yy, xx = int(ye + j * 4), int(xe + (2 if j % 2 else -2))
                    im[max(yy - 2, 0):yy + 3, max(xx - 1, v * W):xx + 2, :3] = secco_col * 1.1; im[max(yy - 2, 0):yy + 3, max(xx - 1, v * W):xx + 2, 3] = 1
            if fiori and rt.random() < fiori:                          # fiorellini di prato (margherite, ranuncoli, trifoglio)
                xe = int(x0 + lean * 0.8); ye = int(Hp - hgt * 0.8); cf = np.array(colori_fiori[int(rt.integers(len(colori_fiori)))])
                yy, xx = np.mgrid[-4:5, -4:5]; m = (xx ** 2 + yy ** 2) <= 14
                Y = np.clip(ye + yy[m], 0, Hp - 1); X = np.clip(xe + xx[m], v * W, v * W + W - 1)
                im[Y, X, :3] = cf; im[Y, X, 3] = 1; im[np.clip(ye, 0, Hp - 1), np.clip(xe, v * W, v * W + W - 1), :3] = (0.85, 0.7, 0.2)
    return im


def carte_da_tela(nome, tela, quads, nv=4):
    """quads: lista (p0, p1, p2, p3, variante) -> oggetto «carte <nome>» con materiale ad alfa (ROUND -> alphaMode MASK nel glTF)."""
    import bpy
    if not quads: return None
    img = bpy.data.images.new("tela_" + nome, tela.shape[1], tela.shape[0], alpha=True)
    img.pixels.foreach_set(np.flipud(np.clip(tela, 0, 1)).astype(np.float32).ravel()); img.file_format = "PNG"; img.pack()
    V = np.array([q[:4] for q in quads], np.float32).reshape(-1, 3); nq = len(quads)
    F_ = np.arange(nq * 4, dtype=np.int32).reshape(-1, 4)
    UV = np.array([[(q[4] / nv, 0), ((q[4] + 1) / nv, 0), ((q[4] + 1) / nv, 1), (q[4] / nv, 1)] for q in quads], np.float32)
    me = bpy.data.meshes.new("carte " + nome); me.vertices.add(len(V)); me.vertices.foreach_set("co", V.ravel())
    me.loops.add(F_.size); me.loops.foreach_set("vertex_index", F_.ravel()); me.polygons.add(nq)
    me.polygons.foreach_set("loop_start", np.arange(0, F_.size, 4)); me.polygons.foreach_set("loop_total", np.full(nq, 4)); me.update()
    me.uv_layers.new(name="UV").data.foreach_set("uv", UV.ravel())
    mt_ = bpy.data.materials.new("carte " + nome); mt_.use_nodes = True; nt_ = mt_.node_tree; pp = nt_.nodes["Principled BSDF"]; pp.inputs["Roughness"].default_value = 0.85
    t_ = nt_.nodes.new("ShaderNodeTexImage"); t_.image = img; nt_.links.new(t_.outputs["Color"], pp.inputs["Base Color"])
    rnd = nt_.nodes.new("ShaderNodeMath"); rnd.operation = "ROUND"; nt_.links.new(t_.outputs["Alpha"], rnd.inputs[0]); nt_.links.new(rnd.outputs[0], pp.inputs["Alpha"])
    mt_.use_backface_culling = False; me.materials.append(mt_)
    ob = bpy.data.objects.new("carte " + nome, me); bpy.context.scene.collection.objects.link(ob); return ob


def quad_incrociati(x, y, z, alto, largo, seme, nv=4, piega=0.08):
    """Due carte incrociate per ciuffo, un po' inclinate. x, y, z, alto: array. Torna la lista dei quad."""
    rng = np.random.default_rng(abs(int(seme))); out = []
    for i in range(len(x)):
        a0 = rng.uniform(0, math.pi); v = int(rng.integers(nv)); h = alto[i]; lx, ly = rng.normal(0, piega) * h, rng.normal(0, piega) * h
        for a in (a0, a0 + math.pi / 2):
            dx, dy = math.cos(a) * largo / 2, math.sin(a) * largo / 2; z0 = z[i] - 0.015
            out.append(((x[i] - dx, y[i] - dy, z0), (x[i] + dx, y[i] + dy, z0), (x[i] + dx + lx, y[i] + dy + ly, z0 + h), (x[i] - dx + lx, y[i] - dy + ly, z0 + h), v))
    return out


def tela_fogliame(seme, colori, tipo="biancospino", varianti=4, W=256, Hp=256, fiori=0.0, fiore_col=(0.96, 0.95, 0.9), rami=(0.3, 0.24, 0.18)):
    """Atlante RGBA (sRGB) di rametti fogliosi: ramo che sale, foglie ovali o lobate disposte a spirale, ombra verso il centro.
    Serve alle siepi e alle chiome viste da vicino: le carte chiudono la massa, le foglie 3D fanno il bordo."""
    rt = np.random.default_rng(abs(int(seme))); im = np.zeros((Hp, W * varianti, 4))
    pal = [np.asarray(c, float) for c in colori]
    lung = {"biancospino": 9, "nocciolo": 16, "rovo": 12, "salice": 14}.get(tipo, 10)
    larg = {"biancospino": 6, "nocciolo": 11, "rovo": 7, "salice": 3.5}.get(tipo, 6)
    def foglia(v, xc, yc, ang, sc, col):
        L, Wd = lung * sc, larg * sc
        yy, xx = np.mgrid[int(yc - L - 2):int(yc + L + 3), int(xc - L - 2):int(xc + L + 3)]
        ca, sa = math.cos(ang), math.sin(ang); u = ((xx - xc) * ca + (yy - yc) * sa) / L; w = (-(xx - xc) * sa + (yy - yc) * ca) / Wd
        prof = np.sqrt(np.clip(1 - u ** 2, 0, 1))
        if tipo == "biancospino": prof = prof * (0.75 + 0.25 * np.abs(np.sin(u * 7)))
        m = (np.abs(w) < prof) & (u > -1) & (u < 1)
        X = np.clip(xx[m], v * W, v * W + W - 1); Y = np.clip(yy[m], 0, Hp - 1)
        luce = 0.8 + 0.3 * (1 - np.abs(w[m])) + 0.15 * (w[m] > 0)
        im[Y, X, :3] = np.clip(col * luce[:, None], 0, 1); im[Y, X, 3] = 1
        nerv = m & (np.abs(w) < 0.08)
        im[np.clip(yy[nerv], 0, Hp - 1), np.clip(xx[nerv], v * W, v * W + W - 1), :3] = np.clip(col * 1.25, 0, 1)
    for v in range(varianti):
        for b in range(int(rt.integers(3, 6))):                        # rametti che partono dal basso e si aprono
            x0 = v * W + rt.uniform(40, W - 40); y0 = Hp - 2; ang0 = -math.pi / 2 + rt.normal(0, 0.45); L0 = Hp * rt.uniform(0.6, 0.95)
            pts = []
            for k in range(40):
                t = k / 39; pts.append((x0 + math.cos(ang0) * L0 * t + rt.normal(0, 1.2), y0 + math.sin(ang0) * L0 * t))
            for (x, y) in pts[::2]:
                im[int(np.clip(y, 0, Hp - 1)), int(np.clip(x, v * W, v * W + W - 1)), :3] = rami; im[int(np.clip(y, 0, Hp - 1)), int(np.clip(x, v * W, v * W + W - 1)), 3] = 1
            for k, (x, y) in enumerate(pts[4:]):
                if k % 2: continue
                t = k / len(pts); depth = 0.55 + 0.45 * t                  # più scure in basso e dentro
                for s in (-1, 1):
                    if rt.random() < 0.25: continue
                    a = ang0 + s * rt.uniform(0.6, 1.3); sc = rt.uniform(0.75, 1.25)
                    foglia(v, x + math.cos(a) * lung * sc * 0.8, y + math.sin(a) * lung * sc * 0.8, a, sc, pal[int(rt.integers(len(pal)))] * depth * rt.uniform(0.85, 1.1))
                if fiori and rt.random() < fiori:
                    yy, xx = np.mgrid[-4:5, -4:5]; m = xx ** 2 + yy ** 2 <= 12
                    X = np.clip(int(x) + 5 + xx[m], v * W, v * W + W - 1); Y = np.clip(int(y) + yy[m], 0, Hp - 1); im[Y, X, :3] = fiore_col; im[Y, X, 3] = 1
    return im


def carte_su_superficie(punti, normali, grandezza, seme, nv=4):
    """Carte di fogliame posate su una superficie (siepe, chioma): ogni carta è un quad girato verso fuori con un po' di caso."""
    rng = np.random.default_rng(abs(int(seme))); out = []
    for i in range(len(punti)):
        n = normali[i] + rng.normal(0, 0.35, 3); n /= np.linalg.norm(n) + 1e-9
        su = np.array([0, 0, 1.0]) - n * n[2]; su = su / (np.linalg.norm(su) + 1e-9) if np.linalg.norm(su) > 1e-3 else np.array([1.0, 0, 0])
        lato = np.cross(n, su); g = grandezza[i]; ang = rng.normal(0, 0.5); ca, sa = math.cos(ang), math.sin(ang)
        su, lato = ca * su + sa * lato, -sa * su + ca * lato
        p = punti[i] - su * g * 0.35; v = int(rng.integers(nv))
        out.append((p - lato * g / 2, p + lato * g / 2, p + lato * g / 2 + su * g + n * g * 0.15, p - lato * g / 2 + su * g + n * g * 0.15, v))
    return out
