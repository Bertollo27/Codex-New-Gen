# Taverna del villaggio (edifici speciali, villaggio medievale, 25/12).
# Uso a sé:  python3 taverna.py SEME CARTELLA      (SCHEDE='{"insegna":"tavola_appesa_al_braccio","figura":"brocca","lusso":0.3}')
#   -> CARTELLA/taverna.blend + taverna.json (registro: scelte, misure, variabili con stato, righe dell'etichetta, agganci)
# Struttura minima nel codice: casa grande (due o tre piani, o con soppalco), insegna (tavola dipinta appesa al braccio di
# ferro, tavola sul muro, frasca sopra la porta, cerchio con la frasca su una pertica), parti (panche e tavolo fuori,
# stallaggio con mangiatoia e rastrelliera, cantina con la botola e le botti, loggia, ballatoio), addosso e attorno.
# Frequenze, «sposta», misure e coerenze dalla scheda ricerca-reale/schede-variabili/taverna.json (insegne dal 1393, frasca).
# Riuso senza copiare: la casa da casa.py (loggia, ballatoio, tettoia laterale per lo stallaggio, edera e legna al muro),
# botti da botte.py, lanterna da lume.py, carro da carro.py, pozzo da pozzo.py, cavallo da animale.py; velo e ferro da
# fucina.py; insegna, frasca, tavolo, panche, mangiatoia, rastrelliera e botola con l'accumulatore di annesso_geo.py.
# Coordinate: casa centrata nell'origine, colmo lungo x, la strada verso y < 0; suolo a z = 0.
import math, os, sys, json, subprocess
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import edifici_speciali as E
import annesso_geo as G
from muro import lin, smooth, vrum
from fucina import t_ferro, decalco

QUI = os.path.dirname(os.path.abspath(__file__))


# ============================================================================ figure dipinte sull'insegna (maschere 0-1)
def _disco(U, V, cx, cy, r): return smooth(r + 0.006, r - 0.006, np.hypot(U - cx, V - cy))
def _poligono(U, V, P):
    P = np.asarray(P, float); m = np.zeros(U.shape, bool); n = len(P)       # pari e dispari (raggio orizzontale)
    for i in range(n):
        (x0, y0), (x1, y1) = P[i], P[(i + 1) % n]
        c = ((y0 > V) != (y1 > V)) & (U < (x1 - x0) * (V - y0) / (y1 - y0 + 1e-12) + x0); m ^= c
    return m.astype(float)
def _barra(U, V, a, b, w):
    a, b = np.asarray(a, float), np.asarray(b, float); d = b - a; L2 = float(d @ d)
    t = np.clip(((U - a[0]) * d[0] + (V - a[1]) * d[1]) / L2, 0, 1)
    return smooth(w / 2 + 0.005, w / 2 - 0.005, np.hypot(U - a[0] - t * d[0], V - a[1] - t * d[1]))

def figura(nome, U, V, r):
    """Maschera della figura (U, V in [0,1], V verso l'alto) e una seconda maschera per i particolari di un altro colore."""
    det = np.zeros_like(U)
    if nome == "brocca":
        vv = (V - 0.18) / 0.64; prof = 0.22 * np.sin(np.clip(vv, 0, 1) * math.pi) ** 0.7 + 0.06 * (vv > 0.78)
        corpo = ((vv > 0) & (vv < 1) & (np.abs(U - 0.47) < prof + 0.04)).astype(float)
        ansa = np.clip(_disco(U, V, 0.72, 0.56, 0.14) - _disco(U, V, 0.72, 0.56, 0.09), 0, 1) * (U > 0.66)
        becco = _poligono(U, V, [(0.3, 0.8), (0.16, 0.9), (0.33, 0.86)])
        m = np.clip(corpo + ansa + becco, 0, 1); det = _barra(U, V, (0.3, 0.42), (0.64, 0.42), 0.025) * m
    elif nome == "grappolo":
        m = np.zeros_like(U); k = 0
        for row, n in enumerate((4, 4, 3, 3, 2, 1)):
            for i in range(n):
                cx = 0.5 + (i - (n - 1) / 2) * 0.13 + r.normal(0, 0.008); cy = 0.66 - row * 0.1
                m = np.maximum(m, _disco(U, V, cx, cy, 0.068))
        det = _barra(U, V, (0.5, 0.72), (0.53, 0.86), 0.03)
        foglia = _poligono(U, V, [(0.53, 0.8), (0.68, 0.92), (0.82, 0.86), (0.74, 0.76), (0.6, 0.76)])
        det = np.clip(det + foglia, 0, 1); m = np.clip(m + det, 0, 1)
    elif nome == "stella":
        a = np.linspace(0, 2 * math.pi, 17)[:-1] + math.pi / 2; rr = np.where(np.arange(16) % 2 == 0, 0.36, 0.15)
        m = _poligono(U, V, np.c_[0.5 + rr * np.cos(a), 0.5 + rr * np.sin(a)]); det = _disco(U, V, 0.5, 0.5, 0.06)
    elif nome == "luna":
        m = np.clip(_disco(U, V, 0.5, 0.5, 0.3) - _disco(U, V, 0.62, 0.56, 0.26), 0, 1)
        det = _disco(U, V, 0.4, 0.55, 0.025) * m
    elif nome == "chiavi_incrociate":
        m = np.zeros_like(U)
        for s in (-1, 1):
            a, b = (0.5 - 0.3 * s, 0.2), (0.5 + 0.22 * s, 0.78)
            m = np.maximum(m, _barra(U, V, a, b, 0.05))
            ring = np.clip(_disco(U, V, b[0] + 0.04 * s, b[1] + 0.05, 0.09) - _disco(U, V, b[0] + 0.04 * s, b[1] + 0.05, 0.05), 0, 1)
            dente = _poligono(U, V, [(a[0], a[1]), (a[0] + 0.1 * s, a[1] + 0.02), (a[0] + 0.12 * s, a[1] + 0.09), (a[0] + 0.03 * s, a[1] + 0.1)])
            m = np.maximum(m, np.maximum(ring, dente))
    elif nome == "botte":
        x = (U - 0.5) / 0.32; y = (V - 0.5) / 0.26
        m = ((np.abs(x) < 1) & (np.abs(y) < 1 - 0.18 * x * x)).astype(float)
        det = ((np.abs(np.abs(x) - 0.62) < 0.07) | (np.abs(np.abs(x) - 0.88) < 0.05)).astype(float) * m
    elif nome == "gallo":
        corpo = np.clip(_disco(U, V, 0.5, 0.45, 0.16) + _disco(U, V, 0.62, 0.48, 0.12), 0, 1)
        collo = _barra(U, V, (0.62, 0.5), (0.66, 0.68), 0.1); testa = _disco(U, V, 0.66, 0.72, 0.065)
        coda = np.zeros_like(U)
        for k in range(4):
            a = math.radians(110 + 18 * k); c = (0.36 + 0.08 * math.cos(a), 0.55 + 0.16 * math.sin(a))
            coda = np.maximum(coda, np.clip(_disco(U, V, c[0], c[1], 0.16) - _disco(U, V, c[0] + 0.04, c[1] - 0.03, 0.15), 0, 1))
        gambe = _barra(U, V, (0.5, 0.3), (0.47, 0.14), 0.025) + _barra(U, V, (0.58, 0.32), (0.6, 0.14), 0.025)
        becco = _poligono(U, V, [(0.71, 0.74), (0.79, 0.71), (0.71, 0.69)])
        m = np.clip(corpo + collo + testa + coda + gambe, 0, 1)
        det = np.clip(_poligono(U, V, [(0.62, 0.77), (0.64, 0.84), (0.67, 0.8), (0.7, 0.85), (0.71, 0.76)]) + becco + _disco(U, V, 0.69, 0.65, 0.025), 0, 1)
        m = np.clip(m + det, 0, 1)
    else:
        m = np.zeros_like(U)
    return m, det


