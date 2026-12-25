# Forma della macrocategoria ATTREZZO DI BOTTEGA (O1222 attrezzo): l'attrezzo (costruito a parti in utensili.py:
# ferro forgiato + legno) messo dove la bottega lo tiene, con i fratelli della stessa bottega accanto.
# Variabili dalla scheda (ricerca-reale/schede-variabili/attrezzo_bottega.json, mappata in regole/attrezzo_bottega.json):
# attrezzo, mestiere, posizione (rastrelliera al muro, sul banco, in cassetta, accanto alla forgia, a terra), addosso
# (trucioli o segatura, scaglie e fuliggine, pezzo in lavorazione), metallo (filo d'acciaio saldato sul taglio),
# decoro (marchio del fabbro a punzone, ferro inciso), forma dell'incudine e suo ceppo, supporto della mola.
# Riferimenti dal vero: attrezzi del carpentiere della Mary Rose (1545), ferri di Coppergate a York (Ottaway 1989),
# Mendelsche Hausbuch (Norimberga 1425-1600: rastrelliere al muro sopra il banco, cassette con la maniglia, forge in
# muratura col piano all'altezza dei fianchi). Serie della bottega: stesso legno dei manici, salvo un pezzo comprato.
# Asse Z in alto, davanti = -Y; lati del modello: destra = -X, sinistra = +X.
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
TER_B = [lin(t) for t in _matd("terra-battuta-bruna")["tinte"]]; PIE = [lin(t) for t in _matd("pietra-calcare-chiaro")["tinte"]]
ARE = [lin(t) for t in _matd("pietra-arenaria-bruna")["tinte"]]
OFF = np.zeros(3)
def mondo(P): return P + OFF
exec(open(os.path.join(_DF, "utensili.py"), encoding="utf-8").read())
exec(open(os.path.join(_DF, "attrezzi_scena.py"), encoding="utf-8").read())

ATT = R.scheda("attrezzo") or "martello"; MEST = R.scheda("mestiere") or "falegname"; POS = R.scheda("posizione") or "sul_banco"
ADD = R.scheda("addosso") or "niente"; MET = R.scheda("metallo") or "ferro"; DEC = R.scheda("decoro") or "nessuno"
INC_F = R.scheda("incudine_forma") or "a_blocco"; CEP = R.scheda("ceppo") or "tronco"; MOLA_S = R.scheda("mola_supporto") or "telaio_con_manovella"
_var = R.registro.get("variabili", {})
def non_si_applica(g, perche):
    if g in _var: _var[g]["stato"] = f"non si applica: {perche}"
def nota(g, testo):
    if g in _var: _var[g]["nota"] = testo
RR = R.caso("attrezzo"); LUS = float(R.lusso if R.lusso is not None else 0.2)
A_TERRA = ATT in ("incudine", "mola_a_pedale_o_manovella")
if POS == "in_cassetta" and ATT in ("sega_a_telaio", "trivella_a_succhiello"):
    non_si_applica("posizione", "la sega a telaio e la trivella con la gruccia non entrano nella cassetta: sul banco"); POS = "sul_banco"

# ---------------------------------------------------------------- coerenze
if A_TERRA and POS not in ("accanto_alla_forgia", "a_terra"):
    non_si_applica("posizione", "incudine e mola stanno a terra (l'incudine sempre sul suo ceppo)"); POS = "accanto_alla_forgia" if ATT == "incudine" else "a_terra"
if ATT != "incudine":
    non_si_applica("incudine_forma", "l'attrezzo non è un'incudine"); non_si_applica("ceppo", "l'attrezzo non è un'incudine")
if ATT != "mola_a_pedale_o_manovella": non_si_applica("mola_supporto", "l'attrezzo non è una mola")
FERRO_ATT = ("incudine", "tenaglie", "mazza")
if ATT in FERRO_ATT and MEST not in ("fabbro",): nota("mestiere", f"{ATT.replace('_', ' ')} da fabbro anche in una bottega di {MEST.replace('_', ' ')}")
if ADD == "scaglie_di_ferro_e_fuliggine" and POS != "accanto_alla_forgia" and MEST != "fabbro":
    nota("addosso", "scaglie e fuliggine portate dalla forgia")
if ADD == "trucioli_o_segatura" and (MEST == "fabbro" or POS == "accanto_alla_forgia"):
    non_si_applica("addosso", "in fucina non si fanno trucioli: attorno all'attrezzo cadono scaglie di ferro"); ADD = "scaglie_di_ferro_e_fuliggine"
if ATT == "mola_a_pedale_o_manovella" and ADD == "pezzo_in_lavorazione": nota("addosso", "una lama appoggiata sul telaio, da affilare")
FORGIA = POS == "accanto_alla_forgia"

# segni e serie della bottega
RUG = R.segno("ruggine"); CONS = R.segno("manico_consumato"); ROTTO = R.segno("manico_rotto_legato")
U_RUGG = (RUG or 0.0) * (1.3 if POS == "a_terra" else 1.0); U_ACCIAIO = MET == "ferro_con_filo_d_acciaio"
U_FULIG = 0.8 if (ADD == "scaglie_di_ferro_e_fuliggine" or FORGIA) else 0.0
_legni = [COL["base"] * 0.95, lin((0.56, 0.42, 0.27)), lin((0.42, 0.28, 0.17)), lin((0.62, 0.5, 0.34))]
U_MANICO = _legni[int(RR.integers(0, len(_legni)))]                    # un solo legno per i manici della bottega
M = {"attrezzo": ATT, "mestiere": MEST}
difetto("attrezzo", f"{ATT.replace('_', ' ')} da {MEST.replace('_', ' ')}, {POS.replace('_', ' ')}", "attrezzo, mestiere e posizione dalla scheda delle variabili")
if RUG: difetto("ferro", "ruggine fine dove la scaglia si è staccata", R.dati["segni"]["ruggine"]["motivo"])
if U_ACCIAIO: difetto("ferro", "filo d'acciaio saldato sul taglio: più chiaro, con la linea di bollitura", "metallo della scheda")
if U_FULIG: difetto("ferro", "annerito dalla fuliggine della forgia", "addosso o posizione della scheda")

