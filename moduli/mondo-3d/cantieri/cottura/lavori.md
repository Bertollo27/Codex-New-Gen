# Lavori del cantiere Cottura e camera (distretto Mondo 3D)

Chi sta facendo cosa nel cantiere (CA6). Le decisioni di Nico e le regole del campo stanno nel registro del distretto, `../../../progetto/lavori.md`; qui solo quelle che riguardano questo cantiere.

- Ramo: `cantiere/mondo-3d-cottura`, nasce dal ramo `distretto/mondo-3d` quando il primo thread ci lavora e vi torna da solo quando le prove passano.

## Chi lavora

| Thread | Passi | Adesso |
|---|---|---|
| Completare la libreria dei materiali 3D di NG | F26, F28, F30, F31, F34 | fermo; F34 aspetta il sì al metodo D |
| Progettare le BM costruite in 3D | F27, F33 | fermo dopo l'ok alla camera per livello |

## Riguarda questo cantiere

- Codice di oggi, in `moduli/mondo-3d/` finché la messa in regola non lo sposta qui: `server/progetti.ts`, `server/camera.ts`, `server/cottura.ts`, `server/gltf.ts`, `client/`, `blender/`, prove `back`, `camera`, `cottura`, `front-senza-logica`.
- Decisioni in attesa nel distretto che lo riguardano: la pittura (F33), la cottura per variante (F31), gli aiuti del rilievo (F34).
- F43 (meshoptimizer) e F44 (recast-navigation-js), Nico 16/12/2026: valutazione nel thread «Provare Sculta per i pezzi 3D». I programmi esterni entrano in `installazione/` col manifesto quando il back comincia a usarli; F44 si misura prima sul pc2.
