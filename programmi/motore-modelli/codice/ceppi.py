# Ceppi, tronchi e legname a terra (25/12), pezzo della libreria di regole. Thread «Creare alberi e cespugli del villaggio» (G6).
# Variabili dalla scheda ricerca-reale/schede-variabili/ceppi_e_tronchi.json (tipo, legno, stagione, stato, segni, posto);
# numeri in regole/ceppi.json; cortecce, legni, foglie e funghi da regole/albero.json (stesse tele di albero.py).
# Casi reali da cui si parte:
#  - ceppo d'abbattimento all'ascia: due bocche a cuneo da lati opposti, in mezzo la cresta di fibre strappate (cerniera);
#    ceppi delle scansioni E111 (0fa04be4 taglio, 58578307 rottura a schegge) per piede allargato e bocca;
#  - ceppaia di ceduo (Wytham Woods, nocciolo e castagno): ceppaia larga e bassa, monconi grigi dei tagli vecchi, polloni dritti;
#  - tronco sramato: monconi tagliati raso o lasciati lunghi, bocca d'ascia alla testa, zeppe sotto se messo a stagionare;
#  - tronco marcio: affonda nel suolo, la corteccia si stacca a lembi e lascia il legno grigio, muschio sopra, funghi sui fianchi;
#  - ceppo da spacco: tondo di tronco col piano pieno di tacche d'ascia e spaccature, ascia piantata, spaccati e trucioli attorno.
# Uso: python3 ceppi.py SEME CARTELLA   (SCHEDE='{"tipo":"tronco_marcio"}')   ·   per le scene: costruisci(posizione, seme, scelte, racc)
import os, sys, json
import numpy as np
QUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, QUI)
from regole import Regole, RICERCA
import vegetali as vg

PEZZO = "ceppi"

def _norm(v): return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)

def _rz(a): c, s = np.cos(a), np.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])

def scegli(R, sv, forzate, scale):
    s = {}
    def una(nome, sez, vid, escludi=(), ammessi=None):
        if nome in forzate: return forzate[nome]
        return vg.estrai(R.caso("var:" + nome), vg.pesi_variabile(vg.variabile(sv, sez, vid), scale), ammessi=ammessi, escludi=tuple(escludi))
    s["tipo"] = una("tipo", "forma_base", "tipo")
    s["legno"] = una("legno", "forma_base", "legno")
    s["stagione"] = una("stagione", "forma_base", "stagione", ammessi=(["autunno", "inverno"] if s["tipo"] == "mucchio_di_foglie" else None))
    s["stato"] = "marcio" if s["tipo"] == "tronco_marcio" else una("stato", "struttura", "stato", escludi=(("marcio",) if s["tipo"] in ("ceppo_da_spacco", "mucchio_di_foglie") else ()))
    s["posto"] = una("posto", "attorno", "posto", escludi=(("bordo_del_bosco",) if s["tipo"] == "ceppo_da_spacco" else ()))
    if "segni" in forzate:
        v = forzate["segni"]; s["segni"] = [x for x in (v if isinstance(v, list) else [v]) if x != "niente"]
    else:
        es = set()
        if s["stato"] == "fresco": es |= {"funghi_a_mensola", "muschio"}
        if s["stagione"] != "inverno": es.add("neve")
        r = R.caso("var:segni"); s["segni"] = []
        for x in vg.variabile(sv, "sopra_addosso", "segni")["valori"]:
            if x["id"] != "niente" and x["id"] not in es and r.random() < x["frequenza"] * 2.0: s["segni"].append(x["id"])
        s["segni"] = s["segni"][:3]
    return s

