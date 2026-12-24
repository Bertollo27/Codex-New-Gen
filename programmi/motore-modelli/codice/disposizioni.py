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
