# Forma della macrocategoria SCAFFALE E RASTRELLIERA (mobili a giorno per posare o appendere: mensola su mensoloni,
# assi su pioli nel muro, scaffale a ripiani, rastrelliera per attrezzi, rastrelliera per armi, portapiatti a giorno,
# pioli per appendere). Struttura minima: file (assi, traverse o pioli) su appoggi (mensoloni, pioli nel muro, fianchi o
# montanti), contro un muro o liberi sul pavimento. Tutto il resto viene dalla scheda delle variabili
# (ricerca-reale/schede-variabili/scaffale_rastrelliera.json, mappata in regole/scaffale.json): tipo, ripiani (= file),
# appoggio, fianchi, contenuto, posizione, decoro. Il legno è il materiale.
# La esegue l'anello «forma» della catena con R, CTX, SEME_P. Lungo X, davanti verso -Y, muro sul piano y = YW, Z in alto,
# pavimento a z = 0. Muro e pavimento sono fogli a maglia rada; dove un pezzo li tocca c'è un'«impronta» fitta stesa sul
# foglio (il controllo dei contatti misura da vertice a vertice). Gli oggetti posati seguono l'asse, anche se è imbarcata.
import bpy, bmesh, math, json, os
import numpy as np
from legno import *
import legno
from regole import CARTELLA_REGOLE

def _matd(nome): return json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", nome + ".json"), encoding="utf-8"))
def _mat(nome): return {k: lin(v) for k, v in _matd(nome)["colori"].items()}
FER = _mat("metallo-ferro_battuto"); TIN = _mat("tinte-contenuti_e_segni")
TER_B = [lin(t) for t in _matd("terra-battuta-bruna")["tinte"]]; PIE = [lin(t) for t in _matd("pietra-calcare-chiaro")["tinte"]]

TIPO = R.scheda("tipo") or "mensola_su_mensoloni"; RIP = R.scheda("ripiani") or "uno"; APP = R.scheda("appoggio") or "al_muro"
FIA = R.scheda("fianchi") or "nessuno"; CON = R.scheda("contenuto") or "vasellame"; POS = R.scheda("posizione") or "cucina"
DEC = R.scheda("decoro") or "nessuno"
_var = R.registro.get("variabili", {})
def non_si_applica(g, perche):
    if g in _var: _var[g]["stato"] = f"non si applica: {perche}"
RR = R.caso("scaffale")
LUS = float(R.lusso if R.lusso is not None else 0.25)
RASTR = TIPO in ("rastrelliera_per_attrezzi", "rastrelliera_per_armi"); ARMI = TIPO == "rastrelliera_per_armi"
APPESO = TIPO in ("mensola_su_mensoloni", "assi_su_pioli_nel_muro", "pioli_per_appendere", "portapiatti_a_giorno")

# ---------------------------------------------------------------- coerenze che la scelta del master può aver scavalcato
if APPESO and APP == "libero": non_si_applica("appoggio", "si regge solo appeso al muro"); APP = "al_muro"
if TIPO in ("assi_su_pioli_nel_muro", "pioli_per_appendere") and FIA != "nessuno": non_si_applica("fianchi", "non ha fianchi: assi o pioli piantati nel muro"); FIA = "nessuno"
if RASTR and CON not in ("attrezzi", "vuoto"): non_si_applica("contenuto", "una rastrelliera porta attrezzi lunghi"); CON = "attrezzi"
if ARMI and POS != "bottega": non_si_applica("posizione", "le armi stanno in bottega o in sala d'armi"); POS = "bottega"
if RIP == "quattro_e_più" and (RASTR or TIPO in ("pioli_per_appendere", "portapiatti_a_giorno")):
    non_si_applica("ripiani", "al massimo tre file"); RIP = "due_tre"
if DEC != "nessuno" and TIPO == "assi_su_pioli_nel_muro": non_si_applica("decoro", "assi grezze appoggiate su pioli"); DEC = "nessuno"
if ARMI and "contenuto" in _var: _var["contenuto"]["nota"] = "gli attrezzi della rastrelliera per armi sono le armi: lance e un'arma in asta"
NF = 1 if RIP == "uno" else (R.scelta("file_due_tre") if RIP == "due_tre" else R.scelta("file_quattro_e_piu"))

# ---------------------------------------------------------------- misure
L = R.misura("lungo_" + TIPO)
D = R.misura("profondo_" + TIPO) if TIPO in ("mensola_su_mensoloni", "assi_su_pioli_nel_muro", "scaffale_a_ripiani", "portapiatti_a_giorno") else 0.12
if ARMI and APP == "libero": D = 0.42
if TIPO == "rastrelliera_per_attrezzi" and APP == "libero": D = 0.5
T = R.misura("spessore"); PASSO = R.misura("passo_ripiani")
if TIPO == "portapiatti_a_giorno": PASSO = min(PASSO, 0.32)
MURO = APP == "al_muro"
YW = D / 2                                                                    # piano del muro (dietro)
VOX = float(np.clip(T / 7, 0.0025, 0.0045))
POLV = R.segno("polvere"); IMB = R.segno("imbarcato"); TARLO = R.segno("tarlo"); UNTO = R.segno("unto"); CONS = R.segno("spigoli_consumati")
M = {"tipo": TIPO, "lungo": round(L, 3), "profondo": round(D, 3), "file": NF, "spessore": round(T, 4)}
difetto("scaffale", f"{TIPO.replace('_', ' ')} lungo {L:.2f} m, {NF} {'file' if RASTR or TIPO == 'pioli_per_appendere' else 'assi'}", "tipo e ripiani dalla scheda delle variabili")

