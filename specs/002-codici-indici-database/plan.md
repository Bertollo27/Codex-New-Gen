# Piano: Codici fissi, indici e database della campagna

**Cartella**: `specs/002-codici-indici-database` | **Data**: 15/12/2026 | **Specifica**: [spec.md](spec.md)

## In breve
Un file SQLite per campagna con migrazioni numerate, un'anagrafe delle entità con codice fisso e un indice in memoria che risponde senza toccare il database.

## Contesto tecnico
- TypeScript su Node ≥ 22.18, `node:sqlite` (`DatabaseSync`), nessuna dipendenza nuova. Il server gira già con `--no-warnings` (SQLite di Node è ancora segnato sperimentale).
- File: `dati/campagne/<id>.codex`; versione in `PRAGMA user_version`; migrazioni in `server/db/migrazioni/NNN-nome.sql`, ognuna in una transazione.
- Indice: tre mappe in memoria (codice → voce, contenitore → codici, tipo → codici), riempite con una sola `SELECT` all'apertura.

## Controllo della costituzione
- II. Prima la pagina: come per il centralino, Nico ha approvato di costruire queste fondamenta del back (15/12/2026). Le pagine restano sulle simulazioni.
- III. Back unico giudice: codici, controlli dei cicli, indice tutto nel server.
- IV. Niente righe superflue: la prima migrazione crea solo `mondo_entita`; niente tabelle `gioco_` finché un processo approvato non le usa.
- V. Motori vergini: tipi di entità generici, nessun gioco.
- VI. Dal Codex di prima: la lezione dei file `.codex` per mondo e delle migrazioni numerate; codice scritto da zero (R7).
- Dati e chiamate: V1, V6, V9, B6.

## Struttura
```
server/nucleo/codici.ts       + tipi di entità e controllo del codice
server/db/campagna.ts         apertura del file, migrazioni, chiusura
server/db/migrazioni/001-entita.sql
server/nucleo/anagrafe.ts     entità: crea, leggi, elenco, cambia, togli, con l'indice
server/azioni/entita.ts       azioni entita.*
test/database.test.ts, test/anagrafe.test.ts
```

## Azioni
| Azione | Dati |
|---|---|
| `entita.crea` | `{ campagna, tipo, nome, dentro? }` |
| `entita.leggi` | `{ campagna, codice }` |
| `entita.elenco` | `{ campagna, tipo?, dentro? }` (`dentro: null` = in cima) |
| `entita.cambia` | `{ campagna, codice, nome?, dentro? }` |
| `entita.togli` | `{ campagna, codice }` |
