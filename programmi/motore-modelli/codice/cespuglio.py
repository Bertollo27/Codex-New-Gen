# Cespuglio a regole (25/12), pezzo della libreria di regole. Thread «Creare alberi e cespugli del villaggio».
# Variabili dalla scheda ricerca-reale/schede-variabili/cespuglio.json (specie, forma, stagione, dettagli, addosso, dove,
# foglia); numeri e tabelle in regole/cespuglio.json; geometria comune in vegetali.py. Lo studio E112 ha trovato un solo
# cespuglio intero nelle scansioni libere: le forme vengono da fonti canoniche (flore, guide alle siepi, foto delle specie).
# Catena: scelte → misure (altezza, larghezza dalla specie e dalla forma) → struttura della specie (canne arcuate, polloni
# dritti, rami intricati per colonizzazione dello spazio, verghe, steli, fronde) → carte di foglie della stagione → fiori e
# bacche in 3D → spine → addosso (neve, nidi, rampicante, ragnatele, panni stesi) → dove (siepe, muro, fosso, rovine…).
# Uso: python3 cespuglio.py SEME CARTELLA   (SCHEDE='{"specie":"rovo","stagione":"con_bacche"}')
#  -> CARTELLA/cespuglio.blend + cespuglio.json
# Per altri pezzi: crea_semplice(seme, racc, x, y, stagione) (albero.py, al piede) e costruisci(...) per le scene.
import os, sys, json
import numpy as np
QUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, QUI)
from regole import Regole, RICERCA
import vegetali as vg

PEZZO = "cespuglio"
DETTAGLIO = 1.0       # le scene con molti cespugli (siepi del frutteto, sterpaglie) riducono fiori e carte della pelle

def _rz(a):
    c, s = np.cos(a), np.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])

def _norm(v): return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)

STAGIONE_DA_SCENA = {"primavera": "in_fiore", "estate": "verde", "autunno": "con_bacche", "inverno": "spoglio"}

def scegli(R, sv, forzate, scale):
    D = R.dati; nc = D["variabili"]["non_costruibili"]; s = {}
    def una(nome, sez, vid, escludi=(), ammessi=None):
        if nome in forzate: return forzate[nome]
        return vg.estrai(R.caso("var:" + nome), vg.pesi_variabile(vg.variabile(sv, sez, vid), scale), ammessi=ammessi, escludi=tuple(nc.get(nome, [])) + tuple(escludi))
    def piu(nome, sez, vid, nessuno, massimo, p_secondo, escludi=()):
        if nome in forzate: v = forzate[nome]; return list(v) if isinstance(v, list) else [v]
        r = R.caso("var:" + nome); pw = vg.pesi_variabile(vg.variabile(sv, sez, vid), scale)
        out = [vg.estrai(r, pw, escludi=escludi)]
        while len(out) < massimo and r.random() < p_secondo:
            x = vg.estrai(r, pw, escludi=tuple(escludi) + tuple(out) + ((nessuno,) if nessuno else ()))
            if x not in out: out.append(x)
        return [x for x in out if x != nessuno]
    s["specie"] = una("specie", "forma_base", "specie"); SP = D["specie"][s["specie"]]
    amm = D["specie_e_forme"].get(s["specie"])
    esc_f = () if SP.get("potabile") else ("potato_a_forma",)
    s["forma"] = una("forma", "forma_base", "forma", escludi=esc_f, ammessi=amm)
    if "stagione" in forzate and forzate["stagione"] in STAGIONE_DA_SCENA: forzate = {**forzate, "stagione": STAGIONE_DA_SCENA[forzate["stagione"]]}
    es = []
    if SP.get("sempreverde"): es += ["foglie_rosse_o_gialle"]
    if not SP.get("bacche"): es += ["con_bacche"]
    if not (SP.get("fiori") or SP.get("fiori_lungo") or SP.get("ombrelle") or SP.get("fiori_amenti")): es += ["in_fiore"]
    s["stagione"] = una("stagione", "forma_base", "stagione", escludi=tuple(es))
    ed = []
    if not SP.get("spine"): ed.append("spine")
    if SP["struttura"] in ("fronde", "steli"): ed += ["rami_morti_dentro"]
    if s["forma"] in ("potato_a_siepe", "potato_a_forma"): ed += ["polloni_attorno"]
    s["dettagli"] = piu("dettagli", "struttura", "dettagli", None, 2, 0.35, escludi=tuple(ed))
    if SP.get("spine") and "spine" not in s["dettagli"] and "dettagli" not in forzate: s["dettagli"].append("spine")     # specie_unica: le spine vengono dalla specie
    ea = []
    if s["stagione"] != "spoglio" and not SP.get("sempreverde"): pass
    if SP["struttura"] in ("fronde", "steli"): ea += ["nidi", "panni_o_pelli_ad_asciugare"]
    if not SP.get("bacche") and not SP.get("fiori"): ea += ["fiori_o_bacche"]
    s["addosso"] = piu("addosso", "sopra_addosso", "addosso", "niente", 2, 0.3, escludi=tuple(ea))
    ev = []
    if s["forma"] == "potato_a_forma": ev += ["margine_del_bosco", "lungo_il_fosso", "fra_le_rovine"]
    s["dove"] = una("dove", "attorno", "dove", escludi=tuple(ev))
    s["foglia"] = forzate.get("foglia") or SP["foglia_tipo"]
    return s

# ------------------------------------------------------------------------------------------------ pezzi piccoli
def _sfera(centri, raggi, sudd=1):
    import trimesh
    ic = trimesh.creation.icosphere(subdivisions=sudd); v0 = np.array(ic.vertices); f0 = np.array(ic.faces)
    n = len(centri); raggi = np.asarray(raggi, float).reshape(n, -1)
    if raggi.shape[1] == 1: raggi = np.repeat(raggi, 3, 1)
    V = (np.asarray(centri)[:, None, :] + v0[None] * raggi[:, None, :]).reshape(-1, 3)
    F = (np.arange(n)[:, None, None] * len(v0) + f0[None]).reshape(-1, 3); return V, F, len(v0), v0

def _bacche(punti, B, rng, maturi=1.0):
    """Bacche in 3D: grappoli attorno ai punti d'attacco. mora = drupeole (bitorzoli), pruina = velo chiaro, nocciola = guscio con cupola,
    cinorrodo = ovale con la corona scura in punta, ombrella = grappolo pendente di bacchine."""
    VV, FF, CC, n = [], [], [], 0
    pal = np.array(B["colori"]); d = B["d_m"]
    for p in punti:
        k = int(rng.integers(B["grappolo"][0], B["grappolo"][1] + 1))
        if B["forma"] == "ombrella":     # sambuco: raggi che pendono da un punto, bacchine in fondo
            dirs = _norm(rng.normal(0, 1, (k, 3)) * [1, 1, 0.3] + [0, 0, -1.2]); cen = p + dirs * rng.uniform(0.04, 0.11, (k, 1))
        else: cen = p + rng.normal(0, d * 0.9, (k, 3)) * [1, 1, 0.6] - [0, 0, d]
        allunga = {"cinorrodo": 1.45, "nocciola": 1.2, "baccello": 6.0}.get(B["forma"], 1.0)
        rr = np.c_[np.full(k, d / 2), np.full(k, d / 2), np.full(k, d / 2 * allunga)] * rng.uniform(0.85, 1.15, (k, 1))
        V, F, nv, v0 = _sfera(cen, rr, 1 if B["forma"] in ("mora", "nocciola", "cinorrodo") else 0)
        if B["forma"] == "mora":       # drupeole: bitorzoli regolari
            bz = (np.cos(9 * np.arctan2(v0[:, 1], v0[:, 0])) * np.cos(7 * np.arccos(np.clip(v0[:, 2], -1, 1)))) * 0.5 + 0.5
            C0 = np.repeat(cen, nv, 0); V = C0 + (V - C0) * (1 + 0.12 * np.tile(bz, k))[:, None]
        scelta = rng.random(k) < maturi
        c = np.where(scelta[:, None], pal[0], pal[min(1, len(pal) - 1)] if B["forma"] != "mora" else pal[rng.integers(1, len(pal), k)]) * rng.uniform(0.85, 1.12, (k, 1))
        C = np.repeat(c, nv, 0)
        if B["forma"] == "pruina": C = C * 0.7 + np.array([0.55, 0.58, 0.68]) * 0.3
        if B["forma"] == "cinorrodo": C[np.tile(v0[:, 2] > 0.85, k)] = [0.15, 0.08, 0.05]
        if B["forma"] == "nocciola": C[np.tile(v0[:, 2] < -0.1, k)] = np.array([0.45, 0.55, 0.22])        # cupola verde frangiata sotto
        VV.append(V); FF.append(F + n); CC.append(C); n += len(V)
    if not VV: return np.zeros((0, 3)), np.zeros((0, 3), int), np.zeros((0, 3))
    return np.vstack(VV), np.vstack(FF), np.vstack(CC)

