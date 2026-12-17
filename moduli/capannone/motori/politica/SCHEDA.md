# Motore politico e delle fazioni

> Quando leggerla: prima di toccare fazioni, ranghi, governi, cariche, casate, genealogie o influenza sulle aree, o
> prima di scrivere un motore che li usa (voci e fama per le taglie, mercato per i dazi, crescita per il rango).

Filone E del piano del capannone. Proposta e risposte di Nico: Doc «Motore politico e delle fazioni di NG: regole da
decidere» https://claude.ai/artifact/6dPzb38mVsEgytuQVGNqng . Il motore non ha tabelle sue: nascita delle fazioni,
ingressi, cambi di rango e uscite sono fatti sul giornale (generi `fazione`, `legame` con tipo `fazione-<rango>`,
`fazione-uscita`), così l'Annulla vale per tutto.

## Regole decise da cui nasce

- Aree per scopo (Nico 14/12): geografica, economica, politica, culturale, pericolo, influenza. Il motore politico
  tiene **politica** e **influenza** (tappa 4).
- **Forma di governo fissa** (Nico 14/12, precisata il 17/12): la danno l'ambiente di lore se impostato, poi la
  campagna, altrimenti è libera; cambia solo con nodi di quest. Chi governa e chi tiene le cariche può cambiare
  (successioni, mosse) dentro la stessa forma (tappa 2).
- **Casate** (Nico 17/12): prima da storia e lore se impostata, poi il seme genera ciò che manca. Alberi di 3
  generazioni per le maggiori, 1 per le minori, avi generati al bisogno (domanda 4). Casate vive in stile Crusader Kings
  (domanda 6) (tappa 3).
- **La fazione è una persona collettiva** (domanda 1, Nico 17/12): la sua stima la calcola il motore delle relazioni
  con le stesse regole, e un fatto toccato a un membro pesa per rango: capo pieno, dignitario metà, membro un quarto.
- **Card solo per i cambiamenti grossi, importanti e da verificare** (domanda 2): il resto parte da solo. Un PNG
  legato a quest o eventi è immortale: invece di morire scompare per un mese; un controllo segnala il PNG chiave che
  «muore» più volte e lo porta all'attenzione del master (tappa 2).
- **Mosse una a settimana** (domanda 3), a impatto moderato per cominciare, ma da un grosso catalogo (intrighi,
  assassinii…) legato alle **attitudini** della casata, il suo modo tipico di comportarsi (tappa 5).
- **Successione** (domanda 5): se la morte del reggente non viene dalla storia, card di conferma col successore e i
  collegamenti di trama da sistemare o aggiornare (tappa 2).
- **Giocatori** (domanda 7): vedono solo ciò che conoscono o ciò che è noto. La conoscenza comune il Codex la propone al
  master quando i PG arrivano in un luogo nuovo, con l'assegnazione a mano di chi sa cosa (regola di tutti i motori).
- **Rango sociale** (domanda 8): i titoli nobiliari stanno sopra i ranghi dei mestieri (tappa 3).
- **Beni ed eserciti** (idea di Nico, 17/12): le casate sviluppano beni produttivi e commerciali; con abbastanza oro un
  corpo armato col mantenimento che cresce in modo esponenziale, così nessuna casata schiaccia gli equilibri (tappa 6).
- Il programma non conosce nessun gioco: tipi di fazione, titoli e forme di governo sono parole del pacchetto.

## Tappa 1: fazioni e membri

