# Animali del villaggio a regole (25/12): un solo generatore per i quadrupedi, specie e razze come schede.
# Seme -> scelte dalla scheda delle variabili della specie (ricerca-reale/schede-variabili/<specie>.json, estrazione pesata,
# spostata dalle scale) -> misure dal reale (regole/animale.json, fonte per ogni numero) -> scheletro a giunti nei limiti
# dei manichini vincolati -> gruppi muscolari colorati -> pelle unica -> griglia a quad che segue i confini dei gruppi
# (QuadriFlow con i confini come spigoli da rispettare) -> parti a sé (orecchie, corna, coda, criniera, occhi, finimenti)
# -> mantello. I low poly di studio non danno misure (regola 4b approvata da Nico il 24/12).
#
# Uso da riga di comando (come gli altri pezzi a sé, per set10.py):
#   python3 animale.py SEME CARTELLA            SCHEDE='{"specie":"bovino","posa":"pascolo"}'  -> CARTELLA/animale.blend + .json
#   python3 bovino.py SEME CARTELLA            (bovino.py, pecora.py... fissano la specie e scrivono <specie>.blend/.json)
# Uso dentro una scena Blender già aperta (campi, villaggio):
#   import animale; oggetti = animale.costruisci("pecora", (x, y, z), rot_z_gradi, seme, {"posa": "pascolo", "mantello": "bianco"})
#   -> lista di oggetti Blender (radice vuota + maglie), già posati. griglia=False salta QuadriFlow (più veloce, ~3 s).
#   GRUPPI=1 nell'ambiente (o scelte {"vista": "gruppi"}) colora i gruppi muscolari invece del mantello.
import os, sys, json, time
import numpy as np
QUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, QUI)
from animale_corpo import scheletro, primitive, sottrazioni, campo, cornice_testa, GRUPPI
import animale_parti as AP

REGOLE = os.path.join(QUI, "..", "regole", "animale.json")
from regole import RICERCA as _RICERCA   # dati degli studi: variabile RICERCA, cartella del progetto o copia nel motore
SCHEDE_V = os.path.join(_RICERCA, "schede-variabili")
SCALE_ORD = {"V-LUS": ["misero", "contadino", "artigiano", "borghese", "patrizio", "nobile", "principe", "re"],
             "V-CUR": ["trascurato", "normale", "curato", "restaurato"],
             "V-USO": ["mai", "leggero", "normale", "pesante", "brutale"]}
MEDIO = {"V-LUS": "contadino", "V-CUR": "normale", "V-USO": "normale"}


# ---------------------------------------------------------------- scelte dalla scheda
def _fattore(sposta, contesto):
    """Moltiplicatore del peso di un valore secondo le scale del contesto. Scale ordinali: estremi + interpolazione."""
    k = 1.0
    for cod, tab in (sposta or {}).items():
        g = contesto.get(cod)
        if g is None: continue
        if cod in SCALE_ORD:
            lista = SCALE_ORD[cod]; i = lista.index(g) if g in lista else lista.index(MEDIO[cod])
            pts = {lista.index(x): v for x, v in tab.items() if x in lista}
            pts.setdefault(lista.index(MEDIO[cod]), 1.0)
            xs = sorted(pts); k *= float(np.interp(i, xs, [pts[x] for x in xs]))
        else:
            k *= tab.get(g, 1.0)
    return k


def scegli(scheda, rng, fisse, contesto):
    """Estrae un valore per ogni variabile a scelta della scheda (pesi spostati dalle scale, esclusioni rispettate)."""
    sc = dict(fisse); motivi = {}
    for sez in ("forma_base", "struttura", "sopra_addosso", "attorno", "materiali_finitura_decoro"):
        for var in scheda["sezioni"].get(sez, []):
            x0 = next((x for x in var.get("valori", []) if isinstance(x, dict) and x.get("id") == sc.get(var["id"])), None)
            for k, v in ((x0 or {}).get("imposta") or {}).items(): sc.setdefault(k, v)   # anche per i valori fissati a mano
            if not isinstance(var.get("valori"), list) or var["id"] in sc: continue
            ids, w = [], []
            for x in var["valori"]:
                if "solo_se" in x and not all(sc.get(a) in (b if isinstance(b, list) else [b]) for a, b in x["solo_se"].items()): continue
                if any(sc.get(e.split("=")[0].split(".")[-1]) == e.split("=")[1] for e in x.get("esclude_con", [])): continue
                ids.append(x["id"]); w.append(x.get("frequenza", 0) * _fattore(x.get("sposta"), contesto))
            if not ids: continue
            w = np.array(w) + 1e-9; sc[var["id"]] = ids[int(rng.choice(len(ids), p=w / w.sum()))]; motivi[var["id"]] = "seme"
        for var in scheda["sezioni"].get(sez, []):          # valori che impostano altre variabili (vacca -> sesso femmina, età adulta)
            x = next((x for x in var.get("valori", []) if isinstance(x, dict) and x.get("id") == sc.get(var["id"])), None)
            for k, v in ((x or {}).get("imposta") or {}).items(): sc.setdefault(k, v)
    return sc


# ---------------------------------------------------------------- misure
def misure(R, specie, sc, rng):
    """Proporzioni della specie (frazioni dell'altezza al garrese) + razza/tipo + sesso + età + condizione -> metri."""
    sp = R["specie"][specie]; tipo = sp["tipi"].get(sc.get("tipo"), {})
    Hc = tipo.get("H", sp["H"])
    H = float(np.clip(rng.normal(Hc["moda"], (Hc["campo"][1] - Hc["campo"][0]) / 4), *Hc["campo"]))
    ses = sc.get("sesso", "femmina"); H *= sp.get("dimorfismo", {}).get(ses, 1.0)
    H = min(H, Hc["campo"][1] * 1.03)          # il sesso non porta fuori dal campo misurato della razza (al massimo +3%)
    eta = sc.get("eta", "adulto"); ge = R["eta"][eta]; H *= ge["H"]
    f = dict(sp["proporzioni"]); f.update(tipo.get("proporzioni", {}))
    for k, v in ge.get("proporzioni", {}).items(): f[k] = f.get(k, 0) * v
    # scarto individuale entro il campo del reale (deviazione relativa per proporzione)
    disp = sp.get("dispersione", 0.04)
    for k in list(f):
        if isinstance(f[k], (int, float)) and k not in ("collo_ang", "testa_ang", "pastorale_ang", "metatarso_ang"):
            f[k] = f[k] * (1 + rng.normal(0, disp * 0.5))
    lin = ["tronco", "torace", "larg_torace", "larg_anca", "collo", "testa", "testa_larg", "muso_l", "collo_spess", "omero", "avambraccio",
           "metacarpo", "pastorale", "metatarso", "coscia", "gamba", "arto", "zoccolo_h", "zoccolo_l", "occhio_r", "appiombo_ant", "appiombo_post"]
    P = {k: (v * H if k in lin else v) for k, v in f.items()}
    P["H"] = H; P["groppa"] = f["groppa"] * H; P["piede"] = sp["piede"]
    cond = {"magro": -1, "normale": 0, "grasso": 1}.get(sc.get("condizione", "normale"), 0)
    P["pancia"] = f["pancia"] * (1 + 0.06 * cond) * (1.08 if sc.get("gravida") == "si" else 1)
    if ses == "maschio": P["collo_spess"] *= sp.get("collo_maschio", 1.12)
    return P, cond


# ---------------------------------------------------------------- colori del mantello
def rumore3(P, f, seme, oct=3):
    """Rumore a valori 3D (somma di ottave), media ~0, per macchie e sfumature."""
    from scipy.ndimage import map_coordinates
    rng = np.random.default_rng(seme); out = np.zeros(len(P)); amp = 1.0; tot = 0
    lo = P.min(0) - 0.1
    for o in range(oct):
        ff = f * 2 ** o; n = int(np.ceil((P.max(0) - lo).max() * ff)) + 4
        g = rng.normal(size=(n, n, n)).astype(np.float32)
        out += amp * map_coordinates(g, ((P - lo) * ff + 1).T, order=3, mode="nearest"); tot += amp; amp *= 0.5
    return out / tot


