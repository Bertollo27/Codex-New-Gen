# Forma della composizione GIOCATTOLI (O2 oggetti · giocattoli dei bambini) lasciati a terra.
# Struttura minima: un suolo (terra battuta della strada, pavimento di assi, piede del muro, erba) e uno o più giocattoli.
# Tutto il resto viene dalla scheda delle variabili (ricerca-reale/schede-variabili/giocattoli.json, mappata in
# regole/giocattoli.json): tipo, conservazione, posizione, quanti, finitura, legno, stoffa, segni a terra.
# Riferimenti dal vero (canonici): Bruegel, «Giochi di bambini» (1560): trottole con la frusta, birilli, cerchio e
# bastone, cavalluccio su bastone, girandole, aliossi; trottole e birilli torniti in bosso, faggio e acero dagli scavi
# urbani (Londra, Norimberga, Lubecca); biglie di terracotta da 1,5-2,5 cm, a volte invetriate; bambole di stracci legate
# al collo e ai polsi. Danni dal caso reale degli oggetti d'uso: la vernice va via sulle parti che sporgono e battono
# (pancia dei birilli, spigoli, orlo della trottola), la punta di ferro si consuma, il legno si scheggia, la stoffa si
# scolorisce e si rammenda con toppe di altro colore.
# Ogni giocattolo è costruito in coordinate proprie e posato a terra misurando i suoi vertici sul suolo vero (a_terra):
# si uniscono al suolo solo le parti che lo toccano. Asse Z in alto, davanti -Y. Destra del modello = -X.
import bpy, bmesh, math, json, os
import numpy as np
from legno import *
import legno
from regole import CARTELLA_REGOLE

_DF = os.path.dirname(__file__)
exec(open(os.path.join(_DF, "attrezzi_geo.py"), encoding="utf-8").read())

def _matd(nome): return json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", nome + ".json"), encoding="utf-8"))
def _mat(nome): return {k: lin(v) for k, v in _matd(nome)["colori"].items()}
TIN = _mat("tinte-contenuti_e_segni")
TER = [lin(t) for t in _matd("terra-battuta-bruna")["tinte"]]

TIPO = R.scheda("tipo") or "trottola_con_frusta"; CONSV = R.scheda("conservazione") or "usato"; POS = R.scheda("posizione") or "a_terra_in_strada"
QUANTI = R.scheda("quanti") or "un_solo_giocattolo"; FIN = R.scheda("finitura") or "naturale"; LEGNO_G = R.scheda("legno") or "faggio"
STOFFA = R.scheda("stoffa") or "lana_grezza"; SEGNI = R.scheda("segni_a_terra") or "niente"
_var = R.registro.get("variabili", {})
def non_si_applica(g, perche):
    if g in _var: _var[g]["stato"] = f"non si applica: {perche}"
def nota(g, testo):
    if g in _var: _var[g]["nota"] = testo
def mescola(c, mask, col, forza=1.0):
    m = np.broadcast_to(np.clip(np.asarray(mask, float), 0, 1) * forza, (len(c),))[:, None]; col = np.asarray(col, float)
    return c * (1 - m) + (col[None, :] if col.ndim == 1 else col) * m
def L_(c): return lin(np.array(c, float))
def scatola(x0, x1, y0, y1, z0, z1): return prisma([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1)
def unisci_bm(lista):
    tot = bmesh.new(); me = bpy.data.meshes.new("tmp_unione")
    for b in lista: b.to_mesh(me); b.free(); tot.from_mesh(me)
    bpy.data.meshes.remove(me); return tot
def Rz(a): c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])
def Rx(a): c, s = math.cos(a), math.sin(a); return np.array([[1.0, 0, 0], [0, c, -s], [0, s, c]])
def Ry(a): c, s = math.cos(a), math.sin(a); return np.array([[c, 0, s], [0, 1.0, 0], [-s, 0, c]])

RR = R.caso("giocattoli"); LUS = float(R.lusso if R.lusso is not None else 0.2)
CONS = {"nuovo": 0.0, "usato": 0.45, "consunto": 0.9}[CONSV]
TERRA = POS in ("a_terra_in_strada", "contro_il_muro", "sull_erba")

# ---------------------------------------------------------------- coerenze
if not TERRA or POS == "sull_erba":
    if SEGNI != "niente": non_si_applica("segni_a_terra", "cerchio e impronte si vedono solo sulla terra battuta"); SEGNI = "niente"
CON_LEGNO = ("trottola_con_frusta", "birilli_e_palla", "cavalluccio_su_bastone", "cerchio_e_bastone", "girandola")
CON_STOFFA = ("bambola_di_stracci", "cavalluccio_su_bastone")

# ---------------------------------------------------------------- colori
LEGNI = {"faggio": L_((0.72, 0.55, 0.38)), "bosso": L_((0.84, 0.7, 0.44)), "noce": L_((0.45, 0.31, 0.2)), "pioppo": L_((0.82, 0.74, 0.6))}
STOFFE = {"lana_grezza": [L_((0.78, 0.72, 0.6)), L_((0.55, 0.45, 0.35))], "lino_scolorito": [L_((0.8, 0.77, 0.68)), L_((0.5, 0.55, 0.62))],
          "stracci_misti": [L_((0.55, 0.25, 0.18)), L_((0.4, 0.45, 0.55)), L_((0.72, 0.6, 0.32)), L_((0.78, 0.74, 0.64))]}
ROSSO = L_((0.62, 0.13, 0.08)); VERDE = L_((0.16, 0.36, 0.17)); GIALLO = L_((0.82, 0.64, 0.2)); BLU = L_((0.18, 0.28, 0.52)); FERRO = L_((0.28, 0.27, 0.26))
WOOD = LEGNI[LEGNO_G]

def legno_tornito(P, N, c, base, asse=2, rmax=1.0, fin=None, sem=0, cons=None):
    """Legno tornito: anelli del tornio (righe fini lungo l'asse), venatura stirata, vernice a fasce che si consuma
    dove il pezzo sporge e batte (raggio massimo e teste), sporco di terra in basso."""
    cons = CONS if cons is None else cons; fin = FIN if fin is None else fin
    a = P[:, asse]; rr = np.hypot(*[P[:, i] for i in range(3) if i != asse])
    st = [1, 1, 1]; st[asse] = 0.15
    c = np.broadcast_to(base, c.shape).copy() * (0.88 + 0.14 * legno.celle(P * st, 0.004, sem + 1))[:, None]
    c = c * (0.94 + 0.06 * np.abs(np.sin(a * 2400 + 3 * legno.celle(P, 0.01, sem + 2))))[:, None]
    if fin != "naturale":
        if fin == "dipinta_rosso_e_verde": banda = np.where(np.floor(a / 0.035) % 2 == 0, 0, 1); col = np.where(banda[:, None] == 0, ROSSO[None], VERDE[None])
        else:
            k = (np.floor(a / 0.012) % 3).astype(int); col = np.stack([ROSSO, GIALLO, BLU])[k]
        consumo = smooth(0.78, 0.95, rr / max(rmax, 1e-6)) * (0.3 + 0.9 * cons) + cons * 0.4 * smooth(0.45, 0.75, legno.celle(P, 0.006, sem + 3))
        c = mescola(c, 1 - np.clip(consumo, 0, 1), col * (0.9 + 0.1 * legno.celle(P, 0.01, sem + 4))[:, None], 0.92)
    c = mescola(c, smooth(0.8, 1.0, rr / max(rmax, 1e-6)) * cons, c * 0.62, 0.5)
    return c

# ---------------------------------------------------------------- suolo
GX0, GX1, GY0, GY1 = -0.75, 0.75, -0.6, 0.6
YW = 0.45 if POS == "contro_il_muro" else None
if YW is not None: GY1 = YW + 0.03
SEGNI_GEO = []          # (tipo, dati) incavi nel suolo: cerchio tracciato, impronte
def quota(X, Y):
    if not TERRA: return np.zeros_like(X)
    P = np.c_[X.ravel(), Y.ravel(), X.ravel() * 0]
    z = 0.007 * legno.celle(P, 0.7, 4301).reshape(X.shape) + 0.002 * legno.celle(P, 0.09, 4303).reshape(X.shape)
    for t, d in SEGNI_GEO:
        if t == "cerchio":
            cx, cy, r = d; dd = np.abs(np.hypot(X - cx, Y - cy) - r); z -= 0.0025 * smooth(0.006, 0.001, dd)
        elif t == "piede":
            cx, cy, a, l, w = d; u = (X - cx) * math.cos(a) + (Y - cy) * math.sin(a); v = -(X - cx) * math.sin(a) + (Y - cy) * math.cos(a)
            sag = np.hypot(u / (l / 2), v / (w / 2 * (1 - 0.35 * smooth(0.0, l / 2, -u)))); z -= 0.004 * smooth(1.0, 0.75, sag)
            for k in range(5):           # dita del piede nudo
                tx = l / 2 + 0.008; ty = (k - 2) * w * 0.2
                z -= 0.0025 * smooth(0.008, 0.004, np.hypot(u - tx + abs(k - 2) * 0.006, v - ty))
    return z
def zq(x, y): return float(quota(np.array([[x]]), np.array([[y]]))[0, 0])
def colore_terra(P, N, c):
    X, Y = P[:, 0], P[:, 1]
    c = np.repeat(TER[0][None], len(P), 0) * (0.9 + 0.12 * legno.celle(P, 0.3, 4311)[:, None]) * (0.94 + 0.08 * legno.celle(P, 0.006, 4312))[:, None]
    c = mescola(c, smooth(0.35, 0.7, legno.celle(P, 0.05, 4313)), TER[min(2, len(TER) - 1)], 0.25)
    if POS == "sull_erba": c = mescola(c, 0.75 + 0.25 * legno.celle(P, 0.1, 4314), TIN["erba"] * 0.6, 0.8)
    if POS == "a_terra_in_strada":     # strada: la terra è più scura e compatta nel mezzo dove passano le ruote e i piedi
        c = mescola(c, smooth(0.25, 0.0, np.abs(Y + 0.05 * legno.celle(P, 0.2, 4315) - GY0 * 0.4)), TER[0] * 0.78, 0.35)
    for t, d in SEGNI_GEO:
        if t == "cerchio":
            cx, cy, r = d; c = mescola(c, smooth(0.006, 0.001, np.abs(np.hypot(X - cx, Y - cy) - r)), TER[0] * 0.6, 0.6)
        elif t == "piede":
            cx, cy, a, l, w = d; c = mescola(c, smooth(0.1, 0.0, np.hypot(X - cx, Y - cy)), TER[0] * 0.75, 0.35)
    return c
