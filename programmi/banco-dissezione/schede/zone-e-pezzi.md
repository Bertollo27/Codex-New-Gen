# Scheda: zone e pezzi

**Cosa fa.** Legge la scansione a pezzi del modello, la mostra zona del corpo per zona, fa ritoccare i pezzi con gli
attrezzi del colore, confermare la divisione e dare gruppo e tag. Specifica 020.

**Come è fatto.** `src/colore/proposta.ts` (controllo e pezzi dalla proposta, funzioni pure), `src/archivio/ponte.ts`
(`importaProposta`), `src/archivio/libreria.ts` (la scansione accanto al modello), `src/colore/zone.ts` (campi nuovi),
`src/pagina/colore.ts` (revisione, ⤵, conferma, gruppo e tag), `src/pagina/disegno.ts` (riquadri delle zone), `src/riconoscitore/lavoro.ts` (`scansione`: lavoro scansione/1)
e `src/pagina/scansione.ts` (la chiede da sola all'apertura e ripassa ogni 10 s).

**Dati.** Voce «pezzi_proposta» (pezzi-proposta/1, importata). I pezzi sono zone della voce «colore» (zone-colore/1) con
`corpo`, `gruppo`, `tag`; le zone confermate e quelle in più stanno con loro.

**Prove.** `test/proposta.test.ts`, `test/scansione.test.ts`, `prove/zone-finestra.cjs` e `prove/scansione-finestra.cjs`.
