# Albero latifoglia a regole (25/12), pezzo della libreria di regole. Thread «Creare alberi e cespugli del villaggio».
# Variabili dalla scheda ricerca-reale/schede-variabili/albero.json (specie, portamento, età, stagione, dettagli,
# addosso, al piede, corteccia); numeri e tabelle in regole/albero.json; geometria comune in vegetali.py.
# Catena: scelte → misure (altezza, diametro, chioma dalla specie, dal portamento e dall'età; piede, Leonardo,
# inclinazione e asimmetria misurati nello studio E111) → fusto → colonizzazione dello spazio dentro la chioma →
# raggi a tubi → danni (da foto di casi reali) → tubi con corteccia → rametti e foglie della stagione → addosso → al piede.
# Uso: python3 albero.py SEME CARTELLA   (SCHEDE='{"specie":"tiglio","portamento":"isolato"}', CONTESTO='{"V-STG":"autunno"}')
#  -> CARTELLA/albero.blend + albero.json
import os, sys, json
import numpy as np
QUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, QUI)
from regole import Regole, RICERCA
import vegetali as vg

PEZZO = "albero"

def scegli(R, sv, forzate, scale):
    """Valori delle variabili della scheda per questo seme, con le coerenze fra le parti."""
    D = R.dati; nc = D["variabili"]["non_costruibili"]; s = {}
    def una(nome, sez, vid, escludi=()):
        if nome in forzate: return forzate[nome]
        return vg.estrai(R.caso("var:" + nome), vg.pesi_variabile(vg.variabile(sv, sez, vid), scale), escludi=tuple(nc.get(nome, [])) + tuple(escludi))
    def piu(nome, sez, vid, nessuno, massimo, p_secondo, escludi=()):
        if nome in forzate: v = forzate[nome]; return v if isinstance(v, list) else [v]
        r = R.caso("var:" + nome); pw = vg.pesi_variabile(vg.variabile(sv, sez, vid), scale)
        out = [vg.estrai(r, pw, escludi=escludi)]
        while len(out) < massimo and r.random() < p_secondo:
            x = vg.estrai(r, pw, escludi=tuple(escludi) + tuple(out) + ((nessuno,) if nessuno else ()))
            if x not in out: out.append(x)
        return [x for x in out if x != nessuno]
    s["specie"] = una("specie", "forma_base", "specie")
    s["portamento"] = una("portamento", "forma_base", "portamento")
    s["età"] = una("età", "forma_base", "età", escludi=("monumentale",) if s["portamento"] in ("capitozzato", "ceduo_a_più_fusti") else ())
    s["stagione"] = una("stagione", "forma_base", "stagione")
    es = []
    if s["portamento"] not in ("capitozzato", "potato_da_frutto"): es.append("cicatrici_di_potatura")
    if s["età"] not in ("vecchio", "monumentale"): es.append("contrafforti_alla_base")
    if s["età"] == "giovane": es.append("cavità_nel_tronco")
    if s["portamento"] in ("caduto_o_ceppo",): es += ["tronco_doppio", "tronco_inclinato"]
    s["dettagli"] = piu("dettagli", "struttura", "dettagli", None, 2, 0.4, escludi=es)
    ea = []
    if s["specie"] != "melo_pero_o_noce" or s["stagione"].startswith("inverno") or s["portamento"] in ("morto_in_piedi", "caduto_o_ceppo"): ea.append("frutti")
    if s["specie"] == "faggio": ea.append("vischio")
    if s["portamento"] == "caduto_o_ceppo": ea += ["altalena_o_corda", "nido", "vischio", "immagine_sacra_o_croce"]
    if s["età"] == "giovane": ea += ["altalena_o_corda", "funghi_a_mensola"]
    s["addosso"] = piu("addosso", "sopra_addosso", "addosso", "niente", 2, 0.35, escludi=ea)
    ep = []
    if s["portamento"] in ("caduto_o_ceppo",): ep.append("panca_attorno_al_tronco")
    s["al_piede"] = una("al_piede", "attorno", "al_piede", escludi=ep)
    ct = D["specie"][s["specie"]]["corteccia"]           # corteccia: dalla specie e dall'età (coerenza specie_unica)
    if s["età"] in ("vecchio", "monumentale") and D["specie"][s["specie"]].get("corteccia_vecchia"): ct = D["specie"][s["specie"]]["corteccia_vecchia"]
    if s["età"] == "giovane" and ct != "a_strisce_bianche": ct = "liscia"
    s["corteccia"] = forzate.get("corteccia") or {"a_solchi_spirale": "a_solchi", "a_solchi_rombi": "a_solchi"}.get(ct, ct)
    return s

