# Specifica: pagina «Brani ed effetti» (import dell'audio)

**Da**: Nico, 17/12/2026 11:31 (thread «Disegnare le interfacce del suono in NG»), ordine delle pagine del suono:
1 telecomando, **2 import di brani ed effetti**, 3 import degli strumenti con l'accordatore, 4 libreria degli strumenti,
5 partitore e compositore, 6 maestro d'orchestra e regia. **Scelta di Nico (card, 17/12 11:57)**: sviluppo diretto delle
pagine fatte di pezzi già approvati; demo solo per ciò che è nuovo (accordatore, compositore).
**Demo di riferimento**: https://claude.ai/artifact/FqShYrUx29iTuWekHe3cnt (luoghi della libreria e dell'ingresso).
**Stato**: pagina sul processo vero (passo 7 già fatto per le azioni che usa).

## Cosa fa
Pagina propria **Officina › Editor › Suono › Brani ed effetti** (`officina-suono-brani`, tool `suono`), in tre passi:
1. **Porta dentro**: effetti online dalle connessioni accese (`centralino.cerca` + `effetto.archivia`: entrano dalla
   filiera, in revisione); cartelle del PC e Codex di prima arrivano in fila nell'ascolto, già scremate.
2. **Ascolta e smista**: l'Ingresso audio di sempre (`ingresso.leggi`, `ingresso.decidi`), spostato qui dall'editor.
3. **In libreria**: brani ed effetti (`asset.elenco`), filtro per stato e testo, ascolto, revisione (`asset.vota`,
   `asset.decidi`), passi della filiera (`asset.filiera`) e note d'ascolto (`asset.commenti`).
Sui passi i numeri: quanti da ascoltare, quanti brani ed effetti. L'editor del suono porta qui con «Brani ed effetti ›».

## Fuori da qui (lavori aperti)
- **Scegli una cartella** dal PC: serve un'azione nuova nel core (oggi la fila la riempie `strumenti/librerie/ingresso-audio.ts`).
- **Brani online** nella fila d'ascolto: oggi la ricerca dei brani sta nei Momenti clou.
