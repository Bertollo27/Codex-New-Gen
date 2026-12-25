# Campane di chiesa col loro supporto (G4 luoghi sacri, villaggio medievale, 25/12).
# Uso a sé:  python3 campana.py SEME CARTELLA    (SCHEDE='{"supporto":"campanile_a_vela","numero":"due"}', SOLO_PEZZO=1 solo campane, ceppi e ruote, senza supporto)
#   -> CARTELLA/campana.blend + .json (scelte, misure, variabili con stato, segni, righe, agganci per la chiesa: luce minima, asse, ingombro)
# Struttura minima di una campana: corpo a tornio (profilo gotico o ad alveare, labbro spesso 1/12-1/15 del diametro), cordoni,
# fascia con la scritta a lettere rilevate o croce e marchio, corona (sei anse o ansa unica), battaglio di ferro; ceppo di quercia
# con staffe e perni, mezza ruota o leva o martello, corda. Supporto: vela di pietra con le luci ad arco, castello in torre,
# castello a terra col tettuccio, trave sul tetto.
# Caso vero di riferimento: V&A O58550, campana di Steeple (Essex), ca. 1400: 63,5 cm di bocca, 62,7 cm alta, 150 kg, cordoni a tre
# linee, scritta gotica rilevata, croce in un rombo e scudo del fonditore, ansa tonda; crepa verticale dalla bocca.
# Coordinate: asse delle campane lungo X, la corda scende sul davanti (-Y); pavimento del supporto a z = 0.
import math, os, sys, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# lettere gotiche semplificate (5 × 7, colonna per colonna dal basso): bastano per le scritte delle campane
FONT = {
    "A": ["0111111", "1001000", "1001000", "1001000", "0111111"], "V": ["0011111", "0100000", "1000000", "0100000", "0011111"],
    "E": ["1111111", "1001001", "1001001", "1001001", "1000001"], "M": ["1111111", "0000010", "0001100", "0000010", "1111111"],
    "R": ["1111111", "0001001", "0011001", "0101001", "1000110"], "I": ["0000000", "1000001", "1111111", "1000001", "0000000"],
    "S": ["1000110", "1001001", "1001001", "1001001", "0110001"], "C": ["0111110", "1000001", "1000001", "1000001", "0100010"],
    "N": ["1111111", "0000100", "0001000", "0010000", "1111111"], "T": ["0000001", "0000001", "1111111", "0000001", "0000001"],
    "G": ["0111110", "1000001", "1001001", "1001001", "0111010"], "L": ["1111111", "1000000", "1000000", "1000000", "1000000"],
    "P": ["1111111", "0001001", "0001001", "0001001", "0000110"], "D": ["1111111", "1000001", "1000001", "0100010", "0011100"],
    "O": ["0111110", "1000001", "1000001", "1000001", "0111110"], "U": ["0111111", "1000000", "1000000", "1000000", "0111111"],
    "B": ["1111111", "1001001", "1001001", "1001001", "0110110"], "J": ["0100000", "1000000", "1000001", "0111111", "0000001"],
    "H": ["1111111", "0001000", "0001000", "0001000", "1111111"], " ": ["0000000"] * 3, "+": ["0001000", "0001000", "0111110", "0001000", "0001000"],
}
SCRITTE = ["+ AVE MARIA GRATIA PLENA", "+ SCA JULIANA", "+ VOCO VIVOS", "+ SANCTE PETRE ORA PRO NOBIS", "+ IHC NAZARENUS"]

