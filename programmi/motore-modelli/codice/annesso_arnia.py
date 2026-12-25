# Arnie e apiari: costruttore per annesso.py (ANNESSO=arnia). Thread «Creare annessi e cortili», 25/12.
# Tipi dalla scheda ricerca-reale/schede-variabili/arnia.json: bugno di paglia a cordoni (spirale di cordoni legati col rovo spaccato),
# tronco cavo in piedi con la porta di tavola, bugno di vimini intonacato d'argilla e sterco, cassetta di assi; appoggiati su una panca,
# nelle nicchie di un muro a secco (bee boles), su pietre o sotto un apiario coperto. Dai casi reali dei bugni vecchi: paglia ingrigita
# e sfrangiata in cima, cappuccio di paglia contro la pioggia, intonaco caduto che scopre il vimini, macchia scura di propoli alla portina.
# Le api non ci sono (thread degli animali). Fronte verso y<0, suolo a z=0.
import math
import numpy as np
import annesso_geo as G
from annesso_geo import lin, smooth, rumore
from annesso_capanno import chiodo


def materiali(C):
    L = C.L
    if "paglia_bugno" in L.mat: return
    L.materiale("paglia_bugno", G.t_paglia(C.n(), 0.5))
    t = G.t_paglia(C.n(), 1.0); t["col"] = t["col"] * 0.45 + np.mean(t["col"], -1, keepdims=True) * 0.35; L.materiale("paglia_bugno_grigia", t)
    t = G.t_paglia(C.n(), 0.7); t["col"] = t["col"] * np.array([0.5, 0.36, 0.22]); t["ruvido"] = 0.35; L.materiale("propoli", t)
    L.materiale("rovo", G.t_tinta([0.46, 0.31, 0.19], 0.6)); L.materiale("rovo2", G.t_tinta([0.36, 0.24, 0.15], 0.6))
    L.materiale("argilla_bugno", G.t_argilla(C.n(), calce=False, stato=C.st))
    L.materiale("buio_arnia", G.t_tinta([0.04, 0.03, 0.02], 0.95))
    L.materiale("coccio", G.t_tinta([0.6, 0.34, 0.22], 0.7))
    g = rumore(128, 128, 6, 6, C.n())
    L.materiale("muschio_arnia", dict(col=lin(np.array([0.26, 0.34, 0.11])) * (1 + 0.25 * g)[..., None], alt=0.002 * g, tile=(0.2, 0.2), ruvido=0.9, forza=0.6))
    for nome, col in (("fiore_giallo", [0.85, 0.72, 0.15]), ("fiore_bianco", [0.88, 0.87, 0.8]), ("fiore_viola", [0.5, 0.35, 0.65])): L.materiale(nome, G.t_tinta(col, 0.6))
    if "testa_tronco" not in L.mat: L.materiale("testa_tronco", G.t_testa(C.n(), C.LG, C.st))


def meridiano(R, H, k=60, svaso=0.05):
    """Profilo a cupola del bugno: tabella (s, r, z) lungo il meridiano, dalla base al colmo; svaso = piede leggermente aperto."""
    t = np.linspace(0, 1, k); z = H * t
    r = R * np.sqrt(np.clip(1 - t ** 2.4, 0, 1)) * (1 + svaso * (1 - t) ** 6)
    r[-1] = 0.0
    s = np.r_[0, np.cumsum(np.hypot(np.diff(r), np.diff(z)))]
    return s, r, z