def t_insegna(fig, seme, w, h, eta, nu=512):
    """Tavola dipinta: fondo, cornice, figura e particolari; vecchiaia = colori sbiaditi, venatura che riaffiora,
    scaglie di pittura saltate a bordo netto (più ai margini e in basso, dove l'acqua cola), crepe lungo le assi."""
    r = np.random.default_rng(seme); nv = max(64, int(nu * h / w))
    U, V = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv), indexing="ij")
    fondi = [[0.16, 0.24, 0.14], [0.45, 0.1, 0.08], [0.12, 0.16, 0.3], [0.55, 0.4, 0.15], [0.1, 0.09, 0.08]]
    figure = [[0.82, 0.62, 0.2], [0.85, 0.82, 0.72], [0.75, 0.18, 0.12], [0.88, 0.7, 0.3]]
    fondo = lin(np.array(fondi[int(r.integers(len(fondi)))])); col_f = lin(np.array(figure[int(r.integers(len(figure)))]))
    col_d = lin(np.array([0.08, 0.07, 0.06]) if r.random() < 0.5 else np.array([0.85, 0.82, 0.72]))
    assi = np.floor(U * max(2, int(round(w / 0.2))))
    legno = lin(np.array([0.42, 0.32, 0.22])) * (0.8 + 0.2 * (0.5 + 0.5 * np.sin(V * 120 + 7 * G.rumore(nu, nv, 3, 30, seme))))[..., None]
    m, det = figura(fig, U, (V - 0.08) / 0.84 * 1.0, r)
    cornice = ((U < 0.06) | (U > 0.94) | (V < 0.05) | (V > 0.95)).astype(float)
    filetto = ((np.abs(U - 0.085) < 0.008) | (np.abs(U - 0.915) < 0.008) | (np.abs(V - 0.075) < 0.006) | (np.abs(V - 0.925) < 0.006)).astype(float)
    col = fondo * (1 - m[..., None]) + col_f * m[..., None]
    col = col * (1 - det[..., None]) + col_d * det[..., None]
    col = col * (1 - cornice[..., None]) + lin(np.array([0.2, 0.15, 0.1])) * cornice[..., None]
    col = col * (1 - filetto[..., None]) + col_f * filetto[..., None] * 0.9
    # vecchiaia
    sbiadito = 0.06 + 0.12 * eta
    col = col * (1 - sbiadito) + lin(np.array([0.6, 0.58, 0.52])) * sbiadito * (0.9 + 0.1 * G.rumore(nu, nv, 30, 30, seme + 1))[..., None]
    bordo = np.minimum(np.minimum(U, 1 - U), np.minimum(V, 1 - V) * h / w)
    prob = 0.3 * eta * (smooth(0.1, 0.0, bordo) + 0.5 * smooth(0.35, 0.0, V)) * (0.3 + 0.7 * smooth(0.5, 1.5, G.rumore(nu, nv, 2, 2, seme + 4)))
    sc = G.rumore(nu, nv, 5, 4, seme + 2) + 0.35 * G.rumore(nu, nv, 1, 1, seme + 3)
    saltato = (sc > 2.6 - 2.6 * prob).astype(float)                              # bordo netto: scaglie, non chiazze sfumate
    col = col * (1 - saltato[..., None]) + legno * saltato[..., None]
    crepa = smooth(0.06, 0.0, np.abs((U * max(2, int(round(w / 0.2)))) - assi - 0.0)) * 0.5
    col = col * (1 - crepa[..., None] * 0.7)
    return dict(col=col, alt=0.0006 * saltato - 0.001 * crepa, tile=(w, h), ruvido=0.8, forza=0.8)


def t_foglia(seme, secca, nu=256):
    """Atlante 2×2 di foglie (RGBA lineare): ellisse con nervatura, verde che vira al giallo e al marrone con «secca»."""
    r = np.random.default_rng(seme); img = np.zeros((nu, nu, 4))
    for k in range(4):
        i0, j0 = (k % 2) * nu // 2, (k // 2) * nu // 2; n = nu // 2
        U, V = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, n), indexing="ij")
        a = 0.36 + 0.08 * r.random(); f = (U / a) ** 2 + (V / 0.92) ** 2 * (1 + 0.25 * V)
        mask = f < 1.0
        verde = lin(np.array([0.2, 0.33, 0.1])) * (0.8 + 0.3 * r.random()); giallo = lin(np.array([0.55, 0.45, 0.15])); bruno = lin(np.array([0.32, 0.2, 0.1]))
        s = np.clip(secca + 0.25 * r.normal(), 0, 1)
        c = verde * (1 - s) + (giallo if s < 0.6 else bruno) * s
        col = np.ones((n, n, 3)) * c * (0.9 + 0.15 * (1 - np.abs(U) / a))[..., None]
        col = col * (1 - 0.35 * (np.abs(U) < 0.025)[..., None])
        img[i0:i0 + n, j0:j0 + n, :3] = col; img[i0:i0 + n, j0:j0 + n, 3] = mask
    return img