SUOLO = []; ORME = []
def suolo():
    if TERRA:
        passo = 0.004
        xs = np.arange(GX0, GX1 + 1e-6, passo); ys = np.arange(GY0, GY1 + 1e-6, passo)
        X, Y = np.meshgrid(xs, ys, indexing="ij"); Z = quota(X, Y)
        bm = griglia(np.stack([X, Y, Z], -1))
        for f in bm.faces:
            if f.normal[2] < 0: f.normal_flip()
        pezzo("terreno", bm, None, 2, smusso=0.0, spigoli=0.0, materia="terra", colore=TER[0], foglio=0.012, extra=colore_terra, posa=lambda P: P - np.array([0, 0, 0.012]))
        SUOLO.append("terreno")
    else:
        x = GX0; k = 0
        while x < GX1 - 0.02:
            w = min(RR.uniform(0.18, 0.28), GX1 - x)
            pezzo(f"asse_pavimento_{k + 1}", scatola(x + 0.0015, x + w - 0.0015, GY0, GY1, -0.03, 0.0), 0.003, 1, smusso=0.003, spigoli=0.0016,
                  extra=lambda P, N, c: mescola(c, smooth(0.3, 0.7, legno.celle(P * [1, 0.25, 1], 0.012, 931)), COL["sporco"], 0.12 + 0.15 * CONS))
            SUOLO.append((f"asse_pavimento_{k + 1}", x, x + w))
            if k: unisci(f"asse_pavimento_{k + 1}", f"asse_pavimento_{k}")
            x += w; k += 1

def suolo_sotto(x0, x1):
    if TERRA: return ["terreno"]
    m = 0.008 if x1 - x0 > 0.03 else 0.0                               # un appoggio stretto prende l'asse su cui sta
    return [n for n, a, b in SUOLO if b > x0 + m and a < x1 - m] or [n for n, a, b in SUOLO if b > x0 and a < x1]

def vertici(bm, kw):
    V = np.array([v.co[:] for v in bm.verts])
    return kw["pre"](V) if kw.get("pre") else V

