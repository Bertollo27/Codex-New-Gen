# Forma della macrocategoria CARRO (mezzi su terra: carriola, carretto a due ruote, carro a quattro ruote, carro a sponde
# per il fieno, slitta o treggia, carro coperto da viaggio, carro da parata).
# Struttura minima: un pianale (longheroni e tavole) che porta il carico, su ruote, pattini o una sola ruota, e qualcosa
# per tirarlo o spingerlo. Tutto il resto viene dalla scheda delle variabili (ricerca-reale/schede-variabili/carro.json,
# mappata in regole/carro.json): famiglia, traino, carico, ruote, sponde, avantreno, copertura, posizione, finitura.
# La esegue l'anello «forma» della catena con R, CTX, SEME_P. Il carro va lungo X col traino verso +X; Z in alto, il suolo
# a z = 0 (più i solchi); la vista di fianco guarda da -Y. I lati sono quelli del carro che va verso +X (sinistra = +Y).
# Coerenze della scheda: ruote uguali sullo stesso asse e anteriori ≤ posteriori (ruote_coppia), buoi col timone e il giogo,
# cavallo o asino con le stanghe (traino_e_stanghe), sponde uguali sui due lati (sponde_uguali). L'animale non si fa qui:
# è una creatura. L'asimmetria viene da fattura e uso (quarto rifatto, tavola rotta, fango, sterzo girato: DIFETTI).
import bpy, bmesh, math, json, os
import numpy as np
from mathutils import Vector
from legno import *
import legno
from regole import CARTELLA_REGOLE

def _matd(nome): return json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", nome + ".json"), encoding="utf-8"))
def _mat(nome): return {k: lin(v) for k, v in _matd(nome)["colori"].items()}
FER = _mat("metallo-ferro_battuto"); TIN = _mat("tinte-contenuti_e_segni"); VER = _mat("verghe-nocciolo")
TER_B = [lin(t) for t in _matd("terra-battuta-bruna")["tinte"]]; TER_C = [lin(t) for t in _matd("terra-battuta-chiara")["tinte"]]
PIE_ = [lin(t) for t in _matd("pietra-arenaria-bruna")["tinte"]]

FAM = R.scheda("famiglia") or "carretto_a_due_ruote"; TRA = R.scheda("traino") or "asino_o_mulo"; CAR = R.scheda("carico") or "vuoto"
RUO = R.scheda("ruote") or "a_raggi"; SPO = R.scheda("sponde") or "tavole"; AVA = R.scheda("avantreno_sterzante") or "no"
COPT = R.scheda("copertura") or "nessuna"; POS = R.scheda("posizione") or "aia_o_cortile"; FIN = R.scheda("finitura") or "grezza"
_var = R.registro.get("variabili", {})
def non_si_applica(g, perche):
    if g in _var: _var[g]["stato"] = f"non si applica: {perche}"
RR = R.caso("carro")
QUATTRO = ("carro_a_quattro_ruote", "carro_a_sponde_per_fieno", "carro_coperto_da_viaggio", "carro_da_parata")
CARRIOLA = FAM == "carriola"; SLITTA = FAM == "slitta_o_treggia"; DUE = FAM == "carretto_a_due_ruote"; Q4 = FAM in QUATTRO

# ---------------------------------------------------------------- coerenze che la scelta del master può aver scavalcato
if CARRIOLA:
    if TRA != "a_mano": non_si_applica("traino", "la carriola si spinge a mano"); TRA = "a_mano"
    if SPO == "rastrelliere_a_pioli": non_si_applica("sponde", "la carriola ha la sua cassetta"); SPO = "tavole"
if Q4 and TRA == "a_mano": non_si_applica("traino", "un carro a quattro ruote si tira con gli animali"); TRA = "cavallo"
if FAM == "carro_da_parata" and TRA == "buoi_a_giogo": non_si_applica("traino", "il carro da parata va coi cavalli"); TRA = "cavallo"
if not Q4: non_si_applica("avantreno_sterzante", "va su pattini" if SLITTA else "ha un solo asse"); AVA = "no"
if SLITTA: non_si_applica("ruote", "va su pattini, senza ruote")
if FAM == "carro_coperto_da_viaggio" and COPT == "nessuna": non_si_applica("copertura", "il carro coperto ha sempre la copertura"); COPT = "telo_su_cerchi"
if FAM == "carro_da_parata":
    if COPT == "nessuna": non_si_applica("copertura", "il carro da parata porta la cassa chiusa"); COPT = "cassa_chiusa_dipinta"
    if FIN == "grezza": non_si_applica("finitura", "il carro da parata è dipinto"); FIN = "dipinta"
if COPT == "cassa_chiusa_dipinta" and FAM not in ("carro_coperto_da_viaggio", "carro_da_parata"):
    non_si_applica("copertura", "la cassa chiusa sta sui carri da viaggio e da parata"); COPT = "telo_su_cerchi" if FAM in ("carretto_a_due_ruote", "carro_a_quattro_ruote") else "nessuna"
if COPT == "telo_su_cerchi" and FAM in ("carriola", "slitta_o_treggia", "carro_a_sponde_per_fieno"):
    non_si_applica("copertura", "non ha cerchi per un telo"); COPT = "nessuna"
if FAM == "carro_a_sponde_per_fieno" and SPO not in ("rastrelliere_a_pioli", "graticcio_di_vimini"):
    non_si_applica("sponde", "il carro da fieno ha le scale o il graticcio"); SPO = "rastrelliere_a_pioli"
if COPT != "nessuna" and SPO in ("nessuna_pianale", "rastrelliere_a_pioli"): non_si_applica("sponde", "sotto la copertura servono sponde di tavole"); SPO = "tavole"
if COPT == "cassa_chiusa_dipinta" and CAR != "vuoto": non_si_applica("carico", "dentro la cassa chiusa non si vede"); CAR = "vuoto"
if COPT == "telo_su_cerchi" and CAR in ("fieno_o_paglia", "letame"): non_si_applica("carico", "sotto il telo non si porta"); CAR = "sacchi"
if FIN == "dorata_scolpita" and FAM not in ("carro_da_parata", "carro_coperto_da_viaggio"): non_si_applica("finitura", "l'oro sta sui carri dei signori"); FIN = "dipinta"
if CARRIOLA and CAR == "persone_o_masserizie": non_si_applica("carico", "nella carriola le masserizie non stanno"); CAR = "sacchi"
if POS == "campo" and FAM in ("carro_da_parata", "carro_coperto_da_viaggio"): non_si_applica("posizione", "non va nei campi"); POS = "strada"
DIPINTO = FIN in ("dipinta", "dorata_scolpita"); ORO = FIN == "dorata_scolpita"

# ---------------------------------------------------------------- misure
L = R.misura("lungo_" + FAM)
DR = 0.0 if SLITTA else R.misura("ruota_" + FAM)
DA = DR * R.misura("anteriore_su_posteriore") if Q4 else DR
if Q4: L = max(L, 1.8 * (DR + DA) / 2 + 0.12)                                # le ruote dei due assi non si toccano
CG = R.misura("carreggiata"); TR = R.misura("trave"); TV = R.misura("tavola")
def mozzo_dim(D): return (0.12 if CARRIOLA else 0.16) + 0.14 * D, 0.045 + 0.05 * D        # lunghezza, raggio
LH, RH = mozzo_dim(DR) if not SLITTA else (0, 0)
if CARRIOLA: WB = R.misura("largo_carriola")
elif SLITTA: WB = CG - 0.2
else: WB = CG - LH - 0.16
BW, BH = TR * 0.85, TR * 1.1                                                 # longheroni
SINK = R.misura("affondo_ruota") * {"strada": 1.0, "campo": 1.6, "mercato": 0.25, "rimessa": 0.4, "aia_o_cortile": 0.8}[POS]
VOX = 0.0055; VOXP = 0.0042
STZ = math.radians(R.misura("sterzo")) * (1 if RR.random() < 0.5 else -1) if AVA == "sì" else 0.0
difetto("carro", f"{FAM.replace('_', ' ')} lungo {L:.2f} m, carreggiata {CG:.2f} m" + (f", ruote {DR:.2f} m" if DR else ""), "famiglia dalla scheda delle variabili")

# ---------------------------------------------------------------- colori: legno dipinto, scrostato
PITT = [TIN["pittura_rossa"], TIN["pittura_verde"], TIN["pittura_blu"]]
i_p = int(RR.integers(0, 3)); PIT_C = PITT[i_p]; PIT_R = PITT[(i_p + 1 + int(RR.integers(0, 2))) % 3] if RR.random() < 0.6 else PIT_C
SCROST = R.segno("pittura_scrostata") if DIPINTO else None
FANGO = R.segno("fango"); CONSUMO = R.segno("spigoli_consumati"); RUGG = R.segno("ruggine"); MUSCHIO = R.segno("muschio")
def vernice(col, bordo=True, fregi=None):
    """Pittura sopra il legno: copre la venatura, salta a chiazze (pittura_scrostata), filetti chiari o d'oro sui bordi."""
    if not DIPINTO: return None
    def f(P, N, c):
        c = mescola(c, np.ones(len(P)), col, 0.82)
        if SCROST: c = mescola(c, smooth(0.82 - 0.12 * SCROST, 0.9 - 0.1 * SCROST, rumore(P, 16, 5, 77)) * smooth(0.0, 0.6, rumore(P, 3, 3, 76)), COL["consumato"], 0.85)
        if fregi is not None: c = fregi(P, N, c)
        return c
    return f

# ---------------------------------------------------------------- costruttori
def rxz(b):
    """Rotazione nel piano XZ (asse Y) che porta l'angolo a in a + b, con a misurato da +X verso +Z."""
    c, s = math.cos(b), math.sin(b); return np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]])
def rot_z(a): c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
def rot_y(a): c, s = math.cos(a), math.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
ZY = np.array([[1.0, 0, 0], [0, 0, 1], [0, -1, 0]])                           # Z locale -> Y
ZX = np.array([[0.0, 0, 1], [0, 1, 0], [-1, 0, 0]])                           # Z locale -> X

def muovi(bm, M=None, T=(0, 0, 0)):
    """Sposta i vertici del bmesh (rotazione M, poi traslazione T): le parti semplici nascono già al loro posto."""
    M = np.eye(3) if M is None else np.asarray(M, float); T = np.asarray(T, float)
    for v in bm.verts: v.co = Vector(tuple(M @ np.array(v.co) + T))
    bm.normal_update(); return bm

