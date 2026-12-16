# Flusso del cantiere Regia del suono (distretto Suono)

Momenti clou, carte sonore, regia degli effetti dagli eventi, mixer a 4 strati e Mano del master.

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
  subgraph C["Cantiere Regia del suono"]
    F28(["F28 · Momenti clou"]):::utente
    F29["F29 · Carte sonore"]:::insieme
    F32["F32 · Regia degli effetti"]:::codex
    F34["F34 · Mixer a 4 strati"]:::codex
    F35(["F35 · Mano del master"]):::utente
  end
  subgraph X["Fuori dal cantiere (altri cantieri, distretto, core)"]
    F24["F24 · Libreria Brani"]:::codex
    F25["F25 · Libreria Effetti"]:::codex
    F31["F31 · Direttore col gusto"]:::codex
    F33["F33 · Orchestra che suona"]:::codex
  end
  F24 --> F28
  F25 --> F29
  F28 -->|attacco e coda| F31
  F29 --> F32
  F31 -->|note| F33
  F33 --> F34
  F32 -->|ambiente, puntuali| F34
  F28 --> F34
  F35 -->|ritocchi| F34
  classDef utente fill:#e2a72e,stroke:#e2a72e,color:#1b1508
  classDef insieme fill:#e2a72e,stroke:#111,stroke-width:3px,color:#1b1508
  classDef codex fill:#111,stroke:#111,color:#fff
  classDef ia fill:#c8371e,stroke:#c8371e,color:#fff
```

## Passi

| Codice | Passo | Fascia · corsia | Cosa fa | Riceve | Passa a | Chi opera | Stato | Parte (thread) |
|---|---|---|---|---|---|---|---|---|
| F28 | Momenti clou | Musica · Audio registrati | Un brano legato a luogo, oggetto, entità o nodo di quest, con la sua specificità nella matrioska. Garanzie: Tonalità e tempo noti, per il ponte del direttore. | Brani clou. (da F24) | Momento pronto a partire, col suo attacco e la sua coda. (a F31, F34) | Utente: Tu scegli il brano e a cosa legarlo; il Codex ne legge attacco e coda. | da fare (demo approvata) | Regia del suono: nessuno (in attesa della decisione D1) |
| F29 | Carte sonore | Musica · Audio registrati | Abbinano un effetto a un tipo, una scheda, un'area o un evento. Vince la più precisa: gioco, campagna, tipo, area, scheda, Mano. Garanzie: Raggio in metri (base 6 m), volume, sfumatura. | Effetti. (da F25) | Carte su entità e aree. (a F32) | Utente + Codex: Le carte arrivano già dal tipo; tu disegni aree o fai «Solo questa scheda». | da fare (demo approvata) | Regia del suono: nessuno (in attesa della decisione D1) |
| F32 | Regia degli effetti | Direzione · Audio registrati | Ascolta gli eventi (passo, colpo, porta, nodo scattato) e fa suonare le carte giuste nel punto giusto. Garanzie: Gli eventi portano solo codici; un errore non ferma gli altri. | Eventi del programma e carte sonore. (da F29) | Suoni puntuali e ambienti in ciclo. (a F34) | Codex: Automatico dagli eventi. | da fare (demo approvata) | Regia del suono: nessuno (in attesa della decisione D1) |
| F34 | Mixer a 4 strati | Tavolo · Partiture | Il momento abbassa gli altri strati, il puntuale scavalca l'ambiente; tutto sfumato. Garanzie: Volumi coerenti perché tarati a monte. | Letto, ambienti, puntuali, momenti. (da F33, F32, F28, F35) | Quello che si sente, su PC e TV. (a —) | Codex: Automatico. | da fare (demo approvata) | Regia del suono: nessuno (in attesa della decisione D1) |
| F35 | Mano del master | Tavolo · Audio registrati | Il master vede «Si sente adesso» e può tutto: zittire, alzare, tenere un suono (solo ora, fino a fine scena, per sempre su quella scheda) e tornare al programma sfumando. Garanzie: I ritocchi vanno nel registro con Annulla. | Ritocchi del master. (da —) | Ritocco veloce o variazione permanente. (a F34) | Utente: Solo tu, al Tavolo, quando vuoi. | da fare (demo approvata) | Regia del suono: nessuno (in attesa della decisione D1) |

## Con chi scambia

| Passo | Dove sta |
|---|---|
| F24 · Libreria Brani | core (librerie) |
| F25 · Libreria Effetti | core (librerie) |
| F31 · Direttore col gusto | cantiere `direttore` |
| F33 · Orchestra che suona | cantiere `direttore` |
