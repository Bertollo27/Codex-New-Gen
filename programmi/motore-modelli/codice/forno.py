# Forno del fornaio dentro la bottega (impianto dei mestieri, villaggio medievale, 25/12).
# Uso a sé:  python3 forno.py SEME CARTELLA      (SCHEDE='{"tipo":"cupola_addossata","dentro":"pani_che_cuociono","lusso":0.3}')
#   -> CARTELLA/forno.blend + forno.json (registro: scelte, misure, variabili con stato, righe dell'etichetta, aggancio)
# Struttura minima nel codice: basamento col piano di cottura, camera a cupola bassa (alta circa un terzo del diametro),
# bocca ad arco col davanzale, fumo (cappa e canna, foro, o niente), sotto il piano la legnaia; attorno la madia, le pale,
# i pani, la legna. Tre modi di stare nella bottega (scheda): cupola in vista addossata al muro, cupola chiusa in una
# cassa squadrata, o solo la bocca nel muro con la cupola fuori (sotto il tettuccio dell'edificio: aggancio.cupola_fuori).
# Variabili, misure e coerenze dalla scheda ricerca-reale/schede-variabili/forno_fornaio.json; tinte in
# regole/materiali/tinte/forno.json. Il forno comune all'aperto è un altro pezzo (forno_comune, thread della piazza).
# Coordinate (comuni agli impianti): faccia posteriore sul piano y=0, chi guarda sta a y<0, z=0 pavimento.
# Lati del PEZZO (del fornaio davanti alla bocca, che guarda verso +y): la sua destra è +x.
import math, os, sys, json
import numpy as np
from scipy.ndimage import gaussian_filter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from muro import lin, smooth, vrum
from mestieri_comune import (annerisci, Scelte, Murature, materiale_vertici, solido, ruota, posa_rt, tubo, sasso, unisci_maglie, doghe,
                             aggancio, trave, trave_fra, sacco_bm, legatura_bm, colore_tela, colora)

