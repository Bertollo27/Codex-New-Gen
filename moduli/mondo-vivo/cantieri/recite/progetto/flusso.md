# Flusso del cantiere Recite (distretto Mondo vivo)

Le giornate dei PNG su postazioni, a battiti.

Demo: https://claude.ai/artifact/1iB711M65BzvwokTxHNXWS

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
  subgraph C["Cantiere Recite"]
    F6["F6 · Postazioni"]:::insieme
    F7["F7 · Giornata del PNG"]:::codex
    F8["F8 · Battiti"]:::codex
    F9["F9 · Recita al Tavolo"]:::codex
  end
  subgraph X["Fuori dal cantiere (altri cantieri del distretto)"]
    F4["F4 · Quando"]:::insieme
  end
  F6 --> F7
  F7 --> F8
  F8 --> F9
  F4 -- "carta di resa (EF1)" --> F9
  classDef utente fill:#e2a72e,stroke:#e2a72e,color:#1b1508
  classDef insieme fill:#e2a72e,stroke:#111,stroke-width:3px,color:#1b1508
  classDef codex fill:#111,stroke:#111,color:#fff
  classDef ia fill:#c8371e,stroke:#c8371e,color:#fff
```

## Passi

| Codice | Passo | Cosa fa | Riceve | Passa a | Chi opera | Stato | Dove | Thread |
|---|---|---|---|---|---|---|---|---|
| F6 | Postazioni | Dove può stare un PNG nel luogo e cosa ci fa. | — | F7 | Utente + Codex: Dai posti d'uso degli oggetti; il master aggiunge. | da fare | proposto, da approvare con la demo | da assegnare |
| F7 | Giornata del PNG | La routine dal mestiere, dal ceto e dall'ora. | F6 | F8 | Codex: Automatica; il master la ritocca. | da fare | proposto, da approvare con la demo | da assegnare |
| F8 | Battiti | La recita va a battiti, insieme alla musica. | F7 | F9 | Codex: Automatica. | da fare | proposto, da approvare con la demo | da assegnare |
| F9 | Recita al Tavolo | I PNG si muovono e recitano dove si gioca. | F8; F4 (carta di resa (EF1)) | — | Codex: Automatica; il master prende un PNG quando vuole. | da fare | proposto, da approvare con la demo | da assegnare |

## Con chi scambia

| Passo | Cantiere |
|---|---|
| F4 · Quando | `effetti` |
