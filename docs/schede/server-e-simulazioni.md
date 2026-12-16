# Server e simulazioni

> Quando leggerla: quando si aggiunge un'azione vera o simulata, o si tocca l'avvio del server.

Server: `server/avvio.ts` (porta 4500). `POST /api/azione` e `GET /api/catalogo` per le azioni vere (nessuna per ora), `/api/banco/<chiave>` per i dati delle simulazioni, e la pagina costruita.

Simulazioni attive: `navigazione.*` (sigillo), `plasma.*` e `nota.*` (Plasma e note), `francobollo.*` (album), `pagina.leggi` (cosa contiene ogni pagina), `campagna.*` (ingresso), `bolle.*` e `fuoco.*` (tool a bolle), `bacheca.*` (Bacheca), `preparazione.*` (Bacheca di Officina). Elenco in `client/src/simulazioni/indice.ts`.

Prove: `test/pagine-senza-logica.test.ts`, `test/simulazioni.test.ts`.
