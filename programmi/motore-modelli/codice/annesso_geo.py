# Geometria e trame degli annessi rustici (pollaio, porcile, granaio, tettoia, latrina, capanno, piccionaia, letamaio, arnie…).
# Thread «Creare annessi e cortili del villaggio» (25/12). File solo degli annessi: le parti comuni restano del thread della libreria.
#
# Idea: tutto si costruisce in un ACCUMULATORE per materiale (una maglia per materiale alla fine, pochi oggetti e glb leggeri).
# Ogni materiale ha una trama ripetibile generata dal seme (colore + mappa delle normali ricavata dal rilievo) e una misura
# della piastrella in metri: le UV sono in metri veri, quindi verghe, pali, assi e paglia hanno sempre la grana della grandezza giusta.
# Primitive: estrusione lungo un percorso con un profilo (tondo = verga/palo, rettangolo smussato = asse/trave), foglio a campo
# di altezze, tornio, sasso. Coordinate: z in alto, metri.
import math, os, json
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.spatial import cKDTree


def lin(c):
    c = np.asarray(c, float); return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def srgb(c):
    c = np.clip(c, 0, 1); return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)
def smooth(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


# ============================================================================ rumori ripetibili (trame che si ripetono senza cuciture)
def rumore(nu, nv, cu, cv, seme):
    """Rumore periodico nu×nv: rumore bianco filtrato in frequenza; cu, cv = grandezza delle macchie in pixel lungo u e v
    (diverse = fibre). Media 0, deviazione 1."""
    r = np.random.default_rng(seme); w = r.normal(size=(nu, nv))
    fu = np.fft.fftfreq(nu)[:, None]; fv = np.fft.fftfreq(nv)[None, :]
    filt = np.exp(-((fu * cu) ** 2 + (fv * cv) ** 2) * 2 * math.pi ** 2 / 4)
    z = np.real(np.fft.ifft2(np.fft.fft2(w) * filt)); z -= z.mean(); return z / (z.std() + 1e-9)

def celle(nu, nv, n, seme, stira=(1.0, 1.0)):
    """Celle di Voronoi periodiche: distanza dal centro più vicino (d1), dal secondo (d2), indice della cella. In pixel."""
    r = np.random.default_rng(seme); P = r.random((n, 2)) * [nu, nv]
    PP = np.concatenate([P + [dx * nu, dy * nv] for dx in (-1, 0, 1) for dy in (-1, 0, 1)])
    ids = np.tile(np.arange(n), 9)
    t = cKDTree(PP * [1 / stira[0], 1 / stira[1]])
    U, V = np.meshgrid(np.arange(nu), np.arange(nv), indexing="ij")
    d, k = t.query(np.c_[U.ravel() / stira[0], V.ravel() / stira[1]], k=2)
    return d[:, 0].reshape(nu, nv), d[:, 1].reshape(nu, nv), ids[k[:, 0]].reshape(nu, nv)

def normali(h, px_m, forza=1.0):
    """Mappa delle normali (0-1) da un rilievo in metri, periodica."""
    gu = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2 * px_m[0]); gv = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * px_m[1])
    n = np.stack([-gu * forza, -gv * forza, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True); return n * 0.5 + 0.5


# ============================================================================ trame dei materiali
# Ogni trama: dict(col = colore lineare nu×nv×3, alt = rilievo in metri, tile = (metri lungo u, metri lungo v), ruvido, forza)
def t_corteccia_verga(seme, base, stato=1.0):
    """Verghe di nocciolo o salice con la corteccia: liscia, grigio-bruna, lenticelle chiare allungate di traverso (u = giro)."""
    nu, nv = 128, 512; tile = (0.06, 0.4)
    g = rumore(nu, nv, 6, 40, seme) * 0.6 + rumore(nu, nv, 20, 90, seme + 1) * 0.4
    len_ = smooth(1.9, 2.6, rumore(nu, nv, 3, 1.2, seme + 2) * 0.5 + rumore(nu, nv, 5, 2.0, seme + 3) * 0.8)       # lenticelle: tratti corti di traverso
    c = lin(base) * (1 + 0.12 * g)[..., None]
    c = c * (1 - 0.45 * len_[..., None]) + lin([0.72, 0.62, 0.48]) * 0.45 * len_[..., None]
    grigio = lin([0.42, 0.41, 0.39]); a = min(0.5, 0.15 * stato) * smooth(-1.5, 1.5, rumore(nu, nv, 30, 60, seme + 4))
    c = c * (1 - a[..., None]) + grigio * a[..., None]
    alt = 0.00025 * g + 0.0004 * len_
    return dict(col=c, alt=alt, tile=tile, ruvido=0.7, forza=1.0)

def t_corteccia_palo(seme, base, stato=1.0):
    """Corteccia di castagno o quercia sui pali: solchi lunghi e rotti (u = giro, v = lungo il palo)."""
    nu, nv = 256, 512; tile = (0.35, 0.7)
    d1, d2, k = celle(nu, nv, 90, seme, stira=(1.0, 4.5))
    solco = smooth(0.0, 9.0, d2 - d1)                                     # 0 nel solco, 1 sulle placche
    g = rumore(nu, nv, 4, 30, seme + 1)
    placca = (np.random.default_rng(seme).random(90)[k] - 0.5) * 0.25
    c = lin(base) * (0.55 + 0.45 * solco + placca + 0.08 * g)[..., None]
    grigio = lin([0.45, 0.44, 0.42]); a = np.clip(0.25 * stato * solco * smooth(-1, 1.5, rumore(nu, nv, 25, 40, seme + 2)), 0, 0.6)
    c = c * (1 - a[..., None]) + grigio * a[..., None]
    alt = 0.006 * solco ** 0.7 + 0.0006 * g
    return dict(col=c, alt=alt, tile=tile, ruvido=0.92, forza=1.2)

def t_legno(seme, mat, stato=1.0, tile=(0.3, 2.0), nu=256, nv=1536, segato=True, calce=False):
    """Legno lungo la fibra (v = lungo l'asse): venature, nodi, fessure da ritiro, ingrigimento all'aperto (stato 0-2)."""
    co = mat["colori"]; base, vena, chiaro = lin(co["base"]), lin(co["vena"]), lin(co["chiaro"])
    pu, pv = tile[0] / nu, tile[1] / nv
    g = rumore(nu, nv, 3, 160, seme) * 0.7 + rumore(nu, nv, 10, 400, seme + 1) * 0.3
    U = np.arange(nu)[:, None] * pu * np.ones((1, nv))
    passo = max(mat.get("passo_anelli", 0.004) * 3.0, 0.008)
    an = np.sin(2 * math.pi * (U + 0.012 * g + 0.004 * rumore(nu, nv, 40, 300, seme + 2)) / passo)
    v = smooth(0.25, 1.0, an) * mat.get("contrasto_vena", 0.5)
    c = base * (1 - v)[..., None] + vena * v[..., None]
    c = c * (1 + 0.1 * rumore(nu, nv, 40, 400, seme + 3))[..., None] + (chiaro - base) * (0.3 * smooth(0.5, 2.5, -g))[..., None]
    alt = 0.0004 * an + 0.0006 * g
    r = np.random.default_rng(seme + 9)
    for _ in range(int(r.poisson(mat.get("nodi_per", 0.7) * tile[0] * tile[1] * 6))):          # nodi
        cu, cv = r.uniform(0, nu), r.uniform(0, nv); ra, rb = r.uniform(4, 9), r.uniform(10, 22)
        UU, VV = np.meshgrid(np.arange(nu), np.arange(nv), indexing="ij")
        du_ = (UU - cu + nu / 2) % nu - nu / 2; dv_ = (VV - cv + nv / 2) % nv - nv / 2
        d = (du_ / ra) ** 2 + (dv_ / rb) ** 2; m = smooth(1.6, 0.3, d)
        c = c * (1 - 0.55 * m[..., None]); alt = alt - 0.0012 * smooth(0.8, 0.0, d)
    fess = smooth(2.2, 3.0, np.abs(rumore(nu, nv, 1.5, 120, seme + 4)) * (1.0 + 0.5 * stato))   # fessure da ritiro, sottili e lunghe
    c = c * (1 - 0.6 * fess[..., None]); alt = alt - 0.0015 * fess
    if calce:
        # scialbo di calce consumato (riferimento: foto di legno imbiancato che si scrosta, Poliigon «Wood Painted Peeling»
        # stadi 0-2, https://www.poliigon.com/texture/wood-painted-peeling-stage-2/5217): la calce resta nei solchi della vena e
        # nelle fessure, si stacca a SCAGLIE lunghe e strette lungo la fibra, con l'orlo netto un po' sollevato; più consumata
        # dove il legno è in rilievo. Niente chiazze tonde.
        d1, d2, kk = celle(nu, nv, 420, seme + 21, stira=(1.0, 9.0))
        scaglia = np.random.default_rng(seme + 22).random(420)[kk] < (0.25 + 0.25 * stato)            # scaglie cadute
        orlo = smooth(0.0, 2.5, d2 - d1)
        solco = smooth(0.3, -0.6, an + 0.4 * g)                                                         # dentro la vena: la calce resta
        resta = np.clip(np.where(scaglia, 0.0, 1.0) * orlo ** 0.3 + solco * 0.85, 0, 1)
        resta = resta * (1 - smooth(1.2, 2.4, rumore(nu, nv, 6, 80, seme + 23)) * 0.6)              # consumata sulle fibre in rilievo
        bianco = lin([0.84, 0.83, 0.78]) * (0.94 + 0.08 * rumore(nu, nv, 20, 60, seme + 24))[..., None]
        c = c * (1 - resta[..., None]) + bianco * resta[..., None]
        bordo_scaglia = np.where(scaglia, 0.0, 1.0) * (1 - orlo) * 0.6
        c = c * (1 - 0.35 * bordo_scaglia[..., None]); alt = alt + 0.0004 * resta + 0.0003 * bordo_scaglia
        stato = stato * 0.3
    ag = min(0.7, 0.22 * stato)                                             # all'aperto il legno ingrigisce
    gr = lin([0.40, 0.39, 0.37]) * (0.85 + 0.3 * smooth(-1.5, 1.5, rumore(nu, nv, 20, 200, seme + 5)))[..., None]
    c = c * (1 - ag) + gr * ag
    return dict(col=c, alt=alt, tile=tile, ruvido=0.85, forza=1.0)

def t_paglia(seme, stato=1.0, canna=False):
    """Manto di paglia (o canna) lungo la falda (v = lungo la pendenza). Tre grandezze: steli (1-2 mm), mazzi (2-3 cm di
    larghezza, 15-30 cm di lunghezza, con le fughe scure fra un mazzo e l'altro), macchie dell'età e corsi appena accennati."""
    nu, nv = 768, 768; tile = (0.6, 0.6)
    st_ = rumore(nu, nv, 1.2, 45, seme) * 0.6 + rumore(nu, nv, 2.5, 90, seme + 1) * 0.4            # steli
    if canna: st_ = rumore(nu, nv, 1.0, 200, seme) * 0.7 + rumore(nu, nv, 2.2, 260, seme + 1) * 0.3
    d1, d2, k = celle(nu, nv, 260, seme + 2, stira=(1.0, 6.0))                                      # mazzi allungati lungo la falda
    fuga = smooth(0.0, 5.0, d2 - d1)                                                                  # 0 nella fuga fra due mazzi
    rk = np.random.default_rng(seme + 3).random(260)[k]
    nuovo = lin([0.78, 0.63, 0.34]) if not canna else lin([0.66, 0.56, 0.38])
    vecchio = lin([0.42, 0.37, 0.29]) if not canna else lin([0.4, 0.37, 0.32])
    a = np.clip(0.15 + 0.3 * stato, 0, 0.75); base = nuovo * (1 - a) + vecchio * a
    c = base * (0.82 + 0.3 * rk)[..., None] * (1 + 0.25 * st_)[..., None]
    c = c * (0.45 + 0.55 * fuga)[..., None]
    scuro = smooth(0.8, 2.2, -st_); c = c * (1 - 0.4 * scuro[..., None])
    chiaro = smooth(1.5, 2.5, st_); c = c * (1 - 0.35 * chiaro[..., None]) + lin([0.86, 0.77, 0.53]) * 0.35 * chiaro[..., None]
    gr = smooth(-1.0, 1.0, rumore(nu, nv, 90, 90, seme + 14)) * min(0.5, 0.25 * stato)
    c = c * (1 - gr[..., None]) + lin([0.36, 0.35, 0.33]) * gr[..., None]
    corsi = 0.5 + 0.5 * np.cos(2 * math.pi * np.arange(nv)[None, :] / (nv / 2.0) + 0.6 * rumore(nu, nv, 80, 80, seme + 5))
    c = c * (0.94 + 0.06 * corsi)[..., None]
    alt = 0.003 * st_ + 0.012 * fuga ** 0.6 + 0.004 * rk + 0.004 * corsi
    return dict(col=c, alt=alt, tile=tile, ruvido=0.95, forza=1.6)

def t_paglia_teste(seme, stato=1.0):
    """Teste tagliate della paglia sul bordo di gronda: tanti forellini scuri fra steli chiari (u lungo la gronda, v nello spessore)."""
    nu, nv = 512, 256; tile = (0.4, 0.2)
    d1, d2, k = celle(nu, nv, 2400, seme)
    tubo = smooth(1.2, 2.6, d1)                                             # foro dello stelo
    c = lin([0.68, 0.55, 0.3]) * (1 - 0.35 * np.clip(stato, 0, 2) / 2) * (0.75 + 0.5 * np.random.default_rng(seme).random(2400)[k])[..., None]
    c = c * (0.35 + 0.65 * tubo)[..., None]
    alt = 0.004 * tubo + 0.003 * rumore(nu, nv, 20, 20, seme + 1)
    return dict(col=c, alt=alt, tile=tile, ruvido=0.95, forza=1.5)

def t_argilla(seme, calce=False, stato=1.0):
    """Intonaco di argilla e paglia sul graticcio: grumi, impronte delle mani, crepe da ritiro, paglia tritata; calce bianca a strati."""
    nu, nv = 512, 512; tile = (1.0, 1.0)
    g = rumore(nu, nv, 30, 30, seme) * 0.6 + rumore(nu, nv, 6, 6, seme + 1) * 0.4
    mani = rumore(nu, nv, 60, 35, seme + 2)
    d1, d2, _ = celle(nu, nv, 140, seme + 3)
    crepa = smooth(2.0, 0.0, d2 - d1) * smooth(0.3, 1.2, rumore(nu, nv, 50, 50, seme + 4) + 0.6 * stato)
    pg = smooth(2.3, 3.0, rumore(nu, nv, 1.2, 5, seme + 5)) + smooth(2.3, 3.0, rumore(nu, nv, 5, 1.2, seme + 6))
    base = lin([0.58, 0.47, 0.34]); c = base * (1 + 0.1 * g + 0.06 * mani)[..., None]
    c = c * (1 - 0.3 * np.clip(pg, 0, 1)[..., None]) + lin([0.75, 0.64, 0.4]) * 0.3 * np.clip(pg, 0, 1)[..., None]
    if calce:
        q = rumore(nu, nv, 150, 120, seme + 7) * 0.85 + rumore(nu, nv, 10, 10, seme + 8) * 0.2
        cop = smooth(-2.3 + 0.3 * stato, -1.7 + 0.3 * stato, q)                    # la calce copre quasi tutto, si stacca a placche rare e grandi
        sporco = smooth(-0.5, 1.5, rumore(nu, nv, 120, 120, seme + 9)) * 0.25 * (0.5 + 0.5 * stato)          # la calce si stacca a chiazze
        bianco = lin([0.86, 0.85, 0.8]) * (1 + 0.04 * g)[..., None] * (1 - sporco[..., None]) + lin([0.5, 0.47, 0.42]) * sporco[..., None]
        c = c * (1 - cop[..., None]) + bianco * cop[..., None]
        crepa = crepa * 0.45
    c = c * (1 - 0.7 * crepa[..., None])
    alt = 0.004 * mani + 0.0015 * g - 0.003 * crepa
    return dict(col=c, alt=alt, tile=tile, ruvido=0.95, forza=1.5)

def t_terra(seme, razzolata=True, fango=0.0, paglia=0.0, sterco=0.0, erba=0.0):
    """Suolo del cortile: terra battuta, graffi e buche del razzolare, sassolini, sterco bianco, paglia, fango lucido, erba rada."""
    nu, nv = 1024, 1024; tile = (2.0, 2.0)
    g = rumore(nu, nv, 60, 60, seme) * 0.5 + rumore(nu, nv, 12, 12, seme + 1) * 0.3 + rumore(nu, nv, 3, 3, seme + 2) * 0.2
    c = lin([0.36, 0.28, 0.2]) * (1 + 0.16 * g)[..., None]; alt = 0.008 * g
    r = np.random.default_rng(seme + 3); UU, VV = np.meshgrid(np.arange(nu), np.arange(nv), indexing="ij")
    if razzolata:                                                            # graffi a tre dita e conche dove le galline razzolano
        h = np.zeros((nu, nv))
        for _ in range(900):
            cu, cv = r.uniform(0, nu), r.uniform(0, nv); a0 = r.uniform(0, 2 * math.pi)
            for dd in (-0.45, 0, 0.45):
                a = a0 + dd; L = r.uniform(8, 18)
                for t in np.linspace(0, 1, 8):
                    iu = int(cu + math.cos(a) * L * t) % nu; iv = int(cv + math.sin(a) * L * t) % nv; h[iu, iv] -= 1
        h = gaussian_filter(h, 1.0, mode="wrap")
        con = np.zeros((nu, nv))
        for _ in range(40):
            cu, cv, rr_ = r.uniform(0, nu), r.uniform(0, nv), r.uniform(20, 45)
            du_ = (UU - cu + nu / 2) % nu - nu / 2; dv_ = (VV - cv + nv / 2) % nv - nv / 2
            con -= smooth(1.0, 0.0, np.hypot(du_, dv_) / rr_)
        alt = alt + 0.004 * h / (np.abs(h).max() + 1e-9) + 0.02 * con
        c = c * (1 + 0.5 * h / (np.abs(h).max() + 1e-9))[..., None] * (1 + 0.15 * con)[..., None]
    d1, d2, k = celle(nu, nv, 1800, seme + 4)                                  # sassolini
    sas = smooth(3.2, 1.2, d1) * (np.random.default_rng(seme + 5).random(1800)[k] < 0.35)
    c = c * (1 - sas[..., None]) + lin([0.55, 0.52, 0.47]) * (0.8 + 0.4 * np.random.default_rng(seme + 6).random(1800)[k])[..., None] * sas[..., None]
    alt = alt + 0.004 * sas
    if fango > 0:
        f = smooth(0.2, 0.9, rumore(nu, nv, 120, 90, seme + 7) + fango - 0.5)
        c = c * (1 - 0.45 * f[..., None]); alt = alt * (1 - 0.7 * f) - 0.01 * f
    if paglia > 0:                                                           # fili di paglia sparsi (anche in trama, oltre ai fili in 3D)
        p = np.zeros((nu, nv))
        for _ in range(int(1400 * paglia)):
            cu, cv, a, L = r.uniform(0, nu), r.uniform(0, nv), r.uniform(0, math.pi), r.uniform(15, 50)
            for t in np.linspace(-0.5, 0.5, 24): p[int(cu + math.cos(a) * L * t) % nu, int(cv + math.sin(a) * L * t) % nv] = 1
        p = np.clip(gaussian_filter(p, 0.6, mode="wrap") * 3, 0, 1)
        c = c * (1 - p[..., None]) + lin([0.72, 0.6, 0.35]) * (0.8 + 0.3 * g[..., None]) * p[..., None]; alt = alt + 0.002 * p
    if sterco > 0:
        d1, _, k = celle(nu, nv, 700, seme + 8)
        s = smooth(4.5, 2.0, d1) * (np.random.default_rng(seme + 9).random(700)[k] < 0.3 * sterco)
        c = c * (1 - s[..., None]) + (lin([0.85, 0.84, 0.8]) * 0.6 + lin([0.3, 0.27, 0.18]) * 0.4) * s[..., None]; alt = alt + 0.003 * s
    if erba > 0:
        e = smooth(0.3, 1.0, rumore(nu, nv, 80, 80, seme + 10) + erba - 0.6) * (0.6 + 0.4 * smooth(-1, 1, rumore(nu, nv, 3, 3, seme + 11)))
        c = c * (1 - e[..., None]) + lin([0.27, 0.36, 0.14]) * (1 + 0.25 * rumore(nu, nv, 2, 2, seme + 12))[..., None] * e[..., None]
    return dict(col=c, alt=alt, tile=tile, ruvido=0.95, forza=1.5)

def t_pietra(seme, mat):
    nu, nv = 256, 256; tile = (0.5, 0.5); ti = lin(np.array(mat["tinte"]))
    g = rumore(nu, nv, 25, 25, seme) * 0.6 + rumore(nu, nv, 4, 4, seme + 1) * 0.4
    a = smooth(-1, 1, rumore(nu, nv, 50, 50, seme + 2))
    c = (ti[0] * (1 - a[..., None]) + ti[-1] * a[..., None]) * (1 + mat.get("grana", 0.12) * 1.5 * g)[..., None]
    lic = smooth(1.6, 2.2, rumore(nu, nv, 8, 8, seme + 3)); c = c * (1 - 0.6 * lic[..., None]) + lin([0.72, 0.72, 0.62]) * 0.6 * lic[..., None]
    return dict(col=c, alt=0.002 * g, tile=tile, ruvido=0.9, forza=1.0)

def t_erba(seme):
    nu, nv = 256, 256; tile = (0.6, 0.6)
    g = rumore(nu, nv, 2, 2, seme) * 0.6 + rumore(nu, nv, 18, 18, seme + 1) * 0.4
    c = lin([0.24, 0.33, 0.12]) * (1 + 0.35 * g)[..., None]
    sec = smooth(0.5, 1.5, rumore(nu, nv, 40, 40, seme + 2)); c = c * (1 - 0.5 * sec[..., None]) + lin([0.52, 0.48, 0.28]) * 0.5 * sec[..., None]
    return dict(col=c, alt=0.01 * g, tile=tile, ruvido=0.95, forza=2.0)

def t_tinta(col, ruvido=0.8):
    """Materiale a tinta unita con un filo di grana (corde, cuoio, ferro…)."""
    nu = nv = 64; g = rumore(nu, nv, 6, 6, 7)
    return dict(col=lin(col) * (1 + 0.08 * g)[..., None], alt=0.0002 * g, tile=(0.1, 0.1), ruvido=ruvido, forza=0.5)

def sporca(t, seme, colore, quanto, macchia=30, verso=None):
    """Aggiunge a una trama macchie di un colore (sterco, fango, muschio). verso='giu' fa colature lungo v (verso v crescente)."""
    nu, nv = t["col"].shape[:2]
    if verso == "giu":
        m = smooth(1.2, 2.4, rumore(nu, nv, 3, 60, seme) * 0.7 + rumore(nu, nv, 8, 8, seme + 1) * 0.5) * quanto
    else:
        m = smooth(0.6, 1.8, rumore(nu, nv, macchia, macchia, seme)) * quanto
    t = dict(t); t["col"] = t["col"] * (1 - m[..., None]) + lin(colore) * m[..., None]; t["alt"] = t["alt"] + 0.0008 * m; return t


# ============================================================================ accumulatore e materiali in Blender
class Lavoro:
    """Raccoglie le maglie per materiale. aggiungi(materiale, V, facce, UV in metri) → alla fine una maglia per materiale."""
    def __init__(self, seme):
        self.mat = {}; self.dati = {}; self.seme = seme

    def materiale(self, nome, trama):
        if nome not in self.mat: self.mat[nome] = trama; self.dati[nome] = []
        return nome

    def aggiungi(self, nome, V, F, UV):
        """V (n,3), F lista di array di indici (quad o tri, anche misti come lista di liste), UV (n,2) in metri (per vertice)."""
        if len(V) == 0: return
        self.dati[nome].append((np.asarray(V, float), F, np.asarray(UV, float)))

    def costruisci(self, prefisso="annesso"):
        import bpy
        oggetti = []
        for nome, pezzi in self.dati.items():
            if not pezzi: continue
            t = self.mat[nome]; Vs, Ls, Ts, UVs = [], [], [], []; off = 0
            for V, F, UV in pezzi:
                Vs.append(V); UVs.append(UV / np.array(t["tile"]))
                if isinstance(F, np.ndarray):
                    Ls.append((F + off).ravel()); Ts.append(np.full(len(F), F.shape[1]))
                else:
                    for f in F: Ls.append(np.asarray(f) + off); Ts.append(np.array([len(f)]))
                off += len(V)
            V = np.concatenate(Vs); L = np.concatenate(Ls).astype(np.int64); T = np.concatenate(Ts).astype(np.int64); UVv = np.concatenate(UVs)
            me = bpy.data.meshes.new(f"{prefisso}_{nome}")
            me.vertices.add(len(V)); me.vertices.foreach_set("co", V.astype(np.float32).ravel())
            me.loops.add(len(L)); me.loops.foreach_set("vertex_index", L)
            me.polygons.add(len(T)); me.polygons.foreach_set("loop_start", np.r_[0, np.cumsum(T)[:-1]]); me.polygons.foreach_set("loop_total", T)
            me.update(calc_edges=True)
            uv = me.uv_layers.new(name="UV"); uv.data.foreach_set("uv", UVv[L].astype(np.float32).ravel())
            me.materials.append(self._mat_blender(nome, t))
            o = bpy.data.objects.new(f"{prefisso}_{nome}", me); bpy.context.scene.collection.objects.link(o)
            me.validate(clean_customdata=False)
            o.data.shade_smooth()
            try:
                mod = o.modifiers.new("spigoli", "SMOOTH_BY_ANGLE")   # Blender ≥4.1: spigoli vivi sopra 40°
            except Exception:
                mod = None
            if mod is None:
                try:
                    bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.shade_smooth_by_angle(angle=math.radians(40)); o.select_set(False)
                except Exception: pass
            oggetti.append(o)
        return oggetti

    def _mat_blender(self, nome, t):
        import bpy
        m = bpy.data.materials.new(nome); m.use_nodes = True; nt = m.node_tree; p = nt.nodes["Principled BSDF"]
        p.inputs["Roughness"].default_value = t.get("ruvido", 0.85); p.inputs["Metallic"].default_value = t.get("metallo", 0.0)
        tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = _img(nome + "_c", srgb(t["col"]), True); nt.links.new(tx.outputs["Color"], p.inputs["Base Color"])
        nu, nv = t["col"].shape[:2]
        nn = normali(t["alt"], (t["tile"][0] / nu, t["tile"][1] / nv), t.get("forza", 1.0))
        tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = _img(nome + "_n", nn, False)
        nm = nt.nodes.new("ShaderNodeNormalMap"); nm.uv_map = "UV"; nm.inputs["Strength"].default_value = 1.0
        nt.links.new(tn.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], p.inputs["Normal"])
        return m

