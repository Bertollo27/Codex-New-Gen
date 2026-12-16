# Flusso del cantiere Accordatore (distretto Suono)

Costruisce strumenti fedeli da riferimenti: misure da qualunque registrazione, suoni solo da fonti libere o rifatti da
noi (Nico 16/12/2026). Fatti flauto, violino, tromba, clarinetto, pianoforte (prove fuori da NG).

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
  subgraph C["Cantiere Accordatore"]
    F1["F1 · Registrazioni di misura"]:::insieme
    F7["F7 · Taglio e scarto"]:::codex
    F11["F11 · Impronta"]:::codex
    F12["F12 · Accordatore"]:::codex
    F13["F13 · Misura e correggi"]:::codex
    F18["F18 · Capacità"]:::codex
  end
  subgraph X["Fuori dal cantiere (altri cantieri, distretto, core)"]
    F6["F6 · Filiera dei campioni"]:::codex
    F17(["F17 · Ascolto e voto"]):::utente
    F22["F22 · Libreria Strumenti"]:::codex
  end
  F1 -->|solo numeri| F11
  F6 --> F7
  F7 -->|banco note| F12
  F11 --> F12
  F12 --> F13
  F13 -.->|corregge| F12
  F13 --> F17
  F17 --> F18
  F18 --> F22
  classDef utente fill:#e2a72e,stroke:#e2a72e,color:#1b1508
  classDef insieme fill:#e2a72e,stroke:#111,stroke-width:3px,color:#1b1508
  classDef codex fill:#111,stroke:#111,color:#fff
  classDef ia fill:#c8371e,stroke:#c8371e,color:#fff
```

## Passi

| Codice | Passo | Fascia · corsia | Cosa fa | Riceve | Passa a | Chi opera | Stato | Parte (thread) |
|---|---|---|---|---|---|---|---|---|
| F1 | Registrazioni di misura | Fonti · Orchestra | Strumenti veri suonati bene, anche protetti: se ne prendono solo numeri (attacco, tenuta, vibrato, timbro), mai il suono. Garanzie: Il file di misura non entra mai nella libreria né nel programma. | Registrazioni di riferimento, etichettate per registro, forza, articolazione, ambiente, esecutore. (da —) | Impronta dello strumento (solo numeri). (a F11) | Utente + Codex: Tu scegli e carichi i riferimenti; il Codex li misura. | in corso (provato fuori da NG) | Accordatore: «Progettare il gusto musicale del direttore d'orchestra» (accordatore) |
| F7 | Taglio e scarto | Accoglienza · Orchestra | Si toglie il silenzio iniziale (i campioni VCSL ne hanno 0,3 s), si scartano le note doppie e quelle con cali di volume dentro la tenuta. Garanzie: Inizio sul primo suono vero; ripiego su un'altra forza o sulla nota accanto. | Campioni misurati. (da F6) | Banco delle note pulito: per ogni nota e forza, il campione buono. (a F12) | Codex: Tutto automatico, con la regola di ripiego scritta. | in corso (provato fuori da NG) | Accordatore: «Progettare il gusto musicale del direttore d'orchestra» (accordatore) |
| F11 | Impronta | Costruzione · Orchestra | Le misure dello strumento vero, per registro e forza. Garanzie: Stesse misure sul riferimento e sullo strumento costruito, così si possono confrontare. | Registrazioni di misura. (da F1) | Una scheda di numeri per registro e forza. (a F12) | Codex: Tutto automatico. | in corso (provato fuori da NG) | Accordatore: «Progettare il gusto musicale del direttore d'orchestra» (accordatore) |
| F12 | Accordatore | Costruzione · Orchestra | Dal banco delle note e dall'impronta costruisce lo strumento: tenuta in ciclo, legato senza riattacco, coda vera della nota, smorzo per gli strumenti che si spengono da soli. Fatti flauto, violino, tromba, clarinetto, pianoforte. Garanzie: Taratura del volume fra strumenti fissata qui, non al Tavolo. | Banco delle note e impronta. (da F7, F11, F13) | Strumento in formato SFZ, una scheda per registro e forza. (a F13) | Codex: Tutto automatico; tu intervieni solo dal voto. | in corso (provato fuori da NG) | Accordatore: «Progettare il gusto musicale del direttore d'orchestra» (accordatore) |
| F13 | Misura e correggi | Costruzione · Orchestra | Suona la melodia universale (scala lenta, note lunghe piano e forte, staccato, frase, estremi), misura la distanza dal vero e corregge. Ripete finché non si avvicina. Garanzie: Distanza dal riferimento; niente scatti né buchi di volume. | Strumento costruito. (da F12) | Strumento candidato con la sua distanza misurata. (a F12, F17) | Codex: Ciclo automatico: si ferma quando la distanza non scende più. | in corso (provato fuori da NG) | Accordatore: «Progettare il gusto musicale del direttore d'orchestra» (accordatore) |
| F18 | Capacità | Catalogo · Orchestra | Ogni strumento si scompone in capacità con i tag: strumento, registro, nota, forza, articolazione (legato, staccato, glissato, tenuto) e i loro tempi. È quello che il direttore pesca. Garanzie: Ogni combinazione esiste o ha una regola del vicino scritta. | Strumento approvato. (da F17) | Indice delle capacità a codici fissi. (a F22) | Codex: Tutto automatico. | da fare | Accordatore: «Progettare il gusto musicale del direttore d'orchestra» (accordatore) |

## Con chi scambia

| Passo | Dove sta |
|---|---|
| F6 · Filiera dei campioni | core (librerie) |
| F17 · Ascolto e voto | core (librerie) |
| F22 · Libreria Strumenti | core (librerie) |
