# Motore delle relazioni

> Quando leggerla: prima di toccare stima, tratti, legami o ritocchi della stima dei PNG, o prima di scrivere un motore
> che li usa (crescita dei PNG, voci e fama, mercato con gli sconti per gradino, routine).

Filone sociale del piano del capannone (approvato da Nico il 17/12/2026). Il motore calcola la **stima** di una
persona verso un'altra e tiene i suoi **tratti**, leggendo e scrivendo solo sul giornale dei fatti: legami, tratti e
ritocchi del master sono fatti anche loro (generi `legame`, `tratto`, `ritocco-stima`), così l'Annulla vale per tutto.
Proposta di partenza: doc del motore delle relazioni https://claude.ai/artifact/D5fneNv8nuGQ48efd3oeNk

## Regole decise da cui nasce

- Scala −100..+100 in 9 gradini da 20 punti, Neutrale largo il doppio (Nico 11/12): Nemico giurato, Ostile,
  Diffidente, Freddo, Neutrale, Cordiale, Amichevole, Fidato, Devoto.
- Catalogo predefinito dei fatti con i punti per gravità come base degli automatismi, da tarare al tavolo (Nico 11/12):
  `catalogo.json`; i lievi e i medi sbiadiscono in 30 giorni, i seri e gli enormi restano finché il master non li
  toglie. Fatti di scontro «Sconfitto e lasciato vivo» −30 e «Costretto alla fuga» −20, dal PNG sconfitto verso i PG.
- I fatti contano solo se visti, scoperti o noti, e se si sa chi è stato (Nico 11/12): la stima si calcola dai fatti
  che la persona conosce sul giornale; un furto segreto aspetta la scoperta.
- Chi segna i fatti (domanda 3, Nico 13/12: risposta A): gli esiti automatizzati di quest, eventi e altri motori, più
  il master. Il motore non inventa fatti da solo.
- Quota ai legami per tipo (domanda 4, Nico 13/12): famiglia metà, alleanza e fazione un quarto, lavoro niente; un
  tipo nuovo vale 0 finché la campagna non lo regola.
- PNG fra loro (domanda 7, Nico 13/12): solo legami e fatti segnati, niente proposte automatiche di fatti fra PNG.
- Ai giocatori solo la parola del gradino, mai i punti né i motivi (Nico 13/12): `perGiocatori`.
- Condizioni per gradino, mai per numero (accordo col motore della crescita dei PNG, 11/12): `almeno`.
- Ripetizione decrescente fra i modificatori del catalogo (Nico 11/12): lo stesso fatto alla stessa persona vale metà
  la seconda volta, un quarto la terza.
- Tratti: «ottima intuizione, da sviluppare» (Nico 11/12); la parte del doc che usa questo motore: carattere (pesi e
  memoria), ideale da testimone (un quarto dei punti), difetti come sensibilità per tema (avido, orgoglioso), affinità
  di partenza ±10, tratti che cambiano (tradito → Diffidente per 90 giorni). I numeri sono una prima taratura.
- Il master non è mai bloccato (Nico 11/12): il ritocco è un fatto «ritocco del master» che si somma e lo sa solo chi
  stima; i flussi automatici continuano sopra. **Veloce** = fino a fine scena (`chiudiVeloci`), **permanente** = resta.
- Impostazioni a matrioska (istruzioni di progetto): il motore si iscrive al nucleo dalla porta (`iscriviRelazioni`,
  motore `relazioni`) con profili Spento, Normale, Permalosi, Indulgenti; le regole si leggono con `motore.regole`, anche
  per la singola scheda.

- Fatti lievi già sbiaditi (Nico 17/12, card, «Riassumerli»): dopo 30 giorni escono dal giornale e per ogni persona
  resta il conto per mese di 30 giorni, genere e ruolo. Resta il fatto che anche una persona sola ricorda ancora (memoria
  più lunga nella sua scheda, o un tratto che non dimentica quel segno, come il rancoroso coi torti).

## Come calcola

Per ogni fatto conosciuto, in ordine di tempo: punti del fatto (`dati.punti`, se no il catalogo, se no segno × peso
della gravità) × parte (1 se l'ha subito, la quota del legame se è toccato a un legato, un quarto se un suo ideale è
toccato da testimone) × tratti (positivi, negativi, tutti, temi; non sul ritocco) × memoria × ripetizione. Poi la stima
di partenza scritta sul legame, l'affinità dei tratti e i tratti «verso tutti», solo verso chi conosce già (legame o
fatto). Somma chiusa fra −100 e +100. `stimaVerso` legge solo i fatti in cui c'entra l'altra persona
(`giornale.conosciuti(persona, limite, con)`); `stimeDi` legge tutto ciò che la persona sa. Le due letture danno la
stessa stima (sonda `veloce-uguale-al-pieno`).

## Cosa offre

`new Relazioni(giornale, { regole?, catalogo? })`, poi `stimaVerso`, `stimeDi`, `almeno`, `perGiocatori`, `legami`,
`trattiDi`, `lega` / `fattoLegame`, `daiTratto` / `fattoTratto`, `ritocca`, `chiudiVeloci`, `riassumiSbiaditi`, `chiudi`. Forme in
`forme/relazioni.ts`.