def scatola(x0, x1, y0, y1, z0, z1): return prisma([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1)
def legno_(nome, bm, asse, locale=None, extra=None, vox=0.0028, smusso=0.004, spig=0.002, posa=None):
    pezzo(nome, bm, vox, asse, smusso=smusso, spigoli=spig, locale=locale, extra=extra, posa=posa or mondo)
def ascia_l(P, N, amp=0.0012, seme=51):
    return P + N * (amp * np.tanh(2.5 * rumore(P * [0.3, 0.3, 1.0], 10, 2, seme)))[:, None]

DIMS = {"martello": (0.36, 0.13), "mazza": (0.8, 0.16), "ascia": (0.62, 0.2), "ascia_da_squadro": (0.72, 0.28), "tenaglie": (0.45, 0.1),
        "pialla": (0.3, 0.08), "sega_a_telaio": (0.75, 0.42), "scalpello": (0.3, 0.05), "trivella_a_succhiello": (0.6, 0.38),
        "coltello_da_lavoro": (0.3, 0.05), "mannaia": (0.45, 0.14), "lesina_e_ago": (0.16, 0.04), "forbici_a_molla": (0.24, 0.07)}
APPENDIBILI = ("martello", "mazza", "ascia", "ascia_da_squadro", "tenaglie", "scalpello", "coltello_da_lavoro", "mannaia", "lesina_e_ago", "forbici_a_molla")
FRATELLI_DI = {"falegname": ["martello", "scalpello", "pialla", "sega_a_telaio", "trivella_a_succhiello", "ascia"],
               "fabbro": ["martello", "tenaglie", "mazza", "scalpello"], "casa": ["coltello_da_lavoro", "martello", "ascia"],
               "conciatore_o_calzolaio": ["lesina_e_ago", "coltello_da_lavoro", "martello", "forbici_a_molla"],
               "muratore": ["martello", "scalpello", "mazza"]}

def metti(chiave, nome, centro, Rm, base=None, g=None, appeso=False):
    """Costruisce un utensile e lo posa dal suo ingombro vero: lo si fa coricato nel suo sistema, se ne misura la scatola
    (le parti sono già maglie), poi si rifà la posa di ogni parte. Coricato: il centro dell'impronta va su «centro» e
    la faccia di sotto sulla quota di «centro». Appeso: la cima del ferro va a «centro», la faccia di dietro contro il
    piano del muro (x → +Z, y → +X, z → -Y)."""
    n0 = len(legno.LAVORI)
    r = UTENSILI[chiave](nome, np.zeros(3), np.eye(3), g or np.random.default_rng(SEME_P + 40 + len(nome)))
    nuovi = legno.LAVORI[n0:]
    V = np.concatenate([np.array([v.co for v in L_["o"].data.vertices]) for L_ in nuovi if len(L_["o"].data.vertices)])
    lo, hi = V.min(0), V.max(0); centro = np.asarray(centro, float)
    if appeso:
        Ra = np.array([[0.0, 1.0, 0.0], [0.0, 0.0, -1.0], [1.0, 0.0, 0.0]]); anc = np.array([hi[0], (lo[1] + hi[1]) / 2, lo[2]])
        T = lambda P, Ra=Ra, anc=anc, c=centro: mondo((P - anc) @ Ra.T + c)
    else:
        anc = np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2] + 0.0008]); Rm = np.asarray(Rm, float)   # affonda 0,8 mm: i ferri sottili toccano davvero
        T = lambda P, Rm=Rm, anc=anc, c=centro: mondo((P - anc) @ Rm.T + c)
    for L_ in nuovi: L_["posa"] = T
    r["ingombro"] = (hi - lo).tolist()
    if base:
        # tocca terra solo ciò che sta davvero in basso (un martello coricato poggia sulla testa, il manico resta sollevato)
        bassi = []
        for L_ in nuovi:
            vv = np.array([v.co for v in L_["o"].data.vertices]) if len(L_["o"].data.vertices) else None
            if vv is None: continue
            zz = (vv - anc) @ (Ra if appeso else Rm).T
            if zz[:, 2].min() < 0.0025: bassi.append(L_["nome"] if "nome" in L_ else L_["o"].name)
        for b in r["base"]:
            if b in bassi or not bassi: unisci(b, base)
    return r

# ---------------------------------------------------------------- marchio e incisioni (dopo la superficie, sulle parti di ferro)
def segna_ferro(nomi):
    """Marchio del fabbro (tondo con la croce impresso a punzone) o righe incise sulla faccia in vista della testa."""
    for n in nomi:
        o = bpy.data.objects.get(n)
        if o is None or not o.data.color_attributes: continue
        P = np.array([v.co for v in o.data.vertices]); at = o.data.color_attributes[0]
        c = np.zeros(len(at.data) * 4); at.data.foreach_get("color", c); c = c.reshape(-1, 4)
        top = P[:, 2] > P[:, 2].max() - 0.0025; cen = P[top].mean(0)
        d = np.hypot(P[:, 0] - cen[0], P[:, 1] - cen[1])
        if DEC == "marchio_del_fabbro":
            m = np.clip(smooth(0.0065, 0.005, d) * smooth(0.0035, 0.0045, d) + smooth(0.0011, 0.0004, np.minimum(np.abs(P[:, 0] - cen[0]), np.abs(P[:, 1] - cen[1]))) * smooth(0.004, 0.0025, d), 0, 1) * top
            c[:, :3] = c[:, :3] * (1 - 0.8 * m[:, None]) + 0.02 * m[:, None]
            for i, v in enumerate(o.data.vertices):
                if m[i] > 0.3: v.co.z -= 0.0004 * m[i]
        else:
            ang = np.arctan2(P[:, 1] - cen[1], P[:, 0] - cen[0]); rr = d
            m = top * smooth(0.02, 0.016, rr) * (smooth(0.0008, 0.0002, np.abs(np.sin(ang * 3 + rr * 300)) * rr) )
            c[:, :3] = c[:, :3] * (1 - 0.7 * m[:, None]) + 0.03 * m[:, None]
        at.data.foreach_set("color", c.ravel())
    return

# ---------------------------------------------------------------- appoggi per posizione
YW = None; ZB_ = 0.0                                 # piano dove posa l'attrezzo (z), muro
APP = "pavimento"                                    # parte su cui posa l'attrezzo principale
XS0, XS1, YS0, YS1 = -0.6, 0.6, -0.5, 0.3           # rettangolo utile dell'appoggio
FL = (-1.3, 1.3, -1.1, 0.6)                          # pavimento
CHI = []                                             # parti dell'ambiente
def ztop(x, y): return ZB_

def banco_corto():
    """Un tratto di banco da lavoro: piano spesso con i tenoni delle gambe a vista, quattro gambe divaricate, traverse."""
    global ZB_, XS0, XS1, YS0, YS1
    ZT = R.misura("alto_banco"); L, D, S = RR.uniform(1.1, 1.5), RR.uniform(0.5, 0.65), RR.uniform(0.08, 0.11)
    tg = [(RR.uniform(-L / 2 + 0.1, L / 2 - 0.1), RR.uniform(-D / 2 + 0.03, D / 2 - 0.05), RR.uniform(0.02, 0.08), RR.normal(0, 0.6)) for _ in range(int(RR.integers(6, 16)))]
    den = [(RR.uniform(-L / 2 + 0.1, L / 2 - 0.1), RR.uniform(-D / 2 + 0.03, D / 2 - 0.05), RR.uniform(0.004, 0.009)) for _ in range(int(RR.integers(4, 12)))]
    def _lp(P, N):
        su = smooth(ZT - 0.012, ZT - 0.002, P[:, 2]) * smooth(0.3, 0.8, N[:, 2])
        P[:, 2] -= 0.0025 * np.exp(-(P[:, 0] / (L * 0.32)) ** 2) * np.exp(-((P[:, 1] + D * 0.12) / (D * 0.33)) ** 2) * smooth(ZT - S, ZT, P[:, 2])
        P[:, 2] += su * 0.00025 * np.sin(P[:, 0] * 2 * math.pi / 0.034 + 2.5 * rumore(P, 5, 2, 61))
        for (x, y, r) in den: P[:, 2] -= su * 0.0009 * np.clip(1 - (np.hypot(P[:, 0] - x, P[:, 1] - y) / r) ** 2, 0, 1)
        k = smooth(-D / 2 + 0.02, -D / 2, P[:, 1]) * smooth(ZT - 0.025, ZT, P[:, 2]); P[:, 2] -= k * 0.004
        return P
    def _tp(P, N, c):
        su = smooth(0.5, 0.9, N[:, 2]) * smooth(ZT - 0.02, ZT - 0.004, P[:, 2])
        for (x, y, l, a) in tg:
            ux, uy = math.cos(a), math.sin(a); dx, dy = P[:, 0] - x, P[:, 1] - y; t = np.clip(dx * ux + dy * uy, 0, l); d = np.hypot(dx - t * ux, dy - t * uy)
            c = mescola(c, su * smooth(0.0011, 0.0004, d), COL["sporco"] * 0.55, 0.85)
        if MEST == "fabbro" or FORGIA:
            for k in range(4):
                x, y = math.sin(k * 7.1) * L * 0.35, math.cos(k * 3.3) * D * 0.3; d = np.hypot(P[:, 0] - x, P[:, 1] - y)
                c = mescola(c, su * smooth(0.03, 0.01, d), lin((0.05, 0.035, 0.025)), 0.8)
        return c
    legno_("banco_piano", scatola(-L / 2, L / 2, -D / 2, D / 2, ZT - S, ZT), 0, locale=_lp, extra=_tp, vox=0.003, smusso=0.005, spig=0.0028)
    G = 0.085; spl = math.radians(6)
    for sx in (-1, 1):
        for sy in (-1, 1):
            nm = f"banco_gamba_{'sx' if sx > 0 else 'dx'}_{'dav' if sy < 0 else 'die'}"; xt, yt = sx * (L / 2 - 0.13), sy * (D / 2 - 0.09)
            u = np.array([-sx * math.tan(spl), -sy * math.tan(spl), 1.0]); u /= np.linalg.norm(u)
            z = np.array([0, 0, 1.0]); ax = np.cross(z, u); s_ = np.linalg.norm(ax); ax /= s_; K_ = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
            Ru = np.eye(3) + s_ * K_ + (1 - u[2]) * K_ @ K_; top = np.array([xt, yt, ZT - S]); Hl = (ZT - S) / u[2] + 0.02
            def _po(P, top=top, Ru=Ru):
                Q = P @ Ru.T + top; Q[:, 2] = np.maximum(Q[:, 2], 0.0); return mondo(Q)
            legno_(nm, scatola(-G / 2, G / 2, -G * 0.46, G * 0.46, -Hl, 0.0), 2, locale=lambda P, N: ascia_l(P, N, 0.0014, 53), smusso=0.007, spig=0.003, posa=_po)
            unisci(nm, "banco_piano"); foot = top - u * ((ZT - S) / u[2]); sc_impronta_pav(f"impronta_{nm}", foot[0], foot[1], 0.08, 0.08, nm)
            bmt = scatola(xt - G * 0.31, xt + G * 0.31, yt - G * 0.32, yt + G * 0.32, ZT - S - 0.03, ZT + 0.0012)
            legno_(f"tenone_{nm}", bmt, 2, vox=0.0018, smusso=0.0015, spig=0.001, extra=lambda P, N, c: mescola(c, smooth(0.6, 0.9, N[:, 2]), COL["testa"], 0.5))
            unisci(f"tenone_{nm}", nm)
            bmw = scatola(xt - 0.0028, xt + 0.0028, yt - G * 0.36, yt + G * 0.36, ZT - 0.03, ZT + 0.0025)
            legno_(f"cuneo_{nm}", bmw, 1, vox=0.0014, smusso=0.0008, spig=0.0008, extra=lambda P, N, c: c * 1.08); unisci(f"cuneo_{nm}", f"tenone_{nm}")
    ZB_ = ZT - 0.0006; XS0, XS1, YS0, YS1 = -L / 2 + 0.08, L / 2 - 0.08, -D / 2 + 0.05, D / 2 - 0.05
    difetto("banco", f"tratto di banco {L:.2f} × {D:.2f} m col piano segnato da tagli e colpi", "posizione della scheda: sul banco")
    return "banco_piano"

