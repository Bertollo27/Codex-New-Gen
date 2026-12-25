# Corpo dei quadrupedi a regole (25/12): scheletro a giunti -> gruppi muscolari come primitive attaccate alle ossa
# -> campo di distanza unito in modo morbido -> pelle unica (marching cubes) con l'etichetta del gruppo su ogni punto.
# Le misure arrivano da regole/animale.json (fonti sul reale); i low poly di studio NON danno misure (regola 4b di Nico).
# Assi: x avanti (muso verso +x), y a sinistra dell'animale, z in alto. Metri.
import numpy as np

# ---------------------------------------------------------------- primitive
class Prim:
    """Capsula ellittica da a a b, raggio r1 -> r2, sezione schiacciata: sy = larghezza/altezza della sezione.
    'su' = vettore che dice dov'è l'«alto» della sezione (default z). gruppo = gruppo muscolare (o osso, zoccolo...)."""
    def __init__(s, gruppo, a, b, r1, r2=None, sy=1.0, su=(0, 0, 1), k=None, segno=1):
        s.g = gruppo; s.a = np.asarray(a, float); s.b = np.asarray(b, float)
        s.r1 = float(r1); s.r2 = float(r1 if r2 is None else r2); s.sy = float(sy); s.k = k; s.segno = segno
        ax = s.b - s.a; L = np.linalg.norm(ax)
        s.L = max(L, 1e-6); s.u = ax / s.L if L > 1e-6 else np.array([1.0, 0, 0])
        up = np.asarray(su, float); up = up - s.u * (up @ s.u)
        if np.linalg.norm(up) < 1e-6:
            up = np.array([0, 0, 1.0]) - s.u * s.u[2]
            if np.linalg.norm(up) < 1e-6: up = np.array([1.0, 0, 0]) - s.u * s.u[0]
        s.v = up / np.linalg.norm(up); s.w = np.cross(s.u, s.v)      # v = alto della sezione, w = lato
        R = max(s.r1, s.r2) * max(1, s.sy)
        s.lo = np.minimum(s.a, s.b) - R; s.hi = np.maximum(s.a, s.b) + R

    def sdf(s, P):
        d = P - s.a; t = np.clip(d @ s.u / s.L, 0, 1)
        q = d - np.outer(t * s.L, s.u)
        qa = q @ s.u; qv = q @ s.v; qw = (q @ s.w) / s.sy
        r = s.r1 + (s.r2 - s.r1) * t
        # distanza approssimata (scalata sul lato stretto, buona vicino alla superficie)
        return (np.sqrt(qa * qa + qv * qv + qw * qw) - r) * min(1.0, s.sy)


class Scafo:
    """Tronco a sezioni (25/12): lungo l'asse del corpo (x) una sezione a superellisse con linea dorsale, linea ventrale
    e mezza larghezza date per punti. Sostituisce costato, addome e lunghissimo fatti a capsule, che davano un sacco
    a bozzi: la sagoma resta liscia e decisa, e sopra si leggono solo i muscoli e le ossa che sporgono davvero.
    u = x / Lt (0 natica, 1 punta della spalla); top/bot/w = liste di (u, valore); n = esponente della sezione."""
    def __init__(s, gruppo, Lt, top, bot, w, n, u0, u1, k=None, oz=0.0, segno=1, chiudi=(True, True)):
        s.chiudi = chiudi; s.g = gruppo; s.Lt = Lt; s.top = np.array(top, float); s.bot = np.array(bot, float); s.w = np.array(w, float)
        s.n = np.array(n, float); s.u0, s.u1 = u0, u1; s.k = k; s.segno = segno; s.oz = oz
        us = np.linspace(u0, u1, 40); T, B, W = s.prof(us)
        s.lo = np.array([u0 * Lt, -W.max(), B.min() + oz]); s.hi = np.array([u1 * Lt, W.max(), T.max() + oz])
        s.a = np.array([u0 * Lt, 0, (T[0] + B[0]) / 2 + oz]); s.b = np.array([u1 * Lt, 0, (T[-1] + B[-1]) / 2 + oz])
        s.r1 = s.r2 = float((T - B).max() / 2); s.sy = 1.0; s.v = np.array([0, 0, 1.0])

    def prof(s, u):
        return (np.interp(u, s.top[:, 0], s.top[:, 1]), np.interp(u, s.bot[:, 0], s.bot[:, 1]), np.interp(u, s.w[:, 0], s.w[:, 1]))

    def gonfia(s, g, gruppo="vello"):
        return Scafo(gruppo, s.Lt, s.top + [0, g], s.bot - [0, g], s.w + [0, g], s.n, s.u0 - g / s.Lt * 0.5, s.u1, k=s.k, oz=s.oz, chiudi=s.chiudi)

    def sdf(s, P):
        x, y, z = P[:, 0], P[:, 1], P[:, 2] - s.oz
        u = np.clip(x / s.Lt, s.u0, s.u1)
        T, B, W = s.prof(u); n = np.interp(u, s.n[:, 0], s.n[:, 1])
        # le teste dello scafo si chiudono a cupola: sezione che si stringe entro l'ultimo 6% della lunghezza
        # le teste si chiudono a cupola (profilo a quarto d'ellisse): dietro lungo il 16%, davanti l'8%; le due metà si toccano senza solco
        e0 = np.clip((u - s.u0) / 0.16, 0, 1) if s.chiudi[0] else 1.0; e1 = np.clip((s.u1 - u) / 0.08, 0, 1) if s.chiudi[1] else 1.0
        e = np.minimum(e0, e1); ch = 0.35 + 0.65 * np.sqrt(np.clip(1 - (1 - e) ** 2, 0, 1))
        zc = (T + B) / 2; h = (T - B) / 2 * ch; W = W * ch
        dy = np.abs(y) / W; dz = np.abs(z - zc) / h
        rr = (dy ** n + dz ** n) ** (1 / n)
        d = (rr - 1) * np.minimum(h, W)
        dx = np.maximum(np.maximum(s.u0 * s.Lt - x, x - s.u1 * s.Lt), 0)
        return np.where(dx > 0, np.sqrt(np.maximum(d, 0) ** 2 + dx ** 2) + np.minimum(d, 0), d)


