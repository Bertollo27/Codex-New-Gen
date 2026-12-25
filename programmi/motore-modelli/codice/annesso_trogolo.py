# Trogoli per il pastone e l'acqua di maiali, polli e pecore: costruttore per annesso.py (ANNESSO=trogolo). Thread «Creare annessi e cortili», 25/12.
# Tipi dalla scheda ricerca-reale/schede-variabili/trogolo.json: tronco scavato, pietra scavata a scalpello, due assi a V con le testate,
# mezza botte segata per il lungo, trogoletto di assi per i polli. Mastelli e tini sono di secchio.py e botte.py (non qui).
# Dai casi reali dei trogoli vecchi: tronco o pietra fessi tenuti da una graffa di ferro a cavallo della crepa (nella pietra impiombata),
# spigoli della pietra sbrecciati e bordo del legno consumato e lucido dai musi, riga verde di alghe dove sta l'acqua, fango calpestato
# con le impronte attorno. Trogolo lungo x, suolo a z=0.
import math
import numpy as np
import annesso_geo as G
from annesso_geo import lin, smooth, rumore
from annesso_capanno import chiodo, ferro
from annesso_mangiatoia import materiali as mat_mangiatoia, tronco_scavato, fango_impronte


def materiali(C, PI):
    L = C.L
    mat_mangiatoia(C)
    if "pastone" not in L.mat:
        g = rumore(256, 256, 14, 14, C.n()) * 0.7 + rumore(256, 256, 4, 4, C.n()) * 0.3
        L.materiale("pastone", dict(col=lin(np.array([0.5, 0.43, 0.3])) * (1 + 0.14 * g)[..., None], alt=0.002 * g, tile=(0.5, 0.5), ruvido=0.25, forza=0.4))
    g = rumore(256, 256, 20, 20, C.n())
    L.materiale("acqua_torbida", dict(col=lin(np.array([0.2, 0.18, 0.12])) * (1 + 0.1 * g)[..., None], alt=np.zeros((256, 256)), tile=(0.6, 0.6), ruvido=0.03, forza=0.1))
    L.materiale("crosta", dict(col=lin(np.array([0.3, 0.25, 0.17])) * (1 + 0.2 * g)[..., None], alt=0.001 * g, tile=(0.4, 0.4), ruvido=0.7, forza=0.5))
    g2 = rumore(256, 256, 8, 8, C.n())
    L.materiale("alghe", dict(col=lin(np.array([0.2, 0.3, 0.12])) * (1 + 0.25 * g2)[..., None], alt=0.0005 * g2, tile=(0.3, 0.3), ruvido=0.3, forza=0.2))
    L.materiale("pietra_trogolo", G.t_pietra(C.n(), PI))
    L.materiale("piombo", G.t_tinta([0.42, 0.43, 0.44], 0.45))
    L.materiale("buio_crepa", G.t_tinta([0.05, 0.04, 0.03], 0.9))
    L.materiale("rapa", G.t_tinta([0.8, 0.76, 0.7], 0.5)); L.materiale("rapa_viola", G.t_tinta([0.45, 0.2, 0.35], 0.5))
    L.materiale("buccia", G.t_tinta([0.62, 0.52, 0.3], 0.6))
    if "testa_tronco" not in L.mat: L.materiale("testa_tronco", G.t_testa(C.n(), C.LG, C.st))


def graffa(C, a, b, z, nrm=(0, 0, 1)):
    """Graffa di ferro a cavallo di una crepa: barra piatta da a a b con le due zampe piantate (caso reale dei trogoli fessi)."""
    L = C.L; ferro(C); a = np.asarray(a, float); b = np.asarray(b, float); n = np.asarray(nrm, float)
    G.asse(L, "ferro", a + n * z, b + n * z, 0.022, 0.008, n, C.n(), smusso=0.002)
    for p in (a, b): G.asse(L, "ferro", p + n * z, p - n * 0.03, 0.022, 0.008, (b - a), C.n(), smusso=0.002)


def liquido(C, mat, X, Y, msk, z):
    L = C.L; idx = np.arange(X.size).reshape(X.shape); F = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1)
    mc = msk[:-1, :-1] & msk[1:, :-1] & msk[1:, 1:] & msk[:-1, 1:]
    if mc.any(): L.aggiungi(mat, np.stack([X, Y, np.broadcast_to(z, X.shape)], -1).reshape(-1, 3), F[mc].reshape(-1, 4), np.stack([X, Y], -1).reshape(-1, 2))