def _img(nome, arr, colore):
    import bpy
    nu, nv = arr.shape[:2]; img = bpy.data.images.new(nome, nu, nv, float_buffer=False)
    if not colore: img.colorspace_settings.name = "Non-Color"
    px = np.concatenate([np.clip(arr, 0, 1), np.ones((nu, nv, 1))], -1).transpose(1, 0, 2)
    img.pixels.foreach_set(px.astype(np.float32).ravel()); img.file_format = "JPEG"; img.pack(); return img


# ============================================================================ primitive
def _cornici(P, su=None):
    """Cornice (tangente, normale, binormale) lungo il percorso a trasporto parallelo; su = verso di partenza della normale."""
    P = np.asarray(P, float); n = len(P)
    T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-12
    s = np.array(su if su is not None else ([0, 0, 1] if abs(T[0][2]) < 0.9 else [1, 0, 0]), float)
    N = np.zeros_like(P); N[0] = s - T[0] * (s @ T[0]); N[0] /= np.linalg.norm(N[0]) + 1e-12
    for i in range(1, n):
        v = N[i - 1] - T[i] * (N[i - 1] @ T[i]); N[i] = v / (np.linalg.norm(v) + 1e-12)
    B = np.cross(T, N); return T, N, B

def estrudi(L, nome, P, profilo, scala=None, su=None, tappi=True, uv_giro=None, uv0=(0.0, 0.0), ruota=0.0):
    """Estrude un profilo 2D (m×2, in metri, chiuso) lungo il percorso P (n×3). scala (n,) o (n,2) per punto.
    UV: u = lungo il contorno del profilo (metri), v = lungo il percorso (metri), più uv0."""
    P = np.asarray(P, float); n = len(P); prof = np.asarray(profilo, float); m = len(prof)
    if ruota: ca, sa = math.cos(ruota), math.sin(ruota); prof = prof @ np.array([[ca, sa], [-sa, ca]])
    T, N, B = _cornici(P, su)
    sc = np.ones((n, 2)) if scala is None else (np.repeat(np.asarray(scala, float)[:, None], 2, 1) if np.ndim(scala) == 1 else np.asarray(scala, float))
    # anello chiuso: si ripete il primo punto del profilo (cucitura delle UV)
    pr = np.vstack([prof, prof[:1]])
    V = P[:, None, :] + (pr[None, :, 0:1] * sc[:, None, 0:1]) * N[:, None, :] + (pr[None, :, 1:2] * sc[:, None, 1:2]) * B[:, None, :]
    lp = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pr, axis=0), axis=1))]
    if uv_giro: lp = lp / lp[-1] * uv_giro
    ll = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    UV = np.stack(np.broadcast_arrays(lp[None, :] + uv0[0], ll[:, None] + uv0[1]), -1)
    idx = np.arange(n * (m + 1)).reshape(n, m + 1)
    F = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4)
    V = V.reshape(-1, 3); UV = UV.reshape(-1, 2); F = [f for f in F]
    if tappi:                                                                # tappi a ventaglio (profili convessi o quasi)
        for i, s in ((0, -1), (n - 1, 1)):
            c = len(V); ce = P[i]; V = np.vstack([V, ce[None], V[idx[i, :m]]])
            UV = np.vstack([UV, [[uv0[0], uv0[1]]], prof * sc[i] + uv0])
            for k in range(m):
                a, b = c + 1 + k, c + 1 + (k + 1) % m
                F.append([c, b, a] if s < 0 else [c, a, b])
    L.aggiungi(nome, V, F, UV)
    return V

