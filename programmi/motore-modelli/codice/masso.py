# Masso intero appoggiato (E2111) come pezzo della libreria di regole (24/12).
# Dallo zero generativo dello studio (ricerca-reale/ambienti/E211/script/genera.py): ellissoide 1 : b/a : c/a ->
# K piani di frattura -> rugosità a legge di potenza -> posa stabile con faccia d'appoggio.
# Differenza dallo studio: la rugosità usa rumore a VALORI in 3D (reticolo casuale interpolato) invece della somma
# di seni, che lasciava un disegno a griglia (LIM-E211-04). Ampiezza ed esponente restano quelli tarati (E211-R11).
# Uso: python3 masso.py SEME CARTELLA  -> CARTELLA/masso.blend + masso.json
import os, sys, json
import numpy as np, trimesh
from scipy.ndimage import map_coordinates
QUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, QUI)
from regole import RICERCA as _RICERCA   # dati degli studi: variabile RICERCA, cartella del progetto o copia nel motore
E211 = os.path.join(_RICERCA, "ambienti", "E211")
sys.path.insert(1, os.path.join(E211, "script"))
from schede import RegoleSchede

def rumore3(P, f, rng):
    """Rumore a valori 3D a frequenza f (celle per unità), media 0, scarto 1: niente periodicità."""
    lo = P.min(0); n = int(np.ceil((P.max(0) - lo).max() * f)) + 4
    g = rng.normal(size=(n, n, n)).astype(np.float32)
    c = ((P - lo) * f + 1.5).T
    v = map_coordinates(g, c, order=3, mode="nearest"); return v / (v.std() + 1e-9)

def roccia(ba, ca, K, rug, beta, freq, seme, suddivisioni=6):
    rng = np.random.default_rng(seme)
    s = trimesh.creation.icosphere(subdivisions=suddivisioni)
    v = s.vertices * np.array([1.0, ba, ca]) * 0.5
    n0 = trimesh.Trimesh(v.copy(), s.faces, process=False).vertex_normals.copy()   # normali dell'ellissoide: continue
    for _ in range(int(round(K))):                                   # fratture: piani che tagliano 4-30% del raggio
        n = rng.normal(size=3); n /= np.linalg.norm(n)
        h = (v @ n).max(); d = h * (1 - rng.uniform(0.04, 0.30))
        o = v @ n - d; sel = o > 0; v[sel] -= o[sel, None] * n
    m = trimesh.Trimesh(v, s.faces, process=False)
    P = m.vertices; disp = np.zeros(len(P))
    for fq in freq: disp += rumore3(P, fq, rng) * fq ** (-beta)
    disp *= rug / (disp.std() + 1e-9)
    m.vertices = P + n0 * disp[:, None]          # lungo le normali dell'ellissoide: niente crepe sugli spigoli
    return m, disp

def appoggia(m, t):
    """Regola «faccia d'appoggio»: nella posa stabile la base si spiana fino a t·H."""
    from rlib_e import posa
    mp, _ = posa(m); v = mp.vertices.copy(); z0 = v[:, 2].min(); H = v[:, 2].max() - z0
    v[:, 2] = np.maximum(v[:, 2], z0 + t * H); mp.vertices = v; return mp

def da_tabella(x, tab, kx, ky): xs = [r[kx] for r in tab]; o = np.argsort(xs); return float(np.interp(x, np.array(xs)[o], np.array([r[ky] for r in tab])[o]))

def _variabile(sv, sezione, vid):
    for v in sv["sezioni"][sezione]:
        if v["id"] == vid: return {x["id"]: x.get("frequenza", 0.0) for x in v["valori"]}
    return {}

def _estrai(r, freq, ammessi=None):
    ids = [k for k in freq if ammessi is None or k in ammessi] or list(ammessi or freq)
    p = np.array([max(freq.get(k, 0.0), 1e-6) for k in ids]); return ids[int(r.choice(len(ids), p=p / p.sum()))]

