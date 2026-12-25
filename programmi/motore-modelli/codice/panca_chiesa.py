# Panche e banchi della navata (G4 luoghi sacri, villaggio medievale, 25/12).
# Uso a sé:  python3 panca_chiesa.py SEME CARTELLA    (SCHEDE='{"tipo":"banco_a_testate_con_poppyhead","file":"fila_di_tre"}', SOLO_PEZZO=1 senza pavimento e muro)
#   -> CARTELLA/panca_chiesa.blend + .json (scelte, misure, variabili con stato, segni, righe, agganci)
# Struttura minima: tipo (pietra al muro / panca a gambe / banco a testate), testate col profilo, cima (poppyhead) e gomito (figura),
# intaglio della faccia esterna, seduta, schienale, mensola dei libri, inginocchiatoio, pedana di assi, file coordinate.
# Misure vere dalle testate del V&A (O176134, O176571, O100761, O100755, O321361, O321648): ricerca-reale/schede-variabili/panca_chiesa.json.
# Danni dai casi reali V&A: poppyhead perduto (O100761), figura del gomito perduta (O100755), volto scalpellato (O100761).
# Coordinate: chi siede guarda +Y (verso l'altare); la prima fila ha la seduta centrata in y = 0, le altre file stanno dietro (-Y).
import math, os, sys, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

