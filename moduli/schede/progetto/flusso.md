# Flusso del distretto Schede

Distretto nato il 16/12/2026 (CA7-CA9, Nico; censimento degli editor https://claude.ai/artifact/G2iiey9a1m6VX32SuHC7fU). Le schede di ogni tipo di entità, con i petali che mostrano, e le schede dei giocatori.

**In ideazione.** I passi sono una prima proposta ricavata dalle demo e dal censimento: si approvano con la demo di ogni cantiere (CA6). Passi nuovi, tolti o riordinati solo col sì di Nico. I codici F sono unici in tutto il distretto; ogni passo è descritto nel flusso del suo cantiere.

## Legenda: chi opera

| Chi opera | Quando | Segno |
|---|---|---|
| Utente | solo il master o il giocatore | forma tonda, ocra |
| Utente + Codex | l'utente sceglie, il Codex propone o esegue | rettangolo ocra bordato di scuro |
| Codex | automatico | rettangolo scuro |
| IA | l'IA collegata | esagono rosso mattone |

## Diagramma comune

```mermaid
flowchart LR
  subgraph C_schede_tipo["Cantiere Schede per tipo e petali"]
    F1["F1 · Modello del tipo"]:::insieme
    F2["F2 · Scheda singola"]:::insieme
    F3["F3 · Ricetta dei petali"]:::insieme
    F4["F4 · Petali al Tavolo"]:::codex
  end
  subgraph C_giocatori["Cantiere Giocatori"]
    F5["F5 · Regole del PG"]:::insieme
    F6(["F6 · Chi è"]):::utente
    F7["F7 · Legami ⚓ con la trama"]:::insieme
  end
  F1 -- "modello" --> F2
  F2 -- "campi" --> F3
  F3 -- "petali" --> F4
  F1 -- "tipo PG" --> F5
  F5 --> F6
  F6 --> F7
  classDef utente fill:#e2a72e,stroke:#e2a72e,color:#1b1508
  classDef insieme fill:#e2a72e,stroke:#111,stroke-width:3px,color:#1b1508
  classDef codex fill:#111,stroke:#111,color:#fff
  classDef ia fill:#c8371e,stroke:#c8371e,color:#fff
```

## Dove sta ogni passo

| Codice | Passo | Cantiere |
|---|---|---|
| F1 | Modello del tipo | `schede-tipo` |
| F2 | Scheda singola | `schede-tipo` |
| F3 | Ricetta dei petali | `schede-tipo` |
| F4 | Petali al Tavolo | `schede-tipo` |
| F5 | Regole del PG | `giocatori` |
| F6 | Chi è | `giocatori` |
| F7 | Legami ⚓ con la trama | `giocatori` |
