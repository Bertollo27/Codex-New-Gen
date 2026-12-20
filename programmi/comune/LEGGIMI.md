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
| `forme.ts` | `Fascicolo`, `VoceSalvata`, `Analisi`, `FileIncamerato`, `Approvazione`, `StatoCatena`, `StatoVoce`, `RigaElenco`, `Voce` |
| `catena.ts` | `DefCatena`, `DefVoce`, `ordine`, `approvata`, `statoCatena` |
| `fascicolo.ts` | `Archivio`, `Contesto`, `apri`, `leggi`, `elenco`, `salva`, `leggiVoce`, `catena`, `approva`, `registra`, `cartella`, `fileFascicolo`, `ora` |
| `libreria.ts` | `incamera(ctx, percorso, opzioni)`, `fileModello`, `restituisci`, `OpzioniLibreria`, `Incamerato` |
| `azioni.ts` | `oggetto`, `testo`, `numero`, `VOCE`, `azioniFascicolo(spazio, prefisso)`, `esegui(azioni, ctx, nome, dati)`, `Azioni` |
| `pagina/chiama.ts` | `chiama(f, { attesa, avvisa })` col segno d'attesa dopo 0,6 s (`ATTESA_MS`) |

Sul disco ogni programma ha la sua cartella dati; dentro, `fascicoli/<codice>/{fascicolo.json, analisi/<voce>.json,
registro.jsonl, modello/}`. Lo stesso file ha lo stesso codice in ogni programma che usa lo stesso prefisso (`bd` per i
modelli 3D): così un lavoro della Bottega si aggancia al modello del Banco.

## Prove

`npm test` qui (solo Node 22.18 o più, nessuna installazione) oppure dal Banco, che prova anche questa base e ne fa il
typecheck (`npm test`, `npm run typecheck` in `programmi/banco-dissezione`).
