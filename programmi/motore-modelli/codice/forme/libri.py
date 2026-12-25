# Forma della composizione LIBRI (O2 oggetti · scritti): libri, registri, rotoli e lettere su un appoggio.
# Struttura minima: un appoggio (tavolo, leggio, mensola appesa al muro) e uno o più scritti. Tutto il resto viene dalla
# scheda delle variabili (ricerca-reale/schede-variabili/libri.json, mappata in regole/libri.json): tipo, conservazione,
# posizione, formato, spessore del blocco, chiusura, nervi sul dorso, borchie, segnalibri, compagni, cuoio, tagli, pagine.
# Riferimenti dal vero (canonici, codici dei secoli XII-XV e registri d'archivio):
#  - il codice: blocco di fogli di pergamena cuciti su nervi (corde) che passano nelle assi di legno; assi e dorso coperti
#    di cuoio, i nervi fanno i rilievi sul dorso; capitelli di filo alle due teste; dorso tondo e taglio davanti concavo;
#    piatti decorati a secco (filetti, cornici, losanghe con piccoli ferri), borchie e cantonali d'ottone sui libri da
#    leggio, fermagli a cinghia con puntale che chiudono il libro (la pergamena col caldo e l'umido si ondula e apre le assi);
#  - il registro in pergamena floscia: coperta di pergamena senza assi con la ribalta sul taglio davanti, un laccio
#    che gira attorno e si ferma a un bottone d'osso, spesso un rinforzo di cuoio allumato sul dorso con le cinghie;
#  - il rotolo di pergamena per atti e conti, legato col suo laccio, a volte col sigillo pendente; lettere piegate e chiuse
#    con la cera, aperte restano le pieghe;
#  - i libri si tengono coricati su banchi e leggii; sulle mensole ritti col taglio in fuori (il titolo scritto sul
#    taglio) o, più tardi, col dorso in fuori; i libri da leggio di chiese e collegi sono spesso incatenati;
#  - danni dei codici veri: cuoio consumato agli spigoli che lascia vedere l'asse di quercia, cuffia del dorso strappata
#    che scopre il capitello e i nervi, fori del tarlo nelle assi e nel cuoio, un fermaglio perso con la cinghia tagliata
#    e la contropiastra rimasta, pergamena ondulata e assi che si aprono, il taglio davanti annerito dalle dita.
# Le pagine aperte portano la scrittura come segno (righe di parole, rubriche rosse, iniziali, rigatura), non lettere vere.
# La esegue l'anello «forma» della catena con R, CTX, SEME_P. Asse Z in alto, davanti -Y. Destra del modello = -X.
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

TIPO = R.scheda("tipo") or "codice_in_assi_e_cuoio"; CONSV = R.scheda("conservazione") or "usato"; POS = R.scheda("posizione") or "chiuso_sul_tavolo"
FORM = R.scheda("formato") or "quarto"; SPESS = R.scheda("spessore_del_blocco") or "medio"; CHIUS = R.scheda("chiusura") or "fermagli_a_cinghia"
NERVI = R.scheda("nervi_sul_dorso") or "quattro"; BORCH = R.scheda("borchie") or "niente"; SEGN = R.scheda("segnalibri") or "niente"
COMP = R.scheda("compagni") or "niente"; CUOIO = R.scheda("cuoio") or "bruno"; TAGLI = R.scheda("tagli") or "naturali"
PAG = R.scheda("pagine") or "testo_a_piena_pagina"
_var = R.registro.get("variabili", {})
def non_si_applica(g, perche):
    if g in _var: _var[g]["stato"] = f"non si applica: {perche}"
def nota(g, testo):
    if g in _var: _var[g]["nota"] = testo
def mescola(c, mask, col, forza=1.0):
    """Come legno.mescola, ma il colore può essere uno solo (3,) o uno per punto (n, 3)."""
    m = np.broadcast_to(np.clip(np.asarray(mask, float), 0, 1) * forza, (len(c),))[:, None]; col = np.asarray(col, float)
    return c * (1 - m) + (col[None, :] if col.ndim == 1 else col) * m
def hsh(*a):
    """Numero 0-1 fisso da interi (per righe, parole, fogli): niente hash() di Python, che cambia a ogni avvio."""
    x = np.zeros(np.broadcast(*[np.asarray(v) for v in a]).shape, dtype=np.int64) + int(SEME_P) * 2654435761 % 1000003
    for k, v in enumerate(a): x = (x * 1103515245 + (np.asarray(v, dtype=np.int64) + 7919 * (k + 1)) * 2246822519) % 2147483647
    x = (x ^ (x >> 13)) * 1274126177 % 2147483647
    return (x % 100003) / 100003.0
def scatola(x0, x1, y0, y1, z0, z1): return prisma([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1)
def unisci_bm(lista):
    tot = bmesh.new(); me = bpy.data.meshes.new("tmp_unione")
    for b in lista: b.to_mesh(me); b.free(); tot.from_mesh(me)
    bpy.data.meshes.remove(me); return tot
def Rz(a): c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])
def Rx(a): c, s = math.cos(a), math.sin(a); return np.array([[1.0, 0, 0], [0, c, -s], [0, s, c]])
def Ry(a): c, s = math.cos(a), math.sin(a); return np.array([[c, 0, s], [0, 1.0, 0], [-s, 0, c]])
def posa_di(Rm, t, pre=None):
    Rm = np.asarray(Rm, float); t = np.asarray(t, float)
    def f(P): return ((pre(P) if pre else P) @ Rm.T) + t
    return f
def estrudi_xz(poly, y0, y1):
    """Prisma da un profilo (x, z) esteso lungo Y fra y0 e y1."""
    bm = prisma([(float(x), float(z)) for x, z in poly], y0, y1)
    for v in bm.verts: v.co = (v.co.x, v.co.z, v.co.y)
    bm.normal_update(); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm

RR = R.caso("libri"); LUS = float(R.lusso if R.lusso is not None else 0.25)
CONS = {"nuovo": 0.0, "usato": 0.45, "consunto": 0.9}[CONSV]
LEGATI = ("codice_in_assi_e_cuoio", "libro_d_ore_piccolo", "registro_in_pergamena_floscia")

# ---------------------------------------------------------------- coerenze (la scelta del master può averle scavalcate)
if TIPO in ("rotolo_di_pergamena", "fogli_e_lettere"):
    for g in ("chiusura", "nervi_sul_dorso", "borchie", "cuoio", "tagli", "spessore_del_blocco"):
        non_si_applica(g, "rotoli e fogli non sono legati")
    if SEGN != "niente": non_si_applica("segnalibri", "rotoli e fogli non hanno segnalibri"); SEGN = "niente"
    if POS == "aperto_sul_leggio":
        non_si_applica("posizione", "il leggio regge un libro aperto: rotoli e fogli stanno sul tavolo"); POS = "chiuso_sul_tavolo"
if TIPO == "registro_in_pergamena_floscia":
    if BORCH != "niente": non_si_applica("borchie", "la legatura floscia non porta borchie (coerenza della scheda)"); BORCH = "niente"
    if CHIUS == "fermagli_a_cinghia": non_si_applica("chiusura", "la legatura floscia si chiude col laccio e il bottone"); CHIUS = "lacci"
    if CUOIO != "bianco_allumato": nota("cuoio", "nel registro il cuoio è solo il rinforzo allumato del dorso");
if TIPO == "libro_d_ore_piccolo":
    if FORM != "ottavo": non_si_applica("formato", "il libro d'ore è sempre piccolo, da tenere in mano"); FORM = "ottavo"
    if BORCH == "cinque_per_piatto": nota("borchie", "nel libro d'ore le borchie sono piccole, da gioiello")
if POS == "aperto_sul_leggio" and CHIUS != "niente": nota("chiusura", "aperto: i fermagli pendono slacciati")
if POS == "aperto_sul_leggio" and TIPO == "registro_in_pergamena_floscia": nota("posizione", "registro aperto sul leggio per la lettura dei conti")
if TAGLI == "dorati" and LUS < 0.3: nota("tagli", "tagli dorati in una casa modesta: un libro ricevuto in dono")

# ---------------------------------------------------------------- colori
def L_(c): return lin(np.array(c, float))
PERG = L_((0.89, 0.84, 0.71)) if CONS < 0.3 else L_((0.86, 0.79, 0.63)) if CONS < 0.7 else L_((0.8, 0.7, 0.52))
INCH = L_((0.2, 0.14, 0.09)); ROSSO = L_((0.68, 0.16, 0.1)); BLU = L_((0.16, 0.26, 0.58)); ORO = L_((0.86, 0.66, 0.27)); VERDE = L_((0.18, 0.42, 0.2))
CUOI = {"bruno": L_((0.36, 0.22, 0.13)), "rosso": L_((0.46, 0.13, 0.09)), "bianco_allumato": L_((0.8, 0.74, 0.6)), "nero": L_((0.11, 0.095, 0.085))}
QUERCIA = L_((0.56, 0.43, 0.29)); OTTONE = L_((0.74, 0.57, 0.3)); FERRO = L_((0.3, 0.29, 0.28))
VELLUTI = [L_((0.44, 0.06, 0.1)), L_((0.1, 0.28, 0.16)), L_((0.12, 0.16, 0.4))]
if CONS > 0.6: OTTONE = OTTONE * L_((0.82, 0.8, 0.72)) / L_((1, 1, 1))

# ---------------------------------------------------------------- scrittura disegnata (pagine, rotoli, fogli)
def scrittura(u, v, sem, stile, larg, alto, righe=None, colonne=None, rubriche=0.07, iniziali=0.0, miniata=False, mano=0.0):
    """Maschere d'inchiostro su una pagina in coordinate 0-1 (u da sinistra della colonna di testo, v dall'alto).
    Restituisce (inchiostro, rosso, colore_iniziali, peso_iniziali, rigatura). larg e alto in metri danno il corpo."""
    n = len(u); ink = np.zeros(n); red = np.zeros(n); ini_c = np.zeros((n, 3)); ini_w = np.zeros(n); rig = np.zeros(n)
    righe = righe or int(np.clip(alto / 0.0068, 8, 46)); colonne = colonne or 1
    mt, mb, mi, me = 0.1, 0.2, 0.12, 0.22
    tu = (u - mi) / (1 - mi - me); tv = (v - mt) / (1 - mt - mb)
    dentro = (tu >= 0) & (tu <= 1) & (tv >= 0) & (tv <= 1)
    gap = 0.07 if colonne == 2 else 0.0
    col = np.where(tu < 0.5, 0, 1) if colonne == 2 else np.zeros(n, int)
    cu = np.where(col == 0, tu / (0.5 - gap / 2), (tu - 0.5 - gap / 2) / (0.5 - gap / 2)) if colonne == 2 else tu
    nel_col = dentro & (cu >= 0) & (cu <= 1)
    li = np.floor(tv * righe).astype(int); fv = tv * righe - li
    rig = (nel_col | dentro) * smooth(0.06, 0.0, np.abs(fv - 0.78)) * 0.5
    rig = np.maximum(rig, dentro * smooth(0.004, 0.0, np.minimum(np.abs(tu), np.abs(tu - 1))) * 0.7)
    caratteri = max(18, int((larg * (1 - mi - me) / colonne) / 0.0021))
    s = cu * caratteri
    lw = 3 + 5 * hsh(li, col, sem); fase = hsh(li, col, sem + 1) * 8
    pw = np.floor((s + fase) / (lw + 1.0)); fw = (s + fase) - pw * (lw + 1.0)
    parola = fw < lw * (0.85 + 0.1 * hsh(pw, li, sem + 2))
    fine_par = hsh(li, col, sem + 3) < 0.12
    lungo = np.where(fine_par, 0.25 + 0.6 * hsh(li, col, sem + 4), 1.0)
    banda = smooth(0.12, 0.2, fv) * smooth(0.82, 0.74, fv)
    lettere = 0.65 + 0.35 * np.abs(np.sin(s * math.pi * 1.7 + li))
    ink = nel_col * parola * (cu <= lungo) * banda * lettere
    rub = hsh(li, col, sem + 5) < rubriche
    red = ink * rub; ink = ink * (~rub)
    if iniziali > 0:
        par = hsh(li - 1, col, sem + 3) < 0.12
        ini = nel_col & (cu < 3.2 / caratteri * 3) & (par | (li == 0)) & (hsh(li, col, sem + 6) < iniziali)
        cc = np.where((hsh(li, col, sem + 7) < 0.5)[:, None], BLU[None], ROSSO[None])
        ini_w = np.maximum(ini_w, ini * 1.0); ini_c = np.where(ini[:, None], cc, ini_c)
        fil = nel_col & (cu < 0.14) & (~ini) & (cu > 3.4 / caratteri * 3) & (hsh(np.floor(v * 300).astype(int), sem + 8) < 0.3) & par
        red = np.maximum(red, fil * 0.6)
        ink = ink * (1 - ini)
    if miniata:
        bi = (tv >= 0) & (tv < 6.0 / righe) & (cu >= 0) & (cu < 0.17) & (col == 0)
        bordo = bi & ((cu < 0.012) | (cu > 0.158) | (tv < 0.0035) | (tv > 6.0 / righe - 0.0035))
        dentro_i = bi & ~bordo
        mot = 0.5 + 0.5 * np.sin(cu * 160) * np.cos(tv * 180)
        ini_w = np.maximum(ini_w, bi * 1.0)
        ini_c = np.where(bordo[:, None], ORO[None], np.where(dentro_i[:, None], np.where((mot > 0.55)[:, None], BLU[None], np.where((mot > 0.25)[:, None], ROSSO[None], ORO[None])), ini_c))
        ink = ink * (1 - bi); red = red * (1 - bi)
        # fregio sul margine interno: un'asta d'oro con foglie a colori
        asta = (u > mi * 0.35) & (u < mi * 0.35 + 0.012) & (v > mt) & (v < 1 - mb)
        fogl = (np.abs(u - mi * 0.35) < 0.05) & (v > mt) & (v < 1 - mb) & (hsh(np.floor(u * 140).astype(int), np.floor(v * 140).astype(int), sem + 9) < 0.18)
        fc = np.where((hsh(np.floor(v * 40).astype(int), sem + 10) < 0.33)[:, None], VERDE[None], np.where((hsh(np.floor(v * 40).astype(int), sem + 11) < 0.5)[:, None], ROSSO[None], BLU[None]))
        ini_c = np.where(asta[:, None], ORO[None], np.where((fogl & ~asta)[:, None], fc, ini_c)); ini_w = np.maximum(ini_w, np.maximum(asta, fogl * 0.9))
    if mano > 0:          # scrittura corsiva di cancelleria: righe meno regolari, inchiostro che scarica
        ink = ink * (0.55 + 0.45 * hsh(np.floor(s / 6).astype(int), li, sem + 12))
    return np.clip(ink, 0, 1), np.clip(red, 0, 1), ini_c, np.clip(ini_w, 0, 1), np.clip(rig, 0, 1)

def colora_pagina(c, u, v, sem, larg, alto, colonne, rubriche, iniziali, miniata, mano=0.0, forza=1.0, sporco=0.0):
    ink, red, ic, iw, rig = scrittura(u, v, sem, None, larg, alto, colonne=colonne, rubriche=rubriche, iniziali=iniziali, miniata=miniata, mano=mano)
    c = mescola(c, rig, c * 0.82, 0.6)
    c = mescola(c, ink * forza, INCH * (1.0 + 0.4 * CONS), 0.92)
    c = mescola(c, red * forza, ROSSO, 0.9)
    c = mescola(c, iw * forza, ic, 0.95)
    if sporco > 0:       # angolo di sotto annerito dalle dita che voltano il foglio
        c = mescola(c, smooth(0.35, 0.0, np.hypot(1 - u, 1 - v)) * sporco, c * 0.55, 0.7)
    return c

# ---------------------------------------------------------------- appoggi
TAV = {}
def pavimento(x0, x1, y0, y1):
    """Pavimento di assi inchiodate sui travetti (assi larghe 18-28 cm, fughe scure)."""
    x = x0; k = 0; PX = []
    while x < x1 - 0.02:
        w = min(RR.uniform(0.18, 0.28), x1 - x)
        bm = scatola(x + 0.0015, x + w - 0.0015, y0, y1, -0.03, 0.0)
        pezzo(f"asse_pavimento_{k + 1}", bm, 0.004, 1, smusso=0.003, spigoli=0.0016,
              extra=lambda P, N, c: mescola(c, smooth(0.3, 0.7, legno.celle(P * [1, 0.25, 1], 0.012, 931)), COL["sporco"], 0.12 + 0.15 * CONS))
        if k: unisci(f"asse_pavimento_{k + 1}", f"asse_pavimento_{k}")
        PX.append((x, x + w)); x += w; k += 1
    TAV["pav"] = [f"asse_pavimento_{i + 1}" for i in range(k)]; TAV["pav_x"] = PX

def assi_sotto(x0, x1):
    """Assi del pavimento sotto un appoggio largo da x0 a x1."""
    return [f"asse_pavimento_{i + 1}" for i, (a, b) in enumerate(TAV["pav_x"]) if b > x0 + 0.008 and a < x1 - 0.008]

