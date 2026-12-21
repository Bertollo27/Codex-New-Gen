# Scheda: spezzato e approvazione del manichino

**Cosa fa.** Monta la bambola dentro il modello, pezzo per pezzo sul suo osso, e lascia a Nico l'approvazione del
manichino che apre strati, gusci e pelle. Specifica 014.

**Come è fatto.** `src/bambola/spezzato.ts` (funzioni pure: `catenaTarata`, `nelloSpezzato`), `src/bambola/salva-spezzato.ts`
(Node: azione `banco.spezzato`, controllo della grossezza, voce «spezzato»), `src/pagina/spezzato.ts` (si monta da sola,
👁, ✓ Approva il manichino).

**Dati.** Voce «spezzato» (versione 1): `gruppi` {perno `pos`, rotazione `q`, matrice `S` per righe}, `traverso`, `info`,
`grossezza`. Approvazione «manichino».

**Misure (21/12, orco nel container).** Spezzato montato in 130 ms dopo «✓ Scheletro ufficiale». Senza la grossezza le
braccia della bambola restano sottili dentro le maniche dell'orco.

**Prove.** `test/spezzato.test.ts` (4) e `prove/spezzato-finestra.cjs`.
