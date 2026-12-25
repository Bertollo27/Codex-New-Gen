# Manto di stagione: neve, brina, ghiaccio e disgelo al suolo (25/12), pezzo della libreria di regole.
# Thread «Creare alberi e cespugli del villaggio» (gruppo G6, variazioni di stagione). Variabili dalla scheda
# ricerca-reale/schede-variabili/manto_stagionale.json (tipo, spessore, segni, posto); numeri in regole/stagioni.json.
# Casi reali da cui si parte: la neve si ammucchia sottovento contro i muri, si scioglie prima al sole lasciando chiazze d'erba,
# i passaggi la battono e la sporcano di terra (sentiero e solchi dei carri), le impronte sono conche coi bordi rialzati;
# le pozzanghere gelano con l'orlo bianco, le bolle e le crepe; la brina imbianca erba e terra a macchie, più fitta all'ombra.
# L'erba sotto è di prato.py (d'inverno, secca): dove la neve è sottile o sciolta i fili bucano il manto come nel vero.
# Uso: python3 stagioni.py SEME CARTELLA   (SCHEDE='{"tipo":"neve_fresca"}')   ·   per le scene: costruisci(posizione, seme, scelte, racc)
import os, sys, json
import numpy as np
QUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, QUI)
from regole import Regole, RICERCA
import vegetali as vg

PEZZO = "stagioni"

def _rz(a): c, s = np.cos(a), np.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])

def scegli(R, sv, forzate, scale):
    s = {}
    def una(nome, sez, vid, escludi=(), ammessi=None):
        if nome in forzate: return forzate[nome]
        return vg.estrai(R.caso("var:" + nome), vg.pesi_variabile(vg.variabile(sv, sez, vid), scale), ammessi=ammessi, escludi=tuple(escludi))
    s["tipo"] = una("tipo", "forma_base", "tipo")
    s["spessore"] = "velo" if s["tipo"] == "brina" else una("spessore", "struttura", "spessore")
    s["posto"] = una("posto", "attorno", "posto")
    if "segni" in forzate:
        v = forzate["segni"]; s["segni"] = [x for x in (v if isinstance(v, list) else [v]) if x != "niente"]
    else:
        r = R.caso("var:segni"); s["segni"] = []
        for x in vg.variabile(sv, "sopra_addosso", "segni")["valori"]:
            if x["id"] == "niente": continue
            if x["id"] == "cumulo_spalato" and s["posto"] == "prato_aperto": continue
            if r.random() < x["frequenza"] * 1.6: s["segni"].append(x["id"])
    if s["tipo"] == "neve_battuta_con_tracce" and not ({"impronte", "solchi_di_ruote"} & set(s["segni"])): s["segni"].append("impronte")
    if s["tipo"] == "ghiaccio_e_pozzanghere_gelate" and "pozzanghera_gelata" not in s["segni"]: s["segni"].append("pozzanghera_gelata")
    return s

def _n01(rng, P, f):
    return np.clip(0.5 + 0.18 * vg.rumore_punti(rng, P * f, 1.0), 0, 1)