def tavolo():
    """Tavolo di assi da scrittoio: piano di due o tre assi su quattro gambe con le traverse, traversi sotto il piano."""
    Lt = RR.uniform(1.05, 1.35); Dt = RR.uniform(0.62, 0.78); Zt = RR.uniform(0.74, 0.79); sp = RR.uniform(0.035, 0.045)
    na = int(RR.integers(2, 4)); ys = np.linspace(-Dt / 2, Dt / 2, na + 1)
    for k in range(na):
        bm = scatola(-Lt / 2, Lt / 2, ys[k] + 0.001, ys[k + 1] - 0.001, Zt - sp, Zt)
        pezzo(f"piano_{k + 1}", bm, 0.003, 0, smusso=0.004, spigoli=0.0018,
              extra=lambda P, N, c: mescola(mescola(c, smooth(0.35, 0.75, legno.celle(P * [0.3, 1, 1], 0.006, 941)) * (N[:, 2] > 0.6), COL["sporco"], 0.1 + 0.15 * CONS),
                                            smooth(0.35, 0.0, np.abs(P[:, 1] + Dt / 2 - 0.1)) * (N[:, 2] > 0.6) * smooth(Lt / 2, 0.1, np.abs(P[:, 0])), COL["sporco"], 0.2 * CONS))
        if k: unisci(f"piano_{k + 1}", f"piano_{k}")
    g = 0.065; ins = 0.07
    for j, (sx, sy) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
        cx, cy = sx * (Lt / 2 - ins), sy * (Dt / 2 - ins)
        pezzo(f"gamba_{j + 1}", scatola(cx - g / 2, cx + g / 2, cy - g / 2, cy + g / 2, 0.0, Zt - sp + 0.001), 0.004, 2, smusso=0.004, spigoli=0.0022,
              extra=lambda P, N, c: mescola(c, smooth(0.16, 0.02, P[:, 2]), COL["sporco"], 0.45))
        unisci(f"gamba_{j + 1}", "piano_*", *assi_sotto(cx - g / 2, cx + g / 2))
    for j, sx in enumerate((-1, 1)):                 # traverse basse sui fianchi e traverso sotto il piano
        cx = sx * (Lt / 2 - ins)
        pezzo(f"traversa_{j + 1}", scatola(cx - 0.02, cx + 0.02, -Dt / 2 + ins - 0.03, Dt / 2 - ins + 0.03, 0.14, 0.2), 0.004, 1, smusso=0.003, spigoli=0.0018)
        unisci(f"traversa_{j + 1}", f"gamba_{1 + j}", f"gamba_{3 + j}")
        pezzo(f"traverso_{j + 1}", scatola(cx - 0.025, cx + 0.025, -Dt / 2 + 0.03, Dt / 2 - 0.03, Zt - sp - 0.05, Zt - sp + 0.0005), 0.004, 1, smusso=0.003, spigoli=0.0015)
        unisci(f"traverso_{j + 1}", "piano_*")
    pezzo("traversa_lunga", scatola(-Lt / 2 + ins, Lt / 2 - ins, -0.02, 0.02, 0.14, 0.2), 0.004, 0, smusso=0.003, spigoli=0.0018)
    unisci("traversa_lunga", "traversa_1", "traversa_2")
    TAV.update(Lt=Lt, Dt=Dt, Zt=Zt, sopra="piano_*")

def leggio():
    """Leggio a colonna: due piedi incrociati a mezzo legno, colonna ottagonale con l'anello, capitello, piano inclinato
    con la battuta in basso dove poggia il piede del libro (leggii di chiese e collegi)."""
    al = math.radians(RR.uniform(28, 38)); Wd = RR.uniform(0.56, 0.68); Dd = RR.uniform(0.42, 0.5); Hc = RR.uniform(0.92, 1.0)
    for k, (dx, dy) in enumerate(((1, 0), (0, 1))):
        l = RR.uniform(0.6, 0.7) / 2; z0, z1 = (0.0, 0.075) if k == 0 else (0.035, 0.11)
        bm = scatola(-l, l, -0.04, 0.04, z0, z1) if dx else scatola(-0.04, 0.04, -l, l, z0, z1)
        pezzo(f"piede_{k + 1}", bm, 0.004, 0 if dx else 1, smusso=0.006, spigoli=0.0025,
              extra=lambda P, N, c: mescola(c, smooth(0.08, 0.0, P[:, 2]), COL["sporco"], 0.4 + 0.3 * CONS))
    unisci("piede_1", *assi_sotto(-0.3, 0.3)); unisci("piede_2", "piede_1")
    ott = [(0.05 * math.cos(math.pi / 8 + k * math.pi / 4), 0.05 * math.sin(math.pi / 8 + k * math.pi / 4)) for k in range(8)]
    pezzo("colonna", prisma(ott, 0.105, Hc), 0.003, 2, smusso=0.003, spigoli=0.0012)
    unisci("colonna", "piede_2")
    pezzo("anello_colonna", girato([(0.45, 0.0), (0.45, 0.054), (0.465, 0.064), (0.48, 0.054), (0.48, 0.0)], 32), 0.003, 2, smusso=0.0, spigoli=0.0)
    unisci("anello_colonna", "colonna")
    pezzo("capitello", scatola(-0.08, 0.08, -0.08, 0.08, Hc - 0.002, Hc + 0.05), 0.003, 2, smusso=0.008, spigoli=0.0015)
    unisci("capitello", "colonna")
    # piano inclinato: centro sopra il capitello, sale verso il fondo (+Y)
    ey = np.array([0, math.cos(al), math.sin(al)]); ez = np.array([0, -math.sin(al), math.cos(al)])
    C0 = np.array([0, 0, Hc + 0.05]) + ez * 0.03
    D0 = C0 - ey * Dd / 2            # spigolo davanti in basso, sulla faccia di sopra
    Rm = np.c_[np.array([1.0, 0, 0]), ey, ez]
    pezzo("piano_leggio", scatola(-Wd / 2, Wd / 2, 0.0, Dd, -0.025, 0.0), 0.003, 0, smusso=0.004, spigoli=0.0015, posa=posa_di(Rm, D0),
          extra=lambda P, N, c: mescola(c, smooth(0.12, 0.0, P[:, 1]) * (N[:, 2] > 0.5), COL["sporco"], 0.2 + 0.3 * CONS))
    pezzo("battuta", scatola(-Wd / 2, Wd / 2, -0.022, 0.0, -0.025, 0.026), 0.003, 0, smusso=0.003, spigoli=0.0012, posa=posa_di(Rm, D0))
    unisci("battuta", "piano_leggio")
    # mensola sotto il piano: un cuneo che lo regge sul capitello
    zc = Hc + 0.05
    cu = [(-0.07, -0.07), (0.07, -0.07), (0.07, 0.07), (-0.07, 0.07)]
    bm = prisma(cu, zc - 0.002, zc + 0.03)
    for v in bm.verts:
        if v.co.z > zc + 0.01: v.co.z = zc + 0.03 + (v.co.y) * math.tan(al) - 0.004
    pezzo("cuneo", bm, 0.003, 1, smusso=0.003, spigoli=0.0)
    unisci("cuneo", "capitello", "piano_leggio")
    TAV.update(Rm=Rm, D0=D0, Wd=Wd, Dd=Dd, al=al, Hc=Hc, sopra="piano_leggio")

_CM = {}
def muro_e_mensola():
    """Muro vero della libreria (muro.faccia: pietra a corsi o intonaco con le cadute) e una mensola di quercia su due
    reggimensola a squadra con il saettone, fermati da cavicchi nel muro."""
    import muro as MU, muro_facce as MF
    from scipy.ndimage import gaussian_filter as _gf, map_coordinates
    XW0, XW1, ZW1, YW = -0.8, 0.8, 1.85, 0.30          # largo quanto il pavimento: ogni asse arriva al muro
    Ls = RR.uniform(0.95, 1.2); Ds = RR.uniform(0.22, 0.27); Zs = RR.uniform(1.05, 1.25); sp = 0.032
    xb = [-Ls / 2 + RR.uniform(0.12, 0.18), Ls / 2 - RR.uniform(0.12, 0.18)]
    impr = [(x - 0.03, x + 0.03, Zs - 0.36, Zs - 0.005) for x in xb]
    du = 0.006; gm = np.random.default_rng(int(SEME_P) + 7101)
    pietra = gm.random() < 0.45
    nome_p = str(gm.choice(["pietra-calcare-chiaro", "pietra-calcare-arenaria", "pietra-arenaria-bruna"])); pi = _matd(nome_p)
    PM = {"concio_h": gm.uniform(0.14, 0.24), "concio_w_su_h": gm.uniform(1.3, 2.0), "giunto_su_h": 0.113, "rilievo_su_h": 0.056, "pietra": pi}
    U, V, dep, col = MU.faccia(XW1 - XW0 + 0.02, ZW1 + 0.02, int(SEME_P) + 7103, PM, du=du, umido=0.2 if pietra else 0.0, corsi="irregolari")
    buchi = 0.0
    if not pietra:
        buchi = float(gm.uniform(0.05, 0.3) * (0.4 + CONS))
        dep, col = MF.intonaca(U, V, dep, col, int(SEME_P) + 7105, _matd("tinte-contenuti_e_segni")["colori"]["intonaco"], 0.012, buchi=buchi)
    m = np.zeros(U.shape)
    for x0_, x1_, z0_, z1_ in impr:
        m = np.maximum(m, ((U + XW0 > x0_ - 0.025) & (U + XW0 < x1_ + 0.025) & (V > z0_ - 0.025) & (V < z1_ + 0.025)).astype(float))
    m = np.clip(_gf(m, 0.012 / du) * 1.5, 0, 1)
    dmax = float(np.percentile(dep, 99.5)); dep = np.minimum(dep, dmax); dep = dep * (1 - m) + dmax * m
    if pietra:
        malta = lin(np.array(pi["malta"]))[None, None, :]
        col = col * (1 - m[..., None]) + malta * m[..., None]
    rie = dmax - dep
    def camp(X, Z):
        q = np.stack([np.clip((np.asarray(X) - XW0) / du, 0, col.shape[0] - 1), np.clip(np.asarray(Z) / du, 0, col.shape[1] - 1)])
        return map_coordinates(rie, q, order=1), np.stack([map_coordinates(col[..., k], q, order=1) for k in range(3)], -1)
    def colore_muro(P, N, c):
        _, c = camp(P[:, 0], P[:, 2])
        c = mescola(c, smooth(0.25, 0.0, np.abs(P[:, 2] - Zs - 0.12)) * smooth(Ls / 2 + 0.1, Ls / 2 - 0.1, np.abs(P[:, 0])), COL["sporco"], 0.15 + 0.2 * CONS)
        return c
    xs = np.arange(XW0, XW1 + 1e-6, du); zs = np.arange(0.0, ZW1 + 1e-6, du)
    X_, Z_ = np.meshgrid(xs, zs, indexing="ij"); r_, _ = camp(X_.ravel(), Z_.ravel())
    bm = griglia(np.stack([X_, YW + r_.reshape(X_.shape), Z_], -1))
    for f in bm.faces:
        if f.normal[1] > 0: f.normal_flip()
    pezzo("muro", bm, 0.004, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["intonaco"], foglio=0.012, extra=colore_muro)
    unisci("muro", *assi_sotto(XW0, XW1))
    difetto("muro", ("muro di " + nome_p.replace("pietra-", "").replace("-", " ") + " a corsi irregolari") if pietra
            else f"intonaco sul pietrame, caduto per il {int(buchi * 100)}% della soglia", "muro vero della libreria (muro.faccia)")
    # mensola e reggimensola
    y0 = YW - Ds
    pezzo("mensola", scatola(-Ls / 2, Ls / 2, y0, YW - 0.001, Zs - sp, Zs), 0.003, 0, smusso=0.004, spigoli=0.0018,
          extra=lambda P, N, c: mescola(c, (N[:, 2] > 0.6) * smooth(0.35, 0.75, legno.celle(P * [0.3, 1, 1], 0.006, 951)), COL["sporco"], 0.1 + 0.15 * CONS))
    unisci("mensola", "muro")
    for j, x in enumerate(xb):
        pezzo(f"reggi_ritto_{j + 1}", scatola(x - 0.022, x + 0.022, YW - 0.04, YW - 0.0004, Zs - 0.35, Zs - sp + 0.0005), 0.003, 2, smusso=0.003, spigoli=0.0015)
        pezzo(f"reggi_braccio_{j + 1}", scatola(x - 0.022, x + 0.022, y0 + 0.02, YW - 0.04 + 0.002, Zs - sp - 0.045, Zs - sp + 0.0005), 0.003, 1, smusso=0.003, spigoli=0.0015)
        a = np.array([x, YW - 0.04, Zs - 0.3]); b = np.array([x, y0 + 0.05, Zs - sp - 0.04])
        dv = b - a; Lb = np.linalg.norm(dv); Rb = ruota_z(dv)
        pezzo(f"saettone_{j + 1}", scatola(-0.018, 0.018, -0.016, 0.016, -0.01, Lb + 0.012), 0.003, 2, smusso=0.003, spigoli=0.0012, posa=posa_di(Rb, a))
        for kk, zc in enumerate((Zs - 0.31, Zs - 0.12)):
            pezzo(f"cavicchio_{j + 1}_{kk + 1}", girato([(0.0, 0.009), (0.01, 0.0095), (0.012, 0.007)], 16), 0.0015, 2, smusso=0.0, spigoli=0.0,
                  posa=posa_di(np.array([[1.0, 0, 0], [0, 0, -1], [0, 1, 0]]), (x, YW - 0.039, zc)))
            unisci(f"cavicchio_{j + 1}_{kk + 1}", f"reggi_ritto_{j + 1}")
        unisci(f"reggi_ritto_{j + 1}", "muro"); unisci(f"reggi_braccio_{j + 1}", f"reggi_ritto_{j + 1}", "mensola")
        unisci(f"saettone_{j + 1}", f"reggi_ritto_{j + 1}", f"reggi_braccio_{j + 1}")
    TAV.update(Ls=Ls, Ds=Ds, Zs=Zs, YW=YW, y0=y0, sopra="mensola", xb=xb)

def ruota_z(dirv):
    z = np.array([0, 0, 1.0]); dirv = np.asarray(dirv, float) / np.linalg.norm(dirv)
    ax = np.cross(z, dirv); s = np.linalg.norm(ax); c_ = float(np.dot(z, dirv))
    if s < 1e-9: return np.eye(3) if c_ > 0 else np.diag([1, -1, -1.0])
    ax /= s; K_ = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
    return np.eye(3) + s * K_ + (1 - c_) * K_ @ K_

# ---------------------------------------------------------------- misure dei libri
def misure_libro(tipo, form=None, spess=None, rg=None):
    rg = rg or RR; form = form or FORM; spess = spess or SPESS
    if tipo == "libro_d_ore_piccolo": L = rg.uniform(0.13, 0.18); W = L * rg.uniform(0.68, 0.76)
    elif tipo == "registro_in_pergamena_floscia" and rg.random() < 0.55: L = rg.uniform(0.28, 0.33); W = rg.uniform(0.11, 0.15)   # vacchetta lunga e stretta
    else:
        L = {"folio": rg.uniform(0.35, 0.44), "quarto": rg.uniform(0.22, 0.3), "ottavo": rg.uniform(0.14, 0.2)}[form]; W = L * rg.uniform(0.66, 0.75)
    Tb = {"sottile": rg.uniform(0.018, 0.032), "medio": rg.uniform(0.04, 0.065), "grosso": rg.uniform(0.075, 0.12)}[spess] * (0.55 if L < 0.2 else 0.85 if L < 0.3 else 1.0)
    return L, W, Tb

# ---------------------------------------------------------------- il codice legato in assi
LIBRI = []          # (nome, top_z o None, ...) per i controlli e le pile
def cuoio_colore(P, N, c, base, x0, x1, y0, y1, faccia_z, cons, sem, tool):
    """Colore del cuoio di un piatto: grana, sfregato agli orli, angoli consumati fino all'asse, unto dove si prende,
    i filetti impressi a secco più scuri."""
    x, y = P[:, 0], P[:, 1]
    c = np.broadcast_to(base, c.shape).copy()
    c = c * (0.9 + 0.12 * legno.celle(P * [1, 1, 3], 0.018, sem))[:, None]
    c = c * (0.94 + 0.08 * legno.celle(P * [1, 1, 3], 0.004, sem + 1))[:, None]
    d_or = np.minimum(np.minimum(x - x0, x1 - x), np.minimum(y - y0, y1 - y))
    scuro = base * (0.55 if base.mean() > 0.3 else 1.25)
    c = mescola(c, smooth(0.008, 0.0, d_or), scuro, 0.35 + 0.4 * cons)
    if tool is not None:
        m = tool(x, y) * (np.abs(N[:, 2]) > 0.6)
        c = mescola(c, m, base * (0.45 if base.mean() < 0.4 else 0.7), 0.8)
    if cons > 0.3:
        dang = np.minimum.reduce([np.hypot(x - xa, y - ya) for xa in (x0, x1) for ya in (y0, y1)])
        lim = 0.016 + 0.03 * cons * (0.6 + 0.8 * legno.celle(P, 0.012, sem + 2))
        c = mescola(c, smooth(lim + 0.002, lim - 0.002, dang), QUERCIA * (0.85 + 0.2 * legno.celle(P * [3, 1, 1], 0.006, sem + 3))[:, None], 1.0)
        c = mescola(c, smooth(lim + 0.006, lim + 0.001, dang), base * 0.6, 0.6)                 # orlo del cuoio strappato, scuro
        c = mescola(c, smooth(0.07, 0.0, np.abs(y - (y0 + y1) / 2) - 0.03) * smooth(0.06, 0.0, x1 - x), COL["sporco"], 0.3 * cons)   # unto dove si prende
        scuf = smooth(0.8, 0.95, legno.celle(P * [6, 1, 1], 0.05, sem + 4))
        c = mescola(c, scuf, base * 1.15 + 0.02, 0.25 * cons)                                    # strisciate chiare
    return c

