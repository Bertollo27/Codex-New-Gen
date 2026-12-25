# Porcile (annesso del cortile): costruttore per annesso.py (ANNESSO=porcile). Thread «Creare annessi e cortili del villaggio», 25/12.
# Tipi dalla scheda ricerca-reale/schede-variabili/porcile.json: capanno con corte, tettoia aperta con recinto, cella di pietra a volta
# (casi reali: i «cwt mochyn» gallesi a falsa cupola, St Fagans e Coflein), addossato al muro della casa.
# Pianta: cella dietro (y da 0 a P), corte davanti (y < 0) chiusa dal recinto col cancello sul lato davanti; suolo a z=0.
import math
import numpy as np
import annesso_geo as G
from annesso_geo import lin, smooth


def porcile(C, R, SC, estrai, estrai_molti, misura, avvisi):
    L, rr = C.L, C.rr
    tipo = estrai("tipo", "forma_base", "tipo")
    # ---- coerenze della scheda: la cella a volta è tutta di pietra (pareti, copertura e recinto); il recinto dei maiali è robusto
    if tipo == "cella_di_pietra_a_volta":
        pareti, manto, recinto = "pietra_a_secco", None, "muretto_a_secco"
        porta = estrai("porta", "struttura", "porta", ammessi=["apertura_bassa", "tavola_scorrevole"])
    else:
        pareti = estrai("pareti", "struttura", "pareti")
        manto = estrai("tetto", "struttura", "tetto", ammessi=(["paglia", "zolle", "lastre_di_pietra", "assi"] if pareti == "pietra_a_secco" else None))
        recinto = estrai("recinto", "struttura", "recinto")
        porta = None if tipo == "tettoia_aperta_con_recinto" else estrai("porta", "struttura", "porta")
    ftetto = None if manto is None else ("una_falda" if tipo in ("tettoia_aperta_con_recinto", "addossato_al_muro") else
                                         ("due_falde" if C.rr.random() < 0.5 else "una_falda"))
    if tipo == "capanno_con_corte" and "forma_del_tetto" in SC: ftetto = SC["forma_del_tetto"]
    cancello = estrai("cancello", "struttura", "cancello_della_corte")
    suolo = estrai("suolo", "attorno", "suolo_della_corte")
    trog = estrai("trogolo", "attorno", "trogolo")
    vicino = estrai("vicino", "attorno", "vicino")
    tavole = pareti == "assi" or recinto == "steccato_di_tavole" or porta in ("tavola_scorrevole", "porticina_su_cardini") or cancello == "cancelletto_di_tavole"
    seg_ok = ["fango_schizzato", "palo_lucidato_dallo_sfregamento", "rattoppo", "niente"]
    if tavole: seg_ok.insert(2, "tavola_rosicchiata")
    if manto in ("paglia", "scandole", "lastre_di_pietra", "assi"): seg_ok.insert(-1, "muschio_sul_tetto")
    segni = estrai_molti("segni", "sopra_addosso", "segni", ammessi=seg_ok)
    legno, finitura, stato = C.legno_scelto, C.finitura, C.stato
    sc = dict(tipo=tipo, forma_del_tetto=ftetto, pareti=pareti, tetto=manto, recinto=recinto, porta=porta, cancello=cancello, segni=segni,
              suolo=suolo, trogolo=trog, vicino=vicino, legno=legno, finitura=finitura, stato=stato)
    rosicchia = "tavola_rosicchiata" in segni
    cort = finitura == "con_corteccia"

    # ---- misure
    if tipo == "cella_di_pietra_a_volta":
        D_ = misura("cella_tonda_diametro"); W = P_ = D_
    else:
        W = misura("cella_larga"); P_ = min(misura("cella_profonda"), W * 1.1)
    Hg = misura("altezza_gronda"); Cp = misura("corte_profonda"); hR = misura("recinto_alto"); Lt = misura("trogolo_lungo")
    PEND = (rr.uniform(40, 50) if manto == "paglia" else rr.uniform(22, 32) if manto in ("scandole", "assi", "lastre_di_pietra") else rr.uniform(18, 26)) if manto else 0.0
    if ftetto == "una_falda" and manto == "paglia": PEND = min(PEND, 40.0)
    x0, x1, y0, y1 = -W / 2, W / 2, 0.0, P_
    Wc = (W * 0.86) if tipo == "cella_di_pietra_a_volta" else W + (rr.uniform(0.0, 0.6) if tipo != "tettoia_aperta_con_recinto" else 0.0)
    cx0, cx1, cy0 = -Wc / 2, Wc / 2, -Cp
    m = dict(cella_larga=round(W, 2), cella_profonda=round(P_, 2), altezza_gronda=round(Hg, 2), corte_profonda=round(Cp, 2),
             recinto_alto=round(hR, 2), trogolo_lungo=round(Lt, 2), pendenza=round(PEND, 1))

    # ---- suolo: corte (fango con pozza, terra grufolata, paglia sporca), dentro la cella paglia
    GX0, GX1, GY0, GY1 = min(x0, cx0) - 1.0, max(x1, cx1) + 1.0, cy0 - 1.1, y1 + (0.6 if tipo != "addossato_al_muro" else 0.55)
    pozza = None; buche = []
    if suolo == "fango_con_pozza":
        pozza = (rr.uniform(cx0 + 0.5, cx1 - 0.5), rr.uniform(cy0 + 0.5, -0.5), rr.uniform(0.45, 0.75), rr.uniform(0.3, 0.5), rr.uniform(0, math.pi))
    elif suolo == "terra_grufolata":
        for _ in range(rr.integers(10, 18)): buche.append((rr.uniform(cx0 + 0.15, cx1 - 0.15), rr.uniform(cy0 + 0.15, -0.1), rr.uniform(0.1, 0.28), rr.uniform(0.04, 0.1)))
    def quota(X, Y):
        Z = 0.0 * X
        if pozza:
            px, py, a, b, an = pozza; xr = (X - px) * math.cos(an) + (Y - py) * math.sin(an); yr = -(X - px) * math.sin(an) + (Y - py) * math.cos(an)
            d = np.hypot(xr / a, yr / b) + 0.15 * G.rumore(*X.shape, 6, 6, C.seme + 77) if X.ndim == 2 else np.hypot(xr / a, yr / b)
            Z = Z - 0.14 * smooth(1.25, 0.35, d) + 0.04 * np.exp(-((d - 1.35) / 0.25) ** 2)          # conca col bordo rialzato dal fango smosso
        for (bx, by, br, bd) in buche:                                                          # buche del grufolare con la terra buttata di lato
            d = np.hypot(X - bx, Y - by) / br
            Z = Z - bd * smooth(1.0, 0.2, d) + bd * 0.6 * np.exp(-((d - 1.25) / 0.3) ** 2)
        return Z
    tipo_t = dict(fango_con_pozza=dict(razzolata=False, fango=0.95, paglia=0.1, sterco=0.3, erba=0.0),
                  terra_grufolata=dict(razzolata=False, fango=0.3, paglia=0.15, sterco=0.2, erba=0.05),
                  paglia_sporca=dict(razzolata=False, fango=0.45, paglia=0.9, sterco=0.5, erba=0.0))[suolo]
    L.materiale("suolo", G.t_terra(C.n(), **tipo_t) if suolo != "fango_con_pozza" else G.t_fango(C.n(), 0.6))
    if suolo != "fango_con_pozza":                                                           # fuori dalla corte il suolo è terra battuta con un po' d'erba
        pass
    du = 0.04; X, Y = np.meshgrid(np.arange(GX0, GX1 + 1e-6, du), np.arange(GY0, GY1 + 1e-6, du), indexing="ij")
    Zz = quota(X, Y) + 0.01 * G.rumore(*X.shape, 14, 14, C.n())
    G.foglio(L, "suolo", X.shape[0], X.shape[1], np.stack([X, Y, Zz], -1), np.stack([X, Y], -1))
    if pozza:                                                                                # acqua torbida nella conca, contorno irregolare
        if "acqua_fango" not in L.mat:
            L.materiale("acqua_fango", dict(col=lin(np.array([0.2, 0.16, 0.1]))[None, None, :] * np.ones((8, 8, 3)), alt=np.zeros((8, 8)), tile=(1, 1), ruvido=0.08, forza=0.1))
        px, py, a, b, an = pozza; aa = np.linspace(0, 2 * math.pi, 41)[:-1]; rad = 0.72 + 0.12 * np.sin(aa * 3 + rr.uniform(0, 6)) + 0.06 * np.sin(aa * 7)
        ring = np.c_[px + (a * rad * np.cos(aa)) * math.cos(an) - (b * rad * np.sin(aa)) * math.sin(an), py + (a * rad * np.cos(aa)) * math.sin(an) + (b * rad * np.sin(aa)) * math.cos(an), np.full(40, -0.075)]
        L.aggiungi("acqua_fango", np.vstack([ring, [px, py, -0.075]]), [[i, (i + 1) % 40, 40] for i in range(40)], np.vstack([ring[:, :2], [[px, py]]]))
    if suolo == "terra_grufolata":                                                           # zolle di terra rivoltate accanto alle buche
        if "zolla_terra" not in L.mat: L.materiale("zolla_terra", G.t_terra(C.n(), razzolata=False, erba=0.25))
        for (bx, by, br, bd) in buche:
            for _ in range(rr.integers(2, 5)):
                a_ = rr.uniform(0, 2 * math.pi); c = [bx + math.cos(a_) * br * 1.2, by + math.sin(a_) * br * 1.2, 0.01]
                G.sasso(L, "zolla_terra", c, rr.uniform(0.05, 0.12, 3) * [1.2, 1, 0.6], C.n(), piatto=1, sud=2)
    if suolo == "paglia_sporca": C.fili_paglia([(cx0 + cx1) / 2, cy0 / 2], min(Wc, Cp) * 0.55, 260)
    C.fili_paglia([0, P_ / 2], min(W, P_) * 0.4, 140, z=0.005)                             # lettiera nella cella

    # ---- cella
    zfront = Hg; T = math.tan(math.radians(PEND)) if PEND else 0.0
    zback = zfront + (P_ * T if ftetto == "una_falda" else 0.0)
    pw = rr.uniform(0.48, 0.62); ph = rr.uniform(0.62, 0.8)                                  # porta bassa: ci passa un maiale, non un uomo ritto
    ps = rr.uniform(0.25, 0.75) * (Wc - pw - 0.4) + 0.2 + (Wc - W) / 2 * 0
    porta_x = x0 + max(0.25, min(W - pw - 0.25, ps))
    sp_muro = rr.uniform(0.45, 0.55)
    H_tot = Hg + 0.5
    if tipo == "cella_di_pietra_a_volta":
        H_tot = cella_a_volta(C, D_, Hg, pw, ph, porta, rosicchia)
        porta_x = -pw / 2
    else:
        if tipo == "addossato_al_muro": C.muro_casa(x0 - 1.0, x1 + 1.0, y1 + 0.02, max(2.6, zback + 1.3))
        # telaio: pali d'angolo (le pareti di pietra e di tronchi si reggono da sé)
        telaio = pareti in ("graticcio", "assi") or tipo == "tettoia_aperta_con_recinto"
        rpal = rr.uniform(0.05, 0.07)
        alti = {(x0, y0): zfront, (x1, y0): zfront, (x1, y1): zback, (x0, y1): zback}
        if telaio:
            for (xa, ya), zt in alti.items():
                if tipo == "addossato_al_muro" and ya == y1: continue
                C.palo([xa, ya, 0.0], zt + 0.02, rpal, squadrato=not cort and rr.random() < 0.5, corteccia=cort)
            for a, b in [((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x0, y1), (x1, y1)), ((x0, y0), (x0, y1))]:
                if tipo == "addossato_al_muro" and a[1] == y1 and b[1] == y1: continue
                G.asse(L, "palo" if not cort else "palo_corteccia", [a[0], a[1], alti[a] + 0.03], [b[0], b[1], alti[b] + 0.03], 0.09, 0.08, [0, 0, 1], C.n(), smusso=0.014, storta=0.006)
        # pareti: davanti (con la porta, tranne la tettoia aperta), fianchi, dietro (tranne addossato)
        lato_alto = lambda lato: (lambda s: zfront + (P_ / 2 - np.abs(np.asarray(s, float) - P_ / 2)) * T) if ftetto == "due_falde" else \
                                 ((lambda s: zfront + s * T) if lato > 0 else (lambda s: zback - s * T))
        buco = (porta_x - x0, porta_x - x0 + pw, 0.0, ph)
        muri = []
        if tipo != "tettoia_aperta_con_recinto": muri.append(("davanti", (x0, y0), (x1, y0), [0, -1, 0], lambda s: zfront + 0.0 * np.asarray(s, float), [buco]))
        else: G.asse(L, "palo" if not cort else "palo_corteccia", [x0, y0 - 0.02, zfront - 0.1], [x1, y0 - 0.02, zfront - 0.1], 0.12, 0.1, [0, -1, 0], C.n(), storta=0.01)
        muri.append(("destra", (x1, y0), (x1, y1), [1, 0, 0], lato_alto(1), []))
        if tipo != "addossato_al_muro": muri.append(("dietro", (x1, y1), (x0, y1), [0, 1, 0], (lambda s: zback + 0.0 * np.asarray(s, float)) if ftetto == "una_falda" else (lambda s: zfront + 0.0 * np.asarray(s, float)), []))
        muri.append(("sinistra", (x0, y1), (x0, y0), [-1, 0, 0], lato_alto(-1), []))
        for nome, A, B, nrm, zt, buchi in muri:
            A_, B_ = np.asarray(A, float), np.asarray(B, float); d = (B_ - A_) / np.linalg.norm(B_ - A_); Lw = float(np.linalg.norm(B_ - A_))
            if pareti == "pietra_a_secco":
                # il muro sta dentro la pianta: le pareti davanti/dietro lunghe intere, i fianchi fra loro
                nn = np.array(nrm[:2], float); A2, B2 = A_ - nn * sp_muro / 2 * 0 - nn * sp_muro / 2, B_ - nn * sp_muro / 2
                if nome in ("destra", "sinistra"): A2, B2 = A2 + d * sp_muro * (0 if tipo == "tettoia_aperta_con_recinto" else 0.5), B2 - d * sp_muro * (0.5 if tipo != "addossato_al_muro" else 0)
                L2 = float(np.linalg.norm(B2 - A2)); off = float((A2 - A_) @ d)
                C.muretto(A2, B2, max(zt(0.0), zt(Lw / 2), zt(Lw)) - 0.06, sp_muro, alto_fn=lambda s, f=zt, o=off: f(np.clip(s + o, 0, Lw)) - 0.06,
                          buchi=[(b[0] - off, b[1] - off, b[2] - 0.05, b[3]) for b in buchi])
            elif pareti == "tronchi_sovrapposti":
                r_t = rr.uniform(0.085, 0.11) if nome == "davanti" else rr.uniform(0.085, 0.11)
                C.tronchi(A_ - np.array(nrm[:2]) * 0, B_, 0.0, zt(Lw / 2) if nome in ("davanti", "dietro") else max(zt(0), zt(Lw)), nrm, 0.095,
                          fase=0.5 if nome in ("destra", "sinistra") else 0.0, buchi=buchi)
                if nome in ("destra", "sinistra") and (ftetto == "due_falde" or ftetto == "una_falda"):     # timpano di tavole sopra i tronchi
                    zlow = min(zt(0), zt(Lw)) + 0.0
                    C.assito(A_, B_, max(zt(0), zt(Lw)) * 0 + zlow, (lambda s, f=zt: f(s)), nrm, verticale=True, spessa=0.025)
            elif pareti == "graticcio":
                C.graticcio(A_ + d * rpal * 0.6, B_ - d * rpal * 0.6, 0.02, (lambda s, f=zt: f(s) - 0.01), nrm, fitto=True,
                            buchi=[(b[0] - rpal * 0.6, b[1] - rpal * 0.6, b[2], b[3]) for b in buchi], r_verga=(0.011, 0.018), passo=0.26, r_pal=0.03)
            else:
                C.assito(A_ + d * rpal * 0.6, B_ - d * rpal * 0.6, 0.02, (lambda s, f=zt: f(s) - 0.01), nrm, verticale=True,
                         buchi=[(b[0] - rpal * 0.6, b[1] - rpal * 0.6, b[2], b[3]) for b in buchi], larghe=(0.16, 0.3), spessa=0.028)
                if rosicchia and nome == "davanti":                                          # due assi rinchiodate in basso, rosicchiate
                    for k in range(2):
                        xs_ = x0 + rr.uniform(0.1, max(0.15, W - 0.5))
                        if porta_x - 0.3 < xs_ < porta_x + pw + 0.05: continue
                        C.asse_rosicchiata([xs_, y0 - 0.045, 0.0], [1, 0, 0], [0, 0, 1], [0, -1, 0], rr.uniform(0.18, 0.26), rr.uniform(0.35, 0.55), 0.022)
        # architrave sopra la porta e stipiti
        if porta is not None:
            if pareti == "pietra_a_secco":                                                     # il muro di pietra sta dentro la pianta (y da 0 a sp)
                G.asse(L, "pietra", [porta_x - 0.2, y0 + sp_muro / 2, ph + 0.06], [porta_x + pw + 0.2, y0 + sp_muro / 2, ph + 0.06], sp_muro * 0.95, 0.12, [0, 0, 1], C.n(), smusso=0.02, storta=0.006)
            else:
                G.asse(L, "palo", [porta_x - 0.12, y0 - 0.05, ph + 0.05], [porta_x + pw + 0.12, y0 - 0.05, ph + 0.05], 0.1, 0.09, [0, -1, 0], C.n(), smusso=0.012)
                for xx in (porta_x - 0.04, porta_x + pw + 0.04):
                    G.asse(L, "palo", [xx, y0 - 0.05, 0.0], [xx, y0 - 0.05, ph + 0.02], 0.08, 0.08, [0, -1, 0], C.n(), smusso=0.012)
            porta_cella(C, porta, porta_x, pw, ph, y0 - (0.0 if pareti == "pietra_a_secco" else 0.06), rosicchia)
        # tetto
        if manto:
            sporto = (rr.uniform(0.25, 0.4) if manto == "paglia" else rr.uniform(0.15, 0.28), rr.uniform(0.12, 0.25))
            xs0, xs1, ye0 = x0, x1, y0
            zc = C.tetto(xs0, xs1, ye0, y1 + (0.0 if tipo != "addossato_al_muro" else -0.02), zfront + 0.06 - (ye0 - y0) * T * 0, PEND, manto, forma=ftetto, sporto=sporto,
                         muschio="muschio_sul_tetto" in segni, rattoppo="rattoppo" in segni and manto == "paglia", zavorra=manto in ("assi", "zolle") and rr.random() < 0.5)
            H_tot = zc + 0.3
        if "rattoppo" in segni and manto != "paglia":
            # rattoppo sulle pareti: verghe nuove intrecciate in un buco del graticcio, assi nuove inchiodate di traverso,
            # pietre nuove (più chiare, senza licheni) rimesse nel muro, tronco nuovo
            if pareti == "graticcio":
                if "verga_nuova" not in L.mat: L.materiale("verga_nuova", G.t_corteccia_verga(C.n(), [0.5, 0.42, 0.3], 0.1))
                xa = x1 + 0.03; ya0 = rr.uniform(0.2, max(0.25, P_ - 0.7)); za = rr.uniform(0.15, 0.4)
                for k in range(rr.integers(5, 8)):
                    zz = za + k * 0.035; G.verga(L, "verga_nuova", np.c_[np.full(6, xa + 0.012 * (k % 2)), np.linspace(ya0, ya0 + rr.uniform(0.4, 0.6), 6), zz + 0.004 * np.sin(np.arange(6) * 2.6)], 0.009, C.n(), rastrema=0.3)
            elif pareti in ("assi", "tronchi_sovrapposti"):
                if "asse_nuova" not in L.mat: L.materiale("asse_nuova", G.t_legno(C.n(), C.LG, 0.05))
                za = rr.uniform(0.2, 0.5)
                for k in range(2):
                    G.asse(L, "asse_nuova", [x1 + 0.035 + (0.05 if pareti == "tronchi_sovrapposti" else 0), 0.15, za + k * 0.2], [x1 + 0.035 + (0.05 if pareti == "tronchi_sovrapposti" else 0), min(P_ - 0.1, 1.2), za + k * 0.2 + rr.uniform(-0.06, 0.06)], 0.15, 0.022, [1, 0, 0], C.n())
            else:
                if "pietra_nuova" not in L.mat: L.materiale("pietra_nuova", G.t_pietra(C.n(), {**C.PI, "tinte": [list(np.clip(np.array(t) * 1.12, 0, 1)) for t in C.PI["tinte"]]}))
                for k in range(rr.integers(4, 7)):
                    G.sasso(L, "pietra_nuova", [x1 + 0.02, rr.uniform(0.4, 0.9), rr.uniform(0.2, 0.6)], [0.18, 0.3, 0.13], C.n(), piatto=1, sud=2)
            if manto in ("scandole", "assi", "lastre_di_pietra", "zolle") and pareti == "pietra_a_secco" and False: pass
    if tipo == "cella_di_pietra_a_volta" and "rattoppo" in segni:
        if "pietra_nuova" not in L.mat: L.materiale("pietra_nuova", G.t_pietra(C.n(), {**C.PI, "tinte": [list(np.clip(np.array(t) * 1.12, 0, 1)) for t in C.PI["tinte"]]}))
        a0 = rr.uniform(0.4, 1.2)
        for k in range(rr.integers(4, 7)):
            a_ = a0 + rr.uniform(-0.25, 0.25); zz = rr.uniform(0.3, 0.9); rC = D_ / 2 - 0.03
            G.sasso(L, "pietra_nuova", [rC * math.cos(a_), D_ / 2 + rC * math.sin(a_), zz], [0.25, 0.2, 0.13], C.n(), piatto=1, sud=2)

    # ---- fango schizzato sul piede della facciata (e sulla cella tonda)
    if "fango_schizzato" in segni:
        if tipo == "cella_di_pietra_a_volta":
            for k in range(6):
                a_ = -math.pi / 2 + (k - 2.5) * 0.35; rC = D_ / 2 + 0.03; c_ = np.array([0.0, D_ / 2])
                A_ = c_ + rC * np.array([math.cos(a_ - 0.17), math.sin(a_ - 0.17)]); B_ = c_ + rC * np.array([math.cos(a_ + 0.17), math.sin(a_ + 0.17)])
                if abs(a_ + math.pi / 2) < 0.3: continue
                C.schizzi(A_, B_, [math.cos(a_), math.sin(a_), 0], alto=0.5)
        elif tipo != "tettoia_aperta_con_recinto":
            off = 0.0 if pareti == "pietra_a_secco" else (0.05 if pareti != "tronchi_sovrapposti" else 0.11)
            for a_, b_ in ((x0, porta_x - 0.06), (porta_x + pw + 0.06, x1)):
                if b_ - a_ > 0.15: C.schizzi([a_, y0 - off - 0.01], [b_, y0 - off - 0.01], [0, -1, 0], alto=rr.uniform(0.35, 0.55))

    # ---- recinto della corte con il cancello
    gw = rr.uniform(0.8, 1.0); gx = rr.uniform(cx0 + 0.25, cx1 - gw - 0.25)
    y_att = 0.0 if tipo != "cella_di_pietra_a_volta" else D_ / 2 * (1 - math.sqrt(max(0.0, 1 - (Wc / D_) ** 2)))
    sp_cella = 0.0
    lati = [((cx0, y_att - sp_cella), (cx0, cy0), [-1, 0, 0]), ((cx0, cy0), (gx, cy0), [0, -1, 0]),
            ((gx + gw, cy0), (cx1, cy0), [0, -1, 0]), ((cx1, cy0), (cx1, y_att - sp_cella), [1, 0, 0])]
    for A, B, nrm in lati:
        recinto_lato(C, recinto, A, B, nrm, hR, rosicchia, cort)
    cancello_corte(C, cancello, recinto, gx, gw, cy0, hR, rosicchia, cort)

    # ---- palo da grattatoio nella corte (o il palo d'angolo del recinto lucidato)
    if "palo_lucidato_dallo_sfregamento" in segni:
        C.palo_sfregato([rr.uniform(cx0 + 0.4, cx1 - 0.4), rr.uniform(cy0 + 0.35, cy0 * 0.4), 0.0], rr.uniform(0.95, 1.3), rr.uniform(0.07, 0.1))

    # ---- trogolo: lungo il recinto davanti, così si riempie da fuori senza entrare (o contro la cella)
    tx = gx - Lt / 2 - 0.25 if gx - cx0 > Lt + 0.5 else gx + gw + Lt / 2 + 0.25
    tx = float(np.clip(tx, cx0 + Lt / 2 + 0.1, cx1 - Lt / 2 - 0.1))
    C.trogolo(trog, [tx, cy0 + 0.32, 0.0], Lt)
    if rosicchia and trog == "assi_a_cassetta": pass
    # ---- vicino: letamaio o secchio del pastone
    if vicino == "letamaio":
        lx = cx1 + 0.75 if rr.random() < 0.5 else cx0 - 0.75; ly = rr.uniform(cy0 + 0.3, -0.3)
        letamaio_piccolo(C, [lx, ly], rr.uniform(0.45, 0.7))
    elif vicino == "secchio_del_pastone":
        C.secchio([gx + gw + 0.35, cy0 - 0.45, 0.0])

    righe = [f"{tipo.replace('_', ' ')} · " + (f"{manto.replace('_', ' ')} · {ftetto.replace('_', ' ')}" if manto else "volta di pietra"),
             f"{pareti.replace('_', ' ')} · recinto {recinto.replace('_', ' ')} · cancello {cancello.replace('_', ' ')}" + (f" · porta {porta.replace('_', ' ')}" if porta else ""),
             ", ".join(x.replace("_", " ") for x in [s for s in segni if s != "niente"] + [suolo, f"trogolo {trog}", stato, legno])]
    ingombro = [GX1 - GX0, GY1 - GY0, max(H_tot, 1.4)]
    return sc, m, righe, ingombro


