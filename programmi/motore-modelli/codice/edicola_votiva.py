# Edicola votiva ai crocicchi e ai bordi dei campi (G4 luoghi sacri, villaggio medievale, 25/12).
# Uso a sé:  python3 edicola_votiva.py SEME CARTELLA   (SCHEDE='{"tipo":"pilone_in_muratura","dentro":"statuetta"}')
#   -> CARTELLA/edicola_votiva.blend + .json (scelte, misure, variabili con stato, segni, righe, agganci)
# Struttura minima: un sostegno (pilastro di pietra, pilone in muratura o palo), una nicchia aperta verso la strada (-Y)
# con dentro l'immagine sacra, una copertura (cappello di pietra, tettuccio a falde, croce), le offerte e il terreno attorno.
# Casi reali: Bildstöcke di Vienna (pilastri quadri, ottagoni e tondi, cassetta di legno su palo, pilastro di 3 m),
# pilone di Bricherasio ICCD14187474 (pianta quadra, intonaco, nicchia ad arco con la statua, nicchie laterali affrescate,
# tetto a quattro falde di lastre con la piramide, croce di ferro), Bildstock di arenaria KuLaDig KLD-271227 (basamento,
# fusto con l'iscrizione, tabernacolo con la nicchia dipinta, croce in cima). Danni: intonaco caduto a placche, affreschi
# consumati, croce spezzata col perno, palo marcito.
# Coordinate: la nicchia guarda -Y (la strada), terreno a z = 0.
import math, os, sys, json, subprocess
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
QUI = os.path.dirname(os.path.abspath(__file__))

