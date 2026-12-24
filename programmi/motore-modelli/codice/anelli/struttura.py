# Anello «struttura»: risolve le altre schede del pezzo (famiglie di parti, parti aggiunte o tolte).
from schede import RegoleSchede

def esegui(S):
    if getattr(S, "R", None) is None:      # catena riordinata senza l'anello del materiale: si parte da qui
        S.R = RegoleSchede(S.pezzo, S.seme, cursori=S.cursori, scelte=S.scelte, gruppi=None, pesi_stile=S.pesi_stile, lusso=S.lusso)
    S.R.risolvi(S.R.ordine)
