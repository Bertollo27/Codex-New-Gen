# Base comune dei programmi a sé

Base su cui stanno i programmi a sé di NG che Nico vuole poter **fondere** (Nico 20/12/2026): il **Banco di Dissezione**
(`programmi/banco-dissezione`, PRG-0010) e la **Bottega di pittura**. Le funzioni dei programmi sono diverse; la base
è la stessa, così i dati e il modo di salvarli coincidono.

Segue il metodo **VibeRight** (skill `viberight`) col profilo del Banco (`../banco-dissezione/LEGGIMI.md`): italiano,
TypeScript strict, Node 22 (prove con `node --test`), niente dipendenze, nessun import da NG né da un programma.

## Regole

- **La scrive solo il thread del Banco.** Un altro programma che ha bisogno di un cambio lo chiede a quel thread;
  nessuna copia della base dentro un programma.
- Niente Electron, niente three, niente pagine di un programma: solo Node (`node:fs`, `node:crypto`, `node:path`) e,
  in `src/pagina/`, solo il browser.
- Ogni programma si porta: il suo `catena.json`, il suo **Archivio** (prefisso dei codici, formato del file), le sue
  azioni con lo stesso spazio di nomi, i suoi codici d'errore (BD- Banco, BP- Bottega) e il suo codice «interno».
- Ogni cambio qui passa dalle prove di tutti i programmi che la usano.

## Cosa c'è (`src/`)