# ------------------------------------------------------------------------------------------------ corteccia e bocche
class Legno:
    """Cortecce e colori del legno della specie scelta, dalle regole di albero.py (stesse tele dei suoi alberi)."""
    def __init__(self, R, s, racc):
        self.Ra = Regole("albero", R.seme); self.Da = self.Ra.dati; self.SP = self.Da["specie"][s["legno"]]
        self.D = R.dati; self.s = s; self.racc = racc; self.mat = "corteccia:" + s["legno"]
        COR = self.Da["corteccia"]; sol = self.SP["solchi"]; self.base = np.array(self.SP["corteccia_colore"]) * 1.15
        self.h, rgba = vg.tela_corteccia(self.Ra.caso("tela"), self.SP["corteccia"], self.base, sol["largo_m"], sol["allungato"],
                                         metri=COR["tela_m"], px=COR["tela_px"], lichene=0.5 if s["stato"] != "fresco" else 0.15)
        racc.tele[self.mat] = rgba; self.COR = COR; self.sol = sol
        c = self.D["colori"]; L0 = np.array(self.SP["legno"])
        self.legno = {"fresco": L0 * 1.05, "stagionato": L0 * 0.45 + np.array(c["legno_grigio"]) * 0.55, "marcio": np.array(c["marcio"])}[s["stato"]]

    def tubo(self, pts, rr, rng, piede=0.0, sbuccia=0.0, affonda=0.0, muschio=0.0, lati=None, gobbe=0.0):
        """Tubo di corteccia lungo pts (raggi rr) con la tela della specie; sbuccia = parte della superficie senza corteccia
        (legno grigio a vista, 6-12 mm più dentro); muschio = quanto verde sulle facce di sopra. Ritorna (V, M, L, tb)."""
        pts = np.asarray(pts, float); rr = np.asarray(rr, float); Dm = 2 * rr.max()
        L = lati or int(np.clip(2 * np.pi * rr.max() / self.COR["lato_m"], 12, 90))
        tb = vg.tubo(pts, rr, L, min(0.04, max(0.012, rr.max() * 0.25)), chiudi=False); C = tb["C"]; th = tb["th"]; M, Lc = len(C), len(th)
        rip = max(1, int(round(np.pi * Dm * 1.15 / self.COR["tela_m"]))); U = np.repeat(th[None, :] / (2 * np.pi) * rip, M, 0)
        Vv = np.repeat(tb["s"][:, None], Lc, 1) / self.COR["tela_m"]
        hh = vg.campiona(self.h, U.ravel(), Vv.ravel()).reshape(M, Lc)
        Rr = np.maximum(tb["R"], 1e-3)[:, None]                         # i solchi non vanno oltre il 18% del raggio dell'anello (rami e radici sottili)
        k_ = 1 + (hh - 1) * np.minimum(self.sol.get("profondo_m", 0.02), 0.18 * Rr) / Rr
        if gobbe:                                                   # gobbe e ovalità del fusto vero: raggio che varia piano lungo l'asse e attorno
            ss = tb["s"][:, None]; ph = rng.uniform(0, 6.28, 4)
            k_ = k_ * (1 + gobbe * (0.6 * np.sin(ss * rng.uniform(1.2, 2.5) + ph[0]) + 0.4 * np.sin(ss * rng.uniform(3, 6) + ph[1]))
                         * (0.7 + 0.3 * np.cos(th[None, :] + ph[2])) + gobbe * 0.8 * np.cos(2 * th[None, :] + ph[3]))
        if piede: k_ = k_ * vg.piede(np.maximum(C[:, 2], 0), Dm, piede)[:, None] * (1 + 0.25 * piede * np.maximum(np.cos(3 * th + 1.0), -0.3)[None, :] * np.interp(np.maximum(C[:, 2], 0) / Dm, *vg.CURVA_PIEDE)[:, None])
        via = np.zeros((M, Lc), bool)
        if sbuccia > 0:                                             # lembi di corteccia caduta: macchie larghe e allungate lungo il fusto
            z = vg.rumore_punti(rng, np.c_[np.cos(th)[None, :].repeat(M, 0).ravel() * 1.5, np.sin(th)[None, :].repeat(M, 0).ravel() * 1.5, Vv.ravel() * 0.35], 1.0).reshape(M, Lc)
            via = z > np.quantile(z, 1 - sbuccia); k_ = np.where(via, k_.min() - min(0.012, rr.max() * 0.12) / max(rr.max(), 0.03), k_)
        V, F = vg.tubo_maglia(tb, k_)
        Nv = _norm(V - np.repeat(C, Lc, 0))
        if affonda: pass
        col = np.ones((len(V), 3)); colw = np.tile(self.legno, (len(V), 1)) * (0.85 + 0.25 * rng.random((len(V), 1)))
        if muschio > 0:                                             # muschio sulle facce di sopra e verso nord (+y), a chiazze
            m = np.clip(Nv[:, 2] * 0.8 + Nv[:, 1] * 0.3, 0, 1) * np.clip(0.6 + 0.7 * vg.rumore_punti(rng, V * 3.0, 1.0), 0, 1) * muschio
            mc = np.array(self.D["colori"]["muschio"])
            col = col * (1 - m[:, None]) + (mc / self.base)[None, :] * m[:, None]; colw = colw * (1 - m[:, None]) + mc * m[:, None]
        fv = via.ravel()[F].mean(1) > 0.5
        self.racc.aggiungi(self.mat, V, F[~fv], np.clip(col, 0, 1.4), np.c_[U.ravel(), Vv.ravel()])
        if fv.any():
            # legno a vista con le fibre lungo il fusto: righe scure fitte
            fib = 0.82 + 0.18 * np.sin(np.repeat(th[None, :], M, 0).ravel() * rng.uniform(40, 70) + rng.normal(0, 0.3, len(V)))
            self.racc.aggiungi("legno_vivo", V, F[fv], np.clip(colw * fib[:, None], 0, 1))
        return V, M, Lc, tb

    def bocca(self, ring, ctr, asse, tipo, rng, R_, crepe=True):
        """Faccia di taglio sull'anello ring (L,3) attorno a ctr, verso asse: «sega» (piana, segni di lama), «cuneo» (due bocche d'ascia
        e cresta di fibre in mezzo), «tacche» (piano del ceppo da spacco con le tacche), «schegge» (rottura), «marcio» (molle, scavato)."""
        L = len(ring); n_an = 9; asse = _norm(asse)
        lat = _norm(np.cross(asse, [0.31, 0.77, 0.55])); lat2 = np.cross(asse, lat)
        VT = [ring]
        for q in range(1, n_an + 1): VT.append(ctr + (ring - ctr) * (1 - q / (n_an + 0.25)))
        VT = np.vstack(VT); FT = []
        for q in range(n_an):
            for i in range(L - 1):
                a0, a1 = q * L + i, q * L + i + 1; FT += [(a0, a1, a1 + L), (a0, a1 + L, a0 + L)]
        d = VT - ctr; x = d @ lat / R_; y = d @ lat2 / R_; rad = np.clip(np.sqrt(x * x + y * y), 0, 1)
        off = np.zeros(len(VT))
        if tipo == "sega":
            off = 0.004 * np.sin(y * R_ * 260) * 0.3 + rng.normal(0, 0.0015, len(VT)) + x * R_ * rng.uniform(-0.08, 0.08)
        elif tipo == "cuneo":                                       # due bocche d'ascia: piani a 40-50° che salgono verso la cresta
            h = R_ * rng.uniform(*self.D["ceppo"]["cuneo"]); c0 = rng.uniform(-0.25, 0.25)
            off = h * np.clip(1 - np.abs(x - c0) * 1.1, 0, 1) ** 1.2
            off += 0.006 * np.abs(np.sin((np.abs(x - c0)) * 7.5 * np.pi)) * R_ / 0.3                 # gradini dei colpi
            cresta = np.abs(x - c0) < 0.12; off[cresta] += rng.uniform(0, 1, cresta.sum()) ** 3 * R_ * 0.25    # fibre strappate
        elif tipo == "tacche":
            off = rng.normal(0, 0.0015, len(VT))
        elif tipo == "schegge":
            off = rng.uniform(0, 1, len(VT)) ** 2.5 * R_ * rng.uniform(0.8, 1.6) * (0.3 + 0.7 * (1 - rad))
        elif tipo == "marcio":
            off = -R_ * 0.25 * (1 - rad) ** 1.5 * (0.6 + 0.4 * rng.random(len(VT))) + rng.normal(0, 0.006, len(VT))
        VT = VT + asse[None, :] * off[:, None]
        Lw = self.legno; anelli = rng.uniform(25, 60)
        cuore = (rad < rng.uniform(0.35, 0.7)) & (self.s["legno"] in ("quercia", "castagno", "olmo"))
        CT = Lw * (0.86 + 0.14 * np.cos(rad * anelli + rng.uniform(0, 6)))[:, None]
        CT[cuore] *= 0.78
        if tipo == "cuneo": CT *= (0.92 + 0.12 * (off > 0)[:, None])
        if tipo == "tacche":
            for _ in range(int(rng.integers(25, 60))):              # tacche d'ascia: righe scure strette e corte
                p0 = rng.uniform(-0.8, 0.8, 2); a = rng.uniform(0, np.pi); u = np.array([np.cos(a), np.sin(a)])
                dd = np.c_[x, y] - p0; t = dd @ u; w = np.abs(dd @ np.array([-u[1], u[0]]))
                m = (np.abs(t) < rng.uniform(0.12, 0.35)) & (w < 0.018); CT[m] *= 0.45; VT[m] -= asse * 0.004
        if crepe and self.s["stato"] != "fresco":                   # spaccature radiali dal midollo (legno che asciuga)
            ang = np.arctan2(y, x)
            for _ in range(int(rng.integers(2, 6))):
                a0 = rng.uniform(-np.pi, np.pi); m = (np.abs(np.angle(np.exp(1j * (ang - a0)))) < 0.03 + 0.02 * rad) & (rad > rng.uniform(0.05, 0.4))
                CT[m] *= 0.3; VT[m] -= asse * 0.003
        if self.s["stato"] == "marcio": CT *= (0.75 + 0.3 * rng.random((len(CT), 1)))
        CT[rad > 0.94] = CT[rad > 0.94] * 0.55 + np.array(self.SP["corteccia_colore"]) * 0.3          # alburno e cambio scuri al bordo
        self.racc.aggiungi("legno_vivo", VT, np.array(FT), np.clip(CT, 0, 1))
        return VT

