# Tornio del vasaio con la sua bottega (impianto dei mestieri, villaggio medievale, 25/12).
# Uso a sé:  python3 tornio.py SEME CARTELLA      (SCHEDE='{"tipo":"ruota_a_calcio","sul_tornio":"vaso_a_meta","lusso":0.3}')
#   -> CARTELLA/tornio.blend + tornio.json (registro: scelte, misure, variabili con stato, righe dell'etichetta, aggancio)
# Struttura minima nel codice. Ruota a calcio (Piccolpasso 1557, Hausbuch Mendel «Hafner»): albero verticale su un perno di
# pietra, volano in basso spinto col piede, testa in alto; telaio di pali o recinto di tavole contro gli schizzi; il vasaio
# siede su un'asse inclinata. Ruota a bastone (Europa del nord): grande ruota bassa su un palo piantato, girata col bastone.
# Tornietta a mano: disco lento su un treppiede. Vasi torniti a profilo (olla, brocca, catino, scodella) con le righe del
# tornio, crudi da bagnati (scuri, lucidi), crudi secchi (chiari, opachi) o cotti (rossi con le fiammate), vetrina dentro.
# Variabili dalla scheda ricerca-reale/schede-variabili/tornio_vasaio.json; tinte in regole/materiali/tinte/tornio.json.
# Coordinate comuni agli impianti: muro di fondo sul piano y=0, chi guarda sta a y<0, z=0 pavimento. Il vasaio siede davanti
# alla ruota (y più negativo) e guarda verso il muro (+y): la sua destra è +x.
import math, os, sys, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from muro import lin, smooth, vrum
from mestieri_comune import (Scelte, Murature, materiale_vertici, solido, ruota, posa_rt, tubo, unisci_maglie,
                             aggancio, trave, trave_fra, colora, sacco_bm, colore_tela)

