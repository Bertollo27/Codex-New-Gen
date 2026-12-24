# Anello «forma»: costruisce le parti della macrocategoria (codice/forme/<pezzo>.py) nel loro sistema locale.
# Il file della forma riceve R (regole risolte), CTX (contesto), SEME_P; registra le parti con legno.pezzo(),
# che in catena lascia le fasi seguenti (usura, superficie, montaggio) agli anelli dopo.
import os
QUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def esegui(S):
    import legno
    legno.DIFFERITO = True
    legno.imposta(S.seme, S.R.cursori, S.R.materiale, S.R.tessuto)
    # un tipo che cambia del tutto la struttura (ceppo, seduta a X, a cassa…) porta la sua forma: regole/<pezzo>.json «forme_per_tipo»
    alt = S.R.dati.get("forme_per_tipo", {}).get((S.R.usate.get("tipo") or {}).get("id", ""))
    f = os.path.join(QUI, "forme", f"{alt or S.pezzo}.py")
    ns = {"R": S.R, "CTX": S.contesto, "SEME_P": S.seme, "__name__": f"forma_{S.pezzo}", "__file__": f}
    exec(compile(open(f, encoding="utf-8").read(), f, "exec"), ns)
    S.ns = ns
    legno.esegui_fase("forma")