def mantello(V, G, S, P, sp, sc, seme, R):
    """Colore per vertice: colore di base della scheda + disegno (pezzato, stella, calzini, mulo, sfumato), ventre più chiaro,
    estremità (muso, zampe, punta della coda) secondo il mantello, variazione fine del pelo."""
    man = sp["mantelli"][sc.get("mantello", next(iter(sp["mantelli"])))]
    base = np.array(man["colore"], float); n = len(V); H = P["H"]
    C = np.tile(base, (n, 1))
    z = V[:, 2] / H
    # ventre più chiaro (controombreggiatura), ombre in alto più scure per i mantelli che lo hanno
    sch = man.get("ventre", 0.15)
    ventre = np.clip((S["sterno"][2] / H + 0.12 - z) / 0.25, 0, 1) * (np.isin(G, ["addome", "pettorale", "costato", "mammella", "quadricipite", "bicipite_f", "semitendinoso"]))
    C = C * (1 - sch * ventre[:, None]) + np.array(man.get("chiaro", [0.85, 0.78, 0.65])) * sch * ventre[:, None]
    dorso = np.clip((z - 0.85) / 0.2, 0, 1)
    C = C * (1 - man.get("dorso_scuro", 0.0) * dorso[:, None])
    # estremità
    ext = man.get("estremita")
    if ext:
        col = np.array(ext["colore"], float)
        if "zampe_sotto" in ext:
            m = np.clip((ext["zampe_sotto"] * H - V[:, 2]) / (0.06 * H), 0, 1) * np.isin(G, ["arto_distale", "avambraccio", "gastrocnemio", "zoccolo"])
            C = C * (1 - m[:, None]) + col * m[:, None]
        if ext.get("muso"):
            m = (G == "muso").astype(float); C = C * (1 - m[:, None]) + col * m[:, None]
    if man.get("faccia_scura"):
        m = np.isin(G, ["testa", "muso", "massetere"]).astype(float); C = C * (1 - m[:, None]) + np.array(man["faccia_scura"]) * m[:, None]
    if man.get("muso_chiaro"):          # anello chiaro attorno al muso (bovini rossi e bruni, asini)
        f, su, lat = cornice_testa(S); a = (V - S["nuca"]) @ f / P["testa"]
        m = np.clip(1 - np.abs(a - 0.82) / 0.10, 0, 1) * 0.65 * np.isin(G, ["muso", "testa", "massetere"])
        C = C * (1 - m[:, None]) + np.array(man["muso_chiaro"]) * m[:, None]
    if sp.get("naso_colore"):           # specchio nasale nudo
        f, su, lat = cornice_testa(S); a = (V - S["nuca"]) @ f / P["testa"]; b = (V - S["nuca"]) @ su / P["testa_larg"]
        m = np.clip((a - 0.90) / 0.04, 0, 1) * (b > -0.15) * (G == "muso")
        if P.get("naso_r"):     # carnivori: tartufo piccolo in punta, non tutta la faccia del muso
            d_ = np.linalg.norm(V - (S["nuca"] + f * P["testa"] * 1.0 + su * P["testa_larg"] * 0.06), axis=1) / P["testa_larg"]
            m = np.clip((P["naso_r"] - d_) / 0.05, 0, 1) * np.isin(G, ["muso", "testa"])
        C = C * (1 - m[:, None]) + np.array(man.get("naso", sp["naso_colore"])) * m[:, None]
    if man.get("occhiaie"):
        f, su, lat = cornice_testa(S); a = (V - S["nuca"]) @ f / P["testa"]; b = (V - S["nuca"]) @ su / P["testa_larg"]
        m = np.clip(1 - np.abs(a - P["occhio_pos"]) / 0.12, 0, 1) * (np.abs(b - 0.1) < 0.4) * np.isin(G, ["testa"])
        C = C * (1 - 0.6 * m[:, None]) + np.array(man["occhiaie"]) * 0.6 * m[:, None]
    # disegno
    dis = sc.get("disegno", "unito"); bianco = np.array(man.get("macchia", [0.92, 0.90, 0.86]))
    if man.get("macchia") and dis in ("unito", "stella", "lista", "calzini"): dis = man.get("disegno_base", "pezzato")   # un mantello pezzato ha sempre le sue macchie
    if dis == "pezzato":
        rn = rumore3(V, 3.2 / H, seme + 11, 3) + 0.35 * (0.5 - z) - 0.15
        m = np.clip(rn * 8 + 0.5, 0, 1)
        C = C * (1 - m[:, None]) + bianco * m[:, None]
    if dis in ("stella", "lista", "pezzato") or sc.get("faccia") == "bianca":
        f, su, lat = cornice_testa(S); rel = V - S["nuca"]; a = rel @ f / P["testa"]; b = rel @ su / P["testa_larg"]; c = rel @ lat / P["testa_larg"]
        lung = {"stella": (0.20, 0.35), "lista": (0.15, 1.0), "pezzato": (0.15, 0.9)}.get(dis, (0.0, 1.1))
        larg = 0.14 if dis != "pezzato" else 0.22
        cen = (lung[0] + min(lung[1], 0.9)) / 2; semi = (min(lung[1], 0.9) - lung[0]) / 2
        rr = np.sqrt(((a - cen) / semi) ** 2 + (c / larg) ** 2) + 0.25 * rumore3(V, 25 / H, seme + 17, 1)
        m = np.clip((1 - rr) / 0.15, 0, 1) * (b > 0.0) * np.isin(G, ["testa", "muso"])
        if sc.get("faccia") == "bianca": m = np.isin(G, ["testa", "muso", "massetere"]).astype(float) * (b > -0.6)
        C = C * (1 - m[:, None]) + bianco * m[:, None]
    if dis in ("calzini", "pezzato") or sc.get("calzini"):
        alt = 0.18 if dis == "calzini" else 0.10
        m = np.clip((alt * H - V[:, 2]) / (0.03 * H), 0, 1) * (G == "arto_distale")
        C = C * (1 - m[:, None]) + bianco * m[:, None]
    if dis == "smoking":           # bicolore del gatto e del cane: bianchi petto, ventre, zampe e muso sotto il naso, scuro il resto
        rn = 0.05 * rumore3(V, 10 / H, seme + 21, 2)
        f, su, lat = cornice_testa(S); b = (V - S["nuca"]) @ su / P["testa_larg"]
        m = np.clip((S["sterno"][2] / H + 0.05 - z + rn) / 0.08, 0, 1) * ~np.isin(G, ["testa", "muso", "massetere", "coda"])
        m = np.maximum(m, np.isin(G, ["pettorale", "sternocefalico"]) * np.clip((0.62 - z + rn) / 0.08, 0, 1))
        m = np.maximum(m, (G == "muso") * np.clip((0.05 - b + rn) / 0.08, 0, 1))
        m = np.maximum(m, np.isin(G, ["arto_distale", "zoccolo"]) * np.clip((0.22 - z + rn) / 0.05, 0, 1))
        C = C * (1 - m[:, None]) + bianco * m[:, None]
    if dis == "cinghiato":
        d_ = np.abs(V[:, 0] - sp.get("cinghia_x", 0.55) * P["tronco"] + 0.04 * H * rumore3(V, 8 / H, seme + 19, 2)) / (0.12 * P["tronco"])
        m = np.clip((1 - d_) / 0.12, 0, 1)
        m = m * ~np.isin(G, ["arto_distale", "zoccolo"])
        C = C * (1 - m[:, None]) + bianco * m[:, None]
    if dis == "riga_mulina":     # croce dell'asino: riga sul dorso e sulle spalle
        # bordi sfumati col rumore: una riga di pelo, non un nastro adesivo
        rr = 0.006 * H * rumore3(V, 30 / H, seme + 31, 2)
        m = np.clip((0.025 * H - np.abs(V[:, 1]) + rr) / (0.025 * H), 0, 1) * np.clip((z - 0.84) / 0.06, 0, 1) * np.clip((0.95 * P["tronco"] - V[:, 0]) / (0.05 * H), 0, 1)
        m2 = np.clip((0.022 * H - np.abs(V[:, 0] - S["garrese"][0]) + rr) / (0.03 * H), 0, 1) * np.clip((z - 0.66) / 0.14, 0, 1) * (np.abs(V[:, 1]) < P["larg_torace"] * 0.7)
        m = np.clip(m + m2, 0, 1)
        C = C * (1 - 0.8 * m[:, None]) + np.array(man.get("riga", [0.12, 0.10, 0.08])) * 0.8 * m[:, None]
    if dis == "pomellato":
        rn = rumore3(V, 14 / H, seme + 5, 1); m = np.clip((rn - 0.35) * 4, 0, 1) * 0.35
        C = C * (1 - m[:, None]) + np.array(man.get("chiaro", [0.85, 0.85, 0.85])) * m[:, None]
    if dis == "focato":           # nero focato (cani, maiali): fuoco su muso, sopracciglia, zampe
        m = (G == "muso") | ((G == "arto_distale") & (V[:, 2] < 0.2 * H)) | (G == "pettorale") * (z < 0.55)
        C = C * (1 - m[:, None]) + np.array(man.get("fuoco", [0.6, 0.35, 0.15])) * m[:, None]
    if dis == "tigrato" or (dis in ("unito", "pezzato", "smoking") and man.get("tigrato")):   # soriano e bianco: righe solo sul colore
        # strisce del soriano e del tigrato: verticali sui fianchi, ad anelli sulle zampe e sulla coda, riga scura sul dorso;
        # coordinata storta dal rumore e bordo morbido, così le strisce si spezzano e si biforcano come nel pelo vero
        zamp = np.isin(G, ["arto_distale", "avambraccio", "gastrocnemio", "zoccolo"])
        cx = np.where(zamp, V[:, 2] * 1.3, V[:, 0]) + 0.035 * H * rumore3(V, 7 / H, seme + 3, 2)
        ph = np.sin(cx / (man.get("riga_passo", 0.042) * H) * np.pi + 1.2 * rumore3(V, 14 / H, seme + 41, 2))
        lati = np.clip(1 - np.clip((z - 0.25) / 0.6, 0, 1) * 0 , 0, 1)
        m = np.clip((ph - 0.45) / 0.30, 0, 1) * (1 - 0.85 * ventre) * ~np.isin(G, ["muso"])
        m = np.maximum(m, np.clip((0.03 * H - np.abs(V[:, 1])) / (0.02 * H), 0, 1) * np.clip((z - 0.86) / 0.08, 0, 1))
        fz = man.get("riga_forza", 0.7)      # quanto è scura la riga (soriano più morbido del tigrato)
        m = m * np.clip(np.linalg.norm(C - bianco, axis=1) / 0.25, 0, 1)    # niente righe sulle macchie bianche
        m = m * np.clip((ph - man.get("riga_soglia", 0.45)) / 0.30 + 1, 0, 1) if "riga_soglia" in man else m
        C = C * (1 - fz * m[:, None]) + np.array(man.get("riga", [0.15, 0.12, 0.1])) * fz * m[:, None]
    # zoccoli e unghie
    zc = np.array(man.get("zoccolo", sp.get("zoccolo_colore", [0.10, 0.09, 0.08])))
    if P["piede"] != "zampa":           # nelle zampe a dita il gruppo «zoccolo» sono dita e cuscinetti, col colore del mantello
        m = (G == "zoccolo"); C[m] = zc
    # pelo: variazione fine e piccole ciocche più scure (non più del 6%)
    rn = rumore3(V, 60 / H, seme + 7, 2); C = C * (1 + 0.06 * rn[:, None])
    # sporco: fango alle zampe, letame sui quarti
    sp_ = sc.get("sporco", "pulito")
    if sp_ != "pulito":
        fango = np.array([0.22, 0.17, 0.11])
        alt = {"fango_zampe": 0.22, "infangato": 0.45, "letame": 0.30}.get(sp_, 0.2)
        rn = rumore3(V, 9 / H, seme + 13, 2)
        zz = V[:, 2] if sc.get("posa") != "sdraiata" else np.where(np.isin(G, ["arto_distale", "avambraccio", "gastrocnemio"]), 0.0, H)   # sdraiata: solo le zampe
        m = np.clip((alt * H - zz) / (0.08 * H) + rn * 0.6, 0, 1) * 0.85
        if sp_ == "letame":   # croste sul retro delle cosce: zona sfumata per posizione (non per gruppo, che darebbe bordi netti)
            Lt_ = P["tronco"]; dietro = np.clip((0.20 * Lt_ - V[:, 0]) / (0.12 * Lt_), 0, 1)
            fascia = np.clip((V[:, 2] - 0.22 * H) / (0.10 * H), 0, 1) * np.clip((0.80 * H - V[:, 2]) / (0.15 * H), 0, 1)
            rn2 = rumore3(V, 22 / H, seme + 37, 2)
            m = np.maximum(m, np.clip(rn2 * 1.6 + 0.2, 0, 1) * dietro * fascia * 0.75)
        C = C * (1 - m[:, None]) + fango * m[:, None]
    return np.clip(C, 0, 1)


