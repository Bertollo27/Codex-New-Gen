# Rovi e sterpaglie (25/12), pezzo della libreria di regole. Thread «Creare alberi e cespugli del villaggio» (gruppo G6).
# Variabili dalla scheda ricerca-reale/schede-variabili/sterpaglia.json (tipo, stagione, estensione, segni, posto);
# numeri in regole/sterpaglia.json. Pezzo composto: le piante sono cespugli di cespuglio.py (rovo, rosa canina, prugnolo,
# ortica, sambuco, felce) messi fitti come in una macchia vera, l'erba sotto è di prato.py; qui si fanno le canne arcuate
# del rovo che radicano in punta, gli steli secchi dei cardi coi capolini, la vitalba coi ciuffi dei semi, i sassi e i conci caduti.
# Casi reali: roveto di margine (canne arcuate che radicano, d'inverno rosso-viola con foglie secche), incolto nitrofilo
# vicino alle case (ortiche, sambuco, bardana), cardi secchi in piedi d'inverno, vitalba sopra le siepi, rudere invaso dai rovi.
# Uso: python3 sterpaglia.py SEME CARTELLA   (SCHEDE='{"tipo":"roveto_fitto"}')   ·   per le scene: costruisci(posizione, seme, scelte, racc)
import os, sys, json
import numpy as np
QUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, QUI)
from regole import Regole, RICERCA
import vegetali as vg

PEZZO = "sterpaglia"

def _norm(v): return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)

def _rz(a): c, s = np.cos(a), np.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])

def scegli(R, sv, forzate, scale):
    s = {}
    def una(nome, sez, vid, escludi=(), ammessi=None):
        if nome in forzate: return forzate[nome]
        return vg.estrai(R.caso("var:" + nome), vg.pesi_variabile(vg.variabile(sv, sez, vid), scale), ammessi=ammessi, escludi=tuple(escludi))
    s["tipo"] = una("tipo", "forma_base", "tipo")
    s["stagione"] = una("stagione", "forma_base", "stagione", escludi=(("primavera",) if s["tipo"] == "sterpaglia_secca" else ()))
    s["estensione"] = una("estensione", "struttura", "estensione")
    s["posto"] = una("posto", "attorno", "posto")
    if "segni" in forzate:
        v = forzate["segni"]; s["segni"] = [x for x in (v if isinstance(v, list) else [v]) if x != "niente"]
    else:
        r = R.caso("var:segni"); s["segni"] = []
        for x in vg.variabile(sv, "sopra_addosso", "segni")["valori"]:
            if x["id"] != "niente" and r.random() < x["frequenza"] * 1.8: s["segni"].append(x["id"])
    if s["tipo"] == "felceto": s["segni"] = [x for x in s["segni"] if x != "vitalba"]
    if (s["tipo"] == "rovi_sulle_macerie" or s["posto"] == "rudere") and "sassi_e_macerie" not in s["segni"]: s["segni"].append("sassi_e_macerie")
    if s["tipo"] == "sterpaglia_secca":
        for x in ("canne_secche", "cardi_secchi"):
            if x not in s["segni"]: s["segni"].append(x)
    return s

# ------------------------------------------------------------------------------------------------ parti fatte qui
def _canne(racc, D, rng, centri, Lx, Ly, stagione, secche):
    """Canne del rovo: archi che escono dalla macchia, scendono e radicano in punta; spine come puntini, foglie secche rimaste d'inverno."""
    CN = D["canne"]; n = int(rng.integers(*CN["n"])); col = np.array(CN["colori"]["secche" if secche else "vive"])
    TV, TF, TC, k = [], [], [], 0; punte = []
    for i in range(n):
        c = centri[int(rng.integers(len(centri)))]; a = rng.uniform(0, 2 * np.pi); d = np.array([np.cos(a), np.sin(a), 0])
        L = rng.uniform(*CN["lungo_m"]); hmax = L * rng.uniform(0.3, 0.5); t = np.linspace(0, 1, 12)
        P = c + np.outer(t, d) * L; P[:, 2] = hmax * np.sin(np.pi * t ** 0.85) - 0.02 * t
        P[:, :2] += np.cumsum(rng.normal(0, 0.03, (12, 2)), 0) * t[:, None]
        r = rng.uniform(*CN["r_m"]); tb = vg.tubo(P, r * (1 - 0.6 * t), 5, 0.06, chiudi=True); V, F = vg.tubo_maglia(tb)
        TV.append(V); TF.append(F + k); TC.append(np.tile(col * rng.uniform(0.75, 1.2), (len(V), 1)) * (0.85 + 0.3 * rng.random((len(V), 1)))); k += len(V)
        punte.append(P[-1])
        # spine: piccoli coni rivolti all'indietro ogni 3-5 cm
        for u in np.arange(0.05, 0.95, rng.uniform(0.03, 0.05)):
            j = int(u * (len(tb["C"]) - 1)); p = tb["C"][j]; T = tb["T"][j]; ang = rng.uniform(0, 2 * np.pi)
            nn = np.cos(ang) * tb["N"][j] + np.sin(ang) * tb["B"][j]; b = p + nn * r * 0.9; e = b + nn * 0.006 - T * 0.003
            q = np.cross(nn, T) * 0.0015; V2 = np.array([b - q, b + q, b - T * 0.003, e]); F2 = np.array([(0, 1, 3), (1, 2, 3), (2, 0, 3)])
            TV.append(V2); TF.append(F2 + k); TC.append(np.tile(col * 1.15, (4, 1))); k += 4
    racc.aggiungi("rametti", np.vstack(TV), np.vstack(TF), np.vstack(TC))
    return np.array(punte)