def scafo(S, P, cond, oz):
    """Profili del tronco dai punti dello scheletro e dalle proporzioni (stesse misure di prima: garrese, groppa, torace, pancia, larghezze)."""
    H = P["H"]; Lt = P["tronco"]; T = P["torace"]; Hg = P["groppa"]; pz = P["pancia"]; vi = P.get("vita", 0.0)
    gr = 1 + 0.15 * cond; wt, wa = P["larg_torace"] / 2, P["larg_anca"] / 2
    sk = 0.012 * H                      # la linea dorsale dei punti è la pelle: lo scafo sta appena sotto, la copre il lunghissimo
    zs = lambda k: S[k][2] - oz - sk    # nelle pose a terra i punti del dorso sono già abbassati: si torna alle quote in piedi, lo scafo si abbassa con oz
    top = [(-0.02, Hg * P.get("ischio_h", 0.90) - 0.02 * H), (0.10, Hg * 0.965 - sk), (0.20, zs("groppa")), (0.30, zs("anca")),
           (0.45, zs("lombi")), (0.60, zs("dorso")), (0.76, H - 0.03 * H), (0.90, H * 0.90), (1.02, H * P.get("base_collo_h", 0.80) - 0.04 * H)]
    zv = H - T * pz                                     # punto più basso del ventre
    zst = H - T                                         # sterno
    za = P["punta_spalla_h"] * H
    fold = Hg - (0.42 + 0.10 * vi) * H                  # piega della grassella: il ventre risale verso le cosce (nei carnivori di più)
    bot = [(-0.02, Hg * 0.80), (0.10, Hg * 0.70), (0.22, max(fold, zv + 0.10 * H)),     # dietro il bacino finisce alto: sotto ci sono le cosce, non il tronco (0.36, zv + (0.06 + 0.22 * vi) * T),
           (0.50, zv + 0.12 * vi * T), (0.64, zv + 0.02 * T), (0.80, zst + 0.02 * H), (0.92, zst + 0.05 * H), (1.02, za - 0.10 * H)]
    tu = np.array(top)
    bot = [(u, min(z, np.interp(u, tu[:, 0], tu[:, 1]) - 0.16 * H)) for u, z in bot]   # groppa inclinata (ischio basso): il fondo resta sotto il dorso
    wb = wt * (1.02 + 0.10 * (pz - 1.0) + 0.08 * cond) * gr ** 0.3 * (1 - 0.25 * vi)
    w = [(-0.02, wa * 0.45), (0.10, wa * 0.72), (0.22, wa * 0.90), (0.40, max(wb, wa * 0.85)), (0.55, wb), (0.72, wt * 0.98),
         (0.88, wt * 0.88), (1.02, wt * 0.62)]
    ne = P.get("sezione_n", 2.3)
    n = [(-0.02, 2.0), (0.3, ne), (0.6, ne), (1.02, 2.0)]
    return [Scafo("addome", Lt, top, bot, w, n, -0.02, 0.56, k=0.01 * H, oz=oz, chiudi=(True, False)),
            Scafo("costato", Lt, top, bot, w, n, 0.50, 1.02, k=0.01 * H, oz=oz, chiudi=(False, True))]


def smin(a, b, k):
    """Unione morbida polinomiale: k = larghezza del raccordo (m)."""
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def smax_sub(a, b, k):
    """Sottrazione morbida (a meno b)."""
    h = np.clip(0.5 - 0.5 * (a + b) / k, 0, 1)
    return a + (-b - a) * h + k * h * (1 - h)


# ---------------------------------------------------------------- scheletro
def ik2(radice, punta, l1, l2, piega):
    """Due ossa da radice a punta; 'piega' = direzione verso cui va il ginocchio/gomito (vettore). Ritorna il giunto."""
    d = punta - radice; D = np.linalg.norm(d); D = min(D, (l1 + l2) * 0.999); D = max(D, abs(l1 - l2) * 1.001)
    u = d / np.linalg.norm(d)
    a = (l1 * l1 - l2 * l2 + D * D) / (2 * D); h = np.sqrt(max(l1 * l1 - a * a, 0))
    p = np.asarray(piega, float); p = p - u * (p @ u); p /= np.linalg.norm(p) + 1e-9
    return radice + u * a + p * h


def rot_y(v, ang):
    c, s = np.cos(ang), np.sin(ang); x, y, z = v
    return np.array([c * x + s * z, y, -s * x + c * z])