def crea(R, s, racc, ox=0.0, oy=0.0, scala_dettaglio=1.0, ground=True, rot_z=0.0):
    """Costruisce un albero con le scelte s dentro la raccolta racc (spostato di ox, oy). Ritorna il registro delle misure."""
    D = R.dati; SP = D["specie"][s["specie"]]; PT = D["portamento"][s["portamento"]]; ET = D["eta"][s["età"]]
    col = D["colori"]; rg = R.caso("misure:" + str(ox) + str(oy)); rng = R.caso("forma:" + str(ox) + str(oy))
    port = s["portamento"]; eta = s["età"]; stg = s["stagione"].split("_")[0]
    det = set(s["dettagli"]); add = set(s["addosso"])
    mis = {}
    # ------------------------------------------------ misure
    H_ad = rg.uniform(*SP["alto_adulto_m"]); H = H_ad * rg.uniform(*ET["H_mult"])
    hsd = PT.get("H_su_D", [30, 50, 40]); HsD = rg.triangular(hsd[0], hsd[2], hsd[1])
    if eta == "giovane": HsD *= 1.25
    testa = rg.uniform(*PT["testa_m"]) if port == "capitozzato" else 0.0
    if port == "capitozzato": H = testa + rg.uniform(*PT["polloni_m"]) * (0.6 if eta == "giovane" else 1)
    if port == "potato_da_frutto": H = min(H, rg.uniform(4.0, 7.0))
    Dm = H / HsD * ET["D_mult"]
    if port == "capitozzato": Dm = rg.uniform(*PT["diametro_m"]) * (1.35 if eta in ("vecchio", "monumentale") else 1.0) * (0.55 if eta == "giovane" else 1)
    if eta == "monumentale": Dm = max(Dm, rg.uniform(1.3, 2.2)); H = min(H, rg.uniform(16, 26))
    Dm = float(np.clip(Dm, 0.06, 2.4))
    amp = R.misura("ampiezza_piede") * (1.4 if "contrafforti_alla_base" in det else 1.0) * (0.5 if eta == "giovane" else 1.0) * PT.get("piede_mult", 1.0)
    leo = R.misura("leonardo"); asim = R.misura("asimmetria_chioma"); nlobi = int(round(R.misura("lobi_piede"))); schiac = R.misura("schiacciamento_fusto")
    incl = R.misura("inclinazione_gradi") * (0.35 if "tronco_inclinato" not in det else 1.0)
    if "tronco_inclinato" in det: incl = max(incl, rg.uniform(8, 16))
    bc = PT.get("base_chioma_su_H", [0.2, 0.4, 0.3]); zb = H * rg.triangular(bc[0], bc[2], bc[1]) * ET.get("base_mult", 1.0)
    W = H * rg.uniform(*SP["larga_su_H"]) * rg.uniform(*PT.get("larga_mult", [0.9, 1.1])) * ET["larga_mult"]
    if SP["chioma"] in ("colonna",) and port != "isolato": W = min(W, H * 0.35)
    if port == "potato_da_frutto": zb = rg.uniform(*PT["fusto_m"]); W = max(W, H * 1.0)
    W = float(min(W, 26.0))
    mis.update({"alto_m": round(H, 2), "diametro_1_3m": round(Dm, 3), "chioma_larga_m": round(W, 2), "base_chioma_m": round(zb, 2),
                "ampiezza_piede": round(amp, 3), "leonardo": round(leo, 3), "inclinazione_gradi": round(incl, 1), "asimmetria": round(asim, 3)})
    passo = max(H / D["crescita"]["passi_su_H"], 0.12) * (1.0 if eta != "giovane" else 0.8)
    # direzione d'inclinazione: casuale, ma i «di margine» pendono verso il sole (sud = -y)
    a_incl = rg.uniform(0, 2 * np.pi) if port != "di_margine" else -np.pi / 2 + rg.normal(0, 0.4)
    dir_incl = np.array([np.cos(a_incl), np.sin(a_incl), 0.0])
    sun = np.array([0, -1.0, 0]) * PT.get("spostamento", 0.0)
    # ------------------------------------------------ fusto
    G = vg.Grafo()
    def fusto(p0, alto, dirx, incl_g, storto_f, base_par=-1, tipo=0):
        n = max(3, int(alto / passo)); tilt = np.tan(np.radians(incl_g))
        rn = vg.Rumore(rng, [0, 0, -1], [1, 1, alto + 2], 0.12)
        idx = []; par = base_par
        for k in range(n + 1):
            z = alto * k / n; q = np.array([0.0, 0.0, z]) + dirx * tilt * z * (0.75 + 0.25 * z / max(alto, 1e-3))
            w = storto_f * 0.035 * H * min(1.0, z / max(3 * Dm, 0.5))
            q[0] += w * rn(np.array([[0.2, 0.3, z]]))[0]; q[1] += w * rn(np.array([[0.7, 0.6, z]]))[0]
            if SP.get("fusto_contorto"):
                ang = z * 0.9; q[:2] += SP["fusto_contorto"] * Dm * 0.6 * np.array([np.cos(ang), np.sin(ang)]) * min(1, z / max(Dm, 0.2))
            q = q + p0
            par = G.nodo(q, par, tipo); idx.append(par)
        return idx
    tronchi = []
    if port == "ceduo_a_più_fusti":
        nf = int(rg.integers(PT["fusti"][0], PT["fusti"][1] + 1)); radice = G.nodo([0, 0, 0], -1, 0)
        for k in range(nf):
            a = 2 * np.pi * k / nf + rg.normal(0, 0.3); dd = np.array([np.cos(a), np.sin(a), 0])
            p0 = dd * Dm * 0.35 + np.array([0, 0, 0.15])
            tronchi.append(fusto(p0, zb + (H - zb) * SP["fusto_dentro"] * rg.uniform(0.6, 0.85), dd, rg.uniform(*PT["inclinazione_gradi"]), SP["storto"], radice))
        Dm_fusto = Dm / np.sqrt(nf) * 1.1
    else:
        alto_f = zb + (H - zb) * SP["fusto_dentro"] * 0.85
        if port == "capitozzato": alto_f = testa
        if port == "potato_da_frutto": alto_f = zb
        if "tronco_doppio" in det and port not in ("capitozzato",):
            zf = max(1.0, min(zb * rg.uniform(0.35, 0.9), alto_f * 0.6))
            t0 = fusto(np.zeros(3), zf, dir_incl, incl, SP["storto"])
            a = rg.uniform(0, 2 * np.pi)
            for sg in (1, -1):
                dd = np.array([np.cos(a), np.sin(a), 0]) * sg; p0 = G.P[t0[-1]]
                t1 = fusto(np.zeros(3), max(alto_f - zf, 1.0), dd, rg.uniform(14, 26) + incl * 0.5, SP["storto"], t0[-1])
                for i in t1: G.P[i] = G.P[i] + p0
                tronchi.append(t0 + t1)
        else:
            tronchi.append(fusto(np.zeros(3), alto_f, dir_incl, incl, SP["storto"]))
        Dm_fusto = Dm
    # ------------------------------------------------ chioma: attrattori nell'involucro
    cr = D["crescita"]; top = np.array(G.P[tronchi[0][-1]])
    cx, cy = top[0] * 0.7 + sun[0] * W, top[1] * 0.7 + sun[1] * W
    hc = H - zb; Rm = W / 2
    forma = SP["chioma"]
    def raggio_a(h):    # h 0..1 dalla base della chioma alla cima
        hm, a, b = {"sfera": (0.45, 2, 2), "ovoide": (0.35, 2, 2), "ovoide_stretta": (0.35, 2, 1.6), "irregolare": (0.5, 2.2, 1.7),
                    "colonna": (0.4, 5, 2), "vaso": (0.72, 1.4, 2), "piangente": (0.5, 2, 2)}[forma]
        u = (h - hm) / np.where(h > hm, 1 - hm, hm)
        return Rm * np.clip(1 - np.abs(u) ** a, 0, 1) ** (1 / b)
    nA = int(np.clip(np.pi * Rm * Rm * hc * 0.6 * cr["attrattori_m3"] / max(passo / 0.3, 0.5) ** 3, *cr["attrattori"]) * scala_dettaglio)
    if port == "capitozzato": nA = int(nA * 0.6)
    lob = vg.Rumore(rng, [-2, -2, -1], [2, 2, 2], 1.6)
    A = []
    while len(A) < nA:
        q = rng.uniform([-1, -1, 0], [1, 1, 1], (nA * 2, 3))
        h = q[:, 2]; rad = np.linalg.norm(q[:, :2], axis=1); dirn = q[:, :2] / (rad[:, None] + 1e-9)
        Rh = raggio_a(h) / Rm * (1 + asim * 1.2 * lob(np.c_[dirn, h]))
        ok = rad <= Rh
        if forma == "piangente":
            ok |= (rad <= Rh * 1.08) & (rad > Rh * 0.75) & (h < 0.4)
        q = q[ok]; A += list(q)
    A = np.array(A[:nA])
    ng = int(np.clip(Rm * hc / 3.0, 6, 40)); gr = A[rng.choice(len(A), ng, replace=False)]      # grumi: centri dentro l'involucro
    q_g = int(nA * D["crescita"]["quota_grumi"]); vicino = gr[rng.integers(ng, size=q_g)] + rng.normal(0, D["crescita"]["grumo_su_raggio"], (q_g, 3)) * [1, 1, Rm / max(hc, 1e-3)]
    hh_ = np.clip(vicino[:, 2], 0, 1); rv = np.linalg.norm(vicino[:, :2], axis=1)
    vicino = vicino[(rv <= raggio_a(hh_) / Rm * 1.05) & (vicino[:, 2] >= 0) & (vicino[:, 2] <= 1)]
    A = np.vstack([A[: nA - len(vicino)], vicino])
    A = np.c_[A[:, 0] * Rm + cx, A[:, 1] * Rm + cy, zb + A[:, 2] * hc]
    if forma == "piangente": A[:, 2] -= np.clip(0.4 - (A[:, 2] - zb) / hc, 0, 1) * hc * 0.6
    polloni = []; nocche = []
    if port == "capitozzato":   # testa a nocche con ricacci dritti (foto 4504cabf): 4-8 moncherini grossi, da ognuno 4-10 polloni
        A = np.zeros((0, 3)); th0 = np.array(G.P[tronchi[0][-1]]); lp = H - th0[2]
        for kk in range(int(rg.integers(4, 9))):
            a = rg.uniform(0, 2 * np.pi); el = np.radians(rg.uniform(15, 60)); dd = np.array([np.cos(a) * np.cos(el), np.sin(a) * np.cos(el), np.sin(el)])
            L0 = rg.uniform(0.12, 0.45) * (1.5 if eta in ("vecchio", "monumentale") else 1.0); par0 = tronchi[0][-1]
            n0 = G.nodo(th0 + dd * L0 * 0.5 + rng.normal(0, 0.02, 3), par0, 1); n1 = G.nodo(th0 + dd * L0, n0, 1); nocche += [n0, n1]
            for j in range(int(rg.integers(4, 11))):
                b = a + rng.normal(0, 0.6); inc = np.radians(rg.uniform(5, 38)); dv = np.array([np.cos(b) * np.sin(inc), np.sin(b) * np.sin(inc), np.cos(inc)])
                Lr = lp * rg.uniform(0.45, 1.0); m = max(3, int(Lr / 0.18)); p = np.array(G.P[n1]); pr = n1; ids = []
                for q in range(m):
                    dv = dv + np.array([0, 0, 0.02]) + rng.normal(0, 0.02, 3); dv /= np.linalg.norm(dv)
                    p = p + dv * Lr / m; pr = G.nodo(p, pr, 1); ids.append(pr)
                polloni.append((ids, rg.uniform(0.008, 0.022) * (Lr / max(lp, 0.5)) ** 0.6))
    sorgenti = [i for t in tronchi for i in t if G.P[i][2] >= zb * 0.85] or [t[-1] for t in tronchi]
    if port == "potato_da_frutto":   # 3-4 branche a vaso aperto
        nb = int(rg.integers(PT["branche"][0], PT["branche"][1] + 1)); base = tronchi[0][-1]; sorgenti = []
        for k in range(nb):
            a = 2 * np.pi * k / nb + rg.normal(0, 0.25); ang = np.radians(rg.uniform(*PT["angolo_branche_gradi"]))
            dd = np.array([np.cos(a) * np.sin(ang), np.sin(a) * np.sin(ang), np.cos(ang)]); par = base; p = np.array(G.P[base])
            for j in range(int(rg.uniform(1.2, 2.0) / passo)):
                p = p + dd * passo + rng.normal(0, 0.15 * passo, 3); par = G.nodo(p, par, 1); sorgenti.append(par)
    trop = np.array([0, 0, 1.0]) * SP["tropismo"] + sun * 0.3
    if port == "capitozzato": trop = np.array([0, 0, 1.0]); pt = 0.6
    else: pt = 1.0
    vg.colonizza(G, A, passo, passo * cr["influenza_passi"], passo * cr["uccidi_passi"], rng, tropismo=trop,
                 storto=SP["storto"] * (0.15 if port == "capitozzato" else 0.35), sorgenti=sorgenti, peso_tropismo=pt)
    P, par, tipo = G.array()
    # ------------------------------------------------ raggi (Leonardo) tarati sul diametro a 1,3 m
    r_tip = 0.0035 if eta != "giovane" else 0.0025
    r = vg.raggi_tubi(par, r_tip, leo=1.0)     # Leonardo (E111-R07) vale alla prima divisione: più in alto Σd²/d² ≈ 1
    Fz = vg.figli_di(par); t0 = np.array(tronchi[0])
    for i in t0:                                 # tratto di fusto sotto la prima divisione: d² = Σd²figli / leo
        if len(Fz[i]) > 1: break
        r[i] *= (1.0 / leo) ** 0.5
    k13 = t0[np.argmin(np.abs(P[t0, 2] - min(1.3, H * 0.3)))]
    k = (Dm_fusto / 2 - r_tip) / max(r[k13] - r_tip, 1e-6)
    r = r_tip + (r - r_tip) * k
    F = vg.figli_di(par)
    for i in range(len(par)):          # un figlio non supera il padre; il fusto non è più sottile del profilo di rastremazione
        if par[i] >= 0: r[i] = min(r[i], r[par[i]] * (1.0 if tipo[i] == 0 else 0.92))
    for t in tronchi:
        for i in t:
            z = P[i, 2]; prof = Dm_fusto / 2 * max(1 - z / (H * 1.05), 0.08) ** 0.8
            if port == "capitozzato": prof = Dm_fusto / 2 * (1.15 if z > P[t[-1], 2] - Dm_fusto else 1.0)
            r[i] = max(r[i], prof)
    for ids, rb in polloni:
        for q, i in enumerate(ids): r[i] = r_tip + (rb - r_tip) * (1 - q / len(ids)) ** 0.8
    for i in nocche: r[i] = max(r[i], Dm_fusto * rg.uniform(0.16, 0.24))
    # ------------------------------------------------ danni e morte
    vivo = np.ones(len(P), bool)          # nodi che portano foglie
    rotture = []                          # (nodo finale, raggio) con punta a schegge
    tagli = []                            # (nodo, raggio) con taglio netto o cicatrice
    def sotto(i):
        out = [i]; st = [i]
        while st:
            j = st.pop()
            for c in F[j]: out.append(c); st.append(c)
        return out
    togli = np.zeros(len(P), bool)
    cats = vg.catene(par, r)
    if "ramo_spezzato" in det:
        cand = [c for c in cats if len(c) > 6 and 0.03 < r[c[1]] < Dm_fusto * 0.45 and tipo[c[1]] == 1]
        for c in (sorted(cand, key=lambda c: -r[c[1]])[: int(rg.integers(1, 3))] if cand else []):
            j = c[int(len(c) * rg.uniform(0.3, 0.6))]
            for x in sotto(j)[1:]: togli[x] = True
            rotture.append(j)
    if port == "morto_in_piedi" or port == "caduto_o_ceppo":
        soglia = 0.014 if port == "morto_in_piedi" else 0.02
        for i in range(len(P)):
            if not togli[i] and r[i] < soglia and par[i] >= 0 and r[par[i]] >= soglia: rotture.append(par[i]); [togli.__setitem__(x, True) for x in sotto(i)]
        if rg.random() < 0.6:   # cima spezzata
            t = tronchi[0]; j = t[int(len(t) * rg.uniform(0.55, 0.85))]
            for x in sotto(j)[1:]: togli[x] = True
            rotture.append(j)
        vivo[:] = False
    if "rami_secchi" in s.get("_extra", []) or port == "di_bosco" or eta in ("vecchio", "monumentale"):
        for c in cats:   # rami bassi in ombra: senza foglie, punte cadute
            if len(c) > 3 and tipo[c[1]] == 1 and P[c[1], 2] < zb + 0.18 * hc and rg.random() < (0.5 if port == "di_bosco" else 0.25):
                for x in c[1:]: vivo[x] = False
                cut = c[min(len(c) - 1, max(2, int(len(c) * rg.uniform(0.4, 0.8))))]
                for x in sotto(cut)[1:]: togli[x] = True
                rotture.append(cut)
    if "cicatrici_di_potatura" in det or port in ("capitozzato", "potato_da_frutto"):
        cand = [c for c in cats if tipo[c[1]] == 1 and r[c[1]] > 0.03 and P[c[1], 2] < max(zb, 2.5) + 2]
        for c in cand[: int(rg.integers(2, 6))]:
            for x in c[1:]: togli[x] = True
            tagli.append((c[0], r[c[1]], P[c[1]] - P[c[0]]))
    # ------------------------------------------------ catene da far diventare tubi
    keep = ~togli
    P2 = P.copy(); cats = [[i for i in c if keep[i]] for c in vg.catene(par, r)]
    cats = [c for c in cats if len(c) >= 2]
    P2 = vg.leviga(P2, [c[1:] if tipo[c[0]] != tipo[c[-1]] else c for c in cats], volte=2, peso=0.45)
    termini = set(rotture)
    nomi_ok = set()
    # ------------------------------------------------ tubi con corteccia
    COR = D["corteccia"]; sol = SP["solchi"]; ctipo = SP["corteccia"]
    if eta in ("vecchio", "monumentale") and SP.get("corteccia_vecchia"): ctipo = SP["corteccia_vecchia"]
    if eta == "giovane" and ctipo not in ("a_strisce_bianche",): ctipo_e = "liscia"
    else: ctipo_e = ctipo
    s["corteccia"] = {"a_solchi": "a_solchi", "a_solchi_spirale": "a_solchi", "a_solchi_rombi": "a_solchi", "liscia": "liscia",
                      "a_strisce_bianche": "a_strisce_bianche", "ruvida_a_scaglie": "ruvida_a_scaglie", "a_placche": "a_placche"}[ctipo_e]
    base_col = np.array(SP["corteccia_colore"]); vecchiezza = {"giovane": 0.25, "adulto": 0.65, "vecchio": 0.9, "monumentale": 1.0}[eta]
    morto = port in ("morto_in_piedi", "caduto_o_ceppo") or s.get("_morto")
    if morto: base_col = base_col * 0.55 + np.array(col["legno_grigio"]) * 0.45
    if eta == "giovane" and ctipo != "a_strisce_bianche": base_col = base_col * 0.8 + np.array([0.45, 0.42, 0.36]) * 0.2
    rn_col = vg.Rumore(rng, P2.min(0) - 3, P2.max(0) + 3, 0.6)
    TM = COR["tela_m"]
    h_tela, rgba_tela = vg.tela_corteccia(R.caso("tela_corteccia"), ctipo_e, np.array(base_col) * 1.15, sol["largo_m"], sol["allungato"], metri=TM,
                                          px=COR["tela_px"], lichene=max(0.0, vecchiezza - 0.4) * (0 if morto else 1.2))
    mat_c = "corteccia:" + s["specie"] + ":" + str(ox) + str(oy); racc.tele[mat_c] = rgba_tela
    VB, FB, CB, UB, nB = [], [], [], [], 0
    # il fusto si spezza a 3,5 m: sotto anelli fitti per i solchi, sopra più radi
    cats2 = []
    for c in cats:
        if tipo[c[0]] == 0 and tipo[c[-1]] == 0 and len(c) > 6:
            zz = P2[c, 2]; k = int(np.argmin(np.abs(zz - 3.5)))
            if 2 < k < len(c) - 2: cats2 += [c[: k + 1], c[k:]]; continue
        cats2.append(c)
    for ci, c in enumerate(cats2):
        pts = P2[c]; rr = r[c].copy()
        is_tronco = tipo[c[1]] == 0 or tipo[c[0]] == 0 and tipo[c[-1]] == 0
        al_suolo = c[0] == tronchi[0][0] or (port == "ceduo_a_più_fusti" and is_tronco and P2[c[0], 2] < 0.5)
        if al_suolo:      # il fusto parte sotto terra
            pts = np.vstack([pts[0] - [0, 0, 0.25], pts]); rr = np.concatenate([[rr[0]], rr])
        elif tipo[c[1]] != 0:      # collare del ramo: più grosso all'attacco
            rr[0] = rr[1] * 1.1
        r0 = rr.max()
        if r0 > 0.06: lati = int(np.clip(2 * np.pi * r0 / COR["lato_m"], 12, 120))
        elif r0 > 0.006: lati = int(np.clip(round(5 + 115 * r0), 5, 14))
        else: lati = 3
        lati = max(3, int(lati * min(1.0, 0.5 + 0.5 * scala_dettaglio)))
        if r0 < COR["raggio_dettaglio_m"]: passo_a = float(np.clip(r0 * 6, 0.12, 0.6))
        else: passo_a = COR["passo_anello_m"] * (1.0 if P2[c[0], 2] < 3.4 else 2.5) * (1.0 if r0 > 0.12 else 2.0) / min(1.0, 0.5 + 0.5 * scala_dettaglio)
        tb = vg.tubo(pts, rr, lati, passo_a, chiudi=(c[-1] in termini or len(F[c[-1]]) == 0))
        C = tb["C"]; R_ = tb["R"]; th = tb["th"]; M = len(C); L = len(th)
        k_ = np.ones((M, L))
        if al_suolo:      # piede (E111-R01/R02) e lobi delle radici
            z = C[:, 2]; fp = vg.piede(np.maximum(z, 0), Dm_fusto, amp)
            lob_a = np.interp(np.maximum(z, 0) / max(Dm_fusto, 0.05), *vg.CURVA_PIEDE) * amp * (0.55 if "contrafforti_alla_base" in det else 0.3)
            ph = rg.uniform(0, 2 * np.pi); lobi = np.maximum(np.cos(nlobi * th[None, :] + ph + 0.4 * np.sin(2 * th[None, :])), -0.3)
            k_ *= (fp[:, None] + lob_a[:, None] * lobi)
            k_ *= (1 + (schiac - 1) * np.cos(th)[None, :] ** 2)
        # UV sulla tela: giri interi attorno al tubo, metri lungo il tubo (la torsione dei castagni fa girare i solchi)
        rip = max(1, int(round(2 * np.pi * r0 * 1.15 / TM)))
        tor = sol.get("torsione", 0) * vecchiezza
        U = th[None, :] / (2 * np.pi) * rip + tor * tb["s"][:, None] / TM * 0.5 + ci * 0.37
        Vv = np.repeat(tb["s"][:, None], L, 1) / TM + ci * 0.61
        if r0 >= COR["raggio_dettaglio_m"] * 0.6:
            hh = vg.campiona(h_tela, U.ravel(), Vv.ravel()).reshape(M, L)
            prof = sol["profondo_m"] * vecchiezza * min(1.0, r0 / 0.25)
            k_ *= 1 + (hh - 1) * prof / np.maximum(R_[:, None] * k_, 0.02)
        else: hh = np.ones((M, L))
        V, Fc = vg.tubo_maglia(tb, k_)
        Vr = V[: M * L]
        nc = rn_col(Vr)
        cc = np.ones((M * L, 3)) * (1 + 0.06 * nc)[:, None]
        if ctipo_e == "a_strisce_bianche" and is_tronco:
            nero = np.clip(1 - Vr[:, 2] / (0.5 + 1.0 * vecchiezza), 0, 1)
            cc = cc * (1 - nero[:, None] * 0.78)
        if ctipo_e == "a_strisce_bianche" and r0 < 0.05: cc = cc * np.array([0.42, 0.28, 0.22]) / 0.85   # rametti della betulla bruno-rossicci
        elif r0 < 0.02: cc = cc * 0.85
        if "muschio_al_piede" in add and is_tronco:      # muschio sul lato a nord (+y), sfumato verso l'alto, nei solchi prima
            ny = np.sin(th)[None, :].repeat(M, 0).ravel()
            w = np.clip((ny * 0.7 + 0.45) * np.clip(1 - Vr[:, 2] / (0.8 + Dm_fusto * 1.5), 0, 1) * 1.6 - 0.25 + 0.25 * (1 - hh.ravel()), 0, 1)
            cc = cc * (1 - w[:, None]) + np.array(col["muschio"]) / np.maximum(base_col * 1.15, 0.05) * (0.85 + 0.15 * nc[:, None]) * w[:, None]
        if morto:     # corteccia caduta a pezze: sotto legno grigio, 1 cm più in dentro
            pz = vg.Rumore(rng, Vr.min(0) - 1, Vr.max(0) + 1, 0.9)(Vr) > 0.3
            cc = np.where(pz[:, None], np.array(col["legno_grigio"]) / np.maximum(base_col * 1.15, 0.05) * 0.9, cc)
            if r0 > 0.04:
                dv = (Vr - np.repeat(C, L, 0)); dv /= np.linalg.norm(dv, axis=1, keepdims=True) + 1e-9; V[: M * L][pz] -= dv[pz] * 0.01
        cc *= (0.7 + 0.3 * np.clip(Vr[:, 2] / 0.35, 0, 1))[:, None]     # ombra al piede
        UV = np.c_[U.ravel(), Vv.ravel()]
        if len(V) > M * L: cc = np.vstack([cc, np.array(SP["legno"]) / np.maximum(base_col * 1.15, 0.05) * 0.8]); UV = np.vstack([UV, [[0.5, 0.5]]])
        # punta rotta a schegge (foto 273ee07e): ultimo anello spinto avanti a punte disuguali, legno chiaro
        if c[-1] in termini and tb["chiudi"]:
            T = tb["T"][-1]; sp_ = rng.uniform(0, 1, L) ** 2 * R_[-1] * rg.uniform(1.5, 3.5); sp_[-1] = sp_[0]
            sel = np.arange(L) + (M - 1) * L
            V[sel] += T[None, :] * sp_[:, None] - (V[sel] - C[-1]) * (sp_ / (sp_.max() + 1e-9) * 0.6)[:, None]
            V[-1] = C[-1] + T * sp_.mean() * 0.5
            lc = np.array(SP["legno"]) / np.maximum(base_col * 1.15, 0.05)
            cc[sel] = lc * rng.uniform(0.85, 1.1, (L, 1)); cc[-1] = lc * 0.7
            if M > 1: cc[sel - L] = cc[sel - L] * 0.5 + lc * 0.5
        VB.append(V); FB.append(Fc + nB); CB.append(np.clip(cc, 0, 1)); UB.append(UV); nB += len(V)
    if VB: racc.aggiungi(mat_c, np.vstack(VB) @ _rz(rot_z).T + [ox, oy, 0], np.vstack(FB), np.vstack(CB), np.vstack(UB))
    mis["triangoli_rami"] = int(sum(len(f) for f in FB))
    # ------------------------------------------------ danni sul fusto: cavità e cicatrici (vertici del tubo del fusto)
    Vb, Fb, Cb = racc.g[mat_c][-1]
    if "cavità_nel_tronco" in det or (port == "morto_in_piedi" and rg.random() < 0.5) or (eta == "monumentale" and rg.random() < 0.5) or (s["specie"] == "olivo" and eta != "giovane"):
        h0 = rg.uniform(0.3, 1.6) * (1 if eta != "monumentale" else 1.4); hh = rg.uniform(*D["danni"]["cavita_nel_tronco"]["altezza_m"]) * max(1, Dm_fusto)
        ac = rg.uniform(0, 2 * np.pi); dirc = np.array([np.cos(ac), np.sin(ac), 0])
        Vl = (Vb - [ox, oy, 0]) @ _rz(rot_z)
        ct = np.array([P2[tronchi[0][0]][0], P2[tronchi[0][0]][1], 0])
        rel = Vl - ct; rad = np.linalg.norm(rel[:, :2], axis=1); dl = rel[:, :2] / (rad[:, None] + 1e-9)
        cosang = dl @ dirc[:2]; zz = (rel[:, 2] - h0 - hh / 2) / (hh / 2)
        wa = rg.uniform(0.35, 0.6)
        e = ((1 - cosang) / (1 - np.cos(wa * np.pi))) ** 2 + zz ** 2       # ellisse sull'angolo e sull'altezza
        vicino = rad < Dm_fusto * 1.3
        dentro = (e < 1) & vicino; labbro = (e >= 1) & (e < 1.6) & vicino
        Vl[dentro, :2] -= dl[dentro] * (rad[dentro, None] * 0.7 * (1 - e[dentro, None]) ** 0.5)
        Vl[labbro, :2] += dl[labbro] * (Dm_fusto * 0.06 * np.sin((e[labbro, None] - 1) / 0.6 * np.pi))
        Cb[dentro] = np.array(col["marcio"]) / np.maximum(base_col * 1.15, 0.05) * (0.7 + 0.6 * rng.random((dentro.sum(), 1)))
        Cb[labbro] = Cb[labbro] * 1.08
        Vb[:] = Vl @ _rz(rot_z).T + [ox, oy, 0]
        mis["cavita"] = {"quota_m": round(h0, 2), "alta_m": round(hh, 2)}
    VC, FC_, CC_ = [], [], []; nC = 0
    for (j, rt, dirv) in tagli:      # cicatrice di potatura: disco grigio con cercine
        d = dirv / (np.linalg.norm(dirv) + 1e-9); p = P2[j] + d * r[j] * 0.95
        a = np.cross(d, [0, 0, 1.0]); a = a / (np.linalg.norm(a) + 1e-9); b = np.cross(d, a)
        th = np.linspace(0, 2 * np.pi, 16, endpoint=False); ring = []
        for rad_, off in ((rt * 1.3, -0.3), (rt * 1.15, 0.25), (rt * 0.95, 0.35), (rt * 0.85, 0.2)):
            ring.append(p + d * off * rt + rad_ * (np.cos(th)[:, None] * a + np.sin(th)[:, None] * b))
        V = np.vstack(ring + [p[None, :] + d * 0.18 * rt]); F = []
        for k in range(3):
            for i in range(16): F += [(k * 16 + i, k * 16 + (i + 1) % 16, (k + 1) * 16 + i), ((k + 1) * 16 + i, k * 16 + (i + 1) % 16, (k + 1) * 16 + (i + 1) % 16)]
        for i in range(16): F.append((48 + i, 48 + (i + 1) % 16, 64))
        C = np.vstack([np.tile(base_col, (32, 1)), np.tile(np.array(col["legno_grigio"]) * 0.85, (32, 1)), np.array(col["legno_grigio"]) * [0.6, 0.58, 0.55]])
        VC.append(V); FC_.append(np.array(F) + nC); CC_.append(C); nC += len(V)
    if VC: racc.aggiungi("legno_vivo", np.vstack(VC) @ _rz(rot_z).T + [ox, oy, 0], np.vstack(FC_), np.vstack(CC_))
    # ------------------------------------------------ rametti e foglie
    F2 = vg.figli_di(par)
    punte = [i for i in range(len(P)) if keep[i] and vivo[i] and not any(keep[c] for c in F2[i]) and (r[i] < 0.03 or tipo[i] == 0) and i not in termini]
    secondarie = [i for i in range(len(P)) if keep[i] and vivo[i] and r[i] < 0.02 and i not in punte and tipo[i] == 1 and rg.random() < 0.7]
    basi = np.array(punte + secondarie, int)
    if len(basi) and port not in ("capitozzato",):
        ellc0 = np.array([cx, cy, zb + hc * 0.5]); er0 = np.array([Rm, Rm, hc * 0.5]) + 1e-3
        rho0 = np.linalg.norm((P2[basi] - ellc0) / er0, axis=1)
        tieni = rng.random(len(basi)) < np.clip((rho0 - 0.25) / 0.45, D["carte"]["dentro_minimo"], 1.0); basi = basi[tieni]
    if port not in ("capitozzato", "morto_in_piedi") and not s.get("_spoglio") and not s.get("_morto"):   # i fusti portano rametti fin dove entrano nella chioma
        cima = [i for t in tronchi for i in t[int(len(t) * 0.65):] if vivo[i]]
        if cima: basi = np.unique(np.concatenate([basi, np.array(cima[::2], int)]))
    foglie_on = port not in ("morto_in_piedi", "caduto_o_ceppo") and not s.get("_spoglio")
    sempre = SP["colori"].get("sempreverde", False)
    marc = s["specie"] in ("quercia", "faggio") and eta == "giovane"
    if stg == "inverno" and not sempre and not marc: foglie_on = False
    nfoglie = 0
    FD = D["foglie"]
    if len(basi) and foglie_on:
        nb = len(basi); rr_ = R.caso("rametti")
        per = rr_.integers(FD["rametti_per_punta"][0], FD["rametti_per_punta"][1] + 1, nb)
        npf = int(sum(per)); bud = D["carte"]["massimo"] * scala_dettaglio
        if npf > bud: per = np.maximum(1, np.round(per * bud / npf)).astype(int)
        Bi = np.repeat(basi, per); Pb = P2[Bi]
        dpar = P2[Bi] - P2[np.maximum(par[Bi], 0)]; dpar /= np.linalg.norm(dpar, axis=1, keepdims=True) + 1e-9
        dirs = dpar + rng.normal(0, 0.55, (len(Bi), 3)); dirs[:, 2] += 0.15
        out = Pb[:, :2] - [cx, cy]; out /= np.linalg.norm(out, axis=1, keepdims=True) + 1e-9; dirs[:, :2] += out * 0.4
        pend = SP.get("pendulo", 0.0)
        L_ = rr_.uniform(*FD["rametto_m"], len(Bi)) * (1 + 1.8 * pend * (rng.random(len(Bi)) < 0.6))
        nf = rr_.integers(FD["foglie_per_rametto"][0], FD["foglie_per_rametto"][1] + 1, len(Bi))
        if pend: nf = nf + (L_ > 0.4) * 4
        # colori della stagione con ombra interna (più scuro dentro la chioma, più chiaro in cima)
        cs = SP["colori"]; ellc = np.array([cx, cy, zb + hc * 0.5]); er = np.array([Rm, Rm, hc * 0.5])
        rho = np.linalg.norm((Pb - ellc) / er, axis=1); ombra = 0.72 + 0.38 * np.clip(rho, 0, 1) ** 1.3 + 0.12 * np.clip((Pb[:, 2] - zb) / hc, 0, 1)
        if stg == "autunno" and not sempre:
            pal = np.array(cs["autunno"]); base = pal[rr_.integers(len(pal), size=len(Bi))]
            verdi = rr_.random(len(Bi)) < 0.12 * (1 - np.clip(rho, 0, 1)); base[verdi] = np.array(cs["estate"])
        elif stg == "inverno": base = np.tile(cs.get("marcescenti", cs["estate"]), (len(Bi), 1)) if not sempre else np.tile(cs["estate"], (len(Bi), 1))
        elif stg == "primavera": base = np.tile(cs["primavera"], (len(Bi), 1))
        else: base = np.tile(cs["estate"], (len(Bi), 1))
        base = base * ombra[:, None]
        sag = D["sagome_foglie"][SP["foglia"]]; fl = SP["foglia_l_m"] * (0.7 if stg == "primavera" else 1.0) * (1.2 if eta == "giovane" else 1.0)
        # carte di fogliame: rametti disegnati sulla tela della specie e della stagione (tela × ombra del vertice)
        CT = D["carte"]; L_c = float(np.clip(H / 14.0, 0.45, 1.5)) * fl * CT["foglie_per_carta"] * rr_.uniform(0.85, 1.15, len(Bi)) * (1 + 1.2 * pend)
        nvar = CT["varianti_lato"]
        if stg == "autunno" and not sempre: palt = cs["autunno"] + [cs["estate"]] * 0
        elif stg == "inverno": palt = [cs.get("marcescenti", cs["estate"])] if not sempre else [cs["estate"]]
        elif stg == "primavera": palt = [cs["primavera"]]
        else: palt = [cs["estate"]]
        palt = [np.array(c) * f for c in palt for f in (0.85, 1.0, 1.12)]
        tela = vg.tela_fogliame(R.caso("tela"), sag, palt, fl / (fl * CT["foglie_per_carta"]) * 256 * 1.0, np.array(base_col) * 0.8,
                                n=nvar, cella=CT["cella_px"], opposte=SP.get("foglie_opposte", False), pendulo=pend,
                                fiori=SP.get("fiori") if stg == "primavera" else None, foglie_per=CT["fittezza"] * (0.45 if (stg == "inverno" and marc) else 1.0))
        mat = "fogliame:" + s["specie"] + ":" + str(ox) + str(oy)
        racc.tele[mat] = tela
        nrm = np.tile([0, 0, 1.0], (len(Bi), 1)) + rng.normal(0, 0.6, (len(Bi), 3)) + np.c_[out * 0.5, np.zeros(len(Bi))]
        dirs = dirs * [1, 1, 1]; dirs[:, 2] -= pend * 1.2
        Vc, Fc, UVc = vg.carte(Pb - dirs / (np.linalg.norm(dirs, axis=1, keepdims=True) + 1e-9) * L_c[:, None] * 0.12, dirs, nrm, L_c,
                               np.full(len(Bi), CT["larga_su_lunga"]), rr_.integers(0, nvar * nvar, len(Bi)), n=nvar)
        ombra_v = np.repeat(ombra, 6); tinta = np.clip(np.repeat(rr_.uniform(0.85, 1.12, len(Bi)), 6)[:, None] * ombra_v[:, None] * np.array([1.0, 1.0, 1.0]), 0, 1.3)
        base_idx = np.arange(len(Vc)) % 6 < 3; tinta[base_idx] *= 0.82
        racc.aggiungi(mat, Vc @ _rz(rot_z).T + [ox, oy, 0], Fc, np.clip(tinta, 0, 1), UVc)
        att = Pb + dirs / (np.linalg.norm(dirs, axis=1, keepdims=True) + 1e-9) * L_c[:, None] * rr_.uniform(0.2, 0.7, (len(Bi), 1))
        nfoglie = int(len(Bi) * CT["foglie_per_carta"] * 2.5)
        mis["carte_fogliame"] = int(len(Bi))
        # fiori (primavera, alberi da frutto) e frutti
        if "frutti" in add and SP.get("frutti"):
            tipo_f = list(SP["frutti"])[int(R.caso("frutto").integers(len(SP["frutti"])))]; FT = SP["frutti"][tipo_f]; s["_frutto"] = tipo_f
            nfr = int(min(len(att) * (0.25 if stg == "autunno" else 0.12), 160)); sel = att[rng.choice(len(att), nfr, replace=False)] if nfr else np.zeros((0, 3))
            VF, FF, CF = _frutti(sel - [0, 0, FT["diametro_m"] * 0.6], FT, rng, maturi=(stg == "autunno"))
            racc.aggiungi("frutti", VF @ _rz(rot_z).T + [ox, oy, 0], FF, CF)
            mis["frutti"] = {"tipo": tipo_f, "quanti": int(nfr)}
    mis["foglie"] = int(nfoglie)
    # ------------------------------------------------ addosso
    tr = tronchi[0]; Pt = P2[tr]
    def sul_fusto(z, ang, fuori=0.0):
        i = int(np.argmin(np.abs(Pt[:, 2] - z))); rad = r[tr[i]] * vg.piede(z, Dm_fusto, amp)
        return Pt[i] + np.array([np.cos(ang), np.sin(ang), 0]) * (rad + fuori), np.array([np.cos(ang), np.sin(ang), 0])
    if "edera" in add:
        _edera(sul_fusto, min(H * rg.uniform(0.3, 0.6), Pt[-1, 2]), D, rng, racc, ox, oy, rot_z)
    if "funghi_a_mensola" in add:
        _funghi(sul_fusto, rg, rng, D, racc, ox, oy, rot_z, Dm_fusto)
    if "nido" in add and len(cats) > 3:
        forc = [i for i in range(len(P)) if keep[i] and len([c for c in F2[i] if keep[c]]) >= 2 and r[i] > 0.04 and P2[i, 2] > zb]
        if forc: _nido(P2[forc[int(rg.integers(len(forc)))]], rng, racc, ox, oy, rot_z)
    if "vischio" in add:
        cand = [i for i in range(len(P)) if keep[i] and 0.015 < r[i] < 0.06 and P2[i, 2] > zb + hc * 0.3]
        for i in (rg.choice(cand, min(len(cand), int(rg.integers(2, 6))), replace=False) if cand else []):
            _vischio(P2[i], rg.uniform(0.25, 0.55), D, rng, racc, ox, oy, rot_z)
    if "altalena_o_corda" in add:
        cand = [c for c in cats if tipo[c[1]] == 1 and r[c[1]] > 0.06 and 2.2 < P2[c[1], 2] < 6.5]
        if cand:
            c = max(cand, key=lambda c: r[c[1]]); j = c[min(len(c) - 1, 3)]; _altalena(P2[j], r[j], P2[j] - P2[c[0]], D, rng, racc, ox, oy, rot_z)
    if "immagine_sacra_o_croce" in add:
        p, n = sul_fusto(1.8, -np.pi / 2 + rg.normal(0, 0.3)); _edicola(p, n, D, rng, racc, ox, oy, rot_z)
    # ------------------------------------------------ al piede
    if ground: _al_piede(R, s, P2, r, tronchi, Dm_fusto, amp, Rm, cx, cy, stg, SP, D, rng, rg, racc, ox, oy, rot_z, eta, port)
    return mis