# ---------------------------------------------------------------- costruttori
def scatola(x0, x1, y0, y1, z0, z1): return prisma([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1)
def _yz(P, N): Q = np.empty_like(P); Q[:, 0] = P[:, 2]; Q[:, 1] = P[:, 0]; Q[:, 2] = P[:, 1]; return Q      # profilo (y, z) estruso lungo X
def _xz(P, N): Q = np.empty_like(P); Q[:, 0] = P[:, 0]; Q[:, 1] = P[:, 2]; Q[:, 2] = P[:, 1]; return Q      # profilo (x, z) estruso lungo Y

def tubo(pts, r, giri=8, chiudi=True):
    pts = np.asarray(pts, float); tg = np.gradient(pts, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None] + 1e-12
    up = np.array([0.0, 0.0, 1.0]); bm = bmesh.new(); an = []
    rr = np.broadcast_to(np.asarray(r, float), (len(pts),))
    for p, t, r_ in zip(pts, tg, rr):
        a = np.cross(t, up if abs(t[2]) < 0.9 else np.array([1.0, 0, 0])); a /= np.linalg.norm(a); b = np.cross(t, a)
        an.append([bm.verts.new(tuple(p + r_ * (math.cos(f) * a + math.sin(f) * b))) for f in np.linspace(0, 2 * math.pi, giri, endpoint=False)])
    for i in range(len(an) - 1):
        for j in range(giri): bm.faces.new((an[i][j], an[i][(j + 1) % giri], an[i + 1][(j + 1) % giri], an[i + 1][j]))
    if chiudi: bm.faces.new(an[0][::-1]); bm.faces.new(an[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm

def fitto(pts, passo=0.004):
    pts = np.asarray(pts, float); Ls = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    s = np.linspace(0, Ls[-1], max(2, int(Ls[-1] / passo) + 1)); return np.c_[[np.interp(s, Ls, pts[:, i]) for i in range(3)]].T

def griglia_pts(P):
    bm = bmesh.new(); ni, nj = P.shape[:2]
    V = [[bm.verts.new(tuple(map(float, P[i, j]))) for j in range(nj)] for i in range(ni)]
    for i in range(ni - 1):
        for j in range(nj - 1): bm.faces.new((V[i][j], V[i + 1][j], V[i + 1][j + 1], V[i][j + 1]))
    bm.normal_update(); return bm

def cumulo(cx, cy, z0, lx, ly, h, esp=2.6, gonfio=0.0, base=0.98, giri=None):
    bm = bmesh.new(); n = giri or int(np.clip(2 * (lx + ly) / 0.012, 24, 160)); an = []
    th = np.linspace(0, 2 * math.pi, n, endpoint=False); ca, sa = np.cos(th), np.sin(th)
    def se(c): return np.sign(c) * np.abs(c) ** (2 / esp)
    for t in np.linspace(0, 1, 12):
        k = base if t == 0 else math.sqrt(max(0.0, 1 - t ** 2)) * (1 + gonfio * math.sin(math.pi * min(1, t * 1.6)))
        an.append([bm.verts.new((cx + lx / 2 * k * se(a), cy + ly / 2 * k * se(b), z0 + h * t)) for a, b in zip(ca, sa)])
    top = bm.verts.new((cx, cy, z0 + h))
    for A, Bn in zip(an, an[1:]):
        for i in range(n): bm.faces.new((A[i], A[(i + 1) % n], Bn[(i + 1) % n], Bn[i]))
    bm.faces.new(an[0][::-1])
    for i in range(n): bm.faces.new((an[-1][i], an[-1][(i + 1) % n], top))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm

def rot(asse, a):
    c, s = math.cos(a), math.sin(a)
    if asse == "x": return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
    if asse == "y": return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])

# ---------------------------------------------------------------- superficie del legno: posizione e segni
FUMO = POS == "cucina"
def tinta(P, N, c, faccia="asse"):
    su = np.clip(N[:, 2], 0, 1)
    if FUMO: c = mescola(c, smooth(0.6, 2.0, P[:, 2]) * 0.5 + 0.2 * su, TIN["fuliggine"], 0.35)
    if POS == "stalla": c = mescola(c, smooth(0.5, 0.0, P[:, 2]) * smooth(0.2, 0.8, rumore(P, 10, 4, 3)), TIN["fango"], 0.5)
    if POS == "dispensa": c = mescola(c, smooth(0.7, 0.95, rumore(P, 25, 3, 5)) * 0.6, TIN["muffa"], 0.35)
    if POS == "bottega": c = mescola(c, (np.abs(np.sin(P[:, 0] * 160 + 4 * rumore(P, 4, 3, 6))) < 0.025) * su, COL["sporco"], 0.6)
    if UNTO and faccia == "asse":
        dav = smooth(-YW + 0.07, -YW, P[:, 1]) if MURO else smooth(D / 2 - 0.07, D / 2, np.abs(P[:, 1]))
        c = mescola(c, dav * su * smooth(0.25, 0.75, rumore(P, 5, 3, 7)), COL["sporco"], 0.55 * UNTO)
    if UNTO and faccia == "presa": c = mescola(c, np.ones(len(P)) * smooth(0.2, 0.8, rumore(P, 6, 3, 8)), COL["sporco"], 0.5 * UNTO)
    if POLV and faccia in ("asse", "traversa"):
        c = mescola(c, su * smooth(0.35, 0.8, rumore(P, 14, 4, 9)) * (0.6 + 0.4 * smooth(-0.05, YW, P[:, 1])), TIN["polvere_grigia"], 0.55 * POLV)
    if TARLO:
        fori = smooth(0.965, 0.985, rumore(P, 260, 2, 11)) * (0.4 + 0.6 * smooth(1.4, 0.0, P[:, 2]))
        c = mescola(c, fori * TARLO, COL["sporco"] * 0.35, 0.95)
    return c

def legno_(nome, bm, asse, faccia="asse", locale=None, spig=0.0013, vox=None, smusso=None):
    pezzo(nome, bm, vox or VOX, asse, smusso=min(0.0025, T / 9) if smusso is None else smusso, spigoli=spig * (0.6 + 0.7 * (CONS or 0)),
          locale=locale, extra=lambda P, N, c, f=faccia: tinta(P, N, c, f))

ASSI = {}           # asse -> (x0, x1, y0, y1, z sopra, freccia(x))
def asse(nome, x0, x1, y0, y1, z0, z1, appoggi=(), asse_v=0, faccia="asse", bordo=None):
    """Asse lungo X; se imbarcata cala nel mezzo di ogni campata fra gli appoggi. bordo: davanti sagomato a festoni."""
    ap = sorted(appoggi) if appoggi else [x0, x1]
    f_max = (R.misura("freccia_imbarcato") * IMB) if IMB else 0.0
    def frec(x):
        x = np.asarray(x, float); out = np.zeros_like(x)
        for a, b in zip(ap, ap[1:]):
            t = np.clip((x - a) / max(b - a, 1e-6), 0, 1); dentro = (x >= a) & (x <= b)
            out = np.where(dentro, f_max * min(1.0, (b - a) / 1.2) * 4 * t * (1 - t), out)
        return out
    if bordo:
        n = max(8, int((x1 - x0) / 0.01)); xs = np.linspace(x0, x1, n)
        fe = 0.018 * np.abs(np.sin((xs - x0) / bordo * math.pi)) ** 0.7
        bm = prisma([(x0, y1), (x1, y1)] + [(x, y0) for x in xs[::-1]], z0, z1)
        def _bf(P, N, xs=xs, fe=fe):
            ins = (P[:, 2] < z0 + (z1 - z0) * 0.5); P[:, 1] = np.where(P[:, 1] < y0 + 0.001, y0 + np.interp(P[:, 0], xs, fe) * ins, P[:, 1]); return P
        loc0 = _bf
    else:
        bm = scatola(x0, x1, y0, y1, z0, z1); loc0 = None
    def _loc(P, N, loc0=loc0):
        if loc0: P = loc0(P, N)
        P[:, 2] -= frec(P[:, 0]); return P
    legno_(nome, bm, asse_v, faccia, locale=_loc)
    ASSI[nome] = (x0, x1, y0, y1, z1, frec)
    return nome

def sopra(nome_asse, x):
    x0, x1, y0, y1, z1, frec = ASSI[nome_asse]; return float(z1 - frec(x))

# ---------------------------------------------------------------- muro e pavimento (fogli radi + impronte fitte)
IMPR_M, IMPR_P = [], []
def impronta_muro(nome, cx, cz, rx, rz, *parti):
    IMPR_M.append((nome, cx - rx, cx + rx, cz - rz, cz + rz)); unisci(nome, "muro")
    for p in parti: unisci(p, nome)
def impronta_pav(nome, cx, cy, rx, ry, *parti):
    IMPR_P.append((nome, cx - rx, cx + rx, cy - ry, cy + ry)); unisci(nome, "pavimento")
    for p in parti: unisci(p, nome)

# ---------------------------------------------------------------- appoggi e file per tipo
PARTI_FILE = []     # assi su cui si posa
TRAV = []           # traverse e pioli da cui si appende (nome, punti di presa)
PRESE = []          # (x, y, z) dove si appende (pioli, tacche)
ZTOP = 0.0
XS_AP = lambda n_: np.linspace(-L / 2 + min(0.12, L * 0.1), L / 2 - min(0.12, L * 0.1), n_)

def mensolone(nome, x, zs, prof):
    """Mensolone sotto l'asse (profilo nel piano y-z, spesso 3,5 cm lungo X): a puntone, pieno o sagomato."""
    w = 0.035; yb, yf = YW, YW - prof * 0.92; h = prof * (0.95 if FIA != "nessuno" else 1.05)
    if FIA == "nessuno":
        legno_(nome + "_ritto", scatola(x - w / 2, x + w / 2, yb - 0.035, yb, zs - h, zs), 2, "traversa")
        legno_(nome + "_braccio", scatola(x - w / 2, x + w / 2, yf, yb - 0.034, zs - 0.035, zs), 1, "traversa")
        a = np.array([yb - 0.033, zs - h + 0.03]); b = np.array([yf + 0.06, zs - 0.033]); d = b - a; d /= np.linalg.norm(d); nn = np.array([-d[1], d[0]]) * 0.014
        prof_ = [tuple(a - nn), tuple(b - nn - d * 0.01), tuple(b + nn + d * 0.01), tuple(a + nn)]
        bm = prisma(prof_, x - w * 0.42, x + w * 0.42); legno_(nome + "_puntone", bm, 0, "traversa", locale=_yz)
        unisci(nome + "_braccio", nome + "_ritto"); unisci(nome + "_puntone", nome + "_ritto", nome + "_braccio")
        impronta_muro("impronta_" + nome, x, zs - h / 2, 0.05, h / 2 + 0.03, nome + "_ritto")
        return [nome + "_braccio", nome + "_ritto"]
    if FIA == "pieni":
        prof_ = [(yb, zs), (yf, zs), (yf, zs - 0.03), (yb, zs - h)]
    else:   # sagomati: sotto un profilo a gola (ovolo + cavetto) e un riccio in fondo
        t = np.linspace(0, 1, 24); ys = yf + (yb - yf) * t
        zz = zs - 0.035 - (h - 0.035) * (t ** 1.6) * (0.85 + 0.15 * np.sin(t * math.pi * 2.2))
        prof_ = [(yb, zs), (yf, zs)] + [(y, z) for y, z in zip(ys, zz)][:-1] + [(yb, zs - h)]
    bm = prisma(prof_, x - w / 2, x + w / 2); legno_(nome, bm, 0, "traversa", locale=_yz)
    impronta_muro("impronta_" + nome, x, zs - h / 2, 0.05, h / 2 + 0.03, nome)
    return [nome]

if TIPO == "mensola_su_mensoloni":
    n_ap = 2 if L < 1.4 else 3; xs = XS_AP(n_ap); z_alto = R.misura("quota_mensola")
    for k in range(NF):
        zs = z_alto - k * PASSO * (1.05 if k else 1); nome = f"asse_{k + 1}"
        bordo = 0.11 if DEC == "bordo_sagomato" else None
        asse(nome, -L / 2, L / 2, YW - D, YW - 0.0005, zs, zs + T, appoggi=list(xs), bordo=bordo); PARTI_FILE.append(nome)
        for j, x in enumerate(xs):
            mp = mensolone(f"mensolone_{k + 1}_{j + 1}", x, zs + 0.0008, D); unisci(nome, *mp)
        impronta_muro(f"impronta_{nome}", 0.0, zs + T / 2, L / 2 - 0.02, T / 2 + 0.03, nome)
        if CON == "vasellame":   # listello davanti per i piatti ritti
            legno_(f"listello_{k + 1}", scatola(-L / 2 + 0.02, L / 2 - 0.02, YW - D + 0.004, YW - D + 0.018, zs + T - 0.002, zs + T + 0.03), 0, "traversa")
            unisci(f"listello_{k + 1}", nome)
    ZTOP = z_alto + T
elif TIPO == "assi_su_pioli_nel_muro":
    npi = R.scelta("pioli_per_asse"); xs = XS_AP(npi); z_alto = R.misura("quota_mensola")
    for k in range(NF):
        zs = z_alto - k * PASSO; nome = f"asse_{k + 1}"
        # l'asse è grezza: larghezza che cambia un poco da un capo all'altro (taglio a filo del tronco)
        asse(nome, -L / 2, L / 2, YW - D, YW - 0.004, zs, zs + T * 0.9, appoggi=list(xs)); PARTI_FILE.append(nome)
        for j, x in enumerate(xs):
            pn = f"piolo_{k + 1}_{j + 1}"; r = 0.016
            bm = tornio([(0, r * 1.05), (0.02, r), (D * 0.92, r * 0.92), (D * 0.92 + 0.012, r * 0.8)], lati=12)
            pezzo(pn, bm, 0.0025, 2, smusso=0.0, spigoli=0.0012, extra=lambda P, N, c: tinta(P, N, c, "traversa"),
                  posa=lambda P, x=x, zs=zs, r=r: np.c_[P[:, 0] + x, YW - P[:, 2], P[:, 1] + zs - r + 0.0015])
            unisci(nome, pn); impronta_muro("impronta_" + pn, x, zs - r, 0.045, 0.045, pn)
    ZTOP = z_alto + T
    difetto("assi", "assi grezze appoggiate su pioli piantati nei fori del muro", "tipo della scheda delle variabili")
elif TIPO in ("scaffale_a_ripiani", "portapiatti_a_giorno"):
    PP = TIPO == "portapiatti_a_giorno"
    z0 = R.misura("quota_portapiatti") if PP else 0.0
    zb = z0 + (0.0 if PP else (0.1 if FIA != "nessuno" else 0.08))
    H = (NF - 1) * PASSO + (0.22 if PP else (0.3 if NF > 1 else 0.36)) + zb - z0
    ZTOP = z0 + H; y_f, y_b = YW - D, YW
    sw = T                                         # spessore dei fianchi
    if FIA == "nessuno" and not PP:                # quattro montanti con traverse
        m_ = 0.045
        for nome, sx, sy in (("montante_davanti_sx", -1, -1), ("montante_davanti_dx", 1, -1), ("montante_dietro_dx", 1, 1), ("montante_dietro_sx", -1, 1)):
            x_ = sx * (L / 2 - m_ / 2); y_ = (y_f + m_ / 2) if sy < 0 else (y_b - m_ / 2)
            legno_(nome, scatola(x_ - m_ / 2, x_ + m_ / 2, y_ - m_ / 2, y_ + m_ / 2, 0.0, ZTOP + 0.03), 2, "traversa")
            impronta_pav("impronta_" + nome, x_, y_, 0.05, 0.05, nome)
        FIANCHI = ["montante_*"]; xin = L / 2 - m_
        for sx, lato in ((-1, "sx"), (1, "dx")):
            for k, zz in enumerate((0.05, ZTOP - 0.05)):
                xc = sx * (L / 2 - m_ / 2)
                legno_(f"traversa_{lato}_{k + 1}", scatola(xc - 0.011, xc + 0.011, y_f + m_ - 0.003, y_b - m_ + 0.003, zz - 0.02, zz + 0.02), 1, "traversa")
                unisci(f"traversa_{lato}_{k + 1}", f"montante_davanti_{lato}", f"montante_dietro_{lato}")
        if not MURO:   # croce di sant'Andrea dietro, che tiene in squadra lo scaffale libero
            for k, (a, b) in enumerate((((-xin, 0.06), (xin, ZTOP - 0.06)), ((xin, 0.06), (-xin, ZTOP - 0.06)))):
                a = np.array(a); b = np.array(b); d = b - a; d /= np.linalg.norm(d); nn = np.array([-d[1], d[0]]) * 0.012
                bm = prisma([tuple(a - nn), tuple(b - nn), tuple(b + nn), tuple(a + nn)], y_b - 0.014 - (0.012 if k else 0), y_b - 0.002 - (0.012 if k else 0))
                legno_(f"croce_{k + 1}", bm, 0, "traversa", locale=_xz); unisci(f"croce_{k + 1}", "montante_dietro_*")
            difetto("croce", "croce di sant'Andrea dietro: lo scaffale libero non ha il muro che lo tiene", "appoggio libero")
    else:
        prof_s = None
        if FIA == "sagomati" or (PP and FIA == "nessuno"):
            # fianco a sagoma: testa a riccio sopra, piede a zampa sotto, bordo davanti a gola fra un ripiano e l'altro
            zz = np.linspace(z0, ZTOP, 90); zr_ = zb + PASSO * np.arange(NF)
            dist = np.min(np.abs(zz[:, None] - (zr_[None, :] + 0.025)), 1)
            dd = D * (0.8 + 0.2 * smooth(0.12, 0.05, dist))
            dd = np.where(zz > ZTOP - 0.09, D * (0.55 + 0.45 * np.sqrt(np.clip((ZTOP - zz) / 0.09, 0, 1))), dd)
            if not PP: dd = np.where(zz < 0.08, D * (1.0 - 0.18 * np.sin(np.clip(zz / 0.08, 0, 1) * math.pi)), dd)
            prof_s = [(y_b, z0), *[(y_b - d_, z_) for z_, d_ in zip(zz, dd)], (y_b, ZTOP)]
        else:
            prof_s = [(y_b, z0), (y_f, z0), (y_f, ZTOP), (y_b, ZTOP)]
        for lato, x0 in (("sx", -L / 2), ("dx", L / 2 - sw)):
            bm = prisma(prof_s, x0, x0 + sw)
            if not PP and FIA == "pieni":   # arco ritagliato sotto, i fianchi fanno da piedi
                aw = D * 0.6; ys_ = np.linspace(y_b - (D - aw) / 2, y_f + (D - aw) / 2, 9)
                arco = [(y, 0.06 * math.sin(math.pi * (i / 8))) for i, y in enumerate(ys_)]
                bm.free(); bm = prisma([(y_b, 0.0), arco[0], *arco[1:-1], arco[-1], (y_f, 0.0), (y_f, ZTOP), (y_b, ZTOP)][::-1], x0, x0 + sw)
            legno_(f"fianco_{lato}", bm, 2, "fianco", locale=_yz)
            if not PP:
                for k, yy in enumerate((y_f + 0.03, y_b - 0.03)): impronta_pav(f"impronta_fianco_{lato}_{k + 1}", x0 + sw / 2, yy, 0.05, 0.05, f"fianco_{lato}")
        FIANCHI = ["fianco_*"]; xin = L / 2 - sw
    # ripiani
    xa = L / 2 - (0.045 if (FIA == "nessuno" and not PP) else sw)
    for k in range(NF):
        zs = zb + k * PASSO; nome = f"ripiano_{k + 1}"
        if k == NF - 1 and not PP and NF > 1: zs = ZTOP - T - 0.0005 if FIA != "nessuno" else zs
        bordo = 0.12 if DEC == "bordo_sagomato" and (k == NF - 1) else None
        asse(nome, -xa - 0.002, xa + 0.002, y_f + (0.0 if FIA != "nessuno" or PP else 0.0), y_b - (0.012 if (MURO or PP) else 0.0), zs, zs + T, appoggi=[-xa, xa], bordo=bordo)
        PARTI_FILE.append(nome); unisci(nome, *FIANCHI)
        if PP and k < NF:   # portapiatti: listello davanti e regolo dietro per i piatti ritti
            legno_(f"listello_{k + 1}", scatola(-xa - 0.001, xa + 0.001, y_f + 0.004, y_f + 0.016, zs + T - 0.002, zs + T + 0.045), 0, "traversa"); unisci(f"listello_{k + 1}", *FIANCHI)
            legno_(f"regolo_{k + 1}", scatola(-xa - 0.001, xa + 0.001, y_b - 0.03, y_b - 0.014, zs + T + 0.1, zs + T + 0.122), 0, "traversa"); unisci(f"regolo_{k + 1}", *FIANCHI)
    if MURO or PP:   # schienale di assi verticali
        nb = max(2, int(round(L / 0.22))); xs_ = np.linspace(-xa, xa, nb + 1)
        for i in range(nb):
            legno_(f"schienale_{i + 1}", scatola(xs_[i] + 0.0008, xs_[i + 1] - 0.0008, y_b - 0.017, y_b - 0.0008, z0 + 0.002 + (zb - z0) * (not PP), ZTOP - 0.002), 2, "fianco", spig=0.0008, vox=0.0028)
            unisci(f"schienale_{i + 1}", "ripiano_*")
        impronta_muro("impronta_schienale", 0.0, (z0 + ZTOP) / 2, min(0.12, L / 4), 0.06, "schienale_*") if PP else None
    if PP:
        legno_("cimasa", scatola(-L / 2 - 0.015, L / 2 + 0.015, y_f - 0.015, y_b - 0.0008, ZTOP, ZTOP + 0.03), 0, "traversa"); unisci("cimasa", *FIANCHI)
        if DEC == "intaglio":
            difetto("cimasa", "cimasa intagliata a archetti", "decoro della scheda delle variabili")
    if DEC == "intaglio" and not PP:
        legno_("cimasa", scatola(-L / 2 - 0.012, L / 2 + 0.012, y_f - 0.012, y_b, ZTOP + (0.03 if FIA == "nessuno" else 0.0), ZTOP + 0.06 + (0.03 if FIA == "nessuno" else 0.0)), 0, "traversa")
        unisci("cimasa", *FIANCHI)
    ZTOP += 0.06
    if not MURO:
        IMPR_M.clear()
elif RASTR:
    zr = R.misura("quota_rastrelliera"); PRESE.clear()
    if APP == "libero":
        # due cavalletti a A uniti da traverse: le lance stanno ritte coi calci in una trave forata e le aste in tacche in alto
        hz = zr + (0.25 if ARMI else 0.0)
        for lato, sx in (("sx", -1), ("dx", 1)):
            x_ = sx * L / 2
            for k, sy in enumerate((-1, 1)):
                a = np.array([sy * D / 2, 0.0]); b = np.array([sy * 0.004, hz + 0.01]); d = b - a; d /= np.linalg.norm(d); nn = np.array([-d[1], d[0]]) * 0.025
                bm = prisma([tuple(a - nn), tuple(b - nn), tuple(b + nn), tuple(a + nn)], x_ - 0.022, x_ + 0.022)
                legno_(f"gamba_{lato}_{k + 1}", bm, 2, "traversa", locale=_yz)
                impronta_pav(f"impronta_gamba_{lato}_{k + 1}", x_, sy * D / 2, 0.05, 0.05, f"gamba_{lato}_{k + 1}")
            unisci(f"gamba_{lato}_1", f"gamba_{lato}_2")
        legno_("trave_alta", scatola(-L / 2 - 0.05, L / 2 + 0.05, -0.03, 0.03, hz - 0.04, hz + 0.0), 0, "traversa"); unisci("trave_alta", "gamba_*")
        yl = lambda z: D / 2 - (D / 2 - 0.004) * z / (hz + 0.01) + 0.012
        legno_("trave_bassa", scatola(-L / 2 - 0.02, L / 2 + 0.02, -yl(0.16), yl(0.16), 0.12, 0.16), 0, "traversa"); unisci("trave_bassa", "gamba_*")
        FILE_Z = [hz] + ([hz - PASSO * 0.9] if NF > 1 else [])
        if NF > 1:
            legno_("trave_mezzo", scatola(-L / 2 - 0.02, L / 2 + 0.02, -yl(FILE_Z[1] - 0.035), yl(FILE_Z[1] - 0.035), FILE_Z[1] - 0.035, FILE_Z[1]), 0, "traversa"); unisci("trave_mezzo", "gamba_*")
        if NF > 2: non_si_applica("ripiani", "il cavalletto libero porta al più due file")
    else:
        FILE_Z = [zr - k * PASSO for k in range(NF)]
        for k, zz in enumerate(FILE_Z):
            nome = f"traversa_{k + 1}"
            legno_(nome, scatola(-L / 2, L / 2, YW - 0.035, YW - 0.0008, zz - 0.06, zz), 0, "traversa")
            impronta_muro(f"impronta_{nome}_a", -L / 2 + 0.1, zz - 0.03, 0.06, 0.05, nome); impronta_muro(f"impronta_{nome}_b", L / 2 - 0.1, zz - 0.03, 0.06, 0.05, nome)
        for k, zz in enumerate(FILE_Z[1:], start=2):     # file basse: pioli con gli attrezzi corti appesi
            npi = max(3, int(L / 0.28)); xs_ = np.linspace(-L / 2 + 0.15, L / 2 - 0.15, npi)
            for j, x in enumerate(xs_):
                pn = f"piolo_{k}_{j + 1}"; r = 0.011; inc = 0.18
                pezzo(pn, tornio([(0, r), (0.07, r * 0.85), (0.085, r * 1.25), (0.095, r * 1.1), (0.1, r * 0.6)], lati=12), 0.0022, 2, smusso=0.0, spigoli=0.0008,
                      extra=lambda P, N, c: tinta(P, N, c, "presa"), posa=lambda P, x=x, zz=zz: (P @ rot("x", math.pi / 2 - inc).T) + np.array([x, YW - 0.033, zz - 0.03]))
                unisci(pn, f"traversa_{k}")
                PRESE.append((x, YW - 0.033 - 0.08 * math.cos(inc), zz - 0.03 + 0.08 * math.sin(inc), pn))
    ZTOP = max(FILE_Z) + 0.1
elif TIPO == "pioli_per_appendere":
    zp = R.misura("quota_pioli"); FILE_Z = [zp - k * 0.34 for k in range(NF)]
    for k, zz in enumerate(FILE_Z):
        nome = f"tavola_{k + 1}"; hb = 0.09
        if DEC == "bordo_sagomato":
            xs_ = np.linspace(-L / 2, L / 2, 40); top = zz + hb / 2 + 0.012 * np.abs(np.sin((xs_ + L / 2) / 0.1 * math.pi))
            bm = prisma([(-L / 2, zz - hb / 2), (L / 2, zz - hb / 2)] + [(x, z) for x, z in zip(xs_[::-1], top[::-1])], YW - 0.022, YW - 0.0008)
            legno_(nome, bm, 0, "traversa", locale=_xz)
        else:
            legno_(nome, scatola(-L / 2, L / 2, YW - 0.022, YW - 0.0008, zz - hb / 2, zz + hb / 2), 0, "traversa")
        impronta_muro(f"impronta_{nome}_a", -L / 2 + 0.08, zz, 0.06, 0.05, nome); impronta_muro(f"impronta_{nome}_b", L / 2 - 0.08, zz, 0.06, 0.05, nome)
        npi = max(3, int(L / 0.16)); xs_ = np.linspace(-L / 2 + 0.08, L / 2 - 0.08, npi)
        for j, x in enumerate(xs_):
            pn = f"piolo_{k + 1}_{j + 1}"; r = 0.011
            bm = tornio([(0, r), (0.07, r * 0.85), (0.085, r * 1.25), (0.095, r * 1.1), (0.1, r * 0.6)], lati=12)
            inc = 0.18   # i pioli puntano un poco in su perché non scivoli quel che si appende
            pezzo(pn, bm, 0.0022, 2, smusso=0.0, spigoli=0.0008, extra=lambda P, N, c: tinta(P, N, c, "presa"),
                  posa=lambda P, x=x, zz=zz: (P @ rot("x", math.pi / 2 - inc).T) + np.array([x, YW - 0.02, zz]))
            unisci(pn, nome)
            PRESE.append((x, YW - 0.02 - 0.08 * math.cos(inc), zz + 0.08 * math.sin(inc), pn))
    ZTOP = max(FILE_Z) + 0.1

# ---------------------------------------------------------------- stoviglie e oggetti (colori dal lusso)
STO = _mat("stoviglia-" + ("terracotta_grezza" if LUS < 0.3 else ("ceramica_invetriata" if LUS < 0.6 else "peltro")))
STO2 = _mat("stoviglia-legno_tornito")
def ogg(nome, bm, vox, colore, posa=None, extra=None, foglio=None):
    pezzo(nome, bm, vox, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=colore, posa=posa, extra=extra, foglio=foglio)
def patina(P, N, c):
    if POLV: c = mescola(c, np.clip(N[:, 2], 0, 1) * smooth(0.4, 0.8, rumore(P, 18, 3, 21)), TIN["polvere_grigia"], 0.5 * POLV)
    if FUMO: c = mescola(c, smooth(1.0, 2.0, P[:, 2]), TIN["fuliggine"], 0.25)
    return c
def a_terra(P, x, y, z, a=0.0):
    return (P @ rot("z", a).T) + np.array([x, y, z])

def liscio(prof, passo=0.004):
    """Profilo del tornio addolcito (Catmull-Rom sui punti (z, r)): niente gradini fra un anello e l'altro."""
    P = np.asarray(prof, float); P = np.r_[P[:1] * 2 - P[1:2], P, P[-1:] * 2 - P[-2:-1]]; out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]; n = max(2, int(np.linalg.norm(p2 - p1) / passo))
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(P[-2]); return [(float(z), max(0.0005, float(r))) for z, r in out]
STO_V = [_mat("stoviglia-terracotta_grezza"), _mat("stoviglia-ceramica_invetriata"), _mat("stoviglia-legno_tornito"), _mat("stoviglia-peltro")]
def stile_sto(nome):
    """Colore e decoro di un pezzo di vasellame: il lusso sposta fra terracotta, invetriata, legno e peltro; ogni pezzo un poco diverso."""
    g = np.random.default_rng(sum(map(ord, nome)) * 31 + legno.SEME)
    pes = np.array([max(0.05, 0.9 - LUS * 1.6), 0.25 + LUS * 0.6, 0.25, max(0.0, LUS - 0.45) * 2.0]); k = int(g.choice(4, p=pes / pes.sum()))
    m_ = STO_V[k]; base = m_["base"] * (0.9 + 0.2 * g.random()) if "base" in m_ else list(m_.values())[0]
    dec = g.random()
    return base, m_, k, dec, g