def crea(R, s, racc, ox=0.0, oy=0.0, ground=True, rot_z=0.0):
    import prato
    D = R.dati; rg = R.caso("misure"); rng = R.caso("forma"); mis = {}; col = {k: np.array(v) for k, v in D["colori"].items() if not k.startswith("_")}
    L = rg.uniform(*D["lato_m"]); mis["lato_m"] = round(L, 1); t = s["tipo"]
    dp = D["passo_m"]; n = int(L / dp) + 1; xs = np.linspace(-L / 2, L / 2, n); X, Y = np.meshgrid(xs, xs, indexing="ij"); P2 = np.c_[X.ravel(), Y.ravel(), np.zeros(n * n)]
    H0 = rg.uniform(*D["brina_m"]) if t == "brina" else rg.uniform(*D["spessore_m"][s["spessore"]]); mis["spessore_m"] = round(H0, 3)
    # spessore di base: ondulato dal vento (dune basse allungate est-ovest), più alto contro il muro a nord
    onde = (_n01(rng, P2 * [0.6, 1.6, 1], 1.0) - 0.5).reshape(n, n)
    h = H0 * (1 + 0.35 * onde + 0.15 * (_n01(rng, P2, 4.0).reshape(n, n) - 0.5))
    if s["posto"] == "piede_dei_muri":
        CM = D["cumulo_al_muro"]; w = rg.uniform(*CM["largo_m"]); a = rg.uniform(*CM["alto_su_spessore"])
        d = (L / 2 - 0.3) - Y; h += H0 * (a - 1) * np.exp(-np.clip(d, 0, None) / w) * (0.85 + 0.3 * _n01(rng, P2, 1.5).reshape(n, n))
    sporco = np.zeros((n, n)); battuto = np.zeros((n, n))
    # sentiero e tracce
    if s["posto"] in ("bordo_strada", "aia_e_cortile") or t == "neve_battuta_con_tracce" or "solchi_di_ruote" in s["segni"] or "impronte" in s["segni"]:
        y0 = rg.uniform(-L * 0.2, L * 0.15); larg = rg.uniform(0.6, 1.1) if s["posto"] != "bordo_strada" else rg.uniform(1.8, 2.6)
        ys = y0 + 0.25 * np.sin(X * rg.uniform(0.3, 0.7) + rg.uniform(0, 6))
        dd = np.abs(Y - ys); f = np.clip(1 - dd / (larg / 2), 0, 1) ** 0.6
        battuto = np.maximum(battuto, f * (0.6 if t == "neve_battuta_con_tracce" or s["posto"] == "bordo_strada" else 0.35)); sporco = np.maximum(sporco, f * 0.5)
        mis["sentiero_m"] = round(larg, 2)
        if "solchi_di_ruote" in s["segni"]:
            SC = D["solchi"]; sc_ = rg.uniform(*SC["scartamento_m"]); lw = rg.uniform(*SC["largo_m"])
            for sg in (-1, 1):
                dr = np.abs(Y - (ys + sg * sc_ / 2)); m = np.clip(1 - dr / lw, 0, 1) ** 0.5
                battuto = np.maximum(battuto, m * 0.98); sporco = np.maximum(sporco, m * 0.9)
                rim = np.clip(1 - np.abs(dr - lw * 1.4) / (lw * 0.6), 0, 1); h += rim * H0 * 0.25        # neve spinta di lato dalla ruota
            mis["solchi"] = round(sc_, 2)
        if "impronte" in s["segni"]:
            IM = D["impronte"]; passo = rg.uniform(*IM["passo_m"]); sl, sw = IM["scarpa_m"]; k = 0
            for xx in np.arange(-L / 2 + 0.2, L / 2 - 0.2, passo / 2):
                sg = 1 if k % 2 else -1; yy = y0 + 0.25 * np.sin(xx * 0.5) + sg * 0.11 + rng.normal(0, 0.03); a = rng.normal(0, 0.12)
                u = (X - xx) * np.cos(a) + (Y - yy) * np.sin(a); v = -(X - xx) * np.sin(a) + (Y - yy) * np.cos(a)
                e = (u / (sl / 2)) ** 2 + (v / (sw / 2)) ** 2; dentro = np.clip(1 - e, 0, 1) ** 0.4; bordo = np.clip(1 - np.abs(e - 1.25) / 0.35, 0, 1)
                battuto = np.maximum(battuto, dentro * 0.85); h += bordo * H0 * 0.12; k += 1
            # zoccoli: due file di conche tonde fitte (un mulo o un cavallo al passo)
            if rg.random() < 0.6:
                for xx in np.arange(-L / 2 + 0.3, L / 2 - 0.3, rg.uniform(0.35, 0.5)):
                    for sg in (-1, 1):
                        yy = y0 + 0.25 * np.sin(xx * 0.5) + 0.45 + sg * 0.1; r = D["impronte"]["zoccolo_m"] / 2
                        e = ((X - xx - rng.normal(0, 0.04)) ** 2 + (Y - yy) ** 2) / r ** 2; battuto = np.maximum(battuto, np.clip(1 - e, 0, 1) ** 0.4 * 0.9)
            mis["impronte"] = k
    # disgelo e brina: la neve resta a lembi, prima sparisce sul sentiero e al sole (sud, -y)
    sciolta = np.zeros((n, n), bool)
    if t in ("neve_che_si_scioglie", "fango_di_disgelo", "brina"):
        z = _n01(rng, P2, 1.3).reshape(n, n) * 0.7 + _n01(rng, P2, 5.0).reshape(n, n) * 0.3 - 0.12 * (Y / L) + 0.15 * battuto
        q = {"neve_che_si_scioglie": 0.45, "fango_di_disgelo": 0.6, "brina": 0.5}[t]
        sciolta = z > np.quantile(z, 1 - q); mis["scoperto"] = round(float(sciolta.mean()), 2)
        if t == "fango_di_disgelo": sporco = np.maximum(sporco, 0.55 * _n01(rng, P2, 2.0).reshape(n, n))
    h = h * (1 - 0.75 * battuto)
    if sciolta.any():                                                   # al bordo dei lembi la neve si assottiglia in 15-35 cm (non a gradino)
        from scipy.ndimage import distance_transform_edt
        dist = distance_transform_edt(~sciolta) * dp; h = h * np.clip(dist / rg.uniform(0.15, 0.35), 0, 1) ** 0.7
    h = np.where(sciolta, 0, h)
    if "cumulo_spalato" in s["segni"]:                                  # neve spalata ai lati del sentiero, a mucchi irregolari
        for k in range(int(rg.integers(2, 5))):
            cx, cy = rg.uniform(-L * 0.35, L * 0.35), rg.uniform(L * 0.15, L * 0.35); r = rg.uniform(0.4, 0.8)
            e = ((X - cx) / (r * 1.4)) ** 2 + ((Y - cy) / r) ** 2; h += np.clip(1 - e, 0, 1) ** 0.7 * rg.uniform(0.3, 0.6) * (0.85 + 0.3 * _n01(rng, P2, 6).reshape(n, n))
        mis["cumuli"] = True
    # pozzanghera gelata: conca nel manto (e nel suolo) col ghiaccio a pelo
    pozze = []
    if "pozzanghera_gelata" in s["segni"]:
        for k in range(int(rg.integers(1, 3))):
            cx, cy = rg.uniform(-L * 0.3, L * 0.3), rg.uniform(-L * 0.3, L * 0.1); r = rg.uniform(*D["pozza"]["r_m"])
            ang = np.arctan2(Y - cy, X - cx); rr = r * (1 + 0.25 * np.sin(3 * ang + rg.uniform(0, 6)) + 0.1 * np.sin(7 * ang))
            dentro = np.hypot(X - cx, Y - cy) < rr; h = np.where(dentro, 0, h); pozze.append((cx, cy, r, dentro, ang, rr))
        mis["pozze"] = len(pozze)
    # maglia della neve: solo dove c'è; i bordi scendono a zero (lembi che si assottigliano)
    from scipy.ndimage import gaussian_filter, binary_erosion
    h = gaussian_filter(h, 0.8)
    h = np.where(h > 0.005, h + 0.004 * (_n01(rng, P2, 9.0).reshape(n, n) - 0.5) + 0.002 * rng.normal(0, 1, (n, n)) * (h > 0.02), h)   # grana della neve
    h[[0, -1], :] = 0; h[:, [0, -1]] = 0    # al bordo del ritaglio il manto scende a terra
    c_ = h > 0.0015
    Z = 0.004 + h; V = np.c_[X.ravel(), Y.ravel(), Z.ravel()]
    idx = np.arange(n * n).reshape(n, n); qd = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
    keep = c_.ravel()[qd].any(1); F = np.r_[qd[keep][:, [0, 1, 2]], qd[keep][:, [0, 2, 3]]]
    gx, gy = np.gradient(Z, dp); nz = 1 / np.sqrt(1 + gx ** 2 + gy ** 2)
    luce = np.clip(0.75 + 0.25 * (-gy * 0.7 + gx * 0.3) / (np.hypot(gx, gy) + 0.05) * (1 - nz) * 4, 0.6, 1.0)          # i fianchi a nord (in ombra) più azzurri
    C = col["neve"][None, :] * luce.ravel()[:, None] + col["neve_ombra"][None, :] * (1 - luce.ravel()[:, None])
    s_ = sporco.ravel()[:, None] * (0.6 + 0.4 * _n01(rng, P2, 8).ravel()[:, None]); C = C * (1 - s_) + col["neve_sporca"] * s_
    sottile = np.clip(1 - h.ravel() / 0.02, 0, 1)[:, None] * 0.5; C = C * (1 - sottile) + col["neve_bagnata"] * sottile
    pest = np.clip((battuto.ravel() - 0.4) / 0.4, 0, 1)[:, None] * 0.55; C = C * (1 - pest) + col["neve_ombra"] * 0.9 * pest          # conche pestate in ombra azzurra
    if t == "brina": C = C * 0.55 + np.array(D["colori"]["brina"]) * 0.45
    C *= (0.97 + 0.06 * rng.random((len(C), 1)))
    if t == "brina":                                                    # la brina non è un manto: imbianca fili d'erba e terra (vedi _brina)
        Mb = _maschera_brina(rng, rg, P2, X, Y, L, dp, n, s, battuto); mis["brinato"] = round(float(Mb.mean()), 2)
    else:
        racc.aggiungi("neve", V @ _rz(rot_z).T + [ox, oy, 0], F, np.clip(C, 0, 1))
    # suolo scoperto: fango o terra gelata, a maglia rada
    if ground:                                                          # suolo sotto: fango o terra gelata (il prato si posa sopra senza terra sua)
        Vt = np.c_[X.ravel(), Y.ravel(), np.full(n * n, 0.003)]; m = np.ones(len(qd), bool)
        Ct = (col["fango"] if t == "fango_di_disgelo" else col["terra_gelata"]) * (0.8 + 0.4 * _n01(rng, P2, 3).ravel()[:, None])
        if t == "brina":                                                # crosta di cristalli sulla terra: grigio-bianca, a granelli, più fitta dove la brina regge
            gr = (0.55 + 0.45 * rng.random((n * n, 1))) * Mb.ravel()[:, None]; Ct = Ct * (1 - 0.8 * gr) + col["brina"] * 0.8 * gr
        racc.aggiungi("terra", Vt @ _rz(rot_z).T + [ox, oy, 0], np.r_[qd[m][:, [0, 1, 2]], qd[m][:, [0, 2, 3]]], np.clip(Ct, 0, 1))
    # ghiaccio delle pozze: lastra a pelo con orlo bianco, crepe e bolle chiare
    for (cx, cy, r, dentro, ang, rr) in pozze:
        na = 64; a = np.linspace(0, 2 * np.pi, na, endpoint=False); rb = r * (1 + 0.25 * np.sin(3 * a + 0) + 0.1 * np.sin(7 * a)) * 0.98
        rings = [np.c_[cx + np.cos(a) * rb * f, cy + np.sin(a) * rb * f, np.full(na, 0.008)] for f in np.linspace(1, 0.05, 10)]
        Vg = np.vstack(rings); Fg = []
        for qi in range(9):
            for i in range(na):
                a0, a1 = qi * na + i, qi * na + (i + 1) % na; Fg += [(a0, a1, a1 + na), (a0, a1 + na, a0 + na)]
        fr = np.repeat(np.linspace(1, 0.05, 10), na)
        Cg = col["ghiaccio"] * (1 - np.clip((fr - 0.75) / 0.25, 0, 1)[:, None]) + col["ghiaccio_bianco"] * np.clip((fr - 0.75) / 0.25, 0, 1)[:, None]
        aa = np.tile(a, 10)
        for j in range(int(rng.integers(3, 7))):                       # crepe radiali dal punto dove si è rotto
            a0 = rng.uniform(0, 2 * np.pi); m = np.abs(np.angle(np.exp(1j * (aa - a0)))) < 0.025; Cg[m] = col["ghiaccio_bianco"] * 0.95
        bolle = rng.random(len(Cg)) < 0.05; Cg[bolle] = Cg[bolle] * 0.5 + col["ghiaccio_bianco"] * 0.5
        racc.aggiungi("acqua", Vg @ _rz(rot_z).T + [ox, oy, 0], np.array(Fg), np.clip(Cg, 0, 1))
    if "rami_e_foglie_sulla_neve" in s["segni"]:                       # rametti spezzati dal peso e foglie secche cadute sulla neve
        TV, TF, k = [], [], 0
        for i in range(int(rg.integers(6, 16))):
            x, y = rg.uniform(-L / 2, L / 2), rg.uniform(-L / 2, L / 2); ii, jj = int((x + L / 2) / dp), int((y + L / 2) / dp); z = Z[min(ii, n - 1), min(jj, n - 1)] + 0.005
            a = rng.uniform(0, 6.28); d = np.array([np.cos(a), np.sin(a), 0]); Lr = rng.uniform(0.3, 1.0); Pp = np.array([[x, y, z], [x, y, z] + d * Lr * 0.5 + [0, 0, 0.01], [x, y, z] + d * Lr])
            tb = vg.tubo(Pp, [0.012, 0.008, 0.004], 5, 0.1, chiudi=True); Vr, Fr = vg.tubo_maglia(tb); TV.append(Vr); TF.append(Fr + k); k += len(Vr)
            for j in range(int(rng.integers(2, 5))):
                q = Pp[0] + (Pp[2] - Pp[0]) * rng.uniform(0.2, 0.8); dd = np.array([np.cos(a + rng.normal(0, 0.8)), np.sin(a + rng.normal(0, 0.8)), 0.05])
                tb = vg.tubo(np.array([q, q + dd * Lr * 0.3]), [0.005, 0.002], 4, 0.1, chiudi=True); Vr, Fr = vg.tubo_maglia(tb); TV.append(Vr); TF.append(Fr + k); k += len(Vr)
        racc.aggiungi("rametti", np.vstack(TV) @ _rz(rot_z).T + [ox, oy, 0], np.vstack(TF), np.tile([0.3, 0.24, 0.18], (k, 1)))
        m = int(rg.integers(60, 160)); px, py = rg.uniform(-L / 2, L / 2, m), rg.uniform(-L / 2, L / 2, m)
        ii = np.clip(((px + L / 2) / dp).astype(int), 0, n - 1); jj = np.clip(((py + L / 2) / dp).astype(int), 0, n - 1)
        Ra = Regole("albero", R.seme); sag = Ra.dati["sagome_foglie"]["lobata"]
        Vf, Ff, Cf = vg.foglie(np.c_[px, py, Z[ii, jj] + 0.004], np.c_[rng.normal(0, 0.2, (m, 2)), np.ones(m)], np.c_[rng.normal(0, 1, (m, 2)), np.zeros(m)], rng.uniform(0.06, 0.11, m), sag, 0.2,
                               np.array([[0.45, 0.3, 0.15]]) * rng.uniform(0.7, 1.1, (m, 1)), rng)
        racc.aggiungi("foglie_secche", Vf @ _rz(rot_z).T + [ox, oy, 0], Ff, Cf)
        mis["rami"] = True
    # erba sotto: prato d'inverno, secco; dove il manto è sottile la bucano i fili
    sc_p = {"tipo": {"aia_e_cortile": "erba_calpestata_a_chiazze", "bordo_strada": "erba_calpestata_a_chiazze", "piede_dei_muri": "erbacce_ai_muri", "prato_aperto": "prato_rasato_dal_pascolo"}[s["posto"]],
            "posto": "piede_dei_muri" if s["posto"] == "piede_dei_muri" else "prato_aperto", "fiori": "nessuno", "colore": "giallo_secco", "segni": []}
    if t == "brina":
        tmp = vg.Raccolta(); prato.costruisci((ox, oy), (L, L), int(rg.integers(1e6)), sc_p, "inverno", tmp, terreno=False, rot_z=rot_z)
        _brina(tmp, racc, Mb, L, dp, n, ox, oy, rot_z, col["brina"], rng)
    else:
        prato.costruisci((ox, oy), (L, L), int(rg.integers(1e6)), sc_p, "inverno", racc, terreno=False, rot_z=rot_z)
    if s["posto"] == "piede_dei_muri" and ground: _muro(R, racc, rg, L, ox, oy, rot_z, H0); mis["muro"] = True
    return mis

