# Vasche e cortile del conciatore (impianto dei mestieri, villaggio medievale, 25/12).
# Uso a sé:  python3 conceria.py SEME CARTELLA      (SCHEDE='{"tipo":"fosse_interrate_in_fila","contenuti":["calcinaio","concia_di_corteccia"],"lusso":0.2}')
#   -> CARTELLA/conceria.blend + conceria.json (registro: scelte, misure, variabili con stato, righe dell'etichetta, aggancio)
# Struttura minima nel codice (concerie scavate di Leicester, Northampton, York; Hausbuch Mendel «Lederer»): vasche in
# griglia (fosse scavate nel terreno con le pareti di tavole, d'argilla o di pietre; tini di doghe; vasche murate), ognuna
# con uno stadio del lavoro: acqua del rinverdimento (torbida), calcinaio (calce lattiginosa, pelli bianche e gonfie),
# concia di corteccia (liquido bruno scuro coi pezzi di corteccia che galleggiano), vuota (fango sul fondo).
# Pelli dalla sagoma vera (corpo, quattro zampe, collo, coda) stese come un telo: a mollo, a cavallo del bordo, appese.
# Attorno: cavalletto curvo per scarnare col coltello a due manici, rastrelliera, corteccia, botti di calce, pertiche a
# uncino, canaletta dell'acqua, carniccio e peli. Variabili dalla scheda ricerca-reale/schede-variabili/vasche_conciatore.json.
# Coordinate comuni agli impianti: chi guarda sta a y<0, z=0 il terreno.
import math, os, sys, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from muro import lin, smooth, vrum
from mestieri_comune import (Scelte, Murature, materiale_vertici, solido, ruota, posa_rt, tubo, unisci_maglie,
                             aggancio, trave, trave_fra, colora, sasso, giro_bm, doghe, annerisci)