def _rz(a):
    c, s = np.cos(a), np.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])

def _sfera(centri, raggi, sudd=1, allungato=1.0):
    import trimesh
    ic = trimesh.creation.icosphere(subdivisions=sudd); v0 = ic.vertices * [1, 1, allungato]; f0 = ic.faces
    n = len(centri); V = (centri[:, None, :] + v0[None] * np.asarray(raggi)[:, None, None]).reshape(-1, 3)
    F = (np.arange(n)[:, None, None] * len(v0) + f0[None]).reshape(-1, 3); return V, F, len(v0)

def _frutti(centri, FT, rng, maturi):
    V, F, nv = _sfera(centri, np.full(len(centri), FT["diametro_m"] / 2) * rng.uniform(0.85, 1.15, len(centri)), 1, FT.get("allungato", 1.0))
    pal = np.array(FT["colori"]); c = pal[rng.integers(len(pal), size=len(centri))] * (1 if maturi else 0.85)
    if not maturi: c = c * 0.5 + np.array([0.35, 0.45, 0.15]) * 0.5
    C = np.repeat(c, nv, 0) * (0.85 + 0.3 * ((V[:, 2] - np.repeat(centri[:, 2], nv)) / FT["diametro_m"] + 0.5))[:, None]
    return V, F, C

