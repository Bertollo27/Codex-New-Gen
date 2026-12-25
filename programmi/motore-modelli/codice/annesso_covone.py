# Covoni, biche e pagliai: costruttore per annesso.py (ANNESSO=covone). Thread «Creare annessi e cortili», 25/12.
# Scheda ricerca-reale/schede-variabili/covone.json. Il covone è un fascio vero: anima di paglia, steli di fuori uno per uno, spighe
# (grano o segale fitte, orzo con le reste lunghe che pendono, avena a pannocchia rada), legaccio di steli ritorti, piede tagliato.
# La bica appoggia i covoni a coppie con le spighe in alto (con o senza i due covoni rovesciati sopra); il pagliaio è un cono attorno
# al palo col ciuffo legato. Dai casi reali: covoni ingrigiti dalla pioggia che germogliano al piede, un covone caduto dalla bica,
# spighe beccate coi chicchi a terra, fetta verticale tagliata dal pagliaio che mostra gli strati. Suolo a z=0.
# Per campo.py: annesso.costruisci("covone", posizione, rotazione, seme, scelte) (SOLO_PEZZO=1, niente suolo).
import math, os
import numpy as np
import annesso_geo as G
from annesso_geo import lin, smooth, rumore
from annesso_aratro import segna, trasforma, Rx, Ry, Rz

SOLO = os.environ.get("SOLO_PEZZO") == "1"
TINTE = {  # paglia e spiga per coltura (sRGB), poi il colore della scheda le schiarisce, le sbiadisce o le ingrigisce
    "grano_o_segale": ([0.78, 0.64, 0.36], [0.74, 0.58, 0.3]),
    "orzo": ([0.8, 0.7, 0.44], [0.76, 0.66, 0.4]),
    "avena": ([0.82, 0.74, 0.5], [0.8, 0.72, 0.48])}


def materiali(C, coltura, colore):
    L = C.L
    pa, sp = TINTE[coltura]
    f = {"dorato_appena_legato": lambda c: np.array(c), "sbiadito": lambda c: np.array(c) * 0.75 + np.mean(c) * 0.25 * 1.02,
         "grigio_bagnato": lambda c: np.array(c) * 0.35 + np.array([0.42, 0.4, 0.36]) * 0.65}[colore]
    t = G.t_paglia(C.n(), 0.4 if colore == "dorato_appena_legato" else 1.0)
    m = np.mean(t["col"], axis=(0, 1)); t["col"] = t["col"] / m * lin(f(pa)); L.materiale("cov_anima", t)
    L.materiale("cov_stelo", G.t_tinta(list(f(pa)), 0.6)); L.materiale("cov_stelo2", G.t_tinta(list(f(pa) * 0.86), 0.65))
    L.materiale("cov_spiga", G.t_tinta(list(f(sp)), 0.6)); L.materiale("cov_resta", G.t_tinta(list(f(sp) * 1.05), 0.6))
    L.materiale("cov_legaccio", G.t_tinta(list(f(pa) * 0.72), 0.75))
    t = G.t_paglia_teste(C.n(), 1.0); m = np.mean(t["col"], axis=(0, 1)); t["col"] = t["col"] / m * lin(f(pa) * 0.85); L.materiale("cov_piede", t)
    L.materiale("chicco", G.t_tinta(list(f(sp) * 0.9), 0.5)); L.materiale("germoglio", G.t_tinta([0.4, 0.6, 0.2], 0.6))


def profilo(Lc, rb):
    """Raggio del covone lungo l'altezza: piede aperto, stretto al legaccio (a 0,58 dell'altezza), spighe a ventaglio."""
    t = np.linspace(0, 1, 14)
    r = rb * (1.12 - 0.42 * smooth(0.0, 0.58, t) + 0.8 * smooth(0.62, 0.95, t) - 0.6 * smooth(0.96, 1.0, t))   # piede tagliato appena aperto, spighe a ventaglio
    return t * Lc, r


