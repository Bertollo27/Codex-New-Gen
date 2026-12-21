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

## Scheletro e momenti chiave (0.2.0, Nico 21/12)

- **Scheletro** (pulsante in alto o S): pallini sui punti principali (testa, collo, petto, bacino, spalle, gomiti,
  polsi, anche, ginocchia, caviglie) e segmenti fra un punto e il suo padre, sempre sopra il modello. Il riconoscimento
  è per nome dell'osso (MakeHuman, Mixamo, VRM, Blender .L/.R; three toglie i punti dai nomi: «upperarm01L»).
- **Momenti chiave** sopra la barra del tempo, calcolati campionando la clip a 30 al secondo: appoggio (verde) e stacco
  (arancio) di ogni piede (vicino al punto più basso entro il 2,5% dell'altezza e più lento del 25% dell'altezza al
  secondo), pose estreme (viola: minimi della velocità di tutti i punti, sotto il 45% della media, ad almeno 0,2 s).
  Clic su un segno = ci si va in pausa; [ e ] = momento prima e dopo.

## Errori

MV-0002 tavolo · MV-0003 elemento o file · MV-0005 libreria.

## Mocap .bvh (0.3.0)

Un `.bvh` (solo ossa e movimento, come le registrazioni CMU) entra sul tavolo come modello: niente pelle, quindi lo
scheletro e i punti principali si vedono sempre, anche con «Scheletro» spento. Si porta a 1,75 m d'altezza (i file
mocap sono in centimetri o pollici) e la sua clip parte da sola.