def bugno_paglia(C, c, R, H, grigio, propoli, portina, rot):
    """Cordoni di paglia a spirale (uno sopra l'altro lungo il meridiano), legature di rovo a cavallo di due cordoni, sfalsate di mezzo passo.
    Portina: buco nei primi cordoni (arco), fessura bassa o foro a metà; dietro, il buio dell'interno."""
    L, rr = C.L, C.rr; c = np.asarray(c, float)
    s_, r_, z_ = meridiano(R, H)
    rc = rr.uniform(0.015, 0.019); passo = 2 * rc * 0.93; S = s_[-1] - rc
    G.tornio(L, "buio_arnia", [(0.0, 0.004), (R * 0.86, 0.004)] + [(r * 0.86, z) for r, z in zip(r_[1:-1:4], z_[1:-1:4] * 0.95)] + [(0.0, H * 0.93)], c, k=16)
    # finestra della portina sul meridiano davanti (angolo -90° nel riferimento del bugno)
    fa = -math.pi / 2
    if portina == "ad_arco_in_basso": fin = lambda s, a: s < 0.075 and abs(math.remainder(a - fa, 2 * math.pi)) * R < 0.055 * math.sqrt(max(0.0, 1 - (s / 0.075) ** 2))
    elif portina == "fessura": fin = lambda s, a: s < passo * 0.9 and abs(math.remainder(a - fa, 2 * math.pi)) * R < 0.08
    else: fin = lambda s, a: abs(s - S * 0.4) < passo * 0.6 and abs(math.remainder(a - fa, 2 * math.pi)) * np.interp(S * 0.4, s_, r_) < 0.025
    def pos(s, a):
        r = np.interp(s, s_, r_); z = np.interp(s, s_, z_)
        return c + np.array([r * math.cos(a + rot), r * math.sin(a + rot), z + rc * 0.9])
    seg = []; mat_prec = None; theta = 0.0; sg = rr.uniform(0.35, 0.6)
    gr = lambda s, a: grigio and (s / S + 0.08 * math.sin(a * 3 + 1.3)) > sg
    pr = lambda s, a: propoli and (abs(math.remainder(a - fa, 2 * math.pi)) * R < 0.11) and (s < 0.15 if portina != "foro_a_meta" else abs(s - S * 0.4) < 0.07)
    def chiudi():
        if len(seg) >= 3:
            P = np.array(seg); n = len(P); sc = 1 + 0.08 * rumore(1, n, 1, 3, C.n())[0]
            G.estrudi(L, mat_prec, P, G.tondo(rc, 6, irr=0.06, seme=C.n()), scala=sc, tappi=True)
    while True:
        s = theta / (2 * math.pi) * passo
        if s > S: break
        r = max(np.interp(s, s_, r_), rc * 1.5)
        if fin(s, theta):
            chiudi(); seg = []; mat_prec = None
        else:
            m = "propoli" if pr(s, theta) else ("paglia_bugno_grigia" if gr(s, theta) else "paglia_bugno")
            if m != mat_prec and seg:
                p_last = seg[-1]; chiudi(); seg = [p_last]
            mat_prec = m; seg.append(pos(s, theta))
        theta += min(0.025 / r, 0.6)
    chiudi()
    # legature di rovo: anello piatto attorno a due cordoni vicini, ogni 4-5 cm sul giro, sfalsate fra un giro e l'altro
    nt = int(S / passo)
    for k in range(nt - 1):
        sk = (k + 0.5) * passo; r = np.interp(sk, s_, r_)
        if r < 0.03: break
        n_l = max(3, int(2 * math.pi * r / rr.uniform(0.04, 0.05))); off = (k % 2) * 0.5
        for j in range(n_l):
            a = (j + off + rr.normal(0, 0.08)) / n_l * 2 * math.pi
            if fin(sk, a) or fin(sk + passo, a): continue
            i0 = np.searchsorted(s_, sk); i0 = min(max(i0, 1), len(s_) - 1)
            tang = np.array([r_[i0] - r_[i0 - 1], z_[i0] - z_[i0 - 1]]); tang /= np.linalg.norm(tang) + 1e-9
            nrm = np.array([tang[1], -tang[0]])                                      # normale verso fuori nel piano del meridiano
            ca, sa = math.cos(a + rot), math.sin(a + rot)
            cen = pos(sk, a)
            ang = np.linspace(0, 2 * math.pi, 9)
            loop = [cen + (nrm[0] * np.array([ca, sa, 0]) + np.array([0, 0, nrm[1]])) * rc * 1.12 * math.cos(t) + (tang[0] * np.array([ca, sa, 0]) + np.array([0, 0, tang[1]])) * passo * 0.95 * math.sin(t) for t in ang]
            G.estrudi(L, "rovo" if rr.random() < 0.6 else "rovo2", np.array(loop), G.rettangolo(0.0055, 0.0012, 0.0004), tappi=False)
    # colmo: nodo di paglia legato
    G.tornio(L, "paglia_bugno_grigia" if grigio else "paglia_bugno", [(0.0, H + rc * 0.6), (rc * 2.2, H + rc * 0.4), (rc * 2.4, H - rc), (0.0, H - rc * 1.2)], c, k=12, seme=C.n(), irr=0.1)


