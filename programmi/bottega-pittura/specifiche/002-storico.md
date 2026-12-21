# 002 · Salvataggi e annulla

Richiesta di Nico (21/12/2026): «lo stesso sistema di salvataggi e annulla lo vogliamo anche sugli altri banchi». È
lo stesso sistema del Banco di Dissezione 0.5.0, sulla stessa base comune (`../comune/src/storico.ts`).

## Cosa fa

1. **Una copia a ogni modifica**: ogni volta che `catalogo.json` o `profili/STL-nnnn.json` cambiano, la versione di prima
   va in `storico/<file>/000001.json…` (scrittura con storico della base comune). Una scrittura uguale non conta.
   Anche la prima modifica si annulla: il file che non c'è ancora si scrive prima vuoto.
2. **Le ultime 20 versioni** per file (`STORICO` della base comune); le più vecchie si tolgono da sole.
3. **Un solo ordine**: `storico/ordine.json` ricorda quale file è stato toccato, così «↶ Annulla» rimette sempre
   l'ultima modifica, qualunque file sia (catalogo o profili).
4. **Anche dopo una chiusura improvvisa**: lo storico e l'ordine stanno sul disco, non nella finestra.
5. **«↶ Annulla (n)»** in alto e **Ctrl+Z** (non dentro un campo di testo): n = quante modifiche si possono annullare.
   Niente da annullare → BC-0013. Ogni annulla è una riga `annulla` nel registro.
6. **«⚠ Non salvato»** fisso in alto quando un'azione che scrive non riesce; sparisce al primo salvataggio riuscito.
7. **«↷ Ripeti (n)»**, Ctrl+Y e Ctrl+Maiusc+Z (Nico 21/12: «oltre all'undo ci deve essere il redo», nomi comuni a tutti
   i banchi): rimette l'ultima modifica annullata, che si può di nuovo annullare. L'ordine dei file annullati sta in
   `storico/ripeti.json`, le versioni in `storico/<file>/ripeti/` (base comune). Una modifica nuova svuota i ripeti di
   tutti i file. Niente da ripetere → BC-0013. Ogni ripeti è una riga `ripeti` nel registro.
8. **Avviso di chiusura** (Nico 22/12, base comune `chiusura.ts`): chiudendo una scheda o la finestra, se c'è qualcosa
   non sul disco compare il conto con «Salva tutti», «Continua senza salvare», «Annulla». Nella Bottega ogni azione
   salva da sé: restano i ritocchi ai cursori non salvati come profilo (Salva tutti li salva come profilo «Ritocchi del
   <data e ora>») e un salvataggio fallito (resta nel conto finché non riesce).
9. **Copie datate** (Nico 22/12, base comune `copie.ts`): una ogni ora di lavoro e una alla chiusura in
   `copie-datate/AAAA-MM-GG_HH-MM_<motivo>/`, solo i file cambiati (gli uguali collegati), tutte per 7 giorni e l'ultima
   del giorno fino a 30; fuori `in-arrivo/`. All'uscita il programma aspetta la copia (al massimo un minuto).
10. Annullare un'aggiunta toglie lo stile dal catalogo ma la cartella `stili/STL-nnnn/vN/` resta: riaggiungendo lo
   stesso pacchetto si riusa; con un contenuto diverso è BP-0005.

## Fatto quando

Prove (`test/storico.test.ts`): prima aggiunta annullata, ordine fra catalogo e profili, programma riaperto, limite di
20, riaggiunta dopo l'annulla, azioni della pagina, ripeti fra file diversi, ripeti svuotati da una modifica nuova. Prova nella finestra (`prove/annulla-finestra.cjs`): aggiungi,
togli, chiusura di botto, avviso di chiusura e copia datata (`prove/non-salvato-finestra.cjs`), «↶ Annulla», Ctrl+Z, Ctrl+Y, «↷ Ripeti», salvataggio rotto con l'avviso fisso e poi riuscito.
