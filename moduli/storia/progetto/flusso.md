# Flusso del distretto Storia

Distretto nato il 16/12/2026 (CA7-CA9, Nico; censimento degli editor https://claude.ai/artifact/G2iiey9a1m6VX32SuHC7fU). Trama, quest, scene con i dialoghi e scontri: la storia della campagna, dall'Officina al Tavolo.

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
  subgraph C_trama["Cantiere Trama"]
    F1(["F1 · Premessa"]):::utente
    F2["F2 · Atti e archi"]:::insieme
    F3["F3 · Minacce a orologio"]:::codex
    F4["F4 · «Ne servono N»"]:::codex
  end
  subgraph C_quest["Cantiere Quest"]
    F5["F5 · Nodi della quest"]:::insieme
    F6["F6 · Foglie"]:::insieme
    F7["F7 · Tracce e condizioni"]:::codex
    F8["F8 · Quest al Tavolo"]:::insieme
  end
  subgraph C_scena["Cantiere Scena e dialogo"]
    F9["F9 · Aggancio della scena"]:::insieme
    F10["F10 · Atmosfera a varianti"]:::codex
    F11["F11 · Dialogo per atteggiamento"]:::insieme
    F12(["F12 · «✓ detto» al Tavolo"]):::utente
  end
  subgraph C_scontri["Cantiere Scontri"]
    F13["F13 · Scontro di massima"]:::insieme
    F14["F14 · Taratura al Tavolo"]:::insieme
  end
  F1 -- "premessa" --> F2
  F2 -- "archi" --> F3
  F2 --> F4
  F4 -- "ne servono N" --> F5
  F5 --> F6
  F6 --> F7
  F7 --> F8
  F5 -- "passo di quest (SC5)" --> F9
  F9 --> F10
  F10 --> F11
  F11 --> F12
  F12 -- "uscita (PC14)" --> F8
  F5 -- "scontro previsto" --> F13
  F13 --> F14
  F14 -- "esito" --> F8
  classDef utente fill:#e2a72e,stroke:#e2a72e,color:#1b1508
  classDef insieme fill:#e2a72e,stroke:#111,stroke-width:3px,color:#1b1508
  classDef codex fill:#111,stroke:#111,color:#fff
  classDef ia fill:#c8371e,stroke:#c8371e,color:#fff
```

## Dove sta ogni passo

| Codice | Passo | Cantiere |
|---|---|---|
| F1 | Premessa | `trama` |
| F2 | Atti e archi | `trama` |
| F3 | Minacce a orologio | `trama` |
| F4 | «Ne servono N» | `trama` |
| F5 | Nodi della quest | `quest` |
| F6 | Foglie | `quest` |
| F7 | Tracce e condizioni | `quest` |
| F8 | Quest al Tavolo | `quest` |
| F9 | Aggancio della scena | `scena` |
| F10 | Atmosfera a varianti | `scena` |
| F11 | Dialogo per atteggiamento | `scena` |
| F12 | «✓ detto» al Tavolo | `scena` |
| F13 | Scontro di massima | `scontri` |
| F14 | Taratura al Tavolo | `scontri` |
