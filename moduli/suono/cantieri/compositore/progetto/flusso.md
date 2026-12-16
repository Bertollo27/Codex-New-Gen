# Flusso del cantiere Compositore e spartiti (distretto Suono)

Porta in partitura un brano registrato, ricava l'impronta di stile dai brani clou e compone o varia partiture. La vista
a partitura degli spartiti è qui; l'archivio delle partiture resta nel core.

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
  subgraph C["Cantiere Compositore e spartiti"]
    F15{{"F15 · Porta in partitura"}}:::ia
    F26{{"F26 · Impronta di stile"}}:::ia
    F27{{"F27 · Compositore"}}:::ia
  end
  subgraph X["Fuori dal cantiere (altri cantieri, distretto, core)"]
    F9["F9 · Ingresso audio"]:::insieme
    F19["F19 · Partitura DO11"]:::insieme
    F23["F23 · Archivio Partiture"]:::codex
    F24["F24 · Libreria Brani"]:::codex
  end
  F15 --> F19
  F19 --> F23
  F9 -->|da trascrivere| F15
  F24 -->|brani clou| F26
  F23 --> F27
  F26 --> F27
  F27 -.->|nuove| F23
  classDef utente fill:#e2a72e,stroke:#e2a72e,color:#1b1508
  classDef insieme fill:#e2a72e,stroke:#111,stroke-width:3px,color:#1b1508
  classDef codex fill:#111,stroke:#111,color:#fff
  classDef ia fill:#c8371e,stroke:#c8371e,color:#fff
```

## Passi

| Codice | Passo | Fascia · corsia | Cosa fa | Riceve | Passa a | Chi opera | Stato | Parte (thread) |
|---|---|---|---|---|---|---|---|---|
| F15 | Porta in partitura | Costruzione · Partiture | Un bottone sul brano registrato: separa gli strumenti, trascrive le note, ricava le battute. Provato sul valzer di Chopin (somiglianza armonica 84%). Garanzie: La trascrizione su mix intero è debole: prima si separa. | Brano registrato. (da F9) | Partitura con mappa dei battiti. (a F19) | IA: Lo avvii tu col bottone sul brano; separazione e trascrizione le fanno modelli (Demucs, Basic Pitch) sul PC. | in corso (provato fuori da NG) | Compositore: «Progettare il gusto musicale del direttore d'orchestra» (compositore) |
| F26 | Impronta di stile | Musica · Partiture | Dai brani clou si ricava come suona un mood (strumenti, ritmo, armonie); i voti di Nico spostano i pesi. Più avanti un modello addestrato. Garanzie: Da validare su più brani insieme a Nico. | Brani clou trascritti e voti. (da F24) | Impronta per tag. (a F27) | IA: Un modello ricava l'impronta; i tuoi voti spostano i pesi. | da fare | Compositore: «Progettare il gusto musicale del direttore d'orchestra» (compositore) |
| F27 | Compositore | Musica · Partiture | Compone o varia partiture con gli strumenti della libreria, misura la distanza dal modello e corregge. Modulo facoltativo con setup guidato. Garanzie: Ciclo misura-correggi; Nico ascolta e vota. | Partiture, impronta di stile, strumenti. (da F23, F26) | Partiture nuove nell'archivio. (a F23) | IA: Compone l'IA (motore del compositore); tu ascolti e voti. | in corso (provato fuori da NG) | Compositore: «Progettare il gusto musicale del direttore d'orchestra» (compositore) |

## Con chi scambia

| Passo | Dove sta |
|---|---|
| F9 · Ingresso audio | core (librerie) |
| F19 · Partitura DO11 | core (librerie) |
| F23 · Archivio Partiture | core (librerie) |
| F24 · Libreria Brani | core (librerie) |