def _cardi(racc, D, rng, Lx, Ly, stagione):
    """Steli secchi di cardo e bardana: fusto ramificato in alto, capolini a palla spinosa, foglie accartocciate grigio-brune."""
    CD = D["cardi"]; n = int(rng.integers(*CD["n"])); col = np.array(CD["colore"]); vivo = stagione in ("primavera", "estate")
    TV, TF, TC, k = [], [], [], 0; capi = []
    for i in range(n):
        p = np.array([rng.uniform(-Lx / 2, Lx / 2), rng.uniform(-Ly / 2, Ly / 2), 0]); H = rng.uniform(*CD["alto_m"]); t = np.linspace(0, 1, 6)
        P = p + np.c_[np.cumsum(rng.normal(0, 0.015, (6, 2)), 0), t * H]
        tb = vg.tubo(P, 0.009 * (1 - 0.6 * t), 5, 0.1, chiudi=True); V, F = vg.tubo_maglia(tb)
        c0 = col * rng.uniform(0.8, 1.15) if not vivo else np.array([0.32, 0.42, 0.2]) * rng.uniform(0.85, 1.1)
        TV.append(V); TF.append(F + k); TC.append(np.tile(c0, (len(V), 1))); k += len(V); capi.append(P[-1])
        for j in range(int(rng.integers(2, 6))):                     # rami del capolino
            q = P[-1] - [0, 0, H * rng.uniform(0.05, 0.3)]; a = rng.uniform(0, 2 * np.pi); e = q + np.array([np.cos(a) * 0.12, np.sin(a) * 0.12, rng.uniform(0.06, 0.2)])
            tb = vg.tubo(np.array([q, (q + e) / 2 + [0, 0, 0.02], e]), [0.005, 0.004, 0.003], 4, 0.1, chiudi=True); V, F = vg.tubo_maglia(tb)
            TV.append(V); TF.append(F + k); TC.append(np.tile(c0, (len(V), 1))); k += len(V); capi.append(e)
    racc.aggiungi("rametti", np.vstack(TV), np.vstack(TF), np.vstack(TC))
    capi = np.array(capi); import trimesh
    ic = trimesh.creation.icosphere(subdivisions=1); v0 = np.array(ic.vertices); f0 = np.array(ic.faces); rr = rng.uniform(*CD["capolino_m"], len(capi))
    v_ = v0 * (1 + 0.35 * (rng.random((len(capi), len(v0))) > 0.6))[..., None]            # brattee spinose
    V = (capi[:, None, :] + v_ * rr[:, None, None]).reshape(-1, 3); F = (np.arange(len(capi))[:, None, None] * len(v0) + f0[None]).reshape(-1, 3)
    cc = (col * 0.75 if not vivo else np.array([0.55, 0.3, 0.55])) * rng.uniform(0.8, 1.1, (len(capi), 1))
    racc.aggiungi("frutti", V, F, np.repeat(cc, len(v0), 0))
    # foglie accartocciate lungo i fusti bassi
    m = len(capi) * 3; base = np.repeat(capi, 3, 0) * [1, 1, 0] + np.c_[np.zeros((m, 2)), rng.uniform(0.05, 0.5, m)]
    V, F, C = vg.foglie(base, rng.normal(0, 1, (m, 3)), _norm(np.c_[rng.normal(0, 1, (m, 2)), np.full(m, -0.6)]), rng.uniform(0.12, 0.25, m),
                        np.array([[0, 0], [0.35, 0.15], [0.2, 0.3], [0.45, 0.45], [0.25, 0.6], [0.4, 0.75], [0, 1], [-0.4, 0.75], [-0.25, 0.6], [-0.45, 0.45], [-0.2, 0.3], [-0.35, 0.15]]),
                        0.5, np.tile(col * 0.9 if not vivo else np.array([0.3, 0.4, 0.2]), (m, 1)), rng)
    racc.aggiungi("foglie_secche" if not vivo else "foglie", V, F, C)
    return len(capi)

