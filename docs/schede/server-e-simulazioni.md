# Server e simulazioni

> Quando leggerla: quando si aggiunge un'azione vera o simulata, o si tocca l'avvio del server.

Server: `server/avvio.ts` (porta 4500). `POST /api/azione` e `GET /api/catalogo` per le azioni vere (nessuna per ora), `/api/banco/<chiave>` per i dati delle simulazioni, e la pagina costruita.

Simulazioni attive: `navigazione.leggi` (sigillo), `nota.*` (note e chat), `pagina.leggi` (cosa contiene ogni pagina), `campagna.*` (ingresso), `bolle.*` e `fuoco.*` (tool a bolle), `bacheca.*` (Bacheca), `preparazione.*` (Bacheca di Officina). Elenco in `client/src/simulazioni/indice.ts`.

Prove: `test/pagine-senza-logica.test.ts`, `test/simulazioni.test.ts`.

Errori (16/12/2026): una sola classe `Errore` con codice fisso in `condiviso/errori.ts` (elenco `CODICI_ERRORE`, NG-0000 = ancora senza codice). Le risposte d'errore portano `codice`. Le simulazioni ne tengono una copia di forma, perché da `condiviso/` prendono solo i tipi. `test/errori.test.ts` impedisce che gli errori senza codice aumentino: un errore nuovo nasce col suo codice.