def tondo(r, k=8, irr=0.0, seme=0):
    a = np.linspace(0, 2 * math.pi, k, endpoint=False); rr = r * (1 + irr * np.random.default_rng(seme).normal(0, 1, k))
    return np.c_[np.cos(a) * rr, np.sin(a) * rr]

def rettangolo(w, h, smusso=0.004):
    """Sezione di asse o trave w (lungo N) × h (lungo B) con gli spigoli smussati."""
    s = min(smusso, w / 4, h / 4); a, b = w / 2, h / 2
    return np.array([[a, -b + s], [a, b - s], [a - s, b], [-a + s, b], [-a, b - s], [-a, -b + s], [-a + s, -b], [a - s, -b]])

def verga(L, nome, P, r, seme, rastrema=0.35, k=6):
    """Verga o palo tondo lungo P: un po' rastremato verso la punta, con piccoli nodi."""
    P = np.asarray(P, float); n = len(P); t = np.linspace(0, 1, n)
    rg = np.random.default_rng(seme)
    s = (1 - rastrema * t) * (1 + 0.06 * np.sin(t * rg.uniform(8, 20) + rg.uniform(0, 6)))
    return estrudi(L, nome, P, tondo(r, k), scala=s, uv_giro=2 * math.pi * r, uv0=(rg.uniform(0, 1), rg.uniform(0, 3)))

