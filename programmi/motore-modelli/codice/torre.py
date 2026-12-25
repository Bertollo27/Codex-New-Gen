# Torre del villaggio (G4 difese e potere, 25/12). Uso a sé:  python3 torre.py SEME CARTELLA
#   SCHEDE='{"tipo":"torre_quadrata_di_pietra","coronamento":"merli_sul_muro","ingresso":"primo_piano_con_scala_di_legno"}' -> CARTELLA/torre.blend + torre.json
# Scheda delle variabili: ricerca-reale/schede-variabili/torre.json (Longthorpe Tower, Vicar's Pele di Corbridge, torre
# sperimentale carolingia di EXARC); numeri di montaggio e segni in regole/torre.json.
# Due fatture dallo stesso script:
#   - pietra (quadrata o tonda): pareti con aperture vere, ghiere, cantonali e strati da edifici_speciali.py (trame di muro.py
#     e muro_facce.py); merli, mensole, bertesche, contrafforti, latrina a blocchi di pietra; tetto da tetto.py; battente
#     da porta.py; chiusura delle finestre da finestra.py; scala esterna da scala.py;
#   - legno (su pali o a tronchi incastrati): pezzi della bottega delle difese (difese_legno.py, stessa fattura di
#     palizzata, porta e posto di guardia), tetto da tetto.py.
# Coordinate: centro della pianta a terra nell'origine, fronte (porta) verso -y, z in alto.
import math, os, sys, json, shutil
import numpy as np
QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)