- Una fazione ha un codice fisso `FZ-…` (lo dà chi la crea: storia, lore o seme), nome, tipo, sede e segretezza:
  **pubblica** (tutti sanno che c'è), **discreta** (la sa chi la incontra), **segreta** (solo i membri). Si conosce
  anche imparando il fatto della sua nascita (`faConoscere`, per la conoscenza comune proposta al master).
- Ranghi: capo, dignitario, membro, affiliato. **Il capo è uno solo**: chi lo era diventa dignitario nella stessa
  transazione. Un cambio di rango scrive il legame nuovo e poi chiude il vecchio; annullarlo riporta il rango di prima.
- Un'uscita (o una cacciata) è un fatto che resta nella storia e chiude il legame; annullata l'uscita, la persona torna
  dentro col rango di prima.
- **Cosa sa la fazione**: ciò che ha vissuto lei (chi, testimone, o l'ha subito se non è segreto) e ciò che c'era un
  suo membro di adesso a fare, vedere o subire. Non si scrive una conoscenza per fatto: le relazioni leggono i fatti
  dell'altra persona e il motore tiene quelli che la fazione sa. Ciò che un membro impara dopo (voci, indagini) non
  passa ancora alla fazione: arriva con voci e fama.
- La fazione stima persone e altre fazioni sulla stessa scala (−100..+100, 9 gradini). Il master la ritocca come per le
  persone (veloce o permanente).
- Ai giocatori (`perGiocatori`): le fazioni che conoscono, la parola del gradino verso di loro, il loro rango. Mai i
  punti né i motivi.
- Matrioska: motore `politica` con i profili **Spento** (fazioni e ranghi restano, nessuna stima) e **Fermo** (di base).
  **Vivo** arriva con le mosse (tappa 5). Numero da tarare: peso dell'affiliato 0,1. La memoria è quella delle
  relazioni: la fazione ricorda ciò che ricordano i suoi membri.

## Tappa 2: governi, cariche, successioni, PNG legati alla storia

- Ogni area politica ha un **governo**: forma (parola del pacchetto, scelta con `formaDi`: lore, poi campagna, poi
  libera), successione (**ereditaria**, **elettiva**, **nomina**, **acclamazione**), fazione che governa e cariche, una
  sola delle quali è il **reggente**. Cambiare la forma con `istituisci` è vietato: si cambia solo con `cambiaForma`
  dall'esito di un nodo (`nodo`) o dalla mano del master. Chi governa cambia con `cambiaGovernante`, dentro la forma.
- Le cariche hanno un titolare (o sono vacanti); la storia di ogni carica resta sul giornale (genere `carica`), quindi
  annullare una nomina rimette il titolare di prima.
- Se il successore proposto muore prima della conferma, la card e la conferma passano al successivo vivo (calcolato
  al momento); un successore scelto a mano ma morto è rifiutato (giro «tutto insieme» del 17/12, sonda
  `titolari-vivi`).
- **Successione** alla morte (genere `morte`, `dati.storia` se viene da un esito di storia): ereditaria = primo vivo
  della linea di successione (le casate della tappa 3; finché non ci sono, il più alto in rango della fazione che
  governa); elettiva = il collegio (capo e dignitari) vota chi stima di più, nessuno vota sé stesso; acclamazione =
  votano tutti i membri, fra capo, dignitari e membri; nomina = sceglie il titolare della carica che nomina (di base il
  reggente). Parità: rango, poi anzianità, poi codice.
- **Card solo per i cambi grossi**: la morte del reggente fuori dalla storia lascia una **proposta** (genere
  `proposta`) col successore, il perché e i collegamenti di trama del defunto; il master **conferma** (anche con un
  altro successore) o **scarta** (carica vacante). Ogni altra successione parte da sola. Morto dalla storia, anche il
  reggente passa da solo. Dentro una fazione, alla morte del capo sale da solo il più alto in rango.
- **PNG legati alla storia** (lo dice la Storia, `legatoAStoria`): morti fuori dalla storia non muoiono, scompaiono per
  30 giorni (genere `scomparsa`; la morte resta annullata nel registro). Chi scompare 3 volte in 365 giorni finisce in
  `segnalazioni` per l'attenzione del master. Numeri da tarare nella matrioska (`immortali`, `anomalia`).
- **Annulla a cascata**: ogni fatto nato da una morte (uscite, promozioni, successioni, proposte, conferme) porta
  `dati.per`; annullata la morte, si annulla tutto, dall'ultimo, e torna lo stato di prima.
- Fuori dal capannone, per ora funzioni da sostituire: `legatoAStoria` e `trama` (Storia), `stima` (relazioni delle
  persone, per voti e nomine), `linea` (casate, tappa 3).

## Tappa 3: casate e genealogie

- Una **casata** è una fazione (tipo dal pacchetto, di base «casata») più un fatto `casata`: rilievo (**maggiore** o
  **minore**), titolo, feudo, motto, colori, regola della linea e origine (storia, lore, seme). Il **titolo lo tiene il
  capo** della fazione: alla sua morte passa con lui al successore, senza fatti in più.
- **Prima storia e lore, poi il seme** (Nico 17/12): `genera(area, { abitanti, note, famiglie, fattore })` prende prima le
  casate di storia, poi quelle di lore, con le loro persone, i loro avi noti e le loro voci; il seme fa le altre con le
  famiglie vive che il mondo offre, fino a una casata ogni `casate.abitanti` abitanti (250, per il `fattore` della forma
  che dà il pacchetto), e mette ogni voce mancante (nome, titolo, motto, colori, sesso, anno, parentele dalle età). Un
  terzo sono maggiori (`casate.maggiori`). Un'area che ha già le sue casate non si rigenera.
- **Albero sul giornale**: un fatto `genealogia` per persona (anno di nascita rispetto all'inizio della campagna, sesso,
  nome, `storico` per gli avi con anno di morte, titolo, impresa o macchia) e i legami di famiglia (`legame` con
  `tipo: famiglia`, `ruolo: genitore | coniuge`), gli stessi che le relazioni pesano a metà: un torto al figlio pesa
  sul padre senza codice nuovo.
- **Avi** (Nico 17/12 domanda 4A): la linea del capo all'indietro per 3 generazioni nelle maggiori, 1 nelle minori; il
  genitore di sangue è del sesso che la linea preferisce, l'altro entra come coniuge. Nelle maggiori, con probabilità
  `casate.cadetti`, un ramo cadetto (un fratello del nonno). Gli avi sono morti prima della campagna e non costano al
  giro del tempo. **Avi al bisogno**: `apriAvo` fa nascere i genitori di un avo in cima, sempre uguali dal seme.
- **Linea di successione** (`linea`): i discendenti nell'ordine della regola (**assoluta** il più vecchio, **maschile** i
  maschi prima, **femminile** le femmine prima), poi i fratelli con la loro discendenza, poi i rami più su; gli avi si
  attraversano ma non ereditano. Governi la usa per i governi ereditari (`linea`) e per il capo morto di una casata
  (`erede`, opzione nuova di Governi: di base resta il più alto in rango).
- **Matrimoni** (`sposa`): legame di coniugi e, fra casate diverse, un legame `alleanza` fra le due fazioni (le loro
  stime si passano un quarto). Annullato il matrimonio, spariscono tutti e due.
- **Rango sociale** (Nico 17/12 domanda 8A): `rangoSociale(persona, rangoMestiere)` = il più alto fra mestiere, nobile
  di una casata (`casate.rangoNobile`, 6), titolo (6 + posizione dal basso nella lista del pacchetto), carica tenuta
  (`Carica.rango`, nuovo, finché la si tiene). Titoli concessi a una persona: `concedi`.
- **Annulla**: tutto ciò che la generazione scrive porta `dati.per` = il fatto `casata`; annullato quello, sparisce la
  casata intera (fazione, membri, albero). Ritorno da un'uscita annullata o da un cambio di rango annullato: passa da
  `entra`, così se nel frattempo c'è un altro capo torna dignitario (un capo solo).
- **Parole del pacchetto** (`parole`): tipo, titoli dal più alto, nomi di casata, nomi per sesso, motti, colori,
  imprese, macchie. Quelle di base sono neutre.
## Tappa 3b: casate vive

- **Una volta per stagione** (Nico 17/12 domanda 6A, stile Crusader Kings; `casate.vive.stagione`, 91 giorni):
  `stagione(adesso, { vivo, nuovaPersona })` tira dal seme della stagione, per ogni casata:
  - **nascite** fra le coppie dove chi porta la linea ha un coniuge vivo, tutti e due adulti e la madre in età
    (`vive.fertile`, 45); il figlio nasce nell'anagrafe (`nuovaPersona`, chiave fissa), entra nell'albero e nella casata
    come membro; i **tratti** per sempre dei genitori passano con probabilità `vive.tratti` (con le relazioni);
  - **morti di vecchiaia** dopo `vive.vecchiaia` anni, più probabili ogni cinque anni;
  - **matrimoni combinati**: un adulto libero (18-40) con uno di un'altra casata, sesso diverso, età vicine, prima la
    stessa area.
- **Card solo per i grossi** (2B): nascite e morti di chi non è capo partono da sole; la **morte del capo** e i
  **matrimoni** restano **proposte** (`proposte`, `conferma`, `scarta`). Confermata la morte, i governi fanno la
  successione (e la loro card se era il reggente).
- **Annulla**: tutto nasce dal fatto `casate-stagione`; annullato quello, si annullano nascite, morti, proposte e ciò che
  ne è nato. Una stagione annullata non si rifà (darebbe gli stessi eventi); la stessa stagione non si ripete.
- **Profili**: di base acceso; il profilo **Fermo** lo spegne (`casate.vive.acceso: false`), come vuole «si muovono solo
  con la storia e la mano del master». Senza anagrafe (`nuovaPersona`) niente nascite.

## Tappa 4: influenza e controllo delle aree

- Per ogni area e ogni fazione un'**influenza 0-100** (fatto `influenza` sul giornale: un valore fissato con `imposta`
  o uno spostamento con `sposta`); più fazioni convivono nella stessa area.