def tarli(n, x0, x1, y0, y1, sem):
    rg = np.random.default_rng(sem); return np.c_[rg.uniform(x0, x1, n), rg.uniform(y0, y1, n), rg.uniform(0.0007, 0.0011, n)]

def codice(nome, L, W, Tb, posa_lib, opz):
    """Codice chiuso in coordinate del libro: x dal dorso (0) al taglio davanti (W), y dal piede (0) alla testa (L), z dal
    piatto di sotto (0) a quello di sopra (T). posa_lib porta il libro al suo posto. Restituisce il registro del libro."""
    rg = np.random.default_rng(opz["seme"]); ore = opz.get("ore", False)
    tb = (0.0035 if ore else rg.uniform(0.006, 0.0095) if L > 0.25 else rg.uniform(0.0045, 0.0065)) if not opz.get("velluto_sottile") else 0.004
    T = Tb + 2 * tb; xs = 0.003; sq = max(0.0025, 0.012 * L); cons = opz["cons"]
    gape = 0.0 if (opz["chiusura"] == "fermagli_a_cinghia" and (not opz.get("perso") or L >= 0.24)) or opz.get("sotto") else math.radians(rg.uniform(1.5, 5.5) * (0.3 + cons))
    bulge = 0.16 * T; conc = 0.1 * T
    base = opz["colore"]; velluto = opz.get("velluto", False)
    def cerniera(P):
        P = P.copy(); m = (P[:, 2] > T * 0.5) & (P[:, 0] > xs)
        if gape <= 0 or not m.any(): return P
        a = gape * smooth(xs, xs + 0.02, P[m, 0]); dx = P[m, 0] - xs; dz = P[m, 2] - (T - tb)
        P[m, 0] = xs + dx * np.cos(a) - dz * np.sin(a); P[m, 2] = (T - tb) + dx * np.sin(a) + dz * np.cos(a); return P
    def pz(nn): return f"{nome}_{nn}"
    # decorazione a secco dei piatti: tre filetti di cornice, losanghe nel campo e un piccolo ferro (rosetta) in ognuna
    dec = opz.get("decoro", "losanghe")
    m1 = 0.012 + 0.01 * (L > 0.3); m2 = m1 + 0.016 + 0.01 * (L > 0.3); pas = 0.03 + 0.02 * (L > 0.3)
    def tool(x, y):
        if velluto or dec == "liscio": return np.zeros_like(x)
        d = np.minimum(np.minimum(x - xs, W - x), np.minimum(y, L - y))
        t = np.zeros_like(x)
        for mm in (m1, m1 + 0.0022, m2, m2 + 0.0022):
            t = np.maximum(t, smooth(0.0008, 0.0002, np.abs(d - mm)))
        campo = d > m2 + 0.004
        if dec == "losanghe":
            cx, cy = (xs + W) / 2, L / 2; uu = (x - cx) + (y - cy); vv = (x - cx) - (y - cy)
            for q in (uu, vv): t = np.maximum(t, campo * smooth(0.0008, 0.0002, np.abs(((q / pas) % 1 - 0.5) * pas)))
            ru, rv = (np.round(uu / pas - 0.5) + 0.5) * pas, (np.round(vv / pas - 0.5) + 0.5) * pas
            ros = np.hypot(uu - ru, vv - rv); ang = np.arctan2(vv - rv, uu - ru)
            t = np.maximum(t, campo * smooth(0.0045, 0.0035, ros) * (0.5 + 0.5 * (np.cos(6 * ang) > 0.2)))
        return t
    def incidi_piatto(sopra):
        def f(P, N):
            zf = T if sopra else 0.0; fac = np.abs(P[:, 2] - zf) < 0.0016
            P[:, 2] -= (1 if sopra else -1) * 0.0004 * tool(P[:, 0], P[:, 1]) * fac
            if cons > 0.6:
                for tx, ty, tr in tarli(int(10 + 25 * cons), xs + 0.01, W - 0.01, 0.01, L - 0.01, opz["seme"] + (5 if sopra else 6)):
                    d = np.hypot(P[:, 0] - tx, P[:, 1] - ty); P[:, 2] -= (1 if sopra else -1) * 0.0012 * smooth(tr, tr * 0.6, d) * fac
            return P
        return f
    def colore_piatto(sopra):
        def f(P, N, c):
            if velluto:
                c = np.broadcast_to(base, c.shape) * (0.85 + 0.25 * np.abs(N[:, 2]))[:, None] * (0.92 + 0.1 * legno.celle(P, 0.01, opz["seme"]))[:, None]
                d_or = np.minimum(np.minimum(P[:, 0] - xs, W - P[:, 0]), np.minimum(P[:, 1], L - P[:, 1]))
                return mescola(c, smooth(0.01, 0.0, d_or) * cons, base * 0.55 + 0.05, 0.6)
            c = cuoio_colore(P, N, c, base, xs, W, 0.0, L, T if sopra else 0, cons, opz["seme"] + (11 if sopra else 13), tool)
            if cons > 0.6:
                for tx, ty, tr in tarli(int(10 + 25 * cons), xs + 0.01, W - 0.01, 0.01, L - 0.01, opz["seme"] + (5 if sopra else 6)):
                    c = mescola(c, smooth(tr * 1.6, tr * 0.6, np.hypot(P[:, 0] - tx, P[:, 1] - ty)), L_((0.08, 0.06, 0.04)), 0.95)
            return c
        return f
    vox = opz.get("vox", 0.0015)
    pezzo(pz("piatto_sotto"), scatola(xs, W, 0.0, L, 0.0, tb), vox, 0, smusso=0.0012, spigoli=0.0, materia="oggetto", colore=base,
          incidi=incidi_piatto(False), extra=colore_piatto(False), posa=posa_lib)
    pezzo(pz("piatto_sopra"), scatola(xs, W, 0.0, L, T - tb, T), vox, 0, smusso=0.0012, spigoli=0.0, materia="oggetto", colore=base,
          incidi=incidi_piatto(True), extra=colore_piatto(True), posa=posa_di(np.eye(3), (0, 0, 0), pre=lambda P: posa_lib(cerniera(P))))
    # blocco: dorso tondo, taglio davanti concavo
    s = np.linspace(0, 1, 15)
    zz = tb + s * Tb
    cock = 0.0008 + 0.0018 * cons
    fore = [(W - sq - conc * math.sin(math.pi * t), z) for t, z in zip(s, zz)]
    spine = [(xs + 0.0015 - bulge * math.sin(math.pi * t), z) for t, z in zip(s[::-1], zz[::-1])]
    poly = fore + spine
    tg = TAGLI if opz.get("tagli") is None else opz["tagli"]
    def loc_blocco(P, N):
        if cons > 0.2:                     # pergamena ondulata: i fogli si aprono a ventaglio sul taglio davanti
            f_ = smooth(W * 0.6, W - sq, P[:, 0])
            P[:, 0] += f_ * cock * (legno.celle(P * [1, 0.35, 1], 0.005, opz["seme"] + 91) - 0.5) * 1.1
            P[:, 2] += f_ * cock * 0.5 * np.sin(P[:, 1] * 45 + 1.3) * ((P[:, 2] - tb) / max(Tb, 1e-4))
        return P
    def colore_blocco(P, N, c):
        x, y, z = P[:, 0], P[:, 1], P[:, 2]
        c = np.broadcast_to(PERG, c.shape).copy()
        foglio_i = np.floor((z + 0.0004 * np.sin(y * 80 + x * 30)) / 0.0011).astype(int)
        c = c * (0.86 + 0.16 * hsh(foglio_i, opz["seme"]))[:, None]
        taglio = (np.abs(N[:, 0]) > 0.5) | (np.abs(N[:, 1]) > 0.5)
        dav = taglio & (x > W * 0.5)
        if tg == "dipinti_di_rosso": c = mescola(c, taglio & (x > xs + 0.003), L_((0.62, 0.17, 0.12)) * (0.85 + 0.15 * hsh(foglio_i, 3))[:, None], 0.8)
        elif tg == "dorati": c = mescola(c, taglio & (x > xs + 0.003), ORO * (0.8 + 0.25 * hsh(foglio_i, 4))[:, None], 0.85)
        c = mescola(c, x < xs + 0.004, L_((0.5, 0.4, 0.28)), 0.7)                           # dorso del blocco: colla e cuciture
        if cons > 0.3:
            dita = smooth(0.06, 0.0, np.hypot((W - x) * 3, np.minimum(y, L - y) - 0.02)) * dav
            c = mescola(c, dita, COL["sporco"], 0.5 * cons)
            c = mescola(c, dav * smooth(0.3, 0.8, legno.celle(P, 0.02, opz["seme"] + 21)), c * 0.75, 0.5 * cons)
        if opz.get("titolo_taglio"):        # titolo scritto in grande sul taglio davanti (libri ritti col taglio in fuori)
            u_ = (z - tb) / max(Tb, 1e-4); v_ = y / L
            lett = (np.abs(u_ - 0.5) < 0.3) & (v_ > 0.25) & (v_ < 0.8) & (hsh(np.floor(v_ * 14).astype(int), opz["seme"] + 31) < 0.8)
            lett = lett & (np.abs(np.sin(v_ * 14 * math.pi)) > 0.25)
            c = mescola(c, dav & lett, INCH, 0.85)
        return c
    pezzo(pz("blocco"), estrudi_xz(poly, sq, L - sq), vox, 1, smusso=0.0, spigoli=0.0, materia="oggetto", colore=PERG,
          locale=loc_blocco, extra=colore_blocco, posa=posa_lib)
    unisci(pz("blocco"), pz("piatto_sotto"))
    # nervi: corde sotto il cuoio del dorso; capitelli di filo alle teste
    nn = {"tre": 3, "quattro": 4, "cinque": 5}[opz["nervi"]] if L > 0.17 else 3
    yn = np.linspace(0.13 * L, 0.87 * L, nn) + rg.uniform(-0.004, 0.004, nn)
    rc = 0.0022 if L > 0.25 else 0.0016
    th = np.linspace(-math.pi / 2, math.pi / 2, 40)
    def arco(r_extra, y):
        return np.c_[xs - (bulge + r_extra) * np.cos(th), np.full(len(th), y), T / 2 + (T / 2 - tb + 0.0004 + r_extra * 0.3) * np.sin(th) * (Tb / 2 + r_extra) / (Tb / 2 + 1e-9)]
    for k, y in enumerate(yn):
        A = arco(0.0016, y)
        pts = np.r_[[[xs + 0.012, y, tb + 0.0015]], A[:1] * [1, 1, 0] + [0, 0, tb + 0.0015], A, A[-1:] * [1, 1, 0] + [0, 0, T - tb - 0.0015], [[xs + 0.012, y, T - tb - 0.0015]]]
        pezzo(pz(f"nervo_{k + 1}"), tubo(liscia(pts, 0.0015), rc, 10), 0.0009, 1, smusso=0.0, spigoli=0.0, materia="oggetto",
              colore=L_((0.62, 0.55, 0.42)), posa=posa_lib)
        unisci(pz(f"nervo_{k + 1}"), pz("blocco"))
    cap_col = [L_(c_) for c_ in [(0.6, 0.15, 0.1), (0.85, 0.78, 0.6)]] if rg.random() < 0.6 else [L_((0.2, 0.35, 0.22)), L_((0.85, 0.78, 0.6))]
    for k, y in enumerate((sq * 0.7, L - sq * 0.7)):
        A = arco(0.0002, y)
        pezzo(pz(f"capitello_{k + 1}"), tubo(A, 0.0017 if L > 0.2 else 0.0012, 10), 0.0008, 1, smusso=0.0, spigoli=0.0, materia="oggetto", colore=cap_col[0],
              extra=lambda P, N, c: mescola(c, (np.floor((np.arctan2(P[:, 2] - T / 2, xs - P[:, 0]) + 2) * 18) % 2) > 0, cap_col[1], 0.9), posa=posa_lib)
        unisci(pz(f"capitello_{k + 1}"), pz("blocco"))
    # cuoio del dorso: un foglio che gira dal piatto di sopra a quello di sotto, sollevato sui nervi; nel consunto la
    # cuffia di testa è strappata e scopre capitello e nervo (caso vero dei codici consumati)
    ss = []; px = []; pzz = []
    fl = np.arange(xs + 0.018, xs - 1e-6, -0.0015)
    for x in fl: px.append(x); pzz.append(T + 0.0004)
    for t in np.linspace(math.pi / 2, -math.pi / 2, 46)[1:-1]:
        px.append(xs - (bulge + 0.0028) * math.cos(t)); pzz.append(T / 2 + (T / 2 + 0.0004) * math.sin(t))
    for x in fl[::-1]: px.append(x); pzz.append(-0.0004)
    px = np.array(px); pzz = np.array(pzz)
    ygr = np.arange(-0.0012, L + 0.0012 + 1e-6, 0.0013)
    nrm = np.zeros((len(px), 2))
    for i in range(len(px)):
        a, b = max(0, i - 1), min(len(px) - 1, i + 1); t_ = np.array([px[b] - px[a], pzz[b] - pzz[a]]); t_ /= np.linalg.norm(t_) + 1e-12
        nrm[i] = (t_[1], -t_[0])
    sul_dorso = px < xs - 0.0005
    G = np.zeros((len(px), len(ygr), 3))
    for j, y in enumerate(ygr):
        bump = sum(np.exp(-((y - yk) / 0.0032) ** 2) for yk in yn) * (rc * 1.6) * sul_dorso
        G[:, j, 0] = px - nrm[:, 0] * bump; G[:, j, 1] = y; G[:, j, 2] = pzz - nrm[:, 1] * bump
    bm = griglia(G)
    for f in bm.faces:
        cc = f.calc_center_median()
        if (cc.z > T / 2 and f.normal.z > 0.3) or (cc.z < T / 2 and f.normal.z < -0.3) or (cc.x < xs - bulge and f.normal.x < 0): f.normal_flip()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    _n = sum(1 for f in bm.faces if (f.calc_center_median().x < xs - bulge * 0.5 and f.normal.x < 0))
    if _n > len(bm.faces) * 0.05:
        for f in bm.faces: f.normal_flip()
    cuffia = None
    if cons > 0.6 and not velluto:
        bm.faces.ensure_lookup_table(); prof = 0.006 + 0.012 * rg.random(); larg = 0.25 + 0.35 * rg.random(); c0 = rg.uniform(0.3, 0.7)
        via = []
        for f in bm.faces:
            cc = f.calc_center_median()
            if cc.x > xs - 0.0005: continue
            tpar = (cc.z - tb) / max(Tb, 1e-4)
            lim = prof * max(0.0, 1 - ((tpar - c0) / larg) ** 2) + 0.0015 * math.sin(cc.z * 900)
            if cc.y > L - lim: via.append(f)
        if via: bmesh.ops.delete(bm, geom=via, context="FACES"); cuffia = f"cuffia di testa strappata per {prof * 1000:.0f} mm"
    def colore_dorso(P, N, c):
        c = cuoio_colore(P, N, c, base, -1.0, 1.0, 0.0, L, 0, cons, opz["seme"] + 41, None) if not velluto else np.broadcast_to(base, c.shape) * 0.95
        if not velluto:
            sc = smooth(0.7, 1.0, (P[:, 0] < xs - bulge * 0.6) * 1.0) * smooth(0.0012, 0.0045, np.abs((P[:, 1][:, None] - yn[None]) ).min(1))
            c = mescola(c, 1 - sc, base * 1.3 + 0.03, 0.4 * (0.4 + cons))                      # i rilievi dei nervi sfregati più chiari
            if opz.get("titolo_dorso"):
                u_ = (P[:, 2] - tb) / max(Tb, 1e-4); m = (P[:, 0] < xs - bulge * 0.4) & (P[:, 1] > yn[0] + 0.006) & (P[:, 1] < yn[min(1, nn - 1)] - 0.006) & (np.abs(u_ - 0.5) < 0.35)
                c = mescola(c, m, L_((0.88, 0.83, 0.7)), 0.95)                                 # cartellino di carta sul dorso
                c = mescola(c, m & (np.abs(np.sin(u_ * 18)) > 0.6) & (np.abs(np.sin(P[:, 1] * 900)) > 0.3), INCH, 0.8)
        return c
    pezzo(pz("dorso"), bm, None, 1, smusso=0.0, spigoli=0.0, materia="oggetto", colore=base, foglio=0.0015, extra=colore_dorso,
          posa=posa_di(np.eye(3), (0, 0, 0), pre=lambda P: posa_lib(cerniera(P))))
    unisci(pz("dorso"), pz("piatto_sotto"), pz("piatto_sopra")); unisci(pz("piatto_sopra"), pz("blocco") if gape == 0 else pz("dorso"))
    if cuffia: difetto(pz("dorso"), cuffia, "caso vero: cuffia del dorso consumata dal tirare il libro dallo scaffale, scopre capitello e nervi")
    if gape > 0: difetto(pz("piatto_sopra"), f"asse aperta di {math.degrees(gape):.1f}°", "la pergamena si ondula e apre le assi senza fermagli che le tengano")
    parti = [pz("piatto_sopra")]
    # metalli sul piatto di sopra e di sotto
    def sul_piatto(xy, sopra=True, dz=0.0):
        x, y = xy; z = (T + dz) if sopra else (-dz)
        if sopra: return lambda P: posa_lib(cerniera(P + np.array([x, y, z])))
        return lambda P: posa_lib((P * np.array([1, 1, -1])) + np.array([x, y, z]))
    bor = opz["borchie"]
    if bor == "cinque_per_piatto":
        rb = (0.007 if L < 0.2 else 0.011 if L < 0.32 else 0.015); hb = rb * 0.7; m = rb + 0.012
        posti = [(xs + m + 0.004, m), (W - m, m), (xs + m + 0.004, L - m), (W - m, L - m), ((xs + W) / 2, L / 2)]
        for sopra in ((True, False) if not opz.get("sotto_nascosto") else (True,)):
            for k, xy in enumerate(posti):
                prof = [(0.0, rb), (0.0012, rb), (0.0016, rb * 0.82), (hb * 0.45, rb * 0.7), (hb * 0.8, rb * 0.45), (hb, rb * 0.12), (hb, 0.0)]
                nm = pz(f"borchia_{'su' if sopra else 'giu'}_{k + 1}")
                pezzo(nm, girato(prof, 28), None, 2, smusso=0.0, spigoli=0.0, materia="metallo", colore=OTTONE,
                      extra=lambda P, N, c: mescola(c, smooth(0.3, 0.9, legno.celle(P, 0.004, 77)), c * 0.5, 0.35 * (0.3 + cons)),
                      posa=sul_piatto(xy, sopra, -0.0002))
                unisci(nm, pz("piatto_sopra") if sopra else pz("piatto_sotto"))
        opz["alto_metalli"] = hb
    elif bor == "cantonali_di_ottone":
        lc = 0.05 if L > 0.25 else 0.035
        for sopra in ((True, False) if not opz.get("sotto_nascosto") else (True,)):
            for k, (cx, cy, sx, sy) in enumerate(((xs, 0, 1, 1), (W, 0, -1, 1), (xs, L, 1, -1), (W, L, -1, -1))):
                if cx == xs: continue                    # verso il dorso non ci sono angoli liberi: solo i due sul taglio davanti
                tt = np.linspace(0, 1, 18)
                pts = [(0.0, 0.0), (lc, 0.0)] + [(lc * (1 - t) + 0.006 * math.sin(t * math.pi * 3) * (1 - t), lc * t + 0.006 * math.sin(t * math.pi * 3) * t) for t in tt[1:-1]] + [(0.0, lc)]
                pts = [(cx + sx * a - (0.0006 if sx < 0 else -0.0006) * 0, cy + sy * b) for a, b in pts]
                if sx * sy < 0: pts = pts[::-1]
                bm = prisma(pts, 0.0, 0.0012)
                nm = pz(f"cantonale_{'su' if sopra else 'giu'}_{k + 1}")
                pezzo(nm, bm, None, 2, smusso=0.0, spigoli=0.0, materia="metallo", colore=OTTONE,
                      extra=lambda P, N, c: mescola(c, smooth(0.3, 0.9, legno.celle(P, 0.004, 78)), c * 0.55, 0.35 * (0.3 + cons)),
                      posa=sul_piatto((0, 0), sopra, -0.0002))
                unisci(nm, pz("piatto_sopra") if sopra else pz("piatto_sotto"))
                bx, by = cx + sx * lc * 0.33, cy + sy * lc * 0.33
                prof = [(0.0, 0.007), (0.001, 0.007), (0.004, 0.0045), (0.0055, 0.0015), (0.0055, 0.0)]
                nb = pz(f"umbone_{'su' if sopra else 'giu'}_{k + 1}")
                pezzo(nb, girato(prof, 24), None, 2, smusso=0.0, spigoli=0.0, materia="metallo", colore=OTTONE, posa=sul_piatto((bx, by), sopra, 0.0009))
                unisci(nb, nm)
        opz["alto_metalli"] = 0.0065
    # targhetta del titolo sotto una lamina di corno con la cornice d'ottone (libri coricati delle librerie)
    if opz.get("targhetta"):
        tx0, tx1, ty0, ty1 = xs + W * 0.3, xs + W * 0.75, L * 0.72, L * 0.72 + 0.026
        bm = scatola(tx0, tx1, ty0, ty1, 0.0, 0.0008)
        nm = pz("cartellino")
        pezzo(nm, bm, None, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=PERG,
              extra=lambda P, N, c: mescola(c, (np.abs(((P[:, 1] - ty0) / 0.026) - 0.5) < 0.22) & (np.abs(np.sin((P[:, 0] - tx0) * 700)) > 0.35) & ((P[:, 0] - tx0) < (tx1 - tx0) * 0.8), INCH, 0.85), posa=sul_piatto((0, 0), True, -0.0002))
        unisci(nm, pz("piatto_sopra"))
        fr = []
        for (a, b) in (((tx0, ty0), (tx1, ty0)), ((tx1, ty0), (tx1, ty1)), ((tx1, ty1), (tx0, ty1)), ((tx0, ty1), (tx0, ty0))):
            fr.append(piatto(fitto(np.array([[a[0], a[1], 0.0011], [b[0], b[1], 0.0011]]), 0.0015), 0.0035, 0.0011, su=(0, 1.0, 0) if abs(b[0] - a[0]) > 1e-6 else (1.0, 0, 0)))
        nf = pz("cornice_cartellino")
        pezzo(nf, unisci_bm(fr), None, 2, smusso=0.0, spigoli=0.0, materia="metallo", colore=OTTONE, posa=sul_piatto((0, 0), True, -0.0002))
        unisci(nf, nm)
    # chiusura
    ch = opz["chiusura"]; yf = [L / 2] if L < 0.24 else [L * 0.28, L * 0.72]
    if ch == "fermagli_a_cinghia":
        for k, y in enumerate(yf):
            perso = opz.get("perso") and k == len(yf) - 1
            wst = 0.012 if L > 0.24 else 0.009
            # contropiastra sul taglio del piatto di sotto, col dente che prende il puntale
            nm = pz(f"contropiastra_{k + 1}")
            pezzo(nm, unisci_bm([scatola(W - 0.0003, W + 0.0012, y - wst * 0.8, y + wst * 0.8, -0.0003, tb + 0.0003),
                                  scatola(W - 0.012, W + 0.0012, y - wst * 0.8, y + wst * 0.8, -0.0012, 0.0)]),
                  None, 2, smusso=0.0, spigoli=0.0, materia="metallo", colore=OTTONE, posa=posa_lib)
            unisci(nm, pz("piatto_sotto"))
            # piastrina di fissaggio sul piatto di sopra con tre chiodini
            nt = pz(f"piastrina_{k + 1}")
            px0 = W - (0.05 if L > 0.24 else 0.035)
            pezzo(nt, scatola(px0 - 0.012, px0 + 0.004, y - wst * 0.75, y + wst * 0.75, T, T + 0.0011), None, 2, smusso=0.0, spigoli=0.0, materia="metallo", colore=OTTONE,
                  posa=posa_di(np.eye(3), (0, 0, 0), pre=lambda P: posa_lib(cerniera(P))))
            unisci(nt, pz("piatto_sopra"))
            if perso:      # cinghia tagliata: resta un mozzicone sotto la piastrina, la contropiastra è sola
                bm = piatto(fitto(np.array([[px0 - 0.004, y, T + 0.0006], [px0 + 0.018, y, T + 0.0005]]), 0.0012), wst, 0.0018, su=(0, 1.0, 0))
                ns = pz(f"cinghia_mozza_{k + 1}")
                pezzo(ns, bm, None, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=CUOI["bruno"] * 0.8,
                      extra=lambda P, N, c: mescola(c, smooth(px0 + 0.012, px0 + 0.018, P[:, 0]), c * 0.6, 0.6), posa=posa_di(np.eye(3), (0, 0, 0), pre=lambda P: posa_lib(cerniera(P))))
                unisci(ns, nt); difetto(ns, "fermaglio perso: resta la cinghia tagliata e la contropiastra", "caso vero dei codici: il puntale si stacca e la cinghia si taglia via")
                continue
            if opz.get("aperto"): continue
            pts = [[px0 - 0.006, y, T + 0.0018], [W - 0.004, y, T + 0.0018], [W + 0.0022, y, T - 0.002], [W + 0.0026, y, T - 0.012], [W + 0.0026, y, tb * 0.9]]
            pts = liscia(np.array(pts), 0.0012)
            ncg = pz(f"cinghia_{k + 1}")
            pezzo(ncg, piatto(pts, wst, 0.0018, su=(0, 1.0, 0)), None, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=CUOI["bruno"] if CUOIO != "bruno" else CUOI["rosso"] * 0.9,
                  extra=lambda P, N, c: mescola(c, smooth(0.6, 0.9, legno.celle(P, 0.004, 79)), c * 0.6, 0.4 * cons), posa=posa_lib)
            unisci(ncg, nt)
            # puntale: lamina d'ottone piegata sulla punta della cinghia, col gancio che entra nel dente
            zp0 = tb * 0.9; zp1 = min(T - 0.006, tb + 0.022)
            npu = pz(f"puntale_{k + 1}")
            pezzo(npu, unisci_bm([scatola(W + 0.0008, W + 0.0045, y - wst * 0.62, y + wst * 0.62, zp0 - 0.001, zp1),
                                   scatola(W - 0.0002, W + 0.0045, y - wst * 0.3, y + wst * 0.3, zp0 - 0.0035, zp0)]),
                  None, 2, smusso=0.0, spigoli=0.0, materia="metallo", colore=OTTONE,
                  extra=lambda P, N, c: mescola(c, np.abs(np.sin(P[:, 2] * 1400)) > 0.92, c * 0.5, 0.6), posa=posa_lib)
            unisci(npu, ncg, nm)
    elif ch == "lacci":
        for k, y in enumerate(yf):
            col_l = CUOI["bianco_allumato"] * (0.95 if CONS < 0.5 else 0.8)
            a = np.array([W + 0.0006, y - 0.004, T - tb * 0.5]); b = np.array([W + 0.0006, y + 0.004, tb * 0.5])
            knot = np.array([W + 0.006, y, T / 2])
            nl1, nl2, nk = pz(f"laccio_su_{k + 1}"), pz(f"laccio_giu_{k + 1}"), pz(f"nodo_{k + 1}")
            pezzo(nl1, tubo(liscia(np.array([a + [-0.0025, 0, 0], a + [0.002, 0, 0], knot + [0, -0.002, 0.002]]), 0.001), 0.0014, 8), None, 2, smusso=0.0, spigoli=0.0,
                  materia="oggetto", colore=col_l, posa=posa_lib)
            pezzo(nl2, tubo(liscia(np.array([b + [-0.0025, 0, 0], b + [0.002, 0, 0], knot + [0, 0.002, -0.002]]), 0.001), 0.0014, 8), None, 2, smusso=0.0, spigoli=0.0,
                  materia="oggetto", colore=col_l, posa=posa_lib)
            unisci(nl1, pz("piatto_sopra")); unisci(nl2, pz("piatto_sotto"))
            zt = -knot[2] + (opz.get("z_appoggio_loc", 0.0))
            coda = [knot, knot + [0.008, 0.004, -0.004], knot + [0.014, 0.01, -T / 2 + 0.0016]] if not opz.get("ritto") else [knot, knot + [0.006, 0.003, -0.002], knot + [0.009, 0.004, -0.02]]
            pezzo(nk, unisci_bm([anello_toro(0.0028, 0.0013, centro=tuple(knot), asse="y", lati=18, giri=8),
                                  tubo(liscia(np.array(coda), 0.001), 0.0013, 8),
                                  tubo(liscia(np.array([knot, knot + [0.007, -0.006, -0.003], knot + [0.011, -0.014, -T / 2 + 0.0016]] if not opz.get("ritto") else [knot, knot + [0.005, -0.004, -0.003], knot + [0.007, -0.006, -0.018]]), 0.001), 0.0013, 8)]),
                  None, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=col_l, posa=posa_lib)
            unisci(nk, nl1, nl2)
    # segnalibri: nastri che escono dalla testa e ricadono
    if opz.get("segnalibri", "niente") != "niente" and not opz.get("aperto"):
        nnas = int(rg.integers(2, 4)) if opz["segnalibri"] == "nastri" else 1
        for k in range(nnas):
            x = xs + W * rg.uniform(0.25, 0.7); zi = tb + Tb * rg.uniform(0.25, 0.8)
            if opz.get("ritto"):
                pts = [[x, L - 0.02, zi], [x, L + 0.003, zi], [x + 0.004, L + 0.008, zi + 0.002], [x + 0.008 + 0.01 * k, L + 0.004, T + 0.002]]
            else:
                lz = -zi + 0.001
                pts = [[x, L - 0.02, zi], [x, L + 0.002, zi], [x + 0.003 * k, L + 0.012, zi * 0.6], [x + 0.006 * k, L + 0.024, 0.0012], [x + 0.01 * k + 0.004, L + rg.uniform(0.05, 0.09), 0.0009]]
            if opz["segnalibri"] == "nastri":
                colk = [L_((0.55, 0.08, 0.1)), L_((0.16, 0.35, 0.2)), L_((0.75, 0.6, 0.25))][k % 3]
                bmn = piatto(liscia(np.array(pts), 0.0012), 0.0055, 0.0007, su=(1.0, 0, 0)); nm = pz(f"nastro_{k + 1}")
            else:
                colk = PERG * 0.95; bmn = piatto(liscia(np.array(pts), 0.0012), 0.012, 0.0006, su=(1.0, 0, 0)); nm = pz("striscia_segnalibro")
            pezzo(nm, bmn, None, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=colk,
                  extra=lambda P, N, c: mescola(c, smooth(0.6, 1.0, legno.celle(P, 0.004, 80 + k)), c * 0.7, 0.3 * cons), posa=posa_lib)
            unisci(nm, pz("blocco"))
            if not opz.get("ritto") and opz.get("appoggio"): unisci(nm, pz("blocco"))
    LIBRI.append({"nome": nome, "L": L, "W": W, "T": T, "tb": tb})
    return {"T": T + opz.get("alto_metalli", 0.0), "T_piatto": T, "tb": tb, "gape": gape, "cuffia": cuffia}

