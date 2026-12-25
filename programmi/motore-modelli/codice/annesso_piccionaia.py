# Piccionaia (annesso del cortile): costruttore per annesso.py (ANNESSO=piccionaia). Thread «Creare annessi e cortili del villaggio», 25/12.
# Tipi dalla scheda ricerca-reale/schede-variabili/piccionaia.json: cassetta su palo, torretta di legno su quattro piedi, torre tonda in pietra
# (diritto del signore), cassette appese al muro della casa. Cassetta quadrata, esagonale o a casetta lunga, pareti di tavole coi fori ad arco,
# tondi o quadri col posatoio tagliati davvero (spessore e sguancio), assi di atterraggio, tetto a piramide o a cono (scandole, paglia, assi,
# lastre di pietra), pinnacolo o lanterna di volo in cima; collare di assi o fascia liscia contro i ratti; guano colato sotto i fori dal caso
# reale delle colombaie vecchie (righe bianche strette che partono dal bordo dei fori e dalle assi, gocce più larghe in fondo). Suolo a z=0.
import math
import numpy as np
import annesso_geo as G
from annesso_geo import lin, smooth, rumore
from annesso_capanno import scala_pioli, ferro, chiodo


# ---------------------------------------------------------------- materiali propri
def materiali(C, muschio):
    L, rr = C.L, C.rr
    if "guano" not in L.mat: L.materiale("guano", G.sporca(G.t_tinta([0.86, 0.85, 0.8], 0.85), C.n(), [0.45, 0.43, 0.38], 0.35, macchia=10))
    if "buio" not in L.mat: L.materiale("buio", G.t_tinta([0.03, 0.025, 0.02], 0.95))
    if "scandola_t" not in L.mat:
        L.materiale("scandola_t", G.t_legno(C.n(), C.LG, C.st * 1.3, tile=(0.15, 0.4), nu=128, nv=384))
        L.materiale("scandola_t2", G.t_legno(C.n(), {**C.LG, "colori": {k: list(np.array(v) * 0.82) for k, v in C.LG["colori"].items()}}, C.st * 1.4, tile=(0.15, 0.4), nu=128, nv=384))
        L.materiale("asse_tetto", G.t_legno(C.n(), C.LG, C.st * 1.2))
        if muschio:
            for nm in ("scandola_t", "scandola_t2", "asse_tetto"): L.mat[nm] = G.sporca(L.mat[nm], C.n(), [0.25, 0.31, 0.13], 0.5, macchia=16)


# ---------------------------------------------------------------- pannello di tavole coi fori tagliati
def contorno(forma, cx, cz, w, h, k=14):
    """Contorno chiuso di un foro (u, z): ad arco (rettangolo con mezzo tondo in cima), tondo, quadro."""
    if forma == "tondi":
        a = np.linspace(0, 2 * math.pi, 2 * k, endpoint=False); return np.c_[cx + w / 2 * np.cos(a), cz + h / 2 * np.sin(a)]
    if forma == "quadri_con_posatoio":
        return np.array([[cx - w / 2, cz - h / 2], [cx + w / 2, cz - h / 2], [cx + w / 2, cz + h / 2], [cx - w / 2, cz + h / 2]])
    r = w / 2; zb = cz - h / 2; zs = cz + h / 2 - r
    a = np.linspace(0, math.pi, k)
    return np.vstack([[[cx - r, zb], [cx + r, zb]], np.c_[cx + r * np.cos(a), zs + r * np.sin(a)]])


def dentro_foro(forma, cx, cz, w, h, U, Z):
    if forma == "tondi": return ((U - cx) / (w / 2)) ** 2 + ((Z - cz) / (h / 2)) ** 2 < 1
    if forma == "quadri_con_posatoio": return (np.abs(U - cx) < w / 2) & (np.abs(Z - cz) < h / 2)
    r = w / 2; zb = cz - h / 2; zs = cz + h / 2 - r
    return ((np.abs(U - cx) < r) & (Z > zb) & (Z < zs)) | (((U - cx) ** 2 + (Z - zs) ** 2 < r * r) & (Z >= zs))


def pannello(C, o, ex, en, W, H, fori, t=0.022, top=None, mats=("asse", "asse2")):
    """Parete di tavole ritte da o (spigolo basso a sinistra, sulla faccia di fuori) lunga W lungo ex, alta H (o top(u)),
    en verso fuori. fori = [(forma, cu, cz, w, h)]: tagliati nella maglia (passo 7 mm), con lo sguancio nello spessore."""
    L, rr = C.L, C.rr; o = np.asarray(o, float); ex = np.asarray(ex, float); en = np.asarray(en, float); ez = np.array([0, 0, 1.0])
    topf = top or (lambda u: np.full(np.shape(u), H, float))
    u0 = 0.0
    while u0 < W - 0.01:
        wb = min(rr.uniform(0.11, 0.19), W - u0)
        if W - (u0 + wb) < 0.05: wb = W - u0
        mat = mats[int(rr.integers(len(mats)))]
        Hb = float(np.max(topf(np.array([u0, u0 + wb]))))
        du = 0.007; U, Z = np.meshgrid(np.linspace(u0 + 0.002, u0 + wb - 0.002, max(2, int(wb / du) + 1)), np.arange(0, Hb + du / 2, du), indexing="ij")
        m = Z <= topf(U) + 1e-4
        for (fm, cu, cz, fw, fh) in fori: m &= ~dentro_foro(fm, cu, cz, fw, fh, U, Z)
        Zc = np.minimum(Z, topf(U))
        idx = np.arange(U.size).reshape(U.shape); F = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1)
        mc = m[:-1, :-1] & m[1:, :-1] & m[1:, 1:] & m[:-1, 1:]
        tw = rr.normal(0, 0.002)
        for lato, off in ((1, 0.0), (-1, -t)):
            P = o + U[..., None] * ex + Zc[..., None] * ez + (off + tw * (U[..., None] - u0)) * en
            Fm = F[mc].reshape(-1, 4)
            if lato < 0: Fm = Fm[:, ::-1]
            if len(Fm): L.aggiungi(mat, P.reshape(-1, 3), Fm, np.stack([U * 1.0, Z], -1).reshape(-1, 2) + rr.uniform(0, 1, 2))
        for uu in (u0 + 0.002, u0 + wb - 0.002):                                  # costa della tavola (si vede nelle fughe)
            ht = float(np.ravel(topf(np.array([uu])))[0])
            Q = np.array([[o + ex * uu, o + ex * uu + ez * ht], [o + ex * uu - en * t, o + ex * uu + ez * ht - en * t]])
            G.foglio(L, mat, 2, 2, Q if uu > u0 + 0.01 else Q[::-1], np.array([[[0, 0], [0, ht]], [[t, 0], [t, ht]]]))
        u0 += wb
    for (fm, cu, cz, fw, fh) in fori:                                                  # sguancio: anello di quad nello spessore
        cc = contorno(fm, cu, cz, fw, fh); n = len(cc)
        Pa = o + cc[:, 0:1] * ex + cc[:, 1:2] * ez; Pb = Pa - en * t
        V = np.vstack([Pa, Pb]); Fq = [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]
        uvl = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([cc, cc[:1]]), axis=0), axis=1))][:n]
        L.aggiungi("asse2", V, Fq, np.r_[np.c_[uvl, np.zeros(n)], np.c_[uvl, np.full(n, t)]])
        # dietro il foro: buio dell'interno (fondo scuro poco dentro, il piccione vede la nicchia)
        Q = np.array([[o + (cu - fw * 0.7) * ex + (cz - fh * 0.7) * ez - en * 0.12, o + (cu - fw * 0.7) * ex + (cz + fh * 0.7) * ez - en * 0.12],
                      [o + (cu + fw * 0.7) * ex + (cz - fh * 0.7) * ez - en * 0.12, o + (cu + fw * 0.7) * ex + (cz + fh * 0.7) * ez - en * 0.12]])
        G.foglio(L, "buio", 2, 2, Q, np.zeros((2, 2, 2)))


