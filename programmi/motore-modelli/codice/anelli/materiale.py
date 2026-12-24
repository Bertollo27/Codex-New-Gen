# Anello «scelta del materiale»: risolve le schede fino al materiale compreso (stato, livello, materiale).
# Il materiale viene prima della struttura perché la vincola (spessori, intagli, rotture): le sue schede possono
# cambiare campi e scelte come ogni altra scheda.
from schede import RegoleSchede

def esegui(S):
    S.R = RegoleSchede(S.pezzo, S.seme, cursori=S.cursori, scelte=S.scelte, gruppi=None, pesi_stile=S.pesi_stile, lusso=S.lusso,
                     uso=(getattr(S, 'contesto', None) or {}).get('uso'), scale=(getattr(S, 'contesto', None) or {}).get('scale'), misure=S.ricetta.get('misure'))
    S.R.risolvi(S.R.gruppi_fino_a("materiale"))