def a_terra(parti, Rm, cx, cy, affonda=None, tocca=0.0025):
    """Posa un gruppo di parti (nome, bm, kw) in coordinate proprie: le ruota con Rm, le porta in (cx, cy) e le
    abbassa finché il punto più basso, misurato sul suolo vero sotto ogni vertice, affonda di 'affonda'. Unisce al
    suolo le parti che arrivano entro 'tocca'."""
    if affonda is None: affonda = 0.0009 if TERRA else 0.0022       # sulle assi smussate si affonda un po' di più
    if not TERRA: tocca = 0.004
    tutti = []
    for nome, bm, kw in parti:
        V = vertici(bm, kw) @ Rm.T; tutti.append(V)
    A = np.concatenate(tutti)
    # tutto il giocattolo dentro il suolo della scena (e davanti al muro)
    ym = (YW - 0.004) if YW is not None else GY1 - 0.02
    cx = float(np.clip(cx, GX0 + 0.02 - A[:, 0].min(), GX1 - 0.02 - A[:, 0].max())); cy = float(np.clip(cy, GY0 + 0.02 - A[:, 1].min(), ym - A[:, 1].max() + (0.0012 if YW is not None and A[:, 1].max() + cy > YW - 0.002 else 0.0)))
    off = np.array([cx, cy, 0.0])
    g = quota(A[:, 0:1] + cx, A[:, 1:2] + cy)[:, 0]
    dz = -np.min(A[:, 2] - g) - affonda
    t = off + np.array([0, 0, dz])
    ORME.append((A[::max(1, len(A) // 400)] + t)[:, :2])
    for (nome, bm, kw), V in zip(parti, tutti):
        vz = V[:, 2] + dz - quota(V[:, 0:1] + cx, V[:, 1:2] + cy)[:, 0]
        tv = vz < tocca                                                 # solo le assi sotto i vertici che toccano davvero
        x0, x1 = ((V[tv, 0] + cx).min(), (V[tv, 0] + cx).max()) if tv.any() else (0.0, 0.0)
        pre = kw.pop("pre", None); a_suolo = kw.pop("terra", True)
        pezzo(nome, bm, kw.pop("vox", None), 2, posa=(lambda P, pre=pre: ((pre(P) if pre else P) @ Rm.T) + t), **kw)
        if vz.min() < tocca and a_suolo: unisci(nome, *suolo_sotto(x0, x1))
    return t

def KW(colore, materia="oggetto", extra=None, vox=None, foglio=None, smusso=0.0, spigoli=0.0, incidi=None, locale=None, pre=None, terra=True):
    """terra=False: fili e punti cuciti, che stanno sul loro pezzo e non si uniscono al suolo anche se lo sfiorano."""
    return {"colore": colore, "materia": materia, "extra": extra, "vox": vox, "foglio": foglio, "smusso": smusso, "spigoli": spigoli, "incidi": incidi, "locale": locale, "pre": pre, "terra": terra}
def dentro(x, y, m=0.12):
    """Tiene un punto dentro il suolo della scena (e davanti al muro)."""
    return float(np.clip(x, GX0 + m, GX1 - m)), float(np.clip(y, GY0 + m, (YW - 0.05) if YW is not None else GY1 - m))

# ---------------------------------------------------------------- giocattoli (coordinate proprie, z in alto)
def trottola(nome, rg):
    """Trottola tornita con la punta di ferro e tre gole per avvolgere la corda; la frusta: bastoncello e corda."""
    rm = rg.uniform(0.026, 0.036); hm = rm * rg.uniform(1.25, 1.6); zp = 0.012
    prof = [(zp - 0.002, 0.003), (zp, 0.005)]
    for z in np.linspace(zp + 0.002, zp + hm * 0.72, 24):
        t = (z - zp) / (hm * 0.72); r = 0.005 + (rm - 0.005) * t ** 0.75
        for zg in (0.45, 0.58, 0.71):
            r -= 0.0012 * smooth(0.025, 0.0, abs(t - zg))
        prof.append((z, r))
    ztop = zp + hm
    for z in np.linspace(zp + hm * 0.74, ztop, 10):
        t = (z - zp - hm * 0.72) / (hm * 0.28); prof.append((z, rm * (1 - 0.25 * t) * math.sqrt(max(0.0, 1 - t ** 2.2)) + 0.007 * t))
    prof.append((ztop + 0.006, 0.0055)); prof.append((ztop + 0.009, 0.0))
    ammacca = (lambda P, N: (P.__setitem__((slice(None), 0), P[:, 0] * (1 - 0.04 * CONS * smooth(0.6, 0.95, legno.celle(P, 0.006, 17)))), P)[1])
    corpo = (f"{nome}_corpo", girato(prof, 48), KW(WOOD, extra=lambda P, N, c: legno_tornito(P, N, c, WOOD, 2, rm, sem=21), vox=0.0011, locale=ammacca))
    punta = (f"{nome}_punta", girato([(0.0, 0.0006), (0.003, 0.0018), (zp - 0.001, 0.0028), (zp + 0.001, 0.0034), (zp + 0.004, 0.0)], 20),
             KW(FERRO, "metallo", extra=lambda P, N, c: mescola(c, smooth(0.004, 0.0, P[:, 2]) * (0.4 + CONS), L_((0.55, 0.53, 0.5)), 0.6)))
    parti = [corpo, punta]
    # coricata: la linea dalla punta all'orlo appoggia sul suolo
    a = math.atan2(zp + hm * 0.72, rm) ; Rm = Rz(rg.uniform(0, 6.28)) @ Ry(-(math.pi / 2 - a))
    return parti, Rm, [(f"{nome}_punta", f"{nome}_corpo")], rm * 2.4

def frusta(nome, rg, base_xy, ang):
    """Frusta da trottola stesa a terra: bastoncello di nocciolo con la corteccia e corda di canapa che fa le sue curve."""
    l = rg.uniform(0.3, 0.42); d = np.array([math.cos(ang), math.sin(ang), 0.0])
    x0, y0 = base_xy
    pts = np.array([[x0 + d[0] * l * t, y0 + d[1] * l * t, 0.0] for t in np.linspace(0, 1, 30)])
    pts[:, 2] = quota(pts[:, 0:1], pts[:, 1:2])[:, 0] + 0.0065
    r = 0.0072 - 0.0025 * np.linspace(0, 1, 30)
    pezzo(f"{nome}_bastone", tubo(pts, r, 12), 0.0012, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=L_((0.42, 0.33, 0.24)),
          extra=lambda P, N, c: mescola(c * (0.85 + 0.2 * legno.celle(P * [1, 1, 3], 0.004, 31))[:, None], smooth(0.75, 0.9, legno.celle(P, 0.01, 32)), L_((0.7, 0.6, 0.45)), 0.6))
    unisci(f"{nome}_bastone", *suolo_sotto(min(pts[:, 0]), max(pts[:, 0])))
    # corda: dalla punta del bastone una curva a caso sul suolo
    p = pts[-1].copy(); dirv = d.copy(); C = [p.copy()]
    for k in range(60):
        dirv = Rz(rg.normal(0, 0.25)) @ dirv; p = p + dirv * 0.008; C.append(p.copy())
    C = np.array(C); C[:, 2] = quota(C[:, 0:1], C[:, 1:2])[:, 0] + 0.0012
    C[0] = pts[-1]; C[1, 2] = (C[0, 2] + C[2, 2]) / 2
    pezzo(f"{nome}_corda", tubo(liscia(C, 0.002), 0.0016, 8), None, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=L_((0.66, 0.56, 0.4)),
          extra=lambda P, N, c: mescola(c, np.abs(np.sin((P[:, 0] + P[:, 1]) * 2200)) > 0.7, c * 0.75, 0.6))
    unisci(f"{nome}_corda", f"{nome}_bastone", *suolo_sotto(min(C[:, 0]), max(C[:, 0])))
    pezzo(f"{nome}_nodo", anello_toro(0.004, 0.0018, centro=tuple(pts[-2]), asse="x", lati=16, giri=8) if abs(d[0]) > 0.7 else anello_toro(0.004, 0.0018, centro=tuple(pts[-2]), asse="y", lati=16, giri=8),
          None, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=L_((0.62, 0.52, 0.38)))
    unisci(f"{nome}_nodo", f"{nome}_bastone")

def bambola(nome, rg):
    """Bambola di stracci, come quelle vere (una palla di stracci avvolta in un panno e legata al collo, il panno che
    avanza ricade sulle spalle; braccia di straccio arrotolato legate ai polsi; gonna di un ritaglio arricciato in vita).
    È tutta stoffa: tela opaca con la trama a fili grossi e le fiammature, grinze che convergono alle legature, orli
    sfilacciati, punti di cucitura a filo; occhi a crocetta e bocca a punti cuciti."""
    H = rg.uniform(0.22, 0.32); cols = STOFFE[STOFFA]; c_g = cols[int(rg.integers(len(cols)))]; c_t = STOFFE["lino_scolorito"][0] if STOFFA != "stracci_misti" else cols[-1]
    if rg.random() < 0.75:                         # la gonna è quasi sempre un ritaglio di un altro panno, che stacca dal viso
        c_g = max(list(cols) + list(STOFFE["stracci_misti"]), key=lambda c: float(np.linalg.norm(np.asarray(c) - np.asarray(c_t))) * rg.uniform(0.7, 1.0))
    if CONS > 0.6: c_g = c_g * 0.85 + L_((0.6, 0.56, 0.5)) * 0.15
    rt = H * 0.13; zc = H - rt; zn = H * 0.75; ph = rg.uniform(0, 6.28)
    c_filo = [L_((0.12, 0.1, 0.09)), L_((0.45, 0.12, 0.08)), L_((0.2, 0.24, 0.4))][int(rg.integers(3))]
    righe = STOFFA == "stracci_misti" and rg.random() < 0.6                    # ritaglio di tela a righe tessute
    c_r = cols[(int(rg.integers(len(cols))) + 1) % len(cols)] * 0.8
    sem0 = int(rg.integers(1, 9999))
    def trama(P, N, c, base, sem, u=None, v=None, strisce=False):
        """Tela di straccio: fili grossi (~6 per cm) che si vedono come fiammature lungo l'ordito e la trama, tono che
        cambia di filo in filo, peluria più chiara sulle parti in rilievo, sporco nelle pieghe e dove si tocca."""
        u = P[:, 0] if u is None else u; v = P[:, 2] if v is None else v
        fo = np.floor(u / 0.0017); ft = np.floor(v / 0.0017)
        h1 = np.sin(fo * 12.9898 + sem) * 43758.5453; h1 = h1 - np.floor(h1)
        h2 = np.sin(ft * 78.233 + sem) * 12543.123; h2 = h2 - np.floor(h2)
        c = np.broadcast_to(base, c.shape).copy() * (0.88 + 0.1 * h1 + 0.06 * h2)[:, None]
        fiamma = smooth(0.82, 0.97, legno.celle(np.c_[u * 0.08, v * 3.0, u * 0], 0.01, sem + 3))    # fili più grossi e chiari
        c = mescola(c, fiamma, np.minimum(c * 1.25 + 0.03, 1), 0.6)
        if strisce: c = mescola(c, (np.floor(v / 0.009) % 3 == 0), c_r * (0.9 + 0.1 * h1[:, None]), 0.85)
        c = mescola(c, smooth(0.2, 0.9, N[:, 2]) * 0.0 + smooth(0.6, 0.85, legno.celle(P, 0.004, sem + 5)), np.minimum(c * 1.12 + 0.04, 1), 0.35)   # peluria
        if CONS > 0.3: c = mescola(c, smooth(0.55, 0.85, legno.celle(P, 0.012, sem + 1)), COL["sporco"], 0.5 * CONS)
        return c
    parti = []
    # testa: palla di stracci sotto il panno; sotto l'equatore il panno si stringe verso il collo con grinze a raggiera
    nA, nT = 72, 30; G = np.zeros((nT, nA, 3)); ng = int(rg.integers(9, 14))
    for i, t in enumerate(np.linspace(0.12, math.pi * 0.86, nT)):             # dal sommo (chiuso dal tappo) verso il collo
        for j, A in enumerate(np.linspace(0, 2 * math.pi, nA, endpoint=False)):
            q = smooth(math.pi * 0.45, math.pi * 0.86, t)
            r_ = rt * (1 + 0.035 * legno.celle(np.array([[math.cos(A), math.sin(A), t * 0.3]]), 0.5, sem0)[0]) * (1 + 0.06 * q * math.sin(A * ng + ph + 2 * math.sin(A * 3)))
            G[i, j] = (r_ * math.sin(t) * math.cos(A), r_ * math.sin(t) * math.sin(A), zc + r_ * math.cos(t))
    G[-1, :, 2] = np.maximum(G[-1, :, 2], zn); G[-1, :, :2] *= (H * 0.035) / (np.linalg.norm(G[-1, :, :2], axis=1, keepdims=True) + 1e-9)
    bm_t = griglia(G, chiudi_u=True)
    cap = bm_t.verts.new((0, 0, zc + rt)); bm_t.verts.ensure_lookup_table()
    for j in range(nA): bm_t.faces.new((cap, bm_t.verts[(j + 1) % nA], bm_t.verts[j]))
    fondo = bm_t.verts.new((0, 0, float(G[-1, :, 2].mean()))); b0 = (nT - 1) * nA; bm_t.verts.ensure_lookup_table()   # chiusa anche al collo, sennò la rifusione la perde
    for j in range(nA): bm_t.faces.new((fondo, bm_t.verts[b0 + j], bm_t.verts[b0 + (j + 1) % nA]))
    bmesh.ops.recalc_face_normals(bm_t, faces=bm_t.faces); bm_t.normal_update()
    def viso(P, N, c):
        A = np.arctan2(P[:, 1], P[:, 0]); return trama(P, N, c, c_t, 45, u=A * rt, v=P[:, 2])
    parti.append((f"{nome}_testa", bm_t, KW(c_t, "tessuto", extra=viso, vox=0.0011)))
    # il panno che avanza sotto la legatura ricade sulle spalle come una mantellina arricciata, orlo sfrangiato
    nA2, nZ2 = 96, 22; M = np.zeros((nZ2, nA2, 3)); zb = H * 0.63; nm = int(rg.integers(11, 16))
    orlo = 1 + 0.06 * np.array([legno.celle(np.array([[math.cos(A) * 3, math.sin(A) * 3, 0]]), 0.4, sem0 + 7)[0] for A in np.linspace(0, 2 * math.pi, nA2, endpoint=False)])
    for i, z in enumerate(np.linspace(zn + 0.002, zb, nZ2)):
        f = max(0.0, (zn - z) / (zn - zb))
        for j, A in enumerate(np.linspace(0, 2 * math.pi, nA2, endpoint=False)):
            r0 = H * 0.034 + (H * 0.075) * f ** 0.7
            r_ = r0 * (1 + (0.18 - 0.08 * f) * math.sin(A * nm + ph * 1.7 + 1.5 * math.sin(A * 2)) * smooth(0.0, 0.25, f))
            M[i, j] = (r_ * math.cos(A), r_ * math.sin(A) * 0.8, zn - (zn - zb) * f * orlo[j])
    parti.append((f"{nome}_mantellina", griglia(M, chiudi_u=True), KW(c_t, "tessuto", foglio=0.0011,
                  extra=lambda P, N, c: mescola(trama(P, N, c, c_t, 51, u=np.arctan2(P[:, 1], P[:, 0]) * H * 0.1), N[:, 2] < -0.5, c_t * 0.55, 0.6))))
    lega_c = (f"{nome}_legatura_collo", anello_toro(H * 0.036, 0.0016, centro=(0, 0, zn), asse="z", lati=40, giri=8), KW(L_((0.55, 0.45, 0.32)), "tessuto"))
    nodo = bmesh.new(); bmesh.ops.create_icosphere(nodo, subdivisions=2, radius=0.0034); bmesh.ops.translate(nodo, vec=(0, -H * 0.036 - 0.001, zn), verts=nodo.verts)
    capi_s = [tubo(np.array([[0, -H * 0.037, zn], [s_ * 0.004, -H * 0.04, zn - 0.008], [s_ * 0.006, -H * 0.042, zn - 0.02]]), 0.0011, 6) for s_ in (-1, 1)]
    parti += [lega_c, (f"{nome}_nodo_collo", unisci_bm([nodo] + capi_s), KW(L_((0.55, 0.45, 0.32)), "tessuto"))]
    # busto imbottito (si vede poco, sotto la mantellina)
    parti.append((f"{nome}_busto", girato([(H * 0.48, H * 0.07), (H * 0.6, H * 0.08), (H * 0.7, H * 0.06), (zn - 0.002, H * 0.03), (zn, 0.0)], 40),
                  KW(c_t, "tessuto", extra=lambda P, N, c: trama(P, N, c, c_t, 43), vox=0.0015)))
    # braccia: una striscia di straccio arrotolata (la spirale si vede ai capi), stretta ai polsi da un giro di filo
    la = H * 0.34; ra = H * 0.035; nX, nS = 48, 50; B = np.zeros((nX, nS, 3)); giri = 2.4
    xsb = np.linspace(-la, la, nX); xw = la - 0.012
    for i, x in enumerate(xsb):
        zb_ = H * 0.66 - 0.25 * abs(x) ** 1.3 * 0.9; yb_ = 0.004 * math.sin(x * 30)
        st = 1 - 0.28 * math.exp(-((abs(x) - xw) / 0.004) ** 2) + 0.25 * smooth(xw, la, abs(x))        # strozzato al polso, aperto oltre
        for j, sgm in enumerate(np.linspace(0, 1, nS)):
            th = sgm * giri * 2 * math.pi; r_ = ra * (0.25 + 0.75 * sgm) * st * (1 - 0.12 * abs(x) / la)
            B[i, j] = (x, yb_ + r_ * math.cos(th), zb_ + r_ * math.sin(th))
    parti.append((f"{nome}_braccia", griglia(B), KW(c_t, "tessuto", foglio=0.0009, extra=lambda P, N, c: trama(P, N, c, c_t, 47, u=P[:, 0], v=np.arctan2(P[:, 2] - H * 0.6, P[:, 1]) * ra))))
    for k, sx in enumerate((-1, 1)):
        pw = np.array([sx * xw, 0.004 * math.sin(sx * xw * 30), H * 0.66 - 0.25 * xw ** 1.3 * 0.9])
        parti.append((f"{nome}_polso_{k + 1}", anello_toro(ra * 0.72 * (1 - 0.12 * xw / la) + 0.0008, 0.0010, centro=tuple(pw), asse="x", lati=24, giri=6), KW(c_filo * 1.6, "tessuto")))
        fr = []
        for _ in range(7):                                                      # fili sfilacciati che escono dal capo del rotolo
            a_ = rg.uniform(0, 6.28); r0 = ra * rg.uniform(0.5, 1.0) * 1.2
            p0 = pw + np.array([sx * (la - xw - 0.001), r0 * math.cos(a_), r0 * math.sin(a_)])
            fr.append(tubo(liscia(np.array([p0 - [sx * 0.002, 0, 0], p0 + [sx * 0.004, rg.normal(0, 0.002), rg.normal(0, 0.002)], p0 + [sx * 0.008, rg.normal(0, 0.004), rg.normal(0, 0.004) - 0.002]]), 0.0015), 0.0005, 5))
        parti.append((f"{nome}_frangia_{k + 1}", unisci_bm(fr), KW(c_t * 0.95, "tessuto", terra=False)))
    # gonna: un ritaglio arricciato in vita (pieghe fitte e piccole in alto, larghe in basso), schiacciata dal lato su
    # cui la bambola è coricata; orlo storto con fili sfilacciati e una fila di punti a filo
    nA3, nZ3 = 150, 34; Gg = np.zeros((nZ3, nA3, 3)); zw = H * 0.5; zh = H * 0.03; nf1 = int(rg.integers(20, 28)); nf2 = int(rg.integers(7, 11))
    orlo_g = np.array([legno.celle(np.array([[math.cos(A) * 4, math.sin(A) * 4, 1]]), 0.35, sem0 + 11)[0] for A in np.linspace(0, 2 * math.pi, nA3, endpoint=False)])
    for i, z in enumerate(np.linspace(zw, zh, nZ3)):
        f = (zw - z) / (zw - zh)
        for j, A in enumerate(np.linspace(0, 2 * math.pi, nA3, endpoint=False)):
            r0 = H * 0.072 + H * 0.15 * f ** 0.85
            pieg = (1 - f) ** 2 * 0.07 * math.sin(A * nf1 + ph) + f ** 1.2 * 0.13 * math.sin(A * nf2 + ph * 0.7 + 0.8 * math.sin(A * 3 + ph))
            r_ = r0 * (1 + pieg)
            sch = 1 - 0.4 * f * max(0.0, math.sin(A)) ** 1.5                   # dietro (+Y) va a terra: schiacciata
            Gg[i, j] = (r_ * math.cos(A), r_ * math.sin(A) * sch, z - f * H * 0.03 * orlo_g[j])
    def col_g(P, N, c):
        A = np.arctan2(P[:, 1], P[:, 0]); c = trama(P, N, c, c_g, 41, u=A * H * 0.15, v=P[:, 2], strisce=righe)
        c = mescola(c, N[:, 0] * P[:, 0] + N[:, 1] * P[:, 1] < 0, c * 0.6, 0.6)                 # dentro la gonna, in ombra e più scuro
        return mescola(c, smooth(H * 0.035, H * 0.0, P[:, 2]), c * 0.75 + COL["sporco"] * 0.2, 0.6)     # orlo che ha strusciato
    parti.append((f"{nome}_gonna", griglia(Gg, chiudi_u=True), KW(c_g, "tessuto", foglio=0.0012, extra=col_g)))
    fg = []; punti = []
    for j in range(0, nA3, 2):                                                  # fili dell'orlo
        if rg.random() < 0.55: continue
        p0 = Gg[-1, j]; d = np.r_[p0[:2] / (np.linalg.norm(p0[:2]) + 1e-9), 0]
        fg.append(tubo(np.array([p0 + [0, 0, 0.002], p0 - [0, 0, 0.003] + d * 0.001, p0 - [0, 0, 0.006 + 0.004 * rg.random()] + d * 0.002]), 0.0004, 4))
    for j in range(0, nA3, 3):                                                  # punti a filo sopra l'orlo
        i = nZ3 - 3; p0 = Gg[i, j]; p1 = Gg[i, (j + 1) % nA3]; nn = np.r_[p0[:2] / (np.linalg.norm(p0[:2]) + 1e-9), 0]
        punti.append(tubo(np.array([p0 + nn * 0.0012, (p0 + p1) / 2 + nn * 0.0016, p1 + nn * 0.0012]), 0.00045, 4))
    parti.append((f"{nome}_frange_orlo", unisci_bm(fg), KW(c_g * 0.95, "tessuto", terra=False)))
    parti.append((f"{nome}_punti_orlo", unisci_bm(punti), KW(c_filo, "tessuto", terra=False)))
    parti.append((f"{nome}_cintura", anello_toro(H * 0.075, 0.0018, centro=(0, 0, zw - 0.003), asse="z", lati=48, giri=8), KW(L_((0.6, 0.5, 0.35)), "tessuto")))
    # viso cucito: occhi a crocetta e bocca a punti, col filo (davanti = -Y)
    cuc = []
    def sul_viso(ax, az, sporgi=0.0007):
        d = np.array([math.sin(ax), -math.cos(ax), 0.0]) * math.cos(az) + np.array([0, 0, math.sin(az)])
        return np.array([0, 0, zc]) + d * (rt * 1.0 + sporgi)
    for sx in (-1, 1):
        ce = (sx * 0.36, 0.12); dd = 0.07
        for s1, s2 in ((1, 1), (1, -1)):
            pts = [sul_viso(ce[0] - dd * s1, ce[1] - dd * s2 * 0.9), sul_viso(ce[0], ce[1], 0.0011), sul_viso(ce[0] + dd * s1, ce[1] + dd * s2 * 0.9)]
            cuc.append(tubo(liscia(np.array(pts), 0.001), 0.0006, 5))
    for k in range(4):
        a0 = -0.21 + k * 0.12; pts = [sul_viso(a0, -0.33 - 0.04 * math.cos(a0 * 4)), sul_viso(a0 + 0.04, -0.34 - 0.04 * math.cos(a0 * 4), 0.001), sul_viso(a0 + 0.08, -0.33 - 0.04 * math.cos((a0 + 0.08) * 4))]
        cuc.append(tubo(liscia(np.array(pts), 0.001), 0.0005, 5))
    parti.append((f"{nome}_viso_cucito", unisci_bm(cuc), KW(c_filo, "tessuto", terra=False)))
    # capelli di lana: ciocche dalla scriminatura che scendono ai lati, sopra il panno della testa
    c_cap = [L_((0.5, 0.36, 0.2)), L_((0.78, 0.66, 0.4)), L_((0.25, 0.18, 0.12))][int(rg.integers(3))]
    ciocche = []
    for j in range(34):
        sx = -1 if j % 2 else 1; dy = rg.uniform(-rt * 0.75, rt * 0.85); a0 = rg.uniform(0.03, 0.3)
        pts = []
        for t in np.linspace(0, 1, 14):
            ang = a0 + t * (math.pi / 2 + 0.35); r_ = rt * 1.04 + 0.0018 + 0.004 * t
            pts.append([sx * r_ * math.sin(ang), dy * (1 - 0.25 * t) + 0.003 * math.sin(t * 9 + j), zc + r_ * math.cos(ang) - t * rt * 0.55])
        ciocche.append(tubo(np.array(pts), np.linspace(0.0019, 0.0011, 14), 6))
    parti.append((f"{nome}_capelli", unisci_bm(ciocche), KW(c_cap, "tessuto", extra=lambda P, N, c: c * (0.8 + 0.3 * legno.celle(P, 0.0025, 49))[:, None])))
    if CONS > 0.4:            # toppa di altro straccio sulla gonna, cucita a punti grossi chiari
        c_p = STOFFE["stracci_misti"][int(rg.integers(3))]; j0 = int(rg.integers(0, nA3 - 16)); i0 = int(rg.integers(10, nZ3 - 12))
        T_ = Gg[i0:i0 + 9, j0:j0 + 12].copy(); nn = T_.copy(); nn[..., 2] = 0; nn /= np.linalg.norm(nn, axis=-1, keepdims=True) + 1e-9
        T_ = T_ + nn * 0.0016
        parti.append((f"{nome}_toppa", griglia(T_), KW(c_p, "tessuto", foglio=0.0008, extra=lambda P, N, c: trama(P, N, c, c_p, 61))))
        bordo = np.r_[T_[0, :], T_[1:, -1], T_[-1, -2::-1], T_[-2::-1, 0]]
        bordo = bordo[np.r_[True, np.linalg.norm(np.diff(bordo, axis=0), axis=1) > 1e-6]]
        pp = [tubo(np.array([bordo[k] + 0, (bordo[k] + bordo[k + 1]) / 2 + (bordo[k] - Gg[0, 0] * 0) * 0.0 + np.r_[0, 0, 0.0], bordo[k + 1]]) + nn[0, 0] * 0.0012, 0.00045, 4) for k in range(0, len(bordo) - 1, 2)]
        parti.append((f"{nome}_punti_toppa", unisci_bm(pp), KW(L_((0.85, 0.8, 0.7)), "tessuto", terra=False)))
    unioni = [(f"{nome}_busto", f"{nome}_gonna"), (f"{nome}_testa", f"{nome}_legatura_collo"), (f"{nome}_mantellina", f"{nome}_legatura_collo"),
              (f"{nome}_legatura_collo", f"{nome}_busto"), (f"{nome}_nodo_collo", f"{nome}_legatura_collo"), (f"{nome}_cintura", f"{nome}_gonna"),
              (f"{nome}_braccia", f"{nome}_busto"), (f"{nome}_polso_1", f"{nome}_braccia"), (f"{nome}_polso_2", f"{nome}_braccia"),
              (f"{nome}_frangia_1", f"{nome}_braccia"), (f"{nome}_frangia_2", f"{nome}_braccia"), (f"{nome}_capelli", f"{nome}_testa"),
              (f"{nome}_frange_orlo", f"{nome}_gonna"), (f"{nome}_punti_orlo", f"{nome}_gonna"), (f"{nome}_viso_cucito", f"{nome}_testa")]
    if CONS > 0.4: unioni += [(f"{nome}_toppa", f"{nome}_gonna"), (f"{nome}_punti_toppa", f"{nome}_toppa")]
    # stesa sulla schiena (+Y in basso) o sul fianco
    Rm = Rz(rg.uniform(0, 6.28)) @ (Rx(-math.pi / 2) if rg.random() < 0.85 else Ry(math.pi / 2) @ Rx(-0.2))
    return parti, Rm, unioni, H * 0.6

def birillo_bm(h, r):
    prof = [(0.0, r * 0.62), (0.003, r * 0.7), (h * 0.08, r * 0.82), (h * 0.3, r), (h * 0.48, r * 0.86), (h * 0.66, r * 0.5), (h * 0.74, r * 0.42),
            (h * 0.8, r * 0.52), (h * 0.9, r * 0.6), (h * 0.97, r * 0.42), (h, r * 0.15), (h + 0.001, 0.0)]
    return girato(prof, 40), prof

def birilli(nome, rg, cx, cy):
    """Nove birilli torniti in quadrato a rombo (come nel gioco dei birilli), alcuni già abbattuti, e la palla di
    legno; i caduti stanno coricati sul fianco."""
    h = rg.uniform(0.18, 0.28); r = h * rg.uniform(0.13, 0.16); sp = h * rg.uniform(0.5, 0.62); ang = rg.uniform(0, 6.28)
    cadu = set(rg.choice(9, int(rg.integers(2, 6)), replace=False).tolist()) if CONS > 0.0 or rg.random() < 0.7 else set()
    if CONS > 0.7: nota("tipo", "uno dei birilli è spaccato e manca, ne restano otto")
    manca = int(rg.integers(9)) if CONS > 0.7 else -1
    for k in range(9):
        if k == manca: continue
        i, j = k // 3 - 1, k % 3 - 1
        px, py = (Rz(ang + math.pi / 4) @ np.array([i * sp, j * sp, 0]))[:2] + np.array([cx, cy])
        bm, prof = birillo_bm(h * rg.uniform(0.97, 1.03), r)
        sem = 51 + k
        ex = lambda P, N, c, sem=sem: legno_tornito(P, N, c, WOOD, 2, r, sem=sem)
        sch = (lambda P, N, sem=sem: (P.__setitem__((slice(None), 0), P[:, 0] * (1 - 0.06 * CONS * smooth(0.82, 0.95, legno.celle(P, 0.008, sem)) * (np.hypot(P[:, 0], P[:, 1]) > r * 0.85))), P)[1])
        if k in cadu:
            a2 = rg.uniform(0, 6.28); rm_ = Rz(a2) @ Ry(math.pi / 2 - math.atan2(r * 0.4, h) * 0.3)
            off = rg.normal(0, sp * 0.5, 2)
            a_terra([(f"{nome}_{k + 1}", bm, KW(WOOD, extra=ex, vox=0.0013, locale=sch))], rm_, *dentro(px + off[0], py + off[1]))
        else:
            a_terra([(f"{nome}_{k + 1}", bm, KW(WOOD, extra=ex, vox=0.0013, locale=sch))], Rz(rg.uniform(0, 6.28)), px, py)
    # palla: legno tornito pieno con le ammaccature, o di cuoio cucito a spicchi e imbottita
    rp = h * rg.uniform(0.2, 0.26); cuoio = rg.random() < 0.4
    th = rg.uniform(0, 6.28); dpx, dpy = dentro(cx + math.cos(th) * sp * 2.6, cy + math.sin(th) * sp * 2.6)
    prof = [(rp * math.sin(t), rp * math.cos(t)) for t in np.linspace(-math.pi / 2, math.pi / 2, 30)]
    prof = [(z + rp, rr) for z, rr in prof]
    if cuoio:
        cp = L_((0.42, 0.26, 0.15))
        ex = lambda P, N, c: mescola(c * (0.9 + 0.12 * legno.celle(P, 0.006, 71))[:, None], (np.abs(np.sin(np.arctan2(P[:, 1], P[:, 0]) * 3)) < 0.06), L_((0.75, 0.68, 0.55)), 0.85)
        a_terra([(f"{nome}_palla", girato(prof, 48, raggio_ang=lambda A: 1 - 0.03 * np.abs(np.sin(A * 3)) ** 0.3), KW(cp, extra=ex, vox=0.0013))], Rz(rg.uniform(0, 6)) @ Rx(rg.uniform(0, 1)), dpx, dpy)
        nota("tipo", "palla di cuoio cucita a spicchi")
    else:
        ammac = lambda P, N: P - N * (0.0015 * CONS * smooth(0.8, 0.95, legno.celle(P, 0.01, 72)))[:, None]
        a_terra([(f"{nome}_palla", girato(prof, 48), KW(WOOD * 0.9, extra=lambda P, N, c: legno_tornito(P, N, c, WOOD * 0.9, 2, rp, fin="naturale", sem=73), vox=0.0013, locale=ammac))],
                Rz(rg.uniform(0, 6)) @ Rx(rg.uniform(0, 1.5)), dpx, dpy)

def cavalluccio(nome, rg):
    """Cavalluccio su bastone: testa di tavola sagomata e smussata, occhio e narice dipinti, criniera di lana,
    briglia di cuoio con la rosetta d'ottone e le redini, bastone di nocciolo."""
    Lb = rg.uniform(0.8, 1.0)
    # testa intagliata da una tavola (come nei cavallucci dei Giochi di fanciulli di Bruegel, 1560): profilo di cavallo
    # con ganascia, muso, labbro e incavo della bocca, fronte e nuca; guance arrotondate in rilievo, due orecchie
    # tagliate a parte e piantate sulla nuca, occhi a perlina, narici e bocca incise
    sag = [(0.035, 0.0), (0.05, 0.04), (0.085, 0.07), (0.12, 0.066), (0.17, 0.05), (0.195, 0.045), (0.206, 0.058), (0.192, 0.066),
           (0.214, 0.072), (0.224, 0.086), (0.224, 0.106), (0.206, 0.132), (0.162, 0.176), (0.122, 0.212), (0.088, 0.24), (0.062, 0.246),
           (0.032, 0.226), (0.002, 0.182), (-0.019, 0.12), (-0.028, 0.05), (-0.025, 0.0)]
    s_ = rg.uniform(0.9, 1.1); zt = Lb - 0.06
    sag = liscia(np.array([(x, y, 0.0) for x, y in sag + [sag[0]]]), 0.004)[:-1]
    sag = [(x * s_, y * s_ + zt) for x, y, _ in sag]
    sp = 0.026
    bm = prisma(sag, -sp / 2, sp / 2)
    # le facce a n lati di un profilo concavo (bocca, gola) vanno triangolate a orecchie, sennò la rifusione le riempie
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4], quad_method="BEAUTY", ngon_method="EAR_CLIP")
    for v in bm.verts: v.co = (v.co.x, v.co.z, v.co.y)
    for sy in (-1, 1):                                                   # guance in rilievo, tondeggianti
        g = bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)["verts"]
        for v in g: v.co = (0.112 * s_ + v.co.x * 0.048 * s_, sy * (sp / 2 - 0.004) + v.co.y * 0.009, zt + 0.118 * s_ + v.co.z * 0.04 * s_)
        g = bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)["verts"]          # muso più gonfio sopra le narici
        for v in g: v.co = (0.2 * s_ + v.co.x * 0.02 * s_, sy * (sp / 2 - 0.003) + v.co.y * 0.006, zt + 0.095 * s_ + v.co.z * 0.022 * s_)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    c_h = WOOD if FIN == "naturale" else (L_((0.85, 0.82, 0.76)) if rg.random() < 0.5 else L_((0.45, 0.3, 0.22)))
    def col_h(P, N, c):
        c = np.broadcast_to(c_h, c.shape).copy() * (0.9 + 0.12 * legno.celle(P * [1, 0.2, 1], 0.004, 81))[:, None]
        x, z = P[:, 0] / s_, (P[:, 2] - zt) / s_; lato = np.abs(N[:, 1]) > 0.4
        nar = (np.hypot((x - 0.207) / 1.4, z - 0.1) < 0.0065) & lato                 # narice incisa, a goccia
        c = mescola(c, nar, L_((0.12, 0.07, 0.05)), 0.9)
        boc = (np.abs(z - (0.067 + (x - 0.19) * 0.25)) < 0.0018) & (x > 0.165) & (x < 0.205) & lato   # taglio della bocca
        c = mescola(c, boc, L_((0.15, 0.09, 0.06)), 0.85)
        gan = (np.abs(np.hypot(x - 0.112, (z - 0.118) * 1.2) - 0.05) < 0.0016) & (x < 0.15) & (z < 0.16) & lato   # incisione della ganascia
        c = mescola(c, gan, c * 0.55, 0.8)
        if FIN == "dipinta_a_righe": c = mescola(c, lato & (np.floor((P[:, 0] + P[:, 2]) / 0.03) % 2 == 0) & (z < 0.06), ROSSO, 0.7)
        if FIN == "dipinta_rosso_e_verde": c = mescola(c, z < 0.05, VERDE, 0.85)          # collo dipinto, testa del colore del legno chiaro
        c = mescola(c, smooth(0.6, 0.85, legno.celle(P, 0.01, 82)) * CONS * (1 - lato * 0.3), WOOD, 0.8)   # vernice via, di più sugli spigoli
        return c
    testa = (f"{nome}_testa", bm, KW(c_h, extra=col_h, vox=0.0014, smusso=0.006))
    orec = []
    for sy in (-1, 1):
        o_ = prisma([(-0.012, 0.0), (0.0, 0.004), (0.012, 0.0), (0.006, 0.03), (0.0, 0.05), (-0.006, 0.03)], -0.004, 0.004)
        bmesh.ops.triangulate(o_, faces=[f for f in o_.faces if len(f.verts) > 4], quad_method="BEAUTY", ngon_method="EAR_CLIP")
        for v in o_.verts:                                               # in piedi sulla nuca, aperte appena verso fuori e indietro
            x, y, z = v.co.x, v.co.y, v.co.z                             # x lungo la base, y in altezza, z spessore
            v.co = (0.072 * s_ + x - y * 0.35, sy * (0.007 + y * 0.12) + z, zt + 0.236 * s_ + y)
        orec.append(o_)
    orecchie = (f"{nome}_orecchie", unisci_bm(orec), KW(c_h, extra=col_h, vox=0.001, smusso=0.002))
    occhi = []
    for sy in (-1, 1):
        o_ = bmesh.new(); bmesh.ops.create_icosphere(o_, subdivisions=3, radius=0.0065)
        bmesh.ops.translate(o_, vec=(0.135 * s_, sy * (sp / 2 + 0.001), zt + 0.19 * s_), verts=o_.verts); occhi.append(o_)
    occhio = (f"{nome}_occhi", unisci_bm(occhi), KW(L_((0.05, 0.04, 0.035)), extra=lambda P, N, c: mescola(c, N[:, 2] > 0.75, L_((0.5, 0.48, 0.45)), 0.6)))
    bt = np.array([[0.004 * math.sin(t * 3), 0.003 * math.sin(t * 5), t * (Lb + 0.03)] for t in np.linspace(0, 1, 50)])
    baston = (f"{nome}_bastone", tubo(bt, 0.014 - 0.002 * np.linspace(0, 1, 50), 14),
              KW(L_((0.5, 0.4, 0.28)), extra=lambda P, N, c: mescola(c * (0.85 + 0.2 * legno.celle(P * [1, 1, 0.1], 0.004, 83))[:, None], smooth(0.12, 0.0, P[:, 2]), COL["sporco"], 0.5), vox=0.0014))
    # criniera: ciocche di lana sul collo
    cc = STOFFE["lana_grezza"][1] if STOFFA != "stracci_misti" else STOFFE["stracci_misti"][0]
    cri = []
    # ciuffo fra le orecchie, poi la criniera lungo il dorso del collo: ogni ciocca parte dal bordo e ricade sui due lati
    dorso = np.array([(0.07, 0.244), (0.045, 0.238), (0.022, 0.214), (0.002, 0.182), (-0.012, 0.15), (-0.02, 0.11), (-0.026, 0.06)])
    lu = np.r_[0, np.cumsum(np.linalg.norm(np.diff(dorso, axis=0), axis=1))]
    for t in np.linspace(0, lu[-1], 26):
        bx, bz = np.interp(t, lu, dorso[:, 0]) * s_, np.interp(t, lu, dorso[:, 1]) * s_ + zt
        nx, nz = -np.gradient(dorso[:, 1])[min(len(dorso) - 1, int(np.searchsorted(lu, t)))], np.gradient(dorso[:, 0])[min(len(dorso) - 1, int(np.searchsorted(lu, t)))]
        nn = math.hypot(nx, nz) + 1e-9; nx, nz = -nx / nn, -nz / nn              # verso fuori dal dorso
        for sy in (-1, 1):
            ll = 0.03 + 0.012 * rg.random()
            pts = np.array([[bx - nx * 0.004, 0.0, bz - nz * 0.004], [bx + nx * 0.006, sy * 0.008, bz + nz * 0.006],
                            [bx + nx * 0.004, sy * (sp / 2 + 0.004), bz - ll * 0.4], [bx + nx * 0.002 + rg.normal(0, 0.003), sy * (sp / 2 + 0.003), bz - ll]])
            cri.append(tubo(liscia(pts, 0.002), np.linspace(0.0032, 0.0016, len(liscia(pts, 0.002))), 6))
    criniera = (f"{nome}_criniera", unisci_bm(cri), KW(cc, extra=lambda P, N, c: c * (0.8 + 0.3 * legno.celle(P, 0.003, 84))[:, None], vox=0.0012))
    # briglia: anello attorno al muso e testiera, redini che scendono al bastone
    cb = L_((0.36, 0.22, 0.13)) if STOFFA != "lino_scolorito" else L_((0.6, 0.18, 0.12))
    mus = [[0.16 * s_ + 0.026 * math.cos(a), (sp / 2 + 0.002) * math.sin(a) * 1.0, zt + 0.1 * s_ + 0.026 * math.sin(a) * 0.0] for a in np.linspace(0, 2 * math.pi, 40)]
    mus = np.array([[0.16 * s_ + 0.0 * math.cos(a), (sp / 2 + 0.0022) * math.cos(a), zt + 0.1 * s_ + 0.034 * math.sin(a)] for a in np.linspace(0, 2 * math.pi, 48)])
    brg = [tubo(mus, 0.0022, 8, chiudi=False)]
    hd = np.array([[0.085 * s_, (sp / 2 + 0.0022) * math.cos(a), zt + 0.2 * s_ + 0.045 * math.sin(a)] for a in np.linspace(0, 2 * math.pi, 48)])
    brg.append(tubo(hd, 0.0022, 8, chiudi=False))
    for sy in (-1, 1):
        brg.append(tubo(liscia(np.array([[0.16 * s_, sy * (sp / 2 + 0.002), zt + 0.1 * s_], [0.1, sy * 0.03, zt - 0.02], [0.01, sy * 0.016, zt - 0.06]]), 0.003), 0.0018, 8))
    briglia = (f"{nome}_briglia", unisci_bm(brg), KW(cb))
    parti = [baston, testa, orecchie, occhio, criniera, briglia]
    unioni = [(f"{nome}_testa", f"{nome}_bastone"), (f"{nome}_orecchie", f"{nome}_testa"), (f"{nome}_occhi", f"{nome}_testa"),
              (f"{nome}_criniera", f"{nome}_testa"), (f"{nome}_briglia", f"{nome}_testa")]
    return parti, unioni, Lb

