# Uccelli da cortile a regole (25/12): galline (gallo, cappone, pollastra, pulcino) e oche, stesso metodo dei quadrupedi.
# Seme -> scelte dalla scheda delle variabili (ricerca-reale/schede-variabili/<specie>.json) -> misure dal reale
# (regole/animale.json, specie con "corpo": "uccello", fonte per ogni numero) -> scheletro (corpo a uovo inclinato,
# collo a S, zampe con tibiotarso e tarso) -> gruppi di masse colorati (petto, dorso, cosce, collo, testa...) -> pelle unica
# -> griglia a quad lungo i confini dei gruppi (stessa funzione dei quadrupedi) -> penne come parti a sé (remiganti e
# copritrici dell'ala chiusa, timoniere, falcate e mantellina del gallo), cresta, bargigli, becco, dita e palmature.
# Uso: come animale.py (python3 gallina.py SEME CARTELLA, SCHEDE='{...}'), oppure animale.costruisci("gallina", ...).
import os, sys, json, time
import numpy as np
QUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, QUI)
from animale_corpo import Prim
import animale as AN
import animale_parti as AP

GRUPPI_U = {
    "petto": ("petto (pettorale grande)", (0.86, 0.42, 0.36)),
    "dorso": ("dorso e mantello", (0.20, 0.62, 0.62)),
    "groppone": ("groppone e sella", (0.45, 0.65, 0.88)),
    "ventre": ("ventre e sottocoda", (0.93, 0.70, 0.35)),
    "fianco": ("fianco sotto l'ala", (0.70, 0.55, 0.85)),
    "coscia": ("coscia (muscoli della coscia sotto le penne)", (0.92, 0.80, 0.30)),
    "gamba": ("gamba (tibiotarso, la «coscia» da cucina)", (0.65, 0.78, 0.30)),
    "collo": ("collo", (0.40, 0.78, 0.78)),
    "testa": ("testa", (0.85, 0.85, 0.85)),
    "faccia": ("faccia nuda e orecchione", (0.95, 0.60, 0.60)),
    "becco": ("becco", (0.95, 0.78, 0.40)),
    "zampa": ("tarso (zampa con le squame)", (0.75, 0.75, 0.55)),
    "dita": ("dita e unghie", (0.55, 0.55, 0.45)),
    "ala": ("ala chiusa (base, sotto le penne)", (0.30, 0.45, 0.80)),
}