def bugno_vimini(C, c, R, H, caduto, propoli, rot):
    """Bugno di vimini: ritti lungo i meridiani e vimini intrecciati a giri (dentro e fuori fra i ritti), coperto d'argilla e sterco;
    dove l'intonaco è caduto (caso reale) si vede il vimini. Portina ad arco in basso davanti."""
    L, rr = C.L, C.rr; c = np.asarray(c, float)
    s_, r_, z_ = meridiano(R, H * 1.05, svaso=0.02)
    G.tornio(L, "buio_arnia", [(0.0, 0.004), (R * 0.88, 0.004)] + [(r * 0.88, z) for r, z in zip(r_[1:-1:4], z_[1:-1:4] * 0.95)] + [(0.0, H * 0.95)], c, k=16)
    nr = int(rr.integers(14, 19)); fa = -math.pi / 2
    for j in range(nr):
        a = j / nr * 2 * math.pi + rot
        P = np.array([c + [r * math.cos(a), r * math.sin(a), z] for r, z in zip(r_[:-3:3], z_[:-3:3])])
        G.verga(L, C.verga_mat(), P, 0.006, C.n(), rastrema=0.4, k=5)
    S = s_[-1]; sp = 0.022
    for k, s in enumerate(np.arange(0.02, S - 0.05, sp)):
        r = np.interp(s, s_, r_); z = np.interp(s, s_, z_)
        aa = np.linspace(0, 2 * math.pi, max(16, int(2 * math.pi * r / 0.02)) + 1)
        rv = r + 0.006 * np.sin(aa * nr / 2 * 2 + k * math.pi)
        keep = ~((np.abs(np.remainder(aa - fa + math.pi, 2 * math.pi) - math.pi) * R < 0.05) & (s < 0.07))
        P = np.c_[c[0] + rv * np.cos(aa + rot), c[1] + rv * np.sin(aa + rot), np.full(len(aa), c[2] + z)]
        for part in np.split(np.arange(len(aa)), np.where(np.diff(keep.astype(int)) != 0)[0] + 1):
            if keep[part[0]] and len(part) > 2: G.estrudi(L, C.verga_mat(), P[part], G.tondo(0.0045, 5), tappi=True)
    # intonaco: foglio sopra il vimini, a grumi, con le macchie cadute
    A_, Sg = np.meshgrid(np.linspace(0, 2 * math.pi, 49), np.linspace(0, S, 22), indexing="ij")
    Rg = np.interp(Sg, s_, r_) + 0.013 + 0.004 * rumore(*A_.shape, 4, 4, C.n()); Zg = np.interp(Sg, s_, z_) + 0.006
    P = np.stack([c[0] + Rg * np.cos(A_ + rot), c[1] + Rg * np.sin(A_ + rot), c[2] + Zg], -1)
    da = np.abs(np.remainder(A_ - fa + math.pi, 2 * math.pi) - math.pi) * R
    tolto = (da < 0.065) & (Sg < 0.09)
    if caduto: tolto |= (rumore(*A_.shape, 5, 4, C.n()) > 0.55 + 0.5 * (Sg / S))     # cade di più in basso e sui fianchi
    msk = ~tolto
    idx = np.arange(A_.size).reshape(A_.shape); F = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1)
    mc = msk[:-1, :-1] & msk[1:, :-1] & msk[1:, 1:] & msk[:-1, 1:]
    L.aggiungi("argilla_bugno", P.reshape(-1, 3), F[mc].reshape(-1, 4), np.stack([A_ * R, Sg], -1).reshape(-1, 2))
    if propoli:
        for _ in range(6):
            a = fa + rr.normal(0, 0.12) + rot; s = rr.uniform(0.0, 0.11); r = np.interp(s, s_, r_) + 0.016
            G.sasso(L, "propoli", c + [r * math.cos(a), r * math.sin(a), np.interp(s, s_, z_) + 0.01], [0.02, 0.02, 0.005], C.n(), sud=1)


