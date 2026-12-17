# Flusso del distretto Mondo 3D

Distretto del 3D di NG (CA7-CA9, Nico 16/12/2026): era il cantiere Mondo 3D, ora coordina quattro cantieri
(materiali, oggetti, creature, cottura). Questo file è l'originale del flusso comune: la filiera completa, dalle fonti
fino all'uso nel Luogo, nella Zona, nell'Atlante e al Tavolo. Pagina interattiva ricavata da qui (non lo sostituisce):
https://claude.ai/artifact/WV4ohNTDU5CLeFrLGnMzkd

Approvato in linea di massima da Nico il 16/12/2026. Passi nuovi, tolti o riordinati solo col suo sì. Ogni passo è
descritto in un posto solo: nel flusso del suo cantiere, oppure qui se è comune o del core.

**Foto dal modello (Nico 17/12/2026).** Dopo la scena dell'osteria e la mappa giocabile ricavate dal 3D («il livello
grafico è altissimo così, non servono ulteriori cotture»): niente cottura in anticipo né pittura. Si lavora
direttamente su modelli e materiali (texture generiche per materiale, specifiche per un pezzo solo quando serve);
l'editor si concentra sul creare bei pezzi, che poi si animano e si fotografano direttamente sul modello, con luci
ambientali vere nella scena. F30 diventa «Foto dal modello»; F33 e F36 sono tolti. F31 resta come «Foto in anticipo per variante» (Nico 17/12: le foto
richiedono tempo, quindi si preparano a PC libero prima della sessione).

**Tutto per foto (Nico 17/12/2026, dopo la recita in taverna: il video pesa troppo, è lento da caricare e da fare).**
Si torna a un ragionamento per foto. Fondo, tetti ed esterni delle case sono foto di ogni piano del modello SENZA gli
oggetti interattivi, con la luce statica nella foto. Gli oggetti interattivi sono foto dalla libreria, una per stato.
I movimenti si spezzano in fotogrammi. La luce che cambia al Tavolo si mima con linee di vista e zone di luce.
Pochi punti di fuoco strategici, per le scene chiave, si fotografano apposta come varianti di luce. Niente Forge e
niente altre cotture.

## Legenda: chi opera

| Chi opera | Quando | Segno |
|---|---|---|
| Utente | solo il master o il giocatore | forma tonda, ocra |
| Utente + Codex | l'utente sceglie, il Codex propone o esegue | rettangolo ocra bordato di scuro |
| Codex | automatico | rettangolo scuro |
| IA | l'IA collegata | esagono rosso mattone |

## Diagramma comune

I passi raggruppati per cantiere; le frecce fra un gruppo e l'altro sono le consegne fra cantieri, che passano dal distretto. I codici F sono unici in tutto il distretto e non cambiano se un passo passa a un altro cantiere.

