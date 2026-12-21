# Banco dei movimenti (PRG-0013)

Programma a sé per Windows dove Claude **mostra a Nico** i movimenti dei corpi (animazioni degli archetipi
animabili e dei modelli), le espressioni del viso e gli effetti grafici. Per ora è **solo un visualizzatore**: non
crea e non modifica nulla, mette le cose sul tavolo e le fa muovere insieme. Istruzioni per chi ci lavora (persona o
assistente).

Segue il metodo **VibeRight** (skill `viberight`): comandamenti, regole e passaporto stanno lì e non si copiano qui.

## Profilo del progetto

| Voce | Valore |
|---|---|
| Proprietario | Nico, in chat con Claude; conferme esplicite con card |
| Lingua e unità | Italiano per risposte, commenti, commit e interfaccia; metri e secondi |
| Dominio | Guardare animazioni, espressioni ed effetti grafici, a set preparati da Claude |
| Da dove nasce | Nico 21/12/2026 22:02: «credo che il banco sia sprovvisto di un'area dedicata a movimenti ed effetti grafici. Sviluppiamola sempre a partire dalla base comune ma come programma installabile separato. Per il momento me lo programmi solo come visualizzatore dove mi mostri le cose. Riprendi la libreria e l'impostazione "browser" dal banco scultura» |
| Base comune | `programmi/comune/` (la scrive solo il thread del Banco di Dissezione): errori, risposte, dischi, icona, aggiornamento all'avvio, finestra a schede. Qui si importa e non si copia |
| Slegato da NG | Vive in `programmi/` ma non importa nulla da NG né NG da lui |
| Linguaggio e piattaforma | TypeScript; Electron 45 + Node; three 0.182 e three.quarks 0.18 (MIT) nella pagina; esbuild; installatore NSIS con electron-builder |
| Macchina di collaudo | pc2 (GTX 1060 6 GB, 16 GB RAM, Windows 10) |
| Obiettivi | clic entro 0,1 s, azioni entro 0,2 s; un set di 4 archetipi da 3 MB si apre in meno di 2 s; righe per file max 400 |

## Regole di sempre

- **Solo vista**: il banco non scrive mai nella libreria né nei file che mostra. Scrive solo i suoi tavoli, il
  registro e la porta, nella sua cartella dati.
- **Un set = un tavolo = una scheda** (Nico 21/12 20:49: una finestra, i tavoli in schede come un browser). Ogni set
  ha il **cartellino**: cosa guardare e la domanda precisa (regola di Nico del 21/12 20:04).
- **Un orologio per tavolo**: animazioni ed effetti partono insieme e la barra del tempo li sposta tutti, così due
  archetipi con la stessa clip si confrontano passo per passo.