def tronco_cavo(C, c, R, H, portina, rot):
    """Tronco cavo in piedi: corteccia, testa tagliata in cima, porta di tavola lunga davanti (con la fessura o il foro di volo) e il piolo d'appoggio."""
    L, rr = C.L, C.rr; c = np.asarray(c, float)
    prof = [(R * (1.02 + 0.03 * rr.normal()), 0.0)] + [(R * (1 + 0.025 * math.sin(t * 7 + rr.uniform(0, 6))), t * H) for t in np.linspace(0.08, 1, 8)] + [(R * 0.99, H)]
    G.tornio(L, "palo_corteccia", prof, c, k=22, seme=C.n(), irr=0.04)
    C.testa(c + [0, 0, H + 0.002], [0, 0, 1], R * 0.97)
    a = -math.pi / 2; d = np.array([math.cos(a + rot), math.sin(a + rot), 0.0]); lat = np.array([-d[1], d[0], 0.0])
    zp0, zp1 = H * 0.18, H * 0.82; wp = R * 0.7
    G.asse(L, "asse", c + d * (R + 0.006) + [0, 0, zp0], c + d * (R + 0.006) + [0, 0, zp1], wp, 0.025, d, C.n(), smusso=0.005)
    for z in (zp0 + 0.04, zp1 - 0.04):                                         # cavicchi che tengono la porta
        G.verga(L, "palo", np.array([c + d * (R + 0.02) + lat * wp * 0.42 + [0, 0, z], c + d * (R + 0.045) + lat * wp * 0.42 + [0, 0, z]]), 0.008, C.n(), rastrema=0.0, k=6)
    zf = H * (0.45 if portina == "foro_a_meta" else 0.25)
    if portina == "fessura":
        G.asse(L, "buio_arnia", c + d * (R + 0.02) + [0, 0, zf - 0.04], c + d * (R + 0.02) + [0, 0, zf + 0.04], 0.012, 0.002, d, C.n(), smusso=0.0005)
    else:
        aa = np.linspace(0, 2 * math.pi, 13)[:-1]; ce = c + d * (R + 0.0195) + [0, 0, zf]
        V = np.vstack([ce + 0.018 * (np.cos(aa)[:, None] * lat + np.sin(aa)[:, None] * np.array([0, 0, 1.0])), ce])
        L.aggiungi("buio_arnia", V, [[k, (k + 1) % 12, 12] for k in range(12)], V[:, :2])
    G.verga(L, "palo", np.array([c + d * (R + 0.015) + [0, 0, zf - 0.035], c + d * (R + 0.09) + [0, 0, zf - 0.04]]), 0.007, C.n(), rastrema=0.1, k=6)
    return ce if portina != "fessura" else c + d * (R + 0.02) + [0, 0, zf]


def cassetta(C, c, W, H, rot):
    """Cassetta di assi verticali col tetto a due falde di tavole sporgenti, fessura di volo in basso e predellina."""
    L, rr = C.L, C.rr; c = np.asarray(c, float); ca, sa = math.cos(rot), math.sin(rot)
    ex = np.array([ca, sa, 0.0]); ey = np.array([-sa, ca, 0.0]); t = 0.02
    for s_, e_n, e_t in ((-1, -ey, ex), (1, ey, ex), (-1, -ex, ey), (1, ex, ey)):
        n_ = int(W / 0.12) + 1; ws = W / n_
        for k in range(n_):
            u = -W / 2 + ws * (k + 0.5)
            a = c + e_n * (W / 2 - t / 2) + e_t * u
            hk = H if abs(e_n @ ex) < 0.5 else H + (W / 2 - abs(u)) * 0.6       # timpani a punta sui fianchi
            G.asse(L, "asse" if k % 2 else "asse2", a, a + [0, 0, hk], ws - 0.003, t, e_n, C.n(), smusso=0.003)
    for s_ in (-1, 1):
        a = c + ex * s_ * (W / 2 + 0.06) * 0 + ey * s_ * W * 0.28 + [0, 0, H + W * 0.17]
        G.asse(L, "asse2", a - ex * (W / 2 + 0.07), a + ex * (W / 2 + 0.07), W * 0.62, 0.02, (ey * s_ * 0.5 + np.array([0, 0, 0.86])), C.n(), smusso=0.004)
    G.asse(L, "buio_arnia", c - ey * (W / 2 + 0.001) - ex * 0.06 + [0, 0, 0.03], c - ey * (W / 2 + 0.001) + ex * 0.06 + [0, 0, 0.03], 0.014, 0.002, -ey, C.n(), smusso=0.0005)
    G.asse(L, "asse", c - ey * (W / 2 + 0.035) - ex * 0.09 + [0, 0, 0.012], c - ey * (W / 2 + 0.035) + ex * 0.09 + [0, 0, 0.012], 0.07, 0.015, [0, 0, 1], C.n(), smusso=0.003)
    return c - ey * (W / 2) + [0, 0, 0.03]