```mermaid
flowchart LR
  subgraph C_materiali["Cantiere Materiali"]
    F1["F1 · Ricette dei materiali"]:::codex
    F17["F17 · Lettura del rilievo"]:::codex
    F19["F19 · Campioni a 80°"]:::insieme
  end
  subgraph C_oggetti["Cantiere Oggetti"]
    F2["F2 · Sagome nostre"]:::codex
    F3(["F3 · Catalogo delle misure"]):::utente
    F4(["F4 · Kit CC0 esterni"]):::utente
    F42["F42 · Scomposizione in parti"]:::codex
    F14["F14 · Scheda del pezzo"]:::insieme
    F15["F15 · Varianti di stagione"]:::codex
    F16["F16 · Strato: sfondo o entità"]:::insieme
    F18["F18 · Prove automatiche"]:::codex
    F25["F25 · Censimento dei buchi"]:::codex
  end
  subgraph C_creature["Cantiere Manichini e creature"]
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
  subgraph C_cottura["Cantiere Cottura e camera"]
    F26["F26 · Progetto grezzo"]:::insieme
    F27["F27 · Arredo da ricette"]:::codex
    F28["F28 · Variante del luogo"]:::codex
    F30["F30 · Foto dal modello"]:::codex
    F31["F31 · Foto in anticipo per variante"]:::codex
    F43["F43 · Compressione e livelli di dettaglio"]:::codex
    F44["F44 · Mappa dei passaggi"]:::codex
    F34["F34 · Aiuti del rilievo"]:::insieme
  end
  subgraph D["Distretto (comune)"]
    F10["F10 · 2 · Analisi tecnica 3D"]:::codex
    F23["F23 · Magazzino D:\NG-3D"]:::codex
    F35["F35 · Veli del momento"]:::codex
    F37["F37 · Luogo (BM)"]:::codex
    F38["F38 · Zona"]:::codex
    F39["F39 · Atlante"]:::codex
    F40["F40 · Tavolo"]:::insieme
  end
  subgraph K["Core (librerie)"]
    F9["F9 · 1 · Fonte e licenza"]:::codex
    F11{{"F11 · 3 · Tag da lista chiusa"}}:::ia
    F12["F12 · 4 · Nome e codice fisso"]:::codex
    F13(["F13 · 5 · Revisione sui dubbi"]):::utente
    F22["F22 · Anagrafe comune"]:::codex
    F24["F24 · Pacchetti per tag"]:::insieme
  end
  F1 -- "ricetta + campioni" --> F10
  F2 -- "sagoma .py" --> F10
  F3 -- "misure in metri" --> F14
  F4 -- "modello + licenza" --> F9
  F2 -- "nostra, CC0" --> F9
  F5 -- "scheletro e pezzi" --> F10
  F6 -- "clip" --> F10
  F7 -- "capi + licenza" --> F9
  F8 -- "modello + licenza" --> F9
  F9 -- "asset con credito" --> F10
  F10 -- "dati tecnici" --> F11
  F11 -- "tag scelti" --> F12
  F12 -- "codice fisso" --> F13
  F13 -- "pezzo approvato" --> F42
  F42 -- "parti con codice e campi" --> F14
  F13 -- "creatura accolta" --> F20
  F14 -- "pezzo" --> F15
  F14 -- "tipo" --> F16
  F14 -- "combinazioni" --> F18
  F17 -- "materiale" --> F19
  F18 -- "pezzo verificato" --> F22
  F19 -- "campioni giudicati" --> F22
  F15 -- "varianti" --> F22
  F16 -- "strato" --> F22
  F20 -- "scheletro" --> F21
  F20 -- "creatura verificata" --> F22
  F21 -- "manichino con limiti" --> F23
  F22 -- "tag" --> F24
  F22 -- "cosa manca" --> F25
  F25 -- "sagome da fare" --> F2
  F22 -- "pool per tag" --> F27
  F23 -- "file .blend/.glb" --> F30
  F23 -- "manichino, clip" --> F32
  F26 -- "luogo e proprietà" --> F27
  F27 -- "pezzi scelti" --> F28
  F28 -- "variante attiva" --> F30
  F26 -- "progetto" --> F30
  F29 -- "chi e cosa fa" --> F32
  F30 -- "scena glTF" --> F43
  F43 -- "scena leggera a livelli" --> F37
  F43 -- "scena leggera a livelli" --> F38
  F30 -- "scena e ostacoli" --> F44
  F44 -- "strade e ostacoli" --> F41
  F30 -- "foto + maschere" --> F37
  F30 -- "foto" --> F34
  F32 -- "fotogrammi" --> F41
  F34 -- "rilievo leggibile" --> F37
  F30 -- "foto" --> F31
  F31 -- "foto per variante" --> F37
  F31 -- "foto a piastrelle" --> F38
  F38 -- "tasselli" --> F39
  F37 -- "sfondo + profondità" --> F40
  F35 -- "veli" --> F40
  F41 -- "figure" --> F40
  classDef utente fill:#e2a72e,stroke:#e2a72e,color:#1b1508
  classDef insieme fill:#e2a72e,stroke:#111,stroke-width:3px,color:#1b1508
  classDef codex fill:#111,stroke:#111,color:#fff
  classDef ia fill:#c8371e,stroke:#c8371e,color:#fff
```

## Dove sta ogni passo