# ------------------------------------------------------------------------------------------------ pezzi
def _ceppo(LG, R, s, rng, rg, mis, Dm=None, h=None, tipo_bocca=None):
    """Ceppo d'abbattimento: fusto corto col piede allargato e la bocca (cuneo d'ascia, sega o rottura a schegge)."""
    CP = R.dati["ceppo"]; Dm = Dm or rg.uniform(*CP["diam_m"]); h = h or rg.uniform(*CP["alto_m"])
    tipo_bocca = tipo_bocca or ("marcio" if s["stato"] == "marcio" else rg.choice(["cuneo", "cuneo", "sega", "schegge"]))
    amp = rg.uniform(0.2, 0.6)
    pts = np.array([[0, 0, -0.2], [0, 0, 0], [rng.normal(0, 0.01), rng.normal(0, 0.01), h * 0.5], [rng.normal(0, 0.02), rng.normal(0, 0.02), h]])
    V, M, L, tb = LG.tubo(pts, np.full(4, Dm / 2), rng, piede=amp, gobbe=0.04, sbuccia={"fresco": 0.0, "stagionato": 0.12, "marcio": 0.35}[s["stato"]],
                          muschio=(0.7 if "muschio" in s["segni"] else 0.0) + (0.3 if s["stato"] == "marcio" else 0.0))
    ring = V[(M - 1) * L:]; ctr = tb["C"][-1]
    LG.bocca(ring, ctr, tb["T"][-1], tipo_bocca, rng, Dm / 2 * float(vg.piede(np.array([h]), Dm, amp)[0]))
    _radici(LG, R, s, rng, Dm, amp)
    mis.update({"diametro_m": round(Dm, 2), "alto_m": round(h, 2), "bocca": tipo_bocca})
    return Dm, h, amp

def _radici(LG, R, s, rng, Dm, amp):
    """Radici affioranti: 3-6 contrafforti che scendono nel suolo e si assottigliano."""
    for k in range(int(rng.integers(3, 7))):
        a = rng.uniform(0, 2 * np.pi) ; d = np.array([np.cos(a), np.sin(a), 0]); Lr = Dm * rng.uniform(0.6, 1.3)
        t = np.linspace(0, 1, 7); P = d[None] * (Dm * 0.25 + Lr * t[:, None]); P[:, 2] = Dm * 0.3 * (1 - t) ** 1.4 - Dm * 0.12 * t
        P[:, :2] += np.cumsum(rng.normal(0, 0.02, (7, 2)), 0)
        LG.tubo(P, Dm * rng.uniform(0.1, 0.16) * (1 - 0.75 * t), rng, muschio=0.4 if "muschio" in s["segni"] else 0.0, lati=10)

def _tronco(LG, R, s, rng, rg, mis, Dm=None, Lt=None, centro=np.zeros(3), yaw=0.0):
    """Tronco sramato a terra: asse appena storto, rastremato, monconi dei rami, bocca d'ascia alla base, testa tagliata o spezzata."""
    TR = R.dati["tronco"]; Dm = Dm or rg.uniform(*TR["diam_m"]); Lt = Lt or rg.uniform(*TR["lungo_m"]); r0 = Dm / 2
    marcio = s["stato"] == "marcio"; zeppe = (s["stato"] == "stagionato" and rg.random() < TR["zeppe"]) and not marcio
    aff = r0 * (rg.uniform(0.25, 0.45) if marcio else 0.04); z0 = (0.1 if zeppe else 0.0) + r0 - aff
    n = 7; t = np.linspace(0, 1, n); Mr = _rz(yaw)
    ax = np.c_[(t - 0.5) * Lt, np.cumsum(rng.normal(0, TR["storto"] * Lt / n, n)) * np.sin(np.pi * t), np.zeros(n)]
    rr = r0 * (1 - 0.32 * t) * (1 + 0.18 * np.exp(-t * 18))                               # rastremato, più grosso al calcio
    ax[:, 2] = z0 - (r0 - rr) * 0.9
    P = ax @ Mr.T + centro
    V, M, L, tb = LG.tubo(P, rr, rng, gobbe=0.05, sbuccia={"fresco": 0.0, "stagionato": 0.1, "marcio": 0.45}[s["stato"]],
                          muschio=(0.75 if "muschio" in s["segni"] else 0.0) + (0.35 if marcio else 0.0))
    bocca0 = "marcio" if marcio else ("cuneo" if rg.random() < 0.7 else "sega"); bocca1 = "marcio" if marcio else rg.choice(["sega", "cuneo", "schegge"])
    LG.bocca(V[:L], tb["C"][0], -tb["T"][0], bocca0, rng, rr[0]); LG.bocca(V[(M - 1) * L:], tb["C"][-1], tb["T"][-1], bocca1, rng, rr[-1])
    # monconi dei rami: dalla metà in su, mai verso il suolo; tagliati raso (corti) o lunghi spezzati
    nm = int(rg.integers(*TR["monconi"]))
    for k in range(nm):
        u = rng.uniform(0.35, 0.97); i = int(u * (len(tb["C"]) - 1)); c = tb["C"][i]; T = tb["T"][i]
        a = rng.uniform(-0.3, np.pi + 0.3); nrm = _norm(np.cos(a) * tb["N"][i] + np.sin(a) * tb["B"][i])
        if nrm[2] < -0.2: nrm[2] = -nrm[2]
        d = _norm(nrm + T * rng.uniform(0.2, 0.9)); rb = np.interp(u, t, rr) * rng.uniform(0.15, 0.38)
        lb = rng.choice([rng.uniform(0.02, 0.05), rng.uniform(0.08, 0.3)]) * (0.5 if marcio else 1)
        p0 = c + nrm * np.interp(u, t, rr) * 0.8
        Vb, Mb, Lb, tbb = LG.tubo(np.array([p0, p0 + d * lb * 0.5, p0 + d * lb]), np.array([rb * 1.3, rb, rb * 0.92]), rng, lati=10,
                                 muschio=0.5 if "muschio" in s["segni"] else 0.0)
        LG.bocca(Vb[(Mb - 1) * Lb:], tbb["C"][-1], tbb["T"][-1], "marcio" if marcio else ("sega" if lb < 0.06 else rng.choice(["schegge", "cuneo"])), rng, rb, crepe=False)
    if zeppe:                                                       # due traversi sotto, per tenerlo staccato dal suolo
        for u in (0.2, 0.8):
            c = (np.array([(u - 0.5) * Lt, 0, 0.05]) @ Mr.T) + centro; d = np.array([0, 1.0, 0]) @ Mr.T
            Vz, Mz, Lz, tbz = LG.tubo(np.array([c - d * r0 * 1.4, c + d * r0 * 1.4]), np.full(2, 0.055), rng, lati=10)
            LG.bocca(Vz[:Lz], tbz["C"][0], -tbz["T"][0], "sega", rng, 0.055, crepe=False); LG.bocca(Vz[(Mz - 1) * Lz:], tbz["C"][-1], tbz["T"][-1], "sega", rng, 0.055, crepe=False)
    mis.update({"diametro_m": round(Dm, 2), "lungo_m": round(Lt, 2), "monconi": nm, "affondato_m": round(aff, 3), "zeppe": bool(zeppe)})
    return P, rr, tb

