# Annessi rustici del cortile (villaggio medievale, thread «Creare annessi e cortili del villaggio», 25/12).
# Uso a sé:  python3 annesso.py SEME CARTELLA       con ANNESSO=pollaio (o i lanciatori codice/pollaio.py, porcile.py…)
#            SCHEDE='{"tipo":"casotto_su_pali","tetto":"paglia","lusso":0.2}'  fissa le scelte come una ricetta
#   -> CARTELLA/<pezzo>.blend + <pezzo>.json (registro: scelte, misure, variabili con stato, righe dell'etichetta)
# Struttura minima nel codice (per ogni annesso): pianta, telaio (pali, correnti), pareti, tetto, aperture; più ciò che sta
# dentro, addosso e attorno. Frequenze, «sposta» e coerenze dalla scheda ricerca-reale/schede-variabili/<pezzo>.json;
# misure di partenza nella stessa scheda; numeri del motore in regole/<pezzo>.json. Facciata davanti verso y<0, suolo a z=0.
# Geometria e trame: codice/annesso_geo.py (accumulatore per materiale, trame ripetibili in metri veri).
import math, os, sys, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import annesso_geo as G
from annesso_geo import lin, smooth


# ============================================================================ pezzi comuni a più annessi
class Cortile:
    """Contesto di un annesso: seme, scelte, materiali, accumulatore. I metodi costruiscono le parti comuni."""
    def __init__(self, L, seme, stato, legno_mat, PI, rng):
        self.L, self.seme, self.stato, self.LG, self.PI, self.rr = L, seme, stato, legno_mat, PI, rng
        self.k = 0
        st = {"nuovo": 0.15, "stagionato": 1.0, "logoro": 1.9}[stato]; self.st = st
        b = legno_mat["colori"]
        L.materiale("verga", G.t_corteccia_verga(seme + 1, [0.42, 0.34, 0.26], st))
        L.materiale("verga2", G.t_corteccia_verga(seme + 2, [0.36, 0.29, 0.22], st))
        L.materiale("verga3", G.t_corteccia_verga(seme + 3, [0.47, 0.4, 0.31], st))
        L.materiale("palo_corteccia", G.t_corteccia_palo(seme + 4, [0.38, 0.31, 0.25], st))
        L.materiale("palo", G.t_legno(seme + 5, legno_mat, st * 1.2, tile=(0.3, 1.0), nu=192, nv=640))
        L.materiale("asse", G.t_legno(seme + 6, legno_mat, st))
        L.materiale("asse2", G.t_legno(seme + 7, {**legno_mat, "colori": {k: list(np.array(v) * 0.9) for k, v in b.items()}}, st))
        L.materiale("pietra", G.t_pietra(seme + 8, PI))
        self.calce = False
        L.materiale("cuoio", G.t_tinta([0.24, 0.15, 0.09], 0.6))
        L.materiale("corda", G.t_tinta([0.55, 0.46, 0.32], 0.9))
        L.materiale("paglia_filo", G.t_tinta([0.74, 0.6, 0.33], 0.9))
        L.materiale("erba", G.t_erba(seme + 9))
        L.materiale("piuma", G.t_tinta([0.86, 0.84, 0.78], 0.9))
        L.materiale("piuma2", G.t_tinta([0.45, 0.3, 0.18], 0.9))

    def n(self): self.k += 1; return self.seme * 1000 + self.k
    def verga_mat(self): return ["verga", "verga2", "verga3"][self.rr.integers(3)]

    # ---------------------------------------------------------------- palo infisso (tondo o squadrato), un po' storto se logoro
    def palo(self, base, alto, r, squadrato=False, corteccia=True, inclina=None):
        base = np.asarray(base, float); rr = self.rr
        inc = np.array(inclina if inclina is not None else [rr.normal(0, 0.008 + 0.012 * self.st), rr.normal(0, 0.008 + 0.012 * self.st), 0])
        top = base + np.array([0, 0, alto]) + inc * alto
        if squadrato:
            G.asse(self.L, "palo", base - [0, 0, 0.05], top, r * 1.8, r * 1.8, [1, 0, 0], self.n(), smusso=0.01, storta=0.006)
        else:
            P = base + np.linspace(-0.05, 1, 10)[:, None] * (top - base) + np.c_[np.sin(np.linspace(0, 3, 10) * rr.uniform(0.5, 1.5)) * 0.008, np.zeros(10), np.zeros(10)]
            G.verga(self.L, "palo_corteccia" if corteccia else "palo", P, r, self.n(), rastrema=0.15, k=10)
        return top

    # ---------------------------------------------------------------- graticcio: paletti ritti e verghe intrecciate
    def graticcio(self, A, B, z0, z1, nrm, fitto=True, buchi=(), sfondato=None, r_pal=None, passo=None, sporge=(0.04, 0.04), cima=None, r_verga=None):
        """Parete di graticcio fra i punti A e B (x, y) da z0 a z1 (z1 numero o funzione di s, per i timpani).
        nrm = verso fuori. buchi = [(s0, s1, za, zb)] (verghe tagliate, paletti fermi). sfondato = (s, z, rs, rz) rottura.
        Restituisce lo spessore (per l'intonaco)."""
        L, rr = self.L, self.rr; A = np.asarray(A, float); B = np.asarray(B, float)
        d = B - A; Lp = float(np.linalg.norm(d)); d = d / Lp; nrm = np.asarray(nrm, float)
        alto = (lambda s: np.full(np.shape(s), z1, float)) if not callable(z1) else z1
        def p(s, z, nn): return np.stack([A[0] + d[0] * s + nrm[0] * nn, A[1] + d[1] * s + nrm[1] * nn, z], -1)
        r_p = r_pal or (0.016 if fitto else 0.02); passo = passo or (rr.uniform(0.24, 0.32) if fitto else rr.uniform(0.17, 0.24))
        npal = max(2, int(round(Lp / passo)) + 1); sp = np.linspace(0.03, Lp - 0.03, npal); passo = sp[1] - sp[0]
        def nel_buco(s, z):
            for (s0, s1, za, zb) in buchi:
                if s0 <= s <= s1 and za <= z <= zb: return True
            return False
        def rotto(s, z):
            # rottura vera di un graticcio (foto di graticci sfondati): ogni fila si spezza in un punto suo, non a ellisse;
            # le file di mezzo mancano per un tratto più lungo, ai bordi della rottura qualche verga resta intera
            if not sfondato: return False
            cs, cz, rs, rz = sfondato; t = (z - cz) / rz
            if abs(t) >= 1: return False
            h = math.sin(z * 913.7) * 43758.5453; h = h - math.floor(h); h2 = math.sin(z * 377.1) * 12345.678; h2 = h2 - math.floor(h2)
            if abs(t) > 0.6 and h < 0.35: return False
            w = rs * math.sqrt(1 - t * t) * (0.5 + 0.9 * h); c = cs + rs * 0.5 * (h2 - 0.5)
            return abs(s - c) < w
        # paletti
        for k, s in enumerate(sp):
            top = float(alto(s)) + (0.03 if cima is None else cima)
            zs = [z0 - 0.08, top]
            for (s0, s1, za, zb) in buchi:
                if s0 - r_p <= s <= s1 + r_p: zs = [z0 - 0.08, za] if za > z0 + 0.05 else None; top_ = [zb, top]; break
            segs = [zs] if zs else []
            if any(s0 - r_p <= s <= s1 + r_p for (s0, s1, za, zb) in buchi): segs.append([[zb for (s0, s1, za, zb) in buchi if s0 - r_p <= s <= s1 + r_p][0], top])
            for za_, zb_ in segs:
                if zb_ - za_ < 0.05: continue
                nz = max(3, int((zb_ - za_) / 0.1)); zz = np.linspace(za_, zb_, nz)
                P = p(np.full(nz, s) + rr.normal(0, 0.004, nz).cumsum() * 0.3, zz, np.zeros(nz) + rr.normal(0, 0.003))
                G.verga(L, self.verga_mat(), P, r_p * rr.uniform(0.85, 1.15), self.n(), rastrema=0.2, k=7)
        # verghe: file sovrapposte, ognuna passa davanti e dietro i paletti a file alterne; verghe di 1,2-2,4 m sfalsate
        z = z0 + 0.02; j = 0; spess = r_p
        while True:
            rv = rr.uniform(*r_verga) if r_verga else (rr.uniform(0.006, 0.011) if fitto else rr.uniform(0.007, 0.012))
            z += rv * (1.85 if fitto else 1.0)
            if z > float(np.max(alto(sp))) - rv: break
            if not fitto: z += rr.uniform(0.035, 0.09) * (2.2 if r_verga else 1.0)
            # tratto della fila dentro la parete (timpano: solo dove la cima è più alta)
            ss = np.arange(-sporge[0], Lp + sporge[1] + 1e-6, 0.025)
            dentro = alto(np.clip(ss, 0, Lp)) - rv > z
            if not dentro.any(): j += 1; continue
            s_a, s_b = ss[dentro][0], ss[dentro][-1]
            pos = s_a - rr.uniform(0, 1.2)
            while pos < s_b:
                lung = rr.uniform(1.2, 2.4); s0, s1 = max(pos, s_a), min(pos + lung, s_b); pos += lung - rr.uniform(0.0, 0.25)
                if s1 - s0 < 0.08: continue
                s_ = np.arange(s0, s1 + 1e-6, 0.034)
                if len(s_) < 3: continue
                amp = r_p + rv
                fase = math.pi * (j % 2)
                nn = amp * np.cos(math.pi * (s_ - sp[0]) / passo + fase) * 0.92
                zz = z + 0.003 * np.sin(s_ * rr.uniform(3, 7) + rr.uniform(0, 6)) + (z0 - z) * 0
                # tagli: buchi e sfondato spezzano la verga
                ok = np.array([not nel_buco(a, z) and not rotto(a, z) for a in s_])
                tratti = np.split(np.arange(len(s_)), np.where(np.diff(ok.astype(int)) != 0)[0] + 1)
                for tr in tratti:
                    if not ok[tr[0]] or len(tr) < 2: continue
                    P = p(s_[tr], zz[tr], nn[tr])
                    if sfondato and (rotto(s_[tr[0]] - 0.03, z) or rotto(s_[tr[-1]] + 0.03, z)):
                        # punta spezzata: si piega verso fuori e si sfilaccia (foto di graticci rotti: verghe spezzate, punte storte)
                        P = P.copy()
                        for e_ in ([0, 1] if rotto(s_[tr[0]] - 0.03, z) else []) + ([-1, -2] if rotto(s_[tr[-1]] + 0.03, z) else []):
                            P[e_] = P[e_] + nrm * rr.uniform(0.01, 0.05) + np.array([0, 0, -rr.uniform(0, 0.03)])
                    G.verga(L, self.verga_mat(), P, rv, self.n(), rastrema=0.35, k=5)
                    spess = max(spess, amp + rv)
            j += 1
        return spess

    def intonaco(self, A, B, z0, z1, nrm, spess, nome="argilla", buchi=(), lati=(1, -1), staccato=0.0, sfondato=None):
        """Intonaco di argilla sui due lati del graticcio: foglio a campo di altezze (grumi), bordo irregolare, chiazze
        staccate (staccato 0-1) dove si vedono le verghe sotto; nei buchi niente intonaco."""
        L, rr = self.L, self.rr; A = np.asarray(A, float); B = np.asarray(B, float)
        d = B - A; Lp = float(np.linalg.norm(d)); d = d / Lp; nrm = np.asarray(nrm, float)
        alto = (lambda s: np.full(np.shape(s), z1, float)) if not callable(z1) else z1
        du = 0.03; S, Z = np.meshgrid(np.arange(0, Lp + 1e-6, du), np.arange(z0, float(np.max(alto(np.array([0, Lp / 2, Lp])))) + 1e-6, du), indexing="ij")
        H = np.minimum(Z, alto(S) - 0.01)
        nu, nv = S.shape
        g = G.rumore(nu, nv, 6, 6, self.n()) * 0.6 + G.rumore(nu, nv, 2, 2, self.n()) * 0.4
        for lato in lati:
            off = lato * (spess + 0.012 + 0.006 * g)
            P = np.stack([A[0] + d[0] * S + nrm[0] * off, A[1] + d[1] * S + nrm[1] * off, H], -1)
            m = np.ones(S.shape, bool)
            for (s0, s1, za, zb) in buchi: m &= ~((S > s0 - 0.01) & (S < s1 + 0.01) & (Z > za - 0.01) & (Z < zb + 0.01))
            if lato > 0 and staccato > 0:
                m &= G.rumore(nu, nv, 9, 9, self.n()) < 2.3 - 1.6 * staccato
            if sfondato:
                cs, cz, rs, rz = sfondato; q_ = G.rumore(nu, nv, 4, 4, self.n())
                m &= ((S - cs) / (rs * 1.5)) ** 2 + ((Z - cz) / (rz * 1.6)) ** 2 > 1 + 0.35 * q_          # intonaco caduto attorno, bordo frastagliato
            idx = np.arange(nu * nv).reshape(nu, nv)
            F = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1)
            mc = m[:-1, :-1] & m[1:, :-1] & m[1:, 1:] & m[:-1, 1:]
            F = F[mc].reshape(-1, 4)
            if lato < 0: F = F[:, ::-1]
            if len(F): L.aggiungi(nome, P.reshape(-1, 3), F, np.stack([S, Z], -1).reshape(-1, 2))

    def assito(self, A, B, z0, z1, nrm, verticale=True, buchi=(), larghe=(0.14, 0.26), spessa=0.022, fuga=(0.0, 0.012), mat="asse", sfondato=None):
        """Parete di assi su due correnti (dentro): verticali con fughe, oppure orizzontali sovrapposte (a scandola)."""
        L, rr = self.L, self.rr; A = np.asarray(A, float); B = np.asarray(B, float)
        d = B - A; Lp = float(np.linalg.norm(d)); d = d / Lp; nrm = np.asarray(nrm, float)
        alto = (lambda s: np.full(np.shape(s), z1, float)) if not callable(z1) else z1
        def p(s, z, nn): return np.array([A[0] + d[0] * s + nrm[0] * nn, A[1] + d[1] * s + nrm[1] * nn, z])
        if verticale:
            s = 0.0
            while s < Lp - 0.02:
                w = min(rr.uniform(*larghe), Lp - s); sc = s + w / 2
                in_b = [b for b in buchi if b[0] < sc < b[1]]
                top = float(alto(np.clip(sc, 0, Lp))) + rr.uniform(-0.01, 0.01)
                segs = [(z0 - 0.02, top)] if not in_b else [(z0 - 0.02, in_b[0][2]), (in_b[0][3], top)]
                if sfondato and abs(sc - sfondato[0]) < sfondato[2] * 0.8 and rr.random() < 0.7:
                    segs = [(z0 - 0.02, sfondato[1] - sfondato[3] * rr.uniform(0.2, 0.9))]
                m = mat if rr.random() < 0.6 else "asse2"
                for za, zb in segs:
                    if zb - za > 0.04:
                        G.asse(L, m, p(sc, za, spessa / 2), p(sc, zb, spessa / 2), w - rr.uniform(*fuga), spessa, nrm, self.n(), storta=0.003)
                s += w
            for zc in (z0 + 0.12, min(float(np.min(alto(np.array([0.0, Lp])))) - 0.12, z0 + 1.6)):    # correnti dentro
                G.asse(L, "asse2", p(0.0, zc, -0.03), p(Lp, zc, -0.03), 0.08, 0.04, nrm, self.n())
        else:
            z = z0 - 0.02
            while z < float(np.max(alto(np.array([0.0, Lp / 2, Lp])))) - 0.03:
                w = rr.uniform(*larghe) * 0.9
                ss = np.linspace(0, Lp, 40); ok = alto(ss) > z + w * 0.5
                if ok.any():
                    sa, sb = ss[ok][0], ss[ok][-1]
                    segs = [(sa, sb)]
                    for (s0, s1, za, zb) in buchi:
                        if za < z + w / 2 < zb: segs = [(sa, s0), (s1, sb)]
                    for a_, b_ in segs:
                        if b_ - a_ > 0.05:
                            pend = np.array([0, 0, 1.0]) + nrm * 0.12; pend /= np.linalg.norm(pend)
                            c = z + w / 2; m = mat if rr.random() < 0.6 else "asse2"
                            G.asse(L, m, p(a_, c, spessa / 2 + 0.006), p(b_, c, spessa / 2 + 0.006), w, spessa, nrm + np.array([0, 0, -0.12]), self.n(), storta=0.002)
                z += w * 0.82
            for sc in (0.06, Lp - 0.06) + ((Lp / 2,) if Lp > 1.4 else ()):
                G.asse(L, "asse2", p(sc, z0, -0.03), p(sc, float(alto(sc)) - 0.03, -0.03), 0.06, 0.05, nrm, self.n())

    # ---------------------------------------------------------------- tetti
    def tetto(self, x0, x1, y0, y1, zg, pend, manto, forma="due_falde", sporto=(0.25, 0.2), alto_dietro=None, zavorra=False, muschio=False, rattoppo=False):
        """Tetto su una pianta x0..x1 × y0..y1 con gronda a quota zg. forma due_falde (colmo lungo x) o una_falda
        (scende verso y<0 dall'alto dietro). manto paglia | canna | scandole | assi | zolle. Restituisce la quota del colmo."""
        L, rr = self.L, self.rr; st = self.st
        T = math.tan(math.radians(pend)); sg, st_ = sporto
        if forma == "due_falde":
            yc = (y0 + y1) / 2; zc = zg + (yc - y0) * T
            falde = [(-1, y0, yc), (1, y1, yc)]
        else:
            zc = zg + (y1 - y0) * T; falde = [(-1, y0, y1)]
        # orditura: colmo, puntoni tondi, listelli (si vedono sotto lo sporto e dai timpani)
        X0, X1 = x0 - st_, x1 + st_
        if forma == "due_falde":
            G.verga(L, "palo_corteccia", np.linspace([X0 + 0.05, yc, zc - 0.05], [X1 - 0.05, yc, zc - 0.05], 12), 0.045, self.n(), rastrema=0.15, k=9)
        n_p = max(2, int((x1 - x0) / 0.55) + 1)
        for lato, ye, yi in falde:
            dir_ = 1 if yi > ye else -1
            for xp in np.linspace(x0 + 0.03, x1 - 0.03, n_p):
                a = np.array([xp, ye - dir_ * sg * 0.9, zg - sg * 0.9 * T]); b = np.array([xp, yi, zc - 0.04])
                G.verga(L, "palo_corteccia", np.linspace(a, b, 8), 0.03, self.n(), rastrema=0.2, k=8)
        # falde
        for lato, ye, yi in falde:
            dir_ = 1 if yi > ye else -1
            run = abs(yi - ye) + sg; Ls = run / math.cos(math.radians(pend))
            def base(u, s):                                                       # piano della falda (sotto il manto)
                y = ye - dir_ * sg + dir_ * s * math.cos(math.radians(pend)); z = zg - sg * T + s * math.sin(math.radians(pend))
                return np.stack([u, np.broadcast_to(y, np.shape(u)), np.broadcast_to(z, np.shape(u))], -1)
            nrm = np.array([0, -dir_ * math.sin(math.radians(pend)), math.cos(math.radians(pend))])
            self._manto(base, nrm, X0, X1, Ls, manto, lato, forma, zavorra, muschio, rattoppo, dir_)
        return zc

    def _manto(self, base, nrm, X0, X1, Ls, manto, lato, forma, zavorra, muschio, rattoppo, dir_):
        L, rr = self.L, self.rr; st = self.st
        W = X1 - X0
        if manto in ("paglia", "canna", "zolle"):
            th = {"paglia": rr.uniform(0.18, 0.26), "canna": rr.uniform(0.15, 0.2), "zolle": rr.uniform(0.09, 0.13)}[manto]
            nome = {"paglia": "paglia", "canna": "canna", "zolle": "zolla"}[manto]
            if nome not in L.mat:
                L.materiale(nome, G.t_paglia(self.n(), st, canna=(manto == "canna")) if manto != "zolle" else G.t_erba(self.n()))
                if muschio and manto != "zolle": L.mat[nome] = G.sporca(L.mat[nome], self.n(), [0.24, 0.3, 0.13], 0.55, macchia=40)
                L.materiale(nome + "_testa", G.t_paglia_teste(self.n(), st) if manto != "zolle" else G.t_terra(self.n(), razzolata=False, erba=0.3))
            du = 0.04; U, S = np.meshgrid(np.arange(X0, X1 + 1e-6, du), np.arange(0, Ls + 1e-6, du), indexing="ij")
            nu, nv = U.shape
            mac = G.rumore(nu, nv, 10, 6, self.n()) * (0.5 if manto == "zolle" else 1.0); sac = -0.04 * st * np.sin(np.pi * (U - X0) / W) * np.sin(np.pi * np.clip(S / Ls, 0, 1))   # si insella col tempo
            orlo = 1 + (0.12 * st if manto != "zolle" else 0.03) * G.rumore(nu, 1, 4, 1, self.n())[:, 0][:, None] * np.ones((1, nv))                                    # bordo di gronda sfrangiato
            # spessore: pieno in mezzo, arrotondato verso gronda e timpani (orli tondi della paglia)
            fs = smooth(0.0, 0.25, S) * 0.15 + 0.85; fu = 0.55 + 0.45 * smooth(0.0, 0.2, np.minimum(U - X0, X1 - U))
            if manto == "zolle": fs = fs * 0 + 1; fu = fu * 0 + 1
            orlo = 1 + (orlo - 1) * smooth(0.45, 0.0, S)                            # sfrangiato solo verso la gronda
            T_ = th * fs * fu * orlo + 0.01 * mac + sac
            P = base(U, S) + nrm * T_[..., None]
            G.foglio(L, nome, nu, nv, P, np.stack([U, S], -1))
            # sotto (in ombra) e bordi: gronda con le teste della paglia, timpani
            Pb = base(U, S); G.foglio(L, nome, nu, nv, Pb[:, ::-1], np.stack([U, S], -1)[:, ::-1])
            for k, (i, rev) in enumerate([(0, False)]):
                pass
            # bordo di gronda (s = 0) e di timpano (u = X0, X1) come strisce che chiudono lo spessore
            for lato_s in (0,):
                a = Pb[:, 0]; b = P[:, 0]; Q = np.stack([a, b], 1)
                G.foglio(L, nome + "_testa", nu, 2, Q[:, ::-1] if dir_ > 0 else Q, np.stack([U[:, 0:1].repeat(2, 1), np.c_[np.zeros(nu), T_[:, 0]]], -1))
            for iu in (0, nu - 1):
                a = Pb[iu]; b = P[iu]; Q = np.stack([a, b], 0)
                G.foglio(L, nome, 2, nv, Q if (iu == 0) == (dir_ > 0) else Q[::-1], np.stack([np.r_[0, th][:, None].repeat(nv, 1), S[0][None].repeat(2, 0)], -1))
            if forma == "una_falda":                                            # testa alta
                a = Pb[:, -1]; b = P[:, -1]; Q = np.stack([a, b], 1)
                G.foglio(L, nome + "_testa", nu, 2, Q if dir_ > 0 else Q[:, ::-1], np.stack([U[:, 0:1].repeat(2, 1), np.c_[np.zeros(nu), T_[:, -1]]], -1))
            if lato > 0 or forma == "una_falda":                                 # colmo: rotolo di paglia legato (o zolle accavallate)
                if forma == "due_falde":
                    top = (P[:, -1] + base(U[:, -1], S[:, -1]) * 0 + P[:, -1]) / 2
                    ys = top[:, 1]; c = np.c_[U[:, -1], np.zeros(nu) + top[:, 1] * 0 + top[:, 1], top[:, 2]]
                    c[:, 1] = np.mean(c[:, 1]) * 0 + (c[:, 1] - dir_ * 0)
                    yc_ = base(np.array([0.0]), np.array([Ls]))[0, 1]
                    zr_ = float(np.median(P[:, -1, 2])); c = np.c_[U[:, -1], np.full(nu, yc_), np.full(nu, zr_) + th * 0.1 + 0.015 * np.sin(np.linspace(0, 3, nu) + self.seme)]
                    G.estrudi(L, nome, c, G.tondo(th * 0.55, 14), scala=np.c_[np.ones(nu) * 1.5, np.ones(nu) * 0.65], su=[0, 0, 1], uv_giro=1.0)
                    if manto in ("paglia", "canna"):
                        # colmo legato alla maniera dei tetti di paglia: verghe lunghe lungo il colmo (due per lato) e cavicchi
                        # di nocciolo incrociati a losanga fra le due file (canonico: colmi «a blocco» con liggers e spars)
                        zr0 = c[0, 2]; rw = th * 0.55 * 1.5
                        for sgn in (-1, 1):
                            for q in (0.55, 0.95):
                                yy = yc_ + sgn * rw * q; zz = zr0 + th * 0.55 * 0.65 * math.sqrt(max(0.0, 1 - q * q)) - 0.004
                                G.verga(L, self.verga_mat(), np.c_[np.linspace(X0 + 0.06, X1 - 0.06, 12), np.full(12, yy), np.full(12, zz)], 0.008, self.n(), rastrema=0.1)
                            passo_ = rr.uniform(0.14, 0.2)
                            for k_, xb in enumerate(np.arange(X0 + 0.1, X1 - 0.15, passo_)):
                                a1 = np.array([xb, yc_ + sgn * rw * 0.55, zr0 + th * 0.3]); b1 = np.array([xb + passo_, yc_ + sgn * rw * 0.95, zr0 + th * 0.12])
                                if k_ % 2: a1, b1 = a1 + [passo_, 0, 0], b1 - [passo_, 0, 0]
                                G.verga(L, self.verga_mat(), np.linspace(a1, b1, 4), 0.005, self.n(), rastrema=0.2, k=5)
            if manto == "zolle":                                                  # ciuffi d'erba sulle zolle
                for _ in range(int(W * Ls * 60)):
                    u, s = rr.uniform(X0 + 0.05, X1 - 0.05), rr.uniform(0.05, Ls - 0.02)
                    iu, iv = int((u - X0) / du), int(s / du); c = P[min(iu, nu - 1), min(iv, nv - 1)]
                    self.ciuffo(c, nrm, rr.integers(3, 7), alto=rr.uniform(0.05, 0.16))
        elif manto == "scandole":
            nome = "scandola"
            if nome not in L.mat:
                t = G.t_legno(self.n(), self.LG, st + 0.6, tile=(0.15, 0.5), nu=128, nv=384)
                if muschio: t = G.sporca(t, self.n(), [0.26, 0.32, 0.14], 0.5, macchia=20)
                L.materiale(nome, t)
            # tavolato sotto, poi corsi di scandole dalla gronda in su: ogni scandola un'asse sottile, la testa sollevata
            for s0 in np.arange(0, Ls, 0.18):
                a = base(np.array([X0]), np.array([s0]))[0] + nrm * 0.01; b = base(np.array([X1]), np.array([s0]))[0] + nrm * 0.01
                G.asse(L, "asse2", a, b, 0.07, 0.02, nrm, self.n())
            esp = rr.uniform(0.11, 0.15); lun = esp * rr.uniform(2.6, 3.2); s = 0.0; riga = 0
            while s < Ls - 0.02:
                u = X0 - rr.uniform(0, 0.03)
                prima = True
                while u < X1:
                    w = min(rr.uniform(0.08, 0.17) * (0.5 if prima and riga % 2 else 1.0), X1 - u); prima = False
                    if w > 0.03:
                        s_top = min(s + lun, Ls + 0.02); tes = 0.012 + 0.006 * min(riga, 1)
                        a = base(np.array([u + w / 2]), np.array([s]))[0] + nrm * (0.03 + tes); b = base(np.array([u + w / 2]), np.array([s_top]))[0] + nrm * 0.03
                        if rr.random() < 0.06 * st: a = a + nrm * rr.uniform(0.01, 0.03)          # scandola che si alza
                        G.asse(L, nome, a, b, w - 0.004, 0.011, nrm, self.n(), smusso=0.002, storta=0.002 * st)
                    u += w
                s += esp; riga += 1
            if lato > 0 or forma == "una_falda":
                self._colmo_assi(base, nrm, X0, X1, Ls, forma)
        elif manto == "assi":
            # assi lungo la falda accostate, coprigiunti sopra le fughe (tetto da capanno)
            u = X0; k = 0
            while u < X1 - 0.02:
                w = min(rr.uniform(0.16, 0.28), X1 - u)
                a = base(np.array([u + w / 2]), np.array([-0.02]))[0] + nrm * 0.02; b = base(np.array([u + w / 2]), np.array([Ls + 0.02]))[0] + nrm * 0.02
                G.asse(L, "asse" if k % 2 else "asse2", a, b, w - rr.uniform(0.004, 0.015), 0.022, nrm, self.n(), insella=0.004 * st, storta=0.003)
                if u + w < X1 - 0.02:
                    a2 = base(np.array([u + w]), np.array([-0.0]))[0] + nrm * 0.045; b2 = base(np.array([u + w]), np.array([Ls]))[0] + nrm * 0.045
                    G.asse(L, "asse2", a2, b2, 0.06, 0.02, nrm, self.n(), storta=0.002)
                u += w; k += 1
            if lato > 0 or forma == "una_falda":
                self._colmo_assi(base, nrm, X0, X1, Ls, forma)
        elif manto == "lastre_di_pietra":
            # lastre di pietra a corsi decrescenti dalla gronda al colmo (come le «piagne» e le «ciappe» dei tetti di montagna e i
            # tetti di lastre del Cotswold): lastre spesse 2,5-4 cm, larghe 0,2-0,5 m, file sfalsate, posate su listelli
            nomiL = ["lastra", "lastra_b", "lastra_c"]
            for k, f in enumerate((1.0, 0.78, 1.1)):
                if nomiL[k] not in L.mat:
                    t = G.t_pietra(self.n(), {**self.PI, "tinte": [list(np.clip(np.array(c_) * f, 0, 1)) for c_ in self.PI["tinte"]]})
                    t = G.sporca(t, self.n(), [0.3, 0.3, 0.27], 0.35 + 0.15 * st, macchia=18)          # lastre vecchie: scurite e macchiate
                    if muschio: t = G.sporca(G.sporca(t, self.n(), [0.26, 0.32, 0.14], 0.45, macchia=14), self.n(), [0.55, 0.56, 0.42], 0.3, macchia=6)
                    L.materiale(nomiL[k], t)
            for s0 in np.arange(0.05, Ls, 0.3):
                a = base(np.array([X0]), np.array([s0]))[0] + nrm * 0.015; b = base(np.array([X1]), np.array([s0]))[0] + nrm * 0.015
                G.asse(L, "asse2", a, b, 0.06, 0.03, nrm, self.n())
            s = -0.04; riga = 0
            while s < Ls - 0.05:
                esp = 0.24 - 0.12 * min(1.0, s / max(Ls, 0.5)) + rr.uniform(-0.015, 0.015); lun = esp * 2.3
                u = X0 - rr.uniform(0, 0.12) - (0.12 if riga % 2 else 0)
                while u < X1:
                    w = min(rr.uniform(0.2, 0.48) * (1.25 - 0.5 * s / Ls), X1 + 0.06 - u)
                    if w > 0.06:
                        sp = rr.uniform(0.025, 0.04); s_top = min(s + lun, Ls + 0.03)
                        lift = 0.03 + sp * (1.0 if riga else 0.4)
                        a = base(np.array([u + w / 2]), np.array([s]))[0] + nrm * lift; b = base(np.array([u + w / 2]), np.array([s_top]))[0] + nrm * 0.035
                        rot = rr.normal(0, 0.05); ex = np.array([1.0, 0, 0]); su_ = nrm + ex * rot
                        G.asse(L, nomiL[int(rr.integers(3))], a, b, w - rr.uniform(0.005, 0.03), sp, su_ / np.linalg.norm(su_), self.n(), smusso=0.014, storta=0.006)
                    u += w
                s += esp; riga += 1
            if lato > 0 or forma == "una_falda":                                  # colmo: lastre a cavallo, rincalzate di malta di terra
                top = base(np.linspace(X0 + 0.05, X1 - 0.05, 2), np.array([Ls, Ls]))
                x = X0 + 0.03
                while x < X1 - 0.05:
                    w = rr.uniform(0.25, 0.4); c = base(np.array([min(x + w / 2, X1 - 0.1)]), np.array([Ls]))[0] + nrm * 0.07
                    G.sasso(L, "pietra", c + [0, 0, 0.03], [w, 0.3, 0.12], self.n(), piatto=1, sud=2); x += w * 0.9
        if zavorra and manto in ("scandole", "assi", "zolle"):
            for s0 in (Ls * 0.3, Ls * 0.75):
                a = base(np.array([X0 - 0.05]), np.array([s0]))[0] + nrm * 0.08; b = base(np.array([X1 + 0.05]), np.array([s0]))[0] + nrm * 0.08
                G.verga(L, "palo_corteccia", np.linspace(a, b, 10), 0.035, self.n(), rastrema=0.1, k=8)
                for x in np.arange(X0 + 0.2, X1 - 0.1, rr.uniform(0.35, 0.6)):
                    c = base(np.array([x]), np.array([s0 + 0.05]))[0] + nrm * 0.13
                    G.sasso(L, "pietra", c, rr.uniform(0.1, 0.2, 3) * [1.2, 1, 0.8], self.n(), piatto=1)
        if rattoppo and manto in ("paglia", "canna"):
            # rattoppo come nei tetti veri (foto di tetti di paglia rattoppati): il conciatetti lavora a corsi orizzontali, quindi la parte
            # nuova è una fascia larga lungo la falda e bassa, più dorata; in basso finisce con una riga di teste tagliate (scalino netto,
            # spessa), in alto si infila sotto la paglia vecchia e sparisce; una pertica di nocciolo (ligger) con le forcelle la tiene giù
            nomeR = "paglia_nuova"
            if nomeR not in L.mat:
                L.materiale(nomeR, G.sporca(G.t_paglia(self.n(), 0.35, canna=(manto == "canna")), self.n(), [0.5, 0.42, 0.25], 0.25, macchia=12))
                L.materiale(nomeR + "_testa", G.t_paglia_teste(self.n(), 0.3))
            th_ = 0.2 if manto == "paglia" else 0.17
            ru = rr.uniform(0.4, 0.7); rs_ = rr.uniform(0.45, 0.65)
            u0 = rr.uniform(X0 + ru + 0.15, max(X0 + ru + 0.16, X1 - ru - 0.15)); sb = rr.uniform(0.35, max(0.4, Ls * 0.55))
            du = 0.02; U, S = np.meshgrid(np.arange(u0 - ru - 0.1, u0 + ru + 0.1, du), np.arange(max(0.02, sb - 0.02), min(Ls - 0.02, sb + rs_ + 0.12), du), indexing="ij")
            if U.shape[1] > 3:
                q = G.rumore(*U.shape, 10, 10, self.n())
                lati_ = np.abs(U - u0) < ru * (1 + 0.04 * q) - 0.06 * np.clip((S - sb) / rs_, 0, 1) * np.sign(q + 0.3)                              # fianchi un po' irregolari
                fondo = sb + 0.015 * G.rumore(U.shape[0], 1, 6, 1, self.n())[:, 0][:, None]    # riga delle teste quasi dritta
                t_ = np.clip((S - fondo) / rs_, 0, 1.3)
                m = lati_ & (S >= fondo) & (t_ < 1.12 + 0.04 * q)
                alza = 0.035 * smooth(0.0, 0.06, t_) * (1 - smooth(0.8, 1.08, t_)) - 0.03 * smooth(0.95, 1.12, t_)   # sopra: si infila sotto il vecchio
                P = base(U, S) + nrm * (th_ * 0.97 + alza + 0.005 * q)[..., None]
                idx = np.arange(U.size).reshape(U.shape)
                F = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1)
                mc = m[:-1, :-1] & m[1:, :-1] & m[1:, 1:] & m[:-1, 1:]
                if mc.any(): L.aggiungi(nomeR, P.reshape(-1, 3), F[mc].reshape(-1, 4), np.stack([U, S], -1).reshape(-1, 2))
                # scalino delle teste tagliate lungo il fondo
                cols = np.where(lati_[:, 0] | lati_[:, 1])[0]
                if len(cols) > 2:
                    uu = U[cols, 0]; ss = fondo[cols, 0]
                    a = base(uu, ss) + nrm * (th_ * 0.9); b = base(uu, ss) + nrm * (th_ * 0.97 + 0.04)
                    G.foglio(L, nomeR + "_testa", len(cols), 2, np.stack([a, b], 1)[:, ::-1] if dir_ > 0 else np.stack([a, b], 1), np.stack([np.c_[uu, uu], np.c_[np.zeros(len(cols)), np.full(len(cols), 0.06)]], -1))
                # pertica di nocciolo con le forcelle (spar) piantate
                sl = sb + rs_ * 0.35
                pts = np.array([base(np.array([u]), np.array([sl]))[0] + nrm * (th_ + 0.045) for u in np.linspace(u0 - ru * 0.9, u0 + ru * 0.9, 8)])
                G.verga(L, "verga2", pts, 0.011, self.n(), rastrema=0.2, k=6)
                for u in np.linspace(u0 - ru * 0.75, u0 + ru * 0.75, max(2, int(ru / 0.25) + 1)):
                    c = base(np.array([u]), np.array([sl]))[0] + nrm * (th_ + 0.045)
                    up = base(np.array([u]), np.array([sl + 0.12]))[0] + nrm * (th_ + 0.02)
                    for dx in (-0.03, 0.03):
                        G.verga(L, "verga", np.array([c + (base(np.array([u + dx]), np.array([sl]))[0] - base(np.array([u]), np.array([sl]))[0]) + nrm * 0.012,
                                                      up + (base(np.array([u + dx]), np.array([sl]))[0] - base(np.array([u]), np.array([sl]))[0]) - nrm * 0.03]), 0.006, self.n(), rastrema=0.3, k=5)

    def _colmo_assi(self, base, nrm, X0, X1, Ls, forma):
        L, rr = self.L, self.rr
        if forma == "due_falde":
            c = base(np.array([X0 - 0.03, X1 + 0.03]), np.array([Ls, Ls]))
            for sgn in (-1, 1):
                n2 = np.array([0, sgn * 0.7, 0.7]); a = c[0] + [0, sgn * 0.06, 0.07]; b = c[1] + [0, sgn * 0.06, 0.07]
                G.asse(L, "asse2", a, b, 0.15, 0.025, n2, self.n(), storta=0.002)
        else:
            a = base(np.array([X0]), np.array([Ls]))[0] + nrm * 0.05; b = base(np.array([X1]), np.array([Ls]))[0] + nrm * 0.05
            G.asse(L, "asse2", a, b, 0.12, 0.03, nrm, self.n())

    # ---------------------------------------------------------------- minuzie: erba, paglia, piume, sassi
    def ciuffo(self, c, su, n, alto=0.12):
        L, rr = self.L, self.rr; c = np.asarray(c, float); su = np.asarray(su, float)
        for _ in range(n):
            ang = rr.uniform(0, 2 * math.pi); pieg = rr.uniform(0.2, 0.9)
            dirb = np.array([math.cos(ang), math.sin(ang), 0]); h = alto * rr.uniform(0.5, 1.2)
            t = np.linspace(0, 1, 4)[:, None]
            P = c + su * h * t + dirb * (pieg * h * t ** 2) + dirb * 0.01
            G.estrudi(L, "erba", P, G.tondo(0.0025, 3), scala=np.linspace(1, 0.15, 4), tappi=False)

    def fili_paglia(self, centro, raggio, n, z=0.0, verso_su=0.0):
        L, rr = self.L, self.rr
        for _ in range(n):
            a = rr.uniform(0, 2 * math.pi); rd = raggio * math.sqrt(rr.random()); c = np.array([centro[0] + rd * math.cos(a), centro[1] + rd * math.sin(a), z + 0.003])
            b = rr.uniform(0, math.pi); l = rr.uniform(0.06, 0.22); d = np.array([math.cos(b), math.sin(b), rr.uniform(-0.05, 0.05) + verso_su])
            P = c + np.linspace(-0.5, 0.5, 4)[:, None] * l * d + np.array([0, 0, 1]) * np.abs(np.linspace(-0.5, 0.5, 4))[:, None] * 0.0
            P[:, 2] = np.maximum(P[:, 2], z + 0.0025)
            G.estrudi(L, "paglia_filo", P, G.tondo(0.0018, 3), tappi=False)

    def piume(self, centro, raggio, n, z=0.0):
        L, rr = self.L, self.rr
        for _ in range(n):
            a = rr.uniform(0, 2 * math.pi); rd = raggio * math.sqrt(rr.random()); c = np.array([centro[0] + rd * math.cos(a), centro[1] + rd * math.sin(a), z + 0.004])
            b = rr.uniform(0, math.pi); l = rr.uniform(0.02, 0.06)
            d = np.array([math.cos(b), math.sin(b), 0]); q = np.array([-d[1], d[0], 0])
            V = np.array([c - d * l / 2, c + q * l * 0.18, c + d * l / 2 + [0, 0, 0.004], c - q * l * 0.18])
            L.aggiungi("piuma" if rr.random() < 0.7 else "piuma2", V, [[0, 1, 2], [0, 2, 3], [0, 2, 1], [0, 3, 2]], V[:, :2])

    def suolo(self, x0, x1, y0, y1, tipo, sterco=0.0, z=lambda X, Y: 0.0 * X):
        L, rr = self.L, self.rr
        L.materiale("suolo", G.t_terra(self.n(), razzolata=(tipo in ("terra_razzolata", "paglia_sparsa")), fango=0.8 if tipo == "fango" else 0.0,
                                       paglia=0.7 if tipo == "paglia_sparsa" else 0.12, sterco=sterco, erba=0.9 if tipo == "erba_rada" else 0.15))
        du = 0.05; X, Y = np.meshgrid(np.arange(x0, x1 + 1e-6, du), np.arange(y0, y1 + 1e-6, du), indexing="ij")
        Zz = z(X, Y) + 0.012 * G.rumore(*X.shape, 14, 14, self.n())
        if os.environ.get("SOLO_PEZZO") == "1": return Zz                      # per le scene (costruisci): il suolo lo fa la scena
        G.foglio(L, "suolo", X.shape[0], X.shape[1], np.stack([X, Y, Zz], -1), np.stack([X, Y], -1))
        return Zz


    # ---------------------------------------------------------------- tratto del muro della casa dietro un annesso addossato
    def muro_casa(self, xa, xb, y, Hw, Sw=0.5):
        """Muro di pietra non a corsi (regole E2231-R02/R03) da xa a xb sul piano y (faccia verso y<0), spesso Sw, alto Hw."""
        if os.environ.get("SOLO_PEZZO") == "1": return                          # per le scene: il muro è quello della casa vera
        import muro as MU
        L, rr = self.L, self.rr; Lw = xb - xa
        PM = {"concio_h": rr.uniform(0.18, 0.28), "concio_w_su_h": rr.uniform(1.3, 2.1), "giunto_su_h": 0.113, "rilievo_su_h": 0.056, "pietra": self.PI}
        U, V, dep, col = MU.faccia(Lw, Hw, self.n(), PM, du=0.008, umido=0.3)
        L.materiale("muro_casa", dict(col=col, alt=dep, tile=(Lw, Hw), ruvido=0.9, forza=1.0))
        from scipy.ndimage import gaussian_filter as _gf
        dg = _gf(dep, 1.5)[::3, ::3]; U3, V3 = U[::3, ::3], V[::3, ::3]               # maglia a 2,4 cm, trama a 8 mm (rilievo fine nelle normali)
        Pm = np.stack([U3 + xa, np.full(U3.shape, y + 0.01) - dg, V3], -1)
        G.foglio(L, "muro_casa", U3.shape[0], U3.shape[1], Pm, np.stack([U3, V3], -1))
        for xs in (xa, xb):
            Q = np.array([[[xs, y, 0], [xs, y, Hw]], [[xs, y + Sw, 0], [xs, y + Sw, Hw]]])
            G.foglio(L, "muro_casa", 2, 2, Q if xs == xa else Q[::-1], np.array([[[0, 0], [0, Hw]], [[Sw, 0], [Sw, Hw]]]))
        Q = np.array([[[xa, y, Hw], [xa, y + Sw, Hw]], [[xb, y, Hw], [xb, y + Sw, Hw]]])
        G.foglio(L, "muro_casa", 2, 2, Q, np.array([[[0, 0], [0, Sw]], [[Lw, 0], [Lw, Sw]]]))

    # ---------------------------------------------------------------- asse col bordo rosicchiato (porci che mordono il legno)
    def asse_rosicchiata(self, o, ex, ez, en, larga, alta, spessa, morsi=True, mat="asse", mat_morso="morso", marcio=False):
        """Asse ritta: o = spigolo in basso a sinistra sulla faccia davanti, ex lungo la larghezza, ez in alto, en verso fuori.
        Con morsi il bordo basso ha tacche tonde come quelle lasciate dai denti dei maiali (2-6 cm, a grappolo verso un lato,
        legno fresco chiaro nel morso: caso reale dei recinti e delle porte dei porcili)."""
        L, rr = self.L, self.rr; o, ex, ez, en = (np.asarray(v, float) for v in (o, ex, ez, en))
        if "morso" not in L.mat: L.materiale("morso", G.t_legno(self.n(), self.LG, 0.05, tile=(0.15, 0.15), nu=128, nv=128))
        xs = np.linspace(0, larga, 28); yb = np.zeros_like(xs)
        if marcio:                                                               # piede marcito: bordo sfrangiato e irregolare su tutta la larghezza
            yb = np.clip(0.015 + 0.03 * np.abs(G.rumore(28, 1, 3, 1, self.n())[:, 0]) + 0.012 * np.abs(np.sin(xs * 90 + rr.uniform(0, 6))), 0, 0.08)
            morsi = False; marcio_bordo = True
        else: marcio_bordo = False
        if morsi:
            c0 = rr.uniform(0.2, 0.8) * larga
            for _ in range(rr.integers(3, 7)):
                xc = np.clip(c0 + rr.normal(0, larga * 0.22), 0, larga); r_ = rr.uniform(0.02, 0.035); dd = rr.uniform(0.02, 0.06)
                yb = np.maximum(yb, dd * np.sqrt(np.clip(1 - ((xs - xc) / r_) ** 2, 0, 1)))
            yb += 0.002 * np.sin(xs * 260) * (yb > 0)
        def P(x, y, n): return o + ex * x[:, None] + ez * y[:, None] + en * n
        fr_b, fr_t = P(xs, yb, 0.0), P(xs, np.full_like(xs, alta), 0.0)
        bk_b, bk_t = P(xs, yb, -spessa), P(xs, np.full_like(xs, alta), -spessa)
        uv = lambda y: np.c_[xs, y]
        G.foglio(L, mat, len(xs), 2, np.stack([fr_b, fr_t], 1), np.stack([uv(yb), uv(np.full_like(xs, alta))], 1))
        G.foglio(L, mat, len(xs), 2, np.stack([bk_t, bk_b], 1), np.stack([uv(np.full_like(xs, alta)), uv(yb)], 1))
        G.foglio(L, mat_morso if (morsi or marcio_bordo) else mat, len(xs), 2, np.stack([bk_b, fr_b], 1), np.stack([np.c_[xs, np.full_like(xs, -spessa)], np.c_[xs, np.zeros_like(xs)]], 1))
        G.foglio(L, mat, len(xs), 2, np.stack([fr_t, bk_t], 1), np.stack([np.c_[xs, np.zeros_like(xs)], np.c_[xs, np.full_like(xs, spessa)]], 1))
        for i, sg in ((0, -1), (-1, 1)):
            Q = np.array([[fr_b[i], fr_t[i]], [bk_b[i], bk_t[i]]]); Q = Q if sg > 0 else Q[::-1]
            G.foglio(L, mat, 2, 2, Q, np.array([[[0, yb[i]], [0, alta]], [[spessa, yb[i]], [spessa, alta]]]))

    # ---------------------------------------------------------------- palo dove i maiali si strofinano
    def palo_sfregato(self, base, alto, r):
        """Palo infisso con la fascia dove i maiali si strofinano dopo il bagno di fango (caso reale: alberi e pali «da grattatoio»
        dei suini, fascia da ~0,2 a ~0,75 m): lì la corteccia è consumata, il legno è liscio, scuro di fango seccato e lucido."""
        L, rr = self.L, self.rr; base = np.asarray(base, float)
        if "palo_fango" not in L.mat:
            t = G.sporca(G.t_legno(self.n(), self.LG, 1.4, tile=(0.3, 0.6), nu=128, nv=256), self.n(), [0.24, 0.19, 0.13], 0.75, macchia=10)
            t["ruvido"] = 0.4; L.materiale("palo_fango", t)
        z0, z1 = rr.uniform(0.15, 0.25), rr.uniform(0.65, 0.8); inc = np.array([rr.normal(0, 0.02), rr.normal(0, 0.02), 1.0])
        P = lambda a, b, n: base + np.linspace(a, b, n)[:, None] * inc
        G.verga(L, "palo_corteccia", P(-0.05, z0 + 0.02, 4), r, self.n(), rastrema=0.0, k=12)
        G.verga(L, "palo_fango", P(z0 - 0.01, z1 + 0.01, 6), r * 0.9, self.n(), rastrema=0.0, k=12)
        G.verga(L, "palo_corteccia", P(z1 - 0.02, alto, 6), r, self.n(), rastrema=0.12, k=12)
        for zz in (z0, z1):                                                      # orlo della corteccia rotta a sfrangiature
            for _ in range(5):
                a = rr.uniform(0, 2 * math.pi); c = base + inc * zz + np.array([math.cos(a), math.sin(a), 0]) * r * 0.97
                G.asse(L, "palo_corteccia", c, c + inc * rr.uniform(0.02, 0.05) * (1 if zz == z1 else -1) * -1, rr.uniform(0.02, 0.05), 0.006, np.array([math.cos(a), math.sin(a), 0]), self.n())
        return base + inc * alto

    # ---------------------------------------------------------------- pietra a secco, tronchi, trogoli, fango, secchio
    def pietre(self, nome="pietra"):
        """Tre varianti di tinta della stessa pietra (le pietre di un muro non sono tutte uguali)."""
        L = self.L; nomi = [nome, nome + "_b", nome + "_c"]
        for k, f in ((1, 0.82), (2, 1.12)):
            if nomi[k] not in L.mat:
                L.materiale(nomi[k], G.t_pietra(self.n(), {**self.PI, "tinte": [list(np.clip(np.array(t) * f * np.array([1.0, 0.98 + 0.03 * k, 0.95 + 0.04 * k]), 0, 1)) for t in self.PI["tinte"]]}))
        return nomi

    def pietra_posata(self, nome, c, dim, rot, inclina=0.0):
        """Pietra spaccata posata a letto: cubo arrotondato e irregolare, girato di rot attorno a z (lato lungo lungo il muro)."""
        L = self.L; G.sasso(L, nome, [0, 0, 0], dim, self.n(), sud=2, squadra=self.rr.uniform(0.6, 0.9))
        Vv, F, UV = L.dati[nome][-1]
        if inclina: ct, st_ = math.cos(inclina), math.sin(inclina); Vv = Vv @ np.array([[1, 0, 0], [0, ct, -st_], [0, st_, ct]]).T
        ca, sa = math.cos(rot), math.sin(rot); Vv = Vv @ np.array([[ca, sa, 0], [-sa, ca, 0], [0, 0, 1]]) + np.asarray(c)
        L.dati[nome][-1] = (Vv, F, UV + self.rr.uniform(0, 3, 2))

    def muretto(self, A, B, h, sp, z0=0.0, alto_fn=None, buchi=(), nome="pietra"):
        """Muretto a secco fra A e B: corsi di pietre spaccate posate a letto sulle due facce (faccia a piombo con poca scarpa),
        pietre passanti ogni tanto, giunti stretti; i corsi bassi hanno pietre più grandi. alto_fn(s) per i timpani; buchi (s0,s1,z0,z1)."""
        L, rr = self.L, self.rr; A = np.asarray(A, float); B = np.asarray(B, float); nomi = self.pietre(nome)
        d = B - A; Lp = float(np.linalg.norm(d)); d = d / Lp; nn = np.array([-d[1], d[0]]); rot = math.atan2(d[1], d[0])
        alto = alto_fn or (lambda s: h)
        z = z0; riga = 0; hmax = max(alto(0.0), alto(Lp / 2), alto(Lp))
        while z < hmax - 0.03:
            g_ = 1.0 - 0.35 * (z - z0) / max(hmax, 0.5)                              # pietre più grandi in basso
            hc = rr.uniform(0.07, 0.14) * (0.8 + 0.5 * g_)
            for lato in (-1, 1):
                s = -rr.uniform(0, 0.15)
                while s < Lp:
                    w = rr.uniform(0.18, 0.4) * (0.7 + 0.5 * g_)
                    if s < 0: w = w + s; s = 0.0                                          # testate: la pietra finisce a filo del muro
                    if Lp - (s + w) < 0.14: w = Lp - s
                    if w < 0.06: s += max(w, 0.06); continue
                    sc = s + w / 2
                    if z + hc * 0.5 > alto(np.clip(sc, 0, Lp)) + 0.02 or any(b[0] < sc < b[1] and b[2] < z + hc / 2 < b[3] for b in buchi): s += w; continue
                    scarpa = (z - z0) / max(h, 0.3) * sp * 0.12
                    passante = rr.random() < 0.08 and lato == 1
                    dep = (sp - 2 * scarpa) if passante else rr.uniform(0.5, 0.62) * (sp - 2 * scarpa)
                    off = lato * (sp / 2 - scarpa - dep / 2 - rr.uniform(0.0, 0.012))
                    c = np.array([A[0] + d[0] * sc + nn[0] * off, A[1] + d[1] * sc + nn[1] * off, z + hc * 0.5])
                    self.pietra_posata(nomi[int(rr.integers(3))], c, [w * 0.98, dep, hc * 1.06], rot + rr.normal(0, 0.03), inclina=rr.normal(0, 0.03))
                    s += w
            z += hc * rr.uniform(0.97, 1.0); riga += 1
        # zeppe: scaglie piccole nei giunti delle facce
        for _ in range(int(Lp * h * 6)):
            sc = rr.uniform(0.05, Lp - 0.05); zz = rr.uniform(z0 + 0.05, max(z0 + 0.06, min(alto(sc), h) - 0.05)); lato = rr.choice([-1, 1])
            if any(b[0] < sc < b[1] and b[2] < zz < b[3] for b in buchi): continue
            c = np.array([A[0] + d[0] * sc + nn[0] * lato * (sp / 2 - 0.03), A[1] + d[1] * sc + nn[1] * lato * (sp / 2 - 0.03), zz])
            self.pietra_posata(nomi[int(rr.integers(3))], c, [rr.uniform(0.05, 0.1), 0.06, rr.uniform(0.025, 0.04)], rot + rr.normal(0, 0.3))

    def testa(self, c, asse, r):
        """Testa tagliata di un tronco: disco con anelli e spacchi (UV 0-1 sul disco)."""
        L = self.L
        if "testa_tronco" not in L.mat: L.materiale("testa_tronco", G.t_testa(self.n(), self.LG, self.st))
        asse = np.asarray(asse, float); asse = asse / np.linalg.norm(asse); e1 = np.cross(asse, [0, 0, 1.0])
        if np.linalg.norm(e1) < 1e-3: e1 = np.array([1.0, 0, 0])
        e1 /= np.linalg.norm(e1); e2 = np.cross(asse, e1); aa = np.linspace(0, 2 * math.pi, 17)[:-1]
        ring = np.asarray(c) + r * (np.cos(aa)[:, None] * e1 + np.sin(aa)[:, None] * e2)
        V = np.vstack([ring, c]); UV = np.vstack([np.c_[0.5 + 0.48 * np.cos(aa), 0.5 + 0.48 * np.sin(aa)], [0.5, 0.5]])
        L.aggiungi("testa_tronco", V, [[i, (i + 1) % 16, 16] for i in range(16)], UV)

    def tronchi(self, A, B, z0, z1, nrm, r, fase=0.0, sporgi=0.18, buchi=()):
        """Parete di tronchi sovrapposti (a incastro agli angoli: le teste sporgono); fase = mezzo tronco per le pareti di fianco."""
        L, rr = self.L, self.rr; A = np.asarray(A, float); B = np.asarray(B, float)
        d = B - A; Lp = float(np.linalg.norm(d)); d = d / Lp
        z = z0 + r * (0.85 + fase)
        while z < z1 - r * 0.4:
            rr_ = r * rr.uniform(0.85, 1.12); segs = [(-sporgi, Lp + sporgi)]
            for (s0, s1, za, zb) in buchi:
                if za < z < zb: segs = [(-sporgi, s0), (s1, Lp + sporgi)]
            for a_, b_ in segs:
                if b_ - a_ < 0.15: continue
                P = np.array([np.r_[A + d * t, z + 0.01 * math.sin(t * 2.1 + z * 7)] for t in np.linspace(a_, b_, 8)])
                G.verga(L, "palo_corteccia", P, rr_, self.n(), rastrema=0.15, k=10)
                for t_, sgn in ((a_, -1), (b_, 1)):                                          # testa tagliata: anelli e spacchi
                    self.testa(np.r_[A + d * (t_ + sgn * 0.002), z], np.r_[d, 0] * sgn, rr_ * (1 - 0.15 * (sgn > 0)) * 0.97)
            z += 2 * r * 0.88

    def trogolo(self, kind, c, Lt, ang=0.0):
        L, rr = self.L, self.rr; c = np.asarray(c, float); ca, sa = math.cos(ang), math.sin(ang)
        ex = np.array([ca, sa, 0.0]); ey = np.array([-sa, ca, 0.0])
        if "acqua" not in L.mat: L.materiale("acqua", dict(col=lin(np.array([0.16, 0.17, 0.13]))[None, None, :] * np.ones((8, 8, 3)), alt=np.zeros((8, 8)), tile=(1, 1), ruvido=0.06, forza=0.1))
        if kind in ("tronco_scavato", "mezzo_tronco_scavato"):
            rt = rr.uniform(0.13, 0.19) if kind == "tronco_scavato" else rr.uniform(0.11, 0.16)
            aa = np.linspace(math.pi, 2 * math.pi, 14); prof_o = np.c_[np.cos(aa) * rt, np.sin(aa) * rt]
            prof = np.vstack([prof_o, np.c_[np.cos(aa[::-1]) * rt * 0.75, np.sin(aa[::-1]) * rt * 0.72]])
            G.estrudi(L, "palo_corteccia", np.linspace(c - ex * Lt / 2 + [0, 0, rt], c + ex * Lt / 2 + [0, 0, rt], 6), prof, su=[0, 0, 1], tappi=False)
            if "testa_tronco" not in L.mat: L.materiale("testa_tronco", G.t_testa(self.n(), self.LG, self.st))
            for sx in (-1, 1):
                ring = np.array([c + ex * sx * Lt / 2 + ey * p[0] + [0, 0, rt + p[1]] for p in prof_o]); cen = c + ex * sx * Lt / 2 + [0, 0, rt * 0.4]
                uv = np.array([[0.5 + 0.48 * p[0] / rt, 0.5 + 0.48 * p[1] / rt] for p in prof_o])
                L.aggiungi("testa_tronco", np.vstack([ring, cen]), [[i, i + 1, 14] if sx > 0 else [i + 1, i, 14] for i in range(13)], np.vstack([uv, [[0.5, 0.5 - 0.48 * 0.6]]]))
            hw = rt * 0.62; zw = rt * 0.55
            G.foglio(L, "acqua", 2, 2, np.array([[c - ex * (Lt / 2 - 0.03) - ey * hw + [0, 0, zw], c - ex * (Lt / 2 - 0.03) + ey * hw + [0, 0, zw]], [c + ex * (Lt / 2 - 0.03) - ey * hw + [0, 0, zw], c + ex * (Lt / 2 - 0.03) + ey * hw + [0, 0, zw]]]), np.zeros((2, 2, 2)))
        elif kind == "pietra_scavata":
            wt, ht, sp = rr.uniform(0.35, 0.5), rr.uniform(0.22, 0.32), 0.07
            G.asse(L, "pietra", c - ex * Lt / 2 + [0, 0, sp / 2], c + ex * Lt / 2 + [0, 0, sp / 2], wt, sp, [0, 0, 1], self.n(), smusso=0.02)
            for s_ in (-1, 1):
                G.asse(L, "pietra", c - ex * Lt / 2 + ey * s_ * (wt / 2 - sp / 2) + [0, 0, ht / 2], c + ex * Lt / 2 + ey * s_ * (wt / 2 - sp / 2) + [0, 0, ht / 2], ht, sp, ey * s_, self.n(), smusso=0.02, storta=0.004)
                G.asse(L, "pietra", c + ex * s_ * (Lt / 2 - sp / 2) - ey * (wt / 2 - sp) + [0, 0, ht / 2], c + ex * s_ * (Lt / 2 - sp / 2) + ey * (wt / 2 - sp) + [0, 0, ht / 2], ht, sp, ex * s_, self.n(), smusso=0.02)
            G.foglio(L, "acqua", 2, 2, np.array([[c - ex * (Lt / 2 - sp) - ey * (wt / 2 - sp) + [0, 0, ht * 0.6], c - ex * (Lt / 2 - sp) + ey * (wt / 2 - sp) + [0, 0, ht * 0.6]], [c + ex * (Lt / 2 - sp) - ey * (wt / 2 - sp) + [0, 0, ht * 0.6], c + ex * (Lt / 2 - sp) + ey * (wt / 2 - sp) + [0, 0, ht * 0.6]]]), np.zeros((2, 2, 2)))
        else:                                                                         # due assi a V con le testate
            h = rr.uniform(0.18, 0.25)
            for s_ in (-1, 1):
                nn = ey * s_ * 0.7 + np.array([0, 0, 0.7]); nn = nn / np.linalg.norm(nn) * np.array([1, 1, 1])
                G.asse(L, "asse", c - ex * Lt / 2 + ey * s_ * h * 0.5 + [0, 0, h * 0.55], c + ex * Lt / 2 + ey * s_ * h * 0.5 + [0, 0, h * 0.55], h * 1.4, 0.03, -ey * s_ * 0.7 + np.array([0, 0, 0.7]), self.n())
            for s_ in (-1, 1):
                G.asse(L, "asse2", c + ex * s_ * (Lt / 2 + 0.015) + [0, 0, h * 0.5], c + ex * s_ * (Lt / 2 + 0.015) + [0, 0, h * 0.5] + ey * 0.001, h * 1.1, 0.03, ex * s_, self.n())
                G.asse(L, "asse2", c + ex * s_ * (Lt / 2 + 0.015) - ey * h * 1.0 + [0, 0, h * 0.55], c + ex * s_ * (Lt / 2 + 0.015) + ey * h * 1.0 + [0, 0, h * 0.55], h * 1.1, 0.03, ex * s_, self.n())

    def secchio(self, c):
        L, rr = self.L, self.rr; c = np.asarray(c, float); h = rr.uniform(0.26, 0.34); r0 = rr.uniform(0.13, 0.16)
        G.tornio(L, "asse", [(0.0, 0.01), (r0 * 0.88, 0.01), (r0 * 0.9, 0.0), (r0, h), (r0 * 0.93, h), (r0 * 0.83, 0.03), (0.0, 0.03)], c, k=24)
        if "ferro" not in L.mat: L.materiale("ferro", G.t_tinta([0.18, 0.16, 0.15], 0.55))
        for zz in (0.05, h - 0.05):
            rz = r0 * 0.9 + (r0 - r0 * 0.9) * zz / h + 0.004; aa = np.linspace(0, 2 * math.pi, 33)
            G.estrudi(L, "ferro", np.c_[c[0] + rz * np.cos(aa), c[1] + rz * np.sin(aa), np.full(33, c[2] + zz)], G.rettangolo(0.006, 0.03, 0.001), su=[0, 0, 1], tappi=False)
        G.estrudi(L, "corda", np.array([[c[0] + r0 * math.cos(t), c[1], c[2] + h + 0.12 * math.sin(t)] for t in np.linspace(0, math.pi, 9)]), G.tondo(0.006, 5), tappi=False)
        if "pastone" not in L.mat: L.materiale("pastone", G.t_tinta([0.42, 0.36, 0.24], 0.4))
        G.tornio(L, "pastone", [(0.0, h * 0.75), (r0 * 0.95, h * 0.75)], c, k=20)

    def schizzi(self, A, B, nrm, alto=0.45, z0=0.0, nome="fango_schizzi"):
        """Fango schizzato sul piede di una parete piana: foglio sottile a chiazze irregolari, più fitto in basso."""
        L, rr = self.L, self.rr
        if nome not in L.mat: L.materiale(nome, G.t_terra(self.n(), razzolata=False, fango=0.9))
        A = np.asarray(A, float); B = np.asarray(B, float); d = B - A; Lp = float(np.linalg.norm(d)); d = d / Lp; nrm = np.asarray(nrm, float)
        du = 0.015; S, Z = np.meshgrid(np.arange(0, Lp, du), np.arange(z0, z0 + alto, du), indexing="ij")
        q = G.rumore(*S.shape, 3, 3, self.n()) * 0.6 + G.rumore(*S.shape, 10, 5, self.n()) * 0.6
        m = q > -0.4 + 2.6 * ((Z - z0) / alto) ** 0.8
        P = np.stack([A[0] + d[0] * S + nrm[0] * 0.004, A[1] + d[1] * S + nrm[1] * 0.004, Z], -1)
        idx = np.arange(S.size).reshape(S.shape); F = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1)
        mc = m[:-1, :-1] & m[1:, :-1] & m[1:, 1:] & m[:-1, 1:]
        if mc.any(): L.aggiungi(nome, P.reshape(-1, 3), F[mc].reshape(-1, 4)[:, ::-1] if np.cross(np.r_[d[:2], 0], [0, 0, 1]) @ nrm > 0 else F[mc].reshape(-1, 4), np.stack([S, Z], -1).reshape(-1, 2))