# ---------------------------------------------------------------- pelle e griglia
def pelle(prims, subs, passo, pelle_m=0.0, chiudi_m=0.0):
    from skimage.measure import marching_cubes
    import trimesh
    F, lo, Lab = campo(prims, subs, passo, pelle_m=pelle_m)

    def estrai(F):
        v, f, _, _ = marching_cubes(F, 0); v = v * passo + lo
        m = trimesh.Trimesh(v, f, process=False)
        cc = trimesh.graph.connected_components(m.face_adjacency, min_len=1)
        big = max(cc, key=len); keep = np.zeros(len(f), bool); keep[big] = True
        usati = np.unique(f[keep]); mp = -np.ones(len(v), int); mp[usati] = np.arange(len(usati))
        vv, ff = v[usati], mp[f[keep]]
        genere = (2 - (len(vv) - len(trimesh.Trimesh(vv, ff, process=False).edges_unique) + len(ff))) // 2
        return v, vv, ff, usati, genere

    if chiudi_m > 0:       # carnivori a vita stretta: le conche fra gomito e torace e fra coscia e ventre restano buche (pozzetti) da riempire
        from scipy.ndimage import binary_closing as _bc, generate_binary_structure as _gb, iterate_structure as _it
        rr = max(1, int(round(chiudi_m / passo)))
        dentro = F < 0
        F = np.where(_bc(dentro, _it(_gb(3, 1), rr), border_value=0) & ~dentro, -0.5 * passo, F).astype(F.dtype)
    v, vv, ff, usati, genere = estrai(F)
    # controllo della topologia: un corpo d'animale non ha tunnel (genere 0). Dove due masse si sfiorano senza fondersi
    # (coscia e ventre del gatto, piega della grassella) resta un buco passante: si chiude con una chiusura morfologica
    # dell'interno, a raggio crescente, finché il genere torna 0 (al massimo 4 voxel, per non unire le zampe al corpo)
    from scipy.ndimage import binary_closing, generate_binary_structure, iterate_structure
    r = 1
    while genere > 0 and r <= 4:
        dentro = F < 0
        chiuso = binary_closing(dentro, iterate_structure(generate_binary_structure(3, 1), r), border_value=0)
        F2 = np.where(chiuso & ~dentro, -0.5 * passo, F).astype(F.dtype)
        v2, vv2, ff2, us2, g2 = estrai(F2)
        if g2 < genere: F, v, vv, ff, usati, genere = F2, v2, vv2, ff2, us2, g2
        r += 1
    pelle.genere = genere
    idx = np.clip(((v - lo) / passo).round().astype(int), 0, np.array(F.shape) - 1)
    g = np.array([prims[i].g for i in Lab[idx[:, 0], idx[:, 1], idx[:, 2]]])
    return vv, ff, g[usati], v, g