def cerchio(nome, rg):
    """Cerchio da spingere: verga di nocciolo piegata a cerchio con le teste sovrapposte legate, o cerchio di botte;
    bastoncino per spingerlo."""
    R0 = rg.uniform(0.25, 0.38); ferro = rg.random() < 0.35
    a = np.linspace(0, 2 * math.pi * 1.06, 160)
    pts = np.c_[R0 * np.cos(a) * (1 + 0.012 * np.sin(a * 3)), R0 * np.sin(a), 0.004 * (a > 2 * math.pi) * 1.0]
    if ferro:
        bm = piatto(pts[:150], 0.025, 0.003, su=(0, 0, 1.0)); colr = FERRO
        ex = lambda P, N, c: mescola(c, smooth(0.5, 0.85, legno.celle(P, 0.02, 91)), L_((0.42, 0.24, 0.12)), 0.6)
        nota("tipo", "cerchio di botte, di ferro")
    else:
        bm = piatto(pts, 0.018, 0.007, su=(0, 0, 1.0)); colr = L_((0.55, 0.44, 0.3))
        ex = lambda P, N, c: mescola(c * (0.85 + 0.2 * legno.celle(P * [1, 1, 0.2], 0.004, 92))[:, None], smooth(0.85, 0.95, legno.celle(P, 0.01, 93)), L_((0.72, 0.62, 0.45)), 0.5)
    parti = [(f"{nome}_anello", bm, KW(colr, "metallo" if ferro else "oggetto", extra=ex, vox=0.0012 if not ferro else None))]
    unioni = []
    if not ferro:
        lg = [anello_toro(0.0115, 0.0014, centro=(R0 * math.cos(t), R0 * math.sin(t), 0.002), asse="x", lati=20, giri=8) for t in (0.08, 0.2, 0.32)]
        for b_ in lg:
            bmesh.ops.rotate(b_, verts=b_.verts, cent=b_.verts[0].co * 0 + __import__("mathutils").Vector((R0 * math.cos(0.2), R0 * math.sin(0.2), 0.002)), matrix=__import__("mathutils").Matrix.Rotation(0.2, 3, "Z"))
        parti.append((f"{nome}_legatura", unisci_bm(lg), KW(L_((0.6, 0.5, 0.36)))))
        unioni.append((f"{nome}_legatura", f"{nome}_anello"))
    return parti, unioni, R0

