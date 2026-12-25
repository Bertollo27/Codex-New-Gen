# Granaio rialzato (annesso del cortile): costruttore per annesso.py (ANNESSO=granaio). Thread «Creare annessi e cortili del villaggio», 25/12.
# Tipi dalla scheda ricerca-reale/schede-variabili/granaio.json: su quattro pali (Butser), su funghi di pietra (staddle stones,
# Weald & Downland), su pilastri con piattelli (hórreo), grande su nove funghi. Cassa rialzata, scala che non tocca la cassa, tetto
# a due falde o a padiglione di paglia. Facciata (porta) verso y<0, suolo a z=0.
import math
import numpy as np
import annesso_geo as G
from annesso_geo import lin, smooth, rumore


def t_grano(seme):
    """Chicchi di grano ammucchiati: ellissi dorate fitte con ombre fra l'una e l'altra."""
    nu = nv = 512; d1, d2, k = G.celle(nu, nv, 9000, seme, stira=(1.0, 1.7))
    r = np.random.default_rng(seme); tinta = r.uniform(0.8, 1.15, 9000)[k]
    c = lin([0.72, 0.55, 0.28]) * tinta[..., None] * (0.55 + 0.45 * smooth(0.0, 2.2, d2 - d1))[..., None]
    return dict(col=c, alt=0.0015 * smooth(0.0, 2.5, d2 - d1), tile=(0.12, 0.12), ruvido=0.7, forza=1.5)

def t_tela(seme, col=(0.62, 0.55, 0.42)):
    """Tela di canapa grezza dei sacchi: trama e ordito larghi (~6 fili/cm), macchie di polvere e terra."""
    nu = nv = 256; U, V = np.meshgrid(np.arange(nu), np.arange(nv), indexing="ij")
    w = 0.5 + 0.25 * np.sin(U * 2 * math.pi / 4.0) * np.sign(np.sin(V * 2 * math.pi / 8.0)) + 0.25 * np.sin(V * 2 * math.pi / 4.0) * np.sign(np.sin(U * 2 * math.pi / 8.0))
    g = rumore(nu, nv, 20, 20, seme); c = lin(col) * (0.8 + 0.3 * w)[..., None] * (1 + 0.1 * g)[..., None]
    sp = smooth(0.8, 2.0, rumore(nu, nv, 40, 40, seme + 1)); c = c * (1 - 0.3 * sp[..., None])
    return dict(col=c, alt=0.0006 * w, tile=(0.06, 0.06), ruvido=0.95, forza=1.0)


