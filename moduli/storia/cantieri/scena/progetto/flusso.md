# Flusso del cantiere Scena e dialogo (distretto Storia)

Aggancio, atmosfera a varianti, dialogo per atteggiamento e «✓ detto».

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
  subgraph C["Cantiere Scena e dialogo"]
    F9["F9 · Aggancio della scena"]:::insieme
    F10["F10 · Atmosfera a varianti"]:::codex
    F11["F11 · Dialogo per atteggiamento"]:::insieme
    F12(["F12 · «✓ detto» al Tavolo"]):::utente
  end
  subgraph X["Fuori dal cantiere (altri cantieri del distretto)"]
    F5["F5 · Nodi della quest"]:::insieme
    F8["F8 · Quest al Tavolo"]:::insieme
  end
  F5 -- "passo di quest (SC5)" --> F9
  F9 --> F10
  F10 --> F11
  F11 --> F12
  F12 -- "uscita (PC14)" --> F8
  classDef utente fill:#e2a72e,stroke:#e2a72e,color:#1b1508
  classDef insieme fill:#e2a72e,stroke:#111,stroke-width:3px,color:#1b1508
  classDef codex fill:#111,stroke:#111,color:#fff
  classDef ia fill:#c8371e,stroke:#c8371e,color:#fff
```

## Passi

| Codice | Passo | Cosa fa | Riceve | Passa a | Chi opera | Stato | Dove | Thread |
|---|---|---|---|---|---|---|---|---|
| F9 | Aggancio della scena | La scena si aggancia a un passo di quest, a un luogo e ai PNG. | F5 (passo di quest (SC5)) | F10 | Utente + Codex: Il Codex propone l'aggancio dal passo di quest, il master conferma. | da fare | proposto, da approvare con la demo | da assegnare |
| F10 | Atmosfera a varianti | Descrizioni e atmosfera con varianti per ora, meteo e stato. | F9 | F11 | Codex: Sceglie la variante dalla situazione. | da fare | proposto, da approvare con la demo | da assegnare |
| F11 | Dialogo per atteggiamento | La mappa del dialogo: cosa dice il PNG secondo l'atteggiamento dei PG. | F10 | F12 | Utente + Codex: Il Codex propone le battute, il master le scrive o le ritocca. | da fare | proposto, da approvare con la demo | da assegnare |
| F12 | «✓ detto» al Tavolo | Il master segna cosa è stato detto; le uscite muovono la quest. | F11 | F8 (uscita (PC14)) | Utente: Lo segna il master al Tavolo. | da fare | proposto, da approvare con la demo | da assegnare |

## Con chi scambia

| Passo | Cantiere |
|---|---|
| F5 · Nodi della quest | `quest` |
| F8 · Quest al Tavolo | `quest` |