def _spaccati(LG, R, rng, n, centro, raggio_giro, mis):
    """Spaccati di legna: settori di tondo con la corteccia sull'arco, coricati o ritti attorno al ceppo."""
    SP_ = R.dati["spacco"]; pz = []
    for k in range(n):
        Rr = rng.uniform(*SP_["raggio_pezzi_m"]); a0 = 0; a1 = rng.uniform(0.7, 1.6); Lp = rng.uniform(*SP_["lungo_pezzi_m"]); na = 8
        ang = np.linspace(a0, a1, na); arc = np.c_[np.cos(ang) * Rr, np.sin(ang) * Rr]
        sez = np.vstack([[0, 0], arc])                                  # sezione: midollo + arco
        ritto = rng.random() < 0.3
        if ritto: Mx = _rz(rng.uniform(0, 6.28))
        else:
            ca, sa = np.cos(np.pi / 2), np.sin(np.pi / 2); Mx = _rz(rng.uniform(0, 6.28)) @ np.array([[1, 0, 0], [0, ca, -sa], [0, sa, ca]])
        a = rng.uniform(0, 2 * np.pi); pos = centro + np.array([np.cos(a), np.sin(a), 0]) * raggio_giro * rng.uniform(0.9, 1.8)
        def tr(Q):
            W = Q @ Mx.T; return W - [0, 0, W[:, 2].min()] + pos
        Q0 = np.c_[sez, np.zeros(len(sez))]; Q1 = np.c_[sez, np.full(len(sez), Lp)]; allQ = tr(np.vstack([Q0, Q1])); Q0, Q1 = allQ[:len(sez)], allQ[len(sez):]
        # facce di spacco (legno) e testate
        legno = LG.legno * rng.uniform(0.9, 1.15)
        for Qe in (Q0, Q1):
            F = [(0, i, i + 1) for i in range(1, na)]
            rad = np.r_[0, np.ones(na)]; C = legno * (0.85 + 0.15 * np.cos(rad * 20))[None, :].T
            LG.racc.aggiungi("legno_vivo", Qe, np.array(F), np.clip(np.tile(legno, (len(Qe), 1)) * np.r_[0.8, np.full(na, 0.95)][:, None], 0, 1))
        for (i0, i1) in ((0, 1), (na, 0)):                          # faccia di spacco: griglia con solchi lungo la fibra e scheggiature
            nu, nv = 7, 9; uu, vv = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv), indexing="ij")
            A0, A1, B0, B1 = Q0[i0], Q0[i1], Q1[i0], Q1[i1]
            G = (A0 * (1 - uu)[..., None] + A1 * uu[..., None]) * (1 - vv)[..., None] + (B0 * (1 - uu)[..., None] + B1 * uu[..., None]) * vv[..., None]
            nn = _norm(np.cross(A1 - A0, B0 - A0)) * (1 if i0 == 0 else -1)
            solco = 0.006 * np.sin(uu * rng.uniform(14, 24) + rng.uniform(0, 6)) + rng.normal(0, 0.003, uu.shape) * (vv * (1 - vv) * 4) + 0.012 * (rng.random(uu.shape) < 0.04)
            G = G + nn * solco[..., None]; idx = np.arange(nu * nv).reshape(nu, nv)
            q = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
            Cg = legno * (0.82 + 0.2 * np.sin(uu * 30 + rng.uniform(0, 6)) ** 2 + rng.normal(0, 0.04, uu.shape))[..., None]
            LG.racc.aggiungi("legno_vivo", G.reshape(-1, 3), np.r_[q[:, [0, 1, 2]], q[:, [0, 2, 3]]], np.clip(Cg.reshape(-1, 3), 0, 1))
        Va = np.vstack([Q0[1:], Q1[1:]]); F = []
        for i in range(na - 1): F += [(i, i + 1, na + i + 1), (i, na + i + 1, na + i)]
        # arco con la corteccia della specie (stessa tela), spessa 8-15 mm e un po' più larga del legno
        cen = np.r_[Q0[:1], Q1[:1]].repeat([na, na], 0); Va = Va + _norm(Va - cen) * rng.uniform(0.008, 0.015)
        Ua = np.r_[np.linspace(0, Rr * (a1 - a0) / 0.5, na), np.linspace(0, Rr * (a1 - a0) / 0.5, na)]; Vb = np.r_[np.zeros(na), np.full(na, Lp / 0.5)]
        LG.racc.aggiungi(LG.mat, Va, np.array(F), np.ones((len(Va), 3)) * rng.uniform(0.8, 1.05), np.c_[Ua, Vb])
    mis["spaccati"] = n

def _trucioli(LG, R, rng, centro, raggio, n):
    """Trucioli e schegge d'ascia sparsi: lamine sottili chiare, più fitte vicino al ceppo."""
    V, F, C = [], [], []; col = np.array(R.dati["colori"]["trucioli"])
    for k in range(n):
        a = rng.uniform(0, 2 * np.pi); d = raggio * rng.uniform(0.3, 1.0) ** 0.6 * rng.uniform(0.5, 1.6)
        c = centro + [np.cos(a) * d, np.sin(a) * d, 0.006 + rng.uniform(0, 0.004)]; l = rng.uniform(0.02, 0.09); w = l * rng.uniform(0.2, 0.5)
        b = rng.uniform(0, np.pi); u = np.array([np.cos(b), np.sin(b), rng.normal(0, 0.15)]) * l / 2; v_ = np.array([-np.sin(b), np.cos(b), rng.normal(0, 0.2)]) * w / 2
        q = [c - u - v_, c + u - v_ + [0, 0, rng.uniform(0, 0.01)], c + u + v_, c - u + v_]; j = len(V) * 1
        V += q; F += [(j, j + 1, j + 2), (j, j + 2, j + 3)]; C += [col * rng.uniform(0.75, 1.1)] * 4
    LG.racc.aggiungi("legno_vivo", np.array(V), np.array(F), np.clip(np.array(C), 0, 1))

