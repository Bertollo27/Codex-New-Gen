# Forma della macrocategoria BOTTE (cavi che si chiudono: botte a pancia, barile, botte ovale, tino aperto, mastello).
# Struttura minima: doghe a profilo + fondi in assi + cerchi. Tutto il resto viene dalla scheda delle variabili dello studio
# (ricerca-reale/schede-variabili/botte.json, mappata in regole/botte.json «variabili»): forma, funzione, posa, cerchi,
# numero dei cerchi, aperture, segni, posizione, vicini, legno. Colori dalle schede dei materiali (legno, ferro, verghe, tinte).
# La esegue l'anello «forma» della catena (codice/catena.py) con R, CTX, SEME_P. Asse della botte: Z locale; il «davanti» è -Y.
# Simmetrica di forma (doghe uguali ±20%, cerchi a gruppi simmetrici: coerenza della scheda); l'asimmetria viene solo
# da fattura e uso, con un motivo nel registro DIFETTI.
import bpy, bmesh, math, json, os
import numpy as np
from legno import *
import legno
from regole import CARTELLA_REGOLE

def _mat(nome):
    d = json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", nome + ".json"), encoding="utf-8"))
    return {k: lin(v) for k, v in d["colori"].items()}
FER = _mat("metallo-ferro_battuto"); VER = _mat("verghe-nocciolo"); TIN = _mat("tinte-contenuti_e_segni")

FORMA = R.scheda("forma") or "botte_a_pancia"; FUNZ = R.scheda("funzione") or "vino"; POSA = R.scheda("posa") or "in_piedi"
CERCHI = R.scheda("cerchi") or "legno_nocciolo_o_salice"; NCER = R.scheda("numero_cerchi") or "molti_a_gruppi"
APER = R.scheda("aperture") or "cocchiume_sul_fianco"; SEGNI = R.scheda("segni") or "nessuno"
POS = R.scheda("posizione") or "cantina_in_fila"; VIC = R.scheda("vicini") or "niente"
APERTO_DI_FORMA = FORMA in ("tino_aperto", "mastello_basso")
APERTO = APERTO_DI_FORMA or APER == "testa_aperta"
_var = R.registro.get("variabili", {})
def non_si_applica(g, perche):
    if g in _var: _var[g]["stato"] = f"non si applica: {perche}"

# ---------------------------------------------------------------- misure dalla capacità e dalle proporzioni
CAP = R.misura("capacita_" + FORMA) / 1000.0                                  # m³
if FORMA in ("tino_aperto", "mastello_basso"):
    K_ = R.misura("alta_su_diametro_tino" if FORMA == "tino_aperto" else "alta_su_diametro_mastello")
    FB = R.misura("fondo_su_bocca")
    DM = (CAP * 4 / (math.pi * K_)) ** (1 / 3)                                # diametro medio interno (tronco di cono ≈ cilindro medio)
    H_IN = K_ * DM; D_BOCCA = 2 * DM / (1 + FB); D_FONDO = D_BOCCA * FB; D_PANCIA = D_FONDO; PT = None
else:
    K_ = R.misura("alta_su_diametro"); PT = R.misura("pancia_su_testa")
    D_PANCIA = (12 * CAP / (math.pi * K_ * (2 + 1 / PT ** 2))) ** (1 / 3)      # V = π/12·H·(2D² + d²), H = K·D, d = D/PT
    H_IN = K_ * D_PANCIA; D_TESTA = D_PANCIA / PT
EX, EY = 1.0, 1.0
if FORMA == "botte_ovale":                                                    # sezione ellittica a pari area
    q = R.misura("ovale_larga_su_alta"); EX, EY = math.sqrt(q), 1 / math.sqrt(q)
SP = max(0.012, R.misura("spessore_su_diametro") * D_PANCIA)                  # spessore delle doghe
CAPR = 0 if APERTO_DI_FORMA else R.misura("capruggine")
H = H_IN + 2 * (CAPR + SP * 1.1) if not APERTO_DI_FORMA else H_IN + SP * 1.4  # altezza delle doghe
Z_FONDO = CAPR + SP * 0.55 if not APERTO_DI_FORMA else SP * 0.9               # centro del fondo di sotto
Z_COPER = H - Z_FONDO
def r_est(z):
    """Raggio esterno delle doghe alla quota z (profilo a pancia parabolico, oppure tronco di cono per tini e mastelli)."""
    t = np.clip(np.asarray(z, float) / H, 0, 1)
    if APERTO_DI_FORMA: return (D_FONDO + (D_BOCCA - D_FONDO) * t) / 2 + SP
    return (D_TESTA + (D_PANCIA - D_TESTA) * (1 - (2 * t - 1) ** 2)) / 2 + SP
CIRC = math.pi * (r_est(H / 2) - SP / 2) * 2 * (EX + EY) / 2
N_DOGHE = int(np.clip(round(CIRC / R.misura("larghezza_doga")), 14, 30))
VOX = float(np.clip(SP / 6, 0.0022, 0.0045))
M = {"forma": FORMA, "capacita_l": round(CAP * 1000), "alta_m": round(H, 3), "diametro_pancia_m": round(2 * float(r_est(H / 2)), 3),
     "doghe": N_DOGHE, "spessore_doga_m": round(SP, 4), "capruggine_m": round(CAPR, 3), "ovale": [round(EX, 3), round(EY, 3)]}
