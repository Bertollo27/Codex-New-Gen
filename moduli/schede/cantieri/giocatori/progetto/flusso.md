# Flusso del cantiere Giocatori (distretto Schede)

L'editor dei PG: regole, chi è, legami ⚓ con la trama.

Demo: https://claude.ai/artifact/Cqn793enMcvAXdpktovrzy (fasi approvate da Nico il 14/12).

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
  subgraph C["Cantiere Giocatori"]
    F5["F5 · Regole del PG"]:::insieme
    F6(["F6 · Chi è"]):::utente
    F7["F7 · Legami ⚓ con la trama"]:::insieme
  end
  subgraph X["Fuori dal cantiere (altri cantieri del distretto)"]
    F1["F1 · Modello del tipo"]:::insieme
  end
  F1 -- "tipo PG" --> F5
  F5 --> F6
  F6 --> F7
  classDef utente fill:#e2a72e,stroke:#e2a72e,color:#1b1508
  classDef insieme fill:#e2a72e,stroke:#111,stroke-width:3px,color:#1b1508
  classDef codex fill:#111,stroke:#111,color:#fff
  classDef ia fill:#c8371e,stroke:#c8371e,color:#fff
```

## Passi

| Codice | Passo | Cosa fa | Riceve | Passa a | Chi opera | Stato | Dove | Thread |
|---|---|---|---|---|---|---|---|---|
| F5 | Regole del PG | La parte di regole del PG, dal pacchetto del gioco. | F1 (tipo PG) | F6 | Utente + Codex: Il giocatore sceglie, il Codex fa i conti. | da fare | proposto, da approvare con la demo | da assegnare |
| F6 | Chi è | Storia, aspetto e carattere del PG. | F5 | F7 | Utente: Lo scrive il giocatore, il master approva. | da fare | proposto, da approvare con la demo | da assegnare |
| F7 | Legami ⚓ con la trama | Gli agganci del PG alla trama e ai PNG. | F6 | — | Utente + Codex: Il Codex propone gli agganci dalla trama, il master sceglie. | da fare | proposto, da approvare con la demo | da assegnare |

## Con chi scambia

| Passo | Cantiere |
|---|---|
| F1 · Modello del tipo | `schede-tipo` |