def colore_intonaco(P, N, c):
    Z = P[:, 2]; c = c * (0.92 + 0.08 * smooth(0.2, 0.8, rumore(P, 1.5, 2, 903)))[:, None]
    lim = 0.25 + 0.06 * rumore(P * [1, 1, 0.1], 4, 3, 905)
    c = mescola(c, smooth(lim + 0.02, lim - 0.02, Z), TIN["intonaco_scuro"], 0.55)
    if FORGIA: c = mescola(c, smooth(0.5, 1.6, Z) * smooth(1.3, 0.2, np.abs(P[:, 0] - FX)), TIN["fuliggine"], 0.75)       # fumo della forgia
    return c
def colore_terra(P, N, c):
    c = c * (0.9 + 0.12 * smooth(0.2, 0.8, rumore(P, 1.2, 2, 911)))[:, None]
    c = mescola(c, smooth(0.3, 0.8, rumore(P, 7, 2, 913)), TER_B[min(2, len(TER_B) - 1)], 0.25)
    if FORGIA or MEST == "fabbro": c = mescola(c, smooth(1.4, 0.3, np.hypot(P[:, 0] - FX, P[:, 1] - FY)), lin((0.09, 0.08, 0.07)), 0.55)    # polvere di carbone e scaglia
    if ADD == "trucioli_o_segatura": c = mescola(c, smooth(0.9, 0.2, np.hypot(P[:, 0] / 0.9, (P[:, 1] + 0.2) / 0.5)), TIN["truciolo"], 0.4)
    return c
FX, FY = -0.55, 0.25                                   # dove sta la forgia

def rastrelliera():
    """Due listelli sul muro con i pioli a coppie: gli attrezzi ci stanno appesi, la testa in alto."""
    global YW
    YW = 0.12; zr = R.misura("alto_rastrelliera"); Lr = RR.uniform(1.0, 1.4)
    for k, zz in enumerate((zr, zr - RR.uniform(0.3, 0.4))):
        nm = f"rastrelliera_listello_{k + 1}"
        legno_(nm, scatola(-Lr / 2, Lr / 2, YW - 0.034, YW - 0.0004, zz - 0.035, zz + 0.035), 0, locale=lambda P, N: ascia_l(P, N, 0.0008, 71 + k), smusso=0.003, spig=0.0018)
        for s in (-1, 1):                                                         # chiodature al muro
            ferro_u(f"chiodo_{nm}_{s + 1}", girato([(0, 0.006), (0.004, 0.005), (0.005, 1e-6)], 10), 0.0006, lambda P, s=s, zz=zz: mondo(P @ ruota_x(math.pi / 2).T + np.array([s * (Lr / 2 - 0.05), YW - 0.033, zz])))
            unisci(f"chiodo_{nm}_{s + 1}", nm)
        sc_impronta_muro(f"impronta_{nm}", 0.0, zz, Lr / 2 + 0.02, 0.05, nm)
    return zr

# ---------------------------------------------------------------- l'attrezzo principale e i fratelli
PRINC = []                                         # parti dell'attrezzo principale (per inquadrarlo)
def ferri_di(r): return [p for p in r["parti"] if any(k in p for k in ("_testa", "_lama", "_ferro", "_ganascia", "_corpo", "_braccio"))] or r["parti"][:1]

def posa_appeso(chiave, nome, x, ztesta, base):
    """Appeso alla rastrelliera: il ferro in alto, il manico giù fra due pioli piantati nel listello alto."""
    n0 = len(legno.LAVORI); r = metti(chiave, nome, (x, YW - 0.034 + 0.0006, ztesta), None, appeso=True)
    # appoggia al listello la parte che gli sta davanti (lo scalpello ci arriva col ferro, non col manico che sta più in basso)
    Z0, Z1 = ZR - 0.035, ZR + 0.035; ymax = -1e9; yall = -1e9
    for L_ in legno.LAVORI[n0:]:
        if not len(L_["o"].data.vertices): continue
        Q = L_["posa"](np.array([v.co for v in L_["o"].data.vertices])); yall = max(yall, Q[:, 1].max())
        if Q[:, 2].max() > Z0 and Q[:, 2].min() < Z1: ymax = max(ymax, Q[:, 1].max())     # maglia di costruzione rada: si guarda la parte intera
    if ymax > -1e8:
        dy = min((YW - 0.034 + 0.0008) - ymax, (YW - 0.003) - yall)
        for L_ in legno.LAVORI[n0:]: L_["posa"] = (lambda P, f=L_["posa"], dy=dy: f(P) + np.array([0.0, dy, 0.0]))
    unisci("rastrelliera_listello_*", f"{nome}_*")
    W_ = r["ingombro"][1]
    for s in (-1, 1):
        pn = f"piolo_{nome}_{s + 1}"; zz = ZR
        Pp = fitto(np.array([[x + s * 0.028, YW - 0.02, zz], [x + s * 0.028, YW - 0.085, zz + 0.012]]), 0.004)
        legno_(pn, tubo(Pp, 0.008, 10), 1, vox=0.0013, smusso=0.0, spig=0.0008); unisci(pn, "rastrelliera_listello_1")
    return r

PRINC_R = None
if POS == "sul_banco":
    APP = banco_corto()