def quadriflow_sicuro(o, bpy, attesa=120, **kw):
    """QuadriFlow in un processo figlio con tempo massimo: su alcune maglie (vello bitorzoluto) il calcolo non finisce mai.
    Ritorna l'esito come l'operatore ({'FINISHED'} / {'CANCELLED'}) e, se finito, mette la maglia nuova in o."""
    import os, time, signal, tempfile
    out = tempfile.mktemp(suffix=".npz", dir="/tmp")
    pid = os.fork()
    if pid == 0:                                   # figlio: calcola e salva, poi esce senza toccare altro
        try:
            r = bpy.ops.object.quadriflow_remesh(**kw)
            if "FINISHED" in r:
                Vq = np.array([x.co for x in o.data.vertices], float)
                Fq = [list(p.vertices) for p in o.data.polygons]; n = max(len(p) for p in Fq)
                Fa = np.full((len(Fq), n), -1, int)
                for i, p in enumerate(Fq): Fa[i, :len(p)] = p
                np.savez(out, V=Vq, F=Fa); os._exit(0)
        except Exception:
            pass
        os._exit(1)
    t0 = time.time()
    while True:
        fin, st = os.waitpid(pid, os.WNOHANG)
        if fin: break
        if time.time() - t0 > attesa:
            os.kill(pid, signal.SIGKILL); os.waitpid(pid, 0); return {"CANCELLED"}
        time.sleep(0.2)
    if os.WEXITSTATUS(st) != 0 or not os.path.exists(out): return {"CANCELLED"}
    d = np.load(out); os.remove(out)
    Fq = [[int(i) for i in r if i >= 0] for r in d["F"]]
    me = bpy.data.meshes.new("_qf"); me.from_pydata(d["V"].tolist(), [], Fq); me.update()
    vecchia = o.data; o.data = me; bpy.data.meshes.remove(vecchia)
    return {"FINISHED"}


def griglia_gruppi(V, F, G, quad_facce, bpy):
    """Maglia a quad che segue i confini dei gruppi muscolari: decimazione -> etichette lisciate -> confini come spigoli
    vivi -> QuadriFlow che li rispetta. Ritorna vertici, facce, gruppo per vertice e la misura di allineamento."""
    import bmesh, scipy.sparse as sps
    from scipy.spatial import cKDTree
    me = bpy.data.meshes.new("_pelle"); me.from_pydata(V.tolist(), [], F.tolist()); me.update()
    o = bpy.data.objects.new("_pelle", me); bpy.context.scene.collection.objects.link(o)
    for x in bpy.context.selected_objects: x.select_set(False)
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    d = o.modifiers.new("d", "DECIMATE"); d.ratio = min(1.0, 60000 / max(len(F), 1)); bpy.ops.object.modifier_apply(modifier="d")
    me = o.data; V1 = np.array([x.co for x in me.vertices]); F1 = np.array([list(p.vertices) for p in me.polygons])
    ids = sorted(set(G)); gid = {x: i for i, x in enumerate(ids)}
    lab = np.array([gid[x] for x in G[cKDTree(V).query(V1)[1]]]); n = len(V1)
    E = np.r_[F1[:, [0, 1]], F1[:, [1, 2]], F1[:, [2, 0]]]
    A = sps.coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), shape=(n, n)).tocsr(); A = A + A.T
    for _ in range(4):
        O = sps.coo_matrix((np.ones(n), (np.arange(n), lab)), shape=(n, len(ids))).tocsr(); lab = np.asarray((A @ O + 2 * O).argmax(1)).ravel()
    lf = np.array([np.bincount(lab[t], minlength=len(ids)).argmax() for t in F1])
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); ns = 0
    for e in bm.edges:
        if len(e.link_faces) == 2 and lf[e.link_faces[0].index] != lf[e.link_faces[1].index]: e.smooth = False; ns += 1
    bm.to_mesh(me); bm.free()
    # QuadriFlow rifiuta le maglie con spigoli quasi nulli (triangoli schiacciati del marching cubes, specie dove le parti si toccano):
    # si sciolgono sotto 0,2 mm prima di ogni tentativo
    def pulisci():
        bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.dissolve_degenerate(threshold=2e-4); bpy.ops.mesh.normals_make_consistent(inside=False)
        bpy.ops.object.mode_set(mode="OBJECT")
    pulisci()
    r = quadriflow_sicuro(o, bpy, target_faces=int(quad_facce), use_preserve_sharp=True, smooth_normals=False, seed=1)
    prove = 1
    while "FINISHED" not in r and prove < 5:       # QuadriFlow rifiuta a volte la maglia decimata: rifusione a voxel e nuovo tentativo
        prove += 1
        # rifusione a voxel della grandezza che dà da sola ~30 mila quad, senza decimare: la decimazione crea punti non manifold
        area = sum(p.area for p in o.data.polygons)
        o.data.remesh_voxel_size = max(np.sqrt(area / 30000), 0.002) * (1 + 0.1 * (prove - 2)); bpy.ops.object.voxel_remesh()
        me = o.data; V1b = np.array([x.co for x in me.vertices]); F1b = [list(p.vertices) for p in me.polygons]
        lab_b = lab[cKDTree(V1).query(V1b)[1]]
        lf_b = np.array([np.bincount(lab_b[t], minlength=len(ids)).argmax() for t in F1b])
        bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
        for e in bm.edges:
            if len(e.link_faces) == 2 and lf_b[e.link_faces[0].index] != lf_b[e.link_faces[1].index]: e.smooth = False
        bm.to_mesh(me); bm.free(); V1, lab = V1b, lab_b
        # dal terzo tentativo pulizia della maglia (doppioni, buchi) e spigoli di confine non vincolanti
        if prove >= 3:
            # i punti non manifold nascono dove due parti del corpo si toccano (zampe ripiegate sotto la pancia):
            # si tolgono i vertici difettosi e si richiudono i buchi, poi normali coerenti
            bpy.ops.object.mode_set(mode="EDIT")
            for _ in range(3):
                bpy.ops.mesh.select_mode(type="VERT"); bpy.ops.mesh.select_all(action="DESELECT")
                bpy.ops.mesh.select_non_manifold(extend=False, use_wire=True, use_boundary=False, use_multi_face=True, use_non_contiguous=True, use_verts=True)
                bpy.ops.mesh.select_more(); bpy.ops.mesh.delete(type="VERT")
                bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.mesh.fill_holes(sides=0)
                bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.mesh.quads_convert_to_tris()
            bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.mesh.remove_doubles(threshold=1e-5); bpy.ops.mesh.normals_make_consistent(inside=False)
            bpy.ops.object.mode_set(mode="OBJECT")
            me = o.data; V1 = np.array([x.co for x in me.vertices]); lab = lab_b[cKDTree(V1b).query(V1)[1]]
        pulisci()
        r = quadriflow_sicuro(o, bpy, target_faces=int(quad_facce), use_preserve_sharp=prove < 4, use_mesh_symmetry=False, smooth_normals=False, seed=prove)
    V2 = np.array([x.co for x in o.data.vertices]); F2 = [list(p.vertices) for p in o.data.polygons]
    l2 = lab[cKDTree(V1).query(V2)[1]]
    # misura: quota dei confini fra gruppi (sulla maglia nuova) che corre lungo spigoli fra facce di gruppo diverso
    fl = np.array([np.bincount(l2[p], minlength=len(ids)).argmax() for p in F2])
    bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
    tot = conf = 0
    for e in bm.edges:
        if len(e.link_faces) == 2:
            a, b = e.link_faces[0].index, e.link_faces[1].index
            if fl[a] != fl[b]:
                tot += 1; v0, v1 = e.verts[0].index, e.verts[1].index
                conf += int(l2[v0] != l2[v1]) == 0   # spigolo che sta tutto su un confine (i due vertici condividono la frontiera)
    bm.free(); bpy.data.objects.remove(o)
    quad = sum(1 for p in F2 if len(p) == 4) / max(len(F2), 1)
    return V2, F2, np.array([ids[i] for i in l2]), fl, {"spigoli_di_confine_prima": ns, "quadriflow": list(r)[0], "tentativi": prove, "facce": len(F2), "quota_quad": round(quad, 3),
                                                        "confini_lungo_spigoli": round(conf / max(tot, 1), 3)}


