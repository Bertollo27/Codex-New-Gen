# Lavori del cantiere Oggetti (distretto Mondo 3D)

Chi sta facendo cosa nel cantiere (CA6). Le decisioni di Nico e le regole del campo stanno nel registro del distretto, `../../../progetto/lavori.md`; qui solo quelle che riguardano questo cantiere.

- Ramo: `cantiere/mondo-3d-oggetti`, nasce dal ramo `distretto/mondo-3d` quando il primo thread ci lavora e vi torna da solo quando le prove passano.

## Chi lavora

| Thread | Passi | Adesso |
|---|---|---|
| Completare la libreria dei materiali 3D di NG | F2, F3, F4, F14-F16, F18, F25, F42 | prossimo lotto proposto: armadio, scaffale, baule, madia, bancone, camino |
| Progettare editor e revisione della libreria 3D in NG | F13 (pagina), F14 (editor) | pagina «Pezzi» con simulazioni (passo 6, `specs/013-pezzi-3d-libreria-revisione/`); processo vero dopo l'ok di Nico sulla pagina |

## Riguarda questo cantiere

- Codice di oggi, in `moduli/mondo-3d/` finché la messa in regola non lo sposta qui: `server/sagome.ts`, `server/catalogo.ts`, `oggetti/`, `blender/oggetti/`, `test/sagome.test.ts`. Codici `og`, `sg`, `sf` (del distretto nell'elenco unico).
- F42 Scomposizione in parti (Nico 16/12/2026, passo nuovo approvato): obbligatorio dopo l'approvazione dell'asset, mai nelle demo. Prova visiva nel thread «Provare Sculta per i pezzi 3D» (Banco Sculta, pannello «Parti e varianti»).
- Decisioni in attesa nel distretto che lo riguardano: strato sfondo o entità (F16), licenze Smith, Tools e RPG (F4).
- La demo «Pezzi e trame» (2D, 14/12) è superata dalle sagome: resta come riferimento per i posti d'uso.
- Pagina «Pezzi» (demo approvata da Nico il 18/12/2026): libreria con revisione a voto 1-10 (1-3 si toglie, 4-6 da
  rifare, 7-9 va bene, 10 esempio del gusto), nota ancorabile a un punto, tag a lista chiusa; editor del pezzo con
  strumenti che dicono cosa fanno e tocchi correttivi (filo di luce, ingrossa parte, venatura mossa, scheggia, ombra di
  contatto, grado 0-1 su una parte, salvati col pezzo). Oggi risponde la simulazione (`client/src/simulazioni/pezzi.ts`).