def _fiori_3d(punti, colori, rng, grande=False):
    """Fiori a 5 petali in 3D (rosa canina: grandi; rovo, biancospino, prugnolo: piccoli) col bottone giallo in mezzo."""
    VV, FF, CC, n = [], [], [], 0
    for p in punti:
        nr = _norm(np.r_[rng.normal(0, 0.6, 2), 1.0]); up = np.array([1.0, 0, 0]) if abs(nr[2]) < 0.9 else np.array([0, 1.0, 0])
        x = _norm(np.cross(up, nr)); y = np.cross(nr, x); R_ = (0.025 if grande else 0.009) * rng.uniform(0.85, 1.15)
        c = np.array(colori[int(rng.integers(len(colori)))])
        pts = [p + nr * 0.002]; col = [np.array([0.95, 0.8, 0.2])]
        for k in range(5):
            for a_, rr in ((k * 2 * np.pi / 5 - 0.5, 0.75), (k * 2 * np.pi / 5, 1.0), (k * 2 * np.pi / 5 + 0.5, 0.75)):
                pts.append(p + (x * np.cos(a_) + y * np.sin(a_)) * R_ * rr + nr * R_ * 0.15 * rr); col.append(c)
        V = np.array(pts); F = np.array([[0, 1 + i, 1 + (i + 1) % 15] for i in range(15)]) + n
        VV.append(V); FF.append(F); CC.append(np.array(col)); n += len(V)
    if not VV: return np.zeros((0, 3)), np.zeros((0, 3), int), np.zeros((0, 3))
    return np.vstack(VV), np.vstack(FF), np.vstack(CC)

def _spine(tubi, rng, quante_per_m=22, lunghe=0.006):
    """Aculei: coni a 3 lati lungo canne e rami, piegati verso la base (come nei rovi e nelle rose)."""
    VV, FF, n = [], [], 0
    for P, r in tubi:
        seg = np.diff(P, axis=0); L = np.linalg.norm(seg, axis=1)
        for i in range(len(seg)):
            if r[i] < 0.0025: continue
            for _ in range(rng.poisson(L[i] * quante_per_m)):
                t = rng.random(); c = P[i] + seg[i] * t; d = seg[i] / (L[i] + 1e-9)
                a = rng.uniform(0, 6.28); up = np.array([0, 0, 1.0]) if abs(d[2]) < 0.9 else np.array([1.0, 0, 0])
                x = _norm(np.cross(up, d)); y = np.cross(d, x); out = x * np.cos(a) + y * np.sin(a)
                base = c + out * r[i]; tip = base + (out - d * 0.6) * lunghe * rng.uniform(0.7, 1.4) * (1 + r[i] * 60)
                w = r[i] * 0.6; b3 = [base + (x * np.cos(a + k * 2.1) + y * np.sin(a + k * 2.1)) * w * 0.5 + d * w * (k - 1) for k in range(3)]
                VV.append(np.array(b3 + [tip])); FF.append(np.array([[0, 1, 3], [1, 2, 3], [2, 0, 3]]) + n); n += 4
    if not VV: return np.zeros((0, 3)), np.zeros((0, 3), int)
    return np.vstack(VV), np.vstack(FF)

