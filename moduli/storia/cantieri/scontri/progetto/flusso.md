# Flusso del cantiere Scontri (distretto Storia)

Lo scontro di massima preparato in Officina e tarato al Tavolo sul gruppo vero.

Demo: da fare (nel censimento c'è solo la descrizione).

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
  subgraph C["Cantiere Scontri"]
    F13["F13 · Scontro di massima"]:::insieme
    F14["F14 · Taratura al Tavolo"]:::insieme
  end
  subgraph X["Fuori dal cantiere (altri cantieri del distretto)"]
    F5["F5 · Nodi della quest"]:::insieme
    F8["F8 · Quest al Tavolo"]:::insieme
  end
  F5 -- "scontro previsto" --> F13
  F13 --> F14
  F14 -- "esito" --> F8
  classDef utente fill:#e2a72e,stroke:#e2a72e,color:#1b1508
  classDef insieme fill:#e2a72e,stroke:#111,stroke-width:3px,color:#1b1508
  classDef codex fill:#111,stroke:#111,color:#fff
  classDef ia fill:#c8371e,stroke:#c8371e,color:#fff
```

## Passi

| Codice | Passo | Cosa fa | Riceve | Passa a | Chi opera | Stato | Dove | Thread |
|---|---|---|---|---|---|---|---|---|
| F13 | Scontro di massima | In Officina: chi c'è, dove e perché, senza numeri definitivi. | F5 (scontro previsto) | F14 | Utente + Codex: Il Codex propone dal luogo e dalla quest, il master sceglie. | da fare | proposto, da approvare con la demo | da assegnare |
| F14 | Taratura al Tavolo | Al Tavolo lo scontro si tara sul gruppo presente; l'esito muove la quest. | F13 | F8 (esito) | Utente + Codex: Il Codex propone la taratura, il master decide. | da fare | proposto, da approvare con la demo | da assegnare |

## Con chi scambia

| Passo | Cantiere |
|---|---|
| F5 · Nodi della quest | `quest` |
| F8 · Quest al Tavolo | `quest` |