def _edera(sul_fusto, alto, D, rng, racc, ox, oy, rot):
    """Edera: 2-4 fusti che salgono a spirale stretti al tronco, foglie scure a 3-5 lobi fitte (sempreverde)."""
    cen, nor, ass, ll = [], [], [], []
    for k in range(int(rng.integers(2, 5))):
        a0 = rng.uniform(0, 2 * np.pi); giri = rng.uniform(0.2, 0.9); zz = np.linspace(0.0, alto * rng.uniform(0.6, 1.0), 60)
        for z in zz:
            a = a0 + giri * 2 * np.pi * z / max(alto, 1)
            for _ in range(3):
                aa = a + rng.normal(0, 0.35); p, n = sul_fusto(z + rng.normal(0, 0.05), aa, 0.015)
                cen.append(p); nor.append(n + rng.normal(0, 0.25, 3)); ass.append(np.array([0, 0, 1.0]) + rng.normal(0, 0.5, 3)); ll.append(rng.uniform(0.05, 0.09))
    cen = np.array(cen); c = np.array(D["colori"]["edera"]) * rng.uniform(0.75, 1.35, (len(cen), 1))
    V, F, C = vg.foglie(cen, np.array(nor), np.array(ass), np.array(ll), D["sagome_foglie"]["edera"], 0.1, c, rng)
    racc.aggiungi("edera", V @ _rz(rot).T + [ox, oy, 0], F, C)

