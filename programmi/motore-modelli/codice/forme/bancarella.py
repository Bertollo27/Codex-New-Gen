# Forma della macrocategoria BANCARELLA (piano dove si espone la merce, montato per il mercato): banco su cavalletti, banco con
# tettoia, ribalta di bottega (anta della bottega che si abbassa a banco), telo a terra, carretto usato come banco.
# Struttura minima: un piano (assi, telo o pianale) alla quota di chi vende. Tutto il resto viene dalla scheda delle variabili
# (ricerca-reale/schede-variabili/bancarella.json, mappata in regole/bancarella.json): banco, sostegno, riparo, merce,
# contenitori, accanto, a_terra, telo, insegna. Colori dalle schede dei materiali e dalle tinte comuni.
# La esegue l'anello «forma» della catena con R, CTX, SEME_P. Chi compra sta davanti (-Y), chi vende dietro (+Y);
# i lati sono quelli della bancarella vista da chi vende. Le persone e gli animali vivi sono creature: non si fanno qui.
# Danni dal reale (NPS Preservation Brief 44, teli e tende da sole): i teli si strappano lungo le cuciture, cedono tra i
# sostegni, sbiadiscono al sole, si rattoppano con una pezza cucita d'altro tessuto, si macchiano di ruggine sotto i ferri.
# Il ripiano a ribalta (anta incernierata al davanzale, tenuta in piano da ganci di ferro o da gambe) da Schofield, LAMAS 40.
import bpy, bmesh, math, json, os
import numpy as np
from mathutils import Vector
from legno import *
import legno
from regole import CARTELLA_REGOLE

def _matd(nome): return json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", nome + ".json"), encoding="utf-8"))
def _mat(nome): return {k: lin(v) for k, v in _matd(nome)["colori"].items()}
FER = _mat("metallo-ferro_battuto"); TIN = _mat("tinte-contenuti_e_segni"); VER = _mat("verghe-nocciolo")
PIE_ = [lin(t) for t in _matd("pietra-arenaria-bruna")["tinte"]]

BANCO = R.scheda("banco") or "banco_su_cavalletti"; SOST = R.scheda("sostegno") or "cavalletti"; RIP = R.scheda("riparo") or "nessuna"
MER = R.scheda("merce") or "verdura_e_frutta"; CON = R.scheda("contenitori") or "ceste"; ACC = R.scheda("accanto") or "da_sola"
ATE = R.scheda("a_terra") or "niente"; TELO = R.scheda("telo") or "canapa_grezza"; INS = R.scheda("insegna") or "nessuna"
_var = R.registro.get("variabili", {})
def non_si_applica(g, perche):
    # il valore scelto resta in «scelto»: la prova di copertura non lo conta fra quelli costruiti
    if g in _var: _var[g].update(scelto=_var[g].get("valore"), valore="non_si_applica", stato=f"non si applica: {perche}")
RR = R.caso("bancarella")
LUS = float(getattr(R, "lusso", None) if getattr(R, "lusso", None) is not None else 0.25)

# ---------------------------------------------------------------- coerenze che la scelta del master può aver scavalcato
if BANCO in ("telo_a_terra", "carretto_banco"): non_si_applica("sostegno", "il piano sta a terra" if BANCO == "telo_a_terra" else "il carretto ha le sue ruote"); SOST = None
if BANCO == "ribalta_di_bottega":
    if SOST == "casse_impilate": non_si_applica("sostegno", "l'anta della bottega sta sui ganci o su gambe"); SOST = "cavalletti"
    if ACC != "davanti_alla_bottega": non_si_applica("accanto", "la ribalta è la bottega stessa"); ACC = "davanti_alla_bottega"
if BANCO == "banco_con_tettoia" and RIP == "nessuna": non_si_applica("riparo", "il banco con tettoia ha sempre il suo riparo"); RIP = "tettoia_di_assi"
if BANCO in ("telo_a_terra", "carretto_banco") and RIP == "tettoia_di_assi": non_si_applica("riparo", "senza banco non si monta una tettoia di assi"); RIP = "telo_su_pali"
if BANCO == "carretto_banco" and ATE == "carretto_fermo": non_si_applica("a_terra", "il carretto è già il banco"); ATE = "ceste_e_sacchi"
if BANCO == "ribalta_di_bottega" and ATE == "carretto_fermo": non_si_applica("a_terra", "davanti alla bottega non c'è posto"); ATE = "ceste_e_sacchi"
if CON == "sacchi_aperti" and MER in ("pesce", "carne", "stoffe", "vasellame", "gabbie_di_animali", "formaggi_e_uova"):
    non_si_applica("contenitori", "questa merce non sta nei sacchi"); CON = "cassette"
if CON == "ceste" and MER in ("stoffe", "carne", "attrezzi_e_ferri"): non_si_applica("contenitori", "questa merce non sta nelle ceste"); CON = "cassette"
TELO_SERVE = RIP == "telo_su_pali" or BANCO == "telo_a_terra"
if not TELO_SERVE: non_si_applica("telo", "non c'è telo: né riparo di tela né telo a terra")
RIBALTA = BANCO == "ribalta_di_bottega"; A_TERRA = BANCO == "telo_a_terra"; CARRETTO = BANCO == "carretto_banco"

# ---------------------------------------------------------------- misure
if RIBALTA: L = R.misura("lunghezza_ribalta"); D = R.misura("profondita_ribalta"); H = R.misura("altezza_ribalta")
else:
    L = R.misura("lunghezza_piano"); D = R.misura("profondita_piano"); H = R.misura("altezza_piano")
if CARRETTO: L = min(L, 1.8); D = min(max(D, 0.7), 0.95)
DR = R.misura("ruota_carretto")
if CARRETTO: H = DR / 2 + 0.11
if A_TERRA: L = max(L, 1.4); D = max(D, 0.9); H = 0.0
T = R.misura("spessore_asse"); HT = R.misura("altezza_tettoia"); PALO = R.misura("palo")
if A_TERRA: HT -= 0.35                                    # chi vende sta seduto a terra: il telo si tende più basso
VOX = 0.0045; VOXP = 0.0035
ROZZO = LUS < 0.2                                        # assi spaccate a mano e pali scortecciati nelle bancarelle più povere
difetto("bancarella", f"{BANCO.replace('_', ' ')} {L:.2f}×{D:.2f} m, piano a {H:.2f} m", "banco dalla scheda delle variabili")

# ---------------------------------------------------------------- costruttori
def rot_z(a): c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
ZY = np.array([[1.0, 0, 0], [0, 0, 1], [0, -1, 0]]); ZX = np.array([[0.0, 0, 1], [0, 1, 0], [-1, 0, 0]])
def muovi(bm, M=None, T_=(0, 0, 0)):
    M = np.eye(3) if M is None else np.asarray(M, float); T_ = np.asarray(T_, float)
    for v in bm.verts: v.co = Vector(tuple(M @ np.array(v.co) + T_))
    bm.normal_update(); return bm
