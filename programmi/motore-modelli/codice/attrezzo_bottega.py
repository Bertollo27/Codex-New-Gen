# Attrezzo di bottega: passa dalla catena degli anelli (codice/catena.py, ordine in regole/catena.json); forma in codice/forme/attrezzo_bottega.py.
# Uso: python3 attrezzo_bottega.py SEME CARTELLA   (scelte in SCHEDE='{"attrezzo":"incudine"}', cursori in CURSORI, contesto in CONTESTO)
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import catena
_j = lambda k: json.loads(os.environ.get(k, "{}") or "{}")
catena.esegui({"pezzo": "attrezzo_bottega", "seme": int(sys.argv[-2]), "scelte": _j("SCHEDE"), "cursori": _j("CURSORI"),
               "contesto": _j("CONTESTO"), "stile": os.environ.get("STILE", "neutro")}, sys.argv[-1])
