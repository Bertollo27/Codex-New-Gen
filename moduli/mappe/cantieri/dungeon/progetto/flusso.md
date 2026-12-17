# Flusso del cantiere Dungeon (distretto Mappe)

Caverne, tane, cripte, templi, sotterranei costruiti, rovine, fogne, miniere e labirinti, su più livelli.

Demo: https://claude.ai/artifact/G9vWVMEr9PduiwKQ3ULAwc (approvata da Nico il 17/12). Il flusso comune sta in `../../../progetto/flusso.md`; i codici F sono quelli del distretto.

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
  subgraph C["Cantiere Dungeon"]
    F19["F19 · Programma"]:::insieme
    F20["F20 · Generazione"]:::codex
    F21["F21 · Ritocco a mano"]:::insieme
    F22["F22 · Livelli e ingressi"]:::insieme
  end
  subgraph X["Fuori dal cantiere (altri cantieri del distretto)"]
    F7["F7 · Edifici"]:::codex
    F13["F13 · Aggancio"]:::insieme
    F14["F14 · Muri a snodi e porte"]:::insieme
  end
  F19 --> F20
  F20 --> F21
  F21 --> F22
  F7 -- "cantina, pozzo, botola → ingresso" --> F22
  F14 -- "tela" --> F21
  F22 -- "stanza → luogo" --> F13
  classDef utente fill:#e2a72e,stroke:#e2a72e,color:#1b1508
  classDef insieme fill:#e2a72e,stroke:#111,stroke-width:3px,color:#1b1508
  classDef codex fill:#111,stroke:#111,color:#fff
  classDef ia fill:#c8371e,stroke:#c8371e,color:#fff
```

## Passi

| Codice | Passo | Cosa fa | Riceve | Passa a | Chi opera | Stato | Dove | Thread |
|---|---|---|---|---|---|---|---|---|
| F19 | Programma | Tipo di dungeon, profilo a matrioska e richieste delle quest. | — | F20 | Utente + Codex: il master sceglie tipo e profilo, le quest aggiungono richieste. | da fare | approvato con la demo (Nico 17/12) | Progettare l'editor di zone delle BM unificate |
| F20 | Generazione | Grafo delle stanze, forme, porte, acqua, luci, trappole e arredo (D30). | F19 | F21 | Codex: automatica, rifatta col 🎲. | da fare | approvato con la demo (Nico 17/12) | Progettare l'editor di zone delle BM unificate |
| F21 | Ritocco a mano | Stanze, grotte, collegamenti, porte e gomma; scheda della stanza. | F20; F14 (tela) | F22 | Utente + Codex: il master ritocca, il Codex aggancia. | da fare | approvato con la demo (Nico 17/12) | Progettare l'editor di zone delle BM unificate |
| F22 | Livelli e ingressi | Livelli allineati in scala e ingresso dalla Zona. | F21; F7 (ingresso) | F13 (stanza → luogo) | Utente + Codex: il master sceglie, il Codex allinea. | da fare | approvato con la demo (Nico 17/12) | Progettare l'editor di zone delle BM unificate |

## Con chi scambia

| Passo | Cantiere |
|---|---|
| F7 · Edifici | `zona` |
| F13 · Aggancio | `luogo` |
| F14 · Muri a snodi e porte | `tela` |