def colore_sto(nome, h):
    base, m_, k, dec, g = stile_sto(nome)
    acc = m_.get("ingobbio", m_.get("chiaro", base)); scu = m_.get("scuro", base * 0.6)
    def _ex(P, N, c):
        z = P[:, 2] - P[:, 2].min(); zz = z / max(h, 1e-6)
        if k == 0 and dec < 0.45:   # terracotta con una fascia d'ingobbio e due righe graffite
            c = mescola(c, smooth(0.04, 0.0, np.abs(zz - 0.62) - 0.08), acc, 0.85)
            c = mescola(c, smooth(0.012, 0.0, np.abs(np.abs(zz - 0.62) - 0.08)), scu, 0.8)
        if k == 1:                  # vetrina che copre la parte alta e cola verso il piede
            cola = 0.35 + 0.12 * np.sin(np.arctan2(P[:, 1] - P[:, 1].mean(), P[:, 0] - P[:, 0].mean()) * 7)
            c = mescola(c, smooth(cola - 0.03, cola + 0.03, zz), acc if dec < 0.5 else scu, 0.85)
        if k == 2: c = mescola(c, smooth(0.45, 0.55, np.abs(np.sin(z * 260 + 3 * rumore(P, 6, 2, 3)))), scu, 0.25)
        return patina(P, N, c)
    return base, _ex