def tetto_padiglione_paglia(C, x0, x1, y0, y1, zg, pend, sporto, muschio=False, rattoppo=False):
    """Tetto di paglia a quattro falde: la superficie della falda è z = gronda + T·(distanza dalla gronda più vicina), con colmo
    corto e displuvi arrotondati come nei tetti di paglia veri (la paglia gira sugli spigoli). Sotto: puntoni e displuvi tondi."""
    L, rr = C.L, C.rr; T = math.tan(math.radians(pend)); sp = sporto
    X0, X1, Y0, Y1 = x0 - sp, x1 + sp, y0 - sp, y1 + sp; zg0 = zg - sp * T
    th = rr.uniform(0.22, 0.3)
    nome = "paglia"
    if nome not in L.mat:
        L.materiale(nome, G.t_paglia(C.n(), C.st))
        if muschio: L.mat[nome] = G.sporca(L.mat[nome], C.n(), [0.24, 0.3, 0.13], 0.55, macchia=40)
        L.materiale(nome + "_testa", G.t_paglia_teste(C.n(), C.st))
    du = 0.04; X, Y = np.meshgrid(np.arange(X0, X1 + 1e-6, du), np.arange(Y0, Y1 + 1e-6, du), indexing="ij")
    dists = np.stack([X - X0, X1 - X, Y - Y0, Y1 - Y])
    k = 0.12                                                                 # minimo morbido: displuvi arrotondati
    dmin = -k * np.log(np.exp(-dists / k).sum(0))
    dmin = np.maximum(dmin, 0.0)
    nu, nv = X.shape
    orlo = 1 + 0.1 * C.st * rumore(nu, nv, 4, 4, C.n()) * smooth(0.4, 0.0, dmin)
    sac = -0.035 * C.st * np.sin(np.pi * np.clip((X - X0) / (X1 - X0), 0, 1)) * np.sin(np.pi * np.clip((Y - Y0) / (Y1 - Y0), 0, 1))
    Zb = zg0 + T * dmin
    Zt = Zb + th * (0.55 + 0.45 * smooth(0.0, 0.25, dmin)) * orlo + 0.012 * rumore(nu, nv, 10, 10, C.n()) + sac
    # UV: lungo la pendenza (v) = distanza dalla gronda, giro (u) = posizione lungo la gronda più vicina
    lato = np.argmin(dists, 0); U = np.where(lato < 2, Y, X)
    G.foglio(L, nome, nu, nv, np.stack([X, Y, Zt], -1), np.stack([U, dmin / math.cos(math.radians(pend))], -1))
    G.foglio(L, nome, nu, nv, np.stack([X, Y, Zb], -1)[:, ::-1], np.stack([U, dmin], -1)[:, ::-1])
    # bordo di gronda: striscia con le teste dei mazzi, tutto attorno
    def bordo(Pt, Pb, s):
        Q = np.stack([Pb, Pt], 1); G.foglio(L, nome + "_testa", len(Pt), 2, Q, np.stack([np.c_[s, s], np.c_[np.zeros(len(s)), np.full(len(s), th)]], -1))
    for P_t, P_b, s in ((np.stack([X[:, 0], Y[:, 0], Zt[:, 0]], -1), np.stack([X[:, 0], Y[:, 0], Zb[:, 0]], -1), X[:, 0]),
                        (np.stack([X[::-1, -1], Y[::-1, -1], Zt[::-1, -1]], -1), np.stack([X[::-1, -1], Y[::-1, -1], Zb[::-1, -1]], -1), X[::-1, -1]),
                        (np.stack([X[-1], Y[-1], Zt[-1]], -1), np.stack([X[-1], Y[-1], Zb[-1]], -1), Y[-1]),
                        (np.stack([X[0, ::-1], Y[0, ::-1], Zt[0, ::-1]], -1), np.stack([X[0, ::-1], Y[0, ::-1], Zb[0, ::-1]], -1), Y[0, ::-1])):
        bordo(P_t, P_b, s)
    # orditura sotto: displuvi e colmo tondi, puntoni ogni ~0,5 m
    hw = min(X1 - X0, Y1 - Y0) / 2; zc = zg0 + T * hw
    if X1 - X0 >= Y1 - Y0: ra, rb = np.array([X0 + hw, (Y0 + Y1) / 2, zc]), np.array([X1 - hw, (Y0 + Y1) / 2, zc])
    else: ra, rb = np.array([(X0 + X1) / 2, Y0 + hw, zc]), np.array([(X0 + X1) / 2, Y1 - hw, zc])
    sotto = np.array([0, 0, -0.05])
    G.verga(L, "palo_corteccia", np.linspace(ra, rb, 6) + sotto, 0.045, C.n(), rastrema=0.1, k=9)
    for (cx, cy), top in (((X0 + sp, Y0 + sp), ra), ((X0 + sp, Y1 - sp), ra), ((X1 - sp, Y0 + sp), rb), ((X1 - sp, Y1 - sp), rb)):
        a = np.array([cx, cy, zg]); G.verga(L, "palo_corteccia", np.linspace(a, top, 8) + sotto, 0.04, C.n(), rastrema=0.15, k=8)
    for xp in np.arange(x0 + 0.3, x1 - 0.2, 0.5):
        for yy, sgn in ((y0, 1), (y1, -1)):
            run = min(abs(xp - X0), abs(X1 - xp), hw) - sp
            a = np.array([xp, yy, zg]); b = np.array([xp, yy + sgn * run, zg + run * T]); G.verga(L, "palo_corteccia", np.linspace(a, b, 6) + sotto, 0.028, C.n(), rastrema=0.2, k=7)
    if rattoppo:
        nomeR = "paglia_nuova"
        if nomeR not in L.mat: L.materiale(nomeR, G.t_paglia(C.n(), 0.35))
        cx_, cy_ = rr.uniform(X0 + 0.4, X1 - 0.4), Y0 + rr.uniform(0.3, 0.6); ru, rs_ = rr.uniform(0.2, 0.32), rr.uniform(0.25, 0.4)
        q = rumore(nu, nv, 5, 5, C.n()); dd = ((X - cx_) / ru) ** 2 + ((Y - cy_) / rs_) ** 2 + 0.35 * q
        m = dd < 1.1; Zr = Zt + 0.025 * smooth(1.1, 0.5, dd) + 0.004
        idx = np.arange(X.size).reshape(X.shape); F = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1)
        mc = m[:-1, :-1] & m[1:, :-1] & m[1:, 1:] & m[:-1, 1:]
        if mc.any(): L.aggiungi(nomeR, np.stack([X, Y, Zr], -1).reshape(-1, 3), F[mc].reshape(-1, 4), np.stack([U, dmin], -1).reshape(-1, 2))
    return float(Zt.max())


