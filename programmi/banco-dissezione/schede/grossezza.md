# Scheda: taratura della grossezza

**Cosa fa.** Misura quanto è grosso il modello attorno a ogni pezzo della bambola e ingrossa (o sposta) il pezzo, così la
bambola riempie il corpo restando dentro. Specifica 015.

**Come è fatto.** `src/bambola/grossezza.ts` (funzioni pure: `taraGrossezza`, `triangoliBambola`), chiamata dalla pagina in
`src/pagina/spezzato.ts` prima di `banco.spezzato`; pulsante «⚖ Ritara la grossezza».

**Dati.** Nessuna voce nuova: la grossezza per gruppo (`f`, `sposta`) è un parametro firmato della voce «spezzato».

**Misure (21/12, orco nel container, bambola RIF-0001).** Misura e montaggio 1,2 s; ritaratura 1 s. Bambola finta: 20 ms.

**Prove.** `test/grossezza.test.ts` (5) e `prove/grossezza-finestra.cjs`.
