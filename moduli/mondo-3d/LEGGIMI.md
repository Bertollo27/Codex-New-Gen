# Modulo Mondo 3D

Il metodo 3D di NG, prodotto a gradi (Nico 15/12/2026, studio di fattibilità
https://claude.ai/artifact/L63Gv67qwZ29srJphJjEbk). Un **progetto grezzo** fatto di forme base in scala vera, senza
texture né animazioni; su ogni forma sono scritte le sue **proprietà** (tipo, materiale, tinta, ordine, condizione,
ceto, uso, animazione, suono, dettaglio). Dal progetto grezzo la cottura ricava, per livelli, tutto il dettaglio: modelli della
libreria, materiali, luce, pittura, maschere, figure animate.

## Distretto, cantieri e progetto

Il Mondo 3D è il distretto del 3D di NG (Nico 16/12/2026, CA7-CA9, `docs/cantieri.md`): ramo `distretto/mondo-3d`,
manifesto `modulo.json`, flusso comune in `progetto/`, e quattro cantieri in `cantieri/` (materiali, oggetti,
creature, cottura), ognuno col suo `modulo.json` e il suo `progetto/`. Prima di lavorare leggi `progetto/flusso.md` e
`progetto/lavori.md` del distretto e il progetto del tuo cantiere, e aggiornali nella stessa PR.

## Dove vive e perché

Modulo separato, fuori dal core (scelta di Nico, 15/12/2026): ha il suo server (porta **4510**), le sue azioni
`mondo3d.*`, la sua pagina e le sue prove. Le regole sono quelle di NG: le logiche stanno nel back
(`server/`), le pagine (`client/src/`) mostrano e mandano azioni. Quando Nico lo approva entra nel core con la
procedura di `docs/core.md` (le azioni passano in `server/azioni/`, i tipi in `condiviso/`).

## Gradi

1. **Progetto grezzo con proprietà** (fatto): vocabolario delle proprietà con codici fissi `pv-XXXX`, progetti
   `p3-XXXX` con forme `fo-XXXX` (blocco, cilindro, piano, sfera, cono, muro curvo), Annulla fino a 50 passi, file glTF con le
   proprietà negli «extras» di ogni forma (Blender le importa come proprietà dell'oggetto). Pagina: visore 3D,
   gesti Sposta/Gira/Misura, pannello delle proprietà anche su più forme insieme.
2. Cottura con Blender (D:\NG-3D): forme sostituite dai modelli di libreria, materiali, luce, pittura e maschere,
   riprendendo `scena.py` e `pittura.py` della demo dell'osteria.
3. Tavolo ibrido, 4. Zona, 5. Atlante (vedi lo studio).

## Come si usa

- Avvio: `npm run start:3d` dalla radice (lo fa anche «Avvia Codex New Gen.bat»), poi http://127.0.0.1:4510
- Pagina: `npm run build:3d` (compresa in `npm run build`).
- Prove: `npm run test:3d`.
- Dati: `dati/mondo-3d/` (vocabolario.json, camera.json, programmi.json, cotture/p3-XXXX/, progetti/p3-XXXX.json e la loro storia, materiali/ con revisioni e campioni).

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
Muri (tipo muro) più alti di 2,2 m: si cuociono tagliati a 2,2 m dal piede, e in cima si vede la sezione (intonaco,
paramento, cuore). Il **muro curvo** è un tratto di anello: centro in «Posizione», diametro esterno in x e y, altezza
in z, più angolo (10-360°, da est verso nord prima della rotazione; 360 = torre) e spessore in metri. Il disegno
del materiale corre lungo la curva e la sezione si misura dai due giri. Non ancora: pittura (pennellata, inchiostro, carta).
Manifesto di Blender: `installazione/SIS-0005.json` del modulo; passa in `installazione/` di NG quando il modulo
entra nel core, e il lancio passa dal centralino.

## Libreria dei materiali (filiera nuova, Nico 15/12/2026)

**Il calcolo sta nel core** (PR 61, `server/librerie/materiali.ts`, azioni `materiale.*`, file comune
`dati/librerie.codex`): schede, combinazioni, prova, copertura, scelta, revisione e campioni misurati. Il modulo li usa
dal catalogo senza toccarli (`server/materiali.ts`): al primo uso carica nel core le sue schede con `materiale.salva`
e le parole nuove del vocabolario con `materiale.parola`; la cottura dei campioni resta qui e il risultato va nel core
con `materiale.campioni.registra`. Le azioni `mondo3d.materiale.*` della pagina girano al core.

Niente asset di prima: la libreria si rifà pulita, materiale per materiale. Un materiale è una **scheda**
(`materiali/<nome>/scheda.json`, codice fisso `ms-XXXX`) più una **ricetta** procedurale di Blender
(`blender/materiali/<ricetta>.py`, funzione `crea(nome, valori, seme)`, attrezzi comuni in `nodi.py`), senza
immagini di partenza. Ci sono «Assi di legno» (`ms-0001`, ricetta `assi`), «Pietra» (`ms-0002`, `pietra`: lastre,
opera incerta, ciottoli, conci) e «Paglia e fieno» (`ms-0003`, `paglia`: tetto di paglia a corsi, fieno sparso a
ciuffi), «Legno lavorato» (`ms-0004`, `legno`: massello, tavole, doghe, finitura e vernice per tavoli, sedie,
armadi, casse, porte, botti) e «Travi e tronchi» (`ms-0005`, `tronchi`: trave squadrata con l'ascia, palo tondo,
tronco con corteccia), «Roccia» (`ms-0006`, `roccia`: masso, roccia a strati, muschio e licheni; per i tipi roccia).
«Laterizi» (`ms-0007`, `laterizi`: mattoni a correre, a spina di pesce, cotto quadro) e «Intonaco» (`ms-0008`,
`intonaco`: liscio o a graticcio, scrostato, caduto fino ai mattoni, umidità che sale dal piede del muro).
«Coperture» (`ms-0009`, `coperture`: coppi, scandole di legno, lastre d'ardesia per i tetti che non sono di paglia).
«Metalli» (`ms-0010`, `metalli`: ferro, bronzo, ottone, oro; battuto, fuso, lucidato; il rilievo è integro, graffiato,
ammaccato o annerito, perché il metallo non brucia; ossido ruggine sul ferro, verderame su bronzo e ottone; `chiudi`
prende `metallo`).
«Tessuti e cuoio» (`ms-0011`, `tessuti`: tela grezza, lana, velluto, cuoio, pelliccia conciata, corda; tinte e motivi
unito, a righe, a quadri; serve a tappeti, tende, sacchi, bandiere, letti e sedute. Pelli e scaglie delle creature vive
sono «materiali vivi», famiglia a parte che si fa con le creature).
«Terreni» (`ms-0012`, `terreni`: terra battuta, fango, sabbia, ghiaia, erba, erba secca, sottobosco con foglie, neve;
calpestato, solchi di ruote e buche, cenere; pozzanghere; foglie cadute e neve leggera come strati sopra). Va su
`terreno`, `strada` e sui pavimenti di terra; con mare, fiume, lago e palude sono superfici del luogo (coordinate del mondo).
«Acque» (`ms-0013`, `acque`: limpida, palude, mare, ghiaccio; calma, increspata, mossa con le creste, ghiaccio rotto;
alghe e ninfee, schiuma, neve sul ghiaccio). Va su mare, fiume, lago e palude con materiale acqua o ghiaccio.
«Fogliame» (`ms-0014`, `fogliame`: chiome di alberi, cespugli e siepi viste dall'alto, latifoglia o aghi; rada, con
buchi e rami spogli, secca e annerita; verde, scura, chiara, autunnale). Va su albero, cespuglio e siepe di materiale erba.
«Vetro e cristallo» (`ms-0015`, `vetro`: chiaro, verdastro, piombato a losanghe, cristallo, vetrata a colori; opaco e
graffiato, crepe e buchi, affumicato; dall'alto si legge dal riflesso). «Ceramica, cera e osso» (`ms-0016`, `ceramica`:
terracotta coi giri del tornio, maiolica smaltata, cera, osso; la tinta è il colore delle fasce dipinte sulla ceramica).
La «Pietra» copre anche marmo (bianco e verde, venato, solo ceto ricco) e ardesia (a fogli). Le ricette lavorano in metri sulla faccia. Sulle **superfici del luogo** (pavimento, muro,
tetto, scala) le coordinate sono del mondo, così il disegno continua da una forma all'altra: sui pavimenti e sui
tetti (x, y), sui muri (lungo il muro, altezza). Sugli **oggetti** (ogni altro tipo) il disegno segue il pezzo e
gira con lui: la cottura scrive sull'oggetto `ng_oggetto`, `ng_dim` (misure) e `ng_tondo` (cilindri, coni,
sfere) e `nodi.coordinate` mette u lungo il lato più lungo (la venatura lungo la gamba, le doghe intorno alla
botte). I codici dei valori `mv-` sono unici in tutta la libreria; le parole nuove del vocabolario vanno in fondo
alla base, così i codici di prima non cambiano.

- **Vocabolario unico.** I campi d'uso usano le parole del vocabolario della campagna: `ordine` e `condizione`
  hanno le stesse parole degli assi della situazione di NG (`server/db/migrazioni/004-situazione.sql`, una prova lo
  controlla) e prendono il posto della vecchia proprietà «stato» (stessi codici; vocabolari e forme di prima si
  aggiornano da soli). `ceto` (povero, comune, ricco) è nuovo: va proposto alla base della situazione del core.
- **Com'è / dove.** La scheda dice com'è il materiale con gli **assi** (rilievo, tinta, vernice, lusso, taglio) e i
  loro **valori** (codice fisso `mv-XXXX`, uno di base per asse). Il «dove» sta nel **campo d'uso**: tipo e
  materiale della forma, tinta, ordine, condizione, ceto e ambiente (interno se la forma sta sotto un tetto).
- **Livello 1, cosa cambia.** Ogni valore dice cosa cambia rispetto alla base: colore, rilievo leggero, rilievo
  suo, ruvidezza, lucido, strato sopra, misura. Un valore che vuole un rilievo suo e che la ricetta non sa fare
  (`sa_fare`) va nel **Da fare**: mai inventato.
- **Esclusioni** a coppie di valori, col perché (la vernice sul bruciato, la cera sul rotto…).
- **Campo d'uso calcolato.** Per ogni combinazione (un valore per asse, codice = codici dei valori) il campo d'uso
  è l'incrocio dei «dove» dei suoi valori e della scheda; un campo vuoto = combinazione senza uso, che non entra.
- **Prova della libreria** (`mondo3d.materiale.leggi`): errori di catalogazione (valori senza cosa cambia, parole
  fuori dal vocabolario, esclusioni su valori inesistenti, valori che nessuna combinazione valida usa, base non
  valida), Da fare e avvisi. **Copertura per uso** (`mondo3d.materiale.copertura`): quante combinazioni servono
  ogni incrocio di due campi; gli zeri sono i buchi.
- **Livello 2, campioni** (`mondo3d.materiale.campioni`, `blender/campioni.py`): per ogni valore la combinazione
  valida più vicina alla base, cotta a 80° su 3 m, e l'altezza del rilievo letta dall'uscita AOV «rilievo». Il
  confronto con la base (rilievo in parti dell'escursione della base, colore 0-1) dà gli avvisi: la scheda non dice
  che cambia il rilievo, dice rilievo suo ma è uguale alla base, il rilievo cambia tanto da chiedere un rilievo suo…
- **Livello 3, revisione** (`mondo3d.materiale.decidi`): Va bene, Rilievo suo (la regola del valore cambia per
  sempre), Fuori (il valore esce), Da rivedere. Le decisioni stanno nel core (`materiale.decidi`).
- **Scelta e alternanza** (`mondo3d.materiale.scegli`, e nella cottura): per una forma la scheda viene da tipo e
  materiale, la combinazione dal luogo (al chiuso se almeno metà della sua pianta sta sotto un tetto); è fissa per gruppo (stesso progetto e stesse proprietà: il pavimento della
  stanza è tutto uguale) e la versione A/B/C (seme della ricetta) cambia da forma a forma.

Pagina: pulsante «Materiali» in alto, con i campioni di ogni valore, le decisioni, la prova, le esclusioni e la
copertura.

## Sagome degli oggetti (Nico 15/12/2026)

La forma vera di un oggetto al posto del blocco grezzo, con la stessa filiera dei materiali e nessuna immagine di
partenza: ricette parametriche in Blender, pezzi in metri (tavole, gambe tornite, bastoni, cuscini, sagome estruse).

- **Catalogo** `oggetti/catalogo.json`: 128 voci `og-XXXX` dalla tabella delle misure approvata il 05/12 (solo i
  numeri; i disegni di prima restano fuori). Misure in metri; «verificata» quando il tipo ha la sua sagoma.
- **Scheda** `oggetti/<nome>/scheda.json` (`sg-XXXX`, valori `sf-XXXX` unici fra tutte): assi della forma, cosa cambia
  (forma, misura, parti), dove sì (ceto, ordine, condizione), esclusioni, valori «tondo» (solo sulle forme cilindro),
  ruoli dei pezzi con il loro materiale (imbottitura → stoffa, intreccio → paglia; principale = materiale della forma).
- **Ricetta** `blender/oggetti/<nome>.py` con `crea(valori, L, P, A, seme)`; gli attrezzi in `pezzi.py`.
  Lo stato del luogo è un asse comune: integro, sbilenco (luogo trascurato o in rovina), rovesciato (solo se devastato).
  **Ciò che si apre è scavato davvero** (Nico 20/12/2026): baule, cassa, botte, cesta, madia, forno, cucina e simili
  hanno pareti con spessore e un fondo vero; niente lastre scure dipinte al posto dell'interno.
- La cottura (`server/sagome.ts` → `cottura.ts` → `cuoci.py`) sceglie per ogni forma con tipo una variante fissa fra
  quelle ammesse nel suo luogo, monta i pezzi nell'ingombro della forma e chiede alla libreria il materiale di ogni ruolo.

Fatte (combinazioni valide, tolte le esclusioni): tavolo 66, sedia 138, sgabello 12, panca 18, botte 24 (coricata se
più larga che alta), cassa 18, letto 30. Quando Nico approva, la filiera delle
sagome passa nel core accanto a quella dei materiali.

## Pezzi: libreria, revisione ed editor (demo approvata da Nico il 18/12/2026)

Pulsante «Pezzi» nella testata. Due schermi: **Libreria e revisione** (navigatore a matrioska, filtri per tag ed esito,
varianti a mazzi, in griglia per assi o in striscia, voto da 1 a 10 con nota ancorabile a un punto, tag a lista chiusa,
esiti: da rifare per priorità, da togliere, gusti) ed **Editor del pezzo** (filo rosso, strumenti che dicono cosa
fanno, tocchi correttivi, parti e varianti, misure, superficie, note per l'IA, scheda). Specifica:
`specs/013-pezzi-3d-libreria-revisione/spec.md`.

Oggi risponde una **simulazione** (`client/src/simulazioni/`, passo 6 della strada): `server.ts` chiede l'azione al
back e, se il back non ce l'ha, risponde la simulazione con lo stesso nome; quando il processo vero entra nel back la
pagina non cambia e la simulazione si cancella. Un'azione non è mai vera e simulata insieme
(`test/front-senza-logica.test.ts`). Le forme dei dati stanno in `forme/pezzi.ts` (CA11). La foto dei pezzi è un
disegno provvisorio (`DisegnoPezzo.tsx`) finché non entrano il visore 3D comune e la foto dal modello (F30).