def bastoncino(nome, rg, l=None):
    l = l or rg.uniform(0.4, 0.5)
    pts = np.array([[0.0, 0.003 * math.sin(t * 4), t * l] for t in np.linspace(0, 1, 30)])
    return (nome, tubo(pts, 0.0075 - 0.002 * np.linspace(0, 1, 30), 12), KW(L_((0.48, 0.38, 0.27)), extra=lambda P, N, c: c * (0.85 + 0.2 * legno.celle(P * [1, 1, 0.15], 0.004, 94))[:, None], vox=0.0012)), l

def girandola(nome, rg):
    """Girandola: bastoncino con in cima la croce di carta o tela tagliata dal quadrato, le quattro punte piegate al
    centro e fermate col chiodino e la perlina."""
    l = rg.uniform(0.32, 0.45); a = rg.uniform(0.07, 0.1)
    st, _ = bastoncino(f"{nome}_bastone", rg, l)
    cp = [ROSSO * 1.1, GIALLO, L_((0.85, 0.82, 0.74)), BLU][int(rg.integers(4))] if FIN != "naturale" else L_((0.86, 0.82, 0.72))
    pale = []
    zc = l - 0.01
    for k in range(4):
        # pala: triangolo tagliato dal quadrato lungo la diagonale; l'angolo libero è piegato verso il centro e si
        # alza a cucchiaio (la piega tiene l'aria), il lato attaccato resta piano
        th = k * math.pi / 2; G = np.zeros((30, 21, 3))
        for i, u in enumerate(np.linspace(0.0, 1.0, 30)):
            for j, v in enumerate(np.linspace(0.0, 1.0, 21)):
                r_ = u * a; w = v * a * 0.55 * (1 - u) ** 0.9
                lift = 0.03 * (v ** 1.6) * (1 - u) ** 0.7 * math.sin(min(1.0, u * 4) * math.pi / 2)
                x, y = r_ * math.cos(th) - w * math.sin(th), r_ * math.sin(th) + w * math.cos(th)
                G[i, j] = (x, -0.012 - lift, zc + y)
        pale.append(griglia(G))
    def colp(P, N, c):
        c = np.broadcast_to(cp, c.shape).copy()
        q = np.floor((np.arctan2(P[:, 2] - zc, P[:, 0]) + math.pi) / (math.pi / 2)) % 2
        if FIN == "dipinta_a_righe": c = mescola(c, np.floor(np.hypot(P[:, 0], P[:, 2] - zc) / 0.015) % 2 == 0, GIALLO, 0.8)
        elif FIN == "dipinta_rosso_e_verde": c = mescola(c, q == 1, VERDE, 0.9)
        c = mescola(c, N[:, 1] > 0.3, c * 0.8 + 0.05, 0.6)           # il rovescio della carta è più chiaro e smorto
        return mescola(c, smooth(0.6, 0.85, legno.celle(P, 0.01, 95)) * CONS, COL["sporco"], 0.5)
    parti = [st, (f"{nome}_pale", unisci_bm(pale), KW(cp, extra=colp, foglio=0.0005)),
             (f"{nome}_chiodo", girato([(z, 0.0012) for z in np.linspace(0.0, 0.024, 13)] + [(0.024, 0.0)], 10), KW(FERRO, "metallo", pre=lambda P: (P @ Rx(math.pi / 2).T) + np.array([0, 0.004, zc]))),
             (f"{nome}_perlina", girato([(0.0, 0.0), (0.002, 0.004), (0.006, 0.0042), (0.008, 0.0)], 16), KW(ROSSO * 0.8, pre=lambda P: (P @ Rx(math.pi / 2).T) + np.array([0, -0.012, zc])))]
    unioni = [(f"{nome}_chiodo", f"{nome}_bastone"), (f"{nome}_pale", f"{nome}_chiodo"), (f"{nome}_perlina", f"{nome}_chiodo")]
    return parti, unioni, l