## Misure (banco a 500 PNG, 25 fatti ogni 15 minuti, sotto carico)

Dal 17/12 il carico lo scrive il paese di prova comune (`banco/motori/paese.ts`, `da = 'paese'`): il cancello si
giudica sul giro `--motori paese,relazioni` e la riga «relazioni» del rapporto è il lavoro del solo motore.

| Dove | Scatto p95 | Giorno | Mese | Note |
|---|---|---|---|---|
| container, 17/12 prima versione | 5,2 ms | 389 ms | 11,7 s | prima della lettura per coppia: p95 25,8 ms, mese 40,8 s |
| pc2 (Collaudo), 17/12, e1cd43d | 11,2 ms | 746 ms | 22,4 s | giorno e mese rossi, file 25,5 MB |
| container, 17/12 ottimizzato | 3,2 ms | 219 ms | 6,6 s | −31% sul mese rispetto alla stessa macchina prima |
| pc2 (Collaudo), 17/12, dopo PR 167/170 | — | 784 ms (giorno 16), 560-680 dal 20° | 16,1 s | mese verde, giorno rosso |
| container, 17/12, giro paese + relazioni | 3,1 ms | 260 ms | 6,4 s | relazioni da sole 1,4 s al mese (0,49 ms a scatto), paese 3,6 s, tempo del core 1,3 s |
| container, 17/12, giro intero (6 motori), prima del 3° giro | — | — | — | relazioni 61 → 115 ms al giorno (+ ascolto 5 → 4) |
| container, 17/12, giro intero, dopo il 3° giro | — | — | — | relazioni 17 → 10 ms al giorno, ascolto 29 → 39 ms: 46 → 49 in tutto, stessa impronta |

Al 30° giorno nel container, per giorno: scrittura dei fatti del paese di prova 113-126 ms, letture delle stime
96 ms prima del 2° giro e 57 ms dopo (lettura della coppia: i fatti che sa la prima persona diventano un indice in
memoria e si scorrono una volta sola quelli della seconda, 2 volte più veloce). Il resto del giorno è il tempo del
core. La parte più grossa è quindi il carico del paese (2.400 fatti al giorno), che nel giro «tutto insieme» c'è una
volta sola.

Ottimizzazioni (cancello «ottimizzazione», 1° giro):
- lettura della coppia sul giornale come incrocio di due letture sugli indici delle persone, invece di due controlli
  per ogni fatto dell'altra persona (4 volte più veloce in SQL, stesso risultato);
- memoria dei calcoli: la stessa domanda nello stesso momento, senza cambi sul giornale (`giornale.versione`, che sale
  anche quando qualcuno impara un fatto) né nelle regole, risponde senza ricalcolare.

3° giro (giro intero sul pc2 rosso, relazioni che crescevano con la storia ×1,85):
- i fatti nati dopo l'apertura del motore stanno in memoria per coppia (chi sa → verso chi ha fatto o subito), tenuti
  dall'ascolto dei fatti scritti, annullati e saputi dopo (`giornale.ascoltaImparati`) e tolti quando il motore li
  riassume; quelli di prima si leggono dal giornale solo entro il confine dell'apertura (`giornale.confine()`,
  `conosciutiFino`). La lettura non cresce più con la storia scritta mentre il motore lavora. Solo i fatti che possono
  dare punti (generi del catalogo, o `dati.punti`/`dati.segno`), e i bersagli sono solo chi e a (mai un testimone).
- costo: ~30 MB di memoria in più al 30° giorno a 500 PNG (poi i riassunti la tengono ferma).
- la politica legge dalla sua vista del giornale (fazione = membri): per lei `memoria: false`, come prima.
- dopo il 30° giorno pesa il riassunto quotidiano (~70 ms in un colpo a 60 giorni): quasi tutto nelle cancellazioni
  del giornale (`togli`, una riga alla volta), non nella scelta dei fatti.

Il picco da 0,4-0,8 s in un solo scatto verso il 30° giorno sta nel passo del tempo del core, non nel motore, e non si
ripete a ogni lancio: è un'attesa del disco mentre il file del giornale cresce (il tempo da solo con 500 PNG non ce
l'ha). Il peso del file viene dai fatti del paese di prova (74.000 in un mese, 2.400 al giorno), non da tabelle del
motore: il motore scrive solo legami, tratti e ritocchi. Con i riassunti (`riassumiSbiaditi`, che sceglie i fatti e li passa a `giornale.riassumiFatti`,
una volta al giorno sul banco) a 60 giorni il file pesa 32 MB invece di 46 (55.000 fatti diventati conti), con le stime identiche. Il costo delle letture cresce ancora piano con la storia di ogni persona.

## Da decidere più avanti


- «Gradini alti più cari» (modificatore del catalogo, 11/12): manca di quanto. Finché Nico non lo dice non c'è.
- Fiducia delle voci (quanto pesa un fatto sentito dire): arriva col motore di voci e fama.
- Gruppi e fazioni con stima propria, Atteggiamento del PNG come gradino verso il gruppo: tappe successive.
- Umore momentaneo (spunto di Nico del 17/12): tag temporanei per caratterizzare un PNG in un dialogo. Solo idea.
