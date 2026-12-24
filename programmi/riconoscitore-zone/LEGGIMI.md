# Riconoscitore di zone dei modelli 3D

Programma residente e autonomo che dice, per ogni triangolo di un modello 3D, a quale zona appartiene (pelle,
vestito, e le famiglie che verranno: materiali, armature…). Lavora per il Banco di Dissezione: il Banco prepara le
foto del modello, il riconoscitore le guarda e scrive il risultato nel `.banco.json` accanto al modello, che il Banco
rilegge. Nato e validato su Ivorae nel thread del Banco (20/12/2026).

## Come lavora

1. Il Banco fa le foto del modello (8 attorno, più quelle mirate dalla bambola, per esempio sulle mani) e, per ogni
   foto, la stessa foto «a numeri di faccia»: ogni pixel dice quale triangolo si vede lì.
2. Su ogni foto **OWLv2** cerca le parole di `riconoscitore/famiglie.json` e dà riquadri con punteggio.
3. **SAM** ritaglia ogni riquadro; dove due zone si sovrappongono vince la più piccola.
4. Ogni triangolo prende i voti delle foto in cui si vede (una foto mirata può pesare di più) e vince la famiglia
   più votata. La pelle vince già col 35% dei voti, perché le parti piccole si vedono da poche foto.
5. Un pixel che nessuna zona copre **non vota**: un triangolo visto ma senza voti resta «non so», non diventa
   «vestito». Le parti piccole (mani, piedi, viso, collo) hanno una soglia più bassa.