# ---------------------------------------------------------------- registro in pergamena floscia
def registro(nome, L, W, Tb, posa_lib, opz):
    """Registro in pergamena floscia: coperta di pergamena senza assi che gira attorno al blocco con la ribalta sul
    taglio davanti, rinforzo di cuoio allumato sul dorso cucito con le cinghie, laccio che gira e si ferma a un bottone."""
    rg = np.random.default_rng(opz["seme"]); cons = opz["cons"]; sp = 0.0009; T = Tb + 2 * sp; sq = 0.003
    def pz(nn): return f"{nome}_{nn}"
    # blocco (dorso piatto o appena tondo, i quaderni del registro si vedono sul dorso dentro la coperta)
    s = np.linspace(0, 1, 13); zz = sp + s * Tb
    poly = [(W - 0.002 - 0.05 * Tb * math.sin(math.pi * t), z) for t, z in zip(s, zz)] + [(0.0015 - 0.08 * Tb * math.sin(math.pi * t), z) for t, z in zip(s[::-1], zz[::-1])]
    def colore_blocco(P, N, c):
        c = np.broadcast_to(PERG * 0.97, c.shape).copy(); fi = np.floor(P[:, 2] / 0.0012).astype(int)
        c = c * (0.85 + 0.16 * hsh(fi, opz["seme"]))[:, None]
        c = mescola(c, ((np.abs(N[:, 0]) > 0.5) | (np.abs(N[:, 1]) > 0.5)) * smooth(0.3, 0.8, legno.celle(P, 0.015, opz["seme"] + 3)), COL["sporco"], 0.4 * cons)
        return c
    def loc_b(P, N):
        f_ = smooth(W * 0.5, W, P[:, 0]); P[:, 0] += f_ * (0.001 + 0.002 * cons) * (legno.celle(P * [1, 0.35, 1], 0.005, opz["seme"] + 92) - 0.5) * 1.1; return P
    pezzo(pz("blocco"), estrudi_xz(poly, sq * 0.5, L - sq * 0.5), opz.get("vox", 0.0015), 1, smusso=0.0, spigoli=0.0, materia="oggetto", colore=PERG,
          extra=colore_blocco, locale=loc_b, posa=posa_lib)
    # coperta: percorso in sezione (x, z): ribalta sul piatto di sopra, piatto di sopra, dorso, piatto di sotto, taglio davanti
    rb = 0.5 * T + 0.0012; px = []; pzv = []
    fl0 = W * rg.uniform(0.18, 0.28)
    for x in np.arange(W - fl0, W + 0.0035, 0.0018): px.append(x); pzv.append(T + 0.0019)          # ribalta sopra al piatto (rimboccata)
    for t in np.linspace(math.pi / 2, -math.pi / 2, 16)[1:-1]: px.append(W + 0.0035 + (0.0012 + 0.0010) * math.cos(t)); pzv.append(T + 0.0019 - (0.001) * (1 - math.sin(t)) * 0)
    px2 = []; pz2 = []
    for x in np.arange(W + 0.003, 0.0, -0.0018): px2.append(x); pz2.append(T + 0.0004)
    for t in np.linspace(math.pi / 2, -math.pi / 2, 30)[1:-1]: px2.append(-0.0004 - 0.08 * Tb * math.cos(t) - 0.0004); pz2.append(T / 2 + (T / 2 + 0.0004) * math.sin(t))
    for x in np.arange(0.0, W + 0.0035, 0.0018): px2.append(x); pz2.append(-0.0004)
    for z in np.arange(0.0, T + 0.0005, 0.0018): px2.append(W + 0.0038); pz2.append(z)              # la ribalta sale sul taglio davanti
    for x in np.arange(W + 0.0025, W - fl0, -0.0018): px2.append(x); pz2.append(T + 0.0019)
    px = np.array(px2); pzv = np.array(pz2)
    ygr = np.arange(-0.0015, L + 0.0015 + 1e-6, 0.0016)
    G = np.zeros((len(px), len(ygr), 3)); G[..., 0] = px[:, None]; G[..., 1] = ygr[None]; G[..., 2] = pzv[:, None]
    if cons > 0.3:          # angoli della coperta arricciati e pergamena mossa
        dang = np.minimum(np.hypot(W - G[..., 0], G[..., 1]), np.hypot(W - G[..., 0], L - G[..., 1]))
        su = G[..., 2] > T / 2
        G[..., 2] += np.where(su, 1, -1) * smooth(0.04, 0.0, dang) * (0.002 + 0.004 * cons) * (G[..., 0] < W)
        G[..., 2] += np.where(su, 1, -1) * 0.0007 * cons * np.sin(G[..., 0] * 70 + G[..., 1] * 31) * (G[..., 0] < W) * (G[..., 0] > 0.005)
    bm = griglia(G)
    for f in bm.faces:
        cc = f.calc_center_median()
        if (cc.z > T * 0.75 and f.normal.z > 0) or (cc.z < T * 0.25 and f.normal.z < 0): f.normal_flip()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if sum(1 for f in bm.faces if f.calc_center_median().z > T + 0.001 and f.normal.z > 0) > len(bm.faces) * 0.1:
        for f in bm.faces: f.normal_flip()
    titolo_anno = rg.integers(1380, 1490)
    def colore_coperta(P, N, c):
        c = np.broadcast_to(PERG * 1.02, c.shape).copy()
        c = c * (0.9 + 0.12 * legno.celle(P, 0.02, opz["seme"] + 5))[:, None]
        c = mescola(c, smooth(0.4, 0.9, legno.celle(P, 0.05, opz["seme"] + 6)), L_((0.62, 0.5, 0.34)), 0.35 * cons + 0.08)
        d_or = np.minimum(np.minimum(P[:, 1], L - P[:, 1]), np.abs(P[:, 0] - W - 0.0035))
        c = mescola(c, smooth(0.015, 0.0, d_or), COL["sporco"], 0.25 + 0.45 * cons)
        su = (P[:, 2] > T) & (P[:, 0] < W - fl0 - 0.004)
        u_ = (P[:, 0]) / W; v_ = (L - P[:, 1]) / L
        tit = su & (u_ > 0.15) & (u_ < 0.75) & (v_ > 0.12) & (v_ < 0.42) & (np.abs(((v_ - 0.12) / 0.075) % 1 - 0.5) < 0.22)
        tit = tit & (np.abs(np.sin(u_ * W / 0.006 * math.pi)) > 0.3) & (hsh(np.floor(u_ * W / 0.012).astype(int), np.floor(v_ / 0.075).astype(int), opz["seme"]) < 0.8)
        c = mescola(c, tit, INCH, 0.85)
        return c
    pezzo(pz("coperta"), bm, None, 1, smusso=0.0, spigoli=0.0, materia="oggetto", colore=PERG, foglio=0.0009, extra=colore_coperta, posa=posa_lib)
    unisci(pz("coperta"), pz("blocco"))
    # rinforzo allumato sul dorso con le cinghie passate a punto
    rx0 = 0.03; G2 = []
    for t in np.linspace(math.pi / 2, -math.pi / 2, 30):
        G2.append((-0.0004 - 0.08 * Tb * math.cos(t) - 0.0004 - 0.0018 * math.cos(t), T / 2 + (T / 2 + 0.0022) * math.sin(t)))
    pre = [(x, T + 0.0022) for x in np.arange(rx0, 0.0, -0.0018)]; post = [(x, -0.0022) for x in np.arange(0.0, rx0, 0.0018)]
    sez = np.array(pre + G2 + post)
    yr = np.arange(L * 0.08, L * 0.92, 0.0016)
    G3 = np.zeros((len(sez), len(yr), 3)); G3[..., 0] = sez[:, 0, None]; G3[..., 1] = yr[None]; G3[..., 2] = sez[:, 1, None]
    bm = griglia(G3)
    for f in bm.faces:
        cc = f.calc_center_median()
        if (cc.z > T * 0.75 and f.normal.z < 0) or (cc.z < T * 0.25 and f.normal.z > 0): f.normal_flip()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    yc = np.linspace(L * 0.16, L * 0.84, int(rg.integers(3, 5)))
    def colore_rinf(P, N, c):
        c = np.broadcast_to(CUOI["bianco_allumato"] * 0.92, c.shape).copy() * (0.9 + 0.12 * legno.celle(P, 0.01, opz["seme"] + 7))[:, None]
        c = mescola(c, smooth(0.6, 0.9, legno.celle(P, 0.03, opz["seme"] + 8)), COL["sporco"], 0.35 + 0.3 * cons)
        st = (np.abs(P[:, 1][:, None] - yc[None]) < 0.004).any(1) & (np.abs(np.sin(P[:, 2] * 600)) > 0.4)
        return mescola(c, st, CUOI["bianco_allumato"] * 1.05, 0.6)
    pezzo(pz("rinforzo_dorso"), bm, None, 1, smusso=0.0, spigoli=0.0, materia="oggetto", colore=CUOI["bianco_allumato"], foglio=0.0012, extra=colore_rinf, posa=posa_lib)
    unisci(pz("rinforzo_dorso"), pz("coperta"))
    for k, y in enumerate(yc):      # cinghie: tre punti lunghi di striscia allumata che passano dentro e fuori
        A = [(x, y, T + 0.0036) for x in np.linspace(rx0 - 0.004, 0.0, 6)] + [(-0.0004 - (0.08 * Tb + 0.0034) * math.cos(t), y, T / 2 + (T / 2 + 0.0036) * math.sin(t)) for t in np.linspace(math.pi / 2, -math.pi / 2, 24)] + [(x, y, -0.0036) for x in np.linspace(0.0, rx0 - 0.004, 6)]
        nm = pz(f"cinghia_dorso_{k + 1}")
        pezzo(nm, piatto(liscia(np.array(A), 0.0012), 0.005, 0.0012, su=(0, 1.0, 0)), None, 1, smusso=0.0, spigoli=0.0, materia="oggetto", colore=CUOI["bianco_allumato"] * 0.85, posa=posa_lib)
        unisci(nm, pz("rinforzo_dorso"))
    # laccio attorno e bottone d'osso
    if opz["chiusura"] in ("lacci", "fermagli_a_cinghia"):
        yl = L * 0.5; oz = 0.0032
        A = [(x, yl, T + 0.0019 + oz) for x in np.linspace(W - fl0 * 0.7, 0.002, 24)] + [(-0.0008 - (0.08 * Tb + 0.002 + oz) * math.cos(t), yl, T / 2 + (T / 2 + 0.0004 + oz) * math.sin(t)) for t in np.linspace(math.pi / 2, -math.pi / 2, 24)[1:-1]] + \
            [(x, yl, -0.0004 - oz) for x in np.linspace(0.002, W, 24)] + [(W + 0.0038 + oz, yl, z) for z in np.linspace(0.0, T, 6)] + [(W - 0.002, yl, T + 0.0019 + oz)]
        nm = pz("laccio")
        pezzo(nm, piatto(liscia(np.array(A), 0.0012), 0.004, 0.0013, su=(0, 1.0, 0)), None, 1, smusso=0.0, spigoli=0.0, materia="oggetto", colore=CUOI["bruno"] * 0.9,
              extra=lambda P, N, c: mescola(c, smooth(0.5, 0.9, legno.celle(P, 0.006, 81)), c * 0.6, 0.4 * cons), posa=posa_lib)
        unisci(nm, pz("coperta"))
        nb = pz("bottone_osso")
        bx = W - fl0 * 0.7 - 0.006
        pezzo(nb, girato([(0.0, 0.0055), (0.002, 0.006), (0.0035, 0.0045), (0.004, 0.0)], 20), None, 2, smusso=0.0, spigoli=0.0, materia="corno", colore=L_((0.86, 0.8, 0.66)),
              posa=lambda P: posa_lib(P + np.array([bx, yl, T + 0.0019 + 0.0009])))
        unisci(nb, pz("coperta"), nm)
    LIBRI.append({"nome": nome, "L": L, "W": W, "T": T, "tb": sp})
    return {"T": T + 0.006, "T_piatto": T + 0.0028, "tb": sp, "gape": 0.0, "cuffia": None}