def piatto(nome, r, posa):
    prof = [(0, r * 0.5), (0.003, r * 0.56), (0.01, r * 0.82), (0.016, r), (0.019, r * 0.97), (0.012, r * 0.84), (0.007, r * 0.58), (0.0075, r * 0.3)]
    base, ex = colore_sto(nome, 0.02)
    ogg(nome, tornio(liscio(prof, 0.003), lati=30), 0.002, base, posa=posa, extra=ex)
def ciotola(nome, r, posa):
    prof = [(0, r * 0.45), (0.004, r * 0.5), (0.028, r * 0.86), (0.05, r), (0.053, r * 0.93), (0.03, r * 0.8), (0.012, r * 0.4), (0.011, r * 0.2)]
    base, ex = colore_sto(nome, 0.053)
    ogg(nome, tornio(liscio(prof, 0.003), lati=26), 0.002, base, posa=posa, extra=ex)
def brocca(nome, h, posa):
    r = h * 0.3
    g = np.random.default_rng(sum(map(ord, nome)) + 7); pan = 0.3 + 0.12 * g.random(); col = 0.78 + 0.1 * g.random()
    prof = [(0, r * 0.62), (0.008, r * 0.68), (h * pan, r), (h * 0.6, r * 0.88), (h * col, r * 0.44), (h * 0.9, r * 0.46), (h, r * 0.58), (h * 1.004, r * 0.5), (h * 0.92, r * 0.42), (h * 0.85, r * 0.36)]
    base, ex = colore_sto(nome, h)
    ogg(nome, tornio(liscio(prof, 0.003), lati=26), 0.0022, base, posa=posa, extra=ex)
    pts = [(r * 0.45, 0, h * 0.9), (r * 1.05, 0, h * 0.88), (r * 1.3, 0, h * 0.7), (r * 1.2, 0, h * 0.48), (r * 0.86, 0, h * 0.38)]
    t = np.linspace(0, 1, 22); P = np.array(pts); s_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; s_ /= s_[-1]
    curva = np.c_[[np.interp(t, s_, P[:, i]) for i in range(3)]].T
    ogg(nome + "_ansa", tubo(curva, r * 0.09, 10), 0.0016, base, posa=posa, extra=ex); unisci(nome + "_ansa", nome)
def orcio(nome, h, posa, tappo=True):
    r = h * 0.38
    prof = [(0, r * 0.5), (0.012, r * 0.56), (h * 0.45, r), (h * 0.78, r * 0.72), (h * 0.88, r * 0.42), (h * 0.95, r * 0.44), (h, r * 0.47), (h * 1.003, r * 0.4), (h * 0.93, r * 0.36)]
    ogg(nome, tornio(liscio(prof, 0.004), lati=30), 0.002, STO["base"] if LUS < 0.6 else _mat("stoviglia-gres")["base"], posa=posa,
        extra=lambda P, N, c: patina(P, N, mescola(c, smooth(0.6, 0.9, rumore(P, 12, 3, 23)), STO.get("scuro", c[0]), 0.3)))
    if tappo:   # bocca chiusa da un panno legato
        bm = cumulo(0, 0, h * 0.965, r * 1.05, r * 1.05, h * 0.07, esp=2.0, gonfio=0.15, base=1.0)
        ogg(nome + "_panno", bm, 0.0018, TIN["lana_grezza"] if (hash(nome) % 2) else TIN["sacco"], posa=posa, extra=patina); unisci(nome + "_panno", nome)
        th = np.linspace(0, 2 * math.pi, 40); ring = np.c_[np.cos(th) * r * 0.5, np.sin(th) * r * 0.5, np.full(40, h * 0.975)]
        ogg(nome + "_spago", tubo(ring, 0.0022, 6), 0.0012, TIN["corda"], posa=posa); unisci(nome + "_spago", nome + "_panno")
def formaggio(nome, r, h, posa):
    ogg(nome, tornio([(0, r * 0.9), (0.006, r), (h - 0.006, r), (h, r * 0.9), (h + 0.001, r * 0.5)], lati=30), 0.002, TIN["crosta_formaggio"], posa=posa,
        extra=lambda P, N, c: patina(P, N, mescola(c, smooth(0.55, 0.85, rumore(P, 30, 3, 25)), TIN["formaggio"], 0.5)))
def pagnotta(nome, lx, ly, h, posa):
    ogg(nome, cumulo(0, 0, 0, lx, ly, h, esp=2.2, gonfio=0.05), 0.002, TIN["crosta"], posa=posa,
        extra=lambda P, N, c: patina(P, N, mescola(c, (np.abs(np.sin(P[:, 0] / lx * 9)) < 0.12) * smooth(h * 0.6, h * 0.9, P[:, 2] - P[:, 2].min()), TIN["farina"], 0.8)))