def colature(C, o, ex, en, u, z, lungo, largo=0.03):
    """Guano colato: riga bianca stretta che scende dal punto (u, z) della faccia, più larga e a goccia in fondo, bordo frastagliato."""
    L, rr = C.L, C.rr; o = np.asarray(o, float); ex = np.asarray(ex, float); en = np.asarray(en, float)
    du = 0.006; S, T = np.meshgrid(np.arange(-largo, largo + 1e-6, du), np.arange(0, lungo + 1e-6, du), indexing="ij")
    wv = largo * (0.35 + 0.65 * (T / lungo) ** 2) * (1 + 0.4 * np.sin(T * 40 + rr.uniform(0, 6)))
    dx = 0.01 * np.sin(T * rr.uniform(6, 14) + rr.uniform(0, 6))
    m = (np.abs(S - dx) < wv) & ~((T > lungo * 0.85) & ((S - dx) ** 2 / (largo ** 2) + ((T - lungo * 0.92) / (lungo * 0.08)) ** 2 > 1.3))
    m &= rumore(*S.shape, 6, 10, C.n()) < 1.6
    P = o + (u + S)[..., None] * ex + (z - T)[..., None] * np.array([0, 0, 1.0]) + en * 0.0025
    idx = np.arange(S.size).reshape(S.shape); F = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1)
    mc = m[:-1, :-1] & m[1:, :-1] & m[1:, 1:] & m[:-1, 1:]
    if mc.any(): L.aggiungi("guano", P.reshape(-1, 3), F[mc].reshape(-1, 4), np.stack([S, T], -1).reshape(-1, 2))


def macchie_terra(C, cx, cy, r, n):
    L, rr = C.L, C.rr
    for _ in range(n):
        a = rr.uniform(0, 2 * math.pi); d = r * math.sqrt(rr.random()); c = np.array([cx + d * math.cos(a), cy + d * math.sin(a), 0.016])
        s = rr.uniform(0.008, 0.03); aa = np.linspace(0, 2 * math.pi, 9, endpoint=False); rr_ = s * (1 + 0.35 * rr.normal(0, 1, 9))
        V = np.vstack([c, np.c_[c[0] + rr_ * np.cos(aa), c[1] + rr_ * np.sin(aa), np.full(9, c[2] - 0.002)]])
        L.aggiungi("guano", V, [[0, 1 + i, 1 + (i + 1) % 9] for i in range(9)], V[:, :2])