def riempi(C, dentro, larg, xa, xb, zf, zt, alghe):
    """Contenuto: larg(z) = mezza larghezza della conca alla quota z (fondo zf, orlo zt). Pastone a grumi, acqua torbida, avanzi, o crosta secca."""
    L, rr = C.L, C.rr
    if dentro == "vuoto_e_sporco": zl = zf + 0.012; mat = "crosta"
    elif dentro == "avanzi_e_bucce": zl = zf + (zt - zf) * 0.3; mat = "pastone"
    else: zl = zf + (zt - zf) * rr.uniform(0.45, 0.75); mat = "pastone" if dentro == "pastone" else "acqua_torbida"
    w = larg(zl) - 0.004
    if w <= 0.01: return
    du = 0.02; X, Y = np.meshgrid(np.arange(xa + 0.004, xb - 0.004 + 1e-6, du), np.linspace(-w, w, max(3, int(2 * w / du) + 1)), indexing="ij")
    Z = np.full(X.shape, zl)
    if mat == "pastone": Z = Z + 0.006 * rumore(*X.shape, 3, 3, C.n()) * smooth(0, 0.03, w - np.abs(Y))
    liquido(C, mat, X, Y, np.ones(X.shape, bool), Z)
    if mat == "pastone":                                                       # grumi e bucce che affiorano
        for _ in range(int(rr.integers(10, 25))):
            G.sasso(L, "pastone", [rr.uniform(xa + 0.05, xb - 0.05), rr.uniform(-w * 0.8, w * 0.8), zl], rr.uniform(0.012, 0.03, 3) * [1.4, 1, 0.5], C.n(), sud=1)
    if dentro == "avanzi_e_bucce":
        for _ in range(int(rr.integers(4, 9))):                                 # rape e bietole spezzate
            c = [rr.uniform(xa + 0.08, xb - 0.08), rr.uniform(-w * 0.6, w * 0.6), zl + 0.01]; r_ = rr.uniform(0.025, 0.045)
            G.tornio(L, "rapa" if rr.random() < 0.6 else "rapa_viola", [(0.0, -r_ * 0.6), (r_ * 0.8, -r_ * 0.4), (r_, 0.0), (r_ * 0.7, r_ * 0.5), (0.0, r_ * 0.6)], c, k=12, seme=C.n(), irr=0.08)
        for _ in range(int(rr.integers(10, 20))):                               # bucce: strisce curve sottili
            c = np.array([rr.uniform(xa + 0.05, xb - 0.05), rr.uniform(-w * 0.8, w * 0.8), zl + 0.004]); a = rr.uniform(0, math.pi); l_ = rr.uniform(0.04, 0.09)
            t = np.linspace(-0.5, 0.5, 5)[:, None]; d = np.array([math.cos(a), math.sin(a), 0.0])
            G.estrudi(L, "buccia", c + d * l_ * t + np.array([0, 0, 0.012]) * (t ** 2 * 4), G.rettangolo(0.015, 0.002, 0.0005), su=[0, 0, 1], tappi=False)
    return zl


