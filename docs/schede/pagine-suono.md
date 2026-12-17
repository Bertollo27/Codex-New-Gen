# Pagine del suono

> Quando leggerla: prima di toccare una pagina del suono sotto Officina › Editor › Suono.

Ordine di Nico (17/12/2026): 1 telecomando ([suono-telecomando.md](suono-telecomando.md)), 2 brani ed effetti,
3 strumenti con l'accordatore, 4 libreria degli strumenti, 5 partitore e compositore, 6 maestro d'orchestra e regia.
Ogni pagina è figlia di `officina-suono`, col tool `suono`: `App.tsx` sceglie il componente dalla schermata
(nessun tipo nuovo nel core). Pagine fatte di pezzi approvati: sviluppo diretto; pezzi nuovi: prima la demo.

| Pagina | Schermata | Componente | Specifica |
|---|---|---|---|
| Editor del suono | `officina-suono` | `suono/EditorSuono.tsx` | `specs/008-editor-suono` |
| Brani ed effetti | `officina-suono-brani` | `suono/BraniEffetti.tsx` | `specs/014-suono-brani-effetti` |

Brani ed effetti: 1 Porta dentro (effetti online da `effetto.archivia`), 2 Ascolta e smista (Ingresso audio),
3 In libreria (`asset.*`: revisione, passi, note). Solo azioni vere.

Attenzione: se sul pc2 c'è una versione salvata dell'albero delle pagine, le pagine nuove non compaiono finché
l'albero non si ripristina o non le si aggiunge dal sigillo.
