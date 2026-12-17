# Lavori del cantiere Zona (distretto Mappe)

Chi sta facendo cosa nel cantiere (CA6). Regole del campo e decisioni di Nico: `../../progetto/lavori.md`.

- Ramo: `cantiere/mappe-zona`, nasce dal ramo `distretto/mappe` quando il primo thread ci lavora e vi torna da solo quando le prove passano.

## Chi lavora

| Thread | Passi | Adesso |
|---|---|---|
| Progettare l'editor di zone delle BM unificate | F6, F7 | front costruito (simulazioni), prova sul pc2 |
| Progettare l'editor di zone delle BM unificate | F19, F20, F21, F22 (sezione Dungeon) | front costruito dentro l'editor di zone («Dungeon ↓», simulazioni), in revisione e sviluppo |
| da assegnare | F8, F9 | ideazione |

## Riguarda questo cantiere

- 16/12 Nico: l'editor di progetto delle BM unificate unisce l'editor di aree e sentieri a maniglie (riferimento: Canvas of Kings) e i generatori di città (riferimento: componenti aggiuntivi di Blender). Zone per tipo, una zona dentro un'altra = sotto-zona; le zone generano natura grezza, strade (non più solo dritte) ed edifici; l'edificio scelto ha funzione, impostazioni e piantina che si aggiorna, con piani, cantine e sotterranei; le BM delle quest entrano come preset di progetto con i loro raccordi stradali; libreria di preset più avanti. Demo: https://claude.ai/artifact/2znPPK13NSNCnduN7ABWkM
- 16/12 22:56 Nico approva la demo («fantastico») e la manda in costruzione nel front. Aggiunte: mura di vari materiali, torri e torrette, altri sistemi difensivi, porte; fiume dipingibile qui. 23:21: dentro l'editor la piantina casuale del randomizzatore di ottobre (logica di stanze e aperture, Dungeondraft abbandonato), con stanze personalizzabili e condizione dell'edificio. Forme in `condiviso/tipi.ts` (PR 118 al core, conferma di Nico 23:31).
- 16/12 23:31 Nico: sviluppare l'idea e le necessità dei dungeon in una modalità «editor dungeon» vera e propria.
- 17/12 Nico: demo dei dungeon approvata. 05:15: i dungeon sono una SEZIONE dell'editor di zone delle BM unificate (e dell'editor delle scene) che apre strumenti specifici, non un editor né un cantiere a parte.
- 17/12 05:19 Nico sulla PR 137 (forme dei dungeon nel core): «non è matura per il core, resta in revisione e sviluppo». PR chiusa: le forme della sezione stanno in `client/src/dungeon/forme.ts`, fuori dal core.