def rotolo(nome, l, r, col, posa):
    ogg(nome, tornio([(0, r * 0.95), (0.003, r), (l - 0.003, r), (l, r * 0.95), (l + 0.0005, r * 0.25)], lati=24), 0.002, col, posa=posa,
        extra=lambda P, N, c: patina(P, N, mescola(c, smooth(0.3, 0.5, np.abs(((np.arctan2(P[:, 1], P[:, 0] + 1e-9) * 6) % 1) - 0.5)) * 0.4, c[0] * 0.6, 0.6)))
def fagotto(nome, lx, ly, h, col, posa):
    ogg(nome, cumulo(0, 0, 0, lx, ly, h, esp=2.0, gonfio=0.2), 0.0025, col, posa=posa, extra=patina)
    ogg(nome + "_nodo", cumulo(0, 0, h * 0.93, lx * 0.28, ly * 0.28, h * 0.22, esp=2.0, gonfio=0.3), 0.002, col, posa=posa, extra=patina); unisci(nome + "_nodo", nome)
def cassettina(nome, lx, ly, h, posa):
    pezzo(nome, scatola(-lx / 2, lx / 2, -ly / 2, ly / 2, 0, h), 0.0025, 0, smusso=0.002, spigoli=0.001, posa=posa, extra=lambda P, N, c: tinta(P, N, c, "fianco"))
def sacchetto(nome, r, h, col, posa):
    ogg(nome, cumulo(0, 0, 0, r * 2, r * 1.8, h, esp=2.0, gonfio=0.15), 0.0025, col, posa=posa, extra=patina)
    ogg(nome + "_collo", tornio([(h * 0.86, r * 0.36), (h * 0.96, r * 0.26), (h * 1.08, r * 0.4), (h * 1.1, r * 0.2)], lati=14), 0.002, col, posa=posa, extra=patina)
    unisci(nome + "_collo", nome)

# attrezzi: manico tondo + testa di ferro o di legno (le forme fini sono dello studio degli attrezzi, qui leggibili a colpo d'occhio)
def manico(nome, Lm, r, posa, col=None):
    pezzo(nome, tornio([(0, r * 0.9), (0.01, r), (Lm - 0.01, r * 0.92), (Lm, r * 0.8)], lati=10), 0.002, 2, smusso=0.0, spigoli=0.0006, posa=posa,
          extra=lambda P, N, c: tinta(P, N, c, "presa"))
def ferro_(nome, bm, posa, vox=0.0016):
    ogg(nome, bm, vox, FER["base"], posa=posa, extra=lambda P, N, c: mescola(c, smooth(0.45, 0.85, rumore(P, 40, 3, 27)), FER["ruggine"], 0.45 * (R.segno("polvere") or 0.3)))
def attrezzo_lungo(nome, quale, Lm, posa):
    """Attrezzo lungo in coordinate proprie: manico lungo +Z da 0 a Lm, testa in cima (rivolta verso +Z o di lato)."""
    r = 0.016; manico(nome, Lm, r, posa)
    if quale == "rastrello":
        pezzo(nome + "_testa", scatola(-0.2, 0.2, -0.018, 0.018, Lm - 0.01, Lm + 0.03), 0.0025, 0, smusso=0.002, spigoli=0.001, posa=posa, extra=lambda P, N, c: tinta(P, N, c, "presa"))
        unisci(nome + "_testa", nome)
        for i, x in enumerate(np.linspace(-0.18, 0.18, 10)):
            pezzo(f"{nome}_dente_{i + 1}", tornio([(0, 0.005), (0.075, 0.004), (0.08, 0.002)], lati=8), 0.0016, 2, smusso=0.0, spigoli=0.0, posa=lambda P, x=x: posa(np.c_[P[:, 0] + x, -P[:, 2] + 0.012, P[:, 1] + Lm + 0.01]),
                  extra=lambda P, N, c: tinta(P, N, c, "presa"))
            unisci(f"{nome}_dente_{i + 1}", nome + "_testa")
    elif quale == "forca":
        for i, x in enumerate((-0.05, 0.0, 0.05)):
            pts = np.c_[np.full(16, x * 0.0), np.zeros(16), np.linspace(Lm - 0.05, Lm + 0.3, 16)]
            pts[:, 0] = x * np.clip((pts[:, 2] - Lm + 0.05) / 0.12, 0, 1) ** 0.7
            ferro_(f"{nome}_rebbio_{i + 1}", tubo(pts, np.linspace(0.006, 0.003, 16), 8), posa); unisci(f"{nome}_rebbio_{i + 1}", nome)
    elif quale == "pala":
        bm = tronco([(Lm - 0.04, 0.04, 0.035, 0, 0), (Lm + 0.04, 0.2, 0.012, 0, 0), (Lm + 0.3, 0.22, 0.008, 0, 0), (Lm + 0.33, 0.16, 0.006, 0, 0)])
        pezzo(nome + "_pala", bm, 0.002, 2, smusso=0.001, spigoli=0.001, posa=posa, extra=lambda P, N, c: tinta(P, N, c, "presa"))
        ferro_(nome + "_ghiera", scatola(-0.112, 0.112, -0.006, 0.006, Lm + 0.27, Lm + 0.335), posa)
        unisci(nome + "_pala", nome); unisci(nome + "_ghiera", nome + "_pala")
    elif quale == "falce":
        t = np.linspace(0, 1, 30); ang = t * 1.4
        pts = np.c_[np.sin(ang) * 0.5, -0.0 * t, Lm - 0.02 + (1 - np.cos(ang)) * 0.1]
        nastro = tubo(pts, np.linspace(0.02, 0.006, 30), 6)
        ferro_(nome + "_lama", nastro, posa, vox=0.0016); unisci(nome + "_lama", nome)
        pezzo(nome + "_impugnatura", tornio([(0, 0.012), (0.12, 0.012)], lati=8), 0.002, 2, smusso=0.0, spigoli=0.0, posa=lambda P: posa(np.c_[P[:, 2] - 0.0, P[:, 1], P[:, 0] + Lm * 0.55]),
              extra=lambda P, N, c: tinta(P, N, c, "presa")); unisci(nome + "_impugnatura", nome)
    elif quale == "zappa":
        bm = tronco([(0, 0.13, 0.008, 0, 0), (0.18, 0.11, 0.012, 0, 0), (0.2, 0.05, 0.03, 0, 0)])
        ferro_(nome + "_lama", bm, lambda P: posa(np.c_[P[:, 0], P[:, 2] - 0.19, P[:, 1] + Lm - 0.03])); unisci(nome + "_lama", nome)
    elif quale == "lancia":
        ferro_(nome + "_punta", tornio([(Lm - 0.09, r * 1.05), (Lm, r * 1.05), (Lm + 0.02, 0.022), (Lm + 0.12, 0.03), (Lm + 0.25, 0.003)], lati=4), posa); unisci(nome + "_punta", nome)
        ferro_(nome + "_puntale", tornio([(-0.04, 0.008), (0.0, r * 1.05), (0.06, r * 1.05)], lati=10), posa); unisci(nome + "_puntale", nome)
    elif quale == "alabarda":
        ferro_(nome + "_punta", tornio([(Lm - 0.2, r * 1.05), (Lm, r * 1.05), (Lm + 0.25, 0.003)], lati=4), posa); unisci(nome + "_punta", nome)
        sc = [(0.0, -0.1), (0.2, -0.13), (0.24, 0.04), (0.2, 0.12), (0.0, 0.08)]
        bm = prisma([(y, z) for y, z in sc], -0.004, 0.004)
        ferro_(nome + "_scure", bm, lambda P: posa(np.c_[P[:, 2], P[:, 0] + r * 0.6, P[:, 1] + Lm - 0.12])); unisci(nome + "_scure", nome)
        ferro_(nome + "_becco", tronco([(0, 0.05, 0.008, 0, 0), (0.12, 0.004, 0.004, 0, 0.02)]), lambda P: posa(np.c_[P[:, 1], -P[:, 2] - r * 0.6, P[:, 0] + Lm - 0.1])); unisci(nome + "_becco", nome)
    elif quale == "ascia":
        sc = [(0.0, -0.03), (0.13, -0.07), (0.16, 0.0), (0.13, 0.07), (0.0, 0.03)]
        ferro_(nome + "_lama", prisma(sc, -0.009, 0.009), lambda P: posa(np.c_[P[:, 2], P[:, 0] + r * 0.4, P[:, 1] + Lm - 0.05])); unisci(nome + "_lama", nome)
def attrezzo_corto(nome, quale, posa):
    """Attrezzo corto sdraiato su un'asse: lungo X, appoggio a z = 0."""
    if quale == "martello":
        manico(nome, 0.3, 0.011, lambda P: posa(np.c_[P[:, 2] - 0.15, P[:, 1], P[:, 0] + 0.012]))
        ferro_(nome + "_testa", scatola(0.13, 0.16, -0.05, 0.05, 0.0, 0.03), posa); unisci(nome + "_testa", nome)
    elif quale == "pialla":
        pezzo(nome, scatola(-0.12, 0.12, -0.03, 0.03, 0.0, 0.055), 0.0022, 0, smusso=0.004, spigoli=0.001, posa=posa, extra=lambda P, N, c: tinta(P, N, c, "presa"))
        ferro_(nome + "_ferro", scatola(-0.01, 0.01, -0.022, 0.022, 0.03, 0.08), lambda P: posa(P @ rot("y", 0.6).T + np.array([0.0, 0, 0.0])))
        pezzo(nome + "_cuneo", scatola(-0.03, 0.0, -0.012, 0.012, 0.04, 0.085), 0.002, 0, smusso=0.002, spigoli=0.0, posa=posa, extra=lambda P, N, c: tinta(P, N, c, "presa"))
        unisci(nome + "_ferro", nome); unisci(nome + "_cuneo", nome)
    elif quale == "scalpello":
        manico(nome, 0.13, 0.012, lambda P: posa(np.c_[P[:, 2] - 0.12, P[:, 1], P[:, 0] + 0.012]))
        ferro_(nome + "_lama", tronco([(0.0, 0.012, 0.008, 0, 0), (0.12, 0.022, 0.003, 0, 0)]), lambda P: posa(np.c_[P[:, 2] + 0.005, P[:, 1], P[:, 0] + 0.008])); unisci(nome + "_lama", nome)
    elif quale == "sega":
        ferro_(nome, prisma([(-0.25, 0.0), (0.2, 0.0), (0.2, 0.09), (-0.25, 0.05)], 0.0, 0.002), posa)
        pezzo(nome + "_manico", prisma([(0.18, -0.01), (0.3, -0.01), (0.3, 0.11), (0.18, 0.11)], -0.002, 0.02), 0.002, 0, smusso=0.003,
              spigoli=0.0008, posa=posa, extra=lambda P, N, c: tinta(P, N, c, "presa")); unisci(nome + "_manico", nome)

