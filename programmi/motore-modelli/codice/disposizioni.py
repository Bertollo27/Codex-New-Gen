# Disposizioni delle ricette composte: dove va ogni figlio e quale contesto riceve (posa = x, y, gradi attorno a Z).
# Ogni disposizione è una funzione (figlio, figli_già_fatti, seme, contesto) -> [{"posa": [...], "contesto": {...}}].
import math
import numpy as np

def _lato_locale(gradi, direzione_mondo):
    """Lato del pezzo (sua destra/sinistra) verso una direzione del mondo. Il pezzo guarda verso -Y locale:
    per la sedia la sua sinistra è +X locale; per il tavolo il «davanti» è -Y e la sua destra è +X."""
    a = math.radians(-gradi); dx, dy = direzione_mondo
    return dx * math.cos(a) - dy * math.sin(a)          # componente X locale

def al_centro(f, fatti, seme, ctx):
    d = {"+X": (1, 0), "-X": (-1, 0), "+Y": (0, 1), "-Y": (0, -1)}[ctx.get("passaggio_mondo", "+X")]
    return [{"posa": [0.0, 0.0, 0.0], "contesto": {"passaggio": "destra" if _lato_locale(0, d) > 0 else "sinistra"}}]

def attorno_al_tavolo(f, fatti, seme, ctx):
    """Sedie lungo i due lati lunghi del primo tavolo, rivolte verso il piano, spazio minimo 0,62 m fra i centri."""
    t = next(x for x in fatti if x["pezzo"] == "tavolo")["json"]; L, P = t["ingombro_m"][0], t["ingombro_m"][1]
    r = np.random.default_rng(seme); lo, hi = f.get("quante", [2, 4])
    per_lato = max(1, int((L - 0.2) // 0.62)); n = int(min(r.integers(lo, hi + 1), 2 * per_lato))
    posti = [(s, i) for s in (-1, 1) for i in range(per_lato)]; scelti = [posti[i] for i in r.choice(len(posti), n, replace=False)]
    d = {"+X": (1, 0), "-X": (-1, 0), "+Y": (0, 1), "-Y": (0, -1)}[ctx.get("passaggio_mondo", "+X")]
    out = []
    for (s, i) in scelti:
        x = (i - (per_lato - 1) / 2) * min(0.62, (L - 0.2) / per_lato) + r.normal(0, 0.03)
        y = s * (P / 2 + 0.18 + r.uniform(0, 0.12)); gradi = (180 if s < 0 else 0) + r.normal(0, 6)
        # la sedia guarda il tavolo: davanti della sedia = -Y locale; lato verso il passaggio dalla sua sinistra (+X locale)
        out.append({"posa": [float(x), float(y), float(gradi)], "contesto": {"passaggio": "sinistra" if _lato_locale(gradi, d) > 0 else "destra"}})
    return out

def dalla_stanza(f, fatti, seme, ctx):
    """Posa, seme e contesto calcolati dalla stanza (stanza.py con SOLO_GUSCIO=1): stessi conti di quando la stanza montava da sé i mobili."""
    st = ctx["stanza"]
    if f["pezzo"] == "tavolo": return [st["tavolo"]]
    return list(st.get("sedie", []))

DISPOSIZIONI = {"dalla_stanza": dalla_stanza, "al_centro": al_centro, "attorno_al_tavolo": attorno_al_tavolo}

# ---------------------------------------------------------------- gruppo di sedute attorno a un tavolo
AVVISI = []          # ciò che la disposizione non ha potuto fare come chiesto (va nel registro e al banco come «avviso»)

def ingombro_seduta(R):
    """Ingombro massimo (largo, profondo, ha_braccioli) di una seduta dalle sue schede risolte: il campo più largo delle misure,
    così la disposizione non mette due sedute dove non ci stanno (sedie lussuose più larghe, braccioli, fianchi)."""
    m = R.dati["misure"]; hi = lambda k, d: (m.get(k) or {}).get("campo", [d, d])[1]
    H = hi("alta", 0.95); W = H * hi("W_su_H", 0.6); D = H * hi("D_su_H", 0.56)
    if m.get("profonda", {}).get("campo"): D = hi("profonda", D)                 # cassapanca: profondità misurata direttamente
    if R.scheda("tipo") in ("sgabello", "sgabello-a-tavole", "ceppo") and H < 0.7: W = D = max(W, D, 0.4)     # sgabello: l'alta è quella del sedile
    alto = R.parte("braccioli") or R.parte("fianchi")
    return W, D, bool(alto)

def sedute_tavola(TL, TP, forma, al_muro, lusso, seme, composizione=None, posti=None, variabile=None, uso_tavolo=None):
    """Posti attorno a un tavolo nelle coordinate del tavolo (davanti = -Y). Regole in regole/sedute.json.
    composizione: singole | panche | sgabelli | misto | nessuna | None/automatica (= dalla variabile «sedute» del tavolo).
    posti: numero o None (= quanti ne stanno, dall'ingombro vero delle sedute scelte). Restituisce i posti con scelte e misure."""
    import json, os
    from regole import CARTELLA_REGOLE
    from schede import RegoleSchede, candidate
    Rg = json.load(open(os.path.join(CARTELLA_REGOLE, "sedute.json"), encoding="utf-8"))
    r = np.random.default_rng([int(seme), 7717])
    pm = Rg["posto_m"]; posto = float(r.triangular(pm["campo"][0], pm["moda"], pm["campo"][1]))
    if composizione in ("automatica", "auto"): composizione = None
    comp = composizione or Rg["da_variabile"].get(variabile or "", None) or "singole"
    if not composizione and comp in ("panche", "sgabelli", "misto") and lusso >= Rg["lusso_sedute_singole"]["da"]: comp = "singole"
    if not composizione and comp == "nessuna" and uso_tavolo not in Rg["senza_sedute_solo_per"]["usi"]:
        comp = "singole" if lusso >= Rg["lusso_sedute_singole"]["da"] else "panche"     # a un tavolo da pasto ci si siede
    if comp == "nessuna": return [], comp
    tondo = forma in ("rotondo", "ovale", "poligonale")
    AVVISI.clear()
    if tondo and comp in ("panche", "misto"):                       # niente panche diritte attorno a un tavolo tondo
        if composizione: AVVISI.append(f"composizione «{composizione}» chiesta, ma attorno a un tavolo {forma} le panche dritte non si mettono: messe sedute singole")
        comp = "singole"
    uso = Rg["uso"]; sv = Rg["servizio"]; spaiate = lusso < sv["spaiate_sotto_lusso"]
    fam_s = "sgabelli" if comp == "sgabelli" else "singole"
    def tipo_per(seme_t, fam=None):
        fam = fam or fam_s
        cand = [c for c in candidate("sedia", "tipo") if c["id"] in Rg["famiglie"][fam] and "lusso" in c]
        u_ = "capotavola" if fam == "capotavola" else uso
        cand = [c for c in cand if u_ in (c.get("dove_puo_stare") or {}).get("ammessi", [u_])]
        rr_ = np.random.default_rng([int(seme_t), 991]); mira = lusso + rr_.normal(0, 0.1)
        return min(cand, key=lambda c: abs(c["lusso"] - mira))["id"] if cand else Rg["famiglie"][fam][0]
    # 1. il tipo (servizio coordinato, o spaiate ai gradini poveri) e il suo ingombro vero
    servizio = None; tipi_spaiati = []
    if not spaiate:
        t = tipo_per(seme); Rs = RegoleSchede("sedia", int(seme) * 7 + 3, scelte={"tipo": t}, lusso=lusso, uso=uso)
        servizio = {"tipo": t, **{g: Rs.usate[g]["id"] for g in sv["gruppi"] if g in Rs.usate}}
        W, D, alto = ingombro_seduta(Rs)
    else:
        tipi_spaiati = [tipo_per(int(seme) * 31 + k) for k in range(12)]
        ing = [ingombro_seduta(RegoleSchede("sedia", 5, scelte={"tipo": t}, lusso=lusso, uso=uso)) for t in sorted(set(tipi_spaiati))]
        W = max(i[0] for i in ing); D = max(i[1] for i in ing); alto = any(i[2] for i in ing)
    # panche: il tipo segue il lusso (panca, cassapanca, banco con spalliera) e la sua profondità sposta la panca dal bordo
    tipo_panca = None; Dp, alto_p = 0.3, False
    if comp in ("panche", "misto"):
        tipo_panca = tipo_per(int(seme) * 13 + 1, "panche")
        _, Dp, alto_p = ingombro_seduta(RegoleSchede("sedia", int(seme) * 7 + 5, scelte={"tipo": tipo_panca}, lusso=lusso, uso=uso))
    passo_min = W + Rg["gioco_fra_sedute_m"]["valore"]
    if comp == "panche": passo_min = posto                       # sulle panche il posto è quello di una persona, non di una sedia
    posto = max(posto, passo_min)
    # 2. distanza dal bordo: il davanti della seduta entra sotto il piano, ma braccioli e fianchi restano fuori
    fronte = D * 0.45; sotto = Rg["sotto_il_piano_m"]["con_braccioli" if alto else "senza"]
    lati = Rg["lati"]["al_muro" if al_muro else "libero"]
    if tondo:
        raggio = TL / 2; arco = math.pi * (1 if al_muro else 2)
        cap = max(1, int((raggio + fronte) * arco // posto)) if not al_muro else max(1, int((raggio + fronte) * (arco - 0.5) // posto) + 1)
    else:
        per_lato = max(1, int((TL - 0.1) // posto)); cap = per_lato * len(lati)
        if al_muro: cap = min(cap, Rg["posti_al_muro_max"]["valore"])
    teste = []
    if posti not in (None, "auto") and int(posti) > cap and not tondo:
        # il master ne chiede di più: prima più strette, poi le due teste del tavolo
        passo_min = W + Rg["piu_strette"]["gioco_minimo_m"]
        per_lato = max(1, int((TL - 0.1 + Rg["gioco_fra_sedute_m"]["valore"]) // passo_min)); cap = per_lato * len(lati)
        if al_muro: cap = min(max(cap, Rg["posti_al_muro_max"]["valore"]), per_lato)
        if int(posti) > cap and comp != "panche" and Rg["piu_strette"]["teste"]:
            teste = ["sx", "dx"][: min(2, int(posti) - cap)]
    n = cap if posti in (None, "auto") else max(0, min(int(posti) - len(teste), cap))
    if posti not in (None, "auto") and n + len(teste) < int(posti):
        AVVISI.append(f"{posti} posti chiesti, ne stanno {n + len(teste)}: le sedute scelte sono larghe {W:.2f} m")
    if n == 0 and not teste: return [], comp
    seats = []
    def fuori(): return float(r.triangular(0.03, 0.1, 0.25))
    def giro(): return float(r.triangular(-12, 0, 12))
    if tondo:
        if al_muro:
            angs = [-90.0] if n == 1 else list(np.linspace(-170 + 15, -10 - 15, n))
        else:
            a0 = float(r.uniform(0, 360)); angs = [a0 + k * 360 / n for k in range(n)]
        for t in angs:
            f_ = fuori(); th = math.radians(t); rx = TL / 2 + fronte - sotto + f_; ry = TP / 2 + fronte - sotto + f_
            seats.append({"xl": rx * math.cos(th), "yl": ry * math.sin(th), "ang": float(t - 90), "fuori": f_, "giro": giro() * 0.5, "lato": "tondo"})
    else:
        quanti = {l: n // len(lati) + (1 if i < n % len(lati) else 0) for i, l in enumerate(lati)}
        for l, k in quanti.items():
            if k == 0: continue
            segno = -1 if l == "davanti" else 1; ang = 180 if l == "davanti" else 0
            panca_qui = comp == "panche" or (comp == "misto" and l == "davanti")
            if panca_qui:
                f_ = fuori() * 0.5; lung = min(TL + 0.1, max(0.9, k * Rg["posto_m"]["moda"] + 0.1))
                # senza spalliera né braccioli la panca entra un poco sotto il piano; con parti sopra il piano resta fuori
                yp = TP / 2 + (Dp / 2 + 0.03 if alto_p else 0.18 - 0.08) + f_
                seats.append({"xl": float(r.normal(0, 0.03)), "yl": segno * yp, "ang": ang, "fuori": f_,
                              "giro": float(r.normal(0, 2)), "lato": l, "panca": True, "posti": k, "lunga": round(lung, 3)})
            else:
                passo = max(passo_min, min(posto + 0.05, (TL - 0.1) / k)) if k > 1 else 0
                for i in range(k):
                    f_ = fuori(); x = (i - (k - 1) / 2) * passo + float(r.normal(0, 0.02))
                    seats.append({"xl": x, "yl": segno * (TP / 2 + fronte - sotto + f_), "ang": ang, "fuori": f_, "giro": giro(), "lato": l})
    cap_t = None                    # seggio d'onore a una sola testa (deduzione, regole/sedute.json «capotavola»)
    if teste and lusso >= Rg["capotavola"]["da_lusso"]:
        cap_t = tipo_per(int(seme) * 17 + 2, "capotavola")
    for lato_t in teste:            # capotavola: girati verso il tavolo dalle teste
        f_ = fuori(); sg = -1 if lato_t == "sx" else 1
        seats.append({"xl": sg * (TL / 2 + fronte - sotto + f_), "yl": float(r.normal(0, 0.02)), "ang": -90.0 * sg,
                      "fuori": f_, "giro": giro() * 0.5, "lato": "testa_" + lato_t})
    for k, s_ in enumerate(seats):
        if s_.get("panca"):
            s_["scelte"] = {"tipo": tipo_panca or "tipo.panca"}; s_["misure"] = {"lunga": s_["lunga"]}
            if servizio and "tessuto" in servizio: s_["scelte"]["tessuto"] = servizio["tessuto"]
        elif cap_t and s_["lato"] == "testa_" + teste[0]: s_["scelte"] = {"tipo": cap_t}; s_["capotavola"] = True; s_["uso"] = "capotavola"
        elif servizio: s_["scelte"] = dict(servizio)
        else: s_["scelte"] = {"tipo": tipi_spaiati[k % len(tipi_spaiati)]}
        s_["scelte"]["posizione"] = "al_tavolo"; s_["scelte"]["compagnia"] = "serie_uguale" if not spaiate else "spaiate"   # variabili dello studio dal contesto
        s_["servizio"] = not spaiate; s_["ingombro"] = [round(W, 3), round(D, 3)]
    return seats, comp