elif POS == "in_cassetta":
    # cassetta da attrezzi con le teste alte a schiena d'asino e la stanga per portarla
    Lc, Wc, Hc = RR.uniform(0.75, 0.95), RR.uniform(0.26, 0.32), RR.uniform(0.13, 0.17); t = 0.016
    legno_("cassetta_fondo", scatola(-Lc / 2, Lc / 2, -Wc / 2, Wc / 2, 0.0, t), 0, smusso=0.002, spig=0.0015)
    for s in (-1, 1):
        legno_(f"cassetta_fianco_{s + 1}", scatola(-Lc / 2 + t, Lc / 2 - t, s * Wc / 2 - (t if s > 0 else 0), s * Wc / 2 + (0 if s > 0 else t), t - 0.002, Hc), 0, smusso=0.002, spig=0.0015)
        unisci(f"cassetta_fianco_{s + 1}", "cassetta_fondo")
        Hs = Hc + 0.17
        prof = [(-Wc / 2, 0.0), (Wc / 2, 0.0), (Wc / 2, Hc), (0.03, Hs), (-0.03, Hs), (-Wc / 2, Hc)]
        bm = prisma(prof, 0.0, t)
        for v in bm.verts: v.co.x, v.co.y, v.co.z = s * (Lc / 2) - (t if s > 0 else 0) + v.co.z, v.co.x, v.co.y
        legno_(f"cassetta_testa_{s + 1}", bm, 2, smusso=0.002, spig=0.0015); unisci(f"cassetta_testa_{s + 1}", "cassetta_fondo", "cassetta_fianco_*")
    Ps = fitto(np.array([[-Lc / 2 - 0.006, 0, Hc + 0.12], [Lc / 2 + 0.006, 0, Hc + 0.12]]), 0.004)
    legno_("cassetta_stanga", tubo(Ps, 0.0145, 12), 0, vox=0.0016, smusso=0.0, spig=0.001, extra=lambda P, N, c: mescola(c, smooth(0.12, 0.0, np.abs(P[:, 0])), COL["sporco"], 0.5))
    unisci("cassetta_stanga", "cassetta_testa_*")
    sc_impronta_pav("impronta_cassetta", 0, 0, Lc / 2 + 0.03, Wc / 2 + 0.03, "cassetta_fondo")
    APP = "cassetta_fondo"; ZB_ = t - 0.0006; XS0, XS1, YS0, YS1 = -Lc / 2 + t + 0.01, Lc / 2 - t - 0.01, -Wc / 2 + t + 0.005, Wc / 2 - t - 0.005
    difetto("cassetta", f"cassetta da attrezzi lunga {Lc:.2f} m con la stanga per portarla", "posizione della scheda: in cassetta")
elif POS == "rastrelliera_al_muro":
    ZR = rastrelliera()