def _ascia(racc, R, rng, punto, mis):
    """Ascia piantata nel ceppo: lama a cuneo col tagliente un po' a ventaglio, occhio, manico di frassino lungo e curvo."""
    c = R.dati["colori"]; L = rng.uniform(*R.dati["spacco"]["manico_m"]); tilt = np.radians(rng.uniform(25, 45)); yaw = rng.uniform(0, 6.28)
    dirm = np.array([np.cos(yaw) * np.cos(tilt), np.sin(yaw) * np.cos(tilt), np.sin(tilt)])       # dal ferro verso l'impugnatura
    giu = _norm(np.cross(np.cross(dirm, [0, 0, 1.0]), dirm)) * -1                                  # verso il tagliente (nel legno)
    lat = np.cross(dirm, giu)
    occhio = punto + giu * -0.035
    # ferro: dall'occhio (spesso 32 mm) al tagliente (largo 11-14 cm, sottile) che sta 3-5 cm dentro il legno
    lun = rng.uniform(0.15, 0.19); fan = rng.uniform(0.11, 0.15); V = []; F = []
    for t, (w, sp) in enumerate([(0.055, 0.032), (0.05, 0.024), (0.06, 0.012), (fan, 0.002)]):
        p = occhio + giu * lun * [0, 0.25, 0.6, 1.0][t]
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)): V.append(p + dirm * sx * w / 2 + lat * sy * sp / 2)
    for t in range(3):
        for j in range(4):
            a, b = t * 4 + j, t * 4 + (j + 1) % 4; F += [(a, b, b + 4), (a, b + 4, a + 4)]
    F += [(0, 2, 1), (0, 3, 2), (12, 13, 14), (12, 14, 15)]
    racc.aggiungi("legno_lavorato", np.array(V), np.array(F), np.tile(np.array(c["ferro"]) * rng.uniform(0.85, 1.1), (len(V), 1)) * (0.8 + 0.4 * np.r_[np.zeros(12), np.ones(4)][:, None]))
    # manico: tubo ovale che si allarga al pomo, leggermente curvo
    t = np.linspace(0, 1, 10); P = occhio[None] + dirm[None] * (L * t[:, None]) + giu[None] * (0.03 * np.sin(np.pi * t))[:, None]
    tb = vg.tubo(P, 0.016 * (1 - 0.15 * np.sin(np.pi * t)) + 0.006 * (t > 0.92), 8, 0.03, chiudi=True); Vm, Fm = vg.tubo_maglia(tb)
    racc.aggiungi("legno_lavorato", Vm, Fm, np.tile(np.array(c["manico"]) * rng.uniform(0.85, 1.1), (len(Vm), 1)) * (0.85 + 0.25 * rng.random((len(Vm), 1))))
    mis["ascia"] = f"manico {L:.2f} m, inclinato {np.degrees(tilt):.0f}°"

def _ceppaia(LG, R, s, rng, rg, mis):
    """Ceppaia di ceduo: ceppaia larga e bassa a lobi, monconi grigi dei tagli vecchi, polloni dritti con le foglie della stagione."""
    CP = R.dati["ceppaia"]; Dm = rg.uniform(*CP["diam_m"]); h = rg.uniform(*CP["alto_m"])
    pts = np.array([[0, 0, -0.15], [0, 0, 0], [0, 0, h]]); th = np.linspace(0, 2 * np.pi, 9)
    V, M, L, tb = LG.tubo(pts, np.full(3, Dm / 2), rng, piede=0.35, muschio=0.6 if "muschio" in s["segni"] else 0.25)
    LG.bocca(V[(M - 1) * L:], tb["C"][-1], tb["T"][-1], "marcio", rng, Dm / 2, crepe=False)
    nm = int(rg.integers(*CP["monconi"])); s2 = dict(s); s2["stato"] = "stagionato"
    for k in range(nm):                                             # monconi dei turni di taglio passati, grigi
        a = rng.uniform(0, 2 * np.pi); rr = Dm / 2 * rng.uniform(0.3, 0.8); c = np.array([np.cos(a) * rr, np.sin(a) * rr, h - 0.02])
        rb = rng.uniform(0.04, 0.11); hb = rng.uniform(0.04, 0.2); d = _norm(np.array([np.cos(a) * 0.3, np.sin(a) * 0.3, 1.0]))
        Vb, Mb, Lb, tbb = LG.tubo(np.array([c, c + d * hb]), np.array([rb * 1.15, rb]), rng, lati=12, sbuccia=0.3)
        old = LG.legno; LG.legno = np.array(LG.D["colori"]["legno_grigio"]) * 0.9
        LG.bocca(Vb[(Mb - 1) * Lb:], tbb["C"][-1], tbb["T"][-1], rng.choice(["cuneo", "sega", "marcio"]), rng, rb); LG.legno = old
    npol = int(rg.integers(*CP["polloni"])); Hp = rg.uniform(*CP["alto_polloni_m"]); stg = s["stagione"]
    SP = LG.SP; Da = LG.Da; sag = Da["sagome_foglie"][SP["foglia"]]; fl = SP["foglia_l_m"]
    colpal = SP["colori"].get(stg); spoglio = stg == "inverno"
    cbase = _colore_rametti(LG) * 1.05
    TV, TF, TC, n_ = [], [], [], 0; P0s, dirs, lun = [], [], []
    for k in range(npol):
        a = rng.uniform(0, 2 * np.pi); rr = Dm / 2 * rng.uniform(0.45, 0.95); base = np.array([np.cos(a) * rr, np.sin(a) * rr, h * 0.8])
        inc = np.radians(rng.uniform(3, 22)); d = np.array([np.cos(a) * np.sin(inc), np.sin(a) * np.sin(inc), np.cos(inc)])
        H = Hp * rng.uniform(0.55, 1.1); t = np.linspace(0, 1, 7)
        P = base + d[None] * H * t[:, None]; P[:, :2] += (np.array([np.cos(a), np.sin(a)]) * 0.08 * H * t ** 2)[:, :] if False else (np.outer(t ** 2, [np.cos(a), np.sin(a)]) * 0.08 * H)
        rb = rng.uniform(0.012, 0.035) * (H / Hp)
        tbp = vg.tubo(P, rb * (1 - 0.85 * t), 6, 0.08, chiudi=True); Vp, Fp = vg.tubo_maglia(tbp)
        TV.append(Vp); TF.append(Fp + n_); TC.append(np.tile(cbase * rng.uniform(0.8, 1.15), (len(Vp), 1))); n_ += len(Vp)
        for u in np.arange(rng.uniform(0.2, 0.35), 0.99, rng.uniform(0.035, 0.06)):          # rametti laterali dalla parte alta
            q = base + d * H * u + np.r_[np.cos(a), np.sin(a), 0] * 0.08 * H * u * u
            b = rng.uniform(0, 2 * np.pi); P0s.append(q); dirs.append(_norm(np.array([np.cos(b), np.sin(b), rng.uniform(0.2, 0.9)])))
            lun.append(rng.uniform(0.15, 0.45) * (1.1 - u * 0.5))
    racc = LG.racc; racc.aggiungi("rametti", np.vstack(TV), np.vstack(TF), np.vstack(TC))
    P0s = np.array(P0s); dirs = np.array(dirs); lun = np.array(lun)
    if spoglio: nf = np.zeros(len(P0s), int); cols = np.tile([0.4, 0.3, 0.2], (len(P0s), 1))
    else:
        nf = rng.integers(6, 12, len(P0s))
        if isinstance(colpal[0], list): cols = np.array(colpal)[rng.integers(len(colpal), size=len(P0s))]
        else: cols = np.tile(colpal, (len(P0s), 1))
    (V, F, C), (Vt, Ft), _ = vg.rametti(P0s, dirs, lun, nf, rng, sag, fl, 0.12, cols, raggio_r=0.003, pendulo=0.15)
    if len(V): racc.aggiungi("foglie", V, F, C)
    racc.aggiungi("rametti", Vt, Ft, np.tile(cbase * 0.9, (len(Vt), 1)))
    mis.update({"diametro_m": round(Dm, 2), "monconi": nm, "polloni": npol, "alti_m": round(Hp, 1)})
    return Dm

