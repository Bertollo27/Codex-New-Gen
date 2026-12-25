# Carbonaia e piazzola del carbonaio (impianto dei mestieri, villaggio medievale, 25/12).
# Uso a sé:  python3 carbonaia.py SEME CARTELLA      (SCHEDE='{"tipo":"cumulo_a_legna_ritta","momento":"in_cottura","lusso":0.12}')
#   -> CARTELLA/carbonaia.blend + carbonaia.json (registro: scelte, misure, variabili con stato, righe dell'etichetta, aggancio)
# Struttura minima nel codice (Diderot, tavole «Charbon de bois»; carbonaie ricostruite degli ecomusei; Biringuccio):
# aia spianata (in piano, terrazzata col muretto a secco a valle, scavata nel pendio), cumulo a cupola di legna attorno a
# un camino di pali, coperto di zolle, foglie o paglia e terra, sfiatatoi in file. Il momento del lavoro decide che cosa
# si vede: legna ritta e camino (in costruzione), cupola coperta e fumante (accesa, in cottura), carbone nero scoperto a
# rastrello (scoperchiata), piazzola nera vuota. Danni dal caso reale: la copertura cala e si spacca a lembi dove il fuoco
# ha mangiato la legna, e nel buco si vede la legna carbonizzata (geometria, non una macchia); i rattoppi sono terra fresca
# battuta con le zolle. Attorno: capanna conica, cataste, scala, paraventi di frasche, carbone, ceste e sacchi, attrezzi,
# mastello, terra di copertura. Variabili dalla scheda ricerca-reale/schede-variabili/carbonaia.json.
# Coordinate comuni agli impianti: chi guarda sta a y<0, z=0 il piano dell'aia.
import math, os, sys, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from muro import lin, smooth, vrum
from mestieri_comune import (Scelte, Murature, materiale_vertici, solido, ruota, posa_rt, tubo, unisci_maglie,
                             aggancio, trave, trave_fra, sasso, giro_bm, doghe, sacco_bm, colore_tela, annerisci)

