# Banco di scultura (PRG-0012)

Programma a sé per Windows dove si **scolpiscono i modelli 3D insieme allo scultore**: lo scultore scrive la ricetta
(masse fra attacchi, fuse con un raccordo), Nico la corregge con maniglie, cursori e pennelli, e ne parla con lo
scultore in una chat attaccata al modello. Ogni correzione è una versione. Istruzioni per chi ci lavora (persona o
assistente).

Segue il metodo **VibeRight** (skill `viberight`): comandamenti, regole e passaporto stanno lì e non si copiano qui.

## Profilo del progetto

| Voce | Valore |
|---|---|
| Proprietario | Nico, in chat con Claude; conferme esplicite con card |
| Lingua e unità | Italiano per risposte, commenti, commit e interfaccia; metri e centimetri |
| Dominio | Scolpire modelli in tre strati: ricetta dello scultore, ritocchi di Nico, superficie dello stile (più avanti) |
| Da dove nasce | Nico 21/12/2026: «è necessario costruire un banco di scultura per interfacciarsi con lo scultore»; «devi solo fare l'ambiente con lo scultore, l'integrazione è futura. Parti solo dalla base comune»; card del 21/12 07:13: programma a sé sulla base comune. Demo: https://claude.ai/artifact/SDXCxRe6hJYTwQRio1Z6UL |
| Base comune | La stessa del Banco di Dissezione (PRG-0010) e della Bottega di pittura (PRG-0011), così i programmi si possono fondere. La base sta in `programmi/comune/` e la scrive solo il thread del Banco: qui si importa e non si copia; un cambio si chiede a quel thread |
| Slegato da NG | Vive in `programmi/` del repository di NG ma non importa nulla da NG né NG da lui. Non conosce nessun modello: nomi dei muscoli e parole per la chat stanno nella ricetta |
| Linguaggio e piattaforma | TypeScript; Electron 45 (finestra) + Node (archivio); three 0.181 nella pagina; il motore in un Web Worker; esbuild; installatore NSIS con electron-builder |
| Macchina di collaudo | pc2 (GTX 1060 6 GB, 16 GB RAM, Windows 10) |
| Obiettivi | clic che risponde entro 0,1 s, azioni entro 0,2 s; la superficie si rifà in sottofondo (busto a 5 mm: ~0,3 s il ricalcolo intero, ~0,13 s la sola superficie) e la finestra non si blocca mai; righe per file max 400 |

## Regole di sempre

- **Tre strati**: la ricetta dello scultore (`Ricetta`), i ritocchi di Nico (pennellate rigiocabili, `Tratto[]`) e,
  più avanti, la superficie dello stile. I pennelli non toccano mai la ricetta; «Trasforma in ricetta» porta i
  ritocchi nelle misure delle masse, come versione nuova.
- **Le versioni non si riscrivono**: una correzione è una versione nuova; «annullata» è solo un segno, il file resta.
- **Ogni strumento ha il suo pannello** di impostazioni, che si apre solo quando lo strumento è scelto (Nico 21/12
  06:58). Stessi nomi e misure della Bottega: raggio in cm, forza 0..1, profilo morbido/netto/a punta, simmetria.
- **Sui corpi si amalgama** (Nico 21/12 07:00): le forme si fondono (pennelli Stendi e Amalgama, passata d'amalgama
  della ricetta), salvo le masse segnate «passaggio netto».
- **Le correzioni di Nico non sono un esempio di metodo** (Nico 21/12 07:07): valgono per quel modello; lo scultore
  impara da lui solo quando lo dice.
- Ogni pennellata è un dato (`Pennellata`): lo stesso che Claude può mandare per script. Lo specchio si fa sui dati.
- La pagina disegna e chiama azioni per nome (`window.scultura`); il disco e le regole dello scultore stanno nel
  programma (`src/laboratorio/`); il campo e la superficie nel motore (`src/motore/`, funzioni pure, anche in prova).
