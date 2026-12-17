# Flusso del cantiere Schede per tipo e petali (distretto Schede)

Il modello di ogni tipo (campi, obbligati, chi li vede), la scheda singola e la ricetta dei petali.

Demo: https://claude.ai/artifact/PThpWXDYCA3jvB1eHhTBTG (blocchi approvati da Nico il 14/12, v7 in lavori).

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
  subgraph C["Cantiere Schede per tipo e petali"]
    F1["F1 · Modello del tipo"]:::insieme
    F2["F2 · Scheda singola"]:::insieme
    F3["F3 · Ricetta dei petali"]:::insieme
    F4["F4 · Petali al Tavolo"]:::codex
  end
  subgraph X["Fuori dal cantiere (altri cantieri del distretto)"]
    F5["F5 · Regole del PG"]:::insieme
  end
  F1 -- "modello" --> F2
  F2 -- "campi" --> F3
  F3 -- "petali" --> F4
  F1 -- "tipo PG" --> F5
  classDef utente fill:#e2a72e,stroke:#e2a72e,color:#1b1508
  classDef insieme fill:#e2a72e,stroke:#111,stroke-width:3px,color:#1b1508
  classDef codex fill:#111,stroke:#111,color:#fff
  classDef ia fill:#c8371e,stroke:#c8371e,color:#fff
```

## Passi

| Codice | Passo | Cosa fa | Riceve | Passa a | Chi opera | Stato | Dove | Thread |
|---|---|---|---|---|---|---|---|---|
| F1 | Modello del tipo | Campi del tipo, quali sono obbligati e chi li vede. | — | F2 (modello); F5 (tipo PG) | Utente + Codex: Il tipo arriva dal pacchetto del gioco, il master lo ritocca. | da fare | proposto, da approvare con la demo | da assegnare |
| F2 | Scheda singola | La scheda di un'entità, compilata dal modello. | F1 (modello) | F3 (campi) | Utente + Codex: Il Codex (o «Compila con l'IA») propone, il master approva. | da fare | proposto, da approvare con la demo | da assegnare |
| F3 | Ricetta dei petali | Quali campi diventano petali, in che ordine e quando. | F2 (campi) | F4 (petali) | Utente + Codex: La ricetta viene dal tipo, il master la cambia. | da fare | proposto, da approvare con la demo | da assegnare |
| F4 | Petali al Tavolo | I petali si mostrano attorno alla bolla secondo la ricetta. | F3 (petali) | — | Codex: Da soli, secondo la ricetta. | da fare | proposto, da approvare con la demo | da assegnare |

## Con chi scambia

| Passo | Cantiere |
|---|---|
| F5 · Regole del PG | `giocatori` |
