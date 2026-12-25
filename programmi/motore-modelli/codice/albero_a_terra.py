# Albero «caduto o ceppo» (25/12): ceppo tagliato o spezzato a schegge, oppure albero sradicato con la zolla delle radici.
# Fonti: ceppi delle scansioni 0fa04be4 e 58578307 (ricerca-reale/ambienti/E111-albero/img/controllo-1.png): taglio o rottura
# a schegge sopra un piede allargato; zolla di radici dell'albero rovesciato dal vento (canonico). Usa albero.crea per l'albero intero.
import numpy as np
import vegetali as vg

def crea(R, s, racc):
    import albero as al
    D = R.dati; SP = D["specie"][s["specie"]]; col = D["colori"]; rg = R.caso("a_terra"); rng = R.caso("a_terra_forma")
    mis = {}
    if rg.random() < 0.5:
        mis["tipo"] = "ceppo"; return _ceppo(R, s, racc, D, SP, col, rg, rng, mis)
    mis["tipo"] = "sradicato"
    tmp = vg.Raccolta(); s2 = dict(s); s2.update({"portamento": "di_bosco", "_spoglio": True, "_morto": True, "dettagli": [], "addosso": [], "al_piede": "erba"})
    if s["età"] == "monumentale": s2["età"] = "vecchio"
    m2 = al.crea(R, s2, tmp, ground=False)
    Dm = m2["diametro_1_3m"]; zr = Dm * 0.45
    ang = np.radians(rg.uniform(84, 89)); c, sn = np.cos(ang), np.sin(ang)
    Ry = np.array([[c, 0, sn], [0, 1, 0], [-sn, 0, c]])            # il fusto si corica verso +x
    for mat, pezzi in tmp.g.items():
        for k, (V, F, C) in enumerate(pezzi):
            W = V @ Ry.T + [0, 0, zr]
            sotto = W[:, 2] < 0.01
            W[sotto, 2] = 0.01 + (W[sotto, 2] - 0.01) * 0.04          # i rami schiacciati contro il suolo
            pezzi[k] = (W, F, C)
        racc.g.setdefault(mat, []).extend(pezzi)
        if mat in tmp.uv: racc.uv.setdefault(mat, []).extend(tmp.uv[mat])
        if mat in tmp.tele: racc.tele[mat] = tmp.tele[mat]
    # zolla delle radici in piedi alla base (faccia verso -x) e buca da cui è uscita
    rz = max(0.8, Dm * rg.uniform(2.2, 3.2)); n = 40; a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    bordo = rz * (1 + 0.18 * vg.rumore_punti(rng, np.c_[np.cos(a), np.sin(a), np.zeros(n)] * 2, 1.2))
    for spes, x0 in ((0.0, -0.05), (0.35 * rz, 0.25 * rz)):
        pass
    th = rg.uniform(0.25, 0.5)                                           # spessore della zolla
    V = [(-0.1, 0, zr)]; Vb = [(-0.1 + th, 0, zr)]
    for i in range(n):
        y, z = bordo[i] * np.cos(a[i]), zr + bordo[i] * np.sin(a[i]) * 0.85
        V.append((-0.1 + 0.08 * rng.normal(), y, max(z, -0.05))); Vb.append((-0.1 + th * rng.uniform(0.6, 1.0), y * 0.9, max(z, -0.05)))
    V = np.array(V + Vb); F = []
    for i in range(n):
        j = (i + 1) % n; F += [(0, 1 + j, 1 + i), (n + 1, n + 2 + i, n + 2 + j), (1 + i, 1 + j, n + 2 + j), (1 + i, n + 2 + j, n + 2 + i)]
    V[1:n + 1, 0] += -0.12 * rng.random(n)
    Cc = np.array(col["terra"]) * (0.7 + 0.4 * rng.random((len(V), 1)))
    racc.aggiungi("terra", V, np.array(F), Cc)
    VV, FF, CC, k = [], [], [], 0                                         # radici che escono dalla zolla
    for i in range(int(rg.integers(10, 18))):
        aa = rng.uniform(0, 2 * np.pi); L = rz * rng.uniform(0.7, 1.15)
        p0 = np.array([-0.05, 0, zr]); p1 = p0 + [rng.uniform(-0.35, -0.05), L * 0.6 * np.cos(aa), L * 0.6 * np.sin(aa) * 0.85]
        p2 = p0 + [rng.uniform(-0.6, -0.1), L * np.cos(aa), L * np.sin(aa) * 0.85]
        rr = Dm * rng.uniform(0.06, 0.14)
        tb = vg.tubo(np.array([p0, p1, p2]), [rr, rr * 0.55, rr * 0.15], 7, 0.08, chiudi=True); Vt, Ft = vg.tubo_maglia(tb)
        Vt[:, 2] = np.maximum(Vt[:, 2], -0.02)
        VV.append(Vt); FF.append(Ft + k); CC.append(np.array(SP["corteccia_colore"]) * 0.7 * (0.8 + 0.3 * rng.random((len(Vt), 1)))); k += len(Vt)
    racc.aggiungi("radici", np.vstack(VV), np.vstack(FF), np.vstack(CC))
    Vh, Fh, Ch = vg.disco_terra(rng, rz * 0.9, np.array(col["terra"]) * 0.6, rilievo=-0.0)
    Vh[:, 0] -= rz * 0.95; Vh[:, 2] = 0.006
    racc.aggiungi("terra", Vh, Fh, Ch)
    nn = 2500; pts = np.c_[rng.uniform(-rz * 2, m2["alto_m"], nn), rng.uniform(-rz * 1.6, rz * 1.6, nn)]
    Ve, Fe, Ce = vg.fili_d_erba(rng, pts, (0.06, 0.32), col["erba"]); racc.aggiungi("erba", Ve, Fe, Ce)
    mis.update({k: v for k, v in m2.items() if k in ("alto_m", "diametro_1_3m")}); mis["zolla_m"] = round(float(rz), 2)
    return mis