def scheletro(P, posa, rng):
    """P = proporzioni (frazioni di H già moltiplicate: metri). Ritorna dict di punti 3D e lati delle zampe.
    posa: dict con 'testa' (alta/normale/pascolo), 'passo' (zampa alzata o None), 'girata' (gradi della testa)."""
    H = P["H"]; Lt = P["tronco"]
    S = {}
    # linea dorsale (y=0): natica a x=0
    S["natica"] = np.array([0.0, 0, P["groppa"] * 0.93])
    S["coda_base"] = np.array([0.02 * H, 0, P["groppa"] * 0.97])
    S["groppa"] = np.array([0.20 * Lt, 0, P["groppa"]])
    S["anca"] = np.array([0.30 * Lt, 0, P["groppa"] * 0.985])
    S["lombi"] = np.array([0.45 * Lt, 0, H * (0.985 - P["insellatura"])])
    S["dorso"] = np.array([0.60 * Lt, 0, H * (0.99 - P["insellatura"] * 0.6)])
    S["garrese"] = np.array([0.76 * Lt, 0, H])
    S["spalla_alta"] = np.array([0.70 * Lt, 0, H * 0.93])
    S["punta_spalla"] = np.array([Lt, 0, H * P["punta_spalla_h"]])
    S["sterno"] = np.array([0.82 * Lt, 0, H - P["torace"]])
    S["ventre"] = np.array([0.48 * Lt, 0, H - P["torace"] * P["pancia"]])
    # collo e testa
    ang_c = np.radians(P["collo_ang"])            # angolo sull'orizzontale del collo in posa normale
    tst = posa.get("testa", "normale")
    if tst == "pascolo": ang_c = np.radians(-48);
    elif tst == "alta": ang_c += np.radians(14)
    base_collo = np.array([0.86 * Lt, 0, H * P.get("base_collo_h", 0.80)])
    S["base_collo"] = base_collo
    gir = np.radians(posa.get("girata", 0.0))
    dc = np.array([np.cos(ang_c) * np.cos(gir * 0.5), np.sin(gir * 0.5) * np.cos(ang_c), np.sin(ang_c)])
    S["nuca"] = base_collo + dc * P["collo"]
    # testa: dalla nuca verso il muso, inclinata
    ang_t = np.radians(P["testa_ang"])
    if tst == "pascolo": ang_t = np.radians(-80)
    elif tst == "alta": ang_t += np.radians(12)
    dt = np.array([np.cos(ang_t) * np.cos(gir), np.sin(gir) * np.cos(ang_t), np.sin(ang_t)])
    S["muso"] = S["nuca"] + dt * P["testa"]
    if tst == "pascolo":       # il muso va all'erba davanti agli zoccoli anteriori: si cerca la nuca, il collo si piega fin lì
        # pascolo_ang e pascolo_h: il maiale grufola col grifo quasi orizzontale a terra, non bruca a testa verticale
        ang_t = np.radians(P.get("pascolo_ang", -72)); dt = np.array([np.cos(ang_t) * np.cos(gir), np.sin(gir) * np.cos(ang_t), np.sin(ang_t)])
        bersaglio = np.array([0.80 * Lt + P["appiombo_ant"] + P.get("pascolo_avanti", 0.30) * H, np.sin(gir) * 0.1 * H, P.get("pascolo_h", 0.04) * H])
        nu = bersaglio - dt * P["testa"]
        base_collo = base_collo + np.array([0.02 * H, 0, -0.08 * H]); S["base_collo"] = base_collo
        dc = nu - base_collo; S["nuca"] = nu; S["muso"] = bersaglio; dc = dc / np.linalg.norm(dc)
    S["dir_testa"] = dt; S["dir_collo"] = dc
    # zampe
    wf, wh = P["larg_torace"] * 0.36, P["larg_anca"] * 0.38
    passo = posa.get("passo")
    for lato, sy in (("s", 1), ("d", -1)):
        # anteriore: punta della spalla -> gomito -> carpo -> nodello -> zoccolo
        sp = np.array([Lt * 0.985, sy * wf * 1.05, H * P["punta_spalla_h"]])
        piede = np.array([0.80 * Lt + P["appiombo_ant"], sy * wf * 0.92, 0.0])
        alza = (passo == "ant_" + lato)
        if alza: piede = piede + np.array([0.10 * H, 0, 0.18 * H])
        pas = P["pastorale"]; can = P["metacarpo"]
        ang_pas = np.radians(P["pastorale_ang"])
        nod = piede + np.array([-np.cos(ang_pas) * pas, 0, np.sin(ang_pas) * pas])
        if alza: nod = piede + np.array([-0.5 * pas, 0, 0.85 * pas])
        ang_mc = np.radians(P.get("metacarpo_ang", 0.0))       # 0 = stinco verticale (ungulati); cani e gatti obliquo
        carpo = nod + np.array([(-np.sin(ang_mc) * can) if not alza else -0.12 * can, 0, np.cos(ang_mc) * can])
        lo, la = P["omero"], P["avambraccio"]; Dc = np.linalg.norm(carpo - sp)
        if lo + la > 1.18 * Dc: k_ = 1.18 * Dc / (lo + la); lo, la = lo * k_, la * k_
        gom = ik2(sp, carpo, lo, la, (-1, 0, 0) if not alza else (-1, 0, -0.3))
        S.update({f"spalla_{lato}": sp, f"gomito_{lato}": gom, f"carpo_{lato}": carpo, f"nodello_a_{lato}": nod, f"piede_a_{lato}": piede})
        S[f"scapola_{lato}"] = np.array([0.70 * Lt, sy * wf * 0.85, H * 0.95])
        # posteriore: anca (articolazione) -> grassella -> garretto -> nodello -> zoccolo
        ac = np.array([0.20 * Lt, sy * wh, P["groppa"] * 0.80])
        piede = np.array([0.08 * Lt + P["appiombo_post"], sy * wh * 0.80, 0.0])
        alza = (passo == "post_" + lato)
        if alza: piede = piede + np.array([0.08 * H, 0, 0.14 * H])
        nod = piede + np.array([-np.cos(ang_pas) * pas, 0, np.sin(ang_pas) * pas])
        mt = P["metatarso"]
        gar = nod + np.array([-np.sin(np.radians(P["metatarso_ang"])) * mt, 0, np.cos(np.radians(P["metatarso_ang"])) * mt])
        # se la catena coscia+gamba è molto più lunga della distanza anca-garretto (puledri, vitelli) la grassella
        # finirebbe davanti e in basso: si accorciano le due ossa in proporzione, lasciando una piega naturale
        lc, lg = P["coscia"], P["gamba"]; Dg = np.linalg.norm(gar - ac)
        if lc + lg > 1.10 * Dg: k_ = 1.10 * Dg / (lc + lg); lc, lg = lc * k_, lg * k_
        gra = ik2(ac, gar, lc, lg, (1, 0, 0.05))
        S.update({f"anca_{lato}": ac, f"grassella_{lato}": gra, f"garretto_{lato}": gar, f"nodello_p_{lato}": nod, f"piede_p_{lato}": piede})
        S[f"ileo_{lato}"] = np.array([0.30 * Lt, sy * wh * 1.05, P["groppa"] * 0.96])
        S[f"ischio_{lato}"] = np.array([0.0 * Lt + 0.02 * H, sy * wh * 0.55, P["groppa"] * P.get("ischio_h", 0.90)])   # carnivori: groppa inclinata, ischio più basso
    if posa.get("sdraiata"):
        S = sdraia(S, P, posa, rng)
    return S


def sdraia(S, P, posa, rng):
    """Decubito sternale (bovini, pecore, capre, maiali, cani): tronco abbassato sul ventre, anteriori piegati sotto il petto
    col carpo flesso e lo stinco all'indietro, posteriori raccolti da un lato (come fanno i ruminanti). Angoli dentro i limiti
    dei manichini vincolati (carpo fino a 110-140 gradi di flessione, garretto chiuso)."""
    H = P["H"]; T = P["torace"]; dz = -(H - T) + P.get("sdraiata_ventre", 0.05) * H
    S["_dz_tronco"] = dz          # le primitive del tronco in coordinate assolute (costato, addome) si abbassano anche loro
    lato = 1 if rng.random() < 0.5 else -1
    gambe = [k for k in S if any(k.startswith(x) for x in ("spalla_", "gomito_", "carpo_", "nodello_", "piede_", "anca_", "grassella_", "garretto_"))]
    for k in S:
        if isinstance(S[k], np.ndarray) and S[k].shape == (3,) and k not in gambe and not k.startswith("dir_"):
            S[k] = S[k] + np.array([0, 0, dz])
    # la testa a terra resta alta: muso a circa 0,40-0,45 del garrese in piedi (foto di bovini e ovini in decubito sternale)
    alza = max(0.0, posa.get("muso_a_terra", 0.42) * H - S["muso"][2])
    S["nuca"] = S["nuca"] + np.array([0, 0, alza * 0.92]); S["muso"] = S["muso"] + np.array([0, 0, alza])
    dc = S["nuca"] - S["base_collo"]; S["dir_collo"] = dc / np.linalg.norm(dc)
    for l, sy in (("s", 1), ("d", -1)):
        sp = S[f"spalla_{l}"] + np.array([0, 0, dz]); S[f"spalla_{l}"] = sp
        gom = np.array([sp[0] - 0.10 * H, sp[1] + sy * 0.03 * H, 0.10 * H])
        carpo = gom + np.array([0.14 * H, -sy * 0.02 * H, -0.05 * H]); carpo[2] = 0.05 * H
        nod = carpo + np.array([-0.17 * H, -sy * 0.03 * H, -0.01 * H]); pie = nod + np.array([-0.05 * H, 0, -0.01 * H])
        S.update({f"gomito_{l}": gom, f"carpo_{l}": carpo, f"nodello_a_{l}": nod, f"piede_a_{l}": pie})
        ac = S[f"anca_{l}"] + np.array([0, 0, dz]); S[f"anca_{l}"] = ac
        fuori = 0.13 * H if sy == lato else -0.02 * H
        gra = np.array([ac[0] + 0.24 * H, ac[1] + sy * fuori + lato * 0.04 * H, 0.10 * H])
        gar = np.array([gra[0] - 0.30 * H, gra[1] + lato * 0.04 * H, 0.06 * H])
        nod = gar + np.array([0.20 * H, lato * 0.03 * H, -0.02 * H]); pie = nod + np.array([0.06 * H, 0, -0.01 * H])
        S.update({f"grassella_{l}": gra, f"garretto_{l}": gar, f"nodello_p_{l}": nod, f"piede_p_{l}": pie})
    return S