def scatola(x0, x1, y0, y1, z0, z1): return prisma([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1)

def sezioni(cent, lat, su, larghi, alti, tondo=False, n_t=10):
    """Solido lungo la spezzata cent, sezione rettangolare (o ellittica) larga «larghi» verso lat e alta «alti» verso su."""
    bm = bmesh.new(); anelli = []
    for p, l, u, w, h in zip(cent, lat, su, larghi, alti):
        if tondo: pts = [p + l * w / 2 * math.cos(a) + u * h / 2 * math.sin(a) for a in np.linspace(0, 2 * math.pi, n_t, endpoint=False)]
        else: pts = [p + l * w / 2 * a + u * h / 2 * b for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        anelli.append([bm.verts.new(tuple(q)) for q in pts])
    k = len(anelli[0])
    for A, B in zip(anelli, anelli[1:]):
        for i in range(k): bm.faces.new((A[i], A[(i + 1) % k], B[(i + 1) % k], B[i]))
    bm.faces.new(anelli[0][::-1]); bm.faces.new(anelli[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm

def asta(pts, w0, h0, w1=None, h1=None, tondo=False, su=(0, 0, 1), passo=0.05):
    """Trave, stanga o palo lungo i punti pts (mondo), ricampionata ogni «passo»; la sezione va da w0×h0 a w1×h1."""
    P = np.asarray(pts, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    n = max(2, int(s[-1] / passo) + 1); ss = np.linspace(0, s[-1], n)
    C = np.c_[[np.interp(ss, s, P[:, i]) for i in range(3)]].T
    tg = np.gradient(C, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None]
    up = np.asarray(su, float); lat = np.cross(up, tg)
    bad = np.linalg.norm(lat, axis=1) < 1e-6; lat[bad] = np.cross([1.0, 0, 0], tg[bad]) if bad.any() else lat[bad]
    lat /= np.linalg.norm(lat, axis=1)[:, None]; uu = np.cross(tg, lat)
    t = ss / s[-1]; w1 = w0 if w1 is None else w1; h1 = h0 if h1 is None else h1
    return sezioni(C, lat, uu, w0 + (w1 - w0) * t, h0 + (h1 - h0) * t, tondo=tondo)

def asse_di(pts):
    d = np.abs(np.asarray(pts[-1], float) - np.asarray(pts[0], float)); return int(np.argmax(d))

def tondo_y(y0, y1, r0, r1=None, x=0.0, z=0.0, lati=20, anelli=None):
    """Cilindro (o tronco di cono) lungo Y fra y0 e y1."""
    r1 = r0 if r1 is None else r1; k = anelli or max(2, int(abs(y1 - y0) / 0.01) + 1)
    prof = [(float(zz), float(r0 + (r1 - r0) * i / (k - 1))) for i, zz in enumerate(np.linspace(0, y1 - y0, k))]
    return muovi(tornio(prof, lati=lati), ZY, (x, y0, z))

def tubo(pts, r, giri=8):
    """Corda: sezione tonda lungo una spezzata."""
    pts = np.asarray(pts, float); tg = np.gradient(pts, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None]
    up = np.array([0.0, 0.0, 1.0]); bm = bmesh.new(); an = []
    for p, t in zip(pts, tg):
        a = np.cross(t, up if abs(t[2]) < 0.9 else np.array([1.0, 0, 0])); a /= np.linalg.norm(a); b = np.cross(t, a)
        an.append([bm.verts.new(tuple(p + r * (math.cos(f) * a + math.sin(f) * b))) for f in np.linspace(0, 2 * math.pi, giri, endpoint=False)])
    for i in range(len(an) - 1):
        for j in range(giri): bm.faces.new((an[i][j], an[i][(j + 1) % giri], an[i + 1][(j + 1) % giri], an[i + 1][j]))
    bm.faces.new(an[0][::-1]); bm.faces.new(an[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm

def griglia(xs, ys, fz):
    """Foglio a griglia (x, y) con quota fz(X, Y) -> z; normali in su."""
    X, Y = np.meshgrid(xs, ys, indexing="ij"); Z = fz(X, Y); bm = bmesh.new()
    V = [[bm.verts.new((float(X[i, j]), float(Y[i, j]), float(Z[i, j]))) for j in range(len(ys))] for i in range(len(xs))]
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1): bm.faces.new((V[i][j], V[i + 1][j], V[i + 1][j + 1], V[i][j + 1]))
    bm.normal_update(); return bm

def cumulo(cx, cy, z0, lx, ly, h, giri=None, esp=2.6, gonfio=0.0, base=0.98):
    """Mucchio chiuso (fieno, letame, sacco): anelli a superellisse dal fondo piatto alla cima tonda."""
    bm = bmesh.new(); n = giri or int(np.clip(2 * (lx + ly) / 0.03, 24, 200)); an = []
    th = np.linspace(0, 2 * math.pi, n, endpoint=False); ca, sa = np.cos(th), np.sin(th)
    def se(c): return np.sign(c) * np.abs(c) ** (2 / esp)
    livelli = np.linspace(0, 1, 14)
    for t in livelli:
        k = base + (1 - base) * 0 if t == 0 else math.sqrt(max(0.0, 1 - t ** 2)) * (1 + gonfio * math.sin(math.pi * min(1, t * 1.6)))
        if t == 0: k = base
        an.append([bm.verts.new((cx + lx / 2 * k * se(a), cy + ly / 2 * k * se(b), z0 + h * t)) for a, b in zip(ca, sa)])
    top = bm.verts.new((cx, cy, z0 + h))
    for A, B in zip(an, an[1:]):
        for i in range(n): bm.faces.new((A[i], A[(i + 1) % n], B[(i + 1) % n], B[i]))
    bm.faces.new(an[0][::-1])
    for i in range(n): bm.faces.new((an[-1][i], an[-1][(i + 1) % n], top))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm

def legno_(nome, bm, asse, extra=None, vox=VOX, posa=None, smusso=0.003, spig=0.0016, locale=None):
    pezzo(nome, bm, vox, asse, smusso=smusso, spigoli=spig * (0.7 + 0.6 * (CONSUMO or 0)), extra=extra, posa=posa, locale=locale)
    return nome

def ferro(nome, bm, vox=0.002, posa=None, foglio=None, extra=None):
    def _t(P, N, c):
        if RUGG: c = mescola(c, smooth(0.2, 0.8, rumore(P, 25, 3, 5)), FER["ruggine"], 0.6 * RUGG)
        return extra(P, N, c) if extra else c
    pezzo(nome, bm, vox, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=FER["base"], posa=posa, foglio=foglio, extra=_t)
    return nome

def oggetto(nome, bm, colore, vox=0.004, extra=None, posa=None, foglio=None, locale=None, smusso=0.0):
    pezzo(nome, bm, vox, 2, smusso=smusso, spigoli=0.0, materia="oggetto", colore=colore, extra=extra, posa=posa, foglio=foglio, locale=locale)
    return nome

TESSUTI = []         # parti da rivestire col materiale del tessuto (più opaco) dopo il montaggio
def _rivesti():
    for nome in TESSUTI:
        o = bpy.data.objects.get(nome)
        if o is not None and o.data.materials: o.data.materials[0] = legno.mat_t
dopo("montaggio", _rivesti)

# ---------------------------------------------------------------- suolo: quota (solchi, solchi d'aratro, ciottoli)
def quota(X, Y):
    X = np.asarray(X, float); Y = np.asarray(Y, float)
    z = 0.006 * np.sin(X * 1.7 + 0.5) * np.cos(Y * 2.3 + 1.1) + 0.003 * np.sin(X * 5.1 + Y * 3.7)
    if POS == "strada":
        for yr in (-CG / 2, CG / 2):
            z -= 0.032 * smooth(0.13, 0.05, np.abs(Y - yr)) * (1 if not CARRIOLA else 0.4)
    if POS == "campo": z += 0.025 * np.sin(Y * 2 * math.pi / 0.55) * (CAR != "fieno_o_paglia")
    if POS == "mercato":
        u, v = X / 0.11, Y / 0.11; fu, fv = u - np.floor(u) - 0.5, v - np.floor(v + 0.5 * (np.floor(u) % 2)) - 0.5
        z += 0.012 * smooth(0.5, 0.25, np.hypot(fu, fv))
    return z

IMPRONTE = []        # (nome, x0, x1, y0, y1, fz): toppe fitte del suolo dove il carro lo tocca
def impronta(nome, cx, cy, rx, ry, fz=None, *parti):
    """Toppa di suolo a griglia fitta sotto un appoggio (i contatti si misurano da vertice a vertice)."""
    IMPRONTE.append((nome, cx - rx, cx + rx, cy - ry, cy + ry, fz)); unisci(nome, "suolo")
    for p in parti: unisci(p, nome)
    return nome

# ---------------------------------------------------------------- ruote
def ruota(pref, D, xc, yc, s, zc, post=None):
    """Ruota nel piano XZ con l'asse lungo Y, centro (xc, yc, zc), s = +1/-1 verso fuori. Torna i dati dell'impronta."""
    Rw = D / 2; phi = float(RR.uniform(0, 2 * math.pi)); Lh, rh = mozzo_dim(D)
    T = np.array([xc, yc, zc]); post = post or (lambda P: P)
    def posa(M, T2=T): return lambda P, M=M, T2=T2: post(P @ np.asarray(M).T + T2)
    info = {"x": xc, "y": yc, "R": Rw, "zc": zc, "parti": []}
    fr = vernice(PIT_R)
    if RUO != "piene_a_tavole":
        N = R.scelta("raggi_grandi" if D >= 0.9 else "raggi_piccole"); NQ = N // 2
        hf, wf = 0.04 + 0.035 * D, 0.045 + 0.03 * D; Ri, Ro = Rw - hf, Rw; dish = 0.035 * D * s
        tt = 0.008 if RUO == "a_raggi_cerchiate_di_ferro" else 0.0
        if tt: Ri, Ro = Ri - tt, Ro - tt
        # mozzo: botte tornita con le ghiere di ferro alle teste
        prof = [(0, rh * 0.72), (0.02, rh * 0.75), (0.03, rh * 0.82), (Lh * 0.5, rh), (Lh - 0.03, rh * 0.82), (Lh - 0.02, rh * 0.75), (Lh, rh * 0.72)]
        bm = muovi(tornio([(z - Lh / 2, r) for z, r in prof], lati=28), ZY)
        def ghiere(P, N_, c, Lh=Lh):
            c = mescola(c, (np.abs(np.abs(P[:, 1]) - (Lh / 2 - 0.012)) < 0.011).astype(float), FER["base"], 0.9)
            return fr(P, N_, c) if fr else c
        legno_(pref + "mozzo", bm, 1, extra=ghiere, vox=0.004, posa=posa(np.eye(3)))
        # raggi: dal mozzo ai quarti, inclinati verso fuori (campanatura)
        r0, r1 = rh * 0.7, Ri + 0.022; w0, t0 = 0.03 + 0.02 * D, 0.025 + 0.012 * D
        for k in range(N):
            a = phi + 2 * math.pi * k / N
            er = np.array([math.cos(a), 0, math.sin(a)]); et = np.array([-math.sin(a), 0, math.cos(a)])
            p0 = r0 * er; p1 = r1 * er + np.array([0, dish, 0]); d = (p1 - p0) / np.linalg.norm(p1 - p0); n_ = np.cross(d, et)
            Lr = float(np.linalg.norm(p1 - p0)); M = np.c_[d, et, n_]
            bm = asta([(0, 0, 0), (Lr * 0.15, 0, 0), (Lr, 0, 0)], t0, w0 * 1.05, t0 * 0.85, w0 * 0.78, tondo=True, su=(0, 1, 0), passo=0.03)
            nome = legno_(f"{pref}raggio_{k + 1}", bm, 0, extra=fr, vox=0.0032, posa=posa(M, T + p0 @ np.eye(3)), smusso=0.0, spig=0.0008)
            # posa: prima la rotazione locale -> ruota, poi il centro della ruota
            unisci(nome, pref + "mozzo", pref + "quarto_*")
        # quarti: un arco ogni due raggi, giunti fra i raggi; uno può essere rifatto (legno più chiaro)
        QR = R.segno("quarto_rifatto"); qr = int(RR.integers(0, NQ)) if QR else -1
        for j in range(NQ):
            a0 = phi + (4 * j - 1) * math.pi / N; Dl = 2 * math.pi / NQ; dl = 0.0018 / Ro; am = a0 + Dl / 2
            al = np.linspace(-math.pi / 2 - Dl / 2 - dl, -math.pi / 2 + Dl / 2 + dl, max(8, int(Dl * Ro / 0.012)))
            sez = [(Ri, -wf / 2), (Ro, -wf / 2), (Ro, wf / 2), (Ri, wf / 2)]
            bm = bmesh.new(); V = [[bm.verts.new((r * math.cos(t), y, r * math.sin(t))) for r, y in sez] for t in al]
            for A, B in zip(V, V[1:]):
                for i in range(4): bm.faces.new((A[i], B[i], B[(i + 1) % 4], A[(i + 1) % 4]))
            bm.faces.new(V[0]); bm.faces.new(V[-1][::-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            def fq(P, N_, c, j=j):
                if j == qr: c = mescola(c, np.ones(len(P)), COL["chiaro"], 0.45)
                if fr: c = fr(P, N_, c)
                return c
            nome = legno_(f"{pref}quarto_{j + 1}", bm, 0, extra=fq, vox=0.0042, posa=posa(rxz(am + math.pi / 2), T + np.array([0, dish, 0])), smusso=0.0025, spig=0.0012)
            unisci(nome, pref + "quarto_*")
        if QR: difetto(pref + "ruota", "un quarto rifatto di legno più chiaro", R.dati["segni"]["quarto_rifatto"]["motivo"])
        if tt:   # cerchione di ferro con le teste dei chiodi
            lati = int(2 * math.pi * Ro / 0.005); yb_ = wf / 2 + 0.002
            sez = [(Ro - 0.0012, -yb_)] + [(Ro + tt, y) for y in np.linspace(-yb_, yb_, 7)] + [(Ro - 0.0012, yb_)]; ns_ = len(sez)
            bm = bmesh.new(); th = np.linspace(0, 2 * math.pi, lati, endpoint=False)
            V = [[bm.verts.new((r * math.cos(t), y + dish, r * math.sin(t))) for r, y in sez] for t in th]
            for i in range(lati):
                A, B = V[i], V[(i + 1) % lati]
                for q in range(ns_): bm.faces.new((A[q], B[q], B[(q + 1) % ns_], A[(q + 1) % ns_]))
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            def chiodi(P, N_, c, Ro=Ro, dish=dish):
                a = np.arctan2(P[:, 2], P[:, 0]); u = (a * Ro / 0.12) % 1; v = np.abs(P[:, 1] - dish)
                return mescola(c, ((np.abs(u - 0.5) < 0.06) & (v < 0.009) & (np.hypot(P[:, 0], P[:, 2]) > Ro + tt * 0.6)).astype(float), FER["chiaro"], 0.9)
            ferro(pref + "cerchione", bm, posa=posa(np.eye(3)), foglio=0.0003, extra=chiodi)
            unisci(pref + "cerchione", pref + "quarto_*")
            info["battistrada"] = pref + "cerchione"; info["R"] = Ro + tt
        else: info["battistrada"] = pref + "quarto_*"
        info["largo"] = wf + 0.004; info["yt"] = yc + dish
    else:
        # ruota piena: tre o quattro tavole verticali tenute da due traverse, mozzo corto al centro
        NP = R.scelta("tavole_ruota"); tw = 0.045 + 0.03 * D
        cuts = np.linspace(-Rw, Rw, NP + 1); cuts[1:-1] += RR.uniform(-0.04, 0.04, NP - 1) * Rw
        if NP == 3: cuts[1], cuts[2] = -Rw * 0.36 + cuts[1] * 0.1, Rw * 0.36 + cuts[2] * 0.1
        M_tav = rxz(phi) @ np.array([[1.0, 0, 0], [0, 0, -1], [0, 1, 0]])
        for k in range(NP):
            x0, x1 = cuts[k] - (0.0016 if k else 0), cuts[k + 1] + (0.0016 if k < NP - 1 else 0)
            xs = np.linspace(x0, x1, max(4, int((x1 - x0) / 0.012)))
            top = [(x, math.sqrt(max(Rw * Rw - x * x, 1e-6))) for x in xs]; bot = [(x, -z) for x, z in top[::-1]]
            bm = prisma(top + bot, -tw / 2, tw / 2)
            nome = legno_(f"{pref}tavola_{k + 1}", bm, 1, extra=fr, vox=0.0045, posa=posa(M_tav), smusso=0.004, spig=0.0018)
            unisci(nome, pref + "tavola_*")
        hb_ = 0.07 + 0.03 * D
        for k, zz in enumerate((-0.42 * Rw, 0.42 * Rw)):
            ll = math.sqrt(Rw * Rw - zz * zz) - 0.03
            z0_, z1_ = (-tw / 2 - 0.03, -tw / 2 + 0.002) if s > 0 else (tw / 2 - 0.002, tw / 2 + 0.03)   # z locale -> -Y: la traversa sta fuori
            bm = scatola(-ll, ll, zz - hb_ / 2, zz + hb_ / 2, z0_, z1_)
            nome = legno_(f"{pref}traversa_{k + 1}", bm, 0, extra=fr, vox=0.0045, posa=posa(M_tav), smusso=0.004)
            unisci(nome, pref + "tavola_*")
        Lh2, rh2 = tw + 0.13, 0.075 + 0.04 * D
        prof = [(0, rh2 * 0.7), (0.025, rh2 * 0.85), (Lh2 / 2, rh2), (Lh2 - 0.025, rh2 * 0.85), (Lh2, rh2 * 0.7)]
        legno_(pref + "mozzo", muovi(tornio([(z - Lh2 / 2, r) for z, r in prof], lati=24), ZY), 1, extra=fr, vox=0.004, posa=posa(np.eye(3)))
        unisci(pref + "mozzo", pref + "tavola_*")
        info["battistrada"] = pref + "tavola_*"; info["largo"] = tw; info["yt"] = yc; Lh, rh = Lh2, rh2
    info["Lh"] = Lh; info["rh"] = rh; return info

def impronta_ruota(nome, w, sterzo=0.0, post_pt=None):
    """Il suolo si abbassa sotto la ruota: la ruota affonda e la toppa segue il suo cerchio (i contatti tornano)."""
    xw, yw, Rt, zc = w["x"], w["yt"], w["R"], w["zc"]
    if post_pt is not None: xw, yw, _ = post_pt(np.array([xw, yw, zc]))
    ca, sa = math.cos(sterzo), math.sin(sterzo); half = w["largo"] / 2 + 0.002
    def fz(X, Y):
        u = (X - xw) * ca + (Y - yw) * sa; v = -(X - xw) * sa + (Y - yw) * ca
        fondo = zc - Rt + u * u / (2 * Rt) + 0.0004
        return np.where(np.abs(v) < half, np.minimum(quota(X, Y), fondo), quota(X, Y))
    return impronta(nome, xw, yw, 0.17 + 0.05 * Rt, half + 0.06, fz, w["battistrada"])

def zc_ruota(x, y, D): return float(quota(x, y)) + D / 2 - SINK

def assale(pref, xa, zc, Lh, rh, post=None, larghezza=None):
    """Assale: trave quadra fra i mozzi, fuselli tondi che li attraversano, acciarini di ferro in punta."""
    half = (larghezza if larghezza is not None else CG) / 2
    yb = half - Lh / 2 - 0.006; ra = rh * 0.55
    legno_(pref + "assale", scatola(xa - TR / 2, xa + TR / 2, -yb, yb, zc - TR / 2, zc + TR / 2), 1, posa=post, vox=VOX)
    for s, lato in ((1, "sx"), (-1, "dx")):
        y0, y1 = s * (yb - 0.07), s * (half + Lh / 2 + 0.045)
        bm = tondo_y(min(y0, y1), max(y0, y1), ra, x=xa, z=zc, lati=20)
        legno_(f"{pref}fusello_{lato}", bm, 1, posa=post, vox=0.004, smusso=0.0, spig=0.0)
        unisci(f"{pref}fusello_{lato}", pref + "assale", f"{pref}{lato}_mozzo")
        yp = s * (half + Lh / 2 + 0.024)
        ferro(f"{pref}acciarino_{lato}", muovi(tornio([(0, 0.007), (2 * ra + 0.03, 0.006)], lati=10), np.eye(3), (xa, yp, zc - ra - 0.015)), posa=post)
        unisci(f"{pref}acciarino_{lato}", f"{pref}fusello_{lato}")

def fondi(bms):
    """Più solidi in un solo bmesh (pioli di una rastrelliera): la rifusione li tiene come gusci separati della stessa parte."""
    out = bmesh.new()
    for b in bms:
        me = bpy.data.meshes.new("_t"); b.to_mesh(me); b.free(); out.from_mesh(me); bpy.data.meshes.remove(me)
    return out

EXT = [0.0, 0.0, 0.0]          # xmin, xmax, ymax di ciò che va sul suolo
def estendi(x0, x1, y):
    EXT[0] = min(EXT[0], x0); EXT[1] = max(EXT[1], x1); EXT[2] = max(EXT[2], abs(y))

def puntello(nome, x, y, ztop, sotto):
    """Puntello forcuto: il palo che regge stanghe o timone quando l'animale è staccato."""
    zg = float(quota(x, y)) - 0.006; xb = x - 0.08
    bm = asta([(xb, y, zg), (x, y, ztop + 0.006)], 0.04, 0.04, 0.032, 0.032, tondo=True, passo=0.04)
    legno_(nome, bm, 2, vox=0.004, smusso=0.0)
    for k, dy in enumerate((-0.035, 0.035)):
        legno_(f"{nome}_forca_{k + 1}", asta([(x, y + dy * 0.3, ztop - 0.06), (x + 0.01, y + dy, ztop + 0.04)], 0.022, 0.022, 0.016, 0.016, tondo=True, passo=0.02), 2, vox=0.0035, smusso=0.0)
        unisci(f"{nome}_forca_{k + 1}", nome)
    unisci(nome, sotto); impronta("impronta_" + nome, xb, y, 0.08, 0.08, None, nome)

def giogo(nome, xc, zc_trave, GL, a_terra, legato=None):
    """Giogo doppio: trave lungo Y con due archetti a U (uno per bue); a terra poggia sugli archetti."""
    hb, wb = 0.11, 0.1
    bm = asta([(xc, -GL / 2, zc_trave), (xc, -GL * 0.25, zc_trave + 0.03), (xc, 0, zc_trave + 0.012), (xc, GL * 0.25, zc_trave + 0.03), (xc, GL / 2, zc_trave)],
              hb, wb, passo=0.03)
    def cuoio(P, N, c): return mescola(c, (np.abs(P[:, 1]) < 0.06).astype(float), TIN["cuoio_scuro"], 0.85) if legato else c
    legno_(nome, bm, 1, extra=cuoio, vox=0.0045)
    if legato: unisci(nome, legato)
    for k, yc in enumerate((-GL * 0.28, GL * 0.28)):
        zt_, zb_ = zc_trave + 0.06, zc_trave - 0.12
        u = [(xc, yc - 0.13, zt_), (xc, yc - 0.13, zb_)] + [(xc, yc - 0.13 * math.cos(t), zb_ - 0.26 * math.sin(t)) for t in np.linspace(0.12, math.pi - 0.12, 18)] + [(xc, yc + 0.13, zb_), (xc, yc + 0.13, zt_)]
        U = np.array(u); s_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(U, axis=0), axis=1))]; ss = np.linspace(0, s_[-1], int(s_[-1] / 0.012))
        U = np.c_[[np.interp(ss, s_, U[:, i]) for i in range(3)]].T
        nm = oggetto(f"{nome}_archetto_{k + 1}", tubo(U, 0.016, 10), COL["base"] * 0.85, vox=0.0035)
        unisci(nm, nome)
        if a_terra: impronta(f"impronta_{nome}_{k + 1}", xc, yc, 0.08, 0.06, None, nm)
    estendi(xc - 0.3, xc + 0.3, GL / 2 + 0.2)

def stanghe(pref, p0s, p1s, w0=0.08, h0=0.09, w1=0.05, h1=0.06, su_punta=0.0, post=None, a_terra=False, unite=()):
    """Due stanghe dalle basi p0s alle punte p1s (sx, dx), con l'anello di ferro in punta per le tirelle."""
    nomi = []
    for (p0, p1, lato) in zip(p0s, p1s, ("sx", "dx")):
        p0 = np.array(p0, float); p1 = np.array(p1, float); mid = p0 + (p1 - p0) * 0.75 + np.array([0, 0, su_punta * 0.4])
        bm = asta([p0, p0 + (p1 - p0) * 0.35, mid, p1 + np.array([0, 0, su_punta])], w0, h0, w1, h1, passo=0.04)
        n = legno_(f"{pref}stanga_{lato}", bm, 0, extra=vernice(PIT_C), posa=post, vox=VOX); nomi.append(n)
        for u in unite: unisci(n, u)
        pa = p1 + np.array([0, 0, su_punta]) + (p0 - p1) / np.linalg.norm(p0 - p1) * 0.18
        th = np.linspace(0, 2 * math.pi, 24); ring = [(pa[0] + 0.03 * math.cos(t), pa[1], pa[2] + h1 / 2 + 0.02 + 0.03 * math.sin(t)) for t in th]
        nr = ferro(f"{pref}anello_{lato}", tubo(np.array(ring), 0.006, 8), posa=post); unisci(nr, n)
    return nomi

def sterzo_pt(p):
    p = np.asarray(p, float); piv = np.array([XFA, 0.0, 0.0]); q = p.copy(); q[:2] = (rot_z(STZ) @ (p - piv))[:2] + piv[:2]; return q
def sterzo_P(P):
    piv = np.array([XFA, 0.0, 0.0]); Q = P.copy(); Q[:, :2] = ((P - piv) @ rot_z(STZ).T)[:, :2] + piv[:2]; return Q

# ---------------------------------------------------------------- telaio e ruote per famiglia
ANIMALE = {"asino_o_mulo": "l'asino o il mulo", "cavallo": "il cavallo", "buoi_a_giogo": "la coppia di buoi"}.get(TRA)
XFA = 0.0
if DUE or Q4:
    XB, XE = -L / 2, L / 2
    def ruote_asse(pref, xa, D, post=None):
        zcs = [zc_ruota(xa, s * CG / 2, D) for s in (1, -1)]; zc = float(np.mean(zcs)); W_ = []
        for s, lato in ((1, "sx"), (-1, "dx")):
            w = ruota(f"{pref}{lato}_", D, xa, s * CG / 2, s, zc, post=post); W_.append(w)
        assale(pref, xa, zc, W_[0]["Lh"], W_[0]["rh"], post=post)
        return zc, W_
    if DUE:
        XA = -0.05 * L; ZC, WR = ruote_asse("", XA, DR); WF = []
    else:
        XA = -L / 2 + 0.42 * DR; XFA = L / 2 - 0.42 * DA
        ZC, WR = ruote_asse("p_", XA, DR)
        post_f = sterzo_P if AVA == "sì" else None
        ZCF, WF = ruote_asse("a_", XFA, DA, post=post_f)
    HC = 0.05; ZF = ZC + TR / 2 + HC - 0.002; ZP = ZF + BH + TV
    for s, lato in ((1, "sx"), (-1, "dx")):
        y0, y1 = sorted((s * (WB / 2 - BW), s * WB / 2))
        legno_(f"longherone_{lato}", scatola(XB, XE, y0, y1, ZF, ZF + BH), 0, extra=vernice(PIT_C))
        pa = "" if DUE else "p_"
        legno_(f"cuscino_{lato}", scatola(XA - 0.09, XA + 0.09, y0, y1, ZC + TR / 2 - 0.003, ZF + 0.003), 0, extra=vernice(PIT_C))
        unisci(f"cuscino_{lato}", pa + "assale", f"longherone_{lato}")
        if Q4 and AVA == "no":
            legno_(f"cuscino_a_{lato}", scatola(XFA - 0.09, XFA + 0.09, y0, y1, ZCF + TR / 2 - 0.003, ZF + 0.003), 0, extra=vernice(PIT_C))
            unisci(f"cuscino_a_{lato}", "a_assale", f"longherone_{lato}")
    if Q4 and AVA == "sì":
        ybf = CG / 2 - WF[0]["Lh"] / 2 - 0.06; zr = ZCF + TR / 2 + 0.06
        legno_("a_ralla", scatola(XFA - 0.075, XFA + 0.075, -ybf, ybf, ZCF + TR / 2 - 0.003, zr), 1, extra=vernice(PIT_C), posa=sterzo_P)
        legno_("a_traversa", scatola(XFA - 0.08, XFA + 0.08, -WB / 2, WB / 2, zr - 0.003, ZF + 0.003), 1, extra=vernice(PIT_C))
        ferro("a_perno", muovi(tornio([(0, 0.016), (ZF + BH * 0.6 - (ZCF - TR / 2 - 0.02), 0.016), (ZF + BH * 0.6 - (ZCF - TR / 2 - 0.02) + 0.012, 0.03), (ZF + BH * 0.6 - (ZCF - TR / 2 - 0.02) + 0.022, 0.0)], lati=14), np.eye(3), (XFA, 0, ZCF - TR / 2 - 0.02)))
        unisci("a_ralla", "a_assale"); unisci("a_traversa", "a_ralla", "longherone_*"); unisci("a_perno", "a_traversa")
        difetto("avantreno", f"avantreno girato di {math.degrees(STZ):+.0f}° sul perno", "avantreno sterzante della scheda delle variabili")
    # pianale: tavole di traverso sui longheroni
    n_t = max(4, int(round(L / 0.21))); xs = np.linspace(XB, XE, n_t + 1)
    for k in range(n_t):
        g = 0.004 if k else 0.0
        legno_(f"pianale_{k + 1}", scatola(xs[k] + g, xs[k + 1], -WB / 2, WB / 2, ZF + BH - 0.002, ZP), 1, extra=vernice(PIT_C), vox=VOX)
        unisci(f"pianale_{k + 1}", "longherone_sx", "longherone_dx")
    for i, w in enumerate(WR + WF):
        pre = ("" if DUE else ("p_" if i < 2 else "a_")) + ("sx" if i % 2 == 0 else "dx")
        impronta_ruota(f"impronta_{pre}", w, STZ if (i >= 2 and AVA == "sì") else 0.0, sterzo_pt if (i >= 2 and AVA == "sì") else None)
    estendi(XB - DR / 2, XE + DR / 2, CG / 2 + 0.2)
    # ---------------------------------------------------------------- traino
    if DUE:
        if TRA in ("asino_o_mulo", "cavallo"):
            LS = R.misura("stanghe_lunghe") * (0.85 if TRA == "asino_o_mulo" else 1.0); zs = ZF + BH / 2; yt = 0.3 if TRA == "asino_o_mulo" else 0.34
            stanghe("", [(XE - 0.35, s * (WB / 2 - BW / 2), zs) for s in (1, -1)], [(XE + LS, s * yt, zs) for s in (1, -1)], w0=BW * 0.8, h0=BH * 0.75, su_punta=0.07,
                    unite=())
            unisci("stanga_sx", "longherone_sx"); unisci("stanga_dx", "longherone_dx")
            xc = XE + 0.5 * LS; yc = (WB / 2 - BW / 2) + (yt - (WB / 2 - BW / 2)) * (xc - XE + 0.35) / (LS + 0.35)
            legno_("traversa_stanghe", asta([(xc, -yc - 0.03, zs), (xc, yc + 0.03, zs)], 0.06, 0.06, passo=0.04), 1, extra=vernice(PIT_C))
            unisci("traversa_stanghe", "stanga_sx", "stanga_dx")
            puntello("puntello", xc + 0.02, 0.0, zs - 0.03, "traversa_stanghe")
            estendi(XB, XE + LS + 0.3, 0.6)
            difetto("traino", f"{ANIMALE} non c'è (è una creatura): stanghe posate sul puntello", "traino della scheda (coerenza traino_e_stanghe)")
        elif TRA == "buoi_a_giogo":
            LT = R.misura("timone_lungo"); hp, wp = 0.12, 0.1; zt = ZF + BH + 0.002
            legno_("timone", asta([(XB + 0.15, 0, zt - hp / 2), (XE, 0, zt - hp / 2), (XE + LT, 0, zt - hp / 2 + 0.03)], wp, hp, 0.07, 0.08, passo=0.04), 0, extra=vernice(PIT_C))
            unisci("timone", "pianale_*")
            GL = R.misura("giogo_largo"); xg = XE + LT - 0.07
            giogo("giogo", xg, zt - hp / 2 + 0.03 + 0.04 + 0.039, GL, False, legato="timone")
            puntello("puntello", XE + LT - 0.45, 0.0, zt - hp / 2 + 0.03 * (LT - 0.45) / LT - 0.04, "timone")
            estendi(XB, XE + LT + 0.3, GL / 2 + 0.2)
            difetto("traino", "i buoi non ci sono (sono creature): timone sul puntello col giogo legato in punta", "traino della scheda (coerenza traino_e_stanghe)")
        else:   # a mano: stanghe corte con la traversa di tiro, gambe di riposo davanti
            LS = R.misura("stanghe_a_mano"); zs = ZF + BH / 2; ys = WB / 2 - BW / 2
            stanghe("", [(XE - 0.3, s * ys, zs) for s in (1, -1)], [(XE + LS, s * (ys - 0.04), zs + 0.06) for s in (1, -1)], w0=BW * 0.75, h0=BH * 0.7, w1=0.045, h1=0.05)
            unisci("stanga_sx", "longherone_sx"); unisci("stanga_dx", "longherone_dx")
            legno_("maniglia", asta([(XE + LS - 0.08, -ys - 0.02, zs + 0.06), (XE + LS - 0.08, ys + 0.02, zs + 0.06)], 0.045, 0.045, tondo=True, passo=0.03), 1)
            unisci("maniglia", "stanga_sx", "stanga_dx")
            for s, lato in ((1, "sx"), (-1, "dx")):
                xg, yg = XE - 0.12, s * (WB / 2 - BW / 2); zg = float(quota(xg, yg)) - 0.006
                legno_(f"gamba_riposo_{lato}", scatola(xg - 0.035, xg + 0.035, yg - 0.035, yg + 0.035, zg, ZF + 0.004), 2)
                unisci(f"gamba_riposo_{lato}", f"longherone_{lato}"); impronta(f"impronta_gamba_{lato}", xg, yg, 0.07, 0.07, None, f"gamba_riposo_{lato}")
            estendi(XB, XE + LS + 0.3, 0.6)
            difetto("traino", "si tira a mano: stanghe corte con la traversa, gambe di riposo davanti", "traino della scheda delle variabili")
    else:
        post = sterzo_P if AVA == "sì" else None
        ya = CG / 2 - WF[0]["Lh"] / 2 - 0.1
        if TRA in ("asino_o_mulo", "cavallo"):
            LS = R.misura("stanghe_lunghe"); yt = 0.34
            def punta(sg):
                p = np.array([XFA + LS, sg * yt, 0.0]); q = sterzo_pt(p) if post else p
                return float(quota(q[0], q[1])) + 0.025, q
            ZE = {sg: punta(sg) for sg in (1, -1)}
            stanghe("a_", [(XFA - 0.05, s * min(ya, 0.42), ZCF) for s in (1, -1)], [(XFA + LS, s * yt, ZE[s][0]) for s in (1, -1)], post=post)
            unisci("a_stanga_sx", "a_assale"); unisci("a_stanga_dx", "a_assale")
            for lato, s in (("sx", 1), ("dx", -1)):
                q = ZE[s][1]; impronta(f"impronta_stanga_{lato}", q[0] - 0.05 * math.cos(STZ), q[1] - 0.05 * math.sin(STZ), 0.12, 0.1, None, f"a_stanga_{lato}")
            estendi(XB, XFA + LS + 0.4, 0.8)
            difetto("traino", f"{ANIMALE} non c'è (è una creatura): stanghe imperniate sull'avantreno, punte a terra", "traino della scheda (coerenza traino_e_stanghe)")
        else:
            LT = R.misura("timone_lungo"); GL = R.misura("giogo_largo"); zg_t = float(quota(XFA + LT, 0)) + 0.396 - 0.005
            pt = np.array([XFA + LT, 0, zg_t + 0.104]); pg = sterzo_pt(pt) if post else pt
            legno_("a_timone", asta([(XFA - 0.06, 0, ZCF), (XFA + LT * 0.5, 0, (ZCF + pt[2]) / 2 + 0.02), (XFA + LT + 0.06, 0, pt[2] + 0.002)], 0.1, 0.11, 0.07, 0.08, passo=0.04), 0, extra=vernice(PIT_C), posa=post)
            unisci("a_timone", "a_assale")
            giogo("giogo", pg[0], zg_t, GL, True)
            unisci("a_timone", "giogo")
            estendi(XB, pg[0] + 0.4, GL / 2 + 0.3)
            difetto("traino", "i buoi non ci sono (sono creature): timone imperniato sull'avantreno, in punta sul giogo posato a terra", "traino della scheda (coerenza traino_e_stanghe)")
    BOX = (XB + TV + 0.02, XE - TV - 0.02, WB / 2 - TV - 0.02, ZP)        # spazio del carico: x0, x1, mezza larghezza, fondo
    POSA_C = None
if SLITTA:
    XB, XE = -L / 2, L / 2 - 0.32; HR, WR_ = 0.09, 0.07; yr = WB / 2 - 0.04
    zr = min(float(quota(x, s * yr)) for x in np.linspace(-L / 2, L / 2, 12) for s in (1, -1)) - 0.004
    for s, lato in ((1, "sx"), (-1, "dx")):
        pts = [(-L / 2, s * yr, zr + HR / 2), (L / 2 - 0.42, s * yr, zr + HR / 2)]
        pts += [(L / 2 - 0.42 + 0.3 * math.sin(t), s * yr, zr + HR / 2 + 0.3 * (1 - math.cos(t))) for t in np.linspace(0.15, math.pi * 0.62, 7)]
        legno_(f"pattino_{lato}", asta(pts, HR, WR_, passo=0.03, su=(0, 1, 0)), 0, vox=VOX)
        xr0, xr1 = -L / 2, L / 2 - 0.45
        def fz_p(X, Y, s=s): return np.where(np.abs(Y - s * yr) < WR_ / 2 + 0.004, np.minimum(quota(X, Y), zr + 0.0004), quota(X, Y))
        impronta(f"impronta_pattino_{lato}", (xr0 + xr1) / 2, s * yr, (xr1 - xr0) / 2, WR_ / 2 + 0.05, fz_p, f"pattino_{lato}")
    ZF = zr + HR + 0.2; ZP = ZF + BH + TV
    xs_s = np.linspace(XB + 0.1, XE - 0.15, 3 if L < 2 else 4)
    for s, lato in ((1, "sx"), (-1, "dx")):
        y0, y1 = sorted((s * (WB / 2 - BW), s * WB / 2))
        legno_(f"longherone_{lato}", scatola(XB, XE, y0, y1, ZF, ZF + BH), 0)
        for k, x in enumerate(xs_s):
            nm = legno_(f"ritto_{lato}_{k + 1}", scatola(x - 0.03, x + 0.03, s * yr - 0.03, s * yr + 0.03, zr + HR - 0.004, ZF + 0.004), 2)
            unisci(nm, f"pattino_{lato}", f"longherone_{lato}")
    for k, x in enumerate(xs_s[[0, -1]]):
        nm = legno_(f"traversa_pattini_{k + 1}", scatola(x - 0.03 - 0.035, x - 0.03 + 0.001, -yr - 0.03, yr + 0.03, zr + HR + 0.05, zr + HR + 0.11), 1)
        unisci(nm, "ritto_sx_*", "ritto_dx_*")
    xt, zt = L / 2 - 0.42 + 0.3 * math.sin(math.pi * 0.62), zr + HR / 2 + 0.3 * (1 - math.cos(math.pi * 0.62))
    legno_("traversa_davanti", asta([(xt - 0.02, -yr - 0.05, zt), (xt - 0.02, yr + 0.05, zt)], 0.07, 0.07, tondo=True, passo=0.03), 1)
    unisci("traversa_davanti", "pattino_sx", "pattino_dx")
    n_t = max(4, int(round((XE - XB) / 0.21))); xs = np.linspace(XB, XE, n_t + 1)
    for k in range(n_t):
        g = 0.004 if k else 0.0
        legno_(f"pianale_{k + 1}", scatola(xs[k] + g, xs[k + 1], -WB / 2, WB / 2, ZF + BH - 0.002, ZP), 1)
        unisci(f"pianale_{k + 1}", "longherone_sx", "longherone_dx")
    if TRA in ("asino_o_mulo", "cavallo"):
        LS = R.misura("stanghe_lunghe"); ze = float(quota(xt + LS, 0)) + 0.025
        stanghe("", [(xt - 0.03, s * (yr - 0.02), zt) for s in (1, -1)], [(xt + LS, s * 0.33, ze) for s in (1, -1)], w0=0.07, h0=0.08)
        unisci("stanga_sx", "traversa_davanti"); unisci("stanga_dx", "traversa_davanti")
        for lato, s in (("sx", 1), ("dx", -1)): impronta(f"impronta_stanga_{lato}", xt + LS - 0.05, s * 0.33, 0.12, 0.1, None, f"stanga_{lato}")
        estendi(XB, xt + LS + 0.4, 0.7)
        difetto("traino", f"{ANIMALE} non c'è (è una creatura): stanghe legate alla traversa, punte a terra", "traino della scheda (coerenza traino_e_stanghe)")
    elif TRA == "buoi_a_giogo":
        LT = R.misura("timone_lungo") * 0.85; GL = R.misura("giogo_largo"); zg_t = float(quota(xt + LT, 0)) + 0.396 - 0.005
        legno_("timone", asta([(xt - 0.05, 0, zt), (xt + LT * 0.5, 0, (zt + zg_t + 0.104) / 2 + 0.02), (xt + LT + 0.06, 0, zg_t + 0.106)], 0.09, 0.1, 0.07, 0.08, passo=0.04), 0)
        unisci("timone", "traversa_davanti"); giogo("giogo", xt + LT, zg_t, GL, True); unisci("timone", "giogo")
        estendi(XB, xt + LT + 0.4, GL / 2 + 0.3)
        difetto("traino", "i buoi non ci sono (sono creature): timone legato alla traversa, in punta sul giogo posato a terra", "traino della scheda (coerenza traino_e_stanghe)")
    else:
        zg = float(quota(xt + 1.2, 0)) + 0.012
        pts = [(xt - 0.02, 0, zt - 0.03)] + [(xt + 0.05 + 0.5 * t, 0.04 * math.sin(t * 5), zt - 0.03 - (zt - zg) * math.sin(min(1, t) * math.pi / 2)) for t in np.linspace(0.05, 1, 10)]
        pts += [(xt + 0.55 + 0.25 * k, 0.06 * math.sin(k * 1.7), zg) for k in range(1, 5)]
        U = np.array(pts); s_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(U, axis=0), axis=1))]; ss = np.linspace(0, s_[-1], int(s_[-1] / 0.01))
        U = np.c_[[np.interp(ss, s_, U[:, i]) for i in range(3)]].T
        oggetto("fune_traino", tubo(U, 0.011, 8), TIN["corda"], vox=0.003, extra=lambda P, N, c: mescola(c, smooth(0.2, 0.7, np.sin((P[:, 0] + P[:, 2]) * 260)), COL["sporco"], 0.35))
        unisci("fune_traino", "traversa_davanti"); impronta("impronta_fune", xt + 1.05, 0.0, 0.42, 0.12, None, "fune_traino")
        estendi(XB, xt + 1.7, 0.6)
        difetto("traino", "si tira a mano con la fune legata alla traversa davanti", "traino della scheda delle variabili")
    estendi(-L / 2 - 0.3, L / 2, WB / 2 + 0.3)
    BOX = (XB + TV + 0.02, XE - TV - 0.02, WB / 2 - TV - 0.02, ZP); POSA_C = None

if CARRIOLA:
    LC = L; Dw = DR; Rw = Dw / 2; XW = LC / 2 + Rw * 0.55; ZCW = zc_ruota(XW, 0.0, Dw)
    WC = ruota("c_", Dw, XW, 0.0, 1, ZCW); impronta_ruota("impronta_ruota", WC)
    LHc = WC["Lh"]; ybc = LHc / 2 + 0.04; xh = -LC / 2 - 0.5; zh = float(quota(xh, 0)) + 0.56; yh = 0.27
    TH = math.atan2(zh - ZCW, XW - xh)
    def zbt(x): return ZCW + (zh - ZCW) * (XW - x) / (XW - xh) + 0.03
    for s, lato in ((1, "sx"), (-1, "dx")):
        legno_(f"stanga_{lato}", asta([(XW + 0.04, s * ybc, ZCW), (xh + 0.16, s * (ybc + (yh - ybc) * (XW - xh - 0.16) / (XW - xh)), zh - 0.16 * math.sin(TH)), (xh, s * yh, zh)],
                                     0.05, 0.06, 0.036, 0.036, passo=0.03), 0)
        xg = -LC / 2 + 0.06; yg = s * (ybc + (yh - ybc) * (XW - xg) / (XW - xh)); zg = float(quota(xg, yg)) - 0.006
        legno_(f"gamba_{lato}", scatola(xg - 0.022, xg + 0.022, yg - 0.022, yg + 0.022, zg, zbt(xg) - 0.03 + 0.004), 2, vox=0.004)
        unisci(f"gamba_{lato}", f"stanga_{lato}"); impronta(f"impronta_gamba_{lato}", xg, yg, 0.06, 0.06, None, f"gamba_{lato}")
    legno_("c_perno", tondo_y(-ybc - 0.05, ybc + 0.05, 0.016, x=XW, z=ZCW, lati=16), 1, vox=0.003, smusso=0.0)
    unisci("c_perno", "c_mozzo", "stanga_sx", "stanga_dx")
    M_T = rot_y(TH); T_T = np.array([0.0, 0.0, zbt(0.0) + TV - 0.002])
    def POSA_T(P): return P @ M_T.T + T_T
    ZF, ZP = -TV, 0.0; WB_ = WB
    legno_("pianale_1", scatola(-LC / 2, LC / 2, -WB / 2, WB / 2, -TV, 0.0), 0, posa=POSA_T, vox=0.0045)
    unisci("pianale_1", "stanga_sx", "stanga_dx")
    estendi(xh - 0.3, XW + Rw + 0.2, 0.5)
    difetto("traino", "si spinge a mano: ruota davanti, gambe e stanghe dietro", "traino della scheda delle variabili")
    BOX = (-LC / 2 + 0.03, LC / 2 - 0.03, WB / 2 - 0.03, 0.0); POSA_C = POSA_T

# ---------------------------------------------------------------- sponde
def filetto(z0, z1, col):
    """Filetto chiaro (o d'oro) lungo il bordo alto di una tavola dipinta."""
    def f(P, N, c): return mescola(c, ((P[:, 2] > z1 - 0.026) & (P[:, 2] < z1 - 0.014)).astype(float), col, 0.9)
    return f

def sponde(x0, x1, hw, zp, zf, posa=None, stanti=True, scala=1.0):
    """Sponde uguali sui due lati (coerenza sponde_uguali). Torna la quota del loro bordo."""
    NST = R.scelta("cerchi_telo") if COPT == "telo_su_cerchi" else max(3, int(round((x1 - x0) / 0.6)) + 1)
    XS = np.linspace(x0 + 0.06, x1 - 0.06, NST); STANTI.extend(XS)
    if SPO == "tavole":
        SH = R.misura("sponda_alta") * scala; n = R.scelta("tavole_sponda"); gap = 0.012; hb = (SH - (n - 1) * gap) / n
        rotta = R.segno("tavola_rotta") if NST >= 3 and not CARRIOLA else None
        if rotta: lr, jr = int(RR.integers(0, 2)), int(RR.integers(0, NST - 1))
        col_f = TIN["oro"] if ORO else PIT_R
        for s, lato in ((1, "sx"), (-1, "dx")):
            y0, y1 = sorted((s * (hw - TV), s * hw))
            for k in range(n):
                za, zb = zp + k * (hb + gap) - (0.006 if k == 0 else 0), zp + k * (hb + gap) + hb
                pezzi_x = [(x0, x1)]
                if rotta and k == n - 1 and lr == (0 if s > 0 else 1):
                    xa, xb = XS[jr] + 0.05, XS[jr + 1] - 0.05; m_ = (xa + xb) / 2; g_ = (xb - xa) * 0.3
                    pezzi_x = [(x0, m_ - g_), (m_ + g_, x1)]
                for q, (xa_, xb_) in enumerate(pezzi_x):
                    nm = legno_(f"sponda_{lato}_{k + 1}" + (f"_{q + 1}" if len(pezzi_x) > 1 else ""), scatola(xa_, xb_, y0, y1, za, zb), 0,
                                extra=vernice(PIT_C, fregi=filetto(za, zb, col_f)), posa=posa)
                    if stanti: unisci(nm, f"stante_{lato}_*")
                    if k == 0: unisci(nm, "pianale_*")
            for tag, (xa_, xb_) in (("davanti", (x1 - TV, x1)), ("dietro", (x0, x0 + TV))):
                for k in range(n):
                    za, zb = zp + k * (hb + gap) - (0.006 if k == 0 else 0), zp + k * (hb + gap) + hb
                    if s > 0:
                        nm = legno_(f"testata_{tag}_{k + 1}", scatola(xa_, xb_, -hw, hw, za, zb), 1, extra=vernice(PIT_C, fregi=filetto(za, zb, col_f)), posa=posa)
                        unisci(nm, f"sponda_sx_{k + 1}*", f"sponda_dx_{k + 1}*")
                        if k == 0: unisci(nm, "pianale_*")
            if stanti:
                for j, x in enumerate(XS):
                    ya, yb = sorted((s * (hw - 0.002), s * (hw + 0.05)))
                    nm = legno_(f"stante_{lato}_{j + 1}", scatola(x - 0.03, x + 0.03, ya, yb, zf - 0.03, zp + SH + 0.03), 2,
                                extra=vernice(PIT_C, fregi=lambda P, N, c: mescola(c, (np.abs(P[:, 2] - (zp + SH * 0.5)) < 0.02).astype(float), FER["base"], 0.85)), posa=posa)
                    unisci(nm, f"longherone_{lato}", f"sponda_{lato}_*")
        if rotta: difetto("sponda", "una tavola alta della sponda spaccata, ne manca un pezzo", R.dati["segni"]["tavola_rotta"]["motivo"])
        return zp + SH
    if SPO == "graticcio_di_vimini":
        GH = R.misura("graticcio_alto") * scala; sp = 0.3; p_ = 0.026; a_ = 0.011
        def treccia(P, N, c):
            righe = np.abs(np.cos(math.pi * (P[:, 2] - zp) / p_)); c = mescola(c, smooth(0.35, 0.05, righe), VER["scuro"], 0.8)
            return mescola(c, smooth(0.4, 0.9, rumore(P * [1, 1, 6], 30, 3, 9)), VER["legatura"], 0.35)
        lati_g = []
        for s, lato in ((1, "sx"), (-1, "dx")):
            yy = s * (hw - 0.025); nx = int(round((x1 - x0 - 0.05) / sp)); xr = np.linspace(x0 + 0.025, x1 - 0.025, nx + 1)
            lati_g.append(("asse_x", lato, yy, xr))
        for tag, xx in (("davanti", x1 - 0.025), ("dietro", x0 + 0.025)):
            ny = max(2, int(round((2 * hw - 0.05) / sp))); yr_ = np.linspace(-hw + 0.025, hw - 0.025, ny + 1)
            lati_g.append(("asse_y", tag, xx, yr_))
        for tipo, tag, c0, rr in lati_g:
            for j, r_ in enumerate(rr):
                if tipo == "asse_y" and j in (0, len(rr) - 1): continue          # gli angoli li fanno i ritti dei fianchi
                x, y = (r_, c0) if tipo == "asse_x" else (c0, r_)
                nm = legno_(f"vimine_ritto_{tag}_{j + 1}", asta([(x, y, zf + 0.01), (x, y, zp + GH + 0.03)], 0.036, 0.036, 0.03, 0.03, tondo=True, passo=0.04), 2, vox=0.0035, posa=posa, smusso=0.0)
                unisci(nm, "pianale_*")
            u0, u1 = rr[0], rr[-1]; us = np.arange(u0, u1 + 1e-6, 0.006); zs_ = np.arange(zp - 0.009, zp + GH - 0.008, 0.006)
            spa = (rr[1] - rr[0])
            if tipo == "asse_x": bm = griglia(us, zs_, lambda U, Z, c0=c0, u0=u0, spa=spa: c0 + a_ * np.sin(math.pi * (U - u0) / spa) * np.cos(math.pi * (Z - zp) / p_))
            else: bm = griglia(us, zs_, lambda U, Z, c0=c0, u0=u0, spa=spa: c0 + a_ * np.sin(math.pi * (U - u0) / spa) * np.cos(math.pi * (Z - zp) / p_))
            # griglia dà (u, z, valore): si rimette in (x, y, z)
            for v in bm.verts:
                u, zz, val = v.co
                v.co = Vector((u, val, zz)) if tipo == "asse_x" else Vector((val, u, zz))
            bm.normal_update()
            nm = pezzo(f"graticcio_{tag}", bm, 0.004, 0, smusso=0.0, spigoli=0.0, materia="oggetto", colore=VER["corteccia"], foglio=0.012, extra=treccia, posa=posa).name
            unisci(nm, f"vimine_ritto_{tag}_*", "pianale_*")
        difetto("sponde", "graticcio di verghe intrecciate fra ritti tondi", "sponde della scheda delle variabili")
        return zp + GH
    if SPO == "rastrelliere_a_pioli":
        RH = R.misura("rastrelliera_alta"); ap = math.radians(R.misura("rastrelliera_apertura")); dy = RH * math.tan(ap)
        for s, lato in ((1, "sx"), (-1, "dx")):
            yl, yu = s * (hw - 0.035), s * (hw - 0.035 + dy)
            legno_(f"rastrello_basso_{lato}", asta([(x0 - 0.25, yl, zp + 0.03), (x1 + 0.25, yl, zp + 0.03)], 0.06, 0.065, passo=0.05), 0, posa=posa, extra=vernice(PIT_C))
            unisci(f"rastrello_basso_{lato}", "pianale_*")
            legno_(f"rastrello_alto_{lato}", asta([(x0 - 0.38, yu, zp + RH + 0.06), (x0 + 0.3, yu, zp + RH), (x1 - 0.3, yu, zp + RH), (x1 + 0.38, yu, zp + RH + 0.06)], 0.055, 0.06, passo=0.05), 0, posa=posa, extra=vernice(PIT_C))
            px = np.arange(x0 - 0.2, x1 + 0.21, 0.17); bms = []
            for x in px:
                zt_ = zp + RH + (0.06 * smooth(x0 + 0.3, x0 - 0.38, x) + 0.06 * smooth(x1 - 0.3, x1 + 0.38, x))
                bms.append(asta([(x, yl, zp + 0.01), (x, yu, zt_ + 0.012)], 0.03, 0.03, tondo=True, passo=0.03))
            pezzo(f"pioli_{lato}", fondi(bms), 0.0035, 2, smusso=0.0, spigoli=0.0008, posa=posa)
            unisci(f"pioli_{lato}", f"rastrello_basso_{lato}", f"rastrello_alto_{lato}")
            for k, x in enumerate(np.linspace(x0 + 0.25, x1 - 0.25, 3)):
                legno_(f"puntone_{lato}_{k + 1}", asta([(x + 0.085, s * (hw + 0.014), zf + 0.02), (x + 0.085, yu - s * 0.005, zp + RH - 0.015)], 0.04, 0.045, passo=0.04), 2, posa=posa, vox=0.004)
                unisci(f"puntone_{lato}_{k + 1}", f"longherone_{lato}", f"rastrello_alto_{lato}")
        for tag, x in (("davanti", x1 - 0.03), ("dietro", x0 + 0.03)):
            lean = 0.12 if tag == "davanti" else -0.12
            for s, lato in ((1, "sx"), (-1, "dx")):
                legno_(f"scala_{tag}_{lato}", asta([(x, s * hw * 0.62, zf + 0.02), (x + lean, s * hw * 0.7, zp + RH + 0.25)], 0.05, 0.05, tondo=True, passo=0.04), 2, posa=posa, vox=0.004)
                unisci(f"scala_{tag}_{lato}", "pianale_*")
            bms = []
            for zq in np.linspace(zp + 0.25, zp + RH + 0.15, 3):
                t = (zq - zf - 0.02) / (zp + RH + 0.25 - zf - 0.02); xq = x + lean * t; yq = hw * (0.62 + 0.08 * t)
                bms.append(asta([(xq, -yq - 0.02, zq), (xq, yq + 0.02, zq)], 0.032, 0.032, tondo=True, passo=0.03))
            pezzo(f"scala_{tag}_pioli", fondi(bms), 0.0035, 1, smusso=0.0, spigoli=0.0008, posa=posa)
            unisci(f"scala_{tag}_pioli", f"scala_{tag}_sx", f"scala_{tag}_dx")
        difetto("sponde", f"scale a pioli aperte di {math.degrees(ap):.0f}° verso fuori, con le scale davanti e dietro", "sponde della scheda delle variabili")
        return zp + RH
    for s, lato in ((1, "sx"), (-1, "dx")):
        y0, y1 = sorted((s * (hw - 0.04), s * hw))
        legno_(f"listello_{lato}", scatola(x0, x1, y0, y1, zp - 0.002, zp + 0.05), 0, posa=posa, extra=vernice(PIT_C)); unisci(f"listello_{lato}", "pianale_*")
    difetto("sponde", "pianale senza sponde, solo un listello sul bordo", "sponde della scheda delle variabili")
    return zp + 0.05

STANTI = []
if CARRIOLA: ZTOP = sponde(-LC / 2, LC / 2, WB / 2, 0.0, -TV, posa=POSA_T, stanti=False, scala=0.6)
else: ZTOP = sponde(XB, XE, WB / 2, ZP, ZF)

# ---------------------------------------------------------------- coperture
if COPT == "telo_su_cerchi":
    hw = WB / 2; HT = R.misura("telo_alto"); A = hw + 0.059; zc0 = ZTOP + 0.02; XS = list(STANTI)
    for k, x in enumerate(XS):
        pts = [(x, -A, ZTOP - 0.15), (x, -A, zc0)] + [(x, -A * math.cos(t), zc0 + HT * math.sin(t)) for t in np.linspace(0.06, math.pi - 0.06, 26)] + [(x, A, zc0), (x, A, ZTOP - 0.15)]
        nm = oggetto(f"cerchio_{k + 1}", asta(pts, 0.022, 0.035, su=(1, 0, 0), passo=0.02), COL["base"] * 0.9, vox=0.0035,
                     extra=lambda P, N, c: mescola(c, smooth(0.3, 0.9, rumore(P * [4, 1, 1], 20, 3, 4)), COL["vena"], 0.4))
        unisci(nm, f"stante_sx_{k + 1}", f"stante_dx_{k + 1}")
    x0t, x1t = XB - 0.12, XE + 0.12; us = np.arange(x0t, x1t + 1e-6, 0.012)
    def scosta(u):
        if u <= XS[0]: return -0.035 * ((XS[0] - u) / 0.12 + 0.0) ** 2 * (u < XS[0])
        if u >= XS[-1]: return -0.035 * ((u - XS[-1]) / 0.12) ** 2
        j = int(np.searchsorted(XS, u)) - 1; t = (u - XS[j]) / (XS[j + 1] - XS[j]); return -0.026 * math.sin(math.pi * t) ** 2
    prof = [("lato", -1, z) for z in np.arange(ZTOP - 0.17, zc0, 0.012)] + [("arco", t, None) for t in np.linspace(0, math.pi, int((math.pi * (A + HT) / 2) / 0.012))] + [("lato", 1, z) for z in np.arange(zc0, ZTOP - 0.17, -0.012)]
    prof = prof[::-1]
    bm = bmesh.new(); V = []
    for u in us:
        so = scosta(u); off = 0.0125 + so; riga = []
        for tipo, a, z in prof:
            if tipo == "lato": p = (u, a * (A + off), z + min(0.0, so) * 0.5)
            else:
                ct, st = math.cos(a), math.sin(a); nn = np.array([ct / A, st / HT]); nn /= np.linalg.norm(nn)
                p = (u, A * ct + nn[0] * off, zc0 + HT * st + nn[1] * off)
            riga.append(bm.verts.new(p))
        V.append(riga)
    for i in range(len(V) - 1):
        for j in range(len(V[0]) - 1): bm.faces.new((V[i][j], V[i][j + 1], V[i + 1][j + 1], V[i + 1][j]))
    bm.normal_update()
    f0 = V[len(V) // 2][len(prof) // 2].link_faces[0]
    if f0.normal.z < 0:
        for f in bm.faces: f.normal_flip()
    TOPPA_T = R.segno("tavola_rotta")
    def tela(P, N, c):
        c = mescola(c, smooth(0.2, 0.9, rumore(P, 7, 4, 31)), TIN["tela_scura"], 0.14)
        c = mescola(c, (np.abs(((P[:, 0] - x0t) / 0.72) % 1 - 0.5) > 0.49).astype(float), TIN["tela_scura"], 0.7)          # cuciture dei teli
        lacci = np.min([np.abs(P[:, 0] - x) for x in XS], axis=0) < 0.012
        c = mescola(c, (lacci & (P[:, 2] < ZTOP)).astype(float), TIN["corda"], 0.9)
        if FANGO: c = mescola(c, smooth(ZTOP - 0.05, ZTOP - 0.17, P[:, 2]) * smooth(0.0, 0.8, rumore(P, 9, 3, 2)), TIN["fango"], 0.6 * FANGO)
        if TOPPA_T: c = mescola(c, ((np.abs(P[:, 0] - (XE - 0.6)) < 0.18) & (P[:, 2] > zc0 + HT * 0.4) & (P[:, 1] < 0)).astype(float), TIN["sacco"], 0.8)
        return c
    nm = oggetto("telo", bm, TIN["tela_carro"], foglio=0.0035, extra=tela); TESSUTI.append(nm); unisci(nm, "cerchio_*")
    difetto("copertura", f"telo su {len(XS)} cerchi di legno, cucito a teli, legato ai ritti", "copertura della scheda delle variabili")
    if TOPPA_T: difetto("telo", "una toppa di sacco cucita sul telo", "usura del telo")

if COPT == "cassa_chiusa_dipinta":
    hw = WB / 2; HC2 = R.misura("cassa_alta"); cx0, cx1 = XB + 0.04, XE - 0.62; tw_ = 0.045; zb_ = ZP + HC2
    npan = max(2, int(round((cx1 - cx0) / 0.55))); pw = (cx1 - cx0) / npan
    col_c = TIN["oro"] if ORO else PIT_R
    def pannelli(u, z, lun):
        n_ = max(1, int(round(lun / 0.55))); w_ = lun / n_; fu = (u % w_) / w_
        inq = (np.minimum(fu, 1 - fu) * w_ > 0.06) & (z > ZP + 0.1) & (z < zb_ - 0.1)
        fin = inq & (z > ZP + HC2 * 0.45) & (np.abs(fu - 0.5) * w_ < w_ / 2 - 0.11) & ((z < zb_ - 0.2) | (np.hypot((fu - 0.5) * w_, z - (zb_ - 0.2)) < w_ / 2 - 0.11))
        return inq, fin
    def faccia(asse_u, u0, lun, segno, asse_n):
        def loc(P, N):
            u = P[:, asse_u] - u0; inq, fin = pannelli(u, P[:, 2], lun); fuori = N[:, asse_n] * segno > 0.6
            return P - N * ((0.007 * inq + 0.013 * fin) * fuori)[:, None]
        def ext(P, N, c):
            u = P[:, asse_u] - u0; inq, fin = pannelli(u, P[:, 2], lun)
            c = mescola(c, np.ones(len(P)), PIT_C, 0.85)
            c = mescola(c, (~inq).astype(float) * (P[:, 2] < zb_ + 0.01), col_c, 0.85)
            c = mescola(c, fin.astype(float), lin((0.06, 0.05, 0.05)), 0.95)
            if ORO:
                w_ = lun / max(1, int(round(lun / 0.55))); fu = (u % w_) - w_ / 2
                ros = inq & ~fin & (np.hypot(fu, P[:, 2] - (ZP + HC2 * 0.27)) < 0.05)
                c = mescola(c, ros.astype(float), TIN["oro"], 0.95)
            if SCROST: c = mescola(c, smooth(0.82 - 0.12 * SCROST, 0.9 - 0.1 * SCROST, rumore(P, 16, 5, 78)) * smooth(0.0, 0.6, rumore(P, 3, 3, 79)), COL["consumato"], 0.8)
            return c
        return loc, ext
    for s, lato in ((1, "sx"), (-1, "dx")):
        y0, y1 = sorted((s * (hw - tw_), s * hw)); loc, ext = faccia(0, cx0, cx1 - cx0, s, 1)
        legno_(f"cassa_{lato}", scatola(cx0, cx1, y0, y1, ZP - 0.002, zb_), 0, extra=ext, locale=loc, vox=0.0045)
        unisci(f"cassa_{lato}", "pianale_*")
    for tag, (xa_, xb_), sg in (("davanti", (cx1 - tw_, cx1), 1), ("dietro", (cx0, cx0 + tw_), -1)):
        loc, ext = faccia(1, -hw, 2 * hw, sg, 0)
        legno_(f"cassa_{tag}", scatola(xa_, xb_, -hw + 0.001, hw - 0.001, ZP - 0.002, zb_), 1, extra=ext, locale=loc, vox=0.0045)
        unisci(f"cassa_{tag}", "pianale_*", "cassa_sx", "cassa_dx")
    Yr = hw + 0.07; rise = 0.3; ys = np.linspace(-Yr, Yr, 48)
    poly = [(float(y), float(zb_ - 0.003 + rise * max(0.0, 1 - (y / Yr) ** 2) ** 0.8)) for y in ys] + [(Yr, zb_ - 0.028), (-Yr, zb_ - 0.028)]
    bm = muovi(prisma(poly[::-1], cx0 - 0.08, cx1 + 0.08), np.array([[0.0, 0, 1], [1, 0, 0], [0, 1, 0]]))
    def tetto(P, N, c):
        c = mescola(c, np.ones(len(P)), PIT_R if not ORO else PIT_C, 0.85)
        c = mescola(c, (np.abs(((P[:, 0] - cx0) / 0.32) % 1 - 0.5) > 0.46).astype(float), TIN["oro"] if ORO else COL["sporco"], 0.8)
        return c
    legno_("tetto", bm, 0, extra=tetto, vox=0.0055); unisci("tetto", "cassa_sx", "cassa_dx")
    if ORO:
        for k, (x, y) in enumerate([(cx0 - 0.04, 0), (cx1 + 0.04, 0)]):
            zt_ = zb_ - 0.003 + rise
            oggetto(f"pomolo_{k + 1}", muovi(tornio([(0, 0.02), (0.03, 0.03), (0.06, 0.018), (0.1, 0.04), (0.15, 0.025), (0.19, 0.0)], lati=16), np.eye(3), (x, y, zt_ - 0.04)), TIN["oro"], vox=0.0025)
            unisci(f"pomolo_{k + 1}", "tetto")
        bms = [muovi(tornio([(0, 0.012), (0.03, 0.022), (0.06, 0.01), (0.085, 0.0)], lati=12), np.eye(3), (x, 0, zb_ - 0.003 + rise - 0.015)) for x in np.arange(cx0 + 0.15, cx1 - 0.1, 0.22)]
        pezzo("cresta", fondi(bms), 0.0025, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["oro"]); unisci("cresta", "tetto")
        difetto("finitura", "pannelli dorati con rosette, cresta e pomoli d'oro sul tetto", "finitura della scheda delle variabili")
    xs_b = cx1 + 0.1; legno_("sedile", scatola(xs_b, xs_b + 0.3, -hw * 0.85, hw * 0.85, ZP + 0.38, ZP + 0.415), 1, extra=vernice(PIT_C))
    for s, lato in ((1, "sx"), (-1, "dx")):
        legno_(f"sedile_fianco_{lato}", scatola(xs_b + 0.01, xs_b + 0.29, s * hw * 0.8 - 0.015, s * hw * 0.8 + 0.015, ZP - 0.002, ZP + 0.382), 0, extra=vernice(PIT_C))
        unisci(f"sedile_fianco_{lato}", "pianale_*", "sedile")
    legno_("pedana", scatola(XE - 0.06, XE - 0.03, -hw * 0.9, hw * 0.9, ZP - 0.002, ZP + 0.14), 1, extra=vernice(PIT_C)); unisci("pedana", "pianale_*")
    difetto("copertura", f"cassa chiusa dipinta a {npan} pannelli per lato con finestre ad arco, tetto a volta, sedile del cocchiere davanti", "copertura della scheda delle variabili")

# ---------------------------------------------------------------- carico
x0c, x1c, hwc, z0c = BOX; LCb = x1c - x0c; PC = POSA_C
def fieno_col(base, scuro, verde):
    def f(P, N, c):
        fil = rumore(P * [1, 1, 0.25], 40, 4, 12); c = mescola(c, smooth(0.2, 0.8, fil), scuro, 0.4)
        c = mescola(c, smooth(0.5, 0.95, rumore(P * [0.3, 1, 1], 30, 4, 13)), verde, 0.35)
        return mescola(c, smooth(0.6, 1.0, rumore(P, 60, 3, 14)), base, 0.5)
    return f
def forcone(nome, x, y, ztop, rebbi_ferro, lungo=1.3):
    """Forcone piantato nel mucchio: manico che esce inclinato, rebbi nascosti dentro."""
    a = float(RR.uniform(0.6, 0.95)); b = float(RR.uniform(0, 2 * math.pi)); d = np.array([math.sin(a) * math.cos(b), math.sin(a) * math.sin(b), math.cos(a)])
    p0 = np.array([x, y, ztop - 0.25]); p1 = p0 + d * lungo
    legno_(nome, asta([p0, p1], 0.032, 0.032, 0.028, 0.028, tondo=True, passo=0.04), 2, vox=0.0035, posa=PC, smusso=0.0)
    return nome

if CAR in ("fieno_o_paglia", "letame"):
    hay = CAR == "fieno_o_paglia"
    if hay: hh = (ZTOP - z0c) + R.misura("fieno_sopra") * (0.35 if CARRIOLA else 1.0)
    else: hh = min(R.misura("letame_alto") + 0.08, (ZTOP - z0c) + 0.12)
    gon = 0.14 if (hay and SPO in ("rastrelliere_a_pioli", "graticcio_di_vimini")) else 0.06
    bm = cumulo((x0c + x1c) / 2, 0.0, z0c - 0.004, LCb + 0.01, 2 * hwc + 0.01, hh, esp=3.2 if hay else 2.4, gonfio=gon if hay else 0.0, base=0.99)
    if hay and SPO == "rastrelliere_a_pioli":   # il fieno riempie le scale aperte: si allarga con l'altezza
        RHt = ZTOP - z0c; dyx = RHt * math.tan(math.radians(R.misura("rastrelliera_apertura")))
        for v in bm.verts:
            t = np.clip((v.co.z - z0c) / max(RHt, 1e-6), 0, 1.1); v.co.y *= 1 + dyx / max(hwc, 0.1) * t * 0.92
            if v.co.z > z0c + 0.1: v.co.x = np.clip(v.co.x * (1 + 0.12 * t), x0c - 0.18, x1c + 0.18)
    if SPO in ("tavole", "graticcio_di_vimini") or CARRIOLA:
        for v in bm.verts:
            if v.co.z < ZTOP - 0.02:
                v.co.y = float(np.clip(v.co.y, -hwc, hwc)); v.co.x = float(np.clip(v.co.x, x0c, x1c))
    amp = 0.03 if hay else 0.02
    def ciuffi(P, N): return P + N * (amp * 0.7 * rumore(P, 4, 4, 21) + 0.005 * rumore(P * [1, 1, 0.4], 45, 6, 22))[:, None] * (P[:, 2] > z0c + 0.02)[:, None]
    if hay: ext = fieno_col(TIN["fieno_secco"], TIN["fieno"], TIN["fieno_verde"])
    else: ext = lambda P, N, c: mescola(mescola(c, smooth(0.3, 0.9, rumore(P, 14, 4, 23)), TIN["letame_umido"], 0.6), smooth(0.65, 0.95, rumore(P * [1, 1, 0.3], 45, 3, 24)), TIN["paglia_scura"], 0.6)
    pezzo("carico_" + ("fieno" if hay else "letame"), bm, 0.009, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["fieno"] if hay else TIN["letame"], locale=ciuffi, extra=ext, posa=PC)
    nm = "carico_" + ("fieno" if hay else "letame"); unisci(nm, "pianale_*")
    fk = forcone("forcone", x0c + LCb * 0.3, hwc * 0.2, z0c + hh * (0.8 if hay else 0.6), not hay, 1.25 if not CARRIOLA else 0.9); unisci(fk, nm)
    if hay and not CARRIOLA and SPO == "rastrelliere_a_pioli":
        zp_ = z0c + hh - 0.03
        legno_("pertica", asta([(x0c - 0.35, 0, zp_ - 0.04), (x0c + LCb / 2, 0, zp_ + 0.01), (x1c + 0.35, 0, zp_ - 0.04)], 0.08, 0.08, 0.06, 0.06, tondo=True, passo=0.05), 0, vox=0.0045)
        unisci("pertica", nm)
        for tag, xe, xp in (("davanti", XE + 0.004, x1c + 0.3), ("dietro", XB - 0.004, x0c - 0.3)):
            pts = np.array([(xp, 0, zp_ - 0.05)] + [(xp + (xe - xp) * t, 0.0, zp_ - 0.05 + (ZP - TV / 2 - zp_ + 0.05) * t) for t in np.linspace(0.1, 1, 20)])
            oggetto(f"fune_{tag}", tubo(pts, 0.011, 8), TIN["corda"], vox=0.003); unisci(f"fune_{tag}", "pertica", "pianale_*")
        difetto("carico", "fieno colmo tenuto giù dalla pertica legata davanti e dietro", "canonico (pertica da fieno)")
    difetto("carico", ("fieno" if hay else "letame") + f" alto {hh:.2f} m sul pianale, col forcone piantato", "carico della scheda delle variabili")

elif CAR == "sacchi":
    n = R.scelta("sacchi"); n = min(n, 2) if CARRIOLA else n
    lungo_x = CARRIOLA or (2 * hwc < 0.6)
    ls = min(0.7, (LCb if lungo_x else 2 * hwc) - 0.04); ds = min(0.4, ls * 0.6)
    if not lungo_x: nx, ny = max(1, int(LCb / (ds + 0.03))), max(1, int(2 * hwc / (ls + 0.02)))
    else: nx, ny = max(1, int(LCb / (ls + 0.03))), max(1, int(2 * hwc / (ds + 0.03)))
    celle = [(i, j, 0) for i in range(nx) for j in range(ny)]
    celle += [(i + 0.5, j, 1) for i in range(nx - 1) for j in range(ny)] if nx > 1 else [(0, j + 0.5, 1) for j in range(ny - 1)]
    pos = []
    for (i, j, lay) in celle[:n]:
        x = x0c + (i + 0.5) * LCb / nx; y = -hwc + (j + 0.5) * 2 * hwc / ny
        if not lungo_x: y += float(RR.uniform(-0.03, 0.03))
        pos.append((x, y, lay))
    FAR = RR.random() < 0.5
    for i, (x, y, lay) in enumerate(pos):
        prof = [(0, 0.0), (0.004, 0.05), (0.03, 0.16), (0.12, 0.2), (ls * 0.62, 0.2), (ls * 0.78, 0.15), (ls * 0.86, 0.06), (ls * 0.9, 0.035), (ls * 0.95, 0.05), (ls, 0.0)]
        prof = [(z, r * ds / 0.4) for z, r in prof]; bm = tornio(prof, lati=24)
        M = (ZX if lungo_x else ZY) @ rot_z(float(RR.uniform(-0.2, 0.2))) if False else (ZX if lungo_x else ZY)
        zb = z0c - 0.004 + lay * ds * 0.36; zc_ = zb + ds * 0.31
        for v in bm.verts:
            q = M @ np.array(v.co); q[2] = max(q[2] * 0.62, -ds * 0.31); q += np.array([x - (ls / 2 if lungo_x else 0), y - (0 if lungo_x else ls / 2), zc_]); v.co = Vector(tuple(q))
        bm.normal_update()
        lega = lambda P, N, c, x=x, y=y: mescola(c, (np.abs((P[:, 0] - x if lungo_x else P[:, 1] - y) - ls * (0.4 if lungo_x else 0.4)) < 0.012).astype(float), TIN["corda"], 0.9)
        ext = lambda P, N, c, lega=lega: mescola(lega(P, N, c), smooth(0.3, 0.9, rumore(P, 8, 3, 61)), TIN["farina"] if FAR else TIN["polvere"], 0.4 if FAR else 0.25)
        nm = oggetto(f"carico_sacco_{i + 1}", bm, TIN["sacco"], vox=0.0045, extra=ext, posa=PC, locale=lambda P, N: P + N * (0.006 * rumore(P, 12, 3, 62))[:, None])
        unisci(nm, "pianale_*" if lay == 0 else "carico_sacco_*")
    difetto("carico", f"{len(pos)} sacchi" + (" di farina" if FAR else "") + ", legati in cima", "carico della scheda delle variabili")

elif CAR == "botti":
    n = R.scelta("botti"); coric = Q4
    Hb = (0.45 if CARRIOLA else float(RR.uniform(0.55, 0.78))); Db = Hb * 0.64
    if coric: n = min(n, max(1, int(LCb / (Hb + 0.08))))
    else: n = min(n, max(1, int(LCb / (Db + 0.05))))
    for i in range(n):
        prof = [(0, Db * 0.39), (0.012, Db * 0.41), (0.025, Db * 0.43)] + [(Hb * t, Db / 2 * (1 - 0.14 * (2 * t - 1) ** 2)) for t in np.linspace(0.08, 0.92, 9)] + [(Hb - 0.025, Db * 0.43), (Hb - 0.012, Db * 0.41), (Hb, Db * 0.39), (Hb, Db * 0.36), (Hb - 0.02, Db * 0.355), (Hb - 0.02, 0.0)]
        bm = tornio(prof, lati=40)
        if coric:
            x = x0c + (i + 0.5) * LCb / n; M = ZX; T = np.array([x - Hb / 2, 0.0, z0c - 0.003 + Db / 2 * 0.86])
        else:
            x = x0c + (i + 0.5) * LCb / n; M = np.eye(3); T = np.array([x, float(RR.uniform(-0.05, 0.05)) * (not CARRIOLA), z0c - 0.003])
        muovi(bm, M, T)
        ax = 0 if coric else 2; t0 = T[ax]
        def cerchi(P, N, c, ax=ax, t0=t0):
            z = P[:, ax] - t0; band = np.zeros(len(P))
            for zz in (0.06, 0.16, Hb - 0.16, Hb - 0.06): band = np.maximum(band, (np.abs(z - zz) < 0.022).astype(float))
            c = mescola(c, band, FER["base"], 0.9)
            ang = np.arctan2(P[:, 2] - (T[2] if coric else 0) if coric else P[:, 1] - T[1], P[:, 1] - T[1] if coric else P[:, 0] - T[0])
            return mescola(c, (np.abs(((ang + math.pi) / (2 * math.pi) * 20) % 1 - 0.5) > 0.46).astype(float), COL["sporco"], 0.6)
        def rilievo(P, N, ax=ax, t0=t0):
            z = P[:, ax] - t0; band = np.zeros(len(P))
            for zz in (0.06, 0.16, Hb - 0.16, Hb - 0.06): band = np.maximum(band, smooth(0.024, 0.016, np.abs(z - zz)))
            lato = np.abs(N[:, ax]) < 0.5
            return P + N * (0.003 * band * lato)[:, None]
        nm = legno_(f"carico_botte_{i + 1}", bm, ax, extra=cerchi, locale=rilievo, vox=0.0045, posa=PC); unisci(nm, "pianale_*")
        if coric:
            for k, s in enumerate((1, -1)):
                for j, xx in enumerate((x - Hb * 0.3, x + Hb * 0.3)):
                    yy = s * (Db / 2 * 0.62); hz = 0.07
                    zn = legno_(f"zeppa_{i + 1}_{k + 1}{j + 1}", prisma([(xx - 0.04, yy), (xx + 0.04, yy), (xx + 0.04, yy + s * 0.1), (xx - 0.04, yy + s * 0.1)], z0c - 0.002, z0c + hz), 0, vox=0.004, posa=PC)
                    unisci(zn, "pianale_*", f"carico_botte_{i + 1}")
    difetto("carico", f"{n} botti " + ("coricate fermate con le zeppe" if coric else "in piedi"), "carico della scheda delle variabili")

elif CAR == "legna":
    across = not CARRIOLA; Ll = (2 * hwc + float(RR.uniform(0.0, 0.25))) if across else LCb - 0.02
    span = LCb if across else 2 * hwc; rows = []; zt = z0c - 0.004; base_r = float(RR.uniform(0.055, 0.085)); row = 0
    while True:
        nr = int(span / (2 * base_r)) - row
        if nr < 1 or zt + 2 * base_r > ZTOP + 0.18 or row > 4: break
        rows.append((row, nr, zt)); zt += base_r * math.sqrt(3) - 0.006; row += 1
    CENTRI = []
    for row, nr, zr_ in rows:
        bms = []
        for j in range(nr):
            r = base_r * float(RR.uniform(0.85, 1.12)); u = (j + 0.5 + 0.5 * row) * 2 * base_r - span / 2 + (0 if across else 0)
            prof = [(0, r * 0.92), (0.01, r)] + [(Ll * t, r * (1 + 0.05 * math.sin(t * 9 + j))) for t in np.linspace(0.1, 0.9, 5)] + [(Ll - 0.01, r), (Ll, r * 0.92)]
            bm = tornio(prof, lati=18)
            if across: cx, cz = (x0c + x1c) / 2 + u, zr_ + r; muovi(bm, ZY, (cx, -Ll / 2, cz)); CENTRI.append((cx, cz))
            else: cy, cz = u, zr_ + r; muovi(bm, ZX, (x0c + 0.01, cy, cz)); CENTRI.append((cy, cz))
            bms.append(bm)
        C_ = np.array(CENTRI)
        def legna_col(P, N, c, C_=C_):
            a1 = 1 if across else 0; au = 0 if across else 1
            d = np.hypot(P[:, au][:, None] - C_[:, 0][None, :], P[:, 2][:, None] - C_[:, 1][None, :]).min(1)
            testa = np.abs(N[:, a1]) > 0.75
            c = mescola(c, testa.astype(float), TIN["legno_tagliato"], 0.95)
            c = mescola(c, (testa & (np.sin(d * 2 * math.pi / 0.007) > 0.6)).astype(float), TIN["corteccia"], 0.25)
            return mescola(c, (~testa) * smooth(0.3, 0.9, rumore(P * ([1, 0.1, 1] if across else [0.1, 1, 1]), 30, 3, 71)), lin((0.18, 0.15, 0.12)), 0.5)
        def scorza(P, N): return P + N * (0.004 * np.sin((P[:, 0] + P[:, 2]) * 160) * 0.5 + 0.003 * rumore(P, 25, 3, 72))[:, None]
        nm = oggetto(f"carico_legna_{row + 1}", fondi(bms), TIN["corteccia"], vox=0.0045, extra=legna_col, locale=scorza, posa=PC)
        unisci(nm, "pianale_*" if row == 0 else f"carico_legna_{row}")
    difetto("carico", f"legna da ardere a {len(rows)} file " + ("di traverso" if across else "per lungo"), "carico della scheda delle variabili")

elif CAR == "persone_o_masserizie":
    xb_ = x0c + 0.03; cw = min(0.62, LCb * 0.35); cd = min(0.42, 2 * hwc - 0.06); chh = 0.38
    legno_("carico_cassa", scatola(xb_, xb_ + cw, -cd / 2, cd / 2, z0c - 0.003, z0c + chh), 0, vox=0.0045)
    legno_("carico_cassa_coperchio", scatola(xb_ - 0.012, xb_ + cw + 0.012, -cd / 2 - 0.012, cd / 2 + 0.012, z0c + chh - 0.002, z0c + chh + 0.03), 0, vox=0.0045)
    unisci("carico_cassa", "pianale_*"); unisci("carico_cassa_coperchio", "carico_cassa")
    xs_m = xb_ + cw + 0.06
    for k in range(2):
        lx, ly, hh_ = float(RR.uniform(0.34, 0.45)), float(RR.uniform(0.28, 0.38)), float(RR.uniform(0.22, 0.32))
        yk = (-1) ** k * (hwc - ly / 2 - 0.02) * 0.6
        bm = cumulo(xs_m + lx / 2, yk, z0c - 0.004, lx, ly, hh_, esp=2.2, gonfio=0.1)
        col_f = [TIN["sacco"], lin((0.55, 0.32, 0.25)), lin((0.35, 0.4, 0.5))][int(RR.integers(0, 3))]
        nm = oggetto(f"carico_fagotto_{k + 1}", bm, col_f, vox=0.004, locale=lambda P, N: P + N * (0.012 * rumore(P, 9, 4, 81))[:, None],
                     extra=lambda P, N, c: mescola(c, (np.abs(P[:, 0] - (xs_m + lx / 2)) < 0.012).astype(float), TIN["corda"], 0.9))
        TESSUTI.append(nm); unisci(nm, "pianale_*"); xs_m += lx * 0.6
    xr_ = min(x1c - 0.2, xs_m + 0.3); rr_ = 0.12
    bm = muovi(tornio([(0, rr_ * 0.96)] + [(t, rr_ * (1 + 0.03 * math.sin(t * 30))) for t in np.linspace(0.02, 2 * hwc - 0.06, 6)] + [(2 * hwc - 0.04, rr_ * 0.96)], lati=24), ZY, (xr_, -hwc + 0.02, z0c + rr_ - 0.004))
    nm = oggetto("carico_pagliericcio", bm, TIN["traliccio_riga"], vox=0.004, extra=lambda P, N, c: mescola(c, (np.abs((np.arctan2(P[:, 2] - z0c - rr_, P[:, 0] - xr_) * 3) % 1 - 0.5) > 0.47).astype(float), TIN["paglia_scura"], 0.6))
    TESSUTI.append(nm); unisci(nm, "pianale_*")
    xc_ = (xb_ + cw / 2); rc = 0.16
    bm = muovi(tornio([(0, rc * 0.8), (0.04, rc * 0.92), (0.24, rc), (0.26, rc * 1.02)], lati=28), np.eye(3), (xc_, 0.0, z0c + chh + 0.016))
    nm = oggetto("carico_cesta", bm, VER["corteccia"], vox=0.0045, extra=lambda P, N, c: mescola(c, (np.sin(P[:, 2] * 400) * np.sin(np.arctan2(P[:, 1], P[:, 0] - xc_) * 24) > 0.2).astype(float), VER["scuro"], 0.6))
    unisci(nm, "carico_cassa_coperchio")
    difetto("carico", "masserizie: una cassa con la cesta sopra, due fagotti, il pagliericcio arrotolato (le persone sono creature, non si fanno qui)", "carico della scheda delle variabili")
else:
    difetto("carico", "vuoto: sul pianale restano paglia e terra", "carico della scheda delle variabili")

# ---------------------------------------------------------------- posizione: suolo, toppe fitte e oggetti attorno
TINTE_SUOLO = {"strada": TER_C, "rimessa": TER_B, "aia_o_cortile": TER_B, "campo": TER_B, "mercato": TER_C}[POS]
def colore_suolo(P, N, c):
    X, Y = P[:, 0], P[:, 1]
    c = mescola(c, smooth(0.2, 0.9, rumore(P, 2.5, 4, 3)), TINTE_SUOLO[2], 0.5); c = mescola(c, smooth(0.3, 1.0, rumore(P, 9, 3, 4)), TINTE_SUOLO[1], 0.4)
    if POS == "strada":
        solco = np.zeros(len(P))
        for yr in (-CG / 2, CG / 2): solco = np.maximum(solco, smooth(0.13, 0.04, np.abs(Y - yr)))
        c = mescola(c, solco, TIN["fango"], 0.6)
        c = mescola(c, smooth(0.32, 0.18, np.abs(Y)) * smooth(-0.2, 0.6, rumore(P, 6, 3, 5)), TIN["erba"], 0.7)
        c = mescola(c, smooth(CG / 2 + 0.35, CG / 2 + 0.6, np.abs(Y)), TIN["erba"], 0.75)
        c = mescola(c, (solco > 0.7) * smooth(0.55, 0.8, rumore(P * [0.4, 1, 1], 2, 3, 6)), TIN["pozzanghera"], 0.85)
    elif POS == "campo":
        if CAR == "fieno_o_paglia":
            c = mescola(c, np.ones(len(P)), TIN["stoppia"], 0.75); c = mescola(c, smooth(0.2, 0.8, np.sin(Y * 2 * math.pi / 0.55) * 0.5 + 0.5), TIN["fieno"], 0.4)
            c = mescola(c, smooth(0.5, 0.95, rumore(P, 40, 3, 7)), TIN["erba_secca"], 0.5)
        else:
            c = mescola(c, smooth(0.3, 0.9, np.sin(Y * 2 * math.pi / 0.55) * 0.5 + 0.5), TIN["fango"], 0.5)
    elif POS == "mercato":
        u, v = X / 0.11, Y / 0.11; fu, fv = u - np.floor(u) - 0.5, v - np.floor(v + 0.5 * (np.floor(u) % 2)) - 0.5
        cell = np.sin(np.floor(u) * 12.9898 + np.floor(v + 0.5 * (np.floor(u) % 2)) * 78.233) * 43758.5453 % 1
        c = mescola(c, np.ones(len(P)), TIN["ciottolo"], 0.85); c = mescola(c, cell, TIN["ciottolo_scuro"], 0.6)
        c = mescola(c, smooth(0.36, 0.5, np.hypot(fu, fv)), TIN["fango"], 0.85)
    elif POS in ("aia_o_cortile", "rimessa"):
        c = mescola(c, smooth(0.78, 0.95, rumore(P * [1, 1, 0], 26, 6, 8)), TIN["paglia"], 0.45)
        c = mescola(c, smooth(0.8, 0.97, rumore(P, 40, 3, 9)), TIN["paglia_scura"], 0.35)
    return c

def sasso(nome, c, r, seme):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=r); rr = np.random.default_rng(seme); sq = rr.uniform(0.7, 1.3, 3) * [1, 1, 0.6]
    for v in bm.verts: v.co = Vector(tuple(np.array(v.co) * sq + c))
    col = PIE_[int(rr.integers(0, len(PIE_)))] * 0.7 + lin((0.3, 0.3, 0.29)) * 0.3
    oggetto(nome, bm, col, vox=0.004, locale=lambda P, N, s=seme: P + N * (0.25 * r * np.round(rumore(P, 6 / r * 0.1, 2, s) * 3) / 3)[:, None])
    impronta("impronta_" + nome, c[0], c[1], r * 1.4, r * 1.4, None, nome)

PROPS = []
xm, xM, yM = EXT[0] - 0.6, EXT[1] + 0.6, EXT[2] + 0.6
if POS == "aia_o_cortile":
    xk, yk = xm + 0.45, -yM + 0.5; zk = float(quota(xk, yk)) - 0.006; rk = 0.2
    bm = muovi(tornio([(0, rk * 1.05)] + [(t, rk * (1 + 0.04 * math.sin(t * 40))) for t in np.linspace(0.05, 0.38, 6)] + [(0.42, rk * 0.98), (0.42, 0.0)], lati=28), np.eye(3), (xk, yk, zk))
    oggetto("ceppo", bm, TIN["corteccia"], vox=0.004, extra=lambda P, N, c: mescola(c, (N[:, 2] > 0.8).astype(float), TIN["legno_tagliato"], 0.9))
    impronta("impronta_ceppo", xk, yk, 0.26, 0.26, None, "ceppo")
    for k in range(2): sasso(f"sasso_{k + 1}", np.array([xM - 0.4 - 0.5 * k, yM - 0.5, float(quota(xM - 0.4 - 0.5 * k, yM - 0.5)) + 0.01]), 0.07 + 0.03 * k, 50 + k)
elif POS == "strada":
    for k in range(3):
        x = xm + 0.5 + (xM - xm - 1.0) * k / 2; y = (yM - 0.35) * (1 if k % 2 else -1)
        sasso(f"sasso_{k + 1}", np.array([x, y, float(quota(x, y)) + 0.012]), 0.08 + 0.025 * k, 60 + k)
elif POS == "campo":
    xk, yk = xm + 0.6, yM - 0.6; zk = float(quota(xk, yk)) - 0.006
    bm = cumulo(xk, yk, zk, 0.75, 0.7, 0.55, esp=2.2)
    pezzo("covone", bm, 0.008, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["fieno"] if CAR == "fieno_o_paglia" else TIN["stoppia"],
          locale=lambda P, N: P + N * (0.025 * rumore(P, 5, 4, 91))[:, None], extra=fieno_col(TIN["fieno_secco"], TIN["fieno"], TIN["fieno_verde"]))
    impronta("impronta_covone", xk, yk, 0.42, 0.4, None, "covone")
elif POS == "mercato":
    xk, yk = xm + 0.5, -yM + 0.5; zk = float(quota(xk, yk)) + 0.004
    legno_("cassetta", scatola(xk - 0.25, xk + 0.25, yk - 0.18, yk + 0.18, zk - 0.01, zk + 0.2), 0, vox=0.004)
    impronta("impronta_cassetta", xk, yk, 0.3, 0.24, None, "cassetta")
    bms = []
    for i in range(3):
        for j in range(2):
            bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=0.075); muovi(bm, np.eye(3), (xk - 0.16 + 0.16 * i, yk - 0.08 + 0.16 * j, zk + 0.2 + 0.04))
            bms.append(bm)
    oggetto("cavoli", fondi(bms), TIN["cavolo"], vox=0.004, locale=lambda P, N: P + N * (0.006 * rumore(P, 40, 3, 92))[:, None]); unisci("cavoli", "cassetta")
    xc_, yc_ = xM - 0.5, yM - 0.5; zc_ = float(quota(xc_, yc_)) - 0.005
    bm = muovi(tornio([(0, 0.17), (0.05, 0.2), (0.3, 0.24), (0.32, 0.245)], lati=32), np.eye(3), (xc_, yc_, zc_))
    oggetto("cesta", bm, VER["corteccia"], vox=0.0035, extra=lambda P, N, c: mescola(c, (np.sin(P[:, 2] * 400) * np.sin(np.arctan2(P[:, 1] - yc_, P[:, 0] - xc_) * 26) > 0.2).astype(float), VER["scuro"], 0.6))
    impronta("impronta_cesta", xc_, yc_, 0.28, 0.28, None, "cesta")
elif POS == "rimessa":
    yw = yM - 0.05; hw_ = 2.3; zw = float(quota(0, yw)) - 0.01
    n_a = int((xM - xm) / 0.24); xa = np.linspace(xm, xM, n_a + 1)
    for k in range(n_a):
        nm = legno_(f"parete_{k + 1}", scatola(xa[k] + (0.003 if k else 0), xa[k + 1], yw, yw + 0.03, zw, zw + hw_), 2, vox=0.0065)
        unisci(nm, "trave_parete_*")
    for k, z in enumerate((zw + 0.4, zw + hw_ - 0.3)):
        legno_(f"trave_parete_{k + 1}", scatola(xm, xM, yw - 0.07, yw + 0.002, z, z + 0.08), 0, vox=0.006)
        unisci(f"trave_parete_{k + 1}", "palo_*")
    for k, x in enumerate((xm + 0.1, xM - 0.1)):
        legno_(f"palo_{k + 1}", scatola(x - 0.07, x + 0.07, yw - 0.14, yw, zw, zw + hw_ + 0.1), 2, vox=0.006)
        impronta(f"impronta_palo_{k + 1}", x, yw - 0.07, 0.12, 0.12, None, f"palo_{k + 1}")
    for k in range(min(n_a, 6)): unisci(f"parete_{k + 1}", "impronta_parete")
    impronta("impronta_parete", (xm + xM) / 2, yw + 0.015, (xM - xm) / 2, 0.05, None)
    th = np.linspace(0, 2 * math.pi * 3, 160); xr_ = (xm + xM) / 2
    coil = np.c_[xr_ + (0.16 + 0.004 * th) * np.sin(th), yw - 0.02 - 0.012 * np.cos(th * 7), zw + 1.5 - (0.2 + 0.004 * th) * (1 - np.cos(th)) * 0.7]
    oggetto("rotolo_corda", tubo(coil, 0.011, 8), TIN["corda"], vox=0.003); unisci("rotolo_corda", "parete_*")
    difetto("posizione", "nella rimessa: parete di tavole dietro, pali e una corda arrotolata appesa", "posizione della scheda delle variabili")
if POS != "rimessa": difetto("posizione", {"aia_o_cortile": "sull'aia di terra battuta con paglia sparsa, un ceppo e due sassi", "strada": "sulla strada di terra coi solchi delle ruote, erba nel mezzo e una pozzanghera",
                                          "campo": "nel campo, accanto a un covone", "mercato": "sull'acciottolato del mercato, con una cassetta di cavoli e una cesta"}[POS], "posizione della scheda delle variabili")

passo_s = 0.025 if POS == "mercato" else 0.04
bm = griglia(np.arange(xm, xM + 1e-6, passo_s), np.arange(-yM, yM + 1e-6, passo_s), quota)
for f in bm.faces: f.normal_flip()
pezzo("suolo", bm, 0.004, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TINTE_SUOLO[0], foglio=0.01, extra=colore_suolo)
for nome, x0, x1, y0, y1, fz in IMPRONTE:
    f_ = fz or quota
    bm = griglia(np.arange(x0, x1 + 1e-6, 0.0035), np.arange(y0, y1 + 1e-6, 0.0035), lambda X, Y, f_=f_: f_(X, Y) + 0.0008)
    for f in bm.faces: f.normal_flip()
    pezzo(nome, bm, 0.004, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TINTE_SUOLO[0], foglio=0.004, extra=colore_suolo)

# ---------------------------------------------------------------- dopo il montaggio: fango in basso, muschio dove resta l'umido
SUOLO = {"suolo", "ceppo", "covone", "cassetta", "cavoli", "cesta", "rotolo_corda"}
def _fango():
    for o in legno.pezzi:
        n = o.name
        if n in SUOLO or n.startswith(("impronta_", "sasso_", "parete_", "trave_parete_", "palo_")): continue
        at = o.data.color_attributes.get("Col")
        if at is None: continue
        P, _ = leggi(o); C = np.empty(len(P) * 4); at.data.foreach_get("color", C); C = C.reshape(-1, 4)
        h = P[:, 2] - quota(P[:, 0], P[:, 1]); c = C[:, :3]
        if FANGO: c = mescola(c, smooth(0.18 + 0.3 * FANGO, 0.02, h) * smooth(-0.3, 0.5, rumore(P, 6, 3, 101)), TIN["fango"], 0.75 * FANGO)
        if MUSCHIO and POS in ("rimessa", "aia_o_cortile", "campo"): c = mescola(c, smooth(0.25, 0.0, h) * smooth(0.4, 0.9, rumore(P, 10, 3, 102)), TIN["muschio"], 0.6 * MUSCHIO)
        C[:, :3] = c; at.data.foreach_set("color", C.ravel())
dopo("montaggio", _fango)
if FANGO: difetto("fango", "fango sulle ruote e sotto il pianale, più alto quanto più è usato", R.dati["segni"]["fango"]["motivo"])
if MUSCHIO and POS in ("rimessa", "aia_o_cortile", "campo"): difetto("muschio", "muschio in basso sul legno fermo all'umido", R.dati["segni"]["muschio"]["motivo"])
if RUGG: difetto("ferro", "ruggine su cerchioni, acciarini e anelli", R.dati["segni"]["ruggine"]["motivo"])
if CONSUMO: difetto("spigoli", "spigoli consumati su sponde e stanghe", R.dati["segni"]["spigoli_consumati"]["motivo"])
if SCROST: difetto("pittura", "pittura scrostata a chiazze", R.dati["segni"]["pittura_scrostata"]["motivo"])
if DIPINTO: difetto("finitura", "dipinto: cassone d'un colore, ruote " + ("dello stesso" if PIT_R is PIT_C else "d'un altro") + ", filetti sui bordi", "finitura della scheda delle variabili")
LATO_P = None
