# Frutteto e vigna a regole (25/12), pezzo della libreria di regole. Thread «Creare alberi e cespugli del villaggio» (gruppo G6).
# Variabili dalla scheda ricerca-reale/schede-variabili/frutteto.json (tipo, stagione, sesto, cura, segni, recinto); numeri in
# regole/frutteto.json. Pezzo composto: alberi da frutto da albero.py, erba da prato.py, siepe da cespuglio.py, muretto da
# muro.py; qui si fanno viti (fusto, tralci, foglie palmate, grappoli), pali, pergola, staccionata, scala a pioli, ceste,
# frutti caduti, fascine di potatura e arnie di paglia a cupola.
# Fonti canoniche: Tacuinum sanitatis (raccolta delle mele, pergole), Très Riches Heures (vendemmia, potatura),
# Pietro de' Crescenzi, Ruralia commoda (sesti, vite a palo e a pergola).
# Uso: python3 frutteto.py SEME CARTELLA   (SCHEDE='{"tipo":"vigna_a_pali","stagione":"raccolta"}') -> CARTELLA/frutteto.blend + frutteto.json
# Per le scene: costruisci(posizione, seme, scelte, racc, contesto).
import os, sys, json
import numpy as np
QUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, QUI)
from regole import Regole, RICERCA
import vegetali as vg

PEZZO = "frutteto"

def _norm(v): return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)

def scegli(R, sv, forzate, scale):
    s = {}
    def una(nome, sez, vid, escludi=(), ammessi=None):
        if nome in forzate: return forzate[nome]
        return vg.estrai(R.caso("var:" + nome), vg.pesi_variabile(vg.variabile(sv, sez, vid), scale), ammessi=ammessi, escludi=tuple(escludi))
    def insieme(nome, sez, vid, nessuno, escludi=()):
        if nome in forzate: v = forzate[nome]; return [x for x in (v if isinstance(v, list) else [v]) if x != nessuno]
        r = R.caso("var:" + nome); out = []
        for x in vg.variabile(sv, sez, vid)["valori"]:
            if x["id"] != nessuno and x["id"] not in escludi and r.random() < x["frequenza"] * 1.3: out.append(x["id"])
        return out[:3]
    s["tipo"] = una("tipo", "forma_base", "tipo")
    s["stagione"] = una("stagione", "forma_base", "stagione")
    s["sesto"] = una("sesto", "struttura", "sesto", ammessi=(["in_filari"] if s["tipo"] in ("vigna_a_pali", "pergola_di_vite") else None))
    s["cura"] = una("cura", "struttura", "cura")
    es = []
    if s["stagione"] in ("fioritura", "spoglio_e_potatura"): es += ["scala_appoggiata", "ceste_di_frutta", "frutti_caduti"]
    if s["stagione"] != "spoglio_e_potatura": es += ["legna_di_potatura"]
    if s["stagione"] == "frutti_verdi": es += ["ceste_di_frutta"]
    if s["cura"] == "inselvatichito": es += ["scala_appoggiata", "ceste_di_frutta", "arnie_di_paglia", "legna_di_potatura"]
    s["segni"] = insieme("segni", "sopra_addosso", "segni", "niente", escludi=tuple(es))
    s["recinto"] = una("recinto", "attorno", "recinto", escludi=(("nessuno",) if s["tipo"] == "orto_frutteto_recintato" else ()))
    return s

class Pezzi:
    def __init__(self): self.d = {}
    def add(self, mat, V, F, C):
        L = self.d.setdefault(mat, [[], [], [], 0]); L[0].append(np.asarray(V, float)); L[1].append(np.asarray(F, int) + L[3]); L[2].append(np.asarray(C, float)); L[3] += len(V)
    def versa(self, racc, T):
        for m, (V, F, C, _) in self.d.items():
            if V: racc.aggiungi(m, T(np.vstack(V)), np.vstack(F), np.vstack(C))

def _sfera(centri, raggi, sudd=1):
    import trimesh
    ic = trimesh.creation.icosphere(subdivisions=sudd); v0 = np.array(ic.vertices); f0 = np.array(ic.faces)
    n = len(centri); raggi = np.asarray(raggi, float).reshape(n, -1)
    if raggi.shape[1] == 1: raggi = np.repeat(raggi, 3, 1)
    V = (np.asarray(centri)[:, None, :] + v0[None] * raggi[:, None, :]).reshape(-1, 3)
    F = (np.arange(n)[:, None, None] * len(v0) + f0[None]).reshape(-1, 3); return V, F

def _tubo(pz, mat, P, r, col, lati=6, rng=None, var=0.15):
    """Tubo a vertici colorati lungo i punti P (raggi r): legni, pali, tralci, paglia."""
    P = np.asarray(P, float); r = np.broadcast_to(np.asarray(r, float), (len(P),))
    T = np.gradient(P, axis=0); T = _norm(T); ref = np.where(np.abs(T[:, 2:3]) < 0.9, [[0, 0, 1.0]], [[1.0, 0, 0]])
    N1 = _norm(np.cross(T, ref)); N2 = np.cross(T, N1); a = np.linspace(0, 2 * np.pi, lati, endpoint=False)
    V = (P[:, None, :] + (N1[:, None, :] * np.cos(a)[None, :, None] + N2[:, None, :] * np.sin(a)[None, :, None]) * r[:, None, None]).reshape(-1, 3)
    F = []
    for i in range(len(P) - 1):
        for j in range(lati):
            a0, a1 = i * lati + j, i * lati + (j + 1) % lati; F += [(a0, a1, a1 + lati), (a0, a1 + lati, a0 + lati)]
    c = np.tile(np.asarray(col, float), (len(V), 1))
    if rng is not None: c = c * (1 - var + 2 * var * rng.random((len(V), 1)))
    pz.add(mat, V, F, c)