def bez(p0, p1, p2, p3, n):
    t = np.linspace(0, 1, n)[:, None]
    return (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t * t * p2 + t ** 3 * p3


def rot_y(v, ang):
    c, s = np.cos(ang), np.sin(ang)
    return np.array([c * v[0] - s * v[2], v[1], s * v[0] + c * v[2]])


# ---------------------------------------------------------------- misure e scheletro
def misure(R, specie, sc, rng):
    sp = R["specie"][specie]; tipo = sp["tipi"].get(sc.get("tipo"), {})
    ruolo = sp.get("ruoli", {}).get(sc.get("sesso_ruolo"), {})
    Hc = ruolo.get("H") or tipo.get("H", sp["H"])
    H = float(np.clip(rng.normal(Hc["moda"], (Hc["campo"][1] - Hc["campo"][0]) / 4), *Hc["campo"]))
    if not ruolo.get("H"):
        H *= sp.get("dimorfismo", {}).get(sc.get("sesso", "femmina"), 1.0) * tipo.get("scala", 1.0)
    f = dict(sp["proporzioni"]); f.update(tipo.get("proporzioni", {})); f.update(ruolo.get("proporzioni", {}))
    disp = sp.get("dispersione", 0.04)
    ang = ("corpo_ang", "collo_ang", "coda_ang", "testa_ang")
    for k in list(f):
        if isinstance(f[k], (int, float)) and k not in ang: f[k] *= 1 + rng.normal(0, disp * 0.5)
    lin = ["corpo_l", "corpo_h", "corpo_w", "collo", "collo_r", "testa", "testa_r", "becco_l", "becco_h", "becco_w", "coscia_r", "gamba", "gamba_r",
           "tarso", "tarso_r", "dito", "ala_l", "coda_l", "occhio_r", "cresta_h", "bargigli_l", "falcate_l"]
    P = {k: (v * H if k in lin else v) for k, v in f.items()}
    cond = {"magro": -1, "normale": 0, "grasso": 1}.get(sc.get("condizione", "normale"), 0)
    P["corpo_w"] *= 1 + 0.06 * cond; P["corpo_h"] *= 1 + 0.04 * cond
    P["H"] = H
    return P, cond, ruolo


def scheletro(P, posa, sc, rng):
    """Corpo a uovo inclinato (asse ax), collo a S (curva di Bézier), testa, zampe. Ritorna un dict di punti."""
    H = P["H"]; S = {}
    L, h, w = P["corpo_l"], P["corpo_h"], P["corpo_w"]
    ang = np.radians(P["corpo_ang"] + posa.get("corpo_d", 0.0))
    ax = rot_y(np.array([1.0, 0, 0]), -ang)     # avanti e un po' in su
    up = rot_y(np.array([0, 0, 1.0]), -ang)
    seduta = posa.get("accovacciata", False)
    zc = (h * 0.5 * 0.92) if seduta else (H - h * 0.5)          # il dorso a H in piedi; seduta il ventre a terra
    C = np.array([0.0, 0, zc]); S.update(C=C, ax=ax, up=up)
    # collo: dalla base (davanti in alto del corpo) alla testa
    B0 = C + ax * L * 0.36 + up * h * 0.20
    Ln = P["collo"] * posa.get("collo_k", 1.0)
    ca = np.radians(posa.get("collo_ang", P["collo_ang"]))
    dirc = np.array([np.cos(ca), 0, np.sin(ca)])
    Hb = B0 + dirc * Ln
    if posa.get("becca"):          # becca o pascola: la testa scende a terra davanti alle zampe
        Hb = np.array([C[0] + L * 0.55 + P["testa"] * 0.3, 0.0, P["testa_r"] * 1.4 + 0.004])
        if np.linalg.norm(Hb - B0) > Ln * 1.15: Hb = B0 + (Hb - B0) / np.linalg.norm(Hb - B0) * Ln * 1.15
    gir = np.radians(posa.get("girata", 0.0))
    if gir:
        rel = Hb - B0; c, s = np.cos(gir), np.sin(gir); Hb = B0 + np.array([c * rel[0] - s * rel[1], s * rel[0] + c * rel[1], rel[2]])
    s_ = P.get("collo_s", 0.35)                    # quanto è a S (gallina forte, oca poca)
    u0 = ax * 0.6 + np.array([0, 0, 0.8]); u0 /= np.linalg.norm(u0)
    ta = np.radians(posa.get("testa_ang", P.get("testa_ang", -10)))
    fh = np.array([np.cos(ta), 0, np.sin(ta)])
    if posa.get("becca"): fh = np.array([0.35, 0, -0.94])
    if gir: c, s = np.cos(gir), np.sin(gir); fh = np.array([c * fh[0] - s * fh[1], s * fh[0] + c * fh[1], fh[2]])
    uh = -fh * 0.3 + np.array([0, 0, -1.0]) * 0.7; uh /= np.linalg.norm(uh)
    curva = bez(B0, B0 + u0 * Ln * 0.42 + ax * Ln * s_ * 0.35, Hb + uh * Ln * (0.30 + s_ * 0.3), Hb, 10)
    S.update(B0=B0, Hb=Hb, collo=curva, fh=fh)
    S["testa_c"] = Hb + fh * P["testa"] * 0.35 + np.array([0, 0, 1.0]) * P["testa_r"] * 0.15
    lat = np.cross(np.array([0, 0, 1.0]), fh); lat /= np.linalg.norm(lat) + 1e-9
    su = np.cross(fh, lat); S.update(t_lat=lat, t_su=su)
    # base del becco: mai più indietro del fronte della testa meno un terzo del becco (nel pulcino, testa tonda e grossa, il becco restava dentro)
    S["becco0"] = S["testa_c"] + fh * max(P["testa"] * 0.45, P["testa"] * 0.18 + P["testa_r"] * 0.82 - P["becco_l"] * 0.30) - su * P["testa_r"] * 0.05
    # zampe: anca dentro il corpo, ginocchio nascosto nelle penne, tallone (articolazione intertarsale) sotto il corpo
    passo = posa.get("passo")
    for lato, sy in (("s", 1), ("d", -1)):
        anca = C - ax * L * 0.05 + np.array([0, sy * w * 0.28, 0]) - up * h * 0.10
        piede = np.array([C[0] - L * 0.04, sy * w * 0.20, 0.0])
        if seduta:
            tall = np.array([C[0] - L * 0.02, sy * w * 0.30, P["tarso_r"] * 1.2])
            piede = tall + np.array([P["tarso"] * 0.85, 0, -P["tarso_r"] * 0.2]); piede[2] = P["tarso_r"]
            gin = anca + np.array([P["gamba"] * 0.3, 0, -P["gamba"] * 0.3])
        else:
            alza = passo == lato
            tall = piede + np.array([-P["tarso"] * 0.18, 0, P["tarso"] * 0.98])
            if alza:
                piede = piede + np.array([P["tarso"] * 0.35, 0, P["tarso"] * 0.45]); tall = tall + np.array([P["tarso"] * 0.15, 0, P["tarso"] * 0.18])
            gin = AN_ik(anca, tall, P["gamba"] * 0.75, P["gamba"])
        S[f"anca_{lato}"], S[f"ginocchio_{lato}"], S[f"tallone_{lato}"], S[f"piede_{lato}"] = anca, gin, tall, piede
    S["coda0"] = C - ax * L * 0.46 + up * h * 0.18
    S["spalla_s"] = C + ax * L * 0.26 + up * h * 0.22 + np.array([0, w * 0.40, 0])
    S["spalla_d"] = S["spalla_s"] * np.array([1, -1, 1])
    return S


def AN_ik(a, c, l1, l2, avanti=(1, 0, 0)):
    """Due ossa da a a c: il ginocchio piega in avanti (negli uccelli il ginocchio sta avanti, il tallone indietro)."""
    d = c - a; D = np.linalg.norm(d); u = d / max(D, 1e-9)
    D = min(D, (l1 + l2) * 0.999)
    x = (l1 * l1 - l2 * l2 + D * D) / (2 * D); y = np.sqrt(max(l1 * l1 - x * x, 0))
    v = np.asarray(avanti, float); v = v - u * (v @ u); v /= np.linalg.norm(v) + 1e-9
    return a + u * x + v * y


# ---------------------------------------------------------------- masse (primitive colorate)
def primitive(S, P, sp, sc, cond, posa):
    H = P["H"]; C, ax, up = S["C"], S["ax"], S["up"]; L, h, w = P["corpo_l"], P["corpo_h"], P["corpo_w"]
    pr = []; add = lambda *a, **k: pr.append(Prim(*a, **k))
    gr = 1 + 0.12 * cond
    lat = np.array([0, 1.0, 0])
    # corpo a uovo: dorso lungo, petto pieno davanti in basso, ventre dietro in basso, groppone verso la coda
    add("dorso", C - ax * L * 0.22 + up * h * 0.06, C + ax * L * 0.18 + up * h * 0.08, h * 0.44, h * 0.42, sy=w / h, su=up, k=0.10 * H)
    add("petto", C + ax * L * 0.14 - up * h * 0.08, C + ax * L * 0.30 - up * h * 0.02, h * 0.40 * gr, h * 0.34 * gr, sy=w * 0.92 / h, su=up, k=0.10 * H)
    add("ventre", C - ax * L * 0.06 - up * h * 0.16, C - ax * L * 0.30 - up * h * 0.12, h * 0.34 * gr, h * 0.26 * gr, sy=w * 0.95 / h, su=up, k=0.10 * H)
    add("groppone", C - ax * L * 0.18 + up * h * 0.16, C - ax * L * 0.44 + up * h * 0.20, h * 0.30, h * 0.16, sy=w * 0.8 / h, su=up, k=0.08 * H)
    for lato, sy in (("s", 1), ("d", -1)):
        add("fianco", C + ax * L * 0.05 + lat * sy * w * 0.20, C - ax * L * 0.22 + lat * sy * w * 0.18 - up * h * 0.05, h * 0.30, h * 0.26, sy=0.7, su=up, k=0.08 * H)
        # base dell'ala chiusa: un cuscinetto sul fianco alto, sotto le copritrici
        add("ala", S[f"spalla_{lato}"] - lat * sy * w * 0.08, C - ax * L * 0.25 + lat * sy * w * 0.30 + up * h * 0.12, h * 0.16, h * 0.12, sy=0.5, su=lat * sy, k=0.06 * H)
        an, gi, ta, pi = S[f"anca_{lato}"], S[f"ginocchio_{lato}"], S[f"tallone_{lato}"], S[f"piede_{lato}"]
        add("coscia", an, gi + (gi - an) * 0.1, P["coscia_r"] * gr ** 0.5, P["coscia_r"] * 0.85, sy=0.85, k=0.07 * H)
        add("gamba", gi, ta + (gi - ta) * 0.08, P["gamba_r"], P["gamba_r"] * 0.55, sy=0.9, k=0.04 * H)
        add("zampa", ta + (ta - gi) / (np.linalg.norm(ta - gi) + 1e-9) * P["tarso_r"] * 0.2, ta, P["tarso_r"] * 1.35, sy=1.0, k=0.01 * H)     # tallone
        add("zampa", ta, pi + np.array([0, 0, P["tarso_r"] * 0.9]), P["tarso_r"], P["tarso_r"] * 0.92, sy=0.85, su=(1, 0, 0), k=0.01 * H)
        # dita: tre avanti aperte a ventaglio, una dietro (l'oca: tre palmate e un alluce piccolo alto)
        base = pi + np.array([0, 0, P["tarso_r"] * 0.7])
        palm = sp.get("palmato", False)
        for k_, a_ in enumerate((-28, 0, 28)):
            aa = np.radians(a_ * (1.15 if palm else 1.0)); d_ = np.array([np.cos(aa), sy * 0 + np.sin(aa) * sy, 0])
            ld = P["dito"] * (1.0 if a_ == 0 else 0.78)
            pts = [base + d_ * ld * t + np.array([0, 0, -P["tarso_r"] * 0.55 * t]) for t in (0.0, 0.5, 1.0)]
            add("dita", pts[0], pts[1], P["tarso_r"] * 0.55, P["tarso_r"] * 0.45, sy=1.2, k=0.006 * H)
            add("dita", pts[1], pts[2], P["tarso_r"] * 0.45, P["tarso_r"] * 0.26, sy=1.2, k=0.005 * H)
        dietro = base + np.array([-P["dito"] * (0.18 if palm else 0.38), 0, (0.012 * H if palm else -P["tarso_r"] * 0.45)])
        add("dita", base, dietro, P["tarso_r"] * 0.42, P["tarso_r"] * 0.25, k=0.005 * H)
    # collo: tubo lungo la curva, più grosso alla base
    cu = S["collo"]; n = len(cu)
    for i in range(n - 1):
        t = i / (n - 1)
        r = P["collo_r"] * (1.25 - 0.45 * t) * (1.0 + 0.10 * cond)
        add("collo", cu[i], cu[i + 1], r, P["collo_r"] * (1.25 - 0.45 * (i + 1) / (n - 1)), sy=0.92, k=0.04 * H)
    add("collo", S["B0"] - ax * h * 0.05, cu[2], P["collo_r"] * 1.55, P["collo_r"] * 1.2, sy=1.0, k=0.06 * H)      # attacco del collo sul petto
    # testa
    fh, tl, ts = S["fh"], S["t_lat"], S["t_su"]; tc = S["testa_c"]; Lh, rh = P["testa"], P["testa_r"]
    add("testa", tc - fh * Lh * 0.30, tc + fh * Lh * 0.18, rh, rh * 0.82, sy=0.82, su=ts, k=0.03 * H)
    if P.get("faccia_nuda", 0):
        for sy in (1, -1):
            add("faccia", tc + fh * Lh * 0.05 + tl * sy * rh * 0.55 - ts * rh * 0.15, tc + fh * Lh * 0.22 + tl * sy * rh * 0.45 - ts * rh * 0.10, rh * 0.32, rh * 0.25, sy=0.5, su=tl * sy, k=0.012 * H)
            if P.get("orecchione", 0):
                add("faccia", tc - fh * Lh * 0.12 + tl * sy * rh * 0.62 - ts * rh * 0.45, tc - fh * Lh * 0.10 + tl * sy * rh * 0.60 - ts * rh * 0.62, rh * 0.20 * P["orecchione"], sy=0.45, su=tl * sy, k=0.008 * H)
    # becco: gallina corto e adunco, oca largo e piatto con l'unghia in punta
    b0 = S["becco0"]; bl, bh, bw = P["becco_l"], P["becco_h"], P["becco_w"]
    if sp.get("becco") == "largo":
        add("becco", b0 - fh * bl * 0.1 + ts * bh * 0.1, b0 + fh * bl * 0.92 - ts * bh * 0.15, bh * 0.62, bh * 0.42, sy=bw / bh, su=ts, k=0.012 * H)
        add("becco", b0 + fh * bl * 0.88 - ts * bh * 0.10, b0 + fh * bl * 1.0 - ts * bh * 0.22, bh * 0.30, sy=1.6, su=ts, k=0.006 * H)     # unghia
        if P.get("tubercolo", 0):
            add("becco", b0 - fh * bl * 0.05 + ts * bh * 0.55, b0 + fh * bl * 0.15 + ts * bh * 0.45, bh * 0.55 * P["tubercolo"], sy=0.9, su=ts, k=0.01 * H)
    else:
        mid = b0 + fh * bl * 0.55 - ts * bh * 0.05; tip = b0 + fh * bl - ts * bh * 0.45
        add("becco", b0, mid, bh * 0.50, bh * 0.36, sy=bw / bh, su=ts, k=0.008 * H)
        add("becco", mid, tip, bh * 0.36, bh * 0.08, sy=bw / bh * 0.9, su=ts, k=0.005 * H)
    return pr


def sottrazioni(S, P, sp, posa):
    fh, tl, ts = S["fh"], S["t_lat"], S["t_su"]; tc = S["testa_c"]; Lh, rh = P["testa"], P["testa_r"]
    sub = []
    for sy in (1, -1):
        occ = tc + fh * Lh * 0.10 + tl * sy * rh * 0.72 + ts * rh * 0.18
        sub.append(Prim("testa", occ, occ + fh * 0.001, P["occhio_r"] * 1.05, segno=-1))
        nar = S["becco0"] + fh * P["becco_l"] * (0.25 if sp.get("becco") == "largo" else 0.18) + tl * sy * P["becco_w"] * 0.25 + ts * P["becco_h"] * 0.25
        sub.append(Prim("becco", nar, nar + fh * P["becco_l"] * 0.08, P["becco_h"] * 0.08, sy=0.6, su=ts, segno=-1))
    b0 = S["becco0"]
    aperto = posa.get("becco_aperto", 0.0)
    sub.append(Prim("becco", b0 + fh * P["becco_l"] * 0.05 - ts * P["becco_h"] * 0.10, b0 + fh * P["becco_l"] * 1.05 - ts * P["becco_h"] * (0.25 + aperto),
                    P["becco_h"] * (0.03 + aperto * 0.5), sy=3.0, su=ts, segno=-1))
    for p in sub: p.k_sub = min(0.006, 0.02 * P["H"])         # raccordo dei tagli in proporzione all'uccello
    return sub, None


# ---------------------------------------------------------------- piumaggio: colori
def colori_piume(sp, sc):
    pi = sp["piumaggi"][sc.get("piumaggio", next(iter(sp["piumaggi"])))]
    ses = "maschio" if sc.get("sesso") in ("maschio", "castrato") else "femmina"
    c = dict(pi.get("comune", {})); c.update(pi.get(ses, {}))
    if sc.get("eta") == "pulcino": c = dict(pi.get("pulcino", sp.get("pulcino_colore", {"corpo": [0.92, 0.82, 0.45]})))
    base = c.get("corpo", [0.5, 0.4, 0.3])
    for k in ("petto", "collo", "dorso", "ala", "remiganti", "coda", "ventre", "testa", "falcate", "mantellina", "sella"):
        c.setdefault(k, base)
    return c, pi


def colore_pelle(V, G, S, P, sp, sc, seme):
    """Colore per vertice della pelle (sotto le penne si vede il piumaggio di contorno)."""
    c, pi = colori_piume(sp, sc); n = len(V); H = P["H"]
    tab = {"petto": c["petto"], "dorso": c["dorso"], "groppone": c.get("sella", c["dorso"]), "ventre": c["ventre"], "fianco": c["corpo"], "coscia": c.get("coscia", c["corpo"]),
           "gamba": c.get("coscia", c["corpo"]), "collo": c["collo"], "testa": c["testa"], "ala": c["ala"]}
    zc = sp["zampe_colori"].get(sc.get("zampe", next(iter(sp["zampe_colori"]))), [0.85, 0.70, 0.25])
    bc = c.get("becco", sp.get("becco_colore", zc))
    Cc = np.array([tab.get(g, c["corpo"]) for g in G], float)
    m = np.isin(G, ["zampa", "dita"]); Cc[m] = zc
    Cc[G == "becco"] = bc
    Cc[G == "faccia"] = sp.get("faccia_colore", [0.75, 0.12, 0.10])
    if sc.get("eta") != "pulcino" and P.get("orecchione"):
        mo = (G == "faccia") & ((V - S["testa_c"]) @ S["fh"] < -0.05 * P["testa"]); Cc[mo] = c.get("orecchione", [0.80, 0.20, 0.15])
    # collo: la mantellina chiara/scura sfuma nel dorso; barrato e screziato anche sulla pelle
    rel = V - S["C"]; along = rel @ S["ax"]
    if pi.get("barre"):
        ph = np.sin(along / (0.035 * H) * np.pi * 2 + AN.rumore3(V, 9 / H, seme + 3, 2) * 1.5)
        mb = (np.clip(ph * 3, -1, 1) * 0.5 + 0.5)[:, None] * ~np.isin(G, ["zampa", "dita", "becco", "faccia"])[:, None]
        Cc = Cc * (1 - 0.55 * mb) + np.array(pi.get("barra_colore", [0.18, 0.18, 0.2])) * 0.55 * mb
    if pi.get("screziato"):
        rn = AN.rumore3(V, 40 / H, seme + 5, 1); ms = (rn > 0.45)[:, None] * ~np.isin(G, ["zampa", "dita", "becco", "faccia"])[:, None]
        Cc = np.where(ms, np.array(pi.get("punta", [0.9, 0.9, 0.88])), Cc)
    # piume di contorno: squame sovrapposte (orlo un po' più scuro, o chiaro dove il piumaggio è orlato), lungo il corpo e il collo
    piumato = ~np.isin(G, ["zampa", "dita", "becco", "faccia"])
    if sc.get("eta") != "pulcino":
        rr = V - S["C"]; u_ = (rr @ S["ax"]) / (0.030 * H); ang_ = np.arctan2(rr[:, 1], rr @ S["up"]) * (0.10 * H) / (0.026 * H)
        riga = np.floor(u_); v_ = ang_ + 0.5 * (riga % 2)
        fu, fv = u_ - riga, v_ - np.floor(v_)
        orlo_d = np.clip(1 - np.hypot((fu - 0.15) / 0.85, (fv - 0.5) / 0.55), 0, 1)
        scal = (np.clip((0.10 - orlo_d) / 0.10, 0, 1) * piumato)[:, None]
        col_o = np.array(pi.get("orlo")) if pi.get("orlo") else Cc * 0.72
        Cc = Cc * (1 - 0.45 * scal) + col_o * 0.45 * scal
        if pi.get("matita"):       # gallina selvatica: matitatura fine scura su ogni piuma
            m_ = (np.sin((fu * 3.2 + fv * 0.6) * np.pi * 2) > 0.55)[:, None] * piumato[:, None] * ~np.isin(G, ["collo", "testa", "petto"])[:, None]
            Cc = np.where(m_, Cc * 0.70, Cc)
        if pi.get("righe_collo") and sc.get("sesso") == "femmina":
            mc = ((G == "collo") & (np.abs(fv - 0.5) < 0.07) & (fu > 0.3))[:, None]; Cc = np.where(mc, np.array(pi["righe_collo"]), Cc)
    rn = AN.rumore3(V, 50 / H, seme + 7, 2); Cc = Cc * (1 + 0.05 * rn[:, None])
    if sc.get("sporco") == "fango_zampe":
        mf = np.clip((0.12 * H - V[:, 2]) / (0.05 * H), 0, 1) * 0.8; Cc = Cc * (1 - mf[:, None]) + np.array([0.24, 0.18, 0.12]) * mf[:, None]
    return np.clip(Cc, 0, 1)


# ---------------------------------------------------------------- penne
def penna(rachide, normali, larg, spess, curva_lati=0.25, smerlo=0.0, rng=None):
    """Penna come lama a tre file di vertici (bordo, rachide, bordo) con spessore: rachide = punti (N×3), normali = (N×3)
    verso l'esterno, larg = larghezza per punto (N). Ritorna V, F, coordinata lungo (0-1) e trasversale (-1..1)."""
    R_ = np.asarray(rachide, float); N = len(R_)
    T = np.gradient(R_, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-12
    Nn = np.asarray(normali, float); Nn = Nn - T * np.sum(Nn * T, 1)[:, None]; Nn /= np.linalg.norm(Nn, axis=1)[:, None] + 1e-12
    B = np.cross(T, Nn)
    cols = (-1.0, -0.5, 0.0, 0.5, 1.0)
    V, U, Wc = [], [], []
    for i in range(N):
        for c in cols:
            lw = larg[i] * (1 + (smerlo * np.sin(i * 2.1 + c * 3) if smerlo else 0))
            p = R_[i] + B[i] * c * lw * 0.5 - Nn[i] * curva_lati * lw * (c * c) * 0.5
            V.append(p); U.append(i / (N - 1)); Wc.append(c)
    nc = len(cols); V = np.array(V); top = len(V)
    Vb = V - np.repeat(Nn, nc, 0) * spess
    V = np.r_[V, Vb]; U = np.r_[U, U]; Wc = np.r_[Wc, Wc]
    F = []
    for i in range(N - 1):
        for j in range(nc - 1):
            a, b, c_, d = i * nc + j, i * nc + j + 1, (i + 1) * nc + j + 1, (i + 1) * nc + j
            F.append([a, b, c_, d]); F.append([a + top, d + top, c_ + top, b + top])
    for i in range(N - 1):
        for j in (0, nc - 1):
            a, b = i * nc + j, (i + 1) * nc + j
            F.append([a, b, b + top, a + top] if j == 0 else [b, a, a + top, b + top])
    for j in range(nc - 1):
        a, b = (N - 1) * nc + j, (N - 1) * nc + j + 1; F.append([b, a, a + top, b + top])
        a, b = j, j + 1; F.append([a, b, b + top, a + top])
    return V, F, np.array(U), np.array(Wc)


class Ellissoide:
    """Stende le penne aderenti alla pelle vera: il punto va prima sull'uovo del corpo, poi sul vertice di pelle più vicino,
    e si alza lungo la sua normale (lisciata sui vicini). Senza questo le penne affondano nel corpo o restano sospese."""
    def __init__(s, S, P, Vp=None, Fp=None):
        s.C, s.ax, s.up = S["C"], S["ax"], S["up"]; s.lat = np.array([0, 1.0, 0])
        s.a, s.b, s.c = P["corpo_l"] * 0.52, P["corpo_w"] * 0.52, P["corpo_h"] * 0.52
        s.T = None
        if Vp is not None:
            import trimesh
            from scipy.spatial import cKDTree
            s.Vp = np.asarray(Vp); s.Np = trimesh.Trimesh(s.Vp, np.asarray(Fp), process=False).vertex_normals.copy(); s.T = cKDTree(s.Vp)
            s.Np = s.Np / (np.linalg.norm(s.Np, axis=1)[:, None] + 1e-9)
    def proietta(s, p, off):
        r = p - s.C; q = np.array([r @ s.ax / s.a, r @ s.lat / s.b, r @ s.up / s.c]); n = np.linalg.norm(q) + 1e-9
        q = q / n; pp = s.C + s.ax * q[0] * s.a + s.lat * q[1] * s.b + s.up * q[2] * s.c
        nr = s.ax * q[0] / s.a + s.lat * q[1] / s.b + s.up * q[2] / s.c; nr /= np.linalg.norm(nr)
        if s.T is None: return pp + nr * off, nr
        return s.sulla_pelle(pp, off, nr)
    def sulla_pelle(s, p, off, verso=None):
        d, idx = s.T.query(p, k=8); w = 1 / (d + 1e-5); w /= w.sum()
        q = (s.Vp[idx] * w[:, None]).sum(0); nr = (s.Np[idx] * w[:, None]).sum(0); nr /= np.linalg.norm(nr) + 1e-9
        return q + nr * off, nr


def mescola(c0, c1, t): return np.asarray(c0) * (1 - t) + np.asarray(c1) * t


def piume(A, rng):
    """Penne a sé: ala chiusa (remiganti primarie e secondarie, due file di copritrici), coda (timoniere; gallo: falcate),
    mantellina e sella del gallo. Ogni penna ha colore per vertice: base, bordo (orlatura), punta, barre."""
    S, P, sp, sc = A["S"], A["P"], A["sp"], A["sc"]; H = P["H"]; out = []
    if sc.get("eta") == "pulcino": return out
    c, pi = colori_piume(sp, sc); E = Ellissoide(S, P, A["V"], A["F"])
    orlo = pi.get("orlo"); punta_c = pi.get("punta"); barre = pi.get("barre"); scr = pi.get("screziato")
    def colora(U, W, base, bordo=None, punta=None, seme_=0, barre_ok=True):
        C = np.tile(np.asarray(base, float), (len(U), 1))
        if bordo is not None:
            m = np.clip((np.abs(W) - 0.55) / 0.35, 0, 1)[:, None]; C = mescola(C, bordo, m * 0.9)
        if punta is not None:
            m = np.clip((U - 0.80) / 0.12, 0, 1)[:, None]; C = mescola(C, punta, m)
        if barre and barre_ok:
            m = (np.sin(U * np.pi * 2 * 5.5 + seme_) > 0.1)[:, None]; C = np.where(m, mescola(C, pi.get("barra_colore", [0.18, 0.18, 0.2]), 0.6), C)
        if scr and rng.random() < 0.35: C = mescola(C, pi.get("punta", [0.9, 0.9, 0.88]), np.clip((U - 0.75) / 0.1, 0, 1)[:, None])
        return C * (1 + rng.normal(0, 0.025))
    Lw = P["ala_l"]; spes = 0.0025 * H / 0.3
    apri = A["posa"].get("ali_aperte", 0.0)
    for lato, sy in (("s", 1), ("d", -1)):
        sh = S[f"spalla_{lato}"]
        # linea dell'ala chiusa sul fianco: dalla spalla verso la coda, poco in basso
        a0 = sh; a1 = S["C"] - S["ax"] * P["corpo_l"] * 0.40 + S["up"] * P["corpo_h"] * 0.12 + np.array([0, sy * P["corpo_w"] * 0.30, 0])
        if apri: a1 = a1 + np.array([0, sy * Lw * 0.6 * apri, Lw * 0.25 * apri])
        def stendi(p0, p1, off, n=9, cad=0.0):
            pts, nrs = [], []
            for t in np.linspace(0, 1, n):
                p = p0 * (1 - t) + p1 * t + np.array([0, 0, -cad * t * t])
                q, nr = E.proietta(p, off + (np.linalg.norm(p - E.C) * 0 if apri == 0 else apri * 0.04 * H * t)); pts.append(q if not apri else p * apri + q * (1 - apri)); nrs.append(nr)
            return np.array(pts), np.array(nrs)
        # remiganti primarie: dal polso (davanti in basso dell'ala) verso la punta, lunghe; secondarie sotto, più corte
        # ala chiusa come nell'uccello vero: avambraccio dal gomito (alto, sotto la spalla) al polso (davanti, in basso sul fianco);
        # le secondarie nascono lungo l'avambraccio e vanno indietro sovrapposte a tegola; le primarie nascono dal polso,
        # restano sotto le secondarie e sporgono dietro con le punte; due file di copritrici coprono le basi
        Lb_, hb_ = P["corpo_l"], P["corpo_h"]
        su_a = P.get("ala_su", 0.0)           # oca: ala chiusa portata alta sul dorso, le primarie si incrociano sul groppone
        a0 = a0 + S["up"] * hb_ * su_a - np.array([0, sy * P["corpo_w"] * 0.25 * su_a, 0])
        gomito = a0 - S["ax"] * Lb_ * 0.06 - S["up"] * hb_ * 0.02
        polso = a0 + S["ax"] * Lb_ * 0.04 - S["up"] * hb_ * (0.40 - 0.6 * su_a)
        n_p, n_s = sp.get("primarie", 10), sp.get("secondarie", 11)
        for k in range(n_p):
            t = k / (n_p - 1)
            r0 = polso - S["ax"] * Lb_ * 0.10 * t + S["up"] * hb_ * 0.04 * t
            r1 = r0 - S["ax"] * Lw * (1.00 - 0.12 * t) + S["up"] * hb_ * (0.16 + 0.06 * t)
            R_, N_ = stendi(r0, r1, 0.004 * H + k * 0.0004 * H)
            V, F, U, W = penna(R_, N_, Lw * 0.13 * np.sin(np.pi * np.clip(np.linspace(0.12, 1.0, len(R_)), 0, 0.97)) ** 0.6, spes)
            out.append(("ala", V, F, colora(U, W, c["remiganti"], orlo, punta_c, k + 3), "piuma"))
        for k in range(n_s):
            t = k / (n_s - 1)                      # 0 al polso (sotto), 1 al gomito (sopra): le alte coprono le basse
            r0 = polso * (1 - t) + gomito * t
            r1 = r0 - S["ax"] * Lw * (0.74 - 0.08 * t) + S["up"] * hb_ * 0.03
            R_, N_ = stendi(r0, r1, 0.009 * H + k * 0.0006 * H)
            V, F, U, W = penna(R_, N_, Lw * 0.17 * np.sin(np.pi * np.clip(np.linspace(0.15, 1.0, len(R_)), 0, 0.97)) ** 0.5, spes)
            out.append(("ala", V, F, colora(U, W, c["remiganti"], orlo, punta_c, k), "piuma"))
        for fila, (lun, n_c, off) in enumerate(((0.42, 12, 0.017), (0.24, 13, 0.022))):
            for k in range(n_c):
                t = k / (n_c - 1)
                r0 = polso * (1 - t) + gomito * t + S["ax"] * Lb_ * (0.02 + 0.03 * fila) + S["up"] * hb_ * 0.02
                r1 = r0 - S["ax"] * Lw * lun - S["up"] * hb_ * 0.03
                R_, N_ = stendi(r0, r1, off * H + k * 0.0004 * H, n=6)
                V, F, U, W = penna(R_, N_, Lw * (0.17 if fila == 0 else 0.14) * np.sin(np.pi * np.clip(np.linspace(0.2, 1.0, len(R_)), 0, 0.98)) ** 0.5, spes, curva_lati=0.15)
                base = c.get("copritrici", c["ala"]) if fila == 0 else c["ala"]
                out.append(("ala", V, F, colora(U, W, base, orlo, None, k + 7 * fila), "piuma"))
    # coda
    c0 = S["coda0"]; ang = np.radians(P["coda_ang"]); Lc = P["coda_l"]
    nt = sp.get("timoniere", 14); vent = np.radians(P.get("coda_ventaglio", 30))
    tetto = P.get("coda_tetto", 0.6)          # gallina: coda a tetto (due metà a V rovesciata); oca: ventaglio piatto
    for k in range(nt):
        t = k / (nt - 1) * 2 - 1
        dl = rot_y(np.array([-1.0, 0, 0]), -ang)
        d = dl + np.array([0, t * np.sin(vent), 0]) - np.array([0, 0, abs(t) * tetto * 0.35])
        d /= np.linalg.norm(d)
        nrm = np.cross(d, np.array([0, 1.0, 0])); nrm = nrm if nrm[2] > 0 else -nrm
        nrm = nrm * (1 - abs(t) * tetto) + np.array([0, np.sign(t) * tetto, 0]) * abs(t); nrm /= np.linalg.norm(nrm) + 1e-9
        lk = Lc * (1 - 0.18 * abs(t))
        pts = np.array([c0 + np.array([0, t * P["corpo_w"] * 0.12, 0]) + d * lk * u + np.array([0, 0, -P.get("coda_cade", 0.0) * lk * u * u]) for u in np.linspace(0, 1, 8)])
        V, F, U, W = penna(pts, np.tile(nrm, (len(pts), 1)), Lc * 0.17 * np.sin(np.pi * np.clip(np.linspace(0.12, 1.0, len(pts)), 0, 0.96)) ** 0.5, spes, curva_lati=0.12)
        out.append(("coda", V, F, colora(U, W, c["coda"], orlo if sp.get("orlo_coda", True) else None, punta_c, k + 11), "piuma"))
    # gallo: falcate (due grandi ad arco e minori), mantellina sul collo, sella sul groppone
    if sc.get("sesso") == "maschio" or (sc.get("sesso") == "castrato" and P.get("falcate_l", 0) and sp.get("cappone_falcate")):
        Lf = P.get("falcate_l", 0.0) * (0.7 if sc.get("sesso") == "castrato" else 1.0)
        for k in range(11):
            t = (k / 10) * 2 - 1; big = k in (4, 6)
            lk = Lf * (1.0 if big else 0.62 + 0.1 * rng.random())
            d = rot_y(np.array([-1.0, 0, 0]), -np.radians(P["coda_ang"] + 18))
            pts = []
            for u in np.linspace(0, 1, 14):
                arco = np.array([-np.sin(u * 2.3) * 0.75, 0, np.sin(u * 3.0) * 0.55 - u * u * 0.55])
                pts.append(c0 + np.array([0, t * P["corpo_w"] * 0.10, 0.01 * H]) + (rot_y(arco, -np.radians(P["coda_ang"] - 30))) * lk + np.array([0, t * lk * 0.12 * u, 0]))
            pts = np.array(pts)
            V, F, U, W = penna(pts, np.tile([0, 1.0, 0], (len(pts), 1)) * (1 if t >= 0 else -1), Lf * (0.085 if big else 0.062) * np.sin(np.pi * np.clip(np.linspace(0.1, 1.0, len(pts)), 0, 0.97)) ** 0.4, spes * 0.8, curva_lati=0.06)
            out.append(("coda", V, F, colora(U, W, c.get("falcate", c["coda"]), None, None, k, barre_ok=False), "lucido_piuma"))
        # mantellina: penne strette e appuntite che scendono sul collo e sulle spalle
        cu = S["collo"]; nf = 0
        for i in [x * 0.5 for x in range(4, 2 * (len(cu) - 1))]:
            i0 = int(i); fr_ = i - i0
            tt = i / (len(cu) - 1); T_ = cu[min(i0 + 1, len(cu) - 1)] - cu[max(i0 - 1, 0)]; T_ /= np.linalg.norm(T_)
            cu_i = cu[i0] * (1 - fr_) + cu[min(i0 + 1, len(cu) - 1)] * fr_
            for j in range(11):
                th = np.radians(-160 + j * 32 + 16 * (int(i * 2) % 2))          # dietro e sui lati del collo, non davanti
                ref = np.array([0, 0, 1.0]) if abs(T_[2]) < 0.9 else np.array([1.0, 0, 0])
                e1 = np.cross(T_, ref); e1 /= np.linalg.norm(e1); e2 = np.cross(T_, e1)
                radi = np.cos(th) * e1 + np.sin(th) * e2
                if radi @ S["fh"] > 0.35: continue
                lk = (0.09 + 0.10 * (1 - tt)) * H * P.get("mantellina_l", 1.0)
                pts, nrs = [], []
                for u in np.linspace(0, 1, 7):
                    q, nr = E.sulla_pelle(cu_i + radi * P["collo_r"] - T_ * lk * u, 0.004 * H + 0.010 * H * u * (0.5 + tt))
                    pts.append(q); nrs.append(nr)
                pts = np.array(pts)
                V, F, U, W = penna(pts, np.array(nrs), np.full(len(pts), 0.030 * H) * np.sin(np.pi * np.clip(np.linspace(0.2, 1.0, len(pts)), 0, 0.97)) ** 0.8, spes * 0.7, curva_lati=0.1)
                out.append(("collo", V, F, colora(U, W, c["mantellina"], None, pi.get("punta_mantellina"), nf, barre_ok=False), "lucido_piuma")); nf += 1
        # sella: penne lunghe e strette dal groppone che cadono sui fianchi sopra le punte delle ali
        for k in range(30):
            t = (k / 29) * 2 - 1
            r0 = S["C"] - S["ax"] * P["corpo_l"] * (0.12 + 0.18 * rng.random()) + S["up"] * P["corpo_h"] * 0.44 + np.array([0, t * P["corpo_w"] * 0.30, 0])
            d = -S["ax"] * 0.6 + np.array([0, t * 0.9, -0.55]); d /= np.linalg.norm(d)
            lk = 0.16 * H * P.get("mantellina_l", 1.0)
            pts = np.array([E.proietta(r0 + d * lk * u, 0.02 * H + 0.004 * H * u)[0] for u in np.linspace(0, 1, 6)])
            nr = np.array([E.proietta(p, 0)[1] for p in pts])
            V, F, U, W = penna(pts, nr, np.full(len(pts), 0.026 * H) * np.sin(np.pi * np.clip(np.linspace(0.2, 1.0, len(pts)), 0, 0.97)) ** 0.8, spes * 0.7)
            out.append(("groppone", V, F, colora(U, W, c["sella"], None, None, k, barre_ok=False), "lucido_piuma"))
    return out


def cresta_bargigli(A, rng):
    """Cresta (semplice a denti, a rosa, a pisello) e bargigli: lame carnose a sé, rosse. Oca: niente."""
    S, P, sp, sc = A["S"], A["P"], A["sp"], A["sc"]; H = P["H"]; out = []
    if not sp.get("cresta") or sc.get("eta") == "pulcino": return out
    fh, tl, ts = S["fh"], S["t_lat"], S["t_su"]; tc = S["testa_c"]; Lh, rh = P["testa"], P["testa_r"]
    rosso = np.array(sp.get("faccia_colore", [0.75, 0.12, 0.10]))
    tipo = sc.get("cresta", "semplice"); Hc = P["cresta_h"]
    ses = sc.get("sesso"); k_s = {"maschio": 1.0, "castrato": 0.35, "femmina": 0.45}.get(ses, 0.5) * (0.6 if sc.get("eta") == "giovane" else 1.0)
    Hc *= k_s
    base0 = tc + fh * Lh * 0.55 + ts * rh * 0.55; base1 = tc - fh * Lh * 0.45 + ts * rh * 0.75
    if tipo == "semplice":
        nd = 5 + int(rng.integers(0, 2)); n = 60
        V, F = [], []
        prof = []
        for i in range(n):
            u = i / (n - 1); p = base0 * (1 - u) + base1 * u
            dente = 0.55 + 0.45 * np.abs(np.cos(np.pi * u * nd)) ** 0.6
            alt = Hc * dente * np.sin(np.pi * (0.12 + 0.88 * u)) ** 0.5 * (1.0 + 0.25 * u)
            cad = (0.0 if ses == "maschio" else 0.6 * u) * Hc        # nella gallina la cresta ricade di lato
            prof.append((p, alt, cad))
        th = 0.10 * Hc
        for (p, alt, cad) in prof:
            for v in np.linspace(0, 1, 6):
                q = p + ts * alt * v + tl * cad * v * v
                V.append(q + tl * th * (1 - v * 0.7)); V.append(q - tl * th * (1 - v * 0.7))
        V = np.array(V); nv = 12
        for i in range(n - 1):
            for j in range(5):
                a = i * nv + j * 2; b = a + 2; c_ = a + nv + 2; d = a + nv
                F.append([a, b, c_, d]); F.append([a + 1, d + 1, c_ + 1, b + 1])
        for i in range(n - 1):
            a = i * nv + 10; F.append([a, a + nv, a + nv + 1, a + 1])
        out.append(("cresta", V, F, np.tile(rosso, (len(V), 1)) * (1 + rng.normal(0, 0.03, (len(V), 1))), "carne"))
    else:
        # a rosa: placca larga e bassa a granuli con una punta indietro; a pisello: tre file basse di perline
        nn = 9 if tipo == "a_rosa" else 7
        for i in range(nn):
            u = i / (nn - 1)
            for f in ((-1, 0, 1) if tipo == "a_pisello" else (-1, -0.33, 0.33, 1)):
                p = base0 * (1 - u * 0.75) + base1 * u * 0.75 + tl * f * rh * 0.28 * (1 - u * 0.4) + ts * Hc * 0.22
                rr = Hc * (0.22 if tipo == "a_rosa" else 0.18) * (1 - 0.3 * abs(f))
                V, F = AP.occhio(p, rr, n=6); out.append(("cresta", V, F, np.tile(rosso, (len(V), 1)), "carne"))
        if tipo == "a_rosa":
            a_, b_ = base1 * 0.6 + base0 * 0.4 + ts * Hc * 0.25, base1 + ts * Hc * 0.25 - fh * Lh * 0.25   # punta della cresta a rosa, verso la nuca
            uu = np.linspace(0, 1, 6)
            V, F = AP._tubo(np.array([a_ * (1 - u) + b_ * u for u in uu]), Hc * (0.16 - 0.13 * uu), n=8)
            out.append(("cresta", V, F, np.tile(rosso, (len(V), 1)), "carne"))
    # bargigli: due gocce piatte sotto il becco
    Lb = P["bargigli_l"] * k_s * (1.0 if tipo == "semplice" else 0.7)
    for sy in (1, -1):
        p0 = S["becco0"] - ts * rh * 0.30 + tl * sy * rh * 0.18 + fh * P["becco_l"] * 0.05
        pts = np.array([p0 - ts * Lb * u + fh * Lb * 0.15 * np.sin(u * np.pi) for u in np.linspace(0, 1, 7)])
        V, F, U, W = penna(pts, np.tile(tl * sy, (len(pts), 1)), Lb * 0.75 * np.sin(np.pi * np.clip(np.linspace(0.15, 0.95, len(pts)), 0, 1)) ** 0.7, 0.10 * Lb, curva_lati=0.05)
        out.append(("bargigli", V, F, np.tile(rosso, (len(V), 1)), "carne"))
    return out


def palmature(A):
    """Oca: membrana fra le tre dita anteriori (foglio sottile sopra le dita)."""
    S, P, sp = A["S"], A["P"], A["sp"]; out = []
    if not sp.get("palmato"): return out
    zc = sp["zampe_colori"].get(A["sc"].get("zampe", next(iter(sp["zampe_colori"]))), [0.9, 0.55, 0.25])
    for lato, sy in (("s", 1), ("d", -1)):
        pi = S[f"piede_{lato}"]; base = pi + np.array([0, 0, P["tarso_r"] * 0.7])
        dita = []
        for a_ in (-28, 0, 28):
            aa = np.radians(a_ * 1.15); d_ = np.array([np.cos(aa), np.sin(aa) * sy, 0]); ld = P["dito"] * (1.0 if a_ == 0 else 0.78)
            dita.append([base + d_ * ld * t + np.array([0, 0, -P["tarso_r"] * 0.55 * t]) for t in np.linspace(0, 1, 8)])
        V, F = [], []
        for k in range(2):
            a, b = np.array(dita[k]), np.array(dita[k + 1]); o = len(V)
            for i in range(8):
                for v in np.linspace(0, 1, 4):
                    p = a[i] * (1 - v) + b[i] * v
                    p = p - np.array([P["dito"] * 0.10 * np.sin(np.pi * v) * (i / 7) ** 2, 0, 0])   # bordo libero un po' incavato
                    V.append(p + np.array([0, 0, -0.0005]))
            for i in range(7):
                for j in range(3):
                    q = o + i * 4 + j; F.append([q, q + 1, q + 5, q + 4]); F.append([q, q + 4, q + 5, q + 1])
        out.append(("palmatura", np.array(V), F, np.tile(np.asarray(zc) * 0.95, (len(V), 1)), "pelle"))
    return out


# ---------------------------------------------------------------- tutto insieme
def genera(specie, seme, scelte=None, contesto=None, griglia=True):
    R = json.load(open(AN.REGOLE, encoding="utf-8")); sp = R["specie"][specie]
    scheda = json.load(open(os.path.join(AN.SCHEDE_V, sp["scheda"] + ".json"), encoding="utf-8"))
    rng = np.random.default_rng(seme); contesto = dict(contesto or {})
    sc = AN.scegli(scheda, rng, scelte or {}, contesto)
    P, cond, ruolo = misure(R, specie, sc, rng)
    posa = dict(sp["pose"].get(sc.get("posa", "in_piedi"), {})); posa["girata"] = posa.get("girata", 0) * rng.uniform(-1, 1)
    S = scheletro(P, posa, sc, rng)
    prims = primitive(S, P, sp, sc, cond, posa)
    subs, _ = sottrazioni(S, P, sp, posa)
    passo = P["H"] / sp.get("celle_per_altezza", 150)
    V, F, G, _, _ = AN.pelle(prims, subs, passo, P["H"] * sp.get("pelle", 0.025) * (1 + 0.3 * cond) * (0.4 if sc.get("eta") == "pulcino" else 1.0))   # pulcino: la sfocatura in proporzione all'altezza cancellava il becco
    if posa.get("accovacciata"): V[:, 2] = np.maximum(V[:, 2], 0.0)
    if sc.get("eta") == "pulcino":          # piumino: superficie un po' arruffata
        import trimesh
        nrm = trimesh.Trimesh(V, F, process=False).vertex_normals
        # piumino morbido: rilievo largo e basso (il rumore fine a valore assoluto dava una spugna)
        rn = AN.rumore3(V, 9 / P["H"], seme + 23, 2); m = ~np.isin(G, ["becco", "zampa", "dita", "faccia"])
        V = V + nrm * (rn * 0.006 * P["H"])[:, None] * m[:, None]
    return {"R": R, "sp": sp, "sc": sc, "P": P, "S": S, "V": V, "F": F, "G": G, "cond": cond, "scheda": scheda, "seme": seme, "specie": specie, "posa": posa}


MATERIALI_U = {"piuma": (0.88, 0.0), "lucido_piuma": (0.55, 0.0), "carne": (0.6, 0.0), "pelle": (0.7, 0.0), "lucido": (0.15, 0.0), "pelo": (0.88, 0.0)}


def in_blender(A, bpy, griglia=True, nome="uccello", gruppi=False, quad_facce=None, rng=None):
    rng = rng or np.random.default_rng(A["seme"] + 99)
    V, F, G = A["V"], A["F"], A["G"]; info = {}
    if griglia:
        qf = quad_facce or A["R"]["griglia"]["quad_facce"].get(A["specie"], 8000)
        V, F, G, FL, info = AN.griglia_gruppi(V, F, G, qf, bpy)
    else:
        F = F.tolist()
    C = np.array([GRUPPI_U.get(g, ("", (0.5, 0.5, 0.5)))[1] for g in G]) if gruppi else colore_pelle(V, G, A["S"], A["P"], A["sp"], A["sc"], A["seme"])
    radice = bpy.data.objects.new(nome, None); bpy.context.scene.collection.objects.link(radice)
    mats = {}
    def materiale(k):
        if k not in mats:
            m = bpy.data.materials.new(f"{nome}·{k}"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
            a = nt.nodes.new("ShaderNodeVertexColor"); a.layer_name = "Col"; nt.links.new(a.outputs["Color"], b.inputs["Base Color"])
            b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = MATERIALI_U.get(k, (0.7, 0))
            m.use_backface_culling = False
            mats[k] = m
        return mats[k]
    def maglia(nm, V_, F_, C_, mat):
        me = bpy.data.meshes.new(nm); me.from_pydata(np.asarray(V_).tolist(), [], [list(map(int, x)) for x in F_]); me.update()
        ca = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
        c = np.clip(np.asarray(C_, float), 0, 1); c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
        ca.data.foreach_set("color", np.c_[c, np.ones(len(c))].ravel().astype(np.float32))
        me.materials.append(materiale(mat))
        try: me.shade_smooth()
        except AttributeError: pass
        o = bpy.data.objects.new(nm, me); bpy.context.scene.collection.objects.link(o); o.parent = radice; return o
    ogg = [maglia(f"{nome}·pelle", V, F, C, "piuma")]
    # occhi
    S, P = A["S"], A["P"]; fh, tl, ts = S["fh"], S["t_lat"], S["t_su"]; tc = S["testa_c"]
    parti = []
    for sy in (1, -1):
        cc = tc + fh * P["testa"] * 0.10 + tl * sy * P["testa_r"] * 0.66 + ts * P["testa_r"] * 0.18
        Vo, Fo = AP.occhio(cc, P["occhio_r"] * 0.92)
        fuori = tl * sy * 0.85 + fh * 0.5; fuori /= np.linalg.norm(fuori)
        dd = ((Vo - cc) / (P["occhio_r"] * 0.92)) @ fuori
        Co = np.tile(A["sp"].get("occhio_colore", [0.6, 0.35, 0.08]), (len(Vo), 1)); Co[dd > 0.88] = [0.02, 0.02, 0.02]   # pupilla
        parti.append(("occhio", Vo, Fo, Co, "lucido"))
    parti += piume(A, rng) + cresta_bargigli(A, rng) + palmature(A)
    # unisce le penne per gruppo: meno oggetti nella scena
    per = {}
    for g, V_, F_, C_, mat in parti:
        k = (g, mat); d = per.setdefault(k, [[], [], [], 0])
        d[0].append(np.asarray(V_)); d[1] += [[i + d[3] for i in f] for f in F_]; d[2].append(np.asarray(C_)); d[3] += len(V_)
    for (g, mat), (Vs, Fs, Cs, _) in per.items():
        Cg = np.vstack(Cs)
        if gruppi: Cg = np.tile((0.55, 0.55, 0.55), (len(Cg), 1))
        ogg.append(maglia(f"{nome}·{g}", np.vstack(Vs), Fs, Cg, mat))
    A["_pelle"] = (V, F, G)
    return radice, ogg, info


def righe(A, sp):
    sc = A["sc"]; t = lambda k: str(sc.get(k, "")).replace("_", " ")
    tipo = sp["tipi"].get(sc.get("tipo"), {}).get("titolo", t("tipo"))
    r1 = f"{tipo} · {t('sesso_ruolo')}"
    r2 = " · ".join(x for x in (t("piumaggio"), ("cresta " + t("cresta")) if sc.get("cresta") else "", ("zampe " + t("zampe")) if sc.get("zampe") else "") if x)
    r3 = " · ".join(x for x in (t("posa"), t("condizione"), t("sporco") if sc.get("sporco") not in (None, "pulito") else "") if x)
    return [f"dorso {A['P']['H']:.2f} m", r1, r2, r3]


def costruisci(specie, posizione=(0, 0, 0), rotazione=0.0, seme=1, scelte=None, contesto=None, griglia=False, gruppi=False):
    import bpy
    A = genera(specie, seme, scelte, contesto, griglia)
    radice, ogg, info = in_blender(A, bpy, griglia=griglia, nome=f"{specie}-{seme}", gruppi=gruppi)
    radice.location = posizione; radice.rotation_euler = (0, 0, np.radians(rotazione))
    radice["registro"] = json.dumps(registro(A, info), ensure_ascii=False)
    return [radice] + ogg


def registro(A, info):
    P, sc = A["P"], A["sc"]; V = A.get("_pelle", (A["V"],))[0]
    ing = (np.asarray(V).max(0) - np.asarray(V).min(0)).tolist()
    return {"specie": A["specie"], "seme": A["seme"], "scelte": sc, "dorso_m": round(P["H"], 3),
            "misure_m": {k: round(float(v), 3) for k, v in P.items() if isinstance(v, (int, float)) and k in ("H", "corpo_l", "collo", "tarso", "ala_l", "coda_l")},
            "griglia": info, "ingombro_m": [round(x, 3) for x in ing]}


def main(specie_fissa, nome_file):
    import bpy
    SEME, OUT = int(sys.argv[1]), sys.argv[2]; os.makedirs(OUT, exist_ok=True)
    scelte = json.loads(os.environ.get("SCHEDE", "{}") or "{}"); scelte.pop("specie", None)
    contesto = {k: scelte.pop(k) for k in list(scelte) if k.startswith("V-")}
    gruppi = bool(os.environ.get("GRUPPI")) or scelte.pop("vista", None) == "gruppi"
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    A = genera(specie_fissa, SEME, scelte, contesto)
    radice, ogg, info = in_blender(A, bpy, griglia=os.environ.get("GRIGLIA", "1") != "0", nome=f"{specie_fissa} {SEME}", gruppi=gruppi)
    reg = registro(A, info); reg["righe_pezzo"] = righe(A, A["sp"])
    reg["regole"] = {"scelte": A["sc"], "contesto": contesto, "fonti_misure": A["sp"]["H"]["fonte"], "scheda": A["sp"]["scheda"]}
    reg["tempo_s"] = round(time.time() - t0, 1)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, nome_file + ".blend"))
    json.dump(reg, open(os.path.join(OUT, nome_file + ".json"), "w"), indent=1, ensure_ascii=False)
    print(f"{specie_fissa} seme {SEME}: {reg['righe_pezzo']} griglia {info} in {reg['tempo_s']} s")