- Ogni errore ha un codice fisso: `BS-nnnn` quelli del Banco di scultura (`src/laboratorio/errori.ts`), `BC-nnnn`
  quelli della base comune; nessun errore ingoiato.
- Ogni pezzo nuovo: specifica in `specifiche/`, prove sul vero (caso normale, limite, errore), scheda in `schede/`.
- I dati stanno in cartelle sue (`sculture/SCU-nnnn/`, `registro.jsonl`), mai in quelle del Banco o della Bottega.
- Quando Nico deve lanciare un comando su Windows: il comando PowerShell completo, con percorsi assoluti.

## Prove

Dalla cartella `programmi/banco-scultura`: `npm ci`, poi `npm test` (prove del Banco di scultura e della base
comune) e `npm run typecheck`. `npm run avvia` apre la finestra; i dati vanno in `Documenti\Banco di scultura` (o
nella cartella della variabile `SCULTURA_DATI`).

## Come risponde Claude allo scultore

Quello che le regole non capiscono resta in `sculture/SCU-nnnn/chat.json` con `perClaude: true`. Claude lo legge da
lì, scrive la versione nuova con l'azione `scultura.salvaVersione` (da: `claude`) e la spiega con `scultura.nota`.
Per ora lo fa a mano dal pc2; il collegamento diretto è un pezzo futuro.

## Cosa c'è