def _maschera_brina(rng, rg, P2, X, Y, L, dp, n, s, battuto):
    """Dove la brina regge (1) e dove il sole l'ha già sciolta (0). Dalle foto di prati brinati al mattino: la brina resta
    intera nell'ombra (a nord dei muri, dietro i cespugli) e sparisce prima nelle chiazze al sole, con un orlo largo
    30-80 cm dove i fili sono bianchi solo in punta; le impronte e il sentiero la rompono (orme verdi scure nel bianco)."""
    from scipy.ndimage import distance_transform_edt, gaussian_filter
    z = _n01(rng, P2, 0.9).reshape(n, n) * 0.75 + _n01(rng, P2, 3.5).reshape(n, n) * 0.25 - 0.35 * (Y / L)   # il sole viene da sud (-y)
    if s["posto"] == "piede_dei_muri": z -= 0.6 * np.exp(-np.clip((L / 2 - 0.3) - Y, 0, None) / rg.uniform(1.0, 2.0))   # ombra del muro
    sole = z > np.quantile(z, 1 - rg.uniform(0.2, 0.45))
    orlo = rg.uniform(0.3, 0.8); d_in = distance_transform_edt(~sole) * dp
    M = np.clip(d_in / orlo, 0, 1) ** 0.8
    M = M * (1 - 0.9 * np.clip(battuto / 0.6, 0, 1))                    # orme e sentiero: il passo scioglie e schiaccia i cristalli
    M = gaussian_filter(M, 0.6) * (0.9 + 0.1 * _n01(rng, P2, 12).reshape(n, n))
    return np.clip(M, 0, 1)

