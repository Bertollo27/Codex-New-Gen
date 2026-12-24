# Tavolo: ora passa dalla catena degli anelli (codice/catena.py, ordine in regole/catena.json).
# La forma della macrocategoria sta in codice/forme/tavolo.py; questo file resta per chi lo lancia come prima.
# Uso: python3 tavolo.py SEME CARTELLA   (schede in SCHEDE='{"livello":"lussuosa"}', cursori in CURSORI, contesto in CONTESTO,
#      stile in STILE)
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import catena
_j = lambda k: json.loads(os.environ.get(k, "{}") or "{}")
catena.esegui({"pezzo": "tavolo", "seme": int(sys.argv[-2]), "scelte": _j("SCHEDE"), "cursori": _j("CURSORI"),
               "contesto": _j("CONTESTO"), "stile": os.environ.get("STILE", "neutro")}, sys.argv[-1])
