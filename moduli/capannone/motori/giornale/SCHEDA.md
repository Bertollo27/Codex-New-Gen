# Giornale dei fatti

> Quando leggerla: prima di scrivere un motore che produce o legge fatti (relazioni, voci e fama, crescita, mestieri,
> mercato, routine, politica).

La bacheca comune dei motori (passo 2 del piano del capannone, approvato da Nico il 17/12/2026). Non è un motore: non
decide niente. Chi fa qualcosa scrive un **fatto**; ogni motore ascolta i generi che gli servono e legge quello che gli
serve. Così i motori restano separati e parlano solo per fatti.

## Regole decise da cui nasce

- Un fatto dice chi, a chi, genere, gravità, dove, quando, testimoni, se è segreto (motore delle relazioni, 11/12).
- I fatti contano solo se visti, scoperti o noti (Nico 11/12 03:06): il giornale tiene **chi conosce cosa**. Chi l'ha
  fatto e i testimoni lo sanno subito; chi l'ha subito anche, salvo i fatti segreti. Gli altri lo imparano dopo (voci,
  indagini) con `impara`.
- Gravità a tre gradi: lieve, serio, enorme (pesi ±5, ±15, ±40 nel motore delle relazioni).
- Registro con Annulla (principio dei motori): un fatto annullato resta scritto, ma nessuno lo conta né lo sa, e gli
  ascoltatori ricevono «annullato» per togliere il suo effetto.
- Il master non è mai bloccato: anche i suoi ritocchi sono fatti (origine «master»), che si sommano e si annullano.
- I dati dei motori in prova stanno in un file del capannone, `dati/capannone/<campagna>.db`, non nel file della
  campagna (Nico 17/12): niente migrazioni del core finché il giornale non entra in main.

## Cosa offre

`new Giornale(file)`, poi: `scrivi` / `scriviTanti` (una transazione), `ascolta(chi, generi | '*', fn)`, `fatto`,
`leggi(filtro)` (persona e ruolo, generi, dal/al in minuti, annullati, limite; i più recenti prima), `impara`,
`conosce`, `conosciuti` (anche solo quelli in cui c'entra un'altra persona: la lettura per coppia delle relazioni), `annulla`, `conti`, `errori`, `chiudi`. Forme in `forme/fatti.ts`. Codici fissi `FT-1`,
`FT-2`… in ordine di scrittura. Un ascoltatore che sbaglia non ferma gli altri né chi scrive: l'errore resta in
`errori()`.

## Misure (container, 17/12, banco a 500 PNG, 25 fatti ogni 15 minuti, sotto carico)

| Giro | Scatto p95 | Giorno | Mese | File |
|---|---|---|---|---|
| 1 giorno | 4,4 ms | 152 ms | — | 5 MB |
| 30 giorni | 4,6 ms | 356 ms | 10,7 s | 74 MB (con il WAL) |

Il costo viene quasi tutto dalle scritture su disco (i punti di controllo del WAL): in memoria la scrittura scende a
1 ms. Restano per il cancello «ottimizzazione», dopo la misura sul pc2: peso del file (fatti lievi che sbiadiscono e si
riassumono), lettura per persona e luogo, conoscenze di massa (un luogo intero che sa).

## Da decidere più avanti

Quando un fatto lieve sbiadisce (30 giorni, regola delle relazioni) si cancella o si riassume? Lo decide Nico al primo
motore che lo usa.