| Codice | Passo | Dove sta |
|---|---|---|
| F1 | Ricette dei materiali (ambienti) | cantiere `materiali` (`cantieri/materiali/progetto/flusso.md`) |
| F2 | Sagome nostre (ambienti) | cantiere `oggetti` (`cantieri/oggetti/progetto/flusso.md`) |
| F3 | Catalogo delle misure (ambienti) | cantiere `oggetti` (`cantieri/oggetti/progetto/flusso.md`) |
| F4 | Kit CC0 esterni (ambienti) | cantiere `oggetti` (`cantieri/oggetti/progetto/flusso.md`) |
| F5 | Manichino UAL (creature) | cantiere `creature` (`cantieri/creature/progetto/flusso.md`) |
| F6 | Movimenti UAL (creature) | cantiere `creature` (`cantieri/creature/progetto/flusso.md`) |
| F7 | Vestiti e armi (creature) | cantiere `creature` (`cantieri/creature/progetto/flusso.md`) |
| F8 | Bestie e mostri (creature) | cantiere `creature` (`cantieri/creature/progetto/flusso.md`) |
| F9 | 1 · Fonte e licenza (comune) | qui sotto (passo del core) |
| F10 | 2 · Analisi tecnica 3D (comune) | qui sotto |
| F11 | 3 · Tag da lista chiusa (comune) | qui sotto (passo del core) |
| F12 | 4 · Nome e codice fisso (comune) | qui sotto (passo del core) |
| F13 | 5 · Revisione sui dubbi (comune) | qui sotto (passo del core) |
| F42 | Scomposizione in parti (ambienti) | cantiere `oggetti` (`cantieri/oggetti/progetto/flusso.md`) |
| F14 | Scheda del pezzo (ambienti) | cantiere `oggetti` (`cantieri/oggetti/progetto/flusso.md`) |
| F15 | Varianti di stagione (ambienti) | cantiere `oggetti` (`cantieri/oggetti/progetto/flusso.md`) |
| F16 | Strato: sfondo o entità (ambienti) | cantiere `oggetti` (`cantieri/oggetti/progetto/flusso.md`) |
| F17 | Lettura del rilievo (ambienti) | cantiere `materiali` (`cantieri/materiali/progetto/flusso.md`) |
| F18 | Prove automatiche (ambienti) | cantiere `oggetti` (`cantieri/oggetti/progetto/flusso.md`) |
| F19 | Campioni a 80° (ambienti) | cantiere `materiali` (`cantieri/materiali/progetto/flusso.md`) |
| F20 | Scheda della creatura (creature) | cantiere `creature` (`cantieri/creature/progetto/flusso.md`) |
| F21 | Limiti dei giunti (creature) | cantiere `creature` (`cantieri/creature/progetto/flusso.md`) |
| F22 | Anagrafe comune (comune) | qui sotto (passo del core) |
| F23 | Magazzino D:\NG-3D (comune) | qui sotto |
| F24 | Pacchetti per tag (comune) | qui sotto (passo del core) |
| F25 | Censimento dei buchi (comune) | cantiere `oggetti` (`cantieri/oggetti/progetto/flusso.md`) |
| F26 | Progetto grezzo (ambienti) | cantiere `cottura` (`cantieri/cottura/progetto/flusso.md`) |
| F27 | Arredo da ricette (ambienti) | cantiere `cottura` (`cantieri/cottura/progetto/flusso.md`) |
| F28 | Variante del luogo (ambienti) | cantiere `cottura` (`cantieri/cottura/progetto/flusso.md`) |
| F29 | Chi c'è e cosa fa (creature) | cantiere `creature` (`cantieri/creature/progetto/flusso.md`) |
| F30 | Foto dal modello (ambienti) | cantiere `cottura` (`cantieri/cottura/progetto/flusso.md`) |
| F31 | Foto in anticipo per variante (ambienti) | cantiere `cottura` (`cantieri/cottura/progetto/flusso.md`) |
| F32 | Fotogrammi delle figure (creature) | cantiere `creature` (`cantieri/creature/progetto/flusso.md`) |
| F33 | Pittura dello sfondo (ambienti) | tolto (Nico 17/12/2026: foto dal modello, niente cottura né pittura) |
| F34 | Aiuti del rilievo (ambienti) | cantiere `cottura` (`cantieri/cottura/progetto/flusso.md`) |
| F35 | Veli del momento (comune) | qui sotto |
| F36 | Figurina dipinta (creature) | tolto (Nico 17/12/2026: foto dal modello, niente cottura né pittura) |
| F37 | Luogo (BM) (ambienti) | qui sotto |
| F38 | Zona (ambienti) | qui sotto |
| F39 | Atlante (ambienti) | qui sotto |
| F40 | Tavolo (comune) | qui sotto |
| F43 | Compressione e livelli di dettaglio (ambienti) | cantiere `cottura` (`cantieri/cottura/progetto/flusso.md`) |
| F44 | Mappa dei passaggi (comune) | cantiere `cottura` (`cantieri/cottura/progetto/flusso.md`) |
| F41 | Figure in movimento (creature) | cantiere `creature` (`cantieri/creature/progetto/flusso.md`) |

## Passi comuni del distretto

