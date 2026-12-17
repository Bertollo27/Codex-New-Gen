# Flusso del distretto Mappe

Distretto nato il 16/12/2026 (CA7-CA9, Nico; censimento degli editor https://claude.ai/artifact/G2iiey9a1m6VX32SuHC7fU). Mondo e Atlante, Zona (con la sezione Dungeon), Luogo e la tela comune con la scala: tre livelli della stessa mappa.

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
  subgraph C_atlante["Cantiere Mondo e Atlante"]
    F1["F1 · Forma"]:::insieme
    F2["F2 · Natura"]:::codex
    F3["F3 · Uomo"]:::insieme
    F4["F4 · Resa"]:::codex
    F5["F5 · Zoom continuo"]:::codex
  end
  subgraph C_zona["Cantiere Zona"]
    F6["F6 · Impianto"]:::insieme
    F7["F7 · Edifici"]:::codex
    F8["F8 · Vita"]:::codex
    F9["F9 · Resa"]:::codex
    F19["F19 · Dungeon: programma"]:::insieme
    F20["F20 · Dungeon: generazione"]:::codex
    F21["F21 · Dungeon: ritocco a mano"]:::insieme
    F22["F22 · Dungeon: livelli e ingressi"]:::insieme
  end
  subgraph C_luogo["Cantiere Luogo"]
    F10["F10 · Pianta"]:::insieme
    F11["F11 · Arredo"]:::codex
    F12["F12 · Resa"]:::codex
    F13["F13 · Aggancio"]:::insieme
  end
  subgraph C_tela["Cantiere Tela comune e scala"]
    F14["F14 · Muri a snodi e porte"]:::insieme
    F15["F15 · Strati"]:::insieme
    F16(["F16 · Scegli punto o stanza"]):::utente
    F17["F17 · Scala e tempi di viaggio"]:::codex
    F18["F18 · Maschere di taglia"]:::codex
  end
  F1 --> F2
  F2 --> F3
  F3 --> F4
  F4 --> F5
  F3 -- "centro → Zona (PC-ATL3)" --> F6
  F6 --> F7
  F7 --> F8
  F8 --> F9
  F7 -- "edificio → luogo" --> F10
  F10 --> F11
  F11 --> F12
  F12 --> F13
  F14 -- "tela" --> F6
  F14 -- "tela" --> F10
  F15 -- "strati" --> F10
  F16 -- "punto o stanza" --> F13
  F17 -- "metri" --> F1
  F18 --> F17
  F19 --> F20
  F20 --> F21
  F21 --> F22
  F7 -- "ingresso" --> F22
  F14 -- "tela" --> F21
  F22 -- "stanza → luogo" --> F13
  classDef utente fill:#e2a72e,stroke:#e2a72e,color:#1b1508
  classDef insieme fill:#e2a72e,stroke:#111,stroke-width:3px,color:#1b1508
  classDef codex fill:#111,stroke:#111,color:#fff
  classDef ia fill:#c8371e,stroke:#c8371e,color:#fff
```

## Dove sta ogni passo

| Codice | Passo | Cantiere |
|---|---|---|
| F1 | Forma | `atlante` |
| F2 | Natura | `atlante` |
| F3 | Uomo | `atlante` |
| F4 | Resa | `atlante` |
| F5 | Zoom continuo | `atlante` |
| F6 | Impianto | `zona` |
| F7 | Edifici | `zona` |
| F8 | Vita | `zona` |
| F9 | Resa | `zona` |
| F10 | Pianta | `luogo` |
| F11 | Arredo | `luogo` |
| F12 | Resa | `luogo` |
| F13 | Aggancio | `luogo` |
| F14 | Muri a snodi e porte | `tela` |
| F15 | Strati | `tela` |
| F16 | Scegli punto o stanza | `tela` |
| F17 | Scala e tempi di viaggio | `tela` |
| F18 | Maschere di taglia | `tela` |
| F19 | Dungeon: programma | `zona` (sezione Dungeon) |
| F20 | Dungeon: generazione | `zona` (sezione Dungeon) |
| F21 | Dungeon: ritocco a mano | `zona` (sezione Dungeon) |
| F22 | Dungeon: livelli e ingressi | `zona` (sezione Dungeon) |
