# Anello «contesto»: ciò che arriva da chi chiama (una stanza, una tavolata) più ciò che dice la ricetta.
# Il contesto guida dove cadono i segni (es. il lato del passaggio) e, col «luogo» (regole/luoghi/<luogo>.json),
# può spostare scelte e cursori di tutta la scena senza toccare il lusso: es. tenuta abbandonata -> stato «in rovina».
# Le scelte del master nella ricetta vincono sul luogo.
import json, os
from regole import CARTELLA_REGOLE

def esegui(S):
    S.contesto = {**S.ricetta.get("contesto", {})}
    l = S.contesto.get("luogo")
    if l:
        p = os.path.join(CARTELLA_REGOLE, "luoghi", f"{l}.json")
        if os.path.exists(p):
            L = json.load(open(p, encoding="utf-8"))
            S.scelte = {**L.get("scelte", {}), **S.scelte}; S.cursori = {**L.get("cursori", {}), **S.cursori}
            S.contesto["luogo_scheda"] = L["id"]
        else: S.contesto["luogo_avviso"] = f"luogo «{l}» senza scheda: nessun effetto"
    S.registro_catena["contesto"] = S.contesto
