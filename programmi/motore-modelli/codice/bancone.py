# Bancone della taverna (banco di mescita, impianto dei mestieri, villaggio medievale, 25/12).
# Uso a sé:  python3 bancone.py SEME CARTELLA      (SCHEDE='{"tipo":"bancone_di_assi","dietro":"botti_su_cavalletti","lusso":0.3}')
#   -> CARTELLA/bancone.blend + bancone.json (registro: scelte, misure, variabili con stato, righe dell'etichetta, aggancio, figli)
# Struttura minima nel codice: un piano di servizio all'altezza del gomito di chi sta in piedi, retto da cavalletti, da una
# cassa di assi, da botti, da muratura, o ricavato in un muro (sportello della dispensa, ribalta della finestra di bottega);
# dietro, contro il muro, ciò da cui si spilla o si prende (botti, scaffale, mensole). Frequenze, «sposta», misure e coerenze
# dalla scheda ricerca-reale/schede-variabili/bancone_taverna.json; tinte in regole/materiali/tinte/bancone.json.
# Gli oggetti che il motore sa già fare (boccali, brocche, misure di peltro, taglieri, catini, orci, botti, scaffale, sgabelli,
# panche, tavole, secchi, ceste) NON si rifanno qui: si chiedono alla catena del motore (catena.py) come figli, ognuno col suo
# seme e le sue scelte, e si montano al loro posto (registro «figli»). Qui si costruisce solo ciò che è del bancone.
# Coordinate (comuni agli impianti): faccia posteriore sul piano y=0 (il muro di fondo, o la faccia esterna del muro per
# sportello e finestra), chi guarda (l'avventore) sta a y<0, z=0 pavimento.
# Lati del PEZZO (dell'oste che sta dietro il banco e guarda gli avventori, verso -y): la sua destra è -x, la sinistra +x.
import math, os, sys, json, time, subprocess, shutil
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from muro import lin, smooth, vrum
from mestieri_comune import (Scelte, Murature, colori_studio, materiale_vertici, colora, solido, ruota, posa_rt, tubo, sasso,
                             unisci_maglie, aggancio, trave, trave_fra)
QUI = os.path.dirname(os.path.abspath(__file__))


class Figli:
    """Pezzi chiesti alla catena del motore: al massimo N processi insieme, montati quando servono."""
    def __init__(self, out, n=3, lusso=None, cursori=None):
        self.out = os.path.join(out, "figli"); os.makedirs(self.out, exist_ok=True)
        self.n = n; self.coda = []; self.attivi = []; self.k = 0; self.lusso = lusso; self.cursori = cursori or {}; self.registro = []

    def chiedi(self, pezzo, seme, scelte, nota="", misure=None):
        self.k += 1
        r = {"pezzo": pezzo, "seme": int(seme), "scelte": scelte, "cursori": self.cursori}
        if misure: r["misure"] = misure
        if self.lusso is not None: r["lusso"] = float(self.lusso)
        h = {"n": self.k, "ricetta": r, "cart": os.path.join(self.out, f"{self.k:02d}-{pezzo}"), "proc": None, "nota": nota}
        self.coda.append(h); self._riempi(); return h

    def _riempi(self):
        self.attivi = [h for h in self.attivi if h["proc"].poll() is None]
        while self.coda and len(self.attivi) < self.n:
            h = self.coda.pop(0)
            env = dict(os.environ); env.pop("SCHEDE", None); env.pop("STRATI", None)
            h["proc"] = subprocess.Popen([sys.executable, os.path.join(QUI, "catena.py"), json.dumps(h["ricetta"]), h["cart"]],
                                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env)
            self.attivi.append(h)

    def attendi(self, h):
        while h["proc"] is None or h["proc"].poll() is None:
            self._riempi(); time.sleep(0.15)
        so, se = h["proc"].communicate()
        ok = h["proc"].returncode == 0 and os.path.exists(os.path.join(h["cart"], h["ricetta"]["pezzo"] + ".blend"))
        h["ok"] = ok
        if not ok: h["errore"] = (se or so or "")[-600:]
        return ok