def _ceppo(R, s, racc, D, SP, col, rg, rng, mis):
    import albero as al
    Dm = rg.uniform(0.3, 0.9) * (1.6 if s["età"] in ("vecchio", "monumentale") else 1.0) * (0.5 if s["età"] == "giovane" else 1.0)
    h = rg.uniform(0.25, 0.9); amp = R.misura("ampiezza_piede"); spezzato = rg.random() < 0.45
    mis.update({"diametro_m": round(Dm, 2), "alto_m": round(h, 2), "rottura": "a schegge" if spezzato else "taglio d'ascia o di sega"})
    COR = D["corteccia"]; sol = SP["solchi"]; base_col = np.array(SP["corteccia_colore"]) * 0.8
    h_t, rgba = vg.tela_corteccia(R.caso("tela_ceppo"), SP["corteccia"], base_col * 1.15, sol["largo_m"], sol["allungato"], metri=COR["tela_m"], px=COR["tela_px"], lichene=0.6)
    mat = "corteccia:ceppo"; racc.tele[mat] = rgba
    pts = np.array([[0, 0, -0.25], [0, 0, 0], [0.01, 0, h * 0.5], [0.02, 0, h]]); rr = np.full(4, Dm / 2)
    lati = int(np.clip(2 * np.pi * Dm / 2 / COR["lato_m"], 24, 100)); tb = vg.tubo(pts, rr, lati, 0.02, chiudi=False)
    C = tb["C"]; th = tb["th"]; M, L = len(C), len(th)
    fp = vg.piede(np.maximum(C[:, 2], 0), Dm, amp); lob = np.maximum(np.cos(3 * th + 1.0), -0.3)[None, :] * np.interp(np.maximum(C[:, 2], 0) / Dm, *vg.CURVA_PIEDE)[:, None] * amp * 0.3
    rip = max(1, int(round(np.pi * Dm * 1.15 / COR["tela_m"]))); U = th[None, :] / (2 * np.pi) * rip + 0 * C[:, :1]; Vv = np.repeat(tb["s"][:, None], L, 1) / COR["tela_m"]
    hh = vg.campiona(h_t, U.ravel(), Vv.ravel()).reshape(M, L)
    k_ = (fp[:, None] + lob) * (1 + (hh - 1) * sol.get("profondo_m", 0.02) / (Dm / 2))
    V, F = vg.tubo_maglia(tb, k_)
    # bocca del ceppo: taglio piano con anelli e spaccature, o rottura a schegge (foto 58578307 / 273ee07e)
    top = V[(M - 1) * L:(M - 1) * L + L].copy(); ctr = C[-1]
    anelli = 7; VT = [top]
    for q in range(1, anelli + 1):
        f = 1 - q / (anelli + 0.3); VT.append(ctr + (top - ctr) * f)
    VT = np.vstack(VT); FT = []
    for q in range(anelli):
        for i in range(L - 1):
            a0, a1 = q * L + i, q * L + i + 1; FT += [(a0, a1, a1 + L), (a0, a1 + L, a0 + L)]
    if spezzato:
        sp = rng.uniform(0, 1, len(VT)) ** 2.5 * Dm * rng.uniform(0.6, 1.4); VT[:, 2] += sp * (0.4 + 0.6 * (np.arange(len(VT)) // L) / anelli)
    else:
        VT[:, 2] += rng.normal(0, 0.004, len(VT)) - 0.01 * (np.arange(len(VT)) // L) / anelli * rg.uniform(-1, 1)
    rad = np.linalg.norm(VT[:, :2] - ctr[:2], axis=1) / (Dm / 2); legno = np.array(SP["legno"]) * (0.75 if not spezzato else 0.95)
    grigio = np.array(col["legno_grigio"]); CT = legno * (0.85 + 0.15 * np.cos(rad * 38)[:, None]) * 0.6 + grigio * 0.4
    crepe = np.abs(np.sin(np.arctan2(VT[:, 1] - ctr[1], VT[:, 0] - ctr[0]) * rg.integers(2, 5) + rg.uniform(0, 6))) < 0.06
    CT[crepe] *= 0.35; CT[rad > 0.93] *= 0.6
    racc.aggiungi("legno_vivo", VT, np.array(FT), np.clip(CT, 0, 1))
    Cc = np.ones((len(V), 3)) * (0.7 + 0.3 * np.clip(V[:, 2:3] / 0.3, 0, 1))
    if "muschio_al_piede" in s["addosso"] or rg.random() < 0.5:
        w = np.clip(1 - V[:, 2] / (h * 0.9), 0, 1) * np.clip(np.sin(np.tile(th, M)) * 0.8 + 0.5, 0, 1)
        Cc = Cc * (1 - w[:, None]) + np.array(col["muschio"]) / (base_col * 1.15) * w[:, None]
    racc.aggiungi(mat, V, F, np.clip(Cc, 0, 1), np.c_[U.ravel(), Vv.ravel()])
    s_ = dict(s); s_["dettagli"] = list(set(s["dettagli"]) | {"radici_affioranti"})
    al._al_piede(R, s_, np.array([[0, 0, 0.0]]), np.array([Dm / 2]), [[0]], Dm, amp, max(1.2, Dm * 2), 0, 0, s["stagione"].split("_")[0], SP, D, rng, rg, racc, 0, 0, 0, s["età"], "caduto_o_ceppo")
    if "funghi_a_mensola" in s["addosso"]:
        al._funghi(lambda z, a, f=0: (np.array([np.cos(a), np.sin(a), 0]) * (Dm / 2 * vg.piede(z, Dm, amp) + f) + [0, 0, z], np.array([np.cos(a), np.sin(a), 0])), rg, rng, D, racc, 0, 0, 0, Dm)
        # sotto i 0,4 m le mensole stanno sul ceppo basso
    return mis