# ---------------------------------------------------------------- tetto a piramide / cono
def tetto_piramide(C, c, R, n, ze, h, manto, ruota=0.0, sporto=0.15, cima="niente", tondo=False):
    """Tetto a n falde (n grande = cono) sulla pianta di raggio R con gronda a ze e colmo a ze+h. manto scandole | paglia | assi |
    lastre_di_pietra. Restituisce la quota della punta."""
    L, rr = C.L, C.rr; c = np.asarray(c, float); Re = R + sporto; zt = ze + h * Re / R; apex = c + [0, 0, zt]
    ang = ruota + np.arange(n + 1) * 2 * math.pi / n
    E = np.c_[c[0] + Re * np.cos(ang), c[1] + Re * np.sin(ang), np.full(n + 1, ze - h * sporto / R)]      # gronda (prolungata nello sporto)
    for k in range(n):                                                               # puntoni sugli spigoli
        G.verga(L, "palo", np.linspace(E[k] + (apex - E[k]) * 0.02, apex - [0, 0, 0.03], 6), 0.025 if not tondo else 0.02, C.n(), rastrema=0.2, k=7)
    if manto == "paglia":
        if "paglia" not in L.mat:
            L.materiale("paglia", G.t_paglia(C.n(), C.st)); L.materiale("paglia_testa", G.t_paglia_teste(C.n(), C.st))
        th = rr.uniform(0.16, 0.24); na = 48; ns = 14
        A_, S_ = np.meshgrid(np.linspace(0, 2 * math.pi, na + 1) + ruota, np.linspace(0, 1, ns), indexing="ij")
        if tondo: rf = np.ones_like(A_)
        else:
            sec = math.pi / n; a_l = np.mod(A_ - ruota + sec, 2 * sec) - sec; rf = 0.55 * math.cos(sec) / np.cos(a_l) + 0.45  # spigoli smussati
        orlo = 1 + 0.05 * C.st * rumore(na + 1, 1, 6, 1, C.n())[:, 0][:, None]
        Rr = (Re + th * 0.6) * rf * (1 - S_) * orlo; Zr = ze - h * sporto / R + S_ * (zt - ze + h * sporto / R) + th * (1 - S_ * 0.3)
        sac = -0.03 * C.st * np.sin(math.pi * S_)
        P = np.stack([c[0] + (Rr + sac) * np.cos(A_), c[1] + (Rr + sac) * np.sin(A_), Zr], -1)
        G.foglio(L, "paglia", na + 1, ns, P, np.stack([A_ * Re, S_ * h * 1.4], -1))
        Pi = np.stack([c[0] + Rr * 0.97 * np.cos(A_), c[1] + Rr * 0.97 * np.sin(A_), Zr - th], -1)
        G.foglio(L, "paglia", na + 1, ns, Pi[:, ::-1], np.stack([A_ * Re, S_ * h], -1)[:, ::-1])
        Q = np.stack([P[:, 0], Pi[:, 0]], 1); G.foglio(L, "paglia_testa", na + 1, 2, Q[:, ::-1], np.stack([A_[:, :2] * Re, np.c_[np.zeros(na + 1), np.full(na + 1, th)]], -1))
        zc = float(Zr[0, -1])
        G.tornio(L, "paglia_testa", [(0.0, zc + 0.12), (0.14, zc + 0.06), (0.22, zc - 0.08), (0.18, zc - 0.16)], c, k=16, seme=C.n(), irr=0.06)   # cappellotto di paglia legata
        for zz in (zc - 0.04, zc - 0.11):
            aa = np.linspace(0, 2 * math.pi, 18); G.estrudi(L, C.verga_mat(), np.c_[c[0] + 0.205 * np.cos(aa), c[1] + 0.205 * np.sin(aa), np.full(18, zz)], G.tondo(0.008, 5), tappi=False)
        zpunta = zc + 0.12
    else:
        if manto == "lastre_di_pietra" and "lastra_p" not in L.mat:
            for k_, f in enumerate((1.0, 0.8, 1.1)):
                t = G.t_pietra(C.n(), {**C.PI, "tinte": [list(np.clip(np.array(c_) * f, 0, 1)) for c_ in C.PI["tinte"]]})
                L.materiale(["lastra_p", "lastra_p2", "lastra_p3"][k_], G.sporca(t, C.n(), [0.3, 0.3, 0.27], 0.4, macchia=18))
        for k in range(n):
            a, b = E[k], E[k + 1]; nf = np.cross(b - a, apex - a); nf /= np.linalg.norm(nf)
            Ls = float(np.linalg.norm((a + b) / 2 - apex)); us = (b - a) / np.linalg.norm(b - a); sd = (apex - (a + b) / 2) / Ls
            def pt(u, s):                                                            # u in [-1, 1] lungo la falda (si stringe verso la punta), s in metri dalla gronda
                f = 1 - s / Ls; return (a + b) / 2 + sd * s + us * u * np.linalg.norm(b - a) / 2 * f
            if manto in ("scandole", "lastre_di_pietra"):
                pietra = manto == "lastre_di_pietra"
                s = -0.02; riga = 0
                while s < Ls - (0.1 if pietra else 0.05):
                    esp = (0.2 - 0.08 * s / Ls + rr.uniform(-0.015, 0.015)) if pietra else rr.uniform(0.1, 0.125); lun = esp * (2.3 if pietra else 3.0)
                    wrow = np.linalg.norm(b - a) * (1 - s / Ls)
                    u = -1.0 - (riga % 2) * rr.uniform(0.02, 0.08); lift = (0.012 if not pietra else 0.02) + 0.004 * (riga % 2)
                    while u < 1.0:
                        ww = (rr.uniform(0.2, 0.42) if pietra else rr.uniform(0.08, 0.15)) / max(wrow / 2, 0.05)
                        u1 = min(u + ww, 1.0)
                        if u1 - u > 0.02:
                            um = (u + u1) / 2; p0 = pt(um, max(s, 0.0)); p1 = pt(um, min(s + lun, Ls))
                            wm = (u1 - u) * wrow / 2 * 0.96
                            if wm > 0.02:
                                mat = (["lastra_p", "lastra_p2", "lastra_p3"][int(rr.integers(3))] if pietra else ("scandola_t" if rr.random() < 0.6 else "scandola_t2"))
                                G.asse(L, mat, p0 + nf * (lift + 0.006 * np.sin(u * 7)), p1 + nf * lift * 0.4, wm, 0.03 if pietra else 0.012, nf, C.n(), smusso=0.006 if pietra else 0.002,
                                       storta=0.006 if pietra else 0.002)
                        u = u1
                    s += esp; riga += 1
            else:                                                                    # assi: tavole dalla gronda alla punta coi coprigiunti
                wrow = np.linalg.norm(b - a); m_ = max(2, int(wrow / 0.17))
                for j in range(m_):
                    um = -1 + (2 * j + 1) / m_; p0 = pt(um, -0.02); p1 = pt(um * 0.98, Ls * 0.94)
                    G.asse(L, "asse_tetto", p0 + nf * 0.012, p1 + nf * 0.012, wrow / m_ * 0.97 * 0.9, 0.022, nf, C.n(), smusso=0.003)
                for j in range(1, m_):
                    um = -1 + 2 * j / m_; G.asse(L, "asse_tetto", pt(um, 0.0) + nf * 0.034, pt(um * 0.98, Ls * 0.9) + nf * 0.034, 0.05, 0.018, nf, C.n())
        # spigoli: coprispigolo di assi (falde piane) o colmo di tavolette (cono)
        if not tondo:
            for k in range(n):
                d_ = apex - E[k]; nn = np.r_[E[k][:2] - c[:2], 0]; nn /= np.linalg.norm(nn); up = nn * h + np.array([0, 0, 1.0]) * np.linalg.norm(E[k][:2] - c[:2]); up /= np.linalg.norm(up)
                G.asse(L, "asse_tetto" if manto != "lastre_di_pietra" else "lastra_p", E[k] + up * 0.04, apex - d_ * 0.04 + up * 0.04, 0.1, 0.025, up, C.n(), smusso=0.004)
        zpunta = zt
        G.tornio(L, "asse_tetto" if manto != "lastre_di_pietra" else "lastra_p", [(0.0, zt + 0.06), (0.1, zt + 0.02), (0.16, zt - 0.12)], c, k=16, seme=C.n())
    # cima
    if cima == "pinnacolo_di_legno":
        G.tornio(L, "palo", [(0.0, zpunta + 0.55), (0.025, zpunta + 0.5), (0.05, zpunta + 0.42), (0.02, zpunta + 0.36), (0.035, zpunta + 0.3), (0.045, zpunta + 0.18), (0.03, zpunta + 0.08), (0.06, zpunta - 0.02)], c, k=14, seme=C.n())
        zpunta += 0.55
    elif cima == "lanterna_di_volo":
        rl = min(0.3, R * 0.35); zb = zpunta - 0.06
        G.tornio(L, "asse_tetto", [(0.0, zb), (rl + 0.04, zb), (rl + 0.04, zb + 0.04), (0.0, zb + 0.04)], c, k=max(n, 8), seme=C.n())
        for k in range(max(4, min(n, 6))):
            a = ruota + k * 2 * math.pi / max(4, min(n, 6)); p = c + [rl * math.cos(a), rl * math.sin(a), zb + 0.04]
            G.asse(L, "palo", p, p + [0, 0, 0.32], 0.04, 0.04, [math.cos(a), math.sin(a), 0], C.n(), smusso=0.006)
        G.tornio(L, "asse_tetto", [(0.0, zb + 0.66), (rl * 0.4, zb + 0.56), (rl + 0.09, zb + 0.38), (rl + 0.09, zb + 0.35), (0.0, zb + 0.35)], c, k=max(n, 8), seme=C.n())
        G.tornio(L, "palo", [(0.0, zb + 0.9), (0.03, zb + 0.82), (0.02, zb + 0.72), (0.04, zb + 0.64)], c, k=10, seme=C.n())
        zpunta = zb + 0.9
    return zpunta