# ============================================================================ pollaio
def pollaio(C, R, SC, estrai, estrai_molti, misura, avvisi):
    """Pollaio: casotto a terra, su pali, di assi, addossato al muro, o stia di vimini; con scaletta, botola, nidi, posatoi."""
    L, rr = C.L, C.rr
    tipo = estrai("tipo", "forma_base", "tipo")
    # coerenze della scheda
    if tipo == "stia_di_vimini": ftetto = "a_cupola_di_vimini"
    elif tipo == "addossato_al_muro": ftetto = "una_falda"
    else: ftetto = estrai("forma_del_tetto", "forma_base", "forma_del_tetto", ammessi=["due_falde", "una_falda"])
    par_ok = {"casotto_di_assi": ["assi_verticali", "assi_orizzontali"], "stia_di_vimini": ["graticcio_di_nocciolo", "pali_e_vimini_radi"]}.get(tipo, None)
    if tipo in ("casotto_a_terra", "casotto_su_pali", "addossato_al_muro"): par_ok = ["graticcio_di_nocciolo", "graticcio_intonacato", "assi_verticali", "assi_orizzontali", "pali_e_vimini_radi"]
    pareti = estrai("pareti", "struttura", "pareti", ammessi=par_ok)
    manto = None if tipo == "stia_di_vimini" else estrai("tetto", "struttura", "tetto")
    porta = estrai("porta", "struttura", "porta") if tipo != "stia_di_vimini" else estrai("porta", "struttura", "porta", ammessi=["graticcio_appoggiato", "apertura_libera"])
    scaletta = estrai("scaletta", "struttura", "scaletta") if tipo == "casotto_su_pali" else None
    nidi = estrai("nidi", "struttura", "nidi") if tipo != "stia_di_vimini" else "paglia_in_un_angolo"
    posatoi = estrai("posatoi", "struttura", "posatoi") if tipo != "stia_di_vimini" else None
    base_ = estrai("base", "struttura", "base", ammessi=["su_sassi", "soglia_di_trave", "pali_infissi"]) if tipo not in ("casotto_su_pali", "stia_di_vimini") else ("pali_infissi" if tipo == "casotto_su_pali" else None)
    seg_ok = ["colature_di_sterco", "piume_e_paglia_che_escono", "muschio_sul_tetto", "rattoppo", "graticcio_sfondato", "niente"]
    if manto is None: seg_ok.remove("muschio_sul_tetto")
    if pareti not in ("graticcio_di_nocciolo", "graticcio_intonacato", "pali_e_vimini_radi", "assi_verticali") or tipo == "stia_di_vimini": seg_ok.remove("graticcio_sfondato")
    segni = estrai_molti("segni", "sopra_addosso", "segni", ammessi=seg_ok)
    zavorra = (estrai("pietre_sul_tetto", "sopra_addosso", "pietre_sul_tetto") == "pietre_e_pertiche_di_zavorra") if manto in ("scandole", "assi", "zolle") else False
    recinto = estrai("recinto", "attorno", "recinto")
    suolo = estrai("suolo", "attorno", "suolo")
    acqua = estrai("acqua_e_cibo", "attorno", "acqua_e_cibo")
    legno = C.legno_scelto; finitura = C.finitura; stato = C.stato
    sc = dict(tipo=tipo, forma_del_tetto=ftetto, pareti=pareti, tetto=manto, porta=porta, scaletta=scaletta, nidi=nidi, posatoi=posatoi, base=base_,
              segni=segni, pietre_sul_tetto="pietre_e_pertiche_di_zavorra" if zavorra else "nessuna", recinto=recinto, suolo=suolo, acqua_e_cibo=acqua,
              legno=legno, finitura=finitura, stato=stato)

    # misure
    if tipo == "stia_di_vimini":
        D_ = misura("stia_diametro"); W = P_ = D_
    else:
        W = misura("larghezza"); P_ = min(misura("profondita"), W * 1.05)
    Hg = misura("altezza_gronda"); Z0 = misura("sollevamento") if tipo == "casotto_su_pali" else (0.12 if base_ == "su_sassi" else 0.0)
    if tipo == "casotto_su_pali": Hg = min(Hg, 1.15)
    PEND = misura("pendenza_paglia") if manto in ("paglia", "canna") else rr.uniform(25, 38) if manto in ("scandole", "assi") else rr.uniform(18, 28)
    if ftetto == "una_falda": PEND = min(PEND, 38) if manto in ("paglia", "canna") else PEND
    m = dict(larghezza=round(W, 2), profondita=round(P_, 2), altezza_gronda=round(Hg, 2), sollevamento=round(Z0, 2), pendenza=round(PEND, 1))
    x0, x1, y0, y1 = -W / 2, W / 2, -P_ / 2, P_ / 2
    nf = [0, -1, 0]
    INTON = pareti == "graticcio_intonacato"
    if INTON:
        L.materiale("argilla", G.t_argilla(C.n(), calce=(finitura == "imbiancato_a_calce"), stato=C.st))
        if "colature_di_sterco" in segni: L.mat["argilla"] = G.sporca(L.mat["argilla"], C.n(), [0.86, 0.85, 0.8], 0.35, verso="giu")

    # ---- suolo e recinto (attorno)
    GX0, GX1 = x0 - 1.4, x1 + 1.4; GY0, GY1 = y0 - (2.4 if recinto != "nessuno" else 1.4), y1 + 1.0
    if tipo == "stia_di_vimini": GX0, GX1, GY0, GY1 = x0 - 0.7, x1 + 0.9, y0 - 0.9, y1 + 0.5
    if tipo == "addossato_al_muro": GY1 = y1 + 0.75
    C.suolo(GX0, GX1, GY0, GY1, suolo, sterco=0.8 if "colature_di_sterco" in segni else 0.3)
    if suolo == "paglia_sparsa": C.fili_paglia([0, y0 - 0.6], 1.2, 220)
    if suolo == "erba_rada":
        for _ in range(70): C.ciuffo([rr.uniform(GX0, GX1), rr.uniform(GY0, GY1), 0], [0, 0, 1], rr.integers(4, 9), alto=rr.uniform(0.06, 0.2))
    if "piume_e_paglia_che_escono" in segni: C.piume([0, y0 - 0.5], 1.0, 40)

    # ---- addossato: tratto di muro della casa dietro (pietra non a corsi, regole E2231-R02/R03)
    if tipo == "addossato_al_muro":
        Hw = max(2.4, Hg + 1.4); C.muro_casa(-(W + 2.2) / 2, (W + 2.2) / 2, y1, Hw)

    # ---- stia di vimini (cesta a campana per la chioccia coi pulcini)
    if tipo == "stia_di_vimini":
        Rb = D_ / 2; Hs = rr.uniform(0.55, 0.8); nm = rr.integers(14, 22)
        prof = lambda t: (Rb * (1 - 0.15 * t) * np.sqrt(np.clip(1 - (t * 0.97) ** 2.4, 0, 1)) + 0.012, Hs * t)      # profilo a campana
        ts = np.linspace(0, 1, 26)
        for k in range(nm):                                                       # costole dalla base alla cima
            a = 2 * math.pi * k / nm + rr.normal(0, 0.02)
            r_, z_ = prof(ts); Pp = np.c_[r_ * math.cos(a), r_ * math.sin(a) + y0 * 0, z_]
            G.verga(L, C.verga_mat(), Pp, 0.009, C.n(), rastrema=0.4, k=6)
        apertura = (-math.pi / 2 + rr.uniform(-0.6, 0.6), 0.24, 0.2)                     # bocca bassa da cui passano i pulcini
        z = 0.02; j = 0
        while z < Hs * 0.93:
            rv = rr.uniform(0.006, 0.009); z += rv * (1.9 if pareti == "graticcio_di_nocciolo" else 1.0)
            if pareti == "pali_e_vimini_radi": z += rr.uniform(0.03, 0.06)
            t = z / Hs; r0, _ = prof(np.array([t])); r0 = float(r0[0])
            aa = np.linspace(0, 2 * math.pi, max(24, int(r0 * 60)) + 1)
            rad = r0 + 0.012 * np.cos(aa * nm / 2 + math.pi * (j % 2))
            ok = np.ones(len(aa), bool)
            if apertura and z < apertura[2]:
                da = np.angle(np.exp(1j * (aa - apertura[0]))); ok = np.abs(da) * r0 > apertura[1] / 2
            tr = np.split(np.arange(len(aa)), np.where(np.diff(ok.astype(int)) != 0)[0] + 1)
            for t_ in tr:
                if ok[t_[0]] and len(t_) > 2:
                    Pp = np.c_[rad[t_] * np.cos(aa[t_]), rad[t_] * np.sin(aa[t_]), np.full(len(t_), z) + 0.002 * np.sin(aa[t_] * 3)]
                    G.verga(L, C.verga_mat(), Pp, rv, C.n(), rastrema=0.2, k=6)
            j += 1
        # maniglia in cima e sasso sopra (tiene ferma la stia)
        G.verga(L, C.verga_mat(), np.array([[math.cos(t) * 0.07, 0, Hs + 0.07 * math.sin(t)] for t in np.linspace(0, math.pi, 9)]), 0.01, C.n(), rastrema=0.1)
        if rr.random() < 0.5: G.sasso(L, "pietra", [0.0, 0.05, Hs + 0.06], [0.16, 0.13, 0.09], C.n(), piatto=1)
        if porta == "graticcio_appoggiato":                                         # graticcio che chiude la bocca
            ca_, sa_ = math.cos(apertura[0]), math.sin(apertura[0]); r1 = Rb + 0.06
            C.graticcio([r1 * ca_ + sa_ * 0.2, r1 * sa_ - ca_ * 0.2], [r1 * ca_ - sa_ * 0.2, r1 * sa_ + ca_ * 0.2], 0.0, 0.3, [ca_, sa_, 0], fitto=True, passo=0.1, r_pal=0.01)
        C.fili_paglia([0, 0], Rb * 0.8, 90)
        H_tot = Hs + 0.2
    else:
        # ---- telaio: pali d'angolo (e di mezzo se lungo), correnti
        squad = finitura == "scortecciato" and rr.random() < 0.5 or tipo == "casotto_di_assi"
        cort = finitura == "con_corteccia"
        rpal = rr.uniform(0.045, 0.065)
        angoli = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        zfront = Z0 + Hg
        zback = zfront + (P_ * math.tan(math.radians(PEND)) if ftetto == "una_falda" else 0)
        alti = {(x0, y0): zfront, (x1, y0): zfront, (x1, y1): zback, (x0, y1): zback}
        for (xa, ya) in angoli:
            if tipo == "addossato_al_muro" and ya == y1: continue
            if tipo == "casotto_su_pali":
                C.palo([xa, ya, -0.0], alti[(xa, ya)] + 0.02, rpal * 1.15, squadrato=squad, corteccia=cort)
                if base_ == "pali_infissi": G.sasso(L, "pietra", [xa + 0.05, ya - 0.04, 0.02], [0.16, 0.13, 0.08], C.n(), piatto=1)
            else:
                zb = 0.0 if base_ != "su_sassi" else Z0
                if base_ == "su_sassi": G.sasso(L, "pietra", [xa, ya, Z0 / 2 - 0.02], [0.24, 0.22, Z0 + 0.06], C.n(), piatto=1)
                C.palo([xa, ya, zb], alti[(xa, ya)] - zb + 0.02, rpal, squadrato=squad, corteccia=cort)
        if W > 1.6:
            for ya in (y0,) + (() if tipo == "addossato_al_muro" else (y1,)):
                C.palo([0, ya, 0 if tipo != "casotto_su_pali" else 0], alti[(x0, ya)] - (0 if tipo == "casotto_su_pali" else (Z0 if base_ == "su_sassi" else 0)) + 0.02, rpal * 0.85, squadrato=squad, corteccia=cort)
        # correnti in cima (dormienti) e in basso (soglia)
        for (a, b) in [((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x0, y1), (x1, y1)), ((x0, y0), (x0, y1))]:
            za, zb_ = alti[a] + 0.02, alti[b] + 0.02
            if tipo == "addossato_al_muro" and a[1] == y1 and b[1] == y1: continue
            G.asse(L, "palo" if squad else "palo_corteccia", [a[0], a[1], za], [b[0], b[1], zb_], 0.08, 0.07, [0, 0, 1], C.n(), smusso=0.012, storta=0.006)
            if base_ == "soglia_di_trave" or tipo == "casotto_su_pali":
                G.asse(L, "palo" if squad else "palo_corteccia", [a[0], a[1], Z0 + 0.04], [b[0], b[1], Z0 + 0.04], 0.1, 0.08, [0, 0, 1], C.n(), smusso=0.014, storta=0.004)
        if tipo == "casotto_su_pali":                                               # pavimento di assi sopra i pali
            for k, yy in enumerate(np.arange(y0 + 0.08, y1 - 0.04, 0.17)):
                G.asse(L, "asse" if k % 2 else "asse2", [x0 - 0.03, yy, Z0 + 0.095], [x1 + 0.03, yy, Z0 + 0.095], 0.16, 0.025, [0, 0, 1], C.n(), storta=0.002)
            for xb in (x0 + 0.12, x1 - 0.12):                                       # controventi incrociati fra i pali
                if rr.random() < 0.7: G.verga(L, "palo_corteccia", np.linspace([xb * 0 + x0, y0 - 0.01, 0.1], [x1, y0 - 0.01, Z0 - 0.05], 8), 0.025, C.n(), k=7)
                break
        # ---- botola sulla facciata (porta delle galline) e porticina
        bw = misura("botola_larga"); bh = bw * rr.uniform(1.15, 1.45); bs = (W - bw) * rr.uniform(0.25, 0.75)
        zb0 = Z0 + 0.05 + (0.02 if tipo == "casotto_su_pali" else 0.08)
        buco_f = (bs, bs + bw, zb0, zb0 + bh)
        sfond = None
        if "graticcio_sfondato" in segni:
            sfond = (rr.uniform(0.35, max(0.4, P_ - 0.35)), Z0 + rr.uniform(0.25, 0.55), rr.uniform(0.14, 0.24), rr.uniform(0.1, 0.18))
        # ---- pareti: facciata, fianchi, retro (timpani dei fianchi con due falde)
        zr_due = zfront + (P_ / 2) * math.tan(math.radians(PEND))
        def cima_fianco(lato):
            if ftetto == "due_falde": return lambda s: zfront + (P_ / 2 - np.abs(s - P_ / 2)) * math.tan(math.radians(PEND))
            return (lambda s: zfront + s * math.tan(math.radians(PEND))) if lato < 0 else (lambda s: zback - s * math.tan(math.radians(PEND)))
        muri = [("davanti", (x0, y0), (x1, y0), [0, -1, 0], zfront, [buco_f]),
                ("destra", (x1, y0), (x1, y1), [1, 0, 0], cima_fianco(1 if ftetto == "una_falda" else 1) if ftetto == "due_falde" else (lambda s: zfront + s * math.tan(math.radians(PEND))), [])]
        if tipo != "addossato_al_muro": muri.append(("dietro", (x1, y1), (x0, y1), [0, 1, 0], zback, []))
        muri.append(("sinistra", (x0, y1), (x0, y0), [-1, 0, 0], (lambda s: zr_due - np.abs(s - P_ / 2) * math.tan(math.radians(PEND))) if ftetto == "due_falde" else (lambda s: zback - s * math.tan(math.radians(PEND))), []))
        zwall0 = Z0 + (0.06 if tipo == "casotto_su_pali" or base_ == "soglia_di_trave" else 0.02)
        for nome, A, B, nrm, zt, buchi in muri:
            sf = sfond if (sfond and nome == "destra") else None
            zt_ = (lambda s, f=zt: f(s) - 0.01) if callable(zt) else zt - 0.01
            A_ = np.asarray(A, float); B_ = np.asarray(B, float)
            # le pareti stanno fra i pali: si accorciano del raggio del palo
            d = (B_ - A_) / np.linalg.norm(B_ - A_); A2 = A_ + d * rpal * 0.6; B2 = B_ - d * rpal * 0.6
            off = np.asarray(nrm[:2], float) * 0.0
            buchi2 = [(b[0] - rpal * 0.6, b[1] - rpal * 0.6, b[2], b[3]) for b in buchi]
            if pareti in ("graticcio_di_nocciolo", "graticcio_intonacato", "pali_e_vimini_radi"):
                sp_ = C.graticcio(A2, B2, zwall0, zt_, nrm, fitto=(pareti != "pali_e_vimini_radi"), buchi=buchi2, sfondato=sf, sporge=(0.03, 0.03))
                if INTON: C.intonaco(A2, B2, zwall0, zt_, nrm, sp_, buchi=buchi2, staccato=0.08 + 0.17 * C.st, sfondato=sf)
            else:
                C.assito(A2, B2, zwall0, zt_, nrm, verticale=(pareti == "assi_verticali"), buchi=buchi2, sfondato=sf)
        # cornice della botola: due ritti e architrave
        bxa, bxb = x0 + bs, x0 + bs + bw
        for xx in (bxa - 0.02, bxb + 0.02):
            G.asse(L, "asse2", [xx, y0 - 0.035, zb0 - 0.03], [xx, y0 - 0.035, zb0 + bh + 0.05], 0.045, 0.035, [0, -1, 0], C.n())
        G.asse(L, "asse2", [bxa - 0.06, y0 - 0.04, zb0 + bh + 0.03], [bxb + 0.06, y0 - 0.04, zb0 + bh + 0.03], 0.06, 0.04, [0, -1, 0], C.n())
        G.asse(L, "asse2", [bxa - 0.05, y0 - 0.04, zb0 - 0.02], [bxb + 0.05, y0 - 0.04, zb0 - 0.02], 0.05, 0.04, [0, -1, 0], C.n())
        sporco = "colature_di_sterco" in segni
        if sporco and "asse_sterco" not in L.mat:
            L.materiale("asse_sterco", G.sporca(G.sporca(G.t_legno(C.n(), C.LG, C.st * 1.3), C.n(), [0.86, 0.85, 0.8], 0.6, verso="giu"), C.n(), [0.3, 0.26, 0.18], 0.3, macchia=12))
        if porta == "botola_a_saracinesca":                                          # tavoletta nelle guide, alzata a metà, corda a un piolo
            alz = rr.uniform(0.3, 0.9) * bh
            for xx in (bxa - 0.005, bxb + 0.005):
                G.asse(L, "asse2", [xx, y0 - 0.07, zb0 - 0.02], [xx, y0 - 0.07, zb0 + 2 * bh + 0.04], 0.025, 0.03, [0, -1, 0], C.n())
            zt0 = zb0 + alz; G.asse(L, "asse", [(bxa + bxb) / 2, y0 - 0.06, zt0], [(bxa + bxb) / 2, y0 - 0.06, zt0 + bh + 0.02], bw + 0.03, 0.018, [0, -1, 0], C.n())
            ztop = zt0 + bh + 0.02; piolo = np.array([bxb + 0.18, y0 - 0.05, min(ztop + 0.3, zfront - 0.06)])
            G.estrudi(L, "corda", np.array([[(bxa + bxb) / 2, y0 - 0.06, ztop], [(bxa + bxb) / 2, y0 - 0.07, ztop + 0.05], piolo + [0, -0.01, 0.02], piolo + [0.0, -0.015, -0.25]]), G.tondo(0.005, 5), tappi=False)
            G.verga(L, "palo", np.array([piolo + [0, 0.04, 0], piolo + [0, -0.06, 0.01]]), 0.012, C.n(), rastrema=0.1)
        elif porta == "porticina_con_cardini_di_cuoio":                               # tre assi su due traverse, aperta di lato
            ap = rr.uniform(0.3, 1.2); hinge = np.array([bxa - 0.01, y0 - 0.05, 0]); dd = np.array([math.cos(-ap), math.sin(-ap), 0])
            for k in range(3):
                c0 = hinge + dd * (bw / 3 * (k + 0.5)); G.asse(L, "asse", [c0[0], c0[1], zb0], [c0[0], c0[1], zb0 + bh], bw / 3 - 0.004, 0.02, [-dd[1], dd[0], 0] if True else nf, C.n())
            for zz in (zb0 + 0.06, zb0 + bh - 0.06):
                G.asse(L, "asse2", hinge + dd * 0.01 + [0, 0, zz] + np.array([-dd[1], dd[0], 0]) * -0.02, hinge + dd * (bw - 0.01) + [0, 0, zz] + np.array([-dd[1], dd[0], 0]) * -0.02, 0.05, 0.02, [0, 0, 1], C.n())
                G.asse(L, "cuoio", hinge + [-0.06, 0.012, zz], hinge + dd * 0.08 + [0, 0, zz], 0.04, 0.006, np.array([-dd[1], dd[0], 0]), C.n())
        elif porta == "graticcio_appoggiato":                                          # pannellino di graticcio appoggiato di sbieco
            A_ = np.array([x0 + bs - 0.08, y0 - 0.2]); B_ = np.array([x0 + bs + bw + 0.1, y0 - 0.16])
            C.graticcio(A_, B_, zb0 - 0.05 if tipo != "casotto_su_pali" else Z0 + 0.1, zb0 + bh + 0.05, [0, -1, 0], fitto=True, passo=0.12, r_pal=0.012)
        # ---- scaletta (solo su pali)
        if scaletta:
            piede = np.array([x0 + bs + bw / 2 + rr.uniform(-0.1, 0.1), y0 - Z0 * rr.uniform(1.0, 1.4), 0.0]); cima = np.array([x0 + bs + bw / 2, y0 - 0.06, zb0 - 0.02])
            dd = cima - piede; Lr = np.linalg.norm(dd); sv = np.cross(dd / Lr, [1, 0, 0]); sv = sv if sv[2] > 0 else -sv
            if scaletta == "asse_con_listelli":
                G.asse(L, "asse_sterco" if sporco else "asse", piede, cima, rr.uniform(0.2, 0.28), 0.025, sv, C.n(), insella=0.01)
                for t in np.arange(0.08, 0.95, 0.12 / Lr * 1.0):
                    c = piede + dd * t + sv * 0.022
                    G.asse(L, "asse_sterco" if sporco and rr.random() < 0.6 else "asse2", c - [0.11, 0, 0], c + [0.11, 0, 0], 0.025, 0.018, sv, C.n())
            elif scaletta == "palo_con_tacche":
                G.verga(L, "palo", np.linspace(piede, cima, 8), 0.05, C.n(), rastrema=0.15, k=9)
                for t in np.arange(0.1, 0.92, 0.16):
                    c = piede + dd * t + sv * 0.045; G.asse(L, "palo", c - [0.05, 0, 0], c + [0.05, 0, 0], 0.04, 0.03, sv, C.n())
            else:
                G.asse(L, "asse_sterco" if sporco else "asse", piede, cima, 0.3, 0.03, sv, C.n())
                for t in np.arange(0.1, 0.95, 0.1):
                    c = piede + dd * t + sv * 0.025; G.verga(L, C.verga_mat(), np.linspace(c - [0.15, 0, 0], c + [0.15, 0, 0], 5), 0.01, C.n())
        # ---- tetto
        tsx = rr.uniform(0.12, 0.25); tgr = rr.uniform(0.18, 0.32) if manto in ("paglia", "canna") else rr.uniform(0.1, 0.2)
        zc = C.tetto(x0 - 0.02, x1 + 0.02, y0, y1 + (0.0 if tipo != "addossato_al_muro" else -0.02), zfront + 0.06, PEND, manto, forma=ftetto, sporto=(tgr, tsx),
                     zavorra=zavorra, muschio="muschio_sul_tetto" in segni, rattoppo="rattoppo" in segni)
        H_tot = zc + 0.3
        # ---- posatoi dentro (si vedono dalle fessure, dalla botola e dalle pareti rade)
        zp = Z0 + min(misura("posatoi_quota"), Hg * 0.7)
        if posatoi == "pertiche_tonde":
            for k in range(1 if P_ < 1.1 else 2):
                yy = y0 + P_ * (0.35 + 0.3 * k); G.verga(L, "palo", np.linspace([x0 + 0.02, yy, zp + 0.08 * k], [x1 - 0.02, yy, zp + 0.08 * k], 6), 0.022, C.n(), rastrema=0.1, k=8)
        elif posatoi:
            for k in range(3):
                yy = y0 + P_ * (0.25 + 0.22 * k); G.verga(L, "palo", np.linspace([x0 + 0.02, yy, Z0 + 0.25 + 0.18 * k], [x1 - 0.02, yy, Z0 + 0.25 + 0.18 * k], 6), 0.02, C.n(), rastrema=0.1, k=8)
            for xx in (x0 + 0.15, x1 - 0.15):
                G.asse(L, "asse2", [xx, y0 + 0.2, Z0 + 0.12], [xx, y0 + P_ * 0.75, Z0 + 0.65], 0.06, 0.025, [1, 0, 0], C.n())
        # ---- nidi
        if nidi == "cassette_di_assi":                                                # cassetta dei nidi appesa fuori sul fianco sinistro, col coperchio
            cx = x0 - 0.17; cy0, cy1 = y0 + 0.12, min(y1 - 0.12, y0 + 0.12 + rr.uniform(0.5, 0.8)); cz0 = Z0 + 0.15
            hb = 0.32
            G.asse(L, "asse", [cx, cy0, cz0], [cx, cy1, cz0], 0.32, 0.022, [0, 0, 1], C.n())
            for yy in (cy0, cy1): G.asse(L, "asse", [cx, yy, cz0], [cx, yy, cz0 + hb], 0.32, 0.022, [0, 1, 0], C.n())
            G.asse(L, "asse", [cx - 0.16, cy0, cz0 + hb * 0.45], [cx - 0.16, cy1, cz0 + hb * 0.45], hb * 0.9, 0.022, [-1, 0, 0], C.n())
            G.asse(L, "asse2", [cx - 0.02, cy0 - 0.02, cz0 + hb + 0.04], [cx - 0.02, cy1 + 0.02, cz0 + hb + 0.04], 0.4, 0.022, [-0.35, 0, 1], C.n())
            G.asse(L, "cuoio", [x0 - 0.01, (cy0 + cy1) / 2 - 0.1, cz0 + hb + 0.07], [x0 - 0.01, (cy0 + cy1) / 2 + 0.1, cz0 + hb + 0.07], 0.06, 0.006, [-1, 0, 0.3], C.n())
            C.fili_paglia([cx, (cy0 + cy1) / 2], 0.12, 30, z=cz0 + 0.02)
        elif nidi == "ceste_di_paglia":                                              # cesta appesa sotto lo sporto
            cc = np.array([x1 + 0.0 + 0.12, y0 + P_ * 0.4, zfront - 0.32])
            if tipo == "casotto_su_pali": cc[2] = Z0 + 0.35
            prof = [(0.02, 0.0), (0.11, 0.015), (0.16, 0.07), (0.17, 0.15)]
            for zz in np.arange(0.005, 0.15, 0.014):
                rz = np.interp(zz, [p[1] for p in prof], [p[0] for p in prof]); aa = np.linspace(0, 2 * math.pi, 40)
                G.estrudi(L, C.verga_mat(), np.c_[cc[0] + rz * np.cos(aa), cc[1] + rz * np.sin(aa) * 1.0, cc[2] + zz + 0.003 * np.sin(aa * 7)], G.tondo(0.006, 5), tappi=False)
            G.tornio(L, "paglia_filo", [(0.0, 0.05), (0.08, 0.06), (0.14, 0.11), (0.15, 0.13)], cc, k=20)
            C.fili_paglia(cc[:2], 0.12, 20, z=cc[2] + 0.13, verso_su=0.3)
            G.estrudi(L, "corda", np.array([cc + [0.16, 0, 0.15], [x1 + 0.03, cc[1], cc[2] + 0.28], cc + [-0.16, 0, 0.15]]), G.tondo(0.005, 5), tappi=False)
        else:
            C.fili_paglia([x0 + bs + bw / 2, y0 + 0.05], 0.18, 40, z=zb0 - 0.04)
        if "piume_e_paglia_che_escono" in segni:
            C.fili_paglia([x0 + bs + bw / 2, y0 - 0.03], 0.1, 25, z=zb0 - 0.03, verso_su=0.2)
            if tipo == "casotto_su_pali": C.piume([x0 + bs + bw / 2, y0 - 0.4], 0.5, 25)

    # ---- recinto davanti (corte delle galline) con un varco
    if recinto != "nessuno" and tipo != "stia_di_vimini":
        rx0, rx1, ry0 = x0 - 0.5, x1 + 0.5, y0 - rr.uniform(1.4, 2.1)
        hR = rr.uniform(0.55, 0.9); fit = recinto == "graticcio_basso"
        varco = rr.uniform(0.2, 0.6)
        lati = [((rx0, y0 - 0.02), (rx0, ry0), [-1, 0, 0]), ((rx0, ry0), (rx0 + (rx1 - rx0) * varco, ry0), [0, -1, 0]),
                ((rx0 + (rx1 - rx0) * varco + 0.6, ry0), (rx1, ry0), [0, -1, 0]), ((rx1, ry0), (rx1, y0 - 0.02), [1, 0, 0])]
        for A, B, nrm in lati:
            if np.hypot(B[0] - A[0], B[1] - A[1]) < 0.3: continue
            C.palo([A[0], A[1], 0], hR + 0.08, 0.03, corteccia=True); C.palo([B[0], B[1], 0], hR + 0.08, 0.03, corteccia=True)
            C.graticcio(A, B, 0.0, hR, nrm, fitto=fit, r_pal=0.012 if fit else 0.016, passo=0.3 if fit else 0.45, r_verga=None if fit else (0.014, 0.024))
    elif recinto != "nessuno":
        recinto = "nessuno"; sc["recinto"] = recinto; avvisi.append("stia di vimini: niente recinto (la stia è già la gabbia)")

    # ---- acqua e cibo
    if acqua != "niente":
        cw = np.array([rr.uniform(x0 + 0.1, x1 - 0.1) * 0.5 + 0.55, y0 - rr.uniform(0.5, 1.0), 0.0]) if tipo != "stia_di_vimini" else np.array([x1 + 0.45, y0 - 0.35, 0.0])
        if acqua == "mezzo_tronco_scavato":                                            # mezzo tronco col cavo
            Lt = rr.uniform(0.6, 1.0); rt = rr.uniform(0.11, 0.16)
            aa = np.linspace(math.pi, 2 * math.pi, 14); prof_o = np.c_[np.cos(aa) * rt, np.sin(aa) * rt]
            prof_i = np.c_[np.cos(aa[::-1]) * rt * 0.75, np.sin(aa[::-1]) * rt * 0.72]
            prof = np.vstack([prof_o, prof_i])
            Pp = np.linspace(cw - [Lt / 2, 0, -rt], cw + [Lt / 2, 0, rt], 2); Pp[:, 2] = rt
            G.estrudi(L, "palo_corteccia", np.linspace(cw + [-Lt / 2, 0, rt], cw + [Lt / 2, 0, rt], 6), prof, su=[0, 0, 1], tappi=False)
            # testate piene
            for sx in (-1, 1):
                ring = np.c_[np.full(14, cw[0] + sx * Lt / 2), cw[1] + prof_o[:, 0], rt + prof_o[:, 1]]
                L.aggiungi("palo", np.vstack([ring, [[cw[0] + sx * Lt / 2, cw[1], rt * 0.4]]]), [[i, i + 1, 14] if sx > 0 else [i + 1, i, 14] for i in range(13)], np.vstack([ring[:, 1:], [[cw[1], rt * 0.4]]]))
            L.materiale("acqua", dict(col=lin(np.array([0.18, 0.2, 0.18]))[None, None, :] * np.ones((8, 8, 3)), alt=np.zeros((8, 8)), tile=(1, 1), ruvido=0.05, forza=0.1))
            Q = np.array([[[cw[0] - Lt / 2 + 0.03, cw[1] - rt * 0.62, rt * 0.6], [cw[0] - Lt / 2 + 0.03, cw[1] + rt * 0.62, rt * 0.6]], [[cw[0] + Lt / 2 - 0.03, cw[1] - rt * 0.62, rt * 0.6], [cw[0] + Lt / 2 - 0.03, cw[1] + rt * 0.62, rt * 0.6]]])
            G.foglio(L, "acqua", 2, 2, Q, Q[..., :2])
        else:                                                                           # coccio di terracotta
            L.materiale("coccio", G.t_tinta([0.62, 0.36, 0.22], 0.85))
            G.tornio(L, "coccio", [(0.0, 0.0), (0.12, 0.0), (0.16, 0.03), (0.19, 0.09), (0.2, 0.1), (0.175, 0.1), (0.15, 0.04), (0.0, 0.025)], cw, k=28, seme=C.n(), irr=0.02)
            L.materiale("acqua", dict(col=lin(np.array([0.18, 0.2, 0.18]))[None, None, :] * np.ones((8, 8, 3)), alt=np.zeros((8, 8)), tile=(1, 1), ruvido=0.05, forza=0.1))
            G.tornio(L, "acqua", [(0.0, 0.07), (0.17, 0.07)], cw, k=24)

    righe = [f"{tipo.replace('_', ' ')} · {(manto or 'vimini').replace('_', ' ')} · {ftetto.replace('_', ' ')}",
             f"{pareti.replace('_', ' ')} · porta {porta.replace('_', ' ')}" + (f" · scaletta {scaletta.replace('_', ' ')}" if scaletta else ""),
             ", ".join(x.replace("_", " ") for x in [s for s in segni if s != "niente"] + ([f"recinto {recinto.replace('_', ' ')}"] if recinto != "nessuno" else []) + [stato, legno])]
    ingombro = [GX1 - GX0, GY1 - GY0, max(H_tot, 1.4)]
    return sc, m, righe, ingombro