# ------------------------------------------------------------------------------------------------ cespuglio
def crea(R, s, racc, ox=0.0, oy=0.0, ground=True, rot_z=0.0, scala_dettaglio=1.0):
    D = R.dati; SP = D["specie"][s["specie"]]; FO = D["forme"][s["forma"]]; col = D["colori"]
    tag = str(round(ox, 2)) + "_" + str(round(oy, 2))
    rg = R.caso("misure:" + tag); rng = R.caso("forma:" + tag)
    sp, forma, stg, det, add = s["specie"], s["forma"], s["stagione"], s["dettagli"], s["addosso"]
    T = lambda V: np.asarray(V) @ _rz(rot_z).T + [ox, oy, 0]
    mis = {}
    H = rg.uniform(*SP["alto_m"]); W = H * rg.uniform(*SP["larga_su_H"]); Lx = W; Ly = W * rg.uniform(0.8, 1.0)
    inv = FO["involucro"]
    if inv == "siepe": Lx = rg.uniform(*FO["lungo_m"]); Ly = rg.uniform(*FO["largo_m"]); H = float(np.clip(H, *FO["alto_m"]))
    if inv == "forma": H = rg.uniform(0.7, 1.5); Lx = Ly = H * (rg.uniform(0.9, 1.05) if rg.random() < 0.6 else 0.7); forma_geo = "palla" if Lx >= H * 0.85 else "cono"
    mis.update({"alto_m": round(H, 2), "largo_x_m": round(Lx, 2), "largo_y_m": round(Ly, 2)})
    spoglio = stg == "spoglio" and not SP.get("sempreverde") and not SP.get("semi_sempreverde")
    secco = stg == "spoglio" and SP["struttura"] in ("fronde", "steli")
    # involucro: dentro(p) per gli attrattori e il taglio delle siepi
    lob = rng.normal(0, 1, (5, 4))
    def dentro(P):
        x, y, z = P[:, 0] / (Lx / 2), P[:, 1] / (Ly / 2), P[:, 2] / H
        if inv == "siepe": return (np.abs(x) < 0.98) & (np.abs(y) < 0.95) & (z > 0.05) & (z < 0.97)
        if inv == "forma":
            if forma_geo == "palla": return (x * x + y * y + (2 * z - 1) ** 2) < 0.92
            return (np.sqrt(x * x + y * y) < (1 - z) * 0.95) & (z > 0.03)
        r = np.sqrt(x * x + y * y)
        if inv == "cupola": return (r * r + (z / 1.0) ** 2 < 1) & (z > 0.06)
        if inv == "fontana": prof = np.clip(0.25 + 0.75 * np.sin(np.pi * np.clip(z * 0.85 + 0.15, 0, 1)), 0, 1); return (r < prof) & (z > 0.1)
        rr = 1 + 0.18 * sum(lob[k, 0] * np.cos((k + 1) * np.arctan2(y, x) + lob[k, 1]) for k in range(3)) / 3
        return (r * r / rr ** 2 + ((z - 0.45) / 0.6) ** 2 < 1) & (z > 0.04)
    struttura = SP["struttura"]
    if inv in ("siepe", "forma"): struttura = "rami"
    tubi = []           # (punti, raggi) dei legni, per la corteccia e le spine
    punte = []          # (punto, direzione) dove attaccano le carte di foglie
    # ------------------------------------------------ struttura della specie
    nbase = 1 if "molti_fusti_dalla_base" not in det and struttura == "rami" and sp == "biancospino" and rg.random() < 0.4 else None
    if struttura == "canne":     # canne arcuate che ricadono e radicano in punta (rovo, rosa)
        for k in range(int(rg.integers(*SP["canne"]) * FO["densita"] * 1.6)):
            a = rg.uniform(0, 2 * np.pi); d = np.array([np.cos(a) * Lx / W, np.sin(a) * Ly / W, 0]); p0 = d * rg.uniform(0, 0.15) * W
            alto = H * rg.uniform(0.55, 1.05); lungo = W / 2 * rg.uniform(0.6, 1.15); t = np.linspace(0, 1, 16)
            giu = rg.uniform(0.0, 1.0) if inv != "fontana" else rg.uniform(0.6, 1.0)
            z = np.clip(alto * t * (2 - t) * (1 - giu * t ** 3) * 1.15, 0, None)      # sale e ricade: con giu = 1 la punta tocca terra
            P = p0 + np.c_[d[0] * lungo * t, d[1] * lungo * t, z] + rng.normal(0, 0.03, (16, 3)) * t[:, None] * W * 0.1
            r = np.maximum(rg.uniform(0.004, 0.009) * (1 - 0.7 * t), 0.0018); tubi.append((P, r))
            for u in np.arange(0.18, 1.0, 0.05):       # getti laterali con le foglie sul lato alto
                i = int(u * 15); dd = _norm(P[min(i + 1, 15)] - P[i]); lat = _norm(np.cross(dd, [0, 0, 1.0])) * (1 if rng.random() < 0.5 else -1)
                q0 = P[i]; q1 = q0 + _norm(dd * 0.4 + lat * 0.6 + [0, 0, 0.5]) * rg.uniform(0.12, 0.35); tubi.append((np.array([q0, q1]), np.array([r[i] * 0.5, 0.0015])))
                punte.append((q1, _norm(q1 - q0)))
            punte.append((P[-1], _norm(P[-1] - P[-2])))
    elif struttura in ("polloni", "arcuati", "verghe"):     # polloni dritti a vaso (nocciolo), rami arcuati (sambuco), verghe (ginestra)
        nmin, nmax = SP.get("polloni", SP.get("verghe", [8, 20]))
        for k in range(max(3, int(rg.integers(nmin, nmax + 1) * FO["densita"] * (1.5 if struttura == "arcuati" else 1.0)))):
            a = rg.uniform(0, 2 * np.pi); inc = np.radians(rg.uniform(8, 35) if struttura != "arcuati" else rg.uniform(20, 45))
            dv = np.array([np.cos(a) * np.sin(inc), np.sin(a) * np.sin(inc), np.cos(inc)]); L = H * rg.uniform(0.7, 1.05) / max(np.cos(inc), 0.4)
            t = np.linspace(0, 1, 14); curva = (0.12 if struttura == "arcuati" else 0.04) * L * t ** 2
            P = np.r_[rng.normal(0, 0.08, 2) * W * 0.1, 0.0][None] + dv[None] * (L * t)[:, None] + np.c_[dv[0] * curva * 1.5, dv[1] * curva * 1.5, -curva * 1.8]
            P[:, 2] = np.maximum(P[:, 2], 0.0)
            rb = (0.012 + 0.025 * H / 6) if struttura != "verghe" else rg.uniform(0.003, 0.006)
            r = np.maximum(rb * (1 - 0.8 * t), 0.0018); tubi.append((P, r))
            n_lat = int(L / (0.25 if struttura != "verghe" else 0.2))
            for j in range(n_lat):
                u = 0.3 + 0.68 * (j + rng.uniform(0, 0.5)) / max(n_lat, 1); i = min(int(u * 13), 12); dd = _norm(P[i + 1] - P[i])
                lat = _norm(np.cross(dd, rng.normal(0, 1, 3))); Ll = (0.25 + 0.6 * (1 - u)) * W * 0.3 * rg.uniform(0.7, 1.2)
                q1 = P[i] + _norm(dd * 0.6 + lat * 0.8) * Ll; q1[2] -= Ll * (0.1 if struttura == "arcuati" else 0.03)
                tubi.append((np.array([P[i], (P[i] + q1) / 2 + [0, 0, Ll * 0.08], q1]), np.array([r[i] * 0.45, r[i] * 0.3, 0.0015])))
                punte.append((q1, _norm(q1 - P[i])))
                if struttura != "verghe": punte.append(((P[i] + q1) / 2, _norm(q1 - P[i] + lat * 0.5)))
                if struttura != "verghe":       # rametti di 2° ordine lungo il getto: nocciolo e sambuco sono pieni di foglie fino in punta,
                    dl = _norm(q1 - P[i])          # non solo all'attacco e in cima al getto (prima venivano spogli: ~1/10 delle carte del biancospino)
                    for kk in range(max(2, int(Ll / 0.14))):
                        v = (kk + 1) / (max(2, int(Ll / 0.14)) + 1); q = P[i] + (q1 - P[i]) * v
                        sd = _norm(np.cross(dl, rng.normal(0, 1, 3))); tip = q + _norm(dl * 0.5 + sd * 0.8 + [0, 0, 0.15]) * Ll * rg.uniform(0.15, 0.35)
                        tubi.append((np.array([q, tip]), np.array([max(r[i] * 0.2, 0.0015), 0.001])))
                        punte.append((tip, _norm(tip - q))); punte.append(((q + tip) / 2, _norm(tip - q + dl * 0.5)))
            punte.append((P[-1], dv))
    elif struttura == "steli":       # ortica: steli dritti fitti, foglie opposte lungo lo stelo
        for k in range(int(rg.integers(*SP["steli"]) * FO["densita"])):
            p0 = np.r_[rng.normal(0, 0.25, 2) * [Lx, Ly], 0]; L = H * rg.uniform(0.6, 1.05); t = np.linspace(0, 1, 8)
            P = p0 + np.c_[rng.normal(0, 0.02, 8).cumsum(), rng.normal(0, 0.02, 8).cumsum(), L * t]
            tubi.append((P, np.full(8, 0.003) * (1 - 0.5 * t)))
            for u in np.linspace(0.25, 1.0, 6): i = min(int(u * 7), 7); punte.append((P[i], _norm(np.r_[rng.normal(0, 1, 2), 0.6])))
    elif struttura == "fronde": pass
    else:       # rami intricati: colonizzazione dello spazio dentro l'involucro, da 1 o più fusti alla base
        G = vg.Grafo(); sorg = []
        nf = 1 if nbase else int(rg.integers(3, 9) if "molti_fusti_dalla_base" in det or sp in ("prugnolo", "bosso") else rg.integers(2, 5))
        for k in range(nf):
            a = rg.uniform(0, 6.28); p0 = np.array([np.cos(a), np.sin(a), 0]) * rg.uniform(0, 0.12) * min(Lx, Ly)
            i0 = G.nodo(p0, -1, 0); sorg.append(i0)
        nA = int(np.clip(Lx * Ly * H * 900 * FO["densita"], 600, 6000)); A = []
        lo = np.array([-Lx / 2, -Ly / 2, 0]); hi = np.array([Lx / 2, Ly / 2, H])
        while len(A) < nA:
            Q = rng.uniform(lo, hi, (nA, 3)); A.extend(Q[dentro(Q)])
        A = np.array(A[:nA]); passo = float(np.clip(H / 22, 0.04, 0.12))
        vg.colonizza(G, A, passo, passo * 7, passo * 1.6, rng, tropismo=(0, 0, 1.0), storto=0.35, sorgenti=sorg, peso_tropismo=0.2, max_iter=300)
        P, par, tipo = G.array(); r = vg.raggi_tubi(par, 0.0015, leo=1.0)
        rmax = SP.get("ramo_d", None) or float(np.clip(0.008 + 0.012 * H, 0.008, 0.05)) / np.sqrt(nf)
        k_ = rmax / max(r[sorg].max(), 1e-6); r = np.maximum(0.0015 + (r - 0.0015) * k_, 0.0015)
        if inv in ("siepe", "forma"): r = np.minimum(r, 0.012)
        for c in vg.catene(par, r):
            if len(c) >= 2: tubi.append((P[c], r[c]))
        F_ = vg.figli_di(par)
        for i in range(len(P)):
            if (not F_[i] or (r[i] < 0.004 and rng.random() < 0.5)) and par[i] >= 0: punte.append((P[i], _norm(P[i] - P[par[i]])))
    mis["punte"] = len(punte)
    # rami morti dentro: stecchi grigi senza foglie (dettaglio)
    if "rami_morti_dentro" in det:
        for _ in range(int(rg.integers(6, 18))):
            p = np.r_[rng.normal(0, 0.15, 2) * [Lx, Ly], rng.uniform(0.1, 0.6) * H]; d = _norm(rng.normal(0, 1, 3) + [0, 0, 0.4]); L = rg.uniform(0.2, 0.6) * H
            tubi.append((np.array([p, p + d * L * 0.5 + rng.normal(0, 0.03, 3), p + d * L]), np.array([0.006, 0.004, 0.0015]), "morto"))
    # polloni attorno: piccoli getti che spuntano a 0,5-2 m dal cespuglio (prugnolo, nocciolo)
    if "polloni_attorno" in det:
        for _ in range(int(rg.integers(4, 12))):
            a = rg.uniform(0, 6.28); dd = max(Lx, Ly) / 2 + rg.uniform(0.3, 1.5); p = np.array([np.cos(a) * dd, np.sin(a) * dd, 0]); L = rg.uniform(0.25, 0.8)
            P = np.array([p, p + [rng.normal(0, 0.03), rng.normal(0, 0.03), L * 0.5], p + [rng.normal(0, 0.06), rng.normal(0, 0.06), L]])
            tubi.append((P, np.array([0.005, 0.0035, 0.0015]))); punte += [(P[-1], np.array([0, 0, 1.0])), (P[1], _norm(np.r_[rng.normal(0, 1, 2), 0.5]))]
    # ------------------------------------------------ legno: tubi con corteccia (tela) e colore della specie
    TM = 0.25; tipo_c = SP["corteccia"] if SP["corteccia"] in ("liscia", "ruvida_a_scaglie", "a_solchi") else "liscia"
    legno = np.array(SP["legno"]) * (0.55 if secco else 1.0) + (np.array([0.25, 0.2, 0.1]) if secco else 0)
    h_t, rgba = vg.tela_corteccia(R.caso("tela_legno"), tipo_c, legno * 1.1, 0.008, 1.5, metri=TM, px=256)
    mat_l = "corteccia:" + sp + ":" + tag; racc.tele[mat_l] = rgba
    VB, FB, CB, UB, nB = [], [], [], [], 0
    for tb_ in tubi:
        P, r = tb_[0], np.asarray(tb_[1], float); morto = len(tb_) > 2
        if len(P) < 2: continue
        r0 = float(r.max()); lati = int(np.clip(round(3 + 300 * r0), 3, 9)); passo_a = float(np.clip(r0 * 8, 0.04, 0.2))
        tb = vg.tubo(P, r, lati, passo_a, chiudi=True); V, F = vg.tubo_maglia(tb, 1.0)
        M, L = len(tb["C"]), len(tb["th"])
        U = np.repeat(tb["th"][None, :] / (2 * np.pi), M, 0) * max(1, int(round(2 * np.pi * r0 / TM + 0.5))); Vv = np.repeat(tb["s"][:, None], L, 1) / TM
        UV = np.c_[U.ravel(), Vv.ravel()]; cc = np.ones((M * L, 3)) * rng.uniform(0.85, 1.1)
        if morto: cc = cc * np.array([0.55, 0.53, 0.5]) / np.maximum(legno, 0.05) * 0.9
        cc *= (0.65 + 0.35 * np.clip(V[: M * L, 2] / max(H * 0.5, 0.2), 0, 1))[:, None]     # dentro e in basso più scuro
        if len(V) > M * L: cc = np.vstack([cc, cc[-1:]]); UV = np.vstack([UV, [[0.5, 0.5]]])
        VB.append(V); FB.append(F + nB); CB.append(np.clip(cc, 0, 2)); UB.append(UV); nB += len(V)
    if VB: racc.aggiungi(mat_l, T(np.vstack(VB)), np.vstack(FB), np.vstack(CB), np.vstack(UB))
    if "spine" in det and SP.get("spine"):
        Vs, Fs = _spine([(t[0], np.asarray(t[1])) for t in tubi if len(t) == 2], rng)
        if len(Vs): racc.aggiungi("spine", T(Vs), Fs, np.tile(np.array(SP["legno"]) * 0.8 + 0.1, (len(Vs), 1))); mis["spine"] = int(len(Fs) / 3)
    # ------------------------------------------------ foglie: carte della specie e della stagione
    CT = D["carte"]; nvar = CT["varianti_lato"]; cs = SP["colori"]; fl = SP["foglia_l_m"] * (0.75 if stg == "in_fiore" else 1.0)
    if stg in ("foglie_rosse_o_gialle",): palt = [np.array(c) for c in cs["autunno"]]
    elif stg == "in_fiore": palt = [np.array(cs["primavera"])]
    elif stg == "spoglio" and SP.get("semi_sempreverde"): palt = [np.array(cs["autunno"][0]) * 0.8, np.array(cs["estate"]) * 0.8]
    else: palt = [np.array(cs["estate"])]
    if secco: palt = [np.array(SP["secca"])]
    palt = [c * f for c in palt for f in (0.85, 1.0, 1.12)]
    fiorito = stg == "in_fiore" or ("fiori_o_bacche" in add and stg == "verde")
    senza_foglie = spoglio or (fiorito and SP.get("fiori_prima_delle_foglie")) or (fiorito and SP.get("fiori_amenti"))
    n_carte = 0
    if struttura == "fronde":
        import conifera as cf
        tela = cf.tela_felce(R.caso("tela_felce"), n=2, cella=256, colore=palt[1] if len(palt) > 1 else palt[0])
        mat = "fogliame:felce:" + tag; racc.tele[mat] = tela
        cb, ca, cn, cl = [], [], [], []
        for k in range(int(rg.integers(*SP["fronde"]) * FO["densita"])):
            a = rg.uniform(0, 6.28); ax = _norm(np.array([np.cos(a) * Lx / W, np.sin(a) * Ly / W, rg.uniform(0.3, 0.9) * (0.15 if secco else 1)]))
            cb.append(np.r_[rng.normal(0, 0.06, 2), 0]); ca.append(ax); cn.append(_norm(np.array([0, 0, 1.0]) - ax * 0.6 + rng.normal(0, 0.15, 3))); cl.append(H * rg.uniform(0.9, 1.4))
        Vc, Fc, UVc = vg.carte(np.array(cb), np.array(ca), np.array(cn), np.array(cl), np.full(len(cb), 0.8), rng.integers(0, 4, len(cb)), n=2, piega=0.12)
        racc.aggiungi(mat, T(Vc), Fc, np.ones((len(Vc), 3)) * rng.uniform(0.85, 1.05), UVc); n_carte = len(cb)
    elif punte:
        sag = _sagome()[SP["foglia"]]
        L_c = max(fl * CT["foglie_per_carta"], 0.2) * float(np.clip(H / 2.0, 0.7, 1.5))
        tela = vg.tela_fogliame(R.caso("tela"), sag, palt, fl / (fl * CT["foglie_per_carta"]) * 256, np.array(SP["legno"]) * 0.8, n=nvar, cella=CT["cella_px"],
                                opposte=SP.get("opposte", False), fiori=(SP.get("fiori") if fiorito else None),
                                foglie_per=SP.get("foglie_per", 1.0) * (0.0 if senza_foglie else 1.0), spoglio=bool(senza_foglie))
        mat = "fogliame:" + sp + ":" + tag; racc.tele[mat] = tela
        Pp = np.array([p for p, d in punte]); Dd = np.array([d for p, d in punte])
        rep = 2 if FO["densita"] >= 0.7 else 1
        Pp = np.repeat(Pp, rep, 0); Dd = np.repeat(Dd, rep, 0) + rng.normal(0, 0.35, (len(Pp), 3))
        if len(Pp) > CT["massimo"]:
            sel = rng.choice(len(Pp), CT["massimo"], replace=False); Pp, Dd = Pp[sel], Dd[sel]
        Lc = L_c * rng.uniform(0.8, 1.2, len(Pp))
        basi = Pp - _norm(Dd) * Lc[:, None] * 0.35
        if inv in ("siepe", "forma"):      # tosatura: la carta non esce dall'involucro e si gira verso fuori, le facce restano piatte
            fuori = _norm(np.c_[basi[:, 0] / (Lx / 2) ** 2, basi[:, 1] / (Ly / 2) ** 2, (basi[:, 2] - H / 2) / (H / 2) ** 2])
            Dd = _norm(Dd * 0.4 + fuori); Lc = Lc * 0.7
            ok = dentro(basi + _norm(Dd) * Lc[:, None]); basi = np.where(ok[:, None], basi, basi - _norm(Dd) * Lc[:, None] * 0.6)
        nrm = _norm(np.c_[basi[:, :2], np.full(len(basi), H * 0.5)] + rng.normal(0, 0.5, (len(basi), 3)))
        if inv in ("siepe", "forma") and not senza_foglie:    # pelle tosata: carte fitte stese sulle facce, girate verso fuori
            m = int(np.clip(2 * (Lx * Ly + 2 * H * (Lx + Ly)) * 90, 400, 6000)); Ps = _superficie(rng, m, Lx * 0.98, Ly * 0.98, H * 0.98, dentro) if inv not in ("siepe", "forma") else (_pelle_scatola(rng, m, Lx * 0.96, Ly * 0.93, H) if inv == "siepe" else _pelle_forma(rng, m, Lx * 0.96, Ly * 0.96, H, forma_geo))
            fu = _norm(np.c_[Ps[:, 0] / (Lx / 2) ** 2, Ps[:, 1] / (Ly / 2) ** 2, (Ps[:, 2] - H / 2) / (H / 2) ** 2 * (2.5 if inv == "siepe" else 1)])
            if inv == "siepe": fu = _norm(np.where(np.abs(fu) == np.abs(fu).max(1, keepdims=True), np.sign(fu), 0) + rng.normal(0, 0.25, fu.shape))
            tg = _norm(np.cross(fu, rng.normal(0, 1, fu.shape))); ls = L_c * rng.uniform(0.5, 0.8, len(Ps))
            basi = np.vstack([basi, Ps - tg * ls[:, None] * 0.5]); Dd = np.vstack([_norm(Dd), tg]); nrm = np.vstack([nrm, fu]); Lc = np.r_[Lc, ls]
        if inv in ("siepe", "forma") and not senza_foglie:     # dentro la siepe è buio: nucleo scuro che chiude i vuoti fra le carte
            V0, F0, nv0, v00 = _sfera(np.array([[0, 0, H * 0.5]]), np.array([[Lx * 0.44, Ly * 0.4, H * 0.45]]), 3)
            if inv == "siepe" or forma_geo == "cono":
                V0 = np.array([0, 0, H * 0.5]) + np.sign(V0 - [0, 0, H * 0.5]) * np.abs((V0 - [0, 0, H * 0.5]) / [Lx * 0.44, Ly * 0.4, H * 0.45]) ** (0.25 if inv == "siepe" else 1) * [Lx * 0.44, Ly * 0.4, H * 0.45]
                if inv != "siepe": V0[:, :2] *= np.clip(1 - V0[:, 2:3] / H, 0, 1) * 0.9     # il nucleo resta dentro il cono tosato
            racc.aggiungi("foglie", T(V0), F0, np.tile(np.array(cs["estate"]) * 0.45, (len(V0), 1)))
        Vc, Fc, UVc = vg.carte(basi, Dd, nrm, Lc, np.full(len(basi), CT["larga_su_lunga"]), rng.integers(0, nvar * nvar, len(basi)), n=nvar)
        rho = np.clip(np.sqrt((basi[:, 0] / (Lx / 2)) ** 2 + (basi[:, 1] / (Ly / 2)) ** 2 + ((basi[:, 2] - H * 0.5) / (H * 0.5)) ** 2), 0, 1.2)
        ombra = 0.6 + 0.45 * rho ** 1.2 + 0.1 * np.clip(basi[:, 2] / H, 0, 1)
        tinta = np.repeat(ombra * rng.uniform(0.88, 1.1, len(basi)), 6)[:, None] * np.ones(3); tinta[np.arange(len(Vc)) % 6 < 3] *= 0.85
        racc.aggiungi(mat, T(Vc), Fc, np.clip(tinta, 0, 1.3), UVc); n_carte = len(basi)
        # fiori in 3D e amenti, ombrelle, bacche
        attach = basi + _norm(Dd) * Lc[:, None] * rng.uniform(0.3, 0.9, (len(basi), 1))
        if fiorito:
            if SP.get("fiori"):
                m = int(min(len(attach) * (1.2 if SP.get("fiori_prima_delle_foglie") else 0.5), 2500) * DETTAGLIO); sel = attach[rng.choice(len(attach), m)] + rng.normal(0, 0.05, (m, 3))
                if SP.get("fiori_prima_delle_foglie"):     # sui rami nudi: lungo il terzo esterno di ogni legno
                    pts = np.vstack([np.asarray(t[0])[int(len(t[0]) * 0.5):] for t in tubi if len(t) == 2]); pts = pts[pts[:, 2] > H * 0.3]; k = int(min(len(pts) * 10, 6000) * DETTAGLIO)
                    sel = np.vstack([sel, pts[rng.integers(len(pts), size=k)] + rng.normal(0, 0.025, (k, 3))]); m += k
                V, F, C = _fiori_3d(sel, SP["fiori"], rng, grande=SP.get("fiore_grande", False)); racc.aggiungi("fiori", T(V), F, C); mis["fiori"] = m
            if SP.get("ombrelle"):     # sambuco: ombrelle piatte di fiorellini
                m = max(1, int(min(len(attach) * 0.25, 160) * DETTAGLIO)); cen = attach[rng.choice(len(attach), m)] + [0, 0, 0.04]
                V, F, C = [], [], []; n0 = 0
                for c in cen:
                    k = 70; rr = np.sqrt(rng.uniform(0, 1, k)) * rng.uniform(0.05, 0.09); a = rng.uniform(0, 6.28, k)
                    pts = c + np.c_[rr * np.cos(a), rr * np.sin(a), -rr * rr * 2]
                    v, f, nv, _ = _sfera(pts, np.full(k, 0.004), 0); V.append(v); F.append(f + n0); C.append(np.tile(SP["ombrelle"], (len(v), 1)) * rng.uniform(0.9, 1.05)); n0 += len(v)
                racc.aggiungi("fiori", T(np.vstack(V)), np.vstack(F), np.vstack(C)); mis["ombrelle"] = m
            if SP.get("fiori_amenti"):    # nocciolo: amenti gialli pendenti sui rami spogli
                m = max(1, int(min(len(attach) * 1.5, 1500) * DETTAGLIO)); cen = attach[rng.choice(len(attach), m)]
                V, F, nv, v0 = _sfera(cen - [0, 0, 0.03], np.c_[np.full(m, 0.004), np.full(m, 0.004), np.full(m, 0.03)], 1)
                racc.aggiungi("fiori", T(V), F, np.tile(SP["fiori_amenti"], (len(V), 1)) * (0.85 + 0.3 * rng.random((len(V), 1)))); mis["amenti"] = m
            if SP.get("fiori_lungo"):     # ginestra: fiori gialli fitti lungo le verghe
                pts = np.vstack([t[0][int(len(t[0]) * 0.4):] for t in tubi]); m = max(1, int(min(len(pts) * 6, 3000) * DETTAGLIO))
                sel = pts[rng.integers(len(pts), size=m)] + rng.normal(0, 0.03, (m, 3))
                V, F, C = _fiori_3d(sel, [SP["fiori_lungo"]], rng); racc.aggiungi("fiori", T(V), F, C); mis["fiori"] = int(m)
        bacche_si = SP.get("bacche") and (stg == "con_bacche" or ("fiori_o_bacche" in add and stg != "verde" and stg != "in_fiore") or (stg == "spoglio" and SP.get("bacche_d_inverno")))
        if bacche_si:
            B = SP["bacche"]; m = int(min(len(attach) * (0.08 if B["forma"] == "ombrella" else 0.3), 60 if B["forma"] == "ombrella" else 180))
            sel = attach[rng.choice(len(attach), m)]; V, F, C = _bacche(sel, B, rng, maturi=0.75)
            racc.aggiungi("bacche", T(V), F, C); mis["grappoli_di_bacche"] = m
    mis["carte_foglie"] = int(n_carte)
    # ------------------------------------------------ addosso
    ext = lambda n_: _superficie(rng, n_, Lx, Ly, H, dentro)
    if "neve" in add:      # neve: cordoni sopra i rami (come nelle foto di arbusti spogli dopo una nevicata), cuscini sopra solo se la chioma è fitta
        Vn, Fn, n0 = [], [], 0
        for t in tubi:
            Pt, rt = np.asarray(t[0]), np.asarray(t[1])
            for i in range(len(Pt) - 1):
                d = Pt[i + 1] - Pt[i]; L = np.linalg.norm(d)
                if L < 1e-4 or abs(d[2]) / L > 0.75 or rng.random() > 0.85: continue
                k = max(1, int(L / 0.04))
                for j in range(k):
                    u = (j + rng.uniform(0.2, 0.8)) / k; c = Pt[i] + d * u; r = rt[i] * (1 - u) + rt[i + 1] * u
                    th = rng.uniform(0.012, 0.026) * (1 - abs(d[2]) / L)
                    a = d / L; b = _norm(np.cross(a, [0, 0, 1.0])) if abs(a[2]) < 0.99 else np.array([1.0, 0, 0])
                    v, f, nv, v0 = _sfera(np.zeros((1, 3)), [[1, 1, 1]], 1)
                    v = v0 * [L / k * 0.75, r + 0.007, th]; v[:, 2] = np.where(v[:, 2] < 0, v[:, 2] * 0.25, v[:, 2])
                    v = c + v[:, :1] * a + v[:, 1:2] * b + v[:, 2:3] * np.array([0, 0, 1.0]) + [0, 0, r * 0.8]
                    Vn.append(v); Fn.append(f + n0); n0 += len(v)
        if Vn:
            Vn = np.vstack(Vn); racc.aggiungi("neve", T(Vn), np.vstack(Fn), np.tile(col["neve"], (len(Vn), 1)) * (0.9 + 0.1 * rng.random((len(Vn), 1))))
            mis["neve_cordoni"] = int(n0 / 42)
        P = ext(int(np.clip(Lx * Ly * 60, 40, 600))) if (not spoglio and FO["densita"] >= 0.6) else np.zeros((0, 3)); P = P[P[:, 2] > H * 0.35]
        rr = np.c_[rng.uniform(0.05, 0.16, len(P)), rng.uniform(0.05, 0.16, len(P)), rng.uniform(0.02, 0.05, len(P))] * min(1, H)
        if len(P): V, F, nv, _ = _sfera(P + [0, 0, 0.02], rr, 1); racc.aggiungi("neve", T(V), F, np.tile(col["neve"], (len(V), 1)) * (0.88 + 0.12 * rng.random((len(V), 1))))
    if "nidi" in add:
        import albero as al
        p = np.r_[rng.normal(0, 0.1, 2) * [Lx, Ly], H * rg.uniform(0.45, 0.7)]; al._nido(p, rng, racc, ox, oy, rot_z)
    if "rampicante_sopra" in add:   # edera (o vitalba d'autunno) che si stende sopra la chioma con i suoi tralci
        P = ext(int(np.clip(Lx * Ly * 260, 200, 2200))); n_ = len(P)
        nrm = _norm(np.c_[P[:, :2], np.full(n_, H * 0.3)] + rng.normal(0, 0.3, (n_, 3))); ax = _norm(rng.normal(0, 1, (n_, 3)))
        c = np.array(col["edera"]) * rng.uniform(0.8, 1.4, (n_, 1))
        V, F, C = vg.foglie(P + nrm * 0.02, nrm, ax, rng.uniform(0.04, 0.08, n_), _sagome()["edera"], 0.1, c, rng); racc.aggiungi("edera", T(V), F, C)
        tr = []
        for _ in range(int(rg.integers(4, 9))):
            q = ext(6); q = q[np.argsort(q[:, 2])]; tr.append((np.vstack([[q[0, 0], q[0, 1], 0], q]), np.full(len(q) + 1, 0.004)))
        for P_, r_ in tr:
            tb = vg.tubo(P_, r_, 4, 0.08, chiudi=True); V, F = vg.tubo_maglia(tb, 1.0); racc.aggiungi("rametti", T(V), F, np.tile([0.3, 0.25, 0.18], (len(V), 1)))
    if "ragnatele_con_rugiada" in add:    # tele a raggiera fra i rametti esterni, fili sottili e gocce
        VV, FF, n = [], [], 0; gocce = []
        for _ in range(int(rg.integers(2, 6))):
            c = ext(1)[0] + rng.normal(0, 0.03, 3); nr = _norm(np.r_[c[:2], 0.2]); x = _norm(np.cross([0, 0, 1.0], nr)); y = np.cross(nr, x); R_ = rg.uniform(0.08, 0.2)
            def filo(a, b, w=0.0006):
                d = _norm(b - a); o = _norm(np.cross(d, nr)) * w; return np.array([a - o, a + o, b + o, b - o])
            for k in range(int(rg.integers(14, 24))):
                a = k * 2 * np.pi / 18; e = c + (x * np.cos(a) + y * np.sin(a)) * R_; VV.append(filo(c, e)); FF.append(np.array([[0, 1, 2], [0, 2, 3]]) + n); n += 4
            sp_ = [c + (x * np.cos(t) + y * np.sin(t)) * R_ * t / (2 * np.pi * 9) for t in np.linspace(0.5, 2 * np.pi * 9, 360)]
            for a_, b_ in zip(sp_[:-1], sp_[1:]): VV.append(filo(a_, b_, 0.0004)); FF.append(np.array([[0, 1, 2], [0, 2, 3]]) + n); n += 4
            gocce += [sp_[i] for i in rng.choice(len(sp_), 40)]
        racc.aggiungi("ragnatela", T(np.vstack(VV)), np.vstack(FF), np.tile(col["ragnatela"], (n, 1)))
        V, F, nv, _ = _sfera(np.array(gocce), np.full(len(gocce), 0.0015), 1); racc.aggiungi("gocce", T(V), F, np.tile([0.85, 0.9, 0.95], (len(V), 1)))
    if "panni_o_pelli_ad_asciugare" in add and inv != "forma":    # un panno (o una pelle) steso sopra: foglio che segue la chioma, pieghe dove cade
        pelle = rg.random() < 0.3; w_ = rg.uniform(0.8, 1.6) if not pelle else rg.uniform(0.6, 1.0); h_ = rg.uniform(0.6, 1.1)
        nx, ny = 24, 18; gx, gy = np.meshgrid(np.linspace(-w_ / 2, w_ / 2, nx), np.linspace(-h_ / 2, h_ / 2, ny))
        alti = np.array([p for p, d in punte]); alti = alti[alti[:, 2] > np.percentile(alti[:, 2], 70)] if len(alti) > 10 else np.zeros((1, 3))
        cx, cy = alti[int(rng.integers(len(alti))), :2] * 0.6; X, Y = gx + cx, gy + cy
        from scipy.spatial import cKDTree
        Pt = np.array([p for p, d in punte]) if punte else np.zeros((1, 3)); kd = cKDTree(Pt[:, :2])
        def tetto(x, y):
            q = np.c_[np.ravel(x), np.ravel(y)]; idx = kd.query_ball_point(q, 0.3)
            dn, jn = kd.query(q)      # dove non ci sono punte il panno cade verso terra dalla punta più vicina
            return np.array([Pt[i, 2].max() if i else max(Pt[j, 2] - 1.6 * (d_ - 0.3), 0.03) for i, j, d_ in zip(idx, jn, dn)]).reshape(np.shape(x))
        Z = tetto(X, Y) + 0.03 + 0.03 * np.sin(gx * 9 + rng.uniform(0, 6)) * np.cos(gy * 5)
        from scipy.ndimage import maximum_filter, gaussian_filter
        Z = gaussian_filter(maximum_filter(Z, 3), 1.2) + 0.02      # il panno poggia sulle punte più alte e cade fra l'una e l'altra
        V = np.c_[X.ravel(), Y.ravel(), Z.ravel()]; F = []
        for j in range(ny - 1):
            for i in range(nx - 1):
                a = j * nx + i; F += [[a, a + 1, a + nx + 1], [a, a + nx + 1, a + nx]]
        c = np.array(col["pelle"]) if pelle else np.array(col["panni"][int(rng.integers(len(col["panni"])))])
        C = np.tile(c, (len(V), 1)) * (0.85 + 0.15 * np.sin(gx.ravel() * 9)[:, None] * 0.5 + 0.1)
        if pelle:      # orlo irregolare della pelle: i vertici del bordo rientrano
            bordo = (np.abs(gx.ravel()) > w_ / 2 * 0.9) | (np.abs(gy.ravel()) > h_ / 2 * 0.9); V[bordo, :2] -= (V[bordo, :2] - [cx, cy]) * rng.uniform(0, 0.25, (bordo.sum(), 1))
        racc.aggiungi("panno", T(V), np.array(F), C); mis["panno"] = "pelle" if pelle else "panno"
    # ------------------------------------------------ dove
    if ground: _dove(R, s, Lx, Ly, H, D, rng, rg, racc, T, stg)
    return mis