def spiga(C, p, d, coltura):
    """Spiga in cima allo stelo p con direzione d: grano fitta col fuso, orzo col fuso e le reste lunghe, avena a pannocchia rada."""
    L, rr = C.L, C.rr; d = d / np.linalg.norm(d)
    if coltura == "avena":
        for k in range(int(rr.integers(4, 7))):                                 # pannocchia: spighette pendenti su fili
            a = rr.uniform(0, 2 * math.pi); e = np.cross(d, [math.cos(a), math.sin(a), 0.3]); e /= np.linalg.norm(e) + 1e-9
            q = p + d * rr.uniform(0.0, 0.09); r_ = q + e * 0.025 + [0, 0, -0.02]
            G.estrudi(L, "cov_stelo", np.array([q, r_]), G.tondo(0.0008, 3), tappi=False)
            G.estrudi(L, "cov_spiga", np.array([r_, r_ + [0, 0, -0.016]]), G.tondo(0.003, 4), scala=np.array([1.0, 0.2]), tappi=True)
        return
    lg = 0.065 if coltura == "grano_o_segale" else 0.055
    P = np.array([p, p + d * lg * 0.5, p + d * lg])
    G.estrudi(L, "cov_spiga", P, G.tondo(0.0055, 5), scala=np.array([0.7, 1.0, 0.3]), tappi=True)
    if coltura == "orzo":                                                      # reste lunghe che pendono
        for k in range(6):
            q = p + d * lg * (0.2 + 0.13 * k); e = np.cross(d, [0, 0, 1.0]); e = e / (np.linalg.norm(e) + 1e-9) * (1 if k % 2 else -1)
            G.estrudi(L, "cov_resta", np.array([q, q + d * 0.05 + e * 0.01, q + d * 0.08 + e * 0.02 + [0, 0, -0.03]]), G.tondo(0.0006, 3), tappi=False)


def fascio(C, coltura, Lc, rb, germogli, beccato):
    """Un covone in piedi all'origine (asse z). Restituisce l'istantanea per trasformarlo."""
    L, rr = C.L, C.rr; prima = segna(L)
    z, r = profilo(Lc, rb)
    G.tornio(L, "cov_anima", [(0.0, 0.01)] + [(ri * 0.9, zi) for ri, zi in zip(r, z)] + [(0.0, Lc * 0.98)], [0, 0, 0], k=16, seme=C.n(), irr=0.06)
    aa = np.linspace(0, 2 * math.pi, 15)[:-1]; V = np.vstack([np.c_[r[0] * 0.9 * np.cos(aa), r[0] * 0.9 * np.sin(aa), np.full(14, 0.012)], [0, 0, 0.012]])
    L.aggiungi("cov_piede", V, [[(k + 1) % 14, k, 14] for k in range(14)], V[:, :2])
    ns = int(rr.integers(90, 130))
    for k in range(ns):                                                        # steli di fuori: seguono il profilo, un po' girati
        a0 = rr.uniform(0, 2 * math.pi); tw = rr.normal(0, 0.12); s = rr.uniform(0.94, 1.06)
        zz = z * rr.uniform(0.97, 1.02); ang = a0 + tw * z / Lc
        P = np.c_[r * s * np.cos(ang), r * s * np.sin(ang), zz]
        P = P[[0, 3, 6, 8, 10, 12, 13]]
        G.estrudi(L, "cov_stelo" if k % 3 else "cov_stelo2", P, G.tondo(0.0024, 3), tappi=False)
        if rr.random() < (0.55 if not beccato else 0.35):
            d = P[-1] - P[-2]; d = d / np.linalg.norm(d) + np.array([0, 0, 0.6 if coltura != "orzo" else -0.2]); spiga(C, P[-1], d, coltura)
    for _ in range(int(rr.integers(18, 30))):                                   # spighe dell'interno, in cima
        a = rr.uniform(0, 2 * math.pi); rr_ = r[-2] * math.sqrt(rr.random()) * 0.8
        p = np.array([rr_ * math.cos(a), rr_ * math.sin(a), Lc * rr.uniform(0.95, 1.01)]); spiga(C, p, np.array([math.cos(a) * 0.3, math.sin(a) * 0.3, 1.0]), coltura)
    zl = Lc * 0.58; rl = np.interp(zl, z, r) * 0.95                            # legaccio: steli ritorti a due capi, nodo
    tt = np.linspace(0, 2 * math.pi, 40)
    for f in (0.0, math.pi):
        G.estrudi(L, "cov_legaccio", np.c_[(rl + 0.006 * np.sin(tt * 9 + f)) * np.cos(tt), (rl + 0.006 * np.sin(tt * 9 + f)) * np.sin(tt), zl + 0.008 * np.cos(tt * 9 + f)], G.tondo(0.0045, 4), tappi=False)
    a = rr.uniform(0, 2 * math.pi); q = np.array([rl * math.cos(a), rl * math.sin(a), zl])
    for k in range(5): G.estrudi(L, "cov_legaccio", np.array([q, q + [math.cos(a) * 0.04, math.sin(a) * 0.04, -0.05 - 0.02 * k] + rr.normal(0, 0.01, 3)]), G.tondo(0.0025, 3), tappi=False)
    if germogli:                                                               # germogli verdi al piede (caso reale: covoni bagnati)
        for _ in range(int(rr.integers(25, 50))):
            a = rr.uniform(0, 2 * math.pi); p = np.array([r[0] * math.cos(a), r[0] * math.sin(a), rr.uniform(0.02, 0.15)])
            d = np.array([math.cos(a) * 0.5, math.sin(a) * 0.5, 1.0]); l = rr.uniform(0.03, 0.08)
            G.estrudi(L, "germoglio", np.array([p, p + d / np.linalg.norm(d) * l]), G.tondo(0.0015, 3), scala=np.array([1.0, 0.3]), tappi=False)
    return prima