Servono a più cantieri (analisi tecnica dei modelli, magazzino D:\NG-3D) oppure sono le consegne del distretto agli
altri: Luogo, Zona e Atlante li usa il distretto Mappe, il Tavolo il core. Stato «Dove» e «Thread» come nei cantieri.

| Codice | Passo | Tappa | Cosa fa | Riceve | Passa a | Chi opera | Stato | Dove | Thread |
|---|---|---|---|---|---|---|---|---|---|
| F10 | 2 · Analisi tecnica 3D (comune) | 2 · Accoglienza (5 passi RV8) | L'unico passo che cambia per tipo di asset. Per il 3D controlla misure vere, una parte per slot di materiale, mesh chiuse; per le creature ossa e scala. Il passo del kit (2 m) contro la casella (1,5 m); Colori in un atlante unico = fuori. | F1 (ricetta + campioni); F2 (sagoma .py); F5 (scheletro e pezzi); F6 (clip); F9 (asset con credito) | F11 (dati tecnici) | Codex: Il Codex misura il modello e lo scarta o lo accetta con regole fisse. | in corso | in prova sul pc2 | Completare la libreria dei materiali 3D |
| F23 | Magazzino D:\NG-3D (comune) | 4 · Libreria (anagrafe e magazzino) | Programmi, manichini, movimenti e vestiti davvero usati, ognuno in un posto solo. Codici suoi: PRG, MAN, MOV, VES…; Entra solo ciò che Nico chiede o che si usa davvero; Vedi domanda 1: due indici. | F21 (manichino con limiti) | F30 (file .blend/.glb); F32 (manichino, clip) | Codex: Il Codex copia e cataloga i file usati davvero. | in corso | in prova sul pc2 | Ordinare la libreria 3D di NG su D |
| F35 | Veli del momento (comune) | 7 · Pittura e veli (lo stile) | Non si cuociono: sono veli leggeri messi al Tavolo sopra lo sfondo. L'ora è solo un velo di colore (Nico 04/12). La luce che cambia al Tavolo (torce, porte aperte, fuochi accesi) non si rifotografa: si mima come linea di vista e zona di luce dalle maschere della foto (Nico 17/12/2026). | — | F40 (veli) | Codex: Ora, meteo e luce arrivano dai motori; il master li cambia dal pannello Situazione. | da fare | approvato | Progettare le BM costruite in 3D |
| F37 | Luogo (BM) (ambienti) | 8 · Uso (nel programma) | La mappa dove si gioca: foto dal modello, tetto da togliere, entità sopra. | F30 (foto + maschere); F34 (rilievo leggibile); F43 (scena leggera a livelli) | F40 (sfondo + profondità) | Codex: Il Codex compone il Luogo dalle foto del modello. | da fare | di massima | Progettare le BM costruite in 3D |
| F38 | Zona (ambienti) | 8 · Uso (nel programma) | Più luoghi insieme, fotografati a piastrelle con meno pixel per metro. | F31 (foto a piastrelle) | F39 (tasselli) | Codex: Il Codex compone la Zona a piastrelle. | da fare | di massima | Progettare le BM costruite in 3D |
| F39 | Atlante (ambienti) | 8 · Uso (nel programma) | Il mondo intero non si cuoce: si materializza a tasselli dove si gioca. | F38 (tasselli) | — | Codex: Il Codex materializza i tasselli dove si gioca. | da fare | di massima | Flusso 3D (questo cantiere) |
| F40 | Tavolo (comune) | 8 · Uso (nel programma) | Tutto insieme, veloce, col master che può ritoccare qualunque cosa: veloce per un momento, o permanente. Occlusione con la profondità, buco nel tetto; Cambio stagione = cambio variante, senza ricuocere. | F37 (sfondo + profondità); F35 (veli); F41 (figure) | — | Utente + Codex: Il Codex tiene tutto in movimento; il master vede e può tutto, veloce o permanente. | da fare | di massima | Progettare le BM costruite in 3D |

## Passi del core

Stanno nel core (librerie, accoglienza, anagrafe): il distretto li usa e non li cambia; si cambiano solo con la procedura di `docs/core.md`.

