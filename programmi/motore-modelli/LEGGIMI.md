# Motore dei modelli · catena di regole (IN PROVA)

Motore procedurale che genera modelli 3D da codice (Nico 24/12/2026): **la catena di regole studiata diventa una catena di
script**, comandata da **ricette**, e dallo stesso script escono molte situazioni e varianti. Stato: **in prova**, finché Nico
non l'ha provato nel Banco della scena (`programmi/banco-scena`). La copia di lavoro sta nella cartella condivisa del
progetto (`libreria-regole/`); qui c'è la copia che il banco usa sul PC, riallineata dal thread della libreria di regole.

## Come è fatto

- `regole/catena.json`: gli **anelli** in ordine, come dato (si riordinano lì, non nel codice):
  ricetta → contesto → stile (pesi) → scelta del materiale → struttura → forma → usura e difetti → superficie →
  montaggio → controllo → modello. Ogni anello è uno script comune a tutti gli oggetti: `codice/anelli/<id>.py`.
- `codice/forme/<pezzo>.py`: la sola **struttura minima** della macrocategoria (sedia: gambe, sedile, schienale…);
  tutto il resto arriva dalle **schede** (`regole/schede/<gruppo>/`, `regole/materiali/`), che aggiungono o tolgono parti,
  cambiano misure e vincolano altre scelte.
- **Lusso** (0-1, `regole/lusso.json`): in ogni gruppo con schede a lusso si sceglie la più vicina al cursore più uno
  scarto fisso del seme: a parità di seme la stessa stanza si arricchisce. Scala a 8 gradini (misero … re).
- **Stato e usura** sono un asse a parte (schede `stato`, cursori usura/età/asimmetria); il **luogo** del contesto
  (`regole/luoghi/`) può spostarli per tutta la scena (es. tenuta abbandonata → «in rovina») senza toccare il lusso.
- **Controllo** (`regole/controllo.json`): ogni parte tocca ciò a cui si unisce, nessuna resta staccata; avvisa, non blocca.
- **Ricette** (`regole/ricette/`): un pezzo con scelte, cursori, lusso, contesto e seme; oppure una ricetta composta
  (`angolo`: stanza + tavolo + sedute, che ereditano dal tavolo livello, legno, tessuto e stato).
- `dati-studi/`: copia dei dati degli studi sul reale che il motore legge (muro E2231, tipi di mobili O1223).

## Uso

```
python codice/catena.py RICETTA CARTELLA
python codice/catena.py "{\"id\":\"angolo\",\"seme\":3,\"lusso\":0.7}" C:\tmp\angolo
python codice/catena.py "{\"pezzo\":\"sedia\",\"seme\":5,\"lusso\":1}" C:\tmp\trono
```

Per il banco: una riga json per pezzo pronto (`{"evento":"pezzo","n","nome","glb"}`, glb già montato e leggero) e una alla
fine (`{"evento":"fine","json","glb"}`); i comandi da mostrare sono in `regole/pannello.json`.

Attrezzi di studio che funzionano solo nella cartella del progetto (leggono gli studi completi): `varieta_sedie.py`,
`set10.py`, `masso.py`.

## Prova della copia

`node --test programmi/motore-modelli/test/*.test.ts` controlla che ogni file citato da regole, catena e ricette sia nel repository e che una ricetta passata come file si componga. Va lanciata dopo ogni riallineamento con la libreria (non gira da sola su GitHub: le prove automatiche stanno nel core).

## Modalità banco

Con `"banco": true` nella ricetta (o la variabile `MOTORE_BANCO=1`) una ricetta composta scrive solo i glb dei pezzi, già al loro posto nella scena: niente .blend e niente glb unico, e l'evento «fine» arriva subito dopo l'ultimo pezzo (con `"glb": null`). La geometria è la stessa della modalità piena. La decimazione della stanza si ricorda per geometria identica (`codice/cache_decimata.py`, cartella `MOTORE_CACHE` o la cartella temporanea): quando cambia solo il lusso i muri non si ridecimano.

## Variabili degli studi, sedute e compenetrazioni (24/12)

- **Tutte le variabili della scheda dello studio** (`dati-studi/schede-variabili/<pezzo>.json`): con `"variabili": {"tutte": true}` in `regole/<pezzo>.json` ogni variabile a valori entra nella catena, estratta con le sue frequenze, `sposta` ed esclusioni, e si può fissare dalla ricetta (`"scelte": {"piano": "rotondo"}`). `schede.pronti` dice quali valori la forma sa costruire.
- Ogni modello scrive in `regole.variabili` il valore di ogni variabile e il suo stato: `costruito`, `scelto, la forma non lo costruisce ancora`, `non si applica…`, più i valori non ancora costruibili. Un valore chiesto e non costruibile non si sostituisce in silenzio: avviso e `chiesto_non_costruibile` nel registro.
- **Tavolo**: forma del piano (6), sostegno (4), copertura (9), apparecchiatura e oggetti sopra, numero di assi, traverse, cassetti, finitura, decoro.
- **Sedute attorno al tavolo** (`regole/sedute.json`, `disposizioni.sedute_tavola`): posti dall'ingombro vero della seduta scelta, composizione dalla ricetta (`"sedute": {"composizione": "panche", "posti": 4}`) o automatica; sedie di uno stesso tavolo coordinate, spaiate solo ai gradini poveri; attorno al tondo in cerchio.
- **Controllo della scena**: `controllo_scena` nel json della scena rifiuta i mobili compenetrati (fra sedute tutto l'ingombro, fra seduta e tavolo le parti sopra 0,62 m) e manda l'evento `avviso`.

## Sedute con struttura propria e variabili della seduta (24/12)

- `regole/sedia.json` «forme_per_tipo»: i tipi che non nascono dall'ossatura della sedia (ceppo, sgabello a tavole, sedia a X, faldistorio, sedia d'onore, cassapanca, banco con spalliera) passano da `codice/forme/sedute_speciali.py`. L'anello «forma» sceglie il file dal tipo estratto.
- Sedute attorno al tavolo (`regole/sedute.json`): cassapanca e banco con spalliera entrano fra le panche e, se hanno spalliera o braccioli, restano fuori dal bordo del piano. Ceppo e sgabello a tavole entrano fra gli sgabelli. Da lusso 0,7 il posto a una testa prende un seggio di rango (deduzione da confermare).
- Variabili della scheda seduta: sedile (asse unica, assi, paglia, cuoio, coperchio della cassa, che segue il tipo), stoffe (cuscino, frange, imbottitura coi chiodi, bancale), finitura (comune a tutti i mobili in `codice/finiture.py`) e decoro (intarsio, tornitura, stemma, pergamena). Dove la forma non le applica, il registro lo scrive nello stato della variabile.
- Evento `{"evento":"passo","n":…,"nome":…}` prima di ogni pezzo, per il banco.