def _vitalba(racc, D, rng, racc_piante, stagione):
    """Vitalba sopra le macchie: fusticini che ricadono sulle chiome e, d'autunno e d'inverno, i ciuffi piumosi bianco-grigi dei semi."""
    VB = D["vitalba"]; pts = []
    for m in racc_piante.g:
        if m.startswith("fogliame") or m in ("foglie", "rametti"):
            for v, f, c in racc_piante.g[m]: pts.append(v)
    if not pts: return 0
    P = np.vstack(pts); P = P[P[:, 2] > np.quantile(P[:, 2], 0.7)]
    n = int(rng.integers(*VB["ciuffi"])); idx = rng.choice(len(P), min(n, len(P)), replace=False); top = P[idx]
    TV, TF, k = [], [], 0
    for i in range(0, len(top) - 1, 2):                              # fusticini che legano i ciuffi, a festone
        a, b = top[i], top[i + 1]
        if np.linalg.norm(a - b) > 1.5: continue
        t = np.linspace(0, 1, 7); Q = a + np.outer(t, b - a); Q[:, 2] -= 0.15 * np.sin(np.pi * t)
        tb = vg.tubo(Q, np.full(7, 0.004), 4, 0.1, chiudi=False); V, F = vg.tubo_maglia(tb); TV.append(V); TF.append(F + k); k += len(V)
    if TV: racc.aggiungi("rametti", np.vstack(TV), np.vstack(TF), np.tile(VB["colore_fusto"], (k, 1)))
    if stagione in ("autunno", "inverno"):
        import trimesh
        ic = trimesh.creation.icosphere(subdivisions=1); v0 = np.array(ic.vertices); f0 = np.array(ic.faces)
        cen = np.repeat(top, 4, 0) + rng.normal(0, 0.05, (len(top) * 4, 3)); rr = rng.uniform(0.02, 0.045, len(cen))
        V = (cen[:, None, :] + v0[None] * rr[:, None, None] * [1, 1, 0.8]).reshape(-1, 3); F = (np.arange(len(cen))[:, None, None] * len(v0) + f0[None]).reshape(-1, 3)
        racc.aggiungi("fiori", V, F, np.repeat(np.array(VB["colore_semi"]) * rng.uniform(0.85, 1.05, (len(cen), 1)), len(v0), 0))
    return len(top)

def _sassi(racc, D, rng, Lx, Ly, mucchio=True):
    """Sassi e conci caduti: mucchio di spietramento o crollo di un muro; pietre tonde scabre e qualche concio squadrato, mezzo interrati."""
    SA = D["sassi"]; n = int(rng.integers(*SA["n"])); import trimesh
    ic = trimesh.creation.icosphere(subdivisions=2); v0 = np.array(ic.vertices); f0 = np.array(ic.faces); VV, FF, CC, k = [], [], [], 0
    cx, cy = rng.uniform(-Lx * 0.2, Lx * 0.2), rng.uniform(-Ly * 0.15, Ly * 0.15)
    for i in range(n):
        r = rng.uniform(*SA["r_m"]); conc = rng.random() < SA["conci"]
        if mucchio: d = rng.exponential(0.5) * min(Lx, Ly) * 0.35; a = rng.uniform(0, 2 * np.pi); c = np.array([cx + np.cos(a) * d, cy + np.sin(a) * d, 0])
        else: c = np.array([rng.uniform(-Lx / 2, Lx / 2), rng.uniform(-Ly / 2, Ly / 2), 0])
        if conc:                                                     # concio: cubo smussato (superellisse) con facce piane
            v = np.sign(v0) * np.abs(v0) ** 0.35; v *= [rng.uniform(1.2, 1.8), 1.0, rng.uniform(0.6, 0.9)]
        else:
            v = v0 * [rng.uniform(0.9, 1.4), 1.0, rng.uniform(0.5, 0.8)]
        v = v * (1 + 0.12 * vg.rumore_punti(rng, v0 * 2.5, 1.0))[:, None] + rng.normal(0, 0.01, v.shape)
        v = v @ _rz(rng.uniform(0, 6.28)).T * r
        hmuc = (0.5 - min(1.0, np.linalg.norm(c[:2] - [cx, cy]) / (min(Lx, Ly) * 0.5))) * 0.6 if mucchio else 0
        v[:, 2] += c[2] + max(0, hmuc) - r * rng.uniform(0.15, 0.45)
        v[:, :2] += c[:2]
        col = np.array(SA["colori"][int(rng.integers(len(SA["colori"])))]) * rng.uniform(0.85, 1.1)
        cv = col * (0.85 + 0.25 * vg.rumore_punti(rng, v * 8, 1.0)[:, None]); cv[v[:, 2] < 0.05] *= 0.7
        top = _norm(v - v.mean(0))[:, 2] > 0.6; cv[top] = cv[top] * 0.6 + np.array([0.25, 0.32, 0.12]) * 0.4 * (rng.random() < 0.5) + cv[top] * 0.4 * (1 - (rng.random() < 0.5))
        VV.append(v); FF.append(f0 + k); CC.append(cv); k += len(v)
    racc.aggiungi("sassi", np.vstack(VV), np.vstack(FF), np.clip(np.vstack(CC), 0, 1))
    return n

