# Flusso del cantiere Manichini e creature (distretto Mondo 3D)

Manichino UAL, movimenti, vestiti e armi, bestie e mostri, scheda della creatura e limiti dei giunti, fino alle figure
che si muovono al Tavolo. Oggi tutto in prova sul pc2, in D:\NG-3D.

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
  subgraph C["Cantiere Manichini e creature"]
    F5["F5 · Manichino UAL"]:::insieme
    F6(["F6 · Movimenti UAL"]):::utente
    F7(["F7 · Vestiti e armi"]):::utente
    F8(["F8 · Bestie e mostri"]):::utente
    F20["F20 · Scheda della creatura"]:::insieme
    F21["F21 · Limiti dei giunti"]:::insieme
    F29["F29 · Chi c'è e cosa fa"]:::codex
    F32["F32 · Fotogrammi delle figure"]:::codex
    F41["F41 · Figure in movimento"]:::codex
  end
  subgraph X["Fuori dal cantiere (altri cantieri, distretto, core)"]
    F9["F9 · 1 · Fonte e licenza"]:::codex
    F10["F10 · 2 · Analisi tecnica 3D"]:::codex
    F13(["F13 · 5 · Revisione sui dubbi"]):::utente
    F22["F22 · Anagrafe comune"]:::codex
    F23["F23 · Magazzino D:\NG-3D"]:::codex
    F40["F40 · Tavolo"]:::insieme
  end
  F5 -- "scheletro e pezzi" --> F10
  F6 -- "clip" --> F10
  F7 -- "capi + licenza" --> F9
  F8 -- "modello + licenza" --> F9
  F9 -- "asset con credito" --> F10
  F13 -- "creatura accolta" --> F20
  F20 -- "scheletro" --> F21
  F20 -- "creatura verificata" --> F22
  F21 -- "manichino con limiti" --> F23
  F23 -- "manichino, clip" --> F32
  F29 -- "chi e cosa fa" --> F32
  F32 -- "fotogrammi" --> F41
  F41 -- "figure" --> F40
  classDef utente fill:#e2a72e,stroke:#e2a72e,color:#1b1508
  classDef insieme fill:#e2a72e,stroke:#111,stroke-width:3px,color:#1b1508
  classDef codex fill:#111,stroke:#111,color:#fff
  classDef ia fill:#c8371e,stroke:#c8371e,color:#fff
