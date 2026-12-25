# Forma della macrocategoria BANCO DA LAVORO (O12221 mobile): un piano spesso (asse unica o due assi) su un sostegno
# (quattro gambe divaricate a tenone passante, cavalletti, ceppi di tronco) e ciò che il mestiere ci lascia sopra e
# addosso. Variabili dalla scheda (ricerca-reale/schede-variabili/banco_da_lavoro.json, mappata in
# regole/banco_da_lavoro.json): tipo, mestiere, gambe, accessori, piano, legno, sopra, posizione.
# Riferimenti dal vero:
#  - Mendelsche Hausbuch (Norimberga 1425-1600): piani spessi su gambe divaricate passanti fermate da cunei, arresto
#    di piallatura dentato, valletto piantato in un foro, attrezzi e trucioli sul piano; calzolai e bottai seduti al
#    banco basso con la cassetta degli attrezzi a un capo;
#  - banco di Saalburg (romano): gambe divaricate che passano il piano, tenoni a vista con i cunei;
#  - sportelli di bottega ribaltabili sulla strada (Pompei, vedute del XV secolo): l'anta bassa diventa il banco,
#    l'anta alta si alza a tettoia su un puntello.
# Il piano usato si incava nel mezzo, lo spigolo davanti si arrotonda, si riempie di colpi, tagli e macchie del mestiere;
# le teste si fendono seccando. Ogni banco porta il suo pavimento (e il muro, se ci sta contro): niente pezzi che
# galleggiano. Asse Z in alto, davanti (dove sta chi lavora) = -Y; lati del modello: destra = -X, sinistra = +X.
import bpy, bmesh, math, json, os
import numpy as np
from legno import *
import legno
from regole import CARTELLA_REGOLE
_DF = os.path.dirname(__file__)
exec(open(os.path.join(_DF, "attrezzi_geo.py"), encoding="utf-8").read())
from scipy.spatial import cKDTree

def _matd(nome): return json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", nome + ".json"), encoding="utf-8"))
def _mat(nome): return {k: lin(v) for k, v in _matd(nome)["colori"].items()}
TIN = _mat("tinte-contenuti_e_segni")
TER_B = [lin(t) for t in _matd("terra-battuta-bruna")["tinte"]]; PIE = [lin(t) for t in _matd("pietra-calcare-chiaro")["tinte"]]
ARE = [lin(t) for t in _matd("pietra-arenaria-bruna")["tinte"]]
OFF = np.zeros(3)
def mondo(P): return P + OFF
exec(open(os.path.join(_DF, "utensili.py"), encoding="utf-8").read())

TIPO = R.scheda("tipo") or "banco_pesante_a_quattro_gambe"; MEST = R.scheda("mestiere") or "falegname"
GAM = R.scheda("gambe") or "quattro_divaricate_a_tenone"; ACCE = R.scheda("accessori") or "nessuno"
PIANO = R.scheda("piano") or "asse_unica_spessa"; SOPRA = R.scheda("sopra") or "attrezzi_sparsi"
POS = R.scheda("posizione") or "contro_il_muro"; LEGNO = R.scheda("legno") or "quercia"
_var = R.registro.get("variabili", {})
def non_si_applica(g, perche):
    if g in _var: _var[g]["stato"] = f"non si applica: {perche}"
def nota(g, testo):
    if g in _var: _var[g]["nota"] = testo
RR = R.caso("banco"); LUS = float(R.lusso if R.lusso is not None else 0.2)

# ---------------------------------------------------------------- coerenze (la scelta del master può averle scavalcate)
if TIPO == "tavola_su_cavalletti" and GAM != "cavalletti":
    non_si_applica("gambe", "la tavola posa sui suoi due cavalletti"); GAM = "cavalletti"
if TIPO != "tavola_su_cavalletti" and GAM == "cavalletti":
    non_si_applica("gambe", "i cavalletti reggono solo una tavola sciolta: gambe divaricate a tenone"); GAM = "quattro_divaricate_a_tenone"
if TIPO == "banco_con_morsa_di_legno":
    if GAM == "blocchi_di_tronco": non_si_applica("gambe", "la morsa si avvita nella gamba davanti: quattro gambe"); GAM = "quattro_divaricate_a_tenone"
    if MEST != "falegname": non_si_applica("mestiere", "la morsa di legno è del falegname (coerenza della scheda)"); MEST = "falegname"
if TIPO == "banco_di_vendita_ribaltabile":
    if POS != "sotto_la_finestra": non_si_applica("posizione", "lo sportello ribaltabile è l'anta bassa della finestra di bottega"); POS = "sotto_la_finestra"
    non_si_applica("gambe", "lo sportello si regge sui cardini e su due zampe pieghevoli"); GAM = "zampe_pieghevoli"
    if ACCE != "nessuno": non_si_applica("accessori", "sullo sportello di vendita non si pialla"); ACCE = "nessuno"
if TIPO == "banco_basso_da_sedere":
    if ACCE in ("arresto_di_piallatura", "fori_per_valletto"): non_si_applica("accessori", "banco basso da sedere: senza morsa né arresti (coerenza della scheda)"); ACCE = "nessuno"
if ACCE in ("arresto_di_piallatura", "fori_per_valletto") and MEST not in ("falegname",):
    non_si_applica("accessori", "arresti e valletto solo da falegname (coerenza della scheda)"); ACCE = "nessuno"
VEND = TIPO == "banco_di_vendita_ribaltabile"; BASSO = TIPO == "banco_basso_da_sedere"; MORSA = TIPO == "banco_con_morsa_di_legno"
CAV = GAM == "cavalletti"; CEPPI = GAM == "blocchi_di_tronco"

# ---------------------------------------------------------------- misure
if BASSO: ZT = R.misura("alto_basso"); L = R.misura("lungo_basso"); D = R.misura("profondo_basso"); S = R.misura("spessore_asse")
elif VEND: ZT = R.misura("alto_vendita"); L = R.misura("lungo_vendita"); D = R.misura("profondo_vendita"); S = 0.04
else:
    ZT = R.misura("alto_lavoro"); L = R.misura("lungo"); D = R.misura("profondo")
    S = R.misura("spessore_asse") if CAV else R.misura("spessore_piano")
if MEST == "macellaio" and not (VEND or BASSO): S = max(S, 0.11)                 # ceppo da macellaio: piano grossissimo
G = R.misura("gamba"); SPL = math.radians(R.misura("divaricata_gradi"))
VOX = float(np.clip(L / 720, 0.0026, 0.0036))
TRAV = R.scelta("traverse") if not (CAV or CEPPI or VEND) else "nessuna"
if ACCE == "ripiano_sotto" and TRAV == "nessuna" and not (CAV or CEPPI): TRAV = "lunghe_basse"
CONS = R.segno("piano_consumato"); NCOL = R.conta("colpi_e_tagli"); MAC = R.segno("macchie"); CREP = R.segno("crepe_di_testa")
BRUC = R.segno("bruciature") if MEST == "fabbro" else None; TARLO = R.segno("tarlo"); PIEDI_S = R.segno("piedi_sporchi")
U_RUGG = 0.35 if POS == "sotto_la_tettoia_esterna" else (0.15 if MEST == "macellaio" else 0.0)
U_ACCIAIO = LUS >= 0.3
M = {"tipo": TIPO, "mestiere": MEST, "alto": round(ZT, 3), "lungo": round(L, 3), "profondo": round(D, 3), "spessore": round(S, 3)}
difetto("banco", f"{TIPO.replace('_', ' ')} da {MEST.replace('_', ' ')}, {L:.2f} × {D:.2f} m, alto {ZT:.2f}", "tipo e mestiere dalla scheda delle variabili")

def ruota_su(dirv):
    """Matrice che porta l'asse Z sulla direzione dirv."""
    z = np.array([0, 0, 1.0]); dirv = np.asarray(dirv, float) / np.linalg.norm(dirv)
    ax = np.cross(z, dirv); s = np.linalg.norm(ax); c_ = float(np.dot(z, dirv))
    if s < 1e-9: return np.eye(3) if c_ > 0 else np.diag([1, -1, -1.0])
    ax /= s; K_ = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
    return np.eye(3) + s * K_ + (1 - c_) * K_ @ K_