# ---------------------------------------------------------------- costruzione
def genera(specie, seme, scelte=None, contesto=None, griglia=True):
    """Tutto il calcolo senza Blender per la pelle; ritorna un dict con maglie numpy e il registro."""
    R = json.load(open(REGOLE, encoding="utf-8")); sp = R["specie"][specie]
    scheda = json.load(open(os.path.join(SCHEDE_V, sp["scheda"] + ".json"), encoding="utf-8"))
    rng = np.random.default_rng(seme); contesto = dict(contesto or {})
    sc = scegli(scheda, rng, scelte or {}, contesto)
    P, cond = misure(R, specie, sc, rng)
    posa = R["pose"].get(sc.get("posa", "in_piedi"), {}); posa = dict(posa); posa["girata"] = posa.get("girata", 0) * rng.uniform(-1, 1)
    S = scheletro(P, posa, rng)
    prims = primitive(S, P, sc.get("sesso", "femmina"), cond, rng)
    if sc.get("vello") not in (None, "tosato", "corto") and sp.get("lana"):
        prims += vello(S, P, sc, prims, rng)
    subs, _ = sottrazioni(S, P)
    passo = P["H"] / R["griglia"]["celle_per_garrese"]
    V, F, G, Vall, Gall = pelle(prims, subs, passo, P["H"] * R["griglia"]["pelle"] * (1 + 0.4 * cond) * P.get("grasso_pelle", 1.0),
                                chiudi_m=0.03 * P["H"] if P.get("vita", 0) > 0 else 0.0)
    if posa.get("sdraiata"):          # a terra il ventre si appiattisce sul suolo invece di affondare
        V[:, 2] = np.maximum(V[:, 2], 0.0)
    if (G == "vello").any():
        import trimesh
        nrm = trimesh.Trimesh(V, F, process=False).vertex_normals
        am = {"lungo": 0.016, "medio": 0.011, "ricresciuto": 0.006}.get(sc.get("vello"), 0.01) * P["H"]
        rn = rumore3(V, 22 / P["H"], seme + 23, 3); rn2 = rumore3(V, 60 / P["H"], seme + 29, 1)
        w = (G == "vello").astype(float)
        from scipy.sparse import coo_matrix          # bordo del vello sfumato sui vicini
        E = np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]; Adj = coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), shape=(len(V),) * 2).tocsr(); Adj = Adj + Adj.T
        deg = np.asarray(Adj.sum(1)).ravel() + 1e-9
        for _ in range(3): w = (Adj @ w + w) / (deg + 1)
        V = V + nrm * ((np.abs(rn) * 1.4 - 0.3) * am + rn2 * am * 0.12)[:, None] * w[:, None]
    return {"R": R, "sp": sp, "sc": sc, "P": P, "S": S, "V": V, "F": F, "G": G, "cond": cond, "scheda": scheda, "seme": seme, "specie": specie}


def vello(S, P, sc, prims, rng):
    """Lana: le primitive del tronco, del collo e delle cosce gonfiate dello spessore del vello (stagione e tosatura)."""
    sp_ = {"lungo": 0.085, "medio": 0.06, "ricresciuto": 0.035}.get(sc.get("vello"), 0.06) * P["H"]
    out = []
    from animale_corpo import Prim
    for p in prims:
        if p.g in ("costato", "addome", "lunghissimo", "gluteo", "bicipite_f", "semitendinoso", "quadricipite", "spalla", "tricipite", "collo_dorsale",
                   "sternocefalico", "gran_dorsale", "trapezio", "pettorale"):
            if hasattr(p, "gonfia"):        # scafo del tronco: si gonfia tutta la sezione dello spessore del vello
                out.append(p.gonfia(sp_)); continue
            a, b, r1, r2 = np.asarray(p.a, float), np.asarray(p.b, float), p.r1, p.r2
            g_ = sp_ / max(min(1, p.sy), 0.3); g2 = g_
            if p.g in ("collo_dorsale", "sternocefalico"):
                # sul collo la lana si ferma a metà e si assottiglia: testa e gola escono sempre dal vello
                b = a + (b - a) * 0.45; r2 = r1 + (r2 - r1) * 0.45; g_ = g_ * 0.7; g2 = g_ * 0.35
            q = Prim("vello", a, b, r1 + g_, r2 + g2, sy=p.sy, su=p.v, k=(p.k or 0.04) * 1.2)
            out.append(q)
    return out