elif FORGIA:
    # la forgia in muratura (Hausbuch di Mendel, scavi di botteghe): focolare all'altezza dei fianchi fatto di pietre a
    # corsi con la malta nei giunti, piano d'argilla con l'orlo rialzato, il letto di carbone in mezzo e l'ugello del
    # mantice che entra di fianco (la forgia sta contro il muro, il soffio viene dal lato).
    from scipy.spatial import cKDTree
    Hf = R.misura("forgia_alta"); Lf, Df = RR.uniform(0.9, 1.2), RR.uniform(0.7, 0.9)
    FX, FY = -0.75 - Lf / 2 + 0.6, 0.12 + Df / 2
    YW = FY + Df / 2 + 0.002
    gS = np.random.default_rng(SEME_P + 251); x0f, x1f, y0f, y1f = FX - Lf / 2, FX + Lf / 2, FY - Df / 2, FY + Df / 2
    Hp = Hf - 0.06                                            # i corsi di pietra arrivano sotto il piano d'argilla
    # nucleo di malta (rientra di 1,5 cm: i giunti fra le pietre restano incavati)
    pezzo("forgia", scatola(x0f + 0.015, x1f - 0.015, y0f + 0.015, y1f - 0.015, 0.0, Hp + 0.01), 0.008, 2, smusso=0.0, spigoli=0.0, materia="oggetto",
          colore=lin((0.5, 0.46, 0.4)), posa=mondo, extra=lambda P, N, c: mescola(c * (0.9 + 0.1 * rumore(P, 70, 2, 977))[:, None], smooth(Hp - 0.3, Hp, P[:, 2]), TIN["fuliggine"], 0.45))
    pietre, CEN, IDX = [], [], []
    facce = [((x0f, y0f), (1, 0), Lf, (0, -1)), ((x1f, y1f), (-1, 0), Lf, (0, 1)), ((x0f, y1f), (0, -1), Df, (-1, 0)), ((x1f, y0f), (0, 1), Df, (1, 0))]
    for fi, (O, ax, Lfa, nrm) in enumerate(facce):
        z = 0.0; riga = 0
        while z < Hp - 0.05:
            h = min(gS.uniform(0.11, 0.18), Hp - z) if Hp - z > 0.16 else Hp - z
            u = -gS.uniform(0.0, 0.12) if riga % 2 else 0.0         # i corsi si sfalsano: le teste d'angolo si alternano
            while u < Lfa:
                w = gS.uniform(0.16, 0.34); a_, b_ = max(u, -0.02), min(u + w, Lfa + 0.02)
                if b_ - a_ > 0.05:
                    g_ = 0.007; fuori = gS.uniform(0.012, 0.03); dentro = 0.05
                    C = []
                    for (uu, vv) in ((a_ + g_, z + g_), (b_ - g_, z + g_), (b_ - g_, z + h - g_), (a_ + g_, z + h - g_)):
                        for d in (-dentro, fuori + gS.normal(0, 0.004)):
                            j = gS.normal(0, 0.006, 2)
                            C.append((O[0] + ax[0] * (uu + j[0]) + nrm[0] * d, O[1] + ax[1] * (uu + j[0]) + nrm[1] * d, max(0.0, vv + j[1])))
                    bmp = bmesh.new(); vv_ = [bmp.verts.new(c) for c in C]
                    for f_ in ((0, 2, 4, 6), (1, 7, 5, 3), (0, 1, 3, 2), (2, 3, 5, 4), (4, 5, 7, 6), (6, 7, 1, 0)):
                        try: bmp.faces.new([vv_[q] for q in f_])
                        except ValueError: pass
                    bmesh.ops.recalc_face_normals(bmp, faces=bmp.faces); pietre.append(bmp)
                    CEN.append(np.mean(C, 0)); IDX.append(int(gS.integers(len(ARE))))
                u += w
            z += h; riga += 1
    kd = cKDTree(np.array(CEN)); TONI = np.array([ARE[i] * gS.uniform(0.75, 1.1) for i in IDX])
    def _tp(P, N, c):          # ogni pietra il suo tono, grana fine, spigoli più chiari; fuliggine che sale dal focolare (moltiplica)
        _, ii = kd.query(P); c = TONI[ii] * (0.88 + 0.12 * rumore(P, 90, 2, 979))[:, None]
        c = c * (1 - 0.5 * smooth(Hp - 0.35, Hp, P[:, 2]) * smooth(0.25, -0.1, P[:, 1] - FY + Df / 2 - 0.2))[:, None]
        return c * (1 - 0.35 * smooth(0.12, 0.0, P[:, 2]))[:, None]        # piede sporco di terra e scorie
    tot = bmesh.new(); me_ = bpy.data.meshes.new("tmp_forgia")
    for b in pietre: b.to_mesh(me_); b.free(); tot.from_mesh(me_)
    bpy.data.meshes.remove(me_)
    pezzo("forgia_pietre", tot, 0.005, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=ARE[0], extra=_tp, posa=mondo,
          locale=lambda P, N: P + N * (0.0015 * rumore(P, 45, 3, 981))[:, None])
    unisci("forgia_pietre", "forgia")
    # piano d'argilla cotta dal fuoco, con l'orlo rialzato tutt'attorno e le crepe del ritiro
    lo_ = 0.085; Ho = 0.05
    def _ta(P, N, c):
        d = np.hypot(P[:, 0] - FX, (P[:, 1] - FY) * Lf / Df)
        c = mescola(c, smooth(Lf * 0.5, Lf * 0.25, d), lin((0.22, 0.12, 0.08)), 0.6)                   # argilla arrossata dal calore
        c = mescola(c, smooth(Lf * 0.35, Lf * 0.15, d), TIN["fuliggine"], 0.7)
        cr = smooth(0.06, 0.0, np.abs(rumore(P, 22, 3, 985))) * smooth(0.6, 0.95, N[:, 2])                # crepe del ritiro, linee sottili
        return c * (1 - 0.55 * cr)[:, None]
    bm = scatola(x0f - 0.01, x1f + 0.01, y0f - 0.01, y1f + 0.01, Hp, Hf)
    pezzo("forgia_piano", bm, 0.005, 2, smusso=0.006, spigoli=0.004, materia="oggetto", colore=lin((0.5, 0.38, 0.28)), extra=_ta, posa=mondo,
          locale=lambda P, N: P + N * (0.0015 * rumore(P, 40, 2, 987))[:, None])
    unisci("forgia_piano", "forgia_pietre", "forgia")
    anello = bmesh.new(); me_ = bpy.data.meshes.new("tmp_orlo")
    for (a0, a1, b0, b1) in ((x0f - 0.005, x1f + 0.005, y0f - 0.005, y0f + lo_), (x0f - 0.005, x1f + 0.005, y1f - lo_, y1f + 0.005),
                             (x0f - 0.005, x0f + lo_, y0f, y1f), (x1f - lo_, x1f + 0.005, y0f, y1f)):
        b = scatola(a0, a1, b0, b1, Hf - 0.004, Hf + Ho); b.to_mesh(me_); b.free(); anello.from_mesh(me_)
    bpy.data.meshes.remove(me_)
    pezzo("forgia_orlo", anello, 0.005, 2, smusso=0.01, spigoli=0.006, materia="oggetto", colore=lin((0.46, 0.36, 0.27)), posa=mondo,
          extra=lambda P, N, c: c * (1 - 0.45 * smooth(0.4, 1.0, -N[:, 0] * np.sign(P[:, 0] - FX + 1e-6) - N[:, 1] * np.sign(P[:, 1] - FY + 1e-6)))[:, None] * (0.9 + 0.1 * rumore(P, 60, 2, 989))[:, None],
          locale=lambda P, N: P + N * (0.002 * rumore(P, 30, 2, 991))[:, None])
    unisci("forgia_orlo", "forgia_piano")
    # letto di carbone: cumulo basso di cenere e polvere, sopra i pezzi di carbone, braci verso l'ugello
    rxb, ryb = Lf / 2 - lo_ - 0.01, Df / 2 - lo_ - 0.01; XU = x0f + lo_ + 0.05
    pezzo("forgia_carbone", cumulo(FX, FY, Hf - 0.005, rxb * 2, ryb * 2, 0.03, esp=3.0), 0.004, 2, smusso=0.0, spigoli=0.0, materia="oggetto", colore=TIN["forgia_carbone"], posa=mondo,
          locale=lambda P, N: P + N * (0.002 * rumore(P, 50, 2, 983))[:, None],
          extra=lambda P, N, c: mescola(c, smooth(0.55, 0.0, np.hypot((P[:, 0] - FX) / rxb, (P[:, 1] - FY) / ryb)) * 0 + smooth(0.6, 1.0, np.hypot((P[:, 0] - FX) / rxb, (P[:, 1] - FY) / ryb)), TIN["forgia_cenere"] * 0.8, 0.6))
    unisci("forgia_carbone", "forgia_piano")
    zc_ = lambda x, y: Hf - 0.005 + 0.03 * np.sqrt(max(0.0, 1 - min(1.0, ((x - FX) / rxb) ** 2 + ((y - FY) / ryb) ** 2)))
    spenti, accese = [], []
    for k in range(int(420 * Lf * Df / 0.8)):                                       # il letto è coperto di pezzi, non se ne vede il fondo
        a = gS.uniform(0, 6.28); rr_ = math.sqrt(gS.uniform(0, 0.85)); x, y = FX + rxb * rr_ * math.cos(a), FY + ryb * rr_ * math.sin(a)
        L_ = gS.uniform(0.018, 0.045); w = gS.uniform(0.012, 0.026); h = gS.uniform(0.01, 0.022)
        bmc = prisma([(-L_ / 2, -w / 2), (L_ / 2, -w / 2 + gS.normal(0, 0.003)), (L_ / 2 * 0.8, w / 2), (-L_ / 2 * 0.9, w / 2 * 0.9)], -h / 2, h / 2)
        t = gS.uniform(0, 6.28); Rz = np.array([[math.cos(t), -math.sin(t), 0], [math.sin(t), math.cos(t), 0], [0, 0, 1]])
        Rx = ruota_x(gS.normal(0, 0.35)) if "ruota_x" in globals() else np.eye(3)
        cen = np.array([x, y, zc_(x, y) + h * gS.uniform(-0.2, 0.6)])
        for v in bmc.verts: v.co = tuple(Rz @ Rx @ np.array(v.co) + cen)
        (accese if (x - XU) < 0.18 + 0.1 * gS.random() and gS.random() < 0.35 else spenti).append(bmc)        # brace solo davanti all'ugello
    def unisci_bm_(lista):
        tot = bmesh.new(); me = bpy.data.meshes.new("tmp_unione")
        for b in lista: b.to_mesh(me); b.free(); tot.from_mesh(me)
        bpy.data.meshes.remove(me); return tot
    pezzo("forgia_carboni", unisci_bm_(spenti), 0.0018, 2, smusso=0.0, spigoli=0.0015, materia="oggetto", colore=TIN["carbone_lucido"], posa=mondo,
          extra=lambda P, N, c: mescola(mescola(c, (np.sin(P[:, 0] * 900 + 3 * rumore(P, 30, 2, 811)) > 0.82), TIN["carbone"] * 0.4, 0.7),
                                        smooth(0.5, 0.9, N[:, 2]) * smooth(0.4, 0.8, rumore(P, 60, 2, 813)), TIN["cenere"] * 0.75, 0.45))
    unisci("forgia_carboni", "forgia_carbone")
    if accese:
        pezzo("forgia_braci", unisci_bm_(accese), 0.0018, 2, smusso=0.0, spigoli=0.0015, materia="fiamma", colore=TIN["forgia_brace_rossa"] * 0.5, posa=mondo,
              extra=lambda P, N, c: mescola(mescola(c, smooth(0.2, 0.6, rumore(P, 35, 2, 819)), TIN["forgia_carbone"], 0.75),
                                            smooth(0.5, 0.9, N[:, 2]) * smooth(0.35, 0.7, rumore(P, 45, 2, 817)), TIN["cenere"] * 0.35, 0.9))
        unisci("forgia_braci", "forgia_carbone")
    # ugello del mantice: tubo di ferro che passa nell'orlo di fianco e sbuca sul letto; fuori la bocca svasata
    zu = Hf + 0.028
    Pu = fitto(np.array([[x0f - 0.09, FY, zu], [XU, FY, zu]]), 0.004)
    ru = np.interp(np.linspace(0, 1, len(Pu)), [0, 0.08, 0.2, 1], [0.034, 0.024, 0.02, 0.017])
    ferro_u("forgia_ugello", tubo(Pu, ru, 14), 0.0012, mondo); unisci("forgia_ugello", "forgia_orlo", "forgia_carbone")
    for s in (-1, 1):                                                              # piattine di ferro che tengono l'orlo davanti e dietro
        P = fitto(np.array([[x0f + 0.02, FY + s * (Df / 2 - lo_ / 2), Hf + Ho + 0.0025], [x1f - 0.02, FY + s * (Df / 2 - lo_ / 2), Hf + Ho + 0.0025]]), 0.004)
        ferro_u(f"forgia_bordo_{s + 1}", piatto(P, 0.03, 0.006, su=(0, 1, 0)), 0.0012, mondo); unisci(f"forgia_bordo_{s + 1}", "forgia_orlo")
    sc_impronta_pav("impronta_forgia", FX, FY, Lf / 2 + 0.03, Df / 2 + 0.02, "forgia_pietre")
    HFT = Hf + Ho                                                                  # dove si posano gli attrezzi: sull'orlo
    CHI += ["forgia", "forgia_pietre", "forgia_piano", "forgia_orlo", "forgia_carbone", "forgia_carboni"]
    difetto("forgia", f"forgia in muratura alta {Hf:.2f} m: corsi di pietra, piano d'argilla con l'orlo, letto di carbone, ugello del mantice di fianco", "posizione della scheda: accanto alla forgia")

