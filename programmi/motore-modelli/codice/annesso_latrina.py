# Latrina (annesso del cortile): costruttore per annesso.py (ANNESSO=latrina). Thread «Creare annessi e cortili del villaggio», 25/12.
# Tipi dalla scheda ricerca-reale/schede-variabili/latrina.json: casotto di assi sul pozzo nero, casotto di graticcio, trave sulla fossa
# con paravento, casotto su pali sopra il fosso. Fossa scavata col rivestimento, sedile di tavole col buco, porta, tetto; dentro muschio,
# fieno o secchio. Facciata (porta) verso y<0, suolo a z=0.
import math
import numpy as np
import annesso_geo as G
from annesso_geo import lin, smooth, rumore


def liquame(C):
    L = C.L
    if "liquame" not in L.mat:
        L.materiale("liquame", dict(col=lin(np.array([0.13, 0.1, 0.06]))[None, None, :] * (1 + 0.15 * rumore(32, 32, 6, 6, C.n()))[..., None], alt=np.zeros((32, 32)), tile=(0.8, 0.8), ruvido=0.15, forza=0.2))
    return "liquame"


def sedile(C, x0, x1, y, prof, h, buchi, nrm_y=-1):
    """Panca del sedile: piano di tavole col buco tondo (o due) tagliato nel legno, fronte di assi, il tutto sopra la fossa."""
    L, rr = C.L, C.rr; spes = 0.035
    du = 0.012; X, Y = np.meshgrid(np.arange(x0, x1 + 1e-6, du), np.arange(y, y + prof + 1e-6, du), indexing="ij")
    cs = [((x0 + x1) / 2, y + prof * 0.45)] if buchi == "uno" else [(x0 + (x1 - x0) * 0.3, y + prof * 0.45), (x0 + (x1 - x0) * 0.7, y + prof * 0.45)]
    m = np.ones(X.shape, bool)
    for cx, cy in cs: m &= np.hypot((X - cx) / 0.13, (Y - cy) / 0.115) > 1.0
    Z = np.full(X.shape, h) + 0.002 * rumore(*X.shape, 8, 8, C.n())
    idx = np.arange(X.size).reshape(X.shape); F = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1)
    mc = m[:-1, :-1] & m[1:, :-1] & m[1:, 1:] & m[:-1, 1:]
    if "asse_unta" not in L.mat:                                                    # piano lisciato e scurito dall'uso attorno al buco
        L.materiale("asse_unta", G.sporca(G.t_legno(C.n(), C.LG, C.st * 1.2, tile=(0.3, 0.6), nu=128, nv=256), C.n(), [0.22, 0.17, 0.12], 0.4, macchia=12))
    L.aggiungi("asse_unta", np.stack([X, Y, Z], -1).reshape(-1, 3), F[mc].reshape(-1, 4), np.stack([Y, X], -1).reshape(-1, 2))
    L.aggiungi("asse_unta", np.stack([X, Y, Z - spes], -1).reshape(-1, 3), F[mc].reshape(-1, 4)[:, ::-1], np.stack([Y, X], -1).reshape(-1, 2))
    for cx, cy in cs:                                                               # bordo interno del buco (spessore della tavola)
        aa = np.linspace(0, 2 * math.pi, 33); ring = np.c_[cx + 0.13 * np.cos(aa), cy + 0.115 * np.sin(aa)]
        V = np.vstack([np.c_[ring, np.full(33, h)], np.c_[ring, np.full(33, h - spes)]])
        L.aggiungi("asse_unta", V, [[i, 33 + i, 33 + i + 1, i + 1] for i in range(32)], np.r_[np.c_[aa * 0.12, np.zeros(33)], np.c_[aa * 0.12, np.full(33, spes)]])
    for k, xx in enumerate(np.arange(x0, x1 - 0.05, 0.22)):                          # fronte della panca
        G.asse(L, "asse" if k % 2 else "asse2", [min(xx + 0.11, x1 - 0.11), y + 0.012, 0.0], [min(xx + 0.11, x1 - 0.11), y + 0.012, h - spes], 0.215, 0.024, [0, nrm_y, 0], C.n(), storta=0.002)


