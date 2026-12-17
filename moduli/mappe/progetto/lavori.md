# Lavori del distretto Mappe

Chi sta facendo cosa, le regole del campo e le decisioni di Nico (CA6-CA8). Prima di iniziare ogni thread legge `flusso.md`, questo file e il progetto del suo cantiere (`cantieri/<cantiere>/progetto/`), e li aggiorna nella stessa PR che cambia il lavoro.

- Ramo del distretto: `distretto/mappe` (riprende `main`; a `main` solo al collegamento, dopo il sì di Nico). I rami dei cantieri (`cantiere/mappe-<cantiere>`) nascono da qui.
- Cantieri: `atlante` (F1, F2, F3, F4, F5), `zona` (F6, F7, F8, F9; sezione Dungeon F19, F20, F21, F22), `luogo` (F10, F11, F12, F13), `tela` (F14, F15, F16, F17, F18).

## Chi lavora

Coordinatore del distretto (dal 17/12/2026): thread «Coordinare il distretto Mappe di NG». Tiene allineati cantieri, manifesti e cruscotto, raccoglie le decisioni in attesa e riferisce a Nico.

| Thread | Cantiere | Passi | Adesso (17/12) |
|---|---|---|---|
| Progettare l'editor dell'Atlante di NG | atlante | F1-F5 | demo v10 (rilievo 3D, aree a punti con tipologia regionale), aspetta il parere di Nico |
| Progettare l'editor di zone delle BM unificate | zona | F6, F7 | editor nel programma (PR 119), da provare sul pc2 |
| Progettare l'editor di zone delle BM unificate | zona (sezione Dungeon) | F19-F22 | demo approvata (17/12), si porta nel front |
| Progettare l'editor della Zona di NG | zona | F6-F9 | demo del 14/12 superata dall'editor di zone delle BM unificate |
| Progettare l'editor del Luogo di NG | luogo | F10-F13 | pagina e simulazioni nel programma (PR 128), da provare sul pc2 |
| Progettare il tool di scala e tempi di viaggio | tela | F17 | demo pronta (17/12), aspetta il parere di Nico |
| da assegnare | tela | F14, F15, F16, F18 | ideazione |

## Regole del campo

Tre livelli della stessa mappa: stessa tela, misure in metri (PC-ATL4), un centro dell'Atlante apre la sua Zona (PC-ATL3), «serve sulla mappa» (PC15). La resa 3D la fa il distretto Mondo 3D (cottura): le Mappe la usano attraverso le parole fra distretti. Parole interne col prefisso `mappe`.

## Decisioni di Nico

- 16/12/2026: tre livelli core > distretto > cantiere (CA7-CA9); nasce il distretto Mappe con i cantieri Mondo e Atlante, Zona, Luogo, Tela comune e scala.
- 17/12/2026: il distretto ha un coordinatore (thread «Coordinare il distretto Mappe di NG»), come Mondo 3D e Suono.
- 17/12/2026: demo dei dungeon approvata. I dungeon sono una sezione dell'editor di zone delle BM unificate (e dell'editor delle scene) con strumenti specifici, non un cantiere a parte: passi F19-F22 nel cantiere `zona`.

## Decisioni in attesa

- Scala e tempi di viaggio: parere di Nico sulla demo CuJ11zqchY4u9vBwJjKiw7.
- Atlante: parere sulla demo v10 e conferma di cosa intende con «tipologia regionale».
- Il prefisso `mappe` va nell'elenco unico del core prima della prima parola interna.
- Mappa del mondo (zoom continuo): proposta nel censimento, ancora senza demo.
