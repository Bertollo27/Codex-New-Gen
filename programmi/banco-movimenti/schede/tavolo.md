# Scheda · Tavolo e set (0.1.0)

Richiesta di Nico del 21/12: un visualizzatore dove Claude gli mostra movimenti ed effetti, con l'impostazione
«browser» del banco di scultura (una finestra, un tavolo per scheda).

## Com'è fatto

- `<dati>/tavoli/TAV-nnnn.json` = `{ codice, nome?, cartellino?: { guarda?, domanda? }, elementi, velocita? }`;
  `<dati>/tavoli/aperti.json` ricorda le schede aperte e quella davanti.
- Un elemento: `{ codice ELM-nnnn, tipo modello|effetto, nome, file (assoluto), visibile, clip?, espressione?, nota? }`.
  Il tavolo ricorda solo dove sta il file: niente copie.
- File ammessi: `.glb .gltf .vrm` (modelli; il .vrm si legge come glb) e `.effetto.json` (effetti); massimo 300 MB.

## Nella finestra

- In alto le schede dei tavoli (Ctrl+T nuova, Ctrl+W chiude, Ctrl+Tab, doppio clic rinomina).
- Sopra la vista il **cartellino**: «Cosa guardare» e «La domanda»; ✕ lo nasconde per questa sessione.
- A destra gli elementi: mostra/nascondi, togli, animazione, espressione (fissa o «respira»), cursori dell'effetto, la
  nota di Claude per quell'elemento, cosa contiene il file (maglie, ossa, animazioni, espressioni).
- In basso: ⏮, fotogramma indietro/avanti (← →), suona/pausa (spazio), barra del tempo, velocità, «Animazione per
  tutti». Viste: fronte, lato, retro, ¾, alto. Gli elementi stanno in fila da sinistra a destra; nella vista Lato la fila va in profondità, così di lato si vedono uno accanto all'altro.

## Errori

MV-0002 tavolo · MV-0003 elemento o file · MV-0005 libreria.