def aliossi_biglie(nome, rg, cx, cy):
    """Aliossi (astragali di pecora, l'osso del tallone: un dado irregolare con la gola e le due facce concave) e biglie di
    terracotta, alcune invetriate; un sacchetto di cuoio legato."""
    from scipy.spatial import ConvexHull
    n = int(rg.integers(4, 6))
    for k in range(n):
        p = rg.normal(size=(90, 3)); p /= np.linalg.norm(p, axis=1)[:, None]; p = np.sign(p) * np.abs(p) ** 0.55
        p *= np.array([0.014, 0.009, 0.007]) * rg.uniform(0.9, 1.1, 3)
        h = ConvexHull(p); bm = bmesh.new(); vv = [bm.verts.new(tuple(q)) for q in p]
        for s in h.simplices:
            try: bm.faces.new([vv[i] for i in s])
            except ValueError: pass
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=2, use_grid_fill=True)
        def scav(P, N):
            P[:, 2] -= 0.0025 * smooth(0.006, 0.0, np.abs(P[:, 0] + 0.002)) * (P[:, 2] > 0)               # la gola
            P[:, 1] *= 1 - 0.25 * smooth(0.005, 0.0, np.hypot(P[:, 0] - 0.005, P[:, 2] + 0.0)) * 1.0
            P[:, 2] += 0.002 * smooth(0.006, 0.0, np.hypot(P[:, 0] - 0.007, P[:, 1])) * (P[:, 2] < 0)        # faccia concava di sotto
            return P
        osso = L_((0.86, 0.8, 0.66)) if rg.random() < 0.7 else L_((0.62, 0.32, 0.22))      # alcuni tinti di rosso col minio
        a_terra([(f"{nome}_osso_{k + 1}", bm, KW(osso, "corno", extra=lambda P, N, c: mescola(c * (0.9 + 0.12 * legno.celle(P, 0.003, 101 + k))[:, None], smooth(0.004, 0.0, np.abs(P[:, 0] + 0.002)), c * 0.6, 0.6), vox=0.0007, locale=scav))],
                Rz(rg.uniform(0, 6.28)) @ Rx(rg.choice([0, math.pi / 2, math.pi, -math.pi / 2])), cx + rg.normal(0, 0.06), cy + rg.normal(0, 0.06), affonda=(None if TERRA else 0.0032))   # l'osso scavato poggia su due punti: sulle assi va più giù
    nb = int(rg.integers(6, 12))
    for k in range(nb):
        rb = rg.uniform(0.0075, 0.012); inv = rg.random() < 0.35
        colb = [L_((0.62, 0.38, 0.24)), L_((0.55, 0.42, 0.3)), L_((0.7, 0.55, 0.38))][int(rg.integers(3))] if not inv else [L_((0.3, 0.42, 0.18)), L_((0.5, 0.36, 0.12))][int(rg.integers(2))]
        prof = [(rb + rb * math.sin(t), rb * math.cos(t)) for t in np.linspace(-math.pi / 2, math.pi / 2, 14)]
        ang_ = rg.uniform(0, 6.28); dd = rg.uniform(0.0, 0.14)
        a_terra([(f"{nome}_biglia_{k + 1}", girato(prof, 24, raggio_ang=lambda A, s=rg.uniform(0, 6): 1 + 0.03 * np.sin(A * 2 + s)), KW(colb, "metallo" if inv and False else "oggetto",
                  extra=lambda P, N, c, inv=inv: (c * (0.85 + 0.2 * legno.celle(P, 0.003, 111))[:, None]) if not inv else mescola(c, smooth(0.6, 0.9, legno.celle(P, 0.004, 112)), c * 1.4 + 0.05, 0.4), vox=0.0007))],
                Rx(rg.uniform(0, 3)), cx + 0.15 + math.cos(ang_) * dd, cy + math.sin(ang_) * dd, affonda=(0.0012 if TERRA else None))
    # sacchetto di cuoio legato
    rs = rg.uniform(0.03, 0.04)
    prof = [(0.0, rs * 0.6), (rs * 0.3, rs), (rs * 0.9, rs * 1.02), (rs * 1.4, rs * 0.7), (rs * 1.6, rs * 0.25), (rs * 1.75, rs * 0.32), (rs * 1.9, rs * 0.38), (rs * 1.95, 0.0)]
    bm = girato(prof, 40, raggio_ang=lambda A: 1 + 0.06 * np.sin(A * 9) * 1.0)
    a_terra([(f"{nome}_sacchetto", bm, KW(L_((0.42, 0.28, 0.17)), extra=lambda P, N, c: c * (0.85 + 0.2 * legno.celle(P, 0.006, 113))[:, None], vox=0.0013)),
             (f"{nome}_laccio_sacchetto", anello_toro(rs * 0.27, 0.0016, centro=(0, 0, rs * 1.6), asse="z", lati=24, giri=8), KW(L_((0.3, 0.2, 0.12))))],
            Ry(math.pi / 2 - 0.25) @ Rz(rg.uniform(0, 6)), cx - 0.12, cy + 0.08)
    unisci(f"{nome}_laccio_sacchetto", f"{nome}_sacchetto")