| Codice | Passo | Tappa | Cosa fa | Riceve | Passa a | Chi opera | Stato | Dove | Thread |
|---|---|---|---|---|---|---|---|---|---|
| F9 | 1 · Fonte e licenza (comune) | 2 · Accoglienza (5 passi RV8) | Si legge da dove arriva, la licenza e chi va citato. Solo CC0, pubblico dominio e CC BY. I dati della fonte si traducono col dizionario dei sinonimi. | F4 (modello + licenza); F2 (nostra, CC0); F7 (capi + licenza); F8 (modello + licenza) | F10 (asset con credito) | Codex: Il Codex legge licenza e autori e traduce i dati della fonte coi sinonimi. | da fare | approvato | Costruire cassaforte e centralino (librerie del core) |
| F11 | 3 · Tag da lista chiusa (comune) | 2 · Accoglienza (5 passi RV8) | L'IA sceglie solo fra parole già esistenti del vocabolario unico e dice quanto è sicura. Vocabolario a faccette proposto, in attesa. | F10 (dati tecnici) | F12 (tag scelti) | IA: L'IA sceglie i tag solo dalla lista chiusa e dice quanto è sicura. | da fare | approvato | Costruire cassaforte e centralino (librerie del core) |
| F12 | 4 · Nome e codice fisso (comune) | 2 · Accoglienza (5 passi RV8) | Il codice si compone senza IA e non cambia se l'asset si rinomina o si sposta. Prefissi in condiviso/prefissi.json; Cartella ricavata dal nome dell'export. | F11 (tag scelti) | F13 (codice fisso) | Codex: Il codice si compone senza IA, sempre uguale. | fatto | nel core | Costruire cassaforte e centralino (librerie del core) |
| F13 | 5 · Revisione sui dubbi (comune) | 2 · Accoglienza (5 passi RV8) | Nico guarda solo quello su cui l'automatico non è sicuro; ogni correzione diventa un esempio. Pagine con miniature e scelte nel db (MegaKit, modelli 3D). | F12 (codice fisso) | F42 (pezzo approvato); F20 (creatura accolta) | Utente: L'utente guarda solo i dubbi; ogni correzione diventa un esempio. | da fare | approvato | Completare la libreria dei materiali 3D |
| F22 | Anagrafe comune (comune) | 4 · Libreria (anagrafe e magazzino) | L'elenco unico di ciò che sta nella libreria, fuori da tutte le campagne, coi crediti e le revisioni. Ogni campagna la accende coi tag; Indice in memoria per processo (limite noto). | F18 (pezzo verificato); F19 (campioni giudicati); F15 (varianti); F16 (strato); F20 (creatura verificata) | F24 (tag); F25 (cosa manca); F27 (pool per tag) | Codex: L'anagrafe si aggiorna da sola a ogni asset accolto. | fatto | nel core | Costruire cassaforte e centralino (librerie del core) |
| F24 | Pacchetti per tag (comune) | 4 · Libreria (anagrafe e magazzino) | Un pacchetto è un filtro salvato sui tag, più le eccezioni a mano. Stile del mondo e stile della resa come tag. | F22 (tag) | — | Utente + Codex: L'utente salva un filtro sui tag e aggiunge le eccezioni a mano. | da fare | proposto, in attesa di Nico | Costruire cassaforte e centralino (librerie del core) |

## Cosa la libreria deve garantire

| Garanzia | Perché | La mettono | La usano |
|---|---|---|---|
| Misure vere in metri | Tutto si monta senza riscalare. | F3, F10, F14 | F30, F37, F41 |
| Ruoli per parte col materiale | Ogni parte si veste da sola. | F2, F4, F42, F14 | F27, F30 |
| Codice fisso e tag a liste chiuse | Chiamate dirette, niente ricerche. | F11, F12, F42, F22 | F27, F24 |
| Dove ed esclusioni | Ceto, ordine, condizione: niente pezzi fuori posto. | F14, F18 | F27, F28 |
| Stati delle entità | Integro, sbilenco, rovesciato. | F14 | F40, F41 |
| Varianti di stagione e condizione | Il luogo cambia col tempo. | F15 | F28, F31, F40 |
| Strato: sfondo o entità | Cosa si muove resta slegato. | F16 | F30, F40 |
| Leggibile a 80° | Rilievo e salti netti dall'alto. | F17, F19 | F30, F34 |
| Tempo della foto noto | Per decidere cosa fotografare prima. | F30, F43 | F31, F38 |
| Licenza e credito | Vendibile, con i crediti giusti. | F9, F22 | F24 |
| Posti d'uso e ostacoli | Dove ci si siede e dove non si passa. | F14 | F29, F44, F41 |
| Ossa e scala comuni | Ogni corpo, vestito e clip si incastra. | F5, F6, F20, F21 | F32, F41 |

Se un passo che usa una garanzia non ha chi la mette, è un buco da chiudere prima del collegamento.
