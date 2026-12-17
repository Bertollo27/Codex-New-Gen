# Flusso del cantiere Cottura e camera (distretto Mondo 3D)

Il progetto grezzo con le proprietà, l'arredo da ricette, la variante del luogo, la foto dal modello con Blender e la camera a
80° (niente cottura in anticipo né pittura, Nico 17/12/2026) e gli aiuti del rilievo.

Il flusso comune e i passi degli altri cantieri stanno in `../../../progetto/flusso.md` (il distretto). I codici F sono quelli del distretto. Passi nuovi, tolti o riordinati solo col sì di Nico.

## Legenda: chi opera

| Chi opera | Quando | Segno |
|---|---|---|
| Utente | solo il master o il giocatore | forma tonda, ocra |
| Utente + Codex | l'utente sceglie, il Codex propone o esegue | rettangolo ocra bordato di scuro |
| Codex | automatico | rettangolo scuro |
| IA | l'IA collegata | esagono rosso mattone |

## Diagramma

```mermaid
flowchart LR
  subgraph C["Cantiere Cottura e camera"]
    F26["F26 · Progetto grezzo"]:::insieme
    F27["F27 · Arredo da ricette"]:::codex
    F28["F28 · Variante del luogo"]:::codex
    F30["F30 · Foto dal modello"]:::codex
    F31["F31 · Foto in anticipo per variante"]:::codex
    F43["F43 · Compressione e livelli di dettaglio"]:::codex
    F44["F44 · Mappa dei passaggi"]:::codex
    F34["F34 · Aiuti del rilievo"]:::insieme
  end
  subgraph X["Fuori dal cantiere (altri cantieri, distretto, core)"]
    F22["F22 · Anagrafe comune"]:::codex
    F23["F23 · Magazzino D:\NG-3D"]:::codex
    F37["F37 · Luogo (BM)"]:::codex
    F38["F38 · Zona"]:::codex
    F41["F41 · Figure in movimento"]:::codex
  end
  F22 -- "pool per tag" --> F27
  F23 -- "file .blend/.glb" --> F30
  F26 -- "luogo e proprietà" --> F27
  F27 -- "pezzi scelti" --> F28
  F28 -- "variante attiva" --> F30
  F26 -- "progetto" --> F30
  F30 -- "scena glTF" --> F43
  F43 -- "scena leggera a livelli" --> F37
  F43 -- "scena leggera a livelli" --> F38
  F30 -- "scena e ostacoli" --> F44
  F44 -- "strade e ostacoli" --> F41
  F30 -- "foto + maschere" --> F37
  F30 -- "foto" --> F34
  F34 -- "rilievo leggibile" --> F37
  F30 -- "foto" --> F31
  F31 -- "foto per variante" --> F37
  F31 -- "foto a piastrelle" --> F38
  classDef utente fill:#e2a72e,stroke:#e2a72e,color:#1b1508
  classDef insieme fill:#e2a72e,stroke:#111,stroke-width:3px,color:#1b1508
  classDef codex fill:#111,stroke:#111,color:#fff
  classDef ia fill:#c8371e,stroke:#c8371e,color:#fff
```

## Passi

