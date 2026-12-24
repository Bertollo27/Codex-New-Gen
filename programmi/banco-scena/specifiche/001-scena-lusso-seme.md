# Specifica 001 · Scena dell'angolo, cursore del lusso, nuovo seme

**Richiesta** (Nico 24/12/2026 18:40): provare il nuovo schema degli script generatori (motore procedurale a catena)
con la scena dell'angolo, un cursore del lusso e un pulsante che rigenera il seme, in un banco nuovo sulla base degli altri.

## Cosa deve fare

1. Una finestra sola, scene in schede (base comune); la prima è l'angolo di stanza; le schede si riaprono all'avvio.
2. Scena 3D a tutto schermo; sotto, una barra con i cursori letti dal pannello del motore e «🎲 Nuovo seme» col numero del seme.
3. Il cursore genera al rilascio; il seme nuovo è sempre diverso da quello di prima; stesso seme e cursori = stessa scena.
4. Pezzi mostrati man mano; la scena vecchia resta finché la nuova non la sostituisce; una generazione superata si ferma.
5. Scene fatte su disco e rimostrate senza motore: una cartella per seme e lusso, con un'impronta corta quando ci sono cursori o scelte.
6. Errori del motore (manca, Python senza bpy, si ferma) in un avviso leggibile che resta finché non si clicca o si rigenera: dove si è fermato (dopo quali pezzi), il perché in una riga, il file `errore.txt` col registro intero. I pezzi nuovi arrivati a metà si tolgono e torna intera la scena di prima; il banco non si blocca.
8. All'apertura, se la scena chiesta non è fatta, si mostra subito la più recente già fatta o quella allegata al programma; l'avanzamento dice il pezzo in costruzione, i pezzi pronti e i secondi.
7. Menu a scelta dal pannello del motore («scelte»: campo della ricetta, valori, predefinito = automatico che non si scrive); avvisi del motore (`{"evento":"avviso"}`) in un avviso giallo fisso, ripetuto quando la scena si rimostra.

## Prove

`test/motore.test.ts`, `test/regia.test.ts`, `test/pannello.test.ts` (caso normale, limite ed errore, motore finto);
`prove/finestra.cjs` a schermo.
