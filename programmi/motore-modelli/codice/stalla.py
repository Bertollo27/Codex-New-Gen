# Stalla e fienile del villaggio (edifici speciali, villaggio medievale, 25/12).
# Uso a sé:  python3 stalla.py SEME CARTELLA      (SCHEDE='{"tipo":"stalla_con_fienile_sopra","ventilazione":"tavole_distanziate","lusso":0.2}')
#   -> CARTELLA/stalla.blend + stalla.json (registro: scelte, misure, variabili con stato, righe dell'etichetta, agganci)
# Struttura minima nel codice: quattro tipi (stalla col fienile sopra, fienile a navata coi portoni carrai, fienile aperto
# su pilastri, granaio su funghi di pietra), ventilazione (fessure, gelosie di mattoni, tavole distanziate), parti (portone
# carraio, finestra del fieno con trave e carrucola, rastrelliera e mangiatoia, scala a pioli), fieno dentro e attorno.
# Frequenze, «sposta», misure e coerenze dalla scheda ricerca-reale/schede-variabili/stalla.json.
# Riuso senza copiare: pareti con aperture vere, pilastri e suolo da edifici_speciali.py; tetti da tetto.py; portoni e
# porte da porta.py; trama del fieno da taverna.py; ferro da fucina.py; carro da carro.py; bovini da animale.py; tavole,
# fieno, funghi, scale e attrezzi con l'accumulatore per materiale di annesso_geo.py.
# Coordinate: corpo centrato nell'origine, colmo lungo x, il fronte verso y < 0; suolo a z = 0.
import math, os, sys, json, subprocess
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import edifici_speciali as E
import annesso_geo as G
from muro import lin, smooth, vrum
from fucina import t_ferro
from taverna import t_fieno

QUI = os.path.dirname(os.path.abspath(__file__))


def t_mattone(seme, nu=256):
    """Mattone fatto a mano: rosso aranciato con la pelle più scura, bordi un po' sbrecciati, macchie di calce."""
    tile = (0.25, 0.25); g = G.rumore(nu, nu, 10, 10, seme); f = G.rumore(nu, nu, 3, 3, seme + 1)
    col = lin(np.array([0.6, 0.3, 0.17])) * (0.8 + 0.15 * g + 0.1 * f)[..., None]
    calce = smooth(1.6, 2.4, G.rumore(nu, nu, 6, 6, seme + 2)) * 0.6
    col = col * (1 - calce[..., None]) + lin(np.array([0.78, 0.75, 0.68])) * calce[..., None]
    return dict(col=col, alt=0.001 * g, tile=tile, ruvido=0.9, forza=1.0)


