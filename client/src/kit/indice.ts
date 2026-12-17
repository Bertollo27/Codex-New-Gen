// IL KIT COMUNE DEGLI EDITOR (Nico 16/12/2026, docs/schede/kit-editor.md): pezzi pronti che ogni editor eredita.
// REGOLA: il kit non si accende mai tutto insieme. Sempre accesi solo i pezzi minuscoli (Pannello, scorciatoie,
// storia); gli altri si caricano la PRIMA volta che una pagina li mostra e si liberano quando si chiudono.
// Le pagine li prendono SOLO da qui, mai importando direttamente le librerie (test/kit.test.ts).

import { lazy } from 'react'

export { Pannello } from './Pannello.tsx'
export { scorciatoie, scrivendo } from './scorciatoie.ts'
export { Storia } from './storia.ts'
export { TEMI, accendiTema, temaSalvato, leggeroSalvato, type Tema } from './temi.ts'
export { durata, transizione, useElencoAnimato, accendiBagliore } from './movimento.ts'
export { Bordo, type Ambiente } from './Bordo.tsx'
export type { VoceComando } from './Comandi.tsx'
export type { VoceRegolazione } from './Regolazioni.tsx'
export type { VoceLivello } from './Livelli.tsx'
export type { PannelloDisposizione } from './Disposizione.tsx'
export type { Vista3D } from './vista3d.ts'

/** Ctrl+K: la tavolozza dei comandi (cmdk, ≈18 KB). */
export const Comandi = lazy(() => import('./Comandi.tsx'))
/** Regolazioni fini: slider, colori, curve (Tweakpane, ≈60 KB). */
export const Regolazioni = lazy(() => import('./Regolazioni.tsx'))
/** Elenco dei livelli ad albero (react-arborist, ≈35 KB). */
export const Livelli = lazy(() => import('./Livelli.tsx'))
/** Pannelli agganciati a schede (dockview, ≈110 KB). */
export const Disposizione = lazy(() => import('./Disposizione.tsx'))
/** Vista 3D con telecamera, cubo d'orientamento e maniglie (≈30 KB oltre a three.js). */
export const vista3d = () => import('./vista3d.ts').then((m) => m.accendiVista3D)
