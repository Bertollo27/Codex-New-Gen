# Mulino del villaggio (edifici speciali, villaggio medievale, 25/12).
# Uso a sé:  python3 mulino.py SEME CARTELLA      (SCHEDE='{"tipo":"ruota_per_di_sopra","canale":"doccia_di_legno_su_cavalletti","lusso":0.3}')
#   -> CARTELLA/mulino.blend + mulino.json (registro: scelte, misure, variabili con stato, righe dell'etichetta, agganci)
# Struttura minima nel codice: forza (ruota verticale per di sotto, per di sopra, di petto; ruota orizzontale; pale a vento),
# corpo, acqua (gora, canale, doccia, paratoia), ciò che sta addosso e attorno. Frequenze, «sposta» e coerenze dalla scheda
# ricerca-reale/schede-variabili/mulino.json (Bourn, Nendrum, mulini dell'Appennino e del Veneto); numeri in regole/mulino.json.
# Riuso senza copiare: il corpo dei mulini ad acqua è una casa (casa.py, con le scelte fissate dal mulino); la casetta del
# ritrecine usa le pareti di edifici_speciali.py e il tetto di tetto.py; ruote, doccia, paratoia e mulino a vento sono fatti
# con l'accumulatore per materiale di annesso_geo.py (una maglia per materiale, trame in metri veri); acqua da geo_acque.py;
# alberi da albero.py, carro da carro.py, sacchi da sacco.py.
# Coordinate: corpo centrato nell'origine, colmo lungo x, la strada verso y < 0, l'acqua scorre verso +x; suolo a z = 0.
import math, os, sys, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import edifici_speciali as E
import annesso_geo as G
from muro import lin, smooth, vrum


# ============================================================================ pezzi di legno della ruota (accumulatore)
class Ruota:
    """Ruota verticale nel piano (f, z) con l'albero lungo «a»; s = distanza lungo l'albero dalla faccia verso il muro."""
    def __init__(self, L, C, a, f, R, b, seme):
        self.L, self.C, self.a, self.f, self.R, self.b = L, np.asarray(C, float), np.asarray(a, float), np.asarray(f, float), R, b
        self.z = np.array([0.0, 0.0, 1.0]); self.r = np.random.default_rng(seme); self.k = seme

    def p(self, r, th, s):
        """Punto a raggio r, angolo th (0 = verso f, π/2 = in alto), quota assiale s."""
        return self.C + r * (math.cos(th) * self.f + math.sin(th) * self.z) + s * self.a

    def radiale(self, th): return math.cos(th) * self.f + math.sin(th) * self.z

    def tangente(self, th): return -math.sin(th) * self.f + math.cos(th) * self.z

    def n(self): self.k += 1; return self.k

    def albero(self, s0, s1, ra, mat="albero", ferro="ferro"):
        P = np.array([self.C + s * self.a for s in np.linspace(s0, s1, 12)])
        G.estrudi(self.L, mat, P, G.tondo(ra, 8), su=self.z, uv0=(0.0, self.r.uniform(0, 2)))
        for s in (s0 + 0.25, -0.12, self.b + 0.12, s1 - 0.2):           # cerchiature di ferro
            if s0 < s < s1:
                Pq = np.array([self.C + (s + d) * self.a for d in (-0.035, 0.035)])
                G.estrudi(self.L, ferro, Pq, G.tondo(ra * 1.06 + 0.006, 16), su=self.z)

    def corona(self, s, r_in, r_out, spesso, nseg, mat):
        """Corona fatta di gavelli: nseg archi con il giunto visibile (3 mm) fra uno e l'altro, fissati con due caviglie."""
        rm = (r_in + r_out) / 2; h = r_out - r_in; g = 0.003 / rm; ph = self.r.uniform(0, 2 * math.pi)
        for i in range(nseg):
            t0 = ph + 2 * math.pi * i / nseg + g; t1 = ph + 2 * math.pi * (i + 1) / nseg - g
            P = np.array([self.p(rm, t, s) for t in np.linspace(t0, t1, 10)])
            G.estrudi(self.L, mat, P, G.rettangolo(spesso, h, 0.006), su=self.a, uv0=(self.r.uniform(0, 0.3), self.r.uniform(0, 2)))
            for tt in (t0 + 0.12 * (t1 - t0), t1 - 0.12 * (t1 - t0)):        # caviglie (teste di legno sulla faccia)
                c = self.p(rm, tt, s); n_ = self.a * (1 if s > self.b / 2 else -1)
                G.estrudi(self.L, "albero", np.array([c, c + n_ * (spesso / 2 + 0.012)]), G.tondo(0.014, 6), su=self.z)

    def raggi(self, s, n, r0, r1, larga, spessa, mat, braccia=False, ra=0.2):
        """Raggi a compasso (infilati nell'albero) o braccia a morsa (due coppie di travi parallele che stringono l'albero)."""
        ph = self.r.uniform(0, math.pi)
        if not braccia:
            for i in range(n):
                th = ph + 2 * math.pi * i / n
                G.asse(self.L, mat, self.p(r0, th, s), self.p(r1, th, s), larga, spessa, self.a, self.n(), smusso=0.008, storta=0.006)
        else:
            d = ra * 1.02 + larga / 2
            for k, th in enumerate((ph, ph + math.pi / 2)):
                for sg in (-1, 1):
                    c = self.C + s * self.a + sg * d * self.radiale(th + math.pi / 2)
                    half = math.sqrt(max(r1 ** 2 - d ** 2, 0.1))
                    G.asse(self.L, mat, c - half * self.radiale(th), c + half * self.radiale(th), larga, spessa * 0.9, self.a, self.n(), smusso=0.008)
                # zeppe fra braccia e albero
                for q in range(4):
                    c = self.p(ra * 1.0, th + q * math.pi / 2 + math.pi / 4, s)
                    G.asse(self.L, mat, c - self.a * spessa * 0.4, c + self.a * spessa * 0.4, 0.07, 0.05, self.radiale(th + q * math.pi / 2 + math.pi / 4), self.n())

    def pale(self, n, h_corona, sporto, mat, staffe="staffe", spessa=0.035, mancano=()):
        """Pale piatte (per di sotto, di petto): tavole radiali fra le due corone, oltre la corona di «sporto», su staffe."""
        ph = self.r.uniform(0, 2 * math.pi); out = []
        for i in range(n):
            th = ph + 2 * math.pi * i / n
            if i in mancano: continue
            r0, r1 = self.R - h_corona * 0.85, self.R + sporto; rm = (r0 + r1) / 2
            c0 = self.p(rm, th, -0.03); c1 = self.p(rm, th, self.b + 0.03)
            G.asse(self.L, mat, c0, c1, r1 - r0, spessa, self.tangente(th), self.n(), smusso=0.006, storta=0.004)
            for s in (0.04, self.b - 0.04):                                  # staffe che reggono la pala
                q = self.p(self.R - h_corona, th - 0.035 * (1 if True else -1), s)
                G.asse(self.L, staffe, q, self.p(self.R + sporto * 0.75, th - 0.03, s), 0.06, 0.05, self.a, self.n(), smusso=0.006)
            out.append(th)
        return out

    def cassette(self, n, prof, mat, mancano=()):
        """Ruota per di sopra: fondo di doghe a raggio R−prof, fianchi pieni (le corone), cassette di due tavole inclinate."""
        Rs = self.R - prof; nd = max(24, int(2 * math.pi * Rs / 0.16)); ph = self.r.uniform(0, 2 * math.pi)
        for i in range(nd):                                                   # doghe del fondo
            th = ph + 2 * math.pi * (i + 0.5) / nd
            G.asse(self.L, mat, self.p(Rs, th, 0.0), self.p(Rs, th, self.b), 2 * math.pi * Rs / nd - 0.004, 0.03, self.radiale(th), self.n(), smusso=0.004)
        for i in range(n):
            if i in mancano: continue
            th = ph + 2 * math.pi * i / n; dth = 2 * math.pi / n
            pA = self.C + Rs * self.radiale(th); pB = self.C + (Rs + prof * 0.48) * self.radiale(th); pC = self.C + (self.R - 0.01) * self.radiale(th + dth * 0.78)
            for (u, v) in ((pA, pB), (pB, pC)):
                cdir = v - u; w = np.linalg.norm(cdir); cdir /= w; su = np.cross(self.a, cdir)
                mid = (u + v) / 2
                G.asse(self.L, mat, mid, mid + self.a * self.b, w, 0.028, su, self.n(), smusso=0.004)


def t_tela(seme, nu=512):
    """Tela di canapa delle pale: trama fitta a fili, toppe più chiare, sporco e colature dalle stecche, piastrella 1,2 m."""
    tile = (1.2, 1.2); x = np.arange(nu) * tile[0] / nu; X, Y = np.meshgrid(x, x, indexing="ij")
    fili = 0.5 + 0.25 * np.sin(2 * math.pi * X / 0.012) + 0.25 * np.sin(2 * math.pi * Y / 0.012)
    g = G.rumore(nu, nu, 12, 12, seme) * 0.6 + G.rumore(nu, nu, 3, 3, seme + 1) * 0.4
    col = lin(np.array([0.74, 0.68, 0.55])) * (0.9 + 0.12 * g)[..., None] * (0.95 + 0.05 * fili)[..., None]
    toppa = G.smooth(1.5, 1.7, G.rumore(nu, nu, 4, 4, seme + 2)); col = col * (1 - 0.5 * toppa[..., None]) + lin(np.array([0.82, 0.78, 0.66])) * 0.5 * toppa[..., None]
    col = col * (1 - 0.25 * G.smooth(0.8, 2.0, G.rumore(nu, nu, 2, 30, seme + 3)))[..., None]
    return dict(col=col, alt=0.0004 * fili + 0.0008 * g, tile=tile, ruvido=0.95, forza=0.8)