if __name__ == "__main__":
    import legno as LG
    import bpy, bmesh
    from schede import RegoleSchede
    from regole import CARTELLA_REGOLE
    from porta import lastra
    from finestra import piazza
    SEME, OUT = int(sys.argv[-2]), sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
    _sc = json.loads(os.environ.get("SCHEDE", "{}") or "{}")
    R = RegoleSchede("conceria", SEME, lusso=_sc.get("lusso"))
    st_ = (R.usate.get("stato") or {}).get("id", "stato.usato").split(".")[-1]
    ctx = {"V-LUS": R.scale.get("V-LUS"), "V-REG": "centro_europea", "V-EPO": "basso_medioevo", "V-INS": "villaggio",
           "V-STA": st_ if st_ in ("nuovo", "usato", "vecchio", "logoro", "rotto", "in_rovina", "rudere") else "usato", "V-ABB": "abitato",
           **json.loads(os.environ.get("CONTESTO", "{}") or "{}")}
    S = Scelte(R, "vasche_conciatore", ctx)
    TINTE = json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", "tinte", "conceria.json"), encoding="utf-8"))["colori"]
    TINTE = {k.replace("conceria_", "", 1): v for k, v in TINTE.items()}
    ETA = R.cursori.get("eta", 1.0)
    rr = np.random.default_rng(SEME + 131)
    SC_ = lambda c: lin(np.asarray(c, float))
    def mix(c, m, col):
        m = np.clip(np.asarray(m, float), 0, 1)[..., None]; return c * (1 - m) + np.broadcast_to(col, c.shape) * m

    # ------------------------------------------------------------------ scelte
    tipo = S.una("tipo", "forma_base", "tipo")
    rivest = S.una("rivestimento", "struttura", "rivestimento")
    bordo = S.una("bordo", "struttura", "bordo", ammessi=["travi_di_bordo", "lastre_di_pietra", "terra_battuta"] if tipo == "fosse_interrate_in_fila" else None)
    contenuti = S.insieme("contenuti", "sopra_addosso", "contenuti") or ["concia_di_corteccia"]
    pelli = S.insieme("pelli", "sopra_addosso", "pelli")
    segni = S.insieme("segni", "sopra_addosso", "segni")
    attorno = S.insieme("attorno", "attorno", "attorno")
    legno_m = S.una("legno", "materiali_finitura_decoro", "legno")
    animale = S.una("animale", "materiali_finitura_decoro", "animale")
    LEGNO = json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", f"legno-{legno_m}.json"), encoding="utf-8"))
    LG.imposta(SEME, R.cursori, materiale=LEGNO)
    NV = int(round(S.misura("numero_vasche"))); NV = max(NV, len(contenuti)); LV = S.misura("lato_vasca")
    if tipo == "tini_di_legno_fuori_terra": LV = min(LV, 1.4)
    R.registro["misure"].update({"numero_vasche": NV, "lato_vasca": round(LV, 3)})

    m_liquido = materiale_vertici(LG, "liquido", None, ruvido=0.07); m_calce = materiale_vertici(LG, "calce", None, ruvido=0.45)
    m_pelle = materiale_vertici(LG, "pelle", None, ruvido=0.6); m_fibra = materiale_vertici(LG, "fibra", None, ruvido=0.95)
    m_ferro = materiale_vertici(LG, "ferro", None, ruvido=0.55, metallo=0.8); m_terra = materiale_vertici(LG, "terra", None, ruvido=0.95)
    m_pozza = materiale_vertici(LG, "pozza", None, ruvido=0.05)
    MU = Murature(R, SEME, ETA)
    LIQ = {"acqua_del_rinverdimento": SC_(TINTE["acqua_torbida"]), "calcinaio": SC_(TINTE["calce_liquida"]), "concia_di_corteccia": SC_(TINTE["concia"]), "vasca_vuota": SC_(TINTE["fango"])}
    PELLE_STADIO = {"acqua_del_rinverdimento": "cruda", "calcinaio": "calcinata", "concia_di_corteccia": "conciata", "vasca_vuota": "conciata"}

    def W(nome, bm, asse, posa=None, voxel=0.005, spigoli=0.0018, extra=None, lucido=0.0, umido=0.0, calce=0.0, concia=0.0, **k):
        ex0 = extra
        def ex(P, N, c):
            if ex0: c = ex0(P, N, c)
            if lucido: c = mix(c * 0.88, np.full(len(P), 0.35 * lucido), c * 1.18 + 0.015)
            if umido: c = c * (1 - 0.3 * umido * smooth(0.6, 0.0, P[:, 2] - P[:, 2].min()))[:, None]
            if calce:
                # crosta di calce: placche sulle facce di sopra (dove si appoggiano le pelli bagnate) e gocce sparse,
                # il legno resta legno (una mano uniforme sembrava vernice bianca)
                sopra_ = (N[:, 2] > 0.6) * 0.7 * smooth(0.35, 0.8, LG.rumore(P, 7, 14, 51))
                gocce = 0.5 * smooth(0.9, 1.0, LG.rumore(P, 40, 16, 52))
                c = mix(c, calce * np.clip(sopra_ + gocce, 0, 1), SC_(TINTE["calce_secca"]))
            if concia: c = mix(c, concia * 0.6, SC_(TINTE["concia"]) * 1.6)
            return c
        return LG.pezzo(nome, bm, voxel, asse, posa=posa, spigoli=spigoli, extra=ex, **k)
    def ferro(nome, bm, posa=None, seme=0):
        c0 = SC_([0.2, 0.19, 0.18]); cr = SC_([0.42, 0.24, 0.12])
        return solido(LG, nome, bm, 0, lambda P, N, k: mix(np.repeat(c0[None], len(P), 0) * (1 + 0.25 * np.clip(-k * 4, 0, 1))[:, None], 0.55 * smooth(0.2, 0.9, LG.rumore(P, 30, 12, seme)), cr), m_ferro, posa=posa)

    # ------------------------------------------------------------------ pelli: sagoma vera, telo drappeggiato
    def sagoma_pelle(an, seme):
        """Contorno di una pelle intera stesa (vista dal lato carne): corpo ovale, collo, coda, quattro zampe allungate
        in diagonale, orlo frastagliato dal coltello. Torna (r(θ) in metri, lunghezza)."""
        g = np.random.default_rng(seme)
        L_ = (g.uniform(1.9, 2.4) if an == "bovino" else g.uniform(0.95, 1.25)); W_ = L_ * g.uniform(0.62, 0.72)
        lobi = [(0.0, 0.32, 0.18), (math.pi, 0.22, 0.12)]                     # collo e coda (θ=0 verso la testa)
        for s in (-1, 1):
            lobi += [(s * g.uniform(0.62, 0.78), g.uniform(0.28, 0.4), 0.16), (s * g.uniform(2.3, 2.55), g.uniform(0.32, 0.45), 0.17)]
        fasi = g.uniform(0, 6.28, 4)
        def r(th):
            base = 1 / np.sqrt((np.cos(th) / (L_ / 2)) ** 2 + (np.sin(th) / (W_ / 2)) ** 2)
            add = sum(h * (L_ / 2) * np.exp(-0.5 * (np.angle(np.exp(1j * (th - a))) / w) ** 2) for (a, h, w) in lobi)
            return (base * 0.82 + add) * (1 + 0.025 * np.sin(th * 23 + fasi[0]) + 0.015 * np.sin(th * 41 + fasi[1]))
        return r, L_
    def colore_pelle(stadio, an, seme):
        g = np.random.default_rng(seme)
        if stadio == "calcinata": base, var = SC_(TINTE["pelle_calcinata"]), 0.06
        elif stadio == "conciata": base, var = SC_(TINTE["pelle_conciata"]) * g.uniform(0.85, 1.15), 0.1
        else:                                                               # cruda col pelo: bruna, nera o pezzata (bovini), bianco sporco (pecore)
            base = SC_(TINTE["pelo_pecora"]) if an != "bovino" else SC_(TINTE[g.choice(["pelo_bruno", "pelo_nero", "pelo_fulvo"], p=[0.45, 0.2, 0.35])]); var = 0.12   # bovini medievali per lo più bruni e fulvi; il nero al sole è bruno scurissimo, mai nero pieno
        pezzata = stadio == "cruda" and an == "bovino" and g.random() < 0.4
        def f(P, N, k):
            c = np.repeat(base[None], len(P), 0) * (1 + var * LG.rumore(P, 9, 14, seme))[:, None]
            if stadio == "cruda":                                           # pelo: grana fine a ciuffi
                c = c * (0.88 + 0.12 * LG.rumore(P, 140, 16, seme + 1))[:, None]
                c = c * (1 + 0.35 * np.clip(N[:, 2], 0, 1) * smooth(0.0, 0.8, LG.rumore(P, 22, 14, seme + 4)))[:, None]   # pelo lucido che prende la luce a ciocche
                if pezzata: c = mix(c, smooth(0.3, 0.6, LG.rumore(P, 3, 14, seme + 2)), SC_(TINTE["pelo_bianco"]))
            if stadio == "calcinata": c = mix(c, 0.25 * smooth(0.4, 1.2, LG.rumore(P, 25, 14, seme + 3)), SC_(TINTE["calce_secca"]))
            return c * (1 + 0.08 * np.clip(-k * 5, 0, 1))[:, None]
        return f
    def pelle(nome, an, stadio, drappo, seme, n=90):
        """Telo della pelle: griglia n×n ritagliata sulla sagoma, poi drappo(x, y) -> punti nel mondo (piega, galleggia, pende)."""
        r_fn, L_ = sagoma_pelle(an, seme); ext = L_ * 0.75
        x, y = np.meshgrid(np.linspace(-ext, ext, n), np.linspace(-ext, ext, n), indexing="ij")
        rc = r_fn(np.arctan2(y, x)); rho = np.hypot(x, y); dentro = rho < rc
        # orlo liscio: i nodi appena fuori dalla sagoma vengono portati sul contorno (niente scalini della griglia)
        vicino = np.zeros_like(dentro)
        vicino[1:] |= dentro[:-1]; vicino[:-1] |= dentro[1:]; vicino[:, 1:] |= dentro[:, :-1]; vicino[:, :-1] |= dentro[:, 1:]
        fuori = vicino & ~dentro; k_ = np.where(fuori, rc / np.maximum(rho, 1e-6), 1.0)
        x, y = x * k_, y * k_; dentro = dentro | fuori
        P = drappo(x, y)
        bm = bmesh.new(); vv = {}
        for i in range(n):
            for j in range(n):
                if dentro[i, j]: vv[i, j] = bm.verts.new(tuple(P[i, j]))
        for i in range(n - 1):
            for j in range(n - 1):
                q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
                if all(t in vv for t in q): bm.faces.new([vv[t] for t in q])
        bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.005 if stadio != "calcinata" else 0.009)
        return solido(LG, nome, bm, 0, colore_pelle(stadio, an, seme), m_pelle)
    def sul_blocco(t, yi, yo, zt, zin, zout, d=0.007):
        acc = [sul_blocco_(t + dt, yi, yo, zt, zin, zout, d) for dt in np.linspace(-0.04, 0.04, 7)]
        return sum(a[0] for a in acc) / 7, sum(a[1] for a in acc) / 7 + 0.006
    def sul_blocco_(t, yi, yo, zt, zin, zout, d=0.007):
        """Pelle buttata a cavallo di un bordo largo yi-yo (yo verso chi guarda) e alto zt: t lungo la pelle, 0 allo
        spigolo interno; dentro scende la parete fino al liquido (zin) e poi galleggia, fuori scende fino a terra (zout)."""
        wb = yi - yo; hi = max(zt - zin, 0.0); ho = max(zt - zout, 0.0)
        yy = np.where(t >= 0, np.where(t <= wb, yi - t, yo - d), yi + d); zz = np.where((t >= 0) & (t <= wb), zt + d, zt)
        u = t - wb
        yy = np.where(t > wb, np.where(u <= ho, yo - d, yo - d - (u - ho)), yy); zz = np.where(t > wb, np.where(u <= ho, zt - u, zout + d), zz)
        u = -t
        yy = np.where(t < 0, np.where(u <= hi, yi + d, yi + d + (u - hi)), yy); zz = np.where(t < 0, np.where(u <= hi, zt - u, zin - 0.004), zz)
        return yy, zz
    def anim_(k):
        return animale if animale != "misto" else ("bovino" if k % 2 == 0 else "ovino_caprino")

    # ------------------------------------------------------------------ disposizione delle vasche
    NC = min(NV, 4); NR = int(math.ceil(NV / NC)); GAP = 0.45 if tipo != "fosse_interrate_in_fila" else 0.35
    LX, LY = (LV, LV * 0.8) if tipo != "tini_di_legno_fuori_terra" else (LV, LV)
    Y_FILA = -1.0 - (NR - 1) * (LY + GAP + 0.2) / 2                         # blocco delle vasche col centro a y ≈ -1, cortile davanti
    ORD = [c for c in ("acqua_del_rinverdimento", "calcinaio", "concia_di_corteccia", "vasca_vuota") if c in contenuti]
    VASCHE = []
    for k in range(NV):
        cc, rw = k % NC, k // NC
        x = (cc - (NC - 1) / 2) * (LX + GAP); y = Y_FILA + rw * (LY + GAP + 0.2)
        # ogni stadio almeno una volta, poi la concia (che dura mesi) occupa le altre
        cont = ORD[k] if k < len(ORD) else ("concia_di_corteccia" if "concia_di_corteccia" in contenuti and rr.random() < 0.6 else rr.choice(ORD))
        VASCHE.append({"x": x, "y": y, "cont": cont})
    PROF = 1.0                                                                # fosse profonde un metro
    TERRA_BUCHI = []

    def superficie_liquida(nome, v, forma, z, ax, ay):
        """Pelo del liquido: colore dello stadio, schiuma a riva, corteccia che galleggia (concia), velo di calce (calcinaio)."""
        cont = v["cont"]; base = LIQ[cont]
        U, V, dep, col = MU.superficie("terra", 2 * ax, 2 * ay, SEME + int(v["x"] * 100) % 97 + 300, du=0.008)
        X = U - ax; Y = V - ay
        bordo_d = (np.minimum(ax - np.abs(X), ay - np.abs(Y)) if forma == "quadra" else (min(ax, ay) - np.hypot(X, Y)))
        col = np.broadcast_to(base, col.shape) * (1 + 0.06 * vrum(U.shape, 30, SEME + 301))[..., None]
        if cont == "concia_di_corteccia":
            sc = (vrum(U.shape, 2, SEME + 302) > 1.7).astype(float)              # trucioli di corteccia
            col = col * (1 - sc[..., None]) + SC_(TINTE["corteccia_dentro"]) * sc[..., None] * 0.7
        if "schiuma_e_pellicola" in segni and cont != "vasca_vuota":
            sch = smooth(0.12, 0.0, bordo_d) * smooth(0.6, 1.3, vrum(U.shape, 4, SEME + 303) + 0.4)
            col = mix(col, sch * 0.85, SC_(TINTE["schiuma"] if cont != "calcinaio" else TINTE["calce_secca"]))
        if cont == "vasca_vuota":
            col = mix(col, 0.4 * smooth(0.4, 1.2, vrum(U.shape, 25, SEME + 304)), SC_(TINTE["concia"]) * 0.8)
        mk = None if forma == "quadra" else (np.hypot(X, Y) < min(ax, ay))
        return lastra(nome, U, V, dep * (0.3 if cont == "vasca_vuota" else 0.0), col, piazza((v["x"] - ax, v["y"] - ay, z), (1, 0, 0), (0, 1, 0), (0, 0, 1)), 0.2,
                      maschera=mk, ruvido=0.07 if cont in ("concia_di_corteccia", "acqua_del_rinverdimento") else (0.4 if cont == "calcinaio" else 0.6))

    TIPO_PAR = {"tavole": "legno", "argilla": "argilla", "pietre": "pietra_locale"}[rivest]
    for k, v in enumerate(VASCHE):
        cont = v["cont"]; ax, ay = LX / 2, LY / 2; x0, y0 = v["x"], v["y"]
        incrosta = "bordi_incrostati_di_calce" in segni and cont == "calcinaio"
        def ex_parete(U, V, d, c, Hh, z_liq_rel, cont=cont, incrosta=incrosta):
            # sotto il pelo del liquido la parete prende il colore dello stadio; una riga di crosta al livello
            c = c * (0.62 + 0.08 * vrum(U.shape, 20, 31))[..., None]                 # pareti fradice: legno e terra scuriti dall'acqua
            sotto = smooth(z_liq_rel + 0.01, z_liq_rel - 0.04, V)
            c = mix(c, sotto * 0.85, LIQ[cont] * 0.8)
            if incrosta or cont == "concia_di_corteccia":
                riga = smooth(0.09, 0.0, np.abs(V - z_liq_rel - 0.03)) * (0.7 + 0.3 * vrum(U.shape, 4, 7))
                c = mix(c, riga * (0.85 if incrosta else 0.5), SC_(TINTE["calce_secca"]) if incrosta else SC_(TINTE["concia"]) * 0.7)
            return d, c
        if tipo == "fosse_interrate_in_fila":
            z_liq = -0.22 - 0.1 * rr.random() if cont != "vasca_vuota" else -PROF + 0.03
            for nm, O, axv, an, Lf in (("d", (x0 - ax, y0 - ay, -PROF), (1, 0, 0), (0, 1, 0), 2 * ax), ("t", (x0 + ax, y0 + ay, -PROF), (-1, 0, 0), (0, -1, 0), 2 * ax),
                                       ("s", (x0 - ax, y0 + ay, -PROF), (0, -1, 0), (1, 0, 0), 2 * ay), ("x", (x0 + ax, y0 - ay, -PROF), (0, 1, 0), (-1, 0, 0), 2 * ay)):
                MU.faccia_piana(f"vasca_{k}_parete_{nm}", TIPO_PAR, O, axv, (0, 0, 1), an, Lf, PROF, SEME + 310 + 7 * k + ord(nm) % 5,
                                extra=lambda U, V, d, c, zl=z_liq + PROF: ex_parete(U, V, d, c, PROF, zl))
            if rivest == "tavole":                                           # pali d'angolo che tengono le tavole
                for sx in (-1, 1):
                    for sy in (-1, 1):
                        W(f"vasca_{k}_palo_{sx}_{sy}", trave(PROF + 0.05, 0.09, 0.09), 0, posa=lambda P, sx=sx, sy=sy: ruota(P, "y", -math.pi / 2) + [x0 + sx * (ax - 0.05), y0 + sy * (ay - 0.05), -PROF], umido=1.0, concia=0.5 * (cont == "concia_di_corteccia"))
            superficie_liquida(f"vasca_{k}_liquido", v, "quadra", z_liq, ax, ay)
            TERRA_BUCHI.append((x0 - ax, x0 + ax, y0 - ay, y0 + ay))
            if bordo == "travi_di_bordo":
                for s in (-1, 1):
                    W(f"vasca_{k}_trave_x_{s}", trave(2 * ax + 0.3, 0.16, 0.12, centrata=True), 0, posa=posa_rt(0, (x0, y0 + s * (ay + 0.08), 0.02)), umido=1.0, calce=0.8 * incrosta, concia=0.4 * (cont == "concia_di_corteccia"))
                    W(f"vasca_{k}_trave_y_{s}", trave(2 * ay, 0.16, 0.12, centrata=True), 0, posa=posa_rt(math.pi / 2, (x0 + s * (ax + 0.08), y0, 0.02)), umido=1.0, calce=0.8 * incrosta, concia=0.4 * (cont == "concia_di_corteccia"))
            elif bordo == "lastre_di_pietra":
                g = np.random.default_rng(SEME + 320 + k)
                for s in (-1, 1):
                    xx = -ax - 0.2
                    while xx < ax + 0.2:
                        lw = g.uniform(0.4, 0.7); lw = min(lw, ax + 0.2 - xx)
                        MU.scatola(f"vasca_{k}_lastra_x_{s}_{xx:.2f}", "lastra_pietra", lw - 0.01, 0.2, 0.07, (x0 + xx + lw / 2, y0 + s * (ay + 0.1), 0.0), SEME + 321 + int(xx * 10),
                                   extra=(lambda f, U, V, d, c: (d, mix(c, 0.6 * smooth(0.6, 1.4, vrum(U.shape, 6, 9) + 0.5), SC_(TINTE["calce_secca"])))) if incrosta else None)
                        xx += lw
                    MU.scatola(f"vasca_{k}_lastra_y_{s}", "lastra_pietra", 0.2, 2 * ay, 0.07, (x0 + s * (ax + 0.1), y0, 0.0), SEME + 330 + s)
        elif tipo == "vasche_in_muratura":
            HM = 0.7; PM = 0.6; T_ = 0.25; z_liq = HM - 0.2 - 0.1 * rr.random() if cont != "vasca_vuota" else -PM + 0.03
            MU.scatola(f"vasca_{k}_fuori", "pietra_locale" if rivest != "argilla" else "argilla_e_pietre", 2 * (ax + T_), 2 * (ay + T_), HM, (x0, y0, HM / 2), SEME + 340 + k, senza=("sotto", "sopra"))
            for nm, O, axv, an, Lf in (("d", (x0 - ax, y0 - ay, -PM), (1, 0, 0), (0, 1, 0), 2 * ax), ("t", (x0 + ax, y0 + ay, -PM), (-1, 0, 0), (0, -1, 0), 2 * ax),
                                       ("s", (x0 - ax, y0 + ay, -PM), (0, -1, 0), (1, 0, 0), 2 * ay), ("x", (x0 + ax, y0 - ay, -PM), (0, 1, 0), (-1, 0, 0), 2 * ay)):
                MU.faccia_piana(f"vasca_{k}_dentro_{nm}", "intonaco" if rivest == "argilla" else TIPO_PAR, O, axv, (0, 0, 1), an, Lf, HM + PM, SEME + 350 + 7 * k + ord(nm) % 5,
                                extra=lambda U, V, d, c, zl=z_liq + PM: ex_parete(U, V, d, c, HM + PM, zl))
            for nm, (cx_, cy_, lx_, ly_) in {"d": (x0, y0 - ay - T_ / 2, 2 * (ax + T_), T_), "t": (x0, y0 + ay + T_ / 2, 2 * (ax + T_), T_), "s": (x0 - ax - T_ / 2, y0, T_, 2 * ay), "x": (x0 + ax + T_ / 2, y0, T_, 2 * ay)}.items():
                MU.faccia_piana(f"vasca_{k}_orlo_{nm}", "lastra_pietra", (cx_ - lx_ / 2, cy_ - ly_ / 2, HM), (1, 0, 0), (0, 1, 0), (0, 0, 1), lx_, ly_, SEME + 360 + ord(nm),
                                extra=(lambda U, V, d, c: (d, mix(c, 0.6 * smooth(0.6, 1.4, vrum(U.shape, 6, 9) + 0.5), SC_(TINTE["calce_secca"])))) if incrosta else None)
            superficie_liquida(f"vasca_{k}_liquido", v, "quadra", z_liq, ax, ay)
            TERRA_BUCHI.append((x0 - ax - T_, x0 + ax + T_, y0 - ay - T_, y0 + ay + T_))
        else:                                                                 # tino di doghe in piedi
            rT = (LX / 2 - 0.05) * rr.uniform(0.85, 1.08); hT = rT * rr.uniform(1.25, 1.65); n_d = int(18 + 10 * rT)
            ax = ay = rT + 0.05
            for i_, bm in enumerate(doghe(x0, y0, rT * 0.93, rT, hT, n_d, SEME + 370 + k, spess=0.03)):
                W(f"tino_{k}_doga_{i_}", bm, 2, voxel=0.006, spigoli=0.0015, umido=0.6, calce=0.7 * incrosta, concia=0.5 * (cont == "concia_di_corteccia"))
            for zz in (0.08, hT * 0.5, hT - 0.07):                            # cerchi di legno (verghe di nocciolo legate), come nelle miniature
                r_ = rT * 0.93 + (rT - rT * 0.93) * zz / hT + 0.012
                W(f"tino_{k}_cerchio_{zz:.2f}", giro_bm([(r_ - 0.004, zz - 0.025), (r_ + 0.012, zz - 0.025), (r_ + 0.012, zz + 0.025), (r_ - 0.004, zz + 0.025), (r_ - 0.004, zz - 0.025)], 64), 2,
                  posa=posa_rt(0, (x0, y0, 0.0)), voxel=0.004, spigoli=0)
            v["hT"] = hT
            z_liq = hT * rr.uniform(0.72, 0.86) if cont != "vasca_vuota" else 0.06
            superficie_liquida(f"tino_{k}_liquido", v, "tonda", z_liq, rT - 0.03, rT - 0.03)
            W(f"tino_{k}_fondo", LG.cilindro(rT * 0.93 - 0.03, 0.0, 0.04, 32), 2, posa=posa_rt(0, (x0, y0, 0.02)))
        v["z_liq"] = z_liq; v["ax"], v["ay"] = ax, ay

    # ------------------------------------------------------------------ pelli nelle vasche e sul bordo
    np_ = 0
    for k, v in enumerate(VASCHE):
        if v["cont"] == "vasca_vuota": continue
        st = PELLE_STADIO[v["cont"]]; x0, y0, zl = v["x"], v["y"], v["z_liq"]
        if "pelli_in_ammollo" in pelli:
            # pelle che affiora: piegata e increspata, metà sotto il pelo (si vede solo quel che sporge)
            an = anim_(np_); g = np.random.default_rng(SEME + 400 + k); a = g.uniform(0, 6.28)
            sc = min(v["ax"], v["ay"]) * 1.6 / (2.1 if an == "bovino" else 1.1)
            def drappo(x, y, g=g, a=a, sc=sc, x0=x0, y0=y0, zl=zl):
                xr, yr = (x * math.cos(a) - y * math.sin(a)) * min(sc, 1.0), (x * math.sin(a) + y * math.cos(a)) * min(sc, 1.0)
                z = zl + 0.035 * np.sin(x * 7 + g.uniform(0, 6)) * np.sin(y * 5 + g.uniform(0, 6)) + 0.012 * (np.sin(x * 19) + np.cos(y * 17)) - 0.004
                return np.stack([x0 + xr, y0 + yr, z], -1)
            pelle(f"pelle_a_mollo_{k}", an, st, drappo, SEME + 410 + k); np_ += 1
        if "pelli_sul_bordo" in pelli and k % 2 == 0:
            # pelle a cavallo del bordo: una parte pende nel liquido, l'altra fuori a terra (o lungo la doga del tino)
            an = anim_(np_); g = np.random.default_rng(SEME + 420 + k)
            sh_ = g.uniform(-0.25, 0.15)                                      # quanto pende dentro o fuori
            if tipo == "tini_di_legno_fuori_terra":
                rT = v["ax"] - 0.05; hT = v["hT"]
                yi, yo, zt, zin, zout = -(rT - 0.03), -rT, hT, zl, 0.0           # raggi col segno meno: «fuori» è verso il meno
                def drappo(x, y, yi=yi, yo=yo, zt=zt, zin=zin, zout=zout, sh_=sh_, rT=rT, x0=x0, y0=y0):
                    yy, zz = sul_blocco(x + sh_, yi, yo, zt, zin, zout)
                    rad = -yy; ang = -math.pi / 2 + y / (rT + 0.05)
                    return np.stack([x0 + rad * np.cos(ang), y0 + rad * np.sin(ang), zz], -1)
            else:
                yi = y0 - v["ay"]
                if tipo == "vasche_in_muratura": wb, zt = 0.25, 0.7
                elif bordo == "travi_di_bordo": wb, zt = 0.16, 0.08
                elif bordo == "lastre_di_pietra": wb, zt = 0.2, 0.035
                else: wb, zt = 0.06, 0.0
                def drappo(x, y, yi=yi, wb=wb, zt=zt, x0=x0, zl=zl, sh_=sh_):
                    yy, zz = sul_blocco(x + sh_, yi, yi - wb, zt, zl, 0.0, d=0.035 if tipo == "vasche_in_muratura" else 0.007)
                    return np.stack([x0 + y * 0.9, yy, zz + 0.004 * np.sin(y * 13)], -1)
            pelle(f"pelle_sul_bordo_{k}", an, st if g.random() < 0.7 else "conciata", drappo, SEME + 430 + k); np_ += 1

    # ------------------------------------------------------------------ terreno (fradicio attorno alle vasche, macchie di concia)
    Lx, Y0T, Y1T = 11.0, -6.0, 3.8
    U, V, dep, col = MU.superficie("terra", Lx, Y1T - Y0T, SEME + 500, du=0.012)
    X = U - Lx / 2; Y = V + Y0T
    dv = np.full(X.shape, 9.0)
    for v in VASCHE:
        dv = np.minimum(dv, np.hypot(np.maximum(np.abs(X - v["x"]) - v["ax"], 0), np.maximum(np.abs(Y - v["y"]) - v["ay"], 0)))
    if "terreno_fradicio" in segni:
        col = col * (1 - 0.3 * smooth(1.6, 0.0, dv) * (0.85 + 0.15 * vrum(U.shape, 12, SEME + 501)))[..., None]
    if "macchie_di_concia" in segni:
        dc = np.full(X.shape, 9.0)
        for v in VASCHE:
            if v["cont"] == "concia_di_corteccia": dc = np.minimum(dc, np.hypot(np.maximum(np.abs(X - v["x"]) - v["ax"], 0), np.maximum(np.abs(Y - v["y"]) - v["ay"], 0)))
        col = mix(col, 0.5 * smooth(0.9, 0.0, dc) * (0.8 + 0.2 * vrum(U.shape, 8, SEME + 502)), SC_(TINTE["concia"]) * 1.4)
    if "bordi_incrostati_di_calce" in segni:
        dl = np.full(X.shape, 9.0)
        for v in VASCHE:
            if v["cont"] == "calcinaio": dl = np.minimum(dl, np.hypot(np.maximum(np.abs(X - v["x"]) - v["ax"], 0), np.maximum(np.abs(Y - v["y"]) - v["ay"], 0)))
        pt = (vrum(U.shape, 2, SEME + 503) > 2.2 - 0.5 * smooth(0.5, 0.0, dl)).astype(float) * smooth(0.7, 0.05, dl)
        fango_calce = 0.35 * smooth(0.5, 0.0, dl) * (0.7 + 0.3 * vrum(U.shape, 10, SEME + 504))
        col = mix(col, np.clip(pt * 0.6 + fango_calce, 0, 1), SC_(TINTE["calce_secca"]) * 0.8)   # calce pestata nel fango: velo e pochi schizzi
    mk = np.ones(X.shape, bool)
    for (x0_, x1_, y0_, y1_) in TERRA_BUCHI: mk &= ~((X > x0_ + 0.005) & (X < x1_ - 0.005) & (Y > y0_ + 0.005) & (Y < y1_ - 0.005))
    lastra("terreno", U, V, dep, col, piazza((-Lx / 2, Y0T, 0.0), (1, 0, 0), (0, 1, 0), (0, 0, 1)), 0.15, maschera=mk, ruvido=0.92)
    # ================================================================== ATTORNO
    xmin_v = min(v["x"] - v["ax"] for v in VASCHE); xmax_v = max(v["x"] + v["ax"] for v in VASCHE)
    ymin_v = min(v["y"] - v["ay"] for v in VASCHE); ymax_v = max(v["y"] + v["ay"] for v in VASCHE)
    POSTI = [((xmin_v + xmax_v) / 2, (ymin_v + ymax_v) / 2, 0.0)]
    def libero(x, y, r):
        if abs(x) > 5.3 - r or y < -5.8 + r or y > 3.6 - r: return False
        if (xmin_v - 0.35 - r < x < xmax_v + 0.35 + r) and (ymin_v - 0.35 - r < y < ymax_v + 0.35 + r): return False
        return all(math.hypot(x - px, y - py) > r + pr for (px, py, pr) in POSTI[1:])
    def posto_libero(r, yr=(-5.6, 3.4), xr=(-5.1, 5.1)):
        if yr[1] - yr[0] < 2 * r or xr[1] - xr[0] < 2 * r: return None
        for _ in range(500):
            x = rr.uniform(xr[0] + r, xr[1] - r); y = rr.uniform(yr[0] + r, yr[1] - r)
            if libero(x, y, r): POSTI.append((x, y, r)); return x, y
        return None

    # gli oggetti alti (rastrelliera, botti, canaletta) dietro e ai lati delle vasche, i bassi davanti: da chi guarda
    # le vasche restano in vista
    if "canaletta_d_acqua" in attorno:                                        # la canaletta occupa una striscia da dietro
        _vt = max([v for v in VASCHE if v["cont"] == "acqua_del_rinverdimento"] or VASCHE, key=lambda v: v["y"])
        for yy_ in np.arange(_vt["y"] + _vt["ay"], 3.8, 0.4): POSTI.append((_vt["x"], yy_, 0.45))
    def ai_lati(r):
        return posto_libero(r, yr=(ymin_v - 0.8, ymax_v + 1.6), xr=(xmax_v + 0.3, 5.2)) or posto_libero(r, yr=(ymin_v - 0.8, ymax_v + 1.6), xr=(-5.2, xmin_v - 0.3))
    if "cavalletto_per_scarnare" in attorno:
        p = posto_libero(1.0, yr=(-4.8, ymin_v - 0.3))
        if p:
            # cavalletto curvo (Hausbuch Mendel): mezzo tronco col dorso tondo, inclinato, un capo a terra e l'altro su due gambe
            Lc, Rc = 1.7, 0.14; ang = rr.uniform(-0.5, 0.5); pit = math.atan2(0.95, Lc)
            pts = [(Rc * math.cos(t), Rc * math.sin(t) * 0.9) for t in np.linspace(0, math.pi, 13)]
            bm = LG.prisma(pts, 0.0, Lc)
            def pc(P):
                Q = ruota(P, "y", math.pi / 2)                                # estrusione lungo +x, dorso verso +z... (sezione in xz)
                Q = ruota(Q, "x", math.pi / 2)
                Q = ruota(Q, "y", -pit)
                return ruota(Q, "z", ang) + [p[0], p[1], 0.04]
            W("cavalletto_scarnare", bm, 0, posa=pc, voxel=0.006, lucido=0.9, umido=0.5)
            top = np.array([Lc * math.cos(pit), 0, Lc * math.sin(pit)])
            for s in (-1, 1):
                a_ = ruota(np.array([[top[0] - 0.08, s * 0.1, top[2] - 0.08]]), "z", ang)[0] + [p[0], p[1], 0.04]
                b_ = ruota(np.array([[top[0] + 0.15, s * 0.32, 0.0]]), "z", ang)[0] + [p[0], p[1], 0.0]
                bm2, ps2 = trave_fra(a_, b_, 0.07, 0.07); W(f"cavalletto_gamba_{s}", bm2, 0, posa=ps2)
            # pelle buttata sopra (dal calcinaio, bianca) e coltello a due manici
            if "calcinaio" in contenuti or rr.random() < 0.5:
                an = "ovino_caprino"                                          # sul cavalletto si scarnano pelli di pecora o capra intere
                def drappo(x, y, Lc=Lc, Rc=Rc, pit=pit, ang=ang, p=p):
                    u = np.clip(x * 0.7 + Lc * 0.55, 0.05, Lc + 0.25)              # lungo il cavalletto
                    th = np.clip(y / (Rc + 0.01), -math.pi / 2, math.pi / 2)
                    oltre = np.maximum(np.abs(y) - (Rc + 0.01) * math.pi / 2, 0)  # quel che avanza pende ai lati
                    loc = np.stack([u, np.sign(y) * ((Rc + 0.008) * np.abs(np.sin(th)) + 0.02 * np.tanh(oltre * 5)),
                                    (Rc * 0.9 + 0.008) * np.cos(th) - oltre], -1)
                    Q = ruota(loc.reshape(-1, 3), "y", -pit).reshape(loc.shape)
                    Q = ruota(Q.reshape(-1, 3), "z", ang).reshape(loc.shape) + [p[0], p[1], 0.04]
                    Q[..., 2] = np.maximum(Q[..., 2], 0.01); return Q
                pelle("pelle_sul_cavalletto", an, "calcinata", drappo, SEME + 440)
            c0 = ruota(np.array([[top[0] * 0.6, 0, top[2] * 0.6 + Rc + 0.05]]), "z", ang)[0] + [p[0], p[1], 0.04]
            pts = [c0 + ruota(np.array([[0, t, 0.03 * (1 - (t / 0.2) ** 2)]]), "z", ang)[0] for t in np.linspace(-0.2, 0.2, 9)]
            ferro("coltello_scarnare_lama", tubo(pts, 0.008, 6))
            for s in (-1, 1):
                e = c0 + ruota(np.array([[0, s * 0.2, 0]]), "z", ang)[0]
                W(f"coltello_manico_{s}", LG.tornio([(0, 0.016), (0.11, 0.014)], 8), 2, posa=lambda P, e=e, s=s: ruota(ruota(P, "x", -s * math.pi / 2), "z", ang) + e, voxel=0.003, lucido=1.0)
    if "rastrelliera_ad_asciugare" in attorno:
        p = posto_libero(1.4, yr=(ymax_v + 0.35, 3.5)) or ai_lati(1.4) or posto_libero(1.4)
        if p:
            Lr = 2.6; Hr = 1.95; ang = rr.uniform(-0.25, 0.25)
            for s in (-1, 1):
                base = ruota(np.array([[s * Lr / 2, 0, 0]]), "z", ang)[0] + [p[0], p[1], 0]
                for t in (-1, 1):
                    a_ = base + ruota(np.array([[0, t * 0.35, 0]]), "z", ang)[0]; b_ = base + [0, 0, Hr]
                    bm2, ps2 = trave_fra(a_, b_, 0.08, 0.08); W(f"rastrelliera_gamba_{s}_{t}", bm2, 0, posa=ps2)
            for j, (dy, dz) in enumerate(((0.0, Hr), (0.0, Hr - 0.55))):
                a_ = ruota(np.array([[-Lr / 2 - 0.15, dy, dz]]), "z", ang)[0] + [p[0], p[1], 0]; b_ = ruota(np.array([[Lr / 2 + 0.15, dy, dz]]), "z", ang)[0] + [p[0], p[1], 0]
                d = b_ - a_; Lp = float(np.linalg.norm(d))
                W(f"rastrelliera_pertica_{j}", LG.tornio([(0, 0.035), (Lp, 0.032)], 12), 2, posa=lambda P, a_=a_, d=d: ruota(ruota(P, "y", math.pi / 2), "z", math.atan2(d[1], d[0])) + a_, voxel=0.004, lucido=0.4)
            if "pelli_appese_ad_asciugare" in pelli:
                for j in range(int(rr.integers(2, 4))):
                    an = anim_(j + 1); off = (j - 1) * 0.85
                    def drappo(x, y, off=off, ang=ang, p=p):
                        # appesa per la schiena alla pertica alta: x lungo la pertica, y giù dai due lati
                        t = y; zz = np.where(np.abs(t) < 0.05, Hr + 0.035 + 0.01 * np.cos(t / 0.05 * math.pi / 2), Hr + 0.035 - (np.abs(t) - 0.05))
                        yy = np.where(np.abs(t) < 0.05, t * 0.8, np.sign(t) * (0.04 + 0.02 * np.tanh((np.abs(t) - 0.05) * 3)))
                        zz = np.maximum(zz, 0.03)
                        loc = np.stack([off + x * 0.6, yy + 0.01 * np.sin(x * 11), zz], -1)
                        return ruota(loc.reshape(-1, 3), "z", ang).reshape(loc.shape) + [p[0], p[1], 0.0]
                    pelle(f"pelle_appesa_{j}", an, "conciata" if rr.random() < 0.7 else "calcinata", drappo, SEME + 450 + j)
    if "mucchio_di_corteccia" in attorno:
        p = ai_lati(0.8) or posto_libero(0.8)
        if p:
            # corteccia di quercia a pezzi (esterno grigio rugoso, dentro rosso-bruno) sopra un cumulo di corteccia macinata
            bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1.0)
            solido(LG, "corteccia_macinata", bm, 0, lambda P, N, k: np.repeat(SC_(TINTE["corteccia_dentro"])[None], len(P), 0) * (0.75 + 0.25 * (LG.rumore(P, 90, 16, 3) > 0))[:, None],
                   m_terra, posa=posa_rt(rr.uniform(0, 6), (p[0], p[1], 0.0)), locale=lambda P, N: P * [0.75, 0.6, 0.32] + N * (0.015 * LG.rumore(P, 7, 12, 4))[:, None])
            g = np.random.default_rng(SEME + 460); sh = []
            for k in range(int(g.integers(90, 140))):
                u, v_ = g.uniform(-1, 1), g.uniform(-1, 1)
                if u * u + v_ * v_ > 1: continue
                z = 0.32 * math.sqrt(1 - u * u - v_ * v_); L_ = g.uniform(0.15, 0.4); Wd = g.uniform(0.05, 0.1)
                bm = LG.prisma([(-L_ / 2, -Wd / 2), (L_ / 2, -Wd / 2 * g.uniform(0.6, 1)), (L_ / 2, Wd / 2 * g.uniform(0.6, 1)), (-L_ / 2, Wd / 2)], -0.006, 0.006); curv = g.uniform(6, 14)
                sh.append(solido(LG, f"corteccia_{k}", bm, 0, lambda P, N, kk, k=k: np.where((N[:, 2] > 0)[:, None], SC_(TINTE["corteccia_fuori"]) * (0.8 + 0.2 * (np.sin(P[:, 0] * 160 + LG.rumore(P, 20, 9, k) * 3) > 0))[:, None], SC_(TINTE["corteccia_dentro"])),
                                 m_fibra, posa=posa_rt(g.uniform(0, 6), (p[0] + 0.75 * u, p[1] + 0.6 * v_, z + 0.005), ang_x=g.normal(0, 0.4)),
                                 locale=lambda P, N, curv=curv: np.c_[P[:, 0], P[:, 1], P[:, 2] - curv * P[:, 1] ** 2 / 2] + N * (0.002 * np.sin(P[:, 0] * 160))[:, None]))
            unisci_maglie(sh, "pezzi_di_corteccia")
    if "botti_di_calce" in attorno:
        p = ai_lati(0.9) or posto_libero(0.9, yr=(ymax_v + 0.3, 3.5))
        if p:
            for j in range(int(rr.integers(2, 4))):
                bx, by = p[0] + (j - 1) * 0.62, p[1] + rr.normal(0, 0.08); rB = 0.27; hB = 0.75
                for i_, bm in enumerate(doghe(bx, by, rB * 0.88, rB * 0.88, hB, 16, SEME + 470 + j, spess=0.022, rigonfia=0.04)):
                    # calce colata dall'orlo e ditate bianche, non tutta la botte imbiancata
                    W(f"botte_calce_{j}_doga_{i_}", bm, 2, voxel=0.005, extra=lambda P, N, c, hB=hB, bx=bx, by=by, j=j: mix(c, np.clip(
                        smooth(hB - 0.04 - 0.35 * (0.5 + 0.5 * np.sin(np.arctan2(P[:, 1] - by, P[:, 0] - bx) * 7 + j * 2.1)) ** 3, hB - 0.02, P[:, 2]) * 0.85
                        , 0, 1), SC_(TINTE["calce_secca"])))
                for zz in (0.08, hB * 0.3, hB * 0.7, hB - 0.08):
                    r_ = rB * 0.88 + 0.04 * math.sin(math.pi * zz / hB) + 0.006
                    ferro(f"botte_calce_{j}_cerchio_{zz:.2f}", tubo([[bx + r_ * math.cos(a), by + r_ * math.sin(a), zz] for a in np.linspace(0, 2 * math.pi, 41)], 0.006, 5))
                bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=36, radius=rB * 0.88 - 0.025)
                solido(LG, f"botte_calce_{j}_calce", bm, 0, lambda P, N, k: np.repeat(SC_(TINTE["calce_secca"])[None], len(P), 0) * (0.9 + 0.1 * LG.rumore(P, 40, 12, 5))[:, None], m_calce, posa=posa_rt(0, (bx, by, hB - 0.06)))
    if "pertiche_a_uncino" in attorno:
        # pertiche col gancio di ferro per tirar su le pelli: una di traverso su una vasca, una a terra
        v = VASCHE[int(rr.integers(len(VASCHE)))]; Lp = 2.4
        zt = (0.16 if tipo == "fosse_interrate_in_fila" else (0.74 if tipo == "vasche_in_muratura" else v["ax"] * 1.45 + 0.04))
        a0 = np.array([v["x"] - Lp / 2, v["y"] + 0.1, zt]); ang = rr.normal(0, 0.15)
        ps = lambda P: ruota(ruota(P, "y", math.pi / 2), "z", ang) + a0
        W("pertica_uncino_1", LG.tornio([(0, 0.022), (Lp, 0.019)], 10), 2, posa=ps, voxel=0.004, lucido=0.6, umido=0.6)
        ferro("pertica_uncino_1_gancio", tubo([[0, 0, Lp - 0.05], [0, 0, Lp + 0.12], [0.03, 0, Lp + 0.17], [0.07, 0, Lp + 0.13]], 0.007, 6), posa=ps)
        p = posto_libero(1.2, yr=(-5.2, ymin_v - 0.3))
        if p:
            a = rr.uniform(0, 6.28)
            W("pertica_uncino_2", LG.tornio([(0, 0.022), (2.2, 0.019)], 10), 2, posa=posa_rt(a, (p[0], p[1], 0.022), ang_y=math.pi / 2), voxel=0.004, lucido=0.6)
            ferro("pertica_uncino_2_gancio", tubo([[2.15, 0, 0], [2.32, 0, 0], [2.37, 0.03, 0], [2.33, 0.07, 0]], 0.007, 6), posa=posa_rt(a, (p[0], p[1], 0.022)))
    if "canaletta_d_acqua" in attorno:
        # canaletta di tavole a U che arriva da dietro (dal torrente o dalla gora), in leggera pendenza, su cavalletti,
        # e versa con un getto nella vasca del rinverdimento (o in quella più vicina): così la legge chi guarda
        vv_ = [v for v in VASCHE if v["cont"] == "acqua_del_rinverdimento"] or VASCHE
        vt = max(vv_, key=lambda v: v["y"])
        z_orlo = {"fosse_interrate_in_fila": 0.1, "vasche_in_muratura": 0.75}.get(tipo, vt.get("hT", 1.0) + 0.02)
        a_ = np.array([vt["x"] + rr.normal(0, 0.1), 3.7, z_orlo + 0.55]); b_ = np.array([vt["x"], vt["y"] + vt["ay"] * 0.25, z_orlo + 0.3])
        d_ = b_ - a_; Lc = float(np.linalg.norm(d_)); u_ = d_ / Lc; px = np.array([-u_[1], u_[0], 0.0]); px /= np.linalg.norm(px)
        bm2, ps2 = trave_fra(a_, b_, 0.28, 0.03); W("canaletta_fondo", bm2, 0, posa=ps2, umido=1.0, voxel=0.004)
        for s_ in (-1, 1):
            o_ = px * s_ * 0.13 + [0, 0, 0.07]
            bm2, ps2 = trave_fra(a_ + o_, b_ + o_, 0.025, 0.15); W(f"canaletta_sponda_{s_}", bm2, 0, posa=ps2, umido=1.0, voxel=0.004)
        # acqua nella canaletta: nastro con increspature longitudinali
        bm = bmesh.new(); nl, nw = 60, 6; vs = {}
        for i in range(nl + 1):
            for j in range(nw + 1):
                t = i / nl; w = (j / nw - 0.5) * 0.23
                q = a_ + d_ * t + px * w + [0, 0, 0.035 + 0.004 * math.sin(t * 90 + j)]
                vs[i, j] = bm.verts.new(tuple(q))
        for i in range(nl):
            for j in range(nw): bm.faces.new((vs[i, j], vs[i + 1, j], vs[i + 1, j + 1], vs[i, j + 1]))
        acqua_c = LIQ["acqua_del_rinverdimento"] * 1.25
        solido(LG, "canaletta_acqua", bm, 0, lambda P, N, k: np.repeat(acqua_c[None], len(P), 0) * (1 + 0.12 * np.sin(P[:, 1] * 60))[:, None], m_liquido)
        # getto che cade nella vasca e anello di schiuma dove batte
        zl_ = vt["z_liq"]; gp = [b_ + u_ * (0.03 + 0.12 * t) + [0, 0, 0.04 - (0.04 - (zl_ - b_[2])) * t ** 1.6] for t in np.linspace(0, 1, 10)]
        solido(LG, "getto_d_acqua", tubo(gp, [0.03 - 0.008 * t for t in np.linspace(0, 1, 10)], 10), 0,
               lambda P, N, k: np.repeat((acqua_c * 1.35)[None], len(P), 0) * (1 + 0.15 * np.sin(P[:, 2] * 80))[:, None], m_liquido)
        bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=24, radius=0.14)
        solido(LG, "schiuma_del_getto", bm, 0, lambda P, N, k: np.repeat(SC_(TINTE["schiuma"])[None], len(P), 0) * (0.9 + 0.2 * LG.rumore(P, 70, 12, 9))[:, None], m_calce,
               posa=posa_rt(0, (gp[-1][0], gp[-1][1], zl_ + 0.004)))
        for t in np.arange(0.12, 0.82, 0.32):
            c_ = a_ + d_ * t; zb_ = c_[2] - 0.02; yb_ = c_[1]
            if tipo == "fosse_interrate_in_fila" and vt["y"] - vt["ay"] - 0.2 < yb_ < vt["y"] + vt["ay"] + 0.2: continue
            for s_ in (-1, 1):
                bm2, ps2 = trave_fra((c_[0] + s_ * 0.32, yb_, 0.0), (c_[0], yb_, zb_), 0.05, 0.05); W(f"canaletta_cavalletto_{t:.2f}_{s_}", bm2, 0, posa=ps2)
            bm2, ps2 = trave_fra((c_[0] - 0.25, yb_, zb_ - 0.02), (c_[0] + 0.25, yb_, zb_ - 0.02), 0.05, 0.05); W(f"canaletta_traverso_{t:.2f}", bm2, 0, posa=ps2)
    if "carniccio_e_peli_di_scarto" in attorno:
        p = posto_libero(0.5, yr=(-5.0, ymin_v - 0.3))
        if p:
            g = np.random.default_rng(SEME + 490); car, pel = [], []
            for k in range(int(g.integers(40, 70))):
                d = 0.4 * math.sqrt(g.random()); a = g.uniform(0, 6.28); z = 0.12 * (1 - d / 0.4) * g.random()
                bm = sasso(g.uniform(0.02, 0.06), SEME + 491 + k, (1.8, 1.0, 0.45), sub=2)
                if g.random() < 0.55:
                    car.append(solido(LG, f"carniccio_{k}", bm, 0, lambda P, N, kk: np.repeat(SC_(TINTE["carniccio"])[None], len(P), 0) * (0.85 + 0.2 * LG.rumore(P, 50, 12, 6))[:, None], m_pelle,
                                      posa=posa_rt(g.uniform(0, 6), (p[0] + d * math.cos(a), p[1] + d * math.sin(a), z))))
                else:
                    pel.append(solido(LG, f"peli_{k}", bm, 0, lambda P, N, kk: np.repeat(SC_(TINTE["pelo_bruno"] if animale == "bovino" else TINTE["pelo_pecora"])[None], len(P), 0) * (0.8 + 0.2 * (LG.rumore(P, 220, 16, 7) > 0))[:, None], m_fibra,
                                      posa=posa_rt(g.uniform(0, 6), (p[0] + d * math.cos(a), p[1] + d * math.sin(a), z)), locale=lambda P, N: P + N * (0.004 * LG.rumore(P, 160, 14, 8))[:, None]))
            unisci_maglie(car, "carniccio"); unisci_maglie(pel, "peli_di_scarto")

    # ------------------------------------------------------------------ salva e registra
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "conceria.blend"))
    REG = json.load(open(os.path.join(CARTELLA_REGOLE, "conceria.json"), encoding="utf-8")); GR = REG["variabili"]["gruppi"]
    valori = {"tipo": tipo, "rivestimento": rivest, "bordo": bordo, "contenuti": contenuti, "pelli": pelli or ["nessuna"], "segni": segni or ["nessuno"],
              "attorno": attorno or ["niente"], "essenza": legno_m, "animale": animale}
    PREF = {"cavalletto_per_scarnare": "cavalletto_scarnare", "rastrelliera_ad_asciugare": "rastrelliera_", "mucchio_di_corteccia": "corteccia_macinata",
            "botti_di_calce": "botte_calce", "pertiche_a_uncino": "pertica_uncino", "canaletta_d_acqua": "canaletta_fondo",
            "carniccio_e_peli_di_scarto": ("carniccio", "peli_di_scarto"), "pelli_appese_ad_asciugare": "pelle_appesa_"}
    nomi_ = [o.name for o in bpy.data.objects]
    def mancano(lista):
        return [x for x in lista if x in PREF and not any(n.startswith(PREF[x] if isinstance(PREF[x], str) else PREF[x]) for n in nomi_)]
    def voce(nome, v):
        st = "costruito"
        if nome in ("attorno", "pelli") and isinstance(v, list) and mancano(v):
            st = "costruito in parte (" + ", ".join(x + ": non costruito, manca lo spazio" for x in mancano(v)) + ")"
        if nome == "bordo" and tipo != "fosse_interrate_in_fila": st = "non si applica (tini e vasche murate hanno il loro orlo)"
        if nome == "rivestimento" and tipo == "tini_di_legno_fuori_terra": st = "non si applica (il tino è di doghe)"
        if nome == "pelli" and "pelli_appese_ad_asciugare" in pelli and "rastrelliera_ad_asciugare" not in attorno: st = "costruito in parte (pelli appese: manca la rastrelliera)"
        return {"variabile": GR[nome], "valore": v, "stato": st}
    R.registro["variabili"] = {k: voce(k, v) for k, v in valori.items() if k in GR}
    R.registro["scelte"].update(valori)
    t_ = lambda s: (s or "").replace("_", " ")
    righe = [f"{t_(tipo)} · {NV} vasche da {LV:.2f} m · " + (f"{t_(rivest)} · bordo {t_(bordo)}" if tipo == "fosse_interrate_in_fila" else t_(rivest)),
             "stadi: " + ", ".join(t_(c) for c in contenuti) + f" · pelli di {t_(animale)}",
             ", ".join(t_(x) for x in pelli), ", ".join(t_(x) for x in attorno[:4])]
    ING = [10.0, 9.2, 2.2]
    AG = aggancio(ING, "terreno", lavoro=1.5, vasche={"x0": round(xmin_v, 3), "x1": round(xmax_v, 3), "y0": round(ymin_v, 3), "y1": round(ymax_v, 3)},
                  nota="all'aperto, vicino all'acqua e fuori dall'abitato; una tettoia, se c'è, la mette il thread degli edifici speciali", vista_azimut=30.0)
    json.dump({"seme": SEME, "tipo": tipo, "regole": R.registro, "avvisi": list(R.avvisi), "righe_pezzo": [x for x in righe if x.strip(" ·")],
               "ingombro_m": ING, "aggancio": AG},
              open(os.path.join(OUT, "conceria.json"), "w"), indent=1, ensure_ascii=False, default=float)
    print("CONCERIA OK", tipo, rivest, bordo, NV, contenuti, pelli, segni, attorno, animale)