COSTRUTTORI = {"pollaio": pollaio}
def costruttore(pezzo):
    """Il pollaio sta qui; ogni altro annesso nel suo modulo annesso_<pezzo>.py, caricato solo quando serve
    (così un annesso in lavorazione non ferma gli altri)."""
    if pezzo not in COSTRUTTORI:
        import importlib
        COSTRUTTORI[pezzo] = getattr(importlib.import_module("annesso_" + pezzo), pezzo)
    return COSTRUTTORI[pezzo]


def costruisci(pezzo, posizione=(0.0, 0.0, 0.0), rotazione=0.0, seme=1, scelte=None, python=None, cache=None):
    """Per le scene (campo.py, villaggio): aggiunge alla scena Blender aperta un annesso o un attrezzo di questo generatore
    (aratro, erpice, covone, arnia, trogolo, mangiatoia…) senza il suo suolo né il muro di fondo (SOLO_PEZZO=1).
    La prima volta lo costruisce in un processo a parte e lo tiene in cache per pezzo+seme+scelte (ANNESSI_CACHE).
    Restituisce (oggetti, riga_registro); gli oggetti sono figli di un vuoto messo in posizione e ruotato attorno a z."""
    import bpy, hashlib, subprocess
    scelte = dict(scelte or {}); qui = os.path.dirname(os.path.abspath(__file__))
    base = cache or os.environ.get("ANNESSI_CACHE") or os.path.join(qui, "..", "cache", "annessi")
    chiave = hashlib.sha1(json.dumps([pezzo, int(seme), scelte], sort_keys=True).encode()).hexdigest()[:16]
    cart = os.path.join(base, f"{pezzo}-{seme}-{chiave}")
    if not os.path.exists(os.path.join(cart, pezzo + ".json")):
        env = {**os.environ, "ANNESSO": pezzo, "SCHEDE": json.dumps(scelte), "SOLO_PEZZO": "1"}
        r = subprocess.run([python or sys.executable, os.path.join(qui, "annesso.py"), str(seme), cart], env=env, capture_output=True, text=True)
        if r.returncode: raise RuntimeError(pezzo + " non costruito: " + r.stderr[-2000:])
    reg = json.load(open(os.path.join(cart, pezzo + ".json"), encoding="utf-8"))
    with bpy.data.libraries.load(os.path.join(cart, pezzo + ".blend")) as (src, dst): dst.objects = list(src.objects)
    nuovi = [o for o in dst.objects if o is not None]
    radice = bpy.data.objects.new(f"{pezzo}_{seme}", None); bpy.context.scene.collection.objects.link(radice)
    for o in nuovi: bpy.context.scene.collection.objects.link(o); o.parent = radice
    radice.location = posizione; radice.rotation_euler = (0, 0, rotazione)
    return [radice] + nuovi, {"pezzo": pezzo, "seme": reg["seme"], "righe": reg["righe_pezzo"], "scelte": reg["regole"]["scelte"], "cache": cart}


