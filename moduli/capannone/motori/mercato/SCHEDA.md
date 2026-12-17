# Motore del mercato

> Quando leggerla: prima di toccare prezzi, disponibilità, scorte o compravendite di NG, o prima di scrivere un motore
> che ne legge i fatti (botteghe, mercanti, voci di mercato, fazioni).

Filone D «economia» del piano del capannone (Nico 17/12/2026). Risponde sempre a una domanda: **cosa si trova qui e a
che prezzo**. Sostanza ripresa dal Codex di prima (`server/mercato/motore.ts` e `scorte.ts`, PR 505 e 517), riscritta
per NG: le merci arrivano da un listino del pacchetto, non dai dettagli delle schede.

## Regole decise da cui nasce

- Un motore solo per economia e disponibilità, con i profili Spento, Semplice e Realistico (idea di Nico del 12/12,
  accolta come direzione). **Spento e Semplice sono decisi** (PR 505 del 13/12); il **Realistico** (risorse per area,
  rotte, mercanti e il loro moltiplicatore di velocità, mercanti itineranti promossi a PNG) **resta fuori** finché Nico
  non lo decide.
- **Spento** (di base): prezzi del manuale, tutto si trova ovunque.
- **Semplice**: prezzi del manuale; si trova ciò che la grandezza del luogo permette (soglie 0, 1.000, 5.000, 25.000
  abitanti per grado di rarità; oltre l'ultima «su richiesta»). Segni di lore del luogo: ciò che **abbonda** c'è sempre e
  costa ×0,8; ciò che **scarseggia** costa ×1,5 e vuole 4 volte gli abitanti. Sotto 500 abitanti prezzi ×1,2.
- Prezzi a matrioska: Economico ×0,8, Come da manuale, Caro ×1,5; un ritocco permanente su un luogo vale solo lì
  («città cara»), i ritocchi veloci al tavolo scadono da soli (nucleo).
- **Scorte** (prova del 13/12, PR 517, dai giochi studiati: ACKS, Patrician, X4, Mount & Blade II): scorta normale dalla
  classe di mercato del luogo per fascia di prezzo, ×3 se abbonda e ×0,3 se scarseggia; prezzo dalla curva delle scorte
  (a zero ×2, normali ×1, il doppio ×0,7, oltre il triplo ×0,5; oppure lineare); chi compra fa salire il prezzo pezzo
  per pezzo, chi vende lo fa scendere e prende metà; le scorte tornano verso il normale del 10% al giorno. Il piano
  approvato il 17/12 dice «mercato Semplice e scorte»: qui le scorte sono un **motore a parte, spento di base**, che vale
  solo sopra il Semplice. **Accenderle nella campagna resta la domanda Mercato 3/3 di Nico.**
- I motori parlano solo per fatti (piano del 17/12): ogni compravendita è un fatto `scambio` sul giornale.
- **Il mercante** (Nico 17/12/2026 09:08): «uno dei mestieri può essere il mercante, compra e vende convenientemente,
  deve portare a profitto»; salendo di livello nella professione ottiene più facilmente sconti, fino a sbloccare rotte
  di commercio automatizzabili aprendo un punto di scambio. Come lo fa il motore (proposta accolta dal dirigente):
  - il profitto nasce dalla **differenza fra luoghi** (abbonda qui, scarseggia là; scorte piene qui, vuote là), mai
    dentro lo stesso mercato: comprare e rivendere sul posto fa sempre perdere, se no chiunque guadagnerebbe all'infinito;
  - il **grado** di mercante (0 Apprendista … 4 Gran Maestro, −1 senza il mestiere: motore delle professioni) dà uno
    sconto quando compra (5% a grado, Gran Maestro 20%) e una parte più grande del prezzo quando vende (0,5 più 0,1 a
    grado, Gran Maestro 0,9); numeri da tarare nel blocco `mercante`, profilo «Nessun vantaggio» per spegnerlo. Vale il
    grado più alto fra chi compra o vende;
  - il grado arriva dal giornale come fatto `mestiere-grado` del motore delle professioni (chi = la persona, dati
    `{ mestiere, grado }`, vale l'ultimo non annullato), oppure da una lettura passata al mercato (`gradoDi`);
  - il mercato tiene il **magazzino** di chi compra (pezzi e costo); quando vende, il fatto `scambio` porta `pezziPropri`,
    `costo` e `guadagno`, che il motore delle professioni usa per far salire di grado (proposta in attesa di Nico);
  - **rotte automatiche e punto di scambio** appartengono al Realistico: si fanno quando Nico lo decide.
- Il master non è mai bloccato: con `forza` la Mano del master compra anche ciò che qui non c'è o è finito.

## Cosa offre

`new Mercato(ctx, campagna, giornale, file?)`, poi:

| Cosa | A cosa serve |
|---|---|
| `listino(merci)` | Le merci dal pacchetto o dalla campagna: codice, nome, prezzo nella moneta di conto (null = non si vende), grado di rarità (0 = comune), categoria |
| `piazza(luogo, { abitanti, abbonda, scarseggia })` | Cosa sa il mercato di un luogo; si eredita dai luoghi sopra (abitanti del più vicino, segni di tutti, il più vicino vince) |
| `offerta(luogo, merce, adesso)` · `mercatoDi(luogo, adesso, cerca?)` | La risposta di sempre: disponibile (sì, su richiesta, no), prezzo, il perché in parole semplici, e le scorte se accese. Leggere non scrive mai |
| `scambia({ luogo, merce, quantita, chi, con?, quando, origine, forza? })` | Compra (quantità positiva) o vende (negativa): scrive il fatto `scambio` e torna totale e prezzo medio |
| `gradoDi(persona, mestiere)` | Il grado di mestiere usato per sconti e quota; di base dai fatti `mestiere.grado`, sostituibile dal motore dei mestieri |
| `azzera(luogo?)` | «↺ Togli le prove»: scorte di nuovo normali; gli scambi restano sul giornale |
| `conti()` · `scorte()` · `scambi()` | Per il banco e le prove |

Regole dal nucleo: motori `mercato` (modo, prezzi, semplice, vendita) e `scorte` (acceso, classi, fasce, curva,
ritorno, lore), coi profili di sopra. Forme in `forme/mercato.ts`.

## Il fatto «scambio» (formato unico, accordo con i mestieri del 17/12)

Uno solo per tutti i motori: chi scrive uno scambio usa questi campi, chi lo legge prende quelli che gli servono.

| Campo | Cosa | Chi lo scrive |
|---|---|---|
| `genere` | `'scambio'` | sempre |
| `chi` | chi compra o vende (il primo è quello del magazzino) | sempre |
| `a` | il mercante o la bottega dall'altra parte | se c'è |
| `dove` | il codice del luogo | sempre, se lo scambio passa da un mercato |
| `dati.merce` | il codice della merce nel listino | sempre |
| `dati.quantita` | pezzi: positivo compra, negativo vende | sempre |
| `dati.totale` | quanto è passato di mano, nella moneta di conto | sempre |
| `dati.listino` | lo stesso scambio a prezzo pieno, senza sconto né quota del mercante | il mercato |
| `dati.rarita` | grado di rarità della merce (0 … 4) | il mercato |
| `dati.grado` | grado di mercante di chi scambia | il mercato, se > 0 |
| `dati.pezziPropri`, `costo`, `guadagno` | vendendo ciò che aveva comprato: quanti pezzi, a che costo, quanto ha reso | il mercato |
| `dati.forza` | la Mano del master | il mercato |

Il mercato ascolta gli scambi di **chiunque**, ma conta solo quelli che può mettere in una sua piazza: con `dove`, una
merce del suo listino e una quantità. Gli altri (es. uno scambio fuori dal mercato o di prova dei mestieri) li lascia
stare senza errori: sul giornale condiviso un ascoltatore non si rompe sui fatti degli altri. Uno scambio contato toglie
o aggiunge i pezzi come uno suo; annullato li rimette (le scorte non scendono mai sotto zero). Con le scorte spente lo
scambio è solo annotato.

## Dove stanno i dati

`dati/capannone/<campagna>-mercato.db` (listino, piazze, scorte toccate, scambi visti), accanto al giornale, non nel
file della campagna: niente migrazioni del core finché il motore è in prova. Quando passa nel core: listino e piazze
sono contenuto (`mondo_*`), scorte e scambi stato di gioco (`gioco_*`).

## Misure (container, 17/12, banco a 500 PNG, due piazze, Semplice con scorte)

| Giro | Scatto p95 | Giorno | Mese | Sonde |
|---|---|---|---|---|
| 1 giorno | 2,3 ms | 141 ms | — | verdi |
| 30 giorni | 2,4 ms | 152 ms | 4,6 s | verdi (7.539 scambi, 120 annullati) |
| 5.000 PNG, 1 giorno | 3,6 ms | 198 ms | — | verdi |

Il costo non cresce con i PNG (dipende da merci e piazze).

**Ottimizzazione 1 (17/12, giro «tutto insieme»: paese, relazioni, crescita, mercato, mestieri, politica, 500 PNG,
30 giorni).** Il mercato pesava 4,5 s sul mese. Ora pesa 2,5 s, cioè 0,87 ms a scatto, e include anche gli scambi scritti dai mestieri. Cosa è cambiato:
- `contesto(luogo)`: regole e piazza si leggono una volta e si passano a `mercatoDi` e `scambia`;
- l'ascoltatore riusa il contesto dello scambio che il mercato sta scrivendo;
- listino e piazze restano in memoria e si rileggono solo quando cambiano;
- le istruzioni SQL si preparano una volta sola;
- l'esito dello scambio porta il prezzo prima e dopo;
- sul banco la seconda lettura di prova si fa ogni ora invece che a ogni scatto.

Resta, se servisse: gli scambi scritti da altri motori rileggono le regole del luogo a ogni fatto.

## Sonde sul banco (cadenza, 17/12)

Le sonde girano dopo ogni scatto, fuori dagli obiettivi, ma allungano il giro: sul pc2 quelle del mercato costavano
81,5 s su un mese «tutto insieme» (container 55,5 s). Ora i controlli pesanti hanno una cadenza:

| Sonda | Quando | Perché |
|---|---|---|
| `comprare-alza-il-prezzo`, `leggere-non-scrive`, `ascoltatori` | ogni scatto | leggono solo quello che lo scatto ha già annotato |
| `scorte-e-prezzi-nei-limiti` | ogni ora di gioco (4 scatti) | legge tutte le scorte e l'offerta di ogni merce (contesto del luogo letto una volta) |
| `scambi-contati-una-volta` | ogni giorno (96 scatti) | conta il giornale intero; i conti si sommano, quindi uno scambio perso o doppio si vede comunque |
| `mercato-non-vuoto` | ogni giorno, dal 3° | è una deriva lenta |

Costo container sul mese «tutto insieme» a 500 PNG: da 55,5 s a 0,8 s, sonde verdi. Uno sbaglio si vede al più un
giorno dopo. Un giro più corto di un giorno controlla solo scorte e prezzi (ogni ora).

## Da decidere più avanti (Nico)

- Mercato 3/3: accendere le scorte nella campagna, e da dove parte il Realistico (risorse e rotte, o scorte di un luogo).
- La quota di chi vende (0,5, presa dalla prova del 13/12) vale anche senza scorte?
- Sconto e quota del mercante per grado (5% e 0,1 a grado, Gran Maestro 20% e 0,9): da tarare sul banco con le rotte.
- I segni di lore restano parole («+ legno») o diventano tag del pacchetto?
