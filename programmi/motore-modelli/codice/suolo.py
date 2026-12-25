# Suolo e strade del villaggio: un pezzo di terreno (10-12 × 7-8 m) attraversato da una strada, occupato da un'aia
# o segnato da un sentiero. Uso a sé: python3 suolo.py SEME CARTELLA -> CARTELLA/suolo.blend + suolo.json
#   SCHEDE='{"tipo":"ciottolato","disposizione":"a_ventaglio_o_archi","sopra":["pozzanghere"]}' fissa le scelte.
# Scheda delle variabili: ricerca-reale/schede-variabili/suolo.json (con «dislivello», gruppo G6); numeri in regole/suolo.json.
# Dal reale (foto di carrarecce, strade bianche, selciati di fiume, aie, strade di legno di Novgorod):
#  - i carri non passano mai nello stesso punto: due o tre coppie di solchi vicini, con la cresta in mezzo dove l'erba resiste;
#  - l'acqua si ferma nei solchi e nelle conche; attorno alla pozzanghera la terra è più scura e più liscia (anello bagnato);
#  - nei selciati vecchi i ciottoli saltano a gruppi: resta una buca di terra, spesso con l'acqua, e i sassi del bordo inclinati;
#  - lungo i solchi i ciottoli affondano; fra le pietre cresce l'erba dove non si passa (ai bordi, non nelle carreggiate);
#  - nel fango restano impronte di zoccoli (a ferro di cavallo, 12 cm) e di piedi, più fitte dove si passa.
# La strada corre lungo x; y è il traverso. Si guarda da y<0.
import math, os, sys, json, subprocess
import numpy as np
from scipy.ndimage import gaussian_filter, zoom, label, binary_dilation, grey_dilation
QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
from porta import _variabile
import importlib.util as _iu
_spec = _iu.spec_from_file_location("forme_recinzione", os.path.join(QUI, "forme", "recinzione.py")); FR = _iu.module_from_spec(_spec); _spec.loader.exec_module(FR)
lin, smooth = FR.lin, FR.smooth