def t_fieno(seme, nu=256):
    """Fieno: fili sottili paralleli giallo-verdi con fili più scuri e qualche stelo secco chiaro."""
    tile = (0.25, 0.25); f1 = G.rumore(nu, nu, 1, 30, seme); f2 = G.rumore(nu, nu, 30, 1, seme + 1); g = G.rumore(nu, nu, 12, 12, seme + 2)
    fili = np.maximum(smooth(0.6, 1.8, f1), smooth(0.8, 2.0, f2))
    col = lin(np.array([0.56, 0.5, 0.26])) * (0.75 + 0.2 * g)[..., None] * (0.7 + 0.45 * fili)[..., None]
    col = col * (1 - 0.3 * smooth(0.8, 2.0, G.rumore(nu, nu, 6, 6, seme + 3)))[..., None] + lin(np.array([0.3, 0.33, 0.12])) * 0.15
    return dict(col=col, alt=0.004 * fili + 0.002 * g, tile=tile, ruvido=0.95, forza=1.5)


def carte(nome, quads, img):
    """Una maglia di quad con l'atlante RGBA di foglie; alfa a soglia (MASK nel glTF), due facce."""
    import bpy
    V = np.concatenate([q[0] for q in quads]); F = [tuple(range(4 * i, 4 * i + 4)) for i in range(len(quads))]
    me = bpy.data.meshes.new(nome); me.from_pydata([tuple(p) for p in V], [], F); me.update()
    uv = me.uv_layers.new(name="UV"); UV = np.concatenate([q[1] for q in quads]); uv.data.foreach_set("uv", UV.astype(np.float32).ravel())
    nu = img.shape[0]; im = bpy.data.images.new(nome, nu, nu, alpha=True)
    px = np.concatenate([E.srgb(np.clip(img[..., :3], 0, 1)), img[..., 3:4]], -1).transpose(1, 0, 2)
    im.pixels.foreach_set(px.astype(np.float32).ravel()); im.file_format = "PNG"; im.pack()
    m = bpy.data.materials.new(nome); m.use_nodes = True; nt = m.node_tree; p = nt.nodes["Principled BSDF"]
    p.inputs["Roughness"].default_value = 0.7
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = im; nt.links.new(tx.outputs["Color"], p.inputs["Base Color"])
    rd = nt.nodes.new("ShaderNodeMath"); rd.operation = "ROUND"; nt.links.new(tx.outputs["Alpha"], rd.inputs[0]); nt.links.new(rd.outputs[0], p.inputs["Alpha"])
    m.use_backface_culling = False
    me.materials.append(m); o = bpy.data.objects.new(nome, me); bpy.context.scene.collection.objects.link(o); return o