def asse(L, nome, a, b, larga, spessa, su, seme, n=None, insella=0.0, smusso=0.004, storta=0.0):
    """Asse o trave squadrata da a a b; su = verso della faccia larga (normale dello spessore). insella = freccia al centro (m)."""
    a, b = np.asarray(a, float), np.asarray(b, float); Lh = np.linalg.norm(b - a)
    n = n or max(2, int(Lh / 0.12) + 2); t = np.linspace(0, 1, n)[:, None]
    P = a + (b - a) * t
    su = np.asarray(su, float); su = su / np.linalg.norm(su)
    rg = np.random.default_rng(seme)
    P = P - su * insella * 4 * t * (1 - t)
    if storta:
        lat = np.cross(b - a, su); lat /= np.linalg.norm(lat) + 1e-12
        P = P + lat * storta * np.sin(math.pi * t * rg.uniform(0.7, 1.3) + rg.uniform(-0.3, 0.3))
    d = (b - a) / Lh; lat = np.cross(d, su); lat /= np.linalg.norm(lat)
    # profilo: larghezza lungo «lat» (N), spessore lungo «su» (B): la normale di partenza è lat
    return estrudi(L, nome, P, rettangolo(larga, spessa, smusso), su=lat, uv0=(rg.uniform(0, 0.25), rg.uniform(0, 2)))

