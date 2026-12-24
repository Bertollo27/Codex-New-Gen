# Banco di Dissezione (PRG-0010)

Programma a sé per Windows che smonta i modelli 3D esterni in scheletro, pezzi, strati e materiali. È la versione
**definitiva** del Banco; il Banco nel browser è il **cantiere**. Istruzioni per chi ci lavora (persona o assistente).

Il Banco segue il metodo **VibeRight** (skill `viberight`): comandamenti, regole e passaporto stanno lì e non si
copiano qui. Si apre il mestiere che serve (`rifinisci` per ogni pezzo che arriva dal cantiere).

## Profilo del progetto

| Voce | Valore |
|---|---|
| Proprietario | Nico, in chat con Claude; conferme esplicite con card |
| Lingua e unità | Italiano per risposte, commenti, commit e interfaccia; metri e centimetri |
| Dominio | Smontare modelli 3D esterni (umanoidi per primi) in scheletro, pezzi, strati e materiali, con passi scriptati alternati al controllo di Nico, in modo replicabile |
| Linguaggio e piattaforma | TypeScript; Electron 45 (finestra) + Node (archivio), three.js 0.181.2 come il cantiere; esbuild; installatore NSIS con electron-builder; PC Windows di Nico |
| Cantiere e definitivo | **Cantiere** = il Banco nel browser (artifact, la frontiera di sviluppo di Nico, scritto dal suo thread). **Definitivo** = questo programma: entra solo ciò che Nico ha validato nel cantiere, riscritto pulito, un pezzo alla volta (Nico 20/12/2026) |
| Slegato da NG | Vive nella cartella `programmi/` del repository di NG (Nico 20/12 21:19, come il riconoscitore PRG-0009) ma non importa nulla da NG né NG da lui (Nico 20/12 21:11: anche NG nel browser è un cantiere); si parlano solo con file (`.banco.json`) |
| Macchina di collaudo | pc2 (GTX 1060 6 GB, 16 GB RAM, Windows 10) |
| Obiettivi | clic che risponde entro 0,1 s, azioni entro 0,2 s, lavori lunghi col segno d'attesa e in sottofondo; righe per file max 400 |

## Regole di sempre

- La pagina disegna e chiama azioni per nome da un solo punto; la logica sta nel programma (`src/archivio/`, poi i pezzi).
- Ogni dato calcolato si salva **una volta** nel fascicolo del modello, con la sua firma (ingressi, versione del calcolo,
  parametri, impronta dei dati): niente salvataggi nella pagina, niente ricalcoli inutili.
- Il modello si riconosce dall'impronta del contenuto, mai dal nome del file.
- Ogni errore ha un codice fisso (BC- della base comune, BD- del Banco in `src/archivio/errori.ts`); nessun errore ingoiato.
- La parte generica (disco, firme, fascicolo, catena, libreria, azioni, risposte) sta nella **base comune**
  `programmi/comune/`, condivisa con la Bottega di pittura perché i due programmi si possano fondere (Nico 20/12/2026).
  La base la scrive solo il thread del Banco; qui resta solo ciò che è del Banco (catena.json, formati 3D, ponte col cantiere).
- Ogni pezzo nuovo: specifica in `specifiche/`, prove sul vero (caso normale, limite, errore), scheda in
  `schede/`, passaporto verde.
- Asset esterni solo con licenza ammessa e credito; modelli di studio di Nico mai nel repository.
- Quando Nico deve lanciare un comando su Windows: il comando PowerShell completo, con percorsi assoluti.

## Prove

Dalla cartella `programmi/banco-dissezione`: `npm ci`, poi `npm test` e `npm run typecheck` (provano anche la base comune).
`npm run risorse` scarica alla fonte i file grandi (modello delle pose, `risorse.json`, impronta controllata);
`prove/scheletro-vero.cjs` prova lo scheletro su un modello vero contro uno scheletro di riferimento. `npm run avvia` apre la
finestra; i dati vanno nella cartella scritta in `impostazioni.json` della cartella del programma per l'utente (in `%APPDATA%`) (`{"dati": "D:\\Banco di Dissezione"}`, sul pc2 dal 21/12), altrimenti in `Documenti\Banco di Dissezione` (la variabile `BANCO_DATI` vince su tutto, per le prove).

## Cosa c'è