def fungo(C, c, alto, tipo):
    """Fungo di pietra (staddle stone): fusto rastremato a sezione tonda o quadrata e cappello a calotta che sporge; oppure pilastro
    squadrato con la lastra tonda sopra (hórreo)."""
    L, rr = C.L, C.rr; c = np.asarray(c, float); nomi = C.pietre()
    nm = nomi[int(rr.integers(3))]
    if tipo == "pilastro":
        hp = alto - 0.08; lp = rr.uniform(0.26, 0.34)
        G.asse(L, nm, c, c + [0, 0, hp], lp, lp, [1, 0, 0], C.n(), smusso=0.03, storta=0.01)
        rD = rr.uniform(0.3, 0.38); G.tornio(L, nomi[int(rr.integers(3))], [(0.0, hp), (rD, hp), (rD + 0.005, hp + 0.04), (rD - 0.01, hp + 0.08), (0.0, hp + 0.08)], c, k=28, seme=C.n(), irr=0.03)
        return c + [0, 0, hp + 0.08]
    hc = rr.uniform(0.12, 0.17); hf = alto - hc; r0, r1 = rr.uniform(0.16, 0.2), rr.uniform(0.09, 0.12)
    if rr.random() < 0.5:
        G.tornio(L, nm, [(0.0, -0.05), (r0, -0.05), (r0 * 0.98, 0.0), (r1, hf), (0.0, hf)], c, k=18, seme=C.n(), irr=0.06)
    else:
        G.asse(L, nm, c + [0, 0, -0.05], c + [0, 0, hf], r0 * 1.6, r0 * 1.6, [1, 0, 0], C.n(), smusso=0.03, storta=0.012)
        G.asse(L, nm, c + [0, 0, hf * 0.55], c + [0, 0, hf], r1 * 1.8, r1 * 1.8, [1, 0, 0], C.n(), smusso=0.025, storta=0.01)
    rc = rr.uniform(0.27, 0.36)
    G.tornio(L, nomi[int(rr.integers(3))], [(0.0, hf - 0.01), (rc * 0.7, hf - 0.005), (rc, hf + hc * 0.35), (rc * 0.92, hf + hc * 0.8), (rc * 0.6, hf + hc), (0.0, hf + hc)], c, k=28, seme=C.n(), irr=0.04)
    return c + [0, 0, alto]


def sacco(C, c, h, ang=0.0, steso=False):
    """Sacco di tela pieno, legato in cima con lo spago; panciuto in basso, pieghe verso la legatura."""
    L, rr = C.L, C.rr
    if "tela" not in L.mat: L.materiale("tela", t_tela(C.n(), (rr.uniform(0.55, 0.66), 0.53, 0.42)))
    r0 = h * rr.uniform(0.26, 0.32)
    prof = [(0.0, 0.0), (r0 * 0.85, 0.0), (r0, h * 0.12), (r0 * 1.02, h * 0.45), (r0 * 0.85, h * 0.78), (r0 * 0.35, h * 0.92), (r0 * 0.18, h * 0.95), (r0 * 0.3, h * 1.06), (0.0, h * 1.04)]
    G.tornio(L, "tela", prof, c, k=20, seme=C.n(), irr=0.08)
    aa = np.linspace(0, 2 * math.pi, 12); G.estrudi(L, "corda", np.c_[c[0] + r0 * 0.2 * np.cos(aa), c[1] + r0 * 0.2 * np.sin(aa), np.full(12, c[2] + h * 0.94)], G.tondo(0.004, 5), tappi=False)


def covone(C, c, h, inclina=(0.0, 0.0)):
    """Covone di spighe legato: fascio di steli stretto da un legaccio di paglia, spighe in cima aperte a ventaglio."""
    L, rr = C.L, C.rr; c = np.asarray(c, float); ax = np.array([inclina[0], inclina[1], 1.0]); ax /= np.linalg.norm(ax)
    if "spighe" not in L.mat: L.materiale("spighe", G.t_tinta([0.78, 0.62, 0.32], 0.9))
    r = h * 0.14; n = 80
    for _ in range(n):
        a, rr_ = rr.uniform(0, 2 * math.pi), r * math.sqrt(rr.random())
        b0 = c + np.array([math.cos(a) * rr_ * 1.2, math.sin(a) * rr_ * 1.2, 0.0]); mid = c + ax * h * 0.45 + np.array([math.cos(a) * rr_ * 0.45, math.sin(a) * rr_ * 0.45, 0])
        top = c + ax * h + np.array([math.cos(a) * rr_ * 1.6, math.sin(a) * rr_ * 1.6, 0]) + rr.normal(0, 0.02, 3)
        G.estrudi(L, "paglia_filo", np.array([b0, mid, top]), G.tondo(0.0022, 4), tappi=False)
        d_ = top - mid; d_ /= np.linalg.norm(d_)
        G.estrudi(L, "spighe", np.array([top, top + d_ * 0.07]), G.tondo(0.005, 5), scala=np.array([[1, 1], [0.5, 0.5]]), tappi=True)
    aa = np.linspace(0, 2 * math.pi, 16); cc = c + ax * h * 0.45
    G.estrudi(L, "paglia_filo", np.c_[cc[0] + r * 0.5 * np.cos(aa), cc[1] + r * 0.5 * np.sin(aa), np.full(16, cc[2])], G.tondo(0.008, 5), tappi=False)


