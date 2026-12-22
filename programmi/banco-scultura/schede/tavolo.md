# Scheda: il tavolo dei modelli e i modelli studio

Richiesta di Nico (21/12/2026): il banco accetta i modelli studio e l'importazione di modelli, carica due modelli
distinti nella stessa finestra e apre più tavoli insieme, come un browser. Dalla 0.8.0 (Nico 21/12: «non devono aprirsi
in schermate separate, ma divise in schede come in un browser») c'è una finestra sola e ogni tavolo è una sua scheda.

## Come funziona

- **Tavolo** (`src/laboratorio/tavolo.ts`): ogni scheda ha il suo tavolo `TAV-nnnn`, in `<dati>/tavoli/TAV-nnnn.json`.
  Il tavolo ricorda la scultura aperta e i modelli `MOD-nnnn` messi accanto a lei, ognuno coi percorsi assoluti dei suoi
  file: il modello resta nella sua cartella, il banco non ne fa copie. Togliere un modello toglie solo il segno.
- **Un modello, più file**: i modelli a pezzi (es. destro, sinistro e fondo dello stesso corpo) si mettono sul tavolo
  come un modello solo e si muovono insieme.
- **Formati**: `.glb`, `.gltf` incorporato, `.obj`, `.stl`; al massimo 300 MB per modello. Un modello alto più di 20
  «metri» si legge in centimetri, più di 1000 in millimetri (lo dice l'elenco).
- **Fila**: i modelli visibili stanno a destra della scultura, coi piedi a terra e centrati in profondità, a 18 cm l'uno
  dall'altro; ◀ ▶ cambiano il posto. «Creta» li mostra del colore della scultura, per confrontare solo le forme.
  La scultura si può spegnere (per scheda). F inquadra tutto ciò che si vede, nella parte libera dagli strumenti.
- **Modelli studio**: cartelle scelte una volta (`<dati>/studio.json`, comuni a tutte le schede); il banco mostra le
  sottocartelle fino a due livelli che hanno modelli dentro. Clic sul nome = tutta la cartella come un modello; «un file
  solo» = un file. Le cartelle archiviate nella libreria (`_scheda.json` con `archiviato`) non compaiono, con tutto quello
  che hanno dentro (0.8.5).
- **Schede** (0.8.0; dalla 0.8.3 dalla base comune: `comune/src/schede.ts`, striscia in `comune/src/pagina/striscia/`): una finestra sola; in cima la striscia
  delle schede, una per tavolo, col nome del tavolo (campo `nome`, azione `tavolo.nome`) o il suo codice. Clic = davanti,
  ✕ o rotella = chiudi (il tavolo resta salvato; con lavoro non salvato chiede prima), doppio clic = rinomina,
  trascina = cambia ordine, + o Ctrl+T = tavolo nuovo (Ctrl+N dalla pagina fa lo stesso), Ctrl+Tab e Ctrl+Maiusc+Tab = scheda dopo/prima,
  Ctrl+1…9 = scheda n (9 = ultima), Ctrl+W = chiudi. Ogni scheda è la pagina del banco col suo tavolo (una
  WebContentsView): solo quella davanti si disegna. All'avvio si riaprono tutte le schede dell'ultima volta
  (`<dati>/tavoli/aperti.json`), con davanti quella che era davanti; la tendina «Sul tavolo» apre un tavolo nella sua scheda.
- **Animazioni** (0.8.1, `src/pagina/animazioni.ts`): se un .glb porta scheletro e clip, sotto il modello compare la
  tendina «Animazione» (riposo + le clip); con due o più modelli animati, in cima «Animazione per tutti» le fa partire
  insieme. Solo nella vista. Un glb senza materiale prende quello di riserva del glTF, metallico: il banco lo mostra opaco.
- **Dati**: `SCULTURA_DATI`, poi `dati` in `%APPDATA%\banco-scultura\impostazioni.json`, poi Documenti\Banco di scultura.

## Errori

BS-0010 modello illeggibile, troppo grande o di formato non aperto · BS-0011 modello o tavolo sconosciuto ·
BS-0012 cartella dei modelli studio sconosciuta.

## Modelli nuovi e argilla (0.4.0)

- **Scolpisci** (accanto a un modello importato): i triangoli diventano un campo di distanza a griglia 5 mm (fascia stretta
  attorno alla pelle, esterno riempito dal bordo), salvato una volta in `sculture/SCU-…/volume.bin` (Int16). Nasce una
  scultura libera (non simmetrica) che si lavora con tutti i pennelli.
- **Modello nuovo**: nome, altezza, forma (blocco o sfera), simmetrico o libero; «separato» lo mette sul tavolo accanto
  alla scultura attiva come pezzo a sé, altrimenti lo apre al suo posto.
- **Pezzi**: le altre sculture del tavolo si vedono in argilla; «Lavora qui» la rende attiva, «Fondi» unisce le masse
  dell'altra in quella attiva (versione nuova con la nota «Fusa con …»), ✕ la toglie dal tavolo (resta in archivio).
- **Cursore**: con un pennello scelto l'anello si vede su tutta la vista 3D: d'oro sulla scultura, grigio altrove, con
  l'avviso «premi Scolpisci» sui modelli importati.

BS-0016: le sculture nate da un modello importato non si fondono ancora.

## Limiti di oggi

Fondere due sculture nate da modelli importati; spostare o ruotare un pezzo intero.

## Convertitore (0.6.0, Nico 21/12)
Ogni file messo sul tavolo (importato, dalla libreria, dalle cartelle studio, dagli script) entra nel nostro formato:
se non è .glb, `nostro()` lo fa convertire a Blender (`script/converti.py`, senza finestra, 10 minuti al massimo) e
salva `<nome>.glb` accanto all'originale, che resta com'è. `_conversioni.json` nella cartella ricorda cosa è stato
convertito e com'era l'originale: si riconverte solo se l'originale cambia. Un `.glb` con lo stesso nome che il banco
non ha fatto si usa e non si sovrascrive. Di uno stesso modello in più formati la libreria e le cartelle studio
mostrano uno solo (prima il .glb). Senza Blender .gltf .obj .stl si aprono lo stesso; gli altri danno BS-0019.

## Scolpire direttamente un modello importato (0.7.0)

Con un pennello, l'estrusore o «Stira» in mano, il clic su un modello del tavolo lo scolpisce così com'è, senza
farne prima argilla («Scolpisci» resta per i cambiamenti grandi e la proboscide). Regole:

- **Vertici saldati**: i vertici doppi del file (cuciture delle UV, spigoli duri) si muovono insieme, la maglia non si
  strappa; le normali si rifanno solo attorno alla pennellata. Se i triangoli del file girano al contrario, «fuori» lo
  dicono le normali del file (`src/motore/maglia.ts`, senza three: si prova in Node e si usa per script).
- **Tutti i pezzi insieme**: un modello a più file (destro, sinistro, fondo, muscoli separati) si scolpisce come uno;
  lo specchio è sul centro del modello, non sullo zero del mondo.
- **Fessure**: se il clic cade fra due pezzi, si cerca la superficie fino a 18 pixel attorno; dentro la sagoma di un
  modello la vista non gira mai, gira solo trascinando nel vuoto.
- **Annulla**: Ctrl+Z (e «Annulla») toglie l'ultimo gesto sul modello se è l'ultima cosa fatta, sennò agisce sulla
  scultura; restano gli ultimi 40 gesti.
- **Salvataggio**: 6 secondi dopo l'ultimo gesto il modello intero va in un .glb in `<dati>/ritocchi/<TAV>-<MOD>/rNNNN.glb`
  (restano gli ultimi 5); il tavolo apre quello e ricorda i file di partenza in `originale`, che non si toccano mai.
  «⚠ Salva» lo salva subito, «↺ Originale» torna ai file di partenza (BS-0020 se i byte non sono un .glb).
- **Raggi veloci**: ogni maglia caricata ha il suo albero di scatole (three-mesh-bvh, MIT), aggiornato a fine gesto.
- Non ancora sui modelli: la maschera non si vede colorata (protegge comunque), i modelli con ossa (pelle animata)
  vanno prima fatti argilla.

## Chat del tavolo (0.8.7, Nico 21/12)

Senza scultura aperta la chat scrive sul tavolo: `tavolo.scrivi {tavolo, testo, punto|freccia, masse}` → elenco intero,
`tavolo.chat {tavolo}` → elenco. File `<dati>/tavoli/TAV-nnnn.chat.json`; ogni messaggio ha `perClaude: true` (le regole
lavorano solo sulle sculture), puntine e frecce numerate. Sui modelli importati `masse` = `["MOD-nnnn nome"]`.
Salvataggi: il ritocco dei modelli si scrive 0,7 s dopo ogni modifica, la bozza della scultura entro 1,5 s; la scheda
chiede prima di chiudersi solo se un ritocco non è ancora scritto.

## Avvisi a Claude (0.9.0, Nico 22/12)

Ogni `tavolo.scrivi` mette anche un avviso (base comune, `comune/src/avvisi.ts`) con id `TAV-nnnn-mNNNN`, scheda, modello
(`MOD-nnnn nome` se la puntina è su un modello), punto o freccia e una foto JPEG della scheda larga 360 px. La coda sta
in `<dati>/avvisi/coda/` e parte da sola quando c'è rete. `tavolo.avvisi {tavolo}` → `{acceso, note}` per lo stato
sotto la chat. Si accende in `%APPDATA%\banco-scultura\impostazioni.json` con `"avvisi": true` e
`"casella": {"indirizzo": "https://…", "chiave": "<campagna>.<chiave di posta>"}`; la chiave non va mai nel repo.