| Pezzo | Stato | Dove |
|---|---|---|
| Archivio dei fascicoli (salvataggio, firme, catena, cancelli, ponte col cantiere) | rifinito, prove verdi | `src/archivio/`, `specifiche/001-fascicolo.md`, `schede/archivio.md` |
| Libreria dei modelli (incamerare, restituisci) | rifinito, prove verdi | `../comune/src/libreria.ts` + `src/archivio/libreria.ts`, `specifiche/002-libreria.md` |
| Finestra (Electron): libreria, vista 3D ad argilla, catena | prima versione | `src/programma/`, `src/pagina/` |
| Schede stile browser (Nico 21/12): un modello per scheda, + = scheda con la libreria, modello già aperto = va alla sua scheda, al riavvio tornano (`<userData>/schede.json`), striscia col rosso del Banco | prove verdi | `../comune/src/schede.ts`, `src/programma/principale.ts`, `prove/schede-finestra.cjs` |
| Avviso di chiusura (Nico 22/12): chiudendo una scheda o il Banco con lavoro non sul disco (salvataggi in attesa o falliti) compare il conto degli elementi con «Salva tutti», «Continua senza salvare», «Annulla» | prove verdi | `../comune/src/chiusura.ts`, `src/pagina/pagina.ts`, `prove/non-salvato-finestra.cjs` |
| Copie datate (Nico 22/12): ogni ora di lavoro e alla chiusura in `<dati>\copie-datate`, solo i file cambiati (fuori `riconoscitore` e `modello`), 7 giorni tutte e 30 giorni l'ultima del giorno; registro in `copie-datate\registro.txt` | prove verdi | `../comune/src/copie.ts`, `src/programma/principale.ts` |
| Cronologia delle azioni (Nico 21/12): sotto «↶ Annulla / ↷ Ripeti» delle zone (scelta azzurra, numerini sugli strumenti) e dei punti (✕ toglie solo uno spostamento o un punto aggiunto, le azioni dopo restano) | prove verdi | `../comune/src/pagina/cronologia.ts`, `src/pagina/colore.ts`, `src/pagina/scheletro.ts`, `prove/cronologia-finestra.cjs` |
| WASD (Nico 22/12): W/S avanti e indietro, A/D di lato, Q/E giù e su, Maiusc più veloce, nella vista del modello | prove verdi | `../comune/src/pagina/wasd.ts`, `prove/wasd-finestra.cjs` |
| Davanti e lati dello scheletro dalle foto decisi anche dai piedi (Nico 24/12: Vulkaros col viso coperto preso dalla schiena): se le punte dei piedi vanno lontano dalla camera del davanti, il davanti è +180°; se i punti `_S` stanno a destra del modello (su × avanti), i nomi si scambiano; senza piedi chiari niente cambia | prove verdi | `src/scheletro/triangola.ts` (`orientaDaiPiedi`), `test/lati.test.ts` |
| Lati delle scansioni senza scheletro e pezzi già salvati (Nico 24/12): senza scheletro una proposta dello studio o del riconoscitore fino alla 0.7.0 si gira, dalla 0.7.1 no; una girata è segnata `lati: modello`. `gira-lati.ts controlla` dice per ogni fascicolo se i pezzi della scansione stanno dal lato giusto (con lo scheletro); `applica` (Banco chiuso, copia datata, `banco.colore`) gira solo i pezzi nati dalla scansione, una volta sola (`lati:modello` fra le applicate) | prove verdi | `src/colore/lati.ts` (`decidiLati`, `giraZone`, `controllaZone`), `src/strumenti/gira-lati.ts`, `test/lati.test.ts` |
| Copia datata degli strumenti (24/12, portatile: «Copia datata: cartella null»): se niente è cambiato dall'ultima copia (di solito quella fatta dal Banco alla chiusura) la copia non si rifà e vale l'ultima; `gira-lati.ts` e `taglio-tutti.ts` ora scrivono quale copia li protegge e si fermano se non ce n'è una con `copia.json` | prove verdi | `comune/src/copie.ts` (`copiaCheProtegge`, campo `ultima`), `comune/test/copie.test.ts` |
| Spezzato dei pezzi in «2 · Zone e pezzi» (Nico 24/12 14:47: «meno cose a schermo e più chiarezza grafica», specifica 025, 0.19.0): due schermate «🧩 Pezzi | 🛠 Strumenti»; nei Pezzi la sagoma grigia in mezza trasparenza al centro, i pezzi spenti in caselle attorno che non si toccano mai (gruppo = una casella), l'elenco dei pezzi a sinistra al posto del disegno, clic = il pezzo torna al suo posto, più pezzi accesi = un gruppo; rifinitura con pennello, gomma, colore, riga, fino ai margini e «＋ Aggiungi / − Togli dal gruppo»; «✓ Divisione finita»; negli Strumenti tutto il resto (il «💥 Esploso» della 0.17.0 è tolto) | prove verdi, prova nella finestra su Bloodrend e Ivorae | `src/pagina/esploso.ts`, `src/pagina/pezzi.ts`, `src/colore/gruppi.ts`, `src/pagina/colore.ts`, `test/esploso.test.ts`, `prove/pezzi-finestra.cjs` |
| Destra e sinistra della scansione (Nico 24/12: «sinistro» è sempre del modello, mai di chi guarda): all'ingresso di una scansione a pezzi la zona `_sx` deve stare dal lato dei punti `_S` dello scheletro (o di scheletro_foto); se tutte le coppie stanno al contrario i nomi si scambiano una volta sola con avviso, se non sono chiare avvisa, senza scheletro non decide | prove verdi | `src/colore/lati.ts`, `test/lati.test.ts` |
| Confronto fra scansione vecchia e nuova del riconoscitore (Nico 22/12: «procedi con lo script per il taglio intelligente»): `node src/strumenti/confronta-scansioni.ts <proposte vecchie> <proposte nuove> <cartella modelli> <uscita> [giro.json]`, solo lettura; per modello foto sopra la vecchia, sotto la nuova, quote di facce con un tipo vero / da classificare / mai viste, pezzi nel Banco; `tavola.html` in fila dal meglio diviso | prove verdi | `src/strumenti/confronta-scansioni.ts`, `test/taglio-tutti.test.ts` |
| Taglio nel solco su tutti i modelli (Nico 22/12), a script in due tempi: `node src/strumenti/taglio-tutti.ts "<dati>" calcola` (anche col Banco aperto: risultati, foto prima/dopo e `tavola.html` in `<dati>\taglio-nel-solco`) e poi, col Banco chiuso, `… applica` (copia datata, poi zone nuove con `banco.colore` solo se non cambiate dopo il calcolo). I pezzi grezzi mai toccati si sostituiscono, quelli di Nico restano e non perdono triangoli; si rilancia quando arrivano scansioni nuove. `… studio <cartella proposte> <cartella modelli>` fa lo stesso sui modelli studio fuori dal Banco (solo foto ed esiti); la tavola li mette in fila dal più riuscito | prove verdi | `src/colore/rifai.ts`, `src/strumenti/{taglio-tutti,foto}.ts`, `test/taglio-tutti.test.ts` |
| Installatore .exe | da fare | `npm run installatore` (su Windows) |
| Scheletro dalle foto (officina con foto e MediaPipe, triangolazione) | rifinito, prove verdi; Harley 5,2 cm di media | `src/officina/`, `src/scheletro/`, `specifiche/003-scheletro-foto.md`, `schede/scheletro-foto.md` |
| Ritocco dello scheletro (maniglia, cursori, fette con sensibilità, centro del volume, ufficiale) | rifinito, prove verdi | `src/scheletro/{sezioni,partenza,ritocco}.ts`, `src/pagina/{scheletro,fette}.ts`, `specifiche/004-ritocco-scheletro.md`, `schede/ritocco-scheletro.md` |
| Fase Colore, basi (vista, scelta per colore e Cola, pennello, gomma, zone, confronto con l'originale, lente) | rifinito, prove verdi | `src/colore/`, `src/pagina/{colore,colori,vista-colore}.ts`, `specifiche/005-colore.md`, `schede/colore.md` |
| Pattern della texture (famiglie da sole, unisci, dividi, prendi la prossima, tutte in zone) | rifinito, prove verdi | `src/colore/pattern.ts`, `src/pagina/pattern.ts`, `specifiche/006-pattern.md`, `schede/pattern.md` |
| Margini (pieghe salvate, ✏ Margini, 🪣 Fino ai margini, 〰 Linea, Cola che si ferma) | rifinito, prove verdi | `src/colore/margini.ts`, `src/pagina/margini.ts`, `specifiche/007-margini.md`, `schede/margini.md` |
| ✂ Prendi dalla fetta (lo strato intero dalla linea della fetta) | rifinito, prove verdi | `src/colore/fetta.ts`, `src/pagina/fette.ts`, `specifiche/008-prendi-dalla-fetta.md`, `schede/prendi-dalla-fetta.md` |
| Pelle e vestito dal riconoscitore a zone, pezzi del cantiere | rifinito, prove verdi | `src/riconoscitore/lavoro.ts`, `src/colore/riconoscitore.ts`, `src/pagina/riconoscitore.ts`, `specifiche/009-pelle-vestito.md`, `schede/pelle-vestito.md` |
| 🧠 Completa col riconoscitore (dalla scelta azzurra la cosa intera, a isole di pattern) | rifinito, prove verdi | `src/colore/completa.ts`, `src/riconoscitore/lavoro.ts`, `src/pagina/riconoscitore.ts`, `specifiche/010-completa.md`, `schede/completa.md` |
| Bambola di riferimento (portata nel Banco, scelta per modello, accanto nella posa dello scheletro) | rifinito, prove verdi | `src/bambola/rif.ts`, `src/bambola/riferimenti.ts`, `src/pagina/bambola.ts`, `specifiche/011-bambola.md`, `schede/bambola.md` |
| ✋ Segna a mano (scheletro da pochi clic nella vista, bambola per i punti mancanti) | rifinito, prove verdi | `src/scheletro/segnati.ts`, `src/scheletro/salva-segnato.ts`, `src/pagina/segna.ts`, `specifiche/012-segna-a-mano.md`, `schede/segna-a-mano.md` |
| Punti delle mani (🖐: 21 punti per mano dalla bambola, centro dello spessore dorso-palmo; dita della bambola che li seguono) | rifinito, prove verdi | `src/scheletro/mano.ts`, `src/bambola/mano.ts`, `src/scheletro/sezioni.ts`, `specifiche/013-mani.md`, `schede/mani.md` |
| Spezzato (bambola dentro il modello, osso per osso, regola delle coppie) e ✓ Approva il manichino | rifinito, prove verdi | `src/bambola/spezzato.ts`, `src/bambola/salva-spezzato.ts`, `src/pagina/spezzato.ts`, `specifiche/014-spezzato.md`, `schede/spezzato.md` |
| Taratura della grossezza (fette, 5° percentile, affinamento, coppie) e ⚖ Ritara | rifinito, prove verdi | `src/bambola/grossezza.ts`, `src/pagina/spezzato.ts`, `specifiche/015-grossezza.md`, `schede/grossezza.md` |
| Strati e gusci (fase «2 · Strati», sbucciare il modello) | rifinito, prove verdi | `src/strati/`, `src/pagina/strati.ts`, `specifiche/016-strati.md`, `schede/strati.md` |
| Pelle anatomica (cursori, ricette, adatta, tieni nel disegno; corpo in `corpi/`) | rifinito, prove verdi | `src/pelle/`, `src/pagina/pelle.ts`, `corpi/`, `specifiche/017-pelle.md`, `schede/pelle.md` |
| Curve di livello (isometriche sugli strati) | rifinito, prove verdi | `src/strati/curve.ts`, `src/pagina/strati.ts`, `specifiche/018-curve.md`, `schede/curve.md` |
| Interfaccia un passo alla volta (passi, libreria a scomparsa, disegno di riferimento) | prima consegna, prove verdi | `src/pagina/disegno.ts`, `src/pagina/pagina.ts`, `specifiche/019-interfaccia.md`, `schede/interfaccia.md` |
| Zone e pezzi (scansione a pezzi, revisione per zona del corpo, gruppi e tag) | seconda consegna (0.4.1: la scansione parte da sola), prove verdi | `src/colore/proposta.ts`, `src/pagina/scansione.ts`, `src/pagina/colore.ts`, `specifiche/020-zone-e-pezzi.md`, `schede/zone-e-pezzi.md` |
| Storico, annulla, bozze; linee lungo le catene; bambole a pulsanti | prove verdi | `../comune/src/fascicolo.ts`, `src/archivio/bozze.ts`, `specifiche/021-storico-bozze.md` |
| Modello a livelli per la libreria (`<nome>.livelli.glb`); scheletro che non si blocca; storico generico | prove verdi | `src/pagina/livelli.ts`, `src/archivio/livelli.ts`, `../comune/src/storico.ts` |
| Aggiornamento in sottofondo (dal 24/12, 0.18.0: si apre subito, la versione nuova si prepara a bassa priorità e si scambia alla chiusura in un attimo; script `pacchetto`); icona dei banchi (rosso) | prove verdi | `../comune/src/aggiorna.ts`, `../comune/src/icona.ts`, `src/programma/principale.ts` |
| Taglio nel solco a catena dopo la scansione (SPENTO di base dal 22/12, interruttore `banco.taglioNelSolcoAutomatico`), pezzi incerti «da guardare»; correzione a due pennellate (✂ Vicino, ✂ Nel solco) | prove verdi | `src/colore/solco.ts`, `specifiche/022-taglio-nel-solco.md`, `prove/taglio-solco/` |
| Misure dei pezzi per osso rispetto ai corpi della base 0 (pezzi-misure/1) | prove verdi | `src/misure/`, `corpi/misure-base0.json`, `specifiche/023-misure-dei-pezzi.md` |
| 🧩 Componi: pezzi accesi col clic, «Fai gruppo» riapribile; proposte del riconoscitore sul gruppo (gruppo/1) | prove verdi | `src/pagina/colore.ts`, `src/colore/zone.ts`, `src/colore/gruppo.ts`, `src/riconoscitore/lavoro.ts`, `specifiche/024-componi-gruppi.md` |
