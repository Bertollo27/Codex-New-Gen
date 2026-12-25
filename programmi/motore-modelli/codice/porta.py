# Porta nel suo tratto di muro, come pezzo del guscio della casa (villaggio medievale, 24/12).
# Uso a sé:  python3 porta.py SEME CARTELLA      (SCHEDE='{"tipo":"carraia","testata":"arco_ribassato","lusso":0.4}')
#   -> CARTELLA/porta.blend + porta.json (registro: scelte, misure, variabili con stato, righe dell'etichetta)
# Struttura minima nel codice: apertura (forma della testata), muro attorno con la sua spalla, battenti, ferri.
# Tutto il resto viene dai dati: scheda delle variabili ricerca-reale/schede-variabili/porta.json (tipi, testate,
# battenti, cardini, chiusure, accessori, addosso, attorno, legno, finitura, con frequenze e fattori «sposta» del
# lusso e del contesto), regole/porta.json (misure, coerenza testata→muro, tinte), regole/materiali/ (legno, pietra,
# mattone, ferro, verghe), regole/schede/stato/ (usura, età).
# Coordinate: faccia davanti del muro sul piano y = 0 (vista da -y), muro verso +y, z in alto, porta centrata in x = 0.
import math, os, sys, json, glob
import numpy as np
from scipy.ndimage import gaussian_filter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from muro import lin, smooth, vrum, faccia
def immagine(nome, arr, colore):
    """Come muro.immagine, ma sempre in JPEG (anche le normali): il set da 10 deve stare sotto i 32 MB."""
    import bpy
    nu, nv = arr.shape[:2]; img = bpy.data.images.new(nome, nu, nv, float_buffer=False)
    if not colore: img.colorspace_settings.name = "Non-Color"
    px = np.concatenate([np.clip(arr, 0, 1), np.ones((nu, nv, 1))], -1).transpose(1, 0, 2)
    img.pixels.foreach_set(px.astype(np.float32).ravel()); img.file_format = "JPEG"; img.pack(); return img
import muro_facce as MF


# ======================================================================= forma dell'apertura
def profilo(testata, c, Hd):
    """Quota del cielo dell'apertura in funzione di x (|x| <= c) e quota d'imposta Hs. Hd = altezza in chiave."""
    if testata == "arco_a_tutto_sesto":
        Hs = Hd - c; return (lambda x: Hs + np.sqrt(np.maximum(c * c - x * x, 0))), Hs, (0.0, Hs)
    if testata == "arco_ribassato":
        f = 0.22 * c * 2 / 2; R = (c * c + f * f) / (2 * f); Hs = Hd - f
        return (lambda x: Hs + np.sqrt(np.maximum(R * R - x * x, 0)) - (R - f)), Hs, (0.0, Hs - (R - f))
    if testata == "arco_a_sesto_acuto":
        R = 1.7 * c; x0 = c - R; Hs = Hd - math.sqrt(R * R - x0 * x0)
        return (lambda x: Hs + np.sqrt(np.maximum(R * R - (np.abs(x) - x0) ** 2, 0))), Hs, (0.0, Hs)
    if testata == "a_mensole_o_arco_a_spalla":
        k = min(0.18, 0.3 * c); Hs = Hd - k
        def top(x):
            ax = np.abs(x); t = np.full(np.shape(x), Hd, float)
            m = ax > c - k; t = np.where(m, Hd - k + np.sqrt(np.maximum(k * k - (ax - (c - k)) ** 2, 0)), t)
            return t
        return top, Hs, (0.0, Hs)
    return (lambda x: np.full(np.shape(x), Hd, float)), Hd, (0.0, Hd)


def dentro(x, z, c, top, z0=0.0):
    return (np.abs(x) <= c) & (z >= z0) & (z <= top(np.clip(x, -c, c)))


# ======================================================================= legno, ferro
def legno(X, Z, mat, seme, verticale=True, fase=0.0, usura=1.0, eta=1.0):
    """Colore e rilievo della fibra: venature lungo l'asse dell'asse (verticale o orizzontale), nodi radi."""
    co = mat["colori"]; base, vena, chiaro = lin(co["base"]), lin(co["vena"]), lin(co["chiaro"])
    sh = X.shape; cu, cv = (2, 60) if verticale else (60, 2)
    a = (X if verticale else Z)
    g = MF.vrum_a(sh, cu, cv, seme) * 0.6 + MF.vrum_a(sh, max(1, cu // 2), max(1, cv // 2), seme + 1) * 0.4
    passo = max(mat.get("passo_anelli", 0.004) * 4.0, 0.012)
    an = np.sin(2 * math.pi * (a + 0.02 * g + fase) / passo)
    v = smooth(0.2, 1.0, an) * mat.get("contrasto_vena", 0.5)
    col = base * (1 - v)[..., None] + vena * v[..., None]
    col = col * (1 - 0.25 * smooth(0.8, 2.2, g)[..., None]) + (chiaro - base) * (0.25 * smooth(1.0, 2.5, -g))[..., None]
    dep = 0.0006 * an + 0.0008 * g
    r = np.random.default_rng(seme + 5); area = (X.max() - X.min() + 1e-3) * (Z.max() - Z.min() + 1e-3)
    for _ in range(r.poisson(mat.get("nodi_per", 0.7) * area * 1.5)):
        cx, cz = r.uniform(X.min(), X.max()), r.uniform(Z.min(), Z.max()); ra, rb = (0.012, 0.03) if verticale else (0.03, 0.012)
        d = ((X - cx) / ra) ** 2 + ((Z - cz) / rb) ** 2; m = smooth(1.4, 0.4, d)
        col = col * (1 - 0.45 * m[..., None]); dep = dep - 0.0015 * smooth(0.6, 0.0, d)
    grigio = np.array([0.32, 0.31, 0.3]); ag = min(0.55, 0.18 * eta)                     # legno all'aperto: ingrigisce con gli anni
    col = col * (1 - ag) + grigio * ag * (0.9 + 0.2 * smooth(-1, 1, g))[..., None]
    return col, dep


def ferro_col(fe, X, Z, seme, ruggine=0.5):
    co = fe["colori"]; b = lin(co["base"]); ch = lin(co["chiaro"]); rg = lin(co.get("ruggine", [0.42, 0.24, 0.14]))
    n = vrum(X.shape, 10, seme) * 0.7 + vrum(X.shape, 3, seme + 1) * 0.3
    col = b * (1 + 0.15 * n)[..., None]
    col = col * (1 - smooth(0.6, 1.8, n) * ruggine)[..., None] + rg * (smooth(0.6, 1.8, n) * ruggine)[..., None]
    return col + (ch - b) * (0.2 * smooth(1.2, 2.5, -n))[..., None]


def stampa(dep, col, m, h, c, mode="max"):
    """Mette un pezzo sopra la faccia: dove m (0-1) il rilievo sale di h e il colore diventa c."""
    m = np.clip(m, 0, 1)
    dep[:] = np.where(m > 0.01, np.maximum(dep, dep * (1 - m) + h * m) if mode == "max" else dep * (1 - m) + h * m, dep)
    col[:] = col * (1 - m[..., None]) + c * m[..., None]


def chiodi(X, Z, dep, col, punti, fe, r=0.009, h=0.006):
    for (x, z) in punti:
        d = np.hypot(X - x, Z - z); m = smooth(r, r * 0.6, d)
        if not m.any(): continue
        stampa(dep, col, m, h * np.sqrt(np.clip(1 - (d / r) ** 2, 0, 1)) + 0.004, lin(fe["colori"]["base"]) * 0.9)


def fascia(X, Z, dep, col, pts, larga, h, cfun, appuntita=True):
    """Bandella di ferro lungo una spezzata pts [(x,z)...]: rilievo h, larghezza che si assottiglia verso la punta."""
    pts = np.array(pts, float); best = np.full(X.shape, 1e9); tpar = np.zeros(X.shape)
    L = np.r_[0, np.cumsum(np.hypot(*np.diff(pts, axis=0).T))]; Lt = L[-1] + 1e-9
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]; ab = b - a; l2 = (ab ** 2).sum() + 1e-12
        t = np.clip(((X - a[0]) * ab[0] + (Z - a[1]) * ab[1]) / l2, 0, 1)
        d = np.hypot(X - (a[0] + t * ab[0]), Z - (a[1] + t * ab[1]))
        sel = d < best; best = np.where(sel, d, best); tpar = np.where(sel, (L[i] + t * math.sqrt(l2)) / Lt, tpar)
    w = larga / 2 * (1 - 0.55 * smooth(0.75, 1.0, tpar) if appuntita else 1)
    m = smooth(w + 0.0015, w - 0.0015, best)
    stampa(dep, col, m, h * (1 - 0.3 * (best / (w + 1e-9)) ** 2), cfun)
    return m


def spirale(cx, cz, r0, giri, verso, n=60):
    t = np.linspace(0, giri * 2 * math.pi, n); r = r0 * (1 - t / (giri * 2 * math.pi + 1e-9) * 0.85)
    return [(cx + verso * r[i] * math.cos(t[i]), cz + r[i] * math.sin(t[i])) for i in range(n)]


# ======================================================================= in Blender
def lastra(nome, U, V, dep, col, posa, ridotto, maschera=None, ruvido=0.85, metallo=0.0, norm=True):
    """Griglia → maglia (le celle fuori dalla maschera si tolgono), colore in immagine, normali del dettaglio fine."""
    import bpy
    nu, nv = U.shape; me = bpy.data.meshes.new(nome)
    dep = gaussian_filter(dep, 0.7)
    Pp = posa(U, V, dep).reshape(-1, 3); idx = np.arange(nu * nv).reshape(nu, nv)
    q = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1)
    if maschera is not None:
        mc = maschera[:-1, :-1] & maschera[1:, :-1] & maschera[1:, 1:] & maschera[:-1, 1:]; q = q[mc]
    q = q.reshape(-1, 4)
    if len(q) == 0: return None
    usati = np.unique(q); nuovo = -np.ones(nu * nv, int); nuovo[usati] = np.arange(len(usati)); q2 = nuovo[q]
    me.vertices.add(len(usati)); me.vertices.foreach_set("co", Pp[usati].ravel())
    me.loops.add(q2.size); me.loops.foreach_set("vertex_index", q2.ravel())
    me.polygons.add(len(q2)); me.polygons.foreach_set("loop_start", np.arange(0, q2.size, 4)); me.polygons.foreach_set("loop_total", np.full(len(q2), 4))
    me.update()
    uv = me.uv_layers.new(name="UV"); uu = ((U - U.min()) / (np.ptp(U) + 1e-9)).ravel(); vv = ((V - V.min()) / (np.ptp(V) + 1e-9)).ravel()
    uv.data.foreach_set("uv", np.stack([uu[q.ravel()], vv[q.ravel()]], -1).ravel())
    srgb = np.where(col <= 0.0031308, col * 12.92, 1.055 * np.clip(col, 0, 1) ** (1 / 2.4) - 0.055)
    img = immagine(nome, srgb, True)
    m = bpy.data.materials.new(nome); m.use_nodes = True; nt = m.node_tree; p = nt.nodes["Principled BSDF"]
    p.inputs["Roughness"].default_value = ruvido; p.inputs["Metallic"].default_value = metallo
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = img; nt.links.new(tx.outputs["Color"], p.inputs["Base Color"])
    if norm:
        du_ = abs(U[1, 0] - U[0, 0]) or 0.005; fine = dep - gaussian_filter(dep, 0.015 / du_)
        gu, gv = np.gradient(gaussian_filter(fine, 1.0), du_)
        nn = np.stack([-gu, -gv, np.ones_like(gu)], -1); nn /= np.linalg.norm(nn, axis=-1, keepdims=True)
        tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = immagine(nome + "_n", nn * 0.5 + 0.5, False)
        nm = nt.nodes.new("ShaderNodeNormalMap"); nm.uv_map = "UV"; nm.inputs["Strength"].default_value = 0.6
        nt.links.new(tn.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], p.inputs["Normal"])
    me.materials.append(m)
    o = bpy.data.objects.new(nome, me); bpy.context.scene.collection.objects.link(o)
    if ridotto < 1:
        d = o.modifiers.new("sfoltisci", "DECIMATE"); d.ratio = ridotto
        bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier=d.name)
    o.data.shade_smooth(); return o


