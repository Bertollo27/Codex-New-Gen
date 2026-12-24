# Finiture del legno comuni a tutti i mobili (variabile «finitura» delle schede-variabili: tavolo, seduta, cassa…).
# Cambiano i colori del legno PRIMA della superficie: la forma la chiama subito dopo aver letto le sue variabili.
# I nomi dei valori cambiano un poco da una scheda all'altra (grezza / grezza_d_ascia, lucidata / lucidata_cera):
# qui sono raccolti per famiglia, così ogni scheda nuova riusa la stessa resa.
import numpy as np

GREZZA = ("grezza", "grezza_d_ascia")
OLIATA = ("oliata_o_cerata", "lucidata_cera")
LUCIDA = ("lucidata",)
DIPINTA = ("dipinta",)
DORATA = ("dorata", "doratura")
TINTE = [(0.55, 0.22, 0.12), (0.25, 0.36, 0.22), (0.28, 0.36, 0.50)]    # terra rossa, verde, azzurro di guado (misura d'uso)

def applica_finitura(valore, legno, caso):
    """Modifica legno.COL secondo la finitura. caso: generatore del pezzo (R.caso("tinta")). Torna una riga per il registro."""
    COL, COL0, lin = legno.COL, legno.COL0, legno.lin
    if valore in DIPINTA:
        t = lin(TINTE[int(caso.integers(0, len(TINTE)))])
        for k, f in (("base", 1.0), ("chiaro", 1.15), ("vena", 0.85)): COL[k] = t * f
        COL["consumato"] = COL0["chiaro"].copy()                       # dove la vernice è consumata riaffiora il legno
        return "dipinta: tinta a terra, il legno riaffiora dove si consuma"
    if valore in OLIATA or valore in LUCIDA:
        f = 0.82 if valore in OLIATA else 0.72
        for k in ("base", "vena", "chiaro"): COL[k] = COL[k] * f
        return "oliata o a cera: legno più scuro e caldo" if valore in OLIATA else "lucidata: legno scuro"
    if valore in GREZZA:
        for k in ("base", "chiaro"): COL[k] = COL[k] * 0.9 + lin((0.45, 0.42, 0.38)) * 0.1
        return "grezza: legno ingrigito, segni d'ascia"
    if valore in DORATA:
        legno.DORATURA = True
        return "dorata: oro sui rilievi e sugli spigoli"
    return None
