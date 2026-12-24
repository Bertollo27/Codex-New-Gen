# Schede (formato scheda/1 e materiale/1)

Lo script di un pezzo (es. codice/sedia.py) tiene solo la **struttura minima della macrocategoria** (una sedia ha gambe, sedile, schienale).
Tutto quello che cambia il tipo sta in **schede a dati**, ognuna con le sue regole: livello (povera, comune, lussuosa), stato (nuova, usata, vecchia),
materiale (tipi di legno), famiglie di gambe, traverse, schienale, cresta. Una scheda può:

- `campi`: cambiare una misura del pezzo: `{"campo": [min, max], "moda": m}` la sostituisce, `{"per": k}` la moltiplica, `{"somma": s}` la sposta;
- `scelte`: vincolare una scelta di struttura del pezzo: `{"solo": [...]}`, `{"esclude": [...]}`, `{"conteggi": {"opzione": +peso}}`;
- `preferenze`: spostare la probabilità delle schede dei gruppi che vengono dopo (es. lussuosa → noce, gambe a sciabola);
- `parti`: `{"aggiungi": ["braccioli", "intarsi"], "togli": [...]}`: parti che lo script costruisce solo se la scheda le chiede;
- `cursori` (preset, es. stato) e `cursori_per` (moltiplica un cursore, es. povera → asimmetria × 1,4).

Campi per il pannello: `id`, `gruppo`, `titolo`, `descrizione`, `peso` (probabilità di partenza), `fonte`.

## Precedenza (nei conflitti)
1. **Scelta esplicita del master** (pannello o `SCHEDE='{"livello": "sedia.livello.lussuosa"}'`): vince sempre; se viola un vincolo resta e il registro porta l'avviso «contro il vincolo di …».
2. **Vincoli** (`solo`, `esclude`): vincono sulle preferenze e sui pesi; se due vincoli lasciano zero opzioni vince la scheda che viene dopo nell'ordine, con avviso.
3. **Campi**: si applicano nell'ordine dei gruppi (`schede.ordine` nel file del pezzo); a parità di misura la scheda dopo sostituisce, `per` e `somma` si accumulano (come i «modificatori» della rete delle regole).
4. **Preferenze e conteggi** si sommano ai pesi (mai sotto zero).
5. I **cursori del master** vincono sul preset dello stato; `cursori_per` si applica dopo.

Il registro di ogni pezzo (`sedia.json` in uscita, campo `schede`) dice quali schede sono state usate e perché.
