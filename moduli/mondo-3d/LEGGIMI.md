# Modulo Mondo 3D

Il metodo 3D di NG, prodotto a gradi (Nico 15/12/2026, studio di fattibilità
https://claude.ai/artifact/L63Gv67qwZ29srJphJjEbk). Un **progetto grezzo** fatto di forme base in scala vera, senza
texture né animazioni; su ogni forma sono scritte le sue **proprietà** (tipo, materiale, tinta, stato, uso,
animazione, suono, dettaglio). Dal progetto grezzo la cottura ricava, per livelli, tutto il dettaglio: modelli della
libreria, materiali, luce, pittura, maschere, figure animate.

## Dove vive e perché

Modulo separato, fuori dal core (scelta di Nico, 15/12/2026): ha il suo server (porta **4510**), le sue azioni
`mondo3d.*`, la sua pagina e le sue prove. Le regole sono quelle di NG: le logiche stanno nel back
(`server/`), le pagine (`client/src/`) mostrano e mandano azioni. Quando Nico lo approva entra nel core con la
procedura di `docs/core.md` (le azioni passano in `server/azioni/`, i tipi in `condiviso/`).

## Gradi

1. **Progetto grezzo con proprietà** (fatto): vocabolario delle proprietà con codici fissi `pv-XXXX`, progetti
   `p3-XXXX` con forme `fo-XXXX` (blocco, cilindro, piano, sfera, cono), Annulla fino a 50 passi, file glTF con le
   proprietà negli «extras» di ogni forma (Blender le importa come proprietà dell'oggetto). Pagina: visore 3D,
   gesti Sposta/Gira/Misura, pannello delle proprietà anche su più forme insieme.
2. Cottura con Blender (D:\NG-3D): forme sostituite dai modelli di libreria, materiali, luce, pittura e maschere,
   riprendendo `scena.py` e `pittura.py` della demo dell'osteria.
3. Tavolo ibrido, 4. Zona, 5. Atlante (vedi lo studio).

## Come si usa

- Avvio: `npm run start:3d` dalla radice (lo fa anche «Avvia Codex New Gen.bat»), poi http://127.0.0.1:4510
- Pagina: `npm run build:3d` (compresa in `npm run build`).
- Prove: `npm run test:3d`.
- Dati: `dati/mondo-3d/` (vocabolario.json, camera.json, programmi.json, cotture/p3-XXXX/, progetti/p3-XXXX.json e la loro storia).

Assi come in Blender e sull'Atlante: x est, y nord, z alto; misure in metri, rotazioni in gradi (prima x, poi y,
poi z). Tasti: W Sposta, E Gira, R Misura, F Inquadra, Canc Togli, Ctrl+Z Annulla, Maiusc+D Duplica, C Vista libera/Camera,
Maiusc+tocco per scegliere più forme.

## Camera di ogni livello (Nico 15/12/2026)

Ogni livello ha la sua camera di cottura: sempre ortografica, rivolta a nord (sta a sud), con un'inclinazione sul
terreno in gradi (90 = dall'alto). Base: Atlante 70°, Zona 80°, Luogo 90°; si cambia da 30 a 90 a passi di 5.
Pulsante «Camera» in alto: per ogni livello il cursore e «Prova», che apre (la prima volta crea) l'ambiente d'esempio
del livello (osteria, villaggio, regione) e lo guarda con quella camera. «Vista: Camera» mostra qualunque progetto
come verrà cotto; «Libera» torna a girare a piacere. Quando gli angoli convincono, «Fissa per la campagna»: da lì la
cottura (grado 2) usa quelli e il cursore si blocca. «Sblocca» resta possibile, ma un cambio dopo vuol dire ricuocere
tutto quello già cotto a quel livello (luoghi, figure, manichini). Azioni `mondo3d.camera.*`, file `camera.json`;
quando il modulo entra nel core passa nelle regole della campagna.

## Cottura con Blender (grado 2)

Pulsante «Cottura»: il back lancia Blender (`blender -b --factory-startup -P blender/cuoci.py -- lavoro.json`) sul
progetto aperto, con la camera del suo livello, e risponde subito; la pagina rilegge lo stato finché non finisce.
Blender si trova da `NG_BLENDER` o dal percorso che il master scrive nel pannello (`programmi.json`); regge 4.5 LTS
e 5.x, e usa la scheda video se Cycles la trova (OptiX, CUDA, HIP…), se no il processore.

Escono, in `cotture/p3-XXXX/ultima/` (la nuova cuoce in `nuova/` e prende il posto solo se riesce):
- `colore.png`: le forme con i colori del grezzo, sole da sud-ovest alto 50°, fondo trasparente;
- `tetto.png`: lo strato delle forme con tipo «tetto» (codice fisso della base), da sovrapporre o togliere;
- `forme.png`: maschera a 16 bit, id della forma (legenda in `dati.json`), 0 = vuoto;
- `profondita.png`: maschera a 16 bit, profondità lungo lo sguardo: `da + (valore − 1) · passo` metri, 0 = vuoto;
- `dati.json`: camera (vettori destra, su, avanti), pixel per metro, formule di proiezione, legenda, tempi.

Pixel per metro: 100 (150 px per casella da 1,5 m), ridotti se il lato supera 4096 px (Zona e Atlante). Le formule
sono le stesse della demo delle BM costruite in 3D: avanti = (0, cos e, −sin e), su = (0, sin e, cos e).
Tempi nel cloud (4 nuclei, 48 campioni): osteria 1200×900 in 19 s, villaggio 4096² in 4,5 min, regione in 2,3 min.
Non ancora: pittura (pennellata, inchiostro, carta), muri tagliati a 2,2 m, materiali veri al posto dei colori.
Manifesto di Blender: `installazione/SIS-0005.json` del modulo; passa in `installazione/` di NG quando il modulo
entra nel core, e il lancio passa dal centralino.