difetto("botte", f"{FORMA.replace('_', ' ')} da {M['capacita_l']} l: alta {H:.2f} m, pancia {M['diametro_pancia_m']:.2f} m, {N_DOGHE} doghe",
        "forma e capacità dalla scheda delle variabili")

# ---------------------------------------------------------------- costruttori di maglia
def guscio_doga(a0, a1, rfun, t, z0, z1, nz=18, na=4, ex=EX, ey=EY, dz_top=None):
    """Doga curva fra gli angoli a0..a1, dal fondo z0 alla cima z1: superficie esterna rfun(z), interna rfun(z) - t."""
    bm = bmesh.new(); zs = np.linspace(z0, z1, nz); As = np.linspace(a0, a1, na + 1)
    O = [[None] * (na + 1) for _ in zs]; I = [[None] * (na + 1) for _ in zs]
    for i, z in enumerate(zs):
        ro = float(rfun(z)); zz = z if dz_top is None else z + dz_top(z)
        for j, a in enumerate(As):
            O[i][j] = bm.verts.new((ro * math.cos(a) * ex, ro * math.sin(a) * ey, zz))
            I[i][j] = bm.verts.new(((ro - t) * math.cos(a) * ex, (ro - t) * math.sin(a) * ey, zz))
    n = len(zs)
    for i in range(n - 1):
        for j in range(na):
            bm.faces.new((O[i][j], O[i][j + 1], O[i + 1][j + 1], O[i + 1][j])); bm.faces.new((I[i][j], I[i + 1][j], I[i + 1][j + 1], I[i][j + 1]))
        bm.faces.new((O[i][0], O[i + 1][0], I[i + 1][0], I[i][0])); bm.faces.new((O[i][na], I[i][na], I[i + 1][na], O[i + 1][na]))
    for j in range(na):
        bm.faces.new((O[0][j], I[0][j], I[0][j + 1], O[0][j + 1])); bm.faces.new((O[-1][j], O[-1][j + 1], I[-1][j + 1], I[-1][j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm

def fascia(z0, z1, rfun, scosta, lati=72, bombata=0.0, ex=EX, ey=EY):
    """Superficie aperta di un cerchio (normali verso fuori), da ispessire con «foglio»; bombata = rigonfiamento al centro."""
    bm = bmesh.new(); zs = [z0, (z0 + z1) / 2, z1]; V_ = []
    for k, z in enumerate(zs):
        r = float(rfun(z)) + scosta + (bombata if k == 1 else 0.0)
        V_.append([bm.verts.new((r * math.cos(2 * math.pi * j / lati) * ex, r * math.sin(2 * math.pi * j / lati) * ey, z)) for j in range(lati)])
    for i in range(2):
        for j in range(lati): bm.faces.new((V_[i][j], V_[i][(j + 1) % lati], V_[i + 1][(j + 1) % lati], V_[i + 1][j]))
    return bm

def toro(rfun, z, rr, lati=56, giri=10, ex=EX, ey=EY, scosta=0.0):
    """Corda attorno alla botte alla quota z (sezione tonda di raggio rr), appoggiata sulle doghe o sui cerchi."""
    bm = bmesh.new(); Rr = float(rfun(z)) + rr * 0.85 + scosta; V_ = []
    for i in range(lati):
        a = 2 * math.pi * i / lati; ca, sa = math.cos(a), math.sin(a)
        V_.append([bm.verts.new(((Rr + rr * math.cos(b)) * ca * ex, (Rr + rr * math.cos(b)) * sa * ey, z + rr * math.sin(b)))
                   for b in np.linspace(0, 2 * math.pi, giri, endpoint=False)])
    for i in range(lati):
        for j in range(giri): bm.faces.new((V_[i][j], V_[(i + 1) % lati][j], V_[(i + 1) % lati][(j + 1) % giri], V_[i][(j + 1) % giri]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm

def asse_fondo(x0, x1, rr, z, th, ex=EX, ey=EY, m=10):
    """Asse del fondo: striscia del disco di raggio rr fra x0 e x1 (fibra lungo Y), spessa th, centrata in z."""
    xs = np.linspace(x0, x1, m); su = [(x * ex, math.sqrt(max(rr * rr - x * x, 1e-8)) * ey) for x in xs]
    giu = [(x, -y) for x, y in reversed(su)]
    return prisma(su + giu, z - th / 2, z + th / 2)

# ---------------------------------------------------------------- tinte dei segni (extra della superficie, coordinate locali)
RR = R.caso("botte")
CAMBIO = R.segno("doga_sostituita"); DOGA_NUOVA = int(RR.integers(0, N_DOGHE)) if CAMBIO else -1
PERDE = R.segno("perdita") if FUNZ in ("vino", "birra", "acqua", "aringhe_o_carne_salata") else None
SCIVOLA = R.segno("cerchio_scivolato"); RUGGINE = R.segno("ruggine") if CERCHI in ("ferro", "misti") else None
N_AMM = R.conta("ammaccature")
A_DAVANTI = -math.pi / 2                                                      # angolo della doga davanti (-Y): cocchiume, spina, gesso
COL_LIQ = {"vino": TIN["vino"], "birra": TIN["birra"], "acqua": TIN["acqua"], "aringhe_o_carne_salata": TIN["salamoia"]}

def tinta_doga(P, N, c, k):
    ang = np.arctan2(P[:, 1] / EY, P[:, 0] / EX); z = P[:, 2]
    if k == DOGA_NUOVA: c = mescola(c, np.ones(len(P)), COL["chiaro"], 0.45 * min(1.0, CAMBIO + 0.3))
    if PERDE and APER != "testa_aperta" and not APERTO_DI_FORMA:              # colatura sotto il cocchiume o la spina
        z0 = H / 2 if APER == "cocchiume_sul_fianco" else Z_FONDO + 0.1 * H
        da = np.abs(((ang - A_DAVANTI + math.pi) % (2 * math.pi)) - math.pi)
        striscia = smooth(0.14, 0.04, da * (1 + 3 * np.clip((z0 - z) / H, 0, 1))) * (z < z0) * smooth(-0.02, 0.06, z)
        c = mescola(c, striscia * PERDE, COL_LIQ.get(FUNZ, TIN["acqua"]) * 0.7, 0.75)
    if SEGNI == "gesso_numero":                                               # tacche di gesso sulla doga davanti
        da = ((ang - A_DAVANTI + math.pi) % (2 * math.pi)) - math.pi; u = da * float(r_est(H / 2))
        tacca = (np.abs(((u + 0.05) / 0.022) % 1 - 0.5) < 0.12) * (np.abs(u) < 0.05) * (np.abs(z - H * 0.62) < 0.045)
        barra = (np.abs(z - H * 0.62 - u * 0.6) < 0.006) * (np.abs(u) < 0.055)
        c = mescola(c, np.clip(tacca + barra, 0, 1) * smooth(-1, 1, rumore(P, 80, 3, 11)), TIN["gesso"], 0.85)
    if SEGNI == "marchio_a_fuoco" and APERTO:                                 # senza coperchio il marchio va sulla doga davanti, in alto
        da = ((ang - A_DAVANTI + math.pi) % (2 * math.pi)) - math.pi; u = da * float(r_est(H)); v = z - (H - 0.09 - CAPR)
        rr_ = np.hypot(u, v); mk = (np.abs(rr_ - 0.03) < 0.006) | ((rr_ < 0.03) & ((np.abs(u) < 0.005) | (np.abs(v) < 0.005)))
        c = mescola(c, mk.astype(float) * smooth(-0.8, 0.6, rumore(P, 60, 3, 13)), TIN["marchio"], 0.9)
    base = smooth(0.12 * H, 0.0, z)                                           # piede della botte
    if POS == "cantina_in_fila":
        c = mescola(c, base, COL["sporco"], 0.55)
        # muffa di cantina (caso reale: botti in grotta) è un velo grigio-nero morbido, più fitto verso il fondo, non chiazze bianche nette
        velo = (0.35 + 0.65 * smooth(0.1, 1.1, rumore(P, 9, 6, 31))) * smooth(0.4 * H, 0.02 * H, z)
        c = mescola(c, velo, TIN["muffa"] * 0.45 + COL["sporco"] * 0.55, 0.5)
        c = mescola(c, velo * smooth(0.9, 1.5, rumore(P, 30, 6, 32)), TIN["muffa"] * 0.8, 0.25)       # qualche fiocco più chiaro dentro il velo
    elif POS == "cortile":
        c = mescola(c, np.ones(len(P)), TIN["grigio_esposto"], 0.55 * (0.6 + 0.4 * K["eta"]) / 1.4)
        c = mescola(c, base * smooth(0.0, 0.6, rumore(P, 9, 4, 41)), TIN["muschio"], 0.8)
    elif POS == "nave":
        c = mescola(c, smooth(CAPR + 0.03, CAPR - 0.005, np.minimum(z, H - z)), TIN["catrame"], 0.85)
    elif POS == "bottega_o_taverna":
        c = mescola(c, smooth(0.25 * H, 0.0, z) * smooth(0.2, 0.7, rumore(P, 14, 4, 51)), COL["sporco"], 0.5)
    return c

def tinta_fondo(P, N, c, sopra):
    r = np.hypot(P[:, 0] / EX, P[:, 1] / EY); rmax = float(r_est(Z_COPER)) - SP
    if SEGNI == "marchio_a_fuoco" and sopra:                                  # marchio a fuoco: anello e croce
        mk = (np.abs(r - rmax * 0.32) < 0.008) | ((r < rmax * 0.32) & ((np.abs(P[:, 0]) < 0.006) | (np.abs(P[:, 1]) < 0.006)))
        c = mescola(c, mk.astype(float) * smooth(-0.8, 0.6, rumore(P, 60, 3, 13)), TIN["marchio"], 0.9)
    if POS == "bottega_o_taverna" and sopra:                                  # alone dei boccali bagnati
        c = mescola(c, smooth(0.012, 0.0, np.abs(np.hypot(P[:, 0] - rmax * 0.3, P[:, 1] + rmax * 0.2) - 0.045)), COL["sporco"], 0.6)
    if POS == "cortile": c = mescola(c, np.ones(len(P)), TIN["grigio_esposto"], 0.45)
    if POS == "nave": c = mescola(c, smooth(rmax * 0.7, rmax, r), TIN["catrame"], 0.6)
    return c

def tinta_ferro(P, N, c):
    if RUGGINE:
        rug = smooth(0.1, 0.7, rumore(P, 40, 4, 61)) * (0.5 + 0.5 * smooth(H, 0.0, P[:, 2]))
        c = mescola(c, rug, FER["ruggine"], 0.8 * RUGGINE)
    if POS == "nave": c = mescola(c, np.ones(len(P)), TIN["catrame"], 0.35)
    return c

def tinta_verga(P, N, c):
    ang = np.arctan2(P[:, 1], P[:, 0])
    c = mescola(c, smooth(0.3, 0.8, np.sin(ang * 60 + rumore(P, 30, 3, 71))), VER["scuro"], 0.35)   # nodi e striature della corteccia
    return c

# ---------------------------------------------------------------- una botte intera (prefisso, trasformazione locale -> mondo)
def botte(pref, TR, segni=True):
    def posa_(P): return TR(P)
    # doghe di larghezza diversa (±20%, coerenza «doghe_uguali»), fessure di 0,8 mm
    w = 1 + 0.2 * K["asimmetria"] * (RR.random(N_DOGHE) - 0.5) * 2 * 0.5
    a = np.concatenate([[0], np.cumsum(w / w.sum() * 2 * math.pi)]) + A_DAVANTI - math.pi / N_DOGHE
    gap = 0.0008 / float(r_est(H / 2))
    orecchie = {0: None, N_DOGHE // 2: None} if APERTO_DI_FORMA else {}
    for k in range(N_DOGHE):
        a0, a1 = a[k] + gap / 2, a[k + 1] - gap / 2
        scost = (RR.random() - 0.5) * 0.0016 * K["asimmetria"]                # doga che sporge o rientra di poco (fattura)
        rf = (lambda z, s=scost: r_est(z) + s)
        zt = H
        if k in orecchie: zt = H + R.misura("orecchia") * (1.0 if FORMA == "mastello_basso" else 0.8)
        dz = None
        if N_AMM and segni and RR.random() < N_AMM / N_DOGHE and not APERTO_DI_FORMA:   # capruggine ammaccata
            ammacc = RR.uniform(0.003, 0.008) * K["usura"]
            dz = (lambda z, m=ammacc: -m * smooth(H - 0.03, H, z))
            difetto(f"{pref}doga_{k + 1:02d}", "capruggine ammaccata in cima", R.dati["segni"]["ammaccature"]["motivo"])
        bm = guscio_doga(a0, a1, rf, SP * (1.08 if k == DOGA_NUOVA else 1.0), 0.0, zt, nz=18 if zt == H else 22, dz_top=dz)
        if k in orecchie:   # foro della maniglia nella doga alta: si toglie con una booleana
            me = bpy.data.meshes.new("_d"); bm.to_mesh(me); bm.free(); o_ = bpy.data.objects.new("_d", me); bpy.context.scene.collection.objects.link(o_)
            ac = (a0 + a1) / 2; rc = float(r_est(H)); hz = (H + zt) / 2
            ct = cilindro(0.018 if FORMA == "mastello_basso" else 0.022, -0.2, 0.2, 16)
            mc = bpy.data.meshes.new("_c"); ct.to_mesh(mc); ct.free(); c_ = bpy.data.objects.new("_c", mc); bpy.context.scene.collection.objects.link(c_)
            from mathutils import Matrix
            c_.matrix_world = Matrix.Translation((rc * math.cos(ac) * EX, rc * math.sin(ac) * EY, hz)) @ Matrix.Rotation(ac, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "Y")
            bpy.context.view_layer.update()
            for v in c_.data.vertices: v.co = c_.matrix_world @ v.co
            c_.matrix_world = Matrix.Identity(4)
            b_ = o_.modifiers.new("foro", "BOOLEAN"); b_.operation = "DIFFERENCE"; b_.object = c_; b_.solver = "EXACT"; applica(o_)
            bpy.data.objects.remove(c_); bm = bmesh.new(); bm.from_mesh(o_.data); bpy.data.objects.remove(o_)
        nome = f"{pref}doga_{k + 1:02d}"
        pezzo(nome, bm, VOX, 2, smusso=0.0015, spigoli=0.0012, extra=(lambda P, N, c, k=k: tinta_doga(P, N, c, k)) if segni else None, posa=posa_)
        unisci(nome, f"{pref}cerchio_*")
    if CAMBIO and segni:
        difetto(f"{pref}doga_{DOGA_NUOVA + 1:02d}", "doga più chiara e un poco più spessa", R.dati["segni"]["doga_sostituita"]["motivo"])
    # fondi in assi (fibra lungo Y), incastrati nella capruggine
    n_assi = R.scelta("assi_fondo"); th = SP * 1.1
    for quale, z in (("sotto", Z_FONDO), ("sopra", Z_COPER)):
        if quale == "sopra" and APERTO: continue
        rr = float(r_est(z)) - SP + 0.004
        xs = np.linspace(-rr, rr, n_assi + 1) + np.r_[0, (RR.random(n_assi - 1) - 0.5) * 0.3 * 2 * rr / n_assi, 0]
        for i in range(n_assi):
            nome = f"{pref}fondo_{quale}_{i + 1}"
            bm = asse_fondo(xs[i] + 0.0005, xs[i + 1] - 0.0005, rr, z, th)
            pezzo(nome, bm, VOX, 1, smusso=0.0012, spigoli=0.001, extra=(lambda P, N, c, s=(quale == "sopra"): tinta_fondo(P, N, c, s)) if segni else None, posa=posa_)
            unisci(nome, f"{pref}doga_*")
    # cerchi: legno a fasci vicino alle teste, ferro pochi o a gruppi (coerenza «cerchi_uguali»: simmetrici fra le teste)
    zc = []
    if CERCHI == "legno_nocciolo_o_salice" or (CERCHI == "misti"):
        n = R.scelta("cerchi_per_gruppo_legno"); wl = R.misura("fascia_legno")
        n = max(2, min(n, int(0.28 * H / (wl + 0.004))))                      # un fascio non copre più di un quarto abbondante dell'altezza
        for g in (0, 1):
            for i in range(n):
                d = 0.035 + i * (wl + 0.004) + (0 if APERTO_DI_FORMA else CAPR)
                zc.append(("verga", d if g == 0 else H - d - wl, wl))
    if CERCHI == "ferro" or CERCHI == "misti":
        wf = R.misura("fascia_ferro")
        if CERCHI == "misti":                                                 # misti: ferro alla pancia, legno alle teste
            for zz in (0.3, 0.7): zc.append(("ferro", H * zz - wf / 2, wf))
        elif NCER == "pochi_4_6":
            n = R.scelta("fasce_ferro_pochi"); qs = (0.06, 0.3, 0.7, 0.94) if n == 4 else (0.05, 0.18, 0.33, 0.67, 0.82, 0.95)
            zc += [("ferro", H * zz - wf / 2, wf) for zz in qs]
        else:
            n = R.scelta("fasce_ferro_gruppi")
            for g in (0, 1):
                for i in range(n):
                    d = 0.03 + i * (wf + 0.012) + (0 if APERTO_DI_FORMA else CAPR * 0.5)
                    zc.append(("ferro", d if g == 0 else H - d - wf, wf))
            zc += [("ferro", H * zz - wf / 2, wf) for zz in (0.36, 0.64)]
    if CERCHI == "legno_nocciolo_o_salice" and NCER == "pochi_4_6": non_si_applica("numero_cerchi", "i cerchi di legno vanno sempre a fasci (scheda)")
    giu = int(RR.integers(0, len(zc))) if (SCIVOLA and segni and zc) else -1
    for i, (tipo, z0, wz) in enumerate(sorted(zc, key=lambda x: x[1])):
        if i == giu:
            z0 = max(0.0, z0 - SCIVOLA); difetto(f"{pref}cerchio_{i + 1:02d}", f"cerchio sceso di {SCIVOLA * 100:.1f} cm", R.dati["segni"]["cerchio_scivolato"]["motivo"])
        nome = f"{pref}cerchio_{i + 1:02d}"
        if tipo == "ferro":
            bm = fascia(z0, z0 + wz, r_est, 0.0004)
            pezzo(nome, bm, VOX, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=FER["base"], foglio=0.0035, extra=tinta_ferro, posa=posa_)
        else:
            bm = fascia(z0, z0 + wz, r_est, 0.0004, bombata=0.003)
            pezzo(nome, bm, VOX, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=VER["corteccia"], foglio=0.006, extra=tinta_verga, posa=posa_)
        unisci(nome, f"{pref}doga_*")
    return zc

# ---------------------------------------------------------------- posa: in piedi, coricata sui cavalletti, impilata a piramide
R_PAN = float(r_est(H / 2)) + 0.006; R_CAV = float(r_est(H * 0.2))          # pancia (con i cerchi) e raggio dove poggia sui cavalletti
R_MAX = R_PAN * max(EX, EY); R_H = R_PAN * EX; R_V = R_PAN * EY
ZC = R.misura("cavalletto_alto")
def in_piedi(P): return P
def coricata(dy=0.0, dz=0.0):
    """Asse della botte lungo X, davanti (doga del cocchiume, -Y locale) in alto."""
    def tr(P):
        Q = np.empty_like(P); Q[:, 0] = P[:, 2] - H / 2; Q[:, 1] = P[:, 0] + dy; Q[:, 2] = -P[:, 1] + dz; return Q
    return tr

def cavalletto(nome, x, asse_z, rc, z_piede, lungo, unito, y0=0.0):
    """Trave con l'incavo a misura della botte (profilo in Y-Z, spessa lungo X); asse_z = quota dell'asse della botte."""
    ys = np.linspace(-rc * EX * 0.8, rc * EX * 0.8, 14)
    top = [(y, asse_z - EY * math.sqrt(max(rc * rc - (y / EX) ** 2, 0)) + 0.003) for y in ys]
    prof = [(-lungo / 2, z_piede), (lungo / 2, z_piede), (lungo / 2, top[-1][1]), *reversed(top), (-lungo / 2, top[0][1])]
    bm = prisma(prof, -0.04, 0.04)
    def posa_(P, x=x): Q = np.empty_like(P); Q[:, 0] = P[:, 2] + x; Q[:, 1] = P[:, 0] + y0; Q[:, 2] = P[:, 1]; return Q
    pezzo(nome, bm, 0.004, 2, smusso=0.003, spigoli=0.0016, posa=posa_)
    unisci(nome, unito)

if POSA == "in_piedi":
    ZC_ = botte("", in_piedi); PRINC = in_piedi; PIEDE_Y = None
elif POSA == "coricata_su_cavalletti":
    az = ZC + EY * R_CAV; PRINC = coricata(0.0, az); ZC_ = botte("", PRINC)
    for s in (-1, 1): cavalletto(f"cavalletto_{'sx' if s < 0 else 'dx'}", s * H * 0.3, az, R_CAV, 0.0, 2 * R_H * 0.95, "doga_*")
    PIEDE_Y = R_H * 0.95
else:   # impilata: due coricate su due travi e una sopra, nel solco fra le due
    zc0 = 0.08; dy = R_H + 0.004; az = zc0 + EY * R_CAV
    PRINC = coricata(-dy, az); ZC_ = botte("b1_", PRINC); botte("b2_", coricata(dy, az))
    def _sopra():
        """Quota più bassa dell'asse della botte di sopra che non entra nelle due sotto (sezioni ellittiche alla pancia), meno 3 mm."""
        a_, b_ = float(r_est(H / 2)) * EX, float(r_est(H / 2)) * EY; t = np.linspace(0, 2 * math.pi, 720)
        lo_, hi_ = az, az + 4 * b_
        for _ in range(40):
            z = (lo_ + hi_) / 2; x, y = a_ * np.cos(t), z + b_ * np.sin(t)
            dentro = (((x - dy) / a_) ** 2 + ((y - az) / b_) ** 2 < 1).any()
            lo_, hi_ = (z, hi_) if dentro else (lo_, z)
        return hi_ - 0.003
    sopra = _sopra()
    botte("b3_", coricata(0.0, sopra))
    for s in (-1, 1):
        cavalletto(f"trave_{'sx' if s < 0 else 'dx'}", s * H * 0.3, az, R_CAV, 0.045, 2 * R_CAV * EX * 0.85, "b1_doga_*", y0=-dy)
        cavalletto(f"trave_{'sx' if s < 0 else 'dx'}_2", s * H * 0.3, az, R_CAV, 0.045, 2 * R_CAV * EX * 0.85, "b2_doga_*", y0=dy)
        nome = f"trave_{'sx' if s < 0 else 'dx'}_lunga"
        bm = prisma([(-0.04, -2 * R_H - 0.1), (0.04, -2 * R_H - 0.1), (0.04, 2 * R_H + 0.1), (-0.04, 2 * R_H + 0.1)], 0.0, 0.05)
        def _pt(P, s=s): P[:, 0] += s * H * 0.3; return P
        pezzo(nome, bm, 0.004, 1, smusso=0.003, spigoli=0.0016, posa=_pt); unisci(nome, f"trave_{'sx' if s < 0 else 'dx'}")
    PIEDE_Y = 2 * R_H + 0.1
    difetto("pila", "tre botti uguali a piramide, su zeppe e due travi", "posa «impilata» della scheda delle variabili")

def mondo(P): return PRINC(P)

# ---------------------------------------------------------------- aperture: cocchiume, spina, testa aperta col contenuto
if APER == "cocchiume_sul_fianco" and not APERTO_DI_FORMA:
    rr = float(r_est(H / 2)); bm = tornio([(0, 0.019), (0.016, 0.021), (0.03, 0.017), (0.034, 0.0)], lati=14)
    def _tap(P, rr=rr):
        Q = np.empty_like(P); Q[:, 0] = P[:, 0]; Q[:, 1] = -(rr * EY - 0.012 + P[:, 2]); Q[:, 2] = H / 2 + P[:, 1]; return mondo(Q)
    pezzo("tappo_cocchiume", bm, 0.002, 2, smusso=0.001, spigoli=0.001, posa=_tap); unisci("tappo_cocchiume", "doga_*")
elif APER == "rubinetto_sulla_testa" and not APERTO_DI_FORMA:
    if POSA == "in_piedi":     # in piedi la spina va sul fianco, in basso
        z_ = Z_FONDO + 0.12 * H; rr = float(r_est(z_))
        def _sp(P, rr=rr, z_=z_):
            Q = np.empty_like(P); Q[:, 0] = P[:, 0]; Q[:, 1] = -(rr * EY - 0.01 + P[:, 2]); Q[:, 2] = z_ + P[:, 1]; return mondo(Q)
    else:                      # coricata: sul fondo davanti, in basso
        def _sp(P):
            Q = np.empty_like(P); Q[:, 0] = P[:, 0]; Q[:, 1] = 0.55 * (float(r_est(Z_FONDO)) - SP) + P[:, 1]; Q[:, 2] = Z_FONDO - SP * 0.4 - P[:, 2]; return mondo(Q)
    bm = tornio([(0, 0.022), (0.03, 0.018), (0.09, 0.014), (0.1, 0.017), (0.13, 0.012), (0.135, 0.0)], lati=12)
    pezzo("spina", bm, 0.002, 2, smusso=0.001, spigoli=0.001, posa=_sp); unisci("spina", "doga_*" if POSA == "in_piedi" else "fondo_sotto_*")
    bm = tronco([(0, 0.01, 0.01, 0, 0), (0.06, 0.012, 0.008, 0, 0)])
    def _chiave(P, f=_sp):
        Q = np.empty_like(P); Q[:, 0] = P[:, 0]; Q[:, 1] = P[:, 2] + 0.012; Q[:, 2] = 0.075 + P[:, 1]; return f(Q)
    pezzo("spina_chiave", bm, 0.002, 2, smusso=0.001, spigoli=0.0, posa=_chiave); unisci("spina_chiave", "spina")
if APERTO:
    if APER != "testa_aperta" and not APERTO_DI_FORMA: pass
    if APERTO_DI_FORMA and APER != "testa_aperta": non_si_applica("aperture", f"{FORMA.replace('_', ' ')} è aperto di forma")
    liv = Z_FONDO + (Z_COPER - Z_FONDO) * R.misura("riempimento") if not APERTO_DI_FORMA else Z_FONDO + (H - Z_FONDO) * R.misura("riempimento")
    rr = float(r_est(liv)) - SP + 0.003
    if FUNZ in ("vino", "birra", "acqua", "aringhe_o_carne_salata"):
        bm = prisma([(rr * math.cos(t) * EX, rr * math.sin(t) * EY) for t in np.linspace(0, 2 * math.pi, 48, endpoint=False)], liv - 0.02, liv)
        pezzo("contenuto_liquido", bm, VOX, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=COL_LIQ[FUNZ], posa=mondo)
        unisci("contenuto_liquido", "doga_*")
        if FUNZ == "aringhe_o_carne_salata":       # aringhe a raggiera sul pelo della salamoia (forma approssimata)
            n = int(np.clip(rr / 0.035, 5, 14))
            for i in range(n):
                t = 2 * math.pi * i / n + RR.uniform(-0.1, 0.1); L = min(0.23, rr * 0.9)
                bm = tornio([(0, 0.0), (0.02, 0.016), (L * 0.45, 0.022), (L * 0.85, 0.009), (L * 0.92, 0.004), (L, 0.016), (L + 0.003, 0.0)], lati=10)
                def _pe(P, t=t, L=L):
                    Q = np.empty_like(P); Q[:, 2] = liv + 0.004 + P[:, 1] * 0.5; u = P[:, 2] + rr * 0.08; v = P[:, 0]
                    Q[:, 0] = (u * math.cos(t) - v * math.sin(t)) * EX; Q[:, 1] = (u * math.sin(t) + v * math.cos(t)) * EY; return mondo(Q)
                pezzo(f"aringa_{i + 1:02d}", bm, 0.0025, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["aringa"], posa=_pe,
                      extra=lambda P, N, c: mescola(c, smooth(-0.004, 0.01, P[:, 1]), COL["sporco"] * 2.5, 0.55))
                unisci(f"aringa_{i + 1:02d}", "contenuto_liquido", "aringa_*")
    else:                                         # grano, farina, chiodi o merci, polvere: cumulo
        col = {"grano_o_farina": TIN["grano"] if RR.random() < 0.6 else TIN["farina"], "chiodi_o_merci": TIN["chiodi"], "polvere_da_sparo": TIN["polvere"]}.get(FUNZ, TIN["sacco"])
        prof = [(liv - 0.03 + 0.05 * (1 - (r / rr) ** 2), r) for r in np.linspace(rr, 0, 9)]
        bm = tornio([(liv - 0.05, rr)] + [(z, r) for z, r in prof], lati=40)
        def _cu(P):
            Q = P.copy(); Q[:, 0] *= EX; Q[:, 1] *= EY; Q[:, 2] += 0.006 * rumore(P, 25, 4, 81); return mondo(Q)
        speck = (lambda P, N, c: mescola(c, smooth(0.4, 0.9, rumore(P, 120, 3, 91)), c * 0.6, 0.6)) if FUNZ == "chiodi_o_merci" else None
        pezzo("contenuto_cumulo", bm, VOX, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=col, posa=_cu, extra=speck)
        unisci("contenuto_cumulo", "doga_*")
    difetto("contenuto", f"{FUNZ.replace('_', ' ')} visibile fino al {(liv - Z_FONDO) / (H - Z_FONDO):.0%}", "recipiente aperto: si vede il contenuto (funzione della scheda)")
else:
    if FUNZ and PERDE is None and SEGNI == "nessuno": difetto("contenuto", f"chiusa: {FUNZ.replace('_', ' ')} non si vede", "funzione della scheda (si legge da spina, segni e posizione)")
if PERDE: difetto("perdita", f"colatura di {FUNZ.replace('_', ' ')}", R.dati["segni"]["perdita"]["motivo"])
if RUGGINE: difetto("cerchi", "ruggine sui cerchi di ferro, più forte in basso", R.dati["segni"]["ruggine"]["motivo"])

# ---------------------------------------------------------------- posizione: corde del carro, imbracatura della nave, boccale della taverna
if POS == "carro":
    for i, zz in enumerate((H * 0.42, H * 0.58)):
        pezzo(f"corda_{i + 1}", toro(r_est, zz, 0.007), 0.0025, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["corda"], posa=mondo,
              extra=lambda P, N, c: mescola(c, smooth(0.2, 0.7, np.sin(np.arctan2(P[:, 1], P[:, 0]) * 260 + P[:, 2] * 900)), COL["sporco"], 0.35))
        unisci(f"corda_{i + 1}", "doga_*")
    difetto("corda", "due giri di corda alla pancia", "legata per il trasporto sul carro (posizione)")
elif POS == "nave":
    for i, zz in enumerate((H * 0.22, H * 0.78)):
        pezzo(f"imbracatura_{i + 1}", toro(r_est, zz, 0.009, scosta=0.004), 0.0025, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["corda"], posa=mondo,
              extra=lambda P, N, c: mescola(c, np.ones(len(P)), TIN["catrame"], 0.35))
        unisci(f"imbracatura_{i + 1}", "doga_*")
    difetto("nave", "imbracatura di corda incatramata e teste annerite dal catrame", "botte da stiva (posizione)")
elif POS == "bottega_o_taverna" and POSA == "in_piedi" and not APERTO:
    rb = 0.04; bm = tornio([(0, rb * 0.9), (0.005, rb), (0.11, rb * 0.92), (0.115, rb * 0.95), (0.12, 0.0)], lati=18)
    xb, yb = (float(r_est(Z_COPER)) - SP) * 0.3, -(float(r_est(Z_COPER)) - SP) * 0.2
    def _bo(P): P[:, 0] += xb; P[:, 1] += yb; P[:, 2] += Z_COPER + SP * 0.55; return P
    pezzo("boccale", bm, 0.002, 2, smusso=0.001, spigoli=0.001, posa=_bo); unisci("boccale", "fondo_sopra_*")
    difetto("taverna", "boccale sul coperchio e aloni bagnati", "botte di mescita in taverna (posizione)")
elif POS == "bottega_o_taverna":
    difetto("taverna", "aloni e sporco di mani al piede", "botte di bottega o taverna (posizione)")

# ---------------------------------------------------------------- vicini: secchio e mestolo, imbuto (i cavalletti sono la posa)
if VIC == "secchio_e_mestolo":
    rs = 0.13; hs = 0.24
    if POSA == "in_piedi": xs_, ys_ = float(r_est(min(hs, H / 2))) * EX + 0.004 + rs - 0.002, 0.0
    else: xs_, ys_ = -H * 0.3, -(PIEDE_Y + rs - 0.003)                       # accanto al cavalletto, sotto la spina
    n_ = 12; aa = np.linspace(0, 2 * math.pi, n_ + 1)
    rf = lambda z: rs + 0.012 * (1 - z / hs)
    for k in range(n_):
        def _se(P): P[:, 0] += xs_; P[:, 1] += ys_; return P
        pezzo(f"secchio_doga_{k + 1:02d}", guscio_doga(aa[k] + 0.004, aa[k + 1] - 0.004, rf, 0.012, 0, hs, nz=8, na=2, ex=1, ey=1),
              0.003, 2, smusso=0.001, spigoli=0.001, posa=_se); unisci(f"secchio_doga_{k + 1:02d}", "secchio_*")
    pezzo("secchio_fondo", prisma([(math.cos(t) * (rs - 0.003), math.sin(t) * (rs - 0.003)) for t in aa[:-1]], 0.01, 0.025), 0.003, 1, posa=_se)
    lev = hs * 0.7; ra = float(rf(lev)) - 0.012 + 0.003
    pezzo("secchio_acqua", prisma([(math.cos(t) * ra, math.sin(t) * ra) for t in aa[:-1]], lev - 0.015, lev), 0.003, 2, smusso=0.0, spigoli=0.0,
          materia="oggetto", colore=TIN["acqua"], posa=_se); unisci("secchio_acqua", "secchio_doga_*")
    unisci("secchio_fondo", "secchio_doga_*")
    for i, zz in enumerate((0.04, hs - 0.05)):
        pezzo(f"secchio_cerchio_{i + 1}", fascia(zz, zz + 0.025, rf, 0.0004, ex=1, ey=1), 0.003, 2, smusso=0.0, spigoli=0.0, materia="oggetto",
              colore=FER["base"] if CERCHI != "legno_nocciolo_o_salice" else VER["corteccia"], foglio=0.004, posa=_se)
        unisci(f"secchio_cerchio_{i + 1}", "secchio_doga_*")
    bm = tornio([(0, 0.0), (0.005, 0.03), (0.03, 0.045), (0.05, 0.047), (0.055, 0.0)], lati=14)
    def _me(P): P[:, 0] += xs_ - 0.02; P[:, 1] += ys_; P[:, 2] += lev - 0.03; return P
    pezzo("secchio_mestolo", bm, 0.0025, 2, smusso=0.0, spigoli=0.0, posa=_me); unisci("secchio_mestolo", "secchio_acqua")
    a0_ = np.array([xs_ + 0.025, lev + 0.02]); a1_ = np.array([xs_ + rs - 0.004, hs + 0.012]); dv = (a1_ - a0_) / np.linalg.norm(a1_ - a0_)
    bm = tronco([(0, 0.016, 0.012, 0, 0), (0.3, 0.014, 0.01, 0, 0)])
    def _ma(P): Q = np.empty_like(P); Q[:, 0] = a0_[0] + P[:, 2] * dv[0] + P[:, 0] * dv[1]; Q[:, 1] = P[:, 1] + ys_; Q[:, 2] = a0_[1] + P[:, 2] * dv[1] - P[:, 0] * dv[0]; return Q
    pezzo("secchio_mestolo_manico", bm, 0.0025, 2, smusso=0.001, spigoli=0.001, posa=_ma); unisci("secchio_mestolo_manico", "secchio_mestolo", "secchio_doga_*")
    difetto("vicini", "secchio a doghe col mestolo accanto", "vicini della scheda delle variabili")
elif VIC == "imbuto":
    bm = tornio([(0, 0.012), (0.08, 0.012), (0.09, 0.02), (0.2, 0.1), (0.205, 0.0)], lati=20)
    if POSA == "in_piedi" and not APERTO:
        def _im(P): P[:, 0] -= (float(r_est(Z_COPER)) - SP) * 0.35; P[:, 2] += Z_COPER + SP * 0.55; return P
        unisci("imbuto", "fondo_sopra_*")
    else:                      # coricata o impilata: capovolto a terra, contro la testa del cavalletto o della trave
        def _im(P):
            Q = np.empty_like(P); Q[:, 0] = P[:, 0] + H * 0.3; Q[:, 1] = P[:, 1] - (PIEDE_Y + 0.098); Q[:, 2] = 0.205 - P[:, 2]; return Q
        unisci("imbuto", "cavalletto_*", "trave_*")
    pezzo("imbuto", bm, 0.0025, 2, smusso=0.001, spigoli=0.001, posa=_im)
    difetto("vicini", "imbuto di legno", "vicini della scheda delle variabili")
elif VIC == "cavalletti" and POSA == "in_piedi": non_si_applica("vicini", "i cavalletti servono solo alla botte coricata")
if POSA == "in_piedi" and APERTO_DI_FORMA is False and VIC == "cavalletti": pass
LATO_P = None