# ---------------------------------------------------------------- libro aperto (sul leggio)
def libro_aperto(nome, L, W, Tb, posa_lib, opz):
    """Libro aperto in coordinate del leggio: x attraverso (piega a 0), y in salita dal piede alla testa, z fuori dal piano.
    Le due metà del blocco si alzano dalla piega e scendono verso il taglio; la pagina di sopra porta la scrittura."""
    rg = np.random.default_rng(opz["seme"]); cons = opz["cons"]; floscio = opz.get("floscio", False)
    tb = 0.0009 if floscio else (rg.uniform(0.006, 0.0095) if L > 0.25 else 0.005); sq = max(0.0025, 0.012 * L); base = opz["colore"]
    def pz(nn): return f"{nome}_{nn}"
    sw = Tb * 0.9 + 0.004            # larghezza del dorso disteso fra i piatti
    xb = sw / 2
    # piatti distesi sul leggio
    for k, sx in enumerate((-1, 1)):
        x0, x1 = sorted((sx * xb, sx * (xb + W)))
        if floscio:
            G = np.zeros((int((x1 - x0) / 0.0018) + 2, int(L / 0.0018) + 3, 3))
            xx = np.linspace(x0, x1, G.shape[0]); yy = np.linspace(-0.0015, L + 0.0015, G.shape[1])
            G[..., 0] = xx[:, None]; G[..., 1] = yy[None]; G[..., 2] = 0.0
            bm = griglia(G)
            for f in bm.faces:
                if f.normal.z > 0: f.normal_flip()
            pezzo(pz(f"coperta_{k + 1}"), bm, None, 0, smusso=0.0, spigoli=0.0, materia="oggetto", colore=PERG, foglio=0.0009,
                  extra=lambda P, N, c: mescola(np.broadcast_to(PERG * 1.02, c.shape).copy(), smooth(0.012, 0.0, np.minimum(P[:, 1], L - P[:, 1])), COL["sporco"], 0.3 + 0.4 * cons), posa=posa_lib)
        else:
            pezzo(pz(f"piatto_{k + 1}"), scatola(x0, x1, 0.0, L, 0.0, tb), opz.get("vox", 0.0015), 0, smusso=0.0012, spigoli=0.0, materia="oggetto", colore=base,
                  extra=lambda P, N, c, x0=x0, x1=x1: cuoio_colore(P, N, c, base, x0, x1, 0.0, L, 0, cons, opz["seme"] + 50 + int(x0 > 0), None), posa=posa_lib)
    nomi_p = [pz("coperta_1"), pz("coperta_2")] if floscio else [pz("piatto_1"), pz("piatto_2")]
    if not floscio:
        bm = griglia(np.stack([*np.meshgrid(np.linspace(-xb - 0.012, xb + 0.012, 30), np.linspace(-0.0012, L + 0.0012, int(L / 0.0015) + 2), indexing="ij"),
                               np.full((30, int(L / 0.0015) + 2), 0.0015)], -1))
        for f in bm.faces:
            if f.normal.z > 0: f.normal_flip()
        pezzo(pz("dorso"), bm, None, 0, smusso=0.0, spigoli=0.0, materia="oggetto", colore=base, foglio=0.0015,
              extra=lambda P, N, c: cuoio_colore(P, N, c, base, -1, 1, 0, L, 0, cons, opz["seme"] + 52, None), posa=posa_lib)
        unisci(pz("dorso"), *nomi_p)
    # due metà del blocco
    rho = rg.uniform(0.3, 0.7); zb = tb
    nomi_b = []
    for k, sx in enumerate((-1, 1)):
        hb = Tb * (rho if sx < 0 else 1 - rho); Wp = W - sq
        u = np.linspace(0, 1, 40)
        top = zb + hb * (0.4 + 0.6 * (1 - (1 - np.clip(u / 0.3, 0, 1)) ** 2)) - hb * 0.18 * np.clip((u - 0.3) / 0.7, 0, 1) ** 1.5 + 0.004 * (1 - np.clip(u / 0.08, 0, 1)) ** 2 * 0
        top[0] = zb + hb * 0.4 + 0.0015
        xs_ = u * Wp
        poly = [(0.0, 0.003)] + [(min(xb, Wp), zb)] + [(Wp, zb)] + [(x, z) for x, z in zip(xs_[::-1], top[::-1])]
        poly = [(sx * x, z) for x, z in poly]
        if sx < 0: poly = poly[::-1]
        sem = opz["seme"] + 60 + k
        def loc_b(P, N, sx=sx, hb=hb, Wp=Wp):
            uu = np.abs(P[:, 0]) / Wp
            c_ = smooth(0.75, 1.0, uu) * smooth(L * 0.55, L, P[:, 1]) * (P[:, 2] > zb + hb * 0.3)
            P[:, 2] += c_ * (0.002 + 0.004 * cons)                                 # angolo di testa del foglio che si arriccia
            if cons > 0.2: P[:, 2] += (P[:, 2] > zb + hb * 0.3) * 0.0008 * cons * np.sin(P[:, 1] * 60 + uu * 9)
            return P
        def colore_b(P, N, c, sx=sx, hb=hb, Wp=Wp, sem=sem):
            c = np.broadcast_to(PERG, c.shape).copy()
            c = c * (0.93 + 0.07 * legno.celle(P, 0.03, sem))[:, None]
            sopra = N[:, 2] > 0.55
            fi = np.floor(P[:, 2] / 0.0011).astype(int)
            taglio = ~sopra
            c = mescola(c, taglio, c * (0.82 + 0.16 * hsh(fi, sem)[:, None]), 1.0)
            if TAGLI == "dipinti_di_rosso" and not floscio: c = mescola(c, taglio & (np.abs(N[:, 0]) + np.abs(N[:, 1]) > 0.6), L_((0.62, 0.17, 0.12)), 0.75)
            elif TAGLI == "dorati" and not floscio: c = mescola(c, taglio & (np.abs(N[:, 0]) + np.abs(N[:, 1]) > 0.6), ORO, 0.8)
            u_ = np.abs(P[:, 0]) / Wp; v_ = (L - sq - P[:, 1]) / (L - 2 * sq)
            if floscio:
                c2 = colora_pagina(c, u_, v_, sem, Wp, L, 1, 0.02, 0.0, False, mano=1.0, sporco=cons)
            else:
                c2 = colora_pagina(c, u_, v_, sem, Wp, L, 2 if PAG == "testo_a_due_colonne_con_rubriche" else 1,
                                   0.08 if PAG == "testo_a_due_colonne_con_rubriche" else 0.03, 0.35 if PAG != "testo_a_piena_pagina" else 0.12,
                                   PAG == "iniziali_miniate" and sx > 0, sporco=cons)
            c = np.where(sopra[:, None], c2, c)
            c = mescola(c, smooth(0.05, 0.0, u_) * sopra, c * 0.7, 0.5)                    # ombra della piega
            return c
        nm = pz(f"pagine_{k + 1}")
        pezzo(nm, estrudi_xz(poly, sq, L - sq), opz.get("vox_pag", 0.0011), 1, smusso=0.0, spigoli=0.0, materia="oggetto", colore=PERG,
              locale=loc_b, extra=colore_b, posa=posa_lib)
        unisci(nm, nomi_p[k]); nomi_b.append(nm)
    unisci(nomi_b[1], nomi_b[0])
    # fermagli slacciati che pendono dal piatto, o laccio disteso
    if opz["chiusura"] == "fermagli_a_cinghia" and not floscio:
        yf = [L / 2] if L < 0.24 else [L * 0.28, L * 0.72]
        for k, y in enumerate(yf):
            x0 = xb + W - 0.045; wst = 0.012
            pts = [[x0, y, tb + 0.0018], [xb + W - 0.004, y, tb + 0.0018], [xb + W + 0.004, y, tb - 0.002], [xb + W + 0.01, y + 0.004, -0.012], [xb + W + 0.014, y + 0.006, -0.05]]
            nm = pz(f"cinghia_{k + 1}")
            pezzo(nm, piatto(liscia(np.array(pts), 0.0012), wst, 0.0018, su=(0, 1.0, 0)), None, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=CUOI["bruno"] * 0.85, posa=posa_lib)
            nt = pz(f"piastrina_{k + 1}")
            pezzo(nt, scatola(x0 - 0.006, x0 + 0.01, y - 0.009, y + 0.009, tb, tb + 0.0011), None, 2, smusso=0.0, spigoli=0.0, materia="metallo", colore=OTTONE, posa=posa_lib)
            unisci(nt, nomi_p[1]); unisci(nm, nt)
            end = np.array(pts[-1]); npu = pz(f"puntale_{k + 1}")
            pezzo(npu, scatola(end[0] - 0.003, end[0] + 0.003, end[1] - 0.0075, end[1] + 0.0075, end[2] - 0.022, end[2] + 0.002), None, 2, smusso=0.0, spigoli=0.0, materia="metallo", colore=OTTONE,
                  posa=posa_lib)
            unisci(npu, nm)
            nc = pz(f"contropiastra_{k + 1}")
            pezzo(nc, scatola(-xb - W - 0.0012, -xb - W + 0.0003, y - 0.01, y + 0.01, -0.0003, tb + 0.0003), None, 2, smusso=0.0, spigoli=0.0, materia="metallo", colore=OTTONE, posa=posa_lib)
            unisci(nc, nomi_p[0])
    # segnalibri sulle pagine
    if opz.get("segnalibri", "niente") != "niente":
        nnas = int(rg.integers(2, 4)) if opz["segnalibri"] == "nastri" else 1
        for k in range(nnas):
            xg = (k - (nnas - 1) / 2) * 0.006
            zg = zb + Tb * min(rho, 1 - rho) * 0.4 + 0.0016
            pts = [[xg, L - sq - 0.01, zg], [xg + 0.01 * (k - 1), L * 0.6, zg + Tb * 0.3], [xg + 0.02 * (k - 1), L * 0.25, zg + Tb * 0.3], [xg + 0.03 * (k - 1), sq + 0.004, zg + Tb * 0.2],
                   [xg + 0.034 * (k - 1), -0.003, zb], [xg + 0.036 * (k - 1), -0.02, -0.035 - 0.01 * k]]
            colk = [L_((0.55, 0.08, 0.1)), L_((0.16, 0.35, 0.2)), L_((0.75, 0.6, 0.25))][k % 3] if opz["segnalibri"] == "nastri" else PERG * 0.95
            nm = pz(f"nastro_{k + 1}")
            # la curva segue la superficie delle pagine: si appoggia con la funzione di quota delle due metà
            pts = np.array(pts)
            pezzo(nm, piatto(liscia(pts, 0.0012), 0.0055 if opz["segnalibri"] == "nastri" else 0.012, 0.0007, su=(1.0, 0, 0)), None, 2, smusso=0.0, spigoli=0.0, materia="oggetto",
                  colore=colk, posa=posa_lib)
            unisci(nm, *nomi_b)
    LIBRI.append({"nome": nome, "L": L, "W": W, "T": Tb + 2 * tb, "tb": tb})
    return {"nomi_b": nomi_b, "nomi_p": nomi_p, "tb": tb, "rho": rho, "xb": xb, "sq": sq}

