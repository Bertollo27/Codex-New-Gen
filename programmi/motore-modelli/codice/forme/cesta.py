# Forma della macrocategoria CESTA (cavi intrecciati: cesta tonda col manico, gerla da spalla, cesto basso a vassoio,
# canestro per il pane, nassa o cesta da pesce, cesta grande da raccolta, cesta col coperchio, gabbia per polli).
# Struttura minima: un guscio intrecciato (fondo, parete, bordo) oppure una gabbia a giorno di verghe.
# Tutto il resto viene dalla scheda delle variabili (ricerca-reale/schede-variabili/cesta.json, mappata in regole/cesta.json):
# forma, intreccio, manico, fondo, contenuto, telo sopra, posizione, colore.
# La esegue l'anello «forma» della catena con R, CTX, SEME_P. Asse della cesta lungo Z, davanti -Y; il fondo poggia a z = Z0
# (pavimento, tavolo o, se appesa, dove la porta il manico). Il guscio è un foglio unico (fondo + parete + risvolto) con
# l'intreccio scolpito nella forma (righe di trama sopra e sotto i montanti); la paglia a spirale è un cordone vero
# avvolto in spirale; nassa e gabbia sono verghe a giorno rifuse insieme. Il contenuto poggia su un «colmo» (il mucchio
# visto da sopra) che tocca la parete; sopra il colmo stanno i pezzi (frutti, uova, pani, pesci).
import bpy, bmesh, math, json, os
import numpy as np
from legno import *
import legno
from regole import CARTELLA_REGOLE

def _matd(nome): return json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", nome + ".json"), encoding="utf-8"))
def _mat(nome): return {k: lin(v) for k, v in _matd(nome)["colori"].items()}
TIN = _mat("tinte-contenuti_e_segni"); VER = _mat("verghe-nocciolo"); FER = _mat("metallo-ferro_battuto")
TER_B = [lin(t) for t in _matd("terra-battuta-bruna")["tinte"]]

FORMA = R.scheda("forma") or "cesta_tonda_con_manico"; INT = R.scheda("intreccio") or "vimini_di_salice"; MAN = R.scheda("manico") or "ad_arco"
FON = R.scheda("fondo") or "intrecciato"; CON = R.scheda("contenuto") or "vuota"; TELO = R.scheda("telo_sopra") or "no"
POS = R.scheda("posizione") or "a_terra"; COLR = R.scheda("colore") or "naturale"
_var = R.registro.get("variabili", {})
def non_si_applica(g, perche):
    if g in _var: _var[g]["stato"] = f"non si applica: {perche}"
def non_costruibile(g, perche):
    if g in _var:
        _var[g]["stato"] = f"non costruibile: {perche}"; _var[g].setdefault("valori_non_costruibili", []).append(str(_var[g].get("valore")).split(".")[-1])
RR = R.caso("cesta")
GERLA = FORMA == "gerla_da_spalla"; NASSA = FORMA == "nassa_o_cesta_da_pesce"; GABBIA = FORMA == "gabbia_per_polli"; GIORNO = NASSA or GABBIA
COPERCHIO = FORMA == "cesta_con_coperchio"

# ---------------------------------------------------------------- coerenze che la scelta del master può aver scavalcato
if GERLA and MAN != "spallacci": non_si_applica("manico", "la gerla si porta con gli spallacci"); MAN = "spallacci"
if MAN == "spallacci" and not GERLA: non_si_applica("manico", "gli spallacci stanno solo sulla gerla"); MAN = "due_prese"
if NASSA and MAN != "nessuno": non_si_applica("manico", "la nassa non ha manico"); MAN = "nessuno"
if GABBIA and MAN == "due_prese": non_si_applica("manico", "la gabbia si prende dall'anello in cima"); MAN = "ad_arco"
if FORMA in ("cesto_basso_a_vassoio", "cesta_grande_da_raccolta", "cesta_con_coperchio") and MAN == "ad_arco": non_si_applica("manico", "va presa con due prese"); MAN = "due_prese"
if INT == "paglia_a_spirale" and (GIORNO or GERLA or FORMA == "cesta_grande_da_raccolta"): non_si_applica("intreccio", "la paglia a spirale fa ceste piccole e piene"); INT = "vimini_di_salice"
if INT == "giunco" and (GABBIA or GERLA): non_si_applica("intreccio", "il giunco non regge una gabbia o una gerla"); INT = "vimini_di_salice"
if FON == "asse_di_legno" and (GIORNO or INT == "paglia_a_spirale"): non_si_applica("fondo", "il fondo è dello stesso intreccio"); FON = "intrecciato"
if GIORNO and CON not in ("vuota", "pesce"): non_si_applica("contenuto", "nassa e gabbia non portano merce"); CON = "pesce" if NASSA else "vuota"
if GABBIA and CON == "pesce": non_si_applica("contenuto", "la gabbia è per i polli"); CON = "vuota"
if TELO == "panno" and (GIORNO or COPERCHIO or CON == "vuota"): non_si_applica("telo_sopra", "niente da coprire o già chiusa"); TELO = "no"
if POS == "in_spalla_o_al_braccio": non_costruibile("posizione", "serve chi la porta (creature, altra libreria): resa posata a terra"); POS = "a_terra"
if POS == "sul_tavolo" and (GERLA or NASSA or GABBIA or FORMA == "cesta_grande_da_raccolta"): non_si_applica("posizione", "troppo grande per il tavolo"); POS = "a_terra"
if POS == "appesa" and FORMA in ("cesta_grande_da_raccolta", "gabbia_per_polli", "cesto_basso_a_vassoio", "nassa_o_cesta_da_pesce", "gerla_da_spalla"): non_si_applica("posizione", "non si appende"); POS = "a_terra"

# ---------------------------------------------------------------- misure
DM = R.misura("diametro_" + FORMA); HR = R.misura("alto_su_diametro_" + FORMA)
SV = R.misura("svaso") if not GIORNO else 1.0
if GERLA: SV = 1.45 + 0.15 * float(RR.random())
if FORMA == "cesto_basso_a_vassoio": SV = max(SV, 1.25)
RT = DM / 2; RB = RT / SV; H = DM * HR if not NASSA else DM * HR        # nella nassa H è la lunghezza
OV = 1.0 if FORMA not in ("canestro_per_il_pane", "gerla_da_spalla", "cesto_basso_a_vassoio") else (0.72 if GERLA else 0.75 + 0.2 * float(RR.random()))
if FORMA == "cesto_basso_a_vassoio" and RR.random() < 0.5: OV = 1.0
PASSO_M = R.misura("passo_montanti")
SPESS = 0.006 if INT != "paglia_a_spirale" else 0.0
ROTTI = R.segno("vimini_rotti"); GRIG = R.segno("ingrigito"); MACCH = R.segno("macchie"); BCONS = R.segno("bordo_consumato")
difetto("cesta", f"{FORMA.replace('_', ' ')} Ø {DM:.2f} m, {'lunga' if NASSA else 'alta'} {H:.2f} m, {INT.replace('_', ' ')}", "forma e intreccio dalla scheda delle variabili")

COL_I = {"vimini_di_salice": TIN["vimini"], "nocciolo_a_listelli": VER.get("base", TIN["vimini"]) if isinstance(VER, dict) else TIN["vimini"],
         "paglia_a_spirale": TIN["paglia"], "giunco": TIN["giunco"]}[INT]
if INT == "nocciolo_a_listelli": COL_I = TIN["legno_tagliato"] * 0.7 + TIN["vimini"] * 0.3
SCURO_I = COL_I * 0.55
TINTA_STR = [TIN["pittura_rossa"], TIN["pittura_blu"], TIN["pittura_verde"]][int(RR.integers(0, 3))]

