# Finestra (con scuri) nel suo tratto di muro, pezzo del guscio della casa (villaggio medievale, 24/12).
# Uso a sé:  python3 finestra.py SEME CARTELLA      (SCHEDE='{"forma":"bifora","scuri":"un_anta_interna","lusso":0.7}')
#   -> CARTELLA/finestra.blend + finestra.json (registro: scelte, misure, variabili con stato, righe dell'etichetta)
# Struttura minima nel codice: luci (forma), muro attorno con la spalla (anche strombata), chiusura della luce,
# scuri, cornice. Il resto viene dai dati: scheda delle variabili ricerca-reale/schede-variabili/finestra.json
# (frequenze, «sposta» del lusso e del contesto, coerenza), regole/finestra.json (misure per forma, tinte), materiali.
# Riusa da porta.py le funzioni comuni (forma dell'arco, legno, ferro, lastre in Blender).
import math, os, sys, json, glob
import numpy as np
from scipy.ndimage import gaussian_filter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from muro import lin, smooth, vrum, faccia
import muro_facce as MF
from porta import profilo, legno, ferro_col, stampa, chiodi, fascia, lastra, griglia, _variabile


def piazza(O, ax, ay, an):
    """Posa di una griglia su un piano: punto O, assi ax (U), ay (V), normale an (rilievo)."""
    O, ax, ay, an = (np.array(v, float) for v in (O, ax, ay, an))
    return lambda U, V, d: O + U[..., None] * ax + V[..., None] * ay + d[..., None] * an


def cubo(nome, dx, dy, dz, centro, tex, seme, du=0.006):
    """Pezzo squadrato con una trama data (tex(U, V, seme) -> col, dep): legno, pietra."""
    cx, cy, cz = centro; h = (dx / 2, dy / 2, dz / 2); out = []
    facce = [((dx, dz), (cx - h[0], cy - h[1], cz - h[2]), (1, 0, 0), (0, 0, 1), (0, -1, 0)),
             ((dx, dz), (cx + h[0], cy + h[1], cz - h[2]), (-1, 0, 0), (0, 0, 1), (0, 1, 0)),
             ((dx, dy), (cx - h[0], cy - h[1], cz + h[2]), (1, 0, 0), (0, 1, 0), (0, 0, 1)),
             ((dx, dy), (cx - h[0], cy + h[1], cz - h[2]), (1, 0, 0), (0, -1, 0), (0, 0, -1)),
             ((dy, dz), (cx - h[0], cy + h[1], cz - h[2]), (0, -1, 0), (0, 0, 1), (-1, 0, 0)),
             ((dy, dz), (cx + h[0], cy - h[1], cz - h[2]), (0, 1, 0), (0, 0, 1), (1, 0, 0))]
    for k, ((a, b), O, ax, ay, an) in enumerate(facce):
        U, V = griglia(a, b, max(du, min(a, b) / 6)); col, dep = tex(U, V, seme + k)
        o = lastra(f"{nome}_{k}", U, V, dep * 0.4, col, piazza(O, ax, ay, an), 1.0, norm=False)
        if o: out.append(o)
    return out