# ------------------------------------------------------------------------------------------------ pezzo
def crea(R, s, racc, ox=0.0, oy=0.0, ground=True, rot_z=0.0):
    import cespuglio, prato
    prato.PASSO_SCALA = 1.5; prato.CARTE_SCALA = 0.7; prato.FIORI_SCALA = 0.4; cespuglio.DETTAGLIO = 0.5
    D = R.dati; rg = R.caso("misure"); rng = R.caso("forma"); mis = {}
    (ax, bx), (ay, by) = D["estensione_m"][s["estensione"]]; Lx, Ly = rg.uniform(ax, bx), rg.uniform(ay, by); mis["lato_m"] = [round(Lx, 1), round(Ly, 1)]
    stg = s["stagione"]; sotto = vg.Raccolta(); piante = vg.Raccolta()
    # piante della macchia: punti a distanza minima per specie (campionamento a dardo), più fitte al centro della macchia
    pesi = D["piante"][s["tipo"]]; sp = list(pesi); pp = np.array([pesi[k] for k in sp]); pp /= pp.sum(); messi = []
    for tent in range(400):
        x = rng.uniform(-Lx / 2 + 0.3, Lx / 2 - 0.3); y = rng.uniform(-Ly / 2 + 0.3, Ly / 2 - 0.3)
        if rng.random() > np.exp(-((x / (Lx * 0.55)) ** 2 + (y / (Ly * 0.55)) ** 2) * 0.8): continue
        k = sp[int(rng.choice(len(sp), p=pp))]; dmin = D["passo_piante_m"][k]
        if all(np.hypot(x - q[1], y - q[2]) > 0.5 * (dmin + D["passo_piante_m"][q[0]]) for q in messi): messi.append((k, x, y))
        if len(messi) > 40: break
    secco = s["tipo"] == "sterpaglia_secca"
    stg_c = "inverno" if (secco and stg != "estate") else stg
    dove = {"bordo_campo": "lungo_siepe_o_recinto", "piede_dei_muri": "ai_piedi_di_un_muro", "lungo_il_fosso": "lungo_il_fosso", "rudere": "fra_le_rovine"}[s["posto"]]
    conta = {}
    for (k, x, y) in messi:
        sc = {"dove": dove, "addosso": []}
        if k == "rovo": sc["forma"] = "macchia_arruffata" if rng.random() < 0.6 else "a_fontana_con_rami_arcuati"
        if secco: sc["forma"] = "rado_e_spoglio"
        cespuglio.costruisci(k, (x, y), int(rg.integers(1e6)), sc, stg_c, piante, rot_z=float(rng.uniform(0, 6.28)), terreno=False)
        conta[k] = conta.get(k, 0) + 1
    mis["piante"] = conta
    for m, v in piante.g.items(): sotto.g.setdefault(m, []).extend(v)
    for m, v in piante.uv.items(): sotto.uv.setdefault(m, []).extend(v)
    sotto.tele.update(piante.tele)
    centri = np.array([[x, y, 0] for k, x, y in messi if k == "rovo"] or [[0, 0, 0]])
    if "canne_secche" in s["segni"] or s["tipo"] in ("roveto_fitto", "rovi_sulle_macerie"):
        mis["canne"] = len(_canne(sotto, D, rng, centri, Lx, Ly, stg, secco or "canne_secche" in s["segni"]))
    if "cardi_secchi" in s["segni"]: mis["cardi"] = _cardi(sotto, D, rng, Lx, Ly, "inverno" if secco else stg)
    if "vitalba" in s["segni"]: mis["vitalba"] = _vitalba(sotto, D, rng, piante, stg)
    if "sassi_e_macerie" in s["segni"]: mis["sassi"] = _sassi(sotto, D, rng, Lx, Ly, mucchio=s["tipo"] == "rovi_sulle_macerie" or s["posto"] == "rudere")
    Mz = _rz(rot_z)
    for m, pezzi in sotto.g.items():
        for (V, F, C) in pezzi: racc.aggiungi(m, V @ Mz.T + [ox, oy, 0], F, C)
    for m, v in sotto.uv.items(): racc.uv.setdefault(m, []).extend(v)
    racc.tele.update(sotto.tele)
    tp, pi = D["prato"][s["posto"]]
    sc_p = {"tipo": tp, "piante": pi, "posto": "piede_dei_muri" if s["posto"] in ("piede_dei_muri", "rudere") else "prato_aperto",
            "fiori": "nessuno", "segni": (["pozzanghera"] if s["posto"] == "lungo_il_fosso" else []) + (["foglie_cadute"] if stg == "autunno" else []),
            "colore": "giallo_secco" if secco else ("verde_scuro_umido" if s["posto"] == "lungo_il_fosso" else "verde_pieno")}
    prato.costruisci((ox, oy), (Lx + 1.0, Ly + 1.0), int(rg.integers(1e6)), sc_p, stg, racc, terreno=ground, rot_z=rot_z)
    return mis

