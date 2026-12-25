# Macine e ingranaggi del mulino (impianto dei mestieri, villaggio medievale, 25/12).
# Uso a sé:  python3 macina.py SEME CARTELLA      (SCHEDE='{"forza":"acqua_ruota_verticale","appoggio_macine":"castello_di_travi","lusso":0.3}')
#   -> CARTELLA/macina.blend + macina.json (registro: scelte, misure, variabili con stato, righe dell'etichetta, aggancio)
# Struttura minima nel codice: coppia di macine (giacente fissa, corrente col suo occhio), fuso di ferro con la nottola,
# trasmissione, appoggio delle macine, tino, tramoggia sul cavalletto con la scarpa, doccia della farina nel cassone.
# Tre catene di moto, dalle fonti (Mills Archive, Hortus deliciarum, Salterio Luttrell, Ramelli per il maneggio):
#   · acqua a ruota verticale: albero dal muro, ruota a pioli nella fossa, lanterna SOTTO le macine (i pioli in cima
#     alla ruota spingono i fuselli), macine sul castello sopra;
#   · vento a cavalletto e maneggio a cavalli: ruota del capo sull'albero alto, lanterna in BASSO della ruota, macine
#     sotto (il fuso scende dalla lanterna alla corrente). Il maneggio: grande ruota orizzontale coi pioli in su in cima
#     all'albero ritto, lanterna sull'albero di rinvio che corre sopra la testa della bestia fino alla ruota del capo;
#   · acqua a ruota orizzontale: ritrecine nella gora sotto il pavimento, il suo albero è il fuso (niente ingranaggi).
# Frequenze, «sposta», misure e coerenze dalla scheda ricerca-reale/schede-variabili/impianto_mulino.json; tinte in
# regole/materiali/tinte/macina.json. La ruota idraulica fuori dal muro, le vele e la bestia sono di altri pezzi: qui
# solo i loro agganci (aggancio.albero, aggancio.bestia).
# Coordinate (comuni agli impianti): faccia posteriore sul piano y=0, chi guarda sta a y<0, z=0 pavimento.
# Lati del PEZZO (del mugnaio che guarda le macine dal davanti, verso +y): la sua destra è +x.
import math, os, sys, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from muro import lin, smooth, vrum
from mestieri_comune import (Scelte, Murature, materiale_vertici, solido, ruota, posa_rt, tubo, sasso, unisci_maglie, doghe,
                             aggancio, trave, trave_fra, sacco_bm, legatura_bm, colore_tela)