if __name__ == "__main__":
    import legno as LG
    import bpy, bmesh
    from schede import RegoleSchede
    from regole import CARTELLA_REGOLE
    from porta import lastra, griglia
    SEME, OUT = int(sys.argv[-2]), sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
    _sc = json.loads(os.environ.get("SCHEDE", "{}") or "{}")
    R = RegoleSchede("carbonaia", SEME, lusso=_sc.get("lusso"))
    st_ = (R.usate.get("stato") or {}).get("id", "stato.usato").split(".")[-1]
    ctx = {"V-LUS": R.scale.get("V-LUS"), "V-REG": "centro_europea", "V-EPO": "basso_medioevo", "V-INS": "bosco",
           "V-STA": st_ if st_ in ("nuovo", "usato", "vecchio", "logoro", "rotto", "in_rovina", "rudere") else "usato", "V-ABB": "abitato",
           **json.loads(os.environ.get("CONTESTO", "{}") or "{}")}
    S = Scelte(R, "carbonaia", ctx)
    TINTE = json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", "tinte", "carbonaia.json"), encoding="utf-8"))["colori"]
    TINTE = {k.replace("carbonaia_", "", 1): v for k, v in TINTE.items()}
    TB_ = json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", "tinte", "_base.json"), encoding="utf-8"))
    TINTE.setdefault("vimini", TB_.get("vimini", [0.62, 0.5, 0.33]))
    ETA = R.cursori.get("eta", 1.0)
    rr = np.random.default_rng(SEME + 171)
    SC_ = lambda c: lin(np.asarray(c, float))
    def mix(c, m, col):
        m = np.clip(np.asarray(m, float), 0, 1)[..., None]; return c * (1 - m) + np.broadcast_to(col, c.shape) * m

    # ------------------------------------------------------------------ scelte
    tipo = S.una("tipo", "forma_base", "tipo")
    copertura = S.una("copertura", "struttura", "copertura")
    aia = S.una("aia", "struttura", "aia")
    momento = S.una("momento", "sopra_addosso", "momento")
    segni = S.insieme("segni", "sopra_addosso", "segni")
    attorno = S.insieme("attorno", "attorno", "attorno")
    legno_m = S.una("legno", "materiali_finitura_decoro", "legno")
    D = S.misura("diametro"); HR = S.misura("altezza_su_diametro")
    if tipo == "cumulo_a_legna_coricata": HR *= 0.82
    if tipo == "fossa_da_carbone": HR = 0.12; D = min(D, 4.5)
    sfiat = S.una("sfiatatoi", "struttura", "sfiatatoi", ammessi=["una_fila"] if D < 3.6 else (["una_fila", "due_file"] if D < 5 else None))
    if tipo != "fossa_da_carbone":                                            # file chieste dalla ricetta: il cumulo cresce fin dove ci stanno
        D = max(D, {"una_fila": 0.0, "due_file": 3.6, "tre_file": 5.0}[sfiat])
    LEGNO = json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", f"legno-{legno_m}.json"), encoding="utf-8"))
    LG.imposta(SEME, R.cursori, materiale=LEGNO)
    COPERTA = momento in ("appena_accesa", "in_cottura")
    if momento == "in_cottura": HR *= 0.9                                     # in cottura il cumulo cala
    RD, H = D / 2, D * HR
    if momento == "scoperchiata": H *= 0.62
    R.registro["misure"].update({"diametro": round(D, 3), "altezza": round(H, 3)})
    CX, CY = 0.0, -0.6                                                         # centro della carbonaia
    RA = RD + rr.uniform(1.6, 2.3)                                             # raggio dell'aia
    vento = rr.uniform(0, 2 * math.pi); VW = np.array([math.cos(vento), math.sin(vento), 0.0])
    if VW[1] < -0.3: VW = -VW                                                  # il fumo va via da chi guarda, di lato o dietro

    m_carbone = materiale_vertici(LG, "carbone", None, ruvido=0.62, metallo=0.22)   # carbone di legna: opaco con un riflesso satinato, mai lucido
    m_terra = materiale_vertici(LG, "terra", None, ruvido=0.95); m_fibra = materiale_vertici(LG, "fibra", None, ruvido=0.9)
    m_ferro = materiale_vertici(LG, "ferro", None, ruvido=0.55, metallo=0.8); m_acqua = materiale_vertici(LG, "acqua", None, ruvido=0.05)
    m_scorza = materiale_vertici(LG, "scorza", None, ruvido=0.85); m_tela = materiale_vertici(LG, "tela", None, ruvido=0.9)
    MU = Murature(R, SEME, ETA)
    SCORZA = SC_(TINTE[f"corteccia_{legno_m}"]); TAGLIO = SC_(LEGNO["colori"]["chiaro"])
    TERRA_N = SC_(TINTE["terra_di_carbonaia"]); TERRA_B = SC_(TINTE["terra_di_bosco"])
    BASE_COP = TERRA_N if "aia_nera_di_polvere" in segni else SC_(TINTE["terra_di_copertura"])

    def W(nome, bm, asse, posa=None, voxel=0.005, spigoli=0.0018, extra=None, **k):
        return LG.pezzo(nome, bm, voxel, asse, posa=posa, spigoli=spigoli, extra=extra, **k)
    def ferro(nome, bm, posa=None, seme=0):
        c0 = SC_([0.2, 0.19, 0.18]); cr = SC_([0.42, 0.24, 0.12])
        return solido(LG, nome, bm, 0, lambda P, N, k: mix(np.repeat(c0[None], len(P), 0) * (1 + 0.25 * np.clip(-k * 4, 0, 1))[:, None], 0.55 * smooth(0.2, 0.9, LG.rumore(P, 30, 12, seme)), cr), m_ferro, posa=posa)
    def col_scorza(sc, seme, taglio=None, carbon=0.0):
        """Ciocco con la scorza (grana a solchi lungo il pezzo) e, se c'è, la testa tagliata chiara con gli anelli."""
        def f(P, N, k):
            c = np.repeat(sc[None], len(P), 0) * (0.8 + 0.2 * (LG.rumore(P * [1, 1, 0.2], 90, 14, seme) > 0))[:, None] * (1 + 0.12 * LG.rumore(P, 6, 10, seme + 1))[:, None]
            if taglio is not None:
                tt = taglio(P, N)
                if tt is not None: c = mix(c, tt, TAGLIO * (0.85 + 0.15 * np.sin(np.linalg.norm(P[:, :2] - P[:, :2].mean(0), axis=1) * 300))[:, None])
            if carbon: c = mix(c, carbon, SC_(TINTE["carbone"]) * (1 + 0.5 * (np.sin(P[:, 0] * 120) * np.sin(P[:, 1] * 120) > 0.6))[:, None])
            return c
        return f

    # ------------------------------------------------------------------ profilo del cumulo
    def prof(r):
        """Quota del cumulo alla distanza r dal centro (pan di zucchero schiacciato: fianchi ripidi al piede, cima tonda)."""
        t = np.clip(np.asarray(r, float) / RD, 0, 1.2); tc = np.minimum(t, 1.0); t_ = t; t = tc
        if tipo == "cumulo_a_legna_coricata": z = H * (1 - t ** 2.4) ** 0.85
        elif tipo == "fossa_da_carbone": z = H * (1 - t ** 2) ** 0.7
        else: z = H * (1 - t ** 2.0) ** 0.75 * (1 + 0.06 * (1 - t))
        return np.where(t_ < 1, z, -0.05 * (t_ - 1) / 0.2)
    def qc(r): return float(np.asarray(prof(np.array([r], float))).ravel()[0])
    def dprof(r): return (prof(r + 0.01) - prof(r - 0.01)) / 0.02
    # sfiatatoi: file a quote fisse, fori a 0,5-1 m l'uno dall'altro; aperti solo in una fila (il carbonaio li apre a giro)
    n_file = {"una_fila": 1, "due_file": 2, "tre_file": 3}[sfiat]
    SF = []
    for i in range(n_file):
        tz = [0.22, 0.42, 0.6][i] if n_file > 1 else 0.3
        rz = RD * math.sqrt(max(0.0, 1 - (1 - tz) ** (1 / 0.75))) if tipo == "cumulo_a_legna_ritta" else RD * (1 - tz) ** 0.6
        rz = RD * (1 - tz * 0.55) if tipo != "cumulo_a_legna_ritta" else rz
        nf = max(6, int(2 * math.pi * rz / rr.uniform(0.55, 0.95)))
        a0 = rr.uniform(0, 6.28)
        for j in range(nf):
            a = a0 + 2 * math.pi * j / nf + rr.normal(0, 0.04)
            SF.append({"x": CX + rz * math.cos(a), "y": CY + rz * math.sin(a), "r": rz, "a": a, "fila": i, "aperto": i == n_file - 1 or rr.random() < 0.25})
    # crepe e franamento (sul lato verso chi guarda o di lato, perché si vedano)
    a_fr = -math.pi / 2 + rr.uniform(-1.0, 1.0); r_fr = RD * rr.uniform(0.35, 0.6)
    FR = {"x": CX + r_fr * math.cos(a_fr), "y": CY + r_fr * math.sin(a_fr), "r": rr.uniform(0.28, 0.45)} if ("crepe_e_franamenti" in segni and COPERTA) else None
    a_rt = a_fr + rr.choice([-1, 1]) * rr.uniform(0.9, 1.6); r_rt = RD * rr.uniform(0.3, 0.65)
    RT = {"x": CX + r_rt * math.cos(a_rt), "y": CY + r_rt * math.sin(a_rt), "r": rr.uniform(0.35, 0.6)} if ("rattoppi_di_terra_fresca" in segni and COPERTA) else None
    # crepe: linee spezzate che partono dal franamento (o dalla cima) e scendono
    CREPE = []
    if "crepe_e_franamenti" in segni and COPERTA:
        g = np.random.default_rng(SEME + 177)
        orig = [(FR["x"], FR["y"])] * 3 + [(CX + g.normal(0, 0.2), CY + g.normal(0, 0.2))] * 2
        for (ox, oy) in orig:
            a = math.atan2(oy - CY, ox - CX) + g.normal(0, 0.6); pts = [(ox, oy)]
            for _ in range(int(g.integers(5, 10))):
                a += g.normal(0, 0.45); L_ = g.uniform(0.08, 0.2); pts.append((pts[-1][0] + L_ * math.cos(a), pts[-1][1] + L_ * math.sin(a)))
            CREPE.append(np.array(pts))
    def dist_crepe(X, Y):
        d = np.full(X.shape, 9.0)
        for pts in CREPE:
            for (ax_, ay_), (bx_, by_) in zip(pts[:-1], pts[1:]):
                vx, vy = bx_ - ax_, by_ - ay_; t = np.clip(((X - ax_) * vx + (Y - ay_) * vy) / (vx * vx + vy * vy + 1e-9), 0, 1)
                d = np.minimum(d, np.hypot(X - ax_ - t * vx, Y - ay_ - t * vy))
        return d

    # ------------------------------------------------------------------ superficie della copertura (heightfield a immagine)
    def copertura_lastra(nome, rmax_vis, quota_max=None, settore=None, du=0.01):
        """Copertura del cumulo stesa dall'alto (r < rmax_vis): forma da prof(), rilievo e colore della copertura,
        sfiatatoi come fori veri, crepe come solchi, franamento come conca, rattoppo come toppa rialzata.
        quota_max: in costruzione la copertura arriva solo fin lì; settore: (a0, a1) lasciato scoperto (scoperchiata)."""
        L = 2 * (RD + 0.3); U, V = griglia(L, L, du); X = U - L / 2 + CX; Y = V - L / 2 + CY
        r = np.hypot(X - CX, Y - CY); th = np.arctan2(Y - CY, X - CX)
        Z = prof(r); dep = np.zeros(U.shape); s0 = SEME + 1000
        n1 = vrum(U.shape, 14, s0); n2 = vrum(U.shape, 40, s0 + 1)
        col = np.broadcast_to(BASE_COP, U.shape + (3,)) * (1 + 0.12 * n1 + 0.06 * n2)[..., None]
        if copertura == "terra_e_zolle":
            # zolle d'erba rovesciate: celle di 25-35 cm (Voronoi), giunti incavati con l'erba che spunta, terra sopra a velo
            g = np.random.default_rng(s0 + 2); pts = np.c_[g.uniform(X.min(), X.max(), 1800), g.uniform(Y.min(), Y.max(), 1800)]
            from scipy.spatial import cKDTree
            dd, ii = cKDTree(pts).query(np.c_[X.ravel(), Y.ravel()], k=2); bordo = (dd[:, 1] - dd[:, 0]).reshape(U.shape)
            cella = ii[:, 0].reshape(U.shape); ton = np.random.default_rng(s0 + 3).uniform(0.9, 1.08, 1800)[cella]
            dep += 0.012 * smooth(0.0, 0.05, bordo) * ton + 0.006 * n2               # zolle bombate, giunti in ombra (non disegnati)
            erbosa = (np.random.default_rng(s0 + 4).random(1800) < 0.3)[cella] * (vrum(U.shape, 2, s0 + 18) > -0.2)         # alcune zolle hanno l'erba di fuori, le altre la terra con le radici
            col = col * ton[..., None]
            col = mix(col, erbosa * smooth(0.0, 0.04, bordo) * (0.3 + 0.2 * vrum(U.shape, 3, s0 + 5)), SC_(TINTE["erba_secca"]) * 0.7)
            col = col * (1 - 0.15 * smooth(0.02, 0.0, bordo))[..., None]
            col = mix(col, 0.2 * smooth(0.4, 1.3, n1), BASE_COP * 1.25)               # terra fine buttata sopra a velo
        elif copertura == "foglie_e_terra":
            dep += 0.008 * n1 + 0.004 * n2
            sotto = smooth(0.6, 1.4, vrum(U.shape, 12, s0 + 6))                  # dove la terra è sottile spuntano le foglie
            fo = (vrum(U.shape, 3, s0 + 7) > 0.9).astype(float) * sotto
            col = mix(col, fo * 0.9, SC_(TINTE["foglie_secche"]) * (0.75 + 0.4 * vrum(U.shape, 2, s0 + 8))[..., None])
        else:                                                                  # paglia (o felci) sotto la terra
            dep += 0.007 * n1
            fili = (np.abs(np.sin(X * 140 + 3 * vrum(U.shape, 20, s0 + 9))) > 0.96).astype(float) * smooth(0.5, 1.5, vrum(U.shape, 10, s0 + 10))
            col = mix(col, fili * 0.85, SC_(TINTE["paglia"]))
        # in cottura la terra si asciuga e si schiarisce in cima, scura e calda attorno ai fori
        if COPERTA:
            col = mix(col, 0.25 * smooth(0.3, 0.95, Z / max(H, 0.1)), SC_(TINTE["terra_secca"]))
        for sf in SF:
            if not COPERTA and momento != "scoperchiata": break
            d_ = np.hypot(X - sf["x"], Y - sf["y"])
            Z = Z - 0.07 * smooth(0.05, 0.0, d_)                                 # foro largo un palmo, profondo
            col = mix(col, smooth(0.045, 0.02, d_), SC_(TINTE["foro"]))         # dentro del foro in ombra
            if sf["aperto"] and COPERTA:                                         # la terra sopra il foro cotta e annerita dal fumo, a lingua verso l'alto
                su = np.clip(((X - sf["x"]) * -math.cos(sf["a"]) + (Y - sf["y"]) * -math.sin(sf["a"])), 0, None)
                ling = smooth(0.16, 0.04, np.hypot(X - sf["x"] + 0.0, Y - sf["y"]) - 0.6 * su) * smooth(0.0, 0.03, d_ - 0.04)
                col = annerisci(col, 0.45 * ling)
        if COPERTA:                                                               # bocca in cima: fumante e scura
            d_ = np.hypot(X - CX, Y - CY); Z = Z - 0.12 * smooth(0.12, 0.0, d_)
            col = mix(col, smooth(0.11, 0.05, d_), SC_(TINTE["foro"])); col = annerisci(col, 0.4 * smooth(0.4, 0.1, d_))
        if CREPE:
            dc = dist_crepe(X, Y)
            Z = Z - 0.03 * smooth(0.012, 0.0, dc) + 0.008 * smooth(0.03, 0.012, dc)  # solco col labbro rialzato
            col = mix(col, smooth(0.01, 0.003, dc), SC_(TINTE["foro"]) * 1.2)       # nel solco l'ombra e la legna scura
            col = mix(col, 0.3 * smooth(0.04, 0.012, dc), SC_(TINTE["terra_secca"])) # crosta asciutta ai lati
        if FR:
            d_ = np.hypot(X - FR["x"], Y - FR["y"])
            Z = Z - 0.16 * smooth(FR["r"], FR["r"] * 0.35, d_)                    # la copertura è calata e rotta
            labbro = smooth(FR["r"] * 0.7, FR["r"], d_) * smooth(FR["r"] * 1.25, FR["r"], d_)
            Z = Z + 0.025 * labbro * (0.6 + 0.4 * vrum(U.shape, 4, s0 + 11))
            buco = smooth(FR["r"] * 0.55, FR["r"] * 0.4, d_)
            col = mix(col, buco, SC_(TINTE["carbone"]) * 1.3)
        if RT:
            d_ = np.hypot(X - RT["x"], Y - RT["y"]) * (1 + 0.25 * vrum(U.shape, 8, s0 + 12))
            m_ = smooth(RT["r"], RT["r"] * 0.85, d_)
            Z = Z + 0.03 * m_; dep += 0.008 * m_ * vrum(U.shape, 9, s0 + 13)
            col = mix(col, m_ * 0.9, SC_(TINTE["terra_fresca"]) * (0.9 + 0.2 * vrum(U.shape, 6, s0 + 14))[..., None])
        mk = r < rmax_vis
        if quota_max is not None: mk &= Z < quota_max + 0.04 * vrum(U.shape, 8, s0 + 15)
        if settore is not None:
            a0, a1 = settore; dth = np.angle(np.exp(1j * (th - (a0 + a1) / 2)))
            mk &= np.abs(dth) > (a1 - a0) / 2 + 0.05 * vrum(U.shape, 10, s0 + 16)
        posa = lambda U_, V_, d_: np.stack([U_ - L / 2 + CX, V_ - L / 2 + CY, Z + d_], -1)
        return lastra(nome, U, V, dep, col, posa, 0.16, maschera=mk, ruvido=0.93), X, Y, Z

    # ------------------------------------------------------------------ CUMULO secondo il momento
    pezzi_legna = []
    def ciocco_bm(a, b, rad, seme, lati=8):
        """Ciocco diritto con un filo di curva e le due teste chiuse da anelli concentrici (la testa tagliata ha vertici
        dentro, così il colore del legno e degli anelli non sfuma dalla scorza al centro)."""
        g = np.random.default_rng(seme); ax_ = (b - a) / (np.linalg.norm(b - a) + 1e-9)
        u_ = np.cross(ax_, [0, 0, 1.0]) if abs(ax_[2]) < 0.9 else np.cross(ax_, [1.0, 0, 0]); u_ /= np.linalg.norm(u_); v_ = np.cross(ax_, u_)
        bm = bmesh.new(); ang = np.linspace(0, 2 * math.pi, lati, endpoint=False); fr = 1 + 0.08 * np.sin(ang * 3 + g.uniform(0, 6))
        def anello(c, rs): return [bm.verts.new(tuple(c + rs * fr[i] * (math.cos(t) * u_ + math.sin(t) * v_))) for i, t in enumerate(ang)]
        curva = g.normal(0, rad * 0.25) * u_
        corpo = [anello(a, rad), anello((a + b) / 2 + curva, rad * 0.98), anello(b, rad * 0.95)]
        for A, B in zip(corpo[:-1], corpo[1:]):
            for i in range(lati): bm.faces.new((A[i], A[(i + 1) % lati], B[(i + 1) % lati], B[i]))
        for c, est, verso in ((a, corpo[0], -1), (b, corpo[-1], 1)):
            k_ = 1.0 if verso < 0 else 0.95
            anelli = [est] + [anello(c + ax_ * verso * 0.002, rad * k_ * f) for f in (0.88, 0.55, 0.22)]
            for A, B in zip(anelli[:-1], anelli[1:]):
                for i in range(lati):
                    q = (A[i], A[(i + 1) % lati], B[(i + 1) % lati], B[i]); bm.faces.new(q if verso > 0 else q[::-1])
            cen = bm.verts.new(tuple(c + ax_ * verso * 0.003)); B = anelli[-1]
            for i in range(lati): bm.faces.new((B[i], B[(i + 1) % lati], cen) if verso > 0 else (cen, B[(i + 1) % lati], B[i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm
    def carbone_pezzo(nome, a, b, rad, seme):
        """Pezzo di carbone di legna: tiene la forma del ciocco, ha le crepe a scacchi tipiche (fessure trasversali ogni
        2-3 cm e longitudinali), tono grigio nerastro diverso per pezzo con un velo argenteo dove la luce batte."""
        a, b = np.asarray(a, float), np.asarray(b, float); ax_ = (b - a) / (np.linalg.norm(b - a) + 1e-9)
        g = np.random.default_rng(seme); tono = g.uniform(0.75, 1.35); passo = g.uniform(0.018, 0.03); fase = g.uniform(0, 6)
        def colore(P, N, k):
            t = (P - a) @ ax_; q = P - a - t[:, None] * ax_[None]
            ang = np.arctan2(q @ np.cross(ax_, [0.3, 0.2, 0.93]), q @ np.cross(ax_, np.cross(ax_, [0.3, 0.2, 0.93])))
            crepa = (np.abs(np.sin(t * math.pi / passo + fase)) < 0.12) | (np.abs(np.sin(ang * 3 + fase)) < 0.07)
            c = np.repeat((SC_(TINTE["carbone"]) * tono)[None], len(P), 0) * np.where(crepa, 0.35, 1.0)[:, None]
            return mix(c, 0.12 * np.clip(N[:, 2], 0, 1) * (~crepa), SC_(TINTE["cenere"]) * 0.35)
        return solido(LG, nome, ciocco_bm(a, b, rad, seme, lati=7), 0, colore, m_carbone)
    def ciocco(nome, a, b, rad, seme, carbon=0.0, lista=None):
        """Ciocco da a a b: scorza a solchi; teste tagliate chiare con gli anelli e il cuore più scuro (o carbonizzato)."""
        a, b = np.asarray(a, float), np.asarray(b, float); L_ = float(np.linalg.norm(b - a)); ax_ = (b - a) / (L_ + 1e-9)
        bm = ciocco_bm(a, b, rad, seme)
        def colore(P, N, k, a=a, ax_=ax_, L_=L_, rad=rad, seme=seme):
            t = (P - a) @ ax_; rd = np.linalg.norm(P - a - t[:, None] * ax_[None], axis=1) / rad
            c = np.repeat(SCORZA[None], len(P), 0) * (0.8 + 0.2 * (LG.rumore(P * [1, 1, 0.2], 90, 14, seme) > 0))[:, None] * (1 + 0.12 * LG.rumore(P, 6, 10, seme + 1))[:, None]
            testa = ((t < 0.004) | (t > L_ - 0.004)) & (rd < 0.9)
            legno = TAGLIO * (0.82 + 0.18 * np.sin(rd * 9 + seme))[:, None] * np.where(rd < 0.3, 0.8, 1.0)[:, None]
            c = np.where(testa[:, None], legno, c)
            if carbon: c = mix(c, carbon, SC_(TINTE["carbone"]) * (1 + 0.8 * (np.sin(P[:, 0] * 300) * np.sin(P[:, 1] * 300) > 0.6))[:, None])
            return c
        o = solido(LG, nome, bm, 0, colore, m_scorza)
        (lista if lista is not None else pezzi_legna).append(o); return o

    if momento in ("in_costruzione",) and tipo != "fossa_da_carbone":
        # nucleo d'ombra fra un pezzo e l'altro, poi la legna di fuori
        L = 2 * (RD + 0.1); U, V = griglia(L, L, 0.02); X = U - L / 2 + CX; Y = V - L / 2 + CY; rr_ = np.hypot(X - CX, Y - CY)
        Zc = np.maximum(prof(rr_) - 0.12, -0.02)
        lastra("nucleo", U, V, np.zeros(U.shape), np.broadcast_to(SC_(TINTE["ombra_legna"]), U.shape + (3,)).copy(),
               lambda U_, V_, d_: np.stack([U_ - L / 2 + CX, V_ - L / 2 + CY, Zc], -1), 0.1, maschera=rr_ < RD - 0.05, ruvido=0.9, norm=False)
        g = np.random.default_rng(SEME + 200)
        if tipo == "cumulo_a_legna_ritta":
            # pezzi da un metro, ritti e appoggiati verso il centro, a giri lungo il fianco
            s_meri = np.linspace(0, 1, 400); rm = RD * (1 - s_meri); zm = prof(rm)
            lung = np.r_[0, np.cumsum(np.hypot(np.diff(rm), np.diff(zm)))]
            s = 0.0
            while s < lung[-1] - 0.35:
                Lp = g.uniform(0.85, 1.05); s1 = min(s + Lp, lung[-1] - 0.15)
                r0, z0 = np.interp(s, lung, rm), np.interp(s, lung, zm); r1, z1 = np.interp(s1, lung, rm), np.interp(s1, lung, zm)
                rad = g.uniform(0.035, 0.065); n = max(6, int(2 * math.pi * r0 / (2 * rad + 0.012)))
                a0 = g.uniform(0, 6.28)
                for j in range(n):
                    a = a0 + 2 * math.pi * j / n + g.normal(0, 0.01); rj = g.uniform(0.85, 1.15) * rad
                    off = -0.06 + rj
                    ciocco(f"legna_{s:.2f}_{j}", (CX + (r0 + off * 0.3) * math.cos(a), CY + (r0 + off * 0.3) * math.sin(a), max(z0 - 0.05, 0.0) + rj * 0.2),
                           (CX + (r1 + off) * math.cos(a), CY + (r1 + off) * math.sin(a), z1 - 0.05 + off), rj, SEME + 201 + j + int(s * 100))
                s = s1 - 0.05
        else:
            # legna coricata a raggiera, a strati: si vedono le teste tagliate
            zc = 0.0
            while zc < H - 0.12:
                rad = g.uniform(0.04, 0.06); r_out = float(np.interp(zc + rad, prof(np.linspace(RD, 0, 300)), np.linspace(RD, 0, 300)))
                n = max(5, int(2 * math.pi * r_out / (2 * rad + 0.01))); a0 = g.uniform(0, 6.28)
                for j in range(n):
                    a = a0 + 2 * math.pi * j / n; rj = rad * g.uniform(0.85, 1.15); ro = r_out - 0.06 + g.normal(0, 0.03)
                    ciocco(f"legna_{zc:.2f}_{j}", (CX + ro * math.cos(a), CY + ro * math.sin(a), zc + rj),
                           (CX + (ro - 0.9) * math.cos(a), CY + (ro - 0.9) * math.sin(a), zc + rj + 0.03), rj, SEME + 230 + j + int(zc * 100))
                zc += 2 * rad
        # camino: castello quadro di pali incrociati che esce dalla cima
        hz = qc(0.0)
        for k in range(int((hz + 0.35) / 0.1)):
            z = k * 0.1 + 0.03; s_ = 0.16
            for t in (-1, 1):
                if k % 2 == 0: ciocco(f"camino_{k}_{t}", (CX - s_ - 0.06, CY + t * s_, z), (CX + s_ + 0.06, CY + t * s_, z), 0.03, SEME + 260 + k)
                else: ciocco(f"camino_{k}_{t}", (CX + t * s_, CY - s_ - 0.06, z), (CX + t * s_, CY + s_ + 0.06, z), 0.03, SEME + 260 + k)
        # copertura a metà: dal piede fino a una quota (foglie e terra si stendono dal basso)
        copertura_lastra("copertura", RD + 0.25, quota_max=H * rr.uniform(0.25, 0.45))
    elif COPERTA or momento == "scoperchiata":
        settore = None
        if momento == "scoperchiata":
            a_c = -math.pi / 2 + rr.uniform(-0.8, 0.8); amp = rr.uniform(1.6, 2.6); settore = (a_c - amp / 2, a_c + amp / 2)
        _, XC, YC, ZC = copertura_lastra("copertura", RD + 0.25, settore=settore)
        if FR:                                                                    # nel buco: legna carbonizzata a vista, spezzata
            g = np.random.default_rng(SEME + 270)
            z_b = qc(math.hypot(FR["x"] - CX, FR["y"] - CY)) - 0.16
            for k in range(int(g.integers(5, 9))):
                a = g.uniform(0, 6.28); c0 = np.array([FR["x"], FR["y"], z_b]) + [g.normal(0, FR["r"] * 0.25), g.normal(0, FR["r"] * 0.25), -0.02]
                d_ = np.array([math.cos(a), math.sin(a), g.uniform(-0.3, 0.5)]) * g.uniform(0.15, 0.3)
                ciocco(f"legna_nel_buco_{k}", c0 - d_, c0 + d_, g.uniform(0.03, 0.05), SEME + 271 + k, carbon=1.0)
        if momento == "scoperchiata":
            # carbone: il settore aperto mostra la massa di ciocchi diventati carbone (forma del legno, crepe a scaglie,
            # riflesso argenteo), cenere grigia; davanti il carbone tirato fuori a rastrello e steso
            L = 2 * (RD + 0.3); U, V = griglia(L, L, 0.008); X = U - L / 2 + CX; Y = V - L / 2 + CY
            r = np.hypot(X - CX, Y - CY); th = np.arctan2(Y - CY, X - CX)
            Zk = prof(r) - 0.05
            pez = vrum(U.shape, 6, SEME + 280); cre = np.abs(np.sin(X * 90 + 4 * vrum(U.shape, 9, SEME + 281))) * np.abs(np.sin(Y * 70 + 4 * vrum(U.shape, 9, SEME + 282)))
            dep = 0.02 * pez + 0.004 * (cre > 0.85)
            col = np.broadcast_to(SC_(TINTE["carbone"]), U.shape + (3,)) * (0.8 + 0.5 * smooth(0.3, 1.0, pez) + 0.9 * (cre > 0.9))[..., None]
            col = mix(col, 0.35 * smooth(0.8, 1.6, vrum(U.shape, 12, SEME + 283)), SC_(TINTE["cenere"]))
            a0, a1 = settore; dth = np.angle(np.exp(1j * (th - (a0 + a1) / 2)))
            lastra("carbone_scoperto", U, V, dep, col, lambda U_, V_, d_: np.stack([U_ - L / 2 + CX, V_ - L / 2 + CY, Zk + d_], -1), 0.18,
                   maschera=(np.abs(dth) < (a1 - a0) / 2 + 0.08) & (r < RD + 0.1), ruvido=0.7)
            g = np.random.default_rng(SEME + 290); pz = []
            for k in range(int(g.integers(260, 360))):
                a = (a0 + a1) / 2 + g.normal(0, (a1 - a0) / 3); rk = RD * g.uniform(0.75, 1.35); x_, y_ = CX + rk * math.cos(a), CY + rk * math.sin(a)
                z_ = max(qc(rk) - 0.03, 0.0) + 0.02
                L_ = g.uniform(0.05, 0.22); rad = g.uniform(0.015, 0.04); b = g.uniform(0, 6.28)
                d_ = np.array([math.cos(b), math.sin(b), g.normal(0, 0.15)]) * L_ / 2
                pz.append(carbone_pezzo(f"carbone_{k}", np.array([x_, y_, z_]) - d_, np.array([x_, y_, z_]) + d_, rad, SEME + 2900 + k))
            unisci_maglie(pz, "carbone_steso")
    elif momento == "aia_vuota":
        pass

    if tipo == "fossa_da_carbone":
        # la fossa: orlo di terra rovesciata attorno al cumulo basso
        g = np.random.default_rng(SEME + 300); zl = []
        for k in range(int(g.integers(26, 40))):
            a = 2 * math.pi * k / 34 + g.normal(0, 0.05); rk = RD + g.uniform(0.15, 0.45)
            zl.append(solido(LG, f"zolla_orlo_{k}", sasso(g.uniform(0.1, 0.18), SEME + 301 + k, (1.3, 1.0, 0.55)), 0,
                             lambda P, N, kk: np.repeat(BASE_COP[None], len(P), 0) * (0.8 + 0.3 * LG.rumore(P, 30, 12, 3))[:, None], m_terra,
                             posa=posa_rt(a, (CX + rk * math.cos(a), CY + rk * math.sin(a), 0.03))))
        unisci_maglie(zl, "orlo_della_fossa")

    # ------------------------------------------------------------------ AIA e terreno (un campo di quote unico)
    Lx, Y0T, Y1T = 13.0, -7.2, 5.4
    U, V = griglia(Lx, Y1T - Y0T, 0.02); X = U - Lx / 2; Y = V + Y0T
    ra = np.hypot(X - CX, Y - CY); s0 = SEME + 400
    Zt = 0.03 * vrum(U.shape, 40, s0) + 0.015 * vrum(U.shape, 12, s0 + 1)
    fuori = smooth(RA - 0.2, RA + 0.6, ra * (1 + 0.06 * vrum(U.shape, 30, s0 + 2)))
    Zt = Zt + fuori * (0.025 * vrum(U.shape, 50, s0 + 3) + 0.02)
    Y_MUR = CY - RA - 0.1
    if aia == "terrazzata_col_muretto":
        Hm = rr.uniform(0.7, 1.1); Zt = np.where(Y < Y_MUR, -Hm + (Y - Y_MUR) * 0.12 + 0.05 * vrum(U.shape, 30, s0 + 4), Zt)
    elif aia == "scavata_nel_pendio":
        Yb = CY + RA + 0.2; Zt = Zt + np.clip(Y - Yb, 0, None) * 0.85 * (1 + 0.1 * vrum(U.shape, 25, s0 + 5)) * smooth(Yb - 0.1, Yb + 0.4, Y)
    dep = 0.004 * vrum(U.shape, 3, s0 + 6)
    col = np.broadcast_to(TERRA_B, U.shape + (3,)) * (1 + 0.15 * vrum(U.shape, 20, s0 + 7))[..., None]
    lett = (vrum(U.shape, 2, s0 + 8) > 1.0).astype(float) * fuori                # lettiera di foglie fuori dall'aia
    col = mix(col, lett * 0.8, SC_(TINTE["foglie_secche"]) * (0.75 + 0.4 * vrum(U.shape, 2, s0 + 9))[..., None])
    col = mix(col, 0.3 * fuori * smooth(0.4, 1.4, vrum(U.shape, 15, s0 + 10)), SC_(TINTE["muschio"]))
    if "aia_nera_di_polvere" in segni:
        nera = (1 - fuori) * (0.85 + 0.15 * vrum(U.shape, 10, s0 + 11))
        col = mix(col, nera, TERRA_N * (0.9 + 0.2 * vrum(U.shape, 4, s0 + 12))[..., None])
        bri = (vrum(U.shape, 2, s0 + 13) > 1.6).astype(float) * (1 - fuori)        # briciole di carbone, puntini netti e radi
        col = mix(col, bri * 0.8, SC_(TINTE["carbone"]))
    if aia == "scavata_nel_pendio":
        sc_ = smooth(CY + RA + 0.15, CY + RA + 0.4, Y) * smooth(CY + RA + 2.2, CY + RA + 1.6, Y)
        col = mix(col, sc_ * 0.8, SC_(TINTE["terra_viva"]) * (0.9 + 0.2 * vrum(U.shape, 8, s0 + 14))[..., None])
    lastra("terreno", U, V, dep, col, lambda U_, V_, d_: np.stack([U_ - Lx / 2, V_ + Y0T, Zt + d_], -1), 0.12, ruvido=0.94)
    def quota(x, y):
        i = int(np.clip((x + Lx / 2) / 0.02, 0, U.shape[0] - 1)); j = int(np.clip((y - Y0T) / 0.02, 0, U.shape[1] - 1)); return float(Zt[i, j])
    if aia == "terrazzata_col_muretto":
        # muretto a secco a valle dell'aia (corda davanti), pietre grandi senza malta
        Lm = Lx
        def a_secco(U_, V_, d_, c_):
            # muro senza malta: dove c'è il giunto resta il vuoto in ombra fra pietra e pietra
            lo, hi = np.percentile(d_, 18), np.percentile(d_, 60)
            return d_, c_ * (0.22 + 0.78 * smooth(lo, hi, d_))[..., None]
        MU.faccia_piana("muretto_a_secco", "pietra_locale", (-Lm / 2, Y_MUR - 0.004, -Hm - 0.25), (1, 0, 0), (0, 0, 1), (0, -1, 0), Lm, Hm + 0.3, SEME + 410, extra=a_secco)

    # ------------------------------------------------------------------ fumo (veli a mezza trasparenza)
    def mat_fumo(nome, tinta, alfa):
        m = bpy.data.materials.new(nome); m.use_nodes = True; p = m.node_tree.nodes["Principled BSDF"]
        p.inputs["Base Color"].default_value = (*tinta, 1); p.inputs["Alpha"].default_value = alfa; p.inputs["Roughness"].default_value = 1.0
        p.inputs["Emission Color"].default_value = (*tinta, 1); p.inputs["Emission Strength"].default_value = 0.35   # il fumo non fa ombre nere su se stesso
        try: m.surface_render_method = "BLENDED"
        except Exception: m.blend_method = "BLEND"
        return m
    if "fumo" in segni and COPERTA:
        denso = momento == "appena_accesa"
        tf = tuple(SC_(TINTE["fumo_bianco"] if denso else TINTE["fumo_azzurro"]))
        mf = mat_fumo("fumo", tf, 0.14 if denso else 0.09); g = np.random.default_rng(SEME + 500); sb = []
        def pennacchio(p0, n, r0, r1, alto):
            # sbuffi fitti e sovrapposti, deformati, a velo leggero: il fumo si allarga e piega col vento
            n = max(n, int(alto / max(r0, 0.04) * 0.9))
            for i in range(n):
                t = i / max(n - 1, 1); rad = r0 + (r1 - r0) * t ** 0.8
                q = np.asarray(p0, float) + [0, 0, alto * t] + VW * alto * 0.6 * t ** 1.5 + g.normal(0, rad * 0.35, 3)
                bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=rad)
                fa = g.uniform(0, 6, 3)
                for v in bm.verts:
                    c = np.array(v.co); v.co = tuple(c * (1 + 0.28 * math.sin(c[0] / rad * 2.3 + fa[0]) * math.sin(c[1] / rad * 2.1 + fa[1]) + 0.18 * math.sin(c[2] / rad * 2.7 + fa[2])))
                me = bpy.data.meshes.new(f"sbuffo_{len(sb)}"); bm.to_mesh(me); bm.free()
                o = bpy.data.objects.new(me.name, me); bpy.context.scene.collection.objects.link(o)
                o.location = q; o.scale = (1.0, 1.0, g.uniform(0.7, 0.95)); o.data.materials.append(mf); o.data.shade_smooth(); sb.append(o)
        pennacchio((CX, CY, H - 0.05), 14, 0.14, 0.7 if denso else 0.45, 2.8 if denso else 2.0)
        for sf in SF:
            if sf["aperto"] and g.random() < (0.8 if not denso else 0.3):
                z_ = qc(sf["r"])
                pennacchio((sf["x"], sf["y"], z_ + 0.02), 8, 0.05, 0.2, 0.75)
        bpy.ops.object.select_all(action="DESELECT")
        for o in sb: o.select_set(True)
        bpy.context.view_layer.objects.active = sb[0]; bpy.ops.object.transform_apply(location=True, rotation=False, scale=True); bpy.ops.object.join(); sb[0].name = "fumo"
        sb[0].visible_shadow = False
    # brace nella bocca in cima (accesa) come luce
    if COPERTA:
        bpy.ops.object.light_add(type="POINT", location=(CX, CY, H - 0.15)); lu = bpy.context.object; lu.name = "brace_in_cima"; lu.data.energy = 60; lu.data.color = (1.0, 0.45, 0.15)

    # ================================================================== ATTORNO
    POSTI = [(CX, CY, RD + 0.5)]
    def libero(x, y, r):
        if abs(x) > Lx / 2 - 0.3 - r or y < Y0T + 0.5 + r or y > Y1T - 0.4 - r: return False
        if aia == "terrazzata_col_muretto" and y - r < Y_MUR + 0.15: return False
        if aia == "scavata_nel_pendio" and y + r > CY + RA + 0.1: return False
        return all(math.hypot(x - px, y - py) > r + pr for (px, py, pr) in POSTI)
    def posto_libero(r, rmin=None, rmax=None, davanti=False, dietro=False):
        rmin = RD + 0.5 + r if rmin is None else rmin; rmax = RA + 2.5 if rmax is None else rmax
        for _ in range(600):
            a = rr.uniform(0, 2 * math.pi) if not davanti else -math.pi / 2 + rr.uniform(-1.3, 1.3)
            if dietro: a = rr.uniform(0.15, math.pi - 0.15)                    # oggetti alti (capanna): dietro o di fianco, mai fra chi guarda e il cumulo
            d = rr.uniform(rmin, rmax); x, y = CX + d * math.cos(a), CY + d * math.sin(a)
            if libero(x, y, r): POSTI.append((x, y, r)); return x, y
        return None
    def faccia_al_centro(x, y): return math.atan2(CY - y, CX - x)

    if "scala_a_pioli" in attorno and (COPERTA or momento == "in_costruzione") and tipo != "fossa_da_carbone":
        # scala appoggiata al fianco, dal lato di chi guarda di sbieco, fino a mezzo metro dalla cima
        a = -math.pi / 2 + rr.choice([-1, 1]) * rr.uniform(0.5, 1.1); rb = RD + 0.55; rt = RD * 0.28
        pb = np.array([CX + rb * math.cos(a), CY + rb * math.sin(a), 0.0]); pt = np.array([CX + rt * math.cos(a), CY + rt * math.sin(a), qc(rt) + 0.08])
        lat = np.array([-math.sin(a), math.cos(a), 0.0]) * 0.21
        for s_ in (-1, 1):
            bm, ps = trave_fra(pb + s_ * lat, pt + s_ * lat, 0.055, 0.045); W(f"scala_staggio_{s_}", bm, 0, posa=ps)
        Ls = float(np.linalg.norm(pt - pb))
        for i, t in enumerate(np.arange(0.25, Ls - 0.1, 0.3) / Ls):
            c_ = pb + (pt - pb) * t
            W(f"scala_piolo_{i}", LG.tornio([(0, 0.016), (0.48, 0.016)], 8), 2, posa=lambda P, c_=c_, a=a: ruota(ruota(P - [0, 0, 0.24], "x", math.pi / 2), "z", a) + c_, voxel=0.003)
        POSTI.append((pb[0], pb[1], 0.5))
    if "capanna_del_carbonaio" in attorno:
        p = posto_libero(1.5, rmin=RA - 0.3, rmax=RA + 2.0, dietro=True) or posto_libero(1.5, rmin=RA - 0.3, rmax=RA + 2.5, dietro=True)
        if p:
            # capanna conica di pali (Diderot): pali che si incrociano in cima e sporgono, coperta di zolle in basso e di
            # frasche in alto, porta bassa verso l'aia con l'architrave
            Rc, Hc = rr.uniform(1.1, 1.4), rr.uniform(2.2, 2.7); az = faccia_al_centro(*p); z0 = quota(*p)
            npali = 14; g = np.random.default_rng(SEME + 600)
            for k in range(npali):
                a = az + 2 * math.pi * k / npali + math.pi / npali
                b_ = np.array([p[0] + Rc * math.cos(a), p[1] + Rc * math.sin(a), z0 - 0.05]); t_ = np.array([p[0], p[1], z0 + Hc])
                t2 = t_ + (t_ - b_) / np.linalg.norm(t_ - b_) * g.uniform(0.25, 0.45)
                ciocco(f"capanna_palo_{k}", b_, t2, g.uniform(0.035, 0.05), SEME + 601 + k)
            # manto: superficie conica a immagine (zolle sotto, frasche sopra), col vano della porta
            Ul, Vl = griglia(2 * math.pi * Rc, math.hypot(Rc, Hc) * 0.93, 0.012)
            ang = Ul / Rc + az; sl = Vl / math.hypot(Rc, Hc); rad = Rc * (1 - sl) + 0.04; zc = z0 + Hc * sl
            dth = np.angle(np.exp(1j * (ang - az)))
            porta = (np.abs(dth) * rad < 0.33 * (1 - zc / (z0 + 1.25))) & (zc < z0 + 1.25)
            n1 = vrum(Ul.shape, 10, SEME + 610); zz = zc - z0
            dep = 0.02 * vrum(Ul.shape, 5, SEME + 611)
            col = np.broadcast_to(SC_(TINTE["terra_di_copertura"]), Ul.shape + (3,)) * (1 + 0.15 * n1)[..., None]
            from scipy.spatial import cKDTree
            pts = np.c_[g.uniform(0, Ul.max(), 300), g.uniform(0, Vl.max(), 300)]
            dd, ii = cKDTree(pts).query(np.c_[Ul.ravel(), Vl.ravel()], k=2); bordo = (dd[:, 1] - dd[:, 0]).reshape(Ul.shape)
            zolle = smooth(1.3, 1.0, zz) if True else 0
            erb = (g.random(300) < 0.35)[ii[:, 0]].reshape(Ul.shape); tono = (0.82 + 0.3 * g.random(300))[ii[:, 0]].reshape(Ul.shape)
            col = col * np.where(zolle > 0.5, tono, 1.0)[..., None]
            col = mix(col, erb * zolle * 0.55 * smooth(-0.3, 0.6, vrum(Ul.shape, 2, SEME + 615)), SC_(TINTE["erba_secca"]) * 0.7)
            col = annerisci(col, 0.55 * smooth(0.025, 0.0, bordo) * zolle)          # giunti fra le zolle in ombra
            dep += 0.015 * smooth(0.0, 0.04, bordo) * zolle
            fra = smooth(1.0, 1.3, zz)                                                  # frasche: rametti e foglie secche fitti
            ram = (np.abs(np.sin(Ul * 60 + Vl * 25 + 3 * vrum(Ul.shape, 6, SEME + 612))) > 0.8).astype(float)
            col = mix(col, fra, SC_(TINTE["foglie_secche"]) * (0.65 + 0.35 * vrum(Ul.shape, 2, SEME + 613))[..., None])
            col = mix(col, fra * ram * 0.7, SCORZA * 0.8); dep += fra * (0.02 * ram + 0.01 * vrum(Ul.shape, 2, SEME + 614))
            col = annerisci(col, 0.25 * smooth(Hc * 0.6, Hc, zz))                       # fumo del fuocherello dentro
            dep = dep * 1.0
            posa = lambda U_, V_, d_, p=p, z0=z0, Rc=Rc, Hc=Hc, az=az: np.stack([p[0] + (Rc * (1 - V_ / math.hypot(Rc, Hc)) + 0.04 + d_) * np.cos(U_ / Rc + az),
                                                                                     p[1] + (Rc * (1 - V_ / math.hypot(Rc, Hc)) + 0.04 + d_) * np.sin(U_ / Rc + az),
                                                                                     z0 + Hc * V_ / math.hypot(Rc, Hc) + 0.3 * d_], -1)
            lastra("capanna_manto", Ul, Vl, dep, col, posa, 0.2, maschera=~porta, ruvido=0.92)
            # interno in ombra e architrave della porta
            bm = giro_bm([(Rc * 0.92 * (1 - t), Hc * 0.9 * t) for t in np.linspace(0, 1, 12)], 40)
            solido(LG, "capanna_dentro", bm, 0, lambda P, N, k: np.repeat(SC_(TINTE["ombra_legna"])[None], len(P), 0), m_terra, posa=posa_rt(0, (p[0], p[1], z0)))
            pd = np.array([p[0] + (Rc * (1 - 1.25 / Hc) + 0.06) * math.cos(az), p[1] + (Rc * (1 - 1.25 / Hc) + 0.06) * math.sin(az), z0 + 1.25])
            lt = np.array([-math.sin(az), math.cos(az), 0.0]) * 0.42
            ciocco("capanna_architrave", pd - lt, pd + lt, 0.05, SEME + 620)
            pc = np.array([p[0] + (Rc + 0.08) * math.cos(az), p[1] + (Rc + 0.08) * math.sin(az), z0])
            for s_ in (-1, 1): ciocco(f"capanna_stipite_{s_}", pc + s_ * lt * 0.8, pd + s_ * lt * 0.75 + [0, 0, -0.02], 0.045, SEME + 621 + s_)
    if "cataste_di_legna" in attorno:
        for nc in range(int(rr.integers(1, 3))):
            p = posto_libero(1.3, rmin=RD + 1.3)
            if not p: continue
            # catasta di ciocchi da un metro fra due coppie di paletti, teste tagliate verso chi guarda
            az = faccia_al_centro(*p) + math.pi / 2 + rr.normal(0, 0.2); z0 = quota(*p); g = np.random.default_rng(SEME + 650 + nc)
            Lc = g.uniform(1.6, 2.4); Hc = g.uniform(0.7, 1.15); ux = np.array([math.cos(az), math.sin(az), 0]); uy = np.array([-math.sin(az), math.cos(az), 0])
            base = np.array([p[0], p[1], z0]); legna = []
            z = 0.0
            while z < Hc:
                rad = g.uniform(0.04, 0.075); xx = -Lc / 2 + rad
                while xx < Lc / 2 - rad:
                    rj = rad * g.uniform(0.8, 1.2); dl = g.normal(0, 0.03)
                    c_ = base + ux * xx + [0, 0, z + rj]
                    ciocco(f"catasta_{nc}_{z:.2f}_{xx:.2f}", c_ - uy * (0.5 + dl), c_ + uy * (0.5 - dl), rj, SEME + 660 + int(xx * 100) + int(z * 1000), lista=legna)
                    xx += 2 * rad + 0.004
                z += 2 * rad * 0.88
            unisci_maglie(legna, f"catasta_{nc}")
            for s_ in (-1, 1):
                for t in (-1, 1):
                    q = base + ux * s_ * (Lc / 2 + 0.05) + uy * t * 0.3
                    ciocco(f"catasta_{nc}_paletto_{s_}_{t}", q - [0, 0, 0.1], q + [0, 0, Hc + 0.15], 0.035, SEME + 690 + s_ + 2 * t)
    if "paraventi_di_frasche" in attorno:
        # graticci sul lato da cui viene il vento: paletti, verghe intrecciate, frasche infilate
        av = math.atan2(-VW[1], -VW[0])
        for k in range(int(rr.integers(1, 3))):
            a = av + (k - 0.5) * 0.45; d = RD + rr.uniform(0.9, 1.3); p = (CX + d * math.cos(a), CY + d * math.sin(a))
            if not libero(p[0], p[1], 0.4): continue
            POSTI.append((p[0], p[1], 1.0)); z0 = quota(*p)
            ux = np.array([-math.sin(a), math.cos(a), 0]); base = np.array([p[0], p[1], z0]); Lp, Hp = 1.8, 1.6; g = np.random.default_rng(SEME + 700 + k)
            for i, t in enumerate(np.linspace(-Lp / 2, Lp / 2, 6)):
                ciocco(f"paravento_{k}_paletto_{i}", base + ux * t - [0, 0, 0.1], base + ux * t + [0, 0, Hp + g.uniform(0, 0.15)], 0.028, SEME + 701 + i)
            ver = []
            for j, zz in enumerate(np.arange(0.12, Hp, 0.07)):
                pts = [base + ux * t + np.array([math.cos(a), math.sin(a), 0]) * 0.03 * math.sin(i_ * math.pi + j * math.pi) + [0, 0, zz] for i_, t in enumerate(np.linspace(-Lp / 2 - 0.1, Lp / 2 + 0.1, 15))]
                ver.append(solido(LG, f"paravento_{k}_verga_{j}", tubo(pts, 0.011, 6), 0, col_scorza(SCORZA * 1.1, SEME + 710 + j), m_scorza))
            unisci_maglie(ver, f"paravento_{k}_verghe")
            fr = []
            for j in range(int(g.integers(60, 90))):
                q = base + ux * g.uniform(-Lp / 2, Lp / 2) + [0, 0, g.uniform(0.2, Hp + 0.25)]
                d_ = np.array([g.normal(0, 0.3), g.normal(0, 0.3), 1.0]); d_ /= np.linalg.norm(d_)
                fr.append(solido(LG, f"frasca_{k}_{j}", tubo([q - d_ * 0.25, q, q + d_ * 0.3 + ux * g.normal(0, 0.08)], 0.006, 5), 0,
                                 lambda P, N, kk: np.repeat(SC_(TINTE["foglie_secche"])[None], len(P), 0) * (0.7 + 0.3 * LG.rumore(P, 50, 12, 9))[:, None], m_fibra))
                for f_ in range(4):                                                    # foglie secche ancora attaccate
                    c_ = q + d_ * g.uniform(-0.2, 0.3); fo = bmesh.new(); s_ = g.uniform(0.03, 0.05)
                    vs = [fo.verts.new(c_ + v) for v in (np.array([0, 0, 0]), np.array([s_, s_ * 0.4, 0.01]), np.array([s_ * 2, 0, 0]), np.array([s_, -s_ * 0.4, -0.01]))]
                    fo.faces.new(vs); M = ruota(np.array([[0, 0, 0.0]]), "z", 0)
                    fr.append(solido(LG, f"foglia_{k}_{j}_{f_}", fo, 0, lambda P, N, kk: np.repeat((SC_(TINTE["foglie_secche"]) * g.uniform(0.7, 1.2))[None], len(P), 0), m_fibra,
                                     posa=lambda P, c_=c_, b=g.uniform(0, 6), e=g.uniform(-0.8, 0.8): ruota(ruota(P - c_, "x", e), "z", b) + c_))
            unisci_maglie(fr, f"paravento_{k}_frasche")
    if "mucchio_di_carbone" in attorno or momento in ("scoperchiata", "aia_vuota"):
        p = posto_libero(0.8, davanti=True) or posto_libero(0.8)
        if p and ("mucchio_di_carbone" in attorno):
            g = np.random.default_rng(SEME + 750); z0 = quota(*p); pz = []
            Rm, Hm_ = g.uniform(0.5, 0.75), g.uniform(0.35, 0.55)
            bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1.0)
            solido(LG, "mucchio_carbone_cuore", bm, 0, lambda P, N, k: np.repeat((SC_(TINTE["carbone"]) * 1.25 + SC_(TINTE["cenere"]) * 0.06)[None], len(P), 0) * (0.85 + 0.3 * LG.rumore(P, 90, 14, 3))[:, None], m_terra,
                   posa=posa_rt(0, (p[0], p[1], z0)), locale=lambda P, N: P * [Rm, Rm, Hm_] + N * (0.02 * LG.rumore(P, 12, 12, 4))[:, None])
            for k in range(int(g.integers(320, 420))):
                u, v_ = g.uniform(-1, 1), g.uniform(-1, 1)
                if u * u + v_ * v_ > 1.2: continue
                z = Hm_ * math.sqrt(max(0.0, 1 - u * u - v_ * v_)); L_ = g.uniform(0.05, 0.18); rad = g.uniform(0.014, 0.035); b = g.uniform(0, 6.28)
                c_ = np.array([p[0] + Rm * u, p[1] + Rm * v_, z0 + z + 0.01]); d_ = np.array([math.cos(b), math.sin(b), g.normal(0, 0.2)]) * L_ / 2
                pz.append(carbone_pezzo(f"pezzo_carbone_{k}", c_ - d_, c_ + d_, rad, SEME + 7600 + k))
            unisci_maglie(pz, "mucchio_carbone")
    if "ceste_e_sacchi_di_carbone" in attorno:
        p = posto_libero(0.7, davanti=True) or posto_libero(0.7)
        if p:
            g = np.random.default_rng(SEME + 780); z0 = quota(*p)
            for k in range(int(g.integers(1, 3))):
                cx_, cy_ = p[0] + (k - 0.5) * 0.62, p[1] + g.normal(0, 0.06); Rb, Hb = 0.27, 0.36
                cont = [(0.0, 0.01), (Rb * 0.8, 0.01), (Rb, 0.06), (Rb * 1.12, Hb), (Rb * 1.12 - 0.012, Hb), (Rb - 0.012, 0.06), (Rb * 0.8 - 0.01, 0.022), (0.0, 0.022)]
                def col_c(P, N, kk):
                    a = np.arctan2(P[:, 1], P[:, 0]); z = P[:, 2]
                    trama = (np.sin(a * 34) * np.sin(z * 2 * math.pi / 0.032) > 0)
                    c = np.repeat(SC_(TINTE["vimini"])[None], len(P), 0) * np.where(trama, 1.0, 0.78)[:, None]
                    return annerisci(c * (0.9 + 0.1 * LG.rumore(P, 40, 9, 8))[:, None], 0.45 + 0.2 * smooth(Hb, 0.0, z))   # vimini anneriti dal carbone
                solido(LG, f"cesta_{k}", giro_bm(cont, 72), 0, col_c, m_fibra, posa=posa_rt(0, (cx_, cy_, z0)),
                       locale=lambda P, N: P + N * (0.003 * np.sin(np.arctan2(P[:, 1], P[:, 0]) * 34) * np.sin(P[:, 2] * 2 * math.pi / 0.032))[:, None])
                solido(LG, f"cesta_{k}_orlo", tubo([[Rb * 1.12 * math.cos(a) + cx_, Rb * 1.12 * math.sin(a) + cy_, z0 + Hb] for a in np.linspace(0, 2 * math.pi, 73)], 0.016, 8), 0,
                       lambda P, N, kk: annerisci(np.repeat((SC_(TINTE["vimini"]) * 0.9)[None], len(P), 0), 0.5), m_fibra)
                pz = []                                                                 # colma di carbone
                for j in range(40):
                    u, v_ = g.uniform(-1, 1), g.uniform(-1, 1)
                    if u * u + v_ * v_ > 1: continue
                    b = g.uniform(0, 6.28); c_ = np.array([cx_ + Rb * 0.95 * u, cy_ + Rb * 0.95 * v_, z0 + Hb - 0.02 + 0.06 * (1 - u * u - v_ * v_)]); d_ = np.array([math.cos(b), math.sin(b), g.normal(0, 0.3)]) * g.uniform(0.03, 0.08)
                    pz.append(solido(LG, f"cesta_{k}_carbone_{j}", tubo([c_ - d_, c_ + d_], g.uniform(0.014, 0.03), 6), 0, lambda P, N, kk: np.repeat(SC_(TINTE["carbone"])[None], len(P), 0) * (0.8 + 0.9 * (np.sin(P[:, 0] * 400) > 0.8))[:, None], m_carbone))
                bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=36, radius=Rb * 1.1 - 0.01)
                pz.append(solido(LG, f"cesta_{k}_fondo_carbone", bm, 0, lambda P, N, kk: np.repeat(SC_(TINTE["carbone"])[None], len(P), 0), m_carbone, posa=posa_rt(0, (cx_, cy_, z0 + Hb - 0.03))))
                unisci_maglie(pz, f"cesta_{k}_carbone")
            for k in range(int(g.integers(1, 4))):                                       # sacchi di carbone, tela annerita
                sx, sy = p[0] + g.uniform(-0.6, 0.6), p[1] + g.uniform(0.35, 0.6) * g.choice([-1, 1])
                solido(LG, f"sacco_carbone_{k}", sacco_bm(g.uniform(0.2, 0.25), g.uniform(0.55, 0.7), SEME + 790 + k, grumi=0.6), 0,
                       colore_tela(TINTE["tela"], SEME + 795 + k, polvere=TINTE["carbone"], polvere_forza=0.55), m_tela, posa=posa_rt(g.uniform(0, 6), (sx, sy, quota(sx, sy))))
    if "attrezzi_del_carbonaio" in attorno:
        # rastrello di ferro a denti lunghi, pala di legno, forca: appoggiati alla carbonaia o a terra
        g = np.random.default_rng(SEME + 820)
        for k, at in enumerate(("rastrello", "pala", "forca")):
            if k == 2 and g.random() < 0.4: continue
            a = -math.pi / 2 + g.uniform(-1.4, 1.4); d = RD + g.uniform(0.3, 0.9) if COPERTA or momento == "in_costruzione" else RD + g.uniform(0.6, 1.6)
            if momento in ("scoperchiata", "aia_vuota"): d = RD * g.uniform(0.6, 1.2)
            x_, y_ = CX + d * math.cos(a), CY + d * math.sin(a); b = g.uniform(0, 6.28); Lm = 1.7
            in_piedi = (COPERTA or momento == "in_costruzione") and g.random() < 0.6 and tipo != "fossa_da_carbone"
            if in_piedi:                                                                   # appoggiato al fianco del cumulo
                rr0 = RD + 0.45; pb = np.array([CX + rr0 * math.cos(a), CY + rr0 * math.sin(a), 0.0]); rt = RD * 0.72
                pt = np.array([CX + rt * math.cos(a), CY + rt * math.sin(a), qc(rt) + 0.04]); dv = (pt - pb) / np.linalg.norm(pt - pb); pt = pb + dv * Lm
            else:
                pb = np.array([x_, y_, 0.025]); dv = np.array([math.cos(b), math.sin(b), 0.0]); pt = pb + dv * Lm
            W(f"{at}_manico", LG.tornio([(0, 0.018), (Lm, 0.016)], 10), 2, posa=lambda P, pb=pb, dv=dv: ruota(ruota(P, "y", math.asin(-np.clip(dv[2], -1, 1)) * 0 + math.pi / 2 - math.asin(np.clip(dv[2], -1, 1))), "z", math.atan2(dv[1], dv[0])) + pb, voxel=0.003)
            la = np.array([-dv[1], dv[0], 0.0]); la /= np.linalg.norm(la) + 1e-9; up = np.cross(dv, la)
            if at == "rastrello":
                ferro(f"{at}_traversa", tubo([pt - la * 0.22, pt + la * 0.22], 0.012, 6))
                for i, t in enumerate(np.linspace(-0.2, 0.2, 7)):
                    q = pt + la * t; ferro(f"{at}_dente_{i}", tubo([q, q - up * 0.13 + dv * 0.02], 0.006, 5), seme=i)
            elif at == "pala":
                bm = LG.prisma([(-0.13, 0.0), (0.13, 0.0), (0.11, 0.32), (-0.11, 0.32)], -0.01, 0.01)
                M = np.stack([la, dv, up], 1)
                W(f"{at}_lama", bm, 1, posa=lambda P, M=M, pt=pt: P @ M.T + pt - dv * 0.02, voxel=0.003)
            else:
                for i, t in enumerate((-0.07, 0.0, 0.07)):
                    q = pt + la * t; ferro(f"{at}_rebbio_{i}", tubo([q - dv * 0.03, q + dv * 0.25 + up * 0.03], 0.006, 5), seme=10 + i)
    if "mastello_d_acqua" in attorno:
        p = posto_libero(0.45, rmin=RD + 0.6, rmax=RD + 1.8)
        if p:
            z0 = quota(*p); rT = 0.3; hT = 0.38
            for i_, bm in enumerate(doghe(p[0], p[1], rT * 0.9, rT, hT, 16, SEME + 850, z0=z0, spess=0.02)):
                W(f"mastello_doga_{i_}", bm, 2, voxel=0.004)
            for zz in (0.07, hT - 0.06):
                r_ = rT * 0.9 + rT * 0.1 * zz / hT + 0.006
                ferro(f"mastello_cerchio_{zz:.2f}", tubo([[p[0] + r_ * math.cos(a), p[1] + r_ * math.sin(a), z0 + zz] for a in np.linspace(0, 2 * math.pi, 41)], 0.005, 5))
            bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=36, radius=rT * 0.97 - 0.02)
            solido(LG, "mastello_acqua", bm, 0, lambda P, N, k: np.repeat((SC_(TINTE["acqua"]))[None], len(P), 0) * (1 + 0.08 * LG.rumore(P, 30, 12, 2))[:, None], m_acqua, posa=posa_rt(0, (p[0], p[1], z0 + hT * 0.78)))
            W("mastello_fondo", LG.cilindro(rT * 0.9 - 0.02, 0.0, 0.03, 32), 2, posa=posa_rt(0, (p[0], p[1], z0 + 0.01)))
    if "terra_di_copertura_ammucchiata" in attorno or momento in ("scoperchiata", "aia_vuota"):
        p = posto_libero(1.0, rmin=RD + 0.7) or posto_libero(1.0)
        if p:
            # cumulo di terra nera e zolle rovesciate (la copertura tolta o da rimettere)
            z0 = quota(*p); g = np.random.default_rng(SEME + 870); Rm, Hm_ = g.uniform(0.7, 1.0), g.uniform(0.45, 0.65)
            # terra fresca bruna da mettere (in costruzione), terra bruciata grigio-bruna tolta dalla carbonaia (dopo):
            # mai nero pieno; grumi, sassi e radici, il fianco più chiaro dove asciuga
            cT = SC_(TINTE["terra_di_copertura"]) if momento in ("in_costruzione", "appena_accesa") else 0.55 * SC_(TINTE["terra_di_copertura"]) + 0.45 * TERRA_N * 1.4
            bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=5, radius=1.0)
            solido(LG, "terra_ammucchiata", bm, 0, lambda P, N, k: mix(np.repeat(cT[None], len(P), 0) * (0.82 + 0.3 * LG.rumore(P, 25, 14, 5) - 0.25 * np.clip(-k * 8, 0, 1))[:, None],
                                                                      0.3 * np.clip(N[:, 2], 0, 1) * smooth(0.0, 0.7, LG.rumore(P, 6, 12, 8)), cT * 1.45), m_terra,
                   posa=posa_rt(g.uniform(0, 6), (p[0], p[1], z0 - 0.04)),
                   locale=lambda P, N: np.c_[P[:, 0] * Rm * 1.3, P[:, 1] * Rm, P[:, 2] * Hm_ * (1 + 0.25 * (1 - np.clip(np.hypot(P[:, 0], P[:, 1]), 0, 1)))] + N * (0.035 * np.tanh(LG.rumore(P, 3, 12, 6)) + 0.01 * np.tanh(LG.rumore(P, 12, 12, 9)))[:, None])
            zl = []
            for k in range(int(g.integers(10, 18))):
                u, v_ = g.uniform(-1, 1), g.uniform(-1, 1)
                if u * u + v_ * v_ > 1: continue
                z = Hm_ * math.sqrt(max(0.0, 1 - u * u - v_ * v_))
                zl.append(solido(LG, f"zolla_{k}", sasso(g.uniform(0.09, 0.15), SEME + 871 + k, (1.4, 1.0, 0.5)), 0,
                                 lambda P, N, kk: np.where((N[:, 2] > 0.4)[:, None], mix(np.repeat((SC_(TINTE["erba_secca"]) * 0.5 + cT * 0.3)[None], len(P), 0), 0.4 * smooth(0.2, 0.8, LG.rumore(P, 60, 12, 3)), SC_(TINTE["muschio"]) * 0.6), np.repeat(cT[None], len(P), 0) * 0.9) * (0.85 + 0.2 * LG.rumore(P, 40, 12, 7))[:, None],
                                 m_terra, posa=posa_rt(g.uniform(0, 6), (p[0] + Rm * 1.2 * u, p[1] + Rm * v_, z0 + z))))
            unisci_maglie(zl, "zolle_ammucchiate")
    unisci_maglie([o for o in pezzi_legna if o.name.startswith("legna_")], "legna_del_cumulo")

    # ------------------------------------------------------------------ salva e registra
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "carbonaia.blend"))
    REG = json.load(open(os.path.join(CARTELLA_REGOLE, "carbonaia.json"), encoding="utf-8")); GR = REG["variabili"]["gruppi"]
    PREF = {"capanna_del_carbonaio": "capanna_manto", "cataste_di_legna": "catasta_", "scala_a_pioli": "scala_staggio", "paraventi_di_frasche": "paravento_",
            "mucchio_di_carbone": "mucchio_carbone", "ceste_e_sacchi_di_carbone": "cesta_", "attrezzi_del_carbonaio": "rastrello_manico",
            "mastello_d_acqua": "mastello_acqua", "terra_di_copertura_ammucchiata": "terra_ammucchiata"}
    nomi_ = [o.name for o in bpy.data.objects]
    valori = {"tipo": tipo, "copertura": copertura, "aia": aia, "sfiatatoi": sfiat, "momento": momento, "segni": segni or ["nessuno"],
              "attorno": attorno or ["niente"], "essenza": legno_m}
    def voce(nome, v):
        st = "costruito"
        if nome == "attorno":
            manca = [x for x in v if x in PREF and not any(n.startswith(PREF[x]) for n in nomi_)]
            if manca: st = "costruito in parte (" + ", ".join(x + ": non costruito, manca lo spazio o non si applica al momento" for x in manca) + ")"
        if nome == "segni":
            no = [x for x in v if x in ("fumo", "crepe_e_franamenti", "rattoppi_di_terra_fresca") and not COPERTA]
            if no: st = "costruito in parte (" + ", ".join(x + ": non si applica (carbonaia non coperta)" for x in no) + ")"
        if nome == "copertura" and momento == "aia_vuota": st = "non si applica (aia vuota)"
        if nome == "sfiatatoi" and not (COPERTA or momento == "scoperchiata"): st = "non si applica (carbonaia non coperta)"
        return {"variabile": GR[nome], "valore": v, "stato": st}
    R.registro["variabili"] = {k: voce(k, v) for k, v in valori.items() if k in GR}
    R.registro["scelte"].update(valori)
    t_ = lambda s: (s or "").replace("_", " ")
    righe = [f"{t_(tipo)} Ø {D:.1f} m, alta {H:.2f} m · {t_(momento)}",
             f"copertura di {t_(copertura)} · {t_(sfiat)} di sfiatatoi · aia {t_(aia)} · legna di {t_(legno_m)}",
             ", ".join(t_(x) for x in segni), ", ".join(t_(x) for x in attorno[:4])]
    ING = [Lx, Y1T - Y0T, max(H + (2.6 if COPERTA else 0.4), 2.8)]
    AG = aggancio(ING, "terreno", lavoro=1.5, carbonaia={"x": CX, "y": CY, "raggio": round(RD, 3), "alta": round(H, 3), "aia": round(RA, 3)},
                  nota="all'aperto, nel bosco o al margine; nessun edificio la contiene", vista_azimut=25.0)
    json.dump({"seme": SEME, "tipo": tipo, "regole": R.registro, "avvisi": list(R.avvisi), "righe_pezzo": [x for x in righe if x.strip(" ·")],
               "ingombro_m": ING, "aggancio": AG},
              open(os.path.join(OUT, "carbonaia.json"), "w"), indent=1, ensure_ascii=False, default=float)
    print("CARBONAIA OK", tipo, momento, copertura, aia, sfiat, round(D, 2), segni, attorno, legno_m)