```

## Passi

| Codice | Passo | Tappa | Cosa fa | Riceve | Passa a | Chi opera | Stato | Dove | Thread |
|---|---|---|---|---|---|---|---|---|---|
| F5 | Manichino UAL (creature) | 1 · Fonti (da dove arriva) | La base di tutte le figure umanoidi: il manichino UAL a pezzi con mani e piedi spezzati e la testa standard. Viso scolpito bocciato, rifatto a parte; I limiti dei giunti oggi sono solo scritti (card aperta); Studio del manichino = riferimento fisso (Nico 15/12). | — | F10 (scheletro e pezzi) | Utente + Codex: Il Codex tiene pezzi e giunti; l'utente decide la forma e approva. | in corso | in prova sul pc2 | Ordinare la libreria 3D di NG su D |
| F6 | Movimenti UAL (creature) | 1 · Fonti (da dove arriva) | Le animazioni CC0 sullo scheletro UAL, già in D:\NG-3D. MOV-0001 e MOV-0002; Passano su altri corpi abbinando le ossa per nome. | — | F10 (clip) | Utente: L'utente sceglie quali raccolte di movimenti entrano. | in corso | in prova sul pc2 | Ordinare la libreria 3D di NG su D |
| F7 | Vestiti e armi (creature) | 1 · Fonti (da dove arriva) | Capi e armi modulari compatibili con UAL. Prova Knight PRV-0001: corpo e vestiti con scheletri separati che ricevono le stesse clip; Codici VES-0001…0073 riservati. | — | F9 (capi + licenza) | Utente: L'utente sceglie capi e armi da portare dentro. | in corso | in prova sul pc2 | Ordinare la libreria 3D di NG su D |
| F8 | Bestie e mostri (creature) | 1 · Fonti (da dove arriva) | Per le creature non umane manca ancora la scelta della fonte. Proposta: ricetta unica per famiglia, normalizzate in Blender (misura vera, camera e luce uguali); In attesa della risposta di Nico. | — | F9 (modello + licenza) | Utente: L'utente sceglie la fonte per ogni famiglia di bestie. | da fare | proposto, in attesa di Nico | Creare una libreria 3D coerente di creature |
| F20 | Scheda della creatura (creature) | 3 · Scheda e verifiche (cosa sa fare) | Non esiste ancora: oggi le creature hanno solo un codice in D:\NG-3D. Servirebbe come la scheda del pezzo: misura vera, scheletro, vestiti ammessi, materiali vivi, stati (in piedi, a terra, morto). | F13 (creatura accolta) | F21 (scheletro); F22 (creatura verificata) | Utente + Codex: Il Codex compila dai dati dello scheletro; l'utente completa e approva. | da fare | di massima | Creare una libreria 3D coerente di creature |
| F21 | Limiti dei giunti (creature) | 3 · Scheda e verifiche (cosa sa fare) | I limiti anatomici veri sulle ossa, così nessun movimento piega un arto oltre il possibile. Card «applico i limiti?» in attesa; Profili matrioska: realistico, cartone, acrobata, spento. | F20 (scheletro) | F23 (manichino con limiti) | Utente + Codex: Il Codex applica i limiti; l'utente sceglie il profilo (realistico, cartone, acrobata, spento). | da fare | proposto, in attesa di Nico | Ordinare la libreria 3D di NG su D |
| F29 | Chi c'è e cosa fa (creature) | 5 · Progetto e arredo (cosa c'è nel luogo) | Le figure nel luogo vengono dalle recite dei PNG; la libreria dà i posti d'uso dove sedersi, lavorare, dormire. | — | F32 (chi e cosa fa) | Codex: Le figure arrivano dalle recite dei PNG. | da fare | di massima | Flusso 3D (questo cantiere) |
| F32 | Fotogrammi delle figure (creature) | 6 · Montaggio e cottura (Blender, camera 80°) | Ogni clip ripresa nelle direzioni con la stessa camera e luce del luogo, fondo trasparente. Pool di 35 clip in 4 direzioni già girato; Le figure si fotografano dal modello con le stesse luci della scena, senza pittura; i movimenti si spezzano in fotogrammi (niente video al Tavolo: Nico 17/12/2026, il video pesava troppo). Anche gli oggetti interattivi della libreria escono come foto, una per stato. | F23 (manichino, clip); F29 (chi e cosa fa) | F41 (fotogrammi) | Codex: Il Codex riprende ogni clip in tutte le direzioni. | in corso | in prova sul pc2 | Creare una libreria 3D coerente di creature |
| F36 | Figurina dipinta (creature) | 7 · Pittura e veli (lo stile) | La stessa pittura dello sfondo sulle figure, così non sembrano incollate. Ombra stirata calcolata al Tavolo. | F32 (fotogrammi) | F41 (figurine) | Codex: La stessa pittura dello sfondo, da sola. | tolto | tolto da Nico il 17/12/2026: figure fotografate dal modello | Creare una libreria 3D coerente di creature |
| F41 | Figure in movimento (creature) | 8 · Uso (nel programma) | Le figure si muovono fra gli ostacoli, si siedono sui posti d'uso e passano dietro le cose giuste. Nella demo: A* sugli ostacoli e occlusione per pezzo. | F32 (fotogrammi) | F40 (figure) | Codex: Le figure si muovono e si siedono da sole; il master le prende quando vuole. | da fare | di massima | Progettare le BM costruite in 3D |

## Con chi scambia

| Passo | Dove sta |
|---|---|
| F9 · 1 · Fonte e licenza (comune) | core (librerie) |
| F10 · 2 · Analisi tecnica 3D (comune) | distretto (comune) |
| F13 · 5 · Revisione sui dubbi (comune) | core (librerie) |
| F22 · Anagrafe comune (comune) | core (librerie) |
| F23 · Magazzino D:\NG-3D (comune) | distretto (comune) |
| F40 · Tavolo (comune) | distretto (comune) |
