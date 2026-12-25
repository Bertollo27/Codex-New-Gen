# Porta della palizzata (G4 difese del villaggio, 25/12). Uso a sé:  python3 porta_palizzata.py SEME CARTELLA
#   SCHEDE='{"tipo":"porta_a_torre","battenti":"due_ante_di_tavoloni","fuori":"ponte_di_legno_sul_fosso"}' -> CARTELLA/porta_palizzata.blend + .json
# Scheda delle variabili: ricerca-reale/schede-variabili/porta_palizzata.json; numeri e aggancio con la palizzata in regole/porta_palizzata.json.
# Stessa fattura della palizzata (stesso legno, stesse trame, stessi pezzi scolpiti di forme/recinzione.py: pali con corteccia e
# taglio d'ascia, traverse spaccate, assi con chiodi, verghe); un tratto corto di palizzata ai due lati per leggerla al suo posto.
# Struttura minima: due stipiti grossi piantati e il varco fra loro; poi ante, chiusura, ciò che sta sopra (architrave, tettoia,
# camminamento, torre), fuori (ponte a cavalletti sul fosso o strada), dentro (posto di guardia, pezzo a sé), ferramenta.
# Danni dal reale (scheda, «segni_dal_reale»): piede marcio di pali e stipiti a filo del terreno/acqua; anta ceduta che striscia
# e lascia l'arco consumato in terra; tavole del ponte marce, rotte o mancanti (ispezioni dei ponti di legno FHWA, USDA); rattoppi chiari.
# Coordinate come la palizzata: la linea corre lungo x, fuori (fosso, nemico) è y<0, dentro y>0; il centro del varco a x=0, terreno z≈0.
import math, os, sys, json, subprocess
import numpy as np
from scipy.ndimage import gaussian_filter, zoom
QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
from porta import _variabile
import importlib.util as _iu
_spec = _iu.spec_from_file_location("forme_recinzione", os.path.join(QUI, "forme", "recinzione.py")); FR = _iu.module_from_spec(_spec); _spec.loader.exec_module(FR)
lin, smooth = FR.lin, FR.smooth