# ---------------------------------------------------------------- muscoli e parti del corpo
GRUPPI = {   # id: (nome, colore della tavola dei gruppi, è muscolo?)
    "costato": ("parete del torace (dentato e intercostali)", (0.86, 0.42, 0.36), True),
    "addome": ("addome (obliquo esterno e retto)", (0.93, 0.70, 0.35), True),
    "gran_dorsale": ("gran dorsale", (0.45, 0.65, 0.88), True),
    "trapezio": ("trapezio e romboide", (0.30, 0.48, 0.80), True),
    "lunghissimo": ("lunghissimo del dorso e lombi", (0.20, 0.62, 0.62), True),
    "gluteo": ("gluteo medio", (0.62, 0.36, 0.75), True),
    "bicipite_f": ("bicipite femorale", (0.82, 0.30, 0.55), True),
    "semitendinoso": ("semitendinoso e semimembranoso", (0.95, 0.50, 0.70), True),
    "quadricipite": ("quadricipite e tensore della fascia lata", (0.98, 0.83, 0.30), True),
    "gastrocnemio": ("gastrocnemio e muscoli della gamba", (0.70, 0.80, 0.30), True),
    "spalla": ("sovraspinato, sottospinato e deltoide", (0.40, 0.78, 0.45), True),
    "tricipite": ("tricipite", (0.15, 0.55, 0.30), True),
    "pettorale": ("pettorali", (0.96, 0.60, 0.20), True),
    "brachiocefalico": ("brachiocefalico", (0.55, 0.85, 0.85), True),
    "collo_dorsale": ("splenio, romboide del collo e legamento", (0.35, 0.35, 0.65), True),
    "sternocefalico": ("sternocefalico e sternotiroideo", (0.80, 0.80, 0.55), True),
    "avambraccio": ("estensori e flessori dell'avambraccio", (0.55, 0.70, 0.20), True),
    "massetere": ("massetere e guance", (0.90, 0.35, 0.25), True),
    "testa": ("cranio e fronte (osso)", (0.85, 0.85, 0.85), False),
    "muso": ("muso, labbra e narici", (0.95, 0.78, 0.72), False),
    "arto_distale": ("stinchi e pastorali (tendini e osso)", (0.60, 0.60, 0.60), False),
    "zoccolo": ("zoccoli o unghie", (0.15, 0.15, 0.15), False),
    "coda": ("coda", (0.50, 0.40, 0.30), False),
    "giogaia": ("giogaia (pelle del petto)", (0.98, 0.90, 0.70), False),
    "mammella": ("mammella", (1.0, 0.75, 0.80), False),
    "genitali": ("scroto e prepuzio", (0.85, 0.55, 0.60), False),
    "vello": ("vello (lana)", (0.97, 0.97, 0.92), False),
    "cresta": ("cresta del collo", (0.25, 0.25, 0.50), True),
    "anca_ossa": ("ossa in vista (anche, natiche, schiena)", (0.97, 0.95, 0.80), False),
}


def cornice_testa(S):
    """Cornice della testa: f verso il muso, su = fronte (lato dorsale della faccia), lat = sinistra."""
    f = S["dir_testa"]
    su = np.cross(f, (0, 1, 0)); su = -su / np.linalg.norm(su)
    if su[2] < 0 and f[2] > -0.95: su = -su
    lat = np.cross(su, f); lat /= np.linalg.norm(lat)
    return f, su, lat