def _funghi(sul_fusto, rg, rng, D, racc, ox, oy, rot, Dm):
    """Funghi a mensola: mezze mensole a strati sul fusto, bordo chiaro."""
    VV, FF, CC, n = [], [], [], 0; z0 = rg.uniform(0.4, 2.0); a0 = rg.uniform(0, 2 * np.pi)
    for k in range(int(rg.integers(2, 7))):
        z = z0 + k * rg.uniform(0.06, 0.14); a = a0 + rng.normal(0, 0.25); w = rg.uniform(0.08, 0.22) * max(0.6, Dm)
        p, nn = sul_fusto(z, a, -0.01); lat = np.array([-nn[1], nn[0], 0])
        th = np.linspace(-np.pi / 2, np.pi / 2, 9); ring_o = p + (np.cos(th)[:, None] * nn * w + np.sin(th)[:, None] * lat * w * 1.2)
        ring_i = p + (np.cos(th)[:, None] * nn * w * 0.4 + np.sin(th)[:, None] * lat * w * 1.1)
        top = np.vstack([ring_i + [0, 0, w * 0.18], ring_o + [0, 0, w * 0.05]]); bot = np.vstack([ring_i - [0, 0, w * 0.02], ring_o - [0, 0, w * 0.03]])
        V = np.vstack([top, bot]); F = []
        for i in range(8):
            F += [(i, i + 1, 9 + i), (i + 1, 10 + i, 9 + i), (18 + i, 27 + i, 19 + i), (19 + i, 27 + i, 28 + i), (9 + i, 10 + i, 27 + i), (10 + i, 28 + i, 27 + i)]
        pal = np.array(D["colori"]["funghi"]); c = pal[rng.integers(len(pal))]
        C = np.vstack([np.tile(c, (9, 1)), np.tile([0.85, 0.8, 0.68], (9, 1)), np.tile(c * 0.7, (9, 1)), np.tile([0.8, 0.75, 0.62], (9, 1))])
        VV.append(V); FF.append(np.array(F) + n); CC.append(C); n += len(V)
    racc.aggiungi("funghi", np.vstack(VV) @ _rz(rot).T + [ox, oy, 0], np.vstack(FF), np.vstack(CC))