def foglio(L, nome, nu, nv, posa, uv_metri):
    """Foglio a griglia nu×nv: posa(i, j) → punti (nu,nv,3); uv_metri (nu,nv,2)."""
    P = posa; idx = np.arange(nu * nv).reshape(nu, nv)
    F = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
    L.aggiungi(nome, P.reshape(-1, 3), F, uv_metri.reshape(-1, 2))

def tornio(L, nome, prof_rz, centro, k=24, seme=0, irr=0.0):
    """Solido di rivoluzione dal profilo [(r, z), …] attorno all'asse z passante per centro."""
    pr = np.asarray(prof_rz, float); a = np.linspace(0, 2 * math.pi, k + 1)
    rg = np.random.default_rng(seme); w = 1 + irr * np.sin(a * 3 + rg.uniform(0, 6))
    X = centro[0] + pr[:, 0:1] * np.cos(a)[None] * w[None]; Y = centro[1] + pr[:, 0:1] * np.sin(a)[None] * w[None]
    Z = centro[2] + pr[:, 1:2] * np.ones_like(a)[None]
    s = np.r_[0, np.cumsum(np.hypot(np.diff(pr[:, 0]), np.diff(pr[:, 1])))]
    UV = np.stack(np.broadcast_arrays(a[None] * pr[:, 0:1].mean(), s[:, None]), -1)
    foglio(L, nome, len(pr), k + 1, np.stack([X, Y, Z], -1), UV)

