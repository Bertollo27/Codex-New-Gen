# Flusso del cantiere Oggetti (distretto Mondo 3D)

Sagome nostre, catalogo delle misure, modelli dei kit CC0 e scheda del pezzo con varianti e strato. Assorbe «Pezzi e
trame» del censimento: posti d'uso ed «effetto agganciato» passano alla scheda del pezzo.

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
  subgraph C["Cantiere Oggetti"]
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
  subgraph X["Fuori dal cantiere (altri cantieri, distretto, core)"]
    F9["F9 · 1 · Fonte e licenza"]:::codex
    F10["F10 · 2 · Analisi tecnica 3D"]:::codex
    F13(["F13 · 5 · Revisione sui dubbi"]):::utente
    F22["F22 · Anagrafe comune"]:::codex
  end
  F2 -- "sagoma .py" --> F10
  F3 -- "misure in metri" --> F14
  F4 -- "modello + licenza" --> F9
  F2 -- "nostra, CC0" --> F9
  F9 -- "asset con credito" --> F10
  F13 -- "pezzo approvato" --> F42
  F42 -- "parti con codice e campi" --> F14
  F14 -- "pezzo" --> F15
  F14 -- "tipo" --> F16
  F14 -- "combinazioni" --> F18
  F18 -- "pezzo verificato" --> F22
  F15 -- "varianti" --> F22
  F16 -- "strato" --> F22
  F22 -- "cosa manca" --> F25
  F25 -- "sagome da fare" --> F2
  classDef utente fill:#e2a72e,stroke:#e2a72e,color:#1b1508
  classDef insieme fill:#e2a72e,stroke:#111,stroke-width:3px,color:#1b1508
  classDef codex fill:#111,stroke:#111,color:#fff
  classDef ia fill:#c8371e,stroke:#c8371e,color:#fff
