# Flusso del distretto Mondo vivo

Distretto nato il 16/12/2026 (CA7-CA9, Nico; censimento degli editor https://claude.ai/artifact/G2iiey9a1m6VX32SuHC7fU). Effetti grafici e recite dei PNG: il mondo che si muove e reagisce.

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
  subgraph C_effetti["Cantiere Effetti grafici"]
    F1["F1 · Forma"]:::insieme
    F2["F2 · Aspetto"]:::insieme
    F3["F3 · Vita"]:::codex
    F4["F4 · Quando"]:::insieme
    F5["F5 · Teatrino di combattimento"]:::codex
  end
  subgraph C_recite["Cantiere Recite"]
    F6["F6 · Postazioni"]:::insieme
    F7["F7 · Giornata del PNG"]:::codex
    F8["F8 · Battiti"]:::codex
    F9["F9 · Recita al Tavolo"]:::codex
  end
  F1 --> F2
  F2 --> F3
  F3 --> F4
  F4 -- "carta di resa" --> F5
  F6 --> F7
  F7 --> F8
  F8 --> F9
  F4 -- "carta di resa (EF1)" --> F9
  classDef utente fill:#e2a72e,stroke:#e2a72e,color:#1b1508
  classDef insieme fill:#e2a72e,stroke:#111,stroke-width:3px,color:#1b1508
  classDef codex fill:#111,stroke:#111,color:#fff
  classDef ia fill:#c8371e,stroke:#c8371e,color:#fff
```

## Dove sta ogni passo

| Codice | Passo | Cantiere |
|---|---|---|
| F1 | Forma | `effetti` |
| F2 | Aspetto | `effetti` |
| F3 | Vita | `effetti` |
| F4 | Quando | `effetti` |
| F5 | Teatrino di combattimento | `effetti` |
| F6 | Postazioni | `recite` |
| F7 | Giornata del PNG | `recite` |
| F8 | Battiti | `recite` |
| F9 | Recita al Tavolo | `recite` |