if __name__ == "__main__":
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    import mathutils
    from porta import _variabile
    from schede import RegoleSchede, fattore_sposta
    from regole import RICERCA, CARTELLA_REGOLE
    from difese_legno import Bottega, FR, lin, smooth
    import edifici_speciali as E
    # maglia rada più larga di quella degli edifici piccoli (2,4 cm): le pareti di una torre fanno 8 × 280 mila triangoli e il set da 10
    # non sta in memoria; il rilievo fine dei conci resta nella mappa delle normali e nel colore a piena risoluzione
    PASSO_M = float(os.environ.get("PASSO_MAGLIA", "0.045"))
    E.passo_da = lambda U, ridotto: int(max(1, round((0.016 if (ridotto is not None and ridotto >= 1) else PASSO_M) / (abs(U[1, 0] - U[0, 0]) if U.shape[0] > 1 else 0.006))))
    from muro import vrum
    PEZZO = "torre"
    SEME, OUT = int(sys.argv[-2]), sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
    PARTI = os.path.join(OUT, "_parti"); os.makedirs(PARTI, exist_ok=True)
    _sc = json.loads(os.environ.get("SCHEDE", "{}") or "{}")
    R = RegoleSchede(PEZZO, SEME, lusso=_sc.get("lusso"))
    SC = {**R._scelte, **{k: v for k, v in _sc.items() if k != "lusso"}}
    REG = json.load(open(os.path.join(CARTELLA_REGOLE, PEZZO + ".json"), encoding="utf-8"))
    sv = json.load(open(os.path.join(RICERCA, "schede-variabili", PEZZO + ".json"), encoding="utf-8"))
    CM = sv.get("caso_medio", "")
    STATO = (R.usate.get("stato") or {}).get("id", "stato.usato").split(".")[-1]
    if "stato" in SC: STATO = str(SC["stato"]).split(".")[-1]
    contesto = {"V-LUS": R.scale.get("V-LUS"), "V-STA": STATO}
    rr = np.random.default_rng(SEME + 5); USURA = R.cursori.get("usura", 1.0); LUS = R.lusso if R.lusso is not None else 0.45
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
    def molti(nome, sez, vid, ammessi=None):
        if nome in SC: return SC[nome] if isinstance(SC[nome], list) else [SC[nome]]
        return [k for k, f in freq(sez, vid).items() if (ammessi is None or k in ammessi) and R.caso(nome + k).random() < f]
    def misura(vid):
        m = next(x for x in sv["sezioni"]["misure"] if x["id"] == vid); lo, hi = m["campo"]
        return float(np.clip(R.caso("m_" + vid).normal(m["moda"], (hi - lo) / 5), lo, hi))

    # ================================================================ scelte e coerenze della scheda
    tipo = estrai("tipo", "forma_base", "tipo")
    LEGNO_T = tipo in ("torre_di_legno_su_pali", "torre_di_tronchi_a_incastro"); TONDA = tipo == "torre_tonda_di_pietra"
    dove = estrai("dove", "forma_base", "dove")
    piani = estrai("piani", "struttura", "piani"); NP = {"due": 2, "tre": 3, "quattro": 4}[piani]
    if LEGNO_T: NP = min(NP, 3)
    ingresso = estrai("ingresso", "struttura", "ingresso", ammessi=None if not LEGNO_T else ("piano_terra_con_stanga", "primo_piano_con_scala_di_legno"))
    muratura = estrai("muratura", "struttura", "muratura") if not LEGNO_T else "nessuna"
    contrafforti = estrai("contrafforti", "struttura", "contrafforti") if not (LEGNO_T or TONDA) else "nessuno"
    amm_cor = ("tetto_sul_muro", "merli_sul_muro") if LEGNO_T else None
    coronamento = estrai("coronamento", "sopra_addosso", "coronamento", ammessi=amm_cor)
    if TONDA and coronamento == "parapetto_su_mensole_con_bertesche": coronamento = "merli_sul_muro"      # bertesche d'angolo: solo la quadrata
    amm_t = ("a_cono",) if TONDA else ("a_piramide", "a_capanna_dentro_il_parapetto", "terrazza_piatta")
    if LEGNO_T: amm_t = ("a_piramide", "terrazza_piatta")
    if coronamento in ("tetto_sul_muro", "ballatoio_di_legno"): amm_t = tuple(t for t in amm_t if t not in ("terrazza_piatta", "a_capanna_dentro_il_parapetto")) or amm_t
    if TONDA and coronamento != "tetto_sul_muro": amm_t = ("a_cono", "terrazza_piatta")
    tetto = estrai("tetto", "sopra_addosso", "tetto", ammessi=amm_t)
    if tetto not in amm_t: tetto = amm_t[0]
    if tetto == "terrazza_piatta" and coronamento == "tetto_sul_muro": coronamento = "merli_sul_muro"   # la terrazza vuole il parapetto (Longthorpe)
    manto = estrai("manto", "sopra_addosso", "manto", ammessi=None if LEGNO_T else ("lastre_di_pietra", "scandole", "coppi"))
    if LEGNO_T and manto in ("lastre_di_pietra", "coppi"): manto = "scandole"
    aperture = estrai("aperture", "sopra_addosso", "aperture")
    addosso = molti("addosso", "sopra_addosso", "addosso", ammessi=("stendardo",) if LEGNO_T else None)
    attorno = estrai("attorno", "attorno", "attorno"); legno = estrai("legno", "materiali_finitura_decoro", "legno")
    if STATO == "in_rovina": addosso = [a for a in addosso if a not in ("stendardo",)]
    B = Bottega(SEME, legno, STATO)
    SEG = {"parapetto_caduto": None, "contrafforte_staccato": False, "piano_senza_travi": False, "pali_marci": 0, "assi_mancanti": 0, "porta_allargata": False}
    stati = {}
    misure = {}
    oggetti = []
    def aggiungi(x):
        if x is None: return
        if isinstance(x, (list, tuple)): oggetti.extend(o for o in x if o is not None)
        else: oggetti.append(x)
    VECCHIO = {"nuovo": 0.0, "usato": 0.4, "vecchio": 0.8, "in_rovina": 1.0}.get(STATO, 0.4)
    ROVINA = STATO == "in_rovina"

    def prendi(script, sc, dove_, prefisso, escludi=("suolo", "carte prato", "erba", "terreno", "pavimento", "Camera", "Light"), env=None):
        """Pezzo da un altro generatore (sottoprocesso), poi i suoi oggetti in scena spostati e girati (x, y, z, rot)."""
        tmp = os.path.join(PARTI, prefisso); os.makedirs(tmp, exist_ok=True)
        try:
            j = E.lancia(script, SEME * 10 + len(stati) + 3, tmp, sc, env)
            ob = E.importa(os.path.join(tmp, os.path.splitext(script)[0] + ".blend"), ("",), escludi, sposta=dove_[:3], ruota_z=dove_[3], prefisso=prefisso + "_")
            return "costruito (da " + script + ")", j, ob
        except Exception as e:
            print("AVVISO", script, type(e).__name__, str(e)[-400:])
            return f"non costruito ({type(e).__name__})", None, []

    # ================================================================ misure
    if LEGNO_T:
        S = misura("lato_legno"); H = misura("alta_legno"); DT = misura("tronco_diametro")
        if tipo == "torre_di_tronchi_a_incastro": S = min(S, 3.4)
        SP = DT
    else:
        S = misura("lato_pietra"); H = misura("alta_pietra"); SP = misura("muro_spesso")
        if os.environ.get("ALTA_TORRE"): H = float(os.environ["ALTA_TORRE"])       # da fuori (casa del signore)
        H = max(H, NP * 3.3 + 1.5); SP = min(SP, S * 0.24)
    h = S / 2
    misure.update({"lato": round(S, 2), "alta": round(H, 2), "muro_spesso": round(SP, 2), "piani": NP})

    # ================================================================ terreno: tutto il pezzo dentro un quadrato attorno alla torre
    GX = h + 4.5
    def suolo_e_prato(nudo_r, sassi=()):
        D = 0.06; xs_ = np.arange(-GX, GX + D / 2, D); Xg, Yg = np.meshgrid(xs_, xs_, indexing="ij")
        Zg = 0.03 * np.sin(Xg * 0.9 + SEME) * np.cos(Yg * 0.7) + 0.02 * np.sin(Xg * 2.3 - Yg * 1.7)
        nu_, nv_ = Xg.shape; idx = np.arange(nu_ * nv_).reshape(nu_, nv_)
        Fq = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4); Vt = np.stack([Xg, Yg, Zg - 0.012], -1).reshape(-1, 3)
        dist = (np.hypot(Xg, Yg) - h) if TONDA else np.maximum(np.abs(Xg), np.abs(Yg)) - h
        nudo = smooth(nudo_r, 0.0, dist) * (0.75 + 0.25 * FR.rumore3(Vt, 2, 3, SEME).reshape(Xg.shape))
        sentiero = smooth(0.7, 0.2, np.abs(Xg - 0.0)) * (Yg < -h) * 0.9                       # il sentiero calpestato verso la porta
        nudo = np.maximum(nudo, sentiero * (attorno != "rovi_e_sassi"))
        if attorno == "terra_battuta": nudo = np.maximum(nudo, smooth(2.6, 0.5, dist) * 0.9)
        RC = B.RC; COL = lin(RC["tinte"]["erba"]) * (1 - nudo[..., None]) + lin(RC["tinte"]["terra"]) * nudo[..., None]
        COL = COL * (0.88 + 0.12 * FR.rumore3(Vt, 5, 3, SEME + 1).reshape(Xg.shape)[..., None])
        ms = FR.Maglia("suolo"); ms.aggiungi(Vt, Fq, COL.reshape(-1, 3)); ms.scrivi(FR.materiale_vertici("suolo", 0.95))
        PR = RC["prato"]; passo = PR["passo_m"] * (1.0 if attorno != "rovi_e_sassi" else 0.8)
        gx, gy = np.meshgrid(np.arange(-GX + 0.1, GX - 0.1, passo), np.arange(-GX + 0.1, GX - 0.1, passo), indexing="ij")
        gx = (gx + rr.uniform(-0.45, 0.45, gx.shape) * passo).ravel(); gy = (gy + rr.uniform(-0.45, 0.45, gy.shape) * passo).ravel()
        dd = (np.hypot(gx, gy) - h) if TONDA else np.maximum(np.abs(gx), np.abs(gy)) - h
        keep = (dd > 0.08) & (rr.random(len(gx)) > np.interp(dd, [0, nudo_r], [0.85, 0.0]))
        keep &= ~((np.abs(gx) < 0.55) & (gy < -h) & (attorno != "rovi_e_sassi"))
        if attorno == "terra_battuta": keep &= rr.random(len(gx)) < np.clip(dd / 3.0, 0.1, 1)
        gx, gy = gx[keep], gy[keep]
        alto_ = np.where(dd[keep] < 0.6, PR["alta_m"]["falciata"][1] * 2.2, rr.uniform(*PR["alta_m"]["falciata"], len(gx)) * 1.3)   # più alta al piede del muro (dove non si falcia)
        if attorno == "rovi_e_sassi": alto_ = alto_ * 1.6
        FR.carte_da_tela("prato", FR.tela_erba(SEME + 61, RC["tinte"]["erba_ciuffo"], [0.66, 0.6, 0.4], quota_secco=0.25, fiori=PR["fiori"]),
                         FR.quad_incrociati(gx, gy, np.zeros(len(gx)), alto_, PR["largo_m"], SEME + 62))
        if attorno == "rovi_e_sassi" or sassi:                                     # sassi e massi caduti al piede (pietra della torre)
            pts = list(sassi) + [((rr.uniform(-GX + 0.5, GX - 0.5), rr.uniform(-GX + 0.5, GX - 0.5)), rr.uniform(0.12, 0.3)) for _ in range(14 if attorno == "rovi_e_sassi" else 0)]
            for k, ((x_, y_), d_) in enumerate(pts):
                dd_ = (math.hypot(x_, y_) - h) if TONDA else max(abs(x_), abs(y_)) - h
                if dd_ < 0.15: continue
                V, F, _n = FR.blocco((d_ * rr.uniform(1.0, 1.6), d_ * rr.uniform(0.8, 1.3), d_ * rr.uniform(0.6, 1.0)), 4, SEME * 31 + k, spigolo=0.12, rumore=0.08, fratture=2)
                V = FR.ruota(V, rr.uniform(0, 6.3), rr.uniform(-0.3, 0.3), rr.uniform(-0.3, 0.3)) + np.array([x_, y_, d_ * 0.18])
                c0 = np.array(PI_tinte[int(rr.integers(len(PI_tinte)))]) if PI_tinte else np.array([0.5, 0.48, 0.44])
                C = lin(c0) * (0.85 + 0.15 * FR.rumore3(V, 8, 3, SEME + k)[:, None])
                lic = smooth(0.5, 1.0, FR.rumore3(V, 6, 3, SEME + 50 + k)) * (V[:, 2] > d_ * 0.3)
                C = C * (1 - 0.4 * lic[:, None]) + lin([0.6, 0.62, 0.45]) * 0.4 * lic[:, None]
                B.G("pietra").aggiungi(V, F, np.clip(C, 0, 1))
    PI_tinte = []

    # =====================================================================================================================
    # ============================================================ TORRI DI LEGNO =========================================
    if LEGNO_T:
        zq = lambda x, y: 0.0
        SB = 0.0
        if tipo == "torre_di_legno_su_pali":
            RP = float(np.clip(DT * 0.6, 0.12, 0.17)); BAT = float(rr.uniform(0.08, 0.22))                 # pali d'angolo, rastremazione (si stringe in alto)
            zf = H - 2.4; ztop = zf + (2.15 if tetto == "a_piramide" else 1.05)                          # piano di guardia; i pali reggono il tetto (o il parapetto)
            SB = float(rr.uniform(0.3, 0.55)) if rr.random() < 0.7 else 0.0                               # sbalzo del piano di guardia
            hh = lambda z: h - BAT * z / ztop
            marci = []
            if STATO in ("vecchio", "in_rovina") and rr.random() < 0.7 * USURA: marci.append(int(rr.integers(4)))
            ang = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
            for k, (sx, sy) in enumerate(ang):
                p = np.array([sx * h, sy * h, 0.0]); cima = np.array([sx * hh(ztop), sy * hh(ztop), ztop])
                B.palo(p, ztop, RP, SEME * 3 + k, punta=False, scort=True, marcio=(0.85 if k in marci else 0.3 * VECCHIO), infisso=1.1, cima=cima)
                if k in marci: SEG["pali_marci"] += 1
                for j in range(5):                                                       # pietre di rincalzo al piede del palo
                    a_ = j * 1.25 + rr.uniform(0, 0.6); q = p + np.array([math.cos(a_), math.sin(a_), 0]) * (RP + 0.1)
                    V, F, _n = FR.blocco((rr.uniform(0.14, 0.22), rr.uniform(0.1, 0.18), rr.uniform(0.08, 0.12)), 3, SEME * 5 + k * 7 + j, spigolo=0.15, rumore=0.08, fratture=1)
                    V = FR.ruota(V, a_) + q + np.array([0, 0, 0.02]); B.G("pietra").aggiungi(V, F, lin([0.5, 0.48, 0.44]) * (0.85 + 0.15 * FR.rumore3(V, 8, 3, j)[:, None]))
            livelli = [zf * (i + 1) / (NP) for i in range(NP - 1)] + [zf]                   # piani intermedi e piano di guardia
            zs = [0.35] + livelli
            for i in range(len(zs)):                                                      # correnti orizzontali a ogni livello
                z_ = zs[i] if i else 0.45; hz = hh(z_)
                for (a, b) in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
                    pa = np.array([a[0] * hz, a[1] * hz, z_ - 0.08]); pb = np.array([b[0] * hz, b[1] * hz, z_ - 0.08]); d = (pb - pa) / np.linalg.norm(pb - pa)
                    B.trave(pa - d * 0.22, pb + d * 0.22, 0.075 if i else 0.07, SEME * 6 + i * 11 + int(a[0] * 3 + b[1] * 5), cortec=(i == 0))
            for i in range(len(zs) - 1):                                                  # croci di sant'Andrea su ogni lato, fra un livello e l'altro
                z0_, z1_ = zs[i] + 0.05, zs[i + 1] - 0.15
                for (a, b) in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
                    for (za, zb_, ka, kb) in ((z0_, z1_, a, b), (z0_, z1_, b, a)):
                        pa = np.array([ka[0] * hh(za), ka[1] * hh(za), za]); pb = np.array([kb[0] * hh(zb_), kb[1] * hh(zb_), zb_])
                        n_ = np.array([a[0] + b[0], a[1] + b[1], 0.0]); n_ = n_ / max(np.linalg.norm(n_), 1e-6) * 0.06
                        B.traversa(pa + n_, pb + n_, 0.055, SEME * 7 + i * 13 + int(za * 10) + int(ka[0] * 2 + kb[1] * 3))
            def tavolato(z_, x0, x1, y0, y1, botola, seme, verso=(1, 0, 0)):
                """Assi del piano lungo x, appoggiate sui travicelli; botola per la scala; qualche asse mancante se vecchio."""
                for k, x_ in enumerate(np.arange(x0 + 0.11, x1, 0.22)):
                    yy = [(y0, y1)]
                    if botola and botola[0] < x_ < botola[1]: yy = [(y0, botola[2]), (botola[3], y1)]
                    for (ya, yb) in yy:
                        if yb - ya < 0.2: continue
                        if VECCHIO > 0.6 and rr.random() < 0.05 * USURA: SEG["assi_mancanti"] += 1; continue
                        B.asse([x_, ya, z_ + 0.02], yb - ya, 0.21, 0.04, seme + k * 3 + int(ya * 7), (0, 1, 0), (1, 0, 0))
                for k, x_ in enumerate(np.linspace(x0 + 0.1, x1 - 0.1, max(3, int((x1 - x0) / 0.7)))):
                    B.trave([x_, y0 - 0.05, z_ - 0.06], [x_, y1 + 0.05, z_ - 0.06], 0.06, seme + 900 + k, cortec=False)
            botole = []
            for i, z_ in enumerate(livelli):                                              # piani: botola alternata per le scale
                hz = hh(z_) + (SB if z_ == zf else 0.0) - 0.02
                bx = (-hz + 0.15, -hz + 0.8) if i % 2 == 0 else (hz - 0.8, hz - 0.15); bt = (bx[0], bx[1], hz - 0.95, hz - 0.3)
                botole.append(bt); tavolato(z_, -hz, hz, -hz, hz, bt, SEME * 8 + i * 101)
            if SB > 0:                                                                    # mensole dello sbalzo
                for k, x_ in enumerate(np.linspace(-hh(zf) + 0.1, hh(zf) - 0.1, 4)):
                    B.trave([x_, -hh(zf) - SB - 0.08, zf - 0.13], [x_, hh(zf) + SB + 0.08, zf - 0.13], 0.07, SEME * 9 + k, cortec=False)
                    for s_ in (-1, 1): B.traversa([x_, s_ * (hh(zf) - 0.05), zf - 0.9], [x_, s_ * (hh(zf) + SB * 0.85), zf - 0.16], 0.05, SEME * 9 + 50 + k + s_)
            # parapetto di tavole verticali con le feritoie
            hz = hh(zf) + SB; k = 0; zl = zf + 0.06
            for (lato, a0, a1, fisso, ld, nrm) in (("f", -hz, hz, -hz, (1, 0, 0), (0, -1, 0)), ("d", -hz, hz, hz, (1, 0, 0), (0, 1, 0)),
                                                   ("s", -hz, hz, -hz, (0, 1, 0), (-1, 0, 0)), ("x", -hz, hz, hz, (0, 1, 0), (1, 0, 0))):
                nn = int((a1 - a0) / 0.2) + 1
                for j, a in enumerate(np.linspace(a0, a1, nn)):
                    if j % 5 == 2: continue                                               # feritoia: una tavola lasciata fuori
                    if VECCHIO > 0.6 and rr.random() < 0.06 * USURA: SEG["assi_mancanti"] += 1; continue
                    c0 = [a, fisso, zl] if lato in ("f", "d") else [fisso, a, zl]
                    B.asse(c0, 1.15 * float(rr.uniform(0.97, 1.02)), 0.19, 0.035, SEME * 16 + k, (0, 0, 1), ld, punta="piatta"); k += 1
                q = np.array(nrm, float) * -0.04
                pa = (np.array([a0, fisso, zf + 1.0]) if lato in ("f", "d") else np.array([fisso, a0, zf + 1.0])) + q
                pb = (np.array([a1, fisso, zf + 1.0]) if lato in ("f", "d") else np.array([fisso, a1, zf + 1.0])) + q
                B.trave(pa, pb, 0.05, SEME * 17 + k, cortec=False); B.trave(pa - np.array([0, 0, 0.75]), pb - np.array([0, 0, 0.75]), 0.045, SEME * 18 + k, cortec=False)
            # scale a pioli da un piano all'altro, dentro, nelle botole
            zb0 = 0.0
            for i, bt in enumerate(botole):
                xl = (bt[0] + bt[1]) / 2; z1_ = livelli[i] + 0.9; y_top = (bt[2] + bt[3]) / 2; y_bot = y_top + (0.9 if y_top < 0 else -0.9) * (livelli[i] - zb0) / 3.0
                for s2 in (-0.2, 0.2):
                    B.palo(np.array([xl + s2, y_bot, zb0]), 0, 0.04, SEME * 19 + i * 5 + int(s2 * 10), punta=False, scort=True, infisso=0.02, cima=[xl + s2, y_top, z1_])
                nst = int((z1_ - zb0) / 0.3)
                for k in range(1, nst):
                    f = k / nst; y_ = y_bot + (y_top - y_bot) * f; z_ = zb0 + (z1_ - zb0) * f
                    if z_ > livelli[i] - 0.1: break
                    B.trave([xl - 0.24, y_, z_], [xl + 0.24, y_, z_], 0.022, SEME * 20 + i * 50 + k, cortec=False)
                zb0 = livelli[i]
            misure.update({"piano_di_guardia": round(zf, 2), "gronda": round(ztop, 2), "sbalzo": round(SB, 2), "rastremazione": round(BAT, 2)})
            R_tetto = hz + 0.25; z_tetto = ztop
            # pali di gronda sopra il parapetto (il tetto poggia su quattro ritti dal piano di guardia)
            for k, (sx, sy) in enumerate(ang if tetto == "a_piramide" else ()):
                if SB > 0: B.palo(np.array([sx * (hz - 0.08), sy * (hz - 0.08), zf + 0.04]), ztop - zf - 0.04, 0.07, SEME * 21 + k, punta=False, scort=True, infisso=0.0)
            for (a, b) in ((((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))) if tetto == "a_piramide" else ()):
                c_ = hz - 0.08 if SB > 0 else hh(ztop)
                B.trave([a[0] * c_, a[1] * c_, ztop - 0.04], [b[0] * c_, b[1] * c_, ztop - 0.04], 0.07, SEME * 22 + a[0] + 3 * b[1], cortec=False)
            ingresso = "scala_a_pioli_dentro"
        else:
            # ---------------- tronchi orizzontali incastrati agli angoli (a sella), come la torre sperimentale carolingia
            R_ = DT / 2; ov = float(rr.uniform(0.18, 0.3)); dz = DT * 0.86                    # sporto delle teste, passo dei corsi (incastro a sella)
            zt = H - 2.3 if tetto == "a_piramide" else H - 1.0                               # quota del piano di guardia
            nc = int(zt / dz); zt = nc * dz + R_
            zporta = round(2.7 / dz) * dz                                                      # porta al piano alto (9 piedi carolingi), scala a tronco intagliato
            fer = {"s": int(nc * 0.35), "x": int(nc * 0.55), "d": int(nc * 0.4)}             # una feritoia per lato: un tronco interrotto
            for c in range(nc):
                z_ = R_ + c * dz
                lungo_x = c % 2 == 0
                for s_ in (-1, 1):
                    lato = ("f" if s_ < 0 else "d") if lungo_x else ("s" if s_ < 0 else "x")
                    y_ = s_ * (h - R_)
                    a = np.array([-h - ov, y_, z_]) if lungo_x else np.array([y_, -h - ov, z_])
                    b = np.array([h + ov, y_, z_]) if lungo_x else np.array([y_, h + ov, z_])
                    tagli = []
                    if lato == "f" and zporta - 0.05 <= z_ <= zporta + 1.75: tagli.append((-0.42, 0.42))
                    if lato in fer and c in (fer[lato], fer[lato] + 1): tagli.append((-0.09, 0.09))
                    seme_c = SEME * 23 + c * 7 + s_
                    if not tagli:
                        B.trave(a, b, R_ * float(rr.uniform(0.92, 1.06)), seme_c); continue
                    d = (b - a) / np.linalg.norm(b - a); cen = (a + b) / 2; pts = [a]
                    for (t0, t1) in sorted(tagli): pts += [cen + d * t0, cen + d * t1]
                    pts.append(b)
                    for j in range(0, len(pts), 2): B.trave(pts[j], pts[j + 1], R_ * float(rr.uniform(0.92, 1.06)), seme_c + j)
            for s_ in (-1, 1):                                                                 # stipiti della porta alta
                B.palo(np.array([s_ * 0.47, -h + R_, zporta - R_]), 1.8, 0.07, SEME * 24 + s_, punta=False, scort=True, infisso=0.0)
            # piano di guardia: travi e assi sopra l'ultimo corso, parapetto di tronchi con un solo merlo aperto (EXARC)
            for k, x_ in enumerate(np.linspace(-h + 0.3, h - 0.3, 4)): B.trave([x_, -h - 0.1, zt], [x_, h + 0.1, zt], 0.08, SEME * 25 + k, cortec=True)
            hz = h + 0.05
            for k, x_ in enumerate(np.arange(-hz + 0.11, hz, 0.22)): B.asse([x_, -hz, zt + 0.1], 2 * hz, 0.21, 0.045, SEME * 26 + k, (0, 1, 0), (1, 0, 0))
            for c in range(3):
                z_ = zt + 0.25 + c * dz; lungo_x = c % 2 == 0
                for s_ in (-1, 1):
                    y_ = s_ * (h - R_); lato = ("f" if s_ < 0 else "d") if lungo_x else ("s" if s_ < 0 else "x")
                    a = np.array([-h - ov * 0.6, y_, z_]) if lungo_x else np.array([y_, -h - ov * 0.6, z_]); b = np.array([h + ov * 0.6, y_, z_]) if lungo_x else np.array([y_, h + ov * 0.6, z_])
                    if lato == "f" and c >= 1:                                                 # il merlo aperto, largo 3 piedi carolingi (0,9 m)
                        d = (b - a) / np.linalg.norm(b - a); cen = (a + b) / 2
                        B.trave(a, cen - d * 0.45, R_, SEME * 27 + c * 5 + s_); B.trave(cen + d * 0.45, b, R_, SEME * 27 + c * 5 + s_ + 1)
                    else: B.trave(a, b, R_ * float(rr.uniform(0.92, 1.04)), SEME * 27 + c * 5 + s_)
            # scala: un tronco solo intagliato a gradini, appoggiato sotto la porta (EXARC)
            pb = np.array([0.0, -h - 1.35, 0.0]); pt = np.array([0.0, -h - 0.12, zporta - 0.05])
            B.palo(pb, 0, 0.13, SEME * 28, punta=False, scort=True, infisso=0.15, cima=pt)
            nst = int((zporta) / 0.32)
            for k in range(1, nst):
                f = k / nst; c = pb + (pt - pb) * f
                V, F, _n = FR.blocco((0.3, 0.12, 0.05), 2, SEME * 29 + k, spigolo=0.3, rumore=0.02, fratture=0)
                V = V + c + np.array([0, -0.09, 0.06]); B.G("testa").aggiungi(V, F, B.tinta(V, SEME + k), V[:, [0, 2]] * 3)
            misure.update({"piano_di_guardia": round(zt, 2), "porta_alta": round(zporta, 2), "tronchi_per_lato": nc // 2})
            R_tetto = h + ov * 0.6 + 0.2; z_tetto = zt + 2.1; zf = zt
            if tetto == "a_piramide":
                for k, (sx, sy) in enumerate([(-1, -1), (1, -1), (1, 1), (-1, 1)]):
                    B.palo(np.array([sx * (h - R_), sy * (h - R_), zt + 0.15]), 1.95, 0.08, SEME * 30 + k, punta=False, scort=False, infisso=0.0)
                for (a, b) in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
                    c_ = h - R_; B.trave([a[0] * c_, a[1] * c_, z_tetto - 0.03], [b[0] * c_, b[1] * c_, z_tetto - 0.03], 0.07, SEME * 31 + a[0] + 3 * b[1], cortec=False)
            ingresso = "primo_piano_con_scala_di_legno"
        if "stendardo" in addosso:                                                             # asta con lo stendardo su un angolo del piano di guardia
            pa = np.array([h * 0.8, h * 0.8, zf + 0.1]); B.palo(pa, (z_tetto - zf) + 3.0 if tetto == "a_piramide" else 3.2, 0.035, SEME * 32, punta=False, scort=True, infisso=0.0)
            stendardo_cima = pa + np.array([0, 0, (z_tetto - zf) + 3.0 if tetto == "a_piramide" else 3.2])
        suolo_e_prato(1.0)
        ntri = B.scrivi()
        tetto_stato = "non si applica (terrazza)"
        if tetto == "a_piramide" and manto == "paglia" and R_tetto < 2.4: manto = "scandole"; stati["manto"] = "paglia non costruibile su un tetto a piramide così piccolo (sembra un telo): scandole"
        if tetto == "a_piramide":
            tetto_stato, _, ob = prendi("tetto.py", {"forma": "conico_o_piramidale", "raggio": R_tetto, "muri_alti": 0.0, "solo_tetto": True, "copertura": manto,
                                                     "sul_tetto": "niente", "attorno": "niente", "colmo": "tavole" if manto != "paglia" else "avvolto_di_paglia",
                                                     "superficie": ["pezzi_mancanti"] if VECCHIO > 0.7 else ["pulito"], "stato": "stato." + STATO},
                                        (0.0, 0.0, z_tetto, math.pi / 4 * 0), "tetto")
    # =====================================================================================================================
    # ============================================================ TORRI DI PIETRA ========================================
    else:
        cand = [p for p in E.pietre() if "ardesia" not in p and "basalto" not in p]
        PI = json.load(open(cand[int(R.caso("pietra").integers(len(cand)))], encoding="utf-8"))
        if SC.get("pietra"): PI = E.materiale(str(SC["pietra"]).replace(".", "-"))                    # da fuori: la stessa pietra della casa del signore
        PI_tinte = PI["tinte"]
        TAGLIO = E.materiale("pietra-calcare-chiaro" if "calcare-chiaro" not in PI["id"] else "pietra-arenaria-bruna")   # Longthorpe: pietrame con le cornici di Barnack
        TAGLIO = dict(TAGLIO, tinte=[[min(1, c * 1.05) for c in t] for t in TAGLIO["tinte"]])
        strati = ["muschio_e_licheni"] if VECCHIO >= 0.4 else []
        if VECCHIO >= 0.8 and rr.random() < 0.5: strati.append("edera")
        UM = 0.4 + 0.5 * VECCHIO
        M = E.Muratura(REG["muro_per_scheda"][muratura], PI, SEME * 10 + 1, finitura="a_vista", strati=strati, cantonali=muratura != "conci_squadrati",
                       pietra_taglio=TAGLIO, du=0.008 if not TONDA else 0.01, eta=0.4 + 0.6 * VECCHIO, umido=UM)
        M.nord = 0.6
        HP_PAR = 1.0 if coronamento in ("merli_sul_muro", "parapetto_su_mensole_con_bertesche") else 0.0
        Hw = H - HP_PAR - (0.75 if HP_PAR else 0.0)                                             # quota del camminamento (o della gronda)
        if coronamento == "ballatoio_di_legno": Hw = H - 1.0
        zpiani = [0.0] + [Hw * (i + 1) / NP for i in range(NP - 1)]
        if coronamento == "ballatoio_di_legno": zpiani = [0.0] + [(Hw - 1.6) * (i + 1) / NP for i in range(NP - 1)]
        misure.update({"camminamento_o_gronda": round(Hw, 2), "piani_z": [round(z, 2) for z in zpiani]})
        # ---- battente dal generatore delle porte; la sua misura dà il vano
        testata_p = "arco_a_sesto_acuto" if R.caso("arco_p").random() < 0.55 else "arco_a_tutto_sesto"
        JP = E.lancia("porta.py", SEME * 10 + 4, os.path.join(PARTI, "porta"),
                      {"tipo": "a_un_battente", "testata": testata_p, "attorno": "nessuno", "costruzione_del_battente": "doppio_strato_incrociato",
                       "chiusura": "stanga_trasversale_interna", "accessori": ["borchie_o_chiodi_a_vista"], "cardini": "bandelle_e_cardini_di_ferro",
                       "addosso": "graffi_e_ammaccature" if VECCHIO > 0.5 else "niente", "legno": "quercia",
                       "finitura": "rivestito_di_ferro" if R.caso("ferro_p").random() < 0.35 else ("annerito_dal_fumo_e_dagli_anni" if VECCHIO > 0.6 else "grezzo"), "lusso": LUS})
        bat = E.importa(os.path.join(PARTI, "porta", "porta.blend"), ("battente", "Torus"), (), prefisso="porta_")
        lo, hi = E.ingombro(bat); WP = float(hi[0] - lo[0]) + 0.01; HPb = float(hi[2]); SPP = JP["regole"]["misure"].get("spessore_muro") or 0.6
        for o in bat: bpy.context.scene.collection.objects.unlink(o)
        def vano_porta(u, z=0.0):
            a = dict(u=u, z=z, w=WP, testata={"arco_a_tutto_sesto": "tutto_sesto", "arco_a_sesto_acuto": "acuto"}[testata_p], ghiera=0.24, spalla="dritta", passo_conci=0.24, porta=True)
            a["h"] = HPb - (WP / 2 if a["testata"] == "tutto_sesto" else math.sqrt((1.7 * WP / 2) ** 2 - (WP / 2 - 1.7 * WP / 2) ** 2)); return a
        # ---- chiusura delle finestre da finestra.py (Longthorpe: luci a una luce con gli scuri interni e la stanga)
        chius = "aperta_solo_scuri" if LUS < 0.55 else ("tela_oliata_o_carta" if LUS < 0.75 else "vetro_a_tondi_legati_a_piombo")
        JF = E.lancia("finestra.py", SEME * 10 + 5, os.path.join(PARTI, "finestra"),
                      {"forma": "rettangolare_alta", "chiusura": chius, "scuri": "nessuno", "cornice": "nessuna", "accessori": [], "addosso": "niente", "attorno": "muro_pieno", "lusso": LUS})
        luce_tmpl = E.importa(os.path.join(PARTI, "finestra", "finestra.blend"), ("luce",), (), prefisso="tmpl_")
        for o in luce_tmpl: bpy.context.scene.collection.objects.unlink(o)
        lo_l, hi_l = E.ingombro(luce_tmpl) if luce_tmpl else (np.zeros(3), np.ones(3))
        frac_luce = float(np.clip(((lo_l[1] + hi_l[1]) / 2) / max(JF["regole"]["misure"].get("spessore_muro", 0.6), 0.1), 0.08, 0.5))
        def finestra_vano(u, z, tipo_f):
            if tipo_f == "feritoia":
                return [dict(u=u, z=z, w=float(rr.uniform(0.12, 0.17)), h=float(rr.uniform(0.85, 1.25)), testata="dritta", spalla="strombata", rapporto=float(rr.uniform(4, 6)),
                             ghiera=0.0, stipite_largo=(0.2, 0.3), stipite_alto=(0.22, 0.3), finestra=False, feritoia=True, scende=0.35)]
            if tipo_f == "monofora":                                                          # una luce a spalle (Longthorpe, secondo piano)
                return [dict(u=u, z=z, w=float(rr.uniform(0.42, 0.56)), h=float(rr.uniform(1.0, 1.3)), testata="a_mensole_o_arco_a_spalla", spalla="strombata", rapporto=2.2,
                             ghiera=0.0, stipite_largo=(0.18, 0.28), stipite_alto=(0.2, 0.28), finestra=True, davanzale=True)]
            w1 = float(rr.uniform(0.34, 0.42)); hb_ = float(rr.uniform(1.1, 1.4)); t_ = "acuto" if R.caso("bif").random() < 0.6 else "tutto_sesto"
            base = dict(z=z, testata=t_, h=hb_, spalla="strombata", rapporto=1.8, ghiera=0.16, passo_conci=0.15, stipite_largo=(0.16, 0.24), stipite_alto=(0.18, 0.26), finestra=True, davanzale=True)
            return [dict(base, u=u - w1 / 2 - 0.08, w=w1, gruppo=u), dict(base, u=u + w1 / 2 + 0.08, w=w1, gruppo=u)]
        # ---- aperture lato per lato e piano per piano (asimmetriche, come nelle torri vere)
        lati = ["f", "x", "d", "s"]                                    # fronte (-y), est (+x), dietro (+y), ovest (-x)
        Lw = S if not TONDA else math.pi * S
        AP = {l: [] for l in lati}
        porta_z = 0.0 if ingresso == "piano_terra_con_stanga" else zpiani[1]
        u_porta = float(rr.uniform(0.38, 0.62)) * S if not TONDA else Lw * 0.75 + float(rr.uniform(-0.4, 0.4))
        if TONDA: AP["f"].append(vano_porta(u_porta, porta_z))
        else: AP["f"].append(vano_porta(u_porta, porta_z))
        tipo_alto = {"feritoie": "feritoia", "monofore_a_spalle": "monofora", "bifore_al_piano_nobile": "monofora"}[aperture]
        for i, z_ in enumerate(zpiani):
            for l in lati:
                if TONDA and l != "f": continue
                if i == 0: tf = "feritoia" if rr.random() < 0.5 else None
                elif i == 1 and aperture == "bifore_al_piano_nobile" and l in ("x", "s"): tf = "bifora"
                elif i == 1 and aperture == "bifore_al_piano_nobile": tf = "monofora" if rr.random() < 0.5 else "feritoia"
                else: tf = tipo_alto if rr.random() < 0.75 else ("feritoia" if rr.random() < 0.6 else None)
                if TONDA:                                                   # la tonda: aperture sparse sul giro, una per piano su 2-3 punti
                    for kk in range(2 if i else 1):
                        tf2 = "feritoia" if i == 0 else (tf or "feritoia")
                        u = (Lw * (0.12 + 0.33 * kk + rr.uniform(-0.05, 0.05) + 0.17 * i)) % Lw
                        if abs(u - u_porta) < 1.5 and abs(z_ - porta_z) < 1: u = (u + Lw / 3) % Lw
                        AP["f"] += finestra_vano(u, z_ + (1.0 if i else 1.2), tf2)
                    continue
                if tf is None: continue
                if l == "f" and abs(z_ - porta_z) < 0.5: continue
                u = float(rr.uniform(0.3, 0.7)) * S
                if l == "f" and abs(u - u_porta) < 1.0 and abs(z_ - porta_z) < 3.0: u = u_porta + (1.4 if u_porta < h else -1.4)
                AP[l] += finestra_vano(u, z_ + (0.9 if i else 1.2), tf)
        # ---- decori della faccia: buche pontaie, stemma, colatura sotto la latrina
        latrina_lato = "x" if "latrina_sporgente" in addosso else None; latrina_u = float(rr.uniform(0.35, 0.65)) * S; latrina_z = zpiani[min(2, NP - 1)] + 0.4
        ponte = "buche_pontaie" in addosso
        pass_v = float(rr.uniform(1.25, 1.5)); pass_o = float(rr.uniform(1.3, 1.8)); lb = float(rr.uniform(0.14, 0.2))
        def decori_lato(lato):
            def f(U, V, dep, col, salva):
                if ponte:                                                   # buche dei ponteggi (San Gimignano): file sfalsate di fori quadri
                    fila = np.floor((V - 0.9) / pass_v); off = (fila % 2) * pass_o * 0.5
                    xx = ((U + off + {"f": 0.3, "x": 0.7, "d": 0.1, "s": 0.5}[lato]) % pass_o) - pass_o / 2; zz = ((V - 0.9) % pass_v) - pass_v / 2
                    m = (np.abs(xx) < lb / 2) & (np.abs(zz) < lb / 2) & (V > 1.5) & (V < Hw - 0.6) & ~salva
                    dep = np.where(m, -0.16, dep); col = np.where(m[..., None], col * 0.12, col)
                    alone = (np.abs(xx) < lb / 2 + 0.03) & (np.abs(zz) < lb / 2 + 0.03) & ~m & (V > 1.5) & (V < Hw - 0.6) & ~salva
                    col = np.where(alone[..., None], col * 0.85, col)
                if "stemma" in addosso and lato == "f":                     # scudo scolpito sopra la porta, colori dipinti consumati
                    a = AP["f"][0]; cx = a["u"]; cz = a["z"] + HPb + 0.55; xx = U - cx; zz = V - cz
                    w_ = 0.26; m = (np.abs(xx) < w_) & (zz < 0.3) & (zz > -0.32 + 0.32 * (xx / w_) ** 2 * 0.0) & (zz > -0.32 * np.sqrt(np.maximum(1 - (xx / w_) ** 2, 0)) - 0.02)
                    bordo = m & ((np.abs(xx) > w_ - 0.03) | (zz > 0.27))
                    t1 = np.array(REG["stemma"][int(rr.integers(len(REG["stemma"])))]); t2 = np.array([0.82, 0.76, 0.6])
                    partizione = (xx > 0) if rr.random() < 0.5 else (zz > 0.06)
                    pit = np.where(partizione[..., None], lin(t1), lin(t2)) * (0.8 + 0.2 * vrum(U.shape, 40, SEME + 3)[..., None])
                    sbiad = 0.35 + 0.4 * (1 - VECCHIO)
                    col = np.where((m & ~bordo)[..., None], col * (1 - sbiad) + pit * sbiad, col); dep = np.where(m, dep + 0.025, dep); dep = np.where(bordo, dep + 0.012, dep)
                    salva = salva | m
                if latrina_lato == lato:                                    # colatura scura sotto lo scarico della latrina
                    xx = U - latrina_u; cl = smooth(0.45, 0.1, np.abs(xx)) * (V < latrina_z) * smooth(0.0, 2.0, V) * (0.6 + 0.4 * vrum(U.shape, 30, SEME + 9))
                    col = col * (1 - 0.45 * cl[..., None]) + lin([0.25, 0.27, 0.12]) * 0.2 * cl[..., None]
                return dep, col, salva
            return f
        piatto = lambda hh_: (lambda u: np.full(np.shape(u), hh_, float))
        # sommità rovinata (in rovina): muro mozzato e frastagliato
        def cielo(lato, base):
            if not ROVINA: return piatto(base)
            ph = SEME % 7 + {"f": 0, "x": 2, "d": 4, "s": 6}[lato]
            return lambda u: base - 0.25 - 1.1 * np.abs(np.sin(np.asarray(u) * 0.9 + ph)) * (0.5 + 0.5 * np.sin(np.asarray(u) * 2.7 + ph * 1.3)) ** 2
        AMONDO = {}
        if not TONDA:
            pts = {"f": ((-h, -h), (h, -h)), "x": ((h, -h), (h, h)), "d": ((h, h), (-h, h)), "s": ((-h, h), (-h, -h))}
            for k, l in enumerate(lati):
                o_, ap_ = E.parete(f"muro_{l}", pts[l][0], pts[l][1], 0.0, cielo(l, Hw), M, AP[l], SP, SEME * 10 + 11 + k, teste=(True, True), decori=decori_lato(l))
                aggiungi(o_); AMONDO[l] = ap_
        else:
            o_, ap_ = E.parete("muro_tondo", None, None, 0.0, cielo("f", Hw), M, AP["f"], SP, SEME * 10 + 11, arco=((0.0, 0.0), h, -math.pi / 2 - 2 * math.pi * 0.75, -math.pi / 2 + 2 * math.pi * 0.25), decori=decori_lato("f"))
            aggiungi(o_); AMONDO["f"] = ap_
        # ---- porte e finestre montate nei vani
        def monta_porta(a):
            mw = a["mondo"]; t = np.array(mw["t"]); n = np.array(mw["n"]); c = np.array(mw["centro"])
            prof = mw["spesso"] * 0.62 - SPP * 0.62
            for o in bat:
                k = o.copy(); k.data = o.data.copy(); bpy.context.scene.collection.objects.link(k)
                k.matrix_world = (mathutils.Matrix.Translation((c[0] - n[0] * prof, c[1] - n[1] * prof, mw["z0"] + a["z"])) @ mathutils.Matrix.Rotation(math.atan2(t[1], t[0]), 4, "Z")) @ o.matrix_world
                aggiungi(k)
        def monta_finestre(ap):
            gruppi = {}
            for a in ap:
                if a.get("finestra"): gruppi.setdefault(a.get("gruppo", id(a)), []).append(a)
            for g, aa in gruppi.items():
                x0 = min(a["u"] - a["w"] / 2 for a in aa); x1 = max(a["u"] + a["w"] / 2 for a in aa); a = aa[0]
                mw = a["mondo"]; t = np.array(mw["t"]); n = np.array(mw["n"]); c = np.array(mw["centro"]) + t * ((x0 + x1) / 2 - a["u"])
                for a2 in aa:
                    c2 = np.array(a2["mondo"]["centro"]); sx = a2["w"] / max(hi_l[0] - lo_l[0], 0.05); sz = a2["Hd"] / max(hi_l[2] - lo_l[2], 0.05)
                    prof = mw["spesso"] * frac_luce
                    for o in luce_tmpl:
                        k = o.copy(); k.data = o.data.copy(); bpy.context.scene.collection.objects.link(k)
                        Mx = (mathutils.Matrix.Translation((c2[0] - n[0] * prof, c2[1] - n[1] * prof, mw["z0"] + a2["z"])) @ mathutils.Matrix.Rotation(math.atan2(t[1], t[0]), 4, "Z") @
                              mathutils.Matrix.Diagonal((sx, 1, sz, 1)) @ mathutils.Matrix.Translation((-(lo_l[0] + hi_l[0]) / 2, -(lo_l[1] + hi_l[1]) / 2, -lo_l[2])))
                        k.matrix_world = Mx @ o.matrix_world; aggiungi(k)
        porta_a = None
        for l, ap_ in AMONDO.items():
            for a in ap_:
                if a.get("porta"): monta_porta(a); porta_a = a
            monta_finestre(ap_)
        stati["porta"] = "costruito (battente da porta.py)"
        # ---- solai di legno dentro (si vedono dalle finestre); in rovina caduti: restano le buche delle travi
        LG = E.materiale({"quercia": "legno-quercia", "castagno": "legno-castagno", "pino_o_abete": "legno-abete"}[legno])
        hi_ = h - SP + 0.02
        if ROVINA: SEG["piano_senza_travi"] = True
        for i, z_ in enumerate(zpiani[1:] + ([Hw] if tetto == "terrazza_piatta" or coronamento != "tetto_sul_muro" else [])):
            if ROVINA: continue
            du_ = 0.02; Uf, Vf = np.meshgrid(np.arange(0, 2 * hi_ + du_ / 2, du_), np.arange(0, 2 * hi_ + du_ / 2, du_), indexing="ij")
            cf, df_ = E.tavolato(Uf, Vf, SEME + 300 + i, LG, coprifili=False)[1], np.zeros(Uf.shape)
            msk = None
            if TONDA: msk = np.hypot(Uf - hi_, Vf - hi_) < (h - SP + 0.02)
            if i == len(zpiani) - 1 and z_ == Hw and tetto == "terrazza_piatta" or (z_ == Hw):    # sotto il camminamento: lastre di pietra
                from pavimento import irregolari
                df_, cf = irregolari(Uf, Vf, SEME + 320 + i, PI, np.zeros(Uf.shape))
            aggiungi(E.piano(f"solaio{i}", (-hi_, -hi_, z_ + 0.01), (1, 0, 0), (0, 1, 0), Uf, Vf, df_, cf, 0.3, maschera=msk))
        # ---- coronamento
        corona = []                                    # per il registro
        merli_lati = set(lati)
        if HP_PAR and (STATO in ("vecchio", "in_rovina")) and rr.random() < (0.5 if STATO == "vecchio" else 0.9) * USURA:
            resta = "f" if R.caso("resta").random() < 0.4 else lati[int(R.caso("resta").integers(4))]      # Corbridge: resta solo il lato sud
            merli_lati = {resta} if rr.random() < 0.6 else {resta, lati[(lati.index(resta) + 1) % 4]}
            SEG["parapetto_caduto"] = sorted(set(lati) - merli_lati)
        caduti = []
        if HP_PAR:
            o_par = 0.22 if coronamento == "parapetto_su_mensole_con_bertesche" else 0.0     # sporto del parapetto sulle mensole
            sp_par = 0.45; Hm = float(rr.uniform(0.65, 0.8)); wm = float(rr.uniform(1.1, 1.6)); wc = float(rr.uniform(0.55, 0.75))
            if not TONDA:
                hp_ = h + o_par
                pts_p = {"f": ((-hp_, -hp_), (hp_, -hp_)), "x": ((hp_, -hp_), (hp_, hp_)), "d": ((hp_, hp_), (-hp_, hp_)), "s": ((-hp_, hp_), (-hp_, -hp_))}
                for k, l in enumerate(lati):
                    rotto = l not in merli_lati
                    alto_p = piatto(HP_PAR) if not rotto else (lambda u, ph=k: np.clip(HP_PAR * (0.15 + 0.85 * np.abs(np.sin(np.asarray(u) * 1.3 + ph))) ** 1.3, 0.05, HP_PAR))
                    o_, _ = E.parete(f"parapetto_{l}", pts_p[l][0], pts_p[l][1], Hw, alto_p, M, [], sp_par, SEME * 10 + 40 + k, teste=(True, True), interno=True)
                    aggiungi(o_)
                    A_ = np.array(pts_p[l][0], float); B_ = np.array(pts_p[l][1], float); t = (B_ - A_) / np.linalg.norm(B_ - A_); n = np.array([t[1], -t[0]])
                    Lp = 2 * hp_
                    # copertina del parapetto e merli (blocchi di pietra tagliata); merli d'angolo più larghi con la feritoia (Longthorpe)
                    uu = 0.0; j = 0
                    while uu < Lp - 0.01:
                        angolo = uu < 0.01 or uu + wm * 1.25 >= Lp - 0.01
                        w_ = min(wm * (1.25 if angolo else 1.0), Lp - uu); cx = A_ + t * (uu + w_ / 2) - n * sp_par / 2
                        if not rotto:
                            aggiungi(E.blocco_pietra(f"merlo_{l}{j}", (cx[0], cx[1], Hw + HP_PAR + Hm / 2), w_, sp_par + 0.02, Hm, M.taglio, SEME * 41 + k * 50 + j, ruota_z=math.atan2(t[1], t[0]), filari=Hm / 2.0))
                            if angolo:                                         # feritoia nel merlo d'angolo: fessura scura, rientrata
                                cf_ = cx + n * (sp_par / 2 + 0.012); du_ = 0.004; Uf, Vf = np.meshgrid(np.arange(0, 0.07, du_), np.arange(0, Hm * 0.6, du_), indexing="ij")
                                aggiungi(E.piano(f"feritoia_merlo_{l}{j}", (cf_[0] - t[0] * 0.035, cf_[1] - t[1] * 0.035, Hw + HP_PAR + Hm * 0.2), (t[0], t[1], 0.0), (0, 0, 1), Uf, Vf, np.zeros(Uf.shape), np.full(Uf.shape + (3,), 0.012), 1.0))
                        elif rr.random() < 0.5:
                            caduti.append(((cx[0] + n[0] * rr.uniform(0.8, 3.2), cx[1] + n[1] * rr.uniform(0.8, 3.2)), rr.uniform(0.2, 0.35)))
                        if uu + w_ < Lp - 0.01 and not rotto:                  # copertina della cannoniera (davanzale fra due merli)
                            cc = A_ + t * (uu + w_ + wc / 2) - n * sp_par / 2
                            aggiungi(E.blocco_pietra(f"davanzale_{l}{j}", (cc[0], cc[1], Hw + HP_PAR + 0.05), wc + 0.02, sp_par + 0.06, 0.1, M.taglio, SEME * 42 + k * 50 + j, ruota_z=math.atan2(t[1], t[0])))
                        uu += w_ + wc; j += 1
                    if rotto:
                        for _ in range(int(rr.integers(4, 8))): caduti.append(((A_[0] + t[0] * rr.uniform(0, Lp) + n[0] * rr.uniform(0.5, 3.0), A_[1] + t[1] * rr.uniform(0, Lp) + n[1] * rr.uniform(0.5, 3.0)), rr.uniform(0.15, 0.3)))
                    if o_par > 0:                                              # mensole (cornice a guscio) sotto il parapetto sporgente, e il fondo fra l'una e l'altra
                        nm = int(Lp / 0.62)
                        for j in range(nm + 1):
                            cx = A_ + t * (j * Lp / nm) + n * 0.0
                            for st in range(3):
                                d_ = 0.1 + 0.12 * st; zc = Hw - 0.75 + 0.25 * st
                                aggiungi(E.blocco_pietra(f"mensola_{l}{j}_{st}", (cx[0] + n[0] * (d_ / 2 - 0.02), cx[1] + n[1] * (d_ / 2 - 0.02), zc + 0.12), 0.3, d_, 0.24, M.taglio, SEME * 43 + k * 99 + j * 3 + st, ruota_z=math.atan2(t[1], t[0])))
                        du_ = 0.02; Uf, Vf = np.meshgrid(np.arange(0, Lp + 0.01, du_), np.arange(0, o_par + 0.02, du_), indexing="ij")
                        O_ = np.array([A_[0], A_[1], Hw - 0.005]) + np.array([n[0], n[1], 0]) * 0.0
                        ex = np.array([t[0], t[1], 0]); ey = np.array([n[0], n[1], 0])
                        if np.cross(ex, ey)[2] > 0: O_ = O_ + ex * Lp; ex = -ex
                        aggiungi(E.piano(f"sotto_parapetto_{l}", O_, ex, ey, Uf, Vf, np.zeros(Uf.shape), np.full(Uf.shape + (3,), 0.05) * lin(np.array(PI["tinte"][0])) * 4, 0.5))
                corona.append("parapetto e merli" + (" su mensole" if o_par else ""))
                if coronamento == "parapetto_su_mensole_con_bertesche":       # bertesche quadrate agli angoli su mensole (Corbridge)
                    bs = float(rr.uniform(0.95, 1.15)); hb_ = HP_PAR + Hm + 0.16
                    for k, (sx, sy) in enumerate([(-1, -1), (1, -1), (1, 1), (-1, 1)]):
                        if ROVINA or (SEG["parapetto_caduto"] and rr.random() < 0.5): continue
                        cxy = np.array([sx * (h + o_par + 0.12), sy * (h + o_par + 0.12)])        # sull'angolo, sporgente in diagonale
                        for st in range(3):                                      # mensole a gradini sotto la bertesca
                            d_ = bs - 0.75 + 0.25 * st
                            d_ = bs * (0.45 + 0.27 * st); rientro = (bs - d_) / 2                   # mensole a gradini che escono dall'angolo
                            aggiungi(E.blocco_pietra(f"bertesca{k}_mensola{st}", (cxy[0] - sx * rientro, cxy[1] - sy * rientro, Hw - 0.98 + 0.28 * st + 0.14), d_, d_, 0.28, M.taglio, SEME * 44 + k * 7 + st))
                        b0 = bs / 2
                        pb_ = {"f": ((-b0, -b0), (b0, -b0)), "x": ((b0, -b0), (b0, b0)), "d": ((b0, b0), (-b0, b0)), "s": ((-b0, b0), (-b0, -b0))}
                        for j, l in enumerate(lati):
                            A2 = tuple(np.array(pb_[l][0]) + cxy); B2 = tuple(np.array(pb_[l][1]) + cxy)
                            fuori_ = (l == "f" and sy < 0) or (l == "d" and sy > 0) or (l == "x" and sx > 0) or (l == "s" and sx < 0)
                            apb = [dict(u=bs / 2, z=0.5, w=0.12, h=0.6, testata="dritta", spalla="strombata", rapporto=3.0, ghiera=0.0, stipiti=False)] if fuori_ else []
                            o_, _ = E.parete(f"bertesca{k}_{l}", A2, B2, Hw - 0.16, piatto(hb_), M, apb, 0.28, SEME * 45 + k * 9 + j, teste=(True, True), interno=False)
                            aggiungi(o_)
                        aggiungi(E.blocco_pietra(f"bertesca{k}_copertina", (cxy[0], cxy[1], Hw - 0.16 + hb_ + 0.06), bs + 0.1, bs + 0.1, 0.12, M.taglio, SEME * 46 + k))
                    corona.append("bertesche d'angolo")
            else:
                # tonda: parapetto ad anello e merli disposti sul giro
                nmerli = max(8, int(math.pi * S / (wm + wc)))
                o_, _ = E.parete("parapetto_tondo", None, None, Hw, piatto(HP_PAR) if "f" in merli_lati else (lambda u: np.clip(HP_PAR * np.abs(np.sin(np.asarray(u) * 0.8)), 0.05, HP_PAR)),
                                 M, [], sp_par, SEME * 10 + 40, arco=((0.0, 0.0), h, 0.0, 2 * math.pi))
                aggiungi(o_)
                for j in range(nmerli):
                    if "f" not in merli_lati and rr.random() < 0.8: caduti.append(((math.cos(j) * (h + 1.5), math.sin(j) * (h + 1.5)), 0.25)); continue
                    th = 2 * math.pi * j / nmerli; cx = np.array([math.cos(th), math.sin(th)]) * (h - sp_par / 2)
                    aggiungi(E.blocco_pietra(f"merlo_t{j}", (cx[0], cx[1], Hw + HP_PAR + Hm / 2), wm * 0.9, sp_par + 0.02, Hm, M.taglio, SEME * 41 + j, ruota_z=th + math.pi / 2, filari=Hm / 2))
                corona.append("parapetto ad anello e merli")
        if coronamento == "ballatoio_di_legno":                               # ballatoio di legno su travi infilate nel muro (San Gimignano)
            zb = Hw - 0.6; SBL = float(rr.uniform(0.9, 1.2)); hpar = 1.75
            for l, (A_, B_) in {"f": ((-h, -h), (h, -h)), "x": ((h, -h), (h, h)), "d": ((h, h), (-h, h)), "s": ((-h, h), (-h, -h))}.items():
                A_ = np.array(A_, float); B_ = np.array(B_, float); t = (B_ - A_) / S; n = np.array([t[1], -t[0]])
                for j, u in enumerate(np.arange(0.4, S, 1.05)):
                    p0 = A_ + t * u; a3 = np.array([p0[0] - n[0] * 0.3, p0[1] - n[1] * 0.3, zb]); b3 = np.array([p0[0] + n[0] * SBL, p0[1] + n[1] * SBL, zb])
                    B.trave(a3, b3, 0.08, SEME * 50 + j * 7 + ord(l), cortec=False)
                    B.traversa(np.array([p0[0] + n[0] * 0.02, p0[1] + n[1] * 0.02, zb - 1.0]), np.array([p0[0] + n[0] * SBL * 0.8, p0[1] + n[1] * SBL * 0.8, zb - 0.05]), 0.055, SEME * 51 + j + ord(l))
                # tavolato del ballatoio e parete di tavole con le feritoie
                ld = np.array([t[0], t[1], 0.0]); nn3 = np.array([n[0], n[1], 0.0])
                for k, s_ in enumerate(np.arange(0.11, SBL, 0.22)):
                    c0 = np.array([A_[0], A_[1], zb + 0.1]) + nn3 * s_ - ld * SBL
                    B.asse(c0, S + 2 * SBL, 0.21, 0.04, SEME * 52 + k + ord(l) * 3, ld, nn3)
                nt = int((S + 2 * SBL) / 0.21)
                for k in range(nt):
                    if k % 6 == 3: continue
                    if VECCHIO > 0.6 and rr.random() < 0.06 * USURA: SEG["assi_mancanti"] += 1; continue
                    c0 = np.array([A_[0], A_[1], zb + 0.12]) - ld * SBL + ld * (k * 0.21 + 0.1) + nn3 * SBL
                    B.asse(c0, hpar, 0.2, 0.035, SEME * 53 + k + ord(l) * 5, (0, 0, 1), ld)
            corona.append("ballatoio di legno")
        # ---- contrafforti d'angolo sul fronte dietro (Longthorpe: due sul fronte nord); uno staccato da un cedimento
        if contrafforti == "agli_angoli":
            stacca = STATO in ("vecchio", "in_rovina") and rr.random() < 0.6 * USURA
            for k, sx in enumerate((-1, 1)):
                bw = float(rr.uniform(0.7, 0.95)); Hc = Hw * float(rr.uniform(0.55, 0.75)); stadi = 3
                inclina = math.radians(float(rr.uniform(1.4, 2.4))) if (stacca and k == 1) else 0.0
                blocchi = []
                for st in range(stadi):
                    sp_ = (bw + 0.15) * (1 - 0.28 * st); z0_ = Hc * st / stadi; hz_ = Hc / stadi
                    blocchi += E.blocco_pietra(f"contrafforte{k}_{st}", (sx * (h - bw / 2), h + sp_ / 2 - 0.02, z0_ + hz_ / 2), bw, sp_, hz_, M.taglio if muratura == "conci_squadrati" else dict(PI), SEME * 60 + k * 5 + st)
                    blocchi += E.blocco_pietra(f"contrafforte{k}_risega{st}", (sx * (h - bw / 2), h + sp_ - 0.06, z0_ + hz_ - 0.02), bw + 0.02, 0.14, 0.08, M.taglio, SEME * 61 + k * 5 + st)
                if inclina:                                                     # ruota attorno allo spigolo esterno alla base: si apre una fessura verso l'alto
                    piv = mathutils.Vector((0, h + bw + 0.15, 0.0))
                    for o in blocchi: o.matrix_world = mathutils.Matrix.Translation(piv) @ mathutils.Matrix.Rotation(inclina, 4, "X") @ mathutils.Matrix.Translation(-piv) @ o.matrix_world
                    SEG["contrafforte_staccato"] = True
                aggiungi(blocchi)
            stati["contrafforti"] = "costruito"
        # ---- latrina sporgente su mensole (Longthorpe) con lo scarico e la colatura
        if latrina_lato:
            t = np.array([0.0, 1.0]); n = np.array([1.0, 0.0]); p0 = np.array([h, -h]) + t * latrina_u
            for st in range(3):
                for sgn in (-0.38, 0.38):
                    aggiungi(E.blocco_pietra(f"latrina_mensola{st}{int(sgn*10)}", (p0[0] + 0.12 + 0.12 * st, p0[1] + sgn, latrina_z - 0.75 + 0.25 * st + 0.12), 0.24 + 0.24 * st, 0.22, 0.24, M.taglio, SEME * 70 + st + int(sgn * 10)))
            aggiungi(E.blocco_pietra("latrina_cassa", (p0[0] + 0.36, p0[1], latrina_z + 0.75), 0.72, 1.05, 1.5, dict(PI) if muratura != "conci_squadrati" else M.taglio, SEME * 71))
            aggiungi(E.blocco_pietra("latrina_copertina", (p0[0] + 0.4, p0[1], latrina_z + 1.55), 0.82, 1.15, 0.12, M.taglio, SEME * 72))
            du_ = 0.01; Uf, Vf = np.meshgrid(np.arange(0, 0.5, du_), np.arange(0, 0.36, du_), indexing="ij")
            aggiungi(E.piano("latrina_scarico", (p0[0] + 0.08, p0[1] + 0.25, latrina_z - 0.005), (0, -1, 0), (1, 0, 0), Uf, Vf, np.zeros(Uf.shape), np.full(Uf.shape + (3,), 0.01), 1.0))
            stati["latrina_sporgente"] = "costruito"
        # ---- tetto
        tetto_stato = "non si applica (terrazza)"
        if ROVINA: tetto_stato = "non costruito (in rovina: tetto e solai caduti)"
        elif tetto != "terrazza_piatta":
            sc_t = {"sul_tetto": ["niente"], "superficie": ["muschio"] if VECCHIO > 0.5 else ["pulito"], "attorno": "niente", "stato": "stato." + STATO}
            if coronamento == "tetto_sul_muro" or coronamento == "ballatoio_di_legno":
                over = 0.35 if coronamento == "tetto_sul_muro" else SBL + 0.25
                zt_ = Hw if coronamento == "tetto_sul_muro" else Hw - 0.6 + 0.12 + 1.8
                if TONDA: J = E.tetto(SEME * 10 + 2, os.path.join(PARTI, "tetto"), "cono", manto, S, S, 0.0, {**sc_t, "raggio": h + over})
                else: J = E.tetto(SEME * 10 + 2, os.path.join(PARTI, "tetto"), "piramide_alta" if tetto == "a_piramide" else "capanna", manto, S + 2 * over, S + 2 * over, 0.0, sc_t)
                aggiungi(E.importa(os.path.join(PARTI, "tetto", "tetto.blend"), E.TETTO_TIENI, E.TETTO_SCARTA, sposta=(0, 0, zt_), prefisso="tetto_"))
            else:                                                               # dentro il parapetto: il tetto parte dal camminamento, più stretto
                li = S - 2 * 0.5 - 0.9 if not TONDA else S - 1.9
                if TONDA: J = E.tetto(SEME * 10 + 2, os.path.join(PARTI, "tetto"), "cono", manto, li, li, 0.0, {**sc_t, "raggio": li / 2})
                else: J = E.tetto(SEME * 10 + 2, os.path.join(PARTI, "tetto"), "piramide_alta" if tetto == "a_piramide" else "capanna", manto, li, li, 0.0, sc_t)
                aggiungi(E.importa(os.path.join(PARTI, "tetto", "tetto.blend"), E.TETTO_TIENI, E.TETTO_SCARTA, sposta=(0, 0, Hw + 0.02), prefisso="tetto_"))
            tetto_stato = "costruito (da tetto.py)"
        if tetto == "terrazza_piatta" and not ROVINA:                           # torretta della scala che sbuca sul camminamento (Longthorpe)
            ts = 1.7; cx_, cy_ = -h + SP + ts / 2 - 0.1, h - SP - ts / 2 + 0.1; ht_ = 2.4
            for j, (l, A2, B2) in enumerate((("f", (cx_ - ts / 2, cy_ - ts / 2), (cx_ + ts / 2, cy_ - ts / 2)), ("x", (cx_ + ts / 2, cy_ - ts / 2), (cx_ + ts / 2, cy_ + ts / 2)),
                                             ("d", (cx_ + ts / 2, cy_ + ts / 2), (cx_ - ts / 2, cy_ + ts / 2)), ("s", (cx_ - ts / 2, cy_ + ts / 2), (cx_ - ts / 2, cy_ - ts / 2)))):
                apt = [dict(u=ts / 2, z=0.0, w=0.7, h=1.6, testata="dritta", spalla="dritta", ghiera=0.0)] if l == "x" else []
                o_, _ = E.parete(f"torretta_{l}", A2, B2, Hw, piatto(ht_), M, apt, 0.3, SEME * 80 + j, teste=(True, True), interno=False); aggiungi(o_)
            aggiungi(E.blocco_pietra("torretta_copertina", (cx_, cy_, Hw + ht_ + 0.08), ts + 0.12, ts + 0.12, 0.16, M.taglio, SEME * 81))
            stati["torretta"] = "costruito"
        # ---- comignolo ottagonale (Longthorpe) su un lato
        if "camino" in addosso and not ROVINA:
            zc0 = Hw - 0.5; zc1 = (Hw + HP_PAR + 2.6) if coronamento != "tetto_sul_muro" else Hw + S * 0.55 + 0.6
            cxy = (h - SP / 2, float(rr.uniform(-h * 0.5, h * 0.5)))
            prof = [(0.34, 0.0), (0.34, zc1 - zc0 - 0.35), (0.4, zc1 - zc0 - 0.3), (0.4, zc1 - zc0 - 0.18), (0.32, zc1 - zc0 - 0.15), (0.3, zc1 - zc0), (0.2, zc1 - zc0)]
            aggiungi(E.gira("comignolo", prof, (cxy[0], cxy[1], zc0), tuple(lin(np.array(TAGLIO["tinte"][0])) * 0.9), SEME * 90, n=8, ruvido=0.9, rugo=0.01))
            stati["camino"] = "costruito"
        # ---- scala esterna al primo piano (scala.py) o niente
        scala_stato = "non si applica"
        if ingresso != "piano_terra_con_stanga" and porta_a is not None and not TONDA:
            cart = os.path.join(PARTI, "scala"); zt = porta_a["mondo"]["z0"] + porta_a["z"]
            try:
                E.lancia("scala.py", SEME * 10 + 9, cart, {"tipo": "scala_esterna_di_pietra" if ingresso == "primo_piano_con_scala_di_pietra" else "scala_a_gradini_di_legno_ripida",
                                                         "dove": "fuori_lungo_la_facciata", "andamento": "dritta", "lusso": LUS,
                                                         "addosso": "gradini_consumati_al_centro" if VECCHIO > 0.5 else "niente", "altezza": round(zt, 3)})
                ob = E.importa(os.path.join(cart, "scala.blend"), ("",), ("suolo", "terreno"), prefisso="scala_")
                via = [o for o in ob if o.type == "MESH" and (E.ingombro([o])[1][1] > 0.03 or o.name.startswith("scala_muro"))]   # il muro e la porta del modello della scala
                for o in via: bpy.data.objects.remove(o)
                ob = [o for o in ob if o not in via]
                # pianerottolo d'arrivo: il pezzo largo in x che sta alla quota della porta
                cand_ = [(E.ingombro([o]), o) for o in ob if o.type == "MESH"]
                cand_ = [(lh, o) for lh, o in cand_ if abs(float(lh[1][2]) - zt) < 0.12 and float(lh[1][0] - lh[0][0]) > 0.9]
                la, ha = max(cand_, key=lambda c: float(c[0][1][0] - c[0][0][0]))[0] if cand_ else (np.array([1.7, 0, zt]), np.array([3.1, 0, zt]))
                x_porta = float(la[0] + ha[0]) / 2; sz = zt / max(float(ha[2]), 0.5)
                mw = porta_a["mondo"]; t = np.array(mw["t"]); c = np.array(mw["centro"])
                verso = -1.0 if porta_a["u"] > h else 1.0                                 # la scala sale verso la porta dal lato con più muro
                Mx = (mathutils.Matrix.Translation((c[0], c[1], 0)) @ mathutils.Matrix.Rotation(math.atan2(t[1], t[0]), 4, "Z") @
                      mathutils.Matrix.Diagonal((verso, 1, sz, 1)) @ mathutils.Matrix.Translation((-x_porta, 0, 0)))
                for o in ob: o.matrix_world = Mx @ o.matrix_world
                aggiungi(ob); scala_stato = "costruito (scala.py, alzata scalata alla porta alta)"
            except Exception as e:
                scala_stato = f"non costruito ({type(e).__name__})"; print("AVVISO scala", e)
        elif ingresso != "piano_terra_con_stanga" and porta_a is not None:              # tonda: scala di legno appoggiata (pezzi della bottega)
            mw = porta_a["mondo"]; c = np.array(mw["centro"]); n = np.array(mw["n"]); zt = mw["z0"] + porta_a["z"]
            pb = np.array([c[0] + n[0] * 1.6, c[1] + n[1] * 1.6, 0.0]); pt_ = np.array([c[0] + n[0] * 0.15, c[1] + n[1] * 0.15, zt])
            tt = np.array([-n[1], n[0], 0.0])
            for s2 in (-0.25, 0.25): B.palo(pb + tt * s2, 0, 0.05, SEME * 91 + int(s2 * 10), punta=False, scort=True, infisso=0.05, cima=pt_ + tt * s2 + np.array([0, 0, 0.6]))
            for k in range(1, int(zt / 0.3) + 1):
                f = k / (zt / 0.3 + 2); q = pb + (pt_ + np.array([0, 0, 0.6]) - pb) * f; B.trave(q - tt * 0.27, q + tt * 0.27, 0.025, SEME * 92 + k, cortec=False)
            scala_stato = "costruito (scala a pioli della bottega)"
        stati["scala"] = scala_stato
        if "stendardo" in addosso:
            if coronamento == "tetto_sul_muro" and not TONDA: base_s = np.array([0.0, 0.0, Hw + (S / 2 + 0.35) * 1.4])
            else: base_s = np.array([h - 0.5, h - 0.5, Hw + 0.02])
            B.palo(base_s, 3.4, 0.04, SEME * 93, punta=False, scort=True, infisso=0.3); stendardo_cima = base_s + np.array([0, 0, 3.4])
        suolo_e_prato(1.4, caduti)
        ntri = B.scrivi()
        stati["coronamento"] = ", ".join(corona) or "tetto sul muro"
    # ================================================================ stendardo (comune): telo di lana che sventola dall'asta
    if "stendardo" in addosso:
        cp = stendardo_cima - np.array([0, 0, 0.12]); nu_, nv_ = 26, 16
        Uu, Vv = np.meshgrid(np.linspace(0, 1, nu_), np.linspace(0, 1, nv_), indexing="ij")
        lun = float(rr.uniform(1.2, 1.8)); alt = float(rr.uniform(0.6, 0.9)); coda = Uu > 0.75
        X_ = cp[0] + Uu * lun * 0.8; Y_ = cp[1] + Uu * lun * 0.6 * 0 + 0.12 * np.sin(Uu * 7 + SEME) * Uu
        Z_ = cp[2] - Vv * alt * np.where(coda, 1 - (Uu - 0.75) * 2.2 * np.abs(Vv - 0.5) * 2, 1) - 0.15 * Uu ** 1.5
        Vm = np.stack([X_, Y_, Z_], -1).reshape(-1, 3); idx = np.arange(nu_ * nv_).reshape(nu_, nv_)
        Fm = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
        t1 = np.array(REG["stemma"][int(rr.integers(len(REG["stemma"])))]); t2 = np.array([0.85, 0.8, 0.62])
        cm = np.where(((Vv > 0.35) & (Vv < 0.65)).ravel()[:, None], lin(t2), lin(t1)) * (0.85 + 0.15 * np.cos(Uu * 7 + SEME).ravel()[:, None])
        if VECCHIO > 0.6: cm = cm * 0.75 + 0.25 * lin(np.array([0.6, 0.58, 0.52]))
        mt = FR.Maglia("stendardo"); mt.aggiungi(Vm, Fm, np.clip(cm, 0, 1)); mt.aggiungi(Vm + np.array([0, 0.004, 0]), Fm[:, ::-1], np.clip(cm * 0.85, 0, 1))
        mt.scrivi(FR.materiale_vertici("tessuto", 0.95)); ntri += mt.ntri
        stati["stendardo"] = "costruito"

    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, PEZZO + ".blend"))
    shutil.rmtree(PARTI, ignore_errors=True)
    G_ = REG["variabili"]["gruppi"]
    def voce(nome, valore, stato="costruito"): return {"variabile": G_.get(nome, nome), "valore": valore, "stato": stato, "valori_non_costruibili": []}
    st_add = "; ".join(f"{a}: {stati.get(a, 'costruito' if a in ('buche_pontaie', 'stemma') else 'non costruito')}" for a in addosso) or "costruito"
    R.registro["variabili"] = {"tipo": voce("tipo", tipo), "dove": voce("dove", dove, "costruito (vale per la scena: dove la si mette)"), "piani": voce("piani", piani),
                               "ingresso": voce("ingresso", ingresso), "muratura": voce("muratura", muratura, "non si applica" if LEGNO_T else "costruito"),
                               "contrafforti": voce("contrafforti", contrafforti, "non si applica" if LEGNO_T or TONDA else "costruito"),
                               "coronamento": voce("coronamento", coronamento, stati.get("coronamento", "costruito")) if not LEGNO_T else voce("coronamento", coronamento, "non si applica (torre di legno: parapetto di tavole o di tronchi)"), "tetto": voce("tetto", tetto, tetto_stato),
                               "manto": voce("manto", manto, stati.get("manto", tetto_stato) if tetto != "terrazza_piatta" else "non si applica"),
                               "aperture": voce("aperture", aperture, "non si applica" if LEGNO_T else "costruito"), "addosso": voce("addosso", addosso, st_add),
                               "attorno": voce("attorno", attorno), "legno": voce("legno", legno)}
    R.registro["scelte"].update({"tipo": tipo, "dove": dove, "piani": piani, "ingresso": ingresso, "muratura": muratura, "contrafforti": contrafforti, "coronamento": coronamento,
                                 "tetto": tetto, "manto": manto, "aperture": aperture, "addosso": addosso, "attorno": attorno, "legno": legno, "stato": STATO})
    R.registro["misure"].update(misure); R.registro["segni"].update(SEG)
    t_ = lambda s: (s if isinstance(s, str) else ", ".join(s)).replace("_", " ")
    segni = [x for x in (f"parapetto caduto ({', '.join(SEG['parapetto_caduto'])})" if SEG["parapetto_caduto"] else "", "contrafforte staccato" if SEG["contrafforte_staccato"] else "",
                         "piani senza travi" if SEG["piano_senza_travi"] else "", f"{SEG['pali_marci']} palo marcio" if SEG["pali_marci"] else "",
                         f"{SEG['assi_mancanti']} assi mancanti" if SEG["assi_mancanti"] else "") if x]
    righe = [f"{t_(tipo)} · {STATO} · {NP} piani", f"{S:.1f} m di lato, {H:.1f} m · {t_(coronamento)} · tetto {t_(tetto)}" + (f" ({t_(manto)})" if tetto != "terrazza_piatta" else ""),
             (f"{t_(muratura)} · " if not LEGNO_T else f"{t_(legno)} · ") + f"ingresso {t_(ingresso)}" + (f" · {t_(aperture)}" if not LEGNO_T else ""),
             (t_(addosso) + " · " if addosso else "") + (", ".join(segni) if segni else "")]
    json.dump({"seme": SEME, "tipo": tipo, "regole": R.registro, "avvisi": list(R.avvisi), "righe_pezzo": righe, "quad": int(ntri),
               "ingombro_m": [2 * GX, 2 * GX, H + 3.5],
               "agganci": {"origine": "centro della pianta a terra; fronte (porta) verso -y", "lato_m": round(S, 2), "alta_m": round(H, 2), "tonda": TONDA,
                           "porta": {"z": round(porta_a["mondo"]["z0"] + porta_a["z"], 2), "u": round(porta_a["u"], 2)} if (not LEGNO_T and porta_a) else None}},
              open(os.path.join(OUT, PEZZO + ".json"), "w"), indent=1, ensure_ascii=False, default=float)
    print("TORRE OK", tipo, piani, coronamento, tetto, manto, ingresso, aperture, addosso, STATO, "quad", ntri, tetto_stato, SEG)
