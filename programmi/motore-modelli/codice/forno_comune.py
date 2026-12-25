# Forno comune: passa dalla catena degli anelli (codice/catena.py, ordine in regole/catena.json); forma in codice/forme/forno_comune.py.
# Uso: python3 forno_comune.py SEME CARTELLA   (scelte in SCHEDE='{"forno":"casetta_del_forno","cupola":"mattoni"}', cursori in CURSORI, contesto in CONTESTO)
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import catena
_j = lambda k: json.loads(os.environ.get(k, "{}") or "{}")
catena.esegui({"pezzo": "forno_comune", "seme": int(sys.argv[-2]), "scelte": _j("SCHEDE"), "cursori": _j("CURSORI"),
               "contesto": _j("CONTESTO"), "stile": os.environ.get("STILE", "neutro")}, sys.argv[-1])
