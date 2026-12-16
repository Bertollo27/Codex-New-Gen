# Flusso del cantiere Materiali (distretto Mondo 3D)

Le ricette procedurali dei materiali, la lettura del rilievo e i campioni cotti a 80° (era «Materiali e superfici» nel
censimento). Le librerie dei materiali restano nel core: il cantiere le riempie con le azioni del core.

Il flusso comune e i passi degli altri cantieri stanno in `../../../progetto/flusso.md` (il distretto). I codici F sono quelli del distretto. Passi nuovi, tolti o riordinati solo col sì di Nico.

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
  subgraph C["Cantiere Materiali"]
    F1["F1 · Ricette dei materiali"]:::codex
    F17["F17 · Lettura del rilievo"]:::codex
    F19["F19 · Campioni a 80°"]:::insieme
  end
  subgraph X["Fuori dal cantiere (altri cantieri, distretto, core)"]
    F10["F10 · 2 · Analisi tecnica 3D"]:::codex
    F22["F22 · Anagrafe comune"]:::codex
  end
  F1 -- "ricetta + campioni" --> F10
  F17 -- "materiale" --> F19
  F19 -- "campioni giudicati" --> F22
  classDef utente fill:#e2a72e,stroke:#e2a72e,color:#1b1508
  classDef insieme fill:#e2a72e,stroke:#111,stroke-width:3px,color:#1b1508
  classDef codex fill:#111,stroke:#111,color:#fff
  classDef ia fill:#c8371e,stroke:#c8371e,color:#fff
```

## Passi

| Codice | Passo | Tappa | Cosa fa | Riceve | Passa a | Chi opera | Stato | Dove | Thread |
|---|---|---|---|---|---|---|---|---|---|
| F1 | Ricette dei materiali (ambienti) | 1 · Fonti (da dove arriva) | Materiali procedurali nostri, scritti come ricette Blender. Niente texture scaricate (Nico 15/12). Schede e valori mv- nel core dal 15/12 (PR 61); Due livelli: sulla forma la famiglia, la superficie la sceglie il Codex; Pelli, scaglie e pellicce = materiali vivi, a parte. | — | F10 (ricetta + campioni) | Codex: Le ricette sono fisse: il Codex genera da sole tutte le varianti. Una ricetta nuova è lavoro di sviluppo. | fatto | nel core | Completare la libreria dei materiali 3D |
| F17 | Lettura del rilievo (ambienti) | 3 · Scheda e verifiche (cosa sa fare) | Un gruppo comune su ogni materiale perché il rilievo si legga dall'alto come nelle trame dipinte. Prova luce dipinta: pietra troppo chiara, forza da scegliere. | — | F19 (materiale) | Codex: Il gruppo di lettura del rilievo si applica da solo a ogni materiale. | in corso | in prova sul pc2 | Completare la libreria dei materiali 3D |
| F19 | Campioni a 80° (ambienti) | 3 · Scheda e verifiche (cosa sa fare) | Ogni valore viene cotto in un campione con la camera della campagna, per giudicarlo a occhio. materiale.campioni.* nel core. | F17 (materiale) | F22 (campioni giudicati) | Utente + Codex: Il Codex cuoce i campioni, l'utente li giudica. | fatto | nel core | Completare la libreria dei materiali 3D |

## Con chi scambia

| Passo | Dove sta |
|---|---|
| F10 · 2 · Analisi tecnica 3D (comune) | distretto (comune) |
| F22 · Anagrafe comune (comune) | core (librerie) |