def cella_a_volta(C, D, Hg, pw, ph, porta, rosicchia):
    """Cella tonda di pietra a secco con la falsa cupola (cwt mochyn): corsi di pietre piatte che sporgono ognuno un po' verso
    dentro fino a chiudere; una lastra piatta in cima; porta bassa con architrave di una lastra sola. Le pietre pendono un poco in fuori
    (la pioggia scola), e i corsi si fanno più sottili verso l'alto."""
    L, rr = C.L, C.rr; R0 = D / 2; c = np.array([0.0, R0]); sp = rr.uniform(0.45, 0.6); nomi = C.pietre()
    a_porta = -math.pi / 2; z = 0.0; r = R0; k = 0; hw = rr.uniform(0.8, 1.05)
    while r > 0.22:
        hc = rr.uniform(0.08, 0.12) * (1.0 if z < hw else 0.8)
        circ = 2 * math.pi * r; n = max(7, int(circ / rr.uniform(0.26, 0.36)))
        a0 = rr.uniform(0, 2 * math.pi / n)
        for i in range(n):
            a = a0 + 2 * math.pi * i / n + rr.normal(0, 0.03)
            da = abs(math.atan2(math.sin(a - a_porta), math.cos(a - a_porta)))
            if z + hc * 0.5 < ph and da * r < pw / 2 + 0.03: continue
            w = circ / n * 1.12; dep = sp * (0.9 if z < hw else 0.75)
            cen = c + (r - dep / 2) * np.array([math.cos(a), math.sin(a)])
            nm = nomi[int(rr.integers(3))]; G.sasso(L, nm, [0, 0, 0], [dep, w * 0.98, hc * 1.05], C.n(), piatto=0, sud=2, squadra=rr.uniform(0.6, 0.85))
            Vv, F, UV = L.dati[nm][-1]
            tilt = 0.12 if z > hw else 0.04                                            # pendenza in fuori
            ct, st_ = math.cos(tilt), math.sin(tilt); Vv = Vv @ np.array([[ct, 0, -st_], [0, 1, 0], [st_, 0, ct]]).T
            ca, sa = math.cos(a), math.sin(a); Vv = Vv @ np.array([[ca, sa, 0], [-sa, ca, 0], [0, 0, 1]]) + [cen[0], cen[1], z + hc * 0.55]
            L.dati[nm][-1] = (Vv, F, UV + rr.uniform(0, 3, 2))
        z += hc * 0.98; k += 1
        if z > hw: r -= rr.uniform(0.055, 0.075) * (1 + 0.5 * max(0.0, (z - hw) / 0.8))      # sporgenza dei corsi verso dentro
    G.sasso(L, "pietra", [c[0], c[1], z + 0.03], [r * 2 + 0.25, r * 2 + 0.18, 0.08], C.n(), piatto=1, sud=2, squadra=0.7)    # lastra di chiusura
    # architrave e soglia della porta
    G.asse(L, "pietra", [-pw / 2 - 0.25, c[1] - R0 + sp / 2, ph + 0.06], [pw / 2 + 0.25, c[1] - R0 + sp / 2, ph + 0.06], sp * 1.05, 0.13, [0, 0, 1], C.n(), smusso=0.025, storta=0.008)
    G.asse(L, "pietra", [-pw / 2 - 0.05, c[1] - R0 + sp / 2, 0.02], [pw / 2 + 0.05, c[1] - R0 + sp / 2, 0.02], sp * 1.0, 0.06, [0, 0, 1], C.n(), smusso=0.02)
    # erba e muschio fra le pietre in alto
    for _ in range(int(10 + 10 * C.st)):
        a = rr.uniform(0, 2 * math.pi); zz = rr.uniform(hw * 0.5, z); rz = R0 - max(0, zz - hw) * 0.55
        C.ciuffo([c[0] + rz * math.cos(a), c[1] + rz * math.sin(a), zz], [math.cos(a) * 0.5, math.sin(a) * 0.5, 0.8], rr.integers(3, 6), alto=rr.uniform(0.04, 0.1))
    if porta == "tavola_scorrevole": porta_cella(C, porta, -pw / 2, pw, ph, c[1] - R0 - 0.02, rosicchia)
    return z + 0.2