# muro: la rastrelliera ci sta appesa, la forgia ci si appoggia; il banco e la cassetta stanno in mezzo alla bottega
# (muro e pavimento si stendono alla fine, stretti attorno a ciò che c'è: il soggetto è l'attrezzo, non la stanza)
def scena_stretta():
    xs, ys = [XS0, XS1], [YS0, YS1]
    for _, a, b, c, d in SC_IMPR_P: xs += [a, b]; ys += [c, d]
    for _, a, b, c, d in SC_IMPR_M: xs += [a, b]
    x0, x1 = min(xs) - 0.22, max(xs) + 0.22; y0 = min(ys) - 0.25; y1 = YW if YW is not None else max(ys) + 0.22
    if x1 - x0 < 1.0: m_ = (x0 + x1) / 2; x0, x1 = m_ - 0.5, m_ + 0.5
    if y1 - y0 < 0.8: y0 = y1 - 0.8
    if YW is not None:
        zt = 2.0 if FORGIA else min(2.0, max(z for *_, z in [(0, 0, 0, 0, 1.2)] + [(n, a, b, c, d) for n, a, b, c, d in SC_IMPR_M]) + 0.35)
        sc_muro(YW, x0, x1, zt, TIN["intonaco"], colore_intonaco)
    sc_pavimento(x0, x1, y0, y1, TER_B[0], colore_terra)

# ---- l'attrezzo
gA = np.random.default_rng(SEME_P + 7)
if ATT == "incudine":
    xi, yi = (FX + 0.95, FY - 0.35) if FORGIA else (0.0, 0.0)
    r = u_incudine("attrezzo", np.array([xi, yi, 0.0]), ruota_z(gA.normal(0, 0.25)), forma=INC_F, ceppo=CEP, g=gA)
    for b in r["base"]: sc_impronta_pav(f"impronta_{b}", xi, yi, 0.28, 0.28, b)
    PRINC_R = r; ZB_ = None
    difetto("incudine", f"incudine {INC_F.replace('_', ' ')} su {CEP.replace('_', ' ')}", "struttura della scheda")
elif ATT == "mola_a_pedale_o_manovella":
    xm, ym = (FX + 1.1, FY - 0.45) if FORGIA else (0.0, 0.0)
    r = u_mola("attrezzo", np.array([xm, ym, 0.0]), ruota_z(gA.normal(0, 0.2) + (math.pi / 2 if FORGIA else 0.0)), supporto=MOLA_S, g=gA)
    Rz = ruota_z(gA.normal(0, 0.2) + (math.pi / 2 if FORGIA else 0.0))
    for b in r["base"]: sc_impronta_pav(f"impronta_{b}", xm, ym, 0.5, 0.6, b)
    PRINC_R = r
    difetto("mola", f"mola di arenaria {MOLA_S.replace('_', ' ')}", "struttura della scheda")
elif POS == "rastrelliera_al_muro":
    PRINC_R = posa_appeso(ATT, "attrezzo", RR.normal(0, 0.05), ZR + 0.06, "rastrelliera_listello_*")
else:
    L_, W_ = DIMS[ATT]
    if POS == "a_terra": XS0, XS1, YS0, YS1 = -0.8, 0.8, -0.6, 0.4; APP = "impronta_attrezzo"; ZB_ = 0.0008 - 0.0004
    if FORGIA:                                                                     # posato sul bordo della forgia o a terra davanti
        if L_ < 0.5: XS0, XS1, YS0, YS1 = FX - 0.3, FX + 0.3, FY - Df / 2 + 0.012, FY - Df / 2 + 0.07; APP = "forgia_orlo"; ZB_ = HFT - 0.002
        else: XS0, XS1, YS0, YS1 = FX + 0.6, FX + 1.4, FY - 0.9, FY - 0.3; APP = "impronta_attrezzo"; ZB_ = 0.0004
    cx, cy = (XS0 + XS1) / 2 + RR.normal(0, 0.03), (YS0 + YS1) / 2 + RR.normal(0, 0.02)
    a = RR.normal(0, 0.25) if POS != "in_cassetta" else RR.normal(0, 0.06)
    if POS == "in_cassetta" and L_ > (XS1 - XS0):                               # attrezzo lungo: la testa sporge dalla cassetta, appoggiato al bordo
        a = 0.0; cx = XS1 - L_ / 2 + 0.25
    Rm = ruota_z(a); c0 = np.array([cx, cy, ZB_])
    if APP == "impronta_attrezzo": sc_impronta_pav("impronta_attrezzo", cx, cy, L_ / 2 + 0.04, W_ / 2 + 0.06)
    if ADD == "pezzo_in_lavorazione":
        PRINC_R = None
    else:
        PRINC_R = metti(ATT, "attrezzo", c0, Rm, base=APP)