if __name__ == "__main__":
    import bpy, bmesh, mathutils
    bpy.ops.wm.read_factory_settings(use_empty=True)
    import legno as LG
    from legno import smooth, mescola, lin
    import pietra_lavorata as PL
    from pietra_lavorata import parte, cubo, sfera, cil, tornio, unito, rumore_valori
    from porta import _variabile
    from schede import RegoleSchede, fattore_sposta
    from regole import RICERCA, CARTELLA_REGOLE
    PEZZO = "edicola_votiva"
    SEME, OUT = int(sys.argv[-2]), sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
    _sc = json.loads(os.environ.get("SCHEDE", "{}") or "{}")
    R = RegoleSchede(PEZZO, SEME, lusso=_sc.get("lusso"))
    SC = {**R._scelte, **{k: v for k, v in _sc.items() if k != "lusso"}}
    REG = json.load(open(os.path.join(CARTELLA_REGOLE, PEZZO + ".json"), encoding="utf-8")); TIN = REG["tinte"]
    sv = json.load(open(os.path.join(RICERCA, "schede-variabili", PEZZO + ".json"), encoding="utf-8")); CM = sv.get("caso_medio", "")
    contesto = {"V-LUS": R.scale.get("V-LUS"), "V-REG": "centro_europea", "V-EPO": "basso_medioevo", "V-INS": "villaggio"}
    STATO = (R.usate.get("stato") or {}).get("id", "stato.usato").split(".")[-1]
    if "stato" in SC: STATO = str(SC["stato"]).split(".")[-1]
    ETA = R.cursori.get("eta", 1.0) * {"nuovo": 0.15, "usato": 0.55, "vecchio": 0.9, "in_rovina": 1.0}.get(STATO, 0.55)

    def freq(sez, vid):
        v = _variabile(sv, sez, vid); out = {}
        for x in v["valori"]:
            f = x.get("frequenza", 0.0)
            for cod, fatt in (x.get("sposta") or {}).items():
                if contesto.get(cod): f *= fattore_sposta(cod, fatt, contesto[cod], CM)
            out[x["id"]] = f
        return out
    def estrai(nome, sez, vid, ammessi=None):
        if nome in SC: return SC[nome]
        fq = freq(sez, vid); ids = [k for k in fq if ammessi is None or k in ammessi] or list(ammessi or fq)
        p = np.array([max(fq.get(k, 0.0), 1e-6) for k in ids]); return ids[int(R.caso(nome).choice(len(ids), p=p / p.sum()))]
    def molti(nome, sez, vid):
        if nome in SC: return SC[nome] if isinstance(SC[nome], list) else [SC[nome]]
        return [k for k, f in freq(sez, vid).items() if R.caso(nome + k).random() < f]
    def misura(vid):
        m = next(x for x in sv["sezioni"]["misure"] if x["id"] == vid); lo, hi = m["campo"]
        return float(np.clip(R.caso("m_" + vid).normal(m["moda"], (hi - lo) / 5), lo, hi))

    # ================================================================ scelte e coerenze
    tipo = estrai("tipo", "forma_base", "tipo"); dove = estrai("dove", "forma_base", "dove")
    fusto = estrai("fusto", "struttura", "fusto"); nicchia = estrai("nicchia", "struttura", "nicchia")
    sopra = estrai("sopra", "struttura", "sopra", ammessi=("tettuccio_a_falde", "croce_di_ferro") if tipo == "pilone_in_muratura" else None)
    if tipo == "pilone_in_muratura" and sopra == "cappello_di_pietra_con_croce": sopra = "tettuccio_a_falde"
    if tipo == "cassetta_di_legno_su_palo": fusto, nicchia, sopra = "quadro_smussato", "quadra", "tettuccio_a_falde"     # coerenza legno_semplice
    dentro = estrai("dentro", "sopra_addosso", "dentro"); offerte = molti("offerte", "sopra_addosso", "offerte")
    attorno = estrai("attorno", "attorno", "attorno"); pietra = estrai("pietra", "materiali_finitura_decoro", "pietra")
    legno_id = estrai("legno", "materiali_finitura_decoro", "legno")
    LG.imposta(SEME, R.cursori, PL.materiale("legno-" + {"pino_o_abete": "pino"}.get(legno_id, legno_id)))
    PI = PL.materiale(PL.PIETRE[pietra]); base_c, ex_p0 = PL.pittura_pietra(PI, SEME + 5)
    LICH = lin(np.array(TIN["lichene"])); MUSCHIO = lin(np.array(TIN["muschio"])); INT = lin(np.array(TIN["intonaco"]))
    def ex_p(P, N, c):          # pietra all'aperto: licheni sulle facce in alto, muschio e schizzi di terra al piede
        c = ex_p0(P, N, c)
        li = smooth(0.6, 0.86, rumore_valori(P, 14, 3, SEME + 41)) * smooth(0.0, 0.6, N[:, 2] + 0.3) * ETA
        c = mescola(c, li, LICH, 0.7)
        return mescola(c, smooth(0.25, 0.0, P[:, 2]) * smooth(-0.2, 0.6, rumore_valori(P, 8, 2, SEME + 42)) * (0.3 + ETA), MUSCHIO, 0.7)
    rr = R.caso("dettagli"); rt = np.random.default_rng(SEME + 7)
    SEGNI = {"intonaco_caduto": False, "affresco_sbiadito": False, "croce_mancante": False, "palo_marcito": False}
    misure = {}

    # ================================================================ nicchia: corpo pieno con la cavità aperta verso -Y
    def arco_z(x, w, forma):
        """Quota (sopra l'imposta) dell'intradosso della nicchia in x (|x| <= w/2)."""
        if forma == "ad_arco": return np.sqrt(np.clip((w / 2) ** 2 - x ** 2, 0, None))
        if forma == "trilobata":
            out = np.zeros_like(x)
            for cx_, cz_, r_ in ((0.0, w * 0.17, w * 0.27), (-w * 0.25, 0.0, w * 0.25), (w * 0.25, 0.0, w * 0.25)):
                out = np.maximum(out, np.where(np.abs(x - cx_) < r_, cz_ + np.sqrt(np.clip(r_ ** 2 - (x - cx_) ** 2, 0, None)), 0))
            return out
        return np.zeros_like(x)
    def corpo_con_nicchia(b, cx, cy, z0, W, T, H, w, h, d, zn, forma):
        """Blocco W×T×H (base a z0) con la nicchia larga w, alta h (fino in cima all'arco), profonda d, a quota zn dal piede."""
        yf = cy - T / 2                                                                 # faccia davanti
        cubo(b, (cx, yf + d + (T - d) / 2, z0 + H / 2), (W, T - d, H))                 # parte dietro, piena
        sp = (W - w) / 2
        for s in (-1, 1): cubo(b, (cx + s * (w / 2 + sp / 2), yf + d / 2, z0 + H / 2), (sp, d, H))   # spalle
        cubo(b, (cx, yf + d / 2, z0 + zn / 2), (w + 0.002, d, zn))                     # davanzale
        zt = z0 + zn + h                                                                 # cima della cavità
        if zt < z0 + H: cubo(b, (cx, yf + d / 2, (zt + z0 + H) / 2), (w + 0.002, d, z0 + H - zt))
        if forma != "quadra":                                                           # riempimento sopra l'arco, a strisce
            alto = float(arco_z(np.array([0.0]), w, forma)[0]); zi = zt - alto            # imposta
            n = 30
            for k in range(n):
                x0 = -w / 2 + (k + 0.5) * w / n; za = zi + float(arco_z(np.array([x0]), w, forma)[0])
                if zt - za > 0.003: cubo(b, (cx + x0, yf + d / 2, (za + zt) / 2), (w / n * 1.08, d, zt - za))
        return yf + d                                                                   # quota y del fondo della nicchia

    def segmento(b, p0, p1, f, y, sp):
        """Listello fra due punti del piano XZ (cornice ad arco), largo f, sporgente sp davanti a y."""
        dx, dz = p1[0] - p0[0], p1[1] - p0[1]; L = math.hypot(dx, dz) + f * 0.35
        cubo(b, ((p0[0] + p1[0]) / 2, y - sp / 2, (p0[1] + p1[1]) / 2), (L, sp, f), rot=(0, -math.atan2(dz, dx), 0))
    def cornice_nicchia(b, cx, yf, zb, w, h, forma, f=0.045, sp=0.016):
        """Cornice in rilievo attorno alla bocca della nicchia: stipiti, arco (o architrave) e davanzale sporgente."""
        alto = float(arco_z(np.array([0.0]), w, forma)[0]); zi = zb + h - alto; W2 = w + f
        for s in (-1, 1): cubo(b, (cx + s * W2 / 2, yf - sp / 2, (zb + zi) / 2), (f, sp, zi - zb))
        cubo(b, (cx, yf - sp * 0.8, zb - f * 0.3), (W2 + f * 1.6, sp * 1.6, f * 0.7))                 # davanzale gocciolatoio
        if forma == "quadra": cubo(b, (cx, yf - sp / 2, zi + f / 2), (W2 + f, sp, f)); return
        xs = np.linspace(-W2 / 2, W2 / 2, 23); zs = zi + arco_z(xs * w / W2, w, forma) * W2 / w
        for i in range(len(xs) - 1): segmento(b, (cx + xs[i], zs[i]), (cx + xs[i + 1], zs[i + 1]), f, yf, sp)
        cubo(b, (cx, yf - sp / 2, zs.max() + f * 0.55), (f * 0.9, sp * 1.3, f * 1.3))                  # chiave

    # ================================================================ immagine sacra dentro la nicchia
    AZ = lin(np.array(TIN["azzurro_manto"])); RO = lin(np.array(TIN["rosso_veste"])); ORO = lin(np.array(TIN["oro_aureola"])); CAR = lin(np.array(TIN["incarnato"]))
    def figura_dipinta(u, v, sbiad):
        """Colore di una figura dipinta (santo col manto e l'aureola) in coordinate normalizzate u (−1..1), v (0..1)."""
        c = np.tile(lin(np.array(TIN["fondo_affresco"])), (len(u), 1))
        manto = (np.abs(u) < 0.55 * (0.4 + v * 0.0 + (1 - v) * 0.7)) & (v < 0.72)
        veste = manto & (np.abs(u) < 0.18) & (v < 0.6)
        testa = np.hypot(u / 0.9, (v - 0.8) / 0.75) < 0.12
        aur = (np.hypot(u / 0.9, (v - 0.8) / 0.75) < 0.21) & ~testa
        c[manto] = AZ; c[veste] = RO; c[aur] = ORO; c[testa] = CAR
        bordo = (np.abs(np.abs(u) - 0.93) < 0.04) | (np.abs(v - 0.03) < 0.02) | (np.abs(v - 0.97) < 0.02)
        c[bordo] = RO * 0.8
        return mescola(c, sbiad, INT, 0.85)
    def dentro_nicchia(cx, yb, zb, w, h, scala_):
        """Mette nella nicchia (fondo a y = yb, piano a z = zb, larga w, alta h) l'immagine scelta."""
        if dentro == "statuetta":     # Madonna col manto azzurro: solido di rotazione, testa, aureola (Bricherasio: statua nella nicchia ad arco)
            hs = min(h * 0.72, 0.9 * scala_); yc = yb - min(0.09, 0.4 * hs)
            prof = [(0, 0.0), (0.0, 0.2), (0.04, 0.21), (0.3, 0.17), (0.62, 0.13), (0.72, 0.12), (0.78, 0.1), (0.8, 0.06), (0.82, 0.0)]
            parte("statua_manto", unito(lambda b: tornio(b, [(z * hs, r * hs) for z, r in prof], (cx, yc, zb + 0.005), lati=28)), 0.003, "dipinto", AZ,
                  lambda P, N, c: mescola(np.where((np.abs(P[:, 0] - cx) < 0.05 * hs)[:, None] & (P[:, 1] < yc)[:, None], RO, c), smooth(0.4, 1.0, rumore_valori(P, 30, 2, SEME + 3)) * ETA * 0.6, INT, 0.6))
            parte("statua_testa", unito(lambda b: sfera(b, (cx, yc - 0.01 * hs, zb + 0.9 * hs), 0.075 * hs, sc=(0.9, 0.95, 1.1))), 0.002, "dipinto", CAR, None)
            parte("statua_mani", unito(lambda b: sfera(b, (cx - 0.035 * hs, yc - 0.13 * hs, zb + 0.6 * hs), 0.028 * hs), lambda b: sfera(b, (cx + 0.035 * hs, yc - 0.13 * hs, zb + 0.6 * hs), 0.028 * hs)), 0.002, "dipinto", CAR, None)
            parte("statua_aureola", unito(lambda b: cil(b, (cx, yc + 0.06 * hs, zb + 0.92 * hs), 0.13 * hs, 0.006, rot=(math.pi / 2, 0, 0), lati=32)), 0.002, "oro", ORO, None)
        elif dentro == "immagine_dipinta":   # tavola o intonaco dipinto sul fondo della nicchia
            sb = (0.25 + 0.6 * ETA) * (1.0 if SEGNI["affresco_sbiadito"] else 0.4)
            def pit(P, N, c):
                u = (P[:, 0] - cx) / (w * 0.45); v = (P[:, 2] - zb) / (h * 0.92)
                s_ = np.clip(sb * (0.6 + 0.6 * rumore_valori(P * np.array([1, 1, 0.2]), 25, 2, SEME + 9)), 0, 1)   # la pioggia lava a righe verticali
                return figura_dipinta(u, v, s_)
            parte("immagine", unito(lambda b: cubo(b, (cx, yb - 0.004, zb + h * 0.46), (w * 0.9, 0.008, h * 0.9))), 0.003, "dipinto", INT, pit)
        else:                               # croce col Cristo, di legno dipinto
            hc = min(h * 0.82, 0.8 * scala_); yc = yb - 0.03; s_ = max(0.022, hc * 0.05)
            parte("crocifisso_croce", unito(lambda b: cubo(b, (cx, yc, zb + hc / 2), (s_, s_ * 0.7, hc)), lambda b: cubo(b, (cx, yc, zb + hc * 0.74), (hc * 0.55, s_ * 0.7, s_))), 0.003, "legno",
                  extra=lambda P, N, c: c * 0.55, smusso=0.002)
            k_ = hc / 0.8
            def cristo(b):
                yy = yc - s_ * 0.5
                cubo(b, (cx, yy, zb + hc * 0.6), (0.06 * k_, 0.03 * k_, 0.17 * k_))                     # busto
                sfera(b, (cx + 0.01 * k_, yy - 0.005, zb + hc * 0.71), 0.028 * k_)                         # testa reclinata
                for s2 in (-1, 1): cubo(b, (cx + s2 * 0.11 * k_, yy, zb + hc * 0.735), (0.17 * k_, 0.022 * k_, 0.024 * k_), rot=(0, s2 * 0.12, 0))   # braccia
                cubo(b, (cx, yy, zb + hc * 0.37), (0.05 * k_, 0.03 * k_, 0.28 * k_))                      # gambe unite
                cubo(b, (cx, yy - 0.004, zb + hc * 0.5), (0.065 * k_, 0.034 * k_, 0.04 * k_))             # perizoma
            parte("crocifisso_cristo", unito(cristo), 0.0018, "dipinto", CAR,
                  lambda P, N, c: np.where((np.abs(P[:, 2] - (zb + hc * 0.5)) < 0.022 * k_)[:, None], lin(np.array([0.85, 0.83, 0.78])), c))

    # ================================================================ offerte
    def offerte_su(cx, y0, zb, w):
        """Offerte sul davanzale (y0 = filo davanti) e appese ai lati della nicchia."""
        posti = list(np.linspace(-w * 0.32, w * 0.32, max(2, len(offerte))))
        for k, of in enumerate(offerte):
            xo = cx + posti[k % len(posti)]
            if of == "fiori":
                yo = y0 + 0.06
                parte("fiori_vaso", unito(lambda b: tornio(b, [(0, 0.0), (0, 0.035), (0.02, 0.042), (0.07, 0.036), (0.1, 0.025), (0.11, 0.03), (0.115, 0.0)], (xo, yo, zb), lati=20)), 0.002, "dipinto",
                      lin(np.array([0.62, 0.36, 0.22])), None)
                def steli(b):
                    for i in range(9): a_ = i * 0.7; cil(b, (xo + 0.03 * math.cos(a_), yo + 0.03 * math.sin(a_), zb + 0.17), 0.0025, 0.16, rot=(0.25 * math.sin(a_), 0.25 * math.cos(a_), 0), lati=5)
                parte("fiori_steli", unito(steli), 0.0016, "tessuto", lin(np.array([0.25, 0.4, 0.15])), None)
                parte("fiori_corolle", unito(*[lambda b, i=i: sfera(b, (xo + 0.065 * math.cos(i * 0.7), yo + 0.065 * math.sin(i * 0.7), zb + 0.25 + 0.01 * (i % 3)), 0.016) for i in range(9)]), 0.002, "tessuto",
                      lin(np.array([0.9, 0.82, 0.3])), lambda P, N, c: np.where((rumore_valori(P, 30, 1, 3) > 0)[:, None], lin(np.array([0.72, 0.22, 0.45])), c))
            elif of == "lume":
                yo = y0 + 0.07
                parte("lume", unito(lambda b: cil(b, (xo, yo, zb + 0.07), 0.04, 0.12, lati=6), lambda b: cil(b, (xo, yo, zb + 0.15), 0.045, 0.04, lati=6, r2=0.008)), 0.002, "ferro", lin(np.array([0.16, 0.15, 0.14])), None)
                parte("lume_candela", unito(lambda b: cil(b, (xo, yo, zb + 0.05), 0.012, 0.08, lati=10)), 0.0014, "cera", lin(np.array([0.92, 0.86, 0.68])), None)
            elif of == "ex_voto":     # tavolette e cuori di cera appesi a chiodi accanto alla nicchia
                for j in range(3):
                    xj = cx + (w / 2 + 0.04 + 0.05 * j) * (1 if j % 2 else -1); zj = zb + 0.15 + 0.1 * j
                    parte(f"ex_voto_{j + 1}", unito(lambda b, xj=xj, zj=zj: cubo(b, (xj, y0 - 0.006, zj), (0.07, 0.008, 0.09))), 0.002, "dipinto",
                          lin(np.array([0.78, 0.7, 0.5])), lambda P, N, c, zj=zj: np.where((np.abs(P[:, 2] - zj) < 0.02)[:, None], RO, c) * (1 - 0.3 * ETA))
            elif of == "rosario_appeso":   # corona di grani appesa a un chiodo sulla spalla della nicchia
                xr = cx + w / 2 + 0.03; zr = zb + h_n * 0.75
                def grani(b):
                    for i in range(34):
                        t_ = i / 33; xx = xr + 0.05 * math.sin(t_ * math.pi * 2) * 0.5; zz = zr - 0.16 * math.sin(t_ * math.pi)
                        sfera(b, (xx, y0 - 0.012, zz), 0.0065, sud=1)
                    cubo(b, (xr, y0 - 0.012, zr - 0.22), (0.008, 0.006, 0.05)); cubo(b, (xr, y0 - 0.012, zr - 0.21), (0.03, 0.006, 0.008))
                parte("rosario", unito(grani), 0.0015, "legno", extra=lambda P, N, c: c * 0.45)

    # ================================================================ tipi
    ingombro_h = 0.0; agg = {}
    if tipo == "pilastro_di_pietra_a_tabernacolo":
        HT = misura("alto_pietra"); FL = misura("fusto_lato")
        zb1 = 0.22; zb2 = zb1 + 0.16                                                     # basamento a due gradoni
        WT = FL * 2.0; TT = FL * 1.7; HTb = WT * 1.25                                   # tabernacolo
        zf1 = HT - HTb - (0.35 if sopra != "croce_di_ferro" else 0.1)                  # cima del fusto
        misure.update({"alto": round(HT, 2), "fusto_lato": round(FL, 3), "tabernacolo": [round(WT, 2), round(TT, 2), round(HTb, 2)]})
        parte("basamento", unito(lambda b: cubo(b, (0, 0, zb1 / 2 - 0.1), (FL * 2.6, FL * 2.6, zb1 + 0.2)), lambda b: cubo(b, (0, 0, (zb1 + zb2) / 2), (FL * 1.8, FL * 1.8, zb2 - zb1))),
              0.006, "pietra", base_c, ex_p, smusso=0.012, spigoli=0.01)
        def fusto_b(b):
            hf = zf1 - zb2
            if fusto == "ottagono": cil(b, (0, 0, zb2 + hf / 2), FL * 0.54, hf, lati=8)
            elif fusto == "tondo": cil(b, (0, 0, zb2 + hf / 2), FL * 0.5, hf, lati=28)
            else: cubo(b, (0, 0, zb2 + hf / 2), (FL, FL, hf))
            cil(b, (0, 0, zb2 + 0.04), FL * 0.72, 0.08, lati=4 if fusto == "quadro_smussato" else 16, rot=(0, 0, math.pi / 4))     # base modanata
            cubo(b, (0, 0, zf1 - 0.04), (FL * 1.35, FL * 1.35, 0.08))                                                                # capitello
        def iscrizione(P, N):   # lettere consumate sul fusto, faccia davanti (KuLaDig: iscrizione dei donatori sul fusto)
            fr = (P[:, 1] < -FL * 0.45) & (P[:, 2] > zb2 + 0.3) & (P[:, 2] < zb2 + 0.75) & (np.abs(P[:, 0]) < FL * 0.38)
            righe_ = (np.abs(((P[:, 2] - zb2 - 0.3) % 0.09) - 0.045) < 0.017)
            lett = (rumore_valori(P * np.array([1, 1, 0.3]), 120, 1, SEME + 77) > -0.1)
            P[fr & righe_ & lett, 1] += 0.004 * (1 - 0.6 * ETA); return P
        parte("fusto", unito(fusto_b), 0.005, "pietra", base_c, ex_p, smusso=0.01 if fusto == "quadro_smussato" else 0.0, spigoli=0.007, locale=iscrizione, liscio=1)
        w_n = WT * 0.62; h_n = HTb * 0.66; d_n = TT * 0.5; zn = HTb * 0.16
        yb = [None]
        def tab(b):
            yb[0] = corpo_con_nicchia(b, 0, 0, zf1, WT, TT, HTb, w_n, h_n, d_n, zn, nicchia)
            cubo(b, (0, 0, zf1 + 0.035), (WT + 0.07, TT + 0.07, 0.07))                                   # lastra di base sporgente
            cubo(b, (0, 0, zf1 + HTb - 0.045), (WT + 0.06, TT + 0.06, 0.09))                             # cornice sotto il cappello
            cubo(b, (0, 0, zf1 + HTb - 0.11), (WT + 0.025, TT + 0.025, 0.035))                           # listello della cornice
            cornice_nicchia(b, 0, -TT / 2, zf1 + zn, w_n, h_n, nicchia)
        parte("tabernacolo", unito(tab), 0.004, "pietra", base_c, ex_p, smusso=0.006, spigoli=0.006, liscio=1)
        zt = zf1 + HTb
        if sopra == "cappello_di_pietra_con_croce":
            parte("cappello", unito(lambda b: cil(b, (0, 0, zt + 0.16), WT * 0.85, 0.32, lati=4, r2=0.03, rot=(0, 0, math.pi / 4)), lambda b: cubo(b, (0, 0, zt + 0.02), (WT * 1.15, TT * 1.15, 0.05))),
                  0.005, "pietra", base_c, ex_p, smusso=0.006, spigoli=0.006)
            if ETA > 0.5 and rt.random() < REG["segni"]["croce_mancante"]["probabilita"] * 2 * ETA:     # croce spezzata: moncone e perno di ferro
                SEGNI["croce_mancante"] = True
                def rotta(P, N):
                    top = P[:, 2] > zt + 0.39; P[top, 2] = np.minimum(P[top, 2], zt + 0.38 + 0.03 * rumore_valori(P[top], 30, 2, SEME + 4)); return P
                parte("croce_moncone", unito(lambda b: cubo(b, (0, 0, zt + 0.36), (0.07, 0.06, 0.1))), 0.003, "pietra", base_c, ex_p, locale=rotta, spigoli=0.004)
                parte("croce_perno", unito(lambda b: cil(b, (0, 0, zt + 0.44), 0.008, 0.08, lati=8)), 0.0015, "ferro", lin(np.array([0.3, 0.17, 0.08])), None)
            else:
                parte("croce", unito(lambda b: cubo(b, (0, 0, zt + 0.52), (0.07, 0.06, 0.38)), lambda b: cubo(b, (0, 0, zt + 0.6), (0.26, 0.06, 0.07))), 0.003, "pietra", base_c, ex_p, smusso=0.004, spigoli=0.004)
            ingombro_h = zt + 0.72
        elif sopra == "tettuccio_a_falde":
            def falde(b):
                for s in (-1, 1): cubo(b, (s * WT * 0.33, 0, zt + 0.12), (WT * 0.75, TT * 1.35, 0.05), rot=(0, s * 0.62, 0))
                cubo(b, (0, 0, zt + 0.05), (WT * 1.0, TT * 1.05, 0.1))
            parte("tettuccio", unito(falde), 0.004, "pietra", base_c, ex_p, smusso=0.006, spigoli=0.008)
            ingombro_h = zt + 0.32
        else:
            parte("croce_ferro", unito(lambda b: cil(b, (0, 0, zt + 0.25), 0.009, 0.5, lati=6), lambda b: cil(b, (0, 0, zt + 0.37), 0.009, 0.28, lati=6, rot=(0, math.pi / 2, 0)),
                                       lambda b: cubo(b, (0, 0, zt + 0.03), (WT * 1.08, TT * 1.08, 0.06))), 0.002, "ferro", lin(np.array([0.13, 0.12, 0.11])),
                  PL.pittura_metallo(lin(np.array([0.13, 0.12, 0.11])), SEME, patina=lin(np.array([0.42, 0.22, 0.1])))[1])
            ingombro_h = zt + 0.52
        zfondo = zf1 + zn; dentro_nicchia(0, yb[0], zfondo, w_n, h_n, 0.45); offerte_su(0, -TT / 2, zfondo, w_n)
        agg = {"nicchia_m": [round(w_n, 2), round(h_n, 2)], "fronte_y_m": round(-TT / 2, 3)}

    elif tipo == "pilone_in_muratura":
        LP = misura("pilone_lato"); HP = misura("pilone_alto")
        misure.update({"lato": round(LP, 2), "alto": round(HP, 2)})
        w_n = LP * 0.5; h_n = HP * 0.42; d_n = LP * 0.35; zn = HP * 0.36
        caduto = ETA > 0.35 and rt.random() < REG["segni"]["intonaco_caduto"]["probabilita"] * ETA * 1.3; SEGNI["intonaco_caduto"] = bool(caduto)
        SEGNI["affresco_sbiadito"] = bool(ETA > 0.3 and rt.random() < REG["segni"]["affresco_sbiadito"]["probabilita"])
        PI_t = lin(np.array(PI["tinte"][0] if isinstance(PI.get("tinte"), list) else [0.5, 0.47, 0.42]))
        def placca(P):     # dove l'intonaco è caduto: dal basso, dagli spigoli, a placche dal bordo netto
            if not caduto: return np.zeros(len(P))
            sp_ = np.maximum(smooth(LP * 0.36, LP * 0.5, np.abs(P[:, 0])), smooth(LP * 0.36, LP * 0.5, np.abs(P[:, 1])))
            q = rumore_valori(P, 2.2, 3, SEME + 61) + 0.9 * smooth(0.9, 0.0, P[:, 2]) + 0.5 * sp_ - 1.05 + 0.6 * ETA
            return (q > 0.45).astype(float)
        def pietrame(P):
            """Muratura di pietrame a corsi irregolari (sotto l'intonaco): celle di Voronoi su (lungo la faccia, quota),
            pietre 18-30 × 10-16 cm. Restituisce (distanza dal giunto in m, numero della pietra)."""
            u = np.where(np.abs(P[:, 0]) > np.abs(P[:, 1]) * 1.0001, P[:, 1] + np.sign(P[:, 0]) * 7.3, P[:, 0] + np.sign(P[:, 1]) * 3.1)
            cu, cz = 0.24, 0.13; gu, gz = u / cu, P[:, 2] / cz
            iu0, iz0 = np.floor(gu).astype(int), np.floor(gz).astype(int)
            d1 = np.full(len(P), 9.0); d2 = np.full(len(P), 9.0); idc = np.zeros(len(P), np.int64)
            for du in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    iu, iz = iu0 + du, iz0 + dz; h = (iu * 73856093 ^ iz * 19349663 ^ SEME * 83492791) & 0xffffff
                    ju = (h % 997) / 997.0 * 0.8 + 0.1; jz = ((h // 997) % 991) / 991.0 * 0.6 + 0.2
                    d = np.hypot((gu - iu - ju) * cu, (gz - iz - jz) * cz)
                    nuovo_ = d < d1; d2 = np.where(nuovo_, d1, np.minimum(d2, d)); idc = np.where(nuovo_, h, idc); d1 = np.minimum(d1, d)
            return (d2 - d1) * 0.5, idc
        def scrostato(P, N):
            m = placca(P) > 0.5; fac = np.abs(N[:, 2]) < 0.6; mm = m & fac
            g, _ = pietrame(P[mm]); inc = 0.016 + 0.012 * smooth(0.02, 0.0, g)        # sotto lo strato d'intonaco (1,6 cm) i giunti di malta più dentro
            P[mm] -= N[mm] * inc[:, None]; return P
        def pit_int(P, N, c):
            m = placca(P)
            g, idc = pietrame(P); tono = 0.72 + 0.5 * ((idc % 101) / 101.0)
            sasso = PI_t * tono[:, None] * (0.92 + 0.12 * rumore_valori(P, 25, 2, SEME + 66))[:, None]
            sasso = mescola(sasso, smooth(0.018, 0.006, g), lin(np.array([0.62, 0.6, 0.55])), 0.9)          # malta nei giunti
            orlo = smooth(0.0, 1.0, m) * 0                                                                      # (spessore al bordo: lo fa la geometria)
            c = INT * (0.9 + 0.1 * rumore_valori(P, 6, 2, SEME + 64))[:, None]
            c = mescola(c, smooth(0.9, 0.0, P[:, 2]) * (0.3 + 0.6 * ETA), lin(np.array(TIN["intonaco_sporco"])), 0.8)                  # schizzi di terra al piede
            c = mescola(c, smooth(0.5, 0.9, rumore_valori(P * np.array([1, 1, 0.15]), 18, 2, SEME + 65)) * ETA * 0.6, lin(np.array([0.4, 0.4, 0.36])), 0.5)   # colature di pioggia
            return c * (1 - m[:, None]) + sasso * m[:, None]
        yb = [None]
        def corpo(b):
            yb[0] = corpo_con_nicchia(b, 0, 0, -0.1, LP, LP, HP + 0.1, w_n, h_n, d_n, zn + 0.1, nicchia)
            cornice_nicchia(b, 0, -LP / 2, zn, w_n, h_n, nicchia, f=0.07, sp=0.02)
            cubo(b, (0, 0, 0.12), (LP * 1.12, LP * 1.12, 0.36))                                          # zoccolo più largo
            cubo(b, (0, 0, HP - 0.04), (LP * 1.1, LP * 1.1, 0.08))                                        # cornice sotto il tetto
        parte("pilone", unito(corpo), 0.006, "dipinto", INT, pit_int, locale=scrostato, smusso=0.01, spigoli=0.008)
        # nicchie laterali poco profonde con gli affreschi dei santi (Bricherasio, lati nord e sud)
        for s in (-1, 1):
            xs = s * (LP / 2 + 0.002)
            sb = (0.3 + 0.6 * ETA) if SEGNI["affresco_sbiadito"] else 0.15
            def pit_s(P, N, c, s=s, sb=sb):
                u = (P[:, 1]) / (LP * 0.2); v = (P[:, 2] - zn) / (h_n * 0.8)
                return figura_dipinta(u * s, v, np.clip(sb * (0.6 + 0.6 * rumore_valori(P * np.array([1, 1, 0.2]), 25, 2, SEME + 9 + s)), 0, 1))
            parte(f"affresco_{'est' if s > 0 else 'ovest'}", unito(lambda b, xs=xs: cubo(b, (xs - s * 0.012, 0, zn + h_n * 0.4), (0.012, LP * 0.42, h_n * 0.8))), 0.004, "dipinto", INT, pit_s)
        # tetto a quattro falde di lastre con la piramide in muratura sopra (Bricherasio), lastre a corsi sovrapposti
        R_t = LP * 0.5 + 0.2; ht = R_t * float(rt.uniform(0.55, 0.75)); zt = HP; pend = math.atan2(ht, R_t)
        def lastre(b):
            cubo(b, (0, 0, zt + 0.03), (2 * R_t - 0.1, 2 * R_t - 0.1, 0.06))                                    # piano d'appoggio
            for f in range(4):
                a = f * math.pi / 2; ca, sa = math.cos(a), math.sin(a)
                rad = R_t
                while rad > 0.12:                                                                               # corsi dalla gronda al colmo, sovrapposti
                    lung = float(rt.uniform(0.26, 0.36)); rc = rad - lung * 0.5 * math.cos(pend)
                    zz = zt + ht * (1 - rc / R_t) + 0.035; larg = 2 * rc
                    n_ = max(1, int(round(larg / float(rt.uniform(0.24, 0.34))))); x0 = -rc
                    for i in range(n_):
                        lw = larg / n_ * float(rt.uniform(0.95, 1.12)); u_ = x0 + (i + 0.5) * larg / n_ + float(rt.normal(0, 0.012))
                        px, py = u_ * (-sa) + rc * ca, u_ * ca + rc * sa
                        cubo(b, (px, py, zz), (lung, lw, 0.03 * float(rt.uniform(0.8, 1.4))), rot=(float(rt.normal(0, 0.03)), pend + float(rt.normal(0, 0.04)), a))
                    rad -= lung * 0.62
            for f in range(4):                                                                                  # displuvi: lastre a cavallo sugli spigoli
                a = f * math.pi / 2 + math.pi / 4; k_ = 7
                for i in range(k_):
                    t_ = (i + 0.5) / k_; r_ = R_t * math.sqrt(2) * (1 - t_)
                    cubo(b, (r_ * math.cos(a), r_ * math.sin(a), zt + ht * t_ + 0.07), (R_t * math.sqrt(2) / k_ * 1.15, 0.12, 0.04), rot=(0, math.atan2(ht, R_t * math.sqrt(2)), a))
            cil(b, (0, 0, zt + ht + 0.1), 0.12, 0.3, lati=4, r2=0.025, rot=(0, 0, math.pi / 4))                 # piramide di pietra in cima
        parte("tetto_lastre", unito(lastre), 0.005, "pietra", base_c, ex_p, smusso=0.004, spigoli=0.01, liscio=1)
        zc = zt + ht + 0.2
        if sopra == "croce_di_ferro" or rt.random() < 0.6:
            parte("croce_ferro", unito(lambda b: cil(b, (0, 0, zc + 0.25), 0.008, 0.5, lati=6), lambda b: cil(b, (0, 0, zc + 0.36), 0.008, 0.26, lati=6, rot=(0, math.pi / 2, 0))), 0.0018, "ferro",
                  lin(np.array([0.13, 0.12, 0.11])), PL.pittura_metallo(lin(np.array([0.13, 0.12, 0.11])), SEME, patina=lin(np.array([0.42, 0.22, 0.1])))[1])
        ingombro_h = zc + 0.5
        zfondo = zn; dentro_nicchia(0, yb[0], zfondo, w_n, h_n, 0.9); offerte_su(0, -LP / 2, zfondo, w_n)
        agg = {"nicchia_m": [round(w_n, 2), round(h_n, 2)], "fronte_y_m": round(-LP / 2, 3)}

    else:   # cassetta di legno su palo (Bildstock di legno: cassetta col tettuccio a capanna su un palo)
        HC = misura("cassetta_alta"); misure["alto"] = round(HC, 2)
        marcito = ETA > 0.4 and rt.random() < REG["segni"]["palo_marcito"]["probabilita"] * ETA * 1.4; SEGNI["palo_marcito"] = bool(marcito)
        ai = float(rt.uniform(0.07, 0.14)) * (1 if rt.random() < 0.5 else -1) if marcito else float(rt.normal(0, 0.015))
        WC, TC, HB = float(rt.uniform(0.46, 0.56)), float(rt.uniform(0.26, 0.32)), float(rt.uniform(0.56, 0.68)); zc0 = HC - HB - 0.1
        def posa(P, ai=ai):
            ca, sa = math.cos(ai), math.sin(ai); x_, z_ = P[:, 0] * ca - P[:, 2] * sa, P[:, 0] * sa + P[:, 2] * ca; P[:, 0], P[:, 2] = x_, z_; return P
        def pit_l(P, N, c):
            gq = 0.4 + 0.5 * ETA; c = c * 0.75 * (1 - gq) + lin(np.array([0.6, 0.58, 0.54])) * (0.85 + 0.2 * rumore_valori(P * np.array([1, 1, 0.1]), 40, 2, 3))[:, None] * gq
            return mescola(c, smooth(0.35, 0.0, P[:, 2]) * (0.5 + 0.5 * marcito), np.array([0.05, 0.045, 0.035]), 0.85)
        def rosa(P, N):
            if marcito:
                m = (P[:, 2] > -0.05) & (P[:, 2] < 0.18); k_ = 0.55 + 0.3 * rumore_valori(P[m], 35, 2, 4) + 0.4 * smooth(0.05, 0.18, P[m, 2])
                P[m, 0] *= np.clip(k_, 0.5, 1); P[m, 1] *= np.clip(k_ + 0.1, 0.55, 1)
            return P
        parte("palo", unito(lambda b: cubo(b, (0, 0, (zc0 - 0.5) / 2 + 0.0), (0.12, 0.12, zc0 + 0.5)), lambda b: cubo(b, (0, 0, zc0 - 0.12), (0.06, 0.34, 0.06)),
                            lambda b: cubo(b, (0, -0.1, zc0 - 0.06), (0.05, 0.05, 0.2), rot=(0.7, 0, 0))), 0.004, "legno", extra=pit_l, locale=rosa, posa=posa, smusso=0.004, spigoli=0.005)
        yb = [None]
        def cassa(b):
            yb[0] = corpo_con_nicchia(b, 0, 0, zc0, WC, TC, HB, WC - 0.05, HB - 0.06, TC - 0.03, 0.03, "quadra")
            for s in (-1, 1): cubo(b, (s * 0.14, 0, zc0 + HB + 0.1), (0.36, TC + 0.14, 0.022), rot=(0, s * 0.72, 0))   # tettuccio a capanna di tavole
            cubo(b, (0, -TC / 2 - 0.005, zc0 + HB + 0.02), (WC, 0.02, 0.05))
        parte("cassetta", unito(cassa), 0.003, "legno", extra=pit_l, posa=posa, smusso=0.003, spigoli=0.004)
        # scandole sul tettuccio (righe di scaglie sovrapposte)
        def scandole(b):
            for s in (-1, 1):
                for r_ in range(3):
                    for i in range(5):
                        x_ = s * (0.05 + r_ * 0.085); y_ = -TC / 2 - 0.06 + i * (TC + 0.12) / 5 + 0.02 + 0.01 * (r_ % 2)
                        cubo(b, (x_, y_, zc0 + HB + 0.165 - r_ * 0.062), (0.11, (TC + 0.12) / 5 * 0.95, 0.008), rot=(0, s * 0.72, 0))
        parte("cassetta_scandole", unito(scandole), 0.0025, "legno", extra=lambda P, N, c: pit_l(P, N, c) * 0.85, posa=posa, spigoli=0.003)
        ingombro_h = HC + 0.25
        # l'immagine dentro la cassetta (la si pende con lo stesso angolo: si fa diritta e poi si gira tutto quello che è dentro)
        n0 = len(LG.pezzi)
        dentro_nicchia(0, yb[0], zc0 + 0.03, WC - 0.05, HB - 0.06, 0.4); h_n = HB - 0.06; offerte_su(0, -TC / 2, zc0 + 0.03, WC - 0.05)
        for o in LG.pezzi[n0:]:
            o.matrix_world = mathutils.Matrix.Rotation(-ai, 4, "Y") @ o.matrix_world
        agg = {"nicchia_m": [round(WC - 0.05, 2), round(HB - 0.06, 2)], "fronte_y_m": round(-TC / 2, 3)}

    # ================================================================ attorno
    import importlib.util as _iu
    _sp = _iu.spec_from_file_location("forme_recinzione", os.path.join(QUI, "forme", "recinzione.py")); FR = _iu.module_from_spec(_sp); _sp.loader.exec_module(FR)
    RC = json.load(open(os.path.join(CARTELLA_REGOLE, "recinzione.json"), encoding="utf-8")); PR = RC["prato"]
    GX, GY = 2.2, 2.2
    D_ = 0.04; xs_ = np.arange(-GX, GX + D_ / 2, D_); ys_ = np.arange(-GY, GY + D_ / 2, D_); Xg, Yg = np.meshgrid(xs_, ys_, indexing="ij")
    Zg = 0.03 * np.sin(Xg * 1.1 + SEME) * np.cos(Yg * 0.8); nu_, nv_ = Xg.shape; idx = np.arange(nu_ * nv_).reshape(nu_, nv_)
    Fq = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4); Vt = np.stack([Xg, Yg, Zg - 0.01], -1).reshape(-1, 3)
    # terra calpestata davanti (chi si ferma a pregare) e la strada che passa a -Y (crocevia: due strade)
    strada = smooth(0.9, 0.5, np.abs(Yg + 1.55)) + (smooth(0.9, 0.5, np.abs(Xg - 1.55)) if dove == "crocevia" else 0)
    piede = smooth(0.75, 0.25, np.hypot(Xg, (Yg + 0.4) * 1.2))
    if dove == "bordo_del_campo":          # dietro, il campo arato: solchi ogni ~30 cm paralleli alla strada (zolle), oltre una proda d'erba
        campo = smooth(0.9, 1.3, Yg); Zg = Zg + campo * 0.045 * np.sin(Yg * 2 * math.pi / 0.3) ** 2 + campo * 0.012 * FR.rumore3(np.stack([Xg, Yg, Zg], -1).reshape(-1, 3), 9, 2, SEME + 5).reshape(Xg.shape)
        Vt = np.stack([Xg, Yg, Zg - 0.01], -1).reshape(-1, 3); strada = np.maximum(strada, campo * 1.2)
    nudo = np.clip(np.maximum(strada, piede * 0.85) * (0.8 + 0.25 * FR.rumore3(Vt, 2, 3, SEME).reshape(Xg.shape)), 0, 1)
    COL = lin(np.array(TIN["prato"])) * (1 - nudo[..., None]) + lin(np.array(TIN["terra"])) * nudo[..., None]
    COL = COL * (0.9 + 0.1 * FR.rumore3(Vt, 5, 3, SEME + 1).reshape(Xg.shape)[..., None])
    ms = FR.Maglia("suolo"); ms.aggiungi(Vt, Fq, COL.reshape(-1, 3)); ms.scrivi(FR.materiale_vertici("suolo", 0.95))
    gx, gy = np.meshgrid(np.arange(-GX + 0.08, GX - 0.08, PR["passo_m"]), np.arange(-GY + 0.08, GY - 0.08, PR["passo_m"]), indexing="ij")
    gx = (gx + rr.uniform(-0.45, 0.45, gx.shape) * PR["passo_m"]).ravel(); gy = (gy + rr.uniform(-0.45, 0.45, gy.shape) * PR["passo_m"]).ravel()
    ii = np.clip(((gx + GX) / D_).astype(int), 0, nu_ - 1); jj = np.clip(((gy + GY) / D_).astype(int), 0, nv_ - 1)
    ingombro_base = {"pilastro_di_pietra_a_tabernacolo": 0.5, "pilone_in_muratura": 0.8, "cassetta_di_legno_su_palo": 0.12}[tipo]
    ok = (rr.random(len(gx)) > nudo[ii, jj] * 1.2) & ((np.abs(gx) > ingombro_base) | (np.abs(gy) > ingombro_base))
    gx, gy = gx[ok], gy[ok]
    vic = smooth(0.4, 0.0, np.maximum(np.abs(gx), np.abs(gy)) - ingombro_base)       # al piede l'erba resta alta (la falce non ci arriva)
    hh = rr.uniform(*PR["alta_m"]["falciata"], len(gx)) * (1 + PR["piede_in_piu"] * vic * 1.5)
    FR.carte_da_tela("piante_prato", FR.tela_erba(SEME + 61, TIN["erba_1"], TIN["erba_secca"], quota_secco=0.25, fiori=PR["fiori"]),
                     FR.quad_incrociati(gx, gy, np.zeros(len(gx)), hh, PR["largo_m"], SEME + 62))
    yfr = agg.get("fronte_y_m", -0.3)
    if dove == "contro_un_muro":           # muro a secco di pietrame dietro il sostegno, a corsi di sassi (come i muri dei campi)
        yb_ = -yfr + 0.05; hm = float(rt.uniform(0.9, 1.4)); sm = 0.5
        def muro_b(b):
            z = 0.0
            while z < hm:
                hz = float(rt.uniform(0.1, 0.17)); x = -GX + float(rt.uniform(0, 0.15))
                while x < GX:
                    lx = float(rt.uniform(0.18, 0.36)); cubo(b, (x + lx / 2, yb_ + sm / 2 + float(rt.normal(0, 0.015)), z + hz / 2), (lx * 0.92, sm * float(rt.uniform(0.85, 1.0)), hz * 0.88),
                                                         rot=(float(rt.normal(0, 0.04)), float(rt.normal(0, 0.05)), float(rt.normal(0, 0.03))))
                    x += lx
                z += hz * 0.93
            x = -GX
            while x < GX:                                                                                    # coltello: pietre di taglio in cima
                lx = float(rt.uniform(0.08, 0.13)); cubo(b, (x + lx / 2, yb_ + sm / 2, z + 0.1), (lx * 0.85, sm * 0.9, 0.2), rot=(0, float(rt.normal(0, 0.12)), 0)); x += lx
        parte("muro_secco", unito(muro_b), 0.012, "pietra", base_c, ex_p, smusso=0.02, spigoli=0.02, liscio=2)
    if attorno == "gradino_di_pietra":
        parte("gradino", unito(lambda b: cubo(b, (0, yfr - 0.32, 0.05), (0.75, 0.4, 0.2))), 0.006, "pietra", base_c, ex_p, smusso=0.012, spigoli=0.012)
    elif attorno == "panca":
        parte("panca_sassi", unito(lambda b: cubo(b, (0.95, yfr - 0.15, 0.17), (0.22, 0.3, 0.36)), lambda b: cubo(b, (1.75, yfr - 0.15, 0.17), (0.22, 0.3, 0.36))), 0.006, "pietra", base_c, ex_p, smusso=0.02, spigoli=0.02)
        parte("panca_asse", unito(lambda b: cubo(b, (1.35, yfr - 0.15, 0.37), (1.1, 0.3, 0.05))), 0.004, "legno", extra=lambda P, N, c: c * 0.6, smusso=0.004, spigoli=0.005)
    elif attorno == "erba_e_sassi":
        for k in range(int(rr.integers(4, 9))):
            a_ = float(rr.uniform(0, 6.3)); r_ = float(rr.uniform(0.6, 1.6)); d_ = float(rr.uniform(0.1, 0.22))
            def bozze(P, N, a_=a_, r_=r_, k=k):       # sasso di campo: facce spezzate e spigoli smussati, mezzo affondato nella terra
                cx_, cy_ = r_ * math.cos(a_), r_ * math.sin(a_) + 0.4; Q = P - np.array([cx_, cy_, 0])
                n_ = Q / np.maximum(np.linalg.norm(Q, axis=1), 1e-6)[:, None]
                piani = np.random.default_rng(SEME * 31 + k).normal(0, 1, (5, 3)); piani /= np.linalg.norm(piani, axis=1)[:, None]
                taglio = np.max(n_ @ piani.T, axis=1)
                P -= n_ * (0.25 * smooth(0.55, 1.0, taglio) * np.linalg.norm(Q, axis=1) + 0.01 * rumore_valori(P, 30, 2, SEME + k))[:, None]; return P
            parte(f"sasso_{k + 1}", unito(lambda b, a_=a_, r_=r_, d_=d_: sfera(b, (r_ * math.cos(a_), r_ * math.sin(a_) + 0.4, -d_ * 0.12), d_, sc=(1.35, 1.0, 0.6), sud=3)), 0.006, "pietra", base_c,
                  lambda P, N, c: mescola(ex_p(P, N, c), smooth(0.0, 0.03, P[:, 2]) * 0 + smooth(0.02, -0.01, P[:, 2]), lin(np.array([0.3, 0.25, 0.18])), 0.7), locale=bozze, spigoli=0.01, liscio=1)
    cesp_stato = "non si applica"
    if attorno == "cespuglio" and os.path.exists(os.path.join(QUI, "cespuglio.py")):
        tmp = os.path.join(OUT, "_cespuglio"); os.makedirs(tmp, exist_ok=True)
        try:
            subprocess.run([sys.executable, os.path.join(QUI, "cespuglio.py"), str(SEME + 3), tmp], env={**os.environ, "SCHEDE": json.dumps({"specie": ["biancospino", "prugnolo", "bosso"][int(rr.integers(3))], "stagione": ["verde", "con_bacche", "verde"][int(rr.integers(3))], "dove": "isolato_nel_prato", "addosso": []})}, check=True, timeout=900, capture_output=True)
            with bpy.data.libraries.load(os.path.join(tmp, "cespuglio.blend")) as (src, dst):
                dst.objects = [n for n in src.objects if n.startswith(("corteccia", "fogliame", "foglie", "spine", "fiori", "bacche"))]
            for o in dst.objects:
                if o is None: continue
                bpy.context.scene.collection.objects.link(o); sk = min(1.0, float(rr.uniform(1.4, 2.0)) / max(0.5, float(json.load(open(os.path.join(tmp, "cespuglio.json")))["ingombro_m"][2]))); o.scale = (sk, sk, sk); o.location = (o.location[0] * sk + 1.45, o.location[1] * sk + 1.2, o.location[2] * sk); o.name = "piante_cespuglio_" + o.name
            cesp_stato = "costruito"
        except Exception as e:
            cesp_stato = f"non costruito ({type(e).__name__})"
    elif attorno == "cespuglio": cesp_stato = "non ancora nel motore (manca codice/cespuglio.py)"

    PL.materiali_finali()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, PEZZO + ".blend"))
    G_ = REG["variabili"]["gruppi"]
    valori = {"tipo": tipo, "dove": dove, "fusto": fusto, "nicchia": nicchia, "sopra": sopra, "dentro": dentro, "offerte": offerte or ["nessuna"], "attorno": attorno, "pietra": pietra, "legno": legno_id}
    def stato(k):
        if k == "attorno" and attorno == "cespuglio": return cesp_stato
        if k == "fusto" and tipo != "pilastro_di_pietra_a_tabernacolo": return "non si applica"
        if k == "nicchia" and tipo == "cassetta_di_legno_su_palo": return "non si applica"
        if k == "sopra" and tipo == "cassetta_di_legno_su_palo": return "non si applica"
        if k == "pietra" and tipo == "cassetta_di_legno_su_palo" and attorno not in ("gradino_di_pietra", "panca", "erba_e_sassi"): return "non si applica"
        if k == "legno" and tipo != "cassetta_di_legno_su_palo" and not (dentro == "croce_col_cristo" or attorno == "panca" or "rosario_appeso" in offerte): return "non si applica"
        if k == "offerte" and not offerte: return "non si applica"
        return "costruito"
    R.registro["variabili"] = {k: {"variabile": G_[k], "valore": v, "stato": stato(k), "valori_non_costruibili": []} for k, v in valori.items()}
    R.registro["scelte"].update({**valori, "stato": STATO}); R.registro["misure"].update(misure); R.registro["segni"].update(SEGNI)
    t_ = lambda s: (s if isinstance(s, str) else ", ".join(s)).replace("_", " ")
    righe = [f"{t_(tipo)} · {t_(dove)}", f"nicchia {t_(nicchia)} · {t_(sopra)} · dentro: {t_(dentro)}",
             f"offerte: {t_(offerte) if offerte else 'nessuna'} · attorno: {t_(attorno)} · {t_(pietra if tipo != 'cassetta_di_legno_su_palo' else legno_id)}",
             ", ".join(k.replace("_", " ") for k, v in SEGNI.items() if v) or STATO]
    json.dump({"seme": SEME, "tipo": tipo, "regole": R.registro, "avvisi": list(R.avvisi), "righe_pezzo": righe, "ingombro_m": [2 * GX, 2 * GY, round(ingombro_h, 2)],
               "difetti": LG.DIFETTI, "agganci": {"origine": "piede del sostegno a terra; la nicchia guarda -Y (la strada)", **agg}},
              open(os.path.join(OUT, PEZZO + ".json"), "w"), indent=1, ensure_ascii=False, default=float)
    print("EDICOLA OK", tipo, dove, fusto, nicchia, sopra, dentro, offerte, attorno, STATO, {k: v for k, v in SEGNI.items() if v})
