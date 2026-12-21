# 003 · Schede come un browser

Richiesta di Nico (21/12/2026): «porta l'impostazione browser in tutti i banchi». Una finestra sola e dentro le cose
aperte come schede, con la striscia della base comune (`../comune/src/schede.ts`, colore `COLORI_BANCHI['bottega-pittura']`).

## Cosa fa

1. Scheda **«Bottega»** (chiave `bottega`): il catalogo di sempre, con la colonna degli stili e degli arrivi. «+» e
   Ctrl+T la riaprono o la portano davanti.
2. **«Apri in una scheda»** sulla scheda di uno stile: lo stile da solo, nella sua scheda (chiave = codice `STL-nnnn`,
   nome = nome dello stile), senza la colonna del catalogo. Se è già aperta viene davanti.
3. Una modifica in una scheda (aggiungi, togli, versione, profili, annulla) fa rileggere le altre: nessuna scheda
   mostra un catalogo vecchio.
4. Al riavvio tornano le schede aperte (`<userData>/schede.json`); la Bottega c'è sempre. Chiusa l'ultima scheda il
   programma si chiude. Tasti del browser: Ctrl+Tab, Ctrl+1…9, Ctrl+T, Ctrl+W.
5. Quando arriverà «Applica a un modello» (specifica 004), ogni lavoro su un modello avrà la sua scheda.

## Fatto quando

Prova nella finestra (`prove/schede-finestra.cjs`): Bottega all'avvio col colore blu, stile aperto in una scheda col
suo nome e senza colonna, tolto lì e visto tolto nella Bottega, schede di nuovo aperte al riavvio.