# ---------------------------------------------------------------- piazzamento (dove sta il fondo)
Z0 = 0.0; PIANO = None
if POS == "sul_tavolo": Z0 = 0.76
if POS == "appesa": Z0 = R.misura("quota_appesa") - (H + (0.18 if MAN == "ad_arco" else 0.08))

# ---------------------------------------------------------------- costruttori comuni
def scatola(x0, x1, y0, y1, z0, z1): return prisma([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1)
def rot(asse, a):
    c, s = math.cos(a), math.sin(a)
    if asse == "x": return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
    if asse == "y": return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
def tubo_in(bm, pts, r, giri=8, chiudi=True):
    """Aggiunge a bm un tubo lungo pts (raggio costante o per punto)."""
    pts = np.asarray(pts, float); tg = np.gradient(pts, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None] + 1e-12
    up = np.array([0.0, 0.0, 1.0]); an = []; rr = np.broadcast_to(np.asarray(r, float), (len(pts),))
    for p, t, r_ in zip(pts, tg, rr):
        a = np.cross(t, up if abs(t[2]) < 0.9 else np.array([1.0, 0, 0])); a /= np.linalg.norm(a); b = np.cross(t, a)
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
def griglia_pts(P, chiudi_j=False):
    bm = bmesh.new(); ni, nj = P.shape[:2]
    V = [[bm.verts.new(tuple(map(float, P[i, j]))) for j in range(nj)] for i in range(ni)]
    for i in range(ni - 1):
        for j in range(nj - (0 if chiudi_j else 1)): bm.faces.new((V[i][j], V[i + 1][j], V[i + 1][(j + 1) % nj], V[i][(j + 1) % nj]))
    bm.normal_update(); return bm
def cumulo(cx, cy, z0, lx, ly, h, esp=2.6, gonfio=0.0, base=0.98, giri=None):
    bm = bmesh.new(); n = giri or int(np.clip(2 * (lx + ly) / 0.01, 20, 120)); an = []
    th = np.linspace(0, 2 * math.pi, n, endpoint=False); ca, sa = np.cos(th), np.sin(th)
    def se(c): return np.sign(c) * np.abs(c) ** (2 / esp)
    for t in np.linspace(0, 1, 10):
        k = base if t == 0 else math.sqrt(max(0.0, 1 - t ** 2)) * (1 + gonfio * math.sin(math.pi * min(1, t * 1.6)))
        an.append([bm.verts.new((cx + lx / 2 * k * se(a), cy + ly / 2 * k * se(b), z0 + h * t)) for a, b in zip(ca, sa)])
    top = bm.verts.new((cx, cy, z0 + h))
    for A, Bn in zip(an, an[1:]):
        for i in range(n): bm.faces.new((A[i], A[(i + 1) % n], Bn[(i + 1) % n], Bn[i]))
    bm.faces.new(an[0][::-1])
    for i in range(n): bm.faces.new((an[-1][i], an[-1][(i + 1) % n], top))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm
def ogg(nome, bm, vox, colore, posa=None, extra=None, foglio=None, materia="oggetto"):
    pezzo(nome, bm, vox, 2, smusso=0.0, spigoli=0.0, materia=materia, colore=colore, posa=posa, extra=extra, foglio=foglio)

# ---------------------------------------------------------------- superficie dell'intreccio
def tinta_int(P, N, c, th=None, z=None):
    """Colore dell'intreccio: scuro nei sottopassi, chiaro sui dossi, ingrigito fuori, strisce tinte, macchie sul fondo."""
    zz = P[:, 2] - Z0
    if GRIG: c = mescola(c, smooth(0.3, 0.8, rumore(P, 6, 3, 61)) * (0.5 + 0.5 * np.clip(N[:, 2] + 0.3, 0, 1)), TIN["vimini_grigio"], 0.6 * GRIG)
    if COLR == "strisce_tinte" and not GIORNO:
        b = (np.abs(((zz / max(H, 0.05)) * 3.0) % 1 - 0.5) < 0.09)
        c = mescola(c, b.astype(float), TINTA_STR, 0.8)
    if MACCH: c = mescola(c, smooth(H * 0.25, 0.0, zz) * smooth(0.45, 0.8, rumore(P, 9, 3, 62)), COL["sporco"], 0.6 * MACCH)
    if BCONS: c = mescola(c, smooth(H * 0.85, H, zz), COL["sporco"] * 1.4, 0.35 * BCONS)
    if POS == "al_mercato": c = mescola(c, smooth(0.08, 0.0, zz), TIN["fango"], 0.4)
    return c

# ---------------------------------------------------------------- profilo del guscio: raggio alla quota t (0 fondo, 1 bordo)
PANCIA = {"cesta_tonda_con_manico": 0.06, "cesta_grande_da_raccolta": 0.05, "cesta_con_coperchio": 0.1, "canestro_per_il_pane": 0.0,
          "cesto_basso_a_vassoio": 0.0, "gerla_da_spalla": -0.02}.get(FORMA, 0.0)
def raggio(t):
    t = np.asarray(t, float); return RB + (RT - RB) * t ** (0.8 if FORMA != "cesto_basso_a_vassoio" else 0.5) + RT * PANCIA * np.sin(math.pi * t)
def sezione(th, r):
    """Sezione ovale (gerla: schiena piatta verso +Y)."""
    x = r * np.cos(th); y = r * OV * np.sin(th)
    if GERLA: y = np.where(y > 0, y * 0.75, y)
    return x, y
RF = 0.012                                       # raggio del raccordo fra fondo e parete

def tessitura(th, zz, rloc):
    """Spostamento verso fuori dell'intreccio (m) alla posizione (angolo, quota sulla parete)."""
    circ = 2 * math.pi * rloc
    if INT == "vimini_di_salice":
        Ns = max(12, int(round(2 * math.pi * RT / PASSO_M / 2)) * 2); hw = 0.0085
        row = np.floor(zz / hw); f = (zz / hw) % 1
        dosso = np.sqrt(np.clip(np.sin(math.pi * f), 0, 1))
        sopra = 0.5 + 0.5 * np.cos(Ns * th + math.pi * row)
        return 0.0018 * dosso * (0.45 + 0.55 * sopra) - 0.0012 * (1 - dosso)
    if INT == "nocciolo_a_listelli":
        Ns = max(8, int(round(2 * math.pi * RT / 0.055 / 2)) * 2); hw = 0.028
        row = np.floor(zz / hw); f = (zz / hw) % 1; g = (Ns * th / (2 * math.pi)) % 1
        sopra = ((np.floor(Ns * th / (2 * math.pi)) + row) % 2)
        bordo = np.minimum(smooth(0.0, 0.08, f) * smooth(1.0, 0.92, f), 1)
        return 0.0022 * bordo * (0.3 + 0.7 * sopra) - 0.001 * (1 - bordo)
    if INT == "giunco":
        Ns = max(16, int(round(2 * math.pi * RT / 0.02 / 2)) * 2); hw = 0.0055
        k = (Ns * th / (2 * math.pi) + zz / hw * 0.5) % 1; k2 = (Ns * th / (2 * math.pi) - zz / hw * 0.5) % 1
        return 0.0011 * np.sin(math.pi * k) ** 0.6 * (0.6 + 0.4 * (np.floor(zz / hw) % 2)) + 0.0004 * np.sin(math.pi * k2)
    return 0.0 * th

def colore_tess(P, N, c):
    zz = P[:, 2] - Z0; th = np.arctan2(P[:, 1] / max(OV, 0.3), P[:, 0])
    if INT == "vimini_di_salice":
        f = (zz / 0.0085) % 1; Ns = max(12, int(round(2 * math.pi * RT / PASSO_M / 2)) * 2)
        c = mescola(c, smooth(0.25, 0.0, np.minimum(f, 1 - f)), SCURO_I, 0.7)
        c = mescola(c, smooth(0.55, 1.0, 0.5 + 0.5 * np.cos(Ns * th + math.pi * np.floor(zz / 0.0085))) * 0.5, COL_I * 1.18, 0.5)
        c = c * (0.9 + 0.2 * rumore(P * [1, 1, 6], 18, 2, 63)[:, None])
    elif INT == "nocciolo_a_listelli":
        f = (zz / 0.028) % 1; c = mescola(c, smooth(0.1, 0.0, np.minimum(f, 1 - f)), SCURO_I, 0.8)
        c = c * (0.85 + 0.3 * ((np.floor(zz / 0.028) * 7) % 3)[:, None] / 2)
    elif INT == "giunco":
        c = mescola(c, smooth(0.4, 0.9, rumore(P * [1, 1, 3], 40, 2, 64)), COL_I * 0.75, 0.4)
    return tinta_int(P, N, c)

# ---------------------------------------------------------------- guscio intrecciato (foglio unico: fondo, parete, risvolto)
PARTI_GUSCIO = []
ZTOP = Z0 + H
def guscio(nome, z0, Hh, chiudi_fondo=True, rovescio=False):
    """Foglio a stazioni: dal centro del fondo lungo il raggio, su per la parete, fino al bordo. Lo spessore va verso dentro."""
    n_th = int(np.clip(2 * math.pi * RT / 0.0032, 120, 760)); TH = np.linspace(0, 2 * math.pi, n_th, endpoint=False)
    rows = []
    if chiudi_fondo:
        for rr in np.r_[np.linspace(0.004, RB - RF, max(4, int((RB - RF) / 0.004)))]:
            x, y = sezione(TH, rr); fondo_d = 0.0006 * np.sin(rr / 0.006 * math.pi) if FON == "intrecciato" else 0.0
            rows.append(np.c_[x, y, np.full(n_th, z0 + fondo_d)])
        for a in np.linspace(0.0, math.pi / 2, 7)[1:-1]:
            rr = RB - RF + RF * math.sin(a); zz_ = RF * (1 - math.cos(a)); x, y = sezione(TH, rr); rows.append(np.c_[x, y, np.full(n_th, z0 + zz_)])
    nz = max(8, int(Hh / 0.0026))
    for t in np.linspace(RF / max(Hh, 1e-6), 1.0, nz):
        zz_ = t * Hh; rloc = float(raggio(t)); d = tessitura(TH, zz_, rloc) if zz_ > RF * 1.2 and zz_ < Hh - 0.012 else 0.0
        x, y = sezione(TH, rloc + d); rows.append(np.c_[x, y, np.full(n_th, z0 + zz_)])
    P = np.array(rows)
    bm = griglia_pts(P, chiudi_j=True)
    c_ = np.array([0, 0, z0 + Hh * 0.5]); f0 = next(iter(bm.faces)); fc = np.array(f0.calc_center_median())
    # normali verso fuori (lo spessore del foglio cresce verso la normale): la vogliamo verso dentro
    out = np.array(f0.normal); vers = fc - np.array([0, 0, fc[2] + 1.0]) if False else fc - c_
    if np.dot(out, vers) > 0:
        for f in bm.faces: f.normal_flip()
    ogg(nome, bm, 0.004, COL_I, foglio=SPESS, extra=colore_tess); PARTI_GUSCIO.append(nome)

def spirale_paglia(nome, z0, Hh):
    """Paglia a spirale: un cordone tondo avvolto dal centro del fondo fino al bordo, cucito a punti scuri."""
    rc = 0.0075; pts = []
    giri_f = (RB - rc) / (2 * rc * 0.92); th_f = np.linspace(0, giri_f * 2 * math.pi, int(giri_f * 2 * math.pi * RB / 0.006) + 2)
    rr = 0.004 + (RB - rc - 0.004) * th_f / th_f[-1]
    for t, r_ in zip(th_f, rr): x, y = sezione(np.array([t]), r_); pts.append((x[0], y[0], z0 + rc))
    giri_p = (Hh - 2 * rc) / (2 * rc * 0.9); th_p = th_f[-1] + np.linspace(0, giri_p * 2 * math.pi, int(giri_p * 2 * math.pi * RT / 0.006) + 2)
    for t in th_p:
        u = (t - th_p[0]) / (th_p[-1] - th_p[0]); zz_ = rc + u * (Hh - 2 * rc); r_ = float(raggio(zz_ / Hh)) - rc
        x, y = sezione(np.array([t]), r_); pts.append((x[0], y[0], z0 + zz_ + rc * 0.2))
    P = np.array(pts)
    def _ex(P_, N, c):
        th = np.arctan2(P_[:, 1], P_[:, 0]); punti = (np.abs(((th * RT) / 0.022) % 1 - 0.5) < 0.12) & (np.abs(((P_[:, 2] - Z0) / (2 * rc * 0.9)) % 1 - 0.5) < 0.3)
        c = mescola(c, punti.astype(float), TIN["corda"] * 0.6, 0.8)
        c = mescola(c, smooth(0.4, 0.9, rumore(P_ * [1, 1, 4], 60, 2, 65)), TIN["paglia_scura"], 0.35)
        return tinta_int(P_, N, c)
    ogg(nome, tubo(P, rc, 10), 0.0025, TIN["paglia"], extra=_ex); PARTI_GUSCIO.append(nome)

def bordo_ritorto(nome, z, r_fn, rb=0.007, chi="guscio"):
    """Bordo: tre verghe ritorte in giro, rifuse insieme."""
    bm = bmesh.new(); n = int(np.clip(2 * math.pi * RT / 0.004, 120, 900)); th = np.linspace(0, 2 * math.pi, n + 1)
    for k in range(3):
        ph = th * (2 * math.pi * RT / 0.03) + k * 2 * math.pi / 3
        rr = r_fn + rb * 0.55 * np.cos(ph); zz = z + rb * 0.55 * np.sin(ph)
        x, y = sezione(th, rr); tubo_in(bm, np.c_[x, y, zz], rb * 0.62, 7, chiudi=False)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ogg(nome, bm, 0.0022, COL_I * 0.95, extra=lambda P, N, c: tinta_int(P, N, mescola(c, smooth(0.4, 0.8, rumore(P, 40, 2, 66)), SCURO_I, 0.3)))

# ---------------------------------------------------------------- verghe a giorno (nassa, gabbia)
def verghe(nome, segmenti, r, col):
    bm = bmesh.new()
    for pts, rr in segmenti: tubo_in(bm, fitto(pts, 0.005), rr if rr else r, 7)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ogg(nome, bm, 0.0022, col, extra=lambda P, N, c: tinta_int(P, N, c * (0.88 + 0.22 * rumore(P * [1, 1, 1], 25, 2, 67)[:, None])))

APPOGGI = []      # (x, y, rx, ry) del fondo, per le impronte
if NASSA:
    # nassa coricata lungo X: bocca a -X con l'imbuto dentro, coda a +X legata
    Lw = H; rb_ = RT; nv = 12
    def rn(u): return rb_ * (1 - 0.55 * u ** 1.4) * (0.9 + 0.1 * np.sin(math.pi * min(1, u * 3)))
    seg = []
    for k in range(nv):
        a = 2 * math.pi * k / nv; us = np.linspace(0, 1, 40)
        seg.append(([(-Lw / 2 + u * Lw, rn(u) * math.cos(a), rb_ + rn(u) * math.sin(a)) for u in us] + [(Lw / 2 + 0.06, 0.0, rb_ + 0.0)], 0.005))
        seg.append(([(-Lw / 2 + 0.005, rn(0) * math.cos(a), rb_ + rn(0) * math.sin(a)), (-Lw / 2 + Lw * 0.32, rb_ * 0.22 * math.cos(a), rb_ + rb_ * 0.22 * math.sin(a))], 0.004))
    for u in (0.0, 0.18, 0.4, 0.62, 0.82):
        th = np.linspace(0, 2 * math.pi, 80); r_ = rn(u) + 0.004
        seg.append((np.c_[np.full(80, -Lw / 2 + u * Lw), r_ * np.cos(th), rb_ + r_ * np.sin(th)], 0.0055))
    th = np.linspace(0, 2 * math.pi, 40); seg.append((np.c_[np.full(40, -Lw / 2 + Lw * 0.32), rb_ * 0.24 * np.cos(th), rb_ + rb_ * 0.24 * np.sin(th)], 0.004))
    verghe("nassa", seg, 0.005, COL_I); PARTI_GUSCIO.append("nassa")
    ogg("nassa_legatura", tubo(fitto([(Lw / 2 + 0.02, -0.03, rb_ - 0.02), (Lw / 2 + 0.05, 0.0, rb_ + 0.03), (Lw / 2 + 0.03, 0.03, rb_ - 0.02), (Lw / 2 + 0.07, 0.0, rb_ - 0.03)], 0.004), 0.004, 6), 0.0016, TIN["corda"])
    unisci("nassa_legatura", "nassa")
    APPOGGI.append((0.0, 0.0, Lw * 0.45, 0.05)); ZTOP = Z0 + 2 * rb_
    difetto("nassa", f"nassa di {nv} verghe e 5 cerchi, imbuto d'entrata a un terzo, coda legata", "forma della scheda delle variabili")
elif GABBIA:
    rg = RT; hg = H; nv = 14; seg = []
    for k in range(nv):
        a = 2 * math.pi * k / nv
        if abs(math.sin(a) + 1) < 0.25 and k % 2: continue                    # sportello davanti: due verghe in meno
        ts = np.linspace(0, 1, 40); prof = [(rg * math.cos(t * math.pi / 2) ** 0.8, hg * math.sin(t * math.pi / 2)) for t in ts]
        seg.append(([(r_ * math.cos(a), r_ * math.sin(a), Z0 + z_) for r_, z_ in prof], 0.0055))
    for u in (0.004, 0.3, 0.6, 0.85):
        z_ = hg * u; r_ = rg * math.cos(math.asin(min(u, 0.999))) ** 0.8 + 0.004; th = np.linspace(0, 2 * math.pi, 120)
        seg.append((np.c_[r_ * np.cos(th), r_ * np.sin(th), np.full(120, Z0 + z_ + 0.004)], 0.006 if u < 0.01 else 0.0045))
    verghe("gabbia", seg, 0.0055, COL_I); PARTI_GUSCIO.append("gabbia")
    APPOGGI.append((0.0, 0.0, rg, rg)); ZTOP = Z0 + hg
    difetto("gabbia", "gabbia a cupola di verghe, sportello davanti, anello in cima", "forma della scheda delle variabili")
else:
    zg = Z0 + (0.018 if FON == "asse_di_legno" else 0.0)
    Hg = H - (0.018 if FON == "asse_di_legno" else 0.0)
    if INT == "paglia_a_spirale": spirale_paglia("guscio", zg, Hg)
    else: guscio("guscio", zg, Hg)
    ZTOP = zg + Hg
    if INT != "paglia_a_spirale":
        bordo_ritorto("bordo", ZTOP - 0.004, float(raggio(1.0)) + 0.001); unisci("bordo", "guscio")
    if FON == "asse_di_legno":
        x, y = sezione(np.linspace(0, 2 * math.pi, 48, endpoint=False), RB + 0.004)
        pezzo("fondo_asse", prisma(list(zip(x, y)), Z0, zg + 0.0008), 0.003, 2, smusso=0.002, spigoli=0.001); unisci("fondo_asse", "guscio")
        APPOGGI.append((0.0, 0.0, RB * 0.8, RB * OV * 0.8)); difetto("fondo", "fondo d'asse di legno sotto la parete intrecciata", "fondo della scheda delle variabili")
    else:
        APPOGGI.append((0.0, 0.0, RB * 0.8, RB * OV * 0.8))
        # piedini o anello di base: nelle ceste grandi un cordone di verghe sotto il fondo
    if ROTTI and INT in ("vimini_di_salice", "nocciolo_a_listelli"):
        for k in range(int(1 + 3 * ROTTI)):
            a = float(RR.uniform(0, 2 * math.pi)); t = float(RR.uniform(0.25, 0.85)); zz_ = ZTOP - Hg * (1 - t); r_ = float(raggio(t)) + 0.0025
            x, y = sezione(np.array([a]), r_); dx, dy = math.cos(a + 0.6), math.sin(a + 0.6)
            p0 = np.array([x[0], y[0], zz_]); p1 = p0 + np.array([dx * 0.03 + x[0] * 0.12, dy * 0.03 + y[0] * 0.12, 0.015])
            ogg(f"vimine_rotto_{k + 1}", tubo(fitto([p0 - (p1 - p0) * 0.15, p1], 0.004), np.linspace(0.0028, 0.0012, max(2, int(np.linalg.norm(p1 - p0) * 1.15 / 0.004) + 1)), 6), 0.0014, COL_I * 1.1)
            unisci(f"vimine_rotto_{k + 1}", "guscio")
        difetto("intreccio", "qualche vimine spezzato che sporge", R.dati["segni"]["vimini_rotti"]["motivo"])
G0 = PARTI_GUSCIO[0]

# ---------------------------------------------------------------- manico
RTOP = float(raggio(1.0)) if not GIORNO else RT
if MAN == "ad_arco":
    bm = bmesh.new(); ha = (0.17 if not GABBIA else 0.06) + DM * 0.15
    if GABBIA:
        th = np.linspace(0, math.pi, 50); pts = np.c_[0.05 * np.cos(th), 0.0 * th, ZTOP - 0.01 + 0.055 * np.sin(th)]
        tubo_in(bm, pts, 0.007, 8)
    else:
        for k in range(3):
            th = np.linspace(0, math.pi, 80); ph = th * 9 + k * 2 * math.pi / 3
            xa = (RTOP - 0.002) * np.cos(th); za = ZTOP - 0.05 + (ha + 0.05) * np.sin(th) ** 0.9
            pts = np.c_[xa + 0.004 * np.cos(ph) * np.abs(np.sin(th)) ** 0.0, 0.004 * np.sin(ph), za]
            tubo_in(bm, pts, 0.0045, 7)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ogg("manico", bm, 0.0022, COL_I * 0.92, extra=lambda P, N, c: tinta_int(P, N, mescola(c, smooth(ZTOP + ha * 0.8, ZTOP + ha, P[:, 2]) * (BCONS or 0.3), COL["sporco"], 0.7)))
    unisci("manico", G0, *(["bordo"] if "bordo" in [] else []))
    PRESA = np.array([0.0, 0.0, ZTOP + ha + 0.004]) if not GABBIA else np.array([0.0, 0.0, ZTOP + 0.05])
elif MAN == "due_prese":
    for k, sx in enumerate((-1, 1)):
        bm = bmesh.new()
        for j in range(2):
            th = np.linspace(0.0, math.pi, 30); w_ = 0.045 + DM * 0.05
            pts = np.c_[sx * (RTOP - (0.009 if INT == "paglia_a_spirale" else 0.005) + 0.03 * np.sin(th) + 0.003 * j), (w_ / 2) * np.cos(th) * OV, ZTOP - 0.035 + 0.045 * np.sin(th) ** 0.5 + 0.004 * j]
            tubo_in(bm, pts, 0.0045, 7)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        ogg(f"presa_{k + 1}", bm, 0.0022, COL_I * 0.92, extra=tinta_int); unisci(f"presa_{k + 1}", G0)
    PRESA = np.array([0.0, 0.0, ZTOP + 0.01])
elif MAN == "spallacci":
    for k, sx in enumerate((-1, 1)):
        x0 = sx * RTOP * 0.42; yb = float(sezione(np.array([math.pi / 2]), RTOP)[1][0]); ybb = float(sezione(np.array([math.pi / 2]), float(raggio(0.15)))[1][0])
        pts = fitto([(x0, yb - 0.004, ZTOP - 0.03), (x0 * 1.1, yb + 0.07, ZTOP - 0.12), (x0 * 1.15, yb + 0.1, ZTOP - H * 0.45), (x0 * 0.9, ybb + 0.06, Z0 + H * 0.18), (x0 * 0.85, ybb - 0.004, Z0 + H * 0.14)], 0.004)
        bm = bmesh.new()
        for j in range(2):
            off = np.array([0.006 * (2 * j - 1), 0, 0]); tubo_in(bm, pts + off, 0.006, 7)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        ogg(f"spallaccio_{k + 1}", bm, 0.0022, COL_I * 0.85, extra=tinta_int); unisci(f"spallaccio_{k + 1}", G0)
    PRESA = np.array([0.0, 0.0, ZTOP])
    difetto("spallacci", "due spallacci di verghe ritorte sulla schiena piatta della gerla", "manico della scheda delle variabili")
else:
    PRESA = np.array([0.0, 0.0, ZTOP])

# ---------------------------------------------------------------- coperchio
if COPERCHIO:
    rcp = RTOP + 0.012; hc = DM * 0.12; n_th = int(np.clip(2 * math.pi * rcp / 0.0032, 120, 700)); TH = np.linspace(0, 2 * math.pi, n_th, endpoint=False)
    rows = []
    for rr in np.linspace(0.004, rcp, max(8, int(rcp / 0.003))):
        u = rr / rcp; zc = ZTOP + 0.004 + hc * (1 - u ** 2) ** 0.8; d = tessitura(TH, rr, rr) * 0.6 if INT != "paglia_a_spirale" else np.full(n_th, 0.003 * abs(math.sin(rr / 0.0075 * math.pi)))
        x, y = sezione(TH, rr); rows.append(np.c_[x, y, zc + d])
    for zz_ in np.linspace(ZTOP + 0.004, ZTOP - 0.022, 9)[1:]:
        x, y = sezione(TH, rcp); rows.append(np.c_[x, y, np.full(n_th, zz_)])
    bm = griglia_pts(np.array(rows), chiudi_j=True)
    f0 = next(iter(bm.faces))
    if f0.normal[2] > 0 and np.array(f0.calc_center_median())[2] > ZTOP + hc * 0.5:
        for f in bm.faces: f.normal_flip()
    ogg("coperchio", bm, 0.004, COL_I, foglio=0.005, extra=colore_tess); unisci("coperchio", "bordo" if INT != "paglia_a_spirale" else G0)
    th = np.linspace(0, math.pi, 30); ogg("coperchio_anello", tubo(np.c_[0.03 * np.cos(th), 0.0 * th, ZTOP + hc + 0.002 + 0.03 * np.sin(th)], 0.005, 7), 0.002, COL_I * 0.9, extra=tinta_int)
    unisci("coperchio_anello", "coperchio"); PRESA = np.array([0.0, 0.0, ZTOP + hc + 0.035])
    difetto("coperchio", "coperchio intrecciato a cupola appoggiato sul bordo, anello per sollevarlo", "forma della scheda delle variabili")

# ---------------------------------------------------------------- contenuto: colmo + pezzi
def colmo(nome, zf, dome, col, ex=None, ruvido=0.0):
    """Mucchio dentro la cesta visto da sopra: foglio che va dalla parete (alla quota zf) al colmo (zf + dome)."""
    t_f = (zf - Z0) / H; rr = float(raggio(t_f)) - 0.0035; n_th = int(np.clip(2 * math.pi * rr / 0.004, 60, 500)); TH = np.linspace(0, 2 * math.pi, n_th, endpoint=False)
    rows = []
    for u in np.linspace(1.0, 0.02, max(6, int(rr / 0.004))):
        x, y = sezione(TH, rr * u); z = zf + dome * (1 - u ** 2) + ruvido * rumore(np.c_[x, y, np.zeros(n_th)], 18, 3, 68)
        rows.append(np.c_[x, y, z])
    bm = griglia_pts(np.array(rows), chiudi_j=True)
    if next(iter(bm.faces)).normal[2] < 0:
        for f in bm.faces: f.normal_flip()
    ogg(nome, bm, 0.004, col, foglio=0.004, extra=ex); unisci(nome, G0)
    return lambda x, y: zf + dome * (1 - min(1.0, (x * x + (y / OV) ** 2) / (rr * rr)))

def frutto(nome, kind, posa):
    if kind == "mela":
        bm = bmesh.new(); prof = [(0, 0.004), (0.006, 0.03), (0.03, 0.038), (0.056, 0.03), (0.062, 0.008), (0.058, 0.003)]
        ogg(nome, tornio(prof, lati=18), 0.0022, TIN["mela"] if RR.random() < 0.6 else TIN["mela_gialla"], posa=posa,
            extra=lambda P, N, c: mescola(c, smooth(0.4, 0.8, rumore(P, 30, 2, 69)), TIN["mela_gialla"], 0.4))
    elif kind == "pera":
        prof = [(0, 0.006), (0.008, 0.03), (0.03, 0.034), (0.06, 0.02), (0.085, 0.014), (0.095, 0.004)]
        ogg(nome, tornio(prof, lati=16), 0.0022, TIN["pera"], posa=posa)
    elif kind == "rapa":
        prof = [(0, 0.002), (0.012, 0.03), (0.035, 0.042), (0.06, 0.03), (0.08, 0.008), (0.1, 0.003)]
        ogg(nome, tornio(prof, lati=16), 0.0024, TIN["rapa"], posa=posa, extra=lambda P, N, c: mescola(c, smooth(0.04, 0.07, P[:, 2] - P[:, 2].min()), TIN["fiore_viola"], 0.6))
    elif kind == "cavolo":
        ogg(nome, cumulo(0, 0, 0, 0.16, 0.16, 0.13, esp=2.0, gonfio=0.06), 0.003, TIN["cavolo"], posa=posa,
            extra=lambda P, N, c: mescola(c, smooth(0.3, 0.7, np.abs(np.sin(np.arctan2(P[:, 1] - P[:, 1].mean(), P[:, 0] - P[:, 0].mean()) * 5 + P[:, 2] * 40))), TIN["cavolo_scuro"], 0.5))
    elif kind == "uovo":
        prof = [(0, 0.001), (0.004, 0.012), (0.018, 0.021), (0.035, 0.019), (0.05, 0.011), (0.056, 0.002)]
        ogg(nome, tornio(prof, lati=16), 0.0018, TIN["uovo"] if RR.random() < 0.6 else TIN["uovo_bruno"], posa=posa)
    elif kind == "pane":
        lx = float(RR.uniform(0.1, 0.18))
        ogg(nome, cumulo(0, 0, 0, lx, lx * 0.7, lx * 0.45, esp=2.2, gonfio=0.05), 0.0024, TIN["crosta"], posa=posa,
            extra=lambda P, N, c: mescola(c, (np.abs(np.sin((P[:, 0] - P[:, 0].mean()) / lx * 10)) < 0.15) * smooth(lx * 0.25, lx * 0.4, P[:, 2] - P[:, 2].min()), TIN["farina"], 0.8))
    elif kind == "pesce":
        L_ = float(RR.uniform(0.18, 0.3)); bm = bmesh.new(); ni, nj = 24, 14
        P = np.zeros((ni, nj, 3))
        for i in range(ni):
            u = i / (ni - 1); rx = L_ * (u - 0.5); hh = 0.06 * L_ / 0.24 * math.sin(math.pi * min(1, u * 1.15)) ** 0.7 + 0.002; ww = hh * 0.45
            for j in range(nj):
                a = 2 * math.pi * j / nj; P[i, j] = (rx, ww * math.cos(a), hh * math.sin(a))
        bm = griglia_pts(P, chiudi_j=True)
        ogg(nome, bm, 0.0018, TIN["pesce"], foglio=0.002, posa=posa, extra=lambda P, N, c: mescola(c, smooth(0.0, 0.015, P[:, 2] - np.median(P[:, 2])), TIN["pesce_dorso"], 0.7))
    elif kind == "legno":
        Lb = float(RR.uniform(0.25, 0.42)); r_ = float(RR.uniform(0.015, 0.03))
        pezzo(nome, tornio([(0, r_ * 0.95), (0.004, r_), (Lb - 0.004, r_ * 0.9), (Lb, r_ * 0.85)], lati=10), 0.0025, 2, smusso=0.0, spigoli=0.0012, posa=posa,
              extra=lambda P, N, c: mescola(c, np.ones(len(P)) * 0.8, TIN["corteccia"], 0.8))
    elif kind == "lana":
        ogg(nome, cumulo(0, 0, 0, 0.11, 0.09, 0.06, esp=1.8, gonfio=0.3), 0.0024, TIN["lana_grezza"], posa=posa,
            extra=lambda P, N, c: mescola(c, smooth(0.4, 0.8, rumore(P, 50, 3, 70)), TIN["lana_grezza"] * 0.75, 0.6))

def riempi():
    if CON == "vuota" or GABBIA: return 0
    if NASSA:
        n = 0
        for k in range(int(RR.integers(2, 4))):
            x = float(RR.uniform(-H * 0.15, H * 0.25)); y = float(RR.uniform(-0.03, 0.03))
            u_ = (x + H / 2) / H; zb_ = Z0 + RT - rn(u_) + 0.004 + 0.012; a = float(RR.uniform(-0.3, 0.3)); y = y * rn(u_) / RT
            frutto(f"pesce_{k + 1}", "pesce", lambda P, x=x, y=y, a=a, zb_=zb_: (P @ rot("x", math.pi / 2 * 0.95).T) @ rot("z", a).T + np.array([x, y, zb_ + 0.0])); unisci(f"pesce_{k + 1}", "nassa"); n += 1
        return n
    zf = ZTOP - H * (0.38 if FORMA != "cesto_basso_a_vassoio" else 0.5); dome = min(0.06, H * 0.25)
    if GERLA or FORMA == "cesta_grande_da_raccolta": zf = ZTOP - H * 0.16
    if CON == "legna_o_lana" and not GERLA and FORMA != "cesta_grande_da_raccolta": zf = ZTOP - H * 0.3
    base_col = {"pane": TIN["lenzuolo"], "frutta_o_verdura": TIN["fieno_secco"] * 0.6, "uova": TIN["paglia"], "pesce": TIN["alga"],
                "panni": TIN["tela_blu"], "legna_o_lana": TIN["corteccia"]}[CON]
    quale = "legno"
    if CON == "legna_o_lana": quale = "lana" if (POS in ("al_mercato",) or RR.random() < 0.5) else "legno"
    if CON == "legna_o_lana" and quale == "lana": base_col = TIN["lana_grezza"]
    ex = None
    if CON == "panni":
        col_p = [TIN["tela_blu"], TIN["lenzuolo"], TIN["tela_rossa"], TIN["lana_grezza"]]
        ex = lambda P, N, c: np.array(col_p)[(np.floor((P[:, 0] + P[:, 1] * 0.7) / 0.09).astype(int)) % 4] * (0.8 + 0.25 * rumore(P, 20, 2, 71)[:, None])
    if CON == "uova": ex = lambda P, N, c: mescola(c, smooth(0.5, 0.9, rumore(P, 80, 2, 72)), TIN["paglia_scura"], 0.6)
    zm = colmo("colmo", zf, dome if CON != "panni" else dome * 1.4, base_col, ex=ex, ruvido=0.012 if CON in ("panni", "legna_o_lana") else 0.004)
    if CON == "panni":
        difetto("contenuto", "panni piegati e ammucchiati a più colori", "contenuto della scheda delle variabili"); return 1
    kinds = {"pane": ["pane"], "frutta_o_verdura": ["mela", "mela", "pera", "rapa", "cavolo"] if DM > 0.4 else ["mela", "mela", "pera"], "uova": ["uovo"],
             "pesce": ["pesce"], "legna_o_lana": [quale]}[CON]
    n_ = R.scelta("frutti"); n_ = int(n_ * (DM / 0.4) ** 1.3) if CON != "uova" else int(n_ * 1.6 * (DM / 0.4) ** 1.5)
    rr = float(raggio((zf - Z0) / H)) * 0.82; n = 0; prese = []
    global PEZZI_TOP
    PEZZI_TOP = zf + dome
    for k in range(min(n_, 40)):
        for _ in range(30):
            a = float(RR.uniform(0, 2 * math.pi)); u = math.sqrt(float(RR.random())); x = rr * u * math.cos(a); y = rr * u * math.sin(a) * OV
            if TELO == "panno" and (x * math.cos(A_TELO) + y * math.sin(A_TELO)) > -0.06: continue
            if all((x - px) ** 2 + (y - py) ** 2 > (0.05 if CON == "uova" else 0.075) ** 2 for px, py in prese): break
        prese.append((x, y)); kind = kinds[k % len(kinds)]; z = zm(x, y) - ({"mela": 0.018, "pera": 0.02, "rapa": 0.025, "cavolo": 0.04, "pane": 0.012, "uovo": 0.004}.get(kind, 0.006))
        rz = float(RR.uniform(0, 2 * math.pi)); tilt = float(RR.uniform(-0.4, 0.4))
        if kind == "uovo": posa = lambda P, x=x, y=y, z=z, rz=rz: ((P @ rot("y", math.pi / 2 * 0.85).T) @ rot("z", rz).T) + np.array([x, y, z + 0.016])
        elif kind == "pesce": posa = lambda P, x=x, y=y, z=z, rz=rz: (P @ rot("x", math.pi / 2).T) @ rot("z", rz).T + np.array([x, y, z + 0.004])
        elif kind == "legno": posa = lambda P, x=x, y=y, z=z, rz=rz, tilt=tilt: ((P @ rot("x", tilt * 0.4).T) @ rot("z", rz).T) + np.array([x * 0.8, y * 0.8, z - 0.01])
        else: posa = lambda P, x=x, y=y, z=z, rz=rz, tilt=tilt: ((P @ rot("x", tilt).T) @ rot("z", rz).T) + np.array([x, y, z])
        frutto(f"{kind}_{k + 1}", kind, posa); unisci(f"{kind}_{k + 1}", "colmo"); n += 1
    return n

A_TELO = float(RR.uniform(0, 2 * math.pi)); PEZZI_TOP = ZTOP
N_OGG = riempi()
if CON != "vuota": difetto("contenuto", f"{CON.replace('_', ' ')}: {N_OGG} pezzi sul colmo", "contenuto della scheda delle variabili")

# ---------------------------------------------------------------- telo sopra
if TELO == "panno":
    # panno ripiegato su metà della cesta (dalla parte di A_TELO): la piega passa per il centro, i pezzi restano scoperti dall'altra parte
    rp = RTOP + min(0.055, 0.15 * H + 0.015); n_th = 120; TH = A_TELO + np.linspace(-math.pi / 2 - 0.25, math.pi / 2 + 0.25, n_th); rows = []
    zin = min(max(ZTOP + 0.012, PEZZI_TOP + 0.008), ZTOP + 0.05); dz_ = zin - ZTOP
    for u in np.linspace(0.0, 1.0, 40):
        r_ = rp * u; x, y = sezione(TH, r_)
        dentro = ZTOP + 0.012 + dz_ * (1 - (min(r_, RTOP) / RTOP) ** 2) * 0.9 + 0.006 * np.sin(TH * 5 + u * 6)
        z = np.where(r_ < RTOP + 0.004, dentro, ZTOP + 0.012 - (r_ - RTOP - 0.004) * (1.5 + 0.8 * np.sin(TH * 3 + 1.3) ** 2))
        k = np.clip((r_ - RTOP) / max(rp - RTOP, 0.01), 0, 1); x = x * (1 - k * 0.1); y = y * (1 - k * 0.1)
        # la piega: il bordo dritto del panno si arrotola un poco verso l'alto
        z = z + 0.012 * np.exp(-((np.abs(np.cos(TH - A_TELO))) / 0.12) ** 2) * (u > 0.05)
        rows.append(np.c_[x, y, z])
    P_ = np.array(rows); P_[0, :, :2] = 0.0
    bm = griglia_pts(P_, chiudi_j=False)
    if next(iter(bm.faces)).normal[2] < 0:
        for f in bm.faces: f.normal_flip()
    colp = [TIN["lenzuolo"], TIN["tela_blu"], TIN["lana_grezza"]][int(RR.integers(0, 3))]
    ogg("panno", bm, 0.004, colp, foglio=0.003, extra=lambda P, N, c: mescola(c, smooth(0.3, 0.0, N[:, 2]) * 0.4, c[0] * 0.6, 0.5))
    unisci("panno", "bordo" if INT != "paglia_a_spirale" else G0)
    difetto("telo", "panno steso sopra, ricade oltre il bordo", "telo della scheda delle variabili")

# ---------------------------------------------------------------- posizione: pavimento, tavolo, muro e piolo, mercato
IMPR_P, IMPR_M = [], []
def impronta_pav(nome, cx, cy, rx, ry, *parti):
    IMPR_P.append((nome, cx - rx, cx + rx, cy - ry, cy + ry, 0.0)); unisci(nome, "pavimento")
    for p in parti: unisci(p, nome)
MURO = POS == "appesa"; YW = RT * OV + 0.12
if POS == "sul_tavolo":
    Lt, Pt = max(0.9, DM + 0.5), max(0.6, DM * OV + 0.25)
    pezzo("piano_tavolo", scatola(-Lt / 2, Lt / 2, -Pt / 2, Pt / 2, Z0 - 0.04, Z0), 0.004, 0, smusso=0.003, spigoli=0.0015)
    for k, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        xg, yg = sx * (Lt / 2 - 0.06), sy * (Pt / 2 - 0.06)
        pezzo(f"gamba_tavolo_{k + 1}", scatola(xg - 0.03, xg + 0.03, yg - 0.03, yg + 0.03, 0.0, Z0 - 0.038), 0.004, 2, smusso=0.003, spigoli=0.0015)
        unisci(f"gamba_tavolo_{k + 1}", "piano_tavolo"); impronta_pav(f"impronta_gamba_{k + 1}", xg, yg, 0.05, 0.05, f"gamba_tavolo_{k + 1}")
    # il fondo della cesta tocca il piano: impronta fitta sul piano
    x0, y0 = APPOGGI[0][0], APPOGGI[0][1]; rx, ry = APPOGGI[0][2] + 0.02, APPOGGI[0][3] + 0.02
    xs_ = np.arange(x0 - rx, x0 + rx + 1e-6, 0.0034); ys_ = np.arange(y0 - ry, y0 + ry + 1e-6, 0.0034); X_, Y_ = np.meshgrid(xs_, ys_, indexing="ij")
    bm = griglia_pts(np.stack([X_, Y_, np.full_like(X_, Z0 + 0.0006)], -1))
    if next(iter(bm.faces)).normal[2] < 0:
        for f in bm.faces: f.normal_flip()
    pezzo("impronta_piano", bm, 0.004, 0, smusso=0.0, spigoli=0.0, foglio=0.0006); unisci("impronta_piano", "piano_tavolo"); unisci(G0 if FON != "asse_di_legno" else "fondo_asse", "impronta_piano")
    difetto("posizione", "posata sul piano di un tavolo", "posizione della scheda delle variabili"); APPOGGI.clear()
elif POS == "appesa":
    zp = R.misura("quota_appesa"); yp = YW
    pezzo("piolo", tornio([(0, 0.016), (0.02, 0.015), (YW + 0.06, 0.013), (YW + 0.075, 0.017), (YW + 0.085, 0.01)], lati=12), 0.0025, 2, smusso=0.0, spigoli=0.0012,
          posa=lambda P: np.c_[P[:, 0], YW - P[:, 2], P[:, 1] + zp])
    IMPR_M.append(("impronta_piolo", -0.05, 0.05, zp - 0.05, zp + 0.05)); unisci("impronta_piolo", "muro"); unisci("piolo", "impronta_piolo")
    # la cesta pende dal manico (o da un cappio di corda) appoggiato sul piolo: la presa sta sotto il piolo
    if MAN == "ad_arco" or COPERCHIO:
        dz = zp - 0.017 - PRESA[2]
        cappio = fitto([(-0.012, -0.004, zp + 0.012), (0, -0.006, zp + 0.02), (0.012, -0.004, zp + 0.012), (0.005, -0.006, PRESA[2] + dz * 0 + (zp - PRESA[2]) * 0.0 - 0.0), (0, -0.004, zp - 0.03)], 0.004)
        ogg("cappio", tubo(cappio, 0.0035, 6), 0.0015, TIN["corda"]); unisci("cappio", "piolo")
        # alza tutto della differenza: la presa arriva al cappio
        sp_ = zp - 0.03 - PRESA[2] + 0.002
    else:
        sp_ = zp - 0.06 - ZTOP
        for k, sx in enumerate((-1, 1)):
            xr = sx * RTOP * 0.75; c_ = fitto([(0, -0.006, zp + 0.02), (sx * 0.012, -0.004, zp + 0.012), (xr * 0.6, 0.0, zp - 0.02), (xr, 0.0, ZTOP + sp_ - 0.004)], 0.004)
            ogg(f"corda_{k + 1}", tubo(c_, 0.0035, 6), 0.0015, TIN["corda"]); unisci(f"corda_{k + 1}", "piolo", "bordo" if INT != "paglia_a_spirale" else G0)
    # sposta in su tutte le parti della cesta già fatte (lavoro differito: la posa si applica al montaggio)
    da_alzare = [L_ for L_ in legno.LAVORI if not L_["o"].name.startswith(("piolo", "impronta", "cappio", "corda", "muro", "pavimento"))]
    for L_ in da_alzare:
        prima = L_["posa"]
        L_["posa"] = (lambda P, prima=prima: (prima(P) if prima else P) + np.array([0, 0, sp_]))
    difetto("posizione", "appesa a un piolo del muro " + ("per il manico" if MAN == "ad_arco" else "con due corde al bordo"), "posizione della scheda delle variabili")
    APPOGGI.clear()
elif POS == "al_mercato":
    rt_ = max(RT, H / 2 if NASSA else RT) + 0.22
    xs_ = np.linspace(-rt_, rt_, 70); ys_ = np.linspace(-rt_ * 0.8, rt_ * 0.8, 56); X_, Y_ = np.meshgrid(xs_, ys_, indexing="ij")
    Z_ = 0.0012 + 0.004 * np.sin(X_ * 13 + Y_ * 7) * np.clip((np.abs(X_) - rt_ * 0.5) / rt_, 0, 1)
    bm = griglia_pts(np.stack([X_, Y_, Z_], -1))
    if next(iter(bm.faces)).normal[2] < 0:
        for f in bm.faces: f.normal_flip()
    tela_c = [TIN["tela_carro"], TIN["sacco"], TIN["tela_rossa"]][int(RR.integers(0, 3))]
    ogg("telo_a_terra", bm, 0.004, tela_c, foglio=0.002, extra=lambda P, N, c: mescola(c, smooth(0.4, 0.8, rumore(P, 8, 3, 73)), COL["sporco"], 0.3))
    unisci("telo_a_terra", "pavimento")
    for (x, y, rx, ry) in APPOGGI: unisci(G0 if FON != "asse_di_legno" else "fondo_asse", "telo_a_terra")
    APPOGGI.clear()
    if CON == "frutta_o_verdura":    # qualche frutto caduto sul telo
        for k in range(3):
            a = float(RR.uniform(-0.8, 0.8)); x = (RT + 0.1) * math.cos(a); y = -(RT * OV + 0.06) * abs(math.sin(a)) - 0.04
            frutto(f"caduto_{k + 1}", "mela", lambda P, x=x, y=y: P + np.array([x, y, 0.002])); unisci(f"caduto_{k + 1}", "telo_a_terra")
    difetto("posizione", "al mercato, su un telo steso a terra", "posizione della scheda delle variabili")
if GABBIA:   # paglia sparsa e qualche piuma sotto la gabbia
    bm = cumulo(0, 0, 0.0005, RT * 2.1, RT * 2.0, 0.025, esp=2.0, gonfio=0.0, base=1.0)
    ogg("paglia_sotto", bm, 0.004, TIN["paglia"], extra=lambda P, N, c: mescola(c, smooth(0.5, 0.85, rumore(P * [1, 1, 0], 40, 3, 74)), TIN["paglia_scura"], 0.6))
    unisci("gabbia", "paglia_sotto"); unisci("paglia_sotto", "pavimento" if POS != "al_mercato" else "telo_a_terra")
    for k in range(4):
        a = float(RR.uniform(0, 2 * math.pi)); r_ = float(RR.uniform(0.2, 0.8)) * RT; x, y = r_ * math.cos(a), r_ * math.sin(a)
        zt_ = 0.025 * (1 - (r_ / (RT * 1.05)) ** 2) ** 0.5 + 0.001
        ogg(f"piuma_{k + 1}", cumulo(0, 0, 0, 0.05, 0.015, 0.003, esp=2.0), 0.0012, TIN["piuma"], posa=lambda P, x=x, y=y, zt_=zt_, a=a: (P @ rot("z", a).T) + np.array([x, y, zt_ - 0.0015]))
        unisci(f"piuma_{k + 1}", "paglia_sotto")
    APPOGGI.clear()

# muro (solo appesa) e pavimento: fogli radi con impronte fitte
def colore_pav(P, N, c):
    X, Y = P[:, 0], P[:, 1]
    if POS == "al_mercato":
        i_ = np.floor(X / 0.09 + 0.5 * np.floor(Y / 0.09)); j_ = np.floor(Y / 0.09)
        k = ((i_ * 7 + j_ * 3) % 3); base = np.where(k[:, None] == 0, TIN["ciottolo"], np.where(k[:, None] == 1, TIN["ciottolo_scuro"], TIN["ciottolo"] * 0.9))
        g = (np.abs((X / 0.09 + 0.5 * np.floor(Y / 0.09)) % 1 - 0.5) > 0.42) | (np.abs((Y / 0.09) % 1 - 0.5) > 0.42)
        return mescola(base, g.astype(float), TIN["fango"], 0.85)
    c = mescola(c, np.ones(len(P)), TER_B[0], 0.9); c = mescola(c, smooth(0.3, 0.8, rumore(P * [1, 1, 0], 3, 4, 75)), TER_B[2], 0.5)
    return mescola(c, smooth(0.65, 0.85, rumore(P * [1, 1, 0], 22, 3, 76)), TIN["paglia"], 0.4)
for (x, y, rx, ry) in APPOGGI: impronta_pav("impronta_fondo", x, y, rx, ry, G0 if FON != "asse_di_legno" else "fondo_asse")
ext = max(RT, H / 2 if NASSA else 0) + 0.45
passo_g = 0.04; xs_g = np.arange(-ext, ext + 1e-6, passo_g)
ys_g = np.r_[np.arange(-ext, YW - 1e-6, passo_g), YW] if MURO else np.arange(-ext, ext + 1e-6, passo_g)
X_, Y_ = np.meshgrid(xs_g, ys_g, indexing="ij"); bm = griglia_pts(np.stack([X_, Y_, np.zeros_like(X_)], -1))
if next(iter(bm.faces)).normal[2] < 0:
    for f in bm.faces: f.normal_flip()
ogg("pavimento", bm, 0.004, TER_B[0], foglio=0.012, extra=colore_pav)
for nome, x0, x1, y0, y1, _ in IMPR_P:
    xs_ = np.arange(x0, x1 + 1e-6, 0.0034); ys_ = np.arange(y0, y1 + 1e-6, 0.0034); X_, Y_ = np.meshgrid(xs_, ys_, indexing="ij")
    bm = griglia_pts(np.stack([X_, Y_, np.full_like(X_, 0.0008)], -1))
    if next(iter(bm.faces)).normal[2] < 0:
        for f in bm.faces: f.normal_flip()
    ogg(nome, bm, 0.004, TER_B[0], foglio=0.0006, extra=colore_pav)
if MURO:
    zs_g = np.arange(0.0, R.misura("quota_appesa") + 0.6, passo_g); X_, Z_ = np.meshgrid(xs_g, zs_g, indexing="ij")
    bm = griglia_pts(np.stack([X_, np.full_like(X_, YW), Z_], -1))
    if next(iter(bm.faces)).normal[1] > 0:
        for f in bm.faces: f.normal_flip()
    colm = lambda P, N, c: mescola(mescola(c, np.ones(len(P)), TIN["intonaco"], 0.95), smooth(0.45, 0.75, rumore(P, 3, 4, 77)), TIN["intonaco_scuro"], 0.4)
    ogg("muro", bm, 0.004, TIN["intonaco"], foglio=0.012, extra=colm); unisci("muro", "pavimento")
    for nome, x0, x1, z0, z1 in IMPR_M:
        xs_ = np.arange(x0, x1 + 1e-6, 0.0034); zs_ = np.arange(z0, z1 + 1e-6, 0.0034); X_, Z_ = np.meshgrid(xs_, zs_, indexing="ij")
        bm = griglia_pts(np.stack([X_, np.full_like(X_, YW - 0.0008), Z_], -1))
        if next(iter(bm.faces)).normal[1] > 0:
            for f in bm.faces: f.normal_flip()
        ogg(nome, bm, 0.004, TIN["intonaco"], foglio=0.0006, extra=colm)

# ---------------------------------------------------------------- segni e note
if GRIG: difetto("intreccio", "vimini ingrigiti dove prendono luce e umido", R.dati["segni"]["ingrigito"]["motivo"])
if MACCH: difetto("fondo", "macchie scure sul fondo", R.dati["segni"]["macchie"]["motivo"])
if BCONS: difetto("bordo", "bordo e manico scuriti dalle mani", R.dati["segni"]["bordo_consumato"]["motivo"])
if COLR == "strisce_tinte" and not GIORNO: difetto("colore", "tre fasce di trama tinta", "colore della scheda delle variabili")
if COLR == "strisce_tinte" and GIORNO: non_si_applica("colore", "verghe a giorno, niente trama da tingere")
if GIORNO: non_si_applica("fondo", "verghe a giorno, senza fondo")
LATO_P = None