def _scatola(pz, mat, c, ax, dims, col):
    """Asse/trave: centro c, assi (3×3 righe), mezze misure dims."""
    s = np.array([[-1, -1, -1], [1, -1, -1], [1, 1, -1], [-1, 1, -1], [-1, -1, 1], [1, -1, 1], [1, 1, 1], [-1, 1, 1]], float) * dims
    V = c + s @ np.asarray(ax)
    F = [(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)]
    pz.add(mat, V, F, np.tile(col, (8, 1)))

def _legno_grezzo(pz, a, b, r, col, rng, mosso=0.02, flette=0.0, n=7, lati=6):
    """Pertica o trave di legno tondo grezzo fra a e b: asse mosso, freccia verso il basso, raggio che varia, colore per pezzo."""
    t = np.linspace(0, 1, n)[:, None]; P = a + (b - a) * t
    P = P + np.r_[0, 0, 0][None] + np.c_[rng.normal(0, mosso, (n, 2)) * np.sin(np.pi * t), np.zeros((n, 1))]
    P[:, 2] -= flette * np.sin(np.pi * t[:, 0])
    rr = r * (1.08 - 0.16 * t[:, 0]) * rng.uniform(0.92, 1.08, n)
    _tubo(pz, "corteccia", P, rr, np.asarray(col) * rng.uniform(0.82, 1.12), lati, rng, 0.22)

def _palo(pz, base, h, r, col, rng, piega=0.03):
    t = np.linspace(0, 1, 5); P = base + np.c_[rng.normal(0, piega, 2)[None] * t[:, None] * h, t * h]
    _tubo(pz, "legno_lavorato", P, r * (1 - 0.2 * t), col, 5, rng, 0.12)
    return P[-1]