def _pelle_forma(rng, n, Lx, Ly, H, geo):
    """Punti uniformi sulla pelle di un bosso tosato: palla (ellissoide) o cono. Coi raggi dal centro restavano spicchi vuoti."""
    if geo == "palla":
        d = _norm(rng.normal(0, 1, (n, 3))); d = d[d[:, 2] > -0.75]
        return np.c_[d[:, 0] * Lx / 2 * 0.95, d[:, 1] * Ly / 2 * 0.95, H / 2 + d[:, 2] * H / 2 * 0.95]
    z = H * (1 - np.sqrt(rng.random(n))) * 0.97; a = rng.uniform(0, 2 * np.pi, n); r = (1 - z / H) * 0.95
    return np.c_[np.cos(a) * r * Lx / 2, np.sin(a) * r * Ly / 2, z + 0.03 * H]

def _pelle_scatola(rng, n, Lx, Ly, H):
    """Punti uniformi (per area) sulle facce di una siepe tosata: due fianchi, due teste, il cielo. I raggi dal centro lasciano
    vuoto il mezzo dei fianchi lunghi, qui no."""
    z0, z1 = H * 0.06, H * 0.96; facce = [(Lx * (z1 - z0), "y+"), (Lx * (z1 - z0), "y-"), (Ly * (z1 - z0), "x+"), (Ly * (z1 - z0), "x-"), (Lx * Ly, "z")]
    a = np.array([f[0] for f in facce]); k = rng.choice(len(facce), n, p=a / a.sum()); u = rng.random(n); v = rng.random(n)
    P = np.zeros((n, 3)); x = (u - 0.5) * Lx; y = (u - 0.5) * Ly; z = z0 + v * (z1 - z0)
    for i, (_, f) in enumerate(facce):
        m = k == i
        if f[0] == "y": P[m] = np.c_[x[m], np.full(m.sum(), Ly / 2 * (1 if f == "y+" else -1)), z[m]]
        elif f[0] == "x": P[m] = np.c_[np.full(m.sum(), Lx / 2 * (1 if f == "x+" else -1)), y[m], z[m]]
        else: P[m] = np.c_[x[m], (v[m] - 0.5) * Ly, np.full(m.sum(), z1)]
    return P

