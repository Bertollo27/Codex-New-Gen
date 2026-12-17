# Flusso del cantiere Zona (distretto Mappe)

La Zona (con «Genera un centro abitato»): impianto, edifici, vita, resa. Dentro l'editor di zone delle BM unificate c'è la sezione **Dungeon** (Nico 17/12): non è un editor a parte, apre gli strumenti specifici dei dungeon (F19-F22, demo https://claude.ai/artifact/G9vWVMEr9PduiwKQ3ULAwc approvata il 17/12). La stessa sezione si apre anche dall'editor delle scene.

Demo: editor della Zona https://claude.ai/artifact/7mQ1zuZSzyNVxP4QcL7vg1 (14/12) · editor delle zone delle BM unificate https://claude.ai/artifact/2znPPK13NSNCnduN7ABWkM (16/12, richiesta di Nico: zone a maniglie per tipo, sotto-zone, generazione automatica di natura, strade curve ed edifici, funzione e piani dell'edificio con piantina che si aggiorna, BM delle quest come isole preset con innesti stradali, libreria di preset più avanti). Le due demo coprono F6-F7; si approvano insieme col flusso.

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
  subgraph C["Cantiere Zona"]
    F6["F6 · Impianto"]:::insieme
    F7["F7 · Edifici"]:::codex
    F8["F8 · Vita"]:::codex
    F9["F9 · Resa"]:::codex
    subgraph S_dungeon["Sezione Dungeon"]
      F19["F19 · Programma"]:::insieme
      F20["F20 · Generazione"]:::codex
      F21["F21 · Ritocco a mano"]:::insieme
      F22["F22 · Livelli e ingressi"]:::insieme
    end
  end
  subgraph X["Fuori dal cantiere (altri cantieri del distretto)"]
    F3["F3 · Uomo"]:::insieme
    F10["F10 · Pianta"]:::insieme
    F13["F13 · Aggancio"]:::insieme
    F14["F14 · Muri a snodi e porte"]:::insieme
  end
  F3 -- "centro → Zona (PC-ATL3)" --> F6
  F6 --> F7
  F7 --> F8
  F8 --> F9
  F7 -- "edificio → luogo" --> F10
  F14 -- "tela" --> F6
  F14 -- "tela" --> F10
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
| F6 | Impianto | Strade, lotti e quartieri della zona. | F3 (centro → Zona (PC-ATL3)); F14 (tela) | F7 | Utente + Codex: Il Codex genera, il master ritocca. | in corso | approvato con la demo (Nico 16/12 22:56) | Progettare l'editor di zone delle BM unificate |
| F7 | Edifici | Gli edifici sui lotti, col loro tipo. | F6 | F8; F10 (edificio → luogo) | Codex: Generati dall'impianto; il master li cambia uno per uno. | in corso | approvato con la demo (Nico 16/12 22:56) | Progettare l'editor di zone delle BM unificate |
| F8 | Vita | Chi ci abita e lavora. | F7 | F9 | Codex: Dai mestieri e dai ceti; il master ritocca. | da fare | proposto, da approvare con la demo | da assegnare |
| F9 | Resa | La zona cotta a piastrelle (dal distretto Mondo 3D). | F8 | — | Codex: Automatica. | da fare | proposto, da approvare con la demo | da assegnare |
| F19 | Programma | Tipo di dungeon, profilo a matrioska e richieste delle quest. | — | F20 | Utente + Codex: il master sceglie tipo e profilo, le quest aggiungono richieste. | in corso | approvato con la demo (Nico 17/12) | Progettare l'editor di zone delle BM unificate |
| F20 | Generazione | Grafo delle stanze, forme, porte, acqua, luci, trappole e arredo (D30). | F19 | F21 | Codex: automatica, rifatta col 🎲. | in corso | approvato con la demo (Nico 17/12) | Progettare l'editor di zone delle BM unificate |
| F21 | Ritocco a mano | Stanze, grotte, collegamenti, porte e gomma; scheda della stanza. | F20; F14 (tela) | F22 | Utente + Codex: il master ritocca, il Codex aggancia. | in corso | approvato con la demo (Nico 17/12) | Progettare l'editor di zone delle BM unificate |
| F22 | Livelli e ingressi | Livelli allineati in scala e ingresso dalla Zona. | F21; F7 (ingresso) | F13 (stanza → luogo) | Utente + Codex: il master sceglie, il Codex allinea. | in corso | approvato con la demo (Nico 17/12) | Progettare l'editor di zone delle BM unificate |

## Con chi scambia

| Passo | Cantiere |
|---|---|
| F3 · Uomo | `atlante` |
| F10 · Pianta | `luogo` |
| F13 · Aggancio | `luogo` |
| F14 · Muri a snodi e porte | `tela` |
