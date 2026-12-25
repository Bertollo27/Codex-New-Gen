# Fonte battesimale di chiesa di villaggio (G4 luoghi sacri, villaggio medievale, 25/12).
# Uso a sé:  python3 fonte_battesimale.py SEME CARTELLA    (SCHEDE='{"tipo":"ottagonale_su_fusto"}', SOLO_PEZZO=1 senza pavimento)
#   -> CARTELLA/fonte_battesimale.blend + .json (scelte, misure, variabili con stato, segni, righe dell'etichetta, agganci)
# Struttura minima: gradini, piede o fusto (o colonnine), vasca cava a tornio (tonda, ottagonale o quadrata: il tornio a 8 o 4 lati),
# decoro in rilievo sulla vasca, fodera di piombo, coperchio, graffe o loro cicatrici, vicini.
# Frequenze e coerenze: ricerca-reale/schede-variabili/fonte_battesimale.json; misure vere da Met e V&A (arredo_chiesa.json).
# Danni da casi reali: graffe del coperchio strappate (buchi chiusi col piombo o rotti), bordo scheggiato e consumato.
# Coordinate: centro della vasca in x = y = 0, pavimento a z = 0; il «davanti» (verso la navata) è -Y.
import math, os, sys, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

if __name__ == "__main__":
    import bpy, bmesh
    bpy.ops.wm.read_factory_settings(use_empty=True)      # prima di importare legno: lì nascono i materiali
    import legno as LG
    from legno import rumore, smooth, mescola, lin
    import pietra_lavorata as PL
    from pietra_lavorata import parte, cubo, sfera, cil, tornio, unito
    from muro import faccia
    from porta import lastra, _variabile, profilo, dentro
    from schede import RegoleSchede, fattore_sposta
    from regole import RICERCA, CARTELLA_REGOLE
    PEZZO = "fonte_battesimale"
    SEME, OUT = int(sys.argv[-2]), sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
    _sc = json.loads(os.environ.get("SCHEDE", "{}") or "{}"); SOLO = os.environ.get("SOLO_PEZZO") == "1"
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
    def estrai(nome, sez, vid, ammessi=None, escludi=(), pesi=None):
        if nome in SC: return SC[nome]
        fq = freq(sez, vid); ids = [k for k in fq if (ammessi is None or k in ammessi) and k not in escludi] or list(ammessi or fq)
        p = np.array([max(fq.get(k, 0.0) * (pesi or {}).get(k, 1.0), 1e-6) for k in ids]); return ids[int(R.caso(nome).choice(len(ids), p=p / p.sum()))]

    # ================================================================ scelte e coerenze
    tipo = estrai("tipo", "forma_base", "tipo")
    pianta = {"ottagonale_su_fusto": "ottagonale", "vasca_quadrata_su_colonnine": "quadrata"}.get(tipo) or estrai("pianta_vasca", "forma_base", "pianta_vasca", escludi=("quadrata",))
    decoro = estrai("decoro_vasca", "struttura", "decoro_vasca", pesi={"pannelli_a_quadrilobi": 0.05} if pianta == "tonda" else None)
    basamento = estrai("basamento", "struttura", "basamento")
    interno = estrai("interno", "struttura", "interno")
    coperchio = estrai("coperchio", "sopra_addosso", "coperchio")
    segni_b = "graffe_al_bordo" if coperchio == "piatto_con_serratura" else estrai("segni_del_bordo", "sopra_addosso", "segni_del_bordo", escludi=("graffe_al_bordo",))
    posto = estrai("posto", "attorno", "posto"); vicini = estrai("vicini", "attorno", "vicini")
    pietra = estrai("pietra", "materiali_finitura_decoro", "pietra"); colore = estrai("colore", "materiali_finitura_decoro", "colore")
    legno_id = SC.get("legno") or ["quercia", "abete", "castagno"][int(R.caso("legno").integers(3))]
    PI = PL.materiale(PL.PIETRE.get(pietra, "pietra-calcare-chiaro")); LG.imposta(SEME, R.cursori, PL.materiale("legno-" + legno_id))
    rr = R.caso("dettagli")
    H = R.misura("alto"); DV = R.misura("vasca_diametro"); PROF = R.misura("bacino_profondo"); BS = R.misura("bordo_spesso")
    if tipo == "vasca_quadrata_su_colonnine": DV = min(DV, 0.85)
    ALZ = float(rr.uniform(0.14, 0.2)); nG = {"a_terra": 0, "un_gradino": 1, "due_gradini": 2}[basamento]
    ZB = nG * ALZ                                      # piano su cui posa il fonte
    LATI = {"tonda": 48, "ottagonale": 8, "quadrata": 4}[pianta]; ROT = (0, 0, math.pi / 8 if LATI == 8 else (math.pi / 4 if LATI == 4 else 0))
    K_POL = 1.0 / math.cos(math.pi / LATI) if LATI < 40 else 1.0          # raggio ai vertici del poligono (le facce stanno a R)
    RV = DV / 2 * K_POL                                # raggio del tornio (ai vertici), così le facce stanno a DV/2
    HV = {"tino_cilindrico": float(rr.uniform(0.5, 0.62)), "vasca_su_piede": float(rr.uniform(0.42, 0.52)), "ottagonale_su_fusto": float(rr.uniform(0.38, 0.46)),
          "vasca_su_colonnine": float(rr.uniform(0.4, 0.48)), "vasca_quadrata_su_colonnine": float(rr.uniform(0.3, 0.38))}[tipo] * H
    PROF = min(PROF, HV - 0.08)
    if tipo == "tino_cilindrico": HV = H                     # il tino posa direttamente sul gradino o sul pavimento
    PROF = min(PROF, HV - 0.08)
    ZV0 = ZB + (H - HV)                                # fondo esterno della vasca
    ZTOP = ZB + H
    ROTTE = R.conta("bordo_scheggiato"); CONSUMO = R.segno("bordo_consumato"); CICA = segni_b == "cicatrici_di_graffe_tolte"
    misure = {"alto": round(H, 3), "vasca_diametro": round(DV, 3), "bacino_profondo": round(PROF, 3), "vasca_alta": round(HV, 3), "gradini": nG}

    base_c, ex_p = PL.pittura_pietra(PI, SEME + 5)
    # ================================================================ pavimento
    if not SOLO:
        WF = max(2.6, DV + 1.8 + nG * 0.6)
        U, V, dep, col = faccia(WF, WF, SEME * 5 + 2, {"concio_h": float(rr.uniform(0.38, 0.55)), "concio_w_su_h": 1.3, "giunto_su_h": 0.012, "rilievo_su_h": 0.007, "pietra": PL.materiale(["pietra-calcare-chiaro", "pietra-calcare-arenaria", "pietra-arenaria-bruna"][SEME % 3])}, du=0.008, corsi="filari")   # pavimento della chiesa, non della pietra del fonte
        lastra("pavimento", U, V, dep, col, lambda U, V, d: np.stack([U - WF / 2, V - WF / 2, d], -1), 0.3, ruvido=0.9)
    # ================================================================ muro dietro: dice dove sta il fonte (presso la porta o in fondo alla navata)
    if not SOLO:
        import muro_facce as MF
        WF_ = max(2.6, DV + 1.8 + nG * 0.6); HW = 2.9; YW = WF_ / 2 - 0.05
        U, V, dep, col = faccia(WF_, HW, SEME * 13 + 4, {"concio_h": 0.26, "concio_w_su_h": 1.7, "giunto_su_h": 0.05, "rilievo_su_h": 0.04, "pietra": PI}, du=0.007, corsi="filari")
        dep, col = MF.intonaca(U, V, dep, col, SEME + 19, [0.86, 0.84, 0.78], 0.012, buchi=0.06 * ETA)
        if posto == "presso_la_porta":       # porta d'ingresso di fianco: vano ad arco con battente di assi chiodate, soglia consumata
            xp, wp, hp = WF_ * 0.78, 1.1, 2.3
            top, Hs, _ = profilo("arco_a_tutto_sesto", wp / 2, hp)
            vano = dentro(U - xp, V, wp / 2, top, 0.0); ghiera = dentro(U - xp, V, wp / 2 + 0.16, lambda x: top(np.clip(x, -wp / 2, wp / 2)) + 0.16, 0.0) & ~vano
            assi = 0.5 + 0.5 * np.sign(np.sin((U - xp) * 2 * math.pi / 0.18)); legn = lin(np.array([0.3, 0.2, 0.12])) * (0.75 + 0.25 * assi[..., None])
            chiodi = (np.abs(((U - xp) % 0.09) - 0.045) < 0.006) & ((np.abs(V - 0.5) < 0.006) | (np.abs(V - 1.6) < 0.006))
            dep = np.where(vano, -0.22, dep); col = np.where(vano[..., None], np.where(chiodi[..., None], np.array([0.05, 0.05, 0.05]), legn), col)
            dep = np.where(ghiera, dep + 0.025, dep); col = np.where(ghiera[..., None], lin(np.array(PI["tinte"][0])), col)
        else:                                 # in fondo alla navata: muro di facciata con una finestrella alta e strombata
            xp = WF_ * 0.5; top, Hs, _ = profilo("arco_a_tutto_sesto", 0.16, 2.6)
            fin = dentro(U - xp, V, 0.16, top, 1.85); stromb = dentro(U - xp, V, 0.32, lambda x: top(np.clip(x * 0.5, -0.16, 0.16)) + 0.1, 1.75) & ~fin
            dep = np.where(fin, -0.3, np.where(stromb, dep - 0.08, dep)); col = np.where(fin[..., None], np.array([0.9, 0.92, 0.95]), col)
        lastra("muro_dietro", U, V, dep, col, lambda U, V, d: np.stack([U - WF_ / 2, YW - d, V], -1), 0.35, ruvido=0.9)
    # ================================================================ gradini (stessa pianta della vasca, più larghi)
    for k in range(nG):
        rg = (DV / 2 + 0.28 + 0.3 * (nG - 1 - k)) * (K_POL if LATI < 40 else 1.0)
        prof = [(0.0, rg), (ALZ - 0.02, rg), (ALZ - 0.005, rg - 0.012), (ALZ, rg - 0.02)]
        def consumo(P, N, k=k, rg=rg):     # passo consumato davanti, dove si sta col bambino
            top = P[:, 2] > ALZ - 0.003; d = (P[:, 1] + rg * 0.8)
            P[top, 2] -= 0.006 * USURA * np.exp(-(P[top, 0] / 0.35) ** 2) * np.exp(-(d[top] / 0.18) ** 2); return P
        def _pg(P, k=k): P[:, 2] += k * ALZ; return P
        parte(f"gradino_{k + 1}", unito(lambda b, prof=prof: tornio(b, prof, rot=ROT, lati=LATI if LATI < 40 else 64)), 0.006, "pietra", base_c, ex_p, posa=_pg, locale=consumo, spigoli=0.004)
    # ================================================================ sostegno
    rf = DV * float(rr.uniform(0.2, 0.26))
    if tipo == "vasca_su_piede":
        h = ZV0 - ZB
        prof = [(0, rf * 1.9), (0.05, rf * 1.9), (0.08, rf * 1.5), (0.14, rf * 1.1), (0.2, rf), (h - 0.08, rf * 0.92), (h - 0.03, rf * 1.3), (h, rf * 1.6)]
        parte("piede", unito(lambda b: tornio(b, prof, rot=ROT, lati=LATI if LATI < 40 else 48)), 0.004, "pietra", base_c, ex_p, posa=lambda P: (P.__iadd__(np.array([0, 0, ZB])), P)[1], spigoli=0.003)
    elif tipo == "ottagonale_su_fusto":
        h = ZV0 - ZB; rf = DV * 0.22
        prof = [(0, rf * 1.75), (0.06, rf * 1.75), (0.09, rf * 1.45), (0.13, rf * 1.2), (0.16, rf), (h - 0.06, rf), (h - 0.03, rf * 1.25), (h, rf * 1.55)]
        def nicchie(P, N):            # facce del fusto a pannelli incassati con archetto trilobato
            a = np.arctan2(P[:, 1], P[:, 0]) - math.pi / 8; f = ((a / (math.pi / 4)) % 1) - 0.5; z = P[:, 2]
            dentro = (np.abs(f) < 0.32) & (z > 0.2) & (z < h - 0.1) & (np.hypot(P[:, 0], P[:, 1]) > rf * 0.9)
            arco = z < (h - 0.1 - 0.06 * (1 - (f / 0.32) ** 2))
            m = dentro & arco; r_ = np.hypot(P[:, 0], P[:, 1]) + 1e-9
            P[m, 0] -= P[m, 0] / r_[m] * 0.012; P[m, 1] -= P[m, 1] / r_[m] * 0.012; return P
        parte("fusto", unito(lambda b: tornio(b, prof, rot=ROT, lati=8)), 0.004, "pietra", base_c, ex_p, posa=lambda P: (P.__iadd__(np.array([0, 0, ZB])), P)[1], locale=nicchie, spigoli=0.003)
    elif tipo in ("vasca_su_colonnine", "vasca_quadrata_su_colonnine"):
        h = ZV0 - ZB; rc = 0.045; rcen = DV * 0.2
        pc = [(0, rc * 1.6), (0.05, rc * 1.6), (0.07, rc * 1.2), (0.09, rc), (h - 0.07, rc * 0.95), (h - 0.04, rc * 1.4), (h, rc * 1.6)]
        pcen = [(0, rcen * 1.5), (0.06, rcen * 1.5), (0.09, rcen), (h - 0.06, rcen), (h, rcen * 1.3)]
        parte("fusto", unito(lambda b: tornio(b, pcen, lati=24)), 0.004, "pietra", base_c, ex_p, posa=lambda P: (P.__iadd__(np.array([0, 0, ZB])), P)[1], spigoli=0.003)
        rp = DV / 2 * (1.0 if LATI == 4 else 0.86)
        for k in range(4):
            a = math.pi / 4 + k * math.pi / 2; x, y = rp * math.cos(a), rp * math.sin(a)
            parte(f"colonnina_{k + 1}", unito(lambda b, x=x, y=y: tornio(b, pc, c=(x, y, 0), lati=20)), 0.0032, "pietra", base_c, ex_p,
                  posa=lambda P: (P.__iadd__(np.array([0, 0, ZB])), P)[1], spigoli=0.002)
        if LATI == 4 or True:
            parte("plinto", unito(lambda b: tornio(b, [(0, DV / 2 + 0.06), (0.06, DV / 2 + 0.06), (0.07, DV / 2 + 0.05)], rot=ROT, lati=LATI if LATI < 40 else 48)), 0.005, "pietra", base_c, ex_p,
                  posa=lambda P: (P.__iadd__(np.array([0, 0, ZB - 0.0])), P)[1], spigoli=0.003)
    # ================================================================ vasca cava a tornio
    rin = RV - BS * K_POL; zf = HV - PROF                   # raggio interno e quota del fondo del bacino (locali)
    if tipo == "tino_cilindrico": po = [(0, RV * 0.96), (0.03, RV), (HV - 0.05, RV * 1.02), (HV, RV * 1.03)]
    elif tipo == "vasca_su_piede": po = [(0, rf * 1.55), (HV * 0.25, RV * 0.78), (HV * 0.55, RV * 0.96), (HV, RV)]
    elif tipo == "ottagonale_su_fusto": po = [(0, rf * 1.55), (0.06, rf * 1.9), (HV * 0.3, RV * 0.86), (HV * 0.36, RV), (HV - 0.03, RV), (HV, RV * 1.025)]
    else: po = [(0, RV * 0.92), (0.03, RV), (HV - 0.03, RV), (HV, RV * 1.02)]
    rtop = po[-1][1]
    pi_ = [(HV, rin + (rtop - RV)), (HV - 0.02, rin), (zf + 0.06, rin * 0.92), (zf + 0.015, rin * 0.6), (zf, rin * 0.35), (zf, 0.035)]
    PROF_V = po + pi_
    zdec0, zdec1 = (po[-3][0] if tipo == "ottagonale_su_fusto" else HV * (0.3 if tipo != "tino_cilindrico" else 0.12)), HV - 0.06
    rr_dec = np.random.default_rng(SEME + 31)
    def rpol(P):
        """Distanza «poligonale» dall'asse, in raggio ai vertici: costante su ogni lato del poligono (= np.hypot per la vasca tonda)."""
        r_ = np.hypot(P[:, 0], P[:, 1])
        if LATI > 40: return r_
        a = np.arctan2(P[:, 1], P[:, 0]) - ROT[2]; s_ = 2 * math.pi / LATI
        return r_ * np.cos(((a % s_) - s_ / 2)) / math.cos(math.pi / LATI)
    def maschera_decoro(P):
        """Rilievo del decoro sulla faccia esterna (+ alto, - incassato), in metri."""
        a = np.arctan2(P[:, 1], P[:, 0]); z = P[:, 2]; r_ = rpol(P)
        fuori = r_ > rin + BS * 0.5
        band = (z > zdec0) & (z < zdec1) & fuori; hb = zdec1 - zdec0; t = (z - zdec0) / max(hb, 1e-3); d = np.zeros(len(P))
        if decoro == "arcatelle_cieche":
            n = max(8, int(round(2 * math.pi * DV / 2 / 0.16))); f = ((a / (2 * math.pi / n)) % 1) - 0.5
            dentro = (np.abs(f) < 0.36) & (t < 0.78 - 0.5 * (f / 0.36) ** 2 * 0.4) & (t > 0.08)
            d[band & dentro] = -0.014
        elif decoro == "pannelli_a_quadrilobi":
            nf = LATI if LATI < 40 else 8; f = (((a - ROT[2]) / (2 * math.pi / nf)) % 1) - 0.5; u = f * 2; v = (t - 0.5) * 2
            pan = (np.abs(u) < 0.82) & (np.abs(v) < 0.8)
            q = np.minimum.reduce([np.hypot(u - ox, v * 0.9 - oy) for ox, oy in ((0.32, 0), (-0.32, 0), (0, 0.36), (0, -0.36))]) < 0.36
            rosa = np.hypot(u, v * 0.9) < 0.16
            d[band & pan] = -0.006; d[band & q] = -0.016; d[band & rosa] = -0.004
        elif decoro == "cordoni_e_intrecci":
            for zc, amp in ((0.2, 0.0), (0.8, 0.0)):
                d[band & (np.abs(t - zc - 0.04 * np.sin(a * 14)) < 0.06)] = 0.01
            tr = band & (np.abs(t - 0.5 - 0.18 * np.sin(a * 7)) < 0.07); tr2 = band & (np.abs(t - 0.5 + 0.18 * np.sin(a * 7)) < 0.07)
            d[tr | tr2] = 0.009; d[band & (d == 0)] = -0.004
        elif decoro == "rosette_e_fogliame":
            n = max(6, int(round(2 * math.pi * DV / 2 / 0.22))); f = ((a / (2 * math.pi / n)) % 1) - 0.5; u = f * (2 * math.pi * DV / 2 / n); v = (t - 0.5) * hb
            rr2 = np.hypot(u, v); ang = np.arctan2(v, u)
            petali = rr2 < (0.045 + 0.02 * np.cos(6 * ang)); d[band & petali] = 0.008; d[band & (rr2 < 0.015)] = 0.012
            fog = band & (np.abs(t - 0.92) < 0.06); d[fog] = 0.006 * (0.5 + 0.5 * np.sin(a[fog] * 40))
        return d
    def forma_vasca(P, N):
        d = maschera_decoro(P); rh = np.hypot(P[:, 0], P[:, 1]) + 1e-9
        P[:, 0] += P[:, 0] / rh * d; P[:, 1] += P[:, 1] / rh * d; r_ = rpol(P) + 1e-9
        # bordo: schegge (urti) e consumo davanti (mani e ginocchia di chi battezza)
        top = P[:, 2] > HV - 0.03; a = np.arctan2(P[:, 1], P[:, 0])
        for k in range(ROTTE):
            ak = float(rr_dec.uniform(-math.pi, math.pi)); da = np.abs(((a - ak + math.pi) % (2 * math.pi)) - math.pi)
            ch = smooth(0.12, 0.03, da * (1 + 0.4 * rumore(P, 30, 2, k))) * smooth(HV - 0.045, HV, P[:, 2]) * (r_ > rin + BS * 0.3)
            P[:, 2] -= ch * 0.022; P[:, 0] -= P[:, 0] / r_ * ch * 0.01; P[:, 1] -= P[:, 1] / r_ * ch * 0.01
        if CONSUMO:
            da = np.abs(((a + math.pi / 2 + math.pi) % (2 * math.pi)) - math.pi); P[top, 2] -= CONSUMO * np.exp(-(da[top] / 0.5) ** 2)
        if CICA:      # buchi delle graffe strappate: tasca rotta nel bordo
            for ak in GRAFFE_A:
                da = np.abs(((a - ak + math.pi) % (2 * math.pi)) - math.pi); m = (da < 0.05 + 0.02 * rumore(P, 50, 2, 3)) & (P[:, 2] > HV - 0.05) & (r_ > rin + BS * 0.2)
                P[m, 2] -= 0.018 * smooth(HV - 0.05, HV, P[m, 2])
        return P
    GRAFFE_A = [math.pi * 0.0 + float(rr.uniform(-0.2, 0.2)), math.pi + float(rr.uniform(-0.2, 0.2))]
    def pittura_vasca(P, N, c):
        r_ = rpol(P); z = P[:, 2]; dentro_v = (r_ < rin + 0.004) & (z > zf - 0.002)
        if interno == "rivestito_di_piombo":
            pb = lin(np.array([0.36, 0.37, 0.38])) * (0.85 + 0.25 * smooth(-1, 1, rumore(P, 25, 3, 7)))[:, None]
            c = np.where((dentro_v & (z < HV - 0.015))[:, None], pb, c)
            c = mescola(c, ((r_ < rin * 0.3) & (z < zf + 0.03)).astype(float) * 0 + (r_ < 0.03) * (z < zf + 0.005), np.array([0.01, 0.01, 0.01]), 1.0)
            c = mescola(c, (dentro_v & (z < zf + 0.05)).astype(float) * smooth(0.6, 1.2, rumore(P, 14, 2, 8)), lin(np.array([0.82, 0.84, 0.8])), 0.5)     # calcare dell'acqua
        else:
            c = mescola(c, (dentro_v & (z < HV - PROF * 0.4)).astype(float), base_c * 0.62, 0.6)                    # segno dell'acqua
            c = mescola(c, ((r_ < 0.03) & (z < zf + 0.005)).astype(float), np.array([0.01, 0.01, 0.01]), 1.0)
        if colore == "tracce_di_colore":
            d = maschera_decoro(P); inc = (d < -0.002) & (r_ > rin + BS * 0.5); ril = d > 0.002
            c = mescola(c, inc.astype(float) * smooth(-0.2, 1.0, rumore(P, 20, 3, 9)), lin(np.array(TIN["rosso"])), 0.55)
            c = mescola(c, ril.astype(float) * smooth(0.0, 1.0, rumore(P, 20, 3, 10)), lin(np.array(TIN["ocra"])), 0.45)
        if CICA:
            a = np.arctan2(P[:, 1], P[:, 0])
            for ak in GRAFFE_A:
                da = np.abs(((a - ak + math.pi) % (2 * math.pi)) - math.pi); m = (da < 0.04) & (z > HV - 0.04) & (r_ > rin + BS * 0.2)
                c = mescola(c, m.astype(float), lin(np.array([0.42, 0.43, 0.44])), 0.85)     # piombo che chiude il buco
                rug = (da < 0.12) & (z > HV - 0.16) & (z < HV - 0.02) & (r_ > rtop - 0.02)
                c = mescola(c, rug.astype(float) * smooth(-0.5, 1.2, rumore(P, 40, 2, 11)) * smooth(HV - 0.16, HV - 0.04, z), lin(np.array([0.45, 0.24, 0.12])), 0.6)  # colatura di ruggine
        c = mescola(c, smooth(-0.4, 1.0, rumore(P, 3, 3, 12)) * 0.2 * ETA, base_c * 0.75, 1.0)
        return ex_p(P, N, c)
    parte("vasca", unito(lambda b: tornio(b, PROF_V, rot=ROT, lati=LATI if LATI < 40 else 72)), 0.0035, "pietra", base_c, pittura_vasca,
          posa=lambda P: (P.__iadd__(np.array([0, 0, ZV0])), P)[1], locale=forma_vasca, spigoli=0.003)
    if interno == "rivestito_di_piombo" and False: pass
    # ================================================================ graffe al bordo
    FERRO = lin(np.array([0.16, 0.15, 0.14]))
    if segni_b == "graffe_al_bordo":
        for k, ak in enumerate(GRAFFE_A):
            ca, sa = math.cos(ak), math.sin(ak); rm_ = (rin + rtop) / 2
            def b_(b, ca=ca, sa=sa):
                cubo(b, (rm_ * ca, rm_ * sa, HV + 0.006), (0.012, 0.012, 0.012)); cil(b, (rm_ * ca, rm_ * sa, HV + 0.028), 0.016, 0.006, rot=(math.pi / 2, 0, ak), lati=14)
            bm = unito(b_)
            parte(f"graffa_{k + 1}", bm, 0.0015, "ferro", FERRO, PL.pittura_metallo(FERRO, SEME + k, patina=lin(np.array([0.42, 0.22, 0.1])))[1], posa=lambda P: (P.__iadd__(np.array([0, 0, ZV0])), P)[1])
    # ================================================================ coperchio
    ZC = ZV0 + HV; HTOT = ZC
    def mezza_larghezza(y, Rv):
        """Mezza larghezza in x, alla quota y, della pianta della vasca (cerchio o poligono di raggio ai vertici Rv)."""
        if LATI > 40: return math.sqrt(max(Rv ** 2 - y ** 2, 0.0004))
        vs = [(Rv * math.cos(ROT[2] + 2 * math.pi * i / LATI), Rv * math.sin(ROT[2] + 2 * math.pi * i / LATI)) for i in range(LATI)]; xs = []
        for i in range(LATI):
            (x0, y0), (x1, y1) = vs[i], vs[(i + 1) % LATI]
            if (y0 - y) * (y1 - y) <= 0 and abs(y1 - y0) > 1e-9: xs.append(x0 + (y - y0) / (y1 - y0) * (x1 - x0))
        return max(max(xs) if xs else 0.02, 0.02)
    if coperchio == "piatto_con_serratura":
        th = 0.035; nass = 4; rr_c = rtop + 0.01
        ymax = max(math.sin(ROT[2] + 2 * math.pi * i / LATI) for i in range(LATI)) * rr_c if LATI < 40 else rr_c
        for i in range(nass):
            y0 = -ymax + i * 2 * ymax / nass + 0.001; y1 = y0 + 2 * ymax / nass - 0.004
            def tav(b, y0=y0, y1=y1):
                pts = []
                for yy in np.linspace(y0, y1, 6):
                    xx = mezza_larghezza(yy, rr_c)
                    pts.append((xx, yy))
                poly = pts + [(-x, y) for x, y in reversed(pts)]
                bmo = LG.prisma([(-x, y) for x, y in reversed(pts)] + [(x, y) for x, y in pts] if False else [(x, y) for x, y in pts] + [(-x, y) for x, y in reversed(pts)], 0, th)
                me = bpy.data.meshes.new("_c"); bmo.to_mesh(me); bmo.free(); b.from_mesh(me); bpy.data.meshes.remove(me)
            parte(f"coperchio_asse_{i + 1}", unito(tav), 0.003, "legno", posa=lambda P: (P.__iadd__(np.array([0, 0, ZC + 0.001])), P)[1], smusso=0.003, spigoli=0.0015, asse=0)
        bm = unito(lambda b: cubo(b, (0, 0, th + 0.006), (rr_c * 1.9, 0.045, 0.012)), *[lambda b, ak=ak: cubo(b, ((rin + rtop) / 2 * math.cos(ak), (rin + rtop) / 2 * math.sin(ak), th + 0.02), (0.03, 0.03, 0.03)) for ak in GRAFFE_A])
        parte("barra_coperchio", bm, 0.002, "ferro", FERRO, PL.pittura_metallo(FERRO, SEME + 9, patina=lin(np.array([0.42, 0.22, 0.1])))[1], posa=lambda P: (P.__iadd__(np.array([0, 0, ZC])), P)[1])
        ak = GRAFFE_A[0]; xl, yl = (rtop + 0.03) * math.cos(ak), (rtop + 0.03) * math.sin(ak)
        bm = unito(lambda b: cubo(b, (xl, yl, ZC - 0.03), (0.05, 0.02, 0.05)), lambda b: PL.anello(b, (xl, yl, ZC + 0.005), 0.018, 0.004, rot=(math.pi / 2, 0, ak)))
        parte("lucchetto", bm, 0.0015, "ferro", FERRO * 1.2, None)
        HTOT = ZC + 0.06
    elif coperchio in ("a_cuspide", "a_cuspide_con_carrucola"):
        hc = R.misura("coperchio_alto") if coperchio == "a_cuspide" else float(rr.uniform(0.8, 1.3))
        hc = max(hc, 0.35); rb = rtop + 0.015
        prof = [(0, rb), (0.06, rb), (0.07, rb * 0.92), (0.1, rb * 0.9), (0.12, rb * 0.78), (hc * 0.5, rb * 0.42), (hc * 0.85, rb * 0.16), (hc * 0.95, rb * 0.08), (hc, 0.012)]
        def costole(P, N):        # costole agli spigoli e piccoli uncini (crochet) lungo la guglia
            a = np.arctan2(P[:, 1], P[:, 0]) - math.pi / 8; f = ((a / (math.pi / 4)) % 1) - 0.5; z = P[:, 2]; r_ = np.hypot(P[:, 0], P[:, 1]) + 1e-9
            k_ = smooth(0.08, 0.0, np.abs(f)) * (z > 0.12) * (z < hc * 0.93) * (1 + 0.8 * (np.sin(z * 60) > 0.6))
            P[:, 0] += P[:, 0] / r_ * k_ * 0.012; P[:, 1] += P[:, 1] / r_ * k_ * 0.012; return P
        def pit(P, N, c):
            if LG.K["eta"] > 0: c = mescola(c, smooth(-0.3, 1.0, rumore(P, 4, 3, 21)) * 0.3, LG.COL["sporco"], 1.0)
            return c
        parte("coperchio_cuspide", unito(lambda b: tornio(b, prof, lati=8, rot=(0, 0, math.pi / 8)), lambda b: sfera(b, (0, 0, hc + 0.03), 0.035)), 0.003, "legno",
              posa=lambda P: (P.__iadd__(np.array([0, 0, ZC + (0.12 if coperchio.endswith("carrucola") else 0.0)])), P)[1], locale=costole, extra=pit, smusso=0.0, spigoli=0.0015, asse=2)
        HTOT = ZC + hc + 0.05
        if coperchio == "a_cuspide_con_carrucola":    # corda al soffitto, carrucola e contrappeso
            zs = ZC + 0.12 + hc + 0.06; ztetto = max(3.4, zs + 0.9)
            bm = unito(lambda b: PL.anello(b, (0, 0, zs), 0.02, 0.005, rot=(math.pi / 2, 0, 0)), lambda b: cil(b, (0, 0, (zs + ztetto) / 2), 0.006, ztetto - zs, lati=8),
                       lambda b: cil(b, (0.12, 0, ztetto - 0.6), 0.006, 1.1, lati=8), lambda b: cil(b, (0.06, 0, ztetto), 0.06, 0.03, rot=(math.pi / 2, 0, 0), lati=20))
            parte("corda_e_carrucola", bm, 0.002, "tessuto", lin(np.array([0.55, 0.46, 0.32])), None)
            bm = unito(lambda b: cil(b, (0.12, 0, ztetto - 1.2), 0.07, 0.18, lati=16))
            parte("contrappeso", bm, 0.003, "pietra", base_c * 0.8, ex_p)
            HTOT = ztetto
    # ================================================================ vicini
    rv = DV / 2 + 0.28 + 0.3 * max(nG - 1, 0) + 0.35
    if vicini == "secchio_e_brocca":
        xs, ys = rv * 0.75, -rv * 0.45
        prof = [(0, 0.12), (0.02, 0.125), (0.3, 0.145), (0.31, 0.15), (0.32, 0.138), (0.3, 0.132), (0.03, 0.11)]
        parte("secchio", unito(lambda b: tornio(b, prof, lati=24)), 0.003, "legno", posa=lambda P: (P.__iadd__(np.array([xs, ys, 0])), P)[1], spigoli=0.002, asse=2)
        parte("acqua_secchio", unito(lambda b: cil(b, (0, 0, 0.25), 0.13, 0.01, lati=24)), 0.002, "metallo", lin(np.array([0.2, 0.28, 0.3])), None, posa=lambda P: (P.__iadd__(np.array([xs, ys, 0])), P)[1])
        pb = [(0, 0.06), (0.02, 0.07), (0.1, 0.085), (0.18, 0.06), (0.22, 0.035), (0.26, 0.045), (0.27, 0.04)]
        ott = lin(np.array(PL.materiale("stoviglia-ottone_bronzo")["colori"]["base"]))
        parte("brocca", unito(lambda b: tornio(b, pb, lati=28), lambda b: PL.anello(b, (0.07, 0, 0.17), 0.045, 0.007, rot=(math.pi / 2, 0, 0), sc=(0.8, 1, 1.3))), 0.002, "metallo",
              ott, PL.pittura_metallo(ott, SEME, patina=ott * 0.5)[1], posa=lambda P: (P.__iadd__(np.array([xs + 0.28, ys - 0.05, 0])), P)[1])
    elif vicini == "cero_a_terra":
        hk = 1.15; prof = [(0, 0.14), (0.03, 0.14), (0.06, 0.07), (0.1, 0.04), (hk * 0.5, 0.03), (hk * 0.5 + 0.04, 0.05), (hk * 0.5 + 0.08, 0.03), (hk - 0.04, 0.03), (hk - 0.02, 0.075), (hk, 0.08)]
        parte("candeliere", unito(lambda b: tornio(b, prof, lati=24)), 0.003, "legno", posa=lambda P: (P.__iadd__(np.array([rv, 0.2, 0])), P)[1], spigoli=0.002, asse=2)
        parte("cero", unito(lambda b: cil(b, (0, 0, 0.18), 0.03, 0.36, lati=20)), 0.0018, "cera", lin(np.array([0.9, 0.84, 0.66])), None, posa=lambda P: (P.__iadd__(np.array([rv, 0.2, hk])), P)[1])
        HTOT = max(HTOT, hk + 0.36)
    elif vicini == "panca":
        L_ = 1.4; yb = rv + 0.1
        for k, x in enumerate((-L_ / 2 + 0.15, L_ / 2 - 0.15)):
            parte(f"panca_piede_{k + 1}", unito(lambda b, x=x: cubo(b, (x, yb, 0.21), (0.05, 0.3, 0.42))), 0.003, "legno", smusso=0.003, spigoli=0.002, asse=2)
        parte("panca_sedile", unito(lambda b: cubo(b, (0, yb, 0.44), (L_, 0.32, 0.045))), 0.003, "legno", smusso=0.003, spigoli=0.002, asse=0)

    PL.materiali_finali()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, PEZZO + ".blend"))
    G_ = REG["variabili"]["gruppi"]
    valori = {"tipo": tipo, "pianta_vasca": pianta, "decoro_vasca": decoro, "basamento": basamento, "interno": interno, "coperchio": coperchio,
              "segni_del_bordo": segni_b, "posto": posto, "vicini": vicini, "pietra": pietra, "colore": colore}
    R.registro["variabili"] = {k: {"variabile": G_[k], "valore": v, "stato": "costruito" if (k != "posto" or not SOLO) else "nel registro (lo usa la chiesa per piazzarlo)", "valori_non_costruibili": []} for k, v in valori.items()}
    R.registro["scelte"].update(valori); R.registro["misure"].update(misure)
    t_ = lambda s: (s or "").replace("_", " ")
    righe = [f"{t_(tipo)} · vasca {t_(pianta)} Ø {DV:.2f} m · alto {H:.2f} m", f"decoro: {t_(decoro)} · {t_(basamento)} · {t_(pietra)}",
             f"coperchio: {t_(coperchio)} · {t_(segni_b)}", ", ".join(x for x in (t_(interno), t_(vicini) if vicini != "niente" else "", f"{ROTTE} schegge" if ROTTE else "", "tracce di colore" if colore != "pietra_nuda" else "") if x)]
    WFF = (max(2.6, DV + 1.8 + nG * 0.6)) if not SOLO else DV + 0.6 * nG + 0.6
    json.dump({"seme": SEME, "tipo": tipo, "regole": R.registro, "avvisi": list(R.avvisi), "righe_pezzo": righe, "ingombro_m": [round(WFF, 2), round(WFF, 2), round(HTOT, 2)],
               "difetti": LG.DIFETTI, "agganci": {"centro_a_terra": [0, 0, 0], "ingombro_raggio_m": round(DV / 2 + 0.28 + 0.3 * max(nG - 1, 0), 3), "posto": posto,
                                                   "nota": "origine al centro della vasca sul pavimento; la chiesa lo mette presso la porta (posto) o in fondo alla navata"}},
              open(os.path.join(OUT, PEZZO + ".json"), "w"), indent=1, ensure_ascii=False, default=float)
    print("FONTE OK", tipo, pianta, decoro, basamento, interno, coperchio, segni_b, vicini)