- **Controllo**: controlla l'area la fazione sopra `influenza.soglia` (50) con almeno `influenza.margine` (15) punti
  sulla seconda; altrimenti l'area è **contesa**, o **libera** se nessuno ha influenza. `controlla(fazione, area)` è la
  condizione per nodi ed eventi («se la Gilda controlla il Porto…») e il dato per voci e mercato.
- **Matrioska**: un'area senza valore scritto per una fazione eredita quello dell'area madre (`padre`, dall'Atlante:
  quartiere → città → regione). Scriverla (master, esito, mossa) la **stacca** per quella fazione: il primo spostamento
  scrive la base ereditata, così l'Annulla torna esattamente lì.
- **Partenza** (`semina`): chi governa l'area 55-75, le altre fazioni 3-30, dal seme dell'area; chi ha già un valore
  resta com'è.
- **Annulla**: annullato uno spostamento torna il valore di prima; un fatto con `dati.per` (una mossa, un esito) si
  annulla con la sua causa.
- **Giocatori** (Nico 17/12 domanda 7A): `perGiocatori(persona, area)` dà lo stato (controllata, contesa, libera) e il
  nome di chi controlla solo se la conoscono; mai numeri.

## Tappa 5: le mosse delle fazioni

- **Una mossa a settimana** per ogni fazione attiva (con un capo vivo) (Nico 17/12 domanda 3): `settimana(adesso)` la
  fa una volta sola per settimana (`mosse.giorni`, 7); chiamarla di nuovo non fa niente. Impatto **moderato** per
  cominciare (`mosse.impatto` 1, moltiplica gli effetti).