| File | Cosa dà |
|---|---|
| `errori.ts` | `ErroreComune(messaggio, codice)`, `CODICI_COMUNI` (BC-0001…0012), `FORMA_CODICE` |
| `risposta.ts` | `Risposta<T>`, `rispondi(f, interno)`, `rispondiAsync(f, interno)` |
| `firme.ts` | `jsonStabile`, `sha256`, `improntaDati`, `firmaVoce`, `codiceDaImpronta(impronta, prefisso = 'bd')`, `formaCodice(prefisso)` |
| `disco.ts` | `scriviJson` (atomica), `leggiJson`, `aggiungiRiga`, `esiste`, `improntaFile`, `copiaControllata`, `fileDi`, `copiaCartella` |
| `storico.ts` | `scriviConStorico(file, dati, cartellaStorico, quante)`, `annullaFile(file, cartellaStorico, cosa)`, `ripetiFile(file, cartellaStorico, cosa)` (↷ Ripeti, Nico 21/12: ciò che l'annulla toglie va in `<storico>/ripeti/`, un salvataggio nuovo lo svuota; BC-0013 «niente da ripetere»), `quanteVersioni`, `quanteDaRipetere`, `svuotaRipeti`, `versioni`, `ultimaVersione`, `STORICO` (20). Nel fascicolo `ripristina`/`ripeti`, azioni `<spazio>.annulla` e `<spazio>.ripeti` (dicono `restano` e `ripeti`). Nomi comuni in tutti i banchi: «↶ Annulla» Ctrl+Z, «↷ Ripeti» Ctrl+Y o Ctrl+Maiusc+Z |
| `aggiorna.ts` | AGGIORNAMENTO IN SOTTOFONDO (Nico 24/12: «le installazioni sono molto lente»; portatile: 2 min 18 s di attesa, quasi tutta compressione NSIS). `avvioConAggiornamento({ app, BrowserWindow }, nome, colore, icona)` in `app.whenReady()` risponde subito false: la finestra si apre sempre. Dopo 45 s `preparaInSottofondo` a bassa priorità (figli compresi): legge `aggiornamento.json` in userData `{ sorgente, programma, ramo?, spento? }`, git fetch, se `origin/main` ha una versione più nuova → ff-only, `npm ci` se cambia il lock, poi `npm run pacchetto` (electron-builder `--win dir`, niente compressione) e robocopy /MIR in `<cartella installata>.nuova`; uno script PowerShell lanciato con WMI (fuori dal «job» di Windows) aspetta la chiusura del programma e dei processi d'aiuto e scambia le cartelle con due Move-Item (la vecchia diventa `.vecchia`; se il secondo spostamento fallisce si rimette la vecchia: il programma di prima resta sempre apribile). Senza script «pacchetto» o con la cartella non scrivibile: `npm run installatore` e installazione silenziosa alla chiusura, senza riaprire. Già preparata e non scambiata (programma riaperto prima): si rilancia solo lo script. Restano gli ultimi 2 Setup. Tutto in `aggiornamento.log`; versione fallita non riprovata per 6 ore. Prima dell'unione i file rigenerati tracciati e cambiati (`__pycache__`, `.pyc`) si rimettono com'erano: una modifica vera invece ferma l'aggiornamento. Se c'è una versione nuova che non si è potuta preparare, ogni pagina aperta mostra un cartellino rosso col perché (24/12: un git pull bloccato teneva un banco sulla versione vecchia in silenzio). `--senza-aggiornare` salta. |
| `icona.ts` | L'icona dei banchi: stesso simbolo (banco da lavoro e gemma), colore per programma da `COLORI_BANCHI`; `scriviIcone(colore, cartella)` → `icona.ico` (16-256) e `icona.png` (256) |
| `forme.ts` | `Fascicolo`, `VoceSalvata`, `Analisi`, `FileIncamerato`, `Approvazione`, `StatoCatena`, `StatoVoce`, `RigaElenco`, `Voce` |
| `catena.ts` | `DefCatena`, `DefVoce`, `ordine`, `approvata`, `statoCatena` |
| `fascicolo.ts` | `Archivio`, `Contesto`, `apri`, `leggi`, `elenco`, `salva`, `leggiVoce`, `catena`, `approva`, `registra`, `cartella`, `fileFascicolo`, `ora` |
| `libreria.ts` | `incamera(ctx, percorso, opzioni)`, `fileModello`, `restituisci`, `OpzioniLibreria`, `Incamerato` |
| `azioni.ts` | `oggetto`, `testo`, `numero`, `VOCE`, `azioniFascicolo(spazio, prefisso)`, `esegui(azioni, ctx, nome, dati)`, `Azioni` |
| `schede.ts` | Le SCHEDE stile browser (Nico 21/12, nate nel banco di scultura): `new Schede({ BrowserWindow, WebContentsView, dialog, ipcMain }, { titolo, colore, icona, preloadPagina, preloadStriscia, pagina (file o indirizzo), striscia, parametro?, query?, nome, codice?, dettagli?, ricorda?, nuova, rinomina?, chiusa?, allaChiusura })`: un'unica finestra, una WebContentsView per scheda (solo quella davanti si vede), `apri(chiave, davanti?)`, `attiva`, `chiudi` (prima il conto del lavoro non salvato, vedi `chiusura.ts`), `di`, `tutte`, `aperte`, `aggiorna`; tasti Ctrl+Tab, Ctrl+1…9, Ctrl+T, Ctrl+W; chiusa la finestra intera le schede restano ricordate; anche la chiusura della finestra passa dal conto del lavoro non salvato |
| `chiusura.ts`, `pagina/chiusura.ts` | AVVISO DI CHIUSURA (Nico 22/12, dopo i punti di Vulkaros persi): prima di chiudere una scheda o tutta la finestra compare il conto degli elementi non salvati, pagina per pagina, con «Salva tutti», «Continua senza salvare», «Annulla». La pagina si registra con `registraLavoroNonSalvato({ conto, salvaTutto })`; il programma la interroga con `primaDiChiudere(dialog, finestra, pagine)` (le Schede lo fanno da sole). Se «Salva tutti» non riesce lo dice e chiede di nuovo: mai chiusura in silenzio |
| `copie.ts` | COPIE DATATE (Nico 22/12): `avviaCopieDatate(dati, { escludi }, registro?)` fa una copia ogni ora di lavoro e una alla chiusura (`allaChiusura()` va atteso prima di uscire) in `<dati>/copie-datate/AAAA-MM-GG_HH-MM_<motivo>/`. Solo i file cambiati si copiano, gli uguali si collegano alla copia precedente (collegamento fisso, zero spazio); se nulla è cambiato non nasce una copia. Tutte per 7 giorni, poi l'ultima di ogni giorno fino a 30; durate, ore e limiti in `copie-datate/regole.json`. Formato dell'indice `copia-datata/1` |
| `pagina/cronologia.ts` | CRONOLOGIA DELLE AZIONI (Nico 21/12 23:56, nata nel banco di scultura PR 308): `new Cronologia(contenitore, { annulla, ripeti, togli? }, { chiave, nomeAttrezzo?, pulsanti? })`; il banco chiama `nuova(attrezzo, nome, { tocca, togliibile })` a ogni passo che entra nella sua pila, `annullata()`/`rifatta()` a ogni annulla/ripeti, `svuota()` quando la pila si azzera. Clic su una voce = torna a subito dopo; ✕ = toglie solo quella (gialla e secondo clic se le dopo toccano le stesse cose); linguette per strumento; numerini e puntino sui pulsanti degli strumenti. Lo stile entra come foglio costruito (adoptedStyleSheets), che la regola `style-src 'self'` delle pagine lascia passare |
| `avvisi.ts`, `pagina/avvisi.ts` | AVVISI DELLE NOTE (Nico 22/12: note e chat dei banchi avvisano Claude da sole): `new Avvisi(dati, () => impostazioniAvvisi(imp), fetch?)`, `metti(nota)` (in coda su disco in `<dati>/avvisi/coda/<id>.json`), `avvia()` (ritenta ogni minuto, pausa per nota da 30 s a 1 ora), `elenco()`, `segna(id, 'letta'\|'risposta', testo?)`. Spedisce alla posta della casella (`POST <indirizzo>/v1/master/posta`, al massimo 50 voci per volta) voci `{ id, tipo: 'banco', voce: 'banco/<banco>/<scheda>', titolo, banco, scheda, testo, modello?, punto?, freccia?, foto?, rispondiA? }`; la foto (webp piccola) si toglie se la voce supera 19.000 caratteri. Interruttore e chiave in `impostazioni.json` in userData: `{ "avvisi": true, "casella": { "indirizzo": "https://…", "chiave": "<campagna>.<chiave>" } }`, spento di base; la chiave non va mai su disco nelle note né nei messaggi. Stati in_attesa → inviata → letta → risposta (letta/risposta li segna chi riceve: la casella oggi non le rimanda). La pagina disegna lo stato con `mostraAvvisi(el, note, acceso)` |
| `pagina/wasd.ts` | SPOSTARSI CON WASD (Nico 22/12): `muoviConWasd({ chiave, camera: camera.position, guardato: orbita.target, aggiorna, attiva? })`. W/S avanti e indietro in piano dove guarda la camera, A/D di lato, Q/E giù e su, Maiusc ×3; camera e punto guardato si spostano insieme; velocità in proporzione alla distanza dal punto guardato. Tasti (KeyboardEvent.code) e velocità in localStorage `<chiave>.wasd`. Non scatta scrivendo in un campo né con Ctrl/Alt/Cmd |
| `pagina/zoom.ts` | ZOOM A BARRA (Nico 24/12: «vorrei avere lo zoom a barra»): `barraZoom({ contenitore, chiave, camera: camera.position, guardato: orbita.target, aggiorna, grandezza, ascolta })`. Barra sottile e semitrasparente sul lato destro della vista (in alto vicino, in basso lontano, + e − ai capi), scala logaritmica sulla grandezza del modello, si avvicina verso il punto guardato tenendo la direzione. Segue ogni spostamento della camera (`ascolta` dopo ogni disegno). Con `rotella` (la tela della vista) la rotella zooma a passo fisso, sempre il più veloce (Nico 24/12), e chi chiama spegne lo zoom dell'orbita (`enableZoom = false`). Capi in localStorage `<chiave>.zoom` `{ vicino, lontano }` in frazioni della grandezza. Stile come foglio costruito |
| `schede-ponte.ts` | `esponiStriscia(contextBridge, ipcRenderer)`: il ponte della striscia (un file di una riga nel programma) |
| `pagina/striscia/` | La striscia delle schede (html, css, ts) col colore del banco da `?colore=`; `costruisciStriscia(build, 'dist')` (in `costruisci.ts`) la mette in `dist/schede/` |
| `pagina/chiama.ts` | `chiama(f, { attesa, avvisa })` col segno d'attesa dopo 0,6 s (`ATTESA_MS`) |

Sul disco ogni programma ha la sua cartella dati; dentro, `fascicoli/<codice>/{fascicolo.json, analisi/<voce>.json,
registro.jsonl, modello/}`. Lo stesso file ha lo stesso codice in ogni programma che usa lo stesso prefisso (`bd` per i
modelli 3D): così un lavoro della Bottega si aggancia al modello del Banco.

## Prove

`npm test` qui (solo Node 22.18 o più, nessuna installazione) oppure dal Banco, che prova anche questa base e ne fa il
typecheck (`npm test`, `npm run typecheck` in `programmi/banco-dissezione`).

## Come un banco adotta le schede (Nico 21/12: «porta l'impostazione browser in tutti i banchi»)

1. `src/programma/ponte-schede.ts`: `import { contextBridge, ipcRenderer } from 'electron'; esponiStriscia(contextBridge, ipcRenderer)`.
2. `costruisci.mjs`: il ponte in `dist/ponte-schede.cjs` (cjs, come gli altri ponti) e `await costruisciStriscia(build, 'dist')`.
3. `principale.ts`: al posto della finestra `new Schede({ BrowserWindow, WebContentsView, dialog, ipcMain }, { titolo, colore: COLORI_BANCHI['<programma>'], … })`, poi `apri(chiave)` per ogni cosa aperta; i dialoghi col genitore `schede.w`.
4. Pagina: legge la sua chiave (e i suoi parametri) da `location.search`; registra il lavoro non salvato con `registraLavoroNonSalvato` (`pagina/chiusura.ts`): `conto()` = ciò che non è sul disco (anche i salvataggi automatici ancora in attesa), `salvaTutto()` = salva subito.
5. Regola (pc2 21/12): nella striscia ogni pulsante dentro una scheda agisce al `mousedown` e ferma la risalita, perché il mousedown sulla scheda la porta davanti e la striscia si ridisegna prima del `click` (la ✕ non chiudeva).
6. Prove nella finestra: la prima finestra è la striscia, la pagina è fra `app.context().pages()`; i tasti veri con `webContents.sendInputEvent` (quelli di Playwright non passano da `before-input-event`).

## Come un banco adotta aggiornamento e icona (Nico 21/12)

Per lo scambio veloce il banco aggiunge in package.json lo script `"pacchetto": "node scarica-risorse.mjs && node costruisci.mjs && electron-builder --win dir"` (o l'equivalente del suo `installatore` con `--win dir`); senza, l'aggiornamento resta in sottofondo ma installa col Setup alla chiusura.

1. `costruisci.mjs`: `scriviIcone(COLORI_BANCHI['<programma>'], 'dist')` dopo aver pulito `dist/`.
2. `package.json`: `"build": { "win": { "icon": "dist/icona.ico", "signExecutable": false } }` (NON `signAndEditExecutable: false`: salta anche la scrittura dell'icona nell'eseguibile, pc2 21/12); la scorciatoia sul desktop già c'è (`createDesktopShortcut`).
3. `principale.ts`: `app.whenReady().then(async () => { if (await avvioConAggiornamento({ app, BrowserWindow }, '<Nome>', COLORI_BANCHI['<programma>'], join(import.meta.dirname, 'icona.png'))) return; …finestra… })` e `icon:` nelle finestre.
4. Sul PC: `%APPDATA%\<nome del pacchetto>\aggiornamento.json` = `{ "sorgente": "<copia del repository>", "programma": "programmi/<programma>" }` (lo scrive chi installa).
