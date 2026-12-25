# Conifera a regole (25/12), pezzo della libreria di regole. Thread «Creare alberi e cespugli del villaggio».
# Variabili dalla scheda ricerca-reale/schede-variabili/conifera.json (specie, portamento, età, dettagli, addosso,
# al piede, corteccia); numeri e tabelle in regole/conifera.json; geometria comune in vegetali.py.
# Catena: scelte → misure (altezza, diametro, chioma dalla specie, dal portamento e dall'età; piede e inclinazione E111;
# chioma e base misurate su abete rosso, Silva Fennica) → fusto unico (o più fusti per tasso e ginepro) → palchi di rami
# primari lungo il profilo della chioma della specie → rametti secondari (pendenti, piatti, a ciuffi, fitti) → carte di aghi
# disegnati per specie → danni (cima rotta o doppia, rami secchi, morto in piedi: da casi reali) → addosso → al piede.
# Uso: python3 conifera.py SEME CARTELLA   (SCHEDE='{"specie":"larice","stagione":"autunno"}', CONTESTO='{"V-CLI":"montano"}')
#  -> CARTELLA/conifera.blend + conifera.json
import os, sys, json
import numpy as np
QUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, QUI)
from regole import Regole, RICERCA
import vegetali as vg

PEZZO = "conifera"
SUD = np.array([0.0, -1.0, 0.0])      # il sole sta a sud (-y)
VENTO = np.array([1.0, 0.0, 0.0])     # al limite degli alberi i rami restano sottovento (+x)

def _rz(a):
    c, s = np.cos(a), np.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])

def _norm(v): return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)

def stagione_di(forzate, scale):
    st = forzate.get("stagione") or scale.get("V-STG") or "estate"
    for k in ("primavera", "estate", "autunno", "inverno"):
        if str(st).startswith(k): return k
    return "estate"

def scegli(R, sv, forzate, scale):
    """Valori delle variabili della scheda per questo seme, con le coerenze fra le parti."""
    D = R.dati; nc = D["variabili"]["non_costruibili"]; s = {}
    def una(nome, sez, vid, escludi=()):
        if nome in forzate: return forzate[nome]
        return vg.estrai(R.caso("var:" + nome), vg.pesi_variabile(vg.variabile(sv, sez, vid), scale), escludi=tuple(nc.get(nome, [])) + tuple(escludi))
    def piu(nome, sez, vid, nessuno, massimo, p_secondo, escludi=()):
        if nome in forzate: v = forzate[nome]; return list(v) if isinstance(v, list) else [v]
        r = R.caso("var:" + nome); pw = vg.pesi_variabile(vg.variabile(sv, sez, vid), scale)
        out = [vg.estrai(r, pw, escludi=escludi)]
        while len(out) < massimo and r.random() < p_secondo:
            x = vg.estrai(r, pw, escludi=tuple(escludi) + tuple(out) + ((nessuno,) if nessuno else ()))
            if x not in out: out.append(x)
        return [x for x in out if x != nessuno]
    s["specie"] = una("specie", "forma_base", "specie")
    s["portamento"] = una("portamento", "forma_base", "portamento")
    s["età"] = "giovane" if s["portamento"] == "giovane" else una("età", "forma_base", "età", escludi=("giovane",) if s["portamento"] in ("morto_in_piedi",) else ())
    s["stagione"] = stagione_di(forzate, scale)
    morto = s["portamento"] == "morto_in_piedi"
    ed = []
    if s["età"] == "giovane": ed += ["rami_secchi_in_basso", "resina_che_cola", "cima_spezzata_o_doppia", "radici_affioranti"]
    if morto: ed += ["resina_che_cola"]
    if s["specie"] in ("ginepro", "tasso"): ed += ["palchi_regolari_di_rami"]          # niente palchi netti nei fusti multipli
    if s["portamento"] == "isolato_con_rami_fino_a_terra": ed += ["rami_secchi_in_basso"]
    s["dettagli"] = piu("dettagli", "struttura", "dettagli", None, 2, 0.35, escludi=tuple(ed))
    ea = []
    if morto: ea += ["pigne", "aghi_gialli"]
    if s["età"] == "giovane": ea += ["pigne", "licheni_barbuti"]
    if s["specie"] == "larice" and s["stagione"] == "inverno": ea += ["aghi_gialli"]
    s["addosso"] = piu("addosso", "sopra_addosso", "addosso", "niente", 2, 0.35, escludi=tuple(ea))
    ep = ["altre_conifere"] if s["portamento"] == "giovane" else []
    s["al_piede"] = una("al_piede", "attorno", "al_piede", escludi=tuple(ep))
    SP = D["specie"][s["specie"]]; ct = SP.get("corteccia_alta", SP["corteccia"]) if s["specie"] == "pino_silvestre" else SP["corteccia"]
    if s["età"] == "giovane" and s["specie"] in ("abete_rosso", "abete_bianco"): ct = "grigia_liscia"
    s["corteccia"] = forzate.get("corteccia") or ct
    return s

# ------------------------------------------------------------------------------------------------ pezzi piccoli
def _sfera(centri, raggi, sudd=1, assi=None, schiaccia=None):
    import trimesh
    ic = trimesh.creation.icosphere(subdivisions=sudd); v0 = np.array(ic.vertices); f0 = np.array(ic.faces)
    n = len(centri); raggi = np.asarray(raggi, float).reshape(n, -1)
    if raggi.shape[1] == 1: raggi = np.repeat(raggi, 3, 1)
    V = v0[None] * raggi[:, None, :]
    if assi is not None:        # asse lungo (z locale) verso assi[i]
        a = _norm(np.asarray(assi, float)); up = np.where(np.abs(a[:, 2:3]) > 0.9, [[1.0, 0, 0]], [[0, 0, 1.0]])
        x = _norm(np.cross(up, a)); y = np.cross(a, x)
        V = V[..., 0:1] * x[:, None] + V[..., 1:2] * y[:, None] + V[..., 2:3] * a[:, None]
    V = (V + np.asarray(centri)[:, None, :]).reshape(-1, 3)
    F = (np.arange(n)[:, None, None] * len(v0) + f0[None]).reshape(-1, 3); return V, F, len(v0), v0

def _pigne(centri, assi, PG, rng, morte=False):
    """Pigne della specie: squame a spirale (8 e 13 file, come nelle pigne vere), pendule o erette; arilli e bacche lisci."""
    n = len(centri)
    if n == 0: return np.zeros((0, 3)), np.zeros((0, 3), int), np.zeros((0, 3))
    L = PG["lungo_m"] * rng.uniform(0.8, 1.15, n); W = PG["largo_m"] * rng.uniform(0.85, 1.1, n)
    liscia = PG["forma"] in ("arillo", "bacca")
    V, F, nv, v0 = _sfera(centri, np.c_[W / 2, W / 2, L / 2], 2 if not liscia else 1, assi=assi)
    if not liscia:      # squame: rilievo a spirale di fillotassi (8, 13) e punta più stretta
        th = np.arctan2(v0[:, 1], v0[:, 0]); h = v0[:, 2]
        sq = np.maximum(np.cos(8 * th + 6.0 * h * np.pi), np.cos(13 * th - 9.0 * h * np.pi)) * 0.5 + 0.5
        k = (1 + 0.16 * sq) * (1 - 0.25 * np.clip(h, 0, 1) if PG["forma"] in ("pendula", "eretta", "eretta_piccola") else 1)
        C0 = np.repeat(np.asarray(centri), nv, 0); V = C0 + (V - C0) * np.tile(k, n)[:, None]
    c = np.array(PG["colore"]) * rng.uniform(0.8, 1.15, (n, 1))
    if morte: c = c * 0.6 + 0.4 * np.array([0.5, 0.48, 0.45])
    C = np.repeat(c, nv, 0)
    if not liscia: C = C * (0.65 + 0.45 * np.tile(np.clip(np.cos(13 * np.arctan2(v0[:, 1], v0[:, 0])) * 0.5 + 0.5, 0, 1), n))[:, None]
    return V, F, C