# ---------------------------------------------------------------- contenuto sulle assi
def sulle_assi():
    n_ogg = 0
    for k, a in enumerate(PARTI_FILE):
        x0, x1, y0, y1, z1, frec = ASSI[a]; lungo = x1 - x0; dep = y1 - y0; yc = (y0 + y1) / 2
        CONT = CON
        if CONT == "vuoto":
            if k == 0 and len(PARTI_FILE) > 1: continue
            # anche vuota una mensola tiene qualcosa di dimenticato: una ciotola capovolta, uno straccio
            x = x0 + lungo * float(RR.uniform(0.2, 0.8)); z = sopra(a, x) - 0.0015
            ciotola(f"dimenticata_{k + 1}", 0.06, lambda P, x=x, z=z: (P @ rot("x", math.pi).T) + np.array([x, yc, z + 0.053])); unisci(f"dimenticata_{k + 1}", a)
            continue
        x = x0 + 0.04; i = 0; pp = TIPO == "portapiatti_a_giorno"
        while x < x1 - 0.06:
            sp = None; nome = f"{CONT[:6]}_{k + 1}_{i + 1}"
            if CONT == "vasellame":
                scelta = "piatto" if (pp or (k % 2 == 0 and i % 3 != 2)) else ["brocca", "ciotole", "boccale"][i % 3]
                if scelta == "piatto":
                    r = float(RR.uniform(0.09, 0.13)); w_ = 0.026; inc = 0.28 if (pp or MURO) else 0.0
                    if x + w_ > x1 - 0.04: break
                    zp = sopra(a, x + w_ / 2) - 0.0015; yb = y1 - (0.03 if pp else 0.012); yP = yb - r * math.sin(inc) - 0.02
                    def _pp(P, x=x, zp=zp, r=r, inc=inc, yP=yP):
                        Q = P @ rot("x", -(math.pi / 2 - inc)).T; Q = Q @ rot("z", math.pi / 2).T
                        return Q - np.array([0, 0, Q[:, 2].min()]) + np.array([x + 0.012, yP, zp])
                    piatto(nome, r, _pp); sp = w_ * (0.9 if pp else 1.3)
                elif scelta == "brocca":
                    h = float(RR.uniform(0.18, 0.26)); zp = sopra(a, x + 0.05) - 0.0015
                    brocca(nome, h, lambda P, x=x, zp=zp, h=h: a_terra(P, x + h * 0.3 + 0.005, yc, zp, float(RR.uniform(-2.6, -0.6)))); sp = h * 0.75
                elif scelta == "ciotole":
                    zp = sopra(a, x + 0.07) - 0.0015; zz = zp
                    for j in range(int(RR.integers(2, 4))):
                        rr_ = 0.07 - j * 0.004
                        ciotola(f"{nome}_{j + 1}", rr_, lambda P, x=x, zz=zz: a_terra(P, x + 0.075, yc, zz))
                        unisci(f"{nome}_{j + 1}", a if j == 0 else f"{nome}_{j}"); zz += 0.016
                    sp = 0.16; i += 1; x += sp + float(RR.uniform(0.01, 0.04)); n_ogg += 1; continue
                else:
                    zp = sopra(a, x + 0.04) - 0.0015
                    brocca(nome, 0.12, lambda P, x=x, zp=zp: a_terra(P, x + 0.04, yc - dep * 0.1, zp, float(RR.uniform(-2.8, -0.4)))); sp = 0.1
            elif CONT == "vasi_e_orci":
                h = float(RR.uniform(0.16, 0.34)) if dep > 0.22 else float(RR.uniform(0.12, 0.2)); r = h * 0.38
                if r * 2 > dep * 1.05: h = dep * 1.05 / 0.76; r = h * 0.38
                zp = sopra(a, x + r) - 0.002
                orcio(nome, h, lambda P, x=x, zp=zp, r=r: a_terra(P, x + r, yc, zp), tappo=bool(RR.random() < 0.7)); sp = 2 * r + 0.01
            elif CONT == "formaggi_o_pani":
                if (k + i) % 3 != 2:
                    r = min(dep * 0.45, float(RR.uniform(0.11, 0.17))); h = float(RR.uniform(0.07, 0.11)); zz = sopra(a, x + r) - 0.0015
                    for j in range(int(RR.integers(1, 3)) if r < 0.15 else 1):
                        formaggio(f"{nome}_{j + 1}", r * (1 - 0.05 * j), h, lambda P, x=x, zz=zz, r=r: a_terra(P, x + r, yc, zz))
                        unisci(f"{nome}_{j + 1}", a if j == 0 else f"{nome}_{j}"); zz += h - 0.001
                    sp = 2 * r + 0.015; x += sp; i += 1; n_ogg += 1; continue
                lx = float(RR.uniform(0.16, 0.24)); zp = sopra(a, x + lx / 2) - 0.0015
                pagnotta(nome, lx, min(dep * 0.8, lx * 0.8), lx * 0.38, lambda P, x=x, zp=zp, lx=lx: a_terra(P, x + lx / 2, yc, zp, float(RR.uniform(-0.3, 0.3)))); sp = lx + 0.01
            elif CONT == "merce":
                q = (i + k) % 4
                if q == 0:
                    l_ = min(dep * 0.95, 0.4); r = 0.05; zp = sopra(a, x + r) - 0.002
                    rotolo(nome, l_, r, [TIN["tela_blu"], TIN["tela_rossa"], TIN["lana_grezza"]][int(RR.integers(0, 3))],
                           lambda P, x=x, zp=zp, r=r, l_=l_: (P @ rot("x", -math.pi / 2).T) + np.array([x + r, yc - l_ / 2, zp + r])); sp = 2 * r + 0.008
                elif q == 1:
                    lx = 0.2; zp = sopra(a, x + lx / 2) - 0.003
                    fagotto(nome, lx, min(dep * 0.8, 0.18), 0.12, TIN["sacco"], lambda P, x=x, zp=zp, lx=lx: a_terra(P, x + lx / 2, yc, zp)); sp = lx + 0.01
                elif q == 2:
                    lx = float(RR.uniform(0.14, 0.22)); zp = sopra(a, x + lx / 2) - 0.0015
                    cassettina(nome, lx, min(dep * 0.75, 0.16), float(RR.uniform(0.08, 0.13)), lambda P, x=x, zp=zp, lx=lx: a_terra(P, x + lx / 2, yc, zp)); sp = lx + 0.012
                else:
                    r = 0.07; zp = sopra(a, x + r) - 0.003
                    sacchetto(nome, r, 0.17, TIN["sacco"], lambda P, x=x, zp=zp, r=r: a_terra(P, x + r, yc, zp)); sp = 2 * r + 0.01
            elif CONT == "attrezzi":
                q = ["pialla", "martello", "cassetta", "scalpello", "sega", "scalpello"][(i + k * 2) % 6]; w_ = {"pialla": 0.25, "martello": 0.32, "scalpello": 0.15, "sega": 0.56, "cassetta": 0.2}[q]
                if q == "cassetta":
                    zp = sopra(a, x + 0.1) - 0.0015
                    cassettina(nome, 0.2, min(dep * 0.7, 0.14), 0.08, lambda P, x=x, zp=zp: a_terra(P, x + 0.1, yc, zp, float(RR.uniform(-0.1, 0.1))))
                    for c_ in range(6):
                        cx_ = x + 0.04 + c_ * 0.024; cn = f"{nome}_chiodo_{c_ + 1}"
                        ferro_(cn, tornio([(0, 0.0025), (0.05, 0.002), (0.052, 0.006), (0.056, 0.006)], lati=6), lambda P, cx_=cx_, zp=zp: (P @ rot("y", 0.5 + 0.3 * math.sin(cx_ * 50)).T) + np.array([cx_, yc + 0.02 * math.cos(cx_ * 80), zp + 0.05]))
                        unisci(cn, nome)
                    unisci(nome, a); x += 0.22 + float(RR.uniform(0.004, 0.03)); i += 1; n_ogg += 1; continue
                if q == "scalpello" and x + 0.27 > x1 - 0.03: break
                if x + w_ > x1 - 0.03: break
                zp = sopra(a, x + w_ / 2) - 0.0012
                ang_ = float(RR.uniform(-0.12, 0.12)) if q != "scalpello" else -math.pi / 2 + float(RR.uniform(-0.15, 0.15))
                attrezzo_corto(nome, q, lambda P, x=x, zp=zp, w_=w_, ang_=ang_: a_terra(P, x + w_ / 2, yc + (0.0 if q != "sega" else -dep * 0.1), zp, ang_)); sp = w_ + 0.02
            unisci(nome, a); x += sp + float(RR.uniform(0.004, 0.03)); i += 1; n_ogg += 1
    return n_ogg

