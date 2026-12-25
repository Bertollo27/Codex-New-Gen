# Torchio da vino, sidro o olio, col letto, il carico e i recipienti (impianto dei mestieri, villaggio medievale, 25/12).
# Uso a sé:  python3 torchio.py SEME CARTELLA      (SCHEDE='{"tipo":"a_leva_con_peso","prodotto":"vino_rosso","carico":"in_pressatura","lusso":0.25}')
#   -> CARTELLA/torchio.blend + torchio.json (registro: scelte, misure, variabili con stato, righe dell'etichetta, aggancio)
# Struttura minima nel codice (torchi a leva di Borgogna e Piemonte, Hausbuch Mendel, torchi da sidro normanni, frantoi):
# letto (pietra scavata con la canaletta, tavole con le sponde, vasca murata) col becco che versa nella tinozza; carico
# secondo il prodotto (vinacce fra le tavole o nella gabbia di doghe, pastone di mele a strati con la paglia, fiscoli
# d'olive impilati), tavole e ceppi sopra; meccanismo secondo il tipo: trave lunga con la vite e la pietra di
# contrappeso, telaio con due viti e la trave di pressione, telaio con la vite centrale. Il momento (carico) decide
# l'altezza del carico e se il liquido cola. Variabili dalla scheda ricerca-reale/schede-variabili/torchio.json.
# Coordinate comuni agli impianti: chi guarda sta a y<0, z=0 il pavimento.
import math, os, sys, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from muro import lin, smooth, vrum
from mestieri_comune import (Scelte, Murature, materiale_vertici, solido, ruota, posa_rt, tubo, unisci_maglie,
                             aggancio, trave, trave_fra, sasso, giro_bm, doghe, annerisci)