def sasso(L, nome, centro, dim, seme, piatto=0.0, sud=3, squadra=0.0):
    """Sasso: icosfera deformata da rumore a bassa frequenza, schiacciata sotto (si appoggia)."""
    t = (1 + 5 ** 0.5) / 2
    V = np.array([[-1, t, 0], [1, t, 0], [-1, -t, 0], [1, -t, 0], [0, -1, t], [0, 1, t], [0, -1, -t], [0, 1, -t], [t, 0, -1], [t, 0, 1], [-t, 0, -1], [-t, 0, 1]], float)
    F = [[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6], [7, 1, 8], [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]]
    V = list(V / np.linalg.norm(V, axis=1, keepdims=True))
    for _ in range(sud):
        cache = {}; NF = []
        def mid(i, j):
            k_ = (min(i, j), max(i, j))
            if k_ not in cache: m = V[i] + V[j]; V.append(m / np.linalg.norm(m)); cache[k_] = len(V) - 1
            return cache[k_]
        for a, b, c in F:
            ab, bc, ca = mid(a, b), mid(b, c), mid(c, a); NF += [[a, ab, ca], [b, bc, ab], [c, ca, bc], [ab, bc, ca]]
        F = NF
    V = np.array(V); rg = np.random.default_rng(seme)
    if squadra:                                                              # pietra spaccata: facce piane, spigoli smussati (sfera → cubo arrotondato)
        Q = np.sign(V) * np.abs(V) ** (1 - 0.75 * squadra); V = Q / np.abs(Q).max(1, keepdims=True) * (1 - 0.1 * squadra) + V * 0.1 * squadra
    k = rg.normal(0, 1, (6, 3)); fase = rg.uniform(0, 6, 6)
    d = 1 + (1 - 0.6 * squadra) * sum(0.12 / (1 + i * 0.6) * np.sin(V @ k[i] * (1.2 + i * 0.7) + fase[i]) for i in range(6))
    d = d * (1 - 0.25 * np.clip(np.abs(V @ rg.normal(0, 1, 3)) - 0.75, 0, 1) * 4)      # qualche faccia piana
    W = V * d[:, None] * np.asarray(dim) / 2
    if squadra: W = W / np.maximum(np.abs(W).max(0) * 2 / np.asarray(dim), 1e-6)    # riporta le misure a quelle chieste
    if piatto: W[:, 2] = np.where(W[:, 2] < -dim[2] * 0.25, -dim[2] * 0.25 + (W[:, 2] + dim[2] * 0.25) * 0.2, W[:, 2])
    W = W + np.asarray(centro); UV = np.c_[np.arctan2(V[:, 1], V[:, 0]) * dim[0] / 2, V[:, 2] * dim[2] / 2]
    L.aggiungi(nome, W, np.array(F), UV)

