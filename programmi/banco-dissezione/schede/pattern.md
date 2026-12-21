# Scheda: pattern della texture

**Cosa fa.** Divide da solo la pittura del modello in famiglie simili; Nico le corregge e le porta nelle zone una alla
volta. Specifica 006.

**Come è fatto.** `src/colore/pattern.ts` (funzioni pure: firme, famiglie, unisci, dividi, triangoli ↔ punti,
materiale proposto); `src/colore/zone.ts` controlla e salva la voce `famiglie`; `src/pagina/pattern.ts` è il
pannello; `src/pagina/colori.ts` legge le immagini una volta sola per colori e firme.

**Misure (21/12/2026, container, scheda video software).** Aurencast (3,1 milioni di triangoli): firme 1,7 s, famiglie
0,9 s; apertura con colori e famiglie 13,5 s (lettura della texture 3,6 s); riapertura 0,6 s. Prima delle due
correzioni le firme costavano 4,2 s (vicini contati due volte; firma per angolo invece che per vertice).

**Limiti.** Su modelli con la luce dipinta nella texture le famiglie seguono anche ombre e riflessi: si uniscono a
mano. Le famiglie del cantiere (voce `pattern`) non si leggono qui: hanno un'altra numerazione dei punti.

**Prove.** `test/pattern.test.ts` (4) e `prove/pattern-finestra.cjs`.