- **Catalogo grosso** in `mosse.json` (provvisorio, da rifinire con Nico): 37 mosse, dalle donazioni e dai commerci agli
  intrighi, ai ricatti, ai rapimenti e agli assassinii. Ogni mossa dice per quali **attitudini** è tipica, su chi cade
  (l'area, sé, un rivale, un nemico, un alleato, il governo, il capo di un rivale), cosa spende (ricchezza, forza,
  influenza), quanto riesce, se è segreta, se è **grossa** e cosa cambia.
- **Attitudini** (il modo tipico di comportarsi, Nico 17/12): 8 nel catalogo (ambiziosa, intrigante, spietata,
  mercantile, marziale, prudente, devota, generosa). Valgono per tutte le fazioni, casate comprese: prima quelle scritte
  (fatto `attitudine`, dalla storia o dal master con `imposta`), altrimenti due dal seme della fazione. Una mossa
  tipica pesa 4, le altre 0,5; le mosse grosse solo con l'attitudine giusta.
- **Risorse** ricchezza e forza 0-100: base dal seme (20-60) più gli spostamenti (fatto `risorsa`); il master le fissa
  con `fissa`. Nella tappa 6 le sostituiscono i beni e gli eserciti.
- **Bersagli** scelti dalla stima fra fazioni (nemico = stima sotto zero, alleato = sopra), dai governi e
  dall'influenza nelle aree.
- **Riuscita**: probabilità della mossa più (risorsa mia − risorsa del bersaglio)/200, fra 0,1 e 0,9. Una mossa fallita
  costa 2 punti di quello che spende; una mossa **segreta** fallita può essere **scoperta** (`mosse.scoperta`, 0,5):
  allora il fatto fra le fazioni diventa pubblico e la stima del bersaglio cala.
- **Card solo per le grosse** (Nico 17/12 domanda 2B): complotto, rapimento, assassinio, scaramuccia diventano
  proposte (`proposte`, `conferma`, `scarta`) con la probabilità e lo spunto di trama; il dado è già fissato nella
  proposta. Un assassinio riuscito scrive la morte del capo rivale: se è un PNG legato alla storia scompare per un mese
  (tappa 2) e la successione segue le regole dei governi.