def _bastoncino(a, b, r, lati=4):
    tb = vg.tubo(np.array([a, b]), [r, r * 0.8], lati, np.linalg.norm(b - a) + 1e-3, chiudi=False); return vg.tubo_maglia(tb)

def _nido(p, rng, racc, ox, oy, rot):
    VV, FF, n = [], [], 0
    for k in range(70):
        a = rng.uniform(0, 2 * np.pi); rr = rng.uniform(0.1, 0.17); z = rng.uniform(0, 0.09)
        q = p + [rr * np.cos(a), rr * np.sin(a), z]; t = np.array([-np.sin(a), np.cos(a), rng.normal(0, 0.2)]) * rng.uniform(0.15, 0.3)
        V, F = _bastoncino(q - t / 2, q + t / 2, 0.004); VV.append(V); FF.append(F + n); n += len(V)
    V = np.vstack(VV); C = np.array([0.4, 0.32, 0.22]) * (0.7 + 0.5 * rng.random((len(V), 1)))
    racc.aggiungi("rametti", V @ _rz(rot).T + [ox, oy, 0], np.vstack(FF), C)

def _vischio(p, raggio, D, rng, racc, ox, oy, rot):
    """Vischio: palla di rametti a forcella con foglie a coppie, verde giallo (si vede bene d'inverno)."""
    n = int(80 * raggio / 0.4); dirs = rng.normal(size=(n, 3)); dirs /= np.linalg.norm(dirs, axis=1, keepdims=True)
    P0 = p + dirs * raggio * rng.uniform(0.1, 0.7, (n, 1)); c = np.tile(D["colori"]["vischio"], (n, 1))
    (V, F, C), (Vt, Ft), _ = vg.rametti(P0, dirs, np.full(n, raggio * 0.4), np.full(n, 2), rng, D["sagome_foglie"]["stretta"], 0.05, 0.1, c, raggio_r=0.003, opposte=True)
    racc.aggiungi("foglie", V @ _rz(rot).T + [ox, oy, 0], F, C)
    racc.aggiungi("rametti", Vt @ _rz(rot).T + [ox, oy, 0], Ft, np.tile([0.45, 0.5, 0.25], (len(Vt), 1)))

