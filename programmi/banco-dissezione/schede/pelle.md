# Scheda: pelle anatomica

**Cosa fa.** Mette sopra lo scheletro del modello una pelle continua (MakeHuman CC0) con cursori e ricette, la adatta al
modello e la tiene sempre dentro il disegno. Specifica 017.

**Come è fatto.** `src/pelle/pelle.ts` (funzioni pure: `leggiPelle`, `posaPelle`, `adattaPelle`, `adattaCursori`,
`contieniPelle`), `src/pelle/forme.ts` (testo del fascicolo), `src/pelle/salva-pelle.ts` (Node: azione `banco.pelle`),
`src/pagina/pelle.ts`. Il corpo sta in `corpi/` (con gli script che lo preparano e il credito).

**Dati.** Voce «pelle» (`pelle-banco/1`), versione 1, dietro «✓ Approva il manichino».

**Misure (21/12, orco nel container).** Pelle da sola 1,9 s dopo l'approvazione; punti fuori dal disegno 4,7 % → 0,9 %;
una ricetta rimessa nel disegno e salvata in 0,56 s.

**Prove.** `test/pelle.test.ts` (6) e `prove/pelle-finestra.cjs`.
