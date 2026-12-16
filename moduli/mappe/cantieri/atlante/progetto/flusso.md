# Flusso del cantiere Mondo e Atlante (distretto Mappe)

L'Atlante per strati (Forma, Natura, Uomo, Resa) con aree per scopo, e lo zoom continuo Mondo › Atlante › Zona › Luogo.

Demo: https://claude.ai/artifact/YBm7DEqYKnZVarcX5QjFzJ

**In ideazione**: passi proposti, da approvare con la demo. Il flusso comune sta in `../../../progetto/flusso.md`; i codici F sono quelli del distretto.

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
  subgraph C["Cantiere Mondo e Atlante"]
    F1["F1 · Forma"]:::insieme
    F2["F2 · Natura"]:::codex
    F3["F3 · Uomo"]:::insieme
    F4["F4 · Resa"]:::codex
    F5["F5 · Zoom continuo"]:::codex
  end
  subgraph X["Fuori dal cantiere (altri cantieri del distretto)"]
    F6["F6 · Impianto"]:::insieme
    F17["F17 · Scala e tempi di viaggio"]:::codex
  end
  F1 --> F2
  F2 --> F3
  F3 --> F4
  F4 --> F5
  F3 -- "centro → Zona (PC-ATL3)" --> F6
  F17 -- "metri" --> F1
  classDef utente fill:#e2a72e,stroke:#e2a72e,color:#1b1508
  classDef insieme fill:#e2a72e,stroke:#111,stroke-width:3px,color:#1b1508
  classDef codex fill:#111,stroke:#111,color:#fff
  classDef ia fill:#c8371e,stroke:#c8371e,color:#fff
```

## Passi

| Codice | Passo | Cosa fa | Riceve | Passa a | Chi opera | Stato | Dove | Thread |
|---|---|---|---|---|---|---|---|---|
| F1 | Forma | Terre, mari, rilievi in metri. | F17 (metri) | F2 | Utente + Codex: Il master disegna o carica, il Codex ricava la forma. | da fare | proposto, da approvare con la demo | da assegnare |
| F2 | Natura | Clima, boschi, fiumi dalla forma. | F1 | F3 | Codex: Ricavata dalla forma; il master ritocca. | da fare | proposto, da approvare con la demo | da assegnare |
| F3 | Uomo | Centri, strade, confini, aree per scopo. | F2 | F4; F6 (centro → Zona (PC-ATL3)) | Utente + Codex: Il master piazza, il Codex propone strade e aree. | da fare | proposto, da approvare con la demo | da assegnare |
| F4 | Resa | Come si vede l'Atlante, a tasselli dove si gioca. | F3 | F5 | Codex: Automatica. | da fare | proposto, da approvare con la demo | da assegnare |
| F5 | Zoom continuo | Mondo › Atlante › Zona › Luogo senza cambi di pagina. | F4 | — | Codex: Automatico. | da fare | proposto, da approvare con la demo | da assegnare |

## Con chi scambia

| Passo | Cantiere |
|---|---|
| F6 · Impianto | `zona` |
| F17 · Scala e tempi di viaggio | `tela` |
