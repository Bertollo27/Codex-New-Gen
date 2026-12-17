# Crescita dei PNG

> Quando leggerla: prima di toccare come crescono i PNG (livello, grado primario, tag di crescita, età), o prima di
> scrivere un motore che produce fatti di scena o scatti per i PNG.

Filone B del piano del capannone (approvato da Nico il 17/12/2026). Il motore tiene grado primario, PE di classe, età e
tag di crescita di **tutti** i PNG, anche di quelli che i PG non hanno ancora incontrato (crescono in silenzio). Legge e
scrive fatti solo dal giornale, ha il suo registro con Annulla e i suoi dati in `dati/capannone/<campagna>-crescita.db`.

## Regole decise da cui nasce

Fonti: Doc «Motore della crescita dei PNG» (https://claude.ai/artifact/UM5TcXaN237psRXSmWxsjQ) e piano unico con
professioni e relazioni (https://claude.ai/artifact/1buAbffnPXopymopmQ5uPh), decisioni di Nico dell'11/12 e del 17/12.

- **Solo scatti stabiliti** (11/12): un PNG prende PE solo da uno scatto scritto prima (chi, cosa, quanto con tetto,
  quando), mai da una formula. Unità: PE fissi, pezzo della fascia del PNG stesso, livelli diretti.
- **Grado primario** = l'unico tag obbligatorio, uno e uno solo (11/12 13:31): Dormiente (fermo), Comprimario (livello 5),
  Importante (10), Principale (20); tetti slegati dai PG (14:04). Si può risvegliare un dormiente e riportare giù.
- **Tag** nei tre modi (13:45): acceso/spento, a scadenza, a contatore. Tetti sommati, moltiplicatori moltiplicati,
  il blocco vince. Catalogo in `regole.ts`, numeri nell'albero delle regole.
- **Scene al tavolo** (13:45): non danno PE ma tag e contatori. Volto noto 3 → Comprimario, 8 → Importante, 15 →
  Principale; sopravvissuto a uno scontro → Temprato (×1,5 per 30 giorni); fuga o sconfitta lasciato vivo →
  **megaboost** (+1 livello oltre il tetto) e Umiliato (×3, tetto +2, 90 giorni); se il PNG è almeno Ostile verso un PG
  presente → **Nemesi** (tetto = livello del PG +2, ×2, almeno Importante).
- **Condizioni per gradino di stima**, non per numero (accordo con le relazioni, 11/12 13:46): i nove gradini
  da Nemico giurato a Devoto. Una Nemesi resta sulla scheda ma vale solo finché la stima verso il suo PG è fino a Ostile.
  Finché il motore delle relazioni non c'è, il master mette la stima a mano (`stimaAMano`).
- **Partenza automatica** (11/12 14:04): grado dall'importanza nelle quest o dalla tabella del popolamento, PE dentro il
  livello (non sempre all'inizio), ritmo di base per grado e ceto (ricco ×1,25, povero ×0,75), Talento naturale,
  Prodigio da giovane col talento, Anziano oltre la mezza età della razza, tratti (Ambizioso, Appagato).
- **Età**: passa col tempo; oltre la mezza età arriva Anziano (niente crescita di classe). Tolto a mano, l'età non lo
  rimette.
- **A mano non blocca** (11/12 14:43): grado, PE ed età messi dal master sono «a mano»; scatti, ritmo, contatori e
  scadenze continuano da lì. «Torna all'automatico» rimette il valore calcolato.
- **Scatti pronti** (Nico 17/12 07:41-07:43): la crescita che nasce dalla simulazione **non parte da sola**: resta
  pronta, sul PNG un'icona dice quante ne ha, e aprendola una card di conferma le mostra tutte col loro perché.
  Pronti: ritmo di base, ambizione, scatti a cadenza o di condizione (livello del gruppo, stima, dal giorno), salti di
  grado dalle scene, megaboost. Gli scatti legati a condizioni **programmate nella storia** (un nodo, un evento: lo
  scatto ha `quando.fatto`) sono aggiornamenti di stato e **partono da soli**. Contatori e tag a scadenza si aggiornano
  da soli. Ogni blocco si può mettere in automatico dalle regole (`conferma.*`, profilo «Tutto automatico»).

## Come legge i fatti

Il PNG sta in `chi`, i PG in `a`. Generi ascoltati da soli: `scena` (+1 Volto noto), `ruolo-nodo` (+2),
`scontro-sopravvissuto` (+2, Temprato), `costretto-fuga` e `sconfitto-vivo` (+2, Umiliato, megaboost, Nemesi). In più
il genere di ogni scatto di storia scritto (es. `nodo` con `dati.nodo`). Sul giornale condiviso una scena conta solo se
un PG del gruppo sta in `chi` o in `a` (le fughe e le sconfitte fra PNG non danno Umiliato né megaboost); senza gruppo
conta ogni scena. Sul banco la crescita usa il giornale del giro e le sonde contano solo i fatti firmati `crescita`. Un fatto annullato sul giornale annulla quello
che aveva fatto qui e scarta i suoi scatti pronti. Scrive: `crescita-livello`, `crescita-grado`, `crescita-megaboost`.

## Cosa offre

`new Crescita({ file, giornale, soglie, seme, regole, gruppo?, stima? })`, poi: `nasce`, `stato`, `alTempo(da, a)`,
`scriviScatto`, `scatti`, `contaPronti` (il numero dell'icona), `pronti(png)` (la card: perché e anteprima dei PE),
`conferma`, `scarta`, `ritocca`, `tornaAllAutomatico`, `tagAMano`, `stimaAMano`, `registro`, `annulla`, `conti`,
`distribuzioni`, `chiudi`. Regole dal nucleo con `regoleDallaPorta(ctx, campagna, voceDi)`: la campagna sceglie i
profili (Spento, ritmo Lento/Veloce, «Tutto automatico») e ritocca la singola scheda. Le soglie dei PE le dà il
pacchetto del gioco (il banco usa quelle di D&D 5e 2014 come pacchetto di prova). Il tempo arriva da `alTempo`: nel
core si aggancerà a `tempo.passato.avanti`.

## Misure (container, 17/12)

| Giro | Scatto p95 | Giorno | Mese | Note |
|---|---|---|---|---|
| 500 PNG, un anno, una sessione a settimana | crescita 0,3 ms (giro 1,1 ms) | 58 ms | 1,7 s | sonde verdi, 52 sessioni |
| 50 PNG, un anno | crescita 0,3 ms | — | — | sonde verdi |
| salto unico di un anno, 5.000 PNG | — | — | 592 ms l'anno | 1.220 scatti pronti, conferma di tutti 133 ms |

## Da tarare o da decidere

- **Volto noto corre**: sul banco ogni fatto `scena` conta uno; con una sessione a settimana il cast ricorrente arriva
  a Principale in circa sei mesi (46 PNG su 500 in un anno). Da decidere se conta una volta per sessione.
- **Aspettano altri motori**: mestieri e gradi di mestiere (Mentore, Allievo, Talento in un mestiere, Prodigio fino ad
  Artigiano, botteghe) col motore delle professioni; Rivale di un PG e Devoto con gli eventi «PG sale di livello» e
  «l'ordine avanza»; quota del 50% ai reclutati e level up con le scelte del Codex coi PE dei PG e il motore dei livelli.
- «Riporta il tempo a…» annulla l'azione «Mentre passava il tempo» ma non toglie gli scatti pronti nati in quel tempo.