def primitive(S, P, sesso, cond, rng):
    """Gruppi muscolari attaccati alle ossa. cond = condizione corporea (-1 magro, 0 normale, +1 grasso).
    Il volume dei muscoli segue il sesso (maschio intero più pieno su collo e spalla) e la condizione."""
    H = P["H"]; Lt = P["tronco"]; T = P["torace"]
    pr = []; add = lambda *a, **k: pr.append(Prim(*a, **k))
    m = P["muscolo"] * (1 + 0.08 * cond)          # pienezza dei muscoli
    gr = 1 + 0.15 * cond                           # grasso: pancia, groppa, collo
    mas = 1.0 + (0.14 if sesso == "maschio" else 0.0) + (0.05 if sesso == "castrato" else 0.0)
    wt, wa = P["larg_torace"] / 2, P["larg_anca"] / 2
    zb = H - T; Hg = P["groppa"]
    A = P["arto"]
    # --- tronco: costato (botte), pancia, fianco, groppa
    oz = np.array([0, 0, S.get("_dz_tronco", 0.0)])   # abbassamento del tronco nelle pose a terra
    vi = P.get("vita", 0.0)      # vita stretta dei carnivori: torace a uovo profondo davanti, ventre retratto e alto verso le cosce
    if P.get("scafo", True):
        pr += scafo(S, P, cond, oz[2])
        pz = P["pancia"]
    elif vi <= 0:
        add("costato", np.array((0.86 * Lt, 0, zb + T * 0.50)) + oz, np.array((0.44 * Lt, 0, zb + T * 0.52)) + oz, T * 0.48, T * 0.52, sy=wt / (T * 0.5), k=0.15 * H)
    else:
        add("costato", np.array((0.84 * Lt, 0, zb + T * 0.50)) + oz, np.array((0.50 * Lt, 0, zb + T * (0.52 + 0.10 * vi))) + oz, T * 0.52, T * (0.52 - 0.12 * vi), sy=wt / (T * 0.5), k=0.12 * H)
    if not P.get("scafo", True):
        add("lunghissimo", np.array((0.74 * Lt, 0, H - 0.12 * H)) + oz, np.array((0.46 * Lt, 0, H - 0.11 * H)) + oz, 0.08 * H, 0.08 * H, sy=wt * 0.85 / (0.08 * H), k=0.14 * H)
    pz = P["pancia"]
    if P.get("scafo", True):
        pass
    elif vi <= 0:
        add("addome", np.array((0.58 * Lt, 0, H - T * pz + T * 0.40 * gr)) + oz, np.array((0.30 * Lt, 0, H - T * pz * 0.92 + T * 0.40)) + oz, T * 0.42 * gr ** 0.5, T * 0.36 * gr ** 0.5, sy=wt * 1.12 / (T * 0.42), k=0.12 * H)
        add("addome", np.array((0.36 * Lt, 0, Hg - 0.22 * H)) + oz, np.array((0.20 * Lt, 0, Hg - 0.25 * H)) + oz, 0.20 * H, 0.17 * H, sy=wa * 0.95 / (0.20 * H), k=0.10 * H)   # fianco
    else:
        r0, r1 = T * 0.40 * (1 - 0.30 * vi) * gr ** 0.5, T * 0.30 * (1 - 0.45 * vi) * gr ** 0.5
        z0 = H - T * pz + T * 0.40 * gr + T * 0.10 * vi; z1 = H - T * pz * 0.92 + T * 0.40 + T * 0.38 * vi
        z1 = min(z1, min(H, Hg) - r1 - 0.08 * H)       # il ventre retratto sale verso le cosce ma non esce mai sopra la schiena (gobba sui lombi nel cane)
        add("addome", np.array((0.58 * Lt, 0, z0)) + oz, np.array((0.26 * Lt, 0, z1)) + oz, r0, r1, sy=wt * 1.0 / (T * 0.42), k=0.10 * H)
        add("addome", np.array((0.36 * Lt, 0, Hg - 0.20 * H)) + oz, np.array((0.20 * Lt, 0, Hg - 0.22 * H)) + oz, 0.20 * H * (1 - 0.35 * vi), 0.17 * H * (1 - 0.3 * vi), sy=wa * 0.95 / (0.20 * H), k=0.10 * H)   # fianco
    add("lunghissimo", S["garrese"] + (-0.04 * Lt, 0, -0.07 * H), S["groppa"] + (0, 0, -0.08 * H), 0.075 * H * m, 0.075 * H * m, sy=wt * 0.9 / (0.075 * H), k=0.07 * H)
    add("gluteo", S["anca"] + (0, 0, -0.07 * H), S["natica"] + (0.03 * H, 0, -0.05 * H), 0.09 * H * gr ** 0.3, 0.08 * H, sy=wa * 0.95 / (0.09 * H), k=0.07 * H)
    ossa = P.get("ossa", 1.0) * (1.25 if cond < 0 else (0.7 if cond > 0 else 1.0))
    for sy_ in (1, -1):
        add("anca_ossa", S[f"ileo_{'s' if sy_ > 0 else 'd'}"] + (0, 0, -0.01 * H), S[f"ileo_{'s' if sy_ > 0 else 'd'}"] + (-0.03 * H, -sy_ * 0.02 * H, -0.02 * H), 0.045 * H * ossa, 0.04 * H * ossa, k=0.05 * H)
        add("anca_ossa", S[f"ischio_{'s' if sy_ > 0 else 'd'}"] + (0.0, 0, 0.0), S[f"ischio_{'s' if sy_ > 0 else 'd'}"] + (-0.02 * H, 0, -0.03 * H), 0.035 * H * ossa, 0.03 * H * ossa, k=0.04 * H)
    add("anca_ossa", S["garrese"] + (0.0, 0, -0.025 * H), S["groppa"] + (0, 0, -0.03 * H), 0.03 * H * ossa, 0.035 * H * ossa, sy=1.2, k=0.06 * H)
    add("trapezio", S["garrese"] + (0.03 * Lt, 0, -0.04 * H), S["garrese"] + (-0.14 * Lt, 0, -0.06 * H), 0.045 * H, 0.04 * H, sy=1.6, k=0.05 * H)
    for lato, sy in (("s", 1), ("d", -1)):
        sc, sp, gm = S[f"scapola_{lato}"], S[f"spalla_{lato}"], S[f"gomito_{lato}"]
        cp, na, pa = S[f"carpo_{lato}"], S[f"nodello_a_{lato}"], S[f"piede_a_{lato}"]
        ac, gra, gar = S[f"anca_{lato}"], S[f"grassella_{lato}"], S[f"garretto_{lato}"]
        np_, pp, il, isc = S[f"nodello_p_{lato}"], S[f"piede_p_{lato}"], S[f"ileo_{lato}"], S[f"ischio_{lato}"]
        o = np.array([0, sy, 0])
        # spalla: piastra sulla scapola, dal garrese alla punta della spalla
        add("spalla", sc + o * 0.03 * H + (0.00, 0, -0.02 * H), sp + o * 0.0 * H + (-0.02 * H, 0, 0.05 * H), 0.065 * H * m * mas, 0.07 * H * m * mas, sy=0.38, su=(1, 0, 0), k=0.06 * H)
        # tricipite: massa triangolare fra scapola e gomito
        add("tricipite", sc + o * 0.02 * H + (-0.07 * Lt, 0, -0.10 * H), gm + o * 0.0 * H + (-0.015 * H, 0, 0.05 * H), 0.07 * H * m, 0.06 * H * m, sy=0.6, su=(1, 0, 0), k=0.06 * H)
        add("tricipite", sp + o * 0.01 * H + (-0.05 * H, 0, -0.03 * H), gm + o * 0.01 * H + (0.01 * H, 0, 0.03 * H), 0.075 * H * m, 0.06 * H * m, sy=0.75, su=(1, 0, 0), k=0.05 * H)
        # gran dorsale: ventaglio dietro la spalla verso i lombi
        add("gran_dorsale", sc + o * (wt * 0.45) + (-0.08 * Lt, 0, -0.12 * H), S["lombi"] + o * (wt * 0.55) + (0, 0, -0.10 * H), 0.035 * H * m, 0.025 * H, sy=0.35, su=(0, sy, 1), k=0.08 * H)
        # pettorali
        add("pettorale", S["punta_spalla"] + o * 0.05 * H + (-0.01 * H, 0, -0.05 * H), gm + o * (-0.02 * H) + (0.05 * H, 0, -0.03 * H), 0.08 * H * m * mas, 0.06 * H * m, sy=0.85, k=0.06 * H)
        add("pettorale", S["sterno"] + o * 0.05 * H + (0.03 * Lt, 0, 0.02 * H), S["sterno"] + o * 0.07 * H + (-0.16 * Lt, 0, 0.05 * H), 0.06 * H * m, 0.05 * H * m, sy=1.3, k=0.06 * H)
        # avambraccio
        add("avambraccio", gm + (0.02 * H, 0, 0.01 * H), cp + (0, 0, 0.07 * H), A * 1.25 * m, A * 0.62, sy=0.85, su=(1, 0, 0), k=0.04 * H)
        # stinco e pastorale anteriori
        add("arto_distale", cp + (0.004 * H, 0, 0.03 * H), cp + (0.004 * H, 0, -0.02 * H), A * 0.62, A * 0.60, sy=0.85, k=0.02 * H)
        add("arto_distale", cp, na, A * 0.52, A * 0.50, sy=0.72, su=(1, 0, 0), k=0.02 * H)
        add("arto_distale", na + (-0.005 * H, 0, 0.012 * H), na + (-0.01 * H, 0, -0.005 * H), A * 0.58, A * 0.56, sy=0.85, k=0.02 * H)
        add("arto_distale", na, pa + (0, 0, P["zoccolo_h"] * 0.8), A * 0.50, A * 0.52, sy=0.9, k=0.02 * H)
        # posteriore: gluteo, bicipite, semitendinoso, quadricipite, gastrocnemio
        add("gluteo", il + o * (-0.02 * H) + (0, 0, -0.03 * H), ac + o * 0.0 * H + (-0.05 * Lt, 0, 0.03 * H), 0.07 * H * m * gr ** 0.3, 0.075 * H * m, sy=0.85, k=0.07 * H)
        cp_ = P.get("coscia_post", 1.0)      # massa dietro la coscia: piena negli ungulati, più snella nei carnivori
        add("bicipite_f", isc + o * 0.03 * H + (0.04 * H, 0, -0.02 * H), gra + o * 0.01 * H + (-0.06 * H, 0, -0.02 * H), 0.105 * H * m * cp_, 0.08 * H * m * cp_, sy=0.6, su=(1, 0, 0), k=0.07 * H)
        add("semitendinoso", isc + (-0.01 * H, 0, -0.03 * H), gar + o * (-0.005 * H) + (0.035 * H, 0, 0.17 * H), 0.08 * H * m * cp_, 0.05 * H * m * cp_, sy=0.8, su=(1, 0, 0), k=0.06 * H)
        add("quadricipite", ac + o * 0.01 * H + (0.07 * H, 0, -0.04 * H), gra + (0.02 * H, 0, 0.04 * H), 0.09 * H * m, 0.07 * H * m, sy=0.85, k=0.07 * H)
        add("quadricipite", il + o * 0.01 * H + (0.02 * H, 0, -0.02 * H), gra + o * 0.01 * H + (0.03 * H, 0, 0.09 * H), 0.045 * H, 0.05 * H, sy=0.6, k=0.05 * H)
        # piega della grassella: pelle che lega la grassella al ventre
        # il raggio cresce con la lunghezza della piega: un tubo sottile e lungo lascerebbe un tunnel fra coscia e ventre
        pa_, pb_ = gra + (0.03 * H, -sy * 0.01 * H, 0.02 * H), S["ventre"] + o * (wt * 0.55) + (-0.14 * Lt, 0, 0.08 * H + T * 0.30 * vi)
        rpg = max(0.05 * H, 0.30 * np.linalg.norm(pb_ - pa_)) * (1 - 0.15 * vi)   # con 0,35 nel gatto restava un buco fra coscia e ventre
        if not P.get("scafo", True):    # con lo scafo la piega è già nella linea ventrale: la capsula in più faceva un bubbone sul fianco
            add("addome", pa_, pb_, rpg, rpg * 1.2, sy=0.6, k=0.06 * H)
        add("gastrocnemio", gra + (-0.03 * H, 0, -0.03 * H), gar + (-0.01 * H, 0, 0.08 * H), A * 1.45 * m, A * 0.70, sy=0.55, su=(1, 0, 0), k=0.045 * H)
        add("arto_distale", gar + (-0.005 * H, 0, 0.035 * H), gar + (-0.025 * H, 0, -0.005 * H), A * 0.62, A * 0.55, sy=0.62, k=0.02 * H)   # punta del garretto
        add("arto_distale", gar, np_, A * 0.54, A * 0.50, sy=0.72, su=(1, 0, 0), k=0.025 * H)
        add("arto_distale", np_ + (-0.005 * H, 0, 0.012 * H), np_ + (-0.01 * H, 0, -0.005 * H), A * 0.58, A * 0.56, sy=0.85, k=0.02 * H)
        add("arto_distale", np_, pp + (0, 0, P["zoccolo_h"] * 0.8), A * 0.50, A * 0.52, sy=0.9, k=0.02 * H)
        # zoccoli o zampe: lo zoccolo è una parte a sé; qui la corona (pelle) e, per le zampe con dita, cuscinetti e dita
        zh, zl = P["zoccolo_h"], P["zoccolo_l"]
        for piede in (pa, pp):
            if P["piede"] in ("zoccolo", "doppio_zoccolo"):
                add("arto_distale", piede + (0.0, 0, zh * 1.15), piede + (0.004 * H, 0, zh * 0.9), A * 0.52, A * 0.55, sy=0.95, k=0.008 * H)
            else:
                add("zoccolo", piede + (-0.15 * zl, 0, zh), piede + (zl * 0.35, 0, zh * 0.5), A * 0.6, A * 0.62, sy=1.05, k=0.012 * H)
                for dd in (-1.5, -0.5, 0.5, 1.5):
                    add("zoccolo", piede + (zl * 0.40, dd * A * 0.30, zh * 0.45), piede + (zl * 0.62, dd * A * 0.32, zh * 0.40), A * 0.24, A * 0.22, k=0.006 * H)
    # --- collo: brachiocefalico (lati), collo dorsale (sopra), sternocefalico e gola (sotto)
    bc, nu = S["base_collo"], S["nuca"]; dc = (nu - bc) / np.linalg.norm(nu - bc)
    perp = np.cross(dc, (0, 1, 0)); perp = -perp / np.linalg.norm(perp)
    if perp[2] < 0: perp = -perp
    nc = P["collo_spess"] * gr ** 0.3
    f, su, lat = cornice_testa(S); L = P["testa"]; tc = P["testa_larg"]
    gola = nu - su * tc * 0.40 + f * L * 0.22                 # angolo della mascella
    for lato, sy in (("s", 1), ("d", -1)):
        o = np.array([0, sy, 0])
        add("brachiocefalico", S[f"spalla_{lato}"] + o * 0.01 * H + (0.00, 0, 0.05 * H), nu + o * tc * 0.25 - su * tc * 0.1, nc * 0.22 * m * mas, nc * 0.15 * m, sy=0.5, su=perp, k=0.07 * H)
    add("collo_dorsale", S["garrese"] + (-0.02 * Lt, 0, -0.05 * H), nu + perp * 0.01 * H - dc * 0.04 * H, nc * 0.34 * m * mas, nc * 0.20, sy=P["collo_larg"] * 0.85, su=perp, k=0.08 * H)
    add("collo_dorsale", bc + perp * nc * 0.02, nu - dc * 0.08 * H, nc * 0.40, nc * 0.27, sy=P["collo_larg"] * 0.80, su=perp, k=0.08 * H)
    add("sternocefalico", S["punta_spalla"] + (0.0, 0, 0.0), gola + (0, 0, 0.0), nc * 0.25, nc * 0.17, sy=1.0, su=perp, k=0.07 * H)
    if P.get("cresta", 0) and sesso == "maschio":
        add("cresta", S["garrese"] + perp * 0.02 * H + (0.06 * Lt, 0, 0.0), nu - dc * 0.10 * H + perp * nc * 0.20, nc * 0.22 * P["cresta"], nc * 0.14 * P["cresta"], sy=0.85, su=perp, k=0.08 * H)
    if P.get("giogaia", 0):
        gg = P["giogaia"] * (1.3 if sesso != "femmina" else 1.0)
        add("giogaia", gola + (0.0, 0, -0.03 * H), S["sterno"] + (0.04 * Lt, 0, -0.03 * H * gg), 0.05 * H * gg, 0.11 * H * gg, sy=0.22, su=(0, 0, 1), k=0.06 * H)
    # --- testa (cornice f, su, lat)
    T_ = lambda a, b, c=0.0: nu + f * (a * L) + su * (b * tc) + lat * (c * tc)
    ml = P["muso_largo"]; fr = P["fronte"]
    if P.get("testa_forma") != "carnivoro":
        add("testa", T_(0.02, 0.05), T_(0.30, 0.02), tc * 0.46, tc * 0.44, sy=1.05, su=su, k=0.04 * H)                   # cranio
        add("testa", T_(0.04, 0.28), T_(0.42, 0.24), tc * 0.20, tc * 0.18, sy=2.3 * fr, su=su, k=0.04 * H)                 # fronte larga e piatta
    grifo = P.get("testa_forma") == "grifo"
    carn = P.get("testa_forma") == "carnivoro"
    if carn:
        # carnivori (cane, gatto): cranio tondo, arcate zigomatiche larghe, stop netto, muso a parallelepipedo morbido
        # lungo «muso_rel» della testa (cane di villaggio ~0,45, gatto ~0,22), labbra superiori che scendono ai lati, tartufo in punta
        mr = P.get("muso_rel", 0.45); s0 = 1 - mr; cu = P.get("cupola", 1.0); mw = ml
        # cranio: nel gatto la testa è larga quasi quanto è lunga, quindi la capsula va accorciata (cranio_fine) o la sfera esce davanti al muso
        add("testa", T_(P.get("cranio_inizio", 0.10), 0.06), T_(P.get("cranio_fine", s0 - 0.08), 0.10), tc * 0.48 * cu, tc * 0.42 * cu, sy=1.0, su=su, k=0.04 * H)
        for sy in (1, -1):
            add("massetere", T_(s0 - 0.18, -0.08, 0.38 * sy), T_(s0 + 0.02, -0.16, 0.30 * sy), tc * 0.20, tc * 0.16, sy=0.8, su=su, k=0.03 * H)   # arcata zigomatica e guancia
            add("muso", T_(s0 + 0.08, -0.16, 0.13 * sy * mw), T_(0.95, -0.20, 0.11 * sy * mw), tc * 0.13 * mw, tc * 0.11 * mw, sy=1.0, su=su, k=0.02 * H)   # labbro superiore
            if P.get("cuscinetti_baffi"):
                add("muso", T_(0.88, -0.10, 0.13 * sy), T_(0.92, -0.12, 0.13 * sy), tc * 0.12, sy=1.0, su=su, k=0.02 * H)            # cuscinetti dei baffi (gatto)
        add("muso", T_(s0 - 0.04, 0.04), T_(0.96, -0.02), tc * 0.24 * mw, tc * 0.18 * mw, sy=1.15, su=su, k=0.03 * H)               # canna del muso
        add("muso", T_(0.955, 0.03), T_(0.985, 0.03), tc * 0.12 * mw, sy=1.25, su=su, k=0.01 * H)                                    # tartufo
        add("muso", T_(0.40, -0.30), T_(0.92, -0.26), tc * 0.15, tc * 0.10 * mw, sy=1.1, su=su, k=0.03 * H)                          # mandibola
    elif not grifo:
        add("testa", T_(0.40, 0.18), T_(0.84, 0.16), tc * 0.25, tc * 0.24 * ml, sy=1.25, su=su, k=0.04 * H)                 # canna nasale
    else:
        # maiale: testa a cuneo che si stringe in un grifo cilindrico chiuso da un disco piatto (cranio di cinghiale e suino rustico:
        # guance larghe e basse, profilo dritto, grifo lungo circa un terzo della testa, disco rotondo con le narici in avanti)
        add("testa", T_(0.20, 0.05), T_(0.62, 0.02), tc * 0.42, tc * 0.26, sy=1.05, su=su, k=0.05 * H)                       # cuneo della faccia
        add("muso", T_(0.60, 0.00), T_(0.97, -0.04), tc * 0.25, tc * 0.22, sy=1.08, su=su, k=0.025 * H)                     # grifo
        add("muso", T_(0.955, -0.04), T_(0.985, -0.04), tc * 0.245, tc * 0.245, sy=1.12, su=su, k=0.008 * H)                # disco
        for sy in (1, -1):
            add("massetere", T_(0.18, -0.30, 0.34 * sy), T_(0.42, -0.42, 0.22 * sy), tc * 0.34, tc * 0.22, sy=0.8, su=su, k=0.05 * H)   # guanciale
    if P.get("cupola", 0) and not carn:         # cranio a cupola e stop marcato
        cu = P["cupola"]
        add("testa", T_(0.05, 0.10), T_(0.28, 0.18), tc * 0.50 * cu, tc * 0.46 * cu, sy=1.0, su=su, k=0.03 * H)
        for sy in (1, -1):
            add("massetere", T_(0.12, 0.0, 0.42 * sy), T_(0.30, -0.15, 0.38 * sy), tc * 0.22, tc * 0.18, sy=0.8, su=su, k=0.03 * H)   # arcata zigomatica e temporale
    if P.get("nuca_cresta", 0):
        add("testa", T_(0.0, 0.25, -0.45), T_(0.0, 0.25, 0.45), tc * 0.16 * P["nuca_cresta"], sy=1.0, su=su, k=0.03 * H)    # cercine fra le corna
    for sy in (1, -1):
        if carn: break
        add("massetere", T_(0.22, -0.28, 0.32 * sy), T_(0.52, -0.30, 0.26 * sy), tc * 0.28, tc * 0.20, sy=0.75, su=su, k=0.04 * H)
        add("testa", T_(P["occhio_pos"], 0.12, 0.40 * sy), T_(P["occhio_pos"] + 0.05, 0.12, 0.42 * sy), tc * 0.15, sy=1.0, su=su, k=0.03 * H)   # arcata dell'orbita
    if carn:
        pass
    elif not grifo:
        add("muso", T_(0.80, 0.08), T_(0.96, 0.02), tc * 0.30 * ml, tc * 0.33 * ml, sy=1.22, su=su, k=0.035 * H)              # muso e narici
        add("muso", T_(0.35, -0.38), T_(0.92, -0.28), tc * 0.20, tc * 0.18 * ml, sy=1.15, su=su, k=0.035 * H)                # mandibola e mento
    else:
        add("muso", T_(0.35, -0.36), T_(0.84, -0.30), tc * 0.18, tc * 0.12, sy=1.2, su=su, k=0.03 * H)                       # mandibola corta sotto il grifo
    add("sternocefalico", gola + su * tc * 0.05, T_(0.45, -0.40), tc * 0.22, tc * 0.18, sy=1.0, su=su, k=0.05 * H)           # gola
    # coda: attaccatura (il resto è una parte a sé)
    add("coda", S["coda_base"] + (0.04 * H, 0, -0.005 * H), S["coda_base"] + (-0.04 * H, 0, -0.08 * H), 0.032 * H * P["coda_spess"], 0.024 * H * P["coda_spess"], k=0.03 * H)
    # sesso
    if sesso == "femmina" and P.get("mammella", 0):
        mm = P["mammella"]; zx = S["grassella_s"][2] - 0.06 * H
        add("mammella", (0.24 * Lt, 0, zx + 0.04 * H), (0.12 * Lt, 0, zx + 0.07 * H), 0.075 * H * mm, 0.065 * H * mm, sy=1.25, k=0.05 * H)
        for dx in (0.22 * Lt, 0.15 * Lt):
            for dy in (-1, 1):
                c = np.array([dx, dy * 0.045 * H * mm, zx - 0.02 * H * mm])
                add("mammella", c, c + (0, 0, -0.045 * H * mm), 0.012 * H, 0.009 * H, k=0.012 * H)
    if sesso == "maschio" and P.get("scroto", 0):
        c = np.array([0.12 * Lt, 0, S["grassella_s"][2] - 0.02 * H])
        add("genitali", c, c + (0, 0, -0.12 * H * P["scroto"]), 0.035 * H * P["scroto"], 0.045 * H * P["scroto"], sy=1.15, k=0.03 * H)
    if sesso in ("maschio", "castrato") and P.get("prepuzio", 0):
        add("genitali", S["ventre"] + (0.05 * Lt, 0, 0.02 * H), S["ventre"] + (0.22 * Lt, 0, 0.0), 0.025 * H, 0.03 * H, k=0.04 * H)
    # grasso sotto la pelle (maiale): i raccordi del tronco e del collo si allargano, i solchi fra i muscoli spariscono
    cop = set(P.get("muscoli_coperti", []))     # muscoli coperti dal grasso (maiale): non si leggono sotto la pelle
    if cop: pr[:] = [p for p in pr if p.g not in cop]
    mo = P.get("morbido", 1.0)
    if mo != 1.0:
        for p in pr:
            if p.g not in ("testa", "muso", "massetere", "arto_distale", "zoccolo", "mammella", "genitali", "coda", "costato", "addome") and p.k:
                p.k *= mo
    return pr


