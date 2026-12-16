# Dipendenze di NG

Ogni libreria in `package.json` sta qui con il suo perché (passaporto VibeRight, controllo «dipendenze»). Versione
fissata esatta, licenza ammessa (`test/licenze.test.ts`). Una libreria nuova si aggiunge qui nella stessa PR.

| Libreria | Perché |
|---|---|
| react | Disegna le pagine dell'interfaccia. |
| react-dom | Mette le pagine di React nel browser. |
| three | Il Mondo 3D (modulo mondo-3d) e le anteprime 3D. |
| opensheetmusicdisplay | Disegna le partiture MusicXML (la partitura è la base della musica, Nico 15/12). |
| typescript | Controllo dei tipi (`npm run typecheck`), che fa anche da analisi statica in modalità rigorosa. |
| vite | Costruisce e serve l'interfaccia. |
| @vitejs/plugin-react | Fa capire a Vite le pagine React. |
| @types/node | Tipi di Node per il server e le prove. |
| @types/react | Tipi di React. |
| @types/react-dom | Tipi di React DOM. |
| @types/three | Tipi di Three.js. |
