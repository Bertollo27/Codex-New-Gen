# Fornace del vasaio all'aperto, a tiraggio verticale (impianto dei mestieri, villaggio medievale, 25/12).
# Uso a sé:  python3 fornace.py SEME CARTELLA      (SCHEDE='{"tipo":"tonda_a_una_bocca","momento":"in_cottura","lusso":0.3}')
#   -> CARTELLA/fornace.blend + fornace.json (registro: scelte, misure, variabili con stato, righe dell'etichetta, aggancio)
# Struttura minima nel codice (Piccolpasso 1557; fornaci medievali scavate, Musty 1974): sotto la camera del fuoco con la
# bocca (prefurnio) che si apre in una fossa, sopra la camera dei vasi separata dal piano forato; pianta tonda con una bocca,
# ovale con due bocche opposte, o camera scavata in una scarpata con il muro di contenimento e la bocca ad arco. Copertura:
# cupola fissa con gli sfiatatoi e il portello di carico (murato con mattoni e fango quando è carica), copertura provvisoria
# di cocci e argilla rifatta a ogni cottura (a metà quando la carica è pronta), o bocca di sopra aperta.
# Variabili dalla scheda ricerca-reale/schede-variabili/fornace_vasaio.json; tinte in regole/materiali/tinte/fornace.json.
# Coordinate comuni agli impianti: chi guarda sta a y<0, z=0 il terreno; la bocca principale guarda verso -y.
# Il fumo non si fa: il .glb non porta i volumi (limite scritto nel registro).
import math, os, sys, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from muro import lin, smooth, vrum
from mestieri_comune import (Scelte, Murature, materiale_vertici, solido, ruota, posa_rt, tubo, unisci_maglie,
                             aggancio, trave, trave_fra, colora, sasso, giro_bm, vaso_bm, annerisci)