def scatola(x0, x1, y0, y1, z0, z1): return prisma([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1)

def sezioni(cent, lat, su, larghi, alti, tondo=False, n_t=10):
    bm = bmesh.new(); an = []
    for p, l, u, w, h in zip(cent, lat, su, larghi, alti):
        if tondo: pts = [p + l * w / 2 * math.cos(a) + u * h / 2 * math.sin(a) for a in np.linspace(0, 2 * math.pi, n_t, endpoint=False)]
        else: pts = [p + l * w / 2 * a + u * h / 2 * b for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        an.append([bm.verts.new(tuple(q)) for q in pts])
    k = len(an[0])
    for A, B in zip(an, an[1:]):
        for i in range(k): bm.faces.new((A[i], A[(i + 1) % k], B[(i + 1) % k], B[i]))
    bm.faces.new(an[0][::-1]); bm.faces.new(an[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm

def asta(pts, w0, h0, w1=None, h1=None, tondo=False, su=(0, 0, 1), passo=0.05, n_t=10):
    """Trave, palo o stanga lungo i punti (mondo), ricampionata ogni «passo»; sezione da w0×h0 a w1×h1."""
    P = np.asarray(pts, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    n = max(2, int(s[-1] / passo) + 1); ss = np.linspace(0, s[-1], n)
    C = np.c_[[np.interp(ss, s, P[:, i]) for i in range(3)]].T
    tg = np.gradient(C, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None]
    up = np.asarray(su, float); lat = np.cross(up, tg)
    bad = np.linalg.norm(lat, axis=1) < 1e-6
    if bad.any(): lat[bad] = np.cross([1.0, 0, 0], tg[bad])
    bad = np.linalg.norm(lat, axis=1) < 1e-6
    if bad.any(): lat[bad] = np.cross([0, 1.0, 0], tg[bad])
    lat /= np.linalg.norm(lat, axis=1)[:, None]; uu = np.cross(tg, lat)
    t = ss / s[-1]; w1 = w0 if w1 is None else w1; h1 = h0 if h1 is None else h1
    return sezioni(C, lat, uu, w0 + (w1 - w0) * t, h0 + (h1 - h0) * t, tondo=tondo, n_t=n_t)

def tubo(pts, r, giri=8):
    pts = np.asarray(pts, float); tg = np.gradient(pts, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None]
    up = np.array([0.0, 0.0, 1.0]); bm = bmesh.new(); an = []
    for p, t in zip(pts, tg):
        a = np.cross(t, up if abs(t[2]) < 0.9 else np.array([1.0, 0, 0])); a /= np.linalg.norm(a); b = np.cross(t, a)
        an.append([bm.verts.new(tuple(p + r * (math.cos(f) * a + math.sin(f) * b))) for f in np.linspace(0, 2 * math.pi, giri, endpoint=False)])
    for i in range(len(an) - 1):
        for j in range(giri): bm.faces.new((an[i][j], an[i][(j + 1) % giri], an[i + 1][(j + 1) % giri], an[i + 1][j]))
    bm.faces.new(an[0][::-1]); bm.faces.new(an[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm

def griglia(xs, ys, fz, fxy=None):
    """Foglio a griglia (u, v) -> (x, y, fz); con fxy(U, V) -> (X, Y) la griglia si deforma nel piano."""
    U, V_ = np.meshgrid(xs, ys, indexing="ij"); X, Y = (U, V_) if fxy is None else fxy(U, V_); Z = fz(X, Y); bm = bmesh.new()
    VV = [[bm.verts.new((float(X[i, j]), float(Y[i, j]), float(Z[i, j]))) for j in range(len(ys))] for i in range(len(xs))]
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1): bm.faces.new((VV[i][j], VV[i + 1][j], VV[i + 1][j + 1], VV[i][j + 1]))
    bm.normal_update(); return bm

def sfera(c, r, sq=(1, 1, 1), sud=2):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sud, radius=r)
    for v in bm.verts: v.co = Vector(tuple(np.array(v.co) * np.asarray(sq) + np.asarray(c)))
    return bm

def fondi(bms):
    out = bmesh.new()
    for b in bms:
        me = bpy.data.meshes.new("_t"); b.to_mesh(me); b.free(); out.from_mesh(me); bpy.data.meshes.remove(me)
    return out

CONSUMO = R.segno("piano_consumato"); RUGG = R.segno("ruggine_ferri"); FANGO = R.segno("fango_piedi")
TAGLI = R.segno("tagli_coltello") if MER in ("carne", "pesce") else None; MACCHIE = R.segno("macchie_merce")
def legno_(nome, bm, asse, extra=None, vox=VOX, posa=None, smusso=0.003, spig=0.0016, locale=None):
    pezzo(nome, bm, vox, asse, smusso=smusso, spigoli=spig * (0.7 + 0.6 * (CONSUMO or 0)) * (1.5 if ROZZO else 1), extra=extra, posa=posa, locale=locale)
    return nome
def ferro(nome, bm, vox=0.002, posa=None, foglio=None, extra=None):
    def _t(P, N, c):
        if RUGG: c = mescola(c, smooth(0.2, 0.8, rumore(P, 25, 3, 5)), FER["ruggine"], 0.6 * RUGG)
        return extra(P, N, c) if extra else c
    pezzo(nome, bm, vox, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=FER["base"], posa=posa, foglio=foglio, extra=_t); return nome
def oggetto(nome, bm, colore, vox=0.004, extra=None, posa=None, foglio=None, locale=None, smusso=0.0):
    pezzo(nome, bm, vox, 2, smusso=smusso, spigoli=0.0, materia="oggetto", colore=colore, extra=extra, posa=posa, foglio=foglio, locale=locale); return nome
TESSUTI = []
def _rivesti():
    for nome in TESSUTI:
        o = bpy.data.objects.get(nome)
        if o is not None and o.data.materials: o.data.materials[0] = legno.mat_t
dopo("montaggio", _rivesti)
def palo_scorza(P, N, c):
    """Palo scortecciato a colpi di roncola: chiazze di corteccia rimasta."""
    return mescola(c, smooth(0.55, 0.75, rumore(P * [1, 1, 0.25], 9, 4, 41)), TIN["corteccia"], 0.85) if ROZZO else c

# ---------------------------------------------------------------- suolo della piazza: acciottolato con terra fra i ciottoli
POSTO = {"davanti_alla_bottega": "strada", "altre_bancarelle_in_fila": "piazza", "da_sola": "piazza"}[ACC]
def quota(X, Y):
    X = np.asarray(X, float); Y = np.asarray(Y, float)
    z = 0.005 * np.sin(X * 1.3 + 0.5) * np.cos(Y * 1.9 + 1.1)
    u, v = X / 0.11, Y / 0.11; iu = np.floor(u); iv = np.floor(v + 0.5 * (iu % 2)); fu = u - iu - 0.5; fv = v + 0.5 * (iu % 2) - iv - 0.5
    cell = np.sin(iu * 12.9898 + iv * 78.233) * 43758.5453 % 1
    dd = np.hypot(fu * (0.85 + 0.3 * cell), fv * (1.15 - 0.3 * cell)) / (0.42 + 0.05 * cell)
    return z + (0.008 + 0.006 * cell) * np.sqrt(np.clip(1 - dd ** 2, 0, 1)) - 0.004 * (dd >= 1)
IMPRONTE = []
def impronta(nome, cx, cy, rx, ry, *parti):
    IMPRONTE.append((nome, cx - rx, cx + rx, cy - ry, cy + ry)); unisci(nome, "suolo")
    for p in parti: unisci(p, nome)
    return nome
def zq(x, y): return float(quota(x, y))
EXT = [-L / 2 - 0.4, L / 2 + 0.4, -D / 2 - 0.6, D / 2 + 0.6]
def estendi(x0, x1, y0, y1): EXT[0] = min(EXT[0], x0); EXT[1] = max(EXT[1], x1); EXT[2] = min(EXT[2], y0); EXT[3] = max(EXT[3], y1)

# ---------------------------------------------------------------- piano: assi con le traverse sotto, segni della merce
NA = R.scelta("assi_piano"); SPACCATA = R.segno("asse_spaccata")
SPESSO = {"carne": TIN["sangue_secco"], "pesce": TIN["salamoia"], "pani": TIN["farina"], "verdura_e_frutta": TIN["fango"],
          "formaggi_e_uova": TIN["formaggio"], "vasellame": TIN["polvere"], "stoffe": TIN["polvere"], "attrezzi_e_ferri": FER["ruggine"],
          "gabbie_di_animali": TIN["letame"]}[MER]
def segni_piano(y_fr):
    def f(P, N, c):
        su = N[:, 2] > 0.5
        if CONSUMO:                       # bordo verso chi compra schiarito e lisciato
            c = mescola(c, smooth(0.12, 0.0, P[:, 1] - y_fr) * (0.6 + 0.4 * su), COL["consumato"], 0.55 * CONSUMO)
        if TAGLI:                         # graffi fitti a ventaglio nella zona dove si taglia
            a = np.sin(P[:, 0] * 260 + P[:, 1] * 140 + 6 * rumore(P, 3, 2, 51)); b = np.sin(P[:, 0] * 190 - P[:, 1] * 230 + 5 * rumore(P, 3, 2, 52))
            zona = smooth(0.25 * L, 0.05 * L, np.abs(P[:, 0] - 0.15 * L)) * su
            c = mescola(c, ((np.abs(a) < 0.05) | (np.abs(b) < 0.05)) * zona, COL["sporco"], 0.55 * TAGLI)
        if MACCHIE:
            c = mescola(c, smooth(0.62, 0.8, rumore(P * [1, 1, 0], 5, 4, 53)) * su, SPESSO, 0.6 * MACCHIE)
        if SPACCATA:                      # chiodo che tiene l'asse spaccata
            c = mescola(c, (np.hypot(P[:, 0] - XS_SP, P[:, 1] - (y_fr + 0.05)) < 0.006).astype(float), FER["base"], 0.95)
        return c
    return f
XS_SP = (L / 2 - 0.09) * (1 if RR.random() < 0.5 else -1)

def piano(x0, x1, y0, y1, ztop, pref="asse", n=None, rozzo=ROZZO):
    """Piano di n assi lungo X fra y0 e y1, faccia sopra a ztop. Le assi spaccate a mano hanno larghezze e spessori diversi."""
    n = n or NA; w = (y1 - y0) / n; nomi = []
    for i in range(n):
        ya, yb = y0 + i * w + 0.0015, y0 + (i + 1) * w - 0.0015
        dz = float(RR.uniform(-0.004, 0.003)) if rozzo else 0.0
        def _loc(P, N, ya=ya, yb=yb, i=i):
            if rozzo: P[:, 2] += 0.0025 * rumore(P * [0.3, 1, 1], 8, 3, 60 + i) * (N[:, 2] > 0.5)
            if SPACCATA and i == 0:     # spacco lungo la vena dalla testa dell'asse verso chi compra
                d = np.abs(P[:, 1] - (ya + 0.045 + 0.004 * np.sin(P[:, 0] * 30))); lun = smooth(0.42, 0.0, np.abs(P[:, 0] - XS_SP) * 1.0) if XS_SP < 0 else smooth(0.42, 0.0, np.abs(P[:, 0] - XS_SP))
                verso = (P[:, 0] - XS_SP) * np.sign(-XS_SP) > -0.02
                P[:, 2] -= 0.006 * SPACCATA * smooth(0.004, 0.0, d) * lun * verso * (N[:, 2] > 0.3)
            return P
        nm = legno_(f"{pref}_{i + 1}", scatola(x0, x1, ya, yb, ztop - T + dz, ztop + dz), 0, extra=segni_piano(y0), locale=_loc)
        nomi.append(nm)
    if SPACCATA: difetto(pref + "_1", "asse spaccata in testa lungo la vena, tenuta da un chiodo", R.dati["segni"]["asse_spaccata"]["motivo"])
    return nomi

def cavalletto(nome, xc, y0, y1, ztop, base_z=None):
    """Cavalletto: trave sotto il piano, due coppie di gambe divaricate, una traversa fra le gambe."""
    tw = 0.075; zt = ztop - T; nomi = [legno_(f"{nome}_trave", scatola(xc - tw / 2, xc + tw / 2, y0 - 0.04, y1 + 0.04, zt - 0.07, zt + 0.002), 1)]
    gs = 0.045; spl_x, spl_y = 0.09, 0.07
    for k, (sx, yy) in enumerate(((-1, y0 + 0.06), (1, y0 + 0.06), (-1, y1 - 0.06), (1, y1 - 0.06))):
        sy = -1 if yy < (y0 + y1) / 2 else 1
        top = (xc + sx * 0.02, yy, zt - 0.03); bot = (xc + sx * (0.02 + spl_x), yy + sy * spl_y, zq(xc + sx * 0.11, yy + sy * spl_y) - 0.004)
        nm = legno_(f"{nome}_gamba_{k + 1}", asta([top, bot], gs, gs, tondo=ROZZO, n_t=9), 2, extra=palo_scorza)
        unisci(nm, f"{nome}_trave"); impronta(f"impronta_{nm}", bot[0], bot[1], 0.04, 0.04, nm); nomi.append(nm)
    for sx in (-1, 1):
        z = 0.28; f = z / (zt - 0.03)
        xa = xc + sx * (0.02 + spl_x * (1 - f))
        nm = legno_(f"{nome}_traversa_{'sx' if sx > 0 else 'dx'}", asta([(xa, y0 + 0.06 - spl_y * (1 - f), z), (xa, y1 - 0.06 + spl_y * (1 - f), z)], 0.03, 0.05), 1)
        unisci(nm, f"{nome}_gamba_*")
    return nomi

# ---------------------------------------------------------------- dove si posa la merce: (x0, x1, y0, y1, z, parte sotto)
APPOGGI = []
ZP = H                                   # quota del piano (faccia sopra)
SOTTO = []                               # parti del piano (per unisci della merce)
if RIBALTA:
    YW = D / 2                           # faccia della facciata: l'anta sporge verso chi compra
    SOTTO = piano(-L / 2, L / 2, -D / 2, D / 2 + 0.006, ZP, pref="ribalta")
    for k, x in enumerate((-L / 2 + 0.12, L / 2 - 0.12)):
        legno_(f"ribalta_traversa_{k + 1}", scatola(x - 0.03, x + 0.03, -D / 2 + 0.03, D / 2 - 0.004, ZP - T - 0.028, ZP - T + 0.002), 1)
        unisci(f"ribalta_traversa_{k + 1}", "ribalta_*")
elif CARRETTO: pass
elif A_TERRA: pass
else:
    SOTTO = piano(-L / 2, L / 2, -D / 2, D / 2, ZP)
    for k, x in enumerate((-L / 2 + 0.1, L / 2 - 0.1)):    # traverse inchiodate sotto le assi, tengono il piano insieme
        legno_(f"traversa_piano_{k + 1}", scatola(x - 0.025, x + 0.025, -D / 2 + 0.02, D / 2 - 0.02, ZP - T - 0.025, ZP - T + 0.002), 1)
        unisci(f"traversa_piano_{k + 1}", "asse_*")
APPOGGIO_PIANO = "asse_*" if not RIBALTA else "ribalta_*"

# ---------------------------------------------------------------- sostegno
XC = L / 2 - 0.3
if SOST == "cavalletti" and not RIBALTA:
    for k, sx in enumerate((-1, 1)):
        for nm in cavalletto(f"cavalletto_{k + 1}", sx * XC, -D / 2, D / 2, ZP): pass
        unisci(f"cavalletto_{k + 1}_trave", "asse_*")
    difetto("sostegno", "due cavalletti a gambe divaricate sotto le traverse del piano", "sostegno della scheda delle variabili")
elif SOST == "pali_infissi" and not RIBALTA:
    alto = RIP in ("telo_su_pali", "tettoia_di_assi")
    for k, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        x, y = sx * (L / 2 - 0.06), sy * (D / 2 + 0.035)
        zt = (HT + 0.9) if alto else ZP + 0.05
        nm = legno_(f"palo_{k + 1}", asta([(x, y, zq(x, y) - 0.06), (x, y, zt)], PALO, PALO, tondo=True, n_t=12), 2, extra=palo_scorza)
        impronta(f"impronta_palo_{k + 1}", x, y, 0.06, 0.06, nm)
    for k, sy in enumerate((-1, 1)):     # correnti lungo X legati ai pali: il piano ci appoggia sopra
        y = sy * (D / 2 + 0.035 - PALO / 2 - 0.022)
        nm = legno_(f"corrente_{k + 1}", scatola(-L / 2 + 0.01, L / 2 - 0.01, y - 0.022, y + 0.022, ZP - T - 0.06, ZP - T + 0.002), 0)
        unisci(nm, "palo_*")
    for k in (1, 2): unisci(f"traversa_piano_{k}", "corrente_*")
    for k, x in enumerate((-L / 2 + 0.06, L / 2 - 0.06)):   # legature di corda dove il corrente incrocia il palo
        for j, sy in enumerate((-1, 1)):
            y = sy * (D / 2 + 0.035); zc = ZP - T - 0.03; th = np.linspace(0, 6 * math.pi, 90)
            pts = np.c_[x + (PALO / 2 + 0.004) * np.cos(th), y + (PALO / 2 + 0.004) * np.sin(th), zc - 0.025 + 0.05 * th / th[-1]]
            nm = oggetto(f"legatura_{k + 1}_{j + 1}", tubo(pts, 0.0045, 6), TIN["corda"], vox=0.0022); unisci(nm, "palo_*")
    difetto("sostegno", "quattro pali piantati nell'acciottolato, correnti legati con la corda" + (" e prolungati a reggere il riparo" if alto else ""), "sostegno della scheda delle variabili")
elif SOST == "casse_impilate" and not RIBALTA:
    hc = (ZP - T) / 2
    for k, sx in enumerate((-1, 1)):
        ang0 = float(RR.uniform(-0.06, 0.06))
        for j in range(2):
            ang = ang0 + (float(RR.uniform(-0.015, 0.015)) if j else 0.0); x0 = sx * XC; z0 = (zq(x0, 0) - 0.003) if j == 0 else hc - 0.0005
            z1 = hc + 0.001 if j == 0 else ZP - T + 0.002; w2, d2 = 0.26, D / 2 - 0.02
            pref = f"cassa_{k + 1}_{j + 1}"; nomi = []
            n_d = 3
            for s in range(n_d):            # doghe sui quattro lati con le fessure fra l'una e l'altra
                za = z0 + (z1 - z0) * s / n_d + 0.004; zb = z0 + (z1 - z0) * (s + 1) / n_d - 0.004
                for lato, bb in (("fr", (-w2, w2, -d2, -d2 + 0.018)), ("re", (-w2, w2, d2 - 0.018, d2)), ("sx", (-w2, -w2 + 0.018, -d2 + 0.016, d2 - 0.016)), ("dx", (w2 - 0.018, w2, -d2 + 0.016, d2 - 0.016))):
                    nm = f"{pref}_doga_{lato}_{s + 1}"
                    legno_(nm, scatola(*bb, za, zb), 0 if lato in ("fr", "re") else 1, posa=lambda P, x0=x0, a=ang: (P @ rot_z(a).T) + [x0, 0, 0], vox=0.0035)
                    unisci(nm, f"{pref}_cantone_*")
            for c_, (cx, cy) in enumerate(((-w2 + 0.02, -d2 + 0.02), (w2 - 0.02, -d2 + 0.02), (w2 - 0.02, d2 - 0.02), (-w2 + 0.02, d2 - 0.02))):
                nm = f"{pref}_cantone_{c_ + 1}"
                legno_(nm, scatola(cx - 0.02, cx + 0.02, cy - 0.02, cy + 0.02, z0, z1), 2, posa=lambda P, x0=x0, a=ang: (P @ rot_z(a).T) + [x0, 0, 0], vox=0.0035)
                if j == 0: impronta(f"impronta_{nm}", x0 + cx, cy, 0.035, 0.035, nm)
                else: unisci(nm, f"cassa_{k + 1}_1_*")
        unisci(f"traversa_piano_{k + 1}", f"cassa_{k + 1}_2_*")
    difetto("sostegno", "il piano sta su due pile di due casse a doghe, un poco storte", "sostegno della scheda delle variabili")

if RIBALTA:   # anta tenuta in piano: gambe pieghevoli (Treswell 1585) o ganci di ferro dal muro (Pot shop 1572)
    if SOST == "cavalletti":
        for k, sx in enumerate((-1, 1)):
            x, y = sx * (L / 2 - 0.1), -D / 2 + 0.05
            nm = legno_(f"ribalta_gamba_{k + 1}", asta([(x, y, ZP - T - 0.025), (x, y - 0.03, zq(x, y - 0.03) - 0.004)], 0.045, 0.045), 2)
            unisci(nm, "ribalta_traversa_*"); impronta(f"impronta_{nm}", x, y - 0.03, 0.04, 0.04, nm)
        difetto("sostegno", "l'anta poggia su due gambe incernierate che si ripiegano sotto la sera", "ripiano su gambe (disegno di Treswell, Cheapside 1585)")
    else:
        for k, sx in enumerate((-1, 1)):
            x = sx * (L / 2 - 0.08); a = np.array([x, -D / 2 + 0.03, ZP + 0.001]); b = np.array([sx * (L / 2 + 0.085), YW + 0.01, ZP + 0.45])
            pts = [a + (b - a) * t for t in np.linspace(0, 1, 30)]
            ferro(f"ribalta_gancio_{k + 1}", tubo(pts, 0.006, 6)); unisci(f"ribalta_gancio_{k + 1}", "ribalta_*", "facciata_*")
        non_si_applica("sostegno", "l'anta è tenuta da due ganci di ferro al muro")
        difetto("sostegno", "l'anta è tenuta in piano da due ganci di ferro fissati al muro", "«falling stall» tenuto da ganci di ferro (Pot shop, Londra 1572)")

# ---------------------------------------------------------------- facciata di bottega (ribalta e «davanti alla bottega»)
def facciata(y0, larga, apertura=None, porta=True):
    """Facciata a graticcio: soglia di pietra, dormiente, ritti, davanzale e architrave; tamponi intonacati.
    apertura = (x0, x1, z0, z1) vano della bottega (la ribalta ci sta sotto). Dietro il vano, il buio della bottega."""
    th = 0.16; ztop = 2.75; tw = 0.17; pref = "facciata"
    x0, x1 = -larga / 2, larga / 2
    for k in range(int(round(larga / 0.25))):      # zoccolo di pietre
        xa = x0 + k * 0.25; rr = np.random.default_rng(200 + k)
        bm = scatola(xa + 0.004, xa + 0.246, y0 - 0.02, y0 + th + 0.02, zq(xa + 0.12, y0) - 0.02, 0.2 + rr.uniform(-0.015, 0.015))
        nm = oggetto(f"{pref}_pietra_{k + 1}", bm, PIE_[int(rr.integers(0, len(PIE_)))], vox=0.006, smusso=0.01,
                     locale=lambda P, N, s=k: P + N * (0.004 * rumore(P, 14, 3, 300 + s))[:, None])
        impronta(f"impronta_{nm}", xa + 0.125, y0 + th / 2, 0.125, th / 2 + 0.02, nm)
        unisci(nm, f"{pref}_pietra_*")
    TR = TIN["trave_scura"]
    def trave(nome, bb, asse):
        legno_(nome, scatola(*bb), asse, extra=lambda P, N, c: mescola(c, np.ones(len(P)), TR, 0.55), vox=0.006); return nome
    trave(f"{pref}_dormiente", (x0, x1, y0, y0 + th, 0.2, 0.2 + tw), 0); unisci(f"{pref}_dormiente", f"{pref}_pietra_*")
    trave(f"{pref}_corrente_alto", (x0, x1, y0, y0 + th, ztop - tw, ztop), 0)
    xs = [x0, x1 - tw]
    if apertura: xs += [apertura[0] - tw, apertura[1]]
    if porta: xd = (apertura[1] + 0.25) if apertura else x0 + 0.6; xs += [xd, xd + 0.9 + tw]
    xs = sorted(set(round(v, 4) for v in xs))
    for k, xa in enumerate(xs):
        nm = trave(f"{pref}_ritto_{k + 1}", (xa, xa + tw, y0, y0 + th, 0.2 + tw - 0.002, ztop - tw + 0.002), 2); unisci(nm, f"{pref}_dormiente", f"{pref}_corrente_alto")
    # controventi a saetta nelle campate senza vano (graticcio)
    for k, (xa, xb) in enumerate(zip(xs[:-1], xs[1:])):
        xa += tw; w_ = xb - xa
        if w_ < 0.35: continue
        if apertura and xa >= apertura[0] - 0.01 and xb <= apertura[1] + 0.01: continue
        if porta and xa >= xd - 0.01 and xb <= xd + 0.9 + tw + 0.01: continue
        a_, b_ = ((xa, 0.2 + tw), (xb, ztop - tw)) if k % 2 else ((xb, 0.2 + tw), (xa, ztop - tw))
        nm = f"{pref}_saetta_{k + 1}"
        legno_(nm, asta([(a_[0], y0 + th / 2, a_[1] - 0.02), (b_[0], y0 + th / 2, b_[1] + 0.02)], tw * 0.8, th * 0.95, su=(0, 1, 0)), 0, vox=0.006,
               extra=lambda P, N, c: mescola(c, np.ones(len(P)), TR, 0.55)); unisci(nm, f"{pref}_dormiente", f"{pref}_corrente_alto")
    if apertura:
        ax0, ax1, az0, az1 = apertura
        trave(f"{pref}_davanzale", (ax0 - 0.002, ax1 + 0.002, y0, y0 + th, az0 - 0.1, az0), 0); unisci(f"{pref}_davanzale", f"{pref}_ritto_*")
        trave(f"{pref}_architrave", (ax0 - 0.002, ax1 + 0.002, y0, y0 + th, az1, az1 + 0.2), 0); unisci(f"{pref}_architrave", f"{pref}_ritto_*")
        for k, xa in enumerate(np.linspace(ax0, ax1, int((ax1 - ax0) / 0.16) + 1)[:-1]):      # tavole sotto il davanzale
            nm = legno_(f"{pref}_tavola_{k + 1}", scatola(xa + 0.002, xa + (ax1 - ax0) / max(1, int((ax1 - ax0) / 0.16)) - 0.002, y0 + 0.03, y0 + 0.06, 0.2 + tw - 0.003, az0 - 0.1 + 0.003), 2, vox=0.005)
            unisci(nm, f"{pref}_davanzale", f"{pref}_dormiente")
        bm = scatola(ax0 + 0.002, ax1 - 0.002, y0 + th - 0.012, y0 + th + 1.6, az0 - 0.1, az1 + 0.012)     # buio della bottega dietro il vano
        nm = oggetto(f"{pref}_bottega_buia", bm, TIN["interno_buio"], vox=0.008); unisci(nm, f"{pref}_davanzale", f"{pref}_architrave")
        # scaffale con qualche vaso intravisto nel buio
        legno_(f"{pref}_scaffale", scatola(ax0 + 0.1, ax1 - 0.1, y0 + th + 1.3, y0 + th + 1.603, az0 + 0.45, az0 + 0.48), 0, vox=0.006,
               extra=lambda P, N, c: c * 0.35); unisci(f"{pref}_scaffale", f"{pref}_bottega_buia")
    if porta:
        nm = legno_(f"{pref}_porta", scatola(xd + tw + 0.002, xd + 0.9 + tw - 0.002, y0 + 0.05, y0 + 0.09, 0.2 + tw - 0.002, 2.05), 2, vox=0.006)
        unisci(nm, f"{pref}_ritto_*", f"{pref}_dormiente"); trave(f"{pref}_architrave_porta", (xd + tw - 0.002, xd + 0.9 + tw + 0.002, y0, y0 + th, 2.05, 2.05 + tw), 0)
        unisci(f"{pref}_architrave_porta", f"{pref}_ritto_*")
    # tamponi intonacati: un pannello unico dietro i telai, macchiato e scrostato alla base
    def intonaco(P, N, c):
        c = mescola(c, smooth(0.3, 0.9, rumore(P, 3, 4, 310)), TIN["intonaco_scuro"], 0.35)
        c = mescola(c, smooth(0.9, 0.3, P[:, 2]) * smooth(0.3, 0.8, rumore(P, 8, 3, 311)), TIN["fango"], 0.45)
        return c
    nm = oggetto(f"{pref}_tampone", scatola(x0 + 0.01, x1 - 0.01, y0 + 0.05, y0 + th - 0.03, 0.2 + tw - 0.003, ztop - tw + 0.003), TIN["intonaco"], vox=0.012,
                 locale=lambda P, N: P + N * (0.003 * rumore(P, 6, 3, 312))[:, None], extra=intonaco)
    unisci(nm, f"{pref}_ritto_*")
    if apertura:   # il tampone non chiude il vano: lo si buca a posteriori nei colori (buio) e nella forma (spinta indietro)
        ax0, ax1, az0, az1 = apertura
        def _buca(P, N):
            dentro = (P[:, 0] > ax0) & (P[:, 0] < ax1) & (P[:, 2] > az0 - 0.1) & (P[:, 2] < az1 + 0.2)
            P[dentro, 1] += th + 1.2; return P
        legno.LAVORI[-1]["locale"] = lambda P, N, f=legno.LAVORI[-1]["locale"]: _buca(f(P, N), N)
        if porta:
            pass
    if porta:
        f0 = legno.LAVORI[-1]["locale"]
        def _bucap(P, N):
            dentro = (P[:, 0] > xd + tw) & (P[:, 0] < xd + 0.9 + tw) & (P[:, 2] < 2.05 + tw)
            P[dentro, 1] += 0.25; return P
        legno.LAVORI[-1]["locale"] = lambda P, N, f=f0: _bucap(f(P, N), N)
    estendi(x0 - 0.3, x1 + 0.3, -D / 2 - 0.6, y0 + th + 0.2)
    difetto("facciata", "facciata a graticcio con zoccolo di pietre, tamponi intonacati sporchi di fango alla base" + (", vano della bottega sopra la ribalta" if apertura else "") + (", porta" if porta else ""),
            "la bancarella sta davanti alla bottega (scheda delle variabili, «accanto»)")
    return pref

ZARCH = None
if RIBALTA:
    ZARCH = ZP + 1.05
    facciata(YW, L + 2.9, apertura=(-L / 2, L / 2, ZP, ZARCH), porta=True)
    unisci(SOTTO[-1], "facciata_davanzale")
    for nm in SOTTO[:-1]: unisci(nm, "ribalta_traversa_*")
    for k, x in enumerate((-L * 0.3, L * 0.3)):        # cerniere a bandella dell'anta sul davanzale
        ferro(f"ribalta_cerniera_{k + 1}", scatola(x - 0.02, x + 0.02, YW - 0.12, YW + 0.003, ZP - 0.001, ZP + 0.003), vox=0.0018)
        unisci(f"ribalta_cerniera_{k + 1}", "ribalta_*")
elif ACC == "davanti_alla_bottega":
    facciata(D / 2 + 1.0, max(L + 2.0, 3.2), apertura=None, porta=True)

# ---------------------------------------------------------------- telo a terra
if A_TERRA:
    TC = {"canapa_grezza": TIN["canapa"], "lino": TIN["lino_grezzo"], "a_righe_tinto": TIN["lino_grezzo"]}[TELO]
    x0t, x1t, y0t, y1t = -L / 2, L / 2, -D / 2, D / 2
    def fz(X, Y):
        bordo = np.minimum(np.minimum(X - x0t, x1t - X), np.minimum(Y - y0t, y1t - Y))
        return quota(X, Y) + 0.006 + 0.012 * smooth(0.0, 0.08, bordo) * 0 + 0.008 * np.maximum(0, np.sin(X * 9 + 2 * np.sin(Y * 5))) * smooth(0.06, 0.0, bordo) \
               + 0.004 * smooth(0.3, 0.9, rumore(np.c_[X.ravel(), Y.ravel(), 0 * X.ravel()], 4, 3, 70)).reshape(X.shape)
    def fxy(U, V):   # orli non diritti: il telo è steso a mano
        return U + 0.02 * np.sin(V * 4.1 + 1) * (np.abs(U) > L / 2 - 0.05), V + 0.02 * np.sin(U * 3.3) * (np.abs(V) > D / 2 - 0.05)
    bm = griglia(np.arange(x0t, x1t + 1e-6, 0.012), np.arange(y0t, y1t + 1e-6, 0.012), fz, fxy)
    def tela_terra(P, N, c):
        if TELO == "a_righe_tinto": c = mescola(c, (((P[:, 1] - y0t) / 0.12) % 2 < 1).astype(float), TIN["tela_rossa"], 0.85)
        c = mescola(c, smooth(0.05, 0.0, np.minimum(np.abs(np.abs(P[:, 0]) - L / 2), np.abs(np.abs(P[:, 1]) - D / 2))), TIN["fango"], 0.5)
        return mescola(c, smooth(0.6, 0.9, rumore(P, 5, 4, 71)), TIN["fango"], 0.35)
    nm = oggetto("telo_a_terra", bm, TC, foglio=0.003, extra=tela_terra); TESSUTI.append(nm); impronta("impronta_telo", 0, 0, L / 2 + 0.03, D / 2 + 0.03, nm)
    SOTTO = ["telo_a_terra"]; APPOGGIO_PIANO = "telo_a_terra"; ZP = float(np.max(fz(np.zeros(1), np.zeros(1)))) + 0.003
    difetto("telo_a_terra", f"telo di {TELO.replace('_', ' ')} steso sull'acciottolato, orli sporchi di fango", "banco «telo a terra» della scheda delle variabili")

# ---------------------------------------------------------------- carretto (banco o fermo accanto)
def carretto(pref, xc, yc, lun, larg, dr, ang=0.0, stanghe_a=-1):
    """Carretto a due ruote a raggi: pianale con sponde basse, stanghe appoggiate a terra su un puntello: il pianale resta in piano."""
    Mz = rot_z(ang); T0 = np.array([xc, yc, 0.0])
    def po(P): return P @ Mz.T + T0
    zr = dr / 2; zb = zr + 0.07; tw = 0.025
    for k in range(4):
        y_ = -larg / 2 + k * larg / 4
        legno_(f"{pref}_pianale_{k + 1}", scatola(-lun / 2, lun / 2, y_ + 0.002, y_ + larg / 4 - 0.002, zb, zb + tw), 0, posa=po)
        unisci(f"{pref}_pianale_{k + 1}", f"{pref}_traversa_*")
    XTR = [-lun / 2 + 0.1, 0.0, lun / 2 - 0.1]      # traverse sotto il pianale, inchiodate sui longheroni
    for k, x in enumerate(XTR):
        legno_(f"{pref}_traversa_{k + 1}", scatola(x - 0.03, x + 0.03, -larg / 2 + 0.005, larg / 2 - 0.005, zb - 0.045, zb + 0.002), 1, posa=po)
        unisci(f"{pref}_traversa_{k + 1}", f"{pref}_longherone_*")
    for k, sy in enumerate((-1, 1)):
        y_ = sy * (larg / 2 - 0.04)
        pts = [(stanghe_a * (lun / 2 + 0.9), y_, zq(*(po(np.array([[stanghe_a * (lun / 2 + 0.9), y_, 0]]))[0, :2])) + 0.022), (stanghe_a * lun / 2, y_, zb - 0.042), (-stanghe_a * lun / 2, y_, zb - 0.042)]
        legno_(f"{pref}_longherone_{k + 1}", asta(pts, 0.05, 0.06, passo=0.04), 0, posa=po)
        for s, z in enumerate((zb + tw, zb + tw + 0.13)):    # sponda bassa a due tavole
            legno_(f"{pref}_sponda_{k + 1}_{s + 1}", scatola(-lun / 2, lun / 2, sy * larg / 2 - (0.022 if sy > 0 else 0), sy * larg / 2 + (0 if sy > 0 else 0.022), z + 0.002, z + 0.12), 0, posa=po)
            if s == 0: unisci(f"{pref}_sponda_{k + 1}_{s + 1}", f"{pref}_pianale_*", f"{pref}_stante_*")
            else: unisci(f"{pref}_sponda_{k + 1}_{s + 1}", f"{pref}_stante_*")
        for s, x in enumerate((-lun / 2 + 0.05, lun / 2 - 0.05)):
            legno_(f"{pref}_stante_{k + 1}_{s + 1}", scatola(x - 0.02, x + 0.02, sy * larg / 2 - 0.02, sy * larg / 2 + 0.02, zb - 0.04, zb + tw + 0.26), 2, posa=po)
            unisci(f"{pref}_stante_{k + 1}_{s + 1}", f"{pref}_longherone_*")
        xe = stanghe_a * (lun / 2 + 0.9); pe = po(np.array([[xe, y_, 0]]))[0]
        impronta(f"impronta_{pref}_stanga_{k + 1}", pe[0], pe[1], 0.05, 0.05, f"{pref}_longherone_{k + 1}")
    # asse e ruote
    legno_(f"{pref}_assale", scatola(-0.04, 0.04, -larg / 2 - 0.18, larg / 2 + 0.18, zr - 0.035, zr + 0.035), 1, posa=po)
    unisci(f"{pref}_assale", f"{pref}_longherone_*")
    for k, sy in enumerate((-1, 1)):
        yw = sy * (larg / 2 + 0.11); Rw = dr / 2; nr = 8
        rim = [(Rw * 0.94 * math.cos(t), yw, zr + Rw * 0.94 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 64)]
        legno_(f"{pref}_cerchio_{k + 1}", asta(rim, 0.05, 0.065, su=(0, 1, 0), passo=0.02), 0, posa=po)
        hub = muovi(tornio([(0, 0.05), (0.03, 0.065), (0.11, 0.065), (0.14, 0.05)], lati=18), ZY, (0, yw - 0.07, zr))
        legno_(f"{pref}_mozzo_{k + 1}", hub, 1, posa=po, vox=0.0035); unisci(f"{pref}_mozzo_{k + 1}", f"{pref}_assale")
        for j in range(nr):
            t = 2 * math.pi * j / nr + 0.2
            legno_(f"{pref}_raggio_{k + 1}_{j + 1}", asta([(0.055 * math.cos(t), yw, zr + 0.055 * math.sin(t)), (Rw * 0.92 * math.cos(t), yw, zr + Rw * 0.92 * math.sin(t))], 0.025, 0.03, su=(0, 1, 0)), 0, posa=po, vox=0.0035)
            unisci(f"{pref}_raggio_{k + 1}_{j + 1}", f"{pref}_mozzo_{k + 1}", f"{pref}_cerchio_{k + 1}")
        pw = po(np.array([[0, yw, 0]]))[0]; impronta(f"impronta_{pref}_ruota_{k + 1}", pw[0], pw[1], 0.06, 0.05, f"{pref}_cerchio_{k + 1}")
    # puntello sotto il fondo del pianale, dal lato opposto alle stanghe
    xp = -stanghe_a * (lun / 2 - 0.1); pp = po(np.array([[xp, 0, 0]]))[0]
    legno_(f"{pref}_puntello", asta([(xp, 0, zb - 0.035), (xp, 0, zq(pp[0], pp[1]) - 0.004)], 0.05, 0.05), 2, posa=po)
    unisci(f"{pref}_puntello", f"{pref}_traversa_*"); impronta(f"impronta_{pref}_puntello", pp[0], pp[1], 0.04, 0.04, f"{pref}_puntello")
    c = po(np.array([[sx_ * (lun / 2 + 1.0), sy_ * (larg / 2 + 0.3), 0] for sx_ in (-1, 1) for sy_ in (-1, 1)]))
    estendi(c[:, 0].min(), c[:, 0].max(), c[:, 1].min(), c[:, 1].max())
    return zb + tw

if CARRETTO:
    ZP = carretto("carretto", 0, 0, L, D, DR, stanghe_a=-1)
    SOTTO = [f"carretto_pianale_{k + 1}" for k in range(4)]; APPOGGIO_PIANO = "carretto_pianale_*"
    difetto("carretto", f"carretto a due ruote a raggi usato come banco, stanghe a terra e puntello: pianale in piano a {ZP:.2f} m", "banco «carretto» della scheda delle variabili")

# ---------------------------------------------------------------- riparo: telo su pali (a teli cuciti) o tettoia di assi
if RIP == "telo_su_pali":
    NP = 4 if (SOST == "pali_infissi" and not RIBALTA) else (2 if RIBALTA else R.scelta("pali_telo"))
    SAC = R.misura("sacca_telo"); x0t, x1t = -L / 2 - 0.12, L / 2 + 0.12
    if RIBALTA: y0t, y1t, z0t, z1t = -D / 2 - 0.35, YW + 0.003, HT - 0.1, ZARCH + 0.12
    elif NP == 4: y0t, y1t, z0t, z1t = -D / 2 - 0.25, D / 2 + 0.12, HT, HT + 0.18
    else: y0t, y1t, z0t, z1t = -D / 2 - 0.4, D / 2 + 0.12, HT - 0.35, HT + 0.18
    z1t = max(z1t, z0t + 0.1)
    XPALI = [-L / 2 - 0.06, L / 2 + 0.06]
    if SOST != "pali_infissi" or RIBALTA:   # pali propri del telo
        posti = [(x, y0t + 0.06) for x in XPALI] if (RIBALTA or NP == 4) else []
        if not RIBALTA: posti += [(x, y1t - 0.06) for x in XPALI]
        for k, (x, y) in enumerate(posti):
            zt = z0t + (z1t - z0t) * (y - y0t) / (y1t - y0t) + 0.004
            nm = legno_(f"palo_telo_{k + 1}", asta([(x, y, zq(x, y) - 0.05), (x, y, zt)], PALO * 0.9, PALO * 0.9, tondo=True, n_t=12), 2, extra=palo_scorza)
            impronta(f"impronta_palo_telo_{k + 1}", x, y, 0.06, 0.06, nm)
        PALI = "palo_telo_*"
    else:
        XPALI = [-L / 2 + 0.06, L / 2 - 0.06]; PALI = "palo_*"
        y0t, y1t = -D / 2 - 0.035 - 0.25, D / 2 + 0.035 + 0.12; z0t, z1t = HT, HT + 0.18
        for L_ in legno.LAVORI:
            if L_["o"].name.startswith("palo_"):
                y_ = -D / 2 - 0.035 if L_["o"].name in ("palo_1", "palo_2") else D / 2 + 0.035
                zt = z0t + (z1t - z0t) * (y_ - y0t) / (y1t - y0t) + 0.004
                L_["locale"] = (lambda zt: (lambda P, N: np.c_[P[:, 0], P[:, 1], np.minimum(P[:, 2], zt)]))(zt)
    YPF = (-D / 2 - 0.035) if (SOST == "pali_infissi" and not RIBALTA) else y0t + 0.06      # pali davanti
    # sostegni del telo: dove il telo poggia (pali e, per due pali, il bordo davanti tenuto da corde)
    SOST_T = [(x, y0t + 0.06 if (NP == 4 or RIBALTA) else None) for x in XPALI]
    def zt_base(Y): return z0t + (z1t - z0t) * (Y - y0t) / (y1t - y0t)
    def sacca(X, Y):
        u = (X - x0t) / (x1t - x0t); v = (Y - y0t) / (y1t - y0t)
        s = SAC * np.sin(math.pi * np.clip(u, 0, 1)) * (0.35 + 0.65 * np.sin(math.pi * np.clip(v, 0, 1)) ** 0.7)
        if not (NP == 4 or RIBALTA): s = s + 0.12 * (1 - v) ** 2 * (0.6 + 0.4 * np.sin(math.pi * u))   # davanti il telo cala verso le corde
        return s
    PAN = max(2, int(round((x1t - x0t) / 0.7))); pw = (x1t - x0t) / PAN       # teli cuciti larghi ~70 cm, cuciture lungo Y
    STRAPPO = R.segno("strappo_cucitura"); TOPPA = R.segno("toppa"); SBIAD = R.segno("telo_sbiadito")
    k_str = int(RR.integers(1, PAN)) if STRAPPO else -1                        # cucitura che si apre
    v_a, v_b = 0.25 + 0.15 * float(RR.random()), 0.6 + 0.25 * float(RR.random())
    TC = {"canapa_grezza": TIN["canapa"], "lino": TIN["lino_grezzo"], "a_righe_tinto": TIN["lino_grezzo"]}[TELO]
    RIGA = [TIN["tela_rossa"], TIN["tela_blu"], TIN["stoffa_verde"]][int(RR.integers(0, 3))]
    def tela(P, N, c, i):
        if TELO == "a_righe_tinto" and i % 2 == 0: c = mescola(c, np.ones(len(P)), RIGA, 0.9)
        if SBIAD:            # sopra al sole sbiadisce, sotto resta il colore
            c = mescola(c, (N[:, 2] > 0.3) * (0.6 + 0.4 * smooth(y1t, y0t, P[:, 1])), TIN["lenzuolo"], 0.22 * SBIAD)
        c = mescola(c, smooth(0.4, 0.9, rumore(P, 18, 3, 81)), TIN["tela_scura"], 0.08)
        u = (P[:, 0] - x0t) / pw - i
        c = mescola(c, ((u < 0.015) | (u > 0.985)).astype(float), TIN["tela_scura"], 0.6)      # cuciture
        if RUGG: c = mescola(c, np.min([np.hypot(P[:, 0] - x, P[:, 1] - (y0t + 0.06)) for x in XPALI], axis=0) < 0.05 + 0.06 * rumore(P, 20, 2, 82) * 0, FER["ruggine"], 0.5 * RUGG) if False else c
        return c
    for i in range(PAN):
        ua, ub = x0t + i * pw - (0.008 if i else 0), x0t + (i + 1) * pw + (0.008 if i < PAN - 1 else 0)
        vs = np.arange(y0t, y1t + 1e-6, 0.012); cuc = [x0t + j * pw for j in (i, i + 1)]
        us = np.unique(np.round(np.r_[np.linspace(ua, ub, max(3, int((ub - ua) / 0.012) + 1)), cuc], 6))
        sopra = 0.001 * (i % 2)                                                   # i teli si sovrappongono alla cucitura
        def fz(X, Y, i=i, sopra=sopra):
            z = zt_base(Y) - sacca(X, Y) + sopra
            if STRAPPO and i in (k_str - 1, k_str):     # lungo la cucitura aperta il lembo del telo di destra pende e si arriccia
                xs = x0t + k_str * pw; v = (Y - y0t) / (y1t - y0t); dentro = smooth(0.0, 0.05, v - v_a) * smooth(0.0, 0.05, v_b - v)
                if i == k_str:
                    d = X - xs; z = z - dentro * STRAPPO * (0.13 * smooth(0.16, 0.0, d) ** 1.6 + 0.01 * np.sin(Y * 40) * smooth(0.06, 0.0, d))
                else:
                    d = xs - X; z = z - dentro * STRAPPO * 0.02 * smooth(0.05, 0.0, d)
            return z
        def fxy(U, V, i=i):
            if not (STRAPPO and i in (k_str - 1, k_str)): return U, V
            xs = x0t + k_str * pw; v = (V - y0t) / (y1t - y0t); dentro = smooth(0.0, 0.05, v - v_a) * smooth(0.0, 0.05, v_b - v)
            if i == k_str: return U + dentro * STRAPPO * 0.03 * smooth(0.12, 0.0, U - xs), V
            return U - dentro * STRAPPO * 0.012 * smooth(0.05, 0.0, xs - U), V
        bm = griglia(us, vs, fz, fxy)
        nm = oggetto(f"telo_{i + 1}", bm, TC, foglio=0.0025, extra=lambda P, N, c, i=i: tela(P, N, c, i)); TESSUTI.append(nm)
        unisci(nm, "telo_*")
        if i in (0, PAN - 1) or RIBALTA: unisci(nm, PALI)
    if RIBALTA:
        for i in range(PAN): unisci(f"telo_{i + 1}", "facciata_*")
        legno.UNIONI[:] = [(p, [a for a in al if a != PALI or p.startswith("telo_1") or p.startswith(f"telo_{PAN}")]) for p, al in legno.UNIONI]
    # pendaglio davanti (balza a lingue) cucito al bordo del telo
    zf = zt_base(y0t); xs_ = np.arange(x0t, x1t + 1e-6, 0.012); hz = np.arange(0, 0.2 + 1e-6, 0.012)
    def fzb(X, Y): return np.zeros_like(X)
    bm = bmesh.new(); VV = []
    for x in xs_:
        lingua = 0.16 + 0.05 * math.cos((x - x0t) / 0.18 * 2 * math.pi)
        z_top = zf - float(sacca(np.array([x]), np.array([y0t]))[0])
        VV.append([bm.verts.new((x, y0t - 0.002 + 0.01 * h, z_top - h * lingua / 0.2)) for h in hz])
    for a in range(len(xs_) - 1):
        for b in range(len(hz) - 1): bm.faces.new((VV[a][b], VV[a + 1][b], VV[a + 1][b + 1], VV[a][b + 1]))
    bm.normal_update()
    nm = oggetto("balza", bm, TC, foglio=0.0025, extra=lambda P, N, c: mescola(tela(P, N, c, 1), smooth(0.03, 0.0, np.abs(P[:, 2] - (zf - 0.005))), TIN["tela_scura"], 0.6)); TESSUTI.append(nm)
    unisci(nm, "telo_*")
    if TOPPA:     # pezza d'altro tessuto cucita sopra, con i punti scuri lungo il bordo
        cx, cy = x0t + (x1t - x0t) * float(RR.uniform(0.25, 0.75)), y0t + (y1t - y0t) * float(RR.uniform(0.3, 0.7))
        i_t = int((cx - x0t) // pw); i_t = min(PAN - 1, i_t)
        if STRAPPO and i_t in (k_str - 1, k_str): cx = x0t + (k_str + (1.5 if k_str < PAN - 1 else -1.5)) * pw if PAN > 2 else cx; i_t = min(PAN - 1, max(0, int((cx - x0t) // pw)))
        wx, wy = 0.13 * TOPPA + 0.06, 0.1 * TOPPA + 0.05
        us = np.arange(cx - wx, cx + wx + 1e-6, 0.008); vs = np.arange(cy - wy, cy + wy + 1e-6, 0.008)
        bm = griglia(us, vs, lambda X, Y: zt_base(Y) - sacca(X, Y) + 0.0015 * (i_t % 2) + 0.0035,
                     lambda U, V: (U + 0.006 * np.sin(V * 50), V + 0.006 * np.sin(U * 45)))
        def punti(P, N, c, cx=cx, cy=cy, wx=wx, wy=wy):
            b = np.minimum(wx - np.abs(P[:, 0] - cx), wy - np.abs(P[:, 1] - cy))
            return mescola(c, ((b < 0.012) & (np.sin((P[:, 0] + P[:, 1]) * 260) > 0.3)).astype(float), TIN["corda"] * 0.5, 0.9)
        nm = oggetto("toppa", bm, (TC * 0.55 + (TIN["juta"] if TELO != "canapa_grezza" else TIN["lino_grezzo"]) * 0.45) * 0.92, foglio=0.002, extra=punti); TESSUTI.append(nm)
        unisci(nm, f"telo_{i_t + 1}")
        difetto("toppa", "pezza d'altro tessuto cucita sul telo a punti larghi", R.dati["segni"]["toppa"]["motivo"])
    if STRAPPO: difetto(f"telo_{k_str + 1}", "la cucitura fra due teli si è aperta: il lembo pende e lascia vedere il cielo", R.dati["segni"]["strappo_cucitura"]["motivo"])
    if SBIAD: difetto("telo", "tela sbiadita sopra, più viva sotto e nelle pieghe", R.dati["segni"]["telo_sbiadito"]["motivo"])
    # corde: due pali → il bordo davanti va legato a due picchetti; quattro pali → controventi dai pali davanti
    corde = []
    if not (NP == 4 or RIBALTA):
        for x in XPALI: corde.append(((x, y0t, zt_base(y0t) - float(sacca(np.array([x]), np.array([y0t]))[0]) - 0.002), (x * 1.08, y0t - 0.9)))
    elif not RIBALTA:
        for x in XPALI: corde.append(((x, YPF, z0t - 0.05), (x * 1.15 + math.copysign(0.1, x), y0t - 0.8)))
    else:
        for x in XPALI: corde.append(((x, y0t + 0.06, z0t - 0.05), (x * 1.1, y0t - 0.7)))
    for k, (a, (gx, gy)) in enumerate(corde):
        g = np.array([gx + 0.023, gy - 0.023, zq(gx, gy) + 0.06]); a = np.array(a); pts = [a + (g - a) * t - np.array([0, 0, 0.04 * math.sin(math.pi * t)]) for t in np.linspace(0, 1, 40)]
        nm = oggetto(f"corda_{k + 1}", tubo(pts, 0.004, 6), TIN["corda"], vox=0.002); unisci(nm, "telo_*" if not (NP == 4 or RIBALTA) else PALI)
        bm = asta([(gx, gy, zq(gx, gy) - 0.08), (gx + 0.03, gy - 0.03, zq(gx, gy) + 0.1)], 0.03, 0.03)
        legno_(f"picchetto_{k + 1}", bm, 2, vox=0.003); unisci(f"corda_{k + 1}", f"picchetto_{k + 1}")
        impronta(f"impronta_picchetto_{k + 1}", gx, gy, 0.04, 0.04, f"picchetto_{k + 1}")
        estendi(gx - 0.3, gx + 0.3, gy - 0.3, gy)
    difetto("riparo", f"telo di {TELO.replace('_', ' ')} a {PAN} teli cuciti su {NP if not RIBALTA else 2} pali, con la balza a lingue davanti e le corde ai picchetti", "riparo della scheda delle variabili")

if RIP == "tettoia_di_assi" and not RIBALTA:
    ang = math.radians(R.misura("falda_tettoia")); SP = R.misura("sporto_tettoia")
    ya, yb = -D / 2 - SP, D / 2 + 0.12; zfr = HT; zre = HT + (yb - ya) * math.tan(ang)
    XPT = [-L / 2 - 0.06, L / 2 + 0.06]
    if SOST == "pali_infissi":
        PT = "palo_*"; yfp, yrp = -D / 2 - 0.035, D / 2 + 0.035
    else:
        PT = "ritto_*"; yfp, yrp = -D / 2 + 0.02, D / 2 + 0.06
        for k, (x, y) in enumerate([(x, yfp) for x in XPT] + [(x, yrp) for x in XPT]):
            zt = zfr + (y - ya) * math.tan(ang) - 0.09
            nm = legno_(f"ritto_{k + 1}", asta([(x, y, zq(x, y) - 0.05), (x, y, zt + 0.004)], 0.08, 0.08), 2, extra=palo_scorza)
            impronta(f"impronta_ritto_{k + 1}", x, y, 0.06, 0.06, nm)
    def z_sotto(y): return zfr + (y - ya) * math.tan(ang)                 # faccia sotto delle assi della falda
    for k, y in enumerate((yfp, yrp)):     # arcarecci lungo X sopra i ritti, le assi ci appoggiano sopra
        zt = z_sotto(y)
        nm = legno_(f"arcareccio_{k + 1}", scatola(-L / 2 - 0.2, L / 2 + 0.2, y - 0.04, y + 0.04, zt - 0.09, zt + 0.003), 0); unisci(nm, PT)
    if SOST == "pali_infissi":     # i pali si tagliano sotto gli arcarecci
        for L_ in legno.LAVORI:
            if L_["o"].name.startswith("palo_"):
                y_ = yfp if L_["o"].name in ("palo_1", "palo_2") else yrp; zt = z_sotto(y_) - 0.09 + 0.004
                L_["locale"] = (lambda zt, f0=L_["locale"]: (lambda P, N: np.c_[P[:, 0], P[:, 1], np.minimum(P[:, 2], zt)]))(zt)
    na = max(4, int((L + 0.5) / 0.24)); xs = np.linspace(-L / 2 - 0.25, L / 2 + 0.25, na + 1)
    for k in range(na):          # assi della falda dal davanti al dietro, larghezze un poco diverse, appoggiate agli arcarecci
        xa, xb = xs[k] + 0.003, xs[k + 1] - 0.003; dz = 0.004 * (k % 2)
        a0 = np.array([0, ya, zfr + dz]); a1 = np.array([0, yb, zre + dz])
        nn = np.array([0, -math.sin(ang), math.cos(ang)])
        def fpos(P, xa=xa, xb=xb, a0=a0, a1=a1):
            return P
        P4 = [(xa, ya, zfr + dz), (xb, ya, zfr + dz), (xb, yb, zre + dz), (xa, yb, zre + dz)]
        bm = bmesh.new(); A = [bm.verts.new(p) for p in P4]; B = [bm.verts.new(tuple(np.array(p) + nn * 0.022)) for p in P4]
        bm.faces.new(A[::-1]); bm.faces.new(B)
        for i in range(4): bm.faces.new((A[i], A[(i + 1) % 4], B[(i + 1) % 4], B[i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        def _ing(P, N, c):          # assi all'aperto: ingrigite sopra (USU-L01), muschio verso la gronda
            c = mescola(c, (N[:, 2] > 0.5).astype(float), TIN["legno_grigio"], 0.55)
            return mescola(c, smooth(ya + 0.25, ya, P[:, 1]) * smooth(0.5, 0.85, rumore(P, 9, 3, 90)), TIN["muschio"], 0.4)
        nm = legno_(f"tettoia_asse_{k + 1}", bm, 1, extra=_ing, vox=0.0045); unisci(nm, "arcareccio_*")
    difetto("riparo", f"tettoia di {na} assi a una falda di {math.degrees(ang):.0f}°, sporge {SP:.2f} m verso chi compra; assi ingrigite sopra", "riparo della scheda delle variabili; legno all'aperto USU-L01")

if RIBALTA and RIP == "tettoia_di_assi":     # anta di sopra incernierata all'architrave e puntellata in fuori (sporto)
    a = math.radians(28); lo = min(0.9, D + 0.2); n_ = 3
    for k in range(n_):
        xa = -L / 2 + k * L / n_ + 0.002; xb = -L / 2 + (k + 1) * L / n_ - 0.002
        y0_, z0_ = YW + 0.006, ZARCH + 0.18; y1_, z1_ = y0_ - lo * math.cos(a), z0_ + lo * math.sin(a)
        nn = np.array([0, math.sin(a), math.cos(a)]); P4 = [(xa, y0_, z0_), (xb, y0_, z0_), (xb, y1_, z1_), (xa, y1_, z1_)]
        bm = bmesh.new(); A = [bm.verts.new(p) for p in P4]; B = [bm.verts.new(tuple(np.array(p) - nn * 0.03)) for p in P4]
        bm.faces.new(A); bm.faces.new(B[::-1])
        for i in range(4): bm.faces.new((A[i], B[i], B[(i + 1) % 4], A[(i + 1) % 4]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        legno_(f"anta_alta_{k + 1}", bm, 1, vox=0.0045); unisci(f"anta_alta_{k + 1}", "facciata_architrave", "anta_alta_*")
    for k, sx in enumerate((-1, 1)):
        x = sx * (L / 2 - 0.15); yt = YW - 0.002 - lo * 0.85 * math.cos(a); zt = ZARCH + 0.18 + lo * 0.85 * math.sin(a) - 0.03
        nm = legno_(f"puntello_anta_{k + 1}", asta([(x, yt, zt), (x, -D / 2 + 0.08, ZP + 0.004 - 0.008)], 0.035, 0.035, tondo=True), 2, vox=0.003)
        unisci(nm, "anta_alta_*", "ribalta_*")
    difetto("riparo", "anta di sopra incernierata all'architrave, aperta in fuori a far da tettoia, puntellata sul ripiano", "riparo «tettoia di assi» reso come sporto della bottega")

# ---------------------------------------------------------------- merce
def cesta(nome, cx, cy, z0, r, h, manico=False, sotto=None):
    """Cesta di vimini aperta: parete a doppio guscio, orlo ritorto, trama a intreccio nei colori; torna la quota del fondo dentro."""
    prof = [(0, r * 0.82), (0.012, r * 0.86), (h * 0.5, r * 0.97), (h, r), (h + 0.014, r * 1.02), (h + 0.014, r * 0.95), (h * 0.5, r * 0.9), (0.02, r * 0.78), (0.02, 0.0)]
    bm = muovi(tornio(prof, lati=36), None, (cx, cy, z0 - 0.003))
    def vim(P, N, c, cx=cx, cy=cy):
        a = np.arctan2(P[:, 1] - cy, P[:, 0] - cx); tr = np.sin(a * 40 + (np.floor((P[:, 2] - z0) / 0.012) % 2) * math.pi) > 0
        c = mescola(c, tr.astype(float), TIN["vimini_scuro"], 0.45)
        return mescola(c, smooth(0.6, 0.9, rumore(P, 8, 3, 95)), TIN["vimini_grigio"], 0.3)
    oggetto(nome, bm, TIN["vimini"], vox=0.0032, extra=vim)
    if sotto: unisci(nome, sotto)
    if manico:
        pts = [(cx + r * 0.95 * math.cos(t), cy, z0 + h + 0.25 * r * 2 * math.sin(t)) for t in np.linspace(0, math.pi, 30)]
        oggetto(nome + "_manico", tubo(pts, 0.008, 8), TIN["vimini_scuro"], vox=0.0025); unisci(nome + "_manico", nome)
    return z0 + 0.017

def cassetta(nome, cx, cy, z0, w, d, h, sotto=None):
    """Cassetta a stecche con le fessure: fondo, quattro lati di due stecche, cantonali."""
    nomi = []
    legno_(f"{nome}_fondo", scatola(cx - w / 2, cx + w / 2, cy - d / 2, cy + d / 2, z0 - 0.003, z0 + 0.012), 0, vox=0.003)
    if sotto: unisci(f"{nome}_fondo", sotto)
    for s in range(2):
        za = z0 + 0.012 + s * (h - 0.012) / 2 + 0.003; zb = z0 + 0.012 + (s + 1) * (h - 0.012) / 2 - 0.003
        for lato, bb, asse in (("fr", (cx - w / 2, cx + w / 2, cy - d / 2, cy - d / 2 + 0.012), 0), ("re", (cx - w / 2, cx + w / 2, cy + d / 2 - 0.012, cy + d / 2), 0),
                               ("sx", (cx - w / 2, cx - w / 2 + 0.012, cy - d / 2 + 0.011, cy + d / 2 - 0.011), 1), ("dx", (cx + w / 2 - 0.012, cx + w / 2, cy - d / 2 + 0.011, cy + d / 2 - 0.011), 1)):
            legno_(f"{nome}_{lato}_{s + 1}", scatola(*bb, za, zb), asse, vox=0.003); unisci(f"{nome}_{lato}_{s + 1}", f"{nome}_cantone_*")
    for k, (x, y) in enumerate(((cx - w / 2 + 0.012, cy - d / 2 + 0.012), (cx + w / 2 - 0.012, cy - d / 2 + 0.012), (cx + w / 2 - 0.012, cy + d / 2 - 0.012), (cx - w / 2 + 0.012, cy + d / 2 - 0.012))):
        legno_(f"{nome}_cantone_{k + 1}", scatola(x - 0.011, x + 0.011, y - 0.011, y + 0.011, z0 + 0.008, z0 + h), 2, vox=0.003); unisci(f"{nome}_cantone_{k + 1}", f"{nome}_fondo")
    return z0 + 0.012

def sacco_aperto(nome, cx, cy, z0, r, h, sotto=None):
    """Sacco aperto col bordo arrotolato in giù: corpo a sacca, rotolo dell'orlo, la merce si vede dentro."""
    prof = [(0, r * 0.85), (0.02, r * 1.02), (h * 0.45, r * 1.08), (h * 0.85, r * 1.0), (h, r * 0.96), (h + 0.02, r * 1.06), (h + 0.035, r * 1.0), (h + 0.03, r * 0.9), (h * 0.8, r * 0.86), (0.02, r * 0.8), (0.02, 0)]
    bm = muovi(tornio(prof, lati=32), None, (cx, cy, z0 - 0.004))
    def tela(P, N, c):
        c = mescola(c, (np.abs(np.sin(P[:, 2] * 900)) < 0.25).astype(float) * 0.5, TIN["canapa_scura"], 0.3)
        return mescola(c, smooth(0.0, 0.08, -(P[:, 2] - z0 - 0.1)), TIN["fango"], 0.3)
    nm = oggetto(nome, bm, TIN["sacco"], vox=0.004, extra=tela, locale=lambda P, N: P + N * (0.008 * rumore(P, 9, 3, 96) * smooth(z0 + h, z0, P[:, 2]))[:, None])
    TESSUTI.append(nm)
    if sotto: unisci(nm, sotto)
    return z0 + 0.017

RIEMPI = {}          # vano del contenitore in cui si ammucchia: {"tondo": bool, "h": altezza dell'orlo sopra il fondo}
def mucchio(cx, cy, z0, w, d, r, n_max=60, strati=4, rr=None):
    """Centri di sfere di raggio r ammucchiate in un vano w×d dal fondo z0. Sul piano: strato pieno, poi strati sfalsati
    e più stretti (cupola). Dentro un contenitore (RIEMPI): pieno fino all'orlo, poi la cupola sopra l'orlo, come al mercato."""
    rr = rr or RR; out = []; h_or = RIEMPI.get("h"); tondo = RIEMPI.get("tondo", False)
    if h_or is not None: strati = int(h_or / (r * 1.45)) + 3; n_max = max(n_max, 400)
    for s in range(strati):
        zc = z0 + r * 0.95 + s * r * 1.45
        sopra = 0 if h_or is None else max(0.0, zc - (z0 + h_or))
        stringi = (2 * r * s * 0.9) if h_or is None else 2.2 * sopra + 2 * r * 0.9 * (sopra > 0)
        ww, dd = w - stringi, d - stringi
        kx = int(ww / (2 * r)); ky = int(dd / (2 * r))
        if kx < 1 or ky < 1: break
        off = 0.5 * r * (s % 2)
        for i in range(kx):
            for j in range(ky):
                x = cx - (kx - 1) * r + 2 * r * i + off + rr.uniform(-0.2, 0.2) * r; y = cy - (ky - 1) * r + 2 * r * j + off + rr.uniform(-0.2, 0.2) * r
                if tondo and math.hypot(x - cx, y - cy) > ww / 2 - r * 0.6: continue
                out.append((x, y, zc + rr.uniform(-0.12, 0.0) * r))
                if len(out) >= n_max: return out
    return out or [(cx, cy, z0 + r * 0.95)]        # vano più stretto di un pezzo: uno solo, al centro

PRODOTTI = {
    "verdura_e_frutta": ["cavoli", "mele", "cipolle", "porri", "rape", "pere"],
    "pani": ["pani_tondi", "filoni", "ciambelle", "pani_tondi"],
    "stoffe": ["pezze_piegate", "rotoli", "pezze_piegate"],
    "vasellame": ["brocche", "scodelle", "pentole", "piatti"],
    "pesce": ["pesci_grandi", "aringhe", "pesci_grandi"],
    "carne": ["tagli", "ceppo", "salsicce"],
    "formaggi_e_uova": ["forme", "uova", "caciotte"],
    "attrezzi_e_ferri": ["ferri_di_cavallo", "coltelli", "falcetti", "chiodi"],
    "gabbie_di_animali": ["gabbia_tonda", "gabbia_a_cassetta", "gabbia_tonda"],
}[MER]

def prodotto(tipo, nome, cx, cy, z0, w, d, sotto):
    """Costruisce un prodotto (mucchio, pila, fila) nel vano w×d con fondo z0, unito a «sotto». Torna l'altezza raggiunta."""
    rr = np.random.default_rng(abs(hash(nome)) % 1000 + SEME_P * 31) if False else np.random.default_rng(sum(map(ord, nome)) + SEME_P * 31)
    if tipo == "cavoli":
        cs = mucchio(cx, cy, z0, w, d, 0.075, n_max=14, strati=3, rr=rr)
        bm = fondi([sfera(c, 0.078, (1, 1, 0.82), 3) for c in cs])
        def fog(P, N, c):   # foglie esterne più scure con le nervature chiare
            c = mescola(c, smooth(0.2, 0.7, rumore(P, 22, 3, 97)), TIN["cavolo_scuro"], 0.6)
            return mescola(c, (np.abs(np.sin(np.arctan2(P[:, 1], P[:, 0]) * 14 + P[:, 2] * 40)) < 0.08).astype(float), TIN["porro_bianco"], 0.4)
        oggetto(nome, bm, TIN["cavolo"], vox=0.0035, extra=fog, locale=lambda P, N: P + N * (0.009 * np.abs(np.sin(P[:, 0] * 70) * np.sin(P[:, 1] * 60 + P[:, 2] * 50)) + 0.004 * rumore(P, 30, 3, 98))[:, None])
        unisci(nome, sotto); return 0.13
    if tipo in ("mele", "pere", "rape", "cipolle"):
        r = {"mele": 0.036, "pere": 0.034, "rape": 0.042, "cipolle": 0.034}[tipo]
        cs = mucchio(cx, cy, z0, w, d, r, n_max=110, strati=4, rr=rr); bms = []
        for c in cs:
            if tipo == "mele": prof = [(0, 0.004), (0.006, r * 0.75), (r * 0.7, r * 1.02), (r * 1.5, r * 0.8), (r * 1.68, r * 0.25), (r * 1.62, 0.003)]
            elif tipo == "pere": prof = [(0, 0.004), (0.008, r * 0.8), (r * 0.8, r * 1.0), (r * 1.6, r * 0.55), (r * 2.2, r * 0.35), (r * 2.45, r * 0.12), (r * 2.6, 0.002)]
            elif tipo == "rape": prof = [(0, 0.001), (r * 0.3, r * 0.35), (r * 0.9, r * 0.95), (r * 1.5, r * 0.9), (r * 1.85, r * 0.35), (r * 2.1, r * 0.08), (r * 2.4, 0.002)]
            else: prof = [(0, 0.002), (r * 0.25, r * 0.6), (r * 0.9, r * 1.0), (r * 1.5, r * 0.65), (r * 2.0, r * 0.15), (r * 2.4, 0.002)]
            b = tornio(prof, lati=12); M = np.eye(3)
            if tipo in ("pere", "rape", "cipolle"):     # coricate in direzioni diverse
                a = rr.uniform(0, 2 * math.pi); t = rr.uniform(1.1, 1.6) if tipo != "rape" else rr.uniform(0.0, 1.4)
                M = rot_z(a) @ np.array([[1, 0, 0], [0, math.cos(t), -math.sin(t)], [0, math.sin(t), math.cos(t)]])
            muovi(b, M); zmin = min(v.co.z for v in b.verts)
            muovi(b, None, (c[0], c[1], c[2] - r * 0.95 - zmin - 0.002)); bms.append(b)
        col = {"mele": TIN["mela"], "pere": TIN["pera"], "rape": TIN["rapa"], "cipolle": TIN["cipolla"]}[tipo]
        def ext(P, N, c, tipo=tipo):
            if tipo == "mele": c = mescola(c, smooth(0.35, 0.65, rumore(P, 14, 2, 99)), TIN["mela_gialla"], 0.7)
            if tipo == "rape": c = mescola(c, smooth(0.0, 0.6, rumore(P, 18, 2, 100)) * (N[:, 2] > -0.2), TIN["rapa_viola"], 0.65)
            if tipo == "cipolle": c = mescola(c, (np.abs(np.sin(np.arctan2(P[:, 1], P[:, 0]) * 9)) < 0.15).astype(float), TIN["cipolla_chiara"], 0.5)
            return c
        oggetto(nome, fondi(bms), col, vox=0.0028, extra=ext); unisci(nome, sotto); return 0.1
    if tipo == "porri":
        n = int(np.clip(w / 0.07, 2, 5)); bms = []
        for k in range(n):         # mazzi di porri coricati, legati con un vimine
            y = cy - d / 2 + 0.06 + (d - 0.12) * (k + 0.5) / n
            for j in range(6):
                dy = 0.014 * math.cos(j * 1.1); dz = 0.014 * math.sin(j * 1.1) + 0.016
                b = tubo([(cx - w / 2 + 0.03 + 0.01 * j, y + dy, z0 + dz), (cx + 0.05, y + dy * 1.1, z0 + dz), (cx + w / 2 - 0.02, y + dy * 2.2, z0 + dz + 0.01 * (j % 2))], 0.012, 8); bms.append(b)
        oggetto(nome, fondi(bms), TIN["porro_bianco"], vox=0.003,
                extra=lambda P, N, c: mescola(c, smooth(cx - w * 0.05, cx + w * 0.2, P[:, 0]), TIN["porro_verde"], 0.95)); unisci(nome, sotto); return 0.05
    if tipo in ("pani_tondi", "filoni", "ciambelle"):
        bms = []; r = min(0.075, max(0.04, min(w, d) / 2 - 0.004)) if tipo == "pani_tondi" else 0.06
        if tipo == "pani_tondi":
            _rp = dict(RIEMPI); RIEMPI.clear(); cs = mucchio(cx, cy, z0, w, d, r, n_max=8, strati=1, rr=rr); RIEMPI.update(_rp)
        elif tipo == "filoni": cs = [(cx, cy - d / 2 + 0.06 + k * 0.1, z0) for k in range(max(1, int((d - 0.06) / 0.1)))] if d > 0.12 else [(cx, cy, z0)]
        else: cs = [(cx - w / 4 + (w / 2) * (k % 2), cy - d / 4 + (d / 2) * (k // 2), z0) for k in range(4)]
        for c in cs:
            if tipo == "pani_tondi": b = tornio([(0, 0.0), (0.004, r * 0.9), (0.02, r), (0.05, r * 0.85), (0.075, r * 0.35), (0.08, 0.0)], lati=24); muovi(b, rot_z(rr.uniform(0, 3)), (c[0], c[1], c[2] - r * 0.95 + (0.0 if c[2] - r * 0.95 < z0 + 0.01 else 0.0)))
            elif tipo == "filoni":
                b = sfera((0, 0, 0), 1.0, (min(0.16, w * 0.45), 0.045, 0.04), 3); muovi(b, rot_z(rr.uniform(-0.15, 0.15)), (c[0], c[1], z0 + 0.036))
            else:
                th = np.linspace(0, 2 * math.pi, 40); pts = np.c_[c[0] + 0.07 * np.cos(th), c[1] + 0.07 * np.sin(th), z0 + 0.022 + 0 * th]; b = tubo(pts, 0.025, 10)
            bms.append(b)
        def crosta(P, N, c):
            c = mescola(c, smooth(-0.2, 0.8, N[:, 2]), TIN["crosta"], 0.7)
            if tipo == "pani_tondi": c = mescola(c, ((np.abs(((P[:, 0] + P[:, 1]) * 30) % 1 - 0.5) < 0.06) & (N[:, 2] > 0.6)).astype(float), TIN["farina"], 0.6)
            if tipo == "filoni": c = mescola(c, ((np.abs(((P[:, 0] * 1.0 + P[:, 1] * 0.6) * 22) % 1 - 0.5) < 0.07) & (N[:, 2] > 0.6)).astype(float), TIN["pane"], 0.9)
            return mescola(c, smooth(0.7, 0.95, rumore(P, 40, 2, 101)), TIN["farina"], 0.5)
        oggetto(nome, fondi(bms), TIN["pane"], vox=0.003, extra=crosta,
                locale=lambda P, N: P - N * (0.004 * ((np.abs(((P[:, 0] + P[:, 1]) * 30) % 1 - 0.5) < 0.05) * (N[:, 2] > 0.6)))[:, None]); unisci(nome, sotto); return 0.08
    if tipo == "pezze_piegate":
        cols = [TIN["tela_rossa"], TIN["tela_blu"], TIN["stoffa_verde"], TIN["lana_grezza"], TIN["lino_grezzo"], TIN["stoffa_gialla"], TIN["stoffa_bruna"]]
        n_p = 2 if w > 0.5 else 1; hmax = 0
        for p in range(n_p):
            x = cx - w / 4 + (w / 2) * p if n_p == 2 else cx; z = z0 - 0.002; k_ = int(rr.integers(3, 7))
            for k in range(k_):
                hh = float(rr.uniform(0.025, 0.045)); ww = min(0.3, w / n_p - 0.03); dd = min(0.22, d - 0.04)
                b = scatola(-ww / 2, ww / 2, -dd / 2, dd / 2, 0, hh); muovi(b, rot_z(rr.uniform(-0.08, 0.08)), (x + rr.uniform(-0.01, 0.01), cy, z))
                col = cols[int(rr.integers(0, len(cols)))]
                nm = oggetto(f"{nome}_{p + 1}_{k + 1}", b, col, vox=0.003, smusso=0.008,
                             extra=lambda P, N, c, z=z, hh=hh: c * (1 - 0.3 * ((np.abs(((P[:, 2] - z) / hh) % 0.25 - 0.125) < 0.02) * (np.abs(N[:, 2]) < 0.5))[:, None]),
                             locale=lambda P, N: P + N * (0.002 * rumore(P, 25, 2, 102))[:, None])
                TESSUTI.append(nm); unisci(nm, sotto if k == 0 else f"{nome}_{p + 1}_{k}"); z += hh - 0.002
            hmax = max(hmax, z - z0)
        return hmax
    if tipo == "rotoli":
        cols = [TIN["tela_rossa"], TIN["tela_blu"], TIN["stoffa_verde"], TIN["lana_grezza"]]; n = max(1, int(d / 0.13)); h = 0
        for k in range(min(n, 3)):
            y = cy - d / 2 + 0.065 + k * 0.13; rr_ = 0.055
            b = muovi(tornio([(0, rr_ * 0.9), (0.01, rr_), (w - 0.04 - 0.01, rr_), (w - 0.04, rr_ * 0.9), (w - 0.04, 0.0)], lati=20), ZX, (cx - (w - 0.04) / 2, y, z0 + rr_ - 0.003))
            col = cols[int(rr.integers(0, len(cols)))]
            nm = oggetto(f"{nome}_{k + 1}", b, col, vox=0.003, extra=lambda P, N, c, y=y, z=z0 + rr_: c * (1 - 0.36 * ((np.abs(np.sin(np.hypot(P[:, 2] - z, P[:, 1] - y) * 300)) < 0.2) * (np.abs(N[:, 0]) > 0.7))[:, None]))
            TESSUTI.append(nm); unisci(nm, sotto)
        # una pezza srotolata che pende dal bordo del piano verso chi compra (la si mostra)
        if cy < 0.05:
            x0, x1 = cx - w / 2 + 0.05, cx + w / 2 - 0.05; yb = -D / 2
            def fz_(X, Y): return np.zeros_like(X)
            bm = bmesh.new(); VV = []
            for x in np.arange(x0, x1 + 1e-6, 0.01):
                row = []
                for s in np.arange(0, 0.25 + (ZP - 0.25) * 0.4 + 1e-6, 0.01):
                    if s < (cy - 0.065) - yb: p = (x, cy - 0.065 - s, z0 + 0.0025)
                    else:
                        t = s - ((cy - 0.065) - yb); p = (x, yb - 0.006 - 0.02 * math.sin(min(t, 0.3) * 5) + 0.004 * math.sin(x * 40) * t, z0 - t * 1.0)
                    row.append(bm.verts.new(p))
                VV.append(row)
            for a in range(len(VV) - 1):
                for b_ in range(len(VV[0]) - 1): bm.faces.new((VV[a][b_], VV[a + 1][b_], VV[a + 1][b_ + 1], VV[a][b_ + 1]))
            bm.normal_update()
            nm = oggetto(f"{nome}_srotolata", bm, cols[0], foglio=0.0025); TESSUTI.append(nm); unisci(nm, sotto)
        return 0.11
    if tipo in ("brocche", "scodelle", "pentole", "piatti"):
        cols = [TIN["terracotta"], TIN["ceramica_verde"], TIN["terracotta"] * 0.8]
        if tipo == "brocche": n = max(1, int(w / 0.15)); prof = [(0, 0.05), (0.01, 0.06), (0.1, 0.075), (0.18, 0.05), (0.22, 0.035), (0.26, 0.042), (0.265, 0.038), (0.03, 0.03), (0.03, 0.0)]
        elif tipo == "scodelle": n = max(1, int(w / 0.16)); prof = [(0, 0.04), (0.012, 0.05), (0.06, 0.075), (0.065, 0.077), (0.06, 0.07), (0.015, 0.042), (0.015, 0.0)]
        elif tipo == "pentole": n = max(1, int(w / 0.2)); prof = [(0, 0.05), (0.02, 0.08), (0.1, 0.095), (0.15, 0.085), (0.17, 0.09), (0.172, 0.085), (0.04, 0.07), (0.03, 0.0)]
        else: n = max(1, int(w / 0.22)); prof = [(0, 0.06), (0.005, 0.08), (0.02, 0.1), (0.024, 0.098), (0.012, 0.075), (0.012, 0.0)]
        hmax = 0
        for k in range(n):
            x = cx - w / 2 + w * (k + 0.5) / n; y = cy + rr.uniform(-0.03, 0.03); col = cols[int(rr.integers(0, len(cols)))]
            pila = int(rr.integers(2, 5)) if tipo in ("scodelle", "piatti") else 1; zz = z0 - 0.002
            for j in range(pila):
                b = muovi(tornio(prof, lati=24), None, (x, y, zz)); bms = [b]
                if tipo == "brocche":   # ansa
                    pts = [(x + 0.04 + 0.045 * math.sin(t), y, zz + 0.22 - 0.12 * t / math.pi) for t in np.linspace(0, math.pi, 16)]; bms.append(tubo(pts, 0.008, 8))
                if tipo == "pentole":   # due prese
                    for sx in (-1, 1): bms.append(muovi(tornio([(0, 0.012), (0.03, 0.012)], 8), ZX, (x + sx * 0.085 - (0.03 if sx > 0 else 0) + (0.0 if sx > 0 else 0), y, zz + 0.13)))
                def vetr(P, N, c, col=col):
                    if col is TIN["ceramica_verde"]: c = mescola(c, smooth(zz + 0.03, zz, P[:, 2]), TIN["terracotta"], 0.9)   # invetriata, piede nudo
                    return mescola(c, smooth(0.7, 0.95, rumore(P, 20, 2, 103)), TIN["polvere"], 0.3)
                nm = oggetto(f"{nome}_{k + 1}_{j + 1}", fondi(bms), col, vox=0.0025, extra=vetr)
                unisci(nm, sotto if j == 0 else f"{nome}_{k + 1}_{j}"); zz += (0.012 if tipo in ("scodelle", "piatti") else 0)
            hmax = max(hmax, prof[-3][0] + zz - z0)
        return hmax
    if tipo in ("pesci_grandi", "aringhe") and RIEMPI:     # aringhe ammucchiate nel contenitore, coricate in ogni verso
        cs = mucchio(cx, cy, z0, w, d, 0.024, n_max=160, rr=rr); bms = []; lun = 0.17
        for c in cs:
            xs = np.linspace(-lun / 2, lun / 2, 12); hh = lun * 0.18
            prof = [math.sin(math.pi * min(1, (x + lun / 2) / lun * 1.15)) ** 0.7 * (1 - 0.6 * max(0, (x + lun / 2) / lun - 0.75) / 0.25) + 0.1 for x in xs]
            b = sezioni([np.array([x, 0, 0]) for x in xs], [np.array([0, 0, 1.0])] * 12, [np.array([0, 1.0, 0])] * 12, [hh * q * 0.55 for q in prof], [hh * q for q in prof], tondo=True, n_t=10)
            t = rr.uniform(-0.5, 0.5); M = rot_z(rr.uniform(0, 2 * math.pi)) @ np.array([[1, 0, 0], [0, math.cos(t), -math.sin(t)], [0, math.sin(t), math.cos(t)]])
            bms.append(muovi(b, M, (c[0], c[1], c[2] - 0.024 * 0.95 + hh * 0.3 - 0.002)))
        def squame_h(P, N, c):
            c = mescola(c, smooth(0.0, 0.9, N[:, 2]), TIN["pesce_dorso"], 0.75)
            return mescola(c, smooth(0.6, 0.95, rumore(P, 30, 2, 125)), TIN["sale"], 0.5)
        oggetto(nome, fondi(bms), TIN["aringa"], vox=0.002, extra=squame_h); unisci(nome, sotto); return 0.08
    if tipo in ("pesci_grandi", "aringhe"):
        # letto di foglie larghe sotto il pesce (la scheda: pesce su piano nudo o foglie)
        fo = sfera((cx, cy, z0 + 0.001), 1.0, (w / 2 - 0.01, d / 2 - 0.01, 0.006), 3)
        oggetto(f"{nome}_foglie", fo, TIN["foglia_larga"], vox=0.003, extra=lambda P, N, c: mescola(c, (np.abs(np.sin(P[:, 0] * 60 + P[:, 1] * 40)) < 0.1).astype(float), TIN["cavolo"], 0.5),
                locale=lambda P, N: P + N * (0.002 * rumore(P, 25, 2, 104))[:, None]); unisci(f"{nome}_foglie", sotto)
        n = max(1, int(d / (0.09 if tipo == "pesci_grandi" else 0.045))); lun = min(w - 0.04, 0.42 if tipo == "pesci_grandi" else 0.2); bms = []
        for k in range(n):
            y = cy - d / 2 + 0.05 + (d - 0.1) * (k + 0.5) / n if n > 1 else cy; s = 1 if k % 2 else -1
            xs = np.linspace(-lun / 2, lun / 2, 18); hh = lun * (0.22 if tipo == "pesci_grandi" else 0.18)
            cent = [np.array([cx + x * s, y, z0 + 0.008 + hh * 0.5 * 0.55]) for x in xs]
            prof = [math.sin(math.pi * min(1, (x + lun / 2) / lun * 1.15)) ** 0.7 * (1 - 0.65 * max(0, (x + lun / 2) / lun - 0.75) / 0.25) + 0.08 for x in xs]
            bms.append(sezioni(cent, [np.array([0, 0, 1.0])] * 18, [np.array([0, 1.0, 0])] * 18, [hh * p * 0.55 for p in prof], [hh * p for p in prof], tondo=True, n_t=12))
            coda = [(cx + s * (lun / 2 - 0.01), y - 0.0, z0 + 0.008 + 0.003), (cx + s * (lun / 2 + lun * 0.12), y, z0 + 0.008)]
            bm_c = bmesh.new(); A = [bm_c.verts.new(p) for p in [(cx + s * (lun / 2 - 0.02), y - hh * 0.1, z0 + 0.007), (cx + s * (lun / 2 + lun * 0.14), y - hh * 0.55, z0 + 0.006), (cx + s * (lun / 2 + lun * 0.1), y, z0 + 0.007), (cx + s * (lun / 2 + lun * 0.14), y + hh * 0.55, z0 + 0.006), (cx + s * (lun / 2 - 0.02), y + hh * 0.1, z0 + 0.007)]]
            B = [bm_c.verts.new((v.co.x, v.co.y, v.co.z + 0.006)) for v in A]
            bm_c.faces.new(A); bm_c.faces.new(B[::-1])
            for i in range(5): bm_c.faces.new((A[i], A[(i + 1) % 5], B[(i + 1) % 5], B[i]))
            bmesh.ops.recalc_face_normals(bm_c, faces=bm_c.faces); bms.append(bm_c)
        def squame(P, N, c):
            c = mescola(c, smooth(0.0, 0.9, -N[:, 1] * 0 + N[:, 2]), TIN["pesce_dorso"], 0.8)
            c = mescola(c, smooth(0.2, -0.6, N[:, 2]), TIN["pesce_ventre"], 0.6)
            return mescola(c, (np.abs(np.sin(P[:, 0] * 300) * np.sin(P[:, 1] * 300)) < 0.15).astype(float), TIN["pesce_dorso"] * 0.7, 0.3)
        oggetto(nome, fondi(bms), TIN["pesce"] if tipo == "pesci_grandi" else TIN["aringa"], vox=0.0022, extra=squame); unisci(nome, f"{nome}_foglie"); return 0.06
    if tipo == "tagli":
        bms = []
        for k in range(max(2, int(w / 0.14))):
            x = cx - w / 2 + 0.08 + k * 0.14; y = cy + rr.uniform(-d / 5, d / 5)
            b = sfera((x, y, z0 + 0.028), 1.0, (0.06, 0.045, 0.032), 3); bms.append(b)
        def carne(P, N, c):
            c = mescola(c, (np.abs(np.sin(P[:, 0] * 90 + 4 * rumore(P, 8, 2, 105))) < 0.18).astype(float), TIN["grasso"], 0.85)
            return mescola(c, smooth(0.3, 0.9, rumore(P, 14, 3, 106)), TIN["carne_scura"], 0.4)
        oggetto(nome, fondi(bms), TIN["carne_cruda"], vox=0.003, extra=carne, locale=lambda P, N: P + N * (0.006 * rumore(P, 18, 3, 107))[:, None]); unisci(nome, sotto); return 0.06
    if tipo == "ceppo":
        rk = min(0.17, w / 2 - 0.02, d / 2 - 0.02)
        bm = muovi(tornio([(0, rk * 1.03), (0.02, rk), (0.2, rk * 1.02), (0.22, rk * 0.98), (0.22, 0.0)], lati=28), None, (cx, cy, z0 - 0.003))
        def ceppo_c(P, N, c):
            c = mescola(c, (N[:, 2] < 0.7).astype(float), TIN["corteccia"], 0.9)
            top = (N[:, 2] > 0.7).astype(float); r_ = np.hypot(P[:, 0] - cx, P[:, 1] - cy)
            c = mescola(c, top * (np.abs(np.sin(r_ * 180)) < 0.25), COL["vena"], 0.4)
            return mescola(c, top * smooth(0.4, 0.8, rumore(P, 12, 3, 108)), TIN["sangue_secco"], 0.7)
        oggetto(nome, bm, TIN["legno_tagliato"], vox=0.0035, extra=ceppo_c, locale=lambda P, N: P - N * (0.006 * (N[:, 2] > 0.7) * smooth(0.0, 1.0, np.abs(rumore(P, 9, 3, 109))))[:, None])
        unisci(nome, sotto)
        # mannaia piantata nel ceppo
        zt = z0 + 0.22; bl = scatola(cx - 0.07, cx + 0.07, cy - 0.004, cy + 0.004, zt - 0.03, zt + 0.07)
        ferro(f"{nome}_mannaia", bl, vox=0.0018, extra=lambda P, N, c: mescola(c, smooth(zt - 0.02, zt - 0.03, P[:, 2]), FER["chiaro"], 0.8)); unisci(f"{nome}_mannaia", nome)
        legno_(f"{nome}_manico", asta([(cx + 0.06, cy, zt + 0.045), (cx + 0.24, cy - 0.04, zt + 0.07)], 0.025, 0.03, tondo=True), 0, vox=0.0025); unisci(f"{nome}_manico", f"{nome}_mannaia")
        return 0.3
    if tipo == "salsicce":   # filze di salsicce ammucchiate a spirale sul piano
        bms = []
        for k in range(2):
            th = np.linspace(0, 4 * math.pi, 120); rr_ = 0.03 + 0.012 * th
            pts = np.c_[cx - w / 4 + w / 2 * k + rr_ * np.cos(th) * min(1, w / 0.5), cy + rr_ * np.sin(th) * min(1, d / 0.4), z0 + 0.016 + 0 * th]
            b = tubo(pts, 0.016, 10)
            for v in b.verts:
                t = math.atan2(v.co.y - cy, v.co.x - (cx - w / 4 + w / 2 * k)); r_ = math.hypot(v.co.y - cy, v.co.x - (cx - w / 4 + w / 2 * k))
                v.co.z = z0 + 0.016 + (v.co.z - z0 - 0.016) * (0.55 + 0.45 * abs(math.sin(r_ * 90)))
            bms.append(b)
        oggetto(nome, fondi(bms), TIN["salume"], vox=0.0025, extra=lambda P, N, c: mescola(c, smooth(0.6, 0.9, rumore(P, 30, 2, 110)), TIN["grasso"], 0.4)); unisci(nome, sotto); return 0.04
    if tipo in ("forme", "caciotte"):
        r = 0.13 if tipo == "forme" else 0.05; hh = 0.08 if tipo == "forme" else 0.035; n = max(1, int(w / (2 * r + 0.02))); hmax = 0
        if tipo == "caciotte":
            fo = sfera((cx, cy, z0 + 0.001), 1.0, (w / 2 - 0.01, d / 2 - 0.01, 0.005), 3)
            oggetto(f"{nome}_foglie", fo, TIN["foglia_larga"], vox=0.003); unisci(f"{nome}_foglie", sotto); sotto = f"{nome}_foglie"
            cs = mucchio(cx, cy, z0 + 0.004, w - 0.03, d - 0.03, r, n_max=8, strati=1, rr=rr)
        else: cs = [(cx - w / 2 + w * (k + 0.5) / n, cy, z0 + r) for k in range(n)]
        for k, c in enumerate(cs):
            pila = int(rr.integers(1, 3)) if tipo == "forme" else 1; zz = (c[2] - r) - 0.002
            for j in range(pila):
                b = tornio([(0, r * 0.94), (hh * 0.15, r), (hh * 0.85, r), (hh, r * 0.94), (hh, 0.0)], lati=28); muovi(b, None, (c[0], c[1], zz))
                tagliata = tipo == "forme" and k == 0 and j == pila - 1
                def cro(P, N, c_, cc=c, zz=zz, tagliata=tagliata):
                    col = mescola(c_, np.ones(len(P)), TIN["crosta_formaggio"], 0.8 if tipo == "forme" else 0.1)
                    if tagliata: col = mescola(col, ((P[:, 0] - cc[0] > -0.004) & (P[:, 1] - cc[1] > -0.004)).astype(float), TIN["formaggio"], 0.95)
                    return col
                def spicchio(P, N, cc=c, tagliata=tagliata):     # forma tagliata: manca uno spicchio di un quarto
                    if not tagliata: return P
                    dx, dy = P[:, 0] - cc[0], P[:, 1] - cc[1]; q = (dx > 0) & (dy > 0)
                    m = np.minimum(dx, dy); P[q & (dx < dy), 0] = cc[0]; P[q & (dx >= dy), 1] = cc[1]; return P
                nm = oggetto(f"{nome}_{k + 1}_{j + 1}", b, TIN["formaggio_fresco"] if tipo == "caciotte" else TIN["formaggio"], vox=0.003, extra=cro, locale=lambda P, N, f=spicchio: f(P, N))
                unisci(nm, sotto if j == 0 else f"{nome}_{k + 1}_{j}"); zz += hh - 0.002
            hmax = max(hmax, zz - z0)
        return hmax
    if tipo == "uova":
        z1 = cesta(f"{nome}_cesta", cx, cy, z0, min(w, d) / 2 - 0.02, 0.09, manico=True, sotto=sotto)
        cs = mucchio(cx, cy, z1, min(w, d) - 0.1, min(w, d) - 0.1, 0.024, n_max=40, strati=3, rr=rr); bms = []
        for c in cs:
            b = sfera((0, 0, 0), 1.0, (0.021, 0.021, 0.028), 2); M = rot_z(rr.uniform(0, 3)) @ np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]]) if rr.random() < 0.6 else np.eye(3)
            bms.append(muovi(b, M, c))
        oggetto(nome, fondi(bms), TIN["uovo"], vox=0.0022, extra=lambda P, N, c: mescola(c, smooth(0.3, 0.7, rumore(P, 8, 2, 111)), TIN["uovo_bruno"], 0.7)); unisci(nome, f"{nome}_cesta"); return 0.15
    if tipo in ("ferri_di_cavallo", "coltelli", "falcetti"):
        bms = []; n = max(2, int(w / (0.1 if tipo != "falcetti" else 0.16)))
        for k in range(n):
            for j in range(2 if tipo != "falcetti" else 1):
                x = cx - w / 2 + w * (k + 0.5) / n; y = cy - d / 4 + (d / 2) * j + rr.uniform(-0.02, 0.02); a = rr.uniform(-0.3, 0.3)
                if tipo == "ferri_di_cavallo":
                    th = np.linspace(-0.25 * math.pi, 1.25 * math.pi, 30); pts = np.c_[0.055 * np.cos(th), 0.06 * np.sin(th), np.full(30, 0.006)]
                    b = asta(pts, 0.022, 0.009, passo=0.006)
                elif tipo == "coltelli":
                    b = fondi([scatola(-0.11, 0.0, -0.012, 0.012, 0.0, 0.004)])
                    for v in b.verts: v.co.y *= 0.45 + 0.55 * min(1, (v.co.x + 0.11) / 0.05) if v.co.y > 0 else 1.0
                else:
                    th = np.linspace(0, 1.2 * math.pi, 30); pts = np.c_[0.11 * np.cos(th) - 0.11, 0.11 * np.sin(th) * 0.8, np.full(30, 0.0025)]; b = asta(pts, 0.03, 0.004, w1=0.008, passo=0.006)
                muovi(b, rot_z(a), (x, y, z0 + 0.0005)); bms.append(b)
        ferro(nome, fondi(bms), vox=0.0016, extra=lambda P, N, c: mescola(c, smooth(0.6, 0.9, rumore(P, 30, 2, 112)), FER["chiaro"], 0.5)); unisci(nome, sotto)
        if tipo in ("coltelli", "falcetti"):     # manici di legno
            hb = []
            for k in range(n):
                for j in range(2 if tipo != "falcetti" else 1):
                    pass
            hb = []
            rr2 = np.random.default_rng(sum(map(ord, nome)) + SEME_P * 31)
            for k in range(n):
                for j in range(2 if tipo != "falcetti" else 1):
                    x = cx - w / 2 + w * (k + 0.5) / n; y = cy - d / 4 + (d / 2) * j + rr2.uniform(-0.02, 0.02); a = rr2.uniform(-0.3, 0.3)
                    hb.append(muovi(muovi(tornio([(0, 0.01), (0.09, 0.012), (0.1, 0.009)], lati=10), ZX, (-0.003, 0, 0.011)), rot_z(a), (x, y, z0)))
            legno_(f"{nome}_manici", fondi(hb), 0, vox=0.0022); unisci(f"{nome}_manici", nome)
        return 0.03
    if tipo == "chiodi":
        z1 = cassetta(f"{nome}_cassetta", cx, cy, z0, min(w, 0.3), min(d, 0.22), 0.08, sotto=sotto)
        bm = sfera((cx, cy, z1), 1.0, (min(w, 0.3) / 2 - 0.016, min(d, 0.22) / 2 - 0.016, 0.05), 3)
        ferro(nome, bm, vox=0.002, extra=lambda P, N, c: mescola(c, (np.abs(np.sin(P[:, 0] * 500) * np.sin(P[:, 1] * 470)) < 0.2).astype(float), FER["chiaro"], 0.6))
        legno.LAVORI[-1]["locale"] = lambda P, N: P + N * (0.003 * np.abs(np.sin(P[:, 0] * 400) * np.sin(P[:, 1] * 380)))[:, None]
        unisci(nome, f"{nome}_cassetta_fondo"); return 0.09
    if tipo in ("gabbia_tonda", "gabbia_a_cassetta"):
        hmax = 0; n = max(1, int(w / 0.34))
        for k in range(n):
            x = cx - w / 2 + w * (k + 0.5) / n; r = min(0.16, w / (2 * n) - 0.01, d / 2 - 0.01); pref = f"{nome}_{k + 1}"
            if tipo == "gabbia_tonda":
                h = r * 1.7; bms = []
                for j in range(14):       # costole di vimini dal cerchio di base alla cima
                    t = 2 * math.pi * j / 14; pts = [(x + r * math.cos(t) * math.cos(s), cy + r * math.sin(t) * math.cos(s), z0 + 0.01 + h * math.sin(s)) for s in np.linspace(0, math.pi / 2, 14)]
                    bms.append(tubo(pts, 0.004, 6))
                for zz in (0.01, h * 0.35, h * 0.7):
                    rz = r * math.cos(math.asin(min(1, zz / h))); th = np.linspace(0, 2 * math.pi, 60)
                    bms.append(tubo(np.c_[x + rz * np.cos(th), cy + rz * np.sin(th), z0 + 0.01 + zz + 0 * th], 0.006, 6))
                oggetto(pref, fondi(bms), TIN["vimini"], vox=0.002, extra=lambda P, N, c: mescola(c, smooth(0.5, 0.9, rumore(P, 10, 2, 113)), TIN["vimini_scuro"], 0.5))
                base = sfera((x, cy, z0 + 0.008), 1.0, (r * 1.01, r * 1.01, 0.016), 3)
                oggetto(pref + "_fondo", base, TIN["paglia"], vox=0.003, extra=lambda P, N, c: mescola(c, smooth(0.7, 0.9, rumore(P, 30, 2, 114)), TIN["piuma"], 0.8)); unisci(pref + "_fondo", sotto); unisci(pref, pref + "_fondo")
            else:
                h = r * 1.3; bms = []; xa, xb, ya, yb = x - r, x + r, cy - r * 0.8, cy + r * 0.8
                for (px, py) in ((xa, ya), (xb, ya), (xb, yb), (xa, yb)): bms.append(scatola(px - 0.012, px + 0.012, py - 0.012, py + 0.012, z0, z0 + h))
                legno_(pref + "_telaio", fondi(bms), 2, vox=0.0025); unisci(pref + "_telaio", sotto)
                bms = []
                for zz in (z0 + 0.012, z0 + h - 0.012):
                    for (p0, p1) in (((xa, ya), (xb, ya)), ((xb, ya), (xb, yb)), ((xb, yb), (xa, yb)), ((xa, yb), (xa, ya))):
                        bms.append(asta([(p0[0], p0[1], zz), (p1[0], p1[1], zz)], 0.02, 0.02))
                legno_(pref + "_correnti", fondi(bms), 0, vox=0.0025); unisci(pref + "_correnti", pref + "_telaio")
                bms = []
                for (p0, p1) in (((xa, ya), (xb, ya)), ((xb, ya), (xb, yb)), ((xb, yb), (xa, yb)), ((xa, yb), (xa, ya))):
                    for t in np.linspace(0.12, 0.88, 7):
                        px, py = p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t
                        bms.append(muovi(tornio([(0, 0.004), (h - 0.02, 0.004)], 6), None, (px, py, z0 + 0.01)))
                legno_(pref, fondi(bms), 2, vox=0.0018); unisci(pref, pref + "_correnti")
                base = scatola(xa + 0.01, xb - 0.01, ya + 0.01, yb - 0.01, z0 + 0.002, z0 + 0.018)
                oggetto(pref + "_fondo", base, TIN["paglia"], vox=0.003, extra=lambda P, N, c: mescola(c, smooth(0.7, 0.9, rumore(P, 30, 2, 115)), TIN["piuma"], 0.8),
                        locale=lambda P, N: P + N * (0.004 * rumore(P, 30, 3, 116))[:, None]); unisci(pref + "_fondo", pref + "_telaio", sotto)
            hmax = max(hmax, h)
        difetto(nome, "gabbie con la paglia e qualche piuma sul fondo (gli animali sono creature, si mettono a parte)", "merce «gabbie di animali» della scheda delle variabili")
        return hmax
    raise KeyError(tipo)

def esponi(x0, x1, y0, y1, z0, sotto, pref="merce"):
    """Divide il vano in file (Y) e banchi (X); a ogni banco un prodotto, in un contenitore o sul piano."""
    nf = R.scelta("file_merce") if (y1 - y0) > 0.5 else 1; nb = max(2, int((x1 - x0) / 0.5)); fatti = []
    rr = R.caso("esponi:" + pref)
    for f in range(nf):
        ya, yb = y0 + (y1 - y0) * f / nf, y0 + (y1 - y0) * (f + 1) / nf
        for b in range(nb):
            xa, xb = x0 + (x1 - x0) * b / nb, x0 + (x1 - x0) * (b + 1) / nb
            cx, cy, w, d = (xa + xb) / 2, (ya + yb) / 2, xb - xa - 0.04, yb - ya - 0.03
            tipo = PRODOTTI[(b + f * 2 + int(rr.integers(0, 2))) % len(PRODOTTI)]
            nome = f"{pref}_{f + 1}_{b + 1}_{tipo}"
            dentro = tipo in ("cavoli", "mele", "cipolle", "rape", "pere", "pani_tondi", "aringhe", "chiodi", "uova", "salsicce") and rr.random() < 0.7
            if tipo in ("uova", "chiodi"): dentro = False                  # hanno già il loro contenitore
            if tipo == "pani_tondi" and CON == "sacchi_aperti": dentro = False   # il pane non si espone nel sacco
            z_, sotto_ = z0, sotto
            if dentro and CON == "ceste":
                rc = min(w, d) / 2 - 0.005; hc = 0.15 if tipo != "pani_tondi" else 0.08; z_ = cesta(f"{nome}_cesta", cx, cy, z0, rc, hc, sotto=sotto); sotto_ = f"{nome}_cesta"
                w = d = 2 * rc * 0.84; RIEMPI.update(tondo=True, h=hc - 0.035)
            elif dentro and CON == "cassette":
                z_ = cassetta(f"{nome}_cassetta", cx, cy, z0, w, d, 0.11, sotto=sotto); sotto_ = f"{nome}_cassetta_fondo"; w -= 0.03; d -= 0.03; RIEMPI.update(tondo=False, h=0.07)
            elif dentro and CON == "sacchi_aperti":
                rc = min(w, d) / 2 - 0.01; z_ = sacco_aperto(f"{nome}_sacco", cx, cy, z0, rc, 0.22, sotto=sotto); sotto_ = f"{nome}_sacco"; w = d = 2 * rc * 0.8; RIEMPI.update(tondo=True, h=0.2)
            prodotto(tipo, nome, cx, cy, z_, w, d, sotto_); fatti.append(tipo); RIEMPI.clear()
            R_SC = {"mele": 0.036, "pere": 0.034, "rape": 0.042, "cipolle": 0.034, "cavoli": 0.075}
            if dentro and tipo in R_SC and rr.random() < 0.75:      # qualcuno è rotolato fuori o è messo davanti per mostrarlo
                r_ = R_SC[tipo]; a_ = float(rr.uniform(-2.4, -0.7)); rc_ = min(xb - xa, yb - ya) / 2
                xs_, ys_ = cx + (rc_ - r_ * 0.6) * math.cos(a_), cy + (rc_ - r_ * 0.6) * math.sin(a_)
                if abs(xs_) < L / 2 - r_ and ys_ > -D / 2 + r_ + 0.01:
                    prodotto(tipo, nome + "_sciolto", xs_, ys_, z0, 2.05 * r_, 2.05 * r_, sotto)
    return fatti

if A_TERRA: FATTI = esponi(-L / 2 + 0.06, L / 2 - 0.06, -D / 2 + 0.06, D / 2 - 0.06, ZP, APPOGGIO_PIANO)
elif CARRETTO: FATTI = esponi(-L / 2 + 0.05, L / 2 - 0.05, -D / 2 + 0.04, D / 2 - 0.04, ZP, APPOGGIO_PIANO)
else: FATTI = esponi(-L / 2 + 0.05, L / 2 - 0.05, -D / 2 + 0.04, D / 2 - 0.04, ZP, APPOGGIO_PIANO)
difetto("merce", f"{MER.replace('_', ' ')}: " + ", ".join(sorted(set(t.replace('_', ' ') for t in FATTI))) + (f" (in {CON.replace('_', ' ')})" if CON else ""), "merce e contenitori della scheda delle variabili")
if MER == "carne":    # carne appesa: a una pertica sotto il riparo, o a una rastrelliera propria
    if RIP in ("telo_su_pali", "tettoia_di_assi") and not RIBALTA:
        zr = (HT - 0.25) if RIP == "tettoia_di_assi" else (HT - 0.12 - SAC)
        sup = "ritto_*" if (RIP == "tettoia_di_assi" and SOST != "pali_infissi") else ("palo_telo_*" if RIP == "telo_su_pali" and SOST != "pali_infissi" else "palo_*")
        yr_ = -D / 2 + 0.02 if sup == "ritto_*" else (y0t + 0.06 if sup == "palo_telo_*" and NP == 4 else -D / 2 - 0.035)
        if sup == "palo_telo_*" and NP != 4: yr_ = y1t - 0.06
        xr0, xr1 = -L / 2 - 0.06, L / 2 + 0.06
    else:
        zr = ZP + 0.75; yr_ = D / 2 - 0.05 if not RIBALTA else -D / 2 + 0.06; xr0, xr1 = -L / 2 + 0.1, L / 2 - 0.1; sup = "rastrelliera_ritto_*"
        if RIBALTA: zr = min(zr, ZARCH - 0.05)
        for k, x in enumerate((xr0, xr1)):
            nm = legno_(f"rastrelliera_ritto_{k + 1}", asta([(x, yr_, ZP - 0.004), (x, yr_, zr + 0.04)], 0.04, 0.04), 2, vox=0.003); unisci(nm, APPOGGIO_PIANO)
    nm = legno_("pertica", asta([(xr0, yr_, zr), (xr1, yr_, zr)], 0.04, 0.04, tondo=True), 0, vox=0.003); unisci(nm, sup)
    rrh = R.caso("appesi"); n = max(2, int((xr1 - xr0) / 0.32))
    for k in range(n):
        x = xr0 + (xr1 - xr0) * (k + 0.5) / n; lg = 0.1 + 0.06 * rrh.random()
        g = [(x, yr_, zr + 0.022), (x + 0.02, yr_, zr + 0.01), (x + 0.012, yr_, zr - 0.025), (x, yr_, zr - lg)]
        ferro(f"gancio_{k + 1}", tubo(g, 0.004, 6), vox=0.0015); unisci(f"gancio_{k + 1}", "pertica")
        if k % 2 == 0:     # prosciutto o cosciotto appeso
            b = tornio([(0, 0.012), (0.03, 0.035), (0.12, 0.085), (0.24, 0.09), (0.3, 0.05), (0.32, 0.0)], lati=18); muovi(b, np.diag([1, 0.8, -1]), (x, yr_, zr - lg + 0.005))
            oggetto(f"appeso_{k + 1}", b, TIN["salume"], vox=0.003, extra=lambda P, N, c: mescola(c, smooth(0.4, 0.8, rumore(P, 9, 3, 117)), TIN["carne_scura"], 0.4), locale=lambda P, N: P + N * (0.005 * rumore(P, 10, 3, 118))[:, None])
        else:              # filza di salsicce a ghirlanda
            pts = [(x + 0.06 * math.sin(t * 2), yr_ + 0.01 * math.sin(t * 7), zr - lg + 0.004 - 0.25 * math.sin(t / 2)) for t in np.linspace(0, 2 * math.pi, 50)]
            b = tubo(pts, 0.014, 8)
            for v in b.verts: pass
            oggetto(f"appeso_{k + 1}", b, TIN["salume"], vox=0.0025)
        unisci(f"appeso_{k + 1}", f"gancio_{k + 1}")
    difetto("appesi", f"{n} ganci di ferro a una pertica: prosciutti e filze di salsicce appesi", "la carne si appende (miniature di macelleria del Tacuinum Sanitatis)")
if MER == "verdura_e_frutta" and (RIP != "nessuna" or RIBALTA):    # treccia di cipolle appesa al riparo
    if RIBALTA: ya_, za_, sup = YW + 0.006, ZARCH + 0.05, "facciata_architrave"; xa_ = -L / 2 + 0.2
    elif RIP == "tettoia_di_assi": ya_, za_, sup, xa_ = (-D / 2 - 0.035 if SOST == "pali_infissi" else -D / 2 + 0.02), HT - 0.12, "arcareccio_*", -L / 2 + 0.25
    else: ya_, za_, sup, xa_ = (YPF if (NP == 4 or SOST == "pali_infissi") else y1t - 0.06), z0t - 0.03 if (NP == 4 or SOST == "pali_infissi") else z1t - 0.03, ("palo_telo_*" if SOST != "pali_infissi" else "palo_*"), XPALI[0] + 0.035
    pts = [(xa_, ya_, za_ - t) for t in np.linspace(0, 0.45, 30)]
    oggetto("treccia_paglia", tubo(pts, 0.012, 8), TIN["paglia"], vox=0.0025); unisci("treccia_paglia", sup)
    bms = []
    for k, t in enumerate(np.linspace(0.05, 0.42, 9)):
        a = k * 2.4; c = (xa_ + 0.03 * math.cos(a), ya_ + 0.03 * math.sin(a), za_ - t)
        bms.append(muovi(tornio([(0, 0.002), (0.012, 0.022), (0.035, 0.034), (0.06, 0.02), (0.075, 0.002)], 12), np.diag([1, 1, -1]) @ np.eye(3), (c[0], c[1], c[2] + 0.04)))
    oggetto("treccia_cipolle", fondi(bms), TIN["cipolla"], vox=0.0025); unisci("treccia_cipolle", "treccia_paglia")
    difetto("treccia", "treccia di cipolle appesa al riparo", "merce appesa (Tacuinum Sanitatis)")

# ---------------------------------------------------------------- cose a terra: ceste e sacchi, carretto fermo
if ATE == "ceste_e_sacchi":
    yb_ = (D / 2 + 0.3) if not RIBALTA else -D / 2 - 0.35
    if A_TERRA: yb_ = D / 2 + 0.3
    pos = [(-L / 2 + 0.25, yb_), (L / 2 - 0.2, yb_ + 0.05)] if not RIBALTA else [(-L / 2 - 0.3, -D / 2 - 0.2), (L / 2 + 0.3, -D / 2 - 0.25)]
    for k, (x, y) in enumerate(pos):
        zg = zq(x, y)
        if k == 0:
            sacco_aperto(f"a_terra_sacco_{k + 1}", x, y, zg, 0.17, 0.42); z1 = zg + 0.42 - 0.06; impronta(f"impronta_a_terra_{k + 1}", x, y, 0.2, 0.2, f"a_terra_sacco_{k + 1}")
            bm = sfera((x, y, z1 + 0.03), 1.0, (0.155, 0.155, 0.05), 3)
            g = TIN["grano"] if MER in ("pani", "verdura_e_frutta") else (TIN["chiodi"] if MER == "attrezzi_e_ferri" else TIN["legumi"])
            oggetto(f"a_terra_sacco_{k + 1}_dentro", bm, g, vox=0.003, locale=lambda P, N: P + N * (0.003 * rumore(P, 60, 2, 120))[:, None]); unisci(f"a_terra_sacco_{k + 1}_dentro", f"a_terra_sacco_{k + 1}")
        else:
            z1 = cesta(f"a_terra_cesta_{k + 1}", x, y, zg, 0.19, 0.24, manico=False); impronta(f"impronta_a_terra_{k + 1}", x, y, 0.2, 0.2, f"a_terra_cesta_{k + 1}")
            tipo_r = {"verdura_e_frutta": "mele", "pani": "pani_tondi", "pesce": "aringhe", "formaggi_e_uova": "caciotte"}.get(MER)
            if tipo_r and tipo_r != "aringhe": prodotto(tipo_r, f"a_terra_cesta_{k + 1}_dentro", x, y, z1, 0.24, 0.24, f"a_terra_cesta_{k + 1}")
        estendi(x - 0.3, x + 0.3, y - 0.3, y + 0.3)
    difetto("a_terra", "un sacco aperto e una cesta a terra, di scorta", "a terra della scheda delle variabili")
elif ATE == "carretto_fermo":
    xc = L / 2 + 1.0; ang = float(RR.uniform(0.25, 0.6))
    zc = carretto("carretto_fermo", xc, D / 2 + 0.35, 1.2, 0.7, 0.62, ang=ang, stanghe_a=1)
    difetto("a_terra", "carretto vuoto fermo accanto alla bancarella, stanghe a terra", "a terra della scheda delle variabili")

# ---------------------------------------------------------------- accanto: le bancarelle vicine in fila (solo i capi)
if ACC == "altre_bancarelle_in_fila" and not CARRETTO:
    for k, sx in enumerate((-1, 1)):
        gap = 0.45 + 0.15 * float(RR.random()); x0v = sx * (L / 2 + gap); x1v = x0v + sx * float(RR.uniform(1.4, 2.0)); xa, xb = min(x0v, x1v), max(x0v, x1v)
        Dv = D * float(RR.uniform(0.85, 1.1)); Hv = (H if not A_TERRA else 0.85) * float(RR.uniform(0.95, 1.04))
        pref = f"vicina_{'sx' if sx > 0 else 'dx'}"
        for i in range(2):
            ya, yb = -Dv / 2 + i * Dv / 2 + 0.0015, -Dv / 2 + (i + 1) * Dv / 2 - 0.0015
            legno_(f"{pref}_asse_{i + 1}", scatola(xa, xb, ya, yb, Hv - T, Hv), 0); unisci(f"{pref}_asse_{i + 1}", f"{pref}_cavalletto_*_trave")
        for j, xc_ in enumerate((xa + 0.3, xb - 0.3)):
            for nm in cavalletto(f"{pref}_cavalletto_{j + 1}", xc_, -Dv / 2, Dv / 2, Hv): pass
            unisci(f"{pref}_cavalletto_{j + 1}_trave", f"{pref}_asse_*")
        legno.UNIONI[:] = [(p_, [a for a in al if a != f"{pref}_cavalletto_trave"]) for p_, al in legno.UNIONI]
        # la loro merce, d'altro genere: ceste piene in fila
        tv_ = ["cavoli", "pani_tondi", "mele", "cipolle", "rape", "pere"]; i0 = int(RR.integers(0, 6)); nc = max(2, int((xb - xa) / 0.45))
        for j in range(nc):
            xc_ = xa + (xb - xa) * (j + 0.5) / nc; tv = tv_[(i0 + j) % 6]; rc = min(0.19, (xb - xa) / nc / 2 - 0.02)
            cz = cesta(f"{pref}_cesta_{j + 1}", xc_, -Dv / 4 + 0.05 * (j % 2), Hv, rc, 0.13, sotto=f"{pref}_asse_*")
            RIEMPI.update(tondo=True, h=0.13 - 0.035); prodotto(tv, f"{pref}_merce_{j + 1}", xc_, -Dv / 4 + 0.05 * (j % 2), cz, 2 * rc * 0.84, 2 * rc * 0.84, f"{pref}_cesta_{j + 1}"); RIEMPI.clear()
        estendi(xa - 0.3, xb + 0.3, -Dv / 2 - 0.4, Dv / 2 + 0.4)
    difetto("accanto", "ai due lati i capi delle bancarelle vicine, con un poco della loro merce", "accanto della scheda delle variabili")

# ---------------------------------------------------------------- insegna: oggetto appeso o cartello dipinto
if INS != "nessuna":
    # dove si appende: al palo davanti a sinistra (della bancarella), o a una pertica legata al capo del piano
    if RIBALTA: px, py, ptop, psup = -L / 2 - 0.085, YW + 0.01, ZARCH + 0.32, "facciata_ritto_*"
    elif RIP == "telo_su_pali" and (NP == 4 or SOST == "pali_infissi"): px, py, ptop, psup = XPALI[1], YPF, z0t - 0.15, PALI
    elif RIP == "tettoia_di_assi": px, py, ptop, psup = (L / 2 - 0.06 if SOST == "pali_infissi" else L / 2 + 0.06), (-D / 2 - 0.035 if SOST == "pali_infissi" else -D / 2 + 0.02), HT - 0.2, ("palo_*" if SOST == "pali_infissi" else "ritto_*")
    else:
        px, py = L / 2 - 0.03, -D / 2 - 0.018; ptop = max(ZP, 0.0) + 1.3
        if A_TERRA: px, py = L / 2 + 0.12, -D / 2 + 0.05
        nm = legno_("asta_insegna", asta([(px, py, (zq(px, py) - 0.05) if (A_TERRA or CARRETTO) else ZP - 0.12), (px, py, ptop + 0.06)], 0.04, 0.04, tondo=True), 2, extra=palo_scorza, vox=0.003)
        if A_TERRA or CARRETTO: impronta("impronta_asta_insegna", px, py, 0.05, 0.05, nm)
        else:
            unisci(nm, "asse_*")
            th = np.linspace(0, 8 * math.pi, 100); y_ = py
            pts = np.c_[px + 0.024 * np.cos(th), y_ + 0.024 * np.sin(th), ZP - 0.08 + 0.06 * th / th[-1]]
            oggetto("legatura_insegna", tubo(pts, 0.004, 6), TIN["corda"], vox=0.002); unisci("legatura_insegna", "asta_insegna")
        psup = "asta_insegna"
    sx = 1 if px > 0 else -1; sy = 0 if not RIBALTA else 0
    braccio = [(px, py + (-0.06 if RIBALTA else 0), ptop), (px + sx * 0.42, py + (-0.45 if RIBALTA else 0), ptop)]
    if RIBALTA: braccio = [(px, py - 0.004, ptop), (px, py - 0.5, ptop)]
    legno_("braccio_insegna", asta(braccio, 0.035, 0.045), 0, vox=0.003); unisci("braccio_insegna", psup)
    bx, by, bz = braccio[1]
    if INS == "oggetto_appeso":
        corda = [(bx - 0.01 * sx, by, bz - 0.02), (bx - 0.01 * sx, by, bz - 0.2)]
        oggetto("corda_insegna", tubo(corda, 0.004, 6), TIN["corda"], vox=0.002); unisci("corda_insegna", "braccio_insegna")
        zi = bz - 0.2; cxi = bx - 0.01 * sx
        segno = {"pani": "ciambella", "vasellame": "brocca", "stoffe": "stoffa", "pesce": "pesce", "carne": "prosciutto", "attrezzi_e_ferri": "ferro",
                 "verdura_e_frutta": "porri", "formaggi_e_uova": "forma", "gabbie_di_animali": "gabbietta"}[MER]
        if segno == "ciambella":
            th = np.linspace(0, 2 * math.pi, 40); b = tubo(np.c_[cxi + 0.08 * np.sin(th), by + 0 * th, zi - 0.075 - 0.08 * np.cos(th) + 0.003], 0.026, 10); oggetto("insegna", b, TIN["crosta"], vox=0.003)
        elif segno == "brocca":
            b = muovi(tornio([(0, 0.035), (0.06, 0.05), (0.12, 0.03), (0.16, 0.026), (0.165, 0.0)], 18), np.diag([1, 1, -1]), (cxi, by, zi + 0.003)); oggetto("insegna", b, TIN["terracotta"], vox=0.0025)
        elif segno == "stoffa":
            bm = griglia(np.arange(-0.12, 0.12 + 1e-6, 0.01), np.arange(0, 0.5 + 1e-6, 0.01), lambda X, Y: np.zeros_like(X), lambda U, V: (cxi + U, by + 0.01 * np.sin(V * 9) + 0 * U))
            for v in bm.verts: v.co.z, v.co.y = zi + 0.003 - (v.co.y - by) * 0 - 0.0, by + 0.01 * math.sin(v.co.x * 30)
            bm = griglia(np.arange(-0.12, 0.12 + 1e-6, 0.01), np.arange(0, 0.5 + 1e-6, 0.01), lambda X, Y: zi + 0.003 - Y, lambda U, V: (cxi + U, V))
            for v in bm.verts: v.co.y = by + 0.012 * math.sin(v.co.x * 30 + v.co.z * 10)
            bm.normal_update(); nm = oggetto("insegna", bm, TIN["tela_rossa"], foglio=0.002); TESSUTI.append(nm)
        elif segno == "pesce":
            b = sfera((cxi, by, zi - 0.12), 1.0, (0.018, 0.06, 0.13), 3); legno_("insegna", b, 2, vox=0.0025, extra=lambda P, N, c: mescola(c, np.ones(len(P)), TIN["pittura_blu"], 0.7))
        elif segno == "prosciutto":
            b = tornio([(0, 0.01), (0.03, 0.03), (0.1, 0.06), (0.18, 0.06), (0.22, 0.0)], 16); muovi(b, np.diag([1, 1, -1]), (cxi, by, zi + 0.003)); oggetto("insegna", b, TIN["salume"], vox=0.003)
        elif segno == "ferro":
            th = np.linspace(-0.25 * math.pi, 1.25 * math.pi, 30); b = asta(np.c_[cxi + 0.07 * np.cos(th), by + 0 * th, zi + 0.002 - 0.08 + 0.08 * np.sin(th)], 0.03, 0.012, su=(0, 1, 0), passo=0.006)
            ferro("insegna", b, vox=0.0016)
        elif segno == "porri":
            bms = [tubo([(cxi + 0.01 * math.cos(j), by + 0.01 * math.sin(j), zi + 0.003), (cxi + 0.02 * math.cos(j), by + 0.02 * math.sin(j), zi - 0.35)], 0.012, 8) for j in range(5)]
            oggetto("insegna", fondi(bms), TIN["porro_bianco"], vox=0.0025, extra=lambda P, N, c: mescola(c, smooth(zi - 0.1, zi - 0.2, P[:, 2]) * 0 + smooth(zi - 0.25, zi - 0.1, P[:, 2]), TIN["porro_verde"], 0.95))
        elif segno == "forma":
            b = muovi(tornio([(0, 0.07), (0.01, 0.075), (0.04, 0.075), (0.05, 0.07), (0.05, 0)], 20), ZY, (cxi, by - 0.025, zi - 0.072)); oggetto("insegna", b, TIN["crosta_formaggio"], vox=0.003)
        else:
            bms = []
            for j in range(8):
                t = 2 * math.pi * j / 8; bms.append(tubo([(cxi + 0.06 * math.cos(t) * math.sin(s), by + 0.06 * math.sin(t) * math.sin(s), zi + 0.003 - 0.06 + 0.06 * math.cos(s)) for s in np.linspace(0, math.pi, 12)], 0.003, 6))
            oggetto("insegna", fondi(bms), TIN["vimini"], vox=0.0018)
        unisci("insegna", "corda_insegna")
        difetto("insegna", f"segno appeso al braccio: {segno}", "insegna «oggetto appeso» della scheda delle variabili (un pane, un vaso, una scarpa appesi come segno)")
    else:
        # cartello di legno appeso a due catenelle, dipinto col segno della merce
        hw, hh = 0.2, 0.15; zt = bz - 0.12
        for k, dx in enumerate((-hw * 0.7, hw * 0.7)):
            p0 = (bx - sx * 0.2 + dx * (1 if not RIBALTA else 0), by + (dx if RIBALTA else 0), bz - 0.018); p1 = (p0[0], p0[1], zt + 0.004)
            if RIBALTA: p0 = (bx, by + 0.2 + dx, bz - 0.018); p1 = (bx, by + 0.2 + dx, zt + 0.004)
            ferro(f"catenella_{k + 1}", tubo([p0, p1], 0.003, 6), vox=0.0013); unisci(f"catenella_{k + 1}", "braccio_insegna")
        cxp, cyp = (bx - sx * 0.2, by) if not RIBALTA else (bx, by + 0.2)
        bm = scatola(-hw, hw, -0.012, 0.012, -hh * 2, 0) if not RIBALTA else scatola(-0.012, 0.012, -hw, hw, -hh * 2, 0)
        muovi(bm, None, (cxp, cyp, zt + 0.002))
        segno = MER
        def dipinto(P, N, c):
            u = (P[:, 0] - cxp) if not RIBALTA else (P[:, 1] - cyp); v = P[:, 2] - (zt - hh)
            c = mescola(c, np.ones(len(P)), TIN["pittura_bianca"], 0.8)
            bordo = np.minimum(hw - np.abs(u), hh - np.abs(v)); c = mescola(c, (bordo < 0.018).astype(float), TIN["pittura_rossa"], 0.9)
            r_ = np.hypot(u, v)
            if segno == "pani": m = np.abs(r_ - 0.07) < 0.025
            elif segno == "pesce": m = ((u / 0.12) ** 2 + (v / 0.05) ** 2 < 1) | ((u > 0.1) & (np.abs(v) < (u - 0.1) * 0.9) & (u < 0.16))
            elif segno == "vasellame": m = ((u / 0.06) ** 2 + ((v + 0.02) / 0.07) ** 2 < 1) | ((np.abs(u) < 0.03) & (v > 0.03) & (v < 0.09))
            elif segno == "stoffe": m = (np.abs(u) < 0.1) & (np.abs(v) < 0.08) & (np.abs(((v + 0.08) / 0.04) % 1 - 0.5) < 0.3)
            elif segno == "carne": m = ((u / 0.09) ** 2 + (v / 0.06) ** 2 < 1)
            elif segno == "attrezzi_e_ferri": m = (np.abs(r_ - 0.07) < 0.02) & (v > -0.04)
            elif segno == "formaggi_e_uova": m = (u ** 2 / 0.1 ** 2 + v ** 2 / 0.05 ** 2 < 1)
            elif segno == "gabbie_di_animali": m = (np.abs(np.abs(u) - 0.06) < 0.01) & (np.abs(v) < 0.07) | ((np.abs(v - 0.07) < 0.01) & (np.abs(u) < 0.07))
            else: m = r_ < 0.07
            col = {"pani": TIN["crosta"], "pesce": TIN["pittura_blu"], "carne": TIN["pittura_rossa"], "stoffe": TIN["pittura_blu"]}.get(segno, TIN["pittura_gialla"] if segno != "attrezzi_e_ferri" else TIN["catrame_scuro"])
            c = mescola(c, m.astype(float) * (np.abs(N[:, 1 if not RIBALTA else 0]) > 0.6), col, 0.95)
            return mescola(c, smooth(0.75, 0.95, rumore(P, 18, 3, 121)), COL["consumato"], 0.6)       # pittura saltata
        legno_("cartello", bm, 0, vox=0.0025, extra=dipinto); unisci("cartello", "catenella_*")
        difetto("insegna", "cartello di legno appeso a due catenelle, dipinto col segno della merce, pittura saltata a chiazze", "insegna «cartello dipinto» della scheda delle variabili")

# ---------------------------------------------------------------- suolo
xm, xM, ym, yM = EXT
passo_s = 0.018
bm = griglia(np.arange(xm, xM + 1e-6, passo_s), np.arange(ym, yM + 1e-6, passo_s), quota)
for f in bm.faces: f.normal_flip()
def colore_suolo(P, N, c):
    X, Y = P[:, 0], P[:, 1]
    u, v = X / 0.11, Y / 0.11; iu = np.floor(u); iv = np.floor(v + 0.5 * (iu % 2)); fu = u - iu - 0.5; fv = v + 0.5 * (iu % 2) - iv - 0.5
    cell = np.sin(iu * 12.9898 + iv * 78.233) * 43758.5453 % 1
    dd = np.hypot(fu * (0.85 + 0.3 * cell), fv * (1.15 - 0.3 * cell)) / (0.42 + 0.05 * cell)
    c = mescola(c, np.ones(len(P)), TIN["ciottolo"], 0.85); c = mescola(c, cell, TIN["ciottolo_scuro"], 0.6)
    c = mescola(c, smooth(0.8, 1.0, dd), TIN["fango"], 0.85)
    # dove si sta in piedi davanti al banco la terra fra i ciottoli è calpestata e sparsa di scarti della merce
    calp = smooth(0.9, 0.2, np.abs(Y + D / 2 + 0.45)) * smooth(L / 2 + 0.6, L / 2, np.abs(X))
    c = mescola(c, calp * smooth(0.4, 0.8, rumore(P, 4, 3, 122)), TIN["fango"], 0.5)
    sc = {"verdura_e_frutta": TIN["cavolo_scuro"], "pani": TIN["farina"], "pesce": TIN["salamoia"], "carne": TIN["sangue_secco"], "gabbie_di_animali": TIN["piuma"]}.get(MER)
    if sc is not None: c = mescola(c, smooth(0.78, 0.92, rumore(P, 20, 3, 123)) * smooth(0.6, 0.0, np.abs(Y)), sc, 0.7)
    return c
pezzo("suolo", bm, 0.004, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["ciottolo"], foglio=0.01, extra=colore_suolo)
for nome, x0, x1, y0, y1 in IMPRONTE:
    bm = griglia(np.arange(x0, x1 + 1e-6, 0.0035), np.arange(y0, y1 + 1e-6, 0.0035), lambda X, Y: quota(X, Y) + 0.0008)
    for f in bm.faces: f.normal_flip()
    pezzo(nome, bm, 0.004, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["ciottolo"], foglio=0.004, extra=colore_suolo)

# ---------------------------------------------------------------- dopo il montaggio: fango ai piedi
NO_FANGO = ("suolo", "impronta_", "facciata_", "telo", "balza", "toppa", "insegna", "corda", "merce_", "a_terra_")
def _fango():
    if not FANGO: return
    for o in legno.pezzi:
        if o.name.startswith(NO_FANGO): continue
        at = o.data.color_attributes.get("Col")
        if at is None: continue
        P, _ = leggi(o); C = np.empty(len(P) * 4); at.data.foreach_get("color", C); C = C.reshape(-1, 4)
        h = P[:, 2] - quota(P[:, 0], P[:, 1])
        C[:, :3] = mescola(C[:, :3], smooth(0.12 + 0.2 * FANGO, 0.01, h) * smooth(-0.3, 0.5, rumore(P, 6, 3, 124)), TIN["fango"], 0.7 * FANGO)
        at.data.foreach_set("color", C.ravel())
dopo("montaggio", _fango)
if FANGO: difetto("fango", "fango e schizzi ai piedi di cavalletti, pali e casse", R.dati["segni"]["fango_piedi"]["motivo"])
if CONSUMO and not A_TERRA: difetto("piano", "bordo del piano verso chi compra schiarito e arrotondato", R.dati["segni"]["piano_consumato"]["motivo"])
if TAGLI and not A_TERRA: difetto("piano", "graffi fitti di coltello dove si taglia", R.dati["segni"]["tagli_coltello"]["motivo"])
if MACCHIE and not A_TERRA: difetto("piano", "macchie della merce sul piano", R.dati["segni"]["macchie_merce"]["motivo"])
if RUGG: difetto("ferro", "ruggine su ganci, cerniere e chiodi", R.dati["segni"]["ruggine_ferri"]["motivo"])
LATO_P = None
