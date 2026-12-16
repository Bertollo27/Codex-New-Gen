# Flusso del cantiere Quest (distretto Storia)

La quest a foglie: nodi, foglie (dialoghi, testi, PNG), tracce e condizioni. Da riprendere dal Codex di prima.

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
  subgraph C["Cantiere Quest"]
    F5["F5 · Nodi della quest"]:::insieme
    F6["F6 · Foglie"]:::insieme
    F7["F7 · Tracce e condizioni"]:::codex
    F8["F8 · Quest al Tavolo"]:::insieme
  end
  subgraph X["Fuori dal cantiere (altri cantieri del distretto)"]
    F4["F4 · «Ne servono N»"]:::codex
    F9["F9 · Aggancio della scena"]:::insieme
    F12(["F12 · «✓ detto» al Tavolo"]):::utente
    F13["F13 · Scontro di massima"]:::insieme
    F14["F14 · Taratura al Tavolo"]:::insieme
  end
  F4 -- "ne servono N" --> F5
  F5 --> F6
  F6 --> F7
  F7 --> F8
  F5 -- "passo di quest (SC5)" --> F9
  F12 -- "uscita (PC14)" --> F8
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
| F5 | Nodi della quest | I passi della quest e come si collegano. | F4 (ne servono N) | F6; F9 (passo di quest (SC5)); F13 (scontro previsto) | Utente + Codex: Il master disegna i nodi, il Codex propone i legami. | da fare | proposto, da approvare con la demo | da assegnare |
| F6 | Foglie | Attorno a ogni nodo dialoghi, testi e PNG che servono. | F5 | F7 | Utente + Codex: Il Codex compila le foglie, il master le corregge. | da fare | proposto, da approvare con la demo | da assegnare |
| F7 | Tracce e condizioni | Quando un nodo si apre o si chiude, con le condizioni comuni. | F6 | F8 | Codex: Le condizioni scattano da sole. | da fare | proposto, da approvare con la demo | da assegnare |
| F8 | Quest al Tavolo | La quest tracciata si vede al Tavolo e si muove con uscite ed esiti. | F7; F12 (uscita (PC14)); F14 (esito) | — | Utente + Codex: Il Codex muove i passi, il master può forzarli. | da fare | proposto, da approvare con la demo | da assegnare |

## Con chi scambia

| Passo | Cantiere |
|---|---|
| F4 · «Ne servono N» | `trama` |
| F9 · Aggancio della scena | `scena` |
| F12 · «✓ detto» al Tavolo | `scena` |
| F13 · Scontro di massima | `scontri` |
| F14 · Taratura al Tavolo | `scontri` |
