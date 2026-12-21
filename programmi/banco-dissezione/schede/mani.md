# Scheda: punti delle mani

**Cosa fa.** Aggiunge allo scheletro i 21 punti di ogni mano, stimati dalla mano della bambola, da sistemare a mano.
Specifica 013.

**Come è fatto.** `src/scheletro/mano.ts` (nomi, ossa, quali punti sono della mano; senza three.js),
`src/bambola/mano.ts` (punti della mano della bambola e mano portata sul modello), `centroSpessore` e `normalePalmo` in
`src/scheletro/sezioni.ts`; nella pagina `PannelloScheletro.aggiungi` e i pulsanti 🖐 in `src/pagina/pagina.ts`.

**Dati.** Nella voce «scheletro» (punti `palmo_S`, `nocca_indice_S`, `giunto2_indice_S`, `giunto3_indice_S`,
`apice_indice_S`… con `stimato: "dalla mano della bambola"` finché non si ritoccano). Rifare le foto toglie la mano.

**Misure (21/12, orco nel container).** 21 punti in 156 ms, vista vicina sulla mano. Sull'orco con uno scheletro di
prova la mano della bambola non combacia con la sua (mano più grossa): C sulle nocche avvisa finché il punto non sta
sulla mano.

**Prove.** `test/mano.test.ts` (4, bambola finta con le dita) e `prove/mani-finestra.cjs`.