# ---------------------------------------------------------------- rotolo e fogli
def rotolo(nome, Lr, posa_r, opz):
    """Rotolo di pergamena in coordinate proprie: asse lungo Y (0..Lr), si appoggia sul piano z = 0. La spirale dei
    giri si vede alle teste; aperto, la coda si stende sul piano con la scrittura; chiuso, il laccio lo stringe e
    può pendere il sigillo di cera."""
    rg = np.random.default_rng(opz["seme"]); cons = opz["cons"]; def_pz = lambda nn: f"{nome}_{nn}"
    r0 = rg.uniform(0.005, 0.009); passo = rg.uniform(0.0009, 0.0013); giri = rg.uniform(5, 9)
    if opz.get("R"): giri = max(3.0, (opz["R"] - r0) / passo)          # nei mucchi tutti i rotoli hanno il raggio voluto
    Rout = r0 + passo * giri
    aperto = opz.get("aperto", False); coda = rg.uniform(0.12, 0.26) if aperto else 0.0
    th = np.arange(0, giri * 2 * math.pi, 0.11)
    r = r0 + passo * th / (2 * math.pi)
    # la spirale gira in modo che l'ultimo giro esca in basso verso +X e prosegua sul piano
    ang = -math.pi / 2 - (th - th[-1])
    X = r * np.cos(ang); Z = Rout + r * np.sin(ang) - (Rout - r[-1])
    if aperto:
        xx = np.arange(0.0015, coda, 0.002); X = np.r_[X, X[-1] + xx]; Z = np.r_[Z, np.full(len(xx), Z[-1]) + 0.0025 * smooth(coda * 0.7, coda, xx)]
    ys = np.arange(0.0, Lr + 1e-6, 0.002)
    G = np.zeros((len(X), len(ys), 3)); G[..., 0] = X[:, None]; G[..., 1] = ys[None]; G[..., 2] = Z[:, None]
    G[..., 2] += 0.0006 * cons * np.sin(G[..., 1] * 50 + G[..., 0] * 30)
    bm = griglia(G)
    for f in bm.faces:
        if f.calc_center_median().x > Rout + 0.005 and f.normal.z > 0: f.normal_flip()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if sum(1 for f in bm.faces if f.calc_center_median().x > Rout + 0.005 and f.normal.z > 0) > 3:
        for f in bm.faces: f.normal_flip()
    x_coda0 = X[len(th) - 1]
    def colore_r(P, N, c):
        c = np.broadcast_to(PERG, c.shape).copy() * (0.9 + 0.12 * legno.celle(P, 0.02, opz["seme"]))[:, None]
        c = mescola(c, smooth(0.012, 0.0, np.minimum(P[:, 1], Lr - P[:, 1])), COL["sporco"], 0.3 + 0.4 * cons)
        if aperto:
            u_ = (P[:, 1]) / Lr; v_ = (P[:, 0] - x_coda0) / max(coda, 1e-3)
            sul = (P[:, 0] > x_coda0 + 0.003) & (N[:, 2] > 0.5)
            c2 = colora_pagina(c, 1 - u_, v_ * 0.8 + 0.1, opz["seme"] + 3, Lr, coda * 1.4, 1, 0.03, 0.0, False, mano=1.0)
            c = np.where(sul[:, None], c2, c)
        c = mescola(c, smooth(0.5, 0.9, legno.celle(P, 0.04, opz["seme"] + 4)), L_((0.62, 0.5, 0.34)), 0.3 * cons)
        return c
    pezzo(def_pz("pergamena"), bm, None, 1, smusso=0.0, spigoli=0.0, materia="oggetto", colore=PERG, foglio=0.00055, extra=colore_r, posa=posa_r)
    if not aperto:
        yl = Lr * rg.uniform(0.35, 0.65); a = np.linspace(0, 2 * math.pi * 2.05, 90)
        pts = np.c_[(Rout + 0.0014) * np.cos(a), yl + 0.004 * a / (2 * math.pi), Rout + (Rout + 0.0014) * np.sin(a)]
        nm = def_pz("laccio")
        pezzo(nm, tubo(pts, 0.0011, 8, chiudi=True), None, 1, smusso=0.0, spigoli=0.0, materia="oggetto", colore=L_((0.55, 0.42, 0.28)), posa=posa_r)
        unisci(nm, def_pz("pergamena"))
        if opz.get("sigillo"):
            p0 = pts[-1]; sx_ = 0.06 + 0.04 * rg.random()
            corda = liscia(np.array([p0, p0 + [0.01, 0.002, -p0[2] * 0.5], [p0[0] + sx_ * 0.7, p0[1] + 0.01, 0.0035], [p0[0] + sx_, p0[1] + 0.012, 0.0042]]), 0.0012)
            nc = def_pz("cordone_sigillo")
            pezzo(nc, tubo(corda, 0.0012, 8), None, 1, smusso=0.0, spigoli=0.0, materia="oggetto", colore=[L_((0.6, 0.12, 0.1)), L_((0.2, 0.4, 0.2)), L_((0.85, 0.78, 0.6))][int(rg.integers(3))], posa=posa_r)
            unisci(nc, nm)
            cs = corda[-1]; rs = rg.uniform(0.018, 0.028)
            colw = [L_((0.55, 0.1, 0.07)), L_((0.22, 0.32, 0.14)), L_((0.68, 0.52, 0.28))][int(rg.integers(3))]
            ns = def_pz("sigillo")
            def inc_s(P, N, rs=rs):
                d = np.hypot(P[:, 0], P[:, 1]); su = P[:, 2] > 0.003
                P[:, 2] -= su * (0.0006 * smooth(rs * 0.82, rs * 0.78, d) * smooth(rs * 0.7, rs * 0.74, d))
                P[:, 2] -= su * 0.0005 * (d < rs * 0.6) * (np.abs(np.sin(np.arctan2(P[:, 1], P[:, 0]) * 5 + d * 300)) > 0.6)
                if cons > 0.5: P[:, 2] -= su * 0.002 * (P[:, 0] > rs * 0.4) * (P[:, 1] > -rs * 0.2)
                return P
            pezzo(ns, girato([(0.0, rs * 0.97), (0.0015, rs), (0.0045, rs * 0.96), (0.0055, rs * 0.85), (0.0058, 0.0)], 40), 0.0007, 2, smusso=0.0, spigoli=0.0,
                  materia="oggetto", colore=colw, incidi=inc_s, posa=lambda P, cs=cs: posa_r(P + np.array([cs[0], cs[1], 0.0])))
            unisci(ns, nc)
    return Rout

def foglio(nome, Wf, Lf, posa_f, opz):
    """Foglio sciolto in coordinate proprie (x 0..Wf, y 0..Lf, sul piano z = 0) con un po' di onda e gli angoli alzati;
    le pieghe della lettera aperta restano come creste. Scrittura di cancelleria sopra."""
    rg = np.random.default_rng(opz["seme"]); cons = opz["cons"]; pieghe = opz.get("pieghe", 0)
    xs = np.arange(0.0, Wf + 1e-6, 0.0018); ys = np.arange(0.0, Lf + 1e-6, 0.0018)
    X, Y = np.meshgrid(xs, ys, indexing="ij"); Z = np.zeros_like(X) + opz.get("z0", 0.0)
    if pieghe:
        for k in range(1, pieghe + 1):
            yk = Lf * k / (pieghe + 1); Z += 0.0016 * np.exp(-((Y - yk) / 0.004) ** 2) * (1 if k % 2 else 0.4)
        Z += 0.0012 * np.exp(-((X - Wf / 2) / 0.004) ** 2)
    dang = np.minimum.reduce([np.hypot(X - a, Y - b) for a in (0, Wf) for b in (0, Lf)])
    Z += smooth(0.05, 0.0, dang) * rg.uniform(0.001, 0.004) * (0.4 + cons)
    Z += 0.0006 * np.sin(X * 31 + Y * 17 + rg.uniform(0, 6))
    bm = griglia(np.stack([X, Y, Z], -1))
    for f in bm.faces:
        if f.normal.z > 0: f.normal_flip()
    sem = opz["seme"] + 3
    def col(P, N, c):
        c = np.broadcast_to(opz.get("carta", PERG), c.shape).copy() * (0.92 + 0.1 * legno.celle(P, 0.03, sem))[:, None]
        u_ = P[:, 0] / Wf; v_ = 1 - P[:, 1] / Lf
        c = colora_pagina(c, u_, v_, sem, Wf, Lf, 1, 0.01, 0.0, False, mano=1.0)
        c = mescola(c, smooth(0.01, 0.0, np.minimum(np.minimum(P[:, 0], Wf - P[:, 0]), np.minimum(P[:, 1], Lf - P[:, 1]))), COL["sporco"], 0.3 * (0.3 + cons))
        if pieghe:
            for k in range(1, pieghe + 1): c = mescola(c, smooth(0.003, 0.0, np.abs(P[:, 1] - Lf * k / (pieghe + 1))), c * 0.75, 0.6)
        return c
    pezzo(nome, bm, None, 0, smusso=0.0, spigoli=0.0, materia="oggetto", colore=PERG, foglio=0.0004, extra=col, posa=posa_f)

def lettera_piegata(nome, posa_l, opz):
    """Lettera piegata in pacchetto e chiusa col sigillo di cera; sopra l'indirizzo in poche righe."""
    rg = np.random.default_rng(opz["seme"]); a = rg.uniform(0.085, 0.11); b = rg.uniform(0.05, 0.07); h = rg.uniform(0.003, 0.005)
    def col(P, N, c):
        c = np.broadcast_to(PERG * 1.02, c.shape).copy() * (0.92 + 0.1 * legno.celle(P, 0.02, opz["seme"]))[:, None]
        su = N[:, 2] > 0.6; u_ = P[:, 0] / a; v_ = P[:, 1] / b
        ind = su & (np.abs(((v_ - 0.3) / 0.16) % 1 - 0.5) < 0.18) & (v_ > 0.22) & (v_ < 0.72) & (u_ > 0.15) & (u_ < 0.85) & (np.abs(np.sin(u_ * 70)) > 0.3)
        c = mescola(c, ind, INCH, 0.8)
        c = mescola(c, su & (np.abs(u_ - 0.5) < 0.006), c * 0.75, 0.5)
        return c
    pezzo(nome, scatola(0.0, a, 0.0, b, 0.0, h), 0.0012, 0, smusso=0.0012, spigoli=0.0, materia="oggetto", colore=PERG, extra=col, posa=posa_l)
    rs = rg.uniform(0.008, 0.012); colw = [L_((0.55, 0.1, 0.07)), L_((0.22, 0.32, 0.14))][int(rg.integers(2))]
    ns = nome + "_sigillo"
    pezzo(ns, girato([(0.0, rs * 0.97), (0.0012, rs), (0.003, rs * 0.92), (0.0035, 0.0)], 32), 0.0006, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=colw,
          incidi=lambda P, N: (P.__setitem__((slice(None), 2), P[:, 2] - (P[:, 2] > 0.002) * 0.0005 * (np.abs(np.hypot(P[:, 0], P[:, 1]) - rs * 0.65) < 0.0008)), P)[1],
          posa=lambda P: posa_l(P + np.array([a * 0.5, b * 0.5, h - 0.0002])))
    unisci(ns, nome)
    return a, b, h

# ---------------------------------------------------------------- compagni sul tavolo
def calamaio_e_penna(cx, cy, z0, sopra, ang):
    """Calamaio di terracotta invetriata col suo inchiostro e una penna d'oca temperata, spuntata delle barbe in basso."""
    rg = np.random.default_rng(int(SEME_P) + 301)
    r = rg.uniform(0.026, 0.034); h = rg.uniform(0.04, 0.055)
    prof = [(0.0, r * 0.82), (0.004, r), (h * 0.5, r * 1.02), (h * 0.85, r * 0.8), (h, r * 0.42), (h + 0.002, r * 0.46), (h + 0.0025, r * 0.38), (h - 0.006, r * 0.36), (h * 0.55, r * 0.6), (h * 0.55, 0.0)]
    vetr = [L_((0.32, 0.38, 0.18)), L_((0.45, 0.28, 0.12)), L_((0.58, 0.44, 0.26))][int(rg.integers(3))]
    pezzo("calamaio", girato(prof, 40), 0.0012, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=vetr,
          extra=lambda P, N, c: mescola(mescola(c, smooth(0.008, 0.0, P[:, 2]), L_((0.62, 0.4, 0.26)), 0.8), smooth(h - 0.012, h, P[:, 2]) * smooth(0.6, 0.9, legno.celle(P, 0.005, 9)), INCH * 0.6, 0.6),
          posa=lambda P: P + np.array([cx, cy, z0]))
    unisci("calamaio", sopra)
    pezzo("inchiostro", girato([(0.0, r * 0.59), (0.0012, r * 0.585), (0.0013, 0.0)], 36), None, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=L_((0.04, 0.03, 0.025)),
          posa=lambda P: P + np.array([cx, cy, z0 + h * 0.55 - 0.0002]))
    unisci("inchiostro", "calamaio")
    # penna: fusto, cannello senza barbe in basso, vessillo asimmetrico; nel calamaio appoggiata al bordo o stesa accanto
    Lp = rg.uniform(0.24, 0.3); nel = rg.random() < 0.55
    if nel:
        base = np.array([cx + r * 0.15, cy, z0 + h * 0.55 + 0.002]); dirv = np.array([math.cos(ang) * 0.42, math.sin(ang) * 0.42, 0.9]); dirv /= np.linalg.norm(dirv)
        piega = np.cross(dirv, [0, 0, 1.0]); piega /= np.linalg.norm(piega)
        sup = np.cross(piega, dirv)
    else:
        base = np.array([cx + 0.07 * math.cos(ang + 1.2), cy + 0.07 * math.sin(ang + 1.2), z0 + 0.0019]); dirv = np.array([math.cos(ang + 0.3), math.sin(ang + 0.3), 0.0])
        piega = np.array([-dirv[1], dirv[0], 0.0]); sup = np.array([0, 0, 1.0])
    t = np.linspace(0, 1, 120)
    curva = (0.035 if nel else 0.02) * t ** 2
    asse = base[None] + dirv[None] * (t[:, None] * Lp) + sup[None] * (curva[:, None] * (1 if nel else 0.0)) + piega[None] * (curva[:, None] * (0.0 if nel else 1.0))
    if not nel: asse[:, 2] += (0.0005 + 0.003 * t ** 2)
    rf = 0.0026 * (1 - t) ** 0.6 + 0.0004
    pezzo("penna_fusto", tubo(asse, rf, 10), None, 2, smusso=0.0, spigoli=0.0, materia="corno", colore=L_((0.86, 0.82, 0.72)),
          extra=lambda P, N, c: mescola(c, smooth(0.0, 0.03, -((P - base) @ dirv) + 0.03), INCH * 0.5, 0.0), posa=None)
    unisci("penna_fusto", "inchiostro" if nel else sopra)
    if nel: unisci("penna_fusto", "calamaio")
    t0 = 0.28
    for k, (sgn, lw) in enumerate(((1, 0.022), (-1, 0.011))):
        tt = np.linspace(t0, 1.0, 70); ss = np.linspace(0, 1, 7)
        w = lw * np.sin(np.clip((tt - t0) / (1 - t0), 0, 1) * math.pi * 0.92 + 0.12) * (1 - 0.3 * (tt - t0))
        Pg = asse[(tt * 119).astype(int)][:, None, :] + (piega[None, None] * sgn * (w[:, None, None] * ss[None, :, None] + 0.0005)) - (sup[None, None] if not nel else 0) * 0
        Pg = Pg + sup[None, None] * (0.004 * (ss[None, :, None] ** 2) * (1 if nel else 0.4)) + (dirv[None, None] * (0.012 * ss[None, :, None] * w[:, None, None] / lw))
        bm = griglia(Pg)
        nm = f"penna_vessillo_{k + 1}"
        pezzo(nm, bm, None, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=L_((0.9, 0.88, 0.84)) if rg.random() < 0.7 else L_((0.55, 0.5, 0.45)), foglio=0.0003,
              extra=lambda P, N, c: mescola(c, (np.abs(np.sin(((P - base) @ dirv) * 1300 + ((P - base) @ piega) * 900)) > 0.85), c * 0.75, 0.6))
        unisci(nm, "penna_fusto")

