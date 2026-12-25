# Posto di guardia (G4 difese del villaggio, 25/12). Uso a sé:  python3 posto_di_guardia.py SEME CARTELLA
#   SCHEDE='{"tipo":"casotto_di_tavole","pareti":"graticcio_e_argilla","arredi":["panca","braciere"]}' -> CARTELLA/posto_di_guardia.blend + .json
# Scheda delle variabili: ricerca-reale/schede-variabili/posto_di_guardia.json; numeri e aggancio in regole/posto_di_guardia.json.
# Stessa fattura della porta e della palizzata (difese_legno.py su forme/recinzione.py). Riuso: tetto da tetto.py (una falda o
# capanna, solo_tetto, con le misure date da qui), braciere da braciere.py (catena degli anelli). Si mette dentro la palizzata,
# accanto alla porta (porta_palizzata.py lo chiama col «dentro»: posto_di_guardia).
# Coordinate: pianta centrata nell'origine, fondo (contro la palizzata) verso +y, davanti aperto verso -y, terreno a z=0.
import math, os, sys, json, subprocess
import numpy as np
from scipy.ndimage import zoom
QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)

if __name__ == "__main__":
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    from porta import _variabile
    from schede import RegoleSchede, fattore_sposta
    from regole import RICERCA, CARTELLA_REGOLE
    from difese_legno import Bottega, FR, lin, smooth
    PEZZO = "posto_di_guardia"
    SEME, OUT = int(sys.argv[-2]), sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
    _sc = json.loads(os.environ.get("SCHEDE", "{}") or "{}")
    R = RegoleSchede(PEZZO, SEME, lusso=_sc.get("lusso"))
    SC = {**R._scelte, **{k: v for k, v in _sc.items() if k != "lusso"}}
    REG = json.load(open(os.path.join(CARTELLA_REGOLE, PEZZO + ".json"), encoding="utf-8"))
    PZ = json.load(open(os.path.join(CARTELLA_REGOLE, "palizzata.json"), encoding="utf-8"))["aggancio"]
    sv = json.load(open(os.path.join(RICERCA, "schede-variabili", PEZZO + ".json"), encoding="utf-8"))
    CM = sv.get("caso_medio", "")
    STATO = (R.usate.get("stato") or {}).get("id", "stato.usato").split(".")[-1]
    if "stato" in SC: STATO = str(SC["stato"]).split(".")[-1]
    contesto = {"V-LUS": R.scale.get("V-LUS"), "V-STA": STATO}
    rr = np.random.default_rng(SEME + 5); USURA = R.cursori.get("usura", 1.0)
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
    def molti(nome, sez, vid):
        if nome in SC: return SC[nome] if isinstance(SC[nome], list) else [SC[nome]]
        return [k for k, f in freq(sez, vid).items() if R.caso(nome + k).random() < f]
    def misura(vid):
        m = next(x for x in sv["sezioni"]["misure"] if x["id"] == vid); lo, hi = m["campo"]
        return float(np.clip(R.caso("m_" + vid).normal(m["moda"], (hi - lo) / 5), lo, hi))

    # ================================================================ scelte (coerenze della scheda)
    tipo = estrai("tipo", "forma_base", "tipo"); pareti = estrai("pareti", "struttura", "pareti")
    if tipo == "garitta_su_pali" and pareti == "graticcio_e_argilla": pareti = "assi_verticali"           # la garitta ha il parapetto di assi
    copertura = estrai("manto", "struttura", "manto")   # «manto»: il gruppo «copertura» va in conflitto con le schede copertura degli studi
    arredi = molti("arredi", "sopra_addosso", "arredi")
    if tipo == "garitta_su_pali": arredi = [a for a in arredi if a not in ("braciere",)]                     # niente fuoco sul tavolato
    fuori = estrai("fuori", "attorno", "fuori"); legno = estrai("legno", "materiali_finitura_decoro", "legno")
    L_ = misura("lungo"); P_ = misura("profondo"); HG = misura("gronda")
    if tipo == "garitta_su_pali": L_ = min(L_, 2.0); P_ = min(P_, 1.8)
    ZP = misura("garitta_piano") if tipo == "garitta_su_pali" else 0.0
    B = Bottega(SEME, legno, STATO)
    ACC = bool(_sc.get("accanto_alla_porta"))                                # dentro la porta: niente suolo e niente prato (li ha la porta)
    SEG = {"pali_marci": 0, "fuliggine": False, "assi_mancanti": 0}
    misure = {"lungo": round(L_, 2), "profondo": round(P_, 2), "gronda": round(HG, 2)}
    FUL = None
    if "braciere" in arredi: SEG["fuliggine"] = True; FUL = (0.15, -0.05, HG + 0.1, 1.1)   # fuliggine sopra il braciere

    falda = tipo == "riparo_addossato"; zb = ZP
    def prendi(script, sc, dove, prefisso, escludi=("suolo", "carte prato", "erba", "terreno", "pavimento")):
        tmp = os.path.join(OUT, "_" + prefisso); os.makedirs(tmp, exist_ok=True)
        try:
            subprocess.run([sys.executable, os.path.join(QUI, script), str(SEME + 7), tmp], env={**os.environ, "SCHEDE": json.dumps(sc)}, check=True, timeout=1200, capture_output=True)
            nome_b = os.path.splitext(script)[0] + ".blend"
            with bpy.data.libraries.load(os.path.join(tmp, nome_b)) as (src, dst): dst.objects = [n for n in src.objects if n not in escludi and not n.startswith(("Camera", "Light", "suolo", "pavimento", "terreno", "muro"))]
            for o in dst.objects:
                if o is None: continue
                bpy.context.scene.collection.objects.link(o); o.location = (o.location[0] + dove[0], o.location[1] + dove[1], o.location[2] + dove[2]); o.rotation_euler[2] += dove[3]
                o.name = prefisso + "_" + o.name.replace(" ", "_")
            return "costruito (da " + script + ")"
        except Exception as e:
            return f"non costruito ({type(e).__name__})"
    cop_t = {"scandole": "scandole", "paglia": "paglia", "canna": "canna", "corteccia": "corteccia"}[copertura]
    sc_t = {"forma": "una_falda" if falda else "capanna", "lungo": L_ + 0.1, "profondo": P_ + 0.1, "muri_alti": zb + HG, "solo_tetto": True, "copertura": cop_t, "attorno": "niente", "sul_tetto": "niente",
            "colmo": {"paglia": "avvolto_di_paglia", "canna": "avvolto_di_paglia"}.get(cop_t, "tavole"), "bordo_del_timpano": "tavola_di_bordo",
            "superficie": "pulito" if STATO == "nuovo" else ("muschio" if STATO == "vecchio" else ("pezzi_mancanti" if STATO == "in_rovina" else "licheni")), "stato": "stato." + STATO}
    tetto_stato = prendi("tetto.py", sc_t, (0.0, 0.0, 0.0, 0.0), "tetto")
    try: PEND_T = float(json.load(open(os.path.join(OUT, "_tetto", "tetto.json"), encoding="utf-8"))["regole"]["misure"]["pendenza"])
    except Exception: PEND_T = 30.0
    misure["pendenza_tetto"] = PEND_T
    # ================================================================ struttura: pali agli angoli (e in mezzo se lungo), dormienti, catene
    x0, x1, y0, y1 = -L_ / 2, L_ / 2, -P_ / 2, P_ / 2
    falda = tipo == "riparo_addossato"
    hf, hb = (HG, HG + (P_ + 0.05) * math.tan(math.radians(PEND_T)) - 0.03) if falda else (HG, HG)    # una falda: alto contro la palizzata, con la pendenza vera del manto (tetto.py)
    zb = ZP                                                                   # base della cassa (garitta: sul piano alto)
    xs_p = [x0, x1] if L_ < 2.6 else [x0, 0.0, x1]
    marcio_i = int(rr.integers(0, 4)) if STATO in ("vecchio", "in_rovina") and rr.random() < 0.6 * USURA else -1
    k = 0
    for xx in xs_p:
        for yy, hh in ((y0, hf), (y1, hb)):
            if tipo == "garitta_su_pali" and xx == 0.0: continue
            mar = 0.85 if k == marcio_i else 0.3 * B.VECCHIO; SEG["pali_marci"] += int(k == marcio_i)
            B.palo([xx, yy, 0.0], zb + hh + 0.05, 0.075 if tipo != "garitta_su_pali" else 0.1, SEME * 3 + k, punta=False, scort=True, marcio=mar, infisso=0.6); k += 1
    for yy, hh in ((y0, hf), (y1, hb)): B.trave([x0 - 0.15, yy, zb + hh], [x1 + 0.15, yy, zb + hh], 0.07, SEME * 4 + int(yy * 10), cortec=False)
    for xx in xs_p: B.trave([xx, y0 - 0.1, zb + hf + 0.02], [xx, y1 + 0.1, zb + hb + 0.02], 0.06, SEME * 5 + int(xx * 10), cortec=False)
    for xx in (x0, x1):                                                       # saette agli angoli
        B.traversa([xx, y0, zb + hf - 0.6], [xx, y0 + 0.5, zb + hf - 0.03], 0.04, SEME * 6 + int(xx * 10)); B.traversa([xx, y1, zb + hb - 0.6], [xx, y1 - 0.5, zb + hb - 0.03], 0.04, SEME * 7 + int(xx * 10))
    if tipo == "garitta_su_pali":                                             # piano di tavole, croci fra i pali, scala
        for yy in (y0, y1): B.trave([x0 - 0.2, yy, ZP - 0.08], [x1 + 0.2, yy, ZP - 0.08], 0.1, SEME * 8 + int(yy * 10), cortec=False)
        for j, xx in enumerate(np.linspace(x0 - 0.15, x1 + 0.15, int((L_ + 0.3) / 0.21))): B.asse([xx, y0 - 0.2, ZP], P_ + 0.4, 0.2, 0.045, SEME * 9 + j, (0, 1, 0), (1, 0, 0))
        for xx in (x0, x1):
            B.traversa([xx + 0.02, y0, 0.3], [xx + 0.02, y1, ZP - 0.25], 0.05, SEME * 10 + int(xx * 10)); B.traversa([xx + 0.02, y1, 0.3], [xx + 0.02, y0, ZP - 0.25], 0.05, SEME * 11 + int(xx * 10))
        yl0 = y0 - 1.3
        for s2 in (-0.22, 0.22): B.palo([s2, yl0, 0.0], 0, 0.045, SEME * 12 + int(s2 * 10), punta=False, scort=True, infisso=0.02, cima=[s2, y0 - 0.05, ZP + 0.6])
        nst = int(ZP / 0.3)
        for j in range(1, nst + 1):
            f = j / (nst + 0.6); B.trave([-0.26, yl0 + (y0 - 0.05 - yl0) * f, (ZP + 0.6) * f], [0.26, yl0 + (y0 - 0.05 - yl0) * f, (ZP + 0.6) * f], 0.025, SEME * 13 + j, cortec=False)
        misure["piano"] = round(ZP, 2)

    # ================================================================ pareti
    def lato_pareti():                                                        # quali lati sono chiusi: riparo e casotto chiusi su tre lati (fondo e fianchi)
        if tipo == "riparo_addossato": return ["fondo", "s", "x"]
        if tipo == "casotto_di_tavole": return ["fondo", "s", "x", "fronte_porta"]
        return ["fondo", "s", "x", "fronte"]                                   # garitta: parapetto su quattro lati
    if pareti != "aperta":
        for lato in lato_pareti():
            if lato in ("fondo", "fronte", "fronte_porta"):
                yy = y1 if lato == "fondo" else y0; a0, a1 = x0, x1; hh_ = hb if lato == "fondo" else hf
            else:
                xx = x0 if lato == "s" else x1; a0, a1 = y0, y1
            alto = (1.15 if tipo == "garitta_su_pali" else None)
            if pareti == "assi_verticali":
                nn = int((a1 - a0) / 0.2) + 1
                for j, a in enumerate(np.linspace(a0 + 0.1, a1 - 0.1, nn)):
                    if lato == "fronte_porta" and abs(a - (x0 + L_ * 0.62)) < 0.42: continue      # vano della porta
                    if tipo == "garitta_su_pali" and lato != "fondo" and j % 5 == 2: continue      # feritoie
                    if STATO == "in_rovina" and rr.random() < 0.08 * USURA: SEG["assi_mancanti"] += 1; continue
                    if lato in ("fondo", "fronte", "fronte_porta"): c0 = [a, yy + (0.08 if lato == "fondo" else -0.08), zb + 0.02]; ld = (1, 0, 0); hh_ = alto or (hb if lato == "fondo" else hf) - 0.05
                    else: c0 = [xx + (-0.08 if lato == "s" else 0.08), a, zb + 0.02]; ld = (0, 1, 0); hh_ = alto or (hf + (hb - hf) * (a - y0) / P_) - 0.05
                    B.asse(c0, hh_ * float(rr.uniform(0.985, 1.0)), 0.19, 0.03, SEME * 20 + j + sum(map(ord, lato)) % 97, (0, 0, 1), ld, punta="piatta", spacco=0.1 * B.VECCHIO, piede=0.0, fuliggine=FUL)
            else:                                                             # graticcio di verghe intonacato d'argilla, con le verghe che si vedono dove l'argilla è caduta
                hh0 = (hb if lato == "fondo" else hf) - 0.08
                if lato in ("fondo", "fronte_porta"):
                    U_ = np.linspace(a0, a1, 40); Z_ = np.linspace(zb + 0.05, zb + hh0, 30)
                else:
                    U_ = np.linspace(a0, a1, 30); Z_ = np.linspace(zb + 0.05, zb + hf - 0.08, 30)
                Uu, Zz = np.meshgrid(U_, Z_, indexing="ij")
                if lato == "fronte_porta":
                    porta = (np.abs(Uu - (x0 + L_ * 0.62)) < 0.4) & (Zz < zb + min(1.75, hf - 0.15))
                else: porta = np.zeros_like(Uu, bool)
                if lato not in ("fondo", "fronte_porta"): Zz = np.minimum(Zz, zb + hf + (hb - hf) * (Uu - y0) / P_ - 0.08)
                n_ = FR.rumore3(np.stack([Uu.ravel(), Zz.ravel(), np.zeros(Uu.size)], 1), 3.0, 4, SEME + sum(map(ord, lato)) % 50).reshape(Uu.shape)
                caduta = (n_ > 0.55 - 0.25 * B.VECCHIO) & (Zz < zb + 1.2)            # argilla caduta in basso (pioggia e urti): si vede il graticcio
                spess = 0.035 + 0.008 * n_
                if lato in ("fondo", "fronte_porta"):
                    yy = y1 + 0.02 if lato == "fondo" else y0 - 0.02; Vg = np.stack([Uu, np.full_like(Uu, yy) + np.where(lato == "fondo", 1, -1) * 0 + spess * (1 if lato == "fondo" else -1) * 0.5, Zz], -1)
                else:
                    xx = x0 - 0.02 if lato == "s" else x1 + 0.02; Vg = np.stack([np.full_like(Uu, xx) + spess * (-0.5 if lato == "s" else 0.5), Uu, Zz], -1)
                nu_, nv_ = Uu.shape; idx = np.arange(nu_ * nv_).reshape(nu_, nv_)
                Fq = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
                tolto = (caduta | porta).ravel(); keepf = ~tolto[Fq].any(1)
                C = B.tinta(Vg.reshape(-1, 3), SEME + 7, fuliggine=FUL) * lin([1.0, 0.98, 0.95])
                B.G("argilla").aggiungi(Vg.reshape(-1, 3), Fq[keepf], C, Vg.reshape(-1, 3)[:, [0 if lato not in ("s", "x") else 1, 2]] / 0.6)
                # pali del graticcio e verghe intrecciate (visibili nei buchi, fanno anche il bordo)
                pal = np.linspace(a0 + 0.12, a1 - 0.12, max(3, int((a1 - a0) / 0.35)))
                for j, a in enumerate(pal):
                    if lato == "fronte_porta" and abs(a - (x0 + L_ * 0.62)) < 0.4: continue
                    top_ = zb + (hh0 if lato in ("fondo", "fronte_porta") else hf + (hb - hf) * (a - y0) / P_ - 0.1)
                    p0 = [a, y1 + 0.02, zb] if lato == "fondo" else ([a, y0 - 0.02, zb] if lato == "fronte_porta" else [x0 - 0.02 if lato == "s" else x1 + 0.02, a, zb])
                    B.palo(p0, top_ - zb, 0.022, SEME * 30 + j + sum(map(ord, lato)) % 40, punta=False, infisso=0.05)
                for i, zv in enumerate(np.arange(zb + 0.15, zb + 1.2, 0.07)):
                    aa = np.linspace(a0 + 0.05, a1 - 0.05, 50); ww = 0.02 * np.sin((aa - pal[0]) / (pal[1] - pal[0]) * math.pi + (i % 2) * math.pi)
                    if lato == "fondo": Pv = np.stack([aa, y1 + 0.02 + ww, np.full_like(aa, zv)], -1)
                    elif lato == "fronte_porta":
                        Pv = np.stack([aa, y0 - 0.02 + ww, np.full_like(aa, zv)], -1); Pv = Pv[np.abs(aa - (x0 + L_ * 0.62)) > 0.42] if zv < zb + 1.75 else Pv
                    else: Pv = np.stack([np.full_like(aa, x0 - 0.02 if lato == "s" else x1 + 0.02) + ww, aa, np.full_like(aa, zv)], -1)
                    if len(Pv) < 4: continue
                    V, F, U, info = FR.verga(Pv, 0.011, 0.008, SEME * 31 + i + sum(map(ord, lato)) % 40, lati=5); B.G("verghe").aggiungi(V, F, B.tinta(V, SEME + i), U)
        if tipo == "casotto_di_tavole":                                       # stipiti del vano della porta
            for s2 in (-1, 1): B.palo([x0 + L_ * 0.62 + s2 * 0.42, y0 - 0.02, 0.0], min(1.8, hf - 0.05), 0.05, SEME * 40 + s2, punta=False, scort=True, infisso=0.3)
            B.trave([x0 + L_ * 0.62 - 0.55, y0 - 0.02, min(1.82, hf - 0.03)], [x0 + L_ * 0.62 + 0.55, y0 - 0.02, min(1.82, hf - 0.03)], 0.05, SEME * 41, cortec=False)

    # ================================================================ arredi
    zfl = zb
    if "panca" in arredi:                                                     # panca di tavolone su due ceppi, contro il fondo
        yp = y1 - 0.32 if tipo != "garitta_su_pali" else y1 - 0.25; lp = min(L_ - 0.4, 1.8)
        for s2 in (-1, 1): B.palo([s2 * (lp / 2 - 0.2), yp, zfl], 0.4, 0.13, SEME * 50 + s2, punta=False, scort=False, infisso=0.0)
        B.asse([-lp / 2, yp, zfl + 0.42], lp, 0.3, 0.06, SEME * 51, (1, 0, 0), (0, 1, 0), spacco=0.1, piede=zfl)
    if "rastrelliera_di_lance" in arredi:                                     # rastrelliera sul fianco: due traverse con le tacche, 2-4 lance e un'alabarda
        xr = x0 + 0.12 if "panca" in arredi else x1 - 0.12; sgn = 1 if xr < 0 else -1
        for zr in (zfl + 0.35, zfl + 1.45): B.trave([xr, y0 + 0.35, zr], [xr, y1 - 0.2, zr], 0.035, SEME * 52 + int(zr * 10), cortec=False)
        nl_ = int(rr.integers(2, 5))
        for j, yy in enumerate(np.linspace(y0 + 0.45, y1 - 0.3, nl_ + 1)):
            Hl = float(rr.uniform(2.0, 2.6)); top = np.array([xr + sgn * 0.08, yy + float(rr.normal(0, 0.03)), zfl + min(Hl, (hf if falda else hf) + 0.3)])
            base = np.array([xr + sgn * 0.22, yy, zfl + 0.02]); d = top - base; Hl = float(np.linalg.norm(d)); d /= Hl
            V, F, U, info = FR.palo_tondo(base, top, 0.016, SEME * 53 + j, lati=8, taglio="segato", storto=0.004, tile=(0.2, 0.6))
            B.metti(V, F, U, info, "fibra", "testa", SEME * 53 + j)
            if j == nl_:                                                      # alabarda: scure, punta e becco
                c = top + d * 0.02; n_ = np.cross(d, [1, 0, 0]); n_ /= np.linalg.norm(n_)
                B.ferro_piatto(c, 0.32, 0.03, 0.006, SEME * 54, tuple(d), tuple(n_), punta="lancia")
                B.ferro_piatto(c + d * 0.04 - n_ * 0.02, 0.22, 0.18, 0.006, SEME * 55, tuple(d), tuple(n_), punta="tonda")
            else:                                                             # lancia: punta a foglia col cannone
                B.ferro_piatto(top - d * 0.06, 0.32, 0.045, 0.007, SEME * 56 + j, tuple(d), (1, 0, 0) if abs(d[0]) < 0.9 else (0, 1, 0), punta="lancia")
                B.anello(top - d * 0.05, 0.019, 0.006, tuple(d), SEME * 57 + j, n=10)
    if "scudo_appeso" in arredi:                                              # scudo tondo di assi col bordo di cuoio e l'umbone
        cs = np.array([x0 + L_ * 0.3, y1 - 0.08 + (0.03 if pareti == "aperta" else 0), zfl + 1.45]); Rs = float(rr.uniform(0.3, 0.4))
        V, F, U, info = FR.palo_tondo(cs - np.array([0, 0.012, 0]), cs + np.array([0, 0.012, 0]), Rs, SEME * 58, lati=28, taglio="segato", storto=0.0, tile=(0.5, 0.5))
        tinte = [lin(c) for c in REG["tinte"]["scudo"]]; t1, t2 = tinte[int(rr.integers(len(tinte)))], tinte[int(rr.integers(len(tinte)))]
        mezzo = (V[:, 0] - cs[0]) * (1 if rr.random() < 0.5 else 0) + (V[:, 2] - cs[2]) * (1 if rr.random() < 0.5 else 0.0001)
        Cs = np.where((mezzo > 0)[:, None], t1, t2) * (0.85 + 0.15 * FR.rumore3(V, 8, 3, SEME))[:, None]
        sc_ = smooth(0.5, 0.95, FR.rumore3(V, 10, 4, SEME + 1)) * (0.3 + 0.6 * B.VECCHIO); Cs = Cs * (1 - sc_[:, None]) + lin([0.45, 0.36, 0.25]) * sc_[:, None]   # pittura scrostata, si vede il legno
        B.G("scudo").aggiungi(V, F, Cs)
        B.anello(cs - np.array([0, 0.012, 0]), Rs, 0.012, (0, 1, 0), SEME * 59, n=36, colore=(0.24, 0.16, 0.09), mat="cuoio")
        V, F, _ = FR.blocco((0.13, 0.13, 0.07), 3, SEME * 60, spigolo=0.9, rumore=0.02, fratture=0); V = V[:, [0, 2, 1]] * np.array([1, -1, 1]) + cs - np.array([0, 0.045, 0])
        B.G("ferro").aggiungi(V, F, lin([0.2, 0.18, 0.16]) * np.ones((len(V), 3)))
        B.trave(cs + np.array([0, -0.01, Rs + 0.05]), cs + np.array([0, 0.12, Rs + 0.05]), 0.012, SEME * 61, cortec=False)                # piolo
    if "corno_appeso" in arredi:                                              # corno di bue per l'allarme, appeso al piolo con la cinghia
        cp = np.array([x1 - 0.2, y0 + 0.05, zfl + hf - 0.35]); B.trave(cp, cp + np.array([0, 0.12, 0]), 0.012, SEME * 62, cortec=False)
        t = np.linspace(0, 1, 30); Pc = cp + np.stack([0.05 * np.sin(t * 2.2), -0.04 - 0.02 * t, -0.15 - 0.22 * t + 0.08 * t ** 2], -1)
        V, F, info = FR.tubo(Pc, 0.012 + 0.04 * t ** 1.4, 10); Cc = lin([0.85, 0.78, 0.6]) * (1 - 0.6 * t[np.arange(len(V)) // 10 % 30, None] ** 3) + 0
        B.G("corno").aggiungi(V, F, np.clip(Cc, 0, 1))
        B.anello(cp + np.array([0, -0.04, -0.12]), 0.12, 0.006, (1, 0, 0), SEME * 63, colore=(0.3, 0.2, 0.12), mat="cuoio")
    if "mantello_al_piolo" in arredi:                                         # mantello di lana appeso: telo che cade con le pieghe
        cp = np.array([x0 + 0.3, y1 - 0.06, zfl + 1.7]); B.trave(cp, cp + np.array([0, -0.12, 0]), 0.012, SEME * 64, cortec=False)
        uu = np.linspace(-1, 1, 22); vv = np.linspace(0, 1, 30); Uu, Vv = np.meshgrid(uu, vv, indexing="ij")
        larg = 0.08 + 0.32 * Vv ** 0.7; X_ = cp[0] + Uu * larg; Z_ = cp[2] - 0.02 - Vv * 1.15
        Y_ = cp[1] - 0.1 - 0.05 * Vv + 0.035 * np.cos(Uu * 7 + Vv * 2) * Vv - 0.04 * (1 - Uu ** 2) * Vv
        Vm = np.stack([X_, Y_, Z_], -1).reshape(-1, 3); nu_, nv_ = Uu.shape; idx = np.arange(nu_ * nv_).reshape(nu_, nv_)
        Fm = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
        cm = lin(REG["tinte"]["mantello"][int(rr.integers(len(REG["tinte"]["mantello"])))]) * (0.85 + 0.15 * np.cos(Uu * 7 + Vv * 2).ravel()[:, None] * 0.5 + 0.1 * FR.rumore3(Vm, 20, 3, SEME)[:, None])
        B.G("tessuto").aggiungi(Vm, Fm, np.clip(cm, 0, 1)); B.G("tessuto").aggiungi(Vm + np.array([0, 0.006, 0]), Fm[:, ::-1], np.clip(cm * 0.8, 0, 1))
    braciere_stato = "non si applica"
    # ================================================================ fuori
    if fuori == "ceppo_e_secchio":
        B.palo([x1 + 0.55, y0 + 0.3, 0.0], 0.45, 0.2, SEME * 70, punta=False, infisso=0.0)
        c = np.array([x1 + 0.6, y0 - 0.35, 0.0])
        for j, a in enumerate(np.linspace(0, 2 * math.pi, 14, endpoint=False)):
            d = np.array([math.cos(a), math.sin(a), 0]); B.asse(c + d * 0.15, 0.32, 0.068, 0.014, SEME * 71 + j, (d[0] * 0.08, d[1] * 0.08, 1), (-d[1], d[0], 0))
        for z_ in (0.07, 0.25): B.anello(c + np.array([0, 0, z_]), 0.158 + (z_ - 0.07) * 0.06, 0.008, (0, 0, 1), SEME * 72 + int(z_ * 10), n=20)
    legna_stato = "non si applica"
    if fuori == "legna_accatastata":                                        # catasta da legna.py (catena degli anelli), al fianco, girata lungo y
        legna_stato = prendi("legna.py", {"forma": "catasta_contro_il_muro", "pezzatura": "ciocchi_spaccati", "copertura": "nessuna", "base": "su_traversi", "sopra": "niente", "posizione": "cortile"},
                             (x0 - 0.5, 0.0, 0.0, math.pi / 2), "legna")
    # ================================================================ suolo (solo a sé)
    if not ACC:
        GX, GY = L_ / 2 + 1.6, P_ / 2 + 1.6 + (1.3 if tipo == "garitta_su_pali" else 0)
        D = 0.05; xs_ = np.arange(-GX, GX + D / 2, D); ys_ = np.arange(-GY, GY + D / 2, D); Xg, Yg = np.meshgrid(xs_, ys_, indexing="ij")
        Zg = 0.02 * np.sin(Xg * 1.3 + SEME) * np.cos(Yg * 0.9); nu_, nv_ = Xg.shape; idx = np.arange(nu_ * nv_).reshape(nu_, nv_)
        Fq = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4); Vt = np.stack([Xg, Yg, Zg - 0.01], -1).reshape(-1, 3)
        nudo = smooth(0.7, 0.0, np.maximum(np.abs(Xg) - L_ / 2, np.abs(Yg) - P_ / 2)) * (0.8 + 0.2 * FR.rumore3(Vt, 2, 3, SEME).reshape(Xg.shape))
        RC = B.RC; COL = lin(RC["tinte"]["erba"]) * (1 - nudo[..., None]) + lin(RC["tinte"]["terra"]) * nudo[..., None]
        COL = COL * (0.9 + 0.1 * FR.rumore3(Vt, 5, 3, SEME + 1).reshape(Xg.shape)[..., None])
        ms = FR.Maglia("suolo"); ms.aggiungi(Vt, Fq, COL.reshape(-1, 3)); ms.scrivi(FR.materiale_vertici("suolo", 0.95))
        PR = RC["prato"]; gx, gy = np.meshgrid(np.arange(-GX + 0.1, GX - 0.1, PR["passo_m"]), np.arange(-GY + 0.1, GY - 0.1, PR["passo_m"]), indexing="ij")
        gx = (gx + rr.uniform(-0.45, 0.45, gx.shape) * PR["passo_m"]).ravel(); gy = (gy + rr.uniform(-0.45, 0.45, gy.shape) * PR["passo_m"]).ravel()
        ok = (np.abs(gx) > L_ / 2 + 0.15) | (np.abs(gy) > P_ / 2 + 0.15); gx, gy = gx[ok], gy[ok]
        FR.carte_da_tela("prato", FR.tela_erba(SEME + 61, RC["tinte"]["erba_ciuffo"], [0.66, 0.6, 0.4], quota_secco=0.2, fiori=PR["fiori"]),
                         FR.quad_incrociati(gx, gy, np.zeros(len(gx)), rr.uniform(*PR["alta_m"]["falciata"], len(gx)) * 1.4, PR["largo_m"], SEME + 62))
    ntri = B.scrivi()

    # ================================================================ pezzi presi da altri generatori: tetto (tetto.py), braciere (braciere.py)
    if "braciere" in arredi:
        braciere_stato = prendi("braciere.py", {"tipo": REG["braciere_tipo"], "acceso": ["spento", "braci", "fiamma"][int(rr.integers(3))]}, (0.15, -0.05, 0.0, 0.0), "braciere")
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, PEZZO + ".blend"))
    G_ = REG["variabili"]["gruppi"]
    def voce(nome, valore, stato="costruito"): return {"variabile": G_.get(nome, nome), "valore": valore, "stato": stato, "valori_non_costruibili": []}
    st_ar = "costruito" if "braciere" not in arredi else ("costruito; braciere " + braciere_stato)
    R.registro["variabili"] = {"tipo": voce("tipo", tipo), "pareti": voce("pareti", pareti), "manto": voce("manto", copertura, tetto_stato), "arredi": voce("arredi", arredi, st_ar),
                               "fuori": voce("fuori", fuori, legna_stato if fuori == "legna_accatastata" else "costruito"), "legno": voce("legno", legno)}
    R.registro["scelte"].update({"tipo": tipo, "pareti": pareti, "manto": copertura, "arredi": arredi, "fuori": fuori, "legno": legno, "stato": STATO})
    R.registro["misure"].update(misure); R.registro["segni"].update(SEG)
    t_ = lambda s: (s if isinstance(s, str) else ", ".join(s)).replace("_", " ")
    righe = [f"{t_(tipo)} · {STATO} · {t_(legno)}", f"{L_:.1f} × {P_:.1f} m, gronda {HG:.1f} m · pareti {t_(pareti)} · tetto {t_(copertura)}",
             t_(arredi) + (f" · fuori: {t_(fuori)}" if fuori != "niente" else ""),
             ", ".join(x for x in (f"{SEG['pali_marci']} palo marcio" if SEG["pali_marci"] else "", "fuliggine" if SEG["fuliggine"] else "", f"{SEG['assi_mancanti']} assi mancanti" if SEG["assi_mancanti"] else "") if x)]
    json.dump({"seme": SEME, "tipo": tipo, "regole": R.registro, "avvisi": list(R.avvisi), "righe_pezzo": righe, "quad": int(ntri),
               "ingombro_m": [L_ + 1.0, P_ + 1.0 + (1.3 if tipo == "garitta_su_pali" else 0), zb + hb + 1.2],
               "agganci": {"origine": "centro della pianta a terra; fondo verso +y (contro la palizzata), davanti verso -y", "lungo_m": round(L_, 2), "profondo_m": round(P_, 2)}},
              open(os.path.join(OUT, PEZZO + ".json"), "w"), indent=1, ensure_ascii=False, default=float)
    print("GUARDIA OK", tipo, pareti, copertura, arredi, fuori, legno, STATO, "quad", ntri, tetto_stato, braciere_stato)