def _colore_rametti(LG):
    """I rametti hanno la corteccia giovane, più scura e rossastra di quella del fusto (la betulla è bianca solo sul fusto)."""
    c = np.array(LG.SP["corteccia_colore"]) * 1.2
    if c.mean() > 0.55: c = np.array([0.36, 0.24, 0.19])
    return c

def _ramaglie(racc, R, s, rng, rg, mis, LG):
    """Mucchio di ramaglie: rami tagliati con i loro rametti, accatastati a cupola; foglie secche attaccate se il taglio è recente."""
    RM = R.dati["ramaglie"]; W = rg.uniform(*RM["largo_m"]); H = rg.uniform(*RM["alto_m"]); n = int(rg.integers(*RM["rami"]))
    cb = _colore_rametti(LG); TV, TF, TC, k_ = [], [], [], 0; att = []
    for i in range(n):
        while True:
            p = rng.uniform(-1, 1, 3) * [W / 2, W / 2 * 0.75, H]; p[2] = abs(p[2])
            if (p[0] / (W / 2)) ** 2 + (p[1] / (W * 0.375)) ** 2 + (p[2] / H) ** 2 < 1: break
        d = _norm(np.r_[rng.normal(0, 1, 2), rng.normal(0, 0.35)]); L = rng.uniform(0.8, 2.4); r = rng.uniform(0.008, 0.035)
        t = np.linspace(-0.5, 0.5, 6); P = p + np.outer(t, d) * L; P[:, 2] = np.maximum(P[:, 2] - 0.15 * np.abs(t) * L, 0.02)
        P += np.cumsum(rng.normal(0, 0.02, (6, 3)), 0)
        tb = vg.tubo(P, r * (1.2 - 0.8 * (t + 0.5)), 5, 0.1, chiudi=True); V, F = vg.tubo_maglia(tb)
        TV.append(V); TF.append(F + k_); TC.append(np.tile(cb * rng.uniform(0.7, 1.2), (len(V), 1))); k_ += len(V)
        for j in range(int(rng.integers(2, 6))):                     # rametti a forcella
            u = rng.uniform(0.2, 0.9); q = P[0] + (P[-1] - P[0]) * u; dd = _norm(d + rng.normal(0, 0.8, 3)); l2 = L * rng.uniform(0.15, 0.4)
            Q = np.array([q, q + dd * l2 * 0.5 + rng.normal(0, 0.02, 3), q + dd * l2]); Q[:, 2] = np.maximum(Q[:, 2], 0.01)
            tb2 = vg.tubo(Q, np.array([r * 0.5, r * 0.35, r * 0.15]), 4, 0.1, chiudi=False); V2, F2 = vg.tubo_maglia(tb2)
            TV.append(V2); TF.append(F2 + k_); TC.append(np.tile(cb * rng.uniform(0.7, 1.15), (len(V2), 1))); k_ += len(V2); att.append(Q[-1])
    racc.aggiungi("rametti", np.vstack(TV), np.vstack(TF), np.vstack(TC))
    if s["stato"] != "marcio" and att:                              # foglie appassite ancora attaccate
        att = np.array(att); k = min(len(att), 900); idx = rng.choice(len(att), k, replace=False)
        pal = np.array(R.dati["colori"]["foglie_secche"]) * (1.0 if s["stato"] == "stagionato" else 1.0)
        if s["stato"] == "fresco": pal = pal * 0.5 + np.array(LG.SP["colori"]["estate"] if not isinstance(LG.SP["colori"]["estate"][0], list) else LG.SP["colori"]["estate"][0]) * 0.6
        cc = pal[rng.integers(len(pal), size=k)]
        cen = att[idx] + rng.normal(0, 0.05, (k, 3)); V, F, C = vg.foglie(cen, rng.normal(0, 1, (k, 3)), rng.normal(0, 1, (k, 3)), np.full(k, LG.SP["foglia_l_m"]) * rng.uniform(0.7, 1.0, k),
                                                                     LG.Da["sagome_foglie"][LG.SP["foglia"]], 0.35, cc, rng)
        racc.aggiungi("foglie_secche", V, F, C)
    mis.update({"largo_m": round(W, 1), "alto_m": round(H, 2), "rami": n})

def _mucchio_foglie(racc, R, s, rng, rg, mis, LG):
    """Mucchio di foglie rastrellate: guscio di foglie secche di più specie su una cupola schiacciata, sparse al bordo; rastrello."""
    FG = R.dati["foglie"]; W = rg.uniform(*FG["largo_m"]); H = rg.uniform(*FG["alto_m"]); Da = LG.Da
    area = np.pi * (W / 2) ** 2 * 1.4; k = int(area * FG["foglie_per_m3"] * 0.9)
    a = rng.uniform(0, 2 * np.pi, k); rr = np.sqrt(rng.random(k)) * (W / 2) * (1 + 0.12 * np.sin(3 * a + 1))
    z = H * np.clip(1 - (rr / (W / 2)) ** 2, 0, 1) ** 0.8 * (0.92 + 0.08 * rng.random(k)) + 0.01
    cen = np.c_[rr * np.cos(a) * 1.15, rr * np.sin(a), z]
    nrm = _norm(np.c_[cen[:, 0] / (W / 2) ** 2 * H * 1.2, cen[:, 1] / (W / 2) ** 2 * H * 1.2, np.ones(k)] + rng.normal(0, 0.6, (k, 3)))
    pal = np.array(R.dati["colori"]["foglie_secche"]); cc = pal[rng.integers(len(pal), size=k)]
    sag_n = ["lobata", "ovale", "seghettata", "cuore", "lanceolata"]; V_, F_, C_ = [], [], []; off = 0
    for j, sn in enumerate(sag_n):                                  # foglie di più alberi: quercia, faggio, carpino, tiglio, castagno
        m = rng.random(k) < 1 / len(sag_n) if j < len(sag_n) - 1 else np.ones(k, bool)
        m &= ~np.isin(np.arange(k), np.concatenate([[]] + [np.array([], int)]).astype(int)) if False else m
        idx = np.where(m)[0]
        if len(idx) == 0: continue
        V, F, C = vg.foglie(cen[idx], nrm[idx], rng.normal(0, 1, (len(idx), 3)), rng.uniform(0.06, 0.13, len(idx)), Da["sagome_foglie"][sn], 0.4, cc[idx], rng)
        racc.aggiungi("foglie_secche", V, F, C)
    # foglie sparse attorno, posate a terra
    k2 = int(k * 0.35); a = rng.uniform(0, 2 * np.pi, k2); rr = W / 2 * (1 + rng.exponential(0.5, k2))
    cen2 = np.c_[rr * np.cos(a) * 1.15, rr * np.sin(a), np.full(k2, 0.012)]
    V, F, C = vg.foglie(cen2, np.c_[rng.normal(0, 0.2, (k2, 2)), np.ones(k2)], np.c_[rng.normal(0, 1, (k2, 2)), np.zeros(k2)], rng.uniform(0.06, 0.12, k2),
                        Da["sagome_foglie"]["lobata"], 0.15, pal[rng.integers(len(pal), size=k2)] * 0.85, rng)
    racc.aggiungi("foglie_secche", V, F, C)
    _rastrello(racc, R, rng, np.array([W * 0.7, -W * 0.35, 0]), mis)
    mis.update({"largo_m": round(W * 1.15, 1), "alto_m": round(H, 2), "foglie": int(k + k2)})