- **Annulla**: ogni effetto porta `dati.per` = la mossa, ogni mossa porta la settimana: annullata la settimana si
  annulla tutto e la settimana non si rifà.
- **Profili**: Vivo (tutto acceso), Fermo (mosse e casate vive spente), Spento.
- **Giocatori** (7A): le mosse segrete non sono conoscenza di nessuno finché non sono scoperte; `fatte(dal)` è la
  cronaca del master, con lo spunto per il tavolo.

## Tappa 6: beni ed eserciti

Idea di Nico del 17/12: le casate (e ogni fazione) sviluppano beni produttivi e commerciali che rendono oro; con l'oro
tengono un corpo armato, il cui costo cresce in modo esponenziale così che nessuna fazione soverchi gli equilibri.

- **Beni** dal catalogo `beni.json` (provvisorio, da rifinire con Nico): 10 produttivi (campi, pascoli, vigna, bosco,
  cava, miniera, peschiera, mulino, fucina, birrificio) e 8 commerciali (bottega, fondaco, locanda, nave, banco di
  cambio, pedaggio, diritti di mercato, bisca). Ognuno ha costo, resa e spesa a settimana e le attitudini di chi lo
  compra più volentieri; pedaggio e diritti di mercato solo dove la fazione **controlla** l'area. Un bene ripaga il suo
  costo in 8-30 settimane.
- **Col mercato**: se il motore ha il prezzo del luogo (`prezzo(area, merce)`), un bene produttivo rende pezzi × prezzo
  × `patrimoni.margine` (0,3); altrimenti la resa fissa del catalogo.
- **Esercito**: mantenimento a settimana = soldati × `costoSoldato` × e^(`k` × soldati / abitanti tenuti), con k = 20:
  al 5% degli abitanti ogni soldato costa 2,7 volte, al 10% 7,4 volte, al 20% 54 volte. Gli abitanti tenuti sono quelli
  delle aree pesati dall'influenza della fazione. `tetto(fazione)` dice quanti soldati pagano le entrate nette dei beni.
- **Partenza** (`semina`): chi non ha beni ne riceve da 1 a 3 dal seme, scelti dalle attitudini, dove ha influenza; chi
  non ha mai avuto soldati un corpo dallo 0 al 3% degli abitanti tenuti. Prima storia, lore e master (`acquista`,
  `arruola`): chi ha già beni o soldati resta com'è. L'oro di partenza viene dal seme (50-300).
- **Settimana** (`settimana`, una volta per settimana, tutte scelte piccole che partono da sole): per ogni fazione con un
  capo vivo un **bilancio** segreto (entrate − spese dei beni − mantenimento). In rosso i soldati disertano
  (`diserzione`, 20%), e se non ce ne sono si vende il bene che rende meno. Con l'oro in avanzo le fazioni marziali,
  spietate o ambiziose arruolano fino all'1% degli abitanti a settimana, finché il mantenimento sta nelle entrate e resta
  la riserva di 4 settimane; le altre comprano un bene. Nessuna card: non ci sono cambi grossi (Nico 2B).
- **Mosse** (tappa 5): con i patrimoni ricchezza e forza 0-100 nascono da oro e soldati su una curva che si satura
  (100 × (1 − e^(−oro/400)), lo stesso coi soldati su 60); gli spostamenti delle mosse diventano oro (10 a punto) e
  soldati (2 a punto); un valore fissato dal master fissa oro o soldati.
- **Annulla**: ogni fatto porta `dati.per` (la settimana, il bene): annullata la settimana si annulla tutto il suo
  bilancio e la settimana non si rifà; annullato un bene si annulla anche il suo prezzo.
- **Profili**: Fermo e Spento spengono il bilancio (`patrimoni.acceso`); i beni e i soldati scritti restano.
- **Giocatori** (7A): bilanci, oro e soldati sono segreti; i beni sono fatti pubblici di un luogo.

## Lavoro settimanale a rotazione (17/12, richiesta del dirigente)

