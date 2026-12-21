# Scheda: 🧠 Completa col riconoscitore

**Cosa fa.** Dalla scelta azzurra (un pezzo della cosa, es. un lembo di mantello) chiede al riconoscitore a zone la
cosa intera nelle foto, poi aggiunge alla scelta le isole dei pattern che ci cadono dentro per almeno il 60%. I bordi
restano quelli precisi del pattern. Specifica 010.

**Come è fatto.** `src/colore/completa.ts` (funzioni pure: isole delle famiglie, isole coperte);
`src/riconoscitore/lavoro.ts` (`chiediCompleta`, `esitoCompleta`); porte `banco:completa` e `banco:completa-esito` in
`src/programma/principale.ts`; `src/pagina/riconoscitore.ts` (pulsante, attesa, scelta); `PannelloColore.perCompleta`.

**Misure (21/12/2026, container).** Orco: dal clic all'esito 5,4 s col riconoscitore finto (risponde subito; il lavoro
vero col SAM sul pc2 chiede di più).

**Limiti.** Il riconoscitore vero non gira nel container: la prova usa un riconoscitore finto, il primo lavoro vero si
guarda sul pc2. La soglia del 60% è quella del cantiere (Aurencast, mantello): non ancora regolabile.

**Prove.** `test/riconoscitore.test.ts` (3 prove di Completa) e `prove/completa-finestra.cjs`.
