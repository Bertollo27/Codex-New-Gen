# Flusso del cantiere Direttore (distretto Suono)

Il clima della scena, il direttore col gusto che sceglie e cambia la partitura, l'orchestra che suona al Tavolo.
Modello approvato da Nico il 15/12.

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
  subgraph C["Cantiere Direttore"]
    F30["F30 · Clima della scena"]:::codex
    F31["F31 · Direttore col gusto"]:::codex
    F33["F33 · Orchestra che suona"]:::codex
  end
  subgraph X["Fuori dal cantiere (altri cantieri, distretto, core)"]
    F22["F22 · Libreria Strumenti"]:::codex
    F23["F23 · Archivio Partiture"]:::codex
    F28(["F28 · Momenti clou"]):::utente
    F34["F34 · Mixer a 4 strati"]:::codex
  end
  F23 -->|partiture| F31
  F22 -->|capacità| F33
  F30 -->|clima| F31
  F28 -->|attacco e coda| F31
  F31 -->|note| F33
  F33 --> F34
  F28 --> F34
  classDef utente fill:#e2a72e,stroke:#e2a72e,color:#1b1508
  classDef insieme fill:#e2a72e,stroke:#111,stroke-width:3px,color:#1b1508
  classDef codex fill:#111,stroke:#111,color:#fff
  classDef ia fill:#c8371e,stroke:#c8371e,color:#fff
```

## Passi

| Codice | Passo | Fascia · corsia | Cosa fa | Riceve | Passa a | Chi opera | Stato | Parte (thread) |
|---|---|---|---|---|---|---|---|---|
| F30 | Clima della scena | Direzione · Orchestra | I tag mood delle entità in scena votano un clima a 3 assi; pesano grado della matrioska e vicinanza (0 a 30 m). Garanzie: Solo gli stati votano; gli impulsi vanno agli effetti. | Stato della scena: luogo, PNG, nodo, scontro, meteo, ora. (da —) | Clima corrente. (a F31) | Codex: Automatico dai tag; «Compila con l'IA» può proporre le parole mood, che tu approvi. | da fare (demo approvata) | Direttore: nessuno (in attesa della decisione D1) |
| F31 | Direttore col gusto | Direzione · Partiture | Sceglie la partitura dal clima e cambia con calma: intensità a ogni battuta, strumenti a fine frase, partitura a fine sezione con un ponte. Carattere a 4 manopole. Modello approvato da Nico il 15/12. Garanzie: Cambi solo sul battere; battito comunicato ai dispositivi (DO10). | Clima, archivio partiture, momenti clou. (da F23, F30, F28) | Note da suonare, battuta per battuta, e registro col perché. (a F33) | Codex: Automatico, col carattere che scegli tu nelle impostazioni. | da fare (demo approvata) | Direttore: nessuno (in attesa della decisione D1) |
| F33 | Orchestra che suona | Tavolo · Orchestra | Per ogni nota del direttore chiede alla libreria «strumento, nota, forza, articolazione» e la suona. Garanzie: Risposta immediata dall'indice; carica solo gli strumenti accesi. | Note del direttore, capacità. (da F22, F31) | Il letto musicale. (a F34) | Codex: Automatico. | da fare | Direttore: nessuno (in attesa della decisione D1) |

## Con chi scambia

| Passo | Dove sta |
|---|---|
| F22 · Libreria Strumenti | core (librerie) |
| F23 · Archivio Partiture | core (librerie) |
| F28 · Momenti clou | cantiere `regia` |
| F34 · Mixer a 4 strati | cantiere `regia` |