def scatola(x0, x1, y0, y1, z0, z1): return prisma([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1)
def unisci_bm(lista):
    tot = bmesh.new(); me = bpy.data.meshes.new("tmp_unione")
    for b in lista: b.to_mesh(me); b.free(); tot.from_mesh(me)
    bpy.data.meshes.remove(me); return tot

# ---------------------------------------------------------------- legno: superficie comune (piedi sporchi, tarlo, posizione)
ESTERNO = POS == "sotto_la_tettoia_esterna"
def tinta(P, N, c, faccia="gamba"):
    z = P[:, 2]
    if PIEDI_S and faccia in ("gamba", "ceppo", "cavalletto"):
        lim = 0.12 + 0.05 * rumore(P * [1, 1, 0.2], 9, 3, 41)                            # orlo dello sporco ondulato, non a macchie
        c = mescola(c, smooth(lim, lim - 0.07, z), TIN["fango"] if ESTERNO else COL["sporco"], 0.55 * PIEDI_S)
    if ESTERNO: c = mescola(c, smooth(0.3, 0.9, N[:, 2]) * 0.6 + 0.2, lin((0.52, 0.5, 0.46)), 0.25)     # legno ingrigito dal tempo
    if TARLO:
        fori = smooth(0.965, 0.985, rumore(P, 260, 2, 43)) * (0.4 + 0.6 * smooth(0.8, 0.0, z))
        c = mescola(c, fori * TARLO, COL["sporco"] * 0.35, 0.95)
    if faccia in ("gamba", "traversa", "cavalletto"):                                     # colpi d'ascia: faccette lunghe, poco più scure ai bordi
        c = c * (1 - 0.06 * smooth(0.55, 0.85, np.abs(rumore(P * [0.25, 0.25, 1.0] if faccia != "traversa" else P * [1.0, 0.25, 0.25], 14, 2, 45))))[:, None]
    return c

def legno_(nome, bm, asse, faccia="gamba", locale=None, extra=None, vox=None, smusso=0.004, spig=0.0022, posa=None, incidi=None):
    def _ex(P, N, c, f=faccia):
        c = tinta(P, N, c, f)
        return extra(P, N, c) if extra else c
    pezzo(nome, bm, vox or VOX, asse, smusso=smusso, spigoli=spig * (0.7 + 0.6 * (CONS or 0.3)), locale=locale, extra=_ex, posa=posa or mondo, incidi=incidi)

def ascia(P, N, amp=0.0012, seme=51):
    """Faccette d'ascia lungo la fibra: rilievo largo e piatto, non grana."""
    return P + N * (amp * np.tanh(2.5 * rumore(P * [0.3, 0.3, 1.0], 10, 2, seme)))[:, None]

# ---------------------------------------------------------------- il piano: incavo, colpi, tagli, crepe di testa, fori
g = np.random.default_rng(SEME_P + 11)
X0, X1, Y0, Y1 = -L / 2, L / 2, -D / 2, D / 2
ZB = ZT - S
DENTI = []                                     # colpi di martello (x, y, r)
for k in range(NCOL // 2 if NCOL else 0):
    DENTI.append((g.uniform(X0 + 0.08, X1 - 0.08), g.uniform(Y0 + 0.03, Y1 - 0.05), g.uniform(0.004, 0.009)))
TAGLI = []                                     # tagli di coltello e di sega: segmenti sul piano
for k in range(NCOL - NCOL // 2 if NCOL else 0):
    x, y = g.uniform(X0 + 0.1, X1 - 0.1), g.uniform(Y0 + 0.02, Y1 - 0.04); a = g.normal(0, 0.5) + (0 if g.random() < 0.6 else math.pi / 2)
    l = g.uniform(0.02, 0.12); TAGLI.append((x, y, math.cos(a), math.sin(a), l))
KERF = [(g.uniform(X0 + 0.15, X1 - 0.15), g.normal(0, 0.25)) for k in range(int(g.integers(1, 4)) if NCOL and NCOL > 10 and MEST == "falegname" else 0)]
CREPE = []
if CREP:
    for k in range(int(g.integers(1, 4))):
        CREPE.append((g.choice([-1, 1]), g.uniform(Y0 + 0.06, Y1 - 0.06), g.uniform(0.06, 0.22) * CREP, g.uniform(0.0022, 0.0035)))
FORI = []                                      # fori per il valletto (x, y, r)
XSTOP = X1 - 0.11                              # l'arresto di piallatura sta al capo sinistro (+X), davanti
if ACCE == "fori_per_valletto":
    nf = int(np.clip(L / 0.35, 3, 7)); yf = Y0 + min(0.16, D * 0.3)
    for k in range(nf): FORI.append((X0 + 0.25 + k * (L - 0.5) / max(nf - 1, 1), yf + g.normal(0, 0.004), 0.011))
    if D > 0.5: FORI.append((X1 - 0.3, Y1 - 0.14, 0.011))
def incavo(x, y):
    """Quanto il piano è incavato in (x, y): nel mezzo, verso davanti, dove si pialla."""
    if not CONS: return np.zeros_like(np.asarray(x, float))
    return CONS * 0.0032 * np.exp(-(np.asarray(x) / (L * 0.32)) ** 2) * np.exp(-((np.asarray(y) - (Y0 + D * 0.38)) / (D * 0.33)) ** 2)
def ztop(x, y): return ZT - float(incavo(x, y))

def lavoro_piano(P, N, xa, xb, ya, yb):
    """Deformazione del piano (una asse): incavo, pialla a onde, colpi, segni di sega sullo spigolo, crepe, fori."""
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    su = smooth(ZT - 0.012, ZT - 0.002, z) * smooth(0.3, 0.8, N[:, 2])
    P[:, 2] -= incavo(x, y) * smooth(ZB, ZT, z)
    P[:, 2] += su * 0.00028 * np.sin(x * 2 * math.pi / 0.034 + 2.5 * rumore(P, 5, 2, 61))       # onde della pialla a sgrossare
    for (xd, yd, rd) in DENTI:
        d = np.hypot(x - xd, y - yd); P[:, 2] -= su * 0.0009 * np.clip(1 - (d / rd) ** 2, 0, 1)
    if CONS and ya <= Y0 + 1e-6:                                                                # spigolo davanti arrotondato dalle braccia
        k = smooth(Y0 + 0.022, Y0, y) * smooth(ZT - 0.025, ZT, z)
        P[:, 2] -= k * 0.006 * CONS; P[:, 1] += k * 0.003 * CONS
    if ya <= Y0 + 1e-6:
        for (xk, ak) in KERF:                                                                    # tagli di sega che hanno morso lo spigolo
            m = smooth(0.0026, 0.0012, np.abs((x - xk) - (z - ZT) * math.tan(ak))) * smooth(Y0 + 0.004, Y0, y) * smooth(ZT - 0.04, ZT - 0.01, z)
            P[:, 1] += m * 0.007
    for (sx, yc, lc, w) in CREPE:                                                              # fessura che parte dalla testa
        xe = X1 if sx > 0 else X0
        if (sx > 0 and xb < X1 - 1e-6) or (sx < 0 and xa > X0 + 1e-6): continue
        t = np.clip(1 - np.abs(x - xe) / lc, 0, 1) ** 1.3
        m = smooth(w, w * 0.2, np.abs(y - yc + 0.004 * np.sin(x * 40))) * t
        P -= N * (0.006 * m)[:, None]
    for (xf, yf, rf) in FORI:                                                                  # foro passante del valletto (pozzetto buio)
        d = np.hypot(x - xf, y - yf); P[:, 2] -= smooth(ZT - 0.02, ZT, z) * smooth(rf + 0.001, rf - 0.0015, d) * 0.045
    if ACCE == "arresto_di_piallatura":
        d = np.maximum(np.abs(x - XSTOP), np.abs(y - (Y0 + 0.09))); P[:, 2] -= smooth(ZT - 0.02, ZT, z) * smooth(0.029, 0.026, d) * 0.012
    return P

def colori_piano(P, N, c):
    """Colori del piano: tagli scuri con l'orlo chiaro, colpi, macchie del mestiere dove si lavora, consumo davanti."""
    x, y, z = P[:, 0], P[:, 1], P[:, 2]; su = smooth(0.5, 0.9, N[:, 2]) * smooth(ZT - 0.02, ZT - 0.004, z)
    if CONS: c = mescola(c, su * smooth(Y0 + 0.2, Y0 + 0.02, y) * smooth(0.2, 0.8, rumore(P, 3, 2, 71)), COL["consumato"], 0.35 * CONS)
    for (xt, yt, ux, uy, l) in TAGLI:
        dx, dy = x - xt, y - yt; t = np.clip(dx * ux + dy * uy, 0, l); d = np.hypot(dx - t * ux, dy - t * uy)
        c = mescola(c, su * smooth(0.0011, 0.0004, d), COL["sporco"] * 0.55, 0.85)
        c = mescola(c, su * smooth(0.0022, 0.0012, d) * smooth(0.0008, 0.0013, d), COL["consumato"], 0.45)
    for (xd, yd, rd) in DENTI:
        d = np.hypot(x - xd, y - yd); c = mescola(c, su * smooth(rd, rd * 0.4, d), COL["sporco"], 0.25)
    for (xf, yf, rf) in FORI:
        d = np.hypot(x - xf, y - yf); c = mescola(c, smooth(rf + 0.004, rf, d) * smooth(ZT - 0.006, ZT, z), COL["sporco"], 0.6)
        c = mescola(c, smooth(ZT - 0.004, ZT - 0.01, z) * smooth(rf + 0.002, rf - 0.002, d), lin((0.03, 0.025, 0.02)), 0.95)
    if MAC:
        for (xm, ym, rm, col, f, gr) in MACCHIE:
            d = np.hypot(x - xm, (y - ym) * 1.3) + 0.012 * rumore(P, 30, 2, 73 + abs(int(xm * 100)))
            c = mescola(c, su * smooth(rm, rm * 0.55, d) * (0.6 + 0.4 * smooth(0.2, 0.7, rumore(P, gr, 2, 75))), col, f * MAC)
    if BRUC:
        for (xb, yb, rb, anello) in BRUCIA:
            d = np.hypot(x - xb, y - yb)
            m = smooth(rb * 0.9, rb * 1.1, d) * smooth(rb * 1.35, rb * 1.15, d) if anello else smooth(rb, rb * 0.3, d)
            c = mescola(c, su * m, lin((0.05, 0.035, 0.025)), 0.85 * BRUC)
    return c

# macchie del mestiere, poste dove si lavora (non a caso sul legno): colla, tannino, sangue, gesso, unto
MACCHIE = []
_col_m = {"falegname": [(TIN["cera"] * 0.55, 0.5, 18), (lin((0.36, 0.22, 0.08)), 0.45, 14)],
          "calzolaio_o_conciatore": [(TIN["tannino_ferro"], 0.6, 12), (TIN["cuoio_scuro"] * 0.7, 0.5, 20)],
          "fabbro": [(lin((0.08, 0.07, 0.06)), 0.6, 16)], "tessitore_o_sarto": [(TIN["gesso"], 0.35, 40), (TIN["tela_blu"] * 0.6, 0.3, 16)],
          "macellaio": [(TIN["sangue_secco"], 0.75, 10), (TIN["sangue_secco"] * 0.6, 0.6, 14)], "casa": [(TIN["unto"], 0.45, 10), (TIN["gesso"] * 0.9, 0.3, 30)]}[MEST]
if MAC:
    for k in range(int(g.integers(2, 6))):
        col, f, gr = _col_m[k % len(_col_m)]
        MACCHIE.append((g.normal(0, L * 0.2), Y0 + D * g.uniform(0.25, 0.6), g.uniform(0.03, 0.1) * (1.6 if MEST == "macellaio" else 1), col, f, gr))
BRUCIA = [(g.uniform(X0 + 0.15, X1 - 0.15), g.uniform(Y0 + 0.05, Y1 - 0.08), g.uniform(0.012, 0.035), g.random() < 0.5) for k in range(int(g.integers(3, 9)))] if BRUC else []
if CONS: difetto("piano", f"incavato nel mezzo di {CONS * 3.2:.1f} mm, spigolo davanti arrotondato", R.dati["segni"]["piano_consumato"]["motivo"])
if NCOL: difetto("piano", f"{len(DENTI)} colpi di martello e {len(TAGLI)} tagli" + (f", {len(KERF)} morsi di sega sullo spigolo" if KERF else ""), R.dati["segni"]["colpi_e_tagli"]["motivo"])
if MAC: difetto("piano", f"{len(MACCHIE)} macchie da {MEST.replace('_', ' ')} dove si lavora", R.dati["segni"]["macchie"]["motivo"])
if CREPE: difetto("piano", f"{len(CREPE)} crepe di testa lunghe fino a {max(c_[2] for c_ in CREPE) * 100:.0f} cm", R.dati["segni"]["crepe_di_testa"]["motivo"])
if BRUC: difetto("piano", f"{len(BRUCIA)} bruciature del ferro caldo", R.dati["segni"]["bruciature"]["motivo"])
if TARLO: difetto("legno", "forellini di tarlo più fitti in basso", R.dati["segni"]["tarlo"]["motivo"])

PIANI = []                                      # nomi delle assi del piano
def fai_piano(y_div=None):
    """Una asse spessa o due assi accostate (fessura di 3 mm, traverse sotto inchiodate)."""
    if PIANO == "due_assi" and not VEND:
        yd = y_div if y_div is not None else Y0 + D * RR.uniform(0.45, 0.56)
        parti = [("piano_davanti", Y0, yd - 0.0015), ("piano_dietro", yd + 0.0015, Y1)]
    else: parti = [("piano", Y0, Y1)]
    for nome, ya, yb in parti:
        dz = 0.0 if nome != "piano_dietro" else -RR.uniform(0.0005, 0.0018)      # le due assi non sono mai alla stessa quota
        bm = scatola(X0 + RR.normal(0, 0.004), X1 + RR.normal(0, 0.004), ya, yb, ZB + dz, ZT + dz)
        legno_(nome, bm, 0, "piano", locale=lambda P, N, ya=ya, yb=yb: lavoro_piano(P, N, X0, X1, ya, yb), extra=colori_piano,
               smusso=0.005, spig=0.0028)
        PIANI.append(nome)
    if len(parti) == 2:
        unisci("piano_dietro", "piano_davanti")
        difetto("piano", "due assi accostate con la fessura e il dislivello fra l'una e l'altra", "piano della scheda delle variabili")

# ---------------------------------------------------------------- sostegni
APPOGGI_P = []                                  # (nome, x, y, r) piedi sul pavimento
GAMBE = []                                      # (nome, cima, u) gambe divaricate
ZL = 0.18                                       # quota delle traverse basse

def gamba_divaricata(nome, xt, yt, sx, sy, spl_y=None, sez=None, tonda=False):
    """Gamba squadrata d'ascia (o tonda, a palo) che passa il piano a tenone: divaricata verso fuori di SPL."""
    sy_spl = SPL if spl_y is None else spl_y
    u = np.array([-sx * math.tan(SPL), -sy * math.tan(sy_spl), 1.0]); u /= np.linalg.norm(u)
    Ru = ruota_su(u); top = np.array([xt, yt, ZB])
    Hl = ZB / u[2] + 0.02; a, b = (sez or (G, G * 0.92))
    if tonda: bm = girato([(-Hl, a / 2 * 0.92), (-Hl * 0.5, a / 2), (0.0, a / 2 * 0.95)], 14)
    else: bm = scatola(-a / 2, a / 2, -b / 2, b / 2, -Hl, 0.0)
    def _posa(P, top=top, Ru=Ru):
        Q = P @ Ru.T + top; Q[:, 2] = np.maximum(Q[:, 2], 0.0); return mondo(Q)
    def _loc(P, N): return ascia(P, N, 0.0014 if not tonda else 0.0009, 53 + len(GAMBE))
    def _sb(P, N):                                   # piede sbrecciato: qualche scheggia saltata sugli spigoli in basso
        m = smooth(-Hl + 0.05, -Hl, P[:, 2]) * smooth(0.6, 0.85, rumore(P, 25, 2, 57 + len(GAMBE)))
        return P - N * (0.004 * m * (PIEDI_S or 0.3))[:, None]
    legno_(nome, bm, 2, "gamba", locale=_loc, incidi=_sb, smusso=0.007 if not tonda else 0.0, spig=0.003 if not tonda else 0.0, posa=_posa)
    foot = top - u * (ZB / u[2]); APPOGGI_P.append((nome, foot[0], foot[1], a * 0.75)); GAMBE.append((nome, top, u))
    # tenone passante a vista sul piano, col cuneo piantato di traverso
    tn = f"tenone_{nome}"; ta, tb = a * 0.62, b * 0.7
    if tonda: bmt = girato([(ZB - 0.03, a / 2 * 0.8), (ZT + 0.0012, a / 2 * 0.8)], 16)
    else: bmt = scatola(-ta / 2, ta / 2, -tb / 2, tb / 2, ZB - 0.03, ZT + 0.0012)
    for v in bmt.verts: v.co.x += xt; v.co.y += yt
    for v in bmt.verts: v.co.z -= float(incavo(xt, yt))
    legno_(tn, bmt, 2, "tenone", smusso=0.0015, spig=0.001, extra=lambda P, N, c: mescola(c, smooth(0.6, 0.9, N[:, 2]), COL["testa"], 0.5))
    wn = f"cuneo_{nome}"; wl = (tb if not tonda else a * 0.8) + 0.004
    bmw = scatola(-wl / 2, wl / 2, -0.0028, 0.0028, ZT - 0.03, ZT + 0.0025) if True else None
    aw = 0.0 if sx * sy > 0 else 0.0
    for v in bmw.verts:
        v.co.x, v.co.y = v.co.y + xt, v.co.x + yt                 # il cuneo va di traverso alla fibra del piano (lungo Y)
        v.co.z -= float(incavo(xt, yt))
    legno_(wn, bmw, 1, "cuneo", vox=0.0014, smusso=0.0008, spig=0.0008, extra=lambda P, N, c: c * 1.08)
    unisci(nome, PIANI[0] if len(PIANI) == 1 else "piano_*"); unisci(tn, nome); unisci(wn, tn)
    return nome

def centro_gamba(nome, z):
    for n, top, u in GAMBE:
        if n == nome: return top + u * ((z - top[2]) / u[2])

def traversa(nome, pa, pb, sez=(0.05, 0.065), asse=0):
    """Traversa fra due gambe, incastrata a tenone e fermata da caviglie (i tondini a vista sulla gamba)."""
    d = pb - pa; Lt = np.linalg.norm(d); u = d / Lt
    bm = scatola(-sez[0] / 2, sez[0] / 2, -sez[1] / 2, sez[1] / 2, -G * 0.35, Lt + G * 0.35)
    Rm = ruota_su(u)
    legno_(nome, bm, 2, "traversa", locale=lambda P, N: ascia(P, N, 0.001, 59), smusso=0.005, spig=0.002, posa=lambda P, Rm=Rm, pa=pa: mondo(P @ Rm.T + pa))
    return nome

def caviglia(nome, c, dirv, lungo):
    """Caviglia di legno spaccato, tonda e un po' storta, che sporge di 3-6 mm dalla gamba."""
    dirv = np.asarray(dirv, float) / np.linalg.norm(dirv)
    P = np.array([c - dirv * lungo / 2 + dirv * lungo * t for t in np.linspace(0, 1, 8)])
    legno_(nome, tubo(P, 0.0075, 10), 2, "tenone", vox=0.0013, smusso=0.0, spig=0.0008,
           extra=lambda P_, N, c_: mescola(c_, np.ones(len(P_)), COL["testa"], 0.45))

def quattro_gambe():
    rx, ry = (0.14 if not MORSA else 0.07), 0.09
    ys = (Y0 + ry, Y1 - ry) if not MORSA else (Y0 + G * 0.5 + 0.004, Y1 - ry)
    nomi = {}
    for sx in (-1, 1):
        for sy in (-1, 1):
            spl_y = 0.0 if (MORSA and sy < 0) else None                  # la gamba della morsa sta a piombo, a filo del piano
            nm = f"gamba_{'sx' if sx > 0 else 'dx'}_{'dav' if sy < 0 else 'die'}"
            gamba_divaricata(nm, sx * (L / 2 - rx), ys[0] if sy < 0 else ys[1], sx, sy, spl_y=spl_y); nomi[(sx, sy)] = nm
    global ZL
    if TRAV != "nessuna":
        zl = RR.uniform(0.14, 0.22) if not BASSO else 0.12; ZL = zl
        for sx in (-1, 1):                                                # traverse corte ai capi
            a, b = centro_gamba(nomi[(sx, -1)], zl), centro_gamba(nomi[(sx, 1)], zl)
            tn = traversa(f"traversa_capo_{'sx' if sx > 0 else 'dx'}", a, b); unisci(tn, nomi[(sx, -1)], nomi[(sx, 1)])
            for sy in (-1, 1):
                cg = a if sy < 0 else b; caviglia(f"caviglia_{tn}_{sy + 1}", cg + np.array([0, 0, 0.012]), (1, 0, 0), G * 1.12); unisci(f"caviglia_{tn}_{sy + 1}", nomi[(sx, sy)])
        if TRAV == "a_H":
            a = (centro_gamba(nomi[(-1, -1)], zl) + centro_gamba(nomi[(-1, 1)], zl)) / 2; b = (centro_gamba(nomi[(1, -1)], zl) + centro_gamba(nomi[(1, 1)], zl)) / 2
            traversa("traversa_lunga", a + np.array([0, 0, 0.0]), b); unisci("traversa_lunga", "traversa_capo_*")
        else:
            zl2 = zl + 0.0
            for sy in (-1, 1):
                a, b = centro_gamba(nomi[(-1, sy)], zl2 + 0.07), centro_gamba(nomi[(1, sy)], zl2 + 0.07)
                tn = traversa(f"traversa_lunga_{'dav' if sy < 0 else 'die'}", a, b); unisci(tn, nomi[(-1, sy)], nomi[(1, sy)])
                for sx in (-1, 1):
                    cg = a if sx < 0 else b; caviglia(f"caviglia_{tn}_{sx + 1}", cg, (0, 1, 0), G * 1.12); unisci(f"caviglia_{tn}_{sx + 1}", nomi[(sx, sy)])
        difetto("gambe", f"quattro gambe divaricate di {math.degrees(SPL):.0f}°, tenoni passanti con cunei, traverse {TRAV.replace('_', ' ')} fermate a caviglie", "gambe della scheda e struttura")
    else:
        difetto("gambe", f"quattro gambe divaricate di {math.degrees(SPL):.0f}°, tenoni passanti con cunei, senza traverse (alla Saalburg)", "gambe della scheda e struttura")
    return nomi

def cavalletti():
    """Due cavalletti: cappello squadrato e quattro zampe tonde divaricate piantate a cuneo (sporgono sopra)."""
    global ZB
    n = 2 if L < 2.4 else 3; xs = np.linspace(X0 + 0.28, X1 - 0.28, n); hc = 0.085; wc = 0.09
    for i, xc in enumerate(xs):
        cn = f"cavalletto_{i + 1}"; lc = D + 0.14
        bm = scatola(xc - wc / 2, xc + wc / 2, -lc / 2, lc / 2, ZB - hc, ZB)
        legno_(cn, bm, 1, "cavalletto", locale=lambda P, N: ascia(P, N, 0.0012, 61 + i), smusso=0.006, spig=0.003)
        unisci("piano_*" if len(PIANI) > 1 else PIANI[0], cn)
        for sy in (-1, 1):
            for sx in (-1, 1):
                zn = f"zampa_{i + 1}_{'dav' if sy < 0 else 'die'}_{'sx' if sx > 0 else 'dx'}"
                xt, yt = xc + sx * wc * 0.18, sy * (lc / 2 - 0.05); r = 0.024
                u = np.array([-sx * math.tan(math.radians(11)), -sy * math.tan(math.radians(14)), 1.0]); u /= np.linalg.norm(u)
                Ru = ruota_su(u); top = np.array([xt, yt, ZB - hc]); Hl = (ZB - hc) / u[2] + 0.02
                bm = girato([(-Hl, r * 0.9), (-Hl * 0.6, r), (0.0, r), (hc + 0.002, r * 0.85)], 9)        # zampa spaccata: sezione a 9 facce irregolari
                def _posa(P, top=top, Ru=Ru):
                    Q = P @ Ru.T + top; Q[:, 2] = np.maximum(Q[:, 2], 0.0); return mondo(Q)
                legno_(zn, bm, 2, "gamba", locale=lambda P, N: ascia(P, N, 0.0016, 63), smusso=0.0, spig=0.002, posa=_posa)
                foot = top - u * ((ZB - hc) / u[2]); APPOGGI_P.append((zn, foot[0], foot[1], r))
                unisci(zn, cn)
                wn = f"cuneo_{zn}"; bmw = scatola(-0.022, 0.022, -0.0025, 0.0025, ZB - 0.025, ZB + 0.0012)
                tp = top + u * (hc / u[2])
                for v in bmw.verts: v.co.x += tp[0]; v.co.y += tp[1]
                legno_(wn, bmw, 0, "cuneo", vox=0.0013, smusso=0.0006, spig=0.0006, extra=lambda P, N, c: c * 1.1)
                unisci(wn, zn)
    difetto("cavalletti", f"{n} cavalletti con le zampe tonde piantate a cuneo nel cappello", "gambe della scheda: cavalletti")
    return xs

def ceppi():
    """Rocchi di tronco con la corteccia, le teste segate e fese a raggiera: il piano ci posa sopra."""
    n = 2 if L < 2.3 else 3; xs = np.linspace(X0 + 0.32, X1 - 0.32, n); nomi = []
    for i, xc in enumerate(xs):
        nm = f"ceppo_{i + 1}"; Dc = R.misura("ceppo_diametro") * RR.uniform(0.9, 1.1); h = ZB + 0.006
        gk = np.random.default_rng(SEME_P + 300 + i); ph = gk.uniform(0, 6.28, 4)
        def ka(A, ph=ph): return 1 + 0.06 * np.sin(A * 2 + ph[0]) + 0.04 * np.sin(A * 3 + ph[1]) + 0.03 * np.sin(A * 5 + ph[2])
        bm = girato([(0.0, Dc / 2 * 1.04), (0.03, Dc / 2), (h * 0.5, Dc / 2 * 0.97), (h, Dc / 2 * 0.95)], 40, raggio_ang=ka)
        for v in bm.verts: v.co.x += xc; v.co.y += RR.normal(0, 0.01) * 0
        nr = int(gk.integers(3, 7)); ar = gk.uniform(0, 6.28, nr)
        def _cort(P, N, xc=xc, Dc=Dc, ar=ar):
            lato = smooth(0.6, 0.3, np.abs(N[:, 2])); A = np.arctan2(P[:, 1], P[:, 0] - xc)
            sol = np.abs(np.sin(A * 18 + 2 * rumore(P, 6, 2, 81))) ** 3          # corteccia a solchi verticali
            P = P + N * (lato * (0.004 * sol - 0.002 + 0.0015 * rumore(P, 30, 2, 83)))[:, None]
            rr = np.hypot(P[:, 0] - xc, P[:, 1]); testa = smooth(0.7, 0.9, np.abs(N[:, 2]))
            for a in ar:                                                     # fessure radiali sulle teste
                dA = np.abs(np.angle(np.exp(1j * (A - a)))) * rr
                P = P - N * (testa * smooth(0.003, 0.0, dA) * smooth(Dc * 0.08, Dc * 0.3, rr) * 0.012)[:, None]
            return P
        def _tc(P, N, c, xc=xc, Dc=Dc):
            lato = smooth(0.6, 0.3, np.abs(N[:, 2]))
            c = mescola(c, lato, TIN["corteccia_quercia"] if LEGNO != "faggio" else TIN["corteccia_faggio"], 0.92)
            c = mescola(c, lato * smooth(0.5, 0.9, rumore(P, 40, 2, 85)), TIN["muschio"] if ESTERNO else COL["sporco"], 0.4)
            rr = np.hypot(P[:, 0] - xc, P[:, 1]); testa = smooth(0.7, 0.9, np.abs(N[:, 2]))
            ane = smooth(0.4, 0.9, 0.5 + 0.5 * np.sin(rr * 2 * math.pi / 0.006 + 1.5 * rumore(P, 8, 2, 87)))
            c = mescola(c, testa * ane, COL["vena"], 0.45)
            return mescola(c, testa * smooth(Dc * 0.47, Dc * 0.5, rr), lin((0.85, 0.78, 0.62)), 0.5)       # alburno chiaro sotto la scorza
        legno_(nm, bm, 2, "ceppo", locale=_cort, extra=_tc, smusso=0.0, spig=0.0, vox=0.004)
        APPOGGI_P.append((nm, xc, 0.0, Dc / 2)); nomi.append(nm)
        unisci("piano_*" if len(PIANI) > 1 else PIANI[0], nm)
    difetto("ceppi", f"{n} rocchi di tronco con la corteccia, teste fese a raggiera", "gambe della scheda: blocchi di tronco")
    return nomi

# ---------------------------------------------------------------- morsa di legno (banco del falegname)
def morsa():
    """Morsa a vite di legno sulla gamba davanti sinistra: ganascia, vite filettata, testa con la spranga, guida sotto."""
    xl = X1 - 0.07; yf = Y0; ap = RR.uniform(0.015, 0.07) if SOPRA != "pezzo_in_lavorazione" else 0.03
    yg1 = yf - ap; yg0 = yg1 - 0.06; zg0, zg1 = 0.22, ZT + 0.004
    legno_("ganascia", scatola(xl - 0.1, xl + 0.1, yg0, yg1, zg0, zg1), 2, "traversa", locale=lambda P, N: ascia(P, N, 0.0008, 91), smusso=0.006, spig=0.002)
    zv = ZT - 0.12; rv = 0.03
    yv0, yv1 = yg0 - 0.075, Y0 + G + 0.01
    P = np.array([[xl, y, zv] for y in np.linspace(yv0, yv1, 30)])
    legno_("vite", tubo(P, rv, 20), 1, "tenone", vox=0.0018, smusso=0.0, spig=0.0)
    hel = np.array([[xl + (rv + 0.002) * math.cos(t), y, zv + (rv + 0.002) * math.sin(t)] for t, y in zip(np.linspace(0, 2 * math.pi * (yv1 - yg1) / 0.02, 260), np.linspace(yg1, yv1, 260))])
    legno_("filetto", tubo(hel, 0.0042, 8), 1, "tenone", vox=0.0014, smusso=0.0, spig=0.0); unisci("filetto", "vite")
    bmh = girato([(0, rv * 1.1), (0.012, rv * 2.1), (0.045, rv * 2.15), (0.06, rv * 1.6), (0.075, rv * 1.05)], 28)
    for v in bmh.verts: v.co.x, v.co.y, v.co.z = v.co.x + xl, yg0 - v.co.z, v.co.y + zv
    legno_("testa_vite", bmh, 1, "tenone", vox=0.0018, smusso=0.0, spig=0.0012); unisci("testa_vite", "vite", "ganascia"); unisci("vite", "ganascia")
    off = RR.uniform(-0.1, 0.1)
    P = np.array([[xl + off + t, yg0 - 0.035, zv] for t in np.linspace(-0.18, 0.18, 20)])
    legno_("spranga", tubo(P, 0.0135, 12), 0, "tenone", vox=0.0015, smusso=0.0, spig=0.001); unisci("spranga", "testa_vite")
    for s in (-1, 1):                                      # pomoli alle punte della spranga
        bmp = girato([(0, 0.0135), (0.01, 0.02), (0.02, 0.0)], 14)
        for v in bmp.verts: v.co.x, v.co.y, v.co.z = xl + off + s * (0.18 + v.co.z), yg0 - 0.035 + v.co.y, zv + v.co.x
        legno_(f"pomolo_{s + 1}", bmp, 0, "tenone", vox=0.0013, smusso=0.0, spig=0.0); unisci(f"pomolo_{s + 1}", "spranga")
    zgd = 0.3
    legno_("guida", scatola(xl - 0.02, xl + 0.02, yg0 - 0.01, Y0 + G + 0.02, zgd - 0.022, zgd + 0.022), 1, "traversa", smusso=0.003, spig=0.0015)
    unisci("guida", "ganascia")
    for k in range(5):                                     # fori della guida per il perno
        pass
    Pp = np.array([[xl - 0.035, Y0 - 0.02 - ap * 0.5, zgd], [xl + 0.035, Y0 - 0.02 - ap * 0.5, zgd]])
    ferro_u("perno_guida", tubo(fitto(Pp, 0.004), 0.0045, 10), 0.0008, mondo); unisci("perno_guida", "guida")
    difetto("morsa", f"morsa a vite di legno aperta di {ap * 100:.0f} cm, filetto consumato, guida col perno", "tipo della scheda: banco con morsa di legno")
    return {"y_morsa": (yg1, yf), "x": xl}

# ---------------------------------------------------------------- accessori
def arresto():
    """Arresto di piallatura: tassello quadro che passa il piano e sporge, con il ferro dentato inchiodato."""
    h = RR.uniform(0.012, 0.028); yc = Y0 + 0.09; zt_ = ZT - float(incavo(XSTOP, yc))
    legno_("arresto", scatola(XSTOP - 0.026, XSTOP + 0.026, yc - 0.026, yc + 0.026, ZB - 0.02, zt_ + h), 2, "tenone", vox=0.0016, smusso=0.002, spig=0.0012,
           extra=lambda P, N, c: mescola(c, smooth(0.6, 0.9, N[:, 2]), COL["testa"], 0.4))
    unisci("arresto", PIANI[0])
    xs = np.linspace(yc - 0.022, yc + 0.022, 9); pts = []
    for i, y in enumerate(xs): pts.append((y, zt_ + h + (0.006 if i % 2 == 0 else 0.0)))
    prof = [(yc - 0.024, zt_ + h - 0.02)] + pts + [(yc + 0.024, zt_ + h - 0.02)]
    bm = prisma([(p[0], p[1]) for p in prof], 0.0, 0.003)
    for v in bm.verts: v.co.x, v.co.y, v.co.z = XSTOP - 0.026 - v.co.z, v.co.x, v.co.y
    ferro_u("dentato", bm, 0.0007, mondo, faccia=lambda P: smooth(zt_ + h, zt_ + h + 0.005, P[:, 2])); unisci("dentato", "arresto")
    difetto("arresto", f"arresto di piallatura alto {h * 1000:.0f} mm col ferro dentato", "accessori della scheda")

def valletto(xf, yf):
    """Valletto: ferro tondo piegato a pastorale, il gambo nel foro, la zampa schiacciata sul piano."""
    zt_ = ZT - float(incavo(xf, yf)); a = RR.uniform(0, 2 * math.pi) if SOPRA != "pezzo_in_lavorazione" else math.pi
    ux, uy = math.cos(a), math.sin(a)
    P = liscia([[xf, yf, zt_ - 0.04], [xf, yf, zt_ + 0.06], [xf + 0.02 * ux, yf + 0.02 * uy, zt_ + 0.11], [xf + 0.08 * ux, yf + 0.08 * uy, zt_ + 0.115],
                [xf + 0.15 * ux, yf + 0.15 * uy, zt_ + 0.05], [xf + 0.18 * ux, yf + 0.18 * uy, zt_ + 0.009]], 0.004)
    r = np.interp(np.linspace(0, 1, len(P)), [0, 0.5, 0.85, 1], [0.0095, 0.0105, 0.0085, 0.006])
    ferro_u("valletto", tubo(P, r, 12), 0.0009, mondo, faccia=lambda Q: smooth(zt_ + 0.02, zt_ + 0.005, Q[:, 2]) * smooth(zt_ + 0.08, zt_ + 0.1, np.abs(Q[:, 2] - zt_ + 0.08)))
    zp = zt_ - 0.0045; pad = cumulo(xf + 0.185 * ux, yf + 0.185 * uy, zp, 0.03, 0.022, 0.012, esp=2.2)
    ferro_u("zampa_valletto", pad, 0.0008, mondo); unisci("zampa_valletto", "valletto", PIANI[0] if len(PIANI) == 1 else "piano_*"); unisci("valletto", "zampa_valletto")
    return (xf + 0.185 * ux, yf + 0.185 * uy)

def ripiano(z):
    """Ripiano di assi posato sulle traverse lunghe: ritagli, un vaso, una corda."""
    if "traversa_lunga_dav" not in [p.name for p in pezzi]: return None
    a = centro_gamba("gamba_dx_dav", z); b = centro_gamba("gamba_dx_die", z)
    ya, yb = a[1] - 0.02, b[1] + 0.02; zs = z + 0.024
    xa, xb = X0 + 0.14 + G * 0.6, X1 - 0.14 - G * 0.6
    n = max(3, int((xb - xa) / 0.2)); xk = np.linspace(xa, xb, n + 1)          # assi corte di traverso, posate sulle due traverse lunghe
    for k in range(n):
        legno_(f"ripiano_{k + 1}", scatola(xk[k] + 0.003, xk[k + 1] - 0.003, ya + RR.normal(0, 0.006), yb + RR.normal(0, 0.006), zs, zs + 0.022), 1, "traversa", smusso=0.002, spig=0.0015)
        unisci(f"ripiano_{k + 1}", "traversa_lunga_*")
    zr = zs + 0.022
    for k in range(int(RR.integers(3, 7))):              # ritagli di legno
        lx, ly, lz = RR.uniform(0.08, 0.3), RR.uniform(0.04, 0.12), RR.uniform(0.02, 0.05)
        cx = RR.uniform(xa + 0.15, xb - 0.15); cy = RR.uniform(ya + 0.06, yb - 0.06); a_ = RR.normal(0, 0.4)
        bm = scatola(-lx / 2, lx / 2, -ly / 2, ly / 2, 0, lz); Rm = ruota_z(a_); zz = zr - 0.0006
        legno_(f"ritaglio_{k + 1}", bm, 0, "traversa", vox=0.0018, smusso=0.002, spig=0.0015, posa=lambda P, Rm=Rm, c=(cx, cy, zz): mondo(P @ Rm.T + np.array(c)))
        unisci(f"ritaglio_{k + 1}", "ripiano_*")
    difetto("ripiano", "ripiano di tre assi sulle traverse con i ritagli di legno", "accessori della scheda")
    return zr

# ---------------------------------------------------------------- oggetti del mestiere
OGG = []                                         # rettangoli occupati sul piano (x0, x1, y0, y1)
def libero(x0, x1, y0, y1):
    for a, b, c, d in OGG:
        if x0 < b and x1 > a and y0 < d and y1 > c: return False
    return True
def posto(lx, ly, tent=60, y_pref=None):
    """Cerca un posto libero sul piano per un oggetto lx × ly (allineato a X): restituisce il centro o None."""
    for _ in range(tent):
        x = RR.uniform(X0 + lx / 2 + 0.05, X1 - lx / 2 - 0.05); y = RR.uniform(Y0 + ly / 2 + 0.03, Y1 - ly / 2 - 0.03) if y_pref is None else y_pref + RR.normal(0, 0.02)
        if libero(x - lx / 2, x + lx / 2, y - ly / 2, y + ly / 2): OGG.append((x - lx / 2, x + lx / 2, y - ly / 2, y + ly / 2)); return x, y
    return None
BASE_P = lambda: PIANI[0] if len(PIANI) == 1 else "piano_*"

def utensile(chiave, nome):
    """Posa un utensile coricato sul piano, dove c'è posto, quasi parallelo al bordo."""
    gu = np.random.default_rng(SEME_P + 500 + len(OGG)); prova = UTENSILI[chiave]
    dims = {"martello": (0.36, 0.13), "mazza": (0.8, 0.16), "ascia": (0.6, 0.2), "ascia_da_squadro": (0.7, 0.25), "tenaglie": (0.45, 0.1),
            "pialla": (0.3, 0.08), "sega_a_telaio": (0.75, 0.42), "scalpello": (0.3, 0.05), "trivella_a_succhiello": (0.6, 0.35),
            "coltello_da_lavoro": (0.3, 0.05), "mannaia": (0.45, 0.14), "lesina_e_ago": (0.16, 0.04), "forbici_a_molla": (0.3, 0.07)}[chiave]
    p = posto(dims[0] + 0.03, dims[1] + 0.03)
    if p is None: return None
    a = gu.normal(0, 0.12) + (math.pi if gu.random() < 0.5 else 0.0); Rm = ruota_z(a)
    c = np.array([p[0], p[1], 0.0]) - Rm @ np.array([dims[0] / 2, 0, 0]); c[2] = ztop(p[0], p[1]) - 0.0006
    n0 = len(legno.LAVORI); r = prova(nome, c, Rm, gu)
    # poggia sul piano solo ciò che sta davvero in basso (una mazza coricata poggia sulla testa, il manico resta sollevato)
    zmin = {L_["o"].name: min(v.co.z for v in L_["o"].data.vertices) for L_ in legno.LAVORI[n0:] if len(L_["o"].data.vertices)}
    z0_ = min(zmin.values()) if zmin else 0.0
    for b in r["base"]:
        if b not in zmin or zmin[b] < z0_ + 0.0025: unisci(b, BASE_P())
    return r

def trucioli(nome, cx, cy, n, z0, sparsi=0.12, base=None, larghi=(0.015, 0.035)):
    """Trucioli di pialla: nastri sottili che partono piatti e si arrotolano; un solo pezzo a foglio."""
    gt = np.random.default_rng(SEME_P + 700 + int(cx * 1000) % 97); bms = []
    for k in range(n):
        w = gt.uniform(*larghi); l = gt.uniform(0.16, 0.42); r0 = gt.uniform(0.01, 0.022); s0 = l * gt.uniform(0.05, 0.2)       # nastri lunghi arrotolati a spirale (truciolo di pialla)
        s = np.linspace(0, l, max(12, int(l / 0.004))); deriva = gt.normal(0, 0.15)
        pts = []
        for si in s:
            if si < s0: pts.append((si, 0.0, 0.0))
            else:
                r = r0 * (1 - 0.35 * (si - s0) / max(l - s0, 1e-6)); th = (si - s0) / r0
                pts.append((s0 + r * math.sin(th), deriva * (si - s0) + w * 1.1 * th / (2 * math.pi), r * (1 - math.cos(th))))
        pts = np.array(pts); Pg = np.stack([pts + np.array([0, (j - 1) * w / 2, 0]) for j in range(3)], 1)
        bm = griglia(Pg)
        a = gt.uniform(0, 2 * math.pi); Rz = ruota_z(a); x, y = cx + gt.normal(0, sparsi), cy + gt.normal(0, sparsi * 0.5)
        zb = (z0(x, y) if callable(z0) else z0) + 0.0004
        for v in bm.verts:
            q = Rz @ np.array(v.co) + np.array([x, y, zb]); v.co = tuple(q)
        bms.append(bm)
    bm = unisci_bm(bms)
    pezzo(nome, bm, 0.0012, 0, smusso=0.0, spigoli=0.0, foglio=0.0007, posa=mondo,
          extra=lambda P, N, c: mescola(c, np.ones(len(P)), TIN["truciolo"], 0.55) * (1.05 + 0.1 * smooth(-0.5, 0.5, rumore(P, 30, 2, 701)))[:, None])
    if base: unisci(nome, base)
    return nome

def ciotola(nome, cx, cy, z0, r, col):
    prof = [(0.0, 1e-6), (0.0, r * 0.45), (r * 0.08, r * 0.7), (r * 0.35, r * 0.93), (r * 0.6, r), (r * 0.62, r * 0.96), (r * 0.15, r * 0.66), (r * 0.12, 1e-6)]
    bm = girato(liscio_prof(prof), 40)
    for v in bm.verts: v.co.x += cx; v.co.y += cy; v.co.z += z0
    pezzo(nome, bm, 0.0012, 2, smusso=0.0, spigoli=0.0008, posa=mondo, extra=lambda P, N, c: mescola(c, np.ones(len(P)), col, 0.5) if col is not None else c)
def liscio_prof(prof):
    P = np.array(prof, float); out = [tuple(P[0])]
    for a, b in zip(P, P[1:]):
        for t in np.linspace(0, 1, 5)[1:]: out.append(tuple(a + (b - a) * t))
    return out

def pezzo_in_lavorazione(info_morsa=None):
    """Il lavoro sul banco, secondo il mestiere."""
    base = BASE_P()
    if MEST == "falegname":
        lx, ly, lz = RR.uniform(0.7, 1.1) if L > 1.5 else 0.6, RR.uniform(0.12, 0.22), RR.uniform(0.022, 0.035)
        if ACCE == "arresto_di_piallatura": cx, cy = XSTOP - 0.03 - lx / 2, Y0 + 0.09
        else: cx, cy = RR.uniform(X0 + lx / 2 + 0.1, X1 - lx / 2 - 0.1), Y0 + ly / 2 + 0.05
        z0 = ztop(cx, cy) - 0.0008; OGG.append((cx - lx / 2, cx + lx / 2, cy - ly / 2, cy + ly / 2))
        pial = RR.uniform(0.3, 0.7)
        def _tl(P, N, c, cx=cx, lx=lx, pial=pial):                       # la parte già piallata è chiara e liscia
            return mescola(c, smooth(0.5, 0.9, N[:, 2]) * smooth(cx - lx / 2 + lx * pial + 0.01, cx - lx / 2 + lx * pial - 0.01, P[:, 0]), COL["chiaro"] * 1.15, 0.6)
        def _ll(P, N, cx=cx, lx=lx, pial=pial):
            grezzo = smooth(cx - lx / 2 + lx * pial - 0.01, cx - lx / 2 + lx * pial + 0.01, P[:, 0])
            return P + N * (grezzo * 0.0009 * np.sin(P[:, 0] * 2 * math.pi / 0.012))[:, None]    # segni della sega ancora a vista
        legno_("asse_in_lavoro", scatola(cx - lx / 2, cx + lx / 2, cy - ly / 2, cy + ly / 2, z0, z0 + lz), 0, "traversa", locale=_ll, extra=_tl, smusso=0.002, spig=0.0012, vox=0.002)
        unisci("asse_in_lavoro", base)
        xp = cx - lx / 2 + lx * pial; r = UTENSILI["pialla"]("pialla_in_lavoro", np.array([xp - 0.12, cy, z0 + lz - 0.0006]), ruota_z(0.0), RR)
        unisci("pialla_in_lavoro_cassa", "asse_in_lavoro")
        trucioli("trucioli_in_lavoro", xp + 0.05, cy, int(RR.integers(3, 6)), z0 + lz, sparsi=0.02, base="asse_in_lavoro", larghi=(0.03, 0.045))
        if ACCE == "fori_per_valletto" and FORI: pass
        return "un'asse contro l'arresto, piallata per metà, con la pialla sopra e i trucioli"
    if MEST == "calzolaio_o_conciatore":
        p = posto(0.36, 0.2) or (0.0, Y0 + 0.12); cx, cy = p; z0 = ztop(cx, cy) - 0.0006
        bm = cumulo(cx, cy, z0, 0.26, 0.09, 0.075, esp=2.3, gonfio=0.15)                       # forma da scarpa di legno
        def _lf(P, N, cx=cx):
            t = (P[:, 0] - cx) / 0.13; P[:, 2] -= smooth(0.2, 1.0, t) * (P[:, 2] - z0) * 0.45    # la punta si abbassa
            P[:, 1] *= 1.0; return P
        pezzo("forma_scarpa", bm, 0.0015, 0, smusso=0.0, spigoli=0.001, locale=_lf, posa=mondo, extra=lambda P, N, c: c * 0.9)
        unisci("forma_scarpa", base)
        bmt = cumulo(cx - 0.035, cy, z0 - 0.0005, 0.2, 0.1, 0.07, esp=2.3, gonfio=0.15)          # tomaia di cuoio tirata sulla forma
        def _lt(P, N, cx=cx):
            t = (P[:, 0] - cx + 0.035) / 0.1; P[:, 2] -= smooth(0.3, 1.0, t) * (P[:, 2] - z0) * 0.45
            return P + N * (0.002 + 0.0006 * rumore(P, 40, 2, 811))[:, None]
        pezzo("tomaia", bmt, 0.0012, 0, smusso=0.0, spigoli=0.0, locale=_lt, materia="oggetto", colore=TIN["cuoio"], posa=mondo,
              extra=lambda P, N, c: mescola(c, smooth(0.0, 0.006, z0 + 0.006 - P[:, 2]) + 0.0, TIN["cuoio_scuro"], 0.5))
        unisci("tomaia", "forma_scarpa", base)
        for k in range(int(RR.integers(2, 5))):                                                  # ritagli di cuoio
            q = posto(0.12, 0.1)
            if q is None: break
            n_ = 9; A = np.sort(RR.uniform(0, 6.28, n_)); rr = RR.uniform(0.025, 0.05, n_)
            pts = np.c_[q[0] + rr * np.cos(A), q[1] + rr * np.sin(A) * 0.7]; zc = ztop(q[0], q[1]) - 0.0004
            Pg = np.array([[[q[0] + (p_[0] - q[0]) * t, q[1] + (p_[1] - q[1]) * t, zc + 0.0006] for p_ in list(pts) + [pts[0]]] for t in np.linspace(0, 1, 6)])
            pezzo(f"ritaglio_cuoio_{k + 1}", griglia(Pg), 0.0012, 0, smusso=0.0, spigoli=0.0, foglio=0.0025, materia="oggetto", colore=TIN["cuoio_scuro"] if k % 2 else TIN["cuoio"], posa=mondo)
            unisci(f"ritaglio_cuoio_{k + 1}", base)
        return "forma da scarpa con la tomaia tirata sopra e ritagli di cuoio"
    if MEST == "fabbro":
        p = posto(0.55, 0.1) or (0.0, Y0 + 0.15); cx, cy = p; z0 = ztop(cx, cy) - 0.0006
        P = fitto(np.array([[cx - 0.25, cy, z0 + 0.0025], [cx + 0.2, cy, z0 + 0.0025]]), 0.004)
        def _lb(Q, N, cx=cx):
            k = smooth(cx + 0.19, cx + 0.25, Q[:, 0]); return Q
        ferro_u("bandella", piatto(P, 0.04, 0.005, su=(0, 0, 1)), 0.0008, mondo, faccia=lambda Q: smooth(0.6, 0.95, rumore(Q, 20, 2, 821)))
        occhio = anello_toro(0.011, 0.0035, (cx + 0.205, cy, z0 + 0.0115), "y", 24, 8)
        ferro_u("occhio_bandella", occhio, 0.0007, mondo); unisci("occhio_bandella", "bandella"); unisci("bandella", base)
        for k in range(3):
            ferro_u(f"chiodo_{k + 1}", cilindro(0.0025, 0, 0.05, 8), 0.0006, lambda P, k=k: mondo(P @ ruota_y(math.pi / 2).T + np.array([cx - 0.15 + k * 0.012, cy + 0.07 + k * 0.006, z0 + 0.003])))
            unisci(f"chiodo_{k + 1}", base)
        return "una bandella da porta appena battuta con l'occhio arrotolato, chiodi"
    if MEST == "tessitore_o_sarto":
        lx, ly = min(0.9, L * 0.5), min(0.5, D * 0.75); p = posto(lx, ly) or (0.0, 0.0); cx, cy = p; z0 = ztop(cx, cy) - 0.0004
        nx, ny = int(lx / 0.01), int(ly / 0.01)
        X_, Y_ = np.meshgrid(np.linspace(cx - lx / 2, cx + lx / 2, nx), np.linspace(cy - ly / 2, cy + ly / 2, ny), indexing="ij")
        Z_ = np.array([[ztop(x, y) + 0.0006 for y in np.linspace(cy - ly / 2, cy + ly / 2, ny)] for x in np.linspace(cx - lx / 2, cx + lx / 2, nx)])
        Z_ += 0.004 * np.clip(np.sin(X_ * 23 + Y_ * 9), 0.6, 1.0) - 0.0024                             # due pieghe morbide
        Z_ = np.maximum(Z_, np.array([[ztop(x, y) + 0.0004 for y in np.linspace(cy - ly / 2, cy + ly / 2, ny)] for x in np.linspace(cx - lx / 2, cx + lx / 2, nx)]))
        colt = [TIN["tela_blu"], TIN["tela_rossa"], TIN["lino_grezzo"], TIN["lana_grezza"]][int(RR.integers(0, 4))]
        def _tt(P, N, c, cx=cx, cy=cy, colt=colt):                                                   # segno di gesso da tagliare
            c = mescola(c, np.ones(len(P)), colt, 0.85)
            return mescola(c, smooth(0.0016, 0.0006, np.abs(P[:, 1] - cy - 0.06 - 0.04 * np.sin((P[:, 0] - cx) * 6))), TIN["gesso"], 0.8)
        pezzo("stoffa", griglia(np.stack([X_, Y_, Z_], -1)), 0.0012, 0, smusso=0.0, spigoli=0.0, foglio=0.0022, materia="tessuto", posa=mondo, extra=_tt)
        unisci("stoffa", base)
        for k in range(int(RR.integers(2, 4))):                                                       # rocchetti di filo
            q = posto(0.05, 0.05)
            if q is None: break
            zc = ztop(q[0], q[1]) - 0.0005; h = RR.uniform(0.045, 0.07)
            bm = girato([(0, 0.016), (0.006, 0.016), (0.007, 0.011), (h - 0.007, 0.011), (h - 0.006, 0.016), (h, 0.016)], 20)
            for v in bm.verts: v.co.x += q[0]; v.co.y += q[1]; v.co.z += zc
            pezzo(f"rocchetto_{k + 1}", bm, 0.0012, 2, smusso=0.0, spigoli=0.0008, posa=mondo)
            bmf = girato([(0.007, 0.0145), (h - 0.007, 0.0145)], 20)
            for v in bmf.verts: v.co.x += q[0]; v.co.y += q[1]; v.co.z += zc
            cf = [TIN["tela_rossa"], TIN["lino_sbiancato"], TIN["tela_blu"], TIN["lana_chiara"]][k % 4]
            pezzo(f"filo_{k + 1}", bmf, 0.0012, 2, smusso=0.0, spigoli=0.0, materia="tessuto", posa=mondo,
                  extra=lambda P, N, c, cf=cf: mescola(c, np.ones(len(P)), cf, 0.85) * (0.9 + 0.1 * np.sin(P[:, 2] * 3000))[:, None])
            unisci(f"rocchetto_{k + 1}", base); unisci(f"filo_{k + 1}", f"rocchetto_{k + 1}")
        return "un taglio di stoffa col segno di gesso, rocchetti di filo"
    if MEST == "macellaio":
        p = posto(0.36, 0.22) or (0.0, 0.0); cx, cy = p; z0 = ztop(cx, cy) - 0.003
        bm = cumulo(cx, cy, z0, 0.32, 0.18, 0.11, esp=2.2, gonfio=0.25)
        def _lc(P, N, cx=cx, cy=cy):
            t = (P[:, 0] - cx) / 0.16; P[:, 1] = cy + (P[:, 1] - cy) * (1 - 0.45 * smooth(0.2, 1.0, t)); P[:, 2] = z0 + (P[:, 2] - z0) * (1 - 0.4 * smooth(0.2, 1.0, t))
            return P + N * (0.002 * rumore(P, 14, 2, 831))[:, None]
        def _cc(P, N, c, cx=cx):
            c = mescola(c, smooth(0.35, 0.85, N[:, 2]) * smooth(z0 + 0.05, z0 + 0.09, P[:, 2]), lin((0.9, 0.84, 0.72)), 0.75)     # la cotenna di grasso sopra
            c = mescola(c, smooth(0.0012, 0.0004, np.abs(np.sin((P[:, 1] * 60 + P[:, 2] * 25 + 2 * rumore(P, 6, 2, 835))))) * 0.6, lin((0.85, 0.75, 0.65)), 0.5)   # venature di grasso
            return mescola(c, smooth(cx - 0.14, cx - 0.155, P[:, 0]), TIN["carne_scura"], 0.6)          # taglio rosso scuro
        pezzo("cosciotto", bm, 0.0018, 0, smusso=0.0, spigoli=0.0, locale=_lc, materia="oggetto", colore=TIN["carne_cruda"], posa=mondo, extra=_cc)
        Po = fitto(np.array([[cx + 0.12, cy, z0 + 0.04], [cx + 0.22, cy + 0.01, z0 + 0.03]]), 0.004)
        pezzo("osso", tubo(Po, np.linspace(0.016, 0.019, len(Po)), 14), 0.0012, 0, smusso=0.0, spigoli=0.0, materia="oggetto", colore=lin((0.9, 0.85, 0.72)), posa=mondo)
        unisci("osso", "cosciotto"); unisci("cosciotto", base)
        return "un cosciotto col suo osso e il sangue sul ceppo"
    # casa
    p = posto(0.28, 0.28) or (0.0, 0.0); cx, cy = p; z0 = ztop(cx, cy) - 0.0005
    ciotola("ciotola", cx, cy, z0, 0.12, None); unisci("ciotola", base)
    q = posto(0.24, 0.16)
    if q:
        z1 = ztop(*q) - 0.002; pezzo("pagnotta", cumulo(q[0], q[1], z1, 0.22, 0.15, 0.08, esp=2.2, gonfio=0.2), 0.0018, 0, smusso=0.0, spigoli=0.0, materia="oggetto",
                                       colore=TIN["pane"], posa=mondo, locale=lambda P, N: P + N * (0.0015 * rumore(P, 20, 2, 841))[:, None],
                                       extra=lambda P, N, c: mescola(c, smooth(0.5, 0.95, N[:, 2]), TIN["pane"] * 0.6, 0.5))
        unisci("pagnotta", base)
    for k in range(int(RR.integers(2, 5))):
        q = posto(0.08, 0.08)
        if q is None: break
        zc = ztop(*q) - 0.004; r = RR.uniform(0.028, 0.04)
        bm = girato([(0, 1e-6), (0.002, r * 0.5), (r * 0.6, r), (r * 1.3, r * 0.6), (r * 1.7, r * 0.12), (r * 1.9, 1e-6)], 18)
        for v in bm.verts: v.co.x += q[0]; v.co.y += q[1]; v.co.z += zc
        pezzo(f"cipolla_{k + 1}", bm, 0.0012, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["cipolla"], posa=mondo,
              extra=lambda P, N, c: c * (0.85 + 0.15 * np.abs(np.sin(np.arctan2(P[:, 1] - 0, P[:, 0]) * 14)))[:, None])
        unisci(f"cipolla_{k + 1}", base)
    return "una ciotola, il pane, le cipolle"

ATTREZZI = {"falegname": ["martello", "scalpello", "pialla", "sega_a_telaio", "trivella_a_succhiello", "ascia"],
            "calzolaio_o_conciatore": ["lesina_e_ago", "coltello_da_lavoro", "martello", "forbici_a_molla"],
            "fabbro": ["martello", "tenaglie", "mazza", "scalpello"], "tessitore_o_sarto": ["forbici_a_molla", "coltello_da_lavoro", "lesina_e_ago"],
            "macellaio": ["mannaia", "coltello_da_lavoro", "coltello_da_lavoro"], "casa": ["coltello_da_lavoro", "martello", "mannaia"]}

# ---------------------------------------------------------------- costruzione per tipo
INFO = {}
if VEND:
    pass                                           # lo sportello si costruisce con il muro (sotto)
else:
    fai_piano()
    if CAV: cavalletti()
    elif CEPPI: ceppi()
    else:
        nomi_g = quattro_gambe()
        if MORSA: INFO = morsa()
    if not BASSO and not VEND and len(PIANI) == 2:                                   # traverse sotto le due assi (inchiodate)
        for k, xb in enumerate((X0 + 0.07, X1 - 0.07)):
            legno_(f"traversa_piano_{k + 1}", scatola(xb - 0.03, xb + 0.03, Y0 + 0.02, Y1 - 0.02, ZB - 0.025, ZB - 0.0003), 1, "traversa", smusso=0.003, spig=0.0015)
            unisci(f"traversa_piano_{k + 1}", "piano_*")
    if ACCE == "arresto_di_piallatura": arresto()
    if ACCE == "ripiano_sotto" and not (CAV or CEPPI): ZR = ripiano(ZL + 0.07)
    elif ACCE == "ripiano_sotto": non_si_applica("accessori", "su cavalletti o ceppi non c'è traversa per il ripiano"); ACCE = "nessuno"
    if BASSO and MEST == "calzolaio_o_conciatore":                                   # cassetta degli attrezzi a un capo
        xa, xb = X1 - 0.42, X1 - 0.04; ya, yb = Y0 + 0.02, Y1 - 0.02; zc = ZT - float(incavo((xa + xb) / 2, 0)) - 0.0008
        for nm, bm in (("cassetta_davanti", scatola(xa, xb, ya, ya + 0.014, zc, zc + 0.045)), ("cassetta_dietro", scatola(xa, xb, yb - 0.014, yb, zc, zc + 0.045)),
                       ("cassetta_capo", scatola(xb - 0.014, xb, ya, yb, zc, zc + 0.045)), ("cassetta_divisorio", scatola(xa, xa + 0.014, ya, yb, zc, zc + 0.04))):
            legno_(nm, bm, 0 if "capo" not in nm and "divisorio" not in nm else 1, "traversa", vox=0.0018, smusso=0.0015, spig=0.0012)
            unisci(nm, BASE_P())
        OGG.append((xa - 0.02, xb + 0.02, ya, yb))
        for k in range(int(RR.integers(10, 22))):                                    # chiodini di legno e di ferro nella cassetta
            q = (RR.uniform(xa + 0.03, xb - 0.03), RR.uniform(ya + 0.025, yb - 0.025)); Rm = ruota_y(math.pi / 2) @ ruota_x(RR.uniform(0, 6.28))
            ferro_u(f"chiodino_{k + 1}", cilindro(0.0018, 0, 0.022, 6), 0.0005, lambda P, Rm=Rm, q=q: mondo(P @ ruota_z(RR.uniform(0, 6.28)).T + np.array([q[0], q[1], zc + 0.0018])))
            unisci(f"chiodino_{k + 1}", BASE_P())
        q = (RR.uniform(xa + 0.08, xb - 0.08), RR.uniform(ya + 0.05, yb - 0.05))
        pezzo("panetto_di_cera", cumulo(q[0], q[1], zc - 0.0005, 0.06, 0.045, 0.025, esp=2.2), 0.0012, 0, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["cera_api"], posa=mondo)
        unisci("panetto_di_cera", BASE_P())
        difetto("cassetta", "cassetta del calzolaio a un capo del banco con chiodini e la cera", "Mendelsche Hausbuch: calzolai al banco basso")

    # --------------------------------------------------- sopra
    SOP_DESC = SOPRA
    if SOPRA == "pezzo_in_lavorazione": SOP_DESC = pezzo_in_lavorazione(INFO)
    if SOPRA in ("attrezzi_sparsi", "pezzo_in_lavorazione", "trucioli"):
        lista = list(ATTREZZI[MEST]); RR.shuffle(lista); n = int(RR.integers(2, 5)) if SOPRA == "attrezzi_sparsi" else int(RR.integers(1, 3))
        fatti = []
        for k, ch in enumerate(lista[:n]):
            if L < 1.6 and ch in ("sega_a_telaio", "mazza", "trivella_a_succhiello", "ascia"): continue
            r = utensile(ch, f"u{k + 1}_{ch}")
            if r: fatti.append(ch)
        if fatti: SOP_DESC = (SOP_DESC if SOPRA != "attrezzi_sparsi" else "attrezzi sparsi") + ": " + ", ".join(f.replace("_", " ") for f in fatti)
    if SOPRA == "trucioli" or (MEST == "falegname" and SOPRA != "vuoto"):
        nt = int(RR.integers(30, 70)) if SOPRA == "trucioli" else int(RR.integers(6, 16))
        xc = RR.uniform(X0 + 0.3, X1 - 0.3)
        trucioli("trucioli", xc, Y0 + D * 0.45, nt, lambda x, y: ztop(np.clip(x, X0 + 0.02, X1 - 0.02), np.clip(y, Y0 + 0.02, Y1 - 0.02)), sparsi=0.18 if SOPRA == "trucioli" else 0.1, base=BASE_P())
        if SOPRA == "trucioli" and MEST != "falegname": nota("sopra", "trucioli anche fuori dalla falegnameria: il banco serve a tutto")
    if FORI and R.scelta("valletto_presente"):
        xf, yf, rf = FORI[int(RR.integers(0, len(FORI)))]; valletto(xf, yf)
        difetto("valletto", "valletto piantato in un foro, la zampa schiacciata sul piano", "accessori della scheda: fori per il valletto")
    difetto("sopra", SOP_DESC.replace("_", " "), "sopra della scheda delle variabili")

# ---------------------------------------------------------------- muro, finestra, pavimento
IMPR_P = []; IMPR_M = []
def impronta_pav(nome, cx, cy, rx, ry, *parti):
    IMPR_P.append((nome, cx - rx, cx + rx, cy - ry, cy + ry)); unisci(nome, "pavimento")
    for p in parti: unisci(p, nome)
def impronta_muro(nome, cx, cz, rx, rz, *parti):
    IMPR_M.append((nome, cx - rx, cx + rx, cz - rz, cz + rz)); unisci(nome, "muro")
    for p in parti: unisci(p, nome)

MURO = POS in ("sotto_la_finestra", "contro_il_muro", "sotto_la_tettoia_esterna")
# il muro sta dietro a tutto ciò che posa a terra (i piedi divaricati e i cavalletti sporgono oltre il piano)
_ymax = max([y + r for _, x, y, r in APPOGGI_P] + [Y1] + ([D / 2 + 0.07] if CAV else []))
YW = (max(Y1 + RR.uniform(0.02, 0.06), _ymax + 0.03)) if not VEND else 0.0
XW0, XW1 = X0 - 0.55, X1 + 0.55
FIN = None                                         # apertura nel muro (x0, x1, z0, z1)
if POS == "sotto_la_finestra" and not VEND:
    wf = min(L * 0.6, RR.uniform(0.6, 0.9)); zf0 = ZT + RR.uniform(0.25, 0.4); FIN = (-wf / 2 + RR.normal(0, 0.1), 0, zf0, zf0 + RR.uniform(0.6, 0.8)); FIN = (FIN[0], FIN[0] + wf, FIN[2], FIN[3])
if VEND:
    wv = L + 0.08; FIN = (-wv / 2, wv / 2, ZT, ZT + RR.uniform(0.8, 1.0))
ZW1 = (FIN[3] + 0.45) if FIN else ZT + 1.1
if POS == "sotto_la_tettoia_esterna": ZW1 = 2.5                 # il muro sale fin sopra la trave della tettoia, che ci entra
PIETRA = POS == "sotto_la_tettoia_esterna" or VEND

# Il muro è quello vero della libreria (muro.faccia, regole E2231-R02/R03): pietre a corsi irregolari con giunti di malta
# incassati e rilievo vero, non giunti dipinti. Contro il muro intonacato l'intonaco gli sta sopra (muro_facce.intonaca),
# con le cadute che lasciano vedere il pietrame come nei muri veri di bottega. Dove entrano pioli, travi e davanzali il
# muro ha il suo rappezzo di malta a filo (la buca del piolo si richiude con la malta). Rilievo e colore stanno in un
# campo calcolato una volta (passo 6 mm) e letto dal foglio del muro, dalle impronte e dalla bottega buia.
_CM = {}
def campo_muro():
    if _CM: return _CM
    import muro as MU, muro_facce as MF
    from scipy.ndimage import gaussian_filter as _gf
    Lw, Hw = XW1 - XW0 + 0.02, ZW1 + 0.02; du = 0.006
    gm = np.random.default_rng(int(SEME_P) + 7001)
    nome_p = "pietra-arenaria-bruna" if PIETRA else str(gm.choice(["pietra-calcare-chiaro", "pietra-calcare-arenaria", "pietra-arenaria-bruna"]))
    pi = _matd(nome_p)
    PM = {"concio_h": gm.uniform(0.15, 0.26), "concio_w_su_h": gm.uniform(1.3, 2.0), "giunto_su_h": 0.113, "rilievo_su_h": 0.056, "pietra": pi}
    U, V, dep, col = MU.faccia(Lw, Hw, int(SEME_P) + 7003, PM, du=du, umido=0.3 if PIETRA else 0.0, corsi="irregolari")
    buchi = 0.0
    if not PIETRA:
        buchi = float(gm.uniform(0.1, 0.38))
        dep, col = MF.intonaca(U, V, dep, col, int(SEME_P) + 7005, _matd("tinte-contenuti_e_segni")["colori"]["intonaco"], 0.012, buchi=buchi)
    m = np.zeros(U.shape)
    for _, x0_, x1_, z0_, z1_ in IMPR_M:
        m = np.maximum(m, ((U + XW0 > x0_ - 0.025) & (U + XW0 < x1_ + 0.025) & (V > z0_ - 0.025) & (V < z1_ + 0.025)).astype(float))
    m = np.clip(_gf(m, 0.012 / du) * 1.5, 0, 1)
    dmax = float(np.percentile(dep, 99.5)); dep = np.minimum(dep, dmax); dep = dep * (1 - m) + dmax * m
    if PIETRA:
        malta = lin(np.array(pi["malta"]))[None, None, :] * (0.9 + 0.06 * MU.vrum(U.shape, 5, int(SEME_P) + 7007))[..., None]
        col = col * (1 - m[..., None]) + malta * m[..., None]
    _CM.update(du=du, rientro=dmax - dep, col=col, pietra=nome_p, buchi=buchi)
    return _CM

def campione_muro(X, Z):
    from scipy.ndimage import map_coordinates
    C = campo_muro(); q = np.stack([np.clip((np.asarray(X) - XW0) / C["du"], 0, C["col"].shape[0] - 1), np.clip(np.asarray(Z) / C["du"], 0, C["col"].shape[1] - 1)])
    col = np.stack([map_coordinates(C["col"][..., k], q, order=1) for k in range(3)], -1)
    return map_coordinates(C["rientro"], q, order=1), col

def colore_muro(P, N, c):
    X, Z = P[:, 0], P[:, 2]
    _, c = campione_muro(X, Z)
    if not PIETRA:
        lim = 0.25 + 0.06 * rumore(P * [1, 1, 0.1], 4, 3, 905)                                   # l'umido che sale: orlo ondulato netto
        c = mescola(c, smooth(lim + 0.02, lim - 0.02, Z), TIN["intonaco_scuro"], 0.35)
        c = mescola(c, smooth(0.06, 0.0, np.abs(Z - ZT + 0.02)) * smooth(L / 2 + 0.05, L / 2 - 0.05, np.abs(X)), COL["sporco"], 0.3)   # strisciata del banco
    if FIN:
        x0, x1, z0, z1 = FIN; d = np.maximum(np.maximum(x0 - X, X - x1), np.maximum(z0 - Z, Z - z1))
        c = mescola(c, smooth(0.12, 0.0, d) * smooth(z1 - 0.2, z1 + 0.25, Z), TIN["fuliggine"] if not VEND else COL["sporco"], 0.3)
    return c

def foglio_muro():
    du = campo_muro()["du"]; xs = np.arange(XW0, XW1 + 1e-6, du); zs = np.arange(0.0, ZW1 + 1e-6, du)
    X_, Z_ = np.meshgrid(xs, zs, indexing="ij"); rie, _ = campione_muro(X_.ravel(), Z_.ravel())
    bm = griglia(np.stack([X_, YW + rie.reshape(X_.shape), Z_], -1))      # le pietre sporgono fino a YW, i giunti rientrano
    if FIN:
        bm.faces.ensure_lookup_table(); x0, x1, z0, z1 = FIN
        via = [f for f in bm.faces if (lambda c: x0 < c.x < x1 and z0 < c.z < z1)(f.calc_center_median())]
        bmesh.ops.delete(bm, geom=via, context="FACES")
    for f in bm.faces:
        if f.normal[1] > 0: f.normal_flip()
    pezzo("muro", bm, 0.004, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["intonaco"] if not PIETRA else ARE[0], foglio=0.012, extra=colore_muro, posa=mondo)
    unisci("muro", "pavimento")
    C = campo_muro()
    difetto("muro", ("muro di " + C["pietra"].replace("pietra-", "").replace("-", " ") + " a corsi irregolari, giunti di malta incassati")
            if PIETRA else f"intonaco sopra il pietrame, caduto per il {int(C['buchi'] * 100)}% della soglia dove l'umido risale", "muro vero della libreria (muro.faccia)")

def colore_pav(P, N, c):
    X, Y = P[:, 0], P[:, 1]
    c = c * (0.9 + 0.12 * smooth(0.2, 0.8, rumore(P, 1.2, 2, 911)))[:, None]
    # (il pavimento è un foglio a passo di 2 cm: niente rumore sopra ~12 cicli/m, sennò si vedono onde a zig zag)
    c = mescola(c, smooth(0.0, 0.6, legno.celle(P, 0.22, 913)), TER_B[min(2, len(TER_B) - 1)], 0.25)
    dav = smooth(0.5, 0.0, np.abs(Y - (Y0 - 0.35))) * smooth(L / 2 + 0.3, L / 2 - 0.2, np.abs(X))
    c = mescola(c, dav, TER_B[0] * 0.8, 0.3)                                                             # terra battuta dove si sta in piedi
    if MEST == "falegname" and not VEND:
        c = mescola(c, smooth(0.9, 0.2, np.hypot(X / (L / 2 + 0.3), (Y - Y0 + 0.1) / 0.6)) * 0.8, TIN["truciolo"], 0.4)   # segatura: alone morbido attorno al banco
    if MEST == "fabbro": c = mescola(c, smooth(0.1, 0.6, legno.celle(P, 0.25, 917)) * smooth(1.2, 0.3, np.abs(X)), lin((0.1, 0.09, 0.08)), 0.45)                 # polvere di scaglia nera
    if ESTERNO: c = mescola(c, smooth(0.2, 0.65, legno.celle(P, 0.12, 919)) * smooth(0.5, 1.4, np.abs(Y - YW)), TIN["erba_secca"], 0.45)
    return c

YF0 = min(Y0 - 0.9, -1.0); YF1 = (YW + 0.035) if MURO else max(Y1 + 0.7, 0.8)      # il pavimento passa sotto il muro (i giunti rientrano)
if VEND: YF0 = -D - 1.0
xs_g = np.arange(XW0, XW1 + 1e-6, 0.02); ys_g = np.r_[np.arange(YF0, YF1 - 1e-6, 0.02), YF1]
X_, Y_ = np.meshgrid(xs_g, ys_g, indexing="ij"); bm = griglia(np.stack([X_, Y_, np.zeros_like(X_)], -1))
for f in bm.faces:
    if f.normal[2] < 0: f.normal_flip()
pezzo("pavimento", bm, 0.004, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TER_B[0], foglio=0.012, extra=colore_pav, posa=mondo)

for nm, x, y, r in APPOGGI_P:
    impronta_pav(f"impronta_{nm}", x, y, r + 0.03, r + 0.03, nm)

# ---- finestra sopra il banco: telaio, davanzale, anta aperta contro il muro, due ferri
def finestra():
    x0, x1, z0, z1 = FIN; t = 0.07; dp = 0.22
    for nm, bm, a_ in (("davanzale", scatola(x0 - 0.06, x1 + 0.06, YW - 0.04, YW + dp + 0.002, z0 - t, z0), 0),
                       ("architrave", scatola(x0 - 0.08, x1 + 0.08, YW - 0.01, YW + dp, z1, z1 + t + 0.02), 0),
                       ("stipite_dx", scatola(x0 - t, x0, YW - 0.01, YW + dp, z0, z1), 2), ("stipite_sx", scatola(x1, x1 + t, YW - 0.01, YW + dp, z0, z1), 2)):
        legno_(nm, bm, a_, "traversa", locale=lambda P, N: ascia(P, N, 0.001, 931), smusso=0.004, spig=0.002)
        if nm != "davanzale": unisci(nm, "muro")                 # il davanzale tocca il muro attraverso la sua impronta
    unisci("stipite_dx", "davanzale", "architrave"); unisci("stipite_sx", "davanzale", "architrave")
    impronta_muro("impronta_davanzale", (x0 + x1) / 2, z0 - t - 0.006, (x1 - x0) / 2 + 0.07, 0.014, "davanzale")     # il davanzale entra nel muro
    for k in range(2):                                                                          # inferriata
        xk = x0 + (x1 - x0) * (k + 1) / 3; P = fitto(np.array([[xk, YW + dp * 0.6, z0 - 0.02], [xk, YW + dp * 0.6, z1 + 0.02]]), 0.004)
        ferro_u(f"ferro_finestra_{k + 1}", tubo(P, 0.008, 8), 0.0009, mondo); unisci(f"ferro_finestra_{k + 1}", "davanzale", "architrave")
    wa = (x1 - x0); ha = z1 - z0 - 0.02
    if RR.random() < 0.7:                                                                       # anta aperta, girata contro il muro dentro
        xa0 = x0 - t - 0.005; bm = scatola(xa0 - wa, xa0, YW - 0.04, YW - 0.015, z0 + 0.01, z0 + 0.01 + ha)
        legno_("anta", bm, 2, "traversa", smusso=0.003, spig=0.002)
        for zz in (z0 + 0.12, z1 - 0.12):
            legno_(f"traversa_anta_{int(zz * 100)}", scatola(xa0 - wa + 0.02, xa0 - 0.02, YW - 0.065, YW - 0.04, zz - 0.04, zz + 0.04), 0, "traversa", smusso=0.002, spig=0.0015)
            unisci(f"traversa_anta_{int(zz * 100)}", "anta")
            # bandella sull'anta che gira attorno allo spigolo e finisce sul ganghero piantato nello stipite
            Pc = liscia([[xa0 - wa * 0.7, YW - 0.0665, zz], [xa0 - 0.004, YW - 0.0665, zz], [xa0 + 0.006, YW - 0.04, zz], [x0 - t + 0.01, YW - 0.009, zz]], 0.004)
            ferro_u(f"cardine_{int(zz * 100)}", piatto(Pc, 0.03, 0.003, su=(0, 0, 1)), 0.0007, mondo)
            unisci(f"cardine_{int(zz * 100)}", f"traversa_anta_{int(zz * 100)}", "stipite_dx")
        unisci("anta", "traversa_anta_*")
        difetto("finestra", "finestra sopra il banco con l'anta aperta contro il muro e due ferri", "posizione della scheda: sotto la finestra")
    else: difetto("finestra", "finestra sopra il banco, l'anta tolta, due ferri", "posizione della scheda: sotto la finestra")

if POS == "sotto_la_finestra" and not VEND: finestra()

# ---- appeso al muro: pioli, grembiule di cuoio, squadra
if MURO and not VEND:
    xp = [X0 + RR.uniform(0.1, 0.4), X1 - RR.uniform(0.1, 0.5)]
    if FIN: xp = [p for p in xp if not (FIN[0] - 0.15 < p < FIN[1] + 0.15)] or [XW0 + 0.25]
    zp = ZT + RR.uniform(0.45, 0.7)
    for k, x in enumerate(xp):
        P = fitto(np.array([[x, YW + 0.02, zp], [x, YW - 0.09, zp + 0.015]]), 0.004)
        legno_(f"piolo_{k + 1}", tubo(P, 0.013, 10), 1, "tenone", vox=0.0014, smusso=0.0, spig=0.001)
        impronta_muro(f"impronta_piolo_{k + 1}", x, zp, 0.04, 0.04, f"piolo_{k + 1}")
        if k == 0 and MEST in ("calzolaio_o_conciatore", "fabbro", "macellaio"):        # grembiule di cuoio appeso
            yy = YW - 0.03; hw = RR.uniform(0.6, 0.8); ww = 0.42
            nx, nz = 22, 30; Xg = np.linspace(-ww / 2, ww / 2, nx); Zg = np.linspace(zp - 0.03, zp - 0.03 - hw, nz)
            Pg = np.zeros((nx, nz, 3))
            for i, xx in enumerate(Xg):
                for j, zz in enumerate(Zg):
                    tt = j / (nz - 1); fold = 0.018 * math.sin(xx * 28 + 1.3) * tt
                    Pg[i, j] = [x + xx * (0.55 + 0.45 * tt), yy - 0.01 - fold - 0.012 * tt, zz]
            pezzo("grembiule", griglia(Pg), 0.002, 0, smusso=0.0, spigoli=0.0, foglio=0.003, materia="oggetto", colore=TIN["cuoio"], posa=mondo,
                  extra=lambda P, N, c: mescola(mescola(c, smooth(zp - 0.35, zp - 0.75, P[:, 2]), TIN["cuoio_scuro"], 0.55),      # scuro e unto in basso dove si lavora
                                                smooth(0.08, 0.0, np.abs(P[:, 0] - x)) * smooth(zp - 0.1, zp - 0.4, P[:, 2]), TIN["cuoio"] * 1.25, 0.3))
            Pc = np.array([[x + 0.035 * math.cos(t_), YW - 0.06, zp + 0.025 - 0.035 + 0.035 * math.sin(t_)] for t_ in np.linspace(math.pi, 0, 20)])      # il laccio passa sopra il piolo
            Pc = np.r_[[[x - 0.1, yy - 0.01, zp - 0.03]], Pc, [[x + 0.1, yy - 0.01, zp - 0.03]]]
            pezzo("laccio_grembiule", tubo(liscia(Pc, 0.004), 0.004, 8), 0.0012, 0, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["cuoio_scuro"], posa=mondo)
            unisci("laccio_grembiule", f"piolo_{k + 1}"); unisci("grembiule", "laccio_grembiule")
        elif k == 1 and MEST != "falegname" or (k == 1 and RR.random() < 0.5):                     # rotolo di corda appeso
            gc = np.random.default_rng(SEME_P + 971); rc = RR.uniform(0.09, 0.13); giri = int(RR.integers(5, 9)); pts = []
            for i in range(giri * 40):
                t_ = i / 40 * 2 * math.pi; j = i // 40
                pts.append([x + (rc + 0.004 * math.sin(j * 2.1)) * math.sin(t_) + 0.006 * (j - giri / 2), YW - 0.05 - 0.007 * (j % 3), zp + 0.012 - rc + rc * math.cos(t_) - 0.004 * j * 0])
            pezzo("corda", tubo(np.array(pts), 0.0065, 8), 0.0016, 0, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["corda"], posa=mondo,
                  extra=lambda P, N, c: c * (0.82 + 0.18 * np.abs(np.sin((P[:, 0] + P[:, 2]) * 700)))[:, None])
            unisci("corda", f"piolo_{k + 1}")
        elif k == 1 or MEST in ("falegname",):                                                  # squadra di legno appesa per il foro
            a0 = np.array([x - 0.02, YW - 0.035, zp + 0.01]); s1, s2, w = RR.uniform(0.3, 0.45), RR.uniform(0.22, 0.32), 0.04
            bm1 = scatola(0, w, 0, 0.018, -s1, 0); bm2 = scatola(0, s2, 0, 0.018, -s1, -s1 + w)
            for bm_, nm_ in ((bm1, "squadra_braccio"), (bm2, "squadra_piede")):
                legno_(nm_ + f"_{k + 1}", bm_, 2 if nm_ == "squadra_braccio" else 0, "traversa", vox=0.0016, smusso=0.0015, spig=0.0012, posa=lambda P, a0=a0: mondo(P + a0 - np.array([0.0, 0.009, 0])))
            unisci(f"squadra_piede_{k + 1}", f"squadra_braccio_{k + 1}"); unisci(f"squadra_braccio_{k + 1}", f"piolo_{k + 1}")

# ---- tettoia: palo con la saetta e la trave che va al muro
if ESTERNO and not VEND:
    xp_, yp_ = X0 - 0.4, Y0 - 0.45; hp = 2.25
    legno_("palo", girato([(0.0, 0.085), (0.15, 0.08), (hp, 0.075)], 14), 2, "gamba", locale=lambda P, N: ascia(P, N, 0.002, 951), smusso=0.0, spig=0.0, vox=0.005, posa=lambda P: mondo(P + np.array([xp_, yp_, 0])))
    impronta_pav("impronta_palo", xp_, yp_, 0.12, 0.12, "palo")
    legno_("trave", scatola(xp_ - 0.06, xp_ + 0.06, yp_ - 0.08, YW + 0.02, hp - 0.12, hp + 0.02), 1, "traversa", locale=lambda P, N: ascia(P, N, 0.002, 953), smusso=0.006, spig=0.003, vox=0.005)
    unisci("trave", "palo"); impronta_muro("impronta_trave", xp_, hp - 0.05, 0.085, 0.095, "trave")
    for k in range(int(RR.integers(4, 9))):                                                  # pietre affioranti nella terra
        q = (RR.uniform(XW0 + 0.2, XW1 - 0.2), RR.uniform(YF0 + 0.2, YW - 0.2))
        if abs(q[0]) < L / 2 + 0.2 and abs(q[1]) < D / 2 + 0.2: continue
        r = RR.uniform(0.04, 0.1); bm = cumulo(q[0], q[1], -0.01, r * 2, r * 1.5, r * 0.6, esp=2.0)
        pezzo(f"sasso_{k + 1}", bm, 0.003, 2, smusso=0.0, spigoli=0.002, materia="oggetto", colore=PIE[k % len(PIE)], posa=mondo,
              locale=lambda P, N: P + N * (0.006 * rumore(P, 12, 2, 955 + k))[:, None])
        impronta_pav(f"impronta_sasso_{k + 1}", q[0], q[1], r * 1.1, r * 0.85, f"sasso_{k + 1}")
    difetto("tettoia", "sotto la tettoia: palo con la trave al muro di pietra, terra con l'erba secca e i sassi", "posizione della scheda")

# ---- trucioli e ritagli a terra
if MEST == "falegname" and not VEND:
    cx, cy = RR.uniform(-L * 0.3, L * 0.3), Y0 - 0.3
    impronta_pav("impronta_trucioli", cx, cy, 0.35, 0.22)
    trucioli("trucioli_a_terra", cx, cy, int(RR.integers(15, 35)), 0.0008, sparsi=0.12, base="impronta_trucioli")

# ---------------------------------------------------------------- sportello di vendita ribaltabile (con il muro di bottega)
if VEND:
    x0, x1, z0, z1 = FIN; t = 0.1                  # (il muro di bottega è già fatto sopra: due fogli coincidenti si oscurano a vicenda)
    for nm, bm, a_ in (("davanzale", scatola(x0 - 0.08, x1 + 0.08, YW, YW + 0.3, z0 - 0.09, z0 - 0.002), 0),
                       ("architrave", scatola(x0 - 0.12, x1 + 0.12, YW - 0.035, YW + 0.3, z1, z1 + 0.14), 0),
                       ("stipite_dx", scatola(x0 - t, x0, YW - 0.035, YW + 0.3, z0 - 0.09, z1), 2), ("stipite_sx", scatola(x1, x1 + t, YW - 0.035, YW + 0.3, z0 - 0.09, z1), 2)):
        legno_(nm, bm, a_, "traversa", locale=lambda P, N: ascia(P, N, 0.0012, 961), smusso=0.005, spig=0.0025)
        unisci(nm, "muro")
    unisci("stipite_dx", "architrave"); unisci("stipite_sx", "architrave")
    # interno buio della bottega dietro l'apertura (scatola chiusa)
    # bottega buia dietro l'apertura: una scatola sola (cinque lastre fuse) che entra negli stipiti; da fuori è il muro
    # della casa (stessa pietra), da dentro è buia
    def _buia(P, N, c):
        cen = np.array([(xa_ + xb_) / 2, (YW + yb_) / 2, z1 * 0.5])
        fuori = smooth(-0.1, 0.3, np.sum(N * (P - cen), 1) / (np.linalg.norm(P - cen, axis=1) + 1e-9))
        Q = P.copy(); lato = np.abs(N[:, 0]) > 0.7; Q[lato, 0] = P[lato, 1]                   # sui fianchi la trama corre lungo Y
        sopra = N[:, 2] > 0.7; Q[sopra, 2] = P[sopra, 1] - YW                            # sul colmo del muro la trama corre lungo Y (niente righe stirate)
        cm = colore_muro(Q, N, np.tile(ARE[0], (len(P), 1)))
        cd = c * (0.7 + 0.3 * smooth(0.3, 0.8, rumore(P, 3, 2, 963)))[:, None]
        return cd * (1 - fuori[:, None]) + cm * fuori[:, None]
    yb_ = YW + 1.6; e = 0.03; xa_, xb_ = x0 - t * 0.6, x1 + t * 0.6
    lastre = [scatola(xa_ - e, xb_ + e, yb_, yb_ + e, -e, z1 + 0.25), scatola(xa_ - e, xb_ + e, YW + 0.05, yb_ + e, z1 + 0.2, z1 + 0.2 + e),
              scatola(xa_ - e, xa_, YW + 0.05, yb_, -e, z1 + 0.25), scatola(xb_, xb_ + e, YW + 0.05, yb_, -e, z1 + 0.25),
              scatola(xa_ - e, xb_ + e, YW + 0.05, yb_, z0 - 0.75, z0 - 0.75 + e)]
    pezzo("bottega_buia", unisci_bm(lastre), 0.006, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=lin((0.07, 0.055, 0.04)), posa=mondo,
          extra=lambda P, N, c: _buia(P, N, c))
    unisci("bottega_buia", "stipite_*")
    # lo sportello: tre assi lungo Y con due traverse sotto, cardini a bandella sul davanzale
    na = 3; xs = np.linspace(x0 + 0.004, x1 - 0.004, na + 1); zs = z0 - 0.002; Dv = D
    for k in range(na):
        legno_(f"asse_sportello_{k + 1}", scatola(xs[k] + 0.0015, xs[k + 1] - 0.0015, YW - Dv, YW - 0.004, zs - 0.035, zs), 1, "piano",
               extra=colori_piano, smusso=0.003, spig=0.002)
        if k: unisci(f"asse_sportello_{k + 1}", f"asse_sportello_{k}")
    PIANI.append("asse_sportello_1")
    for j, yy in enumerate((YW - 0.12, YW - Dv + 0.1)):
        legno_(f"traversa_sportello_{j + 1}", scatola(x0 + 0.03, x1 - 0.03, yy - 0.035, yy + 0.035, zs - 0.035 - 0.028, zs - 0.0345), 0, "traversa", smusso=0.003, spig=0.0015)
        unisci(f"traversa_sportello_{j + 1}", "asse_sportello_*")
    for j, xx in enumerate((x0 + 0.15, x1 - 0.15)):                                                  # cardini: bandella sotto, gancio nel davanzale
        P = fitto(np.array([[xx, YW - 0.35, zs - 0.0365], [xx, YW + 0.02, zs - 0.0365]]), 0.004)
        ferro_u(f"bandella_{j + 1}", piatto(P, 0.035, 0.003, su=(0, 0, 1)), 0.0007, mondo)
        unisci(f"bandella_{j + 1}", "asse_sportello_*")
        ferro_u(f"cardine_{j + 1}", anello_toro(0.012, 0.005, (xx, YW + 0.01, zs - 0.03), "x", 18, 8), 0.0007, mondo); unisci(f"cardine_{j + 1}", f"bandella_{j + 1}", "davanzale")
    for j, xx in enumerate((x0 + 0.06, x1 - 0.06)):                                                  # zampe pieghevoli sotto il bordo davanti
        yz = YW - Dv + 0.06
        legno_(f"zampa_sportello_{j + 1}", scatola(xx - 0.025, xx + 0.025, yz - 0.025, yz + 0.025, 0.0, zs - 0.063), 2, "gamba", locale=lambda P, N: ascia(P, N, 0.001, 965 + j), smusso=0.004, spig=0.002)
        unisci(f"zampa_sportello_{j + 1}", "traversa_sportello_2"); APPOGGI_P.append((f"zampa_sportello_{j + 1}", xx, yz, 0.03))
        impronta_pav(f"impronta_zampa_{j + 1}", xx, yz, 0.06, 0.06, f"zampa_sportello_{j + 1}")
    # l'anta alta alzata a tettoia sul puntello
    ang = math.radians(RR.uniform(55, 75)); ha = z1 - z0; hz = z1 + 0.005
    def _rot_anta(P, ang=ang, hz=hz):
        Q = P.copy(); y_, z_ = Q[:, 1] - YW, Q[:, 2] - hz
        Q[:, 1] = YW + y_ * math.cos(ang) - z_ * math.sin(ang) * -1; Q[:, 2] = hz + y_ * math.sin(ang) * -1 + z_ * math.cos(ang)
        return mondo(Q)
    for k in range(na):
        bm = scatola(xs[k] + 0.0015, xs[k + 1] - 0.0015, YW - 0.035, YW, hz - ha, hz)
        legno_(f"asse_tettoia_{k + 1}", bm, 2, "traversa", smusso=0.003, spig=0.002, posa=_rot_anta)
        if k: unisci(f"asse_tettoia_{k + 1}", f"asse_tettoia_{k}")
    unisci("asse_tettoia_1", "architrave")
    for j in range(2):
        zz = hz - 0.1 - j * (ha - 0.2)
        legno_(f"traversa_tettoia_{j + 1}", scatola(x0 + 0.03, x1 - 0.03, YW - 0.063, YW - 0.034, zz - 0.035, zz + 0.035), 0, "traversa", smusso=0.003, spig=0.0015, posa=_rot_anta)
        unisci(f"traversa_tettoia_{j + 1}", "asse_tettoia_*")
    yl_, zl_ = -0.0485, -(ha - 0.1)                                           # centro della traversa bassa dell'anta, prima di girarla
    ye = YW + yl_ * math.cos(ang) + zl_ * math.sin(ang); ze = hz - yl_ * math.sin(ang) + zl_ * math.cos(ang)
    p0 = np.array([x1 - 0.12, YW - Dv + 0.04, zs + 0.006]); p1 = np.array([x1 - 0.12, ye, ze]); p1 = p1 + (p1 - p0) / np.linalg.norm(p1 - p0) * 0.01
    Pp = fitto(np.array([p0, p1]), 0.004)
    legno_("puntello", tubo(Pp, 0.016, 10), 2, "gamba", smusso=0.0, spig=0.0012, vox=0.0016)
    unisci("puntello", "asse_sportello_*", "traversa_tettoia_2")
    difetto("sportello", f"sportello di bottega ribaltato sulla strada, l'anta alta alzata a {math.degrees(ang):.0f}° sul puntello, bottega buia dietro", "tipo della scheda: banco di vendita ribaltabile")
    # merce del mestiere sullo sportello
    X0, X1, Y0, Y1 = x0, x1, YW - Dv, YW; ZT = zs
    SOP_DESC = SOPRA
    if SOPRA == "pezzo_in_lavorazione": SOP_DESC = pezzo_in_lavorazione()
    if SOPRA in ("attrezzi_sparsi", "trucioli"):
        lista = list(ATTREZZI[MEST]); RR.shuffle(lista); fatti = []
        for k, ch in enumerate(lista[:int(RR.integers(2, 4))]):
            if ch in ("sega_a_telaio", "mazza", "trivella_a_succhiello", "ascia"): continue
            r = utensile(ch, f"u{k + 1}_{ch}")
            if r: fatti.append(ch)
        SOP_DESC = "merce e attrezzi: " + ", ".join(f.replace("_", " ") for f in fatti) if fatti else SOPRA
    if SOPRA == "trucioli": trucioli("trucioli", 0.0, (Y0 + Y1) / 2, int(RR.integers(15, 30)), lambda x, y: ZT, sparsi=0.12, base="asse_sportello_*")
    difetto("sopra", SOP_DESC.replace("_", " "), "sopra della scheda delle variabili")
    for nm, x, y, r in APPOGGI_P[:0]: pass

if ESTERNO: difetto("legno", "legno ingrigito dal tempo all'aperto, piedi infangati", "posizione della scheda: sotto la tettoia esterna")
if PIEDI_S and not VEND: difetto("gambe", "piedi scuriti dallo sporco e sbrecciati sugli spigoli", R.dati["segni"]["piedi_sporchi"]["motivo"])

# il muro si fa qui, quando tutte le impronte sul muro sono note (il rappezzo di malta le segue)
if MURO: foglio_muro()
# impronte sul muro e sul pavimento (fogli fitti che toccano le parti)
for nome, x0_, x1_, y0_, y1_ in IMPR_P:
    xs_ = np.arange(x0_, x1_ + 1e-6, 0.0034); ys_ = np.arange(y0_, min(y1_, (YW if MURO else 9.0) - 0.001) + 1e-6, 0.0034)
    X_, Y_ = np.meshgrid(xs_, ys_, indexing="ij"); bm = griglia(np.stack([X_, Y_, np.full_like(X_, 0.0008)], -1))
    for f in bm.faces:
        if f.normal[2] < 0: f.normal_flip()
    pezzo(nome, bm, 0.004, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TER_B[0], foglio=0.0006, extra=colore_pav, posa=mondo)
for nome, x0_, x1_, z0_, z1_ in IMPR_M:
    xs_ = np.arange(x0_, x1_ + 1e-6, 0.0034); zs_ = np.arange(max(0.0, z0_), z1_ + 1e-6, 0.0034)
    X_, Z_ = np.meshgrid(xs_, zs_, indexing="ij"); bm = griglia(np.stack([X_, np.full_like(X_, YW - 0.0008), Z_], -1))
    for f in bm.faces:
        if f.normal[1] > 0: f.normal_flip()
    pezzo(nome, bm, 0.004, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["intonaco"] if not PIETRA else ARE[0], foglio=0.0006, extra=colore_muro, posa=mondo)

difetto("posizione", {"sotto_la_finestra": "sotto la finestra della bottega" if not VEND else "sulla strada, davanti alla bottega",
                      "contro_il_muro": "contro il muro intonacato, attrezzi appesi ai pioli", "al_centro_della_bottega": "in mezzo alla bottega, terra battuta tutt'attorno",
                      "sotto_la_tettoia_esterna": "all'aperto sotto la tettoia"}[POS], "posizione della scheda delle variabili")
M.update({"legno": LEGNO, "piano": PIANO, "gambe": GAM, "accessori": ACCE, "traverse": TRAV})