- **Ogni pulsante fa solo la sua cosa** (Nico 21/12): accendere o spegnere un elemento non sposta gli altri (la fila
  tiene il posto anche a quelli spenti) e spegne davvero anche le particelle (three.quarks guarda l'emettitore).
- La pagina chiama solo azioni per nome (`window.movimenti`); il disco sta nel programma (`src/laboratorio/`).
- Ogni errore ha un codice fisso: `MV-nnnn` del banco (`src/laboratorio/errori.ts`), `BC-nnnn` della base.
- Ogni pezzo nuovo: specifica in `specifiche/`, prove sul vero (caso normale, limite, errore), scheda in `schede/`.
- Quando Nico deve lanciare un comando su Windows: il comando PowerShell completo, con percorsi assoluti.

## Prove

Dalla cartella `programmi/banco-movimenti`: `npm ci`, poi `npm test` (prove del banco e della base comune) e
`npm run typecheck`. `npm run avvia` apre la finestra; i dati vanno in `Documenti\Banco dei movimenti` (o nella
cartella della variabile `MOVIMENTI_DATI`).

## Impostazioni sul PC

`%APPDATA%\banco-movimenti\impostazioni.json` (sul pc2):

```json
{ "dati": "D:\\NG-3D\\banco-movimenti", "libreria": "D:\\NG-3D\\libreria",
  "radici": [ { "nome": "Movimenti", "cartella": "D:\\NG-3D\\movimenti" } ] }
```

e `%APPDATA%\banco-movimenti\aggiornamento.json` = `{ "sorgente": "<copia del repository>", "programma":
"programmi/banco-movimenti" }` per l'aggiornamento automatico dall'icona (base comune).

## Cosa c'è

| Pezzo | Stato | Dove |
|---|---|---|
| Finestra unica coi tavoli in schede come un browser (base comune, `comune/src/schede.ts`), schede riaperte all'avvio, icona viola dei banchi, aggiornamento dall'icona | 0.1.0 | `src/programma/principale.ts` |
| Tavoli: elementi (modelli .glb .gltf .vrm, effetti .effetto.json), cartellino cosa guardare / domanda, nota per elemento, velocità | 0.1.0, prove verdi | `src/laboratorio/tavolo.ts`, `schede/tavolo.md` |
| Libreria in sola lettura: la libreria dei modelli su D: (quella del banco di scultura, con le sue anteprime), altre radici, effetti d'esempio | 0.1.0, prove verdi | `src/laboratorio/libreria.ts`, `src/pagina/libreria.ts` |
| Riproduzione: animazioni per modello e «per tutti», un orologio per tavolo, barra del tempo, fotogramma per fotogramma, velocità da 0,1× a 2× | 0.1.0 | `src/pagina/elementi.ts`, `src/pagina/pagina.ts` |
| Espressioni (morph target del glb, le correttive «corr …» escluse): fissa col cursore o «respira» col tempo | 0.1.0 | `src/pagina/elementi.ts` |
| Effetti grafici effetto-ng/1 (piano a terra o in piedi, shader con preludio di rumore comune, cursori), 4 esempi | 0.1.0, prove verdi | `src/laboratorio/effetti.ts`, `src/pagina/effetti.ts`, `schede/effetti.md`, `esempi/effetti/` |
| Porta di Claude: azioni, `set.apri`, `finestra.apri`, `finestra.foto` | 0.1.0, prove verdi | `src/laboratorio/porta.ts`, `src/laboratorio/set.ts`, `src/programma/lavoro-diretto.ts`, `schede/porta.md` |
| Fila di lato nelle viste Lato (i modelli non si coprono più); foto della porta disegnata dalla pagina, anche con la finestra coperta (pc2 21/12) | 0.1.1 | `src/pagina/elementi.ts`, `src/programma/lavoro-diretto.ts` |
| Punti principali dello scheletro accendibili (pulsante «Scheletro» o P): 10 parti riconosciute dal nome dell'osso (MakeHuman, Mixamo, VRM, .L/.R), sinistra azzurro, destra rosso, centro oro (Nico 21/12) | 0.2.0 | `src/pagina/scheletro.ts` |
| Momenti chiave sulla barra del tempo: appoggio e stacco dei piedi, pose estreme; clic per andarci, [ e ] per il precedente e il seguente (Nico 21/12) | 0.2.0 | `src/pagina/momenti.ts`, `schede/tavolo.md` |
| Particelle particelle-ng/1 disegnate da three.quarks (MIT): scintille, fumo, faville, polvere magica; ferme in pausa, da capo con ⏮ | 0.3.0, prove verdi | `src/laboratorio/particelle.ts`, `src/pagina/particelle.ts`, `schede/effetti.md` |
| Mocap .bvh (es. CMU): scheletro coi punti sempre accesi, alto 1,75 m, clip che parte da sola | 0.3.0 | `src/pagina/elementi.ts`, `schede/tavolo.md` |
| Ricerca degli strumenti per animazioni ed effetti, con le licenze | 21/12 | `schede/strumenti.md` |
| Copie datate dei dati (base comune): ogni ora e alla chiusura, solo i file cambiati, 7 giorni tutte e 30 una al giorno; fuori la porta | 0.3.4 | `src/programma/principale.ts`, `<dati>\copie-datate` |
| Spostarsi con WASD (base comune): W/S avanti e indietro, A/D di lato, Q/E giù e su, Maiusc più veloce; i punti dello scheletro passano da S a P | 0.3.5 | `src/pagina/pagina.ts` |
| Creare e modificare movimenti ed effetti | più avanti, prima la demo | |