| Codice | Passo | Tappa | Cosa fa | Riceve | Passa a | Chi opera | Stato | Dove | Thread |
|---|---|---|---|---|---|---|---|---|---|
| F26 | Progetto grezzo (ambienti) | 5 · Progetto e arredo (cosa c'è nel luogo) | Il luogo fatto di forme base in scala vera, con scritte su ogni forma le proprietà che la cottura legge. Muri dritti e curvi, Annulla, glTF con le proprietà; Terreno a griglia d'altezze, proposto. | — | F27 (luogo e proprietà); F30 (progetto) | Utente + Codex: L'utente disegna, oppure il Codex genera dal progetto di zona e l'utente ritocca. | fatto | nel modulo | Completare la libreria dei materiali 3D |
| F27 | Arredo da ricette (ambienti) | 5 · Progetto e arredo (cosa c'è nel luogo) | Il Codex riempie il luogo pescando dalla libreria con ceto, ordine e condizione ereditati dal luogo. Prima gli oggetti singoli, le composizioni dopo. | F22 (pool per tag); F26 (luogo e proprietà) | F28 (pezzi scelti) | Codex: Il Codex arreda pescando dalla libreria; il master ritocca pezzo per pezzo. | da fare | di massima | Progettare le BM costruite in 3D |
| F28 | Variante del luogo (ambienti) | 5 · Progetto e arredo (cosa c'è nel luogo) | Quale variante di ogni pezzo vale adesso. Stagione dall'evento tempo.stagione.cambiata del core; Il master può forzarla. | F27 (pezzi scelti) | F30 (variante attiva) | Codex: La stagione arriva dal motore del tempo; il master può forzarla. | da fare | approvato | Completare la libreria dei materiali 3D |
| F30 | Foto dal modello (ambienti) | 6 · Montaggio e foto (Blender, camera 80°) | Blender lanciato dal modulo fotografa direttamente la scena 3D con la camera della campagna e le luci ambientali vere (sole, cielo, fuochi, lanterne, finestre). Si fotografa ogni piano del modello SENZA gli oggetti interattivi (strato entità, F16), con la luce statica nella foto; escono il fondo, i tetti, gli esterni delle case e le chiome come strati a parte, e le maschere (ostacoli, coperture, luce, porte, altezze) per linee di vista e occlusione (Nico 17/12/2026). Niente cottura in anticipo né pittura (Nico 17/12/2026). Camera 80°, 100 px/m; prova sul pc2: mappa 30 × 24 m in circa 1 h 15 min (GTX 1060). Va portato al centralino (messa in regola del modulo). | F23 (file .blend/.glb); F28 (variante attiva); F26 (progetto) | F31 (foto); F37 (foto + maschere); F34 (foto); F43 (scena glTF); F44 (scena e ostacoli) | Codex: Il Codex lancia Blender e fotografa la scena. | in corso | in prova sul pc2 | Completare la libreria dei materiali 3D |
| F31 | Foto in anticipo per variante (ambienti) | 6 · Montaggio e foto (Blender, camera 80°) | Le foto dal modello richiedono tempo (prova sul pc2: 30 × 24 m in circa 1 h 15 min), quindi si preparano prima, a PC libero o di notte, a piastrelle: una per variante prevista (4 stagioni, giorno e notte, situazioni previste dal progetto e dalle quest). Pochi punti di fuoco strategici per le scene chiave (Nico 17/12/2026) si fotografano apposta come varianti di luce, scelte una per una. Gli imprevisti si fotografano al volo. Al Tavolo il cambio di variante è solo uno scambio di foto. | F30 (foto) | F37 (foto per variante); F38 (foto a piastrelle) | Codex: Il Codex decide cosa fotografare prima e lo fa a PC libero. | da fare | proposto, in attesa di Nico | Completare la libreria dei materiali 3D |
| F43 | Compressione e livelli di dettaglio (ambienti) | 6 · Montaggio e cottura (Blender, camera 80°) | Passo obbligatorio della cottura (Nico 16/12/2026), base delle BM unificate: la scena cotta in glTF passa da meshoptimizer (gltfpack, MIT) che la comprime e prepara i livelli di dettaglio; il visore three.js la legge con MeshoptDecoder. Il programma esterno entra col suo manifesto quando il back comincia a lanciarlo. | F30 (scena glTF) | F37 (scena leggera a livelli); F38 (scena leggera a livelli) | Codex: Il Codex comprime e prepara i livelli da solo durante la cottura. | da fare | approvato | Provare Sculta per i pezzi 3D |
| F44 | Mappa dei passaggi (comune) | 6 · Montaggio e cottura (Blender, camera 80°) | Nico 16/12/2026: navigazione dei PNG nelle scene 3D con recast-navigation-js (MIT). In cottura si calcola e si salva con la scena dove si può camminare (pavimenti, scale, porte, ostacoli); al Tavolo le figure trovano la strada e si scansano. Stima da misurare sul pc2 con l'osteria e 50 PNG: circa 1 MB da scaricare una volta, pochi decimi di secondo per scena, circa 1 ms a fotogramma per 50-100 PNG. | F30 (scena e ostacoli) | F41 (strade e ostacoli) | Codex: Il Codex prepara la mappa in cottura e muove le figure da solo; il master le prende quando vuole. | da fare | approvato | Provare Sculta per i pezzi 3D |
| F33 | Pittura dello sfondo (ambienti) | 7 · Pittura e veli (lo stile) | Lo stile dipinto si dà alla fine, una volta, su tutto: così materiali e pezzi restano neutri. Nella demo osteria: filtro + inchiostro dai contorni + ombra di contatto; ArmorPaint e Ucupaint per la pittura sul modello: da decidere dove. | F30 (colore + maschere); F31 (varianti) | F34 (sfondo dipinto); F37 (sfondo) | Codex: Lo stile si dà da solo, uguale per tutto. | tolto | tolto da Nico il 17/12/2026: lo stile viene da materiali e luci nella scena | Progettare le BM costruite in 3D |
| F34 | Aiuti del rilievo (ambienti) | 7 · Pittura e veli (lo stile) | Salti netti leggibili: bordo sempre acceso, tratteggio e curve di livello a richiesta del master. | F30 (foto) | F37 (rilievo leggibile) | Utente + Codex: Il bordo è sempre acceso; tratteggio e livelli li accende il master. | da fare | proposto, in attesa di Nico | Completare la libreria dei materiali 3D |

## Con chi scambia

| Passo | Dove sta |
|---|---|
| F22 · Anagrafe comune (comune) | core (librerie) |
| F23 · Magazzino D:\NG-3D (comune) | distretto (comune) |
| F37 · Luogo (BM) (ambienti) | distretto (comune) |
| F38 · Zona (ambienti) | distretto (comune) |