if __name__ == "__main__":
    import legno as LG
    import bpy, bmesh
    from schede import RegoleSchede
    from regole import CARTELLA_REGOLE
    from porta import lastra
    from finestra import piazza
    SEME, OUT = int(sys.argv[-2]), sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
    _sc = json.loads(os.environ.get("SCHEDE", "{}") or "{}")
    R = RegoleSchede("tornio", SEME, lusso=_sc.get("lusso"))
    st_ = (R.usate.get("stato") or {}).get("id", "stato.usato").split(".")[-1]
    ctx = {"V-LUS": R.scale.get("V-LUS"), "V-REG": "centro_europea", "V-EPO": "basso_medioevo", "V-INS": "villaggio",
           "V-STA": st_ if st_ in ("nuovo", "usato", "vecchio", "logoro", "rotto", "in_rovina", "rudere") else "usato", "V-ABB": "abitato",
           **json.loads(os.environ.get("CONTESTO", "{}") or "{}")}
    S = Scelte(R, "tornio_vasaio", ctx)
    TINTE = json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", "tinte", "tornio.json"), encoding="utf-8"))["colori"]
    TINTE = {k.replace("tornio_", "", 1): v for k, v in TINTE.items()}
    USURA, ETA = R.cursori.get("usura", 1.0), R.cursori.get("eta", 1.0)
    rr = np.random.default_rng(SEME + 83)
    SC_ = lambda c: lin(np.asarray(c, float))
    def mix(c, m, col):
        m = np.clip(np.asarray(m, float), 0, 1)[:, None]; return c * (1 - m) + np.broadcast_to(col, c.shape) * m

    # ------------------------------------------------------------------ scelte
    tipo = S.una("tipo", "forma_base", "tipo")
    telaio = S.una("telaio", "struttura", "telaio", ammessi=["quattro_pali_e_traverse", "incassato_nella_buca"] if tipo == "ruota_a_bastone" else None)
    volano = S.una("volano", "struttura", "volano")
    sedile = S.una("sedile", "struttura", "sedile", ammessi=["a_terra_accovacciato", "sgabello"] if tipo == "ruota_a_bastone" else (["asse_inclinata", "sgabello"] if tipo == "ruota_a_calcio" else None))
    sul_tornio = S.una("sul_tornio", "sopra_addosso", "sul_tornio")
    forma = S.una("forma_in_lavoro", "sopra_addosso", "forma_in_lavoro")
    segni = S.insieme("segni", "sopra_addosso", "segni")
    attorno = S.insieme("attorno", "attorno", "attorno")
    if "bacinella_e_attrezzi" not in attorno and sul_tornio != "testa_pulita": attorno.append("bacinella_e_attrezzi")   # si tornisce con l'acqua
    vetrina = S.una("vetrina", "attorno", "vetrina")
    argilla = S.una("argilla", "materiali_finitura_decoro", "argilla")
    legno_m = S.una("legno", "materiali_finitura_decoro", "legno")
    LEGNO = json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", f"legno-{legno_m}.json"), encoding="utf-8"))
    LG.imposta(SEME, R.cursori, materiale=LEGNO)
    DV = S.misura("diametro_volano", tipo); DT = S.misura("diametro_testa"); HT = S.misura("altezza_testa", tipo)
    R.registro["misure"].update({"diametro_volano": round(DV, 3), "diametro_testa": round(DT, 3), "altezza_testa": round(HT, 3)})

    CRUDO = SC_(TINTE[f"crudo_{argilla}"]); COTTO = SC_(TINTE[f"cotto_{argilla}"]); BAGNATO = CRUDO * 0.58
    VETR = SC_(TINTE.get(vetrina, [0, 0, 0])) if vetrina != "nessuna" else None
    m_argilla = materiale_vertici(LG, "argilla_cruda", None, ruvido=0.95); m_bagnata = materiale_vertici(LG, "argilla_bagnata", None, ruvido=0.35)
    m_cotto = materiale_vertici(LG, "cotto", None, ruvido=0.8); m_vetro = materiale_vertici(LG, "invetriato", None, ruvido=0.18)
    m_pietra = materiale_vertici(LG, "pietra", None, ruvido=0.9); m_ferro = materiale_vertici(LG, "ferro", None, ruvido=0.5, metallo=0.8)
    m_fibra = materiale_vertici(LG, "fibra", None, ruvido=0.95); m_acqua = materiale_vertici(LG, "acqua", None, ruvido=0.05)
    MU = Murature(R, SEME, ETA)
    INCROSTA = "tavole_incrostate" in segni

    def W(nome, bm, asse, posa=None, voxel=0.005, spigoli=0.0018, extra=None, lucido=0.0, fango=0.0, **k):
        """Pezzo di legno; fango: incrostazioni d'argilla secca (a scaglie fini sopra, colature sui fianchi)."""
        ex0 = extra
        def ex(P, N, c):
            if ex0: c = ex0(P, N, c)
            if lucido: c = mix(c * 0.88, np.full(len(P), 0.35 * lucido), c * 1.18 + 0.015)
            if fango:
                # argilla seccata sul legno (botteghe di vasai vere): un velo sottile e uniforme che ingrigisce tutto il legno
                # più schizzi piccoli e netti; niente zone larghe a chiazze, che sembravano mimetica dipinta
                fini = smooth(1.0, 1.6, LG.rumore(P, 90, 16, 19)) + 0.6 * smooth(1.3, 1.9, LG.rumore(P, 40, 16, 20))
                m = np.clip(0.3 + 0.03 * LG.rumore(P, 6, 12, 17) + 0.55 * fini, 0, 1) * (0.55 + 0.45 * np.clip(N[:, 2], 0, 1)) * fango
                c = mix(c, m, CRUDO * 0.95)
            return c
        return LG.pezzo(nome, bm, voxel, asse, posa=posa, spigoli=spigoli, extra=ex, **k)
    def asta(nome, a, b, sy, sz, **k):
        bm, ps = trave_fra(a, b, sy, sz); return W(nome, bm, 0, posa=ps, **k)
    def tondo(nome, a, b, r, lati=14, **k):
        a, b = np.asarray(a, float), np.asarray(b, float); d = b - a; L = float(np.linalg.norm(d))
        bm = LG.tornio([(0, r), (L, r)], lati); yaw = math.atan2(d[1], d[0]); pit = math.atan2(d[2], math.hypot(d[0], d[1]))
        return W(nome, bm, 2, posa=lambda P: ruota(ruota(ruota(P, "y", math.pi / 2), "y", -pit), "z", yaw) + a, **k)
    def giro_bm(contorno, lati=48):
        bm = bmesh.new(); m = len(contorno); aa = np.linspace(0, 2 * math.pi, lati, endpoint=False)
        V = [[bm.verts.new((r * math.cos(a), r * math.sin(a), z)) for (r, z) in contorno] for a in aa]
        for i in range(lati):
            A, B = V[i], V[(i + 1) % lati]
            for j in range(m - 1): bm.faces.new((A[j], A[j + 1], B[j + 1], B[j]))
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm
    def anello_bm(r0, r1, z0, z1, lati=64):
        return giro_bm([(r0, z0), (r1, z0), (r1, z1), (r0, z1), (r0, z0)], lati)
    def ferro(nome, bm, posa=None):
        c = SC_([0.2, 0.19, 0.18])
        return solido(LG, nome, bm, 0, lambda P, N, k: np.repeat(c[None], len(P), 0) * (1 + 0.25 * np.clip(-k * 4, 0, 1))[:, None], m_ferro, posa=posa)

    # ------------------------------------------------------------------ vasi a profilo
    def profilo(forma, s, g):
        """Profilo esterno (r, z) dal piede all'orlo, per forme di villaggio; s = scala (1 = misura media)."""
        if forma == "olla":
            H = 0.24 * s; Rb = 0.065 * s; Rp = 0.12 * s; Rc = 0.085 * s
            return [(Rb, 0), (Rb * 1.25, 0.03 * s), (Rp, H * 0.45), (Rp * 0.95, H * 0.62), (Rc, H * 0.86), (Rc * 0.95, H * 0.9), (Rc * 1.12, H * 0.97), (Rc * 1.14, H)]
        if forma == "brocca":
            H = 0.3 * s; Rb = 0.06 * s; Rp = 0.1 * s; Rc = 0.042 * s
            return [(Rb, 0), (Rb * 1.3, 0.04 * s), (Rp, H * 0.42), (Rp * 0.9, H * 0.6), (Rc, H * 0.82), (Rc * 0.95, H * 0.88), (Rc * 1.15, H)]
        if forma == "catino":
            H = 0.12 * s; Rb = 0.1 * s; Rc = 0.2 * s
            return [(Rb, 0), (Rb * 1.1, 0.01 * s), (Rc * 0.9, H * 0.75), (Rc, H * 0.92), (Rc * 1.06, H)]
        H = 0.07 * s; Rb = 0.04 * s; Rc = 0.085 * s                       # scodella
        return [(Rb, 0), (Rb * 1.15, 0.008 * s), (Rc * 0.92, H * 0.8), (Rc, H)]
    def vaso(nome, forma, pos, stato, s=1.0, ang=0.0, inclina=None, seme=0, sul_lato=False, spess=0.006):
        """Vaso tornito: parete spessa spess, righe del tornio dentro e fuori, orlo arrotondato; stato: bagnato, crudo, cotto.
        La brocca ha il beccuccio pizzicato e l'ansa a nastro."""
        g = np.random.default_rng(seme); pr = profilo(forma, s * g.uniform(0.9, 1.1), g)
        est = [(0.0, 0.0)] + pr; inn = [(max(r - spess, 0.002), z) for (r, z) in reversed(pr)]
        inn = inn[:1] + [(r, max(z, spess)) for (r, z) in inn[1:]] + [(0.0, spess)]
        cont = est + [(pr[-1][0] - spess / 2, pr[-1][1] + spess * 0.35)] + inn
        bm = giro_bm(cont, 40); H = pr[-1][1]; Rc = pr[-1][0]
        def loc(P, N):
            P = P + N * (0.0007 * np.sin(P[:, 2] * 2 * math.pi / 0.009 + g.uniform(0, 6)) * (P[:, 2] > 0.01))[:, None]     # righe del tornio
            P[:, :2] *= (1 + 0.012 * np.sin(np.arctan2(P[:, 1], P[:, 0]) * 2 + g.uniform(0, 6)))[:, None]                  # un poco fuori tondo
            if forma == "brocca":                                           # beccuccio: l'orlo tirato in fuori su un lato
                a = np.arctan2(P[:, 1], P[:, 0]); b = smooth(0.7, 0.0, np.abs(a)) * smooth(H * 0.8, H, P[:, 2])
                P[:, 0] += 0.02 * s * b; P[:, 2] += 0.006 * s * b
            return P
        if stato == "bagnato": base, mat = BAGNATO, m_bagnata
        elif stato == "crudo": base, mat = CRUDO, m_argilla
        else: base, mat = COTTO, (m_vetro if VETR is not None and stato == "cotto_invetriato" else m_cotto)
        def col(P, N, k):
            c = np.repeat(base[None], len(P), 0) * (1 + 0.05 * LG.rumore(P, 30, 9, seme))[:, None]
            if stato.startswith("cotto"):                                   # fiammate della fornace: lati più scuri, dove toccava un altro vaso più chiaro
                c = c * (1 - 0.35 * smooth(0.2, 0.8, LG.rumore(P, 4, 9, seme + 1)))[:, None]
                if stato == "cotto_invetriato":                             # vetrina dentro e a colature fuori dall'orlo
                    dentro = (np.hypot(P[:, 0], P[:, 1]) < np.interp(P[:, 2], [z for _, z in pr], [r for r, _ in pr]) - spess * 0.5)
                    col_ = smooth(H * 0.6, H * 0.95, P[:, 2] + 0.04 * LG.rumore(P, 14, 9, seme + 2))
                    c = mix(c, np.maximum(dentro, col_) * 0.92, VETR)
            elif stato == "bagnato":
                c = c * (1 + 0.15 * np.clip(-k * 6, 0, 1))[:, None]
            else:
                c = c * (1 + 0.08 * np.clip(-k * 6, 0, 1))[:, None]
            return c
        def posa(P):
            Q = P
            if sul_lato: Q = ruota(Q, "x", math.pi / 2 - 0.15) + [0, 0, pr[1][0] * 1.0 if len(pr) > 1 else 0.1]
            if inclina: Q = ruota(Q, "x", inclina)
            return ruota(Q, "z", ang) + np.asarray(pos, float)
        o = solido(LG, nome, bm, 0, col, mat, posa=posa, locale=loc)
        if forma == "brocca":                                               # ansa a nastro dal collo alla spalla, opposta al beccuccio
            pts = [[-(Rc + 0.002), 0, H * 0.88], [-(Rc + 0.04 * s), 0, H * 0.84], [-(0.1 * s + 0.03 * s), 0, H * 0.6], [-(0.1 * s), 0, H * 0.48]]
            sol = tubo(pts, 0.008 * s, 8)
            solido(LG, nome + "_ansa", sol, 0, col, mat, posa=posa, locale=lambda P, N: P * [1, 1.6, 1] * [1, 1, 1])
        return o, H

    # ------------------------------------------------------------------ dove sta il tornio
    STANZA = 5.6; FONDO = 4.0; X0 = -STANZA / 2
    FX = float(rr.choice([-1.6, 1.6]))                                       # finestra nel muro di fondo; le mensole dall'altra parte
    XT, YT = 0.0, -1.35                                                      # asse della ruota
    POSTI = [(XT, YT, 0.8), (XT, YT - 0.7, 0.45)]
    def posto_libero(r, xr=None, yr=(-3.4, -0.3)):
        xr = xr or (X0 + r + 0.15, X0 + STANZA - r - 0.15)
        for _ in range(300):
            x = rr.uniform(*xr); y = rr.uniform(*yr)
            if all(math.hypot(x - px, y - py) > r + pr for (px, py, pr) in POSTI): POSTI.append((x, y, r)); return x, y
        return None

    # ================================================================== LA RUOTA
    RV = DV / 2; RTd = DT / 2
    if tipo == "ruota_a_calcio":
        ZV = 0.12 if telaio != "incassato_nella_buca" else -0.06; ZH = HT
        # perno di pietra a terra e albero (quadro in basso, tondo in alto)
        solido(LG, "perno_di_pietra", LG.cilindro(0.11, 0.0, 0.07, 14), 0.006, lambda P, N, k: np.repeat(SC_(MU.PI["tinte"][0])[None], len(P), 0) * (0.8 + 0.2 * LG.rumore(P, 20, 9, 3))[:, None],
               m_pietra, posa=posa_rt(0, (XT, YT, (ZV - 0.12) if telaio == "incassato_nella_buca" else 0.0)))
        W("albero", LG.tornio([(0, 0.035), (ZH - 0.05, 0.03), (ZH - 0.03, 0.04)], 10), 2, posa=posa_rt(0, (XT, YT, (ZV - 0.06) if telaio == "incassato_nella_buca" else 0.06)), fango=0.4 * INCROSTA)
        # volano
        if volano == "ruota_piena_di_tavole":
            n_t = int(rr.integers(4, 6)); wt = DV / n_t
            for j in range(n_t):
                y0 = -RV + j * wt; yc = y0 + wt / 2; half = math.sqrt(max(RV * RV - (abs(yc) + wt / 2 * (1 if abs(yc) > 0.01 else 0)) ** 2, 0.01))
                pts = [(math.sqrt(max(RV * RV - y * y, 0)) * sgn, y) for sgn in (1,) for y in np.linspace(y0 + 0.002, y0 + wt - 0.002, 6)]
                pts = pts + [(-x, y) for (x, y) in reversed(pts)]
                W(f"volano_tavola_{j}", LG.prisma(pts, -0.025, 0.025), 2, posa=posa_rt(0, (XT, YT, ZV)), fango=0.3 * INCROSTA)
            for k in (-1, 1):
                W(f"volano_traversa_{k}", trave(DV * 0.85, 0.07, 0.04, centrata=True), 0, posa=posa_rt(math.pi / 2, (XT + k * RV * 0.35, YT, ZV + 0.045)))
        elif volano == "ruota_a_raggi_e_cerchio":
            W("volano_cerchio", anello_bm(RV - 0.07, RV, -0.04, 0.04, 72), 2, posa=posa_rt(0, (XT, YT, ZV)), voxel=0.004)
            for k in range(6):
                a = k * math.pi / 3
                asta(f"volano_raggio_{k}", (XT + 0.05 * math.cos(a), YT + 0.05 * math.sin(a), ZV), (XT + (RV - 0.06) * math.cos(a), YT + (RV - 0.06) * math.sin(a), ZV), 0.05, 0.04)
            W("volano_mozzo", LG.cilindro(0.08, -0.05, 0.05, 16), 2, posa=posa_rt(0, (XT, YT, ZV)))
        else:
            solido(LG, "volano_di_pietra", LG.cilindro(RV, -0.045, 0.045, 48), 0.006,
                   lambda P, N, k: mix(np.repeat(SC_(MU.PI["tinte"][0])[None], len(P), 0) * (0.85 + 0.15 * LG.rumore(P, 25, 9, 4))[:, None], np.clip(-k * 8, 0, 1) * 0.4, SC_(MU.PI["tinte"][0]) * 1.2),
                   m_pietra, posa=posa_rt(0, (XT, YT, ZV)), spigoli=0.004, seme=SEME + 3)
        # testa (disco di legno con l'argilla seccata sul bordo)
        W("testa", LG.cilindro(RTd, -0.022, 0.022, 32), 2, posa=posa_rt(0, (XT, YT, ZH)), fango=0.9,
          extra=lambda P, N, c: mix(c, smooth(RTd * 0.7, RTd, np.hypot(P[:, 0], P[:, 1])) * 0.8, BAGNATO))
        # telaio
        if telaio == "quattro_pali_e_traverse" or telaio == "incassato_nella_buca":
            for sx in (-1, 1):
                for sy in (-1, 1):
                    xs, ys = XT + sx * (RV + 0.08), YT + sy * 0.32
                    W(f"palo_{sx}_{sy}", trave(ZH - 0.08, 0.07, 0.07), 0, posa=lambda P, xs=xs, ys=ys: ruota(P, "y", -math.pi / 2) + [xs, ys, 0.0], fango=0.3 * INCROSTA)
            for sy in (-1, 1):
                asta(f"traversa_alta_{sy}", (XT - RV - 0.12, YT + sy * 0.32, ZH - 0.12), (XT + RV + 0.12, YT + sy * 0.32, ZH - 0.12), 0.06, 0.07, fango=0.5 * INCROSTA)
                asta(f"traversa_bassa_{sy}", (XT - RV - 0.12, YT + sy * 0.32, 0.1), (XT + RV + 0.12, YT + sy * 0.32, 0.1), 0.06, 0.06)
            asta("ponte_dell_albero", (XT, YT - 0.36, ZH - 0.07), (XT, YT + 0.36, ZH - 0.07), 0.09, 0.05, fango=0.6 * INCROSTA)
        if telaio == "cassa_di_tavole":
            # recinto di tavole verticali attorno al volano, aperto davanti per il piede; piano sopra col foro dell'albero
            hc = ZH - 0.2; Lx, Ly = DV + 0.3, DV + 0.25   # piano 20 cm sotto la testa: la testa sporge dal vassoio degli schizzi
            for lato, (a, b) in {"dietro": ((-Lx / 2, Ly / 2), (Lx / 2, Ly / 2)), "sx": ((-Lx / 2, -Ly / 2), (-Lx / 2, Ly / 2)), "dx": ((Lx / 2, -Ly / 2), (Lx / 2, Ly / 2))}.items():
                L_ = math.hypot(b[0] - a[0], b[1] - a[1]); n = max(3, int(L_ / 0.18))
                for j in range(n):
                    t = (j + 0.5) / n; px, py = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
                    ang = math.atan2(b[1] - a[1], b[0] - a[0])
                    W(f"cassa_tavola_{lato}_{j}", trave(hc, L_ / n - 0.008, 0.025), 0, posa=lambda P, px=px, py=py, ang=ang: ruota(ruota(P, "y", -math.pi / 2), "z", ang) + [XT + px, YT + py, 0.0], fango=0.5 * INCROSTA)
            for s in (-1, 1):                                               # piano sopra a due mezze tavole attorno all'albero
                W(f"cassa_piano_{s}", trave(Lx + 0.04, Ly / 2 - 0.04, 0.03, centrata=True), 0, posa=posa_rt(0, (XT, YT + s * (Ly / 4 + 0.02), hc + 0.015)), fango=0.9 * INCROSTA + 0.3, lucido=0.2)
            for nome_b, (cx_, cy_, lx_, ly_) in {"b_dietro": (0, Ly / 2 - 0.01, Lx + 0.04, 0.03), "b_sx": (-Lx / 2 - 0.005, 0, 0.03, Ly), "b_dx": (Lx / 2 + 0.005, 0, 0.03, Ly)}.items():
                W(f"cassa_bordo_{nome_b}", trave(lx_, ly_, 0.07, centrata=True), 0, posa=posa_rt(0, (XT + cx_, YT + cy_, hc + 0.055)), fango=0.6)
            # davanti: solo due tavole basse ai lati (il piede entra in mezzo)
            for s in (-1, 1):
                W(f"cassa_spalla_{s}", trave(0.3, 0.2, 0.025), 0, posa=lambda P, s=s: ruota(P, "y", -math.pi / 2) + [XT + s * (Lx / 2 - 0.1), YT - Ly / 2, 0.0])
        if telaio == "incassato_nella_buca":
            pass
        # sedile
        if sedile == "asse_inclinata":
            ys = YT - RV - 0.25
            # asse inclinata verso la ruota (Piccolpasso): dietro più alta, il vasaio scivola in avanti e spinge col piede
            bm, ps = trave_fra((XT - 0.25, 0, 0), (XT + 0.25, 0, 0), 0.32, 0.045)
            W("sedile_asse", bm, 0, posa=lambda P, ps=ps: ruota(ps(P), "x", -0.22) + [0, ys - 0.25, ZH + 0.06], lucido=1.0)
            for s in (-1, 1):
                asta(f"sedile_gamba_{s}", (XT + s * 0.22, ys - 0.45, 0.0), (XT + s * 0.22, ys - 0.3, ZH), 0.06, 0.06)
                asta(f"sedile_braccio_{s}", (XT + s * 0.22, ys - 0.25, ZH - 0.02), (XT + s * (RV + 0.08), YT - 0.32, ZH - 0.12), 0.05, 0.06)
        elif sedile == "sgabello":
            ys = YT - RV - 0.45
            W("sgabello_piano", LG.cilindro(0.17, -0.02, 0.02, 20), 2, posa=posa_rt(0, (XT, ys, ZH - 0.02)), lucido=0.8)
            for k in range(3):
                a = 2 * math.pi * k / 3 + 0.4
                tondo(f"sgabello_gamba_{k}", (XT + 0.1 * math.cos(a), ys + 0.1 * math.sin(a), ZH - 0.03), (XT + 0.2 * math.cos(a), ys + 0.2 * math.sin(a), 0.0), 0.018, 8)
    elif tipo == "ruota_a_bastone":
        ZH = HT
        # palo piantato e grande ruota bassa: cerchio pesante, raggi, mozzo largo che fa da testa
        ferro("perno_del_palo", tubo([[XT, YT, 0.0], [XT, YT, ZH - 0.05]], 0.025, 10))
        W("ruota_cerchio", anello_bm(RV - 0.09, RV, -0.045, 0.045, 80), 2, posa=posa_rt(0, (XT, YT, ZH - 0.06)), voxel=0.004, fango=0.4 * INCROSTA)
        for k in range(8):
            a = k * math.pi / 4
            asta(f"ruota_raggio_{k}", (XT + 0.1 * math.cos(a), YT + 0.1 * math.sin(a), ZH - 0.06), (XT + (RV - 0.07) * math.cos(a), YT + (RV - 0.07) * math.sin(a), ZH - 0.06), 0.06, 0.045)
        W("testa", LG.cilindro(RTd, -0.04, 0.03, 32), 2, posa=posa_rt(0, (XT, YT, ZH)), fango=0.9,
          extra=lambda P, N, c: mix(c, smooth(RTd * 0.7, RTd, np.hypot(P[:, 0], P[:, 1])) * 0.8, BAGNATO))
        # incavo sul cerchio per il bastone; bastone appoggiato di traverso
        a = rr.uniform(0, 6.28)
        tondo("bastone", (XT + RV * 0.9 * math.cos(a), YT + RV * 0.9 * math.sin(a), ZH - 0.01), (XT + (RV + 0.85) * math.cos(a + 0.5), YT + (RV + 0.85) * math.sin(a + 0.5), 0.02), 0.018, 8, lucido=1.0)
        if telaio == "incassato_nella_buca":
            pass
        else:
            for k in range(4):                                              # quattro picchetti che tengono il palo
                b = k * math.pi / 2 + 0.4
                asta(f"puntello_{k}", (XT + 0.35 * math.cos(b), YT + 0.35 * math.sin(b), 0.0), (XT + 0.04 * math.cos(b), YT + 0.04 * math.sin(b), ZH - 0.18), 0.04, 0.04)
        if sedile == "sgabello":
            ys = YT - RV - 0.35
            W("sgabello_basso", trave(0.4, 0.22, 0.04, centrata=True), 0, posa=posa_rt(0, (XT, ys, 0.24)), lucido=0.8)
            for s in (-1, 1): W(f"sgabello_basso_piede_{s}", trave(0.22, 0.04, 0.22, centrata=True), 0, posa=posa_rt(math.pi / 2, (XT + s * 0.15, ys, 0.11)))
    else:
        ZH = HT
        for k in range(3):
            a = 2 * math.pi * k / 3
            tondo(f"treppiede_gamba_{k}", (XT + 0.03 * math.cos(a), YT + 0.03 * math.sin(a), ZH - 0.08), (XT + 0.3 * math.cos(a), YT + 0.3 * math.sin(a), 0.0), 0.022, 8)
        W("treppiede_fusto", LG.tornio([(0, 0.035), (0.12, 0.03)], 10), 2, posa=posa_rt(0, (XT, YT, ZH - 0.14)))
        W("testa", LG.cilindro(RV, -0.02, 0.02, 40), 2, posa=posa_rt(0, (XT, YT, ZH)), fango=0.8,
          extra=lambda P, N, c: mix(c, smooth(RV * 0.6, RV, np.hypot(P[:, 0], P[:, 1])) * 0.6, BAGNATO))
        RTd = RV
        if sedile == "sgabello":
            ys = YT - 0.55
            W("sgabello_piano", LG.cilindro(0.16, -0.02, 0.02, 20), 2, posa=posa_rt(0, (XT, ys, 0.45)), lucido=0.8)
            for k in range(3):
                a = 2 * math.pi * k / 3 + 0.4
                tondo(f"sgabello_gamba_{k}", (XT + 0.1 * math.cos(a), ys + 0.1 * math.sin(a), 0.44), (XT + 0.2 * math.cos(a), ys + 0.2 * math.sin(a), 0.0), 0.018, 8)

    # ------------------------------------------------------------------ sulla testa
    z_testa = ZH + (0.022 if tipo != "ruota_a_bastone" else 0.03)
    if sul_tornio == "pane_d_argilla_centrato":
        prof = [(0.0, 0.0), (0.075, 0.0), (0.08, 0.03), (0.07, 0.08), (0.045, 0.11), (0.0, 0.12)]
        solido(LG, "pane_d_argilla", giro_bm(prof, 40), 0, lambda P, N, k: np.repeat(BAGNATO[None], len(P), 0) * (1 + 0.15 * np.clip(-k * 6, 0, 1))[:, None], m_bagnata,
               posa=posa_rt(0, (XT, YT, z_testa)), locale=lambda P, N: P + N * (0.0015 * np.sin(P[:, 2] * 2 * math.pi / 0.012))[:, None])
    elif sul_tornio in ("vaso_a_meta", "vaso_appena_finito"):
        if sul_tornio == "vaso_a_meta":                                      # cilindro tirato su, parete spessa, orlo grezzo
            H = {"olla": 0.17, "brocca": 0.2, "catino": 0.08, "scodella": 0.05}[forma]; Rv = {"olla": 0.075, "brocca": 0.06, "catino": 0.13, "scodella": 0.07}[forma]
            cont = [(0.0, 0.0), (Rv * 1.15, 0.0), (Rv * 1.05, 0.02), (Rv, H * 0.8), (Rv * 0.97, H), (Rv * 0.97 - 0.011, H + 0.003), (Rv - 0.012, H * 0.8), (Rv - 0.014, 0.012), (0.0, 0.012)]
            solido(LG, "vaso_sul_tornio", giro_bm(cont, 40), 0, lambda P, N, k: np.repeat(BAGNATO[None], len(P), 0) * (1 + 0.18 * np.clip(-k * 6, 0, 1))[:, None], m_bagnata,
                   posa=posa_rt(0, (XT, YT, z_testa)), locale=lambda P, N: P + N * (0.0012 * np.sin(P[:, 2] * 2 * math.pi / 0.011) + 0.002 * (P[:, 2] > H * 0.95) * np.sin(np.arctan2(P[:, 1], P[:, 0]) * 7))[:, None])
        else:
            vaso("vaso_sul_tornio", forma, (XT, YT, z_testa), "bagnato", seme=SEME + 5)
        # un po' di fango liquido sulla testa attorno al vaso
        bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=40, radius=RTd * 0.95)
        solido(LG, "barbottina_sulla_testa", bm, 0, lambda P, N, k: np.repeat((BAGNATO * 0.85)[None], len(P), 0), m_bagnata, posa=posa_rt(0, (XT, YT, z_testa + 0.001)))

    # ================================================================== ATTORNO
    VASI = ["olla", "brocca", "catino", "scodella"]
    if "bacinella_e_attrezzi" in attorno:
        # bacinella sul bordo del telaio (o a terra accanto alla testa): acqua torbida, spugna, stecche, filo coi due legnetti
        bx, by = XT + (RV + 0.25 if tipo != "tornietta_a_mano" else 0.35), YT - 0.1
        bz = (ZH - 0.2 + 0.03) if (tipo == "ruota_a_calcio" and telaio == "cassa_di_tavole") else 0.0
        if bz == 0.0: POSTI.append((bx, by, 0.25))
        o, Hb = vaso("bacinella", "catino", (bx, by, bz), "cotto", s=0.75, seme=SEME + 7)
        bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=32, radius=0.12)
        solido(LG, "acqua_torbida", bm, 0, lambda P, N, k: np.repeat((CRUDO * 0.45)[None], len(P), 0), m_acqua, posa=posa_rt(0, (bx, by, bz + Hb * 0.65)))
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=0.035)
        solido(LG, "spugna", bm, 0.004, lambda P, N, k: np.repeat(SC_([0.72, 0.6, 0.38])[None], len(P), 0) * (0.7 + 0.3 * (LG.rumore(P, 120, 9, 5) > 0))[:, None], m_fibra,
               posa=posa_rt(0, (bx + 0.04, by, bz + Hb * 0.68)), locale=lambda P, N: P * [1.3, 1, 0.6] + N * (0.004 * LG.rumore(P, 90, 9, 6))[:, None])
        for k in range(2):                                                 # stecche di legno a fagiolo
            pts = [(0.05 * math.cos(a), 0.022 * math.sin(a) * (1 + 0.3 * math.cos(a))) for a in np.linspace(0, 2 * math.pi, 18, endpoint=False)]
            W(f"stecca_{k}", LG.prisma(pts, -0.003, 0.003), 0, posa=posa_rt(rr.uniform(0, 6), (bx - 0.2 - 0.12 * k, by + 0.05, bz + 0.004)) if bz else posa_rt(rr.uniform(0, 6), (bx - 0.25 - 0.12 * k, by + 0.15, 0.004)), voxel=0.002, fango=0.6)
        fp = [[bx - 0.1, by - 0.22, bz + 0.004 if bz else 0.004]]
        for t in np.linspace(0, 1, 10)[1:]:
            fp.append([bx - 0.1 + 0.25 * t, by - 0.22 + 0.06 * math.sin(t * 3), (bz if bz else 0.0) + 0.002])
        ferro("filo_per_staccare", tubo(fp, 0.001, 5))
        for p in (fp[0], fp[-1]): W(f"filo_legnetto_{p[0]:.2f}", LG.tornio([(-0.03, 0.007), (0.03, 0.007)], 8), 2, posa=lambda P, p=p: ruota(P, "y", math.pi / 2) + p, voxel=0.002)
    if "mensole_coi_vasi_crudi" in attorno:
        xs = 1.0 if FX < 0 else -1.0; Lm = 1.7
        for k, zz in enumerate((1.0, 1.45, 1.9)[:int(rr.integers(2, 4))]):
            W(f"mensola_{k}", trave(Lm, 0.3, 0.035, centrata=True), 0, posa=posa_rt(0, (xs, -0.16, zz)), fango=0.3 * INCROSTA)
            for s in (-1, 1):
                W(f"mensola_staffa_{k}_{s}", LG.prisma([(0, 0), (0.26, 0), (0.0, -0.2)], -0.02, 0.02), 0, posa=lambda P, s=s, zz=zz: ruota(ruota(P, "x", math.pi / 2), "z", -math.pi / 2) + [xs + s * (Lm / 2 - 0.15), -0.01, zz - 0.017])
            fv = VASI[k % 4] if k < 2 else rr.choice(VASI); x = xs - Lm / 2 + 0.12
            j = 0
            while x < xs + Lm / 2 - 0.1:
                o, H = vaso(f"vaso_crudo_mensola_{k}_{j}", fv, (x, -0.16 + rr.normal(0, 0.02), zz + 0.018), "crudo", s=rr.uniform(0.8, 1.0) * (0.7 if fv == "catino" else 1.0), ang=rr.uniform(0, 6), seme=SEME + 100 + 10 * k + j)
                x += {"olla": 0.27, "brocca": 0.23, "catino": 0.3, "scodella": 0.19}[fv]; j += 1
    if "asse_di_vasi_ad_asciugare" in attorno:
        p = posto_libero(0.9, yr=(-3.2, -2.2))
        if p:
            La = 1.7; za = 0.5
            W("asse_lunga", trave(La, 0.28, 0.035, centrata=True), 0, posa=posa_rt(0, (p[0], p[1], za)))
            for s in (-1, 1):
                for t in (-1, 1):
                    asta(f"cavalletto_asse_{s}_{t}", (p[0] + s * (La / 2 - 0.2) + t * 0.12, p[1], 0.0), (p[0] + s * (La / 2 - 0.2), p[1], za - 0.02), 0.04, 0.04)
            fv = rr.choice(VASI); x = p[0] - La / 2 + 0.12; j = 0
            while x < p[0] + La / 2 - 0.1:
                vaso(f"vaso_asse_{j}", fv, (x, p[1], za + 0.018), "crudo" if j % 4 else "bagnato", s=rr.uniform(0.75, 0.95) * (0.65 if fv == "catino" else 1.0), ang=rr.uniform(0, 6), seme=SEME + 200 + j)
                x += {"olla": 0.25, "brocca": 0.22, "catino": 0.28, "scodella": 0.18}[fv]; j += 1
    if "mucchio_d_argilla_bagnata" in attorno:
        p = posto_libero(0.5)
        if p:
            # mucchio a pani tagliati col filo: facce lisce e spigoli, il resto molle; mezzo coperto da una tela bagnata
            ang_m = rr.uniform(0, 6.28)
            bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=4, radius=0.38)
            def loc(P, N):
                P = P * [1.2, 0.95, 0.55]; P[:, 2] = np.maximum(P[:, 2], -0.02)
                taglio = P[:, 0] > 0.18; P[taglio, 0] = 0.18 + (P[taglio, 0] - 0.18) * 0.1
                P = P + N * (0.015 * LG.rumore(P, 6, 9, 21) * (~taglio))[:, None]
                if "impronte_di_mani" in segni:
                    P = P - N * (0.008 * smooth(0.6, 0.95, LG.rumore(P, 14, 9, 22)))[:, None]
                return P
            solido(LG, "mucchio_d_argilla", bm, 0, lambda P, N, k: np.repeat(BAGNATO[None], len(P), 0) * (1 + 0.12 * np.clip(-k * 6, 0, 1) + 0.06 * LG.rumore(P, 20, 9, 23))[:, None], m_bagnata,
                   posa=posa_rt(ang_m, (p[0], p[1], 0.0)), locale=loc)
            # tela bagnata tirata sopra la metà del mucchio che non si usa (per non farla seccare): segue la forma del mucchio
            # con 1 cm di stacco e ricade a terra in poche pieghe larghe; orlo tondo e sfrangiato
            n = 80; gx, gy = np.meshgrid(np.linspace(-0.62, 0.12, n), np.linspace(-0.5, 0.5, n))
            hx, hy, hz = 0.38 * 1.2, 0.38 * 0.95, 0.38 * 0.55
            e = gx ** 2 / hx ** 2 + gy ** 2 / hy ** 2
            gz = hz * np.sqrt(np.clip(1 - e, 0, 1)) + 0.035
            rr_ = np.sqrt(e); gz = np.where(rr_ > 1, np.maximum(0.012 + 0.0 * gz, 0.006), gz) + 0.01 * np.sin(np.arctan2(gy, gx) * 7 + 1.3) * smooth(0.85, 1.15, rr_) * smooth(1.45, 1.15, rr_)
            dentro = (gx ** 2 / (hx * 1.38) ** 2 + gy ** 2 / (hy * 1.4) ** 2) < 1 - 0.08 * (np.sin(np.arctan2(gy, gx) * 13) * 0.5 + 0.5)
            bm = bmesh.new(); vv = {}
            for i in range(n):
                for j in range(n):
                    if dentro[i, j]: vv[i, j] = bm.verts.new((gx[i, j], gy[i, j], gz[i, j]))
            for i in range(n - 1):
                for j in range(n - 1):
                    q = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]
                    if all(t in vv for t in q): bm.faces.new([vv[t] for t in q])
            bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.003)
            tela_c = colore_tela(TINTE["tela"], SEME + 25, sporco=TINTE[f"crudo_{argilla}"], sporco_forza=0.7)
            solido(LG, "tela_bagnata", bm, 0, lambda P, N, k: tela_c(P, N, k) * 0.72, m_fibra, posa=posa_rt(ang_m, (p[0], p[1], 0.0)))
    if "banco_per_battere_l_argilla" in attorno:
        p = posto_libero(0.7, yr=(-1.2, -0.5))
        if p:
            Lb, Wb, Hb = 1.2, 0.6, 0.78
            W("banco_piano", trave(Lb, Wb, 0.08, centrata=True), 0, posa=posa_rt(0, (p[0], p[1], Hb - 0.04)), fango=1.0, lucido=0.2)
            for s in (-1, 1):
                for t in (-1, 1):
                    W(f"banco_gamba_{s}_{t}", trave(Hb - 0.08, 0.09, 0.09), 0, posa=lambda P, s=s, t=t: ruota(P, "y", -math.pi / 2) + [p[0] + s * (Lb / 2 - 0.08), p[1] + t * (Wb / 2 - 0.08), 0.0], fango=0.4 * INCROSTA)
            # panetto battuto e due coni impastati pronti
            bm = LG.prisma([(-0.14, -0.1), (0.14, -0.1), (0.15, 0.1), (-0.13, 0.11)], 0.0, 0.11)
            solido(LG, "panetto_battuto", bm, 0.006, lambda P, N, k: np.repeat(CRUDO[None], len(P), 0) * (0.75 + 0.1 * LG.rumore(P, 25, 9, 26))[:, None], m_argilla,
                   posa=posa_rt(0.2, (p[0] - 0.2, p[1], Hb)), locale=lambda P, N: P + N * (0.004 * LG.rumore(P, 18, 9, 27))[:, None])
            for k in range(2):
                prof = [(0.0, 0.0), (0.07, 0.0), (0.07, 0.03), (0.04, 0.12), (0.0, 0.14)]
                solido(LG, f"cono_impastato_{k}", giro_bm(prof, 24), 0, lambda P, N, kk: np.repeat((CRUDO * 0.75)[None], len(P), 0) * (1 + 0.05 * LG.rumore(P, 30, 9, 28))[:, None], m_argilla,
                       posa=posa_rt(0, (p[0] + 0.2 + 0.18 * k, p[1] + 0.05, Hb)), locale=lambda P, N: P + N * (0.004 * np.sin(np.arctan2(P[:, 1], P[:, 0]) * 3 + P[:, 2] * 40))[:, None])
    if "vasi_cotti_accatastati" in attorno:
        p = posto_libero(0.5)
        if p:
            n = 0
            for i in range(3):                                               # fila di olle e catini impilati capovolti
                for j in range(2):
                    fv = "catino" if (i + j) % 3 == 0 else rr.choice(["olla", "brocca", "scodella"])
                    st = "cotto_invetriato" if (VETR is not None and n % 3 == 0) else "cotto"
                    if fv == "catino":
                        for h in range(3):
                            vaso(f"vaso_cotto_{n}_{h}", "catino", (p[0] + (i - 1) * 0.36, p[1] + (j - 0.5) * 0.36, 0.035 * h), st, s=0.8, ang=rr.uniform(0, 6), seme=SEME + 300 + n * 5 + h)
                    else:
                        vaso(f"vaso_cotto_{n}", fv, (p[0] + (i - 1) * 0.3, p[1] + (j - 0.5) * 0.3, 0.0), st, s=rr.uniform(0.85, 1.05), ang=rr.uniform(0, 6), seme=SEME + 300 + n * 5)
                    n += 1
    if "cocci_di_scarto" in attorno:
        p = posto_libero(0.45)
        if p:
            g = np.random.default_rng(SEME + 400)
            for k in range(int(g.integers(14, 24))):
                # coccio: pezzo di parete curva con il contorno spezzato, spesso 6 mm
                n = 7; rad = g.uniform(0.03, 0.08); pts = [(rad * g.uniform(0.55, 1.0) * math.cos(2 * math.pi * i / n), rad * g.uniform(0.55, 1.0) * math.sin(2 * math.pi * i / n)) for i in range(n)]
                bm = LG.prisma(pts, -0.003, 0.003); curv = g.uniform(4, 9)
                stc = "cotto" if g.random() < 0.8 else "crudo"; base = COTTO if stc == "cotto" else CRUDO
                d = math.sqrt(g.random()) * 0.4; a = g.uniform(0, 6.28)
                solido(LG, f"coccio_{k}", bm, 0, lambda P, N, kk, base=base, k=k: np.repeat(base[None], len(P), 0) * (0.75 + 0.25 * (N[:, 2] > 0))[:, None] * (0.85 + 0.15 * LG.rumore(P, 40, 9, k))[:, None],
                       m_cotto, posa=posa_rt(g.uniform(0, 6), (p[0] + d * math.cos(a), p[1] + d * math.sin(a), 0.02 + 0.06 * (0.4 - d) * g.random()), ang_x=g.normal(0, 0.5)),
                       locale=lambda P, N, curv=curv: np.c_[P[:, 0], P[:, 1], P[:, 2] - curv * (P[:, 0] ** 2 + 0.3 * P[:, 1] ** 2) / 2])

    # ------------------------------------------------------------------ pavimento (bagnato e schizzato attorno alla ruota), muro con finestra
    U, V, dep, col = MU.superficie("terra", STANZA, FONDO, SEME + 1, du=0.01)
    X = U + X0; Y = V - FONDO
    d = np.hypot(X - XT, Y - YT)
    if "fango_e_trucioli_a_terra" in segni:
        col = col * (1 - 0.3 * smooth(RV + 0.9, RV * 0.5, d))[..., None]        # terra più scura dove si bagna
        # trucioli d'argilla: puntini netti (non chiazze) che si diradano allontanandosi dalla ruota
        pt = (vrum(X.shape, 1, SEME + 41) > 2.3 - 0.7 * smooth(RV + 1.0, RV, d)).astype(float)
        col = col * (1 - pt[..., None]) + CRUDO * 0.8 * pt[..., None]; dep = dep + 0.002 * pt
    if telaio == "incassato_nella_buca":
        mk = ~(d < RV + 0.06)
    else: mk = None
    lastra("pavimento", U, V, dep, col, piazza((X0, -FONDO, 0.0), (1, 0, 0), (0, 1, 0), (0, 0, 1)), 0.15, maschera=mk, ruvido=0.92)
    if telaio == "incassato_nella_buca":                                     # buca: parete tonda di terra e fondo
        MU.anello("buca_parete", "terra", XT, YT, -0.2, RV + 0.06, 0.2, SEME + 42, dentro=True)
        MU.faccia_piana("buca_fondo", "terra", (XT - RV - 0.06, YT - RV - 0.06, -0.2), (1, 0, 0), (0, 1, 0), (0, 0, 1), 2 * RV + 0.12, 2 * RV + 0.12, SEME + 43,
                        extra=lambda U, V, d, c: (d, c * 0.8))
    if "schizzi_d_argilla_attorno" in segni:
        # schizzi sul telaio e sulle cose vicine: gocce piccole e nette, rilevate (non una macchia)
        g = np.random.default_rng(SEME + 44); gocce = []
        for k in range(int(g.integers(120, 220))):
            a = g.uniform(0, 6.28); dd = RTd + 0.02 + abs(g.normal(0, 0.22)); z = ZH + g.normal(-0.04, 0.05)
            if z < 0.02: continue
            bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=g.uniform(0.002, 0.006))
            gocce.append(solido(LG, f"schizzo_{k}", bm, 0, lambda P, N, kk: np.repeat((BAGNATO * 1.1)[None], len(P), 0), m_bagnata,
                                posa=posa_rt(0, (XT + dd * math.cos(a), YT + dd * math.sin(a), z)), locale=lambda P, N: P * [1.6, 1.6, 0.5]))
        unisci_maglie(gocce, "schizzi_d_argilla")
    ALTO = 3.0
    U, V, dep, col = MU.superficie("intonaco" if rr.random() < 0.6 else "pietra_locale", STANZA, ALTO, SEME + 2, du=0.01)
    mk = ~((np.abs(U + X0 - FX) < 0.4) & (V > 1.05) & (V < 1.95))
    lastra("muro_di_fondo", U, V, dep, col, piazza((X0, 0.0, 0.0), (1, 0, 0), (0, 0, 1), (0, -1, 0)), 0.15, maschera=mk, ruvido=0.88)
    for s in (-1, 1):
        MU.faccia_piana(f"finestra_spalla_{s}", "intonaco", (FX + s * 0.4, 0.45 if s < 0 else 0.0, 1.05), (0, -1, 0) if s < 0 else (0, 1, 0), (0, 0, 1), (-s, 0, 0), 0.45, 0.9, SEME + 50 + s)
    MU.faccia_piana("finestra_cielo", "intonaco", (FX - 0.4, 0.45, 1.95), (1, 0, 0), (0, -1, 0), (0, 0, -1), 0.8, 0.45, SEME + 52)
    W("finestra_davanzale", trave(0.92, 0.5, 0.05, centrata=True), 0, posa=posa_rt(0, (FX, 0.2, 1.025)))
    W("finestra_architrave", trave(1.1, 0.45, 0.14, centrata=True), 0, posa=posa_rt(0, (FX, 0.225, 2.02)), spigoli=0.004)

    # ------------------------------------------------------------------ salva e registra
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "tornio.blend"))
    REG = json.load(open(os.path.join(CARTELLA_REGOLE, "tornio.json"), encoding="utf-8")); GR = REG["variabili"]["gruppi"]
    valori = {"tipo": tipo, "telaio": telaio, "volano": volano, "sedile": sedile, "sul_tornio": sul_tornio, "forma_in_lavoro": forma,
              "segni": segni or ["nessuno"], "attorno": attorno or ["niente"], "vetrina": vetrina, "argilla": argilla, "essenza": legno_m}
    def voce(nome, v):
        st = "costruito"
        if tipo != "ruota_a_calcio" and nome == "volano": st = "non si applica (la ruota a bastone e la tornietta non hanno volano a parte)"
        if tipo == "tornietta_a_mano" and nome == "telaio": st = "non si applica (la tornietta sta su un treppiede)"
        if nome == "forma_in_lavoro" and sul_tornio in ("pane_d_argilla_centrato", "testa_pulita"): st = "costruito sui vasi crudi (sulla testa non c'è un vaso)"
        if nome == "vetrina" and v != "nessuna" and "vasi_cotti_accatastati" not in attorno: st = "scelto, non costruito (nessun vaso cotto in vista)"
        return {"variabile": GR[nome], "valore": v, "stato": st}
    R.registro["variabili"] = {k: voce(k, v) for k, v in valori.items() if k in GR}
    R.registro["scelte"].update(valori)
    t_ = lambda s: (s or "").replace("_", " ")
    righe = [f"{t_(tipo)} · testa Ø {DT:.2f} m a {HT:.2f} m" + (f" · volano Ø {DV:.2f} {t_(volano)}" if tipo == "ruota_a_calcio" else ""),
             f"{t_(telaio)} · {t_(sedile)} · argilla {t_(argilla)} · vetrina: {t_(vetrina)}",
             f"sul tornio: {t_(sul_tornio)} ({t_(forma)})",
             ", ".join(t_(x) for x in attorno[:4])]
    AG = aggancio([STANZA, FONDO, ALTO], "pavimento", lavoro=1.2, tornio={"x": XT, "y": YT, "testa_z": round(ZH, 3), "raggio": round(RV + 0.1, 3)},
                  luce={"finestra_x": FX, "nota": "finestra nel muro di fondo dell'edificio, di lato alla ruota"}, vista_azimut=65.0)
    json.dump({"seme": SEME, "tipo": tipo, "regole": R.registro, "avvisi": list(R.avvisi), "righe_pezzo": [x for x in righe if x.strip(" ·")],
               "ingombro_m": [STANZA, FONDO, ALTO], "aggancio": AG},
              open(os.path.join(OUT, "tornio.json"), "w"), indent=1, ensure_ascii=False, default=float)
    print("TORNIO OK", tipo, telaio, volano, sedile, sul_tornio, forma, attorno, segni, vetrina, argilla)