def candela(cx, cy, z0, sopra):
    """Bugia d'ottone o di ferro col piattello e la candela di sego consumata, le colature lungo il fianco e lo
    stoppino annerito."""
    rg = np.random.default_rng(int(SEME_P) + 311); met = OTTONE if rg.random() < 0.6 else FERRO
    rp = rg.uniform(0.055, 0.07); hs = rg.uniform(0.05, 0.12)
    prof = [(0.0, rp * 0.9), (0.002, rp), (0.006, rp * 0.97), (0.007, rp * 0.82), (0.009, 0.012), (hs * 0.45, 0.009), (hs * 0.5, 0.014), (hs * 0.55, 0.009), (hs, 0.01), (hs + 0.003, 0.034), (hs + 0.008, 0.036), (hs + 0.0085, 0.03), (hs + 0.004, 0.0)]
    pezzo("bugia", girato(prof, 40), 0.0012, 2, smusso=0.0, spigoli=0.0, materia="metallo", colore=met,
          extra=lambda P, N, c: mescola(c, smooth(0.6, 0.95, legno.celle(P, 0.006, 12)), c * 0.45, 0.35 + 0.3 * CONS), posa=lambda P: P + np.array([cx, cy, z0]))
    unisci("bugia", sopra)
    rc = rg.uniform(0.011, 0.015); hc = rg.uniform(0.05, 0.16); zc0 = z0 + hs + 0.004
    sego = L_((0.92, 0.88, 0.74))
    prof = [(0.0, rc), (hc - 0.006, rc * 1.0), (hc - 0.002, rc * 0.96), (hc, rc * 0.7), (hc - 0.004, rc * 0.35), (hc - 0.005, 0.0)]
    pezzo("candela", girato(prof, 32), 0.001, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=sego,
          extra=lambda P, N, c: mescola(c, smooth(hc - 0.012, hc, P[:, 2]), sego * 0.85, 0.4), posa=lambda P: P + np.array([cx, cy, zc0]))
    unisci("candela", "bugia")
    pezzo("stoppino", tubo(np.array([[cx, cy, zc0 + hc - 0.006], [cx + 0.001, cy, zc0 + hc + 0.004], [cx + 0.003, cy + 0.001, zc0 + hc + 0.008]]), 0.0008, 8), None, 2,
          smusso=0.0, spigoli=0.0, materia="oggetto", colore=L_((0.05, 0.04, 0.035)))
    unisci("stoppino", "candela")
    for k in range(int(rg.integers(3, 7))):              # colature di sego: scendono dall'orlo e si allargano in basso
        a = rg.uniform(0, 2 * math.pi); l = rg.uniform(0.02, hc * 0.9)
        zz = np.linspace(hc - 0.003, hc - l, 30); rr_ = rc + 0.0006 + 0.0008 * np.linspace(0, 1, 30) + 0.0003 * np.sin(np.linspace(0, 9, 30))
        pts = np.c_[cx + rr_ * np.cos(a + 0.04 * np.sin(zz * 120)), cy + rr_ * np.sin(a + 0.04 * np.sin(zz * 120)), zc0 + zz]
        pezzo(f"colatura_{k + 1}", tubo(pts, 0.0012 + 0.0012 * np.linspace(0, 1, 30), 8), None, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=sego * 0.97)
        unisci(f"colatura_{k + 1}", "candela")
    pezzo("pozza_sego", cumulo(cx + 0.018, cy - 0.005, zc0 - 0.0005, 0.026, 0.018, 0.0025), None, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=sego * 0.95)
    unisci("pozza_sego", "bugia")

def occhiali(cx, cy, z0, sopra, ang):
    """Occhiali a rivetto: due cerchi d'osso con le lenti, le stanghette corte unite da un chiodino (dal tardo XIII sec.)."""
    rg = np.random.default_rng(int(SEME_P) + 321); osso = L_((0.78, 0.7, 0.55)) if rg.random() < 0.6 else L_((0.35, 0.25, 0.15))
    Rm = Rz(ang); ap = math.radians(rg.uniform(25, 60))
    rv = np.array([0.0, 0.0])
    for k, sg in enumerate((-1, 1)):
        a = ap / 2 * sg; d = np.array([math.cos(a), math.sin(a)])
        c = rv + d * 0.065
        nm = f"cerchio_occhiale_{k + 1}"
        bm = unisci_bm([anello_toro(0.021, 0.0028, centro=(c[0], c[1], 0.0028), asse="z", lati=40, giri=10),
                        piatto(fitto(np.array([[rv[0] + d[0] * 0.004, rv[1] + d[1] * 0.004, 0.0028], [c[0] - d[0] * 0.021, c[1] - d[1] * 0.021, 0.0028]]), 0.002), 0.006, 0.003)])
        pezzo(nm, bm, None, 2, smusso=0.0, spigoli=0.0, materia="corno", colore=osso, posa=lambda P: P @ Rm.T + np.array([cx, cy, z0]))
        unisci(nm, sopra)
        nl = f"lente_{k + 1}"
        pezzo(nl, girato([(0.0, 0.0195), (0.0012, 0.019), (0.0022, 0.0)], 40), None, 2, smusso=0.0, spigoli=0.0, materia="metallo", colore=L_((0.62, 0.66, 0.66)),
              posa=lambda P, c=c: (P + np.array([c[0], c[1], 0.0018])) @ Rm.T + np.array([cx, cy, z0]))
        unisci(nl, nm)
    pezzo("rivetto", girato([(0.0, 0.003), (0.0075, 0.003), (0.0075, 0.0)], 16), None, 2, smusso=0.0, spigoli=0.0, materia="metallo", colore=FERRO,
          posa=lambda P: (P + np.array([0.004, 0.0, 0.0])) @ Rm.T + np.array([cx, cy, z0]))
    unisci("rivetto", "cerchio_occhiale_1", "cerchio_occhiale_2")

def catena_leggio(p_libro, p_anello):
    """Catena da libro incatenato: graffa sul piatto, catena di maglie lunghe fino all'anello sulla colonna."""
    pts = liscia(np.array([p_libro, (p_libro + p_anello) / 2 + np.array([0, -0.02, -0.15]), p_anello]), 0.004)
    passo = 0.034; n = int(math.ceil(np.sum(np.linalg.norm(np.diff(pts, axis=0), axis=1)) / passo))
    Ls_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    prev = "graffa_catena"; nomi = []
    for k in range(n):
        s0, s1 = min(k * passo, Ls_[-1] - passo), k * passo + passo * 1.15
        p0 = np.array([np.interp(s0, Ls_, pts[:, i]) for i in range(3)]); p1 = np.array([np.interp(min(s1, Ls_[-1]), Ls_, pts[:, i]) for i in range(3)])
        dv = p1 - p0; ln = np.linalg.norm(dv); Rk = ruota_z(dv) @ Rz(math.pi / 2 * (k % 2))
        t = np.linspace(0, 2 * math.pi, 40); P = np.c_[0.006 * np.cos(t), np.zeros_like(t), ln / 2 + (ln / 2) * np.sin(t)]
        nm = f"maglia_{k + 1}"
        pezzo(nm, tubo(P, 0.0018, 8, chiudi=False), None, 2, smusso=0.0, spigoli=0.0, materia="metallo", colore=FERRO,
              extra=lambda P_, N, c: mescola(c, smooth(0.5, 0.9, legno.celle(P_, 0.004, 13)), L_((0.35, 0.2, 0.1)), 0.4), posa=posa_di(Rk, p0))
        unisci(nm, prev); prev = nm; nomi.append(nm)
    return nomi

def sotto_di(f_, j):
    """Nel mucchio a piramide (3, 2, 1) i due rotoli su cui poggia il rotolo j della fila f_."""
    return [j, j + 1] if f_ == 1 else [3, 4]

# ---------------------------------------------------------------- scena
pavimento(-0.8, 0.8, -0.7, 0.35 if POS == "ritto_sulla_mensola" else 0.7)
opz_base = {"cons": CONS, "chiusura": CHIUS, "nervi": NERVI, "borchie": BORCH, "segnalibri": SEGN}
desc = []; principale = None
def colore_cuoio(rg, tipo):
    if tipo == "libro_d_ore_piccolo" and rg.random() < 0.5: return VELLUTI[int(rg.integers(3))], True
    return CUOI[CUOIO], False
def scegli_altro(rg):
    k = rg.random(); return "codice_in_assi_e_cuoio" if k < 0.55 else "registro_in_pergamena_floscia" if k < 0.85 else "libro_d_ore_piccolo"
def opz_libro(tipo, rg, seme, prin=True, **kw):
    o = dict(opz_base); o["seme"] = seme
    col, vell = colore_cuoio(rg, tipo)
    if not prin:
        col = CUOI[str(rg.choice(["bruno", "rosso", "bianco_allumato", "nero"], p=[0.45, 0.2, 0.28, 0.07]))]; vell = False
        o["chiusura"] = str(rg.choice(["fermagli_a_cinghia", "lacci", "niente"], p=[0.45, 0.3, 0.25])); o["borchie"] = "niente" if rg.random() < 0.7 else "cinque_per_piatto"
        o["nervi"] = str(rg.choice(["tre", "quattro", "cinque"])); o["segnalibri"] = "niente" if rg.random() < 0.7 else "nastri"
        o["cons"] = float(np.clip(CONS + rg.uniform(-0.3, 0.3), 0, 1)); o["tagli"] = "naturali" if rg.random() < 0.75 else "dipinti_di_rosso"
    o["colore"] = col; o["velluto"] = vell; o["ore"] = tipo == "libro_d_ore_piccolo"
    o["decoro"] = "liscio" if (o["cons"] > 0.8 and rg.random() < 0.3) or rg.random() < 0.2 else "losanghe"
    if o["chiusura"] == "fermagli_a_cinghia" and o["cons"] > 0.6 and rg.random() < 0.65: o["perso"] = True
    o.update(kw); return o
def costruisci(nome, tipo, L, W, Tb, posa_lib, o):
    if tipo == "registro_in_pergamena_floscia": return registro(nome, L, W, Tb, posa_lib, o)
    return codice(nome, L, W, Tb, posa_lib, o)

if POS == "aperto_sul_leggio":
    leggio(); sopra = "piano_leggio"
    L, W, Tb = misure_libro(TIPO)
    if TIPO == "libro_d_ore_piccolo": nota("posizione", "il libro d'ore piccolo aperto sul leggio grande della chiesa")
    rg = np.random.default_rng(int(SEME_P) + 401); o = opz_libro(TIPO, rg, int(SEME_P) + 410)
    o["floscio"] = TIPO == "registro_in_pergamena_floscia"; o["chiusura"] = CHIUS
    Wd = TAV["Wd"]; Wtot = 2 * W + Tb
    if Wtot > Wd * 1.25: s_ = Wd * 1.25 / Wtot; L, W = L * s_, W * s_; nota("formato", "rimpicciolito per stare aperto sul leggio")
    Rm, D0 = TAV["Rm"], TAV["D0"]
    yb = 0.0008
    posa_l = posa_di(Rm, D0 + Rm @ np.array([rg.uniform(-0.01, 0.01), yb, 0.0005]))
    info = libro_aperto("libro", L, W, Tb, posa_l, o)
    unisci(info["nomi_p"][0], "piano_leggio", "battuta"); unisci(info["nomi_p"][1], "piano_leggio")
    if not o["floscio"]: unisci("libro_dorso", "piano_leggio")
    principale = "libro"; desc.append(f"{TIPO.replace('_', ' ')} aperto sul leggio, {L * 100:.0f}×{W * 100:.0f} cm")
    if rg.random() < 0.4 and not o["floscio"]:
        yb_ = L * 0.5; p_l = posa_l(np.array([[-(info["xb"] + W) - 0.0012, yb_, info["tb"] * 0.5]]))[0]
        pa = np.array([0.0, -0.052, TAV["Hc"] - 0.25])
        pezzo("anello_catena", anello_toro(0.016, 0.003, centro=tuple(pa + [0, -0.012, 0]), asse="x", lati=28, giri=8), None, 2, smusso=0.0, spigoli=0.0, materia="metallo", colore=FERRO)
        unisci("anello_catena", "colonna")
        pezzo("graffa_catena", scatola(-0.006, 0.0012, -0.012, 0.012, -0.002, 0.018), 0.0012, 2, smusso=0.0, spigoli=0.0, materia="metallo", colore=FERRO,
              posa=lambda P: posa_l(P + np.array([-(info["xb"] + W), yb_, 0.0])))
        unisci("graffa_catena", "libro_piatto_1")
        mg = catena_leggio(p_l + np.array([-0.004, 0, 0.0]), pa + np.array([0, -0.012, -0.016]))
        unisci(mg[-1], "anello_catena")
        difetto("libro", "libro incatenato al leggio", "canonico: i libri da leggio di chiese e collegi stavano incatenati (Hereford, Zutphen)")
    if COMP != "niente":
        nota("compagni", "sul leggio non c'è posto: il compagno sta sul piano accanto al libro" if COMP == "occhiali_a_rivetto" else "sul leggio: il compagno sta sul piano accanto al libro")
        # gli occhiali sul libro aperto, gli altri sul capitello del leggio non ci stanno: si mettono sulla battuta o si saltano
        if COMP == "occhiali_a_rivetto":
            pz0 = posa_l(np.array([[W * 0.45, L * 0.35, 0.0]]))[0]
            hb = Tb * (1 - info["rho"]); zp = info["tb"] + hb * 0.92
            posa_o = posa_di(Rm, D0 + Rm @ np.array([W * 0.45, yb + L * 0.3, zp]))
            rgo = np.random.default_rng(int(SEME_P) + 321)
            # occhiali posati sulla pagina destra: costruiti nel riferimento del leggio
            for k, sg in enumerate((-1, 1)):
                a = math.radians(20) * sg; d = np.array([math.cos(a), math.sin(a)]); c = d * 0.065
                bm = unisci_bm([anello_toro(0.021, 0.0028, centro=(c[0], c[1], 0.0028), asse="z", lati=40, giri=10),
                                piatto(fitto(np.array([[d[0] * 0.004, d[1] * 0.004, 0.0028], [c[0] - d[0] * 0.021, c[1] - d[1] * 0.021, 0.0028]]), 0.002), 0.006, 0.003)])
                pezzo(f"cerchio_occhiale_{k + 1}", bm, None, 2, smusso=0.0, spigoli=0.0, materia="corno", colore=L_((0.78, 0.7, 0.55)), posa=posa_di(Rm @ Rz(-1.2), posa_o(np.zeros((1, 3)))[0]))
                pezzo(f"lente_{k + 1}", girato([(0.0, 0.0195), (0.0012, 0.019), (0.0022, 0.0)], 40), None, 2, smusso=0.0, spigoli=0.0, materia="metallo", colore=L_((0.62, 0.66, 0.66)),
                      posa=posa_di(Rm @ Rz(-1.2), posa_o(np.zeros((1, 3)))[0] + (Rm @ Rz(-1.2)) @ np.array([c[0], c[1], 0.0018])))
                unisci(f"lente_{k + 1}", f"cerchio_occhiale_{k + 1}"); unisci(f"cerchio_occhiale_{k + 1}", "libro_pagine_2")
            pezzo("rivetto", girato([(0.0, 0.003), (0.0075, 0.003), (0.0075, 0.0)], 16), None, 2, smusso=0.0, spigoli=0.0, materia="metallo", colore=FERRO,
                  posa=posa_di(Rm @ Rz(-1.2), posa_o(np.zeros((1, 3)))[0] + (Rm @ Rz(-1.2)) @ np.array([0.004, 0, 0])))
            unisci("rivetto", "cerchio_occhiale_1", "cerchio_occhiale_2")
        else:
            non_si_applica("compagni", "sul piano inclinato del leggio non sta un calamaio né una candela")