def riparo_su(C, riparo, c, R, H, grigio, rot):
    L, rr = C.L, C.rr; c = np.asarray(c, float)
    if riparo == "cappuccio_di_paglia":
        # cappuccio: cono di paglia legato in cima, l'orlo sfrangiato che pende fino a metà bugno
        m = "paglia_bugno_grigia" if grigio else "paglia_bugno"; zb = H * rr.uniform(0.35, 0.5); rb = R * 1.08
        prof = [(0.0, H + 0.1), (0.03, H + 0.07), (R * 0.55, H * 0.92 + 0.04), (R * 0.9, (H + zb) / 2 + 0.03), (rb, zb)]
        G.tornio(L, m, prof, c, k=24, seme=C.n(), irr=0.05)
        G.tornio(L, m, [(0.0, H + 0.1), (0.03, H + 0.07)] + [(r * 0.97, z - 0.012) for r, z in prof[2:]][::1], c, k=24, seme=C.n(), irr=0.05)
        for _ in range(int(rr.integers(80, 140))):                              # frangia: fili che pendono dall'orlo
            a = rr.uniform(0, 2 * math.pi); l = rr.uniform(0.03, 0.09); p = c + [rb * math.cos(a), rb * math.sin(a), zb + 0.005]
            G.estrudi(L, "paglia_filo", np.array([p, p + [0.01 * math.cos(a), 0.01 * math.sin(a), -l]]), G.tondo(0.0018, 3), tappi=False)
        G.tornio(L, "rovo", [(0.032, H + 0.06), (0.034, H + 0.075), (0.026, H + 0.09)], c, k=10)
        return H + 0.1
    if riparo == "coccio_o_tegola":
        rt = R * 0.75                                                             # coccio rovesciato: piatto di terracotta
        G.tornio(L, "coccio", [(0.0, H + 0.03), (rt * 0.6, H + 0.025), (rt, H - 0.01), (rt * 0.97, H - 0.016), (rt * 0.58, H + 0.016), (0.0, H + 0.021)], c, k=22, seme=C.n(), irr=0.02)
        return H + 0.03
    if riparo == "asse_con_sasso":
        a = rr.uniform(0, math.pi); d = np.array([math.cos(a), math.sin(a), 0.0])
        G.asse(L, "asse2", c + [0, 0, H + 0.02] - d * (R + 0.04), c + [0, 0, H + 0.02] + d * (R + 0.04), R * 2 + 0.06, 0.025, [0, 0, 1], C.n(), smusso=0.006)
        G.sasso(L, "pietra", c + [rr.normal(0, 0.03), rr.normal(0, 0.03), H + 0.033], [0.09, 0.08, 0.06], C.n(), sud=2)
        return H + 0.12
    return H


def muschio_su(C, c, R, z):
    L, rr = C.L, C.rr
    for _ in range(int(rr.integers(4, 9))):
        a = rr.uniform(0, 2 * math.pi); r = R * math.sqrt(rr.random()) * 0.8
        G.sasso(L, "muschio_arnia", np.asarray(c) + [r * math.cos(a), r * math.sin(a), z], [rr.uniform(0.02, 0.05), rr.uniform(0.02, 0.04), 0.008], C.n(), sud=1)


