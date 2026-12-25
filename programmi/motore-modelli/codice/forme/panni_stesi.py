# Forma della composizione PANNI STESI (O221 foglio flessibile, all'aperto): il bucato steso ad asciugare o a sbiancare.
# Struttura minima: un sostegno (corda fra due pali, pertica su due forcelle, siepe, staccionata o il prato stesso) e da
# uno a sette capi di stoffa che ci cadono sopra con la simulazione di stoffa comune (codice/stoffa.py, regole/stoffa.json).
# Tutto il resto viene dalla scheda delle variabili (ricerca-reale/schede-variabili/panni_stesi.json, mappata in
# regole/panni_stesi.json): capo principale, sostegno, umido, numero dei capi, luce del sostegno, modo di appendere,
# fermi a terra, vento, usura dei capi, dove, cesta del bucato, fibra, tinta.
# Riferimenti dal vero (canonici):
#  - nel medioevo niente mollette: i panni stanno a cavallo di corde e pertiche, aperti su siepi, cespugli e staccionate,
#    oppure annodati per un capo alla corda; le lenzuola si sbiancano sull'erba, bagnate più volte, fermate da sassi o
#    picchetti (campi di sbiancatura del lino, Tacuinum Sanitatis per le scene di bucato);
#  - il bagnato è più scuro, pende dritto e pesante e gocciola dall'orlo più basso; sotto i panni la terra si bagna;
#  - la tela di lino consumata si dirada e si sfilaccia agli orli, ai gomiti e alle ginocchia; gli strappi vanno lungo il
#    filo, a «L» (strappo a tre punte); le toppe sono di tela diversa con un orlo ripiegato e punti grossi.
# Camicia e braghe sono una sagoma ritagliata nella griglia della stoffa (la camicia piatta a T col collo, le braghe con
# le due gambe), di spessore doppio perché sono due teli cuciti. Trame, orli, toppe e strappi si disegnano o si tagliano
# nelle coordinate di stoffa, così seguono le pieghe. La esegue l'anello «forma» della catena con R, CTX, SEME_P.
# Asse Z in alto, davanti -Y. Lati del modello: destra = -X, sinistra = +X.
import bpy, bmesh, math, json, os
import numpy as np
from legno import *
import legno
import stoffa
from regole import CARTELLA_REGOLE

def _matd(nome): return json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", nome + ".json"), encoding="utf-8"))
def _mat(nome): return {k: lin(v) for k, v in _matd(nome)["colori"].items()}
TIN = _mat("tinte-contenuti_e_segni")
TER = [lin(t) for t in _matd("terra-battuta-bruna")["tinte"]]; PIE = [lin(t) for t in _matd("pietra-calcare-chiaro")["tinte"]]

CAPO = R.scheda("capo_principale") or "lenzuolo"; SOS = R.scheda("sostegno") or "corda_fra_due_pali"; UMIDO = R.scheda("umido") or "mezzo_asciutto"
NCAPI = R.scheda("numero_capi") or "tre_o_quattro"; LUCE = R.scheda("luce_del_sostegno") or "media_2_3_m"; MODO = R.scheda("modo_di_appendere") or "a_cavallo"
FERMI = R.scheda("fermi_a_terra") or "sassi"; VENTO = R.scheda("vento") or "calmo"; USURA = R.scheda("usura_dei_capi") or "consumato"
DOVE = R.scheda("dove") or "cortile"; CESTA = R.scheda("cesta_del_bucato") or "niente"; FIB = R.scheda("fibra") or "lino"; TINTA = R.scheda("tinta") or "naturale_grezzo"
_var = R.registro.get("variabili", {})
def non_si_applica(g, perche):
    if g in _var: _var[g]["stato"] = f"non si applica: {perche}"
def nota(g, testo):
    if g in _var: _var[g]["nota"] = testo
def mescola(c, mask, col, forza=1.0):
    """Come legno.mescola, ma il colore può essere uno solo (3,) o uno per punto (n, 3)."""
    m = np.broadcast_to(np.clip(np.asarray(mask, float), 0, 1) * forza, (len(c),))[:, None]; col = np.asarray(col, float)
    return c * (1 - m) + (col[None, :] if col.ndim == 1 else col) * m
RR = R.caso("panni"); LUS = float(R.lusso if R.lusso is not None else 0.2)
TELI = ("lenzuolo", "tovaglia_o_telo", "asciugamano_o_pezza")

# ---------------------------------------------------------------- coerenze (la scelta del master può averle scavalcate)
if SOS == "prato_a_sbiancare" and CAPO not in TELI:
    non_si_applica("sostegno", "sul prato si sbiancano solo teli piatti: il capo va sulla siepe"); SOS = "siepe"
if SOS in ("siepe", "prato_a_sbiancare"):
    if MODO != "aperto_disteso": non_si_applica("modo_di_appendere", "su siepe e prato i panni stanno aperti"); MODO = "aperto_disteso"
elif SOS == "staccionata":
    if MODO == "annodato_per_un_capo": non_si_applica("modo_di_appendere", "sulla staccionata i panni stanno a cavallo della traversa"); MODO = "a_cavallo"
    if MODO == "aperto_disteso": MODO = "a_cavallo"; nota("modo_di_appendere", "aperti a cavallo della traversa alta")
else:
    if MODO == "aperto_disteso": non_si_applica("modo_di_appendere", "su corda e pertica i panni stanno a cavallo o annodati"); MODO = "a_cavallo"
if SOS != "prato_a_sbiancare": non_si_applica("fermi_a_terra", "solo i teli stesi sul prato si fermano a terra")
if CAPO in ("lenzuolo", "tovaglia_o_telo") and TINTA == "tinto_modesto":
    non_si_applica("tinta", "lenzuola e tovaglie sono naturali o sbiancate (coerenza della scheda)"); TINTA = "sbiancato"
if UMIDO == "bagnato_appena_steso" and VENTO == "vento_forte":
    nota("vento", "il bagnato pesa: il vento lo smuove appena");
if SOS == "prato_a_sbiancare" and UMIDO == "asciutto": nota("umido", "sul prato le lenzuola si bagnano di nuovo più volte al giorno: qui sono asciutte fra due bagnature")
if CAPO == "lenzuolo" and LUCE == "corta_1_5_2_m" and SOS in ("corda_fra_due_pali", "pertica_su_forcelle"):
    nota("luce_del_sostegno", "un lenzuolo vuole almeno 2 m: la pertica si allunga"); LUCE = "media_2_3_m"

# ---------------------------------------------------------------- misure della scena
S = {"corta_1_5_2_m": RR.uniform(1.5, 2.0), "media_2_3_m": RR.uniform(2.1, 3.0), "lunga_3_4_m": RR.uniform(3.1, 3.9)}[LUCE]
if SOS == "prato_a_sbiancare": S = max(S, 2.6)
BAGNATO = {"bagnato_appena_steso": 1.0, "mezzo_asciutto": 0.45, "asciutto": 0.0}[UMIDO]
VF = {"calmo": 0.0, "brezza": 1.8, "vento_forte": 4.5}[VENTO] * (1.0 - 0.75 * BAGNATO)     # forza del vento (il bagnato pesa)
CONS = {"nuovo": 0.0, "consumato": 0.6, "rammendato_con_toppe": 0.7, "strappato": 0.85}[USURA]
MAT_S = {"lino": "lino", "canapa": "canapa", "lana": "lana_fine"}[FIB]
OFF = np.zeros(3)
def mondo(P): return P + OFF

def colore_fibra(capo, rg):
    nat = {"lino": TIN["lino_grezzo"], "canapa": TIN["canapa"], "lana": TIN["lana_grezza"]}[FIB]
    tinta = TINTA
    if capo in ("lenzuolo", "tovaglia_o_telo") and tinta == "tinto_modesto": tinta = "sbiancato"
    if capo == "calze_e_fasce" and FIB != "lana" and rg.random() < 0.5: tinta = "tinto_modesto"      # calze di lana tinta anche nel bucato di lino
    if tinta == "naturale_grezzo": c = nat
    elif tinta == "sbiancato": c = {"lino": TIN["lino_sbiancato"], "canapa": TIN["canapa_sbiancata"], "lana": TIN["lana_chiara"]}[FIB]
    else: c = [TIN["guado_sbiadito"], TIN["robbia"] * 0.9 + nat * 0.1, TIN["bruno_noce"] * 0.8 + nat * 0.2, TIN["giallo_reseda"] * 0.7 + nat * 0.3][int(rg.integers(0, 4))]
    c = c * (0.94 + 0.1 * rg.random())                                                    # ogni capo ha il suo bianco: niente bucato da catalogo
    return np.clip(c, 0, 1), tinta

# ---------------------------------------------------------------- costruttori comuni
def tubo_in(bm, pts, r, giri=8, chiudi=True):
    pts = np.asarray(pts, float); tg = np.gradient(pts, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None] + 1e-12
    rr = np.broadcast_to(np.asarray(r, float), (len(pts),)); an = []
    for p, t, r_ in zip(pts, tg, rr):
        a = np.cross(t, [0, 0, 1.0] if abs(t[2]) < 0.9 else [1.0, 0, 0]); a /= np.linalg.norm(a); b = np.cross(t, a)
        an.append([bm.verts.new(tuple(p + r_ * (math.cos(f) * a + math.sin(f) * b))) for f in np.linspace(0, 2 * math.pi, giri, endpoint=False)])
    for i in range(len(an) - 1):
        for j in range(giri): bm.faces.new((an[i][j], an[i][(j + 1) % giri], an[i + 1][(j + 1) % giri], an[i + 1][j]))
    if chiudi: bm.faces.new(an[0][::-1]); bm.faces.new(an[-1])
    return bm
def tubo(pts, r, giri=8, chiudi=True):
    bm = tubo_in(bmesh.new(), pts, r, giri, chiudi); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm
def fitto(pts, passo=0.004):
    pts = np.asarray(pts, float); Ls = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    s = np.linspace(0, Ls[-1], max(2, int(Ls[-1] / passo) + 1)); return np.c_[[np.interp(s, Ls, pts[:, i]) for i in range(3)]].T
def griglia_pts(P):
    bm = bmesh.new(); ni, nj = P.shape[:2]
    V = [[bm.verts.new(tuple(map(float, P[i, j]))) for j in range(nj)] for i in range(ni)]
    for i in range(ni - 1):
        for j in range(nj - 1): bm.faces.new((V[i][j], V[i + 1][j], V[i + 1][j + 1], V[i][j + 1]))
    bm.normal_update(); return bm

SOST = []                                                    # maglie su cui cade la stoffa
def arrays(bm):
    """stoffa.arrays su un bmesh appena fatto: senza index_update tutti i vertici hanno indice -1, le facce del
    sostegno diventano nulle e la stoffa lo attraversa."""
    bm.verts.index_update(); return stoffa.arrays(bm)
def sost_add(bm): SOST.append(arrays(bm)); return bm

