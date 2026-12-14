# Compiti: Codici fissi, indici e database della campagna

**Da**: [spec.md](spec.md), [plan.md](plan.md)

## Fase 1 · Database (Storia 3)
- [x] T001 `server/db/campagna.ts`: un file per campagna, migrazioni in transazione, versione nel file, rifiuto delle versioni più nuove.
- [x] T002 `server/db/migrazioni/001-entita.sql`: `mondo_entita`.
- [x] T003 [Prova] `test/database.test.ts`: numerazione, prefissi `mondo_`/`gioco_`, niente «oggi», tutto o niente, identificativi strani.

## Fase 2 · Codici e anagrafe (Storie 1 e 2)
- [x] T004 `server/nucleo/codici.ts`: tipi di entità e lettura del tipo dal codice.
- [x] T005 `server/nucleo/anagrafe.ts`: crea, leggi, elenco, cambia (senza cicli), togli (solo se vuota), indice in memoria.
- [x] T006 `server/azioni/entita.ts`: azioni `entita.*`.
- [x] T007 [Prova] `test/anagrafe.test.ts`: codice stabile, matrioska, riapertura, 10.000 letture a database chiuso sotto 50 ms.

## Fase 3 · Chiusura
- [x] T008 `docs/metodo.md`, `docs/pezzi.md`.
- [x] T009 `npm test` e `npm run typecheck` verdi.