Le mosse e i bilanci restano una volta a settimana per fazione, ma **a rotazione** (`mosse.rotazione` e
`patrimoni.rotazione`, di base accese): ogni fazione ha il suo giorno della settimana dal seme (`turno/<fazione>`), così
il lavoro si spalma sui giorni invece di cadere tutto il primo giorno della settimana (sul pc2 i giorni 7, 14, 21, 28
spiccavano). `settimana(adesso)` si può chiamare a ogni scatto: guarda una volta al giorno chi tocca; dopo un salto di
tempo dentro la settimana recupera chi non ha ancora mosso; una fazione che diventa attiva a metà giornata muove dal
giorno dopo. Il fatto della settimana resta uno (lo scrive la prima chiamata) e l'Annulla funziona come prima.
Rotazione spenta: tutte insieme il primo giorno, come prima.

## Cosa offre

`new Patrimoni(politica, { influenza, governi?, seme, aree, abitanti, prezzo?, attitudini?, catalogo? })`, poi `semina`, `settimana`,
`acquista`, `cedi`, `versa`, `arruola`, `beni`, `oro`, `soldati`, `abitantiDi`, `mantenimento`, `tetto`, `entrate`, `valore`,
`bilancio`, `chiudi`. Catalogo in `beni.json`.

`new Mosse(politica, { influenza, governi?, seme, aree, catalogo?, risorse? })`, poi `settimana`, `attitudini`, `imposta`, `risorsa`,
`fissa`, `probabilita`, `proposte`, `conferma`, `scarta`, `fatte`, `chiudi`. Catalogo in `mosse.json`.

`new Influenza(politica, { padre? })`, poi `imposta`, `sposta`, `semina`, `valore`, `influenze`, `controllo`, `controlla`,
`perGiocatori`, `chiudi`. Forme in `forme/influenza.ts`.

`new Casate(politica, { seme, parole?, annoDi?, rangoCariche?, relazioni? })`, poi `genera`, `apriAvo`, `stagione`,
`proposte`, `conferma`, `scarta`, `sposa`, `alleate`, `concedi`,
`casata`, `casate`, `ramo`, `albero`, `linea`, `erede`, `titoliDi`, `rangoSociale`, `chiudi`. Forme in `forme/casate.ts`.

`new Governi(politica, { legatoAStoria?, trama?, stima?, linea?, erede? })`, poi `istituisci`, `cambiaGovernante`,
`cambiaForma`, `nomina`, `governo`, `aree`, `titolare`, `cariche`, `caricheDi`, `successore`, `proposte`, `conferma`,
`scarta`, `vivo`, `presente`, `segnalazioni`; `formaDi` per la forma. Forme in `forme/governi.ts`.

`new Politica(giornale, { regole?, regoleRelazioni? })`, poi `fonda` / `fattoFazione`, `entra` (anche cambio di rango),
`esce`, `faConoscere`, `ritocca`, `fazione`, `fazioni`, `membri`, `capo`, `rango`, `fazioniDi`, `conosce`, `sa`,
`stimaVerso`, `almeno`, `perGiocatori`, `chiudi`. Forme in `forme/politica.ts`.

## Misure (banco a 500 PNG, 16 fazioni, 2 governi, 25 fatti ogni 15 minuti)

