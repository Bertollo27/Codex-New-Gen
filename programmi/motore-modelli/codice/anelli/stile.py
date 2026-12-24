# Anello «stile»: calibra i pesi delle regole (regole/stili/<nome>.json, campo «pesi» = moltiplicatori dei cursori).
# Nella rete uno stile è una diversa calibrazione delle stesse regole: vale per tutti gli anelli che seguono.
import json, os
from regole import CARTELLA_REGOLE

def esegui(S):
    p = os.path.join(CARTELLA_REGOLE, "stili", f"{S.stile}.json")
    st = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {"id": S.stile, "pesi": {}, "avviso": "stile non trovato: pesi neutri"}
    S.pesi_stile = dict(st.get("pesi", {}))
    S.registro_catena["stile"] = {"id": st.get("id", S.stile), "pesi": S.pesi_stile}