if __name__ == "__main__":
    import bpy
    from schede import RegoleSchede, fattore_sposta
    from regole import RICERCA, CARTELLA_REGOLE
    SEME, OUT = int(sys.argv[-2]), sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
    _sc = json.loads(os.environ.get("SCHEDE", "{}") or "{}")
    R = RegoleSchede("finestra", SEME, lusso=_sc.get("lusso"))
    SC = R._scelte; REG = json.load(open(os.path.join(CARTELLA_REGOLE, "finestra.json"), encoding="utf-8")); avvisi = []
    FM = json.load(open(os.path.join(CARTELLA_REGOLE, "muro.json"), encoding="utf-8"))["facce"]
    sv = json.load(open(os.path.join(RICERCA, "schede-variabili", "finestra.json"), encoding="utf-8"))
    CM = sv.get("caso_medio", "")
    contesto = {"V-LUS": R.scale.get("V-LUS"), "V-MES": "casa", "V-REG": "centro_europea", "V-EPO": "basso_medioevo", "V-INS": "villaggio",
                "V-STG": "estate", "V-ABB": "abitato"}
    USURA, ETA = R.cursori.get("usura", 1.0), R.cursori.get("eta", 1.0)

    def freq(sez, vid):
        v = _variabile(sv, sez, vid); out = {}
        for x in v["valori"]:
            f = x.get("frequenza", 0.0)
            for cod, fatt in (x.get("sposta") or {}).items():
                if contesto.get(cod): f *= fattore_sposta(cod, fatt, contesto[cod], CM)
            out[x["id"]] = f
        return out
    def estrai(nome, sez, vid, ammessi=None, escludi=()):
        if nome in SC: return SC[nome]
        fq = freq(sez, vid); ids = [k for k in fq if (ammessi is None or k in ammessi) and k not in escludi] or list(ammessi or fq)
        p = np.array([max(fq.get(k, 0.0), 1e-6) for k in ids]); return ids[int(R.caso(nome).choice(len(ids), p=p / p.sum()))]
    def insieme(nome, sez, vid, escludi=()):
        if nome in SC: v = SC[nome]; v = v if isinstance(v, list) else [x for x in str(v).split(",") if x]
        else: r = R.caso(nome); v = [k for k, f in freq(sez, vid).items() if k not in ("nessuno",) + tuple(escludi) and r.random() < f]
        return [x for x in v if x != "nessuno"]

    forma = estrai("forma", "forma_base", "forma", escludi=("a_banco_di_bottega",))
    luce = estrai("chiusura", "forma_base", "chiusura_della_luce", escludi=("vetrata_colorata",))
    sc_no = (["due_ante_esterne"] if forma in ("feritoia_strombata", "sotto_la_gronda") else []) + (["anta_a_ribalta_in_basso_da_banco"] if forma != "a_banco_di_bottega" else [])
    scuri = estrai("scuri", "forma_base", "scuri", escludi=tuple(sc_no))          # coerenza scuri_e_finestra
    cornice = estrai("cornice", "struttura", "cornice")
    accessori = insieme("accessori", "struttura", "accessori")
    addosso = estrai("addosso", "sopra_addosso", "addosso", escludi=("rotta_o_tappata", "ghiaccio_o_brina", "ragnatele", "scuro_che_pende"))
    if addosso == "scuro_che_pende" and scuri in ("nessuno", "scorrevole"): scuri = "due_ante_esterne" if forma not in ("feritoia_strombata", "sotto_la_gronda") else "anta_a_ribalta_in_alto"
    attorno = estrai("attorno", "attorno", "attorno")
    legno_id = estrai("legno", "materiali_finitura_decoro", "legno")
    finitura = estrai("finitura", "materiali_finitura_decoro", "finitura")
    mur_ok = REG["coerenza_muro"].get(forma, REG["coerenza_muro"]["altre"]); muro_tipo = SC.get("muro") or mur_ok[int(R.caso("muro").integers(len(mur_ok)))]
    LG = json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", f"legno-{ {'abete_o_pino': 'abete'}.get(legno_id, legno_id) }.json"), encoding="utf-8"))
    FE = json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", "metallo-ferro_battuto.json"), encoding="utf-8"))
    cand = sorted(glob.glob(os.path.join(CARTELLA_REGOLE, "materiali", "pietra-*.json"))); PI = json.load(open(cand[int(R.caso("pietra").integers(len(cand)))], encoding="utf-8"))
    MAT = json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", "terracotta-mattone.json"), encoding="utf-8"))

    # ---- misure secondo la forma
    rm = R.caso("misure_finestra"); MF_ = REG["misure_per_forma"][forma]
    W = rm.uniform(*MF_["largo"]); H = rm.uniform(*MF_["alto"]) if "alto" in MF_ else W * rm.uniform(0.95, 1.1)
    DAV = rm.uniform(*MF_["davanzale"]) if "davanzale" in MF_ else R.misura("davanzale_da_terra")
    STR = math.radians(rm.uniform(*MF_["strombatura"])) if "strombatura" in MF_ else math.radians(rm.uniform(0, 12))
    SP = float(R.caso("spmuro").uniform(*REG["spessore_muro"][{"conci": "pietra", "terra": "intonaco"}.get(muro_tipo, muro_tipo)]))
    gemella = attorno == "altra_finestra_gemella"
    passo_g = W + rm.uniform(0.7, 1.1)
    centri = [-passo_g / 2, passo_g / 2] if gemella else [0.0]
    ML = 0.75 + (0.25 if scuri in ("due_ante_esterne", "a_stecche_inclinate") else 0.0) * (1 if forma != "feritoia_strombata" else 0)
    ML = max(ML, W / 2 + 0.3) if scuri in ("due_ante_esterne", "a_stecche_inclinate") else ML
    X0 = centri[0] - W / 2 - ML; Lw = (centri[-1] + W / 2 + ML) - X0
    Hw = DAV + H + (0.55 if forma != "sotto_la_gronda" else 0.22)
    # luci: (centro x, larghezza, quota bassa, altezza, testata)
    def luci_di(cx):
        if forma == "ad_arco": return [(cx, W, DAV, H, "arco_a_tutto_sesto")]
        if forma == "bifora":
            wl = (W - 0.14) / 2; return [(cx - (wl + 0.14) / 2, wl, DAV, H, "arco_a_tutto_sesto"), (cx + (wl + 0.14) / 2, wl, DAV, H, "arco_a_tutto_sesto")]
        return [(cx, W, DAV, H, "dritta")]
    LUCI = [l for cx in centri for l in luci_di(cx)]
    def aperto(x, z):
        m = np.zeros(np.shape(x), bool)
        for (cx, w, z0, h, ts) in LUCI:
            top, _, _ = profilo(ts, w / 2, z0 + h); xx = x - cx
            m |= (np.abs(xx) <= w / 2) & (z >= z0) & (z <= top(np.clip(xx, -w / 2, w / 2)))
        return m
    R.registro["scelte"].update({"forma": forma, "chiusura": luce, "scuri": scuri, "cornice": cornice, "accessori": accessori or ["nessuno"],
                                 "addosso": addosso, "attorno": attorno, "legno": legno_id, "finitura": finitura, "muro": muro_tipo})
    R.registro["misure"].update({"largo": round(W, 3), "alto": round(H, 3), "davanzale": round(DAV, 3), "spessore_muro": round(SP, 3), "strombatura_gradi": round(math.degrees(STR), 1)})

    def tex_legno(U, V, seme, verticale=True): return legno(U, V, LG, seme, verticale=verticale, eta=ETA)
    def faccia_muro(L, Hh, seme, du):
        U, V = griglia(L, Hh, du); r = np.random.default_rng(seme)
        if muro_tipo in ("pietra", "conci", "terra", "intonaco"):
            if muro_tipo == "conci": dep, col, _ = MF.pezzi(U, V, seme, PI, MF.righe_conci(r, L, Hh, False, FM), 0.004, 0.003, 0.01, ruvido=0.0015)
            else: dep, col = faccia(L, Hh, seme, {"concio_h": 0.23, "concio_w_su_h": 1.7, "giunto_su_h": 0.06, "rilievo_su_h": 0.1, "pietra": PI}, du=du)[2:]
            if muro_tipo in ("intonaco", "terra"):
                tinta = FM["intonaci"]["intonaco_di_terra" if muro_tipo == "terra" else REG["intonaco_casa"][int(np.random.default_rng(SEME).integers(2))]]
                dep, col = MF.intonaca(U, V, dep, col, seme + 3, tinta, 0.012, 0.1 * ETA, None)
        else:
            righe, _ = MF.righe_mattoni(r, L, Hh, "mattoni_a_fascia", FM)
            dep, col, _ = MF.pezzi(U, V, seme, dict(MAT, tinte_b=[[k * 0.8 for k in t] for t in MAT["tinte"]]), righe, 0.005, 0.0012, 0.004)
        return U, V, dep, col
    def tex_pietra(U, V, seme):
        r = np.random.default_rng(seme); t = lin(np.array(PI["tinte"][int(r.integers(len(PI["tinte"])))]))
        n = vrum(U.shape, 8, seme) * PI.get("grana", 0.06) + 0.03 * vrum(U.shape, 2, seme + 1)
        return t * (1 + n)[..., None], 0.002 * vrum(U.shape, 6, seme + 2)

    def blocchi(U, V, dep, col, m, idx, bd, seme, rilievo=0.012):
        if not m.any(): return
        r = np.random.default_rng(seme); n = int(idx[m].max()) + 2; ii = np.clip(idx, 0, n - 1)
        tin = lin(np.array(PI["tinte"])); t = tin[r.integers(0, len(tin), n)][ii] * (0.92 + 0.16 * r.random(n))[ii][..., None]
        gr = 1 + PI.get("grana", 0.06) * vrum(U.shape, 10, seme + 1); inn = smooth(0.004, 0.014, bd)
        dd = rilievo * smooth(0, 1, np.maximum(bd - 0.004, 0) / 0.02) ** 0.7 + 0.001 * vrum(U.shape, 8, seme + 2)
        cc = t * gr[..., None]; cc = cc * inn[..., None] + lin(PI["malta"]) * (1 - inn)[..., None]
        dep[m] = np.where(inn[m] > 0, dd[m], -0.005); col[m] = cc[m]

    def cornici(U, V, dep, col, seme):
        """Cornice disegnata sulla faccia (pietra, scolpita, legno) attorno a ogni finestra, e archi delle luci."""
        X = U + X0; Z = V; ap = aperto(X, Z); fuori = ~ap
        for gi, cx in enumerate(centri):
            xx = X - cx
            if forma in ("ad_arco", "bifora"):                    # ghiera dell'arco a conci
                for (lx, w, z0, h, ts) in [l for l in LUCI if abs(l[0] - cx) < W]:
                    t = 0.16; top, Hs, _ = profilo(ts, w / 2, z0 + h); top2, _, _ = profilo(ts, w / 2 + t, z0 + h + t)
                    u = X - lx; ring = fuori & (np.abs(u) <= w / 2 + t) & (Z >= Hs) & (Z <= top2(np.clip(u, -w / 2 - t, w / 2 + t)))
                    if not ring.any(): continue
                    th = np.arctan2(Z - Hs, u); N = 7; th0, th1 = th[ring].min(), th[ring].max(); dth = (th1 - th0 + 1e-6) / N
                    fr = (th - th0) / dth; rr = np.hypot(u, Z - Hs)
                    bd = np.minimum(np.abs(fr - np.round(fr)) * dth * rr, np.minimum(top2(np.clip(u, -w / 2 - t, w / 2 + t)) - Z, Z - top(np.clip(u, -w / 2, w / 2))))
                    blocchi(U, V, dep, col, ring, np.clip(np.floor(fr), 0, N - 1).astype(int) + 1, bd, seme + 20 + gi, 0.01)
            if cornice in ("cornice_di_pietra", "cornice_scolpita"):
                b = 0.14 if cornice == "cornice_di_pietra" else 0.17
                cop = (np.abs(xx) <= W / 2 + b) & (Z >= DAV - b) & (Z <= DAV + H + b) & fuori
                if forma in ("ad_arco", "bifora"): cop &= Z < DAV + H - W / 2 * (0.5 if forma == "bifora" else 1)
                e = np.minimum(np.minimum(W / 2 + b - np.abs(xx), np.abs(np.abs(xx) - W / 2)), np.minimum(DAV + H + b - Z, Z - DAV + b))
                kz = np.floor((Z - DAV + b) / 0.35).astype(int) + 10 * (xx > 0)
                blocchi(U, V, dep, col, cop, kz + 1, np.minimum(e, np.abs(((Z - DAV + b) / 0.35) % 1 - 0.5) * 0 + e), seme + 30 + gi, 0.016)
                if cornice == "cornice_scolpita":                  # modanatura: due gole parallele al bordo
                    dd = np.abs(np.minimum(np.abs(np.abs(xx) - W / 2), np.abs(Z - DAV - H) + 9 * (np.abs(xx) > W / 2 + b)))
                    for s_ in (0.045, 0.1):
                        g = smooth(0.012, 0.004, np.abs(dd - s_)) * cop; dep -= 0.006 * g; col *= (1 - 0.3 * g)[..., None]
            elif cornice == "stipiti_e_architrave_di_legno":
                b = 0.09; cop = (np.abs(xx) <= W / 2 + b) & (Z >= DAV - b) & (Z <= DAV + H + b) & fuori
                cl, dl = legno(X, Z, LG, seme + 40 + gi, verticale=True, eta=ETA); ch, dh = legno(X, Z, LG, seme + 41 + gi, verticale=False, eta=ETA)
                orz = (Z > DAV + H) | (Z < DAV); cc = np.where(orz[..., None], ch, cl) * 0.75
                stampa(dep, col, cop.astype(float), 0.03 + np.where(orz, dh, dl), cc, mode="set")
        return ap

    bpy.ops.wm.read_factory_settings(use_empty=True)
    U, V, dep, col = faccia_muro(Lw, Hw, SEME * 100 + 1, 0.0045)
    ap = cornici(U, V, dep, col, SEME * 100 + 2)
    X = U + X0
    if addosso == "fuliggine_sopra":
        for cx in centri:
            pl = smooth(0.0, 0.25, Hw - 0 * V) * np.exp(-((X - cx) / (W * 0.55 + 0.25 * (V - DAV - H).clip(0))) ** 2) * smooth(DAV + H - 0.05, DAV + H + 0.15, V)
            col *= (1 - 0.6 * np.clip(pl * (0.8 + 0.4 * vrum(U.shape, 20, SEME)), 0, 1))[..., None]
    if attorno == "rampicante_attorno":
        dep, col = MF.edera(U, V, Lw, Hw, dep, col, SEME * 100 + 7, FM)
    lastra("muro_davanti", U, V, dep, col, lambda U_, V_, d: np.stack([U_ + X0, -d, V_], -1), 0.08, maschera=~ap)
    U, V, dep, col = faccia_muro(Lw, Hw, SEME * 100 + 4, 0.009)
    apd = aperto(Lw - U + X0, V)
    lastra("muro_dietro", U, V, dep, col, lambda U_, V_, d: np.stack([Lw - U_ + X0, SP + d, V_], -1), 0.12, maschera=~apd)
    for nome, (a, b, posa) in {
        "muro_sopra": (Lw, SP, lambda U_, V_, d: np.stack([U_ + X0, V_, Hw + d * 0.5], -1)),
        "muro_fianco_sx": (SP, Hw, lambda U_, V_, d: np.stack([X0 - d * 0.5 + 0 * U_, SP - U_, V_], -1)),
        "muro_fianco_dx": (SP, Hw, lambda U_, V_, d: np.stack([X0 + Lw + d * 0.5 + 0 * U_, U_, V_], -1))}.items():
        U, V, dep, col = faccia_muro(a, b, SEME * 100 + 5 + len(nome), 0.009); lastra(nome, U, V, dep, col, posa, 0.12)
    if forma == "sotto_la_gronda":                                  # gronda: testa delle travi e assito sopra il muro
        for k, xr in enumerate(np.arange(X0 + 0.2, X0 + Lw - 0.1, 0.55)):
            cubo(f"trave_{k}", 0.12, 0.6, 0.14, (xr, -0.1, Hw + 0.07), lambda U_, V_, s: tex_legno(U_, V_, s, False), SEME + 500 + k)
        cubo("assito", Lw + 0.1, 0.75, 0.03, (X0 + Lw / 2, -0.12, Hw + 0.155), lambda U_, V_, s: tex_legno(U_, V_, s, False), SEME + 560)

    # ---- spalla di ogni luce: dritta o strombata (si allarga verso l'interno)
    def spalla(nome, lx, w, z0, h, ts, seme):
        top, _, _ = profilo(ts, w / 2, z0 + h); xx = np.linspace(-w / 2, w / 2, 60)
        pts = np.array([(lx - w / 2, z0)] + [(lx + x, float(top(np.array(x)))) for x in xx] + [(lx + w / 2, z0), (lx - w / 2, z0)])
        seg = np.hypot(*np.diff(pts, axis=0).T); s = np.r_[0, np.cumsum(seg)]
        Uu, Vv, dep, col = faccia_muro(s[-1], SP, seme, 0.006)
        xs = np.interp(Uu, s, pts[:, 0]); zs = np.interp(Uu, s, pts[:, 1])
        tx = np.interp(Uu, s[:-1] + seg / 2, np.diff(pts[:, 0]) / (seg + 1e-9)); tz = np.interp(Uu, s[:-1] + seg / 2, np.diff(pts[:, 1]) / (seg + 1e-9))
        nx, nz = tz, -tx; allarga = np.tan(STR) * Vv * (zs > z0 + 0.01)        # strombatura: ai lati e in alto, non sul davanzale
        lastra(nome, Uu, Vv, dep * 0.6, col, lambda U_, V_, d: np.stack([xs + nx * (d - allarga), V_, zs + nz * (d - allarga)], -1), 0.15)
    for i, l in enumerate(LUCI): spalla(f"spalla_{i}", *l, SEME * 100 + 30 + i)
    # interno: buio, o luce accesa
    Ub, Vb = griglia(Lw, Hw, 0.05)
    acceso = addosso == "luce_accesa_dentro"
    cb = np.ones(Ub.shape + (3,)) * (lin([0.95, 0.62, 0.3]) if acceso else lin([0.05, 0.045, 0.04]))
    o = lastra("interno", Ub, Vb, np.zeros(Ub.shape), cb, lambda U_, V_, d: np.stack([U_ + X0, SP + 0.5 + 0 * U_, V_], -1), 1.0, norm=False)
    if acceso and o:
        p = o.data.materials[0].node_tree.nodes["Principled BSDF"]; p.inputs["Emission Color"].default_value = (*lin([1.0, 0.62, 0.28]), 1); p.inputs["Emission Strength"].default_value = 3.0

    # ---- chiusura della luce (pannello nel vano, a metà muro; la feritoia resta aperta)
    yL = SP * (0.55 if forma != "feritoia_strombata" else 0.15)
    def pannello(i, lx, w, z0, h, ts, seme):
        top, _, _ = profilo(ts, w / 2, z0 + h)
        Uu, Vv = griglia(w, h, 0.003); Xx = Uu - w / 2; Zz = Vv + z0
        m = (Zz <= top(np.clip(Xx, -w / 2, w / 2)) - 0.001); r = np.random.default_rng(seme)
        dep = np.zeros(Uu.shape); col = np.zeros(Uu.shape + (3,)); ruvido, metallo = 0.6, 0.0
        piombo = lin([0.16, 0.16, 0.17])
        if luce in ("tela_oliata_o_carta", "corno_o_pergamena"):
            tin = lin(REG["tinte_luce"][luce]); col = tin * (0.9 + 0.1 * vrum(Uu.shape, 15, seme) + 0.04 * vrum(Uu.shape, 2, seme + 1))[..., None]
            if luce == "corno_o_pergamena": col *= (0.85 + 0.3 * smooth(-1, 2, vrum(Uu.shape, 6, seme + 2)))[..., None]
            px = 0.16 if luce == "tela_oliata_o_carta" else 0.1                       # telaio di listelli
            lx_ = np.abs(((Xx + w / 2) / px) % 1 - 0.5) * px; lz_ = np.abs(((Zz - z0) / px) % 1 - 0.5) * px
            e = np.minimum(np.minimum(np.abs(Xx + w / 2), np.abs(Xx - w / 2)), np.minimum(np.abs(Zz - z0), np.abs(top(np.clip(Xx, -w / 2, w / 2)) - Zz)))
            lis = (np.maximum(lx_, lz_) > px / 2 - 0.009) | (e < 0.025)
            cl, dl = legno(Xx, Zz, LG, seme + 3, eta=ETA); col = np.where(lis[..., None], cl * 0.8, col); dep = np.where(lis, 0.012 + dl, 0.0)
            ruvido = 0.75
        elif luce == "grata_di_legno_o_ferro":
            ferro = r.random() < 0.6; R.registro["scelte"]["grata"] = "ferro" if ferro else "legno"
            col = np.ones(Uu.shape + (3,)) * 0.02; px = 0.11
            bx = np.abs(((Xx + w / 2) / px) % 1 - 0.5) * px; bz = np.abs(((Zz - z0) / px) % 1 - 0.5) * px
            sb = 0.009 if ferro else 0.016; bar = (bx > px / 2 - sb) | (bz > px / 2 - sb)
            cb_ = ferro_col(FE, Xx, Zz, seme, 0.5) if ferro else legno(Xx, Zz, LG, seme + 4, eta=ETA)[0] * 0.8
            col = np.where(bar[..., None], cb_, col); dep = np.where(bar, 0.012, -0.05); m = m & bar | (m & False)
            m = m & bar
        elif luce in ("vetro_a_tondi_legati_a_piombo", "vetro_a_losanghe_legate_a_piombo", "vetrata_colorata"):
            vetro = lin(REG["tinte_luce"]["vetro"])
            if luce == "vetro_a_tondi_legati_a_piombo":
                rr = 0.045; px, pz = 2 * rr, math.sqrt(3) * rr
                jz = np.round((Zz - z0) / pz); jx = np.round((Xx + w / 2) / px - 0.5 * (jz % 2)); cxr = (jx + 0.5 * (jz % 2)) * px - w / 2; czr = jz * pz + z0
                d = np.hypot(Xx - cxr, Zz - czr); lead = smooth(rr - 0.004, rr - 0.001, d)
                dep = 0.004 * np.cos(np.clip(d / rr, 0, 1) * math.pi / 2) + 0.004 * smooth(0.012, 0.0, d); dep = np.where(lead > 0.5, 0.006, dep)
                col = vetro * (0.8 + 0.5 * smooth(0.02, 0.0, d) + 0.25 * smooth(rr * 0.5, rr * 0.8, d))[..., None]
            else:
                a = 0.07; uu = (Xx + Zz) / a; vv = (Xx - Zz) / a
                d = np.minimum(np.abs(uu - np.round(uu)), np.abs(vv - np.round(vv))) * a / math.sqrt(2); lead = smooth(0.003, 0.0015, d)
                k = (np.floor(uu) * 31 + np.floor(vv) * 17).astype(int)
                if luce == "vetrata_colorata":
                    tav = lin(np.array(REG["tinte_luce"]["vetrata"])); col = tav[k % len(tav)] * (0.85 + 0.3 * r.random(997)[k % 997])[..., None]
                else: col = vetro * (0.85 + 0.3 * r.random(997)[k % 997])[..., None]
                dep = 0.0015 * vrum(Uu.shape, 10, seme + 6) + 0.004 * lead
            col = col * (1 - lead[..., None]) + piombo * lead[..., None]; ruvido, metallo = 0.15, 0.1
        else:
            return
        if addosso == "rotta_o_tappata":
            if luce.startswith("vetro") or luce.startswith("vetrata") or luce in ("tela_oliata_o_carta", "corno_o_pergamena"):
                buco = (np.hypot(Xx - w * 0.15, Zz - z0 - h * 0.6) < 0.06 + 0.03 * vrum(Uu.shape, 12, seme + 7)) & (dep < 0.01)
                m = m & ~buco; R.registro["segni"]["luce_rotta"] = True
        if addosso == "ghiaccio_o_brina":
            e = np.minimum(np.minimum(np.abs(Xx + w / 2), np.abs(Xx - w / 2)), np.abs(Zz - z0))
            br = smooth(0.08, 0.0, e + 0.03 * vrum(Uu.shape, 4, seme + 8)); col = col * (1 - 0.7 * br[..., None]) + lin([0.85, 0.88, 0.92]) * 0.7 * br[..., None]
        lastra(f"luce_{i}", Uu, Vv, dep, col, lambda U_, V_, d: np.stack([Xx + lx, yL - d, Zz], -1), 0.4, maschera=m, ruvido=ruvido, metallo=metallo)
    for i, l in enumerate(LUCI): pannello(i, *l, SEME * 100 + 60 + i)
    if forma == "a_croce":                                          # croce di pietra: montante e traverso
        for cx in centri:
            cubo("montante", 0.09, SP * 0.6, H, (cx, SP * 0.35, DAV + H / 2), tex_pietra, SEME + 600)
            cubo("traverso", W, SP * 0.6, 0.09, (cx, SP * 0.35, DAV + H * 0.62), tex_pietra, SEME + 610)
    if forma == "bifora":                                           # colonnina fra le due luci, col capitello
        for cx in centri:
            bpy.ops.mesh.primitive_cylinder_add(radius=0.05, depth=H - W / 4, location=(cx, SP * 0.3, DAV + (H - W / 4) / 2), vertices=16)
            o = bpy.context.active_object; mt = bpy.data.materials.new("colonnina"); mt.use_nodes = True
            mt.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*lin(PI["tinte"][0]), 1); o.data.materials.append(mt)
            cubo("capitello", 0.15, 0.18, 0.08, (cx, SP * 0.3, DAV + H - W / 4 + 0.04), tex_pietra, SEME + 620)

    # ---- scuri
    def anta(nome, w, h, seme, stecche=False):
        """Griglie (davanti, dietro) di un'anta: assi verticali, traverse dietro, bandelle davanti, o stecche inclinate."""
        Uu, Vv = griglia(w, h, 0.004); r = np.random.default_rng(seme)
        if stecche:
            ps = 0.06; f = (Vv / ps) % 1; tel = (Uu < 0.04) | (Uu > w - 0.04) | (Vv < 0.04) | (Vv > h - 0.04)
            cl, dl = legno(Uu, Vv, LG, seme, verticale=False, eta=ETA)
            dep = np.where(tel, 0.015, 0.012 * f - 0.004); col = np.where(tel[..., None], cl * 0.9, cl * (0.65 + 0.45 * f)[..., None])
        else:
            na = max(2, int(round(w / 0.14))); xs = np.linspace(0, w, na + 1); bd = np.min(np.abs(Uu[..., None] - xs), -1)
            cl, dl = legno(Uu, Vv, LG, seme, verticale=True, eta=ETA); fes = smooth(0.003, 0.001, bd)
            dep = dl - 0.004 * fes; col = cl * (1 - 0.7 * fes[..., None])
        if finitura == "dipinto":
            tin = lin(REG["tinte_dipinto"][int(np.random.default_rng(SEME).integers(len(REG["tinte_dipinto"])))])
            us = 0.8 * vrum(Uu.shape, 30, seme + 4) + 1.5 * smooth(0.25, 0.0, Vv) * USURA; pit = smooth(2.1 - 0.3 * ETA, 1.7 - 0.3 * ETA, us)
            col = col * (1 - pit[..., None]) + tin * pit[..., None]
        elif finitura == "annerito": col = col * 0.55
        elif finitura == "intagliato" and not stecche:
            d = np.hypot(Uu - w / 2, Vv - h * 0.7); ro = smooth(0.07, 0.06, d) * (0.5 + 0.5 * np.cos(np.arctan2(Vv - h * 0.7, Uu - w / 2) * 6))
            dep -= 0.004 * ro; col *= (1 - 0.25 * ro[..., None])
        fc = ferro_col(FE, Uu, Vv, seme + 1, 0.3 + 0.3 * ETA); davanti_d, davanti_c = dep.copy(), col.copy()
        if not stecche:
            for zq in (0.12 * h + 0.03, h - 0.12 * h - 0.03): fascia(Uu, Vv, davanti_d, davanti_c, [(0.0, zq), (w * 0.75, zq)], 0.032, 0.005, fc)
        dd, cc = dep.copy(), col.copy(); ch, dh = legno(Uu, Vv, LG, seme + 9, verticale=False, eta=ETA)
        if not stecche:
            for zq in (0.15 * h, 0.85 * h): stampa(dd, cc, (np.abs(Vv - zq) < 0.035).astype(float), 0.02 + dh, ch)
        return Uu, Vv, davanti_d, davanti_c, dd, cc

    def posa_anta(nome, w, h, O, ax, ay, an, seme, stecche=False, sp=0.03):
        Uu, Vv, d1, c1, d2, c2 = anta(nome, w, h, seme, stecche)
        O = np.array(O, float); an = np.array(an, float)
        lastra(nome + "_davanti", Uu, Vv, d1, c1, piazza(O, ax, ay, an), 0.3)
        lastra(nome + "_dietro", Uu, Vv, d2, c2, piazza(O - an * sp + np.array(ax) * w, -np.array(ax, float), ay, -an), 0.3)

    pende = addosso == "scuro_che_pende"
    for gi, cx in enumerate(centri):
        x_l, x_r, zb, zt = cx - W / 2, cx + W / 2, DAV, DAV + H
        if forma in ("ad_arco", "bifora"): zt = DAV + H - W / 2 * (0.5 if forma == "bifora" else 1.0)
        hs = zt - zb + (W / 2 if forma == "ad_arco" else 0)
        if scuri in ("due_ante_esterne", "a_stecche_inclinate"):
            st = scuri == "a_stecche_inclinate"; wa = W / 2
            # ante aperte contro il muro: cardini sugli spigoli della luce, l'anta sta sulla faccia
            posa_anta(f"scuro_{gi}_s", wa, hs, (x_l - 0.005, -0.035, zb), (-1, 0, 0), (0, 0, 1), (0, -1, 0), SEME + 700 + gi, st)
            if pende and gi == 0:
                a = math.radians(12); O = (x_r + 0.005, -0.035, zb - 0.06)
                posa_anta(f"scuro_{gi}_d", wa, hs, O, (math.cos(a), 0, -math.sin(a)), (math.sin(a), 0, math.cos(a)), (0, -1, 0), SEME + 710 + gi, st)
                R.registro["segni"]["scuro_che_pende"] = True
            else:
                posa_anta(f"scuro_{gi}_d", wa, hs, (x_r + 0.005, -0.035, zb), (1, 0, 0), (0, 0, 1), (0, -1, 0), SEME + 710 + gi, st)
        elif scuri == "un_anta_interna":
            a = math.radians(70 if not pende else 40)               # aperta verso l'interno contro lo sguancio
            posa_anta(f"scuro_{gi}", W - 0.01, hs, (x_l, SP - 0.02, zb), (math.cos(a), math.sin(a), 0), (0, 0, 1), (math.sin(a), -math.cos(a), 0), SEME + 720 + gi)
        elif scuri == "anta_a_ribalta_in_alto":
            a = math.radians(55); h_ = hs
            O = (x_l, -0.012, zt)
            posa_anta(f"scuro_{gi}", W, h_, (x_l, -0.035 - h_ * math.sin(a), zt - h_ * math.cos(a)), (1, 0, 0), (0, math.sin(a), math.cos(a)), (0, -math.cos(a), math.sin(a)), SEME + 730 + gi)
            if "asta_dello_scuro" in accessori:
                cubo(f"asta_{gi}", 0.025, 0.025, h_ * 0.9, (cx, -h_ * math.sin(a) * 0.5, zb + 0.0 + (zt - h_ * math.cos(a) - zb) / 2 + 0.02), lambda U_, V_, s: tex_legno(U_, V_, s), SEME + 740)
        elif scuri == "anta_a_ribalta_in_basso_da_banco":
            posa_anta(f"banco_{gi}", W, hs * 0.6, (x_l, -0.035, zb), (1, 0, 0), (0, -1, 0), (0, 0, 1), SEME + 750 + gi)
            for s in (x_l + 0.1, x_r - 0.1):
                cubo("mensola_banco", 0.05, hs * 0.5, 0.05, (s, -hs * 0.27, zb - 0.06), lambda U_, V_, s_: tex_legno(U_, V_, s_), SEME + 760)
        elif scuri == "scorrevole":
            posa_anta(f"scuro_{gi}", W * 0.9, hs, (x_r - W * 0.35, -0.03, zb), (1, 0, 0), (0, 0, 1), (0, -1, 0), SEME + 770 + gi)
            for zr in (zb - 0.03, zb + hs + 0.03):
                cubo(f"guida_{gi}", W * 2.1, 0.05, 0.04, (cx + W * 0.4, -0.025, zr), lambda U_, V_, s: tex_legno(U_, V_, s, False), SEME + 780)
        if scuri in ("due_ante_esterne", "a_stecche_inclinate") and "asta_dello_scuro" in accessori:      # ganci che tengono aperti gli scuri
            for s in (x_l - W / 2 - 0.02, x_r + W / 2 + 0.02):
                bpy.ops.mesh.primitive_cylinder_add(radius=0.006, depth=0.09, location=(s, -0.05, zb + hs * 0.5), rotation=(math.pi / 2, 0, 0))
        # cose sul davanzale e attorno
        if cornice == "davanzale_sporgente" or "vaso_o_cassetta_di_fiori" in accessori or "mensola_per_il_pane" in accessori:
            cubo(f"davanzale_{gi}", W + 0.2, 0.16, 0.06, (cx, -0.05, DAV - 0.03), tex_pietra, SEME + 800 + gi)
        if "vaso_o_cassetta_di_fiori" in accessori:
            cubo(f"cassetta_{gi}", W * 0.85, 0.14, 0.12, (cx, -0.08, DAV + 0.06), lambda U_, V_, s: tex_legno(U_, V_, s, False), SEME + 810)
            r = np.random.default_rng(SEME + 811)
            for k in range(40):
                bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=r.uniform(0.02, 0.04), location=(cx + r.uniform(-W * 0.4, W * 0.4), -0.08 + r.normal(0, 0.03), DAV + 0.13 + abs(r.normal(0, 0.05))))
                o = bpy.context.active_object; mt = bpy.data.materials.new("fiore"); mt.use_nodes = True
                cfi = REG["fiori"][k % len(REG["fiori"])] if k % 3 == 0 else REG["verde"][k % len(REG["verde"])]
                mt.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*lin(cfi), 1); o.data.materials.append(mt)
        if "mensola_per_il_pane" in accessori:
            cubo(f"mensola_pane_{gi}", W * 0.8, 0.22, 0.03, (cx, -0.13, DAV - 0.25), lambda U_, V_, s: tex_legno(U_, V_, s, False), SEME + 820)
            for k in range(2):
                bpy.ops.mesh.primitive_uv_sphere_add(radius=0.07, location=(cx - 0.1 + 0.2 * k, -0.13, DAV - 0.2))
                o = bpy.context.active_object; o.scale = (1.3, 1, 0.6); mt = bpy.data.materials.new("pane"); mt.use_nodes = True
                mt.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*lin([0.6, 0.38, 0.18]), 1); o.data.materials.append(mt)
        if "gabbia_d_uccello" in accessori and gi == 0:
            bpy.ops.mesh.primitive_cylinder_add(radius=0.1, depth=0.22, vertices=14, location=(x_r + 0.25, -0.18, DAV + H * 0.7))
            o = bpy.context.active_object; w_ = o.modifiers.new("fili", "WIREFRAME"); w_.thickness = 0.005
            bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier=w_.name)
            mt = bpy.data.materials.new("gabbia"); mt.use_nodes = True; mt.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*lin([0.45, 0.35, 0.22]), 1); o.data.materials.append(mt)
            cubo("braccio_gabbia", 0.03, 0.2, 0.03, (x_r + 0.25, -0.09, DAV + H * 0.7 + 0.2), lambda U_, V_, s: tex_legno(U_, V_, s), SEME + 830)
        if "panni_stesi_sotto" in accessori and gi == 0:
            zc = DAV - 0.08
            bpy.ops.mesh.primitive_cylinder_add(radius=0.006, depth=W + 0.6, location=(cx, -0.2, zc), rotation=(0, math.pi / 2, 0))
            r = np.random.default_rng(SEME + 840)
            for k in range(3):
                pw, ph = r.uniform(0.25, 0.4), r.uniform(0.35, 0.6); Uu, Vv = griglia(pw, ph, 0.006)
                tin = lin(REG["panni"][int(r.integers(len(REG["panni"])))]); pie = 0.015 * np.sin(Uu / 0.06 * 2 * math.pi + r.uniform(0, 6))
                cc = tin * (0.85 + 0.15 * smooth(-0.01, 0.01, pie) + 0.04 * vrum(Uu.shape, 5, SEME + k))[..., None]
                x0p = cx - W / 2 - 0.25 + k * (W + 0.5) / 3
                lastra(f"panno_{k}", Uu, Vv, pie, cc, lambda U_, V_, d, x0p=x0p: np.stack([x0p + U_, -0.2 - d + 0 * U_, zc - ph + V_], -1), 0.3)
        if "sedili_di_pietra_nello_sguancio" in accessori:
            for s in (-1, 1):
                cubo(f"sedile_{gi}_{s}", 0.35, SP * 0.5, 0.45, (cx + s * (W / 2 + np.tan(STR) * SP * 0.8 - 0.12), SP * 0.78, max(DAV - 0.45, 0.0) + 0.225), tex_pietra, SEME + 850 + s)
    if attorno == "insegna_o_tenda_sopra":
        a = math.radians(30); lt = W + 0.5; pt = 0.6; zt_ = DAV + H + 0.25
        Uu, Vv = griglia(lt, pt, 0.006); righe_ = (np.floor(Uu / 0.14) % 2).astype(bool)
        cc = np.where(righe_[..., None], lin(REG["tenda"][0]), lin(REG["tenda"][1])) * (0.9 + 0.1 * vrum(Uu.shape, 10, SEME))[..., None]
        orlo = Vv < pt - 0.0 - 0.03 * (np.sin(Uu / 0.07 * math.pi) > 0)
        lastra("tenda_sopra", Uu, Vv, 0.004 * np.sin(Uu / 0.14 * math.pi), cc, lambda U_, V_, d: np.stack([U_ - lt / 2 + centri[0], -V_ * math.cos(a), zt_ - V_ * math.sin(a) + d], -1), 0.3, maschera=orlo)
    if addosso == "ragnatele":
        cx, zc = centri[0] + W / 2 - 0.01, DAV + H - 0.01
        Uu, Vv = griglia(0.22, 0.22, 0.0025); a_ = np.arctan2(Vv, Uu); rr = np.hypot(Uu, Vv)
        fil = (np.abs(((a_ / (math.pi / 2)) * 6) % 1 - 0.5) > 0.47) | (np.abs((rr / 0.03) % 1 - 0.5) > 0.46)
        m = fil & (rr < 0.21)
        lastra("ragnatela", Uu, Vv, np.zeros(Uu.shape), np.ones(Uu.shape + (3,)) * 0.8, lambda U_, V_, d: np.stack([cx - U_, SP * 0.3 + 0 * U_, zc - V_], -1), 1.0, maschera=m, norm=False)

    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "finestra.blend"))
    G = REG["variabili"]["gruppi"]
    def voce(nome, valore, st=None):
        if st is None: st = "non si applica" if valore in (None, []) else "costruito"
        return {"variabile": G[nome], "valore": valore, "stato": st, "valori_non_costruibili": []}
    R.registro["variabili"] = {k: voce(k, v) for k, v in {"forma": forma, "chiusura": luce, "scuri": scuri, "cornice": cornice,
                               "accessori": accessori or ["nessuno"], "addosso": addosso, "attorno": attorno, "legno": legno_id, "finitura": finitura}.items()}
    t_ = lambda s: (s or "").replace("_", " ")
    righe = [f"{W:.2f} × {H:.2f} m, davanzale {DAV:.2f} · muro {t_(muro_tipo)}",
             " · ".join(x for x in (t_(forma), t_(luce), ("scuri: " + t_(scuri)) if scuri != "nessuno" else None) if x),
             " · ".join(x for x in (LG["titolo"], t_(finitura), t_(cornice) if cornice != "nessuna" else None) if x),
             ", ".join(t_(x) for x in accessori + ([addosso] if addosso != "niente" else []) + ([attorno] if attorno != "muro_pieno" else []))]
    json.dump({"seme": SEME, "forma": forma, "regole": R.registro, "avvisi": avvisi + list(R.avvisi), "righe_pezzo": [x for x in righe if x],
               "ingombro_m": [round(Lw, 3), round(SP + 0.4, 3), round(Hw, 3)]},
              open(os.path.join(OUT, "finestra.json"), "w"), indent=1, ensure_ascii=False, default=float)
    print("FINESTRA OK", forma, luce, scuri, cornice, accessori, addosso, attorno, legno_id, finitura, muro_tipo)