# ---------------------------------------------------------------- disposizione
rg = np.random.default_rng(int(SEME_P) + 801)
altri = {"un_solo_giocattolo": 0, "due_giocattoli": 1, "giochi_sparsi": int(rg.integers(2, 4))}[QUANTI]
tutti_t = ["trottola_con_frusta", "bambola_di_stracci", "birilli_e_palla", "cavalluccio_su_bastone", "cerchio_e_bastone", "girandola", "aliossi_e_biglie"]
lista = [TIPO] + [t for t in rg.permutation([t for t in tutti_t if t != TIPO and not (t == "birilli_e_palla")]).tolist()[:altri]]
if not any(t in CON_LEGNO for t in lista): non_si_applica("legno", "nessun giocattolo di legno nella scena")
if not any(t in CON_STOFFA for t in lista): non_si_applica("stoffa", "nessun giocattolo di stoffa nella scena")
# scena stretta attorno ai giocattoli: il suolo è largo quanto serve a quelli che ci sono
_mezzo = {"trottola_con_frusta": 0.3, "bambola_di_stracci": 0.3, "aliossi_e_biglie": 0.3, "birilli_e_palla": 0.5, "girandola": 0.35, "cerchio_e_bastone": 0.5, "cavalluccio_su_bastone": 0.58}
hx = _mezzo[lista[0]] + sum(0.75 * _mezzo[t] for t in lista[1:]); hy = max(hx * 0.8, 0.3)
GX0, GX1, GY0, GY1 = -hx, hx, -hy, hy
if YW is not None: YW = hy * 0.8; GY1 = YW + 0.03
posti = {lista[0]: (rg.uniform(-0.06, 0.04) * hx, rg.uniform(-0.1, 0.04) * hy)}
cand = [(-0.6 * hx, 0.45 * hy), (0.55 * hx, 0.42 * hy), (-0.5 * hx, -0.55 * hy), (0.55 * hx, -0.5 * hy)]
for t in lista[1:]: posti[t] = cand.pop(int(rg.integers(len(cand))))
if lista[0] == "birilli_e_palla": posti[lista[0]] = (rg.uniform(-0.05, 0.05), rg.uniform(-0.08, 0.0))
LUNGHI = ("cavalluccio_su_bastone", "cerchio_e_bastone", "girandola")
AL_MURO = []          # (tipo, x, zc del contatto)
if YW is not None:
    for t in lista:
        if t in LUNGHI: AL_MURO.append(t)
    if not AL_MURO: nota("posizione", "giocattoli piccoli a terra al piede del muro")
if SEGNI == "cerchio_tracciato":
    cx0, cy0 = posti[lista[0]]; SEGNI_GEO.append(("cerchio", (cx0 + (0.15 if TIPO == "aliossi_e_biglie" else 0.0), cy0, rg.uniform(0.18, 0.26))))
elif SEGNI == "impronte_di_piedi":
    for k in range(int(rg.integers(4, 8))):
        a = rg.uniform(-0.5, 0.5) + math.pi / 2; x = -0.55 + k * 0.17 + rg.normal(0, 0.02); y = -0.42 + (0.05 if k % 2 else -0.05) + k * 0.02
        SEGNI_GEO.append(("piede", (x, y, a, rg.uniform(0.14, 0.17), rg.uniform(0.05, 0.065))))
suolo()