def palo_bm(p0, p1, r0, r1, giri=14, nodi=True, seme=0):
    """Palo tondo di ramo scortecciato a metà: non dritto (curva leggera), sezione non tonda, nodi dei rami tagliati."""
    rg = np.random.default_rng(seme); p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    n = max(8, int(np.linalg.norm(p1 - p0) / 0.02)); t = np.linspace(0, 1, n)
    ax = p1 - p0; L_ = np.linalg.norm(ax); ax /= L_
    a = np.cross(ax, [0, 0, 1.0] if abs(ax[2]) < 0.9 else [1.0, 0, 0]); a /= np.linalg.norm(a); b = np.cross(ax, a)
    curva = rg.uniform(0.005, 0.02) * L_; fa = rg.uniform(0, 6.28)
    C = p0[None] + ax[None] * (t * L_)[:, None] + (np.sin(np.pi * t) * curva)[:, None] * (math.cos(fa) * a + math.sin(fa) * b)[None]
    bm = bmesh.new(); an = []
    ell = rg.uniform(0.85, 1.0); fe = rg.uniform(0, 6.28)
    nodi_t = rg.uniform(0.15, 0.9, rg.integers(1, 4)) if nodi else []
    for k, (c, tt) in enumerate(zip(C, t)):
        r = r0 + (r1 - r0) * tt; ring = []
        for f in np.linspace(0, 2 * math.pi, giri, endpoint=False):
            rf = r * (1 + (ell - 1) * math.cos(2 * (f - fe))) * (1 + 0.03 * math.sin(5 * f + k * 0.4))
            for nt in nodi_t: rf += r * 0.35 * max(0.0, 1 - abs(tt - nt) * L_ / 0.025) * max(0.0, math.cos(f - nt * 40))
            ring.append(bm.verts.new(tuple(c + rf * (math.cos(f) * a + math.sin(f) * b))))
        an.append(ring)
    for i in range(len(an) - 1):
        for j in range(giri): bm.faces.new((an[i][j], an[i][(j + 1) % giri], an[i + 1][(j + 1) % giri], an[i + 1][j]))
    bm.faces.new(an[0][::-1]); bm.faces.new(an[-1]); bm.normal_update(); return bm, C

def colore_scorza(P, N, c, seme=0):
    """Scorza grigia rimasta a chiazze lunghe lungo il palo, legno scortecciato più chiaro, piede scurito dalla terra."""
    pel = smooth(0.15, 0.45, legno.celle(np.c_[P[:, 2] * 0.25 + P[:, 0], np.arctan2(P[:, 1], P[:, 0]) * 0.03 + P[:, 1], P[:, 2]], 0.08, seme))
    c = c * (1 - 0.35 * pel[:, None]) + lin((0.42, 0.4, 0.37))[None] * 0.0
    c = mescola(c, pel, lin((0.33, 0.31, 0.28)), 0.6)
    c = mescola(c, smooth(0.25, 0.0, P[:, 2]), lin((0.2, 0.15, 0.1)), 0.55)
    return c

# ---------------------------------------------------------------- terreno
DOVE_COL = {"cortile": TER[0], "orto": TIN["terra_orto"], "prato_fuori_dal_villaggio": TIN["erba"] * 0.75, "riva_del_fiume": TIN["erba"] * 0.7}
GX0, GX1 = -S / 2 - 0.65, S / 2 + 0.65; GY0, GY1 = -1.25, 1.05
if SOS == "prato_a_sbiancare": GY0, GY1 = -1.5, 1.5
if SOS == "siepe": GY1 = 1.3
BAGNA = []                                                   # (x, y, raggio) chiazze bagnate sotto i panni gocciolanti
def quota(X, Y):
    """Il terreno non è piano: ondulazioni larghe (celle, non onde), qualche zolla; al fiume scende verso l'acqua."""
    z = 0.025 * legno.celle(np.c_[X.ravel(), Y.ravel(), X.ravel() * 0], 0.9, 4101).reshape(X.shape)
    z += 0.008 * legno.celle(np.c_[X.ravel(), Y.ravel(), X.ravel() * 0], 0.18, 4103).reshape(X.shape)
    if DOVE == "riva_del_fiume": z -= 0.12 * smooth(0.2, 1.2, -Y)
    if DOVE == "orto": z += 0.03 * np.clip(np.cos((X * 0.0 + Y) / 0.55 * math.pi * 2), 0, 1) ** 2 * smooth(0.5, 1.0, -Y)     # porche dell'orto davanti
    return z
def colore_terreno(P, N, c):
    X, Y = P[:, 0], P[:, 1]
    cel = legno.celle(P, 0.35, 4111); cel2 = legno.celle(P, 0.08, 4113)
    if DOVE == "cortile":
        c = np.repeat(TER[0][None], len(P), 0) * (0.9 + 0.12 * cel[:, None])
        c = mescola(c, smooth(0.1, 0.6, cel2), TER[min(2, len(TER) - 1)], 0.35)
        c = mescola(c, smooth(0.3, 0.75, legno.celle(P, 0.25, 4115)) * smooth(0.8, 1.5, np.abs(X) / (S / 2 + 0.2) + 0.2 * np.abs(Y)), TIN["erba"] * 0.7, 0.6)   # erba ai margini, dove non si cammina
    elif DOVE == "orto":
        c = np.repeat(TIN["terra_orto"][None], len(P), 0) * (0.93 + 0.07 * cel[:, None]) * (0.95 + 0.08 * legno.celle(P, 0.012, 4121))[:, None]   # grana fine delle zolle, niente chiazze
        c = mescola(c, smooth(0.0, 0.1, P[:, 2] - quota(np.array([[0.0]]), np.array([[-2.0]]))[0, 0] * 0 - 0.015), TIN["terra_arata_secca"], 0.25)   # la cima delle porche è più asciutta
        c = mescola(c, smooth(-0.1, 0.4, legno.celle(P, 0.2, 4117)) * smooth(-0.2, 0.3, Y), TIN["erba"] * 0.65, 0.55)   # il viottolo inerbito dietro
    else:
        c = np.repeat((TIN["erba"] * 0.72)[None], len(P), 0) * (0.85 + 0.2 * cel[:, None])
        c = mescola(c, smooth(0.2, 0.7, cel2), TIN["erba_secca"], 0.35)
        if DOVE == "riva_del_fiume":
            c = mescola(c, smooth(-0.3, -0.9, Y), TIN["ghiaia"] * 0.85, 0.8)
            c = mescola(c, smooth(-1.0, -1.3, Y), TIN["fango"], 0.7)
    for (bx, by, br) in BAGNA:                                                               # terra bagnata dalle gocce, orlo sfrangiato
        d = np.hypot(X - bx, (Y - by) * 1.6) * (1 + 0.3 * legno.celle(P, 0.05, 4119))
        c = mescola(c, smooth(br, br * 0.4, d), c * 0.55, 0.85)
    return c
def colore_opaco(o):
    m = legno._mat_colore(o.name + "_opaco", Roughness=0.96) if hasattr(legno, "_mat_colore") else None
    if m is not None and o.data.materials: o.data.materials[0] = m

def terreno():
    passo = 0.01
    xs = np.arange(GX0, GX1 + 1e-6, passo); ys = np.arange(GY0, GY1 + 1e-6, passo)
    X, Y = np.meshgrid(xs, ys, indexing="ij"); Z = quota(X, Y)
    bm = griglia_pts(np.stack([X, Y, Z], -1))
    for f in bm.faces:
        if f.normal[2] < 0: f.normal_flip()
    # collisore della stoffa: lo stesso terreno a maglia da 3 cm (a 1 cm, 100 mila vertici, la caduta di un telo sul
    # prato durava più di un'ora); la stoffa sta 2,5 mm sopra, la differenza di quota fra le due maglie è sotto il mm
    xc = np.arange(GX0, GX1 + 1e-6, 0.03); yc = np.arange(GY0, GY1 + 1e-6, 0.03)
    Xc, Yc = np.meshgrid(xc, yc, indexing="ij"); bc = griglia_pts(np.stack([Xc, Yc, quota(Xc, Yc)], -1)); bc.normal_update()
    for f in bc.faces:
        if f.normal[2] < 0: f.normal_flip()
    SOST.append(arrays(bc)); bc.free()
    pezzo("terreno", bm, 0.004, 2, smusso=0.0, spigoli=0.0, materia="terra", colore=TER[0], foglio=0.012, extra=colore_terreno, posa=lambda P: mondo(P - np.array([0, 0, 0.012])))

def zq(x, y): return float(quota(np.array([[x]]), np.array([[y]]))[0, 0])

IMPR = []
def impronta(nome, cx, cy, r, *parti):
    """Foglio fitto (3,4 mm) che segue il terreno attorno a un piede: il controllo dei contatti misura vertice a vertice."""
    xs = np.arange(cx - r, cx + r + 1e-6, 0.0034); ys = np.arange(cy - r, cy + r + 1e-6, 0.0034)
    X, Y = np.meshgrid(xs, ys, indexing="ij"); Z = quota(X, Y) + 0.0008
    bm = griglia_pts(np.stack([X, Y, Z], -1))
    for f in bm.faces:
        if f.normal[2] < 0: f.normal_flip()
    pezzo(nome, bm, 0.004, 2, smusso=0.0, spigoli=0.0, materia="terra", colore=TER[0], foglio=0.0006, extra=colore_terreno, posa=mondo)
    unisci(nome, "terreno")
    for p in parti: unisci(p, nome)

