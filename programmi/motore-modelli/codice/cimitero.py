# Cimitero del sagrato (G4 luoghi sacri, villaggio medievale, 25/12).
# Uso a sé:  python3 cimitero.py SEME CARTELLA    (SCHEDE='{"segnacoli":"lastre_con_croce","croce_del_sagrato":"croce_di_pietra_su_gradini"}')
#   -> CARTELLA/cimitero.blend + .json (scelte, misure, variabili con stato, segni, righe, agganci)
# Struttura minima: tratto di sagrato con l'erba (fili veri), tumuli est-ovest in file o sparsi, segnacoli (croci di legno,
# lastre rastremate con la croce e il simbolo, stele a disco), croce del sagrato su gradini o il suo moncone, fossa aperta,
# offerte, recinto (muretto a secco o siepe), tasso (da conifera.py quando c'è).
# Misure vere: croce del sagrato Historic England 1016337; lastre di Ryton (SMR 12207). Danni da casi reali: lastre rotte e
# ricomposte, bordi spezzati (Ryton), croce ridotta allo zoccolo col moncone (HE 1014399).
# Coordinate: est = +X (le tombe hanno la testa a ovest, -X), nord = +Y; terreno a z = 0 al centro.
import math, os, sys, json, subprocess
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
QUI = os.path.dirname(os.path.abspath(__file__))

