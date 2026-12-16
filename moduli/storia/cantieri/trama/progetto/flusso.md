# Flusso del cantiere Trama (distretto Storia)

Premessa, atti e archi, minacce a orologio e «ne servono N»: lo scheletro della campagna.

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
  subgraph C["Cantiere Trama"]
    F1(["F1 · Premessa"]):::utente
    F2["F2 · Atti e archi"]:::insieme
    F3["F3 · Minacce a orologio"]:::codex
    F4["F4 · «Ne servono N»"]:::codex
  end
  subgraph X["Fuori dal cantiere (altri cantieri del distretto)"]
    F5["F5 · Nodi della quest"]:::insieme
  end
  F1 -- "premessa" --> F2
  F2 -- "archi" --> F3
  F2 --> F4
  F4 -- "ne servono N" --> F5
  classDef utente fill:#e2a72e,stroke:#e2a72e,color:#1b1508
  classDef insieme fill:#e2a72e,stroke:#111,stroke-width:3px,color:#1b1508
  classDef codex fill:#111,stroke:#111,color:#fff
  classDef ia fill:#c8371e,stroke:#c8371e,color:#fff
```

## Passi

| Codice | Passo | Cosa fa | Riceve | Passa a | Chi opera | Stato | Dove | Thread |
|---|---|---|---|---|---|---|---|---|
| F1 | Premessa | Il master scrive l'idea della campagna in poche righe. | — | F2 (premessa) | Utente: La scrive il master. | da fare | proposto, da approvare con la demo | da assegnare |
| F2 | Atti e archi | La trama si divide in atti e archi, con i loro snodi. | F1 (premessa) | F3 (archi); F4 | Utente + Codex: Il Codex propone la divisione, il master la ritocca. | da fare | proposto, da approvare con la demo | da assegnare |
| F3 | Minacce a orologio | Le minacce avanzano col tempo del mondo se i PG non intervengono. | F2 (archi) | — | Codex: Avanzano da sole col motore del tempo; il master può fermarle. | da fare | proposto, da approvare con la demo | da assegnare |
| F4 | «Ne servono N» | Conta cosa serve a ogni arco (quest, luoghi, PNG) e lo mette nel Da fare. | F2 | F5 (ne servono N) | Codex: Conta da solo e scrive cosa manca. | da fare | proposto, da approvare con la demo | da assegnare |

## Con chi scambia

| Passo | Cantiere |
|---|---|
| F5 · Nodi della quest | `quest` |