if __name__ == "__main__":
    import bpy
    from schede import RegoleSchede, fattore_sposta
    from regole import RICERCA, CARTELLA_REGOLE
    SEME, OUT = int(sys.argv[-2]), sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _sc = json.loads(os.environ.get("SCHEDE", "{}") or "{}")
    R = RegoleSchede("suolo", SEME, lusso=_sc.get("lusso"))
    SC = R._scelte; REG = json.load(open(os.path.join(CARTELLA_REGOLE, "suolo.json"), encoding="utf-8"))
    sv = json.load(open(os.path.join(RICERCA, "schede-variabili", "suolo.json"), encoding="utf-8"))
    CM = sv.get("caso_medio", "")
    STATO = SC.get("stato", "usato").split(".")[-1]
    contesto = {"V-LUS": R.scale.get("V-LUS"), "V-STA": STATO, "V-STG": SC.get("stagione", "estate"), "V-MET": SC.get("meteo")}
    rr = np.random.default_rng(SEME + 5); rm = R.caso("misure_suolo")
    def freq(sez, vid):
        v = _variabile(sv, sez, vid); out = {}
        for x in v["valori"]:
            f = x.get("frequenza", 0.0)
            for cod, fatt in (x.get("sposta") or {}).items():
                if contesto.get(cod):
                    try: f *= fattore_sposta(cod, fatt, contesto[cod], CM)
                    except Exception: pass
            out[x["id"]] = f
        return out
    def estrai(nome, sez, vid, ammessi=None):
        if nome in SC and (ammessi is None or SC[nome] in ammessi): return SC[nome]
        fq = freq(sez, vid); ids = [k for k in fq if ammessi is None or k in ammessi]
        p = np.array([max(fq.get(k, 0.0), 1e-6) for k in ids]); return ids[int(R.caso(nome).choice(len(ids), p=p / p.sum()))]
    def molti(nome, sez, vid, vuoto=None):
        if nome in SC: return list(SC[nome]) if isinstance(SC[nome], list) else [SC[nome]]
        out = [k for k, f in freq(sez, vid).items() if k != vuoto and R.caso(nome + k).random() < f]
        if vuoto and not out: out = [vuoto]
        return out

    # ================================================================ scelte e coerenze
    tipo = estrai("tipo", "forma_base", "tipo")
    PIETRE = tipo in ("ciottolato", "lastricato", "mattoni_a_terra")
    aia_lastricata = False
    if tipo == "aia_battuta_o_lastricata": aia_lastricata = SC.get("aia", "lastricata" if R.caso("aia").random() < 0.4 else "battuta") == "lastricata"
    disp_ok = {"ciottolato": ["libera", "a_corsi_irregolari", "a_ventaglio_o_archi", "a_quadri_o_riquadri", "a_disegni"],
               "lastricato": ["libera", "a_correre", "sfalsata", "a_corsi_irregolari", "a_quadri_o_riquadri"],
               "mattoni_a_terra": ["a_spina_di_pesce", "a_correre", "sfalsata", "a_quadri_o_riquadri", "a_disegni"],
               "tavolato_su_fango": ["a_correre"]}.get(tipo, ["libera"])
    if aia_lastricata: disp_ok = ["libera", "a_corsi_irregolari", "sfalsata"]; PIETRE = True
    disposizione = estrai("disposizione", "forma_base", "disposizione", disp_ok)
    dislivello = estrai("dislivello", "struttura", "dislivello")
    sezione = estrai("sezione", "forma_base", "sezione")
    if tipo in ("prato", "sentiero_d_erba", "aia_battuta_o_lastricata", "tavolato_su_fango") and sezione == "a_schiena_con_cunette_ai_lati": sezione = "piatta"
    dettagli = molti("dettagli", "struttura", "dettagli")
    STRADA = tipo not in ("sentiero_d_erba", "prato", "aia_battuta_o_lastricata")
    if not STRADA or tipo == "tavolato_su_fango": dettagli = [d for d in dettagli if d != "solchi_dei_carri"]
    if tipo == "prato": dettagli = [d for d in dettagli if d in ("pietre_di_guado", "gradini_su_pendio")]
    if sezione == "a_gradoni" and "gradini_su_pendio" not in dettagli: dettagli.append("gradini_su_pendio")
    if "gradini_su_pendio" in dettagli:
        if dislivello in ("piano", "strada_incassata"): dislivello = "pendio_dolce"
        dettagli = [d for d in dettagli if d != "solchi_dei_carri"]
    sopra = molti("sopra", "sopra_addosso", "sopra", vuoto="niente")
    if "niente" in sopra and len(sopra) > 1: sopra.remove("niente")
    NEVE = "neve_o_brina" in sopra
    if NEVE: sopra = [s for s in sopra if s not in ("polvere", "fango", "erba_fra_le_pietre", "letame_e_paglia")] or ["neve_o_brina"]
    if "polvere" in sopra: sopra = [s for s in sopra if s not in ("pozzanghere", "fango")]
    if "erba_fra_le_pietre" in sopra and not PIETRE: sopra = [s for s in sopra if s != "erba_fra_le_pietre"] or ["niente"]
    BAGNATO = "pozzanghere" in sopra or "fango" in sopra or tipo == "tavolato_su_fango"
    bordi = [estrai("bordo_sinistro", "attorno", "ai_bordi"), estrai("bordo_destro", "attorno", "ai_bordi")]
    if "tombino_o_ponticello" in dettagli and "fosso" not in bordi and sezione != "a_schiena_con_cunette_ai_lati": bordi[0] = "fosso"
    mat_ok = {"ciottolato": ["pietra_locale", "ghiaia_di_fiume"], "lastricato": ["pietra_locale"], "mattoni_a_terra": ["mattone"], "tavolato_su_fango": ["legno"],
              "ghiaia_o_breccia": ["ghiaia_di_fiume", "pietra_locale"]}.get(tipo, ["terra_locale"])
    if aia_lastricata: mat_ok = ["pietra_locale"]
    materia = estrai("materia", "materiali_finitura_decoro", "materiale", mat_ok)
    colori_c = estrai("colore_dei_ciottoli", "materiali_finitura_decoro", "colore_dei_ciottoli") if PIETRE else None
    if disposizione == "a_disegni": colori_c = "due_colori_a_disegno"
    NEVE_H = (float(rm.uniform(0.03, 0.07)) if R.caso("neve").random() < 0.65 else 0.0) if NEVE else 0.0      # 0 = brina
    R.registro["scelte"].update({"tipo": tipo, "disposizione": disposizione, "sezione": sezione, "dettagli": dettagli, "dislivello": dislivello, "sopra": sopra,
                                 "ai_bordi": bordi, "materia": materia, "colore_dei_ciottoli": colori_c, "aia": ("lastricata" if aia_lastricata else "battuta") if tipo.startswith("aia") else None,
                                 "neve_o_brina": ("neve" if NEVE_H else "brina") if NEVE else None})

    # ================================================================ misure e griglie
    LX = float(rm.uniform(*REG["pezzo_m"]["lungo"])); LY = float(rm.uniform(*REG["pezzo_m"]["largo"]))
    chiave_l = "aia" if tipo.startswith("aia") else ("sentiero" if tipo in ("sentiero_d_erba", "prato") else ("strada_incassata" if dislivello == "strada_incassata" else "strada"))
    W = float(rm.uniform(*REG["larghezza_m"][chiave_l]))
    if tipo == "tavolato_su_fango": W = min(W, 3.6)
    R.registro["misure"].update({"pezzo": [round(LX, 1), round(LY, 1)], "larghezza": round(W, 2)})
    D = REG["griglia_m"]; SUB = REG["immagine_per_cella"]; DI = D / SUB
    GX0, GX1, GY0, GY1 = -LX / 2, LX / 2, -LY / 2, LY / 2
    nxi, nyi = int(round(LX / DI)) + 1, int(round(LY / DI)) + 1
    xi = np.linspace(GX0, GX1, nxi); yi = np.linspace(GY0, GY1, nyi); Xi, Yi = np.meshgrid(xi, yi, indexing="ij"); shi = Xi.shape
    def rum2(cella_m, s, aniso=1.0):
        c = max(int(cella_m / DI), 1); cy_ = max(int(cella_m * aniso / DI), 1)
        z = np.random.default_rng(abs(int(s))).normal(size=(shi[0] // c + 3, shi[1] // cy_ + 3))
        z = zoom(z, (c, cy_), order=3)[:shi[0], :shi[1]]; return (z - z.mean()) / (z.std() + 1e-9)
    n_big = rum2(1.6, SEME + 1); n_mid = rum2(0.35, SEME + 2); n_fine = rum2(0.06, SEME + 3); n_gr = rum2(0.02, SEME + 4)
    FASE = float(rm.uniform(0, 6.28)); AMP = float(rm.uniform(0.05, 0.35)) * (0.3 if tipo.startswith("aia") else 1.0)
    def yc(x): return AMP * np.sin(np.asarray(x) * 0.35 + FASE) + (0.0 if not tipo.startswith("aia") else 0.0)
    T = Yi - yc(Xi)                                                    # traverso dal centro della strada
    if tipo.startswith("aia"):                                         # aia: rettangolo dagli angoli tondi (o tonda), al centro
        tonda = R.caso("aia_forma").random() < 0.35; ax_, ay_ = min(W * 0.75, LX * 0.36), min(W / 2, LY * 0.36)
        if tonda: dist = np.hypot(Xi / ax_, T / ay_) - 1
        else: dist = np.maximum(np.abs(Xi) / ax_, np.abs(T) / ay_) ** 6 ** 0 - 1 if False else (np.hypot(np.maximum(np.abs(Xi) - ax_ + 0.8, 0), np.maximum(np.abs(T) - ay_ + 0.8, 0)) - 0.8) / ay_
        R.registro["misure"]["aia"] = {"forma": "tonda" if tonda else "quadra", "lungo": round(2 * ax_, 2), "largo": round(2 * ay_, 2)}
        DENTRO = smooth(0.04, -0.04, dist + 0.025 * n_mid * (not aia_lastricata))
    else:
        bordo_r = 0.08 * n_mid + 0.04 * n_fine
        DENTRO = smooth(W / 2 + 0.15, W / 2 - 0.15, np.abs(T) + bordo_r * (0 if PIETRE else 1) * 1.5)
    # ---------------------------------------------------------------- quote (sulla griglia fine; la maglia ne prende una ogni SUB)
    Z = 0.05 * n_big + 0.006 * n_mid
    PEND = 0.0
    if dislivello == "pendio_dolce": PEND = float(rm.uniform(0.05, 0.1)) * (1 if rm.random() < 0.5 else -1); Z += PEND * Xi
    YS = None; SALTO = 0.0
    if dislivello in ("terrazzo_con_muretto_a_secco", "scarpata_erbosa"):
        SALTO = float(rm.uniform(*REG["terrazzo"]["salto_m"])); YS = (W / 2 + float(rm.uniform(0.6, 1.2))) if not tipo.startswith("aia") else ay_ + 0.7
        YS = min(YS, GY1 - 1.2)
        larg = REG["terrazzo"]["scarpa"] * SALTO + 0.05 if dislivello == "terrazzo_con_muretto_a_secco" else float(rm.uniform(0.9, 1.6))
        Z += SALTO * smooth(YS, YS + larg, T + 0.06 * n_mid * (dislivello == "scarpata_erbosa"))
        R.registro["misure"]["salto"] = round(SALTO, 2)
    if dislivello == "strada_incassata":
        SALTO = float(rm.uniform(0.7, 1.5)); lb = float(rm.uniform(1.0, 1.6))
        Z += SALTO * smooth(W / 2 + 0.1, W / 2 + lb, np.abs(T) + 0.2 * n_big + 0.04 * n_mid)
        R.registro["misure"]["incasso"] = round(SALTO, 2)
    SE = REG["sezione"]
    if sezione == "a_schiena_con_cunette_ai_lati":
        sch = float(rm.uniform(*SE["schiena_m"])); cun = float(rm.uniform(*SE["cunetta_m"]))
        Z += sch * np.clip(1 - (T / (W / 2)) ** 2, 0, 1) - cun * np.exp(-((np.abs(T) - W / 2 - 0.1) / 0.22) ** 2)
    elif sezione == "a_conca_con_scolo_al_centro":
        Z -= float(rm.uniform(*SE["conca_m"])) * np.clip(1 - (T / (W / 2)) ** 2, 0, 1) ** 1.5
    # solchi dei carri: più coppie, cresta in mezzo
    SOLCHI = []
    if "solchi_dei_carri" in dettagli:
        SO = REG["solchi"]; car = float(rm.uniform(*SO["carreggiata_m"])); nt_ = int(rm.integers(SO["tracce"][0], SO["tracce"][1] + 1))
        dmax = float(rm.uniform(*SO["profondo_m"]["bagnato" if BAGNATO else "secco"])) * (0.35 if PIETRE else 1.0)
        prof_x = dmax * (0.55 + 0.45 * smooth(-1.5, 1.5, n_big + 0.5 * n_mid)) * (0.7 + 0.3 * np.clip(rum2(0.5, SEME + 21, aniso=0.4), -1.5, 1.5) / 1.5)   # conche lungo il solco: lì si ferma l'acqua
        for k in range(nt_):
            off = float(rm.normal(0, 0.18)) + (0 if k == 0 else float(rm.choice([-1, 1]) * rm.uniform(0.15, 0.35)))
            wob = 0.06 * np.sin(Xi * rm.uniform(0.3, 0.9) + rm.uniform(0, 6))
            wd = float(rm.uniform(*SO["largo_m"])); f_ = 1.0 if k == 0 else float(rm.uniform(0.35, 0.7))
            for s_ in (-1, 1):
                d_ = np.abs(T - (off + s_ * car / 2 + wob)) / (wd / 2)
                Z += prof_x * f_ * (-np.clip(1 - d_ ** 2, 0, 1) + 0.25 * np.exp(-((d_ - 1.4) / 0.5) ** 2))
            SOLCHI.append((off, car, wd))
        R.registro["misure"]["solchi"] = {"carreggiata": round(car, 2), "tracce": nt_, "profondi": round(dmax, 3)}
    # fosso a lato
    FOSSI = []
    for k_, b_ in enumerate(bordi):
        if b_ == "fosso":
            sgn = -1 if k_ == 0 else 1; yf = sgn * (W / 2 + float(rm.uniform(0.7, 1.1))); lf = float(rm.uniform(0.9, 1.4)); pf = float(rm.uniform(0.35, 0.6))
            if tipo.startswith("aia"): yf = sgn * (ay_ + 0.9)
            if dislivello == "strada_incassata": yf = sgn * (W / 2 + 0.1); lf = 0.6; pf = 0.15     # fra le sponde il fosso è una cunetta al piede
            Z -= pf * np.clip(1 - (np.abs(T - yf) / (lf / 2)) ** 1.8, 0, 1)
            FOSSI.append((yf, lf, pf))
    # rivolo per le pietre di guado
    GUADO = None
    if "pietre_di_guado" in dettagli:
        xg = float(rm.uniform(-LX * 0.25, LX * 0.25)); lg = float(rm.uniform(0.7, 1.1)); ang_g = float(rm.uniform(-0.35, 0.35))
        dg = (Xi - xg) * math.cos(ang_g) - Yi * math.sin(ang_g) + 0.08 * n_mid
        Z -= 0.16 * np.clip(1 - (dg / (lg / 2)) ** 2, 0, 1); GUADO = (xg, lg, ang_g)
    # canaletta di scolo: traverso obliquo (terra) o lungo un lato (strade di pietra)
    CANALE = None
    if "canaletta_di_scolo" in dettagli:
        if PIETRE or sezione == "a_schiena_con_cunette_ai_lati":
            sgn = 1 if bordi[1] != "fosso" else -1; CANALE = ("lato", sgn * (W / 2 - 0.18), 0.25)
            Z -= 0.07 * np.clip(1 - ((T - CANALE[1]) / 0.13) ** 2, 0, 1)
        else:
            xc_ = float(rm.uniform(-LX * 0.3, LX * 0.3)); ang_c = float(rm.uniform(0.3, 0.6)); CANALE = ("traverso", xc_, ang_c)
            dc = (Xi - xc_) * math.cos(ang_c) - T * math.sin(ang_c)
            Z -= 0.08 * np.clip(1 - (dc / 0.14) ** 2, 0, 1) * smooth(W / 2 + 0.5, W / 2, np.abs(T))
    # gradini su pendio: alzate ogni 0,9-1,6 m lungo la strada (pali o pietre di testa), pedata in piano
    GRADINI = []
    if "gradini_su_pendio" in dettagli:
        passo_g = float(rm.uniform(0.9, 1.6)); xs_g = np.arange(GX0 + 1.0, GX1 - 0.8, passo_g)
        alz = abs(PEND) * passo_g
        Zr = Z - PEND * Xi
        k_ = np.floor((Xi - GX0 - 1.0) / passo_g); fr_ = (Xi - GX0 - 1.0) / passo_g - k_
        stepz = (k_ + smooth(0.0, 0.06, fr_ - 0.94) * 0 + smooth(0.9, 1.0, fr_)) * passo_g * PEND
        Z = np.where(DENTRO > 0.5, Zr + PEND * (GX0 + 1.0) + stepz, Z) * 1.0
        Z = gaussian_filter(Z, 1.5) * 0.3 + Z * 0.7
        GRADINI = list(xs_g); R.registro["misure"]["gradini"] = {"passo": round(passo_g, 2), "alzata": round(alz, 3)}
    # buche dei ciottoli mancanti (selciati vecchi o usati)
    BUCHE = []
    if PIETRE and STATO != "nuovo" or (tipo == "ciottolato" and R.caso("buche").random() < 0.5):
        BQ = REG["buche_ciottoli"]; nb = int(rm.integers(BQ["quante"][0], BQ["quante"][1] + 1)) if STATO in ("vecchio", "in_rovina") or PIETRE else 1
        for k in range(nb):
            bx = float(rm.uniform(GX0 + 1.5, GX1 - 1.5)); bt = float(rm.uniform(-W / 2 + 0.4, W / 2 - 0.4)) if not tipo.startswith("aia") else float(rm.uniform(-ay_ + 0.5, ay_ - 0.5))
            if SOLCHI and rm.random() < 0.6: bt = SOLCHI[0][0] + rm.choice([-1, 1]) * SOLCHI[0][1] / 2
            br = float(rm.uniform(*BQ["r_m"])); BUCHE.append((bx, bt, br))
            db = np.hypot((Xi - bx) / br, (T - bt) / (br * rm.uniform(0.6, 1.0))) + 0.25 * n_mid
            Z -= float(rm.uniform(0.04, 0.08)) * smooth(1.0, 0.55, db)
    if not PIETRE and tipo not in ("prato", "sentiero_d_erba"):        # terra smossa: grumi e piccole conche dove ristagna
        Z += 0.0025 * n_fine * DENTRO + 0.005 * n_mid * DENTRO + 0.006 * smooth(1.2, 2.2, n_mid) * DENTRO * ("fango" in sopra)
    if tipo == "aia_battuta_o_lastricata" and not aia_lastricata:   # aia battuta: liscia, un po' più alta al centro (scolo verso fuori)
        Z = Z * (1 - DENTRO) + (gaussian_filter(Z, 8) + 0.04 * smooth(0.0, -0.8, dist)) * DENTRO
    # impronte di zoccoli e piedi nel fango (dal reale: a coppie lungo una pista, più fitte nel mezzo)
    IMPRONTE = "impronte_di_zoccoli" in sopra or "fango" in sopra
    if IMPRONTE and not PIETRE:
        npi = int(LX * W * REG["fango"]["impronte_m2"] * (1.5 if "impronte_di_zoccoli" in sopra else 0.6))
        px_ = rr.uniform(GX0 + 0.3, GX1 - 0.3, npi); pt_ = rr.normal(0, W * 0.22, npi)
        for k in range(npi):
            ix, iy = int((px_[k] - GX0) / DI), int((pt_[k] + yc(px_[k]) - GY0) / DI)
            ang = rr.normal(0, 0.25) + (0 if rr.random() < 0.5 else math.pi); zoc = rr.random() < 0.65
            r_ = 0.06 if zoc else 0.05; n_ = int(r_ * 2.6 / DI)
            if ix - n_ < 0 or iy - n_ < 0 or ix + n_ >= shi[0] or iy + n_ >= shi[1]: continue
            yy, xx = np.mgrid[-n_:n_ + 1, -n_:n_ + 1] * DI; u = xx * math.cos(ang) + yy * math.sin(ang); v = -xx * math.sin(ang) + yy * math.cos(ang)
            if zoc:                                                    # zoccolo ferrato: ferro a U più profondo, fettone al centro
                rad = np.hypot(u / 1.0, v / 1.12); ring = np.exp(-((rad - r_ * 0.8) / 0.012) ** 2) * (u > -r_ * 0.55); cup = smooth(r_, r_ * 0.5, rad) * 0.5
                dz = -(0.012 * ring + 0.008 * cup) * (1.0 if BAGNATO else 0.5)
            else:                                                      # piede o suola: ovale allungato, tacco
                rad = np.hypot(u / 0.6, v / 1.4); dz = -0.012 * smooth(r_ * 0.9, r_ * 0.5, rad) * (1.0 if BAGNATO else 0.4)
            Z[ix - n_:ix + n_ + 1, iy - n_:iy + n_ + 1] += dz * DENTRO[ix, iy]
    Z_terra = Z.copy()                                                 # quota senza neve: sassi, pietre e dettagli poggiano qui
    if NEVE_H:                                                         # neve: manto morbido, tracce dei carri e dei piedi più basse e sporche
        trac = np.zeros(shi)
        for off, car, wd in SOLCHI or [(0.0, 1.25, 0.2)]:
            for s_ in (-1, 1): trac = np.maximum(trac, smooth(wd * 0.9, wd * 0.3, np.abs(T - (off + s_ * car / 2))))
        trac = np.maximum(trac, 0.6 * smooth(0.45, 0.1, np.abs(T - 0.2 * np.sin(Xi * 0.8))) * smooth(-0.2, 0.8, n_mid)) * DENTRO * (STRADA or tipo.startswith("aia"))
        Z += gaussian_filter(NEVE_H * (1 - 0.85 * trac) * (1 + 0.25 * n_mid), 3)
    else: trac = np.zeros(shi)
    # ---------------------------------------------------------------- acqua: pozzanghere nei solchi e nelle conche, rivolo, fosso
    ACQUA = np.zeros(shi, bool); LIVELLO = np.full(shi, -9.0)
    Zs_ = gaussian_filter(Z, 2.0)
    def riempi(cx, cy, prof, rmax):
        ix, iy = int((cx - GX0) / DI), int((cy - GY0) / DI)
        if not (0 < ix < shi[0] - 1 and 0 < iy < shi[1] - 1): return 0
        n_ = int(rmax / DI); a0, a1, b0, b1 = max(ix - n_, 0), min(ix + n_, shi[0] - 1), max(iy - n_, 0), min(iy + n_, shi[1] - 1)
        zz = Zs_[a0:a1, b0:b1]; ci, cj = np.unravel_index(np.argmin(zz), zz.shape)
        for _ in range(12):                                            # abbassa il pelo finché l'acqua resta nella sua conca
            lev = zz[ci, cj] + prof; lab, _ = label(zz < lev); m = lab == lab[ci, cj]
            if not (m[0].any() or m[-1].any() or m[:, 0].any() or m[:, -1].any()): break
            prof *= 0.7
        else: return 0
        if m.sum() < 20: return 0
        ACQUA[a0:a1, b0:b1] |= m; LIVELLO[a0:a1, b0:b1] = np.where(m, np.maximum(LIVELLO[a0:a1, b0:b1], lev), LIVELLO[a0:a1, b0:b1]); return int(m.sum())
    POZZ = 0
    def pozza(cx, cy, a_, b_, prof, ang=0.0):
        """Pozzanghera dal reale: conca scavata dall'acqua stessa (bordo frastagliato), pelo poco sotto il bordo più basso."""
        global Z
        n_ = int((max(a_, b_) * 1.6) / DI); ix, iy = int((cx - GX0) / DI), int((cy - GY0) / DI)
        a0, a1, b0, b1 = max(ix - n_, 0), min(ix + n_, shi[0]), max(iy - n_, 0), min(iy + n_, shi[1])
        if a1 - a0 < 8 or b1 - b0 < 8: return 0
        xx, yy = Xi[a0:a1, b0:b1] - cx, Yi[a0:a1, b0:b1] - cy; u = xx * math.cos(ang) + yy * math.sin(ang); v = -xx * math.sin(ang) + yy * math.cos(ang)
        d = np.hypot(u / a_, v / b_) + 0.22 * n_mid[a0:a1, b0:b1] + 0.08 * n_fine[a0:a1, b0:b1]
        Z[a0:a1, b0:b1] -= prof * smooth(1.05, 0.55, d)
        zz = Z[a0:a1, b0:b1]; anello = (d > 0.95) & (d < 1.1)
        if not anello.any(): return 0
        lev = float(np.percentile(zz[anello], 15)) - 0.004
        m = (d < 1.12) & (zz < lev)
        ACQUA[a0:a1, b0:b1] |= m; LIVELLO[a0:a1, b0:b1] = np.where(m, np.maximum(LIVELLO[a0:a1, b0:b1], lev), LIVELLO[a0:a1, b0:b1]); return int(m.sum() > 30)
    if "pozzanghere" in sopra or (NEVE and BAGNATO):
        PQ = REG["pozzanghere"]; npz = int(rm.integers(PQ["quante"][0], PQ["quante"][1] + 1))
        for k in range(npz):
            cx = float(rm.uniform(GX0 + 0.9, GX1 - 0.9)); a_, b_, ang = float(rm.uniform(0.25, 0.7)), float(rm.uniform(0.18, 0.45)), float(rm.normal(0, 0.3))
            if SOLCHI and rm.random() < 0.65:                          # nel solco: lunga e stretta, segue la ruota
                off, car, wd = SOLCHI[0]; cy = float(yc(cx)) + off + rm.choice([-1, 1]) * car / 2; a_ = float(rm.uniform(0.5, 1.4)); b_ = wd * float(rm.uniform(0.9, 1.6)); ang = 0.0
            elif BUCHE and rm.random() < 0.5: bx, bt, br = BUCHE[int(rm.integers(len(BUCHE)))]; cx, cy = bx, float(yc(bx)) + bt; a_ = b_ = br * 0.7
            else: cy = float(yc(cx)) + float(rm.uniform(-W / 2 + 0.4, W / 2 - 0.4)) if not tipo.startswith("aia") else float(rm.uniform(-ay_ * 0.8, ay_ * 0.8))
            POZZ += pozza(cx, cy, a_, b_, float(rm.uniform(*PQ["profonde_m"])), ang)
    Zs_ = gaussian_filter(Z, 2.0)
    for yf, lf, pf in FOSSI:                                           # acqua nel fondo del fosso (non sempre)
        if BAGNATO or R.caso("fosso_acqua").random() < 0.5:
            m = (np.abs(T - yf) < lf * 0.22); LIVELLO = np.where(m, np.maximum(LIVELLO, Zs_ + 0.0) * 0 + (Zs_.min() * 0 + (gaussian_filter(Z, 6) - pf * 0.55)), LIVELLO)
            ACQUA |= m & (Z < LIVELLO)
    if GUADO:
        xg, lg, ang_g = GUADO; dg = (Xi - xg) * math.cos(ang_g) - Yi * math.sin(ang_g); m = np.abs(dg) < lg * 0.32
        LIVELLO = np.where(m, gaussian_filter(Z, 10) - 0.06 + PEND * 0, LIVELLO); ACQUA |= m & (Z < LIVELLO)
    R.registro["misure"]["pozzanghere"] = POZZ
    BAGN = gaussian_filter(binary_dilation(ACQUA, iterations=max(1, int(REG["pozzanghere"]["anello_bagnato_m"] / DI))).astype(float), 4) * (1 - ACQUA)
    # ---------------------------------------------------------------- colori, ruvidità e rilievo fine
    TI = REG["tinte"]
    pend_ = np.hypot(*np.gradient(gaussian_filter(Z, 2), DI))         # pendenza: sulle scarpate ripide la terra è nuda
    ripido = smooth(0.6, 1.1, pend_)
    def tri(nome): t_ = TI[nome]; return lin(t_["base"]), lin(t_["scuro"]), lin(t_["chiaro"])
    tb, ts, tc = tri("terra_aia" if tipo.startswith("aia") and not aia_lastricata else "terra")
    TERRA = tb[None, None] * (1 + 0.12 * n_mid[..., None] + 0.06 * n_fine[..., None]) + (ts - tb)[None, None] * (0.6 * smooth(0.5, 2.0, -n_mid))[..., None] + (tc - tb)[None, None] * (0.5 * smooth(0.8, 2.2, n_fine))[..., None]
    sass = smooth(1.6, 2.4, n_gr) * (0.6 if tipo != "aia_battuta_o_lastricata" else 0.2)     # sassolini nella terra
    TERRA = TERRA * (1 - sass[..., None] * 0.5) + lin([0.62, 0.6, 0.55])[None, None] * (sass * 0.5)[..., None]
    ERBA = lin(TI["erba"])[None, None] * (1 + 0.16 * n_big[..., None] + 0.12 * n_mid[..., None] + 0.08 * n_fine[..., None])
    if tipo == "ghiaia_o_breccia":                                     # ghiaia: mosaico di sassolini (Voronoi) con le fughe di terra
        from scipy.spatial import cKDTree
        gb, gs, gc = tri("ghiaia"); g1 = np.zeros(shi); g2 = np.zeros(shi)
        dent = DENTRO > 0.02; P_ = np.c_[Xi[dent], Yi[dent]]
        npb = int(dent.sum() * DI * DI / (0.022 ** 2)); semi_ = np.c_[rr.uniform(GX0, GX1, npb), rr.uniform(GY0, GY1, npb)]
        dd, ii_ = cKDTree(semi_).query(P_, k=2, workers=-1)
        fug = smooth(0.0, 0.004, dd[:, 1] - dd[:, 0]); tint = np.random.default_rng(SEME + 9).uniform(-1, 1, npb)[ii_[:, 0]]
        g1[dent] = fug; g2[dent] = tint; dome = np.zeros(shi); dome[dent] = np.sqrt(np.clip(1 - (dd[:, 0] / 0.016) ** 2, 0, 1))
        SUP = gb[None, None] * (1 + 0.38 * g2[..., None] + 0.05 * n_mid[..., None]) + (gc - gb)[None, None] * (0.5 * smooth(0.3, 1.0, g2))[..., None]
        brec = materia == "pietra_locale"                              # breccia: più spigolosa e grigia; di fiume: tonda e calda
        if not brec: SUP = SUP * np.array([1.04, 1.0, 0.93])[None, None]
        GH = REG["ghiaia"]
        scuri = np.random.default_rng(SEME + 11).random(npb)[ii_[:, 0]] < GH["sassi_scuri"]      # sassi di altra pietra, scuri e bagnati
        ds_ = np.zeros(shi); ds_[dent] = scuri; SUP = SUP * (1 - (1 - GH["scuro_su"]) * ds_[..., None])
        SUP = SUP * (GH["fuga_min"] + (1 - GH["fuga_min"]) * g1[..., None]) + TERRA * GH["fuga_terra"] * (1 - g1[..., None])
        # da lontano la ghiaia vera non è un grigio uniforme: le carreggiate sono compatte, scure di terra fine e umidità,
        # la ghiaia sciolta chiara resta sulla schiena e ai margini; chiazze grandi dove affiora la terra (foto di strade bianche)
        fini = smooth(-0.3, 0.9, n_big + 0.5 * n_mid) * GH["chiazze_terra"]
        for off_, car_, wd_ in SOLCHI:
            for sg_ in (-1, 1): fini = np.maximum(fini, smooth(wd_ * 1.4, wd_ * 0.4, np.abs(T - off_ - sg_ * car_ / 2)) * GH["carreggiata_terra"])
        SUP = SUP * (1 - fini[..., None]) + TERRA * GH["terra_scura"] * fini[..., None]
    elif tipo == "tavolato_su_fango" or "fango" in sopra: SUP = TERRA * 0.55 + lin(TI["fango"])[None, None] * 0.45
    else: SUP = TERRA
    # quanto la superficie è consumata: carreggiate nude, bordi verdi, cresta d'erba fra i solchi
    nudo = DENTRO.copy()
    if STRADA and SOLCHI and tipo in ("terra_battuta", "ghiaia_o_breccia") and R.caso("cresta").random() < REG["solchi"]["cresta_erbosa"]:
        off, car, wd = SOLCHI[0]; cr_ = smooth(car / 2 - wd * 0.9, car / 2 - wd * 2.2, np.abs(T - off)) * smooth(-0.6, 0.6, n_mid + 0.3)
        nudo = nudo * (1 - 0.85 * cr_); R.registro["misure"]["cresta_erbosa"] = True
    if tipo == "sentiero_d_erba": nudo = smooth(0.25, -0.2, np.abs(T) - W * 0.25 + 0.15 * n_mid) * smooth(-1.4, 0.2, n_mid)
    if tipo == "prato": nudo = smooth(0.15, -0.05, np.abs(T - 0.15 * np.sin(Xi)) - 0.22) * smooth(-1.6, 0.2, n_mid) * (0.95 if GRADINI or "gradini_su_pendio" in dettagli else 0.8)
    for yf, lf, pf in FOSSI: nudo = np.maximum(nudo, smooth(lf * 0.35, lf * 0.15, np.abs(T - yf)) * 0.7)
    if "case" in bordi:                                                 # striscia di gocciolatoio sotto la gronda: ghiaino lavato
        for k_, b_ in enumerate(bordi):
            if b_ == "case": sgn = -1 if k_ == 0 else 1; nudo = np.maximum(nudo, smooth(0.25, 0.05, np.abs(T - sgn * (W / 2 + 0.6))) * 0.9)
    if PIETRE:
        nudo = np.maximum(nudo, DENTRO); SUP = SUP * 0.62 * (1 + 0.15 * n_fine[..., None])          # fughe: terra scura e grumosa, non sabbia
    COL = ERBA * (1 - nudo[..., None]) + SUP * nudo[..., None]
    rip_ = ripido * (1 - DENTRO * (PIETRE or tipo == "tavolato_su_fango"))
    COL = COL * (1 - 0.9 * rip_[..., None]) + TERRA * (0.9 * rip_ * (1 + 0.15 * n_mid))[..., None]
    RUV = np.full(shi, 0.92) - 0.05 * DENTRO * (tipo == "aia_battuta_o_lastricata")
    if "polvere" in sopra: COL = COL * (1 - (0.08 if tipo == "ghiaia_o_breccia" else 0.35) * DENTRO[..., None]) + lin([0.72, 0.66, 0.55])[None, None] * ((0.08 if tipo == "ghiaia_o_breccia" else 0.35) * DENTRO)[..., None]; RUV = RUV + 0.05 * DENTRO
    if "fango" in sopra or tipo == "tavolato_su_fango":                # fango: scuro, lucido dove è più bagnato, con grumi
        fz = DENTRO * smooth(-0.5, 0.8, n_mid + 0.4 * n_fine - 4 * (Z - Zs_)) if tipo != "tavolato_su_fango" else smooth(0.0, 1.0, np.ones(shi))
        COL = COL * (1 - 0.75 * fz[..., None]) + lin(TI["fango"])[None, None] * (1 + 0.15 * n_fine[..., None]) * (0.75 * fz)[..., None]
        RUV = RUV - REG["fango"]["lucido"] * fz * smooth(0.0, 1.0, n_mid + 0.5)
    if BAGNATO: COL = COL * (1 - 0.35 * BAGN[..., None]); RUV = RUV - 0.45 * BAGN
    if NEVE:
        if NEVE_H:
            bianco = (1 - trac * 0.9) * (1 - ACQUA) * (1 - 0.6 * ripido)
            sporco = trac * DENTRO
            COL = COL * (1 - bianco[..., None]) + lin(TI["neve"])[None, None] * (1 + 0.03 * n_fine[..., None]) * bianco[..., None]
            COL = COL * (1 - 0.5 * sporco[..., None]) + lin([0.42, 0.38, 0.33])[None, None] * (0.5 * sporco)[..., None]; RUV = RUV * (1 - bianco) + 0.6 * bianco
        else:
            bri = smooth(-0.5, 1.0, n_fine) * 0.55 * (1 - ACQUA)
            COL = COL * (1 - bri[..., None]) + lin([0.85, 0.87, 0.9])[None, None] * bri[..., None]
    if "letame_e_paglia" in sopra:                                      # macchie di letame scuro lungo la pista
        lm = smooth(1.3, 2.0, rum2(0.25, SEME + 12)) * DENTRO
        COL = COL * (1 - 0.7 * lm[..., None]) + lin(TI["letame"])[None, None] * (0.7 * lm)[..., None]; RUV = RUV - 0.25 * lm
    COL = COL * (1 - 0.18 * smooth(0.0, -0.08, Z - Zs_))[..., None]          # cavità più scure (occlusione)
    RUV = np.clip(RUV, 0.12, 1.0)
    HI = 0.01 * n_gr + 0.008 * n_fine + 0.5 * (Z - gaussian_filter(Z, 1.5)) + 0.008 * sass
    if tipo == "ghiaia_o_breccia": HI = HI + 0.012 * dome * g1

    # ================================================================ maglia del suolo e materiale
    Zm = Z[::SUB, ::SUB]; Xm, Ym = Xi[::SUB, ::SUB], Yi[::SUB, ::SUB]; sh = Zm.shape
    def zq(x, y, A=None):
        A = Z if A is None else A
        fx = np.clip((np.asarray(x, float) - GX0) / DI, 0, shi[0] - 1.001); fy = np.clip((np.asarray(y, float) - GY0) / DI, 0, shi[1] - 1.001)
        i0, j0 = np.floor(fx).astype(int), np.floor(fy).astype(int); a, b = fx - i0, fy - j0
        return A[i0, j0] * (1 - a) * (1 - b) + A[i0 + 1, j0] * a * (1 - b) + A[i0, j0 + 1] * (1 - a) * b + A[i0 + 1, j0 + 1] * a * b
    def campo(A, x, y):
        i = np.clip(((np.asarray(x) - GX0) / DI).astype(int), 0, shi[0] - 1); j = np.clip(((np.asarray(y) - GY0) / DI).astype(int), 0, shi[1] - 1); return A[i, j]
    nu, nv = sh; idx = np.arange(nu * nv).reshape(nu, nv)
    Fq = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
    Vt = np.stack([Xm, Ym, Zm], -1).reshape(-1, 3); Ut = np.stack([(Xm - GX0) / (GX1 - GX0), (Ym - GY0) / (GY1 - GY0)], -1).reshape(-1, 2)
    # bordi del pezzo: gonna verso il basso (si legge come zolla, non come foglio)
    msu = FR.Maglia("suolo"); msu.aggiungi(Vt, Fq, np.ones((len(Vt), 3)), Ut)
    def mat_suolo():
        m = bpy.data.materials.new("suolo"); m.use_nodes = True; nt = m.node_tree; p = nt.nodes["Principled BSDF"]
        def img(nome, arr, colore):
            im = bpy.data.images.new(nome, shi[0], shi[1])
            if not colore: im.colorspace_settings.name = "Non-Color"
            a = arr if arr.ndim == 3 else np.repeat(arr[..., None], 3, -1)
            im.pixels.foreach_set(np.concatenate([a, np.ones(shi + (1,))], -1).transpose(1, 0, 2).astype(np.float32).ravel()); im.file_format = "JPEG"; im.pack()
            t_ = nt.nodes.new("ShaderNodeTexImage"); t_.image = im; return t_
        nt.links.new(img("suolo_c", FR.srgb(COL), True).outputs[0], p.inputs["Base Color"])
        nt.links.new(img("suolo_r", RUV, False).outputs[0], p.inputs["Roughness"])
        nn = FR.normali(HI.T / DI * 0.02, 1.0).transpose(1, 0, 2)
        tn = img("suolo_n", nn, False); nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 1.0
        nt.links.new(tn.outputs[0], nm.inputs["Color"]); nt.links.new(nm.outputs[0], p.inputs["Normal"]); return m

    # ================================================================ materiali delle parti
    MAT = {}; MG = {}
    def G(nome):
        if nome not in MG: MG[nome] = FR.Maglia(nome)
        return MG[nome]
    NT = 512
    def tinte_pietra(nome): t_ = TI[nome]; return {"base": t_["base"], "scuro": t_["scuro"], "chiaro": t_["chiaro"]}
    def M(nome):
        if nome in MAT: return MAT[nome]
        s = SEME * 13 + len(MAT)
        if nome in ("pietre", "pietre2", "cordolo"):
            cc = tinte_pietra("pietra_scura" if nome == "pietre2" else "pietra")
            if materia == "ghiaia_di_fiume" and nome == "pietre": cc = {k: list(np.array(v) * np.array([1.0, 0.98, 0.94])) for k, v in cc.items()}
            c, h = FR.trama_pietra(NT, s, cc, licheni=0.25 if STATO != "nuovo" else 0.0, muschio=0.15 if STATO in ("vecchio", "in_rovina") else 0.0)
            MAT[nome] = FR.materiale(nome, c, h, 0.8 if materia != "ghiaia_di_fiume" else 0.6, 4, 0.8)
        elif nome == "mattoni":
            c, h = FR.trama_terra(NT, s, tinte_pietra("mattone"), sassolini=0.15); MAT[nome] = FR.materiale(nome, c, h, 0.85, 3, 0.6)
        elif nome in ("corteccia", "fibra", "tavola"):
            LG = json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", "legno-quercia.json"), encoding="utf-8"))
            col = {"base": LG["colori"]["base"], "scuro": LG["colori"]["vena"], "chiaro": LG["colori"]["chiaro"]}
            grig = [0.55, 0.52, 0.47]; q = 0.55 if STATO != "nuovo" else 0.1
            col = {k: list(np.array(v) * (1 - q) + np.array(grig) * q) for k, v in col.items()}
            if nome == "corteccia":
                RC = json.load(open(os.path.join(CARTELLA_REGOLE, "recinzione.json"), encoding="utf-8")); co = RC["cortecce"]["quercia"]
                c, h = FR.trama_corteccia(NT, s, {k: co[k] for k in ("base", "scuro", "chiaro")}, solcata=True)
            else: c, h = FR.trama_fibra(NT, s, col, nome == "fibra")
            MAT[nome] = FR.materiale(nome, c, h, 0.85, 5, 0.9)
        elif nome == "acqua":
            m = bpy.data.materials.new("acqua"); m.use_nodes = True; p = m.node_tree.nodes["Principled BSDF"]
            p.inputs["Base Color"].default_value = (*lin(TI["acqua"]).tolist(), 1) if not NEVE else (0.55, 0.6, 0.65, 1)
            p.inputs["Roughness"].default_value = 0.06 if not NEVE else 0.3; p.inputs["IOR"].default_value = 1.33; MAT[nome] = m
        else: MAT[nome] = FR.materiale_vertici(nome, {"letame": 0.45, "ferro": 0.5, "foglie": 0.7}.get(nome, 0.8))
        return MAT[nome]
    def sasso(c, dim, seme, ang=0.0, inclina=(0.0, 0.0), sudd=4, spigolo=0.25, rumore=0.05, fratture=2, piatto=0.7, nome="pietre", tinta=None, neve=True):
        V, F, _ = FR.blocco(dim, sudd, seme, spigolo=spigolo, rumore=rumore, fratture=fratture, piatto=piatto)
        V = FR.ruota(V, ang, inclina[0], inclina[1]) + np.asarray(c)[None]
        N = FR.normali_vertici(V, F); U = FR.uv_box(V, N, 0.45)
        rs = np.random.default_rng(abs(int(seme))); t0 = np.asarray(tinta if tinta is not None else [1, 1, 1], float) * rs.uniform(0.82, 1.12)
        C = np.ones((len(V), 3)) * t0[None] * (0.92 + 0.1 * FR.rumore3(V, 9, 3, seme))[:, None]
        zg = zq(V[:, 0], V[:, 1]); terra = smooth(0.015, -0.005, V[:, 2] - zg)      # terra attaccata al piede
        C = C * (1 - 0.5 * terra[:, None]) + lin([0.4, 0.34, 0.26]) * 0.5 * terra[:, None]
        if NEVE and neve: top = smooth(0.3, 0.8, N[:, 2]) * (0.95 if NEVE_H else 0.5); C = C * (1 - top[:, None]) + np.array([1.45, 1.48, 1.52]) * top[:, None]
        if BAGNATO: C = C * 0.85
        G(nome).aggiungi(V, F, C, U)
    GRAD = np.gradient(Z_terra, DI)
    # posa di un sasso nel suolo: la faccia di sopra sporge di «emerge» sulla quota del terreno
    def posa(x, y, dim, seme, ang, emerge, **kw):
        z = float(zq(x, y, Z_terra)); g = GRAD; ix, iy = int((x - GX0) / DI), int((y - GY0) / DI)
        ix, iy = min(max(ix, 0), shi[0] - 1), min(max(iy, 0), shi[1] - 1)
        incl = (math.atan(float(g[1][ix, iy])) + rr.normal(0, 0.03), -math.atan(float(g[0][ix, iy])) + rr.normal(0, 0.03))
        sasso((x, y, z + emerge - dim[2] / 2), dim, seme, ang, incl, **kw)

    # ================================================================ pietre: ciottolato, lastricato, mattoni, aia lastricata
    NSAS = 0
    if PIETRE:
        def zona(x, t):                                                # dentro la superficie da selciare (con le buche tolte)
            if tipo.startswith("aia"):
                d_ = campo(dist, x, t + yc(x)); ok = d_ < -0.02
            else: ok = np.abs(t) < W / 2 - 0.02
            for bx, bt, br in BUCHE: ok = ok & (np.hypot(x - bx, t - bt) > br * rr.uniform(0.6, 0.9))
            return ok
        due = colori_c == "due_colori_a_disegno"
        def scuro_qui(x, t):                                           # disegno a due colori: fasce a rombi o rosette
            if not due: return False
            if disposizione == "a_disegni": return (int(math.floor((x + t) / 0.9)) + int(math.floor((x - t) / 0.9))) % 2 == 0 and abs(((x + t) % 0.9) - 0.45) < 0.32
            return abs(t) < 0.18 or (abs((x % 1.8) - 0.9) < 0.12)
        def affonda(x, t):                                             # lungo i solchi i sassi affondano
            a = 0.0
            for off, car, wd in SOLCHI:
                for s_ in (-1, 1): a = max(a, float(np.exp(-((t - off - s_ * car / 2) / (wd * 0.6)) ** 2)))
            return a
        CI = REG["ciottolo_m"]; LA = REG["lastra_m"]; MA = REG["mattone_m"]
        tondo = materia == "ghiaia_di_fiume"
        pos = []                                                       # (x, t, lungo, largo, alto, ang, nome)
        if tipo == "ciottolato":
            m_ = float(rm.uniform(*CI["lungo"])); fuga = float(rm.uniform(*CI["fuga"]))
            R.registro["misure"]["ciottolo"] = round(m_, 3)
            if disposizione in ("libera", "a_disegni"):
                passo = m_ * 0.78 + fuga
                for x in np.arange(GX0 + 0.05, GX1, passo):
                    for t in np.arange(-W / 2 - 1, W / 2 + 1, passo):
                        xx, tt = x + rr.uniform(-0.22, 0.22) * passo, t + rr.uniform(-0.22, 0.22) * passo
                        l_ = m_ * rr.uniform(0.85, 1.2); pos.append((xx, tt, l_, l_ * rr.uniform(0.75, 0.95), l_ * 0.7, rr.uniform(0, 6.28)))
            elif disposizione == "a_corsi_irregolari":
                x = GX0 + 0.05
                while x < GX1:
                    h_ = m_ * rr.uniform(0.75, 1.0); t = -W / 2 - 0.5; wv = rr.uniform(0, 6)
                    while t < W / 2 + 0.5:
                        l_ = m_ * rr.uniform(0.8, 1.5); pos.append((x + h_ / 2 + 0.04 * math.sin(t * 1.3 + wv), t + l_ / 2, h_, l_, h_ * 0.75, math.pi / 2 + rr.normal(0, 0.1))); t += l_ + fuga
                    x += h_ + fuga
            elif disposizione == "a_ventaglio_o_archi":              # archi (coda di pavone): file curve larghe 1,2-1,6 m
                P_ = float(rm.uniform(1.2, 1.6)); R.registro["misure"]["arco"] = round(P_, 2)
                pa = m_ * 0.72 + fuga
                for x0 in np.arange(GX0 - 0.6, GX1 + 0.6, pa):
                    for c0 in np.arange(-W / 2 - P_, W / 2 + P_, P_):
                        for t in np.arange(c0 - P_ / 2, c0 + P_ / 2, pa):
                            u_ = (t - c0) / (P_ / 2); x_ = x0 + 0.45 * P_ * (1 - u_ * u_)
                            ang_ = math.atan2(1.0, -0.9 * u_) if abs(u_) > 1e-3 else math.pi / 2
                            l_ = m_ * rr.uniform(0.85, 1.1); pos.append((x_, t, l_ * 0.85, l_, l_ * 0.7, ang_ + rr.normal(0, 0.1)))
            elif disposizione == "a_quadri_o_riquadri":              # guide di pietre più grosse ogni 1,5-2,2 m, dentro ciottoli liberi
                P_ = float(rm.uniform(1.5, 2.2)); R.registro["misure"]["riquadro"] = round(P_, 2); passo = m_ * 0.82 + fuga
                for x in np.arange(GX0 + 0.05, GX1, passo):
                    for t in np.arange(-W / 2, W / 2, passo):
                        xx, tt = x + rr.uniform(-0.3, 0.3) * passo, t + rr.uniform(-0.3, 0.3) * passo
                        if min(abs((xx % P_) - P_ / 2), abs(((tt + W / 2) % P_) - P_ / 2)) > P_ / 2 - m_ * 0.9: continue
                        l_ = m_ * rr.uniform(0.7, 1.2); pos.append((xx, tt, l_, l_ * 0.75, l_ * 0.7, rr.uniform(0, 6.28)))
                for x in np.arange(GX0 + P_ / 2 * 0, GX1, P_):
                    for t in np.arange(-W / 2, W / 2, m_ * 1.6):
                        pos.append((x - (x % P_) + P_ / 2 * 0, t + m_ * 0.8, m_ * 1.5, m_ * 1.0, m_ * 0.9, math.pi / 2 + rr.normal(0, 0.06), "pietre2"))
                for t in np.arange(-W / 2 + P_, W / 2, P_):
                    for x in np.arange(GX0, GX1, m_ * 1.6): pos.append((x + m_ * 0.8, t, m_ * 1.5, m_ * 1.0, m_ * 0.9, rr.normal(0, 0.06), "pietre2"))
        elif tipo == "lastricato" or aia_lastricata:
            l0 = float(rm.uniform(*LA["lungo"])); sp = float(rm.uniform(*LA["spessore"])); fuga = float(rm.uniform(*LA["fuga"]))
            R.registro["misure"]["lastra"] = round(l0, 2)
            Wz = W if not tipo.startswith("aia") else 2 * ay_; Lz = LX
            if disposizione in ("a_correre", "sfalsata", "a_corsi_irregolari"):
                x = GX0 + 0.02; r_ = 0
                while x < GX1:
                    h_ = l0 * (rr.uniform(0.55, 0.8) if disposizione != "a_corsi_irregolari" else rr.uniform(0.45, 0.9))
                    t = -Wz / 2 - (l0 / 2 if disposizione == "sfalsata" and r_ % 2 else 0) - rr.uniform(0, 0.3) * (disposizione != "sfalsata")
                    while t < Wz / 2 + 0.3:
                        l_ = l0 * (1.0 if disposizione == "sfalsata" else rr.uniform(0.6, 1.4)); pos.append((x + h_ / 2, t + l_ / 2, h_, l_, sp, math.pi / 2 + rr.normal(0, 0.012))); t += l_ + fuga
                    x += h_ + fuga; r_ += 1
            elif disposizione == "a_quadri_o_riquadri":
                for x in np.arange(GX0, GX1, l0 + fuga):
                    for t in np.arange(-Wz / 2, Wz / 2 + l0, l0 + fuga): pos.append((x + l0 / 2, t, l0, l0, sp, rr.normal(0, 0.012)))
            else:                                                      # opera incerta: lastre irregolari a caso, incastrate
                for x in np.arange(GX0, GX1, l0 * 0.62):
                    for t in np.arange(-Wz / 2 - 0.3, Wz / 2 + 0.3, l0 * 0.6):
                        l_ = l0 * rr.uniform(0.75, 1.1); pos.append((x + rr.uniform(-0.1, 0.1) * l0, t + rr.uniform(-0.1, 0.1) * l0, l_, l_ * rr.uniform(0.75, 1.0), sp, rr.uniform(0, 6.28)))
        elif tipo == "mattoni_a_terra":
            L_, B_, H_, fu = MA["lungo"], MA["largo"], MA["alto"], MA["fuga"]
            if disposizione == "a_spina_di_pesce":                   # spina di pesce a 45°: catene a gradino H/V ripetute ogni (2b, −2b)
                b_ = B_ + fu; c45 = 0.7071
                for c in range(-40, 41):
                    for k in range(-80, 81):
                        u0, v0 = k * b_ + 2 * b_ * c, k * b_ - 2 * b_ * c
                        for (uc, vc, a_) in ((u0 + L_ / 2, v0 + B_ / 2, 0.0), (u0 + B_ / 2, v0 + b_ + L_ / 2, math.pi / 2)):
                            x_, t_ = (uc - vc) * c45, (uc + vc) * c45
                            if GX0 - 0.3 < x_ < GX1 + 0.3 and abs(t_) < W / 2 + 0.3: pos.append((x_, t_, L_, B_, H_, a_ - math.pi / 4, "mattoni"))
            elif disposizione == "a_quadri_o_riquadri":              # a stuoia: coppie che cambiano verso
                for i, x in enumerate(np.arange(GX0, GX1, 2 * B_ + 2 * fu)):
                    for j, t in enumerate(np.arange(-W / 2 - L_, W / 2 + L_, L_ + fu)):
                        if (i + j) % 2: pos += [(x + B_ / 2, t, L_, B_, H_, math.pi / 2, "mattoni"), (x + B_ * 1.5 + fu, t, L_, B_, H_, math.pi / 2, "mattoni")]
                        else: pos += [(x + B_ + fu / 2, t - B_ / 2 - fu / 2 + L_ * 0, L_, B_, H_, 0.0, "mattoni"), (x + B_ + fu / 2, t + B_ / 2 + fu / 2, L_, B_, H_, 0.0, "mattoni")]
            else:                                                      # a correre / sfalsata / a disegni (due colori a fasce)
                for i, x in enumerate(np.arange(GX0, GX1, B_ + fu)):
                    sh_ = (L_ / 2 if (i % 2 and disposizione != "a_correre") else (rr.uniform(0, L_) if disposizione == "a_correre" else 0))
                    for t in np.arange(-W / 2 - L_ - sh_, W / 2 + L_, L_ + fu): pos.append((x + B_ / 2, t + L_ / 2, L_, B_, H_, math.pi / 2, "mattoni"))
        # filtra, poi posa
        for p_ in pos:
            x, t = p_[0], p_[1]
            if not (GX0 + 0.04 < x < GX1 - 0.04) or not zona(np.array(x), np.array(t)): continue
            y = t + float(yc(x)); nome = p_[6] if len(p_) > 6 else ("pietre2" if scuro_qui(x, t) else "pietre")
            if nome == "pietre" and tipo == "mattoni_a_terra": nome = "mattoni"
            if nome == "mattoni" and colori_c == "due_colori_a_disegno" and scuro_qui(x, t): nome = "mattoni_scuri"
            af = affonda(x, t); emerge = float(rr.uniform(*CI["emerge"])) * (1 - 0.4 * af)
            if tipo in ("lastricato", "mattoni_a_terra") or aia_lastricata: emerge = 0.006 + abs(rr.normal(0, 0.003))
            if STATO in ("vecchio", "in_rovina") and rr.random() < 0.015: continue    # sasso saltato qua e là
            seme = SEME * 1000 + NSAS
            if tipo == "ciottolato":
                kw = dict(spigolo=0.8 if tondo else 0.4, rumore=0.06, fratture=0 if tondo else 2, piatto=0.65 if tondo else 0.85, sudd=4)
            elif nome.startswith("mattoni"):
                kw = dict(spigolo=0.12 + 0.2 * (STATO != "nuovo"), rumore=0.015, fratture=0 if STATO == "nuovo" else 1, piatto=1.0, sudd=3)
            else:
                kw = dict(spigolo=0.15, rumore=0.02, fratture=3, piatto=1.0, sudd=4)
            tinta = None
            if nome == "mattoni_scuri": nome = "mattoni"; tinta = [0.62, 0.55, 0.5]
            inc_extra = af * 0.25
            posa(x, y, (p_[2], p_[3], p_[4]), seme, p_[5] + float(rr.normal(0, 0.04)), emerge, nome=nome, tinta=tinta, **kw)
            NSAS += 1
        for bx, bt, br in BUCHE:                                       # sassi del bordo della buca, inclinati verso dentro, e qualcuno rotolato fuori
            for k in range(int(rr.integers(2, 5))):
                a_ = rr.uniform(0, 6.28); x = bx + math.cos(a_) * br * 0.55; t = bt + math.sin(a_) * br * 0.55; l_ = REG["ciottolo_m"]["lungo"][1] * rr.uniform(0.6, 1.0)
                sasso((x, t + float(yc(x)), float(zq(x, t + float(yc(x)))) - 0.01), (l_, l_ * 0.8, l_ * 0.65), SEME * 3000 + k + int(bx * 10), rr.uniform(0, 6.28), (rr.normal(0, 0.5), rr.normal(0, 0.5)), spigolo=0.6, fratture=1, piatto=0.7)
        R.registro["misure"]["pietre"] = NSAS
    if "cordolo_o_bordo" in dettagli and not tipo.startswith("aia") and tipo not in ("prato",):
        for s_ in (-1, 1):                                             # pietre lunghe messe di coltello lungo i bordi
            x = GX0 + 0.05
            while x < GX1 - 0.2:
                l_ = float(rr.uniform(0.35, 0.7)); t = s_ * (W / 2 + 0.06); y = t + float(yc(x + l_ / 2))
                ang_ = math.atan(float(yc(x + l_) - yc(x)) / l_)
                posa(x + l_ / 2, y, (l_, 0.12, 0.26), SEME * 5000 + int(x * 10) + s_, ang_, float(rr.uniform(0.03, 0.07)), nome="cordolo", spigolo=0.2, fratture=2, piatto=1.0)
                x += l_ + 0.015
    if tipo.startswith("aia"):                                         # aia: corona di pietre messe di coltello attorno (canonico)
        per = np.linspace(0, 2 * math.pi, int(2 * (ax_ + ay_) * 1.6 / 0.4))
        for k, a_ in enumerate(per[:-1]):
            if tonda: x, t = math.cos(a_) * (ax_ + 0.08), math.sin(a_) * (ay_ + 0.08); ang_ = a_ + math.pi / 2
            else:
                c_, s__ = math.cos(a_), math.sin(a_); sc_ = 1 / max(abs(c_) / (ax_ + 0.08), abs(s__) / (ay_ + 0.08)); x, t = c_ * sc_, s__ * sc_
                ang_ = 0.0 if abs(s__) / (ay_ + 0.08) > abs(c_) / (ax_ + 0.08) else math.pi / 2
            posa(x, t + float(yc(x)), (0.38, 0.11, 0.24), SEME * 6000 + k, ang_ + rr.normal(0, 0.05), 0.05, nome="cordolo", spigolo=0.25, fratture=2, piatto=1.0)

    # ================================================================ tavolato su fango (Novgorod: mezzi tronchi di traverso su longaroni)
    if tipo == "tavolato_su_fango":
        TV = REG["tavolato"]; dt = float(rm.uniform(*TV["tronco_d_m"])); passo = float(rm.uniform(*TV["passo_m"])); larg_t = W
        for k in range(TV["longaroni"]):                               # longaroni affondati nel fango, si vedono solo sotto i buchi
            t = (k - (TV["longaroni"] - 1) / 2) * larg_t * 0.38
            a = np.array([GX0 - 0.1, float(yc(GX0)) + t, float(zq(GX0, yc(GX0) + t)) - 0.05]); b = np.array([GX1 + 0.1, float(yc(GX1)) + t, float(zq(GX1, yc(GX1) + t)) - 0.05])
            V, F, U, info = FR.palo_tondo(a, b, 0.11, SEME * 70 + k, lati=12, taglio="segato"); G("corteccia").aggiungi(V, F, np.ones((len(V), 3)) * 0.6, U)
        x = GX0 + 0.1; k = 0
        while x < GX1 - 0.1:
            d_ = dt * rr.uniform(0.85, 1.12)
            if STATO in ("vecchio", "in_rovina") and rr.random() < 0.08: x += d_ + rr.uniform(0.02, 0.08); k += 1; continue   # mezzo tronco mancante
            l_ = larg_t * rr.uniform(0.92, 1.08); t0 = rr.normal(0, 0.06); y0 = float(yc(x))
            za = float(zq(x, y0 + t0 - l_ / 2)); zb = float(zq(x, y0 + t0 + l_ / 2)); zc_ = 0.01 + 0.05
            a = np.array([x + rr.normal(0, 0.02), y0 + t0 - l_ / 2, max(za, zb) * 0 + float(zq(x, y0)) + zc_]); b = np.array([x + rr.normal(0, 0.03), y0 + t0 + l_ / 2, float(zq(x, y0)) + zc_ + rr.normal(0, 0.02)])
            V, F, U, info = FR.traversa_spaccata(a, b, d_ / 2, SEME * 71 + k, lati=12, rotazione=-math.pi / 2 + rr.normal(0, 0.08), cedimento=0.006 * (STATO != "nuovo"))
            fd = info["dorso"][F].mean(1) > 0.6; fc = info["cap"][F].mean(1) > 0.5
            C = np.ones((len(V), 3)) * (0.9 + 0.15 * FR.rumore3(V, 2, 3, k))[:, None]
            fang = smooth(0.06, 0.0, V[:, 2] - zq(V[:, 0], V[:, 1])) + 0.4 * smooth(0.3, 0.9, FR.rumore3(V, 3, 3, k + 9)); fang = np.clip(fang, 0, 1)
            C = C * (1 - 0.7 * fang[:, None]) + lin(TI["fango"]) * 0.7 * fang[:, None]
            G("fibra").aggiungi(V, F[~fd & ~fc], C, U); G("corteccia").aggiungi(V, F[fd & ~fc], C, U); G("fibra").aggiungi(V, F[fc], C, U * 2)
            x += d_ + rr.uniform(0.0, 0.025); k += 1
        R.registro["misure"]["tavolato"] = {"mezzi_tronchi": k, "diametro": round(dt, 2)}

    # ================================================================ dettagli di pietra e di legno
    if GRADINI:                                                        # alzate: pali di testa (terra) o pietre lunghe (selciato)
        for k, xg_ in enumerate(GRADINI):
            xa = xg_ + 0.0; yy0 = float(yc(xa))
            if PIETRE or materia == "pietra_locale":
                t = -W / 2
                while t < W / 2:
                    l_ = float(rr.uniform(0.4, 0.8)); posa(xa, yy0 + t + l_ / 2, (0.14, l_, 0.22), SEME * 7000 + k * 20 + int(t * 10), math.pi / 2 * 0 + rr.normal(0, 0.03), 0.06, nome="cordolo", spigolo=0.2, fratture=2, piatto=1.0); t += l_ + 0.02
            else:
                zz = float(zq(xa, yy0)); a = np.array([xa, yy0 - W / 2, zz + 0.02]); b = np.array([xa, yy0 + W / 2, zz + 0.02])
                V, F, U, info = FR.palo_tondo(a, b, 0.07, SEME * 72 + k, lati=10, taglio="segato"); G("corteccia").aggiungi(V, F, np.ones((len(V), 3)) * 0.8, U)
                for s_ in (-1, 1):                                     # paletti che li tengono
                    p = np.array([xa + 0.09, yy0 + s_ * (W / 2 - 0.15), zz - 0.1]); V, F, U, info = FR.palo_tondo(p, p + [0, 0, 0.22], 0.03, SEME * 73 + k + s_, lati=8, taglio="ascia")
                    G("corteccia").aggiungi(V, F, np.ones((len(V), 3)) * 0.8, U)
    if GUADO:                                                          # pietre di guado: grosse e piatte, a passo d'uomo
        xg, lg, ang_g = GUADO; n_ = int(W / 0.55) + 1
        for k in range(n_):
            t = -W / 2 + (k + 0.5) * W / n_; y = t + float(yc(xg)); x = xg + t * math.tan(ang_g) + rr.normal(0, 0.06)
            l_ = float(rr.uniform(0.32, 0.45)); sasso((x, y, float(LIVELLO[int((x - GX0) / DI), int((y - GY0) / DI)]) + 0.05 - 0.08), (l_, l_ * rr.uniform(0.75, 0.95), 0.2), SEME * 7500 + k, rr.uniform(0, 6.28), (rr.normal(0, 0.04), rr.normal(0, 0.04)), spigolo=0.55, fratture=1, piatto=0.9)
    if CANALE:
        if CANALE[0] == "lato":
            x = GX0 + 0.05
            while x < GX1 - 0.1:
                for s_ in (-1, 1):
                    l_ = float(rr.uniform(0.25, 0.45)); t = CANALE[1] + s_ * 0.17; posa(x + l_ / 2, t + float(yc(x + l_ / 2)), (l_, 0.09, 0.2), SEME * 8000 + int(x * 20) + s_, rr.normal(0, 0.04), 0.03, nome="cordolo", spigolo=0.2, fratture=2, piatto=1.0)
                x += float(rr.uniform(0.25, 0.45)) + 0.01
        else:
            xc_, ang_c = CANALE[1], CANALE[2]
            for s_ in (-1, 1):
                t = -W / 2 - 0.3
                while t < W / 2 + 0.3:
                    l_ = float(rr.uniform(0.25, 0.42)); x = xc_ + (t + l_ / 2) * math.tan(ang_c) + s_ * 0.17 / math.cos(ang_c)
                    posa(x, t + l_ / 2 + float(yc(x)), (0.09, l_, 0.2), SEME * 8100 + int(t * 20) + s_, -ang_c, 0.02, nome="cordolo", spigolo=0.2, fratture=2, piatto=1.0); t += l_ + 0.01
        R.registro["misure"]["canaletta"] = CANALE[0]
    if "tombino_o_ponticello" in dettagli:                             # ponticello di lastre (o tavole) sopra il fosso o la cunetta, davanti a un ingresso
        if FOSSI: yf, lf, pf = FOSSI[0]
        else: yf, lf, pf = -(W / 2 + 0.1), 0.5, 0.12
        xt = float(rm.uniform(-LX * 0.25, LX * 0.25)); lung = lf + 0.5
        if R.caso("ponticello").random() < 0.6:
            for k in range(int(rr.integers(2, 4))):
                x = xt + (k - 1) * 0.42; y = float(yc(x)) + yf
                sasso((x, y, float(zq(x, y + lung / 2)) * 0.5 + float(zq(x, y - lung / 2)) * 0.5 + 0.02), (0.4, lung, 0.12), SEME * 8200 + k, math.pi / 2 * 0 + rr.normal(0, 0.03), (0, 0), spigolo=0.15, fratture=2, piatto=1.0, nome="cordolo")
            R.registro["misure"]["ponticello"] = "lastre"
        else:
            for k in range(6):
                x = xt + (k - 2.5) * 0.2; y = float(yc(x)) + yf; z_ = float(zq(x, y + lung / 2)) * 0.5 + float(zq(x, y - lung / 2)) * 0.5 + 0.06
                V, F, U, info = FR.asse_legno(np.array([x, y - lung / 2, z_]), lung, 0.19, 0.045, SEME * 8300 + k, asse=(0, 1, 0), larghezza_dir=(1, 0, 0), passo=0.04, nl=3, ns=2)
                G("tavola").aggiungi(V, F, np.ones((len(V), 3)) * (0.85 + 0.2 * rr.random()), U)
            R.registro["misure"]["ponticello"] = "tavole"
    if "chiusino_del_pozzo_nero" in dettagli:                          # lastra tonda di pietra con l'anello di ferro, al bordo della strada
        x = float(rm.uniform(-LX * 0.3, LX * 0.3)); t = (W / 2 - 0.45) * (1 if rm.random() < 0.5 else -1); y = t + float(yc(x))
        V, F, _ = FR.blocco((0.62, 0.62, 0.1), 6, SEME + 8400, spigolo=0.9, rumore=0.01, fratture=0, piatto=1.0)
        V = V + np.array([x, y, float(zq(x, y)) - 0.04]); N = FR.normali_vertici(V, F); G("cordolo").aggiungi(V, F, np.ones((len(V), 3)) * 0.8, FR.uv_box(V, N, 0.45))
        th = np.linspace(0, 2 * math.pi, 40); P = np.stack([x + 0.08 * np.cos(th), y + 0.08 * np.sin(th), np.full(40, float(zq(x, y)) + 0.015)], -1)
        V, F, U, info = FR.verga(P, 0.009, 0.009, SEME + 8401, lati=6); G("ferro").aggiungi(V, F, lin([0.18, 0.12, 0.08]) * np.ones((len(V), 3)))

    CIPPI = []
    # ================================================================ bordi: muretto a secco, siepe, paracarri, pietra miliare o croce, case
    def muretto(t_lin, alto, seme0, sostegno=False):
        """Muretto a secco lungo la strada (t = traverso): filari di pietre irregolari, testa di pietre di coltello."""
        x = GX0 + 0.02; k = 0
        for fil, z0 in enumerate(np.arange(0, alto, 0.16)):
            x = GX0 + rr.uniform(-0.1, 0.1)
            while x < GX1:
                l_ = float(rr.uniform(0.22, 0.48)); h_ = float(rr.uniform(0.12, 0.2)); p_ = float(rr.uniform(0.25, 0.4)) if not sostegno else 0.35
                t = t_lin + (np.sign(t_lin) * REG["terrazzo"]["scarpa"] * z0 if sostegno else 0); y = t + float(yc(x + l_ / 2))
                base_z = float(zq(x + l_ / 2, t_lin - np.sign(t_lin) * 0.3 + float(yc(x + l_ / 2)))) if sostegno else float(zq(x + l_ / 2, y))
                sasso((x + l_ / 2, y, base_z + z0 + h_ / 2 - 0.05), (l_, p_, h_), seme0 + k, rr.normal(0, 0.05), (rr.normal(0, 0.04), rr.normal(0, 0.04)), spigolo=0.35, fratture=3, piatto=0.8)
                x += l_ + float(rr.uniform(0.005, 0.03)); k += 1
        if not sostegno:
            x = GX0
            while x < GX1:
                l_ = 0.09; t = t_lin; y = t + float(yc(x))
                sasso((x, y, float(zq(x, y)) + alto + 0.06), (0.08, 0.34, 0.2), seme0 + 900 + k, rr.normal(0, 0.12), (rr.normal(0, 0.12), 0), spigolo=0.4, fratture=2, piatto=0.8)
                x += float(rr.uniform(0.08, 0.13)); k += 1
    CARTE_SIEPE = []
    def siepe(t_lin, seme0):
        SI = REG["siepe"]; Hs = float(rr.uniform(*SI["alta_m"])); Ws = float(rr.uniform(*SI["larga_m"]))
        xs_ = np.arange(GX0 + 0.1, GX1 - 0.1, 0.08); P = np.array([[x, t_lin + float(yc(x)), float(zq(x, t_lin + float(yc(x)))) + Hs * 0.5] for x in xs_])
        nP = len(P); cap_ = np.minimum(1, np.minimum(np.arange(nP), nP - 1 - np.arange(nP)) / 3.0) ** 0.5
        def sez(i, th): return (0.5 * Ws * 0.6 * (0.15 + 0.85 * cap_[i]) * (1 + 0.12 * math.sin(i * 0.7 + seme0))) * (1 + 0.25 * np.sin(th) ** 2 * (Hs / Ws - 1))
        Vn, Fn, inf = FR.tubo(P, 0.4, 14, sezione=sez); Vn = Vn + (FR.rumore3(Vn, 2.5, 3, seme0) * 0.07)[:, None] * np.array([1, 1, 0.7])[None]
        Vn[:, 2] = np.maximum(Vn[:, 2], zq(Vn[:, 0], Vn[:, 1]) - 0.05)
        ci_ = len(Vn); Vn = np.vstack([Vn, P[0], P[-1]]); Fn = np.vstack([Fn, FR.tappo(ci_, np.arange(14)[::-1]), FR.tappo(ci_ + 1, np.arange((nP - 1) * 14, nP * 14))])
        G("nucleo").aggiungi(Vn, Fn, lin([0.07, 0.09, 0.04]) * np.ones((len(Vn), 3)))
        area = LX * (Hs * 2 + Ws) * 1.1; nc = int(area * SI["carte_m2"])
        xc_ = rr.uniform(GX0 + 0.1, GX1 - 0.1, nc); thc = rr.uniform(-0.45, math.pi + 0.45, nc)
        hx = Hs * (1 + 0.1 * np.sin(xc_ * 2.3 + seme0) + 0.06 * np.sin(xc_ * 7.1)); ex = Ws * 0.5 * (1 + 0.15 * np.sin(xc_ * 3.1 + 1 + seme0))
        ox = np.stack([np.cos(thc) * ex, np.sin(thc) * hx * 0.55], -1) * rr.uniform(0.82, 1.0, (nc, 1))
        yl = t_lin + yc(xc_); pc = np.stack([xc_, yl + ox[:, 0], zq(xc_, yl) + hx * 0.45 + ox[:, 1]], -1)
        nc_ = np.c_[np.zeros(nc), np.cos(thc), np.sin(thc)]
        CARTE_SIEPE.extend(FR.carte_su_superficie(pc, nc_, rr.uniform(*SI["carta_m"], nc), seme0 + 500))
        nf = int(area * 230); x = rr.uniform(GX0 + 0.05, GX1 - 0.05, nf); th = rr.uniform(-0.15, math.pi + 0.15, nf)
        hxf = Hs * (1 + 0.1 * np.sin(x * 2.3 + seme0)); exf = Ws * 0.5 * (1 + 0.15 * np.sin(x * 3.1 + 1 + seme0))
        yl = t_lin + yc(x); pts = np.stack([x, yl + np.cos(th) * exf, zq(x, yl) + hxf * 0.45 + np.sin(th) * hxf * 0.55], -1)
        V, F, C = FR.foglie(pts, np.c_[np.zeros(nf), np.cos(th), np.sin(th)], 0.035 * rr.uniform(0.75, 1.25, nf), seme0 + 7, tipo="biancospino",
                            colori=[[0.22, 0.34, 0.13], [0.28, 0.4, 0.15], [0.18, 0.29, 0.1]] if not NEVE else [[0.82, 0.84, 0.86], [0.88, 0.9, 0.92], [0.3, 0.34, 0.24]])
        G("foglie").aggiungi(V, F, C)
        R.registro["misure"]["siepe"] = {"alta": round(Hs, 2), "larga": round(Ws, 2)}
    for k_, b_ in enumerate(bordi):
        sgn = -1 if k_ == 0 else 1
        if YS is not None and sgn > 0: continue                        # sul lato alto c'è il terrazzo
        tb_ = sgn * ((W / 2 if not tipo.startswith("aia") else ay_) + float(rm.uniform(0.6, 1.0)))
        if any(abs(tb_ - yf) < lf for yf, lf, pf in FOSSI): tb_ += sgn * 1.0
        tb_ = float(np.clip(tb_, GY0 + 0.6, GY1 - 0.6))
        if b_ == "muretto_o_siepe":
            if R.caso("muretto_siepe" + str(k_)).random() < 0.5: muretto(tb_, float(rr.uniform(0.6, 1.0)), SEME * 9000 + k_ * 500); R.registro["misure"]["bordo_" + str(k_)] = "muretto a secco"
            else: siepe(tb_, SEME * 9100 + k_); R.registro["misure"]["bordo_" + str(k_)] = "siepe di biancospino"
        elif b_ == "paracarri":
            for k, x in enumerate(np.arange(GX0 + 1.0, GX1 - 0.5, float(rm.uniform(1.8, 2.8)))):
                t = sgn * (W / 2 + 0.25); y = t + float(yc(x)); h_ = float(rr.uniform(0.5, 0.75))
                V, F, _ = FR.blocco((0.24, 0.24, h_ + 0.2), 5, SEME * 9200 + k, spigolo=0.7, rumore=0.025, fratture=1, piatto=0.6)
                V[:, :2] *= (1 - 0.25 * smooth(-0.1, 0.5, V[:, 2] / (h_ + 0.2)))[:, None]; V = V + np.array([x, y, float(zq(x, y)) + h_ / 2 - 0.08])
                N = FR.normali_vertici(V, F); C = np.ones((len(V), 3)) * (0.95 - 0.35 * smooth(0.1, -0.05, V[:, 2] - zq(V[:, 0], V[:, 1])))[:, None]
                G("cordolo").aggiungi(V, F, C, FR.uv_box(V, N, 0.45))
        elif b_ == "pietra_miliare_o_croce":
            x = float(rm.uniform(-LX * 0.3, LX * 0.3)); t = sgn * (W / 2 + 0.6); y = t + float(yc(x)); z0 = float(zq(x, y))
            if R.caso("croce").random() < 0.5:                         # croce di pietra su un fusto e un gradino
                sasso((x, y, z0 + 0.08), (0.7, 0.7, 0.22), SEME + 9300, 0.0, (0, 0), spigolo=0.2, fratture=2, piatto=1.0, nome="cordolo")
                sasso((x, y, z0 + 0.8), (0.22, 0.2, 1.3), SEME + 9301, 0.0, (0, 0), spigolo=0.25, fratture=1, piatto=1.0, nome="cordolo")
                sasso((x, y, z0 + 1.55), (0.5, 0.16, 0.14), SEME + 9302, 0.0, (0, 0), spigolo=0.3, fratture=1, piatto=1.0, nome="cordolo")
                sasso((x, y, z0 + 1.62), (0.16, 0.15, 0.4), SEME + 9303, 0.0, (0, 0), spigolo=0.3, fratture=1, piatto=1.0, nome="cordolo")
                R.registro["misure"]["bordo_" + str(k_)] = "croce di pietra"
            elif REG["cippo"]["dal_generatore"]:                       # cippo vero dal suo generatore (catena, cippo_confine): faccia del segno verso la strada
                CIPPI.append((x, y, z0, 0.0 if sgn > 0 else math.pi, k_))
            else:                                                      # cippo semplice: pietra fitta tonda in cima
                V, F, _ = FR.blocco((0.32, 0.22, 0.95), 6, SEME + 9310, spigolo=0.55, rumore=0.03, fratture=1, piatto=0.7)
                V[:, 2] += 0.47; V = V + np.array([x, y, z0 - 0.15]); N = FR.normali_vertici(V, F)
                G("cordolo").aggiungi(V, F, np.ones((len(V), 3)) * 0.9, FR.uv_box(V, N, 0.45)); R.registro["misure"]["bordo_" + str(k_)] = "cippo"
        elif b_ == "case":                                             # davanti alla casa: soglia di pietra e lastra davanti alla porta
            x = float(rm.uniform(-LX * 0.25, LX * 0.25)); t = sgn * (W / 2 + 0.9); y = t + float(yc(x))
            sasso((x, y, float(zq(x, y)) + 0.04), (1.1, 0.45, 0.14), SEME + 9400, 0.0, (0, 0), spigolo=0.25, fratture=2, piatto=1.0, nome="cordolo")
            R.registro["misure"]["bordo_" + str(k_)] = "soglia davanti a una casa (la casa è un pezzo a sé)"
    if dislivello == "terrazzo_con_muretto_a_secco" and YS is not None:
        muretto(YS + 0.02, SALTO + 0.1, SEME * 9500, sostegno=True)

    # ================================================================ acqua (maglia piatta per ogni cella bagnata)
    if ACQUA.any():                                                    # lamina d'acqua continua: piana dove è bagnato, prolungata sotto le sponde
        Lx = np.where(ACQUA, LIVELLO, -9.0)
        for _ in range(4): Lx = np.where(Lx < -5, grey_dilation(Lx, size=3), Lx)
        Wz = np.where(Lx > -5, Lx, Z - 0.03)
        Wm = Wz[::SUB, ::SUB]; vic = binary_dilation(ACQUA, iterations=SUB * 3)[::SUB, ::SUB]
        quad = vic[:-1, :-1] & vic[1:, :-1] & vic[1:, 1:] & vic[:-1, 1:]
        Fw = Fq[quad.ravel()]
        if len(Fw):
            Vw = np.stack([Xm, Ym, Wm], -1).reshape(-1, 3); used = np.unique(Fw); rem = -np.ones(len(Vw), int); rem[used] = np.arange(len(used))
            G("acqua").aggiungi(Vw[used], rem[Fw], np.ones((len(used), 3)))

    # ================================================================ sopra: paglia, letame, foglie; erba a carte
    if "letame_e_paglia" in sopra:
        npg = int(LX * W * 14); gx = rr.uniform(GX0 + 0.1, GX1 - 0.1, npg); gt = rr.normal(0, W * 0.3, npg); gy = gt + yc(gx); gz = zq(gx, gy) + 0.004
        quads = []
        for k in range(npg):                                           # fili di paglia: carte stese quasi piatte
            a_ = rr.uniform(0, 6.28); l_ = rr.uniform(0.12, 0.25); w_ = 0.04; d_ = np.array([math.cos(a_), math.sin(a_), 0]) * l_ / 2; s_ = np.array([-math.sin(a_), math.cos(a_), 0]) * w_ / 2
            c = np.array([gx[k], gy[k], gz[k]]); quads.append((c - d_ - s_, c + d_ - s_, c + d_ + s_ + [0, 0, 0.01], c - d_ + s_ + [0, 0, 0.01], int(rr.integers(4))))
        tela_p = FR.tela_erba(SEME + 80, TI["paglia"], [0.62, 0.52, 0.3], quota_secco=1.0); FR.carte_da_tela("paglia", tela_p, quads)
        for k in range(int(rr.integers(3, 8))):                         # mucchietti di letame
            x = float(rr.uniform(GX0 + 0.5, GX1 - 0.5)); t = float(rr.normal(0, W * 0.25)); y = t + float(yc(x))
            g_ = float(rr.uniform(0.18, 0.4)); V, F, _ = FR.blocco((g_, g_ * 0.8, g_ * 0.3), 5, SEME + 8500 + k, spigolo=0.95, rumore=0.18, fratture=0, piatto=0.4); V = V + np.array([x, y, float(zq(x, y)) + g_ * 0.06])
            G("letame").aggiungi(V, F, lin(TI["letame"]) * (0.85 + 0.3 * FR.rumore3(V, 20, 3, k))[:, None] * np.ones((len(V), 3)))
    if "foglie" in sopra:
        nf = int(LX * LY * 30); x = rr.uniform(GX0 + 0.05, GX1 - 0.05, nf); y = rr.uniform(GY0 + 0.05, GY1 - 0.05, nf)
        acc = smooth(0.5, -0.5, rum2(0.5, SEME + 14)[np.clip(((x - GX0) / DI).astype(int), 0, shi[0] - 1), np.clip(((y - GY0) / DI).astype(int), 0, shi[1] - 1)])
        keep = rr.random(nf) < 0.35 + 0.65 * acc; x, y = x[keep], y[keep]
        if not ACQUA.any() or True: keep = ~campo(ACQUA, x, y) | (rr.random(len(x)) < 0.3); x, y = x[keep], y[keep]
        pts = np.stack([x, y, zq(x, y) + 0.004], -1); nr = np.tile([0, 0, 1.0], (len(x), 1))
        V, F, C = FR.foglie(pts, nr, rr.uniform(0.04, 0.07, len(x)), SEME + 90, tipo="nocciolo", colori=TI["foglie"], piega=0.2)
        V[:, 2] = np.maximum(V[:, 2], zq(V[:, 0], V[:, 1]) + 0.002); G("foglie").aggiungi(V, F, C)
        R.registro["misure"]["foglie"] = int(len(x))
    ER = REG["erba"]; gx_, gy_ = np.meshgrid(np.arange(GX0 + 0.05, GX1 - 0.05, ER["passo_m"]), np.arange(GY0 + 0.05, GY1 - 0.05, ER["passo_m"]), indexing="ij")
    gx = (gx_ + rr.uniform(-0.45, 0.45, gx_.shape) * ER["passo_m"]).ravel(); gy = (gy_ + rr.uniform(-0.45, 0.45, gy_.shape) * ER["passo_m"]).ravel()
    erba_qui = (1 - campo(nudo, gx, gy)) * (1 - campo(ripido, gx, gy) * 0.8) * (~campo(ACQUA, gx, gy)) * (1 - 0.8 * campo(BAGN, gx, gy))
    if NEVE_H: erba_qui = erba_qui * 0.25
    ok = rr.random(len(gx)) < erba_qui * 1.1
    gx, gy = gx[ok], gy[ok]
    alto = rr.uniform(*ER["alta_m"], len(gx)) * (0.6 + 0.6 * smooth(-1, 1, campo(n_big, gx, gy)))
    quads = FR.quad_incrociati(gx, gy, zq(gx, gy), alto, ER["largo_m"], SEME + 62)
    if "erba_fra_le_pietre" in sopra or (PIETRE and STATO in ("vecchio", "in_rovina")):   # ciuffetti nelle fughe, dove non passano le ruote
        nfp = int(LX * W * 25); fx = rr.uniform(GX0, GX1, nfp); ft = rr.uniform(-W / 2, W / 2, nfp) if not tipo.startswith("aia") else rr.uniform(-ay_, ay_, nfp)
        lontano = np.ones(nfp)
        for off, car, wd in SOLCHI or [(0.0, 1.25, 0.3)]:
            for s_ in (-1, 1): lontano = lontano * smooth(0.1, 0.45, np.abs(ft - off - s_ * car / 2))
        lontano = lontano * (0.35 + 0.65 * smooth(W * 0.2, W * 0.48, np.abs(ft)))
        k_ = rr.random(nfp) < lontano; fx, ft = fx[k_], ft[k_]; fy = ft + yc(fx)
        quads += FR.quad_incrociati(fx, fy, zq(fx, fy) + 0.012, rr.uniform(*ER["fra_pietre_m"], len(fx)), 0.09, SEME + 63)
        R.registro["misure"]["ciuffi_fra_le_pietre"] = int(len(fx))
    verde = TI["erba_ciuffo"] if not NEVE else [0.62, 0.66, 0.58]
    stg = contesto.get("V-STG") or "estate"
    if "foglie" in sopra or stg == "autunno": verde = [0.5, 0.5, 0.26]
    FR.carte_da_tela("prato", FR.tela_erba(SEME + 61, verde, [0.66, 0.6, 0.4] if not NEVE else [0.85, 0.87, 0.9], quota_secco=0.25 if not NEVE else 0.6, fiori=0.03 if not NEVE else 0.0), quads)
    R.registro["misure"]["carte_prato"] = len(quads)
    if CARTE_SIEPE:
        tela_s = FR.tela_fogliame(SEME + 71, [np.array(c) for c in ([[0.22, 0.34, 0.13], [0.28, 0.4, 0.15], [0.18, 0.29, 0.1]] if not NEVE else [[0.8, 0.82, 0.84], [0.86, 0.88, 0.9], [0.3, 0.34, 0.24]])], "biancospino")
        FR.carte_da_tela("siepe", tela_s, CARTE_SIEPE)

    # ================================================================ scrittura
    msu.scrivi(mat_suolo())
    for nome, m in MG.items(): m.scrivi(M(nome if nome != "nucleo" else "nucleo"))
    ntri = sum(m.ntri for m in MG.values()) + msu.ntri
    for x_c, y_c, z_c, a_c, k_c in CIPPI:                              # cippo dal suo generatore, importato al bordo della strada
        tmp = os.path.join(OUT, f"_cippo{k_c}"); os.makedirs(tmp, exist_ok=True)
        sc_c = {"luogo": "bordo_strada", "stato": "inclinato" if STATO in ("vecchio", "in_rovina") and R.caso("cippo_st").random() < 0.5 else "dritto"}
        try:
            subprocess.run([sys.executable, os.path.join(QUI, "cippo_confine.py"), str(SEME + 31 + k_c), tmp], env={**os.environ, "SCHEDE": json.dumps(sc_c)}, check=True, timeout=900, capture_output=True)
            from mathutils import Matrix
            bl = [f for f in os.listdir(tmp) if f.endswith(".blend")][0]
            with bpy.data.libraries.load(os.path.join(tmp, bl)) as (src, dst):
                dst.objects = [n for n in src.objects if not any(n.startswith(t) for t in REG["cippo"]["togli"])]
            Mc = Matrix.Translation((x_c, y_c, z_c + REG["cippo"]["quota_m"])) @ Matrix.Rotation(a_c, 4, "Z")
            for o in dst.objects:
                if o is None: continue
                bpy.context.scene.collection.objects.link(o); o.matrix_world = Mc @ o.matrix_basis; o.name = "cippo_" + o.name.replace(" ", "_")
                if o.type == "MESH": ntri += len(o.data.polygons)
            R.registro["misure"]["bordo_" + str(k_c)] = "cippo (dal generatore cippo_confine)"
        except Exception as e:
            R.registro["misure"]["bordo_" + str(k_c)] = f"cippo non costruito ({type(e).__name__})"; R.avvisi.append("cippo non costruito: " + type(e).__name__)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "suolo.blend"))
    G_ = REG["variabili"]["gruppi"]
    def voce(nome, valore, stato="costruito", nota=None):
        d_ = {"variabile": G_.get(nome, nome), "valore": valore, "stato": stato if valore not in (None, []) else "non si applica", "valori_non_costruibili": []}
        if nota: d_["nota"] = nota
        return d_
    R.registro["variabili"] = {"tipo": voce("tipo", tipo), "disposizione": voce("disposizione", disposizione), "sezione": voce("sezione", sezione),
                               "dettagli": voce("dettagli", dettagli), "dislivello": voce("dislivello", dislivello), "sopra": voce("sopra", sopra),
                               "ai_bordi": voce("ai_bordi", bordi), "materia": voce("materia", materia),
                               "colore_dei_ciottoli": voce("colore_dei_ciottoli", colori_c)}
    t_ = lambda s: (s or "").replace("_", " ")
    righe = [f"{t_(tipo)}{' lastricata' if aia_lastricata else ''} · {t_(disposizione)} · {STATO}", f"larga {W:.1f} m · {t_(sezione)} · {t_(dislivello)} · {t_(materia)}",
             ", ".join(t_(x) for x in dettagli + [s for s in sopra if s != "niente"] + bordi)]
    json.dump({"seme": SEME, "tipo": tipo, "regole": R.registro, "avvisi": list(R.avvisi), "righe_pezzo": righe, "quad": int(ntri),
               "ingombro_m": [LX, LY, max(0.3, SALTO + 0.3, 1.9 if "pietra_miliare_o_croce" in bordi else 0, 1.8 if "muretto_o_siepe" in bordi else 0)]},
              open(os.path.join(OUT, "suolo.json"), "w"), indent=1, ensure_ascii=False, default=float)
    print("SUOLO OK", tipo, disposizione, sezione, dislivello, dettagli, sopra, bordi, materia, STATO, "pietre", NSAS, "quad", ntri)