def t_taglio(seme, base):
    """Fetta tagliata col coltello da fieno (caso reale: pagliai a metà in inverno): steli tranciati a trattini quasi orizzontali,
    strati di carico più scuri e compressi ogni 10-20 cm, ciuffi più chiari, qualche filo tirato via. u lungo il taglio, v in altezza (m)."""
    nu, nv = 512, 512; tile = (1.0, 1.0); rr = np.random.default_rng(seme)
    s1 = rumore(nu, nv, 16, 1.6, seme); s2 = rumore(nu, nv, 40, 4, seme + 1)                  # trattini corti in orizzontale (grandezze in px)
    tratti = np.clip(0.5 + 0.5 * (0.6 * s1 + 0.4 * s2), 0, 1)                          # fini lungo v (righe dell immagine): trattini orizzontali
    strati = rumore(nu, nv, 500, 45, seme + 2)                                              # bande di carico orizzontali
    band = smooth(0.6, 1.6, strati)
    ciuffi = smooth(1.0, 2.0, rumore(nu, nv, 30, 22, seme + 3))
    c = np.asarray(base, float)                                                  # colore lineare dello stelo
    c = c * (0.62 + 0.6 * tratti)[..., None] * (1 - 0.32 * band)[..., None] * (1 + 0.18 * ciuffi)[..., None]
    buchi = smooth(0.25, 0.08, tratti) * (1 - band) ; c = c * (1 - 0.35 * buchi)[..., None]
    alt = 0.006 * tratti - 0.004 * band + 0.002 * ciuffi
    return dict(col=c, alt=alt, tile=tile, ruvido=0.92, forza=2.2)