# ---------------------------------------------------------------- erba e sassi (carte di fili, non pelle di quote)
def erba(n, zona, nome="piante_erba", alta=(0.04, 0.12), secca=0.3, seme=4201):
    """Ciuffi di fili d'erba: ogni filo è una striscia stretta e piegata (tre segmenti); i ciuffi stanno a grappoli."""
    rg = np.random.default_rng(seme); bm = bmesh.new(); cols = []
    centri = []
    while len(centri) < n:
        x, y = rg.uniform(GX0 + 0.05, GX1 - 0.05), rg.uniform(GY0 + 0.05, GY1 - 0.05)
        if zona(x, y): centri.append((x, y))
    for (x, y) in centri:
        z0 = zq(x, y) - 0.0015; fili = int(rg.integers(5, 14)); h0 = rg.uniform(*alta)
        for _ in range(fili):
            ang = rg.uniform(0, 6.28); incl = rg.uniform(0.1, 0.7); h = h0 * rg.uniform(0.6, 1.2); w = rg.uniform(0.002, 0.0045)
            dx, dy = math.cos(ang), math.sin(ang); px, py = -dy, dx
            bx, by = x + rg.normal(0, 0.012), y + rg.normal(0, 0.012)
            vs = []
            for k, t in enumerate((0.0, 0.35, 0.7, 1.0)):
                bend = incl * t ** 1.6; ww = w * (1 - t * 0.9)
                cx = bx + dx * bend * h; cy = by + dy * bend * h; cz = z0 + h * t * (1 - 0.35 * incl * t)
                vs.append((bm.verts.new((cx - px * ww, cy - py * ww, cz)), bm.verts.new((cx + px * ww, cy + py * ww, cz))))
            for k in range(3): bm.faces.new((vs[k][0], vs[k][1], vs[k + 1][1], vs[k + 1][0]))
    bm.normal_update()
    def col(P, N, c):
        t = smooth(0.0, 0.12, P[:, 2] - np.array([zq(a, b) for a, b in zip(P[::max(1, len(P) // 4000), 0], P[::max(1, len(P) // 4000), 1])]).mean())
        base = np.repeat((TIN["erba"] * 0.8)[None], len(P), 0) * (0.8 + 0.3 * legno.celle(P, 0.04, seme + 1)[:, None])
        base = mescola(base, smooth(0.0, 0.6, legno.celle(P, 0.3, seme + 2)), TIN["erba_secca"], secca)
        return base * (0.7 + 0.3 * t[:, None] if np.ndim(t) else 1.0)
    pezzo(nome, bm, 0.0015, 2, smusso=0.0, spigoli=0.0, materia="terra", colore=TIN["erba"], foglio=0.0006, extra=col, posa=mondo)
    impronta(nome + "_radici", centri[0][0], centri[0][1], 0.05, nome)

def sasso_bm(cx, cy, r, rg, piatto=0.55):
    """Sasso: involucro convesso di punti a caso, facce rotte, spigoli consumati appena (come i ciottoli di campo)."""
    from scipy.spatial import ConvexHull
    p = rg.normal(size=(40, 3)); p /= np.linalg.norm(p, axis=1)[:, None]; p *= rg.uniform(0.8, 1.0, (40, 1))
    p *= np.array([r * rg.uniform(0.9, 1.3), r * rg.uniform(0.7, 1.0), r * piatto]); h = ConvexHull(p)
    bm = bmesh.new(); vv = [bm.verts.new(tuple(q + np.array([cx, cy, zq(cx, cy) + r * piatto * 0.55]))) for q in p]
    for s in h.simplices:
        try: bm.faces.new([vv[i] for i in s])
        except ValueError: pass
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=1, use_grid_fill=True)
    return bm

# ---------------------------------------------------------------- sostegni
Z_APP = []           # tratti dove si appende: (x0, x1, quota(x), raggio, y, nome)
def corda_fra_pali():
    """Due pali piantati (rami scortecciati, un po' storti) e la corda tesa con la sua freccia, legata con tre giri e un nodo."""
    hp = RR.uniform(1.65, 1.95); xs = (-S / 2, S / 2); ys = [RR.normal(0, 0.03) for _ in xs]
    teste = []
    for k, (x, y) in enumerate(zip(xs, ys)):
        tilt = np.array([RR.normal(0, 0.03) - 0.025 * (1 if x < 0 else -1), RR.normal(0, 0.02), 0])   # i pali tirati dalla corda pendono un poco verso il centro
        p0 = np.array([x, y, zq(x, y) - 0.25]); p1 = p0 + np.array([0, 0, hp + 0.25]) + tilt * hp
        bm, C = palo_bm(p0, p1, 0.05, 0.04, seme=int(SEME_P) + 31 + k)
        pezzo(f"palo_{k + 1}", bm, 0.004, 2, smusso=0.0, spigoli=0.0, colore=TIN["bruno_noce"] * 0.0 + lin((0.55, 0.47, 0.38)),
              locale=lambda P, N: P + N * (0.0015 * legno.celle(P * [1, 1, 0.2], 0.02, 4301 + k))[:, None], extra=lambda P, N, c, k=k: colore_scorza(P, N, c, 4303 + k), posa=mondo)
        impronta(f"impronta_palo_{k + 1}", x, y, 0.09, f"palo_{k + 1}")
        teste.append(C[-1] - np.array([0, 0, 0.08]))
    a, b = teste; L_ = np.linalg.norm(b - a); freccia = L_ * RR.uniform(0.03, 0.055)
    t = np.linspace(0, 1, int(L_ / 0.004)); C = a[None] + (b - a)[None] * t[:, None]; C[:, 2] -= 4 * freccia * t * (1 - t)
    # la corda parte dal lato del palo: tre giri attorno e il capo libero che pende
    rc = 0.0065
    bm = tubo(C, rc, 10, chiudi=True); sost_add(tubo(C, rc * 0.92, 10))
    pezzo("corda", bm, 0.0018, 0, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["corda_canapa"], posa=mondo,
          extra=lambda P, N, c: c * (0.8 + 0.2 * np.abs(np.sin((P[:, 0] * 3 + P[:, 2]) * 600)))[:, None])
    for k, (q, sgn) in enumerate(((a, 1), (b, -1))):
        rp = 0.046; pts = []
        for i in range(3 * 36):
            f = i / 36 * 2 * math.pi; pts.append(q + np.array([rp * math.cos(f) - sgn * 0.0, rp * math.sin(f), 0.012 * (i / 36) - 0.012]))
        pts = np.array(pts); coda = [pts[-1], pts[-1] + np.array([0, -0.06, -0.08]), pts[-1] + np.array([sgn * 0.02, -0.07, -0.2])]
        pezzo(f"giri_corda_{k + 1}", tubo(np.r_[pts, fitto(coda, 0.004)], rc, 8), 0.0018, 0, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["corda_canapa"], posa=mondo,
              extra=lambda P, N, c: c * (0.8 + 0.2 * np.abs(np.sin((P[:, 2]) * 700)))[:, None])
        unisci(f"giri_corda_{k + 1}", f"palo_{k + 1}"); unisci("corda", f"giri_corda_{k + 1}")
    difetto("sostegno", f"corda di canapa fra due pali di ramo alti {hp:.2f} m, luce {L_:.2f} m, freccia {freccia * 100:.0f} cm", "sostegno della scheda: corda fra due pali")
    def zc(x): tt = np.clip((x - a[0]) / (b[0] - a[0]), 0, 1); return a[2] + (b[2] - a[2]) * tt - 4 * freccia * tt * (1 - tt), a[1] + (b[1] - a[1]) * tt
    Z_APP.append((a[0] + 0.12, b[0] - 0.12, zc, rc, "corda"))

def pertica_su_forcelle():
    """Due forcelle di ramo piantate (il ramo a Y) e la pertica scortecciata che ci posa dentro."""
    hp = RR.uniform(1.45, 1.75); xs = (-S / 2 + 0.1, S / 2 - 0.1); rpe = RR.uniform(0.022, 0.03); fork = []
    for k, x in enumerate(xs):
        y = RR.normal(0, 0.03); p0 = np.array([x, y, zq(x, y) - 0.25]); p1 = np.array([x + RR.normal(0, 0.03), y, zq(x, y) + hp])
        bm, C = palo_bm(p0, p1, 0.048, 0.042, seme=int(SEME_P) + 41 + k); top = C[-1]
        for s, nm in ((1, "a"), (-1, "b")):                       # i due rebbi della forcella
            q1 = top + np.array([0.0, s * 0.015, -0.01]); q2 = top + np.array([0.0, s * 0.07, 0.16])
            bm2, _ = palo_bm(q1, q2, 0.03, 0.02, giri=10, nodi=False, seme=int(SEME_P) + 47 + k * 3 + (s > 0))
            pezzo(f"rebbio_{k + 1}{nm}", bm2, 0.003, 2, smusso=0.0, spigoli=0.0, colore=lin((0.52, 0.45, 0.36)), extra=lambda P, N, c, k=k: colore_scorza(P, N, c, 4313 + k), posa=mondo)
            unisci(f"rebbio_{k + 1}{nm}", f"forcella_{k + 1}")
        pezzo(f"forcella_{k + 1}", bm, 0.004, 2, smusso=0.0, spigoli=0.0, colore=lin((0.52, 0.45, 0.36)), extra=lambda P, N, c, k=k: colore_scorza(P, N, c, 4311 + k), posa=mondo)
        impronta(f"impronta_forcella_{k + 1}", x, y, 0.09, f"forcella_{k + 1}")
        fork.append(top + np.array([0, 0, rpe + 0.005]))
    a, b = fork; a = a + np.array([-0.18, 0, 0]); b = b + np.array([0.18, 0, 0])
    bm, C = palo_bm(a, b, rpe * 1.08, rpe, giri=16, seme=int(SEME_P) + 49)
    sost_add(palo_bm(a, b, rpe * 1.02, rpe * 0.95, giri=16, nodi=False, seme=int(SEME_P) + 49)[0])
    pezzo("pertica", bm, 0.003, 0, smusso=0.0, spigoli=0.0, colore=lin((0.6, 0.52, 0.42)), extra=lambda P, N, c: colore_scorza(P, N, c, 4315), posa=mondo)
    for k in (1, 2): unisci("pertica", f"rebbio_{k}a", f"rebbio_{k}b")
    difetto("sostegno", f"pertica di {rpe * 200:.0f} cm su due forcelle di ramo alte {hp:.2f} m", "sostegno della scheda: pertica su forcelle")
    def zp(x): tt = np.clip((x - a[0]) / (b[0] - a[0]), 0, 1); return a[2] + (b[2] - a[2]) * tt, a[1] + (b[1] - a[1]) * tt
    Z_APP.append((xs[0] + 0.12, xs[1] - 0.12, zp, rpe, "pertica"))

def staccionata():
    """Staccionata di pali e traverse spaccate (mezzi tronchi), legate o inchiodate ai pali; i panni a cavallo di quella alta."""
    npal = max(2, int(round(S / 1.4)) + 1); xs = np.linspace(-S / 2, S / 2, npal); hp = RR.uniform(1.0, 1.2)
    pali = []
    for k, x in enumerate(xs):
        y = RR.normal(0, 0.015); p0 = np.array([x, y, zq(x, y) - 0.2]); p1 = np.array([x + RR.normal(0, 0.02), y + RR.normal(0, 0.02), zq(x, y) + hp + RR.uniform(0.04, 0.1)])
        bm, _ = palo_bm(p0, p1, 0.055, 0.045, seme=int(SEME_P) + 61 + k)
        pali.append(np.array([v.co[:] for v in bm.verts]))
        pezzo(f"palo_{k + 1}", bm, 0.004, 2, smusso=0.0, spigoli=0.0, colore=lin((0.5, 0.44, 0.37)), extra=lambda P, N, c, k=k: colore_scorza(P, N, c, 4321 + k), posa=mondo)
        impronta(f"impronta_palo_{k + 1}", x, y, 0.09, f"palo_{k + 1}")
    for j, zt in enumerate((hp - 0.04, hp * 0.5)):
        # traversa spaccata: mezzo tronco, faccia piana verso il basso o verso dietro, appoggiata davanti ai pali
        rt = 0.04 if j == 0 else 0.035
        # la faccia piana della traversa segue la faccia davanti di ogni palo all'altezza della traversa (i pali sono
        # storti di qualche cm): fra un palo e l'altro va dritta, sul palo affonda di 5 mm nella scorza
        fx, fy = [], []
        for Vp in pali:                                                  # misurata sui vertici veri del palo
            bz = Vp[np.abs(Vp[:, 2] - zt) < 0.03]; bz = bz[np.abs(bz[:, 0] - np.median(bz[:, 0])) < 0.015]
            fx.append(float(np.median(bz[:, 0]))); fy.append(float(bz[:, 1].min()) + 0.005)
        if j == 0: TR1 = (list(fx), list(fy))
        n = int((S + 0.3) / 0.02); xx = np.linspace(-S / 2 - 0.15, S / 2 + 0.15, n)
        bm = bmesh.new(); rings = []
        for i, x in enumerate(xx):
            yt = float(np.interp(x, fx, fy))
            cz = zt + 0.01 * math.sin(i * 0.05 + j) - 0.006 * (x / S) ** 2; ring = []
            for f in np.linspace(-math.pi / 2, math.pi / 2, 9):
                r = rt * (1 + 0.04 * math.sin(f * 5 + i * 0.3))
                ring.append(bm.verts.new((x, yt - r * math.cos(f) * 0.9, cz + r * math.sin(f))))
            rings.append(ring)
        for i in range(n - 1):
            for k in range(8): bm.faces.new((rings[i][k], rings[i + 1][k], rings[i + 1][k + 1], rings[i][k + 1]))
            bm.faces.new((rings[i][8], rings[i + 1][8], rings[i + 1][0], rings[i][0]))
        bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1]); bm.normal_update()
        if j == 0: sost_add(bm.copy())
        pezzo(f"traversa_{j + 1}", bm, 0.004, 0, smusso=0.0, spigoli=0.002, colore=lin((0.6, 0.53, 0.44)), posa=mondo,
              locale=lambda P, N: P + N * (0.0025 * legno.celle(P * [0.15, 1, 1], 0.015, 4331 + j))[:, None],
              extra=lambda P, N, c: mescola(c * (0.85 + 0.15 * np.abs(np.sin(P[:, 0] * 260 + 3 * legno.celle(P, 0.05, 4333)))[:, None]), smooth(0.2, 0.7, legno.celle(P, 0.2, 4335)), lin((0.43, 0.42, 0.4)), 0.6))
        for k in range(npal): unisci(f"traversa_{j + 1}", f"palo_{k + 1}")
    difetto("sostegno", f"staccionata di {npal} pali con due traverse spaccate, alta {hp:.2f} m", "sostegno della scheda: staccionata")
    Z_APP.append((-S / 2 + 0.05, S / 2 - 0.05, lambda x: (hp - 0.04 + 0.01 * math.sin((x + S / 2 + 0.15) / 0.02 * 0.05) - 0.006 * (x / S) ** 2, float(np.interp(x, *TR1)) - 0.003), 0.0405, "traversa_1"))   # mezzo tronco: centro sulla faccia piana dietro

SIEPE = {}
def siepe():
    """Siepe di biancospino e nocciolo: un corpo fitto (la massa scura dentro), rami che ne escono e foglie a carte sopra.
    I panni ci cadono sopra aperti e restano impigliati nei rametti."""
    Lh = S + 0.6; Hh = RR.uniform(0.95, 1.35); Dh = RR.uniform(0.55, 0.85); yc = 0.15
    nu, nv = int(Lh / 0.025), 64
    th = np.linspace(0, math.pi, nv); xs = np.linspace(-Lh / 2, Lh / 2, nu)
    P = np.zeros((nu, nv, 3))
    for i, x in enumerate(xs):
        e = smooth(0.0, 0.25, Lh / 2 - abs(x)) * 0.6 + 0.4
        for j, t in enumerate(th):
            bump = 1 + 0.12 * legno.celle(np.array([[x, t * 0.3, 0]]), 0.25, 4401)[0] + 0.05 * legno.celle(np.array([[x, t * 0.3, 0]]), 0.07, 4403)[0]
            yy = yc - math.cos(t) * Dh / 2 * bump * e; zz = math.sin(t) ** 0.8 * Hh * bump * (0.75 + 0.25 * e)
            P[i, j] = [x, yy, zq(x, yy) + zz - 0.03 if 0 < j < nv - 1 else zq(x, yy) + 0.0008]   # la prima e l'ultima fila poggiano sull'impronta
    # la maglia della siepe è fitta (passo ~4 mm per 7 mm), il collisore della stoffa resta quello rado: i capi piccoli
    # appoggiati sopra devono avere vertici della siepe vicini, altrimenti il controllo li dà staccati
    bm = griglia_pts(stoffa.infittisci(P, 6))
    Nn = stoffa.normali(P); asse = np.stack([P[..., 0], np.full(P.shape[:2], yc), P[..., 2] * 0 + zq(0, yc) - 0.03], -1)
    Nn = Nn * np.sign(np.sum(Nn * (P - asse), -1, keepdims=True) + 1e-9)
    sost_add(griglia_pts(P + Nn * 0.0205))                # i panni cadono sulla pelle esterna del corpo (che ha 2 cm di spessore)
    pezzo("siepe", bm, 0.006, 2, smusso=0.0, spigoli=0.0, materia="terra", colore=TIN["verde_scuro"] * 0.5, foglio=0.02, posa=mondo,
          extra=lambda P_, N, c: mescola(c * (0.6 + 0.6 * smooth(-0.6, 0.8, legno.celle(P_, 0.06, 4405)))[:, None], smooth(0.4, 0.0, P_[:, 2]), lin((0.12, 0.09, 0.06)), 0.6))
    i0 = nu // 2; dz_ = np.abs(P[i0, :nv // 2, 2] - np.array([zq(P[i0, j, 0], P[i0, j, 1]) for j in range(nv // 2)]))
    j0 = int(np.argmin(dz_)); q_ = P[i0, j0] + Nn[i0, j0] * 0.01                 # dove la siepe esce dalla terra, a metà spessore
    impronta("impronta_siepe", float(q_[0]), float(q_[1]), 0.12, "siepe")    # larga: la siepe entra nella terra lungo una linea storta
    SIEPE.update(P=P, Lh=Lh, Hh=Hh, Dh=Dh, yc=yc)
    Z_APP.append((-S / 2, S / 2, lambda x: (Hh, yc), 0.0, "siepe"))

def foglie_siepe(coperti):
    """Foglie a carte (foglia ovale piegata sulla nervatura) e rametti sulla pelle della siepe, non sotto i panni."""
    P = SIEPE["P"]; N = stoffa.normali(P); rg = np.random.default_rng(int(SEME_P) + 4411)
    nu, nv = P.shape[:2]; bm = bmesh.new(); bmr = bmesh.new(); nf = 0
    pts = P.reshape(-1, 3); nrm = N.reshape(-1, 3)
    if nrm[:, 2].mean() < 0: nrm = -nrm
    from scipy.spatial import cKDTree
    tc = cKDTree(coperti) if len(coperti) else None
    for _ in range(int(SIEPE["Lh"] * 7000)):
        k = int(rg.integers(0, len(pts))); p = pts[k]; n = nrm[k]
        if n[2] < -0.3 or p[2] < zq(p[0], p[1]) + 0.05: continue
        if tc is not None and (tc.query(p)[0] < 0.06 or tc.query(p + n * 0.05)[0] < 0.06): continue
        lo = rg.uniform(0.025, 0.05); la = lo * rg.uniform(0.45, 0.65)
        t1 = np.cross(n, rg.normal(size=3)); t1 /= np.linalg.norm(t1) + 1e-9; t2 = np.cross(n, t1)
        base = p + n * rg.uniform(-0.02, 0.035)
        vs = []
        for s in np.linspace(0, 1, 4):
            w = la * math.sin(math.pi * min(0.98, max(0.02, s))) ** 0.8 / 2
            c = base + t1 * lo * s + n * (0.25 * lo * s * s)
            vs.append((bm.verts.new(tuple(c - t2 * w + n * w * 0.3)), bm.verts.new(tuple(c)), bm.verts.new(tuple(c + t2 * w + n * w * 0.3))))
        for i in range(3):
            bm.faces.new((vs[i][0], vs[i + 1][0], vs[i + 1][1], vs[i][1])); bm.faces.new((vs[i][1], vs[i + 1][1], vs[i + 1][2], vs[i][2]))
        nf += 1
    for _ in range(int(SIEPE["Lh"] * 40)):                                                     # rametti che escono dalla siepe
        k = int(rg.integers(0, len(pts))); p = pts[k]; n = nrm[k]
        if n[2] < -0.2: continue
        d = n + rg.normal(0, 0.4, 3); d /= np.linalg.norm(d); Lr = rg.uniform(0.08, 0.22)
        c = [p - n * 0.03, p + d * Lr * 0.5, p + d * Lr + rg.normal(0, 0.02, 3)]
        tubo_in(bmr, fitto(c, 0.01), np.linspace(0.004, 0.0015, len(fitto(c, 0.01))), 5)
    bm.normal_update(); bmesh.ops.recalc_face_normals(bmr, faces=bmr.faces)
    pezzo("piante_foglie_siepe", bm, 0.0015, 2, smusso=0.0, spigoli=0.0, materia="terra", colore=TIN["verde_erba"], foglio=0.0006, posa=mondo,
          extra=lambda P_, N_, c: np.repeat(TIN["verde_scuro"][None], len(P_), 0) * (0.65 + 0.55 * smooth(-0.8, 0.9, legno.celle(P_, 0.03, 4413)))[:, None] * (0.8 + 0.3 * smooth(0.3, 1.3, P_[:, 2]))[:, None])
    pezzo("rametti_siepe", bmr, 0.0015, 2, smusso=0.0, spigoli=0.0, colore=lin((0.3, 0.24, 0.18)), posa=mondo)
    unisci("piante_foglie_siepe", "siepe"); unisci("rametti_siepe", "siepe")
    difetto("siepe", f"siepe alta {SIEPE['Hh']:.2f} m: corpo fitto, {nf} foglie a carte e rametti che bucano fuori", "sostegno della scheda: siepe")

# ---------------------------------------------------------------- sagome dei capi (maschere nella griglia della stoffa)
def misure_capo(capo, rg):
    """(L lungo il sostegno, W da un orlo all'altro passando sopra il sostegno) in metri e la maschera dei quadrati tenuti."""
    if capo == "lenzuolo": return rg.uniform(1.7, 2.3), rg.uniform(1.3, 1.8)
    if capo == "tovaglia_o_telo": return rg.uniform(1.1, 1.7), rg.uniform(0.8, 1.2)
    if capo == "asciugamano_o_pezza": return rg.uniform(0.35, 0.7), rg.uniform(0.4, 0.8)
    if capo == "grembiule": return rg.uniform(0.6, 0.8), rg.uniform(0.7, 0.9)
    if capo == "calze_e_fasce": return rg.uniform(0.08, 0.14), rg.uniform(0.9, 1.5)
    if capo == "camicia": return rg.uniform(1.15, 1.45), rg.uniform(1.4, 1.8)     # larghezza a maniche aperte, lunghezza piegata in vita
    if capo == "braghe": return rg.uniform(0.5, 0.62), rg.uniform(1.4, 1.8)
    return 0.6, 0.6
def maschera(capo, U, V, L, W, rg):
    """Quadrati da tenere (nu-1, nv-1). Camicia piatta: corpo largo 0,55-0,65 m al centro di L, maniche tutto L in alto (v
    vicino alla metà, dove passa la spalla), collo a fessura. Braghe: fascia in vita lungo v al centro, due gambe ai capi."""
    uc = (U[:-1, :-1] + U[1:, 1:]) / 2; vc = (V[:-1, :-1] + V[1:, 1:]) / 2; t = np.ones(uc.shape, bool)
    if capo == "camicia":
        corpo = rg.uniform(0.55, 0.66); manica = rg.uniform(0.22, 0.28)
        # appesa per le spalle (la spalla sul sostegno, maniche lungo la corda) o per l'orlo (spalle in basso, maniche che pendono)
        sp = W * rg.uniform(0.44, 0.5) if rg.random() < 0.5 else manica / 2 + 0.03
        dentro_corpo = np.abs(uc - L / 2) < corpo / 2
        dentro_maniche = np.abs(vc - sp) < manica / 2 * (1 - 0.25 * np.abs(uc - L / 2) / (L / 2))              # le maniche si stringono al polso
        t = dentro_corpo | dentro_maniche
        collo = (np.abs(uc - L / 2) < 0.012) & (vc > sp - 0.11) & (vc < sp + 0.02)                             # scollo a fessura sul davanti
        collo |= (np.hypot(uc - L / 2, (vc - sp) * 1.3) < 0.07) & (vc < sp + 0.005) & (vc > sp - 0.09)
        spacchi = (np.abs(np.abs(uc - L / 2) - corpo / 2 + 0.004) < 0.009) & ((vc < 0.16) | (vc > W - 0.16))   # spacchi laterali dell'orlo
        t &= ~collo & ~spacchi
    elif capo == "braghe":
        vita = rg.uniform(0.18, 0.26); gamba = L * 0.46
        gambe = (np.abs(uc - L * 0.25) < gamba / 2) | (np.abs(uc - L * 0.75) < gamba / 2)
        cavallo = np.abs(vc - W / 2) < vita / 2 + 0.12 * (1 - np.abs(uc - L / 2) / (L / 2))
        t = gambe | cavallo
    elif capo == "grembiule":
        petto = rg.uniform(0.0, 1.0) < 0.4
        if petto: t = ~((np.abs(uc - L / 2) > 0.14) & (vc > W * 0.72))
    elif capo == "calze_e_fasce" and rg.random() < 0.5:                                                      # calza: piede ai due capi (piegata sul sostegno)
        piede = (vc < 0.2) | (vc > W - 0.2); t = ~(piede & (uc > L * 0.95))
    return t

# ---------------------------------------------------------------- simulazione con la sagoma (copia di stoffa.simula con la maschera e il vento)
def simula_sagoma(P0, tieni, fermi, materiale, fotogrammi=50, arriva=20, distanza=0.0025, vento=(0.0, 0.0), scala=None, autoc=False, sostegni=None):
    """Come stoffa.simula ma tiene solo i quadrati della maschera (camicie, braghe, strappi) e mette il vento nella gravità
    (componente orizzontale): i punti senza quadrati restano fuori dalla stoffa."""
    M = dict(stoffa.MATERIALI[materiale]); M.update(scala or {})
    nu, nv = P0.shape[:2]
    sc = bpy.data.scenes.new("_caduta"); sc.frame_start = 1; sc.frame_end = fotogrammi; sc.gravity = (vento[0], vento[1], -9.81)
    oggetti = []
    for k, (V_, F_) in enumerate(SOST if sostegni is None else sostegni):
        o = stoffa._maglia(sc, V_, F_, f"_sostegno{k}"); o.modifiers.new("urto", "COLLISION")
        o.collision.thickness_outer = distanza * 0.6; o.collision.cloth_friction = M.get("attrito", 10); o.collision.damping = 0.6; oggetti.append(o)
    F = [(i * nv + j, (i + 1) * nv + j, (i + 1) * nv + j + 1, i * nv + j + 1) for i in range(nu - 1) for j in range(nv - 1) if tieni is None or tieni[i, j]]
    st_o = stoffa._maglia(sc, P0.reshape(-1, 3), F, "_stoffa"); oggetti.append(st_o)
    if fermi:
        vg = st_o.vertex_groups.new(name="fermi"); vg.add([i * nv + j for (i, j) in fermi], 1.0, "REPLACE")
        st_o.shape_key_add(name="base"); kk = st_o.shape_key_add(name="arrivo")
        for (i, j), q in fermi.items():
            if q is not None: kk.data[i * nv + j].co = tuple(map(float, q))
        kk.value = 0; kk.keyframe_insert("value", frame=1); kk.value = 1; kk.keyframe_insert("value", frame=max(2, arriva))
    cl = st_o.modifiers.new("stoffa", "CLOTH"); s = cl.settings
    cella = float(np.median(np.linalg.norm(np.diff(P0, axis=0), axis=-1)))
    s.quality = 6; s.mass = M["massa"] * (cella / 0.02) ** 2; s.tension_stiffness = M["tensione"]; s.compression_stiffness = M["tensione"]
    s.shear_stiffness = M["taglio"]; s.bending_stiffness = M["flessione"]; s.air_damping = M["aria"]
    s.bending_damping = M.get("smorza_flessione", 0.5); s.tension_damping = M.get("smorza", 8); s.compression_damping = M.get("smorza", 8); s.shear_damping = M.get("smorza", 8)
    if fermi: s.vertex_group_mass = "fermi"; s.pin_stiffness = 5
    cs = cl.collision_settings; cs.distance_min = distanza; cs.collision_quality = 4; cs.friction = 5; cs.use_self_collision = autoc
    if autoc: cs.self_distance_min = distanza * 0.8; cs.self_friction = 5
    cl.point_cache.frame_start = 1; cl.point_cache.frame_end = fotogrammi
    for f in range(1, fotogrammi + 1): sc.frame_set(f)
    dg = sc.view_layers[0].depsgraph; ev = st_o.evaluated_get(dg); me = ev.to_mesh()
    P = np.array([v.co[:] for v in me.vertices], float) @ np.array(st_o.matrix_world)[:3, :3].T + np.array(st_o.matrix_world)[:3, 3]
    ev.to_mesh_clear()
    for o in oggetti:
        m = o.data; bpy.data.objects.remove(o, do_unlink=True)
        if m.users == 0: bpy.data.meshes.remove(m)
    bpy.data.scenes.remove(sc)
    return P.reshape(nu, nv, 3)

# ---------------------------------------------------------------- disegno, usura e bagnato sulla stoffa (coordinate u, v in metri)
def strappo_a_L(U, V, L, W, rg):
    """Strappo a tre punte lungo il filo (come nella tela vera): due tagli ad angolo retto, frastagliati di un filo."""
    u0, v0 = rg.uniform(0.25, 0.75) * L, rg.uniform(0.2, 0.45) * W; a, b = rg.uniform(0.06, 0.16), rg.uniform(0.05, 0.12)
    su, sv = rg.choice([-1, 1]), rg.choice([-1, 1])
    return (u0, v0, a * su, b * sv)
def taglio(U, V, st, cella):
    u0, v0, a, b = st; uc = (U[:-1, :-1] + U[1:, 1:]) / 2; vc = (V[:-1, :-1] + V[1:, 1:]) / 2
    j1 = (np.abs(vc - v0) < cella * 0.6) & ((uc - u0) * np.sign(a) >= 0) & ((uc - u0) * np.sign(a) <= abs(a))
    j2 = (np.abs(uc - u0) < cella * 0.6) & ((vc - v0) * np.sign(b) >= 0) & ((vc - v0) * np.sign(b) <= abs(b))
    return j1 | j2

def disegno_capo(u, v, L, W, base, capo, tinta, usura, toppe, strappi, bagn, rg_seed):
    """Colore e rilievo del capo: filo del telaio a mano, orli ripiegati con la cucitura, righe sui capi delle tovaglie,
    consumo agli orli (e a gomiti/ginocchia), toppe con l'orlo e i punti grossi, alone del bagnato verso l'orlo basso."""
    n = len(u); c = np.repeat(base[None], n, 0); rel = np.zeros(n)
    grosso = FIB in ("canapa", "lana")
    fu = np.abs(np.sin(v * (160 if grosso else 300) + 3 * legno.celle(np.c_[u * 0, v, u * 0], 0.02, rg_seed)))
    fv = np.abs(np.sin(u * (160 if grosso else 300) + 3 * legno.celle(np.c_[u, u * 0, u * 0], 0.02, rg_seed + 1)))
    sl = smooth(0.985, 1.0, fu) + smooth(0.985, 1.0, fv)                        # fili più grossi qua e là (filato a mano)
    c = c * (1 - (0.07 if grosso else 0.04) * sl[:, None]) * (0.96 + 0.06 * legno.celle(np.c_[u, v, u * 0], 0.12, rg_seed + 2))[:, None]
    du_ = np.minimum(u, L - u); dv_ = np.minimum(v, W - v); bordo = np.minimum(du_, dv_)
    orlo = bordo < 0.01; c = mescola(c, orlo, c * 0.86, 1.0); rel += 0.0011 * orlo
    cuc = np.abs(bordo - 0.009) < 0.0013; c = mescola(c, cuc, c * 0.72, 0.6)
    if capo == "tovaglia_o_telo" and tinta != "naturale_grezzo" and LUS >= 0.2:          # righe di guado ai capi (tovaglie «di Perugia», più povere)
        s = du_ - 0.07; bande = ((s > 0) & (s < 0.014)) | ((s > 0.024) & (s < 0.03))
        c = mescola(c, bande, TIN["guado"] * 0.9, 0.85)
    if usura > 0:
        cons = smooth(0.05, 0.0, bordo) * smooth(-0.2, 0.6, legno.celle(np.c_[u, v, u * 0], 0.03, rg_seed + 3))
        if capo == "camicia":                                                        # gomiti e scollo consumati
            cons = np.maximum(cons, smooth(0.09, 0.02, np.hypot(np.abs(u - L / 2) - L * 0.34, v - W * 0.46)) * 0.8)
        if capo == "braghe":                                                         # ginocchia
            cons = np.maximum(cons, smooth(0.08, 0.02, np.hypot(np.minimum(np.abs(u - L * 0.25), np.abs(u - L * 0.75)), np.minimum(np.abs(v - W * 0.2), np.abs(v - W * 0.8)))) * 0.8)
        c = mescola(c, cons, np.minimum(c * 1.12 + 0.03, 1), 0.7 * usura)          # trama rada: più chiara (si vede la luce)
        rel -= 0.0004 * cons * usura
    for (tu, tv, lu, lv, altro) in toppe:
        m_ = (np.abs(u - tu) < lu) & (np.abs(v - tv) < lv)
        bd = m_ & ((np.abs(np.abs(u - tu) - lu) < 0.006) | (np.abs(np.abs(v - tv) - lv) < 0.006))
        punti = bd & (np.abs(((np.where(np.abs(np.abs(u - tu) - lu) < 0.006, v, u)) / 0.012) % 1 - 0.5) < 0.18)
        c = mescola(c, m_, altro, 0.92); c = mescola(c, bd, altro * 0.92, 0.7); c = mescola(c, punti, TIN["corda"] * 0.7, 0.75)
        rel += 0.0012 * m_ + 0.0012 * bd
    for st in strappi:                                                               # orlo dello strappo: fili tirati più scuri
        u0, v0, a, b = st
        d1 = np.where(((u - u0) * np.sign(a) >= 0) & ((u - u0) * np.sign(a) <= abs(a)), np.abs(v - v0), 9)
        d2 = np.where(((v - v0) * np.sign(b) >= 0) & ((v - v0) * np.sign(b) <= abs(b)), np.abs(u - u0), 9)
        c = mescola(c, smooth(0.02, 0.004, np.minimum(d1, d2)), c * 0.85, 0.6)
    if bagn > 0:
        c = c * (1 - 0.24 * bagn)                                                    # bagnato: più scuro
        basso = smooth(0.12, 0.0, dv_) if capo != "calze_e_fasce" else smooth(0.1, 0.0, dv_)
        c = mescola(c, basso, c * 0.85, 0.7 * bagn)                                 # l'orlo basso, dove scola l'acqua, ancora più scuro
    return c, rel

# ---------------------------------------------------------------- un capo che cade sul suo sostegno
STOFFE = []
def capo_cade(nome, capo, x_c, rg, appendi=None, a_terra=False, sopra_siepe=False, unisci_a=()):
    L, W = misure_capo(capo, rg)
    base, tinta = colore_fibra(capo, rg)
    doppio = capo in ("camicia", "braghe", "calze_e_fasce")
    cella = max(0.012, max(L, W) / 85); U, V = stoffa.griglia(L, W, cella)
    tieni = maschera(capo, U, V, L, W, rg)
    strappi = [strappo_a_L(U, V, L, W, rg)] if USURA == "strappato" and (capo != "calze_e_fasce") and rg.random() < 0.85 else []
    for st in strappi: tieni = tieni & ~taglio(U, V, st, cella)
    toppe = []
    if USURA == "rammendato_con_toppe" and capo != "calze_e_fasce":
        for k in range(1 + int(rg.random() < 0.45)):
            lu, lv = rg.uniform(0.04, 0.09), rg.uniform(0.035, 0.08)
            if capo == "camicia": tu, tv = L / 2 + rg.choice([-1, 1]) * L * 0.34, W * rg.uniform(0.4, 0.5)         # toppa al gomito
            elif capo == "braghe": tu, tv = rg.choice([L * 0.25, L * 0.75]), rg.choice([W * 0.2, W * 0.8])     # toppa al ginocchio
            else: tu, tv = rg.uniform(0.25, 0.75) * L, rg.uniform(0.2, 0.8) * W
            altro = (TIN["canapa"] if FIB != "canapa" else TIN["lino_grezzo"]) * 0.5 + base * 0.5      # tela diversa ma dello stesso bucato
            toppe.append((tu, tv, min(lu, L * 0.2), min(lv, W * 0.2), altro * rg.uniform(0.9, 1.05)))
    bagn = BAGNATO * (1.0 if capo != "asciugamano_o_pezza" else rg.uniform(0.3, 1.0))
    scala = {"massa": stoffa.MATERIALI[MAT_S]["massa"] * (1 + 0.9 * bagn) * (1.6 if doppio else 1.0),
             "flessione": stoffa.MATERIALI[MAT_S]["flessione"] * (1 - 0.5 * bagn) * (1.8 if doppio else 1.0)}
    vento = (0.0, -VF * rg.uniform(0.7, 1.2))
    if sopra_siepe: scala["attrito"] = 40.0     # sulla siepe i rametti trattengono la stoffa (senza, calze e pezze scivolano a terra)
    fermi = None
    if a_terra:                                                         # prato: cade piatta da poco sopra, con pieghe larghe
        yc = rg.uniform(-0.5, 0.4); ang = rg.normal(0, 0.12)
        cx = U - L / 2; cy = V - W / 2; X = x_c + cx * math.cos(ang) - cy * math.sin(ang); Y = yc + cx * math.sin(ang) + cy * math.cos(ang)
        # parte tutta sopra il prato (almeno 3 cm): un punto sotto il collisore viene spinto giù e trascina il telo attraverso
        Z = quota(X, Y) + np.clip(0.06 + 0.04 * legno.celle(np.c_[U.ravel(), V.ravel(), U.ravel() * 0], 0.5, int(rg.integers(1, 999))).reshape(U.shape), 0.03, 0.12)
        P0 = np.stack([X, Y, Z], -1); fot, arr = 35, 10
        vento = (0.0, 0.0)                                              # steso a terra e bagnato: il vento non lo trascina
    elif sopra_siepe:
        yc = SIEPE["yc"] + rg.normal(0, 0.05); ang = rg.normal(0, 0.1)
        cx = U - L / 2; cy = V - W / 2; X = x_c + cx * math.cos(ang) - cy * math.sin(ang); Y = yc + cx * math.sin(ang) + cy * math.cos(ang)
        P0 = np.stack([X, Y, np.full(X.shape, SIEPE["Hh"] + 0.25 + zq(x_c, yc))], -1); fot, arr = 55, 10
    else:
        x0a, x1a, zfun, rs, _ = appendi; zt, yt = zfun(x_c)
        if MODO == "annodato_per_un_capo" and capo not in ("lenzuolo",):
            # annodato per un capo: l'angolo stretto attorno alla corda, il resto pende in diagonale
            cx = U - L * 0.05; cy = V
            X = x_c + cx * 0.7; Y = yt + 0 * cx; Z = zt - rs - 0.004 - (cx * 0.3 + cy * 0.95)
            P0 = np.stack([X, np.full(X.shape, yt), Z], -1)
            I = np.argwhere((U < L * 0.08) & (V < W * 0.08))
            fermi = {(int(i), int(j)): None for i, j in I}; fot, arr = 50, 2
        else:
            sh = rg.uniform(-0.12, 0.12) * W if capo not in ("camicia",) else -W * rg.uniform(0.0, 0.06)
            r = rs + (0.0005 if capo == "calze_e_fasce" else 0.0019) + (0.0006 if doppio else 0.0)   # le calze, strette, aderiscono al sostegno
            s_ = V - W / 2 - sh; arco = math.pi * r
            y = np.where(s_ < -arco / 2, yt - r, np.where(s_ > arco / 2, yt + r, yt - r * np.cos(np.pi * (s_ + arco / 2) / arco)))
            z = np.where(np.abs(s_) <= arco / 2, zt + r * np.sin(np.pi * (s_ + arco / 2) / arco), zt - (np.abs(s_) - arco / 2))
            # il telo non scende dritto: le due falde si scostano appena (si vede la piega sul sostegno)
            y = y + np.sign(s_) * np.clip(np.abs(s_) - arco / 2, 0, None) * 0.04
            g = rg.uniform(0.06, 0.16) * (1.0 if capo not in ("calze_e_fasce",) else 0.0)
            ux = (U - L / 2) * (1 - g) + L * g * 0.12 * np.sin(U / L * math.pi * rg.integers(3, 7) + rg.uniform(0, 6)) / math.pi
            # il telo non è mai disteso pari: le falde partono un po' storte e mosse (pieghe diagonali dove scivola)
            z = z + 0.03 * legno.celle(np.c_[U.ravel(), V.ravel(), U.ravel() * 0], 0.25, int(rg.integers(1, 999))).reshape(U.shape) * np.clip(np.abs(s_) - arco / 2, 0, None)
            y = y + 0.06 * legno.celle(np.c_[U.ravel() + 3, V.ravel(), U.ravel() * 0], 0.3, int(rg.integers(1, 999))).reshape(U.shape) * np.clip(np.abs(s_) - arco / 2, 0, None)
            P0 = np.stack([ux + x_c, y, z], -1)
            I = np.argwhere(P0[..., 2] > zt + r * 0.7)
            fermi = {(int(i), int(j)): None for i, j in I}; fot, arr = 50, 2
    P = simula_sagoma(P0, tieni, fermi, MAT_S, fot, arr, distanza=0.0025, vento=vento, scala=scala, autoc=(capo == "lenzuolo" and VF > 0.5) or doppio)
    usati = np.zeros(P.shape[:2], bool); usati[:-1, :-1] |= tieni; usati[1:, :-1] |= tieni; usati[:-1, 1:] |= tieni; usati[1:, 1:] |= tieni
    if not usati.all():                                                   # i punti fuori sagoma cadono liberi: li riporto sul punto tenuto più vicino
        from scipy.ndimage import distance_transform_edt
        _, (ii, jj) = distance_transform_edt(~usati, return_indices=True); P = P[ii, jj]
    k = int(math.ceil(cella / 0.0045)); Pd = stoffa.infittisci(P, k); nu, nv = Pd.shape[:2]
    Ud, Vd = np.meshgrid(np.linspace(0, L, nu), np.linspace(0, W, nv), indexing="ij")
    td = np.repeat(np.repeat(tieni, k, 0), k, 1)[:nu - 1, :nv - 1]
    for st in strappi: td = td & ~taglio(Ud, Vd, st, L / (nu - 1))
    if CONS >= 0.6:                                                           # orlo sfilacciato: qualche quadratino dell'orlo che manca
        bu = np.minimum(np.arange(nu - 1), nu - 2 - np.arange(nu - 1))[:, None]; bv = np.minimum(np.arange(nv - 1), nv - 2 - np.arange(nv - 1))[None, :]
        td &= ~((np.minimum(bu, bv) == 0) & (rg.random((nu - 1, nv - 1)) < 0.1 * CONS))
    Nd = stoffa.normali(Pd)
    _, rel = disegno_capo(Ud.ravel(), Vd.ravel(), L, W, base, capo, tinta, CONS, toppe, strappi, bagn, int(SEME_P) + 11)
    gr = (legno.celle(np.c_[Ud.ravel(), Vd.ravel() * 3, Ud.ravel() * 0], 0.06, 4501) * 0.5) * (0.0012 if FIB == "lino" else 0.0008)   # piccole grinze
    Pd = Pd + ((rel + gr)[:, None] * Nd.reshape(-1, 3)).reshape(nu, nv, 3)
    bm = stoffa.bm_griglia(Pd, td)
    mp = stoffa.Mappa(Pd, Ud, Vd)
    def col(Pq, N, c, mp=mp):
        u, v = mp(Pq); ratio = np.clip(c / (np.mean(c, 0, keepdims=True) + 1e-6), 0.45, 1.35)
        cb, _ = disegno_capo(u, v, L, W, base, capo, tinta, CONS, toppe, strappi, bagn, int(SEME_P) + 11)
        cb = cb * (0.6 + 0.4 * ratio)                                         # le pieghe restano più scure
        cb = mescola(cb, smooth(0.1, 0.9, N[:, 2]) * (1 - bagn), np.minimum(cb * 1.08 + 0.02, 1), 0.3)   # sole sopra: appena più chiaro
        return cb
    sp = stoffa.MATERIALI[MAT_S]["spessore"] * (2.2 if doppio else 1.0)
    pezzo(nome, bm, 0.004, 2, smusso=0.0, spigoli=0.0, materia="tessuto", foglio=max(sp, 0.0012), extra=col, posa=mondo)
    if unisci_a: unisci(nome, *unisci_a)
    STOFFE.append((nome, Pd, Ud, Vd, td))
    if strappi: fili_strappo(nome, Pd, Ud, Vd, strappi, rg)
    if bagn > 0.6 and not a_terra: gocce(nome, Pd, td, rg)
    descr = capo.replace("_", " ") + f" di {FIB}" + (", bagnato" if bagn > 0.6 else (", mezzo asciutto" if bagn > 0.2 else ""))
    if toppe: descr += f", {len(toppe)} toppe"
    if strappi: descr += ", strappo a L"
    return descr, Pd

def fili_strappo(nome, Pd, U, V, strappi, rg):
    """Fili sfilati che pendono dall'orlo dello strappo (la trama tagliata lascia i fili dell'ordito liberi)."""
    from scipy.spatial import cKDTree
    t = cKDTree(np.c_[U.ravel(), V.ravel()]); bm = bmesh.new(); n = 0
    for (u0, v0, a, b) in strappi:
        for _ in range(int(rg.integers(6, 14))):
            if rg.random() < 0.5: uu, vv = u0 + np.sign(a) * rg.uniform(0, abs(a)), v0 + rg.choice([-1, 1]) * 0.006
            else: uu, vv = u0 + rg.choice([-1, 1]) * 0.006, v0 + np.sign(b) * rg.uniform(0, abs(b))
            _, i = t.query([uu, vv]); p = Pd.reshape(-1, 3)[i]
            c = [p, p + np.array([0, 0, -0.008]) + rg.normal(0, 0.003, 3), p + np.array([0, 0, -rg.uniform(0.015, 0.035)]) + rg.normal(0, 0.006, 3)]
            tubo_in(bm, fitto(c, 0.003), 0.0007, 4); n += 1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    pezzo(nome + "_fili", bm, 0.0008, 2, smusso=0.0, spigoli=0.0, materia="tessuto", colore=lin((0.75, 0.72, 0.64)), posa=mondo)
    unisci(nome + "_fili", nome)

def gocce(nome, Pd, td, rg):
    """Gocce che pendono dai punti più bassi dell'orlo (il bagnato scola lì) e la terra bagnata sotto."""
    pts = Pd[:-1, :-1][td]; low = pts[np.argsort(pts[:, 2])[:60]]
    bm = bmesh.new(); scelti = []
    for p in low:
        if any(np.linalg.norm(p - q) < 0.08 for q in scelti): continue
        scelti.append(p)
        if len(scelti) >= int(rg.integers(3, 8)): break
    for p in scelti:
        r = rg.uniform(0.0025, 0.004); g = bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=8, radius=r)
        for v in g["verts"]: v.co.z *= 1.35; v.co += __import__("mathutils").Vector((p[0], p[1], p[2] - r * 1.1))
        BAGNA.append((p[0], p[1], rg.uniform(0.08, 0.16)))
    pezzo(nome + "_gocce", bm, 0.0008, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["acqua"], posa=mondo)
    unisci(nome + "_gocce", nome)

# ---------------------------------------------------------------- fermi a terra del prato
def fermi_prato(nome, Pd, td, rg):
    """Sassi sugli angoli e a metà degli orli lunghi, oppure picchetti di legno infilati nell'orlo."""
    nu, nv = Pd.shape[:2]; angoli = [(0, 0), (nu - 1, 0), (0, nv - 1), (nu - 1, nv - 1), (nu // 2, 0), (nu // 2, nv - 1)]
    out = []
    for k, (i, j) in enumerate(angoli[:4 + int(rg.random() < 0.6) * 2]):
        i = min(max(i, 2), nu - 3); j = min(max(j, 2), nv - 3); p = Pd[i, j]
        if FERMI == "sassi":
            r = rg.uniform(0.035, 0.06); bm = sasso_bm(p[0], p[1], r, rg)
            bmesh.ops.translate(bm, vec=(0, 0, p[2] - zq(p[0], p[1]) - 0.004), verts=bm.verts)
            pezzo(f"{nome}_sasso_{k + 1}", bm, 0.003, 2, smusso=0.0, spigoli=0.002, materia="oggetto", colore=PIE[k % len(PIE)], posa=mondo,
                  extra=lambda P, N, c: mescola(c * (0.85 + 0.2 * legno.celle(P, 0.02, 4601))[:, None], smooth(0.0, -0.6, N[:, 2]), lin((0.2, 0.17, 0.12)), 0.5))
            unisci(f"{nome}_sasso_{k + 1}", nome)
        elif FERMI == "picchetti":
            q0 = p + np.array([0, 0, 0.05]); q1 = p - np.array([0, 0, 0.07]) + rg.normal(0, 0.01, 3)
            bm = tubo(fitto([q0, q1], 0.006), np.linspace(0.007, 0.002, len(fitto([q0, q1], 0.006))), 7)
            pezzo(f"{nome}_picchetto_{k + 1}", bm, 0.002, 2, smusso=0.0, spigoli=0.0, colore=lin((0.62, 0.54, 0.42)), posa=mondo)
            unisci(f"{nome}_picchetto_{k + 1}", nome)
        out.append(k)
    return len(out)

# ---------------------------------------------------------------- cesta del bucato e mastello
def cesta_bucato(xc, yc, rg):
    """Cesta ovale di vimini: fondo a raggiera, montanti, intreccio sopra e sotto i montanti (righe sfalsate), orlo a
    treccia di tre vimini e due manici ad arco; dentro un panno arrotolato e umido."""
    a, b, h = rg.uniform(0.28, 0.36), rg.uniform(0.2, 0.25), rg.uniform(0.2, 0.28); z0 = zq(xc, yc); nm = int(rg.integers(22, 30)) // 2 * 2
    bm = bmesh.new()
    def ov(t, z, s=1.0):
        e = 1 + 0.12 * z / h                                      # si apre verso l'alto
        return np.array([xc + a * e * s * math.cos(t), yc + b * e * s * math.sin(t), z0 + z])
    for m in range(nm):                                            # montanti
        t = 2 * math.pi * m / nm; pts = [ov(t, 0.0, 0.2), ov(t, 0.0, 0.98)] + [ov(t, z) for z in np.linspace(0.01, h, 8)]
        tubo_in(bm, fitto(pts, 0.006), 0.0032, 6)
    tt = np.linspace(0, 2 * math.pi * 9, 9 * nm * 6)                 # fondo: un vimine a spirale che passa sopra e sotto i raggi
    sp_ = [np.array([xc, yc, z0]) + (0.06 + 0.94 * t / tt[-1]) * (ov(t, 0.0) - np.array([xc, yc, z0])) + np.array([0, 0, 0.0028 * math.cos(t * nm / 2)]) for t in tt]
    tubo_in(bm, np.array(sp_), 0.0028, 5, chiudi=False)
    for k, z in enumerate(np.arange(0.012, h - 0.01, 0.0085)):     # intreccio: ogni vimine passa sopra e sotto, righe sfalsate
        pts = []
        for t in np.linspace(0, 2 * math.pi, nm * 8 + 1):
            fase = math.cos(t * nm / 2 + k * math.pi) * 0.0035
            p = ov(t, z); d = p - np.array([xc, yc, p[2]]); d /= np.linalg.norm(d); pts.append(p + d * fase)
        tubo_in(bm, np.array(pts), 0.0036, 6, chiudi=False)
    for s in range(3):                                               # orlo a treccia
        pts = [ov(t, h + 0.006 + 0.004 * math.sin(t * nm + s * 2.1)) + np.array([0, 0, 0]) for t in np.linspace(0, 2 * math.pi, nm * 10 + 1)]
        tubo_in(bm, np.array(pts), 0.0055, 6, chiudi=False)
    for sgn in (1, -1):                                              # manici
        pts = [ov(sgn * 0.35 + (0 if sgn > 0 else math.pi), h), ov((0 if sgn > 0 else math.pi), h + 0.09), ov(-sgn * 0.35 + (0 if sgn > 0 else math.pi), h)]
        tubo_in(bm, fitto(pts, 0.006), 0.006, 7)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    cv = TIN["vimini"]
    pezzo("cesta", bm, 0.0018, 2, smusso=0.0, spigoli=0.0, colore=cv, posa=mondo,
          extra=lambda P, N, c: c * (0.8 + 0.25 * legno.celle(P, 0.015, 4701))[:, None] * (0.85 + 0.15 * smooth(0.0, 0.08, P[:, 2] - z0))[:, None])
    impronta("impronta_cesta", xc, yc, max(a, b) * 0.9, "cesta")
    # sostegno per il panno dentro: fondo e pareti
    th = np.linspace(0, 2 * math.pi, 40); ring = lambda z, s: np.array([ov(t, z, s) for t in th])
    Vv = np.r_[[[xc, yc, z0 + 0.0035]], ring(0.0035, 0.95), ring(h, 0.95)]; F = []
    for i in range(40): F.append((0, 1 + i, 1 + (i + 1) % 40)); F.append((41 + i, 41 + (i + 1) % 40, 1 + (i + 1) % 40, 1 + i))   # normali verso dentro la cesta
    return h, z0, (Vv, F)

def mastello(xc, yc, rg):
    """Mastello di doghe (quercia o castagno) con due doghe più alte forate per il bastone, due cerchi di verga; dentro l'acqua
    del risciacquo, opaca."""
    n = int(rg.integers(14, 19)); H = rg.uniform(0.22, 0.3); R0 = rg.uniform(0.24, 0.3); R1 = R0 * rg.uniform(1.08, 1.18); sp = 0.013; z0 = zq(xc, yc) - 0.015
    alte = {0, n // 2}
    for k in range(n):
        t0, t1 = 2 * math.pi * k / n + 0.004, 2 * math.pi * (k + 1) / n - 0.004; hh = H + (0.12 if k in alte else rg.uniform(-0.006, 0.004))
        bm = bmesh.new(); vs = []
        for z in np.linspace(0, hh, 6):
            r = R0 + (R1 - R0) * min(z, H) / H
            vs.append([bm.verts.new((xc + (r + dd) * math.cos(t), yc + (r + dd) * math.sin(t), z0 + z)) for t in (t0, t1) for dd in (0.0, sp)])
        for i in range(5):
            a_, b_ = vs[i], vs[i + 1]
            bm.faces.new((a_[0], a_[2], b_[2], b_[0])); bm.faces.new((a_[1], b_[1], b_[3], a_[3])); bm.faces.new((a_[0], b_[0], b_[1], a_[1])); bm.faces.new((a_[2], a_[3], b_[3], b_[2]))
        bm.faces.new((vs[0][0], vs[0][1], vs[0][3], vs[0][2])); bm.faces.new((vs[-1][0], vs[-1][2], vs[-1][3], vs[-1][1]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        legno_d = lin((0.5, 0.38, 0.26)) * rg.uniform(0.85, 1.1)
        pezzo(f"doga_{k + 1}", bm, 0.0025, 2, smusso=0.002, spigoli=0.0012, colore=legno_d, posa=mondo,
              extra=lambda P, N, c: mescola(c * (0.85 + 0.15 * np.abs(np.sin(P[:, 2] * 40 + 4 * legno.celle(P, 0.03, 4711)))[:, None]), smooth(0.08, 0.0, P[:, 2] - z0), lin((0.22, 0.2, 0.15)), 0.5))
        if k > 0: unisci(f"doga_{k + 1}", f"doga_{k}")
    for j, zc in enumerate((0.04, H - 0.04)):
        r = R0 + (R1 - R0) * zc / H + sp + 0.006
        pts = [np.array([xc + r * math.cos(t), yc + r * math.sin(t), z0 + zc]) for t in np.linspace(0, 2 * math.pi, 120)]
        bm = tubo(np.array(pts), 0.007, 8, chiudi=False)
        pezzo(f"cerchio_{j + 1}", bm, 0.002, 2, smusso=0.0, spigoli=0.0, colore=lin((0.42, 0.33, 0.22)), posa=mondo)
        unisci(f"cerchio_{j + 1}", "doga_1", f"doga_{n // 4 + 1}")
    # acqua: disco appena sotto l'orlo
    za = z0 + H * rg.uniform(0.55, 0.8); r = R0 + (R1 - R0) * (za - z0) / H - 0.002
    rr_ = np.linspace(0.002, r, 14); tt_ = np.linspace(0, 2 * math.pi, 96)
    Pw = np.stack([xc + rr_[:, None] * np.cos(tt_)[None], yc + rr_[:, None] * np.sin(tt_)[None], np.full((14, 96), za) + 0.0006 * np.sin(rr_[:, None] * 90 + tt_[None] * 3)], -1)
    bm = griglia_pts(Pw)
    for f in bm.faces:
        if f.normal[2] < 0: f.normal_flip()
    pezzo("acqua_mastello", bm, 0.003, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["acqua_fonda"], foglio=0.002, posa=mondo)
    unisci("acqua_mastello", *[f"doga_{k + 1}" for k in range(n)]); impronta("impronta_mastello", xc, yc, R1 + 0.02, "doga_1")
    return H

# ---------------------------------------------------------------- scena
terreno()
if SOS == "corda_fra_due_pali": corda_fra_pali()
elif SOS == "pertica_su_forcelle": pertica_su_forcelle()
elif SOS == "staccionata": staccionata()
elif SOS == "siepe": siepe()

nc = {"uno_o_due": int(RR.integers(1, 3)), "tre_o_quattro": int(RR.integers(3, 5)), "cinque_a_sette": int(RR.integers(5, 8))}[NCAPI]
LARGO = {"lenzuolo": 2.0, "tovaglia_o_telo": 1.4, "asciugamano_o_pezza": 0.55, "grembiule": 0.7, "calze_e_fasce": 0.12, "camicia": 1.3, "braghe": 0.56}
altri_p = {"lenzuolo": 0.1, "camicia": 0.22, "braghe": 0.14, "tovaglia_o_telo": 0.08, "asciugamano_o_pezza": 0.22, "grembiule": 0.1, "calze_e_fasce": 0.14}
if SOS == "prato_a_sbiancare": altri_p = {k: v for k, v in altri_p.items() if k in TELI}
capi = [CAPO]; spazio = (S - 0.2) - LARGO[CAPO]
while len(capi) < nc:
    if not any(LARGO[k] + 0.06 <= spazio for k in altri_p): break          # nessun capo ammesso ci sta più
    ks = list(altri_p); ps = np.array([altri_p[k] for k in ks]); ps /= ps.sum(); k = str(RR.choice(ks, p=ps))
    if k == "lenzuolo" and "lenzuolo" in capi and RR.random() < 0.6: continue
    if LARGO[k] + 0.06 > spazio:
        if spazio < 0.2: break
        continue
    capi.append(k); spazio -= LARGO[k] + 0.06
if len(capi) < nc: nota("numero_capi", f"sul sostegno di {S:.1f} m ne stanno {len(capi)}")
ordine = capi[:]; RR.shuffle(ordine)
x = -S / 2 + 0.12 + max(0.0, spazio) * RR.uniform(0.0, 0.5) * 0.5
descr = []; coperti = []
for k, capo in enumerate(ordine):
    rg = np.random.default_rng(int(SEME_P) * 31 + k * 7 + 3)
    w = LARGO[capo]; xc = x + w / 2; x += w + RR.uniform(0.05, 0.14)
    nome = f"capo_{k + 1}_{capo}"
    if SOS == "prato_a_sbiancare":
        d, Pd = capo_cade(nome, capo, xc, rg, a_terra=True, unisci_a=("terreno",))
        fermi_prato(nome, Pd, STOFFE[-1][4], rg)
    elif SOS == "siepe":
        d, Pd = capo_cade(nome, capo, xc, rg, sopra_siepe=True, unisci_a=("siepe",))
    else:
        d, Pd = capo_cade(nome, capo, xc, rg, appendi=Z_APP[0], unisci_a=(Z_APP[0][4],))
    descr.append(d); coperti.extend(list(Pd.reshape(-1, 3)[::2]))
if SOS == "siepe": foglie_siepe(np.array(coperti))

# erba: dove non si cammina (sotto la corda la terra è calpestata), sassi qua e là
if DOVE in ("prato_fuori_dal_villaggio", "riva_del_fiume", "orto") or SOS == "prato_a_sbiancare":
    from scipy.spatial import cKDTree
    tc = cKDTree(np.array(coperti)[:, :2]) if coperti else None
    def zona(xq, yq):
        if tc is not None and tc.query([xq, yq])[0] < 0.06: return False
        if DOVE == "orto" and yq < 0.3: return False
        if DOVE == "riva_del_fiume" and yq < -0.6: return False
        return True
    erba(int((GX1 - GX0) * (GY1 - GY0) * (110 if DOVE != "orto" else 40)), zona, secca=0.35 if UMIDO == "asciutto" else 0.2)
elif DOVE == "cortile":
    erba(int((GX1 - GX0) * 30), lambda xq, yq: abs(xq) > S / 2 + 0.15 or yq > 0.75, alta=(0.03, 0.09), secca=0.4)
rgs = np.random.default_rng(int(SEME_P) + 4801)
for k in range(int(rgs.integers(4, 10)) if DOVE != "prato_fuori_dal_villaggio" else 3):
    xq, yq = rgs.uniform(GX0 + 0.15, GX1 - 0.15), rgs.uniform(GY0 + 0.15, GY1 - 0.15)
    if any(np.hypot(xq - p[0], yq - p[1]) < 0.12 for p in coperti[::50]): continue
    r = rgs.uniform(0.02, 0.05) if DOVE != "riva_del_fiume" else rgs.uniform(0.03, 0.09)
    pezzo(f"sasso_{k + 1}", sasso_bm(xq, yq, r, rgs), 0.003, 2, smusso=0.0, spigoli=0.002, materia="oggetto", colore=PIE[k % len(PIE)], posa=mondo,
          extra=lambda P, N, c: mescola(c * (0.85 + 0.2 * legno.celle(P, 0.02, 4803))[:, None], smooth(0.0, -0.6, N[:, 2]), lin((0.22, 0.18, 0.12)), 0.5))
    impronta(f"impronta_sasso_{k + 1}", xq, yq, r * 1.1, f"sasso_{k + 1}")

if CESTA != "niente":
    xb, yb = RR.choice([-1, 1]) * RR.uniform(0.2, S / 2 - 0.2), -0.72 + RR.uniform(-0.1, 0.1)
    if SOS == "prato_a_sbiancare": xb, yb = -S / 2 + 0.2, -1.05
    if CESTA == "cesta_a_terra":
        h, z0, sost_cesta = cesta_bucato(xb, yb, RR)
        # un panno umido arrotolato dentro la cesta (cade dentro con la sua simulazione)
        rg = np.random.default_rng(int(SEME_P) + 4901); L, W = 0.9, 0.6; U, V = stoffa.griglia(L, W, 0.02)
        P0 = np.stack([xb + (U - L / 2) * 0.3, yb + (V - W / 2) * 0.38, z0 + 0.09 + 0.04 * np.sin(U * 9) * np.cos(V * 7) + 0.03 * np.sin(V * 13)], -1)
        P = simula_sagoma(P0, None, None, MAT_S, 40, 2, scala={"massa": stoffa.MATERIALI[MAT_S]["massa"] * 1.8}, sostegni=[sost_cesta])
        fuori = np.hypot(P[..., 0] - xb, P[..., 1] - yb).max()
        if fuori > 0.4 or P[..., 2].min() < z0 - 0.01: difetto("cesta", f"il panno nella cesta è uscito di {fuori:.2f} m nella caduta", "da rivedere")
        Pd = stoffa.infittisci(P, 3); bm = stoffa.bm_griglia(Pd)
        base, _ = colore_fibra("asciugamano_o_pezza", rg)
        pezzo("panno_nella_cesta", bm, 0.004, 2, smusso=0.0, spigoli=0.0, materia="tessuto", foglio=0.0014, colore=base * (1 - 0.22 * BAGNATO), posa=mondo)
        unisci("panno_nella_cesta", "cesta")
        difetto("cesta", "cesta ovale di vimini col suo orlo a treccia, dentro un panno umido arrotolato", "cesta del bucato della scheda")
    else:
        mastello(xb, yb, RR); difetto("cesta", "mastello di doghe con le due doghe forate e l'acqua del risciacquo", "cesta del bucato della scheda")

difetto("capi", "; ".join(descr), "capo principale, numero, fibra, tinta, usura e umido della scheda")
if VF > 0: difetto("vento", {"brezza": "brezza: i capi si scostano dal sostegno", "vento_forte": "vento forte: i capi asciutti volano di lato"}[VENTO], "vento della scheda")
if BAGNA: difetto("terreno", f"{len(BAGNA)} chiazze di terra bagnata sotto le gocce", "umido della scheda: bagnato appena steso")
difetto("dove", {"cortile": "cortile di terra battuta, erba ai margini", "orto": "fra le porche dell'orto, viottolo inerbito dietro",
                 "prato_fuori_dal_villaggio": "prato fuori dal villaggio", "riva_del_fiume": "riva del fiume, ghiaia e fango verso l'acqua"}[DOVE], "dove della scheda")
M = {"capi": capi, "sostegno": SOS, "luce": round(S, 2)}