# ---------------------------------------------------------------- cassetta di tavole (quadrata, esagonale, lunga)
def cassetta(C, c, pianta, lato, hb, zp, fori, manto, cima, ruota, rotto, guano):
    L, rr = C.L, C.rr; c = np.asarray(c, float)
    n = {"quadrata": 4, "esagonale": 6}.get(pianta, 4)
    if pianta == "a_casetta_lunga":
        Wl, Pl = lato * 1.6, lato * 0.85
        V2 = np.array([[-Wl / 2, -Pl / 2], [Wl / 2, -Pl / 2], [Wl / 2, Pl / 2], [-Wl / 2, Pl / 2]]); Rr = None
    else:
        if n == 6: lato = lato * 0.58                                                  # esagono: stesso ingombro della cassetta quadrata
        Rr = lato / (2 * math.sin(math.pi / n)); a = ruota + math.pi / n + np.arange(n) * 2 * math.pi / n
        V2 = np.c_[Rr * np.cos(a), Rr * np.sin(a)]
    V2 = V2 + c[:2]
    # piano: tavolato che sporge tutto attorno (atterraggio) sui travetti
    ext = 0.16
    xs = np.array([V2[:, 0].min() - ext, V2[:, 0].max() + ext]); ys = np.array([V2[:, 1].min() - ext, V2[:, 1].max() + ext])
    for yy in np.linspace(ys[0] + 0.08, ys[1] - 0.08, 3): G.asse(L, "palo", [xs[0] + 0.02, yy, zp - 0.07], [xs[1] - 0.02, yy, zp - 0.07], 0.07, 0.07, [0, 0, 1], C.n(), smusso=0.008)
    for k, xx in enumerate(np.arange(xs[0], xs[1] - 0.05, 0.15)):
        if rotto and k == 1: continue
        G.asse(L, "asse" if k % 2 else "asse2", [xx + 0.075, ys[0], zp - 0.015], [xx + 0.075, ys[1], zp - 0.015], 0.145, 0.026, [0, 0, 1], C.n(), storta=0.002)
    if rotto:                                                                        # asse del piano spezzata che pende
        xx = xs[0] + 0.15 + 0.075; G.asse(L, "asse2", [xx, ys[0] + 0.25, zp - 0.015], [xx + 0.02, ys[0] - 0.05, zp - 0.2], 0.14, 0.026, [0, 0.6, 1], C.n())
        G.asse(L, "asse2", [xx, ys[1], zp - 0.015], [xx, ys[1] - 0.3, zp - 0.02], 0.14, 0.026, [0, 0, 1], C.n())
    # pareti
    m_ = len(V2); facce = []
    for k in range(m_):
        A, B = V2[k], V2[(k + 1) % m_]; d = (B - A) / np.linalg.norm(B - A); en = np.r_[d[1], -d[0], 0]
        if np.dot(en[:2], (A + B) / 2 - c[:2]) < 0: en = -en
        Wf = float(np.linalg.norm(B - A))
        lungo_lato = pianta != "a_casetta_lunga" or abs(d[0]) > 0.5
        top = None; Ht = hb
        if pianta == "a_casetta_lunga" and not lungo_lato:                         # timpani
            Tg = math.tan(math.radians(40)); top = (lambda u, Wf=Wf: hb + (Wf / 2 - np.abs(np.asarray(u, float) - Wf / 2)) * Tg)
        ff = []
        nf = 0 if (pianta == "a_casetta_lunga" and not lungo_lato) else max(1, int((Wf - 0.1) / 0.24))
        if fori and nf:
            fw, fh = {"ad_arco": (0.12, 0.17), "tondi": (0.12, 0.12), "quadri_con_posatoio": (0.12, 0.13)}[fori]
            for j in range(nf):
                cu = (j + 0.5) * Wf / nf; ff.append((fori, cu, hb * 0.42, fw, fh))
            if hb > 0.6 and pianta != "a_casetta_lunga": ff += [(fori, (j + 0.5) * Wf / nf + (0.06 if j % 2 else -0.06), hb * 0.78, fw * 0.9, fh * 0.9) for j in range(nf)]
        o = np.r_[A, zp] + en * 0.0
        pannello(C, o, np.r_[d, 0], en, Wf, Ht, ff, top=top)
        facce.append((o, np.r_[d, 0], en, Wf, ff))
        # assi di atterraggio sotto le file di fori, su due mensoline
        for zf in sorted(set(round(f[2], 3) for f in ff)):
            z0 = zf - (ff[0][4] / 2) - 0.012                                         # o sta già a quota zp
            G.asse(L, "asse2", o + np.r_[d, 0] * 0.03 + en * 0.06 + [0, 0, z0], o + np.r_[d, 0] * (Wf - 0.03) + en * 0.06 + [0, 0, z0], 0.11, 0.02, [0, 0, 1], C.n())
            for t in (0.15, Wf - 0.15):
                p = o + np.r_[d, 0] * t; G.asse(L, "asse2", p + en * 0.01 + [0, 0, z0 - 0.07], p + en * 0.1 + [0, 0, z0 - 0.012], 0.025, 0.02, np.r_[d, 0], C.n())
            if fori == "quadri_con_posatoio":
                for f in ff:
                    if abs(f[2] - zf) < 1e-3:
                        p = o + np.r_[d, 0] * f[1] + [0, 0, zp + zf - f[4] / 2 + 0.02 - zp]
                        G.verga(L, "palo", np.array([p - en * 0.01, p + en * 0.09]), 0.009, C.n(), rastrema=0.1, k=6)
        if guano:
            for f in ff:
                if rr.random() < 0.7: colature(C, o, np.r_[d, 0], en, f[1] + rr.normal(0, 0.02), f[2] - f[4] / 2 - 0.03, rr.uniform(0.08, 0.3))
    # spigoli: listelli d'angolo
    for k in range(m_):
        p = np.r_[V2[k], zp]; nn = np.r_[V2[k] - c[:2], 0]; nn /= np.linalg.norm(nn)
        G.asse(L, "palo", p + nn * 0.005, p + nn * 0.005 + [0, 0, hb], 0.05, 0.05, nn, C.n(), smusso=0.008)
    # cornice sotto la gronda
    zg = zp + hb
    for k in range(m_):
        A, B = V2[k], V2[(k + 1) % m_]; en = facce[k][2]
        G.asse(L, "palo", np.r_[A, zg] + en * 0.02, np.r_[B, zg] + en * 0.02, 0.07, 0.05, en, C.n(), smusso=0.008)
    # tetto
    if pianta == "a_casetta_lunga":
        x0, x1 = V2[:, 0].min(), V2[:, 0].max(); y0, y1 = V2[:, 1].min(), V2[:, 1].max()
        mm = {"scandole": "scandole", "paglia": "paglia", "assi": "assi", "lastre_di_pietra": "lastre_di_pietra"}[manto]
        zc = C.tetto(x0, x1, y0, y1, zg + 0.05, 40.0, mm, forma="due_falde", sporto=(0.15, 0.12))
        if cima != "niente":                                                       # due pinnacoli sulle teste del colmo
            for xx in (x0 - 0.1, x1 + 0.1): G.tornio(L, "palo", [(0.0, zc + 0.4), (0.03, zc + 0.3), (0.045, zc + 0.15), (0.03, zc + 0.02)], [xx, (y0 + y1) / 2, 0], k=12, seme=C.n())
        return zc + 0.4, facce
    Rt = Rr if Rr else lato / 2
    hr = Rt * {"paglia": 1.15, "scandole": 0.95, "assi": 0.75, "lastre_di_pietra": 0.6}[manto]
    zp_ = tetto_piramide(C, [c[0], c[1], 0], Rt + 0.04, n, zg + 0.05, hr, manto, ruota=ruota + math.pi / n, sporto=0.18, cima=cima)
    return zp_, facce