if __name__ == "__main__":
    import legno as LG
    import bpy, bmesh
    from schede import RegoleSchede
    from regole import CARTELLA_REGOLE
    from porta import lastra, griglia
    from finestra import piazza
    SEME, OUT = int(sys.argv[-2]), sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
    _sc = json.loads(os.environ.get("SCHEDE", "{}") or "{}")
    R = RegoleSchede("torchio", SEME, lusso=_sc.get("lusso"))
    st_ = (R.usate.get("stato") or {}).get("id", "stato.usato").split(".")[-1]
    ctx = {"V-LUS": R.scale.get("V-LUS"), "V-REG": "centro_europea", "V-EPO": "basso_medioevo", "V-INS": "villaggio",
           "V-STA": st_ if st_ in ("nuovo", "usato", "vecchio", "logoro", "rotto", "in_rovina", "rudere") else "usato", "V-ABB": "abitato",
           **json.loads(os.environ.get("CONTESTO", "{}") or "{}")}
    S = Scelte(R, "torchio", ctx)
    TINTE = json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", "tinte", "torchio.json"), encoding="utf-8"))["colori"]
    TINTE = {k.replace("torchio_", "", 1): v for k, v in TINTE.items()}
    TB_ = json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", "tinte", "_base.json"), encoding="utf-8"))
    TINTE.setdefault("vimini", TB_.get("vimini", [0.62, 0.5, 0.33]))
    ETA = R.cursori.get("eta", 1.0)
    rr = np.random.default_rng(SEME + 191)
    SC_ = lambda c: lin(np.asarray(c, float))
    def mix(c, m, col):
        m = np.clip(np.asarray(m, float), 0, 1)[..., None]; return c * (1 - m) + np.broadcast_to(col, c.shape) * m

    # ------------------------------------------------------------------ scelte
    tipo = S.una("tipo", "forma_base", "tipo")
    letto = S.una("letto", "struttura", "letto")
    prodotto = S.una("prodotto", "sopra_addosso", "prodotto")
    carico = S.una("carico", "sopra_addosso", "carico")
    segni = S.insieme("segni", "sopra_addosso", "segni")
    attorno = S.insieme("attorno", "attorno", "attorno")
    legno_m = S.una("legno", "materiali_finitura_decoro", "legno")
    LS = S.misura("lato_letto"); LL = S.misura("lunghezza_leva") if tipo == "a_leva_con_peso" else 0.0
    if tipo == "a_vite_centrale_con_gabbia": LS = min(LS, 1.5)
    R.registro["misure"].update({"lato_letto": round(LS, 3), **({"lunghezza_leva": round(LL, 3)} if LL else {})})
    LEGNO = json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", f"legno-{legno_m}.json"), encoding="utf-8"))
    LG.imposta(SEME, R.cursori, materiale=LEGNO)
    MU = Murature(R, SEME, ETA)
    m_liquido = materiale_vertici(LG, "liquido", None, ruvido=0.06); m_polpa = materiale_vertici(LG, "polpa", None, ruvido=0.7)
    m_fibra = materiale_vertici(LG, "fibra", None, ruvido=0.9); m_ferro = materiale_vertici(LG, "ferro", None, ruvido=0.55, metallo=0.8)
    m_frutta = materiale_vertici(LG, "frutta", None, ruvido=0.35); m_pietra = materiale_vertici(LG, "pietra", None, ruvido=0.8)
    P_ = {"vino_rosso": "rosso", "vino_bianco": "bianco", "sidro": "sidro", "olio": "olio"}[prodotto]
    LIQ = SC_(TINTE[f"liquido_{P_}"]); MACCHIA = SC_(TINTE[f"macchia_{P_}"])
    BAGNATO = carico == "in_pressatura"

    def W(nome, bm, asse, posa=None, voxel=0.005, spigoli=0.0018, extra=None, macchia=0.0, **k):
        """Pezzo di legno; macchia: legno impregnato dal prodotto, più forte in basso e verso il letto."""
        ex0 = extra
        def ex(P, N, c):
            if ex0: c = ex0(P, N, c)
            if macchia and "legno_macchiato" in segni:
                m_ = macchia * (0.55 + 0.45 * smooth(1.0, 0.3, P[:, 2])) * (0.8 + 0.2 * smooth(-0.4, 0.6, LG.rumore(P, 6, 12, 71)))
                c = c * (1 - m_ * 0.45)[:, None] + MACCHIA * (m_ * 0.45)[:, None] * c * 2.2
            if "umido_e_muffa" in segni:
                c = mix(c, 0.5 * smooth(0.35, 0.0, P[:, 2]) * smooth(0.5, 1.2, LG.rumore(P, 9, 14, 72)), SC_(TINTE["muffa"]))
            return c
        return LG.pezzo(nome, bm, voxel, asse, posa=posa, spigoli=spigoli, extra=ex, **k)
    def ferro(nome, bm, posa=None, seme=0):
        c0 = SC_([0.2, 0.19, 0.18]); cr = SC_([0.42, 0.24, 0.12])
        return solido(LG, nome, bm, 0, lambda P, N, k: mix(np.repeat(c0[None], len(P), 0) * (1 + 0.25 * np.clip(-k * 4, 0, 1))[:, None], 0.55 * smooth(0.2, 0.9, LG.rumore(P, 30, 12, seme)), cr), m_ferro, posa=posa)
    def vite_bm(r0, prof, passo, L, lati=28):
        """Vite di legno: cilindro col filetto a dente (elica) intagliato, da z=0 a z=L lungo z."""
        nz = max(8, int(L / passo * 10)); bm = bmesh.new(); V = []
        for i in range(nz + 1):
            z = L * i / nz; row = []
            for j in range(lati):
                th = 2 * math.pi * j / lati; f = (z / passo - th / (2 * math.pi)) % 1.0
                r = r0 - prof * (1 - abs(2 * f - 1)) ** 1.4
                row.append(bm.verts.new((r * math.cos(th), r * math.sin(th), z)))
            V.append(row)
        for A, B in zip(V[:-1], V[1:]):
            for j in range(lati): bm.faces.new((A[j], A[(j + 1) % lati], B[(j + 1) % lati], B[j]))
        bm.faces.new(list(reversed(V[0]))); bm.faces.new(V[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm

    # ------------------------------------------------------------------ pavimento di terra battuta
    CX, CY = 0.0, -1.0
    Lx, Y0, Y1 = 9.0 if tipo != "a_leva_con_peso" else max(9.0, LL + 4.0), -5.5, 2.5
    XS = 0.0 if tipo != "a_leva_con_peso" else LL * 0.25                      # il letto sta vicino al fulcro: tutto si sposta a sinistra
    CX = -XS * 0.6
    U, V = griglia(Lx, Y1 - Y0, 0.01); X = U - Lx / 2; Y = V + Y0; s0 = SEME + 300
    dep = 0.004 * vrum(U.shape, 20, s0) + 0.002 * vrum(U.shape, 4, s0 + 1)
    col = np.broadcast_to(SC_(TINTE["terra_battuta"]), U.shape + (3,)) * (1 + 0.12 * vrum(U.shape, 30, s0 + 2) + 0.05 * vrum(U.shape, 4, s0 + 3))[..., None]
    dl = np.hypot(np.maximum(np.abs(X - CX) - LS / 2, 0), np.maximum(np.abs(Y - CY) - LS / 2, 0))
    col = col * (1 - 0.2 * smooth(1.2, 0.0, dl))[..., None]                     # pavimento più scuro e umido attorno al torchio
    if "colature_del_liquido" in segni or "legno_macchiato" in segni:
        mc = smooth(0.9, 0.0, dl) * smooth(0.2, 1.1, vrum(U.shape, 18, s0 + 4) + 0.6)
        col = mix(col, 0.45 * mc, MACCHIA * 1.2)
    lastra("pavimento", U, V, dep, col, piazza((-Lx / 2, Y0, 0.0), (1, 0, 0), (0, 1, 0), (0, 0, 1)), 0.12, ruvido=0.9)

    # ------------------------------------------------------------------ letto col becco
    HL = {"pietra_scavata": 0.55, "tavole_con_sponde": 0.6, "muratura_intonacata": 0.5}[letto]
    if tipo == "a_leva_con_peso": HL = 0.45
    BX = CX; BY = CY; YB = BY - LS / 2                                         # becco sul lato verso chi guarda
    def piano_letto(nome, tipo_s, z, seme):
        """Piano del letto a immagine: canaletta incavata tutto attorno a 7-10 cm dal bordo, che porta al becco; dove il
        carico preme il piano è macchiato del prodotto; il liquido sta nella canaletta se si pressa."""
        L = LS; U, V, dep, col = MU.superficie(tipo_s, L, L, seme, du=0.006); col = letto_vecchio(col, np.full(U.shape, HL))
        Xl, Yl = U - L / 2, V - L / 2; bordo = np.minimum(L / 2 - np.abs(Xl), L / 2 - np.abs(Yl))
        can = smooth(0.06, 0.08, bordo) * smooth(0.13, 0.11, bordo)            # canaletta
        dep = dep * 0.4 - 0.03 * can + 0.012 * smooth(0.12, 0.14, bordo)
        bec = (np.abs(Xl) < 0.05) & (Yl < -L / 2 + 0.11); dep = np.where(bec, dep - 0.03, dep)
        if "legno_macchiato" in segni or BAGNATO:
            col = mix(col, (0.55 if BAGNATO else 0.35) * smooth(0.2, 0.0, np.abs(bordo - 0.1) * (0.6 + 0.4 * vrum(U.shape, 8, seme + 1))), MACCHIA)
            col = mix(col, 0.3 * smooth(0.1, 0.3, bordo), MACCHIA * 1.3)
        if BAGNATO: col = mix(col, (can + bec) * 0.95, LIQ)
        return lastra(nome, U, V, dep, col, piazza((BX - L / 2, BY - L / 2, z), (1, 0, 0), (0, 1, 0), (0, 0, 1)), 0.2, ruvido=0.3 if BAGNATO else 0.7)
    def letto_vecchio(c, V):
        """La pietra del letto non è mai bianca: anni di mosto e d'olio la scuriscono, più in alto dove bagna."""
        c = annerisci(c, 0.22) * (1 - 0.15 * smooth(0.0, HL, V))[..., None]
        return mix(c, 0.25 + 0.2 * ("legno_macchiato" in segni), MACCHIA)
    def colature_fronte(f, U, V, d, c):
        """Fronte del letto sotto il becco: colature e alone del liquido, a righe irregolari che scendono dal becco."""
        c = letto_vecchio(c, V)
        if f != "davanti" or "colature_del_liquido" not in segni: return d, c
        x = U - LS / 2; righe = smooth(0.4, 1.0, np.abs(np.sin(x * 55 + 2 * vrum(U.shape, 6, SEME + 318))))
        m_ = smooth(0.14, 0.02, np.abs(x)) * smooth(HL * 0.15, HL, V) * (0.45 + 0.4 * righe)
        return d, mix(c, m_ * 0.75, MACCHIA * 0.9)
    if letto == "pietra_scavata":
        MU.scatola("letto", "pietra_squadrata", LS, LS, HL, (BX, BY, HL / 2), SEME + 310, senza=("sotto", "sopra"),
                   extra=colature_fronte)
        piano_letto("letto_piano", "lastra_pietra", HL, SEME + 311)
        MU.scatola("becco", "pietra_squadrata", 0.16, 0.22, 0.1, (BX, YB - 0.11, HL - 0.06), SEME + 312, senza=("sotto",))
    elif letto == "muratura_intonacata":
        MU.scatola("letto", "intonaco", LS, LS, HL, (BX, BY, HL / 2), SEME + 315, senza=("sotto", "sopra"),
                   extra=colature_fronte)
        piano_letto("letto_piano", "intonaco", HL, SEME + 316)
        MU.scatola("becco", "lastra_pietra", 0.16, 0.24, 0.08, (BX, YB - 0.12, HL - 0.05), SEME + 317, senza=("sotto",))
    else:
        # tavole spesse su due travi e quattro piedi, sponde di tavola, becco di legno a doccia
        for s in (-1, 1):
            W(f"letto_trave_{s}", trave(LS + 0.3, 0.2, 0.22, centrata=True), 0, posa=posa_rt(0, (BX, BY + s * (LS / 2 - 0.15), 0.11)), macchia=0.6)
        for i, t in enumerate(np.arange(-LS / 2 + 0.11, LS / 2, 0.22)):
            W(f"letto_tavola_{i}", trave(LS, 0.215, 0.07, centrata=True), 0, posa=posa_rt(math.pi / 2, (BX + t, BY, HL - 0.035)), macchia=1.0)
        for nm, (dx, dy, lx, ly) in {"d": (0, -LS / 2 + 0.02, LS, 0.04), "t": (0, LS / 2 - 0.02, LS, 0.04), "s": (-LS / 2 + 0.02, 0, 0.04, LS - 0.08), "x": (LS / 2 - 0.02, 0, 0.04, LS - 0.08)}.items():
            if nm == "d":
                for s in (-1, 1):
                    W(f"letto_sponda_d_{s}", trave(LS / 2 - 0.06, 0.04, 0.12, centrata=True), 0, posa=posa_rt(0, (BX + s * (LS / 4 + 0.03), BY + dy, HL + 0.06)), macchia=1.0)
            elif lx > ly: W(f"letto_sponda_{nm}", trave(lx, ly, 0.12, centrata=True), 0, posa=posa_rt(0, (BX + dx, BY + dy, HL + 0.06)), macchia=1.0)
            else: W(f"letto_sponda_{nm}", trave(ly, lx, 0.12, centrata=True), 0, posa=posa_rt(math.pi / 2, (BX + dx, BY + dy, HL + 0.06)), macchia=1.0)
        bm = LG.prisma([(-0.07, 0), (0.07, 0), (0.07, 0.05), (0.055, 0.05), (0.055, 0.014), (-0.055, 0.014), (-0.055, 0.05), (-0.07, 0.05)], 0.0, 0.3)
        W("becco", bm, 2, posa=lambda P: ruota(P, "x", -math.pi / 2 - 0.12) + [BX, YB + 0.04, HL - 0.01], macchia=1.0)
        if BAGNATO:
            U2, V2 = griglia(LS - 0.1, LS - 0.1, 0.008)
            c2 = np.broadcast_to(MACCHIA, U2.shape + (3,)) * (0.8 + 0.2 * vrum(U2.shape, 10, 5))[..., None]
            c2 = mix(c2, 0.7 * smooth(0.6, 1.4, vrum(U2.shape, 14, 6) + 0.5), LIQ)
            lastra("letto_velo", U2, V2, np.zeros(U2.shape), c2, piazza((BX - LS / 2 + 0.05, BY - LS / 2 + 0.05, HL + 0.002), (1, 0, 0), (0, 1, 0), (0, 0, 1)), 0.1, ruvido=0.12, norm=False)
    TOP = HL + (0.0 if letto != "tavole_con_sponde" else 0.002)
    BECCO = np.array([BX, YB - (0.22 if letto != "tavole_con_sponde" else 0.25), HL - (0.06 if letto != "tavole_con_sponde" else 0.05)])

    # ------------------------------------------------------------------ carico secondo prodotto e momento
    HC = {"in_pressatura": 0.38, "appena_caricato": 0.85, "scaricato_vuoto": 0.0}[carico] * rr.uniform(0.85, 1.15)
    LC = LS * 0.72 if tipo != "a_vite_centrale_con_gabbia" else LS * 0.66
    def col_polpa(P, N, k):
        if prodotto in ("vino_rosso", "vino_bianco"):
            buc = SC_(TINTE["buccia_rossa" if prodotto == "vino_rosso" else "buccia_bianca"])
            c = np.repeat(buc[None], len(P), 0) * (0.65 + 0.45 * smooth(-0.2, 0.8, LG.rumore(P, 160, 16, 3)))[:, None]
            c = mix(c, smooth(0.65, 0.8, LG.rumore(P, 220, 16, 4)) * 0.8, SC_(TINTE["raspi"]))     # raspi
            c = mix(c, smooth(0.75, 0.85, LG.rumore(P, 380, 16, 5)) * 0.9, SC_(TINTE["vinaccioli"]))  # vinaccioli
        elif prodotto == "sidro":
            c = np.repeat(SC_(TINTE["polpa_mela"])[None], len(P), 0) * (0.85 + 0.3 * LG.rumore(P, 90, 14, 5))[:, None]
            c = mix(c, 0.5 * smooth(0.0, 0.6, LG.rumore(P, 30, 12, 6)), SC_(TINTE["polpa_ossidata"]))
            c = mix(c, (LG.rumore(P, 200, 16, 7) > 0.8) * 0.8, SC_(TINTE["buccia_mela"]))
        else:
            c = np.repeat(SC_(TINTE["pasta_olive"])[None], len(P), 0) * (0.85 + 0.25 * LG.rumore(P, 120, 14, 8))[:, None]
        if BAGNATO: c = c * 0.85
        return c
    CENTRO = np.array([BX, BY, TOP])
    if HC > 0:
        if prodotto == "olio":
            # fiscoli: dischi di fibra intrecciata impilati, la pasta che trasuda dall'orlo, un palo in mezzo
            nf = max(4, int(HC / 0.06)); Rf = LC / 2
            for i in range(nf):
                z = TOP + i * HC / nf; bomb = 1.0 + (0.08 if BAGNATO else 0.0)
                cont = [(0.05, z), (Rf * bomb, z + 0.004), (Rf * bomb + 0.01, z + HC / nf * 0.5), (Rf * bomb, z + HC / nf - 0.004), (0.05, z + HC / nf)]
                def cf(P, N, k, i=i):
                    a = np.arctan2(P[:, 1] - BY, P[:, 0] - BX); r_ = np.hypot(P[:, 0] - BX, P[:, 1] - BY)
                    tr = (np.sin(a * 90) * np.sin(r_ * 140) > 0)
                    c = np.repeat(SC_(TINTE["fiscolo"])[None], len(P), 0) * np.where(tr, 1.0, 0.8)[:, None]
                    return mix(c, smooth(Rf * 0.85, Rf * 1.05, r_) * (0.8 if BAGNATO else 0.4), SC_(TINTE["pasta_olive"]))
                solido(LG, f"fiscolo_{i}", giro_bm(cont, 64), 0, cf, m_fibra, posa=posa_rt(rr.uniform(0, 6), (BX + rr.normal(0, 0.008), BY + rr.normal(0, 0.008), 0)) if False else (lambda P: P + [BX, BY, 0]))
            W("fiscoli_palo", LG.tornio([(0, 0.035), (HC + 0.15, 0.03)], 10), 2, posa=posa_rt(0, (BX, BY, TOP)), voxel=0.003, macchia=0.8)
        elif prodotto == "sidro":
            # pastone: strati di mele macinate fra strati di paglia ripiegata sugli orli (la paglia sporge a ciuffi)
            ns = max(3, int(HC / 0.11)); hs = HC / ns
            for i in range(ns):
                z = TOP + i * hs; g = np.random.default_rng(SEME + 330 + i)
                bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
                bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=10, use_grid_fill=True)
                gonf = 1.0 + (0.08 if BAGNATO else 0.02)
                solido(LG, f"pastone_strato_{i}", bm, 0, col_polpa, m_polpa, posa=posa_rt(g.normal(0, 0.03), (BX, BY, z + hs * 0.45)),
                       locale=lambda P, N, gonf=gonf, hs=hs: np.c_[P[:, 0] * LC * gonf * (1 + 0.08 * (0.25 - P[:, 2] ** 2)), P[:, 1] * LC * gonf * (1 + 0.08 * (0.25 - P[:, 2] ** 2)), P[:, 2] * hs * 0.8] + N * (0.006 * LG.rumore(P, 14, 12, i))[:, None])
                pa = []
                for j in range(int(g.integers(140, 200))):                   # paglia che spunta fra gli strati
                    lato = g.integers(4); t = g.uniform(-LC / 2, LC / 2); zz = z + hs * 0.92
                    ox, oy = [(t, -LC / 2), (t, LC / 2), (-LC / 2, t), (LC / 2, t)][lato]
                    dirx, diry = [(0, -1), (0, 1), (-1, 0), (1, 0)][lato]
                    a_ = np.array([BX + ox * gonf, BY + oy * gonf, zz]); b_ = a_ + np.array([dirx, diry, 0]) * g.uniform(0.04, 0.12) + [g.normal(0, 0.03), g.normal(0, 0.03), -g.uniform(0.0, 0.08)]
                    pa.append(solido(LG, f"paglia_{i}_{j}", tubo([a_ - np.array([dirx, diry, 0]) * 0.03, b_], 0.0025, 4), 0, lambda P, N, kk: np.repeat(SC_(TINTE["paglia"])[None], len(P), 0) * (0.8 + 0.2 * LG.rumore(P, 80, 9, 2))[:, None], m_fibra))
                unisci_maglie(pa, f"paglia_strato_{i}")
        else:
            if tipo == "a_vite_centrale_con_gabbia":
                # gabbia di doghe distanziate con due cerchi: le vinacce si vedono fra una doga e l'altra
                Rg = LC / 2; hg = max(HC + 0.12, 0.55)
                nd = int(2 * math.pi * Rg / 0.09)
                for i in range(nd):
                    a = 2 * math.pi * i / nd
                    W(f"gabbia_doga_{i}", trave(hg, 0.055, 0.03), 0, posa=lambda P, a=a: ruota(ruota(P, "y", -math.pi / 2), "z", a) + [BX + (Rg + 0.016) * math.cos(a), BY + (Rg + 0.016) * math.sin(a), TOP], macchia=1.0, voxel=0.004)
                for zz in (0.1, hg - 0.1):
                    ferro(f"gabbia_cerchio_{zz:.2f}", tubo([[BX + (Rg + 0.04) * math.cos(a), BY + (Rg + 0.04) * math.sin(a), TOP + zz] for a in np.linspace(0, 2 * math.pi, 61)], 0.01, 6))
                bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=48, radius1=Rg, radius2=Rg * 0.98, depth=HC)
                bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=4)
                solido(LG, "vinacce", bm, 0, col_polpa, m_polpa, posa=posa_rt(0, (BX, BY, TOP + HC / 2)), locale=lambda P, N: P + N * (0.01 * LG.rumore(P, 18, 12, 9))[:, None])
            else:
                # vinacce a torta quadra: col torchio stretto i fianchi si gonfiano e si fendono, il mosto esce dalle crepe
                bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=14, use_grid_fill=True)
                gonf = 0.1 if BAGNATO else 0.03
                solido(LG, "vinacce", bm, 0, col_polpa, m_polpa, posa=posa_rt(rr.normal(0, 0.02), (BX, BY, TOP + HC / 2)),
                       locale=lambda P, N: np.c_[P[:, 0] * LC * (1 + gonf * (1 - 4 * P[:, 2] ** 2)), P[:, 1] * LC * (1 + gonf * (1 - 4 * P[:, 2] ** 2)), P[:, 2] * HC] + N * (0.008 * LG.rumore(P, 16, 12, 9) + 0.004 * LG.rumore(P, 120, 14, 10) - 0.014 * (np.abs(np.sin(P[:, 0] * 11 + P[:, 2] * 4)) < 0.08))[:, None])
        # tavole di pressione (mezzane) e ceppi incrociati sopra
        zc = TOP + HC + 0.005
        for i, t in enumerate(np.arange(-LC / 2 + 0.09, LC / 2, 0.18)):
            W(f"mezzana_{i}", trave(LC + 0.06, 0.175, 0.05, centrata=True), 0, posa=posa_rt(0, (BX, BY + t, zc + 0.025)), macchia=0.9)
        zc += 0.05
        for j, t in enumerate((-LC * 0.3, LC * 0.3)):
            W(f"ceppo_{j}", trave(LC * 0.95, 0.14, 0.14, centrata=True), 0, posa=posa_rt(math.pi / 2, (BX + t, BY, zc + 0.07)), macchia=0.5)
        ZP = zc + 0.14
    else:
        # torchio vuoto: tavole e ceppi tolti e appoggiati al letto
        for i in range(3):
            W(f"mezzana_{i}", trave(LS * 0.75, 0.175, 0.05, centrata=True), 0, posa=lambda P, i=i: ruota(ruota(P, "y", 1.25), "z", 0) + [BX - LS / 2 - 0.12 - i * 0.06, BY - 0.3 + i * 0.25, 0.32], macchia=0.9)
        ZP = TOP + 0.5

    # ------------------------------------------------------------------ meccanismo
    if tipo == "a_due_viti_con_telaio":
        # telaio: due ritti robusti, architrave in cima; due viti piantate nella base che passano nella trave di pressione
        HT = 2.5; gx = LS / 2 + 0.28
        for s in (-1, 1):
            W(f"ritto_{s}", trave(HT, 0.26, 0.26), 0, posa=lambda P, s=s: ruota(P, "y", -math.pi / 2) + [BX + s * gx, BY, 0.0], macchia=0.3)
        W("architrave", trave(2 * gx + 0.5, 0.28, 0.3, centrata=True), 0, posa=posa_rt(0, (BX, BY, HT + 0.15)))
        W("trave_di_pressione", trave(2 * gx + 0.1, 0.26, 0.24, centrata=True), 0, posa=posa_rt(0, (BX, BY, ZP + 0.12)), macchia=0.6)
        for s in (-1, 1):
            xv = BX + s * (gx - 0.3)
            W(f"vite_{s}", vite_bm(0.07, 0.016, 0.06, HT - 0.1), 2, posa=posa_rt(0, (xv, BY + 0.22, 0.05)), voxel=0, spigoli=0)
            W(f"madrevite_{s}", LG.tornio([(0, 0.16), (0.16, 0.15)], 8), 2, posa=posa_rt(0.4, (xv, BY + 0.22, ZP + 0.24)), voxel=0.004)
            for t in (-1, 1):                                                  # fori per la stanga
                W(f"madrevite_{s}_foro_{t}", LG.tornio([(0, 0.022), (0.02, 0.022)], 8), 2, posa=lambda P, xv=xv, t=t: ruota(ruota(P, "x", math.pi / 2), "z", 0.4 + t * math.pi / 2) + [xv, BY + 0.22, ZP + 0.32], voxel=0.003,
                  extra=lambda P, N, c: c * 0.25)
        # le viti passano davanti alla trave: staffe che la abbracciano
        for s in (-1, 1):
            ferro(f"staffa_{s}", tubo([[BX + s * (gx - 0.3) - 0.09, BY + 0.13, ZP + 0.24], [BX + s * (gx - 0.3) - 0.09, BY + 0.33, ZP + 0.24], [BX + s * (gx - 0.3) + 0.09, BY + 0.33, ZP + 0.24], [BX + s * (gx - 0.3) + 0.09, BY + 0.13, ZP + 0.24]], 0.012, 6))
        TESTA = np.array([BX + gx - 0.3, BY + 0.22, ZP + 0.32])
    elif tipo == "a_vite_centrale_con_gabbia":
        HT = 2.3; gx = LS / 2 + 0.22
        for s in (-1, 1):
            W(f"ritto_{s}", trave(HT, 0.22, 0.22), 0, posa=lambda P, s=s: ruota(P, "y", -math.pi / 2) + [BX + s * gx, BY, 0.0], macchia=0.3)
        W("architrave", trave(2 * gx + 0.45, 0.3, 0.34, centrata=True), 0, posa=posa_rt(0, (BX, BY, HT - 0.17)))
        zt = ZP + 0.12
        W("piatto_di_pressione", LG.cilindro(LC / 2 - 0.01, 0.0, 0.08, 32), 2, posa=posa_rt(0, (BX, BY, ZP - 0.14 + 0.005)), macchia=0.8)
        W("testa_della_vite", LG.tornio([(0, 0.13), (0.22, 0.13)], 12), 2, posa=posa_rt(0, (BX, BY, zt - 0.2)), voxel=0.004)
        W("vite", vite_bm(0.085, 0.02, 0.075, HT - zt + 0.25), 2, posa=posa_rt(0, (BX, BY, zt)), voxel=0, spigoli=0)
        for t in range(4):
            a = t * math.pi / 2 + 0.3
            W(f"testa_foro_{t}", LG.tornio([(0, 0.025), (0.02, 0.025)], 8), 2, posa=lambda P, a=a: ruota(ruota(P, "x", math.pi / 2), "z", a) + [BX + 0.115 * math.sin(a), BY - 0.115 * math.cos(a), zt - 0.09], voxel=0.003, extra=lambda P, N, c: c * 0.25)
        TESTA = np.array([BX, BY, zt - 0.09])
    else:
        # torchio a leva (Clos de Vougeot, torchi a «grand point» di Borgogna, torchi a trave liguri e piemontesi):
        # un tronco squadrato a mano lungo 5-9 m passa fra due coppie di ritti: al capo sinistro i ritti del fulcro, con la
        # colonna di fori e le caviglie che tengono la trave sopra; accanto al letto i ritti di guida, anch'essi forati.
        # Ogni coppia sta su una soglia di traverso con due saettoni per lato e ha il cappello in cima. Al capo destro la
        # vite di legno passa nella trave (la madrevite è il tronco stesso, cerchiato di ferro) e scende nella pietra.
        hB, wB = rr.uniform(0.44, 0.55), rr.uniform(0.38, 0.46)               # sezione del tronco
        xf = BX - LS / 2 - 0.65; xg = BX + LS / 2 + 0.4; xe = xf + LL
        zb = ZP + 0.04; zr = zb + hB / 2                                         # centro della trave sopra il letto
        Rp, Hp = rr.uniform(0.5, 0.65), rr.uniform(0.75, 0.95); quadra = rr.random() < 0.45
        # la trave sale verso la vite: fra la trave e la pietra resta un tratto di vite lungo 0,6-1,3 m; mentre si
        # pressa la pietra è già sollevata da terra di qualche centimetro (appesa alla vite)
        ALZA = rr.uniform(0.04, 0.1) if carico == "in_pressatura" else 0.0
        ze_v = ALZA + Hp + rr.uniform(0.6, 1.3) + hB / 2
        pend = -math.atan((ze_v - zr) / max(xe - BX, 1.0))
        zc_ = lambda x: zr - (x - BX) * math.tan(pend)
        def trave_squadrata(L, w, h, seme):
            """Tronco squadrato a mano lungo x da 0 a L: sezione a spigoli smussati irregolari (smusso dove l'ascia non
            arriva, con la scorza rimasta), filo un po' storto, la punta un poco più sottile."""
            g = np.random.default_rng(seme); nx, nl = max(12, int(L / 0.15)), 36
            bm = bmesh.new(); V = []; fs = [g.uniform(0.6, 1.0) for _ in range(4)]
            for i in range(nx + 1):
                t = i / nx; x = L * t; k = 1 - 0.12 * t; sc_ = 0.03 * math.sin(t * math.pi * g.uniform(0.8, 1.6) + g.uniform(0, 6))
                row = []
                for j in range(nl):
                    th = 2 * math.pi * j / nl; c, s_ = math.cos(th), math.sin(th)
                    q = int(((th + math.pi / 4) % (2 * math.pi)) / (math.pi / 2)) % 4
                    n_ = 4.0 + 6.0 * fs[q] * (0.9 + 0.1 * math.sin(t * 2.2 + q))          # spigolo più o meno smussato
                    r = (abs(c) ** n_ + abs(s_) ** n_) ** (-1 / n_)
                    row.append(bm.verts.new((x, c * r * w / 2 * k, s_ * r * h / 2 * k + sc_)))
                V.append(row)
            for A, B in zip(V[:-1], V[1:]):
                for j in range(nl): bm.faces.new((A[j], A[(j + 1) % nl], B[(j + 1) % nl], B[j]))
            bm.faces.new(list(reversed(V[0]))); bm.faces.new(V[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm
        SCORZA = SC_(TINTE["scorza"])
        def smusso_con_scorza(P, N, c):
            """Dove la sezione è tonda (né faccia piana né spigolo), resta la scorza a strisce lungo il tronco."""
            diag = np.abs(np.abs(N[:, 1]) - np.abs(N[:, 2])) < 0.45
            m_ = diag * smooth(0.1, 0.5, LG.rumore(P * [0.15, 1, 1], 8, 12, 41))
            return mix(c, m_ * 0.85, SCORZA)
        Lt = LL + 0.75
        W("trave_della_leva", trave_squadrata(Lt, wB, hB, SEME + 340), 0, posa=lambda P: ruota(P - [0.35, 0, 0], "y", pend) + [xf, BY, zc_(xf)],
          macchia=0.35, voxel=0.008, extra=smusso_con_scorza)
        # coppie di ritti con soglia, saettoni, cappello e colonna di fori
        def coppia(nome, x, H, sez=0.3):
            gy = wB / 2 + sez / 2 + 0.01
            for t in (-1, 1):
                def fori(P, N, c, t=t):
                    lato = np.abs(N[:, 0]) > 0.7                                  # fori sulla faccia lungo la trave
                    z = P[:, 2]; foro = lato & (np.abs(P[:, 1] - (BY + t * gy)) < 0.035) & (((z - 0.9) % 0.16) < 0.06) & (z > 0.9) & (z < H - 0.2)
                    return c * np.where(foro, 0.18, 1.0)[:, None]
                W(f"{nome}_ritto_{t}", trave(H, sez, sez), 0, posa=lambda P, t=t: ruota(P, "y", -math.pi / 2) + [x, BY + t * gy, 0.2], macchia=0.2, extra=fori)
                for u in (-1, 1):                                                   # saettoni
                    a_ = np.array([x + u * 0.75, BY + t * gy, 0.25]); b_ = np.array([x + u * sez / 2, BY + t * gy, 0.95])
                    bm_, posa_ = trave_fra(a_, b_, 0.14, 0.14)
                    W(f"{nome}_saettone_{t}_{u}", bm_, 0, posa=posa_, voxel=0.005)
                W(f"{nome}_soglia_{t}", trave(1.8, 0.28, 0.2, centrata=True), 0, posa=posa_rt(0, (x, BY + t * gy, 0.1)))
            W(f"{nome}_cappello", trave(2 * gy + sez + 0.3, sez + 0.04, 0.26, centrata=True), 0, posa=posa_rt(math.pi / 2, (x, BY, H + 0.2 + 0.13)))
            return gy
        gy = coppia("fulcro", xf, max(2.5, zc_(xf) + hB / 2 + 0.6))
        coppia("guida", xg, max(2.3, zc_(xg) + hB / 2 + 0.7), sez=0.28)
        # caviglie: al fulcro sopra la trave (la tiene giù), alla guida una sotto (la regge a torchio vuoto) e una sopra
        for x, zz, nm in ((xf, zc_(xf) + hB / 2 + 0.05, "caviglia_fulcro"), (xg, zc_(xg) + hB / 2 + 0.08, "caviglia_guida")):
            W(nm, LG.tornio([(0, 0.04), (2 * gy + 0.5, 0.036)], 12), 2, posa=lambda P, x=x, zz=zz: ruota(P - [0, 0, gy + 0.25], "x", math.pi / 2) + [x, BY, zz], voxel=0.003)
        # pietra di contrappeso: blocco squadrato o tamburo grezzo, coi segni della subbia e l'occhio cerchiato di ferro
        ze = zc_(xe)
        pb = bmesh.new()
        if quadra: bmesh.ops.create_cube(pb, size=1.0); bmesh.ops.subdivide_edges(pb, edges=pb.edges[:], cuts=10, use_grid_fill=True)
        else: bmesh.ops.create_cone(pb, cap_ends=True, segments=48, radius1=1.0, radius2=0.94, depth=1.0); bmesh.ops.subdivide_edges(pb, edges=pb.edges[:], cuts=8)
        def col_pietra(P, N, k):
            c = np.repeat(SC_(TINTE["pietra"])[None], len(P), 0) * (0.78 + 0.22 * LG.rumore(P, 18, 14, 3))[:, None]
            sub = smooth(0.55, 0.75, LG.rumore(P, 70, 14, 6)) * smooth(0.0, 0.5, LG.rumore(P, 9, 12, 7))   # colpi di subbia a gruppi
            c = c * (1 - 0.12 * sub)[:, None]
            c = c * (1 + 0.15 * np.clip(-k * 6, -1, 1))[:, None]
            c = mix(c, 0.4 * smooth(0.35, 0.0, P[:, 2]), SC_(TINTE["terra_battuta"]) * 0.7)
            return mix(c, 0.35 * smooth(0.2, 1.0, LG.rumore(P, 7, 12, 4)), SC_(TINTE["muffa"])) if "umido_e_muffa" in segni else c
        loc_ = (lambda P, N: P * [2 * Rp * 0.95, 2 * Rp * 0.9, Hp] + N * (0.012 * LG.rumore(P, 10, 12, 4) + 0.005 * LG.rumore(P, 50, 12, 5))[:, None]) if quadra else \
               (lambda P, N: P * [Rp, Rp, Hp] + N * (0.014 * LG.rumore(P, 10, 12, 4) + 0.005 * LG.rumore(P, 50, 12, 5))[:, None])
        solido(LG, "pietra_di_contrappeso", pb, 0, col_pietra, m_pietra, posa=posa_rt(rr.uniform(-0.3, 0.3), (xe, BY, Hp / 2 - 0.03 + ALZA)), locale=loc_)
        ferro("pietra_cerchio_occhio", tubo([[xe + 0.17 * math.cos(a), BY + 0.17 * math.sin(a), Hp - 0.02 + ALZA] for a in np.linspace(0, 2 * math.pi, 33)], 0.018, 6), seme=7)
        top = ze + hB / 2 + 0.45                                                   # la testa della vite sopra la trave
        W("vite", vite_bm(0.12, 0.03, 0.1, top - Hp - ALZA + 0.1), 2, posa=posa_rt(0, (xe, BY, Hp + ALZA - 0.1)), voxel=0, spigoli=0, macchia=0.0)
        for zz in (ze - hB / 2 + 0.06, ze + hB / 2 - 0.06):                       # cerchi di ferro attorno al tronco della madrevite
            pts_ = []
            for a in np.linspace(0, 2 * math.pi, 41):
                c, s_ = math.cos(a), math.sin(a); r = (abs(c) ** 5 + abs(s_) ** 5) ** (-1 / 5)
                pts_.append([xe + 0.0, BY + c * r * (wB / 2 * 0.9 + 0.012), zz + 0 * s_])
            ferro(f"trave_staffa_{zz:.2f}", tubo([[xe - 0.22, BY - wB / 2 - 0.012, zz], [xe + 0.22, BY - wB / 2 - 0.012, zz], [xe + 0.22, BY + wB / 2 + 0.012, zz], [xe - 0.22, BY + wB / 2 + 0.012, zz], [xe - 0.22, BY - wB / 2 - 0.012, zz]], 0.012, 6), seme=8)
        W("testa_della_vite", LG.tornio([(0, 0.2), (0.3, 0.19)], 12), 2, posa=posa_rt(0.2, (xe, BY, top - 0.15)), voxel=0.004)
        for t in range(4):
            a = t * math.pi / 2 + 0.2
            W(f"vite_foro_{t}", LG.tornio([(0, 0.03), (0.02, 0.03)], 8), 2, posa=lambda P, a=a: ruota(ruota(P, "x", math.pi / 2), "z", a) + [xe + 0.185 * math.sin(a), BY - 0.185 * math.cos(a), top - 0.01], voxel=0.003, extra=lambda P, N, c: c * 0.2)
        TESTA = np.array([xe, BY, top - 0.01])
        if HC > 0:                                                              # sotto la trave, sopra i ceppi, un tassello
            W("tassello", trave(0.5, wB, 0.06, centrata=True), 0, posa=posa_rt(0, (BX, BY, ZP + 0.01)), macchia=0.4)
    if "barra_di_manovra" in attorno:
        Lb = 1.6 if tipo != "a_leva_con_peso" else 1.9
        if carico == "in_pressatura" or rr.random() < 0.5:                       # infilata nella testa della vite
            a = rr.uniform(0, 6.28); d_ = np.array([math.cos(a), math.sin(a), 0.0])
            if tipo != "a_leva_con_peso": d_ = np.array([math.cos(a) * 0.3, -1.0, 0.0]); d_ /= np.linalg.norm(d_)
            W("barra_di_manovra", LG.tornio([(0, 0.022), (Lb, 0.02)], 10), 2, posa=lambda P, d_=d_: ruota(ruota(P - [0, 0, 0.15], "y", math.pi / 2), "z", math.atan2(d_[1], d_[0])) + TESTA, voxel=0.003)
        else:
            W("barra_di_manovra", LG.tornio([(0, 0.022), (Lb, 0.02)], 10), 2, posa=lambda P: ruota(ruota(P, "y", 0.22), "z", 0.3) + [BX + LS / 2 + 0.25, BY + 0.5, 0.02], voxel=0.003)

    # ------------------------------------------------------------------ tinozza sotto il becco, getto
    if "tinozza_sotto_il_becco" in attorno:
        rT, hT = 0.32, min(BECCO[2] - 0.08, 0.42) if letto != "pietra_scavata" else min(BECCO[2] - 0.08, 0.4)
        TX, TY = BECCO[0], BECCO[1] - rT * 0.6
        for i_, bm in enumerate(doghe(TX, TY, rT * 0.88, rT, hT, 18, SEME + 400, spess=0.022)):
            W(f"tinozza_doga_{i_}", bm, 2, voxel=0.004, macchia=0.7)
        for zz in (0.06, hT - 0.06):
            r_ = rT * 0.88 + rT * 0.12 * zz / hT + 0.006
            ferro(f"tinozza_cerchio_{zz:.2f}", tubo([[TX + r_ * math.cos(a), TY + r_ * math.sin(a), zz] for a in np.linspace(0, 2 * math.pi, 49)], 0.005, 5))
        W("tinozza_fondo", LG.cilindro(rT * 0.88 - 0.02, 0.0, 0.03, 32), 2, posa=posa_rt(0, (TX, TY, 0.01)))
        zl = hT * (0.7 if BAGNATO else (0.35 if carico == "appena_caricato" else 0.15))
        bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=40, radius=rT * 0.88 + rT * 0.12 * zl / hT - 0.022)
        solido(LG, "tinozza_liquido", bm, 0, lambda P, N, k: mix(np.repeat(LIQ[None], len(P), 0), (BAGNATO and prodotto != "olio") * 0.5 * smooth(0.06, 0.0, np.hypot(P[:, 0], P[:, 1] + rT * 0.6)), SC_(TINTE["schiuma"])), m_liquido,
               posa=posa_rt(0, (TX, TY, zl)))
        if BAGNATO:
            gp = [BECCO + [0, -0.03 - 0.06 * t ** 0.5, -(BECCO[2] - zl) * t] for t in np.linspace(0, 1, 10)]
            solido(LG, "getto", tubo(gp, [0.016 - 0.006 * t for t in np.linspace(0, 1, 10)], 8), 0, lambda P, N, k: np.repeat((LIQ * 1.3)[None], len(P), 0), m_liquido)
        if "colature_del_liquido" in segni:                                     # colature sul fianco della tinozza
            cl = []
            for j in range(int(rr.integers(3, 7))):
                a = -math.pi / 2 + rr.normal(0, 0.5); r_ = rT + 0.004; z0_ = hT - 0.01; z1_ = z0_ - rr.uniform(0.08, 0.3)
                cl.append(solido(LG, f"colatura_{j}", tubo([[TX + r_ * math.cos(a), TY + r_ * math.sin(a), z] for z in np.linspace(z0_, z1_, 6)], [0.007 - 0.004 * t for t in np.linspace(0, 1, 6)], 5), 0,
                                 lambda P, N, k: np.repeat((MACCHIA * 0.8)[None], len(P), 0), m_liquido))
            unisci_maglie(cl, "colature")

    # ================================================================== ATTORNO
    POSTI = [(BX, BY, LS * 0.75 + 0.3), (BECCO[0], BECCO[1] - 0.25, 0.45)]
    if tipo == "a_leva_con_peso":
        for x_ in np.arange(BX, BX - LS / 2 - 0.55 + LL + 0.6, 0.5): POSTI.append((x_, BY, 0.6))
    else: POSTI.append((BX, BY, LS / 2 + 0.6))
    def libero(x, y, r):
        if abs(x) > Lx / 2 - 0.3 - r or y < Y0 + 0.5 + r or y > Y1 - 0.3 - r: return False
        return all(math.hypot(x - px, y - py) > r + pr for (px, py, pr) in POSTI)
    def posto_libero(r, yr=None, xr=None):
        yr = yr or (Y0 + 0.6, Y1 - 0.4); xr = xr or (-Lx / 2 + 0.4, Lx / 2 - 0.4)
        if yr[1] - yr[0] < 2 * r or xr[1] - xr[0] < 2 * r: return None
        for _ in range(500):
            x = rr.uniform(xr[0] + r, xr[1] - r); y = rr.uniform(yr[0] + r, yr[1] - r)
            if libero(x, y, r): POSTI.append((x, y, r)); return x, y
        return None
    FRUTTO = {"vino_rosso": "uva_nera", "vino_bianco": "uva_bianca", "sidro": "mela", "olio": "oliva"}[prodotto]
    def frutti(nome, cx, cy, z0, Rr, h, n, seme):
        """Mucchio di frutti dentro un recipiente: grappoli (acini a palline in grappolo), mele, olive."""
        g = np.random.default_rng(seme); out = []
        for k in range(n):
            u, v_ = g.uniform(-1, 1), g.uniform(-1, 1)
            if u * u + v_ * v_ > 1: continue
            zz = z0 + h * math.sqrt(max(0.0, 1 - u * u - v_ * v_)) * g.uniform(0.6, 1.0)
            c_ = np.array([cx + Rr * u, cy + Rr * v_, zz])
            if FRUTTO.startswith("uva"):
                tin = SC_(TINTE["acino_nero" if FRUTTO == "uva_nera" else "acino_bianco"]) * g.uniform(0.85, 1.15)
                for a_ in range(int(g.integers(10, 18))):
                    q = c_ + [g.normal(0, 0.03), g.normal(0, 0.03), -abs(g.normal(0, 0.04))]
                    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=g.uniform(0.008, 0.011))
                    out.append(solido(LG, f"{nome}_acino_{k}_{a_}", bm, 0, lambda P, N, kk, tin=tin: np.repeat(tin[None], len(P), 0) * (0.85 + 0.3 * np.clip(N[:, 2], 0, 1))[:, None], m_frutta, posa=posa_rt(0, q)))
            elif FRUTTO == "mela":
                tin = SC_(TINTE[g.choice(["mela_rossa", "mela_gialla", "mela_verde"])]); rm = g.uniform(0.032, 0.042)
                bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=rm)
                out.append(solido(LG, f"{nome}_mela_{k}", bm, 0, lambda P, N, kk, tin=tin: mix(np.repeat(tin[None], len(P), 0), 0.4 * smooth(-0.3, 0.6, LG.rumore(P, 40, 9, k)), SC_(TINTE["mela_gialla"])), m_frutta,
                                  posa=posa_rt(g.uniform(0, 6), c_), locale=lambda P, N, rm=rm: P * [1, 1, 0.88] - N * (0.008 * np.exp(-((P[:, 0] ** 2 + P[:, 1] ** 2) / (rm * 0.3) ** 2)) * (P[:, 2] > 0))[:, None]))
            else:
                for a_ in range(6):
                    q = c_ + g.normal(0, 0.02, 3); bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=6, radius=0.009)
                    out.append(solido(LG, f"{nome}_oliva_{k}_{a_}", bm, 0, lambda P, N, kk: np.repeat(SC_(TINTE["oliva"])[None], len(P), 0), m_frutta,
                                      posa=posa_rt(g.uniform(0, 6), q), locale=lambda P, N: P * [1.35, 1, 1]))
        return unisci_maglie(out, nome)
    def cesta(nome, cx, cy, Rb, Hb, seme, gerla=False):
        cont = [(0.0, 0.01), (Rb * 0.8, 0.01), (Rb, 0.06), (Rb * (1.1 if not gerla else 1.25), Hb), (Rb * (1.1 if not gerla else 1.25) - 0.012, Hb), (Rb - 0.012, 0.06), (Rb * 0.8 - 0.01, 0.022), (0.0, 0.022)]
        def cc(P, N, kk):
            a = np.arctan2(P[:, 1], P[:, 0]); z = P[:, 2]
            tr = (np.sin(a * 34) * np.sin(z * 2 * math.pi / 0.032) > 0)
            c = np.repeat(SC_(TINTE["vimini"])[None], len(P), 0) * np.where(tr, 1.0, 0.78)[:, None]
            return mix(c * (0.9 + 0.1 * LG.rumore(P, 40, 9, 8))[:, None], 0.35 * smooth(0.25, 0.0, z) * ("legno_macchiato" in segni), MACCHIA)
        solido(LG, nome, giro_bm(cont, 72), 0, cc, m_fibra, posa=posa_rt(0, (cx, cy, 0.0)),
               locale=lambda P, N: P + N * (0.003 * np.sin(np.arctan2(P[:, 1], P[:, 0]) * 34) * np.sin(P[:, 2] * 2 * math.pi / 0.032))[:, None])
        Ro = Rb * (1.1 if not gerla else 1.25)
        solido(LG, nome + "_orlo", tubo([[Ro * math.cos(a) + cx, Ro * math.sin(a) + cy, Hb] for a in np.linspace(0, 2 * math.pi, 73)], 0.016, 8), 0,
               lambda P, N, kk: np.repeat((SC_(TINTE["vimini"]) * 0.9)[None], len(P), 0), m_fibra)
        return Ro
    if "ceste_di_frutta" in attorno:
        POSTI.append((BECCO[0], BECCO[1] - 1.2, 0.75))                       # la tinozza sotto il becco resta in vista
        p = posto_libero(0.8, yr=(Y0 + 0.6, BY + 0.4))
        if p:
            for k in range(int(rr.integers(2, 4))):
                cx_, cy_ = p[0] + (k - 1) * 0.6 + rr.normal(0, 0.05), p[1] + rr.normal(0, 0.1)
                gerla = FRUTTO.startswith("uva") and k == 0
                Rb, Hb = (0.22, 0.6) if gerla else (0.25, 0.3)
                Ro = cesta(f"cesta_{k}", cx_, cy_, Rb, Hb, SEME + 450 + k, gerla)
                frutti(f"cesta_{k}_frutti", cx_, cy_, Hb - 0.04, Ro * 0.85, 0.1, 22 if FRUTTO != "oliva" else 40, SEME + 460 + k)
    if "tino_di_pigiatura" in attorno:
        p = posto_libero(0.85)
        if p:
            rT, hT = rr.uniform(0.55, 0.75), rr.uniform(0.55, 0.75)
            for i_, bm in enumerate(doghe(p[0], p[1], rT * 0.9, rT, hT, 28, SEME + 480, spess=0.03)):
                W(f"tino_doga_{i_}", bm, 2, voxel=0.005, macchia=0.8)
            for zz in (0.08, hT * 0.5, hT - 0.07):
                r_ = rT * 0.9 + rT * 0.1 * zz / hT + 0.008
                ferro(f"tino_cerchio_{zz:.2f}", tubo([[p[0] + r_ * math.cos(a), p[1] + r_ * math.sin(a), zz] for a in np.linspace(0, 2 * math.pi, 65)], 0.006, 5))
            W("tino_fondo", LG.cilindro(rT * 0.9 - 0.03, 0.0, 0.04, 40), 2, posa=posa_rt(0, (p[0], p[1], 0.01)))
            zf = hT * rr.uniform(0.55, 0.8)
            bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=48, radius=rT * 0.9 + rT * 0.1 * zf / hT - 0.03)
            solido(LG, "tino_pigiato", bm, 0, col_polpa, m_polpa, posa=posa_rt(0, (p[0], p[1], zf)))
            frutti("tino_frutti", p[0], p[1], zf, rT * 0.7, 0.08, 40 if FRUTTO != "oliva" else 60, SEME + 485)
    if "botti" in attorno:
        p = posto_libero(1.0, yr=(BY + 0.1, Y1 - 0.4)) or posto_libero(1.0)
        if p:
            # botti coricate su due travetti (sedili), il tappo in alto
            for k in range(int(rr.integers(1, 3))):
                bx, by = p[0] + (k - 0.5) * 0.85, p[1]; rB, LB = rr.uniform(0.3, 0.38), rr.uniform(0.75, 0.95)
                for i_, bm in enumerate(doghe(0, 0, rB * 0.86, rB * 0.86, LB, 22, SEME + 500 + k, spess=0.025, rigonfia=rB * 0.14)):
                    W(f"botte_{k}_doga_{i_}", bm, 2, voxel=0.005, posa=lambda P, bx=bx, by=by, LB=LB, rB=rB: ruota(P - [0, 0, LB / 2], "x", math.pi / 2) + [bx, by, rB + 0.1], macchia=0.3)
                for zz in (0.06, LB * 0.25, LB * 0.75, LB - 0.06):
                    r_ = rB * 0.86 + rB * 0.14 * math.sin(math.pi * zz / LB) + 0.006
                    ferro(f"botte_{k}_cerchio_{zz:.2f}", tubo([[bx + r_ * math.cos(a), by - LB / 2 + zz, rB + 0.1 + r_ * math.sin(a)] for a in np.linspace(0, 2 * math.pi, 49)], 0.005, 5))
                for s in (-1, 1):
                    W(f"botte_{k}_fondo_{s}", LG.cilindro(rB * 0.86 - 0.012, 0.0, 0.025, 32), 2, posa=lambda P, bx=bx, by=by, s=s, LB=LB, rB=rB: ruota(P, "x", math.pi / 2) + [bx, by + s * (LB / 2 - 0.035), rB + 0.1])
                for s in (-1, 1):
                    W(f"botte_{k}_sedile_{s}", trave(0.5, 0.08, 0.1, centrata=True), 0, posa=posa_rt(0, (bx, by + s * LB * 0.3, 0.05)))
                W(f"botte_{k}_tappo", LG.tornio([(0, 0.025), (0.035, 0.022)], 8), 2, posa=posa_rt(0, (bx, by, 2 * rB * (1.0) + 0.1 - 0.01)), voxel=0.003)
    if "mucchio_di_vinacce" in attorno or carico == "scaricato_vuoto":
        p = posto_libero(0.7)
        if p:
            # torta spremuta spaccata a zolle: i pezzi tengono la forma squadrata del letto e gli strati
            g = np.random.default_rng(SEME + 530); pz = []
            for k in range(int(g.integers(7, 13))):
                bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=4, use_grid_fill=True)
                s_ = (g.uniform(0.15, 0.35), g.uniform(0.12, 0.3), g.uniform(0.06, 0.12))
                pz.append(solido(LG, f"vinacce_zolla_{k}", bm, 0, col_polpa, m_polpa, posa=posa_rt(g.uniform(0, 6), (p[0] + g.normal(0, 0.25), p[1] + g.normal(0, 0.2), s_[2] / 2 + abs(g.normal(0, 0.05))), ang_x=g.normal(0, 0.3)),
                                 locale=lambda P, N, s_=s_: P * s_ + N * (0.008 * LG.rumore(P, 8, 12, 9))[:, None]))
            unisci_maglie(pz, "mucchio_di_vinacce")
    if "secchi_e_imbuti" in attorno:
        p = posto_libero(0.45)
        if p:
            rS, hS = 0.15, 0.3
            for i_, bm in enumerate(doghe(p[0], p[1], rS * 0.85, rS, hS, 12, SEME + 560, spess=0.014)):
                W(f"secchio_doga_{i_}", bm, 2, voxel=0.003, macchia=0.7)
            for zz in (0.05, hS - 0.04):
                r_ = rS * 0.85 + rS * 0.15 * zz / hS + 0.004
                ferro(f"secchio_cerchio_{zz:.2f}", tubo([[p[0] + r_ * math.cos(a), p[1] + r_ * math.sin(a), zz] for a in np.linspace(0, 2 * math.pi, 33)], 0.004, 5))
            ferro("secchio_manico", tubo([[p[0] + rS * math.cos(a), p[1], hS + 0.12 * math.sin(a) + 0.0] for a in np.linspace(0, math.pi, 13)], 0.005, 5))
            # imbuto di legno tornito, coricato accanto
            cont = [(0.015, 0.0), (0.015, 0.12), (0.12, 0.26), (0.13, 0.27), (0.11, 0.27), (0.006, 0.13), (0.006, 0.0)]
            W("imbuto", giro_bm(cont, 32), 2, posa=lambda P: ruota(ruota(P, "y", math.pi / 2 - 0.25), "z", 0.7) + [p[0] + 0.35, p[1] + 0.05, 0.11], voxel=0.003, macchia=0.9)
    if "residui_a_terra" in segni:
        g = np.random.default_rng(SEME + 590); res = []
        for k in range(int(g.integers(50, 90))):
            a = g.uniform(0, 6.28); d = LS * 0.55 + abs(g.normal(0, 0.5))
            x_, y_ = BX + d * math.cos(a), BY + d * math.sin(a)
            if FRUTTO.startswith("uva"):
                bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=6, radius=g.uniform(0.006, 0.012))
                tin = SC_(TINTE["buccia_rossa" if FRUTTO == "uva_nera" else "buccia_bianca"]) if g.random() < 0.7 else SC_(TINTE["raspi"])
            elif FRUTTO == "mela":
                bm = sasso(g.uniform(0.01, 0.025), SEME + 591 + k, (1.2, 1, 0.6), sub=1); tin = SC_(TINTE["polpa_ossidata"])
            else:
                bm = sasso(g.uniform(0.005, 0.009), SEME + 591 + k, (1.3, 1, 0.8), sub=1); tin = SC_(TINTE["pasta_olive"])
            res.append(solido(LG, f"residuo_{k}", bm, 0, lambda P, N, kk, tin=tin: np.repeat(tin[None], len(P), 0), m_polpa, posa=posa_rt(g.uniform(0, 6), (x_, y_, 0.003))))
        unisci_maglie(res, "residui_a_terra")

    # ------------------------------------------------------------------ salva e registra
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "torchio.blend"))
    REG = json.load(open(os.path.join(CARTELLA_REGOLE, "torchio.json"), encoding="utf-8")); GR = REG["variabili"]["gruppi"]
    PREF = {"tinozza_sotto_il_becco": "tinozza_liquido", "tino_di_pigiatura": "tino_pigiato", "botti": "botte_", "ceste_di_frutta": "cesta_",
            "mucchio_di_vinacce": "mucchio_di_vinacce", "secchi_e_imbuti": "secchio_doga", "barra_di_manovra": "barra_di_manovra"}
    nomi_ = [o.name for o in bpy.data.objects]
    valori = {"tipo": tipo, "letto": letto, "prodotto": prodotto, "carico": carico, "segni": segni or ["nessuno"], "attorno": attorno or ["niente"], "essenza": legno_m}
    def voce(nome, v):
        st = "costruito"
        if nome == "attorno":
            manca = [x for x in v if x in PREF and not any(n.startswith(PREF[x]) for n in nomi_)]
            if manca: st = "costruito in parte (" + ", ".join(x + ": non costruito, manca lo spazio" for x in manca) + ")"
        return {"variabile": GR[nome], "valore": v, "stato": st}
    R.registro["variabili"] = {k: voce(k, v) for k, v in valori.items() if k in GR}
    R.registro["scelte"].update(valori)
    t_ = lambda s: (s or "").replace("_", " ")
    righe = [f"{t_(tipo)} · letto di {t_(letto)} da {LS:.2f} m" + (f" · leva {LL:.1f} m" if LL else ""),
             f"{t_(prodotto)} · {t_(carico)} · legno di {t_(legno_m)}",
             ", ".join(t_(x) for x in segni), ", ".join(t_(x) for x in attorno[:4])]
    ING = [Lx, Y1 - Y0, 2.7]
    AG = aggancio(ING, "pavimento", lavoro=1.2, torchio={"x": BX, "y": BY, "lato": round(LS, 3), "alto": 2.5 if tipo != "a_leva_con_peso" else 2.4, "leva": round(LL, 3)},
                  nota="in cantina, sotto una tettoia o nel cortile; il torchio a leva vuole un locale lungo quanto la trave più un metro", vista_azimut=20.0)
    json.dump({"seme": SEME, "tipo": tipo, "regole": R.registro, "avvisi": list(R.avvisi), "righe_pezzo": [x for x in righe if x.strip(" ·")],
               "ingombro_m": ING, "aggancio": AG},
              open(os.path.join(OUT, "torchio.json"), "w"), indent=1, ensure_ascii=False, default=float)
    print("TORCHIO OK", tipo, letto, prodotto, carico, round(LS, 2), segni, attorno, legno_m)