def sottrazioni(S, P):
    """Incavi: orbite, narici, bocca (primitive tolte in modo morbido)."""
    H = P["H"]; nu = S["nuca"]; f, su, lat = cornice_testa(S); L = P["testa"]; tc = P["testa_larg"]; ml = P["muso_largo"]
    T_ = lambda a, b, c=0.0: nu + f * (a * L) + su * (b * tc) + lat * (c * tc)
    sub = []
    if P.get("testa_forma") == "carnivoro":
        ob, oc = P.get("occhio_b", 0.20), P.get("occhio_c", 0.40)
        for sy in (1, -1):
            occ = T_(P["occhio_pos"] + 0.02, ob, oc * sy)
            sub.append(Prim("testa", occ, occ + f * 0.002, P["occhio_r"] * 1.10, segno=-1))
            nar = T_(0.99, 0.04, 0.05 * sy * ml)
            sub.append(Prim("muso", nar - f * 0.02 * L, nar + f * 0.04 * L, 0.006 * H * P["narice"], sy=0.8, su=su, segno=-1))
        sub.append(Prim("muso", T_(1 - P.get("muso_rel", 0.45) + 0.02, -0.26), T_(0.96, -0.25), 0.0025 * H, segno=-1))    # rima della bocca, chiusa
        return sub, (su, lat)
    if P.get("testa_forma") == "grifo":
        for sy in (1, -1):
            occ = T_(P["occhio_pos"] + 0.02, 0.20, 0.40 * sy)
            sub.append(Prim("testa", occ, occ + f * 0.002, P["occhio_r"] * 1.10, segno=-1))
            nar = T_(0.99, -0.03, 0.09 * sy)          # narici sul disco, rivolte in avanti
            sub.append(Prim("muso", nar - f * 0.02 * L, nar + f * 0.05 * L, 0.011 * H * P["narice"], sy=0.75, su=su, segno=-1))
        sub.append(Prim("muso", T_(0.48, -0.30), T_(0.86, -0.24), 0.003 * H, segno=-1))    # rima della bocca, chiusa
        return sub, (su, lat)
    for sy in (1, -1):
        occ = T_(P["occhio_pos"] + 0.02, 0.12, 0.50 * sy)
        sub.append(Prim("testa", occ, occ + f * 0.002, P["occhio_r"] * 1.10, segno=-1))
        nar = T_(0.94, 0.12, 0.17 * sy * ml)
        sub.append(Prim("muso", nar - f * 0.03 * L, nar + f * 0.08 * L + lat * sy * 0.04 * tc, 0.010 * H * P["narice"], 0.016 * H * P["narice"], sy=0.55, su=su, segno=-1))
    bo = T_(0.99, -0.20)
    sub.append(Prim("muso", T_(0.62, -0.24), bo, 0.004 * H, sy=1.0, su=su, segno=-1))
    for sy in (1, -1):
        sub.append(Prim("muso", T_(0.62, -0.24, 0.0), T_(0.98, -0.20, 0.30 * sy * ml), 0.004 * H, segno=-1))
    return sub, (su, lat)


