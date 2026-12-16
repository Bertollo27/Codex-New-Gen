# Kit comune degli editor

> Quando leggerla: prima di costruire o toccare un editor (Atlante, zone delle BM, effetti, suono, telecomando, glifo…)
> o un pannello che galleggia sopra le pagine.

Deciso da Nico il 16/12/2026 (thread «Cercare strumenti pronti per gli editor di NG»; ricerca
https://claude.ai/artifact/H4eG25a26xiyGrXxUSbLpm, demo https://claude.ai/artifact/LgU4uKkGLfamwzS2ciiPiN).
Pezzi pronti che ogni editor eredita, in `client/src/kit/`. Le pagine li prendono solo da `kit/indice.ts`.
Nico: «se qualcosa non è usato lo eliminiamo dopo una revisione».

## Regola: il kit non si accende mai tutto insieme

- Sempre accesi solo i pezzi minuscoli: `Pannello`, `scorciatoie` (tinykeys, < 1 KB), `Storia` (Immer, ≈5 KB).
- Gli altri si caricano la **prima volta** che una pagina li mostra (`lazy` / `import()` in `kit/indice.ts`, un file a
  parte ciascuno) e si **liberano** quando si chiudono (`dispose` di Tweakpane, `spegni()` della vista 3D).
- Le viste 3D disegnano **solo quando qualcosa cambia**, mai a ciclo continuo. Gli elenchi lunghi sono virtuali.
- Telefono e TV non caricano niente del kit.
- Controllo: `test/kit.test.ts` (librerie solo in `kit/`, pezzi pesanti solo con `import()`); l'elenco delle librerie
  ammesse sta in `test/kit-librerie.ts` (core). Licenze in `test/licenze.test.ts`.

## I pezzi

| Pezzo | Libreria (licenza) | Peso compresso | A cosa serve |
|---|---|---|---|
| `Pannello` | nostro | — | Pannello libero alla Project Zomboid (sotto) |
| `scorciatoie`, `scrivendo` | tinykeys (MIT) | < 1 KB | Scorciatoie; `$mod` = Ctrl su Windows |
| `Storia` | immer (MIT) | ≈5 KB | Annulla e Ripeti a patch, tetto 50, per lo stato che vive nella pagina |
| `Comandi` | cmdk (MIT) | ≈19 KB | Ctrl+K: tavolozza dei comandi (oggi: vai a ogni pagina, Note, Impostazioni, Campagne) |
| `Regolazioni` | tweakpane + plugin-essentials (MIT) | ≈64 KB | Regolazioni fini: slider, colori, scelte, curve |
| `Livelli` | react-arborist (MIT) | ≈36 KB | Albero dei livelli: trascina, rinomina, selezione multipla |
| `Disposizione` | dockview-react (MIT) | ≈104 KB + 11 KB di stile | Pannelli agganciati a schede, salvati per editor (`ng.disposizioni`) |
| `vista3d()` | three + camera-controls + three-viewport-gizmo (MIT) | ≈30 KB oltre a three.js | Telecamera fluida, cubo d'orientamento, maniglie Sposta/Gira/Scala (z in alto) |

Il server resta l'unico giudice: Regolazioni, Livelli e maniglie restituiscono i cambi alla pagina, che li manda come
azioni. `Storia` vale solo per lo stato della pagina (bozze, disposizione, disegno non ancora mandato).

## Temi e movimento

La pelle dei pezzi del kit viene dai token del tema: `docs/schede/temi.md`.

## Pannello libero (stile Project Zomboid)

`<Pannello id titolo chiudi larghezza? altezza?>`: si sposta dalla barra, si allarga dall'angolo in basso a destra,
vicino ai bordi (16 px) si aggancia. Ricorda posizione, dimensione e modo su quel dispositivo (`ng.pannelli` =
`{ [id]: { x, y, w?, h?, modo } }`) e si riapre lì. Modi: 📌 fisso; ▭ si riduce alla barra 700 ms dopo che il cursore
esce; ⇤ si nasconde nel bordo più vicino lasciando una striscia di 14 px. ✕ chiude. Lo usano la TV del telecomando e
le Note. Un solo pannello per tutti: non farne altri.