def fossa(C, x0, x1, y0, y1, riv, prof=0.5):
    """Fossa del pozzo nero: buca col bordo rivestito (graticcio, assi, pietre a secco o terra nuda) e il liquame scuro dentro."""
    L, rr = C.L, C.rr; liquame(C)
    zl = -prof * rr.uniform(0.5, 0.75)
    Q = np.array([[[x0, y0, zl], [x0, y1, zl]], [[x1, y0, zl], [x1, y1, zl]]]); G.foglio(L, "liquame", 2, 2, Q, Q[..., :2])
    lati = [((x0, y0), (x1, y0), [0, 1, 0]), ((x1, y0), (x1, y1), [-1, 0, 0]), ((x1, y1), (x0, y1), [0, -1, 0]), ((x0, y1), (x0, y0), [1, 0, 0])]
    for A, B, nrm in lati:
        A_, B_ = np.asarray(A, float), np.asarray(B, float)
        if riv == "graticcio": C.graticcio(A_, B_, zl - 0.05, 0.06, nrm, fitto=True, r_pal=0.02, passo=0.25, sporge=(0.0, 0.0))
        elif riv == "assi": C.assito(A_, B_, zl - 0.05, 0.03, nrm, verticale=False, larghe=(0.16, 0.22))
        elif riv == "pietra_a_secco": C.muretto(A_ - np.asarray(nrm[:2]) * 0.11, B_ - np.asarray(nrm[:2]) * 0.11, 0.03, 0.22, z0=zl - 0.02)                 # h = quota della cima (a filo del suolo)
        else:
            Q = np.array([[[A_[0], A_[1], zl], [A_[0], A_[1], 0.0]], [[B_[0], B_[1], zl], [B_[0], B_[1], 0.0]]])
            if "terra_fossa" not in L.mat: L.materiale("terra_fossa", G.t_terra(C.n(), razzolata=False, fango=0.7))
            G.foglio(L, "terra_fossa", 2, 2, Q, np.array([[[0, zl], [0, 0]], [[np.linalg.norm(B_ - A_), zl], [np.linalg.norm(B_ - A_), 0]]]))


