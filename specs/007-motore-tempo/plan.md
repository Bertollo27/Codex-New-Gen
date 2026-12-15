# Piano: Motore del tempo

**Cartella**: `specs/007-motore-tempo` | **Data**: 15/12/2026 | **Specifica**: [spec.md](spec.md)

- `server/tempo/calendario.ts` (puro): data ↔ minuti, fascia, prossima fascia, fasce attraversate (conteggio senza elencarle tutte nei salti lunghi), durata in parole.
- `server/tempo/tempo.ts`: iscrizione al nucleo (scatto, conferme, calendario, fasce; tre profili), orologi, porta unica, Mano, riallinea, ganci; dà stagione e ora alla scheda delle variabili e la scadenza «giorno».
- `server/db/migrazioni/005-tempo.sql`: `gioco_orologi` con il mondo alle 8 del primo giorno.
- `server/azioni/tempo.ts`: `tempo.orologi|anteprima|scorri|imposta|riallinea`; Riporta = `motore.annulla`.
- Ripreso da `server/mondo/tempo.ts` (PR 482): porta unica con prova, registro con Riporta, ganci, profili delle conferme. Cambiato: orologi per PG invece di info «oggi/ora», calendario nelle regole del motore invece del calendario di Harptos fisso, fasce nelle regole del tempo.
- Prove: `test/tempo.test.ts`.