def _superficie(rng, n, Lx, Ly, H, dentro):
    """Punti sulla pelle esterna dell'involucro (per neve, rampicante, ragnatele)."""
    out = []
    while len(out) < n:
        d = _norm(rng.normal(0, 1, (n * 2, 3)) * [1, 1, 0.8] + [0, 0, 0.35]); c = np.array([0, 0, H * 0.45])
        for t in np.linspace(1.2, 0.2, 14):
            q = c + d * np.array([Lx / 2, Ly / 2, H * 0.6]) * t; ok = dentro(q) & (q[:, 2] > 0.05)
            out.extend(q[ok]); d = d[~ok]
            if len(d) == 0: break
    return np.array(out[:n])

def _dove(R, s, Lx, Ly, H, D, rng, rg, racc, T, stg):
    col = D["colori"]; dv = s["dove"]; raggio = max(Lx, Ly) / 2 + 0.6
    V, F, C = vg.disco_terra(rng, raggio, col["terra"], rilievo=0.02); racc.aggiungi("terra", T(V * [1, Ly / max(Lx, Ly) + 0.3, 1]), F, C)
    erba = col["erba_autunno"] if s["stagione"] in ("spoglio", "foglie_rosse_o_gialle") else col["erba"]
    if dv in ("isolato_nel_prato", "lungo_siepe_o_recinto", "ai_piedi_di_un_muro", "lungo_il_fosso", "fra_le_rovine", "margine_del_bosco"):
        re_ = raggio * 1.4; nn = int(np.clip(300 * re_ * re_, 1200, 7000)); ang = rng.uniform(0, 6.28, nn); rr = np.sqrt(rng.uniform(0.05, 1, nn)) * re_
        pts = np.c_[rr * np.cos(ang), rr * np.sin(ang)]
        if dv == "lungo_il_fosso": pts = pts[np.abs(pts[:, 1] + raggio * 0.75) > 0.35]
        V, F, C = vg.fili_d_erba(rng, pts, (0.06, 0.35), erba); racc.aggiungi("erba", T(V), F, C)
    if dv == "margine_del_bosco":    # lettiera di foglie secche e un ramo caduto
        nn = 1500; ang = rng.uniform(0, 6.28, nn); rr = np.sqrt(rng.uniform(0, 1, nn)) * raggio; cen = np.c_[rr * np.cos(ang), rr * np.sin(ang), 0.006 + rng.uniform(0, 0.015, nn)]
        pal = np.array(col["foglie_secche"]); c = pal[rng.integers(len(pal), size=nn)] * rng.uniform(0.7, 1.05, (nn, 1))
        V, F, C = vg.foglie(cen, np.tile([0, 0, 1.0], (nn, 1)) + rng.normal(0, 0.3, (nn, 3)), rng.normal(size=(nn, 3)) * [1, 1, 0.1], rng.uniform(0.04, 0.08, nn), _sagome()["ovale"], 0.25, c, rng)
        racc.aggiungi("foglie", T(V), F, C)
        a = rg.uniform(0, 6.28); p0 = np.array([np.cos(a), np.sin(a), 0]) * raggio * 0.7; d = np.array([-np.sin(a), np.cos(a), 0])
        tb = vg.tubo(np.array([p0 - d * 0.8 + [0, 0, 0.03], p0 + [0, 0, 0.04], p0 + d * 0.8 + [0, 0, 0.02]]), np.array([0.03, 0.025, 0.015]), 7, 0.08, chiudi=True)
        V, F = vg.tubo_maglia(tb, 1.0); racc.aggiungi("rametti", T(V), F, np.tile([0.36, 0.3, 0.24], (len(V), 1)))
    if dv == "lungo_siepe_o_recinto":     # paletti e una stanga di recinto a nord, lungo x
        VV, FF, CC, n = [], [], [], 0; y0 = Ly / 2 + 0.15; xs = np.arange(-Lx / 2 - 0.5, Lx / 2 + 0.6, rg.uniform(1.4, 2.0))
        for x in xs:
            tb = vg.tubo(np.array([[x, y0, -0.2], [x + rng.normal(0, 0.02), y0 + rng.normal(0, 0.02), 1.1]]), np.array([0.05, 0.045]), 7, 0.1, chiudi=True)
            V, F = vg.tubo_maglia(tb, 1 + 0.06 * rng.normal(size=(len(tb["C"]), len(tb["th"])))); VV.append(V); FF.append(F + n); CC.append(np.tile(col["legno_paletto"], (len(V), 1)) * rng.uniform(0.85, 1.1)); n += len(V)
        for zz in (0.55, 0.95):
            tb = vg.tubo(np.array([[xs[0], y0 + 0.06, zz], [xs[-1], y0 + 0.06, zz + rng.normal(0, 0.03)]]), np.array([0.03, 0.03]), 6, 0.15, chiudi=True)
            V, F = vg.tubo_maglia(tb, 1.0); VV.append(V); FF.append(F + n); CC.append(np.tile(np.array(col["legno_paletto"]) * 0.9, (len(V), 1))); n += len(V)
        racc.aggiungi("legno_lavorato", T(np.vstack(VV)), np.vstack(FF), np.vstack(CC))
    if dv in ("ai_piedi_di_un_muro", "fra_le_rovine"):     # pietre: muretto a secco a nord, o blocchi squadrati sparsi
        VV, FF, CC, n = [], [], [], 0
        if dv == "ai_piedi_di_un_muro":    # muretto a secco: la faccia di muro.py (approvata nella prova da 10), giunti vuoti e scuri al posto della malta
            import json as _js, muro as MU
            pi = _js.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "regole", "materiali", "pietra-calcare-arenaria.json")))
            pi = dict(pi); pi["malta"] = list(np.array(pi["tinte"][3]) * 0.32)     # a secco: nel giunto l'ombra del vuoto, con le pietre di zeppa in fondo
            Lw = Lx + 1.4; Hw = rg.uniform(0.8, 1.3); Sw = Hw * rg.uniform(0.45, 0.6); y0 = Ly / 2 + 0.25; du = 0.01
            PM = {"concio_h": rg.uniform(0.08, 0.14), "concio_w_su_h": rg.uniform(2.4, 3.6), "giunto_su_h": 0.18, "rilievo_su_h": 0.1, "pietra": pi}
            U, Vv, dep, colm = MU.faccia(Lw, Hw, int(rg.integers(1, 10 ** 6)), PM, du=du, umido=0.25, corsi="filari")   # a corsi di lastre piatte
            from scipy.ndimage import gaussian_filter as _gf
            dep = _gf(dep, 0.8); colm = np.clip(colm, 0, 1) ** (1 / 2.2)                # Raccolta: tinte sRGB
            scarpa = np.tan(np.radians(rg.uniform(5, 9)))                              # scarpa dei muri a secco 3-9° (E2231)
            nu, nv = U.shape; idx = np.arange(nu * nv).reshape(nu, nv)
            Pm = np.stack([U - Lw / 2, y0 + Vv * scarpa - dep, Vv], -1).reshape(-1, 3)
            q = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
            Fm = np.r_[q[:, [0, 1, 2]], q[:, [0, 2, 3]]]
            Cm = colm.reshape(-1, 3)
            top = Vv[0, :] >= Hw * 0.82                                                # corso di coronamento con muschio
            mus = np.zeros((nu, nv)); mus[:, -max(2, int(0.06 / du)):] = 1; mus *= np.clip(0.5 + 0.18 * MU.vrum(U.shape, 20, 7), 0, 1)
            Cm = Cm * (1 - 0.6 * mus.reshape(-1, 1)) + np.array(col["muschio"]) * 0.6 * mus.reshape(-1, 1)
            VV.append(Pm); FF.append(Fm + n); CC.append(Cm); n += len(Pm)
            # testa, dorso e retro del muro, pietre di coronamento ritte
            ys = y0 + Hw * scarpa; tt = np.array([[-Lw / 2, ys, Hw], [Lw / 2, ys, Hw], [Lw / 2, ys + Sw * 0.5, Hw], [-Lw / 2, ys + Sw * 0.5, Hw],
                                                  [-Lw / 2, y0 + Sw, 0], [Lw / 2, y0 + Sw, 0], [-Lw / 2, y0, 0], [Lw / 2, y0, 0]])
            ft = np.array([[0, 1, 2], [0, 2, 3], [3, 2, 5], [3, 5, 4], [6, 0, 3], [6, 3, 4], [1, 7, 5], [1, 5, 2]])
            VV.append(tt); FF.append(ft + n); CC.append(np.tile(np.array(pi["tinte"][0]) * 0.7, (8, 1))); n += 8
            x = -Lw / 2
            while x < Lw / 2 - 0.05:
                w = rg.uniform(0.05, 0.11); h_ = rg.uniform(0.12, 0.22); c0 = np.array([x + w / 2, ys + Sw * 0.25, Hw + h_ * 0.4])
                rs = np.array([w / 2, Sw * rg.uniform(0.2, 0.28), h_ / 2]); V, F, nv_, v0 = _sfera(c0[None], rs[None], 1)
                V = c0 + np.sign(V - c0) * np.abs((V - c0) / rs) ** 0.35 * rs + rng.normal(0, 0.006, V.shape)
                VV.append(V); FF.append(F + n); CC.append(np.tile(np.array(pi["tinte"][int(rg.integers(5))]) * rg.uniform(0.75, 0.95), (len(V), 1))); n += len(V)
                x += w + rg.uniform(0.0, 0.015)
        else:
            for _ in range(int(rg.integers(3, 7))):
                a = rg.uniform(0, 6.28); dd = max(Lx, Ly) / 2 + rg.uniform(0.2, 1.0); rs = np.array([rg.uniform(0.18, 0.35), rg.uniform(0.12, 0.25), rg.uniform(0.1, 0.2)])
                c0 = np.array([np.cos(a) * dd, np.sin(a) * dd, rs[2] * rg.uniform(0.1, 0.6)])
                V, F, nv, v0 = _sfera(c0[None], rs[None], 2); V = c0 + np.sign(V - c0) * np.abs((V - c0) / rs) ** 0.3 * rs
                V = (V - c0) @ _rz(rg.uniform(0, 6.28)).T + c0; up = np.clip((V[:, 2] - c0[2]) / rs[2], 0, 1)
                C = np.array(col["sasso"]) * 1.05 * np.ones((len(V), 1)); C = C * (1 - up[:, None] * 0.5) + np.array(col["muschio"]) * up[:, None] * 0.5
                VV.append(V); FF.append(F + n); CC.append(C); n += len(V)
        racc.aggiungi("sassi", T(np.vstack(VV)), np.vstack(FF), np.vstack(CC))
    if dv == "lungo_il_fosso":     # fosso a sud: solco con acqua ferma e canne
        y0 = -raggio * 0.75; xs = np.linspace(-raggio * 1.4, raggio * 1.4, 40); ys = np.linspace(-0.45, 0.45, 9)
        X, Y = np.meshgrid(xs, ys); Z = -0.12 * (1 - (Y / 0.45) ** 2) + 0.01
        V = np.c_[X.ravel(), (Y + y0).ravel(), Z.ravel()]; F = []
        for j in range(len(ys) - 1):
            for i in range(len(xs) - 1):
                a = j * len(xs) + i; F += [[a, a + 1, a + len(xs) + 1], [a, a + len(xs) + 1, a + len(xs)]]
        racc.aggiungi("terra", T(V), np.array(F), np.tile(np.array(col["terra"]) * 0.7, (len(V), 1)))
        Vw = np.array([[xs[0], y0 - 0.3, -0.06], [xs[-1], y0 - 0.3, -0.06], [xs[-1], y0 + 0.3, -0.06], [xs[0], y0 + 0.3, -0.06]])
        racc.aggiungi("acqua", T(Vw), np.array([[0, 1, 2], [0, 2, 3]]), np.tile(col["acqua"], (4, 1)))
        pts = np.c_[rng.uniform(xs[0], xs[-1], 160), y0 + rng.choice([-1, 1], 160) * rng.uniform(0.25, 0.5, 160)]
        V, F, C = vg.fili_d_erba(rng, pts, (0.3, 0.7), [[0.32, 0.40, 0.16], [0.42, 0.42, 0.2]]); racc.aggiungi("erba", T(V), F, C)