def _rastrello(racc, R, rng, piede, mis):
    """Rastrello di legno posato a terra: manico 1,5-1,8 m, testa di 40-50 cm con 10-14 denti di legno."""
    c = np.array(R.dati["colori"]["manico"]); L = rng.uniform(1.5, 1.8); a = rng.uniform(0, 6.28); d = np.array([np.cos(a), np.sin(a), 0]); lat = np.array([-d[1], d[0], 0])
    P = np.array([piede + [0, 0, 0.025], piede + d * L + [0, 0, 0.03]]); tb = vg.tubo(P, [0.016, 0.014], 7, 0.2); V, F = vg.tubo_maglia(tb)
    racc.aggiungi("legno_lavorato", V, F, np.tile(c, (len(V), 1)))
    w = rng.uniform(0.4, 0.5); testa = piede + d * L
    tb = vg.tubo(np.array([testa - lat * w / 2, testa + lat * w / 2]) + [0, 0, 0.03], [0.02, 0.02], 6, 0.1); V, F = vg.tubo_maglia(tb)
    racc.aggiungi("legno_lavorato", V, F, np.tile(c * 0.9, (len(V), 1)))
    nd = int(rng.integers(10, 15))
    for j in range(nd):
        q = testa - lat * w / 2 + lat * w * (j + 0.5) / nd + [0, 0, 0.03]
        tb = vg.tubo(np.array([q, q + d * 0.09 + [0, 0, -0.02]]), [0.006, 0.004], 4, 0.1); V, F = vg.tubo_maglia(tb)
        racc.aggiungi("legno_lavorato", V, F, np.tile(c * 1.05, (len(V), 1)))
    mis["rastrello"] = True

def _funghi_sul(LG, rng, rg, sul, n_gruppi, Dm):
    import albero as al
    for g in range(n_gruppi):
        al._funghi(sul, rg, rng, LG.Da, LG.racc, 0, 0, 0, Dm)

def _edera(racc, LG, rng, punti, normali, n):
    """Edera che avvolge: foglie a cuore-lobate scure posate sulla superficie, con i fusticini."""
    if len(punti) == 0: return
    idx = rng.choice(len(punti), min(n, len(punti)), replace=True); P = punti[idx] + normali[idx] * 0.01; N = _norm(normali[idx] + rng.normal(0, 0.3, (len(idx), 3)))
    ax = _norm(np.cross(N, rng.normal(0, 1, (len(idx), 3))))
    c = np.array(LG.Da["colori"]["edera"]) * rng.uniform(0.8, 1.3, (len(idx), 1))
    V, F, C = vg.foglie(P, N, ax, rng.uniform(0.04, 0.07, len(idx)), LG.Da["sagome_foglie"]["edera"], 0.12, c, rng)
    racc.aggiungi("edera", V, F, C)

# ------------------------------------------------------------------------------------------------ pezzo
def crea(R, s, racc, ox=0.0, oy=0.0, ground=True, rot_z=0.0):
    import prato
    rg = R.caso("misure"); rng = R.caso("forma"); mis = {}
    lato = rg.uniform(*R.dati["lato_m"]) if os.environ.get("CEPPI_PRATO", "1") != "0" else 0; mis["lato_m"] = round(lato, 1)
    sotto = vg.Raccolta()                                           # il pezzo si costruisce all'origine, poi si gira e si sposta
    LG = Legno(R, s, sotto); t = s["tipo"]; foc = np.zeros(3); raggio = 0.6
    if t == "ceppo_di_taglio":
        Dm, h, amp = _ceppo(LG, R, s, rng, rg, mis); raggio = Dm
        if "funghi_a_mensola" in s["segni"]:
            _funghi_sul(LG, rng, rg, lambda z, a, f=0: (np.array([np.cos(a), np.sin(a), 0]) * (Dm / 2 * float(vg.piede(np.array([min(z, h) * 0.3]), Dm, amp)[0]) + f) + [0, 0, min(z * 0.15, h * 0.8)], np.array([np.cos(a), np.sin(a), 0])), 1, Dm)
        if "edera" in s["segni"]:
            a = rng.uniform(0, 2 * np.pi, 600); z = rng.uniform(0, h, 600) ** 1.0
            P = np.c_[np.cos(a) * Dm / 2 * 1.05, np.sin(a) * Dm / 2 * 1.05, z]; _edera(sotto, LG, rng, P, np.c_[np.cos(a), np.sin(a), np.zeros(600)], 380)
    elif t == "tronco_abbattuto" or t == "tronco_marcio":
        P, rr, tb = _tronco(LG, R, s, rng, rg, mis); raggio = rr[0] * 2
        if "funghi_a_mensola" in s["segni"] or t == "tronco_marcio":
            Lt = mis["lungo_m"]
            def sul(z, a, f=0):
                u = np.clip(z / 2.5, 0.05, 0.95); i = int(u * (len(tb["C"]) - 1)); sg = 1 if np.cos(a) > 0 else -1
                nn = _norm(tb["N"][i] * 0 + np.array([0, sg, 0.15])); return tb["C"][i] + nn * (np.interp(u, np.linspace(0, 1, len(rr)), rr) + f) - [0, 0, 0.02], nn
            _funghi_sul(LG, rng, rg, sul, int(rg.integers(1, 4)), rr.mean() * 2)
        if "edera" in s["segni"]:
            C = tb["C"]; i = rng.integers(len(C), size=700); a = rng.uniform(0.2, np.pi - 0.2, 700)
            nrm = _norm(np.cos(a)[:, None] * tb["N"][i] + np.sin(a)[:, None] * tb["B"][i]); nrm[nrm[:, 2] < 0, 2] *= -1
            _edera(sotto, LG, rng, C[i] + nrm * np.interp(i / len(C), np.linspace(0, 1, len(rr)), rr)[:, None], nrm, 450)
    elif t == "ceppo_da_spacco":
        SPc = R.dati["spacco"]; Dm = rg.uniform(*SPc["diam_m"]); h = rg.uniform(*SPc["alto_m"])
        s2 = dict(s)
        V, M, L, tb = LG.tubo(np.array([[0, 0, -0.03], [0, 0, h * 0.5], [0, 0, h]]), np.full(3, Dm / 2) * [1.02, 1.0, 0.99], rng, sbuccia=0.18 if s["stato"] == "stagionato" else 0.05)
        LG.bocca(V[(M - 1) * L:], tb["C"][-1], tb["T"][-1], "tacche", rng, Dm / 2)
        _ascia(sotto, R, rng, np.array([rng.normal(0, Dm * 0.12), rng.normal(0, Dm * 0.12), h]), mis)
        _spaccati(LG, R, rng, int(rg.integers(*SPc["pezzi"])), np.zeros(3), Dm, mis)
        if "trucioli_e_schegge" not in s["segni"]: s["segni"] = s["segni"] + ["trucioli_e_schegge"]          # attorno al ceppo da spacco ci sono sempre
        mis.update({"diametro_m": round(Dm, 2), "alto_m": round(h, 2)}); raggio = Dm
    elif t == "ceppaia_con_polloni":
        raggio = _ceppaia(LG, R, s, rng, rg, mis)
    elif t == "mucchio_di_ramaglie":
        _ramaglie(sotto, R, s, rng, rg, mis, LG); raggio = 1.5
    elif t == "mucchio_di_foglie":
        _mucchio_foglie(sotto, R, s, rng, rg, mis, LG); raggio = 1.2
    elif t == "albero_sradicato":
        import albero
        for k in range(6):                                          # albero_a_terra sceglie fra ceppo e sradicato: si cerca un seme che sradica
            tmp = vg.Raccolta()
            _, sa, ma = albero.costruisci(s["legno"], (0, 0), R.seme * 7 + k, {"portamento": "caduto_o_ceppo", "età": "adulto", "dettagli": [], "addosso": ["muschio_al_piede"] if "muschio" in s["segni"] else []},
                                          {"inverno": "inverno"}.get(s["stagione"], s["stagione"]), tmp, terreno=False)
            if ma.get("tipo") == "sradicato" or k == 5: break
        for m, v in tmp.g.items(): sotto.g.setdefault(m, []).extend(v)
        for m, v in tmp.uv.items(): sotto.uv.setdefault(m, []).extend(v)
        sotto.tele.update(tmp.tele); mis.update({"albero": ma.get("tipo"), "seme_albero": R.seme * 7 + k}); raggio = 2.0
    if "trucioli_e_schegge" in s["segni"]:
        _trucioli(LG, R, rng, foc, max(0.5, raggio), int(rg.integers(120, 320))); mis["trucioli"] = True
    if "foglie_cadute" in s["segni"] and t != "mucchio_di_foglie":
        k = int(rg.integers(250, 600)); a = rng.uniform(0, 2 * np.pi, k); rr = rng.uniform(0.2, lato / 2 * 0.9, k)
        pal = np.array(R.dati["colori"]["foglie_secche"])
        V, F, C = vg.foglie(np.c_[rr * np.cos(a), rr * np.sin(a), np.full(k, 0.012)], np.c_[rng.normal(0, 0.25, (k, 2)), np.ones(k)], np.c_[rng.normal(0, 1, (k, 2)), np.zeros(k)],
                            rng.uniform(0.05, 0.11, k), LG.Da["sagome_foglie"][LG.SP["foglia"]], 0.2, pal[rng.integers(len(pal), size=k)], rng)
        sotto.aggiungi("foglie_secche", V, F, C)
    if "neve" in s["segni"]:
        vg.neve_sopra(sotto, prefissi=("corteccia", "legno_vivo", "rametti"), rng=rng, soglia=0.6); mis["neve"] = "sopra il legno"
    # gira e sposta, poi versa nella raccolta della scena
    Mz = _rz(rot_z)
    for m, pezzi in sotto.g.items():
        for (V, F, C) in pezzi: racc.aggiungi(m, V @ Mz.T + [ox, oy, 0], F, C)
    for m, v in sotto.uv.items():                                   # le UV seguono i pezzi della corteccia nello stesso ordine
        racc.uv.setdefault(m, []).extend(v)
    racc.tele.update(sotto.tele)
    # prato sotto (prato.py)
    sc_prato = {"tipo": R.dati["prato"][s["posto"]], "posto": "prato_aperto", "segni": ["foglie_cadute"] if s["stagione"] == "autunno" else [],
                "fiori": "nessuno" if s["stagione"] in ("autunno", "inverno") else ("margherite_e_trifoglio" if s["posto"] != "cortile" else "nessuno")}
    if s["tipo"] == "ceppo_da_spacco": sc_prato["tipo"] = "erba_calpestata_a_chiazze"
    if lato: prato.costruisci((ox, oy), (lato, lato), int(rg.integers(1e6)), sc_prato, R.dati["stagione_prato"][s["stagione"]], racc, terreno=ground, rot_z=rot_z)
    return mis

