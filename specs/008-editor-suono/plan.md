# Piano: Editor del suono

**Cartella**: `specs/008-editor-suono` | **Data**: 15/12/2026 | **Specifica**: [spec.md](spec.md)

- `condiviso/tipi.ts`: tipi del suono (`Suono`, `Strumento`, `NotaCoperta`, `Spartito`, `Direttore`, `CartaSonora`, `Brano`, `MomentoClou`, `FasePassaggio`, `Revisione`, `Credito`) e il tool `suono`.
- `client/src/simulazioni/suono.ts`: stato nel banco (`suono`), copertura delle note, voci delle manopole, direttore (clima dai tag più forti, distanza dalla zona dello spartito, sezioni minime, vantaggio, strappi, Fantasia), passaggio, revisione, crediti.
- `client/src/suono/`: `EditorSuono.tsx` (zone, mixer, segno di revisione, crediti, anteprime), `Orchestra.tsx` (strumenti, spartiti, direttore), `Strati.tsx` (effetti, momenti, grafico del passaggio), `Cerca.tsx` (ricerca dal centralino).
- `client/src/simulazioni/pagine.ts`: `officina-suono` con `tool: 'suono'`; `App.tsx` mostra l'editor.
- Nessun pezzo del Codex di prima nel codice: la sostanza (carte sonore, precedenza della più precisa, spartiti da umore e tensione) entra nel back quando Nico approva.
- Prove: `test/suono.test.ts`.