def fili_d_erba(rng, centri_r, n, h, col):
    """Ciuffi d'erba: triangoli sottili attorno alla base (centri_r: funzione che dà un punto a terra)."""
    V, F, C = [], [], []
    for _ in range(n):
        x, y = centri_r(); a = rng.uniform(0, 2 * np.pi); hh = rng.uniform(*h); w = rng.uniform(0.004, 0.008)
        lx, ly = rng.normal(0, 0.25) * hh, rng.normal(0, 0.25) * hh
        k = len(V); V += [(x - w * np.cos(a), y - w * np.sin(a), 0.0), (x + w * np.cos(a), y + w * np.sin(a), 0.0), (x + lx, y + ly, hh)]
        F.append((k, k + 1, k + 2)); t = np.array(col[rng.integers(len(col))]) * rng.uniform(0.7, 1.2); C += [t * 0.6, t * 0.6, t]
    return np.array(V), np.array(F), np.array(C)

def dimple(m, centro, raggio, prof, forma=None):
    """Incavo nella superficie (coppella, foro di cuneo, solco): sposta i vertici vicini verso l'interno."""
    v = m.vertices.copy(); n = m.vertex_normals; d = v - centro
    if forma is None: w = np.clip(1 - (np.linalg.norm(d, axis=1) / raggio) ** 2, 0, 1)
    else: w = forma(d)
    v -= n * (prof * w)[:, None]; m.vertices = v; return w

def sasso(L, rng, ba=None, ca=None, K=None, rug=0.038, su=None):
    ba = ba or rng.uniform(0.65, 0.95); ca = ca or rng.uniform(0.45, 0.7) * ba; K = rng.integers(2, 12) if K is None else K
    m, disp = roccia(ba, ca, K, rug, su["esponente"], su["frequenze"], int(rng.integers(1e9)), suddivisioni=4)
    m = appoggia(m, rng.uniform(0.05, 0.15)); m.apply_scale(L / m.extents[:2].max())
    b = m.bounds; m.apply_translation([-(b[0, 0] + b[1, 0]) / 2, -(b[0, 1] + b[1, 1]) / 2, -b[0, 2]]); return m, disp