D_SAGOME = None
def _sagome():
    global D_SAGOME
    if D_SAGOME is None:
        D_SAGOME = json.load(open(os.path.join(QUI, "..", "regole", "albero.json"), encoding="utf-8"))["sagome_foglie"]
    return D_SAGOME

def registro_variabili(s, D):
    G = D["variabili"]["gruppi"]; NC = D["variabili"]["non_costruibili"]
    return {k: {"variabile": G[k], "valore": s[k], "stato": "costruito", "valori_non_costruibili": NC.get(k, [])} for k in G}

def costruisci(specie=None, posizione=(0.0, 0.0), seme=1, scelte=None, stagione=None, racc=None, rot_z=0.0, terreno=True, contesto=None):
    """Per le scene: un cespuglio nella raccolta racc. stagione: primavera/estate/autunno/inverno (o un valore della scheda);
    scelte {"stato": "innevato"} aggiunge la neve. Ritorna (racc, scelte usate, misure)."""
    _sagome(); R = Regole(PEZZO, seme); sv = json.load(open(os.path.join(RICERCA, "schede-variabili", "cespuglio.json"), encoding="utf-8"))
    sc = dict(scelte or {}); stato = sc.pop("stato", None)
    if specie: sc["specie"] = specie
    if stagione: sc["stagione"] = STAGIONE_DA_SCENA.get(stagione, stagione)
    s = scegli(R, sv, sc, contesto or {})
    if stato == "innevato" and "neve" not in s["addosso"]: s["addosso"] = s["addosso"] + ["neve"]
    racc = racc if racc is not None else vg.Raccolta()
    mis = crea(R, s, racc, float(posizione[0]), float(posizione[1]), ground=terreno, rot_z=rot_z)
    return racc, s, mis