```

## Passi

| Codice | Passo | Tappa | Cosa fa | Riceve | Passa a | Chi opera | Stato | Dove | Thread |
|---|---|---|---|---|---|---|---|---|---|
| F2 | Sagome nostre (ambienti) | 1 · Fonti (da dove arriva) | Oggetti semplici costruiti da noi con varianti di forma, misura e parti. 7 sagome, da 12 a 138 combinazioni valide; Codici sg- e sf-, ricette in blender/oggetti; Prossimo lotto proposto: armadio, scaffale, baule, madia, bancone, camino. | F25 (sagome da fare) | F10 (sagoma .py); F9 (nostra, CC0) | Codex: Il Codex calcola tutte le combinazioni valide di forma, misura e parti. | fatto | nel modulo | Completare la libreria dei materiali 3D |
| F3 | Catalogo delle misure (ambienti) | 1 · Fonti (da dove arriva) | Le misure vere di ogni tipo di oggetto, riprese dal Codex di prima. Solo numeri, nessun disegno. Una voce diventa «verificata» quando ha la sagoma o il modello; 77 voci ancora senza modello. | — | F14 (misure in metri) | Utente: Le misure le scrive e le corregge l'utente; il Codex le usa e basta. | fatto | nel modulo | Completare la libreria dei materiali 3D |
| F4 | Kit CC0 esterni (ambienti) | 1 · Fonti (da dove arriva) | Modelli ben fatti presi dalla Libreria 3D disordinata su D:. Entrano solo come forma: ruoli e materiali li mettiamo noi. MegaKit Medieval Village: 111 entrano, 34 tetti da sistemare, 31 fuori; Kenney Castle e KayKit Dungeon fuori (colori in un atlante unico, misure non in metri); Licenze Smith, Tools e RPG ancora da controllare. | — | F9 (modello + licenza) | Utente: L'utente sceglie i pacchetti, li scarica e decide cosa entra. | in corso | in prova sul pc2 | Completare la libreria dei materiali 3D |
| F42 | Scomposizione in parti (ambienti) | 3 · Scheda e verifiche (cosa sa fare) | Passo obbligatorio (Nico 16/12/2026): quando un asset è approvato e passa alla fase successiva, il Codex lo divide in parti separate e su ognuna scrive ruolo, materiale di base, tinta, valori ammessi per gli assi (materiale, tinta, stato) e codice fisso, nella scheda del pezzo e negli extra del glTF. Così da un solo modello nascono molte varianti con materiali e colori diversi per parte. Estende a tutti i pezzi i ruoli per parte delle sagome. Nelle demo non si fa, per restare veloci. Prova visiva: Banco Sculta, pannello «Parti e varianti» (https://claude.ai/artifact/FQFzZE3axZRqiqcK3nXK1h). | F13 (pezzo approvato) | F14 (parti con codice e campi) | Codex: Il Codex divide e compila da solo durante la generazione; i dubbi tornano alla revisione. | da fare | approvato | Completare la libreria dei materiali 3D (prova: Provare Sculta per i pezzi 3D) |
| F14 | Scheda del pezzo (ambienti) | 3 · Scheda e verifiche (cosa sa fare) | Il cuore della libreria: cosa è il pezzo e come può cambiare. Ruoli per parte con il loro materiale, dalle parti di F42 (scala in pietra + corrimano in legno); Dove: ceto, ordine, condizione; esclusioni; Stati: integro, sbilenco, rovesciato; Posti d'uso e ostacoli per le figure. | F3 (misure in metri); F42 (parti con codice e campi) | F15 (pezzo); F16 (tipo); F18 (combinazioni) | Utente + Codex: Il Codex compila la scheda dai dati dell'accoglienza; l'utente corregge ruoli, dove ed esclusioni. | fatto | nel modulo | Completare la libreria dei materiali 3D |
| F15 | Varianti di stagione (ambienti) | 3 · Scheda e verifiche (cosa sa fare) | Ogni pezzo ha le sue varianti; il motore del tempo dice la stagione e il pezzo cambia variante. Il master può forzarla; Alberi con l'asse «stagione» del fogliame, proposto. | F14 (pezzo) | F22 (varianti) | Codex: Il Codex prepara le varianti; l'utente può forzarne una. | da fare | approvato | Completare la libreria dei materiali 3D |
| F16 | Strato: sfondo o entità (ambienti) | 3 · Scheda e verifiche (cosa sa fare) | Cosa resta cotto nello sfondo e cosa diventa una figura slegata (porta, cassa, sedia). Default dal tipo, ritoccabile sulla forma. | F14 (tipo) | F22 (strato) | Utente + Codex: Il default viene dal tipo; l'utente lo cambia sulla singola forma. | da fare | proposto, in attesa di Nico | Completare la libreria dei materiali 3D |
| F18 | Prove automatiche (ambienti) | 3 · Scheda e verifiche (cosa sa fare) | La libreria si controlla da sola: accoppiate senza senso escluse, ogni uso coperto da almeno una superficie. Taglio dei muri a 2,2 m con i capi chiusi; Copertura per uso nel core (materiale.copertura). | F14 (combinazioni) | F22 (pezzo verificato) | Codex: Le prove girano da sole e segnalano i buchi. | fatto | nel core | Completare la libreria dei materiali 3D |
| F25 | Censimento dei buchi (comune) | 4 · Libreria (anagrafe e magazzino) | Quello che il catalogo chiede e la libreria non ha diventa il lavoro dopo. 77 voci senza modello → sagome nuove. | F22 (cosa manca) | F2 (sagome da fare) | Codex: Il Codex confronta catalogo e libreria e scrive cosa manca. | da fare | approvato | Completare la libreria dei materiali 3D |

## Con chi scambia

| Passo | Dove sta |
|---|---|
| F9 · 1 · Fonte e licenza (comune) | core (librerie) |
| F10 · 2 · Analisi tecnica 3D (comune) | distretto (comune) |
| F13 · 5 · Revisione sui dubbi (comune) | core (librerie) |
| F22 · Anagrafe comune (comune) | core (librerie) |