if __name__ == "__main__":
    import legno as LG                       # prima di tutto: azzera la scena e prepara i materiali del legno
    import bpy, bmesh
    from mathutils import Matrix, Vector
    from schede import RegoleSchede
    from regole import CARTELLA_REGOLE
    SEME, OUT = int(sys.argv[-2]), sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
    _sc = json.loads(os.environ.get("SCHEDE", "{}") or "{}")
    R = RegoleSchede("bancone", SEME, lusso=_sc.get("lusso"))
    st_ = (R.usate.get("stato") or {}).get("id", "stato.usato").split(".")[-1]
    LUS = float(R.lusso)
    ctx = {"V-LUS": R.scale.get("V-LUS"), "V-REG": "centro_europea", "V-EPO": "basso_medioevo", "V-INS": "villaggio",
           "V-STA": st_ if st_ in ("nuovo", "usato", "vecchio", "logoro", "rotto", "in_rovina", "rudere") else "usato", "V-ABB": "abitato",
           **json.loads(os.environ.get("CONTESTO", "{}") or "{}")}
    S = Scelte(R, "bancone_taverna", ctx)
    TINTE = json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", "tinte", "bancone.json"), encoding="utf-8"))["colori"]
    TINTE = {k.replace("bancone_", "", 1): v for k, v in TINTE.items()}
    USURA, ETA = R.cursori.get("usura", 1.0), R.cursori.get("eta", 1.0)
    rr = np.random.default_rng(SEME + 77)
    SC_ = lambda c: lin(np.asarray(c, float))
    FIGLI = Figli(OUT, 3, LUS, R.cursori)

    # ------------------------------------------------------------------ scelte, con le coerenze della scheda
    tipo = S.una("tipo", "forma_base", "tipo")
    MURO_T = tipo in ("sportello_della_dispensa", "finestra_banco")            # il banco sta in un muro
    pianta = S.una("pianta", "forma_base", "pianta",
                   ammessi=["dritta", "a_elle", "con_ribalta_di_passaggio"] if tipo == "bancone_di_assi" else
                           (["dritta", "a_elle"] if tipo == "banco_in_muratura_con_piano" else ["dritta"]))
    fronte = S.una("fronte", "struttura", "fronte",
                   ammessi={"bancone_di_assi": ["assi_verticali", "pannelli_a_specchiature", "aperta_con_ripiano"],
                            "banco_in_muratura_con_piano": ["muratura_intonacata"]}.get(tipo, ["nessuna"]))
    piano = S.una("piano", "struttura", "piano", ammessi=None if tipo in ("bancone_di_assi", "tavola_su_cavalletti", "banco_in_muratura_con_piano") else
                  ["assi_affiancate", "tavolone_unico"])
    dietro = S.una("dietro", "struttura", "dietro", ammessi=["scaffale_con_boccali", "mensole_a_muro_e_pioli", "niente"] if tipo == "botti_con_asse" else None)
    CI_SONO_BOTTI = dietro == "botti_su_cavalletti"
    spina = S.una("spina", "struttura", "spina") if CI_SONO_BOTTI else None
    sopra = S.insieme("sopra", "sopra_addosso", "sopra")
    if not sopra: sopra = ["boccali_e_brocche"]
    appeso = S.insieme("appeso", "sopra_addosso", "appeso")
    segni = S.insieme("segni", "sopra_addosso", "segni")
    vicino = S.una("vicino", "attorno", "vicino", ammessi=["niente", "sgabelli_al_banco"] if tipo == "sportello_della_dispensa" else None)
    a_terra = S.insieme("a_terra", "attorno", "a_terra")
    legno_n = S.una("legno", "materiali_finitura_decoro", "legno")
    muratura = S.una("muratura", "materiali_finitura_decoro", "muratura")
    finitura = S.una("finitura", "materiali_finitura_decoro", "finitura")
    decoro = S.una("decoro", "materiali_finitura_decoro", "decoro",
                   ammessi=None if fronte == "pannelli_a_specchiature" else ["nessuno", "modanatura_sul_bordo"])
    LEGNO = json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", f"legno-{legno_n}.json"), encoding="utf-8"))
    TES = json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", "tessuto-lino-a-quadri.json" if rr.random() < 0.35 else "tessuto-lana-grezza.json"), encoding="utf-8"))
    LG.imposta(SEME, R.cursori, materiale=LEGNO, tessuto=TES)

    # ------------------------------------------------------------------ misure
    chiave = tipo if tipo in ("finestra_banco", "sportello_della_dispensa", "tavola_su_cavalletti") else None
    L = S.misura("lunghezza", chiave); HC = S.misura("altezza", chiave); P = S.misura("profondita", chiave)
    SP = S.misura("spessore_piano"); SB = S.misura("sbalzo_del_piano"); LB = S.misura("lunghezza_braccio_elle")
    if piano == "tavolone_unico": SP = max(SP, 0.06)
    if tipo == "sportello_della_dispensa": HC = max(HC, 0.95)
    if tipo == "finestra_banco": HC = min(max(HC, 0.8), 0.95)
    T_MURO = 0.42                                                     # spessore del muro dove si apre il banco
    YB = {"botti_su_cavalletti": 1.15, "scaffale_con_boccali": 0.5, "mensole_a_muro_e_pioli": 0.32, "niente": 0.08}[dietro]
    CORR = 0.8                                                        # corridoio dell'oste
    if MURO_T:
        YW = T_MURO + YB + CORR + 0.2        # muro interno di fondo, contro cui stanno botti o scaffale (stanno dietro la bocca)
        Y1 = 0.0; Y0 = -P                    # la mensola o la ribalta sporgono verso chi viene a comprare
    else:
        YW = 0.0; Y1 = -(YB + CORR); Y0 = Y1 - P
    XL, XR = -L / 2, L / 2
    ELLE = pianta == "a_elle"; RIBALTA = pianta == "con_ribalta_di_passaggio"
    R.registro["scelte"].update({"tipo": tipo, "pianta": pianta, "fronte": fronte, "piano": piano, "dietro": dietro, "spina": spina or "non si applica",
                                 "sopra": sopra, "appeso": appeso or ["niente"], "segni": segni or ["nessuno"], "vicino": vicino,
                                 "a_terra": a_terra or ["niente"], "legno": legno_n, "muratura": muratura, "finitura": finitura, "decoro": decoro, "stato": st_})

    # ------------------------------------------------------------------ materiali
    MU = Murature(R, SEME, ETA)
    FERRO = np.array(MU.FE["colori"]["base"]); FERRO_C = np.array(MU.FE["colori"]["chiaro"]); RUGGINE = np.array(MU.FE["colori"]["ruggine"])
    m_ferro = materiale_vertici(LG, "ferro", None, ruvido=0.55, metallo=0.75)
    m_ottone = materiale_vertici(LG, "ottone", None, ruvido=0.35, metallo=0.9)
    m_cibo = materiale_vertici(LG, "cibo", None, ruvido=0.7); m_cera = materiale_vertici(LG, "sego", None, ruvido=0.45)
    m_fiamma = materiale_vertici(LG, "fiamma", None, ruvido=0.9, emissione=3.0); m_fibra = materiale_vertici(LG, "fibra", None, ruvido=0.95)
    m_foglia = materiale_vertici(LG, "foglia", None, ruvido=0.8); m_coccio = materiale_vertici(LG, "coccio", None, ruvido=0.8)

    def c_ferro(seme, ruggine=0.4):
        def f(P_, N, k):
            n = LG.rumore(P_, 40, n=4, seme=seme); c = np.repeat(SC_(FERRO)[None], len(P_), 0) * (1 + 0.12 * n)[:, None]
            c = LG.mescola(c, np.clip(-k * 4, 0, 1), SC_(FERRO_C), 0.6)
            return LG.mescola(c, np.clip(k * 5, 0, 1) * smooth(-0.2, 0.6, LG.rumore(P_, 18, n=4, seme=seme + 1)), SC_(RUGGINE), ruggine * (0.6 + 0.4 * USURA))
        return f

    def c_tinta(nome, var=0.12, freq=30, seme=0, sporco=0.4):
        def f(P_, N, k):
            c = np.repeat(SC_(TINTE[nome])[None], len(P_), 0) * (1 + var * LG.rumore(P_, freq, n=4, seme=seme))[:, None]
            return LG.mescola(c, np.clip(k * 6, 0, 1), SC_(TINTE[nome]) * 0.45, sporco)
        return f

    # finitura del legno: grezzo (più chiaro e secco), oliato (più scuro e saturo), cerato (scuro e caldo, spigoli lucidi)
    def fin(c):
        if finitura == "oliato": c = c * 0.8; c[:, 0] *= 1.04
        elif finitura == "cerato_e_sagomato": c = c * 0.68; c[:, 0] *= 1.08; c[:, 2] *= 0.9
        else: c = c * 1.04 + 0.01
        return c
    def ex_legno(extra=None):
        def f(P_, N, c):
            c = fin(c)
            return extra(P_, N, c) if extra else c
        return f
    def scatola_bm(x0, x1, y0, y1, z0, z1): return LG.prisma([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1)
    def asse(nome, x0, x1, y0, y1, z0, z1, ax, voxel=0.005, spigoli=0.002, extra=None, locale=None, seme=None):
        return LG.pezzo(nome, scatola_bm(x0, x1, y0, y1, z0, z1), voxel, ax, spigoli=spigoli, extra=ex_legno(extra), locale=locale, seme=seme)
    CHIODI = []                                                       # teste dei chiodi (x, y, z, normale)
    def chiodi_su(pt, nrm): CHIODI.append((np.asarray(pt, float), np.asarray(nrm, float)))

    # ------------------------------------------------------------------ figli dalla catena: si chiedono subito, così girano mentre si costruisce
    def mat_stoviglie():
        if LUS < 0.15: return ["legno_tornito", "terracotta_grezza", "legno_tornito"]
        if LUS < 0.45: return ["terracotta_grezza", "ceramica_invetriata", "legno_tornito", "gres"]
        return ["ceramica_invetriata", "gres", "maiolica", "peltro"]
    MS = mat_stoviglie(); k_f = [0]
    def seme_f(): k_f[0] += 1; return SEME * 100 + k_f[0]
    def stoviglia(forma, mat=None, contenuto="vuoto", altre=None):
        sc = {"forma": forma, "materiale_principale": mat or MS[int(rr.integers(len(MS)))], "posizione": "a_terra", "contenuto": contenuto,
              "servizio": "pezzi_spaiati", **(altre or {})}
        return FIGLI.chiedi("vasellame", seme_f(), sc, nota=forma)

    BOTTI = []
    if CI_SONO_BOTTI:
        nb = 2 if (L < 2.3 or MURO_T) else 3
        fz = "vino" if rr.random() < 0.55 else "birra"
        for j in range(nb):
            BOTTI.append(FIGLI.chiedi("botte", seme_f(), {"forma": "botte_a_pancia" if rr.random() < 0.75 else "botte_ovale", "posa": "coricata_su_cavalletti",
                                                         "aperture": "rubinetto_sulla_testa", "vicini": "niente", "funzione": fz, "posizione": "bottega_o_taverna"}, nota="dietro"))
    SOTTO = []                                                        # botti in piedi sotto il tavolone
    if tipo == "botti_con_asse":
        nb = 2 if L < 2.2 else 3
        f0 = "botte_a_pancia"                                   # in piedi deve arrivare al gomito: il barile piccolo resta basso (va sui ceppi)
        for j in range(nb):
            SOTTO.append(FIGLI.chiedi("botte", seme_f(), {"forma": f0, "posa": "in_piedi", "aperture": "cocchiume_sul_fianco", "vicini": "niente",
                                                         "funzione": "vino" if rr.random() < 0.5 else "birra", "posizione": "bottega_o_taverna"}, nota="sotto il piano",
                                      misure={"capacita_botte_a_pancia": float(rr.uniform(140, 185))}))   # in piedi la botte da ~150 l arriva al gomito (0,8-0,9 m)
    SCAFF = FIGLI.chiedi("scaffale", seme_f(), {"tipo": "scaffale_a_ripiani", "ripiani": "due_tre" if rr.random() < 0.6 else "quattro_e_più",
                                                "contenuto": "vasellame", "appoggio": "al_muro", "posizione": "dispensa"}, nota="dietro") if dietro == "scaffale_con_boccali" else None
    # oggetti sul piano: ognuno chiede il suo posto (larghezza in metri)
    SUL = []
    if "boccali_e_brocche" in sopra:
        SUL.append((stoviglia("brocca", contenuto="vino_o_birra"), 0.22))
        for j in range(int(rr.integers(2, 4))): SUL.append((stoviglia("boccale_con_coperchio" if rr.random() < 0.6 else "bicchiere_o_coppa",
                                                                     altre={"coperchio": "nessuno" if rr.random() < 0.6 else "a_cerniera"}), 0.15))
    if "misure_di_peltro" in sopra:
        for j in range(int(rr.integers(2, 4))): SUL.append((stoviglia("brocca" if j == 0 else "boccale_con_coperchio", "peltro", altre={"coperchio": "a_cerniera"}), 0.16))
    if "pani_e_formaggio" in sopra: SUL.append((stoviglia("piatto_o_tagliere", "legno_tornito", "pane_frutta"), 0.36)); SUL.append(("formaggio", 0.3))
    if "tagliere_e_coltello" in sopra: SUL.append((stoviglia("piatto_o_tagliere", "legno_tornito", "vuoto"), 0.36))
    if "bacile_d_acqua" in sopra: SUL.append((stoviglia("catino_o_bacile", "terracotta_grezza" if LUS < 0.5 else "ottone_bronzo", "acqua"), 0.42))
    if "lucerna_o_candela" in sopra: SUL.append(("lume", 0.14))
    if "taglie_dei_conti" in sopra: SUL.append(("taglie", 0.3))
    PIOLI_B = [FIGLI.chiedi("vasellame", seme_f(), {"forma": "boccale_con_coperchio", "materiale_principale": "legno_tornito" if LUS < 0.4 else MS[0],
                                                     "posizione": "a_terra", "contenuto": "vuoto", "coperchio": "nessuno"}, nota="appeso ai pioli")
               for j in range(int(rr.integers(3, 6)))] if "boccali_ai_pioli" in appeso else []
    SEDUTE = []
    if vicino == "sgabelli_al_banco":
        for j in range(int(rr.integers(2, 4))): SEDUTE.append(FIGLI.chiedi("sedia", seme_f(), {"tipo": "sgabello"}, nota="al banco"))
    elif vicino == "panche_e_sgabelli":
        SEDUTE.append(FIGLI.chiedi("sedia", seme_f(), {"tipo": "panca"}, nota="panca")); SEDUTE.append(FIGLI.chiedi("sedia", seme_f(), {"tipo": "sgabello"}, nota="sgabello"))
    TAVOLA = FIGLI.chiedi("tavolo", seme_f(), {}, nota="tavola comune") if vicino == "tavole_comuni" else None
    if TAVOLA: SEDUTE.append(FIGLI.chiedi("sedia", seme_f(), {"tipo": "sgabello"}, nota="alla tavola"))
    TERRA = []
    if "brocca_grande_o_orcio" in a_terra: TERRA.append(stoviglia("orcio_da_dispensa", "terracotta_grezza" if LUS < 0.5 else "gres"))
    if "secchio" in a_terra: TERRA.append(FIGLI.chiedi("secchio", seme_f(), {"tipo": "secchio_a_doghe", "uso": "bottega", "contenuto": "acqua"}, nota="a terra"))
    if "cesta" in a_terra: TERRA.append(FIGLI.chiedi("cesta", seme_f(), {"forma": "canestro_per_il_pane" if rr.random() < 0.5 else "cesta_tonda_con_manico"}, nota="a terra"))

    def monta(h, ang=0.0, dove=(0, 0, 0), allinea=None, togli=("muro", "pavimento", "suolo", "impronta")):
        """Carica il figlio, toglie fogli d'appoggio e impronte, lo ruota attorno a z e lo mette al suo posto.
        allinea: {"x": valore, "y_max": valore, "z_min": valore...} riferiti al riquadro del figlio già ruotato."""
        if h is None or not FIGLI.attendi(h):
            if h is not None: R.avvisi.append(f"figlio {h['ricetta']['pezzo']} ({h['nota']}) non riuscito: {h.get('errore', '')[-160:]}")
            return None
        with bpy.data.libraries.load(os.path.join(h["cart"], h["ricetta"]["pezzo"] + ".blend")) as (src, dst): dst.objects = list(src.objects)
        if h["ricetta"]["pezzo"] == "vasellame":        # il vasellame si porta dietro il suo appoggio (tavolino, mensola): qui posa sul banco
            togli = tuple(togli) + ("gamba_", "piano_", "traversa", "fascia_", "mensola", "braccio_", "parete_", "cenere", "legna_", "brace", "cesta", "focolare")
        tieni, extra = [], {}
        for o in dst.objects:
            if o is None or o.type != "MESH": continue
            if any(o.name.startswith(t) for t in togli):
                b = [o.matrix_world @ Vector(c) for c in o.bound_box]; extra[o.name.split(".")[0]] = (min(v.y for v in b), max(v.y for v in b))
                continue
            bpy.context.scene.collection.objects.link(o); tieni.append(o)
        M = Matrix.Rotation(ang, 4, "Z")
        for o in tieni: o.matrix_world = M @ o.matrix_world
        bpy.context.view_layer.update()
        pts = np.array([list(o.matrix_world @ Vector(c)) for o in tieni for c in o.bound_box]) if tieni else np.zeros((1, 3))
        lo, hi = pts.min(0), pts.max(0); d = np.asarray(dove, float).copy()
        if allinea:
            if "x" in allinea: d[0] = allinea["x"] - (lo[0] + hi[0]) / 2
            if "y" in allinea: d[1] = allinea["y"] - (lo[1] + hi[1]) / 2
            if "y_max" in allinea: d[1] = allinea["y_max"] - hi[1]
            if "y_min" in allinea: d[1] = allinea["y_min"] - lo[1]
            if "z_min" in allinea: d[2] = allinea["z_min"] - lo[2]
            if "z_max" in allinea: d[2] = allinea["z_max"] - hi[2]
        T = Matrix.Translation(Vector(d))
        for o in tieni:
            o.matrix_world = T @ o.matrix_world; o.name = f"f{h['n']:02d}_{h['ricetta']['pezzo']}_{o.name}"
        bpy.context.view_layer.update()
        js = json.load(open(os.path.join(h["cart"], h["ricetta"]["pezzo"] + ".json"), encoding="utf-8"))
        FIGLI.registro.append({"n": h["n"], "pezzo": h["ricetta"]["pezzo"], "seme": h["ricetta"]["seme"], "scelte": h["ricetta"]["scelte"], "per": h["nota"],
                               "posa": [round(float(x), 3) for x in d] + [round(math.degrees(ang), 1)],
                               "controllo": (js.get("controllo") or {}).get("esito")})
        return {"oggetti": tieni, "lo": lo + d, "hi": hi + d, "json": js, "fogli": extra}

    # ------------------------------------------------------------------ pavimento e muri
    X0 = XL - 1.3; X1 = XR + 1.3 + (0.0 if not ELLE else 0.2)
    LARGO = X1 - X0
    tipo_muro = {"pietra_intonacata": "intonaco", "mattoni": "mattoni", "pietra_a_vista": "pietra_locale"}[muratura]
    ALTO = 2.6
    FONDO_FUORI = ((-Y0 if not MURO_T else P) + SB + 1.8 + (LB if ELLE else 0) + (1.5 if TAVOLA else 0))
    PAGLIA = "paglia_sparsa" in a_terra
    def extra_pav(U, V, dep, col):
        # macchie di versato davanti al banco e terra più scura dove si cammina
        X = U + X0; Y = V - FONDO_FUORI
        cam = smooth(0.9, 0.0, np.abs(Y - (Y0 - 0.5))) * (0.5 + 0.5 * vrum(U.shape, 40, SEME + 5))
        col = col * (1 - 0.18 * cam)[..., None]
        for j in range(int(3 + 4 * USURA)):
            cx, cy = rr.uniform(XL, XR), rr.uniform(Y0 - 0.7, Y0 - 0.1); r_ = rr.uniform(0.06, 0.18)
            m = smooth(r_, r_ * 0.6, np.hypot(X - cx, (Y - cy) * 1.3)) * 0.35
            col = col * (1 - m)[..., None] + SC_(TINTE["macchia_birra"]) * m[..., None]
        return dep, col
    MU.faccia_piana("pavimento", "terra", (X0, -FONDO_FUORI, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1), LARGO, FONDO_FUORI + (YW if MURO_T else 0.0), SEME * 100 + 5, 0.01, rid=0.3, extra=extra_pav)

    def muro_pieno(nome, y, normale, x0, x1, z1, seme, z0=0.0):
        if normale < 0: MU.faccia_piana(nome, tipo_muro, (x0, y, z0), (1, 0, 0), (0, 0, 1), (0, -1, 0), x1 - x0, z1 - z0, seme, 0.008)
        else: MU.faccia_piana(nome, tipo_muro, (x1, y, z0), (-1, 0, 0), (0, 0, 1), (0, 1, 0), x1 - x0, z1 - z0, seme, 0.008)

    APERTURA = None
    if not MURO_T:
        muro_pieno("muro", 0.0, -1, X0, X1, ALTO, SEME * 100 + 1)
    else:
        # muro con la bocca: quattro tratti per faccia, mazzette, davanzale e architrave di legno
        if tipo == "sportello_della_dispensa": a0, a1 = -L / 2, L / 2; zs = HC; zt = HC + rr.uniform(0.5, 0.7)
        else: a0, a1 = -L / 2, L / 2; zs = HC; zt = min(HC + rr.uniform(0.9, 1.15), ALTO - 0.35)
        APERTURA = (a0, a1, zs, zt)
        # una sola trama per faccia (corsi e giunti continui attorno alla bocca), bocca tolta con la maschera
        from mestieri_comune import lastra as _lastra, piazza as _piazza
        for nm, y, nrm in (("muro_fuori", 0.0, -1), ("muro_dentro", T_MURO, 1)):
            U, V, dep, col = MU.superficie(tipo_muro, LARGO, ALTO, SEME * 100 + 11 + nrm, 0.008)
            Xw = (U + X0) if nrm < 0 else (X1 - U)
            mk = ~((Xw > a0 + 0.004) & (Xw < a1 - 0.004) & (V > zs + 0.004) & (V < zt + 0.16 - 0.004))
            if nrm < 0: pz_ = _piazza((X0, 0.0, 0.0), (1, 0, 0), (0, 0, 1), (0, -1, 0))
            else: pz_ = _piazza((X1, T_MURO, 0.0), (-1, 0, 0), (0, 0, 1), (0, 1, 0))
            _lastra(nm, U, V, dep, col, pz_, 0.15, maschera=mk, ruvido=0.85)
        MU.faccia_piana("mazzetta_sx", tipo_muro, (a0, 0, zs), (0, 1, 0), (0, 0, 1), (1, 0, 0), T_MURO, zt - zs, SEME * 100 + 21)
        MU.faccia_piana("mazzetta_dx", tipo_muro, (a1, T_MURO, zs), (0, -1, 0), (0, 0, 1), (-1, 0, 0), T_MURO, zt - zs, SEME * 100 + 22)
        MU.faccia_piana("muro_cima", tipo_muro, (X0, 0, ALTO), (1, 0, 0), (0, 1, 0), (0, 0, 1), LARGO, T_MURO, SEME * 100 + 23, 0.02)
        asse("architrave", a0 - 0.22, a1 + 0.22, -0.01, T_MURO + 0.01, zt, zt + 0.16, 0, voxel=0.007, spigoli=0.004)
        muro_pieno("muro_interno", YW, -1, X0, X1, ALTO, SEME * 100 + 25)
        MU.faccia_piana("muro_fianco_sx", tipo_muro, (X0, YW, 0), (0, -1, 0), (0, 0, 1), (1, 0, 0), YW - T_MURO, ALTO, SEME * 100 + 26)
        MU.faccia_piana("muro_fianco_dx", tipo_muro, (X1, T_MURO, 0), (0, 1, 0), (0, 0, 1), (-1, 0, 0), YW - T_MURO, ALTO, SEME * 100 + 27)

    # ------------------------------------------------------------------ segni del piano (colore) e forma consumata (locale)
    ANELLI = [(rr.uniform(XL + 0.1, XR - 0.1), rr.uniform(Y0 + 0.08, Y1 - 0.08), rr.uniform(0.035, 0.05), rr.uniform(0, 6.28), rr.uniform(3.5, 6.0))
              for _ in range(int(rr.integers(6, 16)))] if "cerchi_di_boccale" in segni else []
    BRUC = [(rr.uniform(XL + 0.2, XR - 0.2), rr.uniform(Y0 + 0.1, Y1 - 0.1), rr.uniform(0.012, 0.03)) for _ in range(int(rr.integers(1, 4)))] if "bruciature_di_candela" in segni else []
    TACCHE_X = []
    if "tacche_incise_sul_bordo" in segni:
        x_ = rr.uniform(XL + 0.15, XL + 0.5)
        for g in range(int(rr.integers(2, 5))):
            for q in range(5): TACCHE_X.append(x_ + q * 0.012)
            x_ += rr.uniform(0.09, 0.2)
    def segni_piano(P_, N, c, yfr):
        top = N[:, 2] > 0.6
        for (cx, cy, r_, a0_, aper) in ANELLI:              # anelli scuri di boccale bagnato, spesso aperti (il fondo non poggia tutto)
            d = np.hypot(P_[:, 0] - cx, P_[:, 1] - cy); ang = (np.arctan2(P_[:, 1] - cy, P_[:, 0] - cx) - a0_) % 6.283
            m = smooth(0.004, 0.0015, np.abs(d - r_)) * (ang < aper) * top
            m += smooth(r_, 0, d) * 0.12 * top
            c = LG.mescola(c, m, SC_(TINTE["macchia_vino" if (cx * 7) % 1 < 0.4 else "macchia_birra"]), 0.55)
        for (cx, cy, r_) in BRUC:                           # bruciature di candela: centro nero, alone bruno
            d = np.hypot(P_[:, 0] - cx, P_[:, 1] - cy)
            c = LG.mescola(c, smooth(r_ * 1.6, r_ * 0.4, d) * top, SC_(TINTE["bruciato"]) * 2.5, 0.5)
            c = LG.mescola(c, smooth(r_ * 0.7, 0, d) * top, SC_(TINTE["bruciato"]), 0.95)
        if "lucido_d_uso" in segni or "spigolo_consumato" in segni:   # fascia lisciata dalle braccia lungo il bordo di chi beve
            band = smooth(0.25, 0.0, P_[:, 1] - yfr) * smooth(-0.02, 0.01, P_[:, 1] - yfr)
            c = LG.mescola(c, band * (0.6 + 0.4 * LG.rumore(P_, 6, 3, SEME + 4)), LG.COL["consumato"], 0.35)
        return c
    def forma_piano(yfr, ztop):
        """Spigolo consumato (arrotondato e abbassato a tratti dove ci si appoggia), tacche incise a gruppi di cinque, modanatura."""
        def f(P_, N):
            dy = P_[:, 1] - yfr; dz = ztop - P_[:, 2]
            if "spigolo_consumato" in segni:
                w = 0.5 + 0.5 * LG.rumore(P_ * [1, 0, 0], 2.5, 3, SEME + 8)
                r_ = 0.006 + 0.012 * w * USURA
                m = (dy < r_) & (dz < r_)
                q = np.clip(1 - np.hypot(np.clip(r_ - dy, 0, None), np.clip(r_ - dz, 0, None)) / (r_ * 1.4), 0, 1)
                rm = r_[m]; P_[m, 2] -= (rm * 0.5 * (1 - q[m])) * smooth(rm, 0, dy[m]); P_[m, 1] += (rm * 0.35 * (1 - q[m])) * smooth(rm, 0, dz[m])
            for tx in TACCHE_X:                               # tacca a V sul bordo verso chi beve (conti tenuti dall'oste)
                m = (np.abs(P_[:, 0] - tx) < 0.0045) & (dy < 0.01) & (dz < 0.02)
                P_[m, 1] += (0.0045 - np.abs(P_[m, 0] - tx)) * 1.3
            if decoro == "modanatura_sul_bordo":              # tondino e gola sul fronte del piano
                m = dy < 0.004
                P_[m, 1] += 0.004 * np.exp(-((dz[m] - SP * 0.55) / (SP * 0.12)) ** 2) - 0.003 * smooth(SP * 0.25, 0, dz[m])
            return P_
        return f

    if MURO_T:
        # davanzale di legno passante: dentro fa da piano dell'oste, fuori da mensola (sportello) o regge la ribalta (finestra)
        sp_d = 0.05
        y_d0 = -(P if tipo == "sportello_della_dispensa" else 0.06)
        asse("davanzale", a0 - 0.08, a1 + 0.08, y_d0, T_MURO + 0.18, zs - sp_d, zs, 0, voxel=0.005, spigoli=0.003,
             extra=lambda P_, N, c: segni_piano(P_, N, c, y_d0))

    # ------------------------------------------------------------------ piano di servizio
    def piano_su(x0, x1, y0, y1, ztop, nome="piano", lungo=0, yfr=None):
        """Piano di assi o tavolone fra (x0, y0) e (x1, y1), faccia di sopra a ztop. lungo: 0 assi lungo x, 1 lungo y."""
        yfr = y0 if yfr is None else yfr; pezzi = []
        span = (y1 - y0) if lungo == 0 else (x1 - x0)
        if piano == "tavolone_unico": larg = [span]
        else:
            n_ = max(2, int(round(span / rr.uniform(0.18, 0.26)))); w_ = rr.dirichlet(np.ones(n_) * 6) * span; larg = list(w_)
        a = y0 if lungo == 0 else x0
        fessa = int(rr.integers(len(larg))) if "asse_fessa_con_toppa" in segni else -1
        for j, w in enumerate(larg):
            g = 0.0015 if len(larg) > 1 else 0.0; dzj = rr.normal(0, 0.0006); b0, b1 = a + g / 2, a + w - g / 2; a += w
            sp_ = SP + dzj
            def loc(P_, N, b0=b0, b1=b1, j=j):
                Q = forma_piano(yfr, ztop)(P_, N)
                u = (Q[:, 1 if lungo == 0 else 0] - b0) / max(b1 - b0, 1e-6)
                top = Q[:, 2] > ztop - sp_ * 0.5
                Q[top, 2] -= 0.0012 * (2 * u[top] - 1) ** 2 * (1 if piano != "tavolone_unico" else 0)      # asse imbarcata
                if piano == "tavolone_unico":                         # fessure di testa del tavolone
                    for e_ in (x0, x1):
                        d_ = np.abs(Q[:, 0] - e_); m = (d_ < 0.16) & (np.abs(Q[:, 1] - (y0 + (y1 - y0) * (0.35 + 0.3 * (j % 2)))) < 0.0016 + 0.002 * (1 - d_ / 0.16)) & top
                        Q[m, 2] -= 0.004 * (1 - d_[m] / 0.16)
                if j == fessa:                                        # crepa lungo la fibra
                    cm = (b0 + b1) / 2 + 0.004 * LG.rumore(Q, 8, 3, SEME + 31)
                    m = (np.abs(Q[:, 1 if lungo == 0 else 0] - cm) < 0.0018) & top & (np.abs(Q[:, 0 if lungo == 0 else 1] - ((x0 + x1) / 2 if lungo == 0 else (y0 + y1) / 2)) < 0.45)
                    Q[m, 2] -= 0.006
                return Q
            if lungo == 0: bm = scatola_bm(x0, x1, b0, b1, ztop - sp_, ztop + dzj * 0.3)
            else: bm = scatola_bm(b0, b1, y0, y1, ztop - sp_, ztop + dzj * 0.3)
            pezzi.append(LG.pezzo(f"{nome}_asse_{j}", bm, 0.004, lungo, spigoli=0.0025, locale=loc, extra=ex_legno(lambda P_, N, c: segni_piano(P_, N, c, yfr)),
                                  seme=SEME * 10 + j))
            if j == fessa:                                            # toppa a farfalla (coda di rondine doppia) a cavallo della crepa
                cx_ = (x0 + x1) / 2 + rr.uniform(-0.3, 0.3) if lungo == 0 else (b0 + b1) / 2
                cy_ = (b0 + b1) / 2 if lungo == 0 else (y0 + y1) / 2
                fw = [(-0.045, -0.022), (0, -0.012), (0.045, -0.022), (0.045, 0.022), (0, 0.012), (-0.045, 0.022)]
                pts = [(cx_ + v_, cy_ + u_) if lungo == 0 else (cx_ + u_, cy_ + v_) for (u_, v_) in fw]
                pts = [(cx_ + (p[1] - cy_), cy_ + (p[0] - cx_)) for p in pts] if lungo == 0 else pts      # trasversale alla fibra
                LG.pezzo(f"{nome}_toppa_a_farfalla", LG.prisma(pts, ztop - 0.012, ztop + 0.0008), 0.002, 1 - lungo, spigoli=0.0008,
                         extra=lambda P_, N, c: c * 0.62)
        if piano == "assi_con_bordo_rialzato":                       # listelli contro il versato sul fronte e sui fianchi
            asse(f"{nome}_listello_fronte", x0, x1, y0, y0 + 0.022, ztop, ztop + 0.018, 0, voxel=0.003)
            for e_, s_ in ((x0, 1), (x1, -1)):
                asse(f"{nome}_listello_{'sx' if s_ > 0 else 'dx'}", min(e_, e_ + s_ * 0.022), max(e_, e_ + s_ * 0.022), y0, y1, ztop, ztop + 0.018, 1, voxel=0.003)
        # chiodi di testa che fermano le assi sui traversi
        for xx in np.linspace(x0 + 0.06, x1 - 0.06, max(2, int((x1 - x0) / 0.6) + 1)) if lungo == 0 else [x0 + 0.05, x1 - 0.05]:
            for (b0, b1) in [(None, None)]:
                pass
        return pezzi

    # ------------------------------------------------------------------ rivestimento di un lato (fronte e fianchi della cassa)
    def rivesti(nome, p0, p1, nrm, z0, z1):
        """Lato da p0 a p1 (piano xy), normale verso fuori nrm; costruito nel sistema locale (u lungo il lato, w fuori, z)."""
        p0, p1, nrm = np.asarray(p0, float), np.asarray(p1, float), np.asarray(nrm, float)
        t = (p1 - p0); Ls = float(np.linalg.norm(t)); t /= Ls
        def posa(Q):
            out = np.empty_like(Q); out[:, 0] = p0[0] + Q[:, 0] * t[0] + Q[:, 1] * nrm[0]; out[:, 1] = p0[1] + Q[:, 0] * t[1] + Q[:, 1] * nrm[1]; out[:, 2] = Q[:, 2]
            return out
        def bx(u0, u1, w0, w1, a, b): return scatola_bm(u0, u1, w0, w1, a, b)
        def pz(nm, bm, ax, voxel=0.005, locale=None, extra=None, seme=None):
            return LG.pezzo(nm, bm, voxel, ax, spigoli=0.002, posa=posa, locale=locale, extra=ex_legno(extra), seme=seme)
        if fronte == "assi_verticali":
            u = 0.0; j = 0
            while u < Ls - 0.02:
                w = min(rr.uniform(0.12, 0.22), Ls - u); g = rr.uniform(0.002, 0.006) if u + w < Ls - 0.01 else 0.0
                top = z1 + rr.normal(0, 0.003)
                pz(f"{nome}_asse_{j}", bx(u, u + w - g, -0.022, 0.0, z0 + 0.02, top), 2, seme=SEME * 30 + j + len(nome))
                for zz in (z0 + 0.13, z1 - 0.1):
                    for uu in (u + 0.03, u + w - g - 0.03): chiodi_su(posa(np.array([[uu, 0.0, zz]]))[0], np.array([nrm[0], nrm[1], 0.0]))
                u += w; j += 1
            for zz in (z0 + 0.13, z1 - 0.1):                     # traversi interni che tengono le assi
                pz(f"{nome}_traverso_{zz:.2f}", bx(0.03, Ls - 0.03, -0.022 - 0.025, -0.022, zz - 0.045, zz + 0.045), 0, voxel=0.006)
        elif fronte == "pannelli_a_specchiature":
            n_ = max(1, int(round(Ls / rr.uniform(0.45, 0.65)))); wst, wtr, wbo = 0.08, 0.09, 0.13
            usi = np.linspace(0, Ls, n_ + 1); sp_f = 0.032
            for j, uu in enumerate(usi):                         # montanti
                a_ = max(0, uu - wst / 2) if 0 < j < n_ else (0 if j == 0 else Ls - wst); b_ = a_ + wst if 0 < j < n_ else (wst if j == 0 else Ls)
                pz(f"{nome}_montante_{j}", bx(a_, b_, -sp_f, 0, z0, z1), 2, seme=SEME * 40 + j)
            mezzo = z1 - z0 > 0.75 and rr.random() < 0.6
            trav = [(z0, z0 + wbo), (z1 - wtr, z1)] + ([((z0 + z1) / 2 - wtr / 2, (z0 + z1) / 2 + wtr / 2)] if mezzo else [])
            for k_, (a_, b_) in enumerate(trav):
                pz(f"{nome}_traversa_{k_}", bx(wst / 2, Ls - wst / 2, -sp_f, 0, a_, b_), 0, seme=SEME * 41 + k_)
            fasce = [(z0 + wbo, z1 - wtr)] if not mezzo else [(z0 + wbo, (z0 + z1) / 2 - wtr / 2), ((z0 + z1) / 2 + wtr / 2, z1 - wtr)]
            for j in range(n_):
                u0 = usi[j] + (wst / 2 if j > 0 else wst); u1 = usi[j + 1] - (wst / 2 if j < n_ - 1 else wst)
                for k_, (a_, b_) in enumerate(fasce):
                    # specchiatura: tavola rientrata con il campo rialzato e smussato (bisellatura), oppure a pergamena
                    bm = bx(u0 - 0.006, u1 + 0.006, -sp_f + 0.004, -sp_f + 0.022, a_ - 0.006, b_ + 0.006)
                    uc, zc, hu, hz = (u0 + u1) / 2, (a_ + b_) / 2, (u1 - u0) / 2, (b_ - a_) / 2
                    def loc(P_, N, uc=uc, zc=zc, hu=hu, hz=hz):
                        fuori = P_[:, 1] > -sp_f + 0.015
                        du = hu - np.abs(P_[:, 0] - uc); dz = hz - np.abs(P_[:, 2] - zc); d = np.minimum(du, dz)
                        rialzo = np.clip(d / 0.035, 0, 1) * 0.008
                        if decoro == "intaglio_sul_fronte":       # pieghe «a pergamena» (linenfold), tardo medioevo
                            pieg = 0.006 * np.abs(np.sin((P_[:, 0] - uc) / hu * math.pi * 2.5)) * smooth(0.02, 0.05, dz) * smooth(0.0, 0.02, du)
                            rialzo = rialzo + pieg
                        P_[fuori, 1] += rialzo[fuori] - 0.008
                        return P_
                    pz(f"{nome}_specchiatura_{j}_{k_}", bm, 2, voxel=0.003, locale=loc, seme=SEME * 42 + j * 3 + k_)
        elif fronte == "aperta_con_ripiano":
            pz(f"{nome}_ripiano_basso", bx(0.0, Ls, -0.0, P * 0.6, z0 + 0.12, z0 + 0.145), 0)     # ripiano in vista fra le gambe
            pz(f"{nome}_fascia", bx(0.0, Ls, -0.025, 0.0, z1 - 0.12, z1), 0)
        return posa

    # ------------------------------------------------------------------ cassa del bancone di assi (montanti, telaio, fronte, ripiano dell'oste)
    def cassa(x0, x1, y0, y1, ztop, lati_rivestiti, nome="cassa"):
        zt = ztop - SP; g = 0.07
        nx = max(2, int(math.ceil((x1 - x0) / 1.1)) + 1); ny = max(2, int(math.ceil((y1 - y0) / 1.1)) + 1)
        punti = set()
        for xx in np.linspace(x0 + g / 2 + 0.025, x1 - g / 2 - 0.025, nx):
            for yy in (y0 + g / 2 + 0.025, y1 - g / 2 - 0.025): punti.add((round(xx, 4), round(yy, 4)))
        for yy in np.linspace(y0 + g / 2 + 0.025, y1 - g / 2 - 0.025, ny):
            for xx in (x0 + g / 2 + 0.025, x1 - g / 2 - 0.025): punti.add((round(xx, 4), round(yy, 4)))
        for j, (xx, yy) in enumerate(sorted(punti)):
            asse(f"{nome}_montante_{j}", xx - g / 2, xx + g / 2, yy - g / 2, yy + g / 2, 0.0, zt, 2, voxel=0.006, spigoli=0.003)
        for yy in (y0 + 0.025, y1 - 0.025 - 0.06):               # correnti sotto il piano
            asse(f"{nome}_corrente_{yy:.2f}", x0 + 0.025, x1 - 0.025, yy, yy + 0.06, zt - 0.09, zt, 0, voxel=0.006)
        for xx in np.linspace(x0 + 0.025, x1 - 0.085, nx):        # traversi su cui poggia il piano
            asse(f"{nome}_traverso_{xx:.2f}", xx, xx + 0.06, y0 + 0.025, y1 - 0.025, zt - 0.07, zt, 1, voxel=0.006)
        # ripiano dell'oste (verso +y) e fondo
        asse(f"{nome}_ripiano_oste", x0 + 0.1, x1 - 0.1, (y0 + y1) / 2, y1 - 0.03, 0.42, 0.445, 0, voxel=0.005)
        asse(f"{nome}_fondo", x0 + 0.03, x1 - 0.03, y0 + 0.03, y1 - 0.03, 0.04, 0.062, 0, voxel=0.006)
        for (p0, p1, nrm) in lati_rivestiti: rivesti(f"{nome}_lato_{len(p0) and int((p0[0] + 9) * 10)}_{int((p0[1] + 9) * 10)}", p0, p1, nrm, 0.0, zt)
        if fronte == "assi_verticali" or fronte == "pannelli_a_specchiature":   # zoccolo contro i calci e l'umido
            for (p0, p1, nrm) in lati_rivestiti:
                p0a, p1a = np.asarray(p0), np.asarray(p1); w_ = 0.025
                xs = sorted([p0a[0], p1a[0]]); ys = sorted([p0a[1], p1a[1]])
                if abs(nrm[1]) > 0.5: asse(f"{nome}_zoccolo_{xs[0]:.2f}_{ys[0]:.2f}", xs[0], xs[1], ys[0] - (0.022 + w_ if nrm[1] < 0 else 0) + (0.022 if nrm[1] > 0 else 0), ys[0] + (0 if nrm[1] < 0 else 0.022 + w_), 0.0, 0.11, 0, voxel=0.005)
                else: asse(f"{nome}_zoccolo_{xs[0]:.2f}_{ys[0]:.2f}", xs[0] - (0.022 + w_ if nrm[0] < 0 else 0) + (0.022 if nrm[0] > 0 else 0), xs[0] + (0 if nrm[0] < 0 else 0.022 + w_), ys[0], ys[1], 0.0, 0.11, 1, voxel=0.005)

    def cavalletto(nome, xc, yc0, yc1, zsotto):
        """Cavalletto: cappello lungo y e quattro gambe divaricate, incastrate nel cappello (Tacuinum: tavole su cavalletti)."""
        asse(f"{nome}_cappello", xc - 0.045, xc + 0.045, yc0, yc1, zsotto - 0.075, zsotto, 1, voxel=0.006, spigoli=0.003)
        for sy, yy in ((-1, yc0 + 0.07), (1, yc1 - 0.07)):
            for sx in (-1, 1):
                a = np.array([xc + sx * 0.03, yy, zsotto - 0.04]); b = np.array([xc + sx * rr.uniform(0.17, 0.22), yy + sy * rr.uniform(0.06, 0.12), 0.0])
                bm, ps = trave_fra(a, b, 0.05, 0.045); LG.pezzo(f"{nome}_gamba_{sy}_{sx}", bm, 0.006, 0, spigoli=0.003, posa=ps, extra=ex_legno())
        # traverso basso fra le gambe di ogni testa
        for sy, yy in ((-1, yc0 + 0.07), (1, yc1 - 0.07)):
            asse(f"{nome}_crociera_{sy}", xc - 0.16, xc + 0.16, yy + sy * 0.045 - 0.015, yy + sy * 0.045 + 0.015, 0.22, 0.27, 0, voxel=0.005)

    # ------------------------------------------------------------------ il banco, secondo il tipo
    ZT = HC; Y_FRONTE = Y0 - SB                                       # bordo del piano verso chi beve
    SUPERFICI = []                                                    # (x0, x1, y0, y1, z) dove si posano gli oggetti
    if tipo == "bancone_di_assi":
        lati = [((XL, Y0), (XR - (P if ELLE else 0), Y0), (0, -1)), ((XL, Y1), (XL, Y0), (-1, 0))]
        if not ELLE: lati.append(((XR, Y0), (XR, Y1), (1, 0)))
        cassa(XL, XR, Y0, Y1, ZT, lati)
        piano_su(XL - 0.03, XR + 0.03, Y_FRONTE, Y1 + 0.02, ZT, yfr=Y_FRONTE)
        SUPERFICI.append((XL + 0.1, XR - 0.1 - (P if ELLE else 0), Y_FRONTE + 0.08, Y1 - 0.08, ZT))
        if ELLE:
            ya = Y0 - LB
            cassa(XR - P, XR, ya, Y0 + 0.001, ZT, [((XR - P, Y0), (XR - P, ya), (-1, 0)), ((XR - P, ya), (XR, ya), (0, -1)), ((XR, ya), (XR, Y1), (1, 0))], nome="braccio")
            piano_su(XR - P - SB, XR + 0.03, ya - SB, Y_FRONTE - 0.0015, ZT, nome="piano_braccio", lungo=1, yfr=ya - SB)
        if RIBALTA:
            # passaggio dell'oste a un capo: un tratto del piano incernierato, alzato, e un cancelletto a mezza altezza
            xa, xb = XL - 0.03, XL + 0.6
            for o in list(bpy.data.objects):
                pass
            hinge_x = xb
            def alza(Q):
                Q = Q.copy(); Q[:, 0] -= hinge_x; Q[:, 2] -= ZT; Q = ruota(Q, "y", -math.radians(rr.uniform(95, 105))); Q[:, 0] += hinge_x; Q[:, 2] += ZT; return Q
            LG.pezzo("ribalta_piano", scatola_bm(xa, xb - 0.004, Y_FRONTE, Y1 + 0.02, ZT - SP, ZT), 0.004, 0, spigoli=0.002, posa=alza, extra=ex_legno())
            for yy in (Y_FRONTE + 0.08, Y1 - 0.08):              # bandelle di ferro della ribalta
                solido(LG, f"bandella_{yy:.2f}", scatola_bm(xb - 0.16, xb + 0.12, yy - 0.016, yy + 0.016, ZT, ZT + 0.004), 0, c_ferro(SEME + 51), m_ferro)
            R.registro["scelte"]["ribalta"] = "tratto del piano alzato sul capo destro dell'oste, con bandelle"
    elif tipo == "tavola_su_cavalletti":
        nT = 2 if L < 2.6 else 3
        for j, xx in enumerate(np.linspace(XL + 0.32, XR - 0.32, nT)): cavalletto(f"cavalletto_{j}", xx, Y0 + 0.02, Y1 - 0.02, ZT - SP)
        piano_su(XL, XR, Y_FRONTE, Y1, ZT, yfr=Y_FRONTE)
        SUPERFICI.append((XL + 0.08, XR - 0.08, Y_FRONTE + 0.08, Y1 - 0.08, ZT))
    elif tipo == "banco_in_muratura_con_piano":
        def muratura_banco(nome, x0, x1, y0, y1):
            MU.scatola(nome, tipo_muro, x1 - x0, y1 - y0, ZT - SP, ((x0 + x1) / 2, (y0 + y1) / 2, (ZT - SP) / 2), SEME * 100 + 31 + len(nome), senza=("sotto", "sopra"))
        muratura_banco("muratura", XL, XR, Y0, Y1)
        piano_su(XL - 0.04, XR + 0.04, Y_FRONTE, Y1 + 0.03, ZT, yfr=Y_FRONTE)
        SUPERFICI.append((XL + 0.1, XR - 0.1 - (P if ELLE else 0), Y_FRONTE + 0.08, Y1 - 0.08, ZT))
        if ELLE:
            ya = Y0 - LB; muratura_banco("muratura_braccio", XR - P, XR, ya, Y0)
            piano_su(XR - P - SB, XR + 0.04, ya - SB, Y_FRONTE - 0.0015, ZT, nome="piano_braccio", lungo=1, yfr=ya - SB)
    elif tipo == "botti_con_asse":
        pass                                                      # tavoloni posati dopo, quando le botti ci sono
    elif tipo == "sportello_della_dispensa":
        a0, a1, zs, zt = APERTURA
        # telaio di legno della bocca, mensoloni sotto la mensola verso la sala, sportello aperto verso la dispensa
        for s_, xx in ((-1, a0), (1, a1)):
            asse(f"stipite_{'dx' if s_ < 0 else 'sx'}", xx - (0.07 if s_ < 0 else 0) + (0 if s_ < 0 else 0), xx + (0 if s_ < 0 else 0.07) - (0.0 if s_ < 0 else 0), -0.012, 0.06, zs, zt, 2, voxel=0.005)
            bm, ps = trave_fra(np.array([xx - s_ * 0.06, -0.01, zs - 0.33]), np.array([xx - s_ * 0.06, -P + 0.05, zs - 0.06]), 0.05, 0.05)
            LG.pezzo(f"mensolone_{s_}", bm, 0.005, 0, spigoli=0.002, posa=ps, extra=ex_legno())
        aperto = rr.random() < 0.5
        hw = (a1 - a0)
        def anta_posa(Q):
            Q = Q.copy(); Q[:, 0] -= a1; Q[:, 1] -= T_MURO; Q = ruota(Q, "z", math.radians(-100 if aperto else -8)); Q[:, 0] += a1; Q[:, 1] += T_MURO; return Q
        for j, (u0, u1) in enumerate(zip(np.linspace(a0 + 0.005, a1 - 0.005, 4)[:-1], np.linspace(a0 + 0.005, a1 - 0.005, 4)[1:])):
            LG.pezzo(f"sportello_asse_{j}", scatola_bm(u0 + 0.002, u1 - 0.002, T_MURO, T_MURO + 0.025, zs + 0.005, zt - 0.01), 0.004, 2, spigoli=0.002, posa=anta_posa, extra=ex_legno())
        for zz in (zs + 0.1, zt - 0.12):
            LG.pezzo(f"sportello_traverso_{zz:.2f}", scatola_bm(a0 + 0.04, a1 - 0.04, T_MURO + 0.025, T_MURO + 0.05, zz - 0.04, zz + 0.04), 0.004, 0, spigoli=0.002, posa=anta_posa, extra=ex_legno())
            solido(LG, f"sportello_bandella_{zz:.2f}", scatola_bm(a1 - 0.32, a1 + 0.05, T_MURO - 0.004, T_MURO, zz - 0.018, zz + 0.018), 0, c_ferro(SEME + 52), m_ferro, posa=anta_posa)
        SUPERFICI.append((a0 + 0.05, a1 - 0.05, -P + 0.05, -0.02, zs))
        SUPERFICI.append((a0 + 0.05, a1 - 0.05, T_MURO + 0.03, T_MURO + 0.15, zs))
    elif tipo == "finestra_banco":
        a0, a1, zs, zt = APERTURA; PR = P
        # ribalta: tavola incernierata sotto il davanzale, abbassata in fuori; scuro di sopra alzato a tettoia, retto da due aste
        ribalta = []
        for j, (u0, u1) in enumerate(zip(np.linspace(-PR, -0.06, 3)[:-1], np.linspace(-PR, -0.06, 3)[1:])):
            ribalta.append(LG.pezzo(f"ribalta_asse_{j}", scatola_bm(a0 + 0.01, a1 - 0.01, u0 + 0.001, u1 - 0.001, zs - 0.04, zs - 0.004), 0.004, 0, spigoli=0.002,
                                    locale=forma_piano(-PR, zs - 0.004), extra=ex_legno(lambda P_, N, c: segni_piano(P_, N, c, -PR)), seme=SEME * 50 + j))
        for xx in (a0 + 0.1, a1 - 0.1):
            LG.pezzo(f"ribalta_traverso_{xx:.2f}", scatola_bm(xx - 0.03, xx + 0.03, -PR + 0.02, -0.06, zs - 0.07, zs - 0.04), 0.004, 1, spigoli=0.002, extra=ex_legno())
            solido(LG, f"ribalta_bandella_{xx:.2f}", scatola_bm(xx - 0.017, xx + 0.017, -0.2, 0.0, zs - 0.075, zs - 0.071), 0, c_ferro(SEME + 53), m_ferro)
        if rr.random() < 0.55:                                       # catene ai lati, fissate alle mazzette
            for xx in (a0 + 0.04, a1 - 0.04):
                p0 = np.array([xx, -PR + 0.03, zs - 0.004]); p1 = np.array([xx, -0.004, zs + 0.55])
                d = p1 - p0; Lc = np.linalg.norm(d); t = d / Lc; bm = bmesh.new(); n_ = int(Lc / 0.045)
                for k in range(n_):
                    c = p0 + t * (k + 0.5) * Lc / n_; e = np.array([1.0, 0, 0]) if k % 2 == 0 else np.cross(t, [1.0, 0, 0])
                    ring = [c + t * (0.024 * math.cos(2 * math.pi * q / 10)) + e * (0.013 * math.sin(2 * math.pi * q / 10)) for q in range(10)]
                    sub = tubo(ring + [ring[0]], 0.0035, 5); me = bpy.data.meshes.new("_c"); sub.to_mesh(me); sub.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)
                solido(LG, f"catena_ribalta_{xx:.2f}", bm, 0, c_ferro(SEME + 54, 0.6), m_ferro)
            R.registro["scelte"]["regge_la_ribalta"] = "catene"
        else:                                                        # saette di legno contro il muro
            for xx in (a0 + 0.08, a1 - 0.08):
                bm, ps = trave_fra(np.array([xx, -0.02, zs - 0.42]), np.array([xx, -PR + 0.08, zs - 0.07]), 0.05, 0.05)
                LG.pezzo(f"saetta_{xx:.2f}", bm, 0.005, 0, spigoli=0.002, posa=ps, extra=ex_legno())
            R.registro["scelte"]["regge_la_ribalta"] = "saette di legno"
        ang = math.radians(rr.uniform(55, 75)); hs = zt - zs
        def tettoia(Q):
            Q = Q.copy(); Q[:, 2] -= zt + 0.16; Q[:, 1] -= 0.0; Q = ruota(Q, "x", -ang); Q[:, 2] += zt + 0.16; return Q
        for j, (u0, u1) in enumerate(zip(np.linspace(a0, a1, 4)[:-1], np.linspace(a0, a1, 4)[1:])):
            LG.pezzo(f"scuro_asse_{j}", scatola_bm(u0 + 0.002, u1 - 0.002, -0.028, -0.004, zt + 0.16 - hs, zt + 0.16), 0.004, 2, spigoli=0.002, posa=tettoia, extra=ex_legno())
        for zz in (zt + 0.16 - hs + 0.1, zt + 0.06):
            LG.pezzo(f"scuro_traverso_{zz:.2f}", scatola_bm(a0 + 0.05, a1 - 0.05, -0.05, -0.028, zz - 0.04, zz + 0.04), 0.004, 0, spigoli=0.002, posa=tettoia, extra=ex_legno())
        tip = tettoia(np.array([[a0 + 0.1, -0.05, zt + 0.16 - hs + 0.04], [a1 - 0.1, -0.05, zt + 0.16 - hs + 0.04]]))
        for k, pt in enumerate(tip):                                 # aste che reggono lo scuro, piantate sulla ribalta
            bm, ps = trave_fra(np.array([pt[0], -PR + 0.06, zs - 0.004]), pt, 0.03, 0.03)
            LG.pezzo(f"asta_scuro_{k}", bm, 0.004, 0, spigoli=0.0015, posa=ps, extra=ex_legno())
        SUPERFICI.append((a0 + 0.08, a1 - 0.08, -PR + 0.07, -0.08, zs - 0.004))

    # ------------------------------------------------------------------ dietro: botti, scaffale, mensole
    def spina_su(nome, pt):
        """Spina sulla testa della botte: cannella di legno o d'ottone con la chiave, o zipolo (tappo conico senza rubinetto)."""
        pt = np.asarray(pt, float)
        if spina == "zipolo":
            bm = LG.tornio([(0, 0.016), (0.03, 0.013), (0.05, 0.009), (0.055, 0.0)], 12)
            LG.pezzo(f"{nome}_zipolo", bm, 0.002, 2, spigoli=0.0008, posa=lambda Q: ruota(Q, "x", math.pi / 2) + pt + [0, 0.005, 0], extra=ex_legno())
            return
        corpo = [(0, 0.017), (0.02, 0.016), (0.03, 0.013), (0.11, 0.011), (0.13, 0.012), (0.14, 0.0)]
        bm = LG.tornio(corpo, 12)
        posa = lambda Q: ruota(Q, "x", math.pi / 2) + pt + [0, 0.01, 0]
        chiave = LG.tornio([(0, 0.006), (0.05, 0.006), (0.055, 0.012), (0.075, 0.012), (0.08, 0.0)], 10)
        pchiave = lambda Q: Q * [1.6, 0.6, 1] + pt + [0, -0.055, 0.006]
        becco = LG.tornio([(0, 0.008), (0.035, 0.007), (0.04, 0.0)], 10)
        pbecco = lambda Q: ruota(Q, "x", math.pi) + pt + [0, -0.12, -0.002]
        if spina == "cannella_di_ottone":
            def c_ott(P_, N, k):
                c = np.repeat(SC_(TINTE["ottone"])[None], len(P_), 0) * (1 + 0.1 * LG.rumore(P_, 50, 3, SEME))[:, None]
                return LG.mescola(c, np.clip(k * 5, 0, 1), np.array([0.05, 0.08, 0.05]), 0.5 * ETA)       # verderame nei cavi
            for nm, b_, p_ in (("cannella", bm, posa), ("chiave", chiave, pchiave), ("becco", becco, pbecco)): solido(LG, f"{nome}_{nm}", b_, 0.0015, c_ott, m_ottone, posa=p_)
        else:
            for nm, b_, p_ in (("cannella", bm, posa), ("chiave", chiave, pchiave), ("becco", becco, pbecco)):
                LG.pezzo(f"{nome}_{nm}", b_, 0.002, 2 if nm != "chiave" else 2, spigoli=0.0008, posa=p_, extra=ex_legno(lambda P_, N, c: c * 0.85))

    if BOTTI:
        xs = np.linspace(-(len(BOTTI) - 1) * 0.55, (len(BOTTI) - 1) * 0.55, len(BOTTI))
        for j, h in enumerate(BOTTI):
            m = monta(h, math.pi / 2, allinea={"x": xs[j], "y_max": YW - 0.04, "z_min": 0.0})
            if not m: continue
            sp_o = [o for o in m["oggetti"] if "spina" in o.name]
            if sp_o:
                b = np.array([list(o.matrix_world @ Vector(c)) for o in sp_o for c in o.bound_box]); pt = (b.min(0) + b.max(0)) / 2; pt[1] = b.max(0)[1] - 0.005
                for o in sp_o: bpy.data.objects.remove(o)
                if spina != "cannella_di_legno" or rr.random() < 2: spina_su(f"botte_{j}_spina", pt)
            # vaschetta di raccolta sotto la spina
            if rr.random() < 0.5:
                h2 = None
    if SCAFF:
        m = monta(SCAFF, 0.0, allinea={"x": rr.uniform(-L / 4, L / 4), "z_min": 0.0})
        if m:
            fy = m["fogli"].get("muro")
            dy = (YW - fy[0]) if fy else (YW - 0.01 - m["hi"][1])
            for o in m["oggetti"]: o.location.y += dy
    if dietro == "mensole_a_muro_e_pioli":
        lm = min(L, 2.4)
        for k_, zz in enumerate((1.35, 1.75)):
            asse(f"mensola_{k_}", -lm / 2, lm / 2, YW - 0.24, YW - 0.005, zz, zz + 0.03, 0, voxel=0.005)
            for xx in (-lm / 2 + 0.2, lm / 2 - 0.2):
                bm, ps = trave_fra(np.array([xx, YW - 0.01, zz - 0.2]), np.array([xx, YW - 0.2, zz - 0.005]), 0.035, 0.035)
                LG.pezzo(f"mensola_saetta_{k_}_{xx:.1f}", bm, 0.004, 0, spigoli=0.0015, posa=ps, extra=ex_legno())
                asse(f"mensola_ritto_{k_}_{xx:.1f}", xx - 0.0175, xx + 0.0175, YW - 0.04, YW - 0.005, zz - 0.25, zz, 2, voxel=0.004)
            for q in range(int(rr.integers(2, 4))):
                h = stoviglia(["ciotola", "brocca", "orcio_da_dispensa", "bottiglia_o_fiasca"][int(rr.integers(4))])
                monta(h, rr.uniform(-0.4, 0.4), allinea={"x": -lm / 2 + 0.3 + q * (lm - 0.6) / 3, "y": YW - 0.12, "z_min": zz + 0.03})

    # ------------------------------------------------------------------ botti sotto il tavolone (tipo botti_con_asse)
    if SOTTO:
        xs = np.linspace(XL + 0.35, XR - 0.35, len(SOTTO)); alti = []
        for j, h in enumerate(SOTTO):
            m = monta(h, rr.uniform(0, 6.28), allinea={"x": xs[j], "y": (Y0 + Y1) / 2, "z_min": 0.0})
            if m: alti.append(m["hi"][2])
        ZT = (max(alti) if alti else HC - SP) + SP
        if ZT < 0.85:                                             # botti basse: tavoloni rialzati su due ceppi squadrati per botte
            alza_ = 0.9 - ZT
            for j, xx in enumerate(xs):
                asse(f"zeppa_{j}", xx - 0.16, xx + 0.16, (Y0 + Y1) / 2 - 0.05, (Y0 + Y1) / 2 + 0.05, ZT - SP, ZT - SP + alza_, 0, voxel=0.006, spigoli=0.004)
            ZT += alza_; R.avvisi.append(f"botti basse ({ZT - alza_:.2f} m): tavoloni rialzati di {alza_:.2f} m su travetti")
        HC = ZT
        for j, xx in enumerate(xs):                                    # zeppe dove la botte non arriva al tavolone
            pass
        piano_su(XL, XR, Y_FRONTE, Y1 + 0.02, ZT, yfr=Y_FRONTE)
        SUPERFICI.append((XL + 0.08, XR - 0.08, Y_FRONTE + 0.08, Y1 - 0.08, ZT))

    # ------------------------------------------------------------------ oggetti sul piano: posti in fila lungo il piano, senza toccarsi
    def lume(xc, yc, z):
        """Candela di sego su candeliere a punta di ferro, o lucerna di terracotta a becco; fiamma accesa."""
        if LUS < 0.35 and rr.random() < 0.6:
            prof = [(0, 0.0), (0.0, 0.04), (0.012, 0.045), (0.028, 0.05), (0.032, 0.044), (0.03, 0.03), (0.04, 0.012), (0.042, 0.0)]
            bm = LG.tornio([(z_, r_) for (r_, z_) in [(0.0, 0.0), (0.045, 0.0), (0.05, 0.012), (0.045, 0.03), (0.04, 0.032), (0.0, 0.026)]], 18)
            solido(LG, "lucerna", bm, 0.002, c_tinta("terracotta_lucerna", seme=SEME + 61), m_coccio, posa=posa_rt(rr.uniform(0, 6), (xc, yc, z)))
            bm = LG.tornio([(0, 0.007), (0.025, 0.006), (0.03, 0.0)], 8)
            solido(LG, "lucerna_becco", bm, 0.0015, c_tinta("terracotta_lucerna", seme=SEME + 62), m_coccio, posa=lambda Q: ruota(Q, "y", math.pi / 2) + [xc + 0.035, yc, z + 0.018])
            fz = (xc + 0.068, yc, z + 0.026)
        else:
            bm = LG.tornio([(0, 0.055), (0.008, 0.055), (0.012, 0.02), (0.02, 0.008), (0.1, 0.006), (0.105, 0.025), (0.112, 0.025), (0.115, 0.0)], 14)
            solido(LG, "candeliere", bm, 0.002, c_ferro(SEME + 63, 0.5), m_ferro, posa=posa_rt(0, (xc, yc, z)))
            hc = rr.uniform(0.06, 0.16)
            def loc(P_, N):                                           # colature di sego
                a = np.arctan2(P_[:, 1], P_[:, 0]); col = np.clip(np.sin(a * 5 + 1.3) * 1.4 - 0.4, 0, 1) * smooth(hc * 0.3, hc, P_[:, 2])
                P_[:, :2] *= (1 + 0.25 * col)[:, None]; return P_
            bm = LG.tornio([(0, 0.0), (0.0, 0.013), (hc - 0.01, 0.012), (hc, 0.006), (hc, 0.0)], 16)
            solido(LG, "candela", bm, 0.0015, c_tinta("sego", 0.06, 60, SEME + 64, 0.2), m_cera, posa=posa_rt(0, (xc, yc, z + 0.115)), locale=loc)
            fz = (xc, yc, z + 0.115 + hc + 0.004)
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=8, radius=1.0)
        for v in bm.verts: x_, y_, z_ = v.co; t_ = (z_ + 1) / 2; v.co = (x_ * 0.006 * (1 - t_ ** 1.5), y_ * 0.006 * (1 - t_ ** 1.5), t_ * 0.028)
        solido(LG, "fiamma", bm, 0, lambda P_, N, k: np.repeat(SC_(TINTE["fiamma"])[None], len(P_), 0), m_fiamma, posa=posa_rt(0, fz))
        li = bpy.data.lights.new("luce_lume", "POINT"); li.energy = 8; li.color = (1.0, 0.72, 0.4); li.shadow_soft_size = 0.02
        lo_ = bpy.data.objects.new("luce_lume", li); lo_.location = (fz[0], fz[1], fz[2] + 0.03); bpy.context.scene.collection.objects.link(lo_)

    def formaggio(xc, yc, z):
        """Forma di formaggio stagionato con uno spicchio tagliato: crosta ocra, pasta chiara con occhiature."""
        R_ = rr.uniform(0.09, 0.14); H_ = rr.uniform(0.06, 0.1); g0 = rr.uniform(0.5, 1.1)
        n = 48; pts = [(0.0, 0.0)] + [(R_ * math.cos(g0 + (2 * math.pi - g0) * i / n), R_ * math.sin(g0 + (2 * math.pi - g0) * i / n)) for i in range(n + 1)]
        bm = LG.prisma(pts, 0, H_)
        def loc(P_, N):
            r = np.hypot(P_[:, 0], P_[:, 1]); s = 1 + 0.07 * np.sin(np.clip(P_[:, 2] / H_, 0, 1) * math.pi) * smooth(R_ * 0.7, R_, r)
            P_[:, :2] *= s[:, None]; return P_
        def col(P_, N, k):
            r = np.hypot(P_[:, 0] - xc, P_[:, 1] - yc); zz = P_[:, 2] - z
            crosta = np.maximum(smooth(R_ - 0.012, R_ - 0.004, r), np.maximum(smooth(0.006, 0.0, zz), smooth(H_ - 0.006, H_, zz)))
            c = np.repeat(SC_(TINTE["formaggio_pasta"])[None], len(P_), 0) * (1 + 0.05 * LG.rumore(P_, 40, 3, SEME))[:, None]
            occh = smooth(0.55, 0.75, LG.rumore(P_, 90, 2, SEME + 3)) * (1 - crosta)
            c = c * (1 - 0.35 * occh)[:, None]
            cr = np.repeat(SC_(TINTE["formaggio_crosta"])[None], len(P_), 0) * (1 + 0.2 * LG.rumore(P_, 25, 4, SEME + 4))[:, None]
            return c * (1 - crosta[:, None]) + cr * crosta[:, None]
        solido(LG, "formaggio", bm, 0.0035, col, m_cibo, posa=posa_rt(rr.uniform(0, 6), (xc, yc, z)), locale=loc)
        # coltello posato accanto
        coltello(xc + R_ * 0.4, yc - R_ - 0.03, z)

    def coltello(xc, yc, z):
        lama = [(0, -0.011), (0.15, -0.009), (0.19, 0.0), (0.16, 0.012), (0, 0.012)]
        a_ = rr.uniform(-0.5, 0.5)
        def c_lama(P_, N, k):
            c = np.repeat(SC_(TINTE["acciaio"])[None], len(P_), 0) * (1 + 0.1 * LG.rumore(P_, 60, 3, SEME + 70))[:, None]
            return LG.mescola(c, smooth(0.3, 0.8, LG.rumore(P_, 20, 3, SEME + 71)), SC_(RUGGINE), 0.3 * ETA)
        solido(LG, "coltello_lama", LG.prisma(lama, 0, 0.0022), 0, c_lama, m_ferro, posa=posa_rt(a_, (xc, yc, z)))
        LG.pezzo("coltello_manico", LG.prisma([(-0.11, -0.011), (0, -0.012), (0, 0.013), (-0.11, 0.011)], -0.004, 0.012), 0.002, 0, spigoli=0.001,
                 posa=posa_rt(a_, (xc, yc, z + 0.004)), extra=ex_legno(lambda P_, N, c: c * 0.75))

    def taglie(xc, yc, z):
        """Taglie di conto: bastoncini con tacche a gruppi, legati con uno spago."""
        n_ = int(rr.integers(3, 7)); a_ = rr.uniform(-0.4, 0.4)
        for j in range(n_):
            Lt = rr.uniform(0.14, 0.28); tac = sorted(rr.uniform(0.02, Lt - 0.03, int(rr.integers(4, 14))))
            def loc(P_, N, tac=tac):
                for t_ in tac:
                    m = (np.abs(P_[:, 0] - t_) < 0.0028) & (P_[:, 2] > 0.008)
                    P_[m, 2] -= (0.0028 - np.abs(P_[m, 0] - t_)) * 1.4
                return P_
            LG.pezzo(f"taglia_{j}", scatola_bm(0, Lt, -0.006, 0.006, 0, 0.012), 0.0018, 0, spigoli=0.0008, locale=loc,
                     posa=lambda Q, j=j: posa_rt(a_ + rr.normal(0, 0.06), (xc - 0.1 + rr.normal(0, 0.01), yc + (j - n_ / 2) * 0.014, z + (0.012 if j % 3 == 2 else 0)))(Q),
                     extra=ex_legno(), seme=SEME * 60 + j)

    def panno(x0, x1, yfr, z):
        """Panno ripiegato sul bordo del piano verso chi beve: foglio a griglia con le pieghe, che ricade sul fronte."""
        w_ = rr.uniform(0.3, 0.45); xc = rr.uniform(x0 + w_, x1 - w_); dentro = rr.uniform(0.12, 0.2); giu = rr.uniform(0.12, 0.25)
        nu, nv = 36, 40; bm = bmesh.new(); vs = []
        for i in range(nv):
            s = i / (nv - 1) * (dentro + 0.02 + giu)
            row = []
            for j in range(nu):
                u = (j / (nu - 1) - 0.5) * w_
                if s < dentro: p = (xc + u, yfr + dentro - s, z + 0.0025)
                elif s < dentro + 0.02:
                    a = (s - dentro) / 0.02 * math.pi / 2; p = (xc + u, yfr - 0.006 * math.sin(a), z + 0.0025 - 0.006 * (1 - math.cos(a)))
                else: p = (xc + u * (1 + 0.15 * (s - dentro) / giu), yfr - 0.006 - 0.02 * ((s - dentro - 0.02) / giu) ** 2, z - 0.004 - (s - dentro - 0.02))
                row.append(bm.verts.new(p))
            vs.append(row)
        for i in range(nv - 1):
            for j in range(nu - 1): bm.faces.new((vs[i][j], vs[i][j + 1], vs[i + 1][j + 1], vs[i + 1][j]))
        def loc(P_, N):
            pieg = 0.006 * np.sin((P_[:, 0] - xc) * 45 + 3 * LG.rumore(P_, 6, 3, SEME + 81)) * smooth(z - 0.01, z - 0.1, P_[:, 2])
            P_[:, 1] -= np.abs(pieg); P_[:, 2] += 0.002 * LG.rumore(P_, 25, 3, SEME + 82) * (P_[:, 2] > z - 0.002); return P_
        LG.pezzo("panno", bm, 0.0, 0, materia="tessuto", foglio=0.002, locale=loc)

    posti = []
    for (x0, x1, y0_, y1_, z) in SUPERFICI[:1]:
        xs_ = x0; ordine = list(SUL); rr.shuffle(ordine)
        for (h, w) in ordine:
            if xs_ + w > x1: R.avvisi.append(f"piano troppo corto per {h if isinstance(h, str) else h['nota']}"); continue
            xc = xs_ + w / 2; yc = rr.uniform(y0_ + w / 2 * 0.6, max(y0_ + w / 2 * 0.6 + 0.001, y1_ - w / 2 * 0.6)); xs_ += w + rr.uniform(0.02, 0.08)
            if isinstance(h, str):
                {"lume": lume, "formaggio": formaggio, "taglie": taglie}[h](xc, yc, z)
            else:
                m = monta(h, rr.uniform(-0.8, 0.8) + (math.pi if rr.random() < 0.5 else 0), allinea={"x": xc, "y": yc, "z_min": z})
                if m and h["nota"] == "piatto_o_tagliere" and "tagliere_e_coltello" in sopra and h["ricetta"]["scelte"]["contenuto"] == "vuoto":
                    coltello(xc - 0.05, yc, float(m["hi"][2]) - 0.006)
            posti.append(xc)
    if len(SUPERFICI) > 1:                                         # sportello: due boccali anche sulla mensola di dentro
        x0, x1, y0_, y1_, z = SUPERFICI[1]
        for q in range(2): monta(stoviglia("boccale_con_coperchio"), rr.uniform(0, 6.28), allinea={"x": x0 + 0.12 + q * 0.2, "y": (y0_ + y1_) / 2, "z_min": z})
    if "panno" in sopra and SUPERFICI:
        x0, x1, y0_, y1_, z = SUPERFICI[0]; panno(x0, x1, y0_ - 0.08, z)

    # ------------------------------------------------------------------ appesi: pioli col boccale, pertica con aglio, cipolle, salumi; frasca fuori
    if PIOLI_B:
        yw_ = YW if not MURO_T else YW
        lp = min(L, 0.25 * len(PIOLI_B) + 0.3)
        asse("rastrello_pioli", -lp / 2, lp / 2, yw_ - 0.025, yw_ - 0.002, 1.5, 1.6, 0, voxel=0.004)
        for j, h in enumerate(PIOLI_B):
            xx = -lp / 2 + 0.2 + j * (lp - 0.4) / max(1, len(PIOLI_B) - 1)
            bm = LG.tornio([(0, 0.012), (0.09, 0.01), (0.1, 0.014), (0.11, 0.0)], 10)
            LG.pezzo(f"piolo_{j}", bm, 0.002, 2, spigoli=0.001, posa=lambda Q, xx=xx: ruota(Q, "x", math.pi / 2 + 0.2) + [xx, yw_ - 0.02, 1.56], extra=ex_legno())
            monta(h, math.pi, allinea={"x": xx, "y_max": yw_ - 0.03, "z_max": 1.6})
    if any(a in appeso for a in ("mazzi_d_aglio_e_cipolle", "prosciutto_o_salsicce")):
        ypt = YW - 0.45 if not MURO_T else YW - 0.45; zpt = 2.15; lpt = min(L + 0.4, 2.6)
        bm, ps = trave_fra(np.array([-lpt / 2, ypt, zpt]), np.array([lpt / 2, ypt, zpt]), 0.04, 0.04)
        LG.pezzo("pertica", bm, 0.005, 0, spigoli=0.002, posa=ps, extra=ex_legno())
        for s_ in (-1, 1):                                          # ganci al muro
            solido(LG, f"gancio_pertica_{s_}", tubo([[s_ * (lpt / 2 - 0.15), YW, zpt + 0.25], [s_ * (lpt / 2 - 0.15), ypt, zpt + 0.25], [s_ * (lpt / 2 - 0.15), ypt, zpt - 0.03],
                                                    [s_ * (lpt / 2 - 0.15), ypt + 0.03, zpt - 0.03]], 0.006, 6), 0, c_ferro(SEME + 90), m_ferro)
        xx = -lpt / 2 + 0.3; k_ = 0
        cose = (["treccia_aglio", "treccia_cipolle"] if "mazzi_d_aglio_e_cipolle" in appeso else []) + (["prosciutto", "salsicce"] if "prosciutto_o_salsicce" in appeso else [])
        for cosa in cose:
            if xx > lpt / 2 - 0.25: break
            lun = rr.uniform(0.35, 0.6)
            corda = [[xx, ypt, zpt + 0.02], [xx, ypt, zpt - 0.1]]
            solido(LG, f"corda_{k_}", tubo(corda, 0.004, 5), 0, c_tinta("corda", seme=SEME + 91), m_fibra)
            if cosa.startswith("treccia"):
                nome_c = "aglio" if cosa == "treccia_aglio" else "cipolla"
                bulbi = []
                for q in range(int(lun / 0.045)):
                    zz = zpt - 0.1 - q * 0.045; a_ = q * 2.1
                    r_ = rr.uniform(0.022, 0.03) if nome_c == "aglio" else rr.uniform(0.03, 0.042)
                    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=10, radius=1.0)
                    for v in bm.verts:
                        x_, y_, z_ = v.co; t_ = (z_ + 1) / 2; k2 = 1 - 0.75 * t_ ** 3
                        a2 = math.atan2(y_, x_); spic = 1 + (0.08 * math.cos(a2 * 8) if nome_c == "aglio" else 0.0)
                        v.co = (x_ * r_ * k2 * spic, y_ * r_ * k2 * spic, (z_ * 0.85 + 0.25 * t_ ** 3) * r_)
                    def col(P_, N, k, nome_c=nome_c):
                        base = SC_(TINTE["aglio" if nome_c == "aglio" else "cipolla"])
                        c = np.repeat(base[None], len(P_), 0) * (1 + 0.12 * LG.rumore(P_, 60, 3, SEME + 92))[:, None]
                        if nome_c == "aglio": c = LG.mescola(c, smooth(0.3, 0.8, LG.rumore(P_ * [1, 1, 4], 40, 3, SEME + 93)), SC_(TINTE["aglio_viola"]), 0.5)
                        return c
                    bulbi.append(solido(LG, f"{nome_c}_{k_}_{q}", bm, 0, col, m_cibo, posa=posa_rt(a_, (xx + 0.03 * math.cos(a_), ypt + 0.03 * math.sin(a_), zz), ang_x=math.pi + 0.3 * math.sin(a_))))
                solido(LG, f"treccia_{k_}", tubo([[xx + 0.012 * math.sin(i * 1.7), ypt + 0.012 * math.cos(i * 1.7), zpt - 0.1 - i * lun / 20] for i in range(21)], 0.008, 6), 0,
                       c_tinta("foglia_secca", seme=SEME + 94), m_fibra)
                unisci_maglie(bulbi, f"{cosa}_{k_}")
                xx += 0.2
            elif cosa == "prosciutto":
                Lp = rr.uniform(0.45, 0.6)
                bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=18, radius=1.0)
                for v in bm.verts:
                    x_, y_, z_ = v.co; t_ = (1 - z_) / 2                        # t: 0 in alto (zampetto), 1 in basso (coscia)
                    w_ = 0.025 + 0.13 * math.sin(min(1.0, t_ * 1.15) * math.pi / 2) ** 2 * (1 - 0.35 * max(0, t_ - 0.8) / 0.2)
                    v.co = (x_ * w_, y_ * w_ * 0.62, -t_ * Lp)
                def col(P_, N, k):
                    c = np.repeat(SC_(TINTE["cotenna"])[None], len(P_), 0) * (1 + 0.15 * LG.rumore(P_, 25, 4, SEME + 95))[:, None]
                    taglio = smooth(0.0, 0.5, N[:, 1]) * smooth(zpt - 0.1 - Lp * 0.45, zpt - 0.1 - Lp * 0.8, P_[:, 2])
                    return LG.mescola(c, taglio, SC_(TINTE["carne_secca"]), 0.8)
                solido(LG, "prosciutto", bm, 0.004, col, m_cibo, posa=posa_rt(0, (xx + 0.05, ypt, zpt - 0.1)))
                xx += 0.32
            else:
                pts = []
                for q in range(int(rr.integers(4, 8))):
                    zz = zpt - 0.1; sgn = 1 if q % 2 == 0 else -1
                    for a in np.linspace(0, math.pi, 8):
                        pts.append([xx + 0.04 * q + 0.02 * (1 - math.cos(a)) * 0 + 0.02 * math.sin(a) * 0, ypt + 0.0, zz - 0.2 * math.sin(a)])
                    pass
                sal = []
                for q in range(int(rr.integers(3, 6))):
                    ang_ = rr.uniform(-0.2, 0.2); xq = xx + q * 0.045
                    sal.append(solido(LG, f"salsiccia_{q}", tubo([[xq, ypt, zpt - 0.1], [xq + 0.015, ypt + 0.01, zpt - 0.2], [xq + 0.005, ypt + 0.015, zpt - 0.32], [xq + 0.02, ypt, zpt - 0.36]], 0.016, 10),
                                      0.003, c_tinta("salsiccia", 0.18, 40, SEME + 96 + q, 0.6), m_cibo))
                unisci_maglie(sal, "salsicce")
                xx += 0.3
            k_ += 1
    if "frasca" in appeso:
        if tipo == "finestra_banco":
            a0, a1, zs, zt = APERTURA; base = np.array([a1 + 0.35, -0.0, zt + 0.45]); tip = base + [0.0, -0.75, -0.05]
            bm, ps = trave_fra(base, tip, 0.04, 0.04); LG.pezzo("asta_frasca", bm, 0.005, 0, spigoli=0.002, posa=ps, extra=ex_legno())
            foglie = []
            for q in range(260):                                     # ramo di foglie (e qualche rametto) legato in punta: l'insegna della vendita
                d = rr.normal(0, 1, 3); d[2] = -abs(d[2]) * 1.6; d *= rr.uniform(0.03, 0.11)
                p = tip + d + [0, 0, -0.08]
                bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=6, v_segments=4, radius=1.0)
                for v in bm.verts: v.co = (v.co.x * 0.03, v.co.y * 0.012, v.co.z * 0.002)
                foglie.append(solido(LG, f"foglia_{q}", bm, 0, c_tinta("foglia" if rr.random() < 0.7 else "foglia_secca", 0.2, 30, SEME + 100 + q, 0.2), m_foglia,
                                     posa=posa_rt(rr.uniform(0, 6.28), p, ang_x=rr.uniform(-1.2, 1.2), ang_y=rr.uniform(-1.2, 1.2))))
            unisci_maglie(foglie, "frasca")
        else:
            R.avvisi.append("frasca: è l'insegna appesa fuori dalla bottega del vino; qui il banco è dentro la sala, la frasca va sulla facciata (edificio)")

    # ------------------------------------------------------------------ attorno: sedute, tavola comune, cose a terra, paglia
    for j, h in enumerate(SEDUTE):
        nt = h["nota"]
        if nt == "al_banco" or nt == "al banco":
            n_s = len([x for x in SEDUTE if x["nota"] == "al banco"]); passo = max(0.62, (L - 0.7) / max(1, n_s - 1))
            monta(h, rr.uniform(-0.3, 0.3), allinea={"x": (j - (n_s - 1) / 2) * passo, "y": Y_FRONTE - 0.4, "z_min": 0.0})
        elif nt == "panca": monta(h, 0.0, allinea={"x": XL + L * 0.4, "y": Y_FRONTE - 0.75, "z_min": 0.0})
        elif nt == "sgabello": monta(h, rr.uniform(0, 6), allinea={"x": XR + 0.55, "y": Y_FRONTE - 0.5, "z_min": 0.0})
        else: monta(h, rr.uniform(0, 6), allinea={"x": rr.uniform(-0.4, 0.4), "y": Y_FRONTE - 2.15, "z_min": 0.0})
    if TAVOLA: monta(TAVOLA, 0.0, allinea={"x": 0.0, "y": Y_FRONTE - 1.55, "z_min": 0.0})
    for j, h in enumerate(TERRA):
        if MURO_T: monta(h, rr.uniform(0, 6), allinea={"x": XL + 0.35 + j * 0.45, "y": T_MURO + 0.45, "z_min": 0.0})
        else: monta(h, rr.uniform(0, 6), allinea={"x": (XL - 0.4) if j % 2 == 0 else (XR + 0.4), "y": Y1 + 0.35 + 0.3 * (j // 2), "z_min": 0.0})
    if PAGLIA:                                                       # paglia sparsa sul pavimento di terra (assorbe il versato)
        bm = bmesh.new(); g = np.random.default_rng(SEME + 140)
        for q in range(int(700 * (1 if LUS < 0.3 else 0.5))):
            cx, cy = g.uniform(X0 + 0.2, X1 - 0.2), g.uniform(Y0 - 1.6, Y1 + 0.6 if not MURO_T else -0.1)
            a_ = g.uniform(0, 6.28); l_ = g.uniform(0.05, 0.16)
            p0 = np.array([cx, cy, 0.002 + g.uniform(0, 0.004)]); p1 = p0 + [l_ * math.cos(a_), l_ * math.sin(a_), g.uniform(-0.002, 0.004)]
            sub = tubo([p0, p1], 0.0015, 4); me = bpy.data.meshes.new("_p"); sub.to_mesh(me); sub.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)
        solido(LG, "paglia_sparsa", bm, 0, c_tinta("paglia", 0.2, 50, SEME + 141, 0.1), m_fibra)

    # ------------------------------------------------------------------ chiodi delle assi del fronte
    if CHIODI:
        bm = bmesh.new()
        for (pt, nrm) in CHIODI:
            sub = LG.tornio([(0, 0.0055), (0.0015, 0.005), (0.0025, 0.0)], 8)
            ax_ = np.cross([0, 0, 1.0], nrm); s_ = np.linalg.norm(ax_)
            Mr = Matrix.Rotation(math.asin(min(1, s_)) if np.dot([0, 0, 1], nrm) >= 0 else math.pi - math.asin(min(1, s_)), 4, Vector(ax_ / s_)) if s_ > 1e-6 else Matrix.Identity(4)
            bmesh.ops.transform(sub, matrix=Matrix.Translation(Vector(pt)) @ Mr, verts=sub.verts)
            me = bpy.data.meshes.new("_ch"); sub.to_mesh(me); sub.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)
        solido(LG, "chiodi", bm, 0, c_ferro(SEME + 150, 0.6), m_ferro)

    # ------------------------------------------------------------------ salva e registra
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "bancone.blend"))
    REG = json.load(open(os.path.join(CARTELLA_REGOLE, "bancone.json"), encoding="utf-8")); G = REG["variabili"]["gruppi"]
    valori = {"tipo": tipo, "pianta": pianta, "fronte": fronte, "piano": piano, "dietro": dietro, "spina": spina or "non_si_applica",
              "sopra": sopra, "appeso": appeso or ["niente"], "segni": segni or ["nessuno"], "vicino": vicino, "a_terra": a_terra or ["niente"],
              "essenza": legno_n, "muratura": muratura, "finitura": finitura, "decoro": decoro}
    falliti = [f"{h['ricetta']['pezzo']}:{h['nota']}" for h in [x for x in (BOTTI + SOTTO + PIOLI_B + SEDUTE + TERRA + [SCAFF, TAVOLA]) if x] if h.get("ok") is False]
    def voce(nome, v):
        st = "costruito"
        if nome == "spina" and not spina: st = "non si applica (niente botti dietro)"
        if nome == "muratura" and not (MURO_T or tipo == "banco_in_muratura_con_piano"): st = "costruito (muro di fondo)"
        if nome == "appeso" and isinstance(v, list) and v == ["frasca"] and tipo != "finestra_banco": st = "non si applica (insegna esterna)"
        if nome == "vicino" and v == "niente": st = "costruito"                 # nessuna seduta: è la scelta, non manca nulla
        return {"variabile": G[nome], "valore": v, "stato": st}
    R.registro["variabili"] = {k: voce(k, v) for k, v in valori.items() if k in G}
    R.registro["misure"].update({k: round(float(v), 3) for k, v in {"lunghezza": L, "altezza": HC, "profondita": P, "spessore_piano": SP, "sbalzo_del_piano": SB,
                                                                   "lunghezza_braccio_elle": LB if ELLE else 0.0}.items()})
    t_ = lambda s: (s or "").replace("_", " ")
    righe = [f"{t_(tipo)} {L:.2f}×{P:.2f} m, alto {HC:.2f} · {t_(pianta)}",
             f"fronte: {t_(fronte)} · piano: {t_(piano)} · {t_(legno_n)} {t_(finitura)}",
             f"dietro: {t_(dietro)}" + (f" · spina: {t_(spina)}" if spina else "") + f" · {t_(vicino)}",
             ", ".join(t_(x) for x in sopra), ", ".join(t_(x) for x in (segni or [])) or "nessun segno"]
    if MURO_T: ingombro = [LARGO, P + YW, ALTO]
    else: ingombro = [LARGO, -Y_FRONTE + (LB if ELLE else 0), ALTO]
    AG = aggancio(ingombro, "muro" if not MURO_T else "nel_muro", lavoro=CORR,
                  banco={"x0": round(XL, 3), "x1": round(XR, 3), "y_fronte": round(Y_FRONTE, 3), "y_dietro": round(Y1, 3), "altezza": round(HC, 3)},
                  apertura=({"x0": round(APERTURA[0], 3), "x1": round(APERTURA[1], 3), "z0": round(APERTURA[2], 3), "z1": round(APERTURA[3], 3),
                             "spessore_muro": T_MURO, "nota": "il muro con la bocca è parte dell'edificio: qui c'è solo il tratto attorno alla bocca"} if APERTURA else None),
                  corridoio_oste_m=CORR)
    json.dump({"seme": SEME, "tipo": tipo, "regole": R.registro, "avvisi": list(R.avvisi) + ([f"figli non riusciti: {falliti}"] if falliti else []),
               "righe_pezzo": [x for x in righe if x.strip(" ·")], "ingombro_m": [round(float(x), 2) for x in ingombro], "aggancio": AG, "figli": FIGLI.registro},
              open(os.path.join(OUT, "bancone.json"), "w"), indent=1, ensure_ascii=False, default=float)
    print("BANCONE OK", tipo, pianta, fronte, piano, dietro, spina, sopra, segni, "figli:", len(FIGLI.registro))