if __name__ == "__main__":
    SEME, OUT = int(sys.argv[-2]), sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
    from regole import RICERCA, CARTELLA_REGOLE
    import glob
    R = RegoleSchede("masso", SEME)       # stato dalle schede; forma, giacitura, taglia, copertura… dalla scheda delle variabili
    SC = R._scelte; REG = json.load(open(os.path.join(CARTELLA_REGOLE, "masso.json"), encoding="utf-8")); MS = REG["masso"]; avvisi = []
    sv = json.load(open(os.path.join(RICERCA, "schede-variabili", "masso.json"), encoding="utf-8")); fq = lambda a, b: _variabile(sv, a, b)
    giacitura = SC.get("giacitura") or _estrai(R.caso("giacitura"), fq("forma_base", "giacitura"))
    forma = SC.get("forma") or _estrai(R.caso("forma"), fq("forma_base", "forma"))
    taglia = SC.get("taglia") or _estrai(R.caso("taglia"), fq("forma_base", "taglia"))
    copertura = SC.get("copertura") or _estrai(R.caso("copertura"), fq("sopra_addosso", "copertura"))
    al_piede = SC.get("al_piede") or _estrai(R.caso("al_piede"), fq("attorno", "al_piede"), [k for k in fq("attorno", "al_piede") if k not in REG["variabili"]["non_costruibili"]["al_piede"]])
    superficie = SC.get("superficie") or _estrai(R.caso("superficie"), fq("struttura", "superficie"))
    segni = SC.get("segni_umani") or _estrai(R.caso("segni"), fq("struttura", "segni_umani"))
    pietra_v = SC.get("pietra") or _estrai(R.caso("pietra"), fq("materiali_finitura_decoro", "pietra"))
    sk = json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", MS["file_pietra"][pietra_v] + ".json"), encoding="utf-8"))
    if forma == "lastra" and pietra_v not in ("ardesia_o_scisto", "arenaria", "calcare"): avvisi.append(f"lastra di «{pietra_v}»: di solito si sfalda così ardesia, arenaria o calcare")
    R.registro["scelte"].update({"giacitura": giacitura, "forma": forma, "taglia": taglia, "copertura": copertura, "al_piede": al_piede,
                                 "superficie": superficie, "segni_umani": segni, "pietra": pietra_v})
    rg = R.caso("misure_forma")
    ba, ca = R.misura("b_su_a"), R.misura("c_su_a"); ca = min(ca, ba * 0.98)
    cont, fac = R.misura("contatto"), R.misura("faccette")
    L = float(rg.uniform(*MS["taglia_m"][taglia]))
    CA = json.load(open(os.path.join(E211, "dati/calibrazione_appoggio.json")))
    cal = json.load(open(os.path.join(E211, "dati/calibrazione.json")))
    medie = {}
    for r in cal:
        if r["raccordo"] == 0: medie.setdefault(r["K"], []).append(r["quota"])
    tabK = [{"K": k, "q": float(np.mean(q))} for k, q in medie.items() if k <= 24]
    K = da_tabella(fac, tabK, "q", "K"); t = da_tabella(cont, CA, "contatto", "t")
    su = R.dati["superficie"]["rugosita"]; rug = su["ampiezza_su_L"]
    if forma == "arrotondato": K = min(K, rg.uniform(1, 6))
    elif forma == "spigoloso": K = max(K, rg.uniform(11, 18))
    elif forma == "lastra": ba, ca, K = rg.uniform(0.7, 0.95), rg.uniform(0.12, 0.25), rg.uniform(3, 8)
    elif forma == "blocco_squadrato": K = rg.uniform(1, 3); rug *= 0.6
    if superficie == "levigata_dall_acqua": rug *= 0.35; K = min(K, 3)
    m, disp = roccia(ba, ca, K, rug, su["esponente"], su["frequenze"], SEME * 100 + 7)
    if forma == "blocco_squadrato":                     # sei tagli lungo gli assi: un blocco con gli spigoli consumati
        v = m.vertices.copy()
        for ax in range(3):
            for sg in (1, -1):
                h = (v[:, ax] * sg).max(); d = h * (1 - rg.uniform(0.25, 0.4)); o = v[:, ax] * sg - d; sel = o > 0; v[sel, ax] -= o[sel] * sg
        m.vertices = v
    if forma == "lastra":                               # la lastra giace sul lato largo: niente ricerca della posa stabile
        v = m.vertices.copy(); z0 = v[:, 2].min(); v[:, 2] = np.maximum(v[:, 2], z0 + t * 0.5 * m.extents[2]); m.vertices = v
    else: m = appoggia(m, t)
    s = L / m.extents[:2].max(); m.apply_scale(s); disp = disp * s
    b = m.bounds; m.apply_translation([-(b[0, 0] + b[1, 0]) / 2, -(b[0, 1] + b[1, 1]) / 2, -b[0, 2]])
    H0 = float(m.extents[2]); pezzi = []         # (nome, trimesh, colori per vertice)
    rng = np.random.default_rng(SEME * 100 + 8)
    def colora(mm, dd, fresco=None):
        base = np.array(np.mean(sk["tinte"], 0)); P = mm.vertices / max(L, 0.3)
        ch = sk["chiazze"] * rumore3(P, 6, rng) + sk["grana"] * rumore3(P, 30, rng)
        cavi = np.clip(-dd / (np.abs(dd).std() + 1e-9), 0, 2.5) * 0.12 if dd is not None and len(dd) == len(mm.vertices) else 0
        c = base[None, :] * (1 + ch - cavi)[:, None]
        if superficie == "a_strati_o_venature":
            nv = np.array([0.3, 0.2, 0.93]); nv /= np.linalg.norm(nv); lam = rg.uniform(0.03, 0.07) * max(L, 0.3)
            band = np.sin(2 * np.pi * (mm.vertices @ nv) / lam + 2 * rumore3(P, 3, rng))
            c = c * (1 + 0.18 * band)[:, None]
        if fresco is not None: c = np.where(fresco[:, None], np.minimum(c * 1.25, 1), c)
        return c
    # spaccato in due: due metà tagliate da un piano, la seconda un po' scostata; facce del taglio più chiare
    if forma == "spaccato_in_due":
        # due copie del masso, ognuna spianata sul piano del taglio (come una frattura): niente triangolazione dei tappi
        nrm = np.array([rg.normal(), rg.normal(), 0.15]); nrm /= np.linalg.norm(nrm); org = m.centroid
        gap = rg.uniform(0.04, 0.09) * L
        for nome, sg in (("masso", 1.0), ("masso_metà", -1.0)):
            mm = m.copy(); v = mm.vertices.copy(); o = (v - org) @ (sg * nrm); sel = o > 0; v[sel] -= o[sel, None] * (sg * nrm)[None, :]
            v += sg * nrm * (-gap / 2); mm.vertices = v; fr = sel.copy()
            pezzi.append((nome, mm, colora(mm, disp, fr)))
    else: pezzi.append(("masso", m, colora(m, disp)))
    # a gruppo: altri 2-4 massi simili accostati, uno appoggiato sopra
    if giacitura == "accatastato_o_a_gruppo":
        for k in range(int(rg.integers(2, 5))):
            Lk = L * rg.uniform(0.5, 0.9); mk, dk = sasso(Lk, rg, K=int(K) if forma == "spigoloso" else int(rg.integers(1, 6)), rug=rug, su=su)
            ang = rg.uniform(0, 2 * np.pi); rr = (L + Lk) * 0.42
            mk.apply_translation([rr * np.cos(ang), rr * np.sin(ang), 0])
            pezzi.append((f"masso_{k + 2}", mk, colora(mk, dk)))
        mk, dk = sasso(L * rg.uniform(0.4, 0.6), rg, rug=rug, su=su); mk.apply_translation([0, 0, H0 * 0.78]); pezzi.append(("masso_sopra", mk, colora(mk, dk)))
    # interrato: il masso affonda; attorno un collare di terra smossa
    aff = 0.0
    if giacitura == "interrato":
        aff = rg.uniform(*MS["affondamento"]) * H0
        for _, mm, _c in pezzi: mm.apply_translation([0, 0, -aff])
    # coperture sui colori dei vertici
    tutte = [(n, mm, c) for n, mm, c in pezzi]; pezzi = []
    for nome, mm, c in tutte:
        nz = mm.vertex_normals[:, 2]; ny = mm.vertex_normals[:, 1]; z = mm.vertices[:, 2]; Hm = max(mm.vertices[:, 2].max(), 1e-3)
        P = mm.vertices / max(L, 0.3); nn = rumore3(P, 5, rng)
        if copertura == "licheni":
            mac = (rumore3(P, 14, rng) > 1.0) & (nz > -0.2)
            tl = np.where((rumore3(P, 4, rng) > 0.6)[:, None], np.array(MS["colori"]["lichene_arancio"]), np.array(MS["colori"]["lichene"]))
            c = np.where(mac[:, None], c * 0.35 + tl * 0.65, c)
        elif copertura == "muschio_sul_lato_a_nord":   # nord = +y (dietro, nel set): muschio dove la faccia guarda a nord o in alto
            w = np.clip(0.9 * ny + 0.45 * nz + 0.4 * nn - 0.15, 0, 1); w = np.clip((w - 0.25) * 2.5, 0, 1)
            c = c * (1 - w[:, None]) + np.array(MS["colori"]["muschio"])[None, :] * (0.75 + 0.3 * nn[:, None]) * w[:, None]
            mm.vertices = mm.vertices + mm.vertex_normals * (0.006 * L * w)[:, None]
        elif copertura == "neve":
            w = np.clip((nz - 0.6) * 3 + 0.25 * nn, 0, 1)
            c = c * (1 - w[:, None]) + np.array(MS["colori"]["neve"])[None, :] * w[:, None]
            mm.vertices = mm.vertices + np.array([0, 0, 1.0]) * (0.03 * min(L, 1.5) * w)[:, None]
        elif copertura == "erba_e_terra_sopra":
            w = np.clip((nz - 0.55) * 4 + 0.3 * nn, 0, 1) * (z > Hm * 0.5)
            c = c * (1 - w[:, None]) + np.array(MS["colori"]["terra"])[None, :] * w[:, None]
        elif copertura == "alghe_e_bagnato":
            w = np.clip(1 - (z + aff) / (0.35 * (Hm + aff)) + 0.3 * nn, 0, 1)
            c = c * (1 - 0.55 * w[:, None]) + np.array(MS["colori"]["alghe"])[None, :] * 0.4 * w[:, None]
        pezzi.append((nome, mm, c))
    # segni dell'uomo sul masso principale
    _, mp, cp = pezzi[0]; top = mp.vertices[:, 2].max()
    sopra = mp.vertices[mp.vertex_normals[:, 2] > 0.6]
    if segni != "nessuno" and len(sopra) > 10:
        cen = sopra[rng.integers(len(sopra))]
        if segni == "coppelle_o_incisioni":
            for _ in range(int(rg.integers(3, 8))):
                q = sopra[rng.integers(len(sopra))]; w = dimple(mp, q, rg.uniform(0.03, 0.06), rg.uniform(0.015, 0.03)); cp = cp * (1 - 0.3 * w[:, None])
        elif segni == "segni_di_cava_o_cunei":
            d0 = np.array([np.cos(rg.uniform(0, np.pi)), np.sin(rg.uniform(0, np.pi)), 0])
            for k in range(-3, 4):
                q = cen + d0 * k * 0.11
                w = dimple(mp, q, 0.06, 0.035, lambda d: ((np.abs(d @ d0) < 0.04) & (np.abs(d @ np.array([-d0[1], d0[0], 0])) < 0.015) & (np.abs(d[:, 2]) < 0.06)).astype(float))
                cp = cp * (1 - 0.5 * w[:, None])
        elif segni == "pietra_di_confine":
            for d0 in (np.array([1.0, 0, 0]), np.array([0, 1.0, 0])):
                w = dimple(mp, cen, 0.2, 0.012, lambda d: ((np.abs(d @ d0) < 0.12) & (np.abs(np.cross(d, d0)[:, 2]) < 0.012) & (np.abs(d[:, 2]) < 0.08)).astype(float))
                cp = cp * (1 - 0.45 * w[:, None])
        pezzi[0] = (pezzi[0][0], mp, cp)
    if superficie == "fratturata_a_giunti":
        for _ in range(int(rg.integers(2, 4))):
            n_ = rng.normal(size=3); n_ /= np.linalg.norm(n_); o_ = mp.centroid + rng.normal(0, 0.15 * L, 3)
            w = dimple(mp, o_, 1, 0.012 * L, lambda d: np.clip(1 - np.abs(d @ n_) / (0.008 * L), 0, 1)); cp = cp * (1 - 0.6 * w[:, None])
        pezzi[0] = (pezzi[0][0], mp, cp)
    # attorno al piede
    xs_ = np.concatenate([mm.vertices for _, mm, _ in pezzi]); rx, ry = np.abs(xs_[:, 0]).max(), np.abs(xs_[:, 1]).max()
    def a_terra(margine=0.25):
        ang = rng.uniform(0, 2 * np.pi); f = 1 + rng.uniform(0.0, margine / max(min(rx, ry), 0.05))
        return rx * np.cos(ang) * f * rng.uniform(0.85, 1.0), ry * np.sin(ang) * f * rng.uniform(0.85, 1.0)
    extra = []
    if giacitura == "interrato" or al_piede in ("terra_nuda", "erba", "acqua"):
        n = 48; ang = np.linspace(0, 2 * np.pi, n, endpoint=False); rr = np.array([0.7, 1.0, 1.25, 1.55])
        V = [(0, 0, 0.004)]; Cc = []
        for k, f in enumerate(rr):
            for a in ang:
                j = 1 + 0.08 * np.sin(3 * a + k) ; V.append((rx * f * j * np.cos(a), ry * f * j * np.sin(a), (0.035 * L if giacitura == "interrato" else 0.006) * (1.25 - f) * (f > 0.9) + 0.004))
        F_ = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)]
        for k in range(len(rr) - 1):
            for i in range(n):
                a0, a1 = 1 + k * n + i, 1 + k * n + (i + 1) % n; b0, b1 = a0 + n, a1 + n; F_ += [(a0, b0, b1), (a0, b1, a1)]
        V = np.array(V); tinta = MS["colori"]["acqua"] if al_piede == "acqua" else MS["colori"]["terra"]
        C_ = np.array(tinta)[None, :] * (0.85 + 0.25 * rng.random((len(V), 1)))
        extra.append(("acqua" if al_piede == "acqua" else "terra", trimesh.Trimesh(V, F_, process=False), C_))
    if al_piede == "erba" or copertura == "erba_e_terra_sopra":
        if al_piede == "erba":
            V, F_, C_ = fili_d_erba(rng, lambda: a_terra(0.35), int(np.clip(400 * (rx + ry), 150, 2500)), (0.06, min(0.35, 0.15 + 0.1 * L)), MS["colori"]["erba"])
            extra.append(("erba", trimesh.Trimesh(V, F_, process=False), C_))
        if copertura == "erba_e_terra_sopra" and len(sopra) > 5:
            pts = sopra[rng.integers(len(sopra), size=200)]; it = iter(pts)
            V, F_, C_ = fili_d_erba(rng, lambda: tuple(next(it)[:2]), 200, (0.04, 0.12), MS["colori"]["erba"]); V[:, 2] += np.repeat(pts[:, 2] - aff * 0, 3)
            extra.append(("erba_sopra", trimesh.Trimesh(V, F_, process=False), C_))
    if al_piede == "pietrisco_staccato":
        for k in range(int(rg.integers(15, 40))):
            mk, dk = sasso(rng.uniform(0.03, 0.09) * max(1, L ** 0.5), rng, K=int(rng.integers(6, 14)), rug=rug, su=su)
            x, y = a_terra(0.4); mk.apply_translation([x, y, 0]); extra.append((f"pietrisco_{k}", mk, colora(mk, dk)))
    if al_piede == "altri_massi_più_piccoli":
        for k in range(int(rg.integers(2, 5))):
            mk, dk = sasso(L * rng.uniform(0.15, 0.35), rng, rug=rug, su=su); x, y = a_terra(0.6); mk.apply_translation([x, y, 0])
            extra.append((f"masso_piccolo_{k}", mk, colora(mk, dk)))
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    def in_blender(nome, mm, col, ruvido=0.9, sfoltisci=True):
        me = bpy.data.meshes.new(nome); V = np.asarray(mm.vertices, float); F = np.asarray(mm.faces)
        me.vertices.add(len(V)); me.vertices.foreach_set("co", V.ravel())
        me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.ravel())
        me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, F.size, 3)); me.polygons.foreach_set("loop_total", np.full(len(F), 3))
        me.update()
        at = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
        at.data.foreach_set("color", np.concatenate([np.clip(col, 0, 1) ** 2.2, np.ones((len(V), 1))], 1).ravel())
        mt = bpy.data.materials.new(nome); mt.use_nodes = True; nt = mt.node_tree; p = nt.nodes["Principled BSDF"]
        p.inputs["Roughness"].default_value = ruvido
        a = nt.nodes.new("ShaderNodeAttribute"); a.attribute_name = "Col"; nt.links.new(a.outputs["Color"], p.inputs["Base Color"])
        me.materials.append(mt); o = bpy.data.objects.new(nome, me); sc.collection.objects.link(o)
        bpy.context.view_layer.objects.active = o; o.select_set(True)
        if sfoltisci and len(F) > 20000:
            d = o.modifiers.new("sfoltisci", "DECIMATE"); d.ratio = 0.3; bpy.ops.object.modifier_apply(modifier=d.name)
        bpy.ops.object.shade_auto_smooth(angle=0.61); o.select_set(False)
    for nome, mm, c in pezzi: in_blender(nome, mm, c)
    for nome, mm, c in extra: in_blender(nome, mm, c, ruvido=0.08 if nome == "acqua" else 0.95, sfoltisci=not nome.startswith("erba"))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "masso.blend"))
    tutto = np.concatenate([mm.vertices for _, mm, _ in pezzi + extra]); ing = tutto.max(0) - np.minimum(tutto.min(0), [tutto[:, 0].min(), tutto[:, 1].min(), 0])
    NC = REG["variabili"]["non_costruibili"]; G = REG["variabili"]["gruppi"]
    voce = lambda nome, val: {"variabile": G[nome], "valore": val, "stato": "costruito", "valori_non_costruibili": NC.get(nome, [])}
    R.registro["variabili"] = {k: voce(k, v) for k, v in (("giacitura", giacitura), ("forma", forma), ("taglia", taglia), ("copertura", copertura),
                               ("al_piede", al_piede), ("superficie", superficie), ("segni_umani", segni), ("pietra", pietra_v))}
    R.registro["misure"].update({"lungo": round(L, 3), "fratture_K": round(float(K), 1), "affondamento_m": round(aff, 3)})
    righe = [f"{ing[0]:.2f} × {ing[1]:.2f} × {ing[2]:.2f} m · {taglia.replace('_', ' ')}",
             f"{forma.replace('_', ' ')} · {giacitura.replace('_', ' ')} · {sk['titolo']}",
             " · ".join(x.replace("_", " ") for x in (copertura, "al piede: " + al_piede, superficie if superficie != "grezza" else "", segni if segni != "nessuno" else "") if x)]
    json.dump({"seme": SEME, "regole": R.registro, "K": round(float(K), 1), "taglio_base_t": round(t, 3), "pietra": sk["titolo"], "avvisi": avvisi,
               "righe_pezzo": righe, "ingombro_m": [round(float(x), 3) for x in ing]}, open(os.path.join(OUT, "masso.json"), "w"), indent=1, ensure_ascii=False)
    print("MASSO OK", [round(float(x), 2) for x in ing], giacitura, forma, taglia, copertura, al_piede, superficie, segni, sk["titolo"], *avvisi)