# ---- il pezzo in lavorazione (l'attrezzo ci sta sopra o dentro)
LAV = None
def pezzo_lavoro():
    """Il lavoro su cui l'attrezzo stava lavorando, secondo l'attrezzo."""
    global PRINC_R
    L_, W_ = DIMS[ATT]; cx, cy = (XS0 + XS1) / 2, (YS0 + YS1) / 2; z0 = ZB_
    gL = np.random.default_rng(SEME_P + 21)
    if ATT in ("ascia", "ascia_da_squadro", "scalpello", "trivella_a_succhiello", "mazza"):
        # trave squadrata d'ascia a metà: una faccia spianata a scaglie, l'altra ancora tonda con la corteccia
        lt, rt = min(1.1, (XS1 - XS0) * 0.95), 0.085
        bm = girato([(0.0, rt), (lt, rt * 0.95)], 24)
        for v in bm.verts: v.co.x, v.co.y, v.co.z = v.co.z + cx - lt / 2, v.co.x + cy, v.co.y + z0 + rt * 0.92
        def _sq(P, N):
            fl = smooth(z0 + rt * 1.55, z0 + rt * 1.75, P[:, 2]); P[:, 2] = np.minimum(P[:, 2], z0 + rt * 1.72 + 0.002 * np.sin(P[:, 0] * 2 * math.pi / 0.07))
            sq = smooth(cy - rt * 0.55, cy - rt * 0.8, P[:, 1]); P[:, 1] = np.maximum(P[:, 1], cy - rt * 0.72 + 0.003 * np.abs(np.sin(P[:, 0] * 2 * math.pi / 0.09)))
            return P + N * (0.0015 * rumore(P, 20, 2, 991))[:, None]
        def _tq(P, N, c):
            corteccia = smooth(0.9, 0.6, np.abs(N[:, 2])) * (P[:, 1] > cy - rt * 0.6) * (P[:, 2] < z0 + rt * 1.6)
            c = mescola(c, corteccia, TIN["corteccia_quercia"], 0.85)
            if ATT == "scalpello":                                                   # mortasa iniziata: rettangolo scavato e buio
                m = (np.abs(P[:, 0] - cx - 0.1) < 0.045) * (np.abs(P[:, 1] - cy) < 0.016) * (P[:, 2] > z0 + rt * 1.66)
                c = mescola(c, m, lin((0.05, 0.035, 0.02)), 0.9)
            if ATT == "trivella_a_succhiello":
                for k in range(3):
                    d = np.hypot(P[:, 0] - cx + 0.15 - k * 0.12, P[:, 1] - cy); c = mescola(c, smooth(0.014, 0.01, d) * (P[:, 2] > z0 + rt * 1.66), lin((0.04, 0.03, 0.02)), 0.9)
            return mescola(c, smooth(0.6, 0.95, N[:, 2]) * smooth(0.4, 0.9, rumore(P, 14, 2, 993)), COL["chiaro"], 0.35)
        legno_("trave_in_lavoro", bm, 0, locale=_sq, extra=_tq, vox=0.003, smusso=0.0, spig=0.002)
        unisci("trave_in_lavoro", APP)
        zt = z0 + rt * 1.72
        # scaglie d'ascia a terra o sul banco
        bms = []
        for k in range(int(gL.integers(12, 26))):
            x, y = cx + gL.normal(0, 0.25), cy - rt - 0.05 - abs(gL.normal(0, 0.1)); w, l = gL.uniform(0.012, 0.028), gL.uniform(0.025, 0.06); a = gL.uniform(0, 6.28)
            cur = gL.uniform(0.004, 0.012)                                           # la scaglia d'ascia si incurva lungo la fibra
            Pg = np.array([[[x + (u * l) * math.cos(a) - (v * w) * math.sin(a), y + (u * l) * math.sin(a) + (v * w) * math.cos(a), z0 + 0.0006 + cur * 4 * u * (1 - u) + 0.002 * abs(v)] for v in (-0.5, 0, 0.5)] for u in np.linspace(0, 1, 7)])
            bms.append(griglia(Pg))
        pezzo("scaglie_d_ascia", sc_unisci_bm(bms), 0.0012, 0, smusso=0.0, spigoli=0.0, foglio=0.004, posa=mondo, extra=lambda P, N, c: mescola(c, np.ones(len(P)), COL["chiaro"], 0.4))
        unisci("scaglie_d_ascia", APP)
        a = gL.normal(0, 0.15) + 0.3; Rm = ruota_z(a); c0 = np.array([cx + 0.05, cy - 0.02, zt - 0.0006])
        PRINC_R = metti(ATT, "attrezzo", c0, Rm, base="trave_in_lavoro")
        return "trave squadrata d'ascia a metà" + {"scalpello": " con la mortasa iniziata", "trivella_a_succhiello": " con tre fori"}.get(ATT, "") + ", scaglie a terra"
    if ATT in ("martello", "pialla", "sega_a_telaio", "coltello_da_lavoro"):
        lx, ly, lz = min(0.9, (XS1 - XS0) * 0.9), gL.uniform(0.16, 0.24), gL.uniform(0.022, 0.032)
        def _ta(P, N, c):
            if ATT == "sega_a_telaio":
                c = mescola(c, smooth(0.0015, 0.0005, np.abs(P[:, 0] - cx - lx * 0.2)) * (P[:, 1] < cy - ly * 0.1), lin((0.05, 0.035, 0.02)), 0.9)    # taglio di sega iniziato
            if ATT == "pialla": c = mescola(c, smooth(0.5, 0.9, N[:, 2]) * (P[:, 0] < cx), COL["chiaro"] * 1.15, 0.6)
            return c
        legno_("asse_in_lavoro", scatola(cx - lx / 2, cx + lx / 2, cy - ly / 2, cy + ly / 2, z0, z0 + lz), 0, extra=_ta, vox=0.002, smusso=0.002, spig=0.0012)
        unisci("asse_in_lavoro", APP); zt = z0 + lz - 0.0006
        if ATT == "martello":                                                         # chiodi mezzi piantati
            for k in range(int(gL.integers(3, 6))):
                x = cx - lx * 0.35 + k * 0.07; h = gL.uniform(0.004, 0.03)
                ferro_u(f"chiodo_{k + 1}", girato([(zt - 0.01, 0.0022), (zt + h, 0.0022), (zt + h + 0.001, 0.005), (zt + h + 0.003, 1e-6)], 8), 0.0006, lambda P, x=x: mondo(P + np.array([x, cy + ly * 0.25, 0.0])))
                unisci(f"chiodo_{k + 1}", "asse_in_lavoro")
        if ATT == "pialla": sc_trucioli("trucioli_in_lavoro", cx + 0.05, cy, 5, zt + 0.0006, SEME_P + 31, sparsi=0.04, base="asse_in_lavoro", larghi=(0.03, 0.045))
        if ATT == "coltello_da_lavoro": sc_trucioli("trucioli_in_lavoro", cx, cy, 8, zt + 0.0006, SEME_P + 33, sparsi=0.05, base="asse_in_lavoro", larghi=(0.006, 0.012), lunghi=(0.04, 0.09))
        a = gL.normal(0, 0.2); Rm = ruota_z(a); c0 = np.array([cx + (lx * 0.1 if ATT != "sega_a_telaio" else -0.15), cy - (0 if ATT != "sega_a_telaio" else 0.05), zt])
        PRINC_R = metti(ATT, "attrezzo", c0, Rm, base="asse_in_lavoro")
        return {"martello": "asse coi chiodi mezzi piantati", "pialla": "asse piallata per metà coi trucioli", "sega_a_telaio": "asse col taglio di sega iniziato",
                "coltello_da_lavoro": "asse che si intaglia, coi trucioli fini"}[ATT]
    if ATT in ("lesina_e_ago", "forbici_a_molla", "tenaglie"):
        if ATT == "tenaglie":                                                         # barra di ferro stretta nelle ganasce
            P = fitto(np.array([[cx - 0.1, cy + 0.03, z0 + 0.007], [cx + 0.35, cy + 0.05, z0 + 0.007]]), 0.004)
            ferro_u("barra_in_lavoro", piatto(P, 0.022, 0.008, su=(0, 0, 1)), 0.0008, mondo, faccia=lambda Q: smooth(0.15, 0.0, np.abs(Q[:, 0] - cx - 0.3)))
            unisci("barra_in_lavoro", APP)
            a = 0.05; Rm = ruota_z(a); c0 = np.array([cx - 0.12, cy + 0.03, z0]); PRINC_R = metti(ATT, "attrezzo", c0, Rm, base=APP)
            return "una barra di ferro tenuta nelle tenaglie"
        n_ = 11; A = np.linspace(0, 2 * math.pi, n_, endpoint=False); rr = gL.uniform(0.09, 0.14, n_)
        pts = np.c_[cx + rr * np.cos(A) * 1.3, cy + rr * np.sin(A) * 0.8]
        Pg = np.array([[[cx + (p_[0] - cx) * t, cy + (p_[1] - cy) * t, z0 + 0.0012] for p_ in list(pts) + [pts[0]]] for t in np.linspace(0, 1, 8)])
        cuoio = ATT == "lesina_e_ago"
        def _tc(P, N, c):
            if cuoio:                                                                   # fori della cucitura e il filo cerato
                d = np.hypot((P[:, 0] - cx) / 1.3, (P[:, 1] - cy) / 0.8) - 0.07
                c = mescola(c, smooth(0.0015, 0.0005, np.abs(d)) * (np.sin(np.arctan2(P[:, 1] - cy, P[:, 0] - cx) * 40) > 0.3), lin((0.85, 0.8, 0.65)), 0.85)
            else: c = mescola(c, smooth(0.0016, 0.0006, np.abs(P[:, 1] - cy - 0.02 - 0.03 * np.sin((P[:, 0] - cx) * 8))), TIN["gesso"], 0.8)
            return c
        pezzo("pelle_in_lavoro" if cuoio else "stoffa_in_lavoro", griglia(Pg), 0.0012, 0, smusso=0.0, spigoli=0.0, foglio=0.003 if cuoio else 0.0018,
              materia="oggetto" if cuoio else "tessuto", colore=TIN["cuoio"] if cuoio else None, posa=mondo,
              extra=_tc if cuoio else (lambda P, N, c: _tc(P, N, mescola(c, np.ones(len(P)), TIN["tela_blu"], 0.8))))
        nm_ = "pelle_in_lavoro" if cuoio else "stoffa_in_lavoro"; unisci(nm_, APP)
        a = gL.normal(0, 0.3); Rm = ruota_z(a); c0 = np.array([cx, cy, z0 + (0.0042 if cuoio else 0.003) - 0.0006])
        PRINC_R = metti(ATT, "attrezzo", c0, Rm, base=nm_)
        return "un pezzo di cuoio con la cucitura iniziata" if cuoio else "un taglio di stoffa col segno di gesso"
    return None

