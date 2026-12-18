# Specifica: Pezzi 3D, libreria con revisione a voto ed editor del pezzo

**Data**: 18/12/2026 · **Origine**: richiesta di Nico del 17/12 (thread «Progettare editor e revisione della libreria
3D in NG»), demo https://claude.ai/artifact/GdeE63hfJvj5jba3t3Le3Y approvata il 18/12 alle 04:48 («ok perfetto questo
lo puoi passare alla fase successiva»). Distretto Mondo 3D, cantiere oggetti (F13 revisione, F14 editor, F42 parti).

## Cosa fa

Pagina «Pezzi» (Officina › Mondo 3D › Pezzi) con due schermi.

**Libreria e revisione**
- **RF-1** Navigatore a matrioska (gruppo › famiglia › pezzo) con quante varianti aspettano il voto; riga «Sei qui»
  con la strada cliccabile fino alla variante.
- **RF-2** Filtri che si sommano: tag (anche più di uno), esito del voto (tutte, da votare, vanno bene, da rifare, da
  togliere), ricerca per nome.
- **RF-3** Tre presentazioni delle varianti: mazzi a ventaglio per pezzo; griglia per due assi scelti (materiale,
  forma, condizione, ceto) con le combinazioni che mancano (si chiedono all'IA) e quelle escluse dalle regole del pezzo;
  striscia per votare da tastiera (1-9, 0 = 10).
- **RF-4** Voto da 1 a 10 a fasce (Nico 17/12): 1-3 si toglie, 4-6 si tiene ma va rifatto, 7-9 va bene, 10 va bene
  ed è un esempio del gusto. Il voto si toglie e si annulla.
- **RF-5** Nota facoltativa col segno (＋ mi piace / － non mi piace), ancorabile a un punto del modello (puntina
  numerata, con la parte toccata).
- **RF-6** Tag modificabili a mano solo dalla lista chiusa; quelli dell'IA mostrano la sua sicurezza e, toccati,
  diventano «a mano» (esempi per l'IA).
- **RF-7** Esiti: da rifare in ordine di priorità (voto basso, quanto è usata, note negative), da togliere (scarti
  permanenti, con Annulla), gusti imparati (media dei voti per materiale, forma, condizione, ceto; cosa piace e cosa no).

**Editor del pezzo**
- **RF-8** Filo rosso con le fasi del pezzo e il minimo per mandarlo in revisione; Annulla, Salva versione, versioni,
  Manda in revisione.
- **RF-9** Strumenti: quello acceso dice per iscritto cosa fa e dà i consigli. Gruppi Guardare, Scegliere (parte, nota
  in un punto), Modificare (misura, pennello, piastra), Tocchi correttivi, Portare fuori (foto dal modello, Apri in
  Blender/ArmorPaint).
- **RF-10** Tocchi correttivi (Nico 17/12, metodo PixelAll 07-08): filo di luce, ingrossa parte, venatura mossa (solo
  legno), scheggia, ombra di contatto; grado 0-1 su una zona (parte), salvati col pezzo e riapplicati a ogni
  ridipintura. Regole del modello: smussi veri (il tocco li fa risaltare), pezzi complessi legati, niente parti sospese.
- **RF-11** Vista con le camere del livello (Luogo 90°, Zona 80°, libera), la parte scelta illuminata, la barra del
  lavoro dell'IA e le varianti sorelle.
- **RF-12** Pannello a cinque linguette: Parti e varianti (famiglia, finitura, trama, forma per parte; cambiando
  famiglia cambiano finitura, trama e forma con avviso; conteggio delle combinazioni e «Crea quelle che mancano»),
  Misure (metri, avviso oltre ±15% dal catalogo), Superficie (cursori e maschere), Note per l'IA (richiesta o
  promemoria, col punto), Scheda NG.

## Azioni (simulate in `client/src/simulazioni/pezzi.ts`, stessi nomi del back futuro)

`mondo3d.pezzi.albero`, `.pezzi.elenco`, `.pezzi.tag`, `.pezzi.esiti`, `.pezzi.strumenti`, `mondo3d.pezzo.leggi`,
`.pezzo.griglia`, `.pezzo.combinazione`, `mondo3d.variante.vota`, `.nota`, `.tag`, `.togli`, `.rimetti`, `.rifai`,
`mondo3d.editor.leggi`, `.parte`, `.misura`, `.superficie`, `.tocco`, `.tocco.togli`, `.nota`, `.annulla`, `.salva`,
`.revisione`, `.combinazioni`. Forme dei dati in `moduli/mondo-3d/forme/pezzi.ts` (CA11: restano nel distretto).

## Fuori (deciso nella demo)

Testo dello script Sculta, numeri tecnici del motore, menu del pezzo, scultura libera (si fa con «Apri in
Blender/ArmorPaint»). Il modello girevole: la foto è un disegno provvisorio finché non entrano il visore 3D comune e la
foto dal modello (F30). Da decidere con Nico: Piastra (proposta: dentro), motore della forma.

## Piano e compiti

1. ✓ Forme dei dati e simulazioni (passo 6), con l'unico punto di chiamata `client/src/server.ts`: se il back non ha
   l'azione risponde la simulazione; un'azione non è mai vera e simulata insieme (test).
2. ✓ Pagine `Pezzi.tsx`, `PezziRevisione.tsx`, `PezziEditor.tsx`, `DisegnoPezzo.tsx`, `pezzi.css`; pulsante «Pezzi»
   nella testata del Mondo 3D.
3. ✓ Prove: `test/pezzi-simulazione.test.ts` (fasce, filtri, priorità, tag a lista chiusa, famiglie e forme, tocchi),
   `test/front-senza-logica.test.ts` esteso alle simulazioni.
4. ○ Passo 7, dopo l'ok di Nico sulla pagina: processi veri nel back del cantiere oggetti (libreria delle sagome,
   database dei voti; il voto con la revisione F13 del core, che richiede la procedura del core), visore 3D comune al
   posto della foto, tocchi applicati dalla ricetta Blender.

## Controllo

`npm run test:3d`, `npm run typecheck`, `npm run build:3d`.