# ---------------------------------------------------------------- torre tonda in pietra
def torre(C, c, Rt, Ht, fori, manto, cima, antiratti, scrostato, guano):
    import muro as MU
    L, rr = C.L, C.rr; c = np.asarray(c, float); circ = 2 * math.pi * Rt
    PM = {"concio_h": rr.uniform(0.16, 0.24), "concio_w_su_h": rr.uniform(1.4, 2.2), "giunto_su_h": 0.113, "rilievo_su_h": 0.056, "pietra": C.PI}
    U, V, dep, col = MU.faccia(circ, Ht, C.n(), PM, du=0.01, umido=0.35)
    L.materiale("muro_torre", dict(col=col, alt=dep, tile=(circ, Ht), ruvido=0.9, forza=1.0))
    from scipy.ndimage import gaussian_filter as _gf
    dg = _gf(dep, 1.5)[::3, ::3]; U3, V3 = U[::3, ::3], V[::3, ::3]
    # porta e fori: si tolgono dalla maglia
    a_porta = rr.uniform(-0.3, 0.3) - math.pi / 2; pw, ph = 0.75, 1.55
    upo = (a_porta % (2 * math.pi)) * Rt
    zf = Ht - rr.uniform(0.55, 0.75); nfo = int(circ / 0.45)
    fw, fh = {"ad_arco": (0.13, 0.19), "tondi": (0.13, 0.13), "quadri_con_posatoio": (0.13, 0.14)}[fori]
    fl = [(fori, (j + 0.5) * circ / nfo, zf, fw, fh) for j in range(nfo)]
    m = ~((np.abs(U3 - upo) < pw / 2) & (V3 < ph))
    for f in fl: m &= ~dentro_foro(f[0], f[1], f[2], f[3], f[4], U3, V3)
    A3 = U3 / Rt; Rd = Rt + 0.005 - dg
    P = np.stack([c[0] + Rd * np.cos(A3), c[1] + Rd * np.sin(A3), V3], -1)
    idx = np.arange(U3.size).reshape(U3.shape); F = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1)
    mc = m[:-1, :-1] & m[1:, :-1] & m[1:, 1:] & m[:-1, 1:]
    L.aggiungi("muro_torre", P.reshape(-1, 3), F[mc].reshape(-1, 4), np.stack([U3, V3], -1).reshape(-1, 2))
    sp = 0.5                                                                         # spessore: sguanci della porta e dei fori
    def sguancio(cc, mat):
        n = len(cc); a_ = cc[:, 0] / Rt
        Pa = np.c_[c[0] + Rt * np.cos(a_), c[1] + Rt * np.sin(a_), cc[:, 1]]; Pb = np.c_[c[0] + (Rt - sp) * np.cos(a_), c[1] + (Rt - sp) * np.sin(a_), cc[:, 1]]
        L.aggiungi(mat, np.vstack([Pa, Pb]), [[n + i, n + (i + 1) % n, (i + 1) % n, i] for i in range(n)], np.r_[cc, cc + [0, sp]])
    pc = contorno("ad_arco", upo, ph / 2 + 0.001, pw, ph); sguancio(pc, "muro_torre")
    for f in fl:
        sguancio(contorno(*f), "muro_torre")
        aa = f[1] / Rt; Q = np.array([[[c[0] + (Rt - 0.3) * math.cos(aa - 0.05), c[1] + (Rt - 0.3) * math.sin(aa - 0.05), f[2] - 0.15], [c[0] + (Rt - 0.3) * math.cos(aa - 0.05), c[1] + (Rt - 0.3) * math.sin(aa - 0.05), f[2] + 0.15]],
                                       [[c[0] + (Rt - 0.3) * math.cos(aa + 0.05), c[1] + (Rt - 0.3) * math.sin(aa + 0.05), f[2] - 0.15], [c[0] + (Rt - 0.3) * math.cos(aa + 0.05), c[1] + (Rt - 0.3) * math.sin(aa + 0.05), f[2] + 0.15]]])
        G.foglio(L, "buio", 2, 2, Q, np.zeros((2, 2, 2)))
        # pietra di atterraggio sporgente sotto ogni foro
        p = np.array([c[0] + (Rt + 0.05) * math.cos(aa), c[1] + (Rt + 0.05) * math.sin(aa), f[2] - f[4] / 2 - 0.025])
        G.sasso(L, "pietra", p, [0.2, 0.16, 0.05], C.n(), sud=2, squadra=0.7)
        if guano and rr.random() < 0.75:
            o = np.array([c[0] + Rt * math.cos(aa), c[1] + Rt * math.sin(aa), 0.0]); ex = np.array([-math.sin(aa), math.cos(aa), 0.0]); en = np.array([math.cos(aa), math.sin(aa), 0.0])
            colature(C, o + en * 0.01, ex, en, rr.normal(0, 0.03), f[2] - f[4] / 2 - 0.05, rr.uniform(0.15, 0.6), largo=0.035)
    # porta di tavole nel vano, soglia e architrave ad arco di conci
    a_ = upo / Rt; dn = np.array([math.cos(a_), math.sin(a_), 0.0]); dt = np.array([-math.sin(a_), math.cos(a_), 0.0])
    o = c + dn * (Rt - 0.12) - dt * pw / 2
    pannello(C, o, dt, dn, pw, ph, [], top=lambda u: ph - pw / 2 + np.sqrt(np.maximum((pw / 2) ** 2 - (np.asarray(u, float) - pw / 2) ** 2, 0)))
    ferro(C)
    for zz in (0.3, ph - 0.55):
        G.asse(L, "ferro", o + dn * 0.008 + [0, 0, zz], o + dn * 0.008 + dt * pw * 0.7 + [0, 0, zz], 0.045, 0.006, dn, C.n())
    G.asse(L, "pietra", c + dn * (Rt + 0.02) - dt * 0.5 + [0, 0, 0.04], c + dn * (Rt + 0.02) + dt * 0.5 + [0, 0, 0.04], 0.5, 0.08, [0, 0, 1], C.n(), smusso=0.02)
    # zoccolo e cornice contro i ratti (fascia di pietra liscia sporgente a metà altezza)
    def anello(z, h, sporge, mat, k=72):
        aa = np.linspace(0, 2 * math.pi, k + 1)
        prof = np.array([[Rt - 0.02, z], [Rt + sporge, z + 0.01], [Rt + sporge, z + h - 0.01], [Rt - 0.02, z + h]])
        P = np.stack([c[0] + prof[:, 0][None] * np.cos(aa)[:, None], c[1] + prof[:, 0][None] * np.sin(aa)[:, None], np.broadcast_to(prof[:, 1][None], (k + 1, 4))], -1)
        G.foglio(L, mat, k + 1, 4, P, np.stack([np.broadcast_to(aa[:, None] * Rt, (k + 1, 4)), np.broadcast_to(prof[:, 1][None], (k + 1, 4))], -1))
    if "pietra_liscia" not in L.mat: L.materiale("pietra_liscia", G.sporca(G.t_pietra(C.n(), {**C.PI, "grana": 0.02, "chiazze": 0.03}), C.n(), [0.3, 0.3, 0.27], 0.25, macchia=14))
    anello(0.0, 0.35, 0.06, "pietra_liscia")
    if antiratti != "nessuna": anello(Ht * rr.uniform(0.5, 0.6), 0.22 if antiratti == "fascia_liscia" else 0.12, 0.1 if antiratti == "fascia_liscia" else 0.14, "pietra_liscia")
    anello(Ht - 0.12, 0.14, 0.12, "pietra_liscia")
    if scrostato:
        # intonaco caduto (caso reale delle colombaie in rovina): resta a grandi chiazze, più in alto e sotto la cornice, manca in basso
        # dove l'acqua e il gelo lo staccano; sul bordo della mancanza si vede lo strato grezzo (arriccio bruno-grigio) sotto la calce
        L.materiale("calce_torre", G.sporca(G.sporca(G.t_argilla(C.n(), calce=True, stato=C.st), C.n(), [0.66, 0.63, 0.55], 0.55, macchia=20), C.n(), [0.4, 0.38, 0.32], 0.35, verso="giu"))
        L.materiale("arriccio", G.sporca(G.t_argilla(C.n(), calce=False, stato=C.st), C.n(), [0.5, 0.47, 0.4], 0.5, macchia=12))
        du = 0.035; A2, Z2 = np.meshgrid(np.linspace(0, 2 * math.pi, int(circ / du)), np.arange(0.36, Ht - 0.14, du), indexing="ij")
        q = rumore(*A2.shape, 26, 18, C.n()) * 0.8 + rumore(*A2.shape, 6, 5, C.n()) * 0.2
        soglia = -0.75 + 1.5 * (1 - Z2 / Ht) ** 1.5 + 0.25 * (C.st - 1)
        via = np.zeros(A2.shape, bool)
        for f in fl: via |= dentro_foro(f[0], f[1], f[2], f[3] + 0.03, f[4] + 0.03, A2 * Rt, Z2)
        via |= (np.abs(A2 * Rt - upo) < pw / 2 + 0.04) & (Z2 < ph + 0.04)
        for nome_, sog, off in (("arriccio", soglia - 0.18, 0.009), ("calce_torre", soglia, 0.017)):
            keep = (q > sog) & ~via
            Rk = Rt + off + 0.003 * rumore(*A2.shape, 20, 20, C.n())
            P = np.stack([c[0] + Rk * np.cos(A2), c[1] + Rk * np.sin(A2), Z2], -1)
            idx = np.arange(A2.size).reshape(A2.shape); F = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1)
            mc = keep[:-1, :-1] & keep[1:, :-1] & keep[1:, 1:] & keep[:-1, 1:]
            if mc.any(): L.aggiungi(nome_, P.reshape(-1, 3), F[mc].reshape(-1, 4), np.stack([A2 * Rt, Z2], -1).reshape(-1, 2))
    zp_ = tetto_piramide(C, c, Rt + 0.02, 28, Ht + 0.02, Rt * {"paglia": 1.1, "scandole": 0.9, "assi": 0.7, "lastre_di_pietra": 0.55}[manto], manto, sporto=0.3, cima=cima, tondo=True)
    return zp_, (upo, dn, dt)