| Pezzo | Stato | Dove |
|---|---|---|
| Motore: campo a griglia, masse, pennelli, superficie, «Trasforma in ricetta» | prima versione, prove verdi | `src/motore/`, `schede/motore.md` |
| Archivio delle sculture, versioni, chat, regole dello scultore, azioni | prima versione, prove verdi | `src/laboratorio/`, `schede/archivio.md` |
| Finestra: masse, versioni, 20 strumenti coi loro pannelli, chat, misure | prima versione | `src/programma/`, `src/pagina/`, `schede/pagina.md` |
| Tavolo dei modelli: più modelli nella stessa finestra in fila (.glb .gltf .obj .stl, anche a più file), cartelle dei modelli studio, più finestre insieme ognuna col suo tavolo (Ctrl+N), cartella dei dati da `impostazioni.json` | 0.2.0, prove verdi | `src/laboratorio/tavolo.ts`, `src/pagina/tavolo.ts`, `schede/tavolo.md` |
| Busto d'esempio (ricetta) | fatto | `esempi/busto.json` |
| Modelli nuovi (blocco o sfera, simmetrici o liberi) da fondere o tenere separati; «Scolpisci» un modello importato (diventa argilla); «Aggiungi una massa»; pennello visibile in tutta la vista | 0.4.0, prove verdi | `src/laboratorio/modelli.ts`, `src/motore/volume.ts`, `src/motore/griglia.ts`, `schede/tavolo.md` |
| Libreria dei modelli su D: (originali e studio, per tipo): anteprime, voti, commenti su punti, archivio; versione a livelli dei modelli divisi dal dissettore | 0.5.0, prove verdi | `src/laboratorio/libreria.ts`, `src/pagina/libreria.ts`, `schede/libreria.md` |
| Bozza sul disco a ogni modifica, Annulla anche dopo un riavvio, avviso fisso «⚠ Non salvato» | 0.5.0, prove verdi | `src/pagina/bozza.ts`, `src/laboratorio/archivio.ts`, `schede/archivio.md` |
| Aggiornamento all'apertura dall'icona e icona ocra dei banchi (base comune); sul PC serve `%APPDATA%\banco-scultura\aggiornamento.json` = `{ "sorgente": "<copia del repository>", "programma": "programmi/banco-scultura" }` | 0.5.2 | `src/programma/principale.ts`, `costruisci.mjs` |
| Ricette a solidi con manifold-3d («solidi/1»: cubi, cilindri, sfere, estrusioni, torni, unioni, sottrazioni, scafi): solidi esatti per armi, armature, oggetti, scritti in libreria come .glb a pezzi | 0.6.0, prove verdi | `src/laboratorio/solidi.ts`, `src/pagina/solidi.ts`, `schede/solidi.md`, `esempi/spada.solidi.json` |
| Convertitore: ogni file 3D (.blend .fbx .obj .stl .gltf .dae .ply .abc .usd) entra come .glb nostro accanto all'originale, una volta sola (Blender di impostazioni.json, `_conversioni.json` nella cartella) | 0.6.0, prove verdi | `src/laboratorio/convertitore.ts`, `script/converti.py`, `schede/tavolo.md` |
| Pennelli direttamente sui modelli importati del tavolo (Nico 21/12: «non modificano ma fanno ruotare il modello»): tutti i pennelli tranne la proboscide, estrusore e Stira sui vertici del modello, anche a più pezzi (destro, sinistro, fondo) e con lo specchio sul suo centro; fessure fra i pezzi senza far girare la vista; Ctrl+Z; il ritocco si salva da solo in `<dati>/ritocchi/<TAV>-<MOD>/` (ultimi 5), l'originale non si tocca, «↺ Originale» ci torna (BS-0020) | 0.7.0, prove verdi | `src/motore/maglia.ts`, `src/pagina/maglia.ts`, `src/pagina/gesti.ts`, `schede/tavolo.md` |
| `finestra.foto` senza tavolo fotografa la scheda davanti | 0.8.6, prove verdi | `src/programma/lavoro-diretto.ts` |
| Chat del tavolo senza scultura (`tavolo.chat`, `tavolo.scrivi`, `<dati>/tavoli/TAV-nnnn.chat.json`, le legge Claude); puntina e freccia sui modelli importati col nome del modello; ritocco salvato 0,7 s dopo ogni modifica; la scheda si chiude senza chiedere se la bozza è già sul disco; ✕ della scheda dalla base comune (PR 304); «↷ Ripeti» (Ctrl+Y, Ctrl+Maiusc+Z) per gesti sui modelli e modifiche della scultura; testo dell'interfaccia non selezionabile (solo campi e chat), Ctrl+A spento fuori dai campi | 0.8.7, prove verdi | `src/laboratorio/tavolo.ts`, `src/pagina/chat.ts`, `src/pagina/gesti.ts` |
| Cronologia delle azioni sotto gli attrezzi (`src/pagina/cronologia.ts`): ultime 10 (localStorage `scultura.cronologia`), clic = torna lì, «✕» = toglie solo quel gesto sui modelli (spostamento sottratto; avviso giallo se le azioni dopo toccano gli stessi punti), linguette per strumento, numerini sugli attrezzi | 0.8.8, prove verdi | `src/pagina/cronologia.ts`, `src/pagina/maglia.ts` |
| Avviso di chiusura della base comune (`registraLavoroNonSalvato`: ritocchi in attesa e bozza, «Salva tutti») e copie datate dei dati (`avviaCopieDatate`, porta esclusa; uscita unica `esci()` che aspetta la copia) | 0.8.9, prove verdi | `src/pagina/pagina.ts`, `src/programma/principale.ts` |
| Cronologia dalla base comune (`comune/src/pagina/cronologia.ts`, PR 315): qui solo l'aggancio; i gesti sui modelli portano le celle di 5 cm toccate (`tocca`) per l'avviso giallo | 0.8.10, prove verdi | `src/pagina/cronologia.ts` |
| Movimento WASD nella vista dalla base comune (`muoviConWasd`, PR 318; Q/E giù e su, Maiusc ×3, tasti in localStorage `scultura.wasd`); nessun attrezzo usa quei tasti | 0.8.11, prove verdi | `src/pagina/pagina.ts` |
| Avvisi a Claude dalla base comune (PR 328): ogni nota della chat del tavolo entra nella coda `<dati>/avvisi/coda/` e parte verso la casella con scheda, modello, punto e foto piccola; stato sotto la chat (`tavolo.avvisi`); spenti finché `impostazioni.json` non ha `avvisi: true` e `casella {indirizzo, chiave}` | 0.9.0, prove verdi | `src/laboratorio/tavolo.ts`, `src/programma/principale.ts`, `src/pagina/chat.ts` |
| Cartella dei dati più robusta: impostazioni.json letto anche col BOM e riprovato per 1,5 s prima di cedere a Documenti; diario `%APPDATA%\\banco-scultura\\avvio.log` (userData, cartella di lavoro, riga di comando, da dove vengono i dati). Nato da un avvio WMI finito su Documenti, vuoto | 0.9.1, prove verdi | `src/programma/cartella-dati.ts`, `src/programma/principale.ts` |
| «Altre cartelle di modelli» salta le cartelle archiviate nella libreria e le loro sottocartelle (Nico 21/12: archiviare = non vederle più lì) | 0.8.5, prove verdi | `src/laboratorio/tavolo.ts` |
| All'avvio le schede si aprono senza aspettarsi l'una con l'altra: una scheda lenta (o la finestra a icona) non blocca più le altre né la porta di Claude | 0.8.4, prove verdi | `src/programma/principale.ts` |
| Le schede vengono dalla base comune (`comune/src/schede.ts`, PR 292), uguali in tutti i banchi; tolte le copie del banco. Chiudendo la finestra le schede aperte restano ricordate | 0.8.3, prove verdi | `src/programma/principale.ts`, `src/programma/ponte-schede.ts`, `costruisci.mjs` |
| Tanti modelli in fila (es. 9 corpi a braccia aperte, ~12 m) non spariscono più: il piano lontano della camera si allarga con l'inquadratura | 0.8.2, prove verdi | `src/pagina/tavolo.ts` |
| Animazioni dei modelli .glb (Nico 21/12, archetipi animabili): tendina «Animazione» per modello (riposo + le sue clip) e «Animazione per tutti» in sincronia; i glb senza materiale (metallo pieno di riserva) non escono più neri | 0.8.1, prove verdi | `src/pagina/animazioni.ts`, `src/pagina/tavolo.ts` |
| Tavoli in SCHEDE dentro una finestra sola, come un browser (Nico 21/12): striscia in cima con nome del tavolo, ✕, +, trascina, doppio clic rinomina, Ctrl+Tab/Ctrl+1…9/Ctrl+W/Ctrl+T; le schede si riaprono all'avvio; la porta apre i set come schede col nome (`finestra.apri {tavolo, nome}`, `tavolo.nome`) | 0.8.0, prove verdi | `src/laboratorio/tavolo.ts` (schede ora in comune), `schede/tavolo.md` |
| «Archivia» sulla scultura del tavolo (Nico 21/12): non compare più nel banco, i file restano (`archiviata` nella scheda, `scultura.archivia`, anche per riportarla); il tavolo può restare senza scultura e all'avvio non si crea più il busto d'esempio da solo | 0.7.1, prove verdi | `src/laboratorio/archivio.ts`, `src/pagina/pagina.ts`, `src/pagina/tavolo.ts` |
| Esportazione per la Bottega (.glb con `_PEZZO`, UV) | da fare (prossimo pezzo) | concordato col thread della Bottega il 21/12 |
| Porta per il lavoro diretto di Claude (comandi, foto delle finestre) e cassetto degli script Python e Blender | 0.3.0, prove verdi | `src/laboratorio/porta.ts`, `src/laboratorio/script.ts`, `src/programma/lavoro-diretto.ts`, `script/`, `schede/porta.md` |
| Griglia più fine sul pc2 | più avanti | |
| Pennello con stampo, gabbia delle proporzioni | più avanti | |
