# Anello «ricetta»: legge cosa fare. Una ricetta è un pezzo con scelte, cursori, stile, contesto e seme (ricetta/1).
import json, os
# cartella delle regole calcolata qui (senza importare regole.py, che vuole numpy): così la prova del repository la usa da sola
CARTELLA_REGOLE = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "regole")

def carica(r):
    """Ricetta da dict, da testo json, da percorso o da nome (regole/ricette/<nome>.json)."""
    if isinstance(r, dict):
        r = dict(r)
        # {"id":"angolo","seme":5,"lusso":0.7}: la ricetta con quel nome, con i valori passati sopra
        if "pezzo" not in r and "figli" not in r and "id" in r:
            b = carica(r["id"]); b.update(r); return b
        return r
    r = str(r)
    if r.strip().startswith("{"): return carica(json.loads(r))
    if os.path.exists(r): return carica(json.load(open(r, encoding="utf-8")))       # anche un file {"id":…} si compone
    return carica(json.load(open(os.path.join(CARTELLA_REGOLE, "ricette", r + ".json"), encoding="utf-8")))

def esegui(S):
    r = S.ricetta
    if "base" in r:                       # una ricetta può partire da un'altra e cambiarne solo una parte
        b = carica(r["base"]); b.update({k: v for k, v in r.items() if k != "base"})
        b["scelte"] = {**carica(r["base"]).get("scelte", {}), **r.get("scelte", {})}; r = S.ricetta = b
    S.pezzo = r["pezzo"]; S.seme = int(r.get("seme", 1))
    S.scelte = dict(r.get("scelte", {})); S.cursori = dict(r.get("cursori", {})); S.stile = r.get("stile", "neutro")
    S.lusso = r.get("lusso")             # cursore del lusso 0-1 (None = schede estratte coi pesi, come prima)
