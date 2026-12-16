# Flusso del cantiere Tela comune e scala (distretto Mappe)

La tela comune delle piante (muri a snodi, porte, strati, scegli punto o stanza) e la scala con i tempi di viaggio.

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
  subgraph C["Cantiere Tela comune e scala"]
    F14["F14 · Muri a snodi e porte"]:::insieme
    F15["F15 · Strati"]:::insieme
    F16(["F16 · Scegli punto o stanza"]):::utente
    F17["F17 · Scala e tempi di viaggio"]:::codex
    F18["F18 · Maschere di taglia"]:::codex
  end
  subgraph X["Fuori dal cantiere (altri cantieri del distretto)"]
    F1["F1 · Forma"]:::insieme
    F6["F6 · Impianto"]:::insieme
    F10["F10 · Pianta"]:::insieme
    F13["F13 · Aggancio"]:::insieme
  end
  F14 -- "tela" --> F6
  F14 -- "tela" --> F10
  F15 -- "strati" --> F10
  F16 -- "punto o stanza" --> F13
  F17 -- "metri" --> F1
  F18 --> F17
  classDef utente fill:#e2a72e,stroke:#e2a72e,color:#1b1508
  classDef insieme fill:#e2a72e,stroke:#111,stroke-width:3px,color:#1b1508
  classDef codex fill:#111,stroke:#111,color:#fff
  classDef ia fill:#c8371e,stroke:#c8371e,color:#fff
```

## Passi

| Codice | Passo | Cosa fa | Riceve | Passa a | Chi opera | Stato | Dove | Thread |
|---|---|---|---|---|---|---|---|---|
| F14 | Muri a snodi e porte | Lo strumento comune per disegnare piante. | — | F6 (tela); F10 (tela) | Utente + Codex: Il master disegna, il Codex aggancia e misura. | da fare | proposto, da approvare con la demo | da assegnare |
| F15 | Strati | Piani e strati della pianta. | — | F10 (strati) | Utente + Codex: Il master li accende e spegne. | da fare | proposto, da approvare con la demo | da assegnare |
| F16 | Scegli punto o stanza | Il gesto comune per indicare un punto o una stanza. | — | F13 (punto o stanza) | Utente: Lo fa l'utente. | da fare | proposto, da approvare con la demo | da assegnare |
| F17 | Scala e tempi di viaggio | Grandezza in metri ↔ tempo di viaggio. | F18 | F1 (metri) | Codex: Calcolata. | da fare | proposto, da approvare con la demo | da assegnare |
| F18 | Maschere di taglia | Quanto spazio occupa una creatura per taglia. | — | F17 | Codex: Dal pacchetto del gioco. | da fare | proposto, da approvare con la demo | da assegnare |

## Con chi scambia

| Passo | Cantiere |
|---|---|
| F1 · Forma | `atlante` |
| F6 · Impianto | `zona` |
| F10 · Pianta | `luogo` |
| F13 · Aggancio | `luogo` |
