# Flusso del cantiere Effetti grafici (distretto Mondo vivo)

Effetti animati (fuoco, magie, acqua, nebbia, colpi): forma, aspetto, vita, quando; teatrino di combattimento.

Demo: https://claude.ai/artifact/AhPnMgr2RaVuihsFHbB3ch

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
  subgraph C["Cantiere Effetti grafici"]
    F1["F1 · Forma"]:::insieme
    F2["F2 · Aspetto"]:::insieme
    F3["F3 · Vita"]:::codex
    F4["F4 · Quando"]:::insieme
    F5["F5 · Teatrino di combattimento"]:::codex
  end
  subgraph X["Fuori dal cantiere (altri cantieri del distretto)"]
    F9["F9 · Recita al Tavolo"]:::codex
  end
  F1 --> F2
  F2 --> F3
  F3 --> F4
  F4 -- "carta di resa" --> F5
  F4 -- "carta di resa (EF1)" --> F9
  classDef utente fill:#e2a72e,stroke:#e2a72e,color:#1b1508
  classDef insieme fill:#e2a72e,stroke:#111,stroke-width:3px,color:#1b1508
  classDef codex fill:#111,stroke:#111,color:#fff
  classDef ia fill:#c8371e,stroke:#c8371e,color:#fff
```

## Passi

| Codice | Passo | Cosa fa | Riceve | Passa a | Chi opera | Stato | Dove | Thread |
|---|---|---|---|---|---|---|---|---|
| F1 | Forma | La forma dell'effetto (particelle, onde, strisce). | — | F2 | Utente + Codex: Il master sceglie, il Codex propone dalla cassetta delle tecniche. | da fare | proposto, da approvare con la demo | da assegnare |
| F2 | Aspetto | Colori, luce, tratto nello stile della campagna. | F1 | F3 | Utente + Codex: Il Codex propone dallo stile, il master ritocca. | da fare | proposto, da approvare con la demo | da assegnare |
| F3 | Vita | Come nasce, dura e finisce. | F2 | F4 | Codex: Automatica dai valori. | da fare | proposto, da approvare con la demo | da assegnare |
| F4 | Quando | A cosa si aggancia: incantesimo, oggetto, area, evento. | F3 | F5 (carta di resa); F9 (carta di resa (EF1)) | Utente + Codex: Arriva dal tipo; il master aggiunge «solo questa scheda». | da fare | proposto, da approvare con la demo | da assegnare |
| F5 | Teatrino di combattimento | L'effetto suonato su un attacco di prova. | F4 (carta di resa) | — | Codex: Automatico. | da fare | proposto, da approvare con la demo | da assegnare |

## Con chi scambia

| Passo | Cantiere |
|---|---|
| F9 · Recita al Tavolo | `recite` |