def t_testa(seme, mat, stato=1.0):
    """Testa di un tronco tagliato (UV normalizzate 0-1 sul disco): anelli attorno al midollo un po' fuori centro, raggi,
    spacchi radiali da ritiro, corteccia scura sull'orlo; col tempo ingrigisce e annerisce (stato 0-2)."""
    nu = nv = 256; co = mat["colori"]; base, vena, chiaro = lin(co["base"]), lin(co["vena"]), lin(co["chiaro"])
    r = np.random.default_rng(seme); U, V = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv), indexing="ij")
    cx, cy = 0.5 + r.normal(0, 0.04), 0.5 + r.normal(0, 0.04)
    a = np.arctan2(V - cy, U - cx); R = np.hypot(U - cx, V - cy) * 2 * (1 + 0.04 * np.sin(a * 3 + r.uniform(0, 6)))
    an = 0.5 + 0.5 * np.sin(R * r.uniform(55, 80) * 2 * math.pi + 0.6 * rumore(nu, nv, 18, 18, seme + 1))
    c = chiaro * (1 - an[..., None] * 0.55) + vena * (an[..., None] * 0.55)
    c = c * (1 + 0.06 * rumore(nu, nv, 2, 2, seme + 2))[..., None]
    sp = np.zeros((nu, nv))
    for _ in range(int(2 + 3 * stato)):
        a0 = r.uniform(-math.pi, math.pi); w = r.uniform(0.02, 0.04); L0 = r.uniform(0.35, 0.9)
        da = np.abs(np.angle(np.exp(1j * (a - a0)))); sp = np.maximum(sp, smooth(w * (1 - R / 1.0) + 0.005, 0.0, da * R) * (R > 1 - L0) * (R < 0.96))
    c = c * (1 - 0.8 * sp[..., None])
    orlo = smooth(0.86, 0.95, R); c = c * (1 - orlo[..., None]) + lin([0.25, 0.2, 0.15]) * orlo[..., None]
    gr = np.clip(0.25 * stato, 0, 0.55); c = c * (1 - gr) + lin([0.42, 0.41, 0.39]) * gr * (1 + 0.1 * rumore(nu, nv, 6, 6, seme + 3))[..., None]
    return dict(col=c, alt=-0.002 * sp + 0.0005 * an, tile=(1.0, 1.0), ruvido=0.85, forza=1.0)