def registro_variabili(s, D):
    G = D["variabili"]["gruppi"]; NC = D["variabili"]["non_costruibili"]
    return {k: {"variabile": G[k], "valore": s[k] if s[k] != [] else "niente", "stato": "costruito", "valori_non_costruibili": NC.get(k, [])} for k in G}

def costruisci(posizione=(0.0, 0.0), seme=1, scelte=None, racc=None, terreno=True, rot_z=0.0, contesto=None):
    """Per le scene: una macchia di rovi o sterpaglia nella raccolta racc. Ritorna (racc, scelte, misure)."""
    R = Regole(PEZZO, seme); sv = json.load(open(os.path.join(RICERCA, "schede-variabili", "sterpaglia.json"), encoding="utf-8"))
    s = scegli(R, sv, {k: v for k, v in (scelte or {}).items() if k in R.dati["variabili"]["gruppi"]}, contesto or {})
    racc = racc if racc is not None else vg.Raccolta()
    mis = crea(R, s, racc, float(posizione[0]), float(posizione[1]), ground=terreno, rot_z=rot_z)
    return racc, s, mis

if __name__ == "__main__":
    SEME, OUT = int(sys.argv[-2]), sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
    R = Regole(PEZZO, SEME)
    sv = json.load(open(os.path.join(RICERCA, "schede-variabili", "sterpaglia.json"), encoding="utf-8"))
    forzate = json.loads(os.environ.get("SCHEDE", "{}") or "{}"); scale = json.loads(os.environ.get("CONTESTO", "{}") or "{}")
    forzate = {k: v for k, v in forzate.items() if k in R.dati["variabili"]["gruppi"]}
    s = scegli(R, sv, forzate, scale)
    racc = vg.Raccolta()
    mis = crea(R, s, racc)
    vg.esporta(racc, os.path.join(OUT, "sterpaglia.blend"))
    tutto = racc.vertici(); lo = tutto.min(0); ing = tutto.max(0) - lo
    R.registro["scelte"].update({k: v for k, v in s.items() if not k.startswith("_")})
    R.registro["variabili"] = registro_variabili(s, R.dati); R.registro["misure"].update(mis)
    q = lambda v: (", ".join(v) if v else "niente").replace("_", " ") if isinstance(v, list) else str(v).replace("_", " ")
    righe = [f"{mis['lato_m'][0]:.0f} × {mis['lato_m'][1]:.0f} m · {q(s['stagione'])}", f"{q(s['tipo'])} · {q(s['estensione'])} · {q(s['posto'])}", f"segni: {q(s['segni'])}"]
    json.dump({"seme": SEME, "regole": R.registro, "righe_pezzo": righe, "ingombro_m": [round(float(x), 3) for x in ing],
               "triangoli": racc.triangoli(), "triangoli_per": racc.triangoli_per()}, open(os.path.join(OUT, "sterpaglia.json"), "w"), indent=1, ensure_ascii=False)
    print("STERPAGLIA OK", [round(float(x), 2) for x in ing], s["tipo"], s["stagione"], s["estensione"], s["segni"], s["posto"], racc.triangoli(), "triangoli")
