# Anello «controllo»: controlli generici, uguali per ogni oggetto (soglie in regole/controllo.json).
#  1. ogni parte tocca ciò a cui la forma dice che si unisce (legno.unisci);
#  2. nessuna parte resta staccata dal resto (tutte le parti in un solo blocco).
# Non blocca: scrive l'esito nel registro e lo stampa («il master non è mai bloccato»).
import json, os
import numpy as np
from regole import CARTELLA_REGOLE

def _soglia():
    return json.load(open(os.path.join(CARTELLA_REGOLE, "controllo.json"), encoding="utf-8"))["tocco_m"]["valore"]

def esegui(S):
    import legno
    from scipy.spatial import cKDTree
    toll = _soglia() + (legno.VOXEL_SCALA - 1) * legno.VOXEL_MAX     # vertici più radi = distanze vertice-vertice più grandi
    V = {o.name: legno.leggi(o)[0] for o in legno.pezzi}
    box = {n: (P.min(0) - toll, P.max(0) + toll) for n, P in V.items()}
    alberi = {}
    def albero(n):
        if n not in alberi: alberi[n] = cKDTree(V[n])
        return alberi[n]
    memo = {}
    def tocca(a, b):
        k = tuple(sorted((a, b)))
        if k in memo: return memo[k]
        (a0, a1), (b0, b1) = box[a], box[b]
        if np.any(a1 < b0) or np.any(b1 < a0): memo[k] = False; return False
        p, q = (a, b) if len(V[a]) <= len(V[b]) else (b, a)
        # prima un vertice ogni due (rapido), poi tutti i vertici e nei due versi:
        # dopo la rifusione i vertici vicini al contatto possono cadere tutti fra quelli saltati
        ok = False
        for x, y, passo in ((p, q, 2), (p, q, 1), (q, p, 1)):
            d, _ = albero(y).query(V[x][::passo], distance_upper_bound=toll)
            if np.isfinite(d).any(): ok = True; break
        memo[k] = ok; return ok
    def espandi(nome):
        return [n for n in V if (n.startswith(nome[:-1]) if nome.endswith("*") else n == nome)]
    unioni = []
    for parte, altre in legno.UNIONI:
        if parte not in V: continue
        for a in altre:
            cand = espandi(a)
            if not cand: continue
            ok = any(tocca(parte, c) for c in cand)
            if not ok:
                P = V[parte]; dmin = min(min(float(albero(c).query(P)[0].min()), float(albero(parte).query(V[c])[0].min())) for c in cand)
                unioni.append({"parte": parte, "con": a, "distanza_mm": round(dmin * 1000, 1)})
    # blocchi: parti collegate fra loro per contatto
    nomi = list(V); padre = {n: n for n in nomi}
    def radice(n):
        while padre[n] != n: padre[n] = padre[padre[n]]; n = padre[n]
        return n
    for i, a in enumerate(nomi):
        for b in nomi[i + 1:]:
            if radice(a) != radice(b) and tocca(a, b): padre[radice(a)] = radice(b)
    gruppi = {}
    for n in nomi: gruppi.setdefault(radice(n), []).append(n)
    blocchi = sorted(gruppi.values(), key=len, reverse=True)
    staccate = [n for g in blocchi[1:] for n in g]
    # 3. coerenza fra parti dello stesso oggetto (regole/controllo.json «coerenza»): «tutte o nessuna»
    regole_c = json.load(open(os.path.join(CARTELLA_REGOLE, "controllo.json"), encoding="utf-8")).get("coerenza", [])
    incoerenze = []
    for c in regole_c:
        ci = [p for p in c["parti"] if any(n == p or n.startswith(p + "_") for n in V)]
        if c.get("regola") == "tutte o nessuna" and ci and len(ci) < len(c["parti"]):
            if c["id"] == "imbottitura_intera" and not any(n.startswith("montante") for n in V): continue   # niente schienale: non si applica
            incoerenze.append({"regola": c["id"], "ci_sono": ci, "mancano": [p for p in c["parti"] if p not in ci]})
    esito = "ok" if not unioni and not staccate and not incoerenze else "da rivedere"
    S.controllo = {"esito": esito, "soglia_tocco_mm": toll * 1000, "unioni_controllate": sum(len(a) for _, a in legno.UNIONI),
                   "unioni_mancanti": unioni, "parti_staccate": staccate, "coerenza": incoerenze}
    if esito != "ok": print("CONTROLLO da rivedere:", json.dumps(S.controllo, ensure_ascii=False))
