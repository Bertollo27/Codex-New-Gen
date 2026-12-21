# Bottega di pittura (PRG-0011)

Programma a sé per Windows dove stanno **solo gli stili di pittura che Nico ha validato**: si aggiungono, si tolgono,
si regolano a profili e si applicano ai modelli 3D. Più avanti, qui, i pennelli per dipingere a mano coi nostri stili.
Istruzioni per chi ci lavora (persona o assistente).

Segue il metodo **VibeRight** (skill `viberight`): comandamenti, regole e passaporto stanno lì e non si copiano qui.

## Profilo del progetto

| Voce | Valore |
|---|---|
| Proprietario | Nico, in chat con Claude; conferme esplicite con card |
| Lingua e unità | Italiano per risposte, commenti, commit e interfaccia; metri e centimetri |
| Dominio | Tenere gli stili validati come pacchetti congelati con codice fisso, regolarli a matrioska e applicarli ai modelli 3D in modo ripetibile |
| Laboratori e bottega | Gli stili si **sperimentano** nei thread di prova (fine line, Arcane, tecniche pittoriche, stili impostabili); qui entrano solo col sì di Nico, come pacchetto `bottega-stile/1`. Qui non si sperimenta (Nico 20/12/2026) |
| Base comune | Stessa base del Banco di Dissezione (PRG-0010), così i due programmi si possono fondere (Nico 20/12/2026). La base sta in `programmi/comune/` (disco, firme, errori comuni BC-, risposte, chiamata della pagina) e la scrive solo il thread del Banco: la Bottega la importa e non ne fa copie; un cambio si chiede a quel thread |
| Slegato da NG | Vive in `programmi/` del repository di NG ma non importa nulla da NG né NG da lei |
| Linguaggio e piattaforma | TypeScript; Electron 45 (finestra) + Node (catalogo); esbuild; installatore NSIS con electron-builder; gli stili girano con Python e Blender sul PC di Nico |
| Macchina di collaudo | pc2 (GTX 1060 6 GB, 16 GB RAM, Windows 10) |
| Obiettivi | clic che risponde entro 0,1 s, azioni entro 0,2 s, lavori lunghi col segno d'attesa e in sottofondo; righe per file max 400 |

## Regole di sempre

- Uno stile entra solo con la **decisione di Nico** scritta nel pacchetto (chi, quando, frase). Entra congelato: una
  versione in bottega non cambia mai; un cambiamento è una versione nuova.
- **Togliere non cancella**: lo stile resta in archivio con tutte le versioni e si rimette con un clic.
- Ogni stile ha un **codice fisso** `STL-nnnn` e ogni voce un codice fisso: il programma trova tutto per codice.
- Impostazioni a **matrioska**: profilo dello stile → profilo di ogni blocco → voce per voce; «Valori di base» e
  «Spento» ci sono sempre, gli altri predefiniti vengono dal pacchetto, quelli di Nico si salvano con un nome.
- La pagina disegna e chiama azioni per nome; la logica e il disco stanno nel programma (`src/catalogo/`).
- Ogni errore ha un codice fisso: `BP-nnnn` quelli della Bottega (`src/catalogo/errori.ts`), `BC-nnnn` quelli della base comune; nessun errore ingoiato.
- Ogni pezzo nuovo: specifica in `specifiche/`, prove sul vero (caso normale, limite, errore), scheda in `schede/`.
- I dati della Bottega stanno in cartelle sue (`stili/`, `profili/`, `lavori/`, `in-arrivo/`, `storico/`, `copie-datate/`, `catalogo.json`,
  `registro.jsonl`), mai in quelle del Banco.
- Quando Nico deve lanciare un comando su Windows: il comando PowerShell completo, con percorsi assoluti.

## Prove

Dalla cartella `programmi/bottega-pittura`: `npm ci`, poi `npm test` (prove della Bottega e della base comune) e `npm run typecheck`. `npm run avvia` apre la
finestra; i dati vanno in `Documenti\Bottega di pittura` (o nella cartella della variabile `BOTTEGA_DATI`).
Prova nella finestra vera: `xvfb-run -a node prove/annulla-finestra.cjs <programma> <pacchetto> <cartella dati vuota>` (Playwright).

## Cosa c'è

| Pezzo | Stato | Dove |
|---|---|---|
| Catalogo degli stili (porta, togli, rimetti, versioni, in arrivo) | prima versione, prove verdi | `src/catalogo/catalogo.ts`, `pacchetto.ts`, `specifiche/001-catalogo.md`, `schede/catalogo.md` |
| Profili a matrioska (risolvi, salva, cancella) | prima versione, prove verdi | `src/catalogo/profili.ts` |
| Finestra (Electron): elenco, in arrivo, esempi, impostazioni | prima versione | `src/programma/`, `src/pagina/` |
| Aggancio alla base comune | fatto | `../comune/src/` |
| Salvataggi e annulla (copia a ogni modifica, ultime 20, «↶ Annulla»/Ctrl+Z e «↷ Ripeti»/Ctrl+Y anche dopo una chiusura, avviso «⚠ Non salvato») | 0.2.0, prove verdi | `src/catalogo/storico.ts`, `specifiche/002-storico.md` |
| Aggiornamento all'apertura dall'icona e icona dei banchi in blu (base comune, `aggiorna.ts` e `icona.ts`) | 0.3.0 | `src/programma/principale.ts`, `costruisci.mjs`; sul PC serve `%APPDATA%\bottega-pittura\aggiornamento.json` |
| Schede come un browser (Bottega + uno stile per scheda, le altre schede rileggono, riaperte al riavvio) | 0.4.0, prova nella finestra | `src/programma/principale.ts`, `specifiche/003-schede.md`, `prove/schede-finestra.cjs` |
| Avviso di chiusura col conto del non salvato e copie datate (ogni ora e alla chiusura, 7/30 giorni) | 0.6.0, prova nella finestra | `src/programma/principale.ts`, `src/pagina/pagina.ts`, `specifiche/002-storico.md`, `prove/non-salvato-finestra.cjs` |
| Applica a un modello (lavori firmati, mai ricalcolati) | da fare (prossimo pezzo) | |
| Pennelli per dipingere a mano | più avanti | |