def alle_prese():
    """Pioli per appendere: ogni presa porta un oggetto appeso con un cappio di corda (o il suo foro)."""
    n = 0
    for j, (x, y, z, pn) in enumerate(PRESE):
        if CON == "vuoto" and j % 3: continue
        nome = f"appeso_{j + 1}"; q = CON
        giu = 0.06                                               # il cappio scende di tanto sotto il piolo
        cappio = fitto([(x - 0.006, y - 0.004, z + 0.006), (x, y - 0.006, z + 0.013), (x + 0.006, y - 0.004, z + 0.006), (x + 0.004, y - 0.02, z - giu * 0.6), (x, y - 0.025, z - giu)], 0.004)
        if q in ("vuoto",) and j % 3 == 0:
            ogg(nome + "_corda", tubo(fitto([(x - 0.008, y, z + 0.01), (x, y - 0.004, z + 0.016), (x + 0.008, y, z + 0.01), (x + 0.03, y - 0.03, z - 0.08), (x - 0.02, y - 0.03, z - 0.12), (x - 0.008, y, z + 0.01)], 0.004), 0.004, 6), 0.0016, TIN["corda"])
            unisci(nome + "_corda", pn); n += 1; continue
        ogg(nome + "_cappio", tubo(cappio, 0.0025, 6), 0.0014, TIN["corda"]); unisci(nome + "_cappio", pn)
        zb = z - giu
        kind = {"vasellame": ["brocca", "padella", "mestolo"], "vasi_e_orci": ["brocca", "orcio"], "attrezzi": ["martello", "sega", "falcetto"],
                "merce": ["sacchetto", "matassa", "fagotto"], "formaggi_o_pani": ["formaggio", "aglio", "salame"]}.get(q, ["sacchetto"])[j % 3 if q != "vasi_e_orci" else j % 2]
        cy = y - 0.025
        if kind in ("brocca", "orcio"):
            h = 0.2 if kind == "brocca" else 0.24
            def _pb(P, x=x, zb=zb, h=h, cy=cy): Q = P @ rot("z", math.pi / 2).T; return Q + np.array([x, cy - h * 0.3 * 1.05, zb - h * 0.88 - 0.002])
            brocca(nome, h, _pb); unisci(nome + "_cappio", nome + "_ansa")
        elif kind == "padella":
            ogg(nome, tornio([(0, 0.08), (0.04, 0.1), (0.042, 0.094), (0.008, 0.075), (0.0085, 0.05)], lati=24), 0.0016, FER["base"],
                posa=lambda P, x=x, zb=zb, cy=cy: (P @ rot("x", math.pi / 2).T) + np.array([x, cy + 0.02, zb - 0.32]))
            ferro_(nome + "_coda", scatola(-0.01, 0.01, -0.004, 0.004, 0.0, 0.24), lambda P, x=x, zb=zb, cy=cy: P + np.array([x, cy - 0.0, zb - 0.235])); unisci(nome + "_coda", nome); unisci(nome + "_cappio", nome + "_coda")
        elif kind == "mestolo":
            ogg(nome, tornio([(0, 0.03), (0.025, 0.04), (0.026, 0.036), (0.004, 0.025), (0.0045, 0.012)], lati=18), 0.0014, STO2["base"],
                posa=lambda P, x=x, zb=zb, cy=cy: (P @ rot("x", math.pi / 2).T) + np.array([x, cy + 0.012, zb - 0.3]))
            pezzo(nome + "_manico", scatola(-0.008, 0.008, -0.004, 0.004, 0.0, 0.27), 0.0018, 2, smusso=0.002, spigoli=0.0, posa=lambda P, x=x, zb=zb, cy=cy: P + np.array([x, cy, zb - 0.27]),
                  extra=lambda P, N, c: tinta(P, N, c, "presa")); unisci(nome + "_manico", nome); unisci(nome + "_cappio", nome + "_manico")
        elif kind == "martello":
            manico(nome, 0.3, 0.011, lambda P, x=x, zb=zb, cy=cy: P + np.array([x, cy, zb - 0.3])); ferro_(nome + "_testa", scatola(-0.05, 0.05, -0.014, 0.014, -0.03, 0.0), lambda P, x=x, zb=zb, cy=cy: P + np.array([x, cy, zb - 0.3]))
            unisci(nome + "_testa", nome); unisci(nome + "_cappio", nome)
        elif kind == "sega":
            ferro_(nome, prisma([(-0.2, 0.0), (0.2, 0.0), (0.2, 0.08), (-0.2, 0.05)], -0.001, 0.001), lambda P, x=x, zb=zb, cy=cy: np.c_[P[:, 0] + x, P[:, 2] + cy, P[:, 1] + zb - 0.1])
            pezzo(nome + "_manico", prisma([(0.18, -0.02), (0.3, -0.02), (0.3, 0.1), (0.18, 0.1)], -0.01, 0.01), 0.002, 0, smusso=0.003, spigoli=0.0,
                  posa=lambda P, x=x, zb=zb, cy=cy: np.c_[P[:, 0] + x - 0.24, P[:, 2] + cy, P[:, 1] + zb - 0.1 + 0.0], extra=lambda P, N, c: tinta(P, N, c, "presa"))
            unisci(nome + "_manico", nome); unisci(nome + "_cappio", nome + "_manico")
        elif kind == "falcetto":
            manico(nome, 0.13, 0.012, lambda P, x=x, zb=zb, cy=cy: P + np.array([x, cy, zb - 0.13]))
            t = np.linspace(0, 1, 24); pts = np.c_[x + 0.16 * np.sin(t * 2.6), np.full(24, cy), zb - 0.13 - 0.16 * (1 - np.cos(t * 2.6)) * 0.5 - t * 0.02]
            ferro_(nome + "_lama", tubo(pts, np.linspace(0.008, 0.003, 24), 6), lambda P: P); unisci(nome + "_lama", nome); unisci(nome + "_cappio", nome)
        elif kind == "sacchetto":
            sacchetto(nome, 0.07, 0.2, TIN["sacco"], lambda P, x=x, zb=zb, cy=cy: P + np.array([x, cy, zb - 0.218])); unisci(nome + "_cappio", nome + "_collo")
        elif kind == "matassa":
            th = np.linspace(0, 2 * math.pi, 50)
            for q_ in range(5):
                ring = np.c_[x + 0.009 * (q_ - 2) + 0.0 * th, cy + 0.036 * np.sin(th), zb - 0.118 + 0.12 * np.cos(th)]
                ogg(f"{nome}_{q_ + 1}", tubo(ring, 0.005, 6, chiudi=False), 0.0016, TIN["corda"])
                unisci(f"{nome}_{q_ + 1}", nome + "_cappio" if q_ == 2 else f"{nome}_{q_ + 2 if q_ < 2 else q_}")
            n += 1; continue
        elif kind == "fagotto":
            fagotto(nome, 0.16, 0.12, 0.16, TIN["tela_blu"], lambda P, x=x, zb=zb, cy=cy: P + np.array([x, cy - 0.01, zb - 0.16 * 1.14])); unisci(nome + "_cappio", nome + "_nodo")
        elif kind == "formaggio":
            formaggio(nome, 0.08, 0.06, lambda P, x=x, zb=zb, cy=cy: (P @ rot("x", math.pi / 2).T) + np.array([x, cy + 0.03, zb - 0.083]))
            th = np.linspace(0, 2 * math.pi, 48); ring = np.c_[x + 0.083 * np.sin(th), cy + 0.0 * th, zb - 0.083 + 0.083 * np.cos(th)]
            ogg(nome + "_rete", tubo(ring, 0.003, 6, chiudi=False), 0.0014, TIN["corda"]); unisci(nome + "_rete", nome, nome + "_cappio")
        elif kind == "aglio":
            for q_ in range(6):
                zz = zb + 0.003 - q_ * 0.034; xx = x + (0.018 if q_ % 2 else -0.018)
                ogg(f"{nome}_{q_ + 1}", cumulo(0, 0, 0, 0.05, 0.05, 0.045, esp=2.0, gonfio=0.1), 0.0016, TIN["aglio"], posa=lambda P, xx=xx, zz=zz, cy=cy: (P @ rot("x", math.pi).T) + np.array([xx, cy, zz]))
                unisci(f"{nome}_{q_ + 1}", nome + "_cappio" if q_ == 0 else f"{nome}_{q_}")
            n += 1; continue
        elif kind == "salame":
            ogg(nome, tubo(fitto([(x, cy, zb), (x + 0.005, cy, zb - 0.12), (x - 0.01, cy, zb - 0.26)], 0.006), np.r_[0.012, np.full(40, 0.024), 0.014][:len(fitto([(x, cy, zb), (x + 0.005, cy, zb - 0.12), (x - 0.01, cy, zb - 0.26)], 0.006))], 10),
                0.002, TIN["salume"], extra=lambda P, N, c: mescola(c, smooth(0.6, 0.8, rumore(P, 60, 2, 31)), TIN["farina"], 0.4)); unisci(nome + "_cappio", nome)
        n += 1
    return n

def sulle_rastrelliere():
    """Attrezzi lunghi ritti: piede a terra (impronta), manico in una tacca della traversa."""
    if CON == "vuoto": return 0
    xs = np.linspace(-L / 2 + 0.12, L / 2 - 0.12, max(2, int(L / (0.22 if not ARMI else 0.16))))
    quali = (["lancia"] * 5 + ["alabarda"]) if ARMI else ["rastrello", "forca", "pala", "falce", "zappa", "ascia"] if POS != "bottega" else ["ascia", "pala", "zappa", "rastrello"]
    n = 0
    for j, x in enumerate(xs):
        q = quali[(j + int(RR.integers(0, 3))) % len(quali)] if not ARMI else quali[j % len(quali)]
        nome = f"{q}_{j + 1}"
        zt = FILE_Z[0]
        if APP == "libero":
            yb_ = 0.0; Lm = (2.1 if ARMI else 1.4) + float(RR.uniform(-0.1, 0.15))
            piede = np.array([x, 0.0, 0.0]); cima = np.array([x + float(RR.uniform(-0.02, 0.02)), 0.0, Lm])
            if q == "alabarda": Lm = 1.75
            posa = lambda P, x=x, a=float(RR.uniform(-0.6, 0.6)): (P @ rot("z", a).T) + np.array([x, 0.0, 0.0])
            posa = lambda P, x=x, a=float(RR.uniform(-0.6, 0.6)): (P @ rot("z", a).T) + np.array([x, 0.0, 0.1585])
            attrezzo_lungo(nome, q, Lm - 0.16, posa)
            unisci(nome, "trave_alta", "trave_bassa")
        else:
            Lm = 1.2 + float(RR.uniform(-0.1, 0.15))
            if q == "falce": Lm = 1.35
            # appoggiato al muro: piede avanti sul pavimento, manico contro la traversa alta (un poco inclinato)
            yp = YW - 0.22 - float(RR.uniform(0, 0.06)); zc = zt - 0.03; yc = YW - 0.035 - 0.017
            ang = math.atan2(YW - 0.052 - yp, zc) ; dirv = np.array([0.0, math.sin(ang), math.cos(ang)])
            Lm = zc / math.cos(ang) + 0.16 + float(RR.uniform(0.0, 0.18))
            R_ = rot("x", -ang); rz = float(RR.uniform(-0.5, 0.5))
            posa = lambda P, x=x, yp=yp, R_=R_, rz=rz: ((P @ rot("z", rz).T) @ R_.T) + np.array([x, yp, 0.0])
            attrezzo_lungo(nome, q, Lm, posa)
            unisci(nome, "traversa_1"); impronta_pav(f"impronta_{nome}", x, yp, 0.04, 0.04, nome)
            # tacca: due cavicchi che lo tengono di lato
            for s_, dx in (("a", -0.028), ("b", 0.028)):
                cn = f"cavicchio_{j + 1}{s_}"
                pezzo(cn, tornio([(0, 0.008), (0.06, 0.0075), (0.065, 0.005)], lati=8), 0.0018, 2, smusso=0.0, spigoli=0.0, extra=lambda P, N, c: tinta(P, N, c, "presa"),
                      posa=lambda P, x=x, dx=dx, zc=zc: np.c_[P[:, 0] + x + dx, YW - 0.034 - P[:, 2] + 0.002, P[:, 1] + zc])
                unisci(cn, "traversa_1")
        n += 1
    return n

if PARTI_FILE: N_OGG = sulle_assi()
elif TIPO == "pioli_per_appendere": N_OGG = alle_prese()
else:
    N_OGG = sulle_rastrelliere()
    if PRESE: N_OGG += alle_prese()