| Dove | Versione | Scatto p95 | Giorno peggiore | Mese |
|---|---|---|---|---|
| container | prima versione (4 letture a freddo per scatto) | 26,9 ms | 2185 ms | 34,4 s |
| container | cosa sa calcolato, solo le righe che contano | 5,3 ms | 470 ms | 9,7 s |
| pc2, SSD (Collaudo) | 809f1e3, come sopra | 26 ms | 3502 ms (rosso, giorno 15) | 31,6 s (rosso) |
| container | tappa 2 + memoria delle coppie + letture come al tavolo | 4,6 ms | 326 ms | 7,6 s |
| container | giro «paese + politica» sul giornale condiviso (politica da sola 3,6 s del mese) | 5,2 ms | 377 ms | 8,6 s |
| container | tappa 3: 5 casate generate, un matrimonio a settimana, un avo aperto al giorno (politica 3,7 s) | 4,9 ms | 397 ms | 8,8 s |
| container | tappa 3b: casate vive con una stagione a settimana (solo banco), fatti del banco firmati «banco-politica» (politica 4,4 s) | 5,9 ms | 467 ms | 10,1 s |
| container | tappa 4: influenza su 5 aree con quartieri ereditati, uno spostamento al giorno, controllo letto ogni scatto (politica 4,3 s; container carico: la base senza tappa 4 nello stesso momento 4,5 s) | 10,1 ms | 448 ms | 10,6 s |
| container | 3° giro: le coppie già lette non rileggono il giornale (l'ascolto aggiunge i fatti nuovi), Annulla mirato, seconda lettura solo per chi ha subito fatti «al contrario» (politica 2,6-2,8 s, stessa impronta) | 1,9 ms (politica) | — | — |
| container | tappa 5: mosse delle fazioni, una settimana ogni scatto del banco, il master decide le grosse ogni 2 giorni (77 mosse in 30 giorni) | 8,9 ms | 410 ms | 8,3 s |
| container | tappa 6: beni ed eserciti, un bilancio a settimana per fazione (59 beni, 52 soldati in 30 giorni; politica 2,7 s, dal giorno 1° all'ultimo 97 → 106 ms) | 1,7 ms (politica) | 408 ms | 9,2 s |
| container | lettura leggera + lettura a freddo una all'ora, giro intero (6 motori): politica 1,7 s del mese, piatta (giorno 1° 74 → ultimo 73 ms; prima 90 → 173) | 2,0 ms (politica) | 767 ms (giro intero) | 14,6 s (giro intero) |
| container | mosse e bilanci a rotazione, giro intero (6 motori): nessun picco ai giorni 7, 14, 21, 28 (prima 66, 83, 95, 96 ms contro 30-60 dei vicini), politica 1,7 s del mese come prima, scatto massimo 20 ms (prima 38-88) | 2,1 ms (politica) | 590 ms (giro intero) | 13,1 s (giro intero) |

Generare le casate di un'area da 5.000 abitanti (container, giornale su file): 20 casate in 18 ms, 50 in 37 ms
(obiettivo: meno di 1 s).

Ottimizzazioni: la fazione non scrive una conoscenza per fatto, la calcola; della persona stimata si leggono solo i
fatti in cui ha agito (e i pochi generi «al contrario», come i ritocchi); una **memoria delle coppie** (fazione →
persona, fino a 5.000) tiene i fatti già letti e legge solo i nuovi, svuotata a ogni Annulla e a ogni cambio di membri
della fazione. **Carico del banco cambiato dalla PR 180** (accordo col dirigente del capannone, 17/12): le letture sono quelle del tavolo: a ogni scatto una fazione verso uno dei quattro «PG» del
paese (letti di continuo), una fazione verso un'altra (le mosse) e una lettura a freddo. Prima erano quattro letture a
freddo di PNG a caso, ognuna con la storia intera: non è il modo in cui il gioco legge le stime delle fazioni. Le
righe della tabella prima della PR 180 hanno il carico vecchio: il confronto col pc2 (3502 ms) va fatto sapendolo. La
lettura a freddo per scatto resta, apposta. Il picco del giorno 15 sul pc2 non è ancora spiegato: la rimisura col
massimo per motore dirà chi lo ha. Il costo che resta cresce piano con la storia (lettura a freddo e scritture del
giornale).

**Carico cambiato di nuovo dalla PR del paese comune** (dirigente, 17/12): i fatti fra persone non li scrive più il
banco della politica ma il paese di prova (`banco/motori/paese.ts`, uno ogni 20 abitanti, più generi e testimoni) sul
giornale condiviso del giro; la politica scrive solo i suoi fatti (fra fazioni, capi, uscite, morti). Il giro di misura è
`--motori paese,politica` e il rapporto separa il tempo del paese da quello della politica. La lettura a freddo prende la
vittima del primo fatto del paese nello scatto. Dalla tappa 3b i fatti del banco della politica (fra fazioni, morti)
sono firmati `banco-politica`, non più `paese`: contano nel lavoro della politica e non svegliano gli ascoltatori del
paese; lo stato del banco conta solo i fatti delle firme della politica.

**Carico cambiato ancora (17/12, accordo col dirigente)**: la lettura a freddo di una coppia nuova passa da una a ogni
scatto a **una all'ora** (scritto anche nel LEGGIMI del capannone). Nella stessa PR la lettura a freddo usa le righe
leggere del giornale (`leggeri`, senza dati): tiene quelle che la fazione sa (circa un terzo) e prende intere solo
quelle (`fatti(codici)`); stessa impronta di prima a parità di carico. Era l'85% della crescita della politica col
passare dei giorni (da 12 a 122 righe lette per coppia in un mese).