def trogolo(C, R, SC, estrai, estrai_molti, misura, avvisi):
    L, rr = C.L, C.rr
    tipo = estrai("tipo", "forma_base", "tipo")
    sopra_ok = ["niente", "stecche_o_bastone_girevole"] if tipo == "trogoletto_per_polli" else ["niente", "traverse_contro_i_piedi"]
    sopra = estrai("sopra", "struttura", "sopra", ammessi=sopra_ok)
    dentro = estrai("dentro", "sopra_addosso", "dentro")
    seg_ok = ["crepa_con_graffa", "bordo_consumato", "alghe_verdi", "fango_e_impronte", "niente"]
    if dentro not in ("acqua", "pastone"): seg_ok.remove("alghe_verdi")
    segni = estrai_molti("segni", "sopra_addosso", "segni", ammessi=seg_ok)
    appoggio = estrai("appoggio", "attorno", "appoggio")
    suolo = estrai("suolo", "attorno", "suolo")
    vicino = estrai("vicino", "attorno", "vicino")
    legno, finitura, stato = C.legno_scelto, C.finitura, C.stato
    Lt = misura("lungo"); W = misura("larghezza"); H = misura("altezza")
    if tipo == "trogoletto_per_polli": Lt = min(max(Lt, 0.6), 1.0); W = min(W, 0.22); H = min(max(H, 0.1), 0.18)
    if tipo == "mezza_botte": Lt = min(max(Lt, 0.7), 1.0); W = max(W, 0.5); H = W / 2
    if tipo == "pietra_scavata": Lt = min(Lt, 1.8); H = max(H, 0.25)
    if tipo == "assi_a_v": Lt = min(max(Lt, 0.9), 1.6); H = min(max(H, 0.18), 0.28); W = 2 * (H - 0.05) + 0.06          # due assi a 90°: larga il doppio della profondità
    m = dict(lungo=round(Lt, 2), larghezza=round(W, 2), altezza=round(H, 2))
    sc = dict(tipo=tipo, sopra=sopra, dentro=dentro, segni=segni, appoggio=appoggio, suolo=suolo, vicino=vicino, legno=legno, finitura=finitura, stato=stato)
    materiali(C, C.PI)
    crepa = "crepa_con_graffa" in segni; consumato = "bordo_consumato" in segni; alghe = "alghe_verdi" in segni
    x0, x1 = -Lt / 2, Lt / 2
    GX0, GX1, GY0, GY1 = x0 - 0.9, x1 + 0.9, -1.1, 1.0
    z0 = {"a_terra": 0.0, "su_pietre": 0.07, "interrato_a_meta": -0.4 * H}[appoggio]
    tipo_suolo = {"fango": "fango", "terra_battuta": "terra_battuta", "lastre_e_ciottoli": "terra_battuta"}[suolo]
    if appoggio == "interrato_a_meta":                                         # il suolo sale attorno al trogolo come un argine di terra
        Wb = W / 2 + 0.05
        def zfn(X, Y):
            dx = np.maximum(np.abs(X) - Lt / 2, 0); dy = np.maximum(np.abs(Y) - Wb, 0); d = np.hypot(dx, dy)
            return 0.04 * np.exp(-(d / 0.25) ** 2) * (d > 0.005)
        C.suolo(GX0, GX1, GY0, GY1, tipo_suolo, sterco=0.15, z=zfn)
    else:
        C.suolo(GX0, GX1, GY0, GY1, tipo_suolo, sterco=0.15)
    if suolo == "lastre_e_ciottoli":                                           # lastre posate attorno, ciottoli fra le lastre, il trogolo nel mezzo
        y = GY0 + 0.15
        while y < GY1 - 0.15:
            x = GX0 + 0.15 + rr.uniform(0, 0.1)
            while x < GX1 - 0.15:
                w_ = rr.uniform(0.2, 0.36); d_ = rr.uniform(0.16, 0.3)
                if not (abs(x) < Lt / 2 + 0.05 + w_ / 2 and abs(y) < W / 2 + 0.05 + d_ / 2):
                    G.sasso(L, "pietra", [x, y + rr.normal(0, 0.015), 0.004], [w_ * 0.95, d_ * 0.95, 0.04], C.n(), piatto=1, sud=2, squadra=0.55)
                    for _ in range(int(rr.integers(0, 3))):
                        G.sasso(L, "pietra", [x + w_ * 0.5 + 0.02, y + rr.uniform(-d_, d_) * 0.5, 0.0], rr.uniform(0.025, 0.045, 3) * [1, 1, 0.6], C.n(), sud=1)
                x += w_ + rr.uniform(0.02, 0.05)
            y += rr.uniform(0.2, 0.3)
    if "fango_e_impronte" in segni:
        fango_impronte(C, x0 - 0.7, x1 + 0.7, max(-W / 2 - 1.0, GY0 + 0.05), -W / 2 + 0.05)
        if rr.random() < 0.6: fango_impronte(C, x0 - 0.5, x1 + 0.5, W / 2 - 0.05, min(W / 2 + 0.7, GY1 - 0.05))
    if appoggio == "su_pietre":
        for xx in (x0 + min(0.2, Lt * 0.15), x1 - min(0.2, Lt * 0.15)):
            G.sasso(L, "pietra", [xx, 0, 0.0], [0.11, W * 0.45, z0 + 0.01], C.n(), piatto=1, sud=2, squadra=0.5)
    zt = z0 + H + (0.07 if tipo == "assi_a_v" else 0.0); mat_bordo = "asse_lucida" if consumato else "asse"
    if tipo == "pietra_scavata":
        # blocco unico scolpito: campo di quote fitto (pareti, orlo, conca coi segni dello scalpello, sbrecciature e crepa)
        du = 0.008; mg = 0.03
        X, Y = np.meshgrid(np.arange(x0 - mg, x1 + mg + 1e-6, du), np.arange(-W / 2 - mg, W / 2 + mg + 1e-6, du), indexing="ij")
        rq = 0.025                                                             # spigoli arrotondati in pianta
        qx = np.maximum(np.abs(X) - (Lt / 2 - rq), 0); qy = np.maximum(np.abs(Y) - (W / 2 - rq), 0)
        dout = rq - np.hypot(qx, qy) - np.minimum(np.maximum(np.abs(X) - (Lt / 2 - rq), np.abs(Y) - (W / 2 - rq)), 0) + 0.004 * rumore(*X.shape, 20, 20, C.n())
        tw = rr.uniform(0.045, 0.07); fondo = zt - (H - rr.uniform(0.07, 0.1))
        ri = 0.04
        qx = np.maximum(np.abs(X) - (Lt / 2 - tw - ri), 0); qy = np.maximum(np.abs(Y) - (W / 2 - tw - ri), 0)
        din = ri - np.hypot(qx, qy) - np.minimum(np.maximum(np.abs(X) - (Lt / 2 - tw - ri), np.abs(Y) - (W / 2 - tw - ri)), 0)
        conca = np.clip(din / 0.035, 0, 1) ** 0.5                                # sezione arrotondata della conca
        Z = zt - (zt - fondo) * conca
        Z = Z - 0.004 * rumore(*X.shape, 10, 10, C.n()) * (Z > zt - 0.01)
        scal = 0.0025 * np.sin((X * 0.8 + Y) * 2 * math.pi / 0.022 + 2 * rumore(*X.shape, 25, 25, C.n())) * (din > 0)   # colpi di scalpello a righe oblique
        Z = Z + scal * (0.6 + 0.4 * rumore(*X.shape, 8, 8, C.n()))
        nch = int(rr.integers(4, 9)) if consumato or stato == "logoro" else int(rr.integers(1, 3))
        for _ in range(nch):                                                    # sbrecciature dello spigolo esterno (caso reale)
            s_ = rr.integers(4); r_ = rr.uniform(0.03, 0.08); de = rr.uniform(0.02, 0.05)
            cx = rr.uniform(x0, x1) if s_ < 2 else (x0 if s_ == 2 else x1); cy = (-W / 2 if s_ == 0 else W / 2) if s_ < 2 else rr.uniform(-W / 2, W / 2)
            dd = np.hypot((X - cx) / r_, (Y - cy) / (r_ * 0.8)); Z = Z - de * np.clip(1 - dd, 0, 1) ** 0.7 * (1 + 0.3 * rumore(*X.shape, 4, 4, C.n()))
        if crepa:                                                               # crepa attraverso la parete lunga davanti, con la graffa impiombata
            xc = rr.uniform(x0 + 0.25, x1 - 0.25); cline = np.abs(X - xc - 0.03 * np.sin(Y * 30) - 0.01 * rumore(*X.shape, 4, 4, C.n())) < 0.004
            fes = cline & (Y < 0); Z = np.where(fes, Z - 0.015, Z)
        Z = np.where(dout > 0, Z, z0 - 0.02)
        k = np.clip(dout / 0.006, 0, 1); Z = z0 - 0.02 + (Z - z0 + 0.02) * k ** 0.25
        Hn = zt - Z; top_rails = (x0 + 0.05, x1 - 0.05, W / 2 - 0.01)
        G.foglio(L, "pietra_trogolo", X.shape[0], X.shape[1], np.stack([X, Y, Z], -1), np.stack([X + 0.5 * Hn * np.sign(Y), Y + 0.5 * Hn * np.sign(X)], -1))
        if crepa:
            wb = W / 2 - tw / 2
            graffa(C, [xc - 0.05, -wb, 0], [xc + 0.05, -wb, 0], zt + 0.004)
            for xx in (xc - 0.05, xc + 0.05): G.tornio(L, "piombo", [(0.0, 0.0), (0.016, 0.0), (0.014, 0.003), (0.0, 0.004)], [xx, -wb, zt - 0.001], k=10)
        zl = riempi(C, dentro, lambda z: W / 2 - tw - 0.03, x0 + tw + 0.03, x1 - tw - 0.03, fondo, zt, alghe)
        if alghe and zl is not None:                                            # riga verde sulle pareti della conca all'altezza dell'acqua
            band = (Z > zl - 0.06) & (Z < zl + 0.025) & (din > 0.002)
            band = band & (rumore(*X.shape, 4, 4, C.n()) > -0.6)
            idx = np.arange(X.size).reshape(X.shape); F = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1)
            mc = band[:-1, :-1] & band[1:, :-1] & band[1:, 1:] & band[:-1, 1:]
            if mc.any(): L.aggiungi("alghe", np.stack([X, Y, Z + 0.0015], -1).reshape(-1, 3), F[mc].reshape(-1, 4), np.stack([X, Y], -1).reshape(-1, 2))
    elif tipo == "tronco_scavato":
        xi0, xi1, hci, zc, ri = tronco_scavato(C, x0, x1, W, zt, mat_bordo, r=W / 2 + 0.03, parete=rr.uniform(0.04, 0.06), testa=rr.uniform(0.07, 0.12))
        if consumato:                                                           # schegge chiare dove i denti e i musi hanno mangiato l'orlo
            for _ in range(int(rr.integers(8, 16))):
                s_ = rr.choice([-1, 1]); xx = rr.uniform(xi0, xi1)
                G.sasso(L, "testa_tronco", [xx, s_ * (hci + 0.006), zt - 0.004], [rr.uniform(0.015, 0.04), 0.008, 0.01], C.n(), sud=1)
        if crepa:                                                               # spacco dalla testa lungo il piano di taglio, con la graffa a cavallo
            s_ = rr.choice([-1, 1]); xe = x1 if s_ > 0 else x0; lc = rr.uniform(0.2, 0.45); yc = rr.choice([-1, 1]) * (hci + 0.02)
            t = np.linspace(0, 1, 10)[:, None]; P = np.c_[xe - s_ * lc * t[:, 0], yc + 0.006 * np.sin(t[:, 0] * 9), np.full(10, zt + 0.0012)]
            G.estrudi(L, "buio_crepa", P, G.rettangolo(0.006, 0.001, 0.0002), scala=np.c_[1 - 0.8 * t[:, 0], np.ones(10)], su=[0, 0, 1], tappi=False)
            ri_ = W / 2 + 0.03
            V = np.array([[xe + s_ * 0.0012, yc, zt + 0.001], [xe + s_ * 0.0012, yc + 0.004, zc - ri_ * 0.6], [xe + s_ * 0.0012, yc - 0.004, zc - ri_ * 0.6]])
            L.aggiungi("buio_crepa", V, [[0, 1, 2] if s_ > 0 else [0, 2, 1]], V[:, 1:])
            xg = xe - s_ * lc * 0.45; graffa(C, [xg, yc - 0.05, 0], [xg, yc + 0.05, 0], zt + 0.004)
        zl = riempi(C, dentro, lambda z: math.sqrt(max(ri ** 2 - (z - zc) ** 2, 0)), xi0, xi1, zc - ri + 0.01, zt, alghe)
        if alghe and zl is not None:
            aw = math.asin(min(1, math.sqrt(max(ri ** 2 - (zl - zc) ** 2, 0)) / ri))
            for s_ in (-1, 1):
                aa = np.linspace(aw - 0.25, aw + 0.12, 5) * s_
                Xa, Aa = np.meshgrid(np.linspace(xi0, xi1, 30), aa, indexing="ij")
                Rr = ri - 0.0015; P = np.stack([Xa, Rr * np.sin(Aa), zc - Rr * np.cos(Aa)], -1)
                G.foglio(L, "alghe", Xa.shape[0], Xa.shape[1], P if s_ > 0 else P[:, ::-1], np.stack([Xa, Aa * ri], -1))
        top_rails = (x0 + 0.1, x1 - 0.1, hci + 0.02)
    elif tipo == "assi_a_v":
        # due assi a 90° (V) inchiodate fra due testate a cinque lati che fanno anche da piedi
        tb = 0.03; hv = H - 0.05; zb = zt - hv                                   # fondo della V
        wv = hv * math.sqrt(2)
        for s_ in (-1, 1):
            nrm = np.array([0, s_ * 0.7071, -0.7071]); ym = s_ * hv / 2; zm = zb + hv / 2
            off = -nrm * tb / 2
            G.asse(L, "asse2" if s_ < 0 else "asse", [x0 + 0.04, ym + off[1], zm + off[2]], [x1 - 0.04, ym + off[1], zm + off[2]], wv + 0.02, tb, -nrm * -1, C.n(), smusso=0.006)
            if consumato:                                                       # orlo arrotondato e lucido dai musi
                G.verga(L, "asse_lucida", np.linspace([x0 + 0.06, s_ * (hv + 0.012), zt + 0.003], [x1 - 0.06, s_ * (hv + 0.012), zt + 0.003], 8), 0.012, C.n(), rastrema=0.0, k=7)
            for xx in (x0 + 0.02, x1 - 0.02):                                    # chiodi nelle testate
                for t_ in (0.3, 0.75):
                    chiodo(C, [xx + np.sign(xx) * 0.022, s_ * hv * t_, zb + hv * t_ + 0.01], [np.sign(xx), 0, 0], 0.006)
        hp = zb - 0.03 - z0                                                     # pattini: la V poggia su due ceppi squadrati messi di traverso
        for xx in (x0 + 0.02, x1 - 0.02):                                      # (caso reale: trogoli a V dei porcili su due travetti a terra)
            o = 0.035; prof = np.array([[-(hv + o), zt + 0.045], [-(hv + o), zt - 0.01], [-0.04, zb - 0.03], [0.04, zb - 0.03], [hv + o, zt - 0.01], [hv + o, zt + 0.045]])
            prof = np.c_[prof[:, 1], -prof[:, 0]]                                # estrudi: 1ª colonna sul verso «su» (z), 2ª su x×z (−y)
            G.estrudi(L, "asse", np.array([[xx - 0.025 * np.sign(xx) + 0.0, 0, 0], [xx + 0.03 * np.sign(xx), 0, 0]])[::int(np.sign(xx))], prof, su=[0, 0, 1], tappi=True)   # testata a V che segue le assi
            yl = hv + 0.16 + rr.uniform(0, 0.06); dx = rr.normal(0, 0.02)
            G.asse(L, "asse2", [xx + dx, -yl, z0 + hp / 2], [xx + dx + rr.normal(0, 0.03), yl, z0 + hp / 2], 0.085, hp + 0.004, [0, 0, 1], C.n(), smusso=0.008, storta=0.004)
            for s_ in (-1, 1):                                                  # zeppe che tengono la V dritta sul pattino
                yz = s_ * 0.06; G.asse(L, "asse", [xx + dx - 0.04, yz, z0 + hp + 0.012], [xx + dx + 0.04, yz, z0 + hp + 0.012], 0.03, 0.025, [0, s_ * 0.6, 0.8], C.n(), smusso=0.004)
        if crepa:                                                               # asse fessa tenuta da una bandella di ferro inchiodata di traverso
            s_ = rr.choice([-1, 1]); xc = rr.uniform(x0 + 0.25, x1 - 0.25); nrm = np.array([0, s_ * 0.7071, -0.7071])
            a = np.array([xc - 0.15, s_ * hv * 0.55, zb + hv * 0.55]) - nrm * 0.0015; b = a + [0.3, 0, 0]
            G.estrudi(L, "buio_crepa", np.linspace(a, b, 6) + np.c_[np.zeros(6), np.sin(np.linspace(0, 6, 6)) * 0.004 * s_, np.sin(np.linspace(0, 6, 6)) * 0.004], G.rettangolo(0.004, 0.001, 0.0002), su=-nrm, tappi=False)
            ferro(C)
            c = np.array([xc, s_ * (hv * 0.55 + 0.012), zb + hv * 0.55 - 0.012])
            G.asse(L, "ferro", c - [0, s_ * 0.06, 0.06], c + [0, s_ * 0.06, 0.06], 0.03, 0.004, np.array([0, -s_, 1]) / 1.414, C.n(), smusso=0.001)
        zl = riempi(C, dentro, lambda z: max(z - zb, 0) - 0.005, x0 + 0.06, x1 - 0.06, zb, zt, alghe)
        if alghe and zl is not None:
            for s_ in (-1, 1):
                for dz in (0.0,):
                    a = np.array([x0 + 0.06, s_ * (zl - zb + 0.004), zl + 0.004]); b = np.array([x1 - 0.06, s_ * (zl - zb + 0.004), zl + 0.004])
                    G.asse(L, "alghe", a, b, 0.05, 0.001, np.array([0, -s_, 1]) / 1.414, C.n(), smusso=0.0003)
        top_rails = (x0 + 0.08, x1 - 0.08, zt - 0.03)
    elif tipo == "mezza_botte":
        # botte segata per il lungo e coricata: doghe curve, teste a mezzo disco incassate, cerchi a metà (ferro o nocciolo)
        Rm = W / 2; Re = Rm * 0.9; zc = zt; nd = int(rr.integers(8, 11)); t = np.linspace(0, 1, 9)
        for k in range(nd):
            a0 = math.pi + (k + rr.uniform(-0.04, 0.04)) / nd * math.pi; a1 = math.pi + (k + 1) / nd * math.pi; am = (a0 + a1) / 2
            rk = Re + (Rm - Re) * np.sin(math.pi * t)
            P = np.c_[x0 + t * Lt, -rk * np.cos(am), zc + rk * np.sin(am)]
            wv = (a1 - a0) * rk - 0.003; tg = np.array([0, math.sin(am), math.cos(am)])
            G.estrudi(L, "asse" if k % 3 else "asse2", P, G.rettangolo(1.0, 0.02, 0.003), scala=np.c_[wv, np.ones(9)], su=tg, tappi=True)
        for xx, s_ in ((x0 + 0.035, 1), (x1 - 0.035, -1)):                      # teste incassate nel capruggine
            rh = Re + (Rm - Re) * math.sin(math.pi * 0.035 / Lt) - 0.015; aa = np.linspace(math.pi, 2 * math.pi, 15)
            V = np.vstack([np.c_[np.full(15, xx), -rh * np.cos(aa), zc + rh * np.sin(aa)], [xx, 0, zc]])
            L.aggiungi("asse2", V, [[i, i + 1, 15] if s_ > 0 else [i + 1, i, 15] for i in range(14)], V[:, 1:])
        cf = rr.random() < 0.5
        if cf: ferro(C)
        for tt in (0.1, 0.27, 0.73, 0.9):
            rk = Re + (Rm - Re) * math.sin(math.pi * tt) + 0.006; aa = np.linspace(math.pi, 2 * math.pi, 17)
            P = np.c_[np.full(17, x0 + tt * Lt), -rk * np.cos(aa), zc + rk * np.sin(aa)]
            G.estrudi(L, "ferro" if cf else C.verga_mat(), P, G.rettangolo(0.03 if cf else 0.022, 0.006 if cf else 0.012, 0.001), su=[1, 0, 0], tappi=True)
        for _ in range(2):                                                      # zeppe sotto perché non dondoli
            s_ = rr.choice([-1, 1]); G.sasso(L, "pietra", [rr.uniform(x0 + 0.1, x1 - 0.1), s_ * Rm * 0.55, z0 + 0.02], [0.05, 0.04, 0.035], C.n(), sud=1)
        if consumato:
            for s_ in (-1, 1): G.verga(L, "asse_lucida", np.linspace([x0 + 0.04, s_ * (Rm + 0.004), zc + 0.002], [x1 - 0.04, s_ * (Rm + 0.004), zc + 0.002], 8), 0.011, C.n(), rastrema=0.0, k=7)
        if crepa:                                                               # doga fessa con una graffa
            xc = rr.uniform(x0 + 0.2, x1 - 0.2); graffa(C, [xc - 0.05, -Rm * 0.75, zc - Rm * 0.66], [xc + 0.05, -Rm * 0.75, zc - Rm * 0.66], 0.006, nrm=(0, -0.75, -0.66))
            G.estrudi(L, "buio_crepa", np.c_[np.linspace(xc - 0.12, xc + 0.14, 6), np.full(6, -Rm * 0.76), zc - Rm * 0.67 + 0.003 * np.sin(np.arange(6))], G.rettangolo(0.004, 0.001, 0.0002), su=[0, -0.75, -0.66], tappi=False)
        Ri = Re - 0.02
        zl = riempi(C, dentro, lambda z: math.sqrt(max(Ri ** 2 - (z - zc) ** 2, 0)), x0 + 0.06, x1 - 0.06, zc - Ri, zt - 0.03, alghe)
        if alghe and zl is not None:
            aw = math.acos(min(1, (zc - zl) / Ri))
            for s_ in (-1, 1):
                Xa, Aa = np.meshgrid(np.linspace(x0 + 0.06, x1 - 0.06, 20), np.linspace(aw - 0.2, aw + 0.1, 5) * s_, indexing="ij")
                Rr = Ri - 0.001; P = np.stack([Xa, Rr * np.sin(Aa), zc - Rr * np.cos(Aa)], -1)
                G.foglio(L, "alghe", Xa.shape[0], Xa.shape[1], P if s_ > 0 else P[:, ::-1], np.stack([Xa, Aa], -1))
        top_rails = (x0 + 0.08, x1 - 0.08, Rm + 0.02)
    else:
        # trogoletto per polli: fondo, sponde leggermente aperte, testate più alte col bastone girevole o le stecche sopra
        tb = 0.018; zb = z0 + 0.01; hs = H - 0.02; wf = W
        G.asse(L, "asse", [x0 + 0.02, 0, zb + tb / 2], [x1 - 0.02, 0, zb + tb / 2], wf, tb, [0, 0, 1], C.n(), smusso=0.003)
        for s_ in (-1, 1):
            nrm = np.array([0, s_, -0.15]); nrm /= np.linalg.norm(nrm)
            G.asse(L, mat_bordo if s_ < 0 else "asse2", [x0 + 0.02, s_ * (wf / 2 + tb / 2 + 0.008), zb + hs / 2 + 0.008], [x1 - 0.02, s_ * (wf / 2 + tb / 2 + 0.008), zb + hs / 2 + 0.008], hs, tb, nrm, C.n(), smusso=0.003)
        ht = hs + rr.uniform(0.08, 0.14)
        for xx in (x0 + 0.01, x1 - 0.01):
            G.asse(L, "asse", [xx, 0, zb], [xx, 0, zb + ht], wf + 2 * tb + 0.03, 0.02, [1, 0, 0], C.n(), smusso=0.003)
            for s_ in (-1, 1): chiodo(C, [xx + np.sign(xx) * 0.012, s_ * (wf / 2 + 0.01), zb + hs * 0.5], [np.sign(xx), 0, 0], 0.005)
        if sopra == "stecche_o_bastone_girevole":
            if rr.random() < 0.55:                                               # bastone girevole: le galline non ci salgono sopra
                G.verga(L, "palo", np.linspace([x0 - 0.01, 0, zb + ht - 0.035], [x1 + 0.01, 0, zb + ht - 0.035], 8), 0.016, C.n(), rastrema=0.0, k=8)
            else:                                                               # coperchio a stecche con le fessure per la testa
                for xx in np.arange(x0 + 0.06, x1 - 0.04, rr.uniform(0.055, 0.07)):
                    G.asse(L, "asse2", [xx, -wf / 2 - 0.02, zb + hs + 0.03], [xx, wf / 2 + 0.02, zb + hs + 0.03], 0.022, 0.012, [0, 0, 1], C.n(), smusso=0.002)
                for s_ in (-1, 1): G.asse(L, "asse", [x0 + 0.02, s_ * (wf / 2 + 0.01), zb + hs + 0.018], [x1 - 0.02, s_ * (wf / 2 + 0.01), zb + hs + 0.018], 0.03, 0.014, [0, 0, 1], C.n(), smusso=0.002)
        if crepa:
            xc = rr.uniform(x0 + 0.15, x1 - 0.15)
            G.estrudi(L, "buio_crepa", np.c_[np.linspace(xc - 0.1, xc + 0.12, 6), np.full(6, -(wf / 2 + tb + 0.009)), zb + hs * 0.5 + 0.004 * np.sin(np.arange(6))], G.rettangolo(0.004, 0.001, 0.0002), su=[0, -1, 0], tappi=False)
            graffa(C, [xc, -(wf / 2 + tb + 0.009), zb + hs * 0.25], [xc, -(wf / 2 + tb + 0.009), zb + hs * 0.75], 0.002, nrm=(0, -1, 0))
        if consumato:
            for _ in range(int(rr.integers(5, 10))):                             # beccate: schegge chiare sul filo della sponda
                G.sasso(L, "testa_tronco", [rr.uniform(x0 + 0.05, x1 - 0.05), -(wf / 2 + 0.017), zb + hs + 0.006], [0.012, 0.006, 0.006], C.n(), sud=1)
        zl = riempi(C, dentro, lambda z: wf / 2 - 0.004, x0 + 0.04, x1 - 0.04, zb + tb, zb + hs, alghe)
        if alghe and zl is not None:
            for s_ in (-1, 1): G.asse(L, "alghe", [x0 + 0.04, s_ * (wf / 2 - 0.001), zl + 0.008], [x1 - 0.04, s_ * (wf / 2 - 0.001), zl + 0.008], 0.025, 0.001, [0, -s_, 0], C.n(), smusso=0.0003)
        top_rails = None
    if sopra == "traverse_contro_i_piedi":
        # traverse inchiodate di traverso ogni 30-40 cm: i maiali mangiano fra una e l'altra ma non entrano coi piedi
        if top_rails is None: top_rails = (x0 + 0.08, x1 - 0.08, W / 2 + 0.02)
        xa, xb, hw = top_rails
        for xx in np.arange(xa + 0.15, xb - 0.1, rr.uniform(0.3, 0.4)):
            if finitura == "con_corteccia": G.verga(L, "palo_corteccia", np.linspace([xx, -hw - 0.02, zt + 0.02], [xx + rr.normal(0, 0.01), hw + 0.02, zt + 0.02], 5), 0.02, C.n(), rastrema=0.1, k=7)
            else: G.asse(L, "palo", [xx, -hw - 0.02, zt + 0.018], [xx, hw + 0.02, zt + 0.018], 0.04, 0.035, [0, 0, 1], C.n(), smusso=0.006)
            if tipo != "pietra_scavata":
                for s_ in (-1, 1): chiodo(C, [xx, s_ * (hw - 0.005), zt + 0.04], [0, 0, 1], 0.007)
            else:                                                               # sulla pietra le traverse stanno in incastri col piombo
                for s_ in (-1, 1): G.tornio(L, "piombo", [(0.0, 0.0), (0.03, 0.0), (0.028, 0.004), (0.0, 0.005)], [xx, s_ * (hw - 0.03), zt - 0.001], k=10)
    if vicino == "secchio_del_pastone":
        C.secchio([rr.uniform(x0, x1) * 0.6, -W / 2 - rr.uniform(0.35, 0.55), 0.0])
    elif vicino == "sassola_di_legno":                                          # sassola: ciotola di legno col manico, appoggiata sull'orlo o a terra
        sull = rr.random() < 0.5
        c = np.array([rr.uniform(x0 + 0.2, x1 - 0.2), (W / 2 + 0.25) if not sull else 0.0, 0.0 if not sull else zt + 0.005])
        if sull and tipo in ("assi_a_v", "trogoletto_per_polli"): c[2] = zt + 0.04
        r_ = 0.075
        G.tornio(L, "asse", [(0.0, 0.0), (r_ * 0.6, 0.0), (r_, 0.04), (r_ * 0.92, 0.045), (r_ * 0.55, 0.008), (0.0, 0.008)], c, k=18, seme=C.n(), irr=0.03)
        a = rr.uniform(0, 2 * math.pi); d = np.array([math.cos(a), math.sin(a), 0.25])
        G.asse(L, "asse", c + d * r_ * 0.9 + [0, 0, 0.035], c + d * (r_ + 0.2) + [0, 0, 0.05], 0.03, 0.018, [0, 0, 1], C.n(), smusso=0.005)
    if dentro == "avanzi_e_bucce" or tipo == "trogoletto_per_polli":
        C.fili_paglia([0, 0], 0.9, 60)
    righe = [f"{tipo.replace('_', ' ')}" + (f" · {sopra.replace('_', ' ')}" if sopra != "niente" else ""),
             f"dentro: {dentro.replace('_', ' ')} · " + (", ".join(x.replace("_", " ") for x in segni if x != "niente") or "niente"),
             f"{appoggio.replace('_', ' ')} · {suolo.replace('_', ' ')} · vicino: {vicino.replace('_', ' ')} · {stato} · {legno}"]
    return sc, m, righe, [GX1 - GX0, GY1 - GY0, max(H + 0.4, 0.8)]