def griglia(L, H, du):
    return np.meshgrid(np.arange(0, L + du / 2, du), np.arange(0, H + du / 2, du), indexing="ij")


def scatola(nome, dx, dy, dz, centro, mat_legno, seme, rot=(0, 0, 0), du=0.006, verticale=False):
    """Pezzo squadrato di legno (traverse, travi, panca): sei facce a griglia col legno."""
    import bpy
    pezzi = []
    for k, (a, b, posa) in enumerate([
        (dx, dz, lambda U, V, d: np.stack([U - dx / 2, -dy / 2 - d, V - dz / 2], -1)),
        (dx, dz, lambda U, V, d: np.stack([dx / 2 - U, dy / 2 + d, V - dz / 2], -1)),
        (dx, dy, lambda U, V, d: np.stack([U - dx / 2, V - dy / 2, dz / 2 + d], -1)),
        (dx, dy, lambda U, V, d: np.stack([U - dx / 2, dy / 2 - V, -dz / 2 - d], -1)),
        (dy, dz, lambda U, V, d: np.stack([-dx / 2 - d, dy / 2 - U, V - dz / 2], -1)),
        (dy, dz, lambda U, V, d: np.stack([dx / 2 + d, U - dy / 2, V - dz / 2], -1))]):
        U, V = griglia(a, b, max(du, min(a, b) / 6))
        col, dep = legno(U, V, mat_legno, seme + k, verticale=verticale)
        o = lastra(f"{nome}_{k}", U, V, dep * 0.5, col, posa, 1.0, norm=False)
        if o: pezzi.append(o)
    for o in pezzi:
        o.rotation_euler = rot; o.location = centro
    return pezzi


# ======================================================================= scelte dalla scheda
def _variabile(sv, sezione, vid):
    for v in sv["sezioni"][sezione]:
        if v["id"] == vid: return v
    return None