def granaio(C, R, SC, estrai, estrai_molti, misura, avvisi):
    L, rr = C.L, C.rr
    tipo = estrai("tipo", "forma_base", "tipo")
    manto = estrai("tetto", "struttura", "tetto")
    ftetto = estrai("forma_del_tetto", "forma_base", "forma_del_tetto", ammessi=(["due_falde", "a_padiglione"] if manto == "paglia" else ["due_falde"]))
    pareti = estrai("pareti", "struttura", "pareti")
    porta = estrai("porta", "struttura", "porta")
    scala = estrai("scala", "struttura", "scala", ammessi=(None if tipo == "su_quattro_pali" else ["scaletta_a_pioli_appoggiata", "gradini_di_pietra_staccati", "nessuna_tolta"]))
    pav = estrai("pavimento", "struttura", "pavimento")
    contenuto = estrai("contenuto", "sopra_addosso", "contenuto_visibile")
    seg_ok = ["muschio_sul_tetto", "rattoppo", "assi_sconnesse", "chicchi_caduti", "niente"]
    if tipo != "su_quattro_pali": seg_ok.insert(0, "licheni_sui_funghi")
    if pareti not in ("assi_verticali", "listelli_radi_per_aerare"): seg_ok.remove("assi_sconnesse")
    if manto not in ("paglia", "scandole", "lastre_di_pietra"): seg_ok.remove("muschio_sul_tetto")
    segni = estrai_molti("segni", "sopra_addosso", "segni", ammessi=seg_ok)
    suolo = estrai("suolo", "attorno", "suolo"); vicino = estrai("vicino", "attorno", "vicino")
    legno, finitura, stato = C.legno_scelto, C.finitura, C.stato
    sc = dict(tipo=tipo, forma_del_tetto=ftetto, pareti=pareti, tetto=manto, porta=porta, scala=scala, pavimento=pav, contenuto=contenuto,
              segni=segni, suolo=suolo, vicino=vicino, legno=legno, finitura=finitura, stato=stato)
    W = misura("larghezza"); P_ = min(misura("profondita"), W * 1.05); Zs = misura("sollevamento"); Hc = misura("altezza_cassa")
    if tipo == "grande_su_nove_funghi": W, P_ = max(W, 3.2), max(P_, 2.6)
    if tipo == "su_pilastri_con_piattelli": P_ = min(P_, W * 0.6); Zs = max(Zs, 0.85)   # hórreo: cassa stretta e lunga, alta da terra
    PEND = misura("pendenza_paglia") if manto == "paglia" else rr.uniform(26, 38) if manto in ("scandole", "assi") else rr.uniform(24, 30)
    m = dict(larghezza=round(W, 2), profondita=round(P_, 2), sollevamento=round(Zs, 2), altezza_cassa=round(Hc, 2), pendenza=round(PEND, 1))
    x0, x1, y0, y1 = -W / 2, W / 2, -P_ / 2, P_ / 2
    lich = "licheni_sui_funghi" in segni
    if lich:
        for nm in C.pietre():
            L.mat[nm] = G.sporca(G.sporca(L.mat[nm], C.n(), [0.62, 0.6, 0.32], 0.5, macchia=8), C.n(), [0.3, 0.36, 0.2], 0.35, macchia=14)

    # ---- suolo
    GX0, GX1, GY0, GY1 = x0 - 1.0, x1 + 1.0, y0 - 1.6, y1 + 0.8
    C.suolo(GX0, GX1, GY0, GY1, {"erba": "erba_rada", "terra_battuta": "terra_battuta", "paglia_sparsa": "paglia_sparsa"}[suolo], sterco=0.05)
    if suolo == "erba":
        for _ in range(90): C.ciuffo([rr.uniform(GX0, GX1), rr.uniform(GY0, GY1), 0], [0, 0, 1], rr.integers(4, 9), alto=rr.uniform(0.06, 0.22))
    if suolo == "paglia_sparsa": C.fili_paglia([0, y0 - 0.6], 1.1, 200)

    # ---- appoggi: righe di funghi, pali o pilastri sotto le travi lunghe (dormienti)
    nx = 3 if (W > 2.8 or tipo == "grande_su_nove_funghi") else 2; ny = 3 if tipo == "grande_su_nove_funghi" else 2
    xs = np.linspace(x0 + 0.15, x1 - 0.15, nx); ys = np.linspace(y0 + 0.15, y1 - 0.15, ny)
    cort = finitura == "con_corteccia"
    for xa in xs:
        for ya in ys:
            if tipo == "su_quattro_pali":
                r_ = rr.uniform(0.08, 0.11)
                C.palo([xa, ya, 0.0], Zs + 0.02, r_, squadrato=not cort and rr.random() < 0.6, corteccia=cort)
                G.sasso(L, "pietra", [xa + 0.05, ya - 0.06, 0.02], [0.2, 0.16, 0.08], C.n(), piatto=1)
            else:
                fungo(C, [xa, ya, 0.0], Zs, "pilastro" if tipo == "su_pilastri_con_piattelli" else "fungo")
    if tipo == "su_quattro_pali":                                                  # saette fra pali e dormienti
        for xa in (xs[0], xs[-1]):
            for ya in ys:
                sgn = 1 if xa < 0 else -1
                G.asse(L, "palo", [xa, ya, Zs - 0.45], [xa + sgn * 0.4, ya, Zs - 0.02], 0.07, 0.06, [0, 1, 0], C.n(), smusso=0.01)
    # dormienti lungo x su ogni fila, travetti lungo y, pavimento
    zt = Zs + 0.02
    for ya in ys:
        G.asse(L, "palo", [x0 - 0.12, ya, zt + 0.07], [x1 + 0.12, ya, zt + 0.07], 0.16, 0.14, [0, 0, 1], C.n(), smusso=0.018, storta=0.006)
    for xa in np.linspace(x0 + 0.05, x1 - 0.05, max(3, int(W / 0.55) + 1)):
        G.asse(L, "palo", [xa, y0 - 0.06, zt + 0.19], [xa, y1 + 0.06, zt + 0.19], 0.1, 0.1, [0, 0, 1], C.n(), smusso=0.012)
    zf = zt + 0.25
    if pav == "assi_su_travi":
        for k, xa in enumerate(np.arange(x0 - 0.04, x1 + 0.04, 0.2)):
            G.asse(L, "asse" if k % 2 else "asse2", [xa + 0.1, y0 - 0.04, zf - 0.012], [xa + 0.1, y1 + 0.04, zf - 0.012], 0.19, 0.03, [0, 0, 1], C.n(), storta=0.002)
    else:
        for k, ya in enumerate(np.arange(y0, y1 + 0.01, 0.12)):
            G.verga(L, "palo_corteccia", np.linspace([x0 - 0.04, ya, zf - 0.03], [x1 + 0.04, ya, zf - 0.03], 6), 0.035, C.n(), rastrema=0.15, k=7)
    # ---- cassa: pali d'angolo e pareti
    rp = 0.06; zfront = zf + Hc
    for xa, ya in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        G.asse(L, "palo", [xa, ya, zf - 0.02], [xa, ya, zfront + 0.02], 0.12, 0.12, [1, 0, 0], C.n(), smusso=0.014, storta=0.005)
    for a, b in (((x0, y0), (x1, y0)), ((x0, y1), (x1, y1)), ((x0, y0), (x0, y1)), ((x1, y0), (x1, y1))):
        G.asse(L, "palo", [a[0], a[1], zfront + 0.06], [b[0], b[1], zfront + 0.06], 0.12, 0.1, [0, 0, 1], C.n(), smusso=0.014, storta=0.005)
    pw = rr.uniform(0.6, 0.8) if porta != "sportello_alto" else rr.uniform(0.45, 0.6)
    ph = min(Hc - 0.15, rr.uniform(1.0, 1.35)) if porta != "sportello_alto" else rr.uniform(0.5, 0.7)
    pz = zf if porta != "sportello_alto" else zf + Hc - ph - 0.2
    px = x0 + (W - pw) * (0.5 if tipo == "su_pilastri_con_piattelli" else rr.uniform(0.3, 0.7))
    T = math.tan(math.radians(PEND))
    if ftetto == "due_falde":
        tim = lambda s: zfront + (P_ / 2 - np.abs(np.asarray(s, float) - P_ / 2)) * T
    else:
        tim = lambda s: zfront + 0.0 * np.asarray(s, float)
    piatto = lambda s: zfront + 0.0 * np.asarray(s, float)
    sconn = "assi_sconnesse" in segni
    if pareti == "graticcio_intonacato":
        L.materiale("argilla", G.t_argilla(C.n(), calce=(finitura == "imbiancato_a_calce"), stato=C.st))
    muri = [("davanti", (x0, y0), (x1, y0), [0, -1, 0], piatto, [(px - x0, px - x0 + pw, pz - zf, pz - zf + ph)]),
            ("destra", (x1, y0), (x1, y1), [1, 0, 0], tim, []), ("dietro", (x1, y1), (x0, y1), [0, 1, 0], piatto, []), ("sinistra", (x0, y1), (x0, y0), [-1, 0, 0], tim, [])]
    for nome, A, B, nrm, zt_, buchi in muri:
        A_, B_ = np.asarray(A, float), np.asarray(B, float); d = (B_ - A_) / np.linalg.norm(B_ - A_)
        A2, B2 = A_ + d * rp, B_ - d * rp
        bb = [(b[0] - rp, b[1] - rp, b[2] + zf, b[3] + zf) for b in buchi]
        top = (lambda s, f=zt_: f(s + rp) - 0.01)
        if pareti == "graticcio_intonacato":
            spg = C.graticcio(A2, B2, zf, top, nrm, fitto=True, buchi=bb, sporge=(0.02, 0.02))
            C.intonaco(A2, B2, zf, top, nrm, spg, buchi=bb, staccato=0.06 + 0.15 * C.st)
        elif pareti == "tronchi_a_incastro":
            C.tronchi(A_, B_, zf, float(np.max(zt_(np.array([0.0, np.linalg.norm(B_ - A_)])))) if nome in ("davanti", "dietro") else zfront, nrm, 0.085,
                      fase=0.5 if nome in ("destra", "sinistra") else 0.0, buchi=[(b[0], b[1], b[2], b[3]) for b in [(bb_[0] + rp, bb_[1] + rp, bb_[2], bb_[3]) for bb_ in bb]])
            if nome in ("destra", "sinistra") and ftetto == "due_falde":
                C.assito(A2, B2, zfront, top, nrm, verticale=True, spessa=0.025)
        else:
            rade = pareti == "listelli_radi_per_aerare"
            C.assito(A2, B2, zf, top, nrm, verticale=True, buchi=bb, larghe=(0.06, 0.1) if rade else (0.16, 0.3), fuga=(0.025, 0.05) if rade else (0.0, 0.01),
                     spessa=0.022 if rade else 0.026, sfondato=((rr.uniform(0.3, max(0.35, np.linalg.norm(B2 - A2) - 0.3)), zf + rr.uniform(0.3, 0.6), 0.25, 0.25) if sconn and nome == "destra" else None))
    # ---- porta
    yfa = y0 - 0.04
    for xx in (px - 0.04, px + pw + 0.04):
        G.asse(L, "palo", [xx, yfa, pz - 0.02], [xx, yfa, pz + ph + 0.04], 0.08, 0.07, [0, -1, 0], C.n(), smusso=0.01)
    G.asse(L, "palo", [px - 0.1, yfa, pz + ph + 0.05], [px + pw + 0.1, yfa, pz + ph + 0.05], 0.09, 0.08, [0, -1, 0], C.n(), smusso=0.01)
    aperta = contenuto != "chiuso"
    ap = rr.uniform(1.0, 1.9) if aperta else 0.0
    hinge = np.array([px, y0 - 0.08, pz + 0.01]); dd = np.array([math.cos(ap), -math.sin(ap), 0.0]); nr = np.array([dd[1], -dd[0], 0.0]) * -1
    if nr[1] > 0 and ap < 0.1: nr = -nr
    if np.cross(dd, [0, 0, 1])[1] > 0: nr = -np.cross(dd, [0, 0, 1])
    else: nr = np.cross(dd, [0, 0, 1])
    n_ = max(2, int(pw / 0.18)); wa = pw / n_
    for k in range(n_):
        C.asse_rosicchiata(hinge + dd * (k * wa), dd, [0, 0, 1], nr, wa - 0.004, ph - 0.02, 0.026, morsi=False, mat="asse" if k % 2 else "asse2")
    if "ferro" not in L.mat: L.materiale("ferro", G.t_tinta([0.2, 0.17, 0.15], 0.6))
    for zz in (0.15, ph - 0.15):
        G.asse(L, "asse2", hinge + dd * 0.03 + [0, 0, zz] - nr * 0.04, hinge + dd * (pw - 0.03) + [0, 0, zz] - nr * 0.04, 0.09, 0.024, -nr, C.n())
        G.asse(L, "ferro", hinge + [0, 0, zz] + nr * 0.004 - dd * 0.03, hinge + dd * 0.35 + [0, 0, zz] + nr * 0.004, 0.035, 0.005, nr, C.n())
    if porta == "porta_con_serratura_di_legno":                                     # scatola della serratura con la fessura della chiave
        c = hinge + dd * (pw - 0.12) + [0, 0, ph * 0.5] + nr * 0.03
        G.asse(L, "asse2", c - [0, 0, 0.13], c + [0, 0, 0.13], 0.12, 0.06, nr, C.n(), smusso=0.008)
        G.asse(L, "ferro", c + nr * 0.032 - [0, 0, 0.03], c + nr * 0.032 + [0, 0, 0.03], 0.012, 0.004, nr, C.n())
    else:                                                                           # chiavistello di legno che scorre in due staffe
        c = hinge + dd * (pw - 0.15) + [0, 0, ph * 0.55] + nr * 0.035
        G.asse(L, "palo", c - dd * 0.2, c + dd * (0.25 if not aperta else 0.12), 0.05, 0.035, nr, C.n(), smusso=0.008)
        for t in (-0.1, 0.05): G.asse(L, "asse2", c + dd * t + nr * 0.02 - [0, 0, 0.05], c + dd * t + nr * 0.02 + [0, 0, 0.05], 0.03, 0.02, dd, C.n())
    # ---- contenuto (si vede dalla porta aperta e dai listelli radi)
    cx0, cx1, cy0, cy1 = x0 + 0.15, x1 - 0.15, y0 + 0.15, y1 - 0.15
    if contenuto == "sacchi":
        for _ in range(int(W * P_ * 2.2)):
            sacco(C, [rr.uniform(cx0, cx1), rr.uniform(cy0, cy1), zf], rr.uniform(0.6, 0.8))
    elif contenuto == "mucchio_di_grano":
        if "grano" not in L.mat: L.materiale("grano", t_grano(C.n()))
        du = 0.04; X, Y = np.meshgrid(np.arange(cx0, cx1, du), np.arange(cy0, cy1, du), indexing="ij")
        d = np.hypot((X - (cx0 + cx1) / 2) / ((cx1 - cx0) / 2), (Y - (cy0 + cy1) / 2 + 0.1) / ((cy1 - cy0) / 2))
        Z = zf + 0.005 + min(Hc * 0.55, 0.7) * smooth(1.0, 0.0, d) ** 0.7 + 0.01 * rumore(*X.shape, 6, 6, C.n())
        G.foglio(L, "grano", X.shape[0], X.shape[1], np.stack([X, Y, Z], -1), np.stack([X, Y], -1))
        G.asse(L, "asse2", [px - 0.05, y0 + 0.06, zf + 0.2], [px + pw + 0.05, y0 + 0.06, zf + 0.2], 0.4, 0.025, [0, -1, 0], C.n())   # tavola che trattiene il grano sulla soglia
    elif contenuto == "covoni_di_spighe":
        for _ in range(int(W * P_ * 3)):
            covone(C, [rr.uniform(cx0, cx1), rr.uniform(cy0, cy1), zf], rr.uniform(0.7, 0.95), inclina=rr.normal(0, 0.15, 2))
    # ---- tetto
    sporto = (rr.uniform(0.3, 0.45) if manto == "paglia" else rr.uniform(0.2, 0.32), rr.uniform(0.18, 0.3))
    if ftetto == "a_padiglione":
        zc = tetto_padiglione_paglia(C, x0, x1, y0, y1, zfront + 0.08, PEND, sporto[0], muschio="muschio_sul_tetto" in segni, rattoppo="rattoppo" in segni)
    else:
        zc = C.tetto(x0 - 0.02, x1 + 0.02, y0, y1, zfront + 0.08, PEND, manto, forma="due_falde", sporto=sporto,
                     muschio="muschio_sul_tetto" in segni, rattoppo="rattoppo" in segni and manto == "paglia")
    if "rattoppo" in segni and manto != "paglia":
        if "asse_nuova" not in L.mat: L.materiale("asse_nuova", G.t_legno(C.n(), C.LG, 0.05))
        for k in range(2):
            G.asse(L, "asse_nuova", [x1 + 0.03, y0 + 0.2 + k * 0.05, zf + 0.25 + k * 0.32], [x1 + 0.03, min(y1 - 0.2, y0 + 1.1), zf + 0.3 + k * 0.32], 0.16, 0.022, [1, 0, 0], C.n())
    # ---- scala
    soglia = np.array([px + pw / 2, y0 - 0.1, pz])
    if scala == "scaletta_a_pioli_appoggiata":
        piede = soglia + [rr.uniform(-0.1, 0.1), -pz * 0.45 - 0.2, -pz]; cima = soglia + [0, 0.02, 0.35]
        dv = cima - piede; Lr = float(np.linalg.norm(dv)); lat = np.array([1.0, 0, 0]) * 0.2
        for s_ in (-1, 1): G.verga(L, "palo", np.linspace(piede + lat * s_, cima + lat * s_, 6), 0.03, C.n(), rastrema=0.1, k=8)
        for t in np.arange(0.12, 0.95, 0.27 / Lr):
            c = piede + dv * t; G.verga(L, "palo", np.array([c - lat * 1.15, c + lat * 1.15]), 0.016, C.n(), rastrema=0.0, k=7)
    elif scala == "gradini_di_pietra_staccati":
        n = max(2, int((pz - 0.15) / 0.22)); nomi = C.pietre()
        for k in range(n):                                                       # blocchi pieni a scalare, l'ultimo a un palmo dalla soglia
            hk = (pz - 0.18) * (k + 1) / n; dk = 0.3 * (n - k)
            yc = y0 - 0.28 - dk / 2 - 0.05; xc = soglia[0] + rr.normal(0, 0.02)
            G.asse(L, nomi[int(rr.integers(3))], [xc, yc - dk / 2, hk / 2], [xc, yc + dk / 2, hk / 2], pw + 0.1, hk, [0, 0, 1], C.n(), smusso=0.03, storta=0.012)
    elif scala == "tronco_con_tacche":
        piede = soglia + [0.0, -pz * 0.5 - 0.15, -pz]; cima = soglia + [0, 0.02, 0.05]
        G.verga(L, "palo_corteccia", np.linspace(piede, cima, 8), 0.09, C.n(), rastrema=0.15, k=10)
        dv = cima - piede; sv = np.cross(dv / np.linalg.norm(dv), [1, 0, 0]); sv = sv if sv[2] > 0 else -sv
        for t in np.arange(0.15, 0.95, 0.22):
            c = piede + dv * t + sv * 0.07; G.asse(L, "palo", c - [0.07, 0, 0], c + [0.07, 0, 0], 0.06, 0.04, sv, C.n())
    else:                                                                        # scaletta tolta, stesa nell'erba accanto
        a = np.array([x1 + 0.45, y0 - 0.2, 0.04]); b = a + [0.1, -1.8, 0.0]
        for s_ in (-1, 1): G.verga(L, "palo", np.linspace(a + [0.2 * s_, 0, 0], b + [0.2 * s_, 0, 0], 6), 0.03, C.n(), rastrema=0.1, k=8)
        for t in np.arange(0.1, 0.95, 0.15):
            c = a + (b - a) * t; G.verga(L, "palo", np.array([c - [0.23, 0, -0.01], c + [0.23, 0, 0.01]]), 0.016, C.n(), rastrema=0.0, k=7)
    # ---- segni e vicino
    if "chicchi_caduti" in segni:
        if "grano" not in L.mat: L.materiale("grano", t_grano(C.n()))
        du = 0.03; cxg, cyg = px + pw / 2, y0 - 0.45
        X, Y = np.meshgrid(np.arange(cxg - 0.5, cxg + 0.5, du), np.arange(cyg - 0.4, cyg + 0.4, du), indexing="ij")
        d = np.hypot((X - cxg) / 0.45, (Y - cyg) / 0.35) + 0.4 * rumore(*X.shape, 5, 5, C.n())
        Z = 0.004 + 0.012 * smooth(1.0, 0.4, d); msk = d < 1.0
        idx = np.arange(X.size).reshape(X.shape); F = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1)
        mc = msk[:-1, :-1] & msk[1:, :-1] & msk[1:, 1:] & msk[:-1, 1:]
        if mc.any(): L.aggiungi("grano", np.stack([X, Y, Z], -1).reshape(-1, 3), F[mc].reshape(-1, 4), np.stack([X, Y], -1).reshape(-1, 2))
    if vicino == "sacchi_a_terra":
        for k in range(rr.integers(2, 4)): sacco(C, [x0 - 0.45 - 0.35 * k, y0 - 0.5 + rr.normal(0, 0.1), 0.0], rr.uniform(0.6, 0.75))
    elif vicino == "pala_di_legno_e_staio":
        c = np.array([x1 + 0.55, y0 - 0.55, 0.0]); h = rr.uniform(0.25, 0.32); r0 = rr.uniform(0.17, 0.2)
        G.tornio(L, "asse", [(0.0, 0.01), (r0, 0.01), (r0, 0.0), (r0 * 1.02, h), (r0 * 0.95, h), (r0 * 0.93, 0.03), (0.0, 0.03)], c, k=26)
        for zz in (0.04, h - 0.04):
            aa = np.linspace(0, 2 * math.pi, 33); G.estrudi(L, "ferro", np.c_[c[0] + (r0 + 0.006) * np.cos(aa), c[1] + (r0 + 0.006) * np.sin(aa), np.full(33, zz)], G.rettangolo(0.006, 0.03, 0.001), su=[0, 0, 1], tappi=False)
        if "grano" not in L.mat: L.materiale("grano", t_grano(C.n()))
        G.tornio(L, "grano", [(0.0, h * 0.9 + 0.03), (r0 * 0.93, h * 0.85)], c, k=20)
        base = np.array([x1 + 0.12, y0 - 0.3, 0.0]); top = base + [0.05, 0.25, 1.45]                 # pala appoggiata al fungo
        G.verga(L, "palo", np.linspace(base + (top - base) * 0.3, top, 5), 0.018, C.n(), rastrema=0.05, k=8)
        G.asse(L, "asse", base, base + (top - base) * 0.32, 0.22, 0.015, np.array([0, -1, 0.15]), C.n(), smusso=0.01, insella=0.01)

    righe = [f"{tipo.replace('_', ' ')} · {manto.replace('_', ' ')} · {ftetto.replace('_', ' ')}",
             f"{pareti.replace('_', ' ')} · porta {porta.replace('_', ' ')} · scala {scala.replace('_', ' ')}",
             ", ".join(x.replace("_", " ") for x in [s for s in segni if s != "niente"] + [contenuto, stato, legno])]
    return sc, m, righe, [GX1 - GX0, GY1 - GY0, max(zc + 0.3, 2.0)]
