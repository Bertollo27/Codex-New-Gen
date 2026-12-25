# Tetto sopra un corpo di casa semplice (pezzo del guscio della casa, villaggio medievale, 24/12).
# Uso a sé:  python3 tetto.py SEME CARTELLA      (SCHEDE='{"forma":"padiglione","copertura":"coppi","lusso":0.4}')
#   -> CARTELLA/tetto.blend + tetto.json (registro: scelte, misure, variabili con stato, righe dell'etichetta)
# Struttura minima nel codice: falde, linea di colmo, linea di gronda (scheda dei pezzi schede-villaggio/regole/tetto.json),
# più colmo, bordo del timpano, ciò che sta sul tetto, ciò che sta addosso e attorno. Frequenze, «sposta» e coerenze dalla
# scheda ricerca-reale/schede-variabili/tetto.json; pendenza (con il minimo del manto come vincolo duro), spessore del manto e
# sporto di gronda dalle schede delle coperture. Il colmo corre lungo x, la facciata di gronda guarda verso y<0, suolo a z=0.
#
# Ogni falda è una superficie a griglia stesa fra la linea di gronda e il colmo (o la linea del displuvio): la larghezza può
# cambiare salendo (padiglione, mezzo padiglione, piramide), il manto si calcola in metri veri così tegole e lastre non si
# stringono. Il rilievo grande (spessore, orli tondi della paglia, coppi, avvallamento) sposta la maglia; quello fine va
# nella mappa delle normali.
import math, os, sys, json, glob
import numpy as np
from scipy.ndimage import gaussian_filter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from muro import lin, smooth, vrum, faccia
import muro_facce as MF
from porta import legno, immagine, _variabile
import tetto_elementi as TE
TE.LEGGERO = bool(os.environ.get("TRIANGOLI") or os.environ.get("LEGGERO"))     # nel set da 10 (set10 passa TRIANGOLI): pezzi più leggeri


def _tessere(U, S, righe, seme, larghe, sfasa=0.5, irr=0.25):
    """Corsi di elementi (tegole, scandole, lastre): per ogni pixel indice del corso, indice dell'elemento, posizione nel corso
    (0 al bordo in basso, 1 in alto) e distanza dal bordo laterale dell'elemento. righe = quote dei bordi bassi dei corsi."""
    k = np.clip(np.searchsorted(righe, S, side="right") - 1, 0, len(righe) - 2)
    r = (S - righe[k]) / (righe[k + 1] - righe[k])
    idx = np.zeros(S.shape, int); lat = np.zeros(S.shape)
    u0 = U.min() - 1.0; u1 = U.max() + 1.0
    for kk in np.unique(k):
        m = k == kk; rg = np.random.default_rng(seme * 1000 + kk)
        w = np.clip(rg.normal(larghe[0], larghe[1], 400), larghe[0] * 0.45, larghe[0] * 2.2)
        b = u0 - (sfasa if kk % 2 else 0) * larghe[0] - rg.uniform(0, irr) * larghe[0] + np.concatenate([[0], np.cumsum(w)])
        b = b[b < u1 + larghe[0] * 3]
        j = np.clip(np.searchsorted(b, U[m], side="right") - 1, 0, len(b) - 2)
        idx[m] = kk * 1000 + j; lat[m] = np.minimum(U[m] - b[j], b[j + 1] - U[m])
    return k, r, idx, lat