def pagliaio(C, H, R, fetta, cappello, cort):
    """Pagliaio conico attorno al palo: superficie a pettinata verso il basso, fili sciolti, ciuffo legato in cima; fetta verticale tagliata."""
    L, rr = C.L, C.rr
    if "taglio_pagliaio" not in L.mat:
        L.materiale("taglio_pagliaio", t_taglio(C.n(), L.mat["cov_stelo2"]["col"].reshape(-1, 3).mean(0)))
    A, Zt = np.meshgrid(np.linspace(0, 2 * math.pi, 181), np.linspace(0, 1, 70), indexing="ij")
    rz = R * (0.82 + 0.3 * smooth(0.0, 0.35, Zt)) * (1 - Zt ** 1.7) ** 0.9 + 0.04
    rz = rz * (1 + 0.04 * rumore(*A.shape, 6, 3, C.n()) + 0.015 * rumore(*A.shape, 30, 4, C.n()))
    Z = Zt * H
    cut = np.zeros(A.shape, bool)
    if fetta:
        a0 = -math.pi / 2 + rr.normal(0, 0.3); Rc = R * rr.uniform(0.45, 0.65)
        proj = rz * np.cos(A - a0); hmax = H * rr.uniform(0.55, 0.75)
        cut = (proj > Rc) & (Z < hmax)
        rz = np.where(cut, Rc / np.maximum(np.cos(A - a0), 0.2), rz)
    P = np.stack([rz * np.cos(A), rz * np.sin(A), Z], -1)
    idx = np.arange(A.size).reshape(A.shape); F = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1)
    cf = cut[:-1, :-1] & cut[1:, :-1] & cut[1:, 1:] & cut[:-1, 1:]
    UV = np.stack([A * R, Z * 1.0], -1).reshape(-1, 2)
    L.aggiungi("cov_anima", P.reshape(-1, 3), F[~cf].reshape(-1, 4), UV)
    if cf.any():                                                               # fetta: faccia piana a strati orizzontali
        UVc = np.stack([A * R, Z * 1.0], -1).reshape(-1, 2)
        L.aggiungi("taglio_pagliaio", P.reshape(-1, 3), F[cf].reshape(-1, 4), UVc)
    Pf = P.reshape(-1, 3); ok = ~cut.ravel()
    sel = np.where(ok)[0]
    for i in rr.choice(sel, min(len(sel), 1400), replace=False):              # fili sciolti, pettinati verso il basso
        p = Pf[i]; a = math.atan2(p[1], p[0]); out = np.array([math.cos(a), math.sin(a), 0.0])
        d = out * rr.uniform(0.1, 0.5) + np.array([rr.normal(0, 0.2) * -out[1], rr.normal(0, 0.2) * out[0], -1.0]); d /= np.linalg.norm(d); l = rr.uniform(0.1, 0.3)
        G.estrudi(L, "cov_stelo" if rr.random() < 0.7 else "cov_stelo2", np.array([p - d * l * 0.3, p + d * l * 0.7 + out * 0.01]), G.tondo(0.0022, 3), tappi=False)
    if cut.any():                                                              # bordo del taglio sfrangiato: steli che sporgono dalla fetta
        bordo = cut & ~np.roll(cut, 1, 0) | cut & ~np.roll(cut, -1, 0) | cut & ~np.roll(cut, -1, 1)
        nrm = np.array([math.cos(a0), math.sin(a0), 0.0])
        for i in np.where(bordo.ravel())[0]:
            for _ in range(3):
                p = Pf[i] + rr.normal(0, 0.02, 3); d = nrm * rr.uniform(0.3, 1.0) + rr.normal(0, 0.5, 3); d[2] -= 0.4; d /= np.linalg.norm(d)
                G.estrudi(L, "cov_stelo", np.array([p - nrm * 0.03, p + d * rr.uniform(0.04, 0.14)]), G.tondo(0.0022, 3), tappi=False)
        for _ in range(int(rr.integers(4, 9))):                               # fili tirati via, a terra davanti al taglio
            q = nrm * (Rc + rr.uniform(0.1, 0.6)) + np.cross([0, 0, 1], nrm) * rr.normal(0, R * 0.3); q[2] = 0.004
            for _ in range(15):
                b = rr.uniform(0, math.pi); l = rr.uniform(0.1, 0.3); s = q + rr.normal(0, 0.06, 3) * [1, 1, 0]
                G.estrudi(L, "cov_stelo2", np.array([s, s + [l * math.cos(b), l * math.sin(b), rr.uniform(0.003, 0.02)]]), G.tondo(0.0022, 3), tappi=False)
    hp = H + rr.uniform(0.4, 0.9)                                              # palo
    G.verga(L, "palo_corteccia" if cort else "palo", np.array([[0, 0, H * 0.5], [rr.normal(0, 0.02), rr.normal(0, 0.02), hp]]), 0.045, C.n(), rastrema=0.4, k=8)
    if cappello == "ciuffo_legato_al_palo":
        rc = float(np.interp(H - 0.5, Z[0], rz[0])) + 0.03                   # il ciuffo scende sul cono e lo copre
        G.tornio(L, "cov_anima", [(0.0, H + 0.35), (0.06, H + 0.28), (0.18, H + 0.0), (rc * 0.85, H - 0.35), (rc, H - 0.5), (rc * 0.7, H - 0.52), (0.04, H - 0.1)], [0, 0, 0], k=18, seme=C.n(), irr=0.1)
        tt = np.linspace(0, 2 * math.pi, 20)
        for zz in (H + 0.18, H + 0.22): G.estrudi(L, "cov_legaccio", np.c_[0.1 * np.cos(tt), 0.1 * np.sin(tt), np.full(20, zz)], G.tondo(0.006, 4), tappi=False)
    for _ in range(300):                                                       # paglia caduta attorno al piede
        a = rr.uniform(0, 2 * math.pi); rd = R * rr.uniform(0.85, 1.25); p = np.array([rd * math.cos(a), rd * math.sin(a), 0.004]); b = rr.uniform(0, math.pi); l = rr.uniform(0.08, 0.25)
        G.estrudi(L, "cov_stelo2", np.array([p, p + [l * math.cos(b), l * math.sin(b), 0.005]]), G.tondo(0.0022, 3), tappi=False)
    return cut.any()