def porta_cella(C, porta, px, pw, ph, yf, rosicchia):
    """Porta della cella sulla faccia y = yf (verso y<0)."""
    L, rr = C.L, C.rr
    if porta == "apertura_bassa" or porta is None: return
    if porta == "tavola_scorrevole":
        # tavola (o due assi con traverse) che scorre di lato in due guide di legno, sopra e sotto; aperta a metà
        ap = rr.uniform(0.25, 0.7) * pw; w = pw + 0.12; xL = px - 0.06 + ap
        for zz in (0.06, ph + 0.02):
            G.asse(L, "palo", [px - 0.15, yf - 0.03, zz], [px + pw + 0.75, yf - 0.03, zz], 0.06, 0.04, [0, -1, 0], C.n())
        n = 2 if w > 0.5 else 1; wa = w / n
        for k in range(n):
            o = np.array([xL + k * wa, yf - 0.065, 0.04])
            C.asse_rosicchiata(o, [1, 0, 0], [0, 0, 1], [0, -1, 0], wa - 0.004, ph + 0.04, 0.025, morsi=rosicchia and k == 0)
        G.asse(L, "asse2", [xL + 0.03, yf - 0.1, ph * 0.5], [xL + w - 0.03, yf - 0.1, ph * 0.5], 0.08, 0.022, [0, -1, 0], C.n())
        G.verga(L, "palo", np.array([[xL + 0.08, yf - 0.12, ph * 0.5], [xL + 0.08, yf - 0.2, ph * 0.5 + 0.01]]), 0.014, C.n(), rastrema=0.1)   # maniglia: piolo
    else:
        # porticina di tavole su due traverse e una diagonale, cardini a bandella di ferro, socchiusa; chiusa con un paletto di legno
        if "ferro" not in L.mat: L.materiale("ferro", G.t_tinta([0.2, 0.17, 0.15], 0.6))
        ap = rr.uniform(0.15, 0.9); hinge = np.array([px, yf - 0.03, 0.03]); dd = np.array([-math.cos(ap) * -1, -math.sin(ap), 0.0]); dd = np.array([math.cos(ap), -math.sin(ap), 0.0])
        nrm = np.array([-dd[1], dd[0], 0.0]) * -1; nrm = np.array([dd[1], -dd[0], 0.0]) * -1
        if nrm[1] > 0: nrm = -nrm
        n = 3; wa = pw / n
        for k in range(n):
            C.asse_rosicchiata(hinge + dd * (k * wa), dd, [0, 0, 1], nrm, wa - 0.004, ph - 0.02, 0.024, morsi=rosicchia and k == n - 1)
        for zz in (0.12, ph - 0.12):
            G.asse(L, "asse2", hinge + dd * 0.03 + [0, 0, zz] + nrm * 0.012, hinge + dd * (pw - 0.03) + [0, 0, zz] + nrm * 0.012, 0.08, 0.022, nrm, C.n())
            G.asse(L, "ferro", hinge + [0, 0, zz] + nrm * 0.025 - dd * 0.04, hinge + dd * 0.3 + [0, 0, zz] + nrm * 0.025, 0.035, 0.005, nrm, C.n())
        a_ = hinge + dd * 0.05 + [0, 0, 0.18]; b_ = hinge + dd * (pw - 0.06) + [0, 0, ph - 0.2]
        G.asse(L, "asse2", a_ + nrm * 0.012, b_ + nrm * 0.012, 0.07, 0.022, nrm, C.n())


