# Scheda: curve di livello

**Cosa fa.** Disegna sul modello una linea ogni passo di distanza dal corpo, col colore dello strato: si leggono
bombature, raccordi e pieghe. Specifica 018.

**Come è fatto.** `src/strati/curve.ts` (funzioni pure: `distanzaAngoli`, `rampa`, programma grafico dai nodi),
`src/pagina/strati.ts` (pulsante «〰 Curve di livello» e passo).

**Dati.** Nessuna voce propria: usa le distanze per punto della voce «strati». Passo e acceso nelle impostazioni della
pagina (`banco.passoCurve`, `banco.curve`).

**Misure (21/12, orco nel container).** Accese in meno di 0,1 s dopo gli strati.

**Prove.** `test/curve.test.ts` (3) e `prove/curve-finestra.cjs`.