# muro con i rappezzi di malta dove i giocattoli lunghi lo toccano
def muro(contatti):
    import muro as MU, muro_facce as MF
    from scipy.ndimage import gaussian_filter as _gf, map_coordinates
    XW0, XW1, ZW1 = GX0, GX1, 1.3; du = 0.006; gm = np.random.default_rng(int(SEME_P) + 7201)
    pietra = gm.random() < 0.5; nome_p = str(gm.choice(["pietra-calcare-chiaro", "pietra-calcare-arenaria", "pietra-arenaria-bruna"])); pi = _matd(nome_p)
    PM = {"concio_h": gm.uniform(0.14, 0.24), "concio_w_su_h": gm.uniform(1.3, 2.0), "giunto_su_h": 0.113, "rilievo_su_h": 0.056, "pietra": pi}
    U, V, dep, col = MU.faccia(XW1 - XW0 + 0.02, ZW1 + 0.02, int(SEME_P) + 7203, PM, du=du, umido=0.35, corsi="irregolari")
    buchi = 0.0
    if not pietra:
        buchi = float(gm.uniform(0.15, 0.45)); dep, col = MF.intonaca(U, V, dep, col, int(SEME_P) + 7205, _matd("tinte-contenuti_e_segni")["colori"]["intonaco"], 0.012, buchi=buchi)
    m = np.zeros(U.shape)
    for x_, z_ in contatti:
        m = np.maximum(m, ((np.abs(U + XW0 - x_) < 0.05) & (np.abs(V - z_) < 0.05)).astype(float))
    m = np.clip(_gf(m, 0.012 / du) * 1.5, 0, 1)
    dmax = float(np.percentile(dep, 99.5)); dep = np.minimum(dep, dmax); dep = dep * (1 - m) + dmax * m
    if pietra: col = col * (1 - m[..., None]) + lin(np.array(pi["malta"]))[None, None, :] * m[..., None]
    rie = dmax - dep
    def camp(X, Z):
        q = np.stack([np.clip((np.asarray(X) - XW0) / du, 0, col.shape[0] - 1), np.clip(np.asarray(Z) / du, 0, col.shape[1] - 1)])
        return map_coordinates(rie, q, order=1), np.stack([map_coordinates(col[..., k], q, order=1) for k in range(3)], -1)
    def colore_m(P, N, c):
        _, c = camp(P[:, 0], P[:, 2]); return mescola(c, smooth(0.3, 0.0, P[:, 2]), TER[0] * 0.8, 0.45)        # terra schizzata al piede del muro
    xs = np.arange(XW0, XW1 + 1e-6, du); zs = np.arange(0.0, ZW1 + 1e-6, du)
    X_, Z_ = np.meshgrid(xs, zs, indexing="ij"); r_, _ = camp(X_.ravel(), Z_.ravel())
    Zg = quota(X_, np.full_like(X_, YW)) * smooth(0.06, 0.0, Z_)
    bm = griglia(np.stack([X_, YW + r_.reshape(X_.shape), Z_ + Zg - 0.004 * smooth(0.02, 0.0, Z_)], -1))
    for f in bm.faces:
        if f.normal[1] > 0: f.normal_flip()
    pezzo("muro", bm, None, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["intonaco"], foglio=0.012, extra=colore_m)
    unisci("muro", *suolo_sotto(XW0, XW1))
    difetto("muro", ("muro di " + nome_p.replace("pietra-", "").replace("-", " ") + " a corsi irregolari") if pietra else f"intonaco caduto per il {int(buchi * 100)}% della soglia", "muro vero della libreria (muro.faccia)")

def misura_appoggio(parti, Rm, x):
    """Giocattolo lungo ritto contro il muro: dove arriva la cima (il vertice più verso il muro) e a che altezza tocca,
    così il muro mette lì il rappezzo e il pezzo si posa col piede a terra e la cima sul muro."""
    Vs = [vertici(bm, kw) @ Rm.T for _, bm, kw in parti]; A = np.concatenate(Vs)
    i = int(np.argmax(A[:, 1])); dz = -A[:, 2].min()
    cy = YW + 0.0008 - A[i, 1]
    quale = int(np.searchsorted(np.cumsum([len(v) for v in Vs]), i, side="right"))
    return cy, (x + A[i, 0], A[i, 2] + dz), parti[quale][0]

desc = []
contatti_muro = []
piani = []          # (tipo, funzione che costruisce)
for t in lista:
    cx, cy = posti[t]; rgt = np.random.default_rng(int(SEME_P) + 900 + tutti_t.index(t)); nm = t.split("_")[0]
    if t == "trottola_con_frusta":
        parti, Rm, un, ing = trottola("trottola", rgt)
        a_terra(parti, Rm, cx, cy)
        for a_, b_ in un: unisci(a_, b_)
        frusta("frusta", rgt, (cx + 0.06, cy - 0.06), rgt.uniform(-1.2, 0.6))
        desc.append("trottola coricata e la frusta")
    elif t == "bambola_di_stracci":
        parti, Rm, un, ing = bambola("bambola", rgt)
        a_terra(parti, Rm, cx, cy)
        for a_, b_ in un: unisci(a_, b_)
        desc.append("bambola di stracci stesa a terra")
    elif t == "birilli_e_palla":
        birilli("birillo", rgt, cx, cy); desc.append("nove birilli e la palla")
    elif t == "aliossi_e_biglie":
        aliossi_biglie("gioco", rgt, cx, cy); desc.append("aliossi, biglie e il sacchetto")
    else:
        if t == "cavalluccio_su_bastone": parti, un, lungo = cavalluccio("cavalluccio", rgt)
        elif t == "cerchio_e_bastone": parti, un, lungo = cerchio("cerchio", rgt)
        else: parti, un, lungo = girandola("girandola", rgt)
        if t in AL_MURO:
            x = float(np.clip(cx, GX0 + 0.25, GX1 - 0.25))
            if t == "cerchio_e_bastone":
                inc = math.atan2(rgt.uniform(0.06, 0.1), 2 * lungo)
                Rm = Rx(-inc) @ Rx(math.pi / 2)                      # ritto nel piano XZ, la cima verso il muro (+Y)
                bs, lb = bastoncino("cerchio_bastoncino", rgt); piani.append(("terra1", [bs], [], Rz(rgt.uniform(0, 6)) @ Ry(math.pi / 2), x + 0.3, YW - 0.28, None))
            else:
                inc = math.atan2(rgt.uniform(0.15, 0.24), 1.0); Rm = Rz(rgt.uniform(-0.4, 0.4)) @ Rx(-inc)
            cy_, cont, alto = misura_appoggio(parti, Rm, x)
            piani.append(("lean", parti, un + [(alto, "muro")], Rm, x, cy_, cont)); contatti_muro.append(cont)
            desc.append(t.replace("_", " ") + " appoggiato al muro")
        else:
            if t == "cerchio_e_bastone":
                piani.append(("terra1", parti, un, Rz(rgt.uniform(0, 6)), cx, cy, None))
                bs, lb = bastoncino("cerchio_bastoncino", rgt)       # il bastoncino accanto al cerchio, fuori dall'anello
                piani.append(("terra1", [bs], [], Rz(math.pi / 2) @ Ry(math.pi / 2), *dentro(cx + (lungo + 0.05) * (1 if cx < 0 else -1), cy - lb / 2, 0.03), None))
            elif t == "girandola" and TERRA and rgt.random() < 0.6:
                piani.append(("piantata", parti, un, Rx(rgt.uniform(-0.15, 0.15)), cx, cy, None))
            elif t == "girandola":          # coricata con la croce di carta stesa a terra, il bastoncino appena sollevato
                piani.append(("terra1", parti, un, Rz(rgt.uniform(0, 6)) @ Rx(math.pi / 2 - 0.05), cx, cy, None))
            else:
                piani.append(("terra1", parti, un, Rz(rgt.uniform(0, 6)) @ Ry(math.pi / 2) @ Rz(rgt.uniform(-0.3, 0.3)), cx, cy, None))
            desc.append(t.replace("_", " ") + (" piantata in terra" if piani[-1][0] == "piantata" else " a terra"))
if YW is not None: muro(contatti_muro)
for modo, parti, un, Rm, x, y, top in piani:
    if modo == "piantata":          # il bastoncino entra 4 cm nella terra: nessuna parte sotto il suolo si vede
        t = np.array([x, y, zq(x, y) - 0.04])
        for nome, bm, kw in parti:
            pre = kw.pop("pre", None); kw.pop("terra", None)
            pezzo(nome, bm, kw.pop("vox", None), 2, posa=(lambda P, pre=pre: ((pre(P) if pre else P) @ Rm.T) + t), **kw)
        unisci(parti[0][0], "terreno")
    elif modo in ("lean", "lean_c"):
        a_terra(parti, Rm, x, y, affonda=(0.0012 if TERRA else None))
    else:
        a_terra(parti, Rm, x, y)
    for a_, b_ in un: unisci(a_, b_)

def erba():
    """Ciuffi di fili d'erba (strisce strette piegate in tre segmenti) a grappoli, non dove stanno i giocattoli."""
    from scipy.spatial import cKDTree
    kd = cKDTree(np.concatenate(ORME)) if ORME else None
    rg = np.random.default_rng(int(SEME_P) + 4201); bm = bmesh.new(); n = int((GX1 - GX0) * (GY1 - GY0) * 1600); k = 0
    while k < n:
        x, y = rg.uniform(GX0 + 0.02, GX1 - 0.02), rg.uniform(GY0 + 0.02, GY1 - 0.02); k += 1
        if kd is not None and kd.query([x, y])[0] < 0.02: continue
        z0 = zq(x, y) - 0.0015; h0 = rg.uniform(0.025, 0.07)
        for _ in range(int(rg.integers(5, 12))):
            ang = rg.uniform(0, 6.28); incl = rg.uniform(0.1, 0.8); h = h0 * rg.uniform(0.6, 1.2); w = rg.uniform(0.0015, 0.0035)
            dx, dy = math.cos(ang), math.sin(ang); px, py = -dy, dx; bx, by = x + rg.normal(0, 0.008), y + rg.normal(0, 0.008)
            if kd is not None and kd.query([bx + dx * incl * h, by + dy * incl * h])[0] < 0.012: continue
            vs = []
            for t in (0.0, 0.35, 0.7, 1.0):
                bend = incl * t ** 1.6; ww = w * (1 - t * 0.9)
                cx_, cy_ = bx + dx * bend * h, by + dy * bend * h; cz = z0 + h * t * (1 - 0.35 * incl * t)
                vs.append((bm.verts.new((cx_ - px * ww, cy_ - py * ww, cz)), bm.verts.new((cx_ + px * ww, cy_ + py * ww, cz))))
            for q in range(3): bm.faces.new((vs[q][0], vs[q][1], vs[q + 1][1], vs[q + 1][0]))
    bm.normal_update()
    def col(P, N, c):
        base = np.repeat((TIN["erba"] * 0.8)[None], len(P), 0) * (0.8 + 0.3 * legno.celle(P, 0.04, 4202)[:, None])
        return mescola(base, smooth(0.0, 0.6, legno.celle(P, 0.3, 4203)), TIN["erba_secca"], 0.35)
    pezzo("piante_erba", bm, None, 2, smusso=0.0, spigoli=0.0, materia="terra", colore=TIN["erba"], foglio=0.0005, extra=col)
    unisci("piante_erba", "terreno")
if POS == "sull_erba": erba()

if CONS > 0.6:
    difetto(lista[0].split("_")[0], "vernice consumata dove il giocattolo sporge e batte, schegge, stoffa scolorita e rammendata",
            "caso vero degli oggetti d'uso: la pittura va via sulle parti che toccano terra e mani")
M = {"giocattoli": lista, "scena": desc, "posizione": POS}