# ============================================================================ main
if __name__ == "__main__":
    import bpy
    from schede import RegoleSchede, fattore_sposta
    from regole import RICERCA, CARTELLA_REGOLE
    SEME, OUT = int(sys.argv[-2]), sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
    PEZZO = os.environ.get("ANNESSO", "pollaio")
    bpy.ops.wm.read_factory_settings(use_empty=True)                         # niente cubo di partenza
    _sc = json.loads(os.environ.get("SCHEDE", "{}") or "{}")
    R = RegoleSchede(PEZZO, SEME, lusso=_sc.get("lusso"))
    SC = R._scelte; REG = json.load(open(os.path.join(CARTELLA_REGOLE, PEZZO + ".json"), encoding="utf-8"))
    sv = json.load(open(os.path.join(RICERCA, "schede-variabili", PEZZO + ".json"), encoding="utf-8"))
    CM = sv.get("caso_medio", "")
    contesto = {"V-LUS": R.scale.get("V-LUS"), "V-REG": SC.get("regione", "centro_europea"), "V-EPO": "basso_medioevo", "V-STG": SC.get("stagione", "estate"),
                "V-MES": SC.get("mestiere", "casa"), "V-INS": "villaggio", "V-CLI": SC.get("clima"), "V-STA": None, "V-ETA": None, "V-RIP": None}
    def _var(sez, vid):
        for v in sv["sezioni"][sez]:
            if v["id"] == vid: return v
    def freq(sez, vid):
        out = {}
        for x in _var(sez, vid)["valori"]:
            f = x.get("frequenza", 0.0)
            for cod, fatt in (x.get("sposta") or {}).items():
                if contesto.get(cod): f *= fattore_sposta(cod, fatt, contesto[cod], CM)
            out[x["id"]] = f
        return out
    def estrai(nome, sez, vid, ammessi=None):
        if nome in SC and (ammessi is None or SC[nome] in ammessi): return SC[nome]
        fq = freq(sez, vid); ids = [k for k in fq if ammessi is None or k in ammessi] or list(ammessi or fq)
        p = np.array([max(fq.get(k, 0.0), 1e-6) for k in ids]); return ids[int(R.caso(nome).choice(len(ids), p=p / p.sum()))]
    def estrai_molti(nome, sez, vid, ammessi=None, vuoto="niente"):
        if nome in SC: return SC[nome] if isinstance(SC[nome], list) else [SC[nome]]
        primo = estrai(nome, sez, vid, ammessi); out = [primo]
        if primo == vuoto: return out
        fq = freq(sez, vid); rc = R.caso(nome + "_altri")
        for k, f in fq.items():
            if k not in out and k != vuoto and (ammessi is None or k in ammessi) and rc.random() < f * 0.5: out.append(k)
        return out
    rm = R.caso("misure_" + PEZZO)
    def misura(vid):
        if vid in SC and isinstance(SC[vid], (int, float)): return float(SC[vid])
        v = _var("misure", vid); a, b = v["campo"]; return float(rm.triangular(a, min(max(v.get("moda", (a + b) / 2), a), b), b))
    # materiali comuni: legno, finitura, stato (scelte che valgono per tutto l'annesso: coerenza «stesso legno»)
    stato = estrai("stato", "materiali_finitura_decoro", "stato")
    contesto["V-STA"] = stato
    legno_s = estrai("legno", "materiali_finitura_decoro", "legno", ammessi=["castagno", "quercia", "abete"])
    finitura = estrai("finitura", "materiali_finitura_decoro", "finitura")
    mat_ = lambda n: json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", n + ".json"), encoding="utf-8"))
    LG = mat_({"castagno": "legno-castagno", "quercia": "legno-quercia", "abete": "legno-abete"}[legno_s])
    PI = mat_(["pietra-calcare-arenaria", "pietra-granito", "pietra-arenaria-bruna", "pietra-gneiss"][int(R.caso("pietra").integers(4))])
    L = G.Lavoro(SEME); rng = np.random.default_rng(SEME * 7 + 11)
    C = Cortile(L, SEME, stato, LG, PI, rng); C.legno_scelto = legno_s; C.finitura = finitura
    if finitura == "imbiancato_a_calce":                                       # scialbo di calce che si scrosta lungo la fibra (t_legno, calce=True)
        L.mat["asse"] = G.t_legno(SEME + 6, LG, C.st, calce=True); L.mat["asse2"] = G.t_legno(SEME + 7, LG, C.st, calce=True)
        L.mat["palo"] = G.t_legno(SEME + 5, LG, C.st * 1.2, tile=(0.3, 1.0), nu=192, nv=640, calce=True)
    if finitura == "con_corteccia": L.mat["palo"] = L.mat["palo_corteccia"]          # pali e correnti con la corteccia
    avvisi = []
    scelte, misure, righe, ingombro = costruttore(PEZZO)(C, R, SC, estrai, estrai_molti, misura, avvisi)
    L.costruisci(PEZZO)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, PEZZO + ".blend"))
    R.registro["scelte"].update(scelte); R.registro["misure"].update(misure)
    gruppi = REG["variabili"]["gruppi"]
    def voce(nome, valore):
        return {"variabile": gruppi.get(nome, nome), "valore": valore, "stato": "non si applica" if valore in (None, []) else "costruito", "valori_non_costruibili": []}
    R.registro["variabili"] = {k: voce(k, scelte.get(k)) for k in gruppi}
    tri = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in bpy.data.objects if o.type == "MESH")
    json.dump({"seme": SEME, "pezzo": PEZZO, "tipo": scelte.get("tipo"), "regole": R.registro, "avvisi": list(R.avvisi) + avvisi, "righe_pezzo": righe,
               "ingombro_m": [round(float(x), 2) for x in ingombro], "triangoli": tri},
              open(os.path.join(OUT, PEZZO + ".json"), "w"), indent=1, ensure_ascii=False, default=float)
    print(PEZZO.upper(), "OK", json.dumps(scelte, ensure_ascii=False), tri)