if __name__ == "__main__":
    import bpy, bmesh
    bpy.ops.wm.read_factory_settings(use_empty=True)
    import legno as LG
    from legno import rumore, smooth, mescola, lin
    import pietra_lavorata as PL
    from pietra_lavorata import parte, cubo, sfera, cil, tornio, unito, rumore_valori
    from muro import faccia
    from porta import lastra, _variabile
    from schede import RegoleSchede, fattore_sposta
    from regole import RICERCA, CARTELLA_REGOLE
    import vegetali as VG
    PEZZO = "cimitero"
    SEME, OUT = int(sys.argv[-2]), sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
    _sc = json.loads(os.environ.get("SCHEDE", "{}") or "{}")
    R = RegoleSchede(PEZZO, SEME, lusso=_sc.get("lusso"))
    SC = {**R._scelte, **{k: v for k, v in _sc.items() if k != "lusso"}}
    REG = json.load(open(os.path.join(CARTELLA_REGOLE, PEZZO + ".json"), encoding="utf-8")); TIN = REG["tinte"]
    sv = json.load(open(os.path.join(RICERCA, "schede-variabili", PEZZO + ".json"), encoding="utf-8")); CM = sv.get("caso_medio", "")
    contesto = {"V-LUS": R.scale.get("V-LUS"), "V-REG": "centro_europea", "V-EPO": "basso_medioevo", "V-INS": "villaggio"}
    USURA, ETA = R.cursori.get("usura", 1.0), R.cursori.get("eta", 1.0)
    def freq(sez, vid):
        v = _variabile(sv, sez, vid); out = {}
        for x in v["valori"]:
            f = x.get("frequenza", 0.0)
            for cod, fatt in (x.get("sposta") or {}).items():
                if contesto.get(cod): f *= fattore_sposta(cod, fatt, contesto[cod], CM)
            out[x["id"]] = f
        return out
    def estrai(nome, sez, vid, ammessi=None, escludi=(), r=None):
        if nome in SC and r is None: return SC[nome]
        fq = freq(sez, vid); ids = [k for k in fq if (ammessi is None or k in ammessi) and k not in escludi] or list(ammessi or fq)
        p = np.array([max(fq.get(k, 0.0), 1e-6) for k in ids]); return ids[int((r or R.caso(nome)).choice(len(ids), p=p / p.sum()))]

    # ================================================================ scelte
    disposizione = estrai("disposizione", "forma_base", "disposizione"); segnacoli = estrai("segnacoli", "forma_base", "segnacoli")
    croce_s = estrai("croce_del_sagrato", "struttura", "croce_del_sagrato"); croce_inc = estrai("croce_incisa", "struttura", "croce_incisa")
    fossa = estrai("fossa", "sopra_addosso", "fossa"); offerte = estrai("offerte", "sopra_addosso", "offerte")
    recinto = estrai("recinto", "attorno", "recinto"); erba = estrai("erba", "attorno", "erba"); albero = estrai("albero", "attorno", "albero")
    pietra = estrai("pietra", "materiali_finitura_decoro", "pietra"); legno_id = estrai("legno", "materiali_finitura_decoro", "legno")
    LG.imposta(SEME, R.cursori, PL.materiale("legno-" + legno_id)); PI = PL.materiale(PL.PIETRE[pietra])
    base_c, ex_p0 = PL.pittura_pietra(PI, SEME + 5)
    LICH = lin(np.array(TIN["lichene"])); MUSCHIO = lin(np.array(TIN["muschio"]))
    def ex_p(P, N, c):          # pietra all'aperto: licheni gialli e grigi a chiazze tonde sulle facce in alto, muschio al piede
        c = ex_p0(P, N, c)
        li = smooth(0.55, 0.85, rumore_valori(P, 14, 3, SEME + 41)) * smooth(0.0, 0.6, N[:, 2] + 0.3) * ETA
        c = mescola(c, li, LICH, 0.75)
        mu = smooth(0.08, 0.0, P[:, 2]) * smooth(-0.3, 0.6, rumore_valori(P, 8, 2, SEME + 42))
        return mescola(c, mu, MUSCHIO, 0.8)
    rr = R.caso("dettagli")
    NT = int(round(R.misura("tombe"))); TL = R.misura("tumulo_lungo"); TW = R.misura("tumulo_largo"); TH = R.misura("tumulo_alto")
    W, D = 9.0, 7.0
    misure = {"tombe": NT, "tumulo_lungo": round(TL, 3), "tumulo_largo": round(TW, 3), "area_m": [W, D]}
    # ---------------------------------------------------------------- dove stanno le tombe (asse est-ovest, testa a ovest)
    occ = []                                         # rettangoli occupati (x0, x1, y0, y1)
    xc_cr, yc_cr = (2.6, 1.6) if croce_s != "nessuna" else (99, 99)
    if croce_s != "nessuna": occ.append((xc_cr - 1.5, xc_cr + 1.5, yc_cr - 1.5, yc_cr + 1.5))
    if albero == "tasso": occ.append((-4.5, -2.4, 1.4, 3.5))
    TOMBE = []
    file_y = np.arange(-D / 2 + 1.0, D / 2 - 0.8, TW + float(rr.uniform(0.45, 0.7)))
    cand = []
    for yy in file_y:
        for xx in np.arange(-W / 2 + 1.2, W / 2 - 1.2, TL + float(rr.uniform(0.35, 0.6))):
            cand.append((xx + TL / 2, yy))
    rr.shuffle(cand)
    for (xx, yy) in cand:
        if len(TOMBE) >= NT: break
        if disposizione == "sparse": xx += float(rr.uniform(-0.4, 0.4)); yy += float(rr.uniform(-0.25, 0.25))
        ang = float(rr.normal(0, 0.02 if disposizione == "file_est_ovest" else 0.08))
        box = (xx - TL / 2 - 0.1, xx + TL / 2 + 0.1, yy - TW / 2 - 0.1, yy + TW / 2 + 0.1)
        if any(not (box[1] < o[0] or box[0] > o[1] or box[3] < o[2] or box[2] > o[3]) for o in occ): continue
        occ.append(box); TOMBE.append({"x": float(xx), "y": float(yy), "ang": ang})
    # segnacolo di ogni tomba: il prevalente su metà-due terzi, il resto tumuli nudi (coerenza «misti»); una fossa aperta
    rt = np.random.default_rng(SEME + 7)
    for k, t in enumerate(TOMBE):
        t["segno"] = segnacoli if (segnacoli != "tumuli_nudi" and rt.random() < 0.62) else ("tumuli_nudi" if rt.random() < 0.8 else "croci_di_legno")
        t["eta"] = float(rt.uniform(0, 1))                  # 0 = fresca, 1 = vecchia (tumulo basso e erboso)
        if t["segno"] == "lastre_con_croce": t["eta"] = max(t["eta"], 0.5)
    if not any(t["segno"] == segnacoli for t in TOMBE) and TOMBE: TOMBE[0]["segno"] = segnacoli
    if fossa == "fossa_aperta_con_terra" and TOMBE:
        TOMBE[-1]["segno"] = "fossa"
    # ================================================================ terreno con i tumuli (heightfield) ed erba
    du = 0.02
    U, V = np.meshgrid(np.arange(0, W + du / 2, du), np.arange(0, D + du / 2, du), indexing="ij")
    X, Y = U - W / 2, V - D / 2
    P2 = np.stack([X.ravel(), Y.ravel(), np.zeros(X.size)], 1)
    dep = (0.04 * rumore_valori(P2, 0.6, 3, SEME + 1) + 0.008 * rumore_valori(P2, 6, 2, SEME + 2)).reshape(X.shape)
    terra_m = np.zeros_like(X)                              # dove la terra è nuda
    for t in TOMBE:
        ca, sa = math.cos(t["ang"]), math.sin(t["ang"]); u = (X - t["x"]) * ca + (Y - t["y"]) * sa; v = -(X - t["x"]) * sa + (Y - t["y"]) * ca
        if t["segno"] == "fossa":
            f = (np.abs(u) < TL / 2 - 0.05) & (np.abs(v) < TW / 2 - 0.08)
            dep = np.where(f, -0.9, dep)                                                  # fossa vera, profonda (si vede il buio)
            mu = np.exp(-(((u) / (TL * 0.45)) ** 2 + ((v - TW * 1.05) / (TW * 0.55)) ** 2)) * 0.55     # mucchio di terra a nord
            mu = mu * (1 + 0.25 * rumore_valori(P2, 9, 3, SEME + 8).reshape(X.shape)) + 0.03 * np.clip(rumore_valori(P2, 22, 2, SEME + 9).reshape(X.shape), 0, 1) * smooth(0.02, 0.1, mu)   # zolle
            dep += mu; terra_m = np.maximum(terra_m, smooth(0.02, 0.08, mu) + 0.0 * f); terra_m = np.maximum(terra_m, f.astype(float))
            t["mucchio"] = (t["x"], t["y"] + TW * 1.05)
            continue
        h = TH * (1.15 - 0.85 * t["eta"])
        sprof = R.segno("tumulo_sprofondato") if t["eta"] > 0.75 else None
        e = np.clip(1 - (u / (TL / 2)) ** 2, 0, 1) ** 0.6 * np.clip(1 - (v / (TW / 2)) ** 2, 0, 1) ** 0.8
        dep += h * e - (0.05 * (sprof or 0) * e * 2)
        terra_m = np.maximum(terra_m, e * smooth(0.45, 0.0, t["eta"]))
    # prato a carte come le recinzioni e la palizzata (forme/recinzione.py: quad incrociati con la tela d'erba): leggero e uguale al resto
    import importlib.util as _iu
    _sp = _iu.spec_from_file_location("forme_recinzione", os.path.join(QUI, "forme", "recinzione.py")); FR = _iu.module_from_spec(_sp); _sp.loader.exec_module(FR)
    RC = json.load(open(os.path.join(CARTELLA_REGOLE, "recinzione.json"), encoding="utf-8")); PR = RC["prato"]
    alta = erba == "alta_incolta"; rg = np.random.default_rng(SEME + 11)
    gx, gy = np.meshgrid(np.arange(-W / 2 + 0.06, W / 2 - 0.06, PR["passo_m"]), np.arange(-D / 2 + 0.06, D / 2 - 0.06, PR["passo_m"]), indexing="ij")
    gx = (gx + rg.uniform(-0.45, 0.45, gx.shape) * PR["passo_m"]).ravel(); gy = (gy + rg.uniform(-0.45, 0.45, gy.shape) * PR["passo_m"]).ravel()
    ii = np.clip(((gx + W / 2) / du).astype(int), 0, X.shape[0] - 1); jj = np.clip(((gy + D / 2) / du).astype(int), 0, X.shape[1] - 1)
    keep = (rg.random(len(gx)) > terra_m[ii, jj] * 1.3) & (dep[ii, jj] > -0.2)
    if croce_s != "nessuna": keep &= ~((np.abs(gx - xc_cr) < 1.3) & (np.abs(gy - yc_cr) < 1.3))
    gx, gy, ii, jj = gx[keep], gy[keep], ii[keep], jj[keep]
    hh = rg.uniform(*PR["alta_m"]["erba_alta" if alta else "falciata"], len(gx))
    vic = np.zeros(len(gx))                                          # al piede di lastre, croci e muretto l'erba resta più alta (non ci arriva la falce né la pecora)
    for t in TOMBE:
        vic = np.maximum(vic, smooth(0.35, 0.0, np.abs(np.hypot((gx - t["x"]) / (TL / 2 + 0.1), (gy - t["y"]) / (TW / 2 + 0.1)) - 1)))
    if recinto != "nessuno": vic = np.maximum(vic, smooth(0.5, 0.0, np.abs(gy - (D / 2 - 0.3)) - 0.2))
    hh = hh * (1 + PR["piede_in_piu"] * vic)
    FR.carte_da_tela("piante_prato", FR.tela_erba(SEME + 61, TIN["erba_1"], TIN["erba_secca"], quota_secco=0.45 if alta else 0.15, fiori=PR["fiori"] * (2.5 if alta else 1)),
                     FR.quad_incrociati(gx, gy, dep[ii, jj] - 0.005, hh, PR["largo_m"] * (1.3 if alta else 1), SEME + 62))
    # colore del terreno: prato con terra nuda sui tumuli freschi, terra scura nella fossa
    g = rumore_valori(P2, 3, 3, SEME + 3).reshape(X.shape)
    col = lin(np.array(TIN["prato"]))[None, None, :] * (0.85 + 0.15 * g[..., None])
    col = col * (1 - terra_m[..., None]) + lin(np.array(TIN["terra"]))[None, None, :] * (0.8 + 0.2 * g[..., None]) * terra_m[..., None]
    col = np.where((dep < -0.3)[..., None], lin(np.array(TIN["terra"])) * 0.35, col)
    lastra("terreno", U, V, dep, col, lambda U, V, d: np.stack([U - W / 2, V - D / 2, d], -1), 0.3, ruvido=0.95, norm=False)
    def quota(x, y):
        return float(dep[int(np.clip((x + W / 2) / du, 0, X.shape[0] - 1)), int(np.clip((y + D / 2) / du, 0, X.shape[1] - 1))])

    # ================================================================ segnacoli
    SEGNI = {"lastre_rotte": 0, "croci_storte": 0, "croci_marcite": 0}
    def croce_di_legno(k, t):
        h = R.misura("croce_legno_alta") * float(rt.uniform(0.85, 1.1)); xh = t["x"] - TL / 2 - 0.05; yh = t["y"]; z0 = quota(xh, yh)
        storta = rt.random() < 0.35 * ETA; ai, aj = (float(rt.normal(0, 0.12)), float(rt.normal(0, 0.12))) if storta else (0.0, 0.0)
        marcita = t["eta"] > 0.6 and rt.random() < 0.6 * ETA; tetto = rt.random() < 0.3
        SEGNI["croci_storte"] += int(storta); SEGNI["croci_marcite"] += int(marcita)
        s_ = float(rt.uniform(0.045, 0.06))
        def bm(b):
            cubo(b, (0, 0, h / 2 - 0.25), (s_, s_ * 0.8, h + 0.5))                                  # fusto (0,5 m nella terra)
            cubo(b, (0, 0, h * 0.72), (s_ * 0.8, h * 0.5, s_ * 0.8))                                 # braccio lungo Y (la croce guarda est-ovest)
            if tetto:                                                                               # tettuccio a due falde
                for s2 in (-1, 1): cubo(b, (s2 * 0.045, 0, h + 0.03), (0.1, h * 0.56, 0.015), rot=(0, s2 * 0.6, 0))
        def marc(P, N):
            if marcita:   # piede marcito e roso al livello del terreno
                m = (P[:, 2] > -0.05) & (P[:, 2] < 0.12); P[m, 0] *= 0.7 + 0.2 * rumore_valori(P[m], 50, 2, k); P[m, 1] *= 0.7 + 0.2 * rumore_valori(P[m], 50, 2, k + 1)
            return P
        def pit(P, N, c):
            c = c * 0.62 * (0.85 + 0.15 * t["eta"])
            c = mescola(c, smooth(0.25, 0.0, P[:, 2]) * (0.5 + 0.5 * marcita), np.array([0.06, 0.05, 0.04]), 0.7)
            return mescola(c, smooth(0.6, 0.9, rumore_valori(P, 20, 2, k + 9)) * ETA, LICH * 0.8, 0.5)
        def posa(P, xh=xh, yh=yh, z0=z0, ai=ai, aj=aj):
            ca, sa = math.cos(ai), math.sin(ai); y_, z_ = P[:, 1] * ca - P[:, 2] * sa, P[:, 1] * sa + P[:, 2] * ca; P[:, 1], P[:, 2] = y_, z_
            cb, sb = math.cos(aj), math.sin(aj); x_, z_ = P[:, 0] * cb + P[:, 2] * sb, -P[:, 0] * sb + P[:, 2] * cb; P[:, 0], P[:, 2] = x_, z_
            P[:, 0] += xh; P[:, 1] += yh; P[:, 2] += z0; return P
        parte(f"croce_legno_{k + 1}", unito(bm), 0.004, "legno", extra=pit, smusso=0.004, spigoli=0.004, locale=marc, posa=posa, asse=2)

    def lastra_tomba(k, t):
        Ll = R.misura("lastra_lunga") * float(rt.uniform(0.95, 1.05)); Wt = R.misura("lastra_larga_testa"); Wp = Wt * float(rt.uniform(0.62, 0.78)); Tk = R.misura("lastra_spessa")
        rotta = t["eta"] > 0.65 and rt.random() < REG["segni"]["lastra_rotta"]["probabilita"] * ETA
        simb = estrai("simbolo", "struttura", "simbolo", r=rt) if "simbolo" not in SC else SC["simbolo"]
        t["simbolo"] = simb; SEGNI["lastre_rotte"] += int(rotta)
        z0 = quota(t["x"], t["y"]) + (0.0 if t["eta"] > 0.8 else 0.03); aff = t["eta"] > 0.85               # lastra vecchia affondata nel prato
        def contorno(x0, x1):
            return [(x0, -(Wt + (Wp - Wt) * (x0 + Ll / 2) / Ll) / 2), (x1, -(Wt + (Wp - Wt) * (x1 + Ll / 2) / Ll) / 2),
                    (x1, (Wt + (Wp - Wt) * (x1 + Ll / 2) / Ll) / 2), (x0, (Wt + (Wp - Wt) * (x0 + Ll / 2) / Ll) / 2)]
        tagli = [-Ll / 2, Ll / 2]
        if rotta: tagli = [-Ll / 2, float(rt.uniform(-0.15, 0.2)) * Ll, Ll / 2]                           # rotta in due e ricomposta (Ryton)
        def incisione(P, N):
            top = P[:, 2] > Tk - 0.004; u = P[:, 0] + Ll / 2; v = P[:, 1]; d = np.zeros(len(P))     # u dalla testa (ovest) ai piedi
            fusto = (np.abs(v) < 0.012) & (u > 0.32) & (u < Ll - 0.18)
            if croce_inc == "croce_su_gradini":
                gr = np.zeros(len(P), bool)
                for g_, (lg, wg) in enumerate(((0.06, 0.2), (0.06, 0.14), (0.06, 0.08))):
                    u0 = Ll - 0.12 - g_ * 0.06; gr |= (u > u0 - lg) & (u < u0) & (np.abs(v) < wg / 2) & ~((u > u0 - lg + 0.012) & (u < u0 - 0.012) & (np.abs(v) < wg / 2 - 0.012))
                d += 0.006 * (fusto | gr)
                testa = (np.abs(np.hypot(u - 0.2, v) - 0.11) < 0.012) | ((np.abs(v) < 0.012) & (u > 0.09) & (u < 0.31)) | ((np.abs(u - 0.2) < 0.012) & (np.abs(v) < 0.11))
                d += 0.006 * testa
            elif croce_inc == "croce_a_cerchio":
                d += 0.006 * fusto
                rc_ = np.hypot(u - 0.22, v); d += 0.006 * (np.abs(rc_ - 0.13) < 0.012)
                for a_ in range(4):
                    aa = a_ * math.pi / 2; du_ = u - 0.22 - 0.1 * math.cos(aa); dv_ = v - 0.1 * math.sin(aa); d += 0.006 * (np.hypot(du_, dv_) < 0.035)   # trifogli sui bracci
            else:   # croce fiorita
                d += 0.006 * fusto
                for (cu, cv) in ((0.08, 0), (0.22, 0.13), (0.22, -0.13)):
                    for (ou, ov) in ((0, 0), (0.03, 0.025), (0.03, -0.025)):
                        d += 0.006 * (np.hypot(u - cu - ou * (1 if cu < 0.1 else 0), v - cv - (ov if cu < 0.1 else ou * np.sign(cv) * 0.8)) < 0.026)
                d += 0.006 * (((np.abs(u - 0.22) < 0.012) & (np.abs(v) < 0.13)) | ((np.abs(v) < 0.012) & (u > 0.08) & (u < 0.32)))
            if simb == "spada":
                d += 0.006 * (((np.abs(v - 0.09) < 0.008) & (u > 0.55) & (u < Ll - 0.35)) | ((np.abs(u - 0.62) < 0.008) & (np.abs(v - 0.09) < 0.05)))
            elif simb == "forbici":
                for s2 in (-1, 1): d += 0.006 * (np.abs(v - 0.1 - s2 * 0.012 * (u - 0.6)) < 0.006) * (u > 0.6) * (u < 0.9)
                d += 0.006 * ((np.abs(np.hypot(u - 0.57, v - 0.1) - 0.04) < 0.007))
            elif simb == "calice":
                d += 0.006 * ((np.abs(v - 0.1) < 0.008) & (u > 0.6) & (u < 0.75)) + 0.006 * ((np.hypot((u - 0.58) * 1.6, v - 0.1) < 0.05) & (u < 0.6))
            d = np.clip(d, 0, 0.007) * (0.4 + 0.6 * (1 - t["eta"] * 0.5))     # iscrizioni consumate sulle lastre vecchie
            P[top, 2] -= d[top]
            # bordi spezzati a tratti (Ryton: «the left edge ... broken away»)
            ed = np.abs(np.abs(v) - (Wt + (Wp - Wt) * u / Ll) / 2) < 0.03
            P[ed, 2] -= 0.02 * smooth(0.55, 0.9, rumore_valori(P[ed], 9, 3, SEME + k)) * ETA
            return P
        for j in range(len(tagli) - 1):
            x0, x1 = tagli[j] + (0.003 if j else 0), tagli[j + 1] - (0.003 if j < len(tagli) - 2 else 0)
            def bm(b, x0=x0, x1=x1):
                bmo = LG.prisma(contorno(x0, x1), 0, Tk); me = bpy.data.meshes.new("_l"); bmo.to_mesh(me); bmo.free(); b.from_mesh(me); bpy.data.meshes.remove(me)
            def posa(P, j=j):
                a = t["ang"] + (0.02 * j if rotta else 0); ca, sa = math.cos(a), math.sin(a)
                x_, y_ = P[:, 0] * ca - P[:, 1] * sa, P[:, 0] * sa + P[:, 1] * ca
                P[:, 0] = x_ + t["x"]; P[:, 1] = y_ + t["y"]; P[:, 2] += z0 - (Tk * 0.75 if aff else Tk * 0.4) - (0.012 * j if rotta else 0); return P
            parte(f"lastra_{k + 1}_{j + 1}", unito(bm), 0.004, "pietra", base_c, ex_p, smusso=0.008, spigoli=0.006, locale=incisione, posa=posa)

    def stele(k, t):
        Dd = R.misura("disco_diametro") * float(rt.uniform(0.9, 1.1)); xh = t["x"] - TL / 2 - 0.05; z0 = quota(xh, t["y"]); hc = Dd * 0.75; sp = 0.12
        storta = rt.random() < 0.3 * ETA; ai = float(rt.normal(0, 0.1)) if storta else 0.0; SEGNI["croci_storte"] += int(storta)
        def bm(b):      # sagoma nel piano YZ (la faccia guarda est-ovest), spessore lungo X
            bmo = LG.prisma([(-Dd * 0.28, -0.35), (Dd * 0.28, -0.35), (Dd * 0.2, hc - Dd * 0.3), (-Dd * 0.2, hc - Dd * 0.3)], -sp / 2, sp / 2)
            me = bpy.data.meshes.new("_s"); bmo.to_mesh(me); bmo.free()
            for vt in me.vertices: a_, b_, t_ = vt.co; vt.co = (t_, a_, b_)
            b.from_mesh(me); bpy.data.meshes.remove(me)
            cil(b, (0, 0, hc + Dd * 0.18), Dd / 2, sp, rot=(0, math.pi / 2, 0), lati=40)
        def inc(P, N):     # croce greca a rilievo dentro un anello sul disco, su tutte e due le facce
            u, w = P[:, 1], P[:, 2] - (hc + Dd * 0.18); fac = np.abs(np.abs(P[:, 0]) - sp / 2) < 0.004
            rr_ = np.hypot(u, w); cro = ((np.abs(u) < Dd * 0.07) | (np.abs(w) < Dd * 0.07)) & (rr_ < Dd * 0.36); an = (rr_ > Dd * 0.4) & (rr_ < Dd * 0.46)
            m = fac & (rr_ < Dd * 0.48) & ~(cro | an); P[m, 0] -= np.sign(P[m, 0]) * 0.008; return P
        def posa(P):
            ca, sa = math.cos(ai), math.sin(ai); x_, z_ = P[:, 0] * ca - P[:, 2] * sa, P[:, 0] * sa + P[:, 2] * ca; P[:, 0], P[:, 2] = x_, z_
            P[:, 0] += xh; P[:, 1] += t["y"]; P[:, 2] += z0; return P
        parte(f"stele_{k + 1}", unito(bm), 0.004, "pietra", base_c, ex_p, smusso=0.006, spigoli=0.005, locale=inc, posa=posa)

    for k, t in enumerate(TOMBE):
        if t["segno"] == "croci_di_legno": croce_di_legno(k, t)
        elif t["segno"] == "lastre_con_croce": lastra_tomba(k, t)
        elif t["segno"] == "stele_a_disco": stele(k, t)
        elif t["segno"] == "fossa":         # vanga piantata nel mucchio
            mx, my = t["mucchio"]; zz = quota(mx, my)
            parte("vanga_manico", unito(lambda b: cil(b, (mx + 0.2, my, zz + 0.45), 0.017, 1.1, rot=(0.25, 0.15, 0), lati=8)), 0.003, "legno", extra=lambda P, N, c: c * 0.8, asse=2)
            parte("vanga_lama", unito(lambda b: cubo(b, (mx + 0.2 - 0.02, my + 0.13, zz - 0.07), (0.17, 0.02, 0.26), rot=(0.25, 0.15, 0))), 0.0025, "ferro", lin(np.array([0.2, 0.19, 0.17])),
                  PL.pittura_metallo(lin(np.array([0.2, 0.19, 0.17])), SEME, patina=lin(np.array([0.42, 0.22, 0.1])))[1])
    # offerte sulla tomba più fresca con un segnacolo
    fresca = min((t for t in TOMBE if t["segno"] not in ("fossa",)), key=lambda t: t["eta"], default=None)
    if fresca is not None and offerte != "niente":
        xo, yo = fresca["x"] - TL / 2 + 0.35, fresca["y"]; zo = quota(xo, yo)
        if offerte == "fiori_di_campo":
            def bm_f(b):
                for i in range(9):
                    a_ = i * 0.7; cil(b, (xo + 0.04 * math.cos(a_), yo + 0.04 * math.sin(a_), zo + 0.1), 0.003, 0.22, rot=(0.3 * math.sin(a_), 0.3 * math.cos(a_), 0), lati=5)
            parte("mazzo_steli", unito(bm_f), 0.0018, "tessuto", lin(np.array([0.25, 0.4, 0.15])), None)
            parte("mazzo_fiori", unito(*[lambda b, i=i: sfera(b, (xo + 0.09 * math.cos(i * 0.7) * 0.9, yo + 0.09 * math.sin(i * 0.7) * 0.9, zo + 0.2), 0.018) for i in range(9)]), 0.002, "tessuto",
                  lin(np.array([0.85, 0.75, 0.2])), lambda P, N, c: np.where((rumore_valori(P, 30, 1, 3) > 0)[:, None], lin(np.array([0.7, 0.2, 0.45])), c))
        else:   # lume: lanterna di ferro con la candela
            parte("lume", unito(lambda b: cil(b, (xo, yo, zo + 0.1), 0.06, 0.18, lati=6), lambda b: cil(b, (xo, yo, zo + 0.22), 0.065, 0.06, lati=6, r2=0.01)), 0.0025, "ferro", lin(np.array([0.16, 0.15, 0.14])), None)
            parte("lume_candela", unito(lambda b: cil(b, (xo, yo, zo + 0.08), 0.015, 0.1, lati=10)), 0.0015, "cera", lin(np.array([0.9, 0.84, 0.66])), None)

    # ================================================================ croce del sagrato
    if croce_s != "nessuna":
        HC = R.misura("croce_sagrato_alta"); z0 = quota(xc_cr, yc_cr) - 0.05
        ngr = 3 if HC > 3.6 else 2; lato0 = 2.45 * (HC / 4.9) ** 0.5; hgr = 1.2 / 3 * (HC / 4.9) ** 0.5; zs = z0 + ngr * hgr
        for g_ in range(ngr):
            lg = lato0 - g_ * (lato0 - 1.2) / max(ngr - 1, 1) * (1 if ngr > 1 else 0)
            parte(f"croce_gradino_{g_ + 1}", unito(lambda b, lg=lg, g_=g_: cubo(b, (xc_cr, yc_cr, z0 + (g_ + 0.5) * hgr), (lg, lg * 0.96, hgr))), 0.008, "pietra", base_c, ex_p, smusso=0.015, spigoli=0.01)
        zl = 0.83 * (HC / 4.9) ** 0.4; hz = 0.7 * (HC / 4.9) ** 0.4
        def zoccolo(b):      # zoccolo quadrato che con gli smussi agli spigoli passa all'ottagono (HE 1016337)
            bmo = LG.prisma([(math.cos(a) * zl * 0.71, math.sin(a) * zl * 0.71) for a in np.linspace(math.pi / 4, 2 * math.pi + math.pi / 4, 4, endpoint=False)], 0, hz * 0.55)
            me = bpy.data.meshes.new("_z"); bmo.to_mesh(me); bmo.free(); me.transform(__import__("mathutils").Matrix.Translation((xc_cr, yc_cr, zs))); b.from_mesh(me); bpy.data.meshes.remove(me)
            bmo = LG.prisma([(math.cos(a) * zl * 0.58, math.sin(a) * zl * 0.58) for a in np.linspace(math.pi / 8, 2 * math.pi + math.pi / 8, 8, endpoint=False)], hz * 0.5, hz)
            me = bpy.data.meshes.new("_z"); bmo.to_mesh(me); bmo.free(); me.transform(__import__("mathutils").Matrix.Translation((xc_cr, yc_cr, zs))); b.from_mesh(me); bpy.data.meshes.remove(me)
        parte("croce_zoccolo", unito(zoccolo), 0.007, "pietra", base_c, ex_p, smusso=0.012, spigoli=0.008)
        zf = zs + hz; Hf = HC - (zf - z0) - 0.45
        if croce_s == "solo_zoccolo_e_moncone":       # fusto spezzato a 0,4-0,9 m: frattura irregolare (HE 1014399)
            hm = float(rr.uniform(0.4, 0.9))
            def fr(P, N):
                top = P[:, 2] > zf + hm - 0.08; P[top, 2] = np.minimum(P[top, 2], zf + hm - 0.04 + 0.06 * rumore_valori(P[top], 12, 3, SEME + 3)); return P
            parte("croce_moncone", unito(lambda b: cil(b, (xc_cr, yc_cr, zf + hm / 2), 0.15, hm, lati=8, r2=0.14)), 0.005, "pietra", base_c, ex_p, locale=fr, spigoli=0.006)
            SEGNI["croce_abbattuta"] = True
        else:
            s0 = 0.28 * (HC / 4.9) ** 0.4
            parte("croce_fusto", unito(lambda b: cil(b, (xc_cr, yc_cr, zf + Hf / 2), s0 * 0.6, Hf, lati=8, r2=s0 * 0.42)), 0.005, "pietra", base_c, ex_p, smusso=0.0, spigoli=0.005)
            zt_ = zf + Hf
            def testa(b):   # capitello, croce con i bracci a giglio corto e il nodo al centro
                cil(b, (xc_cr, yc_cr, zt_ + 0.04), s0 * 0.42, 0.08, lati=8, r2=s0 * 0.55)
                cubo(b, (xc_cr, yc_cr, zt_ + 0.3), (0.14, 0.12, 0.5)); cubo(b, (xc_cr, yc_cr, zt_ + 0.3), (0.14, 0.62, 0.12))
                for (dy, dz) in ((0.31, 0), (-0.31, 0), (0, 0.25)): sfera(b, (xc_cr, yc_cr + dy, zt_ + 0.3 + dz), 0.075, sc=(0.9, 1, 1))
                sfera(b, (xc_cr, yc_cr, zt_ + 0.3), 0.09, sc=(1.1, 1, 1))
            parte("croce_testa", unito(testa), 0.004, "pietra", base_c, ex_p, smusso=0.0, spigoli=0.004)
    # ================================================================ recinto
    recinto_stato = "non si applica"
    if recinto != "nessuno":         # il recinto viene da recinzione.py (thread delle recinzioni), «cosa_chiude»: cimitero_o_chiesa
        tmp = os.path.join(OUT, "_recinto"); os.makedirs(tmp, exist_ok=True)
        sc_r = {"tipo": {"muretto_a_secco": "muretto_a_secco", "siepe": "siepe_viva"}[recinto], "andamento": "dritto", "cosa_chiude": "cimitero_o_chiesa",
                "aperture": "nessuna", "lungo": "erba_alta" if erba == "alta_incolta" else "sentiero", "stato": "stato." + ("vecchio" if ETA > 0.6 else "usato")}
        try:
            subprocess.run([sys.executable, os.path.join(QUI, "recinzione.py"), str(SEME + 31), tmp], env={**os.environ, "SCHEDE": json.dumps(sc_r)}, check=True, timeout=900, capture_output=True)
            with bpy.data.libraries.load(os.path.join(tmp, "recinzione.blend")) as (src, dst): dst.objects = [n for n in src.objects if n not in ("suolo", "carte prato", "erba")]
            for o in dst.objects:
                if o is None: continue
                bpy.context.scene.collection.objects.link(o); o.location = (0.0, D / 2 - 0.35, quota(0.0, D / 2 - 0.35) - 0.02)
                o.name = ("piante_" if o.name.startswith("carte") else "recinto_") + o.name.replace(" ", "_")
            recinto_stato = "costruito (da recinzione.py)"
        except Exception as e:
            recinto_stato = f"non costruito ({type(e).__name__})"
    # ================================================================ tasso (da conifera.py, se c'è)
    tasso_stato = "non si applica"
    if albero == "tasso":
        cf = os.path.join(QUI, "conifera.py"); tasso_stato = "non ancora nel motore (manca codice/conifera.py)"
        if os.path.exists(cf):
            tmp = os.path.join(OUT, "_tasso"); os.makedirs(tmp, exist_ok=True)
            try:
                subprocess.run([sys.executable, cf, str(SEME), tmp], env={**os.environ, "SCHEDE": json.dumps({"specie": "tasso"})}, check=True, timeout=900, capture_output=True)
                with bpy.data.libraries.load(os.path.join(tmp, "conifera.blend")) as (src, dst): dst.objects = list(src.objects)
                for o in dst.objects:
                    if o is None: continue
                    bpy.context.scene.collection.objects.link(o); o.location = (o.location[0] - 3.4, o.location[1] + 2.4, o.location[2] + quota(-3.4, 2.4))
                    o.name = "piante_tasso_" + o.name
                tasso_stato = "costruito"
            except Exception as e:
                tasso_stato = f"non costruito ({type(e).__name__})"

    PL.materiali_finali()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, PEZZO + ".blend"))
    G_ = REG["variabili"]["gruppi"]
    simboli = sorted({t.get("simbolo") for t in TOMBE if t.get("simbolo")})
    valori = {"disposizione": disposizione, "segnacoli": segnacoli, "croce_del_sagrato": croce_s, "croce_incisa": croce_inc, "simbolo": simboli or "solo_croce",
              "fossa": fossa, "offerte": offerte, "recinto": recinto, "erba": erba, "albero": albero, "pietra": pietra, "legno": legno_id}
    def stato(k):
        if k == "albero": return tasso_stato if albero == "tasso" else "costruito"
        if k == "recinto": return recinto_stato if recinto != "nessuno" else "costruito"
        if k in ("croce_incisa", "simbolo") and not any(t["segno"] == "lastre_con_croce" for t in TOMBE): return "non si applica"
        return "costruito"
    R.registro["variabili"] = {k: {"variabile": G_[k], "valore": v, "stato": stato(k), "valori_non_costruibili": []} for k, v in valori.items()}
    R.registro["scelte"].update({k: v for k, v in valori.items()}); R.registro["misure"].update(misure); R.registro["segni"].update(SEGNI)
    t_ = lambda s: (s if isinstance(s, str) else ", ".join(s)).replace("_", " ")
    conta = {}
    for t in TOMBE: conta[t["segno"]] = conta.get(t["segno"], 0) + 1
    righe = [f"{len(TOMBE)} tombe {t_(disposizione)} · prevale: {t_(segnacoli)}", ", ".join(f"{v} {t_(k)}" for k, v in conta.items()),
             f"croce del sagrato: {t_(croce_s)} · recinto: {t_(recinto)} · erba {t_(erba)}" + (" · tasso" if albero == "tasso" else ""),
             ", ".join(x for x in (f"{SEGNI['lastre_rotte']} lastre rotte" if SEGNI["lastre_rotte"] else "", f"{SEGNI['croci_storte']} croci storte" if SEGNI["croci_storte"] else "",
                                   t_(offerte) if offerte != "niente" else "", "simboli: " + t_(simboli) if simboli else "") if x)]
    json.dump({"seme": SEME, "tipo": segnacoli, "regole": R.registro, "avvisi": list(R.avvisi), "righe_pezzo": righe, "ingombro_m": [W, D, 5.0 if croce_s == "croce_di_pietra_su_gradini" else 1.6],
               "difetti": LG.DIFETTI, "agganci": {"origine": "centro del tratto di sagrato a terra; est = +X", "lato_chiesa": "nord (+Y): il recinto sta a nord, la chiesa va oltre", "tombe": len(TOMBE)}},
              open(os.path.join(OUT, PEZZO + ".json"), "w"), indent=1, ensure_ascii=False, default=float)
    print("CIMITERO OK", disposizione, segnacoli, croce_s, fossa, recinto, erba, albero, conta)