if __name__ == "__main__":
    import bpy, bmesh
    bpy.ops.wm.read_factory_settings(use_empty=True)
    import legno as LG
    from legno import rumore, smooth, mescola, lin
    import pietra_lavorata as PL
    from pietra_lavorata import parte, cubo, sfera, cil, tornio, unito, anello, rumore_valori
    from muro import faccia
    from porta import lastra, _variabile, profilo, dentro
    from schede import RegoleSchede, fattore_sposta
    from regole import RICERCA, CARTELLA_REGOLE
    PEZZO = "campana"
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

    # ================================================================ scelte e coerenze
    supporto = estrai("supporto", "forma_base", "supporto"); prof_t = estrai("profilo", "forma_base", "profilo")
    numero = estrai("numero", "struttura", "numero", escludi=("tre",) if supporto in ("campanile_a_vela",) else (("due", "tre") if supporto == "trave_sul_tetto" else ()))
    NB = {"una": 1, "due": 2, "tre": 3}[numero]
    appesa = estrai("appesa", "struttura", "appesa"); corona = estrai("corona", "struttura", "corona")
    cordoni = estrai("cordoni", "struttura", "cordoni"); battaglio = estrai("battaglio", "struttura", "battaglio")
    corda = estrai("corda", "sopra_addosso", "corda"); scritta = estrai("scritta", "sopra_addosso", "scritta")
    posto = estrai("posto", "attorno", "posto"); segni_att = estrai("segni_attorno", "attorno", "segni_attorno")
    bronzo = SC.get("bronzo") or estrai("bronzo", "materiali_finitura_decoro", "bronzo")
    legno_id = estrai("legno_ceppo", "materiali_finitura_decoro", "legno_ceppo")
    LG.imposta(SEME, R.cursori, PL.materiale("legno-" + legno_id)); PI = PL.materiale("pietra-calcare-chiaro" if SEME % 3 else "pietra-arenaria-bruna")
    rr = R.caso("dettagli")
    D0 = R.misura("diametro_bocca"); HD = R.misura("altezza_su_diametro"); TL = R.misura("labbro_su_diametro"); KM = R.misura("massa_su_diametro_cubo")
    if supporto == "campanile_a_vela": D0 = min(D0, 0.7)                      # coerenza: a vela solo fino a 0,7 m
    if supporto == "trave_sul_tetto": D0 = min(D0, 0.45)
    if prof_t == "alveare_alto": HD = max(HD, 0.9)
    DS = [D0 * (5 / 6) ** i for i in range(NB)]                                  # campane scalate (note diverse)
    CREPA = R.segno("crepa_dalla_bocca"); CONS = R.segno("labbro_consumato") or 0.0
    misure = {"diametro_bocca": [round(d, 3) for d in DS], "altezza_su_diametro": round(HD, 3), "labbro_su_diametro": round(TL, 3),
              "massa_kg": [round(KM * d ** 3) for d in DS]}
    PATINA = lin(np.array(TIN["verderame"])); BR = lin(np.array(TIN["bronzo_bruno" if bronzo == "bruno" else "bronzo_patina"]))
    FERRO = lin(np.array([0.16, 0.15, 0.14])); RUGGINE = lin(np.array([0.42, 0.22, 0.1]))
    testo = SCRITTE[int(rr.integers(len(SCRITTE)))]

    # ================================================================ profilo della campana (r/D, z/D), dal labbro alla testa
    if prof_t == "gotico":
        OUTR = [(0.0, 0.5), (0.018, 0.502), (0.05, 0.492), (0.1, 0.455), (0.16, 0.41), (0.24, 0.37), (0.34, 0.34), (0.46, 0.318), (0.58, 0.302),
                (0.66, 0.292), (0.7, 0.282), (0.73, 0.262), (0.755, 0.225), (0.77, 0.15), (0.775, 0.0)]
    else:   # alveare: più alta, labbro poco svasato
        OUTR = [(0.0, 0.5), (0.02, 0.5), (0.08, 0.475), (0.2, 0.43), (0.35, 0.4), (0.5, 0.38), (0.65, 0.365), (0.8, 0.35), (0.88, 0.33),
                (0.93, 0.29), (0.96, 0.21), (0.975, 0.1), (0.98, 0.0)]
    kz = HD / OUTR[-1][0]
    OUTR = [(z * kz, r) for z, r in OUTR]
    def spessore(z):     # spessore relativo: massimo al labbro (dove batte il battaglio), sottile in vita, più grosso in testa
        return TL * np.interp(z / HD, [0, 0.03, 0.12, 0.25, 0.5, 0.85, 1.0], [0.55, 1.0, 0.9, 0.45, 0.3, 0.36, 0.5])

    def corpo(D):
        """Sezione chiusa (z, r) per il tornio: fuori dal labbro alla testa, poi dentro dalla testa al labbro (spessore radiale)."""
        out = [(z * D, r * D) for z, r in OUTR]
        zt = out[-1][0] - spessore(OUTR[-1][0]) * D
        inn = [(zt, 0.0)]
        for z, r in reversed(OUTR[:-1]):
            if r < 0.08: continue
            th = spessore(z); inn.append((min(z * D, zt), max(r - th, 0.03) * D))
        return out + inn, zt

    def raggio_esterno(D, z):
        zs = np.array([p[0] for p in OUTR]) * D; rs = np.array([p[1] for p in OUTR]) * D; return np.interp(z, zs, rs)

    # fasce dei cordoni (in frazione dell'altezza) e fascia della scritta
    Z_CORD = [0.02, 0.1, 0.6, 0.69, 0.75]
    Z_SCR = (0.615, 0.675)
    def maschera_scritta(D, a, zf):
        """Lettere rilevate nella fascia: a = angolo, zf = z/H. Rende 1 dove c'è rilievo."""
        H = HD * D; t = (zf - Z_SCR[0]) / (Z_SCR[1] - Z_SCR[0]); m = np.zeros_like(a)
        dentro_f = (t > 0.08) & (t < 0.92)
        if scritta == "fascia_a_lettere_rilevate":
            col = []
            for ch in testo:
                col += FONT.get(ch, FONT[" "]) + ["0000000"]
            ncol = len(col); circ = 2 * math.pi * raggio_esterno(D, Z_SCR[0] * H * 1.0) ; cw = (Z_SCR[1] - Z_SCR[0]) * H * 0.84 / 7     # colonna quadrata come la riga
            nmax = int(circ / cw);
            u = ((a + math.pi) / (2 * math.pi) * nmax).astype(int); row = np.clip(((t - 0.08) / 0.84 * 7).astype(int), 0, 6)
            bits = np.array([[int(c[r]) for r in range(7)] for c in col]); ok = (u < ncol) & dentro_f
            m[ok] = bits[np.clip(u[ok], 0, ncol - 1), row[ok]]
        elif scritta == "croce_e_marchio_del_fonditore":
            for a0, kind in ((0.0, "croce"), (math.pi, "scudo")):
                da = ((a - a0 + math.pi) % (2 * math.pi)) - math.pi; u = da * raggio_esterno(D, Z_SCR[0] * H) / ((Z_SCR[1] - Z_SCR[0]) * H * 0.5); v = (t - 0.5) * 2
                if kind == "croce":    # croce fiorita in un rombo (V&A O58550)
                    rombo = (np.abs(u) + np.abs(v) < 0.95) & (np.abs(u) + np.abs(v) > 0.8)
                    cr = ((np.abs(u) < 0.12) & (np.abs(v) < 0.7)) | ((np.abs(v) < 0.12) & (np.abs(u) < 0.7))
                    m[(rombo | cr) & dentro_f] = 1
                else:                  # scudo con lo scaglione e tre brocche
                    sc_ = (np.abs(u) < 0.6) & (v < 0.8) & (v > -0.9) & (np.abs(u) < 0.6 * np.sqrt(np.clip((v + 0.95) / 1.0, 0, 1)) + 0.0)
                    bordo = sc_ & ~((np.abs(u) < 0.48) & (v < 0.68) & (v > -0.75) & (np.abs(u) < 0.48 * np.sqrt(np.clip((v + 0.8) / 1.0, 0, 1))))
                    chev = sc_ & (np.abs(v - (0.1 - 0.8 * np.abs(u))) < 0.1)
                    m[(bordo | chev) & dentro_f] = 1
        return m

    def campana(i, D, xc, za):
        """Una campana con la bocca a za, asse verticale in (xc, 0)."""
        H = HD * D; prof, zt = corpo(D)
        r = np.random.default_rng([SEME, i])
        def forma(P, N):
            rl = np.hypot(P[:, 0], P[:, 1]); zf = P[:, 2] / H; a = np.arctan2(P[:, 1], P[:, 0])
            rext = raggio_esterno(D, P[:, 2]); fuori = rl > rext - D * 0.012
            d = np.zeros(len(P))
            fili = 3 if cordoni == "tre_fili_per_fascia" else 1
            for zc in Z_CORD:                          # cordoni: fili tondi rilevati
                for f in range(fili):
                    z0 = zc + (f - (fili - 1) / 2) * 0.012
                    d += 0.0035 * D / 0.6 * smooth(0.006, 0.0, np.abs(zf - z0)) * fuori
            if scritta != "nessuna":
                band = (zf > Z_SCR[0]) & (zf < Z_SCR[1]) & fuori
                d[band] += 0.0025 * maschera_scritta(D, a[band], zf[band])
            if CREPA and i == 0:                        # crepa verticale dalla bocca (V&A O58550)
                ac = 0.9 + 0.15 * np.sin(zf * 25) * 0.1; dz = np.abs(((a - ac + math.pi) % (2 * math.pi)) - math.pi) * rl
                zig = 0.002 * np.sin(zf * 90 + 1.3) + 0.0015 * np.sin(zf * 240)
                cr = (np.abs(dz - zig) < 0.0018) & (zf < 0.25 + 0.3 * CREPA)
                d[cr & fuori] -= 0.004; P[cr & ~fuori] *= 1.0
            P[:, 0] += P[:, 0] / (rl + 1e-9) * d; P[:, 1] += P[:, 1] / (rl + 1e-9) * d
            if CONS:                                    # labbro consumato dentro dove batte il battaglio (due spiazzi opposti, lungo Y)
                dentro_ = (~fuori) & (zf < 0.14) & (zf > 0.02)
                for s_ in (-1, 1):
                    m = dentro_ & (np.abs(((a - s_ * math.pi / 2 + math.pi) % (2 * math.pi)) - math.pi) < 0.25)
                    P[m, 0] += P[m, 0] / (rl[m] + 1e-9) * CONS; P[m, 1] += P[m, 1] / (rl[m] + 1e-9) * CONS
            return P
        def pittura(P, N, c):
            rl = np.hypot(P[:, 0], P[:, 1]); zf = P[:, 2] / H; rext = raggio_esterno(D, P[:, 2]); fuori = rl > rext - D * 0.012
            if bronzo == "verde_patina":                # patina a chiazze e colature verticali, più verde in alto e sulla spalla
                g = smooth(-0.3, 0.9, rumore_valori(P * np.array([1, 1, 0.25]), 18, 3, SEME + i)) * (0.5 + 0.5 * zf)
                c = mescola(c, np.clip(g, 0, 1) * fuori, PATINA, 0.9)
            else:
                c = mescola(c, smooth(0.2, 1.0, rumore_valori(P, 9, 3, SEME + i)) * 0.5, BR * 0.6, 1.0)
            c = mescola(c, (~fuori).astype(float), BR * 0.55, 0.7)
            if CONS:
                a = np.arctan2(P[:, 1], P[:, 0])
                for s_ in (-1, 1):
                    m = (~fuori) & (zf < 0.14) & (zf > 0.02) & (np.abs(((a - s_ * math.pi / 2 + math.pi) % (2 * math.pi)) - math.pi) < 0.25)
                    c = mescola(c, m.astype(float), lin(np.array([0.72, 0.52, 0.3])), 0.9)     # bronzo lucido dove batte
            if CREPA and i == 0:
                a = np.arctan2(P[:, 1], P[:, 0]); dz = np.abs(((a - 0.9 + math.pi) % (2 * math.pi)) - math.pi) * rl
                c = mescola(c, ((dz < 0.004) & (zf < 0.25 + 0.3 * CREPA)).astype(float), np.array([0.01, 0.012, 0.01]), 0.9)
            return c
        bm = unito(lambda b: tornio(b, [(z, rr_) for z, rr_ in prof], lati=96))
        def posa(P): P[:, 0] += xc; P[:, 2] += za; return P
        parte(f"campana_{i + 1}", bm, max(0.0025, D * 0.004), "metallo", BR, pittura, posa=posa, locale=forma, spigoli=0.0, liscio=2)
        # corona: sei anse in cerchio più una al centro, oppure ansa unica tonda coi sostegni ad angolo
        ztop = OUTR[-1][0] * D; rc = D * 0.1
        def bm_corona(b):
            if corona == "anse_a_corona":
                for k in range(6):
                    a_ = k * math.pi / 3 + math.pi / 6
                    anello(b, (rc * math.cos(a_), rc * math.sin(a_), ztop + rc * 0.55), rc * 0.5, D * 0.018, rot=(math.pi / 2, 0, a_ + math.pi / 2), lati=18, giri=8)
                anello(b, (0, 0, ztop + rc * 0.75), rc * 0.6, D * 0.02, rot=(math.pi / 2, 0, 0), lati=18, giri=8)
                cil(b, (0, 0, ztop + D * 0.01), rc * 1.25, D * 0.03, lati=24)
            else:
                anello(b, (0, 0, ztop + D * 0.09), D * 0.075, D * 0.028, rot=(math.pi / 2, 0, 0), lati=20, giri=10)
                for s_ in (-1, 1): cil(b, (s_ * D * 0.06, 0, ztop + D * 0.03), D * 0.022, D * 0.08, rot=(0, s_ * 0.6, 0), lati=12)
                cil(b, (0, 0, ztop + D * 0.01), D * 0.11, D * 0.03, lati=24)
        parte(f"corona_{i + 1}", unito(bm_corona), max(0.002, D * 0.0035), "metallo", BR, pittura, posa=posa, liscio=1)
        # battaglio: gambo di ferro appeso dentro la testa, palla a pera o tonda poco sopra il labbro, coda sotto
        zb = H * 0.12; lb = zt - zb - D * 0.03
        def bm_batt(b):
            cil(b, (0, 0, zb + lb / 2), D * 0.016, lb, lati=10)
            if battaglio == "a_pera": sfera(b, (0, 0, zb), D * 0.06, sc=(1, 1, 1.35), sud=3)
            else: sfera(b, (0, 0, zb), D * 0.058, sud=3)
            cil(b, (0, 0, zb - D * 0.1), D * 0.014, D * 0.12, lati=8, r2=D * 0.02)
            anello(b, (0, 0, zt - D * 0.01), D * 0.025, D * 0.008, rot=(math.pi / 2, 0, 0), lati=12, giri=6)
        parte(f"battaglio_{i + 1}", unito(bm_batt), 0.002, "ferro", FERRO, PL.pittura_metallo(FERRO, SEME + i, patina=RUGGINE)[1], posa=posa)
        return H, ztop

    # ================================================================ ceppo, staffe, perni, ruota o leva
    def ceppo(i, D, xc, za, ztop, larg):
        """Ceppo di quercia sopra la corona; asse lungo X. larg = luce disponibile (da appoggio ad appoggio)."""
        h = D * 0.32 + 0.06; w = D * 0.26 + 0.05; zc = za + ztop + D * 0.12 + h / 2
        Lc = larg
        luc = lambda P, N: smooth(zc + h / 2 - 0.01, zc + h / 2, P[:, 2]) * 0.3
        def ex_ceppo(P, N, c):
            c = c * 0.78
            if bronzo == "verde_patina":   # colature di verderame sul legno sotto le staffe
                m = smooth(-0.1, 0.8, rumore_valori(P * np.array([4, 4, 0.5]), 10, 2, SEME + i)) * smooth(zc + h / 2, zc - h / 2, P[:, 2]) * (np.abs(P[:, 0] - xc) < D * 0.2)
                c = mescola(c, m * 0.6, PATINA * 0.8, 1.0)
            if segni_att == "guano_e_piume":
                c = mescola(c, smooth(0.55, 0.9, rumore_valori(P, 45, 2, SEME + 7)) * (N[:, 2] > 0.6), np.array([0.85, 0.85, 0.8]), 1.0)
            return c
        parte(f"ceppo_{i + 1}", unito(lambda b: cubo(b, (xc, 0, zc), (Lc, w, h))), 0.004, "legno", extra=ex_ceppo, smusso=0.006, spigoli=0.004, asse=0)
        # staffe di ferro attorno al ceppo, passanti nelle anse
        def bm_staffe(b):
            for s_ in (-1, 1):
                xs = xc + s_ * D * 0.06
                cubo(b, (xs, -w / 2 - 0.006, zc - (zc - za - ztop) / 2 + 0.0), (0.03, 0.01, h + (zc - h / 2 - za - ztop) + 0.0))
                cubo(b, (xs, w / 2 + 0.006, zc - (zc - za - ztop) / 2 + 0.0), (0.03, 0.01, h + (zc - h / 2 - za - ztop)))
                cubo(b, (xs, 0, zc + h / 2 + 0.006), (0.03, w + 0.024, 0.01))
                for zz in (zc - h * 0.25, zc + h * 0.25): cil(b, (xs, 0, zz), 0.009, w + 0.05, rot=(math.pi / 2, 0, 0), lati=8)     # bulloni
        parte(f"staffe_{i + 1}", unito(bm_staffe), 0.0025, "ferro", FERRO, PL.pittura_metallo(FERRO, SEME + 20 + i, patina=RUGGINE)[1])
        # perni (gudgeon) alle teste del ceppo e cuscinetti
        def bm_perni(b):
            for s_ in (-1, 1): cil(b, (xc + s_ * (Lc / 2 + 0.03), 0, zc), 0.022, 0.07, rot=(0, math.pi / 2, 0), lati=12)
        parte(f"perni_{i + 1}", unito(bm_perni), 0.002, "ferro", FERRO, PL.pittura_metallo(FERRO, SEME + 30 + i, patina=RUGGINE)[1])
        zr = None; yr = -0.0
        if appesa == "ceppo_con_mezza_ruota":           # mezza ruota sul lato +X, la corda gira nella gola e scende davanti
            Rw = D * 0.75 + 0.2; xw = xc + Lc / 2 - 0.08
            def bm_ruota(b):
                n = 18
                for k in range(n):
                    a0, a1 = math.pi * (1.05 + 0.9 * k / n), math.pi * (1.05 + 0.9 * (k + 1) / n)
                    am = (a0 + a1) / 2; cubo(b, (xw, Rw * math.cos(am), zc + Rw * math.sin(am)), (0.05, 0.03, Rw * (a1 - a0) + 0.01), rot=(am, 0, 0))
                for a_ in (math.pi * 1.25, math.pi * 1.5, math.pi * 1.75):     # razze
                    cubo(b, (xw, Rw * 0.5 * math.cos(a_), zc + Rw * 0.5 * math.sin(a_)), (0.04, 0.035, Rw), rot=(a_ + math.pi / 2, 0, 0))
            parte(f"ruota_{i + 1}", unito(bm_ruota), 0.004, "legno", extra=lambda P, N, c: c * 0.75, smusso=0.003, spigoli=0.003, asse=2)
            zr, yr, xr = zc, -Rw, xw
        elif appesa == "ceppo_con_leva":
            Ll = D * 0.6 + 0.35; xl = xc + Lc / 2 - 0.06
            parte(f"leva_{i + 1}", unito(lambda b: cubo(b, (xl, -Ll / 2, zc), (0.06, Ll, 0.07))), 0.004, "legno", extra=lambda P, N, c: c * 0.75, smusso=0.004, spigoli=0.003, asse=1)
            zr, yr, xr = zc, -Ll + 0.03, xl
        else:
            zr, yr, xr = za + HD * D * 0.02, 0.0, xc                      # corda legata alla coda del battaglio
        return zc, h, w, (xr, yr, zr)

    def corda_giu(i, xr, yr, zr, zfine):
        if corda == "niente": return
        lun = zr - zfine
        def bm_c(b):
            n = max(4, int(lun / 0.25))
            for k in range(n):
                z0 = zr - k * lun / n; z1 = zr - (k + 1) * lun / n; dx = 0.01 * math.sin(k * 1.7 + i)
                cil(b, (xr + dx, yr, (z0 + z1) / 2), 0.011, lun / n + 0.004, lati=8)
        tin = lin(np.array([0.58, 0.5, 0.36]))
        def ex(P, N, c):
            c = c * (0.85 + 0.15 * np.sin(P[:, 2] * 2 * math.pi / 0.03 + np.arctan2(P[:, 1] - yr, P[:, 0] - xr) * 3))[:, None]    # trefoli
            if corda == "corda_con_maniglia_di_lana":
                m = (P[:, 2] > zfine + 0.9) & (P[:, 2] < zfine + 1.35)
                c = np.where(m[:, None], lin(np.array([0.55, 0.1, 0.1])) * (0.8 + 0.2 * ((P[:, 2] * 40).astype(int) % 2))[:, None], c)
            if segni_att == "corda_logora":
                c = mescola(c, smooth(0.6, 0.9, rumore_valori(P, 60, 2, SEME)), np.array([0.25, 0.22, 0.18]), 0.6)
            return c
        parte(f"corda_{i + 1}", unito(bm_c), 0.0025, "tessuto", tin, ex)
        if corda == "corda_con_maniglia_di_lana":
            parte(f"maniglia_{i + 1}", unito(lambda b: cil(b, (xr, yr, zfine + 1.12), 0.024, 0.45, lati=12)), 0.003, "tessuto", lin(np.array([0.55, 0.1, 0.1])),
                  lambda P, N, c: c * (0.75 + 0.25 * (((P[:, 2] * 30).astype(int) + (np.arctan2(P[:, 1] - yr, P[:, 0] - xr) * 4).astype(int)) % 2))[:, None])

    # ================================================================ supporto
    Lc_ = [d * 1.1 + 0.22 for d in DS]                    # ceppo: più lungo della campana per perni e staffe
    LUCE = [d + max(0.25, 0.3 * d) for d in DS]          # luce ≥ diametro + 0,25 m (accordo con la chiesa)
    agg = {"luce_minima_m": [round(d + 0.25, 3) for d in DS]}
    Hmax = max(HD * d for d in DS)
    if supporto == "campanile_a_vela":
        SP = float(rr.uniform(0.6, 0.9)); PIL = float(rr.uniform(0.45, 0.6)); BASE = 0.6
        W = sum(LUCE) + PIL * (NB + 1); Hl = Hmax + D0 * 0.45 + 0.55            # altezza della luce all'imposta dell'arco
        ZA_ = BASE + 0.12                                                         # bocca delle campane poco sopra il davanzale
        xs = []; x = -W / 2 + PIL
        for l in LUCE: xs.append(x + l / 2); x += l + PIL
        HV = BASE + Hl + max(LUCE) / 2 + 0.45; HG = 0.6                         # muro fino all'imposta del timpano
        if not SOLO:
            nu_ = int(W / 0.006); nv_ = int((HV + HG) / 0.006)
            U, V, dep, col = PL.conci_squadrati(W, HV + HG, SEME * 17 + 3, {"concio_h": float(rr.uniform(0.22, 0.32)), "concio_w_su_h": float(rr.uniform(1.6, 2.4)), "giunto_su_h": 0.03, "rilievo_su_h": 0.02, "pietra": PI}, du=0.006)   # vela in conci squadrati
            pieno = V < HV + HG * (1 - np.abs(U - W / 2) / (W / 2)) * 1.0 + 0.0 * U
            for xl_, l in zip(xs, LUCE):
                top, Hs, _ = profilo("arco_a_tutto_sesto", l / 2, BASE + Hl + l / 2)
                pieno &= ~dentro(U - (xl_ + W / 2), V, l / 2, top, BASE)
                # conci dell'arco: ghiera più chiara a raggiera
                rg = np.hypot(U - (xl_ + W / 2), V - (BASE + Hl)); ag = np.arctan2(V - (BASE + Hl), U - (xl_ + W / 2))
                gh = (rg > l / 2) & (rg < l / 2 + 0.22) & (V > BASE + Hl)
                dep = np.where(gh, 0.02 + 0.01 * (np.abs(((ag * 9 / math.pi) % 1) - 0.5) > 0.06), dep)
                col = np.where(gh[..., None], col * 1.06, col)
            for nome, sgn in (("vela_fronte", -1), ("vela_retro", 1)):
                lastra(nome, U, V, dep, col, lambda U, V, d, sgn=sgn: np.stack([U - W / 2, sgn * (SP / 2 + d), V], -1), 0.35, maschera=pieno, ruvido=0.9)
            # fianchi della vela, sotto delle luci (intradosso) e davanzale
            base_c, ex_p = PL.pittura_pietra(PI, SEME + 5)
            parte("vela_fianchi", unito(lambda b: cubo(b, (-W / 2 + 0.03, 0, HV / 2), (0.06, SP, HV)), lambda b: cubo(b, (W / 2 - 0.03, 0, HV / 2), (0.06, SP, HV))), 0.006, "pietra", base_c, ex_p, spigoli=0.004)
            for k, (xl_, l) in enumerate(zip(xs, LUCE)):
                def intra(b, xl_=xl_, l=l):
                    cubo(b, (xl_, 0, BASE - 0.04), (l + 0.02, SP + 0.06, 0.08))                     # davanzale
                    for s_ in (-1, 1): cubo(b, (xl_ + s_ * (l / 2 + 0.03), 0, BASE + Hl / 2), (0.06, SP - 0.02, Hl))
                    for j in range(16):                                                              # intradosso dell'arco a conci
                        a0 = math.pi * j / 16; a1 = math.pi * (j + 1) / 16; am = (a0 + a1) / 2
                        cubo(b, (xl_ + (l / 2 + 0.03) * math.cos(am), 0, BASE + Hl + (l / 2 + 0.03) * math.sin(am)), (0.06, SP - 0.02, (l / 2) * (a1 - a0) + 0.01), rot=(0, -am, 0))
                parte(f"luce_{k + 1}", unito(intra), 0.006, "pietra", base_c, ex_p, spigoli=0.004)
            ang_t = math.atan2(HG, W / 2); lt = math.hypot(W / 2, HG) + 0.12
            parte("coppi_del_timpano", unito(lambda b: cubo(b, (-W / 4, 0, HV + HG / 2 + 0.04), (lt, SP + 0.12, 0.07), rot=(0, -ang_t, 0)),
                                                lambda b: cubo(b, (W / 4, 0, HV + HG / 2 + 0.04), (lt, SP + 0.12, 0.07), rot=(0, ang_t, 0))), 0.006, "pietra", base_c * 0.9, ex_p, spigoli=0.004)
        ZFINE = 0.0; ingombro = [W, SP + 0.4, HV + HG + 0.1]
        agg.update({"vela": {"spessore_m": round(SP, 3), "larga_m": round(W, 3), "alta_m": round(HV + HG, 3), "luci": [{"x": round(x_, 3), "larga_m": round(l, 3), "imposta_z": round(BASE + Hl, 3), "davanzale_z": BASE} for x_, l in zip(xs, LUCE)],
                                "nota": "origine al centro della vela sul piano dove posa (colmo della facciata); la corda scende davanti (-Y)"}})
        ASSI = [(x_, ZA_, l - 0.04) for x_, l in zip(xs, LUCE)]
    elif supporto in ("torre_campanaria", "castello_di_legno_a_terra"):
        # castello di travi: due longheroni a terra, ritti con saettoni, cuscinetti in testa ai ritti; una campata per campana
        gap = 0.18; xs = []; x = -(sum(Lc_) + gap * (NB + 1)) / 2 + gap
        for l in Lc_: xs.append(x + l / 2); x += l + gap
        W = sum(Lc_) + gap * (NB + 1); Dp = max(DS) * 1.0 + 0.7
        ZF = 0.12 if supporto == "torre_campanaria" else 0.35                   # piano del castello (pavimento della cella o zoccoli)
        Hr = Hmax + max(DS) * 0.45 + 0.35                                       # altezza dei ritti fino all'asse
        ZA_ = ZF + Hr - (max(DS) * 0.45 + 0.12) - Hmax + 0.0
        def bm_castello(b):
            for s_ in (-1, 1): cubo(b, (0, s_ * Dp / 2, ZF + 0.08), (W + 0.3, 0.16, 0.16))                               # longheroni
            for k in range(NB + 1):
                xx = -W / 2 + gap / 2 + sum(Lc_[:k]) + gap * k
                cubo(b, (xx, 0, ZF + 0.08), (0.16, Dp + 0.16, 0.16))                                                  # traverse
                cubo(b, (xx, 0, ZF + Hr / 2 + 0.08), (0.15, 0.15, Hr))                                                # ritto
                for s_ in (-1, 1):                                                                                     # saettoni
                    ln = math.hypot(Dp / 2, Hr * 0.75); ang = math.atan2(Dp / 2, Hr * 0.75)
                    cubo(b, (xx, s_ * Dp / 4, ZF + 0.08 + Hr * 0.375), (0.12, 0.12, ln), rot=(s_ * ang, 0, 0))
                cubo(b, (xx, 0, ZF + Hr + 0.12), (0.2, 0.3, 0.08))                                                    # cuscinetto
            cubo(b, (0, 0, ZF + Hr + 0.2), (W + 0.2, 0.14, 0.12)) if supporto == "castello_di_legno_a_terra" else None
        parte("castello", unito(bm_castello), 0.006, "legno", extra=lambda P, N, c: mescola(c * 0.7, (smooth(0.55, 0.9, rumore_valori(P, 45, 2, SEME + 7)) * (N[:, 2] > 0.6) * (segni_att == "guano_e_piume")), np.array([0.85, 0.85, 0.8]), 1.0),
              smusso=0.008, spigoli=0.006, asse=2)
        if supporto == "castello_di_legno_a_terra":       # zoccoli di pietra e tettuccio di assi a due falde
            base_c, ex_p = PL.pittura_pietra(PI, SEME + 5)
            parte("zoccoli", unito(*[lambda b, xx=xx, yy=yy: cubo(b, (xx, yy, ZF / 2), (0.4, 0.4, ZF)) for xx in (-W / 2 - 0.05, W / 2 + 0.05) for yy in (-Dp / 2, Dp / 2)]), 0.006, "pietra", base_c, ex_p, spigoli=0.005)
            zt_ = ZF + Hr + 0.3; Lf = (Dp + 0.8) / 2 / math.cos(math.radians(40))
            for s_ in (-1, 1):
                nas = int((W + 0.6) / 0.2)
                for k in range(nas):
                    xx = -(W + 0.6) / 2 + (k + 0.5) * (W + 0.6) / nas
                    parte(f"tettuccio_{'n' if s_ < 0 else 's'}_{k + 1}", unito(lambda b, xx=xx, s_=s_: cubo(b, (xx, s_ * Lf * math.cos(math.radians(40)) / 2, zt_ + 0.45 - Lf * math.sin(math.radians(40)) / 2), (0.19, Lf, 0.025), rot=(-s_ * math.radians(40), 0, 0))),
                          0.004, "legno", extra=lambda P, N, c: c * 0.6, smusso=0.002, spigoli=0.003, asse=1)
            for s_ in (-1, 1):
                for xx in (-W / 2 - 0.05, W / 2 + 0.05):
                    parte(f"palo_{'o' if xx < 0 else 'e'}_{'n' if s_ < 0 else 's'}", unito(lambda b, xx=xx, s_=s_: cubo(b, (xx, s_ * Dp / 2, ZF + (zt_ - ZF) / 2 + 0.1), (0.15, 0.15, zt_ - ZF + 0.2))), 0.005, "legno", extra=lambda P, N, c: c * 0.7, smusso=0.006, spigoli=0.004, asse=2)
            ingombro = [W + 0.8, Dp + 1.0, zt_ + 0.6]
        else:      # cella della torre: pavimento di assi e muro di fondo con la bifora
            if not SOLO:
                WT_ = W + 1.4; HTW = Hr + 1.2
                for k in range(int((Dp + 1.4) / 0.22)):
                    yy = -(Dp + 1.4) / 2 + (k + 0.5) * 0.22
                    parte(f"impalcato_{k + 1}", unito(lambda b, yy=yy: cubo(b, (0, yy, 0.03), (WT_, 0.21, 0.06))), 0.005, "legno", extra=lambda P, N, c: c * 0.65, smusso=0.002, spigoli=0.003, asse=0)
                U, V, dep, col = faccia(WT_, HTW, SEME * 19 + 1, {"concio_h": 0.2, "concio_w_su_h": 1.35, "giunto_su_h": 0.05, "rilievo_su_h": 0.05, "pietra": PI}, du=0.007, corsi="irregolari")   # cella della torre in pietrame
                pieno = np.ones_like(U, bool)
                for s_ in (-1, 1):
                    top, Hs, _ = profilo("arco_a_tutto_sesto", 0.24, 2.1)
                    pieno &= ~dentro(U - (WT_ / 2 + s_ * 0.3), V, 0.24, top, 0.9)
                lastra("muro_della_cella", U, V, dep, col, lambda U, V, d: np.stack([U - WT_ / 2, (Dp + 1.4) / 2 + d, V], -1), 0.35, maschera=pieno, ruvido=0.9)
                base_c, ex_p = PL.pittura_pietra(PI, SEME + 5)
                parte("colonnina_bifora", unito(lambda b: cil(b, (0, (Dp + 1.4) / 2 + 0.3, 0.9 + 0.6), 0.07, 1.2, lati=16), lambda b: cubo(b, (0, (Dp + 1.4) / 2 + 0.3, 2.1), (0.2, 0.5, 0.12))), 0.005, "pietra", base_c, ex_p, spigoli=0.003)
            ingombro = [W + 1.4, Dp + 1.6, Hr + 1.3]
        ASSI = [(x_, ZA_, l) for x_, l in zip(xs, Lc_)]
        ZFINE = ZF + 0.1
        agg.update({"castello": {"larga_m": round(W, 3), "profonda_m": round(Dp, 3), "asse_z": round(ZF + Hr + 0.16, 3), "nota": "origine al centro del castello sul pavimento della cella o a terra"}})
    else:   # trave sul tetto: cavalletto a due ritti sopra un tratto di colmo, tettuccio a due falde
        D = DS[0]; W = Lc_[0] + 0.25; ZC0 = 0.4                                   # colmo del tetto a 0,4 m dal piano del set
        Hr = HD * D + D * 0.45 + 0.4; ZA_ = ZC0 + 0.25
        def bm_trave(b):
            for s_ in (-1, 1):
                cubo(b, (s_ * W / 2, 0, ZC0 + Hr / 2), (0.12, 0.12, Hr))
                for t_ in (-1, 1): cubo(b, (s_ * W / 2, t_ * 0.25, ZC0 + 0.25), (0.08, 0.08, 0.6), rot=(t_ * 0.6, 0, 0))
            cubo(b, (0, 0, ZC0 + 0.06), (W + 0.4, 0.16, 0.12))                                  # trave del colmo
        parte("cavalletto", unito(bm_trave), 0.005, "legno", extra=lambda P, N, c: c * 0.7, smusso=0.006, spigoli=0.004, asse=2)
        for s_ in (-1, 1):            # falde del tetto della chiesa (un tratto) e tettuccio della campana
            parte(f"falda_{'n' if s_ < 0 else 's'}", unito(lambda b, s_=s_: cubo(b, (0, s_ * 0.55, ZC0 - 0.3), (W + 0.9, 1.3, 0.05), rot=(-s_ * 0.55, 0, 0))), 0.006, "legno", extra=lambda P, N, c: c * 0.55, smusso=0.002, spigoli=0.003, asse=0)
            parte(f"tettuccio_{'n' if s_ < 0 else 's'}", unito(lambda b, s_=s_: cubo(b, (0, s_ * 0.22, ZC0 + Hr + 0.12), (W + 0.3, 0.5, 0.03), rot=(-s_ * 0.7, 0, 0))), 0.004, "legno", extra=lambda P, N, c: c * 0.6, smusso=0.002, spigoli=0.003, asse=0)
        ASSI = [(0.0, ZA_, W - 0.12)]; ZFINE = ZC0 - 0.5; ingombro = [W + 1.0, 2.4, ZC0 + Hr + 0.4]
        agg.update({"trave": {"larga_m": round(W, 3), "nota": "origine sul colmo del tetto della chiesa, a 0,4 m sotto il piano del set"}})

    # ================================================================ campane appese
    for i, (D, (xa, za, larg)) in enumerate(zip(DS, ASSI)):
        H, ztop = campana(i, D, xa, za)
        zc, h, w, (xr, yr, zr) = ceppo(i, D, xa, za, ztop, min(larg, Lc_[i]))
        if supporto == "torre_campanaria" or supporto == "castello_di_legno_a_terra": pass
        corda_giu(i, xr, yr, zr, ZFINE)
        agg.setdefault("campane", []).append({"x": round(xa, 3), "bocca_z": round(za, 3), "diametro_m": round(D, 3), "asse_z": round(zc, 3),
                                              "ceppo_lungo_m": round(min(larg, Lc_[i]) + 0.1, 3), "alto_con_ceppo_m": round(zc + h / 2 - za, 3),
                                              "raggio_di_oscillazione_m": round(math.hypot(D / 2, zc - za), 3), "massa_kg": round(KM * D ** 3)})

    PL.materiali_finali()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, PEZZO + ".blend"))
    G_ = REG["variabili"]["gruppi"]
    valori = {"supporto": supporto, "profilo": prof_t, "numero": numero, "appesa": appesa, "corona": corona, "cordoni": cordoni, "battaglio": battaglio,
              "corda": corda, "scritta": scritta, "posto": posto, "segni_attorno": segni_att, "bronzo": bronzo, "legno_ceppo": legno_id}
    stato = lambda k: ("nel registro (lo usa la chiesa per piazzarla)" if k == "posto" else ("costruito" if (k != "supporto" or not SOLO) else "nel registro"))
    R.registro["variabili"] = {k: {"variabile": G_[k], "valore": v, "stato": stato(k), "valori_non_costruibili": []} for k, v in valori.items()}
    R.registro["scelte"].update(valori); R.registro["misure"].update(misure)
    t_ = lambda s: (s or "").replace("_", " ")
    righe = [f"{t_(supporto)} · {NB} campan{'a' if NB == 1 else 'e'} Ø {', '.join(f'{d:.2f}' for d in DS)} m · {misure['massa_kg'][0]} kg",
             f"profilo {t_(prof_t)} · {t_(corona)} · cordoni {t_(cordoni)} · battaglio {t_(battaglio)}",
             f"{t_(appesa)} · {t_(corda)} · {t_(scritta)}" + (f" «{testo[2:]}»" if scritta == 'fascia_a_lettere_rilevate' else ""),
             ", ".join(x for x in (t_(bronzo), "crepa dalla bocca" if CREPA else "", "labbro consumato" if CONS else "", t_(segni_att) if segni_att != "niente" else "") if x)]
    json.dump({"seme": SEME, "tipo": supporto, "regole": R.registro, "avvisi": list(R.avvisi), "righe_pezzo": righe, "ingombro_m": [round(x, 2) for x in ingombro],
               "difetti": LG.DIFETTI, "agganci": agg}, open(os.path.join(OUT, PEZZO + ".json"), "w"), indent=1, ensure_ascii=False, default=float)
    print("CAMPANA OK", supporto, prof_t, numero, appesa, corona, scritta, corda, bronzo, "crepa" if CREPA else "")
