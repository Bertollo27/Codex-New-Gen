// KIT COMUNE DEGLI EDITOR (Nico 16/12, docs/schede/kit-editor.md): solo dentro client/src/kit/ (test/kit.test.ts); le pagine possono importarle (test/pagine-senza-logica.test.ts).
// dockview-react (pannelli agganciati), react-arborist (livelli), tweakpane e plugin-essentials (regolazioni),
// immer (Annulla a patch), tinykeys (scorciatoie), cmdk (Ctrl+K), three + camera-controls + three-viewport-gizmo +
// TransformControls (vista 3D degli editor); motion e auto-animate (movimento, Nico 17/12). Tutte MIT o BSD
// (test/licenze.test.ts). I caratteri dei temi (@fontsource, OFL) si caricano solo con import() da kit/temi.ts.
export const LIBRERIE_KIT = ['dockview-react', 'react-arborist', 'tweakpane', '@tweakpane/plugin-essentials', 'immer', 'tinykeys', 'cmdk',
  'three', 'camera-controls', 'three-viewport-gizmo', 'three/addons/controls/TransformControls.js', 'motion/react', '@formkit/auto-animate/react']
