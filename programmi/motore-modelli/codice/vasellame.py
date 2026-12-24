# Vasellame: passa dalla catena degli anelli (codice/catena.py, ordine in regole/catena.json); forma in codice/forme/vasellame.py.
# Uso: python3 vasellame.py SEME CARTELLA   (scelte in SCHEDE='{"forma":"brocca"}', cursori in CURSORI, contesto in CONTESTO)
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import catena
_j = lambda k: json.loads(os.environ.get(k, "{}") or "{}")
catena.esegui({"pezzo": "vasellame", "seme": int(sys.argv[-2]), "scelte": _j("SCHEDE"), "cursori": _j("CURSORI"),
               "contesto": _j("CONTESTO"), "stile": os.environ.get("STILE", "neutro")}, sys.argv[-1])