elif POS in ("chiuso_sul_tavolo", "in_pila"):
    tavolo(); sopra = "piano_*"; Zt = TAV["Zt"]
    rg = np.random.default_rng(int(SEME_P) + 501)
    cxb, cyb = rg.uniform(-0.12, 0.05), rg.uniform(-0.12, 0.05)
    if TIPO in LEGATI:
        if POS == "in_pila":
            n = int(rg.integers(3, 6)); tipi = [scegli_altro(rg) for _ in range(n - 1)] + [TIPO]
            dims = [misure_libro(t, rg=rg, form=str(rg.choice(["folio", "quarto", "ottavo"], p=[0.35, 0.45, 0.2])) if i < n - 1 else FORM,
                                 spess=str(rg.choice(["sottile", "medio", "grosso"])) if i < n - 1 else SPESS) for i, t in enumerate(tipi)]
            ordine = sorted(range(n - 1), key=lambda i: -dims[i][0] * dims[i][1]) + [n - 1]
            if dims[-1][0] * dims[-1][1] > dims[ordine[0]][0] * dims[ordine[0]][1] * 1.1: nota("posizione", "il principale è il più grande ma sta in cima: il libro in uso")
            z = Zt; prev = None
            for k, i in enumerate(ordine):
                t = tipi[i]; L, W, Tb = dims[i]; ultimo = k == n - 1
                o = opz_libro(t, rg, int(SEME_P) + 510 + k, prin=ultimo, sotto=not ultimo)
                if not ultimo:
                    if o["borchie"] != "niente": o["borchie"] = "niente"
                    if o["chiusura"] == "fermagli_a_cinghia": o["chiusura"] = "lacci"
                    o["segnalibri"] = "niente"
                elif BORCH != "niente" and k > 0: nota("borchie", "in pila le borchie stanno solo sul libro di cima")
                a = rg.uniform(-0.25, 0.25) + (math.pi if rg.random() < 0.3 else 0.0)
                dx, dy = rg.uniform(-0.03, 0.03), rg.uniform(-0.03, 0.03)
                Rm = Rz(a); ctr = np.array([W / 2, L / 2, 0.0])
                posa_l = posa_di(Rm, np.array([cxb + dx, cyb + dy, z]) - Rm @ ctr)
                nome = "libro" if ultimo else f"libro_pila_{k + 1}"
                r_ = costruisci(nome, t, L, W, Tb, posa_l, o)
                unisci(f"{nome}_piatto_sotto" if t != "registro_in_pergamena_floscia" else f"{nome}_coperta", prev if prev else "piano_*")
                prev = f"{nome}_piatto_sopra" if t != "registro_in_pergamena_floscia" else f"{nome}_coperta"
                z += r_["T_piatto"] + (0.0 if t != "registro_in_pergamena_floscia" else 0.0028) - 0.0002
                desc.append(f"{t.replace('_', ' ')} {L * 100:.0f}×{W * 100:.0f}")
            principale = "libro"
            ztop = z; cx_c, cy_c = cxb, cyb
        else:
            L, W, Tb = misure_libro(TIPO); o = opz_libro(TIPO, rg, int(SEME_P) + 510)
            if TIPO == "codice_in_assi_e_cuoio" and rg.random() < 0.3 + 0.3 * LUS: o["targhetta"] = True
            a = rg.uniform(-0.5, 0.5); Rm = Rz(a); ctr = np.array([W / 2, L / 2, 0.0])
            posa_l = posa_di(Rm, np.array([cxb, cyb, Zt]) - Rm @ ctr)
            r_ = costruisci("libro", TIPO, L, W, Tb, posa_l, o)
            unisci("libro_piatto_sotto" if TIPO != "registro_in_pergamena_floscia" else "libro_coperta", "piano_*")
            principale = "libro"; desc.append(f"{TIPO.replace('_', ' ')} chiuso, {L * 100:.0f}×{W * 100:.0f}×{(Tb) * 100:.1f} cm")
            ztop = Zt + r_["T"]
            if o.get("perso"): desc.append("un fermaglio perso")
    elif TIPO == "rotolo_di_pergamena":
        n = int(rg.integers(3, 7)) if POS == "in_pila" else 1
        Rlist = []
        if POS == "in_pila":     # rotoli ammucchiati a piramide: tre sotto, due sopra, uno in cima
            fila = 0; k = 0; xs_ = []; Rr = rg.uniform(0.022, 0.03)
            per_fila = [3, 2, 1]
            for f_, m_ in enumerate(per_fila):
                for j in range(m_):
                    if k >= n: break
                    Lr = rg.uniform(0.25, 0.42); x = cxb + (j - (m_ - 1) / 2) * (2 * Rr + 0.002); z = Zt + f_ * math.sqrt(4 * Rr ** 2 - (Rr + 0.001) ** 2) - 0.0015 * f_
                    a = rg.uniform(-0.08, 0.08)
                    posa_r = posa_di(Rz(math.pi / 2 + a), np.array([x - Lr / 2 * 0, cyb, z]) + Rz(math.pi / 2 + a) @ np.array([0.0, -Lr / 2, 0.0]))
                    o = {"seme": int(SEME_P) + 520 + k, "cons": float(np.clip(CONS + rg.uniform(-0.2, 0.2), 0, 1)), "sigillo": k == n - 1 and rg.random() < 0.6, "R": Rr}
                    Ro = rotolo(f"rotolo_{k + 1}", Lr, posa_r, o)
                    unisci(f"rotolo_{k + 1}_pergamena", *(["piano_*"] if f_ == 0 else [f"rotolo_{q + 1}_pergamena" for q in sotto_di(f_, j)]))
                    k += 1
            principale = "rotolo_1"; desc.append(f"{n} rotoli ammucchiati"); ztop = Zt + 0.1; cx_c, cy_c = cxb, cyb
        else:
            Lr = rg.uniform(0.25, 0.45); aperto = rg.random() < 0.55
            a = rg.uniform(-0.4, 0.4)
            posa_r = posa_di(Rz(a), np.array([cxb, cyb, Zt]))
            o = {"seme": int(SEME_P) + 520, "cons": CONS, "aperto": aperto, "sigillo": (not aperto) and rg.random() < 0.6}
            Ro = rotolo("rotolo", Lr, posa_r, o)
            unisci("rotolo_pergamena", "piano_*")
            principale = "rotolo"; desc.append(("rotolo aperto sul tavolo" if aperto else "rotolo chiuso col laccio") + (" e sigillo pendente" if o["sigillo"] else ""))
            ztop = Zt + 2 * Ro
            if aperto and COMP != "niente": nota("compagni", "il compagno tiene steso il rotolo")
    else:     # fogli e lettere
        nf = int(rg.integers(2, 5)) if POS == "chiuso_sul_tavolo" else int(rg.integers(5, 9))
        z = Zt
        for k in range(nf):
            Wf, Lf = rg.uniform(0.18, 0.26), rg.uniform(0.24, 0.34)
            a = rg.uniform(-0.5, 0.5) if POS == "chiuso_sul_tavolo" else rg.uniform(-0.12, 0.12)
            dx, dy = (rg.uniform(-0.12, 0.12), rg.uniform(-0.08, 0.08)) if POS == "chiuso_sul_tavolo" else (rg.uniform(-0.015, 0.015), rg.uniform(-0.015, 0.015))
            ctr = np.array([Wf / 2, Lf / 2, 0.0])
            posa_f = posa_di(Rz(a), np.array([cxb + dx, cyb + dy, z + 0.0002]) - Rz(a) @ ctr)
            foglio(f"foglio_{k + 1}", Wf, Lf, posa_f, {"seme": int(SEME_P) + 530 + k, "cons": CONS, "pieghe": 3 if rg.random() < 0.35 else 0})
            unisci(f"foglio_{k + 1}", "piano_*" if k == 0 else f"foglio_{k}")
            z += 0.0006 if POS == "in_pila" else 0.0009
        nl = int(rg.integers(1, 3))
        for k in range(nl):
            a = rg.uniform(-0.6, 0.6); px_, py_ = cxb + rg.uniform(0.12, 0.25), cyb + rg.uniform(-0.15, 0.15)
            posa_l = posa_di(Rz(a), np.array([px_, py_, Zt]))
            lettera_piegata(f"lettera_{k + 1}", posa_l, {"seme": int(SEME_P) + 540 + k})
            unisci(f"lettera_{k + 1}", "piano_*")
        principale = "foglio_1"; desc.append(f"{nf} fogli " + ("sparsi" if POS == "chiuso_sul_tavolo" else "in pila") + f" e {nl} lettere chiuse col sigillo")
        ztop = z
    # compagni sul tavolo, a fianco
    if COMP != "niente":
        rgc = np.random.default_rng(int(SEME_P) + 601)
        Lt, Dt = TAV["Lt"], TAV["Dt"]
        px_ = float(np.clip(cxb + rgc.choice([-1, 1]) * rgc.uniform(0.26, 0.36), -Lt / 2 + 0.08, Lt / 2 - 0.08)); py_ = float(np.clip(cyb + rgc.uniform(0.05, 0.18), -Dt / 2 + 0.08, Dt / 2 - 0.08))
        if COMP == "calamaio_e_penna": calamaio_e_penna(px_, py_, Zt, "piano_*", rgc.uniform(0, 6.28))
        elif COMP == "candela": candela(px_, py_, Zt, "piano_*")
        else: occhiali(px_, py_ - 0.08, Zt, "piano_*", rgc.uniform(0, 6.28))
        desc.append(COMP.replace("_", " "))

else:      # ritto sulla mensola
    muro_e_mensola(); Zs, YW, y0 = TAV["Zs"], TAV["YW"], TAV["y0"]; Ls = TAV["Ls"]
    rg = np.random.default_rng(int(SEME_P) + 701)
    if TIPO in LEGATI:
        n = int(rg.integers(4, 8)); x = -Ls / 2 + rg.uniform(0.04, 0.12); kp = int(rg.integers(0, n))
        taglio_fuori = rg.random() < 0.55
        nota("posizione", "ritti col taglio in fuori e il titolo scritto sul taglio" if taglio_fuori else "ritti col dorso in fuori e il cartellino")
        prev = None
        for k in range(n):
            t = TIPO if k == kp else scegli_altro(rg)
            if t == "libro_d_ore_piccolo" and k != kp: t = "codice_in_assi_e_cuoio"
            L, W, Tb = misure_libro(t, rg=rg, form=FORM if k == kp else str(rg.choice(["folio", "quarto", "ottavo"], p=[0.3, 0.5, 0.2])), spess=SPESS if k == kp else str(rg.choice(["sottile", "medio", "grosso"])))
            if W > TAV["Ds"] - 0.01: s_ = (TAV["Ds"] - 0.01) / W; L, W = L * s_, W * s_
            if L > 0.42: L = 0.42
            o = opz_libro(t, rg, int(SEME_P) + 710 + k, prin=(k == kp), ritto=True, sotto_nascosto=False)
            o["titolo_taglio"] = taglio_fuori and rg.random() < 0.75; o["titolo_dorso"] = (not taglio_fuori) and rg.random() < 0.6
            if o["borchie"] != "niente" and k != kp: o["borchie"] = "niente"
            if o["chiusura"] == "lacci" and t != "registro_in_pergamena_floscia": o["chiusura"] = "niente"
            Tt = Tb + (0.014 if t != "registro_in_pergamena_floscia" else 0.004) + (0.02 if o["borchie"] != "niente" else 0.0)
            ultimo = k == n - 1
            pend = math.radians(rg.uniform(8, 22)) if (ultimo and rg.random() < 0.6) else 0.0
            # locale (x larghezza, y altezza, z spessore) → mondo: z → +X, y → +Z, x → verso il muro (dorso fuori) o verso di noi
            Rm = np.array([[0, 0, 1.0], [1.0, 0, 0], [0, 1.0, 0]]) if not taglio_fuori else np.array([[0, 0, -1.0], [-1.0, 0, 0], [0, 1.0, 0]])
            ybase = y0 + 0.012 if not taglio_fuori else y0 + 0.012 + W
            off_z = 0.0 if not taglio_fuori else Tt
            if pend > 0:
                Rm = Ry(pend) @ Rm; xpiv = x
                posa_l = posa_di(Rm, np.array([x + (Tt if taglio_fuori else 0.0) * math.cos(pend), ybase, Zs]))
            else:
                posa_l = posa_di(Rm, np.array([x + off_z, ybase, Zs]))
            nome = "libro" if k == kp else f"libro_mensola_{k + 1}"
            r_ = costruisci(nome, t, L, W, Tb, posa_l, o)
            fondo = f"{nome}_piatto_sotto" if t != "registro_in_pergamena_floscia" else f"{nome}_coperta"
            appoggi = ["mensola"] + ([prev] if prev else [])
            unisci(f"{nome}_dorso" if t != "registro_in_pergamena_floscia" else f"{nome}_coperta", *(["mensola"] if pend == 0 else appoggi))
            prev = (f"{nome}_piatto_sopra" if not taglio_fuori else f"{nome}_piatto_sotto") if t != "registro_in_pergamena_floscia" else f"{nome}_coperta"
            x += r_["T"] + 0.001 + (0.0 if pend == 0 else 0.0)
            if x > Ls / 2 - 0.05: break
        principale = "libro"; desc.append(f"{k + 1} libri ritti sulla mensola" + (", l'ultimo appoggiato" if pend > 0 else ""))
    elif TIPO == "rotolo_di_pergamena":
        n = int(rg.integers(3, 7)); Rr = rg.uniform(0.02, 0.028); per_fila = [3, 2, 1]; k = 0
        for f_, m_ in enumerate(per_fila):
            for j in range(m_):
                if k >= n: break
                Lr = rg.uniform(0.2, 0.36); x = -Ls * 0.15 + (j - (m_ - 1) / 2) * (2 * Rr + 0.002); z = Zs + f_ * math.sqrt(4 * Rr ** 2 - (Rr + 0.001) ** 2) - 0.0015 * f_
                posa_r = posa_di(Rz(math.pi / 2), np.array([x, y0 + 0.02, z]))
                o = {"seme": int(SEME_P) + 720 + k, "cons": float(np.clip(CONS + rg.uniform(-0.2, 0.2), 0, 1)), "sigillo": f_ == 0 and j == 0 and rg.random() < 0.6, "R": Rr}
                rotolo(f"rotolo_{k + 1}", Lr, posa_r, o)
                unisci(f"rotolo_{k + 1}_pergamena", *(["mensola"] if f_ == 0 else [f"rotolo_{q + 1}_pergamena" for q in sotto_di(f_, j)]))
                k += 1
        principale = "rotolo_1"; desc.append(f"{k} rotoli sulla mensola")
    else:
        # fascio di lettere legato con lo spago e qualche foglio piegato in pila
        nf = int(rg.integers(4, 8)); z = Zs
        for k in range(nf):
            Wf, Lf = rg.uniform(0.15, 0.2), rg.uniform(0.18, 0.22)
            if Lf > TAV["Ds"] - 0.02: Lf = TAV["Ds"] - 0.02
            posa_f = posa_di(Rz(rg.uniform(-0.06, 0.06)), np.array([-0.1 + rg.uniform(-0.01, 0.01), y0 + 0.012, z + 0.0002]))
            foglio(f"foglio_{k + 1}", Wf, Lf, posa_f, {"seme": int(SEME_P) + 730 + k, "cons": CONS, "pieghe": 0})
            unisci(f"foglio_{k + 1}", "mensola" if k == 0 else f"foglio_{k}"); z += 0.0006
        nl = int(rg.integers(3, 6)); zl = Zs
        for k in range(nl):
            posa_l = posa_di(Rz(rg.uniform(-0.15, 0.15)), np.array([0.14 + rg.uniform(-0.01, 0.01), y0 + 0.04, zl]))
            a_, b_, h_ = lettera_piegata(f"lettera_{k + 1}", posa_l, {"seme": int(SEME_P) + 740 + k})
            unisci(f"lettera_{k + 1}", "mensola" if k == 0 else f"lettera_{k}_sigillo"); zl += h_ + 0.0033
        a = np.linspace(0, 2 * math.pi, 60)
        pezzo("spago", tubo(np.c_[np.full(60, 0.14 + 0.045), y0 + 0.04 + 0.03 + 0.036 * np.cos(a), Zs + (zl - Zs) / 2 + ((zl - Zs) / 2 + 0.0012) * np.sin(a)], 0.0009, 8, chiudi=False),
              None, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=L_((0.62, 0.52, 0.36)))
        unisci("spago", "lettera_1")
        principale = "foglio_1"; desc.append(f"{nf} fogli in pila e un fascio di {nl} lettere legate")
    if COMP != "niente":
        rgc = np.random.default_rng(int(SEME_P) + 611); px_ = Ls / 2 - 0.09
        if COMP == "calamaio_e_penna": calamaio_e_penna(px_, y0 + TAV["Ds"] / 2, Zs, "mensola", rgc.uniform(0, 6.28))
        elif COMP == "candela": candela(px_, y0 + TAV["Ds"] / 2, Zs, "mensola")
        else: occhiali(px_ - 0.04, y0 + TAV["Ds"] / 2 - 0.03, Zs, "mensola", rgc.uniform(0, 6.28))
        desc.append(COMP.replace("_", " ") + " sulla mensola")

if CONS > 0.6 and TIPO in LEGATI:
    difetto(principale, "cuoio consumato agli spigoli fino all'asse di quercia, fori del tarlo, taglio annerito dalle dita",
            "caso vero: legature in assi del Quattrocento consumate (spigoli e cuffie), tarlo nelle assi")
M = {"scritti": desc, "tipo": TIPO, "posizione": POS, "conservazione": CONSV}
