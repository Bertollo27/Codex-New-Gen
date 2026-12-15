# Piano: Scheda delle variabili con ereditarietà

**Cartella**: `specs/006-scheda-variabili` | **Data**: 15/12/2026 | **Specifica**: [spec.md](spec.md)

- Ripreso da `codex/condiviso/situazione.ts` del Codex di prima: tabella degli assi di base, parole a matrioska, intensità 0-100. Cambiato: vocabolario in una tabella della campagna (migrazione 004) invece di un'info; eredità lungo la matrioska delle entità; forzature come stato di gioco con le scadenze del nucleo; registro con Annulla del nucleo.
- Il registro del nucleo si apre ad altri moduli: `registraTabella(nome, chiavi, alCambio)` e `cambia` esportato; `annulla` risponde con le regole solo per i motori.
- Memoria per campagna, rifatta solo dopo un cambio; l'eredità cammina sull'indice in memoria dell'anagrafe.
- Struttura: `server/db/migrazioni/004-situazione.sql`, `server/nucleo/situazione.ts`, `server/azioni/situazione.ts`, `test/situazione.test.ts`.
