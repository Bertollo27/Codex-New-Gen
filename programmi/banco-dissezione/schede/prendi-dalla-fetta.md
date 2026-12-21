# Scheda: ✂ Prendi dalla fetta

**Cosa fa.** Con un clic sulla linea di una fetta prende tutto lo strato (mantello, fodera, piastra) e lo porta nella
scelta azzurra della fase Colore. Specifica 008.

**Come è fatto.** `src/colore/fetta.ts` (funzione pura: taglio, anelli, cammino sul modello fra due fette, buchi, vicini
dei triangoli); `src/pagina/fette.ts` ha il pulsante e il clic; `src/pagina/pagina.ts` collega fette e Colore;
`PannelloColore.prepara` e `aggiungiAScelta` ricevono il risultato.

**Misure (21/12/2026, container).** Sfera di prova da 3,1 milioni di triangoli presa tutta in 1,2 s; orco (23 mila
triangoli) 90 ms; nella finestra, dal clic alla scelta, 0,4 s.

**Limiti.** Uno strato saldato al corpo (stessa maglia, come i modelli tipo Harley) può non staccarsi: il cammino
passa anche dal corpo e l'anello può «fondersi». Non ancora provato su un modello così (Harley è fuori dalle prove). Su un tubo che si allarga di colpo ci si ferma anche se è lo stesso pezzo: si clicca di
nuovo sopra l'allargamento e le due prese si sommano.

**Prove.** `test/fetta.test.ts` (4) e `prove/fetta-finestra.cjs`.
