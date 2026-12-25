# Forma della macrocategoria SECCHIO (cavi aperti con un manico: secchio a doghe, mastello a due prese, mungitoio con
# una doga lunga, secchio di cuoio cucito, secchio di lamiera chiodata). Struttura minima: un corpo cavo aperto in alto
# (doghe + fondo + cerchi, oppure cuoio, oppure lamiera) e un modo di prenderlo (manico ad arco, corda, doghe alte forate).
# Tutto il resto viene dalla scheda delle variabili (ricerca-reale/schede-variabili/secchio.json, mappata in
# regole/secchio.json «variabili»): tipo, uso, cerchi, manico, contenuto, posizione, legno.
# La esegue l'anello «forma» della catena con R, CTX, SEME_P. Asse del secchio: Z locale, piede a z = 0, «davanti» = -Y;
# le due orecchie del manico stanno sull'asse X. Simmetrico di forma; l'asimmetria viene da fattura (doghe di larghezza
# diversa, orlo non pari) e da uso (orlo consumato, piede marcio, cerchio sceso), sempre con un motivo nel registro DIFETTI.
import bpy, bmesh, math, json, os
import numpy as np
from mathutils import Matrix
from legno import *
import legno
from regole import CARTELLA_REGOLE

def _matd(nome): return json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", nome + ".json"), encoding="utf-8"))
def _mat(nome): return {k: lin(v) for k, v in _matd(nome)["colori"].items()}
FER = _mat("metallo-ferro_battuto"); VER = _mat("verghe-nocciolo"); TIN = _mat("tinte-contenuti_e_segni"); OTT = _mat("stoviglia-ottone_bronzo")
PIE = [lin(t) for t in _matd("pietra-calcare-chiaro")["tinte"]] if "tinte" in _matd("pietra-calcare-chiaro") else [TIN["pietra_pozzo"]]

TIPO = R.scheda("tipo") or "secchio_a_doghe"; USO = R.scheda("uso") or "acqua_dal_pozzo"; CERCHI = R.scheda("cerchi") or "ferro"
MANICO = R.scheda("manico") or "ferro_ad_arco"; CONT = R.scheda("contenuto") or "vuoto"; POS = R.scheda("posizione") or "a_terra_in_cucina"
_var = R.registro.get("variabili", {})
def non_si_applica(g, perche):
    if g in _var: _var[g]["stato"] = f"non si applica: {perche}"
def nota(g, testo):
    if g in _var: _var[g]["nota"] = testo
RR = R.caso("secchio")
LUS = float(R.lusso if R.lusso is not None else 0.2)
DOGHE = TIPO in ("secchio_a_doghe", "mastello_a_due_prese", "mungitoio_con_una_doga_lunga")
CUOIO = TIPO == "secchio_di_cuoio"; LAMIERA = TIPO == "secchio_di_metallo"
MASTELLO = TIPO == "mastello_a_due_prese"; MUNG = TIPO == "mungitoio_con_una_doga_lunga"

# ---------------------------------------------------------------- coerenze che la scelta del master può aver scavalcato
if not DOGHE: non_si_applica("cerchi", "cuoio e lamiera non hanno cerchi"); non_si_applica("legno", "non è di legno"); CERCHI = None
if MASTELLO and MANICO != "doga_forata": non_si_applica("manico", "il mastello si prende dalle due doghe forate"); MANICO = "doga_forata"
if MUNG and MANICO != "doga_forata": non_si_applica("manico", "il mungitoio si prende dalla doga lunga"); MANICO = "doga_forata"
if CUOIO and MANICO != "corda": non_si_applica("manico", "il secchio di cuoio ha una corda passata negli occhielli"); MANICO = "corda"
if LAMIERA and MANICO == "doga_forata": non_si_applica("manico", "la lamiera non ha doghe: manico ad arco"); MANICO = "ferro_ad_arco"
if POS == "appeso" and CONT != "vuoto": non_si_applica("contenuto", "appeso al piolo è vuoto"); CONT = "vuoto"
if MASTELLO and POS in ("appeso", "in_mano"): non_si_applica("posizione", "il mastello sta a terra"); POS = "a_terra_in_cucina"
if CONT == "latte" and USO != "mungitura": nota("contenuto", "latte fuori dalla mungitura: lo si porta in casa")
LIQUIDO = CONT in ("acqua", "latte") or (CONT == "altro" and USO in ("bucato", "bottega", "acqua_dal_pozzo", "mungitura"))

# ---------------------------------------------------------------- misure
H = R.misura("alto_" + TIPO); D = R.misura("diametro_su_alto_" + TIPO) * H
BF = R.misura("bocca_su_fondo_mastello") if MASTELLO else (R.misura("bocca_su_fondo") if DOGHE else (0.92 if CUOIO else 1.12))
RM = D / 2; RF = 2 * RM / (1 + BF); RB = RF * BF                                 # raggi esterni al piede e alla bocca
PANCIA = 0.004 * D if DOGHE else 0.0
def r_est(z):
    t = np.clip(np.asarray(z, float) / H, 0, 1.4); return RF + (RB - RF) * t + PANCIA * np.sin(np.pi * np.clip(t, 0, 1))
SP = R.misura("spessore_doga") if DOGHE else (R.misura("spessore_cuoio") if CUOIO else R.misura("lamiera"))
CAPR = R.misura("capruggine") if DOGHE else 0.0
Z_F = CAPR + 0.006 if DOGHE else 0.004                                         # centro del fondo
TH_F = max(0.012, SP * 1.05)
VOX = float(np.clip(SP / 6, 0.0018, 0.003))
M = {"tipo": TIPO, "alto": round(H, 3), "diametro_medio": round(D, 3), "bocca_su_fondo": round(BF, 3), "spessore": round(SP, 4)}
difetto("secchio", f"{TIPO.replace('_', ' ')} alto {H:.2f} m, largo {D:.2f} m", "tipo e misure dalla scheda delle variabili")

FESS = R.segno("fessure_secco") if (DOGHE and CONT == "vuoto") else None
SCIV = R.segno("cerchio_scivolato") if DOGHE else None
CAMBIO = R.segno("doga_sostituita") if DOGHE else None
ORLO = R.segno("orlo_consumato"); MARCIO = R.segno("piede_marcio") if DOGHE else None
RUGG = R.segno("ruggine") if (CERCHI == "ferro" or MANICO == "ferro_ad_arco" or LAMIERA) else None
N_AMM = R.conta("ammaccature") if LAMIERA else 0
CUC = R.segno("cucitura_aperta") if CUOIO else None
MUSC = R.segno("muschio") if POS == "al_pozzo" else None
QUERCIA = ((R.usate.get("legno") or {}).get("id", "") in ("legno.quercia", "legno.castagno"))   # legni col tannino: il ferro li annerisce

# livello del contenuto
LIV = (Z_F + TH_F / 2) + (H - Z_F) * R.misura("riempimento") if CONT != "vuoto" else None
if LIV is not None: LIV = min(LIV, H - 0.035)

# ---------------------------------------------------------------- costruttori di maglia
def griglia(Pg, chiudi_u=False):
    """Superficie da una griglia di punti (ni, nj, 3); chiudi_u = la seconda direzione fa il giro."""
    bm = bmesh.new(); ni, nj = Pg.shape[:2]
    V = [[bm.verts.new(tuple(map(float, Pg[i, j]))) for j in range(nj)] for i in range(ni)]
    for i in range(ni - 1):
        for j in range(nj if chiudi_u else nj - 1):
            j2 = (j + 1) % nj; bm.faces.new((V[i][j], V[i + 1][j], V[i + 1][j2], V[i][j2]))
    bm.normal_update(); return bm

