# Dipendenze di NG

Ogni libreria in `package.json` sta qui con il suo perché (passaporto VibeRight, controllo «dipendenze»). Versione
fissata esatta, licenza ammessa (`test/licenze.test.ts`). Una libreria nuova si aggiunge qui nella stessa PR.

| Libreria | Perché |
|---|---|
| react | Disegna le pagine dell'interfaccia. |
| react-dom | Mette le pagine di React nel browser. |
| three | Il Mondo 3D (modulo mondo-3d) e le anteprime 3D. |
| opensheetmusicdisplay | Disegna le partiture MusicXML (la partitura è la base della musica, Nico 15/12). |
| immer | Annulla a patch nella Storia del kit degli editor (`client/src/kit/storia.ts`). |
| cmdk | Tavolozza dei comandi Ctrl+K del kit degli editor. |
| tinykeys | Scorciatoie da tastiera del kit degli editor. |
| tweakpane | Regolazioni a cursori del kit degli editor. |
| @tweakpane/plugin-essentials | Controlli in più per le Regolazioni (Tweakpane). |
| @tweakpane/core | Tipi di Tweakpane per le Regolazioni. |
| react-arborist | Albero dei Livelli del kit degli editor. |
| dockview-react | Disposizione a pannelli agganciati del kit degli editor. |
| camera-controls | Movimento della camera nella vista 3D del kit. |
| three-viewport-gizmo | Cubo d'orientamento nella vista 3D del kit. |
| motion | Movimento e animazioni dei temi del kit. |
| @formkit/auto-animate | Animazioni automatiche di liste e pannelli del kit. |
| @fontsource/cinzel | Carattere dei temi (OFL-1.1, incluso nel programma: NG funziona senza rete). |
| @fontsource/alegreya-sans | Carattere dei temi (OFL-1.1). |
| @fontsource/im-fell-english | Carattere del tema Pergamena (OFL-1.1). |
| @fontsource/chakra-petch | Carattere del tema Fantascienza (OFL-1.1). |
| typescript | Controllo dei tipi (`npm run typecheck`), che fa anche da analisi statica in modalità rigorosa. |
| vite | Costruisce e serve l'interfaccia. |
| @vitejs/plugin-react | Fa capire a Vite le pagine React. |
| @types/node | Tipi di Node per il server e le prove. |
| @types/react | Tipi di React. |
| @types/react-dom | Tipi di React DOM. |
| @types/three | Tipi di Three.js. |
