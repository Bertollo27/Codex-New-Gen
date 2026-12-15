# Compiti: Cassaforte e centralino del nucleo

**Da**: [spec.md](spec.md), [plan.md](plan.md)

## Fase 1 · Fondamenta
- [x] T001 Azioni asincrone: `server/avvio.ts` attende `esegui`.
- [x] T002 Codici fissi con àncora in `server/nucleo/codici.ts`.
- [x] T003 Tipi condivisi (Spina, Servizio, Connessione, ChiaveCustodita, RisultatoRicerca, VoceRegistro) in `condiviso/tipi.ts`.

## Fase 2 · Storia 1, cassaforte (P1)
- [x] T004 `server/nucleo/cassaforte.ts`: AES-256-GCM, chiave fuori dai dati, elenco senza valori, uso solo interno, chiavi «da reinserire» se la chiave manca.
- [x] T005 [Prova] `test/cassaforte.test.ts`: niente valore in chiaro su disco né nelle risposte; file copiato senza chiave illeggibile; chiave vuota rifiutata.

## Fase 3 · Storia 2, ricerca per spina (P1)
- [x] T006 `server/centralino/licenze.ts`: licenze ammesse e crediti.
- [x] T007 `server/centralino/servizi.ts`: Freesound, Openverse, Poly Haven, Forge.
- [x] T008 `server/centralino/centralino.ts`: ricerca comune in parallelo con tempo massimo, filtro licenze e tag, chiave coperta negli errori.
- [x] T009 [Prova] `test/centralino.test.ts`: due servizi sulla stessa spina, licenze scartate, credito, servizio in errore o lento, tag.

## Fase 4 · Storia 3, governo delle connessioni (P2)
- [x] T010 Collega, cambia, scollega, prova, registro delle operazioni.
- [x] T011 Azioni del catalogo in `server/azioni/centralino.ts`, iscritte in `indice.ts`.
- [x] T012 [Prova] spenta non interrogata, scollegata senza chiave, registro senza chiavi, nessuna azione restituisce una chiave.

## Fase 5 · Chiusura
- [x] T013 `docs/metodo.md` (com'è fatto adesso), `docs/pezzi.md`, `CLAUDE.md`.
- [x] T014 `npm test` e `npm run typecheck` verdi.
- [x] T015 Scarti permanenti (Nico 15/12/2026): `centralino.scarta|scarti|riprendi`, la ricerca li salta; prova in `test/centralino.test.ts`.