def recinto_lato(C, recinto, A, B, nrm, hR, rosicchia, cort):
    L, rr = C.L, C.rr; A = np.asarray(A, float); B = np.asarray(B, float)
    Lp = float(np.linalg.norm(B - A))
    if Lp < 0.2: return
    d = (B - A) / Lp; nn = np.asarray(nrm[:2], float)
    if recinto == "muretto_a_secco":
        sp = rr.uniform(0.38, 0.48); C.muretto(A + nn * 0.0, B, hR * 0.95, sp)
        nomi = C.pietre(); t = 0.06; rot = math.atan2(d[1], d[0])                     # copertina di pietre ritte in coltello, accostate
        while t < Lp - 0.04:
            w = rr.uniform(0.07, 0.13); c = A + d * (t + w / 2); hh = rr.uniform(0.16, 0.24)
            C.pietra_posata(nomi[int(rr.integers(3))], [c[0], c[1], hR * 0.95 + hh / 2 - 0.02], [w, sp * rr.uniform(0.8, 0.95), hh], rot + rr.normal(0, 0.05), inclina=0)
            t += w + 0.005
        return
    n_p = max(2, int(Lp / (1.5 if recinto == "pali_e_traverse" else 1.1)) + 1)
    pali = [A + d * t for t in np.linspace(0, Lp, n_p)]
    rp = rr.uniform(0.05, 0.065)
    for p in pali: C.palo([p[0], p[1], 0.0], hR + rr.uniform(0.05, 0.15), rp, corteccia=cort or recinto != "steccato_di_tavole")
    if recinto == "graticcio_robusto":
        C.graticcio(A, B, 0.0, hR, nrm, fitto=True, r_pal=0.03, passo=0.3, r_verga=(0.013, 0.022))
    elif recinto == "pali_e_traverse":
        # traverse di pali tondi legate o inchiodate sul lato interno; la più bassa vicina a terra (il maiale passa sotto)
        quote = [0.14, 0.14 + (hR - 0.2) * 0.45, hR - 0.06]
        for k, zz in enumerate(quote):
            P = np.array([np.r_[A + d * t - nn * (rp + 0.03), zz + 0.03 * math.sin(t * 1.7 + k) - 0.01 * t * k] for t in np.linspace(-0.12, Lp + 0.12, 8)])
            G.verga(L, "palo_corteccia", P, rr.uniform(0.032, 0.048), C.n(), rastrema=0.25, k=8)
            for p in pali:                                                                 # legature di vimini sui pali
                c = np.r_[p - nn * (rp * 0.5 + 0.02), zz]
                aa = np.linspace(0, 2 * math.pi * 2.2, 22)
                G.estrudi(L, C.verga_mat(), np.c_[c[0] + (rp + 0.03) * np.cos(aa) * 0.9, c[1] + (rp + 0.03) * np.sin(aa) * 0.9, c[2] - 0.03 + aa * 0.005], G.tondo(0.005, 5), tappi=False)
    else:
        # steccato: due correnti e tavole ritte accostate, cime tagliate storte; qualche tavola morsa in basso dai maiali
        for zz in (0.18, hR - 0.15):
            G.asse(L, "palo" if not cort else "palo_corteccia", np.r_[A - d * 0.05 + nn * (rp + 0.04), zz], np.r_[B + d * 0.05 + nn * (rp + 0.04), zz], 0.09, 0.06, np.r_[nn, 0], C.n(), smusso=0.012, storta=0.006)
        t = 0.0; ex = np.r_[d, 0]; en = np.r_[nn, 0]
        while t < Lp - 0.05:
            w = min(rr.uniform(0.12, 0.24), Lp - t); h = hR + rr.uniform(-0.05, 0.08)
            o = np.r_[A + d * t + nn * (rp + 0.1), rr.uniform(0.0, 0.04)]
            C.asse_rosicchiata(o, ex, [0, 0, 1], en, w - rr.uniform(0.008, 0.03), h, 0.022, morsi=rosicchia and rr.random() < 0.18, mat="asse" if rr.random() < 0.5 else "asse2")
            t += w