if __name__ == "__main__":
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    from schede import RegoleSchede, fattore_sposta
    from regole import RICERCA, CARTELLA_REGOLE
    PEZZO = "porta_palizzata"
    SEME, OUT = int(sys.argv[-2]), sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
    _sc = json.loads(os.environ.get("SCHEDE", "{}") or "{}")
    R = RegoleSchede(PEZZO, SEME, lusso=_sc.get("lusso"))
    SC = {**R._scelte, **{k: v for k, v in _sc.items() if k != "lusso"}}
    REG = json.load(open(os.path.join(CARTELLA_REGOLE, PEZZO + ".json"), encoding="utf-8"))
    PZ = json.load(open(os.path.join(CARTELLA_REGOLE, "palizzata.json"), encoding="utf-8"))["aggancio"]
    RC = json.load(open(os.path.join(CARTELLA_REGOLE, "recinzione.json"), encoding="utf-8"))
    sv = json.load(open(os.path.join(RICERCA, "schede-variabili", PEZZO + ".json"), encoding="utf-8"))
    SUP = json.load(open(FR.USURA, encoding="utf-8"))["materiali"]
    CM = sv.get("caso_medio", "")
    STATO = (R.usate.get("stato") or {}).get("id", "stato.usato").split(".")[-1]
    if "stato" in SC: STATO = str(SC["stato"]).split(".")[-1]
    contesto = {"V-LUS": R.scale.get("V-LUS"), "V-STA": STATO}
    rr = np.random.default_rng(SEME + 5)
    mat_ = lambda n: json.load(open(os.path.join(CARTELLA_REGOLE, "materiali", n + ".json"), encoding="utf-8"))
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
        if nome in SC: return SC[nome]
        fq = freq(sez, vid); ids = [k for k in fq if ammessi is None or k in ammessi] or list(fq)
        p = np.array([max(fq.get(k, 0.0), 1e-6) for k in ids]); return ids[int(R.caso(nome).choice(len(ids), p=p / p.sum()))]
    def misura(vid):
        m = next(x for x in sv["sezioni"]["misure"] if x["id"] == vid); lo, hi = m["campo"]
        return float(np.clip(R.caso("m_" + vid).normal(m["moda"], (hi - lo) / 5), lo, hi))

    # ================================================================ scelte (coerenze della scheda)
    tipo = estrai("tipo", "forma_base", "tipo")
    battenti = estrai("battenti", "struttura", "battenti")
    costr = estrai("costruzione_anta", "struttura", "costruzione_anta")
    aperta = estrai("aperta", "struttura", "aperta")
    chiusura = estrai("chiusura", "struttura", "chiusura")
    sopra = estrai("sopra", "sopra_addosso", "sopra")
    if tipo == "porta_con_tettoia": sopra = "tettoia"                         # la tettoia è il tipo stesso
    if tipo == "porta_a_torre": sopra = "torre"                               # sopra il varco c'è la torre
    if tipo == "varco_con_battenti" and sopra == "tettoia": sopra = "architrave_di_tronco"
    oggetti = estrai("oggetti", "sopra_addosso", "oggetti")
    fuori = estrai("fuori", "attorno", "fuori"); dentro = estrai("dentro", "attorno", "dentro")
    ferr = estrai("ferramenta", "materiali_finitura_decoro", "ferramenta")
    if battenti == "cancello_a_graticcio": ferr = "cardini_di_legno" if ferr == "cardini_di_legno" else "bandelle_di_ferro"
    legno = estrai("legno", "materiali_finitura_decoro", "legno")
    if battenti == "nessuno": aperta = "spalancata"; chiusura = "nessuna"
    if battenti == "cancello_a_graticcio" and chiusura == "sbarra_scorrevole": chiusura = "sbarra_trasversale"
    QW = {"nuovo": 0.0, "usato": 0.6, "vecchio": 1.0, "in_rovina": 1.0}.get(STATO, 0.6); VECCHIO = {"nuovo": 0.0, "usato": 0.4, "vecchio": 0.8, "in_rovina": 1.0}.get(STATO, 0.4)
    USURA = R.cursori.get("usura", 1.0)

    # ================================================================ misure (aggancio: palizzata e porta si leggono a vicenda)
    V_ = misura("larghezza_varco")
    if os.environ.get("LUCE"): V_ = float(os.environ["LUCE"])                 # dalla scena: la luce del varco della palizzata (palizzata.json luce_varco)
    HV = misura("altezza_varco"); DST = misura("stipite_diametro"); SPA = misura("anta_spessore")
    D_P = float(np.clip(rr.normal(PZ["palo"]["moda_diametro_m"], 0.03), *PZ["palo"]["diametro_m"]))
    H = float(np.clip(rr.normal(PZ["palo"]["moda_fuori_terra_m"], 0.25), *PZ["palo"]["fuori_terra_m"]))
    # dalla scena (palizzata.py): stesso palo e stessa altezza della palizzata accanto; le estrazioni sopra restano per non spostare i semi
    if os.environ.get("PALIZZATA_ALTA"): H = float(os.environ["PALIZZATA_ALTA"])
    if os.environ.get("PALO_D"): D_P = float(os.environ["PALO_D"])
    HV = min(HV, H - 0.25)
    PONTE = fuori in ("ponte_di_legno_sul_fosso", "ponte_con_tavole_levabili")
    FL = float(rr.uniform(*PZ["fossato"]["largo_m"])) if PONTE else 0.0; FP = float(rr.uniform(*PZ["fossato"]["profondo_m"])); FB = float(rr.uniform(*PZ["fossato"]["bordo_interno_dai_pali_m"]))
    if os.environ.get("FOSSO"):                                                 # dalla scena: il fossato vero della palizzata, il ponte ci cade sopra
        _fo = json.loads(os.environ["FOSSO"])
        FL = float(_fo.get("largo", FL)) if PONTE else FL; FP = float(_fo.get("profondo", FP)); FB = float(_fo.get("dai_pali", FB))
    XS = V_ / 2 + DST / 2                                                      # asse degli stipiti
    STUB = float(rr.uniform(2.2, 3.0))                                         # tratto di palizzata per lato
    if dentro == "posto_di_guardia": STUB = max(STUB, 4.2)                      # il posto di guardia sta addossato alla palizzata accanto al varco
    LT = float(rr.uniform(3.0, 3.6)) if tipo == "porta_a_torre" else 0.0       # profondità della torre lungo y
    DPT = float(rr.uniform(1.6, 2.2)) if sopra == "tettoia" else 0.0           # ritti interni della tettoia
    misure = {"luce_varco": round(V_, 3), "altezza_varco": round(HV, 3), "stipite_diametro": round(DST, 3), "anta_spessore": round(SPA, 3),
              "palo_palizzata": round(D_P, 3), "palizzata_alta": round(H, 2)}
    if PONTE: misure.update({"fosso_largo": round(FL, 2), "fosso_profondo": round(FP, 2), "fosso_dai_pali": round(FB, 2)})

    # ================================================================ terreno
    GX0, GX1 = -(XS + STUB + 1.2), XS + STUB + 1.2
    GY0 = -(FB + FL + 3.2) if PONTE else -4.0; GY1 = max(4.5, LT + 1.5, DPT + 2.0) + (3.0 if dentro == "posto_di_guardia" else 0)
    D = 0.05; xs_g = np.arange(GX0, GX1 + D / 2, D); ys_g = np.arange(GY0, GY1 + D / 2, D); Xg, Yg = np.meshgrid(xs_g, ys_g, indexing="ij"); sh = Xg.shape
    FASE = float(rr.uniform(0, 6))
    Zg = 0.05 * np.sin(Xg * 0.5 + FASE) + 0.04 * np.sin(Yg * 0.7 + FASE * 2)
    Zg = Zg + 0.12 * smooth(0.35, 0.0, np.abs(Yg)) * smooth(XS - 0.1, XS + 0.3, np.abs(Xg))          # rinterro al piede dei pali
    if PONTE:
        cy = -(FB + FL / 2); Zg = Zg - FP * np.clip(1 - (np.abs(Yg - cy) / (FL / 2)) ** 1.6, 0, 1)
    strada = smooth(V_ / 2 + 0.5, V_ / 2 - 0.2, np.abs(Xg))
    Zg = Zg - 0.05 * strada
    ruote = np.zeros(sh)
    for s_ in (-1, 1): ruote = np.maximum(ruote, smooth(0.16, 0.03, np.abs(Xg - s_ * float(rr.uniform(0.68, 0.78)))))   # carreggiate (carro largo 1,4-1,6 m)
    Zg = Zg - 0.04 * ruote * strada * (1 - (np.abs(Yg - (-(FB + FL / 2))) < FL / 2 + 0.6) * PONTE)
    SUB = 3; Xi, Yi = np.meshgrid(np.linspace(GX0, GX1, sh[0] * SUB), np.linspace(GY0, GY1, sh[1] * SUB), indexing="ij"); shi = Xi.shape
    def rum2(shp, cella, s):
        z = np.asarray(zoom(np.random.default_rng(s).normal(size=(shp[0] // cella + 3, shp[1] // cella + 3)), cella, order=3)[:shp[0], :shp[1]]); return z / (z.std() + 1e-9)
    n1 = rum2(shi, 24, SEME + 1); n2 = rum2(shi, 5, SEME + 2); n4 = rum2(shi, 2, SEME + 4)
    nudo = smooth(V_ / 2 + 0.7, V_ / 2 - 0.1, np.abs(Xi)) * smooth(-1.5, 0.8, n2 + 0.6 * n1 + 1.4)
    nudo = np.maximum(nudo, smooth(0.5, 0.1, np.abs(Yi)) * 0.6 * smooth(-0.8, 0.6, n2))
    if PONTE: fi = np.clip(1 - (np.abs(Yi + FB + FL / 2) / (FL / 2)) ** 1.6, 0, 1); nudo = np.maximum(nudo, smooth(0.2, 0.7, fi) * 0.8)
    ARCO = None
    erba_c, terra_c = np.array(RC["tinte"]["erba"]), np.array(RC["tinte"]["terra"])
    COLI = lin(erba_c)[None, None] * (1 + 0.14 * n1[..., None] + 0.1 * n2[..., None])
    TERRAI = lin(terra_c)[None, None] * (1 + 0.15 * n2[..., None] + 0.12 * n1[..., None]) * (1 - 0.35 * smooth(0.6, 1.8, -n2)[..., None])
    rti = sum(smooth(0.13, 0.03, np.abs(Xi - s_ * 0.73)) for s_ in (-1, 1)) * smooth(V_ / 2 + 0.3, V_ / 2 - 0.3, np.abs(Xi))
    TERRAI = TERRAI * (1 - 0.25 * rti[..., None])                              # i solchi delle ruote, più scuri e lisci
    COLI = COLI * (1 - nudo[..., None]) + TERRAI * nudo[..., None]
    if PONTE: COLI = COLI * (1 - 0.55 * smooth(0.5, 0.9, fi)[..., None]) + lin([0.2, 0.19, 0.14])[None, None] * (0.55 * smooth(0.5, 0.9, fi))[..., None]
    HI = 0.12 * n4 + 0.06 * n2 - 0.15 * rti

    # ================================================================ materiali e maglie (come la palizzata)
    NT = RC["trame"]["pixel"]
    LGJ = mat_({"quercia": "legno-quercia", "castagno": "legno-castagno", "pino_o_abete": "legno-abete"}[legno])
    CO = RC["cortecce"][{"quercia": "quercia", "castagno": "castagno", "pino_o_abete": "abete"}[legno]]
    grigio = FR.lab_srgb(*SUP["legno_aperto"]["V-STA"]["vecchio"]["verso"]["lab"])
    def ingr(c, q): c = np.asarray(c, float); return list(c * (1 - q) + np.array(grigio) * q)
    col_f = {"base": ingr(LGJ["colori"]["base"], QW), "scuro": ingr(LGJ["colori"]["vena"], QW), "chiaro": ingr(LGJ["colori"]["chiaro"], QW)}
    col_n = {"base": LGJ["colori"]["chiaro"], "scuro": LGJ["colori"]["base"], "chiaro": list(np.minimum(np.array(LGJ["colori"]["chiaro"]) * 1.12, 1))}
    MAT = {}
    def M(nome):
        if nome in MAT: return MAT[nome]
        s = SEME * 17 + len(MAT)
        if nome == "corteccia": c, h = FR.trama_corteccia(NT, s, {k: ingr(CO[k], QW * 0.35) for k in ("base", "scuro", "chiaro")}, solcata=CO["solcata"]); MAT[nome] = FR.materiale(nome, c, h, 0.9, 5, 1.0)
        elif nome == "fibra": c, h = FR.trama_fibra(NT, s, col_f, True); MAT[nome] = FR.materiale(nome, c, h, 0.85, 6, 1.0)
        elif nome == "fibra_nuova": c, h = FR.trama_fibra(NT, s, col_n, False); MAT[nome] = FR.materiale(nome, c, h, 0.75, 4, 0.8)
        elif nome == "tavola": c, h = FR.trama_fibra(NT, s, col_f, False); MAT[nome] = FR.materiale(nome, c, h, 0.8, 5, 0.9)
        elif nome == "testa": c, h = FR.trama_fibra(NT // 2, s, {k: list(np.array(v) * 0.85) for k, v in col_f.items()}, True); MAT[nome] = FR.materiale(nome, c, h, 0.9, 4, 0.8)
        elif nome == "verghe": c, h = FR.trama_corteccia(NT // 2, s, {k: ingr(RC["cortecce"]["nocciolo"][k], QW * 0.3) for k in ("base", "scuro", "chiaro")}, solcata=False); MAT[nome] = FR.materiale(nome, c, h, 0.8, 4, 0.8)
        elif nome == "corda": c, h = FR.trama_fibra(64, s, {"base": [0.62, 0.55, 0.42], "scuro": [0.42, 0.36, 0.27], "chiaro": [0.7, 0.64, 0.5]}, False); MAT[nome] = FR.materiale(nome, c, h, 0.95, 3, 0.6)
        else: MAT[nome] = FR.materiale_vertici(nome, {"ferro": 0.55, "pietra": 0.9, "acqua": 0.05}.get(nome, 0.8))
        return MAT[nome]
    MG = {}
    class _PerLati:                                                  # Maglia vuole facce tutte con lo stesso numero di lati: una per tipo
        def __init__(self, nome): self.nome = nome
        def aggiungi(self, V, F, C, U=None):
            F = np.asarray(F); k = (self.nome, F.shape[1] if F.ndim == 2 else 0)
            if k not in MG: MG[k] = FR.Maglia(self.nome if k[1] in (4, 0) else f"{self.nome}_{k[1]}")
            MG[k].aggiungi(V, F, C, U)
    def G(nome): return _PerLati(nome)
    def tinta(V, seme, nuovo=False, piede=None):
        f = FR.rumore3(V, 1.3, 4, seme); c = np.ones((len(V), 3)) * (0.92 + 0.1 * f)[:, None]
        z0 = piede if piede is not None else V[:, 2].min()
        bag = smooth(0.45, 0.0, V[:, 2] - z0) * (0.45 + 0.35 * VECCHIO); c = c * (1 - bag[:, None]) + np.array([0.42, 0.38, 0.33]) * bag[:, None]
        if not nuovo:
            li = smooth(0.55, 1.0, FR.rumore3(V, 4.5, 5, seme + 2)) * VECCHIO; c = c * (1 - 0.5 * li[:, None]) + np.array([1.35, 1.38, 1.25]) * 0.5 * li[:, None]
            mu = smooth(0.45, 1.0, FR.rumore3(V, 3.0, 4, seme + 3) + 0.9 * smooth(0.8, 0.0, V[:, 2] - z0)) * VECCHIO * 0.8
            c = c * (1 - 0.7 * mu[:, None]) + np.array([0.6, 0.76, 0.36]) * 0.7 * mu[:, None]
        return c
    def metti(V, F, U, info, ml, mt="testa", seme=0, nuovo=False, piede=None):
        C = tinta(V, seme, nuovo, piede); cap = info.get("cap")
        if cap is not None and mt:
            fc = cap[F].mean(1) > 0.5
            if fc.any(): G(mt).aggiungi(V, F[fc], C, U * 2.5); F = F[~fc]
        G(ml).aggiungi(V, F, C, U)
    SEG = {"pali_marci": 0, "anta_ceduta": False, "tavole_mancanti": 0, "tavole_rotte": 0, "rattoppi": 0}
    def zq(x, y):
        Zs_ = ZS
        fx = np.clip((np.asarray(x, float) - GX0) / D, 0, sh[0] - 1.001); fy = np.clip((np.asarray(y, float) - GY0) / D, 0, sh[1] - 1.001)
        i0, j0 = np.floor(fx).astype(int), np.floor(fy).astype(int); a, b = fx - i0, fy - j0
        return Zs_[i0, j0] * (1 - a) * (1 - b) + Zs_[i0 + 1, j0] * a * (1 - b) + Zs_[i0, j0 + 1] * (1 - a) * b + Zs_[i0 + 1, j0 + 1] * a * b
    ZS = gaussian_filter(Zg, 0.8)
    def palo(p, h, r, seme, punta=True, nuovo=False, marcio=0.0, spezzato=False, scort=False, infisso=0.5, inclina=(0, 0), cima=None):
        base = np.asarray(p, float) - np.array([0, 0, infisso]); top = np.asarray(cima, float) if cima is not None else np.asarray(p, float) + np.array([inclina[0] * h, inclina[1] * h, h])
        V, F, U, info = FR.palo_tondo(base, top, r, seme, lati=14 if r > 0.08 else 10, taglio=("spezzato" if spezzato else "ascia"),
                                      punta=(r * float(rr.uniform(2.4, 3.6)) if punta and not spezzato else None), piede_marcio=marcio, storto=0.012, tile=(0.35, 0.7))
        metti(V, F, U, info, ("fibra_nuova" if nuovo else "fibra") if scort else ("corteccia_nuova" if nuovo else "corteccia"), "fibra_nuova" if nuovo else "testa", seme, nuovo, piede=p[2])
        return top
    def trave(a, b, r, seme, nuovo=False, cortec=True):         # tronco squadrato o tondo messo orizzontale/obliquo
        V, F, U, info = FR.palo_tondo(np.asarray(a, float), np.asarray(b, float), r, seme, lati=10, taglio="segato", punta=None, storto=0.006, tile=(0.35, 0.7))
        metti(V, F, U, info, "corteccia" if cortec and not nuovo else ("fibra_nuova" if nuovo else "fibra"), "testa", seme, nuovo)
    def traversa(a, b, r, seme, nuovo=False):
        V, F, U, info = FR.traversa_spaccata(np.asarray(a, float), np.asarray(b, float), r, seme, lati=10, rotazione=rr.uniform(-0.5, 0.5) + math.pi / 2, cedimento=0.004)
        fd = info["dorso"][F].mean(1) > 0.6; fc = info["cap"][F].mean(1) > 0.5; C = tinta(V, seme, nuovo)
        G("corteccia").aggiungi(V, F[fd & ~fc], C, U); G("fibra_nuova" if nuovo else "fibra").aggiungi(V, F[~fd & ~fc], C * 1.04, U); G("testa").aggiungi(V, F[fc], C, U * 2)
    def asse(c0, lungo, largo, sp, seme, asse_, ldir, punta="piatta", nuovo=False, spacco=0.0, piede=None):
        V, F, U, info = FR.asse_legno(np.asarray(c0, float), lungo, largo, sp, seme, asse=asse_, larghezza_dir=ldir, punta=punta, passo=0.04, nl=3, ns=2, spacco=spacco)
        metti(V, F, U, info, "fibra_nuova" if nuovo else "tavola", "testa", seme, nuovo, piede=piede)
        return V, F
    def ferro_piatto(c0, lungo, largo, sp, seme, asse_, ldir, punta="lancia"):
        V, F, U, info = FR.asse_legno(np.asarray(c0, float), lungo, largo, sp, seme, asse=asse_, larghezza_dir=ldir, punta=punta, passo=0.03, nl=2, ns=1, storta=0.002)
        f = FR.rumore3(V, 9, 3, seme); C = lin([0.17, 0.15, 0.13]) * (0.9 + 0.2 * f)[:, None]
        ru = smooth(0.2, 0.9, FR.rumore3(V, 14, 4, seme + 1)) * (0.3 + 0.6 * VECCHIO); C = C * (1 - ru[:, None]) + lin([0.42, 0.22, 0.1]) * ru[:, None]   # ruggine a chiazze
        G("ferro").aggiungi(V, F, C)
    def chiodi(punti, normale, seme):
        for k, p in enumerate(punti):
            V, F = FR.chiodo(p, normale, r=0.009, seme=seme + k); G("ferro").aggiungi(V, F, lin([0.14, 0.12, 0.11]) * np.ones((len(V), 3)))
    def legatura(c, r, seme, asse_=(0, 0, 1), giri=3):
        A = np.asarray(asse_, float); A /= np.linalg.norm(A); u = np.cross(A, [0.3, 1, 0.1]); u /= np.linalg.norm(u); w = np.cross(A, u)
        t = np.linspace(0, giri * 2 * math.pi, 30 * giri)
        P = np.asarray(c)[None] + np.cos(t)[:, None] * u[None] * r[0] + np.sin(t)[:, None] * w[None] * r[1] + A[None] * (t / (2 * math.pi) * 0.024)[:, None]
        V, F, U, info = FR.verga(P, 0.008, 0.007, seme, lati=5); G("corda").aggiungi(V, F, np.ones((len(V), 3)), U)
    def anello(c, r, rt, asse_, seme, n=16):                      # anello di ferro (maglia di catena, campanella)
        A = np.asarray(asse_, float); A /= np.linalg.norm(A); u = np.cross(A, [0.31, 0.17, 1.0]); u /= np.linalg.norm(u); w = np.cross(A, u)
        t = np.linspace(0, 2 * math.pi, n + 1); P = np.asarray(c)[None] + (np.cos(t)[:, None] * u[None] + np.sin(t)[:, None] * w[None]) * r
        V, F, info = FR.tubo(P, np.full(len(P), rt), 6); G("ferro").aggiungi(V, F, lin([0.16, 0.14, 0.12]) * np.ones((len(V), 3)))

    # ================================================================ palizzata ai due lati (fattura di palizzata.py)
    mt = R.caso("marci")
    marcio_x = None
    if STATO in ("vecchio", "in_rovina") and mt.random() < 0.7 * USURA:
        marcio_x = float(rr.choice([-1, 1])) * (XS + DST / 2 + float(rr.uniform(0.6, STUB - 0.6)))   # un palo marcito al piede e piegato
    ACCANTO = os.environ.get("PALIZZATA_ACCANTO", "1") != "0"                  # 0 nella scena: la palizzata vera sta già accanto
    for s_ in ((-1, 1) if ACCANTO else ()):
        x = XS + DST / 2 + D_P * 0.55
        k = 0
        while x < XS + STUB:
            xx = s_ * x; p = np.array([xx, 0.0, float(zq(xx, 0))]); r = D_P / 2 * float(rr.uniform(0.85, 1.12))
            if marcio_x is not None and abs(xx - marcio_x) < D_P * 0.6:
                palo(p, H * float(rr.uniform(0.93, 1.03)), r, SEME * 3 + k * 7 + s_, marcio=0.85, inclina=(float(rr.normal(0, 0.04)), float(rr.uniform(-0.09, -0.05))))
                SEG["pali_marci"] += 1
            else:
                palo(p, H * float(rr.uniform(0.95, 1.04)), r, SEME * 3 + k * 7 + s_, marcio=0.35 * VECCHIO)
            x += 2 * r + float(rr.uniform(0.01, 0.025)); k += 1
        for zc in (0.5, H - 0.55):                                             # correnti dietro (dentro), legati con la corda
            a = np.array([s_ * (XS + DST / 2), D_P * 0.75, zc]); b = np.array([s_ * (XS + STUB + 0.1), D_P * 0.75, zc + float(rr.normal(0, 0.03))])
            a[2] += float(zq(a[0], 0)); b[2] += float(zq(b[0], 0)); traversa(a, b, 0.07, SEME * 9 + s_ * 3 + int(zc * 10))
            for xx in np.arange(XS + DST, XS + STUB, 0.9): legatura(np.array([s_ * xx, D_P * 0.6, zc + float(zq(s_ * xx, 0))]), (0.08, 0.06), SEME + int(xx * 13), asse_=(1, 0, 0), giri=2)

    # ================================================================ stipiti (o ritti della torre / tettoia)
    zst = H + (0.35 if sopra in ("architrave_di_tronco",) else 0.6)
    PIEDI = {}
    for s_ in (-1, 1):
        p = np.array([s_ * XS, 0.0, float(zq(s_ * XS, 0))])
        if tipo == "porta_a_torre": continue
        palo(p, zst, DST / 2, SEME * 4 + s_, punta=False, scort=True, marcio=0.3 * VECCHIO, infisso=0.9); PIEDI[s_] = p
    ZT = float(zq(0, 0))
    # ================================================================ sopra
    TORRE = {}
    if sopra == "architrave_di_tronco":
        za = ZT + HV + 0.08 + DST * 0.45
        trave([-XS - DST * 0.9, 0.0, za], [XS + DST * 0.9, 0.0, za + float(rr.normal(0, 0.02))], DST * 0.42, SEME * 5)
        for s_ in (-1, 1):                                                    # saette (contraffissi) dentro, inchiodate e legate
            a = np.array([s_ * XS, DST * 0.45, ZT + HV - 0.7]); b = np.array([s_ * (XS - 0.75), DST * 0.45, za - 0.1]); traversa(a, b, 0.055, SEME * 6 + s_)
            chiodi([a + np.array([0, 0.06, 0]), b + np.array([0, 0.06, 0])], (0, 1, 0), SEME * 7 + s_)
    elif sopra == "camminamento":
        za = ZT + HV + 0.08 + DST * 0.4; zw = ZT + H - float(rr.uniform(*PZ["camminamento"]["piano_sotto_la_punta_m"])); zw = max(zw, za + 0.25)
        LW = float(rr.uniform(*PZ["camminamento"]["largo_m"]))
        trave([-XS - DST * 0.9, 0.0, za], [XS + DST * 0.9, 0.0, za], DST * 0.4, SEME * 5)
        for s_ in (-1, 1):                                                    # ritti interni del ballatoio
            p = np.array([s_ * XS, LW + 0.1, float(zq(s_ * XS, LW + 0.1))]); palo(p, zw - p[2] - 0.02, 0.11, SEME * 8 + s_, punta=False, scort=True, infisso=0.6)
            trave([s_ * XS, -0.05, zw - 0.12], [s_ * XS, LW + 0.25, zw - 0.12], 0.09, SEME * 9 + s_, cortec=False)
        trave([-XS - 0.4, LW + 0.1, zw - 0.12], [XS + 0.4, LW + 0.1, zw - 0.12], 0.1, SEME * 10)
        ntav = int((2 * XS + 1.0) / 0.22)
        for k, x in enumerate(np.linspace(-XS - 0.45, XS + 0.45, ntav)):        # tavolato del ballatoio (assi lungo y)
            asse([x, -0.1, zw - 0.02], LW + 0.4, 0.2, 0.045, SEME * 11 + k, (0, 1, 0), (1, 0, 0))
        k = 0
        for x in np.arange(-XS - 0.3, XS + 0.31, D_P * 0.9):                   # parapetto: pali appuntiti sopra l'architrave fino all'altezza della palizzata
            p = np.array([x, -0.02, za + DST * 0.35]); palo(p, zw + float(rr.uniform(1.25, 1.45)) - p[2], D_P * 0.4, SEME * 12 + k, infisso=0.05); k += 1   # la testa della porta sale sopra la palizzata: il parapetto resta 1,3-1,45 m sopra il ballatoio
        trave([-XS - 0.4, -DST * 0.15 + D_P * 0.4, zw + 0.75], [XS + 0.4, -DST * 0.15 + D_P * 0.4, zw + 0.75], 0.06, SEME * 13)      # corrente del parapetto
        for k, f in enumerate(np.linspace(0, 1, 9)):                          # scala a pioli dentro
            pass
        xl = XS - 0.35; yl0, yl1 = LW + 1.6, LW + 0.15
        for s2 in (-0.22, 0.22):
            palo(np.array([xl + s2, yl0, float(zq(xl + s2, yl0))]), 0, 0.045, SEME * 14 + int(s2 * 10), punta=False, scort=True, infisso=0.02, cima=[xl + s2, yl1, zw + 0.6])
        nst = int((zw - ZT) / 0.3)
        for k in range(1, nst + 1):
            f = k / (nst + 0.6); y_ = yl0 + (yl1 - yl0) * f; z_ = float(zq(xl, yl0)) + (zw + 0.6 - float(zq(xl, yl0))) * f
            trave([xl - 0.26, y_, z_], [xl + 0.26, y_, z_], 0.025, SEME * 15 + k, cortec=False)
        misure["camminamento_quota"] = round(zw - ZT, 2)
    elif sopra == "tettoia":
        za = ZT + HV + 0.1 + DST * 0.35
        for s_ in (-1, 1):
            p = np.array([s_ * XS, DPT, float(zq(s_ * XS, DPT))]); palo(p, zst, DST * 0.4, SEME * 8 + s_, punta=False, scort=True, infisso=0.8)
            trave([s_ * XS, -0.45, za + 0.45], [s_ * XS, DPT + 0.45, za + 0.45], 0.12, SEME * 9 + s_, cortec=False)                 # dormienti lungo y
            for y_ in (0.0, DPT):
                traversa([s_ * XS, y_, za - 0.35], [s_ * XS, y_ + (0.6 if y_ == 0 else -0.6), za + 0.4], 0.05, SEME * 10 + s_ + int(y_ * 10))
        for y_ in (0.0, DPT): trave([-XS - 0.3, y_, za], [XS + 0.3, y_, za], DST * 0.36, SEME * 11 + int(y_ * 10))   # architravi
        # tetto a due falde col colmo lungo y (lungo il passaggio): puntoni, colmo, scandole a file
        PEN = math.radians(float(rr.uniform(38, 48))); half = XS + 0.55; hr = half * math.tan(PEN); zr = za + 0.55
        for k, y_ in enumerate(np.linspace(-0.45, DPT + 0.45, 5)):
            for s_ in (-1, 1): trave([s_ * half, y_, zr], [0, y_, zr + hr], 0.06, SEME * 12 + k * 2 + s_, cortec=False)
        trave([0, -0.55, zr + hr + 0.02], [0, DPT + 0.55, zr + hr + 0.02], 0.08, SEME * 13, cortec=False)
        Ls = 0.42; Ws = 0.14; rows = int(math.hypot(half, hr) / (Ls * 0.45)) + 1
        k = 0
        for s_ in (-1, 1):
            dirx = np.array([-s_ * math.cos(PEN), 0, math.sin(PEN)])               # in salita verso il colmo
            for i in range(rows):
                t0 = i * Ls * 0.45 - 0.08; base_ = np.array([s_ * (half + 0.08), 0, zr + 0.06]) + dirx * t0 + np.array([0, 0, 0.012 * (i % 2)])
                off = (i % 2) * Ws / 2
                for y_ in np.arange(-0.6 + off, DPT + 0.6, Ws + 0.004):
                    if rr.random() < 0.025 * VECCHIO * USURA: continue           # scandola persa
                    c0 = base_ + np.array([0, y_ + Ws / 2, 0]); asse(c0, Ls * float(rr.uniform(0.95, 1.05)), Ws * float(rr.uniform(0.85, 1.05)), 0.012, SEME * 20 + k, dirx + np.array([0, 0, 0.0]), (0, 1, 0), punta="smussata"); k += 1
        misure["tettoia_profonda"] = round(DPT, 2)
    elif sopra == "torre":
        HTW = misura("torre_alta"); zf = ZT + H + float(rr.uniform(0.4, 1.0))                         # piano di guardia sopra le punte
        RT = DST * 0.55; y0t, y1t = -0.15, LT - 0.15
        ang = [(s_, y_) for s_ in (-1, 1) for y_ in (y0t, y1t)]
        for (s_, y_) in ang:
            p = np.array([s_ * XS, y_, float(zq(s_ * XS, y_))]); palo(p, zf + 2.35 - p[2], RT, SEME * 8 + s_ * 3 + int(y_), punta=False, scort=True, marcio=0.3 * VECCHIO, infisso=1.0)
        za = ZT + HV + 0.1 + RT * 0.8
        for y_ in (y0t, y1t): trave([-XS - 0.35, y_, za], [XS + 0.35, y_, za], RT * 0.85, SEME * 9 + int(y_ * 10))                 # architravi sopra il passaggio
        for s_ in (-1, 1):                                                    # fianchi: traverse orizzontali e croci di sant'Andrea
            for z_ in (za, zf - 0.15): trave([s_ * XS, y0t - 0.3, z_], [s_ * XS, y1t + 0.3, z_], 0.13, SEME * 10 + s_ + int(z_ * 10), cortec=False)
            traversa([s_ * (XS + 0.05), y0t + 0.1, za + 0.15], [s_ * (XS + 0.05), y1t - 0.1, zf - 0.3], 0.07, SEME * 11 + s_)
            traversa([s_ * (XS + 0.05), y1t - 0.1, za + 0.15], [s_ * (XS + 0.05), y0t + 0.1, zf - 0.3], 0.07, SEME * 12 + s_)
            for y_ in (y0t, y1t): traversa([s_ * XS, y_, ZT + 0.9], [s_ * (XS - 0.6), y_, za - 0.05], 0.06, SEME * 13 + s_ + int(y_ * 7))   # saette nel passaggio
        SB = float(rr.uniform(0.25, 0.4))                                     # sbalzo del piano di guardia (Amorbach, Kanzach)
        for k, y_ in enumerate(np.linspace(y0t - SB, y1t + SB, 4)): trave([-XS - SB - 0.1, y_, zf - 0.07], [XS + SB + 0.1, y_, zf - 0.07], 0.11, SEME * 14 + k, cortec=False)
        ntav = int((y1t - y0t + 2 * SB + 0.2) / 0.22)
        for k, y_ in enumerate(np.linspace(y0t - SB - 0.05, y1t + SB + 0.05, ntav)):
            asse([-XS - SB - 0.15, y_, zf + 0.02], 2 * (XS + SB + 0.15), 0.21, 0.045, SEME * 15 + k, (1, 0, 0), (0, 1, 0))
        k = 0                                                                 # parapetto di tavole verticali sullo sbalzo, con le feritoie
        for (lato, a0, a1, fisso, dirn) in (("f", -XS - SB, XS + SB, y0t - SB, (0, -1, 0)), ("d", -XS - SB, XS + SB, y1t + SB, (0, 1, 0)), ("s", y0t - SB, y1t + SB, -XS - SB, (-1, 0, 0)), ("x", y0t - SB, y1t + SB, XS + SB, (1, 0, 0))):
            nn = int((a1 - a0) / 0.2) + 1
            for j, a in enumerate(np.linspace(a0, a1, nn)):
                if lato in ("f", "s", "x") and j % 6 == 3: continue           # feritoia: una tavola sì e una no lasciata fuori
                c0 = [a, fisso, zf + 0.06] if lato in ("f", "d") else [fisso, a, zf + 0.06]
                ld = (1, 0, 0) if lato in ("f", "d") else (0, 1, 0)
                asse(c0, 1.25 * float(rr.uniform(0.98, 1.02)), 0.19, 0.035, SEME * 16 + k, (0, 0, 1), ld, punta="piatta"); k += 1
            if lato in ("f", "d"): trave([a0, fisso - dirn[1] * 0.05, zf + 1.05], [a1, fisso - dirn[1] * 0.05, zf + 1.05], 0.05, SEME * 17 + k, cortec=False)
            else: trave([fisso - dirn[0] * 0.05, a0, zf + 1.05], [fisso - dirn[0] * 0.05, a1, zf + 1.05], 0.05, SEME * 17 + k, cortec=False)
        xl = XS - 0.4; yl0 = y1t + 1.5                                       # scala a pioli che sale da dentro a una botola
        for s2 in (-0.22, 0.22):
            palo(np.array([xl + s2, yl0, float(zq(xl + s2, yl0))]), 0, 0.045, SEME * 18 + int(s2 * 10), punta=False, scort=True, infisso=0.02, cima=[xl + s2, y1t - 0.4, zf + 0.5])
        nst = int((zf - ZT) / 0.3)
        for k in range(1, nst + 1):
            f = k / (nst + 0.7); y_ = yl0 + (y1t - 0.4 - yl0) * f; z_ = float(zq(xl, yl0)) + (zf + 0.5 - float(zq(xl, yl0))) * f
            trave([xl - 0.26, y_, z_], [xl + 0.26, y_, z_], 0.025, SEME * 19 + k, cortec=False)
        TORRE = {"zf": zf, "y0": y0t, "y1": y1t, "sbalzo": SB, "gronda": zf + 2.35, "lato_x": 2 * XS, "lato_y": LT}
        misure.update({"torre_piano": round(zf - ZT, 2), "torre_gronda": round(zf + 2.35 - ZT, 2), "torre_profonda": round(LT, 2)})

    # ================================================================ ante
    PERNO_Y = DST * 0.32                                                      # cardini sulla faccia dentro degli stipiti: le ante si aprono verso dentro
    ANG = {"chiusa": 0.0, "socchiusa": float(rr.uniform(0.25, 0.6)), "spalancata": float(rr.uniform(1.35, 1.65))}.get(aperta, 0.0)
    WL = V_ / 2 - 0.015; HL = HV - 0.06; z_anta = 0.05
    ceduta = battenti not in ("nessuno",) and STATO in ("vecchio", "in_rovina", "usato") and R.caso("ceduta").random() < (0.5 if STATO != "usato" else 0.18) * USURA
    def costruisci_anta(s_, ang, cala, portello=False):
        """Anta di sinistra (s_=-1) o di destra (+1): costruita in locale (u dal cardine verso il centro, w spessore, z in su), poi
        ruotata sul cardine. «cala» = angolo di cui l'anta ceduta scende dal lato libero (ruota attorno al cardine alto)."""
        hx = s_ * (XS - DST / 2 + 0.012)                                     # x del cardine
        z0 = ZT + z_anta
        def posa(P):
            P = np.asarray(P, float).copy(); u, w, z = P[:, 0], P[:, 1], P[:, 2]
            zc = z - HL; uu = u * math.cos(cala) + zc * math.sin(cala); zz = -u * math.sin(cala) + zc * math.cos(cala) + HL     # cede attorno al cardine alto
            a = ang; x_ = hx - s_ * (uu * math.cos(a)); y_ = PERNO_Y + uu * math.sin(a) + w
            return np.stack([x_, y_, z0 + zz], -1)
        def A(c, lungo, largo, sp, seme, asse_, ldir, punta="piatta", nuovo=False):
            V, F, U, info = FR.asse_legno(np.asarray(c, float), lungo, largo, sp, seme, asse=asse_, larghezza_dir=ldir, punta=punta, passo=0.04, nl=3, ns=2, spacco=0.08 * VECCHIO)
            V = posa(V); metti(V, F, U, info, "fibra_nuova" if nuovo else "tavola", "testa", seme, nuovo, piede=ZT)
        def FE(c, lungo, largo, sp, seme, asse_, ldir, punta="lancia"):
            V, F, U, info = FR.asse_legno(np.asarray(c, float), lungo, largo, sp, seme, asse=asse_, larghezza_dir=ldir, punta=punta, passo=0.03, nl=2, ns=1, storta=0.002)
            V = posa(V); f = FR.rumore3(V, 9, 3, seme); C = lin([0.17, 0.15, 0.13]) * (0.9 + 0.2 * f)[:, None]
            ru = smooth(0.2, 0.9, FR.rumore3(V, 14, 4, seme + 1)) * (0.3 + 0.6 * VECCHIO); G("ferro").aggiungi(V, F, C * (1 - ru[:, None]) + lin([0.42, 0.22, 0.1]) * ru[:, None])
        def CH(punti, n_, seme):
            for k, p in enumerate(punti):
                V, F = FR.chiodo(p, n_, r=0.009, seme=seme + k); V = posa(V); G("ferro").aggiungi(V, F, lin([0.14, 0.12, 0.11]) * np.ones((len(V), 3)))
        sd = SEME * 30 + (s_ + 1) * 500
        if battenti == "cancello_a_graticcio":
            rP = 0.045
            for (a, b) in (((0.02, 0, 0), (0.02, 0, HL)), ((WL - 0.02, 0, 0), (WL - 0.02, 0, HL * 0.92)), ((0, 0, 0.12), (WL, 0, 0.12)), ((0, 0, HL - 0.1), (WL, 0, HL * 0.92 - 0.06)), ((0.04, 0, 0.15), (WL - 0.05, 0, HL * 0.9 - 0.1))):
                V, F, U, info = FR.palo_tondo(np.array(a, float), np.array(b, float), rP, sd + int(a[0] * 100 + a[2] * 10), lati=8, taglio="segato", storto=0.01, tile=(0.3, 0.6))
                metti(posa(V), F, U, info, "corteccia", "testa", sd, piede=ZT)
            pal_u = np.linspace(0.1, WL - 0.1, max(4, int(WL / 0.26)))
            for j, u0 in enumerate(pal_u):
                V, F, U, info = FR.palo_tondo(np.array([u0, 0, 0.08]), np.array([u0, 0, HL * (1 - 0.08 * u0 / WL) - 0.05]), 0.022, sd + 40 + j, lati=6, taglio="ascia", storto=0.01, tile=(0.2, 0.5))
                metti(posa(V), F, U, info, "corteccia", "testa", sd + j, piede=ZT)
            for i, zv in enumerate(np.arange(0.2, HL * 0.86, 0.06)):              # verghe intrecciate su e giù fra i paletti
                uu = np.linspace(0.06, WL - 0.06, 60); fase = (i % 2) * math.pi
                ww = 0.028 * np.sin((uu - pal_u[0]) / (pal_u[1] - pal_u[0]) * math.pi + fase)
                V, F, U, info = FR.verga(np.stack([uu, ww, np.full_like(uu, zv) + 0.01 * np.sin(uu * 3 + i)], -1), 0.012, 0.008, sd + 100 + i, lati=5)
                G("verghe").aggiungi(posa(V), F, tinta(posa(V), sd + i), U)
            return
        # tavoloni verticali, faccia fuori a w = -SPA (verso y<0 quando chiusa)
        nt = max(3, int(round(WL / float(rr.uniform(0.22, 0.3))))); wt = WL / nt
        PORT = (0.25, 0.25 + float(rr.uniform(0.65, 0.8)), 1.75) if portello else None       # u0, u1, altezza del portello
        for j in range(nt):
            u0 = j * wt + 0.004; nuovo = (j == nt - 1 and STATO != "nuovo" and R.caso("ratt_anta").random() < 0.25 * USURA)
            SEG["rattoppi"] += int(nuovo)
            if PORT and u0 + wt > PORT[0] and u0 < PORT[1]:
                A([u0 + wt / 2 - 0.004, -SPA / 2, PORT[2] + 0.01], HL - PORT[2] - 0.01, wt - 0.008, SPA, sd + j, (0, 0, 1), (1, 0, 0), nuovo=nuovo)   # sopra il portello
                A([u0 + wt / 2 - 0.004, -SPA / 2 + 0.006, 0.04], PORT[2] - 0.07, wt - 0.008, SPA * 0.9, sd + j + 50, (0, 0, 1), (1, 0, 0))   # il portello, staccato da una fessura
            else:
                A([u0 + wt / 2 - 0.004, -SPA / 2, 0.0], HL * float(rr.uniform(0.985, 1.0)), wt - 0.008, SPA, sd + j, (0, 0, 1), (1, 0, 0), nuovo=nuovo, punta=("spezzata" if VECCHIO > 0.7 and rr.random() < 0.3 else "piatta"))
        zt_ = [0.22, HL / 2, HL - 0.25]
        if costr == "traverse_doppie":                                        # secondo ordine di tavole orizzontali dentro
            nh = int(HL / 0.25)
            for i in range(nh): A([0.02, 0.006 + SPA * 0.4, i * HL / nh + HL / nh / 2], WL - 0.04, HL / nh - 0.008, SPA * 0.8, sd + 200 + i, (1, 0, 0), (0, 0, 1))
            CH([[j * wt + wt / 2, -SPA - 0.002, i * HL / nh + HL / nh / 2] for j in range(nt) for i in range(nh)], (0, -1, 0), sd + 300)
        else:
            for i, zz in enumerate(zt_): A([0.04, 0.006 + 0.025, zz], WL - 0.08, 0.15, 0.05, sd + 200 + i, (1, 0, 0), (0, 0, 1))
            if costr == "traverse_e_saetta":                                  # saetta: dal basso al cardine verso l'alto al lato libero
                for (za_, zb_) in ((zt_[0], zt_[1]), (zt_[1], zt_[2])):
                    a = np.array([0.1, 0.031, za_ + 0.08]); b = np.array([WL - 0.12, 0.031, zb_ - 0.08]); d = b - a
                    A(list(a), float(np.linalg.norm(d)), 0.13, 0.045, sd + 220 + int(za_ * 10), tuple(d / np.linalg.norm(d)), (0, 0, 1) if False else tuple(np.cross(d / np.linalg.norm(d), (0, 1, 0))))
            else:                                                             # telaio con la croce di sant'Andrea
                for (a, b) in (((0.1, zt_[0] + 0.08), (WL - 0.12, zt_[2] - 0.08)), ((WL - 0.12, zt_[0] + 0.08), (0.1, zt_[2] - 0.08))):
                    a = np.array([a[0], 0.031, a[1]]); b = np.array([b[0], 0.031, b[1]]); d = b - a
                    A(list(a), float(np.linalg.norm(d)), 0.12, 0.04, sd + 240 + int(a[0] * 10), tuple(d / np.linalg.norm(d)), tuple(np.cross(d / np.linalg.norm(d), (0, 1, 0))))
                for uu in (0.03, WL - 0.07): A([uu, 0.031, zt_[0]], zt_[2] - zt_[0], 0.1, 0.045, sd + 260 + int(uu * 10), (0, 0, 1), (1, 0, 0))
            CH([[j * wt + wt / 2 + dd, -SPA - 0.002, zz + dz] for j in range(nt) for zz in zt_ for (dd, dz) in ((-wt * 0.22, 0.035), (wt * 0.22, -0.035))], (0, -1, 0), sd + 300)
        if ferr == "bandelle_di_ferro":                                       # bandelle forgiate sulla faccia fuori, a punta di lancia, coi chiodi
            for i, zz in enumerate((zt_[0], zt_[2])):
                FE([-0.05, -SPA - 0.004, zz], WL * float(rr.uniform(0.62, 0.78)), 0.055, 0.008, sd + 400 + i, (1, 0, 0), (0, 0, 1), punta="lancia")
                CH([[u_, -SPA - 0.012, zz] for u_ in np.arange(0.12, WL * 0.62, 0.17)], (0, -1, 0), sd + 420 + i * 20)
        else:                                                                 # cardine di legno: montante tondo col perno nella pietra e nel collare
            V, F, U, info = FR.palo_tondo(np.array([-0.035, -SPA / 2, -0.04]), np.array([-0.035, -SPA / 2, HL + 0.1]), 0.05, sd + 450, lati=10, taglio="segato", storto=0.004, tile=(0.3, 0.6))
            metti(posa(V), F, U, info, "fibra", "testa", sd + 450, piede=ZT)
        if PORT:                                                              # portello: due bandelline e la maniglia ad anello
            for i, zz in enumerate((0.3, PORT[2] - 0.3)): FE([PORT[0] - 0.02, -SPA - 0.008, zz], (PORT[1] - PORT[0]) * 0.6, 0.04, 0.006, sd + 470 + i, (1, 0, 0), (0, 0, 1))
            pa = posa(np.array([[PORT[1] - 0.12, -SPA - 0.03, 1.0]]))[0]; anello(pa, 0.045, 0.007, (math.sin(ang) * -s_ * 0 + 0, -1, 0), sd + 480)
        return posa
    POSE = {}
    if battenti != "nessuno":
        for s_ in (-1, 1):
            cala = float(rr.uniform(0.025, 0.055)) if (ceduta and s_ == 1) else 0.0
            a_ = ANG * (float(rr.uniform(0.75, 1.0)) if s_ == -1 else 1.0) if aperta != "socchiusa" else (ANG if s_ == 1 else 0.0)
            if cala and aperta == "chiusa": a_ = 0.0
            POSE[s_] = (costruisci_anta(s_, a_, cala, portello=(battenti == "anta_con_portello" and s_ == 1)), a_)
            if battenti == "cancello_a_graticcio" or ferr == "bandelle_di_ferro":     # cardini (perni) piantati nello stipite
                for zz in (0.22, HL - 0.25):
                    p0 = np.array([s_ * (XS - DST / 2 - 0.0), PERNO_Y, ZT + z_anta + zz]); anello(p0 + np.array([0, 0, 0.02]), 0.028, 0.009, (0, 0, 1), SEME + int(zz * 10) + s_)
                    trave(p0 + np.array([s_ * 0.12, 0, 0]), p0 + np.array([-s_ * 0.01, 0, 0]), 0.016, SEME + 70 + int(zz * 10) + s_, cortec=False)
            else:                                                             # pietra del perno e collare in alto
                cx = s_ * (XS - DST / 2 + 0.012) - s_ * 0.035 * math.cos(a_); cyy = PERNO_Y - SPA / 2
                V, F, _ = FR.blocco((0.32, 0.3, 0.16), 2, SEME + 80 + s_, spigolo=0.35, rumore=0.08, fratture=2); V = V + np.array([cx, cyy, ZT - 0.04])
                G("pietra").aggiungi(V, F, lin([0.5, 0.48, 0.44]) * np.ones((len(V), 3)))
                trave([s_ * (XS + 0.1), cyy, ZT + HL + 0.12], [s_ * (XS - DST / 2 - 0.2), cyy, ZT + HL + 0.12], 0.06, SEME + 82 + s_, cortec=False)
        if ceduta:
            SEG["anta_ceduta"] = True
            a_ = POSE[1][1]; ARCO = (XS - DST / 2, PERNO_Y, WL, a_)                 # arco consumato nella terra dove l'anta striscia
    # ================================================================ chiusura
    zb = ZT + z_anta + HL * 0.48
    if chiusura == "sbarra_trasversale":
        for s_ in (-1, 1):                                                    # staffe di legno inchiodate agli stipiti
            c0 = np.array([s_ * (XS - DST * 0.1), PERNO_Y + 0.2, zb]); asse(c0 - np.array([0, 0, 0.16]), 0.32, 0.1, 0.12, SEME + 90 + s_, (0, 0, 1), (1, 0, 0))
        if aperta == "chiusa" and battenti != "nessuno":
            trave([-XS - DST * 0.2, PERNO_Y + 0.13, zb + 0.08], [XS + DST * 0.2, PERNO_Y + 0.13, zb + 0.08], 0.075, SEME + 92, cortec=False)
        else:                                                                 # sbarra appoggiata allo stipite, dentro
            s2 = float(rr.choice([-1, 1])); trave([s2 * (XS + 0.25), PERNO_Y + 0.75, ZT + 0.02], [s2 * (XS - 0.05), PERNO_Y + 0.28, ZT + 2.3], 0.075, SEME + 92, cortec=False)
    elif chiusura == "sbarra_scorrevole":
        for s_ in (-1, 1):
            for dy in (0.0,):
                c0 = np.array([s_ * (XS + 0.3), PERNO_Y + 0.25, zb - 0.12]); asse(c0, 0.26, 0.42, 0.16, SEME + 94 + s_, (0, 0, 1), (1, 0, 0))   # blocchi forati in cui passa la sbarra
        x0 = -XS + 0.05 if aperta == "chiusa" else XS + 0.1; L_ = 2 * XS + 0.6
        trave([x0 - (0.3 if aperta == "chiusa" else 0), PERNO_Y + 0.25, zb + 0.01], [x0 + (L_ if aperta == "chiusa" else 2.6), PERNO_Y + 0.25, zb + 0.01], 0.07, SEME + 96, cortec=False)
    elif chiusura == "catena" and battenti not in ("nessuno", "cancello_a_graticcio") or (chiusura == "catena" and battenti == "cancello_a_graticcio"):
        if aperta == "chiusa":
            pts = [np.array([-0.18, PERNO_Y + 0.07, zb]), np.array([0.18, PERNO_Y + 0.07, zb])]
            for k, t in enumerate(np.linspace(0, 1, 9)):
                p = pts[0] + (pts[1] - pts[0]) * t + np.array([0, 0.02, -0.06 * math.sin(math.pi * t)]); anello(p, 0.028, 0.006, (0, 0, 1) if k % 2 else (1, 0, 0), SEME + 100 + k, n=12)
            V, F, _ = FR.blocco((0.07, 0.03, 0.08), 2, SEME + 120, spigolo=0.3, rumore=0.03, fratture=0); G("ferro").aggiungi(V + np.array([0, PERNO_Y + 0.1, zb - 0.1]), F, lin([0.2, 0.17, 0.12]) * np.ones((len(V), 3)))   # lucchetto
        else:
            ps = POSE[1][0] if 1 in POSE else None
            if ps is not None:
                p0 = ps(np.array([[WL - 0.15, 0.08, HL * 0.48]]))[0]
                for k in range(7): anello(p0 + np.array([0, 0, -k * 0.05]), 0.028, 0.006, (0, 0, 1) if k % 2 else (1, 0, 0), SEME + 100 + k, n=12)
    # ================================================================ fuori: ponte a cavalletti sul fosso
    if PONTE:
        WP = misura("ponte_largo"); CP = misura("ponte_campata"); TW_ = misura("tavola_ponte_larga")
        ya, yb = -0.25, -(FB + FL + 0.6)                                        # dal varco al bordo di fuori
        zd = ZT + 0.02                                                          # il piano del ponte a raso col varco
        nc = max(2, int(round((ya - yb) / CP))); ys_b = np.linspace(ya, yb, nc + 1)
        for i, y_ in enumerate(ys_b[1:-1]):                                    # cavalletti: due-tre pali, il cappello, le croci
            npal = 3 if WP > 2.8 else 2
            for j, x_ in enumerate(np.linspace(-WP / 2 + 0.25, WP / 2 - 0.25, npal)):
                zfondo = float(zq(x_, y_)); palo(np.array([x_, y_, zfondo]), zd - zfondo - 0.28, 0.12, SEME * 40 + i * 5 + j, punta=False, marcio=0.6 * VECCHIO, infisso=0.6)
            trave([-WP / 2 - 0.15, y_, zd - 0.24], [WP / 2 + 0.15, y_, zd - 0.24], 0.13, SEME * 41 + i, cortec=False)
            zf_ = float(zq(0, y_))
            traversa([-WP / 2 + 0.25, y_ + 0.08, zf_ + 0.15], [WP / 2 - 0.25, y_ + 0.08, zd - 0.4], 0.06, SEME * 42 + i)
            traversa([WP / 2 - 0.25, y_ + 0.08, zf_ + 0.15], [-WP / 2 + 0.25, y_ + 0.08, zd - 0.4], 0.06, SEME * 43 + i)
        for i, y_ in enumerate((ys_b[0], ys_b[-1])):                            # spalle: soglia di tronco a terra
            trave([-WP / 2 - 0.2, y_, float(zq(0, y_)) - 0.06], [WP / 2 + 0.2, y_, float(zq(0, y_)) - 0.06], 0.15, SEME * 44 + i)
        for j, x_ in enumerate(np.linspace(-WP / 2 + 0.3, WP / 2 - 0.3, 3)):    # travi di tronco lungo y
            trave([x_, ya + 0.1, zd - 0.12], [x_, yb - 0.1, zd - 0.12], 0.13, SEME * 45 + j)
        LEV = fuori == "ponte_con_tavole_levabili"; ylev = ys_b[1] if LEV else None
        y_ = ya; k = 0
        buchi = R.caso("buchi_ponte")
        while y_ > yb:
            w_ = TW_ * float(rr.uniform(0.85, 1.15)); yc = y_ - w_ / 2
            lev = LEV and yc > ylev
            r_ = buchi.random()
            manca = (not lev) and STATO in ("vecchio", "in_rovina") and r_ < 0.06 * USURA * (2 if STATO == "in_rovina" else 1)
            rotta = (not lev) and not manca and STATO != "nuovo" and r_ < 0.06 + 0.08 * VECCHIO * USURA
            nuova = (not lev) and not manca and not rotta and STATO != "nuovo" and r_ > 1 - 0.07 * USURA
            if manca: SEG["tavole_mancanti"] += 1
            elif rotta:                                                         # tavola spezzata: due pezzi che calano verso il centro
                SEG["tavole_rotte"] += 1; xr = float(rr.uniform(-0.4, 0.4))
                for s2 in (-1, 1):
                    L2 = (WP / 2 + 0.05) - s2 * xr if s2 > 0 else (WP / 2 + 0.05) + xr
                    x_from = s2 * (WP / 2 + 0.05); d = np.array([-s2, 0, -0.06]); d /= np.linalg.norm(d)
                    asse([x_from, yc, zd + 0.0], L2 - 0.01, w_ - 0.012, 0.05, SEME * 46 + k + s2, tuple(d), (0, 1, 0), punta="spezzata")
            else:
                dz = float(rr.normal(0, 0.006)) + (0.012 if lev else 0)
                asse([-WP / 2 - (0.1 if lev else 0.05) + float(rr.normal(0, 0.03)), yc, zd + dz], WP + 0.1, w_ - 0.012, 0.055 if not lev else 0.08, SEME * 46 + k, (1, 0, 0), (0, 1, 0), nuovo=nuova, spacco=0.15 * VECCHIO)
                if not lev: chiodi([[x_, yc + s3 * w_ * 0.22, zd + 0.06] for x_ in np.linspace(-WP / 2 + 0.3, WP / 2 - 0.3, 3) for s3 in (-1, 1)], (0, 0, 1), SEME * 47 + k)
                SEG["rattoppi"] += int(nuova)
            y_ -= w_ + float(rr.uniform(0.008, 0.03)); k += 1
        if LEV:                                                                # anelli di ferro sui tavoloni sciolti per sollevarli
            for x_ in (-WP / 2 + 0.25, WP / 2 - 0.25): anello([x_, (ya + ylev) / 2, zd + 0.1], 0.04, 0.008, (0, 1, 0), SEME + 130 + int(x_ * 10))
        lati = [-1, 1] if rr.random() < 0.6 else [float(rr.choice([-1, 1]))]   # parapetto: ritti sui cavalletti e corrimano
        for s_ in lati:
            for i, y_ in enumerate(ys_b):
                x_ = s_ * (WP / 2 + 0.05); palo(np.array([x_, y_, zd - 0.24]), 1.05, 0.06, SEME * 48 + i + int(s_ * 10), punta=False, infisso=0.0)
            trave([s_ * (WP / 2 + 0.07), ys_b[0], zd + 0.95], [s_ * (WP / 2 + 0.07), ys_b[-1], zd + 0.95 + float(rr.normal(0, 0.03))], 0.05, SEME * 49 + int(s_ * 10))
        misure.update({"ponte_largo": round(WP, 2), "ponte_campate": int(nc), "ponte_lungo": round(ya - yb, 2)})
        # acqua ferma nel fondo del fosso
        xs_ = np.arange(GX0, GX1 + 0.1, 0.25); Vw = []
        for x in xs_:
            y0 = -FB - FL / 2; zw = float(zq(x, y0)) + FP * 0.25
            for s_ in (-1, 1): Vw.append([x, y0 + s_ * FL * 0.22, zw])
        Vw = np.array(Vw); G("acqua").aggiungi(Vw, FR.griglia_facce(len(xs_), 2, chiuso=False), lin([0.1, 0.12, 0.09]) * np.ones((len(Vw), 3)))
    # ================================================================ oggetti
    if oggetti in ("lanterna_appesa", "lanterna_e_secchio"):
        s_ = float(rr.choice([-1, 1])); hk = np.array([s_ * (XS + DST * 0.1), PERNO_Y + DST * 0.4, ZT + 2.15])
        trave(hk, hk + np.array([0, 0.22, 0]), 0.012, SEME + 140, cortec=False); anello(hk + np.array([0, 0.2, -0.04]), 0.03, 0.005, (1, 0, 0), SEME + 141)
        c = hk + np.array([0, 0.2, -0.25])
        V, F, U, info = FR.palo_tondo(c - np.array([0, 0, 0.1]), c + np.array([0, 0, 0.1]), 0.07, SEME + 142, lati=6, taglio="segato", storto=0, tile=(0.2, 0.2))
        G("corno").aggiungi(V, F, lin([0.85, 0.7, 0.42]) * np.ones((len(V), 3)))                            # lanterna di corno: lastrine di corno sottile
        for z_ in (-0.11, 0.11):
            V, F, U, info = FR.palo_tondo(c + np.array([0, 0, z_ - 0.012]), c + np.array([0, 0, z_ + 0.012]), 0.078, SEME + 143, lati=6, taglio="segato", storto=0, tile=(0.2, 0.2))
            G("ferro").aggiungi(V, F, lin([0.16, 0.14, 0.12]) * np.ones((len(V), 3)))
        V, F, U, info = FR.palo_tondo(c + np.array([0, 0, 0.12]), c + np.array([0, 0, 0.2]), 0.05, SEME + 144, lati=6, taglio="segato", storto=0, tile=(0.2, 0.2), punta=0.08)
        G("ferro").aggiungi(V, F, lin([0.16, 0.14, 0.12]) * np.ones((len(V), 3)))
    if oggetti in ("secchio_d_acqua", "lanterna_e_secchio"):
        s_ = float(rr.choice([-1, 1])); c = np.array([s_ * (XS + 0.45), PERNO_Y + 0.45, float(zq(s_ * (XS + 0.45), 0.6))])
        for j, a in enumerate(np.linspace(0, 2 * math.pi, 14, endpoint=False)):    # doghe del secchio
            d = np.array([math.cos(a), math.sin(a), 0]); asse(c + d * 0.15, 0.32, 0.068, 0.014, SEME + 150 + j, (d[0] * 0.08, d[1] * 0.08, 1), (-d[1], d[0], 0))
        for z_ in (0.07, 0.25): anello(c + np.array([0, 0, z_]), 0.158 + (z_ - 0.07) * 0.12 * 0.5, 0.008, (0, 0, 1), SEME + 170 + int(z_ * 10), n=20)
        Vw = np.array([c + np.array([0.145 * math.cos(a), 0.145 * math.sin(a), 0.27]) for a in np.linspace(0, 2 * math.pi, 16, endpoint=False)] + [c + np.array([0, 0, 0.27])])
        G("acqua").aggiungi(Vw, np.array([[i, (i + 1) % 16, 16] for i in range(16)]), lin([0.12, 0.14, 0.12]) * np.ones((len(Vw), 3)))
    # arco consumato in terra sotto l'anta ceduta (si colora nel suolo)
    if ARCO is not None:
        hx, hy, wl, a_ = ARCO; rr_ = np.hypot(Xi - hx, Yi - hy); th = np.arctan2(Yi - hy, -(Xi - hx))
        arc = smooth(0.06, 0.0, np.abs(rr_ - wl * 0.97)) * (th > -0.1) * (th < max(a_, 0.2) + 0.1) * smooth(-0.3, 0.0, Yi - hy + 0.0)
        COLI = COLI * (1 - 0.55 * arc[..., None]) + TERRAI * 0.8 * 0.55 * arc[..., None]; HI = HI - 0.25 * arc

    # ================================================================ suolo
    nu, nv = sh; idx = np.arange(nu * nv).reshape(nu, nv)
    Fq = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
    Vt = np.stack([Xg, Yg, ZS], -1).reshape(-1, 3); Ut = np.stack([(Xg - GX0) / (GX1 - GX0), (Yg - GY0) / (GY1 - GY0)], -1).reshape(-1, 2)
    msu = FR.Maglia("suolo"); msu.aggiungi(Vt, Fq, np.ones((len(Vt), 3)), Ut)
    def mat_suolo():
        m = bpy.data.materials.new("suolo"); m.use_nodes = True; nt = m.node_tree; p = nt.nodes["Principled BSDF"]; p.inputs["Roughness"].default_value = 0.95
        img = bpy.data.images.new("suolo_c", shi[0], shi[1]); px = np.concatenate([FR.srgb(COLI), np.ones(shi + (1,))], -1).transpose(1, 0, 2)
        img.pixels.foreach_set(px.astype(np.float32).ravel()); img.file_format = "JPEG"; img.pack()
        tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = img; nt.links.new(tx.outputs[0], p.inputs["Base Color"])
        nn = FR.normali(HI.T, 1.2); img2 = bpy.data.images.new("suolo_n", shi[0], shi[1]); img2.colorspace_settings.name = "Non-Color"
        img2.pixels.foreach_set(np.concatenate([nn, np.ones(nn.shape[:2] + (1,))], -1).astype(np.float32).ravel()); img2.file_format = "JPEG"; img2.pack()
        tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = img2; nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 0.5
        nt.links.new(tn.outputs[0], nm.inputs["Color"]); nt.links.new(nm.outputs[0], p.inputs["Normal"]); return m
    # prato a carte (lontano dalla strada e dal fondo del fosso)
    PR = RC["prato"]; gx, gy = np.meshgrid(np.arange(GX0 + 0.1, GX1 - 0.1, PR["passo_m"]), np.arange(GY0 + 0.1, GY1 - 0.1, PR["passo_m"]), indexing="ij")
    gx = (gx + rr.uniform(-0.45, 0.45, gx.shape) * PR["passo_m"]).ravel(); gy = (gy + rr.uniform(-0.45, 0.45, gy.shape) * PR["passo_m"]).ravel()
    ii = np.clip(((gx - GX0) / (GX1 - GX0) * (shi[0] - 1)).astype(int), 0, shi[0] - 1); jj = np.clip(((gy - GY0) / (GY1 - GY0) * (shi[1] - 1)).astype(int), 0, shi[1] - 1)
    ok = (rr.random(len(gx)) > nudo[ii, jj] * 1.15) & (np.abs(gy) > D_P * 0.6)
    if tipo == "porta_a_torre": ok &= ~((np.abs(gx) < XS) & (gy > -0.3) & (gy < LT))
    gx, gy = gx[ok], gy[ok]; ii, jj = ii[ok], jj[ok]
    alto = rr.uniform(*PR["alta_m"]["falciata"], len(gx)) * (1 + 1.2 * smooth(0.8, 0.05, np.abs(gy))) * (0.75 + 0.5 * smooth(-1, 1, n1[ii, jj]))
    FR.carte_da_tela("prato", FR.tela_erba(SEME + 61, RC["tinte"]["erba_ciuffo"], [0.66, 0.6, 0.4], quota_secco=0.2, fiori=PR["fiori"]), FR.quad_incrociati(gx, gy, zq(gx, gy), alto, PR["largo_m"], SEME + 62))
    msu.scrivi(mat_suolo())
    for (nome, _k), m in MG.items(): m.scrivi(M(nome) if nome != "corteccia_nuova" else M("corteccia"))
    ntri = sum(m.ntri for m in MG.values()) + msu.ntri

    # ================================================================ pezzi presi da altri generatori: tetto della torre (tetto.py), posto di guardia
    def prendi(script, sc, dove, prefisso, escludi=("suolo", "carte prato", "erba", "terreno", "piante_prato")):
        tmp = os.path.join(OUT, "_" + prefisso); os.makedirs(tmp, exist_ok=True)
        try:
            subprocess.run([sys.executable, os.path.join(QUI, script), str(SEME + 7), tmp], env={**os.environ, "SCHEDE": json.dumps(sc)}, check=True, timeout=1200, capture_output=True)
            nome_b = os.path.splitext(script)[0] + ".blend"
            with bpy.data.libraries.load(os.path.join(tmp, nome_b)) as (src, dst): dst.objects = [n for n in src.objects if n not in escludi and not n.startswith("Camera") and not n.startswith("Light")]
            for o in dst.objects:
                if o is None: continue
                bpy.context.scene.collection.objects.link(o)
                o.location = (o.location[0] + dove[0], o.location[1] + dove[1], o.location[2] + dove[2]); o.rotation_euler[2] += dove[3]
                o.name = prefisso + "_" + o.name.replace(" ", "_")
            return "costruito (da " + script + ")", json.load(open(os.path.join(tmp, os.path.splitext(script)[0] + ".json"), encoding="utf-8"))
        except Exception as e:
            return f"non costruito ({type(e).__name__})", None
    tetto_stato = "non si applica"
    if TORRE:
        R_ = max(TORRE["lato_x"], TORRE["lato_y"]) / 2 + TORRE["sbalzo"] + 0.15
        tetto_stato, _ = prendi("tetto.py", {"forma": "conico_o_piramidale", "raggio": R_, "muri_alti": 0.0, "solo_tetto": True, "copertura": "scandole", "vicino": "niente", "sul_tetto": "niente", "colmo": "tavole", "stato": "stato." + STATO},
                                (0.0, (TORRE["y0"] + TORRE["y1"]) / 2, TORRE["gronda"], 0.0), "tetto")
    guardia_stato = "non si applica"; guardia = None
    if dentro == "posto_di_guardia":
        s_g = float(rr.choice([-1, 1])); xg = s_g * (XS + DST / 2 + 2.15); yg = 1.4                       # fondo contro i correnti della palizzata, davanti verso il villaggio
        guardia_stato, guardia = prendi("posto_di_guardia.py", {"stato": "stato." + STATO, "accanto_alla_porta": True, "legno": legno}, (xg, yg, float(zq(xg, yg)), math.pi), "guardia")

    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, PEZZO + ".blend"))
    G_ = REG["variabili"]["gruppi"]
    def voce(nome, valore, stato="costruito", nota=None):
        d_ = {"variabile": G_.get(nome, nome), "valore": valore, "stato": stato, "valori_non_costruibili": []}
        if nota: d_["nota"] = nota
        return d_
    R.registro["variabili"] = {"tipo": voce("tipo", tipo), "battenti": voce("battenti", battenti),
                               "costruzione_anta": voce("costruzione_anta", costr, "costruito" if battenti in ("due_ante_di_tavoloni", "anta_con_portello") else "non si applica"),
                               "aperta": voce("aperta", aperta, "costruito" if battenti != "nessuno" else "non si applica"),
                               "chiusura": voce("chiusura", chiusura, "costruito" if battenti != "nessuno" else "non si applica"),
                               "sopra": voce("sopra", sopra if sopra != "torre" else "torre", "costruito" if sopra != "torre" else tetto_stato.replace("costruito", "costruito, tetto")),
                               "oggetti": voce("oggetti", oggetti), "fuori": voce("fuori", fuori), "dentro": voce("dentro", dentro, guardia_stato if dentro == "posto_di_guardia" else "costruito"),
                               "ferramenta": voce("ferramenta", ferr, "costruito" if battenti != "nessuno" else "non si applica"), "legno": voce("legno", legno)}
    R.registro["scelte"].update({"tipo": tipo, "battenti": battenti, "costruzione_anta": costr, "aperta": aperta, "chiusura": chiusura, "sopra": sopra, "oggetti": oggetti,
                                 "fuori": fuori, "dentro": dentro, "ferramenta": ferr, "legno": legno, "stato": STATO})
    R.registro["misure"].update(misure); R.registro["segni"].update(SEG)
    t_ = lambda s: (s or "").replace("_", " ")
    righe = [f"{t_(tipo)} · {STATO} · {t_(legno)}", f"varco {V_:.1f} × {HV:.1f} m · {t_(battenti)} ({t_(aperta)}) · {t_(chiusura)} · {t_(ferr)}",
             ", ".join(x for x in (t_(sopra), t_(fuori), "posto di guardia" if dentro == "posto_di_guardia" else "", t_(oggetti) if oggetti != "niente" else "") if x),
             ", ".join(x for x in ("anta ceduta" if SEG["anta_ceduta"] else "", f"{SEG['tavole_mancanti']} tavole mancanti" if SEG["tavole_mancanti"] else "",
                                   f"{SEG['tavole_rotte']} tavole rotte" if SEG["tavole_rotte"] else "", f"{SEG['pali_marci']} palo marcio" if SEG["pali_marci"] else "",
                                   f"{SEG['rattoppi']} rattoppi" if SEG["rattoppi"] else "") if x)]
    json.dump({"seme": SEME, "tipo": tipo, "regole": R.registro, "avvisi": list(R.avvisi), "righe_pezzo": righe, "quad": int(ntri),
               "ingombro_m": [GX1 - GX0, GY1 - GY0, (TORRE["gronda"] + 3.0) if TORRE else H + 1.2],
               "agganci": {"origine": "centro del varco a terra; la linea della palizzata corre lungo x, fuori è y<0",
                           "luce_m": round(V_, 3), "stipiti_asse_x_m": [round(-XS, 3), round(XS, 3)], "stipite_diametro_m": round(DST, 3),
                           "palizzata_da_x_m": [round(-(XS + DST / 2), 3), round(XS + DST / 2, 3)], "palizzata_alta_m": round(H, 2),
                           "tratto_di_palizzata_incluso_m": round(STUB, 2), "torre": {k: round(v, 3) for k, v in TORRE.items()} if TORRE else None,
                           "ponte": {"lungo_m": misure.get("ponte_lungo"), "largo_m": misure.get("ponte_largo")} if PONTE else None}},
              open(os.path.join(OUT, PEZZO + ".json"), "w"), indent=1, ensure_ascii=False, default=float)
    print("PORTA OK", tipo, battenti, costr, aperta, chiusura, sopra, fuori, dentro, ferr, legno, STATO, "quad", ntri, tetto_stato, guardia_stato)