if __name__ == "__main__":
    import bpy, bmesh
    bpy.ops.wm.read_factory_settings(use_empty=True)      # prima di importare legno: lì nascono i materiali
    import legno as LG
    from legno import rumore, smooth, mescola, lin
    import pietra_lavorata as PL
    from pietra_lavorata import parte, cubo, sfera, cil, tornio, unito, rumore_valori
    from muro import faccia
    from porta import lastra, _variabile, profilo, dentro
    from schede import RegoleSchede, fattore_sposta
    from regole import RICERCA, CARTELLA_REGOLE
    PEZZO = "panca_chiesa"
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
    def estrai(nome, sez, vid, ammessi=None, escludi=()):
        if nome in SC: return SC[nome]
        fq = freq(sez, vid); ids = [k for k in fq if (ammessi is None or k in ammessi) and k not in escludi] or list(ammessi or fq)
        p = np.array([max(fq.get(k, 0.0), 1e-6) for k in ids]); return ids[int(R.caso(nome).choice(len(ids), p=p / p.sum()))]

    # ================================================================ scelte e coerenze (scheda: coerenza)
    tipo = estrai("tipo", "forma_base", "tipo")
    PIETRA_T, GAMBE, TESTATE = tipo == "panca_di_pietra_al_muro", tipo == "panca_a_gambe", tipo.startswith("banco_a_testate")
    file_ = "una_panca" if PIETRA_T else estrai("file", "forma_base", "file")
    NF = {"una_panca": 1, "fila_di_due": 2, "fila_di_tre": 3}[file_]
    schienale = "nessuno" if PIETRA_T else estrai("schienale", "struttura", "schienale", escludi=("schienale_a_tavole", "schienale_traforato") if GAMBE else ())
    mensola = estrai("mensola_libri", "struttura", "mensola_libri") if schienale in ("schienale_a_tavole", "schienale_traforato") else "nessuna"
    inginocchiatoio = estrai("inginocchiatoio", "struttura", "inginocchiatoio") if TESTATE else "nessuno"
    pedana = estrai("pedana", "struttura", "pedana") if not PIETRA_T else "sul_pavimento"
    if TESTATE:
        decoro = estrai("decoro_testata", "sopra_addosso", "decoro_testata", escludi=("liscia",) if tipo == "banco_a_testate_con_poppyhead" else ())
        cima = ("poppyhead_a_giglio" if "giglio" not in SC.get("cima_testata", "giglio") else SC.get("cima_testata", "poppyhead_a_giglio")) if tipo == "banco_a_testate_con_poppyhead" else \
               ("a_spalle" if tipo == "banco_a_testate_sagomate" else "piatta")
        if tipo == "banco_a_testate_con_poppyhead": cima = SC.get("cima_testata") or estrai("cima_testata", "sopra_addosso", "cima_testata", ammessi=("poppyhead_a_giglio", "poppyhead_a_maschera"))
        gomito = estrai("gomito", "sopra_addosso", "gomito", escludi=() if tipo == "banco_a_testate_con_poppyhead" else ("figura_sul_gomito",))
    else: decoro, cima, gomito = "liscia", "piatta", "nessuno"
    oggetti = estrai("oggetti", "attorno", "oggetti")
    legno_id = estrai("legno", "materiali_finitura_decoro", "legno"); pietra = estrai("pietra", "materiali_finitura_decoro", "pietra")
    finitura = estrai("finitura", "materiali_finitura_decoro", "finitura")
    LG.imposta(SEME, R.cursori, PL.materiale("legno-" + legno_id)); PI = PL.materiale(PL.PIETRE.get(pietra, "pietra-calcare-chiaro"))
    rr = R.caso("dettagli")
    L = R.misura("lungo"); HS = R.misura("seduta_alta"); DS = R.misura("seduta_profonda")
    HT = R.misura("testata_alta"); WT = R.misura("testata_larga"); TT = R.misura("testata_spessa"); PASSO = R.misura("passo_file")
    if PIETRA_T: DS = float(rr.uniform(0.34, 0.45)); L = max(L, 2.4)
    if TESTATE:
        HT = {"banco_a_testate_con_poppyhead": max(HT, 1.0), "banco_a_testate_squadrate": float(np.clip(HT, 0.82, 0.98)),
              "banco_a_testate_sagomate": float(np.clip(HT, 0.78, 0.95))}[tipo]
        WT = max(WT, DS + 0.14 + (0.06 if gomito != "nessuno" else 0)); TT = max(TT, 0.07 if gomito == "figura_sul_gomito" else 0.06)
    PASSO = max(PASSO, WT + 0.32)
    HP = 0.0 if cima in ("piatta", "a_spalle") else float(rr.uniform(0.22, 0.28))     # altezza del poppyhead sopra la testata
    HE = HT - HP                                                                     # quota della cima piatta della testata
    TS = 0.05 if TESTATE else 0.065                                                  # spessore della seduta
    XI = L / 2 - (TT if TESTATE else 0.0)                                            # faccia interna della testata
    ZP = 0.07 if pedana == "pedana_di_assi" else 0.0                                 # piano della pedana
    misure = {"lungo": round(L, 3), "seduta_alta": round(HS, 3), "seduta_profonda": round(DS, 3), "file": NF, "passo_file": round(PASSO, 3)}
    if TESTATE: misure.update({"testata_alta": round(HT, 3), "testata_larga": round(WT, 3), "testata_spessa": round(TT, 3)})
    def segno_banco(nome, r):
        s = REG["segni"][nome]; k = R.cursori.get(s.get("cursore", ""), 1.0); return r.random() < min(1.0, s.get("probabilita", 1.0) * k)
    SEGNI = {}
    ROSSO, VERDE = lin(np.array(TIN["rosso_dipinto"])), lin(np.array(TIN["verde_dipinto"]))
    SCURO = {"legno_nudo_scurito": 0.72, "tracce_di_colore": 0.8, "cerato_scuro": 0.55}[finitura]

    def pittura_legno(maschera_incavi=None, lucido=None):
        """Quercia scurita dal tempo, più scura negli incavi dell'intaglio, lucida dove si appoggiano le mani; tracce di colore."""
        def ex(P, N, c):
            c = c * SCURO
            if maschera_incavi is not None:
                m = maschera_incavi(P, N)
                c = c * (1 - 0.44 * np.clip(m, 0, 1))[:, None]          # (mescola vuole un colore solo, non uno per vertice)
                if finitura == "tracce_di_colore":
                    tr = m * smooth(0.0, 0.9, rumore_valori(P, 14, 3, SEME + 3))
                    c = mescola(c, tr, ROSSO if (SEME % 2) else VERDE, 0.55)
            if lucido is not None:
                lu = lucido(P, N); c = mescola(c, lu, lin(np.array(TIN["lucido_mani"])), 0.6)
            return c
        return ex

    # ================================================================ pavimento e muro (contesto)
    Y_FRONTE = DS / 2 + 0.6; Y_RETRO = -DS / 2 - (NF - 1) * PASSO - 0.6
    if not SOLO:
        WF = L + 1.6; DF = Y_FRONTE - Y_RETRO + (0.5 if PIETRA_T else 0)
        U, V, dep, col = faccia(WF, DF, SEME * 5 + 2, {"concio_h": float(rr.uniform(0.38, 0.55)), "concio_w_su_h": 1.3, "giunto_su_h": 0.012, "rilievo_su_h": 0.007, "pietra": PL.materiale("pietra-calcare-chiaro")}, du=0.009, corsi="filari")
        lastra("pavimento", U, V, dep, col, lambda U, V, d: np.stack([U - WF / 2, V + Y_RETRO - (0.5 if PIETRA_T else 0), d], -1), 0.3, ruvido=0.9)

    # ================================================================ panca di pietra al muro
    if PIETRA_T:
        YM = -DS / 2                                                             # faccia del muro
        if not SOLO:
            import muro_facce as MF
            HM = 1.9; U, V, dep, col = faccia(L + 1.6, HM, SEME * 7 + 1, {"concio_h": 0.24, "concio_w_su_h": 1.7, "giunto_su_h": 0.05, "rilievo_su_h": 0.04, "pietra": PI}, du=0.006, corsi="filari")
            dep, col = MF.intonaca(U, V, dep, col, SEME + 9, TIN["intonaco"], 0.012, buchi=0.07 * ETA)
            lastra("muro_di_fondo", U, V, dep, col, lambda U, V, d: np.stack([U - (L + 1.6) / 2, YM - 0.02 + d * 0 + -d, V], -1), 0.35, ruvido=0.9)
        HB = HS - 0.08
        tx = {"concio_h": HB * 0.98, "concio_w_su_h": float(rr.uniform(1.6, 2.4)), "giunto_su_h": 0.03, "rilievo_su_h": 0.03, "pietra": PI}     # un solo corso di blocchi lunghi
        for _ in range(6):
            try: U, V, dep, col = faccia(L, HB, SEME * 11 + 3, tx, du=0.005, corsi="filari"); break
            except IndexError: tx = {**tx, "concio_h": tx["concio_h"] * 0.7}
        giu = REG["segni"]["giunti_di_malta_rotti"]; gk = R.segno("giunti_di_malta_rotti") or 0.0
        dep = dep - 0.012 * gk * (col.mean(-1) < np.percentile(col.mean(-1), 12)) * smooth(0.25, 0.0, V)      # malta caduta in basso
        lastra("panca_fronte", U, V, dep, col, lambda U, V, d: np.stack([U - L / 2, YM + DS - 0.04 - d, V], -1), 0.35, ruvido=0.9)
        base_c, ex_p = PL.pittura_pietra(PI, SEME + 5)
        sc_ = R.segno("seduta_consumata") or 0.0
        def lastra_sedile(P, N):
            top = P[:, 2] > HS - 0.004
            for k in range(int(L / 0.55)):          # incavi dove ci si siede, più consumato davanti
                xk = -L / 2 + 0.3 + k * 0.55 + 0.05 * math.sin(k * 7.1 + SEME)
                P[top, 2] -= sc_ * 3 * np.exp(-((P[top, 0] - xk) / 0.18) ** 2) * np.exp(-((P[top, 1] - (YM + DS * 0.55)) / 0.14) ** 2)
            return P
        bm = PL.lastra_profilata(PL.rettangolo(-L / 2, L / 2, YM, YM + DS, 0.03), 0.08, 0.025, ("fronte",), "toro") if False else unito(lambda b: cubo(b, (0, YM + DS / 2, HS - 0.04), (L, DS, 0.08)))
        parte("sedile_di_pietra", bm, 0.005, "pietra", base_c, ex_p, smusso=0.012, spigoli=0.006, locale=lastra_sedile)
        SEGNI["seduta_consumata"] = round(sc_, 4)

    # ================================================================ panca a gambe
    def panca_a_gambe(k, y0, r):
        Ls = L; yc = y0
        def usura_sed(P, N):
            top = P[:, 2] > HS - 0.004
            sc_ = 0.003 * USURA * (0.6 + 0.6 * r.random())
            P[top, 2] -= sc_ * np.exp(-((P[top, 1] - (yc + DS / 2)) / 0.03) ** 2)                 # spigolo davanti arrotondato
            return P
        luc = lambda P, N: smooth(HS - 0.01, HS, P[:, 2]) * smooth(0.04, 0.0, np.abs(P[:, 1] - yc - DS / 2 + 0.02)) * 0.7
        parte(f"seduta_{k + 1}", unito(lambda b: cubo(b, (0, yc, HS - TS / 2), (Ls, DS, TS))), 0.004, "legno", extra=pittura_legno(lucido=luc), smusso=0.004, spigoli=0.003, locale=usura_sed, asse=0)
        apri = math.radians(float(r.uniform(8, 13)))
        for i, (sx, sy) in enumerate(((-1, -1), (-1, 1), (1, -1), (1, 1))):
            xt, yt = sx * (Ls / 2 - 0.16), yc + sy * (DS / 2 - 0.07); h = HS - TS / 2
            xf, yf = xt + sx * h * math.tan(apri), yt + sy * h * math.tan(apri) * 0.6
            lg = math.dist((xt, yt, HS - 0.003), (xf, yf, 0)); dx, dy = xf - xt, yf - yt
            rot = (math.atan2(-dy, h) * 1.0, math.atan2(dx, h), 0)
            def gamba(b, xt=xt, yt=yt, xf=xf, yf=yf, lg=lg, rot=rot):
                cil(b, ((xt + xf) / 2, (yt + yf) / 2, (HS - 0.003) / 2), 0.026, lg, rot=rot, lati=8, r2=0.03)
            parte(f"gamba_{k + 1}_{i + 1}", unito(gamba), 0.0035, "legno", extra=pittura_legno(), smusso=0.0, spigoli=0.003, asse=2)
            # zeppa del tenone passante, a vista sulla seduta
            parte(f"zeppa_{k + 1}_{i + 1}", unito(lambda b, xt=xt, yt=yt: cubo(b, (xt, yt, HS + 0.002), (0.045, 0.012, 0.008))), 0.002, "legno",
                  extra=lambda P, N, c: c * 0.55, smusso=0.0015, asse=1)
        if r.random() < 0.6:    # traversa fra le gambe
            parte(f"traversa_{k + 1}", unito(lambda b: cubo(b, (0, yc, 0.16), (Ls - 0.42, 0.04, 0.05))), 0.004, "legno", extra=pittura_legno(), smusso=0.003, spigoli=0.002, asse=0)

    # ================================================================ banco a testate
    def contorno_testata(y0, y1, yg):
        """Sagoma (y, z) della testata, da y0 (retro) a y1 (davanti); yg = inizio del gomito più basso davanti."""
        if tipo == "banco_a_testate_squadrate": return [(y0, 0), (y1, 0), (y1, HE), (y0, HE)]
        if tipo == "banco_a_testate_sagomate":         # retro alto, davanti a spalla arrotondata
            HG = HS + float(rr.uniform(0.2, 0.28)); rs = min(0.09, (y1 - y0) * 0.2); pts = [(y0, 0), (y1, 0), (y1, HG)]
            for a in np.linspace(0, math.pi / 2, 7): pts.append((y1 - rs + rs * math.cos(a), HG + rs * math.sin(a) * 0 + (rs - rs * math.cos(a)) * 0 + rs * math.sin(a)))
            ym = y0 + (y1 - y0) * 0.45; rq = 0.07
            pts += [(ym + rq, HG + rs)] + [(ym + rq - rq * math.sin(a), HG + rs + rq - rq * math.cos(a) + (HE - HG - rs - rq) * 0) for a in np.linspace(0, math.pi / 2, 6)][1:]
            pts += [(ym, HE - 0.05)] + [(ym - 0.05 + 0.05 * math.cos(a), HE - 0.05 + 0.05 * math.sin(a)) for a in np.linspace(0, math.pi / 2, 5)][1:] + [(y0, HE)]
            return pts
        HG = HE - float(rr.uniform(0.14, 0.2))
        if gomito == "nessuno": return [(y0, 0), (y1, 0), (y1, HE), (y0, HE)]
        return [(y0, 0), (y1, 0), (y1, HG), (yg, HG), (yg, HE), (y0, HE)]

    def maschera_faccia(y0, y1, z0, z1):
        """Intaglio della faccia esterna della testata: profondità (m) in funzione di (y, z)."""
        W, H = y1 - y0, z1 - z0; m = 0.04
        def f(y, z):
            d = np.zeros_like(y); u = y - y0; v = z - z0
            if decoro == "smussi_e_modanature":
                d += 0.004 * ((np.abs(u - m * 0.7) < 0.006) | (np.abs(u - (W - m * 0.7)) < 0.006) | (np.abs(v - (H - m * 0.7)) < 0.006)) * (v > m * 0.5)
            elif decoro == "tracerie_cieche":
                pan = (u > m) & (u < W - m) & (v > 0.12) & (v < H - m)
                d += 0.006 * pan
                n = 2 if W < 0.5 else 3; w = (W - 2 * m) / n; c = w * 0.38; Hd = (H - m - 0.12) * 0.62
                top, Hs, _ = profilo("arco_a_sesto_acuto", c, Hd)
                for i in range(n):
                    xc = m + (i + 0.5) * w; d += 0.01 * dentro(u - xc, v - 0.16, c, top, 0.0)
                    # trifoglio nella cuspide
                    zc = 0.16 + Hd - c * 0.75
                    for ox, oz in ((0, c * 0.32), (-c * 0.3, -c * 0.1), (c * 0.3, -c * 0.1)):
                        d -= 0.006 * ((np.hypot(u - xc - ox, v - zc - oz) < c * 0.26) & dentro(u - xc, v - 0.16, c, top, 0.0))
                # rosone sopra le lancette
                rc = min(W * 0.18, 0.08); zr = 0.16 + Hd + (H - m - 0.16 - Hd) / 2
                rad = np.hypot(u - W / 2, v - zr); ang = np.arctan2(v - zr, u - W / 2)
                d += 0.01 * (rad < rc * (0.75 + 0.25 * np.cos(4 * ang))) - 0.004 * (rad < rc * 0.25)
                d += 0.002 * ((np.abs(u - W / 2) < 0.008) & (v > 0.16) & (v < 0.16 + Hd * 0.9))   # montante fra le lancette
            elif decoro == "riquadri_intagliati":
                nz = 2 if H > 0.7 else 1; hz = (H - 0.12 - m) / nz
                for j in range(nz):
                    vb = 0.12 + j * hz; pan = (u > m) & (u < W - m) & (v > vb + 0.015) & (v < vb + hz - 0.015)
                    d += 0.009 * pan
                    cu, cv = W / 2, vb + hz / 2; uu, vv = (u - cu) / (W / 2 - m), (v - cv) / (hz / 2)
                    if (j + SEME) % 2 == 0:      # scudo in rilievo con una croce incisa
                        scu = (np.abs(uu) < 0.55) & (vv < 0.6) & (vv > -0.75 + 0.7 * uu ** 2 * 0 - 0.15) & (np.abs(uu) < 0.55 * np.sqrt(np.clip((vv + 0.85) / 1.45, 0, 1)) + 0.0)
                        d -= 0.009 * pan * scu
                        d += 0.003 * scu * ((np.abs(uu) < 0.06) | (np.abs(vv - 0.1) < 0.07))
                    else:                        # fogliame: quattro foglie attorno a un bottone
                        rad = np.hypot(uu, vv); ang = np.arctan2(vv, uu)
                        fo = rad < (0.55 + 0.25 * np.cos(4 * ang)) * (0.9 + 0.1 * np.cos(14 * ang)); d -= 0.008 * pan * fo
                        d += 0.003 * fo * (np.abs(np.sin(4 * ang)) < 0.08)
            return d
        return f

    def poppyhead(b, yc, z0, tt, tipo_c):
        """Giglio a tre foglie su collarino a ogiva, oppure maschera col copricapo a corna (V&A O100755). Asse della testata = X."""
        def pr(pts, x0, x1):
            bmo = LG.prisma(pts, x0, x1); me = bpy.data.meshes.new("_p"); bmo.to_mesh(me); bmo.free()
            for vtx in me.vertices: x, y, z = vtx.co; vtx.co = (z, x + yc, y + z0)
            b.from_mesh(me); bpy.data.meshes.remove(me)
        w = HP * 1.05
        pr([(-0.045, 0), (0.045, 0), (0.055, 0.03), (0.035, 0.05), (-0.035, 0.05), (-0.055, 0.03)], -tt / 2, tt / 2)      # collarino a ogiva
        if tipo_c == "poppyhead_a_giglio":    # giglio: petalo centrale a punta, due petali laterali che escono e ricadono, fascetta, stelo
            mezzo = [(0.0, 1.0), (0.07, 0.9), (0.13, 0.76), (0.15, 0.62), (0.13, 0.5), (0.09, 0.42), (0.17, 0.47), (0.29, 0.55), (0.4, 0.57), (0.48, 0.52),
                     (0.5, 0.43), (0.47, 0.34), (0.5, 0.24), (0.42, 0.3), (0.33, 0.35), (0.23, 0.33), (0.15, 0.29), (0.21, 0.27), (0.21, 0.19), (0.1, 0.17), (0.1, 0.0)]
            sag = [(x * w, z * HP + 0.04) for x, z in mezzo] + [(-x * w, z * HP + 0.04) for x, z in reversed(mezzo[1:-1])] + [(-0.1 * w, 0.04)]
            pr(sag, -tt * 0.48, tt * 0.48)
        else:   # maschera grottesca
            sfera(b, (0, yc, z0 + 0.13), 0.075, sc=(tt / 0.15, 1.0, 1.2), sud=3); sfera(b, (0, yc, z0 + 0.065), 0.05, sc=(tt / 0.1, 1.1, 0.5))
            for s in (-1, 1):
                cil(b, (0, yc + s * 0.06, z0 + 0.2), 0.014, 0.07, rot=(s * 0.45, 0, 0), lati=10, r2=0.004)          # corna del copricapo
                pr([(s * 0.05, 0.04), (s * w * 0.5, 0.1), (s * w * 0.42, 0.16), (s * 0.06, 0.1)], -tt * 0.35, tt * 0.35)  # spalle a foglie
            sfera(b, (0, yc + 0.0, z0 + 0.1), 0.02, sc=(tt / 0.04 * 0.6, 0.7, 0.6))                                  # naso

    def figura_gomito(b, x, yc, z0, rotto):
        """Animale seduto sul gomito, di profilo lungo la testata e muso verso chi entra (+Y), largo quanto la testata
        (drago o leone: V&A O176134, O176571; alto ~0,2 m). Parti fuse dalla rifusione e lisciate: zampe, cosce, petto, testa, criniera, coda."""
        tw = TT * 1.05; hf = float(rr.uniform(0.19, 0.24)); k_ = hf / 0.22; leone = (SEME % 2 == 0)
        E_ = lambda cy, cz, rx, ry, rz, sud=2: sfera(b, (x, yc + cy * k_, z0 + cz * k_), 1.0, sc=(rx, ry * k_, rz * k_), sud=sud)
        E_(0.0, 0.012, tw * 0.5, 0.07, 0.016)                                     # zoccolo
        if rotto:                                                                  # moncone dopo la perdita (V&A O100755)
            E_(-0.02, 0.04, tw * 0.42, 0.045, 0.035); return
        for s_ in (-1, 1):                                                         # cosce ai due lati
            sfera(b, (x + s_ * tw * 0.22, yc - 0.025 * k_, z0 + 0.05 * k_), 1.0, sc=(tw * 0.26, 0.045 * k_, 0.04 * k_), sud=2)
            cil(b, (x + s_ * tw * 0.2, yc + 0.03 * k_, z0 + 0.06 * k_), 0.012 * k_, 0.1 * k_, rot=(0.12, 0, 0), lati=10)   # zampe davanti
            sfera(b, (x + s_ * tw * 0.2, yc + 0.04 * k_, z0 + 0.018 * k_), 1.0, sc=(0.016 * k_, 0.024 * k_, 0.012 * k_))     # piedi
        E_(-0.005, 0.1, tw * 0.36, 0.04, 0.06)                                    # petto dritto
        E_(0.01, 0.15, tw * 0.28, 0.03, 0.035)                                    # collo
        E_(0.02, 0.185, tw * 0.33, 0.038, 0.032, 3)                               # testa
        E_(0.055, 0.175, tw * 0.2, 0.025, 0.018)                                  # muso
        if leone:
            for a_ in np.linspace(0, 2 * math.pi, 11, endpoint=False):           # criniera a ciocche
                sfera(b, (x + math.cos(a_) * tw * 0.34, yc + 0.0 * k_, z0 + (0.18 + math.sin(a_) * 0.04) * k_), 1.0, sc=(0.014, 0.022 * k_, 0.016 * k_))
        else:
            for s_ in (-1, 1): cil(b, (x + s_ * tw * 0.16, yc + 0.005 * k_, z0 + 0.225 * k_), 0.008 * k_, 0.04 * k_, rot=(-0.5, s_ * 0.3, 0), lati=8, r2=0.001)   # corna
            for i in range(5): sfera(b, (x, yc - (0.01 + 0.012 * i) * k_, z0 + (0.15 - 0.012 * i) * k_), 0.009 * k_)          # cresta
        for s_ in (-1, 1): sfera(b, (x + s_ * tw * 0.27, yc + 0.0, z0 + 0.21 * k_), 0.009 * k_)              # orecchie
        for i, t in enumerate(np.linspace(0, 1, 9)):                              # coda che gira attorno alla coscia
            a_ = math.pi * (0.6 + 1.1 * t); sfera(b, (x + tw * 0.3 * math.sin(a_ * 0.6), yc + (-0.06 + 0.07 * math.cos(a_)) * k_, z0 + (0.025 + 0.02 * t) * k_), (0.011 - 0.005 * t) * k_)

    def banco(k, yc, r):
        y0 = yc - DS / 2 - 0.06 - (0.03 if schienale != "nessuno" else 0); y1 = y0 + WT
        yg = y0 + (y1 - y0) * float(r.uniform(0.55, 0.65))
        pm_rotto = cima.startswith("poppyhead") and segno_banco("poppyhead_mancante", r)
        fig_rotta = gomito == "figura_sul_gomito" and segno_banco("figura_mancante", r)
        volto = segno_banco("volto_scalpellato", r) and (cima == "poppyhead_a_maschera" or gomito == "figura_sul_gomito")
        SEGNI[f"banco_{k + 1}"] = {"poppyhead_mancante": bool(pm_rotto), "figura_mancante": bool(fig_rotta), "volto_scalpellato": bool(volto)}
        cont = contorno_testata(y0, y1, yg)
        for sx in (-1, 1):
            xa, xb = (L / 2 - TT, L / 2) if sx > 0 else (-L / 2, -L / 2 + TT)
            xo = xb if sx > 0 else xa                              # faccia esterna
            mf = maschera_faccia(y0, y1, ZP, ZP + HE)
            def bm_testata(b, xa=xa, xb=xb, sx=sx):
                bmo = LG.prisma(cont, 0, 1); me = bpy.data.meshes.new("_t"); bmo.to_mesh(me); bmo.free()
                for vtx in me.vertices: y, z, t = vtx.co; vtx.co = (xa + t * (xb - xa), y, z + ZP)
                b.from_mesh(me); bpy.data.meshes.remove(me)
                if tipo == "banco_a_testate_squadrate":   # cimasa modanata che sporge
                    cubo(b, (sx * (L / 2 - TT / 2), (y0 + y1) / 2, ZP + HE + 0.02), (TT + 0.03, WT + 0.03, 0.04))
                if gomito == "gomito_a_contrafforte":       # contrafforte modanato sulla faccia esterna, sotto il gomito
                    for zz, dz, ex_ in ((ZP + HE - 0.2, 0.18, 0.02), (ZP + HE - 0.32, 0.1, 0.035)):
                        cubo(b, (xo + sx * ex_ / 2, y1 - 0.03, zz), (ex_, 0.05, dz))
            def inc(P, N, mf=mf, xo=xo, sx=sx):
                faccia_e = (np.abs(P[:, 0] - xo) < 0.004) & (sx * N[:, 0] > 0.6)
                d = mf(P[:, 1], P[:, 2]); P[faccia_e, 0] -= sx * d[faccia_e]
                # graffiti: iniziali e tacche incise sulla faccia interna, sotto la cimasa
                return P
            def incavi(P, N, mf=mf, xo=xo):
                fe = np.abs(P[:, 0] - xo) < 0.02; d = mf(P[:, 1], P[:, 2]); return (fe & (d > 0.005)).astype(float) * smooth(0.005, 0.012, d)
            luc = lambda P, N: smooth(ZP + HE - 0.02, ZP + HE + 0.04, P[:, 2]) * 0.8
            parte(f"testata_{k + 1}_{'dx' if sx > 0 else 'sx'}", unito(bm_testata), 0.003, "legno", extra=pittura_legno(incavi, luc), smusso=0.004, spigoli=0.003, incidi=inc, asse=2)
            if cima.startswith("poppyhead"):
                def bm_pop(b, sx=sx):
                    if pm_rotto: cubo(b, (sx * (L / 2 - TT / 2), (y0 + yg) / 2, ZP + HE + 0.025), (TT * 0.85, 0.09, 0.05))
                    else: poppyhead(b, (y0 + yg) / 2, ZP + HE - 0.005, TT * 0.95, cima)
                def frattura(P, N, sx=sx):
                    if pm_rotto:            # legno spezzato lungo la fibra: cima a schegge verticali
                        top = P[:, 2] > ZP + HE + 0.03
                        P[top, 2] += 0.025 * np.clip(rumore_valori(P[top] * np.array([1, 3, 0.3]), 30, 3, SEME + k), -1, 1)
                    if volto and cima == "poppyhead_a_maschera":     # muso spianato a scalpello
                        m = (P[:, 2] > ZP + HE + 0.07) & (P[:, 2] < ZP + HE + 0.17) & (sx * (P[:, 0] - sx * (L / 2 - TT / 2)) > TT * 0.18)
                        P[m, 0] = sx * (L / 2 - TT / 2) + sx * TT * 0.18 + 0.004 * rumore_valori(P[m], 60, 2, SEME)
                    return P
                if cima.startswith("poppyhead"):
                    P_off = np.array([sx * (L / 2 - TT / 2), 0, 0])
                    def pos_pop(P, sx=sx): P[:, 0] += sx * (L / 2 - TT / 2); return P
                    parte(f"poppyhead_{k + 1}_{'dx' if sx > 0 else 'sx'}", unito(bm_pop), 0.0025, "legno", extra=pittura_legno(lambda P, N: smooth(-0.2, 0.6, -rumore_valori(P, 25, 2, 4)) * 0.4,
                          lambda P, N: smooth(ZP + HE + HP * 0.6, ZP + HE + HP, P[:, 2]) * 0.6), smusso=0.009, spigoli=0.0025, locale=frattura, posa=pos_pop, asse=2, liscio=3)
            if gomito == "figura_sul_gomito":
                HG = cont[2][1]
                def frattura_f(P, N, sx=sx):
                    if volto and not fig_rotta:
                        m = (P[:, 1] > (y1 + yg) / 2 + 0.04) & (P[:, 2] > ZP + HG + 0.14); P[m, 1] = (y1 + yg) / 2 + 0.04 + 0.003 * rumore_valori(P[m], 60, 2, SEME + 1)
                    if fig_rotta:
                        top = P[:, 2] > ZP + HG + 0.03; P[top, 2] += 0.02 * np.clip(rumore_valori(P[top], 40, 3, SEME + k + 9), -1, 1)
                    return P
                parte(f"figura_{k + 1}_{'dx' if sx > 0 else 'sx'}", unito(lambda b, sx=sx: figura_gomito(b, sx * (L / 2 - TT / 2), (y1 + yg) / 2, ZP + HG - 0.005, fig_rotta)),
                      0.0022, "legno", extra=pittura_legno(lambda P, N: smooth(-0.1, 0.6, -rumore_valori(P, 40, 2, 5)) * 0.5), smusso=0.0, spigoli=0.0015, locale=frattura_f, asse=2, liscio=5)
        # seduta, incastrata 1 cm nelle testate
        sc_ = (REG["segni"]["seduta_consumata"]["intensita"][1] * r.random()) * USURA
        gk = int(r.integers(0, 3)) if R.cursori.get("eta", 1) > 0 else 0
        def usura_sed(P, N):
            top = P[:, 2] > ZP + HS - 0.004
            for i in range(max(1, int(L / 0.55))):
                xk = -L / 2 + 0.35 + i * 0.55 + 0.06 * math.sin(i * 5.3 + k)
                P[top, 2] -= sc_ * np.exp(-((P[top, 0] - xk) / 0.16) ** 2) * np.exp(-((P[top, 1] - yc) / 0.1) ** 2)
            P[top, 2] -= 0.002 * USURA * np.exp(-((P[top, 1] - (yc + DS / 2)) / 0.02) ** 2)
            rg = np.random.default_rng(SEME * 7 + k)
            for g in range(gk):                    # graffiti: tacche e croci incise col coltello
                gx, gy = float(rg.uniform(-L / 2 + 0.3, L / 2 - 0.3)), yc + float(rg.uniform(-0.06, 0.06)); ga = float(rg.uniform(0, math.pi))
                for aa in (ga, ga + math.pi / 2):
                    du = (P[top, 0] - gx) * math.cos(aa) + (P[top, 1] - gy) * math.sin(aa); dv = -(P[top, 0] - gx) * math.sin(aa) + (P[top, 1] - gy) * math.cos(aa)
                    P[top, 2] -= 0.0018 * ((np.abs(dv) < 0.0025) & (np.abs(du) < 0.025))
            return P
        SEGNI[f"banco_{k + 1}"]["graffiti"] = gk
        luc = lambda P, N: smooth(0.02, 0.0, np.abs(P[:, 1] - yc - DS / 2 + 0.01)) * smooth(ZP + HS - 0.02, ZP + HS, P[:, 2]) * 0.8
        parte(f"seduta_{k + 1}", unito(lambda b: cubo(b, (0, yc, ZP + HS - TS / 2), (2 * XI + 0.02, DS, TS))), 0.0035, "legno", extra=pittura_legno(lucido=luc), smusso=0.003, spigoli=0.0025, locale=usura_sed, asse=0)
        parte(f"traversa_sotto_{k + 1}", unito(lambda b: cubo(b, (0, yc - DS / 2 + 0.04, ZP + HS - TS - 0.04), (2 * XI + 0.02, 0.03, 0.07))), 0.0035, "legno", extra=pittura_legno(), smusso=0.002, asse=0)
        yb = y0 + 0.035                                        # piano dello schienale
        if schienale == "traversa_singola":
            parte(f"schienale_{k + 1}", unito(lambda b: cubo(b, (0, yb, ZP + HS + 0.3), (2 * XI + 0.02, 0.045, 0.08))), 0.0035, "legno", extra=pittura_legno(), smusso=0.004, spigoli=0.003, asse=0)
        elif schienale in ("schienale_a_tavole", "schienale_traforato"):
            zt = min(ZP + HE - 0.03, ZP + HS + 0.45)
            nt_ = max(3, int(2 * XI / 0.28)); zt_tav = (zt - 0.13) if schienale == "schienale_traforato" else zt - 0.08
            for i in range(nt_):      # tavole verticali a giunti
                xa_ = -XI + i * 2 * XI / nt_; xb_ = xa_ + 2 * XI / nt_ - 0.003
                parte(f"tavola_schienale_{k + 1}_{i + 1}", unito(lambda b, xa_=xa_, xb_=xb_: cubo(b, ((xa_ + xb_) / 2, yb, (ZP + HS + zt_tav) / 2), (xb_ - xa_, 0.022, zt_tav - ZP - HS))),
                      0.003, "legno", extra=pittura_legno(), smusso=0.002, spigoli=0.002, asse=2)
            if schienale == "schienale_traforato":     # fascia traforata a quadrilobi (fori veri: celle da 1 cm)
                zf0, zf1 = zt - 0.13, zt - 0.03; nq = max(4, int(2 * XI / 0.14)); wq = 2 * XI / nq
                def fascia(b):
                    xs = np.arange(-XI + 0.005, XI, 0.01); zs = np.arange(zf0 + 0.005, zf1, 0.01)
                    for xx in xs:
                        uq = ((xx + XI) % wq) / wq - 0.5
                        for zz in zs:
                            vq = (zz - (zf0 + zf1) / 2) / (zf1 - zf0)
                            q = min(math.hypot(uq - ox, vq * 1.0 - oy) for ox, oy in ((0.17, 0), (-0.17, 0), (0, 0.2), (0, -0.2)))
                            if q > 0.17 or abs(vq) > 0.42: cubo(b, (xx, yb, zz), (0.0105, 0.022, 0.0105))
                parte(f"fascia_traforata_{k + 1}", unito(fascia), 0.003, "legno", extra=pittura_legno(), smusso=0.0, spigoli=0.0015, asse=0)
            parte(f"cimasa_{k + 1}", unito(lambda b: cubo(b, (0, yb, zt - 0.01), (2 * XI + 0.02, 0.05, 0.05)), lambda b: cubo(b, (0, yb, zt - 0.05), (2 * XI + 0.02, 0.035, 0.03))),
                  0.003, "legno", extra=pittura_legno(lucido=lambda P, N: smooth(zt - 0.02, zt + 0.015, P[:, 2]) * 0.8), smusso=0.004, spigoli=0.003, asse=0)
            if mensola == "mensola_dietro":
                parte(f"mensola_{k + 1}", unito(lambda b: cubo(b, (0, y0 - 0.06, ZP + HS + 0.28), (2 * XI + 0.02, 0.13, 0.022)),
                                                *[lambda b, xx=xx: cubo(b, (xx, y0 - 0.03, ZP + HS + 0.22), (0.025, 0.06, 0.1)) for xx in (-XI * 0.5, XI * 0.5)]),
                      0.003, "legno", extra=pittura_legno(), smusso=0.002, spigoli=0.002, asse=0)
        if inginocchiatoio == "asse_bassa":
            parte(f"inginocchiatoio_{k + 1}", unito(lambda b: cubo(b, (0, y1 - 0.08, ZP + 0.12), (2 * XI + 0.02, 0.14, 0.03))), 0.0035, "legno",
                  extra=pittura_legno(lucido=lambda P, N: smooth(ZP + 0.12, ZP + 0.135, P[:, 2]) * 0.5), smusso=0.003, spigoli=0.003, asse=0)
        return y0, y1

    rb = R.caso("banchi")
    Y0s = []
    for k in range(NF):
        yc = -k * PASSO
        r = np.random.default_rng([SEME, k])
        if GAMBE: panca_a_gambe(k, yc, r); Y0s.append((yc - DS / 2 - 0.1, yc + DS / 2 + 0.1))
        elif TESTATE: Y0s.append(banco(k, yc, r))
    if pedana == "pedana_di_assi" and Y0s:
        ya, yb_ = min(a for a, _ in Y0s) - 0.05, max(b for _, b in Y0s) + 0.25; na = max(3, int((yb_ - ya) / 0.24))
        for i in range(na):
            a_ = ya + i * (yb_ - ya) / na; b_ = a_ + (yb_ - ya) / na - 0.004
            parte(f"pedana_asse_{i + 1}", unito(lambda b, a_=a_, b_=b_: cubo(b, (0, (a_ + b_) / 2, ZP / 2), (L + 0.12, b_ - a_, ZP))), 0.004, "legno",
                  extra=pittura_legno(lucido=lambda P, N: smooth(0.3, 0.0, np.abs(P[:, 0]) - L / 2 + 0.3) * 0), smusso=0.003, spigoli=0.003, asse=0)

    # ================================================================ oggetti appoggiati
    ZS = ZP + HS
    if oggetti == "libro_aperto":
        x_ = float(rr.uniform(-L / 4, L / 4))
        parte("libro", unito(lambda b: cubo(b, (x_, 0, ZS + 0.012), (0.34, 0.24, 0.024)), lambda b: cubo(b, (x_ - 0.085, 0, ZS + 0.027), (0.16, 0.22, 0.008)), lambda b: cubo(b, (x_ + 0.085, 0, ZS + 0.027), (0.16, 0.22, 0.008))),
              0.002, "cuoio", lin(np.array([0.32, 0.16, 0.08])), lambda P, N, c: np.where((P[:, 2] > ZS + 0.028)[:, None], lin(np.array([0.85, 0.8, 0.66])), c))
    elif oggetti == "cuscino_da_ginocchio":
        x_ = float(rr.uniform(-L / 4, L / 4)); zc = (ZP + 0.135 + 0.03) if inginocchiatoio == "asse_bassa" else ZP + 0.04; yk = (Y0s[0][1] - 0.08) if (inginocchiatoio == "asse_bassa" and Y0s) else DS / 2 + 0.25
        parte("cuscino", unito(lambda b: sfera(b, (x_, yk, zc), 0.1, sc=(1.6, 1.2, 0.35), sud=3)), 0.004, "tessuto", lin(np.array([0.45, 0.12, 0.1])), PL.pittura_tessuto(lin(np.array([0.45, 0.12, 0.1])), SEME)[1])
    elif oggetti == "berretto_e_bastone":
        x_ = float(rr.uniform(-L / 3, L / 3))
        parte("berretto", unito(lambda b: sfera(b, (x_, 0.02, ZS + 0.03), 0.09, sc=(1.0, 1.0, 0.45), sud=3)), 0.003, "tessuto", lin(np.array([0.3, 0.26, 0.2])), PL.pittura_tessuto(lin(np.array([0.3, 0.26, 0.2])), SEME)[1])
        parte("bastone", unito(lambda b: cil(b, (L / 2 + 0.05 - (TT if TESTATE else 0) - 0.06, DS / 2 + 0.05, 0.62), 0.014, 1.25, rot=(0.25, 0, 0), lati=8)), 0.003, "legno", extra=pittura_legno(), asse=2)
    elif oggetti == "candela_su_bugia":
        x_ = float(rr.uniform(-L / 3, L / 3))
        parte("bugia", unito(lambda b: tornio(b, [(0, 0.06), (0.01, 0.06), (0.015, 0.02), (0.03, 0.02), (0.04, 0.025)], c=(x_, 0, ZS))), 0.002, "metallo", lin(np.array([0.25, 0.22, 0.18])), None)
        parte("candela", unito(lambda b: cil(b, (x_, 0, ZS + 0.1), 0.012, 0.13, lati=12)), 0.0015, "cera", lin(np.array([0.9, 0.84, 0.66])), None)

    PL.materiali_finali()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, PEZZO + ".blend"))
    G_ = REG["variabili"]["gruppi"]
    valori = {"tipo": tipo, "file": file_, "schienale": schienale, "mensola_libri": mensola, "inginocchiatoio": inginocchiatoio, "pedana": pedana,
              "decoro_testata": decoro, "cima_testata": cima, "gomito": gomito, "oggetti": oggetti, "legno": legno_id, "pietra": pietra, "finitura": finitura}
    nonsi = {"decoro_testata", "cima_testata", "gomito", "inginocchiatoio"} if not TESTATE else set()
    R.registro["variabili"] = {k: {"variabile": G_[k], "valore": v, "stato": "non si applica" if (k in nonsi or (k == "pietra" and not PIETRA_T) or (k == "legno" and PIETRA_T)) else "costruito", "valori_non_costruibili": []} for k, v in valori.items()}
    R.registro["scelte"].update(valori); R.registro["misure"].update(misure); R.registro["segni"].update({"per_banco": SEGNI})
    t_ = lambda s: (s or "").replace("_", " ")
    danni = []
    for kk, s in SEGNI.items():
        if isinstance(s, dict):
            danni += [f"{kk.replace('banco_', 'b')}: {t_(n)}" for n, v in s.items() if v and n != "graffiti"]
    righe = [f"{t_(tipo)} · {t_(file_)} · L {L:.2f} m · seduta {HS:.2f} m", f"schienale: {t_(schienale)}" + (f" · mensola" if mensola != "nessuna" else "") + (f" · inginocchiatoio" if inginocchiatoio != "nessuno" else "") + (" · pedana" if ZP else ""),
             (f"testata {HT:.2f} m · {t_(decoro)} · {t_(cima)} · {t_(gomito)}" if TESTATE else f"{t_(pietra if PIETRA_T else legno_id)} · {t_(finitura)}"), ", ".join(danni[:3]) or (t_(oggetti) if oggetti != "niente" else "")]
    ytot = DS / 2 + 0.3 - min([a for a, _ in Y0s] or [-DS / 2]) + 0.1
    json.dump({"seme": SEME, "tipo": tipo, "regole": R.registro, "avvisi": list(R.avvisi), "righe_pezzo": righe, "ingombro_m": [round(L + 0.2, 2), round(ytot, 2), round(max(HT, HS + 0.5), 2)],
               "difetti": LG.DIFETTI, "agganci": {"origine": "centro della seduta della prima fila, a terra; chi siede guarda +Y", "passo_file_m": round(PASSO, 3), "file": NF,
                                                   "al_muro": bool(PIETRA_T)}},
              open(os.path.join(OUT, PEZZO + ".json"), "w"), indent=1, ensure_ascii=False, default=float)
    print("PANCA OK", tipo, file_, schienale, mensola, inginocchiatoio, pedana, decoro, cima, gomito, oggetti)