def cancello_corte(C, cancello, recinto, gx, gw, y, hR, rosicchia, cort):
    L, rr = C.L, C.rr
    for xx in (gx, gx + gw): C.palo([xx, y, 0.0], hR + 0.18, rr.uniform(0.065, 0.08), corteccia=cort)   # pali del varco più grossi
    if cancello == "cancelletto_di_tavole":
        # tavole ritte su due traverse e una saetta, appeso con anelli di vimini ritorti; chiuso o socchiuso, legato con un cappio di corda
        ap = rr.uniform(0.0, 0.6) if rr.random() < 0.5 else 0.0
        hinge = np.array([gx + 0.08, y - 0.08, 0.06]); dd = np.array([math.cos(ap), -math.sin(ap), 0.0]); nrm = np.array([-math.sin(ap), -math.cos(ap), 0.0])
        t = 0.0; wtot = gw - 0.16
        while t < wtot - 0.04:
            w = min(rr.uniform(0.14, 0.22), wtot - t)
            C.asse_rosicchiata(hinge + dd * t, dd, [0, 0, 1], nrm, w - 0.012, hR - 0.08, 0.022, morsi=rosicchia and rr.random() < 0.3)
            t += w
        for zz in (0.16, hR - 0.2):
            G.asse(L, "asse2", hinge + dd * 0.02 + [0, 0, zz] - nrm * 0.035, hinge + dd * (wtot - 0.02) + [0, 0, zz] - nrm * 0.035, 0.09, 0.024, -nrm, C.n())
        G.asse(L, "asse2", hinge + dd * 0.05 + [0, 0, 0.2] - nrm * 0.035, hinge + dd * (wtot - 0.06) + [0, 0, hR - 0.25] - nrm * 0.035, 0.08, 0.024, -nrm, C.n())
        for zz in (0.18, hR - 0.18):                                                         # anelli di vimini attorno al palo
            aa = np.linspace(0, 2 * math.pi, 14); G.estrudi(L, C.verga_mat(), np.c_[gx + 0.09 * np.cos(aa), y + 0.09 * np.sin(aa), np.full(14, zz)], G.tondo(0.01, 6), tappi=False)
        if ap == 0.0:
            c = np.array([gx + gw, y, hR - 0.15]); aa = np.linspace(0, 2 * math.pi, 14)
            G.estrudi(L, "corda", np.c_[c[0] - 0.05 + 0.11 * np.cos(aa), c[1] + 0.07 * np.sin(aa), c[2] + 0.02 * np.sin(aa * 2)], G.tondo(0.008, 6), tappi=False)
    elif cancello == "pali_infilati":
        # pali (o stanghe) infilati fra due coppie di paletti piantati ai lati del varco; uno sfilato e appoggiato a terra
        for xx in (gx, gx + gw):
            C.palo([xx + 0.0, y + 0.13, 0.0], hR + 0.05, 0.04, corteccia=True)
        n = rr.integers(3, 5); quote = np.linspace(0.18, hR - 0.08, n); tolto = rr.integers(n) if rr.random() < 0.5 else -1
        for k, zz in enumerate(quote):
            if k == tolto:
                G.verga(L, "palo_corteccia", np.array([[gx - 0.3, y - 0.6, 0.04], [gx + gw * 0.6, y - 0.4, 0.04], [gx + gw + 0.3, y - 0.25, 0.045]]), 0.035, C.n(), rastrema=0.2, k=8)
                continue
            G.verga(L, "palo_corteccia", np.array([[gx - 0.18, y + 0.065, zz], [gx + gw / 2, y + 0.065, zz - 0.01], [gx + gw + 0.2, y + 0.065, zz + rr.normal(0, 0.02)]]), rr.uniform(0.03, 0.042), C.n(), rastrema=0.2, k=8)
    else:
        # graticcio (pannello di vimini) legato ai pali con legacci di salice ritorti
        C.graticcio([gx + 0.05, y - 0.05], [gx + gw - 0.05, y - 0.05], 0.03, hR, [0, -1, 0], fitto=True, r_pal=0.02, passo=0.22, r_verga=(0.01, 0.016))
        for xx in (gx, gx + gw):
            for zz in (0.2, hR - 0.15):
                aa = np.linspace(0, 2 * math.pi * 2, 24); c = np.array([xx, y - 0.02, zz])
                G.estrudi(L, C.verga_mat(), np.c_[c[0] + 0.1 * np.cos(aa), c[1] + 0.07 * np.sin(aa), c[2] + aa * 0.004], G.tondo(0.006, 5), tappi=False)