# ---------------------------------------------------------------- costruttore
def piccionaia(C, R, SC, estrai, estrai_molti, misura, avvisi):
    L, rr = C.L, C.rr
    tipo = estrai("tipo", "forma_base", "tipo")
    pianta = estrai("pianta", "forma_base", "pianta_della_cassetta") if tipo in ("cassetta_su_palo", "torretta_di_legno_su_quattro_piedi") else None
    manto = estrai("tetto", "struttura", "tetto")
    if pianta == "esagonale" and manto == "paglia": manto = "scandole"                # la paglia vuole il cono: sull'esagono va la scandola
    fori = estrai("fori", "struttura", "fori")
    anti_ok = {"cassetta_su_palo": ["fascia_liscia", "collare_di_assi", "nessuna"], "torretta_di_legno_su_quattro_piedi": ["collare_di_assi", "fascia_liscia", "nessuna"],
               "torre_tonda_in_pietra": ["fascia_liscia", "nessuna"], "cassette_appese_al_muro": ["nessuna"]}[tipo]
    antiratti = estrai("antiratti", "struttura", "cornice_antiratti", ammessi=anti_ok)
    scala = estrai("scala", "struttura", "scala", ammessi=(["scala_a_pioli", "pioli_nel_palo", "nessuna"] if tipo == "cassetta_su_palo" else ["scala_a_pioli", "nessuna"]))
    seg_ok = ["guano_colato", "muschio_sul_tetto", "intonaco_scrostato", "posatoio_rotto", "niente"]
    if tipo != "torre_tonda_in_pietra": seg_ok.remove("intonaco_scrostato")
    else: seg_ok.remove("posatoio_rotto")
    if manto == "lastre_di_pietra" and tipo == "torre_tonda_in_pietra": pass
    segni = estrai_molti("segni", "sopra_addosso", "segni", ammessi=seg_ok)
    cima = estrai("cima", "sopra_addosso", "cima") if tipo != "cassette_appese_al_muro" else "niente"
    suolo = estrai("suolo", "attorno", "suolo")
    legno, finitura, stato = C.legno_scelto, C.finitura, C.stato
    guano = "guano_colato" in segni
    materiali(C, "muschio_sul_tetto" in segni)
    sc = dict(tipo=tipo, pianta=pianta, tetto=manto, fori=fori, antiratti=antiratti, scala=scala, segni=segni, cima=cima, suolo=suolo, legno=legno, finitura=finitura, stato=stato)
    zp = misura("altezza_del_piano"); lato = misura("lato_cassetta"); Dt = misura("diametro_torre"); Ht = misura("altezza_torre")
    m = {}
    ruota = rr.uniform(-0.2, 0.2)
    GR = 2.6 if tipo != "torre_tonda_in_pietra" else Dt / 2 + 2.0
    GX0, GX1, GY0, GY1 = -GR, GR, -GR, GR * (0.55 if tipo == "cassette_appese_al_muro" else 1.0)
    C.suolo(GX0, GX1, GY0, GY1, {"erba_rada": "erba_rada", "terra_battuta": "terra_battuta", "ghiaia_e_guano": "terra_battuta"}[suolo], sterco=0.02)
    if suolo == "erba_rada":
        for _ in range(110): C.ciuffo([rr.uniform(GX0, GX1), rr.uniform(GY0, GY1), 0], [0, 0, 1], rr.integers(5, 10), alto=rr.uniform(0.1, 0.3))
    if suolo == "ghiaia_e_guano":
        for _ in range(160):
            G.sasso(L, "pietra", [rr.uniform(GX0, GX1), rr.uniform(GY0, GY1), 0.0], [rr.uniform(0.02, 0.06)] * 2 + [0.02], C.n(), sud=1, squadra=0.4)
    cort = finitura == "con_corteccia"
    if tipo == "cassetta_su_palo":
        m.update(altezza_del_piano=round(zp, 2), lato_cassetta=round(lato, 2))
        sq = not cort
        rp = rr.uniform(0.08, 0.11)
        top = C.palo([0, 0, -0.1], zp + 0.02, rp, squadrato=sq, corteccia=cort, inclina=[rr.normal(0, 0.01 * C.st), rr.normal(0, 0.01 * C.st), 0])
        for k in range(4):                                                           # saette
            a = ruota + k * math.pi / 2; d = np.array([math.cos(a), math.sin(a), 0.0])
            G.asse(L, "palo", [0, 0, zp - 0.75] + d * 0.06, [0, 0, zp - 0.08] + d * min(0.4, lato * 0.45), 0.06, 0.05, np.cross(d, [0, 0, 1]), C.n(), smusso=0.008)
        for k in range(rr.integers(3, 6)):                                           # zeppe di pietra al piede
            a = rr.uniform(0, 2 * math.pi); G.sasso(L, "pietra", [0.15 * math.cos(a), 0.15 * math.sin(a), 0.03], [0.12, 0.1, 0.08], C.n(), sud=2, squadra=0.5)
        if antiratti == "collare_di_assi":                                           # cappello rovescio di tavolette attorno al palo
            zc_ = zp * rr.uniform(0.45, 0.6)
            for k in range(10):
                a = k * 2 * math.pi / 10; d = np.array([math.cos(a), math.sin(a), 0.0])
                G.asse(L, "asse2", [0, 0, zc_] + d * (rp + 0.01), [0, 0, zc_ - 0.18] + d * 0.42, 0.14, 0.015, d + [0, 0, 0.6], C.n())
        elif antiratti == "fascia_liscia":                                           # fascia di lamiera chiodata sul palo
            ferro(C); zc_ = zp * rr.uniform(0.45, 0.6)
            G.tornio(L, "ferro", [(rp * (1.3 if sq else 1.05), zc_ - 0.2), (rp * (1.3 if sq else 1.05), zc_ + 0.2)], [0, 0, 0], k=16, seme=C.n())
        if scala == "pioli_nel_palo":
            for j, z in enumerate(np.arange(0.5, zp - 0.3, 0.32)):
                if antiratti != "nessuna" and abs(z - zp * 0.52) < 0.3: continue
                a = ruota + (j % 2) * math.pi; d = np.array([math.cos(a), math.sin(a), 0.0])
                G.verga(L, "palo", np.array([[0, 0, z] - d * 0.2, [0, 0, z] + d * 0.2]), 0.016, C.n(), rastrema=0, k=6)
        zt, facce = cassetta(C, [0, 0, 0], pianta, lato, rr.uniform(0.55, 0.8), zp, fori, manto, cima, ruota, "posatoio_rotto" in segni, guano)
    elif tipo == "torretta_di_legno_su_quattro_piedi":
        m.update(altezza_del_piano=round(zp, 2), lato_cassetta=round(lato, 2)); lato = max(lato, 0.9)
        h_b = rr.uniform(0.75, 1.05); bs = lato * 0.5 + 0.3; ts = lato * 0.5 - 0.05
        piedi = []
        for k in range(4):
            a = ruota + math.pi / 4 + k * math.pi / 2; d = np.array([math.cos(a), math.sin(a), 0.0]) * math.sqrt(2)
            b0 = d * bs; b1 = d * ts + [0, 0, zp - 0.05]; piedi.append((b0, b1))
            if cort: G.verga(L, "palo_corteccia", np.linspace(b0 - [0, 0, 0.1], b1, 6), 0.06, C.n(), rastrema=0.1, k=9)
            else: G.asse(L, "palo", b0 - [0, 0, 0.1], b1, 0.11, 0.11, np.cross(d, [0, 0, 1]) / np.linalg.norm(d), C.n(), smusso=0.012, storta=0.006)
            G.sasso(L, "pietra", b0 + [0, 0, 0.03], [0.26, 0.24, 0.12], C.n(), piatto=1, sud=2, squadra=0.5)
        for k in range(4):                                                           # croci di Sant'Andrea su ogni lato e traverso a metà
            (a0, a1), (b0, b1) = piedi[k], piedi[(k + 1) % 4]
            for t0, t1 in ((0.1, 0.55), (0.55, 0.1)):
                p = a0 + (a1 - a0) * t0; q = b0 + (b1 - b0) * t1
                G.asse(L, "palo", p, q, 0.08, 0.035, np.cross(q - p, [0, 0, 1]) / np.linalg.norm(np.cross(q - p, [0, 0, 1])), C.n(), smusso=0.006)
            p = a0 + (a1 - a0) * 0.55; q = b0 + (b1 - b0) * 0.55
            G.asse(L, "palo", p, q, 0.09, 0.05, [0, 0, 1], C.n(), smusso=0.006)
            if antiratti == "collare_di_assi":
                cpt = a0 + (a1 - a0) * 0.42; dd_ = (a1 - a0) / np.linalg.norm(a1 - a0)
                for j in range(6):
                    aj = j * math.pi / 3; e1 = np.cross(dd_, [1, 0, 0]); e1 /= np.linalg.norm(e1); e2 = np.cross(dd_, e1); dj = e1 * math.cos(aj) + e2 * math.sin(aj)
                    G.asse(L, "asse2", cpt + dj * 0.07, cpt - dd_ * 0.15 + dj * 0.32, 0.13, 0.014, dj + dd_ * 0.6, C.n())
            elif antiratti == "fascia_liscia":
                ferro(C); cpt = a0 + (a1 - a0) * 0.42; dd_ = (a1 - a0) / np.linalg.norm(a1 - a0)
                G.estrudi(L, "ferro", np.array([cpt - dd_ * 0.2, cpt + dd_ * 0.2]), G.rettangolo(0.15, 0.15, 0.01), su=[1, 0, 0] if abs(dd_[0]) < 0.9 else [0, 1, 0], tappi=True)
        zt, facce = cassetta(C, [0, 0, 0], pianta, lato, h_b, zp, fori, manto, cima, ruota, "posatoio_rotto" in segni, guano)
    elif tipo == "torre_tonda_in_pietra":
        m.update(diametro_torre=round(Dt, 2), altezza_torre=round(Ht, 2))
        zt, porta = torre(C, [0, 0, 0], Dt / 2, Ht, fori, manto, cima, antiratti, "intonaco_scrostato" in segni, guano)
        upo, dn, dt = porta
        for k in range(3): G.sasso(L, "pietra", dn * (Dt / 2 + 0.3 + k * 0.42) + dt * rr.normal(0, 0.06) + [0, 0, 0.02], [0.4, 0.32, 0.07], C.n(), piatto=1, sud=2, squadra=0.4)
    else:                                                                            # cassette appese al muro della casa
        Hw = rr.uniform(3.6, 4.4); C.muro_casa(-2.4, 2.4, GY1 - 0.55, Hw)
        yw = GY1 - 0.55; nb = int(rr.integers(2, 5)); file_ = 1 if nb < 4 else 2
        zt = 0.0; facce = []
        for j in range(nb):
            col = j % (nb // file_ if file_ == 2 else nb); fila = j // (nb // file_) if file_ == 2 else 0
            xc = (col - ((nb // file_ if file_ == 2 else nb) - 1) / 2) * 0.62; zb_ = rr.uniform(2.3, 2.6) + fila * 0.62
            wb, hb, db = 0.48, 0.42, 0.4
            # mensola e saetta murate
            for xx in (xc - wb / 2 + 0.05, xc + wb / 2 - 0.05):
                G.asse(L, "palo", [xx, yw, zb_ - 0.05], [xx, yw - db - 0.12, zb_ - 0.05], 0.06, 0.06, [0, 0, 1], C.n(), smusso=0.008)
                G.asse(L, "palo", [xx, yw, zb_ - 0.45], [xx, yw - db * 0.8, zb_ - 0.08], 0.05, 0.05, [1, 0, 0], C.n(), smusso=0.008)
            G.asse(L, "asse2", [xc - wb / 2 - 0.02, yw - db - 0.13, zb_ - 0.005], [xc + wb / 2 + 0.02, yw - db - 0.13, zb_ - 0.005], 0.12, 0.02, [0, 0, 1], C.n())   # atterraggio
            for xx in np.arange(xc - wb / 2, xc + wb / 2 - 0.01, 0.12):
                G.asse(L, "asse", [xx + 0.06, yw, zb_ - 0.01], [xx + 0.06, yw - db, zb_ - 0.01], 0.118, 0.02, [0, 0, 1], C.n())
            fw_, fh_ = {"ad_arco": (0.12, 0.17), "tondi": (0.12, 0.12), "quadri_con_posatoio": (0.12, 0.13)}[fori]
            ff = [(fori, wb / 2, hb * 0.45, fw_, fh_)]
            o = np.array([xc - wb / 2, yw - db, zb_]); pannello(C, o, [1, 0, 0], [0, -1, 0], wb, hb, ff)
            for s_ in (-1, 1):
                ox = np.array([xc + s_ * wb / 2, yw if s_ < 0 else yw - db, zb_])
                pannello(C, ox, [0, -1, 0] if s_ < 0 else [0, 1, 0], [s_, 0, 0], db, hb, [], top=lambda u, s_=s_: hb + 0.1 * (np.asarray(u, float) / db if s_ < 0 else 1 - np.asarray(u, float) / db))
            # tetto di una falda: tavolette o scandole dal muro verso fuori
            nf_ = np.array([0, -0.25, 1.0]); nf_ /= np.linalg.norm(nf_)
            mm = "scandola_t" if manto in ("scandole", "paglia") else ("lastra_p" if manto == "lastre_di_pietra" else "asse_tetto")
            if mm == "lastra_p" and "lastra_p" not in L.mat:
                L.materiale("lastra_p", G.sporca(G.t_pietra(C.n(), C.PI), C.n(), [0.3, 0.3, 0.27], 0.4, macchia=18))
            for k, xx in enumerate(np.arange(xc - wb / 2 - 0.06, xc + wb / 2 + 0.06, 0.11)):
                G.asse(L, mm, [xx + 0.055, yw - 0.02, zb_ + hb + 0.13], [xx + 0.055, yw - db - 0.12, zb_ + hb + 0.02], 0.105, 0.016 if mm != "lastra_p" else 0.03, nf_, C.n(), smusso=0.003)
            if guano:
                colature(C, o, np.array([1, 0, 0]), np.array([0, -1, 0]), wb / 2 + rr.normal(0, 0.02), hb * 0.45 - fh_ / 2 - 0.02, rr.uniform(0.08, 0.2))
                colature(C, np.array([xc - wb / 2, yw + 0.012, 0.0]) + [0, -0.0, 0], np.array([1, 0, 0]), np.array([0, -1, 0]), wb / 2 + rr.normal(0, 0.15), zb_ - 0.08, rr.uniform(0.3, 0.9), largo=0.04)
            zt = max(zt, zb_ + hb + 0.2)
        m.update(altezza_del_piano=round(2.4, 2))
    # scala
    if scala == "scala_a_pioli":
        if tipo == "torre_tonda_in_pietra": scala_pioli(C, np.array([Dt / 2 + 1.2, 0.3, 0]), np.array([Dt / 2 + 0.05, 0.25, min(Ht - 0.9, 3.4)]))
        elif tipo == "cassette_appese_al_muro": scala_pioli(C, [1.0, GY1 - 1.6, 0], [0.9, GY1 - 0.6, 2.2])
        else:
            a = ruota - math.pi / 2; d = np.array([math.cos(a), math.sin(a), 0.0]); rb = (lato * 0.5 + 0.3)
            scala_pioli(C, d * (rb + zp * 0.32), d * (rb - 0.1) + [0, 0, zp - 0.02])
    if guano:
        macchie_terra(C, 0, 0 if tipo != "cassette_appese_al_muro" else GY1 - 1.0, (lato if tipo != "torre_tonda_in_pietra" else Dt / 2 + 0.5) * 0.9 + 0.3, 140)
    righe = [f"{tipo.replace('_', ' ')}" + (f" · cassetta {pianta.replace('_', ' ')}" if pianta else "") + f" · tetto {manto.replace('_', ' ')} · fori {fori.replace('_', ' ')}",
             f"contro i ratti: {antiratti.replace('_', ' ')} · scala {scala.replace('_', ' ')} · cima {cima.replace('_', ' ')}",
             ", ".join(x.replace("_", " ") for x in [s for s in segni if s != "niente"] + [suolo, stato, legno, finitura])]
    return sc, m, righe, [GX1 - GX0, GY1 - GY0, max(zt + 0.3, 3.0)]
