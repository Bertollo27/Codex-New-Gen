# Altare di chiesa di villaggio (G4 luoghi sacri, villaggio medievale, 25/12).
# Uso a sé:  python3 altare.py SEME CARTELLA     (SCHEDE='{"tipo":"cassa_con_arcatelle","lusso":0.7}', SOLO_PEZZO=1 senza muro e pavimento)
#   -> CARTELLA/altare.blend + altare.json (registro: scelte, misure, variabili con stato, segni, righe dell'etichetta, agganci)
# Struttura minima nel codice: basamento del tipo, mensa con bordo, croci e sepolcro, gradini, cose sopra, dietro e attorno.
# Frequenze, «sposta» del lusso e coerenze: ricerca-reale/schede-variabili/altare.json; misure, segni e tinte: regole/altare.json.
# Misure vere: mense di Castor (1,98 × 0,91 m, smussata su tre lati e dritta sul lato del muro, rotta in tre pezzi),
# Larling (2,44 m, spessa 0,15 m, croci di 5,7 cm), Asthall (altare laterale 0,86 × 0,58 m), St Teilo (erosa dal calpestio).
# Coordinate: l'altare guarda verso -Y (fronte a y = -D/2), centro in x = 0, pavimento della navata a z = 0;
# «sinistra/destra» sono quelle dell'altare (di chi ci sta dietro guardando la navata): la sua destra è -X... qui non servono lati.
import math, os, sys, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