def _tela_brinata(tela, brina, rng):
    """La stessa tela dei fili d'erba coperta di cristalli: il filo resta leggibile sotto un velo grigio-bianco e
    l'orlo del filo (dove i cristalli crescono a frangia) diventa quasi bianco."""
    from scipy.ndimage import binary_dilation
    t = tela.astype(float) / 255; a = t[..., 3] > 0.5
    orlo = a & binary_dilation(~a, iterations=2)
    rgb = t[..., :3] * 0.35 + np.array(brina) * 0.65 * (0.9 + 0.2 * rng.random(a.shape))[..., None]
    rgb[orlo] = rgb[orlo] * 0.3 + 0.7 * np.minimum(np.array(brina) * 1.12, 1)
    a2 = a | (binary_dilation(a, iterations=1) & (rng.random(a.shape) < 0.35))   # i cristalli sporgono un poco dal filo
    return np.dstack([np.clip(rgb, 0, 1) * 255, a2 * 255]).astype(np.uint8)

def _brina(tmp, racc, M, L, dp, n, ox, oy, rot_z, brina, rng):
    """Porta nella raccolta il prato costruito a parte, coi fili brinati dove la maschera lo dice: le carte passano alla
    tela brinata con probabilità M (all'orlo delle chiazze al sole restano fili verdi fra i bianchi), le piante in 3D
    schiariscono verso il colore della brina."""
    Ri = _rz(-rot_z)
    def m_at(P):
        q = (P - [ox, oy, 0]) @ Ri.T; ii = np.clip(((q[:, 0] + L / 2) / dp).astype(int), 0, n - 1); jj = np.clip(((q[:, 1] + L / 2) / dp).astype(int), 0, n - 1)
        return M[ii, jj]
    def parte(V, F, C, UV, sel):
        Fs = F[sel]
        if len(Fs) == 0: return None
        u, inv = np.unique(Fs.ravel(), return_inverse=True)
        return V[u], inv.reshape(-1, 3), C[u], (UV[u] if UV is not None else None)
    for mat, pezzi in tmp.g.items():
        uvs = tmp.uv.get(mat, [None] * len(pezzi)); carta = mat in tmp.tele
        if carta: racc.tele[mat] = tmp.tele[mat]; racc.tele[mat + ":brina"] = _tela_brinata(tmp.tele[mat], brina, rng)
        for (V, F, C), UV in zip(pezzi, uvs):
            if carta:
                mf = m_at(V[F].mean(1)); su = rng.random(len(F) // 2 + 1)[np.arange(len(F)) // 2] < mf   # le due metà di una carta insieme
                for sel, mm in ((~su, mat), (su, mat + ":brina")):
                    p = parte(V, F, C, UV, sel)
                    if p: racc.aggiungi(mm, p[0], p[1], p[2], p[3])
            else:
                mv = m_at(V)[:, None] * 0.6; racc.aggiungi(mat, V, F, C * (1 - mv) + np.array(brina) * mv, UV)

def _muro(R, racc, rg, L, ox, oy, rot_z, H0):
    """Muretto a secco sul lato nord (contro cui il vento ammucchia la neve), con la neve sulla cima."""
    import muro as MU
    from scipy.ndimage import gaussian_filter as _gf
    pi = json.load(open(os.path.join(QUI, "..", "regole", "materiali", "pietra-calcare-arenaria.json"))) if os.path.exists(os.path.join(QUI, "..", "regole", "materiali", "pietra-calcare-arenaria.json")) else None
    if pi is None:
        import glob; f = sorted(glob.glob(os.path.join(QUI, "..", "regole", "materiali", "pietra*.json")))[0]; pi = json.load(open(f))
    pi = dict(pi); pi["malta"] = list(np.array(pi["tinte"][3]) * 0.32); Hw = rg.uniform(0.9, 1.3)
    PM = {"concio_h": rg.uniform(0.08, 0.14), "concio_w_su_h": rg.uniform(2.4, 3.6), "giunto_su_h": 0.18, "rilievo_su_h": 0.1, "pietra": pi}
    U, Vv, dep, cm = MU.faccia(L, Hw, int(rg.integers(1e6)), PM, du=0.02, umido=0.25, corsi="filari")
    dep = _gf(dep, 0.8); cm = np.clip(cm, 0, 1) ** (1 / 2.2); nu, nv = U.shape; idx = np.arange(nu * nv).reshape(nu, nv)
    q = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
    Vm = np.stack([U - L / 2, np.full(U.shape, L / 2 - 0.25) - dep, Vv], -1).reshape(-1, 3)
    racc.aggiungi("sassi", Vm @ _rz(rot_z).T + [ox, oy, 0], np.r_[q[:, [0, 1, 2]], q[:, [0, 2, 3]]], cm.reshape(-1, 3))
    xs = np.linspace(-L / 2, L / 2, 60); top = []
    for yy in (L / 2 - 0.27, L / 2 - 0.05):
        top.append(np.c_[xs, np.full(60, yy), Hw + 0.01 + np.full(60, 0)])
    hh = min(0.12, H0 * 0.8) + 0.01; Vs = np.vstack([top[0], top[1], top[0] + [0, 0.02, hh], top[1] + [0, -0.02, hh]]); Fs = []
    for i in range(59):
        for (a, b) in ((0, 2), (2, 3), (3, 1)):
            Fs += [(a * 60 + i, a * 60 + i + 1, b * 60 + i + 1), (a * 60 + i, b * 60 + i + 1, b * 60 + i)]
    racc.aggiungi("neve", Vs @ _rz(rot_z).T + [ox, oy, 0], np.array(Fs), np.tile(R.dati["colori"]["neve"], (len(Vs), 1)))

def registro_variabili(s, D):
    G = D["variabili"]["gruppi"]; NC = D["variabili"]["non_costruibili"]
    return {k: {"variabile": G[k], "valore": s[k] if s[k] != [] else "niente", "stato": "costruito", "valori_non_costruibili": NC.get(k, [])} for k in G}

def costruisci(posizione=(0.0, 0.0), seme=1, scelte=None, racc=None, terreno=True, rot_z=0.0, contesto=None):
    """Per le scene: un ritaglio di suolo d'inverno (neve, brina, ghiaccio o disgelo) nella raccolta racc. Ritorna (racc, scelte, misure)."""
    R = Regole(PEZZO, seme); sv = json.load(open(os.path.join(RICERCA, "schede-variabili", "manto_stagionale.json"), encoding="utf-8"))
    s = scegli(R, sv, {k: v for k, v in (scelte or {}).items() if k in R.dati["variabili"]["gruppi"]}, contesto or {})
    racc = racc if racc is not None else vg.Raccolta()
    mis = crea(R, s, racc, float(posizione[0]), float(posizione[1]), ground=terreno, rot_z=rot_z)
    return racc, s, mis

if __name__ == "__main__":
    SEME, OUT = int(sys.argv[-2]), sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
    R = Regole(PEZZO, SEME)
    sv = json.load(open(os.path.join(RICERCA, "schede-variabili", "manto_stagionale.json"), encoding="utf-8"))
    forzate = json.loads(os.environ.get("SCHEDE", "{}") or "{}"); scale = json.loads(os.environ.get("CONTESTO", "{}") or "{}")
    forzate = {k: v for k, v in forzate.items() if k in R.dati["variabili"]["gruppi"]}
    s = scegli(R, sv, forzate, scale)
    racc = vg.Raccolta()
    mis = crea(R, s, racc)
    vg.esporta(racc, os.path.join(OUT, "stagioni.blend"))
    tutto = racc.vertici(); lo = tutto.min(0); ing = tutto.max(0) - lo
    R.registro["scelte"].update({k: v for k, v in s.items() if not k.startswith("_")})
    R.registro["variabili"] = registro_variabili(s, R.dati); R.registro["misure"].update(mis)
    q = lambda v: (", ".join(v) if v else "niente").replace("_", " ") if isinstance(v, list) else str(v).replace("_", " ")
    righe = [f"{mis['lato_m']:.1f} m · neve {mis['spessore_m'] * 100:.0f} cm", f"{q(s['tipo'])} · {q(s['spessore'])} · {q(s['posto'])}", f"segni: {q(s['segni'])}"]
    json.dump({"seme": SEME, "regole": R.registro, "righe_pezzo": righe, "ingombro_m": [round(float(x), 3) for x in ing],
               "triangoli": racc.triangoli(), "triangoli_per": racc.triangoli_per()}, open(os.path.join(OUT, "stagioni.json"), "w"), indent=1, ensure_ascii=False)
    print("STAGIONI OK", [round(float(x), 2) for x in ing], s["tipo"], s["spessore"], s["segni"], s["posto"], racc.triangoli(), "triangoli")