def scegli_legno(nome):
    try: return E.materiale("legno-" + nome)
    except Exception: return E.materiale("legno-quercia")


if __name__ == "__main__":
    import bpy, mathutils
    from schede import RegoleSchede, fattore_sposta
    from regole import RICERCA, CARTELLA_REGOLE
    import geo_acque as GA
    SEME, OUT = int(sys.argv[-2]), sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
    PARTI = os.path.join(OUT, "parti"); os.makedirs(PARTI, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _sc = json.loads(os.environ.get("SCHEDE", "{}") or "{}")
    # valori come «coppi» o «quercia» sono anche nomi di famiglie di schede degli studi: le scelte del pezzo si tolgono prima di RegoleSchede
    _gr = json.load(open(os.path.join(CARTELLA_REGOLE, "mulino.json"), encoding="utf-8"))["variabili"]["gruppi"]
    os.environ["SCHEDE"] = json.dumps({k: v for k, v in _sc.items() if k not in _gr and k != "copertura"})   # le scelte del pezzo non vanno alle schede comuni (quercia, coppi… sono famiglie di schede)
    R = RegoleSchede("mulino", SEME, lusso=_sc.get("lusso"))
    SC = {**R._scelte, **_sc}; LUS = R.lusso
    REG = json.load(open(os.path.join(CARTELLA_REGOLE, "mulino.json"), encoding="utf-8"))
    sv = json.load(open(os.path.join(RICERCA, "schede-variabili", "mulino.json"), encoding="utf-8")); CM = sv.get("caso_medio", "")
    contesto = {"V-LUS": R.scale.get("V-LUS"), "V-REG": SC.get("regione", "centro_europea"), "V-EPO": SC.get("epoca", "basso_medioevo"),
                "V-ABB": SC.get("abbandono", "abitato"), "V-STA": None}
    ETA = R.cursori.get("eta", 1.0); avvisi = []; stati = {}

    def var(sez, vid):
        for v in sv["sezioni"][sez]:
            if v["id"] == vid: return v
    def freq(sez, vid):
        out = {}
        for x in var(sez, vid)["valori"]:
            f = x.get("frequenza", 0.0)
            for cod, fatt in (x.get("sposta") or {}).items():
                if contesto.get(cod): f *= fattore_sposta(cod, fatt, contesto[cod], CM)
            out[x["id"]] = f
        return out
    def estrai(nome, sez, vid, ammessi=None, escludi=()):
        if nome in SC: return SC[nome]
        fq = freq(sez, vid); ids = [k for k in fq if (ammessi is None or k in ammessi) and k not in escludi] or list(ammessi or fq)
        p = np.array([max(fq.get(k, 0.0), 1e-6) for k in ids]); return ids[int(R.caso(nome).choice(len(ids), p=p / p.sum()))]
    def insieme(nome, sez, vid, escludi=(), almeno_uno=False, massimo=3):
        if nome in SC: v = SC[nome]; return v if isinstance(v, list) else [x for x in str(v).split(",") if x]
        r = R.caso(nome); fq = freq(sez, vid)
        out = [k for k, f in fq.items() if k not in escludi and r.random() < f * 1.5]
        if not out and almeno_uno:
            ids = [k for k in fq if k not in escludi]; p = np.array([fq[k] for k in ids]); out = [ids[int(r.choice(len(ids), p=p / p.sum()))]]
        return out[:massimo]

    # ---- scelte con le coerenze della scheda
    tipo = estrai("tipo", "forma_base", "tipo")
    ACQUA_V = tipo in ("ruota_per_di_sotto", "ruota_per_di_sopra", "ruota_di_petto")
    VENTO = tipo == "a_vento_a_cavalletto"; ORIZ = tipo == "ruota_orizzontale"
    posizione = estrai("posizione_ruota", "forma_base", "posizione_ruota", escludi=("non_si_applica",)) if ACQUA_V else "non_si_applica"
    corpo = estrai("corpo", "forma_base", "corpo") if ACQUA_V else ("un_piano" if ORIZ else "non_si_applica")
    if VENTO: canale = None
    elif tipo == "ruota_per_di_sotto": canale = estrai("canale", "struttura", "canale", escludi=("doccia_di_legno_su_cavalletti",))
    elif tipo == "ruota_per_di_sopra": canale = estrai("canale", "struttura", "canale", escludi=("gora_di_terra",))
    elif ORIZ: canale = "doccia_di_legno_su_cavalletti" if "canale" not in SC else SC["canale"]
    else: canale = estrai("canale", "struttura", "canale")
    vele = estrai("vele", "struttura", "vele") if VENTO else None
    parti = insieme("parti", "struttura", "parti")
    if VENTO: parti = [p for p in parti if p in ("scala_esterna",)]
    if ORIZ: parti = [p for p in parti if p in ("paratoia", "scaricatore_laterale")]
    addosso = insieme("addosso", "sopra_addosso", "addosso", escludi=("niente",))
    if VENTO: addosso = [a for a in addosso if a not in ("alghe_e_muschio_sulla_ruota",)]
    attorno = estrai("attorno", "attorno", "attorno", escludi=("fiume_e_salici",) if VENTO else ())
    muro_s = estrai("muro", "materiali_finitura_decoro", "muro") if not VENTO else "non_si_applica"
    if ORIZ and muro_s in ("graticcio", "tronchi"): muro_s = "pietra_non_a_corsi"
    copertura = estrai("copertura", "materiali_finitura_decoro", "copertura")
    if VENTO and copertura in ("coppi", "tegole_piane", "lastre_di_pietra", "paglia"): copertura = "scandole"
    legno_r = estrai("legno_ruota", "materiali_finitura_decoro", "legno_ruota")
    LGR = scegli_legno(legno_r); LGQ = E.materiale("legno-quercia")
    stato_legno = 1.25 + 0.5 * ETA                                    # legno all'aperto, ingrigito (USU-L01/L08)

    L = G.Lavoro(SEME)
    bagnato = "alghe_e_muschio_sulla_ruota" in addosso
    t_ruota = G.t_legno(SEME + 1, LGR, stato_legno, tile=(0.3, 1.6))
    t_ruota = {**t_ruota, "col": t_ruota["col"] * 0.62}                # legno a lungo in acqua scurissimo (USU-L02)
    if bagnato: t_ruota = G.sporca(t_ruota, SEME + 2, [0.16, 0.22, 0.08], 0.65, macchia=12)
    L.materiale("ruota", t_ruota)
    t_pale = G.t_legno(SEME + 3, LGR, stato_legno, tile=(0.3, 1.2))
    t_pale = {**t_pale, "col": t_pale["col"] * 0.55}
    if bagnato: t_pale = G.sporca(t_pale, SEME + 4, [0.14, 0.2, 0.07], 0.8, macchia=8, verso="giu")
    L.materiale("pale", t_pale); L.materiale("staffe", {**t_pale, "col": t_pale["col"] * 0.9})
    L.materiale("albero", G.t_legno(SEME + 5, LGQ, stato_legno * 0.9, tile=(0.4, 2.0)))
    L.materiale("asse", G.t_legno(SEME + 6, LGQ, stato_legno, tile=(0.3, 2.0)))
    L.materiale("palo", G.t_legno(SEME + 7, LGQ, stato_legno * 1.1, tile=(0.3, 1.0), nu=192, nv=640))
    L.materiale("ferro", G.t_tinta([0.11, 0.09, 0.08], 0.55))
    rp = R.caso("pietra"); cand = [p for p in E.pietre() if "ardesia" not in p]
    PI = json.load(open(cand[int(rp.integers(len(cand)))], encoding="utf-8"))
    L.materiale("pietra", G.t_pietra(SEME + 8, PI))
    L.materiale("corda", G.t_tinta([0.55, 0.46, 0.32], 0.9))
    oggetti = []
    def aggiungi(x):
        if x is None: return
        if isinstance(x, (list, tuple)): oggetti.extend(o for o in x if o is not None)
        else: oggetti.append(x)
    agganci = {}

    # ============================================================================ terreno con gora o canale
    def terreno(nome, x0, x1, y0, y1, quota, fondo_bagnato, seme, buchi=(), du=0.025, passo=3):
        """Campo di quote (X, Y) -> z: erba, terra calpestata, sponde fangose dove l'acqua bagna, sassi sul fondo."""
        U, V = np.meshgrid(np.arange(0, x1 - x0 + du / 2, du), np.arange(0, y1 - y0 + du / 2, du), indexing="ij")
        X, Y = U + x0, V + y0; Z = quota(X, Y)
        n1 = vrum(U.shape, 40, seme) + 0.5 * vrum(U.shape, 8, seme + 1); g = vrum(U.shape, 2, seme + 2)
        erba = lin([0.28, 0.34, 0.14]); terra = lin([0.36, 0.29, 0.2]); fango = lin([0.2, 0.17, 0.12]); sasso = lin([0.42, 0.4, 0.36])
        q = smooth(-0.3, 0.6, n1); col = terra * (1 - q[..., None]) + erba * q[..., None]
        ripido = np.hypot(*np.gradient(Z, du)); col = np.where((ripido > 0.6)[..., None], col * 0.5 + terra * 0.5, col)
        bag = fondo_bagnato(X, Y, Z); col = col * (1 - bag[..., None]) + fango * bag[..., None]
        sas = smooth(0.55, 0.9, vrum(U.shape, 3, seme + 4)) * bag; col = col * (1 - sas[..., None]) + sasso * (0.8 + 0.4 * g[..., None]) * sas[..., None]
        col = col * (0.88 + 0.12 * g[..., None])
        dep = Z + 0.008 * n1 + 0.012 * sas
        m = np.ones(U.shape, bool)
        for (a0, a1, b0, b1) in buchi: m &= ~((X > a0) & (X < a1) & (Y > b0) & (Y < b1))
        posa = lambda U_, V_, d: np.stack([U_ + x0, V_ + y0, d], -1)
        return E.lastra_rada(nome, U, V, dep, col, posa, passo=passo, maschera=m, ruvido=0.95)

    def paratoia(c, f, larga, z_fondo, z_cima, seme, alzata=0.35):
        """Saracinesca di tavole fra due ritti, trave di testa e due aste con la leva (Veneto: paratoia a leva o a vite).
        c = punto in asse del canale, f = verso dell'acqua."""
        c = np.asarray(c, float); f = np.asarray(f, float); a = np.cross([0, 0, 1], f); zc = np.array([0, 0, 1.0])
        P = lambda u, s_, z: np.array([c[0], c[1], 0.0]) + f * u + a * s_ + zc * z
        for sg in (-1, 1):
            G.asse(L, "palo", P(0, sg * (larga / 2 + 0.07), z_fondo - 0.2), P(0, sg * (larga / 2 + 0.07), z_cima + 0.9), 0.16, 0.16, f, seme + sg, smusso=0.012, storta=0.008)
        G.asse(L, "asse", P(0, -larga / 2 - 0.2, z_cima + 0.85), P(0, larga / 2 + 0.2, z_cima + 0.85), 0.18, 0.14, zc, seme + 3, smusso=0.01)
        zb = z_fondo + alzata; nt = max(2, int((z_cima - z_fondo) / 0.24)); hh = (z_cima - z_fondo) / nt
        for k in range(nt):
            z = zb + (k + 0.5) * hh
            G.asse(L, "pale", P(0.02, -larga / 2 + 0.01, z), P(0.02, larga / 2 - 0.01, z), hh - 0.006, 0.04, f, seme + 10 + k, smusso=0.005)
        for k, sg in enumerate((-1, 1)):
            G.asse(L, "asse", P(-0.05, sg * larga * 0.3, zb + 0.05), P(-0.05, sg * larga * 0.3, zb + (z_cima - z_fondo) + 0.5), 0.07, 0.04, f, seme + 30 + k)
        G.asse(L, "asse", P(-0.07, -larga * 0.35, zb + (z_cima - z_fondo) + 0.45), P(-0.07, larga * 0.35, zb + (z_cima - z_fondo) + 0.45), 0.08, 0.05, zc, seme + 32)
        G.asse(L, "asse", P(-0.07, 0, zb + (z_cima - z_fondo) + 0.47), P(-1.3, 0.2, z_cima + 1.9), 0.07, 0.06, zc, seme + 33, smusso=0.01)   # leva
        G.estrudi(L, "ferro", np.array([P(0.06, 0, z_cima + 0.95), P(0.06, 0, z_cima + 1.45)]), G.tondo(0.025, 8))

    def cavalletto(c, f, larga, z_top, seme):
        """Cavalletto della doccia: due ritti divaricati, traverso, controventi in croce. c = asse, f = verso della doccia."""
        c = np.asarray(c, float); f = np.asarray(f, float); a = np.cross([0, 0, 1], f); zc = np.array([0, 0, 1.0])
        P = lambda u, s_, z: np.array([c[0], c[1], 0.0]) + f * u + a * s_ + zc * z
        for sg in (-1, 1):
            G.asse(L, "palo", P(0, sg * (larga / 2 + 0.25), -0.15), P(0, sg * (larga / 2 + 0.06), z_top), 0.13, 0.13, f, seme + sg, smusso=0.01, storta=0.01)
        G.asse(L, "asse", P(0, -larga / 2 - 0.25, z_top - 0.06), P(0, larga / 2 + 0.25, z_top - 0.06), 0.14, 0.12, zc, seme + 5, smusso=0.01)
        if z_top > 1.4:
            for sg in (-1, 1):
                G.asse(L, "asse", P(0.07, -sg * (larga / 2 + 0.22), 0.3), P(0.07, sg * (larga / 2 + 0.1), z_top - 0.3), 0.1, 0.035, f, seme + 7 + sg)

    def doccia(P0, P1, larga, alta, seme, acqua_z=None):
        """Canaletta di tavole da P0 a P1 (punti del fondo, in asse): fondo, due sponde, cravatte ogni ~1 m; acqua dentro."""
        P0, P1 = np.asarray(P0, float), np.asarray(P1, float); d = P1 - P0; Ld = np.linalg.norm(d); d /= Ld
        lat = np.cross([0, 0, 1], d); lat /= np.linalg.norm(lat); su = np.cross(d, lat)
        G.asse(L, "asse", P0, P1, larga + 0.08, 0.05, su, seme, smusso=0.006)
        for sg in (-1, 1):
            o = lat * sg * (larga / 2 + 0.025) + su * (alta / 2)
            G.asse(L, "asse", P0 + o, P1 + o, alta, 0.045, lat, seme + sg, smusso=0.006)
        nst = max(2, int(Ld / 1.1))
        for k in range(nst + 1):
            c = P0 + d * (Ld * k / nst)
            G.asse(L, "asse", c - lat * (larga / 2 + 0.1) - su * 0.04, c + lat * (larga / 2 + 0.1) - su * 0.04, 0.07, 0.05, d, seme + 20 + k)
            for sg in (-1, 1):
                G.asse(L, "asse", c + lat * sg * (larga / 2 + 0.08) - su * 0.06, c + lat * sg * (larga / 2 + 0.08) + su * (alta + 0.04), 0.06, 0.05, d, seme + 40 + 2 * k + sg)
        if acqua_z is not None:
            w = larga / 2 - 0.01; q = [P0 - lat * w, P1 - lat * w, P1 + lat * w, P0 + lat * w]
            aggiungi(GA.acqua_piana(f"acqua_doccia{seme}", [p[:2] for p in q], 0.0, seme, colore=(0.05, 0.1, 0.09), torbida=0.5, onde=0.004))
            o = oggetti[-1]                                               # inclinata come la doccia
            dxy = (P1 - P0)[:2]; n2 = max(float(dxy @ dxy), 1e-9)
            for v in o.data.vertices:
                t_ = float(np.clip((np.array([v.co.x, v.co.y]) - P0[:2]) @ dxy / n2, 0, 1))
                v.co.z = P0[2] + t_ * (P1[2] - P0[2]) + 0.03 + alta * 0.55

    # ============================================================================ MULINI AD ACQUA CON RUOTA VERTICALE
    ruota_info = {}
    if ACQUA_V:
        casa_sc = {"pianta": "rettangolare", "piani": corpo, "verso_la_strada": "gronda_sulla_strada", "accostamento": "isolata",
                   "muro": REG["casa_per_mulino"]["muro"][muro_s], "copertura": copertura, "porte": "una",
                   "finestre_per_lato": "una_o_due", "fuoco": "un_camino" if corpo == "due_piani" else "focolare_centrale_foro_nel_tetto",
                   "annessi": ([a for a, p in (("tettoia_laterale", "tettoia_dei_sacchi"), ("scala_esterna", "scala_esterna")) if p in parti and not (a == "scala_esterna" and corpo != "due_piani")]),
                   "vicino": [], "recinto_della_casa": "nessuno", "decoro": "nessuno",
                   "su_muri_e_tetto": (["edera_o_rampicante"] if "edera" in addosso else []), "stagione_e_meteo": "niente", "lusso": LUS}
        if corpo == "un_piano" and "scala_esterna" in parti: parti.remove("scala_esterna")
        JC = E.lancia("casa.py", SEME * 10 + 1, os.path.join(PARTI, "casa"), casa_sc)
        aggiungi(E.importa(os.path.join(PARTI, "casa", "casa.blend"), ("",), ("suolo", "terreno", "aia", "orto", "recinto", "vicino"), prefisso="corpo_"))
        Lc = JC["regole"]["misure"]["lungo"]; Wc = JC["regole"]["misure"]["largo"]; SPc = JC["regole"]["misure"]["muro_spesso"]
        Hg = JC["regole"]["misure"]["muro_alto_gronda"]; PENDc = math.radians(JC["regole"]["misure"].get("pendenza_tetto", 40))
        D = R.misura("ruota_sopra_diametro") if tipo == "ruota_per_di_sopra" else R.misura("ruota_sotto_diametro")
        if tipo == "ruota_di_petto": D = min(D, 4.2)
        Rr = D / 2; b = R.misura("ruota_larga"); hc = R.misura("corona_alta"); ra = R.misura("albero_diametro") / 2
        sp = R.misura("sporto_pale") if tipo != "ruota_per_di_sopra" else 0.0
        gap = R.misura("spazio_ruota_muro")
        # piano della ruota: sul fianco nord (albero lungo y) o sul timpano est (albero lungo x); l'acqua scorre lungo f
        if posizione == "sul_fianco":
            a = np.array([0.0, 1.0, 0.0]); f = np.array([1.0, 0.0, 0.0]); s_muro = Wc / 2
            xw = float(R.caso("xruota").uniform(-Lc / 2 + Rr + 0.6, Lc / 2 - Rr - 0.6)) if Lc > 2 * Rr + 1.2 else 0.0
            def loc(u, s, z): return np.array([xw + u, s_muro + s, z])         # u lungo l'acqua, s dal muro verso fuori
        else:
            a = np.array([1.0, 0.0, 0.0]); f = np.array([0.0, -1.0, 0.0]); s_muro = Lc / 2
            yw = float(R.caso("yruota").uniform(-Wc / 2 + 0.8, Wc / 2 - 0.8)) * 0.4
            def loc(u, s, z): return np.array([s_muro + s, yw - u, z])
        # quote dell'acqua
        if tipo == "ruota_per_di_sotto":
            zw = -0.35; zf_ = -0.95; Cz = zw - 0.22 + Rr + sp
        elif tipo == "ruota_per_di_sopra":
            zw = -0.6; zf_ = -1.05; Cz = zw + 0.08 + Rr
        else:
            zw = -0.45; zf_ = -1.0; Cz = zw - 0.15 + Rr + sp
        s0 = gap; C = loc(0.0, s0, Cz)
        W_ = Ruota(L, C, a, f, Rr, b, SEME * 10 + 3)
        # albero: entra nel muro per lo spessore, esce oltre la ruota fino al cuscinetto
        W_.albero(-gap - SPc * 0.8, b + 0.55, ra)
        nr = int(round(R.misura("raggi_per_lato"))) if "raggi_per_lato" in REG["misure"] else (8 if D > 3.5 else 6)
        braccia = D > 4.3
        for s in (0.0, b):
            if tipo == "ruota_per_di_sopra":
                W_.corona(s + (0.02 if s == 0 else -0.02), Rr - R.misura("corona_alta") * 1.6, Rr, 0.05, max(8, nr), "ruota")
                W_.raggi(s + (0.08 if s == 0 else -0.08), nr, ra * 0.9, Rr - hc * 1.6, 0.13, 0.09, "ruota", braccia, ra)
            else:
                W_.corona(s, Rr - hc, Rr, 0.075, max(6, nr), "ruota")
                W_.raggi(s, nr, ra * 0.9, Rr - hc + 0.02, 0.13, 0.09, "ruota", braccia, ra)
        mancano = ()
        if "pale_mancanti" in addosso:
            stati["pale_mancanti"] = "non costruibile: serve prima la foto di un caso reale (regola del 25/12)"
        if tipo == "ruota_per_di_sopra":
            ncs = int(round(R.misura("cassette_numero") * D / 4.2)); W_.cassette(ncs, R.misura("corona_alta") * 1.6, "pale", mancano)
            npale = ncs
        else:
            npale = int(round(R.misura("pale_numero") * D / 3.6)); W_.pale(npale, hc, sp, "pale", "staffe", mancano=mancano)
        ruota_info = {"diametro": round(D, 2), "larga": round(b, 2), "pale": npale, "centro": [round(float(v), 3) for v in C], "albero": a.tolist()}
        # cuscinetto esterno: pila di pietra (canale in muratura) o cavalletto di legno
        cb = loc(0.0, s0 + b + 0.38, Cz)
        if canale == "canale_in_muratura":
            aggiungi(E.blocco_pietra("cuscinetto_pila", (cb[0], cb[1], (Cz - ra + zf_) / 2), 0.6 if posizione == "sul_fianco" else 0.55, 0.55, Cz - ra - zf_, PI, SEME + 40))
        else:
            for sg in (-1, 1):
                q = cb + f * sg * 0.32
                G.asse(L, "palo", [q[0], q[1], zf_ - 0.2], [q[0], q[1], Cz - ra - 0.02], 0.18, 0.18, a, SEME + 41 + sg, smusso=0.012, storta=0.008)
            G.asse(L, "asse", cb - f * 0.45 + np.array([0, 0, -cb[2] + Cz - ra - 0.08]), cb + f * 0.45 + np.array([0, 0, -cb[2] + Cz - ra - 0.08]), 0.22, 0.14, [0, 0, 1], SEME + 44, smusso=0.01)
        # canale sotto la ruota e gora (l'acqua scorre lungo f, da u < 0 a u > 0)
        wg = b + 0.32; u_a, u_b = -9.0, 9.0
        cs = s0 + b / 2                                              # asse del canale (dal muro)
        if posizione == "sul_fianco":
            x0, x1 = -Lc / 2 - 7, Lc / 2 + 7; y0, y1 = -Wc / 2 - 6, Wc / 2 + cs + wg / 2 + 5
            def dist_canale(X, Y): return np.abs(Y - (s_muro + cs)), X - xw
        else:
            x0, x1 = -Lc / 2 - 6, Lc / 2 + cs + wg / 2 + 5; y0, y1 = -Wc / 2 - 7, Wc / 2 + 7
            def dist_canale(X, Y): return np.abs(X - (s_muro + cs)), -(Y - yw)
        sotto = tipo == "ruota_per_di_sopra"
        def quota(X, Y):
            dd, uu = dist_canale(X, Y)
            if canale == "canale_in_muratura" or sotto:
                prof = np.where(dd < wg / 2 + 0.05, zf_, 0.0)
                if sotto: prof = np.where(uu < -Rr - 0.4, np.where(dd < wg / 2 + 0.05, -0.25, 0.0), prof)   # a monte niente gora: arriva la doccia
            else:
                prof = zf_ * smooth(wg / 2 + 1.1, wg / 2, dd)
            return prof
        def bagnato_f(X, Y, Z): return smooth(-0.05, zw + 0.12, Z) if True else 0 * Z
        buchi = [(-Lc / 2 + 0.05, Lc / 2 - 0.05, -Wc / 2 + 0.05, Wc / 2 - 0.05)]
        aggiungi(terreno("terreno", x0, x1, y0, y1, quota, bagnato_f, SEME * 10 + 5, buchi=buchi))
        # sponde in muratura
        if canale == "canale_in_muratura" or sotto:
            Mc = E.Muratura("pietrame", PI, SEME * 10 + 6, strati=["muschio_e_licheni"], du=0.008, eta=ETA, umido=0.5)
            for sg in (-1, 1):
                u0_ = -Rr - 0.6 if sotto else u_a + 0.5
                pA = loc(u0_, cs + sg * (wg / 2 + 0.0), 0); pB = loc(u_b - 0.5, cs + sg * (wg / 2 + 0.0), 0)
                A2, B2 = pA[:2], pB[:2]; t2 = (B2 - A2) / np.linalg.norm(B2 - A2); n2 = np.array([t2[1], -t2[0]])
                if n2 @ (loc(0, cs, 0)[:2] - A2) < 0: A2, B2 = B2, A2               # la faccia guarda l'acqua
                o_, _ = E.parete(f"sponda{sg}", A2, B2, zf_ - 0.05, lambda u: np.full(np.shape(u), -zf_ + 0.22), Mc, [], 0.45, SEME * 10 + 7 + sg,
                                 interno=False, testa=True, teste=(True, True)); aggiungi(o_)
        # acqua: valle sempre; monte per di sotto e di petto
        uw0 = u_a + 0.6 if not sotto else -Rr * 0.2
        q = [loc(uw0, cs - wg / 2 + 0.02, 0)[:2], loc(u_b - 0.6, cs - wg / 2 + 0.02, 0)[:2], loc(u_b - 0.6, cs + wg / 2 - 0.02, 0)[:2], loc(uw0, cs + wg / 2 - 0.02, 0)[:2]]
        cu = loc(0, cs, 0)
        aggiungi(GA.acqua_piana("acqua_gora", q, zw, SEME + 50, colore=(0.05, 0.1, 0.09), torbida=0.55, onde=0.004,
                                anelli=[(cu[0], cu[1], 1.0)]))
        if canale != "gora_di_terra" and not sotto and tipo != "ruota_di_petto":
            pass
        if "paratoia" in parti and not sotto:
            paratoia(loc(-Rr - 2.4, cs, 0), f, wg, zf_, 0.15, SEME + 60)
        # di petto: canaletta curva di pietra che abbraccia la ruota a monte, dal fondo all'altezza dell'albero
        if tipo == "ruota_di_petto":
            rb = Rr + sp + 0.05; ths = np.linspace(-math.pi / 2 - 0.02, -math.pi + 0.12, 24)          # quarto a monte (u<0)
            for k_ in range(6):                                              # conci della canaletta, con i giunti
                tt = ths[k_ * 4: k_ * 4 + 5]
                Pp = np.array([W_.p(rb + 0.2, t, b / 2) for t in np.linspace(tt[0] + 0.004, tt[-1] - 0.004, 6)])
                G.estrudi(L, "pietra", Pp, G.rettangolo(b + 0.34, 0.4, 0.02), su=a, uv0=(0.0, 0.5 * k_))
            # la doccia porta l'acqua all'altezza dell'albero
            zl = Cz - 0.25
            P0 = loc(-Rr - 6.0, cs, zl + 0.15); P1 = loc(-rb - 0.1, cs, zl)
            doccia(P0, P1, wg - 0.1, 0.32, SEME + 80, acqua_z=True)
            for k_ in range(3):
                cavalletto(loc(-rb - 1.0 - 1.9 * k_, cs, 0), f, wg - 0.1, zl + 0.04 * (k_ + 1) - 0.04, SEME + 90 + 10 * k_)
        if sotto:
            zl = Cz + Rr + 0.12; larga_d = min(b - 0.08, R.misura("doccia_larga"))
            P1 = loc(0.18 * Rr, cs, zl); P0 = loc(-Rr - 7.0, cs, zl + 0.12)
            doccia(P0, P1, larga_d, 0.3, SEME + 80, acqua_z=True)
            nk = 4
            for k_ in range(nk):
                cavalletto(loc(-Rr - 0.6 - 1.7 * k_, cs, 0), f, larga_d, zl + 0.12 * (k_ + 1) / nk * 0.6 - 0.04, SEME + 90 + 10 * k_)
            # l'acqua che cade nelle cassette: tre getti dalla bocca della doccia
            for k_, sy in enumerate((-0.3, 0.0, 0.3)):
                o_ = loc(0.18 * Rr + 0.02, cs + sy * larga_d, zl + 0.08)
                aggiungi(GA.getto(f"getto{k_}", tuple(o_), tuple(f * 1.0), 1.2, Cz + Rr * 0.55, r=0.03, seme=SEME + k_))
            if "paratoia" in parti:
                stati["paratoia"] = "sulla doccia: serranda a leva (Veneto)"
                pp = loc(-Rr - 3.0, cs, zl + 0.12 * 0.4)
                G.asse(L, "pale", pp + np.array([0, 0, 0.05]), pp + np.array([0, 0, 0.45]), larga_d - 0.02, 0.04, f, SEME + 99)
                G.asse(L, "asse", pp + np.array([0, 0, 0.45]), pp + np.array([0, 0, 0.45]) - f * 1.2 + np.array([0, 0, 0.35]), 0.06, 0.05, a, SEME + 98)
        if "scaricatore_laterale" in parti and not sotto:
            pp = loc(-Rr - 3.6, cs + wg / 2 + 0.5, 0)
            stati["scaricatore_laterale"] = "bocca laterale con portello"
            G.asse(L, "pale", [pp[0], pp[1], zf_ + 0.3], [pp[0], pp[1], 0.12], 0.6, 0.05, f, SEME + 101, smusso=0.006)
            for sg in (-1, 1):
                q_ = pp + (a if posizione == "sul_fianco" else -f) * 0 + (f if posizione == "sul_fianco" else a) * sg * 0.38
                G.asse(L, "palo", [q_[0], q_[1], zf_], [q_[0], q_[1], 0.6], 0.12, 0.12, [1, 0, 0], SEME + 102 + sg, smusso=0.01)
        if "argano_dei_sacchi" in parti:
            zt = Hg + 0.25; xe = Lc / 2 - SPc * 0.5
            G.asse(L, "asse", [-Lc / 4, -Wc / 2 - 0.7, zt], [-Lc / 4, -Wc / 2 + 1.4, zt], 0.18, 0.18, [0, 0, 1], SEME + 110, smusso=0.012)
            G.tornio(L, "asse", [(0.0, -0.06), (0.14, -0.06), (0.14, -0.03), (0.11, 0.0), (0.14, 0.03), (0.14, 0.06), (0.0, 0.06)], (0, 0, 0), k=20)
            pv = L.dati["asse"][-1]; V_, F_, UV_ = pv
            Rm = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]])               # carrucola con l'asse lungo x
            L.dati["asse"][-1] = (V_ @ Rm.T + np.array([-Lc / 4, -Wc / 2 - 0.55, zt - 0.22]), F_, UV_)
            G.verga(L, "corda", np.array([[-Lc / 4, -Wc / 2 - 0.55 - 0.13, zt - 0.22], [-Lc / 4, -Wc / 2 - 0.68, 0.9]]), 0.012, SEME + 111, rastrema=0.0)
            stati["argano_dei_sacchi"] = "trave sporgente con carrucola e fune sopra la porta di gronda"
        if "finestrella_sulla_ruota" in parti: stati["finestrella_sulla_ruota"] = "la fa il corpo (finestre della casa sul muro della ruota)"
        agganci["macina"] = {"albero": a.tolist(), "centro_albero": [round(float(v), 3) for v in C], "quota_palco": round(float(min(Cz + 0.6, Hg * 0.45)), 2),
                             "nota": "l'impianto della macina allinea qui il suo lubecchio (accordo col thread degli impianti)"}
        agganci["corpo"] = {"lungo": Lc, "largo": Wc, "porte": JC.get("agganci", {}).get("porte", [])}
        ext = (x0, x1, y0, y1)

    # ============================================================================ RUOTA ORIZZONTALE (casetta sopra il torrente)
    if ORIZ:
        lato = R.misura("casetta_lato"); Ws = lato * float(R.caso("prop").uniform(0.8, 1.0)); Ls = lato
        Hs = float(R.caso("hcas").uniform(2.3, 2.9)); SPs = float(R.caso("sps").uniform(0.5, 0.7)); ha = R.misura("arco_sotto_alto")
        zb = -ha - 0.35                                                    # letto del torrente
        PI_m = PI
        Mm = E.Muratura({"pietra_non_a_corsi": "pietrame", "pietra_a_corsi": "pietra_a_corsi", "mattoni": "mattoni"}.get(muro_s, "pietrame"), PI, SEME * 10 + 11,
                        strati=["muschio_e_licheni"] + (["edera"] if "edera" in addosso else []), cantonali=True, du=0.007, eta=ETA, umido=0.6)
        Mm.nord = 0.7
        # torrente lungo x sotto la casetta; i muri a monte (ovest) e a valle (est) scendono al letto e hanno l'arco
        arco_v = dict(u=Ws / 2, z=0.0, w=min(1.6, Ws - 1.2), h=ha - min(1.6, Ws - 1.2) / 2, testata="tutto_sesto", ghiera=0.3, spalla="dritta", passo_conci=0.26)
        porta_s = dict(u=Ls * 0.42, z=-zb, w=0.9, h=1.75, testata="dritta", ghiera=0.0, spalla="dritta")
        fin_n = dict(u=Ls * 0.5, z=-zb + 1.0, w=0.45, h=0.55, testata="dritta", ghiera=0.0, spalla="strombata", rapporto=1.6, finestra=True)
        tf_ = lambda half, h0: (lambda u: h0 + (half - np.abs(np.asarray(u) - half)) * math.tan(math.radians(40)) - 0.03)
        o_, apw = E.parete("casetta_ovest", (-Ls / 2, Ws / 2), (-Ls / 2, -Ws / 2), zb, tf_(Ws / 2, Hs - zb), Mm, [dict(arco_v)], SPs, SEME * 10 + 12, teste=(True, True)); aggiungi(o_)
        o_, ape = E.parete("casetta_est", (Ls / 2, -Ws / 2), (Ls / 2, Ws / 2), zb, tf_(Ws / 2, Hs - zb), Mm, [dict(arco_v)], SPs, SEME * 10 + 13, teste=(True, True)); aggiungi(o_)
        o_, aps = E.parete("casetta_sud", (-Ls / 2, -Ws / 2), (Ls / 2, -Ws / 2), zb, lambda u: np.full(np.shape(u), Hs - zb), Mm, [porta_s], SPs, SEME * 10 + 14, teste=(True, True)); aggiungi(o_)
        o_, apn = E.parete("casetta_nord", (Ls / 2, Ws / 2), (-Ls / 2, Ws / 2), zb, lambda u: np.full(np.shape(u), Hs - zb), Mm, [fin_n], SPs, SEME * 10 + 15, teste=(True, True)); aggiungi(o_)
        JT = E.tetto(SEME * 10 + 16, os.path.join(PARTI, "tetto"), "capanna", copertura, Ls, Ws, Hs,
                     {"sul_tetto": ["niente"], "superficie": ["muschio"] if "alghe_e_muschio_sulla_ruota" in addosso else ["pulito"], "pendenza": 40.0})
        aggiungi(E.importa(os.path.join(PARTI, "tetto", "tetto.blend"), ("",), (), prefisso="tetto_"))
        # porta di tavole (dal generatore delle porte)
        JP = E.lancia("porta.py", SEME * 10 + 17, os.path.join(PARTI, "porta"), {"tipo": "a_un_battente", "testata": "architrave_dritto_di_legno", "attorno": "nessuno", "lusso": LUS})
        bat = E.importa(os.path.join(PARTI, "porta", "porta.blend"), ("battente", "Torus"), (), prefisso="porta_")
        lo_b, hi_b = E.ingombro(bat); sxb = 0.9 / max(hi_b[0] - lo_b[0], 0.1); szb = 1.75 / max(hi_b[2], 0.1)
        a_ = aps[0]; mw = a_["mondo"]; c_ = np.array(mw["centro"])
        for o in bat:
            o.matrix_world = (mathutils.Matrix.Translation((c_[0], c_[1] + SPs * 0.55, mw["z0"] + a_["z"])) @ mathutils.Matrix.Diagonal((sxb, 1, szb, 1)) @
                              mathutils.Matrix.Translation((-(lo_b[0] + hi_b[0]) / 2, -(lo_b[1] + hi_b[1]) / 2, 0))) @ o.matrix_world
        aggiungi(bat)
        # ritrecine: palo verticale, mozzo, pale a cucchiaio (Appennino) sotto il pavimento, visto dall'arco
        Dr = R.misura("ritrecine_diametro"); rr_ = Dr / 2; zr = zb + 0.45; npr = int(R.caso("npr").integers(16, 25))
        G.estrudi(L, "albero", np.array([[0, 0, zr - 0.1], [0, 0, -0.05]]), G.tondo(0.1, 8), su=[1, 0, 0])
        G.tornio(L, "ruota", [(0.0, -0.18), (0.22, -0.18), (0.24, -0.1), (0.24, 0.1), (0.22, 0.18), (0.0, 0.18)], (0, 0, zr), k=16, seme=SEME)
        for i in range(npr):
            th = 2 * math.pi * i / npr; d_ = np.array([math.cos(th), math.sin(th), 0]); t_ = np.array([-math.sin(th), math.cos(th), 0])
            G.asse(L, "pale", [0.2 * d_[0], 0.2 * d_[1], zr], [rr_ * d_[0], rr_ * d_[1], zr], 0.05, 0.05, [0, 0, 1], SEME + 200 + i)
            # cucchiaio: tavoletta inclinata incavata (due assi a V) all'estremità
            c0 = (rr_ - 0.16) * d_ + np.array([0, 0, zr]);
            G.asse(L, "pale", c0 - d_ * 0.12 - t_ * 0.03 + [0, 0, -0.12], c0 + d_ * 0.14 - t_ * 0.03 + [0, 0, -0.12], 0.26, 0.03, t_ * 0.85 + np.array([0, 0, 0.5]), SEME + 230 + i)
            G.asse(L, "pale", c0 - d_ * 0.12 + t_ * 0.02 + [0, 0, 0.02], c0 + d_ * 0.14 + t_ * 0.02 + [0, 0, 0.02], 0.16, 0.025, t_ * 0.4 - np.array([0, 0, 0.9]), SEME + 260 + i)
        G.asse(L, "asse", [-0.5, -0.12, zb - 0.1], [0.5, -0.12, zb - 0.1], 0.25, 0.2, [0, 0, 1], SEME + 290)     # trave della ralla sul letto
        G.asse(L, "asse", [-0.5, 0.12, zb - 0.1], [0.5, 0.12, zb - 0.1], 0.25, 0.2, [0, 0, 1], SEME + 291)
        # doccia inclinata dal bottaccio a monte, entra nell'arco ovest e colpisce i cucchiai
        zl0 = 0.6; P0 = (-Ls / 2 - 6.5, -0.05, zl0); P1 = (-rr_ - 0.1, rr_ * 0.75, zr + 0.25)
        doccia(P0, P1, 0.32, 0.26, SEME + 300, acqua_z=True)
        for k_ in range(3):
            xk = -Ls / 2 - 1.4 - 1.8 * k_; tk = (xk - P0[0]) / (P1[0] - P0[0]); zk = zl0 + (P1[2] - zl0) * tk
            cavalletto((xk, 0.0, 0.0), np.array([1.0, 0.0, 0.0]), 0.32, zk - 0.04, SEME + 310 + 10 * k_)
        aggiungi(GA.getto("getto_ritrecine", (P1[0] + 0.05, P1[1], P1[2] + 0.08), (0.7, -0.4, -0.3), 1.6, zr + 0.05, r=0.05, seme=SEME + 3))
        # torrente e terreno: valle sotto la casetta, sponde
        wt = Ws - 2 * SPs + 0.3
        def quota(X, Y):
            dd = np.abs(Y); prof = zb * smooth(wt / 2 + 1.4, wt / 2 - 0.2, dd)
            return prof
        def bagnato_f(X, Y, Z): return smooth(zb + 0.9, zb + 0.35, Z)
        x0, x1, y0, y1 = -Ls / 2 - 8, Ls / 2 + 7, -Ws / 2 - 5, Ws / 2 + 5
        aggiungi(terreno("terreno", x0, x1, y0, y1, quota, bagnato_f, SEME * 10 + 18, buchi=[(-Ls / 2 + 0.05, Ls / 2 - 0.05, -Ws / 2 + 0.05, Ws / 2 - 0.05)]))
        aggiungi(GA.acqua_piana("acqua_torrente", [(x0 + 0.2, -wt / 2 - 0.25), (x1 - 0.2, -wt / 2 - 0.25), (x1 - 0.2, wt / 2 + 0.25), (x0 + 0.2, wt / 2 + 0.25)], zb + 0.28,
                                SEME + 19, colore=(0.05, 0.1, 0.09), torbida=0.5, onde=0.006, anelli=[(0.2, 0.1, 1.2)]))
        # pavimento di tavole sopra il ritrecine (palco della macina) con la botola
        for k_ in range(int((Ws - 2 * SPs) / 0.24)):
            y_ = -Ws / 2 + SPs + 0.12 + 0.24 * k_
            if abs(y_) < 0.3: continue
            G.asse(L, "asse", [-Ls / 2 + SPs, y_, 0.0], [Ls / 2 - SPs, y_, 0.0], 0.23, 0.05, [0, 0, 1], SEME + 320 + k_, smusso=0.005)
        for sg in (-1, 1): G.asse(L, "asse", [-Ls / 2 + SPs, sg * 0.42, -0.14], [Ls / 2 - SPs, sg * 0.42, -0.14], 0.2, 0.22, [0, 0, 1], SEME + 340 + sg)
        if "paratoia" in parti: stati["paratoia"] = "serranda sulla doccia"; G.asse(L, "pale", [P0[0] + 1.2, -0.05, zl0 + 0.05], [P0[0] + 1.2, -0.05, zl0 + 0.45], 0.3, 0.04, [1, 0, 0], SEME + 350)
        if "scaricatore_laterale" in parti: stati["scaricatore_laterale"] = "non si applica alla ruota orizzontale: l'acqua in più passa nel torrente"
        agganci["macina"] = {"albero": [0, 0, 1], "centro_albero": [0, 0, round(zr, 2)], "quota_palco": 0.0, "nota": "trasmissione diretta: il palo del ritrecine è il fuso della macina"}
        ruota_info = {"diametro": round(Dr, 2), "pale": npr}
        ext = (x0, x1, y0, y1)

    # ============================================================================ MULINO A VENTO A CAVALLETTO (Bourn)
    if VENTO:
        Lb = R.misura("vento_corpo_lungo"); Wb = R.misura("vento_corpo_largo"); Htot = R.misura("vento_alto_al_colmo")
        pl = R.misura("palo_lato"); cl = R.misura("crociera_lunga"); ang = math.radians(R.misura("inclinazione_albero_vento"))
        zc = 0.55                                                           # crociere su piedi di pietra
        zcr = Htot * 0.36                                                  # testa del palo (corona) dove poggia il corpo
        Hb = Htot - zcr - 1.3                                              # corpo: fianchi; sopra il tetto
        ruota_c = float(R.caso("orient").uniform(-0.6, 0.6))              # verso del vento: il corpo gira sul palo
        cz_, sz_ = math.cos(ruota_c), math.sin(ruota_c)
        def Rz(p): p = np.asarray(p, float); return np.array([cz_ * p[0] - sz_ * p[1], sz_ * p[0] + cz_ * p[1], p[2]])
        L.materiale("tavole", G.t_legno(SEME + 9, E.materiale("legno-abete"), stato_legno * 1.1, tile=(0.3, 2.0)))
        L.materiale("tela", t_tela(SEME + 11))
        # piedi e crociere
        for k_, th in enumerate((0.0, math.pi / 2)):
            d_ = np.array([math.cos(th + 0.3), math.sin(th + 0.3), 0])
            G.asse(L, "palo", -d_ * cl / 2 + [0, 0, zc + 0.15 * k_], d_ * cl / 2 + [0, 0, zc + 0.15 * k_], 0.3, 0.3, [0, 0, 1], SEME + 400 + k_, smusso=0.02, storta=0.01)
            for sg in (-1, 1):
                p_ = d_ * sg * (cl / 2 - 0.35)
                aggiungi(E.blocco_pietra(f"piede{k_}{sg}", (p_[0], p_[1], (zc - 0.15 + 0.15 * k_) / 2), 0.7, 0.7, zc - 0.15 + 0.15 * k_, PI, SEME + 410 + 2 * k_ + sg, ruota_z=th + 0.3))
                # puntoni (quarterbars) dalla crociera al palo
                G.asse(L, "palo", p_ * 0.92 + [0, 0, zc + 0.3 + 0.15 * k_], [p_[0] * 0.08, p_[1] * 0.08, zcr * 0.62], 0.22, 0.22, [0, 0, 1], SEME + 420 + 2 * k_ + sg, smusso=0.015)
        G.asse(L, "palo", [0, 0, zc - 0.05], [0, 0, zcr], pl, pl, [1, 0, 0], SEME + 430, smusso=0.03)        # palo maestro
        G.estrudi(L, "ferro", np.array([[0, 0, zcr * 0.6], [0, 0, zcr * 0.6 + 0.08]]), G.rettangolo(pl + 0.03, pl + 0.03, 0.005), su=[1, 0, 0])
        # corpo: telaio di travi + tavole a coltello (verticali) sui fianchi, colmo ripido (Bourn)
        z0b = zcr + 0.45
        cornici = []
        for sx in (-1, 1):
            for sy in (-1, 1):
                p_ = Rz([sx * Lb / 2, sy * Wb / 2, 0])
                G.asse(L, "palo", [p_[0], p_[1], z0b - 0.35], [p_[0], p_[1], z0b + Hb], 0.2, 0.2, Rz([1, 0, 0]), SEME + 440 + sx * 2 + sy, smusso=0.01)
        G.asse(L, "palo", Rz([0, -Wb / 2 - 0.1, z0b - 0.28]), Rz([0, Wb / 2 + 0.1, z0b - 0.28]), 0.42, 0.46, Rz([0, 0, 1]), SEME + 450, smusso=0.02)   # trave a corona
        for k_, (side, Lw, nrm) in enumerate((("S", Lb, [0, -1, 0]), ("N", Lb, [0, 1, 0]), ("E", Wb, [1, 0, 0]), ("W", Wb, [-1, 0, 0]))):
            nt_ = int(Lw / 0.2)
            for i in range(nt_):
                u = -Lw / 2 + (i + 0.5) * Lw / nt_
                if side in ("S", "N"): p_ = [u, (Wb / 2 + 0.03) * nrm[1], 0]
                else: p_ = [(Lb / 2 + 0.03) * nrm[0], u, 0]
                top = z0b + Hb if side in ("S", "N") else z0b + Hb + (Wb / 2 - abs(u)) * math.tan(math.radians(58))
                if side == "W" and abs(u) < 0.45 and True: continue          # porta di dietro
                q0 = Rz([p_[0], p_[1], z0b - 0.15]); q1 = Rz([p_[0], p_[1], top])
                G.asse(L, "tavole", q0, q1, Lw / nt_ - 0.004, 0.03, Rz(nrm), SEME + 460 + k_ * 60 + i, smusso=0.004, storta=0.003)
        # tetto ripido di tavole (colmo lungo x, cioè dal davanti al dietro)
        pend = math.radians(58); hr = (Wb / 2 + 0.15) * math.tan(pend)
        for sg in (-1, 1):
            nb = int((Lb + 0.3) / 0.18)
            for i in range(nb):
                x_ = -Lb / 2 - 0.15 + (i + 0.5) * (Lb + 0.3) / nb
                G.asse(L, "tavole", Rz([x_, sg * (Wb / 2 + 0.15), z0b + Hb - 0.05]), Rz([x_, 0.0, z0b + Hb + hr - 0.03]), (Lb + 0.3) / nb - 0.004, 0.03,
                       Rz([0, sg * math.sin(pend), math.cos(pend)]), SEME + 700 + i + 100 * (sg > 0), smusso=0.004)
        # porta, ballatoio e scala sul dietro; timone fino a terra
        G.asse(L, "asse", Rz([-Lb / 2 - 0.04, 0, z0b - 0.05]), Rz([-Lb / 2 - 0.04, 0, z0b + 1.75]), 0.9, 0.05, Rz([1, 0, 0]), SEME + 900, smusso=0.005)
        sc_len = math.hypot(z0b - 0.2, 3.2); base = Rz([-Lb / 2 - 3.6, 0, 0])
        for sg in (-1, 1):
            G.asse(L, "palo", base + Rz([0, sg * 0.42, 0]), Rz([-Lb / 2 - 0.1, sg * 0.42, z0b - 0.2]), 0.18, 0.09, Rz([0, 1, 0]), SEME + 910 + sg, smusso=0.01)
        ng_ = int(sc_len / 0.28)
        for i in range(1, ng_):
            t_ = i / ng_; c_ = base + (Rz([-Lb / 2 - 0.1, 0, z0b - 0.2]) - base) * t_
            G.asse(L, "asse", c_ + Rz([0, -0.44, 0]), c_ + Rz([0, 0.44, 0]), 0.22, 0.04, [0, 0, 1], SEME + 920 + i)
        G.asse(L, "palo", Rz([-Lb / 2, 0, z0b + 0.2]), Rz([-Lb / 2 - 4.8, 0, 0.35]), 0.22, 0.22, Rz([0, 1, 0]), SEME + 950, smusso=0.015, storta=0.02)   # timone
        G.tornio(L, "asse", [(0.0, -0.05), (0.32, -0.05), (0.32, 0.05), (0.0, 0.05)], (0, 0, 0), k=18)
        V_, F_, UV_ = L.dati["asse"][-1]; Rm = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]]) @ np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1]])
        L.dati["asse"][-1] = (V_ @ Rm.T @ np.array([[cz_, sz_, 0], [-sz_, cz_, 0], [0, 0, 1]]) + Rz([-Lb / 2 - 4.8, 0, 0.32]), F_, UV_)
        # albero delle pale: esce dal davanti (+x), sale di «ang», testa di ferro; quattro pale (antenne, stecche, tela)
        alza_c = 0.0
        zt = z0b + Hb - 0.25; hub = Rz([Lb / 2 + 0.55, 0, zt + 0.55 * math.tan(ang)])
        ax_ = Rz([math.cos(ang), 0, math.sin(ang)]); ax_ /= np.linalg.norm(ax_)
        G.estrudi(L, "albero", np.array([Rz([Lb / 2 - 1.4, 0, zt - 1.95 * math.tan(ang)]), hub]), G.tondo(0.2, 8), su=[0, 0, 1])
        G.estrudi(L, "ferro", np.array([hub - ax_ * 0.05, hub + ax_ * 0.45]), G.tondo(0.26, 12), su=[0, 0, 1])
        Lp = R.misura("pala_lunga"); Bp = R.misura("pala_larga"); Lp = min(Lp, hub[2] + alza_c - 1.1)   # le punte passano sopra il poggio
        e1 = np.cross(ax_, [0, 0, 1]); e1 /= np.linalg.norm(e1); e2 = np.cross(ax_, e1)
        fase = float(R.caso("fase").uniform(0, math.pi / 2)); cpa = hub + ax_ * 0.25
        for i in range(4):
            th = fase + i * math.pi / 2; d_ = math.cos(th) * e1 + math.sin(th) * e2; lat = np.cross(ax_, d_)
            G.asse(L, "palo", cpa - d_ * 0.2, cpa + d_ * Lp, 0.24, 0.2, ax_, SEME + 1000 + i, smusso=0.02)                      # antenna
            r_in = Lp * 0.22; nst = int((Lp - r_in) / 0.45)
            for k_ in range(nst + 1):                                         # stecche (sail bars)
                c_ = cpa + d_ * (r_in + k_ * (Lp - r_in) / nst) + ax_ * 0.12
                G.asse(L, "asse", c_ - lat * 0.18, c_ + lat * Bp, 0.05, 0.04, ax_, SEME + 1010 + i * 40 + k_)
            for off in (Bp * 0.5, Bp):                                        # correnti (hemlaths)
                G.asse(L, "asse", cpa + d_ * r_in + lat * off + ax_ * 0.16, cpa + d_ * Lp + lat * off + ax_ * 0.16, 0.06, 0.05, ax_, SEME + 1090 + i * 3 + int(off == Bp))
            if vele == "tela_tesa":
                nu_, nv_ = 6, 18; uu = np.linspace(0.02, Bp - 0.02, nu_); vv = np.linspace(r_in + 0.05, Lp - 0.1, nv_)
                Pg = np.array([[cpa + d_ * v + lat * u + ax_ * (0.2 + 0.05 * math.sin(math.pi * (u / Bp)) * (1 - 0.3 * (v - r_in) / Lp)) for v in vv] for u in uu])
                UVg = np.stack(np.meshgrid(uu, vv, indexing="ij"), -1)
                G.foglio(L, "tela", nu_, nv_, Pg, UVg)
                Pg2 = Pg + ax_ * 0.004; G.foglio(L, "tela", nu_, nv_, Pg2[::-1], UVg[::-1])
            elif vele == "tela_avvolta":
                P_ = np.array([cpa + d_ * v + lat * Bp * 0.82 + ax_ * 0.22 for v in np.linspace(r_in + 0.05, Lp - 0.2, 14)])
                s_ = 0.8 + 0.2 * np.sin(np.linspace(0, 12, 14))
                G.estrudi(L, "tela", P_, G.tondo(0.09, 10, 0.08, SEME + i), scala=s_)
                for k_ in range(4):
                    c_ = cpa + d_ * (r_in + 0.5 + k_ * (Lp - r_in - 0.8) / 3) + lat * Bp * 0.82 + ax_ * 0.22
                    G.estrudi(L, "corda", np.array([c_ - d_ * 0.02, c_ + d_ * 0.02]), G.tondo(0.105, 10), su=ax_)
        def quota(X, Y): return 0.9 * np.exp(-(X ** 2 + Y ** 2) / (2 * 9.0 ** 2)) - 0.9 * np.exp(-1.0)
        def bagnato_f(X, Y, Z): return 0 * Z
        x0, x1, y0, y1 = -11, 11, -11, 11
        aggiungi(terreno("terreno", x0, x1, y0, y1, quota, bagnato_f, SEME * 10 + 20, du=0.03))
        # i piedi poggiano sul poggio: alzo tutto di quanto sale il terreno al centro
        alza = 0.9 - 0.9 * math.exp(-1.0)
        ruota_info = {"pale": 4, "pala_lunga": round(Lp, 2), "corpo": [round(Lb, 2), round(Wb, 2)], "alto": round(Htot, 2)}
        if "scala_esterna" in parti: stati["scala_esterna"] = "la scala del mulino a vento è sempre sul dietro"
        ext = (x0, x1, y0, y1)

    # ============================================================================ attorno
    stato_att = "costruito"
    x0, x1, y0, y1 = ext
    try:
        if attorno == "fiume_e_salici":
            for k_, (px, py) in enumerate(((x0 + 2.5, y1 - 2.0), (x1 - 3.0, y1 - 1.5))):
                E.lancia("albero.py", SEME * 10 + 500 + k_, os.path.join(PARTI, f"albero{k_}"), {})
                aggiungi(E.importa(os.path.join(PARTI, f"albero{k_}", "albero.blend"), ("",), ("suolo", "terreno"), sposta=(px, py, 0), prefisso=f"albero{k_}_"))
        elif attorno == "carro_e_sacchi":
            E.lancia("carro.py", SEME * 10 + 510, os.path.join(PARTI, "carro"), {})
            aggiungi(E.importa(os.path.join(PARTI, "carro", "carro.blend"), ("",), ("suolo", "terreno", "pavimento"), sposta=(x0 + 4.0, y0 + 2.5, 0), ruota_z=0.3, prefisso="carro_"))
            for k_ in range(3):
                E.lancia("sacco.py", SEME * 10 + 520 + k_, os.path.join(PARTI, f"sacco{k_}"), {})
                aggiungi(E.importa(os.path.join(PARTI, f"sacco{k_}", "sacco.blend"), ("",), ("suolo", "terreno", "pavimento"), sposta=(x0 + 6.0 + 0.5 * k_, y0 + 1.6 + 0.2 * (k_ % 2), 0), ruota_z=k_, prefisso=f"sacco{k_}_"))
        elif attorno == "macine_vecchie_appoggiate":
            Dm = R.misura("macina_diametro"); px = (x0 + 3.0) if not ACQUA_V else -Lc / 4
            py = (y0 + 3.0) if not ACQUA_V else -Wc / 2 - 0.25
            for k_ in range(2):
                pr = [(0.08, -0.14), (Dm / 2, -0.15), (Dm / 2 + 0.01, 0.0), (Dm / 2, 0.15), (0.08, 0.14)]
                G.tornio(L, "pietra", pr, (0, 0, 0), k=36, seme=SEME + 530 + k_, irr=0.01)
                V_, F_, UV_ = L.dati["pietra"][-1]; tilt = math.radians(75 - 8 * k_)
                Rx = np.array([[1, 0, 0], [0, math.cos(tilt), -math.sin(tilt)], [0, math.sin(tilt), math.cos(tilt)]])
                L.dati["pietra"][-1] = (V_ @ Rx.T + np.array([px + k_ * (Dm * 0.9), py - 0.18 * k_, Dm / 2 * math.sin(tilt) + 0.05]), F_, UV_)
        elif attorno == "aia":
            stato_att = "costruito (terra battuta nel terreno)"
        elif attorno == "steccato":
            E.lancia("recinzione.py", SEME * 10 + 540, os.path.join(PARTI, "steccato"), {"tipo": "steccato_a_tavole"})
            aggiungi(E.importa(os.path.join(PARTI, "steccato", "recinzione.blend"), ("",), ("suolo", "terreno"), sposta=(x0 + 3.0, y0 + 2.0, 0), prefisso="steccato_"))
    except Exception as e:
        stato_att = "non costruito (" + str(e)[:100] + ")"; avvisi.append("attorno: " + str(e)[:200])

    # ---- farina sulla porta: velo bianco sul suolo davanti alla porta del corpo
    if "farina_sulla_porta" in addosso:
        if ACQUA_V and agganci.get("corpo", {}).get("porte"):
            pc = agganci["corpo"]["porte"][0]["centro"]; nn = agganci["corpo"]["porte"][0].get("n", [0, -1])
        elif ORIZ: pc = [Ls * 0.42 - Ls / 2, -Ws / 2]; nn = [0, -1]
        else: pc = list(Rz([-Lb / 2 - 3.8, 0, 0])[:2]); nn = [-1, 0]
        du_ = 0.01; U, V = np.meshgrid(np.arange(0, 2.0, du_), np.arange(0, 1.6, du_), indexing="ij")
        dens = smooth(1.0, 0.0, np.hypot((U - 1.0) / 1.0, V / 1.4)) * smooth(0.3, 0.9, vrum(U.shape, 12, SEME + 600) + 0.5)
        col = lin(np.array([0.86, 0.84, 0.78])) * (0.9 + 0.1 * vrum(U.shape, 3, SEME + 601)[..., None]) * np.ones(U.shape + (3,))
        tn = np.array([nn[1] * -1, nn[0]]) if True else None
        O = np.array([pc[0] - 1.0 * tn[0], pc[1] - 1.0 * tn[1], 0.012]); ex = np.array([tn[0], tn[1], 0]); ey = np.array([nn[0], nn[1], 0])
        if np.cross(ex, ey)[2] < 0: ey = -ey
        aggiungi(E.piano("farina", O, ex, ey, U, V, 0.0005 * dens, col, 0.5, maschera=dens > 0.15, ruvido=1.0, normali=False))
        stati["farina_sulla_porta"] = "costruito"

    # ============================================================================ salvataggio e registro
    aggiungi(L.costruisci("mulino"))
    if VENTO:
        for o in bpy.context.scene.objects:
            if not o.name.startswith("terreno"): o.location.z += alza
    if ACQUA_V and posizione != "sul_fianco" and stati.get("paratoia_ruotata"):
        stati["paratoia"] = "costruita sulla gora"
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "mulino.blend"))
    mesh = [o for o in bpy.context.scene.objects if o.type == "MESH" and not o.name.startswith(("terreno", "albero", "acqua"))]
    lo_, hi_ = E.ingombro(mesh)
    gr = REG["variabili"]["gruppi"]
    def voce(nome, valore, st=None):
        if st is None: st = "non si applica" if valore in (None, [], "non_si_applica") else "costruito"
        nc = ["pale_mancanti"] if nome == "addosso" else []
        return {"variabile": gr[nome], "valore": valore, "stato": st, "valori_non_costruibili": nc}
    st_parti = "; ".join(f"{p}: {stati.get(p, 'costruito')}" for p in parti) if parti else None
    st_add = "; ".join(f"{p}: {stati.get(p, 'costruito')}" for p in addosso) if addosso else None
    R.registro["scelte"].update({"tipo": tipo, "posizione_ruota": posizione, "corpo": corpo, "canale": canale, "vele": vele, "parti": parti,
                                 "addosso": addosso, "attorno": attorno, "muro": muro_s, "copertura": copertura, "legno_ruota": legno_r})
    R.registro["misure"].update({k: v for k, v in ruota_info.items() if isinstance(v, (int, float))})
    R.registro["variabili"] = {"tipo": voce("tipo", tipo), "posizione_ruota": voce("posizione_ruota", posizione), "corpo": voce("corpo", corpo),
                               "canale": voce("canale", canale), "vele": voce("vele", vele), "parti": voce("parti", parti, ("costruito" if parti else None) and ("costruito" if not st_parti or "non " not in st_parti else st_parti)),
                               "addosso": voce("addosso", addosso, ("costruito" if addosso and not any(p == "pale_mancanti" for p in addosso) else ("non costruibile: pale mancanti senza foto" if addosso else None))),
                               "attorno": voce("attorno", attorno, stato_att), "muro": voce("muro", muro_s), "manto": voce("manto", copertura),
                               "legno_ruota": voce("legno_ruota", legno_r)}
    q = lambda v: (", ".join(v) if isinstance(v, list) else str(v)).replace("_", " ") if v not in (None, "non_si_applica") else ""
    righe = [f"{hi_[0] - lo_[0]:.1f} × {hi_[1] - lo_[1]:.1f} m, alto {hi_[2] - (alza if VENTO else 0):.1f} m",
             " · ".join(x for x in (q(tipo), q(posizione), (f"ruota {ruota_info.get('diametro')} m" if ruota_info.get("diametro") else "")) if x),
             " · ".join(x for x in (q(corpo), q(canale), q(vele)) if x),
             " · ".join(x for x in (q(muro_s), q(copertura), "legno di " + legno_r) if x)]
    json.dump({"seme": SEME, "tipo": tipo, "regole": R.registro, "avvisi": avvisi, "righe_pezzo": righe, "agganci": agganci, "ruota": ruota_info,
               "ingombro_m": [round(float(hi_[0] - lo_[0]), 2), round(float(hi_[1] - lo_[1]), 2), round(float(hi_[2]), 2)]},
              open(os.path.join(OUT, "mulino.json"), "w"), indent=1, ensure_ascii=False, default=float)
    print("MULINO OK", tipo, posizione, corpo, canale, vele, parti, addosso, attorno, muro_s, copertura, legno_r, *avvisi)