if ARMI: difetto("armi", "lance ritte e un'arma in asta: le armi sono il contenuto della rastrelliera", "tipo della scheda delle variabili")
difetto("contenuto", f"{CON.replace('_', ' ')}: {N_OGG} oggetti" if CON != "vuoto" else "vuoto: solo qualcosa di dimenticato e la polvere", "contenuto della scheda delle variabili")

# ---------------------------------------------------------------- muro e pavimento
XW0, XW1 = -L / 2 - 0.45, L / 2 + 0.45; ZW1 = max(ZTOP + 0.35, 1.0)
YF0 = YW - max(1.0, D + 0.75)
def colore_muro(P, N, c):
    X, Z = P[:, 0], P[:, 2]
    if POS == "stalla":     # assi verticali di tavolato, comenti scuri
        tv = np.floor((X + 0.5) / 0.22); k_ = (tv * 7 % 5) / 5.0
        c = mescola(c, np.ones(len(P)), TIN["legno_tagliato"] * 0.62 + TIN["polvere"] * 0.2, 0.95)
        c = c * (0.85 + 0.25 * k_[:, None]) * (0.92 + 0.12 * rumore(P * [8, 1, 0.3], 3, 3, 47)[:, None])
        c = mescola(c, smooth(0.006, 0.0, np.abs(((X + 0.5) % 0.22) - 0.11) - 0.104), COL["sporco"], 0.9)
        c = mescola(c, smooth(0.4, 0.0, Z) * smooth(0.2, 0.7, rumore(P, 6, 3, 41)), TIN["fango"], 0.6)
    elif POS == "dispensa":  # pietra a corsi, fresca e un po' umida
        i_ = np.floor(Z / 0.2); off = (i_ % 2) * 0.17; j_ = np.floor((X + off) / 0.34)
        k = ((i_ * 7 + j_ * 13) % 5).astype(int); base = np.array(PIE)[k] * 0.85
        c = mescola(c, np.ones(len(P)), np.zeros(3), 0.0); c = base * (0.9 + 0.2 * rumore(P, 30, 3, 42)[:, None])
        gz = np.abs((Z % 0.2) - 0.1); gx = np.abs(((X + off) % 0.34) - 0.17)
        c = mescola(c, ((gz > 0.092) | (gx > 0.163)).astype(float), TIN["intonaco_scuro"], 0.85)
        c = mescola(c, smooth(0.5, 0.0, Z) * smooth(0.4, 0.8, rumore(P, 4, 3, 43)), TIN["muffa"], 0.4)
    else:
        c = mescola(c, np.ones(len(P)), TIN["intonaco"], 0.95)
        c = mescola(c, smooth(0.45, 0.75, rumore(P, 3, 4, 44)), TIN["intonaco_scuro"], 0.35)
        if POS == "bottega":
            sc = smooth(0.78, 0.86, rumore(P, 2.2, 4, 45))
            i_ = np.floor(Z / 0.07); j_ = np.floor((X + (i_ % 2) * 0.12) / 0.24)
            mat_ = TIN["terracotta"] * (0.78 + 0.22 * ((i_ * 3 + j_ * 5) % 4)[:, None] / 3)
            giu = (np.abs((Z % 0.07) - 0.035) > 0.03) | (np.abs(((X + (i_ % 2) * 0.12) % 0.24) - 0.12) > 0.113)
            mat_ = mat_ * (1 - giu[:, None]) + TIN["intonaco_scuro"] * giu[:, None]
            bordo = smooth(0.78, 0.8, rumore(P, 2.2, 4, 45)) - sc
            c = c * (1 - sc[:, None]) + mat_ * sc[:, None]; c = mescola(c, np.clip(bordo * 8, 0, 1), COL["sporco"], 0.35)
            c = mescola(c, smooth(0.4, 0.0, Z), COL["sporco"], 0.3)
        if FUMO:
            c = mescola(c, smooth(0.5, ZW1 - 0.2, Z) * (0.7 + 0.3 * rumore(P * [2.5, 1, 1], 1.5, 3, 46)), TIN["fuliggine"], 0.75)
            c = mescola(c, smooth(0.3, 0.0, Z), COL["sporco"], 0.3)
    # ombra di contatto sotto le assi
    return c
def colore_pav(P, N, c):
    X, Y = P[:, 0], P[:, 1]
    c = mescola(c, np.ones(len(P)), TER_B[0], 0.9); c = mescola(c, smooth(0.3, 0.8, rumore(P * [1, 1, 0], 3, 4, 51)), TER_B[2], 0.5)
    if POS == "stalla":
        fili = smooth(0.62, 0.8, rumore(P * [1, 1, 0], 25, 4, 52)); c = mescola(c, fili, TIN["paglia"], 0.85)
        c = mescola(c, smooth(0.7, 0.9, rumore(P * [1, 1, 0], 5, 3, 53)), TIN["letame_umido"], 0.4)
    elif POS == "dispensa":
        i_ = np.floor(X / 0.4); j_ = np.floor((Y + (i_ % 2) * 0.2) / 0.4); k = ((i_ * 5 + j_ * 3) % 5).astype(int)
        c = np.array(PIE)[k] * (0.82 + 0.15 * rumore(P, 20, 3, 54)[:, None])
        c = mescola(c, ((np.abs((X % 0.4) - 0.2) > 0.192) | (np.abs(((Y + (i_ % 2) * 0.2) % 0.4) - 0.2) > 0.192)).astype(float), COL["sporco"], 0.7)
    elif POS == "bottega":
        c = mescola(c, smooth(0.72, 0.9, rumore(P * [1, 1, 0], 30, 4, 55)), TIN["truciolo"], 0.75)
    elif POS == "cucina":
        c = mescola(c, smooth(0.6, 0.85, rumore(P * [1, 1, 0], 2, 4, 56)), TIN["cenere"], 0.35)
    c = mescola(c, smooth(0.25, 0.0, YW - Y) * smooth(0.2, 0.8, rumore(P, 8, 3, 57)), COL["sporco"], 0.3) if MURO else c
    return c

passo_g = 0.04
xs_g = np.arange(XW0, XW1 + 1e-6, passo_g)
if MURO:
    zs_g = np.arange(0.0, ZW1 + 1e-6, passo_g)
    X_, Z_ = np.meshgrid(xs_g, zs_g, indexing="ij"); Pm = np.stack([X_, np.full_like(X_, YW), Z_], -1)
    bm = griglia_pts(Pm)
    f0 = next(iter(bm.faces))
    if f0.normal[1] > 0:
        for f in bm.faces: f.normal_flip()
    pezzo("muro", bm, 0.004, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["intonaco"], foglio=0.012, extra=colore_muro)
    for nome, x0, x1, z0, z1 in IMPR_M:
        xs_ = np.arange(x0, x1 + 1e-6, 0.0034); zs_ = np.arange(max(0.0, z0), z1 + 1e-6, 0.0034)
        X_, Z_ = np.meshgrid(xs_, zs_, indexing="ij"); bm = griglia_pts(np.stack([X_, np.full_like(X_, YW - 0.0008), Z_], -1))
        if next(iter(bm.faces)).normal[1] > 0:
            for f in bm.faces: f.normal_flip()
        pezzo(nome, bm, 0.004, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["intonaco"], foglio=0.0006, extra=colore_muro)
    unisci("muro", "pavimento")
ys_g = np.r_[np.arange(YF0, YW - 1e-6, passo_g), YW] if MURO else np.arange(-max(0.8, D / 2 + 0.6), max(0.8, D / 2 + 0.6) + 1e-6, passo_g)
X_, Y_ = np.meshgrid(xs_g, ys_g, indexing="ij"); bm = griglia_pts(np.stack([X_, Y_, np.zeros_like(X_)], -1))
if next(iter(bm.faces)).normal[2] < 0:
    for f in bm.faces: f.normal_flip()
pezzo("pavimento", bm, 0.004, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TER_B[0], foglio=0.012, extra=colore_pav)
for nome, x0, x1, y0, y1 in IMPR_P:
    xs_ = np.arange(x0, x1 + 1e-6, 0.0034); ys_ = np.arange(y0, min(y1, YW - 0.001) + 1e-6, 0.0034)
    X_, Y_ = np.meshgrid(xs_, ys_, indexing="ij"); bm = griglia_pts(np.stack([X_, Y_, np.full_like(X_, 0.0008)], -1))
    if next(iter(bm.faces)).normal[2] < 0:
        for f in bm.faces: f.normal_flip()
    pezzo(nome, bm, 0.004, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TER_B[0], foglio=0.0006, extra=colore_pav)
if not IMPR_P and not MURO: pass

# ---------------------------------------------------------------- segni e note
if POLV: difetto("polvere", "polvere sulle assi e sugli oggetti, più fitta dietro", R.dati["segni"]["polvere"]["motivo"])
if IMB and PARTI_FILE: difetto("assi", f"assi imbarcate: calano fino a {R.misura('freccia_imbarcato') * IMB * 1000:.0f} mm nel mezzo, gli oggetti seguono", R.dati["segni"]["imbarcato"]["motivo"])
if TARLO: difetto("legno", "forellini di tarlo, più fitti in basso", R.dati["segni"]["tarlo"]["motivo"])
if UNTO: difetto("assi", "bordo davanti scurito dalle mani", R.dati["segni"]["unto"]["motivo"])
if CONS: difetto("spigoli", "spigoli davanti consumati", R.dati["segni"]["spigoli_consumati"]["motivo"])
difetto("posizione", {"cucina": "fuliggine sul muro e sulle assi alte, cenere a terra", "bottega": "trucioli a terra, intonaco caduto a chiazze sui mattoni",
                      "dispensa": "muro di pietra fresco, muffa in basso, lastre a terra", "stalla": "tavolato di assi, paglia e fango a terra"}[POS], "posizione della scheda delle variabili")
if FIA != "nessuno" and TIPO in ("mensola_su_mensoloni",): difetto("mensoloni", f"mensoloni {FIA}", "fianchi della scheda delle variabili (nella mensola sono i mensoloni)")
if TIPO in ("rastrelliera_per_attrezzi", "rastrelliera_per_armi", "pioli_per_appendere") and FIA != "nessuno":
    non_si_applica("fianchi", "traverse e pioli non hanno fianchi")
if TIPO in ("rastrelliera_per_attrezzi", "rastrelliera_per_armi", "pioli_per_appendere") and DEC == "intaglio":
    non_si_applica("decoro", "l'intaglio sta sulle cimase degli scaffali")
if not MURO: difetto("appoggio", "libero in mezzo alla stanza, senza muro", "appoggio della scheda delle variabili")
LATO_P = None
