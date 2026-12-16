# I cantieri: NG a moduli che parlano la lingua del core

Deciso da Nico il 16/12/2026 (proposta «NG a cantieri modulari», le sei decisioni approvate così come proposte:
https://claude.ai/artifact/F7VVUUqpsTksq2iStnC4zG). Il core e la sua procedura restano quelli di `docs/core.md`.

## Cos'è un cantiere

Ogni progetto di NG (un motore, un editor, una filiera) è un **cantiere**: un modulo che si costruisce da solo e si
aggancia al programma solo quando è pronto. Ha tre cose sue:

- **la cartella** `moduli/<nome>/`, con tutto il suo lavoro: `server/` (azioni vere e simulazioni), pagine, prove,
  `installazione/` (manifesti dei programmi esterni che lancia) e `LEGGIMI.md`. Fuori da lì il cantiere non scrive;
- **il ramo** `cantiere/<nome>`: i thread lavorano sui loro rami e uniscono nel ramo del cantiere da soli quando le
  prove passano. Il ramo riprende `main` spesso (sempre da `main` verso il cantiere, mai il contrario). A `main`
  arriva solo al collegamento;
- **il manifesto** `moduli/<nome>/modulo.json`.
- **il progetto** `moduli/<nome>/progetto/`: il diagramma di flusso e il registro dei lavori che guidano tutti i
  thread del cantiere (regola CA6, sotto).

Parole (decisione 1): **modulo** = un cantiere e il suo `modulo.json`; **programma esterno** = un programma che NG
lancia, col suo manifesto `SIS-`/`PRG-` nel formato di `docs/moduli.md`.

## Distretti: tre livelli (CA7-CA9, Nico 16/12/2026)

I cantieri si raggruppano per campo in **distretti** (decisione di Nico del 16/12/2026, regole CA7-CA9 del Doc
«Regole NG»). I livelli sono tre:

| Livello | Cosa tiene | Chi lo cambia |
|---|---|---|
| **Core** | le parole che passano da un distretto all'altro, l'elenco unico dei prefissi, le regole di tutti, il «contratto» approvato di ogni distretto | solo con la conferma di Nico (`docs/core.md`) |
| **Distretto** | la lingua interna (parole scambiate solo fra i suoi cantieri, col prefisso del distretto), le regole del suo campo, il flusso comune, chi fa cosa, i processi usati da almeno due suoi cantieri | i thread del distretto; il contratto, una volta approvato, entra nel core |
| **Cantiere** | il suo lavoro (cartella, ramo, manifesto); parla solo con la porta del suo distretto | i thread del cantiere |

- **Il contratto del distretto** (CA8) = forme, regole, prefissi e processi comuni del distretto, una volta approvati.
  Entra nel core e da lì è un punto di congiunzione protetto; il lavoro dei cantieri resta fuori fino al collegamento.
- **Un processo sale di livello** (CA9) quando serve a più di uno: nasce in un cantiere, passa al distretto quando lo
  usa un secondo cantiere, passa al core quando lo usa un secondo distretto. Così non si scrive niente due volte.
- Due distretti non inventano la stessa parola: ogni parola di distretto porta il prefisso del distretto, scritto
  nell'elenco unico `condiviso/prefissi.json`.

### Cartelle, rami e porta di un distretto

| Livello | Cartella | Ramo |
|---|---|---|
| Distretto | `moduli/<distretto>/` | `distretto/<distretto>` |
| Cantiere | `moduli/<distretto>/cantieri/<cantiere>/` | `cantiere/<distretto>-<cantiere>` |

- **Cartelle.** Il distretto ha `modulo.json` (il suo manifesto: il prefisso del distretto, cosa offre agli altri
  distretti e cosa chiede al core; è la bozza del suo contratto), `progetto/flusso.md` (il diagramma comune: i
  cantieri, i passi comuni e le consegne fra cantieri), `progetto/lavori.md` (chi fa cosa, regole del campo, decisioni
  di Nico) e il codice comune ai suoi cantieri. Ogni cantiere ha nella sua cartella `modulo.json` (con il campo
  `distretto`), `progetto/flusso.md` (i suoi passi) e `lavori.md`. Il codice di un cantiere sta solo nella sua cartella.
- **Codici dei passi.** `F1`, `F2`… sono unici in tutto il distretto: un passo resta lo stesso se passa da un cantiere
  all'altro. Ogni passo è descritto in un posto solo: nel `flusso.md` del suo cantiere, oppure in quello del distretto
  se è comune o del core.
- **Rami.** Il ramo del distretto riprende `main`; il ramo di un cantiere nasce dal ramo del distretto quando il primo
  thread ci lavora e vi torna da solo quando le prove passano. A `main` va il ramo del distretto, al collegamento, solo
  dopo il sì di Nico in chat.
- **Porta del distretto.** Un cantiere usa il core e gli altri cantieri solo da `moduli/<distretto>/porta.ts`, che nasce
  quando la prima parola interna serve a due cantieri e passa a sua volta dalla porta del core.
- **Prefissi.** I cantieri non hanno un prefisso loro: usano quello del distretto.

### I distretti di oggi (Nico 16/12/2026)

Dal censimento degli editor (https://claude.ai/artifact/G2iiey9a1m6VX32SuHC7fU): sei distretti, venti cantieri. I nomi
delle cartelle sono gli stessi della Mappa di progetto (lente «Avanzamento»). Importa asset, Revisione con i voti, le
librerie, profili e Annulla, Situazione e Mano del master restano nel core.

| Distretto | Cartella e ramo | Prefisso proposto | Cantieri |
|---|---|---|---|
| Storia | `storia` | `storia` | `trama`, `quest`, `scena`, `scontri` |
| Schede | `schede` | `schede` | `schede-tipo`, `giocatori` |
| Mappe | `mappe` | `mappe` | `atlante`, `zona`, `luogo`, `tela` |
| Mondo 3D | `mondo-3d` | `mondo3d` | `materiali`, `oggetti`, `creature`, `cottura` |
| Suono | `suono` | `suono` | `accordatore`, `compositore`, `direttore`, `regia` |
| Mondo vivo | `mondo-vivo` | `vivo` | `effetti`, `recite` |

Mondo 3D e Suono erano cantieri (rami `cantiere/mondo-3d` e `cantiere/suono`, che non si usano più): ora sono distretti.
I prefissi entrano in `condiviso/prefissi.json` (core) con la richiesta al core, prima della prima parola interna.

## Il manifesto `modulo.json`

| Campo | Contenuto |
|---|---|
| `nome` | nome della cartella |
| `distretto` | solo nel manifesto di un cantiere: il suo distretto |
| `prefisso` | il prefisso di tutte le sue azioni, i suoi eventi e i suoi dati (uno solo); in un cantiere è quello del suo distretto |
| `stato` | `idea`, `demo`, `approvato`, `sviluppo`, `collaudo` oppure `collegato` |
| `versione_lingua` | la versione della lingua del core che parla |
| `offre` | `{ azioni, eventi, codici, forme }`: le parole che mette a disposizione degli altri |
| `usa` | `{ azioni, eventi, moduli }`: le parole del core e degli altri moduli che usa |
| `chiede` | i bisogni in richiesta al core, detti come necessità (cosa serve e perché), non come parole già scelte |
| `programmi` | i codici dei programmi esterni che lancia (`SIS-0005`…) |
| `progetto` | la cartella del progetto, `progetto/` |
| `titolo` | facoltativo: il nome da mostrare nel cruscotto, se diverso dal nome della cartella |
| `adesso` | una riga su cosa si sta facendo ora nel cantiere (CA10) |
| `demo` | l'elenco delle demo vive (CA10): `{ titolo, link, stato, thread }`, con `stato` = `approvata` oppure `lavori` e `thread` = `{ titolo, id }` del thread che la cura; nel manifesto di un distretto può restare il link della pagina del suo flusso |
| `thread` | i thread che lavorano nel cantiere senza curare una demo: `{ titolo, id }` |
| `coordinatore` | solo nel manifesto di un distretto: il thread che lo coordina, `{ titolo, id }` |
| `collaudo` | esito e data del collaudo, `null` finché non c'è |

## Il progetto del cantiere: flusso e lavori (CA6, Nico 16/12/2026)

Un cantiere nasce da un **diagramma di flusso** di quello che fa, che guida il lavoro comune dei thread che ci lavorano.
Sta nella cartella `moduli/<nome>/progetto/`:

- **`flusso.md`**: il diagramma in Mermaid (testo: si legge su GitHub e i thread lo aggiornano facilmente) e sotto
  l'elenco dei passi. Ogni passo ha un **codice fisso** (`F1`, `F2`…, mai riusato, anche se il passo si toglie), una
  riga su cosa fa, cosa riceve e cosa passa al successivo, **chi opera**, lo **stato** (da fare, in corso, fatto) e il
  thread che lo cura. Le PR del cantiere citano il passo su cui lavorano.
- **Chi opera** (Nico 16/12/2026) si vede nel diagramma da forma e colore; la forma basta anche senza colori. Le
  pagine interattive dei flussi usano gli stessi segni. La legenda fissa sta in cima a ogni `flusso.md`:

  | Chi opera | Quando | Segno |
  |---|---|---|
  | Utente | solo il master o il giocatore | forma tonda, ocra |
  | Utente + Codex | l'utente sceglie, il Codex propone o esegue | rettangolo ocra bordato di scuro |
  | Codex | automatico | rettangolo scuro |
  | IA | l'IA collegata | esagono rosso mattone |

  ```mermaid
  flowchart LR
    F1(["F1 · Il master carica un brano"]):::utente
    F2["F2 · Sceglie gli strumenti, il Codex propone"]:::insieme
    F3["F3 · Trascrizione in partitura"]:::codex
    F4{{"F4 · Proposta di arrangiamento"}}:::ia
    F1 --> F2 --> F3 --> F4
    classDef utente fill:#e2a72e,stroke:#e2a72e,color:#1b1508
    classDef insieme fill:#e2a72e,stroke:#111,stroke-width:3px,color:#1b1508
    classDef codex fill:#111,stroke:#111,color:#fff
    classDef ia fill:#c8371e,stroke:#c8371e,color:#fff
  ```

  Le quattro righe `classDef` si copiano uguali in ogni flusso; ogni passo prende la forma e la classe del suo attore.
- **`lavori.md`**: chi sta facendo cosa (thread, ramo, passo) e le decisioni di Nico, con data, una per riga.
- Altri documenti, solo se servono davvero al lavoro comune (per esempio una tabella di misure), nella stessa cartella
  e nominati in `lavori.md`.

Regole:

- Il flusso si disegna in **ideazione** (tappa 1) e si approva con la demo (tappa 3): è parte dell'ok di Nico.
- `flusso.md` nel repository è l'originale. Le pagine interattive per Nico (come i flussi del 3D e del suono del
  16/12/2026) si ricavano da lì e non lo sostituiscono.
- Ogni thread che lavora nel cantiere legge `progetto/` prima di iniziare, segna in `flusso.md` il passo che prende e
  aggiorna flusso e lavori **nella stessa PR** che cambia il lavoro.
- Un passo nuovo, un passo tolto o un ordine diverso cambiano il flusso approvato: si chiedono a Nico prima.

## Il cruscotto dei cantieri (CA10, Nico 16/12/2026)

Una pagina mostra tutta NG per distretti e cantieri: cosa si fa ora, quanto manca, le demo vive e i thread che le
curano (https://claude.ai/artifact/5v7nkbLrrujVfoypdvvTL5, collegamento «Cantieri di NG» sul desktop del pc2). La
tengono aggiornata **i thread stessi**, niente controlli a orario:

- nella stessa PR che cambia il lavoro il thread aggiorna nel `modulo.json` del cantiere `adesso` e `demo`, e in
  `flusso.md` lo stato dei passi;
- una demo che Nico scarta si toglie dall'elenco; l'artifact si cancella solo con la sua conferma;
- il distretto scrive in `coordinatore` il thread che lo coordina; un thread nuovo che prende il coordinamento lo
  riscrive nella sua prima PR;
- la percentuale di un cantiere viene dai passi del suo `flusso.md`: fatto vale 1, in corso ½, il resto 0. Senza
  passi è una stima dallo stato del manifesto, segnata come tale;
- dopo l'unione lo stesso thread rilancia il generatore e ripubblica la pagina: `git fetch origin`, poi
  `python3 /mnt/project-files/anteprime/cruscotto-cantieri/cruscotto.py /home/user/codex-new-gen` e la
  pubblicazione dei file di quella cartella sull'artifact `27cf2880-664c-4b38-b675-f2f2d256fed2`.

## La lingua comune

È l'unico modo in cui un cantiere tocca il resto di NG. Le parole fra distretti stanno nel core; quelle scambiate
solo fra i cantieri di un distretto le decide il distretto (CA8), col suo prefisso, con le stesse forme qui sotto.

- **Azioni** `prefisso.oggetto.verbo`, dal catalogo, con dati e risposta in una forma scritta.
- **Eventi** `prefisso.cosa.successo` (al passato), in `server/nucleo/eventi.ts`: chi li manda li dichiara una volta
  (`dichiaraEvento`), chi li ascolta si iscrive (`ascolta`); tutti e due li scrivono nel manifesto. Portano solo codici
  e valori semplici (una copia per ogni ascoltatore), e un ascoltatore che sbaglia non ferma gli altri. Primo evento:
  `tempo.stagione.cambiata` (`{ chi, da, a, minuti }`, `chi` vuoto = il mondo), anche quando il master mette l'ora a mano.
- **Codici fissi** tipo-àncora come nel core; ogni prefisso ha un solo padrone (il core o un modulo) nell'elenco unico
  `condiviso/prefissi.json`, e il modulo lo scrive anche nel manifesto. Un prefisso nuovo entra lì prima di usarlo.
- **Forme dei dati**: quelle che passano fra due moduli stanno in `condiviso/` del core; quelle interne restano
  nel modulo.
- **La porta**: un modulo entra nel core solo da `server/porta.ts` (`chiama`, `annuncia`, `ascolta`, `nuovoCodice`)
  e dai tipi di `condiviso/`. `test/cantieri.test.ts` lo controlla; le prese fatte prima della porta stanno in
  `test/porta-eccezioni.json` e si possono solo togliere.
- Valgono anche nei cantieri le regole già decise: programmi esterni dal centralino col loro manifesto (A34, A46),
  cambi nel registro del nucleo con Annulla, regole regolabili iscritte al nucleo dei motori, parole di stato dal
  vocabolario della scheda delle variabili, nessun gioco dentro il motore.
- La lingua ha una **versione**: una parola nuova non la cambia; una parola che cambia senso o sparisce la alza, e i
  cantieri si adeguano prima del collegamento.

Finché un modulo da cui si dipende non è collegato, si usa un **finto** scritto dal suo manifesto (stessi nomi,
stesse forme); una prova controlla che finto e vero rispondano nello stesso modo.

## La strada, uguale per tutti

1. **Idea**: il manifesto con stato `idea`, il diagramma di flusso in `progetto/flusso.md`, la bolla nella mappa di
   progetto.
2. **Demo**: una pagina fuori dal repository, niente codice vero.
3. **Ok di Nico**: card in chat, stato `approvato`, link della demo nel manifesto.
4. **Sviluppo** sul ramo del cantiere: pagina e simulazioni, poi azioni vere (`docs/metodo.md`); le prove parlano
   solo la lingua del core.
5. **Collaudo**: le prove del cantiere e la prova a mano sul pc2, da una copia del suo ramo in una cartella a parte
   con la sua porta («Prova cantiere»): NG vero non si tocca (decisione 4). Se non passa, si torna allo sviluppo.
6. **Collegamento**: una PR da `cantiere/<nome>` a `main` che aggiunge il modulo all'elenco dei moduli collegati.
   Si unisce **solo dopo il sì di Nico in chat** (decisione 2). Da lì il modulo è protetto come il core: la sua
   cartella entra in `core.json` e si cambia con la procedura di `docs/core.md` (decisione 5).

## Il core cresce solo su richiesta

La lingua la decide il core (Nico 16/12/2026). Quando a un cantiere serve qualcosa che la lingua non ha:

1. il cantiere fa **richiesta al core spiegando la necessità**: cosa deve fare, con quali dati, perché, chi altro ne
   avrebbe bisogno. La scrive in `chiede` nel manifesto. Non sceglie lui nome e forma;
2. intanto, se non vuole fermarsi, la simula dentro la sua cartella col suo prefisso, come cosa provvisoria;
3. **il core decide la parola** (nome, forma dei dati, regola), anche diversa da quella immaginata dal cantiere o
   unita a una che serve ad altri, con la procedura di `docs/core.md` (demo, analisi, PR solo core, conferma di Nico);
4. il core **restituisce la parola ai cantieri**: il cantiere riprende `main`, passa alla parola vera, cancella la
   simulazione e toglie la richiesta da `chiede`.

Nel core entra solo la parola, mai il lavoro del cantiere.

Una parola che serve solo ai cantieri di uno stesso distretto la decide il distretto, con lo stesso giro (richiesta
spiegata, decisione, restituzione); sale al core quando serve anche a un altro distretto (CA9).

## Da dove si parte (decisioni 3 e 6)

- Prime richieste al core, che servono a tutti, **fatte** (PR 83, 16/12/2026): la porta, gli eventi, l'elenco dei
  prefissi e le prove dei moduli su GitHub (`prove.yml` gira anche `moduli/*/test/*.test.ts`). L'elenco dei moduli collegati è `core.json` stesso: un
  modulo collegato vi entra con la sua cartella.
- **Mondo 3D** (ora distretto): quello che c'è su `main` resta; il lavoro nuovo va sul ramo `distretto/mondo-3d` e il primo lavoro è la
  messa in regola (porta invece di `server/azioni/catalogo.ts`, Blender dal centralino, Annulla del nucleo, parole di
  stato dalla scheda delle variabili, prefissi nell'elenco, prove su GitHub). Al collegamento resta in
  `moduli/mondo-3d/`.
- **Compositore** (musicale) e **accordatore**: cantieri del distretto Suono. Al core chiedono la forma
  della partitura (DO11), un'azione `audio.misura` e gli eventi. Si collega prima l'accordatore, poi il compositore.
