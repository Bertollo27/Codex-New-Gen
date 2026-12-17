# Flusso del cantiere Luogo (distretto Mappe)

La battle map dettagliata: pianta, arredo, resa, aggancio.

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
  subgraph C["Cantiere Luogo"]
    F10["F10 · Pianta"]:::insieme
    F11["F11 · Arredo"]:::codex
    F12["F12 · Resa"]:::codex
    F13["F13 · Aggancio"]:::insieme
  end
  subgraph X["Fuori dal cantiere (altri cantieri del distretto)"]
    F7["F7 · Edifici"]:::codex
    F14["F14 · Muri a snodi e porte"]:::insieme
    F15["F15 · Strati"]:::insieme
    F16(["F16 · Scegli punto o stanza"]):::utente
  end
  F7 -- "edificio → luogo" --> F10
  F10 --> F11
  F11 --> F12
  F12 --> F13
  F14 -- "tela" --> F10
  F15 -- "strati" --> F10
  F16 -- "punto o stanza" --> F13
  classDef utente fill:#e2a72e,stroke:#e2a72e,color:#1b1508
  classDef insieme fill:#e2a72e,stroke:#111,stroke-width:3px,color:#1b1508
  classDef codex fill:#111,stroke:#111,color:#fff
  classDef ia fill:#c8371e,stroke:#c8371e,color:#fff
```

## Passi

| Codice | Passo | Cosa fa | Riceve | Passa a | Chi opera | Stato | Dove | Thread |
|---|---|---|---|---|---|---|---|---|
| F10 | Pianta | Stanze, muri, porte e piani del luogo. | F7 (edificio → luogo); F14 (tela); F15 (strati) | F11 | Utente + Codex: Il Codex parte dall'edificio, il master disegna. | simulazioni | approvato con la demo (Nico 17/12) | Progettare l'editor del Luogo di NG |
| F11 | Arredo | Oggetti dal distretto Mondo 3D secondo ceto, ordine, condizione. | F10 | F12 | Codex: Il Codex arreda, il master ritocca. | simulazioni | approvato con la demo (Nico 17/12) | Progettare l'editor del Luogo di NG |
| F12 | Resa | Lo sfondo cotto del luogo (dal distretto Mondo 3D). | F11 | F13 | Codex: Automatica. | simulazioni | approvato con la demo (Nico 17/12) | Progettare l'editor del Luogo di NG |
| F13 | Aggancio | Punti e stanze agganciati a quest, scene e PNG. | F12; F16 (punto o stanza) | — | Utente + Codex: Il Codex propone, il master sceglie. | simulazioni | approvato con la demo (Nico 17/12) | Progettare l'editor del Luogo di NG |

## Con chi scambia

| Passo | Cantiere |
|---|---|
| F7 · Edifici | `zona` |
| F14 · Muri a snodi e porte | `tela` |
| F15 · Strati | `tela` |
| F16 · Scegli punto o stanza | `tela` |