def _altalena(p, r, d, D, rng, racc, ox, oy, rot):
    d = d / (np.linalg.norm(d) + 1e-9); lat = np.cross(d, [0, 0, 1.0]); lat /= np.linalg.norm(lat) + 1e-9
    VV, FF, CC, n = [], [], [], 0; seat_z = 0.5
    for sg in (1, -1):
        a = p + lat * 0.22 * sg; b = np.array([a[0], a[1], seat_z])
        V, F = _bastoncino(a, b, 0.012, 5); VV.append(V); FF.append(F + n); CC.append(np.tile(D["colori"]["corda"], (len(V), 1))); n += len(V)
    c = np.array([p[0], p[1], seat_z]); e = [lat * 0.28, np.cross(lat, [0, 0, 1.0]) * 0.11, np.array([0, 0, 0.025])]
    V = np.array([c + sx * e[0] + sy * e[1] + sz * e[2] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)])
    F = np.array([(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)])
    VV.append(V); FF.append(F + n); CC.append(np.tile([0.55, 0.42, 0.28], (8, 1)))
    racc.aggiungi("legno_lavorato", np.vstack(VV) @ _rz(rot).T + [ox, oy, 0], np.vstack(FF), np.vstack(CC))

def _scatola(c, ax, dims):
    e = [ax[i] * dims[i] / 2 for i in range(3)]
    V = np.array([c + sx * e[0] + sy * e[1] + sz * e[2] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)])
    F = np.array([(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)])
    return V, F

def _edicola(p, n, D, rng, racc, ox, oy, rot):
    """Edicola votiva inchiodata al tronco: cassetta di legno col tettuccio a due falde e un'immagine dipinta."""
    lat = np.array([-n[1], n[0], 0]); up = np.array([0, 0, 1.0]); VV, FF, CC, k = [], [], [], 0
    def agg(V, F, c):
        nonlocal k; VV.append(V); FF.append(F + k); CC.append(np.tile(c, (len(V), 1))); k += len(V)
    agg(*_scatola(p + n * 0.06, [lat, n, up], [0.22, 0.1, 0.28]), [0.42, 0.3, 0.2])
    agg(*_scatola(p + n * 0.112, [lat, n, up], [0.15, 0.006, 0.19]), [0.65, 0.5, 0.25])     # immagine
    agg(*_scatola(p + n * 0.116 + up * 0.02, [lat, n, up], [0.06, 0.004, 0.1]), [0.25, 0.3, 0.55])
    for sg in (1, -1):
        ax = lat * np.cos(0.6) * sg + up * np.sin(0.6); agg(*_scatola(p + n * 0.06 + up * 0.17 + lat * 0.065 * sg, [ax, n, np.cross(ax, n) * sg], [0.17, 0.15, 0.015]), [0.35, 0.24, 0.16])
    racc.aggiungi("legno_lavorato", np.vstack(VV) @ _rz(rot).T + [ox, oy, 0], np.vstack(FF), np.vstack(CC))

def _al_piede(R, s, P2, r, tronchi, Dm, amp, Rm, cx, cy, stg, SP, D, rng, rg, racc, ox, oy, rot, eta, port):
    col = D["colori"]; ap = s["al_piede"]; base = P2[tronchi[0][0]]; rt = Dm / 2 * (1 + amp)
    raggio = rt * 2.2 + 0.7 if ap != "radici_e_terra" else max(1.0, rt * 4)
    tinta_t = col["terra"]
    if ap in ("erba", "foglie_cadute", "radici_e_terra", "altri_alberi", "cespugli", "panca_attorno_al_tronco"):
        V, F, C = vg.disco_terra(rng, raggio, tinta_t, rilievo=0.03 + 0.03 * Dm)
        racc.aggiungi("terra", (V + [base[0], base[1], 0]) @ _rz(rot).T + [ox, oy, 0], F, C)
    # radici affioranti (dettaglio o terra smossa): tubi che escono dai lobi e si infilano nel terreno
    if "radici_affioranti" in s["dettagli"] or ap == "radici_e_terra" or "contrafforti_alla_base" in s["dettagli"]:
        VV, FF, CC, n = [], [], [], 0
        for k in range(int(rg.integers(4, 9))):
            a = rg.uniform(0, 2 * np.pi); d = np.array([np.cos(a), np.sin(a), 0]); L = rg.uniform(0.8, 2.6) * max(Dm, 0.35)
            rr0 = Dm * rg.uniform(0.06, 0.12); zz = rg.uniform(0.0, 0.04)
            pts = np.array([base + d * rt * 0.6 + [0, 0, Dm * 0.25], base + d * (rt + L * 0.3) + [0, 0, zz + rr0 * 0.4], base + d * (rt + L * 0.7) + [0, 0, zz * 0.5], base + d * (rt + L) + [0, 0, -0.1]])
            pts[1:, :2] += rng.normal(0, 0.12 * L, (3, 2))
            tb = vg.tubo(pts, [rr0 * 1.4, rr0, rr0 * 0.55, rr0 * 0.2], int(np.clip(6 + 80 * rr0, 6, 16)), 0.06, chiudi=True)
            V, F = vg.tubo_maglia(tb, 1 + 0.12 * rng.normal(size=(len(tb["C"]), len(tb["th"]))) * 0.3)
            V[:, 2] = V[:, 2] * 0.6
            C = np.array(SP["corteccia_colore"]) * (0.7 + 0.25 * rng.random((len(V), 1)))
            C = C * (0.6 + 0.4 * np.clip(V[:, 2] / 0.1, 0, 1))[:, None] + np.array(tinta_t) * 0.3 * (V[:, 2] < 0.03)[:, None]
            VV.append(V); FF.append(F + n); CC.append(C); n += len(V)
        racc.aggiungi("radici", np.vstack(VV) @ _rz(rot).T + [ox, oy, 0], np.vstack(FF), np.vstack(CC))
    if ap in ("erba", "altri_alberi", "cespugli", "panca_attorno_al_tronco"):
        re_ = max(raggio * 1.8, 2.5); nn = int(np.clip(420 * re_ * re_, 1500, 9000)); ang = rng.uniform(0, 2 * np.pi, nn)
        rr = rt * 0.9 + np.sqrt(rng.uniform(0, 1, nn)) * (re_ - rt) * (1 + 0.15 * np.sin(5 * ang + rng.uniform(0, 6)))
        pts = np.c_[rr * np.cos(ang), rr * np.sin(ang)] + base[:2]
        pal = col["erba_autunno"] if stg in ("autunno", "inverno") else col["erba"]
        V, F, C = vg.fili_d_erba(rng, pts, (0.05, 0.3), pal)
        racc.aggiungi("erba", V @ _rz(rot).T + [ox, oy, 0], F, C)
    if ap == "foglie_cadute" or (stg == "autunno" and SP["colori"].get("sempreverde") is None and ap == "erba"):
        nn = int(np.clip(900 * raggio, 600, 4000)); ang = rng.uniform(0, 2 * np.pi, nn); rr = rt + np.sqrt(rng.uniform(0, 1, nn)) * (raggio * 1.1 - rt)
        cen = np.c_[rr * np.cos(ang) + base[0], rr * np.sin(ang) + base[1], 0.006 + rng.uniform(0, 0.02, nn)]
        pal = np.array(SP["colori"]["autunno"] if not SP["colori"].get("sempreverde") else [SP["colori"]["estate"]]) * 0.85
        c = pal[rng.integers(len(pal), size=nn)] * rng.uniform(0.6, 1.0, (nn, 1)); c = c * 0.75 + np.array([0.35, 0.25, 0.15]) * 0.25
        V, F, C = vg.foglie(cen, np.tile([0, 0, 1.0], (nn, 1)) + rng.normal(0, 0.35, (nn, 3)), rng.normal(size=(nn, 3)) * [1, 1, 0.1], np.full(nn, SP["foglia_l_m"]) * rng.uniform(0.7, 1.1, nn), D["sagome_foglie"][SP["foglia"]], 0.25, c, rng)
        racc.aggiungi("foglie", V @ _rz(rot).T + [ox, oy, 0], F, C)
    if ap == "panca_attorno_al_tronco":
        VV, FF, CC, k = [], [], [], 0; rp = rt + 0.12; lati = 6 if rp < 0.6 else 8; z = 0.45
        for i in range(lati):
            a0 = 2 * np.pi * i / lati; a1 = 2 * np.pi * (i + 1) / lati; am = (a0 + a1) / 2
            dm = np.array([np.cos(am), np.sin(am), 0]); lat = np.array([-dm[1], dm[0], 0])
            lungo = 2 * (rp + 0.2) * np.tan(np.pi / lati)
            for j, off in enumerate((0.06, 0.2, 0.34)):
                c = base + dm * (rp + off) + [0, 0, z]; lj = lungo * (rp + off) / (rp + 0.2)
                V, F = _scatola(c, [lat, dm, np.array([0, 0, 1.0])], [lj * 0.98, 0.12, 0.035]); VV.append(V); FF.append(F + k); CC.append(np.tile(np.array([0.5, 0.38, 0.25]) * rng.uniform(0.85, 1.1), (8, 1))); k += 8
            for off in (0.08, 0.32):
                c = base + dm * (rp + off) + [0, 0, z / 2]
                V, F = _scatola(c, [lat, dm, np.array([0, 0, 1.0])], [0.07, 0.07, z]); VV.append(V); FF.append(F + k); CC.append(np.tile([0.42, 0.32, 0.22], (8, 1))); k += 8
        racc.aggiungi("legno_lavorato", np.vstack(VV) @ _rz(rot).T + [ox, oy, 0], np.vstack(FF), np.vstack(CC))
    if ap == "altri_alberi":       # 1-2 giovani della stessa specie (bosco coerente: stessa famiglia, sagome diverse)
        for k in range(int(rg.integers(1, 3))):
            a = rg.uniform(0, 2 * np.pi); dd = rg.uniform(Rm * 0.5, Rm * 0.9) + 1.0
            s2 = dict(s); s2.update({"età": "giovane", "portamento": "di_bosco", "dettagli": [], "addosso": [], "al_piede": "erba"})
            R2 = Regole(PEZZO, R.seme * 31 + k + 1)
            crea(R2, s2, racc, ox + (base[0] + dd * np.cos(a)) * np.cos(rot) - (base[1] + dd * np.sin(a)) * np.sin(rot),
                 oy + (base[0] + dd * np.cos(a)) * np.sin(rot) + (base[1] + dd * np.sin(a)) * np.cos(rot), scala_dettaglio=0.45, ground=False, rot_z=rg.uniform(0, 6.28))
    if ap == "cespugli":
        try:
            import cespuglio as ce
            for k in range(int(rg.integers(2, 4))):
                a = rg.uniform(0, 2 * np.pi); dd = rt + rg.uniform(0.6, 2.0)
                ce.crea_semplice(R.seme * 17 + k, racc, ox + base[0] + dd * np.cos(a), oy + base[1] + dd * np.sin(a), stg)
        except ImportError:
            pass