def tela_felce(rng, n=2, cella=256, colore=(0.22, 0.4, 0.12)):
    """Fronde di felce (pinnate, pinnule che si accorciano verso la punta), per le carte del sottobosco."""
    from PIL import Image, ImageDraw
    k = 2; C = cella * k; im = Image.new("RGBA", (n * C, n * C), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
    for v in range(n * n):
        ox, oy = (v % n) * C, (v // n) * C; cur = rng.normal(0, 0.08)
        ax = [(0.5 + cur * t * t, 0.02 + 0.95 * t) for t in np.linspace(0, 1, 30)]
        P = lambda x, y: (ox + x * C, oy + (1 - y) * C)
        dr.line([P(*p) for p in ax], fill=(70, 90, 30, 255), width=3 * k)
        for i, (x, y) in enumerate(ax[2:-1]):
            t = i / len(ax); L = 0.34 * np.sin(np.pi * min(1, t * 1.1 + 0.05)) * (1 - 0.6 * t)
            for sg in (-1, 1):
                q = [P(x + sg * L * u, y + 0.08 * L * u + 0.02 * u * u) for u in np.linspace(0, 1, 6)]
                cc = np.clip(np.array(colore) * rng.uniform(0.85, 1.2), 0, 1); col = tuple(int(c * 255) for c in cc) + (255,)
                for a_, b_ in zip(q[:-1], q[1:]): dr.line([a_, b_], fill=col, width=int((7 - 5 * (q.index(a_) / 6)) * k))
    a = np.array(im.resize((n * cella, n * cella), Image.LANCZOS)); a[..., 3] = np.where(a[..., 3] > 110, 255, 0).astype(np.uint8); return a

# ------------------------------------------------------------------------------------------------ albero
def crea(R, s, racc, ox=0.0, oy=0.0, scala_dettaglio=1.0, ground=True, rot_z=0.0):
    """Costruisce una conifera con le scelte s dentro la raccolta racc (spostata di ox, oy). Ritorna il registro delle misure."""
    D = R.dati; SP = D["specie"][s["specie"]]; PT = D["portamento"][s["portamento"]]; ET = D["eta"][s["età"]]; col = D["colori"]
    tag = str(round(ox, 2)) + "_" + str(round(oy, 2))
    rg = R.caso("misure:" + tag); rng = R.caso("forma:" + tag)
    sp, port, eta, det, add, stg = s["specie"], s["portamento"], s["età"], s["dettagli"], s["addosso"], s.get("stagione", "estate")
    morto = port == "morto_in_piedi" or s.get("_morto")
    spoglio = morto or (SP.get("spogliante") and stg == "inverno")
    mis = {}
    # ------------------------------------------------ misure
    if "H_fisso" in PT: H = rg.uniform(*PT["H_fisso"]) * (min(1.0, SP["alto_adulto_m"][1] / 12.0) if SP["alto_adulto_m"][1] < 12 else 1.0)
    else: H = rg.uniform(*SP["alto_adulto_m"]) * rg.uniform(*ET["H_mult"])
    if "H_mult" in PT: H *= rg.uniform(*PT["H_mult"])
    H = max(H, 0.8)
    hsd = SP["H_su_D"]; HsD = rg.triangular(hsd[0], hsd[2], hsd[1]) * PT.get("H_su_D_mult", 1.0)
    Dm = max(H / HsD * ET["D_mult"], 0.025)
    W = H * rg.uniform(*SP["larga_su_H"]) * PT.get("larga_mult", 1.0)
    bc = SP["base_chioma_su_H"]; zb = H * (rg.triangular(bc[0], bc[2], bc[1]) + PT.get("base_add", 0.0))
    if "base_fisso" in PT and bc[0] < 0.4: zb = H * rg.uniform(*PT["base_fisso"])   # i pini restano col fusto nudo anche isolati
    if eta == "giovane": zb *= 0.4
    zb = float(np.clip(zb, 0.05, H * 0.8))
    asim = R.misura("asimmetria_chioma") if "asimmetria" not in PT else rg.uniform(*PT["asimmetria"])
    incl = R.misura("inclinazione_gradi") + (rg.uniform(7, 15) if "tronco_inclinato" in det else 0) + (rg.uniform(4, 12) if sp == "pino_domestico" else 0)
    a_incl = rg.uniform(0, 2 * np.pi)
    if port == "di_margine_sbilanciato" or sp == "pino_domestico": a_incl = np.arctan2(SUD[1], SUD[0]) + rg.normal(0, 0.5)
    dir_incl = np.array([np.cos(a_incl), np.sin(a_incl), 0])
    amp = R.misura("ampiezza_piede") * (0.5 if eta == "giovane" else 1.0) * (1.3 if eta in ("vecchio", "monumentale") else 1.0)
    contorto = PT.get("contorto", 0.0); bandiera = PT.get("bandiera", 0.0)
    mis.update({"alto_m": round(H, 2), "diametro_1_3m": round(Dm, 3), "chioma_larga_m": round(W, 2), "base_chioma_m": round(zb, 2),
                "ampiezza_piede": round(amp, 3), "inclinazione_gradi": round(incl, 1), "asimmetria": round(asim, 3)})
    # cima: rotta o doppia (dettaglio), piatta «a nido» per l'abete bianco vecchio; il morto ha la cima rotta a schegge
    cima = None
    if "cima_spezzata_o_doppia" in det: cima = "spezzata" if rg.random() < 0.5 else "doppia"
    if morto and rg.random() < 0.7: cima = "spezzata"
    a_nido = SP.get("cima_vecchia") == "a_nido" and eta in ("vecchio", "monumentale")
    z_rotta = H * rg.uniform(0.72, 0.9) if cima else H
    if a_nido: z_rotta = min(z_rotta, H * 0.93)
    mis["cima"] = cima or ("a_nido" if a_nido else "intera")
    # ------------------------------------------------ fusti
    nf = int(rg.integers(SP["piu_fusti"][0], SP["piu_fusti"][1] + 1)) if "piu_fusti" in SP and eta != "giovane" else 1
    fusti = []
    for k in range(nf):
        if nf == 1: p0 = np.zeros(3); d_in = dir_incl; inc = incl; Hf = z_rotta
        else:
            a = 2 * np.pi * k / nf + rg.normal(0, 0.4); d_in = np.array([np.cos(a), np.sin(a), 0]); p0 = d_in * Dm * 0.3 / np.sqrt(nf)
            inc = rg.uniform(6, 22); Hf = z_rotta * rg.uniform(0.7, 1.0)
        n_p = max(12, int(Hf / 0.22)); z = np.linspace(-0.25, Hf, n_p)
        ph = rg.uniform(0, 6.28, 4)
        sto = (0.004 + 0.05 * contorto + (0.012 if sp in ("pino_silvestre", "pino_domestico") else 0)) * H
        off = np.c_[np.sin(z / H * 3.1 + ph[0]) + 0.5 * np.sin(z / H * 7.3 + ph[1]), np.sin(z / H * 2.7 + ph[2]) + 0.5 * np.sin(z / H * 6.1 + ph[3])] * sto * np.clip(z / max(H, 1), 0, 1)[:, None]
        curva = np.tan(np.radians(inc)) * np.maximum(z, 0) * (1 - 0.35 * np.clip(z / max(Hf, 0.1), 0, 1) if sp != "pino_domestico" else 1 + 0.3 * np.clip(z / Hf, 0, 1))
        pts = np.c_[p0[0] + d_in[0] * curva + off[:, 0], p0[1] + d_in[1] * curva + off[:, 1], z]
        Dk = Dm / np.sqrt(nf) * 1.1
        prof = Dk / 2 * np.clip((H - np.maximum(z, 0)) / max(H - min(1.3, H * 0.3), 0.1), 0.02, 1.4) ** 0.85
        prof = np.maximum(prof, 0.004)
        fusti.append({"P": pts, "r": prof, "D": Dk, "H": Hf})
    def sul_fusto(f, zq):
        P, r = f["P"], f["r"]; i = int(np.clip(np.searchsorted(P[:, 2], zq), 1, len(P) - 1))
        t = (zq - P[i - 1, 2]) / max(P[i, 2] - P[i - 1, 2], 1e-6); return P[i - 1] + (P[i] - P[i - 1]) * t, r[i - 1] + (r[i] - r[i - 1]) * t
    # cima doppia: un ramo del palco sotto la rottura si raddrizza e diventa una seconda cima
    if cima == "doppia":
        f0 = fusti[0]; base, rb = sul_fusto(f0, z_rotta - rg.uniform(0.3, 0.9))
        for kk in range(int(rg.integers(1, 3))):
            a = rg.uniform(0, 2 * np.pi); d = np.array([np.cos(a), np.sin(a), 0]); Lc = (H - z_rotta) * rg.uniform(0.8, 1.15) + 0.5
            t = np.linspace(0, 1, 14); pts = base + d[None] * (0.35 * np.sin(t * np.pi / 2) * min(Lc, 2))[:, None] + np.c_[0 * t, 0 * t, t * Lc]
            fusti.append({"P": pts, "r": np.maximum(rb * 0.75 * (1 - t) ** 0.85, 0.004), "D": rb * 1.5, "H": pts[-1, 2], "doppia": True})
    # ------------------------------------------------ profilo della chioma (raggio dei rami primari all'altezza relativa h)
    Rmax = W / 2; forma = SP["forma"]
    def raggio(h):
        h = np.clip(h, 0, 1)
        if forma in ("conica_pendula", "conica_piatta", "conica_rada"):
            r_ = (1 - h) ** 0.92 * (1 - 0.18 * np.clip((0.1 - h) / 0.1, 0, 1))
            if a_nido: r_ = np.maximum(r_, 0.28 * (1 - np.clip((h - 0.97) / 0.03, 0, 1)))
            return Rmax * r_
        if forma == "colonna": return Rmax * np.sqrt(np.clip(1 - h ** 2.6, 0, 1)) * (0.75 + 0.25 * np.clip(h * 3, 0, 1))
        if forma == "pino": return Rmax * np.sqrt(np.clip(1 - ((h - 0.42) / 0.62) ** 2, 0, 1))
        if forma == "ombrello": return Rmax * np.clip(1 - h, 0, 1) ** 0.3
        if forma == "tasso": return Rmax * np.sqrt(np.clip(1 - ((h - 0.38) / 0.64) ** 2, 0, 1))
        if forma == "ginepro": return Rmax * (0.45 + 0.55 * np.sin(np.pi * np.clip(h * 0.85 + 0.1, 0, 1))) * (1 - h ** 3)
        return Rmax * (1 - h)
    # ------------------------------------------------ palchi e rami primari
    passo = rg.uniform(*SP["palco_m"]) * float(np.clip(H / 15, 0.3, 1.0)); regolari = "palchi_regolari_di_rami" in det
    nr = SP["rami_per_palco"]; rami = []
    for fi, f in enumerate(fusti):
        z0 = zb if not f.get("doppia") else f["P"][0, 2] + 0.2
        zz = np.arange(z0, f["H"] - passo * 0.4, passo)
        if not regolari: zz = zz + rg.uniform(-0.3, 0.3, len(zz)) * passo
        for zi, zq in enumerate(zz):
            n_ = int(rg.integers(nr[0], nr[1] + 1)); n_ = max(2, int(round(n_ / np.sqrt(len(fusti))))); a0 = rg.uniform(0, 2 * np.pi)
            extra = 0 if regolari else int(rg.random() < 0.5)
            for j in range(n_ + extra):
                az = a0 + 2 * np.pi * j / n_ + rg.normal(0, 0.08 if regolari else 0.45)
                zj = zq + (0 if j < n_ else passo * rg.uniform(0.3, 0.7))
                rami.append((fi, zj, az))
    mis["palchi"] = int(len(rami) / max(1, np.mean(nr)))
    BR = []      # rami primari: punti, raggi, vivo, h relativa
    for fi, zq, az in rami:
        f = fusti[fi]; base, rt = sul_fusto(f, zq)
        hrel = (zq - zb) / max(H - zb, 0.1) if not f.get("doppia") else 0.75 + 0.25 * (zq - f["P"][0, 2]) / max(f["H"] - f["P"][0, 2], 0.1)
        d = np.array([np.cos(az), np.sin(az), 0])
        Rl = raggio(hrel) * rg.uniform(0.82, 1.12) * (1 + asim * float(d @ SUD)) * (1 / np.sqrt(nf) if nf > 1 else 1)
        if bandiera:
            sotto = (float(d @ VENTO) + 1) / 2
            if rg.random() > 0.15 + 0.85 * sotto ** 1.5: continue
            Rl *= 0.25 + 0.75 * sotto
        if Rl < 0.12: Rl = 0.12 * rg.uniform(0.7, 1.3)
        if forma == "pino" or forma == "ombrello": Rl *= rg.uniform(0.7, 1.15)
        a0 = np.radians(SP["angolo_base_gradi"] + (SP["angolo_cima_gradi"] - SP["angolo_base_gradi"]) * np.clip(hrel, 0, 1))
        t = np.linspace(0, 1, max(5, int(Rl / 0.18) + 3))
        if forma == "ombrello":       # sale dritto e si apre in alto: la punta arriva sotto la volta piatta
            z_t = H * (1 - 0.12 * (Rl / max(Rmax, 0.1)) ** 2) - zq; rise = z_t * (1 - (1 - t) ** 2.2)
        else:
            rise = Rl * t * np.tan(a0) - SP["piega"] * Rl * t ** 2 * 0.55 + SP["punta_su"] * Rl * 0.3 * np.clip((t - 0.6) / 0.4, 0, 1) ** 2
        g_ = np.cumsum(rng.normal(0, 1, (len(t), 3)), 0); g_ -= g_[:1]; g_ /= np.sqrt(np.arange(1, len(t) + 1))[:, None] ** 0 * max(1.0, np.sqrt(len(t)))
        from scipy.ndimage import gaussian_filter1d
        g_ = gaussian_filter1d(g_, max(1.0, len(t) / 8), axis=0, mode="nearest")      # serpeggiare dolce (passeggiata smussata): mai a zig-zag
        wob = g_ * (0.01 + 0.05 * (forma in ("pino", "ombrello", "tasso")) + 0.08 * contorto) * 2.2 * Rl * t[:, None]
        pts = base + d[None] * (rt * 0.6 + Rl * t)[:, None] + np.c_[0 * t, 0 * t, rise] + wob * [1, 1, 0.5]
        rb = float(np.clip(0.004 + 0.0075 * Rl + 0.05 * rt, 0.004, rt * 0.35 + 0.003))
        rr = np.maximum(rb * (1 - t) ** 0.9, 0.0025)
        vivo = zq >= zb - 0.05 and not morto
        BR.append({"P": pts, "r": rr, "vivo": vivo, "h": hrel, "d": d, "R": Rl, "secco": False})
    # rami secchi sotto la chioma (dettaglio, e sempre qualcuno nel bosco fitto): moncherini grigi spezzati
    if ("rami_secchi_in_basso" in det or port == "di_bosco_fitto") and zb > 1.0 and not bandiera:
        f = fusti[0]; quanti = int((zb - 0.6) / passo * (3.0 if "rami_secchi_in_basso" in det else 0.7))
        for _ in range(quanti):
            zq = rg.uniform(0.6, zb); base, rt = sul_fusto(f, zq); az = rg.uniform(0, 2 * np.pi); d = np.array([np.cos(az), np.sin(az), 0])
            Ls = rg.uniform(0.1, 0.9) * (1.6 if "rami_secchi_in_basso" in det else 0.6) * min(1, H / 15); t = np.linspace(0, 1, 5)
            a0 = np.radians(SP["angolo_base_gradi"] - 8)
            pts = base + d[None] * (rt * 0.6 + Ls * t)[:, None] + np.c_[0 * t, 0 * t, Ls * t * np.tan(a0) - 0.1 * Ls * t * t]
            rb = float(np.clip(0.004 + 0.012 * Ls + 0.05 * rt, 0.004, rt * 0.4))
            BR.append({"P": pts, "r": np.maximum(rb * (1 - 0.7 * t), 0.002), "vivo": False, "h": -0.1, "d": d, "R": Ls, "secco": True})
    # morto in piedi: rami spezzati a lunghezze diverse (foto 2115d595, 273ee07e)
    if morto:
        for b in BR:
            if b["secco"]: continue
            if rg.random() < 0.35: b["tolto"] = True; continue
            m = max(3, int(len(b["P"]) * rg.uniform(0.15, 0.65))); b["P"] = b["P"][:m]; b["r"] = b["r"][:m]; b["secco"] = True; b["rotto"] = True
        BR = [b for b in BR if not b.get("tolto")]
    # ------------------------------------------------ corteccia: tele per tipo, fusto spezzato in basso/alto per il pino silvestre
    COR = D["corteccia"]; TM = COR["tela_m"]
    vecchiezza = {"giovane": 0.3, "adulto": 0.65, "vecchio": 0.9, "monumentale": 1.0}[eta]
    def tela_di(nome_tipo, colore, chiave):
        T = COR["tipi"][nome_tipo]; base_col = np.array(colore)
        if morto: base_col = base_col * 0.5 + np.array(col["legno_grigio"]) * 0.5
        h, rgba = vg.tela_corteccia(R.caso("tela:" + chiave), T["tela"], base_col * 1.15, T["largo_m"], T["allungato"], metri=TM, px=COR["tela_px"],
                                   lichene=max(0.0, vecchiezza - 0.45) * (0.0 if morto else 1.0))
        return {"h": h, "rgba": rgba, "T": T, "col": base_col}
    tipo_b = s["corteccia"] if sp != "pino_silvestre" else SP["corteccia"]
    if eta == "giovane" and sp in ("abete_rosso", "abete_bianco"): tipo_b = "grigia_liscia"
    tele = {"basso": tela_di(tipo_b, SP["corteccia_colore"], "basso")}
    z_alta = H * rg.uniform(0.4, 0.55) if sp == "pino_silvestre" else None
    if z_alta is not None or (sp == "pino_silvestre" and eta == "giovane"):
        tele["alto"] = tela_di(SP["corteccia_alta"], SP["corteccia_alta_colore"], "alto")
        if eta == "giovane": z_alta = 0.3
    mats = {k: "corteccia:" + sp + ":" + k + ":" + tag for k in tele}
    for k, m in mats.items(): racc.tele[m] = tele[k]["rgba"]
    GEO = {k: ([], [], [], [], [0]) for k in tele}
    rn_col = vg.Rumore(rng, np.array([-W, -W, -1.0]), np.array([W, W, H + 1.0]), 0.6)
    def tubo_corteccia(pts, rr, chiave, al_suolo=False, dettaglio=True, chiudi=True, punta_rotta=False, ci=0, ramo=False):
        Tb = tele[chiave]; T = Tb["T"]; r0 = float(rr.max())
        if ramo: lati = int(np.clip(round(4 + 70 * r0), 4, 9))
        elif r0 > 0.05: lati = int(np.clip(2 * np.pi * r0 / COR["lato_m"], 12, 110))
        elif r0 > 0.006: lati = int(np.clip(round(5 + 110 * r0), 5, 12))
        else: lati = 3
        lati = max(3, int(lati * min(1.0, 0.5 + 0.5 * scala_dettaglio)))
        passo_a = COR["passo_anello_m"] * (1.0 if pts[0, 2] < 3.4 else 2.8) if (r0 > 0.05 and not ramo) else float(np.clip(r0 * 6, 0.12, 0.4))
        passo_a /= min(1.0, 0.5 + 0.5 * scala_dettaglio)
        tb = vg.tubo(pts, rr, lati, passo_a, chiudi=chiudi)
        C = tb["C"]; R_ = tb["R"]; th = tb["th"]; M = len(C); L = len(th); k_ = np.ones((M, L))
        if al_suolo:
            z = C[:, 2]; Dk = rr.max() * 2
            k_ *= vg.piede(np.maximum(z, 0), Dk, amp)[:, None]
            lob = np.interp(np.maximum(z, 0) / max(Dk, 0.05), *vg.CURVA_PIEDE) * amp * 0.3
            k_ *= 1 + lob[:, None] * np.maximum(np.cos(3 * th[None, :] + ci + 0.4 * np.sin(2 * th[None, :])), -0.3)
        rip = max(1, int(round(2 * np.pi * r0 * 1.15 / TM)))
        U = np.repeat(th[None, :] / (2 * np.pi) * rip + ci * 0.37, M, 0); Vv = np.repeat(tb["s"][:, None], L, 1) / TM + ci * 0.61
        if dettaglio and r0 > 0.03:
            hh = vg.campiona(Tb["h"], U.ravel(), Vv.ravel()).reshape(M, L)
            k_ *= 1 + (hh - 1) * T["profondo_m"] * vecchiezza * min(1.0, r0 / 0.2) / np.maximum(R_[:, None] * k_, 0.02)
        else: hh = np.ones((M, L))
        V, Fc = vg.tubo_maglia(tb, k_); Vr = V[: M * L]
        cc = np.ones((M * L, 3)) * (1 + 0.07 * rn_col(Vr))[:, None]
        if r0 < 0.015: cc *= 0.8
        if "muschio_al_piede" in add and al_suolo:      # muschio sul lato a nord (+y), nei solchi prima
            ny = np.sin(th)[None, :].repeat(M, 0).ravel()
            w = np.clip((ny * 0.7 + 0.45) * np.clip(1 - Vr[:, 2] / (0.7 + Dm * 1.5), 0, 1) * 1.6 - 0.25 + 0.25 * (1 - hh.ravel()), 0, 1)
            cc = cc * (1 - w[:, None]) + np.array(col["muschio"]) / np.maximum(Tb["col"] * 1.15, 0.05) * w[:, None]
        if morto and r0 > 0.02:       # corteccia caduta a pezze, sotto legno grigio
            pz = vg.Rumore(rng, Vr.min(0) - 1, Vr.max(0) + 1, 0.9)(Vr) > 0.25
            cc = np.where(pz[:, None], np.array(col["legno_grigio"]) / np.maximum(Tb["col"] * 1.15, 0.05) * 0.9, cc)
        cc *= (0.68 + 0.32 * np.clip(Vr[:, 2] / 0.35, 0, 1))[:, None]
        UV = np.c_[U.ravel(), Vv.ravel()]
        if len(V) > M * L: cc = np.vstack([cc, np.array(col["legno"]) / np.maximum(Tb["col"] * 1.15, 0.05) * 0.8]); UV = np.vstack([UV, [[0.5, 0.5]]])
        if punta_rotta and chiudi:     # punta spezzata a schegge, legno chiaro
            Tt = tb["T"][-1]; sp_ = rng.uniform(0, 1, L) ** 2 * R_[-1] * rg.uniform(1.5, 4.0); sp_[-1] = sp_[0]; sel = np.arange(L) + (M - 1) * L
            V[sel] += Tt[None, :] * sp_[:, None] - (V[sel] - C[-1]) * (sp_ / (sp_.max() + 1e-9) * 0.6)[:, None]; V[-1] = C[-1] + Tt * sp_.mean() * 0.5
            lc = np.array(col["legno"]) / np.maximum(Tb["col"] * 1.15, 0.05); cc[sel] = lc * rng.uniform(0.8, 1.1, (L, 1)); cc[-1] = lc * 0.7
        g = GEO[chiave]; g[0].append(V); g[1].append(Fc + g[4][0]); g[2].append(np.clip(cc, 0, 1.4)); g[3].append(UV); g[4][0] += len(V)
        return tb
    for fi, f in enumerate(fusti):
        P, r = f["P"], f["r"]; rotta = (cima == "spezzata" and fi == 0) or (morto and fi == 0)
        if z_alta is not None and f["H"] > z_alta + 0.5 and not f.get("doppia"):
            i = int(np.searchsorted(P[:, 2], z_alta)); tubo_corteccia(P[: i + 1], r[: i + 1], "basso", al_suolo=fi < nf, chiudi=False, ci=fi)
            tubo_corteccia(P[i:], r[i:], "alto", punta_rotta=rotta, ci=fi + 3)
        else:
            alto_k = "alto" if (f.get("doppia") and "alto" in tele) else "basso"
            for a_, b_ in ((0, None),):
                i = int(np.searchsorted(P[:, 2], 3.5)) if f["H"] > 5 and not f.get("doppia") else 0
                if i > 3: tubo_corteccia(P[: i + 1], r[: i + 1], alto_k, al_suolo=fi < nf and not f.get("doppia"), chiudi=False, ci=fi); tubo_corteccia(P[i:], r[i:], alto_k, punta_rotta=rotta, ci=fi + 5)
                else: tubo_corteccia(P, r, alto_k, al_suolo=fi < nf and not f.get("doppia"), punta_rotta=rotta, ci=fi)
    for bi, b in enumerate(BR):
        ch = "alto" if ("alto" in tele and b["P"][0, 2] > (z_alta or 0)) else "basso"
        tubo_corteccia(b["P"], b["r"], ch, dettaglio=False, ramo=True, punta_rotta=b.get("rotto", False) or (b["secco"] and rng.random() < 0.6), ci=bi % 7)
    # ------------------------------------------------ rametti secondari e carte di aghi
    sec_tipo = SP["secondari"]; CT = D["carte"]; nvar = CT["varianti_lato"]
    Lc0 = SP["carta_m"] * float(np.clip(H / 12, 0.45, 2.2))
    tw_V, tw_F, n_tw = [], [], 0          # rametti secondari: tubi a 3 lati
    cb, ca, cn, cl, ch_ = [], [], [], [], []      # carte: base, asse, normale, lunghezza, altezza relativa (per l'ombra)
    for b in BR:
        P, rr = b["P"], b["r"]; seg = np.diff(P, axis=0); lseg = np.linalg.norm(seg, axis=1); cum = np.r_[0, np.cumsum(lseg)]; Lb = cum[-1]
        if Lb < 0.05: continue
        def at(u):
            d_ = u * Lb; i = int(np.clip(np.searchsorted(cum, d_) - 1, 0, len(seg) - 1)); t = (d_ - cum[i]) / max(lseg[i], 1e-6)
            return P[i] + seg[i] * t, seg[i] / max(lseg[i], 1e-6), rr[i]
        if b["secco"]:      # pochi stecchi secchi corti sui rami morti
            for u in rng.uniform(0.2, 0.9, int(Lb * 3 * rng.random())):
                p, d, _ = at(u); lat = _norm(np.cross(d, [0, 0, 1.0])) * (1 if rng.random() < 0.5 else -1)
                q = np.array([p, p + _norm(d + lat) * rng.uniform(0.05, 0.25) * min(1, Lb)])
                tb = vg.tubo(q, np.array([0.004, 0.0015]), 3, 0.5, chiudi=True); V, F = vg.tubo_maglia(tb, 1.0); tw_V.append(V); tw_F.append(F + n_tw); n_tw += len(V)
            continue
        if not b["vivo"]: continue
        sp_m = rng.uniform(0.12, 0.24) * float(np.clip(H / 20, 0.45, 1.0)) * (1.15 if sec_tipo == "ciuffi" else 1.0)
        us = np.arange((0.32 if sec_tipo == "ciuffi" else 0.12) + rng.uniform(0, 0.05), 0.97, sp_m / Lb)    # pini: rami nudi dentro, aghi solo sui getti degli ultimi anni
        for k_i, u in enumerate(us):
            p, d, rbr = at(u); up = np.array([0, 0, 1.0]); lat = _norm(np.cross(d, up)); sg = 1 if k_i % 2 else -1
            Ls = float(np.clip((0.18 + 0.5 * (1 - u)) * b["R"] * 0.5, 0.1, 1.3)) * rng.uniform(0.75, 1.2)
            if sec_tipo == "pendenti": dd = _norm(d * 0.55 + lat * sg * 0.65 + up * rng.uniform(-0.9, -0.3)); nrm = _norm(up * 0.3 - d * 0.2 + rng.normal(0, 0.6, 3))
            elif sec_tipo == "piatti": dd = _norm(d * 0.5 + lat * sg * 0.85 + up * rng.normal(0, 0.06)); nrm = _norm(up + rng.normal(0, 0.55, 3))
            elif sec_tipo == "fitti": dd = _norm(d * 0.35 + lat * sg * 0.5 + up * rng.uniform(0.6, 1.1)); nrm = _norm(rng.normal(0, 1, 3) + lat * sg)
            else: dd = _norm(d * 0.6 + lat * sg * 0.6 + up * rng.uniform(0.1, 0.5)); nrm = _norm(up * 0.5 + rng.normal(0, 0.7, 3))
            q = np.array([p, p + dd * Ls * 0.5 + np.array([0, 0, -0.04 * Ls]), p + dd * Ls + np.array([0, 0, -0.1 * Ls * (sec_tipo == "pendenti")])])
            if Ls > 0.3 and scala_dettaglio > 0.6 and rng.random() < 0.6:
                tb = vg.tubo(q, np.array([min(rbr * 0.5, 0.008), 0.004, 0.0015]), 3, 0.6, chiudi=True); V, F = vg.tubo_maglia(tb, 1.0); tw_V.append(V); tw_F.append(F + n_tw); n_tw += len(V)
            if sec_tipo == "ciuffi":      # pini: un pennello di aghi in punta a ogni getto (carte a stella attorno al getto che si alza)
                gx = _norm(dd + up * rng.uniform(0.5, 1.1)); e1 = _norm(np.cross(gx, lat)); e2 = np.cross(gx, e1); m_ = int(rng.integers(4, 7))
                for c_ in range(m_):
                    ang_ = c_ / m_ * 2 * np.pi + rng.uniform(0, 0.6); ax = _norm(gx + (e1 * np.cos(ang_) + e2 * np.sin(ang_)) * rng.uniform(0.55, 0.95))
                    cb.append(q[-1] - gx * Lc0 * 0.15); ca.append(ax); cn.append(_norm(np.cross(ax, e1 * np.cos(ang_ + 1.57) + e2 * np.sin(ang_ + 1.57))))
                    cl.append(Lc0 * rng.uniform(0.8, 1.1)); ch_.append(b["h"])
            else:
                nc_ = max(2, int(round(Ls * CT["per_metro"] * 1.3 * (1.8 if sec_tipo == "fitti" else 1.0))))
                for c_ in range(nc_):
                    w_ = (c_ + rng.uniform(0.1, 0.6)) / nc_; cb.append(q[0] + (q[-1] - q[0]) * w_ * 0.8); ax = _norm(dd + rng.normal(0, 0.2, 3)); ca.append(ax)
                    cn.append(nrm); cl.append(Lc0 * rng.uniform(0.75, 1.15)); ch_.append(b["h"])
        # carte lungo il ramo primario stesso (la parte esterna è la più fitta: i getti degli ultimi anni)
        for u in (np.arange(0.3 + rng.uniform(0, 0.1), 0.98, max(0.25, Lc0 * 0.45) / Lb) if sec_tipo != "ciuffi" else []):
            p, d, _ = at(u); ax = _norm(d + rng.normal(0, 0.25, 3)); cb.append(p - ax * Lc0 * 0.3); ca.append(ax)
            cn.append(_norm(np.array([0, 0, 1.0]) + rng.normal(0, 0.6, 3))); cl.append(Lc0 * rng.uniform(0.8, 1.15)); ch_.append(b["h"])
        # punta del ramo primario: getti dell'anno
        p, d, _ = at(1.0)
        for c_ in range(int(rng.integers(1, 3))):
            ax = _norm(d + rng.normal(0, 0.25, 3) + [0, 0, 0.1]); cb.append(p - ax * Lc0 * 0.25); ca.append(ax); cn.append(_norm(np.array([0, 0, 1.0]) + rng.normal(0, 0.4, 3)))
            cl.append(Lc0 * rng.uniform(0.8, 1.1)); ch_.append(b["h"])
    # getto di cima: carte attorno alla punta di ogni fusto vivo
    if not morto:
        for f in fusti:
            if cima == "spezzata" and not f.get("doppia") and f is fusti[0]: continue
            top = f["P"][-1]
            for c_ in range(int(rng.integers(4, 7))):
                ax = _norm(np.array([0, 0, 1.0]) + rng.normal(0, 0.35, 3)); cb.append(top - ax * Lc0 * rng.uniform(0.3, 1.0)); ca.append(ax)
                a = rng.uniform(0, 6.28); cn.append(np.array([np.cos(a), np.sin(a), 0])); cl.append(Lc0 * rng.uniform(0.6, 0.9)); ch_.append(1.0)
    if tw_V:
        V = np.vstack(tw_V); C = np.tile(np.array(SP["corteccia_colore"]) * 0.75, (len(V), 1)) if not morto else np.tile(np.array(col["legno_grigio"]) * 0.85, (len(V), 1))
        racc.aggiungi("rametti:" + sp + ":" + tag, V @ _rz(rot_z).T + [ox, oy, 0], np.vstack(tw_F), C)
    n_carte = 0
    if cb and not morto:
        cb, ca, cn, cl, ch_ = map(np.array, (cb, ca, cn, cl, ch_))
        if len(cb) > CT["massimo"]:
            sel = rng.choice(len(cb), CT["massimo"], replace=False); cb, ca, cn, cl, ch_ = cb[sel], ca[sel], cn[sel], cl[sel], ch_[sel]
        n_carte = len(cb)
        base_c = np.array(SP["colore"]); nuovo = np.array(SP.get("colore_nuovo", base_c))
        if sp == "larice" and (stg == "autunno" or "aghi_gialli" in add): base_c = np.array(SP["colore_autunno"])
        palt = [base_c * f for f in (0.85, 1.0, 1.12)]
        if stg == "primavera" and not SP.get("spogliante"): palt += [base_c * 0.6 + nuovo * 0.4]
        tela = vg.tela_aghi(R.caso("tela_aghi"), SP["aghi"], palt, np.array(SP["corteccia_colore"]) * 0.7, n=nvar, cella=CT["cella_px"],
                            spoglio=bool(spoglio), punte_chiare=nuovo if stg == "primavera" else None)
        mat = "aghi:" + sp + ":" + tag; racc.tele[mat] = tela
        Vc, Fc, UVc = vg.carte(cb, ca, cn, cl, np.full(len(cb), CT["larga_su_lunga"]), rng.integers(0, nvar * nvar, len(cb)), n=nvar, piega=0.25)
        # ombra: dentro e in basso più scuro, fuori e in cima più chiaro (luce che non entra nella chioma fitta)
        dist = np.linalg.norm(cb[:, :2] - fusti[0]["P"][np.clip(np.searchsorted(fusti[0]["P"][:, 2], cb[:, 2]), 0, len(fusti[0]["P"]) - 1), :2], axis=1)
        rloc = np.maximum(raggio(np.clip((cb[:, 2] - zb) / max(H - zb, 0.1), 0, 1)), 0.2)
        ombra = 0.55 + 0.45 * np.clip(dist / rloc, 0, 1.1) ** 0.8 + 0.15 * np.clip(ch_, 0, 1) + 0.12 * np.clip(-(cb[:, :2] @ SUD[:2]) * -1 / max(Rmax, 0.3), -1, 1)
        tinta = np.repeat(ombra * rng.uniform(0.88, 1.1, len(cb)), 6)[:, None] * np.ones(3)
        if "aghi_gialli" in add and sp != "larice":     # bostrico: chiome che virano al rosso-bruno a chiazze, dall'alto
            zona = vg.Rumore(rng, np.array([-W, -W, 0.0]), np.array([W, W, H]), 0.25)(cb) + np.clip(ch_, 0, 1) * 0.8 > 0.75
            cc = np.where(zona[:, None], (np.array(col["aghi_secchi"]) if rng.random() < 0.5 else np.array(col["aghi_gialli"])) / np.maximum(base_c, 0.05), 1.0)
            tinta = tinta * np.repeat(cc, 6, 0); mis["aghi_ingialliti"] = round(float(zona.mean()), 2)
        base_idx = np.arange(len(Vc)) % 6 < 3; tinta[base_idx] *= 0.85
        racc.aggiungi(mat, Vc @ _rz(rot_z).T + [ox, oy, 0], Fc, np.clip(tinta, 0, 3.0), UVc)
    mis["carte_aghi"] = int(n_carte)
    for k, g in GEO.items():
        if g[0]: racc.aggiungi(mats[k], np.vstack(g[0]) @ _rz(rot_z).T + [ox, oy, 0], np.vstack(g[1]), np.vstack(g[2]), np.vstack(g[3]))
    mis["triangoli_rami"] = int(sum(len(f) for g in GEO.values() for f in g[1]))
    # ------------------------------------------------ addosso
    vivi = [b for b in BR if b["vivo"]]
    if "pigne" in add and SP.get("pigne") and vivi:
        PG = SP["pigne"]; quante = int({"adulto": 50, "vecchio": 110, "monumentale": 150}.get(eta, 15) * (0.3 if PG["forma"] in ("arillo", "bacca", "galbulo") else 1) * rg.uniform(0.6, 1.3))
        if PG["forma"] in ("arillo", "bacca"): quante *= 6
        cand = [b for b in vivi if (b["h"] > 0.7 if PG["dove"] == "cima" else True)] or vivi
        cen, ax = [], []
        for _ in range(quante):
            b = cand[int(rng.integers(len(cand)))]; u = rng.uniform(0.5, 0.98) if PG["dove"] != "rami" else rng.uniform(0.2, 0.95)
            i = min(int(u * (len(b["P"]) - 1)), len(b["P"]) - 2); p = b["P"][i] + (b["P"][i + 1] - b["P"][i]) * rng.random()
            if PG["forma"] == "pendula": a_ = np.array([0, 0, -1.0]) + rng.normal(0, 0.15, 3); p = p - [0, 0, PG["lungo_m"] * 0.5]
            elif PG["forma"] in ("eretta", "eretta_piccola"): a_ = np.array([0, 0, 1.0]) + rng.normal(0, 0.1, 3); p = p + [0, 0, PG["lungo_m"] * 0.5]
            else: a_ = np.r_[b["d"][:2], -0.5] + rng.normal(0, 0.3, 3); p = p + rng.normal(0, 0.04, 3)
            cen.append(p); ax.append(a_)
        V, F, C = _pigne(np.array(cen), np.array(ax), PG, rng)
        racc.aggiungi("pigne" if PG["forma"] not in ("arillo", "bacca") else "bacche", V @ _rz(rot_z).T + [ox, oy, 0], F, C)
        mis["pigne"] = int(quante)
    if "licheni_barbuti" in add and BR:      # barba di bosco (Usnea): ciuffi di fili grigio-verdi appesi ai rami bassi e medi
        VV, FF, CC, n = [], [], [], 0
        cand = [b for b in BR if b["h"] < 0.6] or BR
        for _ in range(int(rg.integers(25, 90) * min(1.0, H / 12))):
            b = cand[int(rng.integers(len(cand)))]; i = int(rng.integers(len(b["P"]))); p0 = b["P"][i]
            for _f in range(int(rng.integers(5, 12))):
                L = rng.uniform(0.08, 0.35); w = rng.uniform(0.006, 0.014); a = rng.uniform(0, 6.28); dx = np.array([np.cos(a), np.sin(a), 0]) * w
                zz = np.linspace(0, -L, 4); sw = rng.normal(0, 0.02, (4, 2)).cumsum(0)
                base = p0 + rng.normal(0, 0.03, 3); line = base + np.c_[sw, zz]
                V = np.vstack([line - dx, line + dx]); F = np.array([[i, i + 1, i + 5] for i in range(3)] + [[i, i + 5, i + 4] for i in range(3)]) + n
                VV.append(V); FF.append(F); CC.append(np.tile(np.array(col["licheni"]) * rng.uniform(0.85, 1.1), (8, 1))); n += 8
        racc.aggiungi("licheni", np.vstack(VV) @ _rz(rot_z).T + [ox, oy, 0], np.vstack(FF), np.vstack(CC))
    if "resina_che_cola" in det:     # colate di resina dalle ferite: ambra fresca o bianca e polverosa se vecchia
        cen, rad, cc = [], [], []
        for _ in range(int(rg.integers(3, 10))):
            zq = rg.uniform(0.4, min(5.0, H * 0.6)); p, rt = sul_fusto(fusti[0], zq); a = rg.uniform(0, 6.28); n_ = np.array([np.cos(a), np.sin(a), 0])
            vec = rg.random() < 0.5; Lg = rg.uniform(0.05, 0.3)
            for t in np.linspace(0, 1, int(Lg / 0.012) + 2):
                cen.append(p + n_ * (rt * (1 + amp * 0.0) + 0.003) - [0, 0, t * Lg]); rad.append([0.006 + 0.008 * (1 - t), 0.006 + 0.008 * (1 - t), 0.012])
                cc.append(col["resina_vecchia"] if vec else col["resina"])
        V, F, nv, _ = _sfera(np.array(cen), np.array(rad), 1)
        racc.aggiungi("resina", V @ _rz(rot_z).T + [ox, oy, 0], F, np.repeat(np.array(cc), nv, 0))
    if "neve_sui_rami" in add and BR:      # neve: cuscini schiacciati sopra i rami vivi, più fitti in alto e fuori; niente sotto le carte
        cen, rad, axs = [], [], []
        for b in BR:
            if b["secco"] and rng.random() < 0.6: continue
            Lb = np.linalg.norm(np.diff(b["P"], axis=0), axis=1).sum()
            for u in np.arange(0.2, 1.0, max(0.3, 0.45 * Lc0) / max(Lb, 0.1)):
                i = min(int(u * (len(b["P"]) - 1)), len(b["P"]) - 2); p = b["P"][i]; d = _norm(b["P"][i + 1] - b["P"][i])
                ww = Lc0 * rng.uniform(0.35, 0.6) * (1.0 if b["vivo"] else 0.3); cen.append(p + [0, 0, 0.03 + Lc0 * 0.12 * b["vivo"]])
                rad.append([ww * 0.8, ww * rng.uniform(0.6, 1.0), rng.uniform(0.025, 0.06)]); axs.append(d)
        if len(cen) > 2500:
            sel = rng.choice(len(cen), 2500, replace=False); cen = [cen[i] for i in sel]; rad = [rad[i] for i in sel]; axs = [axs[i] for i in sel]
        if cen:
            cen = np.array(cen); rad = np.array(rad); axs = np.array(axs)
            # cuscino: lungo il ramo (z locale), largo di traverso (x locale, orizzontale), sottile in verticale (y locale)
            axs = axs * [1, 1, 0.3]
            V, F, nv, v0 = _sfera(cen, np.c_[rad[:, 1], rad[:, 2], rad[:, 0]], 2, assi=axs)
            C0 = np.repeat(cen, nv, 0); sotto = V[:, 2] < C0[:, 2]; V[sotto, 2] = C0[sotto, 2] - (C0[sotto, 2] - V[sotto, 2]) * 0.35   # pancia piatta sul ramo
            V += np.c_[np.zeros((len(V), 2)), np.abs(rng.normal(0, 0.006, len(V)))]
            C = np.tile(col["neve"], (len(V), 1)) * (0.82 + 0.18 * np.clip((V[:, 2] - C0[:, 2]) / 0.03 + 0.5, 0, 1))[:, None]
            racc.aggiungi("neve", V @ _rz(rot_z).T + [ox, oy, 0], F, C)
            mis["cuscini_di_neve"] = int(len(cen))
    # ------------------------------------------------ al piede
    if ground: _al_piede(R, s, fusti, Dm, amp, W, SP, D, rng, rg, racc, ox, oy, rot_z, eta, port, stg, add, det)
    return mis

def _al_piede(R, s, fusti, Dm, amp, W, SP, D, rng, rg, racc, ox, oy, rot, eta, port, stg, add, det):
    col = D["colori"]; ap = s["al_piede"]; base = fusti[0]["P"][0] * [1, 1, 0]; rt = Dm / 2 * (1 + amp)
    neve = "neve_sui_rami" in add or stg == "inverno" and "neve_sui_rami" in add
    raggio = max(1.0, min(W * 0.55, 6.0)) + rt
    tinta = col["neve"] if neve else (col["terra_aghi"] if ap in ("tappeto_di_aghi", "altre_conifere", "mirtilli_e_felci") else col["terra"])
    V, F, C = vg.disco_terra(rng, raggio, tinta, rilievo=0.03 + 0.03 * Dm)
    racc.aggiungi("neve" if neve else "terra", (V + base) @ _rz(rot).T + [ox, oy, 0], F, C)
    T = lambda V: V @ _rz(rot).T + [ox, oy, 0]
    if "radici_affioranti" in det:
        VV, FF, CC, n = [], [], [], 0
        for k in range(int(rg.integers(4, 8))):
            a = rg.uniform(0, 2 * np.pi); d = np.array([np.cos(a), np.sin(a), 0]); L = rg.uniform(0.6, 2.2) * max(Dm, 0.3); rr0 = Dm * rg.uniform(0.06, 0.11)
            pts = np.array([base + d * rt * 0.6 + [0, 0, Dm * 0.2], base + d * (rt + L * 0.3) + [0, 0, rr0 * 0.4], base + d * (rt + L * 0.7) + [0, 0, 0.01], base + d * (rt + L) + [0, 0, -0.1]])
            pts[1:, :2] += rng.normal(0, 0.1 * L, (3, 2))
            tb = vg.tubo(pts, [rr0 * 1.4, rr0, rr0 * 0.55, rr0 * 0.2], int(np.clip(6 + 80 * rr0, 6, 14)), 0.06, chiudi=True)
            V, F = vg.tubo_maglia(tb, 1 + 0.04 * rng.normal(size=(len(tb["C"]), len(tb["th"])))); V[:, 2] *= 0.6
            C = np.array(SP["corteccia_colore"]) * (0.7 + 0.25 * rng.random((len(V), 1)))
            VV.append(V); FF.append(F + n); CC.append(C); n += len(V)
        racc.aggiungi("radici", T(np.vstack(VV)), np.vstack(FF), np.vstack(CC))
    if ap in ("tappeto_di_aghi", "altre_conifere", "mirtilli_e_felci") and not neve:      # lettiera: aghi caduti, rametti e pigne
        nn = int(np.clip(1600 * raggio, 2000, 9000)); ang = rng.uniform(0, 6.28, nn); rr = rt + np.sqrt(rng.uniform(0, 1, nn)) * (raggio - rt)
        c0 = np.c_[rr * np.cos(ang), rr * np.sin(ang), 0.004 + rng.uniform(0, 0.012, nn)] + base
        a2 = rng.uniform(0, 6.28, nn); d = np.c_[np.cos(a2), np.sin(a2), np.zeros(nn)] * rng.uniform(0.012, 0.03, (nn, 1)) * (3 if SP["aghi"] == "ciuffi_lunghi" else 1)
        w = np.c_[-d[:, 1], d[:, 0], np.zeros(nn)] / (np.linalg.norm(d, axis=1, keepdims=True) + 1e-9) * 0.0012
        V = np.stack([c0 - d - w, c0 - d + w, c0 + d + w, c0 + d - w], 1).reshape(-1, 3); F = (np.arange(nn)[:, None, None] * 4 + np.array([[0, 1, 2], [0, 2, 3]])[None]).reshape(-1, 3)
        C = np.repeat(np.array(col["aghi_secchi"]) * rng.uniform(0.6, 1.15, (nn, 1)), 4, 0)
        racc.aggiungi("aghi_a_terra", T(V), F, C)
        if SP.get("pigne") and SP["pigne"]["forma"] not in ("arillo", "bacca") and eta != "giovane":
            m = int(rg.integers(4, 18)); ang = rng.uniform(0, 6.28, m); rr = rt + rng.uniform(0.2, raggio * 0.8, m)
            PG = SP["pigne"]; cen = np.c_[rr * np.cos(ang), rr * np.sin(ang), np.full(m, PG["largo_m"] * 0.45)] + base
            axs = np.c_[rng.normal(0, 1, (m, 2)), rng.normal(0, 0.1, m)]
            V, F, C = _pigne(cen, axs, PG, rng, morte=True); racc.aggiungi("pigne", T(V), F, C)
    if ap == "mirtilli_e_felci" and not neve:
        # mirtilli: cuscinetti bassi di carte a foglioline; felci: fronde ad arco
        tm = vg.tela_fogliame(R.caso("tela_mirtillo"), D_SAGOMA_OVALE, [np.array(col["mirtillo"]) * f for f in (0.85, 1.0, 1.15)], 24, np.array([0.35, 0.22, 0.12]), n=2, cella=128)
        tf = tela_felce(R.caso("tela_felce"), n=2, cella=128, colore=col["felce"])
        racc.tele["fogliame:mirtillo:" + str(ox)] = tm; racc.tele["fogliame:felce:" + str(ox)] = tf
        cb, ca, cn, cl = [], [], [], []
        for _ in range(int(rg.integers(8, 18))):
            a = rng.uniform(0, 6.28); dd = rt + rng.uniform(0.3, raggio * 0.9); c0 = base + [dd * np.cos(a), dd * np.sin(a), 0]
            for k in range(int(rng.integers(6, 14))):
                ax = _norm(np.r_[rng.normal(0, 0.6, 2), 1.0]); cb.append(c0 + np.r_[rng.normal(0, 0.12, 2), 0]); ca.append(ax); cn.append(_norm(np.r_[rng.normal(0, 1, 2), 0.2])); cl.append(rng.uniform(0.15, 0.32))
        V, F, UV = vg.carte(np.array(cb), np.array(ca), np.array(cn), np.array(cl), np.full(len(cb), 0.9), rng.integers(0, 4, len(cb)), n=2)
        racc.aggiungi("fogliame:mirtillo:" + str(ox), T(V), F, np.tile(np.array([0.9, 0.9, 0.9]), (len(V), 1)) * rng.uniform(0.8, 1.1), UV)
        cb, ca, cn, cl = [], [], [], []
        for _ in range(int(rg.integers(4, 10))):
            a = rng.uniform(0, 6.28); dd = rt + rng.uniform(0.4, raggio * 0.9); c0 = base + [dd * np.cos(a), dd * np.sin(a), 0]
            for k in range(int(rng.integers(6, 12))):
                b_ = rng.uniform(0, 6.28); ax = _norm(np.array([np.cos(b_), np.sin(b_), rng.uniform(0.6, 1.4)])); cb.append(c0); ca.append(ax)
                cn.append(_norm(np.array([0, 0, 1.0]) - ax * 0.5 + rng.normal(0, 0.2, 3))); cl.append(rng.uniform(0.4, 0.8))
        V, F, UV = vg.carte(np.array(cb), np.array(ca), np.array(cn), np.array(cl), np.full(len(cb), 0.7), rng.integers(0, 4, len(cb)), n=2, piega=0.15)
        racc.aggiungi("fogliame:felce:" + str(ox), T(V), F, np.tile(np.array([0.9, 0.9, 0.9]), (len(V), 1)), UV)
    if ap == "massi":      # massi mezzo interrati, muschio sopra a nord, neve sopra d'inverno
        VV, FF, CC, n = [], [], [], 0
        for _ in range(int(rg.integers(2, 6))):
            a = rng.uniform(0, 6.28); dd = rt + rng.uniform(0.4, raggio); rs = rng.uniform(0.15, 0.7) * np.array([1, rng.uniform(0.6, 1.0), rng.uniform(0.45, 0.8)])
            c0 = base + [dd * np.cos(a), dd * np.sin(a), -rs[2] * rng.uniform(0.2, 0.5)]
            V, F, nv, v0 = _sfera(c0[None], rs[None], 3); nz = vg.Rumore(rng, V.min(0) - 1, V.max(0) + 1, 2.2 / max(rs.max(), 0.2))(V)
            V = c0 + (V - c0) * (1 + 0.12 * nz)[:, None]
            up = np.clip((V[:, 2] - c0[2]) / rs[2], 0, 1); nord = np.clip((V[:, 1] - c0[1]) / rs[1] + 0.3, 0, 1)
            C = np.array(col["sasso"]) * (0.8 + 0.25 * rng.random((len(V), 1)))
            sopra = col["neve"] if neve else col["muschio"]; w = np.clip(up * (nord * 1.2 if not neve else 1.5) - 0.35, 0, 1)
            C = C * (1 - w[:, None]) + np.array(sopra) * w[:, None]
            VV.append(V); FF.append(F + n); CC.append(C); n += len(V)
        racc.aggiungi("sassi", T(np.vstack(VV)), np.vstack(FF), np.vstack(CC))
    if ap == "erba" and not neve:
        re_ = max(raggio * 1.5, 2.0); nn = int(np.clip(420 * re_ * re_, 1500, 9000)); ang = rng.uniform(0, 6.28, nn)
        rr = rt * 0.9 + np.sqrt(rng.uniform(0, 1, nn)) * (re_ - rt); pts = np.c_[rr * np.cos(ang), rr * np.sin(ang)] + base[:2]
        V, F, C = vg.fili_d_erba(rng, pts, (0.05, 0.28), col["erba"]); racc.aggiungi("erba", T(V), F, C)
    if ap == "altre_conifere":      # novellame della stessa specie attorno (bosco coerente: stessa famiglia, sagome diverse)
        for k in range(int(rg.integers(1, 4))):
            a = rg.uniform(0, 6.28); dd = rt + rg.uniform(1.0, max(1.5, W * 0.6)) + 0.8
            s2 = dict(s); s2.update({"età": "giovane", "portamento": "giovane", "dettagli": [], "addosso": [x for x in add if x == "neve_sui_rami"], "al_piede": "tappeto_di_aghi"})
            R2 = Regole(PEZZO, R.seme * 31 + k + 1)
            px_, py_ = base[0] + dd * np.cos(a), base[1] + dd * np.sin(a)
            crea(R2, s2, racc, ox + px_ * np.cos(rot) - py_ * np.sin(rot), oy + px_ * np.sin(rot) + py_ * np.cos(rot), scala_dettaglio=0.5, ground=False, rot_z=rg.uniform(0, 6.28))

D_SAGOMA_OVALE = [[0, 0], [0.18, 0.1], [0.32, 0.3], [0.36, 0.5], [0.3, 0.72], [0.15, 0.9], [0, 1.0], [-0.15, 0.9], [-0.3, 0.72], [-0.36, 0.5], [-0.32, 0.3], [-0.18, 0.1]]

def registro_variabili(s, D):
    G = D["variabili"]["gruppi"]; NC = D["variabili"]["non_costruibili"]
    return {k: {"variabile": G[k], "valore": s[k], "stato": "costruito", "valori_non_costruibili": NC.get(k, [])} for k in G}

def costruisci(specie=None, posizione=(0.0, 0.0), seme=1, scelte=None, stagione=None, racc=None, scala_dettaglio=1.0, rot_z=0.0, terreno=True, contesto=None):
    """Per le scene (campo, villaggio): una conifera nella raccolta racc. scelte = valori della scheda (portamento, età, …);
    stagione: primavera/estate/autunno/inverno; scelte {"stato": "innevato"} aggiunge la neve sui rami, {"stato": "morto"} la fa secca.
    Ritorna (racc, scelte usate, misure)."""
    R = Regole(PEZZO, seme); sv = json.load(open(os.path.join(RICERCA, "schede-variabili", "conifera.json"), encoding="utf-8"))
    sc = dict(scelte or {}); stato = sc.pop("stato", None)
    if specie: sc["specie"] = specie
    if stagione: sc["stagione"] = stagione
    if stato == "morto": sc["portamento"] = "morto_in_piedi"
    s = scegli(R, sv, sc, contesto or {})
    if stato == "innevato" and "neve_sui_rami" not in s["addosso"]: s["addosso"] = s["addosso"] + ["neve_sui_rami"]
    racc = racc if racc is not None else vg.Raccolta()
    mis = crea(R, s, racc, float(posizione[0]), float(posizione[1]), scala_dettaglio=scala_dettaglio, ground=terreno, rot_z=rot_z)
    return racc, s, mis

if __name__ == "__main__":
    SEME, OUT = int(sys.argv[-2]), sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
    R = Regole(PEZZO, SEME)
    sv = json.load(open(os.path.join(RICERCA, "schede-variabili", "conifera.json"), encoding="utf-8"))
    forzate = json.loads(os.environ.get("SCHEDE", "{}") or "{}"); scale = json.loads(os.environ.get("CONTESTO", "{}") or "{}")
    forzate = {k: v for k, v in forzate.items() if k in R.dati["variabili"]["gruppi"] or k == "stagione"}
    s = scegli(R, sv, forzate, scale)
    racc = vg.Raccolta()
    mis = crea(R, s, racc)
    vg.esporta(racc, os.path.join(OUT, "conifera.blend"))
    tutto = racc.vertici(); lo = np.minimum(tutto.min(0), [tutto[:, 0].min(), tutto[:, 1].min(), 0]); ing = tutto.max(0) - lo
    R.registro["scelte"].update({k: v for k, v in s.items() if not k.startswith("_")})
    R.registro["variabili"] = registro_variabili(s, R.dati); R.registro["misure"].update(mis)
    q = lambda v: ", ".join(v).replace("_", " ") if isinstance(v, list) else str(v).replace("_", " ")
    righe = [f"{ing[2]:.1f} m alta · chioma {ing[0]:.1f} × {ing[1]:.1f} m",
             f"{q(s['specie'])} · {q(s['portamento'])} · {q(s['età'])}" + (f" · {s['stagione']}" if s["stagione"] != "estate" else ""),
             " · ".join(x for x in (q(s["dettagli"]) if s["dettagli"] else "", ("addosso: " + q(s["addosso"])) if s["addosso"] else "", "al piede: " + q(s["al_piede"])) if x)]
    json.dump({"seme": SEME, "regole": R.registro, "righe_pezzo": righe, "ingombro_m": [round(float(x), 3) for x in ing],
               "triangoli": racc.triangoli(), "triangoli_per": racc.triangoli_per()}, open(os.path.join(OUT, "conifera.json"), "w"), indent=1, ensure_ascii=False)
    print("CONIFERA OK", [round(float(x), 2) for x in ing], s["specie"], s["portamento"], s["età"], s["stagione"], s["dettagli"], s["addosso"], s["al_piede"], racc.triangoli(), "triangoli")