def doga(a0, a1, ztop, tfun, rfun, nz=22, na=5, zbase=None):
    """Doga curva fra gli angoli a0..a1; ztop(u) (u 0..1 attraverso la doga) è la cima, zbase(u) il piede.
    Superficie esterna rfun(z, a), interna rfun - tfun(z): lo spessore porta smusso della capruggine e scanalatura del fondo."""
    bm = bmesh.new(); us = np.linspace(0, 1, na + 1); As = a0 + (a1 - a0) * us; ss = np.linspace(0, 1, nz)
    O = [[None] * (na + 1) for _ in ss]; I = [[None] * (na + 1) for _ in ss]
    for j, (u, a) in enumerate(zip(us, As)):
        zt = float(ztop(u)); zb = float(zbase(u)) if zbase else 0.0
        for i, s in enumerate(ss):
            s2 = s if zt - zb < 0.05 else s
            z = zb + (zt - zb) * s2; ro = float(rfun(z, a)); ti = float(tfun(z, zt))
            O[i][j] = bm.verts.new((ro * math.cos(a), ro * math.sin(a), z))
            I[i][j] = bm.verts.new(((ro - ti) * math.cos(a), (ro - ti) * math.sin(a), z))
    n = len(ss)
    for i in range(n - 1):
        for j in range(na):
            bm.faces.new((O[i][j], O[i][j + 1], O[i + 1][j + 1], O[i + 1][j])); bm.faces.new((I[i][j], I[i + 1][j], I[i + 1][j + 1], I[i][j + 1]))
        bm.faces.new((O[i][0], O[i + 1][0], I[i + 1][0], I[i][0])); bm.faces.new((O[i][na], I[i][na], I[i + 1][na], O[i + 1][na]))
    for j in range(na):
        bm.faces.new((O[0][j], I[0][j], I[0][j + 1], O[0][j + 1])); bm.faces.new((O[-1][j], O[-1][j + 1], I[-1][j + 1], I[-1][j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm

def fascia(z0, z1, scosta, a0=0.0, a1=2 * math.pi, lati=96, bombata=0.0, rf=None):
    """Superficie aperta di un cerchio (normali verso fuori) fra a0 e a1, da ispessire con «foglio»."""
    rf = rf or r_est; giro = abs(a1 - a0 - 2 * math.pi) < 1e-6
    n = lati if giro else max(6, int(lati * (a1 - a0) / (2 * math.pi)) + 1)
    As = np.linspace(a0, a1, n, endpoint=not giro); zs = np.linspace(z0, z1, 4)
    Pg = np.zeros((4, n, 3))
    for i, z in enumerate(zs):
        b = bombata * math.sin(math.pi * i / 3)
        r = float(rf(z)) + scosta + b
        Pg[i, :, 0] = r * np.cos(As); Pg[i, :, 1] = r * np.sin(As); Pg[i, :, 2] = z
    return griglia(Pg, chiudi_u=giro)

def tubo(pts, r, giri=10, chiudi=True):
    pts = np.asarray(pts, float); tg = np.gradient(pts, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None] + 1e-12
    up = np.array([0.0, 0.0, 1.0]); bm = bmesh.new(); an = []
    rr = np.broadcast_to(np.asarray(r, float), (len(pts),)); prec = None
    for p, t, r_ in zip(pts, tg, rr):
        a = np.cross(t, up if abs(t[2]) < 0.9 else np.array([1.0, 0, 0])); a /= np.linalg.norm(a)
        if prec is not None and np.dot(a, prec) < 0: a = -a
        prec = a; b = np.cross(t, a)
        an.append([bm.verts.new(tuple(p + r_ * (math.cos(f) * a + math.sin(f) * b))) for f in np.linspace(0, 2 * math.pi, giri, endpoint=False)])
    for i in range(len(an) - 1):
        for j in range(giri): bm.faces.new((an[i][j], an[i][(j + 1) % giri], an[i + 1][(j + 1) % giri], an[i + 1][j]))
    if chiudi: bm.faces.new(an[0][::-1]); bm.faces.new(an[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm

def fitto(pts, passo=0.003):
    pts = np.asarray(pts, float); Ls = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    s = np.linspace(0, Ls[-1], max(2, int(Ls[-1] / passo) + 1)); return np.c_[[np.interp(s, Ls, pts[:, i]) for i in range(3)]].T

def liscia(pts, passo=0.003):
    """Curva per punti addolcita (Catmull-Rom) e ricampionata fitta."""
    P = np.asarray(pts, float); P = np.r_[P[:1] * 2 - P[1:2], P, P[-1:] * 2 - P[-2:-1]]; out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for t in np.linspace(0, 1, 8, endpoint=False):
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(P[-2]); return fitto(np.array(out), passo)

def cumulo(cx, cy, z0, lx, ly, h, esp=2.4, gonfio=0.0, giri=None):
    bm = bmesh.new(); n = giri or int(np.clip(2 * (lx + ly) / 0.01, 20, 120)); an = []
    th = np.linspace(0, 2 * math.pi, n, endpoint=False); ca, sa = np.cos(th), np.sin(th)
    def se(c): return np.sign(c) * np.abs(c) ** (2 / esp)
    for t in np.linspace(0, 1, 10):
        k = 0.98 if t == 0 else math.sqrt(max(0.0, 1 - t ** 2)) * (1 + gonfio * math.sin(math.pi * min(1, t * 1.6)))
        an.append([bm.verts.new((cx + lx / 2 * k * se(a), cy + ly / 2 * k * se(b), z0 + h * t)) for a, b in zip(ca, sa)])
    top = bm.verts.new((cx, cy, z0 + h))
    for A, B in zip(an, an[1:]):
        for i in range(n): bm.faces.new((A[i], A[(i + 1) % n], B[(i + 1) % n], B[i]))
    bm.faces.new(an[0][::-1])
    for i in range(n): bm.faces.new((an[-1][i], an[-1][(i + 1) % n], top))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm

def corda_pts(path, r, nome, unito, posa, colore=None):
    """Corda a tre trefoli ritorti attorno al percorso (passo del ritorto ~ 6 r): ogni trefolo è un tubo a elica."""
    path = liscia(path, min(0.004, r * 0.8)); tg = np.gradient(path, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None] + 1e-12
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    a_ = np.cross(tg, [0, 0, 1.0]); bad = np.linalg.norm(a_, axis=1) < 0.2; a_[bad] = np.cross(tg[bad], [1.0, 0, 0])
    a_ /= np.linalg.norm(a_, axis=1)[:, None]
    for i in range(1, len(a_)):
        if np.dot(a_[i], a_[i - 1]) < 0: a_[i] = -a_[i]
    b_ = np.cross(tg, a_); col = colore if colore is not None else TIN["corda"]
    for k in range(3):
        f = s * 2 * math.pi / (6.5 * r) + k * 2 * math.pi / 3
        P = path + (np.cos(f)[:, None] * a_ + np.sin(f)[:, None] * b_) * r * 0.5
        pezzo(f"{nome}_trefolo_{k + 1}", tubo(P, r * 0.58, 8), max(0.0012, r * 0.35), 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=col * (0.92 + 0.08 * k),
              posa=posa, extra=lambda P_, N_, c: mescola(c, smooth(0.3, 0.8, rumore(P_, 60, 3, 77)), COL["sporco"], 0.35 * K["usura"]))
        unisci(f"{nome}_trefolo_{k + 1}", f"{nome}_trefolo_*", *unito)
    return path

def nodo(nome, centro, r, posa, unito, colore=None):
    """Nodo di arresto: tre giri stretti della corda attorno a un punto (bozzo a spire)."""
    c = np.asarray(centro, float); col = colore if colore is not None else TIN["corda"]
    for k in range(3):
        t = np.linspace(0, 2 * math.pi, 30); ax = k * math.pi / 3
        P = np.c_[np.cos(t) * r * 1.1, np.sin(t) * r * 1.1 * math.cos(ax), np.sin(t) * r * 1.1 * math.sin(ax)] + c
        pezzo(f"{nome}_giro_{k + 1}", tubo(P, r * 0.62, 8, chiudi=False), max(0.0012, r * 0.35), 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=col, posa=posa)
        unisci(f"{nome}_giro_{k + 1}", f"{nome}_giro_*", *unito)

# ---------------------------------------------------------------- posa del tutto: a terra, sulla lastra del pozzo, appeso
DZ = 0.0; TR_A = None
def mondo(P):
    Q = P.copy()
    if TR_A is not None: Q = TR_A(Q)
    Q[:, 2] += DZ; return Q

# ---------------------------------------------------------------- tinte (coordinate locali del secchio)
A_DAV = -math.pi / 2
def _ang(P): return np.arctan2(P[:, 1], P[:, 0])
def stemma(P, c, a0, rr, zc, h):
    """Secchio del fuoco: scudo dipinto (rosso) con croce (ocra), bordi netti; la pittura si sfoglia a scaglie
    nette sugli spigoli e dove si impugna (come sui secchi del fuoco dipinti conservati), mai a macchie sfumate."""
    da = ((_ang(P) - a0 + math.pi) % (2 * math.pi)) - math.pi; u = da * rr; v = P[:, 2] - zc
    w = h * 0.42; vn = v / h                                                     # scudo: lati dritti e punta in basso
    lim = np.where(vn > -0.1, w, w * np.sqrt(np.clip((vn + 0.5) / 0.4, 0, 1)))
    dentro = np.minimum(lim - np.abs(u), np.minimum(h * 0.5 - v, v + h * 0.5))
    m_sc = smooth(-0.0006, 0.0006, dentro)
    croce = ((np.abs(u) < h * 0.07) | (np.abs(v - h * 0.08) < h * 0.07)) & (dentro > h * 0.1)
    scaglie = (rumore(P, 140, 2, 87) > 0.62) & (rumore(P, 18, 2, 89) > 0.35)    # scaglie piccole raccolte in zone
    bordo = smooth(0.004, 0.0, dentro)                                           # la pittura salta prima sul bordo
    salta = scaglie | ((rumore(P, 160, 2, 91) > 0.62) & (bordo > 0.5))
    c = mescola(c, m_sc * ~salta, TIN["pittura_rossa"], 0.92)
    c = mescola(c, croce * ~salta, TIN["pittura_ocra"], 0.92)
    return c
def stemma_decalco(a0, rfun, zc, h, base, unito, seme=0):
    """Secchio del fuoco: scudo dipinto (rosso) con croce (ocra) come VELO di vernice a sé (0,4 mm), con il contorno
    vero e non a pixel. La vernice salta prima sul bordo: il contorno è rosicchiato a tacche di 1-3 mm (scaglie),
    e dentro, dove si impugna e si urta, lascia vedere il fondo a scaglie piccole e nette."""
    g = np.random.default_rng(SEME_P * 31 + seme)
    def contorno_scudo(t):                    # t 0..1 in senso antiorario, centro in (0, 0.05 h)
        pts = []
        for x in np.linspace(-0.42, 0.42, 60): pts.append((x, 0.5))          # lato alto
        for v in np.linspace(0.5, -0.1, 50): pts.append((0.42, v))          # fianco
        for a in np.linspace(0, 1, 70):                                      # curva alla punta
            pts.append((0.42 * (1 - a) ** 1.25 * math.cos(a * 0.35), -0.1 - 0.4 * math.sin(a * math.pi / 2)))
        P_ = np.array(pts); P_ = np.r_[P_, (P_[::-1] * [-1, 1])[1:-1]]
        return P_ * h
    def contorno_croce():
        q = 0.075; L = 0.30; c = (0.0, 0.08)
        poly = [(-q, L), (q, L), (q, q), (L * 0.8, q), (L * 0.8, -q), (q, -q), (q, -L), (-q, -L), (-q, -q), (-L * 0.8, -q), (-L * 0.8, q), (-q, q)]
        P_ = np.array(poly + poly[:1]) + c; out = []
        for A, B in zip(P_, P_[1:]):
            for t in np.linspace(0, 1, 14, endpoint=False): out.append(A + (B - A) * t)
        return np.array(out) * h
    def velo(nome, outline, c0, scosta, colore, rosicchia):
        n = len(outline); cen = np.asarray(c0) * h
        d = outline - cen; rr = np.linalg.norm(d, axis=1); ang = np.arctan2(d[:, 1], d[:, 0])
        # tacche del bordo: scaglie di 1-3 mm in punti a caso, più fitte in basso (dove si posa e si urta)
        tac = np.zeros(n)
        for _ in range(int(rosicchia)):
            k = int(g.integers(0, n)); w_ = int(g.integers(2, 7)); prof = g.uniform(0.001, 0.003)
            idx = (np.arange(-w_, w_ + 1) + k) % n; tac[idx] = np.maximum(tac[idx], prof * (1 - np.abs(np.arange(-w_, w_ + 1)) / (w_ + 1)))
        rr2 = np.maximum(rr - tac, rr * 0.5)
        S = np.r_[np.linspace(0.02, 0.8, 6), np.linspace(0.84, 1.0, 6)]
        Pg = np.zeros((len(S), n, 3))
        for i, s_ in enumerate(S):
            u = cen[0] + rr2 * s_ * np.cos(ang); v = cen[1] + rr2 * s_ * np.sin(ang); z = zc + v
            r = rfun(z) + scosta; a = a0 + u / r
            Pg[i, :, 0] = r * np.cos(a); Pg[i, :, 1] = r * np.sin(a); Pg[i, :, 2] = z
        bm = griglia(Pg, chiudi_u=True)
        sotto = [v for v in bm.verts if any(a_ - 0.001 < v.co.z < b_ + 0.001 for a_, b_ in FASCE)]   # la vernice passa sotto i cerchi
        cc = bm.verts.new(tuple(map(float, Pg[0].mean(0))))
        bm.verts.ensure_lookup_table()
        for j in range(n): bm.faces.new((cc, bm.verts[(j + 1) % n], bm.verts[j]))
        if sotto: bmesh.ops.delete(bm, geom=sotto, context="VERTS")
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        def _ex(P, N, c, colore=colore):
            sc = (rumore(P, 170, 2, 87 + seme) > 0.7) & (rumore(P, 14, 2, 89 + seme) > 0.2)     # scaglie interne
            return mescola(c, sc, base, 1.0)
        pezzo(nome, bm, 0.002, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=colore, foglio=0.0004, extra=_ex, posa=mondo)
        unisci(nome, *unito)
    def _aderisci():
        # dopo la forma (rifusione, gonfi, ammaccature) la vernice si stende sulla superficie vera del corpo: ogni punto
        # del velo prende il raggio del punto di corpo più vicino (in angolo e quota) più 0,5 mm
        from scipy.spatial import cKDTree
        import fnmatch
        corpi = [o for o in legno.pezzi if any(fnmatch.fnmatch(o.name, u) for u in unito)]
        if not corpi: return
        Q = np.concatenate([leggi(o)[0] for o in corpi]); rq = np.hypot(Q[:, 0], Q[:, 1]); aq = np.arctan2(Q[:, 1], Q[:, 0])
        sel = np.abs(((aq - a0 + math.pi) % (2 * math.pi)) - math.pi) < 1.2; Q, rq, aq = Q[sel], rq[sel], aq[sel]
        T = cKDTree(np.c_[aq * rq.mean(), Q[:, 2]])
        for o in legno.pezzi:
            if not o.name.startswith("stemma_"): continue
            P, _ = leggi(o); r = np.hypot(P[:, 0], P[:, 1]); a = np.arctan2(P[:, 1], P[:, 0])
            d, i = T.query(np.c_[a * rq.mean(), P[:, 2]], k=8); rt = np.percentile(rq[i], 80, axis=1) + (0.0007 if o.name == "stemma_scudo" else 0.0013)
            rn = rt + (r - r.min()) * 0.3; P[:, 0] = rn * np.cos(a); P[:, 1] = rn * np.sin(a); scrivi(o, P)
    legno.dopo("forma", _aderisci)
    velo("stemma_scudo", contorno_scudo(None), (0.0, 0.05), 0.0004, TIN["pittura_rossa"], 26)
    velo("stemma_croce", contorno_croce(), (0.0, 0.08), 0.0009, TIN["pittura_ocra"], 14)
    unisci("stemma_croce", "stemma_scudo")
    difetto("stemma", "scudo rosso con croce ocra dipinto davanti, vernice scrostata sul contorno", "secchio del fuoco: segnato perché lo si riconosca e si riporti")
def colature(P, z_bordo, n, lmin, lmax, seme, verso=-1):
    """Colature verticali che partono da un bordo (sotto un cerchio, giù dall'orlo): strette, di lunghezza diversa."""
    a = _ang(P); g = np.random.default_rng(seme); fasi = g.random(n) * 2 * math.pi; out = np.zeros(len(P))
    for k in range(n):
        ac = g.random() * 2 * math.pi; larg = g.uniform(0.006, 0.016) / max(RM, 0.05); lun = g.uniform(lmin, lmax)
        da = np.abs(((a - ac + math.pi) % (2 * math.pi)) - math.pi)
        dz = (z_bordo - P[:, 2]) * (-verso)                        # distanza dal bordo nel verso della colatura
        restr = larg * (1 - 0.7 * np.clip(dz / lun, 0, 1))         # si stringe in fondo
        out = np.maximum(out, smooth(restr, restr * 0.3, da) * smooth(lun, lun * 0.6, dz) * (dz > -0.002))
    return out

FASCE = []             # (z0, z1) di tutti i cerchi: lo stemma dipinto passa sotto
ZC_FERRO = []          # quote del bordo basso dei cerchi di ferro (colature di tannino e ruggine)
def tinta_doga(P, N, c, k, interna_r):
    z = P[:, 2]; a = _ang(P); r = np.hypot(P[:, 0], P[:, 1])
    dentro = (r < interna_r(z) + SP * 0.35) & (z > Z_F)
    c = c * TONO[k % len(TONO)]                                   # ogni doga viene da un punto diverso del tronco: tono suo
    c = mescola(c, smooth(0.0035, 0.0, np.minimum(np.abs(((a - A_D0[k] + math.pi) % (2 * math.pi)) - math.pi), np.abs(((a - A_D1[k] + math.pi) % (2 * math.pi)) - math.pi)) * r) * (1 - dentro), COL["sporco"], 0.6)   # sporco nei giunti
    if k == DOGA_NUOVA: c = mescola(c, np.ones(len(P)), COL["chiaro"], 0.42)
    if LIQUIDO and LIV is not None:                               # bagnato sotto il pelo, dentro; alone del livello
        c = mescola(c, dentro * smooth(LIV + 0.01, LIV - 0.01, z), TIN["legno_bagnato"], 0.75)
        c = mescola(c, dentro * smooth(0.006, 0.0, np.abs(z - LIV - 0.004)), COL["sporco"], 0.5)
    if USO == "acqua_dal_pozzo":                                  # il secchio del pozzo è sempre un po' bagnato e grigio fuori
        c = mescola(c, np.ones(len(P)), TIN["grigio_esposto"], 0.25)
        c = mescola(c, smooth(H * 0.45, 0.0, z) * (1 - dentro), TIN["legno_bagnato"], 0.35)
    if USO == "bucato": c = mescola(c, np.ones(len(P)) * smooth(-0.3, 0.7, rumore(P, 6, 3, 13)), TIN["lisciva"], 0.35)   # lisciva: legno sbiancato e grigio
    if USO == "mungitura" or CONT == "latte":                     # latte seccato dentro, sotto l'orlo
        # anello netto dove il secchio si ferma pieno (fino a 1 cm sotto il segno), con qualche goccia che cola
        zl = H - 0.045; anello = smooth(0.0015, 0.0, np.abs(z - zl) - 0.004) * (rumore(P, 90, 2, 15) > -0.35)
        c = mescola(c, dentro * np.maximum(anello, colature(P, zl - 0.004, 7, 0.006, 0.02, 15) * 0.7), TIN["latte_rappreso"], 0.55)
    if USO == "bottega":                                          # pece e colla colate giù dall'orlo
        c = mescola(c, colature(P, H, 5, 0.03, 0.12, 21), TIN["pece"], 0.85)
    for zf in ZC_FERRO:                                           # sotto i cerchi di ferro: tannino nero sulla quercia, ruggine sugli altri
        if RUGG is None: break
        m = colature(P, zf, 9, 0.015, 0.07, 31 + int(zf * 1000)) * (1 - dentro)
        c = mescola(c, m, TIN["tannino_ferro"] if QUERCIA else TIN["ruggine"], 0.7 * RUGG)
        c = mescola(c, smooth(0.008, 0.0, np.abs(z - zf + 0.002)) * (1 - dentro), TIN["tannino_ferro"] if QUERCIA else TIN["ruggine"], 0.5 * RUGG)
    if ORLO:                                                      # orlo consumato: più chiaro dove si sfrega
        c = mescola(c, smooth(H - 0.012, H, z) * smooth(-0.2, 0.6, rumore(P, 20, 3, 17)), COL["consumato"], 0.5 * ORLO)
    if MARCIO:                                                    # piede marcio: scuro e sfibrato
        c = mescola(c, smooth(0.035 * MARCIO + 0.01, 0.0, z) * smooth(-0.6, 0.4, rumore(P, 40, 4, 19)), TIN["legno_bagnato"] * 0.6, 0.85)
    if MUSC:                                                      # muschio nelle fessure basse e al piede
        c = mescola(c, smooth(0.09, 0.0, z) * smooth(0.15, 0.7, rumore(P, 25, 4, 23)) * (1 - dentro), TIN["muschio"], 0.8 * MUSC)
    if POS == "stalla":
        c = mescola(c, smooth(0.08, 0.0, z) * smooth(0.0, 0.6, rumore(P, 12, 4, 25)) * (1 - dentro), TIN["letame"], 0.6)
    if USO == "fuoco":                                            # secchio del fuoco: croce dipinta sulla doga davanti
        pass                                                      # stemma dipinto: decalco a parte (stemma_decalco), bordi netti
    return c

def tinta_ferro(P, N, c):
    if RUGG:
        c = mescola(c, smooth(0.05, 0.7, rumore(P, 45, 4, 61)) * (0.55 + 0.45 * smooth(H, 0.0, P[:, 2])), FER["ruggine"], 0.85 * RUGG)
    if ORLO: c = mescola(c, smooth(0.6, 1.0, np.clip(N[:, 2], 0, 1) + 0.3 * rumore(P, 30, 3, 63)), FER["chiaro"], 0.4 * ORLO)
    return c

def tinta_verga(P, N, c):
    a = _ang(P)
    c = mescola(c, np.ones(len(P)), VER["scuro"], 0.35)
    c = mescola(c, smooth(0.2, 0.8, rumore(P, 9, 3, 75)), TIN["muschio"], 0.18)
    c = mescola(c, (np.abs(((a * RM / 0.006) % 1) - 0.5) < 0.08) * smooth(0.5, 0.9, rumore(P, 50, 2, 79)), VER["corteccia"] * 1.6, 0.6)   # lenticelle chiare
    c = mescola(c, smooth(0.4, 0.9, np.sin(a * 70 + 2 * rumore(P, 30, 3, 71))), VER["scuro"], 0.45)    # nodi e lenticelle della corteccia
    c = mescola(c, smooth(0.85, 0.98, rumore(P, 90, 2, 73)), VER.get("legatura", c[0]), 0.5)          # scaglie di corteccia saltate
    return c

# ================================================================ corpo a DOGHE (secchio, mastello, mungitoio)
DOGA_NUOVA = -1; ORECCHIE = {}; NOMI_DOGHE = []; TONO = [1.0]; A_D0 = {}; A_D1 = {}
if DOGHE:
    circ = 2 * math.pi * RM
    N_D = int(np.clip(round(circ / R.misura("larghezza_doga")), 10, 26))
    w = 1 + 0.2 * K["asimmetria"] * (RR.random(N_D) - 0.5)
    TONO = list(0.86 + 0.26 * RR.random(N_D))
    # le doghe del manico stanno sull'asse X: la doga 0 è centrata a 0 rad, quella opposta a π
    a = np.concatenate([[0], np.cumsum(w / w.sum() * 2 * math.pi)]); a -= (a[0] + a[1]) / 2
    k_op = int(np.argmin(np.abs(((a[:-1] + a[1:]) / 2 - math.pi + math.pi) % (2 * math.pi) - math.pi)))
    if MUNG:
        # la doga lunga è più larga: si ridistribuisce la larghezza
        w[0] *= 1.5; a = np.concatenate([[0], np.cumsum(w / w.sum() * 2 * math.pi)]); a -= (a[0] + a[1]) / 2
        ORECCHIE = {0: ("lunga", R.misura("doga_lunga"))}
    elif MASTELLO:
        ORECCHIE = {0: ("presa", R.misura("presa")), k_op: ("presa", R.misura("presa"))}
    elif MANICO in ("ferro_ad_arco", "corda", "doga_forata"):
        e_ = R.misura("orecchia") * (1.6 if MANICO == "doga_forata" else 1.0)
        ORECCHIE = {0: ("orecchia", e_), k_op: ("orecchia", e_)}
    CAMBIO_ = CAMBIO
    if CAMBIO_:
        DOGA_NUOVA = int(RR.choice([i for i in range(N_D) if i not in ORECCHIE]))
    gap0 = 0.0005 + (R.misura("fessura_secco") * FESS if FESS else 0.0)
    # fessure del secco: non tutte uguali, alcune doghe si aprono di più (la doga si ritira di più dove è più larga)
    gaps = np.full(N_D, 0.0005)
    if FESS:
        gaps += R.misura("fessura_secco") * FESS * RR.uniform(0.0, 1.0, N_D) ** 1.5
        difetto("doghe", f"fessure del secco fino a {gaps.max() * 1000:.1f} mm fra le doghe", R.dati["segni"]["fessure_secco"]["motivo"])
    scost = (RR.random(N_D) - 0.5) * 0.0014 * K["asimmetria"]                 # doga che sporge o rientra (fattura)
    alt = (RR.random(N_D) - 0.5) * 0.004 * K["asimmetria"]                    # orlo non pari: le doghe non sono pareggiate al millimetro
    # orlo consumato: tratti più bassi e arrotondati dove batte, scheggiature
    sch = []
    if ORLO:
        n_s = int(round(1 + 3 * ORLO))
        for _ in range(n_s): sch.append((float(RR.uniform(-math.pi, math.pi)), float(RR.uniform(0.04, 0.12)), float(RR.uniform(0.002, 0.007) * ORLO)))
        difetto("orlo", f"{n_s} tratti dell'orlo consumati e scheggiati", R.dati["segni"]["orlo_consumato"]["motivo"])
    def ab_orlo(ang):
        d = 0.0
        for ac, larg, prof in sch:
            da = abs(((ang - ac + math.pi) % (2 * math.pi)) - math.pi) * RM
            d = max(d, prof * float(smooth(larg, larg * 0.25, da)) * (0.7 + 0.3 * math.sin(ang * 90)))
        return d
    def t_doga(k):
        T = SP * (1.08 if k == DOGA_NUOVA else 1.0)
        def tf(z, zt, T=T):
            t = T
            t *= 0.55 + 0.45 * float(smooth(0.0, CAPR * 0.85, z))                  # smusso della capruggine al piede, dentro
            if abs(z - Z_F) < TH_F / 2 + 0.0015: t -= 0.0025                       # scanalatura del fondo
            t *= 1 - 0.3 * float(smooth(zt - 0.012, zt, z))                        # orlo assottigliato verso dentro
            return max(t, 0.004)
        return tf
    def r_int(z): return r_est(z) - SP
    piede_marcio = []
    if MARCIO:
        piede_marcio = list(RR.choice(N_D, size=max(2, int(N_D * 0.5 * MARCIO)), replace=False))
        difetto("piede", f"piede di {len(piede_marcio)} doghe marcio e sfibrato", R.dati["segni"]["piede_marcio"]["motivo"])
    for k in range(N_D):
        g = 0.5 * (gaps[k] + gaps[(k - 1) % N_D]) / RM
        a0, a1 = a[k] + gaps[(k - 1) % N_D] / 2 / RM, a[k + 1] - gaps[k] / 2 / RM
        A_D0[k], A_D1[k] = a0, a1
        rf = (lambda z, ang, s=scost[k]: float(r_est(z)) + s)
        tipo_o = ORECCHIE.get(k)
        def ztop(u, k=k, tipo_o=tipo_o, a0=a0, a1=a1):
            ang = a0 + (a1 - a0) * u; z = H + alt[k] - ab_orlo(ang)
            if tipo_o:
                e = tipo_o[1]
                if tipo_o[0] == "lunga": z += e * (1 - abs(2 * u - 1) ** 6) ** 0.5           # doga lunga: cima arrotondata appena
                else: z += e * max(0.0, 1 - abs(2 * u - 1) ** 2) ** 0.55                    # orecchia: cima tonda
            return z
        def zbase(u, k=k, a0=a0, a1=a1):
            if k not in piede_marcio: return 0.0
            ang = a0 + (a1 - a0) * u; return 0.006 * MARCIO * (0.5 + 0.5 * math.sin(ang * 140 + k)) + 0.002 * MARCIO
        na = 7 if tipo_o else 5; nz = 30 if tipo_o else 24
        bm = doga(a0, a1, ztop, t_doga(k), rf, nz=nz, na=na, zbase=zbase)
        if tipo_o:   # foro del manico (o della presa) con una booleana, radiale
            me = bpy.data.meshes.new("_d"); bm.to_mesh(me); bm.free(); o_ = bpy.data.objects.new("_d", me); bpy.context.scene.collection.objects.link(o_)
            ac = (a0 + a1) / 2; e = tipo_o[1]
            if tipo_o[0] == "lunga": rf_, hz = 0.013, H + e * 0.62
            elif tipo_o[0] == "presa": rf_, hz = 0.017, H + e * 0.5
            else: rf_, hz = (0.0065 if MANICO == "ferro_ad_arco" else 0.0085), H + e * 0.48
            ORECCHIE[k] = tipo_o + (hz, ac, rf_)
            rc = float(r_est(hz)); ct = cilindro(rf_, -0.1, 0.1, 18)
            mc = bpy.data.meshes.new("_c"); ct.to_mesh(mc); ct.free(); c_ = bpy.data.objects.new("_c", mc); bpy.context.scene.collection.objects.link(c_)
            Mx = Matrix.Translation((rc * math.cos(ac), rc * math.sin(ac), hz)) @ Matrix.Rotation(ac, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "Y")
            for v in c_.data.vertices: v.co = Mx @ v.co
            b_ = o_.modifiers.new("foro", "BOOLEAN"); b_.operation = "DIFFERENCE"; b_.object = c_; b_.solver = "EXACT"; applica(o_)
            bpy.data.objects.remove(c_); bm = bmesh.new(); bm.from_mesh(o_.data); bpy.data.objects.remove(o_)
        nome = f"doga_{k + 1:02d}"; NOMI_DOGHE.append(nome)
        def _loc(P, N, k=k):
            if k in piede_marcio:                                # testa sfibrata: il piede si sfrangia e rientra in modo irregolare
                m = smooth(0.03, 0.0, P[:, 2]) * MARCIO
                r = np.hypot(P[:, 0], P[:, 1]) + 1e-9; d = 0.0025 * m * (0.6 + 0.4 * rumore(P, 120, 3, 41 + k))
                P[:, 0] -= P[:, 0] / r * d; P[:, 1] -= P[:, 1] / r * d
            return P
        pezzo(nome, bm, VOX, 2, smusso=0.0016, spigoli=0.0011, locale=_loc,
              extra=lambda P, N, c, k=k: tinta_doga(P, N, c, k, lambda z: r_int(z)), posa=mondo)
        unisci(nome, "cerchio_*", "fondo_*")
    if CAMBIO: difetto(f"doga_{DOGA_NUOVA + 1:02d}", "doga più chiara e appena più spessa", R.dati["segni"]["doga_sostituita"]["motivo"])
    # fondo in assi (fibra lungo Y), incastrato nella scanalatura
    n_assi = R.scelta("assi_fondo"); rr = float(r_est(Z_F)) - SP + 0.0035
    xs = np.linspace(-rr, rr, n_assi + 1) + np.r_[0, (RR.random(n_assi - 1) - 0.5) * 0.25 * 2 * rr / n_assi, 0]
    for i in range(n_assi):
        x0, x1 = xs[i] + 0.0004, xs[i + 1] - 0.0004; xx = np.linspace(x0, x1, 10)
        su = [(x, math.sqrt(max(rr * rr - x * x, 1e-8))) for x in xx]; giu = [(x, -y) for x, y in reversed(su)]
        bm = prisma(su + giu, Z_F - TH_F / 2, Z_F + TH_F / 2)
        def tf(P, N, c):
            c = mescola(c, np.ones(len(P)), COL["sporco"], 0.25)
            if LIQUIDO: c = mescola(c, smooth(Z_F, Z_F + TH_F / 2, P[:, 2]), TIN["legno_bagnato"], 0.7)
            return c
        pezzo(f"fondo_{i + 1}", bm, VOX, 1, smusso=0.001, spigoli=0.0008, extra=tf, posa=mondo)
        unisci(f"fondo_{i + 1}", "doga_*")
    # cerchi
    zc = []
    zbasso = CAPR * 0.35 + 0.004; zalto = H - 0.022 - (0.01 if MASTELLO else 0.0)
    if CERCHI == "ferro":
        wf = R.misura("fascia_ferro")
        zc = [("ferro", zbasso, wf), ("ferro", zalto - wf, wf)]
        if H > 0.3 and not MASTELLO: zc.insert(1, ("ferro", H * 0.5 - wf / 2, wf))
    else:
        wl = R.misura("fascia_legno"); giri = R.scelta("giri_cerchio_legno")
        for z0 in (zbasso, zalto - wl * giri - 0.003 * (giri - 1)):
            for g in range(giri): zc.append(("verga", z0 + g * (wl + 0.003), wl))
        if H > 0.32 and not MASTELLO: zc.insert(len(zc) // 2, ("verga", H * 0.5 - wl / 2, wl))
    giu = int(RR.integers(0, len(zc))) if SCIV else -1
    for i, (tipo, z0, wz) in enumerate(sorted(zc, key=lambda x: x[1])):
        if i == giu and z0 > 0.05:
            z0 = max(0.002, z0 - SCIV); difetto(f"cerchio_{i + 1}", f"cerchio sceso di {SCIV * 100:.1f} cm", R.dati["segni"]["cerchio_scivolato"]["motivo"])
        nome = f"cerchio_{i + 1}"; aj = float(RR.uniform(-math.pi, math.pi))           # dove si chiude il cerchio
        FASCE.append((z0, z0 + wz))
        # sopra l'orecchia il cerchio non deve passare sul foro: i cerchi stanno sotto l'orlo, le orecchie sopra
        if tipo == "ferro":
            ZC_FERRO.append(z0)
            pezzo(nome, fascia(z0, z0 + wz, 0.0004), VOX, 2, smusso=0.0, spigoli=0.0, materia="metallo", colore=FER["base"], foglio=0.0028, extra=tinta_ferro, posa=mondo)
            unisci(nome, "doga_*")
            # sormonto chiodato: il capo del cerchio si sovrappone per qualche centimetro, due ribattini
            pezzo(nome + "_sormonto", fascia(z0 + 0.0008, z0 + wz - 0.0008, 0.0022, aj, aj + 0.05 / RM, lati=96), VOX, 2, smusso=0.0, spigoli=0.0, materia="metallo",
                  colore=FER["base"], foglio=0.0024, extra=tinta_ferro, posa=mondo)
            unisci(nome + "_sormonto", nome)
            for j, da in enumerate((0.012, 0.032)):
                ang = aj + da / RM; rr_ = float(r_est(z0 + wz / 2)) + 0.0028
                bm = cumulo(0, 0, 0, 0.0065, 0.0065, 0.0036, esp=2.0)
                def _rb(P, ang=ang, rr_=rr_, zz=z0 + wz / 2):
                    Q = np.empty_like(P); Q[:, 0] = (rr_ + P[:, 2]) * math.cos(ang) - P[:, 0] * math.sin(ang)
                    Q[:, 1] = (rr_ + P[:, 2]) * math.sin(ang) + P[:, 0] * math.cos(ang); Q[:, 2] = zz + P[:, 1]; return mondo(Q)
                pezzo(f"{nome}_ribattino_{j + 1}", bm, 0.0012, 2, smusso=0.0, spigoli=0.0, materia="metallo", colore=FER["base"], extra=tinta_ferro, posa=_rb)
                unisci(f"{nome}_ribattino_{j + 1}", nome + "_sormonto")
        else:
            # verga spaccata: corteccia fuori, bombata; i capi si incastrano con una tacca e il capo libero sporge e si assottiglia
            pezzo(nome, fascia(z0, z0 + wz, 0.0004, bombata=0.0022), VOX, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=VER["corteccia"], foglio=0.0045,
                  extra=tinta_verga, posa=mondo)
            unisci(nome, "doga_*")
            L_capo = float(RR.uniform(0.06, 0.1))
            def rf_capo(z, aj=aj): return float(r_est(z))
            bm = fascia(z0 + 0.0015, z0 + wz - 0.0015, 0.0044, aj, aj + L_capo / RM, lati=120, bombata=0.0008)
            def _capo(P, N, aj=aj, L=L_capo, z0=z0, wz=wz):    # il capo si assottiglia e si stacca un poco in punta
                a_ = np.arctan2(P[:, 1], P[:, 0]); t = np.clip(((a_ - aj) % (2 * math.pi)) * RM / L, 0, 1)
                zc_ = z0 + wz / 2; P[:, 2] = zc_ + (P[:, 2] - zc_) * (1 - 0.55 * t)
                r = np.hypot(P[:, 0], P[:, 1]); s = 1 - 0.0015 * t ** 2 / np.maximum(r, 0.05); P[:, 0] *= s; P[:, 1] *= s; return P
            pezzo(nome + "_capo", bm, VOX, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=VER["corteccia"], foglio=0.0035, locale=_capo, extra=tinta_verga, posa=mondo)
            unisci(nome + "_capo", nome)
    if RUGG and CERCHI == "ferro": difetto("cerchi", "ruggine sui cerchi e colature scure sotto (" + ("tannino della quercia" if QUERCIA else "ruggine") + ")", R.dati["segni"]["ruggine"]["motivo"])

# ================================================================ corpo di CUOIO cucito
if CUOIO:
    # guscio di cuoio (foglio spesso), cucitura verticale sul dietro, orlo arrotolato su un'anima di corda, piede con un rinforzo
    n_a, n_z = 120, 40; As = np.linspace(0, 2 * math.pi, n_a, endpoint=False); Zs = np.linspace(0.006, H - 0.008, n_z)
    Pg = np.zeros((n_z, n_a, 3))
    for i, z in enumerate(Zs):
        r = float(r_est(z)) * (1 + 0.012 * math.sin(math.pi * z / H))            # il cuoio si gonfia appena col peso dell'acqua
        Pg[i, :, 0] = r * np.cos(As); Pg[i, :, 1] = r * np.sin(As); Pg[i, :, 2] = z
    A_CUC = math.pi / 2                                                           # cucitura dietro (+Y)
    def tc(P, N, c):
        z = P[:, 2]; a = _ang(P)
        c = mescola(c, smooth(0.2, 0.9, rumore(P, 18, 4, 81)), TIN["cuoio_scuro"], 0.35)           # macchie e unto del cuoio
        c = mescola(c, smooth(0.5, 0.95, rumore(P, 120, 2, 83)) * 0.6, TIN["cuoio_scuro"], 0.4)      # grana
        if USO == "fuoco":   # secchio del fuoco: fascia dipinta e una croce
            pass                                                  # stemma: decalco a parte
        if LIQUIDO: c = mescola(c, smooth(H * 0.4, 0.0, z), TIN["cuoio_scuro"], 0.4)
        c = mescola(c, smooth(0.6, 1.0, -np.clip(N[:, 2], -1, 0) + 0.0) * 0.0, c[0], 0)
        return c
    def _gonfio(P, N):
        if CUC:      # un tratto della cucitura ha ceduto: il lembo si stacca di qualche mm
            a = _ang(P); da = ((a - A_CUC + math.pi) % (2 * math.pi)) - math.pi
            m = smooth(0.08, 0.0, np.abs(da)) * smooth(0.0, 0.05, P[:, 2] - H * 0.25) * smooth(0.05, 0.0, P[:, 2] - H * 0.55) * (da > 0)
            r = np.hypot(P[:, 0], P[:, 1]) + 1e-9; P[:, 0] += P[:, 0] / r * 0.006 * m * CUC; P[:, 1] += P[:, 1] / r * 0.006 * m * CUC
        return P
    pezzo("corpo_cuoio", griglia(Pg, chiudi_u=True), VOX, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["cuoio"], foglio=-SP, locale=_gonfio, extra=tc, posa=mondo)
    unisci("corpo_cuoio", "orlo_cuoio", "piede_cuoio", "fondo_cuoio")
    # lembo della cucitura (sovrapposto, 3 cm) con due file di punti
    wl = 0.03 / RM; zz = np.linspace(0.01, H - 0.012, 40); aa = np.linspace(A_CUC - wl / 2, A_CUC + wl / 2, 8)
    Pg = np.zeros((len(zz), len(aa), 3))
    for i, z in enumerate(zz):
        r = float(r_est(z)) * (1 + 0.012 * math.sin(math.pi * z / H)) + 0.0006
        Pg[i, :, 0] = r * np.cos(aa); Pg[i, :, 1] = r * np.sin(aa); Pg[i, :, 2] = z
    def tcu(P, N, c):
        a = _ang(P); da = (a - A_CUC) * RM; z = P[:, 2]
        pt = (np.abs(np.abs(da) - 0.009) < 0.0018) & (np.abs(((z / 0.009) % 1) - 0.5) < 0.22)
        c = mescola(c, pt, TIN["canapa"], 0.85)
        if CUC: c = mescola(c, pt * (da > 0) * (z > H * 0.25) * (z < H * 0.55), TIN["cuoio_scuro"], 0.95)
        return mescola(c, smooth(0.6, 1.0, np.abs(da) / 0.015), TIN["cuoio_scuro"], 0.5)
    pezzo("lembo_cuoio", griglia(Pg), VOX, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["cuoio"], foglio=0.0035, locale=_gonfio, extra=tcu, posa=mondo)
    unisci("lembo_cuoio", "corpo_cuoio")
    if CUC: difetto("cucitura", "un tratto della cucitura ha ceduto e il lembo si scosta", R.dati["segni"]["cucitura_aperta"]["motivo"])
    # orlo arrotolato (toro bombato) e piede rinforzato
    for nome, z, rr_ in (("orlo_cuoio", H - 0.011, 0.011), ("piede_cuoio", 0.012, 0.008)):
        R0 = float(r_est(z)) * (1 + 0.012 * math.sin(math.pi * z / H)) - SP * 0.3
        t = np.linspace(0, 2 * math.pi, 140, endpoint=False)
        P = np.c_[np.cos(t) * (R0 + rr_ * 0.25), np.sin(t) * (R0 + rr_ * 0.25), np.full(len(t), z)]
        bm = tubo(np.r_[P, P[:1]], rr_, 14, chiudi=False)
        def tor(P, N, c, z=z):
            a = _ang(P); c = mescola(c, smooth(0.3, 0.9, rumore(P, 25, 3, 87)), TIN["cuoio_scuro"], 0.45)
            pt = (np.abs(((a * RM / 0.011) % 1) - 0.5) < 0.15) & (np.abs(P[:, 2] - z) < 0.003)
            c = mescola(c, pt, TIN["canapa"], 0.7)
            if nome == "orlo_cuoio" and ORLO: c = mescola(c, np.clip(N[:, 2], 0, 1) * smooth(-0.3, 0.6, rumore(P, 30, 3, 89)), TIN["cuoio"] * 1.5, 0.5 * ORLO)
            return c
        pezzo(nome, bm, 0.0022, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["cuoio"], extra=tor, posa=mondo)
        unisci(nome, "corpo_cuoio")
    rr = float(r_est(0.01)) - 0.001
    pezzo("fondo_cuoio", prisma([(rr * math.cos(t), rr * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 60, endpoint=False)], 0.004, 0.012), 0.0022, 2,
          smusso=0.002, spigoli=0.0, materia="oggetto", colore=TIN["cuoio_scuro"], posa=mondo)
    unisci("fondo_cuoio", "corpo_cuoio", "piede_cuoio")
    # due linguette di cuoio cucite sotto l'orlo, con l'occhiello per la corda
    for s, ac in (("sx", math.pi), ("dx", 0.0)):
        zz = np.linspace(H - 0.075, H - 0.006, 14); aa = np.linspace(ac - 0.035 / RM, ac + 0.035 / RM, 10)
        Pg = np.zeros((len(zz), len(aa), 3))
        for i, z in enumerate(zz):
            r = float(r_est(z)) * (1 + 0.012 * math.sin(math.pi * z / H)) + 0.0008
            w_ = 1 - 0.35 * ((z - zz[0]) / (zz[-1] - zz[0]))                      # si stringe verso l'alto
            a2 = ac + (aa - ac) * w_
            Pg[i, :, 0] = r * np.cos(a2); Pg[i, :, 1] = r * np.sin(a2); Pg[i, :, 2] = z
        pezzo(f"linguetta_{s}", griglia(Pg), VOX, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["cuoio_scuro"] * 1.3, foglio=0.004, posa=mondo,
              extra=lambda P, N, c: mescola(c, smooth(0.4, 0.9, rumore(P, 40, 3, 91)), TIN["cuoio_scuro"], 0.5))
        unisci(f"linguetta_{s}", "corpo_cuoio", "orlo_cuoio")
        ORECCHIE[s] = ("linguetta", 0.0, H - 0.04, ac, 0.007)

# ================================================================ corpo di LAMIERA chiodata
METAL = None
if LAMIERA:
    rame = RR.random() < (0.25 + 0.6 * LUS)
    METAL = {"base": TIN["rame"], "chiaro": OTT["chiaro"], "patina": TIN["verderame"]} if rame else {"base": FER["base"] * 1.25, "chiaro": FER["chiaro"], "patina": FER["ruggine"]}
    amm = [(float(RR.uniform(-math.pi, math.pi)), float(RR.uniform(0.15, 0.85) * H), float(RR.uniform(0.02, 0.045)), float(RR.uniform(0.003, 0.008))) for _ in range(N_AMM)]
    if N_AMM: difetto("lamiera", f"{N_AMM} ammaccature", R.dati["segni"]["ammaccature"]["motivo"])
    def _amm(P, N):
        for ac, zc_, rg, prof in amm:
            a = _ang(P); da = (((a - ac + math.pi) % (2 * math.pi)) - math.pi) * RM; d = np.hypot(da, P[:, 2] - zc_)
            m = np.exp(-(d / rg) ** 2) * prof; r = np.hypot(P[:, 0], P[:, 1]) + 1e-9
            P[:, 0] -= P[:, 0] / r * m; P[:, 1] -= P[:, 1] / r * m
        return P
    def tm(P, N, c):
        z = P[:, 2]
        a = _ang(P); vicino_lembo = smooth(0.05, 0.0, np.abs(((a - math.pi / 2 + math.pi) % (2 * math.pi)) - math.pi) * RM)
        zona = np.clip(smooth(H * 0.3, 0.0, z) + vicino_lembo + smooth(H - 0.03, H, z) * 0.6, 0, 1)    # dove resta l'acqua: piede, lembo, sotto l'orlo
        c = mescola(c, zona * smooth(0.45, 0.9, rumore(P, 90, 4, 93)), METAL["patina"], (0.45 if rame else 0.7) * (RUGG or 0.3))
        c = c * (1 - 0.06 * smooth(0.6, 0.9, rumore(P, 6, 3, 95)))[:, None]          # bruniture appena accennate
        Ps = np.c_[a * RM * 70, z * 3.0, np.zeros(len(z))]                       # strisciate verticali: fitte di traverso, lunghe in altezza
        c = mescola(c, smooth(0.55, 0.85, rumore(Ps, 1, 3, 97)) * (0.35 + 0.65 * smooth(H * 0.5, H, z)), METAL["chiaro"], 0.22)   # lucido dove si strofina e si impugna
        pass
        return c
    n_a, n_z = 140, 36; As = np.linspace(0, 2 * math.pi, n_a, endpoint=False); Zs = np.linspace(0.008, H - 0.004, n_z)
    Pg = np.zeros((n_z, n_a, 3))
    for i, z in enumerate(Zs):
        r = float(r_est(z)); Pg[i, :, 0] = r * np.cos(As); Pg[i, :, 1] = r * np.sin(As); Pg[i, :, 2] = z
    pezzo("corpo_lamiera", griglia(Pg, chiudi_u=True), 0.002, 2, smusso=0.0, spigoli=0.0, materia="metallo", colore=METAL["base"], foglio=-0.0018, locale=_amm, extra=tm, posa=mondo)
    unisci("corpo_lamiera", "orlo_lamiera", "fondo_lamiera")
    # orlo arrotolato su un filo, fondo aggraffato (cordone basso), lembo chiodato verticale
    for nome, z, rr_, scost in (("orlo_lamiera", H - 0.002, 0.0045, 0.002), ("piede_lamiera", 0.012, 0.0035, 0.0015)):
        R0 = float(r_est(z)) + scost; t = np.linspace(0, 2 * math.pi, 160, endpoint=False)
        P = np.c_[np.cos(t) * R0, np.sin(t) * R0, np.full(len(t), z)]
        pezzo(nome, tubo(np.r_[P, P[:1]], rr_, 12, chiudi=False), 0.0016, 2, smusso=0.0, spigoli=0.0, materia="metallo", colore=METAL["base"], extra=tm, posa=mondo)
        unisci(nome, "corpo_lamiera")
    rr = float(r_est(0.008)) - 0.0005
    pezzo("fondo_lamiera", prisma([(rr * math.cos(t), rr * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 64, endpoint=False)], 0.006, 0.0095), 0.0016, 2,
          smusso=0.0, spigoli=0.0, materia="metallo", colore=METAL["base"] * 0.8, extra=tm, posa=mondo)
    unisci("fondo_lamiera", "corpo_lamiera", "piede_lamiera")
    A_L = math.pi / 2; zz = np.linspace(0.012, H - 0.008, 30); aa = np.linspace(A_L - 0.012 / RM, A_L + 0.012 / RM, 6)
    Pg = np.zeros((len(zz), len(aa), 3))
    for i, z in enumerate(zz):
        r = float(r_est(z)) + 0.0003; Pg[i, :, 0] = r * np.cos(aa); Pg[i, :, 1] = r * np.sin(aa); Pg[i, :, 2] = z
    pezzo("lembo_lamiera", griglia(Pg), 0.0016, 2, smusso=0.0, spigoli=0.0, materia="metallo", colore=METAL["base"], foglio=0.0016, extra=tm, posa=mondo)
    unisci("lembo_lamiera", "corpo_lamiera")
    for j, z in enumerate(np.linspace(0.03, H - 0.03, max(3, int(H / 0.045)))):
        rr_ = float(r_est(z)) + 0.0019
        def _rb(P, z=z, rr_=rr_):
            Q = np.empty_like(P); Q[:, 0] = (rr_ + P[:, 2]) * math.cos(A_L) - P[:, 0] * math.sin(A_L); Q[:, 1] = (rr_ + P[:, 2]) * math.sin(A_L) + P[:, 0] * math.cos(A_L)
            Q[:, 2] = z + P[:, 1]; return mondo(Q)
        pezzo(f"ribattino_{j + 1:02d}", cumulo(0, 0, -0.0006, 0.0055, 0.0055, 0.0026, esp=2.0), 0.0011, 2, smusso=0.0, spigoli=0.0, materia="metallo", colore=METAL["base"], extra=tm, posa=_rb)
        unisci(f"ribattino_{j + 1:02d}", "lembo_lamiera")
    # orecchie chiodate (piastrine a goccia) con il foro per il manico
    for s, ac in (("sx", math.pi), ("dx", 0.0)):
        zz = np.linspace(H - 0.06, H + 0.025, 16); aa = np.linspace(ac - 0.022 / RM, ac + 0.022 / RM, 9)
        Pg = np.zeros((len(zz), len(aa), 3))
        for i, z in enumerate(zz):
            t_ = (z - zz[0]) / (zz[-1] - zz[0]); w_ = math.sin(math.pi * min(1, 0.15 + t_ * 0.95)) ** 0.6
            r = float(r_est(min(z, H))) + 0.0021; a2 = ac + (aa - ac) * w_
            Pg[i, :, 0] = r * np.cos(a2); Pg[i, :, 1] = r * np.sin(a2); Pg[i, :, 2] = z
        pezzo(f"orecchia_{s}", griglia(Pg), 0.0016, 2, smusso=0.0, spigoli=0.0, materia="metallo", colore=METAL["base"] * 0.9, foglio=0.0025, extra=tm, posa=mondo)
        unisci(f"orecchia_{s}", "corpo_lamiera", "orlo_lamiera")
        ORECCHIE[s] = ("orecchia_lamiera", 0.0, H + 0.008, ac, 0.0055)

# ================================================================ manico
def orecchie_xyz():
    """Le due orecchie del manico: (angolo, quota del foro, raggio esterno) ordinate da -X a +X."""
    out = []
    for k, v in ORECCHIE.items():
        if len(v) >= 5 and v[0] in ("orecchia", "linguetta", "orecchia_lamiera"): out.append((v[3], v[2], float(r_est(min(v[2], H)))))
    return sorted(out, key=lambda x: math.cos(x[0]))

def rot_x(P, th, zc):
    """Ruota attorno alla retta dei fori (asse X alla quota zc)."""
    c, s = math.cos(th), math.sin(th); Q = P.copy(); y, z = P[:, 1], P[:, 2] - zc
    Q[:, 1] = y * c - z * s; Q[:, 2] = zc + y * s + z * c; return Q

TH_MAN = 0.0; H_ARCO = 0.0; Z_FORI = H
if MANICO in ("ferro_ad_arco", "corda") and len(orecchie_xyz()) == 2:
    (a_s, z_s, r_s), (a_d, z_d, r_d) = orecchie_xyz(); Z_FORI = (z_s + z_d) / 2; Rf = (r_s + r_d) / 2
    k_arco = R.misura("arco_su_raggio"); H_ARCO = Rf * k_arco
    if POS in ("in_mano", "appeso"): TH_MAN = 0.0
    else:   # il manico ricade sul fianco e ci si appoggia: l'arco tocca il corpo quando H_ARCO·sin θ = raggio (+ filo)
        rr_c = float(r_est(Z_FORI - 0.08)) + 0.008
        TH_MAN = -(math.pi - math.asin(min(0.99, rr_c / H_ARCO))) * (1 if RR.random() < 0.5 else -1)
    if MANICO == "ferro_ad_arco":
        rf_ = 0.0042 if not LAMIERA else 0.0035
        sp_or = SP if DOGHE else 0.003
        # dal gancio dentro, attraverso il foro, gomito in su, arco, gomito, foro, gancio dentro
        def capo(sx, r_o):
            xi, xo = sx * (r_o - sp_or - 0.004), sx * (r_o + 0.009)
            return [(sx * (r_o - sp_or - 0.004), 0, Z_FORI - 0.016), (xi, 0, Z_FORI - 0.004), (sx * (r_o - sp_or * 0.5), 0, Z_FORI), (xo, 0, Z_FORI), (sx * (r_o + 0.013), 0, Z_FORI + 0.008)]
        fi = np.linspace(0.05, math.pi - 0.05, 30); Ra = Rf + 0.014
        arco = [(Ra * math.cos(f) * (1 - 0.06 * math.sin(f) ** 4), 0, Z_FORI + 0.008 + (H_ARCO - 0.008) * math.sin(f)) for f in fi]
        ver = RUGG
        pts = capo(1, r_d) + arco[::1][1:-1] + capo(-1, r_s)[::-1]
        pts = [p for p in pts]
        # l'arco va da +X a -X: si ordina
        path = liscia(np.array(capo(1, r_d) + [p for p in arco] + capo(-1, r_s)[::-1]), 0.003)
        # occhio in cima per la fune del pozzo: il filo fa un giro su se stesso
        if USO == "acqua_dal_pozzo" or POS == "al_pozzo":
            i0 = int(np.argmax(path[:, 2])); top = path[i0]; t = np.linspace(0, 2 * math.pi, 26)
            occ = np.c_[top[0] + 0.011 * np.sin(t), 0.004 * np.sin(t / 2), top[2] + 0.011 * (1 - np.cos(t))]
            path = np.r_[path[:i0], occ, path[i0 + 1:]]
        P = rot_x(path, TH_MAN, Z_FORI)
        pezzo("manico_ferro", tubo(P, rf_, 10), 0.0014, 2, smusso=0.0, spigoli=0.0, materia="metallo", colore=FER["base"], extra=tinta_ferro, posa=mondo)
        unisci("manico_ferro", *(["doga_*"] if DOGHE else ["orecchia_*"]))
        TOP_MANICO = P[int(np.argmax(path[:, 2]))]
        difetto("manico", "arco di ferro coi capi piegati a gancio nei fori delle orecchie" + (", occhio in cima per la fune" if USO == "acqua_dal_pozzo" or POS == "al_pozzo" else ""), "manico della scheda delle variabili")
    else:
        rc = 0.0065 if not CUOIO else 0.006
        sp_or = SP if DOGHE else 0.006
        fi = np.linspace(0.0, math.pi, 22); Ra = Rf + 0.012
        floscia = POS not in ("in_mano", "appeso")
        arco = [(Ra * math.cos(f), 0.0, Z_FORI + 0.012 + (H_ARCO * (0.92 if floscia else 1.0)) * math.sin(f) ** (1.3 if floscia else 1.0)) for f in fi]
        path = np.array([(r_d - sp_or - 0.014, 0, Z_FORI - 0.004), (r_d + 0.004, 0, Z_FORI)] + arco[1:-1] + [(-(r_s + 0.004), 0, Z_FORI), (-(r_s - sp_or - 0.014), 0, Z_FORI - 0.004)])
        P = rot_x(liscia(path, 0.003), TH_MAN, Z_FORI)
        uni = ["doga_*"] if DOGHE else (["linguetta_*"] if CUOIO else ["orecchia_*"])
        corda_pts(P, rc, "manico_corda", uni, mondo)
        for s, P0 in (("dx", P[0]), ("sx", P[-1])):
            nodo(f"nodo_{s}", P0, rc * 1.15, mondo, ["manico_corda_trefolo_*"])
        TOP_MANICO = P[int(np.argmax(liscia(path, 0.003)[:, 2]))]
        difetto("manico", "corda passata nei fori e fermata dentro con un nodo per parte", "manico della scheda delle variabili")
else:
    TOP_MANICO = None
    if MANICO == "doga_forata" and not (MASTELLO or MUNG): difetto("manico", "due doghe alte forate per prenderlo a mano o con una stanga", "manico della scheda delle variabili")
    if MASTELLO: difetto("manico", "due doghe alte e forate fanno da prese", "forma del mastello")
    if MUNG: difetto("manico", "una doga lunga col foro fa da manico", "forma del mungitoio")

# ================================================================ contenuto
def r_dentro(z):
    if DOGHE: return float(r_est(z)) - SP + 0.0018
    if CUOIO: return float(r_est(z)) * (1 + 0.012 * math.sin(math.pi * z / H)) - SP * 0.5
    return float(r_est(z)) - 0.0012
CORPO = "doga_*" if DOGHE else ("corpo_cuoio" if CUOIO else "corpo_lamiera")
if USO == "fuoco":
    if CUOIO: _rf = lambda z: r_est(z) * (1 + 0.012 * np.sin(np.pi * z / H)) + 0.0028
    elif LAMIERA: _rf = lambda z: r_est(z) + 0.0002
    else: _rf = lambda z: r_est(z) + 0.0012
    stemma_decalco(A_DAV, _rf, H * 0.55, min(0.14, H * 0.42), TIN["cuoio"] if CUOIO else (METAL["base"] if LAMIERA else COL["base"]), [CORPO])
if CONT != "vuoto":
    rl = r_dentro(LIV); disco = [(rl * math.cos(t), rl * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 72, endpoint=False)]
    if CONT == "altro" and USO == "fuoco":                    # sabbia contro il fuoco
        prof = [(LIV - 0.04, rl)] + [(LIV - 0.006 + 0.025 * (1 - (r / rl) ** 2), r) for r in np.linspace(rl, 0, 10)]
        bm = tornio(prof, lati=56)
        pezzo("contenuto_sabbia", bm, 0.0025, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["sabbia"], posa=lambda P: mondo(P + np.c_[np.zeros((len(P), 2)), 0.004 * rumore(P, 40, 3, 99)]),
              extra=lambda P, N, c: mescola(c, smooth(0.4, 0.9, rumore(P, 140, 3, 101)), TIN["sabbia"] * 0.6, 0.5))
        unisci("contenuto_sabbia", CORPO); difetto("contenuto", "sabbia contro il fuoco", "contenuto «altro» per l'uso fuoco")
    else:
        col = {"acqua": TIN["acqua"], "latte": TIN["latte"]}.get(CONT)
        if CONT == "altro": col = {"bucato": TIN["lisciva"], "bottega": TIN["pece"], "mungitura": TIN["latte_rappreso"]}.get(USO, TIN["acqua_fonda"])
        def tl(P, N, c, col=col):
            r = np.hypot(P[:, 0], P[:, 1]) / max(rl, 1e-6)
            if CONT == "acqua": c = mescola(c, smooth(0.5, 1.0, r), TIN["acqua_fonda"], 0.5)          # più scura verso le doghe (ombra del bordo)
            if CONT == "latte": c = mescola(c, smooth(0.6, 0.98, r), TIN["latte_rappreso"], 0.55)
            return c
        pezzo("contenuto", prisma(disco, LIV - 0.025, LIV), 0.0025, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=col, extra=tl, posa=mondo)
        unisci("contenuto", CORPO)
        tag = CONT if CONT != "altro" else {"bucato": "lisciva del bucato", "bottega": "pece", "mungitura": "siero", "acqua_dal_pozzo": "acqua torbida con foglie"}.get(USO, "acqua")
        difetto("contenuto", f"{tag.replace('_', ' ')} fino al {(LIV - Z_F) / (H - Z_F):.0%}", "contenuto della scheda delle variabili")
        if CONT == "latte" or (CONT == "altro" and USO == "bucato"):   # schiuma: chiazze piatte sul pelo
            nb = 0
            for g in range(int(RR.integers(3, 6))):          # grappoli di bollicine, più fitti contro le doghe
                rr0 = rl * (0.55 + 0.4 * RR.random()); t0 = RR.random() * 2 * math.pi
                for i in range(int(RR.integers(8, 22))):
                    rr_ = min(rl - 0.004, rr0 + RR.normal(0, 0.012)); t = t0 + RR.normal(0, 0.03 / max(rr0, 0.05)); s_ = float(RR.uniform(0.002, 0.0065))
                    nb += 1; nome = f"schiuma_{nb:03d}"
                    pezzo(nome, cumulo(rr_ * math.cos(t), rr_ * math.sin(t), LIV - s_ * 0.4, s_ * 2, s_ * 2, s_ * 0.9, esp=2.0, giri=12), 0.0009, 2, smusso=0.0, spigoli=0.0,
                          materia="oggetto", colore=TIN["schiuma"] * (0.85 + 0.15 * RR.random()), posa=mondo); unisci(nome, "contenuto")
        if CONT == "altro" and USO == "acqua_dal_pozzo":              # foglie cadute nel secchio rimasto fuori
            for i in range(int(RR.integers(3, 7))):
                rr_ = rl * math.sqrt(RR.random()) * 0.8; t = RR.random() * 2 * math.pi; L_ = float(RR.uniform(0.03, 0.05)); g_ = RR.random() * 6.28
                u = np.linspace(0, 1, 14); w_ = L_ * 0.28 * np.sin(np.pi * u) ** 0.8
                cont = [(L_ * x, y) for x, y in zip(u, w_)] + [(L_ * x, -y) for x, y in zip(u[::-1][1:-1], w_[::-1][1:-1])]
                def _fo(P, rr_=rr_, t=t, g_=g_):
                    c_, s__ = math.cos(g_), math.sin(g_); Q = P.copy(); Q[:, 0] = P[:, 0] * c_ - P[:, 1] * s__ + rr_ * math.cos(t); Q[:, 1] = P[:, 0] * s__ + P[:, 1] * c_ + rr_ * math.sin(t)
                    Q[:, 2] += 0.008 * (P[:, 0] / 0.05) ** 2 * 0.2; return mondo(Q)
                pezzo(f"foglia_{i + 1}", prisma(cont, LIV - 0.0008, LIV + 0.0012), 0.0012, 2, smusso=0.0, spigoli=0.0, materia="oggetto",
                      colore=[TIN["erba_secca"], TIN["fiore_giallo"] * 0.6, TIN["fango"] * 1.4][i % 3], posa=_fo)
                unisci(f"foglia_{i + 1}", "contenuto")
        if CONT == "altro" and USO == "bottega":                      # bastone per mescolare la pece, appoggiato all'orlo
            p0 = np.array([rl * 0.45, -rl * 0.2, LIV - 0.02]); p1 = np.array([-(r_dentro(H) + 0.01), rl * 0.25, H + 0.12])
            Lb = float(np.linalg.norm(p1 - p0)); bm = tornio([(0, 0.008), (Lb * 0.5, 0.0085), (Lb, 0.007)], lati=10)
            d = (p1 - p0) / Lb; ax = np.cross([0, 0, 1.0], d); ang = math.acos(d[2]); ax /= np.linalg.norm(ax)
            K_ = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); Rm = np.eye(3) + math.sin(ang) * K_ + (1 - math.cos(ang)) * K_ @ K_
            pezzo("bastone", bm, 0.002, 2, smusso=0.0, spigoli=0.0008, posa=lambda P: mondo(P @ Rm.T + p0),
                  extra=lambda P, N, c: mescola(c, smooth(LIV + 0.03, LIV - 0.01, mondo(P)[:, 2] - DZ), TIN["pece"], 0.9))
            unisci("bastone", "contenuto", CORPO)
        if CONT == "altro" and USO == "bucato":                       # panno del bucato steso sopra l'orlo, dentro a bagno e fuori a pendere
            ac = float(RR.uniform(-2.6, -0.6)); larg = float(RR.uniform(0.12, 0.2)) / RM
            ss = np.linspace(0, 1, 46); aa = np.linspace(ac - larg / 2, ac + larg / 2, 22)
            r_or = r_dentro(H) + (SP if DOGHE else 0.004) / 2
            Hd = H + 0.006 + (SP if DOGHE else 0.006) / 2; dentro_l = H - LIV + 0.03; fuori_l = float(RR.uniform(0.08, 0.16))
            Lt = dentro_l + math.pi * 0.012 + fuori_l
            Pg = np.zeros((len(ss), len(aa), 3))
            for i, s in enumerate(ss):
                l = s * Lt
                if l < dentro_l: rr_, zz = r_or - 0.014, Hd - (dentro_l - l)
                elif l < dentro_l + math.pi * 0.012:
                    f = (l - dentro_l) / 0.012; rr_, zz = r_or - 0.012 * math.cos(f) - 0.002, Hd + 0.012 * math.sin(f)
                else: rr_, zz = r_or + 0.014 + 0.002, Hd - (l - dentro_l - math.pi * 0.012)
                for j, a_ in enumerate(aa):
                    u = (j / (len(aa) - 1)) - 0.5
                    pieg = 0.006 * math.sin(u * 18 + s * 5) * (0.3 + 0.7 * abs(math.cos(math.pi * s)))     # pieghe che scendono
                    rx = rr_ + pieg * (1 if l > dentro_l else -1)
                    a2 = ac + (a_ - ac) * (1 - 0.25 * (zz < LIV) - 0.18 * (l > dentro_l + 0.04))
                    Pg[i, j] = (rx * math.cos(a2), rx * math.sin(a2), zz)
            pezzo("panno", griglia(Pg), 0.002, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["lino_grezzo"], foglio=0.0018, posa=mondo,
                  extra=lambda P, N, c: mescola(mescola(c, smooth(LIV + 0.01, LIV - 0.01, P[:, 2] - DZ), TIN["lisciva"], 0.5), smooth(0.4, 0.9, rumore(P, 25, 3, 103)), COL["sporco"], 0.2))
            unisci("panno", CORPO, "contenuto")
            difetto("panno", "panno del bucato steso sull'orlo, metà a bagno", "uso bucato con contenuto «altro»")

# ================================================================ posizione
if POS == "al_pozzo":
    # lastra di pietra del parapetto del pozzo, la fune legata all'occhio del manico e avvolta in spire sulla lastra
    Ls = 2.5 * RM + 0.25; Ws = 2.2 * RM + 0.1; TS = 0.06; DZ = TS
    g_ = np.random.default_rng(SEME_P + 5); n_ = 18; th = np.linspace(0, 2 * math.pi, n_, endpoint=False)
    cont = [((Ls / 2) * np.sign(math.cos(t)) * abs(math.cos(t)) ** 0.3 * (0.94 + 0.06 * g_.random()) + 0.08, (Ws / 2) * np.sign(math.sin(t)) * abs(math.sin(t)) ** 0.3 * (0.94 + 0.06 * g_.random())) for t in th]
    pt = np.asarray(PIE[int(g_.integers(0, len(PIE)))], float).reshape(-1, 3)[0]
    pezzo("lastra", prisma(cont, 0.0, TS), 0.004, 2, smusso=0.008, spigoli=0.003, materia="oggetto", colore=pt,
          locale=lambda P, N: P + np.c_[np.zeros((len(P), 2)), 0.004 * rumore(P, 9, 4, 105) * (P[:, 2] > TS * 0.5)],
          extra=lambda P, N, c: mescola(mescola(c * (1 - 0.18 * smooth(0.55, 0.95, rumore(P, 4, 3, 113)))[:, None], smooth(TS * 0.45, 0.0, P[:, 2]) * smooth(0.5, 0.8, rumore(P, 60, 4, 107)), TIN["muschio"], 0.6),
                                         smooth(0.5, 0.0, np.hypot(P[:, 0], P[:, 1]) / (RM * 1.6)) * (P[:, 2] > TS * 0.7), TIN["acqua_fonda"], 0.35))
    unisci("lastra", CORPO if not DOGHE else "doga_*")
    if TOP_MANICO is not None:
        # dalla cima del manico la fune scende alla lastra e fa 2-3 spire accanto al secchio
        cx, cy = RM + 0.11 + 0.06, -0.02; rsp = float(RR.uniform(0.07, 0.1)); giri = float(RR.uniform(2.0, 3.0)); rf_ = 0.0075
        t = np.linspace(0, giri * 2 * math.pi, int(giri * 40)); rr_ = rsp - 0.016 * t / (2 * math.pi)
        spire = np.c_[cx + rr_ * np.cos(t), cy + rr_ * np.sin(t), -DZ + TS + rf_ * 0.9 + 0.0 * t + rf_ * 1.6 * (t > 2 * math.pi) * 0.0]
        # le spire si sovrappongono appena: un giro sì e uno no sale di un filo dove si incrocia
        spire[:, 2] += rf_ * 1.5 * (np.floor(t / (2 * math.pi)) % 2) * smooth(0.0, 0.6, np.sin(t / 2) ** 2)
        # la fune pende: tratto a catenaria fra l'occhio e la prima spira, mai sotto il piano della lastra
        tp = TOP_MANICO.copy(); s0 = spire[0]; tt = np.linspace(0, 1, 28)[:-1]
        salita = tp[None] + (s0 - tp)[None] * tt[:, None]
        salita[:, 2] -= (0.05 + 0.25 * abs(tp[2] - s0[2])) * np.sin(math.pi * tt) * (tt > 0.15)
        salita[:, 0] += 0.025 * np.sin(math.pi * tt)
        salita[:, 2] = np.maximum(salita[:, 2], -DZ + TS + rf_ * 0.9)
        path = np.r_[salita, spire]
        corda_pts(path, rf_, "fune", ["manico_ferro", "manico_corda_trefolo_*", "lastra"], mondo)
        difetto("fune", f"fune del pozzo legata all'occhio del manico, {giri:.1f} spire sulla lastra", "posizione al pozzo")
elif POS == "stalla":
    # lettiera: strato basso di paglia pestata sotto e attorno al secchio, coi fili sciolti sopra
    LT = 0.008; DZ = LT * 0.6; RL = RM + float(RR.uniform(0.1, 0.18))
    g_ = np.random.default_rng(SEME_P + 9); n_ = 40; th = np.linspace(0, 2 * math.pi, n_, endpoint=False)
    rr_l = RL * (0.75 + 0.25 * np.abs(np.sin(th * 2.3 + g_.random() * 6))) * (0.9 + 0.1 * g_.random(n_))
    pezzo("lettiera", prisma([(r * math.cos(t) + 0.03, r * math.sin(t)) for r, t in zip(rr_l, th)], 0.0, LT), 0.003, 2, smusso=0.003, spigoli=0.0, materia="oggetto", colore=TIN["paglia_scura"],
          locale=lambda P, N: P + np.c_[np.zeros((len(P), 2)), 0.0012 * rumore(P, 70, 6, 115) * (P[:, 2] > LT * 0.5)],
          extra=lambda P, N, c: mescola(mescola(c, smooth(0.2, 0.8, rumore(P, 50, 3, 117)), TIN["paglia"], 0.5), smooth(0.4, 0.9, rumore(P, 8, 3, 119)), TIN["letame"], 0.55))
    unisci("lettiera", CORPO if not DOGHE else "doga_*")
    ciuffi = [(float(RR.uniform(0, 2 * math.pi)), float(RR.uniform(0.6, 1.4))) for _ in range(int(RR.integers(2, 4)))]
    r0 = float(r_est(0.004))
    for i in range(int(RR.integers(70, 100))):
        ac, sp_ = ciuffi[i % len(ciuffi)]; ac += RR.normal(0, 0.35 * sp_)
        L_ = float(RR.uniform(0.05, 0.16)); dirn = ac + math.pi / 2 + RR.normal(0, 0.9)          # per lo più di traverso, come cade la paglia
        d0 = r0 - 0.002 + abs(RR.normal(0, 0.03))                                                  # i primi toccano il piede, gli altri si appoggiano sopra
        u = np.linspace(-0.5, 0.5, 12); curv = RR.uniform(-0.4, 0.4)
        x0, y0 = d0 * math.cos(ac), d0 * math.sin(ac)
        P = np.c_[x0 + L_ * u * np.cos(dirn + curv * u), y0 + L_ * u * np.sin(dirn + curv * u), np.full(len(u), LT + 0.0006 - DZ)]
        dd = np.hypot(P[:, 0] - 0.03, P[:, 1]); P = P[dd < RL * 0.78]
        if len(P) < 4: continue
        pezzo(f"paglia_{i + 1:02d}", tubo(P, 0.0018, 6), 0.0009, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=[TIN["paglia"], TIN["paglia"] * 1.1, TIN["fieno_secco"], TIN["paglia_scura"]][i % 4], posa=mondo)
        unisci(f"paglia_{i + 1:02d}", "lettiera")
    difetto("paglia", "fili di paglia attorno al piede e sporco di stalla", "posizione stalla")
elif POS == "a_terra_in_cucina" and not MASTELLO:
    # mestolo di legno appoggiato all'orlo, la coppa dentro
    rB = r_dentro(H); ac = float(RR.uniform(0.6, 2.4))
    p_or = np.array([(rB + SP * 0.5) * math.cos(ac), (rB + SP * 0.5) * math.sin(ac), H + 0.007])
    zcop = (LIV + 0.02) if LIV is not None else Z_F + 0.06; pc = np.array([-0.35 * rB * math.cos(ac), -0.35 * rB * math.sin(ac), zcop])
    d = p_or - pc; d /= np.linalg.norm(d); Lm = 0.26
    bm = tornio([(0, 0.0), (0.004, 0.025), (0.02, 0.034), (0.035, 0.036), (0.04, 0.0)], lati=18)
    pezzo("mestolo", bm, 0.002, 2, smusso=0.0, spigoli=0.0, posa=lambda P: mondo(P + pc - np.array([0, 0, 0.02])))
    bm = tronco([(0, 0.012, 0.009, 0, 0), (Lm * 0.6, 0.011, 0.008, 0, 0), (Lm, 0.016, 0.009, 0, 0)])
    ax = np.cross([0, 0, 1.0], d); ang = math.acos(np.clip(d[2], -1, 1)); ax /= np.linalg.norm(ax) + 1e-9
    K_ = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); Rm = np.eye(3) + math.sin(ang) * K_ + (1 - math.cos(ang)) * K_ @ K_
    pezzo("mestolo_manico", bm, 0.0018, 2, smusso=0.001, spigoli=0.0008, posa=lambda P: mondo(P @ Rm.T + pc + d * 0.012))
    unisci("mestolo", "mestolo_manico"); unisci("mestolo_manico", CORPO)
    difetto("mestolo", "mestolo di legno appoggiato all'orlo", "posizione in cucina")
elif POS == "appeso" and TOP_MANICO is not None:
    # tavola del muro col piolo; il manico (in piedi) passa sul piolo, il secchio pende e appoggia il fianco al muro
    R_max = float(r_est(H)) + 0.012; y_s = -(R_max + 0.004)                     # il secchio sta davanti al muro (muro a y = 0)
    zp = 1.15; lp = R_max + 0.05
    # tutto il secchio si sposta: la cima del manico va sopra il piolo
    sh = np.array([0.0, y_s, zp + 0.016 - TOP_MANICO[2]])
    def _ap(P, sh=sh): return P + sh
    TR_A = _ap
    pezzo("tavola_muro", prisma([(-0.34, 0.0), (0.34, 0.0), (0.34, 0.028), (-0.34, 0.028)], zp - 0.075, zp + 0.075), 0.003, 0, smusso=0.003, spigoli=0.0015,
          extra=lambda P, N, c: mescola(c, smooth(R_max * 1.1, R_max * 0.5, np.abs(P[:, 0])) * smooth(zp, zp - 0.06, P[:, 2]) * smooth(0.3, 0.8, rumore(P, 60, 3, 111)), COL["sporco"], 0.45))
    bm = tornio([(0, 0.013), (0.02, 0.012), (lp, 0.011), (lp + 0.012, 0.0145), (lp + 0.016, 0.0)], lati=12)
    pezzo("piolo", bm, 0.0018, 2, smusso=0.0, spigoli=0.0008, posa=lambda P: np.c_[P[:, 0], 0.006 - P[:, 2] * math.cos(0.12) - P[:, 1] * 0.0, zp + P[:, 1] + P[:, 2] * math.sin(0.12)])
    unisci("piolo", "tavola_muro"); unisci("manico_ferro" if MANICO == "ferro_ad_arco" else "manico_corda_trefolo_1", "piolo")
    # la tavola è inchiodata a un tratto di muro intonacato che scende fino a terra (niente tavola nel vuoto)
    zw1 = zp + 0.32; ZS = sh[2]
    def _tm(P, N, c):
        c = mescola(c, smooth(0.25, 0.9, rumore(P, 7, 3, 121)) * 0.5, TIN["intonaco_scuro"], 0.35)          # intonaco a calce, non uniforme
        c = mescola(c, smooth(0.16, 0.0, P[:, 2] + 0.03 * rumore(P, 9, 3, 123)), COL["sporco"], 0.45)  # schizzi di terra al piede
        alone = smooth(R_max * 1.3, R_max * 0.6, np.abs(P[:, 0])) * smooth(zp - 0.02, zp - 0.12, P[:, 2]) * smooth(ZS - 0.1, ZS + 0.05, P[:, 2])
        return mescola(c, alone * smooth(0.2, 0.7, rumore(P, 25, 3, 125)), TIN["intonaco_scuro"], 0.6)       # alone umido dove il secchio bagnato batte
    pezzo("muro", prisma([(-0.42, 0.026), (0.42, 0.026), (0.42, 0.11), (-0.42, 0.11)], 0.0, zw1), 0.008, 0, smusso=0.01, spigoli=0.004, materia="oggetto",
          colore=TIN["intonaco"], locale=lambda P, N: P + np.c_[np.zeros(len(P)), 0.003 * rumore(P, 5, 3, 127) * (P[:, 1] < 0.03), np.zeros(len(P))], extra=_tm)
    unisci("tavola_muro", "muro")
    difetto("appeso", "appeso col manico a un piolo nella tavola del muro", "posizione appeso")
elif POS == "in_mano":
    difetto("in_mano", "posato a terra col manico alzato, come quando lo si sta per prendere", "posizione in mano: la mano verrà dagli abitanti")
    nota("posizione", "in mano: senza la mano degli abitanti il secchio è posato a terra col manico alzato")

if POS == "appeso" and TOP_MANICO is None: non_si_applica("posizione", "senza manico ad arco non si appende al piolo")
LATO_P = None