if __name__ == "__main__":
    import legno as LG
    import bpy, bmesh
    from schede import RegoleSchede
    from regole import CARTELLA_REGOLE
    from porta import lastra
    from finestra import piazza
    SEME, OUT = int(sys.argv[-2]), sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
    _sc = json.loads(os.environ.get("SCHEDE", "{}") or "{}")
    R = RegoleSchede("fornace", SEME, lusso=_sc.get("lusso"))
    st_ = (R.usate.get("stato") or {}).get("id", "stato.usato").split(".")[-1]
    ctx = {"V-LUS": R.scale.get("V-LUS"), "V-REG": "centro_europea", "V-EPO": "basso_medioevo", "V-INS": "villaggio",
           "V-STA": st_ if st_ in ("nuovo", "usato", "vecchio", "logoro", "rotto", "in_rovina", "rudere") else "usato", "V-ABB": "abitato",
           **json.loads(os.environ.get("CONTESTO", "{}") or "{}")}
    S = Scelte(R, "fornace_vasaio", ctx)
    TINTE = json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", "tinte", "fornace.json"), encoding="utf-8"))["colori"]
    TINTE = {k.replace("fornace_", "", 1): v for k, v in TINTE.items()}
    ETA = R.cursori.get("eta", 1.0)
    rr = np.random.default_rng(SEME + 97)
    SC_ = lambda c: lin(np.asarray(c, float))
    def mix(c, m, col):
        m = np.clip(np.asarray(m, float), 0, 1)[..., None]; return c * (1 - m) + np.broadcast_to(col, c.shape) * m

    # ------------------------------------------------------------------ scelte
    tipo = S.una("tipo", "forma_base", "tipo")
    momento = S.una("momento", "sopra_addosso", "momento")
    cop_ok = ["cupola_fissa_con_sfiatatoi", "copertura_provvisoria_di_cocci_e_argilla"] if momento in ("in_cottura", "carica_pronta") else ["cupola_fissa_con_sfiatatoi", "aperta"]
    copertura = S.una("copertura", "struttura", "copertura", ammessi=cop_ok)
    parete = S.una("parete", "struttura", "parete")
    prefurnio = S.una("prefurnio", "struttura", "prefurnio")
    fossa = S.una("fossa", "struttura", "fossa")
    segni = S.insieme("segni", "sopra_addosso", "segni")
    attorno = S.insieme("attorno", "attorno", "attorno")
    if momento == "in_cottura" and not ({"fascine_e_legna_minuta", "ciocchi_accatastati"} & set(attorno)): attorno.append("fascine_e_legna_minuta")
    argilla = S.una("argilla", "materiali_finitura_decoro", "argilla")
    legno_m = S.una("legno", "materiali_finitura_decoro", "legno")
    LEGNO = json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", f"legno-{legno_m}.json"), encoding="utf-8"))
    LG.imposta(SEME, R.cursori, materiale=LEGNO)
    DC = S.misura("diametro_camera"); HF = S.misura("altezza_fuori_terra", tipo)
    R.registro["misure"].update({"diametro_camera": round(DC, 3), "altezza_fuori_terra": round(HF, 3)})

    CRUDO = SC_(TINTE[f"crudo_{argilla}"]); COTTO = SC_(TINTE[f"cotto_{argilla}"])
    CARBONE = SC_(TINTE["carbone"]); CENERE = SC_(TINTE["cenere"]); VETRO = SC_(TINTE["vetrificato"])
    m_pietra = materiale_vertici(LG, "pietra", None, ruvido=0.9); m_cotto = materiale_vertici(LG, "cotto", None, ruvido=0.8)
    m_crudo = materiale_vertici(LG, "crudo", None, ruvido=0.95); m_ferro = materiale_vertici(LG, "ferro", None, ruvido=0.55, metallo=0.8)
    m_fibra = materiale_vertici(LG, "fibra", None, ruvido=0.95); m_terra = materiale_vertici(LG, "terra", None, ruvido=0.95)
    m_brace = materiale_vertici(LG, "brace", None, ruvido=0.8, emissione=1.8)
    MU = Murature(R, SEME, ETA)
    TIPO_S = {"argilla_e_pietre": "argilla_e_pietre", "mattoni": "mattoni", "pietra": "pietra_locale"}[parete]
    IN_COTTURA = momento == "in_cottura"

    def W(nome, bm, asse, posa=None, voxel=0.005, spigoli=0.0018, extra=None, lucido=0.0, bruciato=0.0, **k):
        ex0 = extra
        def ex(P, N, c):
            if ex0: c = ex0(P, N, c)
            if lucido: c = mix(c * 0.88, np.full(len(P), 0.35 * lucido), c * 1.18 + 0.015)
            if bruciato: c = annerisci(c, bruciato * smooth(-0.2, 0.6, LG.rumore(P, 6, 12, 41)))
            return c
        return LG.pezzo(nome, bm, voxel, asse, posa=posa, spigoli=spigoli, extra=ex, **k)
    def ferro(nome, bm, posa=None, seme=0):
        c0 = SC_([0.2, 0.19, 0.18]); cr = SC_([0.42, 0.24, 0.12])
        def col(P, N, k):
            c = np.repeat(c0[None], len(P), 0) * (1 + 0.25 * np.clip(-k * 4, 0, 1))[:, None]
            return mix(c, 0.5 * smooth(0.2, 0.9, LG.rumore(P, 30, 12, seme)), cr)
        return solido(LG, nome, bm, 0, col, m_ferro, posa=posa)

    # ------------------------------------------------------------------ misure della fornace
    CY = -2.7 if True else 0
    R0 = DC / 2; T = 0.28 if parete != "mattoni" else 0.24
    if tipo == "scavata_nel_pendio": CY = -1.4                              # la scarpata dietro, il piazzale davanti
    AX, AY = (R0, R0 * 1.35) if tipo == "ovale_a_due_bocche" else (R0, R0)
    ZF = -0.55 if fossa != "piano_a_terra_senza_fossa" else 0.0             # piano della camera del fuoco = fondo della fossa
    ZPF = ZF + 0.62                                                          # piano forato
    if tipo == "scavata_nel_pendio":
        HB = ZPF + 1.0; ZTOP = HB + HF                                       # scarpata e colletto che esce dal terreno
    else:
        HB = 0.0; ZTOP = max(HF, ZPF + 0.55)
    WB = 0.44 if prefurnio != "architrave_di_pietra" else 0.4                # bocca del prefurnio
    HBk = 0.5 if prefurnio != "architrave_di_pietra" else 0.42
    ZR = ZF + HBk - WB / 2                                                   # imposta dell'arco
    Y_FRONTE = CY - (AY + T)                                                 # faccia esterna davanti
    Y_MURO = Y_FRONTE - 0.25 if tipo == "scavata_nel_pendio" else None       # muro di contenimento della scarpata
    BOCCHE = [(-1, Y_MURO if Y_MURO is not None else Y_FRONTE)] + ([(1, CY + AY + T)] if tipo == "ovale_a_due_bocche" else [])

    def arco_z(x):
        """Quota del cielo della bocca alla distanza x dall'asse (arco a tutto sesto o architrave)."""
        if prefurnio == "architrave_di_pietra": return np.where(np.abs(x) < WB / 2, ZF + HBk, -9)
        return np.where(np.abs(x) < WB / 2, ZR + np.sqrt(np.clip((WB / 2) ** 2 - x ** 2, 0, None)), -9)

    # ------------------------------------------------------------------ segni sulle facce (crepe, rattoppi, annerimento, vetrificato)
    def px_m(U):
        return max(float(np.abs(np.diff(U, axis=0)).max()) if U.shape[0] > 1 else 0.01, 1e-3)
    def crepe(U, V, dep, col, seme, n=5, dall_alto=True):
        """Crepe da calore come nelle fornaci vere: linee sottili e spezzate che scendono dall'orlo e si ramificano;
        incavo di 3-4 mm, scure solo nella linea (larghe pochi millimetri), niente aloni."""
        g = np.random.default_rng(seme); du = px_m(U); D = np.full(U.shape, 9.0)
        u0, u1, v1 = U.min(), U.max(), V.max()
        def seg(a, b):
            nonlocal D
            x0, y0 = a; x1, y1 = b; i0 = max(0, int((min(x0, x1) - u0) / du) - 3); i1 = min(U.shape[0], int((max(x0, x1) - u0) / du) + 4)
            if i1 <= i0: return
            Us, Vs = U[i0:i1], V[i0:i1]; dx, dy = x1 - x0, y1 - y0; L2 = dx * dx + dy * dy + 1e-12
            t = np.clip(((Us - x0) * dx + (Vs - y0) * dy) / L2, 0, 1); d = np.hypot(Us - x0 - t * dx, Vs - y0 - t * dy)
            D[i0:i1] = np.minimum(D[i0:i1], d)
        for _ in range(n):
            x = g.uniform(u0 + 0.1, u1 - 0.1); y = v1 if dall_alto else g.uniform(0.2, v1); ang = -math.pi / 2 + g.normal(0, 0.25)
            pts = [(x, y)]; Ltot = g.uniform(0.3, 0.9)
            while Ltot > 0:
                l = g.uniform(0.025, 0.06); ang += g.normal(0, 0.45); ang = float(np.clip(ang, -math.pi * 0.85, -math.pi * 0.15))
                nx, ny = pts[-1][0] + l * math.cos(ang), pts[-1][1] + l * math.sin(ang); seg(pts[-1], (nx, ny)); pts.append((nx, ny)); Ltot -= l
                if g.random() < 0.08:                                          # ramo corto
                    a2 = ang + g.choice([-1, 1]) * g.uniform(0.5, 1.0); p = pts[-1]
                    for _k in range(int(g.integers(2, 5))):
                        q = (p[0] + 0.03 * math.cos(a2), p[1] + 0.03 * math.sin(a2)); seg(p, q); p = q; a2 += g.normal(0, 0.4)
        dep = dep - 0.0035 * smooth(0.004, 0.0, D)
        col = col * (1 - 0.55 * smooth(0.0035, 0.0, D))[..., None] * (1 - 0.1 * smooth(0.008, 0.002, D))[..., None]
        return dep, col
    def rattoppi(U, V, dep, col, seme, n=3):
        """Rattoppi d'argilla fresca spalmati a mano sopra le crepe: chiari, un poco rilevati, orlo netto ma morbido,
        e dentro le strisciate delle dita."""
        g = np.random.default_rng(seme); fresca = CRUDO * 1.08
        for _ in range(n):
            cx, cy = g.uniform(U.min() + 0.2, U.max() - 0.2), g.uniform(0.15, max(0.2, V.max() - 0.15))
            ru, rv = g.uniform(0.08, 0.2), g.uniform(0.06, 0.15); th = np.arctan2((V - cy) / rv, (U - cx) / ru)
            rho = np.hypot((U - cx) / ru, (V - cy) / rv) * (1 + 0.15 * np.sin(th * 3 + g.uniform(0, 6)) + 0.08 * np.sin(th * 7 + g.uniform(0, 6)))
            m = smooth(1.0, 0.85, rho)
            if m.max() <= 0: continue
            a = g.uniform(0, math.pi); dita = 0.5 + 0.5 * np.sin(((U - cx) * math.cos(a) + (V - cy) * math.sin(a)) * 2 * math.pi / 0.025)
            dep = dep + m * (0.004 + 0.0012 * dita)
            col = mix(col, m, fresca * (0.95 + 0.06 * dita)[..., None])
        return dep, col
    def vetrificato(U, V, col, dist, seme):
        """Vetrificazione attorno alla bocca: crosta verde-nera lucida a ridosso dell'arco, che cola in giù a gocce."""
        g = np.random.default_rng(seme)
        band = smooth(0.09, 0.0, dist)
        gocce = smooth(0.6, 0.95, np.sin(U * 2 * math.pi / 0.035 + 4 * vrum(U.shape, 6, seme)) * 0.5 + 0.5) * smooth(0.22, 0.0, dist)
        m = np.clip(band + 0.7 * gocce, 0, 1) * (0.75 + 0.25 * vrum(U.shape, 3, seme + 1))
        glint = (vrum(U.shape, 1, seme + 2) > 1.6) * 0.25
        return mix(col, m, VETRO * (1 + glint)[..., None])
    def annerimento(col, du_m, dz_m, forza):
        """Annerimento sopra la bocca: un ventaglio che si allarga salendo e sfuma (fumo e fiamme che escono), un velo
        continuo che scurisce la trama, più nero appena sopra l'arco."""
        # come nelle foto delle fornaci in uso: nero pieno appena sopra la bocca, poi un ventaglio largo che sale fino in cima
        larg = 0.35 + 0.6 * np.clip(dz_m, 0, None)
        s = (0.55 + 0.45 * smooth(2.6, 0.1, dz_m)) * smooth(larg, larg * 0.15, np.abs(du_m)) * (dz_m > -0.05) * forza * 1.15
        s = s + 0.5 * smooth(0.35, 0.0, dz_m) * smooth(WB * 1.0, WB * 0.5, np.abs(du_m)) * (dz_m > -0.02) * forza
        return annerisci(col, np.clip(s, 0, 0.92))

    # ------------------------------------------------------------------ pareti a pianta di ellisse
    def ellisse_tab(ax, ay, n=2400):
        th = math.pi / 2 + np.linspace(0, 2 * math.pi, n)                   # parte dal retro: la cucitura sta dietro
        x, y = ax * np.cos(th), ay * np.sin(th)
        s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(x), np.diff(y)))])
        return th, s
    def parete_ell(nome, tipo_s, ax, ay, z0, h, seme, dentro=False, ful=0.0, segni_su=False, buco=None, du=0.01):
        """Parete curva su pianta di ellisse (semiassi ax, ay) da z0 alta h. buco(xx, zz, th) -> True dove la parete manca."""
        th_t, s_t = ellisse_tab(ax, ay); Lp = float(s_t[-1])
        U, V, dep, col = MU.superficie(tipo_s, Lp, h, seme, du=du)
        TH = np.interp(U, s_t, th_t); XX = ax * np.cos(TH); YY = ay * np.sin(TH); ZZ = z0 + V
        col = MU.fuliggine(U, V, col, ful, seme + 9)
        if not dentro:                                                       # anni di cotture: la parete si scurisce verso l'alto
            col = annerisci(col, 0.1 + 0.2 * smooth(z0, ZTOP + 0.3, ZZ) * (0.85 + 0.15 * vrum(U.shape, 20, seme + 3)))
        if segni_su and not dentro:
            davanti = np.sin(TH) < 0
            for sb, yb in BOCCHE:
                fronte = (np.sin(TH) * sb > 0)
                dz = ZZ - (ZF + HBk); du_ = XX
                if "annerimento_sopra_la_bocca" in segni:
                    c0 = col.copy(); col = np.where(fronte[..., None], annerimento(col, du_, dz, 0.85), col)
                    if os.environ.get("FDEBUG"): print("ANNER", nome, float(np.abs(col - c0).max()), int(fronte.sum()), float(dz.min()), float(dz.max()), float(np.abs(du_).min()), col.shape, U.shape)
                if "vetrificazione_attorno_alla_bocca" in segni:
                    dist = np.hypot(np.maximum(np.abs(XX) - WB / 2, 0), np.maximum(ZZ - arco_z(XX), 0))
                    dist = np.where(np.abs(XX) < WB / 2, np.abs(ZZ - arco_z(XX)), np.hypot(np.abs(XX) - WB / 2, np.maximum(ZZ - ZR, 0)))
                    col = np.where(fronte[..., None], vetrificato(U, V, col, dist, seme + 13), col)
            if "crepe_da_calore" in segni: dep, col = crepe(U, V, dep, col, seme + 17, n=int(rr.integers(4, 8)))
            if "rattoppi_d_argilla" in segni: dep, col = rattoppi(U, V, dep, col, seme + 19, n=int(rr.integers(2, 4)))
        mk = None if buco is None else ~buco(XX, ZZ, TH)
        sgn = -1.0 if dentro else 1.0
        def posa(U_, V_, d):
            th = np.interp(U_, s_t, th_t); nx, ny = np.cos(th) / ax, np.sin(th) / ay; nn = np.hypot(nx, ny); nx, ny = nx / nn, ny / nn
            return np.stack([ax * np.cos(th) + sgn * d * nx, CY + ay * np.sin(th) + sgn * d * ny, z0 + V_], -1)
        return lastra(nome, U, V, dep, col, posa, 0.2, maschera=mk, ruvido=0.88)
    def corona(nome, tipo_s, ax0, ay0, ax1, ay1, z, seme, du=0.01):
        """Orlo piano fra due ellissi (cima della parete)."""
        th_t, s_t = ellisse_tab((ax0 + ax1) / 2, (ay0 + ay1) / 2); Lp = float(s_t[-1]); Wd = max(ax1 - ax0, ay1 - ay0)
        U, V, dep, col = MU.superficie(tipo_s, Lp, Wd, seme, du=du)
        if IN_COTTURA or momento == "appena_sfornata" or True:
            col = annerisci(col, 0.25 * smooth(Wd, 0, V))                    # l'orlo verso dentro più scuro (fumo che esce)
        def posa(U_, V_, d):
            th = np.interp(U_, s_t, th_t); t = (V_ / Wd)
            ax_ = ax1 + (ax0 - ax1) * t; ay_ = ay1 + (ay0 - ay1) * t
            return np.stack([ax_ * np.cos(th), CY + ay_ * np.sin(th), z + d], -1)
        return lastra(nome, U, V, dep, col, posa, 0.2, ruvido=0.88)
    def calotta(nome, tipo_s, ax, ay, z0, h, seme, cima=0.0, buchi=(), porta=None, meta=None, ful=0.0, extra=None, du=0.01):
        """Calotta su pianta di ellisse; trama stesa a buccia d'arancia (come Murature.cupola). cima: raggio del foro in alto;
        buchi: [(angolo, quota relativa 0-1, raggio_m)] sfiatatoi; porta: (angolo, mezza larghezza m, alta m);
        meta: (angolo, mezza ampiezza rad) parte che manca (copertura fatta a metà)."""
        r = max(ax, ay); Lu = 2 * math.pi * r; Lv = math.pi / 2 * max(r, h)
        U, V, dep, col = MU.superficie(tipo_s, Lu, Lv, seme, du)
        col = MU.fuliggine(U, V, col, ful, seme + 9)
        t = V / Lv * (math.pi / 2); ct = np.maximum(np.cos(t), 1e-3); a = -math.pi / 2 + (U - Lu / 2) / (r * ct)
        X = ax * ct * np.cos(a); Y = ay * ct * np.sin(a); Z = h * np.sin(t)
        if extra: dep, col = extra(U, V, dep, col, X, Y, Z)
        m = np.abs(U - Lu / 2) <= math.pi * r * ct + du
        if cima: m &= np.hypot(X / ax * r, Y / ay * r) > cima
        for (ab, zr, rb) in buchi:
            cb = math.cos(zr * math.pi / 2); xb, yb, zb = ax * cb * math.cos(ab), ay * cb * math.sin(ab), h * math.sin(zr * math.pi / 2)
            m &= np.sqrt((X - xb) ** 2 + (Y - yb) ** 2 + (Z - zb) ** 2) > rb
        if porta:
            ab, wb, hb = porta; da = np.angle(np.exp(1j * (a - ab)))
            m &= ~((np.abs(da) * r < wb) & (Z < hb))
        if meta:
            ab, wa = meta; m &= ~(np.abs(np.angle(np.exp(1j * (a - ab)))) < wa + 0.15 * np.sin(t * 9))
        def posa(U_, V_, d):
            t_ = V_ / Lv * (math.pi / 2); c_ = np.maximum(np.cos(t_), 1e-3); a_ = -math.pi / 2 + np.clip((U_ - Lu / 2) / (r * c_), -math.pi, math.pi)
            return np.stack([(ax + d) * c_ * np.cos(a_), CY + (ay + d) * c_ * np.sin(a_), z0 + (h + d) * np.sin(t_)], -1)
        return lastra(nome, U, V, dep, col, posa, 0.2, maschera=m, ruvido=0.88), (X, Y, Z)

    # ================================================================== CORPO DELLA FORNACE
    def buco_bocche(XX, ZZ, TH, porta_th=None):
        b = np.zeros(XX.shape, bool)
        for sb, _ in BOCCHE:
            b |= (np.sin(TH) * sb > 0) & (ZZ < arco_z(XX)) & (np.abs(XX) < WB / 2)
        if porta_th is not None:
            da = np.angle(np.exp(1j * (TH - porta_th))); b |= (np.abs(da) * max(AX, AY) < 0.28) & (ZZ > ZPF + 0.05) & (ZZ < ZPF + 0.85)
        return b
    PORTA_TH = 0.0 if copertura == "cupola_fissa_con_sfiatatoi" else None          # portello di carico sul fianco destro (+x)
    PORTA_APERTA = PORTA_TH is not None and momento in ("appena_sfornata", "fredda_e_vuota")
    z_est0 = ZF if tipo != "scavata_nel_pendio" else HB - 0.05                     # la parete esterna esce dal terreno (o dalla scarpata)
    parete_ell("parete_fuori", TIPO_S, AX + T, AY + T, z_est0, ZTOP - z_est0, SEME + 1, segni_su=tipo != "scavata_nel_pendio",
               buco=lambda XX, ZZ, TH: buco_bocche(XX, ZZ, TH, PORTA_TH if PORTA_APERTA else None))
    if PORTA_TH is not None and not PORTA_APERTA:                                 # portello murato: mattoni crudi a secco e fango sopra
        hb_ = 0.8; th_ = PORTA_TH; wx = 0.56
        U, V, dep, col = MU.superficie("mattoni", wx, hb_, SEME + 21, du=0.008)
        col = mix(col, 0.55 + 0.25 * vrum(U.shape, 12, SEME + 22), CRUDO * 0.95); dep = dep + 0.004
        lastra("portello_murato", U, V, dep, col, piazza((AX + T + 0.012, CY + wx / 2, ZPF + 0.05), (0, -1, 0), (0, 0, 1), (1, 0, 0)), 0.2, ruvido=0.92)
    parete_ell("parete_dentro", TIPO_S if parete != "argilla_e_pietre" else "argilla", AX, AY, ZPF, ZTOP - ZPF, SEME + 2, dentro=True,
               ful=0.75 if momento != "fredda_e_vuota" or True else 0.5, buco=(lambda XX, ZZ, TH: buco_bocche(XX, ZZ, TH, PORTA_TH)) if PORTA_APERTA else None)
    if copertura != "cupola_fissa_con_sfiatatoi":
        corona("orlo_di_sopra", TIPO_S, AX, AY, AX + T, AY + T, ZTOP, SEME + 3)
    if PORTA_APERTA:                                                               # spalle e cielo del portello nello spessore del muro
        for s in (-1, 1):
            MU.faccia_piana(f"portello_spalla_{s}", TIPO_S, (AX - 0.02, CY + s * 0.28, ZPF + 0.05), (1, 0, 0), (0, 0, 1), (0, -s, 0), T + 0.05, 0.8, SEME + 24 + s, ful=0.4)
        MU.faccia_piana("portello_cielo", TIPO_S, (AX - 0.02, CY - 0.28, ZPF + 0.85), (1, 0, 0), (0, 1, 0), (0, 0, -1), T + 0.05, 0.56, SEME + 26, ful=0.6)
        W("portello_architrave", trave(T + 0.12, 0.7, 0.12, centrata=True), 0, posa=posa_rt(0, (AX + T / 2, CY, ZPF + 0.91)), bruciato=0.5)
        # mattoni del portello smurati, a mucchio accanto
        g = np.random.default_rng(SEME + 27)
        for k in range(int(g.integers(14, 22))):
            W(f"mattone_smurato_{k}", trave(0.25, 0.12, 0.06, centrata=True), 0, voxel=0.006, spigoli=0.006,
              posa=posa_rt(g.uniform(0, 6.28), (AX + T + 0.5 + g.normal(0, 0.15), CY - 0.6 + g.normal(0, 0.18), 0.03 + 0.06 * (k % 3)), ang_x=g.normal(0, 0.2)),
              extra=lambda P, N, c: mix(c * 0 + CRUDO * 0.9, 0.3 * smooth(0, 1, LG.rumore(P, 20, 12, 5)), COTTO))

    # ------------------------------------------------------------------ prefurnio: canale, arco, fossa
    def arco_conci(nome, cx, y0, verso):
        """Conci dell'arco sulla faccia esterna (pietra o mattoni di coltello) o architrave con due stipiti."""
        dep_ = 0.26; yb = y0 + (-0.03 if verso < 0 else 0.03)            # sporgono 3 cm, il resto dentro il muro
        def pos_pr(P):                                                  # prisma (x, zarco) estruso lungo y verso l'interno
            Q = ruota(P, "x", math.pi / 2)                              # z dell'estrusione -> -y
            if verso < 0: Q = Q * [1, -1, 1]                            # bocca davanti: dentro è verso +y
            return Q + [cx, yb, 0.0]
        if prefurnio == "architrave_di_pietra":
            pid = lambda P, N, k, s=0: np.repeat(SC_(MU.PI["tinte"][0])[None], len(P), 0) * (0.82 + 0.18 * LG.rumore(P, 14, 12, s))[:, None]
            bm = LG.prisma([(-WB / 2 - 0.2, ZF + HBk), (WB / 2 + 0.2, ZF + HBk), (WB / 2 + 0.22, ZF + HBk + 0.2), (-WB / 2 - 0.18, ZF + HBk + 0.19)], 0, dep_)
            solido(LG, f"{nome}_architrave", bm, 0.006, lambda P, N, k: annerisci(pid(P, N, k, 3), 0.5 * smooth(ZF + HBk + 0.12, ZF + HBk, P[:, 2] * 0 + P[:, 1])), m_pietra, posa=pos_pr, spigoli=0.006, seme=SEME + 31)
            for s in (-1, 1):
                bm = LG.prisma([(s * WB / 2, ZF), (s * (WB / 2 + 0.16), ZF), (s * (WB / 2 + 0.15), ZF + HBk), (s * WB / 2, ZF + HBk)], 0, dep_)
                solido(LG, f"{nome}_stipite_{s}", bm, 0.006, lambda P, N, k, s=s: pid(P, N, k, 4 + s), m_pietra, posa=pos_pr, spigoli=0.006, seme=SEME + 32 + s)
            return
        mattoni = prefurnio == "arco_di_mattoni"
        r1 = WB / 2; r2 = r1 + (0.13 if mattoni else 0.2); n = 13 if mattoni else int(rr.integers(7, 10))
        tinta = SC_(TINTE["mattone"]) if mattoni else SC_(MU.PI["tinte"][0])
        for k in range(n):
            a0 = math.pi * k / n + 0.006; a1 = math.pi * (k + 1) / n - 0.006
            j = np.linspace(a0, a1, 5)
            pts = [(r1 * math.cos(a), ZR + r1 * math.sin(a)) for a in j] + [(r2 * math.cos(a), ZR + r2 * math.sin(a)) for a in j[::-1]]
            bm = LG.prisma(pts, 0, dep_)
            tk = 0.85 + 0.25 * ((k * 37) % 7) / 7
            solido(LG, f"{nome}_concio_{k}", bm, 0.006, lambda P, N, kk, tk=tk, k=k: annerisci(np.repeat((tinta * tk)[None], len(P), 0) * (0.85 + 0.15 * LG.rumore(P, 16, 12, k))[:, None],
                                                                                              0.35 * smooth(ZR + r2 + 0.05, ZR + r1 * 0.5, P[:, 2]) * ("annerimento_sopra_la_bocca" in segni)),
                   m_pietra, posa=pos_pr, spigoli=0.004 if mattoni else 0.008, seme=SEME + 40 + k)
        for s in (-1, 1):                                                 # piedritti fino all'imposta
            zz = ZF; i = 0
            while zz < ZR - 0.01:
                hh = min(0.075 if mattoni else rr.uniform(0.14, 0.22), ZR - zz)
                bm = LG.prisma([(s * r1, zz + 0.004), (s * (r1 + (0.24 if (mattoni and i % 2) else 0.13 if mattoni else 0.2)), zz + 0.004), (s * (r1 + (0.24 if (mattoni and i % 2) else 0.13 if mattoni else 0.2)), zz + hh - 0.004), (s * r1, zz + hh - 0.004)], 0, dep_)
                solido(LG, f"{nome}_piedritto_{s}_{i}", bm, 0.006, lambda P, N, kk, i=i: np.repeat((tinta * (0.88 + 0.08 * (i % 3)))[None], len(P), 0) * (0.85 + 0.15 * LG.rumore(P, 16, 12, i))[:, None],
                       m_pietra, posa=pos_pr, spigoli=0.004, seme=SEME + 60 + i + 10 * s)
                zz += hh; i += 1
    def canale(nome, cx, y_out, y_in):
        """Canale del prefurnio dentro lo spessore: spalle, cielo ad arco (o piano), fondo di cenere, fondo nero."""
        Lc = abs(y_in - y_out); ys = min(y_out, y_in); tipo_c = "mattoni" if prefurnio == "arco_di_mattoni" else ("pietra_locale" if parete != "mattoni" else "mattoni")
        for s in (-1, 1):
            MU.faccia_piana(f"{nome}_spalla_{s}", tipo_c, (cx + s * WB / 2, ys if s > 0 else ys + Lc, ZF), (0, 1, 0) if s > 0 else (0, -1, 0), (0, 0, 1), (-s, 0, 0), Lc, ZR - ZF + 0.01, SEME + 70 + s, ful=0.85)
        if prefurnio == "architrave_di_pietra":
            MU.faccia_piana(f"{nome}_cielo", "lastra_pietra", (cx - WB / 2, ys, ZF + HBk), (1, 0, 0), (0, 1, 0), (0, 0, -1), WB, Lc, SEME + 72, ful=0.9)
        else:
            rv = WB / 2; La = math.pi * rv
            U, V, dep, col = MU.superficie(tipo_c, La, Lc, SEME + 73, du=0.008)
            col = annerisci(col, np.full(U.shape, 0.8))
            def posa(U_, V_, d):
                a = U_ / rv; return np.stack([cx + (rv - d) * np.cos(a), ys + V_, ZR + (rv - d) * np.sin(a)], -1)
            lastra(f"{nome}_cielo", U, V, dep, col, posa, 0.2, ruvido=0.9)
        # fondo: cenere chiara sopra, nero più dentro
        U, V, dep, col = MU.superficie("terra", WB, Lc, SEME + 74, du=0.008)
        dentro_ = smooth(0, Lc, V if y_in > y_out else Lc - V)
        col = mix(annerisci(col, np.full(U.shape, 0.7)), (0.6 - 0.4 * dentro_) * (IN_COTTURA * 0.4 + 0.6), CENERE)
        lastra(f"{nome}_fondo", U, V, dep, col, piazza((cx - WB / 2, ys, ZF + 0.004), (1, 0, 0), (0, 1, 0), (0, 0, 1)), 0.2, ruvido=0.95)
        yb = y_in
        MU.faccia_piana(f"{nome}_fondo_nero", "terra", (cx + WB / 2, yb, ZF), (-1, 0, 0), (0, 0, 1), (0, -1 if y_in > y_out else 1, 0), WB, HBk, SEME + 75,
                        extra=lambda U, V, d, c: (d, annerisci(c, np.full(U.shape, 0.92))))

    def fossa_davanti(nome, sb, y_fac):
        """Fossa davanti alla bocca: pareti di pietre o di terra, fondo battuto con cenere, due gradini per scendere."""
        PW, PL = 1.3, 1.35; tf = "pietra_locale" if fossa == "fossa_rivestita_di_pietre" else "terra"
        y_lim = y_fac + sb * PL                       # sb=-1: la fossa sta a y < y_fac
        # fin dove le pareti laterali arrivano sotto la curva della fornace
        if tipo != "scavata_nel_pendio":
            yc = CY + sb * (AY + T) * math.sqrt(max(1 - (PW / 2 / (AX + T)) ** 2, 0.05))
        else:
            yc = y_fac
        y0, y1 = sorted((y_lim, yc))
        for s in (-1, 1):
            MU.faccia_piana(f"{nome}_lato_{s}", tf, (s * PW / 2, y0 if s < 0 else y1, ZF), (0, 1, 0) if s < 0 else (0, -1, 0), (0, 0, 1), (-s, 0, 0), y1 - y0, -ZF, SEME + 80 + s,
                            extra=lambda U, V, d, c: (d, annerisci(c, 0.25 * smooth(0.3, 0.0, V))))
        MU.faccia_piana(f"{nome}_testa", tf, (-PW / 2 if sb < 0 else PW / 2, y_lim, ZF), (1, 0, 0) if sb < 0 else (-1, 0, 0), (0, 0, 1), (0, -sb, 0), PW, -ZF, SEME + 83)
        U, V, dep, col = MU.superficie("terra", PW, y1 - y0, SEME + 84, du=0.01)
        vic = smooth(0.0, 0.8, V if sb < 0 else (y1 - y0) - V)                   # verso la bocca: cenere, carbone, bruciato
        col = annerisci(col, 0.35 * vic); col = mix(col, 0.55 * vic * (0.75 + 0.25 * vrum(U.shape, 8, SEME + 85)), CENERE)
        pt = (vrum(U.shape, 1, SEME + 86) > 2.0).astype(float); col = col * (1 - pt[..., None]) + CARBONE * pt[..., None]
        lastra(f"{nome}_fondo", U, V, dep, col, piazza((-PW / 2, y0, ZF + 0.002), (1, 0, 0), (0, 1, 0), (0, 0, 1)), 0.2, ruvido=0.95)
        for k, zz in enumerate((ZF + 0.19, ZF + 0.37)):                       # gradini di pietra contro la testa
            MU.scatola(f"{nome}_gradino_{k}", "lastra_pietra", 0.55, 0.28 - 0.0 * k, zz - ZF if k == 0 else 0.18, (PW / 2 - 0.35, y_lim - sb * (0.14 + 0.0 * k) - sb * (0.28 if k == 0 else 0.0), (ZF + zz) / 2 if k == 0 else zz - 0.09), SEME + 87 + k)
        return (-PW / 2, PW / 2, y0, y1)

    FOSSE = []
    for sb, yf in BOCCHE:
        y_in = CY + sb * AY * 0.35
        canale(f"canale_{'davanti' if sb < 0 else 'dietro'}", 0.0, yf, y_in)
        arco_conci(f"arco_{'davanti' if sb < 0 else 'dietro'}", 0.0, yf, sb)
        if fossa != "piano_a_terra_senza_fossa": FOSSE.append(fossa_davanti(f"fossa_{'davanti' if sb < 0 else 'dietro'}", sb, yf))

    # ------------------------------------------------------------------ scarpata (fornace scavata nel pendio)
    if tipo == "scavata_nel_pendio":
        WM = 2 * (AX + T) + 1.6
        fx = lambda x: smooth(WM / 2 + 1.4, WM / 2 - 0.1, np.abs(x))
        def buco_muro(U, V):
            x = U - WM / 2; z = V + ZF
            return (V > (HB - ZF) * fx(x) + 0.02) | ((np.abs(x) < WB / 2) & (z < arco_z(x)))
        U, V, dep, col = MU.superficie("pietra_locale", WM + 2.6, HB - ZF, SEME + 90, du=0.01)
        x_ = U - (WM + 2.6) / 2; zz_ = V + ZF
        if "annerimento_sopra_la_bocca" in segni: col = annerimento(col, x_, zz_ - (ZF + HBk), 0.9)
        if "vetrificazione_attorno_alla_bocca" in segni:
            dist = np.where(np.abs(x_) < WB / 2, np.abs(zz_ - arco_z(x_)), np.hypot(np.abs(x_) - WB / 2, np.maximum(zz_ - ZR, 0)))
            col = vetrificato(U, V, col, dist, SEME + 91)
        if "crepe_da_calore" in segni: dep, col = crepe(U, V, dep, col, SEME + 92, n=4, dall_alto=False)
        mk = ~((V > (HB - ZF) * fx(x_) + 0.02) | ((np.abs(x_) < WB / 2) & (zz_ < arco_z(x_))))
        lastra("muro_della_scarpata", U, V, dep, col, piazza((-(WM + 2.6) / 2, Y_MURO, ZF), (1, 0, 0), (0, 0, 1), (0, -1, 0)), 0.2, maschera=mk, ruvido=0.9)
        # canale fra il muro e la fornace (il tratto che manca fra muro e parete esterna)
        canale("canale_sotto_scarpata", 0.0, Y_MURO, Y_FRONTE + 0.02)
        # piano della scarpata: terreno che sale dal muro e scende ai lati, col foro della fornace
        Lx, Ly = 9.0, 1.4 - Y_MURO
        U, V, dep, col = MU.superficie("terra", Lx, Ly, SEME + 93, du=0.02)
        X = U - Lx / 2; Y = V + Y_MURO
        Z = HB * fx(X) * smooth(-0.02, 0.15, V) + 0.0
        verde = smooth(0.2, 0.8, vrum(U.shape, 40, SEME + 94)) * smooth(0.3, 1.2, np.hypot(X / (AX + T), (Y - CY) / (AY + T)))
        col = mix(col, 0.35 * verde, SC_(TINTE["erba_secca"]))
        mk = ((X / (AX + T - 0.03)) ** 2 + ((Y - CY) / (AY + T - 0.03)) ** 2) > 1
        lastra("scarpata", U, V, dep, col, lambda U_, V_, d: np.stack([U_ - Lx / 2, V_ + Y_MURO, HB * fx(U_ - Lx / 2) * smooth(-0.02, 0.15, V_) + d], -1), 0.2, maschera=mk, ruvido=0.95)

    # ------------------------------------------------------------------ terreno attorno
    Lx, Y0T, Y1T = 9.0, -6.4, (Y_MURO if Y_MURO is not None else 1.8)
    U, V, dep, col = MU.superficie("terra", Lx, Y1T - Y0T, SEME + 95, du=0.012)
    X = U - Lx / 2; Y = V + Y0T
    dfo = np.full(X.shape, 9.0)
    for (x0, x1, y0, y1) in FOSSE:
        dfo = np.minimum(dfo, np.hypot(np.maximum(np.maximum(x0 - X, X - x1), 0), np.maximum(np.maximum(y0 - Y, Y - y1), 0)))
    if not FOSSE:
        for sb, yf in BOCCHE: dfo = np.minimum(dfo, np.hypot(X, Y - yf))
    # cenere e carbone pestati attorno alla bocca: un velo grigio che si dirada, puntini neri netti (non chiazze)
    col = mix(col, 0.45 * smooth(1.6, 0.0, dfo) * (0.85 + 0.15 * vrum(U.shape, 10, SEME + 96)), CENERE)
    col = annerisci(col, 0.2 * smooth(1.0, 0.0, dfo))
    pt = (vrum(U.shape, 1, SEME + 97) > 2.3 - 0.6 * smooth(2.0, 0.0, dfo)).astype(float)
    col = col * (1 - pt[..., None]) + CARBONE * pt[..., None]
    pc = (vrum(U.shape, 1, SEME + 98) > 2.55).astype(float)                    # coccetti pestati nel terreno
    col = col * (1 - pc[..., None]) + COTTO * 0.9 * pc[..., None]; dep = dep + 0.002 * pc
    mk = np.ones(X.shape, bool)
    for (x0, x1, y0, y1) in FOSSE: mk &= ~((X > x0 + 0.01) & (X < x1 - 0.01) & (Y > y0 + 0.01) & (Y < y1 - 0.01))
    if tipo != "scavata_nel_pendio": mk &= ((X / (AX + T - 0.03)) ** 2 + ((Y - CY) / (AY + T - 0.03)) ** 2) > 1
    lastra("terreno", U, V, dep, col, piazza((-Lx / 2, Y0T, 0.0), (1, 0, 0), (0, 1, 0), (0, 0, 1)), 0.15, maschera=mk, ruvido=0.95)

    # ================================================================== DENTRO: piano forato, carico, fuoco
    # piano forato (si vede con la bocca aperta, dal portello o dalla copertura fatta a metà)
    VEDE_DENTRO = copertura == "aperta" or PORTA_APERTA or (copertura == "copertura_provvisoria_di_cocci_e_argilla" and momento == "carica_pronta")
    if VEDE_DENTRO:
        U, V, dep, col = MU.superficie("argilla", 2 * AX, 2 * AY, SEME + 100, du=0.008)
        X = U - AX; Y = V - AY
        q = 0.17; gx = np.round(X / q) * q; gy = np.round(Y / q + 0.5 * (np.round(X / q) % 2)) * q - 0.5 * q * (np.round(X / q) % 2)
        foro = np.hypot(X - gx, Y - gy) < 0.032
        col = annerisci(col, np.full(X.shape, 0.45 if momento != "fredda_e_vuota" else 0.35))
        col = mix(col, 0.35 * smooth(0.06, 0.03, np.hypot(X - gx, Y - gy)), CARBONE)      # bordo dei fori annerito dalla fiamma
        if momento == "fredda_e_vuota": col = mix(col, 0.5 * smooth(0.3, 0.8, vrum(U.shape, 20, SEME + 101)), CENERE)
        mk = ((X / (AX + 0.01)) ** 2 + (Y / (AY + 0.01)) ** 2 < 1) & ~foro
        lastra("piano_forato", U, V, dep, col, piazza((-AX, CY - AY, ZPF), (1, 0, 0), (0, 1, 0), (0, 0, 1)), 0.2, maschera=mk, ruvido=0.92)
        # sotto i fori: buio (o il rosso della brace se si cuoce)
        bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=48, radius=1.0)
        cb = SC_(TINTE["brace_rossa"]) * 0.5 if IN_COTTURA else CARBONE * 0.4
        solido(LG, "sotto_il_piano", bm, 0, lambda P, N, k: np.repeat(cb[None], len(P), 0), m_brace if IN_COTTURA else m_terra,
               posa=lambda P: P * [AX, AY, 1] + [0, CY, ZPF - 0.12])

    POT = []
    def vaso(nome, forma, pos, stato, s=1.0, ang=0.0, capovolto=False, inclina=None, seme=0, rotto=False, storto=0.0):
        """Vaso tornito: crudo (chiaro opaco), cotto (rosso con le fiammate), scarto (storto, spaccato, bolle)."""
        g = np.random.default_rng(seme); bm, pr = vaso_bm(forma, s * g.uniform(0.9, 1.1), lati=32); H = pr[-1][1]
        if rotto:                                                       # spaccato: un piano taglia via un pezzo
            n = (math.cos(g.uniform(0, 6.28)), math.sin(g.uniform(0, 6.28)), g.uniform(-0.6, 0.3))
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(n[0] * 0.03, n[1] * 0.03, H * 0.55), plane_no=n, clear_outer=True)
        base = CRUDO if stato == "crudo" else COTTO
        def col(P, N, k):
            c = np.repeat(base[None], len(P), 0) * (1 + 0.05 * LG.rumore(P, 30, 12, seme))[:, None]
            if stato != "crudo":
                c = c * (1 - 0.3 * smooth(0.25, 0.85, LG.rumore(P, 4, 12, seme + 1)))[:, None]    # fiammate: lati più scuri
                if stato == "scarto": c = annerisci(c, 0.45 * smooth(0.0, 0.7, LG.rumore(P, 5, 12, seme + 2)))
            return c * (1 + 0.07 * np.clip(-k * 6, 0, 1))[:, None]
        def loc(P, N):
            P = P + N * (0.0007 * np.sin(P[:, 2] * 2 * math.pi / 0.009 + g.uniform(0, 6)) * (P[:, 2] > 0.01))[:, None]
            if storto: P[:, 0] += storto * (P[:, 2] / max(H, 1e-3)) ** 2 * 0.06; P[:, :2] *= (1 + storto * 0.15 * np.sin(np.arctan2(P[:, 1], P[:, 0]) * 2))[:, None]
            return P
        def posa(P):
            Q = P
            if capovolto: Q = Q * [1, 1, -1] + [0, 0, H]
            if inclina: Q = ruota(Q, "x", inclina[0]) + [0, 0, inclina[1]]
            return ruota(Q, "z", ang) + np.asarray(pos, float)
        o = solido(LG, nome, bm, 0, col, m_crudo if stato == "crudo" else m_cotto, posa=posa, locale=loc); POT.append(o); return H

    def carico(stato, frazione=1.0, settore=None, alto=None):
        """Vasi impilati sul piano forato: olle e brocche dritte sotto, catini e scodelle capovolti sopra bocca a bocca,
        anelli d'argilla fra un vaso e l'altro (distanziatori)."""
        g = np.random.default_rng(SEME + 110); passo = 0.27; n = 0
        for ix in np.arange(-AX + 0.15, AX - 0.1, passo):
            for iy in np.arange(-AY + 0.15, AY - 0.1, passo * 0.9):
                x = ix + (passo / 2 if int(round((iy + AY) / (passo * 0.9))) % 2 else 0) + g.normal(0, 0.015); y = iy + g.normal(0, 0.015)
                if (x / (AX - 0.14)) ** 2 + (y / (AY - 0.14)) ** 2 > 1 or g.random() > frazione: continue
                if settore and abs(np.angle(np.exp(1j * (math.atan2(y, x) - settore[0])))) > settore[1]: continue
                # pila fino quasi all'orlo (le fornaci si caricano piene): a strati, dritti e capovolti bocca a bocca
                zc = ZPF + 0.004; liv = 0
                while zc < (alto if alto is not None else ZTOP - 0.16):
                    su = liv % 2 == 1
                    f1 = g.choice(["catino", "scodella", "olla"]) if su else g.choice(["olla", "olla", "brocca"])
                    s1 = (g.uniform(0.6, 0.75) if f1 == "catino" else g.uniform(0.85, 1.0))
                    H1 = vaso(f"carico_{n}_{liv}", f1, (x + g.normal(0, 0.01), CY + y + g.normal(0, 0.01), zc), stato, s=s1, capovolto=su, ang=g.uniform(0, 6.28), seme=SEME + 500 + 37 * n + liv)
                    zc += H1 + 0.012; liv += 1
                n += 1
        return n

    if VEDE_DENTRO:
        if momento == "carica_pronta": carico("crudo", 1.0, settore=(-math.pi / 2, 1.9))
        elif momento == "appena_sfornata": carico("cotto", 0.4, alto=ZPF + 0.25)   # si sta sfornando: resta lo strato di fondo
        else:                                                              # fredda e vuota: cenere, qualche coccio e anelli rotti
            g = np.random.default_rng(SEME + 120)
            for k in range(14):
                d = math.sqrt(g.random()) * min(AX, AY) * 0.8; a = g.uniform(0, 6.28)
                bm = LG.prisma([(0.03 * math.cos(t) * g.uniform(0.6, 1.0), 0.03 * math.sin(t) * g.uniform(0.6, 1.0)) for t in np.linspace(0, 6.28, 7, endpoint=False)], -0.003, 0.003)
                solido(LG, f"coccio_dentro_{k}", bm, 0, lambda P, N, kk: np.repeat((COTTO * 0.8)[None], len(P), 0), m_cotto,
                       posa=posa_rt(g.uniform(0, 6), (d * math.cos(a), CY + d * math.sin(a), ZPF + 0.006), ang_x=g.normal(0, 0.3)))

    # fuoco nella bocca (in cottura) o brace spenta e cenere
    def ciocco(nome, L, r, posa, seme, bruciato=0.0):
        a0 = rr.uniform(math.pi / 2, math.pi); r = r * 1.45; pts = [(0.0, 0.0)] + [(r * math.cos(t), r * math.sin(t)) for t in np.linspace(-a0 / 2, a0 / 2, 9)]
        bm = LG.prisma(pts, 0.0, L)
        def ex(P, N, c):
            rho = np.hypot(P[:, 0], P[:, 1]); cort = smooth(r * 0.85, r * 0.97, rho)
            c = mix(c, cort, SC_(TINTE["corteccia"]))
            if bruciato: c = annerisci(c, bruciato * smooth(-0.3, 0.5, LG.rumore(P, 8, 12, seme)))
            return c
        return W(nome, bm, 2, posa=posa, voxel=0.006, spigoli=0.004, extra=ex)
    def braci(cx, cy, z, raggio, n, seme, acceso):
        g = np.random.default_rng(seme); car, bra = [], []
        for k in range(n):
            a = g.uniform(0, 2 * math.pi); d = raggio * math.sqrt(g.random()); zz = z + 0.04 * max(0, 1 - d / raggio) * g.uniform(0.3, 1.0)
            bm = sasso(g.uniform(0.012, 0.03), seme + k, (1.4, 1.0, 0.7), sub=1)
            if g.random() < acceso * (1 - d / raggio) ** 0.5:
                col = lambda P, N, kk, s=seme + k: mix(SC_(TINTE["brace_rossa"])[None].repeat(len(P), 0), 0.5 + 0.5 * LG.rumore(P, 60, 9, s), SC_(TINTE["brace_gialla"]))
                bra.append(solido(LG, f"brace_{seme}_{k}", bm, 0, col, m_brace, posa=posa_rt(g.uniform(0, 6), (cx + d * math.cos(a), cy + d * math.sin(a), zz))))
            else:
                col = lambda P, N, kk, s=seme + k: np.repeat(CARBONE[None], len(P), 0) * (1 + 0.25 * LG.rumore(P, 80, 9, s))[:, None]
                car.append(solido(LG, f"carbone_{seme}_{k}", bm, 0, col, m_pietra, posa=posa_rt(g.uniform(0, 6), (cx + d * math.cos(a), cy + d * math.sin(a), zz))))
        unisci_maglie(car, f"carboni_{seme}"); unisci_maglie(bra, f"braci_{seme}")
    for sb, yf in BOCCHE:
        yF = yf - sb * 0.3                                                   # appena dentro la bocca (sb=-1: la bocca guarda verso -y)
        if IN_COTTURA:
            for j in range(4):
                ciocco(f"ciocco_nel_fuoco_{sb}_{j}", rr.uniform(0.5, 0.8), rr.uniform(0.035, 0.05),
                       posa_rt(math.pi / 2 + rr.normal(0, 0.15), (rr.normal(0, 0.06), yf + sb * 0.22, ZF + 0.04 + 0.04 * (j % 2)), ang_y=math.pi / 2 + rr.normal(0, 0.1)) if sb < 0 else posa_rt(-math.pi / 2 + rr.normal(0, 0.15), (rr.normal(0, 0.06), yf + sb * 0.22, ZF + 0.04 + 0.04 * (j % 2)), ang_y=math.pi / 2), SEME + 130 + j, bruciato=0.8)
            braci(0.0, yF - sb * 0.1, ZF + 0.01, WB * 0.45, 60, SEME + 140 + sb, 0.75)
            for k in range(7):
                hf, rf = rr.uniform(0.18, 0.36), rr.uniform(0.03, 0.06); ph = rr.uniform(0, 6.28)
                bm = LG.tornio([(z * hf, rf * (1 - z) ** 0.8 * (1 + 0.25 * math.sin(z * 9 + ph))) for z in np.linspace(0, 1, 12)], 12)
                def loc_f(P, N, hf=hf, ph=ph):
                    z = np.clip(P[:, 2] / hf, 0, 1); P[:, 0] += 0.04 * np.sin(z * 5 + ph) * z; P[:, 1] += sb * 0.08 * z * z; return P
                colf = lambda P, N, kk, hf=hf: mix(SC_(TINTE["fiamma_base"])[None].repeat(len(P), 0), smooth(0.1 * hf, 0.85 * hf, P[:, 2]), SC_(TINTE["fiamma_punta"]))
                solido(LG, f"fiamma_{sb}_{k}", bm, 0, colf, materiale_vertici(LG, f"fiamma{sb}{k}", None, 1.0, 0, 1.6),
                       posa=posa_rt(rr.uniform(0, 6), (rr.normal(0, WB * 0.18), yF + rr.normal(0, 0.08), ZF + 0.05)), locale=loc_f)
            bpy.ops.object.light_add(type="POINT", location=(0, yF - sb * 0.15, ZF + 0.25)); L_ = bpy.context.active_object; L_.data.energy = 140; L_.data.color = (1.0, 0.5, 0.2)
        elif momento == "appena_sfornata":
            braci(0.0, yF + sb * 0.1, ZF + 0.01, WB * 0.45, 70, SEME + 150 + sb, 0.2)
        else:
            braci(0.0, yF + sb * 0.1, ZF + 0.01, WB * 0.45, 40, SEME + 150 + sb, 0.0)

    # ================================================================== COPERTURA
    if copertura == "cupola_fissa_con_sfiatatoi":
        hc = (AX + T) * 0.75; cima = 0.13
        def ex_cup(U, V, dep, col, X, Y, Z):
            col = annerisci(col, (0.55 if momento != "fredda_e_vuota" else 0.4) * smooth(hc * 0.55, hc, Z))   # fumo dalla cima
            if "crepe_da_calore" in segni: dep, col = crepe(U, V, dep, col, SEME + 160, n=4, dall_alto=False)
            if "rattoppi_d_argilla" in segni: dep, col = rattoppi(U, V, dep, col, SEME + 161, n=2)
            return dep, col
        sfi = [(a, 0.55, 0.045) for a in np.linspace(0, 2 * math.pi, 6, endpoint=False) + 0.3]
        calotta("cupola", TIPO_S if parete != "argilla_e_pietre" else "argilla", AX + T, AY + T, ZTOP, hc, SEME + 162, cima=cima, buchi=sfi, extra=ex_cup)
        # colletto della cima e bordo degli sfiatatoi (si vede lo spessore)
        W_ = 0.06
        parete_cima = MU.anello("cupola_colletto", TIPO_S if parete != "argilla_e_pietre" else "argilla", 0.0, CY, ZTOP + hc - 0.03, cima + W_, 0.09, SEME + 163, ful=0.9)
        solido(LG, "cupola_colletto_orlo", giro_bm([(cima, ZTOP + hc + 0.06), (cima + W_, ZTOP + hc + 0.06)], 48), 0, lambda P, N, k: np.repeat((CRUDO * 0.35)[None], len(P), 0), m_terra)
        for k, (a, zr, rb) in enumerate(sfi):
            cb = math.cos(zr * math.pi / 2); p = np.array([(AX + T) * cb * math.cos(a), CY + (AY + T) * cb * math.sin(a), ZTOP + hc * math.sin(zr * math.pi / 2)])
            nrm = np.array([cb * math.cos(a) / (AX + T), cb * math.sin(a) / (AY + T), math.sin(zr * math.pi / 2) / hc]); nrm /= np.linalg.norm(nrm)
            tb = tubo([p - nrm * 0.05, p + nrm * 0.02], rb + 0.012, 14)
            solido(LG, f"sfiatatoio_{k}", tb, 0, lambda P, N, kk: annerisci(np.repeat((CRUDO * 0.8)[None], len(P), 0), np.full(len(P), 0.85)), m_terra)
        if IN_COTTURA:                                                     # bagliore dalla cima
            bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=32, radius=cima)
            solido(LG, "bagliore_cima", bm, 0, lambda P, N, k: np.repeat((SC_(TINTE["brace_rossa"]) * 0.7)[None], len(P), 0), m_brace, posa=posa_rt(0, (0, CY, ZTOP + hc - 0.08)))
    elif copertura == "copertura_provvisoria_di_cocci_e_argilla":
        hc = 0.42; ax_c, ay_c = AX + T * 0.5, AY + T * 0.5; cima = 0.12
        meta = (-math.pi / 2, 1.15) if momento == "carica_pronta" else None     # carica pronta: si sta coprendo, il davanti è ancora aperto
        def ex_prov(U, V, dep, col, X, Y, Z):
            col = mix(col, 0.25, CRUDO)
            if IN_COTTURA: col = annerisci(col, 0.6 * smooth(hc * 0.5, hc, Z) + 0.25)
            return dep, col
        _, (X, Y, Z) = calotta("copertura_provvisoria", "argilla", ax_c, ay_c, ZTOP, hc, SEME + 170, cima=cima if meta is None else 0.0, meta=meta, extra=ex_prov)
        # cocci annegati nell'argilla: pezzi di parete curva che sporgono a metà, sfalsati come scaglie
        g = np.random.default_rng(SEME + 171); sh = []
        for k in range(int(g.integers(260, 340))):
            t = math.asin(g.uniform(0.0, 0.97)); a = g.uniform(0, 6.28)
            if meta and abs(np.angle(np.exp(1j * (a - meta[0])))) < meta[1] + 0.1: continue
            ct = math.cos(t); p = np.array([ax_c * ct * math.cos(a), CY + ay_c * ct * math.sin(a), ZTOP + hc * math.sin(t)])
            if meta is None and math.hypot(p[0], p[1] - CY) < cima + 0.04: continue
            nrm = np.array([ct * math.cos(a) / ax_c, ct * math.sin(a) / ay_c, math.sin(t) / hc]); nrm /= np.linalg.norm(nrm)
            rad = g.uniform(0.06, 0.12); pts = [(rad * g.uniform(0.6, 1.0) * math.cos(2 * math.pi * i / 7), rad * g.uniform(0.6, 1.0) * math.sin(2 * math.pi * i / 7)) for i in range(7)]
            bm = LG.prisma(pts, -0.004, 0.004); curv = g.uniform(0.8, 2.0)   # cocci di pancia di vaso, curvi come la cupola
            yaw = math.atan2(nrm[1], nrm[0]); pit = math.acos(np.clip(nrm[2], -1, 1))
            tono = COTTO * g.uniform(0.75, 1.05)
            sh.append(solido(LG, f"coccio_copertura_{k}", bm, 0, lambda P, N, kk, tono=tono, k=k: np.repeat(tono[None], len(P), 0) * (0.85 + 0.15 * LG.rumore(P, 40, 9, k))[:, None],
                             m_cotto, posa=lambda P, p=p, yaw=yaw, pit=pit, g2=g.uniform(0, 6), tilt=g.uniform(0.12, 0.3): ruota(ruota(ruota(ruota(P, "z", g2), "x", tilt), "y", pit), "z", yaw) + p + 0.004 * np.array([math.cos(yaw) * math.sin(pit), math.sin(yaw) * math.sin(pit), math.cos(pit)]),
                             locale=lambda P, N, curv=curv: np.c_[P[:, 0], P[:, 1], P[:, 2] - curv * (P[:, 0] ** 2 + P[:, 1] ** 2) / 2]))
        unisci_maglie(sh, "cocci_della_copertura")
        if IN_COTTURA:
            bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=32, radius=cima)
            solido(LG, "bagliore_cima", bm, 0, lambda P, N, k: np.repeat((SC_(TINTE["brace_rossa"]) * 0.7)[None], len(P), 0), m_brace, posa=posa_rt(0, (0, CY, ZTOP + hc - 0.04)))
        if momento == "carica_pronta":                                     # mucchio di cocci e argilla pronti per finire la copertura
            p0 = (AX + T + 0.6, CY - AY - 0.3)
            for k in range(30):
                rad = g.uniform(0.05, 0.1); pts = [(rad * g.uniform(0.6, 1.0) * math.cos(2 * math.pi * i / 7), rad * g.uniform(0.6, 1.0) * math.sin(2 * math.pi * i / 7)) for i in range(7)]
                solido(LG, f"cocci_pronti_{k}", LG.prisma(pts, -0.004, 0.004), 0, lambda P, N, kk: np.repeat((COTTO * 0.85)[None], len(P), 0), m_cotto,
                       posa=posa_rt(g.uniform(0, 6), (p0[0] + g.normal(0, 0.15), p0[1] + g.normal(0, 0.15), 0.01 + 0.02 * g.random()), ang_x=g.normal(0, 0.4)))

    # ================================================================== ATTORNO
    POSTI = [(0.0, CY, max(AX, AY) + T + 0.35)]
    for (x0, x1, y0, y1) in FOSSE: POSTI.append(((x0 + x1) / 2, (y0 + y1) / 2, max(x1 - x0, y1 - y0) / 2 + 0.35))
    def posto_libero(r, yr=(-6.0, 1.4), xr=(-4.0, 4.0)):
        y_max = (Y_MURO - 0.3) if Y_MURO is not None else yr[1]
        for _ in range(400):
            if min(yr[1], y_max) - r <= yr[0] + r: return None
            x = rr.uniform(xr[0] + r, xr[1] - r); y = rr.uniform(yr[0] + r, min(yr[1], y_max) - r)
            if all(math.hypot(x - px, y - py) > r + pr for (px, py, pr) in POSTI): POSTI.append((x, y, r)); return x, y
        return None

    if "cumulo_degli_scarti" in attorno:
        p = posto_libero(1.0)
        if p:
            # cumulo degli scarti (gli scavi delle fornaci ne trovano sempre): terra bruciata e cenere sotto, cocci e vasi
            # deformati, spaccati o anneriti sopra, alla rinfusa
            bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1.0)
            ang_c = rr.uniform(0, 6.28)
            def loc(P, N):
                P = P * [0.95, 0.75, 0.38]; P[:, 2] = np.maximum(P[:, 2], -0.02); return P + N * (0.03 * LG.rumore(P, 4, 12, 3))[:, None]
            solido(LG, "cumulo_scarti_terra", bm, 0, lambda P, N, k: annerisci(np.repeat(SC_(TINTE["terra_bruciata"])[None], len(P), 0) * (0.85 + 0.15 * LG.rumore(P, 20, 12, 4))[:, None], 0.2 * smooth(0, 1, LG.rumore(P, 3, 12, 5))),
                   m_terra, posa=posa_rt(ang_c, (p[0], p[1], 0.0)), locale=loc)
            g = np.random.default_rng(SEME + 180); sh = []
            for k in range(int(g.integers(150, 220))):
                u, v = g.uniform(-1, 1), g.uniform(-1, 1)
                if u * u + v * v > 1: continue
                z = 0.38 * math.sqrt(max(1 - u * u - v * v, 0)); x, y = 0.95 * u, 0.75 * v
                xr_, yr_ = x * math.cos(ang_c) - y * math.sin(ang_c), x * math.sin(ang_c) + y * math.cos(ang_c)
                rad = g.uniform(0.03, 0.09); pts = [(rad * g.uniform(0.55, 1.0) * math.cos(2 * math.pi * i / 7), rad * g.uniform(0.55, 1.0) * math.sin(2 * math.pi * i / 7)) for i in range(7)]
                tono = COTTO * g.uniform(0.6, 1.05) if g.random() < 0.85 else CARBONE * 2.2
                curv = g.uniform(3, 9)
                sh.append(solido(LG, f"coccio_scarto_{k}", LG.prisma(pts, -0.003, 0.003), 0, lambda P, N, kk, tono=tono, k=k: np.repeat(tono[None], len(P), 0) * (0.85 + 0.15 * (N[:, 2] > 0))[:, None],
                                 m_cotto, posa=posa_rt(g.uniform(0, 6), (p[0] + xr_, p[1] + yr_, z + 0.004), ang_x=g.normal(0, 0.5), ang_y=g.normal(0, 0.5)),
                                 locale=lambda P, N, curv=curv: np.c_[P[:, 0], P[:, 1], P[:, 2] - curv * (P[:, 0] ** 2 + 0.3 * P[:, 1] ** 2) / 2]))
            unisci_maglie(sh, "cocci_degli_scarti")
            for k in range(int(g.integers(5, 9))):                         # vasi deformati, spaccati, anneriti
                u, v = g.uniform(-0.7, 0.7), g.uniform(-0.7, 0.7); z = 0.38 * math.sqrt(max(1 - u * u - v * v, 0)) * 0.85
                vaso(f"vaso_scarto_{k}", g.choice(["olla", "brocca", "catino", "scodella"]), (p[0] + 0.95 * u, p[1] + 0.75 * v, z), "scarto",
                     s=g.uniform(0.8, 1.0), ang=g.uniform(0, 6.28), inclina=(g.uniform(0.5, 1.6), 0.06), seme=SEME + 800 + k, rotto=g.random() < 0.6, storto=g.uniform(0.3, 1.0))
    if "mucchio_di_cenere" in attorno:
        p = posto_libero(0.55)
        if p:
            bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1.0)
            solido(LG, "mucchio_di_cenere", bm, 0, lambda P, N, k: np.repeat(CENERE[None], len(P), 0) * (0.88 + 0.12 * LG.rumore(P, 25, 12, 6))[:, None] * (1 - 0.15 * np.clip(-N[:, 2], 0, 1))[:, None],
                   m_terra, posa=posa_rt(rr.uniform(0, 6), (p[0], p[1], 0.0)), locale=lambda P, N: (P * [0.5, 0.42, 0.22]) * [1, 1, 1] + N * (0.012 * LG.rumore(P, 6, 12, 7))[:, None])
            braci(p[0], p[1], 0.12, 0.3, 30, SEME + 185, 0.0)
    if "fascine_e_legna_minuta" in attorno:
        p = posto_libero(0.9)
        if p:
            # catasta di fascine (ramaglia legata con due ritorte di vimini) e rametti sparsi davanti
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
                for j, zz in enumerate((L * 0.25, L * 0.72)):
                    solido(LG, f"{nome}_ritorta_{j}", giro_bm([(r + 0.002, zz - 0.008), (r + 0.012, zz - 0.008), (r + 0.012, zz + 0.008), (r + 0.002, zz + 0.008), (r + 0.002, zz - 0.008)], 24), 0,
                           lambda P, N, k: np.repeat(SC_(TINTE["vimini"])[None], len(P), 0), m_fibra, posa=posa)
            ang = rr.uniform(0, 6.28); n_ = 0
            for fila, nf in enumerate((4, 3, 2)):
                for j in range(nf):
                    off = (j - (nf - 1) / 2) * 0.3
                    fascina(f"fascina_{n_}", 1.1, 0.13, lambda P, off=off, fila=fila: ruota(ruota(P, "y", math.pi / 2) + [-0.55, off, 0.13 + fila * 0.23], "z", ang) + [p[0], p[1], 0.0], SEME + 190 + n_); n_ += 1
            g = np.random.default_rng(SEME + 195)
            for k in range(25):
                a = g.uniform(0, 6.28); d = g.uniform(0.6, 1.0)
                W(f"rametto_{k}", LG.tornio([(0, 0.007), (g.uniform(0.3, 0.7), 0.003)], 5), 2, voxel=0.003, spigoli=0,
                  posa=posa_rt(g.uniform(0, 6.28), (p[0] + d * math.cos(a), p[1] + d * math.sin(a), 0.006), ang_y=math.pi / 2),
                  extra=lambda P, N, c: c * 0 + SC_(TINTE["corteccia"]))
    if "ciocchi_accatastati" in attorno:
        p = posto_libero(0.9)
        if p:
            ang = rr.uniform(0, 6.28); n_ = 0
            for fila in range(4):
                for j in range(6 - fila):
                    off = (j - (5 - fila) / 2) * 0.17
                    ciocco(f"ciocco_catasta_{n_}", rr.uniform(0.55, 0.7), rr.uniform(0.05, 0.07),
                           lambda P, off=off, fila=fila, r_=rr.uniform(0, 6.28): ruota(ruota(ruota(P, "z", r_), "y", math.pi / 2) + [-0.32, off, 0.08 + fila * 0.14], "z", ang) + [p[0], p[1], 0.0], SEME + 200 + n_); n_ += 1
    if "vasi_cotti_in_fila" in attorno or momento == "appena_sfornata":
        p = posto_libero(1.0)
        if p:
            ang = rr.uniform(-0.4, 0.4); g = np.random.default_rng(SEME + 210); k = 0
            for fila in range(2):
                for j in range(int(g.integers(5, 8))):
                    f = g.choice(["olla", "olla", "brocca", "catino", "scodella"]); off = (j - 3) * 0.28
                    x, y = off * math.cos(ang) - (fila * 0.32) * math.sin(ang), off * math.sin(ang) + fila * 0.32 * math.cos(ang)
                    vaso(f"vaso_cotto_fila_{k}", f, (p[0] + x, p[1] + y, 0.0), "cotto", s=g.uniform(0.8, 1.0) * (0.7 if f == "catino" else 1), ang=g.uniform(0, 6.28), seme=SEME + 900 + k); k += 1
    if "cesta_di_vasi_crudi" in attorno:
        p = posto_libero(0.45)
        if p:
            # cesta di vimini: fondo e parete tornita con l'intreccio dipinto a rilievo, orlo a treccia; dentro vasi crudi
            Rb, Hb = 0.3, 0.32
            cont = [(0.0, 0.01), (Rb * 0.85, 0.01), (Rb, 0.06), (Rb * 1.08, Hb), (Rb * 1.08 - 0.012, Hb), (Rb - 0.012, 0.06), (Rb * 0.85 - 0.01, 0.022), (0.0, 0.022)]
            bm = giro_bm(cont, 72)
            def col_c(P, N, k):
                a = np.arctan2(P[:, 1], P[:, 0]); z = P[:, 2]
                trama = (np.sin(a * 36) * np.sin(z * 2 * math.pi / 0.03) > 0)
                c = np.repeat(SC_(TINTE["vimini"])[None], len(P), 0) * np.where(trama, 1.0, 0.78)[:, None]
                return c * (0.9 + 0.1 * LG.rumore(P, 40, 9, 8))[:, None]
            solido(LG, "cesta", bm, 0, col_c, m_fibra, posa=posa_rt(0, (p[0], p[1], 0.0)),
                   locale=lambda P, N: P + N * (0.003 * np.sin(np.arctan2(P[:, 1], P[:, 0]) * 36) * np.sin(P[:, 2] * 2 * math.pi / 0.03))[:, None])
            solido(LG, "cesta_orlo", tubo([[Rb * 1.08 * math.cos(a) + p[0], Rb * 1.08 * math.sin(a) + p[1], Hb] for a in np.linspace(0, 2 * math.pi, 73)], 0.016, 8), 0,
                   lambda P, N, k: np.repeat((SC_(TINTE["vimini"]) * 0.9)[None], len(P), 0) * (0.85 + 0.15 * np.sin(np.arctan2(P[:, 1] - p[1], P[:, 0] - p[0]) * 60))[:, None], m_fibra)
            for k, (dx, dy) in enumerate([(-0.1, -0.06), (0.11, -0.03), (0.0, 0.12)]):
                vaso(f"vaso_crudo_cesta_{k}", rr.choice(["olla", "brocca"]), (p[0] + dx, p[1] + dy, 0.024), "crudo", s=0.75, ang=rr.uniform(0, 6.28), seme=SEME + 950 + k)
    if "attrezzi_del_fuochista" in attorno:
        # rastrello da brace di ferro col manico lungo, pala di legno, forcone: uno appoggiato alla fornace, gli altri a terra
        Lm = 2.2
        base = np.array([AX + T + 0.62, CY - 0.35, 0.0]); cima_ = np.array([AX + T + 0.04, CY - 0.2, min(ZTOP - 0.1, 1.45)])
        d = cima_ - base; L_ = float(np.linalg.norm(d)); yaw = math.atan2(d[1], d[0]); pit = math.atan2(math.hypot(d[0], d[1]), d[2])
        ps = lambda P: ruota(ruota(P, "y", pit), "z", yaw) + base
        W("rastrello_manico", LG.tornio([(0, 0.018), (L_, 0.016)], 10), 2, posa=ps, voxel=0.004, spigoli=0.001, lucido=0.8)
        ferro("rastrello_ferro", tubo([[0, 0, -0.02], [0, 0, 0.12]], 0.012, 8), posa=ps)
        ferro("rastrello_testa", trave(0.3, 0.012, 0.13, centrata=True), posa=lambda P: ps(ruota(P, "z", math.pi / 2) + [0, 0, -0.08]))
        p = posto_libero(1.3)
        if p:
            a = rr.uniform(0, 6.28)
            W("pala_manico", LG.tornio([(0, 0.017), (1.5, 0.016)], 10), 2, posa=posa_rt(a, (p[0], p[1], 0.02), ang_y=math.pi / 2), voxel=0.004, lucido=0.8)
            W("pala_lama", LG.prisma([(-0.12, 0), (0.12, 0), (0.13, 0.32), (-0.13, 0.32)], -0.01, 0.01), 2,
              posa=lambda P: ruota(ruota(P, "x", math.pi / 2) * [1, 1, 1] + [0, 0, 0], "z", a - math.pi / 2) + [p[0] + 1.5 * math.cos(a), p[1] + 1.5 * math.sin(a), 0.012], bruciato=0.5)
            a2 = a + rr.uniform(0.4, 0.9)
            W("forcone_manico", LG.tornio([(0, 0.016), (1.7, 0.015)], 10), 2, posa=posa_rt(a2, (p[0] + 0.2, p[1] - 0.15, 0.018), ang_y=math.pi / 2), voxel=0.004, lucido=0.8)
            for s in (-1, 1):
                ferro(f"forcone_rebbio_{s}", tubo([[1.7, 0, 0], [1.78, s * 0.06, 0], [2.05, s * 0.07, 0.01]], 0.008, 6), posa=posa_rt(a2, (p[0] + 0.2, p[1] - 0.15, 0.018)))
    unisci_maglie([o for o in POT if o and o.name.startswith("carico_")], "carico_della_fornace")

    # ------------------------------------------------------------------ salva e registra
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "fornace.blend"))
    REG = json.load(open(os.path.join(CARTELLA_REGOLE, "fornace.json"), encoding="utf-8")); GR = REG["variabili"]["gruppi"]
    valori = {"tipo": tipo, "copertura": copertura, "parete": parete, "prefurnio": prefurnio, "fossa": fossa, "momento": momento,
              "segni": segni or ["nessuno"], "attorno": attorno or ["niente"], "argilla": argilla, "essenza": legno_m}
    def voce(nome, v):
        st = "costruito"
        if nome == "momento" and v == "in_cottura": st = "costruito (fuoco, braci e bagliore; il fumo no: il .glb non porta i volumi)"
        if nome == "argilla" and not (VEDE_DENTRO or {"cumulo_degli_scarti", "vasi_cotti_in_fila", "cesta_di_vasi_crudi"} & set(attorno)) and parete != "argilla_e_pietre":
            st = "scelto, si vede solo nei rattoppi e nella copertura"
        return {"variabile": GR[nome], "valore": v, "stato": st}
    R.registro["variabili"] = {k: voce(k, v) for k, v in valori.items() if k in GR}
    R.registro["scelte"].update(valori)
    t_ = lambda s: (s or "").replace("_", " ")
    righe = [f"{t_(tipo)} · camera Ø {DC:.2f} m · fuori terra {ZTOP:.2f} m · parete di {t_(parete)}",
             f"{t_(copertura)} · bocca {t_(prefurnio)} · {t_(fossa)}",
             f"{t_(momento)} · argilla {t_(argilla)}",
             ", ".join(t_(x) for x in (segni + attorno)[:5])]
    ING = [9.0, 8.2, round(ZTOP + 1.0, 2)]
    AG = aggancio(ING, "terreno", lavoro=1.5, fornace={"x": 0.0, "y": CY, "raggio": round(max(AX, AY) + T, 3), "cima_z": round(ZTOP, 3), "bocca_y": round(BOCCHE[0][1], 3)},
                  nota="all'aperto: nessun edificio; una tettoia, se c'è, la mette il thread degli edifici speciali", vista_azimut=32.0)
    json.dump({"seme": SEME, "tipo": tipo, "regole": R.registro, "avvisi": list(R.avvisi), "righe_pezzo": [x for x in righe if x.strip(" ·")],
               "ingombro_m": ING, "aggancio": AG},
              open(os.path.join(OUT, "fornace.json"), "w"), indent=1, ensure_ascii=False, default=float)
    print("FORNACE OK", tipo, copertura, parete, prefurnio, fossa, momento, segni, attorno, argilla)