if __name__ == "__main__":
    import legno as LG
    import bpy, bmesh
    from schede import RegoleSchede
    from regole import CARTELLA_REGOLE
    from porta import lastra
    from finestra import piazza
    SEME, OUT = int(sys.argv[-2]), sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
    _sc = json.loads(os.environ.get("SCHEDE", "{}") or "{}")
    R = RegoleSchede("forno", SEME, lusso=_sc.get("lusso"))
    st_ = (R.usate.get("stato") or {}).get("id", "stato.usato").split(".")[-1]
    ctx = {"V-LUS": R.scale.get("V-LUS"), "V-REG": "centro_europea", "V-EPO": "basso_medioevo", "V-INS": "villaggio",
           "V-STA": st_ if st_ in ("nuovo", "usato", "vecchio", "logoro", "rotto", "in_rovina", "rudere") else "usato", "V-ABB": "abitato",
           **json.loads(os.environ.get("CONTESTO", "{}") or "{}")}
    S = Scelte(R, "forno_fornaio", ctx)
    TINTE = json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", "tinte", "forno.json"), encoding="utf-8"))["colori"]
    TINTE = {k.replace("forno_", "", 1): v for k, v in TINTE.items()}
    USURA, ETA = R.cursori.get("usura", 1.0), R.cursori.get("eta", 1.0)
    rr = np.random.default_rng(SEME + 77)
    SC_ = lambda c: lin(np.asarray(c, float))
    def mix(c, m, col):
        m = np.clip(np.asarray(m, float), 0, 1)[:, None]; return c * (1 - m) + np.broadcast_to(col, c.shape) * m

    # ------------------------------------------------------------------ scelte, con le coerenze della scheda
    tipo = S.una("tipo", "forma_base", "tipo")
    cupola = S.una("cupola", "struttura", "cupola")
    bocca = S.una("bocca", "struttura", "bocca")
    dentro = S.una("dentro", "sopra_addosso", "dentro")
    ch_ok = ["aperta"] if dentro in ("fuoco_acceso",) else (["lastra_di_pietra_appoggiata", "sportello_di_ferro", "tavola_di_legno"] if dentro == "pani_che_cuociono" else None)
    chiusura = S.una("chiusura", "struttura", "chiusura", ammessi=ch_ok)
    cappa = S.una("cappa", "struttura", "cappa")
    sotto = S.una("sotto", "struttura", "sotto")
    attrezzi = S.insieme("attrezzi", "sopra_addosso", "attrezzi")
    if "pala_lunga_di_legno" not in attrezzi: attrezzi.insert(0, "pala_lunga_di_legno")       # senza pala lunga non si inforna
    pani = S.insieme("pani", "sopra_addosso", "pani")
    segni = S.insieme("segni", "sopra_addosso", "segni")
    madia = S.una("madia", "attorno", "madia")
    legna = S.una("legna", "attorno", "legna")
    a_terra = S.insieme("a_terra", "attorno", "a_terra")
    superficie = S.una("superficie", "materiali_finitura_decoro", "superficie")
    if cupola == "argilla" and superficie == "pietra_annerita": superficie = "argilla_crepata"
    legno_m = S.una("legno", "materiali_finitura_decoro", "legno")
    LEGNO = json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", f"legno-{legno_m}.json"), encoding="utf-8"))
    LG.imposta(SEME, R.cursori, materiale=LEGNO)

    # ------------------------------------------------------------------ misure
    DC = S.misura("diametro_camera"); RC = DC / 2
    HCm = S.misura("altezza_camera"); ZP = S.misura("altezza_piano")
    BW = S.misura("larghezza_bocca"); BH = S.misura("altezza_bocca"); SP = S.misura("spessore_cupola")
    LPala = S.misura("lunghezza_pala")
    if tipo == "bocca_nel_muro_cupola_fuori": DC = min(DC, 2.2); RC = DC / 2
    RE = RC + SP                                                          # raggio esterno della cupola
    ALTO = 3.4
    R.registro["misure"].update({k: round(float(v), 3) for k, v in {"diametro_camera": DC, "altezza_camera": HCm, "altezza_piano": ZP,
                                 "larghezza_bocca": BW, "altezza_bocca": BH, "spessore_cupola": SP, "lunghezza_pala": LPala}.items()})

    # ------------------------------------------------------------------ materiali e colori
    MU = Murature(R, SEME, ETA)
    _sup0 = MU.superficie
    def _sup(tipo_s, L, H, seme, du=0.008):
        """Mattoni di bottega, non di catalogo: cotture diverse (più scuri e più bruni), polvere di farina e calce nei giunti,
        sporco che sale dal pavimento. Il mattone nuovo e uniforme del materiale comune qui sembrerebbe moderno."""
        U, V, dep, col = _sup0(tipo_s, L, H, seme, du)
        if tipo_s == "mattoni":
            g = vrum(U.shape, max(3, int(0.6 / du)), seme + 7); grig = col.mean(-1, keepdims=True)
            col = (col * 0.55 + grig * 0.45) * (0.7 + 0.08 * g)[..., None] + lin([0.05, 0.03, 0.02]) * 0.3
            giunto = smooth(-0.001, -0.004, dep - gaussian_filter(dep, 3))
            col = col * (1 - 0.5 * giunto[..., None]) + FARINA * (0.35 * giunto)[..., None]
            col = col * (1 - 0.3 * smooth(0.5, 0.0, V))[..., None]
        return U, V, dep, col
    MU.superficie = _sup
    FERRO = np.array(MU.FE["colori"]["base"]); FERRO_C = np.array(MU.FE["colori"]["chiaro"]); RUGGINE = np.array(MU.FE["colori"]["ruggine"])
    m_ferro = materiale_vertici(LG, "ferro", None, ruvido=0.55, metallo=0.75); m_pietra = materiale_vertici(LG, "pietra", None, ruvido=0.9)
    m_fibra = materiale_vertici(LG, "fibra", None, ruvido=0.95); m_pane = materiale_vertici(LG, "pane", None, ruvido=0.75)
    m_acqua = materiale_vertici(LG, "acqua", None, ruvido=0.06); m_brace = materiale_vertici(LG, "brace", None, ruvido=0.8, emissione=1.8)
    FARINA = SC_(TINTE["farina"]); CENERE = SC_(TINTE["cenere"])
    tipo_s = {"argilla": "argilla", "pietra": "pietra_locale", "mattoni": "mattoni"}[cupola]
    if superficie == "intonaco_di_calce" and cupola != "mattoni": tipo_s = "intonaco"
    tipo_base = "pietra_locale" if cupola != "mattoni" else "mattoni"
    if superficie == "intonaco_di_calce": tipo_base = "intonaco"
    MADIA_XY = []                                                         # dove si infarina (madia, tavola)

    def farina_q(Pw, Nw):
        su = np.clip(Nw[:, 2], 0, 1) ** 1.3; v = np.zeros(len(Pw))
        for (mx, my) in MADIA_XY: v = np.maximum(v, np.exp(-np.hypot(Pw[:, 0] - mx, Pw[:, 1] - my) / 0.9))
        return np.clip(su * (0.05 + 0.55 * v) * (0.8 + 0.2 * LG.rumore(Pw, 22, 3, SEME + 5)), 0, 0.7)

    def con_farina(posa, extra=None):
        def f(P, N, c):
            if extra: c = extra(P, N, c)
            if posa is None: Pw, Nw = P, N
            else:
                Pw = posa(P.copy()); Nw = posa(P + N * 0.01) - Pw; Nw /= np.linalg.norm(Nw, axis=1, keepdims=True) + 1e-9
            return LG.mescola(c, farina_q(Pw, Nw), FARINA, 1.0)
        return f

    def W(nome, bm, asse, posa=None, voxel=0.006, spigoli=0.002, extra=None, lucido=0.0, bruciato=0.0, **k):
        """Pezzo di legno infarinato dove serve; lucido: unto delle mani; bruciato: punta annerita (pale, tavola della bocca)."""
        ex0 = extra
        def ex(P, N, c):
            if ex0: c = ex0(P, N, c)
            if lucido: c = mix(c * 0.85, np.full(len(P), 0.3 * lucido), c * 1.2 + 0.02)
            return c
        return LG.pezzo(nome, bm, voxel, asse, posa=posa, spigoli=spigoli, extra=con_farina(posa, ex), **k)

    def c_ferro(seme, ruggine=0.4):
        def f(P, N, k):
            n = LG.rumore(P, 40, n=4, seme=seme); c = np.repeat(SC_(FERRO)[None], len(P), 0) * (1 + 0.12 * n)[:, None]
            c = LG.mescola(c, np.clip(-k * 4, 0, 1), SC_(FERRO_C), 0.6)
            return LG.mescola(c, np.clip(k * 5, 0, 1) * smooth(-0.2, 0.6, LG.rumore(P, 18, n=4, seme=seme + 1)), SC_(RUGGINE), ruggine * (0.6 + 0.4 * USURA))
        return f
    def ferro(nome, bm, posa=None, seme=0, ruggine=0.35):
        return solido(LG, nome, bm, 0, c_ferro(SEME + seme, ruggine), m_ferro, posa=posa)

    def giro_bm(contorno, lati=48, a0=0.0, a1=2 * math.pi):
        pieno = abs((a1 - a0) - 2 * math.pi) < 1e-6
        n = lati if pieno else max(3, int(lati * (a1 - a0) / (2 * math.pi)) + 1)
        aa = np.linspace(a0, a1, n, endpoint=not pieno); bm = bmesh.new(); m = len(contorno)
        V = [[bm.verts.new((r * math.cos(a), r * math.sin(a), z)) for (r, z) in contorno] for a in aa]
        for i in range(n if pieno else n - 1):
            A, B = V[i], V[(i + 1) % n]
            for j in range(m): bm.faces.new((A[j], A[(j + 1) % m], B[(j + 1) % m], B[j]))
        if not pieno: bm.faces.new(list(reversed(V[0]))); bm.faces.new(V[-1])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm
    anello_rz = lambda r0, r1, z0, z1: [(r0, z0), (r1, z0), (r1, z1), (r0, z1)]

    # ------------------------------------------------------------------ dove sta il forno
    if tipo == "bocca_nel_muro_cupola_fuori":
        CY = 0.35 + RE                                                    # camera dietro il muro, fuori dalla bottega
        YB = 0.0                                                          # piano della bocca (filo interno del muro)
        T_MURO = 0.5
    else:
        CY = -RE - 0.02                                                   # cupola addossata al muro
        YB = CY - RE - 0.08                                               # filo della bocca (davanti al collare)
        T_MURO = 0.0
    XB = 0.0
    LARGO = None
    FONDO = abs(YB) + LPala + 1.6

    # mascherina dell'arco della bocca su una griglia (U, V) con l'origine a sinistra in basso della faccia
    def arco_bocca(U, V, u0, v0, w=BW, h=BH):
        c = U - u0
        if bocca == "arco_a_tutto_sesto": r = w / 2; top = v0 + h - r + np.sqrt(np.clip(r * r - c * c, 0, None))
        elif bocca == "arco_ribassato":
            r = (w * w / 4 + (0.3 * h) ** 2) / (2 * 0.3 * h); top = v0 + h - 0.3 * h - (r - 0.3 * h) + np.sqrt(np.clip(r * r - c * c, 0, None))
        else: top = np.full(U.shape, v0 + h)
        return (np.abs(c) < w / 2) & (V > v0) & (V < top)

    # ------------------------------------------------------------------ fuliggine sopra la bocca: ventaglio che sale, più nero sul bordo dell'arco
    ful = {"cappa_sopra_la_bocca": 0.45, "foro_sopra_la_bocca": 0.65, "nessuna": 0.9}[cappa]
    def fuliggine_bocca(X, Z, col, xb, zb):
        """X, Z in metri nel piano della faccia; xb, zb centro alto della bocca."""
        dz = Z - zb; larg = BW * 0.5 + np.clip(dz, 0, None) * 0.55
        s = smooth(-0.06, 0.12, dz) * smooth(larg + 0.12, larg - 0.15, np.abs(X - xb)) * (1 - 0.55 * smooth(0.0, 1.4, dz)) * ful
        # niente nuvole di rumore (sembrano chiazze di vernice) né righe regolari (sembra lamiera): sfumatura continua
        s = np.clip(s, 0, 0.9)
        # la fuliggine scurisce la pietra senza coprirla: resta la trama dei conci, più nera nei giunti e nei sottosquadri
        lingua = smooth(0.2, 0.0, dz) * smooth(BW * 0.55, BW * 0.3, np.abs(X - xb)) * (dz > -0.01) * ful       # lingua nera appena sopra la bocca
        return annerisci(col, np.clip(s + 0.5 * lingua, 0, 0.92))

    # ------------------------------------------------------------------ crepe a raggiera e rattoppi (casi reali: le crepe partono dalla bocca)
    g_cr = np.random.default_rng(SEME + 31)
    CREPE = [(g_cr.uniform(-0.9, 0.9), g_cr.uniform(0.5, 1.0), g_cr.uniform(0, 6.28)) for _ in range(int(g_cr.integers(4, 8)))] if "crepe_a_raggiera_sulla_cupola" in segni else []
    TOPPE = [(g_cr.uniform(-1.1, 1.1), g_cr.uniform(0.25, 0.75), g_cr.uniform(0.12, 0.25)) for _ in range(int(g_cr.integers(1, 3)))] if "rattoppo_d_argilla_fresca" in segni else []
    def segni_cupola(U, V, dep, col, r, Lv):
        """Sulla griglia della cupola (U lungo il parallelo, V lungo il meridiano): crepe che partono dalla bocca (angolo -π/2)
        e corrono verso l'alto ramificandosi; toppe d'argilla fresca più chiare, a bordo irregolare, un po' in rilievo."""
        t = V / Lv; a = (U - math.pi * r) / (r * np.maximum(np.cos(t * math.pi / 2), 1e-3))
        for (da, lung, ph) in CREPE:
            # la crepa parte vicino alla bocca e sale piegando: a(t) = da*0,35 + curva
            a_c = da * 0.35 + 0.25 * da * t + 0.06 * np.sin(t * 9 + ph)
            d = np.abs(a - a_c) * r * np.cos(t * math.pi / 2)
            m = smooth(0.006, 0.0, d) * (t < lung) * smooth(0.02, 0.08, t)
            dep = dep - 0.006 * m; col = col * (1 - 0.7 * m)[..., None]
            # bordo della crepa appena sollevato e chiaro (argilla che si apre)
            mb = smooth(0.016, 0.006, d) * (1 - m) * (t < lung) * smooth(0.02, 0.08, t)
            dep = dep + 0.0015 * mb; col = col * (1 + 0.12 * mb)[..., None]
        for (xa, tv, rad) in TOPPE:
            d = np.hypot((a - xa) * r * np.cos(t * math.pi / 2), (t - tv) * Lv)
            bordo = rad * (1 + 0.25 * np.sin(np.arctan2(t - tv, a - xa) * 5 + xa * 7))
            m = smooth(bordo, bordo * 0.8, d)
            dep = dep + 0.008 * m; col = col * (1 - m)[..., None] + SC_(TINTE["argilla_fresca"]) * m[..., None] * (0.92 + 0.08 * vrum(U.shape, 6, SEME + 17))[..., None]
        return dep, col

    LvC = math.pi / 2 * max(RE, HCm + SP); Lv = LvC
    def fuliggine_cupola(U, V, d, c):
        """Sulla cupola in vista: il fumo esce dalla bocca e lecca il dorso sopra la bocca (verso l'alto)."""
        t = V / LvC; a = (U - math.pi * RE) / (RE * np.maximum(np.cos(t * math.pi / 2), 1e-3))
        s = smooth(0.7, 0.0, np.abs(a) / (0.45 + 0.6 * t)) * smooth(0.0, 0.15, t) * (1 - 0.6 * t) * ful * 0.8
        return d, annerisci(c, np.clip(s, 0, 0.85))

    # ------------------------------------------------------------------ basamento, cupola, collare
    MURO_DIETRO_FORI = []                                                 # buchi nel muro di fondo (bocca nel muro, canna)
    if tipo != "bocca_nel_muro_cupola_fuori":
        WB = 2 * RE + 0.16; DB = abs(YB) + 0.0                            # basamento sotto la camera e sotto il collare
        hl = min(ZP * 0.72, 0.62); wl = min(WB * 0.55, 0.95)              # legnaia ad arco sotto il piano
        def msk_base(U, V):
            if sotto == "pieno": return None
            if sotto == "ceneraio_piccolo":
                c = U - WB / 2; return ~((np.abs(c) < 0.22) & (V > 0.18) & (V < 0.18 + 0.26))
            c = U - WB / 2; top = hl - wl / 2 + np.sqrt(np.clip((wl / 2) ** 2 - c * c, 0, None)); return ~((np.abs(c) < wl / 2) & (V < top))
        hbase = ZP if tipo == "cupola_addossata" else ZP + HCm + SP + 0.12
        # faccia davanti del basamento (o della cassa), con la bocca se è la cassa
        U, V, dep, col = MU.superficie(tipo_base, WB, hbase, SEME + 40, du=0.008)
        m_ = msk_base(U, V)
        if tipo == "cupola_in_cassa_di_muratura":
            mb_ = ~arco_bocca(U, V, WB / 2, ZP); m_ = mb_ if m_ is None else (m_ & mb_)
            col = fuliggine_bocca(U, V, col, WB / 2, ZP + BH)
        col = col * (1 - 0.15 * smooth(0.25, 0.0, V))[..., None]       # piede sporco
        lastra("basamento_davanti", U, V, dep, col, piazza((-WB / 2, YB, 0), (1, 0, 0), (0, 0, 1), (0, -1, 0)), 0.15, maschera=m_, ruvido=0.88)
        MU.faccia_piana("basamento_sx", tipo_base, (-WB / 2, -0.001, 0), (0, -1, 0), (0, 0, 1), (-1, 0, 0), DB, hbase, SEME + 41)
        MU.faccia_piana("basamento_dx", tipo_base, (WB / 2, YB, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0), DB, hbase, SEME + 42)
        if tipo == "cupola_addossata":
            # piano davanti alla bocca (sporgenza del basamento fra il collare e il filo)
            MU.faccia_piana("basamento_sopra", "lastra_pietra", (-WB / 2, YB, ZP), (1, 0, 0), (0, 1, 0), (0, 0, 1), WB, abs(YB) - 0.001, SEME + 43,
                            extra=lambda U, V, d, c: (d, c * (1 - 0.35 * smooth(0.5, 0.0, V) * smooth(BW, 0.0, np.abs(U - WB / 2)))[..., None]))
        else:
            # cassa: piano sopra (si posano i pani a raffreddare) e fianchi alti
            MU.faccia_piana("cassa_sopra", "lastra_pietra", (-WB / 2, YB, hbase), (1, 0, 0), (0, 1, 0), (0, 0, 1), WB, abs(YB) - 0.001, SEME + 44,
                            extra=lambda U, V, d, c: (d, mix(c.reshape(-1, 3), np.full(c.size // 3, 0.0), FARINA).reshape(c.shape)))
        if sotto != "pieno":                                              # dentro della legnaia: fondo e volta scuri
            prof = min(abs(YB) * 0.7, 1.0)
            if sotto == "legnaia_ad_arco":
                MU.faccia_piana("legnaia_fondo", tipo_base, (-wl / 2, YB + prof, 0), (1, 0, 0), (0, 0, 1), (0, -1, 0), wl, hl + 0.02, SEME + 45,
                                extra=lambda U, V, d, c: (d, c * 0.45))
                bm = giro_bm([(wl / 2, 0.0), (wl / 2 + 0.01, 0.0), (wl / 2 + 0.01, prof), (wl / 2, prof)], 32, 0, math.pi)
                solido(LG, "legnaia_volta", bm, 0, lambda P, N, k: np.repeat(SC_(MU.PI["tinte"][0])[None], len(P), 0) * 0.4, m_pietra,
                       posa=lambda P: ruota(P, "x", -math.pi / 2) + [0, YB, hl - wl / 2])
                for s in (-1, 1):
                    MU.faccia_piana(f"legnaia_spalla_{s}", tipo_base, (s * wl / 2, YB + (prof if s < 0 else 0), 0), (0, -s, 0) if s < 0 else (0, 1, 0), (0, 0, 1), (-s, 0, 0), prof, hl - wl / 2, SEME + 46 + s,
                                    extra=lambda U, V, d, c: (d, c * 0.55))
            else:
                MU.faccia_piana("ceneraio_fondo", tipo_base, (-0.22, YB + 0.35, 0.18), (1, 0, 0), (0, 0, 1), (0, -1, 0), 0.44, 0.26, SEME + 47, extra=lambda U, V, d, c: (d, c * 0.3))
                MU.faccia_piana("ceneraio_piano", "terra", (-0.22, YB, 0.181), (1, 0, 0), (0, 1, 0), (0, 0, 1), 0.44, 0.35, SEME + 48,
                                extra=lambda U, V, d, c: (d + 0.015 * smooth(0.3, 0.0, V), c * 0 + CENERE * (0.85 + 0.15 * vrum(U.shape, 8, SEME + 49))[..., None]))
        # cupola: fuori (in vista) e dentro (nera di fumo, vista dalla bocca)
        if tipo == "cupola_addossata":
            o = MU.cupola("cupola", tipo_s, 0.0, CY, ZP, RE, HCm + SP, SEME + 50, du=0.01, ful=0.0,
                          extra=lambda U, V, d, c: segni_cupola(U, V, *(fuliggine_cupola(U, V, d, c)), RE, Lv), bocca=(-math.pi / 2, BW / 2 / RE + 0.02, BH + 0.02))
        # collare: faccia ad arco davanti alla cupola che porta la bocca (spessa quanto la galleria della bocca)
        if tipo == "cupola_addossata":
            WC, HCc = BW + 0.7, BH + 0.45
            U, V, dep, col = MU.superficie(tipo_base if cupola != "argilla" else "argilla", WC, HCc, SEME + 51, du=0.008)
            col = fuliggine_bocca(U, V, col, WC / 2, BH)
            if "bocca_sbrecciata" in segni:                               # sbrecciature sull'arco: incavi chiari a scaglia, non macchie
                for j in range(int(rr.integers(3, 6))):
                    uu = WC / 2 + rr.uniform(-BW / 2, BW / 2); vv = BH * rr.uniform(0.6, 1.05); rs = rr.uniform(0.025, 0.05)
                    m = smooth(rs, rs * 0.6, np.hypot(U - uu, (V - vv) * 1.3)); dep = dep - 0.012 * m; col = col * (1 - m)[..., None] + SC_(TINTE["coccio_vivo"]) * m[..., None]
            lastra("collare", U, V, dep, col, piazza((-WC / 2, YB + 0.0, ZP), (1, 0, 0), (0, 0, 1), (0, -1, 0)), 0.15, maschera=~arco_bocca(U, V, WC / 2, 0.0), ruvido=0.88)
            zc_top = ZP + HCc
            # cimasa: lastra di pietra sopra il collare (copre il giunto col dorso della cupola)
            bm = trave(WC + 0.1, CY - RE * 0.75 - YB + 0.06, 0.07, centrata=True)
            solido(LG, "collare_cimasa", bm, 0.008, lambda P, N, k: mix(np.repeat(SC_(MU.PI["tinte"][0])[None], len(P), 0) * (1 + 0.15 * LG.rumore(P, 20, 3, 62))[:, None] * 0.8,
                                                                     np.clip(-k * 8, 0, 1) * 0.5, SC_(MU.PI["tinte"][0]) * 1.2), m_pietra,
                   posa=posa_rt(0, (0, (YB + CY - RE * 0.75) / 2 - 0.03, zc_top + 0.035)), spigoli=0.004, seme=SEME + 62)
            MU.faccia_piana("collare_sopra", tipo_base if cupola != "argilla" else "argilla", (-WC / 2, YB, zc_top), (1, 0, 0), (0, 1, 0), (0, 0, 1), WC, CY - RE * 0.75 - YB, SEME + 52)
            for s in (-1, 1):
                MU.faccia_piana(f"collare_fianco_{s}", tipo_base if cupola != "argilla" else "argilla", (s * WC / 2, YB if s > 0 else CY - RE * 0.75, ZP),
                                (0, 1, 0) if s > 0 else (0, -1, 0), (0, 0, 1), (s, 0, 0), CY - RE * 0.75 - YB, HCc, SEME + 53 + s)
        # galleria della bocca (dal filo alla camera): fianchi e volta, neri di fumo
        gal0, gal1 = YB, CY - RC * 0.92
        for s in (-1, 1):
            MU.faccia_piana(f"bocca_fianco_{s}", "mattoni", (s * BW / 2, gal1 if s < 0 else gal0, ZP), (0, -1, 0) if s < 0 else (0, 1, 0), (0, 0, 1), (-s, 0, 0), gal1 - gal0, BH, SEME + 55 + s,
                            extra=lambda U, V, d, c: (d, c * 0.25))
        MU.faccia_piana("bocca_volta", "mattoni", (-BW / 2, gal1, ZP + BH), (1, 0, 0), (0, -1, 0), (0, 0, -1), BW, gal1 - gal0, SEME + 57, extra=lambda U, V, d, c: (d, c * 0.18))
    else:
        # bocca nel muro: davanti solo un basamento basso col davanzale, la legnaia; la camera sta dietro il muro
        WB = BW + 1.1; DB = 0.42; hbase = ZP
        def msk_b(U, V):
            if sotto != "legnaia_ad_arco": return None
            c = U - WB / 2; wl = WB * 0.6; hl = min(ZP * 0.72, 0.6)
            return ~((np.abs(c) < wl / 2) & (V < hl - wl / 2 + np.sqrt(np.clip((wl / 2) ** 2 - c * c, 0, None))))
        U, V, dep, col = MU.superficie(tipo_base, WB, hbase, SEME + 40, du=0.008)
        lastra("basamento_davanti", U, V, dep, col, piazza((-WB / 2, -DB, 0), (1, 0, 0), (0, 0, 1), (0, -1, 0)), 0.15, maschera=msk_b(U, V), ruvido=0.88)
        for s in (-1, 1):
            MU.faccia_piana(f"basamento_fianco_{s}", tipo_base, (s * WB / 2, -0.001 if s < 0 else -DB, 0), (0, -1, 0) if s < 0 else (0, 1, 0), (0, 0, 1), (s, 0, 0), DB, hbase, SEME + 41 + s)
        MU.faccia_piana("basamento_sopra", "lastra_pietra", (-WB / 2, -DB, ZP), (1, 0, 0), (0, 1, 0), (0, 0, 1), WB, DB, SEME + 43)
        if sotto == "legnaia_ad_arco":
            wl = WB * 0.6; hl = min(ZP * 0.72, 0.6)
            MU.faccia_piana("legnaia_fondo", tipo_base, (-wl / 2, -0.01, 0), (1, 0, 0), (0, 0, 1), (0, -1, 0), wl, hl, SEME + 45, extra=lambda U, V, d, c: (d, c * 0.45))
        MURO_DIETRO_FORI.append(("bocca", XB, ZP))
        gal0, gal1 = 0.0, CY - RC * 0.92
        for s in (-1, 1):
            MU.faccia_piana(f"bocca_fianco_{s}", "mattoni", (s * BW / 2, gal1 if s < 0 else gal0, ZP), (0, -1, 0) if s < 0 else (0, 1, 0), (0, 0, 1), (-s, 0, 0), gal1 - gal0, BH, SEME + 55 + s,
                            extra=lambda U, V, d, c: (d, c * 0.25))
        MU.faccia_piana("bocca_volta", "mattoni", (-BW / 2, gal1, ZP + BH), (1, 0, 0), (0, -1, 0), (0, 0, -1), BW, gal1 - gal0, SEME + 57, extra=lambda U, V, d, c: (d, c * 0.18))
    # camera: piano di cottura in mattoni e volta interna nera (si vede dalla bocca)
    MU.faccia_piana("piano_di_cottura", "mattoni", (-RC, CY - RC, ZP + 0.001), (1, 0, 0), (0, 1, 0), (0, 0, 1), DC, DC, SEME + 58,
                    extra=lambda U, V, d, c: (d, mix(c.reshape(-1, 3) * 0.55, np.full(c.size // 3, 0.5 if dentro in ("fuoco_acceso", "braci_spinte_di_lato") else 0.25), CENERE).reshape(c.shape)))
    MU.cupola("camera_volta", "mattoni", 0.0, CY, ZP, RC, HCm, SEME + 59, du=0.012, ful=0.95, bocca=(-math.pi / 2, BW / 2 / RC + 0.02, BH + 0.01))
    MU.faccia_piana("piano_galleria", "mattoni", (-BW / 2, YB, ZP + 0.002), (1, 0, 0), (0, 1, 0), (0, 0, 1), BW, gal1 - YB + 0.05, SEME + 60,
                    extra=lambda U, V, d, c: (d, c * (0.6 - 0.25 * smooth(0, 0.4, V))[..., None] * (1 - 0.3 * ("piano_davanti_consumato" in segni) * smooth(0.25, 0.0, V) * smooth(BW * 0.4, 0, np.abs(U - BW / 2)))[..., None]))
    # davanzale di pietra sotto la bocca (si appoggia la pala)
    dav_y = YB if tipo != "bocca_nel_muro_cupola_fuori" else -DB
    bm = trave(BW + 0.5, 0.26, 0.07, centrata=True)
    solido(LG, "davanzale", bm, 0.008, lambda P, N, k: mix(np.repeat(SC_(MU.PI["tinte"][0])[None], len(P), 0) * (1 + 0.15 * LG.rumore(P, 20, 3, 61))[:, None],
                                                          np.clip(-k * 8, 0, 1) * 0.5, SC_(MU.PI["tinte"][0]) * 1.3), m_pietra,
           posa=posa_rt(0, (XB, dav_y - 0.08, ZP - 0.035)), spigoli=0.004, seme=SEME + 61)

    # ------------------------------------------------------------------ fumo: cappa e canna, o foro, o niente
    CANNA = None
    zb_top = ZP + BH
    if cappa == "cappa_sopra_la_bocca":
        yf = dav_y - 0.42; yb_ = dav_y + 0.12 if tipo != "bocca_nel_muro_cupola_fuori" else 0.0
        z0, z1 = zb_top + 0.22, zb_top + 0.95; wa, wc = BW + 0.8, 0.5
        tm = "intonaco" if tipo_base != "mattoni" else "mattoni"
        p = lambda x, y, z: (x, y, z)
        MU.trapezio("cappa_davanti", tm, p(-wa / 2, yf, z0), p(wa / 2, yf, z0), p(wc / 2, yb_ - 0.45, z1), p(-wc / 2, yb_ - 0.45, z1), SEME + 70, ful=0.55)
        for s in (-1, 1):
            MU.trapezio(f"cappa_fianco_{s}", tm, p(s * wa / 2, yf if s > 0 else yb_, z0), p(s * wa / 2, yb_ if s > 0 else yf, z0),
                        p(s * wc / 2, yb_ if s > 0 else yb_ - 0.45, z1), p(s * wc / 2, yb_ - 0.45 if s > 0 else yb_, z1), SEME + 71 + s, ful=0.55)
        # bordo di legno della cappa (trave d'imposta) e canna su fino al tetto
        W("cappa_trave", trave(wa + 0.1, 0.12, 0.14, centrata=True), 0, posa=posa_rt(0, (0, yf + 0.03, z0 - 0.06)), spigoli=0.003,
          extra=lambda P, N, c: c * (1 - 0.6 * smooth(-0.07, 0.07, P[:, 2]))[:, None])
        if tipo != "bocca_nel_muro_cupola_fuori":
            MU.scatola("canna", tm, wc, 0.45, ALTO - z1, (0, yb_ - 0.225, (z1 + ALTO) / 2), SEME + 75, ful=0.25, senza=("sotto", "sopra"))
            CANNA = {"x": 0.0, "y": round(yb_ - 0.225, 3), "larga": wc, "fonda": 0.45, "esce_z": ALTO, "nota": "la canna attraversa il tetto (edificio)"}
        else:
            CANNA = {"x": 0.0, "y": 0.2, "larga": wc, "fonda": 0.35, "nel_muro_da_z": round(z1, 2)}
            MURO_DIETRO_FORI.append(("canna", 0.0, z1))
    elif cappa == "foro_sopra_la_bocca":
        # sfiatatoio: foro quadro sopra la bocca che sale in una canna corta (nel collare o nel muro)
        zf = zb_top + 0.08
        if tipo == "cupola_addossata":
            MU.scatola("sfiatatoio", tipo_base, 0.32, 0.3, 0.9, (0, YB + 0.18, ZP + BH + 0.45 + 0.45), SEME + 76, ful=0.6, senza=("sotto",))
        CANNA = {"x": 0.0, "y": round(YB + 0.18, 3), "larga": 0.32, "fonda": 0.3, "corta": True}

    # ------------------------------------------------------------------ muro di fondo (con la bocca e la canna se sono nel muro)
    def fai_muro():
        U, V, dep, col = MU.superficie("intonaco" if rr.random() < 0.6 else "pietra_locale", LARGO, ALTO, SEME + 2, du=0.01)
        X = U + X0
        m = None
        for (k, x, z) in MURO_DIETRO_FORI:
            if k == "bocca":
                mb = ~arco_bocca(X, V, x, z); m = mb if m is None else (m & mb)
                col = fuliggine_bocca(X, V, col, x, z + BH)
        if tipo != "bocca_nel_muro_cupola_fuori":                           # fuliggine sul muro dietro la cupola, dal lato della canna
            s = smooth(ZP + HCm + SP - 0.3, ZP + HCm + SP + 0.4, V) * smooth(RE + 0.3, RE - 0.4, np.abs(X)) * ful * 0.35 * (1 - 0.6 * smooth(ZP + 1, ALTO, V))
            col = col * (1 - s)[..., None] + lin([0.05, 0.045, 0.04]) * s[..., None]
        lastra("muro_di_fondo", U, V, dep, col, piazza((X0, 0.0, 0.0), (1, 0, 0), (0, 0, 1), (0, -1, 0)), 0.15, maschera=m, ruvido=0.88)

    LARGO = WB + 5.6; X0 = -LARGO / 2                                      # posto per madia, rastrelliera e scaffale ai lati

    # ------------------------------------------------------------------ dentro la camera: fuoco, braci, pani
    def pezzetti(cx, cy, z, raggio, n, seme, acceso, cumulo):
        g = np.random.default_rng(seme); car, bra = [], []
        for k in range(n):
            a = g.uniform(0, 2 * math.pi); d = raggio * math.sqrt(g.random()); zz = z + cumulo * max(0, 1 - d / raggio) * g.uniform(0.3, 1.0)
            bm = sasso(g.uniform(0.015, 0.035), seme + k, (1.4, 1.0, 0.7), sub=1)
            calda = g.random() < acceso * (1 - d / raggio) ** 0.5
            if calda:
                col = lambda P, N, kk, s=seme + k: mix(SC_(TINTE["brace_rossa"])[None].repeat(len(P), 0), 0.5 + 0.5 * LG.rumore(P, 60, 3, s), SC_(TINTE["brace_gialla"]))
                bra.append(solido(LG, f"brace_{seme}_{k}", bm, 0, col, m_brace, posa=posa_rt(g.uniform(0, 6), (cx + d * math.cos(a), cy + d * math.sin(a), zz))))
            else:
                col = lambda P, N, kk, s=seme + k: np.repeat(SC_(TINTE["carbone"])[None], len(P), 0) * (1 + 0.25 * LG.rumore(P, 80, 3, s))[:, None]
                car.append(solido(LG, f"carbone_{seme}_{k}", bm, 0, col, m_pietra, posa=posa_rt(g.uniform(0, 6), (cx + d * math.cos(a), cy + d * math.sin(a), zz))))
        unisci_maglie(car, f"carboni_{seme}"); unisci_maglie(bra, f"braci_{seme}")

    def ciocco(nome, L, r, posa, seme, bruciato=0.0):
        """Ciocco spaccato: sezione a spicchio con la corteccia sul dorso, il legno chiaro sulle facce di spacco."""
        a0 = rr.uniform(math.pi / 2, math.pi); r = r * 1.45; pts = [(0.0, 0.0)] + [(r * math.cos(t), r * math.sin(t)) for t in np.linspace(-a0 / 2, a0 / 2, 9)]
        bm = LG.prisma(pts, 0.0, L)
        def ex(P, N, c):
            rho = np.hypot(P[:, 0], P[:, 1]); cort = smooth(r * 0.85, r * 0.97, rho)
            c = mix(c, cort, SC_(TINTE["corteccia"]) * (0.8 + 0.3 * (np.sin(P[:, 2] * 90 + P[:, 1] * 40) > 0.2))[:, None].mean() )
            if bruciato: c = mix(c, np.full(len(P), bruciato) * smooth(0.0, 0.6, LG.rumore(P, 8, 3, seme)), SC_(TINTE["carbone"]))
            return c
        return W(nome, bm, 2, posa=posa, voxel=0.006, spigoli=0.004, extra=ex)

    YF = CY - RC * 0.35                                                   # il fuoco si accende nella metà verso la bocca, poi si spinge di lato
    if dentro == "fuoco_acceso":
        for j in range(5):
            ciocco(f"ciocco_nel_fuoco_{j}", rr.uniform(0.35, 0.55), rr.uniform(0.04, 0.06), posa_rt(rr.uniform(0, 6.28), (rr.normal(0, 0.15), YF + rr.normal(0, 0.12), ZP + 0.04 + 0.05 * (j % 2)), ang_y=math.pi / 2 + rr.normal(0, 0.2)),
                   SEME + 90 + j, bruciato=0.8)
        pezzetti(0.0, YF, ZP + 0.01, RC * 0.4, 80, SEME + 100, 0.7, 0.1)
        for k in range(9):
            # lingua di fiamma: tornita, poi piegata e attorcigliata (come le fiamme vere che lambiscono la volta verso la bocca)
            hf, rf = rr.uniform(0.16, 0.34), rr.uniform(0.035, 0.07); ph = rr.uniform(0, 6.28)
            bm = LG.tornio([(z * hf, rf * (1 - z) ** 0.8 * (1 + 0.25 * math.sin(z * 9 + ph))) for z in np.linspace(0, 1, 12)], 12)
            def loc_f(P, N, hf=hf, ph=ph):
                z = np.clip(P[:, 2] / hf, 0, 1)
                P[:, 0] += 0.05 * np.sin(z * 5 + ph) * z; P[:, 1] -= 0.06 * z * z
                return P
            colf = lambda P, N, kk, hf=hf: mix(SC_(TINTE["fiamma_base"])[None].repeat(len(P), 0), smooth(0.1 * hf, 0.85 * hf, P[:, 2]), SC_(TINTE["fiamma_punta"]))
            solido(LG, f"fiamma_{k}", bm, 0, colf, materiale_vertici(LG, f"fiamma{k}", None, 1.0, 0, 1.6),
                   posa=posa_rt(rr.uniform(0, 6), (rr.normal(0, 0.12), YF + rr.normal(0, 0.1), ZP + 0.05)), locale=loc_f)
        bpy.ops.object.light_add(type="POINT", location=(0, YF - 0.1, ZP + 0.25)); L_ = bpy.context.active_object; L_.data.energy = 160; L_.data.color = (1.0, 0.5, 0.2)
    elif dentro == "braci_spinte_di_lato":
        s_ = rr.choice([-1, 1])
        pezzetti(s_ * RC * 0.5, CY + RC * 0.1, ZP + 0.01, RC * 0.35, 90, SEME + 101, 0.75, 0.14)
        bpy.ops.object.light_add(type="POINT", location=(s_ * RC * 0.4, CY, ZP + 0.2)); L_ = bpy.context.active_object; L_.data.energy = 70; L_.data.color = (1.0, 0.4, 0.15)

    def pagnotta(nome, r, h, posa, seme, cotto=1.0, taglio="croce", forma="tonda"):
        """Pane tondo (o lungo): calotta schiacciata col fondo piatto, tagli sul dorso che si aprono (crosta più chiara nel taglio),
        crosta più scura in cima, farina nei solchi; cotto=0 è pasta cruda (chiara, opaca)."""
        prof = [(0.0, 0.0), (r * 0.92, 0.0)] + [(r * math.cos(t) * (1 + 0.04 * math.sin(t * 3)), h * math.sin(t)) for t in np.linspace(0.12, math.pi / 2, 10)][:-1] + [(0.0, h)]
        bm = giro_bm(prof, 40)
        g = np.random.default_rng(seme); fa = g.uniform(0, 6.28)
        def taglio_d(P):
            x, y = ruota(P, "z", fa)[:, 0], ruota(P, "z", fa)[:, 1]
            if taglio == "croce": d = np.minimum(np.abs(x), np.abs(y))
            elif taglio == "tre_tagli": d = np.min([np.abs(x - k * r * 0.45) for k in (-1, 0, 1)], 0)
            else: d = np.abs(np.hypot(x, y) - r * 0.55)
            return d
        def locale(P, N):
            if forma == "lunga": P[:, 0] *= 1.7
            d = taglio_d(P); top = smooth(h * 0.45, h * 0.8, P[:, 2])
            P[:, 2] -= 0.012 * smooth(0.012, 0.0, d) * top
            P = P + N * (0.004 * LG.rumore(P, 18, 3, seme))[:, None]
            return P
        base = SC_(TINTE["crosta"]) if cotto else SC_(TINTE["pasta"])
        def col(P, N, k):
            c = np.repeat(base[None], len(P), 0) * (1 + 0.08 * LG.rumore(P, 25, 3, seme + 1))[:, None]
            if cotto:
                c = mix(c, smooth(h * 0.3, h * 0.95, P[:, 2]) * 0.7, SC_(TINTE["crosta_scura"]))
                c = mix(c, smooth(0.01, 0.0, taglio_d(P)) * smooth(h * 0.4, h * 0.8, P[:, 2]), SC_(TINTE["mollica_aperta"]))
                c = mix(c, smooth(h * 0.15, 0.0, P[:, 2]) * 0.5, SC_(TINTE["pasta"]))
            c = mix(c, np.clip(k * 8, 0, 1) * 0.6 + 0.1, FARINA)
            return c
        return solido(LG, nome, bm, 0.004, col, m_pane, posa=posa, locale=locale)

    if dentro == "pani_che_cuociono":
        n = 0; g = np.random.default_rng(SEME + 110)
        for i in range(-3, 4):
            for j in range(-3, 4):
                x, y = i * 0.25 + g.normal(0, 0.02), CY + j * 0.25 + g.normal(0, 0.02)
                if math.hypot(x, y - CY) < RC - 0.15 and n < 30:
                    pagnotta(f"pane_in_forno_{n}", g.uniform(0.09, 0.11), g.uniform(0.07, 0.09), posa_rt(0, (x, y, ZP + 0.002)), SEME + 111 + n, cotto=1.0, taglio=["croce", "tre_tagli", "anello"][n % 3]); n += 1

    # chiusura della bocca: appoggiata alla bocca (pani dentro o freddo) o di lato a terra (fuoco acceso, aperta)
    chiusa = dentro in ("pani_che_cuociono",) or (dentro == "freddo_e_pulito" and chiusura != "aperta")
    pc = (XB, dav_y - 0.01, ZP + 0.01) if chiusa else (BW / 2 + 0.55, dav_y - 0.12, 0.0)
    ang_c = -0.12 if chiusa else -0.25
    if chiusura == "lastra_di_pietra_appoggiata" or (chiusura == "aperta" and dentro == "fuoco_acceso" and rr.random() < 0.5):
        gl = np.random.default_rng(SEME + 119)                            # lastra spaccata a mano: contorno irregolare, spessa 5 cm
        cont = [(-BW / 2 - 0.06, 0.0), (0.0, -0.01), (BW / 2 + 0.06, 0.0), (BW / 2 + 0.05 + gl.normal(0, 0.012), BH * 0.5), (BW / 2 + 0.03, BH + 0.08),
                (gl.normal(0, 0.05), BH + 0.1 + gl.normal(0, 0.015)), (-BW / 2 - 0.05, BH + 0.1), (-BW / 2 - 0.07 + gl.normal(0, 0.012), BH * 0.45)]
        bm = LG.prisma(cont, -0.025, 0.025)
        solido(LG, "chiusura_lastra", bm, 0.008, lambda P, N, k: mix(np.repeat(SC_(MU.PI["tinte"][0])[None], len(P), 0) * (1 + 0.08 * LG.rumore(P, 40, 2, 3))[:, None],
                                                                   smooth(0.0, BH, P[:, 1]) * 0.4, SC_([0.05, 0.045, 0.04])) * (1 + 0.1 * LG.rumore(P, 6, 3, 4))[:, None], m_pietra,
               posa=lambda P: ruota(ruota(P, "x", math.pi / 2), "x", ang_c) + pc, spigoli=0.004, seme=SEME + 120)
    elif chiusura == "sportello_di_ferro":
        bm = LG.prisma([(-BW / 2 - 0.04, 0.0), (BW / 2 + 0.04, 0.0), (BW / 2 + 0.04, BH * 0.7), (0, BH + 0.05), (-BW / 2 - 0.04, BH * 0.7)], -0.006, 0.006)
        ferro("chiusura_sportello", bm, posa=lambda P: ruota(ruota(P, "x", math.pi / 2), "x", ang_c) + pc, seme=121, ruggine=0.5)
        ferro("chiusura_maniglia", tubo([[-0.08, -0.01, BH * 0.45], [-0.08, -0.06, BH * 0.45], [0.08, -0.06, BH * 0.45], [0.08, -0.01, BH * 0.45]], 0.009, 6),
              posa=lambda P: ruota(P, "x", ang_c) + pc, seme=122)
    elif chiusura == "tavola_di_legno":
        for j in range(3):
            w = (BW + 0.1) / 3
            W(f"chiusura_asse_{j}", trave(BH + 0.06, w - 0.006, 0.025, x0=0.0), 0,
              posa=lambda P, j=j, w=w: ruota(ruota(ruota(P, "y", -math.pi / 2), "x", 0.0) + [-(BW + 0.1) / 2 + (j + 0.5) * w, 0, 0], "x", ang_c) + pc,
              extra=lambda P, N, c: mix(c, smooth(BH * 0.4, 0.0, P[:, 0]) * 0.8, SC_(TINTE["carbone"])), spigoli=0.003)
        W("chiusura_manico", trave(0.25, 0.04, 0.04, centrata=True), 0, posa=lambda P: ruota(P, "x", ang_c) + pc + [0, -0.04, BH * 0.5], spigoli=0.002, lucido=1.0)

    # ------------------------------------------------------------------ madia
    xm_side = -1 if rr.random() < 0.5 else 1
    XM = xm_side * (WB / 2 + 1.3); YM = min(-0.45, YB * 0.55)
    if madia == "madia_a_cassa_con_coperchio":
        Lm, Wm, Hm, hgam = rr.uniform(1.3, 1.8), rr.uniform(0.55, 0.7), 0.38, rr.uniform(0.42, 0.52)
        for i, (dx, dy) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):   # gambe divaricate un poco
            a = np.array([XM + dx * (Lm / 2 - 0.02), YM + dy * (Wm / 2 - 0.02), 0.0]); b = np.array([XM + dx * (Lm / 2 - 0.08), YM + dy * (Wm / 2 - 0.08), hgam + 0.05])
            bm, ps = trave_fra(a, b, 0.07, 0.07); W(f"madia_gamba_{i}", bm, 0, posa=ps, spigoli=0.003)
        for s in (-1, 1):                                                 # sponde inclinate (la cassa si allarga in alto)
            for k, (lung, cx, cy, rot) in enumerate(((Lm, 0, s * Wm / 2, 0.0),)):
                W(f"madia_sponda_lunga_{s}", trave(Lm, 0.03, Hm, centrata=True), 0, posa=lambda P, s=s: ruota(P, "x", -s * 0.18) + [XM, YM + s * (Wm / 2 - 0.03), hgam + Hm / 2], spigoli=0.002)
            W(f"madia_testata_{s}", LG.prisma([(-Wm / 2 + 0.06, 0), (Wm / 2 - 0.06, 0), (Wm / 2 + 0.01, Hm), (-Wm / 2 - 0.01, Hm)], -0.018, 0.018), 0,
              posa=lambda P, s=s: ruota(ruota(P, "x", math.pi / 2), "z", math.pi / 2) + [XM + s * (Lm / 2 - 0.02), YM, hgam], spigoli=0.002)
        W("madia_fondo", trave(Lm - 0.04, Wm - 0.14, 0.03, centrata=True), 0, posa=posa_rt(0, (XM, YM, hgam + 0.015)), spigoli=0.002)
        # pasta che lievita dentro, infarinata, e il coperchio: mezzo aperto appoggiato al muro o chiuso coi pani sopra
        bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=30, y_segments=12, size=0.5)
        for v in bm.verts:
            x, y = v.co.x * (Lm - 0.12), v.co.y * (Wm - 0.12)
            v.co = (x, y, Hm * 0.55 + 0.06 * math.exp(-((x / (Lm * 0.3)) ** 2 + (y / (Wm * 0.35)) ** 2)) + 0.006 * math.sin(x * 23) * math.sin(y * 19))
        solido(LG, "pasta_nella_madia", bm, 0, lambda P, N, k: mix(np.repeat(SC_(TINTE["pasta"])[None], len(P), 0), smooth(0.03, 0.08, P[:, 2] - Hm * 0.55) * 0.0 + 0.3, FARINA), m_pane,
               posa=posa_rt(0, (XM, YM, hgam)))
        aperta = rr.random() < 0.6
        for j in range(3):
            w = (Wm + 0.08) / 3
            if aperta: ps = lambda P, j=j, w=w: ruota(ruota(P, "x", 0.0) + [0, -(Wm + 0.08) / 2 + (j + 0.5) * w, 0], "x", 1.35) + [XM, YM + Wm / 2 + 0.06, hgam + Hm + 0.02]
            else: ps = lambda P, j=j, w=w: P + [XM, YM - (Wm + 0.08) / 2 + (j + 0.5) * w, hgam + Hm + 0.012]
            W(f"madia_coperchio_{j}", trave(Lm + 0.06, w - 0.005, 0.024, centrata=True), 0, posa=ps, spigoli=0.002, lucido=0.6)
        MADIA_XY.append((XM, YM)); TAV = (XM, YM, hgam + Hm + 0.036, Lm, Wm) if not aperta else None
    elif madia == "madia_a_tronco_scavato":
        Lm, Wm = rr.uniform(1.2, 1.6), rr.uniform(0.45, 0.55); hc = 0.55
        prof = []
        bm = bmesh.new(); bmesh.ops.create_cylinder if False else None
        # sezione a U: mezzo tronco scavato, pareti spesse 4-5 cm (le teste restano piene, chiuse dal prisma)
        est = [(math.cos(t) * Wm / 2, math.sin(t) * Wm / 2 * 0.75) for t in np.linspace(math.pi, 2 * math.pi, 16)]
        den = [(math.cos(t) * (Wm / 2 - 0.045), math.sin(t) * (Wm / 2 * 0.75 - 0.05) + 0.0) for t in np.linspace(2 * math.pi, math.pi, 16)]
        bm = LG.prisma(est + den, -Lm / 2, Lm / 2)
        for sgn in (-1, 1):                                               # teste piene del tronco
            W(f"madia_testa_{sgn}", LG.prisma(est, -0.03, 0.03), 2, posa=lambda P, sgn=sgn: ruota(P, "y", math.pi / 2) + [XM + sgn * (Lm / 2 - 0.03), YM, hc + Wm * 0.37], spigoli=0.004)
        W("madia_tronco", bm, 2, posa=lambda P: ruota(ruota(P, "x", 0.0), "y", math.pi / 2) * [1, 1, 1] + [XM, YM, hc + Wm * 0.37], spigoli=0.006,
          locale=lambda P, N: P, extra=lambda P, N, c: mix(c, smooth(Wm * 0.42, Wm * 0.5, np.hypot(P[:, 0], P[:, 1])) * 0.8, SC_(TINTE["corteccia"])))
        for s in (-1, 1):
            for t in (-1, 1):
                a = np.array([XM + s * (Lm / 2 - 0.15) + t * 0.0, YM + t * 0.28, 0.0]); b = np.array([XM + s * (Lm / 2 - 0.15), YM, hc])
                bm, ps = trave_fra(a, b, 0.06, 0.06); W(f"madia_cavalletto_{s}_{t}", bm, 0, posa=ps, spigoli=0.003)
            W(f"madia_traversa_{s}", trave(0.2, 0.08, 0.08, centrata=True), 0, posa=posa_rt(math.pi / 2, (XM + s * (Lm / 2 - 0.15), YM, hc)), spigoli=0.003)
        bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=24, y_segments=10, size=0.5)
        for v in bm.verts:
            x, y = v.co.x * (Lm - 0.2), v.co.y * Wm * 0.65; v.co = (x, y, 0.05 * math.exp(-((x / (Lm * 0.3)) ** 2 + (y / (Wm * 0.3)) ** 2)))
        solido(LG, "pasta_nella_madia", bm, 0, lambda P, N, k: mix(np.repeat(SC_(TINTE["pasta"])[None], len(P), 0), np.full(len(P), 0.3), FARINA), m_pane,
               posa=posa_rt(0, (XM, YM, hc + Wm * 0.37 - 0.06)))
        MADIA_XY.append((XM, YM)); TAV = None
    elif madia == "tavola_su_cavalletti":
        Lm, Wm, Hm = rr.uniform(1.5, 2.0), rr.uniform(0.6, 0.75), 0.82
        for s in (-1, 1):
            xs = XM + s * (Lm / 2 - 0.25)
            for t in (-1, 1):
                a = np.array([xs + t * 0.18, YM, 0.0]); b = np.array([xs, YM, Hm - 0.08])
                bm, ps = trave_fra(a, b, 0.06, 0.06); W(f"cavalletto_{s}_{t}", bm, 0, posa=ps, spigoli=0.003)
            W(f"cavalletto_trave_{s}", trave(Wm - 0.1, 0.08, 0.07, centrata=True), 0, posa=posa_rt(math.pi / 2, (xs, YM, Hm - 0.06)), spigoli=0.003)
        for j in range(3):
            w = Wm / 3
            W(f"tavola_asse_{j}", trave(Lm, w - 0.005, 0.035, centrata=True), 0, posa=posa_rt(0, (XM, YM - Wm / 2 + (j + 0.5) * w, Hm)), spigoli=0.002, lucido=0.5)
        MADIA_XY.append((XM, YM)); TAV = (XM, YM, Hm + 0.018, Lm, Wm)
        for k in range(int(rr.integers(4, 8))):                            # palle di pasta che riposano
            pagnotta(f"pasta_formata_{k}", 0.075, 0.06, posa_rt(0, (XM - Lm / 2 + 0.2 + k * 0.2, YM + rr.normal(0, 0.1), Hm + 0.018)), SEME + 130 + k, cotto=0.0, taglio="anello")
    else:
        TAV = None

    # ------------------------------------------------------------------ pani fuori
    G = np.random.default_rng(SEME + 400)
    if "pani_tondi_sulla_tavola" in pani and TAV:
        x0, y0, z0, Lt, Wt = TAV; n = int(G.integers(5, 10))
        for k in range(n):
            pagnotta(f"pane_tavola_{k}", G.uniform(0.08, 0.11), G.uniform(0.06, 0.085), posa_rt(G.uniform(0, 6), (x0 - Lt / 2 + 0.15 + (k % 5) * (Lt - 0.3) / 4, y0 + (0.12 if k >= 5 else -0.12), z0)),
                     SEME + 140 + k, cotto=1.0, taglio=["croce", "tre_tagli", "anello"][k % 3], forma="lunga" if k % 4 == 3 else "tonda")
    SCAFF = None; RAST_ = "rastrelliera_a_muro" in attrezzi
    if "pagnotte_sullo_scaffale" in pani or "cestini_di_lievitazione" in pani:
        # scaffale a muro dall'altra parte: due ripiani su mensole, pani e cestini sopra
        xs = -xm_side * (WB / 2 + 1.0 + (1.6 if RAST_ else 0.0)); Ls_ = 1.3
        for k, zz in enumerate((1.05, 1.55)):
            W(f"scaffale_ripiano_{k}", trave(Ls_, 0.32, 0.03, centrata=True), 0, posa=posa_rt(0, (xs, -0.17, zz)), spigoli=0.002)
            for s in (-1, 1):
                W(f"scaffale_mensola_{k}_{s}", LG.prisma([(0, 0), (0.28, 0), (0.0, -0.22)], -0.02, 0.02), 0,
                  posa=lambda P, s=s, zz=zz: ruota(P, "x", math.pi / 2) * [1, 1, 1] + [xs + s * (Ls_ / 2 - 0.15), -0.0, zz - 0.015] + [0, 0, 0] if False else ruota(ruota(P, "x", math.pi / 2), "z", -math.pi / 2) + [xs + s * (Ls_ / 2 - 0.15), -0.01, zz - 0.015], spigoli=0.002)
        SCAFF = (xs, Ls_)
        if "pagnotte_sullo_scaffale" in pani:
            for k in range(int(G.integers(4, 7))):
                pagnotta(f"pane_scaffale_{k}", G.uniform(0.08, 0.1), G.uniform(0.06, 0.08), posa_rt(G.uniform(0, 6), (xs - Ls_ / 2 + 0.14 + k * 0.21, -0.17 + G.normal(0, 0.03), 1.55 + 0.015)), SEME + 160 + k)
        if "cestini_di_lievitazione" in pani:
            for k in range(int(G.integers(3, 6))):
                rc_, hc_ = 0.12, 0.08; cx = xs - Ls_ / 2 + 0.15 + k * 0.25
                # cestino di paglia a spirale (spire cucite): rilievo a spirale, pasta che affiora
                prof = [(rc_ * 0.6, 0.0), (rc_ * 0.6 + 0.01, 0.0)] + [(rc_ * 0.6 + (rc_ * 0.4) * t, hc_ * t) for t in np.linspace(0.1, 1, 6)] + [(rc_ - 0.012, hc_), (rc_ * 0.55, 0.012)]
                bm = giro_bm(prof, 36)
                solido(LG, f"cestino_{k}", bm, 0.004, lambda P, N, kk: np.repeat(SC_(TINTE["paglia"])[None], len(P), 0) * (0.8 + 0.25 * (np.sin(P[:, 2] * 2 * math.pi / 0.012 + np.arctan2(P[:, 1], P[:, 0]) * 0.3) > 0))[:, None],
                       m_fibra, posa=posa_rt(0, (cx, -0.17, 1.05 + 0.015)), locale=lambda P, N: P + N * (0.0025 * np.sin(P[:, 2] * 2 * math.pi / 0.012))[:, None])
                pagnotta(f"pasta_nel_cestino_{k}", rc_ - 0.015, 0.035, posa_rt(0, (cx, -0.17, 1.05 + 0.015 + hc_ - 0.03)), SEME + 170 + k, cotto=0.0, taglio="anello")
    if "focacce" in pani:
        zf_ = (hbase + 0.001) if tipo == "cupola_in_cassa_di_muratura" else ZP + 0.001
        yfc = YB + 0.25 if tipo == "cupola_in_cassa_di_muratura" else dav_y - 0.12
        for k in range(int(G.integers(2, 4))):
            pagnotta(f"focaccia_{k}", G.uniform(0.11, 0.14), 0.025, posa_rt(G.uniform(0, 6), ((k - 1) * 0.32 + (0.0 if tipo == "cupola_in_cassa_di_muratura" else BW), yfc, zf_)), SEME + 180 + k, taglio="anello")

    # ------------------------------------------------------------------ attrezzi: pale, tirabrace, spazzatoio, rastrelliera
    RAST = "rastrelliera_a_muro" in attrezzi
    def pala(nome, L, larga, lunga, posa, seme):
        """Pala da forno: manico tondo lungo, pala sottile che si assottiglia verso il bordo, bordo annerito e scheggiato."""
        W(nome + "_manico", LG.tornio([(0, 0.016), (L * 0.5, 0.018), (L, 0.02)], 10), 2, posa=lambda P: posa(P + [0, 0, 0]), voxel=0.004, spigoli=0.001, lucido=1.0)
        pts = [(-larga / 2, 0), (larga / 2, 0), (larga / 2 * 0.98, lunga * 0.9), (larga / 2 * 0.7, lunga), (-larga / 2 * 0.7, lunga), (-larga / 2 * 0.98, lunga * 0.9)]
        bm = LG.prisma(pts, -0.006, 0.006)
        W(nome + "_pala", bm, 1, posa=lambda P: posa(ruota(P, "x", math.pi / 2) * [1, 1, 1] + [0, 0, -lunga - 0.0] + [0, 0, 0]) if False else posa(ruota(P, "x", -math.pi / 2) + [0, 0, 0.02]),
          voxel=0.003, spigoli=0.002, extra=lambda P, N, c: mix(c, smooth(lunga * 0.75, lunga, P[:, 1]) * 0.85, SC_(TINTE["carbone"])),
          locale=lambda P, N: P * [1, 1, 1] - N * (0.003 * smooth(lunga * 0.6, lunga, P[:, 1]))[:, None])
    # posti: gli attrezzi lunghi stanno appoggiati accanto alla bocca, contro il fianco del forno se il forno è profondo
    # (non arriverebbero al muro di fondo), altrimenti contro il muro; sulla rastrelliera stanno orizzontali sui pioli.
    lato_p = -xm_side; tilt = 0.2
    PROFONDO = tipo != "bocca_nel_muro_cupola_fuori" and abs(YB) > 1.0
    def appoggiata(k, L):
        """Posa di un attrezzo lungo L appoggiato: piede a terra, cima (z locale in alto) contro il fianco o il muro."""
        if PROFONDO:
            xf = lato_p * (WB / 2 + L * math.sin(tilt) * 0.98 + 0.01); yk = YB + 0.3 + 0.16 * k
            return lambda P: ruota(P, "y", -lato_p * tilt) + [xf, yk, 0.0]
        xk = lato_p * (WB / 2 + 0.35 + 0.2 * k)
        return lambda P: ruota(P, "x", tilt) + [xk, -L * math.sin(tilt) * 0.98 - 0.03, 0.0]
    XR = lato_p * (WB / 2 + 1.0)
    def sui_pioli(L, zz, dy=0.0):
        return lambda P: ruota(P, "y", math.pi / 2) + [XR - L / 2 - 0.1, -0.13 + dy, zz + 0.04]
    def pala(nome, L, larga, lunga, posa, seme):
        """Pala da forno: manico tondo lungo, pala sottile che si assottiglia verso il bordo, bordo annerito dalla volta."""
        W(nome + "_manico", LG.tornio([(0, 0.016), (L * 0.5, 0.018), (L, 0.02)], 10), 2, posa=posa, voxel=0.004, spigoli=0.001, lucido=1.0)
        pts = [(-0.035, -0.06), (0.035, -0.06), (larga / 2, 0.02), (larga / 2 * 0.98, lunga * 0.9), (larga / 2 * 0.7, lunga), (-larga / 2 * 0.7, lunga), (-larga / 2 * 0.98, lunga * 0.9), (-larga / 2, 0.02)]
        bm = LG.prisma(pts, -0.007, 0.007)
        W(nome + "_pala", bm, 2, posa=lambda P: posa(ruota(P, "x", math.pi / 2) + [0, 0, L - 0.02]),
          voxel=0.003, spigoli=0.002, extra=lambda P, N, c: mix(c, smooth(lunga * 0.7, lunga, P[:, 1]) * 0.85, SC_(TINTE["carbone"])),
          locale=lambda P, N: P - N * (0.0035 * smooth(lunga * 0.5, lunga, P[:, 1]))[:, None])
    RAST = "rastrelliera_a_muro" in attrezzi
    if RAST:
        for k, zz in enumerate((1.7, 2.05)):
            for s in (-1, 1):
                W(f"rastrelliera_piolo_{k}_{s}", LG.tornio([(0, 0.018), (0.24, 0.02)], 8), 2, posa=lambda P, s=s, zz=zz: ruota(P, "x", math.pi / 2) + [XR + s * 0.6, 0.0, zz], voxel=0.004, spigoli=0.001)
        pala("pala_lunga", LPala, 0.32, 0.36, sui_pioli(LPala, 1.7), SEME + 200)
    else:
        pala("pala_lunga", LPala, 0.32, 0.36, appoggiata(0, LPala + 0.36), SEME + 200)
    if "pale_piccole" in attrezzi:
        for j in range(2):
            Lp = LPala * 0.7
            pala(f"pala_piccola_{j}", Lp, 0.18, 0.22, sui_pioli(Lp, 2.05, -0.06 * j) if RAST else appoggiata(1 + j, Lp + 0.22), SEME + 210 + j)
    if "tirabrace_di_ferro" in attrezzi:
        ps = appoggiata(3, LPala); Lm_ = LPala * 0.6
        W("tirabrace_manico", LG.tornio([(0, 0.017), (Lm_, 0.019)], 10), 2, posa=ps, voxel=0.004, spigoli=0.001, lucido=1.0)
        ferro("tirabrace_ferro", tubo([[0, 0, Lm_ - 0.08], [0, 0, LPala * 0.96], [0, -0.02, LPala]], 0.009, 6), posa=ps, seme=211)
        ferro("tirabrace_testa", trave(0.24, 0.1, 0.012, centrata=True), posa=lambda P: ps(P + [0, -0.02, LPala + 0.03]), seme=212, ruggine=0.6)
    if "spazzatoio" in attrezzi:
        # scovolo: pertica con lo straccio bagnato in fondo (si tiene con lo straccio a terra), straccio annerito dalla cenere
        ps = appoggiata(4, LPala * 0.9)
        W("spazzatoio_pertica", LG.tornio([(0.1, 0.017), (LPala * 0.9, 0.019)], 10), 2, posa=ps, voxel=0.004, spigoli=0.001)
        bm = sacco_bm(0.08, 0.24, SEME + 215, collo=False, pieghe=7, schiaccia=0.85)
        o = solido(LG, "spazzatoio_straccio", bm, 0, lambda P, N, k: mix(np.repeat(SC_(TINTE["tela_lino"])[None], len(P), 0) * 0.42 * (1 + 0.15 * LG.rumore(P, 30, 3, SEME + 216))[:, None],
                                                                     np.clip(k * 6, 0, 1) * 0.7 + smooth(0.12, 0.0, P[:, 2]) * 0.4, SC_(TINTE["carbone"])), m_fibra, posa=ps)
        solido(LG, "spazzatoio_legatura", legatura_bm(0.06, 0.24, collo_z=0.2), 0, lambda P, N, kk: np.repeat(SC_(TINTE["spago"])[None], len(P), 0) * 0.6, m_fibra, posa=ps)
    if "secchio_d_acqua" in attrezzi:
        xsq, ysq = -lato_p * (BW / 2 + 0.45), dav_y - 0.55
        for i, bm in enumerate(doghe(xsq, ysq, 0.15, 0.18, 0.3, 16, SEME + 220, spess=0.016)): W(f"secchio_doga_{i}", bm, 2, voxel=0.004, spigoli=0.001)
        for j, zz in enumerate((0.05, 0.25)):
            ferro(f"secchio_cerchio_{j}", giro_bm(anello_rz(0.15 + 0.03 * zz / 0.3 + 0.016, 0.15 + 0.03 * zz / 0.3 + 0.022, zz - 0.012, zz + 0.012), 40), posa=lambda P: P + [xsq, ysq, 0], seme=223 + j)
        bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=32, radius=0.165)
        solido(LG, "secchio_acqua", bm, 0, lambda P, N, k: np.repeat(SC_(TINTE["acqua"])[None], len(P), 0), m_acqua, posa=posa_rt(0, (xsq, ysq, 0.24)))
        W("secchio_fondo", LG.cilindro(0.145, 0.0, 0.02, 20), 0, posa=posa_rt(0, (xsq, ysq, 0.004)), voxel=0.004, spigoli=0.001)

    # ------------------------------------------------------------------ legna
    def fascina(nome, L, r, posa, seme):
        g = np.random.default_rng(seme); bm = bmesh.new()
        for k in range(int(r * r * 4200)):
            a = g.uniform(0, 6.28); d = r * math.sqrt(g.random()); ll = L * g.uniform(0.85, 1.05)
            t = LG.tornio([(0, g.uniform(0.006, 0.012)), (ll, 0.004)], 5)
            me = bpy.data.meshes.new("_f"); t.to_mesh(me); t.free()
            P = np.array([v.co[:] for v in me.vertices]); P = ruota(P, "x", g.normal(0, 0.04)) + [d * math.cos(a), d * math.sin(a), g.uniform(-0.05, 0.05)]
            me.vertices.foreach_set("co", P.ravel()); bm.from_mesh(me); bpy.data.meshes.remove(me)
        me = bpy.data.meshes.new(nome); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(nome, me); bpy.context.scene.collection.objects.link(o)
        P, N = LG.leggi(o); c = np.repeat(SC_(TINTE["corteccia"])[None], len(P), 0) * (0.75 + 0.4 * np.random.default_rng(seme).random(len(P)))[:, None]
        colora(o, c); o.data.materials.append(m_fibra); LG.scrivi(o, posa(P)); o.data.shade_smooth()
        for j, zz in enumerate((L * 0.25, L * 0.72)):                     # due ritorte di vimini
            solido(LG, f"{nome}_ritorta_{j}", giro_bm(anello_rz(r + 0.002, r + 0.012, zz - 0.008, zz + 0.008), 24), 0,
                   lambda P, N, k: np.repeat(SC_(TINTE["vimini"])[None], len(P), 0), m_fibra, posa=posa)
    if legna == "fascine_ammucchiate":
        xf = lato_p * (WB / 2 + 0.9); yf_ = min(-0.5, YB * 0.45)
        for k in range(int(G.integers(3, 6))):
            fascina(f"fascina_{k}", G.uniform(1.0, 1.25), G.uniform(0.11, 0.15), lambda P, k=k: ruota(ruota(P, "y", math.pi / 2), "z", G.normal(0, 0.15) + math.pi / 2) + [xf + (k % 3) * 0.28 - 0.28, yf_, 0.13 + 0.24 * (k // 3)], SEME + 300 + k)
    elif legna == "ciocchi_spaccati":
        # ciocchi nella legnaia (se c'è) o in catasta contro il muro
        if sotto == "legnaia_ad_arco":
            n = 0
            for row in range(3):
                for j in range(4 - row):
                    ciocco(f"ciocco_legnaia_{n}", 0.45, 0.06, posa_rt(0.0, ((j - (3 - row) / 2) * 0.13, (YB if tipo != "bocca_nel_muro_cupola_fuori" else -DB) + 0.05, 0.06 + row * 0.11), ang_x=-math.pi / 2), SEME + 320 + n); n += 1
        else:
            for n in range(12):
                ciocco(f"ciocco_catasta_{n}", 0.42, 0.06, posa_rt(math.pi / 2, (lato_p * (WB / 2 + 0.6) + (n % 4) * 0.15, min(-0.3, YB * 0.45), 0.06 + (n // 4) * 0.11), ang_x=0.0, ang_y=math.pi / 2), SEME + 330 + n)
    else:
        for n in range(3):
            ciocco(f"ciocco_{n}", 0.4, 0.055, posa_rt(G.uniform(0, 6), (lato_p * (WB / 2 + 0.6) + n * 0.16, min(-0.45, YB * 0.45), 0.06), ang_y=math.pi / 2), SEME + 340 + n)

    # ------------------------------------------------------------------ a terra: sacchi, setaccio e staio, cesta di pani
    POSTI = [(XM, YM, 1.0), (0.0, dav_y - 1.0, 0.9), (0.0, CY, RE + 0.2)]
    def posto(r):
        for _ in range(200):
            x = G.uniform(X0 + r + 0.2, X0 + LARGO - r - 0.2); y = G.uniform(-2.6, -r - 0.1)
            if all(math.hypot(x - px, y - py) > r + pr for (px, py, pr) in POSTI):
                POSTI.append((x, y, r)); return x, y
        return None
    if "sacchi_di_farina" in a_terra:
        for k in range(int(G.integers(2, 4))):
            p = posto(0.28)
            if not p: continue
            R_, H_ = G.uniform(0.2, 0.24), G.uniform(0.6, 0.75); ps = posa_rt(G.uniform(0, 6), (p[0], p[1], 0.0))
            solido(LG, f"sacco_farina_{k}", sacco_bm(R_, H_, SEME + 350 + k), 0, colore_tela(TINTE["tela_lino"], SEME + 351 + k, sporco=TINTE["terra"], sporco_forza=0.3,
                                                                                    polvere=TINTE["farina"], polvere_forza=0.85), m_fibra, posa=ps)
            solido(LG, f"sacco_farina_{k}_spago", legatura_bm(R_, H_), 0, lambda P, N, kk: np.repeat(SC_(TINTE["spago"])[None], len(P), 0), m_fibra, posa=ps)
    if "setaccio_e_staio" in a_terra:
        p = posto(0.3)
        if p:
            rs = 0.18
            for i, bm in enumerate(doghe(p[0], p[1], rs, rs * 1.03, 0.22, 18, SEME + 360, spess=0.016)): W(f"staio_doga_{i}", bm, 2, voxel=0.004, spigoli=0.001)
            for j, zz in enumerate((0.04, 0.18)):
                ferro(f"staio_cerchio_{j}", giro_bm(anello_rz(rs + 0.016, rs + 0.022, zz - 0.012, zz + 0.012), 40), posa=lambda P: P + [p[0], p[1], 0], seme=361 + j)
            # setaccio appoggiato sopra lo staio: cerchio di legno curvato e tela di crine
            W("setaccio_cerchio", giro_bm(anello_rz(0.2, 0.206, 0.0, 0.07), 48), 0, posa=posa_rt(0, (p[0], p[1], 0.225)), voxel=0.003, spigoli=0.001)
            bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=40, radius=0.2)
            solido(LG, "setaccio_tela", bm, 0, lambda P, N, k: np.repeat(SC_(TINTE["crine"])[None], len(P), 0) * (0.8 + 0.3 * ((np.sin(P[:, 0] * 2 * math.pi / 0.004) > 0) ^ (np.sin(P[:, 1] * 2 * math.pi / 0.004) > 0)))[:, None],
                   m_fibra, posa=posa_rt(0, (p[0], p[1], 0.24)))
    if "cesta_di_pani" in a_terra:
        p = posto(0.32)
        if p:
            rB, hB = 0.28, 0.26; bm = bmesh.new(); anelli = []
            for zi in range(14):
                z = hB * zi / 13; r_ = rB * (0.8 + 0.2 * zi / 13)
                anelli.append([bm.verts.new((r_ * math.cos(2 * math.pi * k / 48), r_ * math.sin(2 * math.pi * k / 48), z)) for k in range(48)])
            for A, B in zip(anelli[:-1], anelli[1:]):
                for k in range(48): bm.faces.new((A[k], A[(k + 1) % 48], B[(k + 1) % 48], B[k]))
            bm.faces.new(list(reversed(anelli[0])))
            o = solido(LG, "cesta_pani", bm, 0, lambda P, N, k: np.where(((np.sin(np.arctan2(P[:, 1], P[:, 0]) * 24) * np.sin(P[:, 2] * 2 * math.pi / 0.035)) > 0)[:, None],
                                                                     SC_(TINTE["vimini"]), SC_(TINTE["vimini"]) * 0.68), m_fibra, posa=posa_rt(0, (p[0], p[1], 0)))
            sd = o.modifiers.new("sp", "SOLIDIFY"); sd.thickness = 0.012; LG.applica(o)
            for k in range(6):
                a = k * 1.05; pagnotta(f"pane_cesta_{k}", 0.085, 0.07, posa_rt(G.uniform(0, 6), (p[0] + 0.12 * math.cos(a) * (k > 0), p[1] + 0.12 * math.sin(a) * (k > 0), hB - 0.08 + 0.05 * (k == 0)), ang_x=G.normal(0, 0.3)), SEME + 370 + k)

    # ------------------------------------------------------------------ pavimento e muro
    U, V, dep, col = MU.superficie("terra", LARGO, FONDO, SEME + 1, du=0.012)
    X = U + X0; Y = V - FONDO
    Pw = np.stack([X.ravel(), Y.ravel(), np.zeros(X.size)], -1); Nw = np.tile([0, 0, 1.0], (X.size, 1))
    q = farina_q(Pw, Nw).reshape(X.shape); col = col * (1 - q[..., None]) + FARINA * q[..., None]
    ce = smooth(0.9, 0.0, np.hypot(X - XB, (Y - dav_y + 0.3) * 1.3)) * 0.5 * (0.7 + 0.3 * vrum(X.shape, 8, SEME + 6))       # cenere caduta davanti alla bocca
    col = col * (1 - ce[..., None]) + CENERE * ce[..., None]
    if "piano_davanti_consumato" in segni:
        m = smooth(0.7, 0.0, np.hypot(X - XB, (Y - dav_y + 0.6))) * 0.25; col = col * (1 + m)[..., None]; dep = dep - 0.01 * m
    lastra("pavimento", U, V, dep, col, piazza((X0, -FONDO, 0.0), (1, 0, 0), (0, 1, 0), (0, 0, 1)), 0.15, ruvido=0.9)
    fai_muro()

    # ------------------------------------------------------------------ salva e registra
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "forno.blend"))
    REG = json.load(open(os.path.join(CARTELLA_REGOLE, "forno.json"), encoding="utf-8")); GR = REG["variabili"]["gruppi"]
    valori = {"tipo": tipo, "cupola": cupola, "bocca": bocca, "chiusura": chiusura, "cappa": cappa, "sotto": sotto, "dentro": dentro,
              "attrezzi": attrezzi, "pani": pani or ["nessuno"], "segni": segni or ["nessuno"], "madia": madia, "legna": legna,
              "a_terra": a_terra or ["niente"], "superficie": superficie, "essenza": legno_m}
    def voce(nome, v):
        st = "costruito"
        if nome == "cupola" and tipo == "bocca_nel_muro_cupola_fuori": st = "dell'edificio (la cupola sta fuori): costruita la camera vista dalla bocca"
        if nome == "pani" and "pani_tondi_sulla_tavola" in (v or []) and not TAV: st = "costruito in parte (niente tavola libera: madia aperta o assente)"
        return {"variabile": GR[nome], "valore": v, "stato": st}
    R.registro["variabili"] = {k: voce(k, v) for k, v in valori.items() if k in GR}
    R.registro["scelte"].update(valori)
    t_ = lambda s: (s or "").replace("_", " ")
    righe = [f"{t_(tipo)} · cupola di {t_(cupola)} Ø {DC:.2f} m · piano a {ZP:.2f} m",
             f"bocca {t_(bocca)} {BW:.2f}×{BH:.2f} · {t_(chiusura)} · {t_(cappa)} · sotto: {t_(sotto)}",
             f"dentro: {t_(dentro)} · madia: {t_(madia)} · legna: {t_(legna)}",
             ", ".join(t_(x) for x in (segni or [])) or ", ".join(t_(x) for x in pani[:3])]
    ingombro = [LARGO, FONDO + (CY + RE if tipo == "bocca_nel_muro_cupola_fuori" else 0), ALTO]
    AG = aggancio(ingombro, "muro", canna=CANNA, lavoro=LPala + 0.4, vista_azimut=35.0 if lato_p > 0 else -35.0,
                  bocca={"x": XB, "y": round(dav_y, 3), "altezza_piano": round(ZP, 3), "larga": round(BW, 3), "alta": round(BH, 3)},
                  cupola_fuori={"centro": [0.0, round(CY, 3)], "raggio_esterno": round(RE, 3), "alta": round(ZP + HCm + SP, 3), "nota": "serve un tettuccio dell'edificio sopra"} if tipo == "bocca_nel_muro_cupola_fuori" else None,
                  forno={"x": 0.0, "y": round(CY, 3), "raggio": round(RE, 3)})
    json.dump({"seme": SEME, "tipo": tipo, "regole": R.registro, "avvisi": list(R.avvisi), "righe_pezzo": [x for x in righe if x.strip(" ·")],
               "ingombro_m": [round(x, 2) for x in ingombro], "aggancio": AG},
              open(os.path.join(OUT, "forno.json"), "w"), indent=1, ensure_ascii=False, default=float)
    print("FORNO OK", tipo, cupola, bocca, chiusura, cappa, sotto, dentro, madia, legna, attrezzi, pani, segni)