if __name__ == "__main__":
    import bpy
    from schede import RegoleSchede, fattore_sposta
    from regole import RICERCA, CARTELLA_REGOLE
    SEME, OUT = int(sys.argv[-2]), sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
    _sc = json.loads(os.environ.get("SCHEDE", "{}") or "{}")
    R = RegoleSchede("porta", SEME, lusso=_sc.get("lusso"))
    SC = R._scelte; REG = json.load(open(os.path.join(CARTELLA_REGOLE, "porta.json"), encoding="utf-8")); avvisi = []
    FM = json.load(open(os.path.join(CARTELLA_REGOLE, "muro.json"), encoding="utf-8"))["facce"]
    sv = json.load(open(os.path.join(RICERCA, "schede-variabili", "porta.json"), encoding="utf-8"))
    CM = sv.get("caso_medio", "")
    contesto = {"V-LUS": R.scale.get("V-LUS"), "V-MES": "casa", "V-REG": "centro_europea", "V-EPO": "basso_medioevo", "V-INS": "villaggio"}
    USURA, ETA = R.cursori.get("usura", 1.0), R.cursori.get("eta", 1.0)

    def freq(sez, vid):
        """Frequenze dei valori, spostate dal lusso e dal contesto (fattori «sposta» della scheda)."""
        v = _variabile(sv, sez, vid); out = {}
        for x in v["valori"]:
            f = x.get("frequenza", 0.0)
            for cod, fatt in (x.get("sposta") or {}).items():
                if contesto.get(cod): f *= fattore_sposta(cod, fatt, contesto[cod], CM)
            out[x["id"]] = f
        return out

    def estrai(nome, sez, vid, ammessi=None, escludi=()):
        if nome in SC: return SC[nome]
        fq = freq(sez, vid); ids = [k for k in fq if (ammessi is None or k in ammessi) and k not in escludi] or list(ammessi or fq)
        p = np.array([max(fq.get(k, 0.0), 1e-6) for k in ids]); return ids[int(R.caso(nome).choice(len(ids), p=p / p.sum()))]

    def insieme(nome, sez, vid, ammessi=None):
        if nome in SC: v = SC[nome]; return v if isinstance(v, list) else [x for x in str(v).split(",") if x]
        r = R.caso(nome); return [k for k, f in freq(sez, vid).items() if (ammessi is None or k in ammessi) and r.random() < f]

    tipo = estrai("tipo", "forma_base", "tipo", escludi=("con_sportello_di_bottega",) if False else ())
    testata = estrai("testata", "forma_base", "testata",
                     ammessi=["architrave_dritto_di_legno"] if tipo in ("tenda_o_pelle", "graticcio_o_vimini") else None)
    if tipo == "carraia" and testata == "a_mensole_o_arco_a_spalla": testata = "architrave_dritto_di_legno"
    if tipo in ("tenda_o_pelle",): costr = None
    elif tipo == "graticcio_o_vimini": costr = "vimini"
    else: costr = estrai("costruzione", "forma_base", "costruzione_del_battente", escludi=("vimini",))
    leggeri = tipo in ("tenda_o_pelle", "graticcio_o_vimini")      # coerenza chiusura_e_tipo: niente serratura né cardini di ferro
    cardini = None if tipo == "tenda_o_pelle" else estrai("cardini", "struttura", "cardini",
              ammessi=["perno_di_legno_nel_bilico", "cerniere_di_cuoio"] if leggeri else None)
    chiusura = None if tipo == "tenda_o_pelle" else estrai("chiusura", "struttura", "chiusura",
               ammessi=["niente", "chiavistello_di_legno", "stanga_trasversale_interna"] if leggeri else None)
    if cardini == "bandelle_decorate_a_volute" and chiusura == "serratura_a_chiave_con_bocchetta": chiusura = "serratura_con_toppa_decorata"   # ferramenta unica
    acc_ok = None if not leggeri else []
    accessori = [] if tipo == "tenda_o_pelle" else insieme("accessori", "struttura", "accessori", acc_ok)
    if "porticina_nel_battente" in accessori and tipo not in ("carraia", "a_due_battenti"): accessori.remove("porticina_nel_battente")
    if "sopraluce" in accessori and testata.startswith("arco_"): accessori.remove("sopraluce")
    addosso = estrai("addosso", "sopra_addosso", "addosso", escludi=("assi_mancanti_o_cadenti", "sbarrata_con_assi") if leggeri else ())
    attorno = estrai("attorno", "attorno", "attorno")
    legno_id = estrai("legno", "materiali_finitura_decoro", "legno")
    finitura = None if tipo == "tenda_o_pelle" else estrai("finitura", "materiali_finitura_decoro", "finitura",
               ammessi=["grezzo", "annerito_dal_fumo_e_dagli_anni"] if leggeri else None)
    # muro attorno secondo la testata (coerenza testata_e_muro)
    mur_ok = REG["coerenza_muro"][testata]; muro_tipo = SC.get("muro") or mur_ok[int(R.caso("muro").integers(len(mur_ok)))]
    mat_l = lambda k: json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", f"legno-{ {'abete_o_pino': 'abete'}.get(k, k) }.json"), encoding="utf-8"))
    LG = mat_l(legno_id); FE = json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", "metallo-ferro_battuto.json"), encoding="utf-8"))
    PI = R.materiale if (R.materiale and R.materiale.get("famiglia") == "pietra") else None
    if PI is None:
        cand = sorted(glob.glob(os.path.join(CARTELLA_REGOLE, "materiali", "pietra-*.json"))); PI = json.load(open(cand[int(R.caso("pietra").integers(len(cand)))], encoding="utf-8"))
    MAT = json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", "terracotta-mattone.json"), encoding="utf-8"))
    VG = json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", "verghe-nocciolo.json"), encoding="utf-8"))

    # ---- misure
    rm = R.caso("misure_porta")
    if tipo == "carraia": W = rm.uniform(*REG["carraia"]["largo"]); Hd = rm.uniform(*REG["carraia"]["alto"])
    else:
        W = R.misura("largo") * (1.45 if tipo == "a_due_battenti" else 1.0); Hd = R.misura("alto") + (0.15 if testata.startswith("arco_") else 0.0)
    c = W / 2; SOG = R.misura("soglia_alta") if tipo not in ("carraia", "tenda_o_pelle") else 0.0
    TB = R.misura("spessore_battente") * (1.5 if costr == "tronco_spaccato_o_tavolone" else 1.0)
    NA = int(round(R.misura("assi_battente")))
    SP = float(R.caso("spmuro").uniform(*REG["spessore_muro"][{"conci": "pietra", "terra": "intonaco"}.get(muro_tipo, muro_tipo)]))
    ML, MS = R.misura("muro_lato"), R.misura("muro_sopra")
    bott = tipo == "con_sportello_di_bottega"
    BW = rm.uniform(*REG["bottega"]["largo"]) if bott else 0.0; BZ0 = rm.uniform(*REG["bottega"]["davanzale"]); BH = rm.uniform(*REG["bottega"]["alto"])
    top, Hs, centro_arco = profilo(testata, c, Hd)
    Lw = W + 2 * ML + (BW + 0.45 if bott else 0.0); Hw = Hd + MS; X0 = -c - ML      # x della faccia: U + X0
    xb0 = c + 0.45; xb1 = xb0 + BW                                                       # finestra della bottega
    sopraluce = "sopraluce" in accessori
    def aperto(x, z):
        m = dentro(x, z, c, top)
        if bott: m |= (x >= xb0) & (x <= xb1) & (z >= BZ0) & (z <= BZ0 + BH)
        if sopraluce: m |= (np.abs(x) <= c * 0.6) & (z >= Hd + 0.2) & (z <= Hd + 0.2 + 0.28)
        return m
    if sopraluce: Hw = max(Hw, Hd + 0.75)
    R.registro["scelte"].update({"tipo": tipo, "testata": testata, "costruzione": costr, "cardini": cardini, "chiusura": chiusura,
                                 "accessori": accessori, "addosso": addosso, "attorno": attorno, "legno": legno_id, "finitura": finitura, "muro": muro_tipo})
    R.registro["misure"].update({"largo": round(W, 3), "alto": round(Hd, 3), "spessore_muro": round(SP, 3)})

    # ======================================================================= muro attorno
    def faccia_muro(L, H, seme, du):
        U, V = griglia(L, H, du); r = np.random.default_rng(seme)
        if muro_tipo in ("pietra", "conci", "terra", "intonaco"):
            P = {"concio_h": 0.23 if muro_tipo != "conci" else 0.3, "concio_w_su_h": 1.7 if muro_tipo != "conci" else 2.0,
                 "giunto_su_h": 0.06, "rilievo_su_h": 0.1, "pietra": PI}
            if muro_tipo == "conci": dep, col, _ = MF.pezzi(U, V, seme, PI, MF.righe_conci(r, L, H, False, FM), 0.004, 0.003, 0.01, ruvido=0.0015)
            else: dep, col = faccia(L, H, seme, P, du=du, corsi="irregolari")[2:]
            if muro_tipo in ("intonaco", "terra"):
                tinta = FM["intonaci"]["intonaco_di_terra" if muro_tipo == "terra" else ("scialbo_di_calce" if r.random() < 0.5 else "intonaco_di_terra")]
                dep, col = MF.intonaca(U, V, dep, col, seme + 3, tinta, 0.012, 0.12 * ETA, None)
        else:
            righe, _ = MF.righe_mattoni(r, L, H, "mattoni_a_fascia", FM)
            dep, col, _ = MF.pezzi(U, V, seme, dict(MAT, tinte_b=[[k * 0.8 for k in t] for t in MAT["tinte"]]), righe, 0.005, 0.0012, 0.004)
        return U, V, dep, col

    def blocchi(U, V, dep, col, m, idx, bd, seme, rilievo=0.012, tinte=None, malta=None):
        """Pezzi di pietra (conci dell'arco, stipiti, architrave) dentro la maschera m: idx = numero del pezzo, bd = distanza dal giunto."""
        if not m.any(): return
        r = np.random.default_rng(seme); n = int(idx[m].max()) + 1 if m.any() else 1
        tin = lin(np.array(tinte if tinte is not None else PI["tinte"]))
        t = tin[r.integers(0, len(tin), n + 1)][np.clip(idx, 0, n)] * (0.92 + 0.16 * r.random(n + 1))[np.clip(idx, 0, n)][..., None]
        gr = 1 + PI.get("grana", 0.06) * vrum(U.shape, 10, seme + 1)
        jw = 0.005; inn = smooth(jw, jw + 0.012, bd)
        dd = rilievo * smooth(0, 1, np.maximum(bd - jw, 0) / 0.02) ** 0.7 + 0.0012 * vrum(U.shape, 8, seme + 2) + r.normal(0, 0.002, n + 1)[np.clip(idx, 0, n)]
        cc = t * gr[..., None]; cc = cc * inn[..., None] + lin(malta or PI["malta"]) * (1 - inn)[..., None]
        dep[m] = np.where(inn[m] > 0, dd[m], -0.006); col[m] = cc[m]

    def cornice(U, V, dep, col, seme, x_off):
        """Testata e stipiti disegnati sulla faccia: conci a raggiera, architrave, piattabanda, stipiti di pietra, montanti di legno."""
        X = U + x_off; Z = V; ap = aperto(X, Z); fuori = ~ap
        if testata.startswith("arco_"):
            t = 0.28 if testata != "arco_ribassato" else 0.25
            top2, _, _ = profilo(testata, c + t, Hd + t)
            ax, az = centro_arco
            ring = fuori & (np.abs(X) <= c + t) & (Z >= Hs) & (Z <= top2(np.clip(X, -c - t, c + t)))
            th = np.arctan2(Z - az, X - ax); N = int(max(9, round(math.pi * (c + t / 2) / 0.17))) | 1; rr = np.hypot(X - ax, Z - az)
            if not ring.any(): return ap
            th0, th1 = th[ring].min(), th[ring].max(); dth = (th1 - th0 + 1e-6) / N
            fr = (th - th0) / dth; k = np.clip(np.floor(fr).astype(int), 0, N - 1)
            bd = np.minimum(np.abs(fr - np.round(fr)) * dth * rr, np.minimum(top2(np.clip(X, -c - t, c + t)) - Z, Z - top(np.clip(X, -c, c))))
            chiave = ring & (k == N // 2)
            blocchi(U, V, dep, col, ring, k + 1, bd, seme + 1, rilievo=0.014)
            dep[chiave] += 0.008
        elif testata == "piattabanda_di_mattoni":
            hh = 0.24; m = fuori & (np.abs(X) <= c + 0.14) & (Z >= Hd) & (Z <= Hd + hh)
            th = np.arctan2(Z - (Hd - 2.2 * c), X); dth = 0.075 / (2.2 * c); fr = th / dth
            bd = np.minimum(np.abs(fr - np.round(fr)) * dth * np.hypot(X, Z - (Hd - 2.2 * c)), np.minimum(Hd + hh - Z, Z - Hd))
            blocchi(U, V, dep, col, m, np.round(fr).astype(int) - int(np.round(fr[m]).min() if m.any() else 0), bd, seme + 2, 0.006, MAT["tinte"], MAT["malta"])
        elif testata in ("architrave_dritto_di_pietra", "a_mensole_o_arco_a_spalla"):
            hh = 0.26; m = fuori & (np.abs(X) <= c + 0.22) & (Z >= Hd - 0.001) & (Z <= Hd + hh)
            bd = np.minimum(np.minimum(Hd + hh - Z, Z - Hd), c + 0.22 - np.abs(X))
            blocchi(U, V, dep, col, m, np.zeros(U.shape, int) + 1, bd, seme + 3, 0.016)
            if testata == "a_mensole_o_arco_a_spalla":
                k = min(0.18, 0.3 * c)
                for s in (-1, 1):
                    mm = fuori & (s * X >= c - k - 0.001) & (s * X <= c + 0.22) & (Z >= Hs - 0.16) & (Z < Hd)
                    bd2 = np.minimum(np.minimum(Hd - Z, Z - (Hs - 0.16)), c + 0.22 - s * X)
                    blocchi(U, V, dep, col, mm, np.zeros(U.shape, int) + 2, bd2, seme + 4 + s, 0.014)
        elif testata == "architrave_dritto_di_legno":
            hh = 0.2 if tipo != "carraia" else 0.28; ext = 0.3
            m = fuori & (np.abs(X) <= c + ext) & (Z >= Hd - 0.001) & (Z <= Hd + hh)
            cl, dl = legno(X, Z, LG, seme + 5, verticale=False, usura=USURA, eta=ETA); cl = cl * 0.7
            bd = np.minimum(np.minimum(Hd + hh - Z, Z - Hd), c + ext - np.abs(X))
            stampa(dep, col, m.astype(float), 0.025 + dl - 0.01 * smooth(0.02, 0.0, bd), cl, mode="set")
            if muro_tipo in ("intonaco", "terra"):                        # graticcio: montanti ai lati fino a terra
                for s in (-1, 1):
                    mm = fuori & (s * X >= c) & (s * X <= c + 0.17) & (Z < Hd)
                    cm, dm = legno(X, Z, LG, seme + 6 + s, verticale=True, eta=ETA)
                    stampa(dep, col, mm.astype(float), 0.025 + dm, cm * 0.7, mode="set")
        if attorno == "stipiti_di_pietra" and not (testata == "architrave_dritto_di_legno" and muro_tipo in ("intonaco", "terra")):
            r = np.random.default_rng(seme + 9); zz = [0.0]
            while zz[-1] < Hs: zz.append(zz[-1] + r.uniform(0.28, 0.42))
            zz = np.array(zz); kz = np.clip(np.searchsorted(zz, Z) - 1, 0, len(zz) - 2)
            larg = np.where(kz % 2 == 0, 0.3, 0.19)
            for s in (-1, 1):
                mm = fuori & (s * X >= c - 0.001) & (s * X <= c + larg) & (Z < Hs - 0.002)
                bd = np.minimum(np.minimum(Z - zz[kz], zz[kz + 1] - Z), c + larg - s * X)
                blocchi(U, V, dep, col, mm, kz + 10 * (s + 1) + 1, bd, seme + 10 + s, 0.012)
        return ap

    def strati_muro(U, V, dep, col, seme, x_off):
        X = U + x_off
        if ETA > 1.1 or "graffi_e_ammaccature" == addosso:
            col *= (1 - 0.2 * smooth(0.5, 0.0, V) * smooth(0.5, 1.5, vrum(U.shape, 40, seme)))[..., None]   # sporco al piede
        return dep, col

    bpy.ops.wm.read_factory_settings(use_empty=True)
    DU = 0.0045
    U, V, dep, col = faccia_muro(Lw, Hw, SEME * 100 + 1, DU)
    ap = cornice(U, V, dep, col, SEME * 100 + 2, X0); dep, col = strati_muro(U, V, dep, col, SEME * 100 + 3, X0)
    lastra("muro_davanti", U, V, dep, col, lambda U, V, d: np.stack([U + X0, -d, V], -1), 0.08, maschera=~ap)
    U, V, dep, col = faccia_muro(Lw, Hw, SEME * 100 + 4, 0.009)
    apd = aperto(-(U + X0) * 0 + (Lw - U) + X0, V)
    lastra("muro_dietro", U, V, dep, col, lambda U, V, d: np.stack([Lw - U + X0, SP + d, V], -1), 0.12, maschera=~apd)
    for nome, (a, b, posa) in {
        "muro_sopra": (Lw, SP, lambda U, V, d: np.stack([U + X0, V, Hw + d * 0.5], -1)),
        "muro_fianco_sx": (SP, Hw, lambda U, V, d: np.stack([X0 - d * 0.5 + 0 * U, SP - U, V], -1)),
        "muro_fianco_dx": (SP, Hw, lambda U, V, d: np.stack([X0 + Lw + d * 0.5 + 0 * U, U, V], -1))}.items():
        U, V, dep, col = faccia_muro(a, b, SEME * 100 + 5 + len(nome), 0.009); lastra(nome, U, V, dep, col, posa, 0.12)

    # ---- spalla (sguancio) lungo il bordo di ogni apertura: striscia larga quanto il muro
    def bordo_apertura(xs0, xs1, z0, zt):
        """Spezzata del bordo: su per lo stipite sinistro, lungo il cielo, giù per il destro."""
        n = 80; xx = np.linspace(xs0, xs1, n); cielo = [(x, float(zt(np.array(x)))) for x in xx]
        return [(xs0, z0)] + cielo + [(xs1, z0)]
    def spalla(nome, pts, seme, chiuso_sotto=False):
        pts = np.array(pts); seg = np.hypot(*np.diff(pts, axis=0).T); s = np.r_[0, np.cumsum(seg)]; Ltot = s[-1]
        U, V, dep, col = faccia_muro(Ltot, SP, seme, 0.006)
        xs = np.interp(U, s, pts[:, 0]); zs = np.interp(U, s, pts[:, 1])
        tx = np.interp(U, s[:-1] + seg / 2, np.diff(pts[:, 0]) / (seg + 1e-9)); tz = np.interp(U, s[:-1] + seg / 2, np.diff(pts[:, 1]) / (seg + 1e-9))
        nx, nz = tz, -tx                                         # normale verso l'interno dell'apertura
        lastra(nome, U, V, dep * 0.6, col, lambda U_, V_, d: np.stack([xs + nx * d, V_, zs + nz * d], -1), 0.15)
    spalla("spalla_porta", bordo_apertura(-c, c, 0.0, top), SEME * 100 + 30)
    if bott: spalla("spalla_bottega", bordo_apertura(xb0, xb1, BZ0, lambda x: np.full(np.shape(x), BZ0 + BH)) + [(xb0, BZ0)], SEME * 100 + 31)
    if sopraluce: spalla("spalla_sopraluce", bordo_apertura(-c * 0.6, c * 0.6, Hd + 0.2, lambda x: np.full(np.shape(x), Hd + 0.48)) + [(-c * 0.6, Hd + 0.2)], SEME * 100 + 32)
    # fondo scuro dietro le aperture (interno della casa)
    Ub, Vb = griglia(Lw, Hw, 0.05); cb = np.ones(Ub.shape + (3,)) * lin([0.05, 0.045, 0.04])
    lastra("interno", Ub, Vb, np.zeros(Ub.shape), cb, lambda U, V, d: np.stack([U + X0, SP + 0.6 + 0 * U, V], -1), 1.0, norm=False)

    # ======================================================================= battenti
    y0 = SP * (0.62 if tipo != "carraia" else 0.4)             # piano della faccia esterna del battente (rientrato)
    hinge = -1 if R.caso("verso").random() < 0.5 else 1           # lato dei cardini
    gioco = 0.004
    def foglie():
        """Pezzi del battente: (x0, x1, z0, z1, lato_cardini, aperto_gradi)."""
        z0 = SOG + gioco
        if tipo in ("a_due_battenti", "carraia"): return [(-c, -0.002, z0, None, -1, 0.0), (0.002, c, z0, None, 1, 0.0)]
        if tipo == "divisa_in_alto_e_basso":
            zm = SOG + 1.0 + R.caso("zm").uniform(-0.05, 0.08)
            return [(-c, c, z0, zm - 0.003, hinge, 0.0), (-c, c, zm + 0.003, None, hinge, float(R.caso("ap").uniform(20, 55)))]
        return [(-c, c, z0, None, hinge, 0.0)]

    def faccia_battente(x0, x1, z0, z1, lato, seme, davanti=True):
        """Faccia (davanti o dietro) di un pezzo del battente: assi, costruzione, finitura, ferri."""
        du = 0.004 if davanti else 0.007
        zt = float(top(np.array([0.0]))[0]) if z1 is None else z1
        U, V = griglia(x1 - x0, zt - z0, du); X = U + x0; Z = V + z0
        m = dentro(X, Z, c - gioco, lambda x: top(x) - gioco, z0) & (Z <= zt)
        r = np.random.default_rng(seme); col = np.zeros(U.shape + (3,)); dep = np.zeros(U.shape)
        if costr == "vimini":
            # paletti verticali e verghe intrecciate sopra e sotto
            passo = 0.11; kx = np.floor((X - x0) / passo); fx = (X - x0) / passo - kx
            pal = smooth(0.28, 0.15, np.abs(fx - 0.5)); hz = 0.022; kz = np.floor(Z / hz)
            onda = np.cos(math.pi * (fx + kz)) * 0.008
            vg = lin(VG["colori"]["corteccia"]) * (0.85 + 0.3 * r.random((int(kz.max()) + 3,)))[np.clip(kz.astype(int), 0, None)][..., None]
            fil = smooth(0.5, 0.3, np.abs((Z / hz - kz) - 0.5))
            dep = onda * fil + 0.012 * pal; col = vg * fil[..., None] + lin(VG["colori"]["scuro"]) * (1 - fil)[..., None]
            col = col * (1 - pal[..., None]) + lin(VG["colori"]["corteccia"]) * 0.8 * pal[..., None]
            return U, V, X, Z, dep, col, m
        verticali = davanti or costr != "doppio_strato_incrociato"
        # assi: larghezze diverse, piani e fasi della fibra propri
        if verticali:
            na = max(2, int(round((x1 - x0) / (W / max(NA, 2))))) if costr != "tronco_spaccato_o_tavolone" else max(2, int(round((x1 - x0) / 0.32)))
            w = r.uniform(0.8, 1.2, na); xs = x0 + np.r_[0, np.cumsum(w / w.sum() * (x1 - x0))]
            ka = np.clip(np.searchsorted(xs, X) - 1, 0, na - 1); bd = np.minimum(X - xs[ka], xs[ka + 1] - X)
            aa = X
        else:
            nb = max(3, int((zt - z0) / 0.2)); w = r.uniform(0.8, 1.2, nb); zs = z0 + np.r_[0, np.cumsum(w / w.sum() * (zt - z0))]
            ka = np.clip(np.searchsorted(zs, Z) - 1, 0, nb - 1); bd = np.minimum(Z - zs[ka], zs[ka + 1] - Z); aa = Z
        fase = r.uniform(0, 1, 40)[ka % 40]
        cl, dl = legno(X, Z, LG, seme + 1, verticale=verticali, fase=0, usura=USURA, eta=ETA)
        cl = cl * (0.9 + 0.2 * r.random(40))[ka % 40][..., None]
        storto = r.normal(0, 0.0015, 40)[ka % 40]
        irr = 0.004 * vrum(U.shape, 30, seme + 2) if costr == "tronco_spaccato_o_tavolone" else 0.0
        fessura = smooth(0.0035 + (0.004 if costr == "tronco_spaccato_o_tavolone" else 0), 0.0012, bd + irr)
        dep = dl + storto - 0.006 * fessura; col = cl * (1 - 0.7 * fessura[..., None])
        if costr == "tronco_spaccato_o_tavolone": dep += 0.003 * MF.vrum_a(U.shape, 3, 25, seme + 3)     # colpi d'ascia
        if costr == "a_riquadri" and davanti:
            tel = 0.11; nx_, nz_ = (1 if x1 - x0 < 0.7 else 2), 3
            fx = (X - x0 - tel) / ((x1 - x0 - tel) / nx_); fz = (Z - z0 - tel) / ((zt - z0 - tel) / nz_)
            ix, iz = np.floor(fx), np.floor(fz); lx = (fx - ix) * (x1 - x0 - tel) / nx_; lz = (fz - iz) * (zt - z0 - tel) / nz_
            pan = (fx > 0) & (fz > 0) & (ix < nx_) & (iz < nz_) & (lx < (x1 - x0 - tel) / nx_ - tel) & (lz < (zt - z0 - tel) / nz_ - tel)
            e = np.minimum(np.minimum(lx, (x1 - x0 - tel) / nx_ - tel - lx), np.minimum(lz, (zt - z0 - tel) / nz_ - tel - lz))
            dep = np.where(pan, dep - 0.012 + 0.009 * smooth(0, 0.025, e), dep + 0.004); col = np.where(pan[..., None], col * 0.9, col)
        # finitura
        if finitura == "dipinto":
            tin = lin(REG["tinte_dipinto"][int(r.integers(len(REG["tinte_dipinto"])))]) if "tinta" not in R.registro["scelte"] else lin(R.registro["scelte"]["tinta"])
            R.registro["scelte"].setdefault("tinta", [round(float(t), 3) for t in REG["tinte_dipinto"][int(np.random.default_rng(SEME).integers(len(REG["tinte_dipinto"])))]])
            tin = lin(R.registro["scelte"]["tinta"])
            usur = 0.8 * vrum(U.shape, 40, seme + 4) + 0.25 * vrum(U.shape, 6, seme + 5) + 1.8 * smooth(0.35, 0.0, Z - z0) * USURA + 1.5 * fessura
            pit = smooth(2.1 - 0.3 * ETA, 1.7 - 0.3 * ETA, usur)
            col = col * (1 - pit[..., None]) + tin * (0.9 + 0.1 * vrum(U.shape, 12, seme + 6))[..., None] * pit[..., None]
        elif finitura == "annerito_dal_fumo_e_dagli_anni":
            col = col * (0.5 + 0.04 * vrum(U.shape, 30, seme + 7))[..., None]
        elif finitura == "intagliato" and davanti:
            ux = (X - (x0 + x1) / 2); uz = Z - (z0 + zt) / 2
            pieghe = (np.abs(ux) < (x1 - x0) * 0.35) & (np.abs(uz) < (zt - z0) * 0.22)
            sc = np.sin((X - x0) / 0.035 * 2 * math.pi)
            dep = np.where(pieghe, dep - 0.004 * smooth(-0.3, 0.6, sc), dep)
            for zc in (z0 + (zt - z0) * 0.82, z0 + (zt - z0) * 0.18):
                d = np.hypot(ux, Z - zc); ro = smooth(0.09, 0.08, d) * (0.5 + 0.5 * np.cos(np.arctan2(Z - zc, ux) * 8)) * smooth(0.0, 0.02, d)
                dep -= 0.004 * ro; col = col * (1 - 0.25 * ro[..., None])
        elif finitura == "rivestito_di_ferro" and davanti:
            fc = ferro_col(FE, X, Z, seme + 8, 0.4 * ETA); ps = 0.3
            fx = (X - x0) / ps; fz = (Z - z0) / ps; e = np.minimum(np.abs(fx - np.round(fx)), np.abs(fz - np.round(fz))) * ps
            dep = 0.003 + 0.001 * smooth(0.0, 0.004, e); col = fc * (1 - 0.4 * smooth(0.004, 0.0, e))[..., None]
            pts = [(x0 + i * ps, z0 + j * ps) for i in range(int((x1 - x0) / ps) + 1) for j in range(int((zt - z0) / ps) + 1)]
            chiodi(X, Z, dep, col, pts, FE, 0.008, 0.004)
        elif finitura == "grezzo":
            dep += 0.0015 * MF.vrum_a(U.shape, 4, 30, seme + 9)
        return U, V, X, Z, dep, col, m

    def ferri(U, V, X, Z, dep, col, x0, x1, z0, zt, lato, seme, primo):
        """Ferri e accessori sulla faccia davanti di un pezzo."""
        r = np.random.default_rng(seme); fc = ferro_col(FE, X, Z, seme + 1, 0.35 + 0.25 * ETA)
        xh = x0 if lato < 0 else x1; dirv = 1 if lato < 0 else -1; larg = x1 - x0
        alt = zt - z0
        quote = [z0 + 0.18, zt - 0.22] + ([z0 + alt / 2] if alt > 1.6 else []) if alt > 0.6 else [z0 + alt / 2]
        if cardini in ("bandelle_e_cardini_di_ferro", "bandelle_decorate_a_volute"):
            for zq in quote:
                L_ = larg * r.uniform(0.62, 0.85); xe = xh + dirv * L_
                fascia(X, Z, dep, col, [(xh, zq), (xe, zq)], 0.045, 0.006, fc)
                if cardini == "bandelle_decorate_a_volute":
                    for sv_ in (1, -1):
                        fascia(X, Z, dep, col, [(xe - dirv * 0.06, zq)] + spirale(xe + dirv * 0.0, zq + sv_ * 0.05, 0.05, 1.2, dirv * sv_), 0.016, 0.005, fc)
                chiodi(X, Z, dep, col, [(xh + dirv * t, zq) for t in np.arange(0.05, L_ - 0.04, 0.11)], FE, 0.008, 0.007)
        elif cardini == "cerniere_di_cuoio":
            cu = lin([0.3, 0.2, 0.12]) * (0.9 + 0.2 * vrum(U.shape, 6, seme + 2))[..., None]
            for zq in quote[:2]:
                fascia(X, Z, dep, col, [(xh, zq), (xh + dirv * 0.16, zq)], 0.07, 0.004, cu, appuntita=False)
                chiodi(X, Z, dep, col, [(xh + dirv * 0.05, zq), (xh + dirv * 0.12, zq)], FE, 0.006, 0.005)
        elif cardini == "perno_di_legno_nel_bilico":
            pm = smooth(0.05, 0.04, np.abs(X - (xh + dirv * 0.03)))
            cl, dl = legno(X, Z, LG, seme + 3, verticale=True, eta=ETA)
            stampa(dep, col, pm, 0.012 * np.sqrt(np.clip(1 - ((X - (xh + dirv * 0.03)) / 0.05) ** 2, 0, 1)) + dl, cl * 0.85)
            chiodi(X, Z, dep, col, [(x0 + larg * f, zq) for zq in quote for f in (0.3, 0.7)], {"colori": {"base": LG["colori"]["vena"]}}, 0.009, 0.003)
        if not primo: return
        xl = x1 - 0.12 if lato < 0 else x0 + 0.12; zl = SOG + 1.0
        if tipo in ("a_due_battenti", "carraia"): xl = x1 - 0.1 if x1 <= 0.01 else x0 + 0.1
        if chiusura == "serratura_a_chiave_con_bocchetta" or chiusura == "serratura_con_toppa_decorata":
            dec = chiusura == "serratura_con_toppa_decorata"
            ux, uz = X - xl, Z - zl
            if dec: pm = smooth(1.0, 0.95, (ux / 0.06) ** 2 + (uz / 0.11) ** 2 - 0.25 * np.cos(6 * np.arctan2(uz, ux)))
            else: pm = ((np.abs(ux) < 0.04) & (np.abs(uz) < 0.065)).astype(float)
            stampa(dep, col, pm, 0.004, fc[..., :] * 1.0)
            buco = (np.hypot(ux, uz - 0.012) < 0.008) | ((np.abs(ux) < 0.003) & (uz < 0.012) & (uz > -0.02))
            stampa(dep, col, buco.astype(float), -0.002, np.array([0.01, 0.01, 0.01]), mode="set")
            chiodi(X, Z, dep, col, [(xl - 0.03, zl + 0.05), (xl + 0.03, zl + 0.05), (xl - 0.03, zl - 0.05), (xl + 0.03, zl - 0.05)], FE, 0.005, 0.006)
        elif chiusura == "chiavistello_di_legno":
            buco = np.hypot(X - xl, Z - (zl + 0.06)) < 0.007; stampa(dep, col, buco.astype(float), -0.003, np.array([0.02, 0.015, 0.01]), mode="set")
            corda = (np.abs(X - xl) < 0.002) & (Z < zl + 0.06) & (Z > zl - 0.04); stampa(dep, col, corda.astype(float), 0.004, lin([0.55, 0.47, 0.32]))
        elif chiusura == "paletto_di_ferro":
            pm = (np.abs(X - xl) < 0.03) & (np.abs(Z - zl) < 0.02); stampa(dep, col, pm.astype(float), 0.006, fc)
        for a in accessori:
            if a == "anello_o_battiporta": piastra = np.hypot(X - xl, Z - (zl + 0.22)) < 0.035; stampa(dep, col, piastra.astype(float), 0.004, fc)
            elif a == "maniglia_a_staffa":
                fascia(X, Z, dep, col, [(xl, zl + 0.12), (xl, zl - 0.06)], 0.022, 0.018, fc)
            elif a == "spioncino_o_grata":
                xc = (x0 + x1) / 2; zc = min(SOG + 1.55, zt - 0.2); g_ = (np.abs(X - xc) < 0.09) & (np.abs(Z - zc) < 0.09)
                stampa(dep, col, g_.astype(float), -0.03, np.array([0.02, 0.02, 0.02]), mode="set")
                for k in (-1, 0, 1):
                    fascia(X, Z, dep, col, [(xc + k * 0.045, zc - 0.095), (xc + k * 0.045, zc + 0.095)], 0.012, 0.004, fc, appuntita=False)
                fascia(X, Z, dep, col, [(xc - 0.1, zc - 0.095), (xc + 0.1, zc - 0.095), (xc + 0.1, zc + 0.095), (xc - 0.1, zc + 0.095), (xc - 0.1, zc - 0.095)], 0.018, 0.005, fc, appuntita=False)
            elif a == "borchie_o_chiodi_a_vista":
                pts = [(x, z) for z in np.arange(z0 + 0.12, zt - 0.05, 0.16) for x in np.arange(x0 + 0.06, x1 - 0.03, W / max(NA, 2))]
                chiodi(X, Z, dep, col, pts, FE, 0.011, 0.008)
            elif a == "gattaiola":
                xc = (x0 + x1) / 2 + 0.15 * (1 if lato < 0 else -1); g_ = (np.abs(X - xc) < 0.08) & (Z > z0) & (Z < z0 + 0.16)
                stampa(dep, col, g_.astype(float), -0.05, np.array([0.02, 0.02, 0.02]), mode="set")
        if "porticina_nel_battente" in accessori and x1 <= 0.01:
            xa, xb_, za, zb = x0 + 0.15, x1 - 0.15, z0 + 0.25, min(z0 + 1.85, zt - 0.3)
            e = np.minimum(np.minimum(np.abs(X - xa), np.abs(X - xb_)) * ((Z > za) & (Z < zb)) + 9 * ~((Z > za) & (Z < zb)),
                           np.minimum(np.abs(Z - za), np.abs(Z - zb)) * ((X > xa) & (X < xb_)) + 9 * ~((X > xa) & (X < xb_)))
            g_ = smooth(0.004, 0.002, e); dep -= 0.01 * g_; col *= (1 - 0.8 * g_)[..., None]
            for zq in (za + 0.2, zb - 0.2): fascia(X, Z, dep, col, [(xa + 0.02, zq), (xa + 0.35, zq)], 0.035, 0.005, fc)
        # cose appese o segnate sul battente
        xc = (x0 + x1) / 2 if tipo not in ("a_due_battenti", "carraia") else 0.0
        if addosso == "ferro_di_cavallo_o_amuleto" and (x0 <= xc <= x1):
            zc = min(SOG + 1.75, zt - 0.15); th = np.arctan2(Z - zc, X - xc); rr = np.hypot(X - xc, Z - zc)
            m_ = (np.abs(rr - 0.055) < 0.012) & ((th < -0.5) | (th > 0.5 - math.pi * 2) & (th > -math.pi + 0.5) | (th > 0.3))
            m_ = (np.abs(rr - 0.055) < 0.012) & ~((th < -1.1) & (th > -2.05))
            stampa(dep, col, m_.astype(float), 0.008, fc * 1.1)
        elif addosso == "croce_o_segno_di_benedizione" and (x0 <= xc <= x1):
            zc = min(SOG + 1.6, zt - 0.2); calce = lin([0.85, 0.83, 0.78])
            m_ = ((np.abs(X - xc) < 0.008) & (np.abs(Z - zc) < 0.09)) | ((np.abs(Z - (zc + 0.03)) < 0.008) & (np.abs(X - xc) < 0.055))
            m_ = gaussian_filter(m_.astype(float), 1.2) * (0.6 + 0.4 * smooth(-1, 1, vrum(U.shape, 3, seme + 9)))
            col[:] = col * (1 - m_[..., None]) + calce * m_[..., None]
        elif addosso == "graffi_e_ammaccature":
            linee = []
            for _ in range(int(25 * USURA)):
                xa = r.uniform(x0, x1); za = r.uniform(z0, z0 + 1.2); a_ = r.uniform(-0.6, 0.6); l_ = r.uniform(0.03, 0.15)
                linee.append((xa - x0, za - z0, xa - x0 + l_ * math.sin(a_), za - z0 + l_ * math.cos(a_)))
            MF.incidi(U, V, dep, col, linee, 0.0025, 0.0018, 1.3)
            for _ in range(int(10 * USURA)):
                xa, za = r.uniform(x0, x1), r.uniform(z0, z0 + 1.0); d = np.hypot(X - xa, Z - za); dep -= 0.003 * smooth(0.025, 0.0, d)

    def pezzo_battente(i, x0, x1, z0, z1, lato, gradi):
        zt = float(top(np.array([(x0 + x1) / 2]))[0]) if z1 is None else z1
        cx = x0 if lato < 0 else x1; a = math.radians(gradi) * (1 if lato < 0 else -1)
        def ruota(P):                                            # apre verso l'interno attorno all'asse dei cardini
            x, y, z = P[..., 0] - cx, P[..., 1] - y0, P[..., 2]
            return np.stack([cx + x * math.cos(a) - y * math.sin(a), y0 + x * math.sin(a) + y * math.cos(a), z], -1)
        U, V, X, Z, dep, col, m = faccia_battente(x0, x1, z0, z1, lato, SEME * 100 + 40 + i, True)
        ferri(U, V, X, Z, dep, col, x0, x1, z0, zt, lato, SEME * 100 + 50 + i, primo=(i == 0 or tipo in ("a_due_battenti", "carraia")))
        if addosso == "assi_mancanti_o_cadenti" and i == 0:
            r = np.random.default_rng(SEME + 77); xa = r.uniform(x0 + 0.1, x1 - 0.25); za = r.uniform(z0 + 0.1, z0 + 0.5)
            buco = (X > xa) & (X < xa + W / max(NA, 2)) & (Z > za) & (Z < za + r.uniform(0.4, 0.9) + 0.06 * vrum(U.shape, 8, SEME))
            m = m & ~buco; R.registro["segni"]["asse_mancante"] = True
        lastra(f"battente_{i}_davanti", U, V, dep, col, lambda U_, V_, d: ruota(np.stack([X, y0 - d, Z], -1)), 0.12, maschera=m)
        U, V, X, Z, dep, col, m2 = faccia_battente(x0, x1, z0, z1, lato, SEME * 100 + 60 + i, False)
        # dietro: traverse, diagonali, stanga, serratura a cassetta
        cl, dl = legno(X, Z, LG, SEME + 300 + i, verticale=False, eta=ETA * 0.6)
        if costr in ("assi_verticali_e_traverse", "assi_e_traverse_a_Z", "a_riquadri", "tronco_spaccato_o_tavolone"):
            zz = [z0 + 0.2, zt - 0.25] + ([z0 + (zt - z0) / 2] if costr == "assi_verticali_e_traverse" else [])
            for zq in zz: stampa(dep, col, (np.abs(Z - zq) < 0.065).astype(float), 0.03 + dl, cl)
            if costr == "assi_e_traverse_a_Z":
                xa_, xb_ = (x0 + 0.05, x1 - 0.05) if lato < 0 else (x1 - 0.05, x0 + 0.05)
                fascia(X, Z, dep, col, [(xa_, zz[0] + 0.05), (xb_, zz[1] - 0.05)], 0.12, 0.03, cl, appuntita=False)
        if chiusura == "stanga_trasversale_interna" and i == 0:
            stampa(dep, col, (np.abs(Z - (SOG + 1.0)) < 0.06).astype(float), 0.09 + dl, cl * 0.8)
        if chiusura in ("serratura_a_chiave_con_bocchetta", "serratura_con_toppa_decorata", "paletto_di_ferro") and i == 0:
            xl = x1 - 0.14 if lato < 0 else x0 + 0.14
            stampa(dep, col, ((np.abs(X - xl) < 0.09) & (np.abs(Z - (SOG + 1.0)) < 0.06)).astype(float), 0.035, ferro_col(FE, X, Z, SEME + 9, 0.5))
        lastra(f"battente_{i}_dietro", U, V, dep, col, lambda U_, V_, d: ruota(np.stack([X, y0 + TB + d, Z], -1)), 0.15, maschera=m2)
        if "anello_o_battiporta" in accessori and i == 0:
            xl = x1 - 0.12 if lato < 0 else x0 + 0.12
            if tipo in ("a_due_battenti", "carraia"): xl = x1 - 0.1
            bpy.ops.mesh.primitive_torus_add(major_radius=0.05, minor_radius=0.007, location=(0, 0, 0), rotation=(math.pi / 2, 0, 0))
            o = bpy.context.active_object; p0 = ruota(np.array([xl, y0 - 0.012, SOG + 1.0 + 0.17])); o.location = tuple(p0)
            mt = bpy.data.materials.new("ferro"); mt.use_nodes = True; bs = mt.node_tree.nodes["Principled BSDF"]
            bs.inputs["Base Color"].default_value = (*lin(FE["colori"]["base"]), 1); bs.inputs["Metallic"].default_value = 0.6; bs.inputs["Roughness"].default_value = 0.6
            o.data.materials.append(mt)

    if tipo == "tenda_o_pelle":
        tt = "pelle" if R.caso("tenda").random() < 0.5 else ("lana" if R.caso("tenda2").random() < 0.6 else "tela")
        R.registro["scelte"]["tenda"] = tt
        U, V = griglia(W + 0.12, Hd + 0.02, 0.006); X = U - c - 0.06; Z = V
        pieghe = 0.025 * np.sin(X / 0.13 * 2 * math.pi + 0.8 * vrum(U.shape, 50, SEME)) * smooth(Hd, Hd - 0.3, Z)
        tin = lin(REG["tinte_tenda"][tt]); col = tin * (0.85 + 0.15 * smooth(-0.02, 0.02, pieghe) + 0.05 * vrum(U.shape, 6, SEME + 1))[..., None]
        if tt == "pelle": col *= (0.9 + 0.2 * vrum(U.shape, 25, SEME + 2))[..., None]
        orlo = Z > 0.03 + 0.04 * vrum(U.shape, 20, SEME + 3) * (tt == "pelle")
        lastra("tenda", U, V, pieghe, col, lambda U_, V_, d: np.stack([X, 0.03 - d + 0 * U_, Z], -1), 0.2, maschera=orlo)
        scatola("stanga_tenda", W + 0.3, 0.05, 0.05, (0.0, 0.0, Hd - 0.05), LG, SEME + 5)
    else:
        for i, (x0, x1, z0, z1, lato, gradi) in enumerate(foglie()): pezzo_battente(i, x0, x1, z0, z1, lato, gradi)

    # soglia
    if SOG > 0.02:
        U, V, dep, col = faccia_muro(W, SP * 0.9, SEME * 100 + 70, 0.006)
        lastra("soglia_sopra", U, V, dep * 0.3, col, lambda U_, V_, d: np.stack([U_ - c, V_, SOG + d * 0.3 + 0 * U_], -1), 0.3)
        U, V, dep, col = faccia_muro(W, SOG, SEME * 100 + 71, 0.006)
        lastra("soglia_davanti", U, V, dep * 0.3, col, lambda U_, V_, d: np.stack([U_ - c, -d * 0.3 + 0 * U_, V_], -1), 0.3)

    # bottega: banco a ribalta (giù) e sportello alzato a tettoia
    if bott:
        for k, (zcern, ang) in enumerate(((BZ0, -90.0), (BZ0 + BH, 80.0))):
            U, V = griglia(BW - 0.01, BH / 2, 0.006); X = U + xb0; r = np.random.default_rng(SEME + 400 + k)
            cl, dl = legno(U, V, LG, SEME + 410 + k, verticale=True, eta=ETA)
            nb = 5; xs = np.linspace(0, BW, nb + 1); bd = np.min(np.abs(U[..., None] - xs), -1); cl *= (1 - 0.6 * smooth(0.004, 0.001, bd))[..., None]
            a = math.radians(ang)
            if k == 0: posa_ = lambda U_, V_, d: np.stack([X, -0.01 - V_, BZ0 - d], -1)
            else: posa_ = lambda U_, V_, d: np.stack([X, -0.01 - V_ * math.sin(a), BZ0 + BH + V_ * math.cos(a) + d * 0], -1)
            lastra(f"sportello_{k}", U, V, dl, cl, posa_, 0.3)
        for s in (xb0 + 0.1, xb1 - 0.1):
            scatola("mensola", 0.05, BH / 2 * 0.9, 0.06, (s, -BH / 4, BZ0 - 0.05), LG, SEME + 420)

    # sopraluce: inferriata
    if sopraluce:
        for k in np.linspace(-c * 0.6 + 0.08, c * 0.6 - 0.08, 4):
            bpy.ops.mesh.primitive_cylinder_add(radius=0.008, depth=0.28, location=(k, SP * 0.5, Hd + 0.34))
            o = bpy.context.active_object; mt = bpy.data.materials.new("ferro_g"); mt.use_nodes = True
            mt.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*lin(FE["colori"]["base"]), 1); o.data.materials.append(mt)

    # attorno
    if attorno == "gradino_o_pietra_davanti":
        lg = W + 0.3; pr = 0.35; hh = 0.14
        U, V, dep, col = faccia_muro(lg, pr, SEME * 100 + 80, 0.006)
        lastra("gradino_sopra", U, V, dep * 0.4, col, lambda U_, V_, d: np.stack([U_ - lg / 2, -pr + V_, hh + d * 0.4], -1), 0.3)
        U, V, dep, col = faccia_muro(lg, hh, SEME * 100 + 81, 0.006)
        lastra("gradino_davanti", U, V, dep * 0.4, col, lambda U_, V_, d: np.stack([U_ - lg / 2, -pr - d * 0.4 + 0 * U_, V_], -1), 0.3)
    elif attorno == "panca_accanto":
        xp = (c + ML * 0.5 + 0.35) * (-1 if bott else (1 if hinge < 0 else -1)); lp = min(1.2, ML + 0.4)
        xp = -(c + 0.1 + lp / 2) if bott else (c + 0.1 + lp / 2) * (1 if hinge < 0 else -1)
        scatola("panca_seduta", lp, 0.3, 0.05, (xp, -0.17, 0.44), LG, SEME + 90)
        for s in (-1, 1): scatola("panca_gamba", 0.06, 0.26, 0.42, (xp + s * (lp / 2 - 0.1), -0.17, 0.21), LG, SEME + 91 + s, verticale=True)
    elif attorno == "tettoia_o_pensilina":
        lt = W + 0.8; pt = 0.75; zt_ = Hd + (0.45 if "arco" not in testata else 0.35); a = math.radians(28)
        U, V = griglia(lt, pt / math.cos(a), 0.006)
        cl, dl = legno(U, V, LG, SEME + 95, verticale=False, eta=ETA * 1.3)
        xs = np.arange(0, lt, 0.16); bd = np.min(np.abs(U[..., None] - xs), -1); cl *= (1 - 0.5 * smooth(0.005, 0.001, bd))[..., None]
        lastra("tettoia", U, V, dl + 0.004 * (bd < 0.02), cl, lambda U_, V_, d: np.stack([U_ - lt / 2, -V_ * math.cos(a) - d * math.sin(a), zt_ - V_ * math.sin(a) + d * math.cos(a)], -1), 0.3)
        for s in (-1, 1):
            scatola("mensola_tettoia", 0.06, 0.06, 0.55, (s * (lt / 2 - 0.15), -0.3, zt_ - 0.4), LG, SEME + 96, rot=(math.radians(-45), 0, 0), verticale=True)

    # frasca o ghirlanda: fronde
    if addosso in ("frasca_della_taverna", "ghirlanda_o_ramo"):
        r = np.random.default_rng(SEME + 99); vf = REG["verde_fronde"]
        if addosso == "frasca_della_taverna": cx, cz, rr, n = c * 0.2 + ML * 0.3 + c, Hd + 0.1, 0.22, 70
        else: cx, cz, rr, n = 0.0 if tipo in ("a_due_battenti", "carraia") else 0.0, SOG + 1.55, 0.17, 60
        for k in range(n):
            if addosso == "ghirlanda_o_ramo":
                t = r.uniform(0, 2 * math.pi); p = (cx + rr * math.cos(t), y0 - 0.03, cz + rr * math.sin(t))
            else:
                p = (cx + r.normal(0, rr * 0.5), -0.15 + r.normal(0, 0.05), cz - abs(r.normal(0, rr)))
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=r.uniform(0.025, 0.045), location=p)
            o = bpy.context.active_object; o.scale = (1, 0.5, 1.4); o.rotation_euler = tuple(r.uniform(0, 3, 3))
            mt = bpy.data.materials.new("fronda"); mt.use_nodes = True
            mt.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*lin(vf[k % len(vf)]), 1); o.data.materials.append(mt)
    if addosso == "sbarrata_con_assi" and tipo != "tenda_o_pelle":
        for k, s in enumerate((1, -1)):
            ll = math.hypot(W + 0.3, Hd * 0.6)
            scatola("asse_sbarra", ll, 0.025, 0.16, (0.0, -0.02, SOG + Hd * 0.45), LG, SEME + 110 + k, rot=(0, s * math.atan2(Hd * 0.6, W + 0.3), 0))

    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "porta.blend"))
    # registro delle variabili per la prova di copertura
    G = REG["variabili"]["gruppi"]
    def voce(nome, valore, st=None):
        if st is None: st = "non si applica" if valore in (None, []) else "costruito"
        return {"variabile": G[nome], "valore": valore, "stato": st, "valori_non_costruibili": []}
    R.registro["variabili"] = {k: voce(k, v) for k, v in {"tipo": tipo, "testata": testata, "costruzione": costr, "cardini": cardini,
                               "chiusura": chiusura, "accessori": accessori, "addosso": addosso, "attorno": attorno, "legno": legno_id, "finitura": finitura}.items()}
    t_ = lambda s: (s or "").replace("_", " ")
    righe = [f"{W:.2f} × {Hd:.2f} m · muro {t_(muro_tipo)} {SP:.2f}",
             " · ".join(x for x in (t_(tipo), t_(testata), t_(costr) if costr else None) if x),
             " · ".join(x for x in (LG["titolo"], t_(finitura) if finitura else None, t_(cardini) if cardini else None, t_(chiusura) if chiusura and chiusura != "niente" else None) if x),
             ", ".join(t_(x) for x in accessori + ([addosso] if addosso != "niente" else []) + ([attorno] if attorno != "nessuno" else []))]
    json.dump({"seme": SEME, "tipo": tipo, "regole": R.registro, "avvisi": avvisi + list(R.avvisi), "righe_pezzo": [x for x in righe if x],
               "ingombro_m": [round(Lw, 3), round(SP + (0.75 if attorno == "tettoia_o_pensilina" else 0.35), 3), round(Hw, 3)]},
              open(os.path.join(OUT, "porta.json"), "w"), indent=1, ensure_ascii=False, default=float)
    print("PORTA OK", tipo, testata, costr, cardini, chiusura, accessori, addosso, attorno, legno_id, finitura, muro_tipo)