def covone(C, R_, SC, estrai, estrai_molti, misura, avvisi):
    L, rr = C.L, C.rr
    tipo = estrai("tipo", "forma_base", "tipo")
    coltura = estrai("coltura", "struttura", "coltura")
    cap_ok = {"bica_di_covoni": ["niente", "covoni_rovesciati_sopra"], "pagliaio_conico": ["niente", "ciuffo_legato_al_palo"]}.get(tipo, ["niente"])
    cappello = estrai("cappello", "struttura", "cappello", ammessi=cap_ok)
    colore = estrai("colore", "sopra_addosso", "colore")
    seg_ok = ["spighe_beccate", "germogli_al_piede", "niente"]
    if tipo == "bica_di_covoni": seg_ok.insert(1, "covone_caduto")
    if tipo == "pagliaio_conico": seg_ok = ["fetta_tagliata", "germogli_al_piede", "niente"]
    segni = estrai_molti("segni", "sopra_addosso", "segni", ammessi=seg_ok)
    suolo = estrai("suolo", "attorno", "suolo", ammessi=(["aia_di_terra", "prato"] if tipo == "pagliaio_conico" else ["stoppie"] if tipo in ("bica_di_covoni", "covoni_coricati_in_fila") else None))
    legno, finitura, stato = C.legno_scelto, C.finitura, C.stato
    Lc = misura("covone_alto"); Hp = misura("pagliaio_alto")
    m = dict(covone_alto=round(Lc, 2)) if tipo != "pagliaio_conico" else dict(pagliaio_alto=round(Hp, 2))
    sc = dict(tipo=tipo, coltura=coltura, cappello=cappello, colore=colore, segni=segni, suolo=suolo, legno=legno if tipo == "pagliaio_conico" else None, finitura=finitura, stato=stato)
    materiali(C, coltura, colore)
    germ = "germogli_al_piede" in segni; becc = "spighe_beccate" in segni
    rb = Lc * rr.uniform(0.09, 0.115); pezzi = []
    def un_covone(Rm, t):
        pr = fascio(C, coltura, Lc * rr.uniform(0.94, 1.06), rb * rr.uniform(0.92, 1.08), germ, becc); trasforma(L, pr, Rm, np.asarray(t, float))
    if tipo == "covone_in_piedi_da_solo":
        un_covone(Rz(rr.uniform(0, 6)) @ Rx(rr.normal(0, 0.04)), [0, 0, 0]); ext = (0.8, 0.8, Lc + 0.2)
    elif tipo == "covoni_coricati_in_fila":
        n = int(rr.integers(4, 8)); verso = rr.choice([-1, 1])
        for k in range(n):                                                     # coricati, spighe tutte dalla stessa parte, un po' sovrapposti
            x = (k - (n - 1) / 2) * rb * 3.4 + rr.normal(0, 0.04)                # spighe tutte dallo stesso lato, a un palmo l'uno dall'altro
            Rm = Rz(math.pi / 2 * verso + rr.normal(0, 0.18)) @ Ry(math.pi / 2) @ Rz(rr.uniform(0, 6))
            un_covone(Rm, [x, rr.normal(0, 0.06), rb * 1.05])
        ext = (n * rb * 3.4 + 0.6, Lc + 0.6, 0.5)
    elif tipo == "bica_di_covoni":
        n2 = int(rr.integers(3, 6)); inc = math.radians(rr.uniform(14, 20)); caduto = "covone_caduto" in segni
        k_cad = int(rr.integers(n2 * 2)) if caduto else -1; kk = 0
        for k in range(n2):
            x = (k - (n2 - 1) / 2) * rb * 2.0
            for s_ in (-1, 1):
                if kk == k_cad:                                                # covone caduto: coricato accanto alla bica
                    un_covone(Rz(rr.uniform(-0.5, 0.5)) @ Ry(math.pi / 2 * rr.choice([-1, 1])), [x + rr.normal(0, 0.1), s_ * (Lc * 0.55 + 0.25), rb * 1.05])
                else:
                    un_covone(Rz(rr.uniform(0, 0.3) * s_) @ Rx(s_ * inc) @ Rz(rr.uniform(0, 6)), [x + rr.normal(0, 0.02), s_ * (rb * 1.2 + math.sin(inc) * Lc * 0.6), 0.0])
                kk += 1
        if cappello == "covoni_rovesciati_sopra":                              # due covoni rovesciati, spighe in giù, aperti sul colmo
            for s_ in (-1, 1):                                                 # piede contro piede sul colmo, spighe che pendono sui due lati
                un_covone(Rx(-s_ * math.radians(rr.uniform(118, 130))) @ Rz(rr.uniform(0, 6)), [rr.normal(0, 0.05), s_ * 0.04, Lc * 0.93])
        ext = (n2 * rb * 2.0 + 1.6, Lc * 1.6 + 1.0, Lc * 1.2)
    else:
        Rp = Hp * rr.uniform(0.38, 0.5)
        pagliaio(C, Hp, Rp, "fetta_tagliata" in segni, cappello, finitura == "con_corteccia")
        if germ:
            for _ in range(160):
                a = rr.uniform(0, 2 * math.pi); p = np.array([(Rp * 0.86 + 0.04) * math.cos(a), (Rp * 0.86 + 0.04) * math.sin(a), rr.uniform(0.0, 0.3)])
                G.estrudi(L, "germoglio", np.array([p, p + [math.cos(a) * 0.04, math.sin(a) * 0.04, rr.uniform(0.04, 0.1)]]), G.tondo(0.0015, 3), scala=np.array([1, 0.3]), tappi=False)
        ext = (Rp * 2 + 2.0, Rp * 2 + 2.0, Hp + 1.0)
    if becc and tipo != "pagliaio_conico":                                     # chicchi a terra e spighe spezzate
        for _ in range(int(rr.integers(60, 140))):
            p = [rr.normal(0, ext[0] * 0.25), rr.normal(0, ext[1] * 0.25), 0.003]
            G.sasso(L, "chicco", p, [0.0035, 0.002, 0.0018], C.n(), sud=0)
        for _ in range(int(rr.integers(4, 10))):
            p = np.array([rr.normal(0, ext[0] * 0.25), rr.normal(0, ext[1] * 0.25), 0.006]); a = rr.uniform(0, 6)
            spiga(C, p, np.array([math.cos(a), math.sin(a), 0.05]), coltura)
    X0, X1, Y0, Y1 = -ext[0] / 2 - 0.4, ext[0] / 2 + 0.4, -ext[1] / 2 - 0.4, ext[1] / 2 + 0.4
    if not SOLO:
        if suolo == "stoppie":
            C.suolo(X0, X1, Y0, Y1, "paglia_sparsa", sterco=0.0)
            for y in np.arange(Y0 + 0.08, Y1 - 0.05, 0.15):
                for x in np.arange(X0 + 0.05, X1 - 0.05, 0.045):
                    if rr.random() < 0.6:
                        p = np.array([x + rr.normal(0, 0.015), y + rr.normal(0, 0.025), 0.0]); h = rr.uniform(0.07, 0.15)
                        G.estrudi(L, "cov_stelo2", np.array([p, p + [rr.normal(0, 0.012), rr.normal(0, 0.012), h]]), G.tondo(0.0022, 3), tappi=False)
        else:
            C.suolo(X0, X1, Y0, Y1, "erba_rada" if suolo == "prato" else "terra_battuta", sterco=0.0)
            if suolo == "prato":
                for _ in range(int((X1 - X0) * (Y1 - Y0) * 6)): C.ciuffo([rr.uniform(X0 + 0.1, X1 - 0.1), rr.uniform(Y0 + 0.1, Y1 - 0.1), 0.0], [0, 0, 1], int(rr.integers(4, 8)), alto=0.12)
    righe = [f"{tipo.replace('_', ' ')} · {coltura.replace('_', ' ')}" + (f" · {cappello.replace('_', ' ')}" if cappello != "niente" else ""),
             f"{colore.replace('_', ' ')} · " + (", ".join(x.replace("_", " ") for x in segni if x != "niente") or "niente"),
             f"{suolo.replace('_', ' ')} · {stato}" + (f" · palo di {legno}" if tipo == "pagliaio_conico" else "")]
    return sc, m, righe, [X1 - X0, Y1 - Y0, ext[2]]

