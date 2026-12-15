# Piano: Nucleo comune dei motori

**Cartella**: `specs/003-nucleo-motori` | **Data**: 15/12/2026 | **Specifica**: [spec.md](spec.md)

## Contesto tecnico
- TypeScript su Node, `node:sqlite`, nessuna dipendenza nuova. Migrazione `002-nucleo.sql` nel database della campagna.
- Sostanza ripresa dal Codex di prima (R1-R8): `condiviso/nucleo.ts` (spiana, annida, risoluzione a matrioska) e `server/mondo/nucleo.ts` (profili, due ritocchi, scadenze), PR 475 e 478. Riscritti: la scelta della campagna passa da un'info JSON a tabelle `mondo_regole`/`mondo_profili`; le scadenze non leggono più scena e sessione dal mondo ma sono iscritte dai motori; il registro con Annulla è del nucleo (righe prima/dopo) invece del registro generale delle modifiche; la memoria per motore evita di rileggere il database a ogni regola.

## Controllo della costituzione
- II. Approvato da Nico come fondamenta del back (15/12/2026); le pagine verranno dopo.
- III. Tutto nel server.
- IV. Niente righe superflue: niente motori veri finti, niente scadenze inventate (solo «mano» nel nucleo); le altre arrivano coi loro motori.
- V. Il nucleo non conosce nessun gioco.
- VI. Pezzi ripresi elencati in `docs/pezzi.md`.

## Struttura
```
server/db/migrazioni/002-nucleo.sql   mondo_regole, mondo_profili, mondo_ritocchi, gioco_ritocchi, mondo_registro
server/nucleo/matrioska.ts            parte pura: spiana, annida, risolvi, etichette, controllo dei valori
server/nucleo/motori.ts               iscrizione, scadenze, memoria, letture, scritture, registro, Annulla
server/azioni/nucleo.ts               azioni motore.*
test/nucleo.test.ts
```