def arnia(C, R_, SC, estrai, estrai_molti, misura, avvisi):
    L, rr = C.L, C.rr
    tipo = estrai("tipo", "forma_base", "tipo")
    app_ok = ["panca_di_assi", "nicchie_nel_muro", "su_pietre", "apiario_coperto"]
    if tipo in ("tronco_cavo", "cassetta_di_assi"): app_ok.remove("nicchie_nel_muro")
    appoggio = estrai("appoggio", "struttura", "appoggio", ammessi=app_ok)
    quante = estrai("quante", "struttura", "quante")
    rip_ok = ["niente", "cappuccio_di_paglia", "coccio_o_tegola", "asse_con_sasso"]
    if tipo == "tronco_cavo": rip_ok = ["coccio_o_tegola", "asse_con_sasso"]
    if tipo == "cassetta_di_assi": rip_ok = ["niente"]
    if appoggio == "nicchie_nel_muro": rip_ok = [r for r in rip_ok if r != "asse_con_sasso"]
    riparo = estrai("riparo", "struttura", "riparo", ammessi=rip_ok)
    portina = estrai("portina", "struttura", "portina", ammessi=(["ad_arco_in_basso"] if tipo == "bugno_di_vimini_intonacato" else ["fessura"] if tipo == "cassetta_di_assi" else ["ad_arco_in_basso", "foro_a_meta", "fessura"] if tipo == "bugno_di_paglia" else ["foro_a_meta", "fessura"]))
    seg_ok = ["propoli_alla_portina", "muschio", "niente"]
    if tipo == "bugno_di_paglia" or riparo == "cappuccio_di_paglia": seg_ok.insert(0, "paglia_ingrigita")
    if tipo == "bugno_di_vimini_intonacato": seg_ok.insert(0, "intonaco_caduto")
    segni = estrai_molti("segni", "sopra_addosso", "segni", ammessi=seg_ok)
    suolo = estrai("suolo", "attorno", "suolo")
    legno, finitura, stato = C.legno_scelto, C.finitura, C.stato
    D = misura("diametro"); H = misura("altezza")
    if tipo == "tronco_cavo": D = max(D, 0.36); H = max(H, 0.6) if H > 0.45 else rr.uniform(0.6, 0.9)
    else: H = min(H, 0.45) if H <= 0.45 else rr.uniform(0.3, 0.45)
    n = {"una": 1, "due_o_tre": int(rr.integers(2, 4)), "da_quattro_a_sei": int(rr.integers(4, 7))}[quante]
    if appoggio == "nicchie_nel_muro": n = min(n, 4)
    m = dict(diametro=round(D, 2), altezza=round(H, 2), quante_arnie=n)
    sc = dict(tipo=tipo, appoggio=appoggio, quante=quante, riparo=riparo, portina=portina, segni=segni, suolo=suolo, legno=legno, finitura=finitura, stato=stato)
    materiali(C); grigio = "paglia_ingrigita" in segni; propoli = "propoli_alla_portina" in segni; caduto = "intonaco_caduto" in segni; musc = "muschio" in segni
    passo = D + rr.uniform(0.12, 0.25) + (0.1 if appoggio == "nicchie_nel_muro" else 0.0); Ltot = n * passo
    x0, x1 = -Ltot / 2, Ltot / 2
    GX0, GX1, GY0, GY1 = x0 - 0.9, x1 + 0.9, -1.2, 1.0
    C.suolo(GX0, GX1, GY0, GY1, {"erba_alta": "erba_rada", "erba_rada": "erba_rada", "terra_dell_orto": "terra_battuta"}[suolo], sterco=0.0)
    cort = finitura == "con_corteccia"; Htot = H + 0.5
    # appoggio: quota dei piani dove stanno le arnie
    if appoggio in ("panca_di_assi", "apiario_coperto"):
        zp = rr.uniform(0.38, 0.55) if tipo != "tronco_cavo" else rr.uniform(0.25, 0.35); wp = D + 0.08
        due = wp > 0.32
        for k, yy in enumerate((-wp / 4, wp / 4) if due else (0.0,)):
            G.asse(L, "asse" if k else "asse2", [x0 - 0.1, yy, zp - 0.017], [x1 + 0.1, yy, zp - 0.017], wp / (2 if due else 1) - 0.006, 0.035, [0, 0, 1], C.n(), smusso=0.006, insella=0.008)
        for xx in np.linspace(x0, x1, max(2, int(Ltot / 1.3) + 2)):
            for s_ in (-1, 1):
                C.palo([xx + rr.normal(0, 0.02), s_ * (wp / 2 - 0.05), 0.0], zp - 0.035, 0.035, squadrato=not cort, corteccia=cort, inclina=[0, 0, 0])
            G.asse(L, "palo", [xx, -wp / 2 + 0.01, zp - 0.06], [xx, wp / 2 - 0.01, zp - 0.06], 0.05, 0.04, [0, 0, 1], C.n(), smusso=0.006)
        if appoggio == "apiario_coperto":                                       # tettoia d'apiario: pali dietro più alti, una falda verso il davanti, assi di fondo
            Hr = zp + H + rr.uniform(0.45, 0.7); yb = wp / 2 + 0.25
            for xx in (x0 - 0.15, x1 + 0.15):
                for yy, hh in ((-wp / 2 - 0.25, Hr), (yb, Hr + 0.35)):
                    C.palo([xx, yy, 0.0], hh, 0.05, squadrato=not cort, corteccia=cort, inclina=[0, 0, 0])
            for xx in np.arange(x0 - 0.12, x1 + 0.12, 0.16):
                G.asse(L, "asse2" if rr.random() < 0.5 else "asse", [xx, yb + 0.06, 0.02], [xx, yb + 0.06, Hr + 0.3], 0.155, 0.02, [0, -1, 0], C.n(), smusso=0.003)
            pend = math.degrees(math.atan2(0.35, yb + wp / 2 + 0.25))
            C.tetto(x0 - 0.2, x1 + 0.2, -wp / 2 - 0.3, yb + 0.05, Hr, max(pend, 22.0), "assi" if rr.random() < 0.55 else "paglia", forma="una_falda", sporto=(0.25, 0.15), muschio=musc)
            Htot = Hr + 0.7
    elif appoggio == "nicchie_nel_muro":
        sp = D + 0.18; Hm = rr.uniform(1.5, 1.9); zp = rr.uniform(0.55, 0.75); hn = H + rr.uniform(0.1, 0.16); wn = D + 0.1
        yw = sp / 2 - 0.0
        buchi = [((k + 0.5) * passo - wn / 2 + (x0 + 0.6) - (x0 + 0.6), (k + 0.5) * passo + wn / 2, zp - 0.01, zp + hn) for k in range(n)]
        A = np.array([x0 - 0.6, yw]); B = np.array([x1 + 0.6, yw])
        buchi = [(b0 + 0.6, b1 + 0.6, za, zb) for (b0, b1, za, zb) in buchi]
        C.muretto(A, B, Hm, sp, buchi=buchi)
        for k in range(n):
            xc = x0 + (k + 0.5) * passo
            G.asse(L, "pietra", [xc - wn / 2 - 0.08, yw, zp - 0.035], [xc + wn / 2 + 0.08, yw, zp - 0.035], sp + 0.04, 0.07, [0, 0, 1], C.n(), smusso=0.02, storta=0.004)   # lastra di base, sporge
            G.asse(L, "pietra", [xc - wn / 2 - 0.12, yw, zp + hn + 0.04], [xc + wn / 2 + 0.12, yw, zp + hn + 0.04], sp, 0.08, [0, 0, 1], C.n(), smusso=0.02, storta=0.004)    # architrave
            G.asse(L, "pietra", [xc - wn / 2, yw + sp / 2 - 0.05, zp + hn / 2], [xc + wn / 2, yw + sp / 2 - 0.05, zp + hn / 2], hn + 0.02, 0.07, [0, -1, 0], C.n(), smusso=0.02)   # fondo
            for s_ in (-1, 1): G.asse(L, "pietra", [xc + s_ * (wn / 2 + 0.03), yw - sp / 2 + 0.02, zp + hn / 2], [xc + s_ * (wn / 2 + 0.03), yw + sp / 2 - 0.08, zp + hn / 2], hn, 0.06, [s_, 0, 0], C.n(), smusso=0.02)  # spallette
        zp = zp + 0.0; Htot = Hm
    else:                                                                       # su pietre: una lastra per arnia
        zp = 0.0
    # le arnie
    for k in range(n):
        xc = x0 + (k + 0.5) * passo + (rr.normal(0, 0.03) if appoggio != "nicchie_nel_muro" else 0.0)
        yc = (rr.normal(0, 0.02) if appoggio != "nicchie_nel_muro" else yw - 0.02)
        Rk = D / 2 * rr.uniform(0.93, 1.07); Hk = H * rr.uniform(0.92, 1.08); rot = rr.normal(0, 0.12)
        zb = zp
        if appoggio == "su_pietre":
            hs = rr.uniform(0.06, 0.12); G.sasso(L, "pietra", [xc, yc, 0.0], [Rk + 0.06, Rk + 0.05, hs], C.n(), piatto=1, sud=2, squadra=0.5); zb = hs * 0.9
        c = np.array([xc, yc, zb])
        if tipo in ("bugno_di_paglia", "bugno_di_vimini_intonacato"):
            G.asse(L, "asse", c + [-Rk - 0.03, 0, 0.012], c + [Rk + 0.03, 0, 0.012], 2 * Rk + 0.06, 0.022, [0, 0, 1], C.n(), smusso=0.005) if appoggio == "su_pietre" and rr.random() < 0.5 else None
            if tipo == "bugno_di_paglia": bugno_paglia(C, c, Rk, Hk, grigio and rr.random() < 0.85, propoli, portina, rot)
            else: bugno_vimini(C, c, Rk, Hk, caduto, propoli, rot)
            ztop = riparo_su(C, riparo, c, Rk, Hk + (0.02 if tipo == "bugno_di_paglia" else 0.03), grigio, rot)
        elif tipo == "tronco_cavo":
            tronco_cavo(C, c, Rk, Hk, portina, rot); ztop = riparo_su(C, riparo, c, Rk, Hk, False, rot)
            if propoli:
                ce = c + [0, -Rk - 0.02, Hk * (0.45 if portina == "foro_a_meta" else 0.25)]
                for _ in range(5): G.sasso(L, "propoli", ce + [rr.normal(0, 0.02), 0, rr.normal(-0.02, 0.02)], [0.015, 0.004, 0.012], C.n(), sud=1)
        else:
            cassetta(C, c, D, Hk, rot); ztop = Hk + D * 0.35
            if propoli:
                for _ in range(5): G.sasso(L, "propoli", c + [rr.normal(0, 0.04), -D / 2 - 0.003, 0.05 + rr.uniform(0, 0.03)], [0.015, 0.003, 0.01], C.n(), sud=1)
        if musc and tipo != "cassetta_di_assi": muschio_su(C, c, Rk * (0.6 if riparo == "cappuccio_di_paglia" else 0.8), ztop - (0.01 if riparo != "niente" else 0.03))
        Htot = max(Htot, zb + ztop + 0.3)
    # suolo: erba alta coi fiori attorno, ciuffi sotto la panca
    if suolo != "terra_dell_orto":
        for _ in range(int((GX1 - GX0) * (GY1 - GY0) * (14 if suolo == "erba_alta" else 5))):
            p = [rr.uniform(GX0 + 0.1, GX1 - 0.1), rr.uniform(GY0 + 0.1, GY1 - 0.1), 0.0]
            C.ciuffo(p, [0, 0, 1], int(rr.integers(4, 9)), alto=0.22 if suolo == "erba_alta" else 0.1)
        if suolo == "erba_alta":
            for _ in range(int((GX1 - GX0) * (GY1 - GY0) * 6)):
                p = np.array([rr.uniform(GX0 + 0.1, GX1 - 0.1), rr.uniform(GY0 + 0.1, GY1 - 0.1), 0.0]); h = rr.uniform(0.12, 0.32)
                G.estrudi(L, "erba", np.array([p, p + [rr.normal(0, 0.02), rr.normal(0, 0.02), h]]), G.tondo(0.002, 3), tappi=False)
                G.sasso(L, ["fiore_giallo", "fiore_bianco", "fiore_viola"][int(rr.integers(3))], p + [0, 0, h], [0.012, 0.012, 0.005], C.n(), sud=1)
    else:                                                                       # orto: solchi vangati e qualche cavolo
        if "cavolo" not in L.mat: L.materiale("cavolo", G.t_tinta([0.33, 0.45, 0.3], 0.6)); L.materiale("cavolo2", G.t_tinta([0.24, 0.36, 0.2], 0.6))
        for yy in np.arange(GY0 + 0.25, -0.55, 0.4):
            for xx in np.arange(GX0 + 0.25, GX1 - 0.2, rr.uniform(0.35, 0.45)):
                cc = np.array([xx + rr.normal(0, 0.03), yy + rr.normal(0, 0.03), 0.0]); rk = rr.uniform(0.07, 0.12)
                G.sasso(L, "cavolo", cc + [0, 0, rk * 0.6], [rk * 0.75, rk * 0.75, rk * 0.65], C.n(), sud=2)
                for j in range(int(rr.integers(5, 8))):                         # foglie esterne aperte
                    a = j / 6 * 2 * math.pi + rr.normal(0, 0.2); d = np.array([math.cos(a), math.sin(a), 0.0])
                    G.sasso(L, "cavolo2", cc + d * rk * 0.95 + [0, 0, rk * 0.25], [rk * 0.6, rk * 0.45, rk * 0.08], C.n(), piatto=0.5, sud=1)
    righe = [f"{tipo.replace('_', ' ')} × {n} · {appoggio.replace('_', ' ')}" + (f" · {riparo.replace('_', ' ')}" if riparo != "niente" else ""),
             f"portina {portina.replace('_', ' ')} · " + (", ".join(x.replace("_", " ") for x in segni if x != "niente") or "niente"),
             f"{suolo.replace('_', ' ')} · {stato} · {legno} · {finitura.replace('_', ' ')}"]
    return sc, m, righe, [GX1 - GX0, GY1 - GY0, max(Htot, 1.0)]