def letamaio_piccolo(C, c, r):
    """Mucchio di letame e paglia sporca accanto al porcile: cumulo basso schiacciato, paglia che sporge, scolo scuro intorno."""
    L, rr = C.L, C.rr
    if "letame" not in L.mat:
        t = G.t_terra(C.n(), razzolata=False, fango=0.6, paglia=1.0, sterco=1.0); t["col"] = t["col"] * 0.7; L.materiale("letame", t)
    du = 0.03; X, Y = np.meshgrid(np.arange(-r * 1.3, r * 1.3, du), np.arange(-r * 1.3, r * 1.3, du), indexing="ij")
    d = np.hypot(X / r, Y / (r * 0.8)) + 0.18 * G.rumore(*X.shape, 6, 6, C.n())
    Z = r * 0.55 * smooth(1.0, 0.0, d) ** 0.8 + 0.02 * G.rumore(*X.shape, 3, 3, C.n()) * (d < 1) + 0.006
    G.foglio(L, "letame", X.shape[0], X.shape[1], np.stack([X + c[0], Y + c[1], Z], -1), np.stack([X, Y], -1))
    for _ in range(90):                                                                         # paglia che sporge dal cumulo
        a = rr.uniform(0, 2 * math.pi); rr_ = rr.uniform(0, 0.95) * r; p = np.array([c[0] + math.cos(a) * rr_, c[1] + math.sin(a) * rr_ * 0.8, 0.0])
        p[2] = r * 0.55 * smooth(1.0, 0.0, rr_ / r) ** 0.8; dirn = np.array([math.cos(a + rr.normal(0, 0.8)), math.sin(a + rr.normal(0, 0.8)), rr.uniform(-0.1, 0.4)])
        G.estrudi(L, "paglia_filo", np.array([p - dirn * 0.03, p + dirn * rr.uniform(0.06, 0.15)]), G.tondo(0.0025, 4), tappi=False)
    if "forca" not in L.mat: pass