def crea_semplice(seme, racc, x, y, stagione="estate"):
    """Cespuglio accanto a un albero (albero.py, al piede «cespugli»): specie di margine, senza terreno proprio."""
    sc = {"dove": "margine_del_bosco", "addosso": []}
    return costruisci(None, (x, y), seme, sc, stagione, racc, rot_z=float(seme % 628) / 100, terreno=False)

if __name__ == "__main__":
    _sagome()
    SEME, OUT = int(sys.argv[-2]), sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
    R = Regole(PEZZO, SEME)
    sv = json.load(open(os.path.join(RICERCA, "schede-variabili", "cespuglio.json"), encoding="utf-8"))
    forzate = json.loads(os.environ.get("SCHEDE", "{}") or "{}"); scale = json.loads(os.environ.get("CONTESTO", "{}") or "{}")
    forzate = {k: v for k, v in forzate.items() if k in R.dati["variabili"]["gruppi"]}
    s = scegli(R, sv, forzate, scale)
    racc = vg.Raccolta()
    mis = crea(R, s, racc)
    vg.esporta(racc, os.path.join(OUT, "cespuglio.blend"))
    tutto = racc.vertici(); lo = np.minimum(tutto.min(0), [tutto[:, 0].min(), tutto[:, 1].min(), 0]); ing = tutto.max(0) - lo
    R.registro["scelte"].update({k: v for k, v in s.items() if not k.startswith("_")})
    R.registro["variabili"] = registro_variabili(s, R.dati); R.registro["misure"].update(mis)
    q = lambda v: ", ".join(v).replace("_", " ") if isinstance(v, list) else str(v).replace("_", " ")
    righe = [f"{mis['alto_m']:.1f} m alto · {mis['largo_x_m']:.1f} × {mis['largo_y_m']:.1f} m",
             f"{q(s['specie'])} · {q(s['forma'])} · {q(s['stagione'])}",
             " · ".join(x for x in (q(s["dettagli"]) if s["dettagli"] else "", ("addosso: " + q(s["addosso"])) if s["addosso"] else "", q(s["dove"])) if x)]
    json.dump({"seme": SEME, "regole": R.registro, "righe_pezzo": righe, "ingombro_m": [round(float(x), 3) for x in ing],
               "triangoli": racc.triangoli(), "triangoli_per": racc.triangoli_per()}, open(os.path.join(OUT, "cespuglio.json"), "w"), indent=1, ensure_ascii=False)
    print("CESPUGLIO OK", [round(float(x), 2) for x in ing], s["specie"], s["forma"], s["stagione"], s["dettagli"], s["addosso"], s["dove"], racc.triangoli(), "triangoli")