if __name__ == "__main__":
    import bpy
    from mathutils import Vector
    from schede import RegoleSchede, fattore_sposta
    from regole import RICERCA, CARTELLA_REGOLE
    SEME, OUT = int(sys.argv[-2]), sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)              # niente cubo di partenza
    _sc = json.loads(os.environ.get("SCHEDE", "{}") or "{}")
    R = RegoleSchede("tetto", SEME, lusso=_sc.get("lusso"))
    SC = R._scelte; REG = json.load(open(os.path.join(CARTELLA_REGOLE, "tetto.json"), encoding="utf-8"))
    sv = json.load(open(os.path.join(RICERCA, "schede-variabili", "tetto.json"), encoding="utf-8"))
    CM = sv.get("caso_medio", "")
    MESTIERE = SC.get("mestiere", "casa")
    contesto = {"V-LUS": R.scale.get("V-LUS"), "V-REG": SC.get("regione", "centro_europea"), "V-EPO": "basso_medioevo", "V-MES": MESTIERE,
                "V-STG": SC.get("stagione", "estate"), "V-CLI": SC.get("clima"), "V-INS": "villaggio", "V-STA": None, "V-ETA": None, "V-RIP": None}
    USURA, ETA = R.cursori.get("usura", 1.0), R.cursori.get("eta", 1.0)
    mat_ = lambda n: json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", n + ".json"), encoding="utf-8"))
    mat_studio = lambda n: json.load(open(os.path.join(RICERCA, REG["cartella_materiali_studio"], n + ".json"), encoding="utf-8"))
    LUS = R.scale.get("V-LUS") if isinstance(R.scale.get("V-LUS"), (int, float)) else _sc.get("lusso")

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
    def estrai_molti(nome, sez, vid, ammessi=None, escludi=("niente", "pulito")):
        """Variabili con «più valori insieme»: uno estratto col suo peso, poi gli altri ognuno con metà della sua frequenza."""
        if nome in SC: return SC[nome] if isinstance(SC[nome], list) else [SC[nome]]
        primo = estrai(nome, sez, vid, ammessi); out = [primo]
        fq = freq(sez, vid); rc = R.caso(nome + "_altri")
        for k, f in fq.items():
            if k != primo and k not in escludi and (ammessi is None or k in ammessi) and primo not in escludi and rc.random() < f * 0.5: out.append(k)
        return out

    # ---- coperture: scheda dello studio (pendenza, spessore, sporto, minimo, lusso) o voce di regole/tetto.json
    def scheda_cop(c):
        if c in REG["copertura_scheda"]:
            d = json.load(open(os.path.join(RICERCA, REG["cartella_coperture"], REG["copertura_scheda"][c] + ".json"), encoding="utf-8"))
            return {"lusso": d.get("lusso", 0.3), "campi": d["campi"], "pendenza_minima": d.get("vincoli", {}).get("pendenza_minima", 15), "fonte": d.get("fonte", "")}
        return REG["coperture_senza_scheda"][c]

    # ---- scelte con le coerenze della scheda (dove_puo_stare, profilo_e_manto, manto_e_finiture, peso_e_struttura)
    forma = estrai("forma", "forma_base", "forma")
    TONDO = ("cono", "semicono"); PIR = ("conico_o_piramidale", "piramide_alta"); TORRE = TONDO + PIR      # cono e semicono su pianta tonda (25/12)
    SOLO = bool(_sc.get("solo_tetto"))                                     # solo il tetto: niente muri del corpo, porta, finestrella, suolo
    cop_ok = [c for c in freq("forma_base", "copertura")]
    if MESTIERE not in ("chiesa", "castello", "torre"): cop_ok.remove("piombo_o_rame")
    pesi_lus = {c: math.exp(-((LUS - scheda_cop(c)["lusso"]) / 0.3) ** 2) for c in cop_ok} if LUS is not None else None
    copertura = estrai("copertura", "forma_base", "copertura", ammessi=cop_ok, pesi=pesi_lus)
    PAGLIA = copertura in ("paglia", "canna")
    ELEM = copertura in ("lastre_di_pietra", "ardesia", "tegole_piane", "scandole", "corteccia", "coppi")   # manto a pezzi veri (tetto_elementi.py)
    prof_ok = ["dritta", "avvallata"] + (["tonda_morbida"] if PAGLIA else []) + (["a_campana_svasata_in_basso"] if copertura in ("coppi", "tegole_piane", "scandole") else [])
    profilo = estrai("profilo", "forma_base", "profilo_della_falda", ammessi=prof_ok)
    colmo_ok = {"paglia": ["avvolto_di_paglia", "cresta_decorata"], "canna": ["avvolto_di_paglia", "cresta_decorata"], "coppi": ["coppi_di_colmo", "cresta_decorata"],
                "tegole_piane": ["coppi_di_colmo", "cresta_decorata"], "ardesia": ["coppi_di_colmo", "zolle_o_lastre"], "scandole": ["tavole", "cresta_decorata"],
                "lastre_di_pietra": ["zolle_o_lastre"], "zolle_erbose": ["zolle_o_lastre"], "corteccia": ["tavole", "zolle_o_lastre"], "piombo_o_rame": ["zolle_o_lastre", "cresta_decorata"]}[copertura]
    colmo = estrai("colmo", "struttura", "colmo", ammessi=colmo_ok)
    bordo_ok = ["niente", "tavola_di_bordo", "tavola_intagliata", "teste_di_cavallo_o_corna_incrociate", "muro_del_timpano_sopra_il_tetto"]
    if forma in ("padiglione",) + TORRE: bordo_ok = ["niente"]                  # niente timpani
    if PAGLIA: bordo_ok = [b for b in bordo_ok if b != "tavola_intagliata"]
    bordo = estrai("bordo", "struttura", "bordo_del_timpano", ammessi=bordo_ok)
    sul_ok = ["niente", "comignolo", "abbaino", "foro_o_lanterna_del_fumo"] + (["pietre_di_zavorra"] if copertura in ("scandole", "lastre_di_pietra", "corteccia") else []) + (["pertiche_per_la_paglia"] if PAGLIA else [])
    if forma in TORRE: sul_ok = ["niente", "foro_o_lanterna_del_fumo"]
    sul = estrai_molti("sul_tetto", "struttura", "sul_tetto", ammessi=sul_ok)
    sup = estrai_molti("superficie", "sopra_addosso", "superficie")
    att_ok = ["niente", "alberi_che_lo_sovrastano", "tetto_vicino_che_si_tocca", "scala_appoggiata"]
    if forma in TORRE: att_ok.remove("tetto_vicino_che_si_tocca")
    attorno = estrai("attorno", "attorno", "vicino", ammessi=att_ok)
    tinta = estrai("tinta", "materiali_finitura_decoro", "tinta")
    if "neve" in sup: contesto["V-STG"] = "inverno"
    cand = sorted(glob.glob(os.path.join(CARTELLA_REGOLE, "materiali", "pietra-*.json"))); PI = json.load(open(cand[int(R.caso("pietra").integers(len(cand)))], encoding="utf-8"))
    LG = mat_(["legno-quercia", "legno-abete", "legno-castagno"][int(R.caso("legno").integers(3))]); TB = mat_("terra-battuta-bruna")
    muro_ok = ["pietra_locale"] if copertura in ("lastre_di_pietra",) or forma in TORRE else ["pietra_locale", "intonaco", "mattoni"]
    if PAGLIA or copertura in ("zolle_erbose", "corteccia"): muro_ok = [m for m in muro_ok if m != "mattoni"]
    muro_tipo = SC.get("muro") or muro_ok[int(R.caso("muro").integers(len(muro_ok)))]

    # ---- misure: corpo dalla forma, pendenza dalla scheda della copertura col minimo come vincolo duro
    rm = R.caso("misure_tetto"); CP = REG["corpo_per_forma"][forma]; SCH = scheda_cop(copertura)
    LX, LY, HW = (float(rm.uniform(*CP[k])) for k in ("L", "P", "H"))
    if "raggio" in _sc: LX = LY = 2 * float(_sc["raggio"])                    # misure date da fuori (edificio.py, torre, chiesa)
    if "lungo" in _sc: LX = float(_sc["lungo"])
    if "profondo" in _sc: LY = float(_sc["profondo"])
    if "muri_alti" in _sc: HW = float(_sc["muri_alti"])
    if forma == "semicono" and "raggio" in _sc: LX = float(_sc["raggio"]); LY = 2 * float(_sc["raggio"])
    def campo(c):
        a, b = SCH["campi"][c]["campo"]; m = SCH["campi"][c].get("moda", (a + b) / 2); return float(rm.triangular(a, min(max(m, a), b), b))
    PMIN = SCH["pendenza_minima"]
    PEND = max(campo("pendenza"), PMIN, 22.0); PEND = min(PEND, 55.0)
    if forma == "capanna_bassa_fino_a_terra": PEND = max(PEND, 48.0)
    if forma == "una_falda": PEND = max(PMIN, min(PEND, 32.0))
    if forma in ("conico_o_piramidale", "cono", "semicono"): PEND = max(PEND, 50.0)
    if forma == "piramide_alta": PEND = float(rm.uniform(58, 68)) if PEND < 58 else min(PEND, 70.0)   # guglia dei campanili (canonico: 55-70°)
    if "pendenza" in _sc: PEND = max(float(_sc["pendenza"]), PMIN)
    A = math.radians(PEND); TA = math.tan(A)
    SPESS = campo("spessore_manto"); SPG = campo("sporto_gronda"); SPT = float(rm.uniform(*_variabile(sv, "misure", "sporto_timpano")["campo"])) if not PAGLIA else float(rm.uniform(0.2, 0.4))
    if forma == "capanna_bassa_fino_a_terra": SPG = 0.2
    if "sporto_gronda" in _sc: SPG = float(_sc["sporto_gronda"])
    R.registro["scelte"].update({"forma": forma, "copertura": copertura, "profilo": profilo, "colmo": colmo, "bordo": bordo, "sul_tetto": sul,
                                 "superficie": sup, "attorno": attorno, "tinta": tinta, "muro": muro_tipo, "mestiere": MESTIERE})
    R.registro["misure"].update({"pendenza": round(PEND, 1), "pendenza_minima_del_manto": PMIN, "spessore_manto": round(SPESS, 3), "sporto_gronda": round(SPG, 2),
                                 "sporto_timpano": round(SPT, 2), "lungo": round(LX, 2), "profondo": round(LY, 2), "muri_alti": round(HW, 2)})

    # ---- colori del manto (materiali dello studio dove ci sono)
    TT = REG["tinte_coperture_senza_materiale"]
    if PAGLIA:
        T_MANTO = (TT["canna"] if copertura == "canna" else mat_studio("paglia-grano")["tinte"]) if tinta != "vecchio_scuro" else mat_studio("paglia-vecchia")["tinte"]
    else:
        T_MANTO = {"coppi": mat_studio("cotto-rosso")["tinte"], "tegole_piane": mat_studio("cotto-rosso")["tinte"], "ardesia": mat_studio("ardesia-grigio-blu")["tinte"],
                   "lastre_di_pietra": PI["tinte"], "scandole": TT["scandole_grigie"] if tinta != "nuovo" else [LG["colori"]["chiaro"], LG["colori"]["base"]],
                   "zolle_erbose": TT["zolle_erbose"], "corteccia": TT["corteccia"],
                   "piombo_o_rame": TT["rame"] if R.caso("rame").random() < 0.5 else TT["piombo"]}[copertura]
    T_MANTO = [lin(t) for t in T_MANTO]
    F_TINTA = {"nuovo": 1.12, "stagionato": 1.0, "vecchio_scuro": 0.72}[tinta]
    GRIGIO_TINTA = {"nuovo": 0.0, "stagionato": 0.12, "vecchio_scuro": 0.3}[tinta]
    rr = np.random.default_rng(SEME + 77)

    # ---- manto: colore, rilievo grande e rilievo fine in funzione di (U lungo la gronda, S lungo la falda) in metri
    PASSO_COPPI = float(rm.uniform(0.17, 0.2)); RIGA = {"coppi": 0.4, "tegole_piane": float(rm.uniform(0.14, 0.17)), "scandole": float(rm.uniform(0.11, 0.15)),
                                                        "ardesia": float(rm.uniform(0.13, 0.18)), "lastre_di_pietra": float(rm.uniform(0.22, 0.28)), "corteccia": 0.7}.get(copertura, 0.5)
    def righe_di(S_max, seme):
        rg = np.random.default_rng(seme); q = [0.0]
        while q[-1] < S_max + 1:
            e = RIGA * ((1.35 - 0.45 * min(q[-1] / max(S_max, 1), 1)) if copertura == "ardesia" else (1.55 - 0.85 * min(q[-1] / max(S_max, 1), 1)) if copertura == "lastre_di_pietra" else 1.0)   # ardesia e lastre: più grandi in gronda (lastre da 0,75 m a 0,15 m, fonti-villaggio-2)
            q.append(q[-1] + e * (rg.uniform(0.85, 1.2) if copertura == "lastre_di_pietra" else rg.uniform(0.97, 1.03)))
        return np.array(q)
    DU = [0.012, 0.012]                     # passo dei pixel (lungo la gronda, lungo la falda) della griglia in calcolo
    def N(sh, m, seme): return vrum(sh, max(1, int(round(m / max(DU[0], DU[1])))), seme)
    def NA(sh, mu, mv, seme): return MF.vrum_a(sh, max(1, int(round(mu / DU[0]))), max(1, int(round(mv / DU[1]))), seme)
    def manto(U, S, seme, S_max, macro=False):
        """dep_grande (m, sposta la maglia), dep_fine (m, solo normali), colore lineare."""
        sh = U.shape; dg = np.zeros(sh); df = np.zeros(sh); n1 = N(sh, 0.3, seme) if not macro else 0
        def per_elemento(idx, t):
            h = (idx * 2654435761 % 1000003) / 1000003.0; t = np.array(t); return t[(h * len(t)).astype(int) % len(t)], h
        if PAGLIA:
            fib = NA(sh, 0.008, 0.45, seme) * 0.7 + NA(sh, 0.03, 1.2, seme + 1) * 0.3 if not macro else 0
            strati = 0.5 + 0.5 * np.cos(2 * math.pi * S / 0.55)
            col = (T_MANTO[0] * 0.6 + T_MANTO[1] * 0.4)[None, None, :] * np.ones(sh + (3,))
            if not macro:
                col = col * (1 + 0.08 * fib + 0.08 * n1)[..., None] * (0.97 + 0.03 * strati)[..., None]   # le fibre vere le stende steli_su
                df = 0.004 * fib + 0.002 * strati
            dg = 0.015 * np.sin(2 * math.pi * S / 0.55 + 0.6 * np.sin(U * 0.9 + seme)) if copertura == "paglia" else 0 * U
            if not macro:
                teste = smooth(SPESS * 1.3, SPESS * 0.6, S)                       # in gronda si vedono i mazzi tagliati: puntini di steli
                col = col * (1 - teste * 0.12)[..., None]
                canali = smooth(0.8, 1.3, NA(sh, 0.35, 3.0, seme + 6)) * smooth(0.2, 1.0, 1 - S / max(S_max, 0.1)) * min(1.0, ETA)   # solchi lasciati dall'acqua
                col = col * (1 - 0.25 * canali)[..., None]; dg = dg - 0.03 * canali
            if copertura == "canna": col = col * 0.97; df = df * 0.6
            return dg, df, col
        if copertura == "zolle_erbose":
            b = N(sh, 0.4, seme) * 0.6 + N(sh, 1.2, seme + 1) * 0.4
            col = T_MANTO[0] * (1 - smooth(-0.1, 0.4, b))[..., None] + T_MANTO[2] * smooth(-0.1, 0.4, b)[..., None]
            if not macro:
                g = N(sh, 0.03, seme + 2); col = col * (1 + 0.25 * g)[..., None]; df = 0.02 * g
            dg = 0.05 * b; return dg, df, col
        if copertura == "piombo_o_rame":
            if RHO_CONO: U = U * RHO_CONO[0](0) / RHO_CONO[0](S * math.cos(A))      # sul cono le aggraffature seguono i raggi, non l'arco
            p = 0.6; d = np.abs(((U + 0.3) % p) - p / 2); costa = smooth(0.03, 0.0, p / 2 - d)
            dg = 0.035 * costa; col = T_MANTO[0] * np.ones(sh + (3,))
            if not macro:
                # patina: colature verticali (verderame sul rame, bianco di ossido sul piombo) che partono dalle giunte dei fogli
                col_ = NA(sh, 0.04, 0.9, seme + 7); gocc = smooth(0.3, 1.2, col_) * (0.5 + 0.5 * smooth(0.0, 1.0, ((S % 1.8) / 1.8)))
                pat = lin([0.38, 0.62, 0.52]) if T_MANTO[0][1] > T_MANTO[0][0] * 1.2 else lin([0.62, 0.63, 0.62])
                col = col * (1 - 0.45 * gocc[..., None]) + pat * 0.45 * gocc[..., None]
                fogli = ((S // 1.8).astype(int) * 7 + ((U + 0.3) // p).astype(int)) % 5
                col = col * (0.92 + 0.04 * fogli)[..., None] * (1 + 0.05 * n1)[..., None]
                col = col * (1 - 0.25 * costa)[..., None] + lin([0.6, 0.62, 0.62]) * 0.25 * costa[..., None]
            return dg, df, col
        if copertura == "coppi":
            k, r, idx, lat = _tessere(U, S, righe_di(S_max, seme), seme, (PASSO_COPPI, 0.004), sfasa=0, irr=0)
            fase = ((U + 0.07) % (2 * PASSO_COPPI)) / (2 * PASSO_COPPI)
            sopra = fase < 0.5; x = (fase % 0.5) * 2 - 0.5
            dg = np.where(sopra, 0.06 * np.sqrt(np.clip(1 - (2 * x) ** 2, 0, 1)), -0.025 * np.sqrt(np.clip(1 - (2 * x) ** 2, 0, 1))) + 0.015 * (1 - r)
            col_t, h = per_elemento(k * 97 + ((U + 0.07) // PASSO_COPPI).astype(int), T_MANTO)
            col = np.asarray(col_t) * (0.85 + 0.3 * h)[..., None]
            if not macro:
                col = col * np.where(sopra, 1.0, 0.78)[..., None] * (1 - 0.35 * smooth(0.04, 0.0, r * 0.4))[..., None] * (1 + 0.05 * n1)[..., None]
            return dg, df, col
        # elementi in corsi sfalsati: tegole piane, scandole, ardesia, lastre di pietra, corteccia
        larghe = {"tegole_piane": (0.17, 0.004), "scandole": (0.13, 0.04), "ardesia": (0.2, 0.06), "lastre_di_pietra": (0.45, 0.14), "corteccia": (0.4, 0.08)}[copertura]
        spe = {"tegole_piane": 0.014, "scandole": 0.012, "ardesia": 0.008, "lastre_di_pietra": 0.035, "corteccia": 0.015}[copertura]
        righe = righe_di(S_max, seme)
        if copertura == "corteccia": k, r, idx, lat = _tessere(S, U, np.arange(-1.5, U.max() + 2, larghe[0]), seme, (0.7, 0.1), sfasa=0.5); r = 0.5 + 0 * r
        else: k, r, idx, lat = _tessere(U, S, righe, seme, larghe, sfasa=0.5, irr=0.6 if copertura in ("ardesia", "lastre_di_pietra") else 0.1)
        col_t, h = per_elemento(idx, T_MANTO); col = np.asarray(col_t) * (0.82 + 0.36 * h)[..., None]
        bordo_basso = r if copertura != "lastre_di_pietra" else r + 0.08 * np.sin(U * 9 + k)
        dg = spe * (1 - np.clip(bordo_basso, 0, 1))
        if not macro:
            fessura = smooth(0.006, 0.0, lat) if copertura != "corteccia" else smooth(0.03, 0.0, lat)
            ombra = smooth(0.05 * RIGA, 0.0, np.clip(bordo_basso, 0, 1) * RIGA)
            grana = (NA(sh, 0.004, 0.15, seme + 3) if copertura in ("scandole", "corteccia") else N(sh, 0.05, seme + 3))
            col = col * (1 - 0.55 * fessura - 0.35 * ombra)[..., None] * (1 + 0.12 * grana)[..., None]
            df = -0.006 * fessura + 0.002 * grana
        return dg, df, col

    def segni(U, S, col, dep, seme, S_max, lato_nord, macro=False):
        """Ciò che sta addosso al manto (superficie): muschio, licheni, erba, pezzi mancanti, rattoppi, neve, foglie; e la tinta."""
        sh = U.shape; t_ = S / max(S_max, 0.1)
        if not macro:
            g = col.mean(-1, keepdims=True); col = (col * (1 - GRIGIO_TINTA) + g * GRIGIO_TINTA) * F_TINTA
        if "muschio" in sup and PAGLIA:
            # muschio sulla paglia: strisce che scendono lungo le fibre (l'acqua corre lungo gli steli), più in basso e a nord,
            # con un alone di alghe scure attorno; non chiazze tonde
            st = N(sh, 0.5, seme + 11) * 0.6 + N(sh, 1.2, seme + 12) * 0.4 + 0.15 * NA(sh, 0.1, 0.5, seme + 24)   # chiazze, un poco allungate dall'acqua
            m = smooth(0.35, 0.9, st + 0.5 * (1 - t_) * (1.3 if lato_nord else 0.7) - 0.45) * ETA
            alone = smooth(0.0, 0.6, st + 0.5 * (1 - t_) - 0.2) * 0.25 * ETA
            col = col * (1 - alone[..., None]) + lin([0.18, 0.17, 0.12]) * alone[..., None]
            if not macro: m = m * smooth(-0.5, 0.1, N(sh, 0.035, seme + 19) + 0.9 * m - 0.6)   # a ciuffi uniti, orlo rotto (foto: muschio fra gli steli)
            verde = lin([0.2, 0.24, 0.1]) * (1 + 0.35 * (N(sh, 0.02, seme + 21) if not macro else np.zeros(sh)))[..., None]
            col = col * (1 - m[..., None] * 0.9) + verde * (m[..., None] * 0.9); dep = dep + 0.012 * m
        elif "muschio" in sup:
            m = smooth(0.2, 0.65, N(sh, 0.8, seme + 11) + 0.45 * (1 - t_) * (1.4 if lato_nord else 0.8) - 0.5) * ETA
            if not macro: m = m * (0.65 + 0.35 * smooth(-0.4, 0.4, N(sh, 0.06, seme + 19)))
            col = col * (1 - m[..., None] * 0.8) + lin([0.22, 0.33, 0.12]) * (m[..., None] * 0.8); dep = dep + 0.01 * m
        if "licheni" in sup and not macro:
            l = smooth(0.62, 0.75, N(sh, 0.05, seme + 12)); l2 = smooth(0.66, 0.8, N(sh, 0.04, seme + 13))
            col = col * (1 - 0.7 * l[..., None]) + lin([0.78, 0.62, 0.22]) * 0.7 * l[..., None]
            col = col * (1 - 0.6 * l2[..., None]) + lin([0.7, 0.72, 0.66]) * 0.6 * l2[..., None]
        if "erba_e_semprevivi" in sup:
            e = smooth(0.2, 0.5, N(sh, 0.35, seme + 14) + 0.5 * smooth(0.75, 1.0, t_) + 0.4 * smooth(0.12, 0.0, t_))
            col = col * (1 - e[..., None] * 0.75) + lin([0.3, 0.45, 0.15]) * (e[..., None] * 0.75); dep = dep + 0.03 * e
        if "pezzi_mancanti" in sup:
            if PAGLIA or copertura in ("zolle_erbose", "piombo_o_rame"):
                # paglia consumata: conche allungate lungo la falda, il fondo è paglia vecchia grigia e bagnata, l'orlo sfilacciato
                base_ = NA(sh, 0.35, 0.9, seme + 15) + 0.4 * N(sh, 0.12, seme + 16)
                mm = smooth(1.15, 1.6, base_) * min(1.0, USURA)
                orlo = smooth(0.95, 1.15, base_) * (1 - mm) * min(1.0, USURA)
                vecchia = lin([0.3, 0.27, 0.2]) if PAGLIA else lin([0.25, 0.2, 0.14])
                col = col * (1 - mm[..., None]) + vecchia * (0.8 + 0.3 * N(sh, 0.02, seme + 17))[..., None] * mm[..., None]
                col = col * (1 - 0.18 * orlo)[..., None]
                dep = dep - SPESS * 0.45 * mm - SPESS * 0.06 * orlo
            else:
                # mancano ELEMENTI INTERI (una lastra, una tegola, un coppo), pochi e più spesso verso la gronda e i bordi,
                # non buchi tondi: sotto si vede il listello e il buio del sottotetto
                if copertura == "coppi":
                    k_, r_, _, _ = _tessere(U, S, righe_di(S_max, seme), seme, (PASSO_COPPI, 0.004), sfasa=0, irr=0)
                    el = k_ * 97 + ((U + 0.07) // PASSO_COPPI).astype(int)
                else:
                    larghe_ = {"tegole_piane": (0.17, 0.004), "scandole": (0.13, 0.04), "ardesia": (0.2, 0.06), "lastre_di_pietra": (0.45, 0.14), "corteccia": (0.4, 0.08)}[copertura]
                    if copertura == "corteccia": k_, r_, el, _ = _tessere(S, U, np.arange(-1.5, U.max() + 2, larghe_[0]), seme, (0.7, 0.1), sfasa=0.5)
                    else: k_, r_, el, _ = _tessere(U, S, righe_di(S_max, seme), seme, larghe_, sfasa=0.5, irr=0.6 if copertura in ("ardesia", "lastre_di_pietra") else 0.1)
                h_ = ((el * 2654435761) % 10007) / 10007.0
                quota_p = (0.012 + 0.03 * min(1.0, USURA)) * (1.6 - t_)           # più frequenti in basso
                mm = (h_ < quota_p).astype(float) * smooth(0.0, 0.08, r_) * smooth(1.0, 0.75, r_)   # il corso sopra copre la parte alta
                mm = gaussian_filter(mm, 0.8) if not macro else mm
                list_ = (0.5 + 0.5 * np.cos(2 * math.pi * S / 0.35)) > 0.85
                buco = np.where(list_[..., None], lin([0.35, 0.25, 0.16]), lin([0.05, 0.04, 0.035]))
                col = col * (1 - mm[..., None]) + buco * mm[..., None]; dep = dep - SPESS * mm
        if "rattoppi_di_altro_materiale" in sup:
            cu, cs = U.min() + (U.max() - U.min()) * 0.62, S_max * 0.45
            forma_ = 1 - ((U - cu) / (1.6 if PAGLIA else 1.0)) ** 2 - ((S - cs) / (0.45 if PAGLIA else 0.75)) ** 2 + 0.25 * N(sh, 0.35, seme + 18)   # sulla paglia il rattoppo è una fascia lungo la falda
            pm = forma_ > 0
            if PAGLIA:
                # rattoppo vero della paglia (foto di tetti rifatti a pezzi): si rifà a corsi, quindi il bordo basso è dritto
                # lungo la gronda e fa scalino (paglia nuova più spessa), i lati seguono gli steli (sfrangiati in su e in giù),
                # in alto la paglia nuova va infilata sotto la vecchia e sparisce; tinta dorata già un po' spenta dal sole
                w_, h_ = (U.max() - U.min()) * 0.22, S_max * 0.28
                lato = smooth(w_ / 2 + 0.05, w_ / 2 - 0.05, np.abs(U - cu) + 0.12 * NA(sh, 0.04, 0.6, seme + 20))
                basso = smooth(cs - h_ / 2 - 0.01, cs - h_ / 2 + 0.01, S)
                alto = smooth(cs + h_ / 2 + 0.25, cs + h_ / 2 - 0.1, S + 0.1 * NA(sh, 0.05, 0.5, seme + 22))
                bordo_r = lato * basso * alto
                nuova = lin([0.5, 0.41, 0.24]) * (0.9 + 0.2 * N(sh, 0.3, seme + 23))[..., None]
                col = col * (1 - 0.8 * bordo_r[..., None]) + nuova * 0.8 * bordo_r[..., None]
                col = col * (1 - 0.35 * (basso * (1 - smooth(cs - h_ / 2 + 0.01, cs - h_ / 2 + 0.05, S)) * lato))[..., None]   # ombra dello scalino
                dep = dep + 0.06 * bordo_r; pm = pm & False
            nuovo = lin([0.8, 0.68, 0.38]) if PAGLIA else (lin([0.72, 0.4, 0.26]) if copertura in ("coppi", "tegole_piane") else lin([0.55, 0.45, 0.32]))
            col = np.where(pm[..., None], col * 0.35 + nuovo * 0.65, col); dep = dep + 0.01 * pm
        if "neve" in sup:
            # neve: strato quasi intero, più sottile verso la gronda, con radure larghe e bordi sfumati (non chiazze tonde)
            # la neve vera è uno strato a sé (neve_su); qui solo il manto bagnato e più scuro dove si scioglie
            col = col * 0.82
        if "foglie_e_rami" in sup and not macro:
            # le foglie vere sono carte a sagoma (foglie_su); qui solo l'umido scuro che lasciano dove si radunano
            f = smooth(0.4, 1.2, N(sh, 0.6, seme + 18) + 0.5 * (1 - S / max(S_max, 0.1)))
            col = col * (1 - 0.12 * f)[..., None]
        return col, dep

    # ---- manto a pezzi veri (lastre, ardesia, tegole, scandole, corteccia, coppi): tetto_elementi.py
    FALDE = []; ATL = {}; RHO_CONO = []
    def pn(u, s, scala, seme):
        """Rumore a valore in punti qualsiasi (somma di onde a direzioni casuali), media 0 e varianza ~1."""
        r = np.random.default_rng(seme); z = 0 * np.asarray(u, float)
        for k in range(7):
            a = r.uniform(0, math.pi); f = r.uniform(0.6, 1.6) / scala; z = z + np.sin((np.cos(a) * u + np.sin(a) * s) * 2 * math.pi * f + r.uniform(0, 6.3))
        return z / math.sqrt(3.5)
    def campi_di(info, seme_f, Smax, lato_nord, liberi):
        rat_c = []
        if "rattoppi_di_altro_materiale" in sup and (info["nome"].endswith("davanti") or info["nome"] in ("falda", "falda_0", "falda_cono")):
            rr_ = np.random.default_rng(seme_f + 3); lo, hi = float(info["ul"](0)), float(info["ur"](0))
            for _ in range(int(rr_.integers(1, 3))): rat_c.append((rr_.uniform(lo * 0.7, hi * 0.7), rr_.uniform(0.25, 0.7) * Smax, rr_.uniform(0.5, 1.1), rr_.uniform(0.35, 0.7)))
        def campi(u, s):
            t_ = np.clip(s / max(Smax, 0.1), 0, 1); out = {}
            if "muschio" in sup:
                acqua = 0.35 * (1 - t_) + 0.25 * smooth(0.82, 1.0, t_)                 # più in basso (acqua) e sotto il colmo
                out["muschio"] = smooth(0.15, 0.75, 0.45 * pn(u, s, 1.4, seme_f + 11) + 0.2 * pn(u, s, 0.45, seme_f + 12) + acqua + (0.25 if lato_nord else -0.1) + (0.25 if attorno == "alberi_che_lo_sovrastano" else 0)) * min(1.0, ETA)
            if "licheni" in sup: out["licheni"] = smooth(-0.3, 0.8, 0.6 * pn(u, s, 0.9, seme_f + 13) + (0.25 if not lato_nord else -0.15))
            if "pezzi_mancanti" in sup:
                lo, hi = info["ul"](s * math.cos(A)), info["ur"](s * math.cos(A))
                bordo = np.exp(-np.minimum(u - lo, hi - u) / 0.5) * (1 if ("sx" in liberi or "dx" in liberi) else 0.3)
                gr = np.exp(-s / 0.6); cm = np.exp(-(Smax - s) / 0.5)
                out["manca"] = np.clip((0.018 + 0.035 * min(1.0, USURA)) * (1 + 2.2 * bordo + 1.6 * gr + 1.2 * cm) * (1 + 0.6 * pn(u, s, 1.0, seme_f + 14)), 0, 0.5)
            if rat_c:
                r_ = 0 * u
                for cu, cs, ru, rs in rat_c: r_ = np.maximum(r_, 1 - ((u - cu) / ru) ** 2 - ((s - cs) / rs) ** 2 + 0.25 * pn(u, s, 0.3, seme_f + 15))
                out["rattoppo"] = (r_ > 0).astype(float)
            return out
        return campi
    def atlante_di():
        if "a" in ATL: return ATL["a"]
        mat = {"lastre_di_pietra": "pietra", "ardesia": "ardesia", "tegole_piane": "cotto", "coppi": "cotto", "scandole": "legno", "corteccia": "corteccia"}[copertura]
        strati = TE.TIPI[copertura]["strati"] if copertura in TE.TIPI else 2
        if copertura in ("lastre_di_pietra", "ardesia"): rat = [lin([0.55, 0.24, 0.13]), lin([0.62, 0.3, 0.17]), lin([0.55, 0.56, 0.57])]       # cotto rosso e lamiera infilati (foto di Sosnová)
        elif copertura in ("coppi", "tegole_piane"): rat = [np.clip(np.asarray(T_MANTO[0]) * 1.45, 0, 1), np.clip(np.asarray(T_MANTO[-1]) * 1.3, 0, 1)]   # pezzi nuovi, più vivi
        else: rat = [lin(LG["colori"]["chiaro"]), lin(LG["colori"]["base"]) * 1.2]                                                   # scandole nuove
        col, nrm, celle = TE.atlante(mat, T_MANTO, SEME + 500, strati=strati, px=384, rattoppo_tinte=rat, sporco=0.6 + 0.6 * min(1.0, ETA),
                                     grigio=GRIGIO_TINTA, fattore=F_TINTA)
        def srgb_(c): return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.clip(c, 0, 1) ** (1 / 2.4) - 0.055)
        ATL["a"] = (immagine("manto_atl_c", srgb_(col), True), immagine("manto_atl_n", nrm, False), celle); return ATL["a"]
    def maglia_tri(nm, V, F, UVc, img_col, img_n, ruvido, forza_n=1.0, metallo=0.0):
        me = bpy.data.meshes.new(nm); me.vertices.add(len(V)); me.vertices.foreach_set("co", np.asarray(V, np.float64).ravel())
        me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.ravel()); me.polygons.add(len(F))
        me.polygons.foreach_set("loop_start", np.arange(0, F.size, 3)); me.polygons.foreach_set("loop_total", np.full(len(F), 3)); me.update()
        uv = me.uv_layers.new(name="UV"); uv.data.foreach_set("uv", np.asarray(UVc, np.float64).reshape(-1, 2).ravel())
        m = bpy.data.materials.new(nm); m.use_nodes = True; nt = m.node_tree; p = nt.nodes["Principled BSDF"]
        p.inputs["Roughness"].default_value = ruvido; p.inputs["Metallic"].default_value = metallo
        tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = img_col; nt.links.new(tx.outputs["Color"], p.inputs["Base Color"])
        if img_n is not None:
            tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = img_n; nmp = nt.nodes.new("ShaderNodeNormalMap"); nmp.uv_map = "UV"; nmp.inputs["Strength"].default_value = forza_n
            nt.links.new(tn.outputs["Color"], nmp.inputs["Color"]); nt.links.new(nmp.outputs["Normal"], p.inputs["Normal"])
        me.materials.append(m); o = bpy.data.objects.new(nm, me); bpy.context.scene.collection.objects.link(o)
        o.data.shade_smooth()
        try: o.data.set_sharp_from_angle(angle=math.radians(40))
        except Exception: pass
        TUTTO.append(o); return o
    RIG_PEZZI = {"posati": 0, "mancano": 0, "scivolati": 0, "rattoppi": 0, "cuscinetti_muschio": 0}
    def manto_a_pezzi(info, seme_f, Smax, lato_nord, liberi):
        img_c, img_n, celle = atlante_di(); campi = campi_di(info, seme_f, Smax, lato_nord, liberi)
        if copertura == "coppi":
            V, F, UV, REGp = TE.disponi_coppi(info, None, seme_f, campi, celle, PASSO_COPPI)
            strati = 2; righe = np.arange(0, Smax + 0.4, 0.37)
        else:
            righe = righe_di(Smax, seme_f) if copertura != "corteccia" else np.arange(0, Smax + 1.2, 0.7 / 2)
            V, F, UV, REGp = TE.disponi(copertura, info, righe, seme_f, campi, celle); strati = TE.TIPI[copertura]["strati"]
        if len(V): maglia_tri(info["nome"], TE.nel_mondo(info, V), F, UV, img_c, img_n, {"lastre_di_pietra": 0.85, "ardesia": 0.55, "tegole_piane": 0.7, "coppi": 0.7, "scandole": 0.9, "corteccia": 0.95}[copertura], 1.0)
        Vl, Fl, Ul = TE.listelli_travicelli(info, righe, strati, seme_f)
        if len(Vl): o = maglia_tri(info["nome"] + "_listelli", TE.nel_mondo(info, Vl), Fl, Ul, None, None, 0.9); o.data.materials.clear(); o.data.materials.append(mat_tiled("legno"))
        for r in REGp:
            if r.get("fuori"): continue
            RIG_PEZZI[{"posato": "posati", "manca": "mancano", "scivolato": "scivolati", "rattoppo": "rattoppi"}[r["stato"]]] += 1
        if "muschio" in sup:
            Vm, Fm, Um = TE.cuscinetti(REGp, seme_f + 40, quanti=1.0 + ETA)
            if len(Vm):
                if "m" not in ATL:
                    cm, nm_ = TE.atlante_muschio(SEME + 600)
                    ATL["m"] = (immagine("muschio_c", np.where(cm <= 0.0031308, cm * 12.92, 1.055 * np.clip(cm, 0, 1) ** (1 / 2.4) - 0.055), True), immagine("muschio_n", nm_, False))
                maglia_tri(info["nome"] + "_muschio", TE.nel_mondo(info, Vm), Fm, Um, ATL["m"][0], ATL["m"][1], 0.95, 1.2); RIG_PEZZI["cuscinetti_muschio"] += len(Fm) // 35
    def erba_su(info, seme_f):
        """Zolle: ciuffi d'erba veri (più radi e secchi verso il colmo e a sud, fitti in basso e nelle conche)."""
        if "e" not in ATL: ATL["e"] = immagine("erba_c", TE.striscia_erba(), True)
        Smax = info["T"] / math.cos(A)
        campo = lambda u, s: np.clip(0.55 + 0.35 * pn(u, s, 1.1, seme_f + 31) + 0.2 * (1 - s / Smax), 0.05, 1)
        secco = 0.55 if not info["lato_nord"] else 0.25
        V, F, UV = TE.ciuffi_erba(info, seme_f + 30, 90 if TE.LEGGERO else 420, SPESS * 0.95, alt=(0.09, 0.3), secco=secco, campo=campo)
        if len(V): o = maglia_tri("carte_erba_" + info["nome"], TE.nel_mondo(info, V), F, UV, ATL["e"], None, 0.9)
    def immagine_rgba(nome, arr):
        nu, nv = arr.shape[:2]; img = bpy.data.images.new(nome, nu, nv, alpha=True, float_buffer=False)
        img.pixels.foreach_set(np.clip(arr, 0, 1).transpose(1, 0, 2).astype(np.float32).ravel()); img.file_format = "PNG"; img.pack(); return img
    def carte(nm, V, F, UV, img, ruvido=0.85):
        """Maglia con alfa a taglio netto (foglie, steli): l'alfa passa per Math ROUND, esce in glTF come MASK a doppia faccia."""
        o = maglia_tri(nm, V, F, UV, img, None, ruvido); m = o.data.materials[0]; nt = m.node_tree; p = nt.nodes["Principled BSDF"]
        tx = [n for n in nt.nodes if n.type == "TEX_IMAGE"][0]; r_ = nt.nodes.new("ShaderNodeMath"); r_.operation = "ROUND"
        nt.links.new(tx.outputs["Alpha"], r_.inputs[0]); nt.links.new(r_.outputs[0], p.inputs["Alpha"]); m.use_backface_culling = False
        try: m.surface_render_method = "DITHERED"
        except Exception: pass
        return o
    def steli_carte_su(info, seme_f):
        """Steli sciolti dello strato in vista (carte): rompono la superficie liscia della paglia e fanno ombra da vicino."""
        if "sc" not in ATL:
            srgb_ = lambda c: np.where(c <= 0.0031308, c * 12.92, 1.055 * np.clip(c, 0, 1) ** (1 / 2.4) - 0.055)
            tin = [srgb_(np.asarray(t) * F_TINTA * (1 - GRIGIO_TINTA) + np.mean(t) * GRIGIO_TINTA * F_TINTA) for t in T_MANTO]
            ATL["sc"] = immagine_rgba("steli_c", TE.atlante_steli(tin, tipo=copertura, seme=SEME + 950))
        Smax = info["T"] / math.cos(A); lato_nord = info["lato_nord"]
        def campo(u, s):                                                   # meno steli in vista dove c'è muschio e nel vecchio
            m = 0.45 * pn(u, s, 1.2, seme_f + 11) + 0.5 * (1 - s / Smax) * (1.3 if lato_nord else 0.7) - 0.45 if "muschio" in sup else -1
            return np.clip(0.9 - 0.8 * smooth(0.2, 0.8, m), 0.05, 1)
        dens = (90 if TE.LEGGERO else 200) if copertura == "paglia" else (130 if TE.LEGGERO else 300)
        lung, larg = ((0.18, 0.42), (0.035, 0.07)) if copertura == "paglia" else ((0.06, 0.13), (0.03, 0.05))
        V, F, UV = TE.carte_steli(info, seme_f + 60, dens, info.get("quota_manto", SPESS), campo, lung, larg)
        if len(V): carte("carte_steli_" + info["nome"], TE.nel_mondo(info, V), F, UV, ATL["sc"], 0.9)
    def foglie_su(info, seme_f, sopra):
        """Foglie secche cadute (vere, a sagoma), radunate in basso e nelle conche: niente macchie dipinte."""
        if "f" not in ATL: ATL["f"] = immagine_rgba("foglie_c", TE.atlante_foglie())
        Smax = info["T"] / math.cos(A); area = max(float(info["ur"](0) - info["ul"](0)), 0.5) * Smax
        campo = lambda u, s: np.clip(0.35 + 0.5 * pn(u, s, 0.9, seme_f + 41), 0.03, 1)
        V, F, UV = TE.foglie(info, seme_f + 40, int(area * (6 if TE.LEGGERO else 12)), sopra, campo)
        if len(V): carte("carte_foglie_" + info["nome"], TE.nel_mondo(info, V), F, UV, ATL["f"])
    def neve_su(info, seme_f, sopra):
        Smax = info["T"] / math.cos(A)
        V, F, UV, d = TE.neve_falda(info, seme_f + 70, float(np.random.default_rng(seme_f).uniform(0.07, 0.16)), sopra)
        if "n" not in ATL:
            # neve vecchia: crosta a grani (rigelo), piccole conche di vento, qualche pagliuzza e ago caduto più scuro
            sh = (512, 512); g = TE.frattale(sh, 48, SEME + 700, 5); gf = TE.rumore(sh, 3, SEME + 701); gc = TE.frattale(sh, 10, SEME + 702, 3)
            c = np.ones(sh + (3,)) * np.array([0.84, 0.87, 0.92]) * (1 + 0.05 * g + 0.025 * gf)[..., None]
            sporco = smooth(0.78, 0.9, TE.rumore(sh, 2, SEME + 703)) * 0.25; c = c * (1 - sporco[..., None]) + np.array([0.55, 0.5, 0.42]) * sporco[..., None]
            q = gaussian_filter(g, 1.5) + 0.25 * gc + 0.12 * gf
            gu, gv = np.gradient(q); nn = np.stack([-gu * 3, -gv * 3, np.ones_like(gu)], -1); nn /= np.linalg.norm(nn, axis=-1, keepdims=True)
            ATL["n"] = (immagine("neve_c", c, True), immagine("neve_n", nn * 0.5 + 0.5, False))
        maglia_tri(info["nome"] + "_neve", TE.nel_mondo(info, V), F, UV, ATL["n"][0], ATL["n"][1], 0.55, 0.6)

    def steli_su(Ui, ti, depi, coli, ns_i, nt_i, seme_f, Smax, f=4):
        """Porta la griglia della paglia a un passo 4 volte più fine e ci stende gli steli (o le teste della canna) del
        tassello ripetuto, con le teste del taglio in gronda; sul muschio gli steli si vedono meno (il muschio li copre)."""
        from scipy.ndimage import zoom
        from scipy.ndimage import map_coordinates
        ns2, nt2 = (ns_i - 1) * f + 1, (nt_i - 1) * f + 1
        Uh = zoom(Ui, (ns2 / ns_i, nt2 / nt_i), order=1); th_ = zoom(ti, (ns2 / ns_i, nt2 / nt_i), order=1)
        dh = zoom(depi, (ns2 / ns_i, nt2 / nt_i), order=1); ch = zoom(coli, (ns2 / ns_i, nt2 / nt_i, 1), order=1)
        S = th_ / math.cos(A)
        passo = max(float(np.median(np.diff(Uh[:, nt2 // 2]))), Smax / max(nt2 - 1, 1), 0.0015)
        Lt = 0.5; px = int(round(Lt / passo)); chiave = "steli%d" % px                 # tassello allo stesso passo della griglia
        if chiave not in ATL:
            ATL[chiave] = (TE.steli_tile(px, Lt, SEME + 900, "canna" if copertura == "canna" else "paglia"), TE.steli_tile(px, Lt, SEME + 901, "teste"))
        (tc, th, tg), (sc, sh_, _) = ATL[chiave]
        cu, cv = (Uh / Lt * px) % px, (S / Lt * px) % px
        pr = lambda im: map_coordinates(im, [cu, cv], order=1, mode="grid-wrap")
        teste = smooth(SPESS * 1.4, SPESS * 0.7, S)
        molt = pr(tc) * (1 - teste) + pr(sc) * teste
        quota = pr(th) * (1 - teste) + pr(sh_) * teste
        tg_ = pr(tg)
        # mazzi (lo strato di paglia si posa a mazzi larghi 30-40 cm): ognuno con la sua tinta, appena diversa
        mz = ((np.floor(Uh / 0.35 + 0.5 * np.floor(S / 0.3)) * 7 + np.floor(S / 0.3) * 13) % 11) / 11.0
        ch = ch * (0.93 + 0.14 * mz)[..., None]
        mu = smooth(-0.01, 0.03, ch[..., 1] - ch[..., 0])                  # dove è verde (muschio) gli steli si leggono poco
        contr = (1.5 - 1.0 * mu)[..., None]
        grig = (tg_ * (1 - teste))[..., None] * 0.35
        ch = ch * np.clip(1 + contr * (molt[..., None] - 1), 0.25, 2.2)
        ch = ch * (1 - grig) + ch.mean(-1, keepdims=True) * grig
        dh = dh + (0.008 if copertura == "paglia" else 0.006) * (quota - 0.5) * (1 - 0.7 * mu)
        return Uh, th_, dh, ch, ns2, nt2

    # ---- falda generica: telaio (origine sulla gronda, asse lungo la gronda, asse orizzontale verso il colmo), corsa T,
    #      larghezza che può cambiare salendo, orli tondi dove la falda finisce libera (gronda, timpano)
    TUTTO = []          # oggetti del tetto, per lo sfoltimento e i controlli
    def falda(nome, O, eu, eh, T, ul, ur, liberi=("gronda", "sx", "dx"), du_i=0.012, du_m=0.04, lato_nord=False, prof=None, spess=None, solo_sotto=False, mappa=None):
        prof = prof or profilo; spess = SPESS if spess is None else spess
        _ul, _ur = ul, ur; ul = lambda t: _ul(t) + 0.0 * np.asarray(t, float); ur = lambda t: _ur(t) + 0.0 * np.asarray(t, float)
        O, eu, eh = np.array(O, float), np.array(eu, float), np.array(eh, float); ez = np.array([0, 0, 1.0])
        n = -math.sin(A) * eh + math.cos(A) * ez
        Smax = T / math.cos(A); wmax = max(ur(0) - ul(0), ur(T) - ul(T), 0.05)
        seme_f = SEME * 31 + sum(map(ord, nome))
        def quota(t):
            x = t / T
            if prof == "a_campana_svasata_in_basso": x = x - 0.75 * x * (1 - x) ** 2
            return T * TA * x
        def campi(ns, nt, macro):
            s, t = np.meshgrid(np.linspace(0, 1, ns), np.linspace(0, T, nt), indexing="ij")
            l, r_ = ul(t), ur(t); U = l + s * (r_ - l); S = t / math.cos(A)
            DU[0] = wmax / max(ns - 1, 1); DU[1] = Smax / max(nt - 1, 1)
            dg, df, col = manto(U, S, seme_f, Smax, macro=macro)
            # orli: la paglia gira tonda sul bordo libero, gli elementi sottili finiscono di netto
            d = np.full(U.shape, 9.0)
            if "gronda" in liberi: d = np.minimum(d, S)
            if "sx" in liberi: d = np.minimum(d, U - l)
            if "dx" in liberi: d = np.minimum(d, r_ - U)
            if "colmo" in liberi: d = np.minimum(d, Smax - S)
            q = np.clip(d / max(spess, 0.02), 0, 1); tondo = np.sqrt(1 - (1 - q) ** 2) if (PAGLIA or copertura == "zolle_erbose") else smooth(0.0, 0.3, q)
            if prof == "tonda_morbida": tondo = tondo * (0.92 + 0.08 * np.sin(math.pi * np.clip(S / Smax, 0, 1)))
            dep = spess * tondo + (dg + (df if not macro else 0)) * tondo
            if prof == "avvallata":
                dep = dep - 0.06 * max(T, 1) / 3 * np.sin(math.pi * np.clip(t / T, 0, 1)) * np.sin(math.pi * np.clip((U - l) / np.maximum(r_ - l, 1e-3), 0, 1)) * (0.6 + 0.4 * ETA)
            col, dep = segni(U, S, col, dep, seme_f, Smax, lato_nord, macro=macro)
            return U, t, dep, col
        # maglia (rilievo grande)
        if ELEM and not solo_sotto: du_m = max(du_m, 0.15)                  # la griglia serve solo per il sotto (piatto e scuro)
        ns_m, nt_m = max(3, int(wmax / du_m) + 1), max(3, int(T / du_m) + 1)
        Um, tm, depm, _ = campi(ns_m, nt_m, True)
        def nel(U_, t_, h_):
            if mappa is not None: return mappa(U_, t_, h_)
            return O + U_[..., None] * eu + t_[..., None] * eh + np.vectorize(quota)(t_)[..., None] * ez + np.asarray(h_)[..., None] * n
        P = nel(Um, tm, depm)
        gross = (PAGLIA or copertura == "zolle_erbose") and not solo_sotto
        elem = ELEM and not solo_sotto
        Psotto = nel(Um, tm, -((0.135 if ELEM else 0.012) + (np.clip(depm, 0, None) * 0.55 if gross else 0 * depm)))
        def maglia(nm, P, img_col, img_n, ruvido, metallo=0.0):
            nu, nv = P.shape[:2]; me = bpy.data.meshes.new(nm); idx = np.arange(nu * nv).reshape(nu, nv)
            q = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
            me.vertices.add(nu * nv); me.vertices.foreach_set("co", P.reshape(-1, 3).ravel())
            me.loops.add(q.size); me.loops.foreach_set("vertex_index", q.ravel()); me.polygons.add(len(q))
            me.polygons.foreach_set("loop_start", np.arange(0, q.size, 4)); me.polygons.foreach_set("loop_total", np.full(len(q), 4)); me.update()
            s, t = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv), indexing="ij")
            uv = me.uv_layers.new(name="UV"); uv.data.foreach_set("uv", np.stack([s.ravel()[q.ravel()], t.ravel()[q.ravel()]], -1).ravel())
            m = bpy.data.materials.new(nm); m.use_nodes = True; nt = m.node_tree; p = nt.nodes["Principled BSDF"]
            p.inputs["Roughness"].default_value = ruvido; p.inputs["Metallic"].default_value = metallo
            tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = img_col; nt.links.new(tx.outputs["Color"], p.inputs["Base Color"])
            if img_n is not None:
                tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = img_n; nmp = nt.nodes.new("ShaderNodeNormalMap"); nmp.uv_map = "UV"; nmp.inputs["Strength"].default_value = 0.8
                nt.links.new(tn.outputs["Color"], nmp.inputs["Color"]); nt.links.new(nmp.outputs["Normal"], p.inputs["Normal"])
            me.materials.append(m); o = bpy.data.objects.new(nm, me); bpy.context.scene.collection.objects.link(o); o.data.shade_smooth(); TUTTO.append(o); return o
        def srgb(c): return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.clip(c, 0, 1) ** (1 / 2.4) - 0.055)
        if not solo_sotto and not elem:
            ns_i, nt_i = max(4, int(wmax / du_i) + 1), max(4, int(T / math.cos(A) / du_i) + 1)
            Ui, ti, depi, coli = campi(ns_i, nt_i, False)
            if PAGLIA:                                                         # da vicino: steli veri in un tassello ripetuto in metri
                Ui, ti, depi, coli, ns_i, nt_i = steli_su(Ui, ti, depi, coli, ns_i, nt_i, seme_f, Smax, f=2 if TE.LEGGERO else 4)   # nel set le carte portano il dettaglio
            larg = np.maximum(ur(ti[0]) - ul(ti[0]), 0.05)[None, :]
            fine = depi - gaussian_filter(depi, 2.0)
            gs, gt = np.gradient(gaussian_filter(fine, 0.8)); gu = gs / (larg / (ns_i - 1)); gv = gt / (T / math.cos(A) / (nt_i - 1))
            nn = np.stack([-gu, -gv, np.ones_like(gu)], -1); nn /= np.linalg.norm(nn, axis=-1, keepdims=True)
            ic = immagine(nome + "_c", srgb(np.clip(coli, 0, 1)), True); inn = immagine(nome + "_n", nn * 0.5 + 0.5, False)
            maglia(nome, P, ic, inn, 0.72 if copertura == "piombo_o_rame" else (0.6 if copertura in ("ardesia", "coppi", "tegole_piane") else 0.9), 0.25 if copertura == "piombo_o_rame" else 0.0)   # metallo vecchio: opaco
        # sotto: tavolato e travicelli scuri (si vedono sotto lo sporto)
        s_, t_ = np.meshgrid(np.linspace(0, 1, 64), np.linspace(0, 1, 32), indexing="ij")
        Uu = ul(0) + s_ * (ur(0) - ul(0)); trv = smooth(0.03, 0.0, np.abs(((Uu + 0.3) % 0.6) - 0.3) - 0.04)
        cs = lin(LG["colori"]["base"]) * 0.45 * (1 - 0.4 * trv)[..., None]
        kk = max(1, int(round(0.12 / max(du_m, 1e-3))))                     # il sotto è piatto e scuro: basta una maglia rada
        Ps_ = Psotto[::kk, ::kk] if Psotto.shape[0] > 2 * kk and Psotto.shape[1] > 2 * kk else Psotto
        if Ps_ is not Psotto: Ps_ = np.concatenate([Ps_, Psotto[-1:, ::kk]], 0); Ps_ = np.concatenate([Ps_, np.concatenate([Psotto[::kk, -1:], Psotto[-1:, -1:]], 0)], 1)
        maglia(nome + "_sotto", Ps_, immagine(nome + "_sc", srgb(cs), True), None, 0.9)
        def punto(u, t, off=0.0):
            return O + u * eu + t * eh + quota(t) * ez + (spess + off) * n
        info = {"O": O, "eu": eu, "eh": eh, "n": n, "T": T, "ul": ul, "ur": ur, "punto": punto, "quota": quota, "A": A, "nome": nome, "lato_nord": lato_nord, "mappa": mappa}
        if not elem and not solo_sotto:
            from scipy.interpolate import RegularGridInterpolator
            gi = RegularGridInterpolator((np.linspace(0, 1, ns_m), np.linspace(0, T, nt_m)), depm, bounds_error=False, fill_value=None)
            def quota_manto(u_, s_):                                       # spessore vero del manto (onde dei corsi, conche) in (u, s)
                t_ = np.clip(np.asarray(s_) * math.cos(A), 0, T); l_, r_ = ul(t_), ur(t_)
                return gi(np.stack([np.clip((u_ - l_) / np.maximum(r_ - l_, 1e-3), 0, 1), t_], -1))
            info["quota_manto"] = quota_manto
        if elem: manto_a_pezzi(info, seme_f, Smax, lato_nord, liberi)
        if copertura == "zolle_erbose" and not solo_sotto: erba_su(info, seme_f)
        if PAGLIA and not solo_sotto: steli_carte_su(info, seme_f)
        if "foglie_e_rami" in sup and not solo_sotto and "neve" not in sup:
            foglie_su(info, seme_f, (TE.TIPI[copertura]["strati"] + 1) * TE.TIPI[copertura]["spess"][0] if ELEM and copertura != "coppi" else (0.11 if copertura == "coppi" else spess))
        if "neve" in sup and not solo_sotto: neve_su(info, seme_f, (TE.TIPI[copertura]["strati"] + 1) * TE.TIPI[copertura]["spess"][0] if ELEM and copertura != "coppi" else (0.11 if copertura == "coppi" else spess))
        FALDE.append(info)
        return info

    # ---- muri del corpo (trama ripetuta in metri: pietra, intonaco, mattoni) e poligoni
    def trama(tipo_s, seme, L=1.0, du=0.004):
        U, V = np.meshgrid(np.arange(0, L + du / 2, du), np.arange(0, L + du / 2, du), indexing="ij"); r = np.random.default_rng(seme)
        if tipo_s == "pietra_locale":
            dep, col = faccia(L, L, seme, {"concio_h": 0.2, "concio_w_su_h": 1.6, "giunto_su_h": 0.07, "rilievo_su_h": 0.1, "pietra": PI}, du=du)[2:]
            # la parete è piana: il rilievo dei conci si legge solo con l'ombra dipinta (giunti incassati, orli dei conci in luce)
            d_ = (dep - dep.min()) / max(float(np.ptp(dep)), 1e-6); gu_, gv_ = np.gradient(gaussian_filter(dep, 1.0))
            col = col * (0.55 + 0.45 * d_ ** 0.7)[..., None] * np.clip(1 + 60 * (gv_ - gu_) / max(float(np.ptp(dep)), 1e-6) * du, 0.75, 1.25)[..., None]
        elif tipo_s == "mattoni":
            MAT = mat_("terracotta-mattone"); FM = json.load(open(os.path.join(CARTELLA_REGOLE, "muro.json"), encoding="utf-8"))["facce"]
            righe, _ = MF.righe_mattoni(r, L, L, "mattoni_a_fascia", FM)
            dep, col, _ = MF.pezzi(U, V, seme, dict(MAT, tinte_b=[[k * 0.8 for k in t] for t in MAT["tinte"]]), righe, 0.005, 0.0012, 0.004)
        elif tipo_s == "intonaco":
            FM = json.load(open(os.path.join(CARTELLA_REGOLE, "muro.json"), encoding="utf-8"))["facce"]
            dep, col = faccia(L, L, seme, {"concio_h": 0.2, "concio_w_su_h": 1.6, "giunto_su_h": 0.07, "rilievo_su_h": 0.1, "pietra": PI}, du=du)[2:]
            dep, col = MF.intonaca(U, V, dep, col, seme + 3, FM["intonaci"]["scialbo_di_calce" if r.random() < 0.5 else "intonaco_di_terra"], 0.012, 0.035 * ETA, None)
        elif tipo_s == "terra":
            t = lin(np.array(TB["tinte"][int(r.integers(3))])); col = t * (1 + vrum(U.shape, 15, seme) * TB["grana"] + 0.08 * vrum(U.shape, 60, seme + 1))[..., None]
        else:
            col, _ = legno(U, V, LG, seme, verticale=False, eta=ETA)
        return col
    CACHE = {}
    def mat_tiled(tipo_s, seme=1, L=1.0):
        if tipo_s in CACHE: return CACHE[tipo_s]
        if tipo_s == "intonaco": L = 2.0                                   # tassello largo: la ripetizione non si legge
        col = trama(tipo_s, SEME * 10 + seme, L, 0.004 * L)
        srgb_ = np.where(col <= 0.0031308, col * 12.92, 1.055 * np.clip(col, 0, 1) ** (1 / 2.4) - 0.055)
        m = bpy.data.materials.new("trama_" + tipo_s); m.use_nodes = True; nt = m.node_tree; p = nt.nodes["Principled BSDF"]; p.inputs["Roughness"].default_value = 0.85
        tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = immagine("trama_" + tipo_s, srgb_, True); nt.links.new(tx.outputs["Color"], p.inputs["Base Color"])
        if L != 1.0:
            mp = nt.nodes.new("ShaderNodeMapping"); tc = nt.nodes.new("ShaderNodeTexCoord"); mp.inputs["Scale"].default_value = (1 / L, 1 / L, 1)
            nt.links.new(tc.outputs["UV"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], tx.inputs["Vector"])
        CACHE[tipo_s] = m; return m
    def poligono(nome, pts, uv, mat):
        """Faccia piana con UV in metri (1 = 1 m: la trama si ripete)."""
        me = bpy.data.meshes.new(nome); me.from_pydata([tuple(p) for p in pts], [], [list(range(len(pts)))]); me.update()
        l = me.uv_layers.new(name="UV")
        for i, lp in enumerate(me.loops): l.data[i].uv = uv[lp.vertex_index]
        me.materials.append(mat); o = bpy.data.objects.new(nome, me); bpy.context.scene.collection.objects.link(o); return o
    def parete(nome, a, b, profilo_z, tipo_s=None, u0=0.0):
        if SOLO and not nome.startswith("abbaino"): return None                # solo il tetto: i muri li fa chi lo chiama
        """Parete verticale fra i punti a e b del piano (x, y), con la sagoma in alto data da [(s, z)] (s da 0 a 1 lungo a→b)."""
        a, b = np.array(a, float), np.array(b, float); L = np.linalg.norm(b - a)
        pts = [(a[0], a[1], 0.0)] + [tuple(a + s * (b - a)) + (z,) for s, z in profilo_z] + [(b[0], b[1], 0.0)]
        # dal basso a sinistra, su per la sagoma, giù a destra
        pts = [pts[0]] + pts[1:-1] + [pts[-1]]
        uv = [(u0 + np.linalg.norm(np.array(p[:2]) - a), p[2]) for p in pts]   # u0: la trama continua da un segmento all'altro (torre)
        return poligono(nome, pts, uv, mat_tiled(tipo_s or muro_tipo))
    def corpo(dx, dy, dz, loc, tipo_s, rot=(0, 0, 0)):
        bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot); o = bpy.context.active_object; o.scale = (dx, dy, dz)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.cube_project(cube_size=1.0); bpy.ops.object.mode_set(mode="OBJECT")
        o.data.materials.append(mat_tiled(tipo_s)); return o
    def materia(o, colore, ruvido=0.8, metallo=0.0, lineare=False):
        mt = bpy.data.materials.new("m"); mt.use_nodes = True; p = mt.node_tree.nodes["Principled BSDF"]
        c = colore if lineare else lin(colore)
        p.inputs["Base Color"].default_value = (*c, 1); p.inputs["Roughness"].default_value = ruvido; p.inputs["Metallic"].default_value = metallo
        o.data.materials.append(mt); return o
    def asta(a, b, r, col, v=8, lineare=False):
        a, b = np.array(a, float), np.array(b, float); d = b - a; L = np.linalg.norm(d); c = (a + b) / 2
        bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=L, location=c, vertices=v); o = bpy.context.active_object
        o.rotation_mode = "QUATERNION"; o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(Vector(d / L)); return materia(o, col, lineare=lineare)
    def lastrina(a, b, larga, spessa, col, su, lineare=False):
        """Tavola fra a e b, larga verso la direzione su (vettore), spessa poco."""
        a, b, su = np.array(a, float), np.array(b, float), np.array(su, float); d = b - a; L = np.linalg.norm(d); c = (a + b) / 2 + su * larga / 2
        bpy.ops.mesh.primitive_cube_add(size=1, location=c); o = bpy.context.active_object; o.scale = (spessa, larga, L)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        z = d / L; y = su - np.dot(su, z) * z; y /= np.linalg.norm(y); x = np.cross(y, z)
        from mathutils import Matrix
        o.rotation_mode = "QUATERNION"; o.rotation_quaternion = Matrix([list(x), list(y), list(z)]).transposed().to_quaternion(); return materia(o, col, lineare=lineare)
    def sasso(p, r, col, sch=(1, 1, 0.6)):
        bpy.ops.mesh.primitive_ico_sphere_add(radius=r, subdivisions=2, location=tuple(p)); o = bpy.context.active_object; o.scale = sch
        for v in o.data.vertices: v.co *= float(1 + rr.normal(0, 0.12))         # sasso irregolare, non un poliedro
        o.rotation_euler = tuple(rr.uniform(0, 3, 3)); o.data.shade_smooth(); return materia(o, col)

    def con_trama(o, tipo_s):
        """Toglie la tinta piatta e mette la trama ripetuta in metri (mattoni o pietra) con UV a cubo."""
        bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
        if o.rotation_mode == "QUATERNION" or any(abs(v) > 0 for v in o.rotation_euler): bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
        bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.cube_project(cube_size=1.0); bpy.ops.object.mode_set(mode="OBJECT")
        o.data.materials.clear(); o.data.materials.append(mat_tiled(tipo_s)); return o
    def smussa(o, w):
        m_ = o.modifiers.new("smusso", "BEVEL"); m_.width = w; m_.segments = 2; return o
    def pietra_vera(p, r, seme):
        """Sasso da zavorra come nelle foto dei tetti alpini a scandole: ciottolo di campo appiattito, spigoli consumati,
        grigio scuro dal tempo con licheni crostosi (giallo-grigi e bianchi) sul lato in alto, terra e muschio sotto."""
        from mathutils import noise, Vector as Vc
        bpy.ops.mesh.primitive_ico_sphere_add(radius=1.0, subdivisions=4, location=(0, 0, 0)); o = bpy.context.active_object
        rg_ = np.random.default_rng(seme); sx, sy, sz = rg_.uniform(0.9, 1.3), rg_.uniform(0.7, 1.0), rg_.uniform(0.45, 0.65)
        off = Vc(tuple(rg_.uniform(-50, 50, 3)))
        for v in o.data.vertices:
            d = v.co.normalized(); f = 1 + 0.22 * noise.fractal(d * 1.3 + off, 0.6, 2.2, 4) + 0.04 * noise.noise(d * 7 + off)
            q = d * f; q.z = q.z if q.z > -0.25 else -0.25 + (q.z + 0.25) * 0.25          # piatto sotto: posa sul manto
            v.co = Vc((q.x * sx * r, q.y * sy * r, q.z * sz * r))
        me = o.data; uvl = me.uv_layers.new(name="UV")
        for lp in me.loops:
            c = me.vertices[lp.vertex_index].co; uvl.data[lp.index].uv = (0.5 + math.atan2(c.y, c.x) / (2 * math.pi), 0.5 + 0.5 * c.z / (sz * r * 1.3))
        if "pz" not in ATL:
            sh = (256, 256); g = TE.frattale(sh, 20, SEME + 610, 5); g2 = TE.frattale(sh, 6, SEME + 611, 3)
            base = np.mean([lin(t) for t in PI["tinte"]], 0) * 0.55 + lin([0.3, 0.3, 0.29]) * 0.45
            c = base * (0.8 + 0.25 * g)[..., None] * (0.9 + 0.1 * g2)[..., None]
            V_ = np.linspace(0, 1, 256)[None, :] * np.ones(sh)
            l1 = smooth(0.55, 0.7, TE.frattale(sh, 9, SEME + 612, 3)) * smooth(0.35, 0.6, V_); l2 = smooth(0.62, 0.75, TE.frattale(sh, 7, SEME + 613, 3)) * smooth(0.4, 0.7, V_)
            c = c * (1 - 0.7 * l1[..., None]) + lin([0.62, 0.55, 0.3]) * 0.7 * l1[..., None]
            c = c * (1 - 0.6 * l2[..., None]) + lin([0.72, 0.72, 0.68]) * 0.6 * l2[..., None]
            sotto = smooth(0.35, 0.15, V_); c = c * (1 - 0.5 * sotto[..., None]) + lin([0.16, 0.2, 0.08]) * 0.5 * sotto[..., None]
            gu, gv = np.gradient(gaussian_filter(g, 1.0)); nn = np.stack([-gu * 3, -gv * 3, np.ones_like(gu)], -1); nn /= np.linalg.norm(nn, axis=-1, keepdims=True)
            srgb_ = np.where(c <= 0.0031308, c * 12.92, 1.055 * np.clip(c, 0, 1) ** (1 / 2.4) - 0.055)
            ATL["pz"] = (immagine("zavorra_c", srgb_, True), immagine("zavorra_n", nn * 0.5 + 0.5, False))
        m = bpy.data.materials.new("zavorra"); m.use_nodes = True; nt = m.node_tree; pb = nt.nodes["Principled BSDF"]; pb.inputs["Roughness"].default_value = 0.92
        tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = ATL["pz"][0]; nt.links.new(tx.outputs["Color"], pb.inputs["Base Color"])
        tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = ATL["pz"][1]; nm_ = nt.nodes.new("ShaderNodeNormalMap"); nm_.uv_map = "UV"
        nt.links.new(tn.outputs["Color"], nm_.inputs["Color"]); nt.links.new(nm_.outputs["Normal"], pb.inputs["Normal"])
        me.materials.append(m); o.location = tuple(p); o.rotation_euler = (0, 0, float(rg_.uniform(0, 6.3))); me.shade_smooth(); TUTTO.append(o); return o

    COL_COLMO = (T_MANTO[1] if len(T_MANTO) > 1 else T_MANTO[0]) * 0.85 * F_TINTA
    if "neve" in sup: COL_COLMO = COL_COLMO * 0.3 + lin([0.9, 0.92, 0.95]) * 0.7
    def colmo_a_pezzi(a, b, dd, su, lat, L, raggio, displuvio, colmo_):
        """Colmo vero a pezzi: coppi di colmo sovrapposti su un letto di malta (coppi, tegole, ardesia), o lastre a cavallo
        sovrapposte lungo il colmo (lastre di pietra, ardesia con colmo di lastre). Stessa trama dell'atlante del manto."""
        img_c, img_n, celle = atlante_di(); rg_ = np.random.default_rng(SEME + int(abs(a[0] * 100 + b[1] * 10)))
        VV, FF, UU = [], [], []; nv = 0
        def metti(V, F, UV, lato, frame):
            nonlocal nv
            c0, e_a, e_b, e_h = frame; W = c0[None] + V[:, :1] * e_a[None] + V[:, 1:2] * e_b[None] + V[:, 2:3] * e_h[None]
            cel = celle["normale"][int(rg_.integers(len(celle["normale"])))]; ox, oy, cw, ch = celle["rett"][cel]
            uv = np.stack([ox + np.clip(UV[..., 0], 0, 1) * cw, oy + np.clip(UV[..., 1], 0, 1) * ch], -1)
            if lato is not None:
                lx, ly, lw, lh = celle["rett"][celle["lato"]]; uv[lato] = np.stack([lx + np.clip(UV[lato][..., 0], 0, 1) * lw, ly + np.clip(UV[lato][..., 1], 0, 1) * lh], -1)
            VV.append(W); FF.append(F + nv); UU.append(uv); nv += len(W)
        if copertura in ("coppi", "tegole_piane") or (copertura == "ardesia" and colmo_ != "zolle_o_lastre"):
            # letto di malta sotto i coppi di colmo, che si vede ai fianchi (irregolare)
            asta(a - dd * 0.02 - su * raggio * 0.35, b + dd * 0.02 - su * raggio * 0.35, raggio * 0.75, [0.62, 0.6, 0.55], v=8)
            Lc = 0.42; passo = Lc - 0.08; n_ = max(1, int(math.ceil((L + 0.05) / passo)))
            for k in range(n_):
                sd = SEME * 13 + k + (500 if displuvio else 0); r1 = 0.125 * rg_.uniform(0.95, 1.05); r2 = 0.105 * rg_.uniform(0.95, 1.05)
                V, F, UV, lato = TE.coppo(r1, r2, Lc, 0.017, sd, True, lambda x, y: 0 * x, na=11, nb=6)
                c0 = a + dd * (k * passo - 0.03) - su * raggio * 0.25 + lat * rg_.normal(0, 0.004)
                metti(V, F, UV, lato, (c0, lat, dd, su))
            if colmo_ == "cresta_decorata" and not displuvio:
                for k in range(n_):
                    bpy.ops.mesh.primitive_cone_add(radius1=0.06, radius2=0.012, depth=0.2, vertices=8, location=tuple(a + dd * (k * passo + 0.15) + su * (raggio * 0.25 + 0.2)))
                    materia(bpy.context.active_object, T_MANTO[0] * F_TINTA, lineare=True)
        else:
            # lastre a cavallo: per ogni tratto due lastre appoggiate alle due falde, sovrapposte a scaglie lungo il colmo
            ang = A if not displuvio else A * 0.75; passo = 0.32 if copertura == "lastre_di_pietra" else 0.2
            n_ = max(1, int(math.ceil(L / passo)))
            for k in range(n_):
                for s_ in (-1, 1):
                    sd = SEME * 17 + k * 2 + (s_ > 0) + (900 if displuvio else 0)
                    tipo_ = copertura if copertura in TE.TIPI else "lastre_di_pietra"
                    w_ = passo * rg_.uniform(1.15, 1.6); Ld = (0.32 if copertura == "lastre_di_pietra" else 0.22) * rg_.uniform(0.85, 1.2); th_ = TE.TIPI[tipo_]["spess"][0] * rg_.uniform(1.0, 1.6)
                    V, F, UV, lato = TE.pezzo_piatto(tipo_, w_, Ld, th_, sd, lambda x, y: 0.012 * np.clip(1 - y / 0.3, 0, 1) * 0 + 0 * x)
                    giu = math.cos(ang) * lat * s_ - math.sin(ang) * su; nrm = math.sin(ang) * lat * s_ + math.cos(ang) * su
                    # la testa (b=0) sta in basso sulla falda, la coda sale al colmo e passa sotto la lastra dell'altro lato
                    c0 = a + dd * (k * passo + passo / 2) + su * (raggio * 0.3 + (0.012 if s_ > 0 else 0)) + giu * (Ld - 0.03 * (s_ < 0))
                    rj = rg_.normal(0, 0.06); ea = dd * math.cos(rj) - giu * math.sin(rj); eb = -giu * math.cos(rj) - dd * math.sin(rj)
                    c0 = c0 + dd * rg_.normal(0, 0.03) + nrm * abs(rg_.normal(0, 0.006))
                    metti(V, F, UV, lato, (c0, ea, eb, nrm))
        if VV:
            maglia_tri("colmo_pezzi", np.concatenate(VV), np.concatenate(FF), np.concatenate(UU), img_c, img_n, 0.75)

    def colmo_paglia(a, b, dd, su, lat, L, raggio, punte):
        """Colmo di paglia come nei tetti veri (foto di colmi «block cut»): un cordolo pieno a sezione arrotondata e piatta in
        cima, con la paglia che scavalca il colmo (steli di traverso), il bordo basso tagliato netto (dritto o a punte e
        festoni nella cresta decorata), fermato da due-tre bacchette lungo il colmo e da tralci incrociati a rombi."""
        R = raggio * 1.05; hw = R * 1.3; na = max(8, int(L / (0.045 if TE.LEGGERO else 0.02))); nc = 32 if TE.LEGGERO else 48
        l_ = np.linspace(0, L, na); p_ = np.linspace(-1, 1, nc)
        P_, L_ = np.meshgrid(p_, l_, indexing="ij")
        scen = R * 0.55 + hw * math.tan(A) + (0.12 * (1 - np.abs(((L_ / 0.32) % 1) * 2 - 1)) if punte else 0.03 * np.sin(L_ * 7.3) * 0)  # quanto scende sui lati
        y = R * 0.95 * (1 - np.abs(P_) ** 2.6) ** 0.6 - smooth(0.7, 0.96, np.abs(P_)) * (scen - 0.08) - smooth(0.96, 1.0, np.abs(P_)) * 0.1   # taglio netto in fondo
        y = y + 0.015 * np.sin(L_ * 2.1 + 1.3) + 0.01 * np.sin(L_ * 5.7)                   # il cordolo non è un tubo perfetto
        x = np.clip(P_ / 0.96, -1, 1) * hw
        Pw = a[None, None] + L_[..., None] * dd + x[..., None] * lat + y[..., None] * su
        # immagine: steli di traverso (lungo p), tinta del colmo, teste del taglio sul bordo basso
        lung_arc = np.concatenate([[0], np.cumsum(np.hypot(np.diff(x[:, 0]), np.diff(y[:, 0])))])
        px_m = 0.004; nu, nv = max(8, int(lung_arc[-1] / px_m)), max(8, int(L / px_m))
        if "steli_colmo" not in ATL: ATL["steli_colmo"] = TE.steli_tile(int(0.5 / px_m), 0.5, SEME + 960, "paglia")
        tc, th, tg = ATL["steli_colmo"]; pxt = tc.shape[0]
        A_, B_ = np.meshgrid(np.arange(nu) * px_m, np.arange(nv) * px_m, indexing="ij")
        molt = tc[(B_ / 0.5 * pxt).astype(int) % pxt, (A_ / 0.5 * pxt).astype(int) % pxt]       # steli lungo l'arco
        qq = th[(B_ / 0.5 * pxt).astype(int) % pxt, (A_ / 0.5 * pxt).astype(int) % pxt]
        mz = ((np.floor(B_ / 0.3) * 7) % 5) / 5.0
        col = COL_COLMO[None, None] * np.clip(1 + 1.3 * (molt[..., None] - 1), 0.3, 2) * (0.93 + 0.12 * mz)[..., None]
        bordo = smooth(0.06, 0.0, np.minimum(A_, lung_arc[-1] - A_)); col = col * (1 - 0.4 * bordo)[..., None]
        gu, gv = np.gradient(gaussian_filter(qq, 0.7)); nn = np.stack([-gu * 2.5, -gv * 2.5, np.ones_like(gu)], -1); nn /= np.linalg.norm(nn, axis=-1, keepdims=True)
        srgb_ = np.where(col <= 0.0031308, col * 12.92, 1.055 * np.clip(col, 0, 1) ** (1 / 2.4) - 0.055)
        ic = immagine("colmo_c%d" % len(TUTTO), srgb_, True); inn = immagine("colmo_n%d" % len(TUTTO), nn * 0.5 + 0.5, False)
        idx = np.arange(nc * na).reshape(nc, na)
        q = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
        F = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
        uvv = np.stack([np.repeat(lung_arc / lung_arc[-1], na), np.tile(l_ / L, nc)], -1)
        maglia_tri("colmo_paglia", Pw.reshape(-1, 3), F, uvv[F], ic, inn, 0.9)
        # steli sciolti anche sul colmo, di traverso (scavalcano il colmo come la paglia vera)
        if "sc" in ATL or True:
            if "sc" not in ATL:
                srgb2 = lambda c: np.where(c <= 0.0031308, c * 12.92, 1.055 * np.clip(c, 0, 1) ** (1 / 2.4) - 0.055)
                ATL["sc"] = immagine_rgba("steli_c", TE.atlante_steli([srgb2(np.asarray(t) * F_TINTA * (1 - GRIGIO_TINTA) + np.mean(t) * GRIGIO_TINTA * F_TINTA) for t in T_MANTO], tipo=copertura, seme=SEME + 950))
            rg_ = np.random.default_rng(SEME + 970); m_ = int(L * 2 * hw * (60 if TE.LEGGERO else 150))
            lc = rg_.uniform(0.05, L - 0.05, m_); pc = rg_.uniform(-0.85, 0.85, m_); Lc = rg_.uniform(0.12, 0.28, m_) / hw; Wc = rg_.uniform(0.03, 0.06, m_)
            ac = rg_.normal(0, 0.08, m_); al = rg_.uniform(0.004, 0.018, m_); cel = rg_.integers(0, 8, m_)
            X6 = np.array([0, 0, 0.5, 0.5, 1, 1.0]); Y6 = np.array([-0.5, 0.5, -0.5, 0.5, -0.5, 0.5])
            dirp = np.where(pc > 0, 1, -1)                                  # il capo tagliato verso il basso del colmo
            pp = pc[:, None] + dirp[:, None] * (0.5 - X6[None]) * Lc[:, None]
            ll = lc[:, None] + Y6[None] * Wc[:, None] + ac[:, None] * (0.5 - X6[None]) * Lc[:, None] * hw
            fx = lambda p: np.clip(p / 0.96, -1, 1) * hw
            fy = lambda p, l: R * 0.95 * (1 - np.abs(p) ** 2.6) ** 0.6 - smooth(0.7, 0.96, np.abs(p)) * (R * 0.55 + hw * math.tan(A) - 0.08) + 0.015 * np.sin(l * 2.1 + 1.3) + 0.01 * np.sin(l * 5.7)
            pp = np.clip(pp, -0.95, 0.95)
            off = al[:, None] * X6[None] ** 1.5 + 0.004
            Vc_ = a[None, None] + ll[..., None] * dd + fx(pp)[..., None] * lat + (fy(pp, ll) + off)[..., None] * su
            ox, oy = (cel % 2) * 0.5, (cel // 2) * 0.125
            UVc = np.stack([ox[:, None] + X6[None] * 0.49 + 0.005, oy[:, None] + (Y6[None] + 0.5) * 0.12 + 0.0025], -1).reshape(-1, 2)
            q6 = np.array([[0, 2, 3], [0, 3, 1], [2, 4, 5], [2, 5, 3]]); F6 = (q6[None] + 6 * np.arange(m_)[:, None, None]).reshape(-1, 3)
            carte("carte_steli_colmo%d" % len(TUTTO), Vc_.reshape(-1, 3), F6, UVc[F6], ATL["sc"], 0.9)
        # bacchette lungo il colmo e tralci a rombi fra le due più basse di ogni lato
        for sgn in (-1, 1):
            for pp in (0.35, 0.62):
                k_ = int(pp * (nc - 1) * (sgn > 0) + (1 - pp) * (nc - 1) * (sgn < 0))
                yy = y[k_, :].mean() + 0.012; xx = x[k_, 0]
                asta(a + lat * xx + su * yy, b + lat * xx + su * yy, 0.009, [0.42, 0.36, 0.28], v=6)
            k1 = int(0.35 * (nc - 1)) if sgn > 0 else int(0.65 * (nc - 1)); k2 = int(0.62 * (nc - 1)) if sgn > 0 else int(0.38 * (nc - 1))
            p1 = lat * x[k1, 0] + su * (y[k1, :].mean() + 0.014); p2 = lat * x[k2, 0] + su * (y[k2, :].mean() + 0.014)
            passo = 0.22
            for kk in range(int(L / passo)):
                c0 = a + dd * (kk * passo)
                asta(c0 + p1, c0 + dd * passo + p2, 0.005, [0.42, 0.36, 0.28], v=5); asta(c0 + p2, c0 + dd * passo + p1, 0.005, [0.42, 0.36, 0.28], v=5)

    def rullo(a, b, raggio, displuvio=False):
        """Colmo o displuvio lungo il segmento a→b, secondo il tipo di colmo e la copertura."""
        a, b = np.array(a, float), np.array(b, float); d = b - a; L = np.linalg.norm(d); dd = d / L
        su = np.array([0, 0, 1.0]) - np.dot([0, 0, 1.0], dd) * dd; su /= np.linalg.norm(su)
        lat = np.cross(dd, su)
        colmo_ = colmo
        if displuvio and colmo == "cresta_decorata": colmo_ = "avvolto_di_paglia" if PAGLIA else ("coppi_di_colmo" if copertura in ("coppi", "tegole_piane", "ardesia") else "tavole")
        if ELEM and colmo_ in ("coppi_di_colmo", "zolle_o_lastre", "cresta_decorata") and copertura in ("coppi", "tegole_piane", "ardesia", "lastre_di_pietra"):
            colmo_a_pezzi(a, b, dd, su, lat, L, raggio, displuvio, colmo_); return
        if PAGLIA and colmo_ in ("avvolto_di_paglia", "tavole", "cresta_decorata"):
            colmo_paglia(a, b, dd, su, lat, L, raggio, colmo_ == "cresta_decorata")
        elif colmo_ in ("coppi_di_colmo", "cresta_decorata") and copertura in ("coppi", "tegole_piane", "ardesia"):
            n_ = max(1, int(L / 0.38))
            for k in range(n_):
                c0 = a + dd * (k * L / n_); c1 = a + dd * ((k + 1) * L / n_ + 0.03)
                asta(c0, c1, raggio * (1.0 + 0.04 * (k % 2)), T_MANTO[k % len(T_MANTO)] * 0.9 * F_TINTA, v=10, lineare=True)
                if colmo_ == "cresta_decorata":
                    bpy.ops.mesh.primitive_cone_add(radius1=0.06, radius2=0.01, depth=0.22, vertices=6, location=tuple(c0 + su * (raggio + 0.1)))
                    materia(bpy.context.active_object, T_MANTO[0] * F_TINTA, lineare=True)
        elif colmo_ in ("tavole", "cresta_decorata"):
            for s in (-1, 1): lastrina(a + su * raggio * 0.6, b + su * raggio * 0.6, 0.22, 0.03, LG["colori"]["base"], -su * 0.6 + lat * s)
            if colmo_ == "cresta_decorata":
                for k in range(int(L / 0.25)): asta(a + dd * (0.1 + k * 0.25) + su * raggio * 0.6, a + dd * (0.1 + k * 0.25) + su * (raggio * 0.6 + 0.16), 0.018, LG["colori"]["base"], v=6)
        else:                                                              # zolle o lastre (o striscia di piombo)
            if copertura == "zolle_erbose": asta(a, b, raggio * 1.1, lin([0.3, 0.42, 0.16]) * (0.9 if "neve" not in sup else 2.6), v=10, lineare=True)
            elif copertura == "piombo_o_rame": asta(a, b, raggio * 0.6, T_MANTO[0], v=12, lineare=True)
            else:
                n_ = max(1, int(L / 0.5))
                for k in range(n_):
                    c0 = a + dd * (k * L / n_); c1 = a + dd * ((k + 1) * L / n_)
                    for s in (-1, 1): lastrina(c0 + su * raggio * 0.5, c1 + su * raggio * 0.5, 0.3, 0.05, PI["tinte"][k % len(PI["tinte"])] if copertura != "ardesia" else [0.3, 0.32, 0.36], -su * 0.5 + lat * s)

    # ---- il corpo e le falde per forma
    so_h = SPG * math.cos(A); so_z = SPG * math.sin(A)            # sporto di gronda in pianta e in quota
    T0 = LY / 2 + so_h; ZR = HW + (LY / 2) * TA                   # corsa della falda e quota del colmo (piano del manto)
    RAG = max(SPESS * math.sin(A) + 0.06, 0.1) if colmo != "avvolto_di_paglia" else SPESS * math.sin(A) + 0.12
    xs = LX / 2; COLMI = []; GRONDA_FRONTE = None; TIMPANI = []          # timpani: (x del timpano, verso fuori ±1, z dell'imposta)
    if forma in ("capanna", "capanna_bassa_fino_a_terra", "capanna_con_ali_incrociate"):
        for s in (-1, 1):
            falda("falda_davanti" if s < 0 else "falda_dietro", (0, s * T0, HW - so_z), (1 if s < 0 else -1, 0, 0), (0, -s, 0), T0,
                  (lambda t: -xs - SPT) if s < 0 else (lambda t: -xs - SPT), (lambda t: xs + SPT), lato_nord=s > 0)
        COLMI.append(((-xs - SPT, 0, ZR), (xs + SPT, 0, ZR)))
        for s in (-1, 1): parete(f"muro_{s}", (-xs, s * LY / 2), (xs, s * LY / 2), [(0, HW), (1, HW)])
        for s in (-1, 1): parete(f"timpano_{s}", (s * xs, -LY / 2), (s * xs, LY / 2), [(0, HW), (0.5, ZR), (1, HW)]); TIMPANI.append((s * xs, s, HW))
        if forma == "capanna_con_ali_incrociate":
            AL = float(rm.uniform(*CP["ala_larga"])); AS = float(rm.uniform(*CP["ala_sporge"])); yf = -LY / 2 - AS
            T1 = AL / 2 + so_h; ZR1 = HW + (AL / 2) * TA
            for s in (-1, 1):
                falda("ala_" + ("sx" if s < 0 else "dx"), (s * T1, 0, HW - so_z), (0, -1 if s < 0 else 1, 0), (-s, 0, 0), T1,
                      (lambda t: -0.0) if s < 0 else (lambda t: -(-yf + SPT)), (lambda t: -yf + SPT) if s < 0 else (lambda t: 0.0), liberi=("gronda", "dx") if s < 0 else ("gronda", "sx"), du_i=0.014)
            COLMI.append(((0, yf - SPT, ZR1), (0, -LY / 2 + (ZR - ZR1) / TA * 0 - (ZR - ZR1) / TA, ZR1)))
            for s in (-1, 1): parete(f"ala_muro_{s}", (s * AL / 2, yf), (s * AL / 2, -LY / 2), [(0, HW), (1, HW)])
            parete("ala_timpano", (-AL / 2, yf), (AL / 2, yf), [(0, HW), (0.5, ZR1), (1, HW)]); TIMPANI.append(("ala", yf, HW, AL, ZR1))
        GRONDA_FRONTE = -T0
    elif forma == "una_falda":
        T1 = LY + 2 * so_h; ZB = HW + LY * TA
        falda("falda", (0, -LY / 2 - so_h, HW - so_z), (1, 0, 0), (0, 1, 0), T1, lambda t: -xs - SPT, lambda t: xs + SPT, liberi=("gronda", "sx", "dx", "colmo"))
        parete("muro_davanti", (-xs, -LY / 2), (xs, -LY / 2), [(0, HW), (1, HW)]); parete("muro_dietro", (-xs, LY / 2), (xs, LY / 2), [(0, ZB), (1, ZB)])
        for s in (-1, 1): parete(f"fianco_{s}", (s * xs, -LY / 2), (s * xs, LY / 2), [(0, HW), (1, ZB)]); TIMPANI.append((s * xs, s, HW, "una"))
        COLMI.append(((-xs - SPT, LY / 2 + so_h * 0.2, ZB + so_z * 0.2), (xs + SPT, LY / 2 + so_h * 0.2, ZB + so_z * 0.2)))
        GRONDA_FRONTE = -LY / 2 - so_h; ZR = ZB
    elif forma in ("padiglione", "mezzo_padiglione"):
        f1 = 0.0 if forma == "padiglione" else float(rm.uniform(0.45, 0.65))       # frazione della corsa sotto il displuvio
        Th = T0 * (1 - f1)                                                          # corsa della falda di testa
        xb = xs + (so_h if forma == "padiglione" else SPT * 0.3); xr = xb - Th
        t1 = T0 * f1
        def xr_f(t): return np.where(np.asarray(t) <= t1, xb + (0 if forma == "padiglione" else SPT * 0.7), xb - (np.asarray(t) - t1)) if forma != "padiglione" else xb - np.asarray(t)
        for s in (-1, 1):
            falda("falda_davanti" if s < 0 else "falda_dietro", (0, s * T0, HW - so_z), (1 if s < 0 else -1, 0, 0), (0, -s, 0), T0,
                  lambda t: -xr_f(t), lambda t: xr_f(t), liberi=("gronda",) if forma == "padiglione" else ("gronda",), lato_nord=s > 0)
        z1 = HW - so_z + (t1 * TA)
        for s in (-1, 1):
            yy = T0 - t1
            O = (s * (xb + (0 if forma == "padiglione" else SPT * 0.0)), 0, z1 if forma != "padiglione" else HW - so_z)
            falda("testa_" + ("sx" if s < 0 else "dx"), O, (0, 1 if s > 0 else -1, 0), (-s, 0, 0), Th, (lambda t, yy=yy: -yy * (1 - t / Th)), (lambda t, yy=yy: yy * (1 - t / Th)), liberi=("gronda",), du_i=0.014)
        COLMI.append(((-xr, 0, ZR), (xr, 0, ZR)))
        for s in (-1, 1):
            for sy in (-1, 1): COLMI.append(((s * xb, sy * (T0 - t1), z1 if forma != "padiglione" else HW - so_z), (s * xr, 0, ZR)))
        for s in (-1, 1): parete(f"muro_{s}", (-xs, s * LY / 2), (xs, s * LY / 2), [(0, HW), (1, HW)])
        if forma == "padiglione":
            for s in (-1, 1): parete(f"testata_{s}", (s * xs, -LY / 2), (s * xs, LY / 2), [(0, HW), (1, HW)])
        else:
            zt = HW + (LY / 2 - (T0 - t1 - so_h * 0)) * TA if t1 > so_h else HW
            yy = max(T0 - t1, 0.05)
            for s in (-1, 1): parete(f"timpano_{s}", (s * xs, -LY / 2), (s * xs, LY / 2), [(0, HW), ((LY / 2 - yy) / LY, z1), ((LY / 2 + yy) / LY, z1), (1, HW)]); TIMPANI.append((s * xs, s, HW, "mezzo", yy, z1))
        GRONDA_FRONTE = -T0
    elif forma in PIR:
        W = LX / 2; T1 = W + so_h; ZR = HW + W * TA
        for k, (eu, eh, O) in enumerate([((1, 0, 0), (0, 1, 0), (0, -T1, HW - so_z)), ((0, 1, 0), (-1, 0, 0), (T1, 0, HW - so_z)),
                                         ((-1, 0, 0), (0, -1, 0), (0, T1, HW - so_z)), ((0, -1, 0), (1, 0, 0), (-T1, 0, HW - so_z))]):
            falda(f"falda_{k}", O, eu, eh, T1, lambda t: -(T1 - t), lambda t: T1 - t, liberi=("gronda",), lato_nord=k == 2)
        for sx_, sy_ in ((-1, -1), (1, -1), (1, 1), (-1, 1)): COLMI.append(((sx_ * T1, sy_ * T1, HW - so_z), (0, 0, ZR)))
        for a_, b_ in (((-W, -W), (W, -W)), ((W, -W), (W, W)), ((W, W), (-W, W)), ((-W, W), (-W, -W))): parete("torre", a_, b_, [(0, HW), (1, HW)])
        GRONDA_FRONTE = -T1; LY = LX
    elif forma in TONDO:
        # cono su pianta tonda (raggio LX/2) o semicono sopra un'abside (raggio LX, mezzo cerchio verso x>0, lato piatto a x=0):
        # una falda sola avvolta, u = arco misurato alla quota t, così lastre e tegole restano larghe uguali e i corsi si accorciano
        Rr = LX / 2 if forma == "cono" else LX; T1 = Rr + so_h; ZR = HW + Rr * TA; z0 = HW - so_z
        mezzo = forma == "semicono"; fi_max = math.pi / 2 if mezzo else math.pi
        def rho(t): return np.maximum(T1 - np.asarray(t, float), 0.015)
        def mappa_cono(U_, t_, h_):
            U_, t_, h_ = np.asarray(U_, float), np.asarray(t_, float), np.asarray(h_, float)
            r_ = rho(t_); fi = np.clip(U_ / r_, -fi_max, fi_max) + (0.0 if mezzo else -math.pi / 2)
            rad = np.stack([np.cos(fi), np.sin(fi), 0 * fi], -1); nn = math.sin(A) * rad + math.cos(A) * np.array([0, 0, 1.0])
            return r_[..., None] * rad + (z0 + t_ * TA)[..., None] * np.array([0, 0, 1.0]) + h_[..., None] * nn
        RHO_CONO.append(rho)
        falda("falda_cono", (0, 0, 0), (1, 0, 0), (0, 1, 0), T1 - 0.015, lambda t: -fi_max * rho(t), lambda t: fi_max * rho(t),
              liberi=("gronda",) + (("sx", "dx") if mezzo else ()), du_i=0.014, du_m=0.05, mappa=mappa_cono)
        nseg = 48
        if not SOLO and muro_tipo == "pietra_locale":
            # torre: una sola immagine per tutto il giro (niente tassello che si ripete), conci a filari, giunti stretti con
            # malta sporca, ombre dei conci dipinte e piede più scuro (umido di risalita)
            Lu = 2 * Rr * math.sin(math.pi / nseg) * nseg * (0.5 if mezzo else 1.0) + 0.01; du_t = 0.005
            dep_t, col_t = faccia(Lu, HW, SEME + 1234, {"concio_h": 0.24, "concio_w_su_h": 1.7, "giunto_su_h": 0.045, "rilievo_su_h": 0.12, "pietra": dict(PI, malta=list(np.array(PI["malta"]) * 0.55 + np.mean(PI["tinte"], 0) * 0.45))}, du=du_t, corsi="filari")[2:]
            d_ = (dep_t - dep_t.min()) / max(float(np.ptp(dep_t)), 1e-6); gu_, gv_ = np.gradient(gaussian_filter(dep_t, 1.0))
            col_t = col_t * (0.6 + 0.4 * d_ ** 0.7)[..., None] * np.clip(1 + 40 * (gv_ - gu_) / max(float(np.ptp(dep_t)), 1e-6) * du_t, 0.8, 1.2)[..., None]
            Vz = np.linspace(0, HW, col_t.shape[1])[None, :]; col_t = col_t * (0.7 + 0.3 * smooth(0.0, 0.8, Vz))[..., None]
            nn_t = np.stack([-gu_ / du_t, -gv_ / du_t, np.ones_like(gu_)], -1); nn_t /= np.linalg.norm(nn_t, axis=-1, keepdims=True)
            srgb_t = np.where(col_t <= 0.0031308, col_t * 12.92, 1.055 * np.clip(col_t, 0, 1) ** (1 / 2.4) - 0.055)
            mt = bpy.data.materials.new("torre_muro"); mt.use_nodes = True; ntt = mt.node_tree; pbt = ntt.nodes["Principled BSDF"]; pbt.inputs["Roughness"].default_value = 0.9
            mp = ntt.nodes.new("ShaderNodeMapping"); tcn = ntt.nodes.new("ShaderNodeTexCoord"); mp.inputs["Scale"].default_value = (1 / Lu, 1 / HW, 1)
            ntt.links.new(tcn.outputs["UV"], mp.inputs["Vector"])
            txt = ntt.nodes.new("ShaderNodeTexImage"); txt.image = immagine("torre_c", srgb_t, True); ntt.links.new(mp.outputs["Vector"], txt.inputs["Vector"]); ntt.links.new(txt.outputs["Color"], pbt.inputs["Base Color"])
            txn = ntt.nodes.new("ShaderNodeTexImage"); txn.image = immagine("torre_n", nn_t * 0.5 + 0.5, False); ntt.links.new(mp.outputs["Vector"], txn.inputs["Vector"])
            nmt = ntt.nodes.new("ShaderNodeNormalMap"); ntt.links.new(txn.outputs["Color"], nmt.inputs["Color"]); ntt.links.new(nmt.outputs["Normal"], pbt.inputs["Normal"])
            CACHE["torre"] = mt
        if not SOLO:
            for k in range(nseg if not mezzo else nseg // 2):
                f0 = -math.pi / 2 + 2 * math.pi * k / nseg if not mezzo else -math.pi / 2 + math.pi * k / (nseg // 2)
                f1 = f0 + (2 * math.pi / nseg if not mezzo else math.pi / (nseg // 2))
                parete(f"torre_{k}", (Rr * math.cos(f0), Rr * math.sin(f0)), (Rr * math.cos(f1), Rr * math.sin(f1)), [(0, HW), (1, HW)], tipo_s="torre" if "torre" in CACHE else None, u0=2 * Rr * math.sin((f1 - f0) / 2) * k)
        GRONDA_FRONTE = -T1; LY = LX if forma == "cono" else 2 * LX
    # colmi e displuvi
    for k_c, (a_, b_) in enumerate(COLMI):
        if forma == "una_falda":
            lastrina(a_, b_, 0.25, 0.04, LG["colori"]["base"], (0, -0.4, 1)) if colmo in ("tavole", "cresta_decorata") else rullo(np.array(a_) + (0, 0, SPESS * 0.6), np.array(b_) + (0, 0, SPESS * 0.6), RAG * 0.7)
        else: rullo(np.array(a_) + (0, 0, SPESS / math.cos(A)), np.array(b_) + (0, 0, SPESS / math.cos(A)), RAG, displuvio=(k_c > 0 and forma not in ("capanna_con_ali_incrociate",)) or forma in PIR)
    if forma in TORRE and not (forma == "semicono"):                       # pinnacolo in cima
        zc = ZR + SPESS / math.cos(A)
        if PAGLIA:                                                         # cappuccio di paglia legato in punta (la paglia non chiude a punta)
            rc = 0.32 + SPESS * 0.6
            bpy.ops.mesh.primitive_cone_add(radius1=rc, radius2=0.05, depth=0.75, vertices=24, location=(0, 0, zc - 0.12)); materia(bpy.context.active_object, COL_COLMO * 1.02, lineare=True)
            for zz, rr_ in ((zc - 0.3, rc * 0.75), (zc - 0.05, rc * 0.45)):
                bpy.ops.mesh.primitive_torus_add(major_radius=rr_, minor_radius=0.018, location=(0, 0, zz)); materia(bpy.context.active_object, LG["colori"]["base"])
        else:                                                              # cappello di piombo sulla punta e pinnacolo
            bpy.ops.mesh.primitive_cone_add(radius1=0.22, radius2=0.03, depth=0.45, vertices=16, location=(0, 0, zc - 0.05)); materia(bpy.context.active_object, [0.42, 0.44, 0.46], ruvido=0.45, metallo=0.6)
        asta((0, 0, zc), (0, 0, zc + 1.0), 0.03, [0.25, 0.25, 0.27], v=8); sasso((0, 0, zc + 0.35), 0.08, [0.55, 0.45, 0.2], sch=(1, 1, 1))

    # ---- bordo del timpano
    if bordo != "niente":
        for tp in TIMPANI:
            if tp[0] == "ala":
                _, yf, hw, al, zr1 = tp; bordi = [((-al / 2 - so_h, yf - SPT, hw - so_z), (0, yf - SPT, zr1)), ((al / 2 + so_h, yf - SPT, hw - so_z), (0, yf - SPT, zr1))]; fuori = np.array([0, -1.0, 0])
            elif len(tp) > 3 and tp[3] == "una":
                x_, s, hw = tp[:3]; bordi = [((x_ + s * SPT, -LY / 2 - so_h, hw - so_z), (x_ + s * SPT, LY / 2 + so_h, ZR + so_z))]; fuori = np.array([s, 0, 0.0])
            elif len(tp) > 3 and tp[3] == "mezzo":
                x_, s, hw, _, yy, z1 = tp; bordi = [((x_ + s * SPT * 0.6, -T0, hw - so_z), (x_ + s * SPT * 0.6, -yy, z1)), ((x_ + s * SPT * 0.6, T0, hw - so_z), (x_ + s * SPT * 0.6, yy, z1))]; fuori = np.array([s, 0, 0.0])
            else:
                x_, s, hw = tp; bordi = [((x_ + s * SPT, -T0, hw - so_z), (x_ + s * SPT, 0, ZR)), ((x_ + s * SPT, T0, hw - so_z), (x_ + s * SPT, 0, ZR))]; fuori = np.array([s, 0, 0.0])
            for a_, b_ in bordi:
                a_, b_ = np.array(a_), np.array(b_)
                if bordo == "muro_del_timpano_sopra_il_tetto":           # il muro sale sopra il manto e lo chiude, con la copertina in pietra
                    a2, b2 = a_ - fuori * SPT + fuori * 0.18, b_ - fuori * SPT + fuori * 0.18
                    o_ = lastrina(a2 + (0, 0, -0.3), b2 + (0, 0, -0.3), SPESS + 0.75, 0.36, PI["tinte"][0], (0, 0, 1))
                    con_trama(o_, "mattoni" if muro_tipo == "mattoni" else "pietra_locale")       # lo stesso muro della casa, non un blocco tinto
                    # copertina a lastre di pietra (40-60 cm, giunti di malta, spigoli consumati, ognuna col suo grigio)
                    d_ = b2 - a2; Ld = float(np.linalg.norm(d_)); k0 = 0.0; rk = np.random.default_rng(SEME + 41 + int(s * 3))
                    while k0 < Ld - 0.05:
                        lk = min(float(rk.uniform(0.4, 0.62)), Ld - k0); c0 = a2 + d_ * (k0 / Ld); c1 = a2 + d_ * ((k0 + lk - 0.012) / Ld)
                        tinta_k = np.array(PI["tinte"][int(rk.integers(len(PI["tinte"])))]) * float(rk.uniform(0.78, 0.95))
                        ok_ = lastrina(c0 + (0, 0, SPESS + 0.45), c1 + (0, 0, SPESS + 0.45), 0.07, 0.46, tinta_k, (0, 0, 1)); smussa(ok_, 0.012)
                        k0 += lk
                else:
                    lastrina(a_ + (0, 0, SPESS * 0.5), b_ + (0, 0, SPESS * 0.5), 0.26, 0.04, LG["colori"]["base"], (0, 0, -1))
                    if bordo == "tavola_intagliata":
                        d = b_ - a_; L = np.linalg.norm(d)
                        for k in range(int(L / 0.16)):
                            p = a_ + d * (k + 0.5) / int(L / 0.16) + (0, 0, SPESS * 0.5 - 0.3)
                            sasso(p, 0.045, LG["colori"]["base"], sch=(0.4, 1, 1))
            if bordo == "teste_di_cavallo_o_corna_incrociate" and len(bordi) == 2:
                cima = np.array(bordi[0][1]) + (0, 0, SPESS * 0.5)
                for k, (a_, b_) in enumerate(bordi):
                    d = np.array(b_) - np.array(a_); d = d / np.linalg.norm(d); e = cima + d * 0.7
                    lastrina(cima - d * 0.1, e, 0.2, 0.05, LG["colori"]["base"], (0, 0, 1))
                    sasso(e + d * 0.06 + np.array([0, 0, 0.12]), 0.12, [k_ * 0.85 for k_ in LG["colori"]["base"]], sch=(0.4, 1.4, 0.8))

    # ---- sul tetto
    RIG_SUL = []
    if "comignolo" in sul and forma not in TORRE:
        xc = float(rr.uniform(0.15, 0.3)) * LX * (1 if rr.random() < 0.5 else -1); yc = 0.35 if forma != "una_falda" else LY / 2 - 0.6
        zt = (ZR if forma != "una_falda" else HW + (yc + LY / 2) * TA) + 0.9
        tipo_c = "mattoni" if muro_tipo == "mattoni" else "pietra_locale"
        corpo(0.6, 0.55, zt - HW + 0.5, (xc, yc, (zt + HW - 0.5) / 2), tipo_c); corpo(0.78, 0.72, 0.08, (xc, yc, zt + 0.04), "pietra_locale")
        for s in (-1, 1): corpo(0.12, 0.55, 0.22, (xc + s * 0.24, yc, zt + 0.19), tipo_c)
        corpo(0.7, 0.62, 0.05, (xc, yc, zt + 0.33), "pietra_locale")
    if "abbaino" in sul and forma not in TORRE + ("una_falda",):
        xa = float(rr.uniform(-0.25, 0.25)) * LX; ya = -LY / 2 + 0.25; wa, ha = 1.1, 1.0
        parete("abbaino", (xa - wa / 2, ya), (xa + wa / 2, ya), [(0, HW + ha), (0.5, HW + ha + wa / 2 * 0.9), (1, HW + ha)], tipo_s="legno" if muro_tipo == "intonaco" else muro_tipo)
        for s in (-1, 1): parete(f"abbaino_f{s}", (xa + s * wa / 2, ya), (xa + s * wa / 2, ya + ha / TA + 0.2), [(0, HW + ha), (1, HW + ha)], tipo_s="legno" if muro_tipo == "intonaco" else muro_tipo)
        bpy.ops.mesh.primitive_plane_add(size=1, location=(xa, ya - 0.01, HW + 0.5 * ha + 0.25)); o = bpy.context.active_object; o.scale = (0.5, 1, 0.5); o.rotation_euler = (math.pi / 2, 0, 0); materia(o, [0.04, 0.035, 0.03])
        Ta = wa / 2 + 0.12; La = ha / TA + 0.5
        for s in (-1, 1):
            falda("abbaino_" + ("sx" if s < 0 else "dx"), (xa + s * Ta, ya - 0.15, HW + ha - 0.12 * math.tan(math.radians(42))), (0, 1, 0), (-s, 0, 0), Ta,
                  lambda t: 0.0, lambda t: La, liberi=("gronda", "sx"), du_i=0.012, du_m=0.04, spess=min(SPESS, 0.12))
    if "foro_o_lanterna_del_fumo" in sul:
        xl = 0.0 if forma in TORRE else float(rr.uniform(-0.2, 0.2)) * LX
        zl = ZR + (SPESS / math.cos(A)) + RAG * 0.9
        if forma in TORRE: zl = ZR - 0.4
        bpy.ops.mesh.primitive_cube_add(size=1, location=(xl, 0, zl + 0.1)); o = bpy.context.active_object; o.scale = (0.78, 0.48, 0.42); materia(o, [0.03, 0.025, 0.02])   # il buio dell'apertura
        for s in (-1, 1):
            for sx_ in (-1, 1): asta((xl + sx_ * 0.4, s * 0.25, zl - 0.15), (xl + sx_ * 0.4, s * 0.25, zl + 0.5), 0.025, LG["colori"]["base"], v=8)
        # tettuccio a tavole sovrapposte (come le lanterne del fumo dei fienili e delle case a paglia): tavole di legno vere,
        # annerite dal fumo verso il basso, con la fessura di colmo aperta per il fumo
        for s in (-1, 1):
            for k_ in range(4):
                yk = s * (0.06 + k_ * 0.12); zk = zl + 0.6 - k_ * 0.12 * 0.75
                o_ = corpo(1.05 + 0.02 * k_, 0.17, 0.022, (xl, yk, zk), "legno"); o_.rotation_euler = (-s * math.radians(37), 0, 0)
    if "pietre_di_zavorra" in sul:
        for s in ((-1, 1) if forma != "una_falda" else (-1,)):
            for r_ in (0.25, 0.55, 0.8):
                for k in range(int(LX / 0.9)):
                    tt = r_ * T0 if forma != "una_falda" else r_ * (LY + 2 * so_h); y_ = (s * (T0 - tt)) if forma != "una_falda" else (-LY / 2 - so_h + tt)
                    z_ = (HW - so_z + tt * TA if forma != "una_falda" else HW - so_z + tt * TA) + SPESS / math.cos(A) + 0.06
                    pietra_vera((-LX / 2 + 0.4 + k * 0.9 + rr.normal(0, 0.1), y_, z_ - 0.03), float(rr.uniform(0.1, 0.17)), SEME * 100 + k * 7 + int(r_ * 10))
                if r_ == 0.25 or r_ == 0.8:
                    asta((-LX / 2 - SPT, y_, z_ - 0.04), (LX / 2 + SPT, y_, z_ - 0.04), 0.05, LG["colori"]["base"], v=8)
    if "pertiche_per_la_paglia" in sul and PAGLIA:
        for s in ((-1, 1) if forma != "una_falda" else (-1,)):
            for tt in (0.35, 0.6, T0 - 0.35):
                y_ = s * (T0 - tt); z_ = HW - so_z + tt * TA + SPESS / math.cos(A) + 0.02
                asta((-LX / 2 - SPT * 0.6, y_, z_), (LX / 2 + SPT * 0.6, y_, z_), 0.018, LG["colori"]["chiaro"], v=6)
            for k in range(int(LX / 0.3)):                                  # tralci a rombo fra le pertiche in gronda
                x_ = -LX / 2 + 0.2 + k * 0.3; ya_, yb_ = s * (T0 - 0.35), s * (T0 - 0.6)
                za_, zb_ = HW - so_z + 0.35 * TA + SPESS / math.cos(A) + 0.02, HW - so_z + 0.6 * TA + SPESS / math.cos(A) + 0.02
                asta((x_, ya_, za_), (x_ + 0.15, yb_, zb_), 0.01, LG["colori"]["chiaro"], v=5); asta((x_ + 0.15, ya_, za_), (x_, yb_, zb_), 0.01, LG["colori"]["chiaro"], v=5)
    if "erba_e_semprevivi" in sup:
        for k in range(14):
            x_ = float(rr.uniform(-LX / 2, LX / 2)) * 0.9; y_ = float(rr.choice([-1, 1])) * float(rr.uniform(0.15, 0.5))
            z_ = ZR - abs(y_) * TA + SPESS / math.cos(A) + 0.03
            bpy.ops.mesh.primitive_cone_add(radius1=0.09, radius2=0.03, depth=0.07, vertices=8, location=(x_, y_, z_)); materia(bpy.context.active_object, [0.42, 0.55, 0.28] if k % 3 else [0.6, 0.35, 0.4])
    if "foglie_e_rami" in sup:
        for k in range(10):
            x_ = float(rr.uniform(-LX / 2, LX / 2)) * 0.85; tt = float(rr.uniform(0.3, T0 - 0.3)); y_ = -(T0 - tt); z_ = HW - so_z + tt * TA + SPESS / math.cos(A) + 0.02
            d = rr.normal(0, 1, 2); d = d / np.linalg.norm(d) * float(rr.uniform(0.3, 0.7))
            asta((x_, y_, z_), (x_ + d[0], y_ + d[1] * 0.3, z_ + d[1] * 0.3 * TA), 0.012, [0.32, 0.24, 0.16], v=5)

    # ---- attorno
    def albero_vero(x, y):
        """Albero dal generatore degli alberi (albero.py, thread «Creare alberi e cespugli del villaggio»), stessa scena."""
        import subprocess, tempfile, shutil
        cart = tempfile.mkdtemp(); ra = np.random.default_rng(SEME + 333)
        sch = {"portamento": "isolato", "età": "adulto", "specie": str(ra.choice(["quercia", "tiglio", "castagno", "frassino", "olmo", "melo_pero_o_noce"])),
               "stagione": "inverno_spoglio" if "neve" in sup else "estate_piena_chioma", "addosso": "niente", "al_piede": "erba"}
        r_ = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "albero.py"), str(SEME + 333), cart],
                            env={**os.environ, "SCHEDE": json.dumps(sch, ensure_ascii=False)}, capture_output=True, text=True)
        if r_.returncode != 0 or not os.path.exists(os.path.join(cart, "albero.blend")): return False
        with bpy.data.libraries.load(os.path.join(cart, "albero.blend")) as (src, dst): dst.objects = list(src.objects)
        for o in dst.objects:
            if o is None: continue
            bpy.context.scene.collection.objects.link(o)
            if o.parent is None: o.location = (o.location.x + x, o.location.y + y, o.location.z)
            if o.type == "MESH" and o.name.startswith("suolo"): bpy.data.objects.remove(o)
            elif o.type == "MESH" and TE.LEGGERO and not o.name.startswith(("carte", "piante")) and len(o.data.polygons) > 15000:
                md = o.modifiers.new("sfoltisci", "DECIMATE"); md.ratio = 15000 / len(o.data.polygons)
        R.registro["scelte"]["albero_vicino"] = sch; shutil.rmtree(cart, ignore_errors=True); return True
    if attorno == "alberi_che_lo_sovrastano" and albero_vero(LX / 2 + 2.2, LY / 2 + 2.0): pass
    elif attorno == "alberi_che_lo_sovrastano":
        xa_, ya_ = LX / 2 + 0.8, LY / 2 + 1.0
        asta((xa_, ya_, 0), (xa_ - 0.3, ya_ - 0.2, ZR + 1.5), 0.22, [0.3, 0.24, 0.18], v=10)
        asta((xa_ - 0.2, ya_ - 0.15, ZR - 0.5), (xa_ - 2.0, ya_ - 1.2, ZR + 1.2), 0.09, [0.3, 0.24, 0.18], v=8)
        for k in range(9):
            c = np.array([xa_ - 1.0, ya_ - 0.6, ZR + 2.2]) + rr.normal(0, [1.0, 0.8, 0.6])
            bpy.ops.mesh.primitive_ico_sphere_add(radius=float(rr.uniform(0.9, 1.4)), subdivisions=2, location=tuple(c)); o = bpy.context.active_object
            o.scale = (1, 1, 0.75); materia(o, [0.22, 0.36, 0.14] if "neve" not in sup else [0.75, 0.78, 0.8])
    if attorno == "tetto_vicino_che_si_tocca":
        xv = LX / 2 + 2.6; Lv = 5.0; Hv = HW + 0.4; Tv = LY / 2 + so_h; ZRv = Hv + LY / 2 * TA
        for s in (-1, 1):
            falda("vicino_" + str(s), (xv, s * Tv, Hv - so_z), (1 if s < 0 else -1, 0, 0), (0, -s, 0), Tv, lambda t: -Lv / 2 - 0.1 - SPT, lambda t: Lv / 2, liberi=("gronda", "dx"), du_i=0.018, du_m=0.06)
            parete(f"vicino_muro_{s}", (xv - Lv / 2 + 0.05, s * LY / 2), (xv + Lv / 2, s * LY / 2), [(0, Hv), (1, Hv)], tipo_s="intonaco" if muro_tipo != "intonaco" else "pietra_locale")
        parete("vicino_timpano", (xv - Lv / 2 + 0.05, -LY / 2), (xv - Lv / 2 + 0.05, LY / 2), [(0, Hv), (0.5, ZRv), (1, Hv)], tipo_s="intonaco" if muro_tipo != "intonaco" else "pietra_locale")
        rullo((xv - Lv / 2 - SPT, 0, ZRv + SPESS / math.cos(A)), (xv + Lv / 2, 0, ZRv + SPESS / math.cos(A)), RAG)
    if attorno == "scala_appoggiata":
        xs_ = float(rr.uniform(-0.3, 0.3)) * LX; ztop = HW - so_z + 0.4; yb_ = GRONDA_FRONTE - 1.2
        for s in (-1, 1): asta((xs_ + s * 0.22, yb_, 0), (xs_ + s * 0.22, GRONDA_FRONTE + 0.2, ztop + 0.3), 0.03, LG["colori"]["base"], v=6)
        for k in range(1, int(ztop / 0.3)):
            t = k / (ztop / 0.3); asta((xs_ - 0.22, yb_ + t * (GRONDA_FRONTE + 0.2 - yb_), t * (ztop + 0.3)), (xs_ + 0.22, yb_ + t * (GRONDA_FRONTE + 0.2 - yb_), t * (ztop + 0.3)), 0.017, LG["colori"]["base"], v=6)

    # ---- porta e finestrella sul corpo (solo per leggere la scala dell'edificio), suolo
    R.registro["misure"].update({"quota_colmo_o_punta": round(float(ZR), 3), "sporto_gronda_usato": round(SPG, 3), "raggio": round(LX / 2, 3) if forma == "cono" else (round(LX, 3) if forma == "semicono" else None)})
    if SOLO: pass
    elif forma != "capanna_bassa_fino_a_terra":
        corpo(0.95, 0.06, 1.9, (-LX * 0.15 if forma not in TORRE else 0, -LY / 2 - 0.02, 0.95), "legno")
        corpo(0.6, 0.05, 0.5, (LX * 0.22 if forma not in TORRE else 0, -LY / 2 - 0.02, HW * 0.62 if forma not in TORRE else HW * 0.75), "legno")
    else:
        parete("muro_basso_porta", (-LX / 2 - 0.02, 0.45), (-LX / 2 - 0.02, -0.45), [(0, 1.7), (1, 1.7)], tipo_s="legno")   # la porta sta nel timpano
    GX, GY = (LX + 2 * SPT + 3.0) + (5.4 if attorno == "tetto_vicino_che_si_tocca" else 0), max(LY, LX if forma in TORRE else 0) + 2 * so_h + 3.0 + (2.5 if forma == "capanna_con_ali_incrociate" else 0)
    if not SOLO: corpo(GX, GY, 0.1, ((2.7 if attorno == "tetto_vicino_che_si_tocca" else 0), -0.6 if forma == "capanna_con_ali_incrociate" else 0, -0.05), "terra")

    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "tetto.blend"))
    if os.environ.get("USCITA_GLB") == "1":
        bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "tetto.glb"), export_format="GLB", export_apply=True)
    G = REG["variabili"]["gruppi"]
    def voce(nome, valore):
        return {"variabile": G[nome], "valore": valore, "stato": "non si applica" if valore in (None, []) else "costruito", "valori_non_costruibili": []}
    R.registro["variabili"] = {k: voce(k, v) for k, v in {"forma": "conico_o_piramidale" if forma in TORRE else forma, "manto": copertura, "profilo": profilo, "colmo": colmo, "bordo": bordo,
                               "sul_tetto": sul, "superficie": sup, "attorno": attorno, "tinta": tinta}.items()}
    if forma == "conico_o_piramidale": R.registro["variabili"]["forma"]["nota"] = "piramide su pianta quadra; il cono su pianta tonda è la forma «cono»"
    if forma in ("cono", "semicono", "piramide_alta"): R.registro["variabili"]["forma"]["nota"] = "forma del motore (25/12) dentro il valore «conico o piramidale» della scheda"
    t_ = lambda s: (s or "").replace("_", " ")
    righe = [f"{t_(forma)} · {t_(copertura)}", f"falda {t_(profilo)} · pendenza {PEND:.0f}° (min {PMIN:.0f}°) · manto {SPESS * 100:.0f} cm",
             f"colmo {t_(colmo)}" + (f" · {t_(bordo)}" if bordo != "niente" else "") + f" · {t_(tinta)}",
             ", ".join(t_(x) for x in [v for v in sul if v != "niente"] + [v for v in sup if v != "pulito"] + ([attorno] if attorno != "niente" else []))]
    json.dump({"seme": SEME, "tipo": forma, "regole": R.registro, "avvisi": list(R.avvisi), "righe_pezzo": [x for x in righe if x],
               "ingombro_m": [GX, GY, ZR + 1.5]}, open(os.path.join(OUT, "tetto.json"), "w"), indent=1, ensure_ascii=False, default=float)
    print("TETTO OK", forma, copertura, profilo, colmo, bordo, sul, sup, attorno, tinta, round(PEND, 1), round(SPESS, 3))