if ADD == "pezzo_in_lavorazione" and PRINC_R is None:
    LAV = pezzo_lavoro()
    if LAV is None: nota("addosso", "l'attrezzo non ha un pezzo in lavorazione da sé"); PRINC_R = metti(ATT, "attrezzo", c0, Rm, base=APP)
    else: difetto("lavoro", LAV, "addosso della scheda: pezzo in lavorazione")
elif ADD == "pezzo_in_lavorazione" and A_TERRA:
    if ATT == "incudine":                                                              # barra sulla faccia dell'incudine
        zf = PRINC_R["alto"]; P = fitto(np.array([[xi - 0.2, yi + 0.01, zf + 0.004], [xi + 0.12, yi - 0.01, zf + 0.004]]), 0.004)
        ferro_u("barra_in_lavoro", piatto(P, 0.02, 0.008, su=(0, 0, 1)), 0.0008, mondo, faccia=lambda Q: smooth(0.12, 0.0, np.abs(Q[:, 0] - xi - 0.1)))
        unisci("barra_in_lavoro", "attrezzo_corpo"); LAV = "una barra di ferro sulla faccia dell'incudine"
    else:
        Rk = ruota_z(math.pi / 2); P0 = np.array([xm - 0.15, ym - 0.45, 0.0004])
        sc_impronta_pav("impronta_lama", xm, ym - 0.45, 0.25, 0.1)
        metti("coltello_da_lavoro", "lama_da_affilare", np.array([xm, ym - 0.45, 0.0004]), ruota_z(0.1), base="impronta_lama")
        LAV = "una lama a terra accanto alla mola, da affilare"
    difetto("lavoro", LAV, "addosso della scheda: pezzo in lavorazione")

# ---- fratelli della stessa bottega
NF = R.scelta("fratelli") if not A_TERRA else min(R.scelta("fratelli"), 2)
COMPRATO = R.scelta("comprato")
fr = [k for k in FRATELLI_DI[MEST] if k != ATT]; RR.shuffle(fr); FATTI = []
for k, ch in enumerate(fr[:NF]):
    if COMPRATO and k == 0: U_MANICO_SALVA = U_MANICO; U_MANICO = lin((0.7, 0.55, 0.36))
    gF = np.random.default_rng(SEME_P + 100 + k)
    L2, W2 = DIMS[ch]
    if POS == "rastrelliera_al_muro":
        if ch not in APPENDIBILI: continue                                         # sega e trivella non si appendono fra i pioli
        x = (-1 if k % 2 == 0 else 1) * (0.2 + 0.19 * (k // 2)) + gF.normal(0, 0.015)
        if abs(x) + W2 / 2 > 0.65: continue
        posa_appeso(ch, f"fratello_{k + 1}", x, ZR + 0.06, "rastrelliera_listello_*")
    elif A_TERRA or FORGIA or POS == "a_terra":
        if FORGIA and L2 < 0.5:
            x = FX - 0.3 + k * 0.26; y = FY - Df / 2 + 0.04                         # coricato lungo l'orlo davanti, sul suo mezzo
            if x + L2 > FX + Lf / 2 - 0.02: continue
            metti(ch, f"fratello_{k + 1}", np.array([x + L2 / 2, y, HFT - 0.002]), ruota_z(gF.normal(0, 0.04)), base="forgia_orlo")
        else:
            x, y = 0.55 + k * 0.1 + gF.normal(0, 0.05), -0.55 - k * 0.18
            if A_TERRA and ATT == "mola_a_pedale_o_manovella": x, y = -0.75, -0.6 - k * 0.2
            sc_impronta_pav(f"impronta_fratello_{k + 1}", x + L2 / 2, y, L2 / 2 + 0.05, W2 / 2 + 0.06)
            metti(ch, f"fratello_{k + 1}", np.array([x + L2 / 2, y, 0.0004]), ruota_z(gF.normal(0, 0.3)), base=f"impronta_fratello_{k + 1}")
    else:
        ok = False
        for _ in range(40):
            a2 = gF.normal(0, 0.2); x = gF.uniform(XS0, XS1 - L2); y = gF.uniform(YS0 + W2 / 2, YS1 - W2 / 2)
            # niente sopra l'attrezzo principale: lo si tiene nella metà opposta del rettangolo
            if POS == "in_cassetta": y = YS0 + W2 / 2 + (YS1 - YS0 - W2) * (0.0 if k % 2 == 0 else 1.0)
            elif abs(y - (YS0 + YS1) / 2) < 0.12: continue
            ok = True; break
        if not ok: continue
        metti(ch, f"fratello_{k + 1}", np.array([x + L2 / 2, y, ZB_]), ruota_z(a2), base=APP)
    FATTI.append(ch)
    if COMPRATO and k == 0: U_MANICO = U_MANICO_SALVA
if FATTI: difetto("fratelli", "accanto: " + ", ".join(f.replace("_", " ") for f in FATTI) + (" (il primo col manico d'un altro legno: comprato o ereditato)" if COMPRATO else ", manici dello stesso legno"), "coerenza della scheda: serie della bottega")

# ---- addosso: trucioli, scaglie
if ADD == "trucioli_o_segatura":
    if POS in ("sul_banco", "in_cassetta"): sc_trucioli("trucioli", (XS0 + XS1) / 2 + 0.15, (YS0 + YS1) / 2, int(RR.integers(8, 20)) if POS == "sul_banco" else 6, ZB_ + 0.0006, SEME_P + 51, sparsi=0.12 if POS == "sul_banco" else 0.04, base=APP, lunghi=(0.12, 0.3))
    tx_, ty_ = (XS0 + XS1) / 2 + 0.1, YS0 - 0.32
    sc_impronta_pav("impronta_trucioli", tx_, ty_, 0.3, 0.18); sc_trucioli("trucioli_a_terra", tx_, ty_, int(RR.integers(12, 28)), 0.0008, SEME_P + 53, sparsi=0.12, base="impronta_trucioli")
    difetto("addosso", "trucioli di pialla sull'appoggio e a terra, segatura attorno", "addosso della scheda")
if ADD == "scaglie_di_ferro_e_fuliggine" or FORGIA or ATT == "incudine":
    cx_, cy_ = (FX + 0.45, FY - Df / 2 - 0.3) if FORGIA else ((XS0 + XS1) / 2 + 0.2, YS0 - 0.3)
    sc_impronta_pav("impronta_scaglie", cx_, cy_, 0.25, 0.2); sc_scaglie("scaglie", cx_, cy_, int(RR.integers(25, 60)), 0.0008, SEME_P + 55, sparsi=0.1, base="impronta_scaglie")
    difetto("addosso", "scaglie di ferro a terra, fuliggine sull'attrezzo", "addosso della scheda")

# ---- manico rotto e legato: legatura di spago attorno al manico dell'attrezzo principale (sul vero manico, dopo il montaggio)
if ROTTO and PRINC_R is not None and [p for p in PRINC_R["parti"] if p.endswith("_manico")]:
    LEGA = True
else: LEGA = False
if CONS: difetto("manico", "manico scurito e lisciato dove la mano lo stringe", R.dati["segni"]["manico_consumato"]["motivo"])

if DEC != "nessuno" and PRINC_R is not None:
    legno.dopo("superficie", lambda r=PRINC_R: segna_ferro(ferri_di(r)))
    difetto("decoro", "marchio del fabbro impresso a punzone sulla testa" if DEC == "marchio_del_fabbro" else "righe incise sul ferro", "decoro della scheda")

scena_stretta()
sc_impronte()
M.update({"posizione": POS, "fratelli": len(FATTI), "parti_attrezzo": len(PRINC_R["parti"]) if PRINC_R else 0})