def t_fango(seme, acqua=0.5):
    """Fango del porcile: terra scura impastata, impronte di zoccoli, pozze lucide (il lucido sta nel colore più scuro e nell'acqua a parte)."""
    nu, nv = 512, 512; tile = (1.5, 1.5); r = np.random.default_rng(seme)
    g = rumore(nu, nv, 30, 30, seme) * 0.6 + rumore(nu, nv, 6, 6, seme + 1) * 0.4
    c = lin([0.25, 0.19, 0.13]) * (1 + 0.18 * g)[..., None]; alt = 0.006 * g
    UU, VV = np.meshgrid(np.arange(nu), np.arange(nv), indexing="ij"); h = np.zeros((nu, nv))
    for _ in range(160):                                                       # impronte di zoccolo: due unghioni affiancati
        cu, cv, a = r.uniform(0, nu), r.uniform(0, nv), r.uniform(0, 2 * math.pi)
        for s in (-1, 1):
            pu, pv = cu + math.cos(a + math.pi / 2) * 5 * s, cv + math.sin(a + math.pi / 2) * 5 * s
            du_ = (UU - pu + nu / 2) % nu - nu / 2; dv_ = (VV - pv + nv / 2) % nv - nv / 2
            x = du_ * math.cos(a) + dv_ * math.sin(a); y = -du_ * math.sin(a) + dv_ * math.cos(a)
            h -= smooth(1.0, 0.6, np.hypot(x / 9, y / 4.5))
    h = np.clip(h, -1, 0); alt = alt + 0.008 * h; c = c * (1 + 0.35 * h)[..., None]
    w = smooth(0.3, 0.8, rumore(nu, nv, 70, 70, seme + 2) + acqua - 0.5); c = c * (1 - 0.35 * w[..., None]); alt = alt * (1 - 0.8 * w)
    return dict(col=c, alt=alt, tile=tile, ruvido=0.55, forza=1.2)