def campo(prims, subs, passo, margine=0.04, pelle_m=0.0):
    """Campo di distanza su una griglia regolare; ritorna griglia, origine, etichette (indice della primitiva più vicina)."""
    margine = max(margine, max((p.k or 0.04) for p in prims) * 1.2)   # con raccordi larghi la griglia tagliava la pelle (buco sul dorso)
    lo = np.min([p.lo for p in prims], 0) - margine; hi = np.max([p.hi for p in prims], 0) + margine
    n = np.ceil((hi - lo) / passo).astype(int) + 1
    xs = [lo[i] + np.arange(n[i]) * passo for i in range(3)]
    G = np.stack(np.meshgrid(*xs, indexing="ij"), -1)
    F = np.full(tuple(n), 1e3, np.float32); Dmin = np.full(tuple(n), 1e3, np.float32); Lab = np.zeros(tuple(n), np.int16)
    for i, p in enumerate(prims):
        k = p.k or 0.04
        i0 = np.maximum(((p.lo - k - lo) / passo).astype(int), 0); i1 = np.minimum(((p.hi + k - lo) / passo).astype(int) + 2, n)
        sl = tuple(slice(i0[j], i1[j]) for j in range(3))
        Pq = G[sl].reshape(-1, 3); d = p.sdf(Pq).reshape(G[sl].shape[:3]).astype(np.float32)
        F[sl] = smin(F[sl], d, k)
        m = d < Dmin[sl]; Dmin[sl] = np.where(m, d, Dmin[sl]); Lab[sl] = np.where(m, i, Lab[sl])
    for p in subs:
        i0 = np.maximum(((p.lo - 0.02 - lo) / passo).astype(int), 0); i1 = np.minimum(((p.hi + 0.02 - lo) / passo).astype(int) + 2, n)
        sl = tuple(slice(i0[j], i1[j]) for j in range(3))
        Pq = G[sl].reshape(-1, 3); d = p.sdf(Pq).reshape(G[sl].shape[:3]).astype(np.float32)
        F[sl] = smax_sub(F[sl], d, getattr(p, "k_sub", 0.006))   # raccordo del taglio: 6 mm vanno bene per un bue, non per un pulcino (k_sub)
    if pelle_m > 0:      # pelle e grasso sotto la pelle: ammorbidiscono i solchi fra i muscoli
        from scipy.ndimage import gaussian_filter
        F = np.minimum(F, gaussian_filter(F, pelle_m / passo))   # riempie i solchi, non assottiglia le parti sottili
    return F, lo, Lab