if __name__ == "__main__":
    import bpy, bmesh
    from mathutils import Matrix
    from schede import RegoleSchede, fattore_sposta
    from regole import RICERCA, CARTELLA_REGOLE
    SEME, OUT = int(sys.argv[-2]), sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
    PARTI = os.path.join(OUT, "parti"); os.makedirs(PARTI, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _sc = json.loads(os.environ.get("SCHEDE", "{}") or "{}")
    # valori come «coppi» o «quercia» sono anche nomi di famiglie di schede degli studi: le scelte del pezzo si tolgono prima di RegoleSchede
    REG = json.load(open(os.path.join(CARTELLA_REGOLE, "taverna.json"), encoding="utf-8")); _gr = REG["variabili"]["gruppi"]
    os.environ["SCHEDE"] = json.dumps({k: v for k, v in _sc.items() if k not in _gr and k not in ("copertura", "figura", "insegna")})
    R = RegoleSchede("taverna", SEME, lusso=_sc.get("lusso"))
    SC = {**R._scelte, **_sc}; LUS = R.lusso
    sv = json.load(open(os.path.join(RICERCA, "schede-variabili", "taverna.json"), encoding="utf-8")); CM = sv.get("caso_medio", "")
    contesto = {"V-LUS": R.scale.get("V-LUS"), "V-REG": SC.get("regione", "centro_europea"), "V-EPO": SC.get("epoca", "basso_medioevo"),
                "V-ABB": SC.get("abbandono", "abitato"), "V-INS": SC.get("insediamento", "villaggio"), "V-STA": None}
    ETA = R.cursori.get("eta", 1.0); avvisi = []; stati = {}

    def var(sez, vid):
        for v in sv["sezioni"][sez]:
            if v["id"] == vid: return v
    def freq(sez, vid):
        out = {}
        for x in var(sez, vid)["valori"]:
            f = x.get("frequenza", 0.0)
            for cod, fatt in (x.get("sposta") or {}).items():
                if contesto.get(cod): f *= fattore_sposta(cod, fatt, contesto[cod], CM)
            out[x["id"]] = f
        return out
    def estrai(nome, sez, vid, ammessi=None, escludi=()):
        if nome in SC: return SC[nome]
        fq = freq(sez, vid); ids = [k for k in fq if (ammessi is None or k in ammessi) and k not in escludi] or list(ammessi or fq)
        p = np.array([max(fq.get(k, 0.0), 1e-6) for k in ids]); return ids[int(R.caso(nome).choice(len(ids), p=p / p.sum()))]
    def insieme(nome, sez, vid, escludi=(), massimo=3):
        if nome in SC: v = SC[nome]; return v if isinstance(v, list) else [x for x in str(v).split(",") if x]
        r = R.caso(nome); fq = freq(sez, vid)
        return [k for k, f in fq.items() if k not in escludi and r.random() < f * 1.5][:massimo]
    rr = np.random.default_rng(SEME + 5)

    # ================================================================== scelte, con le coerenze della scheda
    pianta = estrai("pianta", "forma_base", "pianta"); piani = estrai("piani", "forma_base", "piani")
    insegna = estrai("insegna", "struttura", "insegna")
    TAVOLA = insegna in ("tavola_appesa_al_braccio", "tavola_dipinta_sul_muro")
    fig = estrai("figura", "struttura", "figura") if TAVOLA else None
    parti = [p for p in insieme("parti", "struttura", "parti") if p != "niente"]
    if piani == "un_piano_e_soppalco" and "ballatoio_alle_camere" in parti: parti.remove("ballatoio_alle_camere")
    addosso = [a for a in insieme("addosso", "sopra_addosso", "addosso") if a != "niente"]
    attorno = estrai("attorno", "attorno", "attorno")
    muro_s = estrai("muro", "materiali_finitura_decoro", "muro"); copertura = estrai("copertura", "materiali_finitura_decoro", "copertura")

    L = G.Lavoro(SEME)
    LGQ = E.materiale("legno-quercia")
    L.materiale("legno", G.t_legno(SEME + 1, LGQ, 1.4 + 0.4 * ETA, tile=(0.3, 1.6)))
    L.materiale("legno_tavola", G.sporca(G.t_legno(SEME + 2, LGQ, 1.0 + 0.3 * ETA, tile=(0.3, 1.2)), SEME + 3, [0.2, 0.15, 0.1], 0.3, macchia=12))
    L.materiale("ferro", t_ferro(SEME + 7))
    L.materiale("ferro_rugginoso", t_ferro(SEME + 8, ruggine=0.75))
    L.materiale("ceramica", G.sporca(G.t_tinta([0.55, 0.32, 0.18], 0.6), SEME + 9, [0.3, 0.17, 0.1], 0.4, macchia=5))
    L.materiale("smalto", G.t_tinta([0.32, 0.36, 0.16], 0.35))
    L.materiale("corda", G.t_tinta([0.55, 0.46, 0.32], 0.9))
    L.materiale("fieno", t_fieno(SEME + 10))
    rp = R.caso("pietra"); cand = [p for p in E.pietre() if "ardesia" not in p]
    PI = json.load(open(cand[int(rp.integers(len(cand)))], encoding="utf-8"))
    L.materiale("pietra", G.t_pietra(SEME + 13, PI))
    oggetti = []
    def aggiungi(x):
        if x is None: return
        if isinstance(x, (list, tuple)): oggetti.extend(o for o in x if o is not None)
        else: oggetti.append(x)
    agganci = {}

    def avvia(script, seme, cart, schede):
        os.makedirs(cart, exist_ok=True)
        return subprocess.Popen([sys.executable, os.path.join(QUI, script), str(seme), cart], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                env={**os.environ, "SCHEDE": json.dumps(schede)})
    def aspetta(pr, script, cart):
        out, err = pr.communicate()
        if pr.returncode: raise RuntimeError(f"{script}: " + out[-600:] + err[-1500:])
        return json.load(open(os.path.join(cart, os.path.splitext(script)[0] + ".json"), encoding="utf-8"))

    # ================================================================== casa (e intanto botti, lanterna, carro, pozzo)
    annessi = []
    if "loggia_o_portico" in parti: annessi.append("loggia_o_portico")
    if "ballatoio_alle_camere" in parti: annessi += ["ballatoio_di_legno", "scala_esterna"]
    if "stallaggio_per_i_cavalli" in parti: annessi.append("tettoia_laterale")
    sumu = (["edera_o_rampicante"] if "edera" in addosso else []) + (["legna_accatastata_al_muro"] if "legna_al_muro" in addosso else [])
    casa_sc = {"pianta": pianta, "piani": piani, "verso_la_strada": "gronda_sulla_strada", "accostamento": "isolata", "muro": muro_s, "copertura": copertura,
               "porte": "una", "finestre_per_lato": "molte_e_ai_piani" if piani != "un_piano_e_soppalco" else "una_o_due",
               "fuoco": "due_camini_o_più" if piani == "tre_piani_o_più" else "un_camino", "annessi": annessi[:3],
               "dettagli": (["anello_per_legare_le_bestie"] if attorno == "cavallo_legato" else []) + (["sedile_in_pietra_accanto_alla_porta"] if rr.random() < 0.3 else []),
               "vicino": [], "recinto_della_casa": "nessuno", "decoro": "nessuno", "su_muri_e_tetto": sumu, "stagione_e_meteo": "niente", "lusso": LUS}
    cart_c = os.path.join(PARTI, "casa"); pc = avvia("casa.py", SEME * 10 + 1, cart_c, casa_sc)
    botti = []
    if "cantina_con_botti" in parti: botti += [("cantina0", {"forma": "botte_a_pancia", "posa": "coricata_su_cavalletti", "funzione": "vino", "posizione": "bottega_o_taverna"}),
                                               ("cantina1", {"forma": "botte_a_pancia", "posa": "in_piedi", "funzione": "vino", "posizione": "bottega_o_taverna"})]
    if "botti_vuote_appoggiate" in addosso: botti += [(f"vuota{k}", {"forma": "barile_piccolo" if k else "botte_a_pancia", "posa": "in_piedi", "funzione": "birra", "posizione": "cortile"}) for k in range(2)]
    extra = {n: avvia("botte.py", SEME * 10 + 10 + k, os.path.join(PARTI, n), s) for k, (n, s) in enumerate(botti)}
    if "lanterna_sulla_porta" in addosso: extra["lume"] = avvia("lume.py", SEME * 10 + 30, os.path.join(PARTI, "lume"), {"tipo": "lanterna_di_corno", "posizione": "al_muro", "luce": "spenta"})
    if attorno == "carro_fermo": extra["carro"] = avvia("carro.py", SEME * 10 + 31, os.path.join(PARTI, "carro"), {})
    if attorno == "pozzo_o_abbeveratoio": extra["pozzo"] = avvia("pozzo.py", SEME * 10 + 32, os.path.join(PARTI, "pozzo"), {"tipo": "pozzo_a_vera" if rr.random() < 0.6 else "fontana_a_vasca_con_cannella"})
    JC = aspetta(pc, "casa.py", cart_c)
    Lc = JC["regole"]["misure"]["lungo"]; Wc = JC["regole"]["misure"]["largo"]; Hg = JC["regole"]["misure"]["muro_alto_gronda"]
    oc = E.importa(os.path.join(cart_c, "casa.blend"), ("",), ("suolo", "terreno", "aia", "orto", "recinto", "vicino"), prefisso="casa_"); aggiungi(oc)
    lo_c, hi_c = E.ingombro([o for o in oc if o.type == "MESH"])
    porte = JC.get("agganci", {}).get("porte", [])
    pd = np.array(porte[0]["centro"] if porte else [0.0, -Wc / 2]); nd = np.array(porte[0].get("n", [0, -1]) if porte else [0, -1.0])
    td = np.array([-nd[1], nd[0]])                                        # lungo il muro, verso destra di chi guarda la porta da fuori... (n ruotato)
    lato = -1.0 if (pd @ td) > 0 else 1.0                                 # l'insegna va dal lato del fronte più lungo libero
    agganci["porta"] = {"centro": pd.round(3).tolist(), "n": nd.round(3).tolist()}
    def P3(u, s, z):                                                      # u lungo il muro (td), s fuori dal muro (nd), z quota
        p = pd + td * u + nd * s; return np.array([p[0], p[1], z])

    # ================================================================== insegna
    zq = R.misura("insegna_quota"); wI, hI = R.misura("insegna_larga"), R.misura("insegna_alta")
    u_ins = lato * 1.05
    def tavola(nome, centro, eu, ev, w, h, sp, img_t):
        """Tavola dipinta: due facce col disegno (eu orizzontale, ev in alto), bordo di legno."""
        L.materiale(nome, img_t); c = np.asarray(centro, float); en = np.cross(eu, ev)
        for s in (1, -1):
            o = c + en * s * sp / 2
            ue = eu if s > 0 else -eu
            P = np.array([[o + ue * (x - w / 2) + ev * (y - h / 2) for y in (0, h)] for x in (0, w)])
            UVq = np.array([[[x if s > 0 else w - x, y] for y in (0, h)] for x in (0, w)])
            G.foglio(L, nome, 2, 2, P, UVq)
        for a, b in (((-w / 2, -h / 2), (w / 2, -h / 2)), ((w / 2, -h / 2), (w / 2, h / 2)), ((w / 2, h / 2), (-w / 2, h / 2)), ((-w / 2, h / 2), (-w / 2, -h / 2))):
            pa = c + eu * a[0] + ev * a[1]; pb = c + eu * b[0] + ev * b[1]
            G.estrudi(L, "legno_tavola", np.array([pa, pb]), G.rettangolo(sp * 1.6, 0.035, 0.004), su=en)
    stato_ins = "costruito"
    if insegna == "tavola_appesa_al_braccio":
        B = R.misura("braccio_insegna"); z_b = zq + hI / 2 + 0.25
        a = P3(u_ins, 0.0, z_b); b = P3(u_ins, B, z_b)
        G.estrudi(L, "ferro", np.array([a, b]), G.rettangolo(0.03, 0.018, 0.003), su=np.array([0, 0, 1.0]))
        G.estrudi(L, "ferro", np.array([P3(u_ins, 0.0, z_b - 0.55), P3(u_ins, B * 0.62, z_b - 0.01)]), G.rettangolo(0.022, 0.014, 0.002), su=np.r_[td, 0])
        t = np.linspace(0, 3.6 * math.pi, 50); rs = 0.13 * np.exp(-0.12 * t)            # voluta di ferro battuto fra braccio e saetta
        Pv = np.array([P3(u_ins, 0.22 + 0.14 + rs_ * math.cos(tt), z_b - 0.17 + rs_ * math.sin(tt)) for tt, rs_ in zip(t, rs)])
        G.estrudi(L, "ferro", Pv, G.rettangolo(0.014, 0.008, 0.002), su=np.r_[td, 0], tappi=True)
        G.estrudi(L, "ferro", np.array([P3(u_ins, -0.01, z_b - 0.62), P3(u_ins, -0.01, z_b + 0.07)]), G.rettangolo(0.06, 0.012, 0.002), su=np.r_[nd, 0])   # piastra al muro
        swing = rr.normal(0, 0.04)
        for k, s_ in enumerate((0.12 + B * 0.1, B - 0.08)):
            q0 = P3(u_ins, s_, z_b - 0.02); q1 = P3(u_ins, s_ + swing * 0.1, zq + hI / 2 + 0.04)
            for j in range(3):                                                           # catenella: tre maglie
                cz = q0 + (q1 - q0) * (j + 0.5) / 3
                G.tornio(L, "ferro", [(0.016, -0.03), (0.022, 0.0), (0.016, 0.03), (0.011, 0.0), (0.016, -0.03)], tuple(cz), k=10)
        eu = np.r_[nd, 0]; ev = np.array([0, 0, 1.0])
        tavola("insegna", P3(u_ins, 0.12 + (B - 0.2) / 2, zq), eu, ev, wI, hI, 0.03, t_insegna(fig, SEME + 50, wI, hI, ETA))
    elif insegna == "tavola_dipinta_sul_muro":
        wI2, hI2 = wI * 1.8, hI * 0.8
        tavola("insegna", P3(0.0, 0.05, 2.35 + hI2 / 2), np.r_[td, 0] * 1.0, np.array([0, 0, 1.0]), wI2, hI2, 0.03, t_insegna(fig, SEME + 50, wI2, hI2, ETA))
        for k in (-1, 1): G.estrudi(L, "ferro", np.array([P3(k * wI2 * 0.4, 0.0, 2.35 + hI2 * 0.9), P3(k * wI2 * 0.4, 0.09, 2.35 + hI2 * 0.9)]), G.tondo(0.008, 6), su=np.array([0, 0, 1.0]))
    # frasca: mazzo di rami con le foglie (carte con alfa a soglia), legato al centro
    def frasca(centro, giu, lunga, seme, secca):
        r = np.random.default_rng(seme); c = np.asarray(centro, float); quads = []
        img = t_foglia(seme, secca)
        for k in range(int(r.integers(9, 15))):
            a = r.uniform(0, 2 * math.pi); d = np.array([0.35 * math.cos(a), 0.35 * math.sin(a), 0]) + np.asarray(giu, float) * r.uniform(0.8, 1.2)
            d /= np.linalg.norm(d); Lr = lunga * r.uniform(0.6, 1.0)
            P = np.array([c + d * Lr * t + np.array([0, 0, -0.08 * t * t]) for t in np.linspace(0, 1, 6)])
            G.verga(L, "legno", P, 0.009, seme + k, rastrema=0.7, k=5)
            for j in range(int(r.integers(8, 14))):                                       # foglie lungo il rametto
                t = r.uniform(0.25, 1.0); p = c + d * Lr * t + np.array([0, 0, -0.08 * t * t])
                s = r.uniform(0.05, 0.08); e1 = np.cross(d, r.normal(size=3)); e1 /= np.linalg.norm(e1); e2 = np.cross(d, e1)
                e2 = e2 * 0.6 + d * 0.8; e2 /= np.linalg.norm(e2)
                kq = int(r.integers(4)); u0, v0 = (kq % 2) * 0.5, (kq // 2) * 0.5
                V4 = np.array([p - e1 * s * 0.5, p + e1 * s * 0.5, p + e1 * s * 0.5 + e2 * s * 1.6, p - e1 * s * 0.5 + e2 * s * 1.6])
                quads.append((V4, np.array([[u0, v0], [u0 + 0.5, v0], [u0 + 0.5, v0 + 0.5], [u0, v0 + 0.5]])))
        G.tornio(L, "corda", [(0.03, -0.03), (0.034, 0.0), (0.03, 0.03), (0.0, 0.03)], tuple(c), k=10)
        aggiungi(carte(f"frasca_foglie_{seme}", quads, img))
    if insegna == "frasca_sopra_la_porta":
        hd = 2.25
        G.estrudi(L, "ferro_rugginoso", np.array([P3(0.0, 0.0, hd + 0.35), P3(0.0, 0.14, hd + 0.35), P3(0.0, 0.14, hd + 0.3)]), G.tondo(0.008, 6), su=np.array([0, 0, 1.0]))
        frasca(P3(0.0, 0.16, hd + 0.3), (0, 0, -1), R.misura("frasca_lunga"), SEME + 60, rr.uniform(0.0, 0.7))
    elif insegna == "cerchio_con_la_frasca_su_una_pertica":
        Lp = R.misura("pertica_lunga"); zp = zq + 0.4; a = P3(u_ins, 0.0, zp); b = P3(u_ins, Lp, zp + Lp * 0.15)
        G.verga(L, "legno", np.array([a, (a + b) / 2, b]), 0.04, SEME + 61, rastrema=0.35, k=8)
        Dc = R.misura("cerchio_diametro"); cc = b - np.array([0, 0, Dc / 2 + 0.12]) - (b - a) * 0.05
        th = np.linspace(0, 2 * math.pi, 41); eu = np.r_[nd, 0]
        Pc = np.array([cc + (Dc / 2) * (math.cos(t) * eu + math.sin(t) * np.array([0, 0, 1.0])) for t in th])
        G.estrudi(L, "ferro_rugginoso", Pc, G.rettangolo(0.03, 0.008, 0.002), su=np.r_[td, 0], tappi=False)
        G.verga(L, "corda", np.array([b - (b - a) * 0.05, cc + np.array([0, 0, Dc / 2])]), 0.008, SEME + 62, rastrema=0.0)
        for k in range(5):                                                                 # ghirlanda legata attorno al cerchio
            t0 = k * 2 * math.pi / 5; p = cc + (Dc / 2) * (math.cos(t0) * eu + math.sin(t0) * np.array([0, 0, 1.0]))
            frasca(p, (math.cos(t0 + 1.6) * eu + math.sin(t0 + 1.6) * np.array([0, 0, 1.0])) * 0.5 + np.array([0, 0, -0.5]), 0.3, SEME + 63 + k, rr.uniform(0.1, 0.6))
    agganci["insegna"] = {"tipo": insegna, "dove": P3(u_ins, 0.5, zq).round(2).tolist()}
    stati["insegna"] = stato_ins

    # ================================================================== panche e tavolo fuori (dal lato opposto all'insegna)
    def panca(c, eu, Lp, seme):
        c = np.asarray(c, float); en = np.cross(np.array([0, 0, 1.0]), eu); h = R.misura("panca_alta")
        G.asse(L, "legno_tavola", c - eu * Lp / 2 + np.array([0, 0, h - 0.03]), c + eu * Lp / 2 + np.array([0, 0, h - 0.03]), 0.3, 0.06, (0, 0, 1), seme, smusso=0.01)
        for su in (-1, 1):
            for sv in (-1, 1):
                top = c + eu * su * (Lp / 2 - 0.15) + en * sv * 0.08 + np.array([0, 0, h - 0.06])
                G.verga(L, "legno", np.array([top, top + eu * su * 0.08 + en * sv * 0.08 - np.array([0, 0, h - 0.06])]), 0.022, seme + 3 + su * 2 + sv, rastrema=0.15, k=6)
    def tavolo(c, eu, seme):
        r = np.random.default_rng(seme); c = np.asarray(c, float); en = np.cross(np.array([0, 0, 1.0]), eu)
        Lt, Wt, Ht = R.misura("tavolo_lungo"), 0.7, R.misura("tavolo_alto")
        for k in range(3):
            o = en * ((k - 1) * Wt / 3)
            G.asse(L, "legno_tavola", c + o - eu * Lt / 2 + np.array([0, 0, Ht - 0.025]), c + o + eu * Lt / 2 + np.array([0, 0, Ht - 0.025]), Wt / 3 - 0.006, 0.05, (0, 0, 1), seme + k, smusso=0.006, storta=0.004)
        for su in (-1, 1):                                                                 # cavalletti a X
            cc = c + eu * su * (Lt / 2 - 0.3)
            for sv in (-1, 1):
                G.asse(L, "legno", cc + en * sv * 0.32, cc - en * sv * 0.32 + np.array([0, 0, Ht - 0.06]), 0.07, 0.05, eu, seme + 10 + su * 2 + sv)
            G.asse(L, "legno", cc - en * 0.3 + np.array([0, 0, Ht - 0.08]), cc + en * 0.3 + np.array([0, 0, Ht - 0.08]), 0.08, 0.05, (0, 0, 1), seme + 16 + su)
        for k in range(int(r.integers(2, 5))):                                             # boccali e una brocca sul tavolo
            p = c + eu * r.uniform(-Lt / 2 + 0.2, Lt / 2 - 0.2) + en * r.uniform(-0.2, 0.2) + np.array([0, 0, Ht])
            if k == 0:
                G.tornio(L, "ceramica", [(0.0, 0.0), (0.06, 0.0), (0.085, 0.08), (0.08, 0.16), (0.045, 0.22), (0.05, 0.26), (0.042, 0.26), (0.036, 0.2), (0.0, 0.2)], tuple(p), k=20)
            else:
                G.tornio(L, "smalto" if r.random() < 0.4 else "ceramica", [(0.0, 0.0), (0.04, 0.0), (0.045, 0.1), (0.04, 0.1), (0.036, 0.01), (0.0, 0.01)], tuple(p), k=16)
    if "panche_e_tavolo_fuori" in parti:
        ct = P3(-lato * 2.0, 1.05, 0.0); eu = np.r_[td, 0]
        tavolo(ct, eu, SEME + 100); panca(ct + np.r_[nd, 0] * 0.62, eu, R.misura("tavolo_lungo"), SEME + 120); panca(P3(-lato * 2.0, 0.28, 0.0), eu, R.misura("tavolo_lungo") * 0.9, SEME + 130)
        stati["panche_e_tavolo_fuori"] = "costruito"

    # ================================================================== stallaggio sotto la tettoia della casa: mangiatoia e rastrelliera
    def mangiatoia(x_muro, y0, y1, verso, seme):
        """Lungo un muro a x = x_muro, dalla y0 alla y1, la bestia sta dal lato «verso» (+1 = x crescente)."""
        h = R.misura("mangiatoia_alta"); d = 0.5; xa = x_muro + verso * 0.05; xb = x_muro + verso * (0.05 + d)
        for y in np.linspace(y0 + 0.1, y1 - 0.1, max(2, int((y1 - y0) / 1.2) + 1)):
            for x in (xa + verso * 0.05, xb - verso * 0.05):
                G.asse(L, "legno", (x, y, 0), (x, y, h - 0.02), 0.09, 0.09, (1, 0, 0), seme + int(y * 10) + int(x * 3))
        G.asse(L, "legno_tavola", (xb, y0, h - 0.2), (xb, y1, h - 0.2), 0.36, 0.04, (verso, 0, 0), seme + 40)      # sponda davanti
        G.asse(L, "legno_tavola", ((xa + xb) / 2, y0, h - 0.38), ((xa + xb) / 2, y1, h - 0.38), d, 0.04, (0, 0, 1), seme + 41)   # fondo
        G.asse(L, "legno_tavola", (xa, y0, h - 0.25), (xa, y1, h - 0.25), 0.26, 0.04, (verso, 0, 0), seme + 42)
        r = np.random.default_rng(seme)
        for k in range(int((y1 - y0) / 0.25)):                                             # fieno nella mangiatoia e nella rastrelliera
            G.sasso(L, "fieno", ((xa + xb) / 2 + r.normal(0, 0.06), y0 + 0.15 + k * 0.25 + r.normal(0, 0.05), h - 0.3), (0.32, 0.3, 0.16), seme + 50 + k, sud=2)
        zr0, zr1 = h + 0.25, h + 1.05                                                       # rastrelliera inclinata coi pioli
        G.asse(L, "legno", (x_muro + verso * 0.06, y0, zr0), (x_muro + verso * 0.06, y1, zr0), 0.08, 0.08, (1, 0, 0), seme + 60)
        G.asse(L, "legno", (x_muro + verso * 0.5, y0, zr1), (x_muro + verso * 0.5, y1, zr1), 0.08, 0.08, (1, 0, 0), seme + 61)
        for k in range(int((y1 - y0) / 0.12)):
            y = y0 + 0.06 + k * 0.12
            G.verga(L, "legno", np.array([(x_muro + verso * 0.06, y, zr0), (x_muro + verso * 0.5, y, zr1)]), 0.014, seme + 70 + k, rastrema=0.0, k=5)
        for k in range(int((y1 - y0) / 0.3)):
            G.sasso(L, "fieno", (x_muro + verso * 0.2, y0 + 0.2 + k * 0.3 + r.normal(0, 0.04), zr0 + 0.35), (0.3, 0.32, 0.5), seme + 80 + k, sud=2)
        for k in range(2):                                                                  # anelli al muro
            G.tornio(L, "ferro_rugginoso", [(0.05, -0.007), (0.056, 0.0), (0.05, 0.007), (0.044, 0.0), (0.05, -0.007)], (x_muro + verso * 0.03, y0 + (k + 1) * (y1 - y0) / 3, 1.25), k=12)
    if "stallaggio_per_i_cavalli" in parti:
        pali = [o for o in oc if "tettoia" in o.name and "palo" in o.name]
        if pali:
            lo_t, hi_t = E.ingombro(pali + [o for o in oc if "tettoia" in o.name and o.type == "MESH"])
            mangiatoia(Lc / 2, max(lo_t[1], -Wc / 2) + 0.2, min(hi_t[1], Wc / 2) - 0.2, 1.0, SEME + 140)
            stati["stallaggio_per_i_cavalli"] = "costruito (tettoia sul timpano est, mangiatoia, rastrelliera, anelli)"
            agganci["stallaggio"] = {"x": [round(float(Lc / 2), 2), round(float(hi_t[0]), 2)], "y": [round(float(lo_t[1]), 2), round(float(hi_t[1]), 2)]}
        else:
            stati["stallaggio_per_i_cavalli"] = "non costruito (la casa non ha fatto la tettoia laterale)"

    # ================================================================== cantina: botola inclinata contro il fronte, botti
    def botola(u, seme):
        wB, lB = R.misura("botola_cantina_larga"), R.misura("botola_cantina_lunga"); hB = 0.55
        a0 = P3(u - wB / 2 - 0.12, 0.0, 0.0); eu = np.r_[td, 0]; en = np.r_[nd, 0]
        for s in (-1, 1):                                                                   # cordoli di pietra ai lati
            c = P3(u + s * (wB / 2 + 0.08), lB / 2 + 0.02, 0.15)
            aggiungi(E.blocco_pietra(f"botola_cordolo{s}", c, 0.16, lB + 0.04, 0.3, PI, seme + s, ruota_z=math.atan2(nd[1], nd[0]) - math.pi / 2))
        ang = math.atan2(hB, lB)
        for k, s in enumerate((-1, 1)):                                                     # due ante di tavole inclinate
            for j in range(int(wB / 2 / 0.16)):
                uu = u + s * (0.08 + j * 0.16) - (0 if s > 0 else 0)
                G.asse(L, "legno_tavola", P3(uu, lB + 0.02, 0.06), P3(uu, 0.02, hB), 0.15, 0.035, np.r_[nd * math.sin(ang), math.cos(ang)], seme + 10 + 10 * k + j, smusso=0.004)
            for t in (0.2, 0.8):
                G.asse(L, "legno", P3(u + s * 0.06, lB * (1 - t) + 0.02, 0.06 + (hB - 0.06) * t + 0.04), P3(u + s * (wB / 2 - 0.02), lB * (1 - t) + 0.02, 0.06 + (hB - 0.06) * t + 0.04), 0.08, 0.025, np.r_[nd * math.sin(ang), math.cos(ang)], seme + 40 + k * 2 + int(t * 5))
            G.estrudi(L, "ferro", np.array([P3(u + s * 0.3, lB * 0.45, 0.06 + (hB - 0.06) * 0.55 + 0.07), P3(u + s * 0.3, lB * 0.45, 0.06 + (hB - 0.06) * 0.55 + 0.11)]), G.tondo(0.04, 10), su=np.r_[td, 0])
    if "cantina_con_botti" in parti:
        botola(-lato * (Lc / 2 - 1.2) if abs(pd @ td) < Lc / 2 - 2.5 else -lato * 0.0, SEME + 160)
        stati["cantina_con_botti"] = "costruito (botola e botti)"

    # ================================================================== addosso: lanterna, botti appoggiate
    def importa_extra(nome, script, pos, rz, alza=0.0):
        try:
            aspetta(extra[nome], script, os.path.join(PARTI, nome))
            ob = E.importa(os.path.join(PARTI, nome, os.path.splitext(script)[0] + ".blend"), ("",), ("suolo", "terreno", "pavimento", "impronta", "Point", "Sun", "muro"),
                           sposta=(float(pos[0]), float(pos[1]), float(alza)), ruota_z=rz, prefisso=nome + "_")
            aggiungi(ob); return ob
        except Exception as e:
            avvisi.append(f"{nome}: {str(e)[:160]}"); return None
    rot_fronte = math.atan2(nd[1], nd[0]) + math.pi / 2
    for k, (n, s) in enumerate(botti):
        if n.startswith("cantina"): pos = P3(-lato * (Lc / 2 - 2.6) + (k * 1.1), 0.9, 0)
        else: pos = P3(lato * (2.3 + 0.7 * k), 0.45, 0)
        importa_extra(n, "botte.py", pos, rot_fronte + (0.0 if k % 2 else 0.4))
    if "botti_vuote_appoggiate" in addosso: stati["botti_vuote_appoggiate"] = "costruito"
    if "lanterna_sulla_porta" in addosso:
        ob = importa_extra("lume", "lume.py", P3(-lato * 0.75, 0.02, 0), rot_fronte, alza=2.05)
        stati["lanterna_sulla_porta"] = "costruito (lanterna di corno al muro)" if ob else "non costruito"
    for a in ("edera", "legna_al_muro"):
        if a in addosso: stati[a] = "costruito (dalla casa)"

    # ================================================================== attorno
    stato_att = "costruito"
    try:
        if attorno == "cavallo_legato":
            import animale
            ob = animale.costruisci("cavallo", tuple(P3(-lato * 1.7, 1.2, 0.0)), math.degrees(math.atan2(td[1], td[0])) * (1 if lato < 0 else -1) + (180 if lato > 0 else 0), SEME + 200)
            aggiungi(ob)
            G.verga(L, "corda", np.array([P3(-lato * 1.2, 0.04, 1.25), P3(-lato * 1.45, 0.6, 1.0), P3(-lato * 0.9 * 0 - lato * 1.0, 1.1, 1.3)]), 0.009, SEME + 201, rastrema=0.0)
        elif attorno == "carro_fermo": importa_extra("carro", "carro.py", P3(-lato * (Lc / 2 + 1.5), 3.0, 0), rot_fronte + 0.25)
        elif attorno == "pozzo_o_abbeveratoio": importa_extra("pozzo", "pozzo.py", P3(-lato * 3.5, 4.5, 0), rot_fronte)
        elif attorno == "piazzetta_lastricata":
            c0 = P3(-6.0, 0.0, 0); c1 = P3(6.0, 4.0, 0)
            aggiungi(E.suolo("piazzetta", min(c0[0], c1[0]), max(c0[0], c1[0]), min(c0[1], c1[1]), max(c0[1], c1[1]), "lastricato", SEME + 210))
        else: stato_att = "costruito"
    except Exception as e:
        stato_att = f"non costruito ({str(e)[:80]})"; avvisi.append("attorno: " + str(e)[:200])

    # ================================================================== suolo
    m = 6.0; bx = (min(lo_c[0], -Lc / 2) - m, max(hi_c[0], Lc / 2) + m, min(lo_c[1], -Wc / 2) - m, max(hi_c[1], Wc / 2) + m * 0.6)
    buchi = [(-Lc / 2 + 0.05, Lc / 2 - 0.05, -Wc / 2 + 0.05, Wc / 2 - 0.05)]
    if attorno == "piazzetta_lastricata":
        c0 = P3(-6.0, 0.0, 0); c1 = P3(6.0, 4.0, 0); buchi.append((min(c0[0], c1[0]) + 0.2, max(c0[0], c1[0]) - 0.2, min(c0[1], c1[1]) + 0.2, max(c0[1], c1[1]) - 0.2))
    aggiungi(E.suolo("suolo", bx[0], bx[1], bx[2], bx[3], "erba", SEME + 700, buchi=buchi))
    nuovi = L.costruisci("taverna"); aggiungi(nuovi)
    for o in nuovi:
        bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()

    # ================================================================== salvataggio e registro
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "taverna.blend"))
    mesh = [o for o in bpy.context.scene.objects if o.type == "MESH" and not o.name.startswith(("suolo", "piazzetta", "acqua"))]
    lo_, hi_ = E.ingombro(mesh)
    gr = REG["variabili"]["gruppi"]
    def voce(nome, valore, st=None):
        if st is None: st = "non si applica" if valore in (None, [], "non_si_applica") else "costruito"
        return {"variabile": gr[nome], "valore": valore, "stato": st, "valori_non_costruibili": []}
    def st_lista(v):
        if not v: return None
        bad = [p for p in v if not str(stati.get(p, "costruito")).startswith("costruito")]
        return "costruito" if not bad else "; ".join(f"{p}: {stati[p]}" for p in bad)
    R.registro["scelte"].update({"pianta": pianta, "piani": piani, "insegna": insegna, "figura": fig, "parti": parti, "addosso": addosso, "attorno": attorno,
                                 "muro": muro_s, "copertura": copertura})
    R.registro["variabili"] = {"pianta": voce("pianta", pianta), "piani": voce("piani", piani), "insegna": voce("insegna", insegna, stato_ins),
                               "figura": voce("figura", fig), "parti": voce("parti", parti or ["niente"], st_lista(parti) or "costruito"),
                               "addosso": voce("addosso", addosso or ["niente"], st_lista(addosso) or "costruito"),
                               "attorno": voce("attorno", attorno, stato_att), "muro": voce("muro", muro_s), "manto": voce("manto", copertura)}
    q = lambda v: (", ".join(v) if isinstance(v, list) else str(v)).replace("_", " ") if v else ""
    righe = [f"{hi_[0] - lo_[0]:.1f} × {hi_[1] - lo_[1]:.1f} m, alto {hi_[2]:.1f} m",
             " · ".join(x for x in (q(pianta), q(piani)) if x),
             " · ".join(x for x in (q(insegna), (q(fig) if fig else "")) if x),
             " · ".join(x for x in (q(parti), q(addosso)) if x) or "niente fuori",
             " · ".join(x for x in (q(muro_s), q(copertura), q(attorno)) if x)]
    json.dump({"seme": SEME, "regole": R.registro, "avvisi": avvisi, "stati": stati, "righe_pezzo": righe, "agganci": agganci,
               "ingombro_m": [round(float(hi_[0] - lo_[0]), 2), round(float(hi_[1] - lo_[1]), 2), round(float(hi_[2]), 2)],
               "origine": "centro della casa a terra, strada verso y negativo"},
              open(os.path.join(OUT, "taverna.json"), "w"), indent=1, ensure_ascii=False, default=float)
    print("TAVERNA OK", pianta, piani, insegna, fig, parti, addosso, attorno, muro_s, copertura, *avvisi)
