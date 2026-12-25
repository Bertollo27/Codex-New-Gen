# Banco da lavoro: passa dalla catena degli anelli (codice/catena.py, ordine in regole/catena.json); forma in codice/forme/banco_da_lavoro.py.
# Uso: python3 banco_da_lavoro.py SEME CARTELLA   (scelte in SCHEDE='{"tipo":"banco_con_morsa_di_legno"}', cursori in CURSORI, contesto in CONTESTO)
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import catena
_j = lambda k: json.loads(os.environ.get(k, "{}") or "{}")
catena.esegui({"pezzo": "banco_da_lavoro", "seme": int(sys.argv[-2]), "scelte": _j("SCHEDE"), "cursori": _j("CURSORI"),
               "contesto": _j("CONTESTO"), "stile": os.environ.get("STILE", "neutro")}, sys.argv[-1])
