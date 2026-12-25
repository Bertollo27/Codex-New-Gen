# Estrazione a strati per la prova da 10 degli animali (25/12): ogni esemplare parte da una casella diversa delle
# variabili principali della scheda, così ogni valore con peso >=10% compare e nessuno compare troppo
# (prova di copertura delle schede delle variabili). Rispetta solo_se ed esclude_con.
# Uso: python3 animale_strati.py SPECIE [SEME]  -> stampa la lista STRATI (json) per set10.py
import os, sys, json
import numpy as np
QUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, QUI)
from regole import RICERCA as _RICERCA   # dati degli studi: variabile RICERCA, cartella del progetto o copia nel motore
SCHEDE_V = os.path.join(_RICERCA, "schede-variabili")


def strati(specie, seme=1, n=10, scheda=None):
    R = json.load(open(os.path.join(QUI, "..", "regole", "animale.json"), encoding="utf-8"))
    sv = scheda or json.load(open(os.path.join(SCHEDE_V, R["specie"][specie]["scheda"] + ".json"), encoding="utf-8"))
    rng = np.random.default_rng(seme)
    # a strati: le variabili principali e tutte quelle che la prova di copertura conta (regole/<specie>.json variabili.campi),
    # altrimenti una variabile estratta libera sfora spesso il massimo (pecora: «grasso» 4 volte su 10 col peso 0,15)
    try:
        campi = json.load(open(os.path.join(QUI, "..", "regole", specie + ".json"), encoding="utf-8"))["variabili"]["campi"]
        contate = {k.split(".", 1)[1] for k in campi}
    except Exception:
        contate = set()
    princ = [v for sez in ("forma_base", "struttura", "sopra_addosso", "attorno") for v in sv["sezioni"].get(sez, [])
             if (v.get("principale") or v.get("id") in contate) and isinstance(v.get("valori"), list)]
    out = [dict() for _ in range(n)]
    ids_var = {v["id"] for v in princ}
    for var in princ:
        vals = var["valori"]
        # quote: chi ha peso >=10% almeno una volta, poi il resto in proporzione, mai oltre 10*peso+2
        quota = {x["id"]: (1 if x.get("frequenza", 0) >= 0.10 else 0) for x in vals}
        # la prova di copertura chiede almeno 3 valori diversi dove la scheda ne ha 3: se i valori >=10% sono solo due,
        # entra una volta anche il raro più frequente (cavallo: criniera rasata 0,08)
        rari = sorted([x for x in vals if not quota[x["id"]]], key=lambda x: -x.get("frequenza", 0))
        while sum(1 for q in quota.values() if q) < min(3, len(vals)) and rari:
            quota[rari.pop(0)["id"]] = 1
        while sum(quota.values()) < n:
            cand = [x for x in vals if quota[x["id"]] < int(10 * x.get("frequenza", 0) + 2)]
            w = np.array([x.get("frequenza", 0) for x in cand]) + 1e-6
            quota[cand[int(rng.choice(len(cand), p=w / w.sum()))]["id"]] += 1
        lista = [k for k, q in quota.items() for _ in range(q)]
        rng.shuffle(lista)
        # assegna rispettando solo_se: prova scambi
        def lecito(x, o):
            return all(o.get(a, None) in (b if isinstance(b, list) else [b]) for a, b in (x.get("solo_se") or {}).items() if a in o)
        for i in range(n):
            if var["id"] in out[i]:          # già imposto da un valore scelto prima (es. maiale cinto → disegno cinghiato)
                continue
            ok = False
            for j in range(i, n):
                x = next(v for v in vals if v["id"] == lista[j])
                if lecito(x, out[i]):
                    lista[i], lista[j] = lista[j], lista[i]; ok = True; break
            if not ok:                        # nessuno scambio possibile: il valore lecito più frequente
                lec = [v for v in vals if lecito(v, out[i])] or vals
                lista[i] = max(lec, key=lambda v: v.get("frequenza", 0))["id"]
            out[i][var["id"]] = lista[i]
            x = next(v for v in vals if v["id"] == lista[i])
            for a, b in (x.get("imposta") or {}).items():     # ciò che il valore impone vale anche per le variabili estratte dopo
                if a not in out[i] and a in ids_var: out[i][a] = b
    return out


if __name__ == "__main__":
    print(json.dumps(strati(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 1), ensure_ascii=False))