if __name__ == "__main__":
    import bpy, bmesh, mathutils
    from schede import RegoleSchede, fattore_sposta
    from regole import RICERCA, CARTELLA_REGOLE
    SEME, OUT = int(sys.argv[-2]), sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
    PARTI = os.path.join(OUT, "parti"); os.makedirs(PARTI, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _sc = json.loads(os.environ.get("SCHEDE", "{}") or "{}")
    REG = json.load(open(os.path.join(CARTELLA_REGOLE, "stalla.json"), encoding="utf-8")); _gr = REG["variabili"]["gruppi"]
    os.environ["SCHEDE"] = json.dumps({k: v for k, v in _sc.items() if k not in _gr and k != "copertura"})   # le scelte del pezzo non vanno alle schede comuni
    R = RegoleSchede("stalla", SEME, lusso=_sc.get("lusso"))
    SC = {**R._scelte, **_sc}; LUS = R.lusso
    sv = json.load(open(os.path.join(RICERCA, "schede-variabili", "stalla.json"), encoding="utf-8")); CM = sv.get("caso_medio", "")
    contesto = {"V-LUS": R.scale.get("V-LUS"), "V-REG": SC.get("regione", "centro_europea"), "V-EPO": SC.get("epoca", "basso_medioevo"),
                "V-ABB": SC.get("abbandono", "abitato"), "V-STG": SC.get("stagione", "estate"), "V-STA": None}
    ETA = R.cursori.get("eta", 1.0); avvisi = []; stati = {}

    def var(sez, vid):
        for v in sv["sezioni"][sez]:
            if v["id"] == vid: return v
    def freq(sez, vid):
        out = {}
        for x in var(sez, vid)["valori"]:
            f = x.get("frequenza", 0.0)
            for cod, fatt in (x.get("sposta") or {}).items():
                if contesto.get(cod): f *= fattore_sposta(cod, fatt, contesto[cod], CM)
            out[x["id"]] = f
        return out
    def estrai(nome, sez, vid, ammessi=None, escludi=()):
        if nome in SC: return SC[nome]
        fq = freq(sez, vid); ids = [k for k in fq if (ammessi is None or k in ammessi) and k not in escludi] or list(ammessi or fq)
        p = np.array([max(fq.get(k, 0.0), 1e-6) for k in ids]); return ids[int(R.caso(nome).choice(len(ids), p=p / p.sum()))]
    def insieme(nome, sez, vid, escludi=(), massimo=3):
        if nome in SC: v = SC[nome]; return v if isinstance(v, list) else [x for x in str(v).split(",") if x]
        r = R.caso(nome); fq = freq(sez, vid)
        return [k for k, f in fq.items() if k not in escludi and r.random() < f * 1.5][:massimo]
    rr = np.random.default_rng(SEME + 5)

    # ================================================================== scelte, con le coerenze della scheda
    tipo = estrai("tipo", "forma_base", "tipo")
    STALLA, NAVATA, PILASTRI, GRANAIO = (tipo == t for t in ("stalla_con_fienile_sopra", "fienile_a_navata", "fienile_aperto_su_pilastri", "granaio_su_pilastrini"))
    muro_s = estrai("muro", "materiali_finitura_decoro", "muro", escludi=("tavolato",) if PILASTRI else ())
    if GRANAIO: muro_s = "tavolato"
    if PILASTRI and muro_s == "tavolato": muro_s = "pietra_non_a_corsi"
    vent = estrai("ventilazione", "struttura", "ventilazione")
    if PILASTRI: vent = "nessuna"
    if GRANAIO and vent in ("graticcio_di_mattoni", "fessure_verticali"): vent = "tavole_distanziate"
    if NAVATA and muro_s == "tavolato" and vent in ("fessure_verticali", "graticcio_di_mattoni"): vent = "tavole_distanziate"
    if NAVATA and muro_s != "tavolato" and vent == "tavole_distanziate": vent = "fessure_verticali"
    if muro_s in ("pietra_non_a_corsi", "pietra_a_corsi", "conci") and vent == "graticcio_di_mattoni" and not STALLA: vent = "fessure_verticali"
    copertura = estrai("copertura", "materiali_finitura_decoro", "copertura")
    parti = [p for p in insieme("parti", "struttura", "parti") if p != "niente"]
    if GRANAIO: parti = [p for p in parti if p not in ("porta_carraia", "rastrelliera_e_mangiatoia", "finestra_del_fieno_con_trave_e_carrucola")]
    if PILASTRI: parti = [p for p in parti if p not in ("porta_carraia",)]
    addosso = [a for a in insieme("addosso", "sopra_addosso", "addosso") if a != "niente"]
    if GRANAIO or (muro_s == "tavolato" and not STALLA): addosso = [a for a in addosso if a != "edera"]
    attorno = estrai("attorno", "attorno", "attorno")

    L = G.Lavoro(SEME)
    LGQ = E.materiale("legno-quercia"); LGA = E.materiale("legno-abete")
    L.materiale("legno", G.t_legno(SEME + 1, LGQ, 1.5 + 0.4 * ETA, tile=(0.3, 1.6)))
    L.materiale("tavole", G.t_legno(SEME + 2, LGA, 1.6 + 0.5 * ETA, tile=(0.3, 2.0)))
    L.materiale("fieno", t_fieno(SEME + 3)); L.materiale("fieno_secco", {**t_fieno(SEME + 4), "col": t_fieno(SEME + 4)["col"] * 0.8 + lin(np.array([0.3, 0.26, 0.18])) * 0.15})
    L.materiale("ferro", t_ferro(SEME + 5)); L.materiale("ferro_rugginoso", t_ferro(SEME + 6, ruggine=0.75))
    L.materiale("corda", G.t_tinta([0.55, 0.46, 0.32], 0.9)); L.materiale("mattone", t_mattone(SEME + 7))
    L.materiale("fango", G.sporca(G.t_tinta([0.33, 0.27, 0.2], 0.95), SEME + 8, [0.22, 0.18, 0.13], 0.5, macchia=5))
    L.materiale("letame", G.sporca(G.t_tinta([0.16, 0.12, 0.08], 0.85), SEME + 9, [0.5, 0.42, 0.22], 0.35, macchia=4))
    rp = R.caso("pietra"); cand = [p for p in E.pietre() if "ardesia" not in p]
    PI = json.load(open(cand[int(rp.integers(len(cand)))], encoding="utf-8"))
    L.materiale("pietra", G.t_pietra(SEME + 10, PI))
    oggetti = []
    def aggiungi(x):
        if x is None: return
        if isinstance(x, (list, tuple)): oggetti.extend(o for o in x if o is not None)
        else: oggetti.append(x)
    agganci = {}
    piatto = lambda h: (lambda u: np.full(np.shape(u), h, float))

    def avvia(script, seme, cart, schede):
        os.makedirs(cart, exist_ok=True)
        return subprocess.Popen([sys.executable, os.path.join(QUI, script), str(seme), cart], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                env={**os.environ, "SCHEDE": json.dumps(schede)})
    def aspetta(pr, script, cart):
        out, err = pr.communicate()
        if pr.returncode: raise RuntimeError(f"{script}: " + out[-600:] + err[-1500:])
        return json.load(open(os.path.join(cart, os.path.splitext(script)[0] + ".json"), encoding="utf-8"))

    # ================================================================== misure del corpo
    if STALLA: Lb, Wb = R.misura("stalla_lunga"), R.misura("stalla_larga"); H1 = R.misura("stalla_alta_piano"); Hg = H1 + R.misura("fienile_alto")
    elif NAVATA: Lb, Wb = R.misura("navata_lunga"), R.misura("navata_larga"); H1 = 0.0; Hg = R.misura("navata_alta")
    elif PILASTRI: Lb, Wb = R.misura("pilastri_lunga"), R.misura("pilastri_larga"); H1 = 0.0; Hg = R.misura("pilastri_alta")
    else: Lb, Wb = R.misura("granaio_lungo"), R.misura("granaio_largo"); Hf = R.misura("fungo_alto"); H1 = Hf + 0.12 + 0.22; Hg = H1 + R.misura("granaio_alto")
    SP = 0.55 if muro_s != "tavolato" else 0.12
    estra = []
    if attorno == "carro_del_fieno": estra.append(("carro", avvia("carro.py", SEME * 10 + 40, os.path.join(PARTI, "carro"), {})))
    # ---- tetto (pendenza dal suo registro)
    manto = copertura
    # colmo da edificio rustico: niente cresta decorata su stalle e fienili (la cresta a pioli è da casa o da chiesa)
    COLMO = {"paglia": "avvolto_di_paglia", "scandole": "tavole", "lastre_di_pietra": "zolle_o_lastre"}.get(copertura, "coppi_di_colmo")
    sc_tetto = {"sul_tetto": ["niente"], "superficie": ["muschio"] if ETA > 1.2 else ["pulito"], "bordo": "niente", "colmo": COLMO}
    JT = E.tetto(SEME * 10 + 2, os.path.join(PARTI, "tetto"), "capanna", manto, Lb, Wb, Hg, sc_tetto)
    aggiungi(E.importa(os.path.join(PARTI, "tetto", "tetto.blend"), E.TETTO_TIENI, E.TETTO_SCARTA, prefisso="tetto_"))
    PEND = math.radians(JT["regole"]["misure"]["pendenza"]); TA = math.tan(PEND); apice = Hg + Wb / 2 * TA
    tf = lambda u, half=Wb / 2: Hg + (half - np.abs(np.asarray(u) - half)) * TA - 0.03

    # ---- portoni e porte dal generatore delle porte (misure prese dal battente, montati nel vano dopo)
    def battenti(nome, schede):
        cart = os.path.join(PARTI, nome); j = E.lancia("porta.py", SEME * 10 + 4 + len(nome), cart, schede)
        bat = E.importa(os.path.join(cart, "porta.blend"), ("battente", "Torus"), (), prefisso=nome + "_")
        lo, hi = E.ingombro(bat)
        for o in bat: bpy.context.scene.collection.objects.unlink(o)
        return {"ogg": bat, "w": float(hi[0] - lo[0]) + 0.01, "h": float(hi[2]), "sp": float(j["regole"]["misure"].get("spessore_muro") or 0.6)}
    def monta(B, a):
        mw = a["mondo"]; t = np.array(mw["t"]); n = np.array(mw["n"]); c = np.array(mw["centro"])
        prof = mw["spesso"] * 0.62 - B["sp"] * 0.62
        for o in B["ogg"]:
            k = o.copy(); k.data = o.data.copy(); bpy.context.scene.collection.objects.link(k)
            k.matrix_world = (mathutils.Matrix.Translation((c[0] - n[0] * prof, c[1] - n[1] * prof, mw["z0"] + a["z"])) @
                              mathutils.Matrix.Rotation(math.atan2(t[1], t[0]), 4, "Z")) @ o.matrix_world
            oggetti.append(k)
    def vano(B, u, z=0.0, testata="dritta"):
        return dict(u=u, z=z, w=B["w"], h=B["h"], testata=testata, ghiera=0.0 if testata == "dritta" else 0.2, spalla="dritta", stipiti=muro_s != "tavolato")
    fessura = lambda u, z: dict(u=u, z=z, w=0.13, h=0.8, testata="dritta", ghiera=0.0, spalla="strombata", rapporto=3.0, stipiti=True, finestra=True)
    gelosia = lambda u, z: dict(u=u, z=z, w=1.05, h=1.2, testata="dritta", ghiera=0.0, spalla="dritta", stipiti=False, gelosia=True)

    strati = ["muschio_e_licheni"] + (["edera"] if "edera" in addosso else [])
    tipo_m = REG["muro_per_scheda"][muro_s]
    M = E.Muratura(tipo_m, PI, SEME * 10 + 1, strati=strati, cantonali=tipo_m in ("pietrame",), du=0.007, eta=ETA, umido=0.45,
                   legno_mat=LGA) if muro_s != "tavolato" else None
    MS = E.Muratura("pietrame", PI, SEME * 10 + 3, strati=["muschio_e_licheni"], cantonali=True, du=0.007, eta=ETA, umido=0.5)   # zoccolo di pietra

    # ================================================================== tavole: pareti di assi verticali vere (con le fessure d'aria)
    def tavolato(nome, A, B_, z0, alto, vuoti=(), aria=0.0, seme=0, coprigiunti=False):
        """Assi verticali fra A e B_ (esterno a destra), da z0 al cielo alto(u); vuoti = [(u0, u1, z0, z1)] lasciati aperti."""
        A, B_ = np.asarray(A, float), np.asarray(B_, float); t = B_ - A; Lw = float(np.linalg.norm(t)); t /= Lw
        n = np.array([t[1], -t[0]]); r = np.random.default_rng(seme); u = 0.0; k = 0
        while u < Lw - 0.02:
            w = r.uniform(0.18, 0.32); w = min(w, Lw - u); uc = u + w / 2; top = float(alto(np.array([uc]))[0])
            segs = [(z0, top)]
            for (a0, a1, b0, b1) in vuoti:
                if a0 < uc < a1:
                    nuovi = []
                    for (s0, s1) in segs:
                        if b1 <= s0 or b0 >= s1: nuovi.append((s0, s1))
                        else:
                            if b0 > s0 + 0.05: nuovi.append((s0, b0))
                            if b1 < s1 - 0.05: nuovi.append((b1, s1))
                    segs = nuovi
            for (s0, s1) in segs:
                p0 = A + t * uc + n * 0.012; G.asse(L, "tavole", (p0[0], p0[1], s0), (p0[0], p0[1], s1), w - aria - 0.004, 0.025, (n[0], n[1], 0), seme + k * 3, smusso=0.004, storta=0.003)
            if coprigiunti and aria < 0.005 and u > 0:
                p0 = A + t * u + n * 0.03; G.asse(L, "tavole", (p0[0], p0[1], z0), (p0[0], p0[1], float(alto(np.array([u]))[0])), 0.06, 0.02, (n[0], n[1], 0), seme + k * 3 + 1, smusso=0.004)
            u += w; k += 1
        for zz in (z0 + 0.25, (z0 + float(alto(np.array([Lw / 2]))[0])) / 2):         # traversi dentro
            p0 = A - n * 0.04; p1 = B_ - n * 0.04
            G.asse(L, "legno", (p0[0], p0[1], zz), (p1[0], p1[1], zz), 0.12, 0.08, (n[0], n[1], 0), seme + 500 + int(zz * 10))
    def telaio(x0, x1, y0, y1, z0, z1, seme):
        """Pali d'angolo e dormienti del corpo di legno (dentro le tavole)."""
        for k, (x, y) in enumerate(((x0, y0), (x1, y0), (x1, y1), (x0, y1))):
            G.asse(L, "legno", (x - math.copysign(0.09, x), y - math.copysign(0.09, y), z0), (x - math.copysign(0.09, x), y - math.copysign(0.09, y), z1), 0.16, 0.16, (1, 0, 0), seme + k, smusso=0.01)
        for k, (a, b) in enumerate((((x0, y0), (x1, y0)), ((x1, y1), (x0, y1)))):
            for z in (z0 + 0.08, z1 - 0.08):
                G.asse(L, "legno", (a[0], a[1] - math.copysign(0.09, a[1]), z), (b[0], b[1] - math.copysign(0.09, b[1]), z), 0.16, 0.16, (0, 0, 1), seme + 10 + k * 2 + int(z))
    def fieno_mucchio(x0, x1, y0, y1, z0, z1, seme, mat="fieno", sporge=0.0):
        """Fieno ammassato: blocco dai fianchi gonfi e la cima a gobbe, con ciuffi sulla superficie."""
        r = np.random.default_rng(seme); nu, nv = 14, 10
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; ax, ay = (x1 - x0) / 2, (y1 - y0) / 2
        th = np.linspace(0, 2 * math.pi, 33)
        prof = []
        for t in np.linspace(0, 1, 9):                                                   # contorno superellittico che si stringe in cima
            k = 1.0 - 0.35 * t ** 2.5
            prof.append([(cx + ax * k * np.sign(math.cos(a)) * abs(math.cos(a)) ** 0.35 * (1 + sporge * 0.1 * r.normal()),
                          cy + ay * k * np.sign(math.sin(a)) * abs(math.sin(a)) ** 0.35, z0 + (z1 - z0) * t + 0.04 * r.normal()) for a in th])
        P = np.array(prof); P[:, -1] = P[:, 0]
        UVm = np.stack(np.meshgrid(np.linspace(0, 2 * (ax + ay) * 2, 33), np.linspace(0, z1 - z0, 9), indexing="xy"), -1)
        G.foglio(L, mat, 9, 33, P, UVm)
        G.estrudi(L, mat, np.array([[cx, cy, z1 - 0.06], [cx, cy, z1 - 0.02]]), np.c_[ax * 0.65 * np.cos(th[:-1]), ay * 0.65 * np.sin(th[:-1])], su=(1, 0, 0))
        for k in range(int(ax * ay * 14)):
            a = r.uniform(0, 2 * math.pi); t = r.uniform(0.2, 1.0)
            p = (cx + ax * 0.7 * t * math.cos(a), cy + ay * 0.7 * t * math.sin(a), z1 - 0.05 - 0.2 * t * r.random())
            G.sasso(L, mat, p, (r.uniform(0.3, 0.6), r.uniform(0.3, 0.6), r.uniform(0.15, 0.3)), seme + k, sud=2)
    def ciuffi(c, n_, d, seme, mat="fieno"):
        """Ciuffi di fieno che escono da un'apertura verso d."""
        r = np.random.default_rng(seme); c = np.asarray(c, float); d = np.asarray(d, float)
        for k in range(n_):
            p = c + d * r.uniform(0.0, 0.25) + np.array([r.normal(0, 0.25), r.normal(0, 0.25), r.normal(0, 0.15)]) * np.array([1 - abs(d[0]), 1 - abs(d[1]), 1])
            G.sasso(L, mat, p, (r.uniform(0.15, 0.35), r.uniform(0.15, 0.35), r.uniform(0.1, 0.2)), seme + k, sud=2)
            for j in range(4):                                                             # fili che pendono
                q = p + np.array([r.normal(0, 0.08), r.normal(0, 0.08), 0])
                G.estrudi(L, mat, np.array([q, q + d * r.uniform(0.05, 0.2) - np.array([0, 0, r.uniform(0.1, 0.35)])]), G.tondo(0.004, 4), su=(1, 0, 0), tappi=False)
    def anta_aperta(cerniera, t_muro, n_muro, w, h, z0, ang, seme):
        """Anta di tavole aperta di «ang» gradi verso fuori, girata sulla cerniera (punto sul filo del muro)."""
        c = np.asarray(cerniera, float); t = np.asarray(t_muro, float); n = np.asarray(n_muro, float)
        d = t * math.cos(math.radians(ang)) + n * math.sin(math.radians(ang))
        nw = int(w / 0.16)
        for k in range(nw):
            p = c + d * (0.08 + k * w / nw)
            G.asse(L, "tavole", (p[0], p[1], z0), (p[0], p[1], z0 + h), w / nw - 0.004, 0.03, (np.cross([0, 0, 1], np.r_[d, 0])[:2].tolist() + [0]), seme + k, smusso=0.004)
        for zz in (z0 + 0.2, z0 + h - 0.2):
            a = c + d * 0.05; b = c + d * (w - 0.05); nn = np.cross([0, 0, 1], np.r_[d, 0])[:2] * 0.03
            G.asse(L, "legno", (a[0] + nn[0], a[1] + nn[1], zz), (b[0] + nn[0], b[1] + nn[1], zz), 0.12, 0.03, (nn[0], nn[1], 0), seme + 50 + int(zz * 10))
            G.estrudi(L, "ferro", np.array([(a[0] - nn[0] * 0.3, a[1] - nn[1] * 0.3, zz), (a[0] + d[0] * 0.5 - nn[0] * 0.3, a[1] + d[1] * 0.5 - nn[1] * 0.3, zz)]), G.rettangolo(0.04, 0.006, 0.001), su=(0, 0, 1))
    def trave_carrucola(c, n_, z, seme):
        """Trave che sporge dal muro sopra la finestra del fieno, con la carrucola e la fune."""
        c = np.asarray(c, float); n_ = np.asarray(n_, float)
        a = np.r_[c - n_ * 0.4, z]; b = np.r_[c + n_ * 0.9, z]
        G.asse(L, "legno", a, b, 0.18, 0.2, (0, 0, 1), seme, smusso=0.015)
        pc = np.r_[c + n_ * 0.75, z - 0.24]
        G.tornio(L, "legno", [(0.0, -0.035), (0.11, -0.035), (0.13, -0.02), (0.1, 0.0), (0.13, 0.02), (0.11, 0.035), (0.0, 0.035)], (0, 0, 0), k=18)
        V, F, UV = L.dati["legno"][-1]; Rm = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]]) if abs(n_[0]) < 0.5 else np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]])
        L.dati["legno"][-1] = (V @ Rm.T + pc, F, UV)                                    # girata col perno lungo il muro
        G.estrudi(L, "ferro", np.array([b - np.array([0.15 * n_[0], 0.15 * n_[1], 0.1]), pc + np.array([0, 0, 0.13])]), G.rettangolo(0.03, 0.01, 0.002), su=np.r_[n_, 0])
        G.verga(L, "corda", np.array([pc + np.r_[n_ * 0.13, 0], pc + np.r_[n_ * 0.15, -1.6], pc + np.r_[n_ * 0.2, -z + 0.3]]), 0.011, seme + 3, rastrema=0.0)
    def scala_pioli(base, cima, seme):
        base, cima = np.asarray(base, float), np.asarray(cima, float); d = cima - base; Ld = np.linalg.norm(d)
        lat = np.cross(d, [0, 0, 1.0]); lat /= np.linalg.norm(lat)
        for s in (-1, 1): G.verga(L, "legno", np.array([base + lat * s * 0.22, cima + lat * s * 0.2]), 0.03, seme + s, rastrema=0.1, k=7)
        for k in range(int(Ld / 0.3)):
            p = base + d * (k + 0.6) / (Ld / 0.3)
            G.verga(L, "legno", np.array([p - lat * 0.24, p + lat * 0.24]), 0.018, seme + 10 + k, rastrema=0.0, k=6)
    def mangiatoia(x_muro, y0, y1, verso, seme):
        """Mangiatoia di tavole e rastrelliera a pioli lungo un muro a x = x_muro; la bestia sta dal lato «verso»."""
        h = 0.8; d = 0.5; xa = x_muro + verso * 0.05; xb = x_muro + verso * (0.05 + d); r = np.random.default_rng(seme)
        for y in np.linspace(y0 + 0.1, y1 - 0.1, max(2, int((y1 - y0) / 1.2) + 1)):
            for x in (xa + verso * 0.05, xb - verso * 0.05): G.asse(L, "legno", (x, y, 0), (x, y, h - 0.02), 0.09, 0.09, (1, 0, 0), seme + int(y * 10) + int(x * 3))
        G.asse(L, "tavole", (xb, y0, h - 0.2), (xb, y1, h - 0.2), 0.36, 0.04, (verso, 0, 0), seme + 40)
        G.asse(L, "tavole", ((xa + xb) / 2, y0, h - 0.38), ((xa + xb) / 2, y1, h - 0.38), d, 0.04, (0, 0, 1), seme + 41)
        G.asse(L, "tavole", (xa, y0, h - 0.25), (xa, y1, h - 0.25), 0.26, 0.04, (verso, 0, 0), seme + 42)
        for k in range(int((y1 - y0) / 0.25)): G.sasso(L, "fieno", ((xa + xb) / 2 + r.normal(0, 0.06), y0 + 0.15 + k * 0.25, h - 0.3), (0.32, 0.3, 0.16), seme + 50 + k, sud=2)
        zr0, zr1 = h + 0.25, h + 1.05
        G.asse(L, "legno", (x_muro + verso * 0.06, y0, zr0), (x_muro + verso * 0.06, y1, zr0), 0.08, 0.08, (1, 0, 0), seme + 60)
        G.asse(L, "legno", (x_muro + verso * 0.5, y0, zr1), (x_muro + verso * 0.5, y1, zr1), 0.08, 0.08, (1, 0, 0), seme + 61)
        for k in range(int((y1 - y0) / 0.12)):
            y = y0 + 0.06 + k * 0.12; G.verga(L, "legno", np.array([(x_muro + verso * 0.06, y, zr0), (x_muro + verso * 0.5, y, zr1)]), 0.014, seme + 70 + k, rastrema=0.0, k=5)
        for k in range(int((y1 - y0) / 0.3)): G.sasso(L, "fieno", (x_muro + verso * 0.2, y0 + 0.2 + k * 0.3 + r.normal(0, 0.04), zr0 + 0.35), (0.3, 0.32, 0.5), seme + 80 + k, sud=2)
        G.asse(L, "legno", (x_muro + verso * 0.2, y0 - 0.1, zr1 + 0.5), (x_muro + verso * 0.2, y1 + 0.1, zr1 + 0.5), 0.12, 0.1, (0, 0, 1), seme + 90)   # trave del tettuccio
        for k in range(int((y1 - y0 + 0.2) / 0.22)):
            y = y0 - 0.1 + k * 0.22 + 0.11
            G.asse(L, "tavole", (x_muro + verso * 0.02, y, zr1 + 0.75), (x_muro + verso * 0.85, y, zr1 + 0.35), 0.21, 0.025, (0.4 * verso, 0, 1), seme + 100 + k, smusso=0.003)
    def gelosie(aps, seme):
        """Riempie i vani «gelosia» con mattoni a scacchiera (un mattone sì e uno no, file sfalsate)."""
        for a in aps:
            if not a.get("gelosia"): continue
            mw = a["mondo"]; t = np.array(mw["t"]); n = np.array(mw["n"]); c = np.array(mw["centro"]) - n * mw["spesso"] * 0.5
            z0 = mw["z0"] + a["z"]; nr = int(a["h"] / 0.11); nc = int(a["w"] / 0.27)
            for i in range(nr):
                off = 0.0 if i % 2 == 0 else 0.135
                for j in range(nc + 1):
                    u = -a["w"] / 2 + off + j * 0.27 + 0.065
                    if u + 0.065 > a["w"] / 2 + 0.001 or u - 0.065 < -a["w"] / 2 - 0.001: continue
                    p = c + t * u
                    G.asse(L, "mattone", (p[0] - t[0] * 0.125, p[1] - t[1] * 0.125, z0 + i * 0.11 + 0.03), (p[0] + t[0] * 0.125, p[1] + t[1] * 0.125, z0 + i * 0.11 + 0.03),
                           mw["spesso"] * 0.9, 0.055, (0, 0, 1), seme + i * 31 + j, smusso=0.006)
    def nidi(y_muro, verso, z, xs, seme):
        r = np.random.default_rng(seme)
        for k, x in enumerate(xs):
            c = (x + r.normal(0, 0.1), y_muro + verso * 0.03, z - r.uniform(0.0, 0.1))
            G.tornio(L, "fango", [(0.0, -0.06), (0.06, -0.05), (0.085, -0.02), (0.09, 0.02), (0.07, 0.035), (0.05, 0.0), (0.0, -0.02)], c, k=14, seme=seme + k, irr=0.12)
    def attrezzi(p, t_, n_, seme):
        """Forca e rastrello di legno appesi a due pioli sul muro."""
        p = np.asarray(p, float); t_ = np.asarray(t_, float); n_ = np.asarray(n_, float)
        for s in (-0.3, 0.45): G.verga(L, "legno", np.array([np.r_[p + t_ * s, 1.75], np.r_[p + t_ * s + n_ * 0.14, 1.78]]), 0.015, seme + int(s * 10), rastrema=0.0)
        a = np.r_[p + t_ * -0.3 + n_ * 0.06, 1.9]; G.verga(L, "legno", np.array([a, a - np.array([0, 0, 1.7]) + np.r_[t_ * 0.05, 0]]), 0.018, seme + 3, rastrema=0.05)
        for k in (-1, 0, 1):
            q = a - np.array([0, 0, 1.7]) + np.r_[t_ * (0.05 + 0.06 * k), 0]
            G.verga(L, "legno", np.array([q, q - np.array([0, 0, 0.32]) + np.r_[t_ * 0.03 * k + n_ * 0.03, 0]]), 0.009, seme + 10 + k, rastrema=0.5)
        b = np.r_[p + t_ * 0.45 + n_ * 0.06, 1.95]; G.verga(L, "legno", np.array([b, b - np.array([0, 0, 1.6])]), 0.016, seme + 20, rastrema=0.05)
        q = b - np.array([0, 0, 1.6]); G.asse(L, "legno", np.r_[q[:2] - t_ * 0.25, q[2]], np.r_[q[:2] + t_ * 0.25, q[2]], 0.04, 0.035, np.r_[n_, 0], seme + 21)
        for k in range(9):
            qq = q + np.r_[t_ * (-0.22 + 0.055 * k), 0]; G.verga(L, "legno", np.array([qq, qq - np.array([0, 0, 0.08]) + np.r_[n_ * 0.02, 0]]), 0.006, seme + 30 + k, rastrema=0.3)

    x0, x1, y0, y1 = -Lb / 2, Lb / 2, -Wb / 2, Wb / 2
    S_, E_, N_, O_ = ((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))
    zona = (x0 - 0.3, x1 + 0.3, y0 - 0.3, y1 + 0.3); stati_p = {}
    # ================================================================== A) stalla col fienile sopra
    if STALLA:
        PORTA = battenti("porta", {"tipo": "divisa_in_alto_e_basso", "testata": "architrave_dritto_di_legno", "attorno": "nessuno", "lusso": LUS})
        CARR = battenti("carraia", {"tipo": "carraia", "testata": "architrave_dritto_di_legno", "attorno": "nessuno", "lusso": LUS}) if "porta_carraia" in parti else None
        Msot = M if M is not None else MS
        us = Lb * (0.3 if rr.random() < 0.5 else 0.7)
        ap_s = [vano(PORTA, us)] + [dict(u=u, z=1.5, w=0.5, h=0.4, testata="dritta", ghiera=0.0, spalla="strombata", rapporto=1.8, stipiti=True, finestra=True)
                                    for u in (Lb * 0.12, Lb * 0.88) if abs(u - us) > 1.4]
        o_, ap_s = E.parete("stalla_sud", *S_, 0.0, piatto(H1), Msot, ap_s, SP, SEME * 10 + 11, teste=(True, True)); aggiungi(o_); monta(PORTA, ap_s[0])
        ap_e = [vano(CARR, Wb / 2)] if CARR else []
        o_, ap_e = E.parete("stalla_est", *E_, 0.0, piatto(H1), Msot, ap_e, SP, SEME * 10 + 12, teste=(True, True)); aggiungi(o_)
        if CARR: monta(CARR, ap_e[0]); stati_p["porta_carraia"] = "costruito (portone sul timpano est)"
        o_, _ = E.parete("stalla_nord", *N_, 0.0, piatto(H1), Msot, [fessura(Lb * k / 4, 1.3) for k in (1, 2, 3)], SP, SEME * 10 + 13, teste=(True, True)); aggiungi(o_)
        o_, _ = E.parete("stalla_ovest", *O_, 0.0, piatto(H1), Msot, [], SP, SEME * 10 + 14, teste=(True, True)); aggiungi(o_)
        for k in range(int(Lb / 0.7)):                                                      # teste delle travi del solaio sul fronte
            x = x0 + 0.4 + k * (Lb - 0.8) / max(1, int(Lb / 0.7) - 1)
            G.asse(L, "legno", (x, y0 - 0.12, H1 + 0.1), (x, y1 + 0.12, H1 + 0.1), 0.16, 0.2, (0, 0, 1), SEME + 300 + k, smusso=0.015)
        LEGNO_SOPRA = muro_s == "tavolato" or vent == "tavole_distanziate"
        hw, hh = 1.3, 1.4; uh = Lb / 2 + (0.0 if abs(us - Lb / 2) > 1.6 else 1.8)
        FIENO_PORTA = "finestra_del_fieno_con_trave_e_carrucola" in parti or True                     # la stalla-fienile ha sempre la bocca del fieno
        zfh = H1 + 0.3
        if LEGNO_SOPRA:
            aria = 0.03 if vent == "tavole_distanziate" else 0.0
            vuoti_s = [(uh - hw / 2, uh + hw / 2, zfh, zfh + hh)]
            telaio(x0 + 0.05, x1 - 0.05, y0 + 0.05, y1 - 0.05, H1 + 0.2, Hg, SEME + 310)
            tavolato("fienile_sud", (x0, y0), (x1, y0), H1 + 0.2, piatto(Hg), vuoti_s, aria, SEME + 320, coprigiunti=True)
            tavolato("fienile_nord", (x1, y1), (x0, y1), H1 + 0.2, piatto(Hg), (), aria, SEME + 330, coprigiunti=True)
            tavolato("fienile_est", (x1, y0), (x1, y1), H1 + 0.2, lambda u: tf(u) - 0.02, (), aria, SEME + 340, coprigiunti=True)
            tavolato("fienile_ovest", (x0, y1), (x0, y0), H1 + 0.2, lambda u: tf(u) - 0.02, (), aria, SEME + 350, coprigiunti=True)
            cern = np.array([x0 + uh - hw / 2, y0]); anta_aperta(cern - np.array([0, 0.03]), (1, 0), (0, -1), hw / 2, hh, zfh, 105, SEME + 360)
            anta_aperta(np.array([x0 + uh + hw / 2, y0 - 0.03]), (-1, 0), (0, -1), hw / 2, hh, zfh, 100, SEME + 370)
        else:
            ap_fs = [dict(u=uh, z=0.3, w=hw, h=hh, testata="dritta", ghiera=0.0, spalla="dritta", stipiti=True)]
            vent_ap = (lambda u, z: fessura(u, z)) if vent == "fessure_verticali" else ((lambda u, z: gelosia(u, z)) if vent == "graticcio_di_mattoni" else None)
            if vent_ap:
                for u in (Lb * 0.15, Lb * 0.85): ap_fs.append(vent_ap(u, 0.6 if vent == "graticcio_di_mattoni" else 0.7))
            o_, ap_fs = E.parete("fienile_sud", *S_, H1, piatto(Hg - H1), Msot, ap_fs, SP * 0.9, SEME * 10 + 21, teste=(True, True)); aggiungi(o_); gelosie(ap_fs, SEME + 380)
            ap_fn = [vent_ap(Lb * k / 4, 0.6 if vent == "graticcio_di_mattoni" else 0.7) for k in (1, 2, 3)] if vent_ap else []
            o_, ap_fn = E.parete("fienile_nord", *N_, H1, piatto(Hg - H1), Msot, ap_fn, SP * 0.9, SEME * 10 + 22, teste=(True, True)); aggiungi(o_); gelosie(ap_fn, SEME + 390)
            for nm, AB, sd in (("fienile_est", E_, 23), ("fienile_ovest", O_, 24)):
                ap_g = [vent_ap(Wb / 2, 0.8)] if vent_ap else []
                o_, ap_g = E.parete(nm, *AB, H1, lambda u: tf(u) - H1, Msot, ap_g, SP * 0.9, SEME * 10 + sd, teste=(True, True)); aggiungi(o_); gelosie(ap_g, SEME + 400 + sd)
            anta_aperta(np.array([x0 + uh - hw / 2, y0 - 0.02]), (1, 0), (0, -1), hw, hh, H1 + zfh - H1, 95, SEME + 360)
        fieno_mucchio(x0 + SP + 0.1, x1 - SP - 0.1, y0 + SP + 0.1, y1 - SP - 0.1, H1 + 0.2, Hg + (Wb / 2 - SP) * TA * 0.55, SEME + 410)
        if "finestra_del_fieno_con_trave_e_carrucola" in parti:
            trave_carrucola(np.array([x0 + uh, y0]), np.array([0, -1.0]), zfh + hh + 0.35, SEME + 420); stati_p["finestra_del_fieno_con_trave_e_carrucola"] = "costruito"
        bocca = (np.array([x0 + uh, y0]), np.array([0, -1.0]), zfh); stati_p["tipo"] = f"costruito ({'fienile di tavole' if LEGNO_SOPRA else 'fienile in muratura'} sopra la stalla)"
    # ================================================================== B) fienile a navata coi portoni carrai
    elif NAVATA:
        CARR = battenti("carraia", {"tipo": "carraia", "testata": "architrave_dritto_di_legno", "attorno": "nessuno", "lusso": LUS})
        if muro_s == "tavolato":
            aria = 0.03 if vent == "tavole_distanziate" else 0.0
            for k, (nm, AB) in enumerate((("navata_sud", S_), ("navata_nord", N_))):
                aggiungi(E.parete(nm + "_zoccolo", *AB, 0.0, piatto(0.45), MS, [dict(u=Lb / 2, z=0.0, w=CARR["w"] + 0.1, h=0.4, testata="dritta", ghiera=0.0, spalla="dritta", stipiti=False)], 0.5, SEME * 10 + 30 + k, teste=(True, True))[0])
            for k, (nm, AB) in enumerate((("navata_est", E_), ("navata_ovest", O_))):
                aggiungi(E.parete(nm + "_zoccolo", *AB, 0.0, piatto(0.45), MS, [], 0.5, SEME * 10 + 32 + k, teste=(True, True))[0])
            telaio(x0 + 0.05, x1 - 0.05, y0 + 0.05, y1 - 0.05, 0.45, Hg, SEME + 310)
            vu = [(Lb / 2 - CARR["w"] / 2 - 0.05, Lb / 2 + CARR["w"] / 2 + 0.05, 0.0, CARR["h"] + 0.1)]
            tavolato("navata_sud", (x0, y0), (x1, y0), 0.45, piatto(Hg), vu, aria, SEME + 320, coprigiunti=True)
            tavolato("navata_nord", (x1, y1), (x0, y1), 0.45, piatto(Hg), vu, aria, SEME + 330, coprigiunti=True)
            tavolato("navata_est", (x1, y0), (x1, y1), 0.45, lambda u: tf(u) - 0.02, [(Wb / 2 - 0.6, Wb / 2 + 0.6, Hg + 0.2, Hg + 1.5)], aria, SEME + 340, coprigiunti=True)
            tavolato("navata_ovest", (x0, y1), (x0, y0), 0.45, lambda u: tf(u) - 0.02, (), aria, SEME + 350, coprigiunti=True)
            for s, y in ((1, y0), (-1, y1)):                                               # portoni di tavole aperti verso fuori
                yy = y - s * 0.04 * -1
                anta_aperta(np.array([Lb / 2 * 0 - CARR["w"] / 2, y - 0.03 * s]), (-1, 0), (0, -s), CARR["w"] / 2, CARR["h"], 0.0, 98, SEME + 500 + s)
                anta_aperta(np.array([CARR["w"] / 2, y - 0.03 * s]), (1, 0), (0, -s), CARR["w"] / 2, CARR["h"], 0.0, 92, SEME + 510 + s)
                G.asse(L, "legno", (-CARR["w"] / 2 - 0.1, y, CARR["h"] + 0.08), (CARR["w"] / 2 + 0.1, y, CARR["h"] + 0.08), 0.2, 0.16, (0, -s, 0), SEME + 520 + s)
            bocca = (np.array([x1, 0.0]), np.array([1.0, 0]), Hg + 0.2)
        else:
            vent_ap = (lambda u, z: fessura(u, z)) if vent == "fessure_verticali" else ((lambda u, z: gelosia(u, z)) if vent == "graticcio_di_mattoni" else None)
            for k, (nm, AB) in enumerate((("navata_sud", S_), ("navata_nord", N_))):
                aps = [vano(CARR, Lb / 2)] + ([vent_ap(u, 1.4 if vent == "graticcio_di_mattoni" else 1.5) for u in (Lb * 0.15, Lb * 0.3, Lb * 0.7, Lb * 0.85)] if vent_ap else [])
                o_, aps = E.parete(nm, *AB, 0.0, piatto(Hg), M, aps, SP, SEME * 10 + 30 + k, teste=(True, True)); aggiungi(o_); monta(CARR, aps[0]); gelosie(aps, SEME + 530 + k * 50)
            for k, (nm, AB) in enumerate((("navata_est", E_), ("navata_ovest", O_))):
                aps = [dict(u=Wb / 2, z=Hg + 0.2, w=1.1, h=1.2, testata="dritta", ghiera=0.0, spalla="dritta", stipiti=True)] if k == 0 else ([vent_ap(Wb / 2, Hg * 0.5)] if vent_ap else [])
                o_, aps = E.parete(nm, *AB, 0.0, tf, M, aps, SP, SEME * 10 + 32 + k, teste=(True, True)); aggiungi(o_); gelosie(aps, SEME + 640 + k * 50)
            bocca = (np.array([x1, 0.0]), np.array([1.0, 0]), Hg + 0.2)
        aia_w = CARR["w"] + 0.6
        fieno_mucchio(x0 + SP + 0.15, -aia_w / 2, y0 + SP + 0.15, y1 - SP - 0.15, 0.02, Hg + 0.6, SEME + 410)
        fieno_mucchio(aia_w / 2, x1 - SP - 0.15, y0 + SP + 0.15, y1 - SP - 0.15, 0.02, Hg + 0.3, SEME + 411)
        if "finestra_del_fieno_con_trave_e_carrucola" in parti:
            trave_carrucola(bocca[0], bocca[1], bocca[2] + 1.6, SEME + 420); stati_p["finestra_del_fieno_con_trave_e_carrucola"] = "costruito (sul timpano est)"
        if "porta_carraia" in parti: stati_p["porta_carraia"] = "costruito (i due portoni della navata)"
        stati_p["tipo"] = "costruito"
    # ================================================================== C) fienile aperto su pilastri
    elif PILASTRI:
        lp = R.misura("pilastro_lato"); nx = max(2, int(round(Lb / 3.4)) + 1)
        mat_p = E.materiale("terracotta-mattone") if muro_s == "mattoni" else (M.taglio if muro_s == "conci" else PI)
        for j, y in enumerate((y0 + lp / 2, y1 - lp / 2)):
            for i in range(nx):
                x = x0 + lp / 2 + i * (Lb - lp) / (nx - 1)
                aggiungi(E.blocco_pietra(f"pilastro_{j}_{i}", (x, y, Hg / 2), lp, lp, Hg, mat_p, SEME * 10 + 50 + 10 * j + i, filari=0.075 if muro_s == "mattoni" else None))
                aggiungi(E.blocco_pietra(f"capitello_{j}_{i}", (x, y, Hg - 0.06), lp + 0.12, lp + 0.12, 0.12, PI, SEME * 10 + 80 + 10 * j + i))
        for y in (y0 + lp / 2, y1 - lp / 2):
            G.asse(L, "legno", (x0 - 0.2, y, Hg - 0.12 + 0.11 - 0.09), (x1 + 0.2, y, Hg - 0.12 + 0.11 - 0.09), 0.22, 0.2, (0, 0, 1), SEME + 600 + int(y * 10), smusso=0.015)
        for i in range(nx):
            x = x0 + lp / 2 + i * (Lb - lp) / (nx - 1)
            G.asse(L, "legno", (x, y0, Hg - 0.32), (x, y1, Hg - 0.32), 0.2, 0.22, (0, 0, 1), SEME + 620 + i)
            hc = (Wb / 2) * TA
            G.asse(L, "legno", (x, 0, Hg - 0.21), (x, 0, Hg + hc - 0.3), 0.16, 0.16, (1, 0, 0), SEME + 640 + i)
            for sy in (-1, 1): G.asse(L, "legno", (x, sy * (Wb / 2 - 0.4), Hg - 0.22), (x, sy * 0.08, Hg + hc - 0.42), 0.14, 0.16, (1, 0, 0), SEME + 660 + 2 * i + sy)
        chiuso = rr.random() < 0.5
        if chiuso:
            o_, _ = E.parete("pilastri_nord", (x1 - lp, y1 - 0.05), (x0 + lp, y1 - 0.05), 0.0, piatto(Hg - 0.25), M if M is not None else MS, [], 0.4, SEME * 10 + 90, teste=(False, False)); aggiungi(o_)
        fieno_mucchio(x0 + lp + 0.1, x1 - lp - 0.1, y0 + 0.2, y1 - 0.2 - (0.35 if chiuso else 0), 0.02, Hg + (Wb / 2) * TA * 0.4, SEME + 410, sporge=1.0)
        bocca = (np.array([x0 + Lb * 0.3, y0 + 0.4]), np.array([0, -1.0]), 1.0)
        if "finestra_del_fieno_con_trave_e_carrucola" in parti:
            trave_carrucola(np.array([x1, 0.0]), np.array([1.0, 0]), Hg + (Wb / 2) * TA * 0.55, SEME + 420); stati_p["finestra_del_fieno_con_trave_e_carrucola"] = "costruito (trave sotto il colmo, senza finestra: il fienile è aperto)"
        stati_p["tipo"] = f"costruito ({2 * nx} pilastri{', parete chiusa a nord' if chiuso else ''})"
    # ================================================================== D) granaio su funghi di pietra
    else:
        Hf = R.misura("fungo_alto"); dc = R.misura("cappello_diametro"); nx = 3 if Lb > 3.4 else 2; ny = 3 if Wb > 3.0 else 2
        for i in range(nx):
            for j in range(ny):
                x = x0 + 0.25 + i * (Lb - 0.5) / (nx - 1); y = y0 + 0.25 + j * (Wb - 0.5) / (ny - 1)
                prof = np.array([(0.13, 0.13), (-0.13, 0.13), (-0.13, -0.13), (0.13, -0.13)])
                G.estrudi(L, "pietra", np.array([(x, y, 0.0), (x, y, Hf)]), prof, scala=np.array([[1.25, 1.25], [0.8, 0.8]]), su=(1, 0, 0))
                G.tornio(L, "pietra", [(0.0, Hf), (dc / 2 * 0.8, Hf), (dc / 2, Hf + 0.04), (dc / 2 * 0.98, Hf + 0.09), (dc / 2 * 0.6, Hf + 0.12), (0.0, Hf + 0.125)], (x, y, 0.0), k=20, seme=SEME + i * 7 + j, irr=0.04)
        zb = Hf + 0.125
        for y in (y0 + 0.25, y1 - 0.25): G.asse(L, "legno", (x0, y, zb + 0.11), (x1, y, zb + 0.11), 0.22, 0.22, (0, 0, 1), SEME + 700 + int(y * 10), smusso=0.015)
        for k in range(int(Lb / 0.5) + 1):
            x = x0 + 0.08 + k * (Lb - 0.16) / int(Lb / 0.5); G.asse(L, "legno", (x, y0, zb + 0.3), (x, y1, zb + 0.3), 0.1, 0.14, (0, 0, 1), SEME + 720 + k)
        H1 = zb + 0.37
        aria = 0.022 if vent == "tavole_distanziate" else 0.0
        telaio(x0, x1, y0, y1, H1, Hg, SEME + 740)
        porta_w, porta_h = 0.8, 1.6
        tavolato("granaio_sud", (x0, y0), (x1, y0), H1, piatto(Hg), (), aria, SEME + 750, coprigiunti=True)
        tavolato("granaio_nord", (x1, y1), (x0, y1), H1, piatto(Hg), (), aria, SEME + 760, coprigiunti=True)
        tavolato("granaio_est", (x1, y0), (x1, y1), H1, lambda u: tf(u) - 0.02, [(Wb / 2 - porta_w / 2, Wb / 2 + porta_w / 2, H1, H1 + porta_h)], aria, SEME + 770, coprigiunti=True)
        tavolato("granaio_ovest", (x0, y1), (x0, y0), H1, lambda u: tf(u) - 0.02, (), aria, SEME + 780, coprigiunti=True)
        anta_aperta(np.array([x1 + 0.03, -porta_w / 2]), (0, 1), (1, 0), porta_w, porta_h, H1, 15 if rr.random() < 0.5 else 0, SEME + 790)
        fieno_mucchio(x0 + 0.3, x1 - 0.3, y0 + 0.3, y1 - 0.3, H1, Hg - 0.3, SEME + 410, mat="fieno_secco")
        if "scala_a_pioli" not in parti:                                                   # gradini di pietra che si fermano prima della soglia (i topi)
            for k in range(3):
                hk = 0.2 + k * 0.18; aggiungi(E.blocco_pietra(f"gradino{k}", (x1 + 1.2 - k * 0.3, 0.0, hk / 2), 0.34, 0.8, hk, PI, SEME * 10 + 95 + k))
        bocca = (np.array([x1, 0.0]), np.array([1.0, 0]), H1)
        stati_p["tipo"] = f"costruito ({nx * ny} funghi di pietra)"

    # ================================================================== parti comuni
    if "rastrelliera_e_mangiatoia" in parti:
        mangiatoia(x0, y0 + 0.6, min(y1 - 0.6, y0 + 3.6), -1.0, SEME + 800); stati_p["rastrelliera_e_mangiatoia"] = "costruito (fuori, sul timpano ovest, col tettuccio)"
    if "scala_a_pioli" in parti:
        c, n_, z = bocca
        if PILASTRI: scala_pioli(np.r_[c + n_ * 1.3, 0.0], np.r_[c + n_ * 0.2, Hg * 0.7], SEME + 820)
        else: scala_pioli(np.r_[c + n_ * (0.55 + 0.4 * z), 0.0], np.r_[c + n_ * 0.08, z + 0.15], SEME + 820)
        stati_p["scala_a_pioli"] = "costruito"
    if "fieno_che_sporge" in addosso:
        c, n_, z = bocca; ciuffi(np.r_[c + n_ * 0.05, z + 0.15], 10, np.r_[n_, 0], SEME + 840); stati_p["fieno_che_sporge"] = "costruito"
    if "attrezzi_appesi" in addosso:
        attrezzi(np.array([x0 + Lb * 0.75, y0 - 0.04]) if not PILASTRI else np.array([x1 - 0.2, y0 + 0.55 / 2 - 0.3]), np.array([1.0, 0]), np.array([0, -1.0]), SEME + 860); stati_p["attrezzi_appesi"] = "costruito"
    if "nidi_di_rondine" in addosso:
        nidi(y0, -1.0, Hg - 0.12, [x0 + Lb * f for f in (0.2, 0.32, 0.6, 0.78)][:int(rr.integers(2, 5))], SEME + 880); stati_p["nidi_di_rondine"] = "costruito"
    if "edera" in addosso: stati_p["edera"] = "costruito (sui muri)" if M is not None or STALLA else "non costruito (niente muro di pietra)"

    # ================================================================== attorno
    stato_att = "costruito"
    try:
        if attorno == "pagliaio":
            r = np.random.default_rng(SEME + 900); D = R.misura("pagliaio_diametro"); Hp = R.misura("pagliaio_alto")
            c = (x0 - D / 2 - 1.6, y0 - D / 2 - 0.8)
            # pagliaio (casi reali: covoni a pertica dell'Europa centrale, foto di pagliai in Romania e nelle Alpi): fianchi
            # che si allargano fino a un terzo dell'altezza, poi cono fino alla pertica; superficie a ciocche pettinate verso il
            # basso (onde larghe e strappi), fieno strappato e sparso ai piedi, la pertica che esce di un metro.
            nz, na = 26, 48; zz = np.linspace(0, 1, nz)[:, None]; aa = np.linspace(0, 2 * math.pi, na + 1)[None]
            rad = D / 2 * np.where(zz < 0.32, 0.88 + 0.12 * np.sin(zz / 0.32 * math.pi / 2), np.clip(1.0 - (zz - 0.32) / 0.68, 0, 1) ** 0.85)
            ciocche = 0.05 * np.sin(aa * r.integers(9, 14) + 3 * zz + r.uniform(0, 6)) + 0.035 * np.sin(aa * 23 + 9 * zz) + 0.03 * r.normal(0, 1, (nz, na + 1))
            ciocche[:, -1] = ciocche[:, 0]; rad = rad * (1 + ciocche * (1 - zz) ** 0.5) + 0.03 * (zz < 0.05)
            rad[-1] = 0.06; P_ = np.stack([c[0] + rad * np.cos(aa), c[1] + rad * np.sin(aa), Hp * zz * np.ones_like(aa)], -1)
            UVp = np.stack(np.broadcast_arrays(aa * D / 2, zz * Hp * 1.2), -1)
            G.foglio(L, "fieno_secco", nz, na + 1, P_, UVp)
            G.verga(L, "legno", np.array([(c[0], c[1], Hp - 0.8), (c[0] + 0.04, c[1] + 0.02, Hp + 1.05)]), 0.045, SEME + 902, rastrema=0.45)
            G.tornio(L, "fieno_secco", [(0.0, Hp + 0.08), (0.3, Hp - 0.1), (0.42, Hp - 0.32), (0.36, Hp - 0.34), (0.0, Hp - 0.2)], (c[0], c[1], 0.0), k=20, seme=SEME + 903, irr=0.12)   # cappuccio di paglia legato
            G.estrudi(L, "corda", np.array([(c[0] + 0.33 * math.cos(t), c[1] + 0.33 * math.sin(t), Hp - 0.24) for t in np.linspace(0, 2 * math.pi, 25)]), G.tondo(0.012, 5), su=(0, 0, 1), tappi=False)
            for k in range(40):                                                             # fieno strappato ai piedi, basso e largo
                t = r.uniform(0, 2 * math.pi); d_ = D / 2 + r.uniform(-0.05, 0.7)
                G.sasso(L, "fieno_secco", (c[0] + d_ * math.cos(t), c[1] + d_ * math.sin(t), 0.015), (r.uniform(0.2, 0.45), r.uniform(0.2, 0.45), 0.05), SEME + 980 + k, sud=2, piatto=0.8)
            for k in range(60):                                                             # fili che pendono dall'orlo delle ciocche
                t = r.uniform(0, 2 * math.pi); z_ = r.uniform(0.1, Hp * 0.5); rr_ = float(np.interp(z_ / Hp, zz[:, 0], rad[:, 0])) * 0.99
                q = np.array([c[0] + rr_ * math.cos(t), c[1] + rr_ * math.sin(t), z_])
                G.estrudi(L, "fieno_secco", np.array([q, q + np.array([0.04 * math.cos(t), 0.04 * math.sin(t), -r.uniform(0.15, 0.4)])]), G.tondo(0.005, 4), su=(1, 0, 0), tappi=False)
        elif attorno == "letamaio":
            r = np.random.default_rng(SEME + 900); c = (x0 - 2.4, y1 - 1.0)
            G.tornio(L, "letame", [(1.5, 0.0), (1.4, 0.3), (1.0, 0.65), (0.4, 0.85), (0.0, 0.9)], (c[0], c[1], -0.02), k=28, seme=SEME + 901, irr=0.15)
            for k in range(40): G.sasso(L, "fieno_secco" if k % 3 else "letame", (c[0] + r.normal(0, 0.6), c[1] + r.normal(0, 0.5), 0.5 + r.normal(0, 0.15)), (0.2, 0.2, 0.06), SEME + 905 + k, sud=1)
            G.verga(L, "legno", np.array([(c[0] + 0.3, c[1], 0.5), (c[0] + 0.6, c[1] + 0.2, 1.9)]), 0.017, SEME + 950, rastrema=0.05)
            for k in (-1, 0, 1): G.verga(L, "ferro", np.array([(c[0] + 0.3 + 0.03 * k, c[1] + 0.03 * k, 0.5), (c[0] + 0.25 + 0.03 * k, c[1] - 0.02 + 0.03 * k, 0.2)]), 0.007, SEME + 960 + k, rastrema=0.6)
        elif attorno == "bovini":
            import animale
            for k in range(1 if rr.random() < 0.5 else 2):
                aggiungi(animale.costruisci("bovino", (x0 + Lb * (0.25 + 0.35 * k), y0 - 3.0 - 0.8 * k, 0.0), float(rr.uniform(-40, 40)) + 180 * k, SEME + 970 + k))
        elif attorno == "carro_del_fieno":
            aspetta(dict(estra)["carro"], "carro.py", os.path.join(PARTI, "carro"))
            ob = E.importa(os.path.join(PARTI, "carro", "carro.blend"), ("",), ("suolo", "terreno", "pavimento", "impronta"), sposta=(x1 + 3.0, y0 - 2.6, 0.0), ruota_z=0.35, prefisso="carro_")
            aggiungi(ob); pia = [o for o in ob if "pianale" in o.name] or [o for o in ob if o.type == "MESH"]
            lo, hi = E.ingombro(pia); cx, cy = (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2
            ax, ay = (hi[0] - lo[0]) * 0.42, (hi[1] - lo[1]) * 0.42
            fieno_mucchio(cx - ax, cx + ax, cy - ay, cy + ay, float(hi[2]) - 0.02, float(hi[2]) + 1.1, SEME + 990, sporge=1.0)
        elif attorno == "niente": stato_att = "costruito"
    except Exception as e:
        stato_att = f"non costruito ({str(e)[:80]})"; avvisi.append("attorno: " + str(e)[:200])

    # ================================================================== suolo
    m = 6.0
    aggiungi(E.suolo("suolo", x0 - m - (3.0 if attorno == "pagliaio" else 0), x1 + m, y0 - m, y1 + m * 0.6, "erba", SEME + 700,
                     buchi=[(x0 + 0.05, x1 - 0.05, y0 + 0.05, y1 - 0.05)] if not (PILASTRI or GRANAIO) else []))
    nuovi = L.costruisci("stalla"); aggiungi(nuovi)
    for o in nuovi:
        bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()

    # ================================================================== salvataggio e registro
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "stalla.blend"))
    mesh = [o for o in bpy.context.scene.objects if o.type == "MESH" and not o.name.startswith(("suolo",))]
    lo_, hi_ = E.ingombro(mesh)
    gr = REG["variabili"]["gruppi"]; stati.update(stati_p)
    def voce(nome, valore, st=None):
        if st is None: st = "non si applica" if valore in (None, [], "non_si_applica") else "costruito"
        return {"variabile": gr[nome], "valore": valore, "stato": st, "valori_non_costruibili": []}
    def st_lista(v):
        if not v: return None
        bad = [p for p in v if not str(stati.get(p, "costruito")).startswith("costruito")]
        return "costruito" if not bad else "; ".join(f"{p}: {stati.get(p)}" for p in bad)
    R.registro["scelte"].update({"tipo": tipo, "ventilazione": vent, "parti": parti, "addosso": addosso, "attorno": attorno, "muro": muro_s, "copertura": copertura})
    R.registro["misure"].update({"lungo": round(Lb, 2), "largo": round(Wb, 2), "alto_gronda": round(Hg, 2), "pendenza": round(math.degrees(PEND), 1)})
    R.registro["variabili"] = {"tipo": voce("tipo", tipo), "ventilazione": voce("ventilazione", vent), "parti": voce("parti", parti or ["niente"], st_lista(parti) or "costruito"),
                               "addosso": voce("addosso", addosso or ["niente"], st_lista(addosso) or "costruito"), "attorno": voce("attorno", attorno, stato_att),
                               "muro": voce("muro", muro_s), "manto": voce("manto", copertura)}
    q = lambda v: (", ".join(v) if isinstance(v, list) else str(v)).replace("_", " ") if v else ""
    righe = [f"{hi_[0] - lo_[0]:.1f} × {hi_[1] - lo_[1]:.1f} m, alto {hi_[2]:.1f} m", q(tipo),
             " · ".join(x for x in (q(vent), q(parti)) if x), " · ".join(x for x in (q(addosso), q(attorno)) if x) or "niente attorno",
             " · ".join(x for x in (q(muro_s), q(copertura)) if x)]
    json.dump({"seme": SEME, "regole": R.registro, "avvisi": avvisi, "stati": stati, "righe_pezzo": righe, "agganci": agganci,
               "ingombro_m": [round(float(hi_[0] - lo_[0]), 2), round(float(hi_[1] - lo_[1]), 2), round(float(hi_[2]), 2)],
               "origine": "centro del corpo a terra, fronte verso y negativo"},
              open(os.path.join(OUT, "stalla.json"), "w"), indent=1, ensure_ascii=False, default=float)
    print("STALLA OK", tipo, vent, parti, addosso, attorno, muro_s, copertura, *avvisi)