if __name__ == "__main__":
    import bpy, bmesh
    import legno as LG                                   # azzera la scena e prepara i materiali
    from legno import rumore, smooth, mescola, lin
    import pietra_lavorata as PL
    from pietra_lavorata import parte, cubo, sfera, cil, tornio, unito, anello
    from muro import faccia
    import muro_facce as MF
    from porta import lastra, griglia, _variabile, profilo, dentro
    from schede import RegoleSchede, fattore_sposta
    from regole import RICERCA, CARTELLA_REGOLE
    SEME, OUT = int(sys.argv[-2]), sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
    _sc = json.loads(os.environ.get("SCHEDE", "{}") or "{}")
    SOLO = os.environ.get("SOLO_PEZZO") == "1"
    R = RegoleSchede("altare", SEME, lusso=_sc.get("lusso"))
    SC = {**R._scelte, **{k: v for k, v in _sc.items() if k != "lusso"}}
    REG = json.load(open(os.path.join(CARTELLA_REGOLE, "altare.json"), encoding="utf-8")); TIN = REG["tinte"]
    sv = json.load(open(os.path.join(RICERCA, "schede-variabili", "altare.json"), encoding="utf-8")); CM = sv.get("caso_medio", "")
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

    # ================================================================ scelte (con le coerenze della scheda)
    tipo = estrai("tipo", "forma_base", "tipo")
    posizione = estrai("posizione", "forma_base", "posizione")
    bordo = estrai("bordo_mensa", "struttura", "bordo_mensa", pesi={"smusso_sotto_tre_lati": 0.0 if posizione == "staccato" else 1.6, "smusso_tutto_attorno": 1.0 if posizione == "staccato" else 0.4})
    if tipo == "tavola_di_legno": croci = "pietra_sacra_incassata"
    else: croci = estrai("croci", "struttura", "croci", escludi=("pietra_sacra_incassata",))
    sepolcro = estrai("sepolcro", "struttura", "sepolcro", escludi=("finestrella_nella_fronte",) if tipo in ("mensa_su_pilastrini", "mensa_su_due_spalle", "tavola_di_legno", "mensa_su_fusto") else ())
    gradini = estrai("gradini", "struttura", "gradini")
    tovaglie = estrai("tovaglie", "sopra_addosso", "tovaglie")
    frontale = estrai("frontale", "sopra_addosso", "frontale", pesi={"nessuno": 4.0} if tipo == "cassa_con_arcatelle" else None,
                      escludi=("tavola_dipinta",) if tipo in ("mensa_su_pilastrini", "mensa_su_fusto") and False else ())
    colore = estrai("colore_liturgico", "sopra_addosso", "colore_liturgico")
    croce = estrai("croce", "sopra_addosso", "croce")
    candelieri = estrai("candelieri", "sopra_addosso", "candelieri")
    candele = estrai("candele", "sopra_addosso", "candele") if candelieri != "nessuno" else None
    dietro = estrai("dietro", "sopra_addosso", "dietro", escludi=("croce_dipinta_appesa", "dossale_dipinto", "trittico_ad_ante") if posizione == "staccato" and False else
                    (("croce_dipinta_appesa",) if posizione == "staccato" else ()))
    oggetti = estrai("oggetti", "sopra_addosso", "oggetti")
    vicini = estrai("vicini", "attorno", "vicini")
    pietra = estrai("pietra", "materiali_finitura_decoro", "pietra")
    finitura = estrai("finitura_basamento", "materiali_finitura_decoro", "finitura_basamento") if tipo == "blocco_in_muratura" else "pietra_a_vista"
    legno_id = estrai("legno", "materiali_finitura_decoro", "legno")
    LGM = PL.materiale("legno-" + legno_id); PI = PL.materiale(PL.PIETRE.get(pietra, "pietra-calcare-chiaro"))
    LG.imposta(SEME, R.cursori, LGM)
    rm = R.caso("misure")
    def M(n): return R.misura(n)
    L = M("lungo_laterale") if posizione == "altare_laterale" else M("lungo")
    D = M("profondo") * (0.8 if posizione == "altare_laterale" else 1.0)
    if tipo == "tavola_di_legno": D = min(D, 0.85)
    Hm = M("alto") - (0.04 if gradini != "nessuno" else 0.0); T = M("mensa_spessa") if tipo != "tavola_di_legno" else 0.045
    SP = M("sporto_mensa") if tipo not in ("tavola_di_legno",) else 0.03
    CH = {"smusso_sotto_tre_lati": 0.6, "smusso_tutto_attorno": 0.6, "cavetto_modanato": 0.75, "spigolo_vivo": 0.0}[bordo] * T
    tre = bordo == "smusso_sotto_tre_lati"
    ADD = posizione in ("addossato_al_muro", "altare_laterale")
    # ---- segni
    ROTTA = R.segno("mensa_rotta_ricomposta") if tipo != "tavola_di_legno" else None
    N_SCH = R.conta("spigoli_scheggiati") if tipo != "tavola_di_legno" else 0
    EROSA = R.segno("superficie_erosa") if tipo != "tavola_di_legno" else None
    if croci == "consumate_quasi_invisibili" and not EROSA: EROSA = 0.5; R.registro["segni"]["superficie_erosa"] = {"intensita": 0.5, "motivo": "croci quasi invisibili: mensa consumata"}
    CERA = R.segno("cera_colata") if candelieri != "nessuno" else None
    FUMO = R.segno("fumo_di_candela") if candelieri != "nessuno" else None
    SCROSTA = R.segno("intonaco_scrostato") if finitura.startswith("intonaco") else None
    SBIADITO = R.segno("frontale_sbiadito") if frontale in ("paliotto_di_stoffa", "paliotto_ricamato_con_frangia", "tavola_dipinta") else None
    TARLO = R.segno("tarlo")
    rr = R.caso("dettagli")

    # ================================================================ quote
    ALZ = M("gradino_alzata"); OLTRE = M("predella_oltre_fronte")
    if gradini == "nessuno": ZB = 0.0
    elif gradini == "predella_di_legno": ZB = 0.14
    elif gradini == "un_gradino_di_pietra": ZB = ALZ
    else: ZB = 2 * ALZ
    ZM = ZB + Hm                                   # piano della mensa
    YF, YB = -D / 2, D / 2                         # fronte e retro della mensa
    YM = YB + (0.02 if ADD else float(rm.uniform(0.6, 1.0)))     # faccia del muro di fondo
    WS = L + 0.7 + (0.25 if gradini == "due_gradini" else 0)    # larghezza dei gradini
    WF = max(L + 2.2, 3.6)                         # pavimento attorno
    YFS = YF - OLTRE - (0.32 if gradini == "due_gradini" else 0) - 0.7   # davanti della scena
    HMURO = 3.6
    misure = {"lungo": round(L, 3), "profondo": round(D, 3), "alto_dal_gradino": round(Hm, 3), "mensa_spessa": round(T, 3), "sporto": round(SP, 3),
              "piano_mensa_z": round(ZM, 3), "gradini_z": round(ZB, 3)}

    # ================================================================ facce a griglia (basamenti, gradini, muro, pavimento)
    TEX_CONCI = {"concio_h": float(rm.uniform(0.18, 0.27)), "concio_w_su_h": float(rm.uniform(1.4, 2.2)), "giunto_su_h": 0.06, "rilievo_su_h": 0.06, "pietra": PI}
    def tex_basamento(Lx, Hx, seme, du=0.005, arcate=None):
        tx = TEX_CONCI if tipo == "blocco_in_muratura" else {**TEX_CONCI, "concio_h": float(np.clip(Hx * 0.5, 0.15, 0.45)), "concio_w_su_h": 1.3 if tipo == "mensa_su_due_spalle" else 2.2, "giunto_su_h": 0.012, "rilievo_su_h": 0.012}
        for _ in range(6):       # facce strette: con pochi conci muro.faccia non trova i 5 vicini, si rimpiccioliscono i conci
            try: U, V, dep, col = faccia(Lx, Hx, seme, tx, du=du, corsi="filari"); break
            except IndexError: tx = {**tx, "concio_h": tx["concio_h"] * 0.75, "concio_w_su_h": max(1.2, tx["concio_w_su_h"] * 0.8)}
        if arcate:            # arcatelle cieche: fondo incassato, colonnine e archi a sesto acuto
            n = max(2, int(round(Lx / 0.36))); w = Lx / n; c = w * 0.36; Hd = Hx * 0.82
            top, Hs, _ = profilo("arco_a_sesto_acuto", c, Hd)
            m = np.zeros_like(U)
            for i in range(n):
                xc = (i + 0.5) * w; m = np.maximum(m, dentro(U - xc, V, c, top, 0.08 * Hx).astype(float))
            from scipy.ndimage import gaussian_filter
            ms = gaussian_filter(m, 1.2); dep = dep - 0.03 * ms; col = col * (1 - 0.28 * ms[..., None])
            cap = (np.abs(V - Hs) < 0.012) & (gaussian_filter(m, 4) > 0.05) & (m < 0.5)        # capitelli delle colonnine
            dep = dep + 0.006 * cap; base_ = (V < 0.08 * Hx); dep = dep + 0.008 * base_
        if finitura.startswith("intonaco"):
            dep, col = MF.intonaca(U, V, dep, col, seme + 7, TIN["intonaco"], 0.012, buchi=SCROSTA or 0.0)
            dep, col = MF.scialbo(U, V, dep, col, seme + 8, TIN["intonaco"], consumo=0.25 * USURA)
            if finitura == "intonaco_dipinto_a_finto_drappo":     # drappo dipinto: pieghe verticali, orlo, filetto rosso
                fold = 0.5 + 0.5 * np.sin(U * 2 * math.pi / 0.11 + 0.6 * np.sin(V * 5))
                dc = lin(np.array(TIN["colori_liturgici"][colore if colore != "bianco" else "rosso"])) * 0.95
                dr = (V < Hx - 0.06) & (V > 0.04)
                cd = dc * (0.7 + 0.5 * fold[..., None]); cd = np.where(((V % 0.18) < 0.012)[..., None] & ((U % 0.22) < 0.1)[..., None], lin(np.array(TIN["oro"])) * 0.7, cd)
                col = np.where(dr[..., None], col * 0.15 + cd * 0.85, col)
                fil = np.abs(V - (Hx - 0.05)) < 0.008; col = np.where(fil[..., None], lin(np.array(TIN["rosso_dipinto"])), col)
        return U, V, dep, col
    def scatola_facce(nome, x0, x1, y0, y1, z0, z1, tex, retro=True, du=0.005, arcate_fronte=False):
        Lx, Ly, Hz = x1 - x0, y1 - y0, z1 - z0; out = []
        facce = [("fronte", Lx, lambda U, V, d: np.stack([x0 + U, y0 - d, z0 + V], -1), arcate_fronte),
                 ("sx", Ly, lambda U, V, d: np.stack([x0 - d, y1 - U, z0 + V], -1), arcate_fronte),
                 ("dx", Ly, lambda U, V, d: np.stack([x1 + d, y0 + U, z0 + V], -1), arcate_fronte)]
        if retro: facce.append(("retro", Lx, lambda U, V, d: np.stack([x1 - U, y1 + d, z0 + V], -1), False))
        for k, (n, Lw, posa, arc) in enumerate(facce):
            U, V, dep, col = tex(Lw, Hz, SEME * 31 + k * 7 + sum(map(ord, nome)), du, arc)
            o = lastra(f"{nome}_{n}", U, V, dep, col, posa, 0.35, ruvido=0.9); out.append(o)
        return out
    def faccia_orizzontale(nome, x0, x1, y0, y1, z, P_, seme, du=0.006, consumo=None):
        U, V, dep, col = faccia(x1 - x0, y1 - y0, seme, P_, du=du, corsi="filari")
        if consumo is not None: dep = dep - consumo(U + x0, V + y0); col = col * (1 + 0.6 * np.clip(consumo(U + x0, V + y0) / 0.008, 0, 1)[..., None] * 0.15)
        return lastra(nome, U, V, dep, col, lambda U, V, d: np.stack([x0 + U, y0 + V, z + d], -1), 0.3, ruvido=0.9)

    # ================================================================ muro di fondo e pavimento (contesto; SOLO_PEZZO li toglie)
    if not SOLO:
        U, V, dep, col = faccia(WF, HMURO, SEME * 7 + 1, {**TEX_CONCI, "concio_h": 0.26, "concio_w_su_h": 1.7, "rilievo_su_h": 0.08}, du=0.008)
        dep, col = MF.intonaca(U, V, dep, col, SEME + 3, TIN["intonaco"], 0.014, buchi=0.08 * ETA)
        dep, col = MF.scialbo(U, V, dep, col, SEME + 4, TIN["intonaco"], consumo=0.15)
        MURO_COL = col; MURO_UV = (U, V)
        lastra("muro_di_fondo", U, V, dep, col, lambda U, V, d: np.stack([U - WF / 2, YM + 0.0 - d, V], -1), 0.25, ruvido=0.92)
        faccia_orizzontale("pavimento", -WF / 2, WF / 2, YFS, YM, 0.0, {**TEX_CONCI, "concio_h": float(rm.uniform(0.38, 0.55)), "concio_w_su_h": 1.3, "giunto_su_h": 0.012, "rilievo_su_h": 0.007}, SEME * 5 + 2, du=0.008)

    # ================================================================ gradini
    def consumo_gradino(x, y, yfr, intens):
        return intens * np.exp(-(x / 0.5) ** 2) * np.exp(-((y - (yfr + 0.22)) / 0.2) ** 2)
    if gradini == "predella_di_legno":
        n_ass = max(4, int(round((YM - (YF - OLTRE)) / 0.2))); ly = (YM - (YF - OLTRE)) / n_ass
        for i in range(n_ass):
            y0 = YF - OLTRE + i * ly
            def _pa(P, y0=y0): P[:, 1] += y0 + ly / 2; P[:, 2] += ZB - 0.016; return P
            bm = LG.prisma([(-WS / 2, -ly / 2 + 0.002), (WS / 2, -ly / 2 + 0.002), (WS / 2, ly / 2 - 0.002), (-WS / 2, ly / 2 - 0.002)], -0.016, 0.016)
            incidi = None
            if TARLO:
                def incidi(P, N, s=i):
                    rt = np.random.default_rng(SEME + s); fori = rt.uniform([-WS / 2, -ly / 2], [WS / 2, ly / 2], (int(40 * TARLO), 2))
                    from scipy.spatial import cKDTree
                    d, _ = cKDTree(fori).query(P[:, :2]); P[:, 2] -= 0.002 * (d < 0.0018) * (P[:, 2] > 0.01); return P
            parte(f"predella_asse_{i + 1:02d}", bm, 0.004, "legno", posa=_pa, smusso=0.002, spigoli=0.0015, asse=0, incidi=incidi)
        for s in (-1, 1):       # fianchi della pedana
            bm = LG.prisma([(-0.012, YF - OLTRE), (0.012, YF - OLTRE), (0.012, YM - 0.01), (-0.012, YM - 0.01)], 0.0, ZB - 0.032)
            def _pf(P, s=s): P[:, 0] += s * (WS / 2 - 0.012); return P
            parte(f"predella_fianco_{'sx' if s < 0 else 'dx'}", bm, 0.004, "legno", posa=_pf, smusso=0.002, asse=1)
        bm = LG.prisma([(-WS / 2, YF - OLTRE), (WS / 2, YF - OLTRE), (WS / 2, YF - OLTRE + 0.024), (-WS / 2, YF - OLTRE + 0.024)], 0.0, ZB - 0.032)
        parte("predella_fronte", bm, 0.004, "legno", smusso=0.002, asse=0)
    elif gradini in ("un_gradino_di_pietra", "due_gradini"):
        GC = R.segno("gradino_consumato")
        passi = [(WS, YF - OLTRE, ZB)] if gradini == "un_gradino_di_pietra" else [(WS + 0.6, YF - OLTRE - 0.32, ALZ), (WS, YF - OLTRE, 2 * ALZ)]
        for k, (w, yfr, ztop) in enumerate(passi):
            Pg = {**TEX_CONCI, "concio_h": float(rm.uniform(0.32, 0.45)), "concio_w_su_h": 1.6, "giunto_su_h": 0.012, "rilievo_su_h": 0.008}
            faccia_orizzontale(f"gradino_{k + 1}_piano", -w / 2, w / 2, yfr, YM, ztop, Pg, SEME * 3 + k,
                               consumo=(lambda x, y, yfr=yfr: consumo_gradino(x, y, yfr, GC)) if GC else None)
            zb = ztop - ALZ
            U, V, dep, col = faccia(w, ALZ, SEME * 9 + k, {**Pg, "concio_h": ALZ * 1.05}, du=0.005, corsi="filari")
            lastra(f"gradino_{k + 1}_alzata", U, V, dep, col, lambda U, V, d, w=w, yfr=yfr, zb=zb: np.stack([U - w / 2, yfr - d, zb + V], -1), 0.4)
            for s in (-1, 1):
                U, V, dep, col = faccia(YM - yfr, ALZ, SEME * 13 + k * 2 + s, {**Pg, "concio_h": ALZ * 1.05}, du=0.006, corsi="filari")
                lastra(f"gradino_{k + 1}_fianco_{s}", U, V, dep, col, lambda U, V, d, w=w, yfr=yfr, zb=zb, s=s: np.stack([np.full_like(U, s * w / 2) + s * d, (yfr + U) if s > 0 else (YM - U), zb + V], -1), 0.4)

    # ================================================================ basamento
    XB0, XB1 = -L / 2 + SP, L / 2 - SP; YB0 = YF + SP; YB1 = YB - (0.0 if (tre and ADD) else SP)
    ZT = ZM - T                                    # sotto della mensa
    agg = {"mensa_centro": [0.0, 0.0, round(ZM, 3)], "fronte_y": round(YF, 3), "retro_y": round(YB, 3)}
    if tipo == "blocco_in_muratura":
        scatola_facce("basamento", XB0, XB1, YB0, YB1, ZB, ZT, tex_basamento, retro=not ADD)
    elif tipo == "cassa_con_arcatelle":
        scatola_facce("cassa", XB0, XB1, YB0, YB1, ZB, ZT, tex_basamento, retro=not ADD, arcate_fronte=True)
    elif tipo == "mensa_su_due_spalle":
        ws = float(rm.uniform(0.22, 0.34))
        for s, (a, b) in (("sx", (XB0, XB0 + ws)), ("dx", (XB1 - ws, XB1))):
            scatola_facce(f"spalla_{s}", a, b, YB0, YB1, ZB, ZT, tex_basamento, retro=not ADD)
    elif tipo == "mensa_su_pilastrini":
        nx = 3 if L > 2.05 else 2; xs = np.linspace(XB0 + 0.1, XB1 - 0.1, nx); ys = [YB0 + 0.1, YB1 - 0.1]
        h = ZT - ZB; rc = float(rm.uniform(0.055, 0.08)); base_c, ex = PL.pittura_pietra(PI, SEME + 41)
        prof = [(0, rc * 1.75), (0.06, rc * 1.75), (0.075, rc * 1.45), (0.11, rc * 1.15), (0.13, rc), (h - 0.12, rc * 0.92), (h - 0.1, rc * 1.15),
                (h - 0.045, rc * 1.55), (h - 0.03, rc * 1.75), (h, rc * 1.75)]
        k = 0
        for x in xs:
            for y in ys:
                k += 1
                def _pc(P, x=x, y=y): P[:, 0] += x; P[:, 1] += y; P[:, 2] += ZB; return P
                parte(f"colonnina_{k}", tornio(bmesh.new(), prof, lati=28), 0.003, "pietra", base_c, ex, posa=_pc, spigoli=0.002)
    elif tipo == "mensa_su_fusto":
        w = float(rm.uniform(0.3, 0.42)); h = ZT - ZB; base_c, ex = PL.pittura_pietra(PI, SEME + 43)
        bm = unito(lambda b: cubo(b, (0, 0, h / 2), (w, w * 0.9, h - 0.2)), lambda b: cubo(b, (0, 0, 0.05), (w + 0.12, w + 0.08, 0.1)),
                   lambda b: cubo(b, (0, 0, h - 0.05), (w + 0.1, w + 0.06, 0.1)))
        parte("fusto", bm, 0.004, "pietra", base_c, ex, posa=lambda P: (P.__setitem__((slice(None), 2), P[:, 2] + ZB), P)[1], smusso=0.012, spigoli=0.003)
    elif tipo == "tavola_di_legno":
        hl = ZT - ZB; gl = 0.07
        for k, (x, y) in enumerate([(XB0 + 0.06, YB0 + 0.06), (XB1 - 0.06, YB0 + 0.06), (XB0 + 0.06, YB1 - 0.06), (XB1 - 0.06, YB1 - 0.06)]):
            def _pg(P, x=x, y=y): P[:, 0] += x; P[:, 1] += y; P[:, 2] += ZB; return P
            parte(f"gamba_{k + 1}", LG.prisma([(-gl / 2, -gl / 2), (gl / 2, -gl / 2), (gl / 2, gl / 2), (-gl / 2, gl / 2)], 0, hl), 0.004, "legno", posa=_pg, smusso=0.004, spigoli=0.002, asse=2)
        for k, (a, b, y) in enumerate([(XB0 + 0.06, XB1 - 0.06, YB0 + 0.06), (XB0 + 0.06, XB1 - 0.06, YB1 - 0.06)]):
            bm = LG.prisma([(a, y - 0.012), (b, y - 0.012), (b, y + 0.012), (a, y + 0.012)], ZT - 0.14, ZT - 0.005)
            parte(f"grembiale_{k + 1}", bm, 0.004, "legno", smusso=0.003, asse=0)
            bm = LG.prisma([(a, y - 0.015), (b, y - 0.015), (b, y + 0.015), (a, y + 0.015)], ZB + 0.09, ZB + 0.14)
            parte(f"traversa_{k + 1}", bm, 0.004, "legno", smusso=0.003, asse=0)
        for k, x in enumerate((XB0 + 0.06, XB1 - 0.06)):
            bm = LG.prisma([(x - 0.012, YB0 + 0.06), (x + 0.012, YB0 + 0.06), (x + 0.012, YB1 - 0.06), (x - 0.012, YB1 - 0.06)], ZT - 0.14, ZT - 0.005)
            parte(f"grembiale_fianco_{k + 1}", bm, 0.004, "legno", smusso=0.003, asse=1)

    # ================================================================ mensa
    base_m, ex_m = PL.pittura_pietra(PI, SEME + 47)
    SCHEGGE = []
    for i in range(N_SCH):                       # schegge sugli spigoli di sopra (davanti e fianchi), dove si urta
        lato = rr.choice(["davanti", "davanti", "sx", "dx", "angolo"])
        if lato == "davanti": p = (float(rr.uniform(-L / 2 + 0.1, L / 2 - 0.1)), YF, 0.0); n = (0, -0.75, 0.66)
        elif lato == "angolo": sx = float(rr.choice([-1, 1])); p = (sx * L / 2, YF, 0.0); n = (sx * 0.55, -0.55, 0.62)
        else: sx = -1 if lato == "sx" else 1; p = (sx * L / 2, float(rr.uniform(YF + 0.1, YB - 0.1)), 0.0); n = (sx * 0.75, 0, 0.66)
        SCHEGGE.append((np.array(p), np.array(n) / np.linalg.norm(n), float(rr.uniform(0.012, 0.03)), float(rr.uniform(0.03, 0.07))))
    CROCI = []
    if croci in ("cinque_incise", "consumate_quasi_invisibili"):
        cl = M("croce_lato"); m_ = 0.11
        CROCI = [(0.0, (YF + YB) / 2 + 0.03)] + [(sx * (L / 2 - m_), sy * (D / 2 - m_) + (YF + YB) / 2 * 0) for sx in (-1, 1) for sy in (-1, 1)]
    SEP = None
    if sepolcro == "incavo_coperto_sulla_mensa": SEP = (0.0, YF + 0.2, 0.15, 0.12)
    def segni_mensa(P, N):
        """Usura della mensa: croci incise, sepolcro, schegge, erosione, smusso consumato al centro davanti (mani e paramenti)."""
        top = P[:, 2] > -0.004
        if CROCI:
            pr = 0.0025 if croci == "cinque_incise" else 0.0008; w = 0.0024
            for (cx, cy) in CROCI:
                dx, dy = np.abs(P[:, 0] - cx), np.abs(P[:, 1] - cy)
                m = (((dx < w) & (dy < cl / 2)) | ((dy < w) & (dx < cl / 2))) & top
                P[m, 2] -= pr
        if SEP:
            sx_, sy_, sw, sd = SEP; m = (np.abs(P[:, 0] - sx_) < sw / 2) & (np.abs(P[:, 1] - sy_) < sd / 2) & top
            bordo_ = m & ((np.abs(np.abs(P[:, 0] - sx_) - sw / 2) < 0.004) | (np.abs(np.abs(P[:, 1] - sy_) - sd / 2) < 0.004))
            P[bordo_, 2] -= 0.003
        for (p, n, prof, rag) in SCHEGGE:        # faccetta di rottura: i vertici vicini allo spigolo vanno sul piano della scheggia
            c0 = p - n * prof; d = (P - c0) @ n; vic = np.linalg.norm(P - p, axis=1) < rag * (1 + 0.3 * rumore(P, 40, 2, 9))
            m = (d > 0) & vic; P[m] -= (n[None, :] * d[m, None]) * (0.92 + 0.16 * rumore(P[m], 90, 2, 5))[:, None]
        if EROSA:
            e = EROSA * 0.006 * smooth(-0.4, 1.2, rumore(P, 6, 4, SEME + 61)) * top
            P[:, 2] -= e
        # smusso consumato al centro davanti (dove poggia il celebrante)
        fr = (P[:, 1] < YF + 0.03) & (P[:, 2] > -0.03); P[fr, 2] -= 0.004 * USURA * np.exp(-(P[fr, 0] / 0.35) ** 2) * smooth(YF + 0.03, YF, P[fr, 1])
        return P
    def pittura_mensa(P, N, c):
        top = (N[:, 2] > 0.6) & (P[:, 2] > -0.006)
        for (p, n, prof, rag) in SCHEGGE:                                            # pietra fresca nella rottura
            m = (np.linalg.norm(P - p, axis=1) < rag) & (((P - (p - n * prof)) @ n) < 0.004)
            c = mescola(c, m.astype(float), base_m * 1.25, 0.6)
        for (cx, cy) in CROCI:
            dx, dy = np.abs(P[:, 0] - cx), np.abs(P[:, 1] - cy); m = (((dx < 0.0032) & (dy < cl / 2 + 0.001)) | ((dy < 0.0032) & (dx < cl / 2 + 0.001))) & top
            c = mescola(c, m.astype(float), base_m * 0.45, 0.8 if croci == "cinque_incise" else 0.25)
        if SEP:
            sx_, sy_, sw, sd = SEP; m = (np.abs(P[:, 0] - sx_) < sw / 2) & (np.abs(P[:, 1] - sy_) < sd / 2) & top
            c = mescola(c, m.astype(float), base_m * 0.92, 0.6)
            b_ = m & ((np.abs(np.abs(P[:, 0] - sx_) - sw / 2) < 0.005) | (np.abs(np.abs(P[:, 1] - sy_) - sd / 2) < 0.005)); c = mescola(c, b_.astype(float), base_m * 0.4, 0.8)
        if CERA:
            for xc in CANDX:
                d = np.hypot(P[:, 0] - xc, P[:, 1] - YCAND); gocce = smooth(0.75, 0.95, rumore(P, 55, 2, SEME + int(abs(xc) * 100) + 7 * (xc < 0))) * smooth(0.16, 0.04, d) * top
                c = mescola(c, gocce * CERA, lin(np.array(TIN["cera"])) * 0.9, 0.9)
        c = mescola(c, smooth(-0.2, 1.0, rumore(P, 3, 3, SEME + 3)) * 0.25 * ETA * top, base_m * 0.7, 1.0)          # patina scura dell'uso
        return ex_m(P, N, c)
    # posizioni dei candelieri (servono alla cera sulla mensa): verso il retro
    YCAND = YB - 0.16 if D > 0.62 else (YF + YB) / 2 + 0.05
    CANDX = [-(L / 2 - 0.28), (L / 2 - 0.28)] if candelieri != "nessuno" else []
    lati = {"sx": (-L / 2, True), "dx": (L / 2, True), "davanti": (YF, True), "dietro": (YB, not (tre and ADD))}
    profilo_m = {"smusso_sotto_tre_lati": "smusso", "smusso_tutto_attorno": "smusso", "cavetto_modanato": "cavetto", "spigolo_vivo": "spigolo_vivo"}[bordo]
    if tipo == "tavola_di_legno":
        n_ass = 3; ly = D / n_ass
        for i in range(n_ass):
            y0 = YF + i * ly; bm = LG.prisma([(-L / 2, y0 + 0.001), (L / 2, y0 + 0.001), (L / 2, y0 + ly - 0.001), (-L / 2, y0 + ly - 0.001)], ZT, ZM)
            parte(f"piano_asse_{i + 1}", bm, 0.004, "legno", smusso=0.004, spigoli=0.002, asse=0)
        # pietra sacra incassata (pietra d'altare portatile con le sue cinque croci)
        ps = (0.3, 0.24, 0.028); CROCI = [(0.0, YF + D * 0.45)] + [(sx * 0.1, YF + D * 0.45 + sy * 0.075) for sx in (-1, 1) for sy in (-1, 1)]; cl = 0.035
        bm = PL.lastra_profilata(PL.rettangolo(-ps[0] / 2, ps[0] / 2, YF + D * 0.45 - ps[1] / 2, YF + D * 0.45 + ps[1] / 2, 0.01), ps[2], 0.006, {k: (v, True) for k, v in
                                 {"sx": -ps[0] / 2, "dx": ps[0] / 2, "davanti": YF + D * 0.45 - ps[1] / 2, "dietro": YF + D * 0.45 + ps[1] / 2}.items()}, "smusso")
        def _ps(P): P[:, 2] += ZM + 0.003; return P
        parte("pietra_sacra", bm, 0.0018, "pietra", base_m, pittura_mensa, posa=_ps, locale=lambda P, N: segni_mensa(P, N), spigoli=0.001)
        agg["mensa_centro"][2] = round(ZM + 0.003, 3)
    else:
        if ROTTA:            # caso reale di Castor: mensa rotta in due o tre pezzi e rimessa insieme, con piccoli scarti di quota
            nr = int(round(ROTTA)); xs_ = sorted(float(rr.uniform(-L / 2 + 0.3, L / 2 - 0.3)) for _ in range(nr - 1))
            if nr == 3 and abs(xs_[1] - xs_[0]) < 0.35: xs_[1] = xs_[0] + 0.45
            contorni = PL.pezzi_rotti(-L / 2, L / 2, YF, YB, [PL.crepa(YF, YB, x, rr, 0.03) for x in xs_], gioco=0.0022, passo=0.02)
        else: contorni = [PL.rettangolo(-L / 2, L / 2, YF, YB, 0.02)]
        for k, cont in enumerate(contorni):
            bm = PL.lastra_profilata(cont, T, CH, lati, profilo_m)
            dz = float(rr.uniform(-0.003, 0.003)) if ROTTA else 0.0; tilt = float(rr.uniform(-0.004, 0.004)) if ROTTA else 0.0
            def _pm(P, dz=dz, tilt=tilt): P[:, 2] += ZM + dz + tilt * P[:, 0]; return P
            parte(f"mensa{'_pezzo_' + str(k + 1) if len(contorni) > 1 else ''}", bm, 0.0035, "pietra", base_m, pittura_mensa, posa=_pm,
                  locale=lambda P, N: segni_mensa(P, N), spigoli=0.003)
        if sepolcro == "finestrella_nella_fronte":
            # finestrella con grata di ferro sul fronte del basamento
            fw, fh = 0.22, 0.26; zf = ZB + (ZT - ZB) * 0.35
            bm = unito(*[lambda b, x=x: cil(b, (x, YB0 - 0.006, zf + fh / 2), 0.005, fh, rot=(0, 0, 0)) for x in np.linspace(-fw / 2 + 0.03, fw / 2 - 0.03, 4)],
                       lambda b: cubo(b, (0, YB0 - 0.006, zf + fh * 0.5), (fw, 0.012, 0.012)))
            parte("grata_finestrella", bm, 0.002, "ferro", lin(np.array([0.18, 0.17, 0.16])), PL.pittura_metallo([0.2, 0.19, 0.18], SEME, patina=lin(np.array([0.36, 0.2, 0.1])))[1])
            bm = unito(lambda b: cubo(b, (0, YB0 + 0.04, zf + fh / 2), (fw, 0.09, fh)))
            parte("finestrella_fondo", bm, 0.004, "pietra", base_m * 0.25, None)
    if tovaglie != "nessuna_spoglio" and tipo != "tavola_di_legno": pass

    # ================================================================ tovaglia
    ZTOV = ZM + (0.033 if tipo == "tavola_di_legno" else 0.0015)
    def tovaglia(drop, seme, nome, z0, orlo_ricamo):
        r = np.random.default_rng(seme); lam = float(r.uniform(0.11, 0.16)); fase = float(r.uniform(0, 6))
        du = 0.009; rr_ = 0.012; Lh = L / 2
        us = np.arange(-(Lh + drop + rr_ * 1.6), Lh + drop + rr_ * 1.6 + du / 2, du); vs = np.arange(YF - 0.012, YB + 0.004 + du / 2, du)
        bm = bmesh.new(); G = {}
        for i, u in enumerate(us):
            s = abs(u) - Lh; sg = 1 if u > 0 else -1
            for j, v in enumerate(vs):
                if s <= 0: x, z = u, z0
                elif s < math.pi / 2 * rr_: a = s / rr_; x, z = sg * (Lh + rr_ * math.sin(a)), z0 - rr_ * (1 - math.cos(a))
                else:
                    h = s - math.pi / 2 * rr_; A = 0.003 + 0.022 * min(h / 0.5, 1.0)
                    x = sg * (Lh + rr_ + A * (0.5 + 0.5 * math.sin(2 * math.pi * v / lam + fase + sg)) + 0.01 * h); z = z0 - rr_ - h
                y = v
                if v < YF:     # orlo davanti che scende un dito
                    y = YF - 0.004; z = z - (YF - v)
                G[i, j] = bm.verts.new((x, y, z))
        for i in range(len(us) - 1):
            for j in range(len(vs) - 1): bm.faces.new((G[i, j], G[i + 1, j], G[i + 1, j + 1], G[i, j + 1]))
        bc = lin(np.array([0.88, 0.86, 0.8])) * (1 - 0.06 * ETA)
        def motivo(P):
            fine = np.abs(P[:, 0]) > Lh + drop - 0.05            # orlo in fondo
            out = [(fine.astype(float) * 0.5, bc * 0.75)]
            if orlo_ricamo:
                xe = Lh + drop * 0.55; d = np.hypot(np.abs(P[:, 0]) - xe, P[:, 1] - (YF + YB) / 2)
                cr = ((np.abs(np.abs(P[:, 0]) - xe) < 0.012) & (np.abs(P[:, 2] - (z0 - drop * 0.55)) < 0.06)) | ((np.abs(P[:, 2] - (z0 - drop * 0.55)) < 0.012) & (np.abs(np.abs(P[:, 0]) - xe) < 0.06))
                cr2 = (np.abs(P[:, 2] - (z0 - drop * 0.55)) < 0.012) & (np.abs(P[:, 1] - (YF + YB) / 2) < 0.06)
                cr3 = (np.abs(P[:, 1] - (YF + YB) / 2) < 0.012) & (np.abs(P[:, 2] - (z0 - drop * 0.55)) < 0.06)
                out.append((((cr2 | cr3) & (np.abs(P[:, 0]) > Lh + 0.02)).astype(float), lin(np.array(TIN["rosso_dipinto"]))))
                righe = (np.abs(P[:, 0]) > Lh + drop - 0.13) & (np.abs(P[:, 0]) < Lh + drop - 0.1)
                out.append((righe.astype(float), lin(np.array(TIN["colori_liturgici"]["rosso"]))))
            if CERA:
                for xc in CANDX:
                    d = np.hypot(P[:, 0] - xc, P[:, 1] - YCAND); out.append((smooth(0.75, 0.95, rumore(P, 50, 2, SEME + 9)) * smooth(0.14, 0.03, d) * CERA, lin(np.array(TIN["cera"])) * 0.95))
            out.append((smooth(-0.2, 1.2, rumore(P, 5, 3, seme + 4)) * 0.18 * ETA, bc * 0.8))
            return out
        b_, ex = PL.pittura_tessuto(bc, seme, motivo=motivo)
        parte(nome, bm, 0.0, "tessuto", b_, ex, foglio=0.0018)
    if tovaglie != "nessuna_spoglio":
        lungo = tovaglie == "tre_tovaglie_lunghe_ai_lati"
        drop = (ZM - ZB - 0.14) if lungo else float(rr.uniform(0.16, 0.24))
        tovaglia(drop, SEME + 71, "tovaglia", ZTOV + 0.001, lungo)
        if lungo:   # le due tovaglie di sotto si vedono come un orlo appena più corto
            pass

    # ================================================================ paliotto (frontale)
    def paliotto():
        W = (XB1 - XB0) + (0.02 if tipo in ("blocco_in_muratura", "cassa_con_arcatelle", "mensa_su_due_spalle") else 0.0)
        ztop = ZT - 0.004; zbot = ZB + 0.012; yf = YB0 - (0.032 if finitura.startswith("intonaco") or tipo == "cassa_con_arcatelle" else 0.022)
        col0 = lin(np.array(TIN["colori_liturgici"][colore]))
        if frontale == "tavola_dipinta":
            th = 0.022
            bm = LG.prisma([(-W / 2, -th / 2), (W / 2, -th / 2), (W / 2, th / 2), (-W / 2, th / 2)], 0, ztop - zbot)
            def pittura(P, N, c):
                fr = N[:, 1] < -0.6; x = P[:, 0]; z = P[:, 2]; Hp = ztop - zbot
                ccol = icona(x, z, W, Hp, rr_icona, compartimenti=max(3, int(round(W / 0.4))) | 1)
                c2 = np.where(fr[:, None], ccol, c)
                if SBIADITO: c2 = mescola(c2, fr * smooth(0.3 * Hp, Hp, z) * SBIADITO, lin(np.array([0.82, 0.78, 0.68])), 0.4)
                return c2
            parte("paliotto_tavola", bm, 0.0035, "legno", posa=lambda P: (P.__setitem__((slice(None), 1), P[:, 1] + yf - 0.004), P.__setitem__((slice(None), 2), P[:, 2] + zbot), P)[-1],
                  extra=pittura, smusso=0.003, spigoli=0.0015, asse=0)
            return
        du = 0.008; xs = np.arange(-W / 2, W / 2 + du / 2, du); zs = np.arange(zbot, ztop + du / 2, du)
        rP = np.random.default_rng(SEME + 81); lam = float(rP.uniform(0.18, 0.3))
        bm = bmesh.new(); G = {}
        for i, x in enumerate(xs):
            for j, z in enumerate(zs):
                h = (ztop - z) / max(ztop - zbot, 1e-3)
                G[i, j] = bm.verts.new((x, yf - 0.004 * h * (0.5 + 0.5 * math.sin(2 * math.pi * x / lam)), z))
        for i in range(len(xs) - 1):
            for j in range(len(zs) - 1): bm.faces.new((G[i, j], G[i, j + 1], G[i + 1, j + 1], G[i + 1, j]))
        oro = lin(np.array(TIN["oro"]))
        def motivo(P):
            x, z = P[:, 0], P[:, 2]; Hp = ztop - zbot; out = []
            bordo_ = (np.abs(x) > W / 2 - 0.04) | (z < zbot + 0.04)
            out.append((bordo_.astype(float), oro * 0.8 if frontale == "paliotto_ricamato_con_frangia" else col0 * 0.55))
            for xo in (-W / 4, W / 4):                                       # due bande verticali (stolone)
                out.append(((np.abs(x - xo) < 0.055).astype(float), lin(np.array(TIN["colori_liturgici"]["rosso" if colore != "rosso" else "verde"]))))
                out.append(((np.abs(np.abs(x - xo) - 0.055) < 0.006).astype(float), oro))
            d = np.hypot(x, z - (zbot + Hp * 0.5)); out.append(((np.abs(d - 0.13) < 0.012).astype(float), oro))
            out.append((((np.abs(x) < 0.016) & (np.abs(z - (zbot + Hp * 0.5)) < 0.1) | (np.abs(z - (zbot + Hp * 0.5)) < 0.016) & (np.abs(x) < 0.1)).astype(float), oro))
            if frontale == "paliotto_ricamato_con_frangia":                  # fiori e stelle ricamati a reticolo
                gx = ((x / 0.09) % 1 - 0.5); gz = (((z - zbot) / 0.09) % 1 - 0.5); st = (np.hypot(gx, gz) < 0.12) & (np.abs(x) < W / 2 - 0.06) & (np.abs(np.abs(x) - W / 4) > 0.07) & (d > 0.15)
                out.append((st.astype(float), oro * 0.9))
            if SBIADITO: out.append((smooth(0.4 * Hp, Hp, z - zbot) * SBIADITO, col0 * 1.6 + 0.08))
            return out
        b_, ex = PL.pittura_tessuto(col0, SEME + 82, motivo=motivo)
        parte("paliotto", bm, 0.0, "tessuto", b_, ex, foglio=0.002)
        # balza in alto (frontaletto) con la frangia, appesa all'orlo della mensa
        hb = 0.1; xs2 = np.arange(-(L / 2) + 0.01, L / 2 - 0.01 + 0.004, 0.004); zs2 = np.arange(-hb - 0.045, 0.0001, 0.006)
        bm = bmesh.new(); G = {}
        for i, x in enumerate(xs2):
            for j, z in enumerate(zs2): G[i, j] = bm.verts.new((x, YF - 0.006 - 0.002 * (z < -hb), ZM - T * 0.3 + z))
        for i in range(len(xs2) - 1):
            for j in range(len(zs2) - 1):
                if zs2[j + 1] <= -hb + 0.0001 and (i % 3 == 2): continue          # frangia: fili separati
                bm.faces.new((G[i, j], G[i, j + 1], G[i + 1, j + 1], G[i + 1, j]))
        def motivo2(P):
            z = P[:, 2] - (ZM - T * 0.3); return [((z < -hb).astype(float), oro * 0.85 if frontale == "paliotto_ricamato_con_frangia" else col0 * 0.7),
                                                 ((np.abs(z + 0.012) < 0.006) | (np.abs(z + hb - 0.012) < 0.006), oro)]
        b_, ex = PL.pittura_tessuto(lin(np.array(TIN["colori_liturgici"]["rosso" if colore != "rosso" else "bianco"])), SEME + 83, motivo=lambda P: [(np.asarray(m, float), c) for m, c in motivo2(P)])
        parte("frontaletto", bm, 0.0, "tessuto", b_, ex, foglio=0.0018)

    # ---- pittura di icone (tavole dipinte): fondo d'oro, archetti, figure con aureola, contorni a china
    rr_icona = np.random.default_rng(SEME + 91)
    PAL = [lin(np.array(c)) for c in ([0.55, 0.12, 0.1], [0.12, 0.2, 0.42], [0.2, 0.36, 0.22], [0.62, 0.45, 0.18], [0.82, 0.8, 0.74], [0.35, 0.16, 0.35])]
    def icona(x, z, W, H, r, compartimenti=5, sfondo=None):
        x = np.asarray(x); z = np.asarray(z); oro = lin(np.array(TIN["oro"])); c = oro[None, :] * (0.85 + 0.1 * rumore(np.c_[x, z, z * 0], 20, 2, 3))[:, None]
        if sfondo is not None: c[:] = sfondo
        n = compartimenti; w = W / n; nero = np.array([0.03, 0.025, 0.02]); robe = [PAL[int(r.integers(len(PAL)))] for _ in range(n)]
        for i in range(n):
            xc = -W / 2 + (i + 0.5) * w; u = (x - xc) / w; v = z / H
            arco = (np.abs(u) < 0.42) & (v < 0.86 - 0.25 * (u * 2.38) ** 2) & (v > 0.06)
            c = np.where(((np.abs(u) > 0.42) & (np.abs(u) < 0.47) & (v < 0.86) & (v > 0.04))[:, None], c * 0.55, c)
            centrale = (i == n // 2); sc_ = 1.15 if centrale else 1.0
            corpo = (np.abs(u) < (0.16 + 0.12 * (0.62 - v)) * sc_) & (v > 0.1) & (v < 0.62 * sc_)
            testa = np.hypot(u * 2.2, (v - 0.7 * sc_) * H / w * 0.9) < 0.11 * sc_
            aure = (np.hypot(u * 2.2, (v - 0.7 * sc_) * H / w * 0.9) < 0.19 * sc_) & ~testa
            tun = PAL[(int(r.integers(len(PAL))))]
            c = np.where(corpo[:, None] & arco[:, None], robe[i] * (0.8 + 0.2 * (0.5 + 0.5 * np.sin(u * 55 + v * 6)))[:, None], c)          # manto con pieghe
            fascia_t = corpo & (np.abs(u) < 0.05 * sc_ + 0.04 * (0.62 - v)) & (v < 0.55 * sc_)
            c = np.where(fascia_t[:, None], tun * 0.9, c)                                                           # tunica sotto il manto
            mani = (np.hypot((np.abs(u) - 0.09 * sc_) * 2.2, (v - 0.42 * sc_) * H / w * 0.9) < 0.04 * sc_)
            c = np.where(mani[:, None] & arco[:, None], lin(np.array(TIN["incarnato"])) * 0.9, c)
            c = np.where(testa[:, None], lin(np.array(TIN["incarnato"])), c)
            occhi = (np.abs(np.abs(u) - 0.03 * sc_) < 0.012) & (np.abs(v - 0.715 * sc_) < 0.008 * H / w * 3)
            c = np.where((occhi & testa)[:, None], nero, c)
            capelli = (np.hypot(u * 2.2, (v - 0.73 * sc_) * H / w * 0.9) < 0.115 * sc_) & ~(np.hypot(u * 2.2, (v - 0.69 * sc_) * H / w * 0.9) < 0.1 * sc_)
            c = np.where(capelli[:, None], lin(np.array([0.25, 0.16, 0.08])), c)
            c = np.where((aure & arco & ~capelli)[:, None], oro * 1.08, c)
            bordo_t = np.abs(np.hypot(u * 2.2, (v - 0.7 * sc_) * H / w * 0.9) - 0.19 * sc_) < 0.008
            cont = ((np.abs(np.abs(u) - (0.16 + 0.12 * (0.62 - v)) * sc_) < 0.012) & (v > 0.1) & (v < 0.62 * sc_)) | ((np.abs(v - 0.1) < 0.006) & (np.abs(u) < (0.16 + 0.12 * 0.52) * sc_)) | bordo_t
            c = np.where(cont[:, None], nero, c)
        cornice = (np.abs(x) > W / 2 - 0.025) | (z < 0.025) | (z > H - 0.025)
        c = np.where(cornice[:, None], lin(np.array(TIN["rosso_dipinto"])) * 0.8, c)
        cr = smooth(0.8, 0.98, np.abs(np.sin(x * 160 + 3 * np.sin(z * 40))) * np.abs(np.sin(z * 150))) * 0.25          # craquelure
        return c * (1 - cr[:, None] * ETA * 0.5)

    if frontale != "nessuno" and tipo not in ("mensa_su_pilastrini",) or frontale == "tavola_dipinta":
        if frontale != "nessuno": paliotto()
    elif frontale != "nessuno": paliotto()

    # ================================================================ croce, candelieri, candele
    zsopra = ZTOV + (0.0025 if tovaglie != "nessuna_spoglio" else 0.0)
    ottone = PL.materiale("stoviglia-ottone_bronzo")["colori"]
    COLMET = {"ottone": lin(np.array(ottone["base"])), "oro": lin(np.array(TIN["oro"])), "ferro": lin(np.array([0.16, 0.15, 0.14]))}
    YCRO = YCAND
    def su_mensa(x, y):
        def f(P): P[:, 0] += x; P[:, 1] += y; P[:, 2] += zsopra; return P
        return f
    if croce == "croce_di_legno":
        hc = float(rr.uniform(0.42, 0.6))
        bm = unito(lambda b: cubo(b, (0, 0, 0.03), (0.16, 0.12, 0.06)), lambda b: cubo(b, (0, 0, 0.075), (0.11, 0.08, 0.04)),
                   lambda b: cubo(b, (0, 0, 0.09 + hc / 2), (0.032, 0.024, hc)), lambda b: cubo(b, (0, 0, 0.09 + hc * 0.72), (hc * 0.56, 0.024, 0.032)))
        parte("croce", bm, 0.0022, "legno", posa=su_mensa(0, YCRO), smusso=0.0025, spigoli=0.0012, asse=2)
    elif croce in ("croce_di_metallo_su_piede", "croce_gigliata_dorata"):
        g = croce == "croce_gigliata_dorata"; hc = float(rr.uniform(0.45, 0.62)); zc = hc * 0.45
        def b_(b):
            tornio(b, [(0, 0.075), (0.012, 0.075), (0.03, 0.06), (0.05, 0.03), (0.06, 0.016), (0.075, 0.014), (0.085, 0.024), (0.1, 0.024), (0.11, 0.012), (zc, 0.011), (zc + 0.012, 0.018), (zc + 0.024, 0.012)], lati=32)
            ha = hc - zc; w = 0.018 if not g else 0.016; xc = zc + ha * 0.58
            cubo(b, (0, 0, zc + ha / 2), (w, 0.01, ha)); cubo(b, (0, 0, xc), (ha * 0.72, 0.01, w))
            if g:   # capi gigliati: tre lobi per braccio, medaglione al centro, pietre
                for (px, pz, dx, dz) in [(0, zc + ha, 0, 1), (-ha * 0.36, xc, -1, 0), (ha * 0.36, xc, 1, 0)]:
                    for (av, la, rad) in [(0.022, 0.0, 0.014), (0.01, -0.016, 0.011), (0.01, 0.016, 0.011)]:
                        sfera(b, (px + dx * av + dz * la, 0, pz + dz * av - dx * la), rad, (1, 0.6, 1))
                cil(b, (0, 0, xc), 0.03, 0.012, rot=(math.pi / 2, 0, 0), lati=24)
            else:
                for (px, pz) in [(0, zc + ha), (-ha * 0.36, xc), (ha * 0.36, xc)]: cubo(b, (px, 0, pz), (0.03, 0.012, 0.03))
        bm = unito(b_)
        colc = COLMET["oro"] if g else COLMET["ottone"]
        def gem(P, N, c):
            if not g: return c
            m = (np.hypot(P[:, 0], P[:, 2] - (zc + (hc - zc) * 0.58)) < 0.012) & (P[:, 1] < -0.004)
            return mescola(c, m.astype(float), lin(np.array([0.5, 0.04, 0.05])), 1.0)
        b0, exm = PL.pittura_metallo(colc, SEME + 101, patina=None if g else COLMET["ottone"] * 0.55)
        parte("croce", bm, 0.0016, "oro" if g else "metallo", b0, lambda P, N, c: gem(P, N, exm(P, N, c)), posa=su_mensa(0, YCRO), spigoli=0.0)
    if candelieri != "nessuno":
        hk = {"due_di_ferro_a_punta": 0.3, "due_di_ottone": 0.34, "due_di_legno_tornito": 0.36}[candelieri] * float(rr.uniform(0.85, 1.2))
        if candelieri == "due_di_ferro_a_punta":
            prof = [(0, 0.06), (0.01, 0.06), (0.02, 0.035), (0.04, 0.012), (hk * 0.5, 0.009), (hk * 0.5 + 0.012, 0.016), (hk * 0.5 + 0.024, 0.009), (hk - 0.02, 0.008), (hk - 0.012, 0.045), (hk - 0.004, 0.05), (hk, 0.046)]
            tipo_m, colk = "ferro", COLMET["ferro"]
        elif candelieri == "due_di_ottone":
            prof = [(0, 0.07), (0.008, 0.072), (0.02, 0.06), (0.045, 0.03), (0.06, 0.016), (0.075, 0.026), (0.09, 0.014), (hk * 0.55, 0.012), (hk * 0.55 + 0.015, 0.024), (hk * 0.55 + 0.03, 0.012),
                    (hk - 0.035, 0.011), (hk - 0.02, 0.02), (hk - 0.012, 0.052), (hk - 0.004, 0.056), (hk, 0.05)]
            tipo_m, colk = "metallo", COLMET["ottone"]
        else:
            prof = [(0, 0.075), (0.03, 0.075), (0.04, 0.05), (0.06, 0.03), (0.09, 0.042), (0.12, 0.026), (hk * 0.5, 0.022), (hk * 0.5 + 0.02, 0.035), (hk * 0.5 + 0.04, 0.022), (hk - 0.03, 0.022), (hk - 0.02, 0.05), (hk, 0.05)]
            tipo_m, colk = "legno", None
        hcand = {"nuove": float(rr.uniform(0.25, 0.34)), "consumate_con_colature": float(rr.uniform(0.12, 0.22)), "mozziconi": float(rr.uniform(0.04, 0.08))}[candele]
        rcand = float(rr.uniform(0.017, 0.026))
        for k, xc in enumerate(CANDX):
            bm = unito(lambda b: tornio(b, prof, lati=32))
            if candelieri == "due_di_ferro_a_punta": bm = unito(lambda b: tornio(b, prof, lati=32), lambda b: cil(b, (0, 0, hk + 0.03), 0.004, 0.06, r2=0.0005, lati=8))
            if tipo_m == "legno": parte(f"candeliere_{k + 1}", bm, 0.0022, "legno", posa=su_mensa(xc, YCAND), smusso=0.0, spigoli=0.0012, asse=2)
            else:
                b0, exm = PL.pittura_metallo(colk, SEME + 110 + k, patina=lin(np.array([0.36, 0.2, 0.1])) if tipo_m == "ferro" else colk * 0.5)
                parte(f"candeliere_{k + 1}", bm, 0.0018, tipo_m, b0, exm, posa=su_mensa(xc, YCAND))
            # candela con colature (forma) e stoppino
            rg = np.random.default_rng(SEME + 120 + k); gocce = [(float(rg.uniform(0, 2 * math.pi)), float(rg.uniform(0.3, 1.0))) for _ in range(rg.integers(2, 6))] if candele != "nuove" else []
            def colature(P, N, gocce=gocce, h=hcand):
                a = np.arctan2(P[:, 1], P[:, 0]); r_ = np.hypot(P[:, 0], P[:, 1])
                for (ag, ln) in gocce:
                    da = np.abs(((a - ag + math.pi) % (2 * math.pi)) - math.pi); zz = h - P[:, 2]
                    m = smooth(0.32, 0.12, da) * smooth(ln * h * 0.9 + 0.01, ln * h * 0.8, zz) * (r_ > rcand * 0.7)
                    P[:, 0] += np.cos(a) * 0.004 * m; P[:, 1] += np.sin(a) * 0.004 * m
                top = P[:, 2] > h - 0.006; P[top, 2] -= 0.006 * (1 - np.clip(r_[top] / rcand, 0, 1)) * (candele != "nuove")   # cratere in cima
                return P
            zc0 = hk + (0.0 if candelieri != "due_di_ferro_a_punta" else 0.0)
            bm = unito(lambda b: cil(b, (0, 0, hcand / 2), rcand, hcand, lati=24))
            def _pc(P, xc=xc, zc0=zc0): P[:, 0] += xc; P[:, 1] += YCAND; P[:, 2] += zsopra + zc0; return P
            parte(f"candela_{k + 1}", bm, 0.0015, "cera", lin(np.array(TIN["cera"])) * (1 - 0.1 * ETA), None, posa=_pc, locale=colature)
            bm = unito(lambda b: cil(b, (0, 0, hcand + 0.006), 0.0015, 0.014, lati=6))
            parte(f"stoppino_{k + 1}", bm, 0.0008, "cera", np.array([0.02, 0.018, 0.015]), None, posa=_pc)
            if candele != "nuove" and CERA:      # pozza di cera nel piattello
                bm = unito(lambda b: cil(b, (0, 0, 0.004), prof[-2][1] * 0.8, 0.008, lati=24))
                parte(f"cera_piattello_{k + 1}", bm, 0.0015, "cera", lin(np.array(TIN["cera"])) * 0.95, None, posa=_pc)
    # ================================================================ dietro
    def tavola_dipinta(nome, W, Hp, x, y, z, sagoma=None, ante=None, comp=None, sfondo=None, th=0.03):
        """Tavola dipinta (dossale, ante del trittico, croce dipinta): legno con la faccia davanti dipinta."""
        pts = sagoma or [(-W / 2, 0), (W / 2, 0), (W / 2, Hp), (-W / 2, Hp)]
        bm = LG.prisma([(p[0], p[1]) for p in pts], -th / 2, th / 2)
        # il prisma è nel piano XY: lo si gira in piedi (Y -> Z)
        def _p(P, x=x, y=y, z=z):
            Q = P.copy(); Q[:, 1] = P[:, 2]; Q[:, 2] = P[:, 1]; Q[:, 0] += x; Q[:, 1] += y; Q[:, 2] += z; return Q
        cc = comp or max(1, int(round(W / 0.32)))
        def pit2(P, N, c):
            fr = N[:, 2] < -0.6                                               # faccia z = -th/2 -> dopo la posa sta a y - th/2 (davanti)
            col = icona(P[:, 0], P[:, 1], W, Hp, np.random.default_rng(SEME + sum(map(ord, nome))), compartimenti=cc, sfondo=sfondo)
            out = np.where(fr[:, None], col, c)
            if FUMO: out = mescola(out, fr * smooth(Hp * 0.2, Hp, P[:, 1]) * FUMO * 0.6 * np.exp(-((np.abs(P[:, 0] + x) - (L / 2 - 0.28)) / 0.25) ** 2), np.array([0.05, 0.04, 0.03]), 1.0)
            return out
        parte(nome, bm, 0.0032, "legno", posa=_p, extra=pit2, smusso=0.003, spigoli=0.0012, asse=0)
    def tenda(nome, piano, c, a0, a1, ztop, zbot, col, seme):
        """Tenda appesa a pieghe verticali: piano «y» (sta a x = c, si stende da y=a0 a y=a1) o «x» (sta a y = c)."""
        r = np.random.default_rng(seme); lam = float(r.uniform(0.09, 0.13)); du = 0.008
        us = np.arange(a0, a1 + du / 2, du); zs = np.arange(zbot, ztop + du / 2, du); bm = bmesh.new(); G = {}
        for i, u in enumerate(us):
            for j, z in enumerate(zs):
                h = (ztop - z); A = 0.012 + 0.018 * min(h / 1.2, 1)
                o = A * math.sin(2 * math.pi * (u - a0) / lam + 0.4 * math.sin(z * 3))
                G[i, j] = bm.verts.new((c + o, u, z) if piano == "y" else (u, c + o, z))
        for i in range(len(us) - 1):
            for j in range(len(zs) - 1): bm.faces.new((G[i, j], G[i, j + 1], G[i + 1, j + 1], G[i + 1, j]))
        mot = lambda P: [(((P[:, 2] < zbot + 0.05) | (P[:, 2] > ztop - 0.04)).astype(float), col * 0.55)]
        parte(nome, bm, 0.0, "tessuto", col, PL.pittura_tessuto(col, seme, motivo=mot)[1], foglio=0.002)
    ZTOP_SCENA = ZM + 0.7
    if dietro == "dossale_dipinto":
        W = min(L * float(rr.uniform(0.6, 0.85)), 1.9); Hp = float(rr.uniform(0.4, 0.62)); yd = YB - 0.025
        top = [(-W / 2, 0), (W / 2, 0), (W / 2, Hp * 0.82), (0, Hp), (-W / 2, Hp * 0.82)] if rr.random() < 0.5 else None
        tavola_dipinta("dossale", W, Hp, 0, yd, zsopra, sagoma=top, comp=max(3, int(round(W / 0.33))) | 1)
        if D < 0.7: YCAND = YCAND
        ZTOP_SCENA = max(ZTOP_SCENA, zsopra + Hp)
    elif dietro == "trittico_ad_ante":
        Wc = min(L * 0.38, 0.85); Hc = float(rr.uniform(0.7, 0.95)); yd = YB - 0.03
        sag = [(-Wc / 2, 0), (Wc / 2, 0), (Wc / 2, Hc * 0.78), (0, Hc), (-Wc / 2, Hc * 0.78)]
        tavola_dipinta("trittico_centro", Wc, Hc, 0, yd, zsopra + 0.05, sagoma=sag, comp=1)
        bm = LG.prisma([(-Wc * 0.95, yd - 0.06), (Wc * 0.95, yd - 0.06), (Wc * 0.95, yd + 0.02), (-Wc * 0.95, yd + 0.02)], zsopra, zsopra + 0.05)
        parte("trittico_predella", bm, 0.003, "legno", smusso=0.003, asse=0)
        for s in (-1, 1):   # ante aperte di 120°: girate attorno al cardine
            Wa = Wc / 2; ang = math.radians(float(rr.uniform(110, 135)))
            sag_a = [(0, 0), (Wa, 0), (Wa, Hc * 0.72), (0, Hc * 0.78)] if s > 0 else [(-Wa, 0), (0, 0), (0, Hc * 0.78), (-Wa, Hc * 0.72)]
            bm = LG.prisma(sag_a, -0.0125, 0.0125)
            def _pa(P, s=s, ang=ang):
                fi = math.pi - ang; Q = np.empty_like(P); x_ = P[:, 0]
                Q[:, 0] = x_ * math.cos(fi) + s * Wc / 2; Q[:, 1] = -s * x_ * math.sin(fi) + P[:, 2] + yd; Q[:, 2] = P[:, 1] + zsopra + 0.05; return Q
            def pit(P, N, c, s=s, Wa=Wa):
                fr = N[:, 2] < -0.6
                col = icona(P[:, 0] - s * Wa / 2, P[:, 1], Wa, Hc * 0.78, np.random.default_rng(SEME + 140 + s), compartimenti=1)
                return np.where(fr[:, None], col, c)
            parte(f"trittico_anta_{'sx' if s < 0 else 'dx'}", bm, 0.003, "legno", posa=_pa, extra=pit, smusso=0.002, spigoli=0.001, asse=0)
        ZTOP_SCENA = max(ZTOP_SCENA, zsopra + Hc + 0.05)
    elif dietro == "tende_su_aste":
        ha = float(rr.uniform(2.0, 2.4)); xa = L / 2 + 0.22; ya = [YF - 0.05, YB + 0.0 if not ADD else YM - 0.08]
        colt = lin(np.array(TIN["colori_liturgici"][colore if frontale != "nessuno" else "rosso"]))
        dor = rr.random() < 0.5
        for k, (sx, y) in enumerate([(sx, y) for sx in (-1, 1) for y in ya]):
            def b_(b, h=ha): cubo(b, (0, 0, h / 2), (0.055, 0.055, h)); tornio(b, [(h, 0.03), (h + 0.02, 0.04), (h + 0.06, 0.025), (h + 0.1, 0.045), (h + 0.14, 0.02)], lati=20)
            def pit(P, N, c):
                if not dor: return c
                return mescola(c, smooth(ha - 0.02, ha, P[:, 2]), lin(np.array(TIN["oro"])), 0.9)
            def _pa(P, sx=sx, y=y): P[:, 0] += sx * xa; P[:, 1] += y; P[:, 2] += ZB; return P
            parte(f"asta_{k + 1}", unito(b_), 0.003, "legno", posa=_pa, extra=pit, smusso=0.004, spigoli=0.002, asse=2)
        zr = ZB + ha - 0.12
        for sx in (-1, 1):
            bm = unito(lambda b, sx=sx: cil(b, (sx * xa, (ya[0] + ya[1]) / 2, zr), 0.007, ya[1] - ya[0], rot=(math.pi / 2, 0, 0), lati=10))
            parte(f"bacchetta_{'sx' if sx < 0 else 'dx'}", bm, 0.002, "ferro", COLMET["ferro"], None)
            tenda(f"tenda_{'sx' if sx < 0 else 'dx'}", "y", sx * (xa - 0.02), ya[0] + 0.03, ya[1] - 0.03, zr - 0.01, ZB + 0.06, colt, SEME + 150 + sx)
        if ADD: tenda("dossale_di_stoffa", "x", YM - 0.06, -xa + 0.04, xa - 0.04, zr - 0.01, ZM + 0.02, colt * 0.85, SEME + 155)
        ZTOP_SCENA = max(ZTOP_SCENA, ZB + ha + 0.15)
    elif dietro == "croce_dipinta_appesa":
        Hc = float(rr.uniform(1.4, 1.9)); Wc = Hc * 0.72; b = Hc * 0.14; zc = ZM + float(rr.uniform(0.75, 1.0))
        sag = [(-b / 2, 0), (b / 2, 0), (b / 2, Hc * 0.62), (Wc / 2, Hc * 0.62), (Wc / 2, Hc * 0.62 + b), (b / 2, Hc * 0.62 + b), (b / 2, Hc), (-b / 2, Hc),
               (-b / 2, Hc * 0.62 + b), (-Wc / 2, Hc * 0.62 + b), (-Wc / 2, Hc * 0.62), (-b / 2, Hc * 0.62)]
        def croce_pit(P, N, c):
            fr = N[:, 2] < -0.6; x, z = P[:, 0], P[:, 1]
            out = np.repeat(lin(np.array(TIN["blu_dipinto"]))[None, :], len(x), 0)
            corpo = (np.abs(x) < 0.05 + 0.02 * (z > Hc * 0.4)) & (z > Hc * 0.18) & (z < Hc * 0.7)
            braccia = (np.abs(z - (Hc * 0.62 + b * 0.55) + 0.12 * np.abs(x)) < 0.028) & (np.abs(x) < Wc / 2 - 0.06)
            testa = np.hypot(x, z - Hc * 0.74) < 0.05; aur = (np.hypot(x, z - Hc * 0.74) < 0.085) & ~testa
            peri = corpo & (z > Hc * 0.36) & (z < Hc * 0.46)
            out = np.where((corpo | braccia)[:, None], lin(np.array(TIN["incarnato"])) * 0.92, out)
            out = np.where(peri[:, None], lin(np.array([0.85, 0.83, 0.76])), out); out = np.where(testa[:, None], lin(np.array(TIN["incarnato"])) * 0.8, out)
            out = np.where(aur[:, None], lin(np.array(TIN["oro"])), out)
            cont = np.zeros(len(x), bool)
            for (a, bb) in [(-b / 2, b / 2)]: cont |= (np.abs(np.abs(x) - b / 2) < 0.018) & ((z < Hc * 0.62) | (z > Hc * 0.62 + b))
            cont |= ((np.abs(z - Hc * 0.62) < 0.018) | (np.abs(z - Hc * 0.62 - b) < 0.018)) & (np.abs(x) > b / 2)
            cont |= (np.abs(np.abs(x) - Wc / 2) < 0.018) | (z < 0.018) | (z > Hc - 0.018)
            out = np.where(cont[:, None], lin(np.array(TIN["rosso_dipinto"])), out)
            return np.where(fr[:, None], out, c)
        bm = LG.prisma(sag, -0.02, 0.02)
        def _pc(P): Q = P.copy(); Q[:, 1] = P[:, 2] + YM - 0.06; Q[:, 2] = P[:, 1] + zc; return Q
        parte("croce_dipinta", bm, 0.0035, "legno", posa=_pc, extra=croce_pit, smusso=0.003, spigoli=0.0015, asse=1)
        for sx in (-1, 1):   # due ganci di ferro nel muro
            bm = unito(lambda bb_, sx=sx: cil(bb_, (sx * Wc * 0.4, YM - 0.025, zc + Hc * 0.62 + b + 0.01), 0.006, 0.05, rot=(math.pi / 2, 0, 0), lati=8))
            parte(f"gancio_{'sx' if sx < 0 else 'dx'}", bm, 0.0015, "ferro", COLMET["ferro"], None)
        ZTOP_SCENA = max(ZTOP_SCENA, zc + Hc)

    # ================================================================ oggetti sulla mensa
    def libro(nome, x, y, z, ang=0.0, aperto=False):
        bw, bd, bh = float(rr.uniform(0.24, 0.32)), float(rr.uniform(0.32, 0.4)), float(rr.uniform(0.07, 0.11))
        colc = lin(np.array([[0.42, 0.12, 0.08], [0.32, 0.2, 0.11], [0.2, 0.12, 0.08]][int(rr.integers(3))]))
        def b_(b): cubo(b, (0, 0, bh / 2), (bw - 0.012, bd - 0.012, bh - 0.014)); cubo(b, (0, 0, 0.0045), (bw, bd, 0.009)); cubo(b, (0, 0, bh - 0.0045), (bw, bd, 0.009)); cil(b, (-bw / 2 + 0.004, 0, bh / 2), bh / 2 - 0.002, bd, rot=(math.pi / 2, 0, 0), lati=16)
        def pit(P, N, c):
            pag = (np.abs(P[:, 0]) < bw / 2 - 0.004) & (P[:, 2] > 0.01) & (P[:, 2] < bh - 0.01) & ((np.abs(N[:, 0]) > 0.6) & (P[:, 0] > 0) | (np.abs(N[:, 1]) > 0.6))
            out = np.where(pag[:, None], lin(np.array([0.86, 0.8, 0.66])) * (0.85 + 0.15 * np.sin(P[:, 2] * 900))[:, None], c)
            borch = (np.hypot(np.abs(P[:, 0]) - bw * 0.32, np.abs(P[:, 1]) - bd * 0.36) < 0.012) & (np.abs(N[:, 2]) > 0.6)
            return mescola(out, borch.astype(float), COLMET["ottone"], 1.0)
        ca, sa = math.cos(ang), math.sin(ang)
        def _p(P): x_, y_ = P[:, 0].copy(), P[:, 1].copy(); P[:, 0] = x + x_ * ca - y_ * sa; P[:, 1] = y + x_ * sa + y_ * ca; P[:, 2] += z; return P
        parte(nome, unito(b_), 0.002, "cuoio", colc, pit, posa=_p, spigoli=0.001)
        return bh
    if oggetti == "messale_su_cuscino":
        cw, cd, ch = 0.42, 0.34, 0.07; x0 = -L / 2 + 0.42 if L > 1.3 else 0.0; y0 = YF + 0.25
        colq = lin(np.array(TIN["colori_liturgici"]["rosso" if colore in ("verde", "bianco") else colore]))
        bm = unito(lambda b: cubo(b, (0, 0, ch / 2), (cw, cd, ch)), *[lambda b, sx=sx, sy=sy: sfera(b, (sx * cw / 2, sy * cd / 2, ch / 2), 0.016, (1, 1, 1.6)) for sx in (-1, 1) for sy in (-1, 1)])
        def gonfia(P, N): r_ = np.clip(1 - (np.abs(P[:, 0]) / (cw / 2)) ** 4, 0, 1) * np.clip(1 - (np.abs(P[:, 1]) / (cd / 2)) ** 4, 0, 1); P[:, 2] = ch / 2 + (P[:, 2] - ch / 2) * (0.25 + 0.75 * r_); return P
        parte("cuscino", bm, 0.003, "tessuto", colq, PL.pittura_tessuto(colq, SEME + 160)[1], posa=su_mensa(x0, y0), locale=gonfia)
        libro("messale", x0, y0, zsopra + ch * 0.85, ang=float(rr.uniform(-0.3, 0.3)))
    elif oggetti == "messale_su_leggio":
        x0 = -L / 2 + 0.38 if L > 1.3 else 0.0; y0 = YF + 0.24
        bm = unito(lambda b: cubo(b, (0, 0.02, 0.012), (0.34, 0.26, 0.024)), lambda b: cubo(b, (0, 0.0, 0.09), (0.36, 0.012, 0.3), rot=(math.radians(-62), 0, 0)),
                   lambda b: cubo(b, (0, -0.1, 0.035), (0.36, 0.03, 0.02)))
        parte("leggio", bm, 0.0025, "legno", posa=su_mensa(x0, y0), smusso=0.002, spigoli=0.001, asse=0)
        def _lib(P): Q = P.copy(); a = math.radians(-28); y_, z_ = Q[:, 1].copy(), Q[:, 2].copy(); Q[:, 1] = y_ * math.cos(a) - z_ * math.sin(a); Q[:, 2] = y_ * math.sin(a) + z_ * math.cos(a); return Q
        bw = 0.28; bm = unito(lambda b: cubo(b, (0, 0, 0.03), (bw, 0.34, 0.06)))
        parte("messale", bm, 0.002, "cuoio", lin(np.array([0.36, 0.14, 0.08])), None, posa=lambda P: su_mensa(x0, y0 - 0.02)(_lib(P) + np.array([0, 0, 0.07])))
    elif oggetti == "calice_coperto":
        x0 = 0.0; y0 = YF + 0.28 if YCRO - YF > 0.4 else YF + 0.22
        prof = [(0, 0.06), (0.01, 0.058), (0.025, 0.03), (0.06, 0.009), (0.075, 0.02), (0.09, 0.009), (0.11, 0.012), (0.12, 0.035), (0.15, 0.048), (0.17, 0.05)]
        b0, exm = PL.pittura_metallo(COLMET["oro"], SEME + 170)
        parte("calice", unito(lambda b: tornio(b, prof, lati=32)), 0.0015, "oro", b0, exm, posa=su_mensa(x0, y0))
        # velo quadrato che ricade sul calice
        n = 40; s = 0.25; bm = bmesh.new(); G = {}
        for i in range(n + 1):
            for j in range(n + 1):
                u, v = -s / 2 + s * i / n, -s / 2 + s * j / n; r_ = math.hypot(u, v); rmax = 0.055
                z = 0.175 if r_ < rmax else max(0.003, 0.175 - (r_ - rmax) * 1.9)
                k_ = 1 + 0.08 * math.sin(math.atan2(v, u) * 6) * min(1, (r_ - rmax) / 0.06) if r_ > rmax else 1
                G[i, j] = bm.verts.new((u * k_, v * k_, z))
        for i in range(n):
            for j in range(n): bm.faces.new((G[i, j], G[i + 1, j], G[i + 1, j + 1], G[i, j + 1]))
        colv = lin(np.array(TIN["colori_liturgici"][colore]))
        parte("velo_del_calice", bm, 0.0, "tessuto", colv, PL.pittura_tessuto(colv, SEME + 171, motivo=lambda P: [(((np.abs(P[:, 0]) < 0.01) | (np.abs(P[:, 1]) < 0.01)) & (P[:, 2] > 0.16), lin(np.array(TIN["oro"])))])[1], posa=su_mensa(x0, y0), foglio=0.0015)

    # ================================================================ vicini
    XV = L / 2 + 0.55
    if vicini == "lampada_pensile":
        zl = ZM + float(rr.uniform(0.9, 1.3)); yl = YF - 0.45
        prof = [(0, 0.01), (0.02, 0.05), (0.05, 0.085), (0.08, 0.1), (0.1, 0.104), (0.105, 0.11), (0.112, 0.104)]
        b0, exm = PL.pittura_metallo(COLMET["ottone"], SEME + 180, patina=COLMET["ottone"] * 0.5)
        parte("lampada", unito(lambda b: tornio(b, prof, lati=32), lambda b: cil(b, (0, 0, -0.02), 0.012, 0.04, lati=12)), 0.0018, "metallo", b0, exm,
              posa=lambda P: (P.__iadd__(np.array([0, yl, zl])), P)[1])
        ztop_c = HMURO - 0.05
        bm = bmesh.new()
        for k in range(3):
            a = 2 * math.pi * k / 3; PL.catena(bm, (0.1 * math.cos(a), yl + 0.1 * math.sin(a), zl + 0.11), (0, yl, zl + 0.5))
        PL.catena(bm, (0, yl, zl + 0.5), (0, yl, ztop_c), maglia=0.04, filo=0.005)
        parte("catene_lampada", bm, 0.0018, "metallo", COLMET["ottone"] * 0.8, None)
        bm = unito(lambda b: cil(b, (0, yl, zl + 0.06), 0.03, 0.08, lati=16))
        parte("lucignolo_olio", bm, 0.0015, "cera", lin(np.array([0.55, 0.45, 0.2])), None)
        ZTOP_SCENA = max(ZTOP_SCENA, ztop_c)
    elif vicini == "candeliere_a_terra":
        hk = float(rr.uniform(1.1, 1.45)); xc = XV if not ADD or True else XV; yc = YF - 0.25
        prof = [(0, 0.16), (0.03, 0.16), (0.06, 0.08), (0.1, 0.04), (0.14, 0.05), (0.18, 0.03), (hk * 0.5, 0.028), (hk * 0.5 + 0.04, 0.05), (hk * 0.5 + 0.08, 0.03), (hk - 0.06, 0.03), (hk - 0.04, 0.08), (hk, 0.085)]
        parte("candeliere_a_terra", unito(lambda b: tornio(b, prof, lati=28)), 0.003, "legno", posa=lambda P: (P.__iadd__(np.array([xc, yc, ZB if gradini != "nessuno" else 0.0])), P)[1], spigoli=0.002, asse=2)
        bm = unito(lambda b: cil(b, (0, 0, 0.2), 0.03, 0.4, lati=20))
        parte("cero", bm, 0.0018, "cera", lin(np.array(TIN["cera"])), None, posa=lambda P: (P.__iadd__(np.array([xc, yc, (ZB if gradini != "nessuno" else 0.0) + hk])), P)[1])
        ZTOP_SCENA = max(ZTOP_SCENA, hk + 0.4)
    elif vicini == "inginocchiatoio":
        xc, yc = 0.0, YF - OLTRE - 0.45; zf = 0.0 if gradini in ("nessuno",) else 0.0
        bm = unito(lambda b: cubo(b, (0, 0, 0.06), (0.55, 0.22, 0.03)), lambda b: cubo(b, (0, 0.18, 0.45), (0.55, 0.03, 0.9)),
                   lambda b: cubo(b, (0, 0.12, 0.9), (0.58, 0.2, 0.025), rot=(math.radians(-14), 0, 0)), lambda b: cubo(b, (-0.26, 0.1, 0.45), (0.03, 0.22, 0.9)), lambda b: cubo(b, (0.26, 0.1, 0.45), (0.03, 0.22, 0.9)))
        parte("inginocchiatoio", bm, 0.003, "legno", posa=lambda P: (P.__setitem__((slice(None), 1), P[:, 1] + yc), P)[1], smusso=0.003, spigoli=0.0015, asse=0)
    elif vicini == "cassetta_delle_offerte":
        xc, yc = -(XV + 0.2), YF - 0.2
        bm = unito(lambda b: cil(b, (0, 0, 0.36), 0.12, 0.72, lati=14))
        parte("ceppo_cassetta", bm, 0.004, "legno", posa=lambda P: (P.__iadd__(np.array([xc, yc, 0])), P)[1], spigoli=0.003, asse=2)
        bm = unito(lambda b: cubo(b, (0, 0, 0.72 + 0.11), (0.34, 0.26, 0.22)))
        def pit(P, N, c):
            z = P[:, 2] - 0.72; ferri = (np.abs(z - 0.03) < 0.012) | (np.abs(z - 0.19) < 0.012) | (np.abs(np.abs(P[:, 0]) - 0.1) < 0.012)
            fes = (np.abs(P[:, 0]) < 0.04) & (np.abs(P[:, 1]) < 0.005) & (N[:, 2] > 0.6)
            c = mescola(c, ferri.astype(float), COLMET["ferro"], 1.0); return mescola(c, fes.astype(float), np.array([0.01, 0.01, 0.01]), 1.0)
        parte("cassetta_delle_offerte", bm, 0.003, "legno", posa=lambda P: (P.__iadd__(np.array([xc, yc, 0])), P)[1], extra=pit, smusso=0.004, spigoli=0.002, asse=0)

    # ================================================================ fumo delle candele sul muro
    if FUMO and not SOLO and candelieri != "nessuno": pass   # il muro è già fatto: l'annerimento sta sul dossale (vedi tavola_dipinta)

    PL.materiali_finali()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "altare.blend"))
    G_ = REG["variabili"]["gruppi"]
    valori = {"tipo": tipo, "posizione": posizione, "bordo_mensa": bordo, "croci": croci, "sepolcro": sepolcro, "gradini": gradini, "tovaglie": tovaglie,
              "frontale": frontale, "colore_liturgico": colore if frontale != "nessuno" or dietro == "tende_su_aste" else None, "croce": croce, "candelieri": candelieri,
              "candele": candele, "dietro": dietro, "oggetti": oggetti, "vicini": vicini, "pietra": pietra,
              "finitura_basamento": finitura if tipo == "blocco_in_muratura" else None, "legno": legno_id}
    def voce(n, v):
        return {"variabile": G_[n], "valore": v, "stato": "non si applica" if v is None else "costruito", "valori_non_costruibili": []}
    R.registro["variabili"] = {k: voce(k, v) for k, v in valori.items()}
    R.registro["scelte"].update({k: v for k, v in valori.items() if v is not None}); R.registro["misure"].update(misure)
    t_ = lambda s: (s or "").replace("_", " ")
    righe = [f"{t_(tipo)} · {L:.2f} × {D:.2f} m · {t_(posizione)}", f"mensa {t_(bordo)} · {t_(pietra)} · gradini: {t_(gradini)}",
             f"{t_(tovaglie)} · frontale: {t_(frontale)}" + (f" {t_(colore)}" if frontale != "nessuno" else ""),
             f"croce: {t_(croce)} · candelieri: {t_(candelieri)} · dietro: {t_(dietro)}",
             ", ".join(x for x in (t_(oggetti) if oggetti != "niente" else "", t_(vicini) if vicini != "niente" else "",
                                   "mensa rotta e ricomposta" if ROTTA else "", f"{N_SCH} schegge" if N_SCH else "", "erosa" if EROSA else "") if x)]
    ing = [round(WF if not SOLO else max(L, WS), 2), round(YM - YFS, 2), round(max(ZTOP_SCENA, HMURO if not SOLO else 0), 2)]
    json.dump({"seme": SEME, "tipo": tipo, "regole": R.registro, "avvisi": list(R.avvisi), "righe_pezzo": [x for x in righe if x.strip(" ·")],
               "ingombro_m": ing, "difetti": LG.DIFETTI,
               "agganci": {**agg, "muro_di_fondo_y": round(YM, 3), "gradini_davanti_y": round(YF - OLTRE, 3), "pavimento_z": 0.0,
                           "nota": "origine = centro della mensa a terra (x=0, y=0, z=0 pavimento della navata); l'altare guarda verso -Y; con SOLO_PEZZO=1 niente muro né pavimento"}},
              open(os.path.join(OUT, "altare.json"), "w"), indent=1, ensure_ascii=False, default=float)
    print("ALTARE OK", tipo, posizione, bordo, gradini, tovaglie, frontale, croce, candelieri, dietro, oggetti, vicini, "rotta" if ROTTA else "")