# ------------------------------------------------------------------------------------------------ vite
def _vite(pz, base, D, s, rng, sostegno="palo", tetto_z=None, dir_filare=np.array([1.0, 0, 0])):
    VT = D["vite"]; cv = VT["colori"]; stg = s["stagione"]; mis = {"foglie": 0, "grappoli": 0}
    trasc = s["cura"] != "curato_e_potato"
    hf = rng.uniform(*VT["fusto_m"]); rf = rng.uniform(*VT["fusto_r_m"])
    t = np.linspace(0, 1, 9); g = np.cumsum(rng.normal(0, 1, (9, 2)), 0) * 0.025
    P = base + np.c_[g, t * hf]                                         # fusto contorto, più grosso al piede
    _tubo(pz, "corteccia", P, rf * (1.25 - 0.4 * t), cv["legno"], 7, rng, 0.2)
    palo_top = None
    if sostegno == "palo":                                              # palo secco spaccato: quattro lati, storto, grigio di sole
        hp = rng.uniform(*VT["palo_m"]); pb = base + [0.07, 0.03, 0]; tp = np.linspace(0, 1, 4)
        Pp = pb + np.c_[rng.normal(0, 0.03, 2)[None] * tp[:, None] * hp, tp * hp]
        _tubo(pz, "legno_lavorato", Pp, rng.uniform(*VT["palo_r_m"]) * (1 - 0.15 * tp), np.array(D["colori"]["palo"]) * rng.uniform(0.8, 1.15), 4, rng, 0.18)
        palo_top = Pp[-1]
    top = P[-1]
    if sostegno == "pergola" and tetto_z is not None:                  # il fusto sale attorcigliato al palo fino in cima
        tz = np.linspace(0, 1, 30); ang = tz * rng.uniform(2.5, 4.5) * np.pi + rng.uniform(0, 6.28)
        S = base + np.c_[np.cos(ang) * 0.07, np.sin(ang) * 0.07, hf + tz * (tetto_z - hf - 0.05)] - [0, 0, 0]
        S[:, :2] += (P[-1, :2] - base[:2])
        _tubo(pz, "corteccia", np.r_[P[-1:], S], np.r_[rf * 0.85, rf * (0.85 - 0.35 * tz)], cv["legno"], 6, rng, 0.2); top = S[-1]
    ntr = (int(rng.integers(*VT["tralci"])) + (2 if trasc else 0)) * (2 if sostegno == "pergola" else 1)
    sp = lambda: VT["tralcio_m"][0] + rng.random() * (VT["tralcio_m"][1] - VT["tralcio_m"][0])
    foglie_si = stg != "spoglio_e_potatura"
    palv = cv["foglie"].get(stg, cv["foglie"]["raccolta"]); palv = [palv] if not isinstance(palv[0], list) else palv
    tinta_vite = np.array(palv[int(rng.integers(len(palv)))])            # ogni ceppo vira d'autunno a modo suo
    for k in range(ntr):
        L = sp() * (1.3 if trasc else 1.0)
        if stg == "spoglio_e_potatura" and not trasc: L *= 0.2                 # potata: speroni corti
        a = rng.uniform(0, 2 * np.pi)
        if sostegno == "pergola" and tetto_z is not None:
            # dal capo a frutto sul tetto della pergola i tralci corrono sopra le pertiche, a ventaglio, ondeggiando e un po' ricadenti
            d = _norm(np.r_[np.cos(a), np.sin(a) * 0.7, 0]); tt = np.linspace(0, 1, 9)
            Q = top + d[None] * L * 1.7 * tt[:, None]; Q[:, :2] += np.cumsum(rng.normal(0, 0.05, (9, 2)), 0)
            Q[:, 2] = tetto_z + 0.03 + 0.04 * np.sin(tt * 9 + a)
            if rng.random() < 0.3 * (2 if trasc else 1): Q[-3:, 2] -= np.array([0.1, 0.3, 0.55]) * L      # punta che ricade dal bordo
        elif palo_top is not None and stg != "spoglio_e_potatura":
            # legato al palo fino in cima, poi ricade verso fuori (vite a palo: il fascio di tralci sopra la legatura)
            zl = rng.uniform(0.7, 0.95) * palo_top[2]; lega = np.array([palo_top[0], palo_top[1], zl]) + rng.normal(0, 0.03, 3) * [1, 1, 0]
            su = np.linspace(top, lega, 4); d = _norm(np.r_[np.cos(a), np.sin(a), 0.5]); tt = np.linspace(0, 1, 7)[1:]
            giu = lega + d[None] * L * tt[:, None]; giu[:, 2] -= L * 0.7 * tt ** 1.6
            Q = np.r_[su, giu]; Q[:, :2] += np.cumsum(rng.normal(0, 0.012, (len(Q), 2)), 0)
        else:
            d = _norm(np.r_[np.cos(a) * 0.6, np.sin(a) * 0.6, 1.0])
            tt = np.linspace(0, 1, 8); Q = top + d[None] * L * tt[:, None]
            Q[:, 2] -= (L * 0.45 * tt ** 2) * (0.6 if sostegno == "palo" else 1.0)   # il tralcio si piega sotto il peso
            Q[:, :2] += np.cumsum(rng.normal(0, 0.02, (8, 2)), 0)
        _tubo(pz, "rametti", Q, np.linspace(0.009, 0.004, len(Q)), cv["tralcio"], 5, rng, 0.15)
        if foglie_si:                                                   # foglie palmate alterne lungo il tralcio
            sl = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; Lt = sl[-1]
            for u in np.arange(rng.uniform(0.05, 0.12), Lt, VT["passo_foglie_m"]):
                i = min(int(np.searchsorted(sl, u)), len(Q) - 1); p = Q[i]; dd = _norm(Q[min(i + 1, len(Q) - 1)] - Q[max(i - 1, 0)])
                lat = _norm(np.cross(dd, [0, 0, 1.0])) * (1 if int(u / VT["passo_foglie_m"]) % 2 else -1)
                Lf = rng.uniform(*VT["foglia_m"]) * (0.6 if stg == "fioritura" else 1.0)
                ax = _norm(lat * 0.7 + np.array([0, 0, -0.35]) + rng.normal(0, 0.2, 3)); nn = _norm(np.array([0, 0, 1.0]) + rng.normal(0, 0.35, 3) - ax * 0.3)
                c = (tinta_vite if rng.random() < 0.8 else np.array(palv[int(rng.integers(len(palv)))])) * rng.uniform(0.8, 1.15)
                V, F, C = vg.foglie((p + lat * 0.02)[None], nn[None], ax[None], np.array([Lf]), D["sagoma_vite"], 0.18, c[None], rng)
                pz.add("foglie", V, F, C); mis["foglie"] += 1
                if rng.random() < VT["femminelle"] * (0.4 if stg == "fioritura" else 1.0):     # femminella: getto laterale con 2-4 foglie più piccole
                    f0 = p; f1 = p + _norm(lat + dd * 0.5 + [0, 0, 0.3]) * rng.uniform(0.1, 0.22); _tubo(pz, "rametti", np.array([f0, f1]), [0.003, 0.002], cv["tralcio"], 3)
                    for j in range(int(rng.integers(2, 5))):
                        q_ = f0 + (f1 - f0) * rng.uniform(0.3, 1.0); ax2 = _norm(rng.normal(0, 1, 3) + [0, 0, -0.3]); nn2 = _norm(np.array([0, 0, 1.0]) + rng.normal(0, 0.4, 3))
                        V, F, C = vg.foglie(q_[None], nn2[None], ax2[None], np.array([Lf * rng.uniform(0.5, 0.75)]), D["sagoma_vite"], 0.18, (c * rng.uniform(0.9, 1.15))[None], rng)
                        pz.add("foglie", V, F, C); mis["foglie"] += 1
        if stg in ("frutti_verdi", "raccolta") and k < int(rng.integers(*VT["grappoli"])) + 1:     # grappolo pendente
            p = Q[int(len(Q) * rng.uniform(0.2, 0.5))]; na = int(rng.integers(*VT["acini"])); ra = rng.uniform(*VT["acino_m"]) * (0.75 if stg == "frutti_verdi" else 1.0)
            Lg = ra * 17; zz = rng.uniform(0, 1, na) ** 0.8; rr = (1 - zz) * Lg * 0.35 * np.sqrt(rng.random(na)); aa = rng.uniform(0, 6.28, na)
            cen = p + np.c_[rr * np.cos(aa), rr * np.sin(aa), -0.03 - zz * Lg]
            V, F = _sfera(cen, np.full(na, ra), 0); pal = cv["uva"][stg]; c0 = np.array(pal[int(rng.integers(len(pal)))])
            pz.add("bacche", V, F, np.repeat(c0 * rng.uniform(0.85, 1.12, (na, 1)), len(V) // na, 0))
            _tubo(pz, "rametti", np.array([p, p - [0, 0, 0.035]]), [0.003, 0.002], [0.35, 0.4, 0.2], 3); mis["grappoli"] += 1
    return mis

# ------------------------------------------------------------------------------------------------ oggetti
def _scala(pz, piede, testa, D, rng):
    SC = D["scala"]; d = testa - piede; L = np.linalg.norm(d); u = d / L; lat = _norm(np.cross(u, [0, 0, 1.0])); w = rng.uniform(*SC["larga_m"]) / 2
    col = np.array(D["colori"]["staccionata"]) * rng.uniform(0.9, 1.1)
    for sg in (-1, 1): _tubo(pz, "legno_lavorato", np.array([piede + lat * w * sg * 1.1, testa + lat * w * sg * 0.85]), [0.028, 0.022], col, 6, rng)
    for x in np.arange(0.25, L - 0.1, SC["pioli_m"]):
        c = piede + u * x; ww = w * (1.1 - 0.25 * x / L); _tubo(pz, "legno_lavorato", np.array([c - lat * ww, c + lat * ww]), 0.014, col * 0.95, 5, rng)

def _cesta(pz, c, D, rng, frutti_col=None, piena=True):
    CS = D["cesta"]; R_ = rng.uniform(*CS["diam_m"]) / 2; H = rng.uniform(*CS["alta_m"]); col = np.array(D["colori"]["vimini"])
    n = 22
    for j in range(n):                                                  # montanti
        a = j / n * 2 * np.pi; _tubo(pz, "legno_lavorato", np.array([c + [np.cos(a) * R_ * 0.8, np.sin(a) * R_ * 0.8, 0.01], c + [np.cos(a) * R_, np.sin(a) * R_, H]]), 0.005, col * 0.85, 3)
    for z in np.arange(0.02, H, 0.022):                                 # intreccio: anelli che si alternano dentro e fuori
        rr = R_ * (0.8 + 0.2 * z / H); a = np.linspace(0, 2 * np.pi, 45); off = 0.004 * np.sin(a * n / 2 + z * 300)
        P = c + np.c_[np.cos(a) * (rr + off), np.sin(a) * (rr + off), np.full(45, z)]
        _tubo(pz, "legno_lavorato", P, 0.0075, col * rng.uniform(0.9, 1.1), 4)
    a = np.linspace(0, 2 * np.pi, 45); _tubo(pz, "legno_lavorato", c + np.c_[np.cos(a) * R_, np.sin(a) * R_, np.full(45, H)], 0.013, col * 0.8, 5)
    if piena and frutti_col is not None:
        nf = 18; d = rng.uniform(*D["frutti"]["d_m"]); aa = rng.uniform(0, 6.28, nf); rr = np.sqrt(rng.random(nf)) * R_ * 0.8
        cen = c + np.c_[rr * np.cos(aa), rr * np.sin(aa), H - d * 0.2 + rng.uniform(0, d * 0.6, nf) * (1 - rr / R_)]
        V, F = _sfera(cen, np.full(nf, d / 2), 1); C = np.repeat(np.array(frutti_col)[rng.integers(len(frutti_col), size=nf)] * rng.uniform(0.85, 1.1, (nf, 1)), len(V) // nf, 0)
        pz.add("frutti", V, F, C)

def _arnia(pz, c, D, rng):
    """Arnia a cupola di paglia (skep): cordoni di paglia cuciti a spirale, porticina in basso, su una panca col tettuccio."""
    AR = D["arnia"]; R_ = rng.uniform(*AR["diam_m"]) / 2; H = rng.uniform(*AR["alta_m"]); col = np.array(D["colori"]["paglia"])
    na = AR["anelli"]
    for k in range(na):
        t = k / na; z = H * np.sin(t * np.pi / 2) ** 0.9; rr = R_ * np.cos(t * np.pi / 2) ** 0.7 + 0.01
        a = np.linspace(0, 2 * np.pi, 40); P = c + np.c_[np.cos(a) * rr, np.sin(a) * rr, np.full(40, z + 0.02)]
        if k == 0: P = P[4:]                                            # porticina d'ingresso
        _tubo(pz, "legno_lavorato", P, H / na * 0.62, col * rng.uniform(0.85, 1.08), 6, rng, 0.1)
        for j in range(0, 40, 5):                                       # cuciture di rovo scure
            if k < na - 1: _tubo(pz, "legno_lavorato", np.array([P[min(j, len(P) - 1)] + [0, 0, -0.01], P[min(j, len(P) - 1)] + [0, 0, 0.03]]), 0.004, col * 0.55, 3)
    Vc, Fc = _sfera((c + [0, 0, H + 0.01])[None], np.array([[R_ * 0.35, R_ * 0.35, R_ * 0.25]]), 1); pz.add("legno_lavorato", Vc, Fc, np.tile(col * 0.9, (len(Vc), 1)))

def _panca_arnie(pz, c, L, D, rng):
    h = rng.uniform(*D["arnia"]["panca_m"]); col = np.array(D["colori"]["staccionata"])
    _scatola(pz, "legno_lavorato", c + [0, 0, h], np.eye(3), [L / 2, 0.22, 0.025], col)
    for sx in (-1, 1):
        for sy in (-1, 1): _palo(pz, c + [sx * (L / 2 - 0.08), sy * 0.15, 0], h, 0.03, col * 0.9, rng, 0.0)
    return c + [0, 0, h + 0.025]

# ------------------------------------------------------------------------------------------------ pezzo
def crea(R, s, racc, ox=0.0, oy=0.0, ground=True, rot_z=0.0):
    import albero, prato, cespuglio
    prato.PASSO_SCALA = 2.0; prato.CARTE_SCALA = 0.55; prato.FIORI_SCALA = 0.2; cespuglio.DETTAGLIO = 0.3        # un lotto di 100-200 m²: terreno a maglia da 8 cm, siepi con meno fiori
    D = R.dati; rg = R.caso("misure"); rng = R.caso("forma"); mis = {}
    c_, s_ = np.cos(rot_z), np.sin(rot_z); M = np.array([[c_, -s_, 0], [s_, c_, 0], [0, 0, 1]])
    T = lambda V: np.asarray(V, float) @ M.T + [ox, oy, 0]
    vigna = s["tipo"] in ("vigna_a_pali", "pergola_di_vite")
    L = rg.uniform(*D["lato_m"]["vigna" if vigna else "frutteto"]); Lx, Ly = L, L * rg.uniform(0.8, 1.0); mis["lato_m"] = [round(Lx, 1), round(Ly, 1)]
    stg_scena = D["stagione_scena"][s["stagione"]]
    pz = Pezzi()
    # ---- erba sotto (prato.py): falciata se curato, alta se trascurato, calpestata fra i filari
    tipo_erba = D["erba"]["vigna" if vigna else s["cura"]]
    if s["cura"] != "curato_e_potato" and vigna: tipo_erba = "erba_alta"
    sc_prato = {"tipo": tipo_erba, "posto": "prato_aperto", "segni": ["foglie_cadute"] if s["stagione"] in ("raccolta", "spoglio_e_potatura") else [],
                "fiori": "nessuno" if s["stagione"] == "spoglio_e_potatura" else ("margherite_e_trifoglio" if s["stagione"] == "fioritura" else "nessuno")}
    if tipo_erba == "prato_falciato" and s["stagione"] == "spoglio_e_potatura": sc_prato["tipo"] = "prato_rasato_dal_pascolo"
    _, sp_, mp_ = prato.costruisci((ox, oy), (Lx, Ly), int(rg.integers(1e6)), sc_prato, stg_scena, racc, terreno=ground, rot_z=rot_z)
    mis["erba"] = sp_["tipo"]
    # ---- posizioni (sesto)
    alberi_pos = []
    if vigna:
        passo = rg.uniform(*D["sesto_vite_m"]); fil = rg.uniform(*D["filari_vite_m"])
        ys = np.arange(-Ly / 2 + fil * 0.6, Ly / 2 - fil * 0.4, fil); xs = np.arange(-Lx / 2 + passo * 0.7, Lx / 2 - passo * 0.4, passo)
        mv = {"foglie": 0, "grappoli": 0}; nv = 0
        if s["tipo"] == "pergola_di_vite":
            PG = D["pergola"]; hz = rg.uniform(*PG["alto_m"]); pp = rg.uniform(*PG["passo_pali_m"]); col = np.array(D["colori"]["palo"])
            xp = np.arange(-Lx / 2 + 0.5, Lx / 2 - 0.3, pp)
            colc = np.array(D["colori"]["castagno"]); cima = {}
            for y in ys:                                                # pali di castagno grezzi, ognuno storto e alto a modo suo
                for x in xp:
                    pt = _palo(pz, np.array([x + rng.normal(0, 0.05), y + rng.normal(0, 0.05), 0]), hz + rng.normal(0, 0.04), rng.uniform(0.04, 0.06), colc * rng.uniform(0.8, 1.15), rng, 0.025)
                    cima[(round(x, 2), round(y, 2))] = pt
                for x0, x1 in zip(xp[:-1], xp[1:]):                     # trave lungo il filare, da palo a palo, che flette
                    a = cima[(round(x0, 2), round(y, 2))]; b = cima[(round(x1, 2), round(y, 2))]
                    _legno_grezzo(pz, a + [-0.15, 0, -0.04], b + [0.15, 0, -0.04], rng.uniform(0.03, 0.042), colc, rng, 0.015, rng.uniform(0.01, 0.035))
            for x in xp:                                                # traverse sopra le travi
                _legno_grezzo(pz, np.array([x + rng.normal(0, 0.08), ys[0] - 0.35, hz + 0.02]), np.array([x + rng.normal(0, 0.08), ys[-1] + 0.35, hz + 0.02]), rng.uniform(0.022, 0.032), colc, rng, 0.03, 0.02, 9)
            yy = ys[0] - 0.2
            while yy < ys[-1] + 0.2:                                    # pertiche sottili, a passo irregolare e un po' di sbieco
                y0 = yy + rng.normal(0, 0.06); y1 = yy + rng.normal(0, 0.12)
                _legno_grezzo(pz, np.array([xp[0] - 0.3 * rng.random(), y0, hz + 0.06]), np.array([xp[-1] + 0.3 * rng.random(), y1, hz + 0.06]), rng.uniform(0.009, 0.016), colc * 1.05, rng, 0.04, 0.015, 9, 5)
                if s["cura"] == "inselvatichito" and rng.random() < 0.3:                 # pertica spezzata che pende
                    m = np.array([rng.uniform(xp[0], xp[-1]), y0, hz + 0.06]); _legno_grezzo(pz, m, m + [0.6, 0.1, -0.7], 0.012, colc, rng, 0.02)
                yy += rng.uniform(0.35, 0.6)
            for y in ys:
                for x in xp[:-1] + pp / 2:
                    m_ = _vite(pz, np.array([x - pp / 2 + 0.12, y + 0.1, 0]), D, s, rng, "pergola", hz + 0.1); mv = {k: mv[k] + m_[k] for k in mv}; nv += 1
            mis["pergola"] = {"alta_m": round(hz, 2), "pali": int(len(xp) * len(ys))}
        else:
            for y in ys:
                for x in xs:
                    if s["cura"] == "inselvatichito" and rng.random() < 0.25: continue          # ceppi morti mancanti
                    m_ = _vite(pz, np.array([x + rng.normal(0, 0.06), y + rng.normal(0, 0.05), 0]), D, s, rng, "palo"); mv = {k: mv[k] + m_[k] for k in mv}; nv += 1
        mis["viti"] = nv; mis.update({"foglie_di_vite": mv["foglie"], "grappoli": mv["grappoli"]})
        if rng.random() < 0.5 and not s["tipo"] == "pergola_di_vite": alberi_pos.append(np.array([Lx / 2 - 0.8, ys[0], 0]))     # un albero a capo filare
    else:
        sesto = rg.uniform(*D["sesto_alberi_m"])
        if s["sesto"] == "sparso":
            for _ in range(60):
                p = np.array([rg.uniform(-Lx / 2 + 1.5, Lx / 2 - 1.5), rg.uniform(-Ly / 2 + 1.5, Ly / 2 - 1.5), 0])
                if all(np.linalg.norm(p - q) > sesto * 0.85 for q in alberi_pos): alberi_pos.append(p)
        else:
            ys = np.arange(-Ly / 2 + sesto * 0.5, Ly / 2 - sesto * 0.3, sesto * (0.87 if s["sesto"] == "a_quinconce" else 1.0))
            for i, y in enumerate(ys):
                off = sesto / 2 if (s["sesto"] == "a_quinconce" and i % 2) else 0
                for x in np.arange(-Lx / 2 + sesto * 0.5 + off, Lx / 2 - sesto * 0.3, sesto): alberi_pos.append(np.array([x + rng.normal(0, 0.15), y + rng.normal(0, 0.15), 0]))
        if s["cura"] == "inselvatichito" and len(alberi_pos) > 3: alberi_pos.pop(int(rng.integers(len(alberi_pos))))
    # ---- alberi da frutto (albero.py)
    stg_alb = {"fioritura": "primavera", "frutti_verdi": "estate", "raccolta": "estate", "spoglio_e_potatura": "inverno"}[s["stagione"]]
    specie_fr = []; sc_base = {"portamento": "potato_da_frutto" if s["cura"] == "curato_e_potato" else ("isolato" if s["cura"] == "trascurato" else "di_margine")}
    for i, p in enumerate(alberi_pos):
        sc = dict(sc_base); sc["età"] = "giovane" if rng.random() < 0.2 else ("vecchio" if rng.random() < 0.35 else "adulto")
        sc["addosso"] = ["frutti"] if s["stagione"] in ("frutti_verdi", "raccolta") else []
        if s["cura"] == "inselvatichito" and i == 0: sc["portamento"] = "caduto_o_ceppo"
        sc["al_piede"] = []; sc["dettagli"] = ["cicatrici_di_potatura"] if s["cura"] == "curato_e_potato" else (["ramo_spezzato"] if rng.random() < 0.5 else [])
        alt_sp = "melo_pero_o_noce"
        _, sa, ma = albero.costruisci(alt_sp, (ox + (M @ p)[0], oy + (M @ p)[1]), int(rg.integers(1e6)), sc, stg_alb, racc,
                                     scala_dettaglio=D["dettaglio_alberi"], rot_z=float(rng.uniform(0, 6.28)), terreno=False)
        specie_fr.append(ma.get("frutto", ma.get("specie_frutto", "melo")))
    mis["alberi"] = len(alberi_pos)
    fr_col = D["frutti"]["melo"] if s["tipo"] != "frutteto_misto_con_noci" else D["frutti"]["melo"] + D["frutti"]["noce"]
    # ---- segni
    ancora = alberi_pos[0] if alberi_pos else np.array([0, 0, 0])
    if "scala_appoggiata" in s["segni"]:
        sc_ = D["scala"]; h = rg.uniform(*sc_["alta_m"]); a = rng.uniform(0, 6.28); dir_ = np.array([np.cos(a), np.sin(a), 0])
        testa = ancora + [0, 0, h * 0.94] + dir_ * 0.3; piede = ancora + dir_ * (h * 0.34 + 0.3); _scala(pz, piede, testa, D, rng); mis["scala"] = round(h, 1)
    if "ceste_di_frutta" in s["segni"]:
        nc = int(rng.integers(2, 5)) if not vigna else int(rng.integers(2, 4))
        uva = [D["vite"]["colori"]["uva"]["raccolta"][0]] * 3
        for k in range(nc):
            a = rng.uniform(0, 6.28); c = ancora + np.array([np.cos(a), np.sin(a), 0]) * rng.uniform(1.2, 2.2)
            if vigna: c = np.array([rg.uniform(-Lx * 0.3, Lx * 0.3), rg.uniform(-Ly * 0.3, Ly * 0.3), 0])
            _cesta(pz, c + [0, 0, 0.01], D, rng, uva if vigna else fr_col, piena=rng.random() < 0.8)
        mis["ceste"] = nc
    if "frutti_caduti" in s["segni"] and alberi_pos:
        cen = []
        for p in alberi_pos:
            k = int(rng.integers(6, 20)); aa = rng.uniform(0, 6.28, k); rr = rng.uniform(0.3, 2.5, k)
            cen += list(p + np.c_[np.cos(aa) * rr, np.sin(aa) * rr, np.full(k, 0.03)])
        cen = np.array(cen); d = rng.uniform(*D["frutti"]["d_m"]); V, F = _sfera(cen, np.full(len(cen), d / 2) * rng.uniform(0.85, 1.1), 1)
        C = np.repeat(np.array(fr_col)[rng.integers(len(fr_col), size=len(cen))] * rng.uniform(0.6, 1.0, (len(cen), 1)), len(V) // len(cen), 0)
        marci = rng.random(len(cen)) < 0.3; C = C.reshape(len(cen), -1, 3); C[marci] = C[marci] * 0.45 + np.array([0.12, 0.08, 0.04]); pz.add("frutti", V, F, C.reshape(-1, 3))
        mis["frutti_caduti"] = int(len(cen))
    if "legna_di_potatura" in s["segni"]:                               # fascine legate e rami potati sparsi
        col = np.array(D["colori"]["potatura"]); nfa = int(rng.integers(2, 6))
        for k in range(nfa):
            c = np.array([rg.uniform(-Lx * 0.4, Lx * 0.4), rg.uniform(-Ly * 0.4, Ly * 0.4), 0.08]); a = rng.uniform(0, 3.14); u = np.array([np.cos(a), np.sin(a), 0]); Lf = rng.uniform(0.7, 1.1)
            for j in range(40):
                o = _norm(rng.normal(0, 1, 3)) * rng.uniform(0, 0.08) * [1, 1, 0.8]; uu = _norm(u + rng.normal(0, 0.06, 3))
                _tubo(pz, "rametti", np.array([c + o - uu * Lf / 2 * rng.uniform(0.8, 1.1), c + o * 0.6, c + o + uu * Lf / 2 * rng.uniform(0.8, 1.2)]), [0.006, 0.005, 0.003], col * rng.uniform(0.8, 1.15), 3)
            for sgn in (-0.2, 0.2):
                cc = c + u * Lf * sgn; aa = np.linspace(0, 6.28, 14); w_ = np.cross(u, [0, 0, 1.0])
                _tubo(pz, "corda", cc + np.outer(np.cos(aa), w_) * 0.1 + np.outer(np.sin(aa), [0, 0, 1]) * 0.09, 0.006, [0.45, 0.35, 0.2], 3)
        for k in range(int(rng.integers(10, 25))):
            c = np.array([rg.uniform(-Lx / 2, Lx / 2), rg.uniform(-Ly / 2, Ly / 2), 0.01]); u = _norm(np.r_[rng.normal(0, 1, 2), 0.05]); Lr = rng.uniform(0.3, 0.9)
            _tubo(pz, "rametti", np.array([c, c + u * Lr * 0.5 + [0, 0, 0.02], c + u * Lr]), [0.009, 0.006, 0.003], col, 3)
        mis["fascine"] = nfa
    if "arnie_di_paglia" in s["segni"]:
        c = np.array([rg.uniform(-Lx * 0.35, Lx * 0.35), Ly / 2 - 1.0, 0]); na_ = int(rng.integers(2, 5)); Lp = na_ * 0.55 + 0.2
        top = _panca_arnie(pz, c, Lp, D, rng)
        for k in range(na_): _arnia(pz, top + [-Lp / 2 + 0.38 + k * 0.55, 0, 0], D, rng)
        mis["arnie"] = na_
    if s["cura"] == "inselvatichito":                                   # rovi fra gli alberi (cespuglio.py)
        for k in range(int(rng.integers(2, 5))):
            p = np.array([rg.uniform(-Lx * 0.4, Lx * 0.4), rg.uniform(-Ly * 0.4, Ly * 0.4)])
            cespuglio.costruisci("rovo", tuple(T(np.r_[p, 0][None])[0][:2]), int(rg.integers(1e6)), {"dove": "margine_del_bosco", "addosso": []}, stg_scena, racc, terreno=False)
        mis["rovi"] = True
    # ---- recinto
    rc = s["recinto"]
    if rc == "staccionata":
        col = np.array(D["colori"]["staccionata"])
        lati = [((-Lx / 2, -Ly / 2), (Lx / 2, -Ly / 2)), ((Lx / 2, -Ly / 2), (Lx / 2, Ly / 2)), ((Lx / 2, Ly / 2), (-Lx / 2, Ly / 2)), ((-Lx / 2, Ly / 2), (-Lx / 2, -Ly / 2))]
        for (a, b) in lati:
            a = np.r_[a, 0]; b = np.r_[b, 0]; Ll = np.linalg.norm(b - a); n = max(2, int(Ll / 2.2) + 1)
            pts = [a + (b - a) * k / (n - 1) for k in range(n)]
            for p in pts: _palo(pz, p, rng.uniform(1.05, 1.25), 0.05, col, rng, 0.04)
            for z in (0.45, 0.95):
                for k in range(n - 1):
                    if s["cura"] == "inselvatichito" and rng.random() < 0.2: continue           # traverse cadute
                    _tubo(pz, "legno_lavorato", np.array([pts[k] + [0, 0, z + rng.normal(0, 0.03)], pts[k + 1] + [0, 0, z + rng.normal(0, 0.03)]]), 0.035, col * rng.uniform(0.85, 1.1), 5, rng)
        mis["recinto"] = "staccionata a due traverse"
    elif rc == "siepe_viva":
        k = 0
        for x in np.arange(-Lx / 2 + 0.6, Lx / 2, 2.1):
            cespuglio.crea_semplice(int(rg.integers(1e6)), racc, *T(np.array([[x, Ly / 2 + 0.3, 0]]))[0][:2], stg_scena); k += 1
        for y in np.arange(-Ly / 2 + 0.6, Ly / 2 - 0.5, 2.1):
            cespuglio.crea_semplice(int(rg.integers(1e6)), racc, *T(np.array([[-Lx / 2 - 0.3, y, 0]]))[0][:2], stg_scena); k += 1
        mis["recinto"] = f"siepe viva di {k} cespugli a nord e a ovest"
    elif rc == "muretto_a_secco" and ground:
        import muro as MU
        from scipy.ndimage import gaussian_filter as _gf
        pi = json.load(open(os.path.join(QUI, "..", "regole", "materiali", D["colori"]["muro_pietra"]))); pi = dict(pi); pi["malta"] = list(np.array(pi["tinte"][3]) * 0.32)
        Hw = rg.uniform(0.8, 1.2)
        for (lun, posa) in ((Lx, lambda U, Vv, dp: np.stack([U - Lx / 2, np.full(U.shape, Ly / 2 + 0.3) - dp, Vv], -1)),
                            (Ly, lambda U, Vv, dp: np.stack([np.full(U.shape, -Lx / 2 - 0.3) + dp, U - Ly / 2, Vv], -1))):
            PM = {"concio_h": rg.uniform(0.08, 0.14), "concio_w_su_h": rg.uniform(2.4, 3.6), "giunto_su_h": 0.18, "rilievo_su_h": 0.1, "pietra": pi}
            U, Vv, dep, cm = MU.faccia(lun, Hw, int(rg.integers(1e6)), PM, du=0.02, umido=0.25, corsi="filari")
            dep = _gf(dep, 0.8); cm = np.clip(cm, 0, 1) ** (1 / 2.2); nu, nv = U.shape; idx = np.arange(nu * nv).reshape(nu, nv)
            q = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
            Fm = np.r_[q[:, [0, 1, 2]], q[:, [0, 2, 3]]]
            racc.aggiungi("sassi", T(posa(U, Vv, dep).reshape(-1, 3)), Fm, cm.reshape(-1, 3))
        mis["recinto"] = f"muretto a secco alto {Hw:.1f} m a nord e a ovest"
    pz.versa(racc, T)
    return mis

def registro_variabili(s, D):
    G = D["variabili"]["gruppi"]; NC = D["variabili"]["non_costruibili"]
    return {k: {"variabile": G[k], "valore": s[k] if s[k] != [] else "niente", "stato": "costruito", "valori_non_costruibili": NC.get(k, [])} for k in G}

def costruisci(posizione=(0.0, 0.0), seme=1, scelte=None, racc=None, terreno=True, rot_z=0.0, contesto=None):
    """Per le scene: un frutteto o una vigna nella raccolta racc (scelte = valori della scheda). Ritorna (racc, scelte, misure)."""
    R = Regole(PEZZO, seme); sv = json.load(open(os.path.join(RICERCA, "schede-variabili", "frutteto.json"), encoding="utf-8"))
    s = scegli(R, sv, {k: v for k, v in (scelte or {}).items() if k in R.dati["variabili"]["gruppi"]}, contesto or {})
    racc = racc if racc is not None else vg.Raccolta()
    mis = crea(R, s, racc, float(posizione[0]), float(posizione[1]), ground=terreno, rot_z=rot_z)
    return racc, s, mis

if __name__ == "__main__":
    SEME, OUT = int(sys.argv[-2]), sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
    R = Regole(PEZZO, SEME)
    sv = json.load(open(os.path.join(RICERCA, "schede-variabili", "frutteto.json"), encoding="utf-8"))
    forzate = json.loads(os.environ.get("SCHEDE", "{}") or "{}"); scale = json.loads(os.environ.get("CONTESTO", "{}") or "{}")
    forzate = {k: v for k, v in forzate.items() if k in R.dati["variabili"]["gruppi"]}
    s = scegli(R, sv, forzate, scale)
    racc = vg.Raccolta()
    mis = crea(R, s, racc)
    vg.esporta(racc, os.path.join(OUT, "frutteto.blend"))
    tutto = racc.vertici(); lo = tutto.min(0); ing = tutto.max(0) - lo
    R.registro["scelte"].update({k: v for k, v in s.items() if not k.startswith("_")})
    R.registro["variabili"] = registro_variabili(s, R.dati); R.registro["misure"].update(mis)
    q = lambda v: (", ".join(v) if v else "niente").replace("_", " ") if isinstance(v, list) else str(v).replace("_", " ")
    righe = [f"{mis['lato_m'][0]:.0f} × {mis['lato_m'][1]:.0f} m · {q(s['stagione'])}",
             f"{q(s['tipo'])} · {q(s['sesto'])} · {q(s['cura'])}",
             f"segni: {q(s['segni'])} · recinto: {q(s['recinto'])}"]
    json.dump({"seme": SEME, "regole": R.registro, "righe_pezzo": righe, "ingombro_m": [round(float(x), 3) for x in ing],
               "triangoli": racc.triangoli(), "triangoli_per": racc.triangoli_per()}, open(os.path.join(OUT, "frutteto.json"), "w"), indent=1, ensure_ascii=False)
    print("FRUTTETO OK", [round(float(x), 2) for x in ing], s["tipo"], s["stagione"], s["sesto"], s["cura"], s["segni"], s["recinto"], racc.triangoli(), "triangoli")