if __name__ == "__main__":
    import legno as LG
    import bpy, bmesh
    from schede import RegoleSchede
    from regole import CARTELLA_REGOLE
    SEME, OUT = int(sys.argv[-2]), sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
    _sc = json.loads(os.environ.get("SCHEDE", "{}") or "{}")
    R = RegoleSchede("macina", SEME, lusso=_sc.get("lusso"))
    st_ = (R.usate.get("stato") or {}).get("id", "stato.usato").split(".")[-1]
    ctx = {"V-LUS": R.scale.get("V-LUS"), "V-REG": "centro_europea", "V-EPO": "basso_medioevo", "V-INS": "villaggio",
           "V-STA": st_ if st_ in ("nuovo", "usato", "vecchio", "logoro", "rotto", "in_rovina", "rudere") else "usato", "V-ABB": "abitato",
           **json.loads(os.environ.get("CONTESTO", "{}") or "{}")}
    S = Scelte(R, "impianto_mulino", ctx)
    TINTE = json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", "tinte", "macina.json"), encoding="utf-8"))["colori"]
    TINTE = {k.replace("macina_", "", 1): v for k, v in TINTE.items()}
    USURA, ETA = R.cursori.get("usura", 1.0), R.cursori.get("eta", 1.0)
    rr = np.random.default_rng(SEME + 77)
    SC_ = lambda c: lin(np.asarray(c, float))
    def mix(c, m, col):
        """Mescola per vertice (legno.mescola vuole un solo colore (3,)): col può essere un colore o un colore per vertice."""
        m = np.clip(np.asarray(m, float), 0, 1)[:, None]; return c * (1 - m) + np.broadcast_to(col, c.shape) * m

    # ------------------------------------------------------------------ scelte, con le coerenze della scheda
    forza = S.una("forza", "forma_base", "forza")
    trasm = S.una("trasmissione", "struttura", "trasmissione", ammessi=["diretta"] if forza == "acqua_ruota_orizzontale" else ["ruota_a_pioli_e_lanterna"])
    app_ok = {"acqua_ruota_verticale": None, "acqua_ruota_orizzontale": ["piano_su_travi_e_tavolato", "zoccolo_in_muratura"],
              "vento_a_cavalletto": ["castello_di_travi", "piano_su_travi_e_tavolato"], "animale_a_giro": None}[forza]
    appoggio = S.una("appoggio_macine", "struttura", "appoggio_macine", ammessi=app_ok)
    coppie = S.una("macine", "struttura", "macine", ammessi=None if forza == "acqua_ruota_verticale" else ["una_coppia"])   # due mulini sotto un tetto: due ruote
    pietra = S.una("pietra", "struttura", "pietra")
    rabb = S.una("rabbigliatura", "struttura", "rabbigliatura")
    regol = S.una("regolazione", "struttura", "regolazione")
    tino = S.una("tino", "struttura", "tino")
    sopra = S.insieme("sopra_macina", "sopra_addosso", "sopra_macina")
    if "tramoggia_sul_cavalletto" not in sopra: sopra.insert(0, "tramoggia_sul_cavalletto")       # senza tramoggia non macina
    if forza == "vento_a_cavalletto" and "gru_per_le_macine" in sopra: sopra.remove("gru_per_le_macine")   # nella cassa non ci sta
    a_terra = S.insieme("a_terra", "sopra_addosso", "a_terra")
    segni = S.insieme("segni", "sopra_addosso", "segni")
    legno_m = S.una("legno", "materiali_finitura_decoro", "legno")
    polvere = S.una("polvere", "materiali_finitura_decoro", "polvere")
    POLV = {"farina_ovunque": 0.8, "velo_di_farina": 0.42, "pulito": 0.1}[polvere]
    LEGNO = json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", f"legno-{legno_m}.json"), encoding="utf-8"))
    LG.imposta(SEME, R.cursori, materiale=LEGNO)

    # ------------------------------------------------------------------ misure
    DM = S.misura("diametro_macina"); RM = DM / 2
    HM = S.misura("spessore_macina")
    HC, HG = HM * rr.uniform(0.85, 1.0), HM * rr.uniform(0.9, 1.15)          # corrente e giacente
    ZP = S.misura("altezza_piano_macine", forza)
    RP = S.misura("diametro_ruota_a_pioli", forza if forza != "acqua_ruota_orizzontale" else None) / 2
    NP = int(round(S.misura("pioli"))); NF = int(round(S.misura("fuselli_lanterna")))
    DA = S.misura("diametro_albero"); RA = DA / 2
    if forza == "vento_a_cavalletto": RA = min(RA, 0.26)
    RG = S.misura("raggio_del_giro")
    RL = 0.045 * NF / 1.0 * 0.62                                             # raggio della lanterna: passo dei fuselli ≈ passo dei pioli
    PASSO = 2 * math.pi * RP / NP; RL = max(0.17, PASSO * NF / (2 * math.pi))
    LP = 0.11                                                                # sporgenza dei pioli
    OCCHIO = RM * rr.uniform(0.11, 0.14)
    R.registro["misure"].update({k: round(float(v), 3) for k, v in {"diametro_macina": DM, "spessore_corrente": HC, "spessore_giacente": HG,
                                 "altezza_piano_macine": ZP, "diametro_ruota_a_pioli": 2 * RP, "pioli": NP, "fuselli": NF, "diametro_albero": 2 * RA,
                                 "raggio_lanterna": RL}.items()})

    # ------------------------------------------------------------------ colori e materiali
    MU = Murature(R, SEME, ETA)
    FERRO = np.array(MU.FE["colori"]["base"]); FERRO_C = np.array(MU.FE["colori"]["chiaro"]); RUGGINE = np.array(MU.FE["colori"]["ruggine"])
    m_ferro = materiale_vertici(LG, "ferro", None, ruvido=0.55, metallo=0.75); m_pietra = materiale_vertici(LG, "pietra_macina", None, ruvido=0.92)
    m_fibra = materiale_vertici(LG, "fibra", None, ruvido=0.95); m_acqua = materiale_vertici(LG, "acqua", None, ruvido=0.06)
    m_grano = materiale_vertici(LG, "grano", None, ruvido=0.7)
    FARINA = SC_(TINTE["farina"])
    MACINE = []                                                              # centri (x, y, z_alto) delle coppie, per la farina attorno

    def farina_q(Pw, Nw):
        """Quanta farina si posa in un punto: sulle facce rivolte in alto, più fitta vicino alle macine e sotto la doccia."""
        if POLV <= 0: return np.zeros(len(Pw))
        su = np.clip(Nw[:, 2], 0, 1) ** 1.3
        vic = np.zeros(len(Pw))
        for (mx, my, mz) in MACINE:
            d = np.hypot(Pw[:, 0] - mx, Pw[:, 1] - my); vic = np.maximum(vic, np.exp(-d / 1.6) * (0.55 + 0.45 * smooth(mz + 1.5, mz - 0.6, Pw[:, 2])))
        for (dx, dy) in DOCCE:
            d = np.hypot(Pw[:, 0] - dx, Pw[:, 1] - dy); vic = np.maximum(vic, np.exp(-d / 0.7))
        # velo continuo che si dirada allontanandosi, appena rotto da una grana fine (niente chiazze: sembrerebbero macchie di vernice)
        n = 0.5 + 0.5 * LG.rumore(Pw, 22, 4, SEME + 5)
        return np.clip(POLV * su * (0.08 + 0.62 * vic) * (0.75 + 0.25 * n), 0, 0.8)

    def con_farina(posa, extra=None):
        """extra per legno.pezzo (coordinate locali): porta punti e normali nel mondo con la posa, poi infarina."""
        def f(P, N, c):
            if extra: c = extra(P, N, c)
            if posa is None: Pw, Nw = P, N
            else:
                Pw = posa(P.copy()); Nw = posa(P + N * 0.01) - Pw; Nw /= np.linalg.norm(Nw, axis=1, keepdims=True) + 1e-9
            return LG.mescola(c, farina_q(Pw, Nw), FARINA, 1.0)
        return f
    DOCCE = []

    def W(nome, bm, asse, posa=None, voxel=0.006, spigoli=0.002, extra=None, lucido=0.0, **k):
        """Pezzo di legno con la farina del mondo; lucido>0 scurisce e lustra dove le mani lo toccano (legno_lucido_d_unto)."""
        ex = extra
        if lucido and "legno_lucido_d_unto" in segni:
            ex0 = extra
            def ex(P, N, c, ex0=ex0):
                if ex0: c = ex0(P, N, c)
                return mix(c * 0.8, np.full(len(P), 0.3 * lucido), c * 1.2 + 0.02)      # unto e lustro delle mani
        return LG.pezzo(nome, bm, voxel, asse, posa=posa, spigoli=spigoli, extra=con_farina(posa, ex), **k)

    def c_ferro(seme, ruggine=0.4):
        def f(P, N, k):
            n = LG.rumore(P, 40, n=4, seme=seme); c = np.repeat(SC_(FERRO)[None], len(P), 0) * (1 + 0.12 * n)[:, None]
            c = LG.mescola(c, np.clip(-k * 4, 0, 1), SC_(FERRO_C), 0.6)
            return LG.mescola(c, np.clip(k * 5, 0, 1) * smooth(-0.2, 0.6, LG.rumore(P, 18, n=4, seme=seme + 1)), SC_(RUGGINE), ruggine * (0.6 + 0.4 * USURA))
        return f

    def ferro(nome, bm, posa=None, voxel=0.0, seme=0, ruggine=0.35, farina=True):
        cf = c_ferro(SEME + seme, ruggine)
        o = solido(LG, nome, bm, voxel, lambda P, N, k: cf(P, N, k), m_ferro, posa=posa)
        if farina and POLV > 0.2:                               # farina nel mondo, dopo la posa
            P, N, k = LG.curvatura(o); c = cf(P, N, k); c = LG.mescola(c, farina_q(P, N) * 0.8, FARINA, 1.0)
            from mestieri_comune import colora
            o.data.color_attributes.remove(o.data.color_attributes["Col"]); colora(o, c)
        return o

    # ------------------------------------------------------------------ solidi di rotazione
    def giro_bm(contorno, lati=48, a0=0.0, a1=2 * math.pi):
        """Solido di rivoluzione attorno a Z locale da un contorno chiuso (r, z) percorso in senso antiorario;
        a0..a1 < 2π dà un settore chiuso ai lati (quarti della ruota)."""
        pieno = abs((a1 - a0) - 2 * math.pi) < 1e-6
        n = lati if pieno else max(3, int(lati * (a1 - a0) / (2 * math.pi)) + 1)
        aa = np.linspace(a0, a1, n, endpoint=not pieno); bm = bmesh.new(); m = len(contorno)
        V = [[bm.verts.new((r * math.cos(a), r * math.sin(a), z)) for (r, z) in contorno] for a in aa]
        for i in range(n if pieno else n - 1):
            A, B = V[i], V[(i + 1) % n]
            for j in range(m): bm.faces.new((A[j], A[(j + 1) % m], B[(j + 1) % m], B[j]))
        if not pieno:
            bm.faces.new(list(reversed(V[0]))); bm.faces.new(V[-1])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm

    def anello_rz(r0, r1, z0, z1, rot=0.0):
        """Contorno rettangolare (r, z) per giro_bm."""
        return [(r0, z0), (r1, z0), (r1, z1), (r0, z1)]

    # ------------------------------------------------------------------ pietre delle macine
    PIETRA_T = {"arenaria_conglomerata": TINTE["arenaria"], "lava_renana": TINTE["lava"], "granito": TINTE["granito"],
                "pietra_francese": TINTE["francese"]}.get(pietra) or MU.PI["tinte"][0]

    def rabbia(x, y, raggio, occhio, tipo, seme, prof=0.009):
        """Solchi della rabbigliatura sulla faccia che macina (quote negative = incavi). Settori («harps»): solco maestro
        tangente a un cerchio attorno all'occhio, solchi minori paralleli; falce: solchi curvi a spirale. Il solco ha un
        fianco ripido e uno dolce (taglio) e muore verso l'orlo (la «fascia» che macina fine)."""
        rho = np.hypot(x, y); th = np.arctan2(y, x)
        if tipo == "consumata_quasi_liscia": prof *= 0.3
        if tipo == "solchi_a_falce":
            fase = (th * 10 / (2 * math.pi) + 1.6 * np.log(np.maximum(rho, 1e-3) / raggio)) % 1.0
            d = fase * (2 * math.pi * np.maximum(rho, 0.05) / 10)
            w = 0.03
        else:
            n = 10 if raggio > 0.55 else 8; sett = 2 * math.pi / n
            k = np.floor((th % (2 * math.pi)) / sett); a = k * sett
            # coordinate nel settore: il solco maestro corre lungo la retta tangente al cerchio di raggio 0.3*occhio·… ruotata di a
            ux, uy = np.cos(a), np.sin(a); vx, vy = -np.sin(a), np.cos(a)
            s = x * vx + y * vy                                              # distanza dal bordo del settore
            passo = 0.055 if raggio > 0.55 else 0.048
            d = (s - occhio * 0.35) % passo
            w = 0.028
        prof_ = np.where(d < w, -prof * np.where(d < w * 0.35, d / (w * 0.35), (w - d) / (w * 0.65)), 0.0)
        prof_ *= smooth(occhio * 1.05, occhio * 1.6, rho) * smooth(raggio * 0.995, raggio * 0.9, rho)
        return prof_

    def c_macina(seme, fresco=1.0):
        T = SC_(PIETRA_T)
        def f(P, N, k):
            n = LG.rumore(P, 30, 4, seme); c = np.repeat(T[None], len(P), 0) * (1 + 0.1 * n)[:, None]
            if pietra in ("lava_renana", "pietra_francese"):              # celle e bolle: puntini scuri radi
                b = smooth(0.55, 0.8, LG.rumore(P, 140, 3, seme + 1)); c = c * (1 - 0.45 * b)[:, None]
            elif pietra == "granito":                                    # grani chiari e neri
                b = LG.rumore(P, 260, 3, seme + 2); c = c * (1 + 0.25 * np.sign(b) * smooth(0.5, 0.8, np.abs(b)))[:, None]
            else:                                                        # ciottoli del conglomerato
                b = smooth(0.6, 0.85, LG.rumore(P, 55, 3, seme + 3)); c = mix(c, b * 0.6, T * 1.25)
            c = c * (1 + 0.18 * LG.rumore(P, 6, 4, seme + 6))[:, None]       # chiazze larghe del colore della cava
            c = c * (1 - 0.3 * smooth(0.55, 0.85, LG.rumore(P, 75, 4, seme + 7)))[:, None]   # fondo dei colpi più scuro
            c = mix(c, np.clip(-k * 8, 0, 1) * 0.5, np.minimum(T * 1.35, 1))  # spigoli e rilievi più chiari (polvere di pietra)
            c = mix(c, np.clip(k * 6, 0, 1) * 0.6, T * 0.55)
            return c
        return f

    def conci_francesi(P, r, seme):
        """Pietra francese (silice cellulare di La Ferté-sous-Jouarre): la macina non è un blocco ma conci squadrati murati a
        gesso e stretti da cerchi di ferro (macine conservate). Torna (distanza dal giunto in m, numero del concio)."""
        g = np.random.default_rng(seme + 900); n_e, n_i = int(g.integers(9, 13)), int(g.integers(5, 7)); r_g = r * g.uniform(0.5, 0.6)
        rho = np.hypot(P[:, 0], P[:, 1]); th = np.arctan2(P[:, 1], P[:, 0]) + 0.03 * np.sin(rho * 40)
        n = np.where(rho > r_g, n_e, n_i); f0 = np.where(rho > r_g, g.uniform(0, 1), g.uniform(0, 1))
        a = (th / (2 * math.pi) * n + f0) % 1.0
        d_rad = np.minimum(a, 1 - a) * 2 * math.pi / n * rho
        d_cer = np.abs(rho - r_g)
        idx = np.floor((th / (2 * math.pi) * n + f0)).astype(int) % n + (rho > r_g) * 100
        return np.minimum(d_rad, d_cer), idx
    def pietra_macina(nome, r, h, occhio, centro, corrente, seme, faccia="giu", rabb_tipo=None, cerchiata=False, crepa=False, posa_extra=None):
        """Macina tornita a mano: faccia che macina piana con la rabbigliatura, dorso un po' bombato (corrente) o piano,
        orlo scalpellato a righe oblique, occhio svasato; la corrente ha le sedi della nottola sotto l'occhio."""
        prof = [(occhio, 0.0), (r * 0.996, 0.0), (r, 0.005), (r, h - 0.008), (r * 0.99, h)]
        if corrente: prof += [(r * 0.6, h + 0.018), (occhio * 1.6, h + 0.008), (occhio * 1.25, h - 0.01)]
        else: prof += [(occhio * 1.4, h), (occhio * 1.05, h - 0.01)]
        bm = giro_bm(prof, 160)
        g = np.random.default_rng(seme); fasi = g.uniform(0, 6.28, 3)
        def locale(P, N):
            rho = np.hypot(P[:, 0], P[:, 1]); th = np.arctan2(P[:, 1], P[:, 0])
            lato = (rho > r * 0.96) & (P[:, 2] > 0.01) & (P[:, 2] < h - 0.01)
            # righe della subbia sull'orlo, oblique e irregolari
            # colpi di subbia a gruppi, di lunghezza e inclinazione diverse, non a righe regolari (sembravano il battistrada)
            sb = np.sin(th * r * 2 * math.pi / 0.024 + P[:, 2] * (90 + 60 * np.sin(th * 3 + fasi[1])) + 2.5 * LG.rumore(P, 9, 3, seme))
            if pietra == "pietra_francese": lato = lato & False         # orlo colato di gesso (macine francesi vere): liscio, niente subbia
            gr = smooth(-0.2, 0.5, LG.rumore(P, 5, 3, seme + 4))
            P = P - N * (lato * 0.0012 * gr * smooth(0.3, 1.0, sb))[:, None]
            P = P - N * (lato * 0.003 * LG.rumore(P, 14, 4, seme + 5))[:, None]
            # martellinatura del dorso e dell'orlo: puntini di colpo sparsi (la pietra non è mai liscia come una gomma)
            pk = smooth(0.55, 0.85, LG.rumore(P, 75, 4, seme + 7))
            if pietra == "pietra_francese": pk = pk * (np.hypot(P[:, 0], P[:, 1]) < r * 0.96)
            P = P - N * (0.0022 * pk * (N[:, 2] > -0.7))[:, None]
            # orlo un po' fuori tondo e consumato
            P[:, :2] *= (1 + 0.004 * np.sin(3 * th + fasi[1]) + 0.003 * np.sin(5 * th + fasi[2]))[:, None]
            # faccia che macina: rabbigliatura
            if rabb_tipo:
                fz = (np.abs(P[:, 2] - (0.0)) < 0.004) & (N[:, 2] < -0.7) if faccia == "giu" else (np.abs(P[:, 2] - h) < 0.006) & (N[:, 2] > 0.7)
                q = rabbia(P[:, 0], P[:, 1], r, occhio, rabb_tipo, seme)
                P[:, 2] += np.where(fz, -q if faccia == "giu" else q, 0.0)
            if corrente:                                                 # sedi della nottola: due incavi sotto l'occhio
                ss = (N[:, 2] < -0.7) & (np.abs(P[:, 1]) < 0.035) & (rho < occhio * 2.3) & (rho > occhio)
                P[:, 2] += ss * 0.03
            if pietra == "pietra_francese":                              # giunti di gesso fra i conci, un poco incavati
                dg, _ = conci_francesi(P, r, seme)
                P = P - N * (0.003 * smooth(0.006, 0.0, dg) * (np.abs(N[:, 2]) > 0.6))[:, None]
            if crepa:                                                    # crepa radiale che parte dall'occhio
                d = np.abs(np.angle(np.exp(1j * (th - fasi[0]))) * rho - 0.004 * np.sin(rho * 60))
                cr = smooth(0.006, 0.0, d) * smooth(occhio, occhio * 1.3, rho)
                P = P - N * (0.006 * cr)[:, None]
            return P
        cf = c_macina(seme)
        def col(P, N, k):
            c = cf(P, N, k)
            if pietra == "pietra_francese":                              # ogni concio una cava diversa; giunti di gesso chiari
                dg, idx = conci_francesi(P, r, seme)
                tono = 1 + 0.12 * np.sin(idx * 2.7 + 1.3) + 0.06 * np.sin(idx * 5.1)
                c = c * tono[:, None] * np.where((idx % 3 == 0)[:, None], SC_([1.0, 0.95, 0.86]), 1.0)
                c = mix(c, smooth(0.007, 0.002, dg) * (np.abs(N[:, 2]) > 0.6) * 0.85, SC_([0.86, 0.84, 0.8]))
                # orlo e dorso colati di gesso fra i cerchi (macine francesi conservate): gesso grigiastro, sporco di farina,
                # crepe sottili e colature di ruggine sotto ogni cerchio
                rho_ = np.hypot(P[:, 0], P[:, 1]); orlo = (rho_ > r * 0.95) & (np.abs(N[:, 2]) < 0.6)
                gesso = SC_([0.8, 0.78, 0.73]) * (0.92 + 0.05 * LG.rumore(P, 25, 12, seme + 31))[:, None]
                ruggine = np.zeros(len(P))
                for cz_ in (h * 0.25, h * 0.75):
                    sotto = smooth(0.0, 0.004, cz_ - 0.03 - P[:, 2]) * smooth(0.09, 0.0, cz_ - 0.03 - P[:, 2])
                    righe = smooth(0.4, 0.9, np.sin(np.arctan2(P[:, 1], P[:, 0]) * r * 2 * math.pi / 0.05 + 3 * LG.rumore(P, 7, 9, seme + 32)))
                    ruggine = np.maximum(ruggine, sotto * righe * 0.55)
                gesso = mix(gesso, ruggine, SC_([0.5, 0.3, 0.16]))
                c = np.where(orlo[:, None], gesso, c)
            if crepa:
                rho = np.hypot(P[:, 0], P[:, 1]); th = np.arctan2(P[:, 1], P[:, 0])
                d = np.abs(np.angle(np.exp(1j * (th - fasi[0]))) * rho - 0.004 * np.sin(rho * 60))
                c = LG.mescola(c, smooth(0.005, 0.0, d) * smooth(occhio, occhio * 1.3, rho), SC_([0.05, 0.045, 0.04]), 0.9)
            return c
        def posa(P):
            Q = P
            if posa_extra: Q = posa_extra(Q)
            return Q + np.asarray(centro, float)
        o = solido(LG, nome, bm, 0.006, col, m_pietra, locale=locale, posa=posa)
        if POLV > 0.15:                                                  # farina sopra e sull'orlo (nel mondo, dopo la posa)
            from mestieri_comune import colora
            P, N, k = LG.curvatura(o); Pl = P - np.asarray(centro, float)
            c = col(Pl if not posa_extra else Pl, N, k); c = LG.mescola(c, farina_q(P, N) * 1.1, FARINA, 1.0)
            o.data.color_attributes.remove(o.data.color_attributes["Col"]); colora(o, c)
        for cz in ((h * 0.25, h * 0.75) if (cerchiata and pietra == "pietra_francese") else ((h * 0.5,) if cerchiata else ())):
            # due cerchi sulla pietra francese (conci murati a gesso), uno sulla corrente crepata
            bmh = giro_bm(anello_rz(r - 0.002, r + 0.012, cz - 0.03, cz + 0.03), 96)
            ferro(nome + f"_cerchio_{cz:.3f}", bmh, posa=posa, seme=seme + 1, ruggine=0.6)
            bmk = trave(0.05, 0.03, 0.08, centrata=True)              # serrafilo del cerchio
            ferro(nome + f"_serra_{cz:.3f}", bmk, posa=lambda P, cz=cz: posa(P + [r + 0.02, 0, cz]), seme=seme + 2)
        return o

    # ------------------------------------------------------------------ ruote a pioli e lanterne
    def ruota_pioli(nome, Rr, posa, n_pioli, seme, pioli_su_faccia=True, bracci="incrociati", ra=0.25, larga=0.17, spessa=0.2, rimp=False):
        """Ruota a pioli (ruota del capo, ruota del maneggio): corona di quarti in due strati coi giunti sfalsati, bracci
        a incastro attorno all'albero (bracci «a tenaglia»: due coppie parallele che stringono l'albero coi cunei),
        pioli conficcati nella faccia (sporgono lungo +z locale) o nell'orlo (radiali). Costruita col suo asse su Z locale."""
        nq = 6 if Rr < 1.0 else 8; g = np.random.default_rng(seme); out = []
        for strato in (0, 1):
            off = (math.pi / nq) * strato
            for q in range(nq):
                a0 = 2 * math.pi * q / nq + off + 0.004; a1 = 2 * math.pi * (q + 1) / nq + off - 0.004
                z0 = strato * spessa / 2; z1 = z0 + spessa / 2 - 0.002
                bm = giro_bm(anello_rz(Rr - larga, Rr, z0, z1), 64, a0, a1)
                out.append(W(f"{nome}_quarto_{strato}_{q}", bm, 0, posa=posa, spigoli=0.003, lucido=0.0))
        # bracci: due coppie, una per strato, che si incrociano attorno all'albero
        bw = 0.11 if Rr > 1.2 else 0.09
        for strato, ang in ((0, 0.0), (1, math.pi / 2)):
            for s in (-1, 1):
                d = ra + bw / 2
                L = 2 * math.sqrt(max((Rr - larga * 0.5) ** 2 - d ** 2, 0.1))
                bm = trave(L, bw, spessa / 2 - 0.004, centrata=True)
                pz = lambda P, s=s, d=d, ang=ang, strato=strato: posa(ruota(P + [0, s * d, strato * spessa / 2 + spessa / 4], "z", ang))
                W(f"{nome}_braccio_{strato}_{s}", bm, 0, posa=pz, spigoli=0.003)
        for j in range(4):                                               # cunei fra bracci e albero
            a = j * math.pi / 2 + math.pi / 4
            bm = trave(0.08, 0.05, spessa * 0.9, centrata=True)
            W(f"{nome}_cuneo_{j}", bm, 0, posa=lambda P, a=a: posa(ruota(P + [ra * 1.15, 0, spessa / 2], "z", a)), spigoli=0.002)
        # pioli: gambo quadro conficcato, testa tonda consumata sul fianco che spinge
        bm = bmesh.new(); bm_n = bmesh.new(); nuovi = set(g.choice(n_pioli, max(1, n_pioli // 7), replace=False)) if rimp else set()
        for i in range(n_pioli):
            a = 2 * math.pi * i / n_pioli
            if pioli_su_faccia:
                pr = trave(LP + spessa * 0.5, 0.05, 0.055, x0=0.0, rastremata=0.85)
                Q = lambda P, a=a: ruota(ruota(P, "y", -math.pi / 2) + [Rr - larga / 2, 0, spessa * 0.5], "z", a)
            else:
                pr = trave(LP + larga * 0.5, 0.055, 0.05, x0=0.0, rastremata=0.85)
                Q = lambda P, a=a: ruota(P + [Rr - larga * 0.5, 0, spessa / 2], "z", a)
            me = bpy.data.meshes.new("_p"); pr.to_mesh(me); pr.free()
            P = np.array([v.co[:] for v in me.vertices]); P = Q(P); me.vertices.foreach_set("co", P.ravel())
            (bm_n if i in nuovi else bm).from_mesh(me); bpy.data.meshes.remove(me)
        def consumo(P, N):                                               # testa arrotondata e lisa
            return P
        W(f"{nome}_pioli", bm, 2, posa=posa, voxel=0.005, spigoli=0.004)
        if nuovi:
            W(f"{nome}_pioli_nuovi", bm_n, 2, posa=posa, voxel=0.005, spigoli=0.001,
              extra=lambda P, N, c: c * 1.35 + 0.03)                       # pioli rimpiazzati: legno fresco, più chiaro
        return out

    def lanterna(nome, rL, h, n_f, posa, seme):
        """Lanterna a fuselli: due dischi di tavole incrociate cerchiati, fuselli tondi fra i due, foro quadro per il fuso."""
        for j, z in enumerate((0.0, h)):
            for s, ang in ((0, 0.0), (1, math.pi / 2)):                  # due tavole incrociate per disco, a mezzo legno
                bm = trave(2 * (rL + 0.07), 0.16, 0.04, centrata=True)
                W(f"{nome}_disco_{j}_{s}", bm, 0, posa=lambda P, z=z, ang=ang, s=s, j=j: posa(ruota(P, "z", ang) + [0, 0, z + (0.02 if s else -0.02) * (1 if j else -1)]), spigoli=0.002)
            bm = giro_bm([(rL + 0.04, -0.045), (rL + 0.07, -0.045), (rL + 0.07, 0.045), (rL + 0.04, 0.045)], 48)
            W(f"{nome}_corona_{j}", bm, 0, posa=lambda P, z=z: posa(P + [0, 0, z]), spigoli=0.002)
            bmh = giro_bm(anello_rz(rL + 0.07, rL + 0.078, -0.03, 0.03), 64)
            ferro(f"{nome}_cerchio_{j}", bmh, posa=lambda P, z=z: posa(P + [0, 0, z]), seme=seme + j)
        bm = bmesh.new()
        for i in range(n_f):
            a = 2 * math.pi * i / n_f
            t = LG.tornio([(-0.06, 0.03), (0.0, 0.034), (h * 0.5, 0.036), (h, 0.034), (h + 0.06, 0.03)], 10)
            me = bpy.data.meshes.new("_f"); t.to_mesh(me); t.free()
            P = np.array([v.co[:] for v in me.vertices]) + [rL * math.cos(a), rL * math.sin(a), 0]; me.vertices.foreach_set("co", P.ravel())
            bm.from_mesh(me); bpy.data.meshes.remove(me)
        W(f"{nome}_fuselli", bm, 2, posa=posa, voxel=0.005, spigoli=0.003)

    def albero(nome, a, b, raggio, seme, cerchi=True):
        """Albero squadrato a otto facce (quercia), cerchi di ferro alle teste, perni (gudgeon) che escono."""
        a, b = np.asarray(a, float), np.asarray(b, float); d = b - a; L = float(np.linalg.norm(d))
        yaw = math.atan2(d[1], d[0]); pit = math.atan2(d[2], math.hypot(d[0], d[1]))
        ps = lambda P: ruota(ruota(P, "y", -pit), "z", yaw) + a
        pts = [(raggio * math.cos(2 * math.pi * k / 8 + math.pi / 8), raggio * math.sin(2 * math.pi * k / 8 + math.pi / 8)) for k in range(8)]
        bm = LG.prisma(pts, 0.0, L)
        W(nome, bm, 2, posa=lambda P: ps(ruota(P, "y", math.pi / 2)), voxel=0.008, spigoli=0.006)
        if cerchi:
            for j, t in enumerate((0.06, 0.16, L - 0.16, L - 0.06)):
                bmh = giro_bm(anello_rz(raggio * 0.98, raggio * 1.02, -0.025, 0.025), 32)
                ferro(f"{nome}_cerchio_{j}", bmh, posa=lambda P, t=t: ps(ruota(P, "y", math.pi / 2) + [t, 0, 0]), seme=seme + j, ruggine=0.5)
        return ps, L

    # ------------------------------------------------------------------ geometria per forza
    ALTO_MURO = 4.2; LIBERO = 0.0
    DOV = {}                                                             # posti notevoli (per aggancio e oggetti a terra)
    YS = -1.35                                                           # centro delle macine (y)
    if forza == "acqua_ruota_verticale":
        YF = -0.95                                                       # faccia della ruota a pioli (base dei pioli)
        YS = YF - LP * 0.55 - RL                                         # asse della lanterna e delle macine
        ZL = ZP - 0.40                                                   # centro della lanterna
        ZA = ZL - RP                                                     # albero
        if ZA - RP < -1.2: ZA = -1.2 + RP; ZL = ZA + RP; ZP = ZL + 0.40
    elif forza in ("vento_a_cavalletto", "animale_a_giro"):
        YF = -0.95 if forza == "vento_a_cavalletto" else -1.05
        YS = YF - LP * 0.55 - RL
        ZL = ZP + HG + HC + 0.38                                          # lanterna sopra la corrente: il fuso sale
        ZA = ZL + RP
    else:
        YS = -1.25; ZL = None; ZA = None
    NC = 2 if coppie == "due_coppie" else 1
    ZSB = ZP                                                             # base della giacente
    MACINE.append((0.0, YS, ZSB + HG + HC))

    # ------------------------------------------------------------------ muro di fondo e pavimento
    LARGO = max(2 * RP + 2.6, DM + 3.2, 4.4)
    X0 = -LARGO / 2
    DX = max(2 * RP + 0.9, DM + 1.3) + 0.9                               # due coppie: il secondo mulino (con la sua ruota) a destra del primo
    if NC == 2: LARGO += DX; MACINE.append((DX, YS, ZSB + HG + HC))
    FONDO = 4.6 if forza != "animale_a_giro" else (abs(YF) + 2 * RG + 2.2 + 1.6)
    tipo_muro = "legno" if forza == "vento_a_cavalletto" else ("pietra_locale" if rr.random() < 0.55 else "intonaco")
    pav_tipo = "legno" if forza == "vento_a_cavalletto" else "terra"
    DOV["muro"] = tipo_muro
    FORO = None                                                          # foro dell'albero nel muro (x, z, raggio)
    if forza == "acqua_ruota_verticale": FORO = (0.0, ZA, RA + 0.06)
    if forza == "vento_a_cavalletto": FORO = (0.0, None, RA + 0.05)

    # ------------------------------------------------------------------ albero e ruota
    PRIMA = set(o.name for o in bpy.data.objects)                       # da qui: la macchina (si copia per la seconda coppia)
    PITCH = 0.0
    if forza == "acqua_ruota_verticale":
        a_ = np.array([0.0, 0.35, ZA]); b_ = np.array([0.0, YF + 0.24, ZA])
        ps_alb, L_alb = albero("albero", a_, b_, RA, SEME + 10)
        # cuscinetto sul dormiente accanto al muro: ceppo di quercia con la sella, lastra di bronzo/ pietra dura sotto il perno
        W("cuscinetto", trave(0.5, 0.32, 0.22, centrata=True), 0, posa=posa_rt(0, (0, -0.32, ZA - RA - 0.11)), spigoli=0.004)
        W("dormiente", trave(1.6, 0.3, 0.26, centrata=True), 0, posa=posa_rt(0, (0, -0.32, ZA - RA - 0.35)), spigoli=0.004)
        posa_ruota = lambda P: ruota(P, "x", math.pi / 2) + [0, YF + 0.2, ZA]     # asse Z locale → -y, pioli verso chi guarda
        ruota_pioli("ruota_a_pioli", RP, posa_ruota, NP, SEME + 20, True, ra=RA, rimp="pioli_rimpiazzati" in segni)
        FOSSA = (-(RP + 0.3), RP + 0.3, YF - 0.25, YF + 0.55, min(ZA - RP - 0.12, -0.15))
    elif forza == "vento_a_cavalletto":
        PITCH = math.radians(rr.uniform(6, 10))                         # l'albero delle vele sale verso il petto della cassa
        z_muro = ZA + math.tan(PITCH) * abs(YF + 0.2); FORO = (0.0, z_muro, RA + 0.05)
        a_ = np.array([0.0, 0.4, z_muro + math.tan(PITCH) * 0.4]); b_ = np.array([0.0, -3.0, ZA - math.tan(PITCH) * (3.0 - abs(YF + 0.2))])
        ps_alb, L_alb = albero("albero_delle_vele", a_, b_, RA, SEME + 10)
        posa_ruota = lambda P: ruota(ruota(P, "x", math.pi / 2), "x", -PITCH) + [0, YF + 0.2, ZA]
        ruota_pioli("ruota_del_capo", RP, posa_ruota, NP, SEME + 20, True, ra=RA, rimp="pioli_rimpiazzati" in segni)
        # trave del petto (collo) e trave di coda con i loro cuscinetti
        W("trave_del_petto", trave(LARGO - 0.2, 0.3, 0.34, centrata=True), 0, posa=posa_rt(0, (0, -0.2, z_muro - RA - 0.2)), spigoli=0.004)
        zc = b_[2] + 0.2
        W("trave_di_coda", trave(LARGO - 0.2, 0.28, 0.3, centrata=True), 0, posa=posa_rt(0, (0, -2.75, zc - RA - 0.2)), spigoli=0.004)
        for s in (-1, 1):
            W(f"ritto_di_coda_{s}", trave(zc - RA - 0.35, 0.22, 0.22, x0=0.0), 0, posa=lambda P, s=s: ruota(P, "y", -math.pi / 2) + [s * (LARGO / 2 - 0.35), -2.75, 0], spigoli=0.004)
        FOSSA = None
    elif forza == "animale_a_giro":
        # ruota del capo sull'albero di rinvio (orizzontale, lungo y) che viene dal maneggio
        YC = YF - 1.6 - RG                                               # centro del giro della bestia
        RGR = rr.uniform(1.2, 1.5)
        ZA = max(ZA, 2.25 + 0.2 + LP + 0.2)                              # la grande ruota deve stare sopra la testa della bestia (≥ 2,25 m)
        ZG = ZA - (0.2 + LP + 0.2) + 0.2                                 # grande ruota coi pioli in su: i fuselli bassi del rinvio poggiano sui pioli
        ZL = ZA - RP; ZP = ZL - 0.38 - HC - HG; ZSB = ZP; MACINE[0] = (0.0, YS, ZSB + HG + HC)
        a_ = np.array([0.0, -0.3, ZA]); b_ = np.array([0.0, YC + RGR + 0.25, ZA])
        ps_alb, L_alb = albero("albero_di_rinvio", a_, b_, min(RA, 0.2), SEME + 10)
        posa_ruota = lambda P: ruota(P, "x", math.pi / 2) + [0, YF + 0.2, ZA]
        ruota_pioli("ruota_del_capo", RP, posa_ruota, NP, SEME + 20, True, ra=min(RA, 0.2), rimp="pioli_rimpiazzati" in segni)
        # lanterna del rinvio sopra i pioli della grande ruota
        lanterna("lanterna_del_rinvio", 0.22, 0.32, 8, lambda P: ruota(P, "x", math.pi / 2) + [0, YC + RGR - 0.03 + 0.16, ZA], SEME + 40)
        # albero ritto del maneggio, grande ruota, timone
        for j, (zz0, zz1) in enumerate(((0.0, ZG + 0.9),)):
            W("albero_ritto", LG.prisma([(0.2 * math.cos(2 * math.pi * k / 8 + math.pi / 8), 0.2 * math.sin(2 * math.pi * k / 8 + math.pi / 8)) for k in range(8)], zz0, zz1),
              2, posa=posa_rt(0, (0, YC, 0)), voxel=0.008, spigoli=0.006)
        ruota_pioli("grande_ruota", RGR, lambda P: P + [0, YC, ZG - 0.2], int(round(RGR * 2 * math.pi / PASSO)), SEME + 30, True, ra=0.2)
        # trave alta che tiene il perno dell'albero ritto e il cuscinetto del rinvio, sui due ritti fuori dal giro
        ZT = ZA + 0.45
        W("trave_alta", trave(2 * RG + 1.6, 0.3, 0.32, centrata=True), 0, posa=posa_rt(0, (0, YC, ZT)), spigoli=0.004)
        for s in (-1, 1):
            W(f"ritto_alto_{s}", trave(ZT - 0.16, 0.26, 0.26, x0=0.0), 0, posa=lambda P, s=s: ruota(P, "y", -math.pi / 2) + [s * (RG + 0.6), YC, 0], spigoli=0.004)
        W("staffa_del_rinvio", trave(ZT - ZA - 0.05, 0.14, 0.18, x0=0.0), 0, posa=lambda P: ruota(P, "y", -math.pi / 2) + [0.0, YC + RGR + 0.15, ZA + min(RA, 0.2)], spigoli=0.003)
        # timone (stanga della bestia) con la saetta che sale alla ruota, bilancino in punta
        zt = 1.05; ang_t = rr.uniform(-0.6, 0.6) + math.pi
        W("timone", trave(RG + 0.2, 0.14, 0.16, x0=0.15), 0, posa=lambda P: ruota(P + [0, 0, 0], "z", ang_t) + [0, YC, zt], spigoli=0.004, lucido=1.0)
        a2 = np.array([math.cos(ang_t) * 1.3, YC + math.sin(ang_t) * 1.3, zt + 0.08]); b2 = np.array([math.cos(ang_t) * 0.22, YC + math.sin(ang_t) * 0.22, ZG - 0.35])
        bm, ps = trave_fra(a2, b2, 0.1, 0.1); W("saetta_del_timone", bm, 0, posa=ps, spigoli=0.003)
        pt = np.array([math.cos(ang_t) * (RG + 0.3), YC + math.sin(ang_t) * (RG + 0.3), zt - 0.12])
        W("bilancino", trave(0.75, 0.06, 0.06, centrata=True), 0, posa=lambda P: ruota(P, "z", ang_t + math.pi / 2) + pt, spigoli=0.002, lucido=1.0)
        ferro("catena_del_timone", tubo([[0, 0, 0], [0, 0, -0.06], [0, 0, -0.12]], 0.008, 6), posa=lambda P: P + pt + [0, 0, 0.04], seme=33)
        # perno a terra: macigno con la ralla
        solido(LG, "ralla", sasso(0.32, SEME + 34, (1.2, 1.1, 0.35), sub=3), 0.012, c_macina(SEME + 34), m_pietra, posa=posa_rt(0, (0, YC, 0.02)))
        DOV["bestia"] = {"centro": [0.0, round(YC, 3)], "raggio_m": round(RG, 2), "timone_alto_m": zt, "angolo_timone": round(ang_t, 3)}
        FOSSA = None
    else:                                                                # ruota orizzontale nella gora
        FOSSA = (-1.0, 1.0, YS - 0.95, 0.0, -1.1)

    # ------------------------------------------------------------------ fossa o gora nel pavimento
    def faccia_terra(nome, x0, y0, L, D, z, seme, buco=None):
        """Pavimento di terra battuta (o di tavole) con la farina, il passaggio battuto e un eventuale buco (fossa)."""
        U, V, dep, col = MU.superficie(pav_tipo, L, D, seme, du=0.012 if forza == "animale_a_giro" else 0.01)
        X = U + x0; Y = V + y0
        Pw = np.stack([X.ravel(), Y.ravel(), np.zeros(X.size)], -1); Nw = np.tile([0, 0, 1.0], (X.size, 1))
        q = farina_q(Pw, Nw).reshape(X.shape); col = col * (1 - q[..., None]) + FARINA * q[..., None]
        if forza == "animale_a_giro":                                    # pista battuta della bestia: anello più scuro e calpestato
            d = np.abs(np.hypot(X, Y - DOV["bestia"]["centro"][1]) - RG)
            m = smooth(0.45, 0.1, d) * (0.75 + 0.25 * vrum(X.shape, 10, seme + 4))
            col = col * (1 - 0.35 * m)[..., None]; dep = dep - 0.012 * m
            zz = (np.sin(np.arctan2(Y - DOV["bestia"]["centro"][1], X) * RG / 0.16 * 2 * math.pi) > 0.85) * smooth(0.18, 0.05, d)   # impronte
            dep = dep - 0.01 * zz; col = col * (1 - 0.2 * zz)[..., None]
        msk = None
        for (bx0, bx1, by0, by1) in (buco or []):
            m_ = ~((X > bx0) & (X < bx1) & (Y > by0) & (Y < by1)); msk = m_ if msk is None else (msk & m_)
        from porta import lastra
        from finestra import piazza
        return lastra(nome, U, V, dep, col, piazza((x0, y0, z), (1, 0, 0), (0, 1, 0), (0, 0, 1)), 0.15, maschera=msk, ruvido=0.9)

    fos_xy = (FOSSA[0], FOSSA[1], FOSSA[2], FOSSA[3]) if FOSSA else None
    if FOSSA:
        fx0, fx1, fy0, fy1, fz = FOSSA; prof = -fz
        lining = "pietra_locale"
        for nome_, O, ax, an, L_ in (("fossa_dietro", (fx1, fy1, fz), (-1, 0, 0), (0, -1, 0), fx1 - fx0), ("fossa_davanti", (fx0, fy0, fz), (1, 0, 0), (0, 1, 0), fx1 - fx0),
                                     ("fossa_sx", (fx0, fy1, fz), (0, -1, 0), (1, 0, 0), fy1 - fy0), ("fossa_dx", (fx1, fy0, fz), (0, 1, 0), (-1, 0, 0), fy1 - fy0)):
            MU.faccia_piana(nome_, lining, O, ax, (0, 0, 1), an, L_, prof, SEME + sum(map(ord, nome_)) % 89, du=0.01,
                            extra=lambda U, V, d, c: (d, c * (0.55 + 0.45 * smooth(0, prof * 0.6, V))[..., None] * np.where(V < prof * 0.35, 0.75, 1.0)[..., None]))
        # acqua ferma (verticale) o corrente (orizzontale) sul fondo
        bm = bmesh.new()
        n_u, n_v = 40, 20
        vs = [[bm.verts.new((fx0 + (fx1 - fx0) * i / (n_u - 1), fy0 + (fy1 - fy0) * j / (n_v - 1), fz + 0.12)) for j in range(n_v)] for i in range(n_u)]
        for i in range(n_u - 1):
            for j in range(n_v - 1): bm.faces.new((vs[i][j], vs[i + 1][j], vs[i + 1][j + 1], vs[i][j + 1]))
        corr = forza == "acqua_ruota_orizzontale"
        solido(LG, "acqua_della_fossa", bm, 0, lambda P, N, k: np.repeat(SC_(TINTE["acqua_scura"])[None], len(P), 0) * (1 + 0.15 * LG.rumore(P, 4, 3, 2))[:, None], m_acqua,
               locale=lambda P, N: P + [0, 0, 1] * ((0.012 if corr else 0.003) * LG.rumore(P * [1, 3 if corr else 1, 1], 9, 4, 3))[:, None])

    # ------------------------------------------------------------------ muro di fondo (col foro dell'albero)
    from porta import lastra
    from finestra import piazza
    def fai_muro(FORI):
      def maschera_foro(U, V):
        if not FORI: return None
        m = np.ones(U.shape, bool)
        for (x, z, r) in FORI: m &= np.hypot(U + X0 - x, V - z) > r
        return m
      U_, V_, dep_, col_ = MU.superficie(tipo_muro, LARGO, ALTO_MURO, SEME + 2, du=0.01)
      Xm = U_ + X0
      Pw = np.stack([Xm.ravel(), np.zeros(Xm.size), V_.ravel()], -1); Nw = np.tile([0, -1.0, 0], (Xm.size, 1)); Nw[:, 2] = 0.3
      q = farina_q(Pw, Nw / np.linalg.norm(Nw, axis=1, keepdims=True)).reshape(Xm.shape) * 0.6
      col_ = col_ * (1 - q[..., None]) + FARINA * q[..., None]
      for FO in FORI:                                                       # alone d'acqua e di unto attorno al foro
        d = np.hypot(Xm - FO[0], V_ - FO[1]); m = smooth(FO[2] + 0.35, FO[2], d)
        col_ = col_ * (1 - 0.35 * m)[..., None]
        if forza == "acqua_ruota_verticale":
            col_ = col_ * (1 - 0.25 * smooth(FO[1] + 0.2, -0.5, V_) * smooth(1.2, 0.3, np.abs(Xm - FO[0])))[..., None]
      lastra("muro_di_fondo", U_, V_, dep_, col_, piazza((X0, 0.0, 0.0), (1, 0, 0), (0, 0, 1), (0, -1, 0)), 0.15, maschera=maschera_foro(U_, V_), ruvido=0.88)
      for jf, FO in enumerate(FORI):                                        # spalla del foro: anello di pietra o di tavole nello spessore
        x, z, r = FO
        o = MU.anello(f"foro_spalla_{jf}", tipo_muro if tipo_muro != "legno" else "legno", x, 0.0, 0.0, r, 0.4, SEME + 3, du=0.01, dentro=True)
        if o is not None:
            P, N = LG.leggi(o)
            Q = np.stack([P[:, 0], P[:, 2] - 0.0 + 0.0, P[:, 1]], -1)       # anello ritto: il suo asse va lungo y
            Q[:, 1] = P[:, 2] * 1.0; Q = np.stack([P[:, 0], P[:, 2], P[:, 1] + z], -1)
            LG.scrivi(o, Q)

    # ------------------------------------------------------------------ appoggio delle macine
    PIANO = ZSB                                                          # quota su cui posa la giacente
    def castello(x_c, y_c, z_top, larg, fondo, tav, seme):
        """Castello di travi (hurst): quattro ritti, correnti in alto lungo x e y, saette, travicelli sotto la giacente;
        tav=True aggiunge l'impiantito di tavole su tutto il piano, la scala a pioli e la ringhiera."""
        sx, sy = larg / 2, fondo / 2; tr = 0.24
        for i, (dx, dy) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
            W(f"castello_ritto_{i}", trave(z_top - tr, 0.24, 0.24, x0=0.0), 0, posa=lambda P, dx=dx, dy=dy: ruota(P, "y", -math.pi / 2) + [x_c + dx * sx, y_c + dy * sy, 0], spigoli=0.004)
            for s, (ax, ay) in enumerate(((1, 0), (0, 1))):              # saette
                a = np.array([x_c + dx * sx, y_c + dy * sy, z_top - tr - 0.55]); b = a + [-dx * 0.5 * ax, -dy * 0.5 * ay, 0.45]
                bm, ps = trave_fra(a - [0, 0, 0], b, 0.12, 0.12); W(f"castello_saetta_{i}_{s}", bm, 0, posa=ps, spigoli=0.003)
        for s in (-1, 1):
            W(f"castello_corrente_x_{s}", trave(larg + 0.5, 0.26, tr, centrata=True), 0, posa=posa_rt(0, (x_c, y_c + s * sy, z_top - tr / 2)), spigoli=0.004)
            W(f"castello_corrente_y_{s}", trave(fondo + 0.4, 0.24, tr * 0.9, centrata=True), 0, posa=posa_rt(math.pi / 2, (x_c + s * sx, y_c, z_top - tr * 1.45)), spigoli=0.004)
        for j in range(5 if tav else 3):                                 # travicelli sotto la giacente
            xx = x_c + (j - (2 if tav else 1)) * (0.42 if tav else RM * 0.55)
            W(f"castello_travicello_{j}", trave(fondo + 0.22, 0.16, 0.16, centrata=True), 0, posa=posa_rt(math.pi / 2, (xx, y_c, z_top + 0.08)), spigoli=0.003)
        top = z_top + 0.16
        if tav:
            bt = 0.24; n = int((larg + 0.6) / bt); g = np.random.default_rng(seme)
            for k in range(n):
                w = bt - g.uniform(0.004, 0.012); xx = x_c - (larg + 0.6) / 2 + (k + 0.5) * bt
                W(f"impiantito_{k}", trave(fondo + 0.4, w, 0.035, centrata=True), 1 if False else 0, posa=posa_rt(math.pi / 2, (xx, y_c, top + 0.0175)), spigoli=0.002)
            top += 0.035
            # scala a pioli appoggiata al castello, davanti a sinistra (del pezzo)
            ya = y_c - sy - 0.55; xs = x_c - sx + 0.25; ang = math.atan2(top, 0.55 + 0.1)
            for s in (-1, 1):
                a = np.array([xs + s * 0.22, ya, 0.0]); b = np.array([xs + s * 0.22, y_c - sy - 0.05, top + 0.5])
                bm, ps = trave_fra(a, b, 0.07, 0.05); W(f"scala_staggio_{s}", bm, 0, posa=ps, spigoli=0.002, lucido=0.8)
            for k in range(int(top / 0.28)):
                t = (k + 1) * 0.28 / (top + 0.5); p = np.array([xs, ya + t * (y_c - sy - 0.05 - ya), t * (top + 0.5)])
                W(f"scala_piolo_{k}", LG.tornio([(-0.25, 0.017), (0.0, 0.02), (0.25, 0.017)], 8), 2, posa=lambda P, p=p: ruota(P, "y", math.pi / 2) + p, voxel=0.004, spigoli=0.002, lucido=1.0)
        return top

    def zoccolo(x_c, y_c, z_top, larg, fondo, seme, arco=True):
        """Zoccolo in muratura sotto le macine; sul davanti un arco basso per mettere mano a fuso e regolazione."""
        tm = MU.FM and ("pietra_locale" if tipo_muro != "intonaco" else "intonaco")
        hx, hy = larg / 2, fondo / 2; hb = min(z_top * 0.75, 0.95); wb = min(0.75, larg * 0.4)
        def msk(U, V):
            if not arco: return None
            c = U - larg / 2; return ~((np.abs(c) < wb / 2) & (V < hb - wb / 2 + np.sqrt(np.clip((wb / 2) ** 2 - c ** 2, 0, None))))
        U, V, dep, col = MU.superficie(tm, larg, z_top, seme, du=0.008)
        lastra("zoccolo_davanti", U, V, dep, col, piazza((x_c - hx, y_c - hy, 0), (1, 0, 0), (0, 0, 1), (0, -1, 0)), 0.15, maschera=msk(U, V), ruvido=0.88)
        MU.faccia_piana("zoccolo_sx", tm, (x_c - hx, y_c + hy, 0), (0, -1, 0), (0, 0, 1), (-1, 0, 0), fondo, z_top, seme + 1)
        MU.faccia_piana("zoccolo_dx", tm, (x_c + hx, y_c - hy, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0), fondo, z_top, seme + 2)
        MU.faccia_piana("zoccolo_dietro", tm, (x_c + hx, y_c + hy, 0), (-1, 0, 0), (0, 0, 1), (0, 1, 0), larg, z_top, seme + 3)
        MU.faccia_piana("zoccolo_sopra", "lastra_pietra", (x_c - hx, y_c - hy, z_top), (1, 0, 0), (0, 1, 0), (0, 0, 1), larg, fondo, seme + 4)
        if arco:                                                         # intradosso dell'arco
            for s in (-1, 1):
                MU.faccia_piana(f"zoccolo_spalla_{s}", tm, (x_c + s * wb / 2, y_c - hy, 0), (0, 1, 0), (0, 0, 1), (-s, 0, 0), 0.3, hb - wb / 2, seme + 5 + s)
            bm = giro_bm([(wb / 2, 0.0), (wb / 2 + 0.005, 0.0), (wb / 2 + 0.005, 0.3), (wb / 2, 0.3)], 32, 0, math.pi)
            solido(LG, "zoccolo_volta", bm, 0, c_macina(seme + 7), m_pietra, posa=lambda P: ruota(P, "x", -math.pi / 2) + [x_c, y_c - hy, hb - wb / 2])
        return z_top

    if forza in ("acqua_ruota_verticale", "animale_a_giro"):
        larg = max(2 * RP + 0.7, DM + 0.9) if forza == "acqua_ruota_verticale" else DM + 1.0
        y_c = (YS + (-0.45)) / 2 if forza == "acqua_ruota_verticale" else YS; fondo = abs(-0.45 - YS) * 2 if forza == "acqua_ruota_verticale" else DM + 0.8
        y_c = YS + 0.1; fondo = max(DM + 0.8, 2 * abs(YS + 0.5))
        if appoggio == "zoccolo_in_muratura":
            if forza == "acqua_ruota_verticale":                       # sopra la ruota non si mura: castello sulla ruota, zoccolo solo ai lati
                appoggio_c = "castello_di_travi"; R.avvisi.append("zoccolo in muratura sopra la ruota a pioli: costruito il castello (la muratura chiuderebbe la ruota)")
                PIANO = castello(0, y_c, ZSB - 0.16, larg, fondo, False, SEME + 50)
            else: PIANO = zoccolo(0, YS, ZSB, DM + 0.6, DM + 0.6, SEME + 50, arco=False)
        else:
            PIANO = castello(0, y_c, ZSB - 0.16, larg, fondo, appoggio == "piano_su_travi_e_tavolato", SEME + 50)
    elif forza == "vento_a_cavalletto":
        PIANO = castello(0, YS, ZSB - 0.16, DM + 0.5, DM + 0.5, appoggio == "piano_su_travi_e_tavolato", SEME + 50)
    else:                                                                # ruota orizzontale: palco sopra la gora
        if appoggio == "zoccolo_in_muratura":
            PIANO = zoccolo(0, YS, ZSB, DM + 0.6, DM + 0.6, SEME + 50, arco=True)
        else:
            PIANO = castello(0, YS, ZSB - 0.16, DM + 0.6, DM + 0.6, True, SEME + 50)
    ZSB = PIANO; MACINE[0] = (0.0, YS, ZSB + HG + HC)

    # ------------------------------------------------------------------ macine, fuso, nottola, lanterna
    crepata = "crepa_cerchiata_di_ferro" in segni
    pietra_macina("giacente", RM, HG, OCCHIO * 0.75, (0.0, YS, ZSB), False, SEME + 60)
    ZC = ZSB + HG + 0.004
    pietra_macina("corrente", RM * 0.995, HC, OCCHIO, (0.0, YS, ZC), True, SEME + 61, faccia="giu", rabb_tipo=rabb, cerchiata=crepata or pietra == "pietra_francese", crepa=crepata)
    # fuso di ferro: dalla ralla sul ponte (sotto) o dalla lanterna (sopra), con la nottola a farfalla sotto la corrente
    if forza == "acqua_ruota_verticale":
        z_ponte = ZL - 0.32; z_fuso = (z_ponte + 0.05, ZC + 0.05)
        lanterna("lanterna", RL, 0.36, NF, lambda P: P + [0, YS, ZL - 0.18], SEME + 41)
    elif forza in ("vento_a_cavalletto", "animale_a_giro"):
        z_fuso = (ZC + 0.04, ZL + 0.32)
        lanterna("lanterna", RL, 0.36, NF, lambda P: P + [0, YS, ZL - 0.18], SEME + 41)
    else:
        z_fuso = (FOSSA[4] + 0.25, ZC + 0.05)
    ferro("fuso", LG.cilindro(0.032, z_fuso[0], z_fuso[1], 12), posa=lambda P: P + [0, YS, 0], seme=62, ruggine=0.3)
    if forza != "acqua_ruota_verticale" and forza != "acqua_ruota_orizzontale":
        ferro("fuso_quadro", trave(0.1, 0.07, 0.07, centrata=True), posa=lambda P: ruota(P, "y", math.pi / 2) + [0, YS, ZL + 0.25], seme=63)
    nott = bmesh.new()                                                   # nottola (farfalla di ferro nella sede sotto l'occhio)
    for s in (-1, 1):
        t = trave(OCCHIO * 1.2, 0.05, 0.03, x0=0.0, rastremata=0.8)
        me = bpy.data.meshes.new("_n"); t.to_mesh(me); t.free(); P = np.array([v.co[:] for v in me.vertices])
        if s < 0: P[:, 0] *= -1
        P[:, 0] += s * OCCHIO * 0.2; me.vertices.foreach_set("co", P.ravel()); nott.from_mesh(me); bpy.data.meshes.remove(me)
    ferro("nottola", nott, posa=lambda P: P + [0, YS, ZC + 0.02], seme=64)
    # battente (damsel): quadro di legno sopra il fuso dentro l'occhio, coi denti che scuotono la scarpa
    W("battente", trave(0.24, 0.1, 0.1, x0=0.0), 2, posa=lambda P: ruota(P, "y", -math.pi / 2) + [0, YS, ZC + HC - 0.06],
      extra=lambda P, N, c: c * (1 - 0.3 * (np.sin(P[:, 0] * 2 * math.pi / 0.06) > 0.6)[:, None]), spigoli=0.004, lucido=1.0)

    # ------------------------------------------------------------------ regolazione della luce fra le macine
    if forza == "acqua_ruota_verticale":
        # ponte (bridge tree) sotto la lanterna: imperniato da un lato sul dormiente, dall'altro appeso alla stanga
        LPn = 1.9; x_p0 = -LPn / 2
        W("ponte", trave(LPn, 0.22, 0.2, centrata=True), 0, posa=posa_rt(0, (0.0, YS, z_ponte - 0.1)), spigoli=0.004)
        W("ralla_del_ponte", trave(0.18, 0.18, 0.08, centrata=True), 0, posa=posa_rt(0, (0.0, YS, z_ponte + 0.04)), spigoli=0.002)
        W("sostegno_del_ponte", trave(z_ponte - 0.2, 0.2, 0.2, x0=0.0), 0, posa=lambda P: ruota(P, "y", -math.pi / 2) + [x_p0 + 0.1, YS, 0], spigoli=0.004)
        if regol == "stanga_e_ponte":
            xs = LPn / 2 - 0.12
            ferro("stanga", LG.cilindro(0.016, z_ponte - 0.2, ZSB + 0.55, 8), posa=lambda P: P + [xs, YS, 0], seme=65)
            a = np.array([xs - 0.05, YS, ZSB + 0.5]); b = np.array([xs + 0.8, YS - 0.3, ZSB + 0.62])
            bm, ps = trave_fra(a, b, 0.07, 0.07); W("leva_della_stanga", bm, 0, posa=ps, spigoli=0.002, lucido=1.0)
            solido(LG, "peso_della_leva", sasso(0.09, SEME + 66, (1.2, 1, 0.8)), 0, c_macina(SEME + 66), m_pietra, posa=posa_rt(0, b + [0.0, 0, 0.06]))
        elif regol == "cuneo_sotto_il_ponte":
            for j, xx in enumerate((x_p0 + 0.1, LPn / 2 - 0.12)):
                W(f"cuneo_del_ponte_{j}", LG.prisma([(-0.12, -0.05), (0.12, -0.05), (0.12, 0.05), (-0.12, 0.05)], 0, 0.06), 0, posa=posa_rt(0, (xx, YS - 0.02, z_ponte - 0.26)),
                  locale=lambda P, N: P * [1, 1, 1] - [0, 0, 0] + np.stack([0 * P[:, 0], 0 * P[:, 1], -P[:, 0] * 0.2 * (P[:, 2] > 0.03)], -1), spigoli=0.002)
            if regol == "cuneo_sotto_il_ponte":
                W("sostegno_del_ponte_dx", trave(z_ponte - 0.26, 0.2, 0.2, x0=0.0), 0, posa=lambda P: ruota(P, "y", -math.pi / 2) + [LPn / 2 - 0.12, YS, 0], spigoli=0.004)
    elif forza == "acqua_ruota_orizzontale":
        # ritrecine: mozzo, cucchiai a raggiera inclinati, la doccia che li batte; stanga che alza il ponte sotto la ruota
        zr = FOSSA[4] + 0.42; RR_ = min(0.75, (FOSSA[1] - FOSSA[0]) / 2 - 0.12)
        W("ritrecine_mozzo", LG.tornio([(-0.15, 0.13), (0.0, 0.16), (0.2, 0.16), (0.32, 0.12)], 16), 2, posa=posa_rt(0, (0, YS, zr - 0.1)), voxel=0.006, spigoli=0.003)
        nc = int(rr.integers(16, 22)); bm = bmesh.new()
        for i in range(nc):
            a = 2 * math.pi * i / nc
            t = LG.prisma([(0.12, -0.012), (RR_, -0.02), (RR_, 0.02), (0.12, 0.012)], -0.1, 0.12)
            me = bpy.data.meshes.new("_c"); t.to_mesh(me); t.free(); P = np.array([v.co[:] for v in me.vertices])
            P[:, 1] += (P[:, 0] - 0.12) * 0.15 * np.sign(P[:, 2]) ; P = ruota(ruota(P, "x", 0.5), "z", a)        # cucchiaio inclinato e incavato
            me.vertices.foreach_set("co", P.ravel()); bm.from_mesh(me); bpy.data.meshes.remove(me)
        W("ritrecine_cucchiai", bm, 0, posa=posa_rt(0, (0, YS, zr)), voxel=0.006, spigoli=0.003,
          extra=lambda P, N, c: c * (0.65 + 0.35 * smooth(-0.1, 0.1, P[:, 2]))[:, None])
        # doccia dell'acqua: canale di tavole dal muro giù fino ai cucchiai, con l'acqua che scorre
        a = np.array([RR_ * 0.9, -0.02, ZSB * 0.25]); b = np.array([RR_ * 0.85, YS + 0.25, zr + 0.18])
        for nm, oy, oz, wy, wz in (("fondo", 0, -0.11, 0.3, 0.03), ("sponda_sx", -0.15, 0, 0.03, 0.22), ("sponda_dx", 0.15, 0, 0.03, 0.22)):
            bm, ps = trave_fra(a, b, wy, wz); W(f"doccia_acqua_{nm}", bm, 0, posa=lambda P, ps=ps, oy=oy, oz=oz: ps(P + [0, oy, oz]), spigoli=0.002,
                                              extra=lambda P, N, c: c * 0.7)
        bm, ps = trave_fra(a + [0, 0, -0.06], b + [0, 0, -0.06], 0.24, 0.05)
        solido(LG, "acqua_della_doccia", bm, 0.01, lambda P, N, k: np.repeat(SC_(TINTE["acqua_chiara"])[None], len(P), 0) * (1 + 0.25 * LG.rumore(P, 25, 3, 4))[:, None], m_acqua, posa=ps,
               locale=lambda P, N: P + N * (0.008 * LG.rumore(P, 30, 3, 5))[:, None])
        # ponte sotto il ritrecine e stanga di sollevamento che sale al palco
        W("ponte", trave(1.6, 0.2, 0.18, centrata=True), 0, posa=posa_rt(0, (0, YS, FOSSA[4] + 0.2)), spigoli=0.004)
        if regol != "nessuna":
            ferro("stanga", LG.cilindro(0.016, FOSSA[4] + 0.2, ZSB + 0.6, 8), posa=lambda P: P + [0.72, YS, 0], seme=65)
            a = np.array([0.67, YS, ZSB + 0.55]); b = np.array([1.35, YS - 0.4, ZSB + 0.7])
            bm, ps = trave_fra(a, b, 0.07, 0.07); W("leva_della_stanga", bm, 0, posa=ps, spigoli=0.002, lucido=1.0)
    else:
        # vento e maneggio: la luce si regola alzando la ralla del fuso sul ponte sotto la giacente (stanga o cunei)
        z_pon = ZSB - 0.32
        if PIANO - (HG) > 0.3 or True:
            W("ponte", trave(DM + 0.4, 0.2, 0.18, centrata=True), 0, posa=posa_rt(0, (0.0, YS, max(z_pon, 0.12))), spigoli=0.004)
        if regol == "stanga_e_ponte":
            ferro("stanga", LG.cilindro(0.014, max(z_pon, 0.12), ZSB + HG + HC + 0.4, 8), posa=lambda P: P + [RM + 0.12, YS, 0], seme=65)
            ferro("volantino", giro_bm(anello_rz(0.06, 0.08, -0.012, 0.012), 24), posa=lambda P: P + [RM + 0.12, YS, ZSB + HG + HC + 0.38], seme=67)

    # ------------------------------------------------------------------ tino attorno alle macine
    RT = RM + 0.06; HT = HC + HG * 0.35 + 0.08; zt0 = ZSB + HG * 0.65
    if tino == "di_doghe_cerchiato":
        nd = int(2 * math.pi * RT / 0.11)
        for i, bm in enumerate(doghe(0.0, YS, RT + 0.025, RT + 0.025, HT, nd, SEME + 70, z0=zt0, spess=0.025)):
            W(f"tino_doga_{i}", bm, 2, voxel=0.005, spigoli=0.002)
        for j, zz in enumerate((zt0 + 0.05, zt0 + HT - 0.05)):
            W(f"tino_cerchio_{j}", giro_bm(anello_rz(RT + 0.026, RT + 0.04, zz - 0.025, zz + 0.025), 80), 0, posa=lambda P: P + [0, YS, 0], voxel=0.005, spigoli=0.001)
    elif tino == "di_tavole_a_poligono":
        nl = 8; ap = RT / math.cos(math.pi / nl) + 0.02
        for i in range(nl):
            a = 2 * math.pi * (i + 0.5) / nl; lato = 2 * ap * math.sin(math.pi / nl)
            for k in range(2):                                               # due tavole ritte per lato
                off = (k - 0.5) * lato / 2
                W(f"tino_tavola_{i}_{k}", trave(lato / 2 - 0.006, 0.025, HT, centrata=True), 2,
                  posa=lambda P, a=a, off=off: ruota(P + [0, 0, 0] + [off, 0, 0], "z", a + math.pi / 2) * 1.0 + [ap * math.cos(a) * math.cos(math.pi / nl), YS + ap * math.sin(a) * math.cos(math.pi / nl), zt0 + HT / 2], spigoli=0.002)
    if tino != "nessuno":                                                # coperchio del tino in due metà, col foro sopra l'occhio
        rh = OCCHIO * 1.9; Rc = RT + (0.04 if tino == "di_doghe_cerchiato" else 0.06); zc = zt0 + HT
        for s in (-1, 1):
            pts = [(s * rh * math.cos(t), rh * math.sin(t)) for t in np.linspace(-math.pi / 2, math.pi / 2, 12)][:: s] + \
                  [(s * Rc * math.cos(t), Rc * math.sin(t)) for t in np.linspace(math.pi / 2, -math.pi / 2, 30)][:: s]
            pts = [(x + s * 0.004, y) for x, y in pts]
            if s < 0: pts = pts[::-1]
            W(f"tino_coperchio_{s}", LG.prisma(pts, 0.0, 0.028), 1, posa=posa_rt(0, (0, YS, zc)), spigoli=0.002)
        ZTOP = zc + 0.028
    else: ZTOP = ZC + HC

    # ------------------------------------------------------------------ cavalletto, tramoggia, scarpa
    HP = rr.uniform(0.5, 0.62); LT = rr.uniform(0.62, 0.8); BT = 0.12
    SOTTO = forza == "acqua_ruota_verticale" or forza == "acqua_ruota_orizzontale"     # fuso che finisce nell'occhio (lanterna sotto o niente)
    xh, yh = (-0.12, YS + 0.05) if SOTTO else (-(RL + 0.5), YS + 0.05)  # col fuso che sale alla lanterna la tramoggia sta di lato
    zb = ZTOP + 0.32                                                     # bocca della tramoggia
    for i, (dx, dy) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):  # cavalletto: quattro gambe divaricate sul coperchio
        xg_ = xh + dx * (LT / 2 + 0.12); yg_ = yh + dy * (LT / 2 + 0.12)
        zg_ = ZTOP if math.hypot(xg_, yg_ - YS) < RT + 0.03 else (PIANO if math.hypot(xg_, yg_ - YS) < RM + 0.7 else 0.0)
        a = np.array([xg_, yg_, zg_]); b = np.array([xh + dx * (LT / 2 - 0.05), yh + dy * (LT / 2 - 0.05), zb + HP * 0.6])
        bm, ps = trave_fra(a, b, 0.06, 0.06); W(f"cavalletto_gamba_{i}", bm, 0, posa=ps, spigoli=0.002)
    for s in (-1, 1):
        W(f"cavalletto_traversa_{s}", trave(LT + 0.1, 0.06, 0.06, centrata=True), 0, posa=posa_rt(0, (xh, yh + s * (LT / 2 - 0.02), zb + HP * 0.6)), spigoli=0.002)
    for i in range(4):                                                   # quattro pareti a trapezio della tramoggia
        a = i * math.pi / 2
        p0 = np.array([-BT / 2, -BT / 2, 0.0]); p1 = np.array([BT / 2, -BT / 2, 0.0]); p2 = np.array([LT / 2, -LT / 2, HP]); p3 = np.array([-LT / 2, -LT / 2, HP])
        pts2 = [(-BT / 2, 0.0), (BT / 2, 0.0), (LT / 2, 1.0), (-LT / 2, 1.0)]
        sl = math.atan2((LT - BT) / 2, HP); Lf = math.hypot(HP, (LT - BT) / 2)
        bm = LG.prisma([(x, y * Lf) for x, y in pts2], 0.0, 0.022)
        W(f"tramoggia_parete_{i}", bm, 0, posa=lambda P, a=a, sl=sl: ruota(ruota(P, "x", math.pi / 2 - sl) + [0, -BT / 2, 0], "z", a) + [xh, yh, zb], spigoli=0.002,
          extra=lambda P, N, c: mix(c, smooth(Lf * 0.75, Lf, P[:, 1]) * 0.7, c * 0.75))
    # grano nella tramoggia: superficie a conca che scende verso la bocca, chicchi in rilievo
    bm = bmesh.new(); nn = 26; hg = HP * rr.uniform(0.55, 0.85); lg = BT + (LT - BT) * hg / HP - 0.02
    vs = [[bm.verts.new(((i / (nn - 1) - 0.5) * lg, (j / (nn - 1) - 0.5) * lg, 0.0)) for j in range(nn)] for i in range(nn)]
    for i in range(nn - 1):
        for j in range(nn - 1): bm.faces.new((vs[i][j], vs[i + 1][j], vs[i + 1][j + 1], vs[i][j + 1]))
    c_grano = lambda P, N, k: np.repeat(SC_(TINTE["grano"])[None], len(P), 0) * (0.8 + 0.3 * (np.sin(P[:, 0] * 900) * np.sin(P[:, 1] * 870) > 0.3))[:, None] * (1 + 0.1 * LG.rumore(P, 40, 3, 7))[:, None]
    solido(LG, "grano_nella_tramoggia", bm, 0, c_grano, m_grano, posa=posa_rt(0, (xh, yh, zb + hg)),
           locale=lambda P, N: P - [0, 0, 1] * (0.12 * np.exp(-(P[:, 0] ** 2 + P[:, 1] ** 2) / 0.03) - 0.002 * np.sin(P[:, 0] * 700) * np.sin(P[:, 1] * 690))[:, None])
    # scarpa: canaletta inclinata sotto la bocca che porta il grano nell'occhio, appesa a uno spago, battuta dal battente
    Ls = 0.55 if SOTTO else abs(xh) + 0.12; sl = math.radians(14 if SOTTO else 10); ps_s = lambda P: ruota(ruota(P, "y", sl), "z", 0.0) + [xh - 0.08, yh, zb - 0.07]
    for nm, oy, oz, wy, wz in (("fondo", 0, 0, 0.16, 0.018), ("sponda_sx", -0.08, 0.04, 0.016, 0.08), ("sponda_dx", 0.08, 0.04, 0.016, 0.08)):
        W(f"scarpa_{nm}", trave(Ls, wy, wz, x0=0.0), 0, posa=lambda P, oy=oy, oz=oz: ps_s(P + [0, oy, oz]), spigoli=0.002)
    if "scarpa_col_battente" in sopra:
        p_sp = ps_s(np.array([[0.02, 0.0, 0.05]]))[0]
        tubo_ = tubo([p_sp, p_sp + [-0.05, 0.0, 0.25], p_sp + [-0.05, 0.0, 0.45]], 0.004, 5)
        solido(LG, "spago_della_scarpa", tubo_, 0, lambda P, N, k: np.repeat(SC_(TINTE["spago"])[None], len(P), 0), m_fibra)
        W("bastone_della_scarpa", trave(0.35, 0.04, 0.03, x0=0.0), 0, posa=lambda P: ruota(P, "z", 0.3) + ps_s(np.array([[Ls * 0.92, 0.0, 0.03]]))[0], spigoli=0.002)
    # rivolo di grano dalla scarpa nell'occhio
    pts = [ps_s(np.array([[Ls, 0, 0.01]]))[0], [0.0, YS, ZTOP + 0.02]]
    solido(LG, "rivolo_di_grano", tubo([pts[0], (np.array(pts[0]) + np.array(pts[1])) / 2 - [0, 0, 0.02], pts[1]], 0.012, 6), 0, c_grano, m_grano)

    # ------------------------------------------------------------------ doccia della farina e cassone
    lato_d = -1 if forza != "animale_a_giro" else 1
    xa = lato_d * (RM + 0.75); ya = YS - 0.35
    HA, LA, WA = 0.72, 1.15, 0.6
    xak = xa + lato_d * 0.25; yak = YS - (0.2 if forza == "acqua_ruota_orizzontale" else 0.55)
    z_cass = 0.0 if ZSB > 0.9 or forza == "vento_a_cavalletto" else 0.0
    a = np.array([lato_d * (RT + 0.02), YS - 0.1, zt0 + 0.06]); b = np.array([xak, yak, HA + 0.12])
    if forza == "vento_a_cavalletto":
        b = np.array([lato_d * (RT + 0.55), YS - 0.3, max(ZSB * 0.5, 0.2)]); xak, yak = b[0] + lato_d * 0.3, b[1]
    for nm, oy, oz, wy, wz in (("fondo", 0, -0.07, 0.17, 0.02), ("sponda_sx", -0.085, 0, 0.018, 0.14), ("sponda_dx", 0.085, 0, 0.018, 0.14)):
        bm, ps = trave_fra(a, b, wy, wz); W(f"doccia_farina_{nm}", bm, 0, posa=lambda P, ps=ps, oy=oy, oz=oz: ps(P + [0, oy, oz]), spigoli=0.002)
    DOCCE.append((b[0], b[1]))
    CASSONE = "cassone_della_farina" in a_terra
    if CASSONE:
        zc0 = 0.0 if forza != "vento_a_cavalletto" else 0.0
        for nm, lx, ly, cx, cy in (("davanti", LA, 0.035, 0, -WA / 2), ("dietro", LA, 0.035, 0, WA / 2), ("sx", 0.035, WA, -LA / 2, 0), ("dx", 0.035, WA, LA / 2, 0)):
            n_ass = 3
            for k in range(n_ass):
                h_ = HA / n_ass
                W(f"cassone_{nm}_{k}", trave(lx, ly, h_ - 0.006, centrata=True), 0, posa=posa_rt(0, (xak + cx, yak + cy, zc0 + h_ * (k + 0.5))), spigoli=0.002)
        for i, (dx, dy) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
            W(f"cassone_ritto_{i}", trave(HA + 0.05, 0.07, 0.07, x0=0.0), 0, posa=lambda P, dx=dx, dy=dy: ruota(P, "y", -math.pi / 2) + [xak + dx * (LA / 2 - 0.04), yak + dy * (WA / 2 - 0.04), 0], spigoli=0.002)
        # cumulo di farina dentro, sotto la doccia
        bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=30, y_segments=18, size=0.5)
        for v in bm.verts:
            x, y = v.co.x * LA * 0.95, v.co.y * WA * 0.95 * 1.0
            dd = math.hypot(x - (b[0] - xak) * 0.6, (y - (b[1] - yak) * 0.6) * 1.4)
            v.co = (x, y, HA * 0.55 + 0.18 * math.exp(-(dd / 0.28) ** 2))
        solido(LG, "farina_nel_cassone", bm, 0, lambda P, N, k: np.repeat(FARINA[None], len(P), 0) * (0.95 + 0.05 * LG.rumore(P, 30, 3, 8))[:, None], m_grano,
               posa=posa_rt(0, (xak, yak, 0)))
        DOCCE.append((xak, yak))
    else:
        # senza cassone la doccia butta in un sacco aperto, col bordo rimboccato, appoggiato sotto la bocca
        Rs_, Hs_ = 0.24, 0.62
        solido(LG, "sacco_sotto_la_doccia", sacco_bm(Rs_, Hs_, SEME + 88, collo=False, pieghe=9), 0,
               colore_tela(TINTE["tela_lino"], SEME + 89, sporco=TINTE["terra"], sporco_forza=0.4, polvere=TINTE["farina"], polvere_forza=0.95), m_fibra,
               posa=posa_rt(0.4, (b[0], b[1], 0.0)))
        bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=12, y_segments=12, size=Rs_ * 0.85)
        for v in bm.verts:
            d = math.hypot(v.co.x, v.co.y); v.co.z = Hs_ * 0.88 + 0.06 * max(0, 1 - d / (Rs_ * 0.85))
        solido(LG, "farina_nel_sacco", bm, 0, lambda P, N, k: np.repeat(FARINA[None], len(P), 0), m_grano, posa=posa_rt(0, (b[0], b[1], 0)))
        xak, yak = b[0], b[1]; LA, WA = 0.5, 0.5


    # ------------------------------------------------------------------ seconda coppia: secondo mulino sotto lo stesso tetto, con la sua ruota
    # (Mills Archive: dove l'acqua bastava si mettevano due o tre mulini sotto un tetto, ognuno con la sua ruota).
    # Stessa costruzione, specchiata: la doccia e il cassone vanno dall'altra parte, le cose a terra cambiano.
    MACCHINA = [o for o in bpy.data.objects if o.name not in PRIMA]
    FORI = [FORO] if FORO and FORO[1] is not None else []
    FOSSE = [fos_xy] if fos_xy else []
    if NC == 2:
        for o in MACCHINA:
            o2 = o.copy(); o2.data = o.data.copy(); o2.name = o.name + "_2"; bpy.context.scene.collection.objects.link(o2)
            P, N = LG.leggi(o2); P[:, 0] = DX - P[:, 0]; LG.scrivi(o2, P)
            bm = bmesh.new(); bm.from_mesh(o2.data); bmesh.ops.reverse_faces(bm, faces=bm.faces); bm.to_mesh(o2.data); bm.free()
        if FORO and FORO[1] is not None: FORI.append((DX - FORO[0], FORO[1], FORO[2]))
        if fos_xy: FOSSE.append((DX - fos_xy[1], DX - fos_xy[0], fos_xy[2], fos_xy[3]))
        DOCCE.append((DX - xak, yak)); DOCCE.append((DX - b[0], b[1]))

    # ------------------------------------------------------------------ gru per le macine
    if "gru_per_le_macine" in sopra:
        xg = -(RM + 0.55) * -lato_d; yg = YS + 0.55
        hg_ = max(ZTOP + 1.4, 2.6)
        W("gru_palo", LG.prisma([(0.1 * math.cos(2 * math.pi * k / 8), 0.1 * math.sin(2 * math.pi * k / 8)) for k in range(8)], 0.0, hg_), 2, posa=posa_rt(0, (xg, yg, 0)), voxel=0.006, spigoli=0.004)
        a = np.array([xg, yg, hg_ - 0.1]); b = np.array([0.0, YS, hg_ - 0.1])
        bm, ps = trave_fra(a, b + (b - a) / (np.linalg.norm(b - a) + 1e-9) * 0.3, 0.12, 0.14); W("gru_braccio", bm, 0, posa=ps, spigoli=0.003)
        a2 = np.array([xg, yg, hg_ - 0.9]); bm, ps = trave_fra(a2, a + (b - a) * 0.55, 0.09, 0.09); W("gru_saetta", bm, 0, posa=ps, spigoli=0.003)
        # vite di legno col dado e il gancio, cavalletto di ferro (forca coi perni) appeso
        W("gru_vite", LG.tornio([(0, 0.05), (0.6, 0.05)], 12), 2, posa=posa_rt(0, (0.0, YS, hg_ - 0.75)), voxel=0.004, spigoli=0.001,
          locale=lambda P, N: P - N * (0.008 * (np.sin(np.arctan2(P[:, 1], P[:, 0]) + P[:, 2] * 2 * math.pi / 0.04) > 0.2))[:, None])
        fz = hg_ - 0.75
        pts = [[-RM - 0.04, 0, -0.5], [-RM - 0.04, 0, 0], [RM + 0.04, 0, 0], [RM + 0.04, 0, -0.5]]
        if fz - 0.5 > ZTOP + 0.1:
            ferro("gru_forca", tubo(pts, 0.018, 8), posa=lambda P: P + [0, YS, fz], seme=68)

    # ------------------------------------------------------------------ cose a terra
    G = np.random.default_rng(SEME + 400)
    POSTI = []                                                           # (x, y, r) occupati, per non compenetrare
    POSTI.append((xak, yak, max(LA, WA) / 2 + 0.1))
    def posto(x, y, r):
        for (px, py, pr) in POSTI:
            if math.hypot(x - px, y - py) < r + pr: return False
        if x < X0 + r or x > X0 + LARGO - r or y > -r - 0.05 or y < -FONDO + r: return False
        for (fx0, fx1, fy0, fy1) in FOSSE:
            if fx0 - r < x < fx1 + r and fy0 - r < y < fy1 + r: return False
        if forza == "animale_a_giro" and abs(math.hypot(x, y - DOV["bestia"]["centro"][1]) - RG) < r + 0.6: return False
        POSTI.append((x, y, r)); return True
    # ingombri fissi: castello o zoccolo e scala
    POSTI.append((0.0, YS, max(RP, RM) + 0.7 if forza in ("acqua_ruota_verticale",) else RM + 0.75))
    if NC == 2: POSTI.append((DX, YS, max(RP, RM) + 0.7)); POSTI.append((DX - xak, yak, max(LA, WA) / 2 + 0.1))
    if forza == "animale_a_giro": POSTI.append((0.0, DOV["bestia"]["centro"][1], RG + 0.7))
    def trova(r, zona=None, tent=200):
        for _ in range(tent):
            x = G.uniform(X0 + r, X0 + LARGO - r); y = G.uniform(-min(FONDO, 4.0) + r, -r - 0.1)
            if zona: x = G.uniform(*zona[0]); y = G.uniform(*zona[1])
            if posto(x, y, r): return x, y
        return None

    def sacco(nome, x, y, R_, H_, farinoso, ritto=True, ang=0.0):
        ps = posa_rt(ang, (x, y, 0.0)) if ritto else (lambda P: ruota(ruota(P, "y", math.pi / 2 - 0.08), "z", ang) + [x, y, R_ * 0.85])
        tinta = TINTE["tela_canapa"] if not farinoso else TINTE["tela_lino"]
        solido(LG, nome, sacco_bm(R_, H_, SEME + sum(map(ord, nome)) % 97, grumi=0.0 if farinoso else 0.25, schiaccia=1.0 if ritto else 0.8), 0,
               colore_tela(tinta, SEME + len(nome), sporco=TINTE["terra"], sporco_forza=0.4, polvere=TINTE["farina"], polvere_forza=0.9 if farinoso else POLV * 0.6),
               m_fibra, posa=ps)
        solido(LG, nome + "_spago", legatura_bm(R_, H_), 0, lambda P, N, k: np.repeat(SC_(TINTE["spago"])[None], len(P), 0), m_fibra, posa=ps)

    n_s = 0
    for tipo_s, farinoso in (("sacchi_di_grano", False), ("sacchi_di_farina", True)):
        if tipo_s not in a_terra: continue
        k_ = int(G.integers(2, 5))
        for j in range(k_):
            R_, H_ = G.uniform(0.2, 0.25), G.uniform(0.6, 0.78)
            p = trova(R_ + 0.04, ((xak - 1.4, xak + 1.4), (yak - 1.6, yak + 0.6)) if farinoso else None)
            if not p: continue
            ritto = G.random() < 0.75
            sacco(f"{'sacco_farina' if farinoso else 'sacco_grano'}_{j}", p[0], p[1], R_, H_, farinoso, ritto, G.uniform(0, 6))
            n_s += 1
    if "staio_e_misure" in a_terra:
        p = trova(0.3)
        if p:
            rs, hs = 0.19, 0.24
            for i, bm in enumerate(doghe(p[0], p[1], rs, rs * 1.03, hs, 20, SEME + 80, spess=0.018)): W(f"staio_doga_{i}", bm, 2, voxel=0.004, spigoli=0.001)
            W("staio_fondo", LG.cilindro(rs - 0.004, 0.0, 0.02, 24), 0, posa=posa_rt(0, (p[0], p[1], 0.005)), voxel=0.004, spigoli=0.001)
            for j, zz in enumerate((0.04, hs - 0.04)):
                ferro(f"staio_cerchio_{j}", giro_bm(anello_rz(rs + 0.017, rs + 0.024, zz - 0.014, zz + 0.014), 48), posa=lambda P: P + [p[0], p[1], 0], seme=81 + j)
            bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=14, y_segments=14, size=rs * 0.96)
            for v in bm.verts:
                d = math.hypot(v.co.x, v.co.y)
                if d > rs * 0.96: v.co.x *= rs * 0.96 / d; v.co.y *= rs * 0.96 / d
                v.co.z = hs - 0.01 + 0.02 * max(0, 1 - d / rs)
            solido(LG, "grano_nello_staio", bm, 0, c_grano, m_grano, posa=posa_rt(0, (p[0], p[1], 0)))
            W("rasiera", trave(0.5, 0.03, 0.025, centrata=True), 0, posa=posa_rt(G.uniform(0, 3), (p[0], p[1], hs + 0.02)), voxel=0.004, spigoli=0.001)
            # chicchi sparsi attorno: la moltura presa in natura lascia sempre qualcosa a terra
            bm = bmesh.new()
            for k in range(140):
                a_ = G.uniform(0, 6.28); d = rs + G.exponential(0.12)
                t = sasso(0.004, SEME + k, (1.6, 1, 0.8), sub=1); me = bpy.data.meshes.new("_g"); t.to_mesh(me); t.free()
                Pp = np.array([v.co[:] for v in me.vertices]); Pp = ruota(Pp, "z", G.uniform(0, 6)) + [p[0] + d * math.cos(a_), p[1] + d * math.sin(a_), 0.003]
                me.vertices.foreach_set("co", Pp.ravel()); bm.from_mesh(me); bpy.data.meshes.remove(me)
            solido(LG, "chicchi_sparsi", bm, 0, c_grano, m_grano)
    if "martellina_e_picconcelli" in a_terra:
        # martellina da rabbigliare: manico di legno a forchetta (thrift) e taglio d'acciaio a due punte, posata sul castello o a terra
        zt = PIANO + 0.02 if PIANO < 2.2 else 0.0
        bx, by = (RM + 0.25, YS - RM * 0.6) if PIANO < 2.2 else (trova(0.3) or (1.0, -2.5))
        W("martellina_manico", LG.tornio([(0, 0.016), (0.22, 0.02), (0.34, 0.026)], 10), 2, posa=lambda P: ruota(P, "y", math.pi / 2) + [bx, by, zt + 0.026], voxel=0.004, spigoli=0.001, lucido=1.0)
        W("martellina_testa", trave(0.1, 0.06, 0.07, centrata=True), 0, posa=posa_rt(0, (bx + 0.36, by, zt + 0.035)), voxel=0.004, spigoli=0.002)
        ferro("martellina_taglio", trave(0.24, 0.022, 0.03, centrata=True, rastremata=0.4), posa=lambda P: ruota(P, "z", math.pi / 2) + [bx + 0.36, by, zt + 0.03], seme=82)
        for j in range(2):
            ferro(f"picconcello_{j}", trave(0.2, 0.02, 0.028, centrata=True, rastremata=0.35), posa=posa_rt(G.uniform(0, 3), (bx + 0.1 + 0.08 * j, by - 0.2, zt + 0.014)), seme=83 + j)
    if "macina_vecchia_appoggiata" in segni:
        # macina vecchia (corrente spaccata o consumata) ritta contro il muro: si vede la faccia rabbigliata
        rv = RM * G.uniform(0.85, 1.0); hv = HC * G.uniform(0.55, 0.8)
        xv = (X0 + LARGO - rv - 0.25) if lato_d < 0 else (X0 + rv + 0.25)
        pietra_macina("macina_vecchia", rv, hv, OCCHIO, (xv, -hv - 0.02, rv + 0.02), True, SEME + 90, faccia="giu", rabb_tipo=rabb if rabb != "consumata_quasi_liscia" else "consumata_quasi_liscia",
                      crepa=G.random() < 0.6, posa_extra=lambda P: ruota(P, "x", -(math.pi / 2 - 0.1)))   # faccia rabbigliata verso chi guarda, appoggiata al muro
        POSTI.append((xv, -0.3, rv))

    # ------------------------------------------------------------------ pavimento e muro di fondo (coi buchi delle fosse e i fori degli alberi)
    faccia_terra("pavimento", X0, -FONDO, LARGO, FONDO, 0.0, SEME + 1, FOSSE)
    fai_muro(FORI)

    # ------------------------------------------------------------------ salva e registra
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "macina.blend"))
    REG = json.load(open(os.path.join(CARTELLA_REGOLE, "macina.json"), encoding="utf-8")); GR = REG["variabili"]["gruppi"]
    valori = {"forza": forza, "trasmissione": trasm, "appoggio_macine": appoggio, "macine": coppie, "pietra": pietra, "rabbigliatura": rabb,
              "regolazione": regol, "tino": tino, "sopra_macina": sopra, "a_terra": a_terra or ["niente"], "segni": segni or ["nessuno"],
              "posto": {"acqua_ruota_verticale": "sul_fiume_o_gora", "acqua_ruota_orizzontale": "sul_fiume_o_gora", "vento_a_cavalletto": "collina_ventosa", "animale_a_giro": "cortile"}[forza],
              "essenza": legno_m, "polvere": polvere}
    def voce(nome, v):
        st = "costruito"
        if nome == "appoggio_macine" and forza == "acqua_ruota_verticale" and v == "zoccolo_in_muratura": st = "non costruibile sopra la ruota a pioli: costruito il castello"
        if nome == "posto": st = "dell'edificio (aggancio)"
        return {"variabile": GR[nome], "valore": v, "stato": st}
    R.registro["variabili"] = {k: voce(k, v) for k, v in valori.items() if k in GR}
    R.registro["scelte"].update({k: v for k, v in valori.items()})
    t_ = lambda s: (s or "").replace("_", " ")
    righe = [f"{t_(forza)} · {t_(trasm)}" + (f" · {NP} pioli, lanterna da {NF}" if trasm != "diretta" else ""),
             f"macine {DM:.2f} m di {t_(pietra)} · {t_(rabb)} · {t_(coppie)}",
             f"{t_(appoggio)} a {ZSB:.2f} m · tino {t_(tino)} · {t_(regol)}",
             ", ".join(t_(x) for x in (segni or [])) or ", ".join(t_(x) for x in a_terra[:3])]
    ALB = None
    if forza == "acqua_ruota_verticale": ALB = {"x": 0.0, "z": round(ZA, 3), "raggio": round(RA, 3), "esce_verso": "+y", "nota": "la ruota idraulica fuori dal muro è dell'edificio"}
    if forza == "vento_a_cavalletto": ALB = {"x": 0.0, "z": round(FORO[1], 3), "raggio": round(RA, 3), "esce_verso": "+y", "inclinazione_gradi": round(math.degrees(PITCH), 1), "nota": "le vele sono dell'edificio (cassa del mulino a cavalletto)"}
    if forza == "acqua_ruota_orizzontale": ALB = {"gora": {"x0": FOSSA[0], "x1": FOSSA[1], "y0": round(FOSSA[2], 3), "y1": FOSSA[3], "fondo_z": FOSSA[4]}, "doccia_dal_muro": True}
    ingombro = [LARGO, FONDO, ALTO_MURO]
    AG = aggancio(ingombro, "muro", canna=None, lavoro=1.2, albero=ALB, bestia=DOV.get("bestia"),
                  macine={"x": 0.0, "y": round(YS, 3), "base_z": round(ZSB, 3), "alto_z": round(ZTOP, 3), "diametro": round(DM, 3), "coppie": NC,
                          "seconda_x": round(DX, 3) if NC == 2 else None, "x_vista": round(DX / 2, 3) if NC == 2 else 0.0,
                          "y_vista": round((YS + DOV["bestia"]["centro"][1]) / 2, 3) if DOV.get("bestia") else round(YS + 0.2, 3),
                          "vista_in_piu": (2.0 if NC == 2 else 0.0) + (3.0 if DOV.get("bestia") else 0.0) + (0.6 if forza == "vento_a_cavalletto" else 0.0),
                          "vista_azimut": 62 if forza == "vento_a_cavalletto" else None},
                  fossa=bool(FOSSA), soffitto_minimo_m=round(max(zb + HP + 0.35, (ZT + 0.4) if forza == "animale_a_giro" else 0, (ZA + RP + 0.3) if ZA else 0), 2))
    json.dump({"seme": SEME, "tipo": forza, "regole": R.registro, "avvisi": list(R.avvisi), "righe_pezzo": [x for x in righe if x.strip(" ·")],
               "ingombro_m": [round(x, 2) for x in ingombro], "aggancio": AG},
              open(os.path.join(OUT, "macina.json"), "w"), indent=1, ensure_ascii=False, default=float)
    print("MACINA OK", forza, appoggio, coppie, pietra, rabb, tino, regol, sopra, a_terra, segni)