def parti(A, rng):
    """Orecchie, corna, coda, criniera, occhi: maglie numpy con gruppo e colore."""
    S, P, sp, sc = A["S"], A["P"], A["sp"], A["sc"]; H = P["H"]
    man = sp["mantelli"][sc.get("mantello", next(iter(sp["mantelli"])))]
    f, su, lat = cornice_testa(S); nu = S["nuca"]; L = P["testa"]; tc = P["testa_larg"]
    T_ = lambda a, b, c=0.0: nu + f * (a * L) + su * (b * tc) + lat * (c * tc)
    out = []
    base = np.array(man["colore"], float)
    from scipy.spatial import cKDTree
    _albero = cKDTree(A["V"])
    def aggancia(R0, dentro=0.004):
        """Porta ogni radice di pelo sul punto di pelle più vicino, appena sotto la superficie: niente crini sospesi o sepolti."""
        d, i = _albero.query(R0); Pp = A["V"][i]; c = A["V"].mean(0)
        return Pp + (c - Pp) / np.linalg.norm(c - Pp, axis=1)[:, None] * dentro * H
    def colore_mantello(n): return np.tile(base, (n, 1))
    # occhi
    for s in (1, -1):
        ob, oc = (P.get("occhio_b", 0.20), P.get("occhio_c", 0.40)) if P.get("testa_forma") == "carnivoro" else (0.12, 0.50)
        c = T_(P["occhio_pos"] + 0.02, ob, oc * s) - lat * s * P["occhio_r"] * 0.35
        V, F = AP.occhio(c, P["occhio_r"] * 0.95)
        out.append(("occhio", V, F, np.tile(sp.get("occhio_colore", [0.05, 0.035, 0.03]), (len(V), 1)), "lucido"))
    # zoccoli
    if P["piede"] in ("zoccolo", "doppio_zoccolo"):
        zc = np.array(man.get("zoccolo", sp.get("zoccolo_colore", [0.10, 0.09, 0.08])))
        for k in ("piede_a_s", "piede_a_d", "piede_p_s", "piede_p_d"):
            nod = S[k.replace("piede", "nodello")]; asse = nod - S[k]; asse /= np.linalg.norm(asse)
            sdr = A["sc"].get("posa") == "sdraiata"
            su_z = asse if sdr else np.array([0, 0, 1.0])
            av = (S[k] - nod) if not sdr else np.array([0, 0, -1.0]) + np.array([1.0, 0, 0]) * 0.2
            av[2] = av[2] if sdr else 0
            if np.linalg.norm(av) < 1e-6: av = np.array([1.0, 0, 0])
            V, F, Z = AP.zoccolo(S[k] - (asse * P["zoccolo_h"] * 0.0), av, P["piede"], P["zoccolo_h"], P["zoccolo_l"], P["arto"] * P.get("zoccolo_larg", 1.6), su=su_z)
            out.append(("zoccolo", V, F, zc * (0.8 + 0.35 * Z[:, None]), "corno"))
    # orecchie
    tp_ = sp["tipi"].get(sc.get("tipo"), {})        # un tipo può cambiare orecchie e coda (segugio a orecchie pendenti, levriero a coda lunga)
    o = {**sp["orecchie"], **tp_.get("orecchie", {})}; tipo_o = sc.get("orecchie", o["tipo"])
    for s in (1, -1):
        b = T_(o.get("a", 0.04), o.get("b", 0.10), o.get("c", 0.50) * s)
        V, F, interno, punta = AP.orecchio(b, f, su, lat, s, o["lunghezza"] * H, o["larghezza"] * H, tipo_o, rng, spess=o.get("spessore", 0.006) * H / 1.1)
        C = colore_mantello(len(V)); dentro = np.array(o.get("interno", [0.85, 0.65, 0.58]))
        C = C * (1 - 0.7 * interno[:, None]) + dentro * 0.7 * interno[:, None]
        if man.get("orecchie_scure"): C = C * (1 - 0.6 * punta[:, None]) + np.array(man["orecchie_scure"]) * 0.6 * punta[:, None]
        out.append(("orecchio", V, F, C, "pelo"))
    # corna
    cr = sc.get("corna", "assenti")
    if cr not in ("assenti", "mozze", "nessuna") and sp.get("corna"):
        cn = sp["corna"][cr]; Lc = cn["lunghezza"] * H * (1.25 if sc.get("sesso") == "maschio" else 1.0) * (0.35 if sc.get("eta") == "giovane" else 1.0)
        Rc = cn["raggio"] * H * (1.3 if sc.get("sesso") == "maschio" else 1.0)
        for s in (1, -1):
            b = T_(cn.get("a", 0.02), cn.get("b", 0.28), cn.get("c", 0.42) * s)
            V, F, lungo = AP.corno(b, f, su, lat, s, Lc, Rc, cn["forma"], rng, anelli=cn.get("anelli", 0.0))
            c0, c1 = np.array(cn.get("base_colore", [0.78, 0.72, 0.60])), np.array(cn.get("punta_colore", [0.15, 0.12, 0.10]))
            m = np.clip((lungo - 0.55) / 0.45, 0, 1)[:, None]
            out.append(("corno", V, F, c0 * (1 - m) + c1 * m, "corno"))
    # coda
    cd = {**sp["coda"], **sp["tipi"].get(sc.get("tipo"), {}).get("coda", {})}; tipo_c = sc.get("coda", cd["tipo"])
    base_c = S["coda_base"] + np.array([-0.03 * H, 0, -0.06 * H])
    V, F, lungo, curva = AP.coda(base_c, H, cd["lunghezza"] * H, cd["raggio"] * H, tipo_c, rng, punta=cd.get("punta", 0.75))
    C = colore_mantello(len(V))
    if man.get("tigrato"):          # soriano: anelli scuri sulla coda, punta scura
        an = np.clip((np.sin(lungo * cd.get("anelli", 7) * np.pi * 2) - 0.2) / 0.5, 0, 1) * (0.4 + 0.6 * lungo)
        an = np.maximum(an, np.clip((lungo - 0.9) / 0.08, 0, 1))
        fz = min(0.85, man.get("riga_forza", 0.7) * 1.5)     # sulla coda gli anelli sono più netti che sui fianchi
        C = C * (1 - fz * an[:, None]) + np.array(man.get("riga", [0.15, 0.12, 0.1])) * fz * an[:, None]
    if man.get("coda_colore"): C = np.tile(man["coda_colore"], (len(V), 1))
    out.append(("coda", V, F, C, "pelo"))
    if cd.get("fiocco"):      # fiocco di peli alla punta (bovino, asino) o coda tutta di crini (cavallo)
        fc = cd["fiocco"]; k0 = int(len(curva) * fc["da"]); rad = curva[k0:]; nn = fc["ciocche"]
        idx = rng.integers(0, len(rad), nn); R0 = rad[idx] + rng.normal(0, cd["raggio"] * H * 0.4, (nn, 3))
        Dd = np.tile([-0.15, 0, -1.0], (nn, 1)) + rng.normal(0, 0.18, (nn, 3))
        Ls = fc["lunghezza"] * H * rng.uniform(0.6, 1.0, nn)
        V, F, U = AP.ciocche(R0, Dd, Ls, fc["larghezza"] * H, rng, gravita=0.9, segmenti=6, spess=0.003 * H)
        col = np.array(man.get("crini", man.get("coda_colore", man["colore"])))
        out.append(("crini", V, F, np.tile(col, (len(V), 1)) * (1 - 0.15 * U[:, None]), "crini"))
    # barba (capri e capre), setole del dorso (maiali)
    if sp.get("barba") and sc.get("barba", "si") != "no" and sc.get("eta") != "giovane":
        b_ = sp["barba"]; nn = b_["ciocche"]
        R0 = aggancia(np.array([T_(rng.uniform(0.55, 0.75), -0.45, rng.uniform(-0.15, 0.15)) for _ in range(nn)]))
        Dd = np.tile(-su * 0.7 + np.array([0, 0, -1.0]) * 0.5, (nn, 1)) + rng.normal(0, 0.12, (nn, 3))
        V, F, U = AP.ciocche(R0, Dd, b_["lunghezza"] * H * (1.4 if sc.get("sesso") == "maschio" else 1.0) * rng.uniform(0.6, 1, nn), b_["larghezza"] * H, rng, gravita=0.7, segmenti=5, spess=0.002 * H)
        out.append(("crini", V, F, np.tile(man.get("crini", man["colore"]), (len(V), 1)), "crini"))
    if sp.get("setole"):
        st = sp["setole"]; nn = st["ciocche"]; t = np.linspace(0.0, 1.0, nn)
        dors = [S["groppa"] * (1 - u) + S["garrese"] * u for u in t[: nn * 2 // 3]] + [S["garrese"] * (1 - u) + S["nuca"] * u for u in np.linspace(0, 0.9, nn - nn * 2 // 3)]
        R0 = aggancia(np.array(dors) + np.array([0, 0, 0.05 * H]) + rng.normal(0, 0.004 * H, (nn, 3)))
        Dd = np.tile([-0.3, 0, 1.0], (nn, 1)) + rng.normal(0, 0.2, (nn, 3))
        V, F, U = AP.ciocche(R0, Dd, st["lunghezza"] * H * rng.uniform(0.5, 1.0, nn), st["larghezza"] * H, rng, gravita=0.15, segmenti=3, spess=0.002 * H)
        out.append(("crini", V, F, np.tile(man.get("crini", np.array(man["colore"]) * 0.7), (len(V), 1)), "crini"))
    # criniera e ciuffo (equini)
    cri = sp.get("criniera")
    if cri and sc.get("criniera", "lunga") != "rasata":
        bc = S["base_collo"]; Lc = cri["lunghezza"] * H * (0.45 if sc.get("criniera") == "corta" else 1.0)
        dc = S["dir_collo"]; perp = np.cross(dc, (0, 1, 0)); perp = -perp / np.linalg.norm(perp)
        if perp[2] < 0: perp = -perp
        nn = cri["ciocche"]; t = np.linspace(0.05, 1.0, nn)
        top = [S["garrese"] * (1 - u) + (nu + su * tc * 0.3) * u for u in t]
        # le radici stanno sul filo superiore del collo (sopra la cresta), non sulla linea interna garrese-nuca
        R0 = aggancia(np.array([p + perp * P["collo_spess"] * (0.30 + 0.10 * np.sin(np.pi * u)) for p, u in zip(top, t)]) + rng.normal(0, 0.004 * H, (nn, 3)))
        lato = 1 if rng.random() < 0.7 else -1
        Dd = np.array([[0, lato * 0.8, 0.35]] * nn) + rng.normal(0, 0.15, (nn, 3))
        eretta = sc.get("criniera") == "eretta" or (cri.get("eretta", False) and sc.get("criniera") in (None, "lunga"))
        if eretta: Dd = np.array([perp * 1.0] * nn) + rng.normal(0, 0.1, (nn, 3))
        Ls = Lc * rng.uniform(0.6, 1.0, nn) * (0.35 if eretta else 1.0)
        V, F, U = AP.ciocche(R0, Dd, Ls, cri["larghezza"] * H, rng, gravita=0.2 if eretta else 0.9, segmenti=6, spess=0.003 * H, ondula=0.3)
        col = np.array(man.get("crini", [0.08, 0.06, 0.05]))
        out.append(("crini", V, F, np.tile(col, (len(V), 1)), "crini"))
        if not eretta:   # ciuffo sulla fronte
            nn2 = 10; R0 = np.array([T_(0.02, 0.35, rng.uniform(-0.25, 0.25)) for _ in range(nn2)])
            Dd = np.tile(f * 0.9 + su * 0.6, (nn2, 1)) + rng.normal(0, 0.12, (nn2, 3))
            V, F, U = AP.ciocche(R0, Dd, Lc * 0.6 * rng.uniform(0.7, 1, nn2), cri["larghezza"] * H, rng, gravita=0.5, segmenti=5, spess=0.003 * H)
            out.append(("crini", V, F, np.tile(col, (len(V), 1)), "crini"))
    return out


def finimenti(A, rng):
    """Cavezza, collare col campanaccio, giogo, basto, sella semplice, coperta: dalla scheda (sopra_addosso)."""
    S, P, sc = A["S"], A["P"], A["sc"]; H = P["H"]; out = []
    f, su, lat = cornice_testa(S); nu = S["nuca"]; L = P["testa"]; tc = P["testa_larg"]
    T_ = lambda a, b, c=0.0: nu + f * (a * L) + su * (b * tc) + lat * (c * tc)
    fin = sc.get("finimenti", "niente")
    corda = np.array([0.55, 0.45, 0.30]); cuoio = np.array([0.30, 0.18, 0.10]); legno = np.array([0.45, 0.32, 0.18])
    def anello(punti_fn, r, col, mat, n=36):
        P_ = np.array([punti_fn(t) for t in np.linspace(0, 2 * np.pi, n)])
        V, F = AP._tubo(np.vstack([P_, P_[:1]]), np.full(n + 1, r), n=6, chiudi=False)
        out.append((mat, V, F, np.tile(col, (len(V), 1)), mat))
    if fin in ("cavezza", "cavezza_e_campanaccio", "giogo", "basto", "sella"):
        mat = "corda" if fin != "sella" else "cuoio"; col = corda if mat == "corda" else cuoio
        anello(lambda t: T_(0.62, 0.0, 0) + su * np.cos(t) * tc * 0.46 + lat * np.sin(t) * tc * 0.42 * P["muso_largo"], 0.006 * H, col, mat)   # nasiera
        anello(lambda t: T_(0.10, 0.0, 0) + su * np.cos(t) * tc * 0.62 + lat * np.sin(t) * tc * 0.58, 0.006 * H, col, mat)                      # sopra la nuca
        if fin != "sella":
            pts = [T_(0.62, -0.46), T_(0.45, -0.75), S["punta_spalla"] + np.array([0.10 * H, 0, -0.25 * H]), S["punta_spalla"] + np.array([0.18 * H, 0.05 * H, -0.45 * H])]
            V, F = AP._tubo(np.array(pts), np.full(4, 0.006 * H), n=6)
            out.append(("corda", V, F, np.tile(corda, (len(V), 1)), "corda"))     # lunghina che pende
    if fin in ("collare_e_campanaccio", "cavezza_e_campanaccio"):
        bc, nu2 = S["base_collo"], S["nuca"]; c = bc * 0.35 + nu2 * 0.65; dc = S["dir_collo"]
        perp = np.cross(dc, (0, 1, 0)); perp = -perp / np.linalg.norm(perp)
        if perp[2] < 0: perp = -perp
        lat2 = np.cross(perp, dc); rr = P["collo_spess"] * 0.42
        anello(lambda t: c + perp * np.cos(t) * rr * 1.05 + lat2 * np.sin(t) * rr * 0.85, 0.012 * H, cuoio, "cuoio")
        bas = c - perp * rr * 1.1
        V, F = AP._tubo(np.array([bas, bas - perp * 0.02 * H, bas - perp * 0.09 * H]), np.array([0.012, 0.035, 0.045]) * H, n=12)
        out.append(("ferro", V, F, np.tile([0.28, 0.25, 0.22], (len(V), 1)), "ferro"))
    if fin == "giogo":           # giogo da garrese (un solo bue mostrato: metà del giogo doppio, l'altro posto vuoto)
        g = S["garrese"] + np.array([0.06 * H, 0, 0.03 * H]); ww = 1.15 * H
        V, F = AP._tubo(np.array([g + (0, -0.25 * H, 0), g + (0, 0, 0.02 * H), g + (0, ww * 0.5, 0.02 * H), g + (0, ww, 0)]), np.full(4, 0.045 * H), n=10)
        out.append(("legno", V, F, np.tile(legno, (len(V), 1)), "legno"))
        for dx in (-0.18, 0.18):
            p0 = g + np.array([dx * H, 0, 0.02 * H]); V, F = AP._tubo(np.array([p0, p0 + (0, 0, -0.30 * H)]) , np.full(2, 0.015 * H), n=8)
            out.append(("legno", V, F, np.tile(legno * 0.9, (len(V), 1)), "legno"))
    if fin == "basto":
        g = S["dorso"] + np.array([0.05 * P["tronco"], 0, 0.02 * H]); wt = P["larg_torace"]
        for dy in (-1, 1):
            q = np.array([g + (0.12 * H, 0, 0.04 * H), g + (0.12 * H, dy * wt * 0.55, -0.05 * H), g + (0.12 * H, dy * wt * 0.62, -0.30 * H)])
            V, F = AP._tubo(q, np.full(3, 0.02 * H), n=8); out.append(("legno", V, F, np.tile(legno, (len(V), 1)), "legno"))
            q = q - np.array([0.30 * H, 0, 0]); V, F = AP._tubo(q, np.full(3, 0.02 * H), n=8); out.append(("legno", V, F, np.tile(legno, (len(V), 1)), "legno"))
            c = g + np.array([-0.03 * H, dy * wt * 0.78, -0.32 * H])
            V, F = AP._tubo(np.array([c + (0.17 * H, 0, 0), c - (0.17 * H, 0, 0)]), np.full(2, 0.16 * H), n=14)      # gerla o sacco
            out.append(("tessuto", V, F, np.tile([0.55, 0.48, 0.36], (len(V), 1)), "tessuto"))
    if fin == "sella":
        g = S["dorso"] + np.array([0.02 * P["tronco"], 0, 0.035 * H]); wt = P["larg_torace"]
        pts = [g + (0.15 * H, 0, 0.06 * H), g + (0.05 * H, 0, 0.0), g + (-0.10 * H, 0, 0.0), g + (-0.18 * H, 0, 0.08 * H)]
        V, F = AP._tubo(np.array(pts), np.array([0.05, 0.07, 0.07, 0.05]) * H, n=14, schiaccia=2.4)
        out.append(("cuoio", V, F, np.tile(cuoio, (len(V), 1)), "cuoio"))
        anello(lambda t: S["dorso"] + np.array([0.03 * P["tronco"], 0, -P["torace"] * 0.5]) + np.array([0, np.sin(t) * wt * 0.58, np.cos(t) * P["torace"] * 0.55]), 0.012 * H, cuoio, "cuoio")
        for dy in (-1, 1):
            q = np.array([g + (0, dy * wt * 0.5, 0), g + (0, dy * wt * 0.62, -0.45 * H)])
            V, F = AP._tubo(q, np.full(2, 0.008 * H), n=6); out.append(("cuoio", V, F, np.tile(cuoio, (len(V), 1)), "cuoio"))
    if fin == "coperta":
        g = S["dorso"]; wt = P["larg_torace"]
        V, F = AP._tubo(np.array([g + (0.25 * H, 0, 0.0), g + (-0.25 * H, 0, 0.0)]), np.full(2, wt * 0.62), n=20, schiaccia=1.0)
        col = np.array([[0.55, 0.12, 0.10], [0.20, 0.25, 0.45], [0.50, 0.44, 0.32]][rng.integers(3)])
        out.append(("tessuto", V, F, np.tile(col, (len(V), 1)), "tessuto"))
    return out


MATERIALI = {"pelo": (0.88, 0.0), "lucido": (0.15, 0.0), "corno": (0.45, 0.0), "crini": (0.6, 0.0), "corda": (0.9, 0.0),
             "cuoio": (0.55, 0.0), "legno": (0.8, 0.0), "ferro": (0.45, 1.0), "tessuto": (0.95, 0.0)}


def in_blender(A, bpy, griglia=True, nome="animale", gruppi=False, quad_facce=None, rng=None):
    """Porta pelle e parti in Blender: una radice vuota con le maglie figlie. Ritorna (radice, oggetti, misure della griglia)."""
    rng = rng or np.random.default_rng(A["seme"] + 99)
    V, F, G = A["V"], A["F"], A["G"]; info = {}
    if griglia:
        qf = quad_facce or A["R"]["griglia"]["quad_facce"].get(A["specie"], 16000)
        V, F, G, FL, info = griglia_gruppi(V, F, G, qf, bpy)
    else:
        F = F.tolist()
    C = np.array([GRUPPI.get(g, ("", (0.5, 0.5, 0.5)))[1] for g in G]) if gruppi else mantello(V, G, A["S"], A["P"], A["sp"], A["sc"], A["seme"], A["R"])
    radice = bpy.data.objects.new(nome, None); bpy.context.scene.collection.objects.link(radice)
    mats = {}
    def materiale(k):
        if k not in mats:
            m = bpy.data.materials.new(f"{nome}·{k}"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
            a = nt.nodes.new("ShaderNodeVertexColor"); a.layer_name = "Col"; nt.links.new(a.outputs["Color"], b.inputs["Base Color"])
            b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = MATERIALI.get(k, (0.7, 0))
            if k in ("pelo", "crini"):   # il pelo è opaco: poco riflesso, un velo di lucentezza radente (sheen) come nei manti veri
                if "Specular IOR Level" in b.inputs: b.inputs["Specular IOR Level"].default_value = 0.12
                if "Sheen Weight" in b.inputs: b.inputs["Sheen Weight"].default_value = 0.35; b.inputs["Sheen Roughness"].default_value = 0.6
            mats[k] = m
        return mats[k]
    def maglia(nm, V_, F_, C_, mat):
        me = bpy.data.meshes.new(nm); me.from_pydata(np.asarray(V_).tolist(), [], [list(map(int, x)) for x in F_]); me.update()
        ca = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
        c = np.clip(np.asarray(C_, float), 0, 1); c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)   # i colori delle regole sono sRGB
        ca.data.foreach_set("color", np.c_[c, np.ones(len(c))].ravel().astype(np.float32))
        me.materials.append(materiale(mat))
        try: me.shade_smooth()
        except AttributeError: pass
        o = bpy.data.objects.new(nm, me); bpy.context.scene.collection.objects.link(o); o.parent = radice; return o
    ogg = [maglia(f"{nome}·pelle", V, F, C, "pelo")]
    for i, (g, V_, F_, C_, mat) in enumerate(parti(A, rng) + finimenti(A, rng)):
        if gruppi: C_ = np.tile(GRUPPI.get(g, ("", (0.55, 0.55, 0.55)))[1] if g in GRUPPI else (0.55, 0.55, 0.55), (len(V_), 1))
        ogg.append(maglia(f"{nome}·{g}·{i}", V_, F_, C_, mat))
    A["_pelle"] = (V, F, G)
    return radice, ogg, info


def costruisci(specie, posizione=(0, 0, 0), rotazione=0.0, seme=1, scelte=None, contesto=None, griglia=False, gruppi=False):
    """Per le scene (campi, villaggio): crea l'animale nella scena Blender aperta e ritorna la lista degli oggetti
    (prima la radice). rotazione in gradi attorno a z; il muso guarda +x prima della rotazione."""
    import bpy
    R_ = json.load(open(REGOLE, encoding="utf-8"))
    if R_["specie"][specie].get("corpo") == "uccello":       # galline e oche: generatore degli uccelli, stessa chiamata
        import uccello
        return uccello.costruisci(specie, posizione, rotazione, seme, scelte, contesto, griglia, gruppi)
    A = genera(specie, seme, scelte, contesto, griglia)
    radice, ogg, info = in_blender(A, bpy, griglia=griglia, nome=f"{specie}-{seme}", gruppi=gruppi)
    radice.location = posizione; radice.rotation_euler = (0, 0, np.radians(rotazione))
    radice["registro"] = json.dumps(registro(A, info), ensure_ascii=False)
    return [radice] + ogg


def registro(A, info):
    P, sc = A["P"], A["sc"]; V = A.get("_pelle", (A["V"],))[0]
    ing = (np.asarray(V).max(0) - np.asarray(V).min(0)).tolist()
    return {"specie": A["specie"], "seme": A["seme"], "scelte": sc, "garrese_m": round(P["H"], 3),
            "misure_m": {k: round(float(v), 3) for k, v in P.items() if isinstance(v, (int, float)) and k in ("H", "tronco", "torace", "collo", "testa", "larg_torace", "larg_anca")},
            "griglia": info, "ingombro_m": [round(x, 3) for x in ing]}


def righe(A, sp):
    sc = A["sc"]; t = lambda k: str(sc.get(k, "")).replace("_", " ")
    tipo = sp["tipi"].get(sc.get("tipo"), {}).get("titolo", t("tipo"))
    r1 = f"{tipo} · {t('sesso_ruolo') or t('sesso')} · {t('eta')}"
    r2 = " · ".join(x for x in (t("mantello"), t("disegno") if sc.get("disegno") not in (None, "unito") else "", ("corna " + t("corna")) if sc.get("corna") else "",
                                ("vello " + t("vello")) if sc.get("vello") else "") if x)
    r3 = " · ".join(x for x in (t("posa"), t("condizione"), t("finimenti") if sc.get("finimenti") not in (None, "niente") else "", t("sporco") if sc.get("sporco") not in (None, "pulito") else "") if x)
    return [f"garrese {A['P']['H']:.2f} m", r1, r2, r3]


def main(specie_fissa=None, nome_file="animale"):
    import bpy
    SEME, OUT = int(sys.argv[1]), sys.argv[2]; os.makedirs(OUT, exist_ok=True)
    scelte = json.loads(os.environ.get("SCHEDE", "{}") or "{}")
    specie = specie_fissa or scelte.pop("specie", "bovino")
    scelte.pop("specie", None)
    contesto = {k: scelte.pop(k) for k in list(scelte) if k.startswith("V-")}
    gruppi = bool(os.environ.get("GRUPPI")) or scelte.pop("vista", None) == "gruppi"
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    A = genera(specie, SEME, scelte, contesto)
    radice, ogg, info = in_blender(A, bpy, griglia=os.environ.get("GRIGLIA", "1") != "0", nome=f"{specie} {SEME}", gruppi=gruppi)
    reg = registro(A, info); reg["righe_pezzo"] = righe(A, A["sp"])
    reg["regole"] = {"scelte": A["sc"], "contesto": contesto, "fonti_misure": A["sp"]["H"]["fonte"], "scheda": A["sp"]["scheda"]}
    reg["tempo_s"] = round(time.time() - t0, 1)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, nome_file + ".blend"))
    json.dump(reg, open(os.path.join(OUT, nome_file + ".json"), "w"), indent=1, ensure_ascii=False)
    print(f"{specie} seme {SEME}: {reg['righe_pezzo']} griglia {info} in {reg['tempo_s']} s")


if __name__ == "__main__":
    main()