def registro_variabili(s, D):
    G = D["variabili"]["gruppi"]; NC = D["variabili"]["non_costruibili"]
    return {k: {"variabile": G[k], "valore": s[k] if s[k] != [] else "niente", "stato": "costruito", "valori_non_costruibili": NC.get(k, [])} for k in G}

def costruisci(posizione=(0.0, 0.0), seme=1, scelte=None, racc=None, terreno=True, rot_z=0.0, contesto=None):
    """Per le scene: un ceppo, un tronco o un mucchio nella raccolta racc (scelte = valori della scheda). Ritorna (racc, scelte, misure)."""
    R = Regole(PEZZO, seme); sv = json.load(open(os.path.join(RICERCA, "schede-variabili", "ceppi_e_tronchi.json"), encoding="utf-8"))
    s = scegli(R, sv, {k: v for k, v in (scelte or {}).items() if k in R.dati["variabili"]["gruppi"]}, contesto or {})
    racc = racc if racc is not None else vg.Raccolta()
    mis = crea(R, s, racc, float(posizione[0]), float(posizione[1]), ground=terreno, rot_z=rot_z)
    return racc, s, mis

if __name__ == "__main__":
    SEME, OUT = int(sys.argv[-2]), sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
    R = Regole(PEZZO, SEME)
    sv = json.load(open(os.path.join(RICERCA, "schede-variabili", "ceppi_e_tronchi.json"), encoding="utf-8"))
    forzate = json.loads(os.environ.get("SCHEDE", "{}") or "{}"); scale = json.loads(os.environ.get("CONTESTO", "{}") or "{}")
    forzate = {k: v for k, v in forzate.items() if k in R.dati["variabili"]["gruppi"]}
    s = scegli(R, sv, forzate, scale)
    racc = vg.Raccolta()
    mis = crea(R, s, racc)
    vg.esporta(racc, os.path.join(OUT, "ceppi.blend"))
    tutto = racc.vertici(); lo = tutto.min(0); ing = tutto.max(0) - lo
    R.registro["scelte"].update({k: v for k, v in s.items() if not k.startswith("_")})
    R.registro["variabili"] = registro_variabili(s, R.dati); R.registro["misure"].update(mis)
    q = lambda v: (", ".join(v) if v else "niente").replace("_", " ") if isinstance(v, list) else str(v).replace("_", " ")
    righe = [f"{q(s['tipo'])} · {q(s['legno'])}", f"{q(s['stato'])} · {q(s['stagione'])} · {q(s['posto'])}", f"segni: {q(s['segni'])}"]
    json.dump({"seme": SEME, "regole": R.registro, "righe_pezzo": righe, "ingombro_m": [round(float(x), 3) for x in ing],
               "triangoli": racc.triangoli(), "triangoli_per": racc.triangoli_per()}, open(os.path.join(OUT, "ceppi.json"), "w"), indent=1, ensure_ascii=False)
    print("CEPPI OK", [round(float(x), 2) for x in ing], s["tipo"], s["legno"], s["stato"], s["stagione"], s["segni"], s["posto"], racc.triangoli(), "triangoli")