def registro_variabili(s, D):
    G = D["variabili"]["gruppi"]; NC = D["variabili"]["non_costruibili"]
    return {k: {"variabile": G[k], "valore": s[k], "stato": "costruito", "valori_non_costruibili": NC.get(k, [])} for k in G}

STAGIONE_DA_SCENA = {"primavera": "primavera_foglie_nuove_o_fiori", "estate": "estate_piena_chioma", "autunno": "autunno_foglie_colorate", "inverno": "inverno_spoglio"}

def costruisci(specie=None, posizione=(0.0, 0.0), seme=1, scelte=None, stagione=None, racc=None, scala_dettaglio=1.0, rot_z=0.0, terreno=True, contesto=None):
    """Per le scene (campo, villaggio): una latifoglia nella raccolta racc. scelte = valori della scheda (portamento, età, dettagli…);
    stagione: primavera/estate/autunno/inverno (o il valore della scheda); scelte {"stato": "spoglio"} toglie le foglie,
    {"stato": "innevato"} la fa d'inverno con la neve sui rami, {"stato": "morto"} la fa secca in piedi, {"stato": "in_fiore"} primavera fiorita.
    Ritorna (racc, scelte usate, misure)."""
    R = Regole(PEZZO, seme); sv = json.load(open(os.path.join(RICERCA, "schede-variabili", "albero.json"), encoding="utf-8"))
    sc = dict(scelte or {}); stato = sc.pop("stato", None)
    if specie: sc["specie"] = specie
    if stagione: sc["stagione"] = STAGIONE_DA_SCENA.get(stagione, stagione)
    if stato in ("innevato", "spoglio"): sc["stagione"] = "inverno_spoglio"
    if stato == "in_fiore": sc["stagione"] = "primavera_foglie_nuove_o_fiori"
    if stato == "morto": sc["portamento"] = "morto_in_piedi"
    sc = {k: v for k, v in sc.items() if k in R.dati["variabili"]["gruppi"]}
    s = scegli(R, sv, sc, contesto or {})
    if stato == "spoglio": s["_spoglio"] = True
    racc = racc if racc is not None else vg.Raccolta()
    prima = {m: len(v) for m, v in racc.g.items()}
    nuovi = lambda: {m: racc.g[m][prima.get(m, 0):] for m in racc.g}
    if s["portamento"] == "caduto_o_ceppo":       # albero_a_terra costruisce all'origine: si gira e si sposta dopo
        import albero_a_terra as at
        mis = at.crea(R, s, racc); c, sn = np.cos(rot_z), np.sin(rot_z)
        for m, pezzi in nuovi().items():
            for i, (v, f, col) in enumerate(pezzi):
                v = v @ np.array([[c, -sn, 0], [sn, c, 0], [0, 0, 1]]).T + [posizione[0], posizione[1], 0]; pezzi[i] = (v, f, col)
            racc.g[m][prima.get(m, 0):] = pezzi
    else:
        mis = crea(R, s, racc, float(posizione[0]), float(posizione[1]), scala_dettaglio=scala_dettaglio, ground=terreno, rot_z=rot_z)
    if stato == "innevato":
        sub = vg.Raccolta(); sub.g = {m: v for m, v in nuovi().items() if m.startswith("corteccia")}
        vg.neve_sopra(sub, rng=np.random.default_rng(seme)); racc.g.setdefault("neve", []).extend(sub.g.get("neve", [])); mis["neve"] = "sui rami"
    return racc, s, mis

if __name__ == "__main__":
    SEME, OUT = int(sys.argv[-2]), sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
    R = Regole(PEZZO, SEME)
    sv = json.load(open(os.path.join(RICERCA, "schede-variabili", "albero.json"), encoding="utf-8"))
    forzate = json.loads(os.environ.get("SCHEDE", "{}") or "{}"); scale = json.loads(os.environ.get("CONTESTO", "{}") or "{}")
    forzate = {k: v for k, v in forzate.items() if k in R.dati["variabili"]["gruppi"]}
    s = scegli(R, sv, forzate, scale)
    racc = vg.Raccolta()
    if s["portamento"] == "caduto_o_ceppo":
        import albero_a_terra as at
        mis = at.crea(R, s, racc)
    else:
        mis = crea(R, s, racc)
    vg.esporta(racc, os.path.join(OUT, "albero.blend"))
    tutto = racc.vertici(); lo = np.minimum(tutto.min(0), [tutto[:, 0].min(), tutto[:, 1].min(), 0]); ing = tutto.max(0) - lo
    R.registro["scelte"].update({k: v for k, v in s.items() if not k.startswith("_")})
    R.registro["variabili"] = registro_variabili(s, R.dati); R.registro["misure"].update(mis)
    q = lambda v: ", ".join(v).replace("_", " ") if isinstance(v, list) else str(v).replace("_", " ")
    righe = [f"{ing[2]:.1f} m alto · chioma {ing[0]:.1f} × {ing[1]:.1f} m",
             f"{q(s['specie'])} · {q(s['portamento'])} · {q(s['età'])} · {q(s['stagione'].split('_')[0])}",
             " · ".join(x for x in (q(s["dettagli"]) if s["dettagli"] else "", ("addosso: " + q(s["addosso"])) if s["addosso"] else "", "al piede: " + q(s["al_piede"])) if x)]
    json.dump({"seme": SEME, "regole": R.registro, "righe_pezzo": righe, "ingombro_m": [round(float(x), 3) for x in ing],
               "triangoli": racc.triangoli(), "triangoli_per": racc.triangoli_per()}, open(os.path.join(OUT, "albero.json"), "w"), indent=1, ensure_ascii=False)
    print("ALBERO OK", [round(float(x), 2) for x in ing], s["specie"], s["portamento"], s["età"], s["stagione"], s["dettagli"], s["addosso"], s["al_piede"], racc.triangoli(), "triangoli")