6. Se il Banco manda anche `facce.bin`, come nella sua pagina: 3 giri di maggioranza sui vicini per lati (una faccia
   cambia se 2 dei 3 vicini sono d'accordo fra loro), poi le isole di pelle piccole (sotto lo 0,5% della pelle) e staccate dalla più
   grande diventano «non so» (prima i non visti si riempiono coi vicini, come fa il Banco, così non spezzano le isole). «Spalla nuda» è ritirata (ZON-0004): colorava di pelle busto e stoffa sulle spalle.

Modelli e librerie hanno licenze libere anche per la vendita: OWLv2 e SAM Apache 2.0, PyTorch BSD.

## Cartella di un lavoro (la prepara il Banco)

```
<cartella del modello>\
  IVORAE — The Faceless Queen.glb
  ivorae_the_faceless_queen.banco.json     ← il riconoscitore aggiunge la voce «zone»
  _zone\ivorae_the_faceless_queen\
    info.json        {"LATO":1024, "angoli":[0,45,…], "nfacce":N, "modello":"…"}
                     facoltativo "viste":[{"nome":"mano_S_1","peso":2,"cerca":["ZON-0002"],"lato":512}]
    col_<vista>.png  foto a colori
    id_<vista>.bin   numeri di faccia, uint32 per pixel (0 sfondo, i+1 = triangolo i)
    facce.bin        facoltativo: uint32, 3 vertici saldati per triangolo (per le isole)
    vot_<vista>.png  ← anteprima del risultato finale per triangolo (rosso pelle, blu vestito, grigio non so)
```

La voce `zone` del `.banco.json` (formato `zone/1`): `lab` in base64, un byte per triangolo nell'ordine della base
(0 non visto, 1 non so, 2 pelle, 3 vestito: la `legenda` lo dice), `voce` in base64 (uint16, la parola più votata,
indice +1 in `famiglie.voci`), `conta`, le zone trovate in ogni vista e l'`impronta` che evita di rifare un lavoro
già fatto (cambia con le foto, le famiglie o `METODO_ZONE`, non con la versione del programma: un aggiornamento
non riscrive i `.banco.json`). Le altre analisi del file non si toccano.

## Lavoro «completa/1» (dal Banco)

Il Banco sceglie un campione di triangoli (per esempio un pezzo di mantello) e chiede la cosa intera. Scrive
`<_banco>\_completa\<chiave>-<millisecondi>\` con `campione.bin` (un byte per triangolo, 1 = campione) e per ultimo
`info.json` `{tipo:'completa', formato:'completa/1', chiave, modello, nfacce, campione, foto:'_zone/<chiave>'}`; le foto
sono quelle già fatte in `<_banco>\_zone\<chiave>\`. Per ogni foto: pixel del campione con apertura 2, le 10
componenti più grandi sopra 300 px, un punto positivo per SAM nel punto più lontano dal bordo, delle 3 maschere quella
con iou > 0,6 che massimizza campione − 0,5·altro. Risponde nella stessa cartella con `copertura.bin` (0-100 = % delle
foto in cui il triangolo visto cade nella cosa, 255 = mai visto) e per ultimo `fatto.json` (con `errore` se qualcosa
va storto). Passa davanti ai lavori «zone»: il Banco aspetta al massimo 5 minuti. Le isole le fa il Banco.

## Lavoro «scansione/1» (dal Banco, all'apertura del modello)

Il Banco scrive `<…>\_scansione\<chiave>-<millisecondi>\info.json`
`{tipo:'scansione', formato:'scansione/1', chiave, modello:<percorso del .glb o .gltf>, nfacce}` e chiama `POST /lavoro`.
Il riconoscitore legge il modello da sé (`scansione/gltf.py`, triangoli nell'ordine del Banco; .fbx e .obj → errore),
lo taglia nelle 7 zone di `scansione/segmenti.json` e fa 8 foto per zona sulla scheda video (`scansione/foto.py`,
moderngl: colore con trama e luce morbida + foto a numeri di triangolo). Per ogni foto OWLv2 cerca solo i pezzi ammessi
nella zona (`scansione/pezzi.json`, 22 tipi), SAM li ritaglia, vince la maschera più piccola; ogni triangolo visto vota
il tipo della maggioranza dei suoi pixel, la pelle conta anche a parte. Poi 3 giri di maggioranza sui lati (solo sotto
il 60% di sicurezza). Risposta: `<chiave>.pezzi_proposta.json` (pezzi-proposta/1: tipi, zone, lati «modello», lab, sicurezza, zona,
conta, firma) e per ultimo `fatto.json` (con `errore` se qualcosa va storto). Metodo dello studio dei pezzi (21/12).
Dalla 0.7.0 (22/12): ogni faccia ha una zona (fuori dai riquadri → la più vicina); le **regioni** (`scansione/regioni.py`)
tagliano il modello lungo i solchi e i salti di colore e danno a ogni regione intera il tipo più votato, così niente
bordi dritti dei riquadri. Se info.json porta lo `scheletro` del Banco (`{spazio:'banco'|'riconoscitore', punti}`),
`scansione/scheletro.py` dice dove sta ogni triangolo (testa, busto, braccio, gamba) e i tipi votano solo dove possono
stare («dove» in pezzi.json: lo spallaccio non sugli addominali); dove vincono di molto i tipi non ammessi resta
«da classificare». Soglie in `scansione/decisione.json`. Giro di prova su un elenco di modelli: `prove/giro_modelli.py`;
disegno di una proposta: `prove/vedi_proposta.py`.
Regioni grandi (0.7.2, 24/12): le regioni si nominano come nella 0.7.0; dentro quelle grandi rimaste senza nome
(oltre `grande` dell'area) i pezzi di una ridivisione a soglie più strette (`livelli`) riempiono solo i triangoli incerti,
con un voto di almeno `netto_ridivise`. La proposta porta `lati: "modello"`. Sui 34 modelli studio: 23 meglio, 11
uguali, nessuno peggio; su un oggetto singolo (maschera) il grigio può diventare mantello.
Lati (0.7.1, 24/12): «sx» è la sinistra del MODELLO, mai di chi guarda; il modello guarda verso la foto a 0° (+Z del
glTF), quindi sx = x positiva; con lo scheletro il lato viene dal nome del punto (_S, _D). Fino alla 0.7.0 le zone sx e
dx delle proposte erano scambiate (i tipi no).
In coda dopo «completa» e prima di «zone». Scansione e gruppo girano in un processo a parte (`a_parte` in
impostazioni.json, di base entrambi), che restituisce la memoria a Windows quando finisce. `anteprime_scansione: true` in impostazioni.json salva le foto.

## Lavoro «gruppo/1» (dal Banco, che cos'è un gruppo di pezzi)

Il Banco scrive `<…>\_gruppo\<chiave>-<millisecondi>\` con `gruppo.bin` (un byte per triangolo, 1 = nel gruppo) e per
ultimo `info.json` `{tipo:'gruppo', formato:'gruppo/1', chiave, modello, nfacce, nome}`. Il riconoscitore fotografa SOLO
il gruppo da 8 direzioni (elevazione 10°), OWLv2 cerca tutti i tipi di `scansione/pezzi.json` e in ogni foto vota il
tipo del riquadro migliore fra quelli che coprono almeno metà del gruppo. Risposta `<chiave>.gruppo.json`
(gruppo-proposta/1: `tipi` i primi 3 con sicurezza = voti/foto e punteggio medio, `non_so` sotto 0,4 di sicurezza o 0,15 di punteggio, `colori` dalla
trama in CIELAB, al massimo 4 con la quota) e per ultimo `fatto.json`. Il nome dato nel Banco non entra nel
riconoscimento. In coda dopo «scansione» e prima di «zone». Proposta sempre da rivedere (`gruppo.py`).

## Installare e aggiornare (pc del master, Windows)

Dalla cartella del Codex, in PowerShell:

```
powershell -ExecutionPolicy Bypass -File "<cartella del Codex>\programmi\riconoscitore-zone\installa.ps1" -Cartelle "<cartella dei modelli>"
```

Lo stesso comando fa anche gli aggiornamenti: rifà l'ambiente Python solo se `requisiti.txt` è cambiato, scarica i
modelli solo se mancano, ricopia il codice, non tocca `impostazioni.json` e riaccende il programma. Si installa in
`D:\NG-3D\programmi\riconoscitore-zone` (si cambia con `-Radice`):

```
venv\            Python con PyTorch per la scheda video
modelli\         OWLv2 e SAM (circa 1 GB), il programma lavora senza rete
programma\       il codice, ricopiato a ogni aggiornamento
impostazioni.json  le voci cambiate dal master (porta, dispositivo, soglie, cartelle da guardare)
registro\riconoscitore.log
PAUSA            (se c'è il file, il programma non lavora e libera la scheda video)
```

## Uso

Acceso da solo all'accesso a Windows (attività «NG Riconoscitore zone», senza finestre). Ogni 20 secondi guarda le
`cartelle` delle impostazioni e fa da solo i lavori nuovi o cambiati, uno alla volta. Libera la scheda video dopo 5
minuti senza lavori; se la memoria video non basta (Forge acceso) rifà quel lavoro sul processore.

Da questo PC soltanto, `http://127.0.0.1:4520`: `GET /stato`, `POST /lavoro {"cartella":…}`,
`POST /serie {"cartella":…, "forza":false}`, `POST /pausa {"pausa":true}`.

A mano, dalla cartella `programma` con `..\venv\Scripts\python.exe -m riconoscitore`:
`lavoro <cartella>`, `serie <cartella> [--forza]`, `verifica`.

## Prove

`python -m unittest discover -s programmi/riconoscitore-zone/prove` (motore finto, niente modelli; le prove della scansione fotografano con moderngl e si saltano senza OpenGL).

## Provato (20/12/2026, GTX 1060 6 GB)

Modelli caricati in 1,7 s; una foto 1024 px in circa 1,8 s sulla scheda video; circa 3,2 GB di memoria video
durante un lavoro, liberati dopo 5 minuti fermo. Installazione completa 5,3 GB (venv 4,4 GB, modelli 0,95 GB).
Su una figura disegnata a tinte piatte trova poco (solo il collo): le soglie si giudicano sui modelli veri del Banco.
Scansione 0.7.0 sui 33 modelli studio (22/12, senza scheletro): facce con un tipo vero da 0,58 a 0,68 in media, meglio
su 30 su 33; restano deboli mantelli lunghi, ali e corpi non umani, e lo scudo letto «arma».
