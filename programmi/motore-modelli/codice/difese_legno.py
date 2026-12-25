# Bottega del legno delle difese (G4, 25/12): i pezzi scolpiti di forme/recinzione.py (pali con corteccia e taglio d'ascia,
# traverse spaccate, assi con chiodi, verghe, legacci, ferro piccolo) con le stesse trame e tinte della palizzata e della porta,
# così porta, posto di guardia, torre e tutto ciò che sta sulle difese esce della stessa fattura. Uso:
#   B = Bottega(SEME, legno, STATO, zq)   ->   B.palo(...), B.trave(...), B.asse(...), ...   poi B.scrivi()
import math, os, json
import numpy as np
QUI = os.path.dirname(os.path.abspath(__file__))
import importlib.util as _iu
_spec = _iu.spec_from_file_location("forme_recinzione", os.path.join(QUI, "forme", "recinzione.py")); FR = _iu.module_from_spec(_spec); _spec.loader.exec_module(FR)
lin, smooth = FR.lin, FR.smooth


class Bottega:
    def __init__(self, seme, legno, stato, zq=None):
        from regole import CARTELLA_REGOLE
        self.SEME = seme; self.zq = zq or (lambda x, y: 0.0)
        self.rr = np.random.default_rng(seme + 991)
        self.RC = json.load(open(os.path.join(CARTELLA_REGOLE, "recinzione.json"), encoding="utf-8"))
        SUP = json.load(open(FR.USURA, encoding="utf-8"))["materiali"]
        mat_ = lambda n: json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", n + ".json"), encoding="utf-8"))
        self.QW = {"nuovo": 0.0, "usato": 0.6, "vecchio": 1.0, "in_rovina": 1.0}.get(stato, 0.6)
        self.VECCHIO = {"nuovo": 0.0, "usato": 0.4, "vecchio": 0.8, "in_rovina": 1.0}.get(stato, 0.4)
        LGJ = mat_({"quercia": "legno-quercia", "castagno": "legno-castagno", "pino_o_abete": "legno-abete"}[legno])
        self.CO = self.RC["cortecce"][{"quercia": "quercia", "castagno": "castagno", "pino_o_abete": "abete"}[legno]]
        self.grigio = FR.lab_srgb(*SUP["legno_aperto"]["V-STA"]["vecchio"]["verso"]["lab"])
        QW = self.QW
        self.col_f = {"base": self.ingr(LGJ["colori"]["base"], QW), "scuro": self.ingr(LGJ["colori"]["vena"], QW), "chiaro": self.ingr(LGJ["colori"]["chiaro"], QW)}
        self.col_n = {"base": LGJ["colori"]["chiaro"], "scuro": LGJ["colori"]["base"], "chiaro": list(np.minimum(np.array(LGJ["colori"]["chiaro"]) * 1.12, 1))}
        self.MAT = {}; self.MG = {}

    def ingr(self, c, q): c = np.asarray(c, float); return list(c * (1 - q) + np.array(self.grigio) * q)

    def M(self, nome):
        if nome in self.MAT: return self.MAT[nome]
        s = self.SEME * 17 + len(self.MAT); NT = self.RC["trame"]["pixel"]; CO, QW = self.CO, self.QW
        if nome in ("corteccia", "corteccia_nuova"): c, h = FR.trama_corteccia(NT, s, {k: self.ingr(CO[k], QW * 0.35 * (nome == "corteccia")) for k in ("base", "scuro", "chiaro")}, solcata=CO["solcata"]); m = FR.materiale(nome, c, h, 0.9, 5, 1.0)
        elif nome == "fibra": c, h = FR.trama_fibra(NT, s, self.col_f, True); m = FR.materiale(nome, c, h, 0.85, 6, 1.0)
        elif nome == "fibra_nuova": c, h = FR.trama_fibra(NT, s, self.col_n, False); m = FR.materiale(nome, c, h, 0.75, 4, 0.8)
        elif nome == "tavola": c, h = FR.trama_fibra(NT, s, self.col_f, False); m = FR.materiale(nome, c, h, 0.8, 5, 0.9)
        elif nome == "testa": c, h = FR.trama_fibra(NT // 2, s, {k: list(np.array(v) * 0.85) for k, v in self.col_f.items()}, True); m = FR.materiale(nome, c, h, 0.9, 4, 0.8)
        elif nome == "verghe": c, h = FR.trama_corteccia(NT // 2, s, {k: self.ingr(self.RC["cortecce"]["nocciolo"][k], QW * 0.3) for k in ("base", "scuro", "chiaro")}, solcata=False); m = FR.materiale(nome, c, h, 0.8, 4, 0.8)
        elif nome == "corda": c, h = FR.trama_fibra(64, s, {"base": [0.62, 0.55, 0.42], "scuro": [0.42, 0.36, 0.27], "chiaro": [0.7, 0.64, 0.5]}, False); m = FR.materiale(nome, c, h, 0.95, 3, 0.6)
        elif nome == "argilla": c, h = FR.trama_terra(NT, s, {"base": [0.62, 0.52, 0.4], "scuro": [0.45, 0.37, 0.28], "chiaro": [0.72, 0.64, 0.52]}, 0.2); m = FR.materiale(nome, c, h, 0.95, 4, 0.9)
        else: m = FR.materiale_vertici(nome, {"ferro": 0.55, "pietra": 0.9, "acqua": 0.05, "tessuto": 0.95, "corno": 0.5}.get(nome, 0.8))
        self.MAT[nome] = m; return m

    def G(self, nome):
        B = self
        class _P:
            def aggiungi(self_, V, F, C, U=None):
                F = np.asarray(F); k = (nome, F.shape[1] if F.ndim == 2 else 0)
                if k not in B.MG: B.MG[k] = FR.Maglia(nome if k[1] in (4, 0) else f"{nome}_{k[1]}")
                B.MG[k].aggiungi(V, F, C, U)
        return _P()

    def tinta(self, V, seme, nuovo=False, piede=None, fuliggine=None):
        V_ = self.VECCHIO; f = FR.rumore3(V, 1.3, 4, seme); c = np.ones((len(V), 3)) * (0.92 + 0.1 * f)[:, None]
        z0 = piede if piede is not None else V[:, 2].min()
        bag = smooth(0.45, 0.0, V[:, 2] - z0) * (0.45 + 0.35 * V_); c = c * (1 - bag[:, None]) + np.array([0.42, 0.38, 0.33]) * bag[:, None]
        if not nuovo:
            li = smooth(0.55, 1.0, FR.rumore3(V, 4.5, 5, seme + 2)) * V_; c = c * (1 - 0.5 * li[:, None]) + np.array([1.35, 1.38, 1.25]) * 0.5 * li[:, None]
            mu = smooth(0.45, 1.0, FR.rumore3(V, 3.0, 4, seme + 3) + 0.9 * smooth(0.8, 0.0, V[:, 2] - z0)) * V_ * 0.8
            c = c * (1 - 0.7 * mu[:, None]) + np.array([0.6, 0.76, 0.36]) * 0.7 * mu[:, None]
        if fuliggine is not None:                                    # fuliggine sopra il braciere: sfuma dal centro, più forte in alto
            cx, cy, z1, r = fuliggine; d = np.hypot(V[:, 0] - cx, V[:, 1] - cy)
            fu = smooth(r, 0.0, d) * smooth(z1 - 1.0, z1, V[:, 2]) * (0.6 + 0.4 * smooth(-0.3, 0.8, FR.rumore3(V, 6, 3, seme + 9)))
            c = c * (1 - 0.75 * fu[:, None])
        return c

    def metti(self, V, F, U, info, ml, mt="testa", seme=0, nuovo=False, piede=None, fuliggine=None):
        C = self.tinta(V, seme, nuovo, piede, fuliggine); cap = info.get("cap")
        if cap is not None and mt:
            fc = cap[F].mean(1) > 0.5
            if fc.any(): self.G(mt).aggiungi(V, F[fc], C, U * 2.5); F = F[~fc]
        self.G(ml).aggiungi(V, F, C, U)

    def palo(self, p, h, r, seme, punta=True, nuovo=False, marcio=0.0, spezzato=False, scort=False, infisso=0.5, inclina=(0, 0), cima=None, fuliggine=None):
        p = np.asarray(p, float); base = p - np.array([0, 0, infisso]); top = np.asarray(cima, float) if cima is not None else p + np.array([inclina[0] * h, inclina[1] * h, h])
        V, F, U, info = FR.palo_tondo(base, top, r, seme, lati=14 if r > 0.08 else 10, taglio=("spezzato" if spezzato else "ascia"),
                                      punta=(r * float(self.rr.uniform(2.4, 3.6)) if punta and not spezzato else None), piede_marcio=marcio, storto=0.012, tile=(0.35, 0.7))
        self.metti(V, F, U, info, ("fibra_nuova" if nuovo else "fibra") if scort else ("corteccia_nuova" if nuovo else "corteccia"), "fibra_nuova" if nuovo else "testa", seme, nuovo, piede=p[2], fuliggine=fuliggine)
        return top

    def trave(self, a, b, r, seme, nuovo=False, cortec=True, fuliggine=None):
        V, F, U, info = FR.palo_tondo(np.asarray(a, float), np.asarray(b, float), r, seme, lati=10, taglio="segato", punta=None, storto=0.006, tile=(0.35, 0.7))
        self.metti(V, F, U, info, "corteccia" if cortec and not nuovo else ("fibra_nuova" if nuovo else "fibra"), "testa", seme, nuovo, fuliggine=fuliggine)

    def traversa(self, a, b, r, seme, nuovo=False):
        V, F, U, info = FR.traversa_spaccata(np.asarray(a, float), np.asarray(b, float), r, seme, lati=10, rotazione=self.rr.uniform(-0.5, 0.5) + math.pi / 2, cedimento=0.004)
        fd = info["dorso"][F].mean(1) > 0.6; fc = info["cap"][F].mean(1) > 0.5; C = self.tinta(V, seme, nuovo)
        self.G("corteccia").aggiungi(V, F[fd & ~fc], C, U); self.G("fibra_nuova" if nuovo else "fibra").aggiungi(V, F[~fd & ~fc], C * 1.04, U); self.G("testa").aggiungi(V, F[fc], C, U * 2)

    def asse(self, c0, lungo, largo, sp, seme, asse_, ldir, punta="piatta", nuovo=False, spacco=0.0, piede=None, posa=None, fuliggine=None):
        V, F, U, info = FR.asse_legno(np.asarray(c0, float), lungo, largo, sp, seme, asse=asse_, larghezza_dir=ldir, punta=punta, passo=0.04, nl=3, ns=2, spacco=spacco)
        if posa is not None: V = posa(V)
        self.metti(V, F, U, info, "fibra_nuova" if nuovo else "tavola", "testa", seme, nuovo, piede=piede, fuliggine=fuliggine)
        return V, F

    def ferro_piatto(self, c0, lungo, largo, sp, seme, asse_, ldir, punta="lancia", posa=None):
        V, F, U, info = FR.asse_legno(np.asarray(c0, float), lungo, largo, sp, seme, asse=asse_, larghezza_dir=ldir, punta=punta, passo=0.03, nl=2, ns=1, storta=0.002)
        if posa is not None: V = posa(V)
        f = FR.rumore3(V, 9, 3, seme); C = lin([0.17, 0.15, 0.13]) * (0.9 + 0.2 * f)[:, None]
        ru = smooth(0.2, 0.9, FR.rumore3(V, 14, 4, seme + 1)) * (0.3 + 0.6 * self.VECCHIO); C = C * (1 - ru[:, None]) + lin([0.42, 0.22, 0.1]) * ru[:, None]
        self.G("ferro").aggiungi(V, F, C)

    def chiodi(self, punti, normale, seme, posa=None):
        for k, p in enumerate(punti):
            V, F = FR.chiodo(p, normale, r=0.009, seme=seme + k)
            if posa is not None: V = posa(V)
            self.G("ferro").aggiungi(V, F, lin([0.14, 0.12, 0.11]) * np.ones((len(V), 3)))

    def legatura(self, c, r, seme, asse_=(0, 0, 1), giri=3):
        A = np.asarray(asse_, float); A /= np.linalg.norm(A); u = np.cross(A, [0.3, 1, 0.1]); u /= np.linalg.norm(u); w = np.cross(A, u)
        t = np.linspace(0, giri * 2 * math.pi, 30 * giri)
        P = np.asarray(c)[None] + np.cos(t)[:, None] * u[None] * r[0] + np.sin(t)[:, None] * w[None] * r[1] + A[None] * (t / (2 * math.pi) * 0.024)[:, None]
        V, F, U, info = FR.verga(P, 0.008, 0.007, seme, lati=5); self.G("corda").aggiungi(V, F, np.ones((len(V), 3)), U)

    def anello(self, c, r, rt, asse_, seme, n=16, colore=(0.16, 0.14, 0.12), mat="ferro"):
        A = np.asarray(asse_, float); A /= np.linalg.norm(A); u = np.cross(A, [0.31, 0.17, 1.0]); u /= np.linalg.norm(u); w = np.cross(A, u)
        t = np.linspace(0, 2 * math.pi, n + 1); P = np.asarray(c)[None] + (np.cos(t)[:, None] * u[None] + np.sin(t)[:, None] * w[None]) * r
        V, F, info = FR.tubo(P, np.full(len(P), rt), 6); self.G(mat).aggiungi(V, F, lin(colore) * np.ones((len(V), 3)))

    def scrivi(self):
        n = 0
        for (nome, _k), m in self.MG.items(): m.scrivi(self.M(nome)); n += m.ntri
        return n