def latrina(C, R, SC, estrai, estrai_molti, misura, avvisi):
    L, rr = C.L, C.rr
    tipo = estrai("tipo", "forma_base", "tipo")
    trave = tipo == "trave_sulla_fossa_con_paravento"
    manto = "nessuno" if trave else estrai("tetto", "struttura", "tetto", ammessi=["paglia", "assi", "scandole"])
    porta = "nessuna" if trave else estrai("porta", "struttura", "porta", ammessi=["porta_di_tavole", "tenda_di_sacco", "graticcio_appoggiato"])
    buchi = estrai("buchi", "struttura", "buchi_nel_sedile") if not trave else "uno"
    riv = estrai("rivestimento", "struttura", "rivestimento_della_fossa")
    dentro = estrai("dentro", "sopra_addosso", "dentro")
    seg_ok = ["assi_marce_al_piede", "muschio_sul_tetto", "rattoppo", "terreno_scuro_e_bagnato", "niente"]
    if manto == "nessuno": seg_ok.remove("muschio_sul_tetto")
    if tipo not in ("casotto_di_assi_sul_pozzo", "su_pali_sopra_il_fosso"): seg_ok.remove("assi_marce_al_piede")
    segni = estrai_molti("segni", "sopra_addosso", "segni", ammessi=seg_ok)
    accesso = estrai("accesso", "attorno", "accesso"); suolo = estrai("suolo", "attorno", "suolo")
    legno, finitura, stato = C.legno_scelto, C.finitura, C.stato
    sc = dict(tipo=tipo, tetto=manto, porta=porta, buchi=buchi, rivestimento=riv, dentro=dentro, segni=segni, accesso=accesso, suolo=suolo,
              legno=legno, finitura=finitura, stato=stato)
    W = misura("larghezza"); P_ = misura("profondita"); Hg = misura("altezza_gronda"); hs = misura("sedile_alto")
    if buchi == "due": W = max(W, 1.35)
    m = dict(larghezza=round(W, 2), profondita=round(P_, 2), altezza_gronda=round(Hg, 2), sedile_alto=round(hs, 2))
    x0, x1, y0, y1 = -W / 2, W / 2, -P_ / 2, P_ / 2
    cort = finitura == "con_corteccia"; marce = "assi_marce_al_piede" in segni
    if marce and "asse_marcia" not in L.mat:
        L.materiale("asse_marcia", G.sporca(G.sporca(G.t_legno(C.n(), C.LG, 1.9), C.n(), [0.14, 0.12, 0.09], 0.7, macchia=8), C.n(), [0.28, 0.33, 0.16], 0.3, macchia=5))
    # ---- suolo (col fosso per il tipo su pali)
    GX0, GX1, GY0, GY1 = x0 - 1.1, x1 + 1.1, y0 - 1.6, y1 + 1.0
    fosso = tipo == "su_pali_sopra_il_fosso"
    # buca della fossa nel suolo (aperta per la trave, sotto il pavimento e lo sportello per i casotti)
    if trave: buca = (x0 + 0.1, x1 - 0.1, -0.38, 0.38)
    elif not fosso: buca = (x0 + 0.08, x1 - 0.08, y0 + P_ * 0.35, y1 + 0.35)
    else: buca = None
    def quota(X, Y):
        Z = 0.0 * X
        if buca:
            bx0, bx1, by0, by1 = buca
            dentro_ = np.minimum(np.minimum(X - bx0, bx1 - X), np.minimum(Y - by0, by1 - Y))
            Z = Z - 0.5 * smooth(-0.02, 0.03, dentro_)
        if fosso: Z = Z - 0.55 * smooth(0.9, 0.35, np.abs(Y - (y0 + y1) / 2 - 0.1 * np.sin(X * 1.3)) / 1.0)     # fosso lungo x sotto il casotto
        return Z
    tipo_s = {"erba_alta": "erba_rada", "fango": "fango", "terra_battuta": "terra_battuta"}[suolo]
    Zs = C.suolo(GX0, GX1, GY0, GY1, tipo_s, sterco=0.05, z=quota)
    if fosso:
        if "acqua" not in L.mat: L.materiale("acqua", dict(col=lin(np.array([0.14, 0.15, 0.11]))[None, None, :] * np.ones((8, 8, 3)), alt=np.zeros((8, 8)), tile=(1, 1), ruvido=0.06, forza=0.1))
        Q = np.array([[[GX0, (y0 + y1) / 2 - 0.55, -0.4], [GX0, (y0 + y1) / 2 + 0.55, -0.4]], [[GX1, (y0 + y1) / 2 - 0.55, -0.4], [GX1, (y0 + y1) / 2 + 0.55, -0.4]]])
        G.foglio(L, "acqua", 2, 2, Q, Q[..., :2])
    if suolo == "erba_alta":
        for _ in range(140):
            p = [rr.uniform(GX0, GX1), rr.uniform(GY0, GY1), 0.0]
            if x0 - 0.05 < p[0] < x1 + 0.05 and y0 - 0.05 < p[1] < y1 + 0.05: continue
            C.ciuffo(p, [0, 0, 1], rr.integers(6, 12), alto=rr.uniform(0.2, 0.5))
    if "terreno_scuro_e_bagnato" in segni:
        if "fango_scuro" not in L.mat: L.materiale("fango_scuro", G.t_fango(C.n(), 0.8))
        du = 0.04; X, Y = np.meshgrid(np.arange(x0 - 0.7, x1 + 0.7, du), np.arange(y0 - 0.2, y1 + 0.9, du), indexing="ij")
        d = np.hypot(X / (W / 2 + 0.5), (Y - y1 * 0.6) / (P_ / 2 + 0.5)) + 0.35 * rumore(*X.shape, 5, 5, C.n()); msk = d < 1.0
        Z = quota(X, Y) + 0.008
        idx = np.arange(X.size).reshape(X.shape); F = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1)
        mc = msk[:-1, :-1] & msk[1:, :-1] & msk[1:, 1:] & msk[:-1, 1:]
        if mc.any(): L.aggiungi("fango_scuro", np.stack([X, Y, Z], -1).reshape(-1, 3), F[mc].reshape(-1, 4), np.stack([X, Y], -1).reshape(-1, 2))

    zf = 0.0
    if trave:
        # fossa aperta lunga, pertica su due pali a forcella, paravento di graticcio a L
        fx0, fx1, fy0, fy1 = x0 + 0.1, x1 - 0.1, -0.38, 0.38
        fossa(C, fx0, fx1, fy0, fy1, riv)
        for xx in (fx0 - 0.15, fx1 + 0.15):
            top = C.palo([xx, 0.0, 0.0], hs + 0.02, 0.05, corteccia=True)
            for s_ in (-1, 1): G.verga(L, "palo_corteccia", np.array([top - [0, 0, 0.12], top + [0, s_ * 0.08, 0.1]]), 0.025, C.n(), rastrema=0.4, k=7)
        G.verga(L, "palo_corteccia" if cort else "palo", np.linspace([fx0 - 0.3, 0.0, hs + 0.07], [fx1 + 0.3, 0.0, hs + 0.06], 6), rr.uniform(0.06, 0.08), C.n(), rastrema=0.1, k=10)
        G.verga(L, "palo_corteccia", np.linspace([fx0 - 0.3, 0.42, hs + 0.35], [fx1 + 0.3, 0.42, hs + 0.33], 6), 0.04, C.n(), rastrema=0.1, k=8)   # appoggio per la schiena
        for xx in (fx0 - 0.3, fx1 + 0.3): C.palo([xx, 0.42, 0.0], hs + 0.38, 0.04, corteccia=True)
        hpar = rr.uniform(1.3, 1.6)
        C.graticcio([x0 - 0.2, y1 + 0.1], [x1 + 0.2, y1 + 0.1], 0.0, hpar, [0, 1, 0], fitto=True)
        C.graticcio([x1 + 0.2, y1 + 0.1], [x1 + 0.2, y0 - 0.1], 0.0, hpar, [1, 0, 0], fitto=True)
        Htot = hpar
    else:
        if fosso: zf = 0.25
        due = manto == "paglia"                                                       # la paglia vuole pendenza: due falde col colmo lungo x
        zfront = zf + Hg; zback = zfront if due else zf + Hg - P_ * rr.uniform(0.25, 0.35)   # assi e scandole: una falda che scende verso il retro
        PEND = rr.uniform(45, 52) if due else math.degrees(math.atan((zfront - zback) / P_))
        if fosso:
            for xa, ya in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
                C.palo([xa, ya, -0.6], (zfront if ya == y0 else zback) + 0.6 + 0.02, rr.uniform(0.06, 0.08), squadrato=not cort, corteccia=cort)
            for k, xa in enumerate(np.arange(x0 - 0.03, x1 + 0.03, 0.18)):
                if abs(xa + 0.09) < 0.12: continue                                     # varco sotto il buco
                G.asse(L, "asse" if k % 2 else "asse2", [xa + 0.09, y0 - 0.05, zf], [xa + 0.09, y1 + 0.05, zf], 0.17, 0.03, [0, 0, 1], C.n(), storta=0.002)
            for ya in (y0, y1): G.asse(L, "palo", [x0 - 0.1, ya, zf - 0.06], [x1 + 0.1, ya, zf - 0.06], 0.1, 0.09, [0, 0, 1], C.n(), smusso=0.012)
            a = np.array([0.0, y0 - 1.3, 0.02]); b = np.array([0.0, y0 - 0.02, zf + 0.03])        # passerella di due assi dalla riva
            for dx in (-0.12, 0.12): G.asse(L, "asse2", a + [dx, 0, 0], b + [dx, 0, 0], 0.22, 0.04, [0, -0.2, 1], C.n(), storta=0.004)
        else:
            fossa(C, x0 + 0.08, x1 - 0.08, y0 + P_ * 0.35, y1 + 0.35, riv)
            # sportello posteriore per vuotare la fossa (fuori dal casotto, dietro)
            for k in range(3):
                G.asse(L, "asse2", [x0 + 0.12 + k * (W - 0.24) / 3 + (W - 0.24) / 6, y1 + 0.02, 0.03], [x0 + 0.12 + k * (W - 0.24) / 3 + (W - 0.24) / 6, y1 + 0.33, 0.03], (W - 0.24) / 3 - 0.01, 0.03, [0, 0, 1], C.n())
            # pavimento di tavole davanti al sedile
            for k, xa in enumerate(np.arange(x0, x1, 0.18)):
                G.asse(L, "asse" if k % 2 else "asse2", [min(xa + 0.09, x1 - 0.09), y0 + 0.02, 0.02], [min(xa + 0.09, x1 - 0.09), y0 + P_ * 0.35, 0.02], 0.17, 0.03, [0, 0, 1], C.n())
        if not fosso:
            for xa, ya in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
                C.palo([xa, ya, 0.0], (zfront if ya == y0 else zback) + 0.02, rr.uniform(0.05, 0.065), squadrato=not cort and rr.random() < 0.6, corteccia=cort)
        # pareti
        pw = min(W - 0.3, rr.uniform(0.55, 0.65)); px = -pw / 2; ph = min(Hg - 0.12, 1.65)
        Tg = math.tan(math.radians(PEND))
        if due: tim = lambda lato: (lambda s: zfront + (P_ / 2 - np.abs(np.asarray(s, float) - P_ / 2)) * Tg - 0.03)
        else: tim = lambda lato: (lambda s: zfront - np.asarray(s, float) / P_ * (zfront - zback) - 0.03) if lato > 0 else (lambda s: zback + np.asarray(s, float) / P_ * (zfront - zback) - 0.03)
        muri = [((x0, y0), (x1, y0), [0, -1, 0], lambda s: zfront - 0.03 + 0.0 * np.asarray(s, float), [(px - x0, px - x0 + pw, zf, zf + ph)]),
                ((x1, y0), (x1, y1), [1, 0, 0], tim(1), []), ((x1, y1), (x0, y1), [0, 1, 0], lambda s: zback - 0.03 + 0.0 * np.asarray(s, float), []), ((x0, y1), (x0, y0), [-1, 0, 0], tim(-1), [])]
        for A, B, nrm, zt, bb in muri:
            A_, B_ = np.asarray(A, float), np.asarray(B, float); d = (B_ - A_) / np.linalg.norm(B_ - A_); Lw = float(np.linalg.norm(B_ - A_))
            if tipo == "casotto_di_graticcio":
                C.graticcio(A_ + d * 0.04, B_ - d * 0.04, zf + 0.02, zt, nrm, fitto=True, buchi=[(b[0] - 0.04, b[1] - 0.04, b[2], b[3]) for b in bb])
            else:
                # assi ritte una per una: il piede può essere marcito (bordo sfrangiato, legno nero e muschio), una o due più corte
                s = 0.0; ex = np.r_[d, 0]; en = np.array(nrm, float)
                while s < Lw - 0.02:
                    w = min(rr.uniform(0.15, 0.26), Lw - s); sc_ = s + w / 2
                    if any(b[0] < sc_ < b[1] for b in bb):
                        z_b = bb[0][3]; o = np.r_[A_ + d * s + en[:2] * 0.03, z_b]; top = float(zt(sc_))
                        if top - z_b > 0.05: C.asse_rosicchiata(o, ex, [0, 0, 1], en, w - 0.006, top - z_b, 0.022, morsi=False, mat="asse2")
                        s += w; continue
                    top = float(zt(sc_)); o = np.r_[A_ + d * s + en[:2] * 0.03, zf + (0.0 if not fosso else -0.02)]
                    if marce:
                        hm = rr.uniform(0.12, 0.25)
                        C.asse_rosicchiata(o, ex, [0, 0, 1], en, w - rr.uniform(0.004, 0.012), hm, 0.022, morsi=False, mat="asse_marcia", mat_morso="asse_marcia", marcio=True)
                        C.asse_rosicchiata(o + [0, 0, hm], ex, [0, 0, 1], en, w - rr.uniform(0.004, 0.012), top - zf - hm, 0.022, morsi=False, mat="asse" if rr.random() < 0.6 else "asse2")
                    else:
                        C.asse_rosicchiata(o, ex, [0, 0, 1], en, w - rr.uniform(0.004, 0.012), top - zf, 0.022, morsi=False, mat="asse" if rr.random() < 0.6 else "asse2")
                    s += w
                for zz in (zf + 0.2, zf + ph - 0.1):
                    G.asse(L, "asse2", np.r_[A_ - en[:2] * 0.0, zz], np.r_[B_, zz], 0.08, 0.035, en, C.n())
        G.asse(L, "palo", [px - 0.08, y0 - 0.04, zf + ph + 0.04], [px + pw + 0.08, y0 - 0.04, zf + ph + 0.04], 0.08, 0.07, [0, -1, 0], C.n(), smusso=0.01)
        # sedile
        sedile(C, x0 + 0.06, x1 - 0.06, y0 + P_ * 0.4, P_ * 0.55, zf + hs, buchi)
        # porta
        if porta == "porta_di_tavole":
            ap = rr.uniform(0.0, 1.2); hinge = np.array([px, y0 - 0.06, zf + 0.04]); dd = np.array([math.cos(ap), -math.sin(ap), 0.0]); nr = np.cross(dd, [0, 0, 1])
            if "cuoio" in L.mat: pass
            n_ = 3; wa = pw / n_
            for k in range(n_): C.asse_rosicchiata(hinge + dd * (k * wa), dd, [0, 0, 1], nr, wa - 0.005, ph - 0.06, 0.024, morsi=False, mat="asse" if k % 2 else "asse2", mat_morso="asse_marcia" if marce else "asse2", marcio=marce)
            for zz in (0.18, ph - 0.25):
                G.asse(L, "asse2", hinge + dd * 0.03 + [0, 0, zz] - nr * 0.035, hinge + dd * (pw - 0.03) + [0, 0, zz] - nr * 0.035, 0.08, 0.022, -nr, C.n())
                G.asse(L, "cuoio", hinge + [0, 0, zz] - dd * 0.05 + nr * 0.004, hinge + dd * 0.08 + [0, 0, zz] + nr * 0.004, 0.05, 0.006, nr, C.n())
            G.asse(L, "asse2", hinge + dd * 0.06 + [0, 0, 0.25] - nr * 0.035, hinge + dd * (pw - 0.06) + [0, 0, ph - 0.3] - nr * 0.035, 0.07, 0.022, -nr, C.n())
            c = hinge + dd * (pw - 0.08) + [0, 0, ph * 0.5] + nr * 0.02                 # maniglia: cappio di corda
            aa = np.linspace(0, 2 * math.pi, 12); G.estrudi(L, "corda", np.array([c + nr * 0.02 * math.cos(t) * 2 + [0, 0, 0.05 * math.sin(t)] for t in aa]), G.tondo(0.006, 5), tappi=False)
        elif porta == "tenda_di_sacco":
            if "tela" not in L.mat:
                from annesso_granaio import t_tela
                L.materiale("tela", G.sporca(t_tela(C.n(), (0.52, 0.46, 0.36)), C.n(), [0.3, 0.25, 0.18], 0.35, verso="giu"))
            G.verga(L, "palo", np.array([[px - 0.12, y0 - 0.07, zf + ph + 0.02], [px + pw + 0.12, y0 - 0.07, zf + ph + 0.02]]), 0.015, C.n(), rastrema=0.0, k=7)
            du = 0.03; S, Zt = np.meshgrid(np.arange(0, pw + 0.12, du), np.arange(0, ph - 0.05, du), indexing="ij")
            sp_ = rr.uniform(0.0, 0.35)                                               # tenda scostata da un lato
            pie = 0.035 * np.sin(S / 0.09 * math.pi) * (0.6 + 0.4 * Zt / ph)
            Xc = px - 0.06 + S * (1 - sp_ * (1 - Zt / ph) ** 0.5); Yc = y0 - 0.075 - pie - 0.03 * (1 - Zt / ph) * sp_
            Zc = zf + ph - Zt + 0.01 * rumore(*S.shape, 4, 4, C.n())
            G.foglio(L, "tela", S.shape[0], S.shape[1], np.stack([Xc, Yc, Zc], -1), np.stack([S, Zt], -1))
            G.foglio(L, "tela", S.shape[0], S.shape[1], np.stack([Xc, Yc + 0.003, Zc], -1)[:, ::-1], np.stack([S, Zt], -1)[:, ::-1])
        elif porta == "graticcio_appoggiato":
            C.graticcio([px - 0.1, y0 - 0.22], [px + pw + 0.12, y0 - 0.15], zf, zf + ph - 0.1, [0, -1, 0], fitto=True, passo=0.14, r_pal=0.014)
        # tetto
        sporto = (rr.uniform(0.25, 0.4) if manto == "paglia" else rr.uniform(0.15, 0.25), rr.uniform(0.12, 0.2))
        # C.tetto fa scendere la falda verso y<0: qui la falda scende verso il retro, quindi si costruisce specchiata (y → -y) e si rigira
        if due:
            zc = C.tetto(x0, x1, y0, y1, zfront + 0.05, PEND, manto, forma="due_falde", sporto=sporto, muschio="muschio_sul_tetto" in segni, rattoppo="rattoppo" in segni)
        n0 = {k: len(v) for k, v in L.dati.items()}
        if not due: zc = C.tetto(x0, x1, -y1, -y0, zback + 0.05, PEND, manto, forma="una_falda", sporto=sporto, muschio="muschio_sul_tetto" in segni, rattoppo="rattoppo" in segni and manto == "paglia")
        for k, v in L.dati.items():
            for i in range(n0.get(k, 0), len(v)):
                Vv, F, UV = v[i]; Vv = Vv.copy(); Vv[:, 1] *= -1
                F = F[:, ::-1] if isinstance(F, np.ndarray) else [list(f)[::-1] for f in F]
                v[i] = (Vv, F, UV)
        if "rattoppo" in segni and manto != "paglia":
            if "asse_nuova" not in L.mat: L.materiale("asse_nuova", G.t_legno(C.n(), C.LG, 0.05))
            G.asse(L, "asse_nuova", [x1 + 0.035, y0 + 0.15, zf + 0.5], [x1 + 0.035, y1 - 0.15, zf + 0.55], 0.15, 0.022, [1, 0, 0], C.n())
        Htot = zc + 0.3
        # dentro
        if dentro == "muschio_in_un_cesto":
            c = np.array([x1 - 0.18, y0 + P_ * 0.25, zf + 0.03])
            for zz in np.arange(0.005, 0.2, 0.016):
                aa = np.linspace(0, 2 * math.pi, 30); rz = 0.11 + zz * 0.25
                G.estrudi(L, C.verga_mat(), np.c_[c[0] + rz * np.cos(aa), c[1] + rz * np.sin(aa), c[2] + zz + 0.003 * np.sin(aa * 7)], G.tondo(0.006, 5), tappi=False)
            if "muschio" not in L.mat: L.materiale("muschio", G.t_erba(C.n()))
            G.sasso(L, "muschio", c + [0, 0, 0.2], [0.28, 0.28, 0.1], C.n(), sud=2)
        elif dentro == "fascio_di_fieno_appeso":
            p = np.array([x0 + 0.04, y0 + P_ * 0.3, zf + 1.2]); G.verga(L, "palo", np.array([p, p + [0.1, 0, 0]]), 0.01, C.n(), rastrema=0, k=6)
            for _ in range(60):
                q = p + [0.08, rr.normal(0, 0.03), 0]; G.estrudi(L, "paglia_filo", np.array([q, q + [rr.normal(0.03, 0.03), rr.normal(0, 0.05), -rr.uniform(0.25, 0.4)]]), G.tondo(0.002, 4), tappi=False)
        elif dentro == "secchio_d_acqua":
            C.secchio([x1 - 0.2, y0 + 0.2, zf + 0.03])
    # accesso
    if accesso == "assi_sul_fango" and not fosso:
        for k in range(rr.integers(2, 4)):
            c = np.array([rr.normal(0, 0.05), y0 - 0.35 - k * 0.55, 0.015]); a_ = rr.normal(0, 0.15)
            G.asse(L, "asse2", c + [-0.25 * math.cos(a_), -0.25 * math.sin(a_), 0], c + [0.25 * math.cos(a_), 0.25 * math.sin(a_), 0], 0.22, 0.03, [0, 0, 1], C.n(), storta=0.004)
    elif accesso == "pietre_piatte" and not fosso:
        for k in range(rr.integers(3, 5)):
            G.sasso(L, "pietra", [rr.normal(0, 0.08), y0 - 0.35 - k * 0.42, 0.015], [rr.uniform(0.28, 0.38), rr.uniform(0.25, 0.32), 0.07], C.n(), piatto=1, sud=2, squadra=0.3)
    elif fosso: sc["accesso"] = "passerella"
    righe = [f"{tipo.replace('_', ' ')} · {manto.replace('_', ' ')} · porta {porta.replace('_', ' ')}",
             f"sedile a {buchi} buchi · fossa {riv.replace('_', ' ')} · {dentro.replace('_', ' ')}",
             ", ".join(x.replace("_", " ") for x in [s for s in segni if s != "niente"] + [accesso, stato, legno])]
    return sc, m, righe, [GX1 - GX0, GY1 - GY0, max(Htot, 2.0)]
