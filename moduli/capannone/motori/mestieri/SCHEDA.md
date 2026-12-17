# Motore dei mestieri (professioni)

> Quando leggerla: prima di toccare mestieri, gradi di mestiere, apprendimento o il mercante di NG, o prima di scrivere
> un motore che legge o scrive fatti «lavoro» e «mestiere-grado» (mercato, botteghe, relazioni, crescita dei PNG).

Filone delle professioni del capannone (piano approvato da Nico il 17/12/2026). Tiene la **tabella dei mestieri** di ogni
persona, PG o PNG, e la fa crescere dai fatti del giornale. Sostanza ripresa dal Codex di prima (`server/mondo/mestieri.ts`
e `apprendimento.ts`, PR 479 e studio del 13/12), riscritta per NG: parla solo per fatti, dati in un file del capannone.

## Regole decise da cui nasce

Fonti: documento «Sistema delle professioni» (https://claude.ai/artifact/Wy9WT2sMkgvUrMvy6bL79s), piano unico con
crescita e relazioni (https://claude.ai/artifact/1buAbffnPXopymopmQ5uPh), decisioni di Nico dell'11/12 e del 17/12.

- **Cinque gradi** (11/12): Apprendista, Garzone, Artigiano, Maestro, Gran Maestro. Soglie di esperienza dal pacchetto
  (di base 0, 500, 2.000, 6.000, 15.000, da tarare). Il grado dà ricette, qualità e prezzo (li leggono gli altri motori).
- **Tabella dei mestieri** (11/12 11:30): più mestieri per persona, uno principale che fa da **sottotitolo** sotto il
  nome («Maestro fabbro»); **specialità** che si sbloccano arrivati a un grado (catalogo del pacchetto); mestieri
  **illegali** ammessi. Gradi automatici.
- **Come si cresce** (11/12 02:03): tempo di lavoro in tempo di gioco, qualità del lavoro, presenza di un mentore, mini
  quest ed eventi. I minigiochi danno solo una piccola spinta e arrivano in fase 2 (qui non ci sono ancora).
- **Premi di eventi, quest, compiti** (11/12 12:45): numero **fisso** sul fatto (`dati.xp`), fuori dalla formula; la
  formula vale soprattutto per i PG nelle pause.
- **PNG** (11/12): fermi; crescono se **reclutati** o per condizioni (scatti, premi di eventi); il tetto lo dà il grado
  primario (Dormiente fermo, Comprimario fino ad Artigiano, Importante Maestro, Principale Gran Maestro; Talento +1).
- **Crescita simulata pronta** (17/12, decisa per la crescita dei PNG e qui applicata uguale): quello che un PNG impara
  lavorando **non parte da solo**, resta pronto (`contaPronti` = il numero sull'icona, `pronti` = la card col perché,
  `conferma` / `scarta`). I premi fissi della storia partono da soli. Profilo «Tutto automatico» per spegnere la card.
- **A mano non blocca** (11/12 14:43): grado o esperienza messi dal master sono il nuovo punto di partenza, la crescita
  continua da lì. Il ritocco è un fatto `mestiere-mano`: si annulla dal giornale.
- **Solo da PNG o anche da PG** (Nico 17/12 09:28): il catalogo divide i mestieri di sfondo (`soloPng`: un PG non li
  prende né li impara lavorando) da quelli anche da PG, che hanno una meccanica di **minigioco** (`minigioco`) e degli
  **spunti** per incarichi ed eventi (`spunti`, ognuno da un grado in su). Lista proposta nel Doc «Lista dei mestieri di
  NG» (https://claude.ai/artifact/VJW3zXYtf2ZkQDfsLoGHMS), in attesa di ritocchi di Nico; sta nel pacchetto del gioco.
- **Mercante** (17/12, card «Tempo più guadagno» e messaggio delle 9:15): il mercante deve andare in profitto; sale
  **commerciando** (ogni compravendita conta come tempo di lavoro), **strappando prezzi più bassi** (in acquisto la
  qualità è lo sconto sul prezzo pieno), con **quest ed eventi mirati** (premi fissi) e un **bonus per la merce rara**
  venduta. Salendo di grado il mercato gli dà più sconti (regola del mercato: 5% a grado, quota di vendita 0,5 + 0,1 a
  grado). Rotte automatizzabili e punto di scambio aspettano il profilo Realistico del mercato.

## Come legge i fatti

| Genere | Chi | Cosa fa qui |
|---|---|---|
| `lavoro` | `chi` = chi lavora (anche più persone) | `dati` {mestiere, ore o giorni, difficolta 0-4, qualita 0-100, mentore, xp}: con `xp` è un premio fisso, altrimenti la formula; senza `mestiere` vale il principale di ognuno (chi non ne ha lo ignora), senza ore non dà niente |
| `scambio` (dal mercato) | `chi[0]` = chi compra o vende | solo se fa il mercante: vendita con {costo, guadagno} → qualità = 50 + guadagno sul costo (senza costo: quanto sopra il `listino`); acquisto con {listino} → qualità = 50 + sconto strappato; `rarita` 1-4 in vendita → bonus |
| `mestiere-mano` (suo) | il master | esperienza scelta a mano |
| `crescita-grado` (della crescita) | il PNG | aggiorna il grado primario per il tetto |

Un fatto annullato toglie l'esperienza che aveva dato e scarta le crescite pronte nate da lui. Scrive `mestiere-grado`
(chi = persona, dati {mestiere, grado, da}) **a ogni cambio di grado**, anche all'ingiù dopo un Annulla: l'ultimo non
annullato è il grado di adesso. Il grado di partenza si legge con `grado()`, la nascita non scrive fatti.

La formula: ore × ritmo (10 l'ora) × sfida (grado del lavoro contro il proprio: da ×0,1 a ×3, Kenshi) × qualità (sotto 30
×0,5, da 70 ×1,25, da 95 ×1,5) × tag (Talento ×1,5, Mentore ×0,5 per sé, Prodigio ×2) × mentore accanto più bravo
(×1,5) × merce rara (+25% a grado), poi il tetto della giornata (120, oltre solo un quinto, RimWorld) e il tetto del grado
primario. Ruggine spenta di base (profilo «Lento»).

## Cosa offre

`new Mestieri({ file, giornale, catalogo, regole?, gradoPrimario? })`, poi: `nasce`, `imposta` (reclutato, tag),
`mestieri`, `grado` (la domanda del mercato), `spunti` (incarichi ed eventi al grado della persona), `mestieriDaPg`, `sottotitolo`, `artigiani`, `tetto`, `conto` (anteprima della formula),
`lavora`, `ritocca`, `pronti`, `contaPronti`, `conferma`, `scarta`, `alTempo` (ruggine), `conti`, `somme`, `tutte`,
`chiudi`. Regole dal nucleo (motore `mestieri`) con `regoleDallaPorta(ctx, campagna, voceDi)`; profili Normale, Fermo,
Lento, Rapido, Tutto automatico. Forme in `forme/mestieri.ts`. Dati in `dati/capannone/<campagna>-mestieri.db`; nel
core: tabella dei mestieri di partenza = contenuto (`mondo_*`), guadagni, contributi e pronti = stato di gioco
(`gioco_*`).

## Misure (container, 17/12)

| Giro | Scatto p95 | Giorno | Mese | Sonde |
|---|---|---|---|---|
| 500 PNG, 30 giorni (15.000 lavori, 2.220 scambi, 60 premi, 30 ritocchi, 119 annullati) | motore 0,14 ms | 54 ms | 1,6 s | verdi |
| 5.000 PNG, 1 giorno | 1,2 ms (sera: 104 ms, 5.000 lavori in un colpo) | — | — | verdi |

Giro intero sul pc2 (dirigente 17/12, 6 motori, 500 PNG, 30 giorni): mese 18,5 s verde, ma le sonde dei mestieri
costavano 81 s fuori dagli scatti e c'era un picco ogni 7 giorni. Corretto:

- **sonde a ritmo**: i controlli che scorrono tutta la tabella (gradi e tetti, grado sul giornale, niente maestri in
  massa) girano una volta all'ora di gioco e dopo il lavoro della sera; quelli sul giornale intero e sulle somme
  (punti contati una volta, Annulla, errori degli ascoltatori) una volta al giorno, la sera. I gradi toccati si
  accumulano fra un controllo e l'altro, così non se ne perde nessuno. Container, paese + mestieri, 500 PNG, 30
  giorni: sonde da 48,7 s a 1,5 s, giro da 56 s a 7 s;
- **niente lavoro settimanale**: il master di prova conferma le crescite pronte ogni sera, non la domenica.

Primo bersaglio se serve ancora ottimizzare: le letture delle regole a ogni lavoro quando arrivano dalla porta (sul
banco sono già in memoria).

## Da decidere più avanti (Nico)

- **Allievo** (non supera il grado del mentore meno uno): serve sapere chi è il suo mentore; rimandato.
- Peso dei minigiochi nella formula (fase 2), firma sugli oggetti, durabilità e riparazioni, botteghe tracciate.
- Tarature: soglie dei gradi, ritmo, tetto della giornata, peso del guadagno e dello sconto del mercante.